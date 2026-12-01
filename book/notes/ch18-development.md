# Chapter 18 — Globals, Default Values, and Program Lifetime

## Status and purpose

Bill chose this as a standalone chapter immediately after Chapter 17's modules
and packages. These notes record the adopted contract, implementation milestones,
and their bounded verification receipts below. The chapter is not complete or
human-accepted. Chapter 17 does not depend on this increment. Later roadmap
numbering remains provisional.

The chapter asks when allocated storage contains a valid language value and who
controls application initialization and teardown. Globals fit naturally after
modules, but their storage, ownership and cross-call effects deserve a separate
working increment and explanation. Removing initializer expressions removes
hidden startup execution; it does not remove lifetime-analysis work.

## Adopted contracts

Globals must not have initializer expressions. This is a permanent language
rule, not a bootstrap limitation or a feature deferred for later addition.
Application initialization uses explicit calls rather than declaration-time
execution. Globals require a valid default initial value; object globals must
be nullable and start null. Startup establishes inert semantic defaults, not
arbitrary user code. Runtime-debug retains its existing nonzero null sentinel;
its default stores need not be raw zero bytes.

Bill's maintainability rationale is that literal tables often evolve into real
objects needing construction, validation, and relationships. Ordinary explicit
initialization functions accommodate that evolution without a separate static
initialization system. An inert default is a valid value, not a guarantee that
application initialization has occurred.

Public globals are permitted across modules, including an explicitly initialized
program-wide logger. Globals provide one authoritative binding, not copied
per-module state. Apply Chapter 17's ordinary declaration access rules: declaring
module availability through the caller's own module or a direct import,
same-package privacy, and pub plus qualification or a file-local alias for
cross-package access. Transitive loading and aliases alone grant no access.
Public visibility does not waive ownership, replacement cleanup, or borrow safety.
Admitted defaults are semantic zero, Boolean false, nullable null, and empty
arrays, with recursive aggregate construction. Named tagged enums are defaultable
only when ordinal zero names a variant whose payload is recursively defaultable.
Anonymous unions and nonnullable object references have no default value, and thus
cannot themselves be global types. Anonymous-union canonical identity remains an
unordered set; no deterministic tag sorting is needed for default initialization.
Tuples require defaultable components; structs require defaultable stored fields
and no storage-borrow fields. Explicit field-initializer expressions do not run
for inert defaults. Ordinary explicit construction retains its existing rules.

Arrays have an empty default even when their element type is non-defaultable, so
an array of anonymous unions or nonnullable objects may be a global. Reserve only
allocates capacity; it does not create live elements. To grow an array of
non-defaultable elements, the user must push explicitly initialized values rather
than request default growth through resize. Shrinking remains valid. Newly exposed
defaultable elements must receive their semantic defaults, including reused
storage. Fresh calloc storage may avoid stores where its bytes already represent
the correct value; old contents must not reappear.
Physically zeroed nonnullable slots are not valid initialized Lyric values and
must not be observable before explicit initialization. These rules do not make
unassigned locals or unfinished constructor fields readable.

Users perform application initialization through explicit calls in their desired
order. Global assignment during execution remains supported for admitted global
types; it is global declaration with a non-defaultable type that is prohibited.

Do not add backing-storage teardown, automatic destruction of remaining objects,
or release of global values at process exit. Users may explicitly destroy an application root to obtain
cascade destruction and finalizer effects. The current compiler root is named
Compilation. Backing-storage disposal is not logical object destruction and must
not invoke user finalizers. Normal local cleanup and normal copy/drop on assignment
remain required; a global's exemption from exit cleanup is not an exemption from
ownership or lifetime safety during execution.

Implementation must cover parser/PEG, shared global declaration identities,
checking/default admission, named IR storage, code emission, and cross-call
lifetime/effect analysis. In particular, helpers replacing global arrays or
invalidating objects reached through globals must not leave accepted stale borrows.
No implementation or grading success is claimed by these decisions.

## Important distinctions and reasons

- Default initialization is not definite assignment. Physically cleared locals
  and unfinished constructor fields are not thereby readable.
- A struct field's explicit construction-default expression is not a type's
  inert semantic default. Existing defaults can execute expressions during explicit
  construction. Do not invoke them at startup or silently change constructor
  requirements to admit a global.
- Semantic defaults and cleanup-empty holders differ: an invalid enum tag is
  cleanup-safe but not a source default. Debug null uses its established sentinel.
  Fresh calloc bytes can avoid stores only where they already denote the required
  value; reserve still publishes no elements or allocation-performance guarantee.
