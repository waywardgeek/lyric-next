# Chapter 16 starting scope: ordinary generators

Bill approved removing the `safe` generator feature on 2026-11-29. This
supersedes earlier plans for an explicit current-item-destruction permission.

A saved successor can be destroyed by a cascade. A current-item-only permission
is not the deletion-tolerant traversal contract we want. If we return to that
feature, it must account for arbitrary deletion of traversal elements, including
cascades; no replacement syntax, cursor mechanism, or implementation is adopted
here. For now the feature is removed, not renamed.

Representation-specific destructor fragments already provide teardown without
application iterators. A linked-list fragment reacquires first after destruction;
it does not retain a successor across callbacks. This implementation remains
unchanged. Ordinary generators must still preserve memory safety, lifetime
obligations across suspension, and cleanup on exhaustion or early exit.

## Removal

- PEG and recursive-descent parser no longer admit `safe func`.
- `safe` remains an ordinary identifier; final functions and ordinary generator
  syntax remain recognized.
- Current specification, grammar review, roadmap, introduction and README remove
  the modifier and RemovableCollection/iter_removable capability promises.
- Earlier dated development records remain historical, superseded by this note.
- No generator runtime, destructor, ownership or lifetime-checking code changed.

## Verification

Both Debug and Release built cleanly. Each passed 159 Chapter 3 recognition
cases, 70 syntax-tree cases, 7 parser-boundary cases, and 16 Chapter 15 recognition
cases. PEG/handwritten agreement passed all 159 revised Chapter 3 fixtures,
50 base fixtures, and 16 Chapter 15 fixtures. Two new negatives require rejection
of the removed modifier on a generator and an interface requirement. Existing
identifier tests continue to allow fields named safe. The generic generator tree
fixture now verifies the ordinary, unmodified function tree.

During editing, a heading-based deletion also removed the ordinary Collection
section; diff inspection caught it and the section was restored before completion.
Two verification invocations used incorrect runner arguments (missing positional
PEG fixture; --cases instead of --fixtures). Corrected invocations passed; those
initial harness failures are not compiler failures or successful receipts.

This is focused parser verification, not a full cumulative runtime campaign or
Chapter 16 implementation/acceptance. No commit, installation or push is implied.

## Direct expansion decision

Bill requires direct inlining as part of Chapter 16, not a deferred backend
optimization. No iterator object, resume dispatch, consumer callback, or next-call
abstraction is introduced. Correctness, generated C, and equivalent hand-written
loop comparisons must establish the behavior and performance evidence separately.
Closures are not a prerequisite.

Bill agreed to reject recursive expansion cycles between concrete generator
instances, including mutual recursion. Ordinary recursive helper functions remain
allowed. He reports Rune has the same direct-inlinable generator restriction;
that is background experience, not a fresh Rune implementation audit.

The first public retained slice in graders/ch16/generators.py establishes normal
execution and consumer continue/break/return. These are independent behavior
contracts, not yet a complete Chapter 16 suite or an implemented generator.

## Expansion investigation and additional baseline

Added three public fixtures to `graders/ch16/generators.py`: argument evaluation
once left-to-right (`AB01E`), producer/caller lexical isolation despite identical
local spelling (`C0C1`), and producer-local return (`E7PD`). Together with the
initial four cases these are seven intended contracts, not working generators.
The added slice against the unchanged Debug compiler terminated with exit 1:
all three parsed and rejected `gen` with LYC306 `TypePrefix`; 0/3 execution cases
passed and no generated program executed. Receipt:
`/tmp/ch16-new-baseline.log`. This repeated the small slice to retain an explicit
receipt; it adds no independent coverage.

Source inspection: scopes strongly own symbols, while lexical parents are weak
relationships. The checker completes signatures and then processes a growing
function-body queue before lifetime analysis. Generic specialization clones
syntax anchors without copying facts or symbols, and owns derived syntax and
scopes with explicit retirement. That is a lifecycle precedent, not permission
to represent generator expansion as a fake specialization.

Design direction, not implemented: each consumption needs fresh producer binding
identities under the producer's lexical environment, with the consumer retaining
caller bindings. Preserve separate return and loop-control targets and expose the
combined execution to lifetime analysis before lowering. Hygienic expansion is
fresh semantic binding, not textual renaming. Existing IR Yield is a structured
region-result operation, not implemented source-generator support.

## Structured-exit prerequisite verified

Added result-free IR `Scope` and targeted `Leave`, reusing the existing reciprocal transfer relationship. A scope has a single body region; a leave must target an enclosing scope. Execution validation keeps inner definitions private and requires every normal or targeted exit to preserve inherited pending ownership transfers. C emission uses a direct block and exit label, not a runtime frame, callback, or artificial loop.

Campaign 135 completed with exit 0: the independent public scope probe passed 14 exact model observations and six emitted-C executions (three behaviors at O0/O2). Fresh Debug and Release builds each passed Chapter 5's 80, Chapter 6's 250, and Chapter 7's 112 retained checks. This is focused shared-control-flow regression evidence, not cumulative chapter acceptance. Later comment/adapter-indentation cleanup does not add behavioral evidence. Source generator admission remains unimplemented; seven generator fixtures are failing baselines.

The probe exposed a missing emitter admission-list entry, corrected before this campaign. Earlier adapter failures were setup errors, including guessed compiler APIs and failure to explicitly destroy obsolete condition nodes: removing weak tree edges does not destroy arena nodes. The invalid pending-Move probe passes structural/operation validation and is rejected specifically by execution validation; invalid IR is never emitted or executed.


### Per-consumption semantic owner (lifecycle prerequisite)

