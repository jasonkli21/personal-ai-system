# Synthetic Travel integration demo

Use this isolated demo to exercise Travel's owner controlled trip source and the separate private planning workflow. Travel owns the records and consent. PAS owns context assembly, routing, usage admission and result recovery. Both entry points require explicit fixture setup. The included fake receiver produces a buffered answer.

## Contracts

| Path | Authority | Disclosure and state |
| --- | --- | --- |
| Native MCP | PAS verifies exact access token kind, issuer, client and resource. Travel independently resolves the delegated issuer and subject to its active owner and checks the selected trip and grant. | `travel-answer-context/1` binds a separate registration and versioned grant to one trip. Search returns a title and an opaque selection. Fetch can include dates when granted. A separate metadata exchange rechecks the grant, owner and revision before publication. |
| Private planning | Travel verifies the native browser session and CSRF proof. The operator provides a trusted PAS owner mapping, route registration and current grant. PAS uses its shared private plan and dispatch policy. | `application-plan/v1` and `pas-dispatch/1`. Travel verifies create and preview receipts, retains the original keys and keeps receipt bytes server side. An explicit confirmation uses the existing journal and consumes one send. Recovery checks canonical status and detail by GET. |
| Independent consumer | Reading Logbook's installed host and client use their own application and workspace. | Consumer v1.2.0 and installed SDK 0.1.0 and 0.2.0. The installed SDK private application plan fixture covers multiple contributions. A separate installed Reading Logbook signed source dispatch witness remains open. |
| Health | Health retains its verified principal, source authority and both consent checks. | Local preview and private synthetic recovery use the existing R5 and dispatch profiles. No Health source is registered in MCP. |

The two Travel lanes use separate grants, service credentials, original keys and retirement procedures. The Travel read projection carries title and optionally start and end dates. It excludes locations, bookings, documents, private notes and other trips. The private plan preview shows the exact synthetic trip fields, the separately granted PAS memory and private history. Browser responses carry an opaque intent, status, metadata and a currently authorized verified answer.

## Reproduce the demo

The operator checks out the reviewed PAS and Travel revisions as siblings named `pas` and `travel`, prepares their locked Python 3.12 environments and the locked Travel web dependencies, and builds the PAS core, optional reference apps and context adapter wheels. Install those wheels with `--no-deps` into the locked PAS environment. Verify the adapter and core import from site packages with `python -I`. The paired harness uses native disposable PostgreSQL with pgvector available for PAS. Travel applies migrations through `0025`.

Run from a shell whose network namespace has only numeric loopback and no default route. Prefetch packages, Chromium and the Playwright driver before fencing. The commands use owner generated synthetic session cookies, pin the loopback certificates and create a fresh PostgreSQL cluster. Use a newly created evidence directory outside the checkouts.

```sh
# From Travel. The Playwright module and PostgreSQL bin directory are operator paths.
PAIR_PG_BIN="$POSTGRES_BIN" PAIR_PAS_PYTHON="$PAS_PYTHON" \
PAIR_TRAVEL_PYTHON="$TRAVEL_PYTHON" PAIR_INSTALLED_CORE=1 \
PAIR_BROWSER_MODULE="$PLAYWRIGHT_CORE_PATH" PAIR_BROWSER_ONLY=1 \
PAIR_EVIDENCE_DIR="$BROWSER_EVIDENCE_DIR" \
bash backend/verification/step4_travel/run.sh

# Distinct opaque owner mapping, current authority, fault and restore controls.
PAIR_PG_BIN="$POSTGRES_BIN" PAIR_PAS_PYTHON="$PAS_PYTHON" \
PAIR_TRAVEL_PYTHON="$TRAVEL_PYTHON" PAIR_INSTALLED_CORE=1 \
PAIR_DISTINCT_OWNER=mapped PAIR_EVIDENCE_DIR="$DISPATCH_EVIDENCE_DIR" \
bash backend/verification/step4_travel/run.sh

# From Travel/backend with a separate disposable loopback database.
TEST_DATABASE_URL="$DISPOSABLE_TRAVEL_DSN" ANSWER_CONTEXT_PAS_PYTHON="$PAS_PYTHON" \
ANSWER_CONTEXT_PAS_PEER="$PAS_CHECKOUT/adapters/mcp_context/checks/travel_source_peer.py" \
"$TRAVEL_PYTHON" -m pytest -q -s tests/test_answer_context_postgres.py
```

The browser witness opens Travel's real trip page at the fixture's HTTPS loopback origin. The user chooses the Demo Harbor trip, opens the assistant, enters a question and previews it. The preview lists its source fields, exclusions, estimate and expiry. The receiver has seen zero POSTs at this point. The user confirms the exact preview once. The receiver sees one POST. If the reply is lost, reopening the assistant after reload checks the original request and shows only the verified buffered answer. Demo Inland displays that private planning is unavailable. The user can close the assistant and use the regular trip editor.

For MCP, the operator mediates an explicit owner decision to grant the fixture host access to Demo Harbor. The test runs the real native adapter against Travel's typed projection using the two synthetic owner identities. The user searches, selects one result and fetches it. A selection from another owner or stale grant is rejected. Revoking the grant during a read withholds publication. A new grant requires a new search and selector. All source operations have zero model dispatches and no trip writes.

Travel's browser admission uses the existing native session mapping. The distinct PAS and Travel owner ID proof is a separate paired test with a registered binding. The protected answer context wrapper also tests distinct PAS and Travel owner IDs. Browser and protected source proofs use local fixture trust. Real accounts and host clients still require an issuer backed acceptance run.

## Stop and recover

The operator disables the demo web build flag and removes the isolated route mounts. Revoke the applicable grant, connection and issuer token. Close new dispatch admission while preserving any original attempt whose delivery may have started. Retain journal keys, verified receipts, usage, quarantine evidence and the current erasure ledger. Keep the additive migrations when rolling back the demo. Stop the disposable servers and delete fixture stores and certificates after preserving content free evidence. The user can continue editing trips from the normal Travel app.

Before any real pilot, obtain approval for the exact host and source rights, verified issuer and account eligibility, consent purpose and retention, current revocation and deletion recovery, deployment and zero charge controls, ingress, restricted outbound access and independent release acceptance. Hold serving after a restore until an independent continuity authority verifies current grants and dispatch state. Current synthetic credentials, account mappings and runtime pins are for the demo only.
