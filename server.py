#!/usr/bin/env python3
from __future__ import annotations
import sys, os

_BGW = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_BGW)
sys.path.insert(0, _BGW)

import asyncio, json, subprocess, uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from catalog import Area, Keyword

BGW = Path(_BGW)
ROOT = Path(_ROOT)
STATE_DIR = BGW / "state"
OUTPUT_DIR = BGW / "output"

templates = Jinja2Templates(directory=str(BGW / "templates"))
app = FastAPI(title="Bored Go Where SG")


class RunConfig(BaseModel):
    area_slugs: list[str]
    keyword_slugs: list[str]
    custom_keywords: list[str] = []
    depth: int = 2
    pause_minutes: int = 15
    dry_run: bool = False


@app.get("/")
async def index(request: Request):
    area_groups = [(str(g), areas) for g, areas in Area.by_group().items()]
    kw_groups = [(str(g), kws) for g, kws in Keyword.by_group().items()]
    return templates.TemplateResponse("index.html", {
        "request": request,
        "area_groups": area_groups,
        "kw_groups": kw_groups,
    })


@app.post("/api/run")
async def start_run(config: RunConfig):
    run_id = uuid.uuid4().hex[:8]
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    state_file = STATE_DIR / f"{run_id}.json"
    state = {
        "run_id": run_id,
        "status": "pending",
        "area_slugs": config.area_slugs,
        "keyword_slugs": config.keyword_slugs,
        "custom_keywords": config.custom_keywords,
        "depth": config.depth,
        "pause_minutes": config.pause_minutes,
        "dry_run": config.dry_run,
        "cancel_requested": False,
        "area_states": [],
        "output_paths": [],
    }
    with open(state_file, "w") as f:
        json.dump(state, f, indent=2)
    subprocess.Popen(
        [sys.executable, str(BGW / "runner.py"), "--config", str(state_file)],
        start_new_session=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        cwd=str(ROOT),
    )
    return {"run_id": run_id}


@app.get("/api/stream/{run_id}")
async def stream(run_id: str):
    async def sse_generator():
        state_file = STATE_DIR / f"{run_id}.json"
        log_file = STATE_DIR / f"{run_id}.log"
        log_pos = 0

        yield f"data: {json.dumps({'type': 'ping'})}\n\n"

        for _ in range(7200):  # max 2 h at 1 s intervals
            try:
                with open(log_file, encoding="utf-8") as f:
                    f.seek(log_pos)
                    chunk = f.read()
                    log_pos = f.tell()
                for line in chunk.splitlines():
                    if line.strip():
                        yield f"data: {json.dumps({'type': 'log', 'line': line})}\n\n"
            except FileNotFoundError:
                pass

            try:
                with open(state_file, encoding="utf-8") as f:
                    state = json.load(f)
                yield f"data: {json.dumps({'type': 'state', 'state': state})}\n\n"
                status = state.get("status", "")
                if status in ("done", "cancelled") or status.startswith("stopped:"):
                    yield f"data: {json.dumps({'type': 'done'})}\n\n"
                    return
            except (FileNotFoundError, json.JSONDecodeError):
                pass

            await asyncio.sleep(1)

    return StreamingResponse(
        sse_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.post("/api/cancel/{run_id}")
async def cancel(run_id: str):
    state_file = STATE_DIR / f"{run_id}.json"
    try:
        with open(state_file) as f:
            state = json.load(f)
        state["cancel_requested"] = True
        with open(state_file, "w") as f:
            json.dump(state, f, indent=2)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        raise HTTPException(status_code=404, detail=str(e))
    return {"ok": True}


@app.get("/api/engine/{cmd}")
async def engine_cmd(cmd: str):
    allowed = {"status", "start", "stop", "restart"}
    if cmd not in allowed:
        raise HTTPException(status_code=400, detail=f"Unknown command {cmd!r}")
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "engine.py"), cmd],
        capture_output=True, text=True, cwd=str(ROOT), timeout=60,
    )
    return {"output": (result.stdout + result.stderr).strip()}


@app.get("/api/output")
async def list_output():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    files = sorted(OUTPUT_DIR.glob("*.csv"), key=lambda f: f.stat().st_mtime, reverse=True)
    result = []
    for f in files:
        try:
            rows = max(0, sum(1 for _ in open(f)) - 1)
        except OSError:
            rows = 0
        result.append({"name": f.name, "rows": rows})
    return {"files": result}


@app.get("/api/download")
async def download(filename: str):
    # Restrict to files inside OUTPUT_DIR only.
    path = (OUTPUT_DIR / filename).resolve()
    if not str(path).startswith(str(OUTPUT_DIR.resolve())):
        raise HTTPException(status_code=400, detail="Invalid filename")
    if not path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(str(path), filename=filename, media_type="text/csv")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8501)
