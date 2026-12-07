import os
from pathlib import Path
import pandas as pd

root = Path(os.environ["AERO_ROOT"])
results = []
for file in sorted((root / "data/raw").rglob("*.csv*")):
    if not file.name.endswith((".csv", ".csv.bz2")):
        continue
    try:
        df = pd.read_csv(file, low_memory=False)
        encoding = "utf-8"
    except UnicodeDecodeError:
        df = pd.read_csv(file, encoding="latin1", low_memory=False)
        encoding = "latin1 fallback"
    weather = "station" in df.columns
    key, date = ("station", "valid") if weather else ("APT_ICAO", "FLT_DATE")
    dates = pd.to_datetime(df[date], format="mixed", utc=True, errors="coerce")
    keys = pd.DataFrame({"airport": df[key], "timestamp": dates if weather else dates.dt.normalize()})
    hel = dates[df[key].eq("EFHK")]
    results.append(dict(file=file.name, encoding=encoding, total_records=len(df),
                        helsinki_records=len(hel), unique_days=hel.dt.normalize().nunique(),
                        invalid_dates=int(hel.isna().sum()), invalid_dates_all=int(dates.isna().sum()),
                        duplicate_keys=int(keys.duplicated().sum()), start=hel.min(), end=hel.max()))
if not results:
    raise SystemExit("No source files found.")
report = pd.DataFrame(results)
out = root / "results/data_validation.csv"
out.parent.mkdir(parents=True, exist_ok=True)
report.to_csv(out, index=False)
print(report.to_string(index=False))
print("Files validated:", len(report))
print("Total records:", report.total_records.sum())
print("Report saved:", out)
