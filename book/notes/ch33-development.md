# Chapter 33 — create-only classes and symbols

## Agreed increment

Bill approved adding create-only classes to Chapter 33 as the foundation for Sym
and SymTab. This is implementation work, not the self-hosted compiler rewrite.

`create_only class` is mutually exclusive with `value class`. Instances remain
allocated until process exit: no explicit destruction, finalizer, generated
teardown, or owning relationship cascade may destroy them. Stored handles are
uncounted. Their fields still obey ordinary storage and initialization rules;
interior borrows still obey backing-storage invalidation rules. Permanent object
identity does not imply permanent array backing or immortal referenced objects.

`owns` rejects create-only children. Maintained `refs` relationships can index
create-only objects without counting them. SymTab is responsible for canonical
creation and indexing, not a destruction obligation. No general global exit sweep
or special Sym shutdown release is added.

The deliberate cost is unreclaimed interned names until process exit. Bill has
used this create-only policy in DataDraw since 1990 and values its low handle
operation cost. Earlier counted-Sym teaching will be replaced, not retained as a
competing contract. Exact immutable bytes, collision-safe interning, and the same
runtime/literal interning mechanism remain Sym requirements.

## Construction and evidence

Development begins with independent public Python graders over real compiler
output. Full teaching, exercises, diagrams and a checked walkthrough follow the
working increment. Human Chapter 33 acceptance and reconstruction are not claimed.
The separate allocation-integrity repair retains its own evidence record.

### First create-only implementation slice

- Added parser/public PEG admission and declaration-derived `IsCreateOnlyClass`
  beside `IsCountedClass`; no parallel policy registry. Contributions must agree
  on policy. Finalizers, explicit destruction, and owning membership as child are
  rejected. Persistent field validation admits permanent targets, including arrays,
  without exempting destructible objects stored inside them.
- Lowering omits destruction IR; emission omits destruction body/prototype and
  runtime destruction/refcount operations for permanent classes. Existing allocator
  representation is retained; metadata optimization is not claimed.
- Warning-free Release build. Public `graders/ch33/create_only.py`: five execution
  cases at native O0/O2 and eight located refusals pass in
  `/tmp/ch33-create-only-expanded-r3.log` (local development evidence).
- Positive cases include ordinary holder teardown retaining a permanent target,
  counted-field replacement finalization, generic handles in copied arrays,
  destructible refs-parent detach, and permanent parent with destructible owned
  child. Negative cases include direct/generic destroy, finalizer, unmanaged
  destructible field, owning permanent child, mixed/contribution policy, and
  interior borrow invalidation across same-class allocation.
- Original baseline rejected all five initial cases at parsing. First implementation
  exposed missing modifier validation; expanded tests exposed early array-field
  admission that preceded the recursive safety validator. Both corrected. Borrow
  fixture syntax and contribution-diagnostic expectations were fixture errors,
  corrected to established contracts; original logs retained. Repeated edit-anchor
  preflights refused before production writes; no successful build is attributed
  to those refused edits.
- Not yet complete: emitted-code/layout verification, parser/generic/relationship
  regressions, full policy-consumer audit, specification/teaching integration,
  Sym/SymTab implementation, chapter walkthrough/reviews. No broad campaign,
  commit, student reconstruction, or human acceptance claimed.

## Representation and model guard checks

Added the same owns-child refusal to the MultiClassInstantiation constructor: semantic admission alone must not be the sole guardian of the model invariant. Warning-free Release rebuild and five execution cases (O0/O2), eight refusals passed again (`/tmp/ch33-create-only-r4.log`). New public create_only_emission.py passed eight cases: permanent and counted control classes under default/debug/SoA/SoA-debug, each native O0/O2 (`/tmp/ch33-emission-r2.log`). It checks actual fixture allocator identity and absence/presence of destroy-body, destroy, retain, and release helpers. The first detector incorrectly assumed a class-name prefix and absence of library classes; both controls failed, then the detector was corrected against actual emitted names. No failed measurement was hidden.

Root lifetime and Sym contracts now describe the approved create-only policy. Sym implementation is still pending; these requirements are not a claim of completed Sym behavior.

Seven existing retained execution fixtures passed at O0/O2 against the same Release compiler: four Chapter30 relationship cases (counted array cleanup, swap removal, owning OneToOne, non-owning list) and three Chapter29 generic cases (counted cleanup, contributions, recursive counted class). Receipt `/tmp/ch33-focused-regressions-r2.log`, outer job5025 exit0. Initial wrapper used a nonexistent RUNNER export and ran zero tests; corrected to the module's actual main function. This is focused regression evidence, not a cumulative pass.

## Permanent interning library foundation

Implemented `stdlib/sym.ly`: exported create-only Sym, private constructor and copied spelling/cached hash; private create-only SymTab; HashIndex refs membership; lazy nullable table global; public sym(bytes), get_name, get_hash and identity equals. No compiler interner, startup routine, shutdown sweep or counting introduced. Literal integration is still pending.

