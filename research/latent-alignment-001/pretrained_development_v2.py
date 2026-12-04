"""Development successor to failed fixed-layer pilot; not a confirmatory study."""
import hashlib
import json
import platform
import random
import time
import urllib.request
from pathlib import Path
import torch
import transformers
from huggingface_hub import snapshot_download
from pilot import Model, fit, apply

MODELS = [
    ("Qwen/Qwen2.5-0.5B","060db6499f32faf8b98477b0a26969ef7d8b9987",[3,6,9]),
    ("HuggingFaceTB/SmolLM2-360M","f8027fd0eaeea54caa13c31d31b9fdc459c38b49",[5,9,13]),
]
URL="https://rome.baulab.info/data/dsets/known_1000.json"
OUT=Path("latent-development-evidence")
BATCH=16
SEED=20261204

def save(name,value):
    OUT.mkdir(exist_ok=True)
    (OUT/name).write_text(json.dumps(value,indent=2,allow_nan=False)+"\n",encoding="utf-8")

def split(subject):
    bucket=int(hashlib.sha256((str(SEED)+"|"+subject.casefold().strip()).encode()).hexdigest()[:8],16)%10
    return "train" if bucket<6 else "validation" if bucket<8 else "test"

def rows(raw):
    seen=set()
    for r in sorted(raw,key=lambda x:x["known_id"]):
        s=r["subject"]
        if s.casefold().strip() in seen:
            continue
        seen.add(s.casefold().strip())
        prompt=r["prompt"]
        # The dataset's actual causal-tracing prompt, not its model prediction.
        if prompt.count(s)!=1:
            continue
        before,after=prompt.split(s,1)
        if not after or not r["attribute"]:
            continue
        yield {"id":r["known_id"],"subject":s,"prefix":before+s,"suffix":after,"answer":" "+r["attribute"].strip(),"relation":r["relation_id"],"split":split(s)}

def batch_input(m,rs):
    seq,pos=[],[]
    for r in rs:
        ids,p=m.prompt(r)
        seq.append(ids[0]);pos.append(p)
    lengths=torch.tensor([len(x) for x in seq])
    width=int(lengths.max())
    pad=m.tok.pad_token_id
    if pad is None: pad=m.tok.eos_token_id
    if pad is None: raise RuntimeError("no padding id")
    ids=torch.full((len(rs),width),pad,dtype=torch.long)
    mask=torch.zeros_like(ids)
    for i,x in enumerate(seq):
        ids[i,:len(x)]=x;mask[i,:len(x)]=1
    return ids,mask,torch.tensor(pos),lengths-1

@torch.inference_mode()
def capture(m,rs,layers):
    result={}
    for start in range(0,len(rs),BATCH):
        part=rs[start:start+BATCH]
        ids,mask,pos,last=batch_input(m,part)
        idx=torch.arange(len(part))
        o=m.net(input_ids=ids,attention_mask=mask,output_hidden_states=True,use_cache=False)
        preds=o.logits[idx,last].argmax(-1)
        for j,r in enumerate(part):
            # hidden_states[ell+1] = block ell output except final block (not selected).
            result[r["id"]]={"prediction":int(preds[j]),"keys":{l:o.hidden_states[l+1][j,pos[j]].double().clone() for l in layers}}
    return result

@torch.inference_mode()
def intervene(m,rs,layer,values):
    preds=[]
    for start in range(0,len(rs),BATCH):
        part=rs[start:start+BATCH]; patch=values[start:start+len(part)]
        ids,mask,pos,last=batch_input(m,part);idx=torch.arange(len(part))
        calls=[]
        def hook(_,__,out):
            h=out[0] if isinstance(out,tuple) else out
            h=h.clone();h[idx,pos]=patch.to(h);calls.append(1)
            return (h,*out[1:]) if isinstance(out,tuple) else h
        handle=m.net.model.layers[layer].register_forward_hook(hook)
        try:
            o=m.net(input_ids=ids,attention_mask=mask,use_cache=False)
        finally: handle.remove()
        if len(calls)!=1: raise RuntimeError("hook count")
        preds.extend(o.logits[idx,last].argmax(-1).tolist())
    return preds

def pairs(rs,m):
    result=[]
    for i,d in enumerate(rs):
        for j in range(1,len(rs)):
            r=rs[(i+j)%len(rs)]
            if d["relation"]!=r["relation"] or d["answer"].casefold()==r["answer"].casefold():
                continue
            try: target=m.target(dict(r,answer=d["answer"]))
            except ValueError: continue
            if target==m.target(r): continue
            result.append((d,r,target));break
    return result

def matrix(state,rs,layer):
    return torch.stack([state[r["id"]]["keys"][layer] for r in rs])

def evaluate(b,pairs_,layer,values):
    pred=intervene(b,[r for _,r,_ in pairs_],layer,values)
    return sum(p==t for p,(_,_,t) in zip(pred,pairs_)),pred

