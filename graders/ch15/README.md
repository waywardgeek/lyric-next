# Chapter 15 public contracts — construction in progress

## Integrated behavioral checks

From the candidate repository root, with restored compiler dependencies and .NET
10/C# 14, Python 3, and Clang installed:

```sh
make test-ch15 DOTNET=/absolute/path/to/dotnet
```

This target builds Debug and Release without restoring packages, then runs the
full enum execution/rejection grader, union initialization checks (safe and
unsafe), externally judged model/IR observations, and handwritten syntax
fixtures in each configuration. Behavioral
runners compile emitted C at O0 and O2. The target uses the default layout/runtime
mode, not the full eight-mode matrix. `make test` invokes it after the retained
Chapter 1–14 checks. Override `GRADERS` with a separate read-only public grader
directory when grading an independently supplied candidate. Every command must
exit zero; the shell stops on the first failure.

The pre-match-only integrated cumulative `make test` passed in Debug and Release, including
all retained Chapter 1–14 checks and, per configuration, Chapter 15's 197
execution cases, 168 diagnostic rejections, safe/unsafe initialization checks,
14 syntax fixtures, and 37 externally judged model/IR observations. This is a
reference-implementation receipt, not a fresh reconstruction or full eight-mode
suite. The separate `make spin15` walkthrough also passed all four layout/debug
modes and its specific compile-only nonexhaustiveness rejection.

The model grader accepts an explicit candidate source root:

```sh
python3 graders/ch15/union_model.py /absolute/path/to/dotnet /candidate/root Debug
```

Repeat with Release. It compiles the candidate compiler sources together with a
small C# operation/observation adapter in a disposable directory, using empty
NuGet sources. The adapter exercises real models and validators and serializes
named JSON values. Python owns expected outcomes, exact observation coverage,
identity comparisons, and exception-type checks. Missing/duplicate observations,
unrelated exceptions, build/run failure, and unexpected stderr fail grading.
The adapter supplies no alternative compiler implementation or fixture answers.
Probe-local object IDs only serialize reference identity; no model registry is
added to the candidate. Build timeout is 180 seconds and probe timeout is 60
seconds. Expected values, source fixtures, and comparisons are visible here.
The 37 observations split the earlier 35 combined C# development assertions;
the historical receipts below retain their original counts.

## Direct mode-specific invocation

From the project root, build the candidate compiler using the installed .NET 10
SDK (no package downloads). Then run:

```sh
python3 graders/ch15/enums.py /path/to/dotnet compiler/bin/Debug/net10.0/Lyric.dll
python3 graders/ch15/enums.py --soa /path/to/dotnet compiler/bin/Debug/net10.0/Lyric.dll
python3 graders/ch15/enums.py --runtime-debug /path/to/dotnet compiler/bin/Debug/net10.0/Lyric.dll
python3 graders/ch15/enums.py --soa --runtime-debug /path/to/dotnet compiler/bin/Debug/net10.0/Lyric.dll
```

Repeat with Release at the verified chapter endpoint. Leading mode options affect
C emission only; the remaining arguments are the compiler command. The shared
Chapter10 tuple harness emits C, uses installed clang at O0/O2, requires exact
stdout, empty stderr and exit0, and checks intended diagnostics/nonzero exits for
compile-only negatives. Temporary source/C/executables are removed automatically.
These tests do not install anything or access external services.

## Current storage boundary

Enum fields support the admitted scalar, primitive-array, counted-handle, nested
enum/union, tuple and checked struct payloads. Completed-field validation rejects
borrowed struct fields and ordinary nonowning handles, including hidden nested
leaves. Anonymous unions support scalars, primitive arrays, counted handles,
enums and recursively supported tuples/structs. Union type reads may encounter
incomplete forward structs; a final audit of the authoritative canonical types
rejects forbidden fields after all declarations and body-discovered generic
instances are resolved. Inline cycles are rejected separately from this policy. Copies own their active payload; no
borrowed-payload pattern syntax is introduced.

