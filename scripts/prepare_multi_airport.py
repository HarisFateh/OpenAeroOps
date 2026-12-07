"""Prepare European airport-day examples, using exact calendar lags."""
import os,json
from pathlib import Path
import numpy as np
import pandas as pd
root=Path(os.environ["AERO_ROOT"])
out=root/"data/processed/multi_airport_v1"
out.mkdir(parents=True,exist_ok=True)
paths=sorted((root/"data/raw/eurocontrol").glob("all_pre_departure_delays_*.csv"))
assert len(paths)==7, "Expected seven annual files"
cols=["APT_ICAO","FLT_DATE","FLT_DEP_IFR_2","DLY_ALL_PRE_2"]
frames=[]
for p in paths:
    try:
        frames.append(pd.read_csv(p,usecols=cols))
    except UnicodeDecodeError:
        frames.append(pd.read_csv(p,usecols=cols,encoding="latin1"))
d=pd.concat(frames,ignore_index=True)
source_rows=len(d)
d["airport"]=d.APT_ICAO.astype("string").str.strip()
d["date"]=pd.to_datetime(d.FLT_DATE,utc=True,format="mixed",errors="coerce").dt.normalize()
for c in cols[2:]:
    d[c]=pd.to_numeric(d[c],errors="coerce")
d=d.loc[d.airport.str.fullmatch("[A-Z]{4}",na=False)&d.date.notna()&
        np.isfinite(d.FLT_DEP_IFR_2)&np.isfinite(d.DLY_ALL_PRE_2)&
        d.FLT_DEP_IFR_2.gt(0)&d.DLY_ALL_PRE_2.ge(0),
        ["airport","date","FLT_DEP_IFR_2","DLY_ALL_PRE_2"]].drop_duplicates()
assert not d.duplicated(["airport","date"]).any(), "Conflicting airport-day rows"
d["target"]=d.DLY_ALL_PRE_2/d.FLT_DEP_IFR_2
d=d.loc[np.isfinite(d.target)].copy()
valid_rows=len(d)
features=[]
for lag in [60,67,90]:
    lagged=d[["airport","date","target","FLT_DEP_IFR_2"]].copy()
    lagged["date"]+=pd.Timedelta(days=lag)
    names=[f"delay_lag{lag}",f"departures_lag{lag}"]
    lagged=lagged.rename(columns={"target":names[0],"FLT_DEP_IFR_2":names[1]})
    d=d.merge(lagged,on=["airport","date"],how="left",validate="one_to_one")
    features+=names
for name,phase in [("week",d.date.dt.dayofweek/7),("year",(d.date.dt.dayofyear-1)/365.2425)]:
    d[name+"_sin"]=np.sin(2*np.pi*phase)
    d[name+"_cos"]=np.cos(2*np.pi*phase)
calendar=["week_sin","week_cos","year_sin","year_cos"]
d=d.dropna(subset=features)
vocab={str(a):i for i,a in enumerate(sorted(d.loc[d.date.dt.year<=2024,"airport"].unique()))}
before=len(d)
d=d.loc[d.airport.isin(vocab)].sort_values(["date","airport"])
year=d.date.dt.year.to_numpy()
split=np.where(year<=2024,0,np.where(year==2025,1,2)).astype("int8")
x=d[calendar+features].to_numpy(dtype="float32")
y=d.target.to_numpy(dtype="float32")
assert np.isfinite(x).all() and np.isfinite(y).all()
hel=d.airport.eq("EFHK").to_numpy(dtype=bool)
assert all((split==i).any() for i in range(3))
np.savez_compressed(out/"training.npz",x=x,y=y,airport=d.airport.map(vocab).to_numpy(dtype="int64"),split=split,helsinki=hel)
meta={"source_rows":source_rows,"valid_source_rows":valid_rows,"usable_rows":len(d),"airports":len(vocab),
      "excluded_unseen_airport_rows":before-len(d),"airport_vocabulary":vocab,"features":calendar+features,
      "archive_availability":"60-day reporting lag assumed, not verified",
      "splits":{name:{"rows":int((split==i).sum()),"helsinki_rows":int(((split==i)&hel).sum())} for i,name in enumerate(["train","validation","test"])}}
(out/"metadata.json").write_text(json.dumps(meta,indent=2)+"\n")
print(json.dumps({k:v for k,v in meta.items() if k!="airport_vocabulary"},indent=2))
