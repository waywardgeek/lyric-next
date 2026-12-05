# Chapter 26 development — compiler clarity

## Authorization and baseline

Bill authorized autonomous personal behavior-preserving cleanup and a fix-it Chapter 26, then explicitly requested a saved goal with reminders. Goal configured in Cadence agent data and enabled. No commit, push, installation, language change or student trial is authorized. Chapter 25 baseline is local commit c22a3fd; tracked tree was clean at start. Preserve unrelated ch23-spin.ZK4sj9/, foo and foo.ly.

## Initial source map

`compiler/Semantics/Check.cs` has 10,687 lines. Most checking lives inside `Compilation.Check` as local functions with captured invocation state. `CheckBorrows` builds and solves a per-function lifetime graph, taking interprocedural summaries and a diagnostic mode. Its paths distinguish symbol-rooted public summaries from syntax-rooted temporary storage; cleanup holders are separate from storage identity. Graph construction maps reference occurrences, live selected slots, saved values, cleanup holders and control-flow edges. These are temporary analysis data, not persistent ownership-model parents.

The graph currently stores tuple nodes with integer Operation values. A local vocabulary comment covers 0–21, while source availability uses 22–24. First bounded slice: replace the complete numbered vocabulary with a documented enum in Common and mechanically preserve construction/dispatch behavior. Inspect every producer and consumer before replacement; do not assume the comment is complete. Larger extraction must first map captured state and functions; arbitrary file splitting or copied context/service bags are not acceptable.

## Evidence and limits

Read authoring agreements and initial checker/semantic declarations. Broad initial output clipped; no complete source audit claimed. No implementation changes, tests, reviewers or new reconstruction yet. Next: map all operation producers/consumers, introduce named operations, build offline and run focused lifetime/ownership checks. Full retained checks belong at the final refactor boundary.

## Named lifetime operations — first verified slice

Added declaration-only `compiler/Common/LifetimeOperation.cs` with 25 explicitly
numbered, documented analysis operations. `CheckBorrows` now uses that type in
its graph tuple, event helpers, dispatch comparisons and conditional producers.
The incomplete 0–21 legend was replaced with a pointer to the complete vocabulary;
22–24 explicitly name source availability checking, consumption and reset.
No runtime instruction, persistent owner, graph payload or algorithm changed.

Verification: numeric-normalizing every valid enum reference and its type back
to integers, excluding comment-only lines, reproduced the complete committed
`CheckBorrows` executable text exactly. Fresh Release build job 8081 passed with
zero warnings/errors; whitespace check passed. Focused job 8082 terminal exit 0:
15 borrow-safety refusals, 15 parameter executions, 16 global-transfer refusals,
6 return refusals, 2 cleanup refusals and 12 transfer executions. Logs:
`/tmp/ch26-named-operations-build-b.log` and
`/tmp/ch26-named-operations-focused.log`. No new Debug/full-layout/cumulative claim.

Failed attempts retained: initial edit preflights guessed a void signature and
collection shape, then encountered repeated replacement anchors; they wrote
nothing. The first landed transformation was reversibly equivalent but replaced
numeric prefixes (2 within 22), producing invalid enum names. Build 8078 failed.
The correction's first preflight interpreted the comment filename as a member;
that wrote nothing. Corrected membership validation strips comments first and
compares normalized executable text against HEAD before writing; build 8081
then passed. Lesson: reversibility alone cannot certify token substitution;
require token validity, normalized-code comparison and compilation.

Capture mapping remains preliminary. Outer checker state includes declaration
admission, signature/specialization recursion, statement initialization and
loop/generator context. A lexical occurrence scan suggests the lifetime routine
captures little outer state, chiefly analysis, but the helper-name regex also
matched statements and is NOT a verified dependency inventory. Next map actual
helper declarations/captures before extracting lifetime construction/solving.
No source changes beyond this enum slice, no live jobs/children at this boundary,
no commit and no review yet.

## Lifetime extraction — explicit dependency boundary

A disposable SDK/Roslyn semantic inspection compiled the existing source with zero
errors and resolved every identifier in `CheckBorrows`. Its only captured variable
was `analysis`; its five outer local-function dependencies were `AggregateStorage`,
`Fail`, `GeneratorBody`, `NativeStorageIndex`, and `Text`. The earlier regex scan was
not sufficient evidence. Inspection artifacts live outside the project under
`/tmp/ch26-capture-map`; they are development probes, not retained graders.

