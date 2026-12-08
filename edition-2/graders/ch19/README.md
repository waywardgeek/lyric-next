# Chapter 19 retained graders

Implementation language: C#. Grader expectations are Python; C# observers, where
used, invoke real compiler components and expose observations only. Chapter 19
completed its reviews and clarification-assisted reconstruction, and Bill approved
the prose and walkthrough. Individual evidence scopes below remain distinct; see
[book/notes/ch19-development.md](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch19-development.md) for the reconciled verification record.

## Library loading and visibility (retained)

From the repository root, using an already restored offline compiler build:

```sh
DOTNET=/path/to/dotnet
"$DOTNET" build compiler/Lyric.csproj --no-restore --nologo --tl:off
python3 graders/ch19/library_loading.py "$DOTNET" \
  compiler/bin/Debug/net10.0/Lyric.dll
```

Repeat with `-c Release` and `compiler/bin/Release/net10.0/Lyric.dll`.
Python 3, the .NET runtime, and a C11 `cc` are required. No network or installation
is performed. The grader copies supplied compiler artifacts and synthetic library
sources into a disposable directory; it never changes the installed compiler.

`library_loading.py` currently checks 13 outcomes: missing-library exact LYC007;
syntax inspection without library; cwd-independent adjacent discovery; unchanged
program import root; library import root and deduplication; public unqualified and
qualified lookup; private denial; reserved std denial; ordinary and bodyless name
collision denial; real emitted-C public calls at -O0 and -O2. CLI successes require
exit zero and empty streams unless stated; failures require exact located text and
exit one. Syntax output must parse as JSON. C executions require exact
`library\n`, empty stderr, and exit zero. Stable check labels appear in the runner.

Current verification: all 13 pass Debug and Release. Retained Chapter17 discovery
four scenarios and package 127 scenarios plus two C executions also passed using
their source-compiled observer routes. This is not a full cumulative suite or proof
of complete Chapter 19 behavior.

## Library lifecycle (retained)

```sh
python3 graders/ch19/library_lifecycle.py \
  --candidate-root . --dotnet /path/to/dotnet
```

This source-compiled Debug observer tests three failures: malformed library syntax,
a missing library import, and conflicting program/library directory roles. Each
must leave sources and modules empty; a subsequent load on the same compilation
must succeed with exact source/module membership and library-role flags. Python
owns the expectations. The adapter uses real loading operations and destroys the
compilation in `finally`. All three scenarios pass. This is not a complete logical
destruction audit or a Release observer run.

## Unit enum payloads (retained)

```sh
python3 graders/ch19/unit_payloads.py /path/to/dotnet compiler/bin/Debug/net10.0/Lyric.dll
```

Two positive cases construct, return, and match ordinary and generic enums with
unit payloads. The shared emitted-C harness checks exit zero, exact stdout, and
empty stderr at `-O0` and `-O2`. Optional leading `--soa` and `--debug` select
emission modes. The inherited caption says "tuple"; these are enum cases.
Default-layout Debug and Release runs pass in the later integration campaign.
This receipt does not certify every layout. This is not a `?` or canonical Result test.

### Ordinary error-library values and production Status layout

`status_values.py` retains four execution cases: immutable field queries,
package-qualified factories, copied Status values with independent returned
diagnostic strings, and ordinary Result<i32>/Result<unit> construction and matching.
Queries explicitly acquire `const ref` receivers, including immutable `Err` match
bindings. Factory results are named before borrowing. It accepts leading `--soa`
and `--debug` options and
uses the shared C -O0/-O2 harness. It does not certify propagation, mandatory
handling, or Err(OK) enforcement.

`status_layout.py DOTNET Lyric.dll` emits real production-SoA code, locates the
Status factory's return type via source-frame metadata, and compiles a C11
`sizeof(Status) == 4` assertion at -O0/-O2. Requires `cc`. No function body is
replaced. This is a size check, not a performance benchmark or debug-size promise.

Canonical fallible type identity (retained):

```sh
python3 graders/ch19/fallible_identity.py --candidate-root . --dotnet /path/to/dotnet
```