The struct-union increment passed campaign 2008: clean Debug/Release full defaults
197 executions and 168 rejections each, retained regressions and development
model/IR checks. Its five-execution/five-rejection slice also passed each other
layout/runtime-debug mode in both configurations, C O0/O2. This is not a full-suite
eight-mode run. Historical milestone counts below retain their original scope.

Current cases cover nominal construction, expected return type, qualified and
unqualified variants, exhaustive statement/value matching, single-arm evaluation,
assignment joins, returning arms, owned match results, scalar payload construction
and extraction, arm scope, payload arity/types, numeric widening, and ordered
argument effects, primitive-array payload copies, active-payload replacement,
enums nested in tuples, and ordered interior-borrow invalidation through helpers.
Direct counted-class payloads, including nullable handles, cover copied bindings,
outgoing ownership, null copies and scrutinee-snapshot cleanup at the enclosing
block boundary. Two-field payloads test saved copies and replacement by a scalar
variant without dropping inactive union storage. Paired finalizer fixtures check
helper lifetime effects before versus after the last borrow use, with both nullable
and nonnullable payloads; their `use` bodies are checked but not executed. Ordinary
non-owning class payloads, nullable or not, remain unsupported-admission controls.
Guards cover boolean typing, immutable copied bindings, tag-gated evaluation,
source-order rejection and selection, value results, returned counted owners,
array copies, empty owning holders on tag mismatch, and cleanup effects reaching
later arms. The finalizer-effect guard pair has checked but uncalled helper bodies.
Guarded arms never establish exhaustiveness. Alternatives cover payload-free
case grouping, shared exact-typed bindings in different payload positions,
source-ordered selection with one guard evaluation, arrays, counted returns and
value results. Missing, extra, duplicate or differently typed bindings reject.
Tuple match patterns cover exact shape, nested and singleton tuples, one subject
evaluation, array and counted results, guard fallthrough, and binding scope.
Borrow-containing components preserve alias targets through nesting and discards;
ordered use/replacement controls exercise direct, helper-call and failed-guard
invalidation. Boolean literal patterns in tuple components and enum payloads cover
complete products, nested tuples, owning bindings, alternatives and guard rejection.
Incomplete diagonal products, missing boolean values and guarded-only coverage reject.
Integer literals reuse expression range checking, including signed minima; explicit
suffixes must agree with the component type. Distinct constants and the remaining
value category preserve tuple correlations; complete u8 coverage and a missing-value
control exercise finite-domain coverage without compiler-side enumeration.
Nested enum storage covers forward declarations, independent array copies, counted
cleanup and finalizer effects. Direct and mutual inline enum cycles reject before
emission. These storage cases use sequential matches, not nested variant patterns.
Bare payload-free variant contracts cover unique lookup, expected types, explicit
qualification, lexical precedence, owning-empty cleanup, and equivalent empty calls.
Ambiguity, required payloads and forbidden lookup fallback are compile-only controls.
Nested variant patterns additionally cover guarded tag reads, counted returns through
false guards, array alternatives, qualified patterns inside tuples and recursive
boolean coverage. Wrong nominal owners, missing payloads, mismatched alternative
binding types and incomplete nested coverage reject.
Generic enum contracts cover explicit canonical specializations, scalar and owning
array payloads, distinct type arguments, missing/excess arguments and inline cycles
first discovered inside function bodies. Inference contracts cover template-aware
name ambiguity, scalar and array-element inference, exact repeated type bindings,
underconstrained empty variants, qualified expected-type context, counted cleanup
and ordered argument effects. Explicit generic expression and pattern qualification
is implemented, as is nested nominal inference through the same template's ordered
canonical arguments. Unused generic headers also undergo declaration validation.

