# Phase 6 independent-review remediation

2026-12-01. Follow-up to the independent review of candidate
`602d280e38c75382236da44b5aa2e688c94fe06c`. This commit is based directly on
that candidate. The changes resolve the three required findings in
`PAS_Phase_6_Luna_High_Remediation_Handoff.md`. They do not activate live
providers, credit use, deployment, adaptive promotion, or release. Fresh,
targeted independent review is required before this safety boundary is
activated.

## Finding dispositions

| Finding | Disposition |
| --- | --- |
| OPT-P6-001 | Fixed. Before a joined SIWC preview is returned, the issuer persists its required routing root and original operation key in the canonical prepared reservation. That one-time binding is immutable. The signer rejects a missing or crossed binding and signs the exact operation key into the dispatch grant. The paired receiver requires rooted authorization for the joined lane and checks the signed key through the exact root authority before claim or send. Standalone v1 reservations with no joined binding and the separate native ApplicationPlan contract retain their prior paths. |
| OPT-P6-002 | Fixed. Status, offer issuance, confirmation, and send-start consult coarse usage from the protected registration at the exact connection and revision. A newer `limit` or `unavailable` observation blocks the existing offer without provider traffic. A later authorized eligibility observation can recover status; another registration's observation does not affect it. Receipt recovery remains available after a terminal denial. |
| OPT-P6-003 | Fixed. Requested effort is a bounded `Effort` value captured when preparing the offer. Free-form status overrides were removed. The requested value is part of the offer confirmation digest; invalid values are denied and an old confirmation does not authorize a changed disposition. Direct requests and valid unsupported effort requests remain distinct. No native provider mapping was added. |

## Verification

Commands ran with the backend lock, Python 3.12.14, `uvloop` installed before
test discovery, temporary `TMPDIR=/dev/shm`, and the repository's Python
network audit runners.

| Check | Result |
| --- | --- |
| Focused offline inference/routing selector from the handoff | 877 passed, 4 deselected, 2 dependency warnings; 0 blocked network attempts. Includes the local-turn and bridge receiver cross-entry, effort, account-state, confirmation-race and receipt controls. |
| Signed bridge subprocess selector (`foreground_process_fence_survives_receipt_rollback` and `repaired_processes_and_restart_share_one_physical_post`) | 4 passed, 146 deselected, 1 dependency warning; 0 forbidden network attempts. |
| Private application compatibility selectors (`test_application_plan_inference.py`, `test_shared_application_service.py`, `test_external_execution_contracts.py`, `test_private_application_plan_http.py`) | 102 passed, 8 skipped, 1 dependency warning; 0 blocked network attempts. The skips require an independently installed application SDK. |
| Native `test_routed_gemini_postgres.py` | 11 skipped because `PERSISTENCE_TEST_POSTGRES_DSN` is unavailable. No PostgreSQL server/client tools were installed; the managed Docker socket denied access. Native accounting therefore remains unverified in this environment. |
| Ruff lint on changed Python source/tests; `git diff --check` | Passed. `ruff format --check` reports file-wide formatting changes across the touched modules with installed Ruff 0.16.10; no bulk formatting was applied. |
| `make naming-policy-check` | Passed, including 5 naming-policy tests. |
| `make source-contract-check` after commit | Fails on the frozen planning `source_identity_digest`, offline information-handling `core_runtime` hash, and bound source inventory drift, including the remediation files. No identity proposal or accepted lock change was written; refreshed identities require a separate owner decision. |
| `make release-check` | 10 release-profile tests and 15 release-artifact tests passed. SDK, backend and consumer artifacts built; SDK wheel and sdist install smoke passed. The combined check stopped at `planning_portable_baseline_changed_requires_new_version` in the frozen planning identity probe. No identity proposal or promotion was written. |

The independent review's non-engineering gates remain open: owner freeze and
preregistration decisions, external provider/account verification, independent
E1 acceptance, native PostgreSQL evidence, dedicated no-egress process
delivery, installed end-user E2, and release. Native Free E2 remains **NOT
RUN**, installed end-user E2 remains **BLOCKED_UNVERIFIED**, and E3 remains
**NO_GO**.
