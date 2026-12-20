"""Count distinct-output pairs sharing a finite representation; diagnostic only."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
from itertools import combinations
import json
from pathlib import Path
import platform
import random
import sqlite3
import sys
from time import perf_counter_ns

def grouped(rows):
    counts = defaultdict(Counter)
    first = {}
    witness = None
    for n, (key, outcome) in enumerate(rows):
        if key in first:
            prior, label = first[key]
            if label != outcome and witness is None:
                witness = (prior, n)
        else:
            first[key] = (n, outcome)
        counts[key][outcome] += 1
    # Total pairs in each fiber minus pairs with the same required output.
    return sum((sum(v.values())**2-sum(c*c for c in v.values()))//2 for v in counts.values()), witness

def direct(rows):
    prior, groups = Counter(), Counter()
    result = 0
    for key,outcome in rows:
        result += groups[key]-prior[key,outcome]
        groups[key] += 1
        prior[key,outcome] += 1
    return result

def streaming_witness(rows):
    prior, groups = Counter(), Counter()
    first = {}
    result, witness = 0, None
    for i,(key,outcome) in enumerate(rows):
        collisions = groups[key]-prior[key,outcome]
        if witness is None and collisions:
            witness = first[key], i
        first.setdefault(key,i)
        result += collisions
        groups[key] += 1
        prior[key,outcome] += 1
    return result,witness

def sql(rows):
    db=sqlite3.connect(':memory:')
    try:
        db.execute('create table e(key text not null, label text not null)')
        db.executemany('insert into e values(?,?)',((json.dumps(k),v) for k,v in rows))
        return db.execute('''with grouped as (select key,label,count(*) n from e group by key,label),
          fibers as (select sum(n) total,sum(n*n) same from grouped group by key)
          select coalesce(sum((total*total-same)/2),0) from fibers''').fetchone()[0]
    finally:
        db.close()

def pairs(rows):
    return sum(k==l and a!=b for (k,a),(l,b) in combinations(rows,2))

def parse(raw, drop):
    data=list(csv.reader(raw.splitlines()))
    if not data or any(len(row)!=7 or any(not v for v in row) for row in data):
        raise ValueError('Expected nonempty 7-column categorical table')
    return [(tuple(v for i,v in enumerate(row[:6]) if i!=drop),row[-1]) for row in data]

def measure(raw, drop, name, fn):
    start=perf_counter_ns()
    rows=parse(raw,drop)
    value=fn(rows)
    elapsed=perf_counter_ns()-start
    if name in {'grouped','streaming_witness'}:
        count,witness=value
        assert (witness is None)==(count==0)
        if witness:
            a,b=map(rows.__getitem__,witness)
            assert a[0]==b[0] and a[1]!=b[1]
    else:
        count,witness=value,None
    return {'drop':drop,'lane':name,'nanoseconds':elapsed,'pairs':count,'witness_zero_based_rows':witness}

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path)
    cli.add_argument('output',type=Path)
    args=cli.parse_args()
    raw=args.source.read_text(encoding='utf8')
    rng=random.Random(2249)
    records=[]
    for drop in range(-1,6):
        truth=pairs(parse(raw,drop))
        for trial in range(5):
            lanes=[('grouped',grouped),('direct',direct),('streaming_witness',streaming_witness),('sqlite',sql)]
            rng.shuffle(lanes)
            for name,fn in lanes:
                m=measure(raw,drop,name,fn)
                assert m['pairs']==truth,(drop,name,m)
                records.append(dict(m,trial=trial))
        records.append(dict(measure(raw,drop,'pair_oracle',pairs),trial=0))
    # Use the actual repository comparator on the fixed small diagnostic only.
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
    from tools.efr_generic_collision_checker import check
    sample = parse(raw,5)[:128]
    start = perf_counter_ns()
    tables = {name:[{'case_id':f'{i:04}', 'value':row[k]} for i,row in enumerate(sample)]
              for k,name in enumerate(('representation','required_behavior'))}
    efr = check(tables)
    efr_timing = perf_counter_ns()-start
    assert len(efr['conflicting_pairs'])==pairs(sample)
    args.output.write_text(json.dumps({'python':sys.version,'platform':platform.platform(),
      'sqlite':sqlite3.sqlite_version,'seed':2249,'rows':len(parse(raw,-1)),
      'input_sha256':hashlib.sha256(args.source.read_bytes()).hexdigest(),'records':records,'efr_small_diagnostic':{'rows':128,'drop':5,'pairs':len(efr['conflicting_pairs']),'nanoseconds':efr_timing,'output':'all pairs, not comparable to compact output'}},indent=2)+'\n')
if __name__=='__main__':
    main()
