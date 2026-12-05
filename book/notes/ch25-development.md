# Chapter 25 development: implicit ownership transfer

## Agreed contract and scope

Bill approved implicit ownership transfer rather than a `move` keyword. A return or whole-global assignment consumes a whole named local aggregate owner. Fresh results need no keyword. Explicit `copy` preserves independent source storage. Borrowed aliases/parameters and partial fields/elements cannot be consumed. There is no move-if-possible/copy-otherwise fallback. Subsequent source or alias use is rejected; valid whole-local reinitialization restores an owned value. Branches, loops, cleanup and replacement must be checked. Scalar and ordinary handle behavior is unchanged.

The motivating examples are natural `return path` and `global_path = path`. Bill's informal examples may use camelCase; library and teaching names are normalized to the agreed naming convention. The specification's separate naming-convention edit remains uncommitted.

No Chapter 25 commit, push, installation, new student trial or delegation has been authorized. Preserve unrelated scratch files. The first implementation slice intentionally supports only return transfer. Whole-global transfer stays rejected until continued-flow/use-after-transfer analysis exists.

## Return-only implementation

`Common/SemanticModel.cs` adds the value-like `SemanticFact.TransfersOwnership` decision; the existing source fact's canonical symbol relationship remains authoritative. Return checking in `Semantics/Check.cs` retains contained-reference prohibition and ordinary type checking, then admits only a whole named non-reference local of the exact return type. Grouping is unwrapped for identity. Other existing aggregate storage still requires explicit copy.

`MoveAggregate` consumes the checked flag before stripping groups. It uses the existing move event to disarm a local cleanup holder and the existing end-storage event to expire aliases before remaining return cleanup. No new runtime ownership representation is introduced. This is bounded evidence, not a proof of all cleanup hazards.

`IR/Lowering.cs` selects the original local storage for marked returns with owned contents. Existing `End` transfers before cleanup. Plain inline aggregates continue through their ordinary value read because they have no owned backing to duplicate. The crucial difference is avoiding an ordinary recursive copy before the existing move; an IR move alone was never evidence of source-level copy elimination.

## Independent graders and actual evidence

All new graders are Python outside the compiler. `transfers.py` is the whole-increment scaffold: five cases include named return, whole-global replacement, explicit-copy preservation, whole-local reinitialization and branch reinitialization. Initial Release baseline job7732 failed four cases at the intended LYC306 ownership boundary; explicit copy passed. After return slice job7775 passes named return and explicit copy (2/5); remaining three global cases intentionally still fail at LYC306. This is not a passing Chapter 25 campaign.

Fresh Release build job7774: zero warnings/errors. `returns.py` job7784: 4/4 execution cases (nested arrays, struct containing array, tuple containing arrays, plain inline struct), public Chapter5 C -O0/-O2 harness. Same wrapper passed existing local_borrow_safety and parameters suites (parameters15/15). No Debug or additional runtime layouts yet.

`return_allocations.py` job7782: real generated-C allocator/free observer reused from Chapter23 static_storage.py. At both -O0 and -O2: fresh return, named return and grouped named return each 1 allocation/1 release; explicit-copy control 2/2. This differential detects copy-before-move and covers generated-TU calls, not RSS, timing, universal leaks or all aggregate forms.

`return_rejections.py` job7788: six compile-only intended rejections, exact exit1, empty stdout, diagnostic code/message/location. Borrowed parameter/local/readonly alias, partial field and global source retain LYC306 explicit-copy refusal. Contained-reference result type retains earlier LYC343 rejection. No hazards are executed.

Current receipts: /tmp/ch25-return-build.log, /tmp/ch25-transfers-baseline.log, /tmp/ch25-transfers-return-slice.log, /tmp/ch25-return-allocations.log, /tmp/ch25-returns.log, /tmp/ch25-return-safety.log, /tmp/ch25-return-parameters.log, /tmp/ch25-return-rejections.log. Terminal wrappers above collected; no live jobs at this checkpoint.

## Failures and corrections

