"""Build a standalone private retrospective dashboard from existing experiment artifacts."""
import json,os
from pathlib import Path
import pandas as pd
root=Path(os.environ["AERO_ROOT"])
repo=Path(__file__).resolve().parents[1]
def read(path):
    return pd.read_csv(path)
def records(df):
    return json.loads(df.to_json(orient="records"))
r=root/"results"
p=read(r/"finland_weather_graph_v1/predictions_local.csv")
p["date"]=pd.to_datetime(p.date,utc=True).dt.strftime("%Y-%m-%d")
cols=["date","airport","event","climatology","isolated_gru","graph_gru"]
p=p[cols]
assert not p.duplicated(["date","airport"]).any()
assert len(p)==6800 and p.event.sum()==870
assert p.event.isin([0,1]).all()
assert p[cols[3:]].notna().all().all() and p[cols[3:]].ge(0).all().all() and p[cols[3:]].le(1).all().all()
delay=read(repo/"results/forecast_v1/test_metrics_reported.csv")
delay=delay.loc[delay.validation_selected.astype(str).str.lower().eq("true")]
weather=read(r/"finland_weather_gpu_v1/metrics.csv")
weather=pd.concat([weather,read(r/"finland_weather_graph_v1/metrics.csv").query("model != 'climatology'")])
passengers=read(r/"finland_passengers_v1/metrics.csv")
coverage=read(repo/"results/finland_network_v2/comparison_reported.csv")
data={"predictions":records(p),"delay":records(delay),"weather":records(weather.query("split == 'test'")),"passengers":records(passengers.query("split == 'test'")),"coverage":records(coverage)}
html=(repo/"dashboard/template.html").read_text(encoding="utf-8")
payload=json.dumps(data,ensure_ascii=True,allow_nan=False).replace("<","\\u003c")
assert html.count("__DATA__")==1
out=r/"dashboard";out.mkdir(parents=True,exist_ok=True)
path=out/"index.html";path.write_text(html.replace("__DATA__",payload),encoding="utf-8")
print("Local dashboard:",path)
print("Historical prediction records:",len(p))
print("Dates:",p.date.min(),p.date.max())
print("Keep private until source redistribution permissions are reviewed.")
