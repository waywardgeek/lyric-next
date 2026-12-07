# Chapter 32 development — Hashing relationships and Dict

## Agreed scope

Bill agreed to combine the hashing relationship and genuine generic `Dict<K,V>` in Chapter 32, then implement `Sym`. The later Rust hashbrown port receives its own codebook. This increment uses a small XOR/rotation/wrapping-multiply mixer, not a benchmark-winning hash campaign. Work is personal and interactive with short focused checks; no broad tests, student trial, commit, push or installation is authorized yet.

## Initial source inspection

The current library is in flat files such as `stdlib/relations-array-list.ly`, not a relations directory. Existing ArrayList demonstrates maintained parent/child endpoints, borrowed handle buffers, constructor-time attachment through the owning parent, and teardown while attached. It is a reference for ownership, not a hash algorithm.

The spec's older HashedList raw-u64 description is not the agreed actual-key equality contract. Dict's published contract uses Hashable keys, updates the actual entry on set, returns false on absent removal, exposes read-only keys, and owns entries. No implementation is inferred from that specification.

`BindMultiClass` currently reads every interface argument as a concrete class endpoint. `ValidateMultiClassTemplate` requires exactly two participants for a relationship. Consequently a reusable key-typed relationship needs a deliberate distinction between role-bearing class participants and ordinary type parameters. Proposed surface: `HashList<parent P, child C, K>`, preserving exactly one parent and one child; K is substitution vocabulary, not a third owner. Bill correctly noted that this syntax is already supported by the parser. This is an implementation gap, not a request for new declaration syntax. Key-selection syntax and generic relationship instantiation still require investigation; no compiler edits or behavior tests have been performed.

## Next decision

Complete the existing syntax through semantic binding rather than hardwire u64 keys or duplicate the table inside Dict. Build a minimal binding regression before table algorithms. Preserve canonical types and specialization/relationship ownership; do not convert type arguments into fake participants.

## Syntax correction and baseline probe

The parser InterfaceTypeParameter accepts parent/child markers optionally, then a name and optional constraint. A minimal `interface HashList<parent P, child C, K> {}` passes parsing but the current Release compiler rejects it with LYC303 at the interface: exactly one parent and one child participant required. The validator incorrectly treats all three parameters as participants for this shape. The disposable --check probe exited 1. The initial framing as a new syntax decision was incorrect; investigate and complete semantic support for the already-parsed form. No compiler edit yet.

## Verified ordinary relationship type-argument slice

The compiler now separates ordered type arguments from actual participant endpoints. `MultiClassArgument` is owned by its instantiation and tracked as a reverse canonical-type dependency. Constructors establish both ends with rollback; destroying a referenced type retires the dependent instantiation, whose destruction drains arguments before other owned work. `SemanticType.IsUnlinked` includes these dependencies. This lifecycle was reviewed in source, not experimentally leak-tested.

`TypeArgumentArity` and `ParameterRoleAt` describe declaration positions; existing participant operations describe endpoint positions. `ParticipantParameterIndex` maps between them. The binder resolves every ordinary type using ReadType, validates class/ownership/labels only for participants, and uses every canonical type in instance identity. Substitution aliases cover every type argument, but only real participant aliases receive endpoint-view membership. Ordinary K cannot contribute a class block or carry a participant label. Duplicate impl declarations remain rejected; this change does not relax that contract. Interface type-parameter constraints and generic Dict integration have not been established by this slice.

The public retained grader is graders/ch32/relationship_parameters.py. Its original full fixture had incorrect endpoint/ownership syntax; correcting it to colon labels plus trailing owns reached the intended semantic baseline. After implementation, two expectations were corrected to preserve existing diagnostics: duplicate impl is LYC302, and a class contribution for ordinary K is LYC301. Four executions (i32, bool, ordinary argument first and between roles) pass at O0/O2, and five compile refusals pass. A further six selected executions from Chapters 30/31 pass at O0/O2: owning OneToOne, independent labels, ArrayList swap removal, structural method constraint, inheritance, and annotated constraint.