def random_map(m):
    ma,mb,R,s=m
    g=torch.Generator().manual_seed(SEED)
    u,_,v=torch.linalg.svd(torch.randn(R.shape,dtype=torch.float64,generator=g),full_matrices=False)
    return ma,mb,u@v,s

def main():
    start=time.perf_counter();torch.set_num_threads(2);torch.manual_seed(SEED)
    with urllib.request.urlopen(URL,timeout=30) as f: raw=f.read(4_000_000)
    source=json.loads(raw)
    save("source.json",source)
    save("intake.json",{"scope":"development only; public historical labels, not independent custody","source":URL,"source_sha256":hashlib.sha256(raw).hexdigest(),"models":MODELS,"python":platform.python_version(),"torch":torch.__version__,"transformers":transformers.__version__,"seed":SEED,"batch":BATCH})
    models=[]
    for model,rev,layers in MODELS:
        path=snapshot_download(model,revision=rev,allow_patterns=["*.json","*.safetensors","*.txt","*.model"],token=False)
        if Path(path).name!=rev: raise RuntimeError("revision mismatch")
        models.append(Model(path,layers[0]))
    a,b=models;la,lb=MODELS[0][2],MODELS[1][2]
    eligible=[];excluded=[]
    for r in rows(source):
        try:
            for m in models: m.prompt(r);m.target(r)
        except ValueError as e: excluded.append({"id":r["id"],"reason":str(e)})
        else: eligible.append(r)
    if not eligible: raise RuntimeError("empty eligible set")
    aa,bb=capture(a,eligible,la),capture(b,eligible,lb)
    recalled=[r for r in eligible if aa[r["id"]]["prediction"]==a.target(r) and bb[r["id"]]["prediction"]==b.target(r)]
    sets={s:[r for r in recalled if r["split"]==s] for s in ("train","validation","test")}
    pval,ptest=[pairs(sets[s],b) for s in ("validation","test")]
    counts={"source":len(source),"eligible":len(eligible),"mutually_recalled":len(recalled),"train":len(sets["train"]),"validation":len(sets["validation"]),"test":len(sets["test"]),"validation_pairs":len(pval),"test_pairs":len(ptest)}
    save("screening.json",{"counts":counts,"eligible":eligible,"excluded":excluded,"native_predictions":[{"id":r["id"],"a":aa[r["id"]]["prediction"],"b":bb[r["id"]]["prediction"],"target_a":a.target(r),"target_b":b.target(r)} for r in eligible],"recalled_ids":[r["id"] for r in recalled]})
    print(json.dumps({"screening":counts}),flush=True)
    if len(sets["train"])<30 or min(len(pval),len(ptest))<12:
        result={"status":"STOPPED_INSUFFICIENT_MUTUALLY_RECALLED_PAIRS","counts":counts}
        save("results.json",result);print(json.dumps(result));return
    grid=[]
    for x in la:
        for y in lb:
            m=fit(matrix(aa,sets["train"],x),matrix(bb,sets["train"],y))
            v=apply(matrix(aa,[d for d,_,_ in pval],x),m)
            n,preds=evaluate(b,pval,y,v)
            grid.append({"donor_layer":x,"recipient_layer":y,"correct":n,"predictions":preds})
    best=sorted(grid,key=lambda r:(-r["correct"],r["donor_layer"],r["recipient_layer"]))[0]
    save("validation.json",{"pairs":[{"donor":d["id"],"recipient":r["id"],"target":t} for d,r,t in pval],"grid":grid,"selected":best})
    x,y=best["donor_layer"],best["recipient_layer"]
    xt,yt=matrix(aa,sets["train"],x),matrix(bb,sets["train"],y)
    m=fit(xt,yt)
    sh=fit(xt,yt.roll(1,0))
    z=matrix(aa,[d for d,_,_ in ptest],x)
    native=[bb[r["id"]]["prediction"] for _,r,_ in ptest]
    preds={"native":native}
    for k,v in {"self":matrix(bb,[d for d,_,_ in ptest],y),"cross":apply(z,m),"shuffled":apply(z,sh),"random":apply(z,random_map(m))}.items():
        _,preds[k]=evaluate(b,ptest,y,v)
    records=[{"donor":d["id"],"recipient":r["id"],"relation":d["relation"],"target":t,"predictions":{k:v[i] for k,v in preds.items()}} for i,(d,r,t) in enumerate(ptest)]
    totals={k:sum(r["predictions"][k]==r["target"] for r in records) for k in preds}
    # Development gate only: effect over controls, not inferential claim.
    passed=totals["self"]/len(records)>=.25 and totals["cross"]/len(records)>=.20 and (totals["cross"]-max(totals["shuffled"],totals["random"]))/len(records)>=.10
    result={"status":"DEVELOPMENT_GATE_PASS" if passed else "DEVELOPMENT_GATE_FAIL","counts":counts,"selected_layers":[x,y],"validation_cross":best["correct"],"test_n":len(records),"test_counts":totals,"records":records,"seconds":time.perf_counter()-start}
    save("results.json",result);print(json.dumps(result,indent=2),flush=True)

if __name__=="__main__":
    main()
