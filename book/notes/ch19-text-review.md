# Chapter 19 text review — consolidated report

## Verdict
No required accuracy or teaching corrections found in the current `book/chapter-19.md`. The chapter gives a coherent, implementable account of the demonstrated increment, with appropriately bounded verification claims. This is one read-only text review, not reconstruction or human acceptance.

## Scope and evidence
Read Chapter 19 in full; root `lyric-language-spec.md` error/Result/Status contract; `graders/ch19/README.md`; development receipts and code-review report; ordinary `stdlib/errors.ly`; diagram DOT and relationship companion; relevant checker, lowering, emitter, project-file source; the renamed-field contract grader; and `/tmp/ch19-review-exercises.log`. Consulted `book/README.md` and `book/notes/authoring.md`. No separate voice guide was located in the permitted book/docs search; `docs` does not exist.

No edits, workers, builds, tests, downloads, installation, or publication were performed.

## Required accuracy/teaching corrections
None supported by the inspected evidence.

## Findings supporting that judgment

- **Opening mental model and ownership — chapter lines 3–24; `book/figures/ch19-errors.dot` and `ch19-relationships.md`.** The opening introduces stored values before algorithms. It distinguishes shared counted ErrorDetails from copied message arrays, active Result payloads from inactive storage, and ordinary source declarations from compiler identities. The companion explicitly explains shared retention and final release rather than inventing a unique parent or reverse ownership link. This gives the reader the lifetime model needed for propagation and cleanup.

- **Library admission and identity — chapter “Load ordinary library source” and layout-contract teaching.** The text teaches adjacent-library loading, canonical source/symbol identities, reserved exports, low-level minimal-library APIs, and validation before lowering. It does not imply name or shape alone confers standard-library privilege. The project file copies ordinary library source to output and publish directories. The Status and Result private-field-name correction is integrated at the original layout teaching point, rather than appended as a patch diary.

- **Renamed-field correction — chapter layout paragraph; `compiler/IR/Lowering.cs:450–480, 785–866`; `graders/ch19/library_contract.py`.** Successful-return and propagation lowering use the actual validated fields, including the sole Ok and Err payload symbols. Result propagation uses actual `EnumIs`, `EnumPayload`, and `EnumValue` operations. The public grader retains the six malformed-layout cases and adds execution controls for renamed Status and Result fields, including forwarding failure into a different Result success type with exact code/message checks. This is consistent with the chapter's identity-based contract. The older code-review report's inaccurate descriptions were not treated as source truth.

- **Propagation and construction order — chapter “Lower propagation through ordinary control flow,” success-return, and construction sections.** The chapter explains single evaluation, continuing and failure edges, four operand/enclosing-return combinations, payload ownership, and ordinary return cleanup. Source lowering evaluates the operand once, tests before selecting the active payload, yields success, and returns failure through `End(... Return ...)`. Bare/fallthrough success remains limited to Status, Result<unit>, and ordinary unit functions; other Result success types still require values. The teaching does not introduce an exception cleanup stack or new runtime representation.

- **Handling versus success inspection — chapter TL;DR and handling section; checker handling diagnostics.** The text correctly describes a syntactic obligation, not proof that a caller inspected success. Explicit `let _ = operation()` is valid. This avoids perpetuating the code report's erroneous discard summary and gives readers a precise, reproducible obligation.

- **Error invariant and unsafe behavior — chapter introduction and Err-construction teaching; `compiler/Emission/Compilation.cs:831–852`.** Static proof is described as deliberately shallow, while unknown invalid construction receives the unconditional LYR015 guard before publication. Unsafe mode does not remove it. The fatal trap is not promised to unwind or run final hooks. `Ok(status)` remains legitimate success data, unlike Err carrying an OK Status.

- **Exercises, commands, and evidence — chapter lines 263–322; grader README; saved exercise log.** Prerequisites explicitly include Python, C11 `cc`, .NET 10, and an already-restored offline workspace. Commands distinguish assembly-based Debug/Release checks from source-compiled Debug observer probes, C O0/O2 execution, intended runtime failures, and retained Chapter 16–18 checks beyond root `make test`. The saved post-fix exercise log supports the combined Chapter 19 command-block claim, including both renamed-field controls. The prose does not claim fresh post-fix cumulative validation or acceptance.

- **Scope and claim discipline.** The compact production SoA Status size is presented as a layout measurement, not a speed result. Lifecycle checks are bounded evidence rather than a formal memory-safety proof. Fallible constructors remain deferred; there is no new float/NFI work or hidden additional gate. Student-facing prose contains no purported student quotations or private answer material requiring correction. Public grader paths are presented as verification tools, not substitutes for the construction explanation.

## Stylistic preferences
No change is requested. The compact sections and concrete construction sequence fit the project's teaching guidance; adding prose merely to increase length would not improve this review's supported findings.

## Verification limits
The development receipts distinguish the latest Chapter 19 Debug/Release and renamed-field checks from the earlier cumulative-through-15 run and separately recorded Chapter 16–18 checks. No fresh cumulative run after the narrow lowering correction was established here. I inspected the saved exercise output, not a new execution. I did not visually inspect the PDF/SVG rendering; the recorded PDF inspection predates the small field-identity prose update. No fresh student reconstruction, independent reconstruction, or human acceptance is established by this review. These are limits, not automatic requests for new gates or another review.

## Lesson
Identity-based library contracts need positive execution controls with changed private spellings, not only negative malformed-layout controls. The current renamed-field checks demonstrate why: a compiler can validate shape correctly yet still incorrectly hard-code a private field name during lowering. The chapter now teaches that distinction at the point where readers construct the contract.
