# Chapter 30 — structural relationship library

## Agreed scope

Build Rune-equivalent OneToOne, LinkedList, TailLinked, DoublyLinked, and ArrayList using Lyric's existing maintained multi-class relationships. Hash/HashList and heap relationships are deferred. Work in the main repository; no long tests today. Short focused checks are permitted. No chapter acceptance or commit yet.

Read the five Rune implementations in /Users/bill/projects/rune/builtin, read-only. Preserve operation semantics rather than Rune transformer/refcount machinery. ArrayList uses stable indexed slots with holes on removal; linked variants provide forward traversal, saved-next traversal, and indexing; DoublyLinked also has reverse variants. Existing Lyric list fixture already supplies add/remove preparation and owns/refs destruction.

## First library slice

Copied the existing tested Chapter 13 DoublyLinkedList body into stdlib/relations-doubly-linked.ly under std.relations. Three new public harness cases test owning teardown, nonowning detach, and independent endpoint labels at native O0/O2. Existing recursive stdlib packaging needs no project change.

Initial build passed but qualified impl heads were rejected by BindMultiClass's bare-name-only guard. Narrow change accepts the existing parser's qualified-name shape and uses ResolveQualifiedDeclaration for qualified heads, preserving local lookup and package availability/privacy. Subsequent unknown-interface failures exposed the second library boundary: copied interface was private. Export it explicitly with pub; do not bypass visibility. A temporary diagnostic confirmed Member has one receiver child and was removed from source. Several speculative parser/loader hypotheses were ruled out; neither needed modification. Exported-library verification pending its owning receipt.

## Library boundary and OneToOne continuation

Exported DoublyLinkedList and public navigation accessors resolved the package boundary without exposing maintained link writes. Job2548 exited zero: three execution cases pass at C O0/O2; Release build clean. Qualified impl now reuses normal package resolution; private interfaces remain private. Old bare-name-only restriction and missing pub were separate causes.

Added OneToOne with occupied-parent/attached-child validation before mutation, complete two-way removal, navigation, and owning/nonowning teardown. First draft used unsupported shorthand `prepend` and failed parsing (job2550); no behavior certified. Correct form is `partial owns destroy(self)`/`partial refs destroy(self)`. Also corrected premature detach: owning parent destroys the still-attached child, preserving finalizer-visible membership; child's destruction fragment removes both links. Parent loop re-reads slot after finalization. Job2553 exited zero: all five cases passed at native O0/O2 after a clean Release build.


## Trailing relationship arguments and singly linked lists

Bill approved extending designated operations to `(self, child, ...trailing)`;
the child remains parameter one. Semantic admission now accepts at least two
parameters, and both IR accounting validators preserve that same child identity
while allowing trailing parameters. The language specification states the rule.
No lowering accounting operand changed.

Added private-link LinkedList and TailLinked library implementations, with
prepend, positional insert_after, removal, navigation, and ownership-sensitive
teardown; TailLinked also has append and last access. Added linear get_count and
get_at to all three linked variants (not yet directly exercised).

Job2581 exited zero: seven execution cases passed at native O0/O2, with a clean
Release build. Later job2588 exited one: eight of nine execution cases and the
one intended LYC304 rejection passed. The passing additions demonstrate that a
child finalizer sees membership and that a non-child parameter in position one
is rejected. Current failing counted-child positional insertion is retained:
LYC308 at relations-tail-linked.ly:60, because nullable predecessor unwrap
cleanup inside prepare is conservatively classified as possible link mutation.
Do not call this suite green. Investigation located ApplyClassEffect in
LifetimeChecking.cs; no cleanup/effect rule has been changed. A bounded checker
correction requires discussion rather than weakening preparation safety.

Setup/edit failures: two exact-anchor preflights refused before any writes.
Initial fixtures used multiple explicit same-class destroys and correctly hit
conservative cleanup restrictions; they now reattach removed children and use
owning teardown. Counted children require refs, not owns; corrected fixture
still exposes the distinct preparation-cleanup limitation above.

