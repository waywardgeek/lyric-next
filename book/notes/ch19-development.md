# Chapter 19 development — error propagation

## Agreed scope

Bill approved ordinary fallible functions, Status, Result<T>, Result<unit>, ?,
Err(OK) enforcement, and mandatory handling. Fallible constructors remain part of
the language design but are explicitly deferred beyond this chapter. They require
partial-object failure cleanup and are not silently included in this increment.
No reviews, student reconstruction, commit, installation, or publication has been
performed for Chapter 19.

## Compact Status and shared propagation

Bill emphasized success-check efficiency and proposed counted error details.
We agreed Status is a nullable counted handle to immutable non-OK code/message
information: production SoA uses 32 bits and zero for OK, AoS retains pointers,
and runtime-debug retains its existing identity representation/sentinel. Success
requires no error allocation or details access. Result<T> keeps the ordinary tag,
Ok ordinal zero, and a payload whose size depends on T and alignment. No universal
64-bit Result size or measured speedup is claimed.

This explicitly supersedes the earlier Result<unit>-only propagation policy.
Status? yields unit on success; Result<T>? yields T. Failure propagates the same
status into either enclosing Status or Result<U>, with ordinary cleanup and no
message deep-copy merely for propagation. Both types require handling; explicit
let _ discard remains permitted. Bare return/fallthrough succeeds in Status and
Result<unit> functions. Err(OK) remains invalid. Canonical library identity, not
name or structural resemblance, controls special behavior. Factory spelling and
how compiler/library declarations are connected remain implementation work.

## Investigation and current evidence

Compile-only probes against the existing Debug compiler accepted an ordinary
generic Result-shaped enum and implicit success wrapping. Postfix ? was rejected
as unsupported. Ignored calls and unused Result bindings were accepted. Unit enum
payload checking blocked Result<unit> before fallthrough could be tested. These
are baseline observations, not Chapter 19 implementation or execution passes.
Existing return/lifetime paths offer cleanup infrastructure; sharing it does not
itself establish propagation correctness.

The authoritative specification was updated in place at Bill's request, including
Status representation, both propagation operand types, both enclosing result types,
mandatory handling, success fallthrough, and mode-specific conformance checks.
An exact-anchor preflight failed before writing; the corrected edit succeeded.
No compiler or grader changes accompanied this specification update.

Lesson: preserve the distinction between a compact Status and a Result carrying
an arbitrary success payload. Also keep success-path representation separate from
error-path ownership; a cheap branch does not prove cheap propagation.

Next: implement and grade the canonical library representation and unit success
payload, then shared propagation/cleanup, invariants and handling checks. Develop
personally with Bill before writing the full construction chapter.

## Standard-library loading increment

Bill approved `stdlib/` repository source, logical package std, source copied beside
the assembly/apphost, cwd-independent adjacent discovery, and explicit missing-library
failure. Semantic commands use the library; token/syntax inspection do not. No
installed compiler was changed. Compiler/Common owns the optional LoadProgram library
root contract and immutable SourceModule.IsStandardLibrary role. The existing loader
uses its local admission map/queue and compilation-owned two-way source/module graph;
there is no second persistent registry. Library imports use the library root, user
imports keep the program root. Conflicting directory admission roles are refused.

Root semantic lookup finds canonical public root-std declarations through FindPackage,
without copied bindings. Access retains declaration-site privacy, lifetime checks,
and same-analysis/module ownership. The std package family is reserved to admitted
library source. Post-collection top-level collision checking closes the ordering gap
where bodyless user declarations are collected before ordinary library declarations.

The first real integration failure was entry selection: admitting library source first
made Sources[0] name std rather than the program. Entry syntax and package inference
now select the first non-library source; empty programs retain the <program> diagnostic.
A partial first fix changed syntax selection but left Sources[0].Package and therefore
still failed. Corrected both consumers; the positive CLI grader then passed.

Several exact-anchor preflights failed before writes because guessed names differed
from actual APIs. An initial shell enabled fail-fast after the failed edit and built
unchanged source: not new-feature evidence. Subsequent edits used fail-fast and all
anchors before writes. Later compile errors were an imagined SyntaxNode.SourceFile,
private Packages access, and nullable links; corrections use a temporary entrySource,
existing FindPackage, and nullable relationship traversal rather than widening access.
The initial grader used --syntax instead of --inspect-syntax; corrected from the driver.
An initial retained invocation used the wrong discovery.py interface and stopped before
package tests; the corrected named-option invocation passed.

Terminal receipts: Debug new CLI 13 checks including C -O0/-O2 job3492; corrected
retained job3493 exit0 discovery4 and package127+2C; Release build zero warnings/errors
and all13 CLI checks job3494 exit0. Negative diagnostic probes were converted into
exact retained assertions before these passes. No full cumulative run yet. Existing
rollback checks cover the old loader path; library-specific rollback/retry remains
next, before error-library representation. No worker/reviewer/commit/install involved.

Lesson: library admission changes source ordering, so entry provenance must be explicit.
Also preserve one authoritative symbol and existing declared operations: package lookup
must not bypass private collections or duplicate library declarations into each scope.

### Library rollback and ordinary unit payloads

Library-specific lifecycle observer job3501 passed three Debug source-compiled
scenarios: parse failure, missing imported directory, and conflicting root roles.
Each failure empties both graph collections; the same compilation retries with
exact expected source/module memberships and role flags. Python owns assertions;
the adapter uses actual operations and destroys compilation in finally. No new
compiler inspection API was added. This is not a complete destruction audit.