- Anonymous union identity already canonicalizes flattened, deduplicated sets.
  The current layout retains first canonical construction order; rejecting default
  construction means no sorting or stable tag order is needed for this chapter.
  Explicitly initialized unions remain supported. Do not ban a union merely
  because it appears in an inactive variant of a defaultable named enum.
- Global holders are long-lived, not lifetime-safety exemptions. Replacing an
  owned global value must perform normal copy/move/drop behavior even though
  process exit does not release it. No automatic exit finalizer sweep is added.
- Explicit root destruction provides application-selected cleanup and ordering.
  Remaining counted objects held by globals can survive to process termination.
  Backing-storage teardown must not masquerade as object destruction or invoke
  user finalizers. External-resource cleanup remains the application's duty.

## Starting evidence and implementation work

Inspection during planning found SyntaxKind.Global already parsed, with an
initializer required, but semantic global support is absent (Bill observed
LYC306 Unsupported semantic construct: Global). The current defaultability query
rejects named enums and anonymous unions alike. Enabling selected named-enum
zero defaults is therefore an actual contract change, not existing behavior.
The current emitted main calls the Lyric entry point and returns; no implicit
object destruction sweep was observed. Reinspect these paths after Chapter 17,
rather than assuming today's file offsets or implementation are unchanged.

Use Chapter 17's declaration identities, module availability and package privacy
for globals; do not invent a parallel global registry or resolve names in the
backend. Common owns shared declarations and relationships. Implement named
storage and its operations through the existing semantic/IR architecture.
Account for aliases and transitive helper effects in lifetime analysis, including
replacement of global arrays and destruction of objects reachable from globals.
Default initialization and ordinary in-program cleanup must cover both supported
storage layouts; no new exit teardown is required.

## Bounded demonstration and independent graders

Build a small multi-module program with zero-default globals, explicit application
initialization, an application root, helper-driven mutations and arrays. Show both
explicit root destruction and deliberate process exit without finalizing remaining
objects. Keep this a compiler/language demonstration, not a generic startup framework.

Develop independent public graders alongside the implementation. Cover:

- Scalar false/zero, nullable null, empty arrays, recursive tuple defaults, and
  named-enum tag-zero payloads, including inactive non-defaultable variants.
- Rejection of initializer expressions and non-defaultable global types, including
  anonymous unions and nonnullable object references through aggregate wrappers.
- Empty global arrays of non-defaultable elements; reserve, push and shrink;
  specified rejection of default growth before any invalid elements are published.
- Fresh default growth and shrink/regrowth without stale values. Preserve the
  established resize(0) versus truncate(0) distinction.
- Global declaration uniqueness, cross-module access, package privacy and shared
  identity using Chapter 17 rules.
- Normal copying, replacement and release during execution; explicit destruction
  and finalizer effects; absence of an exit-time global/object finalization sweep.
- Helper-driven invalidation of global storage or referenced objects, including
  aliases and backedges. Unsafe lifetime negatives are compile-only checks, not
  permission to execute invalid accesses.
- Both AoS and SoA, applicable runtime-debug modes and cumulative retained checks.

These are planned checks, not receipts. Coordinate intentional defaultability
changes with existing graders and teaching; do not weaken an old rejection merely
to make a new implementation pass. Follow the normal chapter development,
review, reconstruction and human-acceptance process when this increment begins.

## Settled declaration and default rules

Globals are mutable, explicitly typed `var name: Type`, optionally `pub`.
Global `let`, omitted types, and initializer `=` are rejected. PEG and handwritten
parser changes, tree shapes, and independent recognition checks are part of the
chapter construction and student exercises; local declarations remain unchanged.

Structs and tuples are inertly defaultable exactly when their stored components
are recursively defaultable. Struct field-initializer expressions do not execute
for this operation; explicit construction retains its existing expression defaults.
Use one defaultability policy for globals and array growth. Anonymous unions are
not defaultable and cannot directly be globals or inline defaulted components;
arrays of them can default empty. Existing storage-borrow restrictions remain.

No program-exit teardown mechanism is required. Preserve cleanup and relationship
destruction during execution; globals may remain live until process exit. Explicit
root destruction is an application operation, not a required shutdown phase.

Production SoA already uses uint32 handles with zero reserved and allocation from
one; production AoS uses typed pointers and NULL. Runtime-debug identities still
use UINT64_MAX. Inspect that mode separately when reconciling default storage;
do not redo the completed production handle migration.

## Questions to settle during construction

- Reconcile runtime-debug internal empty states with observable inert defaults.
- Choose precise diagnostics and observation interfaces for independent graders.

