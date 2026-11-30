# Strict-free accounting review remediation

2026-11-30 · Follow-up to the independent review of candidate
`c4413b95e1c213e91acfcc95ab5d7194fb1fab3f`. The review fixes below are offline
only. Independent Phase 3 acceptance remains open; production remains `NO_GO`.
No live provider, credential, external account, deployment or user data was used.

## Findings and probes

| Item | Disposition |
| --- | --- |
| FREE-P3-001 | Fixed. A successful fixture completion with nonblank text now requires a positive `candidatesTokenCount`; thought tokens alone cannot satisfy that check. Missing or zero candidate usage raises an invalid-response error after the physical attempt and leaves the generation outcome `unknown`. Count-only zero output remains allowed. |
| FREE-P3-002 | Fixed at the strict fixture boundary. Every reported cumulative usage observation must be complete, internally consistent, monotone across prompt/candidate/thought/total counts, and within the prepared reservation. Successful terminal responses require usage metadata. The legacy/direct parser path retains its existing behavior. |
| PROBE-03 | No supported send without selected-wrapper authority was found in the direct-delegate probe: the pinned delegate raised before any physical request or attempt claim. Existing wire tests bind count and generation contents and reject serializer drift. Nested/callback mutation was not independently exercised; no reachable mismatch was confirmed. |
| PROBE-04 | Synthetic operation membership is now exercised with distinct project-scoped count and generation buckets; missing generation membership denies before any attempt. Existing native provider-accounting tests cover shared quota contention across credential rotation, but were not rerun here. Provider-specific live quota membership and reset semantics remain unverified. |

The selected route and canonical durable route-claim lifecycle remain separate.
The implementation evidence says invoking the selected pair from an already
claimed callback double-reserves. The original inference Phase 3 plan was not
present in the supplied handoff or located in the checkout; the similarly named
repository `docs/phase-3-implementation-plan.md` concerns durable memory. No
joined lifecycle was added without that scope authority. GATE-02 remains open.

## Verification

The regression suite was first run against the unchanged review candidate source
with only the new tests present. Six cases failed for the intended behavior:
both zero-candidate completion cases and the four regressive, decreasing-thought,
malformed-intermediate, and missing-final stream usage cases. The monotone usage
positive control passed. After the fix, the targeted offline run passed 11 cases
covering the completion and parser regressions, normal completion, thought-token
accounting, operation-specific quota membership, exact wire construction, and
denial of direct delegate sends. It reported zero blocked Python network
attempts. `ruff check` passed for changed Python files, and `git diff --check`
passed. The focused stream API integration did not complete in this Linux
environment: its existing positive stream control remained active beyond 90
seconds and was interrupted. That is not recorded as a pass; pinned end-to-end
SSE and native PostgreSQL verification remain open.

Source-bound gates were not rebaselined:

- `make source-contract-check` exited 2 because the changed gateway, streaming,
  and transport files differ from the frozen source identity.
- `make consumer-contract-check` exited 2 at
  `planning_portable_baseline_changed_requires_new_version:source_identity_digest,source_identity_files`.
- `make reasoning-adaptive-conformance` exited 2 at
  `adaptive_conformance_source_changed`. The complete hermetic aggregate was not
  rerun.

The supplied review says these identities require owner review and an authorized
additive identity route. No such approval or finalized Phase 3 plan was supplied,
so the frozen artifacts remain unchanged and GATE-01 stays open. The original
candidate is an ancestor of `origin/main`; remote `main` was at the candidate
before this follow-up. No force push or release approval is implied by this
remediation.

## Coverage and remaining holds

Strict-free product coverage remains one synthetic Gemini mock transport, zero
accepted live providers, and no approved second exact-counter provider. E3 stays
`NO_GO`. Native PostgreSQL/pgvector suites, independent installed-consumer
acceptance, supported end-to-end SSE completion, owner-authorized source identity
promotion, and the original plan's scope reconciliation remain open. Existing
MCP, SIWC, private-dispatch, Health, Phase 2C, paid-route, and deployment holds
are unchanged.
