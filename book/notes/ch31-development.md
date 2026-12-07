# Chapter 31 development — static capabilities

## First structural requirement slice

Chapter 31 remains incomplete; Bill authorized committing this bounded increment. No broad campaign, review, student trial,
installation or publication has been performed. Only short focused checks are authorized.
Chapter 30 is committed; its human walkthrough remains deferred.

`CheckSignature` now validates named `where T: Contract` requirements after ordinary
concrete signature construction, within its existing recursion/failure guard.
Contracts currently describe one plain participant type with bodyless ordinary methods.
Matching resolves existing concrete methods with canonical parameter/result types,
reference and read-only modes, and ordinary visibility. It neither injects interface
members nor constructs a relationship instantiation. Generic method templates and
generator methods cannot satisfy this ordinary-method slice. Unsupported shapes are
explicitly refused rather than silently ignored.

Requirement types resolve in an ephemeral scope parented under the contract's lexical
scope, with an ordinary `SymbolKind.Type` substitution. `finally` destroys that scope.
It must not be parented under the caller specialization: scope destruction there can
retire the entire specialization. Concrete calls continue through ordinary method
resolution; no dispatch table, persistent satisfaction cache or new ownership model
was introduced.

## Checks and failures

- Baseline `ch31-baseline-b.log`: all four original cases rejected unsupported Where.
- First edit preflight refused an inaccurate branch anchor; no source was written.
- Initial build exposed stale API assumptions (unit, constructor mutability, return
  metadata). Corrected against current source, without adding duplicate model state.
- Bare contract names require normal visible lookup, not the qualified-only resolver.
  Before that correction, all negative cases shared the lookup failure; their apparent
  success did not prove their intended refusals.
- Parser interface/class members are flat children, not trailing Block nodes. Corrected
  the traversal rather than weakening shape validation.
- Job 2963 exited zero: first one execution and three refusals passed.
- Reference fixture initially used println(u64), an invalid fixture output call. Replaced
  it with interpolation; this was not a capability implementation failure.
- Job 2973 exited zero: `graders/ch31/static_capabilities.py` passes two executions
  (native O0 and O2) and four compile refusals. `/tmp/ch31-modes-tests-c.log` is the
  focused receipt. The ref-mode execution mutates caller storage and prints 7 twice.
- Release build `/tmp/ch31-modes-build-b.log` succeeded with zero warnings/errors.
  `git diff --check` passed after the six-case boundary.

## Next checks and boundaries

Still pending: stronger refusal reason assertions, const/aggregate parameter cases,
visibility across modules, empty/unsupported contract shapes and temporary-scope cleanup
review. The first slice does not implement type-parameter annotations, built-in
Equatable/Comparable/Hashable rules, adapters, structural bindings on generic nominals,
or runtime dispatch. Do not claim the complete chapter or specification is implemented.

Lesson: reconstruct matcher behavior from actual syntax and semantic APIs. Recalled
names and tree shapes were inaccurate here. Builds expose API errors; positive behavior
and reason-specific negative checks are separately needed to establish admission.

## Borrow modes and imported visibility

Expanded focused coverage without compiler changes: `static_capabilities.py`
now passes four executions at native O0/O2 and six intended refusals (job 2990,
`/tmp/ch31-borrow-modes-b.log`). Read-only scalar references and default writable
aggregate borrowing are exercised; the aggregate case observes mutation in the
caller. The first const-reference fixture incorrectly omitted explicit `ref` at
call sites and failed LYC325; corrected fixture syntax, not compiler policy.

New `visibility.py` creates a disposable real imported module. Its public
qualified contract/implementation executes with exact output; a private matching
method rejects LYC303 (job 3000, `/tmp/ch31-visibility.log`). Both cases passed.
No installed library changes, rebuild, broad campaign, or chapter completion is
implied. Working-tree whitespace check passed after these additions.

## Static-operation boundary investigation

A focused exploratory static-class requirement failed before constraint matching:
`value class Key { func code(value: u64) -> u64 { return value } }`
is rejected by the existing class receiver validator with LYC306. The saved
receipt is `/tmp/ch31-static-baseline.log` (job 3028, exit 1). Its four existing
execution cases and seven refusals passed, but the new static execution failed;
that is not a successful static-capability test. The exploratory static-class
cases were removed from the active grader, restoring the previously verified
four execution/six refusal cases; the separate visibility grader remains one
execution/one refusal. No compiler source was changed in this investigation.

