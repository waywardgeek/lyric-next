# Chapter 27 — Optimization, execution contracts, and exact numerical primitives

**Edition 1 status:** Bill accepted Chapter 27 and authorized its commit. The original
implementation and final campaigns are verified; the follow-up reciprocal
optimization also passed its numerical campaign and measured comparison. The
later byte-resize emission optimization has 16 focused checks, not a fresh full
regression campaign. No new independent review or reconstruction is claimed.

The later ordinary-Lyric workspace and paired-digit implementation was adopted
into the Ryu library and construction teaching. Its numerical campaigns and
existing within-10%-of-matched-upstream performance requirement remain separate
from the compiler feature checks here; Chapter 28 integrates that library work.
The development record preserves the earlier experiments and final frozen
receipts. Those results are Edition 1 evidence, not an Edition 2 reconstruction.

## Purpose and prerequisites

Start from Chapter 26. The following prerequisites describe the historical C#
verification recipe, not the implementation language of this edition. At chapter
entry, migrate invocation to the accepted Lyric predecessor while preserving
the existing checks and supplied-library provenance. Do not invent a new launcher
or require recreating older Ryu implementations. The original recipe used the
existing .NET 10 SDK, restored compiler dependencies,
Python 3, and a C11 compiler named `cc` on PATH. Do not download dependencies as
part of these experiments. Run commands from the repository root. The Ryu sources
are the retained library under `third_party/ryu/src`; its provenance and license
remain in that directory's parent. Ryu is still a Lyric library, not a native
formatting backend.

This increment separates three decisions that are often accidentally combined:
how hard the native compiler optimizes, which dynamic preconditions Lyric checks,
and whether the user explicitly requests diagnostic bookkeeping. It then uses a
small exact integer primitive and two library algorithms to reduce numerical
formatting overhead without relaxing floating-point semantics.

## 1. Keep three independent controls

The default optimization level is `-O0`. Accept exactly one of `-O0`, `-O1`, `-O2`,
or `-O3`; reject duplicates and unsupported levels instead of silently choosing
the last one. The native driver passes the selected level to `cc`. For `--emit-c`,
the level controls Lyric's instrumentation; the caller must separately pass the
matching level when compiling the resulting C.

Safety is independent of optimization. Safe programs retain required dynamic
checks at every level. `--unsafe` trusts dynamic preconditions at every level;
it does not disable typing, initialization analysis, borrow checking, cleanup,
or ordinary effects. Neither option permits general fast-math reassociation.

Debugging is independent of both. Emit a manual diagnostic call stack when
`optimizationLevel == 0 || debugChecks`. Thus default O0 retains the stack but
is not debug mode; optimized programs omit it unless `--debug` is requested.
Optimized unsafe debug programs intentionally pay for requested diagnostics.
Immediate failure locations remain even when the manual stack is absent.

Use one parsed integer, passed through the existing `EmitC`/`EmitIrC` declarations
in Common and their implementations. Do not add another persistent mode owner.
The native driver's early admission filter and its shared option parser must both
accept the flags. Preserve paired buffered C/header publication and staged native
executable publication: a failed compilation must not publish half an output.

In emission, gate frame declarations, frame walkers, function entry registration,
and return restoration consistently. Do not alter cleanup scheduling to remove
stack frames. Ownership and diagnostic instrumentation have different purposes.

## 2. Remove enforcement, not valid-program behavior

Unsafe omits ordinary dynamic arithmetic overflow, divisor, shift, cast, bounds,
nullable, variant, reference-count overflow, and invalid Result construction
checks. Allocation-size overflow, class-slot exhaustion, and nonzero allocation
failure remain checked: invalid backing storage must never be published, even in
unsafe mode. These failures are fatal diagnostics, not recoverable Results. It also omits the dynamic refusal to grow an array whose element has no
default value. Such growth remains invalid; static initialization rules remain.
Invalid unsafe operations may inherit C undefined or implementation-defined
behavior. They are not programs whose safe diagnostics we promise to preserve.

An assertion is special: unsafe erases its entire condition evaluation. Recognize
the resolved assertion builtin in function lowering before scheduling receiver or
argument work on the expression work stack. Return the existing unit continuation
immediately. Semantic checking still runs first, so malformed assertion arguments
are statically rejected. Removing only the emitted assertion call would wrongly
retain its argument effects.