Deletion-tolerant generator traversal remains deferred by the language contract;
no safe modifier or saved-next safety promise was introduced. Ordinary traversal,
DoublyLinked insertion, ArrayList, direct lookup tests, and additional atomicity
checks remain unfinished. No broad campaign, commit, installation, or push ran.


### Borrowed participant receiver correction

Bill authorized tracing and correcting the counted predecessor failure. Actual
IR lowering borrows relationship participant parameters on entry/name reads;
postfix nullable unwrap preserves borrowed-handle ownership. The checker instead
scheduled an owning temporary for every computed receiver, inventing finalizer
cleanup for `previous!` inside prepare. RegisterComputedReceiver now peels groups
and postfix unwraps only, then uses the same BorrowsParticipantParameter predicate
as lowering. Such a borrowed name gets no invented receiver holder; calls and
other computed receivers retain their previous cleanup treatment. The release
effect prohibition itself is unchanged. This is not a general alias-count proof.

An initial edit used nonexistent SyntaxNode.Text and unary rather than postfix;
the build failed before tests. Corrected to existing Text(node) and Postfix.
Job2608 exited zero: clean Release build, all nine execution cases (native O0/O2)
and one intended rejection passed. Logs /tmp/ch30-borrowed-receiver-build-b.log
and /tmp/ch30-borrowed-receiver-tests-b.log. Targeted existing preparation checks
ran separately as job2611, terminal exit zero: deferred cleanup execution and both nested-cleanup/direct-write refusals passed. Log: /tmp/ch30-prepare-boundary-tests.log.


### DoublyLinked positional operations and traversal boundary

Added prepend, insert_after(self, child, previous), and
insert_before(self, child, next). Null previous means prepend; null next means
append. Preparation validates attachment before changing either endpoint.
Direct lookup returns a checked C, not nullable C; the first fixture incorrectly
unwrapped it and was corrected without changing the API.

Member generators are currently rejected by the compiler. An attempted ordinary
values/reverse_values implementation failed admission and was removed. The
fixture now traverses using public get_first/get_next and get_last/get_previous.
No generator-support or deletion-tolerant traversal contract was silently added.

Job2631 terminal exit zero: clean Release build and ten execution cases at native
O0/O2 plus one intended rejection passed. Includes positional insertion, indexed
lookup/count, forward/reverse navigation, counted-child accounting and finalizer
membership visibility. Logs /tmp/ch30-navigation-build.log and
/tmp/ch30-navigation-tests.log. Earlier failed probes remain preserved.

ArrayList inspection: BindMultiClass rejects class-handle array physical fields
before persistent storage validation. Supporting stable-slot relationship arrays
requires auditing storage/retain/drop and relationship accounting together, not
merely removing this guard. No array-storage extension has been made.


### ArrayList storage extension — unfinished construction boundary

Bill authorized the bounded relationship-array representation extension. Added
SemanticType.IsParticipantHandleArray as a Common declaration / Semantics body:
only direct arrays of a real relationship participant qualify. Admission uses
that predicate; IR selected slots are managed borrowed handles, while buffers
retain ordinary array storage cleanup. Direct whole-buffer field replacement is
rejected to avoid mixing owning-array and relationship retention. Managed buffers
are source-initialized empty, matching explicit emitter field initialization.
This is a partial implementation, NOT certified array ownership behavior.

Added stable-slot ArrayList draft with insert/remove/get_at/get_index, resize that
detaches truncated memberships, owning destruction while attached, and refs
detachment. Added two focused fixtures for holes/slot reuse and counted cleanup.
Job2692 terminal exit one: C# build succeeds; existing ten executions and one
rejection still pass; ArrayList ordinary case rejects uninitialized child index,
counted fixture had incorrect finalizer syntax. Syntax corrected afterward to
existing `final func finish(self)`; not rerun yet. Logs:
/tmp/ch30-array-build-d.log and /tmp/ch30-array-tests-d.log.

Pending language decision: relationship-contributed scalar bookkeeping currently
requires constructor initialization; no constructor-extension contract found.
Proposed zero/default initialization only for relationship-contributed scalars,
not ordinary fields. Not implemented. Array runtime accounting, alias/bulk-buffer
mutation boundaries, truncated-slot cleanup, and nonparticipant/nested-array
refusals remain unverified. Existing Chapter14 field-array rejection must be
reviewed against the approved narrower admission, not silently weakened.
Repeated literal-anchor preflights refused without writes; earlier library parse
and finalizer syntax failures are preserved, not counted as semantic checks.
No broad campaign, commit, installation or publication performed.


