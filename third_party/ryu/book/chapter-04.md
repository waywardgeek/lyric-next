# Chapter 4 — From a shortest decimal to owned bytes

## TL;DR

The numerical core returns a positive finite significand and decimal exponent. This chapter adds `shortest_f32(input: f32) -> [u8]` and `shortest_f64(input: f64) -> [u8]`. Both return independent owned bytes. They do no I/O, preserve negative zero, use `inf`/`-inf`, and render every NaN as `nan` without preserving its sign or payload.

Explicit encoding entry points `shortest32_bits(u32)` and `shortest64_bits(u64)` interpret IEEE encodings, not integer numeric values. They make all categories testable without a reverse-bit language intrinsic. The ordinary float entry points extract bits at the original width and call these same implementations.

## Classification before conversion

Split the encoding into sign, exponent field, and fraction. An all-ones exponent is infinity when the fraction is zero, otherwise NaN. A zero exponent and fraction is zero; inspect its sign before returning `0` or `-0`. Only finite nonzero magnitudes reach the numerical shortest core. This preserves its preconditions instead of extending interval construction with fake zero or special intervals.

For binary32, widen the *decimal integer result* to u64 for shared rendering. Do not widen the original float before selecting its decimal: that would solve the binary64 round-trip problem instead of the binary32 problem.

## Choose notation before allocating

Count decimal digits by repeatedly dividing the significand by ten. Simultaneously retain the highest power of ten so digits can later be emitted from left to right without a reverse buffer. With `count` digits and decimal exponent `exponent`, the decimal-point position is `count + exponent`.

A fixed spelling has three cases:

- Point at or before the first digit: `0.`, leading zeros, then the digits.
- Point inside the digits: insert one decimal point.
- Point at or beyond their end: digits followed by zeros; omit a redundant decimal point.

Scientific spelling emits the first digit, a decimal point only if more digits follow, the remaining digits, and an exponent equal to point position minus one. Use lowercase `e`, an explicit exponent sign, and at least two exponent digits. Binary64 needs at most three exponent digits.

Compute both complete lengths first. Choose scientific only when strictly shorter; fixed wins equal-length ties. The sign is common to both, so it does not affect the comparison. Reserve the chosen length once, then emit just that spelling. This avoids constructing hundreds of fixed zeros only to discard them in favor of a short scientific result. It is a source-level buffer strategy, not a one-allocation promise: Chapter 6 records additional measured value-copy allocations and timings.

Read the digit as quotient by the current power of ten, retain the remainder, then divide the power by ten. The final iteration may leave divisor zero, but the loop ends before another division. Append exponent digits with integer arithmetic. Assert the resulting length equals the predicted length.

`src/shortest_text.ly` uses named typed ASCII constants. A first probe with a byte literal directly in `push` failed with LYC306 in the frozen compiler. Typed u8 constants compile and preserve the exact same output; no compiler modification or native formatting fallback was used. This is a recorded support limitation, not a claim that all byte-literal contexts fail.

## Independent grading

`graders/shortest_text.py` obtains numerical pairs from the independent rational midpoint oracles in the preceding chapters. It constructs both complete Python spellings and compares their lengths directly, rather than repeating the renderer's length formulas. Exact stdout must match, with empty stderr and exit zero; compilation must also succeed silently.

The cases cover both signs, every exponent band, boundary fractions, deterministic random encodings, and imported upstream inputs. Signed zeros, infinities, and NaN encodings exercise classification; three direct float calls exercise the public wrappers. Upstream's original text uses a different notation policy, so this grader uses its binary inputs with this chapter's stated notation policy rather than silently requiring uppercase scientific output.

From the repository root, supply the candidate source directory and its compatible compiler with adjacent stdlib:

```sh
: "${DOTNET:?Set DOTNET to the absolute dotnet executable}"
: "${COMPILER:?Set COMPILER to the absolute compatible lyric.dll}"
: "${CANDIDATE:?Set CANDIDATE to the candidate Ryu src directory}"
python3 third_party/ryu/graders/shortest_text.py --candidate "$CANDIDATE" --dotnet "$DOTNET" --compiler "$COMPILER"
python3 third_party/ryu/graders/shortest_text.py --candidate "$CANDIDATE" --dotnet "$DOTNET" --compiler "$COMPILER" --soa
python3 third_party/ryu/graders/shortest_text.py --candidate "$CANDIDATE" --dotnet "$DOTNET" --compiler "$COMPILER" --debug
python3 third_party/ryu/graders/shortest_text.py --candidate "$CANDIDATE" --dotnet "$DOTNET" --compiler "$COMPILER" --soa --debug
```

Retain the preceding arithmetic, interval, scaling, and shortest-number graders too. Passing text checks alone does not replace their numerical obligations.

## Current evidence and remaining work

The frozen Release compiler passed 10,690 exact encoding renderings and three float API calls in all four runtime layouts. This is not exhaustive encoding coverage, an O0/O2 compiler matrix, performance evidence, or human acceptance. The first byte-literal compilation failure is preserved as a development result. Chapter 6 supplies the practical walkthrough, allocation observations, and timing evidence. The numerical chapters retain demonstrated rounding-defect sensitivity; final review and reconstruction remain separate.

Precision formatting is a different numerical operation: round the original binary value to requested decimal places or significant digits. Do not feed this shortest string into a second rounding step. The next chapter develops its arithmetic and tables separately.

## Take it for a Spin

For practical consumer use after completing the sequence, run the exact disposable
walkthrough in [Chapter 6](chapter-06.md#take-it-for-a-spin). At this intermediate
stage, use the candidate-driven commands above to exercise the real numerical
component; do not substitute an unfinished public renderer for a passing grader.
