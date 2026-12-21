"""Bounded generic comparator candidate; does not replace frozen EFR v2."""
from __future__ import annotations
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

MAX_EVIDENCE = 20

def canon(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)

def index(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("expected nonempty case table")
    out = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"case_id", "value"}:
            raise ValueError("expected case_id/value row")
        key = row["case_id"]
        if not isinstance(key,str) or not key or key in out:
            raise ValueError("case identifiers must be nonempty unique strings")
        out[key] = canon(row["value"])
    return out

def check(tables):
    if not isinstance(tables, dict) or set(tables) != {"representation","required_behavior"}:
        raise ValueError("expected representation and required_behavior tables")
    reprs = index(tables["representation"])
    behaviors = index(tables["required_behavior"])
    if reprs.keys() != behaviors.keys():
        raise ValueError("case sets differ")
    groups = defaultdict(dict)
    for key in sorted(reprs):
        group = groups[reprs[key]]
        behavior = behaviors[key]
        if behavior not in group:
            group[behavior] = [key,0]
        group[behavior][1] += 1
    collisions = pairs = 0
    witnesses = []
    for representation,group in sorted(groups.items()):
        if len(group)>1:
            collisions+=1
            entries=list(group.items())
            size=sum(group[b][1] for b in group)
            pairs+=(size**2 - sum(x[1]**2 for x in group.values()))//2
            if len(witnesses)<MAX_EVIDENCE:
                (a,x),(b,y)=entries[:2]
                witnesses.append({"same_representation":json.loads(representation),
                    "cases":[x[0],y[0]], "different_behaviors":[json.loads(a),json.loads(b)]})
    if not collisions:
        witnesses=[{"representation":json.loads(r),"required_behavior":json.loads(next(iter(g)))}
                   for r,g in sorted(groups.items())[:MAX_EVIDENCE]]
    evidence=collisions or len(groups)
    return {"result":"INCONSISTENT" if collisions else "CONSISTENT", "cases":len(reprs),
            "representation_groups":len(groups),"conflicting_groups":collisions,"conflicting_pairs":pairs,
            "evidence":witnesses,"evidence_groups_not_displayed":evidence-len(witnesses)}

def no_duplicates(pairs):
    out={}
    for key,value in pairs:
        if key in out: raise ValueError("duplicate JSON member")
        out[key]=value
    return out

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tables",type=Path)
    args=parser.parse_args()
    print(json.dumps(check(json.loads(args.tables.read_text("utf-8"),object_pairs_hook=no_duplicates)),
                     ensure_ascii=False,sort_keys=True,indent=2))

if __name__ == "__main__":
    main()