Several exact-anchor draft patches failed before any writes. Initial drafts incorrectly reconstructed synchronous IR APIs, properties rather than fact fields, indentation and return signatures. Actual lowering is callback/work-stack based. Source-derived exact blocks and a before-write source-byte check allowed the small successful patch. Failed preflights did not build or establish compatibility. No evidence of concurrent source modification was established.

The first allocation grader imported nonexistent ch16/array_no_copy.py and ran no assertions. Corrected to the actual observer imported by Chapter24, ch23/static_storage.py; expectations unchanged. The contained-reference negative initially expected a return-site message, but the actual established rule rejects the result type earlier with `Function results must not contain borrowed references.` Expected message corrected without weakening code/location/exit checks.

## Next work and verification limits

Implement whole-global consumption only after integrating direct source state, alias invalidation, valid reinitialization, branch joins and loop backedges. Existing definite-assignment checks can reject direct uninitialized reads, but loop logic historically assumed initialization only grows; removing one name from a set alone is insufficient. Existing replacement invalidation does not automatically cover same-depth descriptor aliases. Investigate/reuse lifetime replay rather than invent unrelated ownership state.

Then extend allocation/lifetime/cleanup cases, Debug and all runtime layouts, migrate intentionally superseded Chapter24 return/global refusal milestones with explicit public contract changes, update normative rules and construction teaching, and run retained regressions. One code review and one text review are still unused for Chapter25. No Chapter25 reconstruction or human acceptance is claimed. Historical Chapter24 acceptance does not certify this new behavior.

## Global-transfer investigation and refusal baseline

Added `graders/ch25/global_rejections.py`: eight located-diagnostic checks for direct use, element mutation, alias use, one-branch consumption, loop-backedge consumption, loop-exit consumption, borrowed parameter, and borrowed alias. Baseline against the existing Release return-only compiler reports 2/8 (the borrowed-source refusals); six continued-flow checks still stop at the old LYC306 copy requirement. Terminal exit 1 and details are retained in `/tmp/ch25-global-refusals-baseline.log`. This is expected missing-feature evidence, not a passing suite. New consumed-owner checks specify LYC307 with `transferred`; alias use specifies LYC326. No compiler changes in this investigation.

Source inspection: CheckLoop/CheckFor restore pre-loop definite initialization for zero-trip paths; that monotonic model cannot alone represent consumption across backedges. Whole-local assignment already avoids reading old storage and can reinitialize; indexed/member assignments require the receiver. Lifetime BuildStatement captures destination, visits source, calls MoveAggregate, then releases/replaces old destination contents. Source transfer must expire aliases before replacement finalizer effects. Existing event12 expires current aliases but later acquisition can create a new handle; that does not establish source-name availability. Cleanup-holder occupancy is also not source availability. Preserve these as separate facts. The existing fixed-point graph merges incoming state near Check.cs 2849–2892; operations through21 already exist. Next inspect complete state declarations/merge and Select/Visit reads, then implement bounded consumed-source state with real control-flow joins, rather than only removing the global rejection.

## Whole-global transfer: initial implementation and focused evidence

The checker now admits an existing whole, exact-type, non-reference local aggregate owner at a whole-global assignment and marks the checked outer RHS fact `TransfersOwnership`. Borrowed sources/projections/globals retain LYC306. The existing lifetime CFG carries a checker-local possibly-consumed symbol set, unioned at joins/backedges: operation22 checks use,23 consumes,24 resets a declaration or whole-local replacement after RHS effects. This source-availability fact is separate from cleanup-holder occupancy and alias expiry. Plain Name visitation and Select acquisition check availability; whole-Name assignment suppresses only its destination read. Existing MoveAggregate disarms the holder and expires source aliases, now also consuming the source. Reinitialization permits new use/acquisition but cannot revive old aliases.

Lowering uses the original selected holder for a flagged owning assignment rather than evaluating an owned copy. Existing Store transfers/empties source before releasing the previous destination. No runtime ownership model or new move syntax was introduced. Several exact-anchor preflights refused before writes; the final semantic patch and separate lowering patch built Release successfully. A mistaken claim about changed MarkAssigned code was resolved by the actual diff: it was baseline code, not an external writer.

