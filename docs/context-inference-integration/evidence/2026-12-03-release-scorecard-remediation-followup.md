# Release scorecard remediation follow-up — 2026-12-03

**Disposition:** F14-001 is fixed and the feasible current-SDK hermetic witness
is added. Release remains **NO_GO**; independent engineering acceptance remains
**PENDING**. This follow-up records the remediation and its boundaries. It is not
an independent acceptance or operator approval.

## Anchor and scope

The checkout was clean at the reviewed head `0c52acd59ef23aa3bccad96d2128cc6ba9a087a0`,
tree `c9b0f2825164004f4dbeb87c13bd98909903584a`; fetched `origin/main` matched
that commit and the supplied Phase 13 baseline was an ancestor. The remediation
was pushed as `afb77d86aabaabe1cf9b7d9897c21c2e1534fd01`, tree
`d2348159795d689711473c20b1b1439595912ef4` (first commit
`de55ae39374cc920053ccdea16e9a7936a57beb0`, then typed installed-SDK witness
`afb77d86aabaabe1cf9b7d9897c21c2e1534fd01`). No downstream repository changed.

The original Phase 14 implementation plan was available but describes context
inspection, not this release-profile review. The separate review prompt named in
the handoff was not present in the checkout. This work followed the attached
handoff's remediation scope and preserved its explicit release and owner holds.

## Revised plan

- **Retained:** external trust pins, receipt/version checks, fixed gate inventory,
  direct/default-off behavior, strict-free denial, original-key recovery,
  `release=NO_GO`, and `independent_acceptance=PENDING`.
- **Changed:** scorecards now use `release-scorecard-v2`; the containing preflight
  uses `release-preflight-v2`. Both SDK and consumer-contract identity are
  emitted. Each projection includes the SHA256 of its complete canonical input
  manifest; observed gate rows include the receipt ID and validated receipt-byte
  SHA256. The 0.2.0 source-free SDK probe now reports the typed
  `application_plan_v1` witness separately.
- **Completed locally:** current and legacy blocked/pass projection controls,
  cross-SDK receipt rejection in both directions, legacy receipts without an SDK
  field, CLI serialization, current SDK repeat-build, source-free current-wheel
  witness, focused checks, and the exact-push workflow observation below.
- **Still blocked:** independently controlled tool/interpreter and artifact
  pins, authentic archived 0.1.0 wheel/sdist, native signed installed identity,
  Phase 13 fresh v2 source/wheel/sdist receipts and full-denominator rescore,
  actual provider/account/deployed restore evidence, owner approval, and a
  separate independent review.

The manifest digest binds canonical parsed content; it does not authenticate
the manifest or caller. Receipt hashes identify the bytes accepted against the
caller-supplied pin; they do not authenticate that trust source or the
author-reported output hashes inside a receipt. Historical v1 preflight and
scorecard records were not rewritten.

## Remediation and local evidence

The scorecard identity defect is fixed. Identical source/profile inputs using
SDK 0.1.0 and 0.2.0 now produce distinct blocked and passing projections. The
tests accept current/legacy controls, reject swapped receipts, accept an
archived legacy receipt without an SDK field only for 0.1.0, and reject that
missing field for 0.2.0. The standalone CLI and preflight envelope are covered.
Command receipts still cannot pass the independent-review gate.

The committed SDK 0.2.0 build report for the remediation commit is
`artifact-build-v1`, `bitwise_equal=true`, with origin still BLOCKED pending
independent pins. Two repeated builds produced:

| Artifact | Bytes | SHA256 |
| --- | ---: | --- |
| `personal_ai_sdk-0.2.0-py3-none-any.whl` | 17,092 | `82de84c9a4592c7452b238c07baafe0fbeddb5e0a3d76efc5c751a906ce1f873` |
| `personal_ai_sdk-0.2.0.tar.gz` | 14,396 | `dc4eb341b29a41bac32cba9e8dcc23676967d09f26eeabef497195b48b1256ea` |

The raw candidate bytes are retained in the task workspace at
`/workspace/pas-phase14-sdk-artifacts/`. They are locally built and retrievable,
not independently authenticated or accepted. The source-free current-wheel
probe reports `protocol=PASS`, `application_plan_v1=PASS`, and zero Python
network attempts at E1. The 0.2.0 witness exercises typed preview and confirmed
continuation through synthetic public HTTP frames; signed identity is `NOT_RUN`.
This Linux environment does not provide the macOS `sandbox-exec` native fence,
so the native E2 install and signed identity remain blocked.

Read-only GitHub queries found no repository releases and no retained Actions
artifacts. No genuine archived 0.1.0 package with separate provenance was
available; no legacy wheel was reconstructed. Both `offline_development`
preflights were rerun against the remediation commit. SDK 0.2.0 and legacy
0.1.0 each returned exit 3 with candidate BLOCKED, release NO_GO, and
independent acceptance PENDING; each emitted a matching canonical manifest
digest.

