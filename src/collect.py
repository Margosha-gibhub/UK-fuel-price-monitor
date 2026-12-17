"""Collect E10 petrol prices for the 30 locked UK stations.

Source: petrolprices.co.uk. Its map page loads station data from
/api/fuel-search.php (JSON), which we read with `requests`.
The 30 stations are fixed in config/stations.csv, so every run tracks
exactly the same stations and prices can be compared over time.

Output (appended on every run):
  data/raw/e10_prices.csv       one row per station per run
  data/raw/collection_log.csv   one row per run (how many stations were found)
"""
import csv
import math
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
STATIONS_FILE = ROOT / "config" / "stations.csv"
PRICES_FILE = ROOT / "data" / "raw" / "e10_prices.csv"
LOG_FILE = ROOT / "data" / "raw" / "collection_log.csv"

SOURCE = "https://www.petrolprices.co.uk"
API_URL = SOURCE + "/api/fuel-search.php"
FUEL = "E10"
RADIUS_MILES = 10
PAUSE_SECONDS = 3  # polite pause between requests (12 requests per run)
HEADERS = {
    "User-Agent": "UK-fuel-price-monitor (student project; github.com/OleksaInsights/UK-fuel-price-monitor)",
    "Accept": "application/json",
}

PRICE_COLUMNS = [
    "collection_datetime_utc", "station_no", "station_name", "brand", "location",
    "postcode", "country", "fuel_type", "price_per_litre_pence", "price_per_litre_gbp",
    "price_last_reported", "source", "source_url", "official_node_id", "status",
]
LOG_COLUMNS = ["collection_datetime_utc", "stations_expected", "stations_found",
               "searches_ok", "searches_failed", "errors"]


def norm(text):
    return "".join(str(text or "").upper().split())


def distance_km(lat1, lon1, lat2, lon2):
    """Straight-line distance between two map points (haversine)."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def load_stations():
    with open(STATIONS_FILE, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def search(postcode):
    params = {"location": postcode, "lat": "", "lon": "", "fuel_type": FUEL,
              "radius": RADIUS_MILES, "brand": "", "map_provider": "auto"}
    resp = requests.get(API_URL, params=params, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    return resp.json().get("stations", []), resp.url


def find_station(wanted, results):
    """Match by postcode + brand; if the brand label changed, fall back to the
    station at the same map point (within 200 m)."""
    same_pc = [s for s in results if norm(s.get("postcode")) == norm(wanted["postcode"])]
    exact = [s for s in same_pc if norm(s.get("brand")) == norm(wanted["brand"])]
    if exact:
        return exact[0]
    lat, lon = float(wanted["latitude"]), float(wanted["longitude"])
    near = [s for s in same_pc if s.get("latitude") and s.get("longitude")
            and distance_km(lat, lon, float(s["latitude"]), float(s["longitude"])) < 0.2]
    return near[0] if near else None


def append_rows(path, columns, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    new_file = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        if new_file:
            writer.writeheader()
        writer.writerows(rows)


def main():
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    stations = load_stations()
    results, urls, errors = {}, {}, []

    for postcode in dict.fromkeys(s["search_postcode"] for s in stations):
        try:
            results[postcode], urls[postcode] = search(postcode)
            print(f"{postcode}: {len(results[postcode])} stations in {RADIUS_MILES} miles")
        except Exception as exc:  # keep going: one failed search must not stop the run
            results[postcode], urls[postcode] = [], ""
            errors.append(f"{postcode}: {exc}")
            print(f"{postcode}: FAILED ({exc})")
        time.sleep(PAUSE_SECONDS)

    rows, found = [], 0
    for wanted in stations:
        hit = find_station(wanted, results[wanted["search_postcode"]])
        price = hit.get("prices", {}).get(FUEL) if hit else None
        if hit and price:
            found += 1
        rows.append({
            "collection_datetime_utc": now,
            "station_no": wanted["station_no"],
            "station_name": hit.get("name", "") if hit else "",
            "brand": wanted["brand"],
            "location": hit.get("address", "") if hit else "",
            "postcode": wanted["postcode"],
            "country": wanted["country"],
            "fuel_type": FUEL,
            "price_per_litre_pence": price if price else "",
            "price_per_litre_gbp": round(price / 100, 4) if price else "",
            "price_last_reported": hit.get("price_last_reported", "") if hit else "",
            "source": SOURCE,
            "source_url": urls[wanted["search_postcode"]],
            "official_node_id": wanted["official_node_id"],
            "status": "ok" if price else ("no_price" if hit else "not_found"),
        })

    append_rows(PRICES_FILE, PRICE_COLUMNS, rows)
    ok = sum(1 for p in results if urls[p])
    append_rows(LOG_FILE, LOG_COLUMNS, [{
        "collection_datetime_utc": now, "stations_expected": len(stations),
        "stations_found": found, "searches_ok": ok,
        "searches_failed": len(results) - ok, "errors": " | ".join(errors),
    }])
    print(f"Saved {found}/{len(stations)} station prices at {now}")
    if found == 0:
        raise SystemExit("No prices collected - check collection_log.csv")


if __name__ == "__main__":
    main()
