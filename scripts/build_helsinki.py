"""Build a retrospective airport-day dataset; not a forecasting feature matrix."""
import os
import json
from pathlib import Path
import pandas as pd

root = Path(os.environ["AERO_ROOT"])
raw = root / "data/raw"

def aviation(group, cols):
    frames = []
    for path in sorted((raw / "eurocontrol").glob(f"{group}_*.csv")):
        try:
            df = pd.read_csv(path, usecols=["APT_ICAO", "FLT_DATE", *cols])
        except UnicodeDecodeError:
            df = pd.read_csv(path, usecols=["APT_ICAO", "FLT_DATE", *cols], encoding="latin1")
        frames.append(df.loc[df.APT_ICAO.eq("EFHK")].copy())
    if not frames:
        raise ValueError(f"No files: {group}")
    df = pd.concat(frames, ignore_index=True)
    df["date"] = pd.to_datetime(df.FLT_DATE, utc=True, format="mixed").dt.normalize()
    if df.date.duplicated().any():
        raise ValueError(f"Duplicate airport-day keys: {group}")
    for c in cols:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df[["date", *cols]]

traffic = aviation("airport_traffic", ["FLT_DEP_1", "FLT_ARR_1"])
delay = aviation("all_pre_departure_delays", ["FLT_DEP_IFR_2", "DLY_ALL_PRE_2"])
weather = pd.concat([pd.read_csv(p, low_memory=False) for p in sorted((raw / "weather").glob("EFHK_*_METAR.csv"))], ignore_index=True)
weather = weather.loc[weather.station.eq("EFHK")].drop_duplicates().copy()
weather["valid"] = pd.to_datetime(weather.valid, utc=True, format="mixed")
weather["date"] = weather.valid.dt.normalize()
for c in ["tmpf", "sknt", "gust", "vsby"]:
    weather[c] = pd.to_numeric(weather[c], errors="coerce")
weather["temp_c"] = (weather.tmpf - 32) * 5 / 9
weather["wind_ms"] = weather.sknt * 0.514444
weather["gust_ms"] = weather.gust * 0.514444
weather["visibility_km"] = weather.vsby * 1.609344
wx = weather.groupby("date").agg(
    weather_reports=("valid", "size"),
    weather_unique_times=("valid", "nunique"),
    temperature_mean_c=("temp_c", "mean"),
    temperature_min_c=("temp_c", "min"),
    wind_mean_ms=("wind_ms", "mean"),
    wind_max_ms=("wind_ms", "max"),
    reported_gust_max_ms=("gust_ms", "max"),
    visibility_min_km=("visibility_km", "min"),
    temperature_observations=("temp_c", "count"),
    wind_observations=("wind_ms", "count"),
    visibility_observations=("visibility_km", "count"),
).reset_index()
# Keep traffic as the calendar anchor; missing weather and delay data remain missing.
df = traffic.merge(delay, on="date", how="left", validate="one_to_one").merge(wx, on="date", how="left", validate="one_to_one").sort_values("date")
valid = df.FLT_DEP_IFR_2.gt(0) & df.DLY_ALL_PRE_2.ge(0)
df["mean_departure_delay_min"] = df.DLY_ALL_PRE_2.where(valid) / df.FLT_DEP_IFR_2.where(valid)
df.insert(0, "airport_icao", "EFHK")
processed = root / "data/processed"
processed.mkdir(parents=True, exist_ok=True)
out = processed / "helsinki_daily.parquet"
df.to_parquet(out, index=False)
summary = {"airport": "EFHK", "rows": len(df), "start": str(df.date.min()), "end": str(df.date.max()), "valid_delay_days": int(valid.sum()), "weather_days": int(df.weather_reports.notna().sum()), "missing_by_column": {k: int(v) for k,v in df.isna().sum().items()}}
(root / "results").mkdir(exist_ok=True)
(root / "results/helsinki_daily_quality.json").write_text(json.dumps(summary, indent=2) + "\n")
print(json.dumps(summary, indent=2))
print("Saved:", out)