Checks run with the locked Python 3.12.14 environment:

| Command | Result |
| --- | --- |
| `make release-profile-check` | 14 profile tests and 15 artifact tests passed. |
| `make release-check` | Passed when rerun with explicitly enabled network mode: current SDK wheel and sdist consumer installs passed; core, reference-app, Reading Logbook, signed-HTTP, and uninstall checks completed. The hermetic harness reported zero blocked network attempts. |
| `make sdk-check` | 497 passed, 12 deselected, 2 dependency warnings; zero blocked network attempts. |
| `make reasoning-strategy-comparison-check` | Ruff passed; 19 tests passed; zero blocked network attempts. |
| `make synthetic-reasoning-install-check` | Installed consumer PASS for SDK 0.2.0. |
| `make naming-policy-check source-contract-check context-check` | Naming PASS; portable source contracts PASS (planning v45, offline benchmark generation 19); 10 context-map tests passed. Historical runtime replay and native installed capability remain NOT_RUN. |
| Ruff on changed Python files and `git diff --check` | Passed. |
| Synthetic release canary | Child exit 0 in 8.90 seconds, no timeout/output cap; harness displayed 176 passed. The displayed count is explicitly untrusted; E2 resource status remains BLOCKED. Preflight returned the expected exit 3 and candidate BLOCKED. |

The first local `release-check` and `sdk-check` attempts under the default
restricted network sandbox stalled in existing core/evaluation probes with no
failure output and were stopped after about six minutes. Rerunning those same
commands with explicitly enabled network mode completed; the offline test
harness still denied and reported zero application network attempts. No timeout
was loosened and no test was skipped to obtain the passing reruns.

## Exact push workflow

The fast-forward push to `main` triggered [Quality run 47132603232, attempt 1](https://github.com/jasonkli21/personal-ai-system/actions/runs/47132603232)
for the exact remediation commit. At **2026-12-03 15:04 UTC**, the workflow was
**IN_PROGRESS**; it had not been treated as a pass. Job IDs and observed states:

| Job | ID | State at observation |
| --- | ---: | --- |
| `native-installed-consumers` | 144346072754 | IN_PROGRESS (`make source-contract-check offline-benchmark-check sdk-install-check synthetic-reasoning-install-check`) |
| `outbound-mcp-context` | 144346073290 | SUCCESS |
| `chatgpt-sites` | 144346073419 | SUCCESS |
| `hermetic-capabilities (3.12)` | 144346073437 | SUCCESS |
| `frontend` | 144346073505 | SUCCESS |
| `backend (3.12)` | 144346073529 | IN_PROGRESS (Postgres checks) |
| `hermetic-capabilities (3.11)` | 144346073568 | SUCCESS |
| `backend-artifact-profiles (3.12)` | 144346073609 | SUCCESS |
| `backend (3.11)` | 144346073783 | IN_PROGRESS (`make backend-test-offline`) |
| `containers` | 144346073844 | SUCCESS |
| `backend-artifact-profiles (3.11)` | 144346073867 | SUCCESS |

The macOS job had started but was incomplete at the observation time. The
linked run; no result is inferred at that timestamp. The exact run later
completed successfully with all 11 jobs green. This confirms the implementation
commit's repository checks; it does not change the external release holds or
claim independent acceptance.

## Remaining F-row and profile dispositions

| Row | Updated disposition |
| --- | --- |
| F01 | PARTIAL E0. Public terms only; actual account, region, payer and privacy observations remain absent. |
| F02 | BLOCKED_PENDING_APPROVAL E3; native host execution NOT_RUN. |
| F03 | BLOCKED_UNVERIFIED E2/E3; real hardware task and eligible exact-count hosted route NOT_RUN. |
| F04 | BLOCKED_UNVERIFIED E2/E3; joined native SIWC and provider-side allowance/credit evidence NOT_RUN. |
| F05 | PARTIAL E0/E1; developer credit eligibility only, spend remains blocked. |
| F06 | PARTIAL E1. Scorecard identity fix and current SDK typed synthetic witness pass locally; independent origin pins, native installed identity and accepted outputs remain absent. |
| F07 | BLOCKED_UNVERIFIED E4; mixed-age deployed restore and physical erasure NOT_RUN. |
| F08 | PASS_SCOPED E0 documentation; runtime remains partial and manual work remains available. |
| F09 | Exact push run recorded above completed successfully; release remains BLOCKED pending independent review and owner decisions. |

All four release profiles remain `NO_GO`. Strict-free hosted APIs, SIWC,
developer credits, paid fallback, deployed/cloud recovery, Health Assistant,
Sites activation, memory/reasoning promotion, and any live provider call remain
closed. No account was linked; no personal records, provider calls, downstream
writes, deployment, publication, tag, promotion, or operator decision occurred.

Independent Sol High review of the remediation diff, v2 projection contract,
external trust, source seals and evidence custody remains required before any
acceptance or activation. Local checks and green CI cannot substitute for that
review or for the separate owner decisions.
