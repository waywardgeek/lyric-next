# Lyric — Edition 2 absorption restart

This edition teaches construction of the Lyric self-hosting compiler. Its initial book and grader files are restored from `6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd`; `docs/origin-manifest.json` records their identities.

## Preparation status

The completed bounded absorption pass moved demonstrated later lessons and accepted fixes to their construction points, updating teaching and exercises while preserving the agreed behavior. The next activity is chapter-entry setup and reference-assisted construction under the agreement below, not another speculative preparation campaign.

Already approved designs, including `f32`/`f64` foreign signatures, may be integrated at their appropriate teaching points. Approval is not an implementation or verification claim. Any other expansion requires Bill's agreement first. Do not introduce new student gates, preparatory proof campaigns, or mandatory infrastructure merely because one implementation used it.

Preparation is not execution evidence. Graders remain the copied originals; migrate them at chapter entry to the agreed contracts. Fresh Chapter 1 execution is recorded below; historical commands and results do not verify it.

The prior draft and review are preserved privately. They are reference material, not active requirements. Baseline restoration and the restarted bounded prose/diagram pass through Chapters 00–33 are complete. The detailed record is in `docs/absorption.md`. This is not a claim of exhaustive source coverage or execution readiness; grader migration, reconstruction, and Edition 2 human walkthrough acceptance remain unperformed.

## Execution agreement

Cadence personally implements and orchestrates with Bill, using the project-local
skills and the existing book and public graders. The fresh implementation lives
in `edition-2/src`; no retired candidate or disposable experiment code is reused.
This is reference-assisted construction, not blind reconstruction. Original C#
is useful for algorithms and behavior, not a mandate to translate its containers.

Bill initially authorized work through Chapter 3, then Chapter 4 and its cleanup.
He subsequently authorized autonomous completion and C# comparison through Chapter 5
while resting. Bill subsequently authorized Chapter 6; the current boundary is
to stop before Chapter 7.
Consequential design questions and bootstrap/language changes require discussion.
Each chapter includes applicable checks and a personal C# comparison of size,
efficiency and readability before a scoped local commit and advancement. Passing
tests alone does not establish a good model. No publication or installation follows.

Use newline-terminated Lyric statements without redundant trailing semicolons.
Keep separators when multiple constructs share a line, and preserve required
semicolons inside generated C or other literal data. Generator templates follow
the same Lyric style so regeneration does not restore unnecessary punctuation.

From the repository root, select the approved existing bootstrap and runtime
recorded in `edition-2/docs/ch01-implementation-review.md`:

```sh
export LYRIC_BOOTSTRAP=/absolute/path/to/approved/Lyric.dll
export DOTNET=/absolute/path/to/dotnet
OPT=0 sh edition-2/build.sh
OPT=2 sh edition-2/build.sh
python3 edition-2/graders/ch01/grade.py -- ./edition-2/build/O0/lyric
python3 edition-2/graders/ch01/grade.py -- ./edition-2/build/O2/lyric
python3 edition-2/graders/ch01/check_comparisons.py
```

The script never rebuilds the bootstrap. It links the matching standard-library
native file implementation using its generated header. O0 and O2 are native
optimization settings; language safety remains enabled in both. Generated files
stay under ignored `edition-2/build`. Both builds pass all 82 cases and the grader
comparison self-check passes. Human walkthrough execution is not claimed.

The skills are repository files, not automatically active host instructions.
Original pilot results remain historical, not evidence for this fresh compiler.
The Chapter 1 implementation review records inputs, failures, final results and
the loading-cost difference accepted with Bill; measured speed parity is not claimed.

## Fresh Chapter 2 execution

Source, token and Unicode inspection are implemented. Both safe native builds pass
58 token cases, 99,826 NFC vectors, 1,112,064 scalar classifications, seven malformed
requests, and the retained 82 source cases. The comparison self-check also passes.
Run `graders/ch02/tokens.py` and `graders/ch02/unicode.py` with `--` followed by the
compiler path, as for the source grader. See
[`docs/ch02-implementation-review.md`](docs/ch02-implementation-review.md) for the
complete source/reference review, size differences, cost analysis and failures.
No retired candidate code or grader changes were used in this increment.