### Dense ArrayList: accepted correction and focused result

Bill corrected the Rune-derived hole-preserving draft: insertion appends; removal
swaps the last child into the hole, updates its index and reduces length. Sorting
is deferred. Bill approved default-zero child index. Relationship-contributed
scalar bookkeeping now starts at zero/default; ordinary class fields retain
initialization requirements. Earlier stable-slot/pending-initializer notes above
are superseded, not current requirements.

The library exposes append/remove and read-only length/child/parent/index access,
not public resize or arbitrary-slot insertion. Removal clears the old tail before
shrinking; relocation neither attaches nor detaches the moved membership. Owning
teardown destroys the last child while attached; refs teardown removes it. Both
re-read after cleanup. Physical slots remain private borrowed links; the buffer
itself retains normal storage cleanup.

Job2698 terminal1: ordinary swap-removal passed; counted fixture lacked Graph's
constructor. Fixed fixture setup. Job2702 terminal0: counted case passed O0/O2.
Job2704 terminal0: 14 execution cases at native O0/O2 and four intended refusals
passed. Covers empty/single removal/reuse, index changes/default/reset, finalizer
membership, counted release exactly once, and whole-buffer replacement plus
unrelated/nested handle-array refusals. Logs /tmp/ch30-dense-build.log,
/tmp/ch30-counted-array-tests.log and /tmp/ch30-dense-coverage.log.

Job2706 terminal0 confirmed existing Chapter14 owning-array replacement source
rejects LYC308 under the new admission contract, rather than blanket representation
LYC306. Retained source unchanged; case renamed and expected diagnostic updated.
Log /tmp/ch30-old-array-boundary.log. No weakening to arbitrary nonzero failure.

Focused Release/default-layout evidence only: no broad regression, allocation
instrumentation, debug/layout certification or general atomicity proof. Alias
paths/refusal atomicity and remaining chapter work still need review. No sorting,
member generators, reviewer/student trial, commit, push or installation performed.

### Managed-buffer alias audit: confirmed open safety boundary

Job2712 compiled a relationship method containing `let alias = self.slots;
alias = []` with exit zero (`/tmp/ch30-alias-audit.RgRqKG/main.ly`). This was
a compile-only probe; the potentially invalid cleanup was not executed. The
direct field replacement refusal does not follow local aggregate aliases.
CheckReference also admits the buffer through ordinary array references; fixing
only direct local assignment would leave helper and indexed-alias paths open.
The 14 passing execution cases do not certify these paths.

Proposed, not yet approved or implemented: keep managed participant buffers
restricted to direct relationship operations, refusing whole-buffer borrowing
or passing as ordinary arrays, rather than inventing ownership provenance for
ordinary aliases. Direct indexing, length and controlled resize remain needed.
A broader alternative would carry managed-storage policy through references
and helper contracts; that is not part of the present implemented slice.

### Direct managed-buffer access enforced

Bill approved the direct-access restriction. After body discovery and before
lifetime analysis, the checker walks checked bodies and validates resolved
managed-field uses. Only direct index selection, the resolved built-in len,
and resolved resize/reserve/truncate receiver calls admit the buffer itself.
Ordinary aliases, references, copies, helper arguments and grouping reject
with LYC308. No new ownership registry, alias provenance or lowering changes.
The relationship implementation still owns the obligation to clear memberships
before shrinking; this check is not an algorithm correctness proof.

Initial builds failed because traversal attempted the private Children collection;
corrected to public ChildCount/ChildAt. Final Release build is warning-free
(`/tmp/ch30-buffer-access-build.log`). Job2734 exited zero: 14 execution cases
at native O0/O2 and nine intended refusals, including the original alias bypass,
explicit reference, copy, helper argument and grouped alias
(`/tmp/ch30-buffer-refusals.log`). No broad campaign, Debug/layout certification,
commit, install or publication. Earlier open alias finding is resolved for this
direct-access contract, not by supporting general managed-buffer aliases.

