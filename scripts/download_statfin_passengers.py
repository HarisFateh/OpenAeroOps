"""Get official monthly passenger totals via PxWeb metadata-driven selection."""
import os,json,re
from pathlib import Path
import pandas as pd
import requests
root=Path(os.environ["AERO_ROOT"])
out=root/"data/raw/statfin"; out.mkdir(parents=True,exist_ok=True)
session=requests.Session()
for host in ["pxdata.stat.fi","statfin.stat.fi"]:
    url=f"https://{host}/PxWeb/api/v1/en/StatFin/ilma/12ib.px"
    try:
        r=session.get(url,timeout=60); r.raise_for_status()
        meta=r.json()
        if "variables" in meta: break
    except (requests.RequestException,ValueError) as e:
        print(url,e,flush=True)
else: raise RuntimeError("Could not retrieve table metadata")
(out/"12ib_metadata.json").write_text(json.dumps(meta,indent=2,ensure_ascii=False))
print(json.dumps(meta,ensure_ascii=False),flush=True)
query=[]; airport_var=None; time_var=None
for v in meta["variables"]:
    text=v["text"].lower()
    pairs=list(zip(v["values"],v["valueTexts"]))
    if "reporting airport" in text:
        airport_var=v
        chosen=[k for k,t in pairs if t.strip().lower()!="total"]
    elif "month" in text:
        time_var=v
        chosen=[k for k,t in pairs if re.fullmatch(r"20\d{2}M\d{2}",k) and "2019M01"<=k<="2026M10"]
    elif "information" in text:
        chosen=[k for k,t in pairs if t.strip().lower()=="number of passengers"]
    else:
        chosen=[k for k,t in pairs if t.strip().lower()=="total" or t.strip().lower() in ["arrivals and departures total","arrivals/departures total"]]
    if not chosen: raise ValueError(f"No matching values for {v['text']}: {pairs}")
    if v is not airport_var and v is not time_var and len(chosen)!=1: raise ValueError(f"Ambiguous selection: {v['text']}")
    query.append({"code":v["code"],"selection":{"filter":"item","values":chosen}})
assert airport_var and time_var
payload={"query":query,"response":{"format":"json"}}
(out/"12ib_query.json").write_text(json.dumps(payload,indent=2))
r=session.post(url,json=payload,timeout=120); r.raise_for_status()
data=r.json()
(out/"12ib_response.json").write_text(json.dumps(data,ensure_ascii=False))
columns=[c["code"] for c in data["columns"] if c.get("type")!="c"]
if len(columns)!=len(data["data"][0]["key"]): raise ValueError("Unexpected response schema")
ai=columns.index(airport_var["code"]); ti=columns.index(time_var["code"])
labels=dict(zip(airport_var["values"],airport_var["valueTexts"]))
rows=[]
for item in data["data"]:
    key=item["key"]
    rows.append({"airport_code":key[ai],"airport_name":labels[key[ai]],"month":key[ti],
                 "passengers":pd.to_numeric(item["values"][0],errors="coerce")})
df=pd.DataFrame(rows)
assert not df.duplicated(["airport_code","month"]).any()
df.to_csv(out/"monthly_passengers.csv",index=False)
print(df.groupby("airport_name").passengers.agg(["count","sum"]).to_string())
print("Rows",len(df),"months",df.month.nunique(),"missing",df.passengers.isna().sum(),flush=True)
