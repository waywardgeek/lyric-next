# Chapter 15 — enums, tagged unions, and pattern matching

## Agreed construction boundary

Start from accepted Chapter 14, commit `2f0df9487c9823473a489e91fc814ee1a5ad59cb`.
Bill authorized personal implementation with visible engineering explanations.
No independent review, student, commit, installation, or push is implied.

The chapter implements enum and anonymous tagged-union values, generic enum
specialization, active-payload construction/copy/move/drop, and the specified
pattern forms. Generic representation needed by Result<T> belongs here; standard
Status and error propagation remain a later increment. Mandatory relationships,
generators, and generic classes are not prerequisites to invent here.

Bill approved two clarifications before implementation:
- Every match is exhaustive, including statement-only matches. An explicit
  wildcard arm expresses an intentional no-op. Guards alone do not cover a case.
- Ordinary payload bindings copy values and do not consume the scrutinee. Arrays
  remain independent values; counted handles retain ordinary ownership. Explicit
  references, when used, must obey active-payload lifetime checking. Failed guards
  clean up their already-created ordinary bindings.

## Construction sequence and evidence

First establish a nominal payload-free enum and exhaustive match vertical slice
through declaration identity, checking, typed IR, validation, and C execution.
Add public positive and negative contracts before claiming implementation.
Then extend active payload layout and ownership, pattern binding/control flow,
generic enums, and anonymous unions, with lifetime and cleanup challenges.
Existing parsing is only a starting point, not semantic support evidence.

No Chapter 15 implementation or execution result is yet claimed.

## First executable nominal-enum slice

Public `graders/ch15/enums.py` baseline rejected enums as LYC306 (job16:0/3
executions,0/3 intended rejections). Nominal enum/variant symbols reuse canonical
nominal types and enum-owned member scopes, not global integer constants. Tags
are derived from declaration order. EnumValue and EnumIs carry actual variant
symbols; validation checks exact canonical enum identity. Construction and
statement matching lower through typed IR; the scrutinee executes once and
exhaustive arms lower to existing If/Then/Else regions with a final fallback.
Assignment and borrow-flow branches start from the same incoming state.

Integration failures corrected: scope constructor omitted enum admission;
borrow analysis incorrectly treated variant construction as a function call;
validator initially read Type from an operand edge instead of its Definition.
A nonunique grader insertion anchor and mismatched IR formatting refused edits;
partial earlier edits were identified before building, not claimed atomic.
Subsequent multi-file matching edits validated all anchors before writing.

Job65: clean Debug build,4/4 executions at C O0/O2,3/3 intended rejections.
This is payload-free, multi-arm statement matching only. Payload/generic enums,
arm guards/alternatives, one-arm and value-producing matches remain unfinished.
No acceptance or broad regression claim. Next challenge control-flow integration,
then extend the same representation rather than add an integer-only backend.

## Value matches and scalar payloads

Expanded payload-free matching to value results, single exhaustive arms, and
all-returning control flow. Single arms evaluate the scrutinee once then reuse
SelectedBlock with explicit lexical cleanup; pattern initialization belongs
inside that cleanup boundary. Branch result identities and contained targets
join like if results. Counted match-result control produces heldBdone.

Debug job75 passed12 executions/6 rejections. Release job76 passed the same
in default layout, then stopped on a mistaken leading --soa executable argument;
that failure was not a SoA test. Runner now explicitly forwards leading --soa and
--runtime-debug only as emission options. Corrected job78 passed12/6 SoA,
canonical5/5 plus18 defect controls, matchtype18/13 plus1 IR/3 corruption controls.
Earlier retained Debug tuples job68 passed22 executions/26 rejections.

Enums now emit one tag plus a C union of variant records. Every variant owns a
member scope containing its actual payload fields; no stored numeric tag or
parallel field registry. VariantOrdinal derives declaration order. Aggregate
layout discovery traverses all possible payload fields; enum copy/drop dispatch
only the active tag. Empty tag UINT32_MAX is backend cleanup state, not an
initialized source value. Only integer/bool payloads are currently admitted.

EnumPayload IR carries the actual field symbol; its validator checks field,
variant, enum and operand type relationships. Safe C checks the variant tag before
reading its union member (LYR014), then copies into an ordinary arm-local value.
Wildcard discards avoid extraction. Variant pattern arity is checked; the new
negative initially demonstrated incorrect acceptance, then was fixed. Arm locals
have their own scope and cannot escape by name. Nested/literal payload patterns,
guards, alternatives, generic enums, anonymous unions, owning payloads and
explicit payload references remain unfinished; do not imply full Chapter15 support.

Job103 deliberately exposed a widening-order defect: EnumValue preceded its
conversion definition, and execution validation rejected it before C emission.
Corrected lowering finishes conversions before publishing the consumer. Operand
evaluation remains once left-to-right (LRok). Job104 terminal exit0: clean Debug
build,17/17 enum executions at C O0/O2,9/9 intended rejections, whitespace clean.
No Release rerun of scalar payload increment yet. No review/student/acceptance.

Next: owning payload admission only after canonical ownership queries, cleanup
IR and transitive lifetime effects agree; public timing and invalidation tests
first. Do not simply remove the scalar payload restriction. Retain all earlier
cases while extending, rather than a second enum implementation.


## Primitive-array payload ownership increment

Public copy contract first: job113 rejected the new array payload with LYC306,
while the prior17 executions/9 rejections passed. Admission now allows integer/bool
scalars and one-dimensional integer/bool arrays only. Counted object payloads,
other aggregates, and explicit payload references remain unfinished. Earlier
scalar-only milestones above are historical, not the current admission rule.

HasOwnedContents traverses each variant's actual member-scope fields, without a
parallel field inventory. Runtime copy/drop still dispatches only the active tag.
Enum values use aggregate Copy; explicit DropEnum validates an ownership-bearing
enum. EnumValue and EnumPayload results register owners; constructor operands
transfer before installation. Move validation recognizes the constructor as a
consuming boundary. Extraction copies rather than consuming the scrutinee. Enum
replacement drops its old active payload before installing the replacement;
internal empty tags remain cleanup state, never definite initialization.

The first compiler edit refused an incorrect anchor before any writes. The first
build caught a local-name collision in the validator, corrected to
expectedAggregateKind. Job129 clean Debug build passed18 executions/9 rejections.
Job135 demonstrated ordered helper invalidation rejection (LYC326), but one new
replacement fixture lacked an arm separator. Corrected the fixture, not the
compiler or expected behavior.

Job137 terminal exit0, saved numerical summaries independently inspected: clean
Debug and Release builds, each default AoS/production SoA/runtime-debug AoS enum
suites20 executions/10 rejections at C O0/O2. Retained tuple suites each22
executions/26 rejections. No full cumulative campaign or Chapter15 acceptance.
The next public controls add enum-in-tuple copying and explicit counted-payload
rejection. Counted payload effects/holder identities must be implemented before
that rejection is replaced by a positive contract.


Expanded milestone: job140 passed21/21 executions but its counted-payload negative
used invalid constructor syntax (LYC201), not the intended admission rejection.
Corrected to func Box(self). Job144 terminal exit0, all eight numerical summaries
verified: Debug/Release x AoS/SoA x production/runtime-debug, each21 executions
and11 intended rejections at C O0/O2. Both builds zero warnings/errors. Includes
enum-in-tuple copy, replacement through nullary variant, primitive-array payload
copy independence, valid borrow before helper replacement, invalid borrow after
helper replacement (compile-only LYC326), and counted payload LYC306 boundary.
This is a bounded primitive-array milestone, not the full cumulative suite or
proof of allocator leak freedom. No workers/reviews/reconstruction launched.

Next counted slice: extend ContainedClasses and other owning storage/effect
traversals without broadening struct-only member lookup. Register copied match
bindings in the arm cleanup frame (as ordinary destructuring does); carry class
identities through construction/copies/results and cleanup effects before
admitting counted payloads. Begin with public finalization timing and negative
borrow-invalidation contracts. Ordinary object handles remain subject to
maintained-link rules; no blanket enum exemption.

### Direct counted payload increment (focused verification complete)

Public contracts now distinguish a copied pattern owner from the scrutinee
snapshot. Lowering evaluates the snapshot in the enclosing lexical region;
arm-local bindings are released at arm exit, but the snapshot may retain the
payload until the enclosing block ends. The first expectation incorrectly
predicted finalization at arm exit. Source inspection established the additional
owner, and an explicit-inner-block control now tests its cleanup boundary. A
returned binding must survive cleanup of both binding and snapshot.

Borrow analysis now initializes checked pattern locals in the arm's existing
cleanup frame before the body. It registers storage, holders, and object
identities using the ordinary local machinery. Cleanup releases holders before
ending storage. `ContainedClasses` traverses every variant's real field symbols,
so helper summaries and class-field cleanup include possible enum payload
finalizer effects. Aggregate temporary registration includes enums, including
selected matchtype expressions. No separate enum effect registry was added.
Admission is limited to scalar primitives, one-dimensional primitive arrays,
and direct nonnullable counted classes. Ordinary handles and other payload
families remain rejected. Reference-bearing payload propagation is not solved.

Evidence so far: job168 clean Debug build; job169 supported21/21 execution and
11/11 rejection contracts. Job181 repeated those results after shared effect
traversal and temporary registration changes. Job157 showed both counted
contracts rejected LYC306 before admission, despite a probe wrapper erroneously
returning zero (it omitted propagation of the harness return value). Job179's
atomic edit refused before writing; missing shell fail-fast then built unchanged
source, not the proposed patch. Subsequent commands use fail-fast. Job190 caught
a nonexistent IsValueClass property; replaced with the existing IsCountedClass()
predicate and explicit nonnullable nominal gate. Job197 passed24/25 executions
and12/12 rejections; its positive finalizer fixture incorrectly destroyed an
ordinary Node after a conservative class-invalidating effect, yielding LYC330.
The corrected pair uses a checked but uncalled `use` body and empty main, matching
the retained Chapter14 diagnostic fixture's scope. Earlier `var` field syntax
was a fixture parser error, not lifetime evidence. Job198 completed with exit0:
fresh Debug/Release builds, four layout/runtime modes per configuration, each
25/25 execution and12/12 rejection cases, C O0/O2. Job202 verified all eight
summaries and both builds, then passed retained tuples22exec26reject and ordered
cross-call safety18/18 in both configurations. Job205 independently checked both
retained summaries. Whitespace checks passed. No full cumulative Chapter15 run,
independent review, reconstruction, or acceptance is claimed.

### Active counted-variant cleanup controls

Added two public execution contracts: a saved enum copy keeps both counted fields alive after the original becomes nullary (`heldBBdone`); replacing a two-field counted variant with a scalar variant releases both fields before the next marker (`BBreplaceddone`). Identical finalizer markers deliberately avoid imposing field destruction order. The scalar alternative also checks that inactive counted union storage is not interpreted during cleanup.

Initial fixtures used incorrect declaration syntax and failed parsing (job 211); corrected to existing `value class`, `final func`, semicolon-separated variants and byte expectations. No compiler correction was needed. Job 213 passed the expanded Debug default-layout suite, 27 execution cases and 12 rejections. Job 215 passed both new cases in Debug/Release across AoS/SoA and production/runtime-debug, each at C O0/O2, and whitespace checks (terminal exit zero). Existing assemblies were reused; this increment changed tests only, not compiler source. Static ownership considers all possible fields; runtime copy/drop switches on only the active tag. These checks are not a general reentrancy or arbitrary payload proof.

### Nullable counted payloads

Admitted nullable counted handles using the existing canonical class predicate, not arbitrary nullable types. Ordinary nullable handles remain rejected. `CopyAt` skips retaining an empty nullable handle; class release accepts empty handles; constructor lowering widens arguments before transferring them to `EnumValue`. `ContainedClasses` reaches the nullable type's class identity, preserving possible finalizer effects. No new holder or runtime mechanism was added.

New public null/present cases first rejected at the intended payload gate (job 227, exit one). After the narrow gate change, fresh Debug job 228 built cleanly and passed 29 execution/13 rejection cases. Added nullable versions of the before/after-last-use finalizer diagnostic pair; these are checked bodies, not executed invalidation experiments. Matrix job 231 completed with exit zero: fresh Release build (zero warnings/errors), 30 execution/14 rejection cases in both configurations and all four layout/runtime modes, with C O0/O2. All eight summary pairs were verified in the saved log. Whitespace checks passed. Inputs are no longer frozen; no jobs remain live. No full cumulative Chapter 15 campaign or acceptance is claimed.


### Guarded match arms

The checker now admits a boolean guard after establishing the arm's immutable
payload-binding locals. The parser represents an arm as alternatives, optional
`Guard(expression)`, then body; consumers must unwrap that explicit guard node.
Guarded arms still contribute no exhaustive coverage. Guards run only after a
matching tag, in source order, and ordinary bindings remain nonconsuming copies.

Lowering keeps one continuation per arm, rather than duplicating all remaining
arms for tag mismatch and guard rejection. It declares cleanup-safe binding
holders outside a boolean tag/guard `If`, without registering ownership there.
The matching branch extracts and transfers payload copies into those holders,
evaluates the guard and yields its boolean. The mismatch branch yields false
without reading union storage. The ordinary arm-selection `If` owns the holders
on each outcome: the true body retains them until exit; the false region clears
them before trying the next arm. Cleanup sees only types with owned contents.
Later repeated cleanup is safe because release/drop clears holders. Returning
or yielding an owner still transfers it before local cleanup. The enclosing
scrutinee snapshot lifetime is unchanged. No new IR kind or runtime dispatcher
was introduced.

