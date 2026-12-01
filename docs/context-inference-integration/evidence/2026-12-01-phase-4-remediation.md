# Phase 4 remediation status

2026-12-01. Engineering remediation candidate; independent acceptance remains
open. The working tree began at PAS `647d7097c71268cca24f772f5acfe498e561ea50`,
whose parent is `715f480afeca0e80a2b560cbe360c873154625e6`. GitHub's read-only
branch API confirmed that `main` still pointed at the candidate before these
changes. Travel and Health remain outside this change. The local `origin/main`
tracking ref was absent, and a normal fetch initially could not reach the
environment proxy.

No source identity, accepted threshold, seal, or release gate was rewritten.
The planning v44, information handling generation 18, adaptive conformance v4,
and longitudinal v10 identities remain frozen. GATE-01 remains
`BLOCKED_PENDING_OWNER_APPROVAL`; a successor needs final fingerprints and
separate approval.

Read-only source proposals against the remediation candidate returned planning
v45 source identity digest
`39c136fef3f47c35925e3e98ba5eb7ef9a016a045ca27ceeff8e7c77f7f7674b` and
information handling generation 19 core runtime digest
`31f706c547c0bf7d53593a5992e89b214fe60a12e70b3e7d40583771d3f1b768`. No
proposal file was written. The exact source change summary, freeze timestamp,
and benchmark preregistration require the owner's review. Adaptive conformance
v4 remains sealed at `464d4af4dfd5cd95afc4dc9535d18b92985ac0caafe74ec3f7429852afb77a71`;
no v5 manifest was written or approved.

## FREE-P4-001 — preparation and count binding

The router now carries the immutable authorized `PreparationIdentity` into the
claimed provider-send context. The strict-free Gemini fixture compares the
actual prepared generation payload digest, endpoint identity, serializer, and
input count with the committed preparation before invoking the delegate. The
counting fixture verifies that its actual payload digest matches its
digest-derived auxiliary event ID. The fixture requests count binding during
generation claim; the router derives that same event ID from the committed
preparation digest and verifies the durable auxiliary event and successful
native attempt before allowing the send. Generic routing callers keep the
existing default path, and persisted preparation/event shapes remain unchanged.

The PostgreSQL witness now includes cases for an incorrect count event link
and altered generation bytes. It asserts zero generation arrivals and no
successful terminal or replay. The positive witness records normalized
contents and SHA-256 values for both raw wire bodies without recording payload
text. The test file could not execute its database cases here: all 11 cases
skipped because `PERSISTENCE_TEST_POSTGRES_DSN` is unset. This fix therefore
still needs the requested native PostgreSQL run and independent targeted
review. GATE-02 remains blocked pending that evidence and separate acceptance.

## FREE-P4-002 — crossed authorities and process evidence

The previously recorded two-way MCP/private-dispatch and application/owner
negatives remain scoped to their existing tests. A single test-only witness now
crosses MCP, private-dispatch, and strict-free credentials, plus wrong owner
and app-client authorities. It checks separate read, dispatch-phase, count,
generation, and native-attempt observations. It skipped because the required
isolated PostgreSQL DSN is unavailable. A fresh repeat of the existing crossed
MCP/private-dispatch test hit the sandbox's `/tmp/.git` fixture guard; a
`/dev/shm` rerun reached its 60-second timeout without a pytest summary. The
combined authority result therefore remains unverified. No production boundary
defect was confirmed by local source review.

The Linux process gate could not run in this host. Its opt-in fixture found
`eth0`, `eth1`, and `lo`, while it requires only `lo`; `unshare --net` returned
`Operation not permitted`. Docker access was denied. The process-delivery lane
remains open for a compatible isolated namespace with packet observation and
the documented Unix/TLS permissions.

## FREE-P4-003 — bounded runner controls

Using the locked backend dependencies and uvloop, the positive fixture SSE and
strict Gemini parser selection passed 7 tests. The focused execution group
passed 177 tests with zero denied Python network attempts. The lifecycle suite
passed 59 tests with zero denied Python network attempts. The portable frame
boundary test timed out under the default sandbox because Unix socket writes
were denied (`PermissionError: Operation not permitted`). Repeating the same
maximum-frame, oversize, and sequence checks with scoped network permission
passed 1 test; no frame limit or timeout was changed. This does not substitute
for the isolated process gate.

## FREE-P4-004 and release scope

The paired Travel reader still has no native MCP recipient authority. This
remains the documented purpose/authority dependency; no Travel domain edit was
made. Native Free account E2 remains `NOT RUN`, installed end-user E2 remains
`BLOCKED_UNVERIFIED`, and production E3 remains `NO_GO`. No live account,
provider, or hosting action was performed. Owner decisions about successor
identities and any external pilot remain separate from this engineering
candidate.

## Verification recorded for this candidate

| Check | Result | Scope |
| --- | --- | --- |
| `py_compile` on changed Python files | Passed | Syntax only |
| Ruff on changed Python files | Passed | Static lint |
| `source_contract_check.py --check` | Failed as expected | GATE-01 drift remains in four runtime files pending approved successor identities |
| Focused strict-free execution group under uvloop | 177 passed | `test_inference_execution.py`, `test_isolated_inference.py`, `test_routing_decision_lifecycle.py`, `test_quota_aware_routing.py`, `test_provider_usage.py`; zero denied Python network attempts |
| SSE and parser selection under uvloop | 7 passed, 69 deselected | Positive synthetic stream and parser controls; zero denied Python network attempts |
| Routed Gemini PostgreSQL witness | 11 skipped | No isolated PostgreSQL DSN; newly added regressions unexecuted |
| Combined MCP/private-dispatch/strict-free authority witness | 1 skipped | No isolated PostgreSQL DSN |
| Existing crossed MCP/private-dispatch witness | Timed out at 60 seconds | `/tmp` run stopped at protected-store `.git` marker; `/dev/shm` repeat had no summary |
| Portable frame boundary, default sandbox | Failed | AF_UNIX send denied by sandbox; no application assertion passed |
| Portable frame boundary, scoped network permission | 1 passed, 20 deselected | Maximum frame, oversize denial, and sequence assertions |
| Opt-in process-delivery gate | 1 passed, 20 errors | All 20 opt-in cases stopped at the interface check (`eth0` and `eth1` present); one portable frame case passed |
| Native PostgreSQL, paired app, installed package and release gates | Not run | Missing PostgreSQL service/DSN and compatible isolated process environment |

These results establish only the stated local synthetic checks. The code and
regression commit `9dd66b01a48f9c92358ffd3b9596a44a5da61220`, parent
`647d7097c71268cca24f772f5acfe498e561ea50`, was pushed normally to `main` as a
fast-forward. A subsequent fetch resolved `origin/main` to that SHA; it remains
on the two-commit ancestry from base `715f480afeca0e80a2b560cbe360c873154625e6`.
