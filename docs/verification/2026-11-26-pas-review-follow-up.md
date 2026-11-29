# PAS review follow-up

This report follows the consolidated review at `9e524dc`. The follow-up implementation is in `e1d9bd9`, the portable source identities in `57acb74`, and the Health paired-assertion update in `ceba7cb`. The strict portable gate’s successor metadata and freeze time were aligned through `d0465d9`. The quota and timeout fixture correction is in `fc2f627`. [Original remediation and ledger](2026-11-26-pas-review-remediation.md)

## Local findings

| Review item | Disposition |
| --- | --- |
| MOD-02 | A typed branch input keeps the active sequence, pending user, appended records, and supersession identities together for stream, edit/retry, regenerate and external preparation. Reservation, authority checks, and cancellation cleanup retain their ordering. |
| MOD-03 | Strategy rank and optional diagnostics project admitted routing facts inside the existing transaction. Selected history and budget reporting have separate boundaries. Research domain accounting projects fetched and prior observations after the lease check. Matrix artifact reporting separates ordered publication facts from output flushing and completion. The export projection applies the existing collection, record, and encoded-byte bounds while both store reads retain their original order and snapshots. The transaction-spanning orchestrators still own admission, persistence, and cleanup. |
| MOD-03 and TEST-03 | The context projection and local bridge recovery cases moved to behavior-specific modules. Existing entry files re-export the cases and fixtures so Make commands, markers, parametrizations, and individual pytest selectors stay valid. Collection matched all 219 node IDs before and after normalizing generated UUIDs. |
| ERR-01 and TYPE-01 | Domain-owned string enums name the context budget and continuation codes. The API shares the budget error response across its two typed handlers. Seven contract cases pin status, JSON, extension fallback and suppression of internal exception details. Mypy also checks the context and provider error contracts. |
| PKG-01 | The rebuilt wheel contains 644 entries and 8,166,575 uncompressed bytes. Evaluation accounts for 219 entries and 4,232,032 uncompressed bytes, or 995,693 compressed bytes. The Postgres provider-matrix and research stores depend on evaluator contracts, and the opt-in synthetic API uses the evaluator fixture runtime. Installed benchmark verification also binds the full core source tree. Moving the namespace would change released imports and invalidate that installed closure. The current distribution retains those contracts and artifacts. The Makefile groups static, source test, evaluation, and installed checks under documented aliases. |
| CI-01 and CI-03 | The additive identities are planning v44, offline information handling generation 18, longitudinal v10, and adaptive conformance v4. Predecessor bytes, frozen cases and non-promotion decisions are preserved. Portable verification and local `actionlint` 1.7.7 validation passed. |

AST spans changed from 514 to 487 lines for routing, 76 to 47 for history selection, 342 to 319 for research dispatch, 721 to 699 for owner export, and 792 to 782 for the matrix runner. These are changes in the responsibilities of those methods. Files include the extracted functions as well.

A scratch import probe isolated the rebuilt wheel and denied the `personal_ai.evaluation` namespace. The Postgres provider-matrix store, Postgres research-experiment store, and opt-in synthetic reasoning API each failed specifically on that missing dependency. A smaller distribution needs an additive package compatibility profile that supplies those imports and verifies the installed source closure before removing any bound files.

## Verification

