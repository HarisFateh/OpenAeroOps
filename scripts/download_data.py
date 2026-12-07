"""Acquire source datasets without redistributing them."""
import io
import os
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse
import pandas as pd
import requests

root = Path(os.environ["AERO_ROOT"]) / "data/raw"
index = "https://ansperformance.eu/csv/"
years = range(2020, 2027)
groups = ["airport_traffic", "all_pre_departure_delays", "atc_pre_departure_delays", "atfm_slot_adherence"]
wanted = {f"{g}_{y}.csv" for g in groups for y in years} | {f"apt_dly_{y}.csv.bz2" for y in years}

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = {}

    def handle_starttag(self, tag, attrs):
        if tag == "a" and (href := dict(attrs).get("href")):
            url = urljoin(index, href)
            name = Path(urlparse(url).path).name
            if name in wanted:
                self.links[name] = url

session = requests.Session()
session.headers["User-Agent"] = "OpenAeroOps Research/0.1"
r = session.get(index, timeout=120)
r.raise_for_status()
parser = Links()
parser.feed(r.text)
missing = wanted - parser.links.keys()
if missing:
    raise RuntimeError(f"Missing catalogue links: {sorted(missing)}")
aviation = root / "eurocontrol"
aviation.mkdir(parents=True, exist_ok=True)
for name, url in sorted(parser.links.items()):
    target = aviation / name
    if target.exists() and target.stat().st_size:
        print("SKIP", name)
        continue
    temp = target.with_name(name + ".part")
    with session.get(url, timeout=180, stream=True) as r:
        r.raise_for_status()
        if "text/html" in r.headers.get("Content-Type", "").lower():
            raise ValueError(f"Unexpected HTML: {name}")
        with temp.open("wb") as out:
            for chunk in r.iter_content(1024 * 1024):
                out.write(chunk)
    if not temp.stat().st_size:
        raise ValueError(f"Empty download: {name}")
    temp.replace(target)
    print("SAVED", name)

weather = root / "weather"
weather.mkdir(parents=True, exist_ok=True)
url = "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py"
for year in years:
    target = weather / f"EFHK_{year}_METAR.csv"
    if target.exists() and target.stat().st_size:
        print("SKIP", target.name)
        continue
    end = min(date(year + 1, 1, 1), date(2026, 12, 7))
    params = dict(station="EFHK", network="FI__ASOS", data="all", year1=year, month1=1, day1=1,
                  year2=end.year, month2=end.month, day2=end.day, tz="Etc/UTC",
                  format="onlycomma", missing="M", report_type=[3, 4])
    r = session.get(url, params=params, timeout=300)
    r.raise_for_status()
    df = pd.read_csv(io.StringIO(r.text), comment="#", na_values=["M"], low_memory=False)
    if df.empty or not {"station", "valid", "tmpf", "sknt"}.issubset(df.columns):
        raise ValueError(f"Unexpected weather response for {year}")
    temp = target.with_name(target.name + ".part")
    df.to_csv(temp, index=False)
    temp.replace(target)
    print("SAVED", target.name, len(df))