The matcher already handles typed parameter zero; the initial suspicion that it
universally required `self` was incorrect. An exact-anchor edit preflight refused
without writing or building. Inspection of `ValidateFunctionReceiver` confirms
struct methods may omit `self`, whereas class methods require it. Supporting
static class/primitive capability operations therefore needs deliberate scope
and implementation, not a relaxed matcher. Type-parameter annotations are also
still rejected and stripped from concrete specialization clones; removing their
admission guard alone would silently skip checking. Both remain explicit gaps.

## Approved mutable-borrow struct receivers

Bill approved plain struct self borrowing mutable storage by default. Static
receiverless functions remain supported. Class self remains a handle. Explicit
self:ref P and self:const ref P retain explicit acquisition syntax. The spec,
Chapter 10, Chapter 19 Status descriptions and cheat sheet now teach this rule.

ParameterType marks implicit struct self as a reference. Method checking permits
ordinary call syntax and validates writable existing storage. Lifetime analysis
selects ordinary storage rather than assuming a ref operand, and tracks computed
receiver owners for post-call cleanup. Existing BorrowArgument lowering handles
this without new IR or ownership state. Structural capability requirements derive
the same receiver mode for concrete structs. Separate-body matching preserves the
implicit-versus-explicit receiver distinction despite equal resolved ref modes.

Release build passed without warnings. Job 3102 exit 0:
- /tmp/ch31-struct-method-regressions-b.log: 11 execution cases at O0/O2 and
  20 refusals from existing struct-method and separate-body tests.
- /tmp/ch31-struct-receiver-tests-c.log: eight executions at O0/O2 and eight
  refusals, covering mutation, explicit-copy independence, later in-place update,
  fresh receiver, constrained struct mutation, readonly refusal and invalidation.
Job 3115 exit 0:
- /tmp/ch31-status-smoke.log: two Status executions at O0/O2.
- /tmp/ch31-receiver-visibility.log: one execution at O0/O2 and one refusal.

The old snapshot case explicitly copies into a local. Obsolete refusal of explicit
ref acquisition for plain self became a positive compatibility case. Explicitly
annotated receiver call requirements remain tested. Full suites/Debug were not
run; these are selected focused Release checks, not broad certification.

Failures: exact-anchor preflights prevented writes, but later prose scripts saved
one file before a subsequent assertion; partial edits were acknowledged. Initial
build used a nonexistent type-kind member and wrong WritableRoot invocation.
New fixtures initially used unsupported += and an undefined Python constant.
The first retained run exposed both unsupported (copy p).method() expression shape
and incorrect acceptance of a separately annotated receiver body. Teaching now
uses a copied local, and signature matching was corrected before the passing run.
Logs are retained. No commit, installation, broad campaign or student trial.

## Authorized incremental commit

Bill authorized committing the current changes after confirming the specification update. The scope includes the initial static-capability slice, the approved struct-receiver default, focused graders, and synchronized teaching. This is not Chapter 31 completion. The recorded focused Release receipts remain the evidence; no additional broad campaign, review, student trial, installation, or push was performed.

## Static struct requirements and concrete type-binding calls

Bill reported pushing commit 94841ae and authorized resuming capability work.
A new static-struct requirement exposed two independent gaps. Both receiver/static
mismatch fixtures were accepted because aggregate parameters and implicit struct
self now have equal canonical types and borrow modes. Matching now compares whether
parameter zero is named self before comparing types and modes. This adds no state.
The positive initially failed at T.code: static member hinting and checking accepted
only direct Struct symbols, not existing Type bindings to the same declaration.
Both paths now follow Type.Declaration only for concrete structs and retain ordinary
member visibility and instance-call rules. No static class support was added.

The original failing baseline is /tmp/ch31-static-struct-baseline.log. The isolated
matching fix passed nine executions and ten refusals in
/tmp/ch31-static-receiver-tests.log (job 3134 terminal zero). The restored T.code
execution plus all nineteen cases passed with native O0/O2 executions in
/tmp/ch31-static-binding-tests.log (job 3142 terminal zero); its Release build had
zero warnings/errors in /tmp/ch31-static-binding-build.log. Repeated exact-anchor
preflights refused before writing; no failed preflight was treated as verification.
No Debug/broad campaign, review, student trial, installation, or new commit occurred.

