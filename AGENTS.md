# Development instructions

Start at the [task router](docs/README.md). Follow the named capability to its source, contract and tests, then inspect any affected dependencies.

## Authority and scope

Resolve disagreements in this order, subject to security and privacy constraints.

1. Code, executable contracts, migrations and tests
2. Dated evidence for the tested revision and topology
3. Accepted ADRs, then architecture and product intent
4. Authorized plans, then historical documents

Use current code and evidence to establish which Chapter 2 work shipped.

Inspect `git status` before editing and preserve user changes. Keep patches focused. Do not add features beyond the authorized scope or loosen tests and release gates to obtain a pass. Readability improvements must preserve behavior and persisted or wire identities.

## Durable boundaries

- Keep routes and UI thin. Services and domain modules own behavior; browser calls use the Next.js API proxy.
- Keep provider SDKs inside `backend/src/personal_ai/llm` and provider adapters. Services depend on neutral contracts.
- Route every model turn through the shared token-budgeted context assembler.
- Treat summaries as lossy, branch-scoped working context, not long-term memory. Regenerate and edit/retry use only the active branch as model context while preserving parent/supersedes links.
- Keep durable user memory separate from time-sensitive external evidence. Preserve source, observation time, freshness, and permission dependencies; enforce hard constraints before preference ranking.
- Domain applications own authoritative records, rules, and rich UI. Shared modules provide reusable AI-side capabilities.
- Keep experiments and sensitive capabilities gated until evaluated. Fakes and offline checks do not establish provider, emulator, cloud, deployment, or production-security behavior.
- Preserve authorization, consent/revocation, disclosure, idempotency, dispatch ordering, retries, replay, recovery, quotas, provenance, and evaluation integrity.

## Identity and data handling

The fixed `local` owner is only a local/test development identity. Deployed requests require verified Google user/service identity and private API invocation; local code does not establish readiness for personal data. Do not commit credentials, personal chats, or private data. Keep credentials in untracked environment files or Secret Manager.

## Documentation and checks

Update [current state](docs/current-state.md) for status, dated evidence for verification, accepted ADRs for design rationale, and the owning README for usage. Update user docs and contracts when user behavior changes. Keep setup in the root README. Maintain one route per task in the [code map](docs/codemap.md), use impact checks to find affected owners, and follow the [history policy](docs/history/README.md) for superseded material.

Run relevant checks through the Makefile with locked dependencies. Use a clean checkout for provider-free and hermetic checks. The root README documents local persistence prerequisites. Create additive identities for source-bound changes and use the owning generator for generated contracts. For documentation-only changes, check links and content and run `git diff --check`. Keep provider/emulator checks opt-in; never report cloud, emulator, or provider checks as passed based on fakes.

## Naming

Active production code, tests, public developer commands, current module READMEs, and user-visible strings use enduring capability and behavior names rather than implementation-phase IDs. Historical plans/reports and verified immutable or persisted compatibility identifiers are narrow exceptions. Comments explain invariants and reasons; tests describe behaviors.
