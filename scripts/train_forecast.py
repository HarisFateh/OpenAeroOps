"""Chronological Helsinki delay benchmark; archive-availability assumptions are explicit.

Run once on CPU with AERO_ROOT set. Test metrics are descriptive for a fixed
benchmark, not a basis for choosing models or tuning hyperparameters.
"""
import os
import json
import hashlib
from pathlib import Path
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import clone
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(os.environ["AERO_ROOT"])
source = root / "data/processed/helsinki_daily.parquet"
out = root / "results/forecast_v1"
out.mkdir(parents=True, exist_ok=True)
models_dir = root / "models/forecast_v1"
models_dir.mkdir(parents=True, exist_ok=True)
df = pd.read_parquet(source)
df["date"] = pd.to_datetime(df.date, utc=True).dt.normalize()
df = df.sort_values("date").set_index("date")
if df.index.has_duplicates or not df.index.equals(pd.date_range(df.index.min(), df.index.max(), freq="D", tz="UTC")):
    raise ValueError("Expected a complete unique daily calendar")
y = df.mean_departure_delay_min.astype(float)
if not np.isfinite(y).all() or (y < 0).any():
    raise ValueError("Expected finite nonnegative delay targets")
threads = min(4, int(os.environ.get("SLURM_CPUS_PER_TASK", "4")))
seed = 42

# Prediction cutoff: 00:00 UTC on the target day. Historical METAR from
# two days earlier avoids the midnight boundary; archive availability is
# unknown, so operational variables are separately tested at 30-day lag.
# Neither same-day weather nor same-day realized traffic enters predictors.
cal = pd.DataFrame(index=df.index)
for name, phase in [("week", df.index.dayofweek / 7),
                    ("year", (df.index.dayofyear - 1) / 365.2425)]:
    cal[name+"_sin"] = np.sin(2*np.pi*phase)
    cal[name+"_cos"] = np.cos(2*np.pi*phase)
cal["weekend"] = (df.index.dayofweek >= 5).astype(int)
wx = cal.copy()
for c in ["temperature_mean_c", "temperature_min_c", "wind_mean_ms",
          "wind_max_ms", "visibility_min_km"]:
    wx[c+"_lag2"] = df[c].shift(2)
    wx[c+"_mean7_lag2"] = df[c].shift(2).rolling(7, min_periods=7).mean()
archive = wx.copy()
for c in ["mean_departure_delay_min", "FLT_DEP_1", "FLT_ARR_1"]:
    for lag in [30, 37, 60]:
        archive[c+"_lag"+str(lag)] = df[c].shift(lag)
    for window in [7, 30]:
        archive[c+"_mean"+str(window)+"_lag30"] = df[c].shift(30).rolling(window, min_periods=window).mean()
# All scenarios share the same warm-up exclusion and dates.
eligible = archive.notna().all(axis=1)
train = eligible & (df.index.year <= 2024)
val = eligible & (df.index.year == 2025)
test = eligible & (df.index.year == 2026)
if not all(mask.sum() > 0 for mask in [train,val,test]):
    raise ValueError("Empty split")

def estimators():
    m = {
        "ridge": make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), Ridge(alpha=10)),
        "random_forest": RandomForestRegressor(n_estimators=300,max_depth=8,min_samples_leaf=8,n_jobs=threads,random_state=seed),
        "hist_gradient_boosting": HistGradientBoostingRegressor(max_iter=200,max_leaf_nodes=15,min_samples_leaf=20,l2_regularization=2,random_state=seed),
    }
    try:
        from xgboost import XGBRegressor
        m["xgboost"] = XGBRegressor(n_estimators=300,max_depth=3,learning_rate=.03,subsample=.85,colsample_bytree=.85,reg_lambda=5,n_jobs=threads,random_state=seed,tree_method="hist")
    except ImportError:
        print("Optional xgboost unavailable")
    try:
        from lightgbm import LGBMRegressor
        m["lightgbm"] = LGBMRegressor(n_estimators=300,num_leaves=15,learning_rate=.03,min_child_samples=25,reg_lambda=5,n_jobs=threads,random_state=seed,verbosity=-1)
    except ImportError:
        print("Optional lightgbm unavailable")
    return m

scenarios = {"calendar_only":cal, "calendar_lagged_weather":wx, "archive_lag30_assumed":archive}
rows = []
predictions = {}
fitted = {}

def record(scenario, model, split, mask, pred):
    actual = y.loc[mask].to_numpy()
    pred = np.maximum(0,np.asarray(pred,dtype=float))
    rows.append(dict(scenario=scenario,model=model,split=split,n_days=len(actual),
        mae=float(mean_absolute_error(actual,pred)),rmse=float(np.sqrt(mean_squared_error(actual,pred))),
        bias=float(np.mean(pred-actual)),r2=float(r2_score(actual,pred))))
    if split == "test":
        predictions[scenario+"__"+model] = pred

