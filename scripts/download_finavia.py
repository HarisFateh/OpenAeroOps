"""Download official Finavia workbooks with source manifest; no schema assumptions."""
import os
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin,urlparse,unquote
import json
import requests
from datetime import datetime,timezone

url="https://www.finavia.fi/en/about-finavia/about-air-traffic/traffic-statistics"
dest=Path(os.environ["AERO_ROOT"])/"data/raw/finavia"
dest.mkdir(exist_ok=True,parents=True)
class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links=[]
        self.href=None
        self.label=[]
    def handle_starttag(self,tag,attrs):
        if tag=="a":
            self.href=dict(attrs).get("href")
            self.label=[]
    def handle_data(self,data):
        if self.href:
            self.label.append(data)
    def handle_endtag(self,tag):
        if tag=="a" and self.href:
            u=urljoin(url,self.href)
            if urlparse(u).path.lower().endswith((".xls",".xlsx")):
                self.links.append((u," ".join(" ".join(self.label).split())))
            self.href=None
session=requests.Session()
r=session.get(url,timeout=90)
r.raise_for_status()
parser=Links()
parser.feed(r.text)
manifest=[]
for u,label in dict(parser.links).items():
    name=Path(unquote(urlparse(u).path)).name
    path=dest/name
    if not path.exists():
        r=session.get(u,timeout=120)
        r.raise_for_status()
        if not r.content.startswith((b"PK",bytes.fromhex("D0CF11E0"))):
            raise ValueError(f"Not an Excel workbook: {u}")
        temp=path.with_suffix(".part")
        temp.write_bytes(r.content)
        temp.replace(path)
    manifest.append(dict(file=name,label=label,url=u,bytes=path.stat().st_size))
    print(name,label,path.stat().st_size,flush=True)
if not manifest:
    raise RuntimeError("No Excel links found")
(dest/"manifest.json").write_text(json.dumps({"source":"Finavia Corp.","retrieved_utc":datetime.now(timezone.utc).isoformat(),"files":manifest},indent=2)+"\n")
print("Workbooks:",len(manifest))
