# Chapter 23 development evidence

## Agreed scope

Module-level typed `const` and `pub const` declarations provide immutable static data; mutable globals retain their permanent no-initializer rule. Recursive eligible literals and other constants are the first initializer forms. Add operations only when the pinned Ryu library demonstrates need, not a general compile-time interpreter or optimizer. `f32_bits(f32) -> u32` and `f64_bits(f64) -> u64` are included. Numerical port, integration, and website infrastructure are separate later work. No Chapter 23 commit or publication has been authorized.

## First syntax slice

Added distinct Constant syntax with name, explicit type, and initializer children; visibility follows the existing declaration dispatcher. Added matching PEG rule and ten public recognition fixtures. Debug build and handwritten recognition passed 10/10 (job4728); PEG passed 10/10 and inherited const-ref recognition passed 10/10 (job4729). Whitespace passed. No Release, execution, semantic constants, static storage, or complete retained-suite claim.

Initial multi-file preflight failed before writes. After correcting exact dispatcher anchors, first build found Name() returns a token index, requiring a Name syntax-node wrapper; corrected and rebuilt. Several guessed file/runner paths were absent; actual syntax runner is graders/ch03/recognition.py. Use inspected interfaces, not remembered filenames.

Pinned Ryu table inspection found precomputed integer literal arrays, including two/three-word rows, and scalar table-size/bit-count definitions. This supports literal-first static storage; no port or performance result follows.

Next: introduce canonical constant declaration identity and checked initializer evaluation/cycle detection; trace reads, read-only borrowing, IR storage and C emission. Existing Global symbols are mutable and cannot simply represent constants unchanged. Keep exact typed values and dependencies in the existing semantic ownership model, not a parallel registry. Static backing must never enter ordinary-owner cleanup; value reads must preserve independent copy semantics.

## Scalar execution baseline

Added `graders/ch23/scalar_constants.py`, using the independent Chapter 5 execution runner with explicit cases/overflows/rejections arguments. Four retained requirements cover i64/u64 endpoints, boolean constants, forward constant references, and explicit read-only borrowing. Corrected baseline job 4769 exits 1: all four receive located LYC306 `Unsupported semantic construct: Constant`; 0/4 execute. This confirms the syntax-only boundary, not a runtime defect or accepted rejection test.

The first harness attempt (job 4756) rebound module variables, but `main` had captured its default lists at definition time and ran the original 78 Chapter 5 cases instead. That receipt does not cover constants. The corrected adapter passes lists explicitly; case names in the receipt establish which requirements actually ran.

Design inspection: module globals resolve types after aggregate members are populated; mutable global runtime initialization is emitted inside `main`. Constants must not enter that initialization loop. Existing `IrKind.Global` validation explicitly requires `SymbolKind.Global`; a distinct static constant-storage operation is preferred over weakening that invariant. Scalar inlining alone would not meet explicit const-ref storage requirements. Implementation has not yet changed beyond the prior syntax slice.

## Scalar refusal baseline

Added `graders/ch23/scalar_rejections.py`: eight retained refusals cover assignment, writable borrowing, unsigned literal bounds, runtime-call/mutable-source initializers, and direct/mutual cycles. The checker must return exit 1 with empty stdout and the specified located diagnostic; the unfinished generic `Unsupported semantic construct: Constant` diagnostic explicitly does not pass.

The corrected receipt `/tmp/ch23-refusal-baseline-corrected.log` ran all eight against Debug: 0/8, each at the expected missing constant-declaration boundary. No constant semantic or runtime implementation is established. The first run exposed a missing semicolon after the fixture function; corrected before this baseline. Literal bounds use existing LYC310, not the initially guessed cast category. Test expectations were corrected from actual literal-checking code before implementation.

Lesson: negative fixtures must identify the intended refusal rather than accept an earlier unsupported-feature failure. No compiler source changes in this baseline slice.

## Scalar semantic admission (intermediate)