# Historical climatology is fitted using only the preceding training period.
def baseline(name, fitmask, evalmask):
    if name == "historical_mean":
        return np.full(evalmask.sum(),y.loc[fitmask].mean())
    if name == "monthly_climatology":
        means = y.loc[fitmask].groupby(y.loc[fitmask].index.month).mean()
        return np.array([means.get(i,y.loc[fitmask].mean()) for i in df.index[evalmask].month])
    if name == "archive_persistence_lag30":
        return y.shift(30).loc[evalmask].to_numpy()
    return y.shift(30).rolling(7).mean().loc[evalmask].to_numpy()

base_names = ["historical_mean","monthly_climatology","archive_persistence_lag30","archive_rolling7_lag30"]
for name in base_names:
    record("baseline",name,"validation",val,baseline(name,train,val))
templates = estimators()
for scenario,X in scenarios.items():
    for name,est in templates.items():
        model = clone(est).fit(X.loc[train],y.loc[train])
        record(scenario,name,"validation",val,model.predict(X.loc[val]))
# Lock validation winners BEFORE evaluating test data.
validation = pd.DataFrame(rows)
winners = validation.sort_values(["mae","rmse","model"]).groupby("scenario",sort=False).first().reset_index()
winners.to_csv(out/"validation_winners.csv",index=False)
print("VALIDATION WINNERS (locked before test)",flush=True)
print(winners.to_string(index=False),flush=True)

refit = train | val
for name in base_names:
    record("baseline",name,"test",test,baseline(name,refit,test))
for scenario,X in scenarios.items():
    for name,est in templates.items():
        model = clone(est).fit(X.loc[refit],y.loc[refit])
        record(scenario,name,"test",test,model.predict(X.loc[test]))
        if name == winners.loc[winners.scenario.eq(scenario),"model"].iloc[0]:
            joblib.dump({"model":model,"features":list(X.columns),"scenario":scenario,
                         "fit_end":"2025-12-31","seed":seed},models_dir/(scenario+".joblib"))
metrics = pd.DataFrame(rows)
metrics.to_csv(out/"metrics.csv",index=False)
pred = pd.DataFrame(predictions,index=df.index[test])
pred.insert(0,"actual",y.loc[test])
pred.to_csv(out/"predictions_local.csv",index_label="date")
# Local predictions and fitted weights are not automatically published.
test_results = metrics[metrics.split.eq("test")].copy()
test_results["validation_selected"] = [any((winners.scenario==s)&(winners.model==m)) for s,m in zip(test_results.scenario,test_results.model)]
test_results.to_csv(out/"test_metrics.csv",index=False)

plt.rcParams.update({"font.size":10,"axes.spines.top":False,"axes.spines.right":False,"svg.fonttype":"none"})
chosen = test_results[test_results.validation_selected].copy()
fig,ax=plt.subplots(figsize=(8,3.8))
labels=[s.replace("_"," ")+" / "+m.replace("_"," ") for s,m in zip(chosen.scenario,chosen.model)]
bars=ax.barh(labels,chosen.mae,color="#42677c")
ax.bar_label(bars,fmt="%.2f",padding=4)
ax.set_xlim(0,max(chosen.mae)*1.25)
ax.set_xlabel("Mean absolute error (minutes)")
ax.set_title("2026 test | Models selected on 2025 validation")
ax.invert_yaxis()
fig.tight_layout()
fig.savefig(out/"forecast_mae.svg",bbox_inches="tight")
plt.close(fig)

scenario="calendar_lagged_weather"
name=winners.loc[winners.scenario.eq(scenario),"model"].iloc[0]
fig,ax=plt.subplots(figsize=(10,3.4))
ax.plot(pred.index,pred.actual,color="#858585",lw=.8,label="Observed")
ax.plot(pred.index,pred[scenario+"__"+name],color="#315b73",lw=1.2,label="Predicted")
ax.set(ylabel="Delay (minutes)",title="2026 test | Calendar and lagged weather")
ax.legend(frameon=False)
fig.autofmt_xdate()
fig.tight_layout()
fig.savefig(out/"forecast_trace_local.svg",bbox_inches="tight")
plt.close(fig)

summary={"dataset_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),"seed":seed,
    "target":"airport-day mean departure delay in minutes","cutoff":"00:00 UTC on target date",
    "warning":"Retrospective benchmark. Operational archive availability at lag 30 is unverified; lagged METAR availability is assumed. No same-day realized inputs.",
    "splits":{k:{"days":int(mask.sum()),"start":str(df.index[mask].min().date()),"end":str(df.index[mask].max().date())} for k,mask in [("train",train),("validation",val),("test",test)]},
    "features":{k:list(v.columns) for k,v in scenarios.items()},
    "models":list(templates),"sklearn_version":sklearn.__version__,
    "validation_winners":winners.to_dict("records"),
    "test_selected":chosen.to_dict("records")}
(out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
print("TEST METRICS (selection fixed on validation)",flush=True)
print(test_results.round(4).to_string(index=False),flush=True)
print("Saved:",out)
