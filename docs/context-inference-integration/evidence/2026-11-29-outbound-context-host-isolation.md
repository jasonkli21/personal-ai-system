# Outbound context host isolation · 2026-11-29

**Phase 1 implementation evidence.** Base `a3989471eab50ff501383152801148f85b92e1e1` was fetched and verified on `origin/main`. It includes the PAS review follow-up beyond the plan's `444f1bc` snapshot. This report is included in the candidate commit. The tested Git blobs are `0aa9c6b4e641b0ffc5a8c2be0e7f1022dff6ca5c` for `contracts.py`, `5520f647ff2ede38e8532482bbf0bd81f3502ac6` for `server.py`, and `cd12450352c8a6463ef32fbdef0227412513d61d` for `test_context_host_isolation.py`.

## Plan decisions against current code

- The outbound factory is the shared core. The old keyword registration still selects ChatGPT and preserves its wire shapes. An explicit immutable profile supplies the full issuer, audience and client registration, exact recipient, projection and synthetic eligibility. The two registration forms are mutually exclusive. The legacy citation path still needs its separate browser callback. [Composition decision](../../decisions/0031-recipient-bound-outbound-context-mcp.md)
- The outbound `Composition` uses `Authority.authorize` and `authorize_delegation` to compare exact recipients. Its delegation wire accepts an opaque ID. The separate shared application owner-control fixture has a closed purpose table whose ChatGPT mapping is `mcp-read`. The outbound reader uses `answer-context`. Provisioning separate synthetic grant rows in the outbound fixture exercises the existing authority without extending owner controls, production admission, SDK, wire types or storage.
- The isolation witness deliberately shares the fixture issuer, subject, signed-token mechanism, application source and authority store. Each profile has a distinct URL, client, connection and recipient grant in its own ASGI composition. Crossing recipient grants reaches the exact comparison in the shared authority. Separate edge assertions perturb the returned binding to exercise the independent recipient and purpose check. The fixture exchanges remain bounded by the existing worker pool.
- The pinned SDK's modern discovery request is `server/discover`. Positive tests use the SDK handshake for revision `2026-07-28`, then list, search and fetch. Legacy initialization behavior stays covered by the strict framing tests. The latest CI job is macOS ARM64 and has a two-step locked backend setup. Its wheel job now verifies that contract and server imports originate in the installed distribution.

## Acceptance matrix

| Plan row | Candidate result and witness |
| --- | --- |
| T01 | Pass. The existing `test_context_server.py` and `test_context_profiles.py` cases keep the legacy wire schemas, stamps, errors, annotations, exact citation URL, browser authority and cache behavior. |
| T02 | Pass. `test_sdk_discovery_and_exact_recipient_projection` verifies all three resources through the locked SDK. Structured and text projections agree, and the separate synthetic fields show per-grant disclosure. Each search and fetch delegates one source exchange. |
| T03 | Pass. `test_crossed_credentials_and_paths_fail_before_authority` covers all six ordered host pairs, including independently wrong issuer, audience or client despite a shared verifier trust domain. `test_explicit_profile_requires_current_human_access_token` covers scope, revocation, expiry, token kind and human identity. The legacy suite covers signature and framing precedence. |
| T04 | Pass. Every ordered pair denies a different recipient's current grant before delegation despite a usable ChatGPT grant in the shared fixture. An expired grant has no fallback. The existing suites cover missing, ambiguous, wrong-purpose, installation, owner, workspace and tenant cases. |
| T05 | Pass. Every ordered pair denies a foreign selector before a source exchange. The existing cases cover client, identity, application, stale dependencies, eviction, restart and workspace/tenant isolation. Each resource owns its state. |
| T06 | Pass for publication safety. Initial and final resolution reject wrong recipient and purpose independently of the reader. Mid-read recipient, grant epoch, connection, fields and revocation changes withhold search and fetch results and leave publication state alone. The existing suites cover revision, ACL, timeout and disconnect. Physical cancellation of a running synchronous exchange remains open. |
| T07 | Pass. Legacy bounds and malformed-request cases remain in the suites. The linked-subject rate test exercises an exhausted resource alongside two resources with the same subject and independent admission. |
| T08 | Pass. Invalid profiles, mixed registration, changed environment, browser mismatch and multi-process configuration are rejected. The default PAS API has no outbound context mount. |
| T09 | Pass. Existing workspace-less Travel, workspace-scoped Fitness and browser cases ran. The explicit crossed-credential check rejects both directions between protected MCP and private dispatch before a source access or dispatch phase change. All records are fabricated. |
| T10 | Pass on Linux x86_64. The same 192-case suite ran from source and from the installed wheel, each with zero blocked network attempts. The import-origin probe verified both modules under `site-packages`. |
| T11 | No changes to Sites, inbound MCP, inference runtime or private dispatch code. The separate Sites and inbound suites were outside the affected path and were not run. |
| T12 | Release holds retained in current state and the integration boundary. This candidate awaits independent review. |

## Verification receipts

CPython 3.12.14, Linux x86_64, uv 0.13.6, MCP and MCP Types 2.3.0. Used the two backend `uv sync --locked` steps from CI and successfully installed the existing optional stack using all checked-in SHA-256 requirements. The lock's hashes covered the resolved Linux artifacts. Package provisioning and Git happened separately from test execution.

