# Chapter 29 graders — under construction

All cases in `nominal_generics.py` are retained behavior checks. The current
inventory covers explicit struct and class specialization, canonical identity,
nested applications, late defaults and ordinary methods, merged class headers,
recursive storage, and representative borrowing, transfer, and cleanup behavior.
This is not yet the complete Chapter 29 acceptance suite.

From the repository root, with Python 3, a C11 compiler (`CC`, default clang),
and an offline-built candidate compiler:

```sh
python3 graders/ch29/nominal_generics.py "$DOTNET" "$COMPILER"
```

`COMPILER` is the absolute path to the candidate's `Lyric.dll`. The shared public
`graders/ch10/tuples.py` harness requires exact stdout, empty stderr and successful
exit for positive programs, compiling generated C at both O0 and O2. Each command
has a 30-second deadline. Output checks are outside Lyric assertions. The grader
exits zero only when every listed case passes. No existing solution is consulted.

Rejection fixtures require exit 1, empty stdout, and the located diagnostic code
listed in each case. A crash or timeout is not an accepted rejection.

The current focused inventory contains 16 execution and 15 rejection cases.
It also covers late generic-class persistent-storage checks, counted-child
cleanup, nullable recursive counted handles, class type-argument counts, and
mixed generic/nongeneric contribution headers in both source orders. These are
incremental checks, not the complete Chapter 29 acceptance suite. Ordinary
object-field regressions use the Chapter 13 migration suite, not the superseded
Chapter 12 endpoint cases.

Class discovery cases also cover reversed contributions, repeated specialization
through typed parameters, and unused ordinary classes beside generic templates.

Generic struct storage cases exercise borrowing through an alias, independent
explicit copy, owning local return, and rejection of a borrowed parameter return.

The forward-field discovery case specializes a counted generic class while admitting an ordinary class field. It guards against mutating the initial declaration traversal and requires normal execution.
