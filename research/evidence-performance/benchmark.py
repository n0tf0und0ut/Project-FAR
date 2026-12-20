import argparse
import importlib.util
import json
import random
import statistics
import sys
import time
from pathlib import Path

def load(path):
    spec = importlib.util.spec_from_file_location(path.stem,path)
    x=importlib.util.module_from_spec(spec);spec.loader.exec_module(x);return x

def packages(n):
    for i in range(n):
        yield {'claim_id':f'c{i:08}','statement':f'Expected observation {i} ☕','status':'observed',
               'support':[f'receipt:{i}:✓'],'assumptions':[],'contradicts':[],'boundaries':[]}

def pair(size):
    def make(i):
        rows=list(packages(size))
        for row in rows[::5]:
            if i: row['support'].append('second receipt')
        return {'schema':'far-evidence-package/1.0','package_id':str(i),'subject_id':'release',
                'claims':rows,'metadata':{'unicode':'é','true':True,'float':-0.0,'int':42,'null':None},'boundaries':[]}
    return make(0),make(1)

def compare(module, pairs):
    return [module.compare_packages(left,right) for left,right in pairs]

def main():
    parser = argparse.ArgumentParser(description="Paired comparison of FAR evidence pipeline implementations")
    parser.add_argument("--baseline", type=Path, required=True, help="path to the original compare_adjudication.py")
    parser.add_argument("--pilot", type=Path, required=True, help="path to original Exact-CI pilot.py")
    parser.add_argument("--variant", action="append", default=[], type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    current_path = Path(__file__).resolve().parents[2] / "mechanization/far_mechanization/compare_adjudication.py"
    versions = {"baseline":load(args.baseline), "candidate":load(current_path)}
    versions.update({p.stem: load(p) for p in args.variant})
    prior = load(args.pilot)
    def exact_batch(module, _):
        if not hasattr(module,'compare_against'):
            return exact(module,None)
        candidates=(prior.package('receipt',receipt) for _,receipt,_ in prior.fixtures())
        results=module.compare_against(prior.package('contract',prior.EXPECTED),candidates)
        verdicts=[]
        for diff in results:
            wrong,missing=set(),set()
            for row in diff['findings']:
                key=row['claim_id']
                if row['classification']=='left_only':
                    missing.add(key)
                elif row['mechanical_differences']['support_only_left'] or row['mechanical_differences']['support_only_right']:
                    wrong.add(key)
            verdicts.append((('FAIL' if wrong else 'UNKNOWN' if missing else 'PASS',wrong,missing),
                              all(x['classification']=='agreement' for x in diff['findings'])))
        return verdicts
    def exact(module, _):
        prior.compare_packages=module.compare_packages
        return [prior.far(receipt) for _,receipt,_ in prior.fixtures()]
    # For a report-producing consumer, include JSON parsing and emitting the
    # complete canonical array in both lanes; exclude disk and interpreter launch.
    def roundtrip(module, content):
        left,right=(json.loads(raw, object_pairs_hook=module._unique_object,
                               parse_constant=module._reject_constant) for raw in content)
        if hasattr(module,"compare_against"):
            reports=list(module.compare_against(left,right))
        else:
            reports=[module.compare_packages(left,r) for r in right]
        return getattr(module,"comparison_reports_bytes",module.canonical_json_bytes)(reports)
    contents = (json.dumps(prior.package("contract",prior.EXPECTED)),
                json.dumps([prior.package("receipt",r) for _,r,_ in prior.fixtures()]))
    suites={'exact_ci_42':(None,exact), 'exact_ci_42_batched':(None,exact_batch),'single_5':([pair(5)],compare),
      'single_100':([pair(100)],compare),'single_1000':([pair(1000)],compare), 'report_roundtrip_42':(contents,roundtrip)}
    rng=random.Random(7831)
    out={}
    for label,(cases,fn) in suites.items():
        expected=fn(versions['baseline'],cases)
        for name,m in versions.items():
            assert fn(m,cases)==expected,(label,name)
        samples={n:[] for n in versions}
        for _ in range(11):
            names=list(versions);rng.shuffle(names)
            for name in names:
                start=time.perf_counter_ns()
                for loop in range(18 if label=='single_5' else 2):
                    fn(versions[name],cases)
                samples[name].append(time.perf_counter_ns()-start)
        med={n:statistics.median(s) for n,s in samples.items()}
        out[label]={'raw_ns':samples,'loops_per_sample':18 if label=='single_5' else 2,
                    'medians_ns':med,'speedup':{n:round(med['baseline']/v,3) for n,v in med.items()}}
    args.output.write_text(json.dumps({'python':sys.version,'seed':7831,'suites':out},indent=2)+'\n')
    for k,v in out.items(): print(k,v['speedup'])
if __name__=='__main__': main()
