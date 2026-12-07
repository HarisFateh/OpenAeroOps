"""Spatiotemporal airport-weather graph benchmark, not a flight-delay model."""
import os,json,copy
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from torch import nn
from sklearn.metrics import brier_score_loss,average_precision_score,roc_auc_score
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root=Path(os.environ["AERO_ROOT"])
out=root/"results/finland_weather_graph_v1"
out.mkdir(parents=True,exist_ok=True)
modeldir=root/"models/finland_weather_graph_v1"
modeldir.mkdir(parents=True,exist_ok=True)
assert torch.cuda.is_available(),"GPU required"
device="cuda"
torch.manual_seed(42)
torch.cuda.manual_seed_all(42)
print("GPU:",torch.cuda.get_device_name(0),"PyTorch:",torch.__version__,flush=True)
d=pd.read_parquet(root/"data/processed/finland_weather_v1/weather_daily.parquet")
d["date"]=pd.to_datetime(d.date,utc=True)
codes=sorted(d.airport.unique())
days=pd.date_range(d.date.min(),d.date.max(),freq="D",tz="UTC")
assert not d.duplicated(["date","airport"]).any()
d=d.set_index(["date","airport"]).reindex(pd.MultiIndex.from_product([days,codes],names=["date","airport"]))
F=["temperature_mean_c","temperature_min_c","wind_max_ms","visibility_min_km",
   "subzero_observation_fraction","low_visibility_observation_fraction"]
N=len(codes)
raw=d[F].to_numpy(dtype=np.float32).reshape(len(days),N,len(F))
ok=(d.wind_valid.ge(24)&d.visibility_valid.ge(24)).to_numpy().reshape(len(days),N)
event=(d.visibility_min_km.lt(1)|d.wind_max_ms.ge(15)).to_numpy(dtype=np.float32).reshape(len(days),N)

# Graph from training-period temperature anomalies only, not from routes or test data.
# Each node connects to its four strongest positively correlated stations.
train_days=days.year<=2024
temps=pd.DataFrame(raw[:,:,0],index=days,columns=codes).loc[train_days]
anomaly=temps-temps.groupby(temps.index.month).transform("mean")
corr=anomaly.corr(min_periods=90).fillna(0).to_numpy()
adj=np.zeros((N,N),dtype=np.float32)
for i in range(N):
    order=np.argsort(-corr[i])
    neighbors=[j for j in order if j!=i and corr[i,j]>0][:4]
    adj[i,neighbors]=corr[i,neighbors]
adj=np.maximum(adj,adj.T)
np.fill_diagonal(adj,1.)
adj=adj/adj.sum(axis=1,keepdims=True)
pd.DataFrame(adj,index=codes,columns=codes).to_csv(out/"adjacency.csv",index_label="airport")
A=torch.tensor(adj,device=device)
identity=torch.eye(N,device=device)

# Match v1 windows exactly: fourteen days ending at t-2, target day t.
target=np.arange(15,len(days))
x=np.stack([raw[t-15:t-1] for t in target]) # time, window, airport, feature
y=event[target]
mask=ok[target]
dt=days[target]
split=np.where(dt.year<=2024,0,np.where(dt.year==2025,1,2))
# Standardize using training input windows; include missingness indicators.
mu=np.nanmean(x[split==0],axis=(0,1,2))
sd=np.maximum(np.nanstd(x[split==0],axis=(0,1,2)),1e-6)
miss=~np.isfinite(x)
x=np.concatenate([np.where(miss,0,(x-mu)/sd),miss.astype(np.float32)],axis=-1).astype(np.float32)
phase=(dt.dayofyear.to_numpy()-1)/365.2425
cal=np.stack([np.sin(2*np.pi*phase),np.cos(2*np.pi*phase)],axis=1).astype(np.float32)
X=torch.tensor(x,device=device); Y=torch.tensor(y,device=device)
M=torch.tensor(mask,device=device); C=torch.tensor(cal,device=device)
idx=[torch.tensor(np.where(split==i)[0],device=device) for i in range(3)]
counts={k:int(mask[split==i].sum()) for i,k in enumerate(["train","validation","test"])}
print("Eligible samples:",counts,flush=True)
assert counts=={"train":36094,"validation":7291,"test":6800},"Unexpected comparison cohort"

class GraphGRU(nn.Module):
    def __init__(self):
        super().__init__()
        self.local=nn.Linear(X.shape[-1],32)
        self.neighbor=nn.Linear(X.shape[-1],32)
        self.gru=nn.GRU(64,64,batch_first=True)
        self.emb=nn.Embedding(N,16)
        self.head=nn.Sequential(nn.Linear(82,64),nn.GELU(),nn.Dropout(.1),nn.Linear(64,1))
    def forward(self,x,c,graph):
        # Weighted messages from neighboring airports at the same historical time.
        neighbor=torch.einsum("ij,btjf->btif",graph,x)
        z=torch.cat([self.local(x),self.neighbor(neighbor)],dim=-1)
        b,t,n,f=z.shape
        z=z.permute(0,2,1,3).reshape(b*n,t,f)
        z=self.gru(z)[0][:,-1].reshape(b,n,64)
        emb=self.emb(torch.arange(N,device=x.device)).unsqueeze(0).expand(b,-1,-1)
        cal=c[:,None,:].expand(-1,n,-1)
        return self.head(torch.cat([z,emb,cal],dim=-1)).squeeze(-1)
