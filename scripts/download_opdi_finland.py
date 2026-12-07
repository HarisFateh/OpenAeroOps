"""Acquire OPDI v002 flight lists and retain Finnish airport connections locally."""
import argparse
import os
import time
from pathlib import Path
import pandas as pd
import pyarrow.parquet as pq
import pyarrow as pa
import pyarrow.compute as pc
import requests

p=argparse.ArgumentParser()
p.add_argument("--start",default="202501")
p.add_argument("--end",default="202501")
a=p.parse_args()
months=pd.period_range(pd.to_datetime(a.start,format="%Y%m"),pd.to_datetime(a.end,format="%Y%m"),freq="M")
if not len(months) or months[0]<pd.Period("2022-01") or months[-1]>pd.Period("2026-09"):
    p.error("Available months: 202201 through 202609")
root=Path(os.environ["AERO_ROOT"])
dest=root/"data/raw/opdi"
dest.mkdir(parents=True,exist_ok=True)
subset=root/"data/interim/opdi_finland"
subset.mkdir(parents=True,exist_ok=True)
airports=pd.read_csv(Path(__file__).resolve().parents[1]/"configs/finland_airports.csv").icao.tolist()
session=requests.Session()
report=[]
for month in months:
    m=month.strftime("%Y%m")
    name=f"flight_list_{m}.parquet"
    url="https://www.eurocontrol.int/performance/data/download/OPDI/v002/flight_list/"+name
    path=dest/name
    target=subset/f"finland_{m}.parquet"
    try:
        if not path.exists():
            temp=path.with_suffix(".part")
            for attempt in range(3):
                try:
                    print("Downloading",m,flush=True)
                    with session.get(url,stream=True,timeout=(30,180)) as r:
                        r.raise_for_status()
                        with temp.open("wb") as f:
                            for chunk in r.iter_content(2**20):
                                f.write(chunk)
                    pq.ParquetFile(temp)
                    temp.replace(path)
                    break
                except (requests.RequestException, OSError, pa.ArrowInvalid):
                    if attempt==2:
                        raise
                    time.sleep(2**(attempt+1))
        pf=pq.ParquetFile(path)
        fields={c.lower():c for c in pf.schema_arrow.names}
        if not {"adep","ades"}.issubset(fields):
            raise ValueError(f"Missing airport fields: {pf.schema_arrow.names}")
        # Keep operational fields only; omit aircraft identifiers and callsigns.
        selected=[fields[c] for c in ["id","adep","ades","dof","first_seen","last_seen","icao_aircraft_class","icao_operator","source"] if c in fields]
        temp=target.with_suffix(".part")
        rows=0
        with pq.ParquetWriter(temp,pa.schema([pf.schema_arrow.field(c) for c in selected]),compression="zstd") as writer:
            for batch in pf.iter_batches(batch_size=65536,columns=selected):
                t=pa.Table.from_batches([batch])
                dep=pc.is_in(pc.cast(t[fields["adep"]],pa.string()),value_set=pa.array(airports))
                arr=pc.is_in(pc.cast(t[fields["ades"]],pa.string()),value_set=pa.array(airports))
                filtered=t.filter(pc.or_(dep,arr))
                writer.write_table(filtered)
                rows+=len(filtered)
        temp.replace(target)
        print(m,"source",pf.metadata.num_rows,"Finnish connected",rows,"columns",selected,flush=True)
        report.append({"month":m,"source_rows":pf.metadata.num_rows,"finland_rows":rows,"bytes":path.stat().st_size,"status":"ok"})
    except Exception as exc:
        report.append({"month":m,"status":"failed","error":str(exc)})
        print("FAILED",m,exc,flush=True)
    finally:
        out=root/"results"/f"opdi_coverage_{a.start}_{a.end}.csv"
        out.parent.mkdir(exist_ok=True,parents=True)
        pd.DataFrame(report).to_csv(out,index=False)
print(pd.DataFrame(report).to_string(index=False))
if any(r["status"]!="ok" for r in report):
    raise SystemExit(1)