Other checks can be omitted at their existing emission boundaries, but do not
gate allocation integrity on the emitted safe-check constant. Shared array
allocation helpers always check count-times-stride overflow before malloc/realloc
and null results before publication. Array push checks length-plus-one overflow;
class growth checks handle-space exhaustion. Retain overflow, Result construction,
and resize preconditions have separate policies. Audit helper and caller levels.
Keep allocation algorithms and publication order unchanged: a failed realloc
must not replace the old pointer, length, or capacity. Clear holders before
releasing owned children.

Do not delete a conditional merely because it looks defensive. Signed minimum
remainder by -1 must still produce zero without invoking C's invalid operation.
Capacity saturation can be part of computing a valid request. Explicit wrapping
arithmetic retains its specified behavior. Reference increments/decrements,
destruction, and recursive element cleanup remain unconditional. Explicit abort
and real output/flush failures remain program behavior. Requested debug checks,
including stale identities and unbalanced destruction, remain under debug mode.
Compile-time floating-point target-shape and no-fast-math requirements remain;
unsafe need not perform the runtime representation probes.

Unused checked arithmetic helper definitions may remain in emitted C. Audit the
selected call path rather than declaring failure merely because a diagnostic
string exists in an unused helper. Conversely, inspect generated or preprocessed
branches before optimization when proving guard omission: dead-code elimination
is not evidence that unsafe selected the intended path.

## 3. Add one exact unsigned primitive

Declare `mul_wide_u64(left: u64, right: u64) -> (u64, u64)`. Its result is low word
then high word, with exact mathematical product `low + high * 2^64`. It is defined
for every pair of unsigned 64-bit inputs, allocates nothing, and has identical
results in safe and unsafe modes. No general `u128` type is introduced.

Add one builtin identity in Common. Semantic builtin registration uses the existing
canonical tuple interning operation for two `u64` components and two `u64`
parameters. Ordinary call lowering already evaluates arguments left to right,
once each, and carries the resolved builtin identity. Keep that path and its IR;
there is no reason to add a new opcode or rediscover the builtin by spelling.

At emission, write the helper's two outputs directly into the canonical tuple's
`item0` and `item1` fields. Do not create a second C result struct or compute the
product twice. When the C compiler advertises a full-width unsigned extension,
widen before multiplication and split the result. Otherwise use four 32-bit limb
products. If `a = a1*2^32+a0` and `b = b1*2^32+b0`, compute the low product, add its
upper half into one cross product, split that carry, then combine the other cross
product and finally the high product. Keep intermediate sums within `u64`; a naive
sum of both full cross products can overflow. The retained fallback comments and
Ryu arithmetic chapter explain these bounds. Preserve the pinned upstream
attribution for the adapted portable arithmetic.

Ryu's `multiply_wide` keeps its existing `WideProduct` interface. Its body now
destructures the builtin tuple and constructs that library value. The compiler
knows no Ryu type. This is a Chapter 27 compiler prerequisite, not a retroactive
claim about the historical Chapter 23 reconstruction.

## 4. Improve digit writing without changing rounding

Audit the shared decimal block writer taught in the Ryu construction. Its caller supplies a block fitting
at most nine decimal digits and a requested width. For zero width, do nothing.
Otherwise save the old buffer length, resize once by the width, and fill only the
new suffix from right to left with `value % 10`, then `value / 10`. This preserves
leading zeroes and the existing prefix. Acquire no element address before resize.
Constant division also gives the native optimizer a simpler operation than a
changing divisor. Keep the numerical rounding algorithms and tables unchanged.

Scientific formatting likewise reuses its rounded digit owner, as taught at its construction point. Finish all carry and
exponent decisions before changing its layout. Compute space for sign, first
digit, optional decimal point, and fractional digits; resize before indexed writes.
Move retained digits backwards so overlapping destinations cannot destroy unread
source digits. Write the sign and decimal point, fill requested zero padding, and
append the exponent. Return this owner instead of allocating a second output
buffer and copying into it. Precision zero, negative values, carry into a new
exponent, and padding exercise different offsets and must be tested separately.

The library's Chapter 4 and Chapter 5 teach these algorithms at their construction
points. Historical array-copy workarounds are not current language semantics.
The rounded significant-digit count and final formatted length remain distinct
facts even when `len` itself is inexpensive.

## 5. Make unsafe tests actually observe results

Tests that put all meaningful work inside `assert` become vacuous under unsafe.
Use explicit mismatch output and exact expected stdout to observe valid results in
both modes. Keep tests of assertion erasure as assertions: their purpose differs.
Also remove invalid unsafe executions that expect a deliberately omitted guard.
Keep the corresponding safe failure and inspect unsafe generated code instead.
Never replace an intended diagnostic with “any nonzero exit,” which could accept
a crash. Update reported case counts when test selection changes.