Borrow analysis registers bindings in the existing block frame, evaluates the
guard, then forks its frontier. Rejection appends cleanup events for that frame
before reaching later candidates; acceptance retains the frame for the body.
Later candidates include both unchanged tag-mismatch paths and rejected-guard
effects. This preserves conservative finalizer/call summaries across fallthrough,
rather than analyzing every arm from an effect-free common start.

Public scalar guard baselines rejected at MatchArm (job243). An atomic edit
refused a wrong scheduling anchor before writing; subsequent builds caught wrong
cleanup helper calls. Parser child order and the Guard wrapper were initially
misread; direct inspection of Parser/SourceFile.cs corrected all three consumers.
IR validation then caught scalar holders incorrectly registered for cleanup;
using the existing Owned predicate fixed that error. Job263 passed the first
three scalar contracts after a clean Debug build. A proposed mutable-reference
fixture was correctly rejected because pattern bindings are immutable (LYC308),
now retained as a negative. An unrelated array-equality assertion was unsupported
and removed; exact output checks the array case. These were fixture/design
assumptions, not evidence of implemented mutation or array comparison.

Job271 completed with exit zero: 37 execution/17 intended rejection cases in
Debug default layout at C O0/O2. It includes array/count ownership, tag mismatch,
value results and returning arms. The guard-finalizer pair is checked but never
called: cleanup before a later borrowed-field use rejects with LYC326, whereas
use before the match passes. Matrix job273 completed with exit zero and a clean
Release build: all eight configuration/layout/runtime combinations passed
37 execution/17 rejection cases at C O0/O2. Job276 verified all eight saved
summary pairs, then completed retained regressions with exit zero in both
configurations: tuples22exec26reject; matchtype18exec13reject plus1 IR check and3
corruption controls; ordered cross-call safety18/18. Saved summaries were checked
for both configurations. Whitespace checks passed; no jobs or freezes remain.
No full cumulative campaign or acceptance is claimed.


## Pattern alternatives — exact shared bindings

Bill approved same-name, exact-canonical-type agreement for every alternative in
one arm. Binding positions may differ, but no implicit widening or per-alternative
body specialization occurs. Payload-free alternatives and patterns discarding
all payloads bind the same empty set. The first matching alternative establishes
bindings; the shared guard runs once, and false proceeds to the next arm after
cleanup. The root specification now states those rules explicitly. Tuple match
patterns are intended but not implemented by this increment.

CheckMatch creates one arm scope. A transient name map records locals declared
by the first alternative; later pattern facts refer to those existing symbols
without inventing additional declaration ownership. Each alternative checks its
full name set, duplicates and exact field types. Existing coverage traversal
already visits all alternatives and still excludes guarded arms.

Lowering uses a single path for all enum arms. Cleanup-safe holders are declared
once without ownership in the enclosing destination. A structured boolean If
chain tests alternatives in order, extracts only the matching variant's fields
and stores them in the shared holders. The guard is a separate tag-gated boolean
choice, evaluated once after selection. The body/fallthrough choice owns the
holders and preserves rejected-path cleanup before the next arm. The last
exhaustive arm still runs selection to initialize its bindings before directly
lowering its body; SelectedBlock registers those holders after its cleanup
boundary. Outgoing owners transfer before cleanup. No new IR kind, runtime
dispatcher, persistent symbol inventory or relationship is added. Borrow analysis
can use the first pattern's locals because all alternatives resolve to those
same symbols and types.

Baseline job299 rejected both new positives at MatchArm as intended. Build309
caught incorrect Children invocation and missing explicit End destination types;
indexed child access and bool/result destination types corrected those calls.
Job310 clean Debug build passed38/39 executions and19/19 negatives; the one
failure was an invalid integer print fixture, not a binding failure. Replaced
that print with typed comparisons and exact byte output. Job311 passed42/42
executions and19/19 negatives including reordered bindings, guard-once overlap,
arrays and counted return. The expanded matrix/regression job313 finished with exit zero. Its saved log
confirms eight43/43 execution and22/22 rejection summaries: both compiler
configurations, both layouts, production/runtime-debug, C O0/O2. Retained suites
passed in both configurations: tuples22/22 executions26/26 rejections;
matchtype18/18 executions13/13 rejections plus1 IR selection and3 corruption
controls; Chapter14 ordered-call safety18/18. Debug build310 and Release build313
were clean. Inputs remained frozen through terminal completion and are now
unfrozen. Whitespace checks passed. No cumulative campaign or acceptance claimed.


## Tuple match patterns — copied leaves and preserved borrow targets

Bill requested `(val1, val2)` matching, including clear types for every binding.
This increment admits tuple subjects with recursive tuple, name and discard
patterns. Tuple shapes must agree exactly, including singleton shape. An unguarded
shape-only pattern is irrefutable; a guarded pattern does not establish coverage.
Locals remain immutable ordinary copies. Existing alternative agreement applies
to their complete name/type sets. Root whole-value name patterns, literal tests,
and nested enum patterns remain separate work.

CheckMatch validates shape before coverage and recursively creates leaf symbols
in the existing arm scope. Shared binding logic rejects a tuple pattern applied
to a scalar enum payload instead of indexing a nonexistent tuple component.
Lowering declares holders recursively and uses SelectTuple plus the ordinary
ReadKind and Store operations to copy named leaves. It does not move the subject
or prematurely release discarded contents. The match snapshot remains alive
across candidate arms and guard failure. Existing selected-body and rejected-path
ownership transfer/cleanup is unchanged. No persistent fields or IR kinds added.

Borrow analysis registers every leaf in the arm cleanup frame. For borrowed
contents, entrySubject supplies the already-evaluated scrutinee's ordered target
inventory. Each named leaf gets FixedTarget occurrences and StoreContained edges
to its source slice. Wildcards advance over their reference occurrences without
releasing snapshot contents. Inventory counts are checked before and after the
walk. This reuses declaration-destructuring target propagation, not its move and
discard-release schedule. The distinction matters: aliases copy target identity,
not the target's lifetime, and a discarded earlier reference must not shift the
following binding onto the wrong target.

Baseline330 rejected all three initial positives at unsupported Match. Draft349
was refused before any compiler write: its assumed enum type representation and
APIs did not match actual nominal-type/checker declarations. Rewritten against
actual source, build361 was clean and passed3 executions/1 rejection. Expanded
Debug362 passed49 executions/28 rejections with a temporary explicit borrowed
subject rejection. Alias baseline368 rejected the two intended positives at that
gate. Alias implementation372 hit a C# local-name collision with the existing
destructuring cursor; renamed the arm cursor patternTargetOffset. Clean build373
passed8 tuple executions/7 intended rejections, including before/after replacement
and the discarded-target-offset control. Inputs for expanded verification are
frozen through terminal completion. Clean Debug build376 passed52 execution/32
rejection cases, including helper alias invalidation and a failed guard that
invalidates a later arm's borrowed target. Job378 built Release cleanly and passed
the remaining seven configuration/layout/runtime combinations at52/52 executions
and32/32 rejections each, with emitted C at O0/O2. The unchanged Debug default
combination was not repeated. Both configurations also passed retained tuples
22 executions/26 rejections, matchtype18 executions/13 rejections plus1 IR check
and3 corruption controls, and Chapter14 ordered-call safety18/18. The saved logs'
summary counts and terminal exits were verified. Whitespace passed. No live jobs
or freezes remain. No full cumulative campaign, independent review,
reconstruction or acceptance claimed.

## Boolean selective patterns and correlated coverage

Boolean literals are now admitted in enum payload and tuple-component patterns.
Their type must be exactly bool. Other literal kinds and nested enum patterns
remain unsupported; runtime support is not implied by the coverage algorithm.

Coverage no longer counts variant names. CheckMatch specializes a transient matrix
of unguarded pattern rows over the subject types. Tuple specialization expands
components while preserving each row's correlations. Enum specialization selects
each variant and expands its payload. Boolean specialization requires both true
and false. Bindings and wildcards specialize to unrestricted components. Other
domains require an unrestricted row component, not a sample of literal values.
An empty row set fails; a fully consumed nonempty row succeeds. An unrestricted
whole row short-circuits remaining product expansion. Guarded rows never enter
the matrix. This rejects a diagonal-only boolean pair despite each coordinate
independently containing both values. Coverage runs after pattern binding facts
have established actual local/variant identities.

Lowering tests the tag before accessing enum payloads, then tests boolean leaves
before copying any owning binding into the shared arm holders. Nested tuple tests
traverse addresses rather than copying their containers. Failed structural
alternatives leave holders empty; the first successful alternative supplies the
bindings and the arm guard runs once. Existing result transfer and guard-failure
cleanup remain in force. Literal leaves are not locals or borrowed targets.
No persistent model state, ownership relationships or IR kinds were added.

Baseline391 failed the two positives at PatternLiteral. Atomic draft402 refused
a lowering anchor before publishing either compiler file; its tuple helper
assumption was replaced with actual SelectTuple address operations. Build404
was clean. Focused405 passed two executions/two rejections and the full prior
suite at54 executions/34 rejections. Expanded clean Debug build407 adds owning
alternative/return, nested tuple, guard fallthrough, wrong-type and incomplete
product controls. Job407 completed58/58 executions and37/37 intended rejections in Debug default
layout. Job412 built Release cleanly and completed the seven remaining
configuration/layout/runtime combinations at58/58 executions and37/37 rejections
each, with C at O0/O2. Both configurations passed retained tuples22/26,
matchtype18/13 plus1 IR and3 corruption checks, and ordered-call safety18/18.
All numerical summary counts and terminal exits were verified from saved logs.
Whitespace passed. No live job or freeze remains. These are focused regressions,
not a full cumulative Chapter15 campaign, review, reconstruction or acceptance.


## Integer selective patterns

Integer leaves in tuple and enum payload patterns reuse CheckInteger with the
subject component as context. PatternNegative supplies its integer child and
negative flag, preserving signed-minimum range checking. Explicit suffixes must
match the component type exactly. The existing SemanticFact.IntegerConstant owns
the mathematical constant; there is no separate literal registry or runtime opcode.
Lowering loads and compares in that exact type before installing copied bindings.
Negative literal leaves, like boolean leaves, are never local holders.

Coverage specializes each distinct integer constant while preserving the remaining
pattern columns. If distinct constants cover the entire finite domain, these
branches suffice; otherwise unrestricted rows must also cover the remaining-value
category. Domain cardinality uses BigInteger and the integer width, not enumeration.
The public u8 fixture enumerates 256 arms deliberately to test that proof, with a
255-arm rejection control. Correlated tuple holes, signed boundaries, overflows,
suffix mismatch and owning alternatives provide complementary contracts.

Baseline427 rejected PatternNegative as expected. Build429 caught incorrect local
names in the new coverage block (type/remaining instead of head/tail); corrected
build432 was clean and passed one execution/two intended rejections. Source
inspection also corrected an inherited note: the existing literal checker defaults
to i32 and parses decimal spellings, not the broader integer formats claimed there.
Expanded Debug433 passed62/62 executions but42/43 rejections: the explicitly
suffixed mismatch compiled because RequireType permits assignment conversion.
Replaced that call with canonical identity checking, preserving literal range
checking. Clean Debug437 passed all4 new executions and6 intended rejections.
Verification438 exited zero: clean Release build; full default suite in both
Debug and Release at62/62 executions and43/43 rejections; new integer contracts
in each remaining layout/runtime mode at4/4 executions and6/6 rejections (C O0/O2).
Both configurations passed retained tuples22/26, matchtype18/13 plus1 IR and3
corruption controls, and ordered-call safety18/18. The terminal receipt contains
all expected summaries; whitespace passed. No full cumulative or acceptance claim.
No live verification job or source freeze remains.

### Nested enum storage and finite layout

Nominal enum payloads now admit other nominal enums, including forward declarations.
`HasFiniteLayout` follows each variant's real payload fields as inline edges,
just as it follows struct fields and tuple components. The checker runs enum
layout validation after all fields have been resolved. Direct and mutual inline
cycles reject with LYC341, even when another variant is payload-free. Arrays
and object handles remain fixed-size indirection boundaries. This change does
not admit struct payloads or ordinary nonowning object handles.

Ownership classification already recursively visits enum payloads. Runtime
copy/drop continues to select only the active variant at every nesting level.
Public controls cover forward construction/copy, nested array copies, counted
cleanup, and direct/mutual cycles. Derived before/after-last-borrow-use controls
were inspected to confirm both the nested declaration and constructor changed;
they exercise conservative finalizer effects in checked but uncalled helpers.
Nested variant-pattern syntax remains separate work: these programs extract
an inner enum with an ordinary binding and match it in a second expression.

Baseline job 449 rejected nested storage at VariantField (LYC306). Job 452
built Debug cleanly and passed the forward-storage execution and two cycle
rejections. Job 454 passed three storage executions and two cycle rejections.
Job 456 completed with exit zero: the full Debug enum suite passed 66/66
executions and 46/46 rejections; nested controls passed 4/4 executions and 3/3
rejections in each Debug/Release, AoS/SoA, production/runtime-debug combination,
with C O0/O2. Release built with zero warnings/errors. The saved log is
`/tmp/ch15-nested-enum-verification.log`.
No chapter acceptance, review, commit, or full cumulative result is implied.