This source-compiled Debug observer checks five outcomes using actual semantic
identities, including unrelated generic enum controls and analysis retirement.
It does not test propagation or certify broad lifecycle behavior.

## Propagation, returns, handling, and error construction (retained)

Run from the repository root after an offline build. These runners take the
compiler command, not `--candidate-root`:

```sh
DOTNET=/path/to/dotnet
DLL=compiler/bin/Debug/net10.0/Lyric.dll
python3 graders/ch19/propagation_admission.py "$DOTNET" "$DLL"
python3 graders/ch19/propagation_safety.py "$DOTNET" "$DLL"
python3 graders/ch19/mandatory_handling.py "$DOTNET" "$DLL"
python3 graders/ch19/error_static.py "$DOTNET" "$DLL"
python3 graders/ch19/library_contract.py "$DOTNET" "$DLL"
python3 graders/ch19/propagation.py "$DOTNET" "$DLL"
python3 graders/ch19/fallible_returns.py "$DOTNET" "$DLL"
python3 graders/ch19/error_construction.py "$DOTNET" "$DLL"
```

Repeat against Release after building that configuration. The three execution
runners accept leading `--soa` and `--debug`; run all four combinations for each
build. `error_construction.py` also accepts `--unsafe`: the fatal Err(OK) guard
must remain enabled there. C execution checks run at both `-O0` and `-O2`.
Stable case names live in the runner files; all checks in this section are retained.

- `propagation_admission.py`: ten compile-only controls/rejections for operand
  identity, fallible return context, final hooks, and nonunit return obligations.
- `propagation_safety.py`: two compile-only stale-borrow/last-use controls involving
  final-hook cleanup and propagation. These do not isolate the failure-only graph
  edge from normal-exit cleanup and are not proof of arbitrary cascade safety.
- `mandatory_handling.py`: twelve compile-only checks for ignored expressions,
  never-read local bindings, write-only bindings, real reads, and explicit discard.
  This is syntactic use, not proof that a program has inspected the success case.
- `error_static.py`: six compile-only checks. Explicit/implicit, qualified/grouped
  direct known-OK construction must produce LYC304; real errors and Ok(Status)
  remain valid. A checked direct null-backed record, or a zero-argument function
  whose sole statement returns that record, supplies the shallow static proof.
  Unknown helper computations remain guarded dynamically, not interpreted.
- `library_contract.py`: six real CLI cases using disposable compiler/library
  copies. Valid sources pass; malformed Status fields and concrete Result payload
  contracts require the exact located LYC304 diagnostic. This is not validation
  of every semantic promise or unused generic template. Two separate positive
  controls rename the private Status field and both Result payload fields. They
  emit and execute bare success, value extraction, and failure forwarding at
  C -O0/-O2, requiring exact `ok\n` and `missing\nok\n` stdout respectively,
  exit 0, and empty stderr. Lowering uses validated field identities, not spelling.
- `propagation.py`: six executions covering all four operand/enclosing fallible
  type combinations, once-only evaluation, short-circuiting, local cleanup, and
  counted success-payload survival.
- `fallible_returns.py`: one execution covering Status/Result<unit> bare return
  and fallthrough with local counted cleanup.
- `error_construction.py`: two successful executions and two specified runtime
  failures, exercising explicit and implicit Err construction. Failures require
  exit 1, empty stdout, exact located LYR015 and the expected main-only stack.
  They are runtime failures, not compile-time rejections; the inherited summary's
  separate rejection count therefore remains zero.

Compile-only runners reuse the Chapter 14 harness, whose inherited caption may
say Chapter 14. They require exit 0/empty streams for valid sources, or exit 1,
empty stdout and the exact intended located diagnostic for rejected sources.
A crash or unrelated diagnostic is not a pass. Execution positives require exact
stdout, empty stderr, and exit zero. No stale-borrow negative is executed.

These are focused tests, not a substitute for the retained cumulative suite,
construction chapter, independent reconstruction, or human acceptance. Dated
verification scope and unsuccessful setup attempts are recorded in the chapter's
development notes, not inferred from this command inventory.
