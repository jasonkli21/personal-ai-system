# Repository integrity verification

Reviewed remote base `053fcbb7e580f31faf339c810c6259b95979e994`. The source anchor is `330f98796cad661a040fe3a3c58fbfee27eb8380` and the planning/offline seal commit is `46380f9`. The repository owner's execution prompt authorized a source-only freeze and preregistration for independent review. No new research measurement, promotion, provider activation, paid execution, external application edit, or deployment is claimed.

## Failure ledger

The exact baseline [Quality run 46781485253](https://github.com/jasonkli21/personal-ai-system/actions/runs/46781485253) reported 3,907 passed, 34 failed, 68 errors, 59 skipped and 238 deselected on backend 3.11. This inventory groups the terminal node IDs from the hosted backend log.

| Baseline failures | Cause and disposition |
| --- | --- |
| 26 offline information failures, 3 planning failures, 3 source contract failures | Planning v44 and offline generation 18 differ from the current source. Local source checks reproduced both digests. Additive v45 and generation 19 bind the repaired source, and portable source verification passed twice on the clean seal commit. |
| 1 longitudinal contract failure and 68 setup errors (9 contract, 45 governance, 14 study) | The longitudinal dependency map drifted. The owning validator reproduced `study_source_changed_requires_new_generation`. Lock v11 preserves the protocol and validates the current map and pinned lineage. |
| 1 standalone schema failure | The generator inherited four optional nullable UUIDs from the persisted `TurnReservation`: `routing_root`, `routing_operation_key`, `required_routing_root` and `required_routing_operation_key`. The ordinary conversation detail and SSE projection omits them. Public continuation rejects injected binding fields, and a private reservation round trip retains them. The owning generator reproduced the published 1.2.0 bytes exactly, SHA-256 `68dbb68e5b59cabb3fde1a382edd9c7f36a194d9fd9e113458d6d67ad7ac7e28`. The original-key status contract and SDK version are unchanged. |
| Hermetic adaptive conformance | The adaptive verifier reproduced `adaptive_conformance_source_changed`. Seal v5 retains the 28-path set, protocol, custody and `NO_PROMOTION`. Negative tests exercise predecessor bytes and linkage, mapped bytes and set, protocol, custody and promotion. |
| Artifact 3.11 and native installed jobs | Both stopped at portable source validation. Later steps have separate verification. Several 3.12 matrix jobs were cancelled. Frontend, containers, outbound MCP and Sites passed at the baseline SHA. |

## Freeze and source preservation

The implementation seals longitudinal and adaptive source before the broad proposals. The planning and offline closures both use the recorded anchor. Offline also binds the generated v45 planning file, which necessarily follows its own anchor. The owning proposal CLI produced both artifacts in that order, with the UTC freeze and offline preregistration recorded at `2026-12-02T03:30:52Z`. The offline manifest changes only the `core_runtime` hash. The naming checker pins the two exact successor artifact bytes for inherited compatibility identifiers.

| Identity | Predecessor artifact SHA-256 | Candidate artifact SHA-256 |
| --- | --- | --- |
| Planning v44 → v45 | `df1cb1fca7b554d2d9364ff017eb59e3ae9d387d7bd80b2f18666ddcc037337e` | `1712c82c2a1f5d29c4669b62af817a3164981d6c7a0afa773071bae8eed3b658` |
| Offline generation 18 → 19 | `6a9f4fb71b0be0446bd1636c3cb4dc86aa4a916b61828ba68c7ba850fa5806fe` | `3b3b845a291c0daf333c1b0fc036665227003fc5a4da3025819423896c4a4575` |
| Longitudinal v10 → v11 | `560ef6fde0db77e79f2c1f587161f889d948f3a48b14c2a08f1d91595ea90595` | `dbcbf6b792103310ef6c7ab3057a33db9b5b2461f367eea89e926088c47c0108` |
| Adaptive v4 → v5 | `464d4af4dfd5cd95afc4dc9535d18b92985ac0caafe74ec3f7429852afb77a71` | `fb25b1d8fd968ee852b404643bbbd27e99a0c482a3a234f0f365bf594a59c217` |

Independent byte recomputation matched 583 planning, 576 offline core, 5 offline client/host, 122 longitudinal and 28 adaptive entries to the checkout and Git blobs. It matched 117 historical fixture, seal and migration blobs to the baseline. The planning aggregate is `06454e651bad6c5b5046903c969f14e3f723a09cd1e18abd7d7b9a4b4a090749` and the offline core aggregate is `6bc59fa5327ccd55a23b9cf37729402f6abf45286b00a39864d4f1b87a35de02`. The original strict planning runtime fingerprint, longitudinal protocol, and adaptive historical revision `992118dd43cf7225541b1eb9866374a79fa6ec58` are preserved.

## Verification and gates

The simplification review compared `482c8bb5` through `053fcbb`. Browser request consolidation retained fetch options, headers, SSE framing, cancellation, and terminal handling. The three shared denial fixtures retain their provider and lookup assertions. The documentation router and published archive targets resolve, and this change keeps existing migrations, frozen fixtures and package lockfiles byte-identical.

| Lane | Evidence at report creation |
| --- | --- |
| Static, navigation and portability | Source check twice on the clean seal commit. Ruff, mypy, maintained lint, naming (5 tests), capability discovery (10 tests), generated schema equality and `git diff --check` passed locally. |
| Focused source and public boundary | 75 fenced tests passed on locked Python 3.11.15 with zero blocked network attempts. Covers the new HTTP/SSE assertions, standalone client and source/tamper controls. |
| Frontend and Sites | Locked Node 22.23.5 and pnpm 11.19.0. Frontend lint, type check, 142 tests and build passed. Sites passed 12 tests and built the unbound Worker. |
| Full backend, hermetic, replay, evaluation and artifact suites | Hosted Quality is the final authority for the published head. Local evidence is separate. The shell's default socket restriction stalled tests using threaded ASGI and loopback. Fenced runners allow local sockets for orchestration and retain the runner's network-audit hook. |
| Native persistence, installed consumers, outbound MCP and containers | Disposable PostgreSQL uses the workflow's pgvector image. The macOS native fence and ARM64 outbound wheel lane require their hosted runners. Initial local container builds hit the managed proxy CA and were retried with the session CA mounted at build time. |

Independent acceptance remains open. The existing release gates, live-provider authorization, and evaluation promotion decisions remain unchanged. Refer to the [Quality workflow](https://github.com/jasonkli21/personal-ai-system/actions/workflows/quality.yml) for the exact published head's final job results.
