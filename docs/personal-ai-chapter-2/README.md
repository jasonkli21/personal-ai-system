# Personal AI Chapter 2 planning package

Use the [documentation router](../README.md) and [current state](../current-state.md)
for current behavior and release decisions. This chapter records planning scope,
durable design history and the evidence collected during implementation.

## Current and future boundaries

- [Detailed plans and prerequisites](personal-ai-next-scope-detailed-implementation-plans/README.md)
  include the unclosed work and its original acceptance criteria. The
  [numbering map](NUMBERING-MAP.md) links the old and regenerated plan IDs.
- [ADR 0021](../decisions/0021-polyglot-persistence-foundation.md),
  [storage ownership](phase-10-storage-ownership-and-access-patterns.md) and
  [cutover verification](phase-10-migration-cutover-and-verification-plan.md)
  record the persistence decision and external prerequisites.
- The evidence for [provenance](phase-14-implementation-evidence.md),
  [derived context and revocation](phase-15-implementation-evidence.md),
  [Finance](phase-28-implementation-evidence.md) and
  [Health](phase-29-implementation-evidence.md) records remaining work from this
  chapter. [Integrated verification](phase-36/implementation-report.md)
  preserves the historical release matrix and its limitations.

## Scope preservation and package contents

The [product decisions](01-product-requirements-and-decisions.md),
[target architecture](02-target-architecture.md), [free-tier inference design](03-free-tier-inference-and-routing.md),
[storage strategy](04-storage-and-artifact-strategy.md), [sequencing](05-phased-implementation-plan.md),
[free-tier bottlenecks](06-free-tier-bottlenecks.md), [final review](https://github.com/jasonkli21/personal-ai-system/blob/9ac58d9033ca2e172258e4802b9fef98ea278b20/docs/personal-ai-chapter-2/07-final-review-record.md),
[sidecar plan](08-chatgpt-plan-and-ai-sidecar.md), [early reconciliation](https://github.com/jasonkli21/personal-ai-system/blob/9ac58d9033ca2e172258e4802b9fef98ea278b20/docs/personal-ai-chapter-2/09-phase-0-reconciliation.md)
and [compatibility notes](COMPATIBILITY.md) set the original scope. Use the
[history index](../history/README.md) for superseded guides, planning source
copies and the original chapter overview.

## Extensibility planning route

See the [Application Integration Contract](02-target-architecture.md#application-integration-contract),
[task and evaluation extension seams](02-target-architecture.md#task-validator-and-evaluation-extension-seams),
[execution identity and cost modes](03-free-tier-inference-and-routing.md#execution-identity-and-cost-modes)
and [routing refactor](https://github.com/jasonkli21/personal-ai-system/blob/9ac58d9033ca2e172258e4802b9fef98ea278b20/docs/personal-ai-chapter-2/phase-18-21-architecture-refactor-implementation-plan.md)
for the design history. The maintained [consumer contract](../platform-independence/consumer-v1.md)
and [integration docs](../context-inference-integration/README.md) explain current boundaries.
