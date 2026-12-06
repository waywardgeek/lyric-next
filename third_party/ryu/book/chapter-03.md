# Chapter 3 — Binary64 foundations and shortest conversion

```text
WideProduct (value)
  low, high: u64

Decimal64Interval (value)
  lower, central, upper: u64
  decimal_exponent: i32
  accepts_endpoints: bool
  lower_trailing_zeros, central_trailing_zeros: bool
  last_removed_digit: u32

Decimal64 (value)
  significand: u64
  exponent: i32
```

`WideProduct` is one mathematical integer represented by two limbs.
`Decimal64Interval` holds decimal bounds and rounding state; its saved digit needs
only `u32`, although its endpoints require `u64`. `Decimal64` is the final positive
significand/exponent pair. Declare these public-field records in Common. They are
value-like and scalar-only, with no stored relationships to each other or to tables.
Static table rows are borrowed only during an operation; no borrow escapes in a
result record.

`WideProduct` is a value-like pair of `u64` fields, `low` and `high`, representing `low + high × 2^64`. It has no identity, parent links, allocation, or destruction obligations. Its fields are ordinary copied numbers. No new model relationship diagram is needed.

## TL;DR

Binary64 needs wider intermediate products than Lyric's largest scalar integer. Use the exact full-width multiplication builtin, check its results against Python's arbitrary-precision multiplication, and only then use them to scale binary64 rounding intervals. Wide multiplication, tables, and finite nonzero binary64 shortest conversion are independently sampled numerically here. Consumer rendering is taught in Chapter 4 and measured separately in Chapter 6.

## Multiply without an imaginary u128

The public library operation `multiply_wide(left: u64, right: u64) -> WideProduct` accepts the entire unsigned input domain. Implement it with the Chapter 27 builtin `mul_wide_u64(left, right)`, which returns `(low, high)` in that order. Destructure the tuple and return `WideProduct { low: low, high: high }`. The mathematical product is `low + high × 2^64`. Arguments are evaluated exactly once in source order; the operation allocates nothing, cannot overflow, and has the same result in safe and unsafe execution. No public `u128` type or Ryu-specific backend hook is needed.

The compiler selects native unsigned wide multiplication where supported. Its portable fallback follows Ryu's `umul128`; understand the following derivation without forcing the library to use the slower fallback on every target. Split each operand into low and high 32-bit limbs, widened to `u64` before multiplication. Four partial products suffice because `(2^32 - 1)^2 < 2^64`.

Let `bottom` be low-times-low, `cross_left` high-times-low, `cross_right` low-times-high, and `top` high-times-high. Assemble them in readable stages:

1. Add `bottom >> 32` to `cross_left`, obtaining `middle_first`.
2. Add the low 32 bits of `middle_first` to `cross_right`, obtaining `middle_second`.
3. The high result is `top + (middle_first >> 32) + (middle_second >> 32)`.
4. The low result combines the low 32 bits of `middle_second` shifted left 32 with the low 32 bits of `bottom`.

Each cross product plus a 32-bit carry fits in `u64`: the largest partial product is `2^64 - 2^33 + 1`, leaving more than enough room. The final high sum is the high half of a product strictly below `2^128`, so it also fits. Keep these operations checked. Use `!as u32` only where the algorithm intentionally extracts a low limb; widen that limb again before shifting it into place. Ordinary `as u32` would incorrectly reject valid products with high bits.

Keep the library helper's full input domain and callers' scaling bounds unchanged. See `PROVENANCE.md` for attribution and the Chapter 27 prerequisite.

## Distinguish truncating shifts from fitting results

`shift_wide_low(product, distance)` accepts distances 1 through 63 and returns the low 64 bits of the mathematically shifted pair. It combines `high << (64 - distance)` with `low >> distance`. Zero and 64 are deliberately excluded so neither expression shifts a word by its width. This helper does **not** promise the entire shifted pair fits in a scalar.

`mul_shift_64(m, factor_low, factor_high, shift)` has the stronger contract:

```
floor(m × (factor_low + factor_high × 2^64) / 2^shift)
```

The numerator must be below `2^55`, the shift must be 65 through 127, and the result must fit `u64`. All three obligations are checked. Compute two wide products, one for each factor limb. The first product's lowest limb can be discarded: a shift greater than 64 will discard it anyway, and it cannot carry upward in a floor operation. Add the first product's high limb to the second product's low limb using intentional modular `!+`. A sum smaller than the added high limb signals carry; increment the highest limb using ordinary checked addition.

The highest limb remains bounded because the numerator has at most 55 bits. Before joining the remaining two limbs, assert that shifting the highest limb right by `shift - 64` yields zero. That is the fitting-result condition. Without it, a wrong table factor or shift could silently lose high bits while producing a plausible decimal.

We use the straightforward two-product formulation first. Ryu also has optimized formulations that share work between interval endpoints. Adopt an optimization only with its bounds, numerical checks, and measurements; fewer multiplications alone is not a measured performance result.

## Independent grading