Added `GeneratorExpansion` in Common/Semantics. Analysis and the parsed consumption
site own it; the selected producer records dependent uses. Each expansion owns
fresh derived syntax, a hidden declaration when attached by checking, and its
checked scopes. Source locations remain on cloned anchors, not copied facts or
symbols. Ordinary lookup excludes the hidden declaration. Published syntax is
fixed. Destruction clears IR, marks the owner retired before cascading, retires
declaration/scopes/syntax, then detaches every parent. Producer retirement retires
its uses; expansion retirement never destroys the producer. Nested consumption
and derived-owner syntax are distinct roles. No source-generator admission yet.

Public `expansion_model.py` checks 37 raw lifecycle observations using a source-
compiled adapter and Python expectations. Two unused generic bodies supply parsed
For sites; they are not checked as generator consumption or executed. The test
covers identity isolation, lexical lookup, scope ownership, duplicate-site refusal,
sealed syntax and destruction through seven endpoints. Probe setup initially used
guessed APIs/constructor order, then omitted the result arrow: these were harness
failures before lifecycle tests, corrected against actual declarations. Diagnostics
now print code/message/location instead of the Diagnostic object's type name.

Campaign 205 completed exit 0, `/tmp/ch16-expansion-campaign.log`: fresh Debug and
Release builds each with zero warnings/errors; each 17 generic execution and 10
specific rejection cases, plus 37 retained canonical-union/IR model observations.
New expansion model passed 37 observations; scope IR probe passed 14 observations
and six emitted-C executions. This is focused shared-ownership regression evidence,
not cumulative chapter acceptance, generator execution, or performance evidence.
The earlier scope probe's misleading condition-retirement comment was corrected:
the probe explicitly destroys obsolete condition subtrees, not the old loop alone.

Next: recognize generator signatures without making gen a runtime value type;
admit direct For calls only; check fresh producer symbols in their original lexical
environment and the consumer body in its caller environment; expose the combined
execution to borrow analysis and lower the two tested scope/leave boundaries.
Generic binding setup and separate implementation bodies require explicit handling.

### Derived yielded-type query

Added `SemanticSymbol.GeneratorYieldSyntax()` as a declaration-derived query,
not a mutable generator flag or runtime generator type. It returns the actual
payload syntax beneath a `gen` result prefix; ordinary and `ref` results return
null. Source signature admission and body scheduling remain unchanged.
Debug build passed. The expansion model probe now checks four additional raw
observations (ordinary/gen/ref classification and the actual written type),
with Python retaining the expected-result authority. The run saved in
`/tmp/ch16-yield-query.log` passed; these uninstantiated template fixtures do not
establish generator execution. Two edit-anchor refusals made no writes before
the final checked edit. The next integration is signature/call admission and
per-consumption semantic checking before lifetime analysis.


### Ordinary-call boundary before specialization

Added a loop-only rejection before free-function specialization and at shared
ordinary argument checking (the latter also covers method paths). This avoids
checking inferred arguments or the yielded signature before refusing an ordinary
generator call. The source of truth remains GeneratorYieldSyntax, not a stored
runtime type or flag. Signature admission and direct For expansion remain closed.

The new public compile-only call_admission.py baseline failed all three intended
cases: explicit/inferred calls reached unsupported gen typing; an invalid argument
was checked first. The grader was corrected to include the compiler's byte-offset
suffix, then all three exact-message cases passed in Debug and Release. Retained
generics passed 17 executions and 10 specified rejections in each configuration
(campaign 249, exit 0). Debug and Release builds succeeded; whitespace passed.
Logs: /tmp/ch16-call-admission-baseline.log, /tmp/ch16-call-admission-Release.log,
/tmp/ch16-call-generics-Debug.log, /tmp/ch16-call-generics-Release.log.
This is focused boundary evidence, not working generators or cumulative acceptance.

## First executable scalar expansion (verification campaign pending)

The checker now recognizes a top-level inline-body generator's scalar yielded
contract without making it an ordinary callable value. Direct nongeneric `for`
consumption creates the existing per-site expansion owner and a fresh checked
producer declaration. Scalar value arguments are checked/evaluated once in caller
order and stored in that instance's parameters. A single immutable name receives
the scalar yield; consumer syntax retains caller lookup and function-return meaning.
The original generator is excluded from ordinary body scheduling and C function
registration. Unsupported generic/method/reference/aggregate/indexed shapes remain
closed in this first slice; this is not completed Chapter 16.

Both checking and borrow analysis traverse the producer and consumer together.
Producer-local return exits generation. Consumer continue leaves a one-shot scope
at yield, then executes the producer's post-yield work. Consumer break leaves the
outer generation scope; consumer return uses ordinary caller return cleanup.
Nested ordinary loops keep their own targets. The separate managed-link effect
walk also visits the checked expanded body. Single syntactic yield and active
producer recursion-cycle rejection are checked before expansion executes.

The first Debug behavior receipt `/tmp/ch16-scalar-behavior.log` passed all seven
original examples at C O0/O2. Expanded receipt `/tmp/ch16-scalar-expanded.log`
passed 14 execution cases and 10 specified rejections. One positive case contains
checked-but-uncalled lifetime helpers, so it proves admission rather than runtime
lifetime behavior. The invalid lifetime programs were never executed. Added
contracts include nested producers/loops, exactly-once producer/consumer finalizers
on exhaustion/continue/break/return, yield count/type, recursion, producer return,
zero-yield initialization, repeated immutable writes, and consumer destruction
invalidating a producer borrow needed after yield.

A real bug found during source review and retained as a negative: replacing the
caller loop stack at yield omitted enclosing-loop immutable-write checks. The
compile-only baseline `/tmp/ch16-outer-loop-baseline.log` wrongly accepted the
program. The fix pushes the consumer's target on the suspended caller stack,
while keeping producer loops separate. Transfer targeting and enclosing write
analysis are distinct requirements.