`graders/ch33/interning.py` tests the real HashIndex foundation: two executions at native O0/O2 covering lazy-global canonicalization, exact bytes including zero, empty names, caller/accessor copy independence and growth. Receipt `/tmp/ch33-interning-r3.log`, job5039 exit0. Initial fixture used guessed private-field syntax and wrong HashIndex operation/argument order; corrected from actual Dict/HashIndex declarations, not compiler changes.

Warning-free offline Release build `/tmp/ch33-sym-build.log`. `graders/ch33/symbols.py` public library execution at O0/O2 plus two privacy refusals pass (`/tmp/ch33-symbols-library-r2.log`, job5051 exit0): runtime canonical identity, copied name independence, empty name and Dict<Sym,i32> lookup. Initial execution fixture incorrectly used `destroy values` and unqualified Dict; fixed to existing `.destroy()` and std.collections API. Constructor refusal is LYC301 before argument matching. No backtick behavior, collision-focused Sym test, full representation matrix or full suite claimed yet. Production and audit changes remain uncommitted; original scratch preserved.

### Backtick integration baseline and call-path investigation

Added the public `symbol-literal-canonical` case: runtime/literal identity,
empty names, raw backslash bytes, and distinct composed/decomposed byte spellings.
The current Release compiler rejects it with LYC306 Unsupported semantic
construct: Symbol; the runtime library case and two privacy refusals still pass
(`/tmp/ch33-symbol-literal-baseline.log`). An earlier anchor refusal ran only the
unchanged suite; that successful exit is not literal evidence.

Integration is pending. Interning is an implicit call with allocation and
relationship effects, not merely a new emitted constant. Lifetime analysis maps
formal parameters to actual syntax children, so adding only IR emission would
miss effects. The candidate design retains Symbol syntax with one decoded-string
child and shares ordinary call paths with an explicit argument offset. Syntax
nodes are immutable and source-owned; no rewrite framework or separate interner
has been added. Verify all call-sensitive walks before adopting this design.

## Backtick integration and call effects

Backtick literals now retain their public `Symbol` syntax kind and have one
source-owned `String` child anchored at the same raw token. The lexer supplies
its already-decoded raw bytes. Checking resolves the real `std.sym` operation;
argument checking, lifetime effects, and IR lowering share ordinary call paths
with argument offset zero rather than a fabricated callee expression. The
managed-link effect summary also follows Symbol calls, so interning cannot hide
inside relationship preparation. This is not a compiler-owned second interner.

Focused Release build was warning-free. The final focused Symbol run passed
three execution cases at native O0/O2 and four intended refusals: runtime and
literal canonical identity (empty/raw backslash/non-normalized Unicode names),
private spelling/canonical construction, growth through 80 names, and paired
runtime/literal interning rejection in `prepare` (LYC308). Evidence is retained
in `/tmp/ch33-symbol-effects.log`; earlier successful two-case run is in
`/tmp/ch33-symbol-integrated.log`. These are focused checks, not cumulative or
all-representation certification.

Failures retained during construction: anchor preflights refused without writes;
the first applied parser patch used nonexistent source/anchor members and did
not build. It was corrected to the existing token-index Node factory. The first
warning-free implementation reached IR but failed its ordinary callee-shape
guard (LYC340); the guard now admits only the explicitly bound Symbol form,
which has no callee child. Runtime API tests continued passing. Earlier source
excerpts and remembered helper names disagreed with current bytes; exact-anchor
preflight prevented those assumptions from silently changing unrelated code.

## Bounded representation and grammar verification

The public `graders/ch33/symbol_layouts.py` invokes the existing fixtures using the shared harness's `emission_options`: default, debug, SoA, and SoA-debug each passed three executions at native O0/O2 plus four intended refusals. Job5159 exited0; receipt `/tmp/ch33-symbol-layouts-public.log`. A preceding one-off three-layout run also passed and is not additional coverage.

Five PEG fixtures and grammar negative controls passed (`/tmp/ch33-peg.log`). Permanent/counting emission controls passed8/8 (`/tmp/ch33-emission-regression.log`). Ordinary arithmetic-call regression passed3/3 (`/tmp/ch33-call-arithmetic.log`, job5154 exit0). No broad campaign ran.

Setup failures remain distinct: compiler-prefix `--debug` caused usage rejection before execution; the harness requires `emission_options`. A wrapper guessed `RUNNER` instead of exported `main` and stopped before testing. The corrected wrapper passed; the retained public command was then independently verified.

The specification introduction, stable Dict key description, refs counting wording, and example57 now reflect the approved third lifetime policy rather than counted Sym teardown. Permanent identity is not immutability: private independently copied spelling protects canonical names. Full chapter teaching, walkthrough and reviews remain pending.


## Construction draft and executable walkthrough

