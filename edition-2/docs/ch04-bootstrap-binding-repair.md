# Chapter 4: borrowed counted-parent binding repair

The scope model uses ordinary identifier bindings owned by both a counted syntax
node and an ordinary symbol. The constructor borrows its syntax parent explicitly
(`identifier: const ref SyntaxNode`); it does not consume an owning parent handle.

## Cause and correction

`LifetimeChecking.cs` disagreed with existing lowering in two places: parameter
cleanup omitted the `BorrowsParticipantParameter` exemption, and assignment cleanup
released structural participant handles despite `IsManagedHandle`. The fix uses
those existing predicates. It preserves storage tracking, store events, ordinary
counted payload release and real destruction effects.

The first parameter-only repair failed. Temporary diagnostic tracing found the
second source in `OneToOne.insert`'s structural parent assignment. Traces were
removed. The by-value constructor still fails because a fresh counted argument
can transfer into the callee and be destroyed during its cleanup. The constructor
exit safety check remains intact. Explicitly borrowing the parent solves this
without changing symbols, object ownership, or the language call contract.

The original approved DLL rejects the borrowed-parent reproduction; the repaired
DLL accepts it. The retained regression also executes construction and symbol
teardown, checking that the surviving node's binding slot becomes empty.

## Inputs and artifacts

Original DLL SHA-256:
`98ea1a44bc4a3ae42d9d6b37234b40721a09fafbc1e25adf62848be17e355f08`.
It remains unchanged in `chapter-inputs/ch07-struct-key-r1/bootstrap`.

Repaired DLL SHA-256:
`1bbe3b13894cdc1b080dfb1723b061129e58f3b05d931aa437ab5461b0dd93e9`.
Durable output: `/Users/bill/projects/lyric-selfhost-pilot/bootstrap-repairs/ch04-counted-participants/after/Lyric.dll`.
The sibling `after-sha256.json` inventories output files; `evidence/` retains
commands, focused failures, build logs and per-stage stdout/stderr/status.
Full comparison against `ch07-struct-key/source-after.json` found only
`compiler/Semantics/LifetimeChecking.cs` changed among recorded compiler/stdlib
inputs, with no missing files. No downloads or installation were performed.

Build: installed dotnet, `build compiler/Lyric.csproj --no-restore -o OUTPUT`.
Graders received installed dotnet and the repaired DLL as their compiler command:

- `graders/ch30/relationships.py`: 14 execution and 9 rejection cases.
- `graders/ch32/relationship_parameters.py`: 7 execution (O0/O2) and 6 rejection cases,
  including the new borrowed counted-parent regression.
- `graders/ch14/handles.py`: 2 representation/allocator contracts.
- `graders/ch08/check.py`: 154 static checking cases.
- `graders/ch25/cleanup_rejections.py`: 2 cleanup rejection cases.

All stages exited zero with empty stderr. The actual Edition 2 O0 compiler was
built with `LYRIC_BOOTSTRAP=OUTPUT/Lyric.dll DOTNET=... OPT=0 bash build.sh`.
Its unchanged source82, recognition165, trees74 and boundaries7 suites passed,
with empty stderr. This is not Chapter 4 semantic completion, whole-book bootstrap
verification, performance parity, or arbitrary-depth cleanup evidence.

## Lesson

Borrowed relationship participants and structural backlinks must have the same
ownership meaning in lifetime analysis and emitted cleanup. Do not remove real
counted-release effects merely to silence a conservative error. Parent acquisition
also matters: a constructor borrowing a counted prerequisite should say so rather
than accept ownership it must release before returning its dependent.