Extracted `CheckBorrows` to `Semantics/LifetimeChecking.cs`, passing the same
`SemanticAnalysis` explicitly at both callers (summary convergence and diagnosis).
Its existing summary dictionaries, callbacks, and diagnose flag remain unchanged.
The five stateless shared helpers moved to `Semantics/CheckingFacts.cs`; all six
partial contracts are declared in `Common/CheckingOperations.cs`. No new persistent
state, owner, context object, service bag, or copied summary was introduced. The
lifetime operation's existing comment moved with its implementation.

The first extraction preflight refused invented caller/signature details before
writing. The corrected extraction derived its complete signature from parsed source.
Its first build failed because the new type sections incorrectly used public rather
than internal accessibility and omitted explicit framework imports. Those scaffolding
errors were fixed. The next build exposed C# definite-assignment errors through the
local `Unsupported` function: after `Fail` became a partial member, the compiler no
longer inferred its throwing body transitively. `Unsupported` now ends with an
explicit unreachable throw after `Fail`, matching the existing pattern used by
`GeneratorBody`. This does not add a successful execution path or alter diagnostics.
Release build job 8104 passed with zero warnings/errors; log:
`/tmp/ch26-extraction-build-c.log`. Failed build logs are retained alongside it.

All six extracted function bodies were compared against parser-captured original
text with indentation normalized and matched. This is source preservation evidence,
not full behavioral equivalence. Focused job 8105 is running against the frozen
Release build; log `/tmp/ch26-extraction-focused.log`. Its result must be collected
before reporting a pass. Debug, full retained checks, public structural regression,
construction/solver decomposition, Chapter26 teaching, and the one code/text reviews
remain pending. No reconstruction, commit, installation, or publication authorized.

Job 8105 subsequently completed with exit 0: the six focused graders and final
whitespace check passed. Saved summaries cover borrow safety 15, parameters 15,
global refusals 16, return refusals 6, cleanup refusals 2, and transfer executions 12.
No live jobs remain. The main checker is now 7,261 lines; lifetime implementation
3,388 and shared helper implementation 53. These counts describe extraction, not
proof that total complexity fell. Next map graph-building versus solving captures,
review extraction seams and comments, and establish public structural evidence
before another substantial refactor. Broad combined read 8107 clipped and is not
a complete seam or Common-contract review.

## Solver scope and shared contracts

The disposable Roslyn probe was adapted to inspect the extracted method. With zero
compilation errors, its solver-region data-flow analysis reported 35 inputs and
nine external local helpers. A separate static solver with that parameter list, or
a service bag carrying those values, would obscure rather than simplify the graph.
Instead, graph construction now ends explicitly with `return SolveGraph()`; that
local function owns the worklist and per-node analysis arrays. Its 834-line body
was compared unchanged after indentation normalization. This is a phase/scope
improvement, not a claim that the lifetime algorithm has become small or that its
graph tables are independent. There is no new persistent state or runtime owner.

Probe setup initially forwarded `--nologo` as a directory argument to `dotnet run`
and failed before analysis. Corrected invocation passed the root after `--`.
Solver extraction build 8117 passed; focused campaign 8118 exited 0: the same six
borrow/parameter/transfer/cleanup graders as the prior extraction, Release/default
layout. Logs: `/tmp/ch26-solver-build.log`, `/tmp/ch26-solver-focused.log`.

Shared lifetime contract now explains summary-table identity, summary convergence,
and diagnostic mode, with a readable parameter list. Existing helper XML comments
were preserved. Import cleanup initially removed required System.Numerics from
lifetime analysis (BigInteger.Zero index handling); failed build retained in
`/tmp/ch26-contract-build.log`, import restored, fresh warning-free build in
`/tmp/ch26-contract-build-b.log`. First documentation preflight had stopped without
writes on an incorrect comment anchor. No fresh behavior campaign was needed for
comment/layout/import-only changes after the passing solver campaign; broader
Debug/cumulative checks, public structural grader, manuscript and reviews remain
pending. No commit or student trial.

## Interprocedural lifetime phase extraction

The remaining checker was mapped with a disposable SDK/Roslyn probe: 73 direct
local functions, compilation with zero errors. Large expression routines retain
real declaration/initialization context; they were not scattered into arbitrary
files or given a context/service bag. No new public source-map utility or
name-matching structural gate was added: the authoring policy permits equivalent
implementations, and source text matching would not prove behavioral preservation.