## Variant spelling and recursive name resolution decision

Bill delegated this choice with two priorities: easy use and a compiler that is simple to enhance. Chosen: payload-free variants accept bare values as well as empty calls; preserve existing call spelling. Expressions use ordinary lexical lookup first, then a known expected enum, then a unique accessible variant; no overload search by payload shape or type. Bare payload-bearing variants are errors, not function values. Qualification is explicit and unambiguous. Patterns instead resolve recursively against the matched type: its variant wins, otherwise a bare name binds an immutable copy; no unrelated-enum search or implicit comparison to lexical values. Qualified/constructor-shaped patterns must select a valid variant. All binding no-shadowing rules remain.

The root specification now includes precedence, failure behavior, examples, and the distinction between expression and pattern lookup; D6 no longer calls this precedence open. At this decision checkpoint, implementation and new public contracts were pending; bare construction has since been implemented and verified below. Nested variant patterns remain unimplemented. Reuse one variant-resolution path for both expression spellings rather than duplicate lookup or ownership logic.

### Bare variant value implementation

Added shared local ResolveVariant in Check.cs for called and bare expressions. Lexical bindings win; direct nominal expected enums are authoritative; otherwise actual enum member scopes supply a unique candidate. Bare Name/Member expressions accept only zero-field variants and record the actual variant semantic fact. Borrow traversal skips these argument-free constructions (a qualifier is not a runtime receiver), and lowering emits the existing zero-input EnumValue with normal enum ownership classification. No new model relationships or IR kinds.

Baseline job515: 1/4 execution and 1/5 intended rejection contracts passed; failures established the missing bare lookup. Job519: clean Debug build and all4 execution/5 rejection cases passed. Added called no-fallback and mixed-arity ambiguity controls, making seven negatives. Verification job521 completed with exit0; saved log /tmp/ch15-bare-verification.log and numerical readback528 confirm clean Debug/Release builds, each full default enum suite70/70 executions53/53 rejections, new bare slice4/4 executions7/7 rejections in each remaining SoA production/AoS debug/SoA debug mode, C O0/O2 throughout. Both configurations also passed retained tuples22/26, matchtype18/13 plus1 IR selection and3 corruption controls, and cross-call safety18/18. Whitespace passed. This is focused implementation verification, not full cumulative chapter acceptance. Input freeze ended. Nested-pattern syntax remains unimplemented.

### Nested-pattern implementation baseline

After the bare-variant milestone, added public execution contract
`nested-pattern-tags-and-binding`: `Wrapped(Number(number))`, `Wrapped(Empty)`,
and outer `Missing` must dispatch with exact output `NEM`. Job 539 ran only this
contract against the existing Debug assembly and rejected the nested constructor
with LYC306 (0/1 execution contracts). This is the intended unsupported-feature
baseline, not a passing implementation or a new full-suite receipt.

The next implementation must recursively record variant identities before local
binding registration, test each nested tag before reading its payload, and defer
binding copies until the complete structural pattern succeeds. EnumPayload
produces ordinary copied values, so temporary owners introduced by recursive
selection also need explicit region cleanup. Existing alternative binding-name
and canonical-type equality, guard-once selection, false-guard cleanup, and
correlated exhaustiveness rules must remain intact. No compiler change was made
for this baseline; nested patterns remain unimplemented.

### Recursive enum patterns — implementation and verification in progress

Resolved nested variant identities against each matched component's nominal enum,
including qualified names and nullary call-shaped patterns. Bare nonvariant names
remain immutable bindings. The shape walk records actual variant symbols; binding
and borrow-holder walks descend their actual payload fields. Alternatives still
share the first arm's local symbols and require identical canonical binding types.
The existing correlated coverage matrix now receives recursive variant facts.

Lowering guards every nested EnumPayload read with that variant's EnumIs branch.
Nested predicates yield booleans before any leaf binding copies are installed.
Successful binding extraction recurses separately, transferring ordinary copied
leaves into the predeclared holders; guard selection and guard-once behavior are
unchanged. Temporary copied enum payloads use the existing owner inventory and
explicit cleanup. Cleanup gained an optional first-owner boundary so selection
sharing an enclosing tuple region releases only its own new temporaries.

Failure evidence: job574 caught private Children access and a nonexistent Load
helper; corrected to indexed child traversal and explicit address-only loads.
Job576 then passed the first nested dispatch case. Full Debug job577 failed five
of 71 executions because initial whole-region cleanup released preexisting tuple
snapshots and borrowed source contents; all53 rejections passed. The bounded-owner
cleanup correction yielded job584 terminal0 with71/71 executions and53/53
rejections. Added counted guard-return, array alternatives, qualified tuple,
recursive bool coverage and four negative controls. Job589 found a compiler crash
in qualified patterns: Member holds the member token itself, with only a qualifier
child, not a second name child. Corrected to the existing outer-pattern convention.
Job591 clean Debug build passed5/5 nested executions and4/4 rejections at O0/O2.

Job592 completed with exit0; saved log `/tmp/ch15-nested-verification.log` was
checked for numerical summaries in both configurations. Fresh Release build had
zero warnings/errors. Full default enum suites passed75/75 execution cases and
57/57 rejections in Debug and Release. Nested5/5 execution and4/4 rejection controls
also passed the other three layout/runtime modes per configuration, at C O0/O2.
Both configurations retained tuples22/26, matchtype18/13 plus1 IR check and3
corruption controls, and ordered-call safety18/18. This is not a full75-case
eight-mode matrix or cumulative chapter acceptance. No review, reconstruction,
installation or commit was performed. The verification input freeze is ended.


### Generic enum foundation: specialization ownership

The first public generic-enum contract uses `Box<i32>` and `Box<bool>`,
including repeated `Box<i32>` parameters and returns. Baseline job 620 rejects
`TypeParameters` with LYC306; generic enum source admission is still pending.

`GenericSpecialization` now owns a concrete `Declaration` rather than a
function-only relationship. Its template and concrete declaration must have
the same kind (function or enum). Existing analysis/template ownership,
ordered canonical type dependencies, cloned syntax, scope backlinks, and
retirement order remain authoritative. `ConcreteFunctions()` explicitly
filters function templates, preventing future enum entries from entering IR
function lowering. No parallel enum instance cache or copied binding table
was introduced.

Several atomic edit attempts refused inaccurate source anchors before writing;
these were not successful changes or builds. The applied refactor first
failed compilation on a remaining `Function` property pattern in syntax
retirement. Updating that pattern preserved the published-syntax mutation
guard for both declaration kinds. Job 644 then built Debug with zero warnings
and errors and passed retained generics (17 execution, 10 rejection) and
matchtype (18 execution, 13 rejection, one IR selection check and three
corruption controls). Only subsequent changes were diagnostic/comment wording.
Release and model-retirement verification remain pending; this is not evidence
that generic enum construction, inference, or recursive layout is implemented.

Next: register enum templates without resolving dependent fields, instantiate
through explicit type arguments using the existing canonical specialization
cache and cloned declaration scopes, then resolve payload types through those
scopes. Recursive instances must enter the cache before their fields are
resolved; finite-layout checking must wait until relevant fields are complete.

### Generic enum explicit type-argument slice (verified)

The concrete specialization relationship now names a `Declaration`, constrained to the template's kind, rather than a function. Function lowering enumerates only function specializations; enum layout validation enumerates only enum specializations. Existing attachment, cloned-syntax ownership, canonical type dependencies, and teardown are reused rather than duplicated.

Explicit `Box<i32>` type applications create/cache concrete enum declarations. Type parameters are ordinary `Type` symbols in the concrete enum member scope. Lexical lookup exposes only these specialized-enum type bindings, not receiver fields or variants. Ordinary and specialized enums share variant declaration and payload-field resolution helpers. Identity is published before fields resolve so recursive references hit the cache; complete instantiated layouts are checked after body checking and before lifetime analysis. Generic templates are not constructed or resolved as ordinary enums. Global variant fallback does not enumerate the incidental instance cache.

Two implementation assumptions failed and were corrected: parser type applications are `TypeApplication(base, TypeArguments)`, not children on `TypeName`; ordinary lexical lookup deliberately skips member scopes, requiring the narrow type-binding exception above. The original public fixture also accidentally shadowed its `number` function with a pattern binding; renamed that binding rather than weakening no-shadowing.

Job 689 passed explicit scalar specialization at C O0/O2 and retained generic functions (17 execution / 10 rejection). Job 691 passed two explicit generic-enum execution controls and six compile-only negatives: scalar identity and distinct arguments, array-owner copying, missing/excess arguments, nongeneric application, nominal specialization mismatch, direct and mutual inline cycles first discovered in a function body. Debug builds were clean. Job 692 exited zero: both Debug and Release full enum suites passed 77 execution / 63 rejection cases; focused generic-enum controls passed 2 execution / 6 rejection cases in each remaining layout/runtime mode; retained generic functions passed 17/10 and matchtype passed 18/13 plus one IR check and three corruption controls in each configuration. Both builds succeeded. Log: `/tmp/ch15-generic-enum-explicit-verification.log`.

Still unfinished: generic constructor inference without expected type, explicit qualified generic constructor/pattern syntax, broader payload families, anonymous unions, remaining pattern forms and explicit payload-reference lifetime rules. This slice is not Chapter 15 acceptance.

### Generic variant discovery and payload inference (verification running)

Variant lookup now counts source enum declarations, including uninstantiated generic templates, before examining payload arity or types. It never searches the specialization cache to discover names: that would make ambiguity depend on prior use order. Qualified template names can take their concrete specialization from an expected enum type. Otherwise the selected variant's payload syntax is matched against argument types using the same structural, exact-canonical binding helper as generic functions. Arguments are checked once in source order; their checked types are returned to constructor validation, not checked again. Missing type bindings diagnose instead of inventing defaults. Explicit and inferred type arguments share `InstantiateEnum`, canonical caching, scope ownership, and complete-layout validation.

The public baseline (718) failed all three original execution controls and all three intended rejections; notably the generic/nongeneric name ambiguity incorrectly compiled before discovery included templates. The first build caught an invented `IsGenericTemplate` helper; corrected to the actual type-parameter/specialization condition. Initial expected outputs were Python strings instead of the harness's byte strings; corrected without changing output semantics. The new counted fixture also needed supported member separators and a helper-function cleanup boundary instead of an unsupported standalone block. These fixture failures did not establish runtime ownership evidence.

Focused job 727 passed five execution and three rejection controls at C O0/O2: scalar and array-element inference, qualified expected i64 context, counted ownership/copy cleanup, once-only left-to-right argument effects, conflicting repeated types, underconstrained empty variant, and generic/nongeneric name ambiguity. Clean Debug build preceded this run. Job 729 is running the full enum and retained generic/matchtype suites in Debug and Release, plus the inference slice in all remaining layout/runtime modes. Log: `/tmp/ch15-enum-inference-verification.log`; terminal receipt pending.

The specification now states template-aware discovery, exact structural inference after name selection, expected-type specialization, and underconstrained errors. This increment does not establish nested generic type-application inference, explicit qualified generic constructor/pattern expressions, anonymous unions, broader payload admission, or remaining reference-pattern safety. No acceptance/review/reconstruction campaign has run.

Job 729 stopped with exit 1 during retained Debug generic-function checks, after the full enum suite (82/66) and focused inference modes passed. The resolver accessed `Text(name)` before rejecting `Generic` callee wrapper nodes, which have no name token; generic-function calls crashed. Release did not run. Corrected the helper to decline non-Name/non-Member syntax before token access. This is a shared-path regression, not an inference fixture failure. Retained generic verification and the complete two-configuration campaign must pass after this correction.

Corrected campaign 738 exited zero. Both Debug and Release built cleanly and passed 82/82 enum executions, 66/66 rejections, five inference executions/three rejections in each remaining layout/runtime mode, retained generic functions 17/10, and matchtype 18/13 plus one IR check and three corruption controls. Log: `/tmp/ch15-enum-inference-corrected-verification.log`. This supersedes the pending receipt, not the retained failed run 729.

Follow-on admission audit: generic parameter duplicate/shadow validation currently runs only over function templates. Enum templates need the same declaration validation before instantiation or inference, including unused templates. This is the next correction before further generic syntax work.

Enum template admission correction: baseline 750 incorrectly accepted both unused duplicate and shadowing generic parameters. `ValidateGenericParameters` now shares the existing function rule with enum templates after all global declarations are known and before payload resolution. It returns the transient checked-name set for the function-specific value-parameter collision checks. No extra persistent state. Helper extraction initially exposed a nullable scope-flow warning treated as an error; corrected the live-declaration scope access. Job 753 built Debug cleanly and passed all seven generic-enum execution/eleven rejection controls plus retained generic functions 17/10. This later helper extraction and its two added negatives have not yet been Release-tested; the earlier full two-configuration receipt 738 remains scoped to the preceding source.

### Explicit generic variant expressions

