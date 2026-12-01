# Phase 5 subscription review remediation

2026-12-01. The four required code findings from the supplied independent
handoff have focused synthetic repairs and regressions. Phase 5 acceptance is
still blocked by frozen source ownership and native/independent checks. Live
SIWC, billed subscription credit execution and production remain closed.

## Scope and provenance

The reviewed remote `main` and source base were
`f6414373d19c80df2fc5b5255591bc34bcf9f964`, with parent
`60ed648db46f8f391746f3da8106c992f76424a1`. The follow-up changes are on that
base. No paired domain repository, provider adapter, database schema, frozen
identity, live account, credential, source data, deployment, or billing path
was changed or used. Provider operations use the pinned local mock transport.

The handoff states that the named standalone implementation plan and
implementer final report were not supplied or present in repository history.
This record reconciles the four findings and acceptance criteria in the
handoff; exact reconciliation to that unavailable plan remains open. The
changes do not constitute independent acceptance.

## Finding disposition

| Finding | Disposition | Evidence and boundary |
| --- | --- | --- |
| SUB-P5-001 · Completion lacks local terminal binding | **Fixed in the joined local fixture.** A versioned Ed25519-authenticated local record binds owner, app/workspace, original operation key, routing root, package fingerprint, runtime, connection and revision, registration binding, `bridge_observed` producer, outcome and bounded output digest. The protected receipt stores a pending record before send and a terminal record after bounded success or definite rejection. PAS finalization compares the exact UTF-8 completion digest to the signed successful record and rejects changed output or binding. | The local turn tests exercise the real bounded mock SSE path, one observed POST, terminal persistence, exact completion, mismatched output/root/fingerprint/producer/outcome, and retained uncertainty. The signature is local provenance, not provider attestation. Independent process delivery and all-store restore remain unverified. |
| SUB-P5-002 · Original-key recovery expires with send proof | **Fixed for bounded local status.** Recovery uses the durable original key, a fresh exact local pairing, current connection registration and a protected receipt/fence read. It does not require send-proof validity and does no provider catalog, refresh, POST, fallback or replay. Signed records yield success, known rejection or unknown; missing, conflicting, revoked or invalidly signed state fails closed. | Regressions advance time beyond proof expiry, re-pair against a restarted bridge, recover success/rejection/unknown and check zero new provider requests. A pending send or contradictory restored receipt remains unknown/denied. Native process restart and independent distributed restore are outside this run. |
| SUB-P5-003 · Preview dispatches before owner confirmation | **Fixed in the local plan path.** Preview leaves the canonical PAS preparation intact, routing root open and provider untouched. Confirmation rechecks current owner/route/evidence and the exact operation key, then fences the root and dispatches that same identity. A repeated or concurrent confirmation resumes the exact root/key and is bounded to one physical POST. | No-confirm, bad-confirm, wrong owner and stale evidence controls leave zero provider calls. The `confirm_race` control observes a single POST with two exact confirmations. The historical non-local fixture keeps its prior direct behavior. |
| SUB-P5-004 · Error code alone proves rejection | **Fixed.** Only the immutable documented HTTP-status/code mapping can produce definite rejection: 403 user-not-eligible, 429 usage-limit-exceeded, 503 usage-unavailable, 400 unsupported-capability, 403 route-not-supported, 401 invalid-user, and 403 for each documented ChatPass v2 scope/context code. Any mismatch or generic rate limit remains unknown with the send fence retained. | Table-driven tests cover each accepted pair and its mismatched status; one physical attempt remains the limit. |

The HTTP receipt response keeps the previous public shape for generic turns.
Optional execution metadata fields are omitted when absent. No paid fallback,
retry, provider discovery or allowance-as-free path was added.

## Verification

Commands ran on the supplied Linux workspace with CPython 3.12.14. Protected
temporary files used `TMPDIR=/dev/shm`. The test wrapper
`/tmp/pas-p5-python` selects installed `uvloop` for offline Make targets because
the sandbox's default asyncio selector stalls AnyIO worker callbacks. This
wrapper is outside the repository. Tests use synthetic identities and the
pinned mock transport.

