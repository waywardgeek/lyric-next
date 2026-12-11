# Chapter 3: failure reporting and identical grammar cleanup

Baseline: `c6e8b38183ce3ae5726d0e3a0caef7f369efa8d1`.
Original C# reference: `7d01a3f0585d217b4d975325f154e43a1562a88d`.
This is a bounded follow-up to the four-upgrade review, not Chapter 4 work.

## Changes

- Consolidated 21 adjacent `parse_fail` / return-Err pairs into `parse_failure`.
  The helper invokes those same operations in the same order: record the first
  diagnostic, then derive Status from authoritative ParseState. It preserves a
  sticky nesting failure and does not duplicate diagnostic text. Callers that
  only record a diagnostic retain `parse_fail`; custom-message paths are unchanged.
- Replaced the relationship declaration's duplicate type-argument loop with
  `parse_type_arguments`. Both consume the same nonempty `<...>` list of
  `parse_binding_argument`, reject trailing commas, handle split `>>`, and
  construct the same TypeArguments node/span. No generic list framework or flags.
- Reused `syntax_wrap_child` for function-type ResultType, which already had the
  exact textless, single-child, inherited-span contract. No ownership changes.

Function and closure parameter lists were examined and deliberately not merged:
functions allow unannotated self, closures require named typed parameters. Existing
qualified-name and constraint routines already provide sharing where appropriate.
No further span wrappers or construction-helper family were justified by this pass.

## Size and cost review

Parser: 2162 -> **2134** physical lines. Model/construction/inspection remains336.
Total: 2498 -> **2470**, a net reduction of **28 lines**, including the new helper.
Against C#1872 the remaining difference is **598 lines (31.9%)**. From the original
2846-line implementation, the accumulated reduction is376 lines (13.2%).
Count scope remains parser/*.ly + common/syntax.ly + syntax/*.ly; generated code,
diagnostic copies and documentation excluded. Counts sum each file's splitlines,
without concatenation separator artifacts.

All changed handwritten code and its shared error/list/construction callees were
reviewed. This reduces duplicated operations, not domain objects or accepted
syntax. No new traversal, allocation, relationship, callback or configurable parser
mechanism is introduced. Helper call/inlining cost is unmeasured; fewer source lines
are not evidence of speed parity with C#. Full-span tracking and explicit recovery
remain purposeful differences from the original C# parser.

## Failures and verification

Two guarded edit attempts failed before any source writes because remembered
anchors did not match the actual relationship parser. The first outer shell lacked
fail-fast handling and launched a build on unchanged baseline source. That job4648
was explicitly killed; its receipts are preserved in
`build/ch03/error-cleanup/aborted-baseline` and count as no verification of this
change. Exact numbered reads resolved the anchor; the successful edit was followed
by whitespace checks before the new campaign. Subsequent commands use fail-fast
handling. These were editing/setup errors, not compiler defects.

`bash build/ch03/error-cleanup/final/run.sh` (job4655) completed exit0.
O0 and O2 each passed source82, tokens58, NFC99826/scalars1112064/malformed7,
recognition165, trees74 and boundaries7. Comparison self-check and explicit PEG165
passed. All stage statuses are zero and stderr streams empty. Both executables
also pass the existing 140-shallow-dictionary depth diagnostic with empty output.

`python3 build/ch03/error-cleanup/compare.py` compared the saved baseline and new
O0 executable on the same paths: all165 recognition fixtures plus five relationship
list examples. **170/170 exit/stdout/stderr comparisons matched exactly.** This is
bounded diagnostic equivalence evidence, not proof for all inputs. The public tree
graders do not expose full spans; this pass's span preservation follows the exact
shared-production/constructor source review, not a new full-span runtime campaign.
Scripts, commands, outputs and statuses are retained under
`build/ch03/error-cleanup`; no public grader was modified.
No bootstrap, public grader, language or Chapter 4 changes. Counted destruction
remains recursive; human walkthrough and measured speed parity are not claimed.