`Box<i32>.Item(42)`, `Box<i32>.Empty`, and `Box<i32>.Empty()` now use the existing enum specialization cache. The expression parser already supplies a `Generic(Name, TypeArguments)` qualifier; `ResolveVariant` resolves that qualifier before runtime member access. `SpecializeEnum` accepts that syntax as well as type applications, with the same argument-count checks. Explicit type arguments are authoritative: an expected `Box<bool>` does not replace a written `Box<i32>`.

Public contracts cover payload construction, bare/called empty variants, wrong argument count, type arguments on a nongeneric enum, and conflicting contextual types. Baseline job 762 rejected the feature at unsupported Member/Generic; Debug build and first three contracts passed in 764. Expanded verification job 765 exited zero: clean Debug/Release builds, full enum suites 83 execution and 71 rejection cases each, retained generic and matchtype regressions, and explicit-qualification controls across all layout/runtime modes. The latest generic-parameter admission correction is included in these builds. No generic-qualified pattern claim follows from expression support.

### Generic-qualified patterns

The parser now has a pattern-specific qualified-name routine, mirrored by `PatternQualifiedName` in the public PEG grammar. Type arguments precede a dot and variant name, so `Box<i32>.Item(value)` parses without treating `Box<i32>` alone as a pattern. Root and nested checks share one qualifier check: a resolved template may own the matched specialization; explicit arguments must resolve through the canonical cache to exactly the matched declaration. No new runtime operation or binding ownership rule is involved.

The shared check explicitly requires a nonnull resolved symbol before comparing optional template relationships. Without this guard, an unknown qualifier and an ordinary enum's absent template would compare equal. A public negative retains that edge. Baseline 779 rejected explicit syntax; Debug 786 passed the first execution and two rejection contracts. Expanded job 788 exited zero: clean Debug/Release builds; full enum suites 84 execution and 74 rejection cases each; retained generic-function suites; focused qualified-pattern controls in the remaining layout/runtime modes; six public syntax fixtures against each compiler configuration and PEG; and the retained default PEG suite. The null-identity correction is included. New syntax fixtures live in `graders/ch15/enum-pattern-syntax.json`.

### Unused generic enum headers

Templates now validate variant names, payload-field duplicates, type-parameter/variant collisions, and nonempty variant lists before specialization. These are syntax-independent checks using transient name sets, not concrete symbol publication or payload type substitution. Baseline job 803 incorrectly accepted all four malformed unused templates. Job 806 built cleanly and rejected all four; job 808 exited zero with clean Debug/Release builds and full enum suites of 84 execution and 78 rejection cases each. Numerical summaries were inspected in `/tmp/ch15-unused-enum-verification.log`.

### Inference through generic enum applications

The shared `MatchTypePattern` now takes the template declaration scope. For a type application such as `Box<T>`, it resolves `Box` there, requires the actual nominal specialization to have that exact template and argument count, and pushes corresponding canonical argument types onto its existing work stack. Both generic functions and enum constructors use this operation. No name-based reconstruction or new substitution cache is involved; concrete leaves are still checked against the completed signature. Public controls cover constructor/function inference, wrong-template rejection, and repeated-parameter conflicts. Baseline 816 failed both positives; the negatives initially rejected merely because inference was missing. A nullable-flow build error in 819 was corrected after the nonreturning diagnostic guard; clean Debug job 821 passed two executions and two rejections. Job 823 exited zero: clean Debug/Release builds, full enum suites 86 execution and 80 rejection cases each, retained generic functions 17 execution and 10 rejection cases each, and the two execution/two rejection nested-inference controls in all remaining layout/runtime modes. C execution uses both O0 and O2. Summaries and terminal receipt were inspected in `/tmp/ch15-nested-inference-verification.log`.


## Implicit wrapping: verified scalar boundary slice

`SemanticTypes.ScalarWrappingVariant` is a declared, pure query over actual enum
variants and fields. It admits only exact integer/bool payload identity and returns
no candidate for absent/ambiguous/unsupported conversions. This deliberately does
not extend arithmetic `CanWiden`. `RequireType` accepts the query, and ordinary
value arguments now reuse `RequireType`; reference arguments retain exact storage
matching. Lowering reuses the query and emits existing `EnumValue` after transferring
the already-evaluated scalar. No new semantic facts, model relationships, or IR
kinds are introduced. Owning sources remain rejected pending a separate audit.

Baseline 844 rejected the positive return conversion. Build 854 caught an incorrect
Bool kind assumption, fixed to Scalar/ScalarKind.Bool. Probe 856 exposed the separate
argument compatibility branch; consolidating that branch produced passing 859.
Full Debug 860 passed 87 executions/82 rejections and retained generics 17/10.
Expanded focused 869 passed three executions/four rejections, including once-only
left-to-right evaluation and exact i32 selection beside an i64 alternative.
Job 870 completed successfully: Debug and Release each passed 89 executions/84
rejections in default mode and retained generics 17/10. The wrapping slice passed
3/4 in the other three layout/runtime modes for both configurations, C O0/O2.
Receipt: /tmp/ch15-scalar-wrapping-verification.log. Whitespace passed. This is not
a full eight-mode matrix, chapter acceptance, review, reconstruction or commit.
The first documentation edit (880) refused its anchor before any writes; the
subsequent exact-read edit records the terminal receipt rather than pending status.

Lesson: expected-type value injection must remain separate from arithmetic
widening, and reference storage must remain exact. Correct copy/drop emission alone
will not establish owning injection's lifetime effects; that is the next slice.

### Exact owned-payload injection

`WrappingVariant` generalizes the scalar query to exact canonical payload types
already admitted by enum declaration checking. It still counts actual single-field
variants, rejects ambiguity, and performs no numeric or recursive conversion search.
Lowering reuses operand transfer followed by `EnumValue`; ordinary expected-type
holders and declared call parameters retain their existing cleanup/effect analysis.
No new semantic registry, IR operation, or payload admission exception was added.

Baseline 891 rejected all three initial positives at the expected type boundary.
Clean Debug build 892 passed counted return/argument cleanup, independent array
storage, and the before/after-last-borrow-use pair. The invalid helper remains
compile-only. Expanded 893 passed five executions/two rejections, adding nested
owned enums, already-nullable counted payloads, and owned-payload ambiguity.
Job 894 completed successfully: Debug and Release each passed the full default
enum suite (94 executions/86 rejections) and retained generics (17/10). All eight
wrapping executions and six rejections passed in the remaining three modes per
configuration, with C O0/O2. Receipt: /tmp/ch15-owned-wrapping-verification.log.
This is focused cross-mode verification, not the full 94-case eight-mode matrix.
Direct nonnullable-to-nullable payload conversion is not implemented by this exact
matching increment. Specified interface compatibility is not established either.

### Direct nullable-compatible injection and union identity

Wrapping selection now counts exact and direct nonnullable-to-nullable payload
compatibility together; neither takes priority. Lowering converts the evaluated
operand to the actual payload field type before transfer into EnumValue. Numeric
widening and recursive injection searches remain excluded. Baseline 905 exposed
both missing admission and incorrectly accepted exact/nullable ambiguity. Clean
Debug 908 passed the two execution/two rejection controls, including the intended
LYC326 lifetime failure rather than an earlier typing error.

Job 909 completed successfully: Debug/Release full default enum suites each 96
executions/88 rejections; retained generics 17/10; all wrapping controls 10/8 in
remaining SoA, runtime-debug, and combined modes per configuration, C O0/O2.
Receipt: /tmp/ch15-nullable-wrapping-verification.log. This is not a full-suite
eight-mode campaign or chapter acceptance; interface compatibility remains open.

Bill approved set-like anonymous union identity: flatten nested unions, disregard
order, collapse duplicates, and reduce a singleton to its sole type. The language
specification now records this decision. Runtime implementation is still pending;
structural unions must not be disguised as synthetic nominal enum declarations.

### Singleton anonymous-union normalization

ReadType now resolves duplicate-only UnionType alternatives to the sole existing
canonical type, preserving ordinary admission rules. Nested duplicate unions
reduce recursively. No runtime tag, storage wrapper, or persistent identity is
created. Distinct alternatives remain explicitly unsupported pending the actual
structural union model, not silently discarded.

Public scalar signature, array-copy independence, and counted-finalizer contracts
failed with unsupported UnionType in baseline 920. Clean Debug build and focused
execution 922 passed all three. Job 923 then passed all three in eight
configuration/layout/runtime combinations at C O0/O2, plus retained generic
functions 17/10 in each configuration. Receipt:
/tmp/ch15-singleton-verification.log. The full enum suite was not rerun after this
singleton-only change; 96/88 belongs to the preceding nullable milestone.

Next design: use set-like canonical union keys in the existing analysis type
buckets, with real component dependencies and reverse retirement relationships.
Tuple component links currently name their parent Tuple; generalizing that owner
must preserve ordered tuple identity while unions compare membership. No model
refactor has been made yet. Anonymous-union extraction syntax is unspecified;
Cadence proposed `binding: Type` patterns and is awaiting Bill's decision before
implementation. No new syntax is accepted merely by this proposal.

### Anonymous union canonical model and typed-pattern syntax

Bill approved `binding: Type` payload patterns. The spec now requires exact
canonical alternative selection, immutable payload copies, normal ownership,
and ordinary guarded/exhaustive matching. The scalar tag/identity public baseline
`union-scalar-tag-and-identity` remains pending; baseline 931 failed at the colon.

Common now declares SemanticTypeKind.Union and UnionType/UnionHash operations.
UnionTypes.cs flattens nested canonical unions, deduplicates actual identities,
returns singleton identities directly, and interns sets in existing TypeBuckets.
Commutative identity hashing only selects buckets; exact membership decides reuse.
Retained component order is internal tag layout, not source identity. Component
links now name their strong parent Container rather than Tuple, with unchanged
atomic reverse links. Constructor validation requires union keys flattened and
unique; tuple identity remains ordered. No synthetic nominal symbols or second
alternative registry were introduced. Source ReadType still admits only singleton
unions; multi-alternative storage/checking/lowering/emission is not enabled yet.

New real-model harness graders/ch15/union_model.py compiles actual compiler sources
with its test entry point, empty NuGet source configuration, no external packages.
Seventeen contracts cover canonical reorder/flatten/deduplicate/singleton behavior,
ordered tuple distinction, foreign/retired refusal, container detach, and reverse
retirement cascades. Initial build 935 failed because an optional partial-constructor
default was repeated on the implementation; retained only on Common declaration.

Parser PatternTyped has direct Name and type children; PEG mirrors its syntax.
First parser change consumed declaration annotations through shared Pattern(),
causing four retained tuple failures in 951 (20/22 executions, 24/26 rejections).
Corrected with explicit allowTyped only from Match(), propagated to nested match
patterns; PEG has separate recursive MatchPattern rules. Declaration patterns keep
their old grammar. 955 restored Debug tuples22/26. This context distinction is a
necessary grammar rule, not a test expectation relaxation.

Corrected campaign956 TERMINAL0: clean Release; Debug/Release each17 real-model
contracts,11 hand-written syntax fixtures, implemented enum defaults99 executions/
88 rejections, tuples22/26; PEG11 chapter fixtures plus50 base fixtures. The single
pending multi-alternative runtime baseline was explicitly excluded, not counted as
passing. Receipt /tmp/ch15-union-foundation-corrected.log; failed951 retained at
/tmp/ch15-union-foundation-verification.log. No cross-mode runtime union evidence.

Next: admit canonical union types only with coherent scalar tagged storage,
unique injection, exact typed payload patterns, coverage, and tag-checked IR/C
emission. IrLiteral integer component indices already identify SelectTuple; union
operations can use the canonical container's checked component index rather than
variant symbols or duplicated type references. Preserve existing arm scopes,
copied bindings, guard-once behavior, and cleanup. Owned union alternatives remain
gated until recursively audited and tested.


## Scalar anonymous union runtime slice and initialization audit

Implemented canonical multi-alternative scalar source types, exact expected-type
injection, root typed payload patterns, canonical-alternative coverage, and existing
arm-local symbol/guard/value-result machinery. Shared UnionAlternativeIndex queries
actual canonical component links. No nominal enum symbols are fabricated. Pattern
shape facts are replaced through normal fact destruction before attaching local
binding facts; the syntax and local remain alive. SemanticTypes.Name now formats
unions rather than falling through to scalar tags.

Common IR declares UnionValue/UnionIs/UnionPayload. Integer literals identify the
canonical component; validation checks index range, exact input/output types, bool
tag tests, scalar-only alternatives, value results, and absent nominal symbols.
Lowering evaluates once, injects directly, and extracts only in a tag-success region.
C uses a uint32 tag and union payload; selected payload initializes before tag
publication. Safe extraction checks LYR014. Scalar copy/drop helpers do not retain
or traverse inactive storage. Internal UINT32_MAX empty state is never a source value.
Owning alternatives, recursive typed patterns, and wider-union conversion remain
closed pending coordinated implementation; this is not full union/chapter completion.

Failed build984 used guessed validator helpers; fixed to actual Require and operand
relationships, clean986. Emitter string escaping failed990, corrected plain escaping991.
Several checked scripts refused mismatched anchors before publishing;1001 incorrectly
continued to an unchanged-source build after script failure, then fail-fast restored.
No refused script's build establishes the proposed edit. Lesson: checked anchors
prevent partial publication but do not replace exact inspection of helper signatures.

