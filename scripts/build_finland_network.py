"""Audit OPDI Finland records and construct observed airport-day and route counts.

OPDI flight-list coverage is not equivalent to official traffic or delay data.
Counts are based on date of flight (DOF), not exact departure/arrival local dates.
"""
import json
import os
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(os.environ["AERO_ROOT"])
repo = Path(__file__).resolve().parents[1]
src = root / "data/interim/opdi_finland"
out = root / "data/processed/finland_network_v1"
res = root / "results/finland_network_v1"
out.mkdir(parents=True, exist_ok=True)
res.mkdir(parents=True, exist_ok=True)
airports = pd.read_csv(repo / "configs/finland_airports.csv")
codes = set(airports.icao)
months = pd.period_range("2022-01", "2026-09", freq="M")
paths = [src / f"finland_{m.strftime('%Y%m')}.parquet" for m in months]
missing = [p.name for p in paths if not p.exists()]
if missing:
    raise RuntimeError(f"Missing monthly inputs: {missing}")
frames = []
for m, p in zip(months, paths):
    d = pd.read_parquet(p)
    d["source_month"] = str(m)
    frames.append(d)
raw = pd.concat(frames, ignore_index=True)
required = {"id", "adep", "ades", "dof", "first_seen", "last_seen"}
if not required.issubset(raw):
    raise ValueError(f"Missing fields: {required-set(raw)}")
print("Schema:", raw.dtypes.to_string(), flush=True)
print("Source rows:", len(raw), flush=True)
for c in ["adep", "ades"]:
    raw[c] = raw[c].astype("string").str.strip().str.upper()
# Refuse ambiguous numeric timestamps rather than guessing epoch units.
def parse_time(s):
    if pd.api.types.is_numeric_dtype(s.dtype):
        raise ValueError(f"Numeric time field {s.name}; inspect its units")
    return pd.to_datetime(s, format="mixed", utc=True, errors="coerce")
raw["date"] = parse_time(raw.dof).dt.normalize()
raw["first_utc"] = parse_time(raw.first_seen)
raw["last_utc"] = parse_time(raw.last_seen)
audit = {
    "source_rows": len(raw), "source_months": len(paths),
    "invalid_dof": int(raw.date.isna().sum()),
    "missing_id": int(raw.id.isna().sum()),
    "invalid_first_seen": int(raw.first_utc.isna().sum()),
    "invalid_last_seen": int(raw.last_utc.isna().sum()),
    "missing_or_invalid_departure_icao": int((~raw.adep.str.fullmatch("[A-Z]{4}", na=False)).sum()),
    "missing_or_invalid_arrival_icao": int((~raw.ades.str.fullmatch("[A-Z]{4}", na=False)).sum()),
}
# Exclude malformed keys and mismatched archive months. Keep invalid timestamps
# for counts if route and DOF are valid, but exclude them from duration analysis.
match_month = raw.date.dt.strftime("%Y-%m").eq(raw.source_month)
audit["dof_archive_month_mismatch"] = int((raw.date.notna() & ~match_month).sum())
valid = (raw.date.notna() & match_month & raw.id.notna() &
         raw.adep.str.fullmatch("[A-Z]{4}", na=False) &
         raw.ades.str.fullmatch("[A-Z]{4}", na=False) &
         (raw.adep.isin(codes) | raw.ades.isin(codes)))
d = raw.loc[valid].copy()
audit["invalid_key_or_scope_rows"] = len(raw)-len(d)
before = len(d)
d = d.drop_duplicates(subset=[c for c in d.columns if c != "source_month"])
audit["exact_duplicate_rows_removed"] = before-len(d)
conflict = d.duplicated(["id", "date"], keep=False)
audit["conflicting_flight_day_rows_excluded"] = int(conflict.sum())
d = d.loc[~conflict].copy()
if d.empty:
    raise ValueError("No valid flight-day records")