| Command or group | Result |
| --- | --- |
| `TMPDIR=/dev/shm make backend-test-offline PLATFORM_PYTHON=/tmp/pas-p5-python BACKEND_TEST_ARGS='tests/test_chatgpt_local_turn.py tests/test_chatgpt_bridge_transport.py tests/test_chatgpt_local_lifecycle.py tests/test_chatgpt_local_operator.py tests/test_chatgpt_oauth.py tests/test_isolated_inference.py tests/test_routing_decision_lifecycle.py tests/test_external_turns.py tests/test_subscription_entitlements.py -k "not foreground_process_fence_survives_receipt_rollback and not repaired_processes_and_restart_share_one_physical_post"'` | Exit 0: 546 passed, 4 deselected, 1 warning. The deselections are the three parameterized process-fence rollback cases and the repaired-process/restart physical-POST case; the sandbox cannot establish their native process boundary. |
| `TMPDIR=/dev/shm make backend-test-offline PLATFORM_PYTHON=/tmp/pas-p5-python BACKEND_TEST_ARGS='tests/test_application_plan_inference.py tests/test_private_application_plan_http.py tests/test_shared_application_service.py tests/test_external_execution_contracts.py tests/test_chatgpt_local_turn.py tests/test_external_turns.py -k "not foreground_process_fence_survives_receipt_rollback and not repaired_processes_and_restart_share_one_physical_post"'` | Exit 0: 198 passed, 8 skipped, 1 warning. The skips are listener-gated private profile HTTP cases. |
| `make backend-lint` | Exit 0; Ruff reported all checks passed. |
| `make naming-policy-check` | Exit 0; `NAMING_POLICY=PASS` and all 5 checker tests passed. |
| `backend/.venv/bin/python -m compileall -q` over the changed backend source and test files; `git diff --check` | Exit 0 for both. |
| `TMPDIR=/dev/shm make mcp-context-check MCP_ADAPTER_PYTHON=/tmp/pas-p5-python` | Exit 0: 214 passed against the installed MCP context adapter; offline runner reported zero blocked Python network attempts. |
| `TMPDIR=/dev/shm PYTHONPATH=tests:../adapters/mcp_context/tests:../adapters/mcp_context/src:src .venv/bin/python -c 'import asyncio,runpy,sys,uvloop; asyncio.set_event_loop_policy(uvloop.EventLoopPolicy()); sys.argv=["offline_test_runner.py","-ra","-q","tests/check_dispatch_mcp_boundary.py"]; runpy.run_path("scripts/offline_test_runner.py",run_name="__main__")'` from `backend` | Exit 0: 1 passed, 1 skipped, zero blocked Python network attempts. The skipped PostgreSQL crossed-authority case requires a disposable `PERSISTENCE_TEST_POSTGRES_DSN` whose role has `CREATEDB`. |
| `TMPDIR=/dev/shm backend/.venv/bin/python -s backend/scripts/signed_http_checks.py -ra -q backend/tests/test_private_dispatch.py` | Exit 0: 32 passed, 14 warnings, `SIGNED_HTTP_FORBIDDEN_NETWORK_ATTEMPTS=0`. The command needed an approved local loopback socket to run the existing private HTTP fixtures. |
| `UV_CACHE_DIR=/tmp/pas-uv-cache TMPDIR=/dev/shm make sdk-install-check` | Exit 0: SDK and checklist wheel/sdist install smoke passed. Pinned `hatchling==1.27.0` and `editables==0.5` were installed into ignored `backend/.venv` after the initial check found them absent. |
| `UV_CACHE_DIR=/tmp/pas-uv-cache TMPDIR=/dev/shm make release-check` | Exit 2 at `consumer-contract-check`. Release profile and artifact unit suites passed (10 and 15 tests); SDK installation and all package builds passed; platform dependency inventory reported zero issues. The core evaluation probe then reported `planning_portable_baseline_changed_requires_new_version:source_identity_digest,source_identity_files`. |
| `TMPDIR=/dev/shm make source-contract-check` | Exit 2 because modified bound source files do not match the frozen source identity. GATE-01 remains `BLOCKED_PENDING_OWNER_APPROVAL`; no identity or lock was rewritten. |
| `TMPDIR=/dev/shm make installed-core-smoke` | Exit 2 with `no_reviewed_native_launcher`. The OS-level native egress fence is not available in this workspace. |
| PostgreSQL availability | `PERSISTENCE_TEST_POSTGRES_DSN=unset`; `pg_isready=unavailable`; `docker ps` returned permission denied for `/var/run/docker.sock`. Native PostgreSQL routing/accounting and native process-delivery reruns were not performed. |

An earlier broad offline run including the isolated process-boundary tests did
not produce a pytest summary and was terminated after stalling in the
sandbox. The later completed offline runs above explicitly deselect those
cases. Their behavior is not claimed as verified here.

## Remaining gates

- **GATE-01 — `BLOCKED_PENDING_OWNER_APPROVAL`.** The bound implementation
  files changed. The existing source identity is frozen and the handoff
  requires preserving it. An owner-approved additive identity and historical
  replay are required; proposed hashes are not approval.
- **GATE-02 — acceptance open.** This workspace lacks a disposable native
  PostgreSQL service, the required Docker permission, and a reviewed native
  process launcher. Isolated process delivery, cancellation across that
  boundary and independent all-store restore remain unverified.
- **E1 open; E2 actual native Free account `NOT RUN`; installed end-user E2
  `BLOCKED_UNVERIFIED`; E3 `NO_GO`.** SIWC live eligibility and revocation,
  actual account/model/allowance controls and independent review remain
  external requirements. Developer API credit execution remains blocked by
  design; synthetic eligibility is not billing authority. Production remains
  `NO_GO`.

The independent review handoff asks for fresh independent verification of the
authorization, cost and receipt changes before a separately approved live
pilot. This remediation supplies a reviewable candidate and evidence, not
that independent approval.