No executable global initializer expressions, arbitrary module initialization
order, anonymous-union sorting, dynamic interfaces, or dynamic class extensions
are part of this increment.

## First increment: mutable typed global syntax

The handwritten parser now separates the global branch of Binding from locals:
consume var, one name, colon, and Type; reject initializer equals. The canonical
PEG GlobalBinding rule agrees. Globals have name/annotation/optional visibility,
not initializer children. Local binding logic remains unchanged. Specification
records permanent initializer prohibition, public access, mutable syntax, recursive
struct/tuple defaults, tag-zero enum admission, and no required exit teardown.
Executable storage/defaultability work is not claimed by these edits.

Public graders/ch18/syntax.json supplies 15 retained positive/negative syntax
checks. Initial unchanged-parser baseline passed only 5/15; harness JSON errors
obscured individual unexpected outcomes, so it was not precise diagnostic proof.
The first edit partially changed the parser, then stopped on a wrong PEG anchor;
no build ran until that was corrected. One attempted helper path did not exist.

Existing expression fixtures used top-level let as a wrapper: 47 Chapter 3 cases
and 39 Peggy baseline cases moved into function bodies, retaining expressions and
accept/reject expectations. The all-top-items global declarations and exact tree
were deliberately migrated. One exact errorByte needed the 17-byte wrapper offset;
160/161 was a fixture-position mismatch, not a parser bug. Moving negative cases
also prevents a global-let rejection from masking malformed-expression coverage.

Verified: Debug and Release build clean; 15/15 new syntax cases each; 73/73 exact
trees each; 161/161 retained recognition each. Independent Peggy passed 15 new,
161 retained, and 50 baseline cases. Job 2584 terminal exit 0; compiler/fixtures
frozen through receipt. Logs /tmp/ch18-syntax-{build,release-build,retained-debug,
retained-release,peg,peg-retained,peg-baseline}.log. No full semantic/cumulative
campaign, global execution, review, student trial, human acceptance, or commit.

Next: audit defaultability and internal empty-holder representations, including
runtime-debug identities, before implementing recursive valid defaults and globals.

## Recursive inert-default increment (verification in progress)

Bill clarified that runtime-debug mode is compiler/runtime diagnostic instrumentation;
retain its existing u64 identity scheme, UINT64_MAX null and stale-after-reuse
checks. No debug-representation edit was applied. Production SoA already reserves
u32 zero for null; AoS uses NULL. Observable defaults must be equivalent across
modes, but debug storage need not be raw zero bytes. No exit teardown mechanism.

SemanticTypes.HasDefaultValue now traverses struct value fields and only the
ordinal-zero named-enum payload. Reference fields, nonnullable handles and
anonymous unions remain nondefaultable. Arrays terminate the recursion with an
empty default. Field-initializer expressions are never evaluated by this rule.
Emission now distinguishes aggregate `_default()` from cleanup `_empty()`:
observable defaults recursively populate fields and select enum tag zero;
cleanup retains invalid enum tags. Array growth uses the former only when the
shared predicate permits growth. No new persistent model state or ownership.

New public defaults.py reuses the Chapter10 emitted-C harness: three successful
cases and two exact LYR011 runtime rejections, each at O0/O2. Default and SoA
production passed; both runtime-debug layouts also passed (job2660 first stages).
Struct case baseline reached LYR011; corrected implementation produces zero even
when ordinary construction uses field initializer seven, and clears dirty regrown
slots. Tuple-wrapped enum cases exercise active tag-zero defaults and inactive
nondefaultable alternatives. Direct enum/union array fixtures encountered existing
LYC306 admission restrictions, so tests use supported aggregate paths rather than
silently broadening storage admission.

Failures: guessed reference-mode/variant APIs caused builds to fail, corrected to
IsReference, VariantOrdinal(), and MemberScope.Fields(). Emitter edit preflight
refused broad/incorrect anchors before writing. Initial shared-runner runtime tuple
metadata and flag spelling were wrong; final uses expected=None, explicit LYR011
runtime_diagnostic and --debug. Those setup failures are not semantic evidence.
One early build command printed its failed log with a trailing successful exit;
the failure was explicitly recognized, and later commands use set -e.

Debug build succeeded before executions. Retained tuple suite passed22/22 execution
and26/26 rejection. Enum regression remains pending in job2660 at this record;
compiler/grader inputs frozen until terminal receipt. No Release/full cumulative,
global execution, chapter completion, review or reconstruction claim. Whitespace
check job2662 passed. Next: collect enum receipt, review predicate/emitter diff,
then global semantic identity/storage and effects.

