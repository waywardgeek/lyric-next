# Chapter 4 model decisions during paired construction

Bill and Cadence agreed these changes before implementation. They replace the old
FlowMembership/work-entry prescriptions; the chapter must be reconciled with the
working increment, not mechanically port those structures.

- One create-only canonical type table per process; type identities are also
  create-only. Search the complete proposed key before constructing a type.
  Hash equality alone is not key equality. Permanent storage is not reclaimed at
  analysis teardown. No nominal declaration handles are introduced in this scalar
  increment; future permanence of a type does not make ordinary referents permanent.
- The driver creates the table once and passes it to Compilation. A maintained
  table/compilation relationship supplies navigation without a hidden registry.
- Semantic facts are counted values directly held by syntax and checker locals.
  They carry a permanent type, value/place category and optional integer constant,
  not a resolved symbol. No analysis-owned fact registry or fact work-entry graph.
- Symbols remain ordinary scope-owned declaration identities. An identifier binding
  is an ordinary object with two owning parents: identifier occurrence and symbol.
  Destroying either detaches the binding from the survivor. Scope ownership and
  binding relationships are not implemented yet at this checkpoint.
- Current definite/possible assignment facts belong on symbols. Nested branch
  preservation uses value snapshots, not stack sets/maps, membership objects or
  ordinal lookup arrays. Arithmetic discovery may use labeled temporary node
  fields; no per-expression retained work-entry objects.

## Actual implementation checkpoint

Common type/key/fact declarations, semantic type factory, Compilation table parent
and nullable SyntaxNode.fact are implemented. O0 build/model06 passes with approved
bootstrap SHA256 98ea1a44bc4a3ae42d9d6b37234b40721a09fafbc1e25adf62848be17e355f08.
Source82, recognition165, trees74 and boundaries7 pass; stderr streams empty.
This is model/build integration evidence, NOT semantic checking or runtime type
canonicalization evidence: no checker calls the factory yet. No Chapter4 passes
claimed. No new public modes or grader changes yet.

Failed builds model01–05 are preserved: expression match-arm syntax, name collision
with existing scalar_key, LinkedList prepend versus append, HashIndex.try_insert
requires child AND key, and public hash/equality callbacks with ordinary key receiver.
These were implementation/API mistakes, not demonstrated lifetime-model refusals.
The approved bootstrap's actual HashIndex contract outranks the abbreviated guide.
No bootstrap changes. Read-only pager4693 explicitly killed. No live jobs.


## Scope model and repaired-bootstrap continuation

The scope/binding model now compiles, but has no semantic checker callers yet.
One `SemanticAnalysis` belongs to `Compilation`, not `SourceFile`: all sources
share the compilation's global namespace. Analysis owns scopes; each scope owns
symbols through a name-keyed `HashIndex`. Lexical parent links are nonowning.
Function symbols own their function scope. Symbols retain declaration syntax
through a maintained relationship; identifier bindings have two owning parents,
the identifier occurrence and its resolved symbol.

The binding constructor explicitly borrows its counted syntax parent. The narrow
bootstrap lifetime-checker repair and its evidence are recorded in
`ch04-bootstrap-binding-repair.md` (local commit `f3527df`). Earlier “no bootstrap
change” statements above describe the initial model milestone, not current state.
The original approved bootstrap remains unchanged; subsequent builds use the
separate repaired artifact documented in that report.

Correcting analysis ownership from source to compilation passed an O0 build with
the repaired bootstrap (receipt `build/ch04/analysis-owner`, job 4949, exit 0,
empty stderr). This is compilation evidence only. No `--check` driver route,
signature collection, expression checker, or branch-state algorithm exists yet.
Declaration collection will register all function names before resolving any
signature, preserving forward calls and order-independent no-shadowing checks.
Ordered parameters require ordered navigation in addition to scope name lookup;
HashIndex iteration order must not define call argument order.

## Declaration increment (unfinished chapter)

Added an analysis global-scope role, one located diagnostic with a nonowning source
link, and a nonowning ordered parameter relationship on function symbols. Scope
HashIndex membership still owns each parameter; ordering does not copy symbols.
`semantics/declarations.ly` installs canonical scalar names and print/println/assert
signatures, collects all function names across compilation sources, then resolves
parameter/result types in a second traversal through declaration backlinks.
`string` and `[u8]` resolve to the same permanent ByteArray identity.

Repaired-bootstrap O0 build `build/ch04/declarations05` completed with status 0 and
empty stderr (job 5024). Earlier receipts preserve unsupported explicit std.format
import (LYC004), mistaken enum equality (LYC313; corrected to `is`), and member
access failures (LYC306). Explicit traversal types plus a named receiver corrected
the latter; which individual edit was necessary has not been isolated. No new
bootstrap change or lifetime workaround was made.