Added canonical `SymbolKind.Constant` declarations to package scope, with ordinary visibility and immutable permission. Temporary checking lists/sets are traversal state, not a second value registry. All scalar types are resolved before initializer dependencies are followed; a visiting set rejects direct and mutual cycles. Checked initializer syntax facts remain authoritative. The current whitelist admits integer/boolean literals, direct negative integer literals, grouping and constant names; runtime calls and mutable sources are refused. Other static types remain explicitly unimplemented pending the recursive-data slice.

Name reads accept constants without local definite-assignment obligations. Existing immutable-root checks refuse writable acquisition; assignment has an explicit constant rejection. No global mutation summary, runtime initialization or storage emission was added.

Debug build passed without warnings/errors. Job 4842 checked all four execution-fixture programs through `--check-library` (integer endpoints, boolean, forward reference, const-ref borrow), then passed all eight refusal cases. Job 4843 reran the actual execution grader: 0/4, all clean located LYC340 missing-lowering diagnostics, no C executions. Its shell continued to whitespace/stat inspection and exited zero; the explicitly printed execution_exit=1 and saved receipt `/tmp/ch23-scalar-after-semantics.log` are the execution result. No Release/cumulative claim.

Implementation corrections: all-file edit preflight refused several stale anchors before saving; build then caught a local name collision and nonexistent Bool syntax kind. The first semantic probes crashed because the constant parser stores a direct Type child, not a global-style wrapper; fixed that extra access. Booleans are Literal nodes with true/false text, not Name nodes; fixed whitelist and reran the entire focused semantic set. Lesson: reuse actual parser shapes and exact source APIs; guessed neighboring representations are not interchangeable.

Next: distinct addressable constant-storage IR (IrKind.Constant already means immediate literal), canonical-symbol validation, static scalar initializers outside main, then execute these cases and extend aggregate data. No compiler lowering/emission changes yet.

## Addressable scalar static storage

Added `IrKind.StaticConstant`, distinct from immediate `Constant` and mutable `Global`. Lowering skips the module declaration as executable code and registers each address use through the existing symbol/IR backlink operation. Validation requires a live same-analysis immutable Constant symbol and exact address type; Global's original contract remains unchanged. Backend discovery emits `static const` scalar objects outside main. Initializer spelling follows checked integer facts, boolean literals, grouping and constant dependencies, expanding references because C const objects are not integer constant expressions. The existing integer emitter preserves signed-minimum spelling. No startup assignment or cleanup registration is emitted for constant backing.

Internal C reference types currently erase const qualifiers. The constant-address emission explicitly casts the static object's address to that existing internal pointer type; Lyric semantic permissions prohibit writes, while the actual backing remains C const. This is not a new writable language path or a claim about hostile foreign code. Recursive aggregate backing and ownership remain unimplemented.

Job4890: all four scalar execution cases passed Debug/default at both C optimization levels. Job4894: terminal exit 0, four cases in Debug/Release × default/SoA/runtime-debug/both (each at both C optimization levels), eight intended refusals per configuration, Python syntax and whitespace. Both builds succeeded without warnings/errors. No cumulative regression, cross-module, aggregate, review, reconstruction, or human-use claim.

Preserved failures: emitter preflights repeatedly refused stale control-flow/comment/indentation anchors before saving; actual emitter uses an if branch with labels, not an imagined switch/writer API. One failed preflight was followed by a successful build because the shell lacked fail-fast; that build covered only saved IR edits, not emission. Subsequent commands used fail-fast. Saved emitter initially failed nullable declaration checks; corrected explicit checked-symbol assertions. First execution after emission still rejected module declarations with LYC340; added Constant to the declaration-only lowering whitelist, then all four executed.

Job4891 matrix stopped at Debug SoA with CLI usage errors: the new adapter had passed layout flags inside the compiler command. Corrected adapter to remove those flags from argv and pass the shared runner's emission_options, as existing graders do. Restarted the complete focused matrix as job4894; no usage failure counted as language evidence. Lesson: test adapters must preserve option placement, and receipt case names plus terminal exit—not successful intermediate builds—establish what actually ran.

