#!/usr/bin/env python3
from __future__ import annotations
import sys, os

_BGW = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_BGW)
sys.path.insert(0, _BGW)
sys.path.insert(0, os.path.join(_ROOT, "scripts"))

import argparse, csv, json, logging, subprocess, tempfile, time
from datetime import date
from pathlib import Path

from catalog import Area, Keyword
from scrape import geocode  # type: ignore

FIELDS = (
    "title,category,categories,descriptions,address,complete_address,"
    "latitude,longitude,place_id,cid,link,website,open_hours,status,"
    "price_range,review_rating,review_count,reviews_per_rating,about,"
    "reservations,order_online,menu"
)
FIELD_LIST = [f.strip() for f in FIELDS.split(",")]

RATE_MARKERS = ["rate limit", "unusual traffic", "captcha", "blocked", "429"]

BGW = Path(_BGW)
ROOT = Path(_ROOT)


def _state_path(run_id: str) -> Path:
    return BGW / "state" / f"{run_id}.json"


def _log_path(run_id: str) -> Path:
    return BGW / "state" / f"{run_id}.log"


def _read_state(path: Path) -> dict:
    with open(path) as f:
        return json.load(f)


def _write_state(path: Path, state: dict) -> None:
    with open(path, "w") as f:
        json.dump(state, f, indent=2)


def _count_csv_rows(path) -> int:
    try:
        with open(path, encoding="utf-8-sig") as f:
            return max(0, sum(1 for _ in f) - 1)
    except (FileNotFoundError, OSError):
        return 0


def _is_cancelled(state_path: Path) -> bool:
    try:
        return _read_state(state_path).get("cancel_requested", False)
    except Exception:
        return False


def _make_fake_csv(raw_path: Path, slug: str) -> None:
    rows = [
        {
            "title": f"Dry Place {i+1} in {slug}",
            "category": "Cafe",
            "categories": "",
            "descriptions": "",
            "address": f"{i+1} Fake St, Singapore",
            "complete_address": '{"postal_code":"427780"}',
            "latitude": "1.317",
            "longitude": "103.903",
            "place_id": f"dry-{slug}-{i+1}",
            "cid": "",
            "link": "",
            "website": "",
            "open_hours": "",
            "status": "",
            "price_range": "",
            "review_rating": "4.5",
            "review_count": "10",
            "reviews_per_rating": "",
            "about": "",
            "reservations": "",
            "order_online": "",
            "menu": "",
        }
        for i in range(3)
    ]
    with open(raw_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELD_LIST)
        w.writeheader()
        w.writerows(rows)


def _run_clean(raw_path: Path, clean_path: Path, bbox: list) -> tuple:
    cmd = [
        sys.executable,
        str(BGW / "clean.py"),
        str(raw_path),
        "--out", str(clean_path),
        "--no-area-filter",
        "--bbox", ",".join(str(x) for x in bbox),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT))
    return result.returncode, (result.stdout + result.stderr).strip()