Baseline scalar runtime1016 passed. Added one-time evaluation/false guards/replacement,
value matches/wildcards and seven negatives. Reference fixture first had wrong parameter
syntax, then missing declaration separator; corrected source reaches established LYC325,
not generic LYC304. Debug1027 full102 execution/94 of95 rejection, only that malformed
fixture failed. Campaign1051 terminal0 (/tmp/ch15-scalar-union-verification.log): clean
Release full102/95; corrected Debug negative; union6/7 remaining three modes per config;
retained tuples22/26, generics17/10, matchtype18/13+IR/corruptions, call-safety18/18 both
configs;26 canonical/model/IR checks including five bad-operation refusals. Source was
frozen through terminal. No malformed IR was emitted or executed.

Initialization audit found HasDefaultValue fell through true for Union. Direct union
arrays are gated but tuple arrays can contain unions. Compile-only1059 admitted resize;
I initially miscalled that admission the defect. Corrected assessment: resize may shrink,
so established policy guards non-defaultable growth at runtime (LYR011), including unsafe.
The defect was missing guard emission due to defaultability, not compile admission. The
old growth probe was never emitted/executed. Union now returns false like nominal types;
recursive tuples inherit false, empty arrays still return true. New model checks test all
three. Public union_defaults.py reuses exact located runtime-diagnostic harness; initialized
tuple-array copy/shrink control also passes.1063 cleanDebug29 model/IR and shrink1;1069 safe
and unsafe default modes each3/3 (two guarded failures and nested empty-array positive).
Lesson: audit permissive semantic-query fallthrough whenever adding a new type kind.
Cross-mode correction campaign1070 TERMINAL0; inspected totals in
/tmp/ch15-union-defaults-verification.log: all eight modes union7 execution/7 rejection,
initialization3/3 each safe/unsafe at C O0/O2; both configs retained array-default12/12
each safe/unsafe, tuples22/26, model/IR29. Inputs released after terminal. This is focused
post-correction evidence, not a fresh full enum run. No review/student/commit/installation
performed. Next: public nested typed-pattern contracts, then recursive checking/selection/
binding while preserving tag-before-payload and correlated coverage. No design decision
is pending for that increment; owning union alternatives and subset widening remain later.

## Tuple-contained typed union patterns

Public correlated tuple and nested-tuple guard/alternative controls first failed
with LYC306 at PatternTyped (1084). Recursive CheckTupleShape now validates the
selected type against the component union; binding uses the checked scalar type,
not the enclosing union. Existing correlated coverage specializes each union
alternative without losing surrounding tuple columns. Recursive lowering tests
only the union tag during selection, and extracts into the ordinary immutable
local only after all structural tests succeed. Existing local registration uses
that local's actual payload type; no new ownership/reference inventory is added.
The shared alternative guard still runs once, and false proceeds to the next arm.

1089 clean Debug: two new executions and two intended LYC304 rejections pass,
including a correlated coverage hole and absent typed alternative. Campaign1090
TERMINAL0 (/tmp/ch15-nested-union-verification.log): Debug and Release full enums
105 execution/97 rejection, retained tuples22/26 and matchtype18/13 plus IR checks;
new two/two slice in all remaining layout/runtime modes, C O0/O2. Inputs stayed
frozen through terminal verification. Scalar union payload
admission remains unchanged; owning alternatives and subset widening are not
established by this increment.

### Scalar union subset widening

The public contracts exercise binding, replacement, argument and return conversion, source evaluation once, reordered destination tags, and a three-alternative source requiring nested result joins. Missing alternatives and numeric-only compatibility reject with LYC304. The initial baseline rejected both valid conversions. A build caught method/property misuse of ComponentCount before execution; correcting the calls yielded three executions and two intended rejections in Debug.

`CanWidenUnion` is a shared exact-containment query, separate from arithmetic widening. Lowering uses the evaluated source and existing structured If/UnionIs/UnionPayload/UnionValue/Yield operations. Selected payloads are re-injected using destination canonical indices, never by copying numeric tags. An iterative chain avoids recursion over alternatives; else-result joins are completed inside-out. Scalar-only admission remains in force. Verified in `/tmp/ch15-union-widen-verification.log`: clean Debug and Release builds; each full enum suite 108 executions/99 rejections; retained tuple, generic-function, matchtype (including IR corruption), and call-safety suites; all three widening executions and two rejections in the other three layout/runtime modes per configuration, emitted C at O0/O2. This is full default-suite plus focused cross-mode verification, not a full eight-mode enum campaign.

### Primitive-array union ownership

The first public return/copy/replacement contract failed at the scalar-only gate
(1156). Union admission now additionally accepts rank-one primitive arrays, not
counted handles, structs, nested arrays, or other owning aggregates. Static
HasOwnedContents follows canonical union components. Lowering treats unions as
aggregate copies, transfers owned constructor inputs, registers UnionValue and
UnionPayload owners through the existing Add path, and uses distinct DropUnion
cleanup. The validator recognizes both consuming transfers and copied-owner
origins, checks exact payload types, and rejects cleanup of non-owning unions.

Generated union copy/drop helpers switch on the active tag. Extraction copies its
payload through CopyAt; it never aliases an array descriptor. Drop clears the
holder before dropping the saved active payload. The internal empty tag remains
cleanup-only, never a source default. Scalar subset-widening's existing extraction,
reinjection and Yield path now carries array ownership without another IR kind.

Several atomic edit scripts refused inaccurate anchors without writing compiler
files. A build then caught a guessed ElementType property; the actual canonical
relationship is Element. Corrected clean Debug1194 passed the first execution;
1195 passed guard/tuple and widening/argument controls. Full Debug1196 terminal0
passed 111 executions/99 rejections. Added two-array active-tag transition control:
1209 passed all four array-union executions at C O0/O2 and 35 real-model/IR checks,
including valid owned lowering and refusal of a UnionValue bypassing its Move.
No malformed IR was emitted or executed.

Campaign1210 terminal0 in /tmp/ch15-union-array-verification.log: clean Debug and
Release each passed full enums112 executions/99 rejections; retained tuples22/26,
generics17/10, matchtype18/13 with IR checks, call safety18; initialization3 in both
safe and unsafe emission; and 35 real-model/IR checks. All four array-union
executions also passed in the remaining three layout/debug modes per configuration,
with emitted C at O0/O2. No jobs or input freeze remain. This is not chapter acceptance,
full owning-union support, or a leak/sanitizer/performance proof. Static class-effect
traversal is not expanded here because admitted array elements are primitive;
counted alternatives require a separate finalizer/lifetime audit before admission.

### Nonnullable counted union alternatives

Counted admission is extended together with static `ContainedClasses` traversal
through canonical union alternatives. Static effects include every alternative;
runtime copy/drop still selects only the active tag. Existing shared counted
copy/release helpers and union owner transfers are reused. Nullable handles,
ordinary nonowning handles, and other aggregates remain gated in this increment.

Baseline1235 failed at LYC306 for both positives and the intended lifetime negative.
Clean Debug1239 passed retained-copy/replacement/finalization and the before/after
last-use lifetime pair.1242 adds return, subset widening, tuple extraction and
false-guard cleanup; all three executions/two rejections pass at C O0/O2. The
invalid lifetime helper remains compile-only; its required diagnostic is LYC326.
Ordinary class handles remain rejected with LYC306.

Campaign1243 completed exit0: clean Debug/Release, each full default enum suite
115 executions/101 rejections; retained tuples22/26, generics17/10, matchtype18/13
plus IR/corruptions, safety_calls18, union_defaults3 safe+3 unsafe, union_model35.
All three counted executions/two rejections passed the remaining three modes per
configuration, C O0/O2. Receipt: /tmp/ch15-union-counted-verification.log.
This is not a full115-case eight-mode matrix, chapter acceptance, leak proof, or
performance measurement. Inputs are unfrozen.


### Nullable counted union payloads — implementation, verification pending

Exact typed nullable inputs now pass the shared source/IR admission predicates.
The existing Class query follows Element, so static union finalizer-effect
traversal needs no duplicated nullable state. Shared active-tag copy/drop already
handles null. Focused Debug: four executions and one lifetime rejection passed
(C O0/O2); ordinary nullable handle rejection added for the broad campaign.

A derived widening fixture initially mixed nullable and nonnullable types and
created an unrelated extra owner. Readback caught this before gate admission;
it now constructs the typed nullable local inside make. Initial gate failures
alone did not validate the generated fixture bodies.

Campaign: /tmp/ch15-union-nullable-verification.log, pending. No counted-to-nullable
union injection compatibility expansion, review, or acceptance is claimed.

The first broad nullable run passed all 119 executions but one new rejection
fixture lacked declaration separators, producing LYC201 instead of the intended
LYC306. Corrected separators and verified that negative alone before restarting.
The failed receipt is retained at
/tmp/ch15-union-nullable-verification-failed-fixture.log.

Nullable campaign 1271 terminated successfully: clean Debug and Release each
passed full default enums119 executions/103 rejections, retained tuples22/26,
generics17/10, matchtype18/13 plus IR checks, safety_calls18, union defaults3
safe/3 unsafe, and model35. Focused nullable4 executions/2 rejections also passed
in the remaining three modes per configuration at C O0/O2. This is not a full
119-case eight-mode matrix. Receipt: /tmp/ch15-union-nullable-verification.log.

Review then strengthened the nullable controls: explicitly compare extracted
null/present values, and clear the original nullable owner before relying on
the saved union. A surviving setup owner could otherwise mask a missing retain.
Compiler unchanged; focused all-eight-mode rerun pending in
/tmp/ch15-nullable-strengthened.log.

Strengthened controls verified: job1279 terminal0, nullable4/2 in all eight modes,
C O0/O2. Saved totals checked; no compiler changes after broad campaign1271.


### Unique nullable-compatible union injection

Added UnionInjectionIndex separately from exact UnionAlternativeIndex. Expected-type
checking accepts exactly one identity or direct-nullable alternative; exact matches
have no priority over nullable-compatible alternatives. Numeric conversions and
conversion chains do not participate. Lowering converts the already-evaluated
source to the selected payload type, transfers its owner, then constructs UnionValue.

Subset widening must not use that compatible selection: it remaps each source
alternative to the exact destination index. The destination may contain both T
and T? without making an existing tagged T ambiguous. Its branch-local payload
is transferred directly into the destination UnionValue, preserving existing cleanup.

Focused Debug contracts passed nullable return/argument/binding/replacement,
exact subset widening into Box|Box?|bool, source evaluation once, finalizer timing,
and standalone ambiguity rejection. Added before/after-last-use finalizer-effect
controls with implicit nullable injection. First campaign import failed a fixture
transformation assertion (actual source used semicolon separators); corrected it,
with failed log retained. Compiler edits initially refused exact anchors without
writes; narrow source reads corrected the declarations and actual branch loop.

Broad verification passed, job1295 terminal0: clean Debug/Release full default
enums122 executions/105 rejections, tuples22/26, generics17/10, matchtype18/13
plus IR/corruption controls, cross-call safety18, defaults3 safe/3 unsafe, model35.
Focused injection3/2 passed in the remaining three modes per configuration, C O0/O2.
Numerical totals verified from /tmp/ch15-union-injection-verification.log.
This is not general interface conversion, chapter acceptance, or a full eight-mode
matrix of all enum cases.

### Root copied bindings

Plain root names now bind immutable copies of enum, tuple, and anonymous-union
subjects. Enum variant lookup takes precedence; qualified or constructor-shaped
unknown names still fail rather than becoming bindings. Shape facts are replaced
by actual arm-local symbol facts. Coverage uses those local facts as unrestricted
rows, but guarded rows still do not establish exhaustiveness.

Lowering declares the local holder, accepts the structural selection without a
tag test, and uses the existing type-specific copy and arm cleanup paths. The
subject is evaluated once; a false guard releases arm copies before fallthrough.
Lifetime analysis also captures contained reference targets and registers the
whole local in the arm cleanup frame. Copying a borrowed tuple preserves target
identity; it does not extend the lifetime of the referenced storage.

Three initial public baselines failed at the intended root restrictions. An
initial edit script refused its first mismatched anchor before writing compiler
files; exact source reads replaced that script. Focused Debug verification passed
five executions and four diagnostic rejections: independent owned copies,
variant precedence, evaluation once, false guards, owning return/finalization,
borrow last-use ordering, immutability, shadowing, and guarded incompleteness.
Invalid lifetime controls were compile-only. Root scalar subjects are not added.

Broad verification completed: job1337 exited zero; numerical summaries were
checked in job1349. Debug and Release each passed the full default enum suite
(127 execution / 109 rejection), tuples (22/26), generics (17/10), matchtype
(18/13 plus one IR and three corruption checks), 18 cross-call safety checks,
three safe and three unsafe union initialization controls, and 35 model/IR
contracts. The five root-binding executions and four rejections also passed the
other three layout/runtime modes per configuration, with emitted C at O0/O2.
This is full defaults plus focused cross-mode coverage, not the entire 127-case
eight-mode matrix. Receipt: /tmp/ch15-root-binding-verification.log.
No chapter acceptance, review, reconstruction, or commit is claimed.


### Root boolean and integer patterns

Root admission now includes bool and integer subjects, using the existing recursive
shape checker, literal range/type checks, and correlated coverage algorithm.
Integer literal facts retain their exact constants rather than being replaced by
root shape facts. Guarded rows still do not prove exhaustiveness.