Next: qualify constant reads/dependencies through ordinary module visibility and add independent tests; then recursive static data, independent value copies versus read-only borrows, lifecycle checks, and float-bit extraction. Chapter 23 remains in progress. No staging, commit, publication, install, or restart.

## Qualified constant semantic access

Added `graders/ch23/module_constants.py`, a multi-file semantic grader using the candidate CLI and disposable module directories. Eight checks cover public reads, qualified constant initializers, read-only acquisition, private reads/initializers, unimported access, assignment, and writable acquisition. Requires exact success streams or a located expected diagnostic, not a crash. Initial regex wrongly omitted diagnostic line/column/byte formatting; corrected before interpreting baseline. Corrected baseline was 2/7, with private/unimported rejection already working.

Checker now admits constants through the existing qualified declaration resolver, invokes dependency checking before publishing reads, and rejects assignment through the existing constant-specific rule. Static initializer eligibility admits qualified references only to constants, with ordinary visibility. `CheckReference` recognizes package storage before object-field handling and uses the ordinary checked root permission. A positive readonly-borrow test exposed a lifetime-analysis crash: `Select` treated the package qualifier as an object. Recognizing the canonical Constant root alongside Global fixes storage selection without adding constants to mutable-global effects.

Several exact-anchor preflights refused without saving; no builds from those attempts establish changes. Job4916 exposed the lifetime crash; job4918 passed all eight module checks and eight scalar refusals in Debug. Job4919 built Release, passed both eight-case semantic suites, and ran four scalar execution cases in Debug and Release/default layout, each at the runner's two C optimization levels. Python syntax and whitespace passed. Qualified multi-file native execution remains untested; no new cumulative, aggregate-storage, review, reconstruction, or human acceptance claim. No commit or staging.

Lesson: semantic resolution and lifetime selection must consume the same canonical static identity. Package qualification is not an object expression, and permission checking must remain separate from recognizing that identity.

## Imported scalar constant execution

Added independent `graders/ch23/module_execution.py`: temporary multi-file modules compile through the native directory CLI, then execute separately. Three retained cases cover an imported scalar read, a local constant initialized by a qualified imported constant, and a read-only borrowed imported scalar. Each compilation requires exit zero and empty streams; each execution requires exit zero, exact `42\n`, and empty stderr.

The baseline exposed lowering crashes in direct qualified reads and borrows; qualified initializer expansion already worked. `Lowering.cs` still dispatched only Globals in the storage-selection and member-expression branches. Extended those two canonical-symbol conditions to Constants, reusing the existing StaticConstant operation and symbol relationship. No package qualifier is evaluated as an object. Debug rebuild and all three default native executions passed (job 4933).

First matrix job 4934 stopped on a grader setup error: layout options preceded the directory, whereas native CLI requires INPUT before options. Corrected only invocation order. Job 4939 completed exit zero: eight module semantic checks per Debug/Release build; three native executions in each of four layouts per build; Python syntax and whitespace checks. Builds were fresh in jobs 4933/4934. Native checks use the driver defaults, not a separately selected O0/O2 matrix. No new cumulative regression, aggregate-static-data, review, or student claim.

Lesson: canonical storage identity must be recognized independently in checking, lifetime analysis, and lowering. Successful semantic permission checking alone does not prove the executable path handles qualified constants.

## Recursive-data behavior baseline

Added `graders/ch23/aggregate_constants.py` with three retained behavior cases: byte-string value-copy independence, indexed read-only borrowing from a constant integer table, and nested-array recursive copy independence. Uses the existing independent execution runner at C O0/O2. Job 4948 ran exactly these three cases against Debug: all rejected with located LYC306, `This static initializer type is not implemented.` No aggregate runtime or allocation/static-layout evidence yet. The nested-copy fixture's later semantic operations have not been reached, so they still require validation when type admission is implemented.

## Recursive byte and array backing

Extended constant eligibility recursively through arrays, admitting only the already
supported integer/bool leaves. `CheckStaticData` admits literal arrays and byte
strings and recursively checks their elements; calls, mutable sources, and cycles
remain rejected. Tuple/struct/float eligibility is still pending.

