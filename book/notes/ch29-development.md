# Chapter 29 — Generic Classes and Structs (in progress)

Bill approved a chapter covering both generic nominal forms, separately from
HashList, Dict, generic relationships, and new nested-type declaration features.
Work is isolated on branch `chapter-29-generics` in `/Users/bill/projects/lyric-ch29`,
based on accepted Chapter 28 commit `3838c7b`. Main-tree Chapter 28 verification
continues independently. No chapter acceptance, commit, reviewer or student trial
has occurred for Chapter 29.

## First construction slice

Start with explicit generic structs, then methods and classes. Reuse the existing
`GenericSpecialization` lifecycle and canonical identity lookup rather than add a
parallel cache. Templates defer concrete member/layout checking. Concrete identity
must be published before recursive field resolution; illegal infinite inline
layout still must be rejected. Record-expression construction needs specialization
as well as annotation lookup. Generic binding visibility must not accidentally
permit unqualified member access.

Ordinary classes merge contributions after checking ownership agreement. Their
generic equivalent must handle every contribution coherently; file order must not
choose meaning. Method-local generics and open generic interface implementations
are distinct scope questions, not automatically part of a field-only first slice.

## Baseline evidence

The isolated Release compiler restored using an explicitly empty NuGet source
list and built offline with zero warnings/errors (job 1720). No main-tree build
outputs were reused. The initial independent Python grader reuses the public
Chapter 10 execution harness, with exact stdout, empty stderr, zero exit, and C
execution at O0/O2. Its four retained cases cover explicit application, distinct
type arguments, repeated identity through a function parameter, and nesting.

All four baseline cases parsed and failed with LYC306 Unsupported semantic
construct: TypeParameters (job 1721). This is the intended baseline rejection,
not an implemented feature or passing chapter. No compiler source edits had been made at that baseline.
Negative cases, methods, classes, lifecycle and broader regressions remain to be
constructed alongside the implementation.


## First explicit struct slice

The shared GenericSpecialization ownership guards now admit Struct as well as
Function and Enum. Check reuses the canonical FindSpecialization path and publishes
the concrete nominal identity before resolving fields. DeclareStructMembers is
shared by ordinary structs and concrete instances; templates defer unbound member
and layout/default passes. Type bindings on specialized structs are visible through
the existing narrow member-scope lookup exception. Ordinary members remain qualified.

Record hinting must call ReadType with allowStructs true, exactly as BindRecord
does. The former raw-text lookup crashed for explicit generic record heads. An
initial correction omitted allowStructs and rejected ordinary std.ryu records;
that was corrected, not counted as successful verification. Guessed enum-kind and
helper names also produced build failures. Several exact-anchor preflights refused
before writing; their old-source builds were not run. These failures reinforce that
checkpoint symbol names and offsets are orientation, not source authority.

Job 1813 completed successfully; job 1814 audited the saved logs. Release builds
with zero warnings/errors, and all four public execution cases pass at the harness's
O0/O2 settings. There are currently zero rejection cases: this is only a first
working slice, not chapter acceptance. Diff whitespace checks pass. Recursive layout
rejections, argument errors, defaults, methods, classes, and retained regressions
remain pending. No commit, installation, or publication was performed.

### First rejection probes

Four execution cases still pass. The first rejection run (`/tmp/ch29-negative-first.log`) exposed two test expectation mistakes: missing/excess arguments produce LYC303, not LYC306; those expectations were corrected but have not been rerun. Both signature-discovered and body-discovered inline recursive structs timed out at the unchanged 30-second harness limit. These are unresolved implementation failures, not accepted rejections. No timeout was weakened. The nominal diagnostic still incorrectly says enum for structs.

The existing Chapter 28 monitor separately reported a qualified-global-owner matrix failure involving a std.ryu lexical/package qualifier collision; its later numerical and timing stages did not run. Priority/repair scope is awaiting Bill; this is not part of the generic-struct refactor.

