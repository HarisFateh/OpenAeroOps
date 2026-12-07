"""Aggregate Finnish METAR observations; preserve missing days and fields."""
import os,json
from pathlib import Path
import pandas as pd
import numpy as np
root=Path(os.environ["AERO_ROOT"])
codes=pd.read_csv(Path(__file__).resolve().parents[1]/"configs/finland_airports.csv").icao
out=root/"data/processed/finland_weather_v1"
out.mkdir(parents=True,exist_ok=True)
res=root/"results/finland_weather_v1"
res.mkdir(parents=True,exist_ok=True)
frames=[]
for c in codes:
    paths=[root/"data/raw/weather"/f"{c}_{year}_METAR.csv" for year in range(2020,2027)]
    if not all(p.exists() for p in paths):
        raise ValueError(f"Missing files for {c}")
    d=pd.concat([pd.read_csv(p,low_memory=False) for p in paths],ignore_index=True)
    if not d.station.eq(c).all():
        raise ValueError(f"Unexpected station in {c}")
    d=d.drop_duplicates().copy()
    d["time"]=pd.to_datetime(d.valid,utc=True,format="mixed",errors="raise")
    d["date"]=d.time.dt.normalize()
    for k in ["tmpf","sknt","gust","vsby"]:
        d[k]=pd.to_numeric(d[k],errors="coerce")
    d["temperature_c"]=(d.tmpf-32)*5/9
    d["wind_ms"]=d.sknt*.514444
    d["gust_ms"]=d.gust*.514444
    d["visibility_km"]=d.vsby*1.609344
    d["subzero"]=d.temperature_c.lt(0).where(d.temperature_c.notna()).astype(float)
    d["low_visibility"]=d.visibility_km.lt(1).where(d.visibility_km.notna()).astype(float)
    agg=d.groupby("date").agg(reports=("time","size"),unique_times=("time","nunique"),
        temperature_mean_c=("temperature_c","mean"),temperature_min_c=("temperature_c","min"),
        wind_max_ms=("wind_ms","max"),gust_max_ms=("gust_ms","max"),visibility_min_km=("visibility_km","min"),
        subzero_observation_fraction=("subzero","mean"),low_visibility_observation_fraction=("low_visibility","mean"),
        temp_valid=("temperature_c","count"),wind_valid=("wind_ms","count"),visibility_valid=("visibility_km","count"))
    agg=agg.reindex(pd.date_range("2020-01-01","2026-12-06",freq="D",tz="UTC"))
    agg["airport"]=c
    agg.index.name="date"
    frames.append(agg.reset_index())
    print(c,"days with observations",agg.reports.notna().sum(),flush=True)
daily=pd.concat(frames,ignore_index=True)
daily.to_parquet(out/"weather_daily.parquet",index=False)
report={"airport_days":len(daily),"days_with_reports":int(daily.reports.notna().sum()),"missing_by_column":{k:int(v) for k,v in daily.isna().sum().items()}}
(res/"quality.json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2))