Test-construction corrections: the first expanded grader had malformed Python
string literals and ran no tests; those were repaired before execution. The
last-use lifetime control initially still used producer/consumer objects after
conservative class invalidation. The final control destroys the producer before
yield and constructs the consumer object afterward. The uninitialized-local
negative's expected code was corrected to actual established LYC307. None of
these setup failures was counted as the intended compiler rejection.

Generated C `/tmp/ch16-nested.c` was read through the full caller: inner/outer
producers are expanded into main with scope labels, not emitted as functions or
runtime frames. That printing fixture does allocate strings; it is not evidence
of allocation-free application execution. Public `inline_codegen.py` separately
checks an allocation-free numerical caller: one source function, inline loop,
only checked arithmetic calls/macros, and no producer/callback/frame/allocation.
Its Debug receipt `/tmp/ch16-inline-codegen.log` passed structural checks and the
numerical case at O0/O2. Its first fixture incorrectly returned i32 from main;
corrected to unit with a checked arithmetic failure path for an incorrect sum.
No performance timing or general zero-overhead measurement is established.

Serial campaign 315 is pending: full existing make test, then all four emitter
modes in Debug/Release for generator behavior and inline-codegen checks, ordinary
call restriction, expansion lifecycle, and scope IR probes. Compiler, graders,
and assemblies are frozen through the terminal receipt. No commit, installation,
review, reconstruction, or human acceptance is claimed.

### Next bounded storage increment (planned during campaign 315)

No storage gate has been widened yet. Read-only inspection during the scalar campaign established that IR `Add` already registers owned `Local` holders centrally; generator lowering must not duplicate that registration. The borrow graph does not yet register cloned parameters as local handle storage, which must change before handle admission. Existing `NewObjects` observations use contained classes and conservative invalidation, not a newly proposed exact object-alias registry.

Plan: admit value class-handle parameters and copied handle yields, register expansion parameters as local copies in the producer cleanup frame, and reuse the existing copied-pattern registration for yielded bindings. Do not classify expanded parameters as caller formals: they are local execution storage, not new external inputs to the caller's effect summary. Preserve distinct ordinary nonowning and counted owning semantics. Test a newly constructed counted argument without a surviving setup owner, cleanup on exhaustion/break/return, and ordinary-handle consumer destruction before versus after the producer's last use. This is a plan, not implemented or verified handle support. Explicit reference yields, generic producers, indexed consumption, deletion tolerance, and performance comparisons remain separate unfinished work.

### Verified scalar milestone: campaigns 315 and 343

Campaign 315 completed `make test` successfully, including Debug and Release Chapter 15 totals of 197 execution cases, 168 specified rejections, 37 model/IR observations, and 16 syntax cases each. The serial campaign then passed Chapter 16 default Debug and SoA behavior before stopping with exit 1: the new structural grader placed mode flags before `--emit-c`. That was a harness invocation error, not a compiler/codegen failure. Corrected the grader to the existing harness order: command, `--emit-c`, mode flags, source. Compiler inputs were not changed.

Continuation 343 completed with exit 0. Combined saved receipts establish Chapter 16 14/14 positive and 10/10 negative cases in default, SoA, runtime-debug, and both modes for Debug and Release, emitted C at O0/O2. One positive remains checked-but-uncalled lifetime evidence. The repaired structural grader and its numeric execution passed all eight combinations. Call-admission checks passed 3/3 in both configurations; lifecycle probe reported 41 observations; scope IR probe reported 14 observations and six C executions. These are focused Chapter 16 all-mode checks, not all retained chapters in all modes. No timing/performance comparison, handle traversal, review, reconstruction, or human acceptance is implied.

Receipt-summary assertion initially expected the wrong lifecycle text (`41/41` rather than `41 lifecycle observations`), and a trailing whitespace command masked that script failure. Corrected the format check and reran fail-fast (346): exact lifecycle/scope receipts read back and whitespace clean. No verification jobs remain live at this milestone.

### Nonnullable class-handle increment (verification in progress)

Extended the scalar value predicate to nominal class handles, preserving the
existing integer/boolean rules. Nullable, aggregate, and explicit-reference
parameter/yield storage remains gated. The generated IR already registered owned
locals centrally in `Add`; adding a second ownership registration would have
been wrong. No such duplicate was added.

The missing lifetime step was expanded parameter entry. `BuildBlock` now accepts
an expansion-entry context and registers each parameter after creating the
producer cleanup frame. Arguments are evaluated left to right, used and moved
through existing helpers; cloned parameters receive local storage, cleanup
holders, and the existing contained-class object observations. They are not
registered as caller formals. The old argument-only walk in the `For` handler
was removed so expressions are visited once.

Focused Debug default evidence: 20 execution cases and 12 specified rejections
passed, with emitted C tested at O0/O2. Counted arguments are constructed inline
without a separate setup owner; cases observe finalization on exhaustion,
continue, break, and caller return. A checked-but-uncalled ordinary-handle pair
proves the distinction between producer use before versus after consumer
invalidation. The rejection is LYC330 (object handle), not LYC326 (interior
borrow). A maintained DoublyLinkedList traversal runs; deleting its yielded child
is rejected before the producer's subsequent next-link read. No deletion-tolerant
iterator or saved-successor loophole was introduced.

Setup mistakes were corrected before treating tests as evidence: the first
counted fixtures used invalid finalizer syntax; the constructor was valid and my
initial diagnosis was not. Use `value class` and `final func finish(self)`.
The relationship fixture comes from the public `LIST` constant in Chapter 13,
not the guessed name LIST_HEAD. Atomic edit-anchor refusals changed no files;
a subsequent build caught guessed type API names, corrected to `type.Class` and
`SymbolKind.Class` before execution. These failures are not compiler rejections
of valid handle programs.

Campaign 382 is frozen and running: both builds, all eight generator/codegen
configurations, ordinary-call restrictions, retained cross-call lifetime checks,
and retained generic checks. Its terminal receipt is still pending. No runtime
benchmark, review, reconstruction, or chapter acceptance is claimed.

