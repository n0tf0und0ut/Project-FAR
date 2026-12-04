"""Bounded pretrained-model development pilot; not a confirmatory study."""
import json
import platform
import random
import time
from pathlib import Path
import torch
import transformers
from huggingface_hub import snapshot_download
from pilot import Model, fit, apply, selftest

MODELS = [
    ("Qwen/Qwen2.5-0.5B","060db6499f32faf8b98477b0a26969ef7d8b9987",11),
    ("HuggingFaceTB/SmolLM2-360M","f8027fd0eaeea54caa13c31d31b9fdc459c38b49",15),
]
# Development-only hand-authored set, not an author replication dataset.
TRAIN = [
("France","Paris"),("Germany","Berlin"),("Italy","Rome"),("Spain","Madrid"),
("Portugal","Lisbon"),("Austria","Vienna"),("Greece","Athens"),("Egypt","Cairo"),
("Japan","Tokyo"),("China","Beijing"),("Russia","Moscow"),("Norway","Oslo"),
("Sweden","Stockholm"),("Finland","Helsinki"),("Denmark","Copenhagen"),
("Ireland","Dublin"),("Iceland","Reykjavik"),("Poland","Warsaw"),("Hungary","Budapest"),
("Romania","Bucharest"),("Bulgaria","Sofia"),("Serbia","Belgrade"),("Croatia","Zagreb"),
("Ukraine","Kyiv"),("Kenya","Nairobi"),("Ghana","Accra"),("Peru","Lima"),
("Chile","Santiago"),("Cuba","Havana"),("Canada","Ottawa"),("Mexico","Mexico City"),
("Argentina","Buenos Aires"),("Vietnam","Hanoi"),("Thailand","Bangkok"),
("Australia","Canberra"),("India","New Delhi"),("Turkey","Ankara"),("Iran","Tehran"),
("Iraq","Baghdad"),("Jordan","Amman"),("Lebanon","Beirut"),("Nepal","Kathmandu"),
("Senegal","Dakar"),("Uganda","Kampala"),("Rwanda","Kigali"),("Zambia","Lusaka"),
]
TEST = [
("Belgium","Brussels"),("Netherlands","Amsterdam"),("Switzerland","Bern"),
("Czechia","Prague"),("Slovakia","Bratislava"),("Estonia","Tallinn"),
("Latvia","Riga"),("Lithuania","Vilnius"),("Morocco","Rabat"),("Tunisia","Tunis"),
("Algeria","Algiers"),("Colombia","Bogotá"),("Ecuador","Quito"),
("Pakistan","Islamabad"),("Afghanistan","Kabul"),("Bangladesh","Dhaka"),
("Indonesia","Jakarta"),("Malaysia","Kuala Lumpur"),("Philippines","Manila"),
("South Korea","Seoul"),("Mongolia","Ulaanbaatar"),("Armenia","Yerevan"),
("Georgia","Tbilisi"),("Zimbabwe","Harare"),("Angola","Luanda"),
("Mozambique","Maputo"),("Botswana","Gaborone"),("Namibia","Windhoek"),
]
OUT=Path("latent-development-evidence")
def save(name,value):
    OUT.mkdir(exist_ok=True)
    (OUT/name).write_text(json.dumps(value,indent=2,allow_nan=False)+"\n")

def main():
    start=time.perf_counter()
    torch.set_num_threads(2)
    torch.manual_seed(20261204)
    save("pretrained-intake.json",{"scope":"development only","models":MODELS,"train":TRAIN,"test":TEST,"torch":torch.__version__,"transformers":transformers.__version__,"python":platform.python_version(),"selftest":selftest()})
    models=[]
    for model,rev,layer in MODELS:
        path=snapshot_download(model,revision=rev,allow_patterns=["*.json","*.safetensors","*.txt","*.model"],token=False)
        if Path(path).name != rev:
            raise RuntimeError("snapshot revision mismatch")
        models.append(Model(path,layer))
    a,b=models
    eligible,excluded=[],[]
    for split,items in [("train",TRAIN),("test",TEST)]:
        for country,capital in items:
            row={"subject":country,"prefix":"The capital of "+country,"suffix":" is","answer":" "+capital,"split":split}
            try:
                for m in models:
                    m.prompt(row);m.target(row)
            except ValueError as e:
                excluded.append({"row":row,"reason":str(e)})
            else:
                eligible.append(row)
    train=[r for r in eligible if r["split"]=="train"]
    test=[r for r in eligible if r["split"]=="test"]
    save("pretrained-screening.json",{"eligible":eligible,"excluded":excluded,"train":len(train),"test":len(test)})
    if len(train)<12 or len(test)<6:
        raise RuntimeError("tokenization eligibility gate failed")
    states={r["subject"]:[m.run(r) for m in models] for r in eligible}
    x,y=[torch.stack([states[r["subject"]][i][0] for r in train]) for i in (0,1)]
    m=fit(x,y)
    shuffled=fit(x,y.roll(1,0))
    rng=torch.Generator().manual_seed(20261204)
    # Independent random semi-orthogonal map; same means and scale.
    ma,mb,R,s=m
    z=torch.randn(R.shape,dtype=torch.float64,generator=rng)
    u,_,v=torch.linalg.svd(z,full_matrices=False)
    random_map=(ma,mb,u@v,s)
    records=[]
    for i,d in enumerate(test):
        r=test[(i+1)%len(test)]
        (za,pa),(zb,pb)=states[d["subject"]]
        native=states[r["subject"]][1][1]
        target=b.target(d)
        preds={"native":native,"self":b.run(r,zb)[1],"cross":b.run(r,apply(za,m))[1],"shuffled":b.run(r,apply(za,shuffled))[1],"random":b.run(r,apply(za,random_map))[1]}
        records.append({"donor":d["subject"],"recipient":r["subject"],"target":target,"mutually_recalled":pa==a.target(d) and pb==target,"recipient_native_correct":native==b.target(r),"predictions":preds,"success":{k:v==target for k,v in preds.items()}})
    def summarize(rows):
        return {"n":len(rows),"counts":{k:sum(r["success"][k] for r in rows) for k in ("native","self","cross","shuffled","random")}}
    report={"status":"DEVELOPMENT_ONLY","all":summarize(records),"mutually_recalled":summarize([r for r in records if r["mutually_recalled"]]),"records":records,"seconds":time.perf_counter()-start}
    save("pretrained-results.json",report)
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    main()