Terminal receipts: job7841 Release build (zero warnings/errors) and initial global refusals8/8; job7843 lowering build; job7844 transfers5, returns4, return refusals6, global refusals8, return allocation differential all passed. Expanded job7846 transfers8 and global refusals11 passed, adding successful loop reinitialization/loop-local owners/after-loop reset and refusals for old-alias revival, copying a consumed source into itself, and continue backedges. The fixed-point checks distinguish legal reset from blanket rejection of loop transfers.

New global_allocations.py initially failed setup (job7849: nonexistent observer helper; no allocation assertions ran). Corrected it to the actual Chapter23 observer HEADER/TRAILER/checked interface. Job7851 passed C -O0 and -O2: fresh/named/grouped each1 allocation/1 release, explicit copy and replacement each2/2. Cases explicitly clear global storage; there is no automatic global shutdown sweep. This measures generated-TU calls, not process memory, general leak freedom, or speed. Logs: /tmp/ch25-global-analysis-build.log, /tmp/ch25-global-analysis-refusals.log, /tmp/ch25-global-lowering-build.log, /tmp/ch25-global-{transfers,returns,return_rejections,global_rejections,return_allocations}.log, /tmp/ch25-global-loops-{positive,negative}.log, /tmp/ch25-global-allocations{,-fixed}.log. Whitespace checked after these edits.

Limits/next: Release compiler/default layout only so far. Audit alternate consumed read/acquisition paths (including len and borrowed calls), qualified global destinations, struct/tuple globals, finalizer/contained-reference cleanup hazards. Then broader Debug/layout/retained verification, explicit migration of superseded Chapter24 boundary tests, normative contract and teaching. Reviews unused; no new reconstruction, commit, installation, or human acceptance.

## Continued read-path, shape, and cleanup verification

Extended global consumption refusals to ordinary borrowed calls, explicit writable/readonly references, scalar indexing, and a second transfer. All five initially reached the correct LYC307 but the new grader expected the wrong message fragment (`consumed`); corrected it to the existing exact transferred/reinitialization diagnostic. Sixteen refusals then passed. No compiler relaxation was needed.

Added owning struct/tuple and qualified-global execution cases. Struct/tuple passed immediately. The first qualified fixture accidentally collided package `main` with function `main`; changing the package to `state` exposed a real NullReferenceException in lifetime `ObserveArray`. Its inline-member branch assumed every dotted expression had a runtime receiver fact. Added a receiver-fact pattern guard: package qualification now falls through to canonical-symbol `Select`, while actual inline projections retain their existing path. This is the same essential distinction as earlier scalar-field analysis, not a new qualification rule.

Job7865 rebuilt Release without warnings/errors and passed transfers11, global refusals16, and the existing local-borrow safety command; whitespace passed. Logs: `/tmp/ch25-qualified-{build,transfers,refusals,safety}.log`. Added a counted-leaf finalizer execution proving returned/source scopes do not release transferred leaves and destination replacement releases old contents exactly once; job7867 passed transfers12, log `/tmp/ch25-transfer-cleanup.log`. These are bounded Release/default-layout observations, not a finalizer-soundness proof.

Job7868 started a fresh Debug build followed serially by both compiler configurations' four behavioral/refusal graders and both allocation graders across four runtime layouts (each allocation grader checks C O0/O2). Logs `/tmp/ch25-matrix-*`; build `/tmp/ch25-debug-build.log`. Pending at this note's creation: no matrix success inferred. Executable inputs remain frozen. Broader cleanup/contained-reference hazards, retained regression migration, normative teaching, reviews, and chapter completion remain open.

Job7868 completed exit0: fresh Debug build clean; all 24 serial grader invocations passed. In each Debug/Release compiler configuration, default-layout transfers12, returns4, return refusals6, and global refusals16 passed. Return/global allocation graders each passed four runtime layouts and C O0/O2: fresh/named/grouped1 allocation+1 release, explicit copy2+2, global replacement2+2. The subsequent audit read all 24 saved logs and checked whitespace (terminal0; display clipped). This is focused evidence, not retained/cumulative coverage or universal lifetime/performance proof. No live jobs/children remain. Next: transfer-specific cleanup/contained-reference safety, then migrate superseded Chapter24 boundary expectations with explicit contract reasons and run retained checks; teaching/reviews remain pending.

