# Repository simplification · 2026-12-03

Base `fbaaed32f071af91cfb1ac54ae8483613b6ab659`, tree
`780f5d499a675f344295f452d1074faa8119acb4`. Implementation runs through
`143adf836c49f6bf74636851d2754bda21a9a80b`, tree
`07e5fdc6340c6ac2236ff809da4474ae298bf343`. The base passed 11 of 11 Quality
jobs. Its predecessor `3e35836` hit the naming check in artifact Python 3.11.
A local checkout reproduced the two invalid references in current state. Travel
`b1d2669a582e7e05c3e810cb3517e718683b367a` and Health
`a795bab10889306849af51b8575e887712686b89` were read-only pins.
[Base Quality](https://github.com/jasonkli21/personal-ai-system/actions/runs/47139051767) ·
[Travel CI](https://github.com/jasonkli21/travel-app/actions/runs/46994761264) ·
[Health CI](https://github.com/jasonkli21/health-app/actions/runs/46988524117)

## Measured changes

| Scope | Base | Implementation | Change |
| --- | ---: | ---: | ---: |
| Tracked blobs and payload | 1,660 / 20,628,838 B | 1,657 / 20,597,373 B | −3 / −31,465 B |
| Docs payload | 5,377,074 B | 5,341,039 B | −36,035 B |
| Core evaluation | 222 / 4,396,283 B | 222 / 4,396,283 B | 0 |
| Other core Python | 375 / 3,821,201 B | 375 / 3,821,201 B | 0 |
| Other core assets | 49 / 146,754 B | 49 / 146,754 B | 0 |
| Backend test implementation and fixtures | 3,630,323 B / 90,540 lines | 3,628,502 B / 90,482 lines | −1,821 B / −58 lines |
| Browser source | 277,482 B | 277,074 B | −408 B |
| Browser tests | 162,009 B | 161,925 B | −84 B |
| Optional reference package tree | 518,392 B | 517,410 B | −982 B |
| Source-side experiments and guides | 180,435 B | 180,880 B | +445 B |

The navigation/archive, browser/fixture, and reference/fixture commits saved
6,496 B, 1,631 B and 1,693 B respectively. The first includes 13,316 B of dated
reports that remain available from their exact Git snapshots. The implementation
figures include added tooling, tests and the HTTP helper. Two refinements
add 424 B. The final archive wave removed 22,883 B from the checkout and
added 814 B to the history index. The handoff tree includes this report and
the current-state link. It has 1,658 tracked blobs totaling 20,607,977 B, 20,861 B below the base.

| Opened bytes across 12 tasks | Base median / p90 / max | Implementation median / p90 / max |
| --- | ---: | ---: |
| Navigation and rendered route | 12,695.5 / 25,244 / 39,637 | 7,675 / 24,201 / 24,201 |
| All opened files and route | 77,835 / 118,973 / 197,484 | 70,724.5 / 115,256 / 193,655 |
| Four-byte token estimate for all opened material | 19,459 / 29,744 / 49,371 | 17,681.5 / 28,814 / 48,414 |
| Focused scope candidate paths | 37 / 91 / 256 | 25.5 / 66 / 87 |

The same 44 required owner and test references were opened on both revisions.
Focused scope directly surfaced 31 on the base and all 44 after the changes.
Median navigation overhead fell 39.5% and median total opened bytes fell 9.1%.
The before and after manifests record full file bytes, command output and
nearest-rank p90. These measurements use the same file-byte and output accounting on both
revisions. [Code map](../codemap.md)

The core wheel is 2,148,535 B compressed and 8,443,529 B across 650 members.
The core sdist is 1,963,202 B compressed and 9,136,438 B across 651 files. Both
matched by SHA-256 and every member. The evaluation members account for
4,396,283 B uncompressed and 1,059,671 B of compressed wheel entries. The
reference wheel changed by +162 B compressed and −873 B uncompressed. The
reference sdist changed by −27 B compressed and −982 B uncompressed. The
other 12 core, SDK and example artifacts matched exactly. Consumer 1.2.0
OpenAPI SHA-256 remains
`68dbb68e5b59cabb3fde1a382edd9c7f36a194d9fd9e113458d6d67ad7ac7e28`.

## Implementation and rollback

- `349d936` gives routine tasks a direct route and names memory replay,
  strategy rescore and release trust in the existing map. Exact tests
  survive layer filtering. The registry checks method names and runnable
  backend test routes. Two superseded reports are indexed by path and blob.
  [History index](../history/README.md)
- `3d0632b` shares chat refresh and opening behavior and reduces setup repeated
  in browser, denial and stream tests. The same chat-page witness ran on both
  revisions and verified the request scope and cancellation signal for the
  initial read, the prepared result refresh and interruption recovery.
- `26bf326` shares URL checks and bounded response reading inside the optional
  reference package. Per-application authority, deadlines, byte ceilings,
  decoding and error mappings stay with each client. An independent transport
  observer matched 48 URL and response cases, and the existing 54 domain and
  composition tests passed on both revisions. A separate loopback TLS peer
  matched 12 native observations across baseline, candidate and installed
  reference code.
- `32313e9` recognizes the reviewed Travel migration `0025` in the paired test
  worker. The baseline fixture stopped before preview. The updated test ran the
  native preview and release-denial assertions at the same downstream pin.
- `5a2a7cd` covers missing symbols after the route separator and uses the
  shared refresh promise for scoped reads. Navigation and browser regressions
  passed after the change.

- `143adf8` archives two superseded planning and retrieval reports. Their
  review remediations stay in the checkout with the findings, replay results
  and unresolved routing and promotion decisions. [History index](../history/README.md)

Reverting the six implementation commits in reverse order recovered the
exact base tree in a scratch checkout. The diffs preserve durable migrations
and source seals.

Run `make context-map context-check inventory check` for navigation and source
integrity. `make test eval release-check` exercises the offline regression
baseline and release tooling. The evidence bundle records each command,
revision, interpreter, native fence, result and remaining prerequisite.

The Python 3.12 offline suite passed 4,018 tests with 59 skips. The focused
PostgreSQL workflow and memory targets passed on Python 3.11 and 3.12. Source
and installed outbound MCP checks passed 214 tests each. The paired Travel
browser run verified one send, original-key recovery, no second effect on
reload and a successful separate manual edit. The original harness expected
an obsolete heading on the pinned Travel UI and failed the same way on both
PAS revisions. The scratch observer uses the current heading and exact allowed
disclosure list, with all other lifecycle assertions retained.

## Dispositions

| Check | Result |
| --- | --- |
| S01 Inventory | `PASS_SCOPED` · Published base and implementation Git trees, member-level wheel/sdist comparison, and final handoff inventory use identical units. |
| S02 Task navigation | `PASS_SCOPED` · 12 fixed tasks and 44 required references. All tasks opened fewer bytes. Three focused scopes gained one to three useful paths. |
| S03 Semantic tests | `PASS_SCOPED` · 4,077 selected backend test nodes on each revision after normalizing generated UUIDs and the OAuth issued-at parameter. Four additional context-map tests and a baseline/candidate browser trace preserve the original checks. |
| S04 Archive | `PASS_SCOPED` · Four exact published Git blobs, original mode, resolved links, build and source-closure checks. [History index](../history/README.md) |
| S05 Runtime parity | `PASS_SCOPED` · 48 HTTP differential cases, 12 native TLS cases per revision or install, scoped frontend trace and unchanged core import graph. The installed reference client retains application-specific validation and denial behavior. |
| S06 Installed packages | `PASS_SCOPED` · Core, optional reference and SDK member and origin checks. The full core profile stays supported. A minimal profile is `BLOCKED_PENDING_APPROVAL` pending a compatible evaluator dependency closure and new source custody. |
| S07 Seals and Quality | `PASS_SCOPED` for the four source identities, exact baseline tree rollback and measured changes. The delivery receipt records Quality at the published handoff revision and its macOS benchmark outcome. |
| S08 Memory | `PASS_SCOPED` · Frozen v1 and strict v2 source, wheel and rebuilt-sdist replays each cover 192 observations. M04/M05 retain their existing live/native and independent evidence holds. |
| S09 Strategy | `PARTIAL` · Frozen v1 verified 616 supported rows, 294 unsupported rows and 182 shadows. V2 protocol and negative controls pass. Baseline and candidate source, direct wheel and rebuilt-sdist runs stop at the missing `grounded-126/C` witness. The capture reads `GroundedAttempt.verification_receipt`, which that type lacks. R03/R08 remain blocked. |
| S10 Release and SDK | `PASS_SCOPED` · Eight SDK/profile combinations preserve v2 manifest and scorecard binding, with preflight exit 3 and release `NO_GO`. Isolated wheel and rebuilt sdist pass E1 for both branches. SDK 0.2.0 additionally passes the typed plan witness. A genuine archived 0.1.0 distribution and signed installed identity remain `BLOCKED_UNVERIFIED`. |
| S11 Integration | `PASS_SCOPED` · Frontend lint, typecheck, 142 tests and production build. Paired Travel preview, named grant restore, 28 Health checks and the installed Travel browser flow pass at the pinned heads. The browser harness needed updated UI assertions in a scratch copy on both revisions. The delivery receipt binds exact push CI. |
| S12 Coverage | `PASS_SCOPED` · 1,660 base paths classified across 100 areas, repeated censuses after the navigation, fixture, reference-client and archive waves, and a reviewed residual ledger. Core source, platform-specific and live paths require the authority and evidence recorded there. |

Planning v45, offline generation 19, longitudinal v11 and adaptive v5 retain
their source identities. D remains evaluator-only. Direct reasoning remains
the default with `NO_PROMOTION`. Release is `NO_GO` and independent acceptance
is `PENDING`. The remaining holds and the exact reviewed witnesses are tracked
by their owners. [Current state](../current-state.md) ·
[Memory review](../memory/2026-12-03-context-utility-remediation.md) ·
[Reasoning review](../reasoning-engine/evidence/2026-12-03-strategy-comparison-remediation.md) ·
[Release trust follow-up](../context-inference-integration/evidence/2026-12-03-release-scorecard-remediation-followup.md)