Lowering sends scalar literal roots through existing value/address-aware leaf
comparisons and performs no binding installation for literals. Whole scalar
bindings store the already-evaluated value directly; address-backed and owning
copies retain their established type-specific read/copy operations. No new IR or
persistent matcher state is introduced.

Three baseline executions failed at the expected Match admission restriction.
Two atomic edit attempts refused mismatched lowering anchors before any writes;
then the coordinated checker/lowering edit built cleanly. Focused Debug passed
three execution and six diagnostic controls: bool coverage, signed boundaries,
alternatives, one-time evaluation, guard fallthrough, scalar copied value results,
incomplete coverage, suffix mismatch, overflow, and wrong literal type.
The lesson is that root scalar values must not be treated as addresses merely
because nested tuple leaves use address-based reads.

Broad verification completed with terminal job1380 exit zero. Clean Debug and
Release each passed full default enums130 executions/115 rejections, tuples22/26,
generics17/10, matchtype18/13 plus IR/corruption checks, cross-call safety18,
union initialization3 safe/3 unsafe, and model/IR35. The three executions and six
rejections additionally passed the remaining three layout/runtime modes per
configuration at C O0/O2. Numerical summaries were checked from
/tmp/ch15-root-scalar-verification.log. This is full defaults plus focused
cross-mode coverage, not all130 executions in all eight modes. Strings, null,
reference patterns, and chapter acceptance are not established by this slice.

## Variant tag-test increment

The previously parsed `value is Variant` expression now checks its once-evaluated
subject as an enum and resolves the tag within that nominal declaration. Plain
qualified names must select the concrete declaration or its generic template;
unknown tags and foreign qualifiers reject with LYC304. Unlike constructor value
lookup, an ordinary same-named local does not replace the static variant name.
No payload is extracted or bound. The semantic fact records the actual variant
and boolean result; lowering uses the existing EnumIs operation. The subject
keeps its ordinary region ownership and cleanup. Lifetime traversal visits the
checked subject; the static name has no value fact and is not evaluated.

Initial baseline reached unsupported VariantTest. The generic fixture first
accidentally spelled `>=` instead of separate closing `>` and assignment `=`;
that fixture was corrected. A checked edit refused its scheduler anchor without
writing; the corrected patch initially failed a C# local-name collision, then
built cleanly. Debug focused two executions/three diagnostic rejections passed.
Added counted cleanup and same-named-local controls before the broad campaign.
Broad verification job1418 exited zero. The saved receipt
/tmp/ch15-variant-test-verification.log records clean Debug and Release builds;
each full default enum suite passed 134 executions/118 rejections. Both also
passed retained tuples (22/26), generics (17/10), matchtype (18/13 plus IR and
corruptions), call-safety, union initialization safe/unsafe, and 35 model/IR
contracts. The four execution/three rejection tag-test controls passed the other
three layout/runtime modes per configuration, with emitted C at O0/O2. This is
full default coverage plus the changed slice across eight modes, not the full
134-case eight-mode matrix. Explicit generic type arguments in the `is`
qualifier, conditional binding, and let-else are not implemented here.

## Conditional copied bindings through a shared syntax view

`if let` retains the Chapter 3 `If(ConditionBinding(pattern, subject), ...)`
syntax contract. Parser normalization was rejected because the retained tree
contracts explicitly expose that structure. Bill approved a transient shared
view instead. Common declares value-like `PatternMatchView`; its implementation
borrows one syntax node and computes subject, arm, pattern, guard and body paths.
It stores no semantic facts, symbols, alternate tree or ownership inventories.
One-based arm indices preserve the existing match algorithms. A zero-pattern arm
means the implicit wildcard fallback; a null body means the empty missing else.

Checking reuses CheckMatch's recursive pattern validation, actual arm-local
symbols, copied bindings, coverage and assignment-state merges. CheckIf retains
its value-producing-else requirement before dispatching conditional bindings.
A missing else contributes the unchanged continuing assignment path. Nested
else-if keeps its ordinary conditional behavior. Lowering reuses selection and
binding copy machinery, evaluates the subject once, and routes the implicit
fallback to a block, another conditional, or unit. Borrow analysis shares
BuildMatch between matches and if-let, including both entry paths through
BuildIf for mixed else-chains. Copied references retain their actual target
identities rather than gaining a new lifetime.

Baseline job1450 failed both intended executions with unsupported
ConditionBinding. The first checked edit refused an ambiguous CheckIf anchor
before publishing any files; a unique anchor preserved its existing value-rule
check. Coordinated checker/lowering/borrow edits built cleanly. Focused Debug
job1478 passed eight executions and five diagnostic rejections: one evaluation,
false/no-else paths, branch scope, scalar and owning value else-chains, arrays
copied across replacement, counted return and finalization, early return,
immutable/no-shadow bindings, and borrowed tuple before/after-last-use ordering.
Invalid lifetime programs are compile-only. Broad job1480 exited zero; the
saved /tmp/ch15-if-let-verification.log numerical summaries were verified.
Clean Debug and Release each passed parser trees70, full default enums142/123,
tuples22/26, generics17/10, matchtype18/13 plus1IR/3corruptions, call-safety18,
union initialization3 safe/3 unsafe, and model/IR35. The eight execution/five
rejection controls passed the other three layout/runtime modes per configuration,
with emitted C at O0/O2. This is full defaults plus the changed slice across
eight modes, not all142 executions in all modes. The source freeze is released.
Conditional typed-pattern parser admission remains the next bounded correction;
let-else and chapter acceptance remain future work.

### Conditional typed-pattern syntax

Conditional bindings now call the match-pattern parser in both the handwritten
parser and the PEG Condition rule. Declaration parsing still uses its original
pattern/annotation boundary; no parsed node shape changes. Public controls add
scalar union selection, an owning array binding surviving replacement of its
source union, and a wrong-alternative type rejection. Three syntax fixtures cover
root/nested typed conditional patterns and a missing type. Baselines rejected
both positive programs at the colon (LYC201). After admission, one fixture exposed
an unavailable print_i32 helper; an explicit equality/output check corrected the
fixture rather than broadening the compiler. The syntax-fixture key names were
also corrected to the existing id/accept schema before recognition testing.
Job1508 exited zero. Clean Debug and Release each passed all ten if-let
executions/six rejections, parser trees70, retained tuples22/26, and all14
handwritten syntax fixtures. The two typed execution/one rejection controls passed
the other three layout/debug modes per configuration, with C O0/O2. PEG passed
all14 Chapter15 fixtures and50 retained grammar fixtures. Saved numerical summaries
were checked in /tmp/ch15-if-let-typed-verification.log. This bounded parser
regression campaign is not a repeated full enum campaign or chapter acceptance.
The input freeze is released.


### Let-else enclosing-scope copies

The transient PatternMatchView now also projects the existing Binding/Else
syntax, without rewriting the parsed tree or adding persistent symbol inventories.
Its successful branch has no source block. CheckMatch checks failure first,
requires CanContinue=false (LYC304 otherwise), then publishes immutable successful
locals directly in the enclosing scope. This ordering keeps those locals out of
the failure scope; ordinary duplicate/shadowing checks still apply. Only the
successful continuation contributes definite-assignment state.

Lowering reuses the existing tag/leaf selection and copied binding machinery.
Holders are initialized empty before selection and owned by the enclosing region;
the successful continuation yields unit, while the failure block does not return
to the declaration. Borrow analysis similarly visits failure before registering
successful pattern copies in the enclosing cleanup frame. Extracted
RegisterPatternCopies retains the existing ordered contained-target checks;
there is no new borrow mapping or fake syntax block.

Current admission is immutable, unannotated let-else with an initializer, using
the declaration parser's pattern forms. Mutable/reference/annotated forms and
conditional typed-pattern syntax in declarations are not silently admitted.
The generic language contract remains broader than this bounded implementation.

Baseline1526 rejected both constructor-pattern declarations with LYC306. Several
checked patch anchors refused before any compiler writes; a script correction
also accidentally targeted the checker instead of lowering, again refused. This
was patch-preparation churn, not compiler failures: inspect exact source blocks
instead of reconstructing identifiers or whitespace. Applied implementation1554
built cleanly; focused1555 passed2 execution/2 diagnostic cases. Expanded1560
passed7 executions/6 rejections, covering single evaluation, failure return,
independent array copies, returned counted payload, owning failure cleanup,
nested tags, before/after-last-use tuple references, immutability, shadowing,
failure scope, and partially continuing else rejection. Invalid lifetime cases
remain compile-only.

Broad verification1563 exited zero. Saved numerical summaries in
/tmp/ch15-let-else-verification.log were verified: clean Debug and Release each
passed full default enums151/130, parser trees70, tuples22/26, generics17/10,
matchtype18/13 plus1IR/3corruptions, call-safety18, union initialization3 safe
and3 unsafe, and35 model/IR contracts. The seven execution/six rejection slice
passed the other three layout/runtime modes per configuration, with C O0/O2.
This is full defaults plus the changed slice across eight modes, not all151
executions in all modes. The source freeze is released; chapter acceptance
remains separate. Loop failure-target cleanup is the next bounded control.

### Let-else loop-exit cleanup — verified

Two public execution controls exercise failed owning subjects through `continue`
and `break`, and successful counted copies through source replacement and
iteration exit. Finalizer markers prove cleanup before the next iteration or
post-loop statement. No compiler changes were required.

`/tmp/ch15-let-else-loop-verification.log` records both controls passing in all
eight Debug/Release, AoS/SoA, production/runtime-debug combinations, with emitted
C at O0/O2. This is a focused test-only extension to the preceding full campaign,
not another full-suite run or chapter acceptance.

### Typed root let-else annotations — verified

Bill approved using the explicit `else` to distinguish a typed payload pattern
from an ordinary declaration annotation. The parsed tree stays unchanged.
`PatternMatchView.TypedPatternType` reads the existing type syntax either from a
`PatternTyped` node or through a root name's real declaration parent to its
annotation sibling. No synthetic tree, symbol inventory, or conversion fact is
introduced. Only a plain immutable name with initializer and else is admitted.

Shape checking requires exact union membership and records the existing selected
payload fact. Coverage excludes typed names from unrestricted bindings. Selection,
copying, and binding types share the query; lowering retains UnionIs/UnionPayload
and the existing enclosing-region holder cleanup. Ordinary annotations keep their
existing meaning. Typed selection from a nonunion is rejected, not a cast.

Baseline positives failed at unsupported annotated Binding. The first fixture
append used the wrong rejection-list name and failed import before testing; fixed
to NEGATIVE_CASES. First implementation built, but the scalar false case reached
LYR014: the root-name selector bypassed leaf tests. Including typed roots in the
existing Payload/TestLeaves route fixed tag selection before extraction. This is
why successful payload copies alone did not establish correct matching.

Focused Debug: five executions and six exact diagnostic rejections passed,
including array independence, counted return after source replacement, owning
failure cleanup, selected-null payload, failure scope, immutability, divergence,
wrong alternative, nonunion rejection, and unchanged ordinary annotation.
The broad campaign `/tmp/ch15-typed-let-else-verification.log` exited zero.
Clean Debug and Release each passed the full default enum suite (158 executions,
136 rejections), parser trees (70), tuples (22/26), generics (17/10), matchtype
(18/13 plus one IR and three corruptions), cross-call safety (18), union defaults
(three safe and three unsafe), and model/IR contracts (35). The entire let-else
slice (14 executions, 12 rejections) passed in the other three layout/debug modes
per configuration, with emitted C O0/O2. Numerical summary counts were checked.
This is not the full 158-case eight-mode matrix or chapter acceptance.

Generated-C inspection of the public scalar fixture also confirmed ordering:
`/tmp/ch15-typed-let-else-example.c` copies the subject once at line 937, tests its
tag at 938, and reads the selected payload only inside the successful branch at
940–942. The false path reaches the written else without a payload read. The
safe extraction check remains present. Extra boolean branches come from shared
pattern lowering; no optimized-code or performance claim was made.

## Null literal leaves in nested patterns

Implemented `null` leaves inside enum payload and tuple patterns, including the
shared `if let` and let-else paths. Checking requires an already-nullable component;
there is no implicit wrapping or numeric conversion. Lowering emits the existing
typed `NullHandle` followed by equality, so AoS, SoA, and runtime-debug null
representations remain backend responsibilities. Null binds no local. Nullable
coverage still requires unrestricted rows for the non-null residual category.
Root nullable subject admission is not part of this increment.

Public controls cover absent/present enum payloads and finalization, correlated
tuple selection with alternatives and false guards, conditional bindings, wrong
component type, incomplete null-only coverage, and a correlated coverage hole.
Initial execution baselines rejected unsupported PatternLiteral as intended.
The first negative fixtures had missing declaration separators; they were corrected
rather than counting parser errors as the intended LYC304 diagnostics. Focused
Debug verification then passed 3 executions and 3 diagnostic rejections at O0/O2.
Verified: clean Debug and Release each passed full default enum suites at 161 executions / 139 rejections, retained parser trees, tuples, generics, matchtype, call safety, union initialization, and 35 model/IR contracts. The null-pattern slice passed 3 executions / 3 rejections in the other three layout/runtime modes per configuration, with emitted C O0/O2. Terminal campaign exit was zero; saved numerical summaries were checked. This is not a full 161-case eight-mode campaign. Receipt: `/tmp/ch15-null-pattern-verification.log`.