The first implicit-wrapping milestone admitted exact integer/bool payloads at
expected-type boundaries. It requires a unique single-payload variant and evaluates the source
once. Numeric widening does not select variants; reference arguments still require
exact storage types. Owning payload wrapping was closed at that milestone; the subsequent lifetime
and cleanup audit and its passing controls are recorded below. Controls cover binding, assignment, argument, return, evaluation
order, ambiguity, missing payload match, and absence of invented enum context.
Both Debug and Release pass 89 executions/84 rejections in default mode; the wrapping
slice passes three executions/four rejections in all eight configuration/layout/runtime
combinations, with emitted C at O0/O2. Retained generics pass 17/10 per configuration.
This is not a full 89-case eight-mode matrix or Chapter15 acceptance.

String/null literal patterns are now implemented and verified by the later
milestones below. Explicit borrowed-payload patterns are deferred beyond
Chapter 15 by the agreed copy-only scope. This is not yet chapter acceptance. Public cases are readable;
a reconstruction candidate must not edit them to manufacture a pass.

Exact owned-payload implicit wrapping is also implemented: counted handles,
already-nullable handles, primitive arrays, and nested admitted enums use the
existing transfer and cleanup paths. Job 894 passed full default Debug/Release
suites (94 execution/86 rejection), retained generics (17/10), and all wrapping
controls (8/6) in the remaining modes, C O0/O2. Nonnullable-to-nullable payload
selection is now implemented and verified by the successor campaign below;
general interface compatibility is not established. This is not chapter acceptance.

Direct nullable-compatible injection counts both exact and nullable-compatible
alternatives for ambiguity and converts before payload publication. Job 909 passed
full default Debug/Release enums (96/88), retained generics (17/10), and all wrapping
controls (10/8) in remaining modes, C O0/O2. The lifetime-negative control reaches
LYC326; it is compile-only. Anonymous union identity was specified but not yet implemented at that
milestone; subsequent implementation and receipts follow below.

Singleton anonymous unions now reduce to their sole canonical alternative,
including nested duplicates. Three public controls cover scalar signatures,
array-copy independence, and counted cleanup. Job 923 passed all three in all
eight modes at C O0/O2, with retained generics 17/10 in both configurations.
Multi-alternative union storage/matching was unsupported at that milestone;
it is implemented in the later milestones below. This focused run is not a
new full enum-suite or chapter acceptance receipt.

Historical canonical union foundation: the original model probe compiled the real
model with a test entry point and empty package sources; 17 identity/lifecycle
contracts passed. Use the explicit-candidate command above for the current grader. Typed-pattern syntax fixtures
now total11; both the source parser and PEG were checked. Campaign956 passed both
configurations'99 currently implemented execution cases,88 rejections, and retained
tuples22/26. `union-scalar-tag-and-identity` was excluded from that historical receipt. It is
now implemented by the scalar runtime slice described below; it is no longer an
expected failure.


## Anonymous unions

Multi-alternative scalar unions now use canonical set identity, exact injection at
expected-type value boundaries, and root `binding: Type` match arms. They preserve
one scrutinee evaluation, immutable scalar copies, guard fallthrough, exhaustive
coverage, and ordinary statement/value match behavior. Reference arguments still
require exact storage types. Numeric widening does not select an alternative.
Exact subset widening and primitive-array alternatives are now implemented, as
detailed below. Counted and other aggregate alternatives remain unsupported;
singleton reduction is separately verified for owning types.

`union_model.py DOTNET Debug` (or Release) compiles real compiler sources offline.
It now requires 35 checks: canonical relationships/retirement, defaultability, valid
lowered scalar/array-owning IR, five malformed operation refusals, and rejection
of owned union construction without its transfer. It does not use a fake compiler.

```sh
python3 graders/ch15/union_defaults.py /path/to/dotnet compiler/bin/Debug/net10.0/Lyric.dll
python3 graders/ch15/union_defaults.py --soa --runtime-debug /path/to/dotnet compiler/bin/Debug/net10.0/Lyric.dll
```

Use each combination of the two leading flags and repeat with Release. Each run
checks safe and unsafe C at O0/O2: nested empty arrays remain valid, while tuple-array
growth/regrowth cannot invent a union tag. Runtime failures require nonzero exit,
empty stdout, the exact located LYR011 message and the sole `main` frame. This is
an initialization check retained in unsafe mode, not a lifetime-negative execution.

