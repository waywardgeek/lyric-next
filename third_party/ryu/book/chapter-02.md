# Chapter 2 — Binary32 intervals and shortest conversion

```text
Binary32Interval (value)
  lower, central, upper: u32
  binary_exponent: i32
  accepts_endpoints: bool

Decimal32Interval (value)
  lower, central, upper: u32
  decimal_exponent: i32
  accepts_endpoints: bool
  lower_trailing_zeros, central_trailing_zeros: bool
  last_removed_digit: u32

Decimal32 (value)
  significand: u32
  exponent: i32
```

`Binary32Interval` records exact midpoint numerators with one binary scale.
`Decimal32Interval` records scaled bounds and the state needed to round after
removing digits; a false trailing-zero flag is not a universal inexactness claim.
`Decimal32` is the resulting positive decimal pair. All are scalar-only value-like
records declared in Common, with public fields for independent inspection. No
record owns or retains another; these are separate algorithm stages, not stored
parent/child relationships. There is no destructor or reference-tracking scheme.

## The value we remember

`Binary32Interval` is a value-like record of five scalar facts: lower, central,
and upper integer numerators; their shared binary exponent; and whether the
endpoints are included. Every numerator multiplies `2^binary_exponent`. It owns
no resources, stores no borrowed references, and needs no relationship diagram.
This is a numerical intermediate, not a finalized consumer API.

## TL;DR

A shortest decimal must lie in the interval of real numbers that round to the
original binary32 value. Construct that exact interval before selecting decimal
digits. The implemented increment handles finite, nonzero magnitudes only.
Decimal scaling and shortest digit removal are now implemented. Sign, zero,
infinity, NaN and text rendering remain outside this numerical increment.

## Construct the binary interval

Accept separate unsigned mantissa and exponent encoding fields. Assert that the
mantissa fits23 bits, the exponent is below255, and they are not both zero.
Assertions make this internal contract explicit; ordinary application conversion
will classify special encodings before entering this helper.

For a subnormal, the integer significand is the mantissa and its value is
`significand * 2^-149`. For a normal, restore the implicit leading bit and use
`significand * 2^(exponent_field-150)`. Subtract two more from the exponent and
multiply the central numerator by four. Those extra low bits let us describe
halfway boundaries with integers, without floating arithmetic or rounding-mode
dependence. The central and upper numerators are `4*significand` and
`4*significand+2`.

The lower numerator is usually `4*significand-2`. At a normal power of two above
the smallest normal, the preceding binade has half the spacing, so its midpoint
is closer: use `4*significand-1`. Test that case with zero mantissa and exponent
field greater than one. The smallest normal is different: its subnormal
predecessor has the same spacing, so keep the two-unit gap.

Even significands include the halfway endpoints; odd significands exclude them.
This is round-to-nearest, ties-to-even, not a choice made later by text rendering.
All numerators are positive and below2^26, so checked u32 arithmetic suffices.
The exponent is signed i32. Return an ordinary inline record, not an allocated
object or native pointer bag.

## Scale without floating arithmetic

`Decimal32Interval` is another value-like record: three scaled integer bounds,
a decimal exponent, endpoint inclusion, two trailing-zero flags and one saved
digit. These scalars are the state required for digit removal; they are not a
second authoritative store of the original float. Construct the record once
from the binary interval and consume it locally.

When the binary exponent is nonnegative, choose `q=floor(log10(2^e2))` and scale
by the inverse power-of-five table. Combine the binary power with the table's
fixed-point scale to obtain the right shift. The decimal exponent is q. When
e2 is negative, choose `q=floor(log10(5^-e2))`, table index `-e2-q`, and decimal
exponent `q+e2`. Use Chapter1's exact bounded integer log helpers, not host logs.
The table factors and shifts implement floor division without constructing a
large power at runtime. The Python grader does construct exact rational powers;
it therefore checks the result through a different calculation.

Before endpoint adjustment, test whether the next decimal quotients already
collapse: `(upper-1)/10 <= lower/10`. When q is nonzero, calculate one additional
central digit at the preceding decimal scale and save its remainder modulo10.
Digit removal may stop immediately, so this is not redundant work. In the power
branch the extra index is `index+1`; the saved table-bound proof explains why
index47 is unreachable without clamping or enlarging the table.

Retain upstream's guarded trailing-zero tests. In the inverse branch, at most
nine powers of five can matter here; distinguish central divisibility, an
included lower endpoint, and exclusion of an exact upper endpoint. In the power
branch, q<=1 has a direct exactness rule; otherwise test the bounded power of two
when q<31. False flags outside these guarded domains do not claim that a general
mathematical divisibility test returned false. Upper endpoint exclusion is an
explicit decrement, not C boolean arithmetic.

## Remove digits, then choose the closest admissible result

`Decimal32` contains a positive significand and signed decimal exponent. It is
value-like and owns no buffers. `shortest32` takes separate encoding fields,
obtains the scaled state, and uses ordinary checked integer operations.

Divide all three bounds by10 while `upper/10 > lower/10`. Before dividing,
record the central remainder as the last removed digit. In the exactness-aware
path, update lower-zero state from the lower remainder and central-zero state
from the previously removed digit. This ordering preserves whether the entire
discarded tail is zero rather than merely its most recent digit.

