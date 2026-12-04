# Chapter 22 graders (increment in progress)

`stdlib_io.py` is a retained packaging and automatic-linking check. On POSIX,
with Python 3, the .NET 10 host and a C compiler available, run from the project
root after building the candidate:

```sh
python3 graders/ch22/stdlib_io.py "$DOTNET" "$PWD/compiler/bin/Debug/net10.0/Lyric.dll"
```

Repeat with Release. The final argument must be the candidate DLL; its adjacent
standard library and runtime assets are copied into a temporary relocated tree.
The grader runs all four layouts, rejects accidental execution during compilation,
and checks exact binary file contents after execution from an unrelated directory.
A misleading working-directory library must not override installed sources.
Success requires exit zero and all assertions, not merely a built executable.

The five retained Chapter 20 I/O graders remain required. Supply candidate root
then compiler command; their promoted branch uses candidate-owned `stdlib`
wrappers/adapters. Historical Chapter 20 candidates retain the example-based
branch. Fault-injection tests explicitly compile emitted C with candidate adapters
and narrow fakes; production needs no adapter-disable switch.

Focused formatting execution and model checks are implemented below. The complete cumulative Chapter 22 inventory and chapter completion remain in progress.

Chapter 22 completes bytes, bools, integers, capture-before-assembly, cleanup, and real output. Float conversion is deliberately deferred to Chapter 23, after immutable constant data and a separately developed Ryu library. No placeholder output satisfies the float contract. The Chapter 23 student receives the pinned numerical library as an authorized read-only dependency and implements its integration, not another port.

## Literal format-option syntax (retained)

From the candidate root, after offline Debug and Release builds, run the public
handwritten-parser checks with an absolute candidate DLL path:

```sh
python3 "$GRADERS/ch22/syntax.py" "$DOTNET" \
  "$CANDIDATE_ROOT/compiler/bin/Debug/net10.0/Lyric.dll"
python3 "$GRADERS/ch22/syntax.py" "$DOTNET" \
  "$CANDIDATE_ROOT/compiler/bin/Release/net10.0/Lyric.dll"
```

Each run requires 25/25. Accepted expressions require exit 0, nonempty syntax
output and empty stderr. Malformed literal options require exit 1, empty stdout,
and the exact located LYC104 diagnostic. Missing expressions require a parser
LYC201 rejection, not a crash. These are syntax checks, not formatting execution.

Run the independent PEG parser with the candidate's Release lexer and grammar:

```sh
DOTNET="$DOTNET" node tools/peg/test.mjs "$GRADERS/ch22/syntax.json"
```

The PEG harness resolves its compiler relative to its own module, not through
`CANDIDATE_ROOT`. For isolated trials stage the harness and candidate artifacts
as described by the preceding chapter; do not run against a reference compiler.
Require 25/25, plus inherited grammar obligations. The two parsers share the
production lexer: this does not independently prove lexical spelling validation.
Type applicability, u32 bounds, padding constraints and execution belong to
subsequent Chapter 22 graders and are not established here.

## Typed formatting admission (retained except capability milestones)

Run from the candidate root, supplying the external grader path when isolated:

```sh
python3 graders/ch22/semantics.py "$DOTNET" compiler/bin/Debug/net10.0/Lyric.dll
python3 graders/ch22/semantics.py "$DOTNET" compiler/bin/Release/net10.0/Lyric.dll
```

Build both configurations first. All 37 cases must pass in each. Positive
library admissions require exit zero and empty streams; rejections require exit
one, empty stdout, and a located LYC306 with the specified message (LYC303 for
the two wrong-arity cases). This checks
field types and literal options, not formatting output or evaluation order.
Maximum u32 width is admission-only, not a large-allocation test.