Latest terminal-zero receipt is job 3737: /tmp/ch32-refined-build-b.log (zero-warning Release), /tmp/ch32-refined-tests-b.log, /tmp/ch32-prerequisite-regressions-b.log. Earlier loop cleanup failed build with CS0136 (counter shadowing); naming the nested counter by its role corrected it before these checks. All-file preflight failures saved no wiring changes. Whitespace check passes. No broad suite, hash table, dictionary, installation, commit, or publication is claimed.

Next: test concrete generic endpoint binding and inspect how a reusable generic Dict can declare its relationship. Do not assume ordinary K support implies generic implementation declarations already work.


### Concrete generic endpoints and remaining template boundary

A disposable KeyedSlot probe with Graph<T>/Node<T>, concrete i32 endpoint
applications and constructor-established attachment passed native O0/O2.
The case is now retained in relationship_parameters.py. The complete bounded
prerequisite group passed five executions at O0/O2 and five refusals; outer
job 3755 exited zero, including git diff --check. Receipt:
/tmp/ch32-endpoint-retained.log. No compiler changes or rebuild in this slice.

The corresponding `impl<T> KeyedSlot<Graph<T>:slot, Node<T>:owner, T> owns`
parses but BindMultiClass explicitly refuses its TypeParameters with LYC306.
The specification already describes generic implementation templates and
concrete-use specialization. This is an implementation gap, not new syntax.
Generic endpoints are therefore proven only for concrete implementations.
The exploratory template failure is not retained as a permanent refusal test.

Before implementation, settle inference scope: Dict<K,V>/Entry<K,V> can reveal
all template arguments from either endpoint; Parent<K>/Child<V> cannot.
Recommended initial bounded support infers all variables from one concrete
endpoint and refuses underdetermined patterns rather than searching arbitrary
combinations. This recommendation is pending Bill's decision, not adopted law.
No hash table, Dict, generic impl specialization or lifecycle experiment was
implemented here. Initial probe setup used nonexistent SOURCE; initial retained
edit used nonexistent POSITIVE_CASES. Both failed before compilation/writes,
respectively; corrected runs use CONTRACT + PROGRAM and CASES.


### Generic implementation discovery — approved bounded inference

Bill approved inferring all template variables from either concrete endpoint,
with explicit refusal of underdetermined patterns rather than combination search.
Implemented checker-local pending nominal types, readiness/re-entry guards and
source-origin tracking. Completed nominal class specializations enqueue discovery;
recursive nominal construction finishes before the queue drains. Each endpoint
pattern must contain every implementation variable. Canonical nominal template
identity and recursively matched arguments supply substitutions. Temporary
substitution scopes affect argument resolution only; existing instance-owned
contribution scopes and explicit lifetime relationships remain unchanged.
Repeated discovery from the same source reuses the canonical relationship instance;
a distinct duplicate source still receives LYC302. No persistent template registry,
synthetic endpoint, runtime dispatch or new ownership model was added.

Release build /tmp/ch32-generic-impl-build-c.log succeeded with zero warnings/errors.
Initial prototype build caught nonexistent First helper and nullable contract flow;
corrected to actual leading-header inspection. Earlier anchor refusals wrote nothing.
One failed preflight command accidentally built unchanged source due to missing
set -e; that exit was not treated as implementation verification.

Job 3786 terminal zero: generic_implementations.py five executions (native O0/O2)
and four intended refusals; relationship_parameters.py five executions and five
refusals. Receipts /tmp/ch32-generic-impl-retained-a.log and
/tmp/ch32-generic-impl-prerequisite-a.log. Coverage includes two type parameters,
child-first discovery, distinct specializations, owning finalizer execution,
underdetermined unused template rejection, duplicate origin and ordinary argument
label rejection. These are bounded behavior checks, not broad regression or
compiler-model leak proof. Generic impl where/annotated constraints remain the
next implementation slice; HashList and Dict are not yet implemented.

### Generic implementation capability annotations

