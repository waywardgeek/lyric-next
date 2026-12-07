# Self-hosting readiness audit — working preparation

Baseline: `00b23a7cf2897879ee3a2c18a64b75191d4251fc`. Bill authorized preparation, a full current-specification
comparison, and review of all code used to build this compiler. This is an audit
and chapter preparation, not authorization to rewrite the compiler, launch a
student, change language contracts, install, push, or download dependencies.
The Chapter 32 human walkthrough remains pending.

Current follow-through: this report preserves the pre-Chapter-33 baseline. The later approved allocation repair is recorded in `../allocation-integrity-repair.md`; create-only Sym is taught in `../../chapter-33.md` and recorded in `../ch33-development.md`. Statements below that Sym design is pending describe the audit boundary. Self-hosting and its bootstrap comparison contract remain pending.

## Goal and judgment

Prepare a maintainable, idiomatic Lyric compiler, not the earliest hacked fixed
point or implementation of every future feature. Bill has used the relationship
rules successfully for decades. Review implementation fidelity and concrete
compiler operations; do not treat the rules themselves as an untested design.
Sym remains the next agreed construction increment. Its representation and
interner ownership need design; this audit must not silently decide them.

## Complete coverage, not search-hit inference

- `files.tsv` inventories 168 tracked compiler, shipped-library,
  generated-data, and potential build/tool dependency files, with baseline hashes.
  Potential tooling is included conservatively; classify actual runtime/build-only
  reachability during review. Follow additional dependencies discovered in source.
- `spec.tsv` inventories every section/subsection heading from Section 1 through
  Section 19 with source line ranges. Nested headings partition the text; parent
  introduction ranges are not claims of complete child-section review.
- Pending means unread or unestablished. A read is not a behavioral pass. Mark
  partial ranges honestly; record declarations, execution paths, and grader links.
- Generated tables require generator/provenance, consumer, and boundary checks;
  reading constants is not verification. Generated runtime templates require real
  review of their operations and host dependencies.
- Existing full-suite receipts cover the Chapter32 baseline, not every promise
  in the specification. Distinguish implemented, exercised, missing, intentionally
  deferred, contradicted, and uncertain behavior. Negative source searches alone
  do not establish absence.

## Review order

1. Driver, loading, source/Unicode, lexer, parser, and build/runtime boundary.
2. Shared model and complete relationships; canonical types, declarations,
   specialization, structural capabilities, and relationship implementations.
3. Checking, lifetime/effect analysis, expansion, lowering, IR validators, emission,
   and generated runtime; account for every source-file range.
4. Shipped library and compiler-used host facilities: collections, byte/text
   processing, diagnostics, paths/files/processes, numerics, callbacks, exceptions.
5. Close every specification row against the full pipeline and public graders;
   include grammar-only and future promises rather than silently omitting them.
6. Produce a short, ranked readiness list and proposed self-hosting chapter entry
   contract. Discuss consequential language/design decisions with Bill.

For each C# facility, identify its actual use and choose between an existing
Lyric construct, an idiomatic design translation, a library addition, a genuine
language gap, or a bootstrap/build-only dependency. C# delegates and inheritance
are not automatically Lyric requirements. No speculative framework or port of
unused facilities. This preparation authorizes no builds or tests. Record an
unresolved question and its proposed bounded check; obtain authorization before
executing it.

## Proposed chapter outcome (not yet constructed or verified)

Explain the compiler's model and pipeline, settled representations, missing
capabilities and their prerequisites, and the reproducible bootstrap route.
Separate building a compiler, compiling itself, retained conformance, and stable
bootstrap comparisons. Do not draft a claimed working construction until its
increments are demonstrated. No new independent-review/student campaign yet.

## Findings

### DOC-01 — compiler overview is historical, not current

`compiler/README.md:1–125` labels itself a Chapter7 increment and lists subsequently
implemented features as future work. It remains useful historical context, not
an authoritative current capability inventory. Prepare a current overview after
source review; do not mistake these statements for implementation gaps.

## Verification and open decisions

No new compiler behavior has been tested in this audit. `files.tsv` attributes
submitted coverage for all 168 baseline files: 65 compiler files reported fully
read, 95 dependency files reported fully read, and eight dependency data-boundary
reviews. Reading the compiler Unicode constants does not independently validate
them. The 26 parent full-file read records remain separately attributed. All
baseline hashes and line counts matched at integration. These counts establish
source-review coverage, not conformance. The completed specification review
accounts for all 171 heading rows; their attributed assessments are merged into
`spec.tsv`. Contract repairs and behavioral verification are not performed by this audit.
Sym representation/lifetime, actual callable requirements, and the bootstrap
comparison contract remain to be settled from evidence and discussion.

## Authorized parallel review

Bill approved three bounded sub-agent audits during preparation. Production remains read-only; no builds or tests are authorized for these workers. Cadence owns integration, shared coverage tables, architecture review and decisions with Bill.

- `selfhost-spec-audit` (launch observation 4420): specification contracts; separate `spec-report.md` / `spec-coverage.tsv`.
- `selfhost-compiler-audit` (4426): compiler functionality and complete compiler-file accounting; `compiler-report.md` / `compiler-coverage.tsv`.
- `selfhost-dependency-audit` (4427): libraries, host/toolchain/generated-data dependencies; `dependency-report.md` / `dependency-coverage.tsv`.

These handles record admission, not completion. Reports must disclose unread ranges and distinguish source evidence from tests. No shared inventory edits by workers. Overlapping source inspection is permitted; primary report ownership is separate.

Current progress is summarized above; each worker owns its separate coverage report until submission and parent integration.

## Readiness synthesis — source audit, not implementation authorization