Default milestone terminal receipts: job 2660 exited zero; retained tuple suite
passed 22 executions/26 specified rejections and enum suite passed 197 executions/
168 specified rejections. Job 2668 exited zero: Release build and all five default
cases in production/debug × AoS/SoA, each at C O0/O2. Two of those five are exact
expected runtime LYR011 failures, not compile-time rejections. Debug identities
remain unchanged. These are focused checks, not a full cumulative campaign.
The Common predicate comment was corrected afterward; no executable change.

### Global declaration admission (implementation in progress)

Package scopes now own canonical `SymbolKind.Global` bindings. A temporary local
collection preserves admission order; it is not a second persistent registry.
Types resolve after aggregate member collection, in each declaration's scope,
and use the same `SemanticTypes.HasDefaultValue` rule as array growth. Invalid
types receive LYC304: `Global storage requires a type with an inert default value.`
No initializer, function-exit cleanup, or program-exit cleanup was introduced.

Debug build job 2704 passed with zero warnings/errors. The independent retained
`graders/ch18/global_declarations.py` passed 4/4 cases (job 2709): scalar, array,
and tuple admission, plus exact anonymous-union rejection. These checks do not
establish executable global storage, nullable admission, ownership, or effects.
The scalar execution grader `globals.py` initially failed at the expected old
LYC306 Global boundary (job 2684); it has not passed. It requires inert zero and
shared mutation across helper calls at both C optimization levels.

Setup corrections: the new runner initially named a nonexistent `run_suite`;
corrected to the existing harness `main` before executing. Expected output is
bytes, and its return status is propagated. Initial compiler edit failed on
local-name collisions and the mistaken `SemanticType.HasDefaultValue` owner;
corrected to specific global-binding names and `SemanticTypes` before the
successful build. No failed build was counted as compiler verification.

Next: explicit program-owned IR global storage, reads/writes and replacement,
then global lifetime/effects across calls and source access checks. Function-owned
local IR nodes cannot serve as the authoritative program-lifetime storage.

### First executable global storage slice

Canonical package-owned `SymbolKind.Global` bindings now admit bare-name reads
and writes without local definite-assignment requirements. `IrKind.Global` is a
function-owned address reference linked reciprocally to the existing semantic
symbol; it does not own storage and is not registered for local cleanup. This
avoids a second authoritative binding or synthetic initializer function. Emission
collects declarations temporarily, includes their types in aggregate discovery,
emits one static storage slot per symbol, and assigns inert `DefaultExpression`
values before calling the Lyric entry. No user initializer or exit cleanup is
introduced. Root lowering skips global declarations, not their access operations.

Several exact-anchor preflights refused without writing the emitter. The first
connected build exposed a guessed `SetSymbol` API; corrected to the existing
`SemanticSymbol.AddIrSymbol`. The first C execution exposed use of `values[node]`
(the dereferenced storage expression) instead of `labels[node]` (the raw pointer
name); corrected by following existing address handlers. These were failed checks,
not passes. The intervening LYC340 was the missing root declaration skip.

Job 2794 terminated with exit zero: Debug build, `globals.py` shared scalar case
at C -O0/-O2 (initial zero, helper updates produce seven), all four retained
global declaration cases, and `git diff --check`. No Release or cumulative run
for this slice. Qualified global access, global-specific IR validation, aggregate
replacement/ownership, and cross-call lifetime effects remain unfinished; this
scalar result must not be presented as complete global support.

### Qualified scalar global milestone

Package-qualified reads and assignments resolve the canonical Global symbol through
Chapter 17's existing declaration resolver. Qualified global reads use the same IR
storage/copy path as bare names; package qualification is not a runtime receiver.
Assignment reuses the existing mutability/type/compound-assignment checks.

The first multi-module probe exposed two lifetime-analysis assumptions that every
Member was an object field. Select now recognizes a resolved Global before field
selection, and indexed-object destination bookkeeping excludes globals. Both
failures were NullReferenceException crashes, not expected language rejections.
Lesson: syntax shape alone cannot distinguish package-qualified storage from an
object field; use the bound declaration identity.

Debug build succeeded with zero warnings/errors. Job 2827 completed with exit 0:
new global_modules.py passed two C executions (-O0/-O2) and one exact located
LYC301 privacy rejection; globals.py passed its scalar case at both optimizations;
global_declarations.py passed four admission/rejection cases; retained Chapter 17
package_check.py passed 127 scenarios and two C executions. git diff --check was
clean. No Release or full cumulative result is claimed for these changes.

