# Chapter 1 — Exact arithmetic beneath binary32 conversion

## TL;DR

Before converting a float, establish the integer operations on which the conversion relies. Implement only the bounded helpers required by the pinned Ryu binary32 path. Use ordinary Lyric integer arithmetic and explicit narrowing. Verify results with a Python grader using arbitrary-precision integers, independently of the translated algorithm.

This chapter constructs the retained arithmetic and table-access foundation. Chapter 2 adds interval selection and shortest conversion; passing arithmetic alone does not establish those later behaviors.

## First increment: multiply, then shift

For a nonnegative integer `m`, factor `f`, and shift `s`, the mathematical result is:

```
floor((m * f) / 2^s)
```

The full product need not fit in u64. Split the factor into its low and high 32-bit limbs, form the two products, then combine the needed high portion before shifting. Do not multiply in u64 first and attempt to recover discarded high bits afterward.

The initial supported domain is `m < 2^26`, `f < 2^61`, and `33 <= s <= 63`, with the mathematical result fitting u32. These bounds describe the first helper contract, not all possible unsigned multiplication. Confirm the converter's actual call-site shifts against this domain before integration; expand the helper deliberately if needed.

The two limb products and their intermediate addition must be shown to fit u64 under the stated domain. Narrowing must preserve the exact result, not silently truncate an oversized value. Invalid-domain inputs are programming errors and must be rejected explicitly; they are not recoverable numerical conversion results.

## Independent checks to build alongside it

The grader supplies an independent candidate library and compiler. It computes expected results directly with Python integers, not a second implementation of the limb algorithm. Cases cover zero, limb boundaries, maximum admitted operands, shifts at both ends, carries from the low product, deterministic generated inputs, and intended invalid-domain rejection.

A successful execution requires exit zero and byte-exact expected output. Rejection checks must establish the intended assertion/diagnostic rather than accept a crash, timeout, or arbitrary nonzero exit. Compile and execute separately. Keep grader logic outside the candidate solution.

Before claiming sensitivity, introduce a deliberate defect in a disposable copy and establish a wrong numerical result detected by the grader. A compile failure does not demonstrate numerical sensitivity.

## Arithmetic scope beyond multiply/shift

Add exact divisibility-by-powers-of-two and powers-of-five helpers and bounded logarithm helpers only as the binary32 call sites require them. Their domains, zero behavior, and integer approximations need explicit contracts and independent checks. Adopt static tables with pinned provenance and verify their values, dimensions, and access boundaries.

No floating-point conversion, public text-rendering API, interpolation integration, or performance superiority is established by this chapter's arithmetic checks.

## Upstream domain audit (development evidence)

The pinned `f2s.c` constructs interval numerators below `2^26`. Its full-table
factors are below `2^61`. Enumerating all finite binary32 exponent fields with
upstream's integer logarithm formulas gives main-path shifts 55–60 and
conservatively included extra-digit shifts 52–57. Thus all these shifts fit the
helper's proposed 33–63 domain. This is a caller-domain audit, not conversion
correctness or shortestness evidence.

An initial enumeration incorrectly also asserted that every conservatively
included conditional table index was valid. It failed: the power extra-digit
formula reaches index 47 when its mantissa-dependent branch condition is ignored,
whereas the table ends at 46. The corrected enumeration separates shift bounds
from table reachability. Proving the latter belongs with the converter's actual
branch conditions; do not treat an exponent-only enumeration as that proof.

## Construct the bounded multiply-and-shift helper

Implement `pub func mul_shift_32(m: u32, factor: u64, shift: u32) -> u32`
in package `std.ryu`, in the library source directory. This operation is value-like:
its arguments and result are scalars, it holds no relationships, and it owns no
storage. Public visibility lets separately compiled clients and the external
grader call it; this is an arithmetic building block, not yet the consumer
float-formatting API.

Let `B = 2^32` and split `factor = high * B + low`, with `low < B`.
Then the exact product is:

```text
m * factor = (m * high) * B + m * low
           = (m * high + floor(m * low / B)) * B + remainder
```

The remainder is between zero and `B - 1`. Since `shift > 32`, it cannot
contribute to the quotient after division by `2^shift`. Therefore:

```text
floor(m * factor / 2^shift)
    = (m * high + ((m * low) >> 32)) >> (shift - 32)
```

This is an equality about exact integers, not an approximation or reliance on
unsigned wraparound. The discarded remainder cannot carry across the next
integer quotient boundary: the fractional parts sum to strictly less than one.

Implement these as readable separate steps:

1. Assert `m < 2^26`, `factor < 2^61`, and `32 < shift < 64`.
2. Extract the low 32 factor bits with `!as u32`; this is intentional modular
   conversion. Obtain the high word by shifting the original `u64` by 32.
3. Widen the numerator and low word before multiplying. Both products use `u64`.
4. Add the upper part of the low product to the high product.
5. Shift that sum by `shift - 32` and convert with checked `as u32`.