`float-options`, `maximum-precision`, `all-widths`, and `to-string-float` are temporary
capability milestones introduced in Chapter 22 and still applicable in Chapter 23:
valid float fields must report that floating-point formatting is not implemented.
Float-formatting integration will replace these expectations with successful
admission and independently checked real numerical output.
Other semantic checks are retained, including invalid float-option diagnostics.
`integer-widths` preserves successful admission across all eight integer widths.


## Conversion and interpolation execution (retained)

Set `DOTNET` to the .NET 10 host, `CANDIDATE_ROOT` to the independently supplied
solution root, and `GRADERS` to the public grader directory. Build both candidate
configurations first. From the candidate root run:

```sh
for config in Debug Release; do
  dll="$CANDIDATE_ROOT/compiler/bin/$config/net10.0/Lyric.dll"
  for layout in '' '--soa' '--debug' '--soa --debug'; do
    python3 "$GRADERS/ch22/integer_digits.py" "$DOTNET" "$dll" $layout
    python3 "$GRADERS/ch22/formatting.py" "$DOTNET" "$dll" $layout
  done
done
```

Require 7/7 library cases and 9/9 interpolation/conversion cases per invocation.
These reuse the Chapter 5 C runner: each successful case must compile and execute
at both `-O0` and `-O2`, exit zero, and produce exactly the expected stdout bytes.
There is no text or Unicode normalization. A native C compiler is required.
The library grader copies the installed candidate tree and adds only a test
forwarder to exercise private helpers; it does not supply their implementations.

Checks cover binary bytes, digit radices, signed minima, unsigned maxima, every
integer width, signs and padding, independent value copies, single left-to-right
field evaluation, snapshot capture before later mutation, and later-field `?`
propagation. The propagation case checks failure and absence of partial assembled
output; it is not an allocation/leak measurement.

## Formatter relationship model (retained)

```sh
for config in Debug Release; do
  python3 "$GRADERS/ch22/formatter_model.py" \
    "$DOTNET" "$CANDIDATE_ROOT" "$config"
done
```

Require all six exact JSON observations in each configuration. The grader builds
candidate C# sources offline with a small observer; Python owns the comparisons.
It tests both ends of formatter selection, refused cross-analysis and duplicate
attachments, explicit removal, fact destruction, and formatter-driven fact
invalidation. Compilation failure or observer crash is not a passing rejection.

## Real formatted-file output (retained)

```sh
for config in Debug Release; do
  python3 "$GRADERS/ch22/formatted_file.py" "$DOTNET" \
    "$CANDIDATE_ROOT/compiler/bin/$config/net10.0/Lyric.dll"
done
```

Each invocation requires 4/4 layouts on the supported POSIX host. It copies the
candidate installation into disposable storage, compiles from an unrelated cwd,
checks that compilation did not run the client, then explicitly executes it.
The client formats binary bytes, bool and integers eagerly, calls public
`File.write_all`, checks count/status, and closes the file. Python compares the
entire file byte-for-byte and requires exact stdout, empty stderr, and exit zero.
Temporary compiler copies, executables and data files are removed on completion.
This is separate from `stdlib_io.py`'s retained packaging/relocation checks and
from Chapter 20's partial-write and error-policy checks.

### Installed formatting-helper contract (retained)

From the candidate project root, after building Debug and Release:

```sh
for config in Debug Release; do
  python3 "$GRADERS/ch22/library_boundary.py" "$DOTNET" \
    "$PWD/compiler/bin/$config/net10.0/Lyric.dll"
done
```

Use the same `GRADERS` and `DOTNET` prerequisites as above. This grader copies the
candidate's built output, modifies only that disposable installed library, and
checks ten cases: missing and incompatible declarations for each of the five
compiler-selected formatting helpers. Every case requires exit 1, empty stdout,
and the exact located LYC306 message (including the compiler's byte-offset
suffix); a crash or backend failure does not pass. The incompatible fixtures are
valid Lyric functions with the wrong arity, not syntax errors. The original
candidate installation is unchanged. Passing these cases does not certify
arbitrary replacement helper implementations or every possible signature defect.
