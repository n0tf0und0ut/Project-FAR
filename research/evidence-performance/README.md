# FAR evidence comparison performance

## Scope and result

Compared against protected main `5c54e7d0c042c4b8abc5b6e406def4c23eaf0675`. The synthetic [Exact-CI workload](https://github.com/n0tf0und0ut/Project-FAR/pull/690) uses 42 differently constrained receipts and one fixed reference. No decisions, findings, package hashes, report IDs, or canonical report bytes changed.

| Path | Baseline median | Candidate median | Speedup |
|---|---:|---:|---:|
| 42 receipts, construct packages and compute same policy verdicts, batch API | 6.919 ms | 2.077 ms | 3.33× |
| 42 receipts, strictly parse JSON, compare and emit full canonical JSON | 12.972 ms | 5.751 ms | 2.26× |
| Single comparison, 5 claims/package | 0.177 ms | 0.087 ms | 2.03× |
| Single comparison, 100 claims/package | 2.592 ms | 1.174 ms | 2.21× |
| Single comparison, 1,000 claims/package | 28.200 ms | 13.089 ms | 2.15× |

These are final-run medians from one machine, not guaranteed speedups. Earlier matched runs for the pre-unrolled candidate were below 2× on some single comparisons. JSON round trip excludes filesystem I/O, network acquisition and Python process startup; it includes strict duplicate-key/constant handling on both sides. The 42 receipts are an internal diagnostic and not evidence of competitive, human, or historical utility.

## Approaches measured

The benchmark checks equal results before measuring. There are 11 shuffled paired rounds per workload, with two repetitions for each measurement except the 5-claim case, which uses 18. The isolated approaches, named in `approaches.json`, were: support diff shortcuts alone, package canonical serialization alone, both combined, validation-path improvements, and prepared-reference batch comparison before optimized report output. In the JSON round trip they reached approximately 1.07×, 1.25×, 1.30×, 1.47× and 1.62× versus the original loop. Optimized report serialization and then an unrolled known package shape got the final round-trip result to 2.26×. A generic recursive encoder for both packages and reports was tried as a simplification and ran only 1.85× for that round trip (separate run, not retained). The final raw data is in `final-run.json`; `encoder-alternatives.json` records that simplification experiment. No timing gates were added to CI.

## Run

```sh
git show 5c54e7d0c042c4b8abc5b6e406def4c23eaf0675:mechanization/far_mechanization/compare_adjudication.py > /tmp/far-baseline.py
git show 1231e556dcda434cee4afa1e533ab111a9d6f58f:research/competitive-value/exact_ci_reproduction.py > /tmp/far-exact-pilot.py
PYTHONPATH=mechanization python research/evidence-performance/benchmark.py --baseline /tmp/far-baseline.py --pilot /tmp/far-exact-pilot.py --output /tmp/far-benchmark.json
PYTHONPATH=mechanization python -m unittest discover -s tests -p 'test_compare_adjudication*.py'
```

Fetch the stated refs first if your checkout is shallow. The separately optional `--variant` may be supplied repeatedly to compare experimental source copies.

To use the optimized path, give the command one reference package and a JSON array of candidate packages. It returns an array of ordinary FAR evidence comparison reports in input order. It does not write an output file if a candidate fails validation. The old single comparison remains supported.

```sh
far-evidence compare-batch reference.json candidates.json --output-file reports.json
```

In Python, `compare_against` yields one result at a time, snapshots the reference on first consumption and validates every candidate. Do not concurrently mutate the input during that first validation. A malformed later candidate may fail after the lazy API has yielded earlier results; the CLI validates before writing.