`graders/wide_arithmetic.py` takes an explicitly supplied candidate source directory. It copies that directory into a disposable project and invokes the supplied compiler with its adjacent standard library. It does not load this chapter's reference source implicitly.

The oracle multiplies Python integers directly, not four limbs. It compares both result limbs for 1,100 boundary and deterministic random input pairs, and all 63 shift distances for each product: 69,300 shifted results. Another 746 deterministic full-factor cases have fitting mathematical scaled products and are checked using full Python multiplication before division by powers of two. These are sampled products, not exhaustive coverage of 128-bit input combinations.

Eight negative cases require the intended located `LYR010: assertion failed`, exit code 1, empty stdout, and only the documented stack-frame continuation lines: zero/full-word pair shifts, oversized numerator, both excluded combined-shift bounds, a non-fitting result, and both table index bounds. A crash or unrelated diagnostic is not a pass. Every successful compile must be silent; every successful execution must match the expected stdout exactly with empty stderr.

From the library root, set absolute toolchain paths and supply your candidate:

```sh
: "${DOTNET:?Set an absolute dotnet executable}"
: "${COMPILER:?Set an absolute lyric.dll with adjacent stdlib}"
: "${CANDIDATE:?Set the candidate source directory}"
python3 graders/wide_arithmetic.py --candidate "$CANDIDATE" --dotnet "$DOTNET" --compiler "$COMPILER"
python3 graders/wide_arithmetic.py --candidate "$CANDIDATE" --dotnet "$DOTNET" --compiler "$COMPILER" --soa
python3 graders/wide_arithmetic.py --candidate "$CANDIDATE" --dotnet "$DOTNET" --compiler "$COMPILER" --debug
python3 graders/wide_arithmetic.py --candidate "$CANDIDATE" --dotnet "$DOTNET" --compiler "$COMPILER" --soa --debug
```

These behavioral checks are retained. Earlier chapters' retained checks remain required. Chapter 6 supplies the consumer walkthrough and measured benchmarks. Final review and reconstruction are separate from these author-run numerical checks.

## Adopt the binary64 factors reproducibly

The pinned `d2s_full_table.h` contains 342 inverse factors and 326 ordinary factors. Each is a pair of 64-bit limbs in low-then-high order. Keep these as private static `[(u64, u64)]` constants. A lookup should borrow a selected tuple with `const ref`, then read its scalar limbs. Do not read the array as a value merely to select one entry.

For index `i`, let `p = 5^i` and `b = bit_length(p)`. The inverse factor is `floor(2^(b - 1 + 125) / p) + 1`; the ordinary factor is `p` shifted right by `b - 125` when nonnegative, or shifted left by its negation otherwise. As in binary32, floor-plus-one is intentional even at exact division. These rounding choices belong to the algorithm, not formatting policy.

`tools/import_f64_tables.py` requires the exact pinned input hash and verifies every reconstructed integer before writing the generated Lyric file. It performs no download. With a separately supplied pinned header, from this library's root:

```sh
: "${CANDIDATE:?Set the candidate source directory}"
: "${RYU_UPSTREAM:?Set the pinned upstream checkout root}"
python3 tools/import_f64_tables.py "$RYU_UPSTREAM/ryu/d2s_full_table.h" "$CANDIDATE/f64_tables.ly"
```

The author verified all 668 factors against those formulas. Runtime grading additionally invokes the real wrappers for every table index with four numerators, including zero and the greatest admitted numerator, using independent full-integer expected results. Index 342 for inverse factors and index 326 for ordinary factors must assert rather than access storage. Import success alone does not prove the compiler's static tuple access, limb order, or wrapper selection; those are separate execution obligations.

## Build the binary64 decimal interval

The independently callable numerical interface is:

```lyric
pub func multiple_of_power_of_5_64(input: u64, exponent: u32) -> bool;
pub func multiple_of_power_of_2_64(input: u64, exponent: u32) -> bool;
pub func decimal64_interval(mantissa: u64, exponent_field: u32) -> Decimal64Interval;
pub func shortest64(mantissa: u64, exponent_field: u32) -> Decimal64;
```

The power-of-five predicate requires nonzero input and accepts any `u32` exponent;
repeated division stops on nondivisibility, so an enormous exponent does not cause
an enormous loop. The power-of-two predicate accepts zero and requires `exponent < 64`
before constructing its mask. The interval and shortest entry points accept the
unsigned fraction and biased exponent fields, not a signed float or complete encoding:
require `mantissa < 2^52`, `exponent_field < 2047`, and at least one field nonzero.
`decimal64_interval` returns scaled bounds and rounding flags; `shortest64` removes
digits and returns the minimal numerical decimal pair. These are copied scalar
values, not owned byte arrays. Invalid preconditions assert with the ordinary
located `LYR010` runtime diagnostic. Zero and special values belong to the later
rendering API, not these finite-nonzero helpers.


`Decimal64Interval` is value-like state: three unsigned bounds, a decimal exponent, endpoint permission, lower/central trailing-zero flags, and a saved digit. It owns no buffers or identities. `Decimal64` is the final numerical pair, with a `u64` significand and signed decimal exponent. Neither is rendered text.

