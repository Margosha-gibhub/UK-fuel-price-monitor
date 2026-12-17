# UK E10 Fuel Price Monitor

**Business Programming group project, Option C: Automated Market Price Comparison.**

## In one minute: what is this?

Imagine a fuel company manager who wants to know, every morning, what competitors charge for petrol across the UK. Checking 30 petrol stations by hand would take hours. This project does that job automatically.

A small program (we call it **the robot**) runs on GitHub's computers **every 3 hours**, day and night, without anyone pressing a button. Each time, it:

1. visits a public UK fuel-price website (petrolprices.co.uk),
2. reads the current price of **E10 petrol** (normal unleaded) at **30 fixed petrol stations** in England, Scotland, Wales and Northern Ireland,
3. adds those 30 prices, with the date and time, to a spreadsheet file in this repository,
4. tries to double-check them against the official UK government data.

Over days and weeks, the spreadsheet grows into a price history that we can compare: cheapest and most expensive stations, differences between nations and brands, and how much a driver saves by choosing the cheapest station.

## Where do the prices come from?

| Source | What it is | How we use it |
|---|---|---|
| **petrolprices.co.uk** | A public website that shows fuel prices on a map | **Main source.** The robot reads the prices from it every 3 hours. |
| **UK Government Fuel Finder** | The official government service. By law, every UK petrol station must report a price change within 30 minutes. | **Check.** All UK fuel-price websites take their prices from Fuel Finder. We use the official file to verify the website's prices. |

**What happens behind the website:** when you open the petrolprices.co.uk map, the page quietly asks the website's server for a data file listing every station near the postcode, with prices. The robot asks for that same data file directly. That is faster and more reliable than reading the visible page.

**Known limitation:** the official government file can be downloaded by a person from a link sent by email, but it refuses requests from GitHub's computers (error 403, "forbidden"). The robot tries anyway on every run and writes down the result, so the problem is documented.

## What is where in this repository

```
UK-fuel-price-monitor/
├── README.md                     ← this page
├── requirements.txt              ← the Python add-ons the robot needs (requests, pandas)
├── config/
│   └── stations.csv              ← the list of the 30 stations the robot follows
├── src/
│   ├── collect.py                ← the robot: collects website prices
│   └── official_check.py         ← compares them with the official government data
├── data/
│   ├── raw/
│   │   ├── e10_prices.csv        ← THE MAIN DATA: 30 new rows every 3 hours
│   │   └── collection_log.csv    ← one line per run: how many stations were found
│   └── official/
│       ├── download_log.csv      ← one line per run: did the official download work?
│       ├── official_e10.csv      ← official prices for our 30 stations (when the download works)
│       └── price_check.csv       ← website price vs official price (when the download works)
├── notebooks/
│   └── BP_E10_UK_prices_group_project.ipynb  ← Anastasiia Kochkina's source testing and first collection (Google Colab)
└── .github/workflows/
    └── collect.yml               ← the timetable: tells GitHub to run the robot every 3 hours
```

### What each file does, in plain words

**`config/stations.csv`: the shopping list.** One row per station: its number (1–30), nation, the postcode used to search for it, brand, the station's own postcode, its position on the map, and its ID in the government system. The robot follows exactly these 30 stations every time, so prices can be compared fairly over time.

**`src/collect.py`: the robot.** Step by step:
1. Reads the list of 30 stations.
2. For each of the 12 search postcodes (for example M1 1AE in Manchester), asks petrolprices.co.uk for all stations within 10 miles. This gives about 20–220 stations per postcode.
3. From those results, picks out our stations by matching postcode and brand.
4. Writes 30 new rows to `data/raw/e10_prices.csv`, one per station, with the price.
5. Writes one summary line to `data/raw/collection_log.csv`, for example "30 of 30 found, 0 errors".

It waits 3 seconds between requests so it doesn't overload the website. If one search fails, it keeps going with the others and writes the error into the log.

**`src/official_check.py`: the checker.** Tries to download the official government file, keeps only our 30 stations, and puts the website price next to the official price, marked "same", "different" or "missing". If the download is refused, it notes this in `data/official/download_log.csv` and stops without breaking anything.

**`.github/workflows/collect.yml`: the alarm clock.** Tells GitHub to start a fresh computer every 3 hours, install Python, run the robot and the checker, and save the new data back into this repository. You can see every run under the **Actions** tab. To run it immediately, open Actions → "Collect E10 prices" → **Run workflow**.

**`notebooks/BP_E10_UK_prices_group_project.ipynb`: how it started.** Anastasiia Kochkina's Google Colab notebook. Part 1 tests five UK fuel websites to see which can be read automatically. Part 2 collects the first 30 station prices. See the next section.

## How the 30 stations were chosen

Anastasiia Kochkina first tested five UK fuel-price websites (fuel-finder.uk, confused.com, petrolprices.co.uk, petrolpal.co.uk, fuel-prices.eu). fuel-finder.uk blocked automated access. The other four returned prices. She chose **petrolprices.co.uk** as the source.

Her script found **221 stations** around a single postcode (M1 1AE, Manchester, within a 10-mile radius). The project needs about 20 stations for the UK, so she spread the sample across the four UK nations:

| Nation | Stations |
|---|---|
| England | 8 |
| Scotland | 8 |
| Wales | 7 |
| Northern Ireland | 7 |
| **Total** | **30** |

Her script searched city postcodes in each nation and **randomly selected at most 3 stations per postcode**. Her first run (17 Dec 2026) picked 30 stations around 12 postcodes: Manchester, Newcastle, Leeds, Glasgow, Edinburgh, Dundee, Newport, Bangor, Wrexham, Ballymena, Lisburn and Newry. They cover 13 brands, including Shell, BP, Esso, Texaco, Tesco, Sainsbury's, Asda, JET, Maxol, Applegreen and Circle K.

The robot now **keeps exactly these 30 stations** on every run. Picking new random stations each time would make it impossible to tell whether a price changed or the station did. Each station was also matched to its official government ID using the Fuel Finder file of 16 Dec 2026.

## What is in the main data file (`data/raw/e10_prices.csv`)

| Column | Meaning |
|---|---|
| collection_datetime_utc | When the robot collected the price (UTC = UK winter time) |
| station_no | Station number 1–30 (same as in `config/stations.csv`) |
| station_name, brand | Station name and brand |
| location, postcode | Address and postcode |
| country | England, Scotland, Wales or Northern Ireland |
| fuel_type | Always E10 |
| price_per_litre_pence | Price in pence per litre, e.g. 144.9 |
| price_per_litre_gbp | The same price in pounds, e.g. 1.449 |
| price_last_reported | When the station last reported this price to the government |
| source, source_url | The website and the exact address the robot asked |
| official_node_id | The station's ID in the government Fuel Finder system |
| status | ok = price found · no_price = station found but no E10 price · not_found = station missing that run |

## Running it on your own computer (optional)

You don't need to. GitHub runs it automatically. To try it yourself:
```bash
pip install -r requirements.txt
python src/collect.py
python src/official_check.py
```

## Good practice we follow

- **Polite:** only 12 small requests every 3 hours, with a 3-second pause between them. The robot identifies itself honestly as this student project.
- **Allowed:** the website's robots.txt (its rules for robots) does not forbid these pages.
- **No personal data:** only public station prices and addresses.
- **Fair:** all 30 stations are always shown, with no brand favoured, as the Fuel Finder data terms require.
