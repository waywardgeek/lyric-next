# Chapter 5 — Round the original binary value to decimal precision

## TL;DR

Shortest conversion finds a small decimal inside a binary rounding interval. Fixed precision instead rounds the exact original value to a multiple of `10^-precision`. Never round a shortest string a second time: that can change the answer.

`fixed_f64(input: f64, precision: u32)` returns owned bytes with exactly `precision` digits after the point, omitting the point at zero precision. `fixed_f32` first widens exactly to binary64; exact widening preserves the value being rounded, unlike widening before shortest conversion. `fixed64_bits` accepts an IEEE binary64 encoding for bit-oriented callers and fixtures. Negative zero and negative values rounded to zero keep their sign. Specials remain `nan`, `inf`, or `-inf`, without fractional padding.

This chapter constructs fixed, scientific, and general precision. Chapter 6 reports their allocation and performance evidence separately from numerical correctness.

## Nine decimal digits at a time

Ryu's precision converter computes base-billion blocks from the binary significand. A factor has three u64 limbs, low first. `mul_shift_mod_billion` computes the exact contract:

`floor(m * factor / 2^shift) mod 10^9`, for shift 128 through 180 inclusive.

Multiply `m` by each factor limb using the preceding chapter's full-width multiplication. The lowest product's high word contributes to the next product. Add that word modulo 2^64 and carry on overflow. Add the next high word plus carry to the third product, again retaining its overflow. The resulting pair represents the product after dropping its lowest 128 bits. Shift the pair by `shift - 128`; handle distance zero separately to avoid an illegal machine-word-width shift.

Reduce the resulting unsigned 128-bit value `v` using the reciprocal `K = ceil(2^157 / 10^9)`. Its low word is 3560107088838733873 and its high word is 9903520314283042199. This adapts upstream's `uint128_mod1e9`/`umul256` method using our portable full-width multiplication; it needs no native precision-conversion backend.

The quotient is exactly `floor(v*K / 2^157)` over the **entire** unsigned 128-bit domain. To prove this, compute `K*10^9 - 2^157 = 8432128`, which is less than `2^29`. For `v < 2^128`, the positive approximation error is therefore strictly less than `1/10^9`. The fractional part of `v/10^9` is a multiple of `1/10^9`, so the approximation cannot cross the next integer. This proof preserves the helper's full-factor contract rather than assuming float-only significands.

We do not need the entire 256-bit product. Compute three full-width products: low×K.low, low×K.high, and high×K.low. Sum the first product's high word and the other two low words to form column one, retaining a carry from **each** addition. Form column two from high×K.high's low word, the other two high words, and those carries, using deliberate wrapping arithmetic. Quotient bits 0–31 are column-two bits 29–60. Mask before casting, then subtract the low-word quotient times one billion from the input's low word modulo 2^32. The true remainder is below one billion, so those low bits are the complete answer.

The earlier four-step base-2^32 remainder reduction remains a useful conceptual baseline, but measured precision formatting exposed its dependent arithmetic cost. The grader uses an independent Python integer oracle, extreme and random factors, and constructed shifted products immediately around billion-multiples—including near the largest reachable values. Safe invalid shifts still fail; unsafe tests execute only valid shifts.

The independent arithmetic grader calculates the full product with Python integers. Its 11,236 cases cover all 53 shift distances, all-ones carry cases, zeros, mixed limbs, deterministic random factors, and the constructed quotient boundaries above. In safe mode, both outside-domain shifts must produce located LYR010 assertion failures, exit one and empty stdout. Unsafe runs execute the valid cases only: erased assertions do not make an out-of-domain shift valid.

## Precision tables are modular factors

`tools/import_precision_tables.py` accepts only the pinned `d2fixed_full_table.h` SHA-256 `c505f1f21f5e4658196afd23df50f1ec4d048144095f73d92454705240a14547`. It validates dimensions, offsets, limb widths, and every row with independent integer formulas before writing static Lyric arrays. Attribution and the pinned upstream revision stay in the generated file.

Let `M = 10^9 * 2^136`. For integer exponent group `g` and decimal block `b`, the factor is:

`(floor(2^(16*g + 120) / 10^(9*b)) + 1) mod M`.

For a fractional group `g`, the metadata supplies its first block index. At actual block index `b`, its factor is:

`floor(10^(9*(b+1)) * 2^(120-16*g)) mod M`.

A negative binary exponent in that formula means exact integer right shift after constructing the power of ten. These are not the ordinary power tables from shortest conversion. All 1,224 integer and 3,133 fractional rows match these formulas. Metadata controls which block a row represents; preserve it rather than independently reindexing rows.

Borrow offset scalars and the selected tuple through explicit `const ref` aliases. The copied tuple limbs are scalar values passed into arithmetic. Do not read the whole array by value. Static storage needs no runtime table initialization or shutdown.

