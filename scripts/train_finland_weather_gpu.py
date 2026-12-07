"""GPU weather-event benchmark. Events are research proxies, not aviation safety limits."""
import os,json,copy
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from torch import nn
from sklearn.metrics import average_precision_score,roc_auc_score,brier_score_loss
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root=Path(os.environ["AERO_ROOT"])
out=root/"results/finland_weather_gpu_v1"; out.mkdir(parents=True,exist_ok=True)
models=root/"models/finland_weather_gpu_v1"; models.mkdir(parents=True,exist_ok=True)
assert torch.cuda.is_available(),"GPU required"
torch.manual_seed(42); torch.cuda.manual_seed_all(42)
device="cuda"
print(torch.cuda.get_device_name(0),torch.__version__,flush=True)
d=pd.read_parquet(root/"data/processed/finland_weather_v1/weather_daily.parquet")
d["date"]=pd.to_datetime(d.date,utc=True)
features=["temperature_mean_c","temperature_min_c","wind_max_ms","visibility_min_km",
          "subzero_observation_fraction","low_visibility_observation_fraction"]
codes=sorted(d.airport.unique())
xs=[]; ys=[]; aa=[]; dates=[]; past=[]
for i,c in enumerate(codes):
    g=d[d.airport.eq(c)].sort_values("date").set_index("date")
    assert g.index.equals(pd.date_range(g.index.min(),g.index.max(),freq="D",tz="UTC"))
    x=g[features].to_numpy(dtype=np.float32)
    ok=(g.wind_valid.ge(24)&g.visibility_valid.ge(24)).to_numpy()
    event=(g.visibility_min_km.lt(1)|g.wind_max_ms.ge(15)).to_numpy(dtype=np.float32)
    for t in range(15,len(g)):
        if not ok[t]: continue
        xs.append(x[t-15:t-1]) # 14 days ending at t-2
        ys.append(event[t]); aa.append(i); dates.append(g.index[t])
        past.append(event[t-2] if ok[t-2] else np.nan)
x=np.array(xs); y=np.array(ys,dtype=np.float32); a=np.array(aa,dtype=np.int64)
dt=pd.DatetimeIndex(dates); month=dt.month.to_numpy(); year=dt.year.to_numpy()
split=np.where(year<=2024,0,np.where(year==2025,1,2))
train=split==0
mu=np.nanmean(x[train],axis=(0,1)); sd=np.nanstd(x[train],axis=(0,1)); sd=np.maximum(sd,1e-6)
missing=~np.isfinite(x)
x=np.concatenate([np.where(missing,0,(x-mu)/sd),missing.astype(np.float32)],axis=2).astype(np.float32)
phase=(dt.dayofyear.to_numpy()-1)/365.2425
calendar=np.stack([np.sin(2*np.pi*phase),np.cos(2*np.pi*phase)],axis=1).astype(np.float32)
X=torch.tensor(x,device=device); Y=torch.tensor(y,device=device); A=torch.tensor(a,device=device); C=torch.tensor(calendar,device=device)
idx=[torch.tensor(np.where(split==i)[0],device=device) for i in range(3)]
assert all(len(j)>0 for j in idx)
for i,n in enumerate(["train","validation","test"]):
    print(n,int((split==i).sum()),"event rate",float(y[split==i].mean()),flush=True)
def score(actual,p):
    return {"n":len(actual),"event_rate":float(actual.mean()),"brier":float(brier_score_loss(actual,p)),
            "average_precision":float(average_precision_score(actual,p)),
            "roc_auc":float(roc_auc_score(actual,p)) if len(np.unique(actual))>1 else None}
# Smoothed airport-month climatology; only training labels.
rate=float(y[train].mean())
clim=np.zeros((len(codes),12))
for i in range(len(codes)):
    for m in range(1,13):
        mask=train&(a==i)&(month==m)
        clim[i,m-1]=(y[mask].sum()+10*rate)/(mask.sum()+10)
base=clim[a,month-1]
persistence=np.where(np.isfinite(past),past,base)
results={}
preds={}
for name,p in [("airport_month_climatology",base),("lag2_persistence",persistence)]:
    results[name]={n:score(y[split==i],p[split==i]) for i,n in [(1,"validation"),(2,"test")]}
    preds[name]=p[split==2]