Scalar campaign1051 passed Release full enums102/95, Debug's corrected reference
negative (the preceding full Debug1027 had102/102 executions and94/95 rejections,
with that one malformed fixture), focused union6/7 in remaining modes, retained
tuples/generics/matchtype/call-safety in both configurations, and26 model/IR checks.
The subsequent defaultability correction adds one execution and three model checks.
Campaign1070 passed all eight modes at C O0/O2: union7/7, initialization3/3 each
safe/unsafe; both configurations retained array-default12/12 each safe/unsafe,
tuples22/26 and model/IR29. This is focused post-correction evidence, not a fresh
full enum run or chapter acceptance.

Tuple-contained typed union patterns are now implemented, including nested tuples,
correlated exhaustiveness, shared alternative bindings, and guard fallthrough.
Selection tests tags before the successful binding pass extracts any payload.
Campaign1090 passed full enums105/97, retained tuples22/26 and matchtype18/13 plus
IR checks in Debug/Release; focused nested two/two in the remaining three modes
per configuration, emitted C O0/O2. This does not admit owning union alternatives.

Scalar union subset widening is implemented: exact source-alternative containment, tag remapping by canonical type identity, source evaluation once, and conversions at binding/replacement/argument/return boundaries. Three execution and two rejection controls pass across eight modes. Both default configuration suites pass 108 executions/99 rejections, with retained tuple/generic/matchtype/call-safety regressions. Owning union alternatives remain gated.

Primitive-array alternatives now have independent active-payload copying and
active-tag cleanup. Four union-array-* execution controls cover return, copied
payload mutation, replacement, false guards, tuple patterns, subset widening,
arguments, and transitions between two array types and a scalar. Verified in both
configurations: full enums112 executions/99 rejections, retained tuple/generic/
matchtype/call-safety suites, initialization checks, and 35 model/IR contracts.
All four array controls also pass in the other three layout/debug modes per
configuration at C O0/O2. Receipt: /tmp/ch15-union-array-verification.log.
That array milestone was followed by verified nonnullable counted alternatives:
full Debug/Release enums115 executions/101 rejections, retained suites, and
focused counted controls across all modes. Static effects traverse every possible
alternative; runtime copy/drop visits only the active payload.

Nullable counted alternatives are verified for exact typed nullable injection,
null/present copies, replacement, return, subset widening, false guards, and
before/after-last-use finalizer effects. Full default Debug/Release suites passed
119 executions/103 rejections plus retained regressions. Strengthened nullable
controls (4 executions/2 rejections) passed all eight modes at C O0/O2, explicitly
checking extracted values and clearing the setup owner. Receipts:
/tmp/ch15-union-nullable-verification.log and /tmp/ch15-nullable-strengthened.log. Ordinary handles remain
rejected. Direct nonnullable-to-nullable union injection is a separate conversion
rule, not established by these controls.


Unique direct-nullable union injection is now verified separately from exact
membership. Box injects into Box?|bool, but Box|Box?|bool is ambiguous. Existing
Box|bool values still widen exactly into that larger union without ambiguity.
Three execution/two rejection controls cover return/argument/binding/replacement,
finalizer timing and effects, evaluation once, and exact subset remapping. Both
configurations passed full default enums122/105 and retained suites; the focused
slice passed all layout/debug modes at C O0/O2. Receipt:
/tmp/ch15-union-injection-verification.log. Broader interface conversions are not
established by this increment.

### Root copied-binding coverage

The `root-binding-*` cases cover whole enum, tuple, and anonymous-union copies;
variant-name precedence; one-time subject evaluation; false-guard fallthrough;
owning return/finalization; and preserved borrowed-tuple targets. Compile-only
negatives require LYC326 for invalidated reference use, LYC308 for modifying an
immutable binding, LYC302 for shadowing, and LYC304 for guarded incompleteness.
Root scalar subjects are outside this increment.