Generic implementation parameters now accept the existing parsed annotation form,
for example `impl<K: Hashable, V>`. Once endpoint matching infers concrete types,
the checker invokes the same CheckNamedStructuralContract operation used for
function constraints, before BindMultiClass admits contributions or memberships.
Temporary substitutions remain declaration-package-parented and are destroyed in
finally. No second capability registry or persistent ownership mechanism was added.

Fresh parser inspection corrected an earlier assumption: implementation parsing
currently has no trailing where-clause production. This slice does not add one;
the existing unsupported-shape rejection remains. The preceding note's statement
that annotated constraints are pending is superseded by this result.

Warning-free Release build: /tmp/ch32-constraints-build.log. Job 3803 terminated
zero: /tmp/ch32-constraints-tests-b.log records seven executions at native O0/O2
and six intended refusals. New coverage accepts integer and byte-array Hashable
arguments and rejects floats and unknown contracts. The first test command failed
in Python because the fixture constant was misnamed; after correction the byte
case exposed a fixture ownership error (returning a borrowed array without copy).
The fixture now explicitly copies its return. Capability satisfaction does not
waive ordinary aggregate ownership. git diff --check passed. These are focused
checks, not a broad regression or lifecycle leak experiment.

HashList/Dict remain unimplemented. Reusable key selection and key stability are
still a public API decision; no rekeying or hash-only identity contract was added.

### Stable-key boundary and key access

Bill approved stable keys while attached and no rename API for this chapter.
Duplicate insertion must refuse without changing endpoints; actual key equality
resolves hash collisions. Dict will own independent key storage and expose no
writable key access. This does not establish a policy for arbitrary mutable
reference-bearing keys.

Disposable key-access probe (job 3820, terminal zero) executed at O0/O2 and is now
retained in generic_implementations.py. Relationship participant code can invoke
ordinary child get_hash/key_equals operations; those methods can access private
generic key storage. No additional compiler change was needed. Initial attempts
failed fixture anchors, Python runner lookup and generated source syntax before
this verified result; they are not compiler regressions.

Marked add/remove bodies cannot return early. Planned duplicate refusal therefore
belongs in an ordinary try_insert operation before a marked attachment operation;
compiler membership accounting remains on the successful structural path.

### Key-access integration and initialization boundary

The same ordinary type parameter name on a generic endpoint and relationship
(e.g. K in both) exposed an uncaught duplicate-symbol error during contributed
method binding. Reduced one-slot fixture reproduced it. Check.cs now reuses an
already visible SymbolKind.Type binding only for a nonparticipant argument of the
same canonical type; participant aliases/view registration remain unchanged.
Warning-free Release build /tmp/ch32-key-alias-build.log. Job 3838 proceeded past
retained tests (9 executions at O0/O2, 6 refusals, all passed) before failing its
separate table prototype; combined exit was 1, not a green overall receipt.
Retained receipt: /tmp/ch32-key-alias-tests.log.

Disposable scalar index prototype: /tmp/ch32-hash-index.ly, driven by
/tmp/ch32-hash-probe.py. NOT library implementation or passing evidence. It uses
control-byte fingerprints plus actual key equality, bounded linear probing,
tombstones, and scratch-buffer reindexing without membership changes. Grouped
Swiss probing and ordered traversal are not implemented. Prototype currently
blocked on ordinary control-array initialization. Relationship fields reject
initializers; constructor helper calls cannot bypass definite initialization.
Ordinary class declaration defaults are likewise unsupported (struct defaults
are different). Current prototype helper form fails LYC328; initializer form
failed LYC306. No compiler initialization changes have been made.

Proposed decision for Bill: relationship-contributed ordinary arrays start empty,
while retaining ordinary value ownership/copy/destruction semantics. This would
not grant managed-handle buffer privileges or general class field defaults.

### Empty contributed arrays and scalar table prototype

Bill approved empty initialization for ordinary arrays contributed by actual
relationships. He emphasized that object table slots may all be null. The checker
now seeds contributed arrays as definitely assigned under the existing non-None
relationship-policy gate. Backend construction already emits empty descriptors;
no emission change was needed. Ordinary array ownership is unchanged, and ordinary
class array fields still require initialization. Warning-free Release build:
/tmp/ch32-array-default-build.log. Dedicated relationship_parameters.py receipt
/tmp/ch32-array-default-tests.log: six O0/O2 executions and six refusals passed,
including empty state, independent copying, and ordinary-class rejection. Its
combined command job 3862 later failed a separate prototype, not this suite.