def predict(model,ind,graph):
    model.eval()
    with torch.no_grad():
        return torch.cat([model(X[j],C[j],graph).sigmoid() for j in ind.split(64)]).cpu().numpy()
def metrics(yy,p,mm):
    yy=yy[mm]; p=p[mm]
    return {"n":int(len(yy)),"event_rate":float(yy.mean()),
            "brier":float(brier_score_loss(yy,p)),
            "average_precision":float(average_precision_score(yy,p)) if yy.sum()>0 else None,
            "roc_auc":float(roc_auc_score(yy,p)) if len(np.unique(yy))>1 else None}
results={}; fits={}
# Climatology baseline from training only, smoothing towards pooled event rate.
rate=y[split==0][mask[split==0]].mean()
clim=np.zeros((12,N))
for m in range(1,13):
    sel=(split==0)&(dt.month==m)
    clim[m-1]=((y[sel]*mask[sel]).sum(0)+10*rate)/(mask[sel].sum(0)+10)
base=clim[dt.month.to_numpy()-1]
results["climatology"]={"validation":metrics(y[split==1],base[split==1],mask[split==1])}
for name,graph in [("isolated_gru",identity),("graph_gru",A)]:
    # Same seed and architecture for the graph ablation.
    torch.manual_seed(42); torch.cuda.manual_seed_all(42)
    model=GraphGRU().to(device)
    opt=torch.optim.AdamW(model.parameters(),lr=.001,weight_decay=.01)
    best=float("inf"); hist=[]
    for epoch in range(1,61):
        model.train()
        order=idx[0][torch.randperm(len(idx[0]),device=device)]
        for j in order.split(32):
            opt.zero_grad(set_to_none=True)
            logits=model(X[j],C[j],graph)
            eligible=M[j]
            loss=nn.functional.binary_cross_entropy_with_logits(logits[eligible],Y[j][eligible])
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(),1.)
            opt.step()
        p=predict(model,idx[1],graph)
        b=metrics(y[split==1],p,mask[split==1])["brier"]
        hist.append(b)
        print(name,epoch,"validation Brier",round(b,6),flush=True)
        if b<best-1e-6:
            best=b; best_epoch=epoch; state=copy.deepcopy(model.state_dict())
        elif epoch-best_epoch>=8:
            break
    model.load_state_dict(state)
    results[name]={"best_epoch":best_epoch,"history":hist,"validation":metrics(y[split==1],predict(model,idx[1],graph),mask[split==1])}
    fits[name]=(model,graph)
    torch.save({"state_dict":{k:v.cpu() for k,v in state.items()},"airport_codes":codes,
                "features":F,"mean":mu.tolist(),"std":sd.tolist(),"graph":graph.cpu(),
                "window":14,"last_lag":2},modeldir/(name+".pt"))
selected=min(results,key=lambda n:results[n]["validation"]["brier"])
print("VALIDATION SELECTED:",selected,flush=True)
preds={"climatology":base[split==2]}
for name,(model,graph) in fits.items():
    preds[name]=predict(model,idx[2],graph)
testmask=mask[split==2]; testy=y[split==2]
per=[]
for name,p in preds.items():
    results[name]["test"]=metrics(testy,p,testmask)
    for i,c in enumerate(codes):
        if testmask[:,i].any():
            per.append({"model":name,"airport":c,**metrics(testy[:,i],p[:,i],testmask[:,i])})
pd.DataFrame(per).to_csv(out/"airport_metrics.csv",index=False)
table=pd.DataFrame([{"model":n,"split":s,**r[s]} for n,r in results.items() for s in ["validation","test"]])
table.to_csv(out/"metrics.csv",index=False)
# Save matched predictions locally for future paired uncertainty and allocation studies.
ti,ai=np.where(testmask)
pred=pd.DataFrame({"date":dt[split==2][ti],"airport":np.array(codes)[ai],"event":testy[ti,ai]})
for n,p in preds.items(): pred[n]=p[ti,ai]
pred.to_csv(out/"predictions_local.csv",index=False)
summary={"splits":counts,"selected":selected,"results":results,
         "graph":"Training-only deseasonalized temperature correlation, four nearest positive neighbors per airport, symmetrized and row-normalized",
         "warning":"Weather-event proxy, not flight disruption; reused 2026 evaluation period is exploratory, not a fresh untouched test. Historical weather availability assumed."}
(out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
plt.rcParams.update({"axes.spines.top":False,"axes.spines.right":False,"svg.fonttype":"none"})
fig,ax=plt.subplots(figsize=(7,4))
for n in fits: ax.plot(range(1,len(results[n]["history"])+1),results[n]["history"],label=n)
ax.axhline(results["climatology"]["validation"]["brier"],ls="--",color="gray",label="Climatology")
ax.set(xlabel="Epoch",ylabel="Validation Brier score",title="Spatiotemporal weather graph benchmark")
ax.legend(frameon=False);fig.tight_layout();fig.savefig(out/"learning_curves.svg");plt.close(fig)
print(table.to_string(index=False),flush=True)
print("Saved:",out,flush=True)
