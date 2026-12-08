# Explicit copying and bounded borrowing: public checks

These Python graders accept an independently supplied compiler. They do not use a
reference implementation as a fallback. Run commands from the repository root.
Prerequisites: Python 3, the .NET runtime needed by the supplied compiler, a working
C compiler for execution/allocation checks, and the candidate's standard library
beside its compiler output. Syntax recognition additionally uses the project's
existing Node/Peggy setup; do not download tools merely to run these checks.

Set these to absolute paths (the compiler may be invoked from temporary directories):

```sh
DOTNET=/absolute/path/to/dotnet
COMPILER=/absolute/path/to/candidate/Lyric.dll
```

## Retained inventory

Every named case in the following scripts is retained. Its stable identifier is
`fixit-copy/<script stem>/<case name>`; the dictionaries/lists in the scripts are
public fixtures, not hidden requirements.

- `explicit_copy.py`: recursive independence, selected fields, contextual types,
  and once-only evaluation.
- `local_borrow.py`: fixed-target aliases and write-through replacement, writable
  fresh/copied owners, cheap scalar observations, unchanged scalar value behavior.
- `local_borrow_safety.py`: readonly admission and lifetime invalidation, including
  references contained in temporary aggregates and callee effects.
- `parameters.py`: ordinary/generic/split/method capture, evaluation order, fresh
  owners, call-end finalization, and survival of named caller-owned arguments.
- `generator_borrow.py`: explicit/default aggregate captures, consumer effects,
  and fresh owners retained across yields until expansion exit.
- `owned_boundaries.py`: owned return/global boundaries, including structs, tuples,
  and qualified globals. Chapter 25 permits transfer of whole local owners;
  borrowed and partial sources still require explicit copy. Fresh expressions and
  explicit copies remain accepted.
- `local_allocations.py`: differential generated-C allocator observations for
  aliases, scalar reads, length, ordinary calls, and generator captures. Explicit
  copy is the positive allocation control. Each comparison runs at C `-O0` and
  `-O2`; these are not timing, process-memory, or universal leak-freedom tests.
- `syntax.json`: each fixture `id` is a retained recognition case for the `copy`
  prefix and reserved identifier. Recognition alone proves no ownership behavior.

## Commands and pass conditions

```sh
set -e
for grader in explicit_copy local_borrow local_borrow_safety parameters generator_borrow owned_boundaries; do
    python3 "graders/fixit-copy/$grader.py" "$DOTNET" "$COMPILER"
done
python3 graders/fixit-copy/local_allocations.py "$DOTNET" "$COMPILER"
python3 graders/fixit-copy/local_allocations.py "$DOTNET" "$COMPILER" --soa
python3 graders/fixit-copy/local_allocations.py "$DOTNET" "$COMPILER" --debug
python3 graders/fixit-copy/local_allocations.py "$DOTNET" "$COMPILER" --soa --debug
python3 graders/ch03/recognition.py --fixtures graders/fixit-copy/syntax.json -- "$DOTNET" "$COMPILER"
LYRIC_CANDIDATE_ROOT="$CANDIDATE" DOTNET="$DOTNET" node tools/peg/test.mjs graders/fixit-copy/syntax.json
```

Every command must exit 0 and complete all of its cases. The execution scripts use
the public Chapter 5 runner: inspect `graders/ch05/run.py` for the exact invocation,
C compilation, stdout-byte comparisons, and failure reporting. Expected bytes are
published alongside each source case. Do not normalize program output to hide a
mismatch. A compiler or native crash is not a successful execution.

The safety grader requires compiler exit 1, empty stdout, and the case's diagnostic
code located at the fixture path. The owned-boundary grader additionally requires
`Existing aggregate storage requires explicit 'copy'.` for rejected cases; positive
cases require exit 0 with empty stdout and stderr. A library diagnostic, timeout,
unrelated exception, or arbitrary nonzero exit does not satisfy these contracts.

