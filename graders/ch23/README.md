# Chapter 23 graders: immutable static data and float bits

These public Python graders test an independently supplied candidate. Keep this
directory outside the candidate and read-only to the builder. No grader obtains
compiler or library implementation from the reference checkout. The candidate
must carry its own compiler-adjacent standard library.

## Requirements and invocation

Run from the public book/grader checkout root. Set `CANDIDATE_ROOT` to the
absolute implementation root and `DOTNET` to an existing .NET 10 SDK executable.
Python 3, a C11 `cc` toolchain, and offline restored build prerequisites are
required. PEG additionally needs the existing Node/Peggy installation. These
commands do not authorize installing or downloading dependencies.

```sh
set -eu
: "${DOTNET:?set the absolute .NET SDK executable path}"
: "${CANDIDATE_ROOT:?set the absolute implementation root}"
for configuration in Debug Release; do
    "$DOTNET" build "$CANDIDATE_ROOT/compiler/Lyric.csproj" \
        -c "$configuration" --no-restore --nologo --tl:off
    compiler="$CANDIDATE_ROOT/compiler/bin/$configuration/net10.0/Lyric.dll"
    python3 graders/ch03/recognition.py \
        --fixtures graders/ch23/syntax.json -- "$DOTNET" "$compiler"
    for test in scalar_rejections module_constants; do
        python3 "graders/ch23/$test.py" "$DOTNET" "$compiler"
    done
    python3 graders/ch23/module_execution.py "$DOTNET" "$compiler"
    python3 graders/ch23/module_execution.py "$DOTNET" "$compiler" --soa
    python3 graders/ch23/module_execution.py "$DOTNET" "$compiler" --debug
    python3 graders/ch23/module_execution.py "$DOTNET" "$compiler" --soa --debug
    for test in scalar_constants aggregate_constants float_bits \
        static_storage; do
        python3 "graders/ch23/$test.py" "$DOTNET" "$compiler"
        python3 "graders/ch23/$test.py" --soa "$DOTNET" "$compiler"
        python3 "graders/ch23/$test.py" --debug "$DOTNET" "$compiler"
        python3 "graders/ch23/$test.py" --soa --debug "$DOTNET" "$compiler"
    done
done
```

Run builds and artifact-mutating observers sequentially. The PEG harness uses a
Release compiler relative to its own location, not `CANDIDATE_ROOT`. For an
independent candidate, stage the unchanged public harness and frozen candidate
Release artifacts at those documented relative paths; do not accidentally test
the reference compiler.

```sh
DOTNET="$DOTNET" node tools/peg/test.mjs graders/ch23/syntax.json
```

The command block above was extracted and run successfully against the reference
implementation in Debug and Release. The PEG command also passed all ten fixtures.
The development notes retain the earlier invocation failure and its correction.
Chapter completion also requires the retained checks through Chapter 22;
this directory alone is not the cumulative suite. Chapter 22's float-formatting
capability refusals still apply: bit extraction is not float formatting.

## Inventory and comparison contract

All cases here are **retained**, with stable IDs formed from the script name and
its named fixture key (syntax uses each fixture's name). No chapter-only cases
are introduced here. Source fixtures, expected outputs, adapters, and comparison
rules are public and may be inspected, but not modified by the builder.

- `syntax.json`: ten declaration/context recognition cases, through the ordinary
  Chapter 3 recognizer and the PEG harness. Positive recognition requires valid
  syntax output; rejection requires a located compiler diagnostic and exit 1.
- `scalar_constants.py`: five execution cases, including integer endpoints,
  boolean values, references, borrowing, floating rounding, and negative zero.
- `aggregate_constants.py`: nine execution cases for byte strings, arrays,
  tuples, explicit structs, empty backing, declaration-order field placement,
  finite recursive values, and independent ordinary copies.
- `float_bits.py`: three execution cases for known binary32/binary64 patterns,
  width-specific rounding/subnormals, and single evaluation.
- `scalar_rejections.py`: thirty cases for static eligibility, initializer
  cycles/runtime expressions, mutation, range errors, and bit-builtin argument
  types/arity. Each requires exit 1, empty stdout, a single located diagnostic
  with the specified code, and any additional message condition in the fixture.
  The earlier unsupported-declaration diagnostic cannot satisfy these tests.
- `module_constants.py`: eight semantic cases using real temporary modules;
  positive checks require exit 0 and empty streams, negative checks require the
  specified located diagnostic, exit 1, and empty stdout.
- `module_execution.py`: three native-driver cases for imported reads,
  initializer dependencies, and borrowing. Compilation and execution are
  separate; compilation must have empty streams and exit 0, then execution must
  return 0 with exactly `42\n` on stdout and empty stderr.
- `static_storage.py`: borrow-only allocation observation and an owned-copy
  sensitivity control. At O0 and O2, wrappers count real malloc/realloc/free calls
  made by generated code. Borrowing must report zero allocation/free calls;
  ordinary copying must allocate and free and preserve the original data.
  Counts are parsed as two decimal integers with whitespace separation. The
  exact positive count is not an optimization requirement or a leak proof.

The scalar, aggregate, and float-bit runners use the Chapter 5 execution harness:
emission must succeed with no stderr, generated C must compile, and execution at
both O0 and O2 must match the fixture's exact exit status and byte streams. No
text normalization is permitted for those execution outputs. Module execution
uses the native driver's normal settings, not a separate O0/O2 matrix. Timeouts,
crashes, unrelated diagnostics, and setup failures are failures, not intended
rejections. Allocation observation covers the generated translation unit, not
libc internals, OS page allocation, or every possible target platform.
