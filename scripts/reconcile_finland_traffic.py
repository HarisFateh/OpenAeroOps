"""Retain valid individual Finnish endpoints; compare OPDI counts with Finavia."""
import os,json,re,unicodedata
from pathlib import Path
import pandas as pd
import numpy as np
root=Path(os.environ["AERO_ROOT"])
conf=Path(__file__).resolve().parents[1]/"configs/finland_airports.csv"
airports=pd.read_csv(conf)
codes=set(airports.icao)
out=root/"data/processed/finland_network_v2"
res=root/"results/finland_network_v2"
out.mkdir(parents=True,exist_ok=True)
res.mkdir(parents=True,exist_ok=True)
def norm(x):
    return re.sub(r"[^a-z0-9]","",unicodedata.normalize("NFKD",str(x)).encode("ascii","ignore").decode().lower())
names={norm(n):c for c,n in zip(airports.icao,airports.airport)}
names.update({"kokkola": "EFKK","kokkolapietarsaari":"EFKK","kemitornio":"EFKE","tamperepirkkala":"EFTP","helsinkivantaa":"EFHK","mariehamn":"EFMA","maarianhamina":"EFMA"})
# One endpoint is enough for its own movement count, never for a route.
parts=[]
for m in pd.period_range("2022-01","2026-09",freq="M"):
    p=root/"data/interim/opdi_finland"/f"finland_{m.strftime('%Y%m')}.parquet"
    d=pd.read_parquet(p)
    d["date"]=pd.to_datetime(d.dof,format="mixed",utc=True,errors="coerce").dt.normalize()
    d=d.loc[d.date.dt.strftime("%Y-%m").eq(str(m)) & d.id.notna()].copy()
    for c in ["adep","ades"]:
        d[c]=d[c].astype("string").str.strip().str.upper()
    parts.append(d[["id","date","adep","ades"]])
d=pd.concat(parts,ignore_index=True).drop_duplicates()
conflict=d.duplicated(["id","date"],keep=False)
n_conflicts=int(conflict.sum())
d=d.loc[~conflict].copy()
dep=d.loc[d.adep.isin(codes)].groupby(["date","adep"]).size().rename("departures").rename_axis(["date","airport"])
arr=d.loc[d.ades.isin(codes)].groupby(["date","ades"]).size().rename("arrivals").rename_axis(["date","airport"])
idx=pd.MultiIndex.from_product([pd.date_range("2022-01-01","2026-09-30",freq="D",tz="UTC"),sorted(codes)],names=["date","airport"])
daily=pd.concat([dep,arr],axis=1).reindex(idx).fillna(0).astype("int32").reset_index()
daily["observed_movements"]=daily.departures+daily.arrivals
daily["month"]=daily.date.dt.strftime("%Y-%m")
daily.to_parquet(out/"airport_daily.parquet",index=False)
monthly=daily.groupby(["airport","month"],as_index=False)[["departures","arrivals","observed_movements"]].sum()
monthly.to_csv(res/"opdi_monthly.csv",index=False)
summary=daily.groupby("airport",as_index=False).agg(departures=("departures","sum"),arrivals=("arrivals","sum"),movements=("observed_movements","sum"),days_with_observations=("observed_movements",lambda s:int(s.gt(0).sum())))
print("ENDPOINT-PRESERVING COUNTS",flush=True)
print(summary.to_string(index=False),flush=True)
summary.to_csv(res/"airport_summary.csv",index=False)
# Parse observed workbook structure: month/year headers followed by Domestic,
# International, Total; count columns only, not percentage changes.
base=root/"data/raw/finavia"
specs=[
("Flight volumes in all traffic by Airports-fi_*.xlsx","all_movements",False,1,2,3,"Flight volumes"),
("Flight volumes in commercial traffic by Airports-fi_*.xlsx","commercial_movements",False,1,2,3,"Flight volumes"),
("Passengers by Airport-fi_*.xlsx","passengers",False,1,2,3,"Passengers"),
("Passengers by Airport 1998-2025*.xlsx","passengers",True,1,2,3,"Passengers"),
("Landings by Airport 1998-2025*.xlsx","air_transport_landings",True,1,2,None,None)]
records=[]
unmatched={}
for pattern,metric,annual,pr,gr,ur,unit in specs:
    paths=sorted(base.glob(pattern))
    if len(paths)!=1:
        raise ValueError(f"Expected one workbook for {pattern}; got {paths}")
    p=paths[0]
    t=pd.read_excel(p,header=None,engine="openpyxl")
    period=None
    group=None
    columns=[]
    for j in range(1,t.shape[1]):
        val=t.iloc[pr,j]
        if pd.notna(val):
            if annual:
                match=re.fullmatch(r"(19\d{2}|20\d{2})(?:\.0)?",str(val).strip())
                period=match.group(1) if match else None
            else:
                match=re.fullmatch(r"(\d{1,2})/(\d{2})",str(val).strip())
                period=f"20{match.group(2)}-{int(match.group(1)):02d}" if match else None
            group=None
        g=t.iloc[gr,j]
        if pd.notna(g):
            group=str(g).strip().lower()
        if period and group in ("domestic","international","total") and (ur is None or str(t.iloc[ur,j]).strip().lower()==unit.lower()):
            columns.append((j,period,group))
    if not columns:
        raise ValueError(f"No recognized data columns in {p.name}")
    first=gr+1 if ur is None else ur+1
    unmatched[p.name]=[]
    for i in range(first,len(t)):
        name=t.iloc[i,0]
        if pd.isna(name):
            continue
        code=names.get(norm(name))
        if not code:
            unmatched[p.name].append(str(name))
            continue
        for j,period,group in columns:
            v=pd.to_numeric(t.iloc[i,j],errors="coerce")
            if pd.notna(v) and v>=0:
                records.append(dict(airport=code,period=period,frequency="annual" if annual else "monthly",metric=metric,category=group,value=float(v),source=p.name))
official=pd.DataFrame(records)
if official.empty or official.duplicated(["airport","period","frequency","metric","category"]).any():
    raise ValueError("Empty or duplicate official series")
official.to_csv(res/"finavia_official.csv",index=False)
tot=official.loc[official.frequency.eq("monthly") & official.category.eq("total") & official.metric.isin(["all_movements","commercial_movements"])]
wide=tot.pivot(index=["airport","period"],columns="metric",values="value").reset_index().rename(columns={"period":"month"})
comp=monthly.merge(wide,on=["airport","month"],how="inner",validate="one_to_one")
for c in ["all_movements","commercial_movements"]:
    if c in comp:
        comp["opdi_to_"+c]=comp.observed_movements/comp[c].where(comp[c]>0)
comp.to_csv(res/"finavia_opdi_comparison.csv",index=False)
print("\n2026 COMPARISON (monthly sum over matched periods; not a detection probability)",flush=True)
cols=["observed_movements","all_movements","commercial_movements"]
agg=comp.groupby("airport")[cols].sum(min_count=1)
agg["ratio_to_all"]=agg.observed_movements/agg.all_movements.where(agg.all_movements>0)
print(agg.round(3).to_string(),flush=True)
report={"valid_endpoint_rows":len(d),"conflicting_rows_excluded":n_conflicts,"airport_days":len(daily),"airports_with_any_observations":int(summary.movements.gt(0).sum()),"official_records":len(official),"matched_airport_months":len(comp),"unmatched_workbook_rows":unmatched}
(res/"audit.json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2),flush=True)