Handle increment terminal receipt: campaign 382 exited 0; summary 386 asserted
20/20 execution and 12/12 rejection cases in all eight configuration/mode pairs.
Every numerical codegen check passed (one emitted source function, inline loop,
no producer call/frame/allocation), plus its O0/O2 runtime check. Debug and
Release each passed 3/3 ordinary-call restrictions, 18/18 retained cross-call
safety checks, and 17/17 generic executions with 10/10 specified rejections.
Whitespace validation passed. Compiler/graders/assemblies were frozen through
terminal completion. This is focused verification after the earlier scalar
cumulative receipt, not another full retained cumulative campaign. No jobs remain.

### Generic producer increment

Direct explicit and inferred generic calls now select the existing concrete
specialization before expansion-cycle checking. Each consumption still owns its
own `GeneratorExpansion`, declaration, parameter symbols, and local scopes. Its
fresh function scope receives type symbols from the selected specialization's
ordered canonical bindings; it does not share runtime parameter storage or become
a second specialization-cache entry. Inferred argument types are reused for
completed-signature validation, avoiding duplicate expression checking.

Parameter signature lookup formerly selected the local function scope only for
specializations and multiclass members. The first implementation therefore built
but rejected generic consumption with `Unknown type 'T'`. Expansion declarations
now use their own scope too. Generic discovery depth follows the expansion's
selected producer, while the existing active-concrete-producer cycle check and
1024 expansion-depth bound remain in force. No lowering or emitter change was
needed for this increment.

Observed Debug default evidence: 24 execution fixtures and 14 specified
rejections pass at C O0/O2, including explicit/inferred argument-once cases,
nested generic producers, counted temporary cleanup on break, and direct/mutual
concrete recursion rejection. Two earlier lifetime positive controls remain
checked-but-uncalled helpers, not runtime lifetime demonstrations. Cross-mode
Debug/Release verification completed with exit zero: all eight modes passed 24/14
at C O0/O2, with 3/3 call-admission and retained generics 17/10 in each configuration.
All eight direct-C structural checks also passed after adding generic consumption
to the allocation-free numeric fixture; each executed at O0/O2. Saved numerical
receipts were asserted. This is not a new cumulative receipt, timing benchmark,
review, reconstruction, or human acceptance.

## Direct-expansion comparison: numeric and maintained ordinary list
Executed `compare_expansion.py --scale 100 --samples 7` with the Release compiler, separately for AoS and explicit `--soa`. Both complete runs exited zero. Each paired source printed exactly `OK` at C O0/O2, including the separate instrumented executions. Seven warmed whole-process samples include setup and teardown; no timing threshold is a grader.

### AOS
- numeric: identical executed counters: {'malloc_realloc_calls': 1, 'source_function_entries': 1}.
  - -O0: generator median 0.831032s; handwritten 0.814718s; ratio 1.020.
  - -O2: generator median 0.050964s; handwritten 0.051543s; ratio 0.989.
- list: identical executed counters: {'malloc_realloc_calls': 24, 'source_function_entries': 4003}.
  - -O0: generator median 0.670107s; handwritten 0.653275s; ratio 1.026.
  - -O2: generator median 0.070304s; handwritten 0.070136s; ratio 1.002.
- Retained source, C, executables, raw samples, Clang version: `/tmp/ch16-expansion-comparison-aos-100/report.json` and adjacent files (local disposable artifacts, not repository fixtures).

### SOA
- numeric: identical executed counters: {'malloc_realloc_calls': 1, 'source_function_entries': 1}.
  - -O0: generator median 0.854610s; handwritten 0.820194s; ratio 1.042.
  - -O2: generator median 0.051480s; handwritten 0.051537s; ratio 0.999.
- list: identical executed counters: {'malloc_realloc_calls': 54, 'source_function_entries': 4003}.
  - -O0: generator median 0.599401s; handwritten 0.722101s; ratio 0.830.
  - -O2: generator median 0.161224s; handwritten 0.161174s; ratio 1.000.
- Retained source, C, executables, raw samples, Clang version: `/tmp/ch16-expansion-comparison-soa-100/report.json` and adjacent files (local disposable artifacts, not repository fixtures).

The generated list caller contains the traversal loop, consumer field read and sum,
then producer next-link read and backedge directly. No per-element producer call
is introduced. The ordinary list has no counted retain/release helpers; this is
not evidence about counted traversal ownership traffic. Dynamic source entries
include constructors/destructors, and malloc/realloc counts include runtime setup.
The numerical test similarly retains no source producer function or per-item call.

Observed optimized timing is near equal, while O0 differences vary in direction.
This is not a universal speed claim, nor a compiler-workload benchmark. Small
initial millisecond runs were inadequate for timing conclusions; scale 100 reduces
startup dominance. The first directory named soa-1 accidentally lacked --soa and
is AoS only; later explicit SoA reports supersede it. An atomic scale-edit anchor
refused before writing; the shell initially lacked fail-fast and tried an unsupported
option afterward. No result came from that failed command. Corrected fail-fast run
completed both layouts. Instrumentation changes copied C only, never production
compiler or timed binaries. Equal call counts do not prove equality of every machine
instruction or counted ownership operation.

### Counted traversal comparison

Extended `compare_expansion.py` with the same maintained-list traversal using
`value class Child` and `refs` membership. Handwritten and expanded consumers both
copy their yielded child; construction, next traversal, checksum and teardown are
identical. Separate copied-C instrumentation counts actual increment/decrement
operations after guards, excluding empty-holder releases and initialization/final
hold restoration. No compiler production code changed.