### Recursive-layout boundary (continuation)

The first four construction cases plus four argument/layout rejections passed
in Release after adding finite-layout validation when outermost nominal discovery
completes (`/tmp/ch29-layout-tests2.log`, job1945 exit0). Recursive identities
must be published before resolving fields, but a completed infinite inline shape
must not escape into body analysis. The existing layout diagnostic is LYC341;
the two new cycle fixtures originally expected the wrong LYC306 and were corrected.
A fifth execution case constructs `Tree<T>` with `[Tree<T>]` children, reads its
value, and exits; it passed with the other eight cases (job1959 exit0). Arrays
break inline layout cycles, unlike direct embedded fields.

A further rejection now checks an invalid inline-recursive specialization hidden
behind an array in another specialization. The outermost validation provisionally
checks canonical types, since validating only the returned holder misses that
invalid element type. Coverage and cost of this broader check remain under test.
Job1964 runs Release build, Chapter29 cases, Chapter10 structs and Chapter11
generics serially; logs `/tmp/ch29-layout-*5.log`. Do not infer completion yet.
Earlier patch preflights refused stale stack/list anchors without edits; the
first script placed set-e too late and built unchanged source after refusal.
The later CanonicalTypes property spelling failed compilation; corrected to the
existing method call before job1964. These failures are not passing evidence.

### Late defaults and methods: next preparation boundary

The serial Release campaign (job 1964) exited 0: nominal generics 5 execution/5 rejection, existing struct layout 20/20, existing generic functions 17 execution/10 rejection. This includes legal array recursion and invalid inline recursion hidden behind an array. The outermost nominal-discovery canonical layout scan remains a provisional implementation boundary, not a measured performance claim.

Two additional body-discovered specialization fixtures expose unfinished integration. After correcting the fixtures to format integers into bytes for print, the previous 10 cases still pass, while the default-field fixture fails in lifetime analysis (missing initializer body registration) and the ordinary method fixture fails resolving its unprepared FunctionScope. These crashes are not intended semantic refusals. Default checking currently runs before body-discovered specializations and mutates checker execution context; it must not simply be invoked inline from arbitrary expression checking. Next work is shared complete declaration preparation and correctly scheduled initializer/body analysis, preserving existing scope and ownership rules. No chapter completion is claimed.

### Completing late struct bodies

Defaults now drain from the existing growing struct list between function bodies,
not inside the caller's expression-checking context. Two cursors preserve one visit
per struct/function while allowing either kind of body to discover more instances.
Method call resolution requests the existing context-preserving CheckSignature.
Late functions also receive the same result/receiver validation as early functions;
local helpers preserve the original early validation order.

Semantic checking alone exposed the next boundary: IR walked parsed struct
members, so specialized defaults and methods had no executable bodies. IR now
registers these bodies from canonical concrete struct member scopes before lowering
calls, skipping unbound templates. No parallel specialization/body registry was added.

The first semantic-only run failed with missing initializer IR and undefined method
emission. After concrete IR discovery, job2008's saved report passed 7 execution and
5 rejection cases (owning receipt still to collect). The contract extraction first
failed compilation due to a missing closing brace; that was corrected. Job2014 has
built Release without warnings/errors and passed the same 12 cases, with existing
struct/generic regressions still running at this writing. Logs:
/tmp/ch29-contract-{build,tests,structs,generics}.log. No full Chapter29 acceptance,
Debug/layout matrix, classes, reviewer/student trial, or commit is claimed.

Job2014 subsequently completed with exit 0: Release clean build, all 7 execution
and 5 rejection Chapter29 cases, all 20 Chapter10 struct checks, and Chapter11
17 execution plus 10 rejection checks. Job2008's owning exit-0 receipt was also
collected. These are bounded Release checks, not full-book or Chapter29 acceptance.
Next: emitted ordinary struct-value regressions and late member-contract coverage;
review late generic-method template exclusion before expanding member behavior.

