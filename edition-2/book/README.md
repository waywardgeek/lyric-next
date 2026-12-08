# Lyric

*An Evolving Programming Language for Superintelligence*

An Agentic Construction Codebook

Book 7 in The Singularity as It Happened

Edition 2 prepares construction of a Lyric compiler in Lyric from the accepted Edition 1 lessons. The [language specification](../../lyric-language-spec.md) defines the behavior; the book teaches its construction. The bounded chapter prose/diagram pass through Chapter 33 is complete. Grader migration and reconstruction have not been performed; see the [absorption record](../docs/absorption.md) for the current boundary.

Authoring collaboration follows the [recorded agreements](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/authoring.md).

## Edition 1 production history

The status sections below retain original implementation and acceptance records. Their commands, approvals, and verification receipts do not certify Edition 2 or authorize new work.

### Accepted Chapter 25 boundary

[Chapter 25 — Transferring Local Ownership](chapter-25.md) adds deterministic
transfer of a whole named local aggregate owner into an owning return or a
whole-global replacement. Later use requires whole-local reinitialization;
`copy` preserves the source. Borrowed aliases, parameters, projections and global
sources still require an explicit copy at these boundaries. No `move` keyword
or copy fallback is introduced.

The published focused matrix, retained checks, and one code and one text review
are complete at their recorded scope. The agent-run walkthrough passed, and Bill accepted the chapter and walkthrough.
A scoped local commit is authorized; no Chapter 25 student trial is
authorized or claimed. See the [grader contract](../graders/ch25/README.md) and
[development record](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch25-development.md) for exact evidence and limits.

## Accepted Chapter 24 boundary (historical)

[Chapter 24 — Explicit Copies and Default Borrowing](chapter-24.md) introduces
bounded, fixed-target borrowing for existing aggregate storage in ordinary local
bindings and parameters. Independent aggregate copying requires `copy`; fresh
aggregate owners remain owned and writable. Named aggregate returns and
whole-global replacements require explicit copying. At that accepted endpoint, named-owner transfer was deferred; Chapter 25
supersedes this boundary without adding a `move` keyword.

The reference checks and one code and text review are complete at their recorded
scope. The isolated student trial was stopped at Bill's direction and is not a
reconstruction pass. Bill has accepted Chapter 24 and its walkthrough and authorized the scoped local
chapter commit. See the
[development record](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/explicit-copy-fixit-plan.md) for exact evidence,
including targeted checks after the final native-argument correction.

In Edition 2, the borrowing and explicit-copy lessons from Chapters 24–25 have been relocated to their earlier construction points and exercises. Chapters 24–25 retain integration checks and historical evidence rather than instructing the builder to recreate superseded defaults. Public grader invocation and affected fixture migration remain chapter-entry work; historical passes do not verify the revised sequence.

## Current drafts

- [Chapter 30 — Structural Relationship Library](chapter-30.md): five maintained relationship structures, dense ArrayList swap removal, and distinct buffer-allocation and membership ownership.
- [Chapter 29 — Generic Classes and Structs](chapter-29.md): canonical nominal specialization, merged class contributions, concrete member discovery, and unchanged ownership semantics.

- [Chapter 27 — Optimization, execution contracts, and exact numerical primitives](chapter-27.md): accepted by Bill and committed as `3a9fd4a`; the measured Ryu follow-up is committed as `a7d0e56`. No new independent reviews or reconstruction trial were run.

- [Chapter 25 — Transferring Local Ownership](chapter-25.md): reference checks and both reviews complete; chapter and walkthrough human-accepted; scoped local commit authorized. No reconstruction trial authorized or claimed.
- [Chapter 26 — Making the Semantic Checker Navigable](chapter-26.md): expanded checker, IR, and emission simplification and final regression verification complete. The completed walkthrough and one code and one text review cover only the earlier checker slice. Bill accepted the expanded chapter text and walkthrough and authorized a local commit; no additional reviews or reconstruction trial authorized or claimed.

