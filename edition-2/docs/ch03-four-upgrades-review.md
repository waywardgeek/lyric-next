# Chapter 3: four bounded parser simplifications

## Scope and inputs

Follow-up to `ch03-result-propagation-review.md`, authorized by Bill after the
source-size discussion. Baseline is local commit
`a36cb8004e5614e69c0e2728b0ea47c2fbb1f2c8`; original C# comparison remains
`7d01a3f0585d217b4d975325f154e43a1562a88d`. No retired implementation reuse,
bootstrap changes, grammar/grader changes, tuple slicing, or Chapter 4 work.
Approved bootstrap SHA256 remains
`98ea1a44bc4a3ae42d9d6b37234b40721a09fafbc1e25adf62848be17e355f08`.

## Changes and reasons

1. Eighteen required-identifier sites share validation and consumption through
   `parse_require_identifier`. Callers retain their original diagnostic message;
   lookahead predicates remain unchanged. Initial `Result<Token>` compilation
   failed with LYC306 `Unsupported semantic construct: VariantField` at the
   standard-library Result payload. Token is an ordinary source-owned class, not
   an aggregate. No general root cause or bootstrap fix is claimed. The working
   `Result<unit>` helper consumes the identifier; callers capture its token first.
2. `for ref` now chooses one node-construction branch after consuming its optional
   marker. Previously it allocated a plain For node and replaced it. Exactly one
   parent is now constructed on either path, without changing child order.
3. Common declares `syntax_wrap_child`; syntax implements it. Seven sites use it:
   annotations (global/local), two result types, iterable, expression statement,
   and published expression root. It constructs a textless node, inherits the
   child's complete span, and attaches through the maintained relationship. Child
   must be unattached; membership retains once and establishes the backlink.
   Punctuation-inclusive wrappers and absent slice bounds are deliberately excluded.
4. Statement entry captures the start, invokes its body with `?`, finalizes span,
   and returns. Six branch finalizations and the binding-only finalization move
   to that boundary. Block and if keep independent spans for nonstatement callers.
   No mandatory decrement/restoration is skipped by propagation. Separators remain
   outside the statement production; absent-else rollback is unchanged.

## Source comparison

Counts include all parser `.ly` files, Common syntax vocabulary and syntax
construction/inspection, including new helper declarations and teaching comments.
No generated files, disposable inspectors or test scaffolding are included.

| Responsibility | Before these changes | After | Original C# |
| --- | ---: | ---: | ---: |
| Parser | 2230 | 2162 | 1479 |
| Model/construction/inspection | 323 | 336 | 393 |
| Total | 2553 | 2498 | 1872 |

Net reduction: **55 lines (2.2%)**. Excess over C# falls from 681 to **626
(33.4%)**. Relative to the original 2846-line pre-propagation implementation,
these two maintenance increments remove **348 lines**, or 35.7% of the original
974-line excess. These are source-size comparisons, not performance measurements.

Same per-line filter as the prior review (exclude blank, comment-only and
brace-only `{`, `}`, `};` lines) gives **1948 before, 1893 after**: 55 fewer
substantive lines. Comments increase by 10, blanks by 4, brace-only lines fall by
14. The reduction is not achieved by packing control flow or deleting explanation.
Saved reproducible inventory: `build/ch03/four-upgrades/counts.json`.

C# Name() returns and consumes a token directly; our unit-result helper still
requires a separate token capture. C# Node() combines construction with params
children; our narrower single-child operation avoids a temporary argument array.
Full production spans remain extra Lyric responsibilities. The statement outer
function and body must be counted together, not presented as a falsely smaller
routine by moving lines. Different grammar scope continues to limit direct ratios.

Review covered all changed handwritten source and integration paths, with the
corresponding C# Name, Node and statement construction routines. Existing domain
ownership, checkpoint recovery and generated cleanup are unchanged. The four
changes introduce no extra lifetime graph, registry, tuple copying or lookup.
The one avoided For allocation is established by source control flow, not an
allocation benchmark. Helper call/inlining costs and overall speed remain unmeasured.

## Verification

Each upgrade built O0 and passed recognition165, exact trees74, boundaries7.
The initial Result<Token> build failure is retained in
`build/ch03/four-upgrades/step1-identifiers`; corrected upgrade in
`step1-identifiers-r2`. Subsequent receipts: `step2-for-node`, `step3-child-wrapper`,
`step4-statement-span`.
Seven invalid-identifier diagnostics matched the saved baseline executable's exit,
stdout and stderr byte-for-byte in `identifiers-diagnostic`.

Disposable copies of the baseline and final compiler added identical full-span
JSON fields to their inspectors only. Both built successfully; 74 existing tree
inputs plus two statement examples produced **76/76 identical trees including
all emitted spans**. Seven statement spans were independently calculated and
checked. This is bounded runtime span evidence, not proof of every possible span;
production JSON and public graders are unchanged. Receipts and scripts are under
`build/ch03/four-upgrades/{span-before,span-after,spans}` and
`span-diagnostic.stdout`; terminal job4626 exited0.

Final campaign `bash build/ch03/four-upgrades/final/run.sh` (job4630) exited0.
It reused the already-verified step4 O0 build and its chapter suites, then ran
O0 source82/tokens58/Unicode and built O2 with all retained suites. Both builds
therefore pass source82, tokens58, NFC99826/scalars1112064/malformed7,
recognition165, trees74 and boundaries7. Comparison self-check and explicit PEG165
also passed. All saved stage statuses are zero and stderr streams empty.
The earlier 140-shallow-dictionary depth diagnostic also passes both final
executables with exit0 and empty output. Exact commands, stdout, stderr and
statuses are retained under `build/ch03/four-upgrades/final`; `run.sh` pins the
approved bootstrap/.NET paths and the PEG grammar/corpus explicitly.

Generated counted destruction remains recursive; the existing 4000-term boundary is bounded
evidence, not stack independence. No human walkthrough, speed parity, self-hosting
or fixed-point claim is made.