## Completion work: construction text and focused verification

Bill requested continuation of Chapter 30 to completion. Wrote `book/chapter-30.md` and `graders/ch30/README.md`, using the agreed dense append/swap-remove contract, relationship defaults, and direct-access buffer restriction. Sorting/member generators remain deferred. Expanded one-line library blocks for readability with a non-whitespace-equivalence check. No semantic change was intended in that formatting pass.

Job 2755 exited 0: offline Release build (`/tmp/ch30-final-focused-build.log`), all 14 execution cases at native O0/O2 and nine compile refusals (`/tmp/ch30-final-focused.log`), then the exact chapter walkthrough. Walkthrough stdout was `count=2; last=30; index=1` and `removed child is detached`, each newline-terminated, with empty stderr; `/tmp/ch30-spin.stdout` and `.stderr` retain output. This is an agent demonstration, not Bill's acceptance.

The code-review primary-skill selector failed twice even after successful skill activation. No review occurred in those refused launches. One read-only code reviewer was then admitted with inherited active instructions as `ch30-code-review-inherited` (job 2761). It was instructed not to build, run tests, edit, recruit reviewers, or expand requirements. Debug focused build/suite job 2762 is pending at this entry. No full-book campaign, performance run, student reconstruction, commit, push, or installation was started.

Job 2762 exited 0: offline Debug build `/tmp/ch30-final-debug-build.log` and all 14 execution cases at native O0/O2 plus nine refusals `/tmp/ch30-final-debug.log`. Both focused configurations are now verified. This does not certify SoA/runtime-debug layouts or the full retained book suite.

## Consolidated code review

The sole read-only code reviewer (`ch30-code-review-inherited`) returned no required corrections. It inspected source, the public grader, chapter and saved focused evidence; it did not run additional tests. Generic array shrink cleanup remains ordinary cleanup: the relationship implementation must clear discarded membership slots before shrinking. The review does not establish broad regression, alternate-layout, or human acceptance. A stale constructor-admission comment was corrected to describe scalar defaults and empty managed buffers as well as nullable links; executable code is unchanged. The first comment-edit preflight failed without writes; a subsequent shell command masked its status. The corrected fail-fast edit uses the actual source anchor.

## Text review and completion boundary

The sole read-only text reviewer (`ch30-text-review`) returned no required corrections. Its optional API clarification was incorporated: ArrayList child getters are named together, and index zero alone does not establish attachment. No executable source or grader expectations changed after the verified focused runs except a comment correction. Both reviews were source/evidence inspections, not new test executions. Chapter 30 implementation, teaching, public focused grader and the executed walkthrough are ready for Bill's acceptance. Broad checks remain unperformed under the no-long-tests instruction; no student reconstruction, human walkthrough acceptance, commit, push, installation or print-render verification is claimed.

## Authorized commit and advancement

Bill approved the scoped Chapter 30 commit after agreeing to the proposed next direction: static capabilities for generic code before hashing collections, rather than adding runtime dispatch without a demonstrated requirement. He is away on his phone; Chapter 30 human walkthrough acceptance remains deferred, not claimed. Advancement is authorized with that explicit limit. Focused Debug/Release and executed walkthrough evidence above remain the verification boundary; broad campaigns are still stopped. No push or installation is authorized by this commit.

## Human walkthrough acceptance and constructor correction

Bill identified that the walkthrough constructed Node objects without their owning Graph. Corrected Node's constructor to accept Graph, initialize value, and call graph.nodes.append(self), establishing both relationship ends before returning. Call sites now pass graph and no longer perform delayed initial attachment. The intentional remove/reattach demonstration remains unchanged.

The corrected walkthrough was compiled and executed locally (job 3421): exit zero, the exact two documented stdout lines, and empty stderr. Bill subsequently reported that adding a final func to print node values worked, and explicitly accepted Chapter 30 including the walkthrough. He authorized this scoped follow-up commit and will handle pushing. No new broad tests, student reconstruction, installation, or print-render verification were performed.

Lesson: correct final graph state is not enough for a teaching example; constructors must establish the owning relationships required by our methodology.