| Command or check | Result |
| --- | --- |
| On a clean archive of the base, `make mcp-context-check MCP_ADAPTER_PYTHON=<locked interpreter>` | 142 passed. Zero skips and zero blocked network attempts. |
| `backend/.venv/bin/python -m ruff check adapters/mcp_context` | Pass. |
| `make mcp-context-check MCP_ADAPTER_PYTHON=backend/.venv/bin/python` | 192 passed. Zero skips and zero blocked network attempts. |
| `UV_OFFLINE=1 uv build --no-build-isolation --python backend/.venv/bin/python --wheel --out-dir <wheel-dir> adapters/mcp_context`, followed by `UV_OFFLINE=1 uv pip install --python backend/.venv/bin/python --no-deps <wheel>` | Pass. Wheel SHA-256 `835c901c83836de0f5222860fc3f47e00999a3e0bb3afc583eb6484452131159`. Isolated Python import check resolved both module files in `backend/.venv/lib/python3.12/site-packages/personal_ai_mcp_context/`. |
| `make mcp-context-check MCP_ADAPTER_PYTHON=backend/.venv/bin/python MCP_CONTEXT_IMPORT_PATH=backend/src` | 192 passed. Zero skips and zero blocked network attempts. The adapter source directory was absent from the import path. |
| Offline runner with `backend/tests/check_dispatch_mcp_boundary.py backend/tests/test_synthetic_application_context.py` | 124 passed total, including the explicitly selected crossed-credential test. Zero skips and zero blocked network attempts. |
| `make hermetic-fence-check` | 16 passed. Zero blocked network attempts. |
| `UV_OFFLINE=1 make -k naming-policy-check source-contract-check consumer-contract-check release-profile-check` | Pass. Naming 5 tests, portable source lock check, installed consumer checks and release 25 tests passed. The existing installed consumer lane reported 192 passed and one skip for `test_two_external_application_bindings_cannot_cross` because its second synthetic host is exercised by the source HTTP profile. Strict historical replay and installed native capability are outside the portable source check. |
| `git diff --check` | Pass. |

The explicit boundary command from the repository root is reproducible
using a private temporary directory outside the checkout:

```sh
env -i PATH="$PATH" TMPDIR="<private-temp-dir>" LITELLM_LOCAL_MODEL_COST_MAP=True \
  PYTHONPATH=adapters/mcp_context/src:adapters/mcp_context/tests:backend/src:backend/tests \
  backend/.venv/bin/python -s backend/scripts/offline_test_runner.py -q \
  backend/tests/check_dispatch_mcp_boundary.py backend/tests/test_synthetic_application_context.py
```

The default managed shell sandbox stalled at CPython's executor shutdown,
including on a minimal `asyncio.to_thread` witness. The passing runs used the
managed shell mode that permits executor shutdown with the repository runner's
network fence active. The first dispatch attempt failed at
`ProtectedLocalStore` admission because this sandbox inserts `/tmp/.git`.
A private directory under `/dev/shm` met the store's existing checks.
The runner and all admission checks kept their existing settings.

## Release and reviewer boundary

Independent E1 acceptance is open. Native E2 is `NOT RUN`, installed-client
E2 is `BLOCKED_UNVERIFIED`, and production E3 is `NO_GO`. The installed Python
wheel is local package evidence. Hosted CI, installed provider clients,
free-account eligibility, live OAuth, ingress, browser click-through on
installed clients, distributed state and aggregate resource admission require
separate evidence. The local selector table lasts only for its composition.
The legacy synchronous worker retains its slot until physical completion and
cannot publish after timeout. The Sites worker remains synthetic and separate.
This report records implementation checks for the next independent Sol
review, followed by separate Luna remediation if required. [Current state](../../current-state.md)

## Luna High regression-witness remediation · 2026-11-29

Starting from candidate `326692bc52cb42cd44829d8e196a56db7c20a521`, the
remediation adds two test-only witnesses. The default API check now calls
`create_app()` with the normal environment-selected contribution list,
confirms the ordinary `/health` route and selected contribution names, and
walks direct routes plus nested mounts. It checks outbound MCP, citation and
protected-resource metadata paths, and proves the inventory rejects a
synthetic direct route and nested mount. A contribution-free control remains.
The private-dispatch boundary check now crosses credentials in both directions
for ChatGPT, Claude and Gemini profile registrations and asserts no source read
or dispatch phase change.

| Remediation check | Result |
| --- | --- |
| `make mcp-context-check MCP_ADAPTER_PYTHON=backend/.venv/bin/python` | 192 passed; zero skips and zero blocked network attempts. |
| Offline runner for `backend/tests/check_dispatch_mcp_boundary.py` using the repository's runner, CPython 3.12.14, a private `/dev/shm` temp directory and managed shell mode | 1 passed; zero blocked network attempts. |
| `backend/.venv/bin/python -m ruff check adapters/mcp_context backend/tests/check_dispatch_mcp_boundary.py` | Pass. |
| `git diff --check` | Pass. |

The sandboxed runner mode stalled during executor shutdown; the managed shell
mode completed successfully with the same network fence active. This is a
focused implementation receipt, not independent E1 acceptance or release
approval. Plan wording reconciliation remains unavailable because the literal
Phase 1 implementation plan was not present in the handoff or checkout. All
E1/E2/E3 holds above remain in force.
