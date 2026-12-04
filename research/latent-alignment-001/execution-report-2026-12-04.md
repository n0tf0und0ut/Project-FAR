# Development execution report — 2026-12-04

**Status: exploratory controls executed; pretrained-model pilot blocked; confirmatory study not frozen or executed.**

## Reproduction

Python 3.13.5, PyTorch 2.10.0+cpu. From this directory:

```sh
python pilot.py --selftest
python learned_control.py > learned-results.json
```

The local self-test passed: held-out fit maximum absolute error 7.549516567451064e-15, hook isolation/removal, tuple output preservation, rectangular shape and rejection of degenerate/nonfinite activations. Source blob identities matched tested local files: pilot.py 9d7b3a723e9fee5ca04c161f86fbe6eaed2688d1; learned_control.py e6080722a63b4b7c94085db0ed581cdd32af71aa. The corrected raw observation file matches local Git blob 78e0431f5325fe9b979b56f75a50de382b69cfc1, SHA256 8b5a7079eee854dd2d3eab704e66a72397ea0727f8d82a3878ad466e9625aa27. An initial upload contained a transcribed recipient-ID error; the correction is preserved in branch history and the final blob matches the original local output.

## Exploratory learned control

Six independently initialized two-block causal transformers (widths 16 and 24, three paired seeds). All reached 384/384 on their own training-domain tasks. All subjects were exposed to model training; 32 subjects per pair were held out only from the alignment fit, not model training. Factual key mapping fits 96 subjects per pair. Counterfactual pairs deliberately have different true labels, so native no-patch transfer is zero by construction. Reusing recipients creates dependencies; no population confidence intervals or confirmatory significance claim.

| Task | Self | Cross | Shuffled | N |
|---|---:|---:|---:|---:|
| Fact | 58 | 59 | 33 | 96 |
| AND | 49 | 50 | 34 | 96 |
| OR | 63 | 52 | 38 | 96 |

Per-seed raw outcomes are in learned-results.json. Seed 42 self-swap was 2/32, 8/32 and 1/32: evidence that the selected intervention point did not reliably isolate the learned behavior. Seed 41 factual shuffled control equaled cross transfer (31/32); a pooled gain cannot conceal that failure. No validation layer selection, random-map control, compute-matched seven-arm comparison, independently held-out deduction structures or external replication occurred. Do not treat these task labels as proof of novel logical deduction. Negative and unstable outcomes are retained.

## Actual comparator identities

Current FAR verifier: `python -m mechanization.far_mechanization.contract_v2_strict_v11 RECORD --json`, per docs/specification/far-ir-2.0-current-verification.md. Generic comparator: `python tools/efr_generic_collision_checker.py TABLES.json --json`. Both inspected at baseline 5c54e7d0c042c4b8abc5b6e406def4c23eaf0675. Neither was executed in this pilot. For the finite exact collision question both should agree when supplied equivalent valid tables; comparison must isolate framing, evidence, costs and decisions rather than claim that checking known labels adds unique reasoning intelligence. A verified report checks declared behavior, not external truth. Actual seven-arm integration and parity test remain blocked.

## Pretrained development pilot

pilot.py implements centered rectangular SVD mapping, fixed layer hooks at subject-token boundaries, native/self/shuffled controls, and per-case outcomes. It requires local Hugging Face causal model folders with model.model.layers and stable single-token answer boundaries, plus a JSON list with unique subject, prefix, suffix, answer and split (train/test) fields. All rows use the same relation suffix; held-out answers must be distinct. Example invocation:

```sh
python pilot.py --donor /models/donor --recipient /models/recipient --data /data/facts.json --donor-layer 5 --recipient-layer 5
```

This is a development-only harness, not a full reproduction: layer selection, mutually recalled subset reporting, random controls, model revision hashing, and end-to-end tests with actual Hugging Face weights are outstanding. Current environment: transformers absent, no cached HF model directory, CUDA unavailable, and DNS resolution for huggingface.co failed. No remote model access was attempted through credentials or external compute. Do not infer a pretrained-model result from the torch self-test. No author replication package was located; the Hazy Research source and unofficial PyPI implementation remain distinct.

## Disposition

No canonical claims are reopened, no EFR gates are cleared, no FAR-specific reliability or commercial gain is established, and no production change is authorized. Keep PR draft pending design review, complete input/model freeze, factual pilot and actual comparator implementation. No confirmatory result exists.
