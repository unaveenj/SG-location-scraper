"""Merge scraped CSVs from raw/ and output/ into one master CSV.

Keeps a manifest (master/merged_files.json) of every file already merged,
with its SHA-256, so re-running only merges new files. A file whose name
was merged before but whose content changed is reported and skipped
unless --remerge-changed is passed.

Usage:
    python3 merge_master.py              # merge new files
    python3 merge_master.py --dry-run    # show what would be merged
    python3 merge_master.py --remerge-changed
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from datetime import datetime, date
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE_DIRS = [HERE / "raw", HERE / "output"]
MASTER_DIR = HERE / "master"
MASTER_CSV = MASTER_DIR / "places_master.csv"
MANIFEST = MASTER_DIR / "merged_files.json"

META_COLS = ["area", "scraped_date", "first_seen", "last_seen", "source_files"]
DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})")

csv.field_size_limit(10**9)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def area_and_date(path: Path) -> tuple[str, str]:
    stem = path.stem
    m = DATE_RE.search(stem)
    if m:
        d = m.group(1)
        area = stem[: m.start()]
    else:
        d = date.fromtimestamp(path.stat().st_mtime).isoformat()
        area = stem
    area = re.sub(r"[-_ ]+", " ", area).strip().title()
    return area, d


def load_manifest() -> dict:
    if MANIFEST.exists():
        return json.loads(MANIFEST.read_text())
    return {"files": {}}


def load_master() -> tuple[list[str], dict[str, dict]]:
    if not MASTER_CSV.exists():
        return [], {}
    with MASTER_CSV.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        return list(reader.fieldnames or []), {r["place_id"]: r for r in reader}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--remerge-changed", action="store_true")
    args = ap.parse_args()

    manifest = load_manifest()
    done = manifest["files"]
    cols, master = load_master()
    data_cols = [c for c in cols if c not in META_COLS]

    candidates = sorted(p for d in SOURCE_DIRS if d.exists() for p in d.glob("*.csv"))
    todo, skipped, changed = [], [], []
    for p in candidates:
        key = str(p.relative_to(HERE))
        digest = sha256(p)
        prev = done.get(key)
        if prev is None:
            todo.append((p, key, digest))
        elif prev["sha256"] == digest:
            skipped.append(key)
        elif args.remerge_changed:
            todo.append((p, key, digest))
        else:
            changed.append(key)

    print(f"Already merged ({len(skipped)}): " + (", ".join(skipped) or "none"))
    if changed:
        print(f"Changed since last merge, skipped ({len(changed)}): {', '.join(changed)}"
              "\n  -> re-run with --remerge-changed to include them")
    print(f"New to merge ({len(todo)}): " + (", ".join(k for _, k, _ in todo) or "none"))
    if not todo or args.dry_run:
        return

    # Oldest scrape first, so newer scrapes overwrite older values.
    todo.sort(key=lambda t: area_and_date(t[0])[1])
    for p, key, digest in todo:
        area, scraped = area_and_date(p)
        with p.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for c in reader.fieldnames or []:
                if c not in data_cols:
                    data_cols.append(c)
            n_rows = n_new = n_updated = 0
            for row in reader:
                pid = (row.get("place_id") or "").strip()
                if not pid:
                    continue
                n_rows += 1
                existing = master.get(pid)
                if existing is None:
                    rec = dict(row)
                    rec.update(area=area, scraped_date=scraped, first_seen=scraped,
                               last_seen=scraped, source_files=key)
                    master[pid] = rec
                    n_new += 1
                    continue
                n_updated += 1
                newer = scraped >= existing.get("scraped_date", "")
                for c, v in row.items():
                    # Never blank a field with an empty value (e.g. output/
                    # files have no user_reviews column filled).
                    if v and (newer or not existing.get(c)):
                        existing[c] = v
                if newer:
                    existing["scraped_date"] = scraped
                    existing["last_seen"] = max(existing.get("last_seen", ""), scraped)
                    existing["area"] = existing.get("area") or area
                existing["first_seen"] = min(existing.get("first_seen") or scraped, scraped)
                files = [s for s in existing.get("source_files", "").split(";") if s]
                if key not in files:
                    files.append(key)
                existing["source_files"] = ";".join(files)
        done[key] = {
            "sha256": digest,
            "merged_at": datetime.now().isoformat(timespec="seconds"),
            "area": area,
            "scraped_date": scraped,
            "rows": n_rows,
            "new_places": n_new,
            "updated_places": n_updated,
        }
        print(f"  merged {key}: {n_rows} rows, {n_new} new, {n_updated} already in master")

    MASTER_DIR.mkdir(exist_ok=True)
    out_cols = data_cols + META_COLS
    tmp = MASTER_CSV.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=out_cols, extrasaction="ignore")
        w.writeheader()
        for rec in sorted(master.values(), key=lambda r: (r.get("area", ""), r.get("title", ""))):
            w.writerow(rec)
    tmp.replace(MASTER_CSV)
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Master now has {len(master)} unique places -> {MASTER_CSV.relative_to(HERE)}")


if __name__ == "__main__":
    main()