A disposable copy under `build/ch04/declaration-diagnostic` injects declaration
collection into the parse-success path, leaving production dispatch unchanged.
Build job 5029 passed. Six runtime cases (job 5032) passed: valid forward signatures,
string/[u8] signatures, duplicate function rejection, parameter shadowing a later
function rejection, unknown type rejection, and unsupported class rejection.
Negative checks required status 1 and the expected diagnostic code/message;
positive checks required status 0 and empty stdout/stderr. This was bounded
diagnostic evidence, not a new public acceptance gate or a full semantic grader.
Production still has no --check implementation; bodies and main validation are
not checked by this pass. Parameter ordering and canonical identity were built
and exercised but not independently asserted by these six cases.

Chapter 4 model prose was reconciled to permanent types, counted facts, two-parent
identifier bindings, scope indexes, direct arithmetic scratch, and per-symbol
value-only branch frames. Expression/flow algorithms remain unimplemented;
remaining chapter/figure consistency review is pending. No chapter completion or
performance parity is claimed.

## Scalar rules and diagnostic anchors (continued implementation)

`semantic_position` derives a text anchor from the full node span by decoding
only its prefix, counting Unicode scalars and folding validated CRLF. Unsupported
class diagnostics now use that anchor rather than the declaration start.
Disposable diagnostics verified `class C` at 1:7/byte6 and after a Unicode CRLF
comment at 2:7/byte16. The first probe assertion incorrectly expected the byte
suffix next to the column; saved output was correct, and corrected assertions
passed without a compiler change. An earlier guarded call-site replacement
failed after the helper files were saved; the actual call was then inspected and
corrected.

Canonical kind queries now implement integer width/signedness, float recognition,
constant representability, lossless widening, and operand-type selection. They
derive properties rather than duplicate canonical metadata. Signed-to-unsigned
widening is forbidden; unsigned-to-signed needs greater width. Arithmetic chooses
an existing operand type, never an invented third type. `u64` range checking avoids
a shift by64, and absent integer constants are not representable values.

`scalar-types01` failed at a line-broken boolean expression; explicit parentheses
corrected the syntax. `scalar-types02` O0 build passed (job5057). An additional
absent-constant guard was built in the disposable diagnostic copy (job5063), and
job5067 exercised canonical reuse, widening direction, signed minimum/positive
range, unsigned maximum, absent constants, plus the two exact diagnostic anchors.
All three invocations passed. Receipts live in ignored
`build/ch04/declaration-diagnostic/{scalar-*,anchor-*}`. Production has no `--check`
route yet; literal/body/flow checking and full retained campaigns remain pending.
No performance parity, full numeric matrix, or Chapter4 completion is claimed.

### Integer-literal increment

`semantic_integer` scans validated decimal spelling once, detects u64 magnitude
exhaustion before host arithmetic, continues to the suffix, and then checks the
chosen type. Suffix overrides integer expectation, otherwise i32 is used. A
separate location node lets direct unary minus validate signed minima as a whole.
Only a successful result constructs a counted fact; no fact is published here.

Production O0 build `build/ch04/integer03` passed. Disposable real-parser harness
`build/ch04/integer-diagnostic` passed nine exact type/sign/magnitude results and
eight exact LYC310 rejections (job 5106), including u64 maximum, larger magnitude,
signed minima, suffix override, underscores, and negative zero. No body checker or
public semantic pass is established. Earlier attempts preserve misplaced method
contract, guessed API names, and harness anchor/field mistakes; these were coding
and harness errors, not Lyric model limitations.

Full Chapter 4/graded-contract reread corrected an overbroad plan: float and byte
literals, general unary operations, and value conditionals remain unsupported.
Only checked integer +, -, * belong here. Existing float identities/widening
support signatures; they do not authorize floating-expression checking.
Structural diagnostic positioning now searches descendants iteratively for the
first text anchor, bounded by its entry root; this latest change awaits testing.

### Expression implementation and HashIndex enumeration boundary

Production O0 `build/ch04/arithmetic01` passed (job 5126), including the new
root-bounded structural diagnostic anchor walk. `build/ch04/expressions02` passed
(job 5135) after replacing the evaluator's in-loop return with explicit loop
completion; the bootstrap did not infer an always-returning infinite loop.
No runtime expression or full Chapter 4 success is claimed. Production still has
no --check route or statement/body checker.

New expression code uses direct node phase/hint/expected fields, read-only
bottom-up discovery, left-before-right evaluation, and cleanup after captured
Result. Calls check ordered parameters through the same symbols as user functions.
Integer +,-,* combine sign/magnitude constants with host-overflow guards, then
check the selected type's range. Unsupported-node names are a mechanical switch
from Common's enum, not another grammar. Full review and runtime checks remain.

