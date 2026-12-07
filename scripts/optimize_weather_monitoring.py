"""Retrospective monitoring allocation; no actual aviation recovery claims."""
import os,json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import milp, Bounds, LinearConstraint
root=Path(os.environ["AERO_ROOT"])
src=root/"results/finland_weather_graph_v1"
out=root/"results/finland_monitoring_v1"; out.mkdir(parents=True,exist_ok=True)
d=pd.read_csv(src/"predictions_local.csv")
summary=json.loads((src/"summary.json").read_text())
selected=summary["selected"]
# Fixed illustrative staffing budget: up to five airports per day.
# No false-negative costs, staffing data or recovery outcomes are available.
budget=5
rows=[]
for date,g in d.groupby("date",sort=True):
    # Existing retrospective target coverage mask restricts candidates.
    # This is an evaluation convenience, not an available live decision input.
    for model in dict.fromkeys(["climatology",selected]):
        p=g[model].to_numpy(dtype=float)
        n=len(p); k=min(n,budget)
        result=milp(c=-p,integrality=np.ones(n),bounds=Bounds(np.zeros(n),np.ones(n)),
                    constraints=LinearConstraint(np.ones((1,n)),[k],[k]))
        if not result.success: raise RuntimeError(result.message)
        chosen=result.x>.5
        rows.append({"date":date,"model":model,"eligible_airports":n,
                     "selected_airports":int(chosen.sum()),"event_days":int(g.event.sum()),
                     "captured_events":int(g.event.to_numpy()[chosen].sum()),
                     "expected_events":float(p[chosen].sum())})
r=pd.DataFrame(rows);r.to_csv(out/"daily_allocation.csv",index=False)
a=r.groupby("model")[["selected_airports","event_days","captured_events","expected_events"]].sum()
a["event_capture_fraction"]=a.captured_events/a.event_days
a["events_per_monitoring_slot"]=a.captured_events/a.selected_airports
a.to_csv(out/"metrics.csv")
print(a.to_string(),flush=True)
(out/"summary.json").write_text(json.dumps({"budget":budget,"selected_by_validation":selected,
    "warning":"Illustrative retrospective monitoring allocation, not operational resource planning or flight recovery. Eligibility uses retrospective observation coverage. Reused evaluation period; no causal or economic benefit claimed.",
    "metrics":a.reset_index().to_dict("records")},indent=2)+"\n")
