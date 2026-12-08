# Chapter 16 development graders

## Current contract and historical receipts

The generator suite currently has 45 execution cases and 20 specified rejections.
Top-level ordinary/generic producers support copied integers, Boolean values,
ordinary/counted nominal class handles and their nullable forms, rank-one arrays
of integer/Boolean or nonnullable counted-handle elements, and tuples recursively
composed of supported values. Reference yields, method producers, indexed
consumption, and unsupported aggregate components remain excluded.
Built-in array iteration is separate: 18 execution cases, 16 specified rejections,
and two direct-C/runtime checks. The value-admission milestones below preserve
historical counts and restrictions, not competing current contracts. Later
receipts supersede their then-pending cumulative verification status.

These are public, retained development contracts, not a completed chapter or an
accepted generator implementation. Supply the independently built candidate;
no grader may edit that implementation.

The reconstruction follow-up adds rejection of unused generic producers with zero or two yield sites, immutable generator-binding reassignment, and indexed array bindings, plus a mutable-local-copy positive. These close declaration and binding coverage gaps; they do not change the stopped student trial or its historical receipts. The follow-up reference campaign passed all eight generator/array/numeric-inline cells, retained generics in both configurations, and cumulative Chapters 1–15 in Debug and Release. See [book/notes/ch16-reconstruction.md](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch16-reconstruction.md) for exact evidence boundaries.

## Generator behavior (copied-value development slice)

```sh
python3 graders/ch16/generators.py "$DOTNET" compiler/bin/Debug/net10.0/Lyric.dll
```

Run from the candidate repository root, with `DOTNET` naming the installed .NET
10 SDK executable. The current 45 positive and 20 negative fixtures cover scalar,
class-handle, nullable-handle, scalar-array, counted-element-array, and supported-tuple direct expansion, argument order, lexical isolation, nested iteration, producer-local
return, consumer transfers, cleanup, assignment flow, and lifetime rejection.
They use the retained Chapter 10 harness and execute emitted C at `-O0` and
`-O2`; invalid lifetime cases are compile-only. Some positives contain checked
but uncalled lifetime helpers, not runtime demonstrations of those helpers.
The cumulative Debug/Release regression command passed in campaign 315.
All 14/10 cases passed in all four layout/runtime-debug modes in both
configurations (campaign 315 plus continuation 343), with emitted C at
`-O0` and `-O2`. The structural grader required an argument-order repair
before its nondefault-mode runs; compiler inputs were unchanged. That receipt
preceded handle admission. The new 20/12 suite passed campaign 382 in all eight configuration/mode
combinations (Debug/Release, AoS/SoA, runtime checking off/on), with emitted
C tested at O0/O2. Both configurations also passed 18 retained cross-call
safety checks, 17/10 generic cases, and 3 ordinary-call admission checks.
The allocation-free numerical direct-expansion check passed in all eight modes.
This is historical focused handle-increment evidence, not a new full cumulative run.
That slice admitted nonnullable ordinary and counted class handles. Later milestones
below admit generic producers, nullable handles, scalar/counting-element arrays,
and tuples composed of supported values. Structs, unsupported array elements,
and explicit-reference parameters or yields remain gated. Counted tests check
cleanup on exhaustion, continue, break, and caller return. Maintained-list
traversal executes, while deleting its current child is a compile-only rejection.

### Generic producer milestone

Explicit and inferred generic producers use ordinary concrete specialization,
then fresh per-consumption declarations and runtime locals. Canonical type bindings
are restored into each fresh scope. Active concrete recursion is rejected; nested
finite expansion remains allowed. Argument-once, nested expansion, counted cleanup
on break, and direct/mutual generic cycle fixtures are retained.

Fresh Debug/Release builds and all eight configuration/layout/runtime-debug
combinations passed 24 execution cases and 14 specified rejections, with C O0/O2.
Both configurations also passed ordinary-call admission 3/3 and retained generics
17 executions/10 rejections. The direct-C numeric fixture now includes generic
consumption: all eight modes passed structural inspection and O0/O2 execution.
This is focused evidence, not a new cumulative run or performance measurement.

## Structured one-shot IR boundaries

