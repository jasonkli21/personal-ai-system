# Phase 11 evaluator remediation

Updated 2026-12-03. This report records the targeted remediation against the
independent Phase 11 review at `1379736cfd10a4e6f1f098d35fee52838e63d8c3`.
It covers the experimental evaluator only. No backend runtime, lockfile,
migration, API, production default, frozen v1 receipt, or original 48-scenario
fixture was changed.

## Remediation

### F11-01 — receipt provenance and timing custody

The v1 observation file remains byte-identical at SHA-256
`c84485b7bdfe7051f4ad7939a0fe22321ba0cd2e0fea396fb1a8dea488ab7f78`. Its
verifier requires the exact published digest, the recorded revision and tree,
and the recorded baseline and evaluator file hashes to match Git objects. It
replays the historical v1 evaluator from its recorded commit in an isolated
module namespace. V1 provenance rejects missing or extra fields, malformed
types, unknown import origins, and rewritten Git claims.

New runs use the additive v2 receipt. Its schema is strict; Git revision/tree,
source files, lock digest, and source profile are checked independently from
the current replay profile. Installed profiles require a separate profile
receipt that records the wheel and optional sdist hashes, confirms the PEP 610
local archive URL, checks every non-RECORD wheel member against installed
files, and records the lock hash, imported baseline module hashes, resolved
origin, and Python version. A verification-run receipt binds the input receipt
digest to the current replay profile. These hashes establish byte custody
within the repository; they do not establish a signed author identity.

### F11-02 — bounded work and resource accounting

The fake token counter checks the call and input-byte limits before invoking
the counter. Actual calls and units are counted before an over-budget result
is rejected, so a single cumulative-unit overshoot remains visible. Later
calls are rejected before counter work. The evaluator separately records
attempts, denials, actual source reads and results; prepared versus received
receiver bytes; logical fixture tool-envelope bytes; repository reads and
writes; lifecycle reads and writes; and authority operations by preflight,
selection, assembly, send, tool, publish, replay, setup, or injected fault.
The full fixture store snapshot is compared after each intentional fault
mutation is accounted for.

These are scoped in-memory operations. The tool-envelope byte count is a
canonical JSON representation of the in-process fixture call, not network
traffic. Deadlines are cooperative checks and do not claim native cancellation.
The receipt labels prepared input units as fake word units and does not treat
packed recall or current-read deltas as model utility or overall cost savings.

### F11-03 — lifecycle and side-effect witness

The bounded permission and revalidation suites exercise adjacent authorization
and source-revocation seams. The repository integration and retrieval-context
files contain selected-memory injection and edited-branch retrieval cases, but
those reruns did not complete under the available offline fence. None joins a
selected persisted memory with canonical terminal output and original-key
replay under an independent receiver, receipt, and multi-store observer. The
evaluator's `published` and `replay` fields remain scripted permission checks,
not a persisted chat result. M05 therefore remains **PARTIAL** and the joined
native memory lane remains **BLOCKED_UNVERIFIED**. No product path or
permission was added to close this evidence gap.

### F11-04 — candidate identity and challenge coverage

The v2 evaluator hashes the candidate ID and full permission-dependency
multiset before and after ranking, compares candidate IDs to the fixture
oracle, checks packed IDs are a subset of the ranked set, and records the IDs
whose dependencies were actually consumed before send. A same-count
substitution fails. Supplemental tests cover NFC Unicode and punctuation,
aliases, duplicate titles with distinct source dependencies, irrelevant exact
titles under a negated instruction, and no authority expansion from ranking.
These tests are separate from the frozen cohort. Existing branch edit/retry,
scope, and lifecycle suites provide adjacent witnesses; a sealed independent
challenge and real-model semantic utility remain absent. M04 remains **PARTIAL**.

### F11-05 and F11-06 — acceptance gates and reporting

The evaluator reports completed, denied, timed-out, failed, and contract-pass
counts separately. Contract passes include expected denials; packed recall is
not a claim of model consumption. Prepared units, receiver bytes, fixture tool
bytes, setup work, campaign work, and authority/store calls have distinct
labels.

