# Starship rescue

A small Lyric programming experiment using the shared cheat sheet. Aurora and
Kepler attempt rescue missions. An unaffordable mission returns false without
changing fuel, completed missions, or the fleet's rescued-person total.

## Model

- Fleet owns ships through `DoublyLinkedList<Fleet:ships, Ship:fleet> owns`.
- Ship reaches its fleet through the maintained child endpoint, not a duplicate
  parent field. Each ship keeps independent copied name bytes.
- Constructors initialize fields and establish membership. There are no counted
  classes, user finalizers, or hand-written graph destructors.
- Destroying the fleet invokes generated ownership cleanup. No saved ship handle
  is used afterward. Passing this example does not establish absence of all leaks.
- Mission calls execute outside assertions, so unsafe assertion erasure does not
  remove the simulation itself.

Expected report:

```text
Aurora: rescued 8; fuel=12
Kepler: distant mission refused; state unchanged
Kepler: rescued 5; fuel=6
Fleet: 13 people safe
```

## Run the checks

From the repository root, supply the installed .NET SDK and an existing compiler:

```sh
python3 examples/starship-rescue/check.py \
  compiler/bin/Release/net10.0/Lyric.dll \
  --dotnet /path/to/dotnet
```

Prerequisites: Python 3, the SDK needed by that DLL, its adjacent standard library,
and a C11 compiler (`cc` by default; override with `--cc`). No compiler build or
download occurs. Run while the DLL, library and example inputs are not changing.
The runner writes native artifacts in a temporary directory and removes them on exit.

It checks exact stdout, empty stderr and exit zero for ordinary, SoA, debug and
SoA+debug layouts at O0/O2, plus an unsafe O2 control: nine native executions.
The program also asserts success, refusal-without-mutation and final totals in safe
runs. The unsafe control is valid input, not an attempt to diagnose invalid unsafe
behavior. These are example checks, not the cumulative language regression suite.

## What this experiment taught

The initial cheat-sheet-driven program exposed several inaccurate shortcuts:

- This bootstrap needs unit-returning `func main()`, not `main() -> i32`.
- Use `[u8]`; the tested compiler rejects `str` as an unknown type.
- Classes need explicit constructors, even empty ones. Initialize class fields in
  constructors; field-default syntax was rejected by the tested binary.
- Runtime identity checks use `--debug`, not `--runtime-debug`.
- Never place required actions inside `assert`; unsafe mode erases their evaluation.

The program and cheat sheet were corrected; no compiler change was required.
The two corrected introductory/relationship snippets from the sheet also passed
semantic checking. That does not certify every other snippet.

The project-local skills were read as guidance, but the host refused activation
because `lyric-spec-execution` was not offered. This was not a successful live skill
loading test, nor a chapter reconstruction. Existing collaboration instructions
remained active. The compiler, library and source identities and the initial failed
attempts are retained with the author's local experiment receipts.
