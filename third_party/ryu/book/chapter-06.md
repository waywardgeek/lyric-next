# Chapter 6 — Package the result and measure what it costs

## TL;DR

The conversion core returns scalar decimal parts and allocates nothing in the
measured paths. Rendering returns independent owned bytes and does allocate. The
required performance boundary is elapsed time within 10% of native Ryu on four
defined workloads under matched unsafe/O3 builds. Correctness, ownership, and speed
are separate claims; measure each with the real code. Historical timings do not
establish whether a new candidate meets that boundary.

## Deliver one ordinary module

A consumer copies the complete `src` directory beneath its import root and imports
that directory. Package qualification is `ryu`. Keep Common declarations, functional
bodies, and generated static data together. There is no native Ryu adapter, runtime
registry, package downloader, or compiler-specific formatting hook.

Expose the documented `shortest_f32/f64`, `fixed_f32/f64`,
`scientific_f32/f64`, and `general_f32/f64` operations. The explicit encoding APIs
are useful for callers already holding IEEE bits. Internal arithmetic helpers are
public to permit independent graders; that visibility does not make them a stable
consumer compatibility promise. Their assertions still apply.

Precision parameters are `u32`, but size calculations widen before addition or
subtraction. This avoids arithmetic wrap, not resource exhaustion. Huge output can
still fail fatally under the compiler's allocation policy. We have not executed a
maximum-u32 allocation, promised streaming, or provided recoverable memory errors.
Do not invent a hidden precision limit to pass a benchmark.

## Measure ownership, not just output

The allocation grader emits the real candidate C, inserts counting wrappers after
its standard includes, then compiles and executes it. The wrappers still allocate,
reallocate, and free real storage. An aligned header remembers requested byte size
so the observer can track live blocks and peak requested bytes. Failed realloc
preserves the original block; instrumentation must obey the real allocator contract.

Only allocation calls in the instrumented generated translation unit are counted.
This is not process RSS, libc/OS memory, static table size, or general leak detection.
A no-allocation core case and owned-output controls prevent an always-zero observer
from manufacturing success.

The original pre-workspace four-layout observations were:

- numerical core: zero generated allocations and frees;
- smallest-subnormal shortest text: 4 allocations, all released, peak 18 requested bytes;
- fixed text at precision 1,080: 3 allocations, all released, peak 2,474 bytes;
- scientific text at precision 1,080: 4 allocations, all released, peak 3,576 bytes;
- general text at precision 1,080: 7 allocations, all released, peak 4,021 bytes.

These positive counts are observations, not optimization requirements. The retained
contract is no allocation for the numerical core and actual allocation plus complete
cleanup for the tested owned-result paths. Changing a count requires investigation,
not automatically changing a valid test or claiming a leak.

### Historical lesson: the copy that output tests could not detect

The first scientific observation made 1,257 allocations; general made 1,269. All
were released and outputs were correct. Explicit element borrows were already in
place, but emitted C showed `ly_array_copy` immediately before some repeated
`len(digits)` observations. The frozen compiler did not honor the coding sheet's
broader no-copy expectation in these contexts.

At that historical boundary we did not change the compiler. Scientific construction already knows how many
bytes each block appends, so a local `collected` counter tracks that algorithm's
progress. It is updated at every append/truncate; one length observation remains
where rounding can grow the buffer. General formatting caches its immutable input
length. These are short-lived algorithm variables, not duplicate persistent array
state. Rechecking numerical results and allocation counts established the correction:
scientific fell to 4 allocations and general to 7. Return-value copies remain.

The lesson is to inspect emitted code and measure ownership. Neither a read-only
borrow annotation nor correct text proves an operation is allocation-free.

## Current reference measurement

The first public gate run after workspace adoption passed: binary32 shortest core
0.835× native elapsed time, binary64 shortest core 0.970×, owned fixed formatting
1.081×, and owned scientific formatting 0.990×. Each variant had one warmup and
nine randomized measured samples, with 2,000 repetitions per input. Both compilation
stages used unsafe/O3 for Lyric, and native C used O3. Core median milliseconds
were 14.523 versus 17.389 (binary32), and 19.214 versus 19.815 (binary64). Owned
formatting medians were 54.159 versus 50.108 (fixed), and 25.087 versus 25.341
(scientific). All timed checksums matched; full numerical campaigns separately
passed 53 checks in each of Debug and Release, covering all four layouts.

These are measurements of this reference on this host, not student receipts or
universal performance promises. Fixed formatting has only a modest margin under
the threshold. Retain raw samples and report a failing future run honestly rather
than rerunning until it passes. The following protocol, not these historical
numbers, determines acceptance of a new candidate.

## Required performance acceptance

The current reconstruction must take no more than **1.10 times upstream elapsed time** on each of four workloads: binary32 shortest numerical conversion, binary64 shortest numerical conversion, owned fixed formatting, and owned scientific formatting. Both Lyric and generated C use unsafe/O3 without debug instrumentation; upstream C uses O3. Unsafe trusts valid-input preconditions, so numerical correctness is checked separately before timing. This is a workload-specific engineering target, not a promise for every platform or input distribution.

Core conversion excludes strings and allocation. Complete formatting includes owned result allocation and cleanup on **both** sides. The buffered native API remains an informative control, not the acceptance denominator. All results are consumed through checksums, but a checksum cannot establish shortestness, tie handling, or precision rounding.

From the repository root, use an installed offline .NET 10 SDK and the freshly built compiler DLLs. First run `run_all.py` for Debug and Release against the same final library and graders. Each run currently comprises 53 checks: one table-bounds check plus 13 suites (including allocation activity) in four layouts. Do not modify compiler, source, or graders while these run. The Release numerical receipt is a mandatory input to timing and must match current candidate, compiler, staged standard-library environment, and grader hashes.