The contiguous summary phase after body/layout checking has only `analysis` and
`bodies` as data-flow inputs and no outer local-function dependencies. Its 190
lines now implement `Compilation.CheckLifetimeEffects` in
`Semantics/LifetimeEffects.cs`, declared in Common. It still creates all summary
tables locally, computes finalizer/link effects, converges the same per-function
summaries, then performs final diagnostic passes in the same order. `Check` retains
semantic failure handling, analysis rollback, and diagnostic publication. The
entire extracted block was compared equal after indentation normalization.

Preflights refused incorrect declaration/class anchors before writes. Roslyn's
UTF-16 span offsets are converted explicitly when slicing Python text; the
observed declaration mismatch was an incorrect `var` assumption, not established
encoding corruption. One failed edit was followed by a build because its shell
lacked fail-fast: that successful build checked the previous source only. The
corrected fail-fast extraction/build is job 8143, warning-free Release,
`/tmp/ch26-effects-build-b.log`. The original failed build wrapper is retained as
8141, not counted as extraction verification.

Focused job 8145 is pending at this entry: six lifetime/transfer graders plus
Chapter13 relationships, log `/tmp/ch26-effects-focused.log`. No Debug/full
cumulative or final review claim follows from the extraction or Release build.

Job 8145 subsequently completed with exit 0: all seven invoked graders passed,
including the relationship execution/refusal suite. This is focused Release,
default-layout evidence; the full final campaign remains pending.

## Chapter draft and executed walkthrough

Seam cleanup moved the block-reachability comment above CheckBlock, removed an
unused import, and aligned the lifetime signature layout. Job8155 Release build
and whitespace check passed; no algorithm edits. Drafted chapter-26.md around
actual dependencies and phase contracts, with no private-name structural gate.
Public retained suite is `layouts`, not checkpoint shorthand `supplemental`.

First walkthrough job8166 failed with LYC305: the draft incorrectly used an i32
main. Corrected to unit main and assertions. Job8168 ran the exact corrected shell
block against a disposable Release output copy: exit0, exact success line, empty
stderr, temporary cleanup. This is not human acceptance. Documentation job8169
saved chapter status but refused a guessed numbered index anchor; no note append
ran. Corrected using the actual bullet entry.

Cumulative make job8157 remains live, log /tmp/ch26-cumulative-final.log. No
cumulative success inferred from progress. Executable inputs unchanged during
drafting. Chapter25 matrix and four retained suites still require final serial
execution. Exactly one code review and one text review remain unused. No student
or commit authority.

### Final-campaign preparation while cumulative verification continues

Cumulative job 8157 remains active; no final success is inferred from inner-command `exit_code: 0` log lines. Its outer terminal receipt is required before another build campaign starts.

Prepared but did not launch `/tmp/ch26-matrix-integrity.py` and `/tmp/ch26-retained-integrity.py`. The former runs the extracted Chapter 25 matrix and compares source hashes (build outputs intentionally excluded). The latter runs focused, later, layouts, and model-syntax serially, comparing source plus Debug/Release DLL hashes and auditing each public results.json completion/pass/check exit/log record. Both require fresh evidence directories and retain failures; both passed syntax-only checks. These preparations are not test results.

Corrected a recovery-note interface error: the public retained runner takes `--output`, not `--results`. The Chapter 26 manuscript links to the correct public commands and contained no incorrect flag. The wrapper's receipt fields were checked against the actual runner source before use.

### Final regression boundary verified

Outer cumulative job 8157 completed with exit 0; `/tmp/ch26-cumulative-final.log` records the Chapters 1–15 Debug/Release campaign. Job 8193 ran the extracted Chapter 25 matrix through the source-integrity wrapper: exit 0 and identical source hashes, receipt `/tmp/ch26-matrix-final-evidence/receipt.json`. Job 8194 ran all four retained suites: focused 23, later 114, layouts 112, model-syntax 39, all exit 0. Every public receipt was complete/passed, every recorded check exit was zero, and every command log existed. Source and both primary DLL hashes remained identical; `/tmp/ch26-retained-final-evidence/receipt.json` plus before/after manifests preserve this boundary. Job 8195 independently read both summary receipts and checked working-tree whitespace. No compiler edits occurred during these campaigns. Code/text reviews remain pending; no reconstruction, human acceptance, commit or installation is claimed.

### Review and implementation closeout