Bill authorized cheat-sheet updates. Added current Chapter32 scope/initialization
rules and corrected an explicit stale float-formatting statement as frozen history.
Read the sheet through line665 in bounded calls; fresh command excerpts differed
from earlier reported contents, so changes used exact fresh anchors. Do not infer
concurrent editing without evidence or claim all historical contradictions audited.

Prototype failures exposed several fixture mistakes: built-in capacity cannot be
shadowed; slot arrays must be [C?], not [C], to permit null; unwrap only under an
occupied control byte. Required insertion now occurs before assert, since unsafe
mode erases assertion evaluation. No compiler privilege changes were made for null
slot writes. Job3869 first lookup passed O0/O2, receipt
/tmp/ch32-array-default-probe-d.log.

Job3877 terminal zero, /tmp/ch32-hash-behavior-c.log: three O0/O2 execution cases
passed (growth to24, removal/tombstone lookup, deliberately constant-hash modified
prototype diagnostic, and independent byte-key ownership across those cases).
This is still disposable scalar linear-probing code /tmp/ch32-hash-index.ly, driven
by /tmp/ch32-hash-probe.py and /tmp/ch32-hash-behavior.py, not a shipped HashList or
Swiss grouped probe implementation. Collision case modifies both hashing paths;
replace it with a proper constant-hash key contract for retained library grading.

Unresolved: /tmp/ch32-hash-behavior-with-duplicate.py preserves a cross-parent
remove/reinsert duplicate-refusal test. Chained nullable-parent comparison first
needed an explicit nullable local; final cleanup then rejects table.destroy with
LYC330 after destroying the detached duplicate/source table. No successful duplicate
rollback/lifetime result claimed. Growth/removal was isolated rather than weakening
lifetime checks. Need investigate that scenario and retain proper library tests,
then implement grouped probing, ordered variant, and genuine Dict. No broad run,
commit, installation, or chapter completion.

### Duplicate refusal and inherited capability access

- Single-parent duplicate probe: detach original key 7, construct replacement key 7, refuse reattaching original; false result, null original parent, unchanged length 1, lookup retains replacement identity. Complete original/table cleanup passed native O0/O2 (`/tmp/ch32-duplicate-one-parent.log`, job 3886 exit 0).
- Cross-parent diagnostic remains limited by conservative lifetime effects: destroying one same-type parent can invalidate another reference. No lifetime rule weakened. Omitted-cleanup variants were diagnostic only, not retained acceptance.
- Real constant-hash struct key exposed inherited capability visibility: recursive base checks used the base declaration's source module instead of the original constraint source. Local contract passed; std.Hashable failed inherited equals despite public methods. CheckStructuralInterface now carries transient accessOrigin through inheritance, while requirement resolution and diagnostics retain declaration scopes. No persistent model state added.
- Warning-free Release build and unchanged-table real collision test passed: 24 colliding keys across growth, remove key 7, find key 23 beyond tombstone, length 23 (`/tmp/ch32-inherited-access-build.log`, `/tmp/ch32-real-collision-fixed.log`, job 3905 exit 0). Replaces the evidentiary need for mutating hash paths in the earlier diagnostic, not yet a shipped library grader.
- Retained graders/ch31/visibility.py now covers inherited public/private imported implementations and caller-defined public types against imported direct/inherited contracts. Six executions at O0/O2 and four refusals passed (`/tmp/ch32-inherited-access-expanded.log`, job 3908 exit 0); git diff --check clean. No broad campaign or leak claim.
- HashIndex remains a disposable scalar-probing prototype, not finished HashList/Dict. Grouped probing, ordered behavior, public library tests and teaching remain unfinished.

## Grouped unordered index and library integration