Aggregate ownership, cross-call global borrow effects, and stronger Global opcode
validation remain unfinished. Scalar helper updates do not establish those claims.

### Global IR contracts and aggregate execution

Global address operation validation now requires a live Global symbol, live scope
in the same analysis, and identical storage type. The existing AddIrSymbol API
already refuses cross-analysis attachment without changing the node relationship.
The retained Python global_ir.py observer checks valid/restored nodes, missing,
function and wrong-type symbols, plus that foreign-analysis refusal. Its C# adapter
uses real compiler operations; Python owns the expectations. Initial adapter attempts
failed on incomplete project source inclusion and guessed APIs; these were setup
failures, not compiler evidence. Final observer catches only the exact intended
validation/relationship diagnostic, not arbitrary exceptions.

Aggregate execution exposed two integration omissions: globals needed ReadType's
aggregate-admission argument, and provisional variable type hints needed the Global
role for nullable-field comparisons. Both were corrected at the existing paths.
The fixture was not weakened. The shared inert-default predicate remains the gate;
construction field expressions still run only during ordinary construction.

Job 2880 terminal exit 0: Debug build, globals.py three cases each C -O0/-O2,
global_declarations.py four cases, and global_ir.py six observations. Execution
covers scalar sharing, recursive struct/enum inert defaults (including nullable
storage), ordinary field default 7 versus inert 0, and a copied global array surviving
helper replacement. Earlier job 2847 also passed scalar and module execution after
IR validation changed. No Release, cumulative, cross-call borrow safety, no-exit
finalizer, or leak evidence is claimed for this slice.

## Global mutation effects and reference aliases

The first compile-only stale-borrow tests exposed two independent omissions.
Direct replacement of a global array already rejected a later element-borrow use,
but replacement through a helper was admitted. `ApplyMutation` exported formal,
field and class-growth effects, not global roots. Global mutations now enter the
existing fixed-point summaries; substitution preserves their canonical symbol
identity rather than mapping them to arguments. Direct, helper and transitive
helper replacement now produce the specified LYC326 rejection.

A second test passed a reference to a global array element into a helper which
replaced that global before reading the parameter. It too was incorrectly
admitted. Existing deferred alias-obligation creation and re-export recognized
formal/field overlap but omitted formal/global overlap. Both gates now include
globals. The call-site comparison still uses actual substituted paths and existing
depth/target rules: a control passing unrelated local storage remains valid.
No additional persistent alias registry or global cleanup mechanism was added.

The global execution grader now has six positives (each C -O0 and -O2) and four
compile-only specified LYC326 rejections. Positives include last-use-before-global
replacement, independent array copies, recursive inert defaults, and counted
replacement/no-exit-finalizer behavior: clearing the sole holder prints F, explicit
execution prints R, a newly held object remains at exit, and E is the final marker
(exact output FRE). This is not a leak audit or arbitrary destructor-cascade proof.
Job2905 passed all six/four against Debug. Job2908 completed successfully with
18/18 retained Ch14 cross-call checks, 4/4 global declaration checks, six global
IR observations and clean diff whitespace. No Release or full cumulative campaign
was run for these changes. Object destruction and module-qualified aggregate
effects still require focused tests. Edit preflight failures changed nothing;
one earlier misplaced fail-fast repeated unchanged failing tests, not new evidence.

### Global object and qualified lifetime controls

The new retained `global_safety.py` checks six check-only cases: direct and
forwarded destruction of an object held by a nullable global, and a reference
parameter aliasing its field. Each has a last-use-before-destruction control and
an exact LYC326 stale-use rejection. No unsafe case is executed. The module
grader also checks use before/after helper replacement of an alias-qualified
public array global. Both qualified checks pass alongside its existing two C
executions and privacy rejection. Debug receipt: job2921 exit zero; whitespace
clean. No compiler changes were required for these additional cases.

Initial object fixtures used integer print and omitted a declaration separator;
strict checks rejected these unrelated errors. Corrected fixtures use a write
through the field reference. The qualified negative initially specified the wrong
LYC326 wording; corrected to the existing exact diagnostic, without changing the
compiler. These checks do not establish arbitrary destructor-cascade coverage.

Release focused receipt: job2923 terminal exit zero. Release build succeeded
(`/tmp/ch18-release-global-build.log`); declaration checks 4/4, global executions
6/6 at C O0/O2 plus specified compile-only rejections 4/4; module executions 2,
privacy rejection 1, qualified lifetime checks 2; global object lifetime 6/6;
defaults 5/5 each in AoS/SoA with runtime-debug off/on at both C optimizations;
retained Chapter14 cross-call safety 18/18; whitespace clean. This is not a full
cumulative pass. Global executions in this receipt use default mode only.