- [Chapter 24 — Explicit Copies and Default Borrowing](chapter-24.md): reference implementation and both reviews complete; isolated student trial stopped at Bill's direction. Chapter and walkthrough accepted by Bill; scoped local commit authorized.

- [Chapter 21 — Real floating-point values](chapter-21.md): accepted by Bill, including the walkthrough, and committed locally as `76165cc78b9c0f332965a1316d6ad9511a1b1b`. See the [development record](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch21-development.md) for reconstruction and later refinement evidence.
- [Chapter 22 — Typed byte-string formatting](chapter-22.md): reference focused and retained checks, one code review, one text review, and one clarification- and setup-assisted student reconstruction are complete. The student is stopped; its candidate has not replaced the reference. Agent-run walkthroughs and final print checks passed. Bill approved Chapter 22 and its walkthrough and authorized the scoped completion commit. Chapter 23 supplies static constant data and float-bit prerequisites; float formatting remains deferred to a separate integration chapter. See the [development record](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch22-development.md) for corrections and verification limits.

- [Chapter 23 — Static constant data and float bits](chapter-23.md): reference and retained checks, both reviews, and setup-assisted independent reconstruction are complete. Bill approved the chapter and walkthrough. See the [development record](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch23-development.md) for evidence and limits.

- [Preface](preface.md): Bill's author-voice draft on agentic codebooks, the two-edition/self-hosting plan, and the prospective connection to LLM training.
- [Chapter 0 — The Compiler We Will Build](chapter-00.md): student-facing orientation and exercises, accepted by Bill. No executable compiler work belongs to Chapter 0.
- [Chapter 1 — Read the Source Faithfully](chapter-01.md): accepted chapter for the working source-reader increment; Bill completed the walkthrough and fully accepted Chapter 1.

- [Chapter 2 — Recognize Tokens Without Parser Feedback](chapter-02.md): teaching for the verified Unicode and lexer increment; both independent reviews and an unassisted student reconstruction are complete. Bill reviewed and accepted Chapter 2.

- [Chapter 3 — Parse the Language](chapter-03.md): full-parser teaching and public tree contracts. Both independent reviews are incorporated. A fresh student passed all cumulative Debug/Release checks and the PEG comparison, with runtime setup assistance only. Bill has accepted Chapter 3 and closed it out.

- [Chapter 4 — Give the Program Meaning](chapter-04.md): teaching for the verified first semantic increment. Both configurations pass the 79 semantic cases and retained earlier suites. The single code and text reviews are incorporated. A fresh student passed all cumulative Debug/Release checks, the separate PEG comparison, and the scripted walkthrough without requirement clarification or implementation assistance. Bill has accepted Chapter 4 and closed it out.

- [Chapter 5 — Run the Program](chapter-05.md): reference C emission and execution implemented; 75 retained Chapter 5 cases pass in both configurations alongside retained checks. The scripted walkthrough is verified. The single code and text reviews are incorporated; fresh-student reconstruction passed all required cumulative checks, the separate PEG comparison, and the scripted walkthrough; Bill has accepted Chapter 5 and closed it out.

- [Chapter 6 — Expressions and Control Flow](chapter-06.md): expanded reference implementation and teaching complete through both reviews and fresh-student reconstruction. The reference and independent student each pass 250 Chapter 6 cases in both configurations, all retained checks, the separate PEG comparison, and the scripted walkthrough. The student needed runtime setup assistance only; Bill has accepted Chapter 6 and closed it out.

- [Chapter 7 — Arrays, Ownership, and Stable References](chapter-07.md): teaching for the implemented array and reference increment. The single code review is incorporated. All 102 Chapter 7 cases and retained earlier suites pass in Debug and Release, plus the separate 143-case PEG comparison and scripted walkthrough. The earlier 90-case sanitizer run passed. Both single reviews are incorporated; a fresh confined student independently passed all required cumulative checks, PEG143, and the scripted walkthrough without implementation assistance or grader changes. Bill has read and accepted Chapter 7 and reports running `make spin07`.