Unit enum baseline job3521 rejected both ordinary and generic fixtures with
LYC306 VariantField. ResolveEnumFields' local ValidatePayload omitted unit from
scalar admission although the existing emitter already represents it as ly_unit.
Added canonical unit to that predicate, without relaxing other storage rules;
updated its union-policy comment. A first mutation script used a guessed helper
name and stopped before changing the predicate or building. The subsequent exact
edit built and job3528 exited zero: two positive cases at C O0/O2, followed by
197 enum executions and 168 specified rejections. This is Debug default-mode
coverage, not Release or a full cumulative pass. No propagation/result-discard
support exists yet. Cleanup-empty/default machinery was not changed.

Next: ordinary library declarations for fixed codes, private counted immutable
error details, public Status and Result. Proposed Status representation is a
one-field struct holding nullable details; verify actual SoA sizeof before making
a size claim. Canonical compiler identity must come from admitted std declarations,
not spelling/shape. No library implementation or representation proof yet.

## Ordinary error-library values and measured Status size

Added stdlib/errors.ly: fixed StatusCode enum, private counted ErrorDetails,
public one-field Status, explicit status_ok/status_error factories and public
query functions, plus ordinary generic Result<T>. Returned message arrays copy
normally; callers cannot mutate stored details through the public API. Error
factory asserts a non-OK code. Compiler enforcement of canonical Result.Err(OK),
propagation, and mandatory handling remains unfinished.

Initial unnamed enum payload syntax failed LYC201; named value/error payloads
corrected it. Public API then checked. Two retained status_values cases passed
Debug compiler in all four layout/debug combinations, each C -O0/-O2 (jobs3540,
3545). Actual generated-C size assertion proves Status is four bytes in production
SoA at both optimization levels. No Release or new cumulative claim here.

Efficiency lesson: generated status_is_ok compares its stored handle locally,
but ordinary by-value calls also copy/drop Status and can touch failure reference
counts. Propagation must use direct handle/tag testing, not this query helper.
No speed or RC-elimination claim follows from the size result. Runtime-debug
identity representation remains unchanged. No special enum packing introduced.

### Canonical fallible identity queries

Added shared `SemanticTypes.IsStatus` and `ResultValueType` queries. They use
live canonical declarations in the admitted `std` package; concrete Result types
follow their specialization template and binding, not spelling or payload shape.
There is no cached library-symbol registry. Debug build passed. Independent
`graders/ch19/fallible_identity.py` builds the real compiler in an offline probe
and passed five observations: Status identity, Result<i32> payload identity,
Result<unit> payload identity, unrelated/lookalike controls, and retired types.
Initial adapter used a nonexistent Unit type-kind member; corrected it to compare
against an ordinary unit function's canonical return type. This was a probe setup
failure, not a compiler rejection. These queries do not yet implement propagation,
mandatory handling, Err(OK) protection, or validate a replacement library's shape.

### Initial propagation checking and scalar execution

Added `graders/ch19/propagation.py`: four retained execution fixtures cover Status-to-Status, Status-to-Result<bool>, Result<i32>-to-Status, and Result<i32>-to-Result<bool>. Each uses explicit returns, checks once-only operand evaluation, success continuation, failure short-circuiting, and preserved error code/message. Baseline job3599 rejected all four at postfix `?` (LYC306). No bare-success-return claim.

Checking recognizes canonical fallible types through the previously added identity queries. Postfix operands use the existing scheduled expression traversal; the first implementation read an absent child fact and crashed because scheduling still admitted only `!`. Corrected scheduling to include `?`; all four check-only probes passed job3627. Enclosing result lookup walks the actual function/initializer scope relationship, not a context variable from another checker routine.

Lowering evaluates the operand once and emits existing If regions. Result tests its tag and copies the selected payload; Status selects its details handle and compares locally with null, without invoking the by-value library helper. Failure copies the status, optionally transfers it into the enclosing Result.Err, then uses ordinary End(Return) cleanup. Success uses ordinary End(Yield). No new runtime propagation mechanism or persistent registry.