d["observed_span_minutes"] = (d.last_utc-d.first_utc).dt.total_seconds()/60
ok_span = d.observed_span_minutes.gt(0) & d.observed_span_minutes.le(24*60)
audit["invalid_or_missing_observed_span"] = int((~ok_span).sum())
d.loc[~ok_span, "observed_span_minutes"] = np.nan
d["domestic"] = d.adep.str.startswith("EF") & d.ades.str.startswith("EF")
d["both_selected"] = d.adep.isin(codes) & d.ades.isin(codes)
d["year"] = d.date.dt.year
d["month"] = d.date.dt.strftime("%Y-%m")
audit.update(valid_flight_day_rows=len(d), selected_airports_with_departures=int(d.loc[d.adep.isin(codes),"adep"].nunique()),
             selected_airports_with_arrivals=int(d.loc[d.ades.isin(codes),"ades"].nunique()),
             distinct_origin_destination_pairs=int(d[["adep","ades"]].drop_duplicates().shape[0]),
             domestic_flight_rows=int(d.domestic.sum()), both_selected_rows=int(d.both_selected.sum()))
routes = d.groupby(["adep","ades"], as_index=False).agg(observed_flights=("id","size"),
              observed_span_median_min=("observed_span_minutes","median"),
              days_observed=("date","nunique")).sort_values("observed_flights",ascending=False)
routes.to_csv(res/"routes.csv",index=False)
d.groupby(["month","domestic"],as_index=False).size().rename(columns={"size":"observed_flights"}).to_csv(res/"monthly_traffic.csv",index=False)
dep=d.loc[d.adep.isin(codes)].groupby(["date","adep"]).size().rename("departures").rename_axis(["date","airport"])
arr=d.loc[d.ades.isin(codes)].groupby(["date","ades"]).size().rename("arrivals").rename_axis(["date","airport"])
calendar = pd.MultiIndex.from_product([pd.date_range("2022-01-01","2026-09-30",freq="D",tz="UTC"), sorted(codes)],names=["date","airport"])
daily=pd.concat([dep,arr],axis=1).reindex(calendar).fillna(0).astype("int32").reset_index()
daily["observed_movements"]=daily.departures+daily.arrivals
daily["any_observed_movement"]=daily.observed_movements.gt(0)
daily.to_parquet(out/"airport_daily.parquet",index=False)
d[["id","adep","ades","date","first_utc","last_utc","observed_span_minutes","domestic"]].to_parquet(out/"flight_day.parquet",index=False)
summary=daily.groupby("airport",as_index=False).agg(observed_departures=("departures","sum"),
    observed_arrivals=("arrivals","sum"),observed_movements=("observed_movements","sum"),
    days_with_observations=("any_observed_movement","sum"))
summary=summary.merge(airports,left_on="airport",right_on="icao",how="left",suffixes=("_icao","_name")).drop(columns="icao")
summary=summary.sort_values("observed_movements",ascending=False)
summary.to_csv(res/"airport_summary.csv",index=False)
audit["airport_day_rows"]=len(daily)
audit["zero_observed_movement_days"]=int((daily.observed_movements==0).sum())
audit["coverage_warning"]="Zero observed rows does not establish zero actual flights. OPDI timestamps are first/last detection, not scheduled or actual gate times."
(res/"audit.json").write_text(json.dumps(audit,indent=2)+"\n")
plt.rcParams.update({"font.size":10,"axes.spines.top":False,"axes.spines.right":False,"svg.fonttype":"none"})
fig,ax=plt.subplots(figsize=(8,6))
ax.barh(summary.airport_icao,summary.observed_movements,color="#42677c")
ax.invert_yaxis()
ax.set_xscale("symlog",linthresh=10)
ax.set(xlabel="Observed departure + arrival records (symlog scale)",title="Finnish airport coverage in OPDI")
fig.tight_layout()
fig.savefig(res/"airport_coverage.svg",bbox_inches="tight")
plt.close(fig)
dom=routes.loc[routes.adep.isin(codes)&routes.ades.isin(codes)].head(15)
fig,ax=plt.subplots(figsize=(8,5))
ax.barh(dom.adep+" → "+dom.ades,dom.observed_flights,color="#42677c")
ax.invert_yaxis()
ax.set(xlabel="Observed flight-day records",title="Most observed routes between selected Finnish airports")
fig.tight_layout()
fig.savefig(res/"domestic_routes.svg",bbox_inches="tight")
plt.close(fig)
print(json.dumps(audit,indent=2),flush=True)
print("\nAIRPORT SUMMARY\n",summary.to_string(index=False),flush=True)
print("\nTOP ROUTES\n",routes.head(15).to_string(index=False),flush=True)
print("Saved:",out,res,flush=True)