```sh
python3 graders/ch16/scope_ir.py "$DOTNET" /absolute/path/to/candidate
```

Requires the installed .NET 10 SDK and Clang. The adapter compiles the candidate's
actual compiler sources in a disposable directory, with package sources disabled.
It parses, checks, and lowers a small program, then replaces checked loops with
one-shot scopes using real IR relationship methods. No source generator admission
is inferred from this lower-level probe. All temporary build/C artifacts are
removed when the grader exits.

Python compares 14 named raw observations, including exact exception diagnostics,
and requires six emitted-C executions to exit zero with exact stdout and empty
stderr. The three runtime cases, each at `-O0` and `-O2`, cover nested local leaves,
a leave targeting the outer scope, and natural completion. Wrong result values
print a distinct failure string rather than sharing the expected fallback.

The malformed cases cover an incompatible continue attachment, a nonancestor
leave target, an unavailable private definition, and an abandoned ownership
transfer. The last must pass structural and operation validation before execution
validation rejects it. Invalid graphs are restored and validated again; they are
never emitted or executed. Boundary destruction must clear the incoming transfer's
back-reference. The adapter reports observations; Python owns pass/fail decisions.

All these contracts are retained. This is not yet complete coverage of generator
expansion, lifecycle, recursion rejection, combined borrow checking, or performance.

## Per-consumption semantic ownership

`python3 graders/ch16/expansion_model.py DOTNET CANDIDATE_ROOT` runs 41 retained
lifecycle and declaration-classification observations. Supply the .NET 10 executable and independent candidate
checkout root, as for `scope_ir.py`. The C# adapter constructs actual compiler
objects and reports raw state; Python checks exact observations and exception
messages, including boolean types. Missing or extra observations fail.

The probe checks distinct producer clones and declaration identities, original
lexical lookup, scope ownership, duplicate-site refusal, immutable published
syntax, and complete retirement through the expansion, declaration, scope, cloned
syntax, producer, source site, and analysis. Its parsed `for` sites live in unused
generic bodies. It does not admit or execute source generators and is not a
substitute for the behavioral generator grader.


## Ordinary-call rejection

```sh
python3 graders/ch16/call_admission.py "$DOTNET" compiler/bin/Debug/net10.0/Lyric.dll
```

Run this retained compile-only grader with Debug and Release candidates. Three
cases cover explicit and inferred generic calls, including an invalid argument
that must not be inspected before rejecting the ordinary call form. Each requires
exit 1, empty stdout, and a located LYC306 diagnostic with the exact loop-only
message. A crash, timeout, unsupported `gen` type error, or argument error fails.
No rejected program is executed. These tests establish the call restriction, not
direct-loop consumption or non-generic signature admission.

## First direct scalar expansion

The original scalar milestone had 14 positive cases and 10 compile-only negatives. Positive
cases require exact stdout and exit zero at C O0/O2; the labeled last-borrow-use
control checks an uncalled helper and does not execute it. Negatives require the
listed diagnostic code and must not run. That milestone admitted direct
nongeneric top-level scalar producers, scalar value parameters, and one immutable
copied name at consumption. Later milestones extended its value storage as described in the current contract above. Nested generators and lexical loops are covered.

```sh
python3 graders/ch16/generators.py "$DOTNET" compiler/bin/Debug/net10.0/Lyric.dll
python3 graders/ch16/inline_codegen.py "$DOTNET" compiler/bin/Debug/net10.0/Lyric.dll
```

Both accept leading `--soa`, `--runtime-debug`, or both and the Release assembly
in place of Debug. The generated-C grader is explicitly a current C-backend
structural contract: `ly_sN` identifies source functions. Its numerical fixture
must emit only main, an inline loop, and the listed checked-arithmetic helpers and
constant macro. No allocation/callback/producer call or runtime frame is needed.
Runtime output/exit checks independently verify the numerical result. These are
not timing benchmarks, retained-list traversal evidence, or chapter acceptance.

The scalar cumulative/all-mode campaign completed as described above; it predates
later value and array-iteration increments. See [book/notes/ch16-generator-scope.md](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch16-generator-scope.md)
for subsequent focused evidence and corrected failures.

