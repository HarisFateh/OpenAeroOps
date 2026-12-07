"""Single-GPU airport-embedding MLP benchmark with temporal validation."""
import os,json,time,copy,hashlib
from pathlib import Path
import numpy as np
import torch
from torch import nn
root=Path(os.environ["AERO_ROOT"])
src=root/"data/processed/multi_airport_v1"
out=root/"results/multi_airport_gpu_v1"
out.mkdir(parents=True,exist_ok=True)
modeldir=root/"models/multi_airport_gpu_v1"
modeldir.mkdir(parents=True,exist_ok=True)
assert torch.cuda.is_available(),"CUDA unavailable; run on GPU compute node"
torch.manual_seed(42)
torch.cuda.manual_seed_all(42)
torch.set_float32_matmul_precision("high")
device="cuda"
print("GPU:",torch.cuda.get_device_name(0),"PyTorch:",torch.__version__,flush=True)
data=np.load(src/"training.npz")
meta=json.loads((src/"metadata.json").read_text())
x=torch.tensor(data["x"],device=device)
y=torch.tensor(data["y"],device=device)
a=torch.tensor(data["airport"],device=device)
s=torch.tensor(data["split"],device=device)
h=torch.tensor(data["helsinki"],device=device)
idx=[torch.where(s==i)[0] for i in range(3)]
n=meta["airports"]
batch=8192
def metrics(actual,pred):
    err=pred-actual
    return {"n":int(actual.numel()),"mae":err.abs().mean().item(),"rmse":err.square().mean().sqrt().item(),"bias":err.mean().item()}
class Net(nn.Module):
    def __init__(self,k):
        super().__init__()
        self.emb=nn.Embedding(n,32)
        self.net=nn.Sequential(nn.Linear(k+32,128),nn.LayerNorm(128),nn.GELU(),nn.Dropout(.10),
             nn.Linear(128,128),nn.GELU(),nn.Linear(128,64),nn.GELU(),nn.Linear(64,1))
    def forward(self,z,i):
        return torch.nn.functional.softplus(self.net(torch.cat([z,self.emb(i)],dim=1))).squeeze(1)
def evaluate(pred,ind):
    result={"all":metrics(y[ind],pred)}
    mask=h[ind]
    if mask.any():
        result["EFHK"]=metrics(y[ind][mask],pred[mask])
    return result
# Airport-specific mean and month-independent baselines, training only.
sums=torch.zeros(n,device=device).scatter_add_(0,a[idx[0]],y[idx[0]])
counts=torch.zeros(n,device=device).scatter_add_(0,a[idx[0]],torch.ones_like(y[idx[0]]))
means=sums/counts.clamp_min(1)
baseline={name:evaluate(means[a[ind]],ind) for name,ind in zip(["validation","test"],idx[1:])}
results={"airport_mean_baseline":baseline}
for name,k in [("calendar",4),("archive_lag60_assumed",x.shape[1])]:
    start=time.time()
    mu=x[idx[0],:k].mean(0)
    sd=x[idx[0],:k].std(0).clamp_min(1e-6)
    z=(x[:,:k]-mu)/sd
    model=Net(k).to(device)
    opt=torch.optim.AdamW(model.parameters(),lr=.002,weight_decay=.01)
    best=float("inf")
    history=[]
    best_state=None
    patience=8
    for epoch in range(1,61):
        model.train()
        order=idx[0][torch.randperm(len(idx[0]),device=device)]
        for ids in order.split(batch):
            opt.zero_grad(set_to_none=True)
            loss=(model(z[ids],a[ids])-y[ids]).abs().mean()
            loss.backward()
            opt.step()
        model.eval()
        with torch.no_grad():
            p=torch.cat([model(z[i],a[i]) for i in idx[1].split(batch)])
            score=metrics(y[idx[1]],p)["mae"]
        history.append({"epoch":epoch,"validation_mae":score})
        print(name,epoch,round(score,4),flush=True)
        if score<best-1e-5:
            best=score
            best_epoch=epoch
            best_state=copy.deepcopy(model.state_dict())
        elif epoch-best_epoch>=patience:
            break
    model.load_state_dict(best_state)
    model.eval()
    with torch.no_grad():
        scores={label:evaluate(torch.cat([model(z[i],a[i]) for i in ind.split(batch)]),ind)
                for label,ind in zip(["validation","test"],idx[1:])}
    torch.save({"state_dict":{k:v.cpu() for k,v in best_state.items()},"mean":mu.cpu(),"std":sd.cpu(),
                "features":meta["features"][:k],"airport_vocabulary":meta["airport_vocabulary"],
                "best_epoch":best_epoch},modeldir/(name+".pt"))
    results[name]={"best_epoch":best_epoch,"seconds":time.time()-start,"scores":scores,"history":history}
    print(json.dumps({name:results[name]["scores"]},indent=2),flush=True)
summary={"gpu":torch.cuda.get_device_name(0),"torch":torch.__version__,"seed":42,
         "data_sha256":hashlib.sha256((src/"training.npz").read_bytes()).hexdigest(),
         "splits":meta["splits"],"availability":meta["archive_availability"],"results":results}
(out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
print("Saved:",out,flush=True)