### Additional member-contract checks

The Release Chapter 29 suite passed seven execution and seven rejection cases
(`/tmp/ch29-members-tests-b.log`), including late missing-body (LYC342) and
invalid `self:i32` receiver (LYC304) checks. An initial test incorrectly assumed
all struct methods require a receiver; methods without `self` are permitted.
No compiler change was needed for these two checks.

An exploratory unused method with its own type parameter (`choose<U>`) rejects
at TypeParameters with LYC306. It was not retained as a new acceptance requirement:
independently generic methods are distinct from ordinary methods using the
containing struct's parameter. Their scope/implementation remains unresolved.
The existing ordinary struct-value execution regression is still pending.

### Retained separate-body result regression

Job 2033 completed with exit 1: 34/34 ordinary struct-value executions passed,
but only 41/42 rejection cases passed. `struct-body-result` incorrectly accepted
an implementation whose result type differs from its declaration. The helper
extraction had omitted `ValidateSeparateResult(function)`. Restored that call
inside `ValidateFunctionResult`; no grader expectation was changed. Mechanical
comparison confirms the receiver helper preserves the original body, with only
the two outer-loop exits converted from continue to return. Repair verification
is running as job 2049 (Release build, Chapter 29, full struct-value suite).

### Retained result validation and class preparation

Restoring `ValidateSeparateResult(function)` in the shared result validator
restored the existing `struct-body-result` rejection. Serial Release job 2049
exited 0: Chapter 29 seven executions/seven rejections and the complete ordinary
struct-value suite (34 executions/42 rejections) passed. Receiver-helper
comparison against the starting revision preserved the inner parameter-loop
continue and changed only the two outer-loop continues to helper returns.

Two explicit generic-class baseline fixtures now cover construction/method use
and merged class contributions. Both reject at unsupported TypeParameters with
the pre-class compiler; the prior fourteen cases still pass. Class member
admission was extracted unchanged into DeclareClassMembers; the offline Release
build and whitespace check pass (2070). This is preparation, not implemented
generic classes. No new full-book verification or chapter acceptance is claimed.

Before implementing generic contribution merging, resolve whether corresponding
type parameter names must match across contributions. Recommendation: require
identical names/order, consistent with separate callable headers, instead of
introducing positional alpha-renaming.

### Generic class header agreement and first execution slice

Bill approved identical type-parameter names and order across class contributions.
The specification and planning notes now state this rule. Admission compares
headers before attaching contributions; renamed and reordered headers reject
with existing LYC302 (focused header checks 2115 passed). No positional renaming.

The shared specialization owner now clones every class contribution before
concrete-symbol creation. AttachClassContributions attaches additional cloned
roots after the symbol has attached its primary root, preserving primary-source
identity, private syntax ownership and two-way memberships. Concrete class
identity is published before member resolution; call dispatch consumes explicit
class arguments before selecting its ordinary constructor. Template member
admission is deferred. IR and emission discover canonical concrete classes rather
than only parsed roots. No class-specific specialization cache was added.

Release build and focused suite job2149 exited0: nine execution and nine rejection
cases passed, including explicit constructor/method use, merged contributions,
and header disagreement. Initial semantic-only slice reached C emission but
omitted specialized class records/callables; canonical discovery corrected that.
Several exact-anchor preflights wrote nothing; build errors caught a private-node
access attempt and an invented registration-set identifier. These are not test
passes. The final attachment operation keeps the node list private.

Still required: late concrete-class persistent-handle validation, legal recursion,
shared-handle cleanup/counting, cross-module contribution visibility, argument
arity/missing arguments, broader regression checks, and Chapter29 teaching.
First execution success does not certify those obligations or complete Chapter29.

### Late generic-class storage validation

