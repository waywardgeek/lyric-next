# Chapter 6 construction notes — in progress

Bill authorized Cadence to implement Chapter 6 personally, stopping before 7.
Baseline is Chapter 5 commit `3a06e94086f27c90d743e42bc8e658f31f1aa84f`.
No bootstrap changes, workers, installation, push, or retired-code reuse.
This record is not a chapter-completion claim.

## First integrated slice: integer/boolean comparisons

The traversal predicate `semantic_binary` now admits comparisons. A shared
`semantic_comparison` reads the six operator spellings without allocating text.
The checking operation formerly called `semantic_arithmetic` is now
`semantic_binary_fact`; the traversal predicate retains its separate name.

Discovery gives comparisons an intrinsic bool result. Evaluation does not pass
that boolean destination down as numeric operand context; each operand retains
its own intrinsic type, then its neighbor's hint. Integer comparison does not
require the common widening type that arithmetic needs. Bool admits equality
and inequality only. Other pairs reject with the current grader's LYC313 text,
not the older C# wording. Floating expressions are explicitly outside Chapter 6.

Emission evaluates both operands once into ordered temporaries. Bool equality
is direct. Integer comparison uses a small C helper: negative values precede
nonnegative values, then uint64_t representations compare within a sign group.
C's defined modulo conversion preserves order within negative values, including
INT64_MIN; the implementation never negates a minimum or converts a too-large
unsigned value to signed. It compares the helper's -1/0/1 result against zero.
No new ownership relationships or persistent algorithm fields were needed.

Read the full current Chapter 6 and its README, all 431 lines of run.py and all
137 lines of unsafe.py. Reference Check.cs at `7d01a3f` supplied comparison
context/type rules and loop algorithm; it is not fully reviewed for this chapter
yet. Relevant loop facts are post-condition state, back-edge possible assignment,
and break-exit definite/possible state. The old flow-membership prescriptions
in the chapter remain to be reconciled; no loop implementation decision is claimed.
The C# emitter's unsafe uint64_t-to-int64_t comparison approach was not copied.

Verification so far:
- O0 comparison build job5628 exited0, empty stderr.
- Existing grader subset job5637: six positive comparison/evaluation-order cases
  and three exact comparison rejections, 9/9, emitted programs at C O0/O2.
  A disposable selector imports unchanged public cases; it is not a new gate.
- Retained Chapter5 runtime job5638 exited0: 80/80 cases, empty stderr.
- No O2 compiler build, full Chapter6 suite, unsafe suite, complete retained
  campaign, or chapter-end size/cost/readability review yet.

Receipts and the selector live under ignored `build/ch06/comparison01/`.
Two initial guarded patch attempts refused before writing any source: guessed
branch anchors and a proposed operation name collided with the existing traversal
predicate. The actual sources were reread and retained; edit-current.py validated
all anchors before its five-file write. No failed patch was a language limitation.

Next: extend the integrated scalar checker/emitter toward the
remaining Chapter6 numeric behavior and short-circuit/value control flow. Keep
unsafe exceptional-value tests emission-only. Model loop state from domain facts,
not copied sets; discuss any genuine model obstruction with Bill.


## Division, remainder, and computed negation

The numeric traversal now includes division/remainder and descends through
computed unary minus. Direct negative integer literals remain leaves so signed
minima are checked as whole sign/magnitude values. Computed negation uses typed
zero subtraction, preserving the operand width and the subtraction diagnostic.
A known zero divisor rejects even when its dividend is not constant. Constant
magnitude division truncates toward zero and remainder keeps the dividend sign;
range validation follows without dangerous signed host arithmetic.

Generated division guards zero before C arithmetic. Signed minimum/-1 division
reports overflow; remainder returns zero before C `%`, where the same pair would
otherwise be undefined. No ownership or persistent model fields were added.

O0 division01 build job5655 and unchanged grader subset job5664 both exited0,
empty stderr. The subset passed29/29: one minimum-remainder success, four exact
constant rejections, and24 exact runtime zero/overflow failures, generated C at
O0/O2. The broader division successes use logical operators still to be added;
they were not rewritten to manufacture an intermediate pass. Receipts/selector
are under `build/ch06/division01`. One process inspection exited1 because grep
found no remaining compiler process, not because the build failed.

## Checked builtin refinement — verified O0 increment

Chapter6 requires replacing the manual add/subtract/multiply guards with typed
Clang builtin helpers, not retaining two implementations. Emit one exact-width
result local for each kind/operation; its pointer determines the overflow bound.
The translation unit checks all three builtin capabilities before compilation.
Small numeric helpers are static inline. Division/remainder guards stay distinct.

