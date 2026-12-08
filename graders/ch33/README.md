# Chapter 33 public graders

All cases are retained. Python owns behavior and emission verdicts; Node owns PEG
comparisons. No grader is part of the implementation under test. Run from the
repository root with an already-built candidate and its adjacent runtime/stdlib:

```sh
DOTNET=${DOTNET:-dotnet}
DLL="$PWD/compiler/bin/Release/net10.0/Lyric.dll"
python3 graders/ch33/create_only.py "$DOTNET" "$DLL"
python3 graders/ch33/interning.py "$DOTNET" "$DLL"
python3 graders/ch33/create_only_emission.py "$DOTNET" "$DLL"
python3 graders/ch33/symbol_layouts.py "$DOTNET" "$DLL"
LYRIC_COMMAND="$DOTNET $DLL" node tools/peg/test.mjs graders/ch33/syntax.json
```

Use an installed .NET 10 SDK, Python 3, Node with the repository's existing offline
PEG dependency, and a C11 compiler (`CC`, default `clang`). Build the supplied
implementation with `dotnet build compiler/Lyric.csproj -c Release --no-restore`;
do not silently install dependencies. `symbols.py DOTNET DLL` is a shorter default
layout run, already included in `symbol_layouts.py`.

## Inventory and comparison contract

- `create_only.py`: five execution cases and eight refusal cases. Stable IDs are
  the names in CASES/NEGATIVE_CASES. Tests permanent storage, generic policy,
  counted-field replacement, maintained refs/owns behavior, policy refusals and
  retained interior-borrow invalidation.
- `interning.py`: two foundation executions using fixture-defined permanent types and the real `std.relations.HashIndex`. Tests lazy global initialization, exact bytes including embedded zero, copied names, and identity through growth. This is not a second implementation of HashIndex and does not replace the shipped Sym API checks.
- `symbols.py`: four execution cases and four refusals. Tests canonical runtime
  and literal identity, exact-byte names, copy independence, empty spelling,
  growth, Dict use, Result and nullable enum payloads, constructor/field privacy
  and prepare effects.
- `symbol_layouts.py`: reuses every Symbol case unchanged in default, debug, SoA,
  and SoA-debug representations. Layout name plus fixture name is the case ID.
- Both program suites use `graders/ch10/tuples.py`: compile with `--emit-c`, require
  exit 0 and empty compiler stderr; compile generated C at O0 and O2, require
  native compiler exit 0; execute with exit 0, byte-exact fixture stdout and empty
  stderr. Each subprocess has a 30-second bound. Native compiler stderr is not
  required to be empty. Refusals require compiler exit 1, empty stdout and a
  located `:line:column: error CODE:` diagnostic with the specified code. Arbitrary
  failures, crashes, and timeouts do not count as intended refusals.
- `create_only_emission.py`: eight policy/layout combinations (create_only/value
  times four representations), each with O0/O2 execution. Requires empty compiler
  stderr and a unique fixture allocator stem. Destroy, destroy-body, retain and
  release helpers must be absent for permanent classes and present for the counted
  control. Executables require exit 0, exact stdout `7`, empty stderr. Subprocess
  bound is 30 seconds. This is generated-code evidence, not an OS reclamation test.
- `syntax.json`: five named PEG cases. The shared public runner checks agreement
  with the supplied compiler lexer and retains its grammar negative controls.
  Accept/reject fixtures include create-only declarations, raw symbols and mixed
  policy rejection. This does not establish semantic support by itself.

All commands must exit zero and every case must pass. These new checks do not
replace the applicable earlier retained suite. No cumulative Chapter 33 pass,
student reconstruction, concurrency proof, or performance claim is implied.

## Chapter 34 spelling migration

Current fixtures use `relation` for bodyless participant bindings. Historical
case IDs and internal syntax-tree labels may retain `impl`; neither admits the
old source spelling. The retired endpoint and abstract-relation forms are
negative fixtures in `graders/ch03/cases.json`. Earlier chapter prose and old
receipts remain historical; apply the Chapter 34 migration for the current compiler.