## Qualified structural requirement declarations

Implemented the specification's direct `func T.method(...)` form alongside
`class T { func method(...); }`. Both feed the same transient requirement list
and existing canonical signature/visibility matcher; no member injection,
wrapper, dispatch table, or persistent ownership state was added. Early template
validation checks participant qualification, ordinary bodyless signatures, and
duplicate member names, including duplicates across the two spellings.

The baseline `/tmp/ch31-qualified-baseline.log` rejected direct functions with
LYC306 in early template validation, before structural satisfaction. Several
literal-anchor preflights refused without writing; the final edit targeted the
actual extracted `CheckStructuralInterface` and its `substitutions` scope.
Release build `/tmp/ch31-qualified-build.log` passed without warnings/errors.
Job 3168 exited zero: `/tmp/ch31-qualified-tests.log` records 10 execution cases
(native O0/O2) and 11 intended refusals. Job 3173 exited zero: two additional
refusals reject a supplied requirement body and mixed-spelling duplicate.
Only a redundant comment was removed after that build. No broad tests, review,
chapter completion, commit, or installation is claimed. Inheritance, primitive
capabilities, adapters, and static class methods remain outside this increment.

## Structural capability inheritance

Implemented the existing `extends Base<T>` spelling for the single-participant
structural slice. Template admission validates the application shape. Concrete
satisfaction resolves the base visibly from the derived contract's lexical scope,
substitutes its argument, and recursively checks the base before local methods.
Requirements remain attached to their original declarations; no injected members,
runtime dispatch, persistent cache, or copied signatures were added. A transient
active-contract path rejects inheritance cycles with LYC303. Each temporary
substitution scope retains its existing finally cleanup. Cycles are checked when
satisfaction is requested, not by a whole-program audit of unused contracts.

The first three-case baseline rejected Extends with LYC306 before matching
(`/tmp/ch31-inheritance-baseline.log`). Several exact-anchor preflights refused
without writing; one applied build exposed the nonexistent ChildrenOfKind helper,
replaced with ChildCount/ChildAt traversal. Corrected Release build was clean;
first inheritance execution and both refusals passed (job 3200). Expanded focused
run job 3202 exited zero; its complete receipt is
`/tmp/ch31-inheritance-full.log`. Coverage includes an empty derived contract,
a multi-level chain with renamed participant binding, missing inherited method,
unknown base, wrong base arity, and cycle refusal. No broad campaign ran.

Corrected the specification's stale Additional syntax coverage summary from
value self to the already-approved mutable borrowing receiver rule. This is not
a new receiver decision. Primitive capabilities, adapters, defaults, and broader
multi-participant structural checking remain outside this implemented slice.

### Function type-parameter annotations

- Added the specified `T: HasCode` shorthand for generic functions, for both explicit and inferred specialization. Concrete clones omit generic parameter syntax, so satisfaction reads the original template through the existing specialization relationship and checks its concrete bindings; no copied annotation state or registry was added.
- Annotation and `where` contract names now share visible lookup/access checking through `CheckNamedStructuralContract`. Nominal annotations remain explicitly unsupported: their completed-member/recursive-discovery admission boundary has not been implemented.
- Baseline `/tmp/ch31-annotations-baseline.log` rejected all four new cases with Unsupported TypeParameter. The first build exposed a nullable Template access; explicit optional template traversal corrected it. Release build `/tmp/ch31-annotations-build-b.log` passed with zero warnings/errors.
- Job 3233 exited zero: `/tmp/ch31-annotations-full.log` records 14 execution cases at O0/O2 and 19 intended compile refusals. This includes explicit/inferred annotation execution, missing-method and unknown-contract refusals, plus all prior focused capability cases.
- Job 3238 exited zero: `/tmp/ch31-annotations-visibility.log` records two public-import executions at O0/O2 and two private-method refusals, covering both where and qualified annotation spellings. No broad campaign, review, student, commit, push, or installation.

## Combined constraints

Verified comma-separated requirements (`where T:HasCode, T:HasMore`) and
annotation plus where (`T:HasCode` with `where T:HasMore`) against the unchanged
Release compiler. Both obligations are enforced independently: two executions
(native O0/O2) and four intended LYC303 refusals passed. Owning job 3252 exited
zero; receipt `/tmp/ch31-combined.log`. No compiler change or broad rerun.
The public fixture inventory now has 16 executions and 23 refusals; this six-case
run does not claim a new full-inventory run. Constraints accumulate rather than
replace one another.