The first generator used a local array of ScalarKind values; the approved
bootstrap rejected that expression as LYC306 Unsupported semantic construct:
Array (builtins01 job5669). Corrected to eight explicit calls to one private
helper generator, with no alternate collection or bootstrap repair. This is a
bounded source workaround for a fixed vocabulary, not proof that enum arrays
are universally unsupported. Builtins02 job5671 completed0. Job5678 passed the29-case division subset and
retained Chapter5 runtime80, generated programs at O0/O2; all three stage
statuses0 and stderr empty. This is still the O0 compiler, not the full Chapter6
campaign. Source inspection job5679 emitted a small addition program and confirmed
an int8_t result passed to __builtin_add_overflow, the exact-width helper call,
capability checks, and absence of the old ly_iadd definition. It is source evidence,
not an independent performance measurement. No jobs remain.

### Wrapping and bitwise verification

The corrected `build/ch06/modular03/run.sh` campaign completed with all four
statuses zero and empty stderr: O0 build, unchanged modular subset32, division29,
and retained Chapter5 runtime80. Execution fixtures compile emitted C at O0/O2;
this is not yet an O2 compiler or full Chapter6 campaign. The prior subset31/32
failure was our redundant boolean diagnostic branch; removing it restored the
existing LYC312 contract. No grader changes.

### Shift increment in progress

Shifts retain the left operand's type; the count has independent integer context.
A known negative or width-sized count is rejected even when the left value is
not constant. Folding uses low unsigned bits and explicit signed-right fill;
zero count skips fill, preventing a shift by64. Emitted C uses the same rule,
validating the count before every shift. No new ownership/state model is needed.

The first guarded draft refused before source writes because several anchors and
helper names were inaccurate. The applied increment's first build then rejected
an invented `right_node` local; using the existing last child's fact corrected it.
The corrected build is pending verification. Current grader diagnostics differ
from the old reference: shifts require LYC317 and exact runtime wording; those
strings must be corrected after the active build finishes. Current public
contracts, not reference-era messages, govern the implementation.

Shift verification correction: build `shifts02` and corrected-diagnostic
`shifts03` both compiled, but no shift pass was established. The first subset
invocation passed runtime-failure records in the overflow argument slot and
failed in harness setup. Correcting the call exposed our reversed `ly_fail`
arguments and width/mask mismatch at `ly_signed_bits`, plus inaccurately copied
diagnostic strings. Exact fixtures require LYC317 `Integer shift count is outside
operand width.`, noninteger LYC312 `Integer arithmetic requires integer operands.`,
and LYR004 `integer shift count outside operand width`. The previous prose about
all shift failures using LYC317 was too broad. No source-location change was
needed. `shifts05` corrects these issues and is awaiting its build/test result.

## Shift correction verified; casts in progress

The corrected `build/ch06/shifts05/run.sh` campaign (job 5747) completed with
all four statuses zero: O0 build, 20 independent shift cases, 32 modular/bitwise
cases, and 29 division cases. All three grader stderr files were empty. The shift
positive is constant-folded; the eight broader dynamic-success width fixtures
still depend on logical operators and are not claimed here. Runtime failures
exercise all widths. The corrections used actual helper signatures
`ly_fail(code, site, message)` and `ly_signed_bits(bits, width)` and unchanged
public diagnostics; source positions were not changed.

Cast implementation now uses the existing iterative single-child checker path:
discovery supplies a named target hint, evaluation checks the operand without
target context, then resolves the target and calls `semantic_cast_fact`.
That operation keeps low-bit conversion helpers private to arithmetic. Constant
checked conversions validate representability; wrapping conversions reconstruct
from selected low bits. The emitter visits the operand but skips type syntax,
uses one value-stack temporary, and guards runtime sign/magnitude against the
target range before masking. No new model fields or relationships are required.
Build job 5778 (`casts03`) is pending as this note is written; no cast runtime
pass is claimed. The selected unchanged public subset has 19 positive programs,
9 static rejections, and 14 runtime failures.

Several unapplied cast drafts used inaccurate remembered source shapes. Their
all-before-write guards refused without source changes. One shell incorrectly
started an unchanged-source build after a refused edit; job 5758 was explicitly
killed and is not verification. Narrow retained source reads supplied the real
predicate, context, and traversal interfaces; only the final guarded five-path
patch was applied. These were editing-process failures, not language limitations.

### Cast verification and build-cost finding

O0 `casts03` build job 5778 completed status 0; unchanged public cast subset
job 5788 passed 42/42 (19 positives, 9 static rejections, 14 runtime failures),
with generated C checked at both optimization levels by the existing harness.
This is not a full Chapter 6 or O2-compiler campaign.

