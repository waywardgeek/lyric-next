# Chapter 6 build profile

Bill requested profiling after repeated long header-generation waits. Chapter 6
feature edits are paused at the prepared-block-scope increment: O0 build and
semantics82/numeric140/compound18/unsafe53 pass. This is not Chapter 6 completion.

## Method and inputs

Measured the actual approved bootstrap's `--emit-c-header` invocation over
`edition-2/src/main.ly`. Approved DLL and shipped library were not modified.
One native-sampled run took 94.785 seconds and produced 2,476 header bytes.
Native samples showed managed CPU work but did not resolve managed methods.

A disposable copy of the current C# compiler was instrumented with Stopwatch
boundaries, then sweep/function timing and allocation counters. Its 36 output
stdlib files match the approved bootstrap's library byte-for-byte. This is a
current-source diagnostic build, not a promoted or installed bootstrap. The
first diagnostic run took 95.337 seconds. All three instrumented headers match
the approved header byte-for-byte. Header equivalence does not prove full
compiler equivalence or validate a future optimization.

## Measured bottleneck

First phase profile, seconds:

- Load: 0.391428
- Semantic checking: 92.815268, including lifetime analysis: 92.526957
- IR lowering: 0.210062
- IR/C/header emission: 0.597247

Lifetime analysis accounts for about 97% of elapsed time. Calling this slow
header writing was misleading: the header command repeats whole-program checking.
The build script separately runs C generation and header generation. The initial
phase profile isolates the header invocation; later clean measurements cover both.
No directly timed whole-build baseline was captured.

The second profile found 10 full fixed-point sweeps over 476 functions.
`emission_expression` consumed 51.942729 seconds across those sweeps; the next
largest function consumed about 5.37 seconds. In the third profile this function
has 1,545 lifetime graph events. Mature sweeps process 81,432 event visits and
allocate about 12.39 GB cumulatively per call. Graph construction is sub-millisecond;
the solver consumes the time. Allocated bytes measure churn, not retained heap size.

Hotspot totals from the third run:

- Calls including final validation: 11
- Event visits: 773108
- Allocated bytes: 113929526232
- Solver seconds: 57.759371

## Initial explanation and proposed experiment

`CheckBorrows` clones several sets and a complete list of per-storage sets for
each work item, then merges into successor states. Its queue can contain multiple
entries for the same event; state is merged before enqueue. The global coordinator
reruns every function until no summaries change, including expensive functions
whose measured visit/allocation counts have already stabilized.

The initial recommendation was to coalesce already-pending event entries while keeping
transfer functions, summary lattice, diagnostics, and ownership semantics unchanged.
An event must be marked not-pending before processing so a self-edge can schedule it
again. At that profiling boundary it was proposed, not implemented or verified. The
authorized experiment and its limited result are recorded below. A dependency-
driven interprocedural schedule is a larger subsequent option, not yet justified
as the first change. Combining C/header output would avoid one full invocation but
would not cure the underlying solver cost.

At the initial profiling boundary there were no production analyzer edits. The
subsequent authorized repair is described below. No old bootstrap was overwritten,
and no installation, push or Chapter 7 work occurred. Several diagnostic edit guards refused guessed anchors;
one diagnostic packaging build failed on an omitted Ryu license, corrected by
copying the existing license. Failures and full profiles remain under ignored
`build/profile-build/`. Instrumentation changes only those disposable files.

## Authorized repair and verification

Bill approved the targeted solver repair after the profiling report. Queue
coalescing alone was insufficient: hotspot visits changed from 81,432 to 81,399.
The retained second experiment adds reverse-postorder discovery scheduling,
computed iteratively from the existing control-flow graph. Diagnostic validation
retains FIFO order and repeated entries; only nondiagnostic summary discovery is
reordered/coalesced. No graph, transfer or merge semantics changed.

The instrumented ordered run reduced lifetime analysis to 34.56 seconds, about
2.7x faster than the initial profile. Hotspot discovery visits fell to 5,539 and
allocation to about 1.95 GB per pass. Final FIFO validation remains expensive;
full-program rescans also remain. There is no claim of a tenfold build speedup.

A clean uninstrumented candidate builds, using an exact copy of the approved
36-file stdlib. Six existing suites exited zero with empty stderr: static154,
handles2, cleanup refusals2, relationships14 execution/9 rejection, parameters7
execution/6 rejection, and HashIndex6 execution/4 rejection. The HashIndex runner's
inherited summary calls its rejection cases “tuple”; these are its actual index
cases, not a separate tuple campaign. Receipts: `build/profile-build/candidate/`.

Clean candidate timings and comparison limits are recorded below. The prior
approved bootstrap is unchanged; the chapter implementation remains unfinished
and uncommitted, separate from this bootstrap repair.

### Clean timings and output-comparison control

The clean candidate emitted the header in 35.1395 seconds (approved isolated
header: 94.785 seconds); header bytes matched. C emission took 35.6422 seconds.
Its bytes did not match the earlier approved build artifact: generated names
were broadly renumbered. Both commands used the same documented options.
A controlled original-DLL run in the candidate's identical directory/library
layout still differed and took 94.9803 seconds. This rules out copied-directory
layout as a sufficient explanation. Two consecutive approved-DLL invocations on
an identical tiny program also produce different C bytes, reordering aggregate
declarations and generated identifiers. Thus exact C equality is not an available
baseline guarantee; no normalization was used. Header equality remains established.
The emitter uses hash-based aggregate-type discovery, consistent with the observed
variation, but the exact source of nondeterminism was not isolated or repaired.
The controlled clean C comparison is 94.9803 to 35.6422 seconds, about 2.66x faster;
the header comparison is about 2.70x faster. These are single-run observations.

## Durable repair input

The original approved bootstrap is preserved. The repaired candidate is archived at:

`/Users/bill/projects/lyric-selfhost-pilot/bootstrap-repairs/ch06-lifetime-order/after/Lyric.dll`

DLL SHA-256: `c178224f572c9daf8023790762605c364d59bb149ecaf8782f8743014bc4ba61`. Sibling before/after manifests and `evidence/` retain
profiles, failures, test receipts and before/after analyzer source. The actual
Edition 2 O0 build completed in 73 seconds, followed by semantics82, numeric140,
compound18 and unsafe53, all exit zero with empty stderr. Generated C is exercised
at both optimizations by the existing harnesses; this is not an O2 compiler-build
campaign. No directly timed whole-build baseline was captured, so the whole-build
speedup is not claimed from this elapsed time. This is not self-hosting or Chapter 6 completion.
