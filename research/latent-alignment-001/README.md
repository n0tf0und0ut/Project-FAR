# FAR-LATENT-ALIGNMENT-001 — proposed research protocol

**Status: DRAFT_NOT_FROZEN; development controls executed, confirmatory work not executed.**

Baseline: `5c54e7d0c042c4b8abc5b6e406def4c23eaf0675`. This is a separate research proposal, not an amendment to EFR-001 or the core v1.1 theorem. No canonical status, production code, or existing evidence is changed.

## Motivation and source boundary

Hazy Research, [Plato's Key](https://hazyresearch.stanford.edu/blog/2026-11-25-platos-key), 2026-11-25, reports partial factual key transfer across 20 pairs of frozen LLMs. Median cross-model transfer 41%, native self-swap 55%; choosing layers by geometric similarity yielded 4.5%. Multi-hop reasoning remains future work. The [unofficial plato-maps package](https://pypi.org/project/plato-maps/) released November 30 is a possible development comparator, not the authors' released code or data. No original replication package was located in the December 4 search. Do not label an extension as direct replication.

## Reproduce development controls

From the repository root:

```sh
node research/latent-alignment-001/controls.js
```

The script exits nonzero on an assertion failure. Compare semantic fields to development-results.json; numerical errors can differ slightly across JS engines. The controls exhaustively enumerate 277 partitions over domains of size 2 through 6, test closed-form two-dimensional orthogonal similarity fitting (including reflections) on 200 held-out points, and construct exact Boolean inference disagreement and omitted-parameter collisions. These are implementation-exposed synthetic tests, not neural experiments or independent proof. The exact AND/OR witness demonstrates non-implication, not the prevalence of error in LLMs.

## Confirmatory design

The machine-readable proposed design is [protocol.json](protocol.json). Freeze it in reviewed protected history **before** confirmatory execution, and seal external inputs before exposure. Model IDs are candidate defaults, not frozen weights; resolve immutable revisions, licensing/access, dependency locks and activation hook semantics first. If a model is inaccessible, amend before freeze rather than substitute after unblinding.

Use factual interventions as positive controls: extract the donor subject state, map centered activations using thin SVD and global spread matching, replace the recipient subject state, retain the recipient's own downstream computation. Random, shuffled and native self-swaps are essential. Fit on training pairs only, choose layer and mapping configuration on validation only, evaluate once on held-out subjects. Record absolute and native-normalized performance. Keep factual and inference claims separate.

For reasoning transfer use a declared cut in a prefix with an intermediate premise/state and a recipient continuation; use matched alternative prefixes with different consequences, do not pass the final label, answer token or oracle output to the donor. Fit on separate calibration examples and hold out semantic structures, not just wording. Report direct answer accuracy separately from intervention success: a donor-state swap must produce the counterfactual consequence certified by the independent oracle. Include wrong-donor controls and no-swap baselines. The oracle evaluates predictions after generation and never supplies a gold derivation to an arm.

The seven arms in the protocol isolate text versus latent transport, FAR audit versus generic audit, and single-model baseline. The generic and FAR arms must receive the same candidate artifacts, allowed repair attempts, information and budgets. Distinguish deterministic checker verification of declared contracts from verification of external truth. Freeze exact actual FAR entrypoint and generic comparator before execution; if parity cannot be established, the FAR-specific comparison is blocked, not scored. Allocate equal predeclared compute ceilings within model pair and case, charge donor runs, retries, fitting, validation, checker and serialization; report both cold and amortized costs. Select no arm by test-set outcome. Failures count, abstentions reduce coverage, invalid or missing evidence is reported separately.

## Decision and governance

Apply the thresholds and matched comparisons in protocol.json. Use paired resampling by semantic case cluster (10,000 bootstrap draws, seed 20261204), with model pairs retained as separate strata; report each pair and each reasoning stratum plus pooled macro-average. Holm-correct the six primary superiority tests; treat secondary analyses as exploratory. Report false acceptance and its denominator separately; insufficient incorrect proposals or missing resource data makes the affected gate inconclusive, not a pass. A win only licenses a bounded follow-up design decision; no production change without separate review. A material loss of FAR-specific benefit is a valid result. Do not move the goalposts.

Follow [central research program](../../docs/governance/central-research-program.md), [research execution charter](../../docs/governance/research-execution-charter.md), [representation/discovery separation](../../docs/governance/representation-discovery-separation-standard-v1.0.md) and [external falsification protocol](../../docs/governance/external-falsification-and-replication-program-v1.0.md) as applicable. This internally proposed experiment cannot satisfy EFR independence requirements.

## Outstanding execution gates

- Independent input custody (or explicit internal-only classification), immutable model revisions, hardware, dependency lock, verified activation instrumentation and actual FAR/generic adapter parity.
- Authored source package for exact replication, if made available; otherwise label factual reproduction independent implementation.
- Protected review and protocol/input freeze, then separate factual pilot, confirmatory results and sealed adjudication.

No confirmatory or live LLM results exist in this branch. The local execution environment had PyTorch but no Transformers installation or cached model weights. This is a documented execution limitation, not evidence against either approach.
