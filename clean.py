#!/usr/bin/env python3
"""Clean a Google Maps Scraper Kit CSV for Bored Go Where.

- drops review text and contact columns (user_reviews, phone, emails, socials)
- keeps only places in the POC area: postal sector 42-48, or borough Bedok / Marine Parade
- drops permanently closed places and duplicates (by place_id)
- writes <input>-clean.csv next to the input and prints counts only

Usage: python3 sg-location-scraper/clean.py sg-location-scraper/east-cafe-joochiat.csv [more.csv ...] --out sg-location-scraper/east-places.csv
       python3 sg-location-scraper/clean.py file.csv --bbox 1.3,1.35,103.85,103.95 --no-area-filter
"""
import argparse, csv, json, sys

DROP = {"user_reviews", "user_reviews_extended", "phone", "emails", "email_host",
        "instagram", "facebook", "linkedin", "tiktok", "youtube", "x"}
SECTORS = set(range(42, 49))
BOROUGHS = {"bedok", "marine parade"}


def in_area(row):
    try:
        addr = json.loads(row.get("complete_address") or "{}")
    except json.JSONDecodeError:
        addr = {}
    pc = (addr.get("postal_code") or "").strip()
    if len(pc) == 6 and pc.isdigit() and int(pc[:2]) in SECTORS:
        return True
    return (addr.get("borough") or "").strip().lower() in BOROUGHS


def in_bbox(row, bbox, margin=0.0027):
    try:
        lat = float(row.get("latitude") or "")
        lon = float(row.get("longitude") or "")
    except (ValueError, TypeError):
        return False
    s, n, w, e = bbox
    return (s - margin) <= lat <= (n + margin) and (w - margin) <= lon <= (e + margin)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--out")
    ap.add_argument("--bbox", help="south,north,west,east — keep rows inside with 300 m margin")
    ap.add_argument("--no-area-filter", action="store_true", dest="no_area_filter",
                    help="skip the postal/borough area filter")
    a = ap.parse_args()

    bbox = None
    if a.bbox:
        parts = [float(x) for x in a.bbox.split(",")]
        if len(parts) != 4:
            sys.exit("--bbox requires exactly four comma-separated floats: south,north,west,east")
        bbox = tuple(parts)

    use_area = not a.no_area_filter and bbox is None
    use_bbox = bbox is not None
    filter_label = "outside bbox" if use_bbox else "outside area"

    csv.field_size_limit(sys.maxsize)
    rows, seen, n_in, n_area, n_closed, n_dup = [], set(), 0, 0, 0, 0
    cols = None
    for path in a.inputs:
        with open(path, newline="", encoding="utf-8-sig") as f:
            r = csv.DictReader(f)
            keep = [c for c in r.fieldnames if c not in DROP]
            cols = cols or keep
            for row in r:
                n_in += 1
                if use_area and not in_area(row):
                    n_area += 1; continue
                if use_bbox and not in_bbox(row, bbox):
                    n_area += 1; continue
                if "permanently closed" in (row.get("status") or "").lower():
                    n_closed += 1; continue
                key = row.get("place_id") or row.get("cid") or row.get("title")
                if key in seen:
                    n_dup += 1; continue
                seen.add(key)
                rows.append({c: row.get(c, "") for c in cols})
    out = a.out or a.inputs[0].rsplit(".", 1)[0] + "-clean.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader(); w.writerows(rows)
    print(f"read {n_in} | {filter_label} {n_area} | closed {n_closed} | duplicates {n_dup} | kept {len(rows)}")
    print(f"wrote {out} ({len(cols)} columns; review text and contact columns removed)")


if __name__ == "__main__":
    main()