The allocation grader instruments real generated allocation/release calls. It
compares each borrowed observation with its owner-only control and requires the
explicit-copy control to add allocation and release activity. Its source publishes
all comparisons; observed counts are evidence for these programs, not a language
promise of a fixed allocator-call count for every implementation.

Scripts create disposable temporary directories and clean them up. They compile
and execute only their synthetic fixtures, with no network, credentials, or
installation steps. Keep the compiler and grader inputs unchanged during a run.

## Scope and remaining work

This focused suite supplements, not replaces, retained earlier-chapter graders.
The wider migration, construction teaching, independent reviews, fresh student
trial, and human walkthrough are separate completion obligations. Historical
construction chapters await absorption of the fix-it. Passing these commands is
not a claim that those obligations are complete.

## Retained regression entry point

`regressions.json` is the visible command inventory; `regressions.py` only expands
paths and invokes those existing graders serially. It does not build the compiler
or change comparison rules. `--candidate` supplies the implementation source root
and its already-built Debug/Release DLLs with adjacent standard libraries. The
public scripts and fixtures are selected relative to this README, not copied from
the candidate. Keep the public tree read-only during reconstruction. Existing model
observers create disposable probe projects; they require the candidate source tree.

Prerequisites are the same .NET SDK, Python, C compiler, Node and locally prepared
Peggy dependency used by the chapter graders. No command installs dependencies.
The PEG harness selects both the candidate grammar and lexer through
`LYRIC_CANDIDATE_ROOT`, set by this runner; ordinary direct harness invocations keep
their existing checkout default. The host must permit execution of the public
Node tooling. A sandbox setup failure is not a parser pass.

From the public repository root, after building both candidate configurations:

```sh
PUBLIC="$PWD"
CANDIDATE=/absolute/path/to/candidate
DOTNET=/absolute/path/to/dotnet
RESULTS=/absolute/path/to/new-regression-results
for suite in focused later layouts model-syntax; do
  python3 "$PUBLIC/graders/fixit-copy/regressions.py" \
    --candidate "$CANDIDATE" --dotnet "$DOTNET" \
    --suite "$suite" --output "$RESULTS/$suite" || exit "$?"
done
```

Use `--plan` instead of `--output ...` to inspect a suite without running it.
Each output directory must be absent; previous evidence is never overwritten.
The runner records each command, exit code and merged log in `results.json` and
numbered logs. `complete` means all commands were attempted; success additionally
requires `passed: true` and every exit code zero. A failed process is not treated as
a passing negative fixture. Individual graders check intended negative diagnostics.
The runner does not independently hash inputs: freeze the public/candidate inputs
and record their revisions or hashes around an acceptance campaign.

The inventory is intentionally partitioned:

- `focused`: 23 commands, both compiler configurations, focused syntax and behavior,
  allocation checks in four layouts (each at C O0/O2), and the fix-it PEG fixtures.
- `later`: 114 commands, 57 per configuration across Chapters 16–23. Some native/I/O
  graders cover layouts internally; otherwise these are default-layout invocations.
- `layouts`: 112 supplemental commands: three nondefault layouts for 17 runners per
  configuration, eight unsafe Err(OK) guards and two Status layout checks. These
  supplement, rather than replace, `later`.
- `model-syntax`: 39 commands: 14 source-model observers, 12 handwritten syntax
  checks and 13 PEG suites, including retained earlier grammar fixtures.

The existing `make test` remains the cumulative Chapters 1–15 entry point and is
also required; these four suites do not replace it. Run it in the candidate root
with the public Makefile and grader tree supplied read-only at their documented
relative locations, using `make test DOTNET="$DOTNET"`. It builds both configurations.
A separate public-grader tree can be mounted or linked as `candidate/graders`; this
is setup, not permission for a student to modify graders. Preserve all receipts.
Behavioral checks are retained; no fixture is weakened or reclassified by this
inventory. Reviews, independent reconstruction and human use remain distinct.