### Primitive equality: first executable slice

Bill approved standard primitive capability operations through ordinary method syntax,
with composite receivers retaining mutable borrowing. User-defined primitive extensions
and sorting are outside this increment. Bill subsequently authorized continuation through
chapter completion or a consequential design decision; the no-broad-tests boundary remains.

Canonical scalar types now strongly own builtin member scopes, with scope.TypeOwner as
the reverse link and analysis as the other owner. Construction registers both ends with
rollback; either teardown path detaches before destroying symbols. A single ordinary
function symbol and parameter scope defines each integer/Boolean equals signature.
Structural satisfaction, method calls and emission share that selected symbol. No
capability-name recognition, runtime dispatch table or injected user members was added.

The public custom-named SameValue contract first rejected both primitives at the expected
missing-member boundary (/tmp/ch31-primitive-baseline.log, job3276 exit1). The first clean
build exposed a lifetime-analysis crash: it did not count the implicit primitive receiver,
so formal/actual parameter offsets disagreed. Checking, lifetime and lowering now recognize
the same type-owned receiver scope; scalar operands remain values. PrimitiveEquals emits
ordinary scalar equality from already-sequenced operands.

Job3335 exited0: warning-free Release build (/tmp/ch31-primitive-build-c.log), two execution
cases at native O0/O2 plus one intended result-signature refusal
(/tmp/ch31-primitive-tests-c.log). This does not certify floating-point equality, remaining
standard operations, or the full chapter suite. The first failed build and crash receipts
remain preserved. Repeated all-files preflight refusals made no writes; successful patch
application was followed by explicit build/API corrections. No commit/push/install or
broad test campaign occurred.

### Primitive equality and ordering continuation

- Added direct equality calls with observable receiver/argument producers: each
  prints once, receiver before argument. Added f32/f64 signed-zero equality and
  direct/generic NaN inequality. The initial f32 fixture used an f64 literal;
  corrected it to an explicit conversion rather than changing narrowing rules.
- Float canonical types now expose the same selected equality builtin as integer
  and Boolean types. Native equality preserves IEEE behavior; this does not
  supply floating ordering or hashing.
- An exploratory integer `compare -> i32` implementation followed stale recalled
  signatures. Current specification inspection showed `less -> bool`, including
  Boolean ordering. Removed the exploratory operation and replaced it with
  `PrimitiveLess`, using relational comparison without subtraction/overflow.
  Integer extremes and Boolean false-before-true behavior are tested; floating
  ordering remains an intended refusal. Current source, not recalled summaries,
  is authoritative for these operation names and signatures.
- Terminal job 3358 exited zero: warning-free Release build and full short
  Chapter 31 suite, 22 execution cases (native O0/O2) plus 25 intended refusals.
  Logs: /tmp/ch31-less-build.log and /tmp/ch31-less-tests.log. Earlier exploratory
  comparison pass is not evidence for the corrected API; corrected suite reran.
  `git diff --check` passed. No broad tests, installation, commit, or acceptance.
- Still pending: standard declarations, `get_hash`, numeric `zero/one/add/mul`,
  further supported-shape/ownership review, teaching and normal chapter reviews.
  Numeric methods must reuse ordinary checked/unsafe arithmetic behavior; static
  primitive operations need type-valued call resolution, not an inserted self.

### Primitive numeric instance operations (bounded continuation)

Added canonical scalar builtin `add` and `mul` signatures for integers and floats,
not Boolean. Both ordinary operator IR and the selected builtin calls now use the
same local `ScalarArithmetic` emission helper. Existing floating, wrapping, and
safe/unsafe integer arithmetic bodies are preserved; casts, shifts, bitwise and
comparisons remain outside that extracted tail. No synthetic IR or second signature
registry was introduced. Static `zero`/`one` and standard declarations remain pending.

Release build `/tmp/ch31-arithmetic-build.log` exited zero with no warnings.
Focused `/tmp/ch31-arithmetic-tests-c.log` exited zero: two executions at native
O0/O2 (integer, f32/f64 generic arithmetic plus direct integer calls) and one intended
Boolean structural refusal. Initial fixture attempts incorrectly returned i32 from
main and chained computed-result member calls; corrected to unit main and named
intermediates, without expanding language syntax. A harness alias error preceded
those compiler checks. Exact-anchor preflights refused drafts before any writes;
only the successful final edit changed source.