The low product is less than `2^58`. The high word is less than `2^29`, so
its product is less than `2^55`. The combined sum is less than
`2^55 + 2^26`, safely inside `u64`. Thus ordinary checked multiplication and
addition suffice. Do not surround this algorithm with `unsafe` or replace its
checked result conversion with modular narrowing: those would hide broken caller
contracts rather than preserve the mathematical operation.

The result-fit precondition is checked by the final conversion. It is a distinct
failure from a bad input bound. In safe execution on the current compiler, bad input assertions
report located `LYR010`, while an out-of-range result reports located `LYR005`.
Both terminate with exit code 1 and no successful result. These are programming
errors, not recoverable `Status` values. Unsafe execution retains these input
preconditions but omits their dynamic enforcement, including assertion operand
evaluation. Execute invalid-domain diagnostic tests only in safe mode; valid
unsafe tests must observe their results outside assertions. No allocation or
cleanup API is needed.

## Exact divisibility

Implement `multiple_of_power_of_2(value: u32, exponent: u32) -> bool`. Accept any
value, including zero, but assert exponent below 32 before shifting. Construct
`(1u32 << exponent) - 1u32` and test whether AND with the value is zero. Exponent
zero yields mask zero. This predicate allocates nothing.

Implement `multiple_of_power_of_5(value: u32, exponent: u32) -> bool`. Assert a
nonzero value, even for exponent zero. Keep a mutable remaining value and count
of removed factors. While that count is below the requested exponent, return
false if the remainder on division by five is nonzero; otherwise divide by five
and increment the count. Return true after removing all requested factors.
A nonzero u32 contains at most thirteen factors of five, so huge exponents return
promptly. This avoids overflowing `5^exponent` and preserves upstream's nonzero
domain without introducing a nonterminating zero-factor loop.

These predicates tell the converter when an interval endpoint is exact; they do
not choose the decimal result. The independent oracle uses Python integer powers
and remainder, not masks or repeated division. For exponent at least fourteen no
nonzero u32 is divisible by that power of five, so the oracle uses that bound
instead of constructing an impractically huge power. The 1,087 cases include
exact powers, nondivisible values, admitted zero, random values and u32.max as an
exponent. Two additional rejections check the zero and shift-width preconditions.

## Exact integer scale selection

Port the following three signatures and formulas from pinned `common.h`. Assert
each bound before multiplication. All products fit u32 on these domains; no
unsafe arithmetic or floating logarithm is needed.

- `pow5_bits(exponent: u32) -> u32`: exponent at most 3528; compute
  `((exponent * 1217359u32) >> 19u32) + 1u32`. This is the bit length of
  `5^exponent`, including result one at exponent zero.
- `log10_pow2(exponent: u32) -> u32`: exponent at most 1650; compute
  `(exponent * 78913u32) >> 18u32`, exactly `floor(log10(2^exponent))`.
- `log10_pow5(exponent: u32) -> u32`: exponent at most 2620; compute
  `(exponent * 732923u32) >> 20u32`, exactly `floor(log10(5^exponent))`.

These are bounded approximations, not general logarithm functions. Retain the
upstream shared bounds even though binary32 uses a smaller subset; never extend
them simply because one more multiplication fits. The grader exhausts all 7,801
admitted exponents using Python exact powers and bit length or decimal digit count
minus one. Its oracle does not use the approximation constants. The first input
beyond each domain must produce the intended assertion diagnostic.

## Immutable binary32 scaling tables

Ryu supplies 55 inverse factors and 47 power factors. Keep them as private
module-level `const` arrays of `u64` in `src/f32_tables.ly`, in package `std.ryu`.
They are static data, not a lazily initialized object or an array allocated at
startup. Preserve the upstream copyright, pinned revision, and Apache license.

For exponent `i`, let `P = 5^i` and `B = bit_length(P)`. The inverse factor is
`floor(2^(B - 1 + 59) / P) + 1`. This is **floor plus one**, not ceiling: at
`i = 0`, exact division still receives the additional one. The power factor is
`P >> (B - 61)` when `B >= 61`, otherwise `P << (61 - B)`. Every stored factor
is positive and below `2^61`, satisfying the arithmetic helper's factor bound.

The import tool accepts the separately supplied pinned upstream header. It checks
its SHA-256, parses the two named arrays, verifies their counts and every value
against these exact-integer formulas, then emits the literal Lyric declarations.
From the library root, regeneration is:

```sh
python3 tools/import_f32_tables.py "$RYU_UPSTREAM/ryu/f2s_full_table.h" \
    "$RYU_SOURCE/f32_tables.ly"
```

`RYU_UPSTREAM` must name a checkout of the pinned upstream revision. This command
writes the generated table file; it does not fetch upstream or install anything.
A reconstruction may use the public pinned upstream data, but must not read an
existing target Lyric implementation.

