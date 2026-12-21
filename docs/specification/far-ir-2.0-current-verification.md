# far-ir/2.0 Current Verification Rule

Status: **Accepted current verification surface; additive to the frozen `far-ir/2.0` specification**

Current verifier (rule v1.1): [`mechanization/far_mechanization/contract_v2_strict_v11.py`](../../mechanization/far_mechanization/contract_v2_strict_v11.py)

Rule v1.0 verifier, retained byte-identical: [`mechanization/far_mechanization/contract_v2_strict.py`](../../mechanization/far_mechanization/contract_v2_strict.py)

Errata 1 reference verifier: [`mechanization/far_mechanization/contract_v2_errata1.py`](../../mechanization/far_mechanization/contract_v2_errata1.py), specified by [`far-ir-2.0-contract.md`](far-ir-2.0-contract.md) as corrected by [errata 1](far-ir-2.0-errata-1.md)

Frozen baseline: [`mechanization/far_mechanization/contract_v2.py`](../../mechanization/far_mechanization/contract_v2.py), specified by [`far-ir-2.0-contract.md`](far-ir-2.0-contract.md)

## Why this page exists

The [`far-ir/2.0` specification](far-ir-2.0-contract.md) section 9, Stage 3 runs a claim-specific check only when `report.evidence.status` is `CHECKED_FINITE_EXPLICIT`. A record with `DECLARED_UNCHECKED` evidence therefore passes the baseline verifier with outcome `PROVED` or `REFUTED` even when its own explicit tables contradict that outcome. Baseline `success` means well-formed, not verified (`LIM-047`).

The baseline specification and verifier are not edited. The specification is git-blob bound by `EFR-001-R2-INPUT-AMENDMENT-1.1`, and the verifier is git-blob pinned as the `PCA-W6` protocol base and named as the `EFR-001` v1.0 baseline command.

## Rule

Current far-ir/2.0 verification (rule v1.1) uses errata 1 with the freeze-time correction below, and applies one additional outcome rule to the parsed record:

> A report whose `outcome` is `PROVED` or `REFUTED` is accepted only when `report.evidence.status` is `CHECKED_FINITE_EXPLICIT`.

Records with any other outcome (`OPEN`, `BLOCKED`, `UNDERDETERMINED`, `NOT_APPLICABLE`, `HISTORICAL_SUPERSEDED`, `Unknown`) are unaffected by the outcome rule. For records with checked determinate evidence, current and errata 1 diagnostics differ only when the freeze-time correction below changes the result.

A file is read and parsed exactly once. Current verification may give errata 1 a local view of the validated timestamp; it does not edit the record or change the contract bytes being checked. An unreadable file (missing, not UTF-8, or not RFC 8259 JSON) yields only `UNREADABLE_CONTRACT`.

For current verification, numeric RFC 3339 freeze offsets must have hours 00–23 and minutes 00–59. Positive leap seconds are accepted only for UTC insertions listed in the [IERS table through Bulletin 72](https://hpiers.obspm.fr/iers/bul/bulc/Leap_Second.dat), including equivalent representations using a numeric offset. The checked-in table is deterministic and must be updated after any newly announced insertion; it never guesses future leap seconds. The historical errata-1 verifier used by frozen EFR inputs is unchanged.

## Rule versions

| Version | Verifier | Definition | Status |
|---|---|---|---|
| v1.0 | `contract_v2_strict` | frozen baseline followed by the rule above | Superseded for current surfaces. Retained byte-identical because `EFR-001` comparator amendment v2.0 binds it by git blob for the `EFR-HD2` FAR-arm report and the H1/A1 machine lane. |
| v1.1 | `contract_v2_strict_v11` | [errata 1](far-ir-2.0-errata-1.md) with the freeze-time correction, followed by the outcome rule unchanged from v1.0 | Current. |

The versions can differ when errata 1 changes JSON intake, quotient-class handling or freeze time validation, or when the current freeze-time correction applies. Historical EFR comparisons continue to use their pinned versions.

## Additional diagnostic

| Code | Condition |
|---|---|
| `DETERMINATE_OUTCOME_UNCHECKED` | `report.outcome` is `PROVED` or `REFUTED` and `report.evidence.status` is not `CHECKED_FINITE_EXPLICIT`. |

The declaration authority is `FAR_IR_2_0_STRICT_DIAGNOSTIC_CODES` in [`diagnostic_vocabulary.py`](../../mechanization/far_mechanization/diagnostic_vocabulary.py).

## Current versus historical use

Every current surface uses the current verifier: the `far-ir/2.0` conformance runner, v1→v2 migration, the `PCA-W4` recomputation checker, the commercial semantic audit, and any campaign or test registered after rule v1.1. The `EFR-001` v2.0 comparator amendment (`EFR-HD2`, `EFR-U2`, and the H1/A1 execution binding) was registered under rule v1.0 and binds `contract_v2_strict` by git blob. Moving it to rule v1.1 would need a new preregistered amendment. Rule v1.1 does not do that.

Direct use of the baseline is limited to reproducing records whose provenance names it: the `PCA-W6` protocol, the `EFR-001` v1.0 frozen baseline command, baseline regression tests, and diagnostic-vocabulary publication. The registry in [`verifier_authority.py`](../../mechanization/far_mechanization/verifier_authority.py) lists each permitted baseline consumer with its reason, and `tests/test_contract_v2_verifier_authority.py` fails if any other tracked file imports or invokes the baseline.

Command:

```bash
python -m mechanization.far_mechanization.contract_v2_strict_v11 RECORD --json
```

## Nonclaims

This rule does not change the `far-ir/2.0` schema, any frozen record, any recorded campaign result, or any claim status. It is not a claim that checked records correspond to a real application domain.