Extracted the complete ordinary class storage validator into
`ValidateClassStorage`, retaining its early placement after relationship
contributions. A second pass after body discovery validates late concrete generic
classes before lifetime analysis, when recursive fields are complete. The helper
body was mechanically compared with the committed original modulo whitespace;
no countedness, aggregate traversal, or relationship exception changed.

Release build `/tmp/ch29-storage-build-b.log` succeeded with no warnings/errors.
Job 2164 passed 10 execution and 10 rejection cases. Expanded boundary run
`/tmp/ch29-class-boundaries.log` passed 11 execution and 14 rejection cases:
late ordinary-handle storage rejection, counted-child cleanup, legal recursive
nullable counted handles, missing/excess arguments, and mixed generic/nongeneric
headers in both orders. Executions check literal output at native O0 and O2.
The first array-field negative hit the earlier unsupported-field boundary,
not storage safety; replaced it with a direct generic field. Preserved failed
receipt `/tmp/ch29-storage-tests.log`. Initial edit preflight refused without
writes; later helper indentation was corrected.

An accidental run of historical Chapter 12 `object_fields.py` yielded 4/10
executions and 7/9 rejections. These failures exercise its superseded ordinary
handle storage premise: Chapter 13 explicitly replaces this runner with
`object_fields_migration.py`. This is not evidence of a new regression or a
reason to weaken safety. The successor run is pending at this record's creation.

Lifecycle source inspection: specialization destruction destroys the concrete
symbol before cloned roots; symbol destruction removes every contribution via
`RemoveDeclaredSymbol`. This is source evidence, not an instrumented destruction
test. Bare-name class hinting was inspected but not broadened speculatively;
explicit generic constructor calls use authoritative specialization checking.
Chapter 29 remains incomplete, with no commit or acceptance.

Successor verification completed: job 2177 exited 0; the Chapter 13 object-field
migration suite passed 10 executions and 19 rejections, receipt
`/tmp/ch29-object-fields-migrated.log`. Job 2169 as a whole exited 1 because the
obsolete Chapter 12 suite followed the successful 25-case generic run; it is not
a passing combined campaign. Job 2159 exited 1 for the initial misdirected array
negative. Job 2164 exited 0 for the corrected storage fixtures and clean build.

### Class discovery boundaries

Added public execution cases for reversed class contributions, repeated canonical
class specialization through typed parameters, and unused ordinary classes beside
unbound generic templates. Job 2187 exited zero: 14 execution and 14 rejection
cases passed with generated C executed at O0 and O2. Evidence:
`/tmp/ch29-class-discovery.log`. No compiler behavior changed in this slice.
Storage validation traverses resolved types only and does not mutate the class
worklist. Corrected adjacent helper/member documentation placement.
This is focused evidence, not Chapter 29 completion or broad regression proof.

### Generic struct storage contract and terminology

The generalized nominal discovery stack and concrete-declaration local now use
nominal names; the missing-argument diagnostic retains LYC303 and says generic
type rather than generic enum. Job 2203 built Release without warnings/errors and
passed the then-current 14 execution / 14 rejection cases. Logs:
`/tmp/ch29-nominal-names-build.log`, `/tmp/ch29-nominal-names-tests.log`.

Added a generic struct case proving alias writes reach the owner, explicit copy
preserves independent aggregate storage, and a local owner can be returned.
A companion rejection checks that a borrowed generic struct parameter cannot
silently become an owning return. Job 2209 exited zero: all 15 execution and 15
rejection cases passed (`/tmp/ch29-storage-contract.log`). This is focused Release
evidence, not a broad regression result. The planning note now labels its initial
observations as historical and points here for current status.

Delegated a separate frozen-snapshot Debug/Release regression campaign to
`ch29-nominal-regressions`; its result is pending. No benchmark, student trial,
review, acceptance, commit, installation, or push is implied.

## Construction draft and practical walkthrough

Added an explicitly incomplete `book/chapter-29.md`, extending Chapter 11's
existing relationship vocabulary. It teaches identity before completion, late
member contracts, merged contributions, semantic backend discovery, and the
unchanged storage models. No review, student trial, or acceptance is claimed.