Added retained `graders/ch31/arithmetic.py`, reusing the public Chapter 5 runner,
for ordinary-operator regression and exact addition/multiplication overflow checks.
Initial overflow expectations omitted `LYR001:`. An attempted receiver-column
correction was also wrong: the diagnostic uses the method token. Restored that
column and included the complete diagnostic; final rerun receipt is pending below.
No full Chapter 31 rerun, broad campaign, installation, or commit at this boundary.

Final safety receipt: `/tmp/ch31-arithmetic-safety-c.log`, owning job 3402 exited
zero: all three cases passed at native O0/O2, including exact exit 1, empty stdout,
LYR001 diagnostic and main stack frame for both overflows. Earlier safety failures
were fixture-contract mistakes, not acceptance of arbitrary runtime failures.

### Constructor walkthrough correction and numeric identities

Bill identified that Chapter 30's walkthrough constructed owned Nodes without
passing their Graph. Corrected Node(graph, value) initializes its value and calls
`graph.nodes.append(self)` inside the constructor; main no longer performs delayed
initial attachment. Removal and reattachment remain deliberate demonstrations.
The extracted revised walkthrough compiled and executed with the current Release
compiler: exit zero, exact two expected lines, empty stderr (job 3421). This is an
author check, not a claim that Bill performed the revised walkthrough. Passing
behavior had missed a constructor ownership teaching defect.

Canonical numeric member scopes now declare receiverless zero/one builtins for
integer and floating types, not Boolean. Type-valued semantic lookup supports both
concrete scalar names and generic type bindings; selected zero-parameter symbols
use existing static lifetime/lowering paths without receiver insertion. Emission
returns typed constants. Release build passed without warnings (job 3423).
First focused run passed both O0/O2 executions and Boolean refusal; the instance-
through-type refusal correctly produced LYC304, while its fixture expected LYC329.
Corrected that diagnostic expectation; rerun receipt pending. Several preflight
anchor failures wrote no compiler files; no build success was inferred from a
shell receipt whose trailing existence check masked a preflight failure.

Identity rerun job 3427 exited zero: two executions at native O0/O2 and two
intended compile refusals (`/tmp/ch31-identities-tests-b.log`). No full Chapter 31
rerun after arithmetic/identity changes yet; no broad campaign, installation or
commit performed.

### Scalar hashing — focused follow-up

Added a canonical `get_hash(self) -> u64` builtin for integer and Boolean types,
using unsigned conversion (signed negatives convert modulo 2^64). This satisfies
the equality/hash law but is not a claim of collision freedom or well-mixed table
hashing. Float hashing remains unavailable. Signatures live in the existing
canonical type-owned member scopes, with no second registry.

Release build: zero warnings/errors (`/tmp/ch31-hash-build.log`). Focused public
fixtures: all eight integer widths plus Boolean execute at O0/O2; float structural
hashing rejects with LYC303. Owning job 3442 exited zero (9 executions, 1 refusal;
`/tmp/ch31-hash-tests.log`). These check direct/generic agreement and repeated-value
consistency, not distribution. No full-suite rerun or byte-array implementation is
claimed at this boundary.

## Byte-array equality: first borrowed-buffer slice

Canonical `[u8]` owns an `equals` symbol whose self and other parameters use the
ordinary aggregate borrow convention. Structural implicit-self matching now uses
AggregateStorage rather than a struct-only test. The generated native helper
checks lengths first, handles empty buffers without passing null to memcmp, and
compares all bytes (including embedded zeros). No ownership is transferred.

Initial call admission rejected arrays. An overly broad correction intercepted
existing array operations such as resize; admission now selects this path only
for a member actually registered in the canonical scope, preserving the existing
array-operation path. A readonly signature-field assignment failed the build and
was corrected to constructor isReference arguments. Subsequent build failure due
to a wrong local identifier did not run tests; old test logs were not new evidence.

Owning job 3489 exited zero: warning-free Release build and two focused public
executions at O0/O2, covering custom structural satisfaction, direct calls, empty
buffers, differing lengths, embedded zeros and changed content. Receipts:
/tmp/ch31-bytes-build-d.log and /tmp/ch31-bytes-tests-d.log. Whitespace check passed.
This is not temporary-owner cleanup evidence, a full focused-suite rerun, or byte
ordering/hashing support. Those remain pending; no Chapter 31 commit was made.