Both layouts passed source checks and checksum execution at C O0/O2. Reports:
`/tmp/ch16-counted-compare-aos/report.json` and
`/tmp/ch16-counted-compare-soa/report.json`, scale 1, three timing samples.
Each variant: 4,003 source-function entries; 3,001,000 retains; 3,002,000 releases.
Allocation calls match within each pair: AoS 24, SoA 64. The release excess
corresponds to initial ownership of the 1,000 children. These short timings are
smoke observations, not a speed claim. Counted expansion adds no measured
ownership operations relative to this equivalent copied-binding loop; necessary
ownership remains. Earlier scale-100 numeric/ordinary traversal timing evidence
is unchanged. No representative compiler workload has been measured.

### Post-generic cumulative receipt and nullable copied values

The post-generic cumulative `make test` completed with exit code 0. Its log is
`/tmp/ch16-post-generic-cumulative.log`; the target covers retained checks through
Chapter 15 in Debug and Release. This receipt predates nullable admission below.
It is not Chapter 16 review, reconstruction, or human acceptance.

Nullable admission initially rejected all five new positive cases and the
invalidation negative at the scalar/class-handle gate. The production change is
limited to `GeneratorValue`: unwrap a nullable type solely for admission and
require its underlying type to be a nominal class handle. Existing full types
continue through checking, parameter stores, yield copies, lifetime registration,
and cleanup. Null owns no reference; a present counted copy owns one. No separate
generator ownership implementation was added. Aggregates and explicit references
remain gated.

Debug default now passes 31 execution cases and 15 specified rejections at C
-O0/-O2. New cases cover absent/present counted values, break, caller return,
repeated continue, inferred generic nullable values, ordinary nullable handles,
and a compile-only invalidation rejection. The counted fixtures avoid an extra
setup owner. A failed exact edit anchor refused before any production write;
reading the actual predicate corrected the edit. Campaign 511 completed with exit code 0: fresh Debug/Release builds; all eight
layout/runtime-debug combinations each passed 31 executions and 15 rejections
at C -O0/-O2, plus the direct-C numeric check. Both configurations passed call
admission, retained cross-call safety, and ordinary generic regressions. Saved
numerical receipts were checked. The input freeze is lifted. This focused run
is not another cumulative run or Chapter 16 acceptance.

## Scalar-array copy slice

Generator value admission now includes arrays whose elements are integers or
Boolean values. Nested arrays, counted-element arrays, tuples, structs, and
reference yields remain gated. The existing full-type parameter/yield stores
and lifetime registration are unchanged: generator boundaries use ordinary
independent value copies, not a separate ownership protocol.

The new copy-independence case observes the consumer binding, a modified mutable
consumer copy, producer state after yield, a saved consumer copy after producer
mutation, and the caller's original array. Additional cases exercise generic
`[T]` selection, consumer break, and caller return. The first baseline reached
the intended admission rejection. After admission, the copy case produced the
correct CPSA bytes but its fixture mistakenly expected Python text; correcting
the expected value to bytes fixed the grader, not the compiler. Refused edit
anchors changed no source.

The completed serial campaign exited 0. Debug and Release each pass all four
layout/runtime-debug modes: 35 execution cases and 15 specified rejections per
mode, with C O0/O2. Both configurations also pass 18/18 retained cross-call safety
checks. All eight behavior totals and both safety totals were verified from saved
logs in /tmp/ch16-arrays-*.log. No executable inputs changed during the campaign. These tests establish observed
copy/control behavior, not leak freedom or sanitizer coverage. The earlier
cumulative receipt predates nullable and scalar-array admission.

### Counted-element arrays: focused verification complete

Generator values now admit rank-one arrays of nonnullable counted class handles,
in addition to scalar arrays. The gate checks nominal `Element.Class.IsCountedClass()`;
ordinary handles, nullable elements, and nested aggregates remain excluded.
Parameter/yield stores, array copying, element ownership, and lifetime machinery
are unchanged. Array contents own their counted references; scalar participant
borrowing never propagates into arrays.

Temporary-only `[Token()]` fixtures check exhaustion (`CPFE`), break (`CFE`),
caller return (`CF`), repeated continue (`CPCPFE`), and generic consumption
(`CPFE`). No setup owner can mask missing element retention. Checked-but-uncalled
ordinary-node controls distinguish last use before yield from use after consumer
destruction (`LYC330`); these do not execute invalid code or prove every destructor
cascade. The first four fixtures reached the intended admission rejection before
the gate changed. An exact-anchor refusal changed nothing; a subsequent mistaken
SemanticType method call failed the build, corrected to the actual class-symbol
query before execution. Debug controls passed; all-mode campaign pending.
No sanitizer, leak-freedom, or new cumulative claim accompanies this increment.

Counted-array campaign completed with exit 0: fresh Debug/Release builds;
all eight configuration/layout/runtime-debug combinations each passed 41 execution
cases and 16 specified rejections (C at O0/O2). Both configurations passed all
18 retained cross-call safety checks. Saved numerical receipts independently
asserted. Inputs stayed frozen through the terminal receipt. This is focused
verification, not a new cumulative run, direct-C audit, benchmark, or leak proof.

### Copied tuple generator values

Tuple admission recursively requires every component to satisfy the existing
`GeneratorValue` rule. This composes supported scalars, handles, arrays, and tuples;
it does not admit structs, explicit references, ordinary-handle arrays, or other
unsupported component forms. Ownership and lifetime lowering remain unchanged.
Public fixtures cover scalar components, independent scalar-array copies inside a
tuple, and a temporary counted component released exactly once on consumer break.
All three first failed at the intended admission gate. Debug then passed 44 execution
cases and 16 specified rejections at C O0/O2. Cross-mode verification subsequently completed; see the receipt below.
Repeated exact-anchor refusals changed no files; the correction was to read the
actual predicate and use its declared ComponentCount/ComponentAt API. The stale
parameter diagnostic was generalized to supported copied value types.
These focused cases do not establish leak freedom or a fresh cumulative result.

