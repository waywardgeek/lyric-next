# Chapter 4 implementation review

## Scope and inputs

Cadence personally implemented and reviewed the fresh Edition 2 scalar semantic
checker with Bill. No retired candidate code was reused. This is reference-assisted
construction, not independent reconstruction. Stop before Chapter 5.

Reference: original C# `7d01a3f0585d217b4d975325f154e43a1562a88d`.
The reference checker combines later chapters: comparisons below concern declaration
collection, scalar types/expressions, calls, assignment and continuing-path joins,
not its class, array, loop or interprocedural lifetime implementation. Reviewed the
complete Common semantic model/type declarations and semantic model, scope, symbol,
fact and type implementations; read the corresponding Check.cs entry/declaration,
body, binding, assignment, conditional, expression, arithmetic-hint and direct-call
paths. Later borrow-analysis/loop/class paths are not a claim of equivalent scope.
All new handwritten semantic files and Common declarations, plus driver, source,
syntax initialization and parser-prefix integration changes were read. This is a
personal engineering review, not an independent reviewer result.

Approved bootstrap: `bootstrap-repairs/ch04-hash-enumeration/after/Lyric.dll`
under `/Users/bill/projects/lyric-selfhost-pilot`. DLL SHA256:
`1bbe3b13894cdc1b080dfb1723b061129e58f3b05d931aa437ab5461b0dd93e9`.
The separately committed relationship lifetime repair (`f3527df`) and HashIndex
traversal addition (`46f93e7`) have their own evidence and limits. No further
bootstrap changes were made for this chapter completion.

## Model and execution

One explicit create-only canonical table per process indexes permanent scalar type
identities by their complete key before constructing a type. Compilation owns its
analysis. Analysis owns scopes; lexical scope links are nonowning; function symbols
also own their parameter scopes. A scope owns symbols through a Sym-keyed HashIndex.
A separate ordered, nonowning parameter relationship provides call order over the
same objects. Name collection precedes signature resolution, preserving forward
calls and order-independent no-shadowing. Accepted identifier spellings are already
NFC; one span-to-Sym conversion precedes keyed lookup along lexical parents.

Syntax holds counted facts with permanent type/category/sign-magnitude values, not
symbol handles. Ordinary IdentifierBinding objects have two owning prerequisites:
identifier occurrence and symbol. Destroying either detaches the survivor. The
constructor explicitly borrows its counted identifier parent. Declaration navigation
uses a maintained relationship to counted syntax rather than a copied raw handle.

Arithmetic uses read-only hint discovery followed by ordered evaluation. Resident
node phase/hint/expected fields are documented temporary extensions. Operand hints
precede destination context; checked intermediate overflow cannot be rescued by a
wider return type. Arithmetic/group spines are iterative; nested calls check arguments
in parameter order. Decimal magnitude parsing and sign/magnitude operations test
bounds before host arithmetic, including signed minima and u64 limits.

Local flags distinguish definite from possible assignment. Each active branch saves
plain boolean frames on visible symbols; the scope index supplies enumeration without
duplicate memberships. Both arms start from incoming state. Two continuing arms
intersect definite and union possible; a sole continuing arm supplies the result.
Every error restores incoming state and pops frames. Branch-local scopes are excluded
from the incoming outer-scope walk.

## Review corrections and lessons

1. Cleanup originally revisited argument subtrees after their own invocation had
   cleared them. It now prunes phase-zero subtrees. Discovery never enters call
   arguments, so each invocation clears only the nodes it entered. This removes
   avoidable repeated nested-call cleanup without another work collection.
2. Destroying analysis detaches bindings but counted facts remain on surviving syntax.
   Fresh analysis construction, after successful empty-slot attachment, clears facts
   in one root-bounded iterative walk. The caller must first destroy old analysis;
   construction neither replaces nor destroys it. A refused attachment cannot clear
   an existing analysis's results. Safe retention is not the same as current validity.
3. Production integration initially mishandled direct statement If nodes and omitted
   existing `copy` prefix grammar. Corrected dispatch and prefix vocabulary; no public
   grader weakening. Missing-main diagnostic was corrected to the first declaration
   anchor. Diagnostic positions use text anchors, not whole-production spans.

## Size, execution cost, and readability versus C#

Final physical lines (per-file splitlines, no concatenation separator inflation):

