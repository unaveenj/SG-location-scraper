# SG Location Scraper

A small web GUI and pipeline for collecting **places of interest in Singapore** (cafes, hawker centres, galleries, parks, bookshops and more), built as an add-on to the [Google Maps Scraper Kit](https://github.com/Mahanaicoach/google-maps-scraper-kit) by **Mahan ([@Mahanaicoach](https://github.com/Mahanaicoach))**.

It was made to seed the place database for *Bored Go Where SG*, an outing planner. You pick Singapore neighbourhoods or planning areas and the types of place you want. It then runs the kit's scraper area by area, cleans the results, and merges every run into one master CSV.

> **This is not a standalone scraper.** All the scraping is done by the Google Maps Scraper Kit and its engine. This project only adds a Singapore-specific UI, area and keyword catalogue, cleaning and merging on top. Please star and support the [original project](https://github.com/Mahanaicoach/google-maps-scraper-kit).

## What it adds to the kit

| Piece | File | What it does |
|---|---|---|
| Web GUI | `server.py`, `templates/index.html` | Start/stop the kit's engine, pick areas and keywords, follow a run's live log, download results. Runs at `http://localhost:8501`. |
| Runner | `runner.py` | Runs the kit's `scripts/scrape.py` once per area, with a pause between areas and rate-limit detection. |
| Catalogue | `catalog.py` | Singapore neighbourhoods and URA planning areas, plus place types (food, culture, shops, outdoors). |
| Cleaner | `clean.py` | Removes review text and contact columns, drops duplicates and permanently closed places, and keeps only results inside the area's bounding box. |
| Master merge | `merge_master.py` | Merges every result CSV into `master/places_master.csv`, dedups by Google `place_id`, and keeps a list of merged files so nothing is merged twice. |

## How it fits together

```
google-maps-scraper-kit/            <- the original kit (clone it first)
├── engine/                         <- the kit's Google Maps engine (REST API on localhost:8080)
├── scripts/scrape.py               <- the kit's scrape script, called by runner.py
├── scripts/engine.py               <- start / stop / status, called by server.py
└── sg-location-scraper/            <- THIS repository, cloned inside the kit
    ├── server.py  runner.py  clean.py  catalog.py  merge_master.py
    ├── raw/  clean/  output/       <- scrape results (git-ignored)
    ├── master/                     <- merged master CSV + merge list (git-ignored)
    └── state/                      <- run state and logs (git-ignored)
```

`runner.py` and `server.py` find the kit through their parent folder, so **this repository must be cloned inside the kit's folder** as `sg-location-scraper/`. **[docs/FOLDER_STRUCTURE.md](docs/FOLDER_STRUCTURE.md)** covers the full layout, which files belong to which repo, how to update both, and the layouts that don't work. The code calls the kit's `scripts/scrape.py` and `scripts/engine.py`, and imports the `geocode` helper from `scripts/scrape.py`. It doesn't copy any of the kit's code.

## Setup

**Requirements:** Python 3.10+, Google Chrome (or another Chromium browser), Git.

```bash
# 1. Get the original kit and follow its own setup guide (SETUP.md)
git clone https://github.com/Mahanaicoach/google-maps-scraper-kit.git
cd google-maps-scraper-kit

# 2. Clone this add-on inside it
git clone https://github.com/unaveenj/SG-location-scraper.git sg-location-scraper

# 3. Create a virtual environment and install this add-on's dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r sg-location-scraper/requirements.txt

# 4. Check the kit's engine works (see the kit's SETUP.md if it doesn't)
python3 scripts/engine.py status

# 5. Start the GUI
python3 sg-location-scraper/server.py
```

Open <http://localhost:8501>.

Built and tested against kit version `v2.3.2-22-gafd698e` (commit `afd698e`). Later kit versions should work as long as `scripts/scrape.py` keeps its command-line options and `geocode()` helper.

The kit's own `.gitignore` doesn't know about this folder. Run `echo "sg-location-scraper/" >> .git/info/exclude` from the kit's root so the kit repo ignores it. See [Two nested Git repositories](docs/FOLDER_STRUCTURE.md#two-nested-git-repositories).

## Using the GUI

| Control | What it does |
|---|---|
| **Engine** | Check, start or stop the kit's scraper engine. |
| **Areas** | Up to 5 Singapore neighbourhoods or planning areas per run. |
| **Keywords** | Types of place to search for. Defaults are pre-selected. |
| **Custom keywords** | One-off search terms for this run only. |
| **Depth** | 1–3 batches of about 20 results per keyword and area. |
| **Pause** | Minutes to wait between areas (minimum 5), to reduce rate-limit risk. |
| **Dry run** | Skips Google and writes fake rows, to test the pipeline. |
| **Run / Cancel** | Start or stop a run. Closing the browser doesn't stop it. |

## Merging results into a master CSV

```bash
python3 sg-location-scraper/merge_master.py --dry-run          # list new vs already-merged files
python3 sg-location-scraper/merge_master.py                    # merge only the new files
python3 sg-location-scraper/merge_master.py --remerge-changed  # also re-merge files edited since
```

- Reads every CSV in `raw/` and `output/` and writes `master/places_master.csv`.
- `master/merged_files.json` records each merged file with its SHA-256, so a file is merged only once. A merged file that changes later is skipped with a warning unless you pass `--remerge-changed`.
- Places are deduplicated by `place_id`. The newest scrape's values win, but an empty value never overwrites existing data.
- Adds the columns `area`, `scraped_date`, `first_seen`, `last_seen` and `source_files`. A place whose `last_seen` stops advancing over several re-scrapes may have closed.

## Adding an area or keyword

Edit `catalog.py`, then run the tests:

```python
EAST_COAST = ("East Coast", AreaGroup.NEIGHBOURHOOD, None)   # inside class Area
WINE_BAR = ("wine bar", KeywordGroup.FOOD, False)            # inside class Keyword
```

```bash
python3 -m pytest sg-location-scraper/tests
```

## Output columns

`title`, `category`, `categories`, `descriptions`, `address`, `complete_address`, `latitude`, `longitude`, `place_id`, `cid`, `link`, `website`, `open_hours`, `status`, `price_range`, `review_rating`, `review_count`, `reviews_per_rating`, `about`, `reservations`, `order_online`, `menu`.

Column names and their JSON layout follow the kit, which kept them from [gosom/google-maps-scraper](https://github.com/gosom/google-maps-scraper). `clean.py` removes review text, phone numbers and email addresses. `status` describes the place at the moment it was scraped (for example "Closes 5 pm"), so don't read it as a permanent status.

## Ground rules

- Keep scraping light: no proxies or grids, at most 5 areas per run, and a pause between areas.
- If a run stops with "Google rate-limited", wait 24 hours before trying again.
- Refresh place data monthly at most.
- **Never commit or publish scraped data.** The `.gitignore` excludes all CSVs and data folders. Scraped content belongs to Google and the reviewers who wrote it, and [Google Maps' terms](https://cloud.google.com/maps-platform/terms) restrict copying and storing it.
- Use it for personal research and prototyping. You are responsible for following Google's terms and the law where you live, including Singapore's PDPA.

## Troubleshooting

- **Port already in use:** the engine's port is taken. Set `SCRAPER_PORT=8081` in the kit's `.env` and restart the engine.
- **Empty `review_count`:** Google sometimes leaves the count out. The scrape didn't fail.
- **Wrong `python3`:** activate the virtual environment first (`source .venv/bin/activate`).
- **`ModuleNotFoundError: scrape`:** this folder isn't inside the kit. See [How it fits together](#how-it-fits-together).

## Credits

All credit for the scraping goes to **Mahan ([@Mahanaicoach](https://github.com/Mahanaicoach))**, the author of the **[Google Maps Scraper Kit](https://github.com/Mahanaicoach/google-maps-scraper-kit)**. The engine, `scripts/scrape.py`, `scripts/engine.py` and the job API this project drives are their work. This repository is only a small Singapore-specific layer on top. If you find it useful, please ⭐ [the original project](https://github.com/Mahanaicoach/google-maps-scraper-kit) and see its [CREDITS.md](https://github.com/Mahanaicoach/google-maps-scraper-kit/blob/master/CREDITS.md) for everyone who contributed to it.

Thanks also to [gosom/google-maps-scraper](https://github.com/gosom/google-maps-scraper) by Georgios Komninos, whose job API and CSV column design live on in the kit, and to [OpenStreetMap / Nominatim](https://nominatim.org/) for geocoding (data © OpenStreetMap contributors).

This project follows the kit's licence, [AGPL-3.0](LICENSE), and isn't affiliated with or endorsed by the kit's author or by Google.