Global eight-mode receipt: job2925 terminal exit zero, Debug/Release each with
AoS/SoA and runtime-debug off/on. Every configuration passed 6 execution cases at
C O0/O2 and 4 specified compile-only rejections. The existing `globals.py` already
supported leading mode flags; the earlier continuation note claiming otherwise
was stale. No harness or debug-representation change was needed. This establishes
only the listed cases, not cumulative acceptance or a general leak/safety proof.


### Cumulative default-contract transition

Cumulative job 2928 exited 2, not a pass: four Chapter 10 array-growth tests
expected all structs to be rejected. Chapter 18 intentionally admits recursively
defaultable structs. Bill approved preserving these as chapter-only restrictions
rather than requiring Chapter 10 students to implement Chapter 18. Their original
IDs and fixtures remain behind `array_defaults.py --chapter-only`; the chapter's
exercise command includes the option. Default cumulative invocation retains eight
permanent cases, including nonnullable ordinary/counted handle rejection. The
Makefile is unchanged. Chapter 10 prose and its grader inventory now state the
boundary explicitly.

Chapter 18 positive replacements cover plain, empty, and tuple-contained structs.
The construction-default case now uses an effectful initializer: exactly one `I`
is printed for explicit construction; inert growth/regrowth must not invoke it.
Job 2956 exited 0: eight retained Chapter 10 cases in safe and unsafe modes and
eight Chapter 18 default cases, each at C O0/O2, against Debug. The four historical
restrictions were not claimed passing against the later compiler. No original
Chapter 10 compiler was reconstructed or rerun. Expanded mode/cumulative checks
are pending in the next campaign.

Also corrected the language specification's stale all-zero-byte assertion:
semantic defaults retain runtime-debug's existing sentinel representation. Removed
its obsolete claim that executable global storage and a representation migration
were pending. No runtime-debug representation change was made.

## Construction draft and candidate walkthrough during frozen regression run

Added `book/chapter-18.md` as an unfinished construction draft. It explains the
existing symbol/IR relationships rather than duplicating their diagrams, inert
versus cleanup-empty defaults, global address lowering, and both discovered
cross-call lifetime fixes. Exercise closure and chapter acceptance remain pending.
Reconciled superseded opening notes about struct defaults, raw-zero debug storage,
and allocator teardown at their original locations.

A disposable Release native-apphost walkthrough compiled `state.ly`, then ran its
executable separately: initial global zero, explicit initialize to three, helper
addition to seven. Job 2975 exited zero; compilation and execution stderr were
empty, compile stdout empty, and execution stdout exactly `inert zero\ninitialized
seven\n`. Temporary files were removed. This is candidate demonstration evidence,
not human walkthrough acceptance or installed-command verification.

Compiler/grader inputs remained frozen throughout live cumulative job 2959.

### Revised cumulative default boundary — completed

Job 2959 terminated with exit 0. The expanded Chapter 18 defaults matrix passed
all eight Debug/Release × layout/debug configurations, with eight cases per
configuration at C -O0 and -O2. The subsequent `make test` cumulative suite through
Chapter 15 also completed successfully. Receipt:
`/tmp/ch18-cumulative-through15-revised.log`.
This supersedes failed campaign 2928 only for the revised, Bill-approved test
classification; its failure remains recorded. Four unchanged Chapter 10 historical
struct-default restrictions are chapter-only, explicitly enabled by that chapter's
exercise command. Eight permanent checks remain in the default cumulative runner.
Chapter 18 retains positive replacement coverage. At this receipt the struct
initializer was the literal 7, not an effectful call; the stronger check is
recorded below. No Makefile change,
commit, installation, later-chapter regression pass, or chapter acceptance is
claimed by this receipt.


### Follow-up evidence correction and admission boundaries

Fresh source inspection found that earlier narrative claims of an effectful
initializer test were inaccurate: the fixture still used literal 7. Job 2959's
successful cumulative result remains valid, but does not prove the missing
side-effect observation. The fixture now calls `initialValue`, which prints I;
explicit construction must print I once, while inert growth and regrowth remain
silent (complete expected output IS). Initial attempt 2995 lacked a statement
separator and failed parsing, not semantic behavior. Corrected job 2996 exited 0:
eight cases in all eight build/layout/debug configurations, each at C -O0/-O2.
No compiler change was needed. This is the receipt for the stronger claim.