### Byte capability follow-through

Added temporary-array equality coverage: returned buffers are evaluated once, left
then right, and remain usable during the borrowed comparison. The check does not
measure allocation reclamation. Added unsigned-byte lexicographic `less`, using
`memcmp` over a nonempty common prefix then length; empty buffers avoid null
pointer library calls. Added exact-byte FNV-1a `get_hash`, with defined unsigned
wraparound, no normalization or ownership transfer. This internal algorithm is
not a cryptographic guarantee or a public fixed hash-value contract; collisions
must still be resolved using equality.

Release build `/tmp/ch31-byte-hash-build.log` succeeded. The six byte execution
cases in `/tmp/ch31-byte-hash-tests.log` passed at native O0/O2, covering generic
and direct calls, temporary arguments, empty buffers, prefixes, embedded zeros,
unsigned high bytes, and equal-content hash consistency after mutation. Earlier
comparison-only run also passed five cases. These are focused checks, not a full
Chapter 31 rerun or a lifecycle leak measurement. No broad campaign was started.

## Public standard contracts

Added ordinary public declarations in `stdlib/core.ly`: `Equatable`,
`Comparable : Equatable`, `Hashable : Equatable`, and `Numeric` (no base).
The current specification, not the compressed checkpoint, establishes Hashable's
inherited equality obligation. No name-based compiler satisfaction rule was added.
The build copies this source beside the compiler through the existing library rule.

The focused standard-contract runner passed three executions at native O0/O2
(integer, bytes, float) and three refusals (hash without equality, float hashing,
float ordering), terminal exit zero. Evidence: `/tmp/ch31-standard-build.log`
(warning-free Release), `/tmp/ch31-standard-tests-b.log`, job 3514. Initial
harness setup used `NEGATIVE` instead of the actual `NEGATIVE_CASES` and text
rather than byte stdout expectations; corrected before this successful run.
The exact-content edit preflight initially refused the stale core placeholder
without changing files. This is setup history, not a language failure.

The complete short Chapter 31 static/visibility/arithmetic check was launched
serially against fixed inputs as job 3515; its combined result is pending here.
No broad-language campaign, installation, commit, or human Chapter 31 acceptance
is implied. Construction teaching and normal chapter review remain unfinished.

### Complete focused Chapter 31 receipt

The static grader passed 44/44 executions (native O0/O2) and 32/32 compile
refusals; visibility passed 2/2 executions and 2/2 refusals. Job 3515 then exited
2 because the final command used a nonexistent `arithmetic_safety.py` filename;
that was a launch failure, not a failed arithmetic test. Preserved both passing
stages and ran only the missing stage with its actual `arithmetic.py` filename.
Job 3524 exited zero: all three arithmetic cases passed at O0/O2, including exact
safe-overflow diagnostics. Compiler/library inputs were unchanged between stages.
Logs: `/tmp/ch31-focused-static.log`, `/tmp/ch31-focused-visibility.log`, and
`/tmp/ch31-focused-arithmetic-b.log`. The original final-stage launch error remains
in `/tmp/ch31-focused-arithmetic.log` rather than being overwritten.

Reproduce from repository root with the SDK and DLL as separate arguments:

```sh
python3 graders/ch31/static_capabilities.py "$DOTNET" "$LYRIC_DLL"
python3 graders/ch31/visibility.py "$DOTNET" "$LYRIC_DLL"
python3 graders/ch31/arithmetic.py "$DOTNET" "$LYRIC_DLL"
```

This completes the focused implementation baseline, not the chapter: construction
teaching, source review, and human walkthrough remain; no broad suite or student
reconstruction was performed. Lesson: preserve passing stage receipts and repair
only the missing launch; do not rerun successful tests to hide orchestration errors.

## Construction draft and author walkthrough

Added `book/chapter-31.md`, a scoped canonical-type/member-scope relationship figure and inventory, and current-status updates in the spec, cheat sheet, book index, and roadmap. The chapter explains specialization constraints, declaration-site substitutions, visibility, receiver/reference matching, inheritance, canonical builtin signatures, shared arithmetic policy, byte semantics, and evidence limits. Historical diagram extraction manifests were not regenerated.

Rendered the scoped figure with Graphviz and inspected its PNG: labels and the hollow one-slot arrowhead are readable. This is a figure inspection, not a full printed-book layout check. The new relationship inventory explicitly accounts for the existing analysis co-owner without duplicating its Chapter 4 edge.