Emission now uses `StaticInitializer`: child backing objects are emitted before
parent descriptors as `static const` C arrays. Empty arrays use null backing with
zero length/capacity. References expand checked initializers; integer spelling
reuses existing checked facts and endpoint-safe emission, and byte strings use
Source.LiteralBytes. Runtime descriptors retain their ordinary representation;
internal casts erase C qualifiers but do not grant Lyric write permission.
Static storage never enters mutable-global initialization or ordinary ownership.
Ordinary value reads reuse recursive array copying; borrowed reads use static
addresses. No runtime copy/free algorithm was changed.

Five independent execution cases cover exact NUL/FF bytes, empty and forward
array references, writable independent byte copies, direct borrowed table cells,
and recursively independent nested copies. Added four refusals for element writes,
writable array acquisition, runtime calls nested in arrays, and array cycles.
Job 4971 completed exit 0: fresh Release build; Debug/Release each twelve refusal
and eight module semantic cases; four scalar and five aggregate executions in
all four layouts, each execution at both C optimization levels via Chapter 5
runner; Python syntax and git diff whitespace passed. Debug was freshly built in
4966. This is focused evidence, not cumulative regression, allocation measurement,
complete static-data eligibility, reconstruction, or human acceptance.

Failures preserved: edit preflights refused before writing due guessed validator
name/signature; first non-fail-fast command built unchanged code afterward (not
feature evidence). Actual validator was CheckStaticScalar, now CheckStaticData.
First semantic build exposed ChildCount method vs property. Emitter build exposed
counter scope and Source.LiteralBytes access, corrected before execution. Job4966
tests erroneously included `--` as executable; corrected invocation 4967 passed
three cases, expanded five passed 4969. No tests were weakened. An initial chat
called the ASCII fixture binary; explicit NUL/FF fixture subsequently supplied
actual binary evidence.

Lesson: matching descriptor layout is insufficient. Static data is safe only if
borrows remain read-only and value reads produce owned recursive copies; static
backing itself must never reach ordinary unconditional array free.

## Explicit tuple and struct constants

Extended static eligibility and initializer emission to tuples and plain structs.
Struct eligibility examines canonical `Declaration.MemberScope.Fields()` and
rejects reference fields or ineligible nested types. Record initializers require
every field explicitly, including nested records: ordinary record construction
can run omitted defaults, but static data must not execute that machinery.
Checking first uses ordinary record facts; emission orders named fields by their
canonical declaration identity, not source order. Arrays nested in these values
still use static backing and ordinary recursive copies on value reads.

Three added execution cases establish tuple nested-array copy independence,
out-of-order struct field initialization/copy independence, and suppression of
an explicitly overridden runtime default initializer. Six new refusals cover
omitted defaults (including nested records, with the exact diagnostic required),
runtime calls in tuple/record fields, and writable access through record fields.

Baseline was 5/8 executions: only the three new types failed admission. An initial
edit refused before writing but a trailing command ran the old five cases; that
receipt was not new-feature evidence. Further refused preflights and failed builds
exposed guessed APIs: RequireType/Fail, ChildCount(), Declaration vs Class, and
MemberScope.Fields() are the actual interfaces. Failed builds ran no graders.
The eventual Debug default-layout run passed 8/8 at both C optimization levels.
Lesson: inspect declared model access paths before editing, especially the
class-handle versus value-declaration distinction; do not infer APIs by name.

Job 5001 built Release and passed Debug's eighteen refusals, then failed setup
because the campaign named nonexistent constant_modules.py. Corrected job 5004
used module_constants.py and terminated exit 0 with explicit completion markers:
Debug and Release each passed eighteen refusals, eight module semantic checks,
four scalar cases and eight aggregate cases across all four runtime layouts.
Execution runner tests both O0 and O2. Python syntax and whitespace also passed.
Native multi-file execution was not rerun here; no cumulative suite, allocation
measurement, review, reconstruction or human acceptance is claimed.

