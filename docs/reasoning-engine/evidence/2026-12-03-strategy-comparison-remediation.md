# Strategy comparison evidence remediation · 2026-12-03

**Disposition:** implementation repairs completed; independent experiment
acceptance remains **BLOCKED_UNVERIFIED**. No promotion or runtime change.

## Repairs

The frozen v1 protocol and all previously published v1 receipts remain
unchanged. The comparison runner now emits an additive v2 evidence schema for
future fresh runs. Its synthetic-only observation witnesses retain terminal
claims and outcomes, stable fixture source IDs with freshness facts, pre-score
safety, objective verifier events, resource-bearing attempts, and normalized
physical receiver, count, and retrieval event IDs. The review-only validator
reconstructs ledger totals and scores from those witnesses.

The validator checks the exact protocol case/profile/arm grid, multiplicity,
support labels, row schema, frozen request limits, reserved/dispatched/
observed/unknown counters, score inputs, shadow terminal and event parity,
semantic digest, and recomputed summary. Its interface has no admission,
selection, or pointer-writing path. The evidence runner now refuses a dirty
checkout and records the Git revision/tree, evaluator and Makefile bytes,
lockfile, pinned fixture/scorer inputs, runtime conformance source inventory,
and actual import origins. The v1 promotion wording now distinguishes its
unconditional `NO_PROMOTION` from proposed criteria for any separately frozen
future study.

## Checks completed

- `make reasoning-strategy-comparison-check`: Ruff passed; 19 tests passed,
  including positive rescore/reconciliation and negative missing/duplicate
  grid, forged status/support, altered cost/source/claim/terminal, post-pass
  work, receiver, split, dirty checkout, wrong origin, and changed conformance
  source cases. Offline Python network attempts: 0.
- `make source-contract-check`: passed. Portable source seals remained at
  planning v45, offline benchmark generation 19, and adaptive conformance v5.
- `make context-check`: 10 tests passed.
- Direct `validate_conformance()` check: v5 source identity passed.
- `git diff --check`: passed.

## Remaining evidence blocker

No v2 source, wheel, or sdist receipt was created. The full source-profile run
from clean commit `a0c18735df90529ff228ec3752fe40e1bf989996` produced no output
or receipt after 5 minutes 35 seconds and was stopped. A single `finite-000`
fixture observation also timed out at the existing `io_call()` await in
`services/chat/service.py`; using `/dev/shm` for the temporary parent did not
change the result. The same locked AnyIO thread call awaited through
`asyncio.shield` stalled in the available Python 3.12.14 and 3.13.5 runtimes.
The fixture and production storage code were left unchanged. No derived or
synthetic substitute receipt was committed.

The separate `reasoning-adaptive-check` did not complete within five minutes.
`reasoning-adaptive-conformance` validates v5 and then executes that same full
test suite. Its source validation passed, but the suite was stopped after no
progress. Native installed lifecycle checks were not established.

Consequently, the validator and successor schema are implemented and unit
checked, but the reviewer’s 616-row rescore, 182 shadow-witness comparison,
three fresh profile receipts and custody hashes remain unverified. Keep R03
and R08 partial and Phase 13 independent acceptance open until those runs
complete under a working locked runtime. Preserve `NO_PROMOTION`; no provider,
account, deployment, downstream repository, or release action is authorized
by this experiment.