## Emit fixed blocks

Decode the original encoding into an integer significand and binary exponent. For normals restore the hidden bit; subnormals use their fraction directly and exponent -1074. Handle specials first.

The integer path selects an exponent group, reads its block offset, and walks blocks from most significant to least significant. Suppress leading all-zero blocks. Emit the first nonzero block with its natural digit count; emit later blocks as exactly nine digits, including leading zeros. If no integer block is nonzero, emit one zero.

Implement `append_decimal_block` for a block that fits its requested width (at most nine digits). A zero width appends nothing. Otherwise save the old length, resize once for the whole suffix, and fill that suffix backwards using remainder and division by the constant ten. Continue for the full width even after the remaining value is zero, preserving leading zeroes. Do not select an element address until after resizing. This replaces repeated pushes and division by changing powers of ten without altering the block order.

Emit a point only when precision is nonzero. For fractional output select the group from the negative binary exponent. Its minimum-block metadata lets you emit known leading zero blocks without accessing nonexistent rows. Stop at the next offset; remaining decimal places beyond the table's exact expansion are zeros. The last block may supply fewer than nine visible digits. Divide off its unwanted digits, retaining the first discarded digit.

At a discarded digit greater than five, round upward. Below five, retain the digits. At five, determine whether the binary significand has enough factors of two for an exact half-way value at this decimal position. If exact, increase only when the last retained digit is odd. Otherwise increase. Compute the required exponent using i64 so the full u32 precision cannot overflow signed arithmetic.

## Carry, storage, and size

`round_decimal_bytes` walks backward through the already-emitted bytes, skipping the decimal point. Change trailing nines to zeros until a digit can increase. If the carry crosses the first digit, append one byte, shift existing bytes right, and insert a leading one after any minus sign.

End interior borrows before growing the array. Copy each source byte into a scalar before assigning its destination during the shift. The output descriptor is borrowed by helpers, but its backing is not held across a `push`. Each returned array is an ordinary owned value.

Use u64 for output positions and widen u32 precision before adding reserved capacity. The implementation reserves precision plus 312 bytes for the maximum integer part, sign, point, and carry. It does not impose a hidden small precision limit. Huge requests still require huge resources and can fail under the safe language's fatal allocation policy (unsafe mode does not promise those diagnostics); no claim of practical u32.max output or recoverable OOM is made.

## Scientific precision: stop after significant digits

`scientific_f64(value, precision)` and its exactly widening f32 counterpart emit one leading digit, exactly `precision` fractional digits, and a lowercase exponent with explicit sign and at least two digits. `scientific64_bits` is the encoding entry point. Zero has exponent zero and preserves its sign; specials use the same spelling as shortest and fixed conversion.

Use the same exact decimal-block factors, but suppress leading zero blocks on either side of the point. The first nonzero integer block of width `w` at block position `b` establishes decimal exponent `9*b+w-1`. The first nonzero fractional block establishes `-9*(b+1)+w-1`. Once started, every following block contributes exactly nine digits.

Collect only enough blocks for `precision+1` significant digits and one guard digit. Those counts are u64, with precision widened before addition. If the finite exact expansion ends first, stop table access and pad output with zeros. Track the number of collected digits locally as each known-width block is appended. This is the number of significant digits available for rounding, distinct from the later output length. Historically, the Chapter 23 compiler copied local arrays for `len`, and these counters avoided repeated copies; that observation is not a claim about the current compiler's borrowing semantics. Retain the allocation grader and balanced-cleanup controls as behavior checks.

The temporary digit buffer reserves 1,400 bytes, enough for the exact binary64 expansion; it does not reserve billions of temporary digits merely because the requested precision is large. Final output still necessarily scales with requested precision.

The first discarded digit controls rounding. At five, let `k = precision+1-decimalExponent`. An exact half requires the significand to contain the necessary factors of two from `-binaryExponent-k`; when `k` is negative, it must also contain `-k` factors of five. Test those divisibilities on the original significand. A discarded five alone does not prove a tie. This is the key difference from rounding an already-produced shortest string.

Truncate the owned digit array only after copying its guard digit into a scalar. Reuse the backward carry helper without a sign or point in this temporary array. A carry can produce one extra leading digit; remove its final zero and increment the decimal exponent. Construct the final signed scientific spelling only after this adjustment, reusing the rounded digit owner rather than copying into a second array. Compute the mantissa length from the sign width, significant-digit count, and optional point. Resize before selecting element addresses. Move retained digits from right to left: digit zero goes after the sign; later digits go after the sign and point. Read each digit into a scalar before writing its destination. Backward traversal preserves unread digits when ranges overlap. Then write the sign and point, fill any missing trailing significant digits with zeroes, append the exponent, and return this same owner. Precision zero needs no point; a positive value with precision zero requires no shift. The rounding and exponent adjustment are unchanged.