## Fresh Chapter 3 execution

Both safe native builds pass recognition 165/165, trees 74/74 and boundaries 7/7,
plus the retained source, token and Unicode suites. The comparison self-check and
independent PEG comparison against all 165 chapter fixtures pass. Counted syntax
nodes use value-only rollback checkpoints and iterative inspection. Generated
counted cleanup is recursive: the 4,000-term fixture passes, not an unlimited-depth
claim. See [`docs/ch03-implementation-review.md`](docs/ch03-implementation-review.md)
for source comparison and verification limits. The human walkthrough is unperformed;
that completed execution stopped before Chapter 4; the later authorization is
recorded in the Chapter 4 section below.

See the follow-up [`Result/? audit`](docs/ch03-result-propagation-review.md) for
the verified error-propagation refactor: 293 fewer lines and unchanged current
chapter/retained checks, with explicit depth-bookkeeping lessons.

## Historical author evidence

Edition 2 does not duplicate Edition 1 author notes, reviews, or execution logs.
Historical citations point to the original revision
`6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd`; their target files were checked against the retained Git baseline, not fetched from the remote. The history is also available locally, for example:

```sh
git show 6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd:book/notes/ch32-development.md
```

`docs/origin-manifest.json` records the initial 1,206-file copy, not the current
trimmed tree. Public graders and their fixtures remain in Edition 2 for
chapter-entry migration; historical receipts are not executable acceptance inputs.

### Chapter 3 construction cleanup

The four bounded follow-up upgrades consolidate required identifiers and
single-child wrappers, avoid the discarded `for ref` parent allocation, and
centralize statement spans. The implementation is now 2,498 lines in the same
parser/model/inspection scope (previously 2,553; original C# 1,872). Both native
optimizations pass all retained checks. Disposable full-span inspectors also
preserve all spans across 76 inputs, with seven independently calculated statement
spans checked. See [the comparison and verification record](docs/ch03-four-upgrades-review.md)
for the bootstrap limitation, exact scope, commands and unmeasured costs.

A subsequent [failure and identical-grammar cleanup](docs/ch03-error-cleanup-review.md)
consolidates error reporting, shares relationship argument parsing, and reuses the
single-child helper for function-type results. The current comparison total is
**2,470 lines** (parser2,134 + support336), 28 fewer than the four-upgrade milestone.
Both optimization levels pass all retained suites; 170 before/after diagnostic
comparisons match exactly. No further parser abstraction is planned from this pass.

### Chapter 4 local execution

Chapter 4 adds silent `--check` and `--check-library` after normal source validation,
tokenization and parsing. The scalar checker uses canonical permanent types,
scope-owned symbols, counted facts and two-parent identifier bindings. Direct node
scratch and per-symbol boolean frames replace the retired temporary work graphs.

O0/O2 semantic 82 and retained source/token/Unicode/parser checks passed, with the
explicit PEG 165 corpus and comparison self-check. Two review corrections—pruned
scratch cleanup and fresh-analysis fact invalidation—then passed semantic 82 at both
optimizations; a disposable real-driver recheck covered success and failure lifecycle.
See [the review](docs/ch04-implementation-review.md) for exact evidence, comparison
scope and limits. Human walkthrough and measured speed parity are not established.
Chapter 5 is not authorized by this completion.

## Chapter 5 completion

The fresh compiler now supports `--emit-c`: checked scalar programs become
self-contained C with ordered temporaries, checked arithmetic, length-bearing
byte strings, and active runtime traces. Both compiler optimizations pass the
80-case runtime grader (each generated program tested at C O0 and O2), plus the
82-case semantic suite in Chapter 5 mode. Retained source/token/Unicode/parser
checks, comparison self-check, and explicit PEG165 also passed; the detailed
record distinguishes the full campaign from the final emission-only follow-up.

See [`docs/ch05-implementation-review.md`](docs/ch05-implementation-review.md) for
ownership, failed attempts, source/C# comparison, and verification limits. No fair
same-Chapter-5 C# snapshot or measured speed parity is claimed. Human walkthrough
and self-compilation remain unperformed. Stop before Chapter 6.