Verified tuple receipt: fresh Debug and Release builds, all eight combinations of
configuration and default/SoA/runtime-debug/both modes, each 44 execution cases and
16 specified rejections at C O0/O2. Retained cross-call safety passed 18/18 in each
configuration. The serial campaign terminated with exit code 0; saved numerical
receipts were independently asserted. This is focused evidence, not a new full
cumulative run, leak audit, or tuple performance measurement.

## Explicit array iteration: syntax and admission boundary

At this historical syntax checkpoint, array iteration was not executable. The public
`array_iteration.py` baseline initially contained four positive cases: copied
string elements, borrowed string slots, borrowed scalar slots, and evaluation of
a computed iterable once. All four failed the old admission/parser boundary;
none executed. The fixture now also specifies continue/break, caller return,
empty arrays, and compile-only backing-storage invalidation. These additions
remain unverified implementation contracts.

Both parsers now recognize explicit `for ref` while preserving the existing For
child order. The For node's optional source text records `ref`. Debug syntax
checks passed 71 tree cases and 161 recognition/PEG cases. The initial recognition
attempt failed because new fixture entries used `name` instead of required `id`;
that test-data error was corrected before the passing run.

General reference-yielding user generators remain deferred. The generator checker
now rejects explicit reference consumption instead of silently copying the yield.
Debug build and generator regressions passed 44 executions and 17 rejections.
The first guard incorrectly assumed a stored Token field and failed compilation;
the next attempted unguarded Text lookup threw on textless ordinary For nodes.
The final guard uses the declared TextOffset >= 0 contract before reading text.
These failures were corrected, not counted as semantic rejection evidence.

The array implementation must coordinate semantic loop binding/assignment rules,
lifetime events, and neutral IR lowering before admission opens. Existing
ObserveArray selects storage without a deep copy and evaluates computed arrays
once. Existing AcquireDerived propagates invalidation history; reconstructing a
path is not an acquired borrow and must not revive stale storage. Copies use the
existing typed ownership operations; explicit aliases do not acquire ownership.

### Array traversal contract approved

Inspection of the array-loop implementation paths found that the specification
explicitly leaves resize/reorder traversal semantics unsettled (ordinary array
iteration section and open reference-safety contracts). Explicit `for ref`
syntax and copied versus borrowed element bindings are agreed, but they do not
alone determine the traversal's own lifetime or extent.

Bill approved the following contract before implementation: evaluate/select the
iterable once, traverse its original storage over the initial length, and do not
deep-copy the entire source array. Plain bindings copy each selected element;
explicit reference bindings alias the actual slot under existing writability
rules. In-place element writes/reordering affect later observations. Reject
replacement, shrink, or growth that invalidates storage still needed by the
traversal or an element alias. Preserve last-use reasoning, including exits;
this is not a blanket lexical prohibition on array mutation. A live-length
append-visiting loop and an implicit deep snapshot are different semantics,
not interchangeable implementation choices.

No array semantic admission or executable array lowering has been added at this
checkpoint. Existing seven positive and one compile-only negative array fixtures
remain feature contracts, not passing execution evidence. No active test jobs or
input freeze.


### First executable array slice

The checker creates a real body-local copied or reference element symbol and
preserves potentially-empty-loop assignment rules. The lifetime graph selects the
iterable once and acquires its backing target once; every loop header uses that
same target. Reacquiring at the backedge would incorrectly revive invalidated
storage. Body-local cleanup and the outer computed-iterable lifetime are separate.
Lowering uses existing Scope/Leave and While operations: consumer continue leaves
the body scope, then increments the index; break leaves the traversal scope.
Computed arrays remain owning values. Existing storage is selected without copying.
ArrayLength now accepts non-copying storage observations like ArrayCapacity; its
array operand and u64 result checks remain. Ordinary source length lowering is
unchanged. The first lowering attempt incorrectly borrowed computed values and
used the old value-only length contract; IR validation rejected all seven positives.

Debug/default focused verification subsequently passed 14 execution cases and
3 specified lifetime rejections, with emitted C at O0/O2. Tests cover string copy
independence, explicit writable slots, nested reference loops, once-only computed
iteration, empty arrays, later-element writes, continue/break/return, and counted
temporary finalization on each exit. Growth before a later iteration is rejected
both directly and through a helper, even with copied bindings; growth followed by
break is allowed when no old element is used afterward. An initial helper fixture
used incorrect reference-parameter syntax and was corrected before this receipt.
The serial cross-mode campaign completed successfully: all eight Debug/Release ×
default/SoA/runtime-debug/both modes passed 14/3, each with C O0/O2. Both
configurations also passed default generator 44/17 and cross-call safety 18/18.
Saved numerical totals were asserted after terminal success. These tests are not
leak or performance proofs,
and no new cumulative regression, review, reconstruction, or acceptance is claimed.

### Array binding boundaries and direct-copy inspection

The expanded array behavior grader passes 14 execution cases and 9 specified
rejections in Debug and Release, each in default, SoA, runtime-debug, and combined
modes. The emitted programs run at C `-O0` and `-O2`. The six added rejections
cover immutable reference sources, computed reference sources, immutable copied
bindings, zero-iteration definite assignment, repeated immutable writes, and
writes repeated by an enclosing loop. No production change was needed.

The new `graders/ch16/array_codegen.py` compares copied and reference iteration
over nested scalar arrays. It requires two direct loops in the sole source
function, no source-function calls, exactly one depth-one row copy in the copied
case, and no array copies in the reference case. Both sums are executed by the
ordinary public harness. All eight Debug/Release layout/runtime-debug combinations passed, with two
structural checks and two execution cases per combination. Saved totals were
asserted after terminal success. This is structural and behavioral evidence, not
performance measurement or a general copy-elision proof.

During inspection, an empty out-of-range source selection was incorrectly
explained as CLI path output. The CLI actually emitted C on stdout. Reading the
actual source-function location corrected the explanation; no compiler change
was made for that inspection mistake.