Added `stdlib/relations-hash-index.ly`, `std.relations.HashIndex<P,C,K>`.
Eight-slot groups use triangular probing over power-of-two group counts. Lookup
checks an entire group's fingerprint candidates and actual equality before an
empty byte terminates search; deleted bytes do not terminate. Controls use zero
for empty, one for deleted, and high-bit fingerprints for occupied slots. Growth
moves borrowed nullable child handles through scratch, clears slots before shrink,
and preserves membership, identity and length. Private marked `attach` is reached
only after public `try_insert` duplicate checking; supplied key must match the
child's stable key. Keys may not change while attached; no rename operation.
This is scalar grouped probing, not SIMD/performance validation. Ordered traversal
and Dict remain unfinished.

Prototype grouped checks passed (job3916), but moving to the real library exposed
module reachability: public user key operations were rejected because a library
cannot reverse-import its caller. The first expression-ParticipantView exception
admitted direct parameters but not buffer-loaded children or ordinary K arguments.
Replaced it with `MethodAccessible` using the enclosing instance's authoritative
canonical arguments. Public operations on explicitly bound argument types are
available; private operations and unrelated types retain ordinary access rules.
`SemanticSymbol.IsPublicDeclaration` is declared in Common and implemented in
Semantics. No permission state is copied onto values. This remains a relationship
binding rule, not a general module-availability relaxation.

Retained `graders/ch32/hash_index.py` imports the actual library, not an embedded
implementation. Job3957 terminal zero: warning-free Release; four executions at
native O0/O2 (growth/removal, independent byte key, real constant-hash struct key,
single-parent duplicate refusal with complete cleanup); three intended LYC301
refusals (private attach, hash and equality); existing expanded Chapter31 imported
visibility group also passed. Logs: `/tmp/ch32-library-final-build.log`,
`/tmp/ch32-library-hash-final-d.log`,
`/tmp/ch32-library-visibility-regression-d.log`. Whitespace check clean.

Editing failures: early grouped replacement omitted helpers and mixed control
encodings; restored complete consistent code before passing. Repeated access-patch
preflights refused without writes; three similar call branches required selecting
the class branch explicitly. Retained fixture extraction initially invoked a
diagnostic runner; no build then. Duplicate fixture guessed Item/Node instead of
actual Entry/owner, corrected before passing. These were author/setup failures,
not accepted compiler behavior. No broad campaign, commit or install.

## Generic Dict consumer verified (bounded Release checks)

Added `stdlib/dict.ly`, `std.collections.Dict<K,V>` and ordinary identity-bearing
`DictEntry<K,V>`. The owning HashIndex controls entry lifetime; a non-owning dense
ArrayList enumerates the same entries for `keys()` without exposing hash slots.
Entry constructors copy key/value storage before establishing both relationships.
`set` assigns an existing entry's value, preserving identity and normal release
behavior; `get` returns the actual entry; `remove` destroys it and missing removal
returns false. Private key storage has a copying getter; `keys()` returns copies.
No iteration order is promised. The weak enumeration relationship does not add an
owner; ordinary destruction detaches both relationships.

The imported Dict exposed a missing generic-library availability rule. Public
operations on canonical explicitly bound type arguments must be available without
a reverse import of the caller. Deferred relationship constraint checking now
carries this transient permission through inherited requirements. Ordinary method
access also consults the existing GenericSpecialization bindings, in addition to
relationship arguments. Private methods remain inaccessible. One build failed
because BindingAt returns SemanticType directly, not a wrapper; corrected before
behavior checks. No additional permission registry or persistent state was added.

Evidence: job3979 terminal zero, warning-free Release build
`/tmp/ch32-dict-build-f.log`, initial four Dict executions/two refusals and existing
visibility six executions/four refusals. Final job3981 terminal zero:
`/tmp/ch32-dict-final-tests.log` four executions/four refusals;
`/tmp/ch32-dict-index-regressions.log` four executions/three refusals, plus clean
`git diff --check`. Executions ran native O0/O2. Dict covers identity-preserving
updates, writable values, copied byte keys/values/key snapshots, genuine constant
hash collisions over growth/removal, key privacy, float refusal, public/private
custom key implementations, and counted value finalization on replacement,
removal and owning table destruction. No broad regression, leak proof, ordered
variant, completed teaching/review/walkthrough, commit or installation claimed.

