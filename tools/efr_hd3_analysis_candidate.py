"""Prospective EFR-HD3 numerical gate; no study data or authorization bundled."""
from __future__ import annotations
import hashlib
import json
import random
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
try:
    from .efr_hd2_allocation import ARMS, CLASSES, DOMAINS, REVIEWERS, allocate
except ImportError:
    from efr_hd2_allocation import ARMS, CLASSES, DOMAINS, REVIEWERS, allocate

def decode(raw):
    def strict(pairs):
        out={}
        for key,value in pairs:
            if key in out: raise ValueError("duplicate JSON member")
            out[key]=value
        return out
    return json.loads(raw,object_pairs_hook=strict)

def prepare(raw,digest,ratings_raw,ratings_digest):
    design=decode(raw)
    if hashlib.sha256(ratings_raw).hexdigest()!=ratings_digest:
        raise ValueError("rating digest mismatch")
    allocated=allocate(raw,digest)["allocation"] # Reuse frozen balanced assignment only.
    outputs=decode(ratings_raw)
    if outputs.get("test_id")!="EFR-HD3" or outputs.get("input_manifest_sha256")!=digest:
        raise ValueError("wrong study version or allocation manifest")
    expected={(r["reviewer_id"],case,arm) for r in allocated for arm in ARMS for case in r["tasks"][arm]}
    classes={x["id"]:x["class"] for x in design["cases"]}
    rows={}
    missing=Counter()
    for r in outputs["ratings"]:
        key=(r["reviewer_id"],r["case_id"],r["arm"])
        if key not in expected or key in rows: raise ValueError("duplicate or unallocated rating")
        d,v=r["decision"],r["witness_valid"]
        if d not in (None,"preservation","material_loss") or (v is not None and type(v) is not bool):
            raise ValueError("invalid decision or witness adjudication")
        if d is None and v is not None: raise ValueError("missing decision cannot have a witness adjudication")
        if d is not None and v is None: raise ValueError("selected decision requires witness adjudication")
        if d is None:
            missing[key[2]]+=1
        rows[key]=(d,v)
    if set(rows)!=expected: raise ValueError("every allocation needs a rating row")
    groups=defaultdict(list)
    for (reviewer,case,arm),(d,v) in rows.items():
        actual=classes[case]
        # Conservative imputation cannot manufacture a FAR win.
        right=d==actual and v is True if d is not None else arm!="far"
        wrong=d!=actual if d is not None else arm=="far"
        groups[case,arm].append((reviewer,int(right),int(wrong),actual=="material_loss"))
    return design,groups,{a:missing[a] for a in ARMS}

def metrics(groups,cases,reviewers,arms=("far","checker")):
    rates={}
    for arm in arms:
        win=total=fa=fr=loss=pres=0
        for case,w in cases.items():
            for reviewer,right,wrong,actual_loss in groups[case,arm]:
                weight=w*reviewers.get(reviewer,0)
                win+=weight*right
                total+=weight
                if actual_loss:
                    fa+=weight*wrong
                    loss+=weight
                else:
                    fr+=weight*wrong
                    pres+=weight
        if min(total,loss,pres)==0: return None
        rates[arm]=(Fraction(win,total),Fraction(fa,loss),Fraction(fr,pres))
    return rates

def effect(rates):
    f,c=rates["far"],rates["checker"]
    return f[0]-c[0],f[1]-c[1],f[2]-c[2]

def analyze(raw,digest,ratings_raw,ratings_digest,*,resamples=10_000):
    design,groups,missing=prepare(raw,digest,ratings_raw,ratings_digest)
    result={"test_id":"EFR-HD3","missing":missing,"input_manifest_sha256":digest,"ratings_sha256":ratings_digest,
            "full_protocol_validity_still_required":True}
    if sum(missing.values())>108 or max(missing.values())-min(missing.values())>14:
        return dict(result,numerical_disposition="INVALID_MISSINGNESS")
    reviewers=sorted(design["reviewers"])
    cases=design["cases"]
    all_rates=metrics(groups,{c["id"]:1 for c in cases},{r:1 for r in reviewers},ARMS)
    observed=effect(all_rates)
    rows={a:dict(zip(("witnessed_correctness","false_accept","false_reject"),map(str,v)))
          for a,v in all_rates.items()}
    tiers=[sorted(c["id"] for c in cases if c["domain"]==d and c["class"]==k)
           for d in DOMAINS for k in CLASSES]
    rng=random.Random(int(digest[:16],16))
    if resamples<100: raise ValueError("at least 100 bootstrap replicates required")
    samples=[[],[],[]]; degenerates=0
    for _ in range(resamples):
        weights=Counter(t[rng.randrange(len(t))] for t in tiers for _ in t)
        workers=Counter(reviewers[rng.randrange(REVIEWERS)] for _ in reviewers)
        m=metrics(groups,weights,workers)
        if m is None:
            values=(Fraction(-1),Fraction(1),Fraction(1))
            degenerates+=1
        else:
            values=effect(m)
        for xs,v in zip(samples,values): xs.append(v)
    bounds=[]
    for xs in samples:
        xs.sort()
        bounds.append((xs[resamples//40-1],xs[resamples-resamples//40-1]))
    ok=(observed[0]>=Fraction(1,20) and bounds[0][0]>0
        and bounds[1][1]<=Fraction(1,50) and bounds[2][1]<=Fraction(1,50))
    return dict(result,numerical_disposition="NUMERICAL_GATES_PASS" if ok else "NUMERICAL_GATES_FAIL",
        observations=rows,resamples=resamples,degenerate_resamples_conservatively_imputed=degenerates,
        far_minus_checker=dict(zip(("witnessed_correctness","false_accept","false_reject"),
            ({"point":str(v),"nominal_interval":list(map(str,ci))} for v,ci in zip(observed,bounds)))))

def main():
    if len(sys.argv)!=5: raise SystemExit("usage: efr_hd3_analysis_candidate.py ALLOCATION SHA RATINGS SHA")
    manifest,md,ratings,rd=sys.argv[1:]
    print(json.dumps(analyze(Path(manifest).read_bytes(),md,Path(ratings).read_bytes(),rd), indent=2, sort_keys=True))

if __name__=="__main__":
    main()
