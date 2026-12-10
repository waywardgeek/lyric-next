# Chapter 3: Result propagation and source-size audit

## Scope and inputs

Bill requested explicit `?` guidance in the cheat sheet and Introducing Lyric,
then a parser refactor and a new source comparison. This is a maintenance increment
on Chapter 3, not Chapter 4 work. Baseline: local commit
`19b76631ee92543cedf1ff66ea1e1ffd034c8224`. C# reference remains
`7d01a3f0585d217b4d975325f154e43a1562a88d`; parser/model/support extracts were checked
byte-for-byte against their committed originals. No retired candidate reuse,
bootstrap change, grader change or language change.

## Design

Node-producing parser routines now return `Result<SyntaxNode>`. Required child
parses use postfix `?`, yielding a nonnullable counted node. Required punctuation
uses `parse_expect(...) -> Result<unit>` and propagates with `?`. Token-recognition
predicates remain boolean: ordinary nonmatches are not errors. Optional generic
lookahead returns `Result<SyntaxNode?>`: `Ok(null)` means absent, while `Err` is a
real failure. Other nullable fields/locals retain their genuine optional role.

ParseState remains authoritative for diagnostic code, source position and message.
Propagated Status carries only the derived recovery category (InvalidArgument or
ResourceExhausted), with an empty message; the refactor does not duplicate rich
mutable diagnostics. Ordered-choice sites explicitly match results, restore their
value checkpoint for ordinary failure, and propagate resource failure. Detached
counted drafts still release normally; no attempt graph or new ownership objects.

Depth-owning wrappers must capture an inner result, decrement depth, then return
or unwrap it. The expression fold was separated from its depth wrapper so ordinary
child calls can use `?` without skipping bookkeeping. Pattern parsing unwraps its
saved result only after decrementing, then finalizes its successful span.

## Measured size

Count complete physical lines in the same files before and after. Model/support
means shared syntax vocabulary, node construction and inspection—not the entire
compiler. Blank/comment/brace counts are source-accounting heuristics, not AST or
runtime complexity measurements.

| Scope | Before | After | C# reference |
| --- | ---: | ---: | ---: |
| Parser | 2,523 | 2,230 | 1,479 |
| Model/construction/inspection | 323 | 323 | 393 |
| Total | 2,846 | 2,553 | 1,872 |

The refactor removes **293 lines**, 10.3% of the Lyric total and 30.1% of its original
974-line excess. Remaining excess is **681 lines, 36.4%**, not size parity.

Removing blank, comment-only and brace-only lines leaves parser counts 1,858 before,
1,658 after, versus C# 867. Adding support gives 2,148 before, 1,948 after, versus
C# 1,112. This measure weights a compound C# construction expression as one line,
so it is not a fair count of semantic operations. It does rule out formatting as
the primary explanation. No dense layout was introduced to manufacture savings.

Propagation sites (`?;`) increased from zero to 144. Explicit `return null` statements
fell from 184 to zero. Null-condition lines fell from 106 to 15; remaining tests
represent optional syntax, nullable root publication or end-token navigation.
These counts describe code patterns; they are not independent additive savings.

Matched routine physical lines (scope differences still apply):

| Routine | Before | After | C# |
| --- | ---: | ---: | ---: |
| Function | 95 | 69 | 66 |
| Closure | 52 | 35 | 27 |
| Central statement | 134 | 111 | 63 |
| Type arguments | 23 | 17 | 22 |
| Type parameters | 35 | 29 | 22 |

The function result is particularly informative: most of its earlier expansion
was the manual failure convention, not a larger grammar algorithm. Type arguments
are now smaller than the reference; expansion is not uniform across routines.

## What still explains extra source—and what does not

- Full syntactic spans are additional behavior: C# primarily stores text anchors.
  Lyric captures production starts, handles consumed ends including half of `>>`,
  finalizes composites and retains separate narrow text spans. These operations
  remain visible rather than guessed from children after parsing.
- C# uses compact node helpers and nested throwing calls. Lyric explicitly obtains
  children, constructs parents, attaches children and finalizes spans. Counting is
  not itself a justification for every repeated construction sequence.
- Named byte-token constants, explicit cursor operations and source/state arguments
  add source compared with C# literal tests and implicit receiver access.
