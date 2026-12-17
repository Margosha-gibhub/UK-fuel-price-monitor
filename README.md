# UK E10 Fuel Price Monitor

Business Programming group project (Option C – Automated Market Price Comparison).
A robot collects E10 petrol prices for **30 fixed UK stations** (England, Scotland, Wales, Northern Ireland; 13 brands) **every 3 hours** and checks them against the official UK government data.

## Where the data comes from
1. **petrolprices.co.uk** (main source). Its map page (`map.php?location=<postcode>&fuel_type=E10&radius=10`) loads station data from `/api/fuel-search.php` as JSON. We search 12 city postcodes and pick our 30 stations from the results.
2. **UK Government Fuel Finder CSV** (check). Official prices for every UK station, updated about twice a day. Used to verify the website prices. Website and official prices can differ between the CSV's updates, because the website refreshes more often.

All UK sites show the same underlying data: stations must report prices to Fuel Finder within 30 minutes of a change.

## Files
| Path | What it is |
|---|---|
| `config/stations.csv` | The 30 locked stations: country, search postcode, brand, postcode, map point, official Fuel Finder ID |
| `src/collect.py` | Collects website prices → `data/raw/e10_prices.csv`, run log → `data/raw/collection_log.csv` |
| `src/official_check.py` | Downloads the official CSV → `data/official/official_e10.csv`, comparison → `data/official/price_check.csv`, download log → `data/official/download_log.csv` |
| `.github/workflows/collect.yml` | GitHub Actions schedule: every 3 hours (UTC), plus a manual "Run workflow" button |

## Columns in `data/raw/e10_prices.csv`
collection_datetime_utc, station_no, station_name, brand, location, postcode, country, fuel_type, price_per_litre_pence, price_per_litre_gbp, price_last_reported, source, source_url, official_node_id, status (`ok` / `no_price` / `not_found`)

## Run it yourself
```bash
pip install -r requirements.txt
python src/collect.py
python src/official_check.py
```

## Good-practice rules followed
- 12 small requests per run with a 3-second pause; an honest User-Agent naming this project.
- No personal data; only public station prices.
- robots.txt of petrolprices.co.uk does not disallow these pages.
- Official data is shown for all 30 stations without favouring any supplier (Fuel Finder terms).

## How the 30 stations were chosen
From a colleague's first test run (17 Dec 2026): 2–3 stations near 12 city-centre postcodes (Manchester, Newcastle, Leeds, Glasgow, Edinburgh, Dundee, Newport, Bangor, Wrexham, Ballymena, Lisburn, Newry). They are fixed so every run compares the same stations. Each was matched to its official Fuel Finder ID using the government CSV of 16 Dec 2026.