### Object-owned array lifetime audit

Field-iteration tests exposed a real IR lowering defect: wrapping every non-value
selected descriptor in Borrow rejected logical object-field places. Local-array
tests had not exercised that category. The correction removes the redundant
conversion; ArrayLength and SelectIndex already accept the original value, fixed
address, or logical place. A logical place must not unnecessarily pin a descriptor
in movable class storage. No Borrow validator relaxation or emitter bypass was
introduced.

Debug/default now passes 17 execution cases and 12 specified rejections at C
O0/O2. Field writes, receiver evaluation once, and destroy-then-break execute;
owner destruction directly or through a helper and field replacement before a
backedge are compile-only LYC326 rejections. The invalid sources remain uncalled.
All-mode field/codegen verification completed successfully: each of eight modes
passed 17 executions/12 rejections plus two structural/runtime fixtures. Both
configurations passed generator 44/17 and cross-call safety 18/18. No cumulative, benchmark, or chapter-acceptance claim follows.

### Traversal versus element last-use depth

Source audit found the array backing acquisition used absolute depth one. An
indexed-source test demonstrated accidental admission of `rows[0].push(...)`
across iteration; the invalid function was uncalled. The correction derives
backing at `paths[descriptor].Depth + 1`, preserving the selected nesting.

A separate test ending with break exposed a second error: the reference element
alias used absolute depth zero. Both local and indexed element references were
incorrectly accepted after growth when a subsequent break removed the backedge.
The first test attempt omitted a function declaration separator and failed
parsing; only corrected tests established accidental admission. The fix derives
the element at `paths[arrayTarget].Depth`, preserving the backing slot's identity.

Lesson: a traversal backedge can conceal defective element-reference tracking.
Test last use inside a body followed by break independently from next-iteration
use. Grow/destroy then break remain allowed when no old reference is used again.
Debug/default now passes 18 executions and 15 specified rejections at C O0/O2.
The new eight-mode and cumulative campaign is pending with source inputs frozen.

### Why retain built-in array iteration?

Bill asked whether the integration complexity justified keeping this feature,
or whether users should simply iterate integer indices and reference elements
manually. We chose to retain the narrow feature, not because work was already
invested, but because it removes recurring index, bound, advancement, and
continue-handling code. Explicit reference iteration is particularly useful for
arrays of strings: it visits actual byte-array slots without implicit deep copies.
This consistency matters especially for future coding agents, while readable
construction remains a requirement.

The implementation must remain an ordinary directly lowered loop, not an iterator
framework. Manual indexing remains useful and is not semantically interchangeable:
it can deliberately select fresh elements after mutations, whereas this fixed-range
loop retains its original traversal dependency. The two lifetime defects found
during development are evidence of integration cost, not justification for hiding
that cost or weakening the guarantees. Tests must separately establish protection
of the next iteration and protection of the current reference's last use.

Bill reaffirmed development-driven specifications: learn from construction, then
preserve the earned behavior and reasons. The final chapter should teach these
obligations at the point where traversal and element aliases are constructed,
rather than reproduce this chronological failure log.

## Completed array depth-fix regression campaign

The serial frozen-input campaign completed with exit code 0. All eight
Debug/Release × AoS/SoA × normal/runtime-debug combinations passed 18 array
execution cases, 15 specified rejections, and both array structural/runtime
fixtures at C O0/O2. Default generator 44/17 and cross-call safety 18/18 passed
in both compiler configurations. The retained `make test` suite through
Chapter 15 also completed in both configurations; its final enum totals were
197 executions, 168 specified rejections, and 37 canonical-union/IR observations
each. Saved receipt totals were independently asserted after terminal completion.
The cumulative log is `/tmp/ch16-arrays-cumulative.log`; focused receipts use
`/tmp/ch16-array-depth-`. No active campaign or input freeze remains.

After verification, a comment was added beside the array consumer scope:
the outer traversal scope owns a computed iterable; the inner scope cleans
the current binding before continue reaches index advancement. Break exits
the traversal, and return uses caller cleanup. This post-verification edit
changes no executable code. The grader README now presents the current array
contract and commands together instead of requiring readers to reconstruct
them from dated milestones. Historical failures remain in these notes.

This establishes regressions, not chapter completion: construction teaching,
model diagrams, complete exercise/walkthrough integration, and the separately
authorized review/reconstruction/acceptance stages remain distinct. No new
array timing or general leak-freedom claim follows from these checks.

## Construction chapter drafted after the array milestone

Added `book/chapter-16.md`, its book-index link, and `book/figures/ch16-expansions.{dot,svg}` with `ch16-relationships.md`. The teaching starts with actual compiler model roles, then explains concrete producer selection versus per-consumption identities, one-shot control boundaries, cleanup, combined lifetime checking, and the separate built-in array path. The two array-depth failures are integrated at their construction points rather than only listed as history. Exercises identify current supported boundaries, source responsibilities, retained public graders, and cumulative versus Chapter 16 commands.

The six new expansion edges were checked for unique DOT IDs and one inventory entry each. The rendered PNG was visually inspected at its generated reading size: labels were legible and open ownership heads remained hollow. Chapter-relative links resolve. This is not a rendered-book placement/print review or an audit of every historical diagram.

Extracted the exact Take it for a Spin shell block from the chapter and ran it with the installed SDK and C SDK. It completed successfully and printed `ZbZd`; the script removed its disposable directory. This is an agent-executed walkthrough, not Bill's acceptance. No network, installation, or service action was involved.