Several build/API mistakes were corrected (Expression's third argument is enclosing loop, Analysis/Unit are actual helpers, Owned is local, Transfer takes three arguments). IR validation caught unconditional scalar cleanup registration, missing explicit transfer into Err, and wrapper-before-transfer definition ordering. These were implementation failures, not successful tests. Final job3673 exited zero: all four cases executed at C -O0 and -O2, Debug default layout only. Release, other layouts, owned-payload behavior, and conditional failure-path lifetime safety are NOT established by this receipt. Lifetime graph support is the immediate next step; Chapter 19 is incomplete. No commit/install/review/student launch.

### Propagation cleanup graph and owned execution controls

`BuildExpression` now branches after evaluating a postfix-`?` operand: failure emits ordinary full-frame cleanup and return event 14; success restores the operand's continuation frontier. It does not move the whole operand out of cleanup, because lowering copies the error and still drops that operand. No new persistent graph state or runtime mechanism was added. Initial build used null for the integer event path; corrected to the existing -1 convention.

Expanded propagation.py from four to six retained execution cases. A counted local guard proves failure cleanup before returning and ordinary success cleanup (exact AFBCFE); a copied counted Result success payload survives extraction and finalizes once at caller scope exit (CFE). Job3714 passed all six Debug/default C -O0/-O2; job3720 passed all six in the other three Debug layout/debug combinations. No Release or cumulative claim for this change.

New propagation_safety.py has two compile-only last-use/stale controls involving a counted local final hook destroying a global object during a fallible helper's cleanup. Both passed job3720; stale requires the shared exact LYC326 rejection contract. The shared runner's caption says Chapter 14; these are Chapter 19 fixtures. An attempted more discriminating fixture used an infinite success loop, but both sources instead failed LYC309 because the checker does not prove that loop nonreturning. Replaced it with an explicit success return. Consequently this pair is a broader cleanup regression, NOT proof that removing only the new failure graph edge is detected. No unsafe source executed. Earlier verbal cleanup-marker sequence was corrected before execution to the actual fixture expectation AFBCFE.

Whitespace check job3721 passed. Still pending: rejection coverage, canonical library-shape validation, bare fallible success returns/fallthrough, mandatory handling, general Err(OK) protection, broader owned/borrowed payload coverage, Release and retained regressions. No review/student/commit/install authority added.

### Propagation admission and implicit fallible success

Added propagation_admission.py: ten compile-only checks covering invalid integer/shape-lookalike operands, ordinary return context, final hooks, field initializers, valid Status/Result contexts, and rejection of ordinary/nonunit Result bare returns and nonunit Result fallthrough. Exact located diagnostics use the existing shared runner (its Chapter 14 caption is inherited). Current nominal diagnostics print Result without type arguments; initial expectations included arguments and were corrected without weakening rejection.

Checker now admits bare return and fallthrough only for canonical Status and Result<unit>, in addition to existing ordinary unit. Lowering's local SuccessfulReturn creates a null-details Status or Ok(()) with existing NewStruct/EnumValue operations, then follows normal End(Return) transfer/cleanup. Nested non-return blocks still yield unit. NullHandle preserves runtime-debug's sentinel. IR validation required explicit Transfer of even a null counted details handle before NewStruct: ownership contracts depend on type, not current value.

fallible_returns.py's execution fixture covers all four bare/fallthrough forms with counted local cleanup and exact AFBFCFODFO output. Baseline3735 rejected Expected Status, got unit. An edit preflight later failed before lowering writes; fail-fast was placed too late and checker-only build proceeded, yielding incomplete-IR failure, not success. Corrected scheduling anchors and moved fail-fast before mutation. Missing transfer then failed validation3757; corrected3758 passed. No such failed receipt establishes execution.

Final job3760 exited0: ten admission checks; fallible_returns one execution fixture and propagation six execution fixtures each in all four Debug AoS/SoA/runtime-debug combinations, each at C -O0/-O2; two compile-only propagation_safety checks; whitespace clean. No Release or cumulative evidence for these changes. Library-shape validation, mandatory handling, general Err(OK) enforcement, broader payload safety and regression verification remain pending. No workers, reviews, student trial, commit or installation. Repeated source reads during this increment were excessive; use narrow exact declarations and guarded edits rather than repeatedly restating established paths.

### Mandatory handling increment

Added canonical fallible-expression discard checks and a temporary checked-body
usage scan. Canonical local symbols are authoritative; no persistent usage counter
was added. Plain assignment destinations do not count as reads. Explicit `let _`
is allowed; use/return/propagation counts as handling, not a proof of success.
The initial eight-case grader exposed four incorrectly accepted cases (4/8);
a guarded edit failed without writes, then a nullable-type build error was fixed
by requiring an actual checked type. Job 3784 passed all eight. Expanded job 3785
passed twelve compile-only cases, six propagation executions, and one implicit
success execution in Debug default layout (execution harness C O0/O2). No Release
or cumulative result is claimed for this edit. The shared check-only harness's
Chapter 14 caption is inherited, not the scope of these Chapter 19 fixtures.

### Dynamic Result.Err(OK) guard

The emitter's existing EnumValue path now checks canonical Result Err payloads
before publishing payload/tag. It compares the Status details handle with the
mode-specific EmptyHandle, and calls the existing located fatal routine with
`LYR015: Result.Err requires a non-OK status`. It applies in unsafe mode too.
This shares explicit-construction and implicit-wrapping enforcement without a
new opcode or runtime subsystem. Ok(Status) remains valid data. Library shape
validation and static known-OK rejection are still unfinished.

`graders/ch19/error_construction.py` has two positive executions and two exact
expected runtime failures. Valid baseline job3803 passed positives and wrongly
exited zero for both negatives. Job3813 exited zero: all four cases passed at C
O0/O2 in all four Debug layout/debug combinations plus default-layout unsafe.
No Release or cumulative result is claimed. Implicit wrapping uses a typed local
in main to preserve the shared harness's exact single-frame trace contract; an
earlier helper-return version produced the correct failure but an extra frame.

Setup failures were not compiler evidence: initial nonexistent fixture adapter,
then malformed match arms/separators, then a refused emission anchor. Compiler
repairs corrected static query access, Location formatting, and the actual
ly_array_failure function name; generated C initially failed on guessed ly_fail.
The final guard uses existing APIs. These avoidable API guesses reinforce the
need to inspect exact declarations/call conventions before editing.

### Library representation validation (continuation)

The compiler now rejects a canonical public `std.Status` whose resolved layout
is not exactly one non-reference nullable counted-class field. Concrete
`std.Result<T>` specializations must have ordered `Ok(T)` and `Err(Status)`
variants with one payload field each. No library symbols are copied or cached;
minimal synthetic libraries without these declarations remain supported.

Independent `library_contract.py` deploys a temporary compiler/library copy and
checks the real CLI: valid library, extra Status field, scalar Status field,
reversed Result variants, wrong success payload, and wrong error payload.
Job 3851 passed all six with Debug. Exact located LYC304 diagnostics, empty
stdout and exit 1 are required for negatives. No Release or cumulative result
is claimed. Earlier dynamic construction checks remained passing (3843).

The mutation tests caught a real missed validation: generic enum symbols do not
carry their canonical nominal type in Symbol.Type. Validation inside payload
resolution silently skipped Result. It now receives the specialization's actual
result type after fields resolve; reversed variants then reject as intended.
Earlier enumerable/array API mistakes and missing LINQ failed builds; a template
null-Type assumption caused a crash and was corrected. Grader path formatting
and pattern escaping were setup errors, not expected compiler rejections.

This is representation validation, not complete validation of all library
semantics or unused generic templates. Static known-OK rejection remains pending;
the existing dynamic Err guard continues to cover unknown status values.

### Static Err(OK) proof and integrated focused campaign

Static rejection now uses completed semantic facts, not factory spelling. A
canonical Status record with its sole field explicitly null is known OK. A
zero-argument call whose complete body is exactly a return of that record can
expose the same proof. The proof is deliberately shallow: no recursive call
interpretation or guessed constant values. Ordinary wrapper helpers remain
runtime-guarded. Explicit Err calls and implicit Err wrapping register transient
construction sites during checking; after all bodies have facts, those sites are
checked before effect/lifetime analysis. The list belongs to one Check invocation,
not the persistent semantic model. The completed body map is passed explicitly.

`error_static.py` baseline 3871 passed only its two valid controls; both intended
rejections were accepted. After implementation, 3881 passed all four original
static cases and all four dynamic construction cases. Added qualified and grouped
success-factory negatives; static suite now six cases. Both explicit and implicit
known-OK construction reject with located LYC304, while Ok(Status) remains data.

Several all-or-nothing edit preflights refused wrong anchors without writing.
A later build caught an incorrect local-scope assumption about the body map;
worklist scope and explicit body-map parameter corrected it. No failed edit or
build is counted as runtime evidence.

Focused campaign 3882 stopped on the old propagation safety fixture's unused
`outcome` local. Mandatory handling correctly rejected it before lifetime analysis.
Changed the fixture to explicit `let _ = ...`, preserving borrow/cleanup ordering.
No later stages of that failed campaign were claimed.

Campaign 3886 exited zero, with completion markers for Debug and Release. Each
build passed library contract 6, static construction 6, mandatory handling 12,
propagation admission 10 and compile-only cleanup 2. Each build's four AoS/SoA ×
production/runtime-debug configurations passed propagation 6, successful-return 1,
and error construction 4 cases, all at C O0/O2. Error construction comprises two
positive executions and two specified runtime failures, not four successes or
compile-time rejections. Additional default-layout unsafe runs passed all four
construction cases for both builds. No full cumulative suite is claimed here.

README now publishes the focused commands and comparison contracts, including
inherited harness captions, shallow proof limits, and the safety probe's inability
to isolate the failure-only graph edge. The compiler still needs broader retained
integration checks, chapter construction teaching and later authorized review and
reconstruction. No commit, installation, publication, or chapter acceptance.

## Broader integration and construction draft

- Job 3890 passed earlier Ch19 loading (13 each), ordinary unit payloads (2 each), status values (2 each), and production-SoA four-byte Status layout checks in Debug and Release. The library lifecycle observer passed three rollback/retry scenarios and canonical identity observer five observations; these source-compiled observers are Debug evidence, not a Release matrix.
- Its subsequent `make test` failed at Chapter 9 IR: 20/21, solely the constant case. This was not a cumulative pass. The retained log is `/tmp/ch19-cumulative.log`.
- Inspection found the grader selected `use` or fell back to the first emitted function. Automatic library loading placed library functions first. Job 3902 inspected actual IR: the fixture's `value` still contains Region, Constant 7, Return of that constant. Corrected `graders/ch09/ir.py` to select `value` for constant and `use` otherwise, requiring exactly one match. Constant/return assertions unchanged. This is a grader targeting correction, not a weakened language rule or compiler repair.
- Lesson: once ordinary library functions are loaded, emission order cannot identify the fixture's function. Name the tested declaration explicitly.
- Job 3905 runs the corrected 21-case grader against both builds, then retries cumulative `make test` into `/tmp/ch19-cumulative-2.log`. At this note's writing it is live; Debug 21/21 passed, remaining results pending. Compiler/grader inputs frozen until terminal receipt.
- Added unfinished `book/chapter-19.md` construction draft explaining source library loading, canonical identities and shape checks, propagation through existing cleanup, implicit successful return, visible handling, and static/dynamic Err protection. Model figure/relationship inventory, complete exercises and verified walkthrough are not yet supplied. No chapter completion, review, reconstruction, human acceptance, commit or installation claimed.

### Integration continuation: library identity in grader self-checks

Cumulative retry job3905 failed in Chapter 9 ownership.py's final-hook mutation
self-check. It selected the first Destruction function, now ErrorDetails, and
raised StopIteration looking for a nonexistent final-hook Call. Direct IR
inspection showed fixture C still has its Call and ReclaimObject. Changed the
single selector shared by all three mutations to require name C as well as
Destruction; mutation operations and validation requirements unchanged. A first
edit preflight guessed three selectors and wrote nothing. Job3930 runs the full
ownership grader in both builds before cumulative retry /tmp/ch19-cumulative-3.log;
terminal result pending. Prior failed receipts remain failures.

Added ch19-errors DOT/SVG and five-edge relationship companion, covering active
Result payloads, nullable counted details, stored code and message. First
transparent horizontal PNG was unreadable on the viewer background and too wide;
white top-to-bottom render inspected successfully. Printed placement remains
unverified. Inserted figure immediately below title; no old compiler edges redrawn.

Native Release walkthrough job3933 compiled separately then executed with exact
stdout `reading item\nitem is missing\n`, empty compile/runtime stderr and exit0.
Temporary files removed. Added those steps to draft; agent demonstration is not
human acceptance. Exercises and final printed-page verification remain unfinished.

### Third cumulative integration failure: ambient emitted bodies

Job3930 terminated with exit 1: Chapter9 C-emission migration checks failed
all33 fixed body counts because automatically loaded library bodies were included.
The grader now obtains ambient bodies from the public IR of a minimal main,
requires exactly one control main, and adds the remaining count to each unchanged
fixture count. It does not remove the marker assertion or hardcode library size.
Targeted job3943 passed33/33 Debug and33/33 Release. Fourth cumulative retry
job3946 writes /tmp/ch19-cumulative-4.log; terminal result remains pending.
Compiler/grader inputs frozen while it runs. Failed earlier receipts retained.

Added Chapter19 exercises with offline prerequisites, exact runner interfaces,
mode matrix, observer limits and retained-prerequisite obligations. The newly
assembled command block has NOT yet been executed; it is marked pending.
Corrected stale unit-payload README to later default Debug/Release evidence.

### Retained canonical-type grader integration

Cumulative retry 4 (`/tmp/ch19-cumulative-4.log`, job 3946) terminated
with exit 2 at Chapter 10 canonical schema validation; it was not a pass.
Automatically loaded library types exposed two earlier schema assumptions:
nullable wrappers were unsupported, and nominal declaration IDs were equated
with object-class IDs even for Status/StatusCode value aggregates. The grader
now follows nullable element links for uniqueness, cycle/reachability and class
checks, and explicitly distinguishes these two ambient library aggregates.
Fixture class identity checks remain strict. Added mutation controls cover a
missing nullable element, missing object identity through nullable, and an
incorrect object identity on a value aggregate. Targeted job 3967 passed all
five cases in Debug and Release and rejected 21 deliberate schema defects.
No compiler changes were required. Failed exact-anchor preflight wrote nothing;
intermediate targeted runs exposed the second assumption before final success.

Exercise shell extraction passed syntax and runner-path preflight only; its
first path check caught abbreviated names, corrected to library_loading.py,
propagation_admission.py and mandatory_handling.py. Exact block execution remains
pending until its own terminal receipt. Earlier individual runs do not certify
the assembled block.

Cumulative retry 5 (job 3968, exit 2) reached Chapter 14 debug-mode checks
and failed because the fixture mutation selected all destruction bodies and
counted restored holds across library and fixture code. The queued exercise
script did not run. Chapter 14 now selects Box through emitted activation
metadata and mutates only its release body. Historical Chapter 13 remains
unchanged. Targeted job 3996 passed the four mode contracts in both builds,
including stale-use and deliberately missing-hold runtime rejection controls.

Private print render succeeded (job 3981): reading PDF 256 pages, interior
255, with 118 links checked. Opening page 248 initially split the class guide;
reduced diagram rank spacing, regenerated SVG, and inspected the opening and
exercise pages as pixels. Labels and hollow heads remain readable and the
whole class guide fits. Walkthrough string was initially visually wrapped;
explicit multiline call formatting keeps it intact. Exact updated walkthrough
ran with expected stdout and empty stderr before render job 3987 succeeded.
Final walkthrough-page pixel recheck remains pending. No human acceptance,
publication, installation, or review is implied.
Final private walkthrough page images (reading pages 255–256) were inspected:
the multiline call preserves the diagnostic string, and the page break separates
the completed heredoc from the compiler command. Opening/guide, exercise block,
and walkthrough visual checks are complete for this draft; human acceptance is
not claimed. The Chapter 16 inline_codegen grader was freshly read: it checks
C output only, not IR. Earlier continuation notes describing IR assertions were
incorrect. Its whole-program one-function assumption needs a reproduced failure
and fixture-scoped correction after the current compiler/grader freeze.

### Retained verification continuation

- Job 3998 reports `EXERCISES PASS` for the exact extracted Chapter 19 shell block. Its subsequent cumulative campaign remains live at this record; do not infer terminal success from that marker.
- Job 4009 terminated successfully: Debug and Release each passed generator 45 execution/20 rejection, call admission 3, array iteration 18 execution/16 rejection, global declarations 10, inert defaults 8 cases (including expected runtime failures), global storage 6 execution/4 rejection, object-lifetime 10 compile-only checks, and module globals 2 emitted-C executions/1 privacy rejection/2 lifetime checks. Default layout only for this retained campaign.
- The unchanged Chapter 16 inline structural grader failed in job 4005 at its whole-program single-definition assertion. Generated C now includes the ordinary standard library. No grader correction yet: inputs remain frozen. Actual fixture contains `numbers`, `once<T>`, and `main`; earlier checkpoint fixture names were inaccurate. The intended caller can be identified by `main` activation metadata, not a numeric generated symbol. Its strict call allowlist must remain.
- Job 4011 separately owns entry/native checks and source-compiled observers; completion is pending at this record. Source observers are not claimed as two-build coverage.

- Job 3998 ended with exit 2: its exact exercise stage passed, but cumulative campaign 6 failed at Chapter 13 debug-identity's whole-program allocator-count assumption. These are separate outcomes.
- Job 4011 ended with exit 0: Chapter 17 CLI 9 checks/6 C executions and native CLI 8 cases/5 separately executed programs in both builds; source-compiled scope14/6C, expansion41, discovery4, module33/6 refusals, package42/6 refusals, package resolution127/2C, diagnostic provenance, and global IR6 all passed. Observers compile Debug probes once, not both binary configurations.
- Debug-identity correction identifies the fixture runtime owner through `Box.destroy` metadata and requires that owner's allocator, preserving all stale/free/reuse/growth/retain/release probes. Inline-codegen correction selects `main` through activation metadata and bounds its body before the next definition/wrapper, preserving its strict call allowlist. Targeted two-build verification is job4026, still pending at this entry.
- Several selector-edit preflights failed; one applied the inline change before stopping on the debug-identity anchor. No tests ran in those failed scripts. A missing closing C-string quote then caused the new selector to reject before executing probes; corrected from actual generated C. These are grader setup repairs, not compiler failures or passing evidence.

### Retained selector and syntax receipts

- Job4026 finished with exit0: debug identity64 contracts and inline generator structure/execution passed against both Debug and Release. The latter selects main but still prohibits non-allowlisted calls and checks direct loops/output. No runtime/compiler edits.
- Job4031 reproduced the unchanged array-codegen failure at its sole-source-function assertion. Its depth-one copy/no-ref-copy, two direct loops, and no-source-call checks remain to be restored to the fixture-main boundary after campaign4029 releases the input freeze.
- Job4034 ran no tests: an assumed Chapter16 syntax.json did not exist. Actual retained syntax is shared Chapter3 plus Chapter17/18 fixtures. Corrected job4036 exit0: each Debug/Release 161 shared recognition,20 module,15 global,73 trees; Peggy161/20/15 plus50 baseline. Independent parsing still shares the compiler token stream.
- Cumulative campaign7 is job4029, still live at this record. No terminal pass claimed.
- Personal source/teaching consistency inspection confirmed the shallow OK proof (direct null record or zero-argument single-return factory, no recursive evaluation) and temporary fact-based handling scan with plain-assignment destinations excluded. This is not independent review or general proof of safety.

### Private field identity and remaining structural boundaries

Personal inspection found a real compiler defect: Status validation admitted any sole nullable counted field, but both implicit success and Status propagation looked it up by private name `details`. The added renamed-library control initially failed due runner invocation and fixture syntax mistakes; after corrections job4057/4060 baseline reached a NullReferenceException in SuccessfulReturn. No syntax failure was counted as evidence. Lowering now takes the sole validated field's canonical symbol via a temporary local collection, not a reconstructed name. Job4061: Debug/Release builds and all six layout cases plus renamed-field C-O0/O2 execution control pass. This is a compiler correction, unlike the ambient-library grader repairs. Teaching integrated at layout validation, not left only in this diary.

Campaign7/job4029 failed at Chapter14 production-handle allocator count. The targeted repair identifies Box via its destruction metadata and filters actual allocator declarations, preserving pointer/uint32 representation and boundary/reuse assertions. Chapter16 array-codegen likewise identifies main and preserves copy-depth/no-ref-copy/two-loop/no-source-call assertions. Job4068 passes both graders in both builds. Earlier anchor preflights wrote nothing; no failed attempt counted as verification.

Job4069 now runs the exact chapter exercise block after the compiler fix, then cumulative8 only if it passes. Inputs frozen; no terminal result yet. Earlier retained Ch16–18 receipts precede this narrow compiler fix; the new exercise campaign checks the changed paths. No review/student/commit/install authority inferred.

### Final private layout refresh

Job 4074 regenerated the private reading PDF after the validated-field-symbol correction (exit 0). The reading PDF remains 256 pages. Raster inspection of page 251 confirms the revised identity/representation discussion and propagation construction remain readable without clipping. Earlier opening/exercise/walkthrough visual checks remain separate receipts; this refresh is not human acceptance or publication. Job 4069 has passed the exact exercise stage but cumulative verification is still running at this record.

### Cumulative campaign 8: generic fixture namespace collision

Job 4069 passed the exact Chapter 19 exercises, then failed cumulative verification (terminal exit 1) at Chapter 15: 195/197 execution cases and 166/168 rejection cases passed. Four historical generic payload fixtures declared their own `Result`, now colliding with the automatically visible canonical library export and failing with LYC302 before their intended behavior. Renamed that fixture-local type to `PayloadBox` (11 identifier occurrences) and updated its README example; programs, payloads, expected outputs and rejection assertions otherwise remain unchanged. First replacement preflight expected nine occurrences and refused before writing. Job 4089 runs the full enum grader against both existing builds. This is a grader namespace repair, not a compiler change or a cumulative pass.

### Final cumulative integration receipt

Job 4089 completed with exit 0: after the fixture-local Result-to-PayloadBox rename, Debug and Release each passed all 197 enum execution cases and 168 specified rejection cases. No compiler change accompanied that namespace repair.

Job 4091 completed with exit 0 and CUMULATIVE_PASS. Its fail-fast `make test DOTNET=/Users/bill/.local/share/ensemble-dotnet10/dotnet` campaign is recorded in `/tmp/ch19-cumulative-9.log`; compiler and grader inputs remained frozen through completion. This is the retained Makefile suite through Chapter 15 in Debug and Release, not an eight-mode campaign or a replacement for the separately recorded Chapter 16–19 checks. The final log ends with 37/37 canonical union and IR observations and 16/16 syntax recognition cases passing. Job 4069's preceding exact Chapter 19 exercise run also passed after the private-field-identity compiler fix; its later cumulative failure remains a separate failed receipt.

The cumulative input freeze is released. Chapter 19 is not yet complete or human-accepted: independent code/text reviews and a student reconstruction have not been authorized or performed. No commit, push, installation or publication occurred.

Process lesson: automatic library exports require explicit fixture identity boundaries, including avoiding newly reserved unqualified names. Repeated fail-fast campaign restarts incurred repeated work; a future fast integration sweep could expose multiple grader assumptions before the final acceptance run. No harness redesign was made here.

### Authorized independent review phase

After the passing cumulative integration receipt, Bill authorized one independent code review followed by one chapter review, with justified corrections incorporated personally between them. `ch19-code-review-1` was launched read-only against the current reference, public graders, chapter and actual verification records. Missing inherited coding-rule sections were supplied directly when the reviewer asked; no private skill-directory search or replacement reviewer was used. This authorization does not include a student reconstruction, commit, push, installation or publication. Findings and completion remain pending at this entry.

### Independent code review and payload-identity correction

The one authorized reviewer, `ch19-code-review-1`, submitted a consolidated report preserved in `ch19-code-review.md` and was shut down. Its required P2 finding is confirmed: Result layout validation admits arbitrary payload field spellings, but propagation lowering looked up `value` and `error`. The earlier Status field-identity correction had not covered these sibling paths. Some report summary wording is inaccurate: explicit `let _ = ...` is allowed, and the actual IR uses EnumIs/EnumValue rather than the alternative operation names listed in the report. Those summaries are not evidence or new requirements.

Added a separate renamed-Result-fields execution control without altering the six existing layout checks or renamed-Status control. Initial fixture attempts failed for missing match-arm separators, unsupported string equality, then unsupported enum equality; none established compiler sensitivity. Corrected the fixture to match StatusCode and compare emitted message bytes in Python. The corrected unchanged-compiler baseline failed with NullReferenceException in propagation lowering. A first compiler edit preflight used an incorrect anchor and refused before writing or building. The applied correction selects each variant's actual sole validated field through a temporary field list, with no persistent registry or new spelling requirement.

Job 4164 completed exit 0: Debug and Release builds and library-contract checks each passed six layout cases plus two renamed-field controls, each control executed at C -O0/-O2. Result control checks Ok extraction, failure forwarding into a different Result success type, exact NotFound code and exact diagnostic output. Chapter construction teaching and grader README integrate the identity rule at the existing representation discussion. The published Chapter 19 exercise script is rerunning as job 4168 in `/tmp/ch19-review-exercises.log`; inputs remain frozen until terminal. The earlier cumulative9 receipt predates this narrow compiler fix and is not presented as a post-fix cumulative run.

Lesson: representation validation must be consumed consistently at every lowering site. Checking that a variant has exactly one correctly typed payload does not make an undocumented payload name part of its contract. The grader baseline must reach the intended failure, not fail earlier on fixture syntax or unsupported operations.

Job 4168 completed with exit 0: the exact published Chapter 19 exercises passed after the Result payload-identity correction, including all specified build/layout/runtime-debug execution combinations, unsafe construction guards, and the Debug source observers. Its final receipt includes four construction cases, three lifecycle scenarios and five canonical-identity observations. Whitespace and library-contract Python syntax checks passed in job 4171. The one authorized text reviewer `ch19-text-review-1` is now inspecting the settled chapter and bounded evidence; no student trial or additional code review was launched.

## Authorized reviews closed

- The single chapter reviewer, `ch19-text-review-1`, submitted no required accuracy or teaching corrections. Its exact consolidated report is retained in `ch19-text-review.md`; the reviewer was shut down. No second review or student was launched.
- The code review's supported payload-field-identity correction is incorporated and verified by the post-fix published Chapter 19 exercise run (job 4168, exit 0). The prior cumulative Debug/Release pass (job 4091) predates that narrow correction; no fresh cumulative pass is claimed.
- Private post-review rendering (job 4217, exit 0) produced 256 reading pages / 255 interior pages and preserved 118 links. Reading page 251 was inspected as actual pixels: the expanded layout/field-identity teaching is legible and stays beside the propagation algorithm. This is rendering evidence, not human acceptance or publication.
- Both authorized reviewers are finished. Student reconstruction, human acceptance, commit, push, and installation remain unperformed in this phase.

## Authorized Chapter 19 reconstruction launched

Bill authorized one isolated reconstruction student. `ch19-student-1` was admitted (launch job 4232) with accepted Chapter 18 `be8638f` prerequisite compiler/Makefile/tools only, no Git history or target source. The first launch request was refused before execution for missing fresh pre-tool explanation; no replacement student was created.

Inputs are under Cadence's private `trial-inputs/ch19-student-1`: 123 prerequisite archive entries (SHA256 `6e7e3bebb2efeffb6a816940dcd1444baa1d492d48870ad80ecfd69ab316202d`), 363 public files verified against `public.sha256` (manifest SHA256 `8b9ff380c0f0af1a6de7db085c80c841293217f85939eca457b2caf92338194d`). Public inputs include Chapters 00–19, specification, grammar, current graders/fixtures, Unicode data and offline PEG dependencies. Reference stdlib, target compiler, private notes and histories are excluded. Offline prerequisite restore with an empty feed succeeded before launch. Public inputs are read-only imports; candidate and caches belong to the confined student directory. No main-repository access was granted.

The chapter's stale in-progress evidence statements were corrected before packaging. The student owns implementation changes and must run the Chapter 19 exercises and applicable retained 1–18 checks, preserving exact receipts and assistance notes. Parent does not patch the candidate. No student success, human acceptance, commit, installation or publication is yet claimed.

### Student clarification: model loading versus CLI discovery

Student question 9 reported LYC007 in retained Chapter 17 source observers. The chapter specified CLI discovery but omitted an explicit preservation of the single-root model API. Clarified that LoadProgram(programRoot) remains program-only; library-aware callers supply the root explicitly, and CLI discovery owns missing-deployment diagnostics. Public amendment-001 records old/new chapter hashes. Graders unchanged; student owns the implementation correction and affected reruns. This is clarification-assisted reconstruction, not evidence of original prose sufficiency.

### Chapter 19 reconstruction result and parent audit

The same ch19-student-1 submitted clarification-assisted completion and was shut down. Parent verified all 363 original public inputs with only authorized amendment-001, all 255 saved receipt hashes, and 66 final candidate source/artifact hashes. Student's own public audit covered 107 inputs; parent covered the full bundle. Final report reconciles failed invocation/setup receipts with corrected runs rather than claiming every command passed. The full runtime matrix predates two narrow final loading/entry corrections; affected Debug/Release loading, CLI, representation/layout and source-compiled identity/lifecycle/discovery/package checks passed afterward. No fresh complete final-revision matrix is claimed. Student corrected an invented missing PEG filename; the actual baseline passed 50/50 and recognition passed 161/161. Parent inspected receipts without rerunning the successful candidate, copying its source, or changing its implementation. No live child/test jobs remain reported. Human walkthrough/acceptance, Git packaging, installation and publication remain separate and unperformed in this phase. Evidence: child receipts/FINAL-REPORT.md, receipt-hashes.json, final-source-artifact-hashes.json, and trial-inputs/ch19-student-1/amendment-001.json.

### Human acceptance

Bill explicitly approved Chapter 19 prose and walkthrough after confirming that fallthrough from a Status-returning function produces success, with normal cleanup. Human acceptance is complete. This does not change verification limits above or authorize push, installation, publication, or next-chapter work. Scoped Git packaging remains pending.

### Authorized Git packaging

After human acceptance, Bill authorized the scoped local Chapter 19 commit. Packaging includes the reference compiler/library, specification and teaching, diagrams, reviews, public graders, and retained-grader integration repairs. The unrelated book/roadmap.md change is excluded. Packaging corrected stale milestone summaries and one trailing whitespace character in a Python source delimiter; no behavioral implementation or fixture expectation changed. Staged whitespace and Python syntax checks pass. No additional runtime campaign, student rerun, push, installation, or publication was performed for packaging. Existing cumulative/focused/student verification limits above remain authoritative.

## Maintenance: Status methods used by Chapters 19 and 20

Bill requested the method-shaped API after reading Chapter 20. Existing Chapter 10 struct methods made this a library/teaching migration rather than a new method feature. The ordinary error library now defines static `Status.ok()` and `Status.error(code, message)` factories and value-receiver `is_ok()`, `code()`, and `message()` queries. The old free functions were removed rather than retained as a duplicate public API. Value receivers copy the small nullable counted handle; immutable details remain shared, and message results retain independent array-value semantics.

Updated the reference specification, Chapters 19 and 20, Chapter 20 wrapper/examples/README walkthroughs, and Chapter 19/20 public grader sources. Compiler recognition of canonical Status and successful factories remains structural/symbol-based, not keyed to the new spellings. The layout observer now locates the emitted `ok` factory while retaining its actual production-SoA four-byte size check.

The migration exposed two narrow gaps in the existing struct-method implementation. Static call checking accepted only a simple type name, so `std.Status.ok()` failed despite normal package qualification being available. It now resolves qualified type namespaces through the existing declaration resolver with normal visibility checks. Separately, preliminary expression hints did not supply static-method results when the receiver was a type namespace, so `(Status.ok()).is_ok()` failed. `DiscoverHints` now obtains the existing canonical static method's result type; no new symbol registry, runtime receiver or IR operation was added. Public value tests cover unqualified and package-qualified composed calls. The chapter exercises explain both obligations.

Development failures are not passes: an initial assembled campaign used nonexistent grader names and stopped after three successful Debug suites. The published chapter commands were already correct; the earlier diagnosis blaming stale chapter commands was wrong. Subsequent verification extracted and executed the actual published block. Several edit anchors refused without saving, one compiler edit saved before its test insertion failed, and two guessed parameter APIs caused build failures. The correction used the actual FunctionScope ParameterCount/ParameterAt API. These failed builds did not run new tests.

Verified evidence: Job 2418 exited zero after warning-free Debug/Release builds, the complete published Chapter 19 block (including four runtime modes, the unsafe guard case, layout and model observers), and all five source-consuming Chapter 20 I/O graders in both configurations. Job 2419 exited zero for retained Chapter 10 struct declaration/layout and value/method graders in Debug and Release. Job 2424 executed both updated Chapter 19 walkthrough blocks with exact stdout `reading item\nitem is missing\n`, empty stderr and exit zero. This is affected/retained maintenance evidence, not a fresh all-chapter cumulative campaign or independent reconstruction. The previously passing student was not rerun, and its archived inputs remain unchanged.

Lesson: an existing language feature can support an API migration while still having composition gaps. Test package qualification and nested expression use, not only named local receivers. Keep each failure attributed to the actual artifact; the published commands, not remembered script names, are the verification contract. No commit, push, installation, restart, or human walkthrough acceptance is claimed.