The completed compiler and dependency reports support the following preparation work. These are translation obligations and decisions, not authorization to implement them or a declaration that each requires a new language feature.

- **Use the existing collection foundation.** `Dict`, `HashIndex`, `ArrayList` and the other relationship libraries already exist. Map actual compiler needs—identity keys, ordering, graph links and mutation-safe traversal—to those contracts before proposing additional containers. Stable compilation-local identities can support collision-safe interning without exposing runtime addresses.
- **Preserve exact constants and source text behavior.** Integer-literal and constant evaluation must retain the existing exactness and range-checking behavior. A compiler-local integer representation may suffice; the audit does not establish a public arbitrary-precision standard type as a prerequisite. Byte offsets, scalar columns, pinned identifier normalization, float conversion and emitted-C spelling need explicit equivalence contracts.
- **Translate deferred work explicitly.** Captured work in the lifetime/lowering paths can become tagged records with a LIFO work stack. Preserve saved state, evaluation order, cleanup and branch joins. Small local helpers can become direct operations. This does not establish a need for general closures, runtime dispatch or member generators.
- **Redesign traversal where retirement invalidates handles.** Both ownership-rewrite passes currently benefit from C# objects remaining readable after logical destruction. Lyric must not copy that assumption. Non-reused work IDs resolved through live membership, or mutation-safe direct traversal, are candidates. Preserve the two-pass boundary, the original candidate set where required, and delayed release after later argument effects. The algorithm remains to be chosen; established lifetime rules do not need relaxation.
- **Choose the host boundary.** Argv/exit handling, file discovery/publication/cleanup and subprocess capture are concrete services used by the present driver. FFI can supply services without adding language concurrency. Decide whether the first bootstrap milestone offers check/emit-C behind an external launcher or full CLI parity, and name the supported host/toolchain. An external launcher must not silently become the final product contract.
- **Set bootstrap evidence before rewriting.** A working bootstrap compiler, a Lyric implementation, successful self-compilation, retained conformance and a reproducible bootstrap comparison are distinct milestones. Agree the stage inputs, generated artifacts, normalization (if any), comparison rule and toolchain identity before claiming a fixed point.

Sym remains the agreed next implementation increment, not something this audit implements. Its exact-byte canonical identity, immutable independent name storage and collision-safe equality are agreed direction. Representation, interner ownership and shutdown behavior still need an explicit design; no forced destruction of externally held symbols or implicit global-finalization sweep is assumed.

Recoverable diagnostic/validation failures must leave continuing model relationships consistent. Nonzero backing-allocation failure is separately fatal under specification line 875, with no normal-cleanup promise; C# reserve-before-mutation techniques do not create a recoverable-OOM requirement in Lyric.

The completed specification audit identifies implemented/promised mismatches in `spec-report.md`. Reconcile those individually as documentation drift, implementation gap, deliberate later scope or unresolved contract—not as an automatic prerequisite list. No new builds, tests, runtime probes or bootstrap experiments were performed for this synthesis. Chapter 32 human walkthrough acceptance remains separate and pending.


## Specification findings and preparation boundary

All three reviewers submitted consolidated reports and coverage ledgers. The specification ledger's 171 ordered heading/range identities match the parent inventory. This is a complete section-accounting source review, not proof of full language conformance: numbered specification exercises are not exhaustively mapped to tests, grader candidates were not all read, and no new tests were executed. The earlier Chapter 32 campaign remains evidence for its recorded inputs and checks only.

**Source-confirmed repair candidate:** emitted array allocation helpers gate allocation-size overflow and nonzero allocation-failure checks on `LYRIC_SAFE_CHECKS`; unsafe emission sets that macro to zero. The specification explicitly retains these checks in unsafe mode and forbids losing the original backing pointer on failed reallocation. Cadence independently inspected the emitter and specification after the review. A failed `realloc` can otherwise be published as a null descriptor, losing the old pointer. This is an implementation mismatch, not a request to strengthen the agreed language. No failure was induced, no runtime regression was run, and no fix was applied. A separate authorized correction should cover each relevant allocator/helper, not just one occurrence, with deterministic failure/overflow evidence rather than exhausting the host.

**Reported contract debt:** the root still mixes current aggregate borrowing with older array-copy prose; unit-returning marked relationship operations and checked preconditions with older recoverable `Result` APIs; current one-argument `assert` with proposed testing/discovery APIs; and current bodyless contributions with future braced mapping examples. Detailed locations and source evidence are in findings F2–F3 of `spec-report.md`. Reconcile these at their original teaching points before converting examples into self-host acceptance fixtures. The audit has not chosen new semantics or edited the root specification.

**Not automatic prerequisites:** the review also identifies promised but unsupported surfaces, including slicing/ranges, broader structural interfaces/adapters and other later capabilities. Missing from the executable language does not mean needed to write this compiler. Require a concrete compiler operation and a maintainable existing-language alternative assessment before adding any to the entry gate.

Two completed worker reports initially contained false adjacent-library summaries. The dependency reviewer incorrectly described Dict as linear arrays; the compiler reviewer listed nonexistent library modules and omitted the implemented map foundation. Both corrected their reports against baseline files and recorded the errors as unsupported synthesis, not source drift. The parent verified actual Dict/HashIndex use and directory contents. Complete-read ledgers alone do not certify every report conclusion.

Preparation now needs Bill's decisions on scope, not a silent rewrite: choose first-bootstrap CLI/host parity and the comparison contract, settle Sym/interner ownership when implementing Sym, and authorize the concrete allocation repair and contract reconciliation if desired. No implementation, build, campaign, installation, publication or commit occurred during this audit. Original scratch files remain untouched.