| File | Lines |
|---|---:|
| arithmetic.ly | 72 |
| bodies.ly | 226 |
| declarations.ly | 188 |
| diagnostics.ly | 126 |
| expressions.ly | 293 |
| flow.ly | 55 |
| literals.ly | 105 |
| scopes.ly | 138 |
| types.ly | 187 |
| common/scopes.ly | 109 |
| common/semantics.ly | 102 |
| **Total** | **1601** |

This total excludes existing parser/source/driver files and diagrams. It includes
comments, declarations and the explicit diagnostic-kind switch. It is not evidence
of being smaller than C#: the reference Check.cs alone is 2293 lines but includes
substantial later-chapter behavior. No fair scalar-only whole-checker ratio has been
established, and the larger reference total must not be used to claim a size win.

Compared responsibility by responsibility: C# has compact BigInteger range/operation
expressions and enum-to-name conversion; Lyric spells out bounded sign/magnitude
operations and diagnostic names. The canonical identity table and explicit relationship
contracts add code absent from C# value descriptors. These are accepted model/runtime
choices, not evidence that an auxiliary graph or container translation is necessary.
A BigInteger framework or generated naming machinery would add scope to save local
lines; neither is justified here. The phase-pruning rewrite removed a real cost;
no further lifetime work graph or generic traversal framework is warranted.

Scope HashIndex lookup uses cached Sym hashes instead of C# linear scope lists.
Ordered parameter links avoid the reference's repeated indexed scans of parameter
symbols. Each arithmetic discovery/evaluation/cleanup walk is linear in entered
nodes; call arguments are separate invocations. Starting an analysis adds one O(tree)
invalidation pass. Branch saves/joins traverse visible HashIndex capacity per stage,
where C# copies/intersects/unions assignment sets; relative speed depends on table
population and branch shape. Frames allocate/grow per-symbol value arrays, not
per-membership objects. Span-to-Sym conversion copies spelling once per lookup;
canonicalization retains distinct names/types for process lifetime. Diagnostic
positioning walks to an anchor and decodes its span prefix rather than rescanning
all preceding file bytes. No measured speed parity or global memory-bound claim.

The explicit hint/evaluation phases and frame stages require explanation, supplied
beside the code and in the chapter. They preserve direct object facts and visible
cleanup, rather than reproducing the reference's dictionaries/sets. Result propagation
keeps ordinary failures concise; mandatory cleanup captures the result first.
Cadence is satisfied with this design for the agreed increment, with the stated
size/performance evidence limits—not a claim that every operation is shorter or
faster than C#. Future chapters must not treat those unmeasured claims as established.

## Verification and limits

Ignored receipts are under `build/ch04/`:

- `integrated02`: O0 build, semantic 82, recognition 165, trees 74, boundaries 7.
- `final01`: 13 stages, all exit zero and stderr empty: remaining O0 source 82,
  tokens 58, Unicode 99,826 NFC vectors / 1,112,064 scalars / 7 malformed inputs;
  O2 build and all those suites plus recognition 165, trees 74, boundaries 7,
  semantics 82; comparison self-check and explicit PEG corpus 165. Inputs were
  fixed while consumers ran. This campaign precedes the two semantic review fixes.
- `review01`: cleanup pruning; O0/O2 build and semantic 82, all exit zero.
- `review02`: fresh-analysis invalidation; O0/O2 build and semantic 82, all exit
  zero and stderr empty. No parser, source, lexer or Unicode changes after final01.
- `recheck-diagnostic`: disposable copy of the real driver, O0. Successful and
  failing sources both first produce facts and bindings. Old-analysis destruction
  preserves facts and removes bindings; new construction clears facts. A second
  check reproduces the original result; external exit/stdout/stderr equal production.
  Failure is exact LYC301 for an unresolved name after earlier successful statements.
  This is bounded lifecycle evidence, not an added public gate or leak proof.

Preserved failures include initial 63/82 integration, wrong grader invocation,
missing package, and refused/partial guarded edits. Review01 edit saved pruning but
refused a guessed constructor anchor; its pass does not claim fact invalidation.
The first recheck harness failed on direct diagnostic-byte-array equality; explicit
length/byte comparison corrected the harness. Production was unchanged by that fix.

Diagram DOT sources were rendered by Graphviz successfully; rendered appearance was
not visually inspected. Human walkthrough unperformed. Generated counted syntax
cleanup remains recursive with the earlier verified 4000-term bound; no arbitrary
depth, stack-independent teardown, performance parity, self-compilation or fixed
point claim. No installation, publication or push.