Verification: both Debug and Release full default suites passed 127 executions
and 109 diagnostic rejections. The five root-binding execution cases and four
negatives additionally passed SoA, runtime-debug AoS, and runtime-debug SoA for
each configuration, with C O0/O2. Retained tuples, generics, matchtype/IR,
cross-call safety, union initialization, and 35 model/IR contracts also passed.
The full 127-case suite was not rerun in every cross-mode combination. Receipt:
`/tmp/ch15-root-binding-verification.log` (terminal job1337, summary check1349).


### Root boolean/integer coverage

The `root-scalar-*` slice covers exhaustive boolean selection, signed integer
boundaries and alternatives, whole scalar copies, evaluation once, false guards,
and value results. Six compile-only controls require the intended diagnostics
for incomplete or guarded-only coverage, wrong suffix/type, and overflow.

Verification: clean Debug/Release each passed full default enums130 executions
and115 rejections plus retained tuple/generic/matchtype/call-safety/default/model
suites. The three execution and six rejection controls passed the other three
layout/runtime modes per configuration at C O0/O2. This is not a full130-case
eight-mode matrix. Receipt: `/tmp/ch15-root-scalar-verification.log`, terminal
job1380 exit zero. Strings, null and explicit reference patterns remain outside
this slice.

Variant tag-test controls (`variant-test-*`) cover once-only subject evaluation,
payload/nullary tags, generic template qualification, same-named lexical locals,
counted cleanup, and exact LYC304 rejection of non-enum subjects, missing tags,
and foreign qualifiers. Job1418 verified full default Debug/Release enums at
134 execution/118 rejection cases and the four execution/three rejection new
controls across the remaining layout/runtime modes (C O0/O2). Retained tuple,
generic, matchtype, call-safety, initialization, and model/IR suites also passed.

### Conditional copied bindings

`if-let-*` covers evaluation once, true/false/no-else paths, branch-only binding
scope, array copies across source replacement, counted return/finalization,
scalar and owning value else-chains, early return, immutable bindings and
shadowing. Borrowed tuple controls distinguish last use before replacement from
invalid use after replacement; the invalid case is compile-only (LYC326).

Job1480 verified clean Debug/Release full default enums142/123, parser trees70,
and retained tuple/generic/matchtype/call-safety/default/model suites. The eight
execution/five rejection controls also passed the remaining layout/debug modes
at C O0/O2. Receipt: `/tmp/ch15-if-let-verification.log`. This is not a full142
case eight-mode campaign. Parser trees remain unchanged: the shared view does
not rewrite the source tree. Conditional typed patterns and let-else are not
established by this increment.

Conditional typed patterns (`if let name: Type = union`) share match syntax but
leave declaration annotations unchanged. Controls cover scalar selection, an
independent owning-array copy after source replacement, and absent alternative
types. The syntax fixture file includes nested typed conditional patterns and a
missing-type rejection. Both parsers passed all14 fixtures; the existing parser
tree70 and tuple22/26 contracts passed in Debug and Release. All ten conditional
execution/six rejection controls passed both default configurations, and the new
two execution/one rejection slice passed all layout/runtime-debug combinations
with C O0/O2. This is bounded parser verification, not chapter acceptance.

### Let-else scope and lifetime contracts

The `let-else-*` slice checks one-time subject evaluation; immutable copied
bindings surviving in the enclosing scope; source replacement independent from
array copies; counted return and failure cleanup; recursive tags; and tracked
borrow targets before their last use. Diagnostic cases require a noncontinuing
failure block, hide successful bindings from that block, reject mutation and
shadowing, and reject borrowed use after target replacement without executing it.
Current admission is immutable unannotated declarations using existing declaration
patterns, not reference/mutable bindings or all future pattern forms.