def run(state_path: Path) -> None:
    state = _read_state(state_path)
    run_id = state["run_id"]
    today = date.today().isoformat()

    log_file = _log_path(run_id)
    log_file.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=str(log_file),
        level=logging.INFO,
        format="%(asctime)s %(message)s",
        datefmt="%H:%M:%S",
    )
    log = logging.getLogger("runner")

    area_slugs = state["area_slugs"]
    keyword_slugs = state.get("keyword_slugs", [])
    custom_keywords = state.get("custom_keywords", [])
    depth = state.get("depth", 2)
    pause_minutes = state.get("pause_minutes", 15)
    dry_run = state.get("dry_run", False)

    area_states = [
        {"slug": slug, "status": "pending", "rows_read": 0, "rows_kept": 0,
         "lat": None, "lon": None, "bbox": None, "out_path": None}
        for slug in area_slugs
    ]
    state["area_states"] = area_states
    state["status"] = "running"
    state["output_paths"] = []
    _write_state(state_path, state)
    log.info("Run %s started — %d area(s), dry_run=%s", run_id, len(area_slugs), dry_run)

    BGW_RAW = BGW / "raw"
    BGW_CLEAN = BGW / "clean"
    BGW_OUTPUT = BGW / "output"
    for d in (BGW_RAW, BGW_CLEAN, BGW_OUTPUT):
        d.mkdir(parents=True, exist_ok=True)

    keywords = []
    for slug in keyword_slugs:
        try:
            keywords.append(Keyword.from_slug(slug).text)
        except KeyError:
            log.warning("Unknown keyword slug %r — skipped", slug)
    keywords.extend(kw.strip() for kw in custom_keywords if kw.strip())

    for i, as_ in enumerate(area_states):
        slug = as_["slug"]

        if _is_cancelled(state_path):
            state["status"] = "cancelled"
            _write_state(state_path, state)
            log.info("Cancelled before area %s", slug)
            return

        as_["status"] = "running"
        state["area_states"] = area_states
        _write_state(state_path, state)
        log.info("[%s] starting", slug)

        try:
            area = Area.from_slug(slug)
        except KeyError:
            log.error("[%s] unknown area slug", slug)
            as_["status"] = "failed"
            state["area_states"] = area_states
            _write_state(state_path, state)
            continue

        if dry_run:
            lat, lon = "1.3176", "103.8923"
            bbox = ["1.3000", "1.3350", "103.8700", "103.9150"]
            log.info("[%s] dry run — using fake geocode", slug)
        else:
            geo = geocode(area.query, with_bbox=True)
            if geo is None:
                log.error("[%s] geocode failed for %r", slug, area.query)
                as_["status"] = "failed"
                state["area_states"] = area_states
                _write_state(state_path, state)
                continue
            lat, lon, raw_bbox = geo
            bbox = raw_bbox if raw_bbox else [
                str(float(lat) - 0.03), str(float(lat) + 0.03),
                str(float(lon) - 0.03), str(float(lon) + 0.03),
            ]
            log.info("[%s] geocoded: lat=%s lon=%s", slug, lat, lon)

        as_["lat"] = lat
        as_["lon"] = lon
        as_["bbox"] = bbox
        state["area_states"] = area_states
        _write_state(state_path, state)

        raw_path = BGW_RAW / f"{slug}-{today}.csv"
        # Write directly to output/ using the area's display label as the filename.
        clean_path = BGW_OUTPUT / f"{area.label} {today}.csv"

        if dry_run:
            _make_fake_csv(raw_path, slug)
            log.info("[%s] wrote fake raw CSV: %s", slug, raw_path.name)
        else:
            with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as kf:
                kf.write("\n".join(keywords))
                kw_file = kf.name
            try:
                cmd = [
                    sys.executable,
                    str(ROOT / "scripts" / "scrape.py"),
                    "--keywords-file", kw_file,
                    "--city", area.query,
                    "--country", "sg",
                    "--lang", "en",
                    "--depth", str(depth),
                    "--no-email",
                    "--no-socials",
                    "--reviews", "1",
                    "--fields", FIELDS,
                    "--max-time", "3000",
                    "--out", str(raw_path),
                ]
                log.info("[%s] running scrape (depth=%d)", slug, depth)
                # Stream scrape.py output line-by-line so the SSE log updates in real time.
                # PYTHONUNBUFFERED forces scrape.py to flush stdout after each print().
                env = os.environ.copy()
                env["PYTHONUNBUFFERED"] = "1"
                proc = subprocess.Popen(
                    cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    text=True, bufsize=1, cwd=str(ROOT), env=env,
                )
                rate_limited = False
                with proc.stdout:
                    for raw_line in proc.stdout:
                        line = raw_line.rstrip("\n")
                        if not line.strip():
                            continue
                        log.info("[%s] scrape: %s", slug, line)
                        if any(m in line.lower() for m in RATE_MARKERS):
                            rate_limited = True
                proc.wait()

                if rate_limited:
                    log.error("[%s] Google rate-limited — stopping run", slug)
                    as_["status"] = "failed"
                    state["area_states"] = area_states
                    state["status"] = "stopped: Google rate-limited, wait 24h"
                    _write_state(state_path, state)
                    return

                if proc.returncode != 0:
                    # Exit 1 is sometimes a warning (e.g. reviews pass incomplete).
                    # Only treat as fatal if no output file was produced.
                    if not raw_path.exists() or _count_csv_rows(raw_path) == 0:
                        log.error("[%s] scrape exited %d with no output — stopping", slug, proc.returncode)
                        as_["status"] = "failed"
                        state["area_states"] = area_states
                        state["status"] = f"stopped: scrape failed (exit {proc.returncode})"
                        _write_state(state_path, state)
                        return
                    log.warning("[%s] scrape exited %d but produced rows — continuing", slug, proc.returncode)

                log.info("[%s] scrape done", slug)
            finally:
                try:
                    os.unlink(kw_file)
                except OSError:
                    pass

        raw_rows = _count_csv_rows(raw_path)
        as_["rows_read"] = raw_rows
        log.info("[%s] raw rows: %d", slug, raw_rows)

        rc, clean_out = _run_clean(raw_path, clean_path, bbox)
        log.info("[%s] clean: %s", slug, clean_out)

        clean_rows = _count_csv_rows(clean_path)
        as_["rows_kept"] = clean_rows
        as_["out_path"] = str(clean_path)
        as_["status"] = "done"
        state["area_states"] = area_states
        state["output_paths"].append({"label": area.label, "slug": slug, "path": str(clean_path), "rows": clean_rows})
        _write_state(state_path, state)
        log.info("[%s] kept %d rows → %s", slug, clean_rows, clean_path.name)

        try:
            raw_path.unlink()
            log.info("[%s] raw file deleted", slug)
        except OSError:
            pass

        if i < len(area_states) - 1:
            log.info("Pausing %d minutes before next area", pause_minutes)
            elapsed = 0
            interval = 5
            total = pause_minutes * 60
            while elapsed < total:
                if _is_cancelled(state_path):
                    state["status"] = "cancelled"
                    _write_state(state_path, state)
                    log.info("Cancelled during pause")
                    return
                time.sleep(interval)
                elapsed += interval

    done_areas = [p for p in state["output_paths"] if Path(p["path"]).exists()]
    log.info("Run complete — %d area(s) saved to output/", len(done_areas))
    for p in done_areas:
        log.info("  %s → %s (%d rows)", p["label"], Path(p["path"]).name, p["rows"])

    state["status"] = "done"
    _write_state(state_path, state)
    log.info("Run %s complete", run_id)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True, help="path to state JSON")
    a = ap.parse_args()
    run(Path(a.config))


if __name__ == "__main__":
    main()