## General notation changes spelling, not the rounded number

`general_f64(value, precision)` and `general_f32` require precision at least one. The encoding entry is `general64_bits`. Round once through scientific precision with `precision-1` fractional digits. Then read that internal, specified byte representation, removing insignificant trailing zeros and a now-unused point. No second numerical conversion or rounding occurs.

Choose scientific form when the **rounded** exponent is below -4 or at least precision. Otherwise place the decimal point in fixed notation and supply necessary leading or trailing zeros. Retain one zero digit and its sign. Selection after rounding matters when a carry crosses a power of ten. Width, external sign options, alignment, padding, and compiler interpolation integration are separate consumer policy, outside this port.

## Pinned upstream precision regressions

`tools/import_precision_vectors.py` checks the pinned test-file hash, imports both complete arrays (`all_powers_of_ten` and `all_binary_exponents`) and direct assertions, and records source lines and original literals. Decimal literals are rounded from exact rationals to binary64; bit-constructor expressions assemble their exact fields. Concatenated C string literals are joined. Unrecognized records or expressions refuse the import, rather than disappearing silently.

There are 5,491 assertions, not 36,000: the earlier rough estimate counted source lines. The only expected-text normalization is upstream NaN/Infinity spelling to this library's documented lowercase specials. Every imported expected value is independently cross-checked against the rational fixed or scientific oracle before candidate execution. `precision_vectors.py` executes all records through one loop over static input rows; it does not compile upstream conversion code into the candidate.

## Independent oracle and exercises

General notation requires `precision >= 1`. Precision zero is a programmer-precondition
failure, not a default-precision request or recoverable `Status`. This applies to
`general64_bits`, `general_f64`, and `general_f32`, including zero and special inputs.
The retained refusal case calls `general64_bits(0, 0)`: compilation must succeed
silently; execution must exit 1 with empty stdout and a located `LYR010: assertion failed`
diagnostic on stderr. Only ordinary stack-frame continuation lines may follow;
an arbitrary crash is not the expected rejection. Fixed and scientific precision
zero remain valid.


Implement the arithmetic helper first, then the verified table import and fixed renderer. Run all graders below in all four runtime layouts, alongside all earlier retained graders. Supply absolute compiler/runtime paths and a candidate source directory; the compatible compiler requires its adjacent stdlib.

```sh
: "${DOTNET:?Set DOTNET to the absolute dotnet executable}"
: "${COMPILER:?Set COMPILER to the absolute compatible Lyric.dll}"
: "${CANDIDATE:?Set CANDIDATE to the candidate Ryu src directory}"
for grader in precision_arithmetic fixed_text scientific_text general_text precision_vectors; do
    python3 "third_party/ryu/graders/$grader.py" --candidate "$CANDIDATE" --dotnet "$DOTNET" --compiler "$COMPILER"
    python3 "third_party/ryu/graders/$grader.py" --candidate "$CANDIDATE" --dotnet "$DOTNET" --compiler "$COMPILER" --soa
    python3 "third_party/ryu/graders/$grader.py" --candidate "$CANDIDATE" --dotnet "$DOTNET" --compiler "$COMPILER" --debug
    python3 "third_party/ryu/graders/$grader.py" --candidate "$CANDIDATE" --dotnet "$DOTNET" --compiler "$COMPILER" --soa --debug
done
```

The fixed oracle reconstructs the exact rational binary value, multiplies by `10^precision`, divides integers, and applies nearest-even rounding from quotient and remainder. It does not use Ryu factors, block traversal, shortest output, or host float formatting. It compares exact output bytes with successful exit and empty stderr.

Current evidence: 2,210 fixed-format cases and two direct float API calls pass in all four layouts with the frozen Release compiler. Precision cases include 0, block boundaries, 324, 1,074, and 1,080 places; subnormal extremes, maximum finite values, midpoint/carry neighborhoods, signs, specials, and deterministic random inputs are included. This is not exhaustive coverage or performance evidence. Scientific and general suites also passed 2,210 exact cases and two float calls in all four layouts; general additionally checks the intended precision-zero rejection. All 5,491 upstream assertions passed candidate execution in all four layouts. Executing fixed and scientific rounding mutations were rejected by the exact oracles. Chapter 6 supplies allocation measurements and the practical walkthrough; reviews and reconstruction are recorded separately.

## Take it for a Spin

For practical consumer use after completing the sequence, run the exact disposable
walkthrough in [Chapter 6](chapter-06.md#take-it-for-a-spin). At this intermediate
stage, use the candidate-driven commands above to exercise the real numerical
component; do not substitute an unfinished public renderer for a passing grader.