The focused graders below use independent Python integers for wide multiplication,
force the portable C path with `-U__SIZEOF_INT128__`, check left-to-right argument
markers, test native-driver optimization forwarding, and inspect preprocessed
allocation guards. The allocation fake replaces only malloc/realloc with null
results. In safe and unsafe modes, the real emitted helpers must reject size
overflow before allocation and report nonzero allocation failure before publishing
storage. An exit observer checks that a failed reserve leaves the original
descriptor unchanged; zero-sized requests require no allocator call. Both native
O0 and O2 are exercised. This does not simulate every allocator or experimentally
exhaust class-handle space; the caller-side capacity checks also require source
review.

## 6. Build and run the focused checks

These are historical Edition 1 commands; publish the reconciled Lyric invocation
at chapter entry without dropping the existing checks. In this original recipe,
set DOTNET to your installed SDK executable. These commands assume dependencies
were restored during prerequisite setup. They build one configuration and finish
all its consumers before building the other. Graders remove their temporary files.
Every command must exit zero; read each reported count, not merely the shell's last
status. Keep `set -e` so a failed setup cannot be masked by a later success.

```sh
set -eu
: "${DOTNET:?Set DOTNET to the installed .NET 10 dotnet executable}"
ROOT="$PWD"
for configuration in Debug Release; do
    DOTNET_GENERATE_ASPNET_CERTIFICATE=false "$DOTNET" build compiler/Lyric.csproj \
        -c "$configuration" --no-restore --nologo --tl:off
    DLL="$ROOT/compiler/bin/$configuration/net10.0/Lyric.dll"
    python3 graders/ch27/allocation_guards.py "$DOTNET" "$DLL"
    python3 graders/ch27/precondition_guards.py "$DOTNET" "$DLL"
    python3 graders/ch27/optimization.py --dotnet "$DOTNET" --compiler "$DLL"
    python3 graders/ch27/wide_multiply.py --dotnet "$DOTNET" --compiler "$DLL"
done
```

These are focused checks, not cumulative acceptance. Run the retained Chapters
1–15 campaign, Chapter 25 ownership matrix, later/layout/model-syntax regressions,
and Ryu numerical/allocation campaigns serially with frozen source and grader
inputs. Rebuilding campaigns cannot promise unchanged DLL hashes; consumers of a
finished build should freeze those hashes too. Record complete receipts and logs.
Use the following public runners after the focused checks. The Chapter 25
[matrix instructions](../graders/ch25/README.md) contain the complete shell block;
run that block between the cumulative command and the retained consumers below.
It rebuilds both configurations. Do not run these campaigns concurrently.

```sh
make test CHAPTER=15 DOTNET="$DOTNET"
```

After the Chapter 25 matrix finishes, retain receipts in a fresh directory:

```sh
set -eu
: "${DOTNET:?Set DOTNET to the installed .NET 10 dotnet executable}"
ROOT="$PWD"
EVIDENCE=$(mktemp -d)
printf 'Retained evidence: %s\n' "$EVIDENCE"
for suite in focused later layouts model-syntax; do
    python3 graders/fixit-copy/regressions.py --suite "$suite" \
        --candidate "$ROOT" --dotnet "$DOTNET" --output "$EVIDENCE/$suite"
done
for configuration in Debug Release; do
    python3 third_party/ryu/graders/run_all.py --dotnet "$DOTNET" \
        --compiler "$ROOT/compiler/bin/$configuration/net10.0/Lyric.dll" \
        --candidate "$ROOT/third_party/ryu/src" \
        --receipts "$EVIDENCE/ryu-$configuration"
done
```

The retained suites currently contain 23, 114, 112, and 39 commands; each Ryu
campaign contains 53 checks, including allocation behavior in all four layouts.
Require zero exits, complete passing manifests, and every referenced log. Ryu's
runner records its own candidate/grader input hashes; separately freeze compiler
and remaining campaign inputs as described above. Preserve this evidence directory
for inspection, then remove it deliberately when it is no longer needed. These
commands do not install or publish anything. The completed Chapter 27 verification
and its acceptance boundary are summarized in Section 9.

## 7. Practical walkthrough

This historical Edition 1 walkthrough follows the Release build above. Adapt its
invocation at chapter entry for the Lyric candidate. The script compiles a valid full-width product
through the native driver in default safe mode and optimized unsafe mode. Checks
are outside assertions so both executions must do the arithmetic. The expected
product of two maximum words has low word 1 and high word `2^64-2`.