## Nullable root patterns

Extended the existing scalar leaf-subject path to nullable subjects; renamed its
local flag to `leafSubject`. Shape checking, root local registration, literal
selection, copied ownership, and lifetime-effect tracking reuse their existing
paths. No new IR or persistent state. Root null tests select absence; whole-name
bindings copy the entire nullable value, not an implicitly unwrapped payload.

Public root controls cover match/if-let/let-else selection, a counted copy surviving
source replacement, one-time subject evaluation, and before/after-last-use
finalizer effects (the invalid case is compile-only). Null-only coverage and a
boolean literal against a nullable root reject. Focused Debug: 4 executions and
3 intended diagnostic rejections passed. Verified: clean Debug and Release each passed the full default enum suite at
165 executions / 142 rejections, retained tuples at 22/26 and call-safety checks.
All seven null execution / six rejection controls passed in the other three
layout/runtime modes per configuration, with C O0/O2. The terminal campaign
exited zero and saved numerical totals were checked. This is not a full
165-case eight-mode run. Receipt: `/tmp/ch15-null-root-verification.log`.

## Nested string literal patterns — verified

String leaves now require exact `[u8]` component type in existing enum/tuple and conditional patterns. Root byte-array admission is not part of this increment. Checking uses the canonical array type; coverage retains the residual arbitrary-array category, so finitely many string literals alone are not exhaustive.

Lowering reads decoded source bytes (including UTF-8, escapes and embedded zero), compares initialized length first, and puts all byte-address reads inside the equal-length branch. Each byte uses existing SelectIndex/Load/typed equality. Boolean results combine through structured If/Yield; no comparison array, new IR operation, or runtime equality service is introduced. Existing enum payload selection may still create its normal temporary owned copy; this is not an allocation-free matching claim. Equal-length strings currently read all bytes, even after a mismatch; generated code grows linearly with literal length. The outer length branch handles empty/short/long subjects safely.

Initial build caught wrong analysis access spelling, unqualified BigInteger, and a conflicting local name. After those mechanical corrections, IR validation rejected an attempted eager Binary &&; the compiler intentionally represents boolean combination with structured branches. Corrected that lowering rather than expanding validator admission. Focused Debug then passed 3 execution/3 diagnostic controls. Strengthened length fixture adds equal-length mismatch and independently allocated/mutated bytes before broad verification. Campaign `/tmp/ch15-string-verification.py` and `.log` exited zero: clean Debug/Release each full default168 execution/145 rejection; tuples22/26 and retained call safety; focused string3/3 in the remaining three layout/runtime modes per configuration, emitted C O0/O2. Counts and terminal receipt checked. This is not full168 across eight modes or chapter acceptance.

### Root byte-string patterns — verified

Root match subjects now admit exactly canonical `[u8]` through the existing leaf-subject gate. Other array element types remain outside this increment. Selection reuses decoded-byte length/contents comparison; whole-subject bindings retain independent array-copy semantics. Public controls prove one-time evaluation across match/if-let/let-else, independent copied bindings after source mutation, incomplete literal-only coverage rejection, and rejection of null against a byte array.

`/tmp/ch15-string-root-verification.log` records clean Debug and Release builds, all five string execution/five diagnostic controls in all eight configuration/layout/runtime modes (generated C O0/O2), and retained tuples and call-lifetime regressions in both configurations. The earlier full default 168/145 campaign preceded this admission change; it is not a full-current-suite receipt. No compiler changes beyond root admission were required.

Lesson: exact canonical admission can reuse existing selection and ownership paths; broadening to arbitrary arrays would be an unsupported additional promise.

## Enum-valued union alternatives — verified

Union source admission and IR validation now admit nominal enum alternatives. Existing canonical identity, exact subset widening, recursive ownership/class-effect traversal, dependency-ordered C layouts and active-tag copy/drop are reused unchanged. A union chooses its active alternative; the nested enum helper chooses its active variant. No second ownership inventory or wrapper representation is added.

This is one-way nesting. Union-valued enum fields remain rejected: finite-layout traversal does not yet follow union components, so that separate gate must not open before layout traversal and declaration timing are tested.

Public union-enum controls cover scalar extraction and exact subset widening, distinct same-shaped nominal alternatives, nested array independence with false-guard cleanup, returning counted payload ownership, and before/after-last-use finalizer effects. The invalid lifetime helper is compile-only. Wrong nominal selection and the still-closed reverse gate reject. Initial two positives failed at LYC306; after coordinated gates, focused Debug passed 5 execution / 3 intended rejection contracts. Verified: clean Debug and Release each passed full default enum 175 execution / 150 rejection, retained tuples22/26, generics17/10, matchtype18/13 plus IR/corruptions, call safety, safe/unsafe union defaults, and 35 model/IR contracts. The focused 5 execution / 3 rejection controls passed in all additional layout/runtime modes per configuration, generated C O0/O2. Terminal campaign exit0 and numerical summaries checked. This is not a full175-case eight-mode run. Receipt: `/tmp/ch15-union-enum-verification.log`.

Lesson: compositional storage can reuse recursive ownership and active-tag helpers, but admission still needs aligned source/IR contracts and explicit layout-boundary tests.

## Union-valued enum payloads — verified increment

Enum fields now admit canonical unions. Finite-layout traversal follows union
components as inline dependencies, alongside tuples and actual enum fields.
The existing active/complete traversal rejects direct, mutual and generic
inline cycles with LYC341 after payload resolution. Arrays and object handles
still terminate inline traversal. No new ownership registry or runtime helper
was needed: static ownership/effects traverse all alternatives, while runtime
copy/drop delegates only through active union and enum tags.

The old `union-enum-keeps-reverse-gate` rejection is superseded by supported
storage. Historical 175/150 results above describe the earlier gate, not the
current fixture inventory. New `enum-union-field-*` controls cover scalar
construction/selection, independent array copies through a false guard,
returned counted ownership after source replacement, and the finalizer-effect
before/after-last-borrow-use pair. Invalid lifetime cases are compile-only.
Focused Debug passed 4 execution / 4 diagnostic rejection controls at C O0/O2.
Broad campaign 1795 completed with exit zero. Clean Debug and Release each
passed the full default suite: 179 execution / 153 rejection cases, retained
tuples, generics, matchtype (including IR/corruption checks), safety calls,
union initialization in safe/unsafe modes, and 35 real model/IR contracts.
The new 4 execution / 4 rejection controls also passed the remaining three
layout/runtime-debug modes per configuration, with emitted C at O0/O2.
This is full default coverage plus changed-slice cross-mode coverage, not
179 cases across all eight modes or Chapter 15 acceptance. Saved numerical
summaries were asserted against /tmp/ch15-enum-union-field-verification.log.
No commit, review, student, installation or restart was performed.

## Scope decision — borrowed payload patterns deferred

Bill approved keeping Chapter 15 pattern bindings copy-only and deferring
explicit borrowed-payload patterns. Copies remain immutable local values;
arrays copy independently and counted handles retain ownership. This does not
remove the future language safety rule: replacing or clearing a selected
payload invalidates a still-needed interior borrow, and restoring its tag
cannot revive that borrow. Syntax and implementation of explicit payload
references require a later deliberate increment.

Continue the remaining chapter solution and teaching work. This decision is
not chapter acceptance or authorization for reviews, student reconstruction,
committing, pushing or installation.

## Tuple-valued enum payloads — verified bounded increment

Extend enum payload admission by expanding tuple components in a temporary
worklist and applying the existing supported-leaf policy. Tuples do not grant
permission for ordinary nonowning handles or borrow-bearing structs. Existing
finite-layout traversal already follows tuple components; direct tuple-mediated
enum cycles reject with LYC341. Struct admission remains closed pending its
borrow/storage audit; HasContainedBorrows currently lacks enum/union traversal,
which matters before permitting borrow-bearing payload aggregates.

Opening the gate exposed a lowering assumption: enum payload binders expected
only a local or nested enum variant. Tuple patterns caused a compiler exception.
Root enum selection also skipped tuple-shaped payload tests. Extract the existing
copied-pattern walker and tuple-address helper into shared lowering scope; route
root and enum-payload binding through that walker, preserving predeclared arm
holders versus the already-selected single-arm path. Selection tests tuple/typed
payload patterns before copying bindings. No second pattern registry or runtime
match framework is introduced.