Corrected one stale parameter rejection message in `CheckGeneratorFor`: it now says the parameter type or reference mode is unsupported instead of claiming only scalars/nonnullable handles are allowed. Admission and executable algorithms did not change. Serial focused verification completed with exit 0: clean Debug/Release builds; each configuration 44/44 generator executions, 17/17 specified rejections, and 3/3 ordinary-call admission checks. The chapter's model commands passed 14 scope observations plus six emitted-C executions, and 41 expansion lifecycle observations. Receipts: `/tmp/ch16-teaching-{Debug|Release}-{build|generators|calls}.log`, `/tmp/ch16-teaching-scope.log`, `/tmp/ch16-teaching-expansion.log`. The preceding full array/cumulative campaign remains separately recorded; this shorter run did not repeat it. Inputs were frozen through terminal completion, then released.

No active jobs remain. The chapter is still a draft: rendered-book placement, consolidated code review then text review, fresh reconstruction, and human acceptance remain outstanding. Reviews/student launch/commit/push/install have not been authorized or performed. Preserve unrelated dirty and scratch work. The next authority boundary is reviewer launch, not automatic chapter completion.

## Authorized consolidated code review and print inspection

Bill authorized the code review followed by the chapter review. Two attempts to launch `codebook-code-reviewer` as a primary skill were refused without creating a worker; loading the skill did not change primary eligibility. The ordinary child `ch16-code-review-worker` then activated the review and coding instructions successfully and performed the single review. Its durable submission reports no required corrections. The worker was shut down after submission; no re-review or replacement code reviewer was requested.

The author checked suspicious specifics rather than adopting the report wholesale. Common/GeneratorExpansion.cs has no enclosing/nested-expansion collection or publication-state field: nested uses are owned by cloned For sites, and teardown reaches them through existing syntax relationships. Destroy invalidates IR, marks retirement, destroys declaration/scopes/nodes, then detaches producer/site/analysis. The reviewer names several helper operations inaccurately; actual AddSyntaxNode/AddScope/AddDeclaration and their removals remain authoritative. Call admission is exactly three compile-only rejection cases, not three executions plus three rejections. These report inaccuracies limit its supporting narrative; preserve its no-required-corrections judgment as attributed review, not independent verification of those invented details. No source changes were justified by this review and no further compiler campaign was needed.

Separately rendered the book using the existing local print tools and `BOOK_OUTPUT_DIR=/tmp/ch16-review-print make book-pdf`. Terminal exit 0; log `/tmp/ch16-review-print.log`; 228 interior pages, pipeline link/page-label checks passed. Inspected Chapter16's first two pages, physical interior pages218–219. The figure and full model guide fit on the opening page; labels and open heads remain readable, and the Introduction begins cleanly on the next page. The initial locator incorrectly required Introduction on the opening page and found none; correcting the locator established the actual layout. No production/source rewrite, installation, publication, or live-browser interaction. PDF files remain disposable outputs outside the repository.

Next is the one authorized consolidated chapter review. No student reconstruction or commit authority has been granted.


## Consolidated text review and restart recovery

Bill reported a server hang and restarted Ensemble while the text review was
pending. Chapter-writing and coding were reloaded. The same reviewer retained
its work but was idle without submission; it resumed the original assignment,
submitted one consolidated report, and was shut down. No second review occurred.

The required finding was stale present-tense restrictions in historical grader
README milestones. Added a current supported-subset/counts summary and qualified
superseded restrictions and receipts. Clarified the chapter's prepared-workspace
prerequisite. No compiler, grader, fixture, or acceptance contract changed. The
optional additional pseudocode was not necessary to resolve the finding.

Two prose-edit attempts stopped at mismatched chapter anchors after README writes;
the first shell masked failure with trailing successful commands. Read exact lines,
completed the changes with fail-fast execution, and checked status/whitespace.
No compiler tests were rerun for prose-only changes.

Lesson: appending a newer receipt does not retire an older present-tense claim.
Historical evidence must not make readers reconstruct today's contract from the
chronology of experiments. Fresh reconstruction and human acceptance remain pending.

## Fresh Chapter 16 reconstruction launched

Bill authorized the fresh reconstruction after both consolidated reviews completed.
Student `ch16-student-1` is confined to its own workspace. Its read-only bundle is
`/Users/bill/ensemble-edition3-cadence/data/agents/Cadence/trial-inputs/ch16-student-1`:
accepted Chapter 15 compiler/Make/PEG prerequisite at commit
`0a03937a82da69a2208b901f7d3af62176d8d126`, current public teaching/spec/grammar and
graders, and installed public PEG dependencies. The export excludes current
compiler source, assemblies, private development notes and Git history. All 378
exported files were SHA256-verified after launch; manifest retained in the bundle.
TRIAL.md hash is aae97d8624de6d0feb1311b1de69e092b36e6a62f41a729e4e20eca37229b206.

An initial launch with individual toolchain alias paths was refused by the
inherited boundary before admission. Retrying with the established prior-trial
system/toolchain roots succeeded. No access to the reference checkout was granted.
The student must build its own parser changes from public grammar, own all candidate
edits, leave graders read-only, run cumulative and Chapter 16 checks, and report
assistance and evidence limits. No student reviewers or further chapter work are
authorized. Launch is not successful reconstruction; completion remains pending.

Student setup clarification: the first baseline stopped before source-reader tests
because public Unicode fixtures had been omitted from the export. Chapter 1/2
graders resolve those from their public-tree root. Exported the complete accepted
Unicode directory and extended the manifest, preserving all previous hashes. This
is an orchestrator packaging failure, not a student/compiler failure; student was
told to rerun the blocked baseline. Lesson: grader isolation includes external
public fixture dependencies, not only files below graders/.

Student clarification: current Chapter 3 tree fixtures include Chapter 16 for-ref
syntax, so the accepted prerequisite predictably fails that new fixture. Explained
that the compiler parser is handwritten and PEG agreement is independent, not a
compiler parser regeneration step. Integrated the clarification beside the chapter's
parser source map and updated its exported public copy/hash. No fixture or expected
result changed. Student owns parser implementation and subsequent reruns.
