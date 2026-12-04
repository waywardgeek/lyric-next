> Historical provisional exercises. Superseded by the completed public exercises in [Chapter 23](../chapter-23.md).

# Chapter 23 provisional construction contract

This is a development draft, not completed teaching or a claim of executable support.

## TL;DR

A module constant names typed immutable data whose backing exists for the program's lifetime. The compiler resolves and validates its initializer; no startup function constructs it. Read it as a value to obtain an ordinary independent value, or explicitly borrow it with `const ref`. Neither form grants writable access to the static backing. Mutable globals retain Chapter 18's separate inert-default contract.

Construct canonical constant symbols and checked initializer values first. Resolve dependencies and reject cycles before lowering. Emit static storage separately from runtime global initialization. Extend from scalars to recursively eligible byte strings, arrays, tuples, and structs, preserving ordinary value-copy and cleanup behavior. Finally expose original-width float bits through the two agreed extraction builtins. Numerical conversion and website infrastructure are outside this chapter.

## First scalar exercise

Implement module constants with explicit types, existing visibility rules, typed scalar literal initializers and references to other constants. Support forward references and reject dependency cycles. Reads and explicit read-only borrows must work; mutation and writable borrowing must be rejected. Do not evaluate arbitrary function bodies as initializers.

From the candidate repository root, after building its Debug compiler with the existing .NET 10 prerequisites, run:

```sh
python3 graders/ch23/scalar_constants.py \
  /path/to/dotnet compiler/bin/Debug/net10.0/Lyric.dll
```

Replace `/path/to/dotnet` with the SDK host. The grader uses the independently supplied compiler and its adjacent standard library, emits C, and invokes the existing C toolchain at both `-O0` and `-O2`. All four named cases must compile and exit zero with exact stdout. They are retained checks. At the current syntax-only checkpoint all four fail before C emission, as expected for unfinished implementation; this is not a passing rejection suite.

This first execution grader is not the chapter completion suite. Rejection, visibility, recursive storage/copy/borrow, bit extraction and cumulative checks remain to be specified and implemented alongside their increments. The final chapter must replace this provisional note with coherent construction teaching, exact complete exercises, and a practical walkthrough.