Job 2247 executed the published combined struct/class walkthrough with Release:
exact stdout `8;1;1;2;13` plus newline, empty runtime stderr, exit zero, and
disposable-directory cleanup. This author-run check is not Bill's acceptance.
A subsequent documentation preflight refused an incorrect README anchor before
writing; corrected using the literal current paragraph. No commit was made.

## Source-based lifecycle probe packaging correction

The independent Chapter 28 frozen campaign reported 287/288 retained checks;
`ch19/fallible_identity.py` failed before its five assertions because its custom
source-built executable passed raw source `stdlib` to LoadProgram. That directory
omits `ryu`, which Lyric.csproj assembles from `third_party/ryu/src` for production
build/publish. Production loads the packaged library beside its executable.

Corrected this probe in the Chapter 29 worktree to copy the candidate's stdlib
into its disposable workspace and add that candidate's authoritative Ryu sources
when present. Candidate files and all five assertions are unchanged. Historical
candidates without Ryu retain their own library composition. Job 2278 exited zero:
`PASS canonical fallible identities: 5 observations`; log
`/tmp/ch29-fallible-probe-setup.log`. This local Chapter 29 result does not replace
or retroactively pass the frozen Chapter 28 receipt. No broad rerun or timing was
started. The Chapter 29 regression worker keeps its existing snapshot.

## Isolated focused regression receipt

Worker `ch29-nominal-regressions` submitted a terminal audit: Debug and Release each passed nominal generics 30, existing generics 27, layouts 20, struct values 76, and object-field migration 29 (364 total). All 324 inventoried snapshot inputs remained unchanged. Evidence: `/Users/bill/ensemble-edition3-cadence/data/agents/Cadence/children/ch29-nominal-regressions/campaign/results.json` (consolidated prose: `REPORT.md`; invocation ledger: `receipts.json` in that directory). The initial single-string compiler invocation failed setup; corrected separate SDK/DLL arguments passed. Published the successful command shape; shell syntax checked without repeating the campaign. This is not full chapter acceptance.

Chapter 28 worker separately submitted its original frozen campaign: retained 287/288, sole failure the source-library layout of the Chapter 19 identity probe before assertions; other recorded groups passed, numerical 53 each configuration. Parent later corrected the disposable probe setup and observed all five original assertions pass locally; that does not rewrite the frozen campaign receipt. Performance remains unrun.

## Nominal contract and lifecycle inspection

Added explicit nominal-application rules to the specification: ordered canonical arguments, enclosing bindings, unchanged struct/class ownership, finite completed inline layouts, and no new constructor inference or independently generic-method scope. Updated the draft with exact five-suite commands and submitted evidence; shell syntax and whitespace checks passed. Corrected the initially reconstructed evidence path against the worker's actual submission.

Read the specialization constructor and destruction path: failure invokes destruction after owner registration; the concrete declaration detaches all syntax contributions before owned scopes/clones/bindings are destroyed and template/analysis memberships removed. This is source inspection, not exhaustive lifecycle instrumentation. Updated the stale enum-only lookup comment. Checked the possible late class-default seam: existing class admission allows typed fields without initializers; constructor initialization remains its contract. The struct-default worklist does not imply a new class-default feature.

## Public cumulative commands and offline dependency setup

Published the actual cumulative and four retained-runner commands in Chapter 29. `make test` already runs both configurations and the separate Chapter 15 runner; no CHAPTER variable or outer replay loop is needed. The recipe sets `npm_config_offline=true` defensively. Correction after worker verification: `make test` has no grammar prerequisite and does not invoke npm; `grammar-setup` is a separate explicit `npm ci` target. The retained model-syntax checks require an existing Peggy installation. The earlier parent explanation conflated these targets; inspecting the actual dependencies resolved it. Retained receipts require complete and passed, expected counts 23/114/112/39, and every recorded exit zero. Four chapter shell blocks passed `bash -n`; this syntax check did not execute another campaign. Whitespace checks passed.