## Accepted chapter boundary: unordered index and Dict

Bill accepted the recommendation to finish Chapter 32 with the reusable unordered
HashIndex and genuine Dict, deferring ordered hashing to an executable
relationship-composition increment. Existing `extends` supplies structural
prerequisites, not contributed storage/operation composition. Independently public
hash/list memberships could diverge; duplicating the hash implementation is not
the chosen workaround. Dict's internal weak enumeration list promises no order
and is not an implementation of the deferred ordered API. No new test or
completion claim follows from this scope decision. Teaching, review and human
walkthrough remain unfinished.

## Construction teaching and short retained group

Added Chapter 32 construction draft, two source-checked relationship diagrams and
coverage inventory, public grader contract, and retained ordinary-array defaults
checks. The new positive passed; the ordinary-class refusal correctly uses LYC328,
not the initially guessed LYC301. No compiler behavior changed for that correction.
Job 4031 exited zero: relationship parameters 6 execution/6 refusal, generic impls
9/6, array defaults 1/1, HashIndex 4/3, Dict 4/4: total 24 execution cases at O0/O2
and 20 compile refusals. Logs: /tmp/ch32-teaching-<grader>.log. Whitespace passed.
Inputs were held fixed until terminal receipt. This is a short current-chapter
suite, not a whole retained campaign.

Walkthrough initially used a guessed --run flag and nested escaped interpolation
quotes. Corrected to the established compile-to-executable CLI and named Boolean
results. Extracted program then matched exact three-line output and empty stderr.
Job 4034 executed the published shell block including local build and trap cleanup:
exit zero, expected program-output suffix, empty stderr. SDK build output precedes
program output. No human walkthrough acceptance is claimed.

Scope decision and spec updated: unordered HashIndex plus Dict now, ordered
hashing deferred to executable relationship composition. Dictionary literals are
not established by this library work. Diagram sources rendered and pixels
inspected; label spacing still deserves final layout audit. Teaching/source audit
and consolidated reviews remain pending; no broad test, commit or installation.

### Consolidated code review and guarded dependency removal

The single code reviewer identified one required correction: type-side
RemoveMultiClassArgument could detach a published dependency while its instance
was live. Added validation before mutation: allow an unpublished attachment
rollback, or a destroyed argument of a destroyed instance; reject live removal
with both ends unchanged. Reviewer finished/stopped; no rereview requested.
Other review limits remain: no broad cumulative campaign, student reconstruction,
performance certification, or general leak proof. Per-file counts in the report
were checked against original receipts; recorded 24 executions/20 refusals stand.

Added a Python-owned model grader with a C# observation adapter over real compiler
sources. Initial adapter attempts used incorrect APIs and an inappropriate reused
harness entry point; no observations ran. Next the execution fixture needed CLI
setup, so reduced it to a relationship-only source without printing or standard
library dependencies. The resulting model probe passed two observations at job4108:
live removal refuses without mutation; destroying a type retires the instance and
clears bindings. Unpublished construction rollback remains source-reviewed, not
experimentally certified. Sensitivity and affected program reruns recorded next.

### Final review corrections and ready-for-human boundary

The code-review guard is verified by two model observations in
/tmp/ch32-argument-model-final.log. An isolated copy with the guard removed is
rejected by false model observations (/tmp/ch32-model-sensitivity-final.log), not
an arbitrary crash. First mutation attempt reached corrupted-state teardown; the
observer now emits failure immediately rather than destroying known-broken links.
Outer sensitivity job4112 exited zero. No live source was mutated for sensitivity.

The one text review completed and stopped. Applied its two substantive findings:
teach the live-detachment guard at the argument-lifecycle construction point;
correct grader prose from actual ch10 harness (--emit-c, 30-second subprocess
bounds, no package injection, empty Lyric compiler stderr, native stderr not
required empty). Clarified parsed JSON object comparison for the model adapter.
No second review was requested.