| Gate | Local result |
| --- | --- |
| `make check` | Ruff, scoped formatting, Mypy across four files, naming, and portable source checks passed. The first SDK invocation identified the previous generation’s literal review metadata in the verifier. The successor metadata and timestamp now have exact comparisons. |
| `make test` on Python 3.11 and 3.12 | 3,771 passed, 59 skipped and 226 deselected on each Python version. The final 3.11 run was serial and took 396.28 seconds. |
| `make eval` | 971 tests passed across 13 fenced invocations on each Python version, with zero blocked network attempts. Both runs included the sealed grounding digest, adaptive conformance and historical-lineage tamper cases. |
| Historical adaptive replay | `backend/scripts/replay_adaptive_history.py` ran the sealed case from the archived historical revision. One selected test passed with zero blocked network attempts. |
| Native persistence | 225 selected tests passed on each of Python 3.11 and 3.12 against disposable PostgreSQL and DynamoDB Local, with 29 deselections per run. |
| `make sdk-check` | 452 selected tests passed, with 12 intentional loopback deselections and zero blocked network attempts. |
| `make release-check` | Release tooling, SDK wheel and sdist, artifact isolation, and installed consumer checks passed. The consumer suites recorded 142 core, 190 reference, 56 restore and 192 signed HTTP passes with one intentional HTTP skip. |
| Backend image | The final rebuilt image served `/health` and shut down cleanly as UID 10001 for both the API and worker, using disposable local stores. |

The initial provider-free run also exposed the partial-research test’s 30 ms deadline racing the quota denial under load. The fixture now verifies the exact quota failure code and waits for a real timeout only inside the second adapter call. Both cases passed the targeted rerun.

The concurrent Python 3.11 run had two failures. An application-plan case received `context_source_unavailable` during preview, before reaching the authority boundary under test. All 20 disclosure-boundary cases passed in a separate selection. The same concurrent run also returned a different sealed grounding digest. Python 3.11’s hermetic suite and the complete serial rerun passed the original digest. Neither failure recurred in the serial rerun.

## Paired consumer verification

The PAS paired preview suites passed all 29 tests using Travel `9f95c3d`, Health `dff9586`, PAS with disposable PostgreSQL, and separate external databases reachable through a private Unix socket. The first run passed 23 tests and exposed a stale exact-field assertion in six observe cases. The corrected assertion includes the existing dispatch sensitivity field and requires `None` for preview-only data. The signed-result, fallback, and post-signing authority assertions still run for every case. [Health paired suite](../../backend/tests/test_health_preview_paired.py) · [Travel paired suite](../../backend/tests/test_travel_plan_paired.py)

The native Health reservation and projection compatibility case passed against the separately pinned Health revision `049e88a`, using its own migrated disposable database. The published Travel and Health dispatch harnesses both exited successfully against this PAS source and disposable PostgreSQL 16.2 clusters. Travel `3090bf2` completed 28 scenario rows with eight issued and eight independently received synthetic model POSTs. Both older-store restore scenarios and the separate distinct-owner control recorded zero sends. Health `29f9093` completed 26 rows with nine issued and nine independently received synthetic model POSTs. [Pinned Travel procedure](https://github.com/jasonkli21/travel-app/blob/3090bf25696dc44b7b6e90642acbe30b2d638d46/backend/verification/step4_travel/VERIFY.md) · [Pinned Health procedure](https://github.com/jasonkli21/health-app/blob/29f909311d4e2c62489dc279148e2a68e9bc88b5/verification-step4/README.md)

The historical SDK 0.1.0 wheel, built from the revision immediately preceding the 0.2.0 interface change and installed into an isolated target, passed the automatic consumer path through current PAS over loopback.

## Acceptance boundaries

- Hosted Actions record the workflow verdict for the published commit. Local workflow syntax and runner configuration were checked. [Hosted Quality workflow](https://github.com/jasonkli21/personal-ai-system/actions/workflows/quality.yml)
- Strict `make planning-eval` rejected the available runtime before replay. The sealed profile requires CPython 3.11.15 on macOS ARM64 with 94 pinned distributions. The closest local interpreter is CPython 3.11.18 on Linux x86-64 with 97 distributions and a different dependency digest. The source bytes match the portable identity.
- The native offline benchmark and provider isolation require the existing macOS fence or an independently reviewed equivalent. The Linux loopback and PostgreSQL results are scoped to the synthetic harnesses that ran.
- Independent security and release review, hosted identity and ingress, provider entitlement and billing, and deployed distributed restore require external acceptance. Production remains `NO_GO`. [Release boundary](../current-state.md#release-boundary)