Bill asked why the build was slow. `build.sh` invokes the bootstrap separately
for `--emit-c` and `--emit-c-header`. Inspection of `compiler/Driver/Program.cs`
135–205 shows header mode loads the full program, checks it, and calls `EmitC`
with the C destination set to `TextWriter.Null`. Artifact timestamps from this
build were compiler.c 21:57:08, lyric_native.h 21:59:39, native objects/executable
21:59:40: approximately 151 seconds between C and header output, then one second
for native compilation/linking. This is a stage-bound observation, not internal
pass profiling or a speed-parity measurement. Separate header emission duplicates
substantial work despite its small output. No build-interface/bootstrap change
was made; a combined-output path is the natural future improvement.

## Logical operators: integrated source, verification pending

`!` uses the existing iterative single-child spine. `&&` and `||` advertise bool
hints, explicitly require bool operands, and check the right operand even when
runtime evaluation will skip it. After the mandatory left operand, the checker
pushes the existing per-symbol assignment frame. It merges the checked right path
with the untouched skipped path: definite intersection and possible union.
An invocation-local count balances outstanding frames on failure before scratch
cleanup; no per-node frame flag or work graph is added. Nested call arguments own
and clean their separate invocation counts.

Emission opens a C conditional after producing the left temporary. All right-side
code is inside it. The right result is assigned to the unique left temporary
before closing the block; the combined expression then reads that surviving
value. This preserves iterative traversal and a stack containing only temporary
numbers, with no node-result map or eager effects. Source review against the
reference's logical traversal confirms the merge rule, not measured speed parity.
Build logical01 is in progress; no logical runtime pass is claimed yet.

Logical01 verification completed: O0 build5812 exit0, logical subset5824 15/15,
expanded numeric subset5834 140/140 (62 positive, 24 static rejection, 54 runtime
failure). Public harness compiled generated C at O0/O2. Saved build/check/numeric
statuses are zero and stderr empty. The expanded subset now covers dynamic
integer division and shifts across all eight widths, previously blocked by &&.
This is not the full Chapter6 suite or an O2 compiler build. Source remains
uncommitted. No grader fixture changes, new relationship model, or bootstrap edits.

Next unsafe-policy inspection corrected an initial assumption: unsafe affects
constant arithmetic diagnostics as well as runtime emission. Typing remains
mandatory; exceptional unsafe fixtures are emission-only, never executed. A single
compilation policy should be reached through existing analysis/source parents,
not duplicated independent semantic and emission flags. No unsafe implementation
yet. Value-branch read-only preview still needs model design; do not translate the
reference's local dictionary into a new lookup graph.

## Unsafe policy increment (verification pending)

Compilation now receives one fixed `unsafe_mode` constructor policy. The driver
accepts one `--unsafe` between a semantic mode and the source path; duplicate and
unknown options remain CLI errors. Analysis and emission reach this policy through
existing compilation relationships. No separate policy registry or owner was added.

Numeric typing remains mandatory. Invalid unsafe constant overflow, division by
zero, shift count, and checked conversion return typed facts without integer
payloads before any dangerous host calculation. This permits emission without
inventing a constant result or executing undefined arithmetic in the compiler.
Generated C uses a compile-time safe-policy macro; unchecked arithmetic helpers
use unsigned low bits to avoid signed promotions, while output failures remain
checked. Signed-minimum remainder retains its defined zero special case.
Unsafe assertion erasure precedes expression traversal, so arguments have already
been type-checked but their effects and temporaries are not emitted.

O0 build job5874 is pending. The scratch unsafe runner excludes only the compound-
assignment positive case (compound assignment is not yet implemented); all other
public expectations remain unchanged. No unsafe runtime pass is claimed yet.
Exceptional unsafe fixtures will be emission-only, never executed. Redundant
observer5879 was cancelled; it performed no verification.

Unsafe01 verification completed: O0 build5874 and campaign5884 exited zero.
Saved build/check/numeric statuses are zero and stderr files empty. The applicable
unsafe subset passed51/51, and the unchanged safe numeric/logical subset passed
140/140; emitted valid C was tested at O0/O2. Exceptional unsafe inputs were only
emitted, not executed. The full unsafe suite still awaits compound assignment;
compiler O2 and the complete Chapter6/retained campaigns remain outstanding.

## Compound assignment and newline-style cleanup

Compound assignment reuses a source-span operator comparison that excludes the
trailing equals sign without copying spelling or mutating syntax. Checking reads
assignment state before the RHS, requires integer operands and a result compatible
with the fixed target type, then publishes binding/fact and assignment flags.
Emission snapshots the old target in a typed temporary before emitting the RHS,
then uses the same numeric lowering as ordinary expressions. No result registry,
synthetic syntax, or duplicate arithmetic implementation was added.