Unresolved: the new eligibility walker currently rejects a cyclic type path.
The agreed recursive-data contract does not explicitly impose that restriction.
Next investigate finite values through array-indirected recursive types, distinct
from already-rejected constant-value dependency cycles and infinite inline layouts.
Do not publish this guard as a settled new language restriction.

### Recursive type versus constant-value cycle — resolved

An ordinary Tree struct with children:[Tree] passed checking, whereas a finite
static Tree initially failed the new eligibility guard. The guard conflated
recursive type traversal with initializer dependency cycles. Revisited types now
terminate eligibility traversal successfully; their first visit still examines
all fields. The separate CheckConstant dependency walk continues to reject cycles
between constant declarations. A finite two-level Tree execution fixture checks
that ordinary value copies remain independently mutable.

Job 5008 passed nine aggregate cases at O0/O2 and eighteen refusals in Debug's
default layout. Job 5009 freshly built Release, then passed eighteen refusals and
nine aggregate cases in each of Debug/Release across all four layouts (each
execution at O0/O2), with Python syntax and whitespace checks. Terminal receipt
contains COMPLETE Debug, COMPLETE Release, COMPLETE-RECURSIVE-TYPE-MATRIX and
exit_code 0. This supersedes the unresolved guard note above, not the earlier
failed receipts. Scalar/module/cumulative checks were not rerun in this campaign.

Lesson: recursive type graphs can describe finite static values. Type traversal
termination and rejection of actual constant initializer cycles are distinct
checks; a traversal convenience must not become an unintended language rule.

### Ineligible static storage checks

Four additional refusals cover class handles, native pointers, borrowed struct
fields, and a recursive array-bearing struct with an ineligible handle sibling.
Each requires the specific static-type diagnostic, not just LYC306. The recursive
case checks that traversal termination does not skip sibling eligibility checks.
Initial fixtures lacked declaration separators (5018); corrected multiline
fixtures exposed the harness's hardcoded line-1 location assumption (5019).
The harness now accepts positive line/column locations while retaining exact
code/message, byte location, exit 1 and empty stdout requirements. Refused edit
preflights changed nothing. Job 5023 passed all twenty-two refusals in both Debug
and Release, Python syntax, and whitespace checks. Compiler source was unchanged.
Lesson: multiline negative fixtures must validate real diagnostic locations,
not require an unrelated fixed source line.

### Float-bit extraction baseline

New float_bits.py has three execution fixtures: known f32/f64 patterns including
negative zero; original-width rounding and smallest subnormals; effectful operands
evaluated exactly once. Selected non-obvious expected integer encodings were
crosschecked independently using Python struct packing (fixture evidence only).
Job 5028 exposed unsupported exponent notation in one fixture; decimal spellings
were expanded without changing their values or adding syntax to the language.
Job 5029 runs all three cases and each fails at LYC301 unknown f32_bits, before
C emission/execution. No bit-extraction implementation exists yet. The grader
uses the shared O0/O2 runner and layout-option handling. Next: canonical fixed
signatures, representation-preserving IR/emission, and target bit-layout guards.


## Original-width float bit extraction

Implemented canonical fixed-signature f32_bits(f32)->u32 and f64_bits(f64)->u64
builtins. Ordinary call checking/lowering preserves argument evaluation once;
backend dispatch uses width-specific C helpers and memcpy, not pointer aliasing
or numeric conversion. Existing numeric-shape assertions remain; each helper
checks the known -2.5 encoding before extracting bits. This catches incompatible
integer/float ordering on exercised targets, not all hypothetical representations.
No reverse conversion or general reinterpretation was introduced.

Three execution fixtures cover zero/negative zero, known signed patterns,
original-width f32 rounding, minimum subnormals, and effectful operands once.
Job 5044: Debug/default three cases passed. Job 5045: fresh Release build and
Debug/Release four-layout matrices, three cases each at O0/O2, Python syntax and
whitespace passed, terminal exit 0. No retained regression campaign or formal
target-portability proof. Registration indentation corrected afterward only.