The single code reviewer `ch26-code-review-a` returned no required corrections after inspecting the baseline diff, extracted implementations/contracts, teaching and saved verification evidence. It distinguished source review from independently rerunning tests. The single text reviewer `ch26-text-review-a` found no substantive construction-teaching correction and identified stale pending-review wording; that wording and the book index are now updated. Both reviewers submitted and were shut down. No implementation or grader changes followed the final regression campaigns, and no repeat review was requested.

Lesson: safe extraction preserves shared object identity, ordering and failure boundaries, not merely function text. Moving the throwing helper also required explicit unreachable control flow for C# definite-assignment analysis; it did not change the diagnostic contract. The large expression checker remains intentionally coupled rather than arbitrarily divided.

Authorized implementation, teaching, automated verification and agent-run walkthrough are complete. Human acceptance and local commit remain pending. No reconstruction trial, push, installation or restart was performed or authorized. Earlier construction chapters still require absorption before a future whole-book reconstruction. Unrelated scratch is preserved.

### Expanded scope: large handwritten compiler operations

Bill authorized continuing the overall simplification in this chapter after reviewing the remaining large files. The 1,000-line threshold triggers inspection, not an arbitrary split target. Scope includes Check, LifetimeChecking, emission, lowering, parser and IR validation. Preserve behavior and authoritative state; do not invent service bags to hide captured dependencies. Initial-slice campaigns/reviews above remain valid for their revision only. Additional review decisions require discussion; no new reviewer, student or commit authority is inferred. Unicode data stays; separate documentation now explains NFC motivation and visual-confusable limitations.

## Expanded simplification: validation and function lowering

Separated the existing `IrProgram.ValidateStructure` implementation into
`IR/StructuralValidation.cs`; typed opcode validation remains in `Validation.cs`.
Declarations, graph ownership and validation order did not change. Exact moved-body
and remaining-tail checks preceded a warning-free Release build. Job 41 completed
with IR 21/21, ownership 92/92 and C-emission 33/33, plus whitespace checks.

The fresh dependency map corrected the checkpoint's stale helper names: current
hint processing uses `DiscoverHints`, `PreviewType`, and `ReadType`. The immediate
capture list is insufficient: the latter reaches layout readiness and generic
specialization. No hint extraction was made and no context bag introduced.

Extracted the existing `LowerFunction` operation into `IR/FunctionLowering.cs`,
with declarations in `Common/LoweringOperations.cs`. The diagnostic operation is
now the stateless `UnsupportedLowering`; its diagnostic and throwing body remain
unchanged. Program assembly and partial-program failure cleanup stay in `LowerIr`.
Function scheduling and temporary ownership remain invocation-local, with no new
persistent state or callbacks. Moved bodies were compared against original text
modulo indentation, declaration modifiers and the diagnostic-helper rename.
Job 53 built Release successfully; job 54 completed IR 21/21, ownership 92/92,
C-emission 33/33 and Chapter 25 transfers 12/12. Whitespace passed. Logs are
`/tmp/ch26-function-lowering-build.log` and `/tmp/ch26-function-{ir,ownership,c_emission,transfers}.log`.
These are focused Release/default checks, not final expanded-scope verification.

Emitter inspection found substantial shared ordering and inventory dependencies.
Its native-name encoder is already cohesive and nested within its naming operation;
moving that alone would add navigation rather than clarify ownership. Layout and
helper generation still need dependency/order inspection before any extraction.
The earlier map is a navigation aid, not proof of a safe transitive boundary.

Bill is independently examining floating-point efficiency with another agent for
the next chapter. Preserve its new probes/test files; coordinate overlapping core
edits rather than treating their appearance as corruption or including them in
this behavior-preserving refactor. No additional reviewers or student authorized.

## Expanded scope: emitter discovery phase and teaching

Inspected aggregate layout discovery, naming, inline-dependency ordering, and
emission in `Emission/Compilation.cs`. Discovery follows arrays and native pointers
and includes unused foreign signature roots; definition ordering follows inline
aggregate components. Those are different obligations. Kept the same per-emission
inventories and exact traversal order, extracting a local
`DiscoverAggregateLayouts` phase called at the start of `AggregateLayouts`.
No new state object, Common contract, layout policy, or generated-name scheme.
The edit compared the discovery body and remaining emission tail exactly.

Job 72: Release build, zero warnings/errors, and whitespace check passed.
Job 74: terminal exit 0; Chapter 9 C emission 33/33, Chapter 20 native POD
header/nested by-value round trip in four layouts, and struct-pointer execution
and rejection cases passed. Logs: `/tmp/ch26-layout-{c-emission,foreign-struct,struct-pointer}.log`.
These are focused Release checks, not the final cumulative evidence.