After the warning-free guarded compiler build, relationship_parameters6/6 and
generic_implementations9/6 passed; final job4169 exited zero with array_defaults1/1,
hash_index4/3, dict4/4, inherited visibility6/4 and diff --check. Counts expressed as
executions/refusals; every program execution runs native O0/O2. This covers current
Chapter32 24 executions/20 refusals through serial split receipts, not a new broad
cumulative campaign. Receipt paths: /tmp/ch32-review-{parameters,generics,
array_defaults,hash_index,dict,visibility}.log. Diagrams regenerated and inspected
as pixels after spacing correction. Published walkthrough previously executed
verbatim; Bill has not yet run/accepted it. Chapter ready for human use/acceptance;
no student reconstruction, general leak/performance proof, commit, push or install.

### Overnight closeout authorization

Bill authorized a scoped local commit of current Chapter32 work and the full long
retained suite, with continued monitoring and diagnosed fixes, on 2026-12-07.
Human chapter/walkthrough review is deferred until morning, not accepted. This
supersedes the earlier prohibition on broad tests and commits, but does not
authorize push, installation, network/downloads, restart, student reconstruction,
a new language increment, or the compiler rewrite. Campaign inputs and consumers
will be isolated and serialized; numerical prerequisites precede idle performance.

## Overnight retained-suite migration

The first frozen full-suite campaign stopped in Chapter 13: the negative case
`relationship-signature-extra-argument` compiled successfully rather than producing
`LYC304`. This is a stale grader, not a compiler regression: Chapter 30 deliberately
permits trailing placement arguments after the designated child immediately after
`self`. The retained refusal is now `relationship-signature-misplaced-child`, with
an ordinary argument before the child; it still requires `LYC304`. The focused
replacement passed against the unchanged frozen Debug compiler. Chapter 30's
execution tests retain the positive trailing-argument behavior.

The original failed campaign and its blocked supplemental receipt are preserved.
A separate revision-2 snapshot runs the full plan with fresh receipts; no complete
cumulative success is claimed yet. Public command documentation also now uses
`Lyric.dll`, limits `make test` coverage to Chapters 1–15, and distinguishes the
explicit source-level model probe from black-box program graders. Human walkthrough
acceptance remains pending.

## Revision 2 terminal — blocked on Status receiver API decision

- Core job4269 TERMINAL exit1; supplemental4270 TERMINAL exit1, zero supplemental checks (blocked by core). No live campaign jobs. Revision2 source/logs preserved.
- core-01-15 passed exit0 at 2026-12-07T05:51:03Z; retained-focused passed exit0 at05:58:09Z. retained-later completed114 command checks with16 failures (eight groups in Debug/Release), exit1 at06:15:02Z. Layout/model-syntax stages not run; numerical/performance not run. Overall suite NOT passed.
- All failed logs report LYC308 immutable binding cannot be modified: library_contract, posix_read, posix_write, posix_files, directories, directory_errors, posix_roundtrip, write_all. Exact commands/log paths are retained-later/results.json under campaigns/ch32-full-20261207-r2.
- Diagnosis: stdlib/errors.ly Status.is_ok/code/message use plain self. Chapter31 made plain struct self a mutable borrow; immutable Result.Err match bindings now cannot call these queries. Check.cs lines7898–7912 preserves explicit acquisition for annotated receivers. No implementation fix applied.
- Decision requested: recommend existing explicit const-ref Status receivers and migrate calls to (const ref status).message()/code()/is_ok(), rather than make bindings mutable or add a Status compiler exception. Preserving ordinary status.message() on immutable bindings requires a consequential receiver-language decision. Need Bill's judgment before API migration. Reminders paused at this boundary; unfinished full campaign retained. Human Ch32 acceptance still pending.

## Approved Status query migration and focused verification