Added chapter-33.md, the public grader README, and source/rendered Sym diagram
with a relationship inventory. Diagram PNG was actually inspected: readable labels,
dashed non-owning membership, hollow single-slot heads and a filled many head.
The figure distinguishes permanent identities from private stored value bytes.
No ownership cascade or shutdown sweep is implied.

Extracted the published shell block, not a separately maintained example. Initial
/tmp/ch33-spin.log contained CLI usage only: -o preceded the input. Corrected to
input-first invocation, extracted again, job5182 exited0 and
/tmp/ch33-spin-r2.log contains exactly the three expected lines. This is agent
execution, not human acceptance. New documentation and tracked whitespace passed.

Reconciled specific stale cheat-sheet statements: third policy, refs to permanent
children, implemented Dict/Sym, raw literal meaning, and unconditional allocation
guards. Historical smoke-test evidence remains historical. Source comparison
corrected a draft overstatement: Symbol uses the selected std.sym signature and
result through ordinary checking, not a separate hard-coded signature contract.

A multi-document update failed at the README anchor after saving cheat-sheet and
chapter edits. Initial chat incorrectly claimed no writes; readback established
the partial saves and the statement was corrected. Preserved those edits and
updated only the remaining exact README status. Lesson: validate every file before
any write; an exception alone does not prove atomicity. No production changes,
new builds, broad campaign, commit or student trial in this documentation slice.
Reviews and remaining safety/source audit are pending.


## Remaining policy-consumer audit: enum payload admission

The stored-target contract also applies to enum payloads. A focused
`Result<Sym>` probe failed with LYC306 at `VariantField`: `ValidatePayload`
still admitted only counted class handles. Extended that existing nominal or
nullable handle branch to admit create-only targets too, without relaxing
ordinary destructible targets or unrelated array/payload shape restrictions.
Counting and release emission remain counted-only.

The retained `symbol-enum-payloads` case covers Result matching, canonical
identity, nullable present handles and null payloads. Release build was
warning-free; symbols passed 4 executions at O0/O2 and 4 refusals
(`/tmp/ch33-payload-build.log`, `/tmp/ch33-payload-symbols.log`). Four-layout
and create-only regression job 5213 exited zero: all four layouts passed
the 4 execution/4 refusal Symbol suite, and create-only passed 5 executions
at O0/O2 plus 8 refusals. Receipts: `/tmp/ch33-payload-layouts.log` and
`/tmp/ch33-payload-policy.log`. No cumulative pass is claimed.

Investigation limits: disposable generator probes had invalid modifier or
yield syntax and established no generator behavior. They were not retained or
used to justify a compiler change. The first disposable harness invocation
also accidentally used default tuple refusals; later probes explicitly passed
an empty refusal list. Preserve the distinction between intended enum
rejection evidence and unrelated setup failures. Search excerpts and guessed
helper names were insufficient edit evidence; the final edit used the actual
ValidatePayload branch and checked exact anchors.

## Consolidated code review and source reconciliation

The one-time code review identified a real privacy-walkthrough mismatch. Direct source verification found the actual fields are `name` and `hash`, with copying `get_name()` and constructor-established membership. The report instead described `name_bytes`/`name_hash`, read-only access, and later insertion; those details are unsupported by the inspected source. Corrected the chapter’s field spelling, privacy exercise (`literal.name`), and HashIndex endpoint label (`names`). The existing privacy fixture already targets the actual private field and needed no change. Review claims are not additional behavioral evidence. No implementation change or broad rerun followed this prose correction.

The same naming audit corrected the diagram endpoint to `names / table` and its inventory global to `table:SymTab?`. DOT regenerated both SVG and PNG successfully; the rendered PNG was inspected and remained legible with distinct non-owning and stored-value links.

## Consolidated text review and evidence limits

The one-time text reviewer returned no required corrections and suggested documenting `interning.py`. That retained foundation grader was missing from the command inventory; added its command and limited scope to the chapter and grader README. The report also invented an owning `SymTab.refs` relationship and additional endpoints absent from actual source. Those claims were rejected: `names/table` is non-owning refs membership, and permanent objects need no destruction/liveness owner. This report does not independently certify ownership accuracy. No replacement reviewer or review loop was launched.

Final retained foundation invocation against the current Release DLL passed both executions at native O0/O2 (`/tmp/ch33-final-interning.log`, outer job5309 exit0). Both reviewers are stopped; no implementation changes followed review. Prose/diagram naming and command-inventory corrections pass whitespace checking. Chapter33 is ready for human review, not human-accepted, cumulatively verified, student-reconstructed, or committed.

## Local commit authorization

Bill authorized committing the current work while remote, with chapter/walkthrough review deferred. This authorizes local commits, not a claim of human acceptance, a cumulative campaign, student reconstruction, push, or installation. The baseline self-hosting audit and independent allocation repair are recorded in separate preceding commits; this commit contains Chapter33 implementation, teaching, graders, and the stated focused evidence.