The historical completion results above predate the newly approved assertion
and capacity contracts. Their construction requirements are integrated into
Chapters 4–7 and their retained graders; successful frozen students have not
been rerun. Current verification is recorded in the development notes.

- [Chapter 16 — Loops without an iterator object](chapter-16.md): direct generator expansion and fixed-range copied/reference array iteration. Reviews, clarification-assisted reconstruction, the verified reference follow-up, and human approval of the prose and walkthrough are complete. See the [reconstruction record](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch16-reconstruction.md) for evidence and limits.

## Reference implementation in development

The [reference implementation](../compiler/README.md) implements strict
UTF-8 source inspection and the pinned source-character bans. Its [public graders](../graders/README.md)
pass 82/82 in Debug and Release on the development platform. The single code
review identified bounded driver/grader corrections, now incorporated and verified.
The single text review is complete and its documentation corrections incorporated.
Fresh-student reproduction passed all 82 cases in both Debug and Release without
implementation assistance. Bill subsequently ran `make spin01` and fully accepted
Chapter 1. Development decisions and
verification limits are recorded in [authoring notes](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch01-development.md).

Chapter 2 adds pinned NFC/XID processing and source-backed tokenization. Both
configurations pass 58 token cases, 99,826 NFC vectors, all-scalar XID checks, seven
Unicode-request rejection cases, and the retained Chapter 1 suite. The single code and text reviews are complete, with useful readability feedback
incorporated. A fresh confined student independently passed the same cumulative
checks in both configurations without clarification or implementation assistance.
The student also executed the walkthrough and supplementary lifecycle checks;
Bill subsequently reviewed and accepted Chapter 2 and confirmed running `make spin02`.
See [Chapter 2 development notes](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch02-development.md) for evidence limits.

## Chapter 13 reference status

[Maintained relationships and generated teardown](chapter-13.md) passes the corrected
cumulative Debug/Release target. The five PEG suites and scripted `spin13`
walkthrough passed at the earlier author milestone; they were not rerun after the
code-review corrections. The single code and text reviews are incorporated.
See [author verification](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch13-author-verification.md) for exact evidence.
Fresh isolated reconstruction passed every required cumulative Debug/Release
check, all five PEG suites, and spin13 in both layouts. The 306 public input files
were independently hash-verified; the student is stopped without a passing rerun.
See [reconstruction evidence](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch13-student-acceptance.md). Bill has accepted Chapter 13 and the `spin13` walkthrough and authorized a local commit. Pushing remains Bill's responsibility.
Chapter 13 is scalar-participant scoped; the [Chapter 14 patch plan](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch14-starting-plan.md)
records ordinary owning containers, distinct AoS/SoA handles, and safety closure.
The [accepted Chapter 14](chapter-14.md) has passed the author audit, post-migration
cumulative Debug/Release checks, and scripted walkthrough. Both independent reviews
and fresh isolated reconstruction are complete. Bill has approved the prose and `spin14`; commit permission remains separate. See the [reconstruction receipt](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch14-student-acceptance.md).

[Chapter 15 — Tagged values and patterns](chapter-15.md) is implemented and
accepted by Bill, including `make spin15`. The match-only reference passed
cumulative Debug/Release checks and focused cross-mode checks. The subsequent
removal of deferred syntax from both parsers passed parser regressions, PEG
comparison, and the full default Chapter 15 suite in Debug and Release; it did
not repeat the whole-book cumulative campaign. The code review preceded the
match-only reduction, and the text review preceded parser removal. Fresh student
reconstruction and rendered-page inspection remain unperformed. Borrowed-payload
patterns, `if let`, and `let-else` are deferred. See the
[acceptance record](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch15-acceptance.md).

## Agreed next increments

See [the next-increment roadmap](roadmap.md) for the approved Chapter 8 scope and the interfaces → multi-class interfaces → relationships dependency spine. It supersedes the broad sketch below where more specific.

