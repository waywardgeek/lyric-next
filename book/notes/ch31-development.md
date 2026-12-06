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