Extended Chapter 26 with the structural-validation, function-lowering, and local
emitter-phase construction rationale. Explicitly scoped the earlier final campaign
and reviews to the first checker slice. Immediate helper captures alone were not
sufficient evidence for type-hint extraction: type reading reaches layout readiness
and generic specialization. Native name encoding and parser traversal were not
split merely to reduce line counts. Generated Unicode data remains unchanged;
separate documentation explains its retained contract.

Final expanded cumulative campaign started as job 86, evidence directory
`/tmp/ch26-expanded-cumulative-yjyjunh9`. It records before/after hashes of existing
compiler/library/grader inputs and runs `make test` serially. At this entry it is
RUNNING, not passed. Chapter 25 matrix and retained 288-command campaign remain
pending. Parallel floating-point efficiency probes belong to the next chapter and
are not modified or added to Chapter 26 acceptance by this work.


### Expanded-scope cumulative verification

The final expanded-source cumulative campaign completed: `make test` with the
explicit .NET 10 SDK ran Chapters 1–15 in Debug and Release, terminal exit zero.
The wrapper compared all 225 frozen source/grader/build inputs before and after;
none changed. Receipt and full log: `/tmp/ch26-expanded-cumulative-yjyjunh9/`
(`result.json`, `make-test.log`). Newly appearing parallel investigation files
were deliberately not added to the frozen set. The Chapter 25 matrix and retained
288-command campaign are still pending at this checkpoint. This result is not
new review coverage or human acceptance.

### Expanded-scope matrix and retained-run setup

The published Chapter 25 matrix completed with exit zero in
`/Users/bill/ensemble-edition3-cadence/tmp/ch26-expanded-matrix-0y02kg_q/`.
Its `result.json` reports `passed: true` and `inputs_unchanged: true`;
`matrix.log` retains both clean configuration builds, eight layout/configuration
transfer-execution groups, and allocation checks at C O0/O2. The staged shell
recipe was the published README block with only candidate and SDK paths supplied.
DLLs were deliberately excluded from this stage's integrity comparison because
the recipe rebuilds them; compiler, library, and existing grader inputs were frozen.

The first retained-suite wrapper omitted the required `--dotnet` argument.
The runner refused setup before executing tests, and the wrapper subsequently
failed when no receipt existed. This is a staging failure, not a compiler test
failure. The corrected wrapper supplies the SDK explicitly and hashes the actual
case-sensitive `Lyric.dll` paths. All four `--plan` invocations passed before a
fresh run began in
`/Users/bill/ensemble-edition3-cadence/tmp/ch26-expanded-retained-r0umt5ss/`.
The failed setup remains in `ch26-expanded-retained-zky5q8rt/` alongside it.
Lesson: reading the runner interface must be followed by validating the staged
invocation against that interface. The corrected campaign is still running;
its focused receipt now confirms all 23 commands passed. Remaining suites and
final source/DLL integrity are not yet certified.

### Expanded-scope final verification completed

The corrected retained campaign completed successfully in
`/Users/bill/ensemble-edition3-cadence/tmp/ch26-expanded-retained-r0umt5ss/`.
The final `result.json` reports `passed: true`, `inputs_unchanged: true`, and
zero exit codes for all four suites. A separate saved-receipt audit confirmed
`complete` and `passed`, exact counts 23/114/112/39, zero exits for every command,
and existence of every referenced log. `before.json` and `after.json` match for
all 227 inputs, including Debug and Release `Lyric.dll`. An initial extra audit
looked in guessed `*-results` directories and failed without running tests;
the corrected audit used the actual `<suite>/results.json` paths and passed.

Together with the cumulative and published-matrix receipts above, this completes
the expanded implementation's planned regression verification. Chapter and index
status now distinguish completed expanded verification from the first slice's
reviews and executed walkthrough. The Agent queue is awaiting human acceptance;
reminders remain off. No new independent review, student reconstruction, human
acceptance, commit, push, installation, or floating-point efficiency claim is
made. Parallel next-chapter probes were not edited or adopted as acceptance tests.

### Human acceptance and commit authorization

Bill accepted Chapter 26, both chapter text and walkthrough, and then explicitly
requested a local commit. This accepts the expanded scope without claiming new
independent reviews or reconstruction. The commit excludes unrelated scratch and
parallel floating-point work; no push or installation is authorized.
