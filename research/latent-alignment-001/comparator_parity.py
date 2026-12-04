"""Development comparator parity on existing W4 fixtures; never a reasoning benchmark."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "research/results/pca-w4-domain-contracts"
FAR = "mechanization.far_mechanization.contract_v2_strict_v11"

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)

def candidate(doc):
    doc = copy.deepcopy(doc)
    c = doc["contract"]
    representation = c["representation"]["table"]
    required = c["required_behavior"]["table"]
    behavior = {r["case_id"]:r["value"] for r in required}
    decoder = {}
    for row in sorted(representation,key=lambda r:r["case_id"]):
        decoder.setdefault(canonical(row["value"]), {"representation_value":row["value"],"behavior_value":behavior[row["case_id"]]})
    doc["report"] = {"outcome":"PROVED","evidence":{"kind":"factorization","status":"CHECKED_FINITE_EXPLICIT","decoder_table":[decoder[k] for k in sorted(decoder)]},"failure_report":[]}
    return doc, {"representation":representation,"required_behavior":required}

def execute(command):
    start = time.perf_counter()
    p = subprocess.run(command,cwd=ROOT,text=True,capture_output=True,timeout=30)
    return {"code":p.returncode,"seconds":time.perf_counter()-start,"output":json.loads(p.stdout),"stderr":p.stderr}

def main():
    records=[]
    with tempfile.TemporaryDirectory() as tmp:
        for path in sorted(FIXTURES.glob("*.json")):
            if not path.stem.endswith(("-lossy","-repaired")):
                continue
            original=path.read_bytes()
            doc,tables=candidate(json.loads(original))
            far_file=Path(tmp)/"far.json"
            generic_file=Path(tmp)/"generic.json"
            far_file.write_text(canonical(doc),encoding="utf-8")
            generic_file.write_text(canonical(tables),encoding="utf-8")
            far=execute([sys.executable,"-m",FAR,str(far_file),"--json"])
            gen=execute([sys.executable,str(ROOT/"tools/efr_generic_collision_checker.py"),str(generic_file),"--json"])
            expected=path.stem.endswith("-repaired")
            far_accept=far["output"]["success"]
            gen_accept=gen["output"]["result"]=="CONSISTENT"
            # A schema failure cannot masquerade as a successful loss detection.
            diagnostics=far["output"].get("diagnostics",[])
            valid=type(far_accept) is bool and gen["code"]==0 and (far_accept or (bool(diagnostics) and all("FACTORIZATION" in d["code"] for d in diagnostics)))
            records.append({"fixture":str(path.relative_to(ROOT)),"sha256":hashlib.sha256(original).hexdigest(),"expected_preservation":expected,"far":far,"generic":gen,"pass":valid and far_accept==gen_accept==expected})
    passed=len(records)==12 and all(r["pass"] for r in records)
    print(json.dumps({"scope":"existing W4 development fixtures only; declared tables, not external truth; no EFR or seven-arm result","status":"PASS" if passed else "FAIL","count":len(records),"records":records},indent=2))
    return 0 if passed else 1

if __name__=="__main__":
    raise SystemExit(main())