### Generator/handwritten comparison (observational, not a timing gate)

From the repository root, using the already-built Release compiler:

```sh
python3 graders/ch16/compare_expansion.py --scale 100 --samples 7 \
  --output /tmp/lyric-generator-comparison-aos -- "$DOTNET" compiler/bin/Release/net10.0/Lyric.dll
python3 graders/ch16/compare_expansion.py --soa --scale 100 --samples 7 \
  --output /tmp/lyric-generator-comparison-soa -- "$DOTNET" compiler/bin/Release/net10.0/Lyric.dll
```

Set `DOTNET` to the installed .NET host and, where needed, `SDKROOT` to the
installed macOS SDK. Requires Python 3 and Clang, no downloads. Output directories
must be empty. The script preserves paired Lyric sources, generated C, diagnostic
and timed executables, and `report.json`. These disposable directories may be
removed after preserving any desired report.

Both variants perform identical numeric accumulation or maintained ordinary-list
traversal, and must print exactly `OK` with successful exit at C `-O0` and `-O2`.
The list setup and teardown are identical. A separate instrumented binary counts
executed malloc/realloc calls and source-function entries, including setup and
teardown; timed binaries are not instrumented. The list is noncounted, so this
comparison does not measure counted traversal retain/release traffic. Generated
helper occurrences include declarations and are only an inspection inventory,
not dynamic counters.

Seven warmed process samples are recorded by default. Medians include startup,
construction, traversal, printing, and teardown. Ratios are observations, not
pass/fail thresholds or universal performance claims. Layouts are selected by
`--soa`, never inferred from directory names. The first small exploratory run
named `soa-1` accidentally omitted that flag and was AoS; it is not SoA evidence.
Scale-100 runs completed in both layouts with matching checksums and dynamic
allocation/source-entry counts. Exact measured medians and limits are recorded in
[book/notes/ch16-generator-scope.md](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch16-generator-scope.md); these observations are not timing gates.

The comparison also includes a counted-child `refs` list. Its copied-C diagnostic
execution counts actual `*references += 1` and `*references -= 1` operations,
not empty-holder release calls, initial counts, or finalization-hold restoration.
It requires nonzero ownership activity for this fixture. Timed binaries remain
uninstrumented. At scale 1, both layouts' paired variants each performed
3,001,000 retains and 3,002,000 releases, including setup/teardown. This is equal
ownership traffic relative to the handwritten copied-binding loop, not zero
reference-count overhead or a compiler-workload benchmark.

## Nullable copied generator values

At this historical nullable milestone, the behavioral suite had 31 execution cases and 15 specified rejections.
Nullable ordinary and counted class handles use existing typed copy/cleanup rules;
null owns no reference. Tests include null and present values, early exits,
repeated continue, generic inference, ordinary-handle use, and compile-only
invalidation. All eight Debug/Release × layout/runtime-debug combinations pass at C
`-O0`/`-O2`, with direct-C checks and focused call-admission, cross-call safety,
and ordinary generic regressions in both configurations (campaign 511, exit 0). Earlier 24/14 receipts describe the preceding generic milestone, not
that expanded suite. Reference yields and aggregate values were unsupported at that milestone; subsequent array and tuple milestones supersede the aggregate restriction.

### Scalar-array copy milestone

Arrays of integer or Boolean elements now use ordinary independent copies for
parameters and yielded bindings. The new fixtures cover producer/consumer/caller
copy independence, generic `[T]` producers, break, and caller return. Nested and
counted-element arrays were gated at that milestone; the next milestone admitted counted elements. Debug and Release pass all four layout/runtime-debug
modes, each with 35 executions and 15 specified rejections at C O0/O2. Both
configurations also pass all 18 retained cross-call safety checks. This is focused
array evidence; the earlier cumulative run predates nullable and array admission.
These tests are not a leak-freedom or sanitizer claim.

### Counted-element array receipt

