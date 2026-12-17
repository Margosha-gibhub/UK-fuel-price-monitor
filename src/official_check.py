"""Check website prices against the official UK government Fuel Finder CSV.

The government publishes one CSV with current prices for every UK station
(updated about twice a day). We download it, keep only our 30 stations
(matched by their official node_id) and compare with the latest
petrolprices.co.uk price for the same station.

Output (appended on every run):
  data/official/official_e10.csv   official E10 price for our 30 stations
  data/official/price_check.csv    website price vs official price, per station
If the download fails, the reason is logged and the run continues.
"""
import csv
import io
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
STATIONS_FILE = ROOT / "config" / "stations.csv"
WEBSITE_FILE = ROOT / "data" / "raw" / "e10_prices.csv"
OFFICIAL_FILE = ROOT / "data" / "official" / "official_e10.csv"
CHECK_FILE = ROOT / "data" / "official" / "price_check.csv"
STATUS_FILE = ROOT / "data" / "official" / "download_log.csv"

OFFICIAL_URL = "https://www.fuel-finder.service.gov.uk/internal/v1.0.2/csv/get-latest-fuel-prices-csv"
HEADERS = {"User-Agent": "UK-fuel-price-monitor (student project; github.com/OleksaInsights/UK-fuel-price-monitor)"}
TOLERANCE_PENCE = 0.05


def append(path, df):
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, mode="a", header=not path.exists(), index=False)


def log(now, status, detail=""):
    append(STATUS_FILE, pd.DataFrame([{"checked_utc": now, "status": status, "detail": detail}]))
    print(f"Official CSV: {status} {detail}")


def main():
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    try:
        resp = requests.get(OFFICIAL_URL, headers=HEADERS, timeout=120)
        resp.raise_for_status()
        official = pd.read_csv(io.StringIO(resp.text), low_memory=False)
    except Exception as exc:
        log(now, "download_failed", str(exc)[:300])
        return

    stations = pd.read_csv(STATIONS_FILE, dtype=str)
    mine = official[official["forecourts.node_id"].isin(stations["official_node_id"])]
    out = pd.DataFrame({
        "checked_utc": now,
        "official_node_id": mine["forecourts.node_id"],
        "official_brand": mine["forecourts.brand_name"],
        "official_postcode": mine["forecourts.location.postcode"],
        "official_e10_pence": mine["forecourts.fuel_price.E10"],
        "official_price_submitted": mine["forecourts.price_submission_timestamp.E10"],
    })
    out = stations[["station_no", "official_node_id"]].merge(out, on="official_node_id", how="left")
    append(OFFICIAL_FILE, out)
    log(now, "ok", f"{out['official_e10_pence'].notna().sum()} of {len(stations)} stations")

    if not WEBSITE_FILE.exists():
        return
    web = pd.read_csv(WEBSITE_FILE, dtype={"official_node_id": str})
    latest = web[web["collection_datetime_utc"] == web["collection_datetime_utc"].max()]
    cmp = latest[["station_no", "brand", "postcode", "official_node_id",
                  "collection_datetime_utc", "price_per_litre_pence"]].merge(
        out[["official_node_id", "official_e10_pence", "official_price_submitted", "checked_utc"]],
        on="official_node_id", how="left")
    diff = cmp["price_per_litre_pence"] - cmp["official_e10_pence"]
    cmp["difference_pence"] = diff.round(2)
    cmp["match"] = diff.abs().le(TOLERANCE_PENCE).map({True: "same", False: "different"})
    cmp.loc[diff.isna(), "match"] = "missing"
    append(CHECK_FILE, cmp)
    print(cmp["match"].value_counts().to_string())


if __name__ == "__main__":
    main()