```sh
set -eu
: "${DOTNET:?Set DOTNET to the installed .NET 10 dotnet executable}"
DLL="$PWD/compiler/bin/Release/net10.0/Lyric.dll"
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT HUP INT TERM
cat > "$WORK/main.ly" <<'LYRIC'
func main() {
    let (low, high) = mul_wide_u64(18446744073709551615, 18446744073709551615)
    if low != 1 { println("bad low") }
    if high != 18446744073709551614 { println("bad high") }
    println("wide ok")
}
LYRIC
printf 'wide ok\n' > "$WORK/expected"
"$DOTNET" "$DLL" "$WORK/main.ly" -o "$WORK/safe"
"$WORK/safe" > "$WORK/actual" 2> "$WORK/errors"
cmp "$WORK/expected" "$WORK/actual"
test ! -s "$WORK/errors"
"$DOTNET" "$DLL" "$WORK/main.ly" -O3 --unsafe -o "$WORK/lean"
"$WORK/lean" > "$WORK/actual" 2> "$WORK/errors"
cmp "$WORK/expected" "$WORK/actual"
test ! -s "$WORK/errors"
```

The shell removes its disposable directory on exit. Successful output comparison
proves these two executions, not every product or every optimization combination;
the graders provide the broader oracle and mode coverage. Human walkthrough
acceptance remains a separate event.

## 8. Interpret measurements narrowly

Measure baseline and candidate in the same session with the same compiler,
native reference sources, input set, optimization flags, repeats, and sample
count. Pass O2 to both Lyric emission and C compilation. Otherwise a comparison
may accidentally measure default shadow-stack instrumentation. Preserve hashes
and checksums; matching checksums alone do not replace numerical oracles.

The development experiments found a binary64 core benefit from wide multiplication,
then a block-writing benefit and another scientific-buffer benefit. Fixed formatting
did not improve from the scientific-only change. Scientific formatting remained
slower than the native owned-result wrapper; the earlier improver's experimental
near-parity result was not reproduced. Allocation counts describe instrumented
generated calls, not total process memory or a universal leak proof. Detailed
session numbers and retained artifact paths belong in the development record,
not as portable performance promises in the language contract.


## 9. Verified evidence and acceptance boundary

The original Edition 1 final serial verification passed:

- Cumulative Chapters 1–15 with Debug and Release compilers; all 257 frozen inputs remained unchanged.
- The published Chapter 25 matrix: both compiler configurations, four runtime layouts, static refusals, and allocation checks at C O0 and O2.
- All 288 retained commands: focused 23, later 114, layouts 112, model-syntax 39.
- Ryu's complete 53-check campaign with each Debug and Release compiler, including four layouts, numerical oracles, and allocation checks.

The retained and Ryu consumers used frozen source and compiler binaries. Every
recorded check exit and log was audited. The public focused commands and native
walkthrough also passed for both configurations. Setup failures in external
campaign wrappers were corrected separately; passing stages were audited from
saved evidence rather than needlessly rerun.

The development record contains receipt locations and the failed setup attempts.
Bill subsequently accepted the compiler chapter and its walkthrough, as recorded
in the development history. The later Ryu follow-up was verified and approved for a scoped commit, but no separate human walkthrough was reported for that follow-up.
No new independent review or student reconstruction was performed. None of these
receipts establishes Edition 2 verification or human acceptance.


## Historical precision reciprocal follow-up

These Edition 1 measurements precede the adopted workspace follow-up described
above; they are not the final workspace performance-gate result.

The precision converter's final remainder calculation now uses an exact reciprocal
instead of four dependent reductions. Ryu Chapter 5 teaches the full-domain proof,
column carries, and why the low 32 quotient bits suffice; no public arithmetic
contract is narrowed. The expanded independent oracle covers 11,236 products.
Debug and Release each passed all 53 Ryu checks, plus unsafe/O3 precision arithmetic
in all four layouts per configuration, with frozen-input hashes verified.

A separate unsafe/O3 comparison (both compilation stages, 2,000 repetitions,
nine randomized measured samples after warmup) reduced median fixed-format time
from 75.935 to 68.466 ms and scientific time from 42.047 to 38.146 ms: 9.8% and
9.3% less time respectively. Complete owned results still took 1.36 times and
1.49 times the native C wrapper's time. Checksums matched and all 55 timing
inputs remained unchanged. These are workload-specific measurements of the
reciprocal change, not universal performance guarantees or evidence attributing
the remaining gap to allocation or output assembly. Numerical correctness comes
from the independent oracle campaign, not the timing checksums.