Global declaration coverage expanded from four to ten cases: nullable handles,
empty arrays of nondefaultable handles, rejected nonnullable handles, rejected
inline structs containing them, and both ordinal-zero enum payload boundaries.
Two expected byte offsets were initially miscounted; after independently checking
them against source bytes, job 2993 passed all ten in Debug and Release. Its later
grep returned 1 because the claimed effectful test was absent; that shell exit
was not a declaration-test failure and triggered the correction above.

Lesson: verify fixture contents as well as pass counters before attributing a
specific guarantee to a campaign. Later-chapter regressions and full Chapter 18
completion remain separate unfinished work; no commit or installation occurred.

### Retained Chapter 16–17 verification

Job 3002 performed no tests: guessed filenames were invalid. Corrected job 3004
passed Chapter 16 generators, inline structure/execution, array iteration and
array codegen, call admission, plus Chapter 17 CLI entry, syntax and native CLI
checks for both Debug and Release. It then failed on the observer invocation:
Chapter 16 observers take positional DOTNET/CANDIDATE arguments, not named options.
Log: `/tmp/ch18-retained-ch16-ch17-corrected.log`.
Job 3007 resumed only the unperformed observers with their actual interfaces and
exited 0: Scope/Leave, expansion lifecycle, diagnostic provenance, module model,
discovery, package model and 127 package scenarios plus two C executions.
Log: `/tmp/ch18-retained-observers.log`. These source-compiled observers use their
own configuration; they are not a second Release observer campaign.
The intervening provider HTTP failure did not establish any compiler result;
the existing job was observed rather than duplicated.

Lesson: read each runner's actual argument parsing, not just a neighboring
runner's interface. Invocation failures are setup failures, never test evidence.

### Published Chapter 18 exercise commands

Job 3015 exited 0 after executing the chapter's shell block extracted directly
from the manuscript, substituting only the installed SDK path. The block builds
Debug/Release without restore, runs Chapter 18 syntax plus retained trees and
recognition, ten global declaration cases, qualified module and object-lifetime
checks, all four layout/debug modes of defaults and global storage for each build,
the global IR observer, and the published PEG checks. Receipt:
`/tmp/ch18-published-exercises.log`; extracted script:
`/tmp/ch18-published-exercises.sh`. Compiler/grader inputs were frozen until terminal
success. Setup prose now states the already-restored prerequisite and fail-fast
execution. The worked formal/global alias example comes from the retained positive
and negative fixtures; no new language rule is introduced. Reviews, reconstruction,
human acceptance, installation and commit remain unperformed in this slice.

### Private rendered-layout verification

Rendered Chapter 18 using installed tools into `/tmp/lyric-ch18-print`, not the
published output. Final render job 3042 exited zero: reading PDF 247 physical
pages (246-page interior plus cover); build checks preserved 117 links and page
labels. Inspected actual pixels for Chapter 18 opening (240), exercise introduction
(244), commands (245), and walkthrough (246–247). Walkthrough breaks between
separate compile and run steps, not inside a command block.

Long exercise commands initially wrapped inside options. Added explicit shell
continuations rather than shrinking text. Intermediate wrapper incorrectly kept
old continuation tokens as isolated backslashes; normalized logical lines before
wrapping once. Final page inspected readable with no isolated backslashes. Shell
token comparison preserved arguments and `sh -n` passed; this formatting-only
change did not rerun or replace the successful published-exercise campaign 3015.
The Python `fitz` alias warned during initial rasterization; later extraction used
`pymupdf`. Provider HTTP failure did not cancel the completed local render.

No independent review, student reconstruction, human walkthrough acceptance,
commit, installation, or publication is claimed. Those remain separate boundaries.

### Single code review and evidence correction

`ch18-code-review-1` submitted its one consolidated reference review and was shut
down. It reported no required correction. Its submission is retained as received,
but it is NOT reliable certification of all its claimed source/coverage details:
it incorrectly described anonymous-union defaults (they are rejected), invented
`GlobalDecl`/several helper names and `graders/ch18/model.py`, and overstated the
six-outcome global IR observer as broader lifecycle coverage. Actual source uses
`SemanticTypes.HasDefaultValue`, `IrKind.Global`, and canonical package symbols;
no new global declaration object/relationship was introduced. These unsupported
claims are explicitly rejected, not incorporated into the teaching. No replacement
review or re-review was requested.

Useful optional reviewer probes checked destruction reached through local counted
final hooks. Retained four paired cases in `global_safety.py`: direct block cleanup
and cleanup inside a helper, each stale-use rejection and last-use control. Job
3094 passed all ten cases in Debug and Release, compile-only with exact diagnostics;
no compiler change needed. The imported Chapter 14 runner's summary retains its
historical chapter label, documented in the grader inventory rather than changing
shared infrastructure for presentation. This is bounded final-hook evidence, not
arbitrary destructor-cascade safety or a leak audit.

