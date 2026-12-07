# Folder structure: using SG Location Scraper with the Google Maps Scraper Kit

SG Location Scraper is an add-on, not a standalone tool. It runs the scrapes through the
[Google Maps Scraper Kit](https://github.com/Mahanaicoach/google-maps-scraper-kit) by Mahan
([@Mahanaicoach](https://github.com/Mahanaicoach)), so the two must sit in a fixed layout on disk.

## The one rule

**Clone this repository inside the kit's folder, under the name `sg-location-scraper`.**

`server.py` and `runner.py` treat their parent folder as the kit's root. From there they run
`scripts/engine.py` and `scripts/scrape.py`, and import `geocode` from `scripts/scrape.py`.
They look nowhere else.

## Correct layout

```
google-maps-scraper-kit/                 ← repo 1: the original kit (git clone of Mahanaicoach/google-maps-scraper-kit)
│
├── engine/                              ← kit: Google Maps engine (REST API, localhost:8080)
├── scripts/
│   ├── engine.py                        ← kit: start / stop / status  ← called by server.py
│   └── scrape.py                        ← kit: runs a scrape job      ← called by runner.py
├── .engine/                             ← kit: engine jobs, logs, downloaded Chrome (created at runtime)
├── .env                                 ← kit: optional settings, e.g. SCRAPER_PORT (you create it from .env.example)
├── .venv/                               ← your Python virtual environment (shared by both)
├── LICENSE, CREDITS.md, SETUP.md, …     ← kit files: leave them untouched
│
└── sg-location-scraper/                 ← repo 2: THIS repository (git clone of unaveenj/SG-location-scraper)
    ├── server.py                        ← web GUI on http://localhost:8501
    ├── runner.py                        ← runs one scrape per area through the kit
    ├── clean.py                         ← cleans each area's raw CSV
    ├── catalog.py                       ← Singapore areas and keywords
    ├── merge_master.py                  ← merges results into one master CSV
    ├── templates/index.html             ← GUI page
    ├── tests/                           ← pytest tests
    ├── requirements.txt
    ├── README.md, LICENSE
    ├── docs/FOLDER_STRUCTURE.md         ← this file
    │
    │   ── created when you run it, git-ignored, never commit ──
    ├── raw/                             ← per-area CSVs straight from the kit
    ├── clean/                           ← per-area CSVs after clean.py
    ├── output/                          ← final per-area CSVs, kept
    ├── master/
    │   ├── places_master.csv            ← every place, deduplicated by place_id
    │   └── merged_files.json            ← which files are already merged
    └── state/                           ← run state (*.json) and logs (*.log)
```

### Who owns what

| Path | Comes from | Updated with | Commit it? |
|---|---|---|---|
| `google-maps-scraper-kit/*` (except the folders below) | The kit's repo | `git pull` in the kit folder | No: it's not your repo |
| `google-maps-scraper-kit/.venv/`, `.env`, `.engine/` | Created on your machine | — | Never |
| `sg-location-scraper/*` code and docs | This repo | `git pull` in `sg-location-scraper/` | Yes, to this repo |
| `sg-location-scraper/raw/ clean/ output/ master/ state/` | Created by runs | — | **Never** (scraped Google data) |

## Setting it up from scratch

```bash
# 1. The kit
git clone https://github.com/Mahanaicoach/google-maps-scraper-kit.git
cd google-maps-scraper-kit

# 2. This add-on, inside the kit, with this exact folder name
git clone https://github.com/unaveenj/SG-location-scraper.git sg-location-scraper

# 3. Stop the kit's git from listing the add-on as an untracked folder
echo "sg-location-scraper/" >> .git/info/exclude

# 4. One virtual environment at the kit root, used by both
python3 -m venv .venv
source .venv/bin/activate
pip install -r sg-location-scraper/requirements.txt

# 5. Check the layout and the engine
ls scripts/scrape.py scripts/engine.py sg-location-scraper/server.py
python3 scripts/engine.py status

# 6. Run
python3 sg-location-scraper/server.py        # GUI at http://localhost:8501
```

Run every command from the **kit's root folder** (`google-maps-scraper-kit/`), as shown above.

## Two nested Git repositories

The add-on folder is its own Git repository inside the kit's repository. They stay separate:

```bash
cd google-maps-scraper-kit && git pull                        # update the kit
cd google-maps-scraper-kit/sg-location-scraper && git pull    # update the add-on
```

- Run `git add`, `commit` and `push` for the add-on **inside** `sg-location-scraper/`. Those commands go to
  `unaveenj/SG-location-scraper`.
- Don't run `git add sg-location-scraper` from the kit's root. Git would record it as a broken
  embedded repository. Step 3 above prevents that.
- If you've changed the kit's own files (for example its `.gitignore`), `git pull` in the kit folder may
  conflict. Use `.git/info/exclude` for local ignores instead.

## Layouts that don't work

| Layout | What happens |
|---|---|
| `~/code/google-maps-scraper-kit/` and `~/code/sg-location-scraper/` side by side | `ModuleNotFoundError: No module named 'scrape'`. The engine buttons fail because `scripts/engine.py` isn't in the parent folder. |
| `google-maps-scraper-kit/SG-location-scraper/` (default clone name) | Works, but the paths in the docs and the kit's ignore rules use `sg-location-scraper`. Clone with the explicit folder name. |
| `google-maps-scraper-kit/tools/sg-location-scraper/` (nested deeper) | Same failure as side by side: the parent folder must be the kit root. |
| Kit files copied into this repo | Unnecessary, and it would mean redistributing the kit. Always clone the kit from its own repository. |

## Kit version

Built and tested against kit commit `afd698e` (`v2.3.2-22-gafd698e`). To pin that exact version:

```bash
cd google-maps-scraper-kit && git checkout afd698e
```

Newer kit versions should work as long as `scripts/scrape.py` keeps its options
(`--depth`, `--reviews`, `--fields`, `--max-time`, `--out`, `--no-email`, `--no-socials`) and its
`geocode()` function.
