# Chapter 30 — structural relationship library

Run from the repository root with Python 3, a C11 compiler (`CC`, default `cc`),
and the offline .NET 10 SDK used to build the candidate. The candidate is the
managed compiler DLL, with its assembled adjacent `stdlib`, not just copied source.
The compiler command is positional and has separate arguments:

```sh
DOTNET=/absolute/path/to/dotnet
DOTNET_GENERATE_ASPNET_CERTIFICATE=false "$DOTNET" build compiler/Lyric.csproj \
  -c Release --no-restore --nologo --tl:off
python3 graders/ch30/relationships.py "$DOTNET" \
  "$PWD/compiler/bin/Release/net10.0/Lyric.dll"
```

Substitute the SDK path; no download or restore is performed by these commands.
For Debug, build with `-c Debug` and select the Debug DLL. Builds copy library
sources into the compiler's adjacent library. Do not edit a candidate during a run.

## Contract and inventory

Every named tuple in `relationships.py` is a stable, retained case identifier.
There are currently 14 execution cases and nine compile refusals; none is
chapter-only. The grader imports the public Chapter 10 invocation harness, not a
reference implementation. Students may inspect this file, that harness, and all
fixtures. Run against an independently supplied compiler command to grade another
implementation; do not change expected results to accommodate it.

Execution cases must emit valid C, compile with the system C compiler at both
`-O0` and `-O2`, exit zero, and produce exactly the fixture's UTF-8 stdout with
empty runtime stderr. These are native C optimization modes, not eight compiler
layout/debug configurations. Compile refusals must exit 1, produce no stdout,
and produce the specified located `LYC` diagnostic. Crashes, timeouts and unrelated
diagnostics do not pass. The complete harness process must exit zero.

Coverage includes all five relationships, independent endpoint labels, owning and
nonowning cleanup, finalizer-visible membership, positional list insertion,
count/index navigation, dense array swap removal and last-slot removal, detached
index defaults, counted membership balancing, invalid designated-child position,
and managed-buffer replacement/alias/copy/helper-argument restrictions.

The suite is deliberately focused. It does not certify the entire compiler,
arbitrary malicious relationship algorithms, allocation-failure recovery, safe
mutation during generator traversal, or sorting. Preparation guards are inspected
before mutation: a fatal assertion cannot reveal the post-failure heap and is not
by itself a rollback proof.

## Retained surrounding obligations

Chapter 13's maintained-relationship and preparation checks and Chapter 14's
aggregate-participant checks remain applicable, alongside the prior chapters'
retained regressions. In `graders/ch14/aggregate_participants.py`, the former
blanket participant-array rejection now checks `LYC308` for whole-buffer
replacement; its source is unchanged. One-dimensional participant buffers are now
supported, but nested or unrelated class-handle arrays remain rejected.

These commands run the relevant existing suites (not a substitute for the full
book's retained suite):

```sh
python3 graders/ch13/relationships.py "$DOTNET" "$PWD/compiler/bin/Release/net10.0/Lyric.dll"
python3 graders/ch14/aggregate_participants.py "$DOTNET" "$PWD/compiler/bin/Release/net10.0/Lyric.dll"
```

A development receipt is evidence only for the exact tests/configurations run.
See [book/notes/ch30-development.md](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch30-development.md) for performed checks and their limits.