O0 compound02 build and unchanged dedicated cases passed: 18/18 compound execution
cases and 53/53 complete Chapter 6 unsafe checks. All three receipts have status zero
and empty stderr. Generated C is exercised at both C optimization levels by the
existing harness. A subsequent review found overly broad admission of arithmetic
assignment spellings: the chapter permits only = and seven arithmetic compounds.
The explicit admission check passed compound03: O0 rebuild, compound18 and unsafe53,
all status zero and empty stderr.
No O2 compiler/full Chapter 6 completion is claimed.

Bill requested removing unnecessary line-ending semicolons. Lexical cleanup removed
exactly 3147 semicolon bytes from 60 project-owned Lyric files, preserving literals,
comments and embedded C. The two Unicode generators now reproduce the cleaned
outputs exactly. A bytewise deletion-only check and zero-remaining scanner passed.
O0 rebuild and eleven retained stages passed with empty stderr (including numeric140
and unsafe51 before the compound-specific diagnostic correction). The approved
external bootstrap was not modified. The cheat sheet and introduction now recommend
newline-terminated Lyric statements without trailing semicolons.

Value-if preview modeling remains an explicit discussion with Bill: provisional
type fields on declaration syntax plus preceding-sibling/ancestor lookup avoid a
preview map but can make lookup quadratic. Reusing actual indexed scopes would need
reconsideration of the chapter's no-symbol-creation preview constraint. Bill subsequently approved investigating and then implementing real scope/symbol
reuse, with a checkpoint commit first. The backward-search alternative is not
selected. Neither design has been implemented yet.

## Investigation: reuse actual scopes and symbols for hints (proposed)

Bill authorized investigating real scope/symbol reuse rather than a separate
preview environment. Source inspection confirms SemanticSymbol already has a
nullable semantic_type and a maintained declaration backlink; SemanticAnalysis
owns scopes until analysis destruction. No implementation changes or new execution
verification were made for this investigation.

Proposed construction: prepare each block's immediate declarations in its real
HashIndex before normal checking starts, and attach the existing SemanticScope to
its SyntaxNode block through a maintained relationship. Reuse those same symbols
for hint discovery and real checking. Allocation does not imply visibility,
assignment, successful validation, or creation of expression facts. Normal checking
alone applies flow effects and authoritative diagnostics.

Lookup must become use-position-aware for locals: a declaration is visible only
after its complete declaration span, excluding its own initializer. A not-yet-visible
local must not hide an outer name; a visible local with unknown type must stop
lookup instead of falling back outward. Builtins, parameters, and globally collected
functions retain their existing visibility. Type-name and call lookup need the same
visibility discipline, not just bare value names. This uses source ordering within
the existing lexical scope hierarchy, not a node-ordinal registry or mutable global
visibility flags.

Preparation must precede any branch frame in that scope. Current assignment_step
visits all locals, and adding memberships between Begin and Finish would unbalance
per-symbol frame stacks. Preparing all immediate locals first keeps membership
stable; future locals may receive harmless false-state snapshots, at some extra
cost. Do not claim measured performance parity. Child scopes remain separate and
owned normally by the analysis.

Duplicate handling needs care: preparation can keep the first same-scope symbol
and leave conflicting later declarations without a declared_symbol attachment.
Real checking must identify self via the declaration backlink, distinguish a
conflicting prior declaration, and reject ancestor shadowing at the original
source-order checking point. Preview reaching an invalid declaration must not
mistake the first declaration's type for that declaration's type. This proposal
avoids constructing duplicate indexed children or a separate error registry, but
preservation of diagnostic order and unknown-type behavior remains to be checked
in the implementation. Do not call this finished or verified.

Recommendation: replace the recipe's blanket no-symbol-creation rule with the
actual invariant: discovery may prepare declaration identities and type hints,
but may not make declarations visible early, mark locals assigned, create use
bindings, publish checked expression facts, or apply statement effects. No preview
map, separate symbol hierarchy, or quadratic declaration search is needed.

## Pre-scope-reuse checkpoint

Bill approved implementing the recommended real-scope/symbol model, after a local
checkpoint so it can be abandoned without losing the verified numeric work. This
checkpoint is partial Chapter 6, not chapter completion: value-if and loops remain
unimplemented, full O2 compiler/Chapter 6 campaigns and final review remain due.
It deliberately includes the interleaved newline-style cleanup rather than inventing
a separate historical implementation boundary. No push or automatic reset is implied.