Verification1563 exited zero: Debug and Release each passed full default
enums151/130, parser trees70, retained tuples/generics/matchtype/call-safety,
union initialization, and35 model/IR contracts. The seven execution/six rejection
let-else slice also passed the other three layout/runtime modes per configuration,
with C O0/O2. Saved summary counts were verified in
`/tmp/ch15-let-else-verification.log`. This is not a full151-case eight-mode
matrix or chapter acceptance.

### Let-else loop-exit cleanup — verified

Two public execution controls exercise failed owning subjects through `continue`
and `break`, and successful counted copies through source replacement and
iteration exit. Finalizer markers prove cleanup before the next iteration or
post-loop statement. No compiler changes were required.

`/tmp/ch15-let-else-loop-verification.log` records both controls passing in all
eight Debug/Release, AoS/SoA, production/runtime-debug combinations, with emitted
C at O0/O2. This is a focused test-only extension to the preceding full campaign,
not another full-suite run or chapter acceptance.

### Typed root let-else patterns

`let name: Type = subject else { ... }` selects the exact union alternative and
copies its payload; the same declaration without else remains an ordinary type
annotation. Five added execution cases cover scalar success/failure, independent
array copying, a returned counted copy after source replacement, owning failure
cleanup, and a null payload in a selected nullable alternative. Six diagnostic
cases cover wrong alternatives, failure-scope isolation, unchanged ordinary
annotations, immutability, required divergence, and nonunion rejection.

Verification: `/tmp/ch15-typed-let-else-verification.log` exited zero. Clean Debug
and Release each passed the full default enum suite (158 executions/136 rejections)
and retained parser-tree, tuple, generic, matchtype, call-safety, union-default,
and model/IR suites. The full let-else slice (14 executions/12 rejections) passed
in all other layout/runtime modes per configuration, with emitted C O0/O2.
Parser trees remain unchanged. This is full defaults plus focused cross-mode
coverage, not a full 158-case eight-mode matrix or chapter acceptance.

### Null literal pattern leaves

The `null-pattern-*` contracts select absent versus present nullable components
inside enum and tuple patterns, including shared conditional-binding paths.
Present counted payloads retain ordinary finalization behavior. Null-only coverage
and a correlated tuple hole must reject with LYC304, as must a null pattern for a
nonnullable component. These controls do not yet assert root nullable admission.
Verified in Debug and Release full default suites (161 executions / 139 rejections), with this 3-execution / 3-rejection slice in all remaining layout/runtime modes, C O0/O2. See the development notes for retained-suite evidence and scope.

### Nullable root patterns

`null-root-*` checks absent/present selection in match and conditional bindings,
whole-subject counted copies after source replacement, single evaluation,
nonexhaustive null-only coverage, wrong literal types, and before/after-last-use
finalizer effects. Invalid lifetime input is compile-only. Verified Debug and
Release full defaults: 165 executions / 142 rejections each, retained tuples and
call safety; combined null-leaf/root slice: 7 executions / 6 rejections in the
other three layout/runtime modes per configuration, emitted C O0/O2. Receipt:
`/tmp/ch15-null-root-verification.log` (terminal zero, totals inspected).

### Nested string literal patterns

`string-pattern-*` checks empty, shorter/longer and same-length contents; independent byte-array contents; decoded UTF-8, embedded zero and newline; tuple patterns, alternatives, guard fallthrough, `if let` and let-else. Wrong scalar/array-element types and incomplete literal-only coverage must produce LYC304. These are nested `[u8]` leaves, not byte-array root admission. Verified in `/tmp/ch15-string-verification.log`: Debug/Release full default168 execution/145 rejection, retained tuples/call safety, and focused string3/3 in other layout/runtime modes; C O0/O2.

### Root byte-string patterns — verified

Root match subjects now admit exactly canonical `[u8]` through the existing leaf-subject gate. Other array element types remain outside this increment. Selection reuses decoded-byte length/contents comparison; whole-subject bindings retain independent array-copy semantics. Public controls prove one-time evaluation across match/if-let/let-else, independent copied bindings after source mutation, incomplete literal-only coverage rejection, and rejection of null against a byte array.

