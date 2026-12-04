# Repository history

Use the [documentation router](../README.md) for maintained guides and
[current state](../current-state.md) for open work and release decisions.
Published Git snapshots preserve historical files with their original paths
and links.

## December 3 planning and evidence snapshot

The [pre-cleanup documentation tree](https://github.com/jasonkli21/personal-ai-system/tree/5cb442fd162c0d878adb0b0c15fb9f30c80d9377/docs)
contains the main archived collections. The [preceding review tree](https://github.com/jasonkli21/personal-ai-system/tree/5b8fd6ebed04141cb064c7dae40d9d1a527784df/docs)
also holds the Phase 3 implementation plan, Phase 16 independent review and
MEM-0 independent review, plus the earlier versions of the MEM-0 entry
reverification and Phase 3 simple memory release report.

| Collection | Maintained entry point |
| --- | --- |
| Chapter 2 roadmaps, plans, numbering and implementation reports | [Design decisions and open work](../personal-ai-chapter-2/README.md) |
| Initial implementation plans and release reports | [Architecture](../architecture.md), [local persistence](../local-persistence.md), and [deployment](../gcp-deployment.md) |
| Memory and reasoning plans, designs and dated reports | [Memory implementation](../../backend/src/personal_ai/memory/README.md), [reasoning](../reasoning-engine/README.md), and [evaluation](../verification/evaluation.md) |
| Platform and harness planning, implementation reports and reviews | [Consumer contracts](../platform-independence/README.md) and [release operations](../harness-excellence/release-operator-guide.md) |
| Early context, inference and runtime reports | [Integration contracts](../context-inference-integration/README.md) and [current readiness](../current-state.md) |

To retrieve an original file offline, use a clone that includes the snapshot
and substitute the original path.

```sh
snapshot=5cb442fd162c0d878adb0b0c15fb9f30c80d9377
git ls-tree -r "$snapshot" -- docs/
git show "$snapshot:docs/personal-ai-system-integrated-roadmap-11-03.md"
```

## Earlier snapshots

| Snapshot | Contents |
| --- | --- |
| [October stabilization](https://github.com/jasonkli21/personal-ai-system/tree/482c8bb57c0c76f2a9b170ce8a3cbbd06b431952) | Stabilization archive, initial guides and SDK plans, earlier Chapter 2 source copies, and preliminary retrieval and offline measurements. |
| [December 1 reviewed tree](https://github.com/jasonkli21/personal-ai-system/tree/9ac58d9033ca2e172258e4802b9fef98ea278b20) | Earlier review handoffs, routing refactor, paired-run summaries, platform reports, and memory observations. |
| [Repository simplification baseline](https://github.com/jasonkli21/personal-ai-system/tree/fbaaed32f071af91cfb1ac54ae8483613b6ab659/docs) | Architecture reconciliation, October modularity report, and planning and retrieval implementation reports. |
| [Repository simplification review](https://github.com/jasonkli21/personal-ai-system/tree/5b8fd6ebed04141cb064c7dae40d9d1a527784df/docs) | Initial durable memory plan, inference review, and independent memory benchmark review. |

## Retention

Keep one maintained owner for each subject. Keep unresolved decisions,
active operator procedures, generated contracts and executable evidence with
their consumers. Archive superseded prose after checking incoming links and
offline dependencies. The Git tree records each archived file's original path,
mode and blob ID. Shallow clones can use the published snapshot links or fetch
the revision before going offline.