- Grammar scope cuts both ways. Lyric has current package/import, symbol-child and
  create_only behavior; this C# revision also contains adapters/implementations and
  retired syntax not implemented here. “Newer grammar” is not a sufficient blanket
  explanation for the larger file count.
- The counted model and serializer are not the raw-line source of expansion: those
  files remain 70 lines smaller in aggregate. There is no allocation ledger,
  speculative ownership graph, ordinal lookup or second parser implementation.

The original completion review identified plausible causes without measuring their
contribution adequately. This refactor proves a major portion was avoidable by
using an existing language facility. Remaining improvement candidates are common
statement-span finalization and repeated construction mechanics, not hiding code
on fewer lines or adding a general parser framework. No further rewrite is claimed
by this report.

## Cost and readability

Algorithms and token/child ordering remain unchanged: recursive descent, iterative
precedence folds, explicit speculative recovery and iterative tree inspection.
Result wrapping/unwrapping replaces nullable returns and manual guards. Counted
payloads still retain/release; statuses carry no copied diagnostic text. Source
inspection alone does not establish whether emitted aggregate/retain work is faster
or slower, and no speed or allocation parity is claimed. Recursive generated tree
cleanup and the existing 4,000-term stress evidence are unchanged.

The error contract is clearer: optional absence differs from failure, ordinary
propagation is concise, and recovery boundaries stand out. The required exception
to using `?` immediately is explicit bookkeeping before return—not a reason to
restore null-return boilerplate throughout the parser.

## Verification, failures and limits

Approved bootstrap hash remains
`98ea1a44bc4a3ae42d9d6b37234b40721a09fafbc1e25adf62848be17e355f08`.
A disposable counted-node Result probe first failed for an omitted constructor and
then an uninitialized field; after correction it compiled and ran success and
propagated-failure paths. Those setup failures did not test propagation support.

Initial integrated builds caught an unconverted file-root assignment and a nullable
selected aggregate returned as a nonnullable payload. Build03 passed, followed by
165 recognition, 74 exact trees and seven boundary cases.

Full review then caught a real conversion defect despite those passes: parse_block
used `?` before its depth decrement. The first final campaign was explicitly stopped
and joined before changing inputs; its O0 stages passed, but O2 completion is not
claimed. A diagnostic with 140 shallow dictionary statements reproduced false
LYC203 at line 127, because each rejected block alternative leaked one increment.
Capturing the inner result before decrementing fixed it. The same diagnostic now
passes O0 and O2 with exit zero and empty stdout/stderr. This diagnostic is bounded
defect evidence, not a new grader or broader acceptance campaign.

**Lesson:** propagation must not bypass algorithm-state restoration. Counted cleanup
handles draft lifetime, not depth counters. All depth-owning entry paths were read
and checked for this ordering. The complete changed handwritten parser was reviewed.

Final receipts: `build/ch03/result-refactor/final02`, with per-stage command, status,
stdout and stderr. All 16 stages returned zero; all saved stderr streams are empty.
For **each O0/O2** executable: source 82, tokens 58, NFC 99,826 vectors, XID 1,112,064
scalars, seven malformed requests, recognition 165, trees 74, boundaries seven.
Comparison self-check and independent PEG **explicitly using all 165 chapter cases**
also pass. Commands use the existing campaign recipe; no fixtures were weakened.
Detailed diagnostic receipts are under `build/ch03/result-refactor/depth-diagnostic`.

Full spans remain source-reviewed rather than exposed by public tree JSON. Human
walkthrough, self-compilation, fixed point, general leak proof and performance
measurement remain unperformed. No push, installation or Chapter 4 advancement.

## Documentation and instruction retention

The public cheat sheet and Introducing Lyric now prefer Result/? over nullable
failure sentinels and explain recovery/bookkeeping exceptions. The coder skill
requires a complete read after every handoff followed by successful
`keep_tool_results`, retaining each batch before an unrelated batch. A prior read
without retention was insufficient; current sheet lines 1–823 were reread and the
retention success observed before continuing. Editing the skill source does not
itself prove reloading of an already deployed skill. The rule was followed directly
for this work; no skill-deployment effect is claimed.
