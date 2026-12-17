"""Clean, validate and summarise the collected E10 prices.

Reads  data/raw/e10_prices.csv and config/brand_types.csv
Writes data/analysis/ :
  validation_report.csv   checks run on the raw data (missing prices, duplicates, ...)
  latest_by_station.csv   newest price of every station, cheapest first
  summary_overall.csv     min / max / average / spread / 50-litre saving, latest run
  summary_by_nation.csv   the same, per UK nation
  summary_by_brand.csv    the same, per brand
  summary_by_brand_type.csv  the same, per brand type
  trend_by_run.csv        average price per run, per nation (prices over time)

No prices are removed or changed ("keep everything as is"): rows without a
price are simply not counted in the averages.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "e10_prices.csv"
TYPES = ROOT / "config" / "brand_types.csv"
OUT = ROOT / "data" / "analysis"
TANK_LITRES = 50


def stats(group):
    p = group["price_per_litre_pence"]
    return pd.Series({
        "stations": p.count(),
        "min_pence": p.min(),
        "max_pence": p.max(),
        "average_pence": round(p.mean(), 1),
        "spread_pence": round(p.max() - p.min(), 1),
        "saving_50l_gbp": round((p.max() - p.min()) * TANK_LITRES / 100, 2),
    })


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    raw = pd.read_csv(RAW)
    types = pd.read_csv(TYPES)
    df = raw.merge(types, on="brand", how="left")
    df["brand_type"] = df["brand_type"].fillna("Unclassified")

    # ---- validation (reported, nothing deleted) ----
    price = df["price_per_litre_pence"]
    checks = {
        "total_rows": len(df),
        "collection_runs": df["collection_datetime_utc"].nunique(),
        "rows_with_price": int(price.notna().sum()),
        "rows_without_price": int(price.isna().sum()),
        "duplicate_rows_same_run_same_station": int(df.duplicated(["collection_datetime_utc", "station_no"]).sum()),
        "prices_outside_100_250p": int(((price < 100) | (price > 250)).sum()),
        "brands_without_type": int((df["brand_type"] == "Unclassified").sum()),
    }
    pd.DataFrame(checks.items(), columns=["check", "value"]).to_csv(OUT / "validation_report.csv", index=False)

    ok = df[price.notna()].copy()
    latest_run = ok["collection_datetime_utc"].max()
    latest = ok[ok["collection_datetime_utc"] == latest_run]

    (latest[["station_no", "station_name", "brand", "brand_type", "country", "postcode",
             "price_per_litre_pence", "collection_datetime_utc"]]
     .sort_values("price_per_litre_pence")
     .to_csv(OUT / "latest_by_station.csv", index=False))

    overall = stats(latest).to_frame().T.astype({"stations": int})
    overall.insert(0, "run_utc", latest_run)
    overall.to_csv(OUT / "summary_overall.csv", index=False)

    for col, name in [("country", "nation"), ("brand", "brand"), ("brand_type", "brand_type")]:
        (latest.groupby(col).apply(stats, include_groups=False)
         .astype({"stations": int}).sort_values("average_pence").reset_index()
         .to_csv(OUT / f"summary_by_{name}.csv", index=False))

    trend = (ok.groupby(["collection_datetime_utc", "country"])["price_per_litre_pence"]
             .mean().round(2).unstack())
    trend["UK"] = ok.groupby("collection_datetime_utc")["price_per_litre_pence"].mean().round(2)
    trend.reset_index().to_csv(OUT / "trend_by_run.csv", index=False)

    print(f"Latest run {latest_run}: {len(latest)} prices, "
          f"average {overall['average_pence'].iloc[0]}p, spread {overall['spread_pence'].iloc[0]}p, "
          f"50 L saving £{overall['saving_50l_gbp'].iloc[0]}")


if __name__ == "__main__":
    main()
