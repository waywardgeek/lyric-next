# Chapter 6 — Package the result and measure what it costs

## TL;DR

The conversion core returns scalar decimal parts and allocates nothing in the
measured paths. Rendering returns independent owned bytes and does allocate. The
current port is slower than optimized native Ryu on the measured host. Correctness,
ownership, and speed are three separate claims; measure each with the real code.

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

The recorded four-layout observations were:

- numerical core: zero generated allocations and frees;
- smallest-subnormal shortest text: 4 allocations, all released, peak 18 requested bytes;
- fixed text at precision 1,080: 3 allocations, all released, peak 2,474 bytes;
- scientific text at precision 1,080: 4 allocations, all released, peak 3,576 bytes;
- general text at precision 1,080: 7 allocations, all released, peak 4,021 bytes.

These positive counts are observations, not optimization requirements. The retained
contract is no allocation for the numerical core and actual allocation plus complete
cleanup for the tested owned-result paths. Changing a count requires investigation,
not automatically changing a valid test or claiming a leak.

### The copy that output tests could not detect

The first scientific observation made 1,257 allocations; general made 1,269. All
were released and outputs were correct. Explicit element borrows were already in
place, but emitted C showed `ly_array_copy` immediately before some repeated
`len(digits)` observations. The frozen compiler did not honor the coding sheet's
broader no-copy expectation in these contexts.

We did not change the compiler. Scientific construction already knows how many
bytes each block appends, so a local `collected` counter tracks that algorithm's
progress. It is updated at every append/truncate; one length observation remains
where rounding can grow the buffer. General formatting caches its immutable input
length. These are short-lived algorithm variables, not duplicate persistent array
state. Rechecking numerical results and allocation counts established the correction:
scientific fell to 4 allocations and general to 7. Return-value copies remain.

The lesson is to inspect emitted code and measure ownership. Neither a read-only
borrow annotation nor correct text proves an operation is allocation-free.

## Time separate workloads

`benchmark_core.py` compares scalar shortest conversion for identical finite encoded
inputs. Each implementation returns decimal parts consumed by a matching checksum.
A monotonic native clock surrounds only the conversion loop. Compilation, process
startup, and final printing are excluded. One warmup precedes five samples; execution
order rotates. Both sides use C11 `-O2`, but native Ryu can use its architecture's
optimized arithmetic while Lyric uses the port's portable limb implementation.

The recorded safe core median times were about 1.96× native for binary32 and 2.43×
for binary64. A separately labeled unchecked diagnostic did not materially close
those gaps. That does not prove a single cause, authorize unsafe production, or
establish that compiler checks are free in every workload.

`benchmark_text.py` separately compares fixed/scientific output with both native
reusable buffers and native owned-result APIs. All sides consume every output byte
in the same checksum; cleanup is inside the timed loop for owned outputs. General
notation and shortest spelling differ from native interfaces, so no false direct
comparison is supplied for those APIs.

The longer sample used 256 finite encodings, precisions 0/2/6/17/50/100, 1,024
repetitions, and five measured samples. Lyric fixed took about 2.89× native owned
and 3.30× native buffered time. Scientific took about 3.71× owned and 5.24× buffered
time. Checksums matched. These are host/workload observations, not universal ratios,
and include output consumption. JSON records retain source/compiler/upstream hashes,
toolchain, exact timings, and checksums. No speed win was achieved. The recorded
timings precede the declaration-only Common refactor and subsequent token-preserving
readability cleanup; they are historical measurements of their recorded source
hashes, not freshly timed results for every later textual revision.

## Exercises and reproduction

Run all retained checks through this chapter using Chapter 0's exact command. Do
not substitute a benchmark for numerical grading. Run the allocation checker alone
when investigating ownership:

```sh
python3 third_party/ryu/graders/allocations.py \
  --candidate "$CANDIDATE" --dotnet "$DOTNET" --compiler "$COMPILER"
```

Repeat with `--soa`, `--debug`, and both for the retained layout matrix. The final
runner already does that. It requires zero live observed blocks after cleanup.

For a measured comparison, provide a local copy of the pinned upstream `ryu`
directory containing the source and headers. This command does not fetch it. Keep
other CPU-intensive campaigns stopped while timing; do not disable host services
or change system settings without permission. Use fresh output paths:

```sh
: "${UPSTREAM:?Set UPSTREAM to the pinned upstream ryu directory}"
: "${MEASUREMENTS:?Set MEASUREMENTS to an output directory}"
mkdir -p "$MEASUREMENTS"
python3 third_party/ryu/graders/benchmark_core.py \
  --candidate "$CANDIDATE" --dotnet "$DOTNET" --compiler "$COMPILER" \
  --upstream "$UPSTREAM" --output "$MEASUREMENTS/core.json"
python3 third_party/ryu/graders/benchmark_text.py \
  --candidate "$CANDIDATE" --dotnet "$DOTNET" --compiler "$COMPILER" \
  --upstream "$UPSTREAM" --repeats 1024 --output "$MEASUREMENTS/text.json"
```

Record results even when slower. Matching checksums are necessary but not a
replacement for the independent exact numerical suites. The unchecked diagnostic
is optional investigation, never a completion requirement. A missing upstream
checkout blocks comparison, not ordinary library use; report it rather than fetch
or substitute a different revision silently.

## Take it for a Spin

Run from any writable working directory with absolute `CANDIDATE`, `DOTNET`, and
`COMPILER` paths. This makes temporary local files, compiles, executes a program,
checks exact stdout and empty stderr, then deletes only its own temporary directory.
It makes no network requests and writes no user files outside that directory.

```sh
set -eu
: "${CANDIDATE:?Set CANDIDATE to the absolute candidate module directory}"
: "${DOTNET:?Set DOTNET to the absolute .NET executable}"
: "${COMPILER:?Set COMPILER to the absolute compiler DLL}"
work=$(mktemp -d ./ryu-spin.XXXXXX)
trap 'rm -rf "$work"' EXIT HUP INT TERM
cp -R "$CANDIDATE" "$work/ryu"
cat > "$work/main.ly" <<'LYRIC'
import "ryu"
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
