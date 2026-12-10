# Chapter 3 implementation review

This is the initial Chapter 3 snapshot at `19b7663`. The subsequent
[`Result/? refactor and measured audit`](ch03-result-propagation-review.md)
supersede its current-source counts and manual-propagation conclusions while
preserving this original evidence.

## Scope and provenance

Fresh personal, reference-assisted construction in `edition-2/src`; no code reused
from the retired Lyric candidate. Original C# comparison revision:
`7d01a3f0585d217b4d975325f154e43a1562a88d`. Reviewed its complete parser (1,479
lines), model (181) and syntax support (212), alongside all new handwritten
parser/model/inspection code and driver/source integration. The prior two chapter
commits remain the implementation baseline.

Approved bootstrap DLL SHA-256:
`98ea1a44bc4a3ae42d9d6b37234b40721a09fafbc1e25adf62848be17e355f08`.
No bootstrap or language changes were made for this chapter.

## Model, algorithms and lifetime

SyntaxNode is a counted value class. SourceFile holds only the accepted root;
counted locals hold detached drafts. Ordered doubly linked refs child membership
retains each child once. Parent/sibling links are structural, not retaining.
Nodes store spans rather than source handles; inspection requires a live source.
This avoids both a source/tree cycle and an allocation/attempt ownership graph.

Checkpoint values save cursor, half-close state for `>>`, and recoverable errors.
Resource failures remain sticky. Rejected alternatives restore the checkpoint;
local drafts release normally. Attach speculative drafts only after success, not
to a preexisting tree that would need structural undo. Root publication requires
EOF; a failed parse never publishes a partial tree.

Precedence parsing folds left chains iteratively and recursively parses tighter
right operands. Type parsing shares the general grammar with generic arguments;
cast targets suppress only top-level union parsing. Header context prevents a
following body brace from being consumed as a record literal. Newline ownership,
separator rollback before absent `else`, and contextual declaration modifiers are
explicit. No map/set translation, ordinal registry or pending-work graph is used.

Full spans are distinct from text anchors. Production starts are captured before
syntax; consumed-end uses the previous token, or the first byte of a half-closed
`>>`. Empty wrappers have zero-width spans. Composite nodes include delimiters,
while name/operator text remains narrow. Public tree JSON does not expose full
spans: the span evidence is source review, not direct fixture observation.

Serialization walks first-child/next-sibling/parent links iteratively and stops
at its own root, without a node stack. Generated last-reference destruction is
NOT iterative: release calls destroy, whose child removal can recursively release
another node. The existing 4,000-term boundary passes, including cleanup in that
scenario. This is not stack-independent or unlimited-depth destruction. The
accepted response is accurate teaching, not a parser teardown graph or unapproved
bootstrap repair.

## Comparison: size, cost and readability

Current parser sources total 2,523 physical lines; shared syntax vocabulary 145,
inspection 167 and node construction 11: 2,846 versus 1,872 across the three C#
reference files. This is not size parity, nor a perfectly matched responsibility
count. The reference predates package/import and current symbol/create_only forms,
contains retired binding-else/if-let/relation-body syntax, and stores text anchors
rather than this chapter's full spans. Lyric also spells out error propagation,
byte-oriented output and kind names. Comments and multiline layout are included.
These distinctions explain responsibilities, not a claim that every extra line
is unavoidable.

The review considered consolidating repetitive failure handling and shrinking
wrapper construction. Direct routines were retained: they expose grammar order,
checkpoint restoration and span boundaries without callbacks, dispatch layers or
hidden ownership effects. Shared type/constraint/function routines already avoid
duplicate grammars. Forty-one compact control-flow bodies were expanded for
teaching readability. An unreachable relation visibility append was removed.
This implementation is satisfactory for the agreed chapter, despite greater
source size; future changes should preserve the direct model rather than restore
arena bookkeeping merely to resemble C#.

Both parsers use recursive descent, precedence folds and speculative record/closure
parsing. Counting eliminates allocation-ledger rollback but adds retain/release
traffic; failed alternatives can allocate drafts in either implementation.
Iterative serialization avoids the reference writer's native recursive traversal.
No measured speed parity, allocation-count parity or general leak proof is claimed.
There is no new benchmark gate. The native recursive cleanup limitation remains
explicit rather than disguised as a solved performance/lifetime property.

## Verification and corrections

Saved receipts: `build/ch03/final01` (ignored local build evidence).
Each stage has `.command`, `.status`, `.stdout`, `.stderr`. Script `run.sh` builds
with the approved bootstrap and `OPT=0`, then `OPT=2`. Every stage status is zero
and every saved stderr is empty, independently inspected after completion.

For each executable `build/O0/lyric` and `build/O2/lyric`:

- `python3 graders/ch01/grade.py -- EXECUTABLE`: 82/82.
- `python3 graders/ch02/tokens.py -- EXECUTABLE`: 58/58.
- `python3 graders/ch02/unicode.py -- EXECUTABLE`: 99,826 NFC vectors,
  1,112,064 scalars and seven malformed-request cases.
- `python3 graders/ch03/recognition.py -- EXECUTABLE`: 165/165.
- `python3 graders/ch03/trees.py -- EXECUTABLE`: 74/74.
- `python3 graders/ch03/boundaries.py -- EXECUTABLE`: 7/7.

`python3 graders/ch01/check_comparisons.py` passed. Independent PEG verification:

```sh
NODE_PATH=/Users/bill/projects/lyric-next/tools/peg/node_modules \
LYRIC_CANDIDATE_ROOT=/Users/bill/projects/lyric-next \
LYRIC_LEXER_COMMAND='["/Users/bill/projects/lyric-next/edition-2/build/O2/lyric"]' \
node tools/peg/test.mjs graders/ch03/cases.json
```

Passed 165 fixtures, using the existing offline dependency; no download. The first
campaign invoked the adapter without the corpus and passed its default 50 cases.
That did not satisfy the chapter comparison; the explicit `peg-chapter` stage
corrected the invocation without rebuilding or replaying already-passing suites.

Original 72 tree cases were preserved; new symbol-child/create_only cases failed
against the earlier implementation (72/74), then passed after targeted fixes.
Recognition gained create_only coverage (164 to 165). No expected output was
weakened to match an implementation defect. Existing relation negatives masked
an obsolete optional-body branch: source review removed it, and a focused check
accepted the bodyless form while rejecting `{}` with LYC201. A few negative
examples cannot establish the absence of a stale grammar branch.

Earlier failed incremental builds and partial grader passes remain in build
receipts. The readability01 build failed LYC201 after putting opening braces on
new lines. Readability02 restored same-line headers with multiline bodies and
compiled successfully. Lyric newlines are not universally syntax-neutral. Final
campaign uses the corrected source. Guarded documentation edits also refused
stale anchors without writing; exact bounded reads enabled the narrow correction.

## Completion boundaries

Automated Chapter 3 behavior and retained regressions pass at both optimizations.
Source review and teaching reconciliation are complete for this increment.
Human walkthrough is unperformed. No self-compilation, fixed point, measured
performance parity, installation or publication is claimed. Stop before Chapter 4.