Accept a fraction field below `2^52` and exponent field below 2047, excluding their simultaneous zero. Restore the hidden leading bit for normal values. Four times the significand is the central interval numerator; the upper numerator is two greater. The lower numerator is two less except at normal powers of two above the smallest normal value, where it is one less. The shared binary exponent is -1076 for subnormals and `exponent_field - 1077` for normals. Endpoint inclusion follows even significand parity, just as in binary32. These numerators remain below `2^55`, matching our multiply/shift contract.

Binary64 scaling is not a width-only edit of Chapter 2. For nonnegative binary exponent `e2`, use `q = log10_pow2(e2)`, subtracting one if `e2 > 3`. Select inverse table index q and shift by `q - e2 + 125 + pow5_bits(q) - 1`. For negative `e2`, let `magnitude = -e2`, choose `q = log10_pow5(magnitude)`, subtracting one if magnitude exceeds one. Select ordinary table index `magnitude - q`; shift by `q - (pow5_bits(index) - 125)`. The decimal exponent is q in the first branch and `q + e2` in the second. Scale all three bounds separately first; shared multiplication is an optional later optimization.

Preserve the upstream guarded exactness rules. In the inverse branch, only q through 21 needs the power-of-five checks. If the central numerator is divisible by five, determine its trailing-zero state; otherwise test the lower boundary when endpoints are accepted, or adjust the upper boundary when its exactness excludes it. In the ordinary-power branch, q through one is a special exact case; otherwise, when q is below 63, the central numerator's divisibility by `2^q` determines its trailing-zero state. Note the q: binary32 uses a different exponent in its analogous check. The flags are algorithm state under these guards, not a general-purpose exactness query.

The 64-bit power-of-five helper divides repeatedly rather than implementing upstream modular-inverse tricks. A nonzero u64 has at most 27 factors of five, so even an enormous requested exponent cannot create an enormous loop. Zero is explicitly rejected. The power-of-two helper accepts zero but checks exponent below 64 before constructing its mask. Keep these distinct contracts visible.

## Remove digits and retain the rounding reason

Use the Chapter 2 single-digit algorithm at u64 width: remove a digit only while the decimal interval still admits a candidate, preserve lower-bound eligibility and central exactness, and round the final candidate nearest with even ties. The final numerical result represents `significand × 10^exponent`. Sign, zero, NaN, infinity, notation, and allocation belong to the later consumer layer.

This port deliberately does not yet use upstream's two-digit shortcut or shared-endpoint multiplication. Those are potential performance improvements, not prerequisites for shortestness. Benchmark a correct baseline before deciding which generated operations are expensive.

## Check shortestness independently

`graders/f64_shortest.py` uses exact Python rational values of adjacent binary64 encodings. It searches increasing digit counts from one through seventeen, checking endpoint inclusion, nearest distance, and even ties. It never calls native Ryu to obtain expected answers. A round-trip test alone would not detect a longer-than-necessary answer.

The first matrix passed 18,375 boundary and deterministic random encodings in each of four layouts against the frozen Release compiler. The retained binary32 suite also passed after the binary64 additions. These samples are not exhaustive over all binary64 values and establish no performance claim.

The pinned upstream `tests/d2s_test.cc` contributes 132 assertions through `tools/import_f64_vectors.py`; 127 are finite/nonzero numerical cases and five await rendering checks. Exact rational conversion rounds each decimal operand before evaluating upstream literal sums, then rounds the sum. Raw bit and field-assembly cases preserve upstream OR semantics. Every finite expected text is independently cross-checked against the rational oracle before it becomes a candidate expectation. Do not silently classify untested special rendering as passed.

From the library root, with the same variables as the arithmetic commands:

```sh
python3 graders/f64_shortest.py --candidate "$CANDIDATE" --dotnet "$DOTNET" --compiler "$COMPILER"
python3 graders/f64_shortest.py --candidate "$CANDIDATE" --dotnet "$DOTNET" --compiler "$COMPILER" --soa
python3 graders/f64_shortest.py --candidate "$CANDIDATE" --dotnet "$DOTNET" --compiler "$COMPILER" --debug
python3 graders/f64_shortest.py --candidate "$CANDIDATE" --dotnet "$DOTNET" --compiler "$COMPILER" --soa --debug
```

These numerical checks are retained. The upstream-inclusive matrix completed with 18,465 distinct encodings in each of four layouts. All 127 finite upstream assertions were first cross-checked by the rational oracle; repeated encodings explain why the case-count increase differs from the assertion count. An executing disposable rounding-threshold defect was rejected, with original source hashes unchanged. The first sensitivity wrapper incorrectly expected a diagnostic phrase the grader does not emit; its corrected run verified the actual input/output mismatch. No special rendering, exhaustive coverage, or speed claim follows.

## Take it for a Spin

For practical consumer use after completing the sequence, run the exact disposable
walkthrough in [Chapter 6](chapter-06.md#take-it-for-a-spin). At this intermediate
stage, use the candidate-driven commands above to exercise the real numerical
component; do not substitute an unfinished public renderer for a passing grader.
