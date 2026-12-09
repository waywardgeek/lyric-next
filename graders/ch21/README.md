# Chapter 21 — real floating-point execution

Run from the candidate repository root with Python 3, an installed .NET 10/C# 14 SDK,
and the supported C11 compiler. No grader installs tools or downloads inputs.
The implementation is C# with generated C; the independent graders are Python.

```sh
DOTNET=${DOTNET:-dotnet}
python3 graders/ch21/floats.py "$DOTNET" compiler/bin/Debug/net10.0/Lyric.dll
python3 graders/ch21/floats.py --soa --debug "$DOTNET" compiler/bin/Debug/net10.0/Lyric.dll
python3 graders/ch21/target.py "$DOTNET" compiler/bin/Debug/net10.0/Lyric.dll
```

Build first. [Chapter 21](../../book/chapter-21.md) publishes the required
Debug/Release four-layout matrix, cumulative obligations, prerequisites, and
walkthrough. These sample commands do not replace that matrix. Supply the candidate
compiler explicitly. Graders may reside in a separate read-only checkout;
`floats.py` imports the public Chapter 5 runner from that public grader tree.
Neither grader reads reference implementation source.

## Retained inventory

All 45 checks in `floats.py`, all four in `target.py`, and all 16 in
`unsafe.py` are **retained**. There
are no chapter-only checks. Stable float identifiers are the names in `CASES`,
`REJECTIONS`, and `CAST_FAILURES`, including names in their generating loops.
Target identifiers are `normal -O0`, `normal -O2`, `rejected -ffast-math`, and
`rejected -ffinite-math-only`.

Coverage includes selected-width literals and subnormals; arithmetic and widening;
IEEE comparisons, signed zero, infinities and NaNs; explicit casts and integer
boundaries; static constant diagnostics versus runtime guards; recursive aggregate
copies, enums, generators, generic specialization, object fields and global defaults.
Refusals preserve integer-only operations, strict numeric categories, explicit
narrowing, and boolean-only conditions.

## Comparison contract

`floats.py` uses the Chapter 5 runner's `--emit-c` interface. Its own `--soa` and
`--debug` switches become emission options, not executable-command arguments.
The runner compiles C11 at `-O0` and `-O2`. Successful programs require exit 0,
exact stdout bytes and empty stderr. Markers follow numerical assertions or checked
branches; no float formatting or numerical-output tolerance is involved.

Compile-time refusals require exit 1, empty stdout, and the exact located diagnostic
in the fixture. Runtime cast refusals require exit 1, empty stdout, and the exact
located `LYR005` diagnostic and named stack frames. Expected paths are constructed
from the temporary source location; other diagnostic text is not normalized.
A timeout, signal, unrelated diagnostic or arbitrary failure cannot pass. The shared
runner uses 20-second process timeouts.

`target.py` uses `CC` (default `cc`, shell-split into executable and arguments),
30-second subprocess timeouts, and disposable files. It emits candidate C, requires
successful C11 compilation at `-O0` and `-O2`, and exact execution result
`(0, b"target\n", b"")`. Each forbidden flag must produce a positive nonzero
compiler exit and the diagnostic
`Lyric requires IEEE floating behavior; fast-math and finite-math-only are unsupported`
in stderr. Unrelated C failures do not pass. Normal builds link `-lm`.

## Limits

These are focused conformance/regression cases, not an exhaustive IEEE-754 proof.
Target checks establish host behavior and advertised forbidden-flag rejection, not
all targets or every unsafe flag combination. Foreign code must preserve the supported
floating environment. The specification allows contraction. No cross-target bitwise
identity, float formatting, math library API, foreign float-pointer ABI, or decimal
parser API is introduced by these tests. Human walkthrough acceptance is separate.

## Unsafe conversion checks

Run `python3 graders/ch21/unsafe.py COMPILER [ARG ...]` from the repository
root, once per Debug/Release compiler. It exercises all four runtime layouts
internally. `CC` selects the native compiler; each process has a 30-second timeout.
Valid conversions run at C `-O0` and `-O2`, requiring exit 0, exactly
`valid unsafe conversions\n` on stdout, and empty stderr. Cases check fractional
truncation, destination boundaries, both floating widths, and single evaluation.
Safe emitted conversion sites must contain the truncation/range-check path;
unsafe sites must omit it and its failure calls. Unused runtime helper definitions
may remain. Target-configuration rejection remains present.

Four invalid constant expressions require safe exit 1, empty stdout, and a
located LYC318 diagnostic. Their unsafe forms must emit successfully without
conversion guards; they are never compiled or executed. Inventory identifiers
are layout × guard-omission/optimization, and range/negative-unsigned/infinity/nan.
These checks do not establish behavior for undefined unsafe inputs.


### Fixed-prototype floating ABI (retained)

Run the independent native-boundary check from the repository root:

```sh
python3 graders/ch21/foreign_float.py /path/to/dotnet compiler/bin/Release/net10.0/Lyric.dll
```

The supplied compiler must implement `--emit-c` and `--emit-c-header`; `cc` is
required. The adapter includes the generated header and is compiled with strict
warnings. Emitted runtime C is compiled normally at native `-O0` and `-O2`, without
fast-math. Both executions require exit zero, exact stdout, and empty stderr.

The fixture checks fixed `float`/`double` parameters and returns, mixed arguments,
nested plain-data records, signed zero and minimum subnormal round trips, typed
native-storage pointer reads/writes, ignored call side effects, and discarded
counted-result cleanup. C size/precision assertions describe the supported local
binary32/binary64 environment. This is not a cross-platform ABI or general
lifetime proof. Existing pointer-admission and borrowed-buffer lease regressions
remain applicable; this check does not introduce a new buffer-conversion API.

For Edition 2, use `edition-2/graders/ch21/foreign_float.py` with the accepted
candidate command at chapter entry. The bootstrap recipe is not a claim that
candidate invocation migration or reconstruction has occurred.
