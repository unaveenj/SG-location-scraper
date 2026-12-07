from __future__ import annotations
import csv, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent.parent  # kit root
PYTHON = str(ROOT / ".venv" / "bin" / "python")
CLEAN = str(ROOT / "sg-location-scraper" / "clean.py")

FIXTURE_ROWS = """\
title,category,categories,descriptions,address,complete_address,latitude,longitude,place_id,cid,link,website,open_hours,status,price_range,review_rating,review_count,reviews_per_rating,about,reservations,order_online,menu,user_reviews,phone,emails
In Bbox Cafe,Cafe,,,123 Test St,"{""postal_code"":""427780""}",1.317,103.903,pid1,,,,,,,4.5,100,,,,,,review text here,91234567,
Out Bbox Cafe,Cafe,,,456 Test St,"{""postal_code"":""999999""}",1.500,104.100,pid2,,,,,,,4.0,50,,,,,,,,
Closed Cafe,Cafe,,,789 Test St,"{""postal_code"":""427780""}",1.317,103.903,pid3,,,,,"permanently closed",,3.0,20,,,,,,,,
Dupe Cafe,Cafe,,,111 Test St,"{""postal_code"":""427780""}",1.317,103.903,pid1,,,,,,,4.1,30,,,,,,,,
"""


def _write_fixture(tmp_path: Path) -> Path:
    p = tmp_path / "fixture.csv"
    p.write_text(FIXTURE_ROWS, encoding="utf-8")
    return p


def _run_clean(fixture: Path, out: Path, extra_args=None):
    cmd = [PYTHON, CLEAN, str(fixture), "--out", str(out)]
    if extra_args:
        cmd.extend(extra_args)
    return subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT))


def _read_csv(path: Path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_bbox_filter(tmp_path):
    fixture = _write_fixture(tmp_path)
    out = tmp_path / "out.csv"
    result = _run_clean(fixture, out, ["--bbox", "1.3,1.35,103.85,103.95", "--no-area-filter"])
    assert result.returncode == 0, result.stderr
    rows = _read_csv(out)
    # pid2 outside bbox, pid3 closed, pid1 dupe → only first pid1 kept
    assert len(rows) == 1
    assert rows[0]["place_id"] == "pid1"


def test_review_text_removed(tmp_path):
    fixture = _write_fixture(tmp_path)
    out = tmp_path / "out.csv"
    _run_clean(fixture, out, ["--bbox", "1.3,1.35,103.85,103.95", "--no-area-filter"])
    rows = _read_csv(out)
    assert len(rows) > 0
    assert "user_reviews" not in rows[0]


def test_phone_removed(tmp_path):
    fixture = _write_fixture(tmp_path)
    out = tmp_path / "out.csv"
    _run_clean(fixture, out, ["--bbox", "1.3,1.35,103.85,103.95", "--no-area-filter"])
    rows = _read_csv(out)
    assert len(rows) > 0
    assert "phone" not in rows[0]


def test_closed_dropped(tmp_path):
    fixture = _write_fixture(tmp_path)
    out = tmp_path / "out.csv"
    _run_clean(fixture, out, ["--bbox", "1.3,1.35,103.85,103.95", "--no-area-filter"])
    rows = _read_csv(out)
    place_ids = [r["place_id"] for r in rows]
    assert "pid3" not in place_ids


def test_dedup_by_place_id(tmp_path):
    fixture = _write_fixture(tmp_path)
    out = tmp_path / "out.csv"
    _run_clean(fixture, out, ["--bbox", "1.3,1.35,103.85,103.95", "--no-area-filter"])
    rows = _read_csv(out)
    place_ids = [r["place_id"] for r in rows]
    assert place_ids.count("pid1") == 1
