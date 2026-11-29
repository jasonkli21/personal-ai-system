# Gemini native context candidate · 2026-11-29

Baseline `b7259f59106810f48d4d2c6048b21ff769a9f5d5`. The parent is the verified Claude candidate `f7b83a45b15a768dc71c8454482bd253ca99a6fb`. Gemini uses the same protected operations and compatibility transport with an exact `gemini-mcp` registration, dedicated resource path and separate client and grant. [Claude evidence](2026-11-29-claude-native-context.md)

Google's standards confirm Streamable HTTP and revision `2025-11-25`, including initialization and stable schema snapshots. The private custom app help confirms manual credential entry and account prerequisites. The current OAuth guide includes manual credentials as a console alternative to dynamic registration. It did not substantiate a blanket registration-endpoint requirement for the private flow or the planning claim about CIMD. The fixture advertises no registration endpoint. Its confidential client uses Basic authentication as an executable contract example. The actual private redirect, client authentication method and account entitlement remain unverified. [Google MCP standards](https://developers.google.com/connected-apps/mcp/server-optimization) · [Private custom apps](https://support.google.com/gemini/answer/17209137?hl=en-12) · [OAuth guide](https://developers.google.com/connected-apps/mcp/oauth)

| Gate | Integrated candidate evidence |
| --- | --- |
| S01–S02 | Both native resources list and call only the two URL-free tools. Raw Gemini handshake offers exactly 2025-11-25 and checks the committed initialization and tool schema snapshot. JSON/SSE Accept, absent or unsupported headers, invalid frames, wrong host/path, 401/403 and no-session behavior are covered by native and current-edge suites. The ChatGPT endpoint denies the legacy initialize transcript. |
| S03 | Source and wheel verify the signed issuer transcript including exact redirects, resource, client, S256, expired or replayed code, revocation and reconnect. The Gemini fixture also rejects the wrong client secret. Approved issuer, private redirect and actual client authentication are external gates. |
| S04 | All six ordered host pairs reject crossed credentials and independently crossed client/audience claims, selectors and grants on their actual edges. The shared store, issuer and subject are held constant. Each denial has positive read controls. A claimed Google User-Agent cannot bypass authorization. The current shared authority suite exercises owner, workspace, install, ACL, purpose and grant checks. |
| S05–S06 | Native mid-read token revocation, disconnect, restart and overflow withhold results or publication for both hosts. Gemini verifies rate sharing across approved clients with one linked subject. Positive calls make one source exchange with zero retries. Existing shared-core checks cover grant, revision, ACL, timeout, concurrency and state bounds. Output accounting includes the native JSON-RPC envelope. Physical cancellation and aggregate admission remain release blockers. |
| S07–S08 | Default API stays unmounted. Test issuer and fixtures are excluded from the wheel. Existing ChatGPT URL-free and citation suites and crossed private dispatch checks passed. Inbound MCP, Sites and inference are outside the changed path. |
| S09 | Hermetic source, installed wheel, dispatch and contract gates below. |
| S10, A11, B11 | [Operator contract and onboarding](../native-context-preview.md). Claude and Gemini offline candidates verified. Live Free-account validation is `BLOCKED_UNVERIFIED` for both, with no approved native test accounts, issuer or HTTPS preview in this session. |
| X12 | The Claude commit is the immediate parent. The two-commit chain is the only implementation history over the observed baseline. Remote result is verified separately at push. |

## Verification receipts

CPython 3.12.14, Linux x86_64, MCP and MCP Types 2.3.0. The optional stack matched the checked-in dependency hashes on Linux. Test runs used the repository's offline fences and the managed shell required for Python executor shutdown.

| Command or check | Result |
| --- | --- |
| `backend/.venv/bin/python -m ruff check adapters/mcp_context backend/tests/check_dispatch_mcp_boundary.py` and `git diff --check` | Passed. |
| `make mcp-context-check MCP_ADAPTER_PYTHON=backend/.venv/bin/python` | 214 passed. |
| `UV_OFFLINE=1 uv build --no-build-isolation --python backend/.venv/bin/python --wheel --out-dir <wheel-dir> adapters/mcp_context` and offline `uv pip install --reinstall --no-deps` | Passed. Wheel SHA-256 `9f1857390833b35b24f8f18d548182dd46ed2ddb373d4b82c4aecbd32bdae671`. Isolated Python resolved the server, contracts and compatibility edge from site-packages. Wheel member inspection found no fixture or test tree. |
| `make mcp-context-check MCP_ADAPTER_PYTHON=backend/.venv/bin/python MCP_CONTEXT_IMPORT_PATH=backend/src` | 214 passed using the installed adapter. |
| `backend/scripts/offline_test_runner.py -q backend/tests/check_dispatch_mcp_boundary.py backend/tests/test_synthetic_application_context.py backend/tests/persistence/test_strict_zero_gate.py` with the Phase 1 hermetic environment | 127 passed. |
| `UV_OFFLINE=1 make -k naming-policy-check source-contract-check consumer-contract-check release-profile-check hermetic-fence-check` | Passed. Naming 5, release profiles and artifacts 25, hermetic fence 16. The portable source lane excludes historical replay and installed provider capability. The existing signed HTTP consumer lane passed 192 cases and skipped its two-external-binding test, which uses the separate source HTTP profile. |

MCP source and installed suites had zero skips and zero blocked network attempts. E1 independent acceptance remains open, native E2 remains `NOT RUN`, installed-client E2 remains `BLOCKED_UNVERIFIED` and E3 remains `NO_GO`. No live issuer, provider account, deployment, real source data or paid service was exercised.
