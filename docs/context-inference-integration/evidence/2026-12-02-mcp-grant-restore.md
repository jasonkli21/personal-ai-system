# MCP wire, timeout and grant restore verification · 2026-12-02

This supplements B02–B05 in the [application integration acceptance matrix](2026-12-02-application-integration.md). Travel `d2a51f1892c0196d60807e467ea52ac17f58f07a` tree `3224b8a7467564752016238f4da042ca3cb0c0a6` adds the checks. The PAS runtime implementation remains `e16f653a70ede60fa200b920c364271eb69fb596`. Use the installed adapter wheel and the updated [peer driver](../../../adapters/mcp_context/checks/travel_source_peer.py) in this revision, with Travel's native `0025` schema. No contract or runtime bytes changed in this follow-up.

| Profile | Authorized and denied activity |
| --- | --- |
| ChatGPT modern wire `2026-07-28` | Authorized trip search and exact fetch. Wrong client, resource, issuer, token kind, owner, grant and selector denied. |
| Claude native wire `2025-11-25` | Same native source and authority controls with a separate registration. |
| Gemini native wire `2025-11-25` | Same native source and authority controls with a separate registration. |

For each registration, Travel observed 10 search requests, with seven source responses authorized. One of those seven was held until after PAS's transport deadline and never published. Only three fetches reached Travel. One was stale, one was published, and one was withheld after the grant was revoked during the exchange. Travel observed eight separately accounted metadata checks, one denied after revocation. The late response had no metadata check. Invalid issuer, token, client and audience swaps and an oversized UTF-8 query made no source request. The wire cases made no writes to the trip and had no model runtime attached.

The named-store case used `pg_dump` and `pg_restore` to restore the database snapshot taken before a current grant was revoked. The restored native row still reported itself active. A fresh synthetic registration used a new serving epoch and denied the restored grant. An explicit current owner authorization created a new grant that could serve the trip. This proves the observed restart policy over a named store. Serving an older snapshot without retiring its previous registration remains held. Physical cancellation of the SQL work and all-store recovery remain held.

Run the native source command in the [demo guide](../application-integration-demo.md) with a fresh loopback test database whose name begins with `test_`. Supply matching `pg_dump` and `pg_restore` versions on the executable search path. The run used PostgreSQL 17.12 and Python 3.12.14 in a Linux namespace with only loopback and no default route. A TEST-NET connect returned `ENETUNREACH`, while the independent local TLS source connected. The PAS adapter imported from site packages. All five tests passed in 10.69 seconds with exit code 0. The expected simulated disconnect produced a broken pipe in the test listener after the withheld output. No credentials, trip contents or receipt bodies are included in this record.

Independent acceptance and real host eligibility remain open.

## Final local regression results

Travel's published source passed all 384 backend tests and 22 subtests, with Ruff, formatting and mypy checks passing. Its 68 frontend tests, lint, typecheck, and production build passed. PAS's full offline backend suite on implementation and evidence commit `32b4d48a330615b3c3f1209ed515f23646e2242e` passed 4,018 tests with 59 skips and 239 deselections in 438.59 seconds. The final run used the editable PAS checkout and protected temporary storage, with exit code 0. The earlier installed-overlay run stopped after 3,055 passes because a child process loaded the core wheel for a reasoning test that requires source provenance. An execution connection reset interrupted the first source rerun. The completed run ended at 19:08:03 UTC. The hermetic capability suite passed under normal scheduling and on two CPUs, with 972 passes across the target commands in each run.

```sh
# Use the locked development environment with the PAS checkout installed editable.
TMPDIR=/dev/shm make backend-test-offline BACKEND_TEST_ARGS='-q --maxfail=1 --durations=10'
```
