"""Inspect official Finavia Excel workbook layouts before schema-specific extraction."""
import os
from pathlib import Path
import pandas as pd
root=Path(os.environ["AERO_ROOT"])
for p in sorted((root/"data/raw/finavia").glob("*.xlsx")):
    with pd.ExcelFile(p,engine="openpyxl") as book:
        print("\nFILE:",p.name,"SHEETS:",book.sheet_names,flush=True)
        for sheet in book.sheet_names:
            df=pd.read_excel(book,sheet_name=sheet,header=None,nrows=8)
            print("SHEET:",sheet,flush=True)
            print(df.iloc[:,:12].to_string(index=False,header=False),flush=True)
