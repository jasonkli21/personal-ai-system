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
| Earlier retrieval and offline benchmark observations | [Original memory navigation measurements](https://github.com/jasonkli21/personal-ai-system/blob/482c8bb57c0c76f2a9b170ce8a3cbbd06b431952/docs/memory/2026-11-04-retrieval-measurements.json), [developmental v1 observations](https://github.com/jasonkli21/personal-ai-system/blob/482c8bb57c0c76f2a9b170ce8a3cbbd06b431952/docs/platform-independence/pi-6-benchmark-report.json), and [first, incomplete v2 run](https://github.com/jasonkli21/personal-ai-system/blob/482c8bb57c0c76f2a9b170ce8a3cbbd06b431952/docs/platform-independence/pi-6-first-v2-measurement-2026-11-02.json). The [retrieval remediation](../memory/2026-11-04-retrieval-remediation-v2-measurements.json) and [benchmark record](../platform-independence/pi-6-benchmark-report.md) retain comparative evidence and holds. |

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

## Retention

Keep one maintained owner for each living subject. Close a plan or report in
place while it carries unresolved decisions or required evidence. Once
superseded, use its published Git snapshot for human history, after checking
incoming links, offline readers, package resources and verifiers. Keep generated
contracts with their owning generator, frozen fixtures at their accepted paths,
and disposable diagnostics in ignored output. Archive only files that can be
recovered by original path and whose absence leaves offline checks self-contained.
