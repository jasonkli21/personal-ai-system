# Repository history

The [documentation router](../README.md) and [current state](../current-state.md)
lead to maintained contracts and release decisions. The materials below describe
the repository at specific earlier revisions.

Archived paths are stored at published commit
[`482c8bb57c0c76f2a9b170ce8a3cbbd06b431952`](https://github.com/jasonkli21/personal-ai-system/tree/482c8bb57c0c76f2a9b170ce8a3cbbd06b431952).
Open the linked snapshot to follow old relative links in their original context.

| Collection | Archived paths and current route |
| --- | --- |
| October 14 stabilization | [Complete snapshot](https://github.com/jasonkli21/personal-ai-system/tree/482c8bb57c0c76f2a9b170ce8a3cbbd06b431952/stabilization/archive/2026-10-14) and [earlier router and status](https://github.com/jasonkli21/personal-ai-system/tree/482c8bb57c0c76f2a9b170ce8a3cbbd06b431952/docs/history/stabilization). The [release operator guide](../harness-excellence/release-operator-guide.md) owns current commands. |
| Initial implementation and SDK planning | [Initial roadmap, implementation guides and plans 1–8, and SDK plans HXE 0–4](https://github.com/jasonkli21/personal-ai-system/tree/482c8bb57c0c76f2a9b170ce8a3cbbd06b431952/docs). The memory plan referenced by later verification stays in the checkout. See [architecture](../architecture.md) and [SDK and release tooling](../harness-excellence/README.md) for maintained guidance. |
| Chapter 2 | [Earlier planning source copies](https://github.com/jasonkli21/personal-ai-system/tree/482c8bb57c0c76f2a9b170ce8a3cbbd06b431952/docs/personal-ai-chapter-2/personal-ai-next-scope-detailed-implementation-plans/source) and implementation guides 1, 2, 11–13, 16–19, and 21–24 in the [original chapter](https://github.com/jasonkli21/personal-ai-system/tree/482c8bb57c0c76f2a9b170ce8a3cbbd06b431952/docs/personal-ai-chapter-2). The [in-tree plans and evidence](../personal-ai-chapter-2/README.md) retain pending work and original verification paths. |
| Earlier retrieval and offline benchmark observations | [Original memory navigation measurements](https://github.com/jasonkli21/personal-ai-system/blob/482c8bb57c0c76f2a9b170ce8a3cbbd06b431952/docs/memory/2026-11-04-retrieval-measurements.json), [developmental v1 observations](https://github.com/jasonkli21/personal-ai-system/blob/482c8bb57c0c76f2a9b170ce8a3cbbd06b431952/docs/platform-independence/pi-6-benchmark-report.json), and [first, incomplete v2 run](https://github.com/jasonkli21/personal-ai-system/blob/482c8bb57c0c76f2a9b170ce8a3cbbd06b431952/docs/platform-independence/pi-6-first-v2-measurement-2026-11-02.json). The [retrieval remediation](https://github.com/jasonkli21/personal-ai-system/blob/9ac58d9033ca2e172258e4802b9fef98ea278b20/docs/memory/2026-11-04-retrieval-remediation-v2-measurements.json) and [benchmark record](../platform-independence/pi-6-benchmark-report.md) retain comparative evidence and holds. |

Run these commands in a clone that contains the snapshot.

```sh
snapshot=482c8bb57c0c76f2a9b170ce8a3cbbd06b431952
git ls-tree -r "$snapshot" -- stabilization/archive/2026-10-14
git show "$snapshot:stabilization/archive/2026-10-14/evidence/source-inventory.json"
```

The Git tree records each archived path, file mode and blob hash. For example,
the original retrieval measurements have blob ID
`399cce1c63fcc83c367a4eb017987cff171fcf20`, and the October source inventory has
blob ID `5f1323bdbb064f0f753c27b7bbc4fa70e86e3520`. Shallow checkouts may
need the published history or the immutable web links for human retrieval.

## December 1 reviewed snapshot

| Archived collection | Current route |
| --- | --- |
| [Chapter 2 review handoffs, earlier implementation guides, routing refactor, paired-run summaries and one-time repository update helper](https://github.com/jasonkli21/personal-ai-system/tree/9ac58d9033ca2e172258e4802b9fef98ea278b20/docs/personal-ai-chapter-2) | [Detailed plans, prerequisites and current boundaries](../personal-ai-chapter-2/README.md) |
| [Platform independence planning handoffs, inventories, PI-2 through PI-7 dated verification, and PI-6 v2 observations](https://github.com/jasonkli21/personal-ai-system/tree/9ac58d9033ca2e172258e4802b9fef98ea278b20/docs/platform-independence) | [Consumer contracts and gate records](../platform-independence/README.md) |
| [Memory plan reviews, dated consolidation, longitudinal and retrieval measurements, and governance run A/B](https://github.com/jasonkli21/personal-ai-system/tree/9ac58d9033ca2e172258e4802b9fef98ea278b20/docs/memory) | [Retrieval remediation](../memory/2026-11-04-retrieval-remediation.md), [governance acceptance matrix](../memory/2026-11-04-governance-implementation.md), and [current holds](../current-state.md) |
| [Early release plan reviews and raw context, memory and research evaluations](https://github.com/jasonkli21/personal-ai-system/tree/9ac58d9033ca2e172258e4802b9fef98ea278b20/docs/releases) | [Release operator guide](../harness-excellence/release-operator-guide.md) and [current holds](../current-state.md) |

These are dated outputs and guidance. Phase 36's receipt/report collection stays
together with the integrated matrix evidence. The PI-8 verifier reads its ledger
and receipt register from Git. Pending requirements, source manifests, blockers,
frozen data and offline or installed resources remain at their owning paths.
Human retrieval can use the published links or `git show REV:path` in a clone
that contains the commit. Builds and ordinary checks remain self-contained.

## Superseded architecture and implementation reports

The reports are available at published revision
`fbaaed32f071af91cfb1ac54ae8483613b6ab659`, with original mode `100644`.

| Original path | Git blob | Current owner |
| --- | --- | --- |
| [docs/architecture-reconciliation-2026-10-02.md](https://github.com/jasonkli21/personal-ai-system/blob/fbaaed32f071af91cfb1ac54ae8483613b6ab659/docs/architecture-reconciliation-2026-10-02.md) | `6864b5fb17b9caa2bfa4042c45019e8307970bfd` | [Architecture](../architecture.md) |
| [docs/repository-modularity-refactor-2026-10-11.md](https://github.com/jasonkli21/personal-ai-system/blob/fbaaed32f071af91cfb1ac54ae8483613b6ab659/docs/repository-modularity-refactor-2026-10-11.md) | `c13f2d8e928579f33323f14023f8c183e357ca08` | [Code map](../codemap.md) |
| [docs/personal-ai-chapter-2/phase-32-implementation-report.md](https://github.com/jasonkli21/personal-ai-system/blob/fbaaed32f071af91cfb1ac54ae8483613b6ab659/docs/personal-ai-chapter-2/phase-32-implementation-report.md) | `6fbcca1462a0da4ad9fdea0888747440defb1f1f` | [Planning review and remaining limits](../personal-ai-chapter-2/phase-32-review-remediation-evidence-2026-10-12.md) |
| [docs/personal-ai-chapter-2/phase-33-implementation-report.md](https://github.com/jasonkli21/personal-ai-system/blob/fbaaed32f071af91cfb1ac54ae8483613b6ab659/docs/personal-ai-chapter-2/phase-33-implementation-report.md) | `e78482edf3a07ff202ad04df80760e132b216ce2` | [Retrieval review and remaining integration gap](../personal-ai-chapter-2/phase-33-independent-review-remediation-evidence-2026-10-12.md) |

## Superseded memory and inference plans and reviews

The original files have mode `100644` at `5b8fd6ebed04141cb064c7dae40d9d1a527784df`.
Retrieve a file from a full-history checkout with `git show 5b8fd6ebed04141cb064c7dae40d9d1a527784df:PATH`.

| Original path | Git blob | Current owner |
| --- | --- | --- |
| [docs/phase-3-implementation-plan.md](https://github.com/jasonkli21/personal-ai-system/blob/5b8fd6ebed04141cb064c7dae40d9d1a527784df/docs/phase-3-implementation-plan.md) | `7d4ad8cf1ab2ccb0893c2176c47ec8ef9e338e75` | [Memory contract](../decisions/0009-simple-attributable-memory.md) and [offline verification and release holds](../releases/phase-3-simple-memory.md) |
| [docs/phase-16-independent-review-2026-10-07.md](https://github.com/jasonkli21/personal-ai-system/blob/5b8fd6ebed04141cb064c7dae40d9d1a527784df/docs/phase-16-independent-review-2026-10-07.md) | `3c75e0daee9a5c6ed6c799d4a4292edb7f914f58` | [Nine resolved findings and remaining acceptance checks](../personal-ai-chapter-2/phase-16-implementation-evidence.md) |
| [docs/personal-ai-chapter-2/memory/mem-0-independent-review.md](https://github.com/jasonkli21/personal-ai-system/blob/5b8fd6ebed04141cb064c7dae40d9d1a527784df/docs/personal-ai-chapter-2/memory/mem-0-independent-review.md) | `26c6d13d09d042fd76f602f0cda0cbdbc34e94bd` | [Finding-by-finding remediation](../personal-ai-chapter-2/memory/mem-0-review-remediation.md) and [entry verification with independent acceptance still open](../memory/mem-0-entry-reverification.md) |

## Retention

Keep one maintained owner for each living subject. Close a plan or report in
place while it carries unresolved decisions or required evidence. Once
superseded, use its published Git snapshot for human history, after checking
incoming links, offline readers, package resources and verifiers. Keep generated
contracts with their owning generator, frozen fixtures at their accepted paths,
and disposable diagnostics in ignored output. Archive only files that can be
recovered by original path and whose absence leaves offline checks self-contained.
