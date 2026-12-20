package exact_ci

import rego.v1

expected := {"subject": "widget", "head": "candidate-A", "suite": "required-ci", "outcome": "success", "availability": "at-cutoff"}

wrong(r) := {k | some k in object.keys(expected); k in object.keys(r); r[k] != expected[k]}
missing(r) := object.keys(expected) - object.keys(r)
verdict(r) := "FAIL" if count(wrong(r)) > 0
else := "UNKNOWN" if count(missing(r)) > 0
else := "PASS"

report := [{"status": verdict(r), "wrong": sort(wrong(r)), "missing": sort(missing(r))} | some r in input]