The isolated retained worker lacked Peggy. Parent inspected the existing main worktree tools/peg/node_modules and manifest (Peggy 5.1.1), authorized copying only that offline tree with version/symlink/hash checks, and left the main tree untouched. Worker setup and terminal campaign audit remain separate evidence; the chapter continues to mark that campaign pending.

## Forward field discovery during initial class admission

Personal source inspection found an initial live `classes` enumeration. Added retained `generic-class-forward-field-discovery`: ordinary Holder has nullable counted Box<i32> field, with no prior function signature forcing specialization. Before repair, job2394 exited1 with Collection was modified at Check.cs937, before execution. This is a real compiler discovery bug, not a legitimate rejection.

Changed only that admission pass to `classes.ToArray()`. Specialization already populates newly discovered concrete members immediately; replaying those through initial admission would duplicate work. Later storage validation still covers all concrete classes. Taught the snapshot/immediate-completion distinction at member construction in Chapter29.

Release job2398 and Debug job2404 each exited0: warning-free builds and all16 execution+15 rejection cases passed. Logs: /tmp/ch29-forward-field-before.log, /tmp/ch29-forward-field-build.log, /tmp/ch29-forward-field-after.log, /tmp/ch29-forward-field-debug-build.log, /tmp/ch29-forward-field-debug.log. Earlier failed edit preflights wrote nothing and ran no build. Existing isolated364-case result and still-running retained worker snapshot precede this repair; neither certifies it. Parent explicitly instructed the worker not to restart or mutate its snapshot.

Bill asked to be notified when Chapter29 is ready for review. Parent provided the current draft path but distinguished readable draft from acceptance-ready chapter; independent reviews and broader terminal verification remain pending. No commit or acceptance claimed.

### Personal lifecycle inspection while retained campaign runs

Read specialization construction, contribution attachment, and full destruction alongside SemanticSymbol.Destroy and SyntaxNode declaration membership operations. Specialization construction registers every cloned root before concrete attachment; constructor failure invokes Destroy. Destroy marks the specialization retired before delegating to the concrete declaration, preventing owner-delegation recursion. SemanticSymbol.Destroy detaches every contribution through RemoveDeclaredSymbol; that operation updates both membership ends. Concrete declaration retirement precedes cloned-node destruction. This is source-review evidence, not a new runtime lifecycle probe or independent review. The retained campaign remains on its pre-forward-field-repair snapshot.

### Integration before long-test completion

Bill authorized bringing all current work back into the main repository without waiting for the long regression campaign, then instructed that no more long tests run today. Integrated 18 project files from the Chapter 29 worktree into `/Users/bill/projects/lyric-next` using shared-base comparisons, pre-write hash checks, and post-write byte verification. The untracked planning note was compared explicitly; its newer status and agreed header policy were retained. Main-only Chapter 28 notes and scratch files were preserved. `git diff --check` passed. No commit, push, installation, or build accompanied integration. The main repository is now the active working location. Broad verification and independent reviews remain unfinished; the worker was instructed to cancel and preserve partial evidence for a later night run. Integration is not a claim of completed acceptance.

### Human acceptance

Bill said, “Chapter and walkthrough LGTM.” Human acceptance of the Chapter 29 text and walkthrough is recorded; do not request repetition. This does not convert the interrupted broad campaign into a pass or claim that independent reviews occurred. No more long tests today remains in force. Integration is in the main worktree; no commit, push, or installation has occurred.

### Publication-form text and commit authorization

Bill authorized a scoped local commit after accepting the chapter and walkthrough, and requested that pending-check commentary not appear in the published chapter. Removed author campaign/status commentary from the chapter while retaining student commands and pass criteria; verification limits remain in this development record and the commit message. No tests were launched for this publication edit. No push or external publication was requested.