Implement `mul_pow5_inv_div_pow2(m: u32, exponent: u32, shift: u32) -> u32`
and `mul_pow5_div_pow2(m: u32, exponent: u32, shift: u32) -> u32` in
`src/f32_scaling.ly`. Assert the respective exponent bound (55 or 47), acquire
`let factor = const ref table[exponent]`, then pass the scalar factor to
`mul_shift_32`. Ordinary value indexing could copy the whole table before
selection; explicit element borrowing selects static storage instead. Existing
multiply/shift preconditions and checked-result conversion remain in force.
The wrappers do not choose decimal exponents or prove conversion interval bounds.

The independent grader derives factors from Python exact powers, without reading
the candidate tables, and calls both real wrappers at every index with four
numerators (408 outputs). Out-of-range indices must produce the intended assertion
diagnostic. These output tests establish the accessed values, not allocation
counts; static-storage and borrowing guarantees come from the compiler contract.

## Independent arithmetic grading

`../graders/arithmetic.py` accepts a candidate **source directory**, an absolute
SDK executable, and an absolute compiler DLL. It copies that supplied directory
into a disposable project, imports it as a module, and calls the real helper.
There is no reference-source fallback. The Python oracle directly computes
`(m * factor) >> shift` using arbitrary-precision integers, rather than translating
the split-product implementation a second time.

The retained test `arithmetic.mul-shift-32` covers 400 valid boundary and seeded
random cases, plus five intended failures: numerator bound, factor bound, low
shift, high shift, and result overflow. Valid runs require compilation exit 0
with empty stdout/stderr, then execution exit 0, empty stderr, and byte-exact
ASCII decimal result lines. Invalid cases must compile successfully and execute
with exit 1, empty stdout, and the specified located diagnostic. A crash, timeout,
or unrelated diagnostic is not an expected rejection. Optional stack-frame lines
are accepted only in the compiler's explicit `  in "function"` form.

From the library root (`third_party/ryu` in the compiler checkout), supply a
compiler with the Chapter 28 prerequisite behavior and its adjacent standard
library. Native compilation also requires a working C compiler. This command
builds and executes disposable local programs, with no network or installation:

```sh
set -eu
: "${DOTNET:?Set an absolute dotnet executable}"
: "${LYRIC_DLL:?Set an absolute compiler DLL path}"
: "${RYU_SOURCE:?Set an absolute candidate source directory}"
python3 graders/arithmetic.py --dotnet "$DOTNET" \
    --compiler "$LYRIC_DLL" --candidate "$RYU_SOURCE"
python3 graders/arithmetic.py --dotnet "$DOTNET" \
    --compiler "$LYRIC_DLL" --candidate "$RYU_SOURCE" --soa
python3 graders/arithmetic.py --dotnet "$DOTNET" \
    --compiler "$LYRIC_DLL" --candidate "$RYU_SOURCE" --debug
python3 graders/arithmetic.py --dotnet "$DOTNET" \
    --compiler "$LYRIC_DLL" --candidate "$RYU_SOURCE" --soa --debug
```

The harness removes its disposable projects on success or failure. These commands
exercise the native driver's normal optimization, not a separate C optimization
matrix. Runtime layout/debug flags are distinct from the compiler's own build
configuration. The initial experiment uses a frozen Release compiler; this does
not claim a Debug-compiler run, numerical conversion correctness, shortestness,
benchmark success, or consumer API correctness.

## Current implementation and verification scope

The retained arithmetic grader now includes multiply/shift, 1,087 divisibility
cases, 7,801 exhaustive scale cases, 408 table-wrapper outputs, and twelve intended failures. All are required;
the command block above exercises the supplied candidate, not a reference copy.
Divisibility passed four runtime layouts in jobs 5668 and 5670. An earlier
grader-edit preflight failed and ran the unchanged tests in a non-fail-fast shell;
that old pass did not test divisibility. Subsequent edits use fail-fast sequencing.
The first scale probe rejected a standalone block statement in the generated
client before execution (5695); distinct loop variable names corrected the test
without changing the compiler or requirements. The final matrix (5696) passed all four runtime layouts. The scale mutation
control (5700) compiled and executed but failed the exact-output oracle; original
source hashes stayed unchanged. See PROVENANCE.md for evidence limits.

Table extension verification: all four layouts passed 408 additional table
outputs and twelve total intended rejections, retaining the prior arithmetic
cases. Regeneration matched byte-for-byte. These runs used the frozen Release
compiler and normal native-driver optimization, not a separate O0/O2 matrix.

## Take it for a Spin

For practical consumer use after completing the sequence, run the exact disposable
walkthrough in [Chapter 6](chapter-06.md#take-it-for-a-spin). At this intermediate
stage, use the candidate-driven commands above to exercise the real numerical
component; do not substitute an unfinished public renderer for a passing grader.