Rank-one arrays of nonnullable counted handles use ordinary owning array copies
at parameter and yield boundaries. Temporary-only fixtures cover exhaustion,
break, caller return, repeated continue, and generic producers. A compile-only
lifetime pair checks producer use after consumer destruction; it does not execute
invalid source. All eight Debug/Release × layout/runtime-debug combinations pass
41 execution cases and 16 specified rejections at C O0/O2; both configurations also
pass 18 retained cross-call safety checks. This is focused verification. Ordinary
handle arrays, nullable elements, and nested array generator values remain gated; the subsequent tuple milestone admitted supported tuples.

### Copied tuple milestone

Tuple components must recursively satisfy the existing generator-value admission
rule. Public cases exercise scalar tuples, independent array copies in tuples,
and counted-component cleanup on consumer break. Debug passed 44 execution
cases and 16 rejections; the full focused mode matrix subsequently passed, as recorded below. No tuple-specific
ownership or lifetime lowering was added. This is not a full cumulative or leak audit.

Verified tuple receipt: fresh Debug and Release builds, all eight combinations of
configuration and default/SoA/runtime-debug/both modes, each 44 execution cases and
16 specified rejections at C O0/O2. Retained cross-call safety passed 18/18 in each
configuration. The serial campaign terminated with exit code 0; saved numerical
receipts were independently asserted. This is focused evidence, not a new full
cumulative run, leak audit, or tuple performance measurement.


## Built-in array iteration

From the repository root, supply the candidate compiler command:

```sh
python3 graders/ch16/array_iteration.py "$DOTNET" compiler/bin/Debug/net10.0/Lyric.dll
python3 graders/ch16/array_codegen.py "$DOTNET" compiler/bin/Debug/net10.0/Lyric.dll
```

Set `DOTNET` to the installed .NET executable first and build the candidate using
this README's prerequisites. Substitute Release for Debug when checking that
configuration. Both runners accept leading `--soa` and/or `--runtime-debug`
before the candidate command. They compile emitted C at both `-O0` and `-O2`.

### Current contracts

`array_iteration.py` contains **18 execution cases and 15 specified rejections**.
Compile-only invalid lifetime fixtures are never executed. The suite covers:

- Original storage selected once, with the initial length fixing the range.
  Plain iteration copies each element; `for ref` aliases its actual writable slot.
- Nested strings and arrays, later-element writes, and nested reference loops.
  No implicit borrowed-element exception changes ordinary value semantics.
- Computed iterable ownership and counted finalization on exhaustion, continue,
  break, and caller return. Reference iteration requires existing writable
  selected storage; a computed temporary supports copied iteration only.
- Immutable binding and reference-source checks, zero-iteration assignment, and
  repeated assignments through enclosing loops.
- Backing invalidation across the next iteration, including helper effects,
  indexed iterable sources, and object-field replacement or owner destruction.
- Element-reference invalidation before its last use, independently of the
  backedge. Grow/destroy-and-break controls distinguish ended traversal from a
  still-needed reference.

Field selection preserves a logical place rather than manufacturing a fixed
address to the descriptor. An indexed source acquires backing one depth below
its selected descriptor; an element alias preserves that backing depth. These
are construction facts, not exemptions from the ordinary lifetime rules.

`array_codegen.py` checks two nested-loop fixtures. Copied iteration requires
one row copy but no whole-source copy; reference iteration requires neither.
Both use direct loops without a per-element source function call. The same
fixtures execute and check their results. These are structural and behavioral
checks, not timing measurements or a general optimization proof.

### Verification boundary

The current focused campaign has passed all eight combinations of Debug/Release,
AoS/SoA, and runtime checks/debug identities: 18/15 behavior cases and both
structural/runtime fixtures per combination. Default generator 44/17 and retained
cross-call safety 18/18 also passed in both compiler configurations. The outer
campaign completed with exit code 0, including `make test` through Chapter 15 in
Debug and Release. Both configurations report 197 enum executions, 168 specified
rejections, and 37 canonical-union/IR observations. Receipt totals were asserted
after completion. A cleanup-scope comment was added afterward; no executable
source changed. This is regression evidence, not review, reconstruction, or
chapter acceptance. Earlier milestones and the two depth-defect baselines are
preserved in [book/notes/ch16-generator-scope.md](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch16-generator-scope.md).