Three edit preflights refused before writing (registration constructor and backend
dispatch anchors); no builds/tests occurred in those failed commands. Actual
constructors establish builtin scope/parameter relationships automatically.
Lesson: representation extraction can reuse typed calls; original-width memcpy
is distinct from numeric conversion, and numeric IEEE shape alone does not
establish compatible integer bit encoding.

### Bit extraction argument boundaries

Eight retained refusals cover wrong scalar types and missing/extra arguments for the fixed-width bit builtins. Debug and Release each passed all thirty current rejection cases (job 5052); Python syntax and whitespace checks passed. Initial dictionary-anchor preflight refused before writing. Existing call rules allow lossless f32-to-f64 widening for f64_bits; f32_bits rejects f64. These checks complement, rather than repeat, the earlier execution matrix. A comment indentation correction followed; no semantic change.

### Static backing allocation evidence

`graders/ch23/static_storage.py` instruments malloc/realloc/free calls in the emitted translation unit with wrappers that still invoke real allocation functions. It executes a nested static struct/array borrow and a value-copy/mutation control, with scalar assertions and no formatting. Job 5057 established the Debug/default setup; job 5058 passed Debug and Release across all four layouts at C O0/O2, plus Python syntax and whitespace checks. Borrow-only execution recorded zero allocation/free calls; the copying control recorded six allocations and six frees and preserved the original static value. The control requires positive counts, not precisely six. This measures generated calls on the tested host, not libc internal allocations, OS page allocation, general leak freedom, or all static data programs. No compiler semantic changes were needed for this check.

## Floating scalar static data

The approved typed-scalar contract included floating literals, but the static
eligibility gate and initializer whitelist still excluded them. The new
`constant-floating-representation` fixture first failed at the expected static
type diagnostic; the four existing scalar cases continued to execute. An initial
fixture edit had malformed Python quotes and ran no compiler checks; corrected
before that baseline. Several exact-anchor preflights refused without writing
compiler files; these were editing failures, not concurrent source changes.

Extended recursive scalar eligibility to canonical f32/f64 and the literal-only
whitelist to floating literals and direct unary negation. StaticInitializer uses
the checked floating fact and the executable emitter's invariant E9/f32 and
E17/f64 spelling. No runtime initializer, compile-time call interpreter, or new
ownership path was added. The fixture verifies binary32 rounding at 16777217,
binary64 negative zero, a constant reference, and addressable read-only borrowing.
Ordinary calls/arithmetic remain outside the initializer whitelist.

Job 5079: Debug/default five scalar cases at O0/O2 passed. Job 5080: fresh Release
build; thirty refusal cases per build; five scalar and nine aggregate cases in
Debug/Release across all four runtime layouts, each at O0/O2; Python syntax and
whitespace passed, terminal exit 0. All eight layout completion markers appeared.
This is focused evidence, not cumulative regression coverage, review,
reconstruction, or human acceptance. No stage/commit/push/install/restart.

Lesson: verified bit extraction did not imply verified floating static storage.
The two capabilities now have distinct executable evidence. Public Chapter 23
teaching, grader README, specification integration, retained verification and the
one-time review/student sequence remain unfinished.

## Public construction draft and first walkthrough verification

Added `book/chapter-23.md` from inspected checking, lowering, validation and emission paths. No new model edge is introduced: Constant/StaticConstant use existing canonical symbol/fact/IR relationships. Teaching distinguishes recursive type eligibility from constant dependency cycles, explicit record fields from runtime defaults, static borrowed backing from owned recursive copies, and typed bit extraction from numeric conversion. Float formatting remains outside this chapter. Public grader README and normative specification were added/updated separately; stale Chapter 22 integration timing was corrected.

Job 5105 extracted the manuscript's sole shell block unchanged and ran it with absolute SDK/candidate paths. Native compilation followed by explicit execution produced exactly `42\n99\n`, cmp succeeded, shell cleanup completed, and diff whitespace passed. Agent walkthrough only; no human acceptance.

Job 5106 is running the README's first shell block extracted verbatim, with log `/tmp/ch23-published-checks.log` and script `/tmp/ch23-published-checks.sh`. Compiler/grader inputs are frozen until terminal receipt. Partial Debug successes are not campaign success. PEG, cumulative retained campaigns, print audit, one-time code/text reviews and isolated Chapter 22-predecessor student remain pending. No commit/staging/push or installation.