## Transfer cleanup refusals and retained-boundary migration

Added `graders/ch25/cleanup_rejections.py`: two compile-only hazards require exit1, empty stdout, and located exact LYC330. Return cleanup must account for finalizer effects on counted references nested in the transferred result. Replacing a global must account for finalizers in its previous contents before a subsequent reference use. These deliberately exercise the established conservative same-class destruction rule, not a claim that the finalizer destroys the exact referenced instance. Initial disposable probes failed parsing because same-line declarations lacked a separator; the claim that finalizers belonged outside classes was incorrect and immediately corrected. A subsequent global-struct probe failed inert-default admission; using an empty-default array of those structs reached the intended lifetime diagnostic. No unsafe probe was executed.

Migrated only `return-local` and `global-named` in the Chapter24 `owned_boundaries.py` inventory from refusal to acceptance: Chapter25 intentionally consumes eligible whole local owners. Borrowed parameters, projections, and other existing refusal expectations remain unchanged. Job7895 passed cleanup2 and boundary18 in Debug and Release, plus whitespace. Logs `/tmp/ch25-cleanup-{Debug,Release}.log` and `/tmp/ch25-boundaries-{Debug,Release}.log`. No compiler changes in this slice.

Updated the normative ownership-boundary paragraph in place: deterministic whole-local transfer, exact type/eligibility, explicit-copy preservation, consumption through control flow/backedges, whole-local reset without old-alias revival, and cleanup/contained-reference limits. Corrected global replacement's blanket copy/drop wording. Preserved the separately approved naming-convention change. Construction teaching and review remain pending.

Job7897 is the live fresh `make test` campaign (offline SDK, both configurations, Chapters1–15); log `/tmp/ch25-cumulative-a.log`. Compiler/library/graders remain frozen until its terminal receipt. Progress is not a pass. Later retained suites, broader behavior layouts, chapter teaching and reviews remain open; no student/commit/install authority.

### Construction draft and practical use

- Added `book/chapter-25.md`, teaching deterministic local-owner consumption, distinct cleanup/alias/availability facts, graph joins/backedges and reset ordering, checked boundary metadata, and selection of the original holder before existing transfer. It is explicitly an incomplete development draft, not reviewed or reconstruction-proven.
- Added `graders/ch25/README.md` with retained contracts and serial Debug/Release/four-layout commands. The complete published matrix is pending; previous narrower matrix evidence remains as recorded above.
- Corrected the Chapter24 grader README's blanket copy requirement to explain the two deliberately changed local-owner expectations. No executable grader changed during cumulative job7897.
- Job7919 saved the walkthrough then failed its second (README) anchor; partial documentation write was retained and README subsequently corrected from actual source.
- Job7920 extracted the chapter's Bash block, substituted only candidate/SDK paths, passed `bash -n`, compiled and ran it, checked assertions and exact output `transfer, copy, and reinitialization passed`, and completed trap cleanup. This is agent walkthrough evidence, not Bill's acceptance or performance evidence.
- Cumulative job7897 is still active at this record. No cumulative pass is claimed. No Chapter25 code/text review or student trial has occurred.

### Continuation: cumulative still active; next matrix prepared

Job 7897 remains the sole running campaign; no compiler, library, or executable
grader inputs were edited during this continuation. Its log continues to advance;
no terminal cumulative pass is claimed. Prepared `/tmp/ch25-published-matrix.py`
(syntax checked, not started) extracts the Chapter 25 README bash matrix, substitutes
only candidate/SDK paths, records source hashes before/after (excluding build/cache
outputs), and preserves the shell exit and log in a fresh receipt directory.
The actual retained runner is `graders/fixit-copy/regressions.py`, with
`regressions.json`; the recalled name `run_retained.py` was incorrect. Resolve
interfaces from current source, not checkpoint labels. No later campaign started.