The original longitudinal replay package and independent holdout are not
available in this checkout. The handoff authorizes no real-model run and
records no pinned local model, build, hardware, or reviewed native fence.
M06 remains **BLOCKED_PENDING_APPROVAL** and M07 remains
**BLOCKED_UNVERIFIED**. No model/provider call, paid cost, hidden holdout, or
promotion was performed. These gates cannot be closed by regenerating an
author-visible synthetic receipt.

## Revised M01–M08 status

| ID | Status | Evidence and remaining boundary |
| --- | --- | --- |
| M01 | PARTIAL | Frozen source module identities and baseline-to-head production-path diff verified. Full installed lifecycle and source closure remain outside this evaluator change. |
| M02 | PARTIAL | V2 scripted counters and identity assertions are independently replayed. They do not establish real-model or native resource use. |
| M03 | PASS, scoped verifier contract | Exact v1 receipt custody and replay; strict v2 schema and Git checks; independent replay profile; unpinned timing remains explicitly unauthenticated. |
| M04 | PARTIAL | Candidate/dependency identity, pack, and send-consumption witnesses plus public adversarial tests. No sealed holdout or model quality evidence. |
| M05 | PARTIAL | Existing chat injection, edit/retry, and permission tests cover separate seams. Joined persisted-memory terminal/replay and native multi-store witness remain blocked. |
| M06 | BLOCKED_PENDING_APPROVAL | No authorized pinned local model, build, hardware, or native fence. |
| M07 | BLOCKED_UNVERIFIED | No independent sealed holdout or powered paired real-model comparison. |
| M08 | PARTIAL | Review-head hosted Quality was green for all 11 returned jobs. Remediation commit CI is reported separately when available; original longitudinal replay and full immutable/history reproduction remain open. |

Production behavior remains unchanged and D remains evaluator-only. Required
independent follow-up review of the exact remediation diff remains separate
from this implementation run.

## Verification

The locked environment was synchronized with Python 3.12.14. The evaluator
check passed Ruff and all 23 comparison/control tests; its offline runner
reported zero blocked network attempts. `make naming-policy-check` passed its
policy check and five unit tests. `make context-check` passed ten tests.
`make source-contract-check` reported `PORTABLE_SOURCE=PASS`; its output
explicitly marked strict historical runtime replay and installed native
capability as `NOT_RUN`.

The bounded canonical offline runs passed 57 knowledge tests, 31 revalidation
tests, and 28 combined consumer, disclosure-authorization, and context-builder
tests. `test_memory_integration.py` and `test_retrieval_context.py` were
attempted separately under the Python offline fence, but those runs hung and
were interrupted; they are not counted as passes. This is why the joined
native M05 witness remains open.

The frozen v1 verifier replayed all 192 historical observations and reported
`timing custody=published_sha256`. The new v2 receipt is published with the
sidecar digest
`6146ae5b6a09d493ff047148de78788c1c81f6dfb7557f00d52fd6d773813843`.
Source-tree, direct-wheel, and sdist-rebuilt-wheel verifiers each replayed all
192 observations and reported `timing custody=published_sha256`. Their
verification-run receipts, including the installed artifact-profile records,
are checked in beside the observation receipt.

The locked backend build produced an sdist with SHA-256
`b82d33dca227e31ce6bec24cfc3ab37b33835f7a84f96b248a08120f216b2192` and a
wheel with SHA-256
`ba0b08449cac8403d4bf1d20e38c0069453b43bfa87a37a2ba3589c926eff64a`. The
wheel independently rebuilt from the sdist had the same SHA-256 as the direct
wheel. Installed profile checks matched every non-RECORD wheel member to the
installed payload and matched all seven frozen production-module digests.

The review-head-to-baseline production source, lockfile, and OpenAPI comparison
was clean. No backend runtime source, lockfile, migration, API, or production
default was changed. The integration/native fence, original longitudinal
package, real-model approval, and independent holdout remain unavailable or
blocked as stated above; the passing synthetic replays do not close those
gates.
