"""Controlled exact-CI evidence comparison; never authorizes a release."""
from itertools import product
from collections import Counter
from pathlib import Path
import csv
import json
import sys

from far_mechanization.compare_adjudication import compare_packages, PACKAGE_SCHEMA

DIMENSIONS = ('subject', 'head', 'suite', 'outcome', 'availability')
EXPECTED = {'subject':'widget', 'head':'candidate-A', 'suite':'required-ci',
            'outcome':'success', 'availability':'at-cutoff'}
ALTERNATE = {'subject':'unrelated-widget', 'head':'previous-B', 'suite':'optional-ci',
             'outcome':'failure', 'availability':'after-cutoff'}

def baseline(receipt):
    """Direct equality predicates on typed facts, no FAR dependency."""
    wrong = {k for k, expected in EXPECTED.items() if k in receipt and receipt[k] != expected}
    missing = set(EXPECTED) - set(receipt)
    return ('FAIL' if wrong else 'UNKNOWN' if missing else 'PASS', wrong, missing)

def package(identifier, facts):
    return {'schema':PACKAGE_SCHEMA, 'package_id':identifier, 'subject_id':'release-ci-gate',
        'claims':[{'claim_id':k,'statement':f'Receipt field: {k}', 'status':'observed',
                   'support':[f'{k}={v}'],'assumptions':[],'contradicts':[],'boundaries':[]}
                  for k,v in facts.items()],
        'boundaries':[], 'metadata':{}}

def far(receipt):
    """FAR mechanically compares; the explicit gate adapter interprets differences."""
    diff = compare_packages(package('contract', EXPECTED), package('receipt', receipt))
    wrong, missing = set(), set()
    for row in diff['findings']:
        key = row['claim_id']
        if row['classification'] == 'left_only':
            missing.add(key)
        elif row['mechanical_differences']['support_only_left'] or row['mechanical_differences']['support_only_right']:
            wrong.add(key)
    raw_accept = all(x['classification']=='agreement' for x in diff['findings'])
    return ('FAIL' if wrong else 'UNKNOWN' if missing else 'PASS', wrong, missing),raw_accept

def fixtures():
    # Synthetic truth comes from the perturbation design, not either comparator.
    for bits in product((0,1), repeat=len(DIMENSIONS)):
        mutated = {k for k, flag in zip(DIMENSIONS,bits,strict=True) if flag}
        yield ''.join(map(str,bits)), {k:(ALTERNATE[k] if k in mutated else EXPECTED[k]) for k in DIMENSIONS}, ('FAIL' if mutated else 'PASS',mutated,set())
    for k in DIMENSIONS:
        yield 'missing-'+k,{d:v for d,v in EXPECTED.items() if d!=k},('UNKNOWN',set(),{k})
    for k in DIMENSIONS:
        m = DIMENSIONS[(DIMENSIONS.index(k)+1)%len(DIMENSIONS)]
        yield 'conflict-and-missing-'+k,{d:(ALTERNATE[d] if d==k else v) for d,v in EXPECTED.items() if d!=m},('FAIL',{k},{m})

def main(out_path):
    counters = Counter()
    with Path(out_path).open('w',newline='') as out:
        writer=csv.writer(out)
        writer.writerow(['case','expected','baseline','far_adapter','far_headline_only_accept','expected_wrong','expected_missing'])
        for case, receipt, label in fixtures():
            b = baseline(receipt)
            f, raw = far(receipt)
            counters['cases']+=1
            counters['expected_'+label[0]]+=1
            counters['baseline_exact']+=b==label
            counters['far_adapter_exact']+=f==label
            counters['headline_false_accepts']+=raw and label[0]!='PASS'
            writer.writerow([case,label[0],b[0],f[0],raw,';'.join(sorted(label[1])),';'.join(sorted(label[2]))])
    print(json.dumps(counters,indent=2,sort_keys=True))
    assert counters['cases']==counters['baseline_exact']==counters['far_adapter_exact']==42

if __name__=='__main__':
    main(sys.argv[1])