- [Chapter 8 — Classes, Lifetimes, and Two Storage Layouts](chapter-08.md): reference implementation and teaching complete through the single code and text reviews and fresh independent reconstruction. Both configurations pass all retained checks, including 154 static class cases and 212 layout executions, plus allocation/ownership checks, PEG143, and the scripted walkthrough. The student received a grader correction and constructor-scope clarification, but no implementation assistance; see the [reconstruction report](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch08-student-report.md). Bill has read and accepted Chapter 8 and reports running `make spin08`.

Chapter 9 completes **explicit execution and ownership IR**. Chapter 10 adds
**composite types and canonical type identity**. Chapter 11 builds generic
specialization and compile-time type selection on that accepted foundation;
Chapter 12 adds multi-class interfaces. Chapter 5
stays where it is to provide early executable behavior. See the [design
record](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ir-interface-design.md) for the semantic-resolution/IR/C-emission
boundary. [Chapter 9 — Make Execution Explicit](chapter-09.md) now has a full
teaching chapter and an IR-only reference backend. Post-review cumulative
Debug/Release checks and corrected `make spin09` pass; sanitizer evidence predates
the review fixes. One code review, one text review, and fresh isolated reconstruction
are complete. The student passed all retained checks with setup-only assistance,
not implementation patches; see the [reconstruction record](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch09-reconstruction.md).
Bill has fully approved Chapters 9 and 10 after running `make spin09` and
`make spin10`. [Chapter 10 — Composite Types and Canonical Type Identity](chapter-10.md)
is complete through implementation, source-checked diagrams, the single code and
text reviews, and assisted independent reconstruction. The student passed every
applicable retained check in Debug and Release; see its
[acceptance receipt](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch10-student-acceptance.md).

[Chapter 11 — Generic Functions and Compile-Time Type Selection](chapter-11.md)
is complete through implementation, teaching, source-checked diagrams, and both
independent reviews. A fresh isolated student passed all retained Debug/Release
checks, four PEG comparisons, and the walkthrough, with toolchain setup assistance
and no author implementation edits. See the [acceptance receipt](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch11-student-acceptance.md)
and [development evidence](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch11-development.md). Bill has read and accepted
Chapter 11 and reports that `make spin11` passes. He authorized the scoped local
Chapter 11 commit; no push or later-chapter work is included.

[Chapter 12 — Multi-Class Interfaces](chapter-12.md) implements compile-time
participant contributions, independent labeled memberships, nullable handles,
and scalar object fields. Its single code and text reviews are incorporated.
The reference passed cumulative Debug/Release checks before a narrow admission
fix and focused checks afterward. The isolated student has passed the complete
33-runner suite in both configurations, all five PEG comparisons, and the
walkthrough. Runtime setup assistance was required; no author implementation
patches were supplied. Bill has accepted the Chapter 12 text and `spin12` walkthrough. See the [reference evidence](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch12-cumulative-verification.md)
and [student status](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch12-student-status.md). Chapter 12 requires explicit
link removal; automatic relationship-aware destruction is not implemented.

## Chapter 31 accepted

[Chapter 31 — Static capabilities](chapter-31.md) teaches the implemented
single-participant structural slice and standard primitive contracts. Its short
focused graders and author walkthrough pass. Single code/text reviews are complete,
and Bill accepted the chapter and walkthrough. Student reconstruction and broader
regression remain unperformed; see
[the development record](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch31-development.md). Chapters 29 and 30 are
accepted; Chapter 30 includes Bill's walkthrough acceptance.

## Chapter 32 ready for human walkthrough