The first counted fixture had invalid expression-arm syntax and was corrected.
Two builds caught mistaken helper assumptions (nonexistent ComponentTypes iterator,
then TupleAddress's former local scope); no tests ran after those failed builds.
Focused Debug receipt 1860 passes five executions and three diagnostic rejections:
generic Result<(i32,bool)>, independent array copies/false guard, counted return
and cleanup, nested enum/tuple selection, finalizer effects before/after last use,
inline cycles, and nested ordinary-handle rejection. Invalid lifetime fixtures
remain compile-only. Campaign 1861 completed with exit zero: clean Debug and
Release full default suites each pass 184 executions/156 diagnostic rejections;
retained tuples, generics, matchtype/IR/corruptions, safety calls, union defaults
safe/unsafe, and 35 development model/IR checks pass in both configurations.
The new five-execution/three-rejection slice passes all three other layout/debug
modes per configuration, with C at O0/O2. Saved log totals were explicitly
asserted. This is not the full 184-case suite across eight modes or chapter
acceptance. The verification freeze is released.

### Remaining publication work identified during the tuple campaign

- `make test` currently integrates retained graders only through Chapter 14.
  Add Chapter 15's agreed public runners after their interfaces are finalized;
  no cumulative Chapter 15 acceptance run has yet been claimed.
- `graders/ch15/union_model.py` compiles real compiler sources, but embeds model
  and IR assertion logic in C#. Its 35 passing checks are useful development
  evidence, not yet a language-independent student grader. Move grading
  decisions to the external grader, keeping any implementation-side adapter
  limited to invoking real operations and exposing observations. Preserve the
  identity, relationship-retirement, and malformed-IR requirements.
- No `book/chapter-15.md` teaching chapter exists yet. Write it from the verified
  implementation, with current scope separated from historical progress.

## Enum struct payloads — verified bounded implementation

Ordinary structs may appear inside enum payloads, including generic Result<T>,
when their completed fields satisfy the supported payload policy. Explicit reference
fields and ordinary nonowning handles remain rejected. ResolveEnumFields performs
provisional checks without inspecting incomplete forward structs. ValidateEnumPayloads
checks completed fields after declarations resolve and body-discovered generic enums
before lifetime effects. Its transient visited worklist follows tuples, struct fields
and enum variant fields; unions retain their independent admission policy. No persistent
admissibility cache is added. HasContainedBorrows follows enum AND union edges because
borrow classification must see through all wrappers. Finite-layout checking separately
rejects inline cycles.

Whole-struct copied bindings reuse existing copy/drop and pattern operations; no struct
destructuring syntax was added. Controls cover forward generic scalar storage, independent
array copies after source replacement, returned counted ownership, before/after-last-use
finalizer effects, forbidden forward reference/nonowning fields, inline cycles, and late
generic specialization. Invalid lifetime inputs remain compile-only.

The counted fixture initially lacked its required constructor (LYC329); correcting the
fixture resolved that failure. Atomic edit attempts refused guessed anchors before writes.
Campaign1907 passed full188/161 defaults and focused4/5, but readback found an uncovered
compatibility regression: expanding unions imposed narrower enum scalar rules on them.
The new unit-union control first used invalid type spelling (), then named unit reproduced
LYC306. Treating independently validated unions as leaves restored compatibility; borrow
classification still traverses them. Keep admission policy distinct from recursive borrow
classification. The earlier receipt remains ch15-enum-struct-payload-before-policy-fix.log.

Corrected campaign1923 completed with exit0. Saved totals were asserted: clean Debug and
Release full default suites each189 executions/161 diagnostic rejections; retained tuples,
generics, matchtype, safety_calls, union_defaults, and35 development model/IR checks.
The changed five-execution/five-rejection slice passed all three other layout/runtime-debug
modes per configuration, emitted C at O0/O2. This is not a full-suite eight-mode run,
chapter acceptance, review, or commit. No live campaign or source freeze remains.

### Tuple alternatives in anonymous unions — verified

The shared `SemanticTypes.SupportsUnionStorage` query now expands tuple and union
components with a transient worklist, preserving the existing supported leaf
policy. Both source admission and IR validation call this operation; there is no
new persistent type inventory. Struct leaves and ordinary nonowning handles stay
rejected. This is distinct from finite-layout and contained-borrow queries.

The initial scalar baseline reached the intended LYC306 gate. Focused Debug checks
now pass three executions (scalar typed binding, independent array copies after
source replacement/false guard, counted return through exact subset widening)
and three rejections (hidden ordinary handle, inline cycle LYC341, nested struct
storage gate). One atomic patch refused a guessed negative-condition anchor
before any compiler writes; corrected to the actual positive `supported` query.
Campaign 1952 completed with exit zero. Clean Debug and Release each passed
192 execution and 164 diagnostic rejection cases, plus retained tuple, generic,
matchtype, call-safety, union-initialization and 35 development model/IR checks.
The three-execution/three-rejection slice passed in each remaining layout/runtime-
debug mode per configuration, with emitted C at O0/O2. Saved numerical totals
were asserted separately (job 1970). This is not the full suite across eight modes.
The tested-input freeze is released. No chapter acceptance, review, student
reconstruction, or commit is implied.

## Struct alternatives in anonymous unions — verified

Campaign 2008 completed with exit zero; saved counts checked in 2009. Clean Debug
and Release each passed 197 execution/168 diagnostic rejection cases, retained
tuple/generic/matchtype/call-safety/default-initialization and development model/IR
checks. The five-positive/five-negative changed slice passed the three remaining
layout/debug modes per configuration, emitted C O0/O2; not a full eight-mode suite.

SupportsUnionStorage now traverses actual struct fields and returns the offending
field for diagnostics. It still rejects reference fields and ordinary nonowning
handles. Early reads are provisional for forward declarations. CanonicalTypes is
a read-only traversal of existing type buckets, not a copied registry; callers may
not create/retire types during enumeration. A final checker audit uses it after
bodies and generic specialization but before lifetime effects. IR uses the same
storage predicate. Existing layout, ownership, active-tag helpers, and effect
traversals required no new runtime mechanism.

The baseline gate hid a separate typed-pattern problem: its shared shape checker
read annotations without enabling struct types. Aligning it with the existing
root typed-pattern path fixed the TypeName rejection. An insertion-anchor refusal
and a later Python syntax error wrote nothing; neither was compiler evidence.

Controls cover forward signatures, tuples containing structs, independent arrays,
counted returns through subset widening, and finalizer-effect last-use ordering.
Negatives include an earlier enum field whose union hides a forward reference,
a signature hiding an ordinary handle, a body-discovered generic instance, and
an inline struct/union cycle. Invalid lifetime inputs are compile-only. The old
union-tuple-payload-struct-gate negative is deliberately superseded by support.

Lesson: a canonical forward type is not necessarily a completed declaration.
Storage validation must revisit completed fields, and sharing the predicate keeps
source admission and malformed-IR checks aligned. No review, commit, student run,
or chapter acceptance occurred. Inputs are unfrozen after the terminal receipt.

## Public behavioral Make integration — verified standalone

Added `test-ch15` and a serialized invocation after the retained `test` loop.
It builds both configurations without restore and runs enums, union defaults
(safe and unsafe), and handwritten recognition. Job 2025 completed exit zero;
saved `/tmp/ch15-make-integration.log` totals verified: 197/168 each, defaults
3/3 twice each, syntax 14/14 each. Default mode only, C O0/O2. This is not a
full cumulative receipt. Model probe remains separate pending external grading
logic and explicit candidate-source entry point. No commit or acceptance.

## External model grading — verified adapter increment

Replaced C# Require/Reject verdicts with named JSON observations and actual
exception types. Python owns expected values, exact names/coverage, reference-ID
relationships, and type-sensitive comparison (including bool/int inside lists).
The 35 earlier combined assertions became 37 observations; no compiler features
were added. Candidate root is mandatory rather than inferred from grader location.
Real object construction, corrupt IR exercise, and finally cleanup stay in the
adapter. Empty NuGet sources, build/run timeouts, stderr and exit checks remain.
Jobs 2041/2042 passed Debug/Release; final comparator job 2043 passed both again
with 37/37 observations each. Seven defective synthetic reports were rejected,
plus nested boolean/number comparison controls. Those are protocol sensitivity
checks, not external-provider or alternate-candidate evidence.

Added the corrected model command to test-ch15. Full updated cumulative execution
is pending; prior standalone behavioral target receipt remains distinct.
Changed cumulative builds to --no-restore, consistent with installed dependencies.
No review/student/commit/acceptance.

## Construction draft and walkthrough preparation (cumulative run pending)

Created `book/chapter-15.md` from inspected declarations and implementation paths:
nominal alternatives, generalized specialization, union canonicalization, injection
versus subset widening, completed-field storage audit, correlated coverage,
selection-before-copy, cleanup frames, shared pattern syntax projection, and
active-tag C ownership. Exercises state candidate/read-only grader boundaries and
retained status. The chapter remains a draft, not a reviewed reconstruction input.
Its walkthrough has not yet executed and the new cumulative command remains pending.

Added `book/figures/ch15-relationships.md` mapping generalized roles to existing
Chapter 10/11 edges, without drawing duplicate relationships. Source readback
corrected the edge ID to `tuple-positions` and reverse collection to
`ComponentUses`. No new persistent IR fields or pattern tree were introduced.
Historical diagrams/manifests remain unchanged; rendered-page inspection is pending.
Added an explicitly in-progress link in `book/README.md`.

Prepared `tools/spin15.py`: disposable generic enum array-copy demonstration,
guard fallthrough, typed union let-else, four representation modes, and a
compile-only nonexhaustive match requiring the exact LYC304 coverage diagnostic.
Python syntax check passes. It has NOT executed yet; wait until cumulative job
2050 releases the compiler/assembly freeze. No spin15 Make target added during
that freeze. Future execution must verify the expected streams and diagnostic.

Scope audit: generic inference descends through arrays, tuples, and nominal
specialization arguments; no unordered union-pattern inference rule is implemented
or explicitly specified. Do not invent one. Interface-compatible injection is a
broader specification promise, not part of the demonstrated identity/direct-nullable
selection subset; the construction draft states the latter. Explicit payload
reference patterns remain deferred by Bill's decision. These boundaries do not
establish whole-language-spec completion.


## Integrated cumulative verification and walkthrough — verified

Cumulative job 2050 completed exit zero. Saved log
`/tmp/ch15-cumulative-integration.log` contains both configurations' complete
retained suite and Chapter 15 totals: 197 execution/168 diagnostic rejection,
14 syntax fixtures, 37 model/IR observations, and three initialization contracts
in safe and unsafe modes per configuration. Summary multiplicities checked;
this is not a full 197-case eight-mode run. Inputs remained frozen until terminal.

Direct walkthrough job 2123 and exact `make spin15` job 2126 both passed.
The new target builds Release without restore, then runs the disposable example
in AoS/SoA production/debug at C O2. Each prints xbc, abc, typed payload selected,
and tagged copies complete. The separate invalid match is checked only, requiring
exit 1, empty stdout, LYC304 and the exact coverage message. Temporary artifacts
were removed. Logs: `/tmp/ch15-spin.log` and `/tmp/ch15-spin-make.log`.
No source/compiler behavior changed after the cumulative run; the new Make target
and documentation were checked separately rather than rerunning unchanged suites.

Updated chapter exercises, walkthrough, book index, and current grader status.
Local chapter links and whitespace passed. Declaration readback found and corrected
a nonexistent Index field in the relationship companion: SemanticTypeComponent
stores Container and Component; position comes from the ordered collection.
Lesson: source-backed relationship teaching needs checking independently of runtime
success. Earlier pending entries above remain historical milestone records.

The chapter is still a construction draft. No independent reviews, fresh student,
human walkthrough acceptance, rendered-page inspection, commit, push, or install
is claimed. Borrowed-payload patterns remain explicitly deferred; interface-based
injection and unordered-union inference are not claimed as demonstrated features.
No live verification jobs or source freeze remain at this boundary.


## Match-only scope reduction — verification in progress

Bill delegated the language decision to Cadence, approved match-only, and authorized autonomous execution. `ch15-match-only-plan.md` records the plan. The single code review of the pre-reduction version submitted no required corrections; its author fixes do not require another reviewer. Bill accepted the original spin15, not the revised source.

Removed PatternMatchView and special conditional-binding/let-else checking, borrow-analysis and lowering paths. Match now reads original arms directly. Historical parsers still recognize deferred forms; the checker rejects them with LYC306. Typed pattern extraction remains in match; declaration annotations keep ordinary compatibility meaning.

Unchanged-match Debug slice: job2199 exit0, 167 execution/151 rejection. First migrated full run job2206 exit1 exposed SelectedBlock widening a unit placeholder for a final returning arm: it used whole-match continuation instead of selected-block continuation. Fixed both result/cleanup gates to use the selected block fact. This preserves the general flat `let = match` idiom. Temporary fixture translation also confused an ordinary if-else initializer and two string literal patterns; corrected as fixture defects, not new language rules. Job2219 exit0 then passed all197 execution/168 rejection cases. Final cleanup rebuilt successfully (2225).

The three retired syntax-only negative IDs are if-let-value-needs-else, let-else-must-diverge, and let-else-partial-fallthrough (renamed temporarily during migration). Three explicit deferred-form negatives replace them. Other scope, immutability, wrong-alternative, lifetime and cleanup contracts remain as match-based tests or deferred-feature diagnostics. Equal aggregate counts do not imply unchanged fixtures. Early atomic scripts refused guessed anchors before publishing; one shell initially built unchanged source after a refusal because fail-fast was omitted. That is not removal verification. Later commands used fail-fast. Documentation scripts can partially write multiple files; readback established actual effects.

Campaign2226 runs cumulative make test, then the changed fixture slice in three additional layout/runtime modes per configuration, then revised make spin15, serially. Logs: /tmp/ch15-match-only-cumulative.log, /tmp/ch15-match-only-focused.log, /tmp/ch15-match-only-spin.log. Source/graders/assemblies frozen through terminal completion. No current result yet. Pending: terminal receipts, text review once, final prose verification. No commit/push/install/student launch.


## Match-only terminal verification

Campaign2226 exited zero after serial `make test`, focused cross-mode checks, and
`make spin15`; receipt2246 asserted the numerical totals. Full default Debug and
Release each passed197 execution/168 rejection cases,14 syntax fixtures, and37
external model/IR observations, with the retained Chapter1–14 suite. The changed
30-execution/18-rejection slice passed SoA, runtime-debug, and combined mode in
both configurations, emitted C O0/O2. This is not a full eight-mode run of every
Chapter15 case. PEG2233 separately passed50 retained and14 Chapter15 fixtures.
Revised spin15 passed all four modes and the exact compile-only nonexhaustive
rejection; invalid source was not executed and temporary artifacts were removed.
Local-link check2241 found all four chapter/companion targets; it did not check
anchors or rendered layout. No student reconstruction or revised human walkthrough
acceptance is claimed. Pre-reduction code review remains distinct from this receipt.

## Match-only text review completed

The single authorized text reviewer `ch15-match-only-text-review` submitted one
required accuracy correction: the chapter’s final walkthrough sentence still
said automation was pending despite campaign 2226. Corrected it while preserving
the distinction from Bill’s acceptance of the earlier walkthrough. Incorporated
the optional clarification that `SelectedBlock` uses the selected block’s
`Fact.CanContinue` for widening and continuing-arm cleanup. The reviewer was
stopped; no re-review or new code review was launched.

The report misdescribes the walkthrough negative as ambiguous injection with
LYC323. Actual `tools/spin15.py` checks nonexhaustive matching with LYC304; the
source and terminal log remain authoritative. The report’s “exact-first”
injection shorthand must not supersede the contract: compatible alternatives
all count, with no exact-match priority. These are report inaccuracies, not
requests to change language behavior.

Only prose changed after terminal verification. An initial exact-anchor edit
refused before any write; corrected using the actual source wording. Revised
human acceptance, rendered inspection, and reconstruction remain outstanding.
No commit, push, install, or restart performed.

## Remove deferred forms from both grammars

Bill requested removing `if let` and `let-else` from the PEG because it is
repeatedly read as language documentation, then authorized the same removal from
the recursive-descent parser. This supersedes the historical tree-compatibility
choice. Removed the PEG condition alternative and declaration-level else suffix,
the corresponding recursive-descent branches, the now-unused ConditionBinding
and Else syntax kinds, and their semantic-only rejection guards. Ordinary if
expressions still own their else branches, including in declaration initializers.

Chapter 3’s old if-let acceptance is now rejection; its two obsolete tree cases
are replaced by else-if and ordinary-if initializer trees. Added untyped/typed
let-else rejection fixtures. Chapter 15’s conditional-binding recognition cases
now reject, and its three deferred-form diagnostic cases require LYC201 rather
than LYC306. Public fixture changes are explicit approved contract changes.

Three edit-script anchor/format refusals occurred before publication; no partial
source writes or builds were claimed. After publication, Debug build, 70 trees,
157 Chapter 3 recognition cases, and 16 Chapter 15 recognition cases passed.
The first command sequence then failed because PEG fixture paths are positional,
not a --fixtures option. Corrected campaign2339 uses explicit positional paths
and --compare, then full Chapter 15 Debug/Release and parser boundary checks.
Terminal receipt pending. No broad cumulative rerun or new review is claimed.

## Parser-removal terminal verification

Campaign 2339 exited zero. The PEG and handwritten parser agreed on 50 base and
16 Chapter 15 fixtures. Debug and Release each passed 70 syntax-tree cases,
157 Chapter 3 recognition cases, and 7 parser-boundary cases. The full default
Chapter 15 target passed in both configurations: 197 execution cases, 168 exact
diagnostic rejections, 37 model/IR observations, and 16 syntax fixtures; its three
union-initialization controls passed in both safe and unsafe modes. Numerical
log totals were asserted after terminal completion. Logs use the prefix
`/tmp/ch15-parser-removal-`.

This is parser-focused verification plus the full Chapter 15 default suite, not
a new whole-book cumulative or all-layout campaign. Previous cumulative,
walkthrough, and review receipts precede parser removal. No new reviewer,
reconstruction, commit, push, installation, or restart was performed.