Author walkthrough: job 3538 executed the extracted program and verified exit zero, exact `7 true\n`, and empty stderr. Job 3542 executed the published shell block with the local SDK, then substituted `next(true)` and checked exit 1, empty stdout, and the intended LYC303 missing-structural-method diagnostic; disposable files were removed. Human walkthrough remains pending. No compiler changes or additional broad tests occurred during this drafting boundary.

Documentation preflight attempts refused several stale anchors before writes; final job 3553 applied all five status edits and passed `git diff --check`. Construction draft still needs source/contract review, normal independent reviews, and a separately authorized student trial. Chapter 31 remains uncommitted.

### Construction audit: explicit receiver acquisition

Source-to-prose audit found that receiver identity and canonical reference modes
were checked, but explicit receiver acquisition syntax was not. A disposable
three-case baseline accepted an explicit requirement with an implicit method;
the reverse mismatch failed only later in the generic body with LYC325. Matching
explicit receivers executed correctly. This contradicted the documented rule
that structural satisfaction preserves the call contract.

The matcher now compares receiver annotation presence separately when parameter
zero is self; builtin receivers remain implicit. Retained regressions cover both
mismatch directions (LYC303) and a matching explicit-reference execution. Release
build has zero warnings/errors; job 3566 exited zero with all three cases passing
(execution at O0/O2). Logs: /tmp/ch31-receiver-build.log and
/tmp/ch31-receiver-fixed.log. Full short static suite rerun is pending separately.
No broad tests, student trial, commit, or installation was performed.

Lesson: canonical storage/reference facts do not fully describe receiver call
syntax. Inspect and test both, rather than inferring one from the other. An early
audit statement that the old receiver-identity check already covered this was
incorrect; the executable baseline and fresh shell source established the gap.

Post-audit static suite: job 3567 exited zero; 45/45 execution cases and
34/34 intended compile refusals pass. Executions cover native O0/O2.
Log: /tmp/ch31-post-audit-static.log. This supersedes the pre-fix static
counts, not the explicitly unperformed broad cumulative checks.

Post-audit remaining focused checks: job 3574 exited zero. Visibility
passed two executions and two intended refusals; arithmetic passed its
three O0/O2 cases. Logs: /tmp/ch31-post-audit-visibility.log and
/tmp/ch31-post-audit-arithmetic.log. All three Chapter 31 graders now
refer to the receiver-acquisition-fixed Release compiler. One read-only
consolidated code review is underway; no review result is claimed yet.

### Consolidated code review

The single code reviewer completed and was stopped. It reported no demonstrated functional defect and requested readable formatting in builtin emission/lowering. Misindented builtin emission was corrected with a whitespace-insensitive before/after check proving no token change. The inspected IR lowering predicate was aligned; the reported Lowering directory does not exist. The review summary also incorrectly excluded Boolean ordering and described unsafe arithmetic coverage: actual source supplies Boolean less, and arithmetic.py covers an operator regression and two safe overflow failures, not unsafe execution. Those summary claims were not adopted. No reviewer rerun was requested. Focused behavioral receipts precede this whitespace-only correction; broad regression, lifecycle leak testing, reconstruction and human Chapter 31 acceptance remain unperformed.

### Single text review completed

The consolidated text reviewer found no required corrections or requested preferences. It checked construction teaching, exact contracts, public grader commands, lifecycle explanations and evidence limits against current source. Both reviewers are stopped; no re-review was requested. Chapter 31 is ready for human reading and walkthrough, not declared accepted or reconstructed. The focused baseline is 45 executions and 34 refusals in static_capabilities.py, two executions and two refusals in visibility.py, and three arithmetic cases, with execution cases at O0/O2. No broad campaign, student reconstruction, commit, push or installation was performed.

### Human acceptance and authorized local commit

Bill reported that Chapter 31 and its walkthrough look good and explicitly requested the commit. Human chapter/walkthrough acceptance is recorded. Single code/text reviews and the focused post-audit receipts above remain the verification basis; broad cumulative tests, student reconstruction and allocation-leak experiments were not performed. Commit preparation corrected two remaining emitter indentation lines with a non-whitespace identity check and synchronized acceptance/status prose; no behavior changed. Scratch files are excluded. No push or installation was performed.
