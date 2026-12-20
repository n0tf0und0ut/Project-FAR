"""Established executable comparison under the unchanged synthetic Exact-CI contract."""
import json
from pathlib import Path
import subprocess
import sys

from exact_ci_reproduction import fixtures

def main(binary, out):
    cases = list(fixtures())
    executable = Path(binary).resolve(strict=True)
    version = subprocess.check_output([executable, 'version'], text=True)
    rule = Path(__file__).with_name('exact_ci.rego')
    result = subprocess.run(
        [executable, 'eval', '--stdin-input', '--format=json', '--data', rule, 'data.exact_ci.report'],
        input=json.dumps([receipt for _,receipt,_ in cases]),
        capture_output=True,text=True,check=True,timeout=30,
    )
    decisions = json.loads(result.stdout)['result'][0]['expressions'][0]['value']
    comparisons = []
    for (case,_,(status,wrong,missing)), got in zip(cases,decisions,strict=True):
        gold={'status':status,'wrong':sorted(wrong),'missing':sorted(missing)}
        comparisons.append(dict(case=case, expected=gold, got=got, exact=got==gold))
    Path(out).write_text(json.dumps({'opa':version,'cases':len(comparisons),
        'exact':sum(c['exact'] for c in comparisons),'comparisons':comparisons},indent=2)+'\n')
    assert len(comparisons)==42 and all(c['exact'] for c in comparisons)

if __name__ == '__main__':
    main(*sys.argv[1:])
