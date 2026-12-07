"""Download and audit Finnish civilian airport METAR observations.

Default: 2025 pilot. Supply --start 2020 --end 2026 for full acquisition.
Source timestamps UTC. The final year is capped at 2026-12-07 exclusive.
"""
import argparse
import io
import os
import time
from pathlib import Path
import pandas as pd
import requests

parser = argparse.ArgumentParser()
parser.add_argument("--start",type=int,default=2025)
parser.add_argument("--end",type=int,default=2025)
args=parser.parse_args()
if not 2020 <= args.start <= args.end <= 2026:
    parser.error("Choose years 2020 through 2026")
root=Path(os.environ["AERO_ROOT"])
dest=root/"data/raw/weather"
dest.mkdir(parents=True,exist_ok=True)
stations=pd.read_csv(Path(__file__).resolve().parents[1]/"configs/finland_airports.csv")
url="https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py"
session=requests.Session()
session.headers["User-Agent"]="OpenAeroOps Research/0.1"
results=[]
required={"station","valid","tmpf","sknt","vsby","metar"}
for station in stations.icao:
    for year in range(args.start,args.end+1):
        path=dest/f"{station}_{year}_METAR.csv"
        end=pd.Timestamp(min(f"{year+1}-01-01","2026-12-07"),tz="UTC")
        start=pd.Timestamp(f"{year}-01-01",tz="UTC")
        try:
            if path.exists() and path.stat().st_size:
                df=pd.read_csv(path,low_memory=False)
                status="existing"
            else:
                params=dict(station=station,network="FI__ASOS",data="all",
                            year1=year,month1=1,day1=1,
                            year2=end.year,month2=end.month,day2=end.day,
                            tz="Etc/UTC",format="onlycomma",missing="M",report_type=[3,4])
                response=None
                for attempt in range(3):
                    try:
                        response=session.get(url,params=params,timeout=180)
                        response.raise_for_status()
                        break
                    except requests.RequestException:
                        if attempt==2:
                            raise
                        time.sleep(2**(attempt+1))
                df=pd.read_csv(io.StringIO(response.text),comment="#",na_values=["M"],low_memory=False)
                status="downloaded"
                time.sleep(1)
            if not required.issubset(df.columns):
                raise ValueError("Unexpected response columns")
            if df.empty:
                results.append(dict(station=station,year=year,status="no_observations",rows=0,days=0))
                print(station,year,"NO OBSERVATIONS",flush=True)
                continue
            if not df.station.eq(station).all():
                raise ValueError("Unexpected station identifiers")
            dates=pd.to_datetime(df.valid,utc=True,format="mixed",errors="coerce")
            if dates.isna().any() or not ((dates>=start)&(dates<end)).all():
                raise ValueError("Invalid or out-of-range timestamps")
            if status=="downloaded":
                temp=path.with_name(path.name+".part")
                df.to_csv(temp,index=False)
                temp.replace(path)
            days=dates.dt.normalize().nunique()
            results.append(dict(station=station,year=year,status=status,rows=len(df),days=days,
                expected_days=(end-start).days,duplicate_timestamp_rows=int(dates.duplicated().sum()),
                temperature_missing=int(df.tmpf.isna().sum()),wind_missing=int(df.sknt.isna().sum()),
                visibility_missing=int(df.vsby.isna().sum()),start=str(dates.min()),end=str(dates.max())))
            print(station,year,status,len(df),"rows",days,"days",flush=True)
        except Exception as exc:
            results.append(dict(station=station,year=year,status="failed",error=str(exc)))
            print(station,year,"FAILED",str(exc),flush=True)
report=pd.DataFrame(results)
out=root/"results"/f"finland_metar_coverage_{args.start}_{args.end}.csv"
out.parent.mkdir(exist_ok=True,parents=True)
report.to_csv(out,index=False)
print("\nStatus counts:\n",report.status.value_counts().to_string())
print("Stations with observations:",report.loc[report.status.isin(["existing","downloaded"]),"station"].nunique())
print("Total observation rows:",report.get("rows",pd.Series(dtype=float)).sum())
print("Report:",out)