### Published focused commands verified

- Job 5106 failed at the first alternate-layout module execution: the README put layout options before the strict positional compiler arguments. Earlier completed sections remain useful evidence, but that campaign did not pass. No compiler defect or expectation change was involved.
- Corrected the README by separating `module_execution.py` into four explicit invocations with flags after DOTNET and compiler. The other adapters retain their documented option handling.
- Extracted the corrected complete shell block afresh. Job 5119 completed with exit 0: Debug/Release builds; syntax 10 and refusals 30 per build; module semantics 8 per build; scalar 5, aggregate 9, bit extraction 3, and imported native execution 3 across all eight build/layout combinations. Shared execution suites use O0/O2; native-driver execution uses its ordinary build settings. Static-storage instrumentation also passed both optimization levels across all eight combinations, with zero generated allocation/free calls for borrowing and active owned-copy controls.
- Ran the published PEG command separately after builds finished: all ten fixtures passed against this checkout's Release lexer.
- Lesson: adapter invocation order is part of the public contract; a uniform loop cannot assume interchangeable CLI interfaces. The failed receipt is retained at /tmp/ch23-published-checks.log and corrected receipt at /tmp/ch23-published-checks-corrected.log.
- These are focused reference checks and an agent-run walkthrough, not retained-suite completion, independent reconstruction, review, or human acceptance.

## Construction print audit while retained checks run

Rendered the current book through the documentation-only `make book-pdf` target into `/tmp/lyric-ch23-print.MwUlkh`. Render jobs 5136 and 5145 completed successfully: 296 interior pages, 25 TOC references, and 127 preserved reading-PDF links. Inspected actual rasterized Chapter 23 interior pages 291–296, including the opening vocabulary, static-data construction, ownership explanation, exercises, and walkthrough. The long candidate-root error message wrapped in the first walkthrough render; shortened only that shell message, checked the extracted block with `bash -n`, regenerated, and visually confirmed the final command fits. The program and output contract were unchanged; the previously successful walkthrough remains the execution evidence, with no fresh execution claimed for the message-only edit.

Updated the planning note's stale opening and next-action status. No compiler, library, or grader inputs changed during the retained campaign (job 5130, still running at this record). Whitespace checks passed. These are documentation/rendering checks, not independent review, reconstruction, or human acceptance.

## Retained Chapters 1–22 campaign completed

Serialized job 5130 completed with exit code 0. `/tmp/ch23-retained-current.log` contains every section COMPLETE marker and `COMPLETE all-retained-through-22`: `make test` (Chapters 1–15, both configurations), Chapter 20 native/I/O, retained Chapters 16–19 and inherited grammar checks, Chapter 21 floats, and both Chapter 22 public blocks. Compiler/library/grader inputs remained frozen throughout; documentation rendering and source audits did not rebuild them.

The wrapper's last two section labels were reversed: `ch22-peg` executed the full focused block, while `ch22-focused` executed PEG. Actual extracted commands and terminal receipts, not labels, establish coverage. Final receipts include six Release formatter lifecycle observations and 25/25 Chapter 22 PEG fixtures. Job 5186 verified all markers and a clean whitespace check. This cumulative evidence complements the Chapter 23 focused campaign 5119 and its separate PEG result; it is not independent review, reconstruction, or human acceptance.

Read-only audits during the campaign found no new discrepancy in static initializer emission, distinct type-recursion versus constant-dependency traversal, or the allocation grader's real-allocation control. The control requires positive allocation/cleanup for owned copies, not a fixed allocation count or a general leak claim. Independent code review is next; no reviewer or student has run yet.

The first reviewer launch was refused because the requested primary skill was missing or the wrong type; no child was created. Retried with explicit read-only review rules and no primary-skill override: `ch23-code-review-a` admitted in job 5189. This is the single code review, currently pending; no text reviewer or student has been launched. Current plan updated to reflect the terminal retained result and completed print audit.