### Cumulative and published Chapter 25 matrix completed

Job 7897 reached terminal exit 0: `make test` Chapters 1–15, Debug and Release,
completed. This is separate from later retained suites and from Chapter 25's matrix.
The exact published Chapter 25 block first stopped in job 7937 after a clean Debug
build and passing compile-only refusals: macOS Bash rejected empty `options[@]`
under `set -u`. This was a public command defect, not a compiler failure. Receipt
`/tmp/ch25-published-matrix-a` retains exit 1 and unchanged 251 source hashes.
Replaced optional array expansion with portable positional arguments (`set --`,
`"$@"`), leaving cases and expectations unchanged. Job 7940 executed the corrected
published block and reached terminal exit 0; `/tmp/ch25-published-matrix-b` records
unchanged 251 source hashes, clean Debug/Release builds, compile-only refusals and
owned-boundary checks in each configuration, and all four execution/allocation
graders in all four runtime layouts (allocation graders internally check O0/O2).
Lesson: syntax acceptance alone does not establish that a documented shell block
works on the supported shell.

Job 7942 now runs the four public `regressions.py` suites serially (`focused`,
`later`, `layouts`, `model-syntax`), stopping at a failing suite and recording source
and both compiler DLL hashes before/after. Receipts: `/tmp/ch25-retained-a`.
This campaign is pending, not a pass. No executable inputs may change while it runs.
No Chapter 25 reviews or student trial have occurred; human acceptance remains open.

## Retained regression completion before code review

Job 7942 completed with exit 0. `/tmp/ch25-retained-a` contains all four public suites: focused 23/23, later 114/114, layouts 112/112, model-syntax 39/39; 288 commands total. Each results.json is complete and passed, every recorded exit is zero, and every command log exists. Wrapper before/after hashes match for its selected compiler, stdlib, grader and PEG source files and both compiler DLLs; this is not a claim to hash every repository file. Combined with terminal make-test job 7897 and the corrected published Chapter 25 matrix 7940, this supplies the pre-review regression evidence.

Receipt audit initially guessed receipt.json inside each suite; actual files are results.json. That failed audit ran no assertions and was corrected using the runner source. No source or test change was needed. Reviews remain pending; no Chapter 25 student is authorized, and human acceptance/commit are separate.

## Single code review completed

Read-only reviewer `ch25-code-review-a` submitted one consolidated report and was stopped. It found no demonstrated implementation defect and required correcting the grader README's stale claim that the published matrix was unrun. The README now records the verified scope and preserves the failed-shell/corrected-campaign distinction. No compiler or grader behavior changed. Review discussion of active-union coverage is not adopted as a Chapter 25 test claim; actual focused fixtures establish arrays, structs, tuples, qualified globals and counted value-class leaf cleanup. Review is source/test evidence, not proof of complete lifetime soundness. Text review remains pending.

## Single text review completed

Read-only reviewer `ch25-text-review-a` submitted one consolidated report and was stopped. Direct source verification confirmed two corrections: the lifetime event mapping is 22/check, 23/consume, 24/reset (21 is an existing imported-slot event); and the book index incorrectly advertised Chapter 24's explicit-copy-only boundary as current. Corrected the chapter mapping and added the Chapter 25 draft boundary to the index while preserving Chapter 24 acceptance as historical. Both reviews are now complete. Other review descriptions were not automatically treated as coverage evidence: actual public commands take positional compiler commands, not a claimed --compiler interface, and speculative union/variant coverage is not added to the evidence. No implementation or grader behavior changed after the verified campaigns. Human acceptance and commit remain pending; no student trial authorized.

## Human acceptance

Bill confirmed that Chapter 25 and its walkthrough look good. This records human acceptance separately from the automated reference evidence and completed reviews. No reconstruction trial was performed. Scoped local commit permission remains pending; no commit, push or installation was performed as part of this acceptance update.

## Scoped commit authorization

Bill authorized the scoped local Chapter 25 commit, including the separately approved naming-convention specification addition. Unrelated scratch files remain excluded. This authorization does not include push, installation or reconstruction.
