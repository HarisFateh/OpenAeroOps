"""Monthly official passenger-volume forecast; not a delay model."""
import os,json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder,StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.base import clone
from xgboost import XGBRegressor
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
root=Path(os.environ["AERO_ROOT"])
out=root/"results/finland_passengers_v1"; out.mkdir(parents=True,exist_ok=True)
modeldir=root/"models/finland_passengers_v1"; modeldir.mkdir(parents=True,exist_ok=True)
d=pd.read_csv(root/"data/raw/statfin/monthly_passengers.csv",dtype={"airport_code":str})
d["date"]=pd.to_datetime(d.month.str.replace("M","-",regex=False)+"-01",errors="raise")
d["passengers"]=pd.to_numeric(d.passengers,errors="coerce")
d.loc[d.passengers.lt(0),"passengers"]=np.nan
assert not d.duplicated(["airport_code","date"]).any()
d=d.sort_values(["airport_code","date"])
# Calendar-based exact lags, not shifts across missing months.
for lag in [2,3,12,24]:
    x=d[["airport_code","date","passengers"]].copy()
    x["date"]=x.date+pd.DateOffset(months=lag)
    x=x.rename(columns={"passengers":f"lag{lag}"})
    d=d.merge(x,on=["airport_code","date"],how="left",validate="one_to_one")
d["sin_month"]=np.sin(2*np.pi*(d.date.dt.month-1)/12)
d["cos_month"]=np.cos(2*np.pi*(d.date.dt.month-1)/12)
d["trend"]=(d.date.dt.year-2019)*12+d.date.dt.month
# Compare every model on common rows with a valid seasonal-naive baseline.
d=d.loc[d.passengers.notna()&d.lag12.notna()].copy()
train=d.date.dt.year.le(2024)
val=d.date.dt.year.eq(2025)
test=d.date.dt.year.eq(2026)
seen=set(d.loc[train,"airport_code"])
d=d.loc[d.airport_code.isin(seen)].copy()
train=d.date.dt.year.le(2024); val=d.date.dt.year.eq(2025); test=d.date.dt.year.eq(2026)
assert all(m.any() for m in [train,val,test])
num=["sin_month","cos_month","trend","lag2","lag3","lag12","lag24"]
for c in ["lag2","lag3","lag12","lag24"]: d[c]=np.log1p(d[c])
features=["airport_code"]+num
X=d[features]
y=d.passengers.to_numpy()
def pre():
    return ColumnTransformer([("airport",OneHotEncoder(handle_unknown="ignore",sparse_output=False),["airport_code"]),
        ("numeric",make_pipeline(SimpleImputer(strategy="median",add_indicator=True),StandardScaler()),num)])
templates={
    "ridge":make_pipeline(pre(),Ridge(alpha=10)),
    "random_forest":make_pipeline(pre(),RandomForestRegressor(n_estimators=300,max_depth=8,min_samples_leaf=4,n_jobs=4,random_state=42)),
    "xgboost":make_pipeline(pre(),XGBRegressor(n_estimators=250,max_depth=3,learning_rate=.03,reg_lambda=5,n_jobs=4,random_state=42))}
def score(mask,p):
    actual=y[mask]; error=p-actual
    z=pd.DataFrame({"airport":d.loc[mask,"airport_code"].to_numpy(),"actual":actual,"ae":np.abs(error)})
    g=z.groupby("airport")[["actual","ae"]].sum()
    return {"n":len(actual),"mae":float(np.abs(error).mean()),"wape":float(np.abs(error).sum()/actual.sum()) if actual.sum()>0 else None,
            "airport_macro_wape":float((g.ae/g.actual.where(g.actual>0)).mean()),"bias":float(error.mean())}
def predict(est,mask): return np.maximum(0,np.expm1(est.predict(X.loc[mask])))
metrics=[]
def record(name,split,mask,p):
    metrics.append({"model":name,"split":split,**score(mask,p)})
record("seasonal_naive","validation",val,np.expm1(d.loc[val,"lag12"].to_numpy()))
for n,est in templates.items():
    m=clone(est).fit(X.loc[train],np.log1p(y[train]))
    record(n,"validation",val,predict(m,val))
# Select for airport-balanced relative error rather than just Helsinki volume.
selected=min(metrics,key=lambda v:v["airport_macro_wape"])["model"]
print("VALIDATION SELECTED:",selected,flush=True)
record("seasonal_naive","test",test,np.expm1(d.loc[test,"lag12"].to_numpy()))
pred=d.loc[test,["airport_code","date","passengers"]].copy()
pred["seasonal_naive"]=np.expm1(d.loc[test,"lag12"].to_numpy())
for n,est in templates.items():
    m=clone(est).fit(X.loc[train|val],np.log1p(y[train|val]))
    p=predict(m,test); record(n,"test",test,p); pred[n]=p
    if n==selected: joblib.dump({"model":m,"features":features,"fit_end":"2025-12"},modeldir/(n+".joblib"))
table=pd.DataFrame(metrics)
table.to_csv(out/"metrics.csv",index=False)
pred.to_csv(out/"predictions_local.csv",index=False)
summary={"target":"official monthly passenger counts","selected":selected,"airport_count":len(seen),
    "splits":{n:int(m.sum()) for n,m in [("train",train),("validation",val),("test",test)]},
    "availability":"At start of target month, lag2 assumes release and historical revisions are available; no same-month data. Retrospective archive benchmark.",
    "metrics":metrics}
(out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
plt.rcParams.update({"axes.spines.top":False,"axes.spines.right":False,"svg.fonttype":"none"})
t=table.loc[table.split.eq("test")]
fig,ax=plt.subplots(figsize=(7,3.8))
bars=ax.barh(t.model,t.airport_macro_wape*100,color="#42677c")
ax.bar_label(bars,fmt="%.1f%%",padding=3)
ax.set_xlim(0,max(t.airport_macro_wape)*125)
ax.set(xlabel="Mean airport-level weighted absolute percentage error (%)",title="2026 official passenger forecast benchmark")
fig.tight_layout(); fig.savefig(out/"benchmark.svg"); plt.close(fig)
print(table.to_string(index=False),flush=True)
print("Saved:",out)