## Single code review completed

`ch23-code-review-a` submitted one consolidated read-only review with no required correction and was stopped. It inspected the chapter/specification, changed compiler paths, public grader code and supplied receipts; it did not rebuild or rerun tests. Review evidence remains distinct from execution, reconstruction and human acceptance. Its audit covered canonical constant identity, dependency/type recursion, qualified accesses across phases, static address IR and emission, independent owned copying, and fixed-signature bit extraction. The useful distinction is that canonical identity, permanent backing lifetime and ordinary value ownership each need their own evidence; allocation-free borrowing alone certifies none of the others.

`ch23-text-review-a` was admitted (job 5219) for the single read-only text review. Public input freezing and fresh-student launch wait for that review and any justified teaching corrections. No student has run; no human acceptance is claimed.

## Single text review completed

`ch23-text-review-a` returned one consolidated read-only review and was stopped. Two required wording corrections were incorporated: the book index now assigns Chapter 23 static-data/bit prerequisites rather than float-formatting integration, and the Chapter 23 verification paragraph distinguishes the executed walkthrough program/assertions/cleanup from its later message-only edit, which received shell syntax checking but no re-execution. Neither correction changes behavior or grader expectations. The reviewer did not run commands or a reconstruction. No re-review was requested.

Lesson: scope summaries must follow the accepted chapter split, and an innocuous prose change must not be retrospectively described as exact-text execution evidence. Both single reviews are complete; fresh accepted-Chapter-22 student staging is next. Human acceptance remains pending.

## Fresh Chapter 23 reconstruction admitted

Both one-time reviews are complete; text corrections precede student staging. Fresh confined `ch23-student-a` admitted as job 5290. Read-only process imports are the new `ch23-student-inputs` bundle and existing offline .NET SDK only. Accepted Chapter 22 prerequisite is `700b93e614c8a9255a3c3c07e1fca4df882aab37`; archive contains 175 entries. Manifest hashes 420 files (archive and public teaching/graders/grammar/offline PEG assets). Staging checked for forbidden build/private artifacts and symlinks. No current target compiler/library, private notes/history, or earlier student solution supplied.

Student owns all candidate edits and required focused/retained execution. Parent owns public contract/setup clarification only. Node restrictions may require parent-run PEG against frozen student artifacts, explicitly recorded if used. No passing result or human acceptance yet. No additional reviewers authorized or needed. No source promotion, commit, push, installation or restart implied.

## Reconstruction audit and human acceptance

Bill explicitly approved Chapter 23 and its walkthrough, then authorized its
scoped commit. The same student ch23-student-a submitted and was stopped; no
passing-candidate rerun or candidate promotion occurred. Parent independently
recomputed all 420 original public-input hashes and all 574 final-manifest file
hashes: no mismatches. Inspected final focused 46-invocation and retained
144-invocation receipts, Make both-configuration terminal receipt, walkthrough
42/99 output and cleanup receipt, and path-only Makefile adapter diff.

Parent PEG setup first failed before any suite ran because the ten-suite list
contained nonexistent fixture paths. Public-command reconciliation established
twelve required suites, not a new acceptance gate. Corrected freeze-v2 contained
171 files. Parent job 5646 ran unchanged public harness/grammar with the frozen
student Release artifacts: counts 50,161,5,11,18,6,20,15,17,10,25,10, all exit 0.
All original and staged hashes remained unchanged before and after. DLL SHA256:
e48f38cf27b1982308cba10b9b6b02209eb495f79f35bb94c228ad3e2a1d352e.

Setup assistance also included the path-only Makefile adapter; no grader logic or
expected outputs changed. Student corrected its own stale checkpoint assumptions.
A transient conflicting source-search observation was not reproduced: independent
frozen-file checks agreed, original cause unknown, incident evidence retained.
Failed and cancelled intermediate attempts remain failures, not claimed passes.
Human acceptance is separate from these automated results and is now explicit.
No library port, cheat sheet, unrelated roadmap or scratch files belong to this
chapter commit; no push or installation is authorized.
