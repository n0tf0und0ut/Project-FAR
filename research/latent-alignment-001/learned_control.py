"""Synthetic learned causal-transformer control, not pretrained LLM evidence."""
import json
import torch
from torch import nn
from pilot import fit, apply, replace

N = 128

class Tiny(nn.Module):
    def __init__(self, width):
        super().__init__()
        self.emb = nn.Embedding(N+3,width)
        self.pos = nn.Parameter(torch.zeros(2,width))
        self.blocks = nn.ModuleList([nn.TransformerEncoderLayer(width,4,2*width,dropout=0,batch_first=True) for _ in range(2)])
        self.head = nn.Linear(width,2)
    def forward(self, x):
        h = self.emb(x)+self.pos
        mask = torch.tensor([[False,True],[False,False]])
        for block in self.blocks:
            h = block(h,src_mask=mask)
        return self.head(h[:,1])


def train(seed,width,x,y):
    torch.manual_seed(seed)
    m=Tiny(width)
    opt=torch.optim.AdamW(m.parameters(),lr=.01)
    for _ in range(220):
        opt.zero_grad()
        loss=nn.functional.cross_entropy(m(x),y)
        loss.backward(); opt.step()
    return m.eval()


@torch.inference_mode()
def run(m,x,patch=None):
    states=[]
    def hook(_,__,out):
        states.append(out[:,0].clone())
        if patch is not None:
            h=out.clone(); h[:,0]=patch.to(h); return h
    h=m.blocks[0].register_forward_hook(hook)
    try: pred=m(x).argmax(-1)
    finally: h.remove()
    return states[0],pred


def experiment(seed):
    g=torch.Generator().manual_seed(seed)
    bits=torch.tensor([[0,0],[0,1],[1,0],[1,1]]).repeat(N//4,1)[torch.randperm(N,generator=g)]
    labels=torch.stack([bits[:,0],bits[:,0]&bits[:,1],bits[:,0]|bits[:,1]],1)
    x=torch.tensor([[s,N+t] for s in range(N) for t in range(3)])
    y=labels.flatten()
    a,b=train(seed+1,16,x,y),train(seed+2,24,x,y)
    _,pa=run(a,x); _,pb=run(b,x)
    native={'A':int((pa==y).sum()),'B':int((pb==y).sum()),'total':len(y)}
    keys=x[::3]; za,_=run(a,keys); zb,_=run(b,keys)
    idx=torch.randperm(N,generator=g); cal,held=idx[:96],idx[96:]
    m=fit(za[cal],zb[cal]); shuffled=fit(za[cal],zb[cal.roll(1)])
    results={}; rows=[]
    for task,name in enumerate(['fact','AND','OR']):
        # Select counterfactual source/recipient pairs with opposite true labels.
        recipients=torch.stack([next(r for r in held if labels[r,task]!=labels[d,task]) for d in held])
        queries=torch.stack([recipients,torch.full_like(recipients,N+task)],1)
        targets=labels[held,task]
        preds={'native':run(b,queries)[1], 'self':run(b,queries,zb[held])[1], 'cross':run(b,queries,apply(za[held],m))[1], 'shuffled':run(b,queries,apply(za[held],shuffled))[1]}
        results[name]={k:int((v==targets).sum()) for k,v in preds.items()}|{'total':len(held)}
        rows.extend({'task':name,'donor':int(d),'recipient':int(r),'target':int(t),'predictions':{k:int(v[i]) for k,v in preds.items()}} for i,(d,r,t) in enumerate(zip(held,recipients,targets)))
    return {'seed':seed,'native_training_domain':native,'calibration_ids':cal.tolist(),'heldout_alignment_ids':held.tolist(),'counts':results,'rows':rows}

if __name__=='__main__':
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    print(json.dumps({'scope':'synthetic learned models; all subjects seen in model training; held out from map fit; exploratory only','runs':[experiment(s) for s in [41,42,43]]},indent=2))