Lesson: independently inspect reviewer claims against source and actual fixtures;
a positive conclusion cannot certify invented APIs or coverage. The text reviewer
receives the corrected evidence and actual implementation, not those false claims.

### Single chapter review completed

`ch18-text-review-1` submitted one consolidated report with no substantive errors,
required teaching corrections, or requested stylistic changes, then was shut down.
It read the chapter, authoring guide, relevant normative rules, actual compiler
paths, grader inventory/fixtures, Chapter 10 boundary, and saved evidence. It did
not rerun commands, inspect the PDF independently, perform reconstruction, or
establish human acceptance. Its source-based conclusion does not certify the
rejected factual claims in the earlier code-review report.

Both human-authorized reviews are complete; no re-review/replacement campaign was
started. No compiler modifications arose from review. Four final-hook compile-only
cases were added and passed within the ten-case Debug/Release safety run (3094).
Whitespace checks passed after recording. Student reconstruction, human walkthrough
acceptance, scoped Git packaging, installation, and publication remain separate,
unperformed steps. No review workers remain live.

### Student clarification: recursive array-growth defaults

Student `ch18-student-1` question 5 identified a stale specification sentence excluding all structs from array-growth defaults. Confirmed Chapter 18’s recursive stored-component rule; corrected the array section in the source and public bundle, including named-enum and anonymous-union boundaries. Construction field initializers still do not execute for inert defaults. No compiler or grader change. Original trial manifest preserved; `amendment-001.json` records both file hashes. This is clarification-assisted reconstruction.


### Chapter 18 reconstruction closeout — assisted success

The same isolated `ch18-student-1` submitted a passing reconstruction after Bill
resumed it following the host tool-batch limit. The limit was not a grader failure.
No replacement trial, review loop, student-source copying, or passing-student rerun
occurred. The worker was shut down after submission.

The student reports the required Chapter 18 matrix, retained Chapter 1–17 checks,
IR observers, parser and Peggy checks passing. Parent inspected saved results,
including the corrected invocation receipts, ten compile-only lifetime checks in
both builds, and final Peggy baseline 50/50. Observer builds must be described by
their actual scripts, not log names: public scope_ir.py uses Debug, contrary to an
intermediate student message; the final report correctly records Debug observers.
Earlier setup failures remain in the receipts, not silently counted as passes.

Question 7 exposed a missed setup overlay: candidate tools/peg/cases.json retained
old initialized-global fixtures. The public bundle already had the correct migrated
50-case file. Parent verified its hash and directed the student to perform the
TRIAL.md-prescribed copy without editing fixtures or expectations. Final baseline
passed. No public amendment was needed for this setup correction. Question 6 asked
about earlier assistance; parent could establish setup instructions and question 5,
not infer additional answers from message numbering. This is assisted success.

Parent read-only integrity verification matched 350 current public-input records,
54 source files, 125 logs, eight binaries and four final-record hashes. Comparing
the original 346-file bundle independently found only the specification change
documented in amendment-001.json, with its expected final hash. An initial parent
verification script stopped on the dictionary-shaped final-record manifest after
verifying the other hashes; corrected inspection then verified all four records.

Artifacts: Cadence child directory children/ch18-student-1/REPORT.md, ASSISTANCE.md
and receipts/, plus trial-inputs/ch18-student-1/ original manifest and amendment.
No new compiler execution was used for parent receipt inspection. This evidence is
not an arbitrary destructor-cascade proof or leak audit. Human Chapter 18 walkthrough
and acceptance remain pending; no commit, installation or publication occurred.


### Human acceptance

Bill approved both the Chapter 18 prose and walkthrough after reconstruction
closeout: “Both chpater prose and walkthrough approved. Nice.” Human acceptance
is complete. This does not claim installation or publication. Scoped Git packaging
and commit remain pending authorization.

### Accepted chapter packaging

Bill subsequently authorized the scoped Chapter 18 commit and reserved the push
for himself. Packaging includes implementation, chapter/specification/grammar,
public graders, historical-test classification and this verification record.
Unrelated roadmap and scratch-source edits are excluded. Packaging corrected only
a stale lowering comment about declaration storage; no behavior changed and no
new behavioral campaign was run. Staged whitespace and Python/JSON syntax checks
passed. Prior reference checks, assisted reconstruction and human acceptance retain
their separately recorded scopes; no installation or publication is claimed.