```bash
# Set these paths for your installation. CANDIDATE is the src directory, not its parent.
ROOT="$PWD"
DOTNET=/absolute/path/to/dotnet
CANDIDATE="$ROOT/third_party/ryu/src"
UPSTREAM=/absolute/path/to/pinned/ryu/ryu
EVIDENCE=$(mktemp -d)
for CONFIG in Debug Release; do
  DOTNET_GENERATE_ASPNET_CERTIFICATE=false "$DOTNET" build compiler/Lyric.csproj \
    -c "$CONFIG" --no-restore --nologo --tl:off || exit
  python3 third_party/ryu/graders/run_all.py \
    --candidate "$CANDIDATE" \
    --compiler "$ROOT/compiler/bin/$CONFIG/net10.0/lyric.dll" \
    --dotnet "$DOTNET" \
    --receipts "$EVIDENCE/$CONFIG" || exit
done
# Stop other CPU-intensive work before this command; it runs benchmarks serially.
python3 third_party/ryu/graders/performance.py \
  --candidate "$CANDIDATE" \
  --compiler "$ROOT/compiler/bin/Release/net10.0/lyric.dll" \
  --dotnet "$DOTNET" \
  --upstream "$UPSTREAM" \
  --numerical-receipts "$EVIDENCE/Release" \
  --results "$EVIDENCE/performance"
```

`UPSTREAM` contains `d2s.c`, `f2s.c`, `d2fixed.c`, and the matching headers from the pinned revision in `PROVENANCE.md`. Obtain it through the separately approved setup; these commands do not download dependencies. Use the same C compiler and machine for both sides. The tools record compiler version, platform, source hashes, actual flags, and workload definitions. Repository paths contain no implicit installation step.

The performance tool validates the numerical receipt before creating its results directory. It then runs nine measured samples after warmup, 2,000 repetitions per workload input, using seeded randomized order. It retains raw samples, sample order, generated C, executables, benchmark logs and exit files. `receipt.json` records all four ratios, before/after input hashes, and the final pass decision. A ratio is the median Lyric time divided by median native time, not an average of per-sample ratios. Exit zero requires every ratio to be positive and at most 1.10, matching checksums, and unchanged inputs. A failed threshold remains a failed result: investigate interference or generated code rather than silently retry until one run passes.

Keep the evidence directory until review is complete. It is disposable measurement output, not installed state; remove that exact directory only when its receipts are no longer needed. A clean correctness receipt, a passing timing gate, and human acceptance are three different boundaries.

## Optional diagnostic comparisons

`benchmark_core.py` and `benchmark_text.py` also run independently. Their defaults remain safe/O2; pass `--unsafe --optimization 3` explicitly for the acceptance mode. `--samples`, `--repeats`, and `--seed` support controlled investigations; `--artifacts` retains generated programs in a new directory. These standalone commands report measurements but do not enforce the acceptance threshold or substitute for the correctness prerequisite. `--unsafe-diagnostic` remains a compatibility alias in the core tool.

The older Chapter 23 and intermediate Chapter 27 measurements in development records describe their own compiler, source, and workload snapshots. Do not mix their ratios with current same-run controls or imply the current gate has passed merely because an isolated candidate passed earlier. Allocation activity likewise measures generated allocation calls and requested live bytes, not process-wide memory or universal absence of leaks.

## Take it for a Spin

Run from any writable working directory with absolute `DOTNET` and `COMPILER`
paths to the Chapter 28 build. This exercises its bundled standard-library package,
not an independently supplied candidate; use the numerical graders for that. This makes temporary local files, compiles, executes a program,
checks exact stdout and empty stderr, then deletes only its own temporary directory.
It makes no network requests and writes no user files outside that directory.

```sh
set -eu
: "${DOTNET:?Set DOTNET to the absolute .NET executable}"
: "${COMPILER:?Set COMPILER to the absolute compiler DLL}"
work=$(mktemp -d ./ryu-spin.XXXXXX)
trap 'rm -rf "$work"' EXIT HUP INT TERM
cat > "$work/main.ly" <<'LYRIC'
alias std.ryu as ryu
func main() {
    println(ryu.shortest_f32(0.1f32))
    println(ryu.fixed_f64(1.25f64, 1))
    println(ryu.scientific_f64(1250.0f64, 2))
    println(ryu.general_f64(1250.0f64, 3))
    println(ryu.shortest_f64(-0.0f64))
}
LYRIC
"$DOTNET" "$COMPILER" "$work/main.ly" -o "$work/demo"
"$work/demo" > "$work/actual" 2> "$work/errors"
printf '0.1\n1.2\n1.25e+03\n1.25e+03\n-0\n' > "$work/expected"
cmp "$work/expected" "$work/actual"
test ! -s "$work/errors"
cat "$work/actual"
```

The `1.25 → 1.2` result demonstrates nearest-even rounding at one fractional digit;
`-0` demonstrates preserved zero sign. These five observations are useful practical
checks, not broad numerical proof. Agent execution and human walkthrough acceptance
must be reported separately.

## Close the experiment honestly

Preserve the accepted compiler/upstream revisions, source and fixture hashes,
verification receipts, setup assistance, failed attempts, and measured limitations.
One successful reconstruction supports this library and construction sequence—not
an assertion that all popular libraries can be ported autonomously. Compiler gaps,
license obligations, and native integration needs differ by library.

Review and fresh reconstruction remain separate from author verification. The
owner decides acceptance, publication, and any future optimized version. Do not
silently replace the canonical source with a student's reconstruction or deploy
this library merely because its tests pass.