`/tmp/ch15-string-root-verification.log` records clean Debug and Release builds, all five string execution/five diagnostic controls in all eight configuration/layout/runtime modes (generated C O0/O2), and retained tuples and call-lifetime regressions in both configurations. The earlier full default 168/145 campaign preceded this admission change; it is not a full-current-suite receipt. No compiler changes beyond root admission were required.

Lesson: exact canonical admission can reuse existing selection and ownership paths; broadening to arbitrary arrays would be an unsupported additional promise.

### Enum-valued union alternatives — verified

`union-enum-*` covers scalar enum injection/extraction, exact subset widening, distinct nominal enum alternatives with equal-shaped payloads, nested array-copy independence and false guards, counted payload return/cleanup, and conservative finalizer effects before/after the last borrow use. The invalid lifetime case is compile-only (LYC326). Wrong nominal selection rejects with LYC304; union-valued enum payloads remain outside this slice and reject with LYC306. Focused Debug passed 5 execution / 3 rejection cases. Verified: clean Debug and Release each passed full default enum 175 execution / 150 rejection, retained tuples22/26, generics17/10, matchtype18/13 plus IR/corruptions, call safety, safe/unsafe union defaults, and 35 model/IR contracts. The focused 5 execution / 3 rejection controls passed in all additional layout/runtime modes per configuration, generated C O0/O2. Terminal campaign exit0 and numerical summaries checked. This is not a full175-case eight-mode run. Receipt: `/tmp/ch15-union-enum-verification.log`.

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

Tuple-valued enum payloads are supported recursively over the existing admitted
leaf types. `enum-tuple-payload-*` covers generic `PayloadBox<(i32,bool)>`, independent
array copying and false guards, returned counted ownership, deeper nested
selection, finalizer effects before/after last borrow use, infinite inline layout,
and nested ordinary-handle rejection. Campaign 1861 passes clean Debug/Release
full default suites, each 184 executions/156 diagnostic rejections, retained
suites and 35 development model/IR checks. The new five-execution/three-rejection
slice passes each other layout/runtime-debug mode per configuration at C O0/O2.
This is not a full-suite eight-mode run or Chapter 15 acceptance. Struct payloads
remain gated pending the separate contained-borrow/storage audit.

### Enum struct payloads (verified increment)

`enum-struct-payload-*` contains five execution and five compile-only rejection cases.
Struct payloads use immutable whole-value copied bindings: owned arrays copy independently
and counted members retain. This adds no struct destructuring patterns. Completed-field
validation rejects explicit references and ordinary nonowning handles, including forward
declarations and body-discovered generic instances. Infinite inline cycles reject with
LYC341. A unit-union compatibility control preserves unions' independent admission policy.

Campaign1923 passed clean Debug/Release full default suites, each189 executions/161
rejections, retained suites and35 development model/IR checks. This slice passed the other
three layout/runtime-debug modes per configuration, C O0/O2. Campaign1907's earlier188/161
receipt did not cover the subsequently corrected union-policy regression. Historical storage
limits above describe their milestones, not the current enum struct admission contract.
No chapter acceptance or full-suite eight-mode result is claimed.


## Historical match-only revision before parser removal

At this milestone, the supported selection construct became match. Conditional
binding and let-else were still parser-recognized but rejected semantically with
LYC306. The subsequent approved parser removal supersedes that compatibility
choice: both forms now require LYC201 parse rejection. Former behavior controls now use branch-local matches or
ordinary declarations initialized by value matches. Syntax-only requirements for
missing/diverging else are retired by the approved scope change; explicit deferred
form negatives replace them. Ownership, lifetime, loop cleanup, scope and immutable
copy controls remain. The aggregate count is coincidentally still 197 executions
and 168 rejections; equal counts do not mean unchanged fixtures.

Corrected full Debug suite passed (job2219). Cross-mode and cumulative receipts for
the final revision are pending; earlier receipts describe the earlier language.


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