An included exact lower endpoint may permit more removal after the general
quotient test stops. Continue while its remainder is zero, updating the central
tail and all bounds consistently. If the discarded tail is exactly halfway and
the retained central significand is even, choose the downward tie. Otherwise
round upward for a discarded digit>=5 or when the central candidate coincides
with an excluded lower bound. Add the number of removed digits to the saved
decimal exponent. No string buffer or formatting policy belongs in this stage.

`f32_shortest.py` independently searches decimal candidates inside exact rational
midpoint bounds in increasing significant-digit counts. It chooses minimum exact
distance and then even parity. It checks shortestness and nearest selection,
not merely whether a result round-trips through a host float parser.

## Check against neighbors, not a second copy of the port

`graders/f32_interval.py` accepts a candidate source directory. It builds and
executes that candidate with an explicitly supplied compiler. Python rational
arithmetic independently decodes the preceding, current and following encodings;
their midpoints must equal the candidate's endpoints exactly. The maximum finite
value uses virtual successor2^128 for its overflow midpoint, not an arithmetic
operation on infinity. Endpoint parity is checked separately.

The current suite covers1,929 finite encodings: all finite exponent fields at
boundary significands plus deterministic random cases. It checks actual interval
results, not just round trips. The numerical domain check
`graders/f32_table_bounds.py` additionally proves why optional extra power-table
index47 cannot be reached in the upstream branch structure. This latter script
does not run a candidate; the retained scaling suite separately checks the implemented guard.

From the repository root, using the Chapter27 compiler with its adjacent library:

```sh
: "${DOTNET:?Set DOTNET to the absolute dotnet executable}"
: "${COMPILER:?Set COMPILER to the absolute Chapter27 lyric.dll}"
: "${CANDIDATE:?Set CANDIDATE to the candidate Ryu src directory}"
python3 third_party/ryu/graders/f32_table_bounds.py
python3 third_party/ryu/graders/f32_interval.py --candidate "$CANDIDATE" --dotnet "$DOTNET" --compiler "$COMPILER"
python3 third_party/ryu/graders/f32_interval.py --candidate "$CANDIDATE" --dotnet "$DOTNET" --compiler "$COMPILER" --soa
python3 third_party/ryu/graders/f32_interval.py --candidate "$CANDIDATE" --dotnet "$DOTNET" --compiler "$COMPILER" --debug
python3 third_party/ryu/graders/f32_interval.py --candidate "$CANDIDATE" --dotnet "$DOTNET" --compiler "$COMPILER" --soa --debug
```

Each candidate run must exit zero with1,929 interval checks and three intended
rejections passing; compiler
stdout and stderr must be empty. Native compilation requires a C compiler. Tests
use disposable local directories and execute only the generated test program.
The Chapter1 arithmetic suite remains retained. Use the same candidate through the complete sequence; Chapter 0 defines the independent reconstruction boundary.

## Verification scope

Jobs5741/5743 passed all four runtime layouts against the frozen Release compiler
at ordinary native optimization. This is not a Debug/Release compiler matrix,
an O0/O2 matrix, exhaustive binary32 testing, shortest-output verification or a
performance measurement. Jobs5750/5751 additionally passed three intended domain rejections per layout.
A disposable wrong-lower-bound mutation compiled and executed, then failed the
rational midpoint comparison; original source bytes were unchanged. Human
acceptance remains separate.

The numerical stages below work. Chapter 4 adds the separately checked public
sign/special/rendering boundary. Finite-magnitude results do not certify those
later operations.

### Scaling and shortest verification commands

Use the same DOTNET, COMPILER and CANDIDATE settings above. Run each grader
without layout flags and with `--soa`, `--debug`, and `--soa --debug`:

```sh
python3 third_party/ryu/graders/f32_scaling.py --candidate "$CANDIDATE" --dotnet "$DOTNET" --compiler "$COMPILER"
python3 third_party/ryu/graders/f32_shortest.py --candidate "$CANDIDATE" --dotnet "$DOTNET" --compiler "$COMPILER"
```

The scaling suite requires4,039 passing cases. The shortest suite now requires
4,079 distinct inputs including56 upstream finite assertions cross-checked
against the independent oracle. The separate larger shortest
sample uses `--random-cases 20000`; this is deterministic sampled evidence, not
exhaustive enumeration. Job5761/5764 established scaling in all four layouts
and the first shortest layout. Further receipts are recorded in PROVENANCE.md.

The upstream fixture is reproduced with:

```sh
AUDIT=$(mktemp -d "${TMPDIR:-/tmp}/ryu-vector-audit.XXXXXX")
trap 'rm -rf "$AUDIT"' EXIT
python3 third_party/ryu/tools/import_f32_vectors.py "$RYU_UPSTREAM/ryu/tests/f2s_test.cc" "$AUDIT/f32.json"
cmp "$AUDIT/f32.json" third_party/ryu/graders/f32_upstream.json
```

RYU_UPSTREAM names the pinned checkout root, not this port. The importer refuses
a different source hash. Zero/special fixtures are retained and exercised by Chapter 4
under its explicitly different notation policy. Jobs5779/5780 passed the revised shortest suite in all four
layouts. A compiled/executing rounding-threshold mutation was rejected; source
was unchanged. Earlier22,039 sampled cases passed before fixture adoption.

## Take it for a Spin

For practical consumer use after completing the sequence, run the exact disposable
walkthrough in [Chapter 6](chapter-06.md#take-it-for-a-spin). At this intermediate
stage, use the candidate-driven commands above to exercise the real numerical
component; do not substitute an unfinished public renderer for a passing grader.