class Model(nn.Module):
    def __init__(self,kind):
        super().__init__()
        self.kind=kind
        self.emb=nn.Embedding(len(codes),16)
        self.proj=nn.Linear(X.shape[-1],64)
        if kind=="gru":
            self.seq=nn.GRU(64,64,batch_first=True)
        else:
            self.pos=nn.Parameter(torch.zeros(1,14,64))
            nn.init.normal_(self.pos,std=.02)
            self.seq=nn.TransformerEncoder(nn.TransformerEncoderLayer(64,4,128,.1,batch_first=True),2)
        self.head=nn.Sequential(nn.Linear(82,64),nn.GELU(),nn.Dropout(.1),nn.Linear(64,1))
    def forward(self,x,a,c):
        z=self.proj(x)
        if self.kind=="gru": z=self.seq(z)[0]
        else: z=self.seq(z+self.pos)
        return self.head(torch.cat([z[:,-1],self.emb(a),c],dim=1)).squeeze(1)
def predict(model,ind):
    model.eval()
    with torch.no_grad():
        return torch.cat([model(X[j],A[j],C[j]).sigmoid() for j in ind.split(1024)]).cpu().numpy()
for kind in ["gru","transformer"]:
    model=Model(kind).to(device)
    opt=torch.optim.AdamW(model.parameters(),lr=.001,weight_decay=.01)
    best=float("inf"); history=[]
    for epoch in range(1,61):
        model.train()
        order=idx[0][torch.randperm(len(idx[0]),device=device)]
        for j in order.split(512):
            opt.zero_grad(set_to_none=True)
            loss=nn.functional.binary_cross_entropy_with_logits(model(X[j],A[j],C[j]),Y[j])
            loss.backward(); nn.utils.clip_grad_norm_(model.parameters(),1.)
            opt.step()
        p=predict(model,idx[1])
        b=float(brier_score_loss(y[split==1],p))
        history.append(b)
        print(kind,epoch,"validation Brier",round(b,6),flush=True)
        if b<best-1e-6:
            best=b; best_epoch=epoch; state=copy.deepcopy(model.state_dict())
        elif epoch-best_epoch>=8: break
    model.load_state_dict(state)
    results[kind]={"best_epoch":best_epoch,"validation":score(y[split==1],predict(model,idx[1])),
                   "history":history}
    preds[kind]=predict(model,idx[2])
    torch.save({"state_dict":{k:v.cpu() for k,v in state.items()},"kind":kind,
                "airport_codes":codes,"features":features,"mean":mu.tolist(),"std":sd.tolist(),
                "window":14,"last_lag":2},models/(kind+".pt"))
selected=min(results,key=lambda k:results[k]["validation"]["brier"])
for name,p in preds.items(): results[name]["test"]=score(y[split==2],p)
summary={"event_definition":"Daily observed visibility <1 km OR observed maximum wind >=15 m/s; proxy, not operational limit",
         "target_coverage_filter":"At least 24 valid wind and visibility observations each",
         "cutoff":"00 UTC on target date; input through day t-2; historical availability assumed",
         "splits":{n:int((split==i).sum()) for i,n in enumerate(["train","validation","test"])},
         "selected_on_validation":selected,"results":results}
(out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
metrics=pd.DataFrame([{"model":n,"split":s,**r[s]} for n,r in results.items() for s in ["validation","test"]])
metrics.to_csv(out/"metrics.csv",index=False)
testmask=split==2
per=[]
for n,p in preds.items():
    for i,c in enumerate(codes):
        mask=a[testmask]==i
        if mask.any(): per.append({"model":n,"airport":c,**score(y[testmask][mask],p[mask])})
pd.DataFrame(per).to_csv(out/"airport_metrics.csv",index=False)
plt.rcParams.update({"axes.spines.top":False,"axes.spines.right":False,"svg.fonttype":"none"})
fig,ax=plt.subplots(figsize=(7,3.8))
for n in ["gru","transformer"]: ax.plot(range(1,len(results[n]["history"])+1),results[n]["history"],label=n.upper())
ax.axhline(results["airport_month_climatology"]["validation"]["brier"],ls="--",color="gray",label="Climatology")
ax.set(xlabel="Epoch",ylabel="Validation Brier score",title="Finnish weather-event forecasting")
ax.legend(frameon=False); fig.tight_layout(); fig.savefig(out/"learning_curves.svg"); plt.close(fig)
print("VALIDATION SELECTED:",selected,flush=True)
print(metrics.to_string(index=False),flush=True)
print("Saved:",out)