[Chapter 32](chapter-32.md) teaches unordered HashIndex and genuine Dict, including
model diagrams and an automatically executed Take it for a Spin. One consolidated
code review and one text review are complete, with justified corrections applied.
The current short Chapter 32 checks pass: 24 execution cases at native O0/O2,
20 compile refusals, and two separate argument-dependency model observations.
The published [grader contract](../graders/ch32/README.md) explains the commands.
Ordered hashing is explicitly deferred to executable relationship composition.
Human walkthrough/acceptance remains pending. Local commits `04712abd` and
`00b23a7` record Chapter 32 and its full campaign closeout; no student reconstruction
was performed. See [the development record](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch32-development.md).

## Chapter 33 draft: create-only classes and Sym

[Chapter 33](chapter-33.md) teaches the third lifetime policy and exact-byte
interning through the ordinary HashIndex library. Its
[public graders](../graders/ch33/README.md) cover policy, literals, effects and
representations. The published walkthrough has been executed by Cadence, not yet
accepted by Bill. Both one-time reviews are complete; source-checked corrections
and review limitations are recorded in the development notes. Cumulative
verification of this changed compiler remains pending; no student reconstruction
is authorized.

## Future chapters

The [current ordered plan](roadmap.md#future-chapter-sequence--current-planning-order)
now covers Chapter 14 safety closure; tagged unions and matching; generators;
modules and packages (Chapter 17); globals, default values, and program lifetime
(Chapter 18; [development notes](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch18-development.md)); relation declarations; library foundations and Result/Status;
standard-library relationships and Sym; generic classes demonstrated by Dict;
floating-point values and operations; practical I/O and formatting; guided
self-hosting and crossover; reusable graph-library mapping; and finally dynamic
class extensions. Graph-library mapping is not a self-hosting prerequisite.
Later chapter numbers remain provisional.
Edition 1 and its C# compiler remain maintainable foundations during the Lyric
reconstruction: add or revise chapters when concrete gaps emerge, rather than
rush self-hosting through architectural workarounds. Variadics are deferred.

## Earlier broad construction sketch

The ordered future plan above supersedes this historical high-level sketch.

This is the requested planning sketch, not a fixed chapter contract. Chapters 0 through 12 have been drafted. Each later increment will be agreed with Bill, pair-programmed with independent graders, then taught from demonstrated experience; experiments may change the sequence.

1. **Read characters and report errors.** Establish the executable foundation, character parsing, and the error interface together. Independent positive and negative graders must test successful output and illegal-input diagnostics. Demonstrate Common declarations, functional implementations, complete relationships, and cleanup in this small slice.
2. **Recognize tokens.** Build on Chapter 1’s UTF-8 validation and source locations to recognize lexical elements and enforce identifier rules. Settle remaining relevant lexical questions before treating this slice as complete.
3. **Parse the full current grammar.** Build the shared syntax tree, follow PEG ordered choices, and verify recognition, tree structure, diagnostics, and cleanup. Later chapters will add resolution, type checking, and C emission incrementally; parsing a construct does not implement its semantics.
4. **Resolve names and check the first programs.** Chapter 4 builds scopes, symbols, typed facts, calls, contextual integer arithmetic, local initialization, and statement-branch joins. Chapter 5 adds C emission and execution, and Chapter 6 expands integer expressions and control flow.
5. **Extend the language's central model.** Add the required type/declaration forms, logical packages, complete relation bindings, construction/destruction, value operations, generics, and multi-class interfaces in bounded chapters. The actual dependency order is development work, not settled by this list.
6. **Demonstrate lifetime and generator safety.** Develop the separate checker design alongside accepted/rejected examples for stable borrows, cross-call effects, counted releases, and ordinary generator suspension/cleanup. Introduce checks with the features they protect, not as an optional final pass after unsafe object programs are already accepted.
7. **Make the compiler-oriented library usable.** Adapt the retained stdlib design, verify collision handling and cleanup, and supply the file/process operations the compiler needs. Keep source-level contracts distinct from runtime/native boundaries.
8. **Subsequent execution and self-hosting.** Follow the edition strategy in the [Preface](preface.md). Run shared conformance checks and establish controlled repeated-stage/fixed-point evidence. Preserve the architecture through the rewrite; translating output alone is insufficient. This is a later execution milestone, not a requirement to finish a Lyric port before the first book exists.
9. **Human use and crossover.** Exercise the result on real tasks. Record every correction and its reason in crossover teaching, then repair the construction chapters that should have prevented it before another full execution.

Several items will require more than one chapter; others may combine or move earlier. Concurrency, shared-library unloading, escaping closures, and broad library expansion are not proposed prerequisites for the first single-threaded self-hosting milestone.

## Working method

Pair-program each solution and independent graders first, explaining decisions, ownership, failures, and checks. Focus testing on those graders; additional tests and probes are welcome when they improve confidence or development speed. Extract small shared grader helpers as actual repetition warrants. Then write the TL;DR, plain-language teaching, and exercises from demonstrated experience. Graders and fixtures are readable by students but not student-editable; existing target solutions are off-limits. Students may write diagnostic tests, but only designated graders carry forward across executions. Chapter completion includes all retained checks through that chapter and its applicable chapter-only checks. Finish the applicable one-code-review, one-text-review, fresh-student, and human-acceptance sequence before advancing an accepted chapter. Include concrete Take it for a Spin steps; document checks and agent demonstrations do not substitute for human use.

No future chapter, compiler implementation, external dependency installation, or public release is authorized merely by its appearance in this planning sketch.

## Build the PDF locally

From the repository root:

```sh
make book
make book-print-test
```

The PDF is written to `book/build/An Evolving Programming Language for Superintelligence.pdf`. `make book-pdf` is an
alias for the same build. Each build assembles the current Preface and numbered
chapters afresh and copies their SVG figures; no stale assembled manuscript is
used. `book/build/` contains disposable local publication output, not source.

The local pipeline is adapted from Ensemble's book scripts. It requires existing
Pandoc, Google Chrome (the macOS application), Poppler (`pdftotext` and `pdfinfo`),
and Python with PyMuPDF. `BOOK_PYTHON` defaults to `python3.13`, the installed Python
with PyMuPDF on the development machine; override it for another environment:

```sh
make book BOOK_PYTHON=/path/to/python
```

For this development machine, ignored `.book-tools.mk` selects the existing Node
and Playwright paths because direct Chrome CLI teardown fails. Other machines
can supply the environment overrides below or their own `.book-tools.mk`.

No packages are installed. Chrome runs headlessly with a temporary private profile,
not the reader's browser session. An optional controlled renderer uses an existing
Playwright installation, with no downloads:

```sh
BOOK_NODE=/path/to/node BOOK_PLAYWRIGHT_MODULE=/path/to/playwright make book
```

The 7×10-inch PDF retains ten-point body and code text. Title, dedication and
contents are unnumbered; the Preface starts at Roman i; Chapter 0 starts Arabic
page 1 on a right-hand physical page. The builder measures pagination before
stamping contents references and footers, then verifies the saved PDF labels,
links, footer clearance and text sizes. Diagram colors are preserved. The reading PDF prepends `book/cover.png`, while
the separate print-interior PDF starts with the title page. Cover insertion
preserves and checks the interior's page labels and navigation links.

The cover master is a 3× Lanczos enlargement of the approved generated artwork:
3147×4497 pixels, approximately 450 PPI at 7×10 inches. Upscaling preserves the
composition but does not create original detail. This is front-cover art, not a
KDP hardcover wrap; final spine, hinge and wrap dimensions require the KDP template
for the selected paper and final page count.

`make diagrams DOTNET=/path/to/dotnet` regenerates the source-checked diagrams
separately when Common declarations change. Building a PDF does not compile the
Lyric compiler, certify its behavior, publish the book, or commit generated files.

- [Chapter 28 — Standard-library floating-point formatting](chapter-28.md): accepted by Bill after chapter review and walkthrough; focused checks passed. Broader regression and renewed performance verification continue in the background and are not yet certified. See [development notes](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch28-development.md).