Before branch implementation, inspection of the actual repaired bootstrap's
complete stdlib/relations-hash-index.ly established that HashIndex has no
public child enumeration. Public operations are get_length/get/try_insert/remove;
its own teardown scans private slots. Branch saves must visit visible scope-owned
symbols. Proposed remedy: a narrow nonmutating child-enumeration API on HashIndex,
not an auxiliary membership list or syntax reconstruction. This library change
requires Bill's agreement; no library/bootstrap edits have been made for it.

## Integrated body checker milestone

The production driver now accepts `--check` and `--check-library`, running source
validation, tokenization, parsing, declarations, and body checking before silent
success. Analysis stays compilation-owned through cleanup. Direct assignment facts
and nested value-only AssignmentFrame arrays live on symbols; the scope HashIndex
is traversed without membership/key changes. Begin saves incoming flags; Else saves
then flags and restores incoming; Finish merges only continuing arms and pops.
Both arm failures explicitly restore/pop before returning their Result error.
Block scopes retain local declarations but outer joins traverse only the branch-entry
lexical chain. Initializers are checked before name registration; assignment RHS is
checked before marking its destination assigned.

O0 `build/ch04/integrated02` (job5229) passes unchanged semantic82, recognition165,
trees74, boundaries7. Build and each grader status are zero and stderr empty,
explicitly checked by job5235. No O2/full retained campaign or completed source/C#
review is implied. Figures still teach retired graphs and require correction.

Failures preserved: flow01 lacked `package compiler` and produced LYC342; flow02
build5178 passed. bodies01 build5206 passed. integrated01 built successfully but its
first grader invocation incorrectly included `--` (setup failure); corrected invocation
passed63/82. Direct statement If dispatch was missing (17 cases), missing-main anchor
used byte zero rather than the first declaration, and the parser omitted `copy` from
its shared prefix list. Canonical root lyric-grammar.peg already includes copy;
adding it repairs existing grammar acceptance, not a language extension. After those
corrections integrated02 passed all four suites. No grader changes were made.

## Full retained campaign and review corrections

`build/ch04/final01/run.sh` completed (job 5249): remaining O0 source/token/Unicode;
O2 build, source/token/Unicode/recognition/trees/boundaries/semantic; comparison
self-check and explicit PEG corpus. All 13 stage statuses zero and stderr empty.
O0 parser/semantic results remain integrated02. PEG reports 165 entries; Unicode
reports 99,826 NFC vectors, 1,112,064 scalars, seven malformed sequences. Inputs
were fixed throughout; `final01/inputs.json` records source and prior O0 hashes.

Source review found cleanup traversed nested call arguments again after their own
invocations had cleared them. Discovery treats calls as leaves; zero phase therefore
allows cleanup to prune untouched/already-cleared subtrees. No new fields or graph.
`review01` builds and semantic82 pass O0/O2 (job5258). The script's initial edit
partially wrote this pruning then refused an incorrect constructor anchor; its
outer shell nevertheless launched the campaign. No constructor change was included
in review01. Preserve that distinction rather than claiming all requested edits ran.

Chapter contract also requires stale facts cleared before rechecking surviving
syntax. Analysis destruction detaches scopes/bindings, but facts are independent
counted values. Constructor now inserts the fresh analysis first (relationship
validation refuses an occupied slot), then iteratively clears facts on all source
trees. Caller must destroy the old analysis before construction; constructor does
not silently replace it. `review02` verification is pending as of this entry.

Figures now describe the actual model; both SVGs rendered with installed Graphviz,
not visually inspected. Corrected parser counts to74/165 in chapter and grader
README. No grader behavior changed. Review and chapter commit still unfinished;
no timing parity claim. Ordinary tests invoke one analysis; explicit recheck
behavior still needs bounded runtime evidence.

## Final review and recheck evidence

The final semantic/Common module count is 1601 physical lines. Complete review,
reference comparison scope, costs, corrections and verification limits are recorded
in `ch04-implementation-review.md`. No whole-checker size or measured speed parity
claim is made against the combined later-chapter C# reference.

Review02 finished with O0/O2 builds and semantic82 at both optimizations, all status
zero/empty stderr. A disposable real-driver O0 lifecycle diagnostic then passed a
successful and a failing source: first-run facts and bindings were nonempty;
destroying analysis left facts but removed bindings; new construction cleared facts;
rechecking preserved the exact result. Both exit/stdout/stderr matched production.
The failed first diagnostic build was a byte-array comparison in test code, corrected
with explicit length/byte checks. It did not require production or bootstrap changes.

All live jobs have completed. No additional worker, installation, publication or
push. Stop before Chapter 5 after the scoped Chapter 4 commit.