Bill approved the explicit const-ref API rather than a compiler exception or a
receiver-language change. `Status.is_ok`, `code`, and `message` now declare
`self: const ref Status`. Current callers acquire `(const ref status)`, including
immutable match bindings and fields; returned temporaries are named first.
Message results remain independent copies. Teaching is corrected in Chapter19
and current examples, rather than asking readers to make error bindings mutable.
The retained Status grader now has four execution cases, including immutable
field access. No compiler algorithm, expected output, or rejection diagnostic was
weakened. Chapter31 structural examples with unrelated `code()` methods remain
unchanged.

The warning-free Release build and focused Status cases passed. The first
14-command migration run stopped after nine passes because the grader loaded
`examples/ch20/write/main.ly`, omitted from the first caller migration. Its log
is preserved under `campaigns/ch32-status-preflight`; six calls in four Chapter20
examples were then migrated. The fresh 15-command hash-guarded run, including
Status SoA layout, completed exit0 (job4317), with terminal/command receipts under
`campaigns/ch32-status-preflight-r2`. This is focused evidence, not a full suite pass.
Lesson: test dependencies include examples read by a grader, not only its script.

Before the next full run, supervisor inspection caught a receipt-key mismatch:
core writes `completed_stages`, while the supervisor read `completed`. The revision3
supervisor uses the actual key. Synthetic empty-plan handoff checks accepted
success/five stages and rejected failure/three and success/four. These verify only
supervisor control, not compiler behavior. Original revision1/revision2 failures
remain intact. Full regression/numerical/performance and human walkthrough are
still pending at this record boundary.


## Full retained campaign completed (2026-12-07)

Frozen revision `ch32-full-20261207-r3` completed all five core stages:
`make test` (Chapters 1–15), the 23-command retained focused matrix, the
114-command later matrix, the 112-command layout matrix, and the 39-command
model/syntax matrix. The later matrix that failed on Status in revision 2 now
passes. All 75 supplemental stages passed, covering the additional native CLI,
Chapter 25 layouts, Chapters 27 and 29–32, the argument-dependency model probe,
and both Debug and Release Ryu setup/numerical runs. Each numerical run passed
all 53 checks. Stage counts are runner commands, not a count of individual cases.

The corrected supplemental supervisor's success handoff was observed in the
real run, not just in the synthetic gate check. Core job 4328 and supplemental
job 4329 both ended with exit 0. The frozen 1,441 tracked files, 80 built compiler
artifacts, and 16 native-reference files matched their recorded final hashes;
all tracked checkout files matched the snapshot before this prose closeout.
Numerical and performance harnesses also verified their consumed input identities.

Performance first encountered two setup mistakes: a wrapper treated the saved
one-stage list as an object and stopped before invocation; then the grader failed
native compilation before timing because `--upstream` named the parent of the
native source directory. Both benchmark scripts copy that argument directly to
the temporary `ryu/` directory, so the corrected argument names the directory
containing `f2s.c`, `d2s.c`, and `d2fixed.c`. The original failed invocation and
logs remain preserved. No measured sample was discarded and no favorable retry
was performed. This is a staging-contract lesson, not a performance defect.

After that path correction, job 4349 passed the unchanged public performance
gate with nine samples and 2,000 repeats. Median elapsed-time ratios to native
were 0.8462 for f32 shortest, 0.9864 for f64 shortest, 1.0788 for fixed owned, and
0.9937 for scientific owned; each is below the 1.10 limit. Preflight live CPU
samples showed 91.33% and 96.52% idle; no other test or build ran concurrently.
The desktop and Ensemble host remained running. The fixed workload has only a
modest margin: these are machine-specific results, not universal speed claims.

Campaign receipts are retained under Cadence's data directory in
`campaigns/ch32-full-20261207-r3`: `terminal.json`, `receipts.json`,
`supplemental-terminal.json`, `supplemental-receipts.json`, the Debug/Release
numerical manifests, `ryu-performance-setup-r2/receipt.json`, raw benchmark logs,
input inventories, and `final-audit.json`. Earlier failures remain separate.
The retained campaign is complete; human Chapter 32 walkthrough acceptance and
student reconstruction are not established by it. No compiler rewrite,
installation, push, or download was performed. The final roadmap and this note
are documentation-only closeout changes made after the frozen test run.
