# Agreed next construction increments

## Current boundary

Chapters 29 (generic nominal types) and 30 (structural relationship library) are
accepted. Chapter 30 includes Bill's walkthrough acceptance and the constructor
ownership correction in `dc03e83`. Earlier broad campaigns were stopped; do not
resume them automatically or describe their missing receipts as passing.

Chapter 31 static capabilities and its walkthrough are accepted by Bill. Short
focused graders and single code/text reviews are complete. Student reconstruction
remains unperformed. The later Chapter 32 closeout campaign now supplies broader
regression evidence, including the approved readonly Status API migration. Bill
authorized the local chapter commit. Bill subsequently authorized the full retained regression campaign during
Chapter 32 closeout; the earlier stopped campaigns remain historical, not resumed jobs.

Chapter 32 is ready for human review: reusable unordered `std.relations.HashIndex` and
`std.collections.Dict<K,V>` together, followed by `Sym`, then a full-language /
self-hosting gap audit and guided self-hosting. Integer and byte-array keys let
Dict precede Sym without a circular prerequisite. Bill approved deferring ordered
hashing to a focused executable relationship-composition increment: structural
interface inheritance does not compose relationship storage and operations, and
two independently mutable memberships would not provide one coherent ordered API.
Do not duplicate the hash algorithm merely to supply the ordered variant.
Larger adapters/collection protocols and sorting remain later work. This sequence
is not authorization to start those tasks. Chapter 32 teaching and one code/text review are complete; human walkthrough is
deferred until morning. Bill authorized a scoped local Chapter 32 commit and the
full long regression campaign with diagnosed repairs. That campaign has completed:
all five core and 75 supplemental stages, both 53-check Ryu numerical suites, and
the fixed nine-sample performance gate passed. See the
[closeout evidence](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch32-development.md#full-retained-campaign-completed-2026-12-07).
Human Chapter 32 walkthrough acceptance remains pending. The compiler rewrite itself
is not yet authorized.

## Pre-self-hosting checklist

- [x] Chapter 17: modules, packages, separate implementations, and native compilation.
- [X] Chapter 18: globals, default values, and explicit program lifetime.
- [X] Error foundations: `Result<T>`, `Status`, and checked propagation.
- [X] Chapter 20: small C FFI/NFI, native C wrappers and usable Lyric APIs, with
      basic raw I/O, ownership, borrow lifetimes, and errors.
- [X] Floating-point support: `f32`/`f64` semantics and execution conformance.
- [x] Typed string formatting and convenient output, including floating point; Chapter 28 accepted with recorded verification limits.
- [x] Chapter 23: constant initialization for basic data types.
- [x] Chapter 29: generic classes and structs, separately from container and relationship algorithms.
- [ ] Relation declarations and standard-library basics, including generic
      Swiss-table `HashList` relationships and compiler byte/string utilities.
- [ ] Required hashing/container/interner library: `Dict<K,V>`, `HashList`, and `Sym`.
- [ ] Full language review against actual self-hosting needs.
- [ ] Lyric coding cheat sheet for the modified coding skill.
- [ ] Specification overhaul and closure of required self-hosting gaps.

The current boundary above supersedes the older ordering discussion below.
Unchecked items are pending or planned work, not claims of completed verification
or implementation authorization. Chapter 28 acceptance did not certify its
unperformed broader checks; cancelled campaigns remain stopped.

NFI/raw I/O establish the writing/error boundary before formatting. Float semantics
come next, so formatting rests on the complete numeric foundation. Decimal
conversion, precision, and round-trip output policy belong to formatting;
variadics remain deferred. Relationships and containers then benefit from useful
input/output and diagnostics. Hashing foundations may support `Sym` earlier
without creating a Dict/Sym cycle; `Sym` need not itself be generic.

Once those areas work, and **before guided self-hosting reconstruction**, conduct
one full language review:

- Audit the real compiler's needs against implemented language and library
  behavior, and explicitly identify remaining self-hosting gaps.
- Create a **Lyric language cheat sheet** to load as part of the modified coding
  skill, so Lyric implementation work has a concise, accurate coding reference.
- Overhaul the language specification: remove obsolete or contradictory rules,
  align it with demonstrated semantics, and distinguish remaining gaps from
  implemented guarantees. Close required gaps before starting reconstruction.

The goal remains a maintainable self-hosted compiler, not an early fixed point
achieved by architectural workarounds. Reusable graph mapping and dynamic class
extensions remain after the self-hosting crossover.

## Post-self-hosting ecosystem milestones

- [ ] Build **lyriclang.org** in a dedicated chapter using knowledge patches,
      after self-hosting—not as a bootstrap prerequisite.
- [ ] Immediately afterward, build major Lyric libraries at the scale Bill chooses
      to fund: **cryptography, HTTP, WebSockets, JSON**, and more.

Chapter 20 supplies the small native interface and pleasant Lyric APIs, not the
website or distribution infrastructure. The later website chapter establishes
the contribution, release, and maintenance workflow. Library expansion follows
immediately; its scope is determined by Bill's priorities and funding, not a
fixed package quota. Post-self-hosting chapter numbers remain provisional.


This is the dependency spine agreed with Bill, not a fixed table of contents or authorization to skip verification. Chapters 8 through 11 are complete through reviews, independent reconstruction, and Bill’s acceptance of their walkthroughs. Chapter 10 supplies composite types and canonical identity; Chapter 11 supplies generic functions, typeof, and matchtype. Chapter 12 implements explicit multi-class generic instantiation; its reviews are incorporated and independent reconstruction has passed cumulative checks, five PEG comparisons, and the walkthrough with runtime setup assistance. Bill has accepted the Chapter 12 text and `spin12` walkthrough. Later relationship chapter boundaries remain provisional.

## Chapter 8 — Standalone classes and lifetime policies

Implement ordinary classes and reference-counted `value class` objects, constructors, fields, methods, and final hooks. Begin with scalar fields; build real counted ownership through local bindings, calls, returns and arrays. Ordinary objects have explicit destruction; counted objects release references and cannot be forcibly destroyed. Neither copied object reference clones its payload. No object-to-object field graph, relations, fallible construction or general generics in this increment.

Use chunked nonmoving AoS with free-slot reuse; allocate from the last chunk's unused slots before adding another chunk. SoA uses growable per-field arrays. Object handles are indices. Potential class-storage growth invalidates still-needed field borrows conservatively in both layouts; ordinary handles survive growth, not destruction. Analyze class accesses using the existing storage-selection/effect model, rather than generating allocator syntax for a second analysis pass. Final hooks and generated counted releases have visible transitive effects. Initial backend uses immediate retain/release and scope cleanup; language-wide counted-finalization timing remains broader.

## IR, then accelerated multi-class interfaces

The agreed architecture introduces an IR for explicit execution and ownership
operations before C emission. Semantic resolution selects complete interface
bindings; specialization/IR construction lowers abstract operations to concrete
calls and storage, and generated bodies participate in effect/lifetime checks.
The C emitter does not resolve interfaces. See the [IR and interface design
record](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ir-interface-design.md) for decisions, reasons and open details.

Chapter 9's structured execution/ownership IR and IR-only C backend are complete
and human-accepted, including `spin09`. Keep Chapter 5's early C backend in place:
it earns the later refactor rather than making the reader wait for executable code.

## Chapter 10 — Composite types and canonical type identity

Bill approved discussing and constructing this increment before generic
specialization and multi-class interfaces. Introduce tuples and nominal structs,
including their construction, methods, recursive finite layouts, copying, cleanup,
and nonescaping contained borrows, together with canonical type interning.
The accepted language decisions are integrated into Section 4 of the specification.
The bounded development plan is [Chapter 10 construction notes](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch10-development.md).

Use one semantic owner and a collision-safe canonical type table. Composite keys
use canonical component identities; nominal keys use declaration identities.
Type equality then compares canonical identities. This is a foundation for richer
types, not a measured optimization of today's constant-size flat descriptor.
A provisional design sketch may help construction, but finalize the chapter's
source-checked diagrams only after the implementation works.

Enums, tagged unions, general generics, interface specialization, and new object
relationship machinery are outside this increment. Do not add a second type
checker or an AST-emission fallback to implement aggregate behavior.

## After composite types — specialization and multi-class interfaces

[Chapter 12](chapter-12.md) implements multi-class generics with participant
class blocks and explicit, optionally labeled empty impls. The demonstrated
DoublyLinkedList contributes fields and methods to Graph and Node, including
independent labeled memberships. Nullable handles, initialization, and counted
field ownership are implemented. Callers explicitly detach before destroying
ordinary endpoints; this intermediate chapter is not fully ordinary-link safe.
Relation statements, managed owns/refs policy, and relationship-aware teardown
remain later work. Generated membership is not already an owning relationship.
See the [development record](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch12-development.md) and
[current reconstruction status](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch12-student-status.md).
Interface conformance requires behavior, not implicit storage injection or runtime
wrappers. Preserve every participant and endpoint-role mapping in binding and
specialization identity. Type interning does not merge specializations that differ
in declaration, concrete arguments, selected implementation or participant roles.

## Chapter 13 — Maintained relationships and generated teardown

[Chapter 13](chapter-13.md) implements the bounded scalar relationship increment. The reference passes the cumulative Debug/Release target, five independent PEG suites, and `spin13` in both layouts. The single code and text reviews are incorporated. Fresh isolated reconstruction passed the cumulative Debug/Release checks, five PEG suites and walkthrough; public hashes verified and student stopped. Bill has accepted Chapter 13 and the `spin13` walkthrough. See [author verification](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch13-author-verification.md) and [development decisions](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch13-development.md). These results do not establish completed single-threaded memory safety.

Use explicit parent/child participants, managed contributed object links, owns/refs on the implementation, designated add/remove operations with prepare blocks, and partial owns destroy(self) / partial refs destroy(self) fragments. owns accepts ordinary children only; each refs membership to a counted value retains once. Scalar participant values inside the matching maintained relationship borrow; unrelated counted values and owning application boundaries retain ordinary accounting. All code in the relationship interface is privileged to maintain its own managed links, without disabling ordinary lifetime/type checks. Finalization comes first; detach from all parents before cleaning up children; ordinary field cleanup follows, and free is last. Trusted teardown fragments supersede the former safe-iterator prerequisite for generated destruction. The safe-generator modifier is removed; deletion-tolerant application iteration is deferred.

Demonstrated lists cover owning and reference memberships, independent bindings, and cross-membership cascades. The earlier three-role graph/self-loop proposal is not a completion claim or a reason to expand this chapter. Unmanaged persistent ordinary links are rejected, including container concealment; ordinary counted fields remain permitted. Explicit Chapter 13 successors preserve the affected Chapter 12 behavior checks. Direct borrowed-participant aggregates are temporarily rejected, while explicit concrete owners and ordinary application containers remain supported.

## Future chapter sequence — current planning order

Chapters 13 through 16 are implemented and accepted; Chapter 16 is committed.
Chapter 17 is the next agreed increment, followed by the separate Chapter 18
on globals, default values, and program lifetime; later topics may split into
chapters when development earns that boundary. This
supersedes the older broad sketch in the book index.

1. **Chapter 14: single-threaded safety closure.** Ordinary containers own counted
   elements, including values read from participant links; layout-specific handles
   and the focused lifetime/ownership audit support the safety boundary. Mandatory
   relationship construction is deferred beyond this book.
2. **Chapter 15: enums, tagged unions, and pattern matching.** Implement active-variant storage,
   construction, discriminant checking, exhaustive matching, payload binding,
   copying/moving and destruction of only the active payload. Include generic
   tagged types needed for Result<T>; do not make compiler clients maintain a
   disconnected tag and payload convention. Existing language contracts guide the
   work; enum parsing is not semantic or runtime implementation. Ordinary payload
   bindings are immutable copies. Explicit borrowed-payload patterns are deferred
   beyond this chapter; their future lifetime guarantees remain in the spec.
3. **Chapter 16: generators and iteration — complete.** Direct caller expansion of
   loop-only single-yield generators, plus fixed-range copied/reference array
   iteration. Reviews, clarification-assisted reconstruction, the verified reference
   follow-up, and human prose/walkthrough acceptance are complete. Deletion-tolerant
   traversal remains deferred.
4. **Chapter 17: Modules and Packages: One Vocabulary, Separate Implementations.**
   Directory-based module imports, file-wide packages, package-private access through
   explicit imports, class contributions without a partial keyword, and separate
   function/method declarations and bodies with exact parameter-name matching.
   Demonstrate Common, two functional modules and a driver, including private
   contributions and rejected cross-package access. This organization is an explicit
   prerequisite for the self-hosted compiler. See the [Chapter 17 development
   decisions](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch17-development.md). Completed and committed as `554b6ca`,
   including reviews, assisted reconstruction, and human walkthrough acceptance.
5. **Chapter 18: Globals, Default Values, and Program Lifetime.** Typed globals
   without initializer expressions; all-zero defaults, named-enum default admission,
   and non-defaultable anonymous unions and nonnullable references. Preserve the
   distinction between array capacity and initialized elements. Demonstrate global
   ownership and cross-call lifetime safety, explicit application initialization and
   root destruction, and backing-storage startup/shutdown without implicit object
   finalization. See the [Chapter 18 development notes](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch18-development.md).
   This is a separate increment, not a Chapter 17 prerequisite; implementation is
   pending.
6. **Standard-library foundations and errors.** Establish `Result<T>`, `Status`,
   and checked propagation before fallible library APIs. Keep this a small useful
   contract, not a speculative error framework.
7. **NFI and basic raw I/O.** Earn the native boundary through byte reads/writes,
   standard streams, files, and recoverable errors. Specify native types/calling
   conventions, ownership, and borrowed-buffer lifetimes. This is deliberate new
   work, not an escape for ordinary bodyless declarations. Establish the shared
   writing/error contract for formatting without building a complete platform library.
8. **Floating-point values and operations.** Dedicated implementation chapter for
   f32/f64 literals, arithmetic, comparisons, conversions, function boundaries and
   aggregate storage/cleanup. Follow existing IEEE contracts, including NaN,
   infinities, signed zero and rounding/conversion boundaries; preserve valid
   behavior without blanket fast-math. Verify emitted execution and diagnostics,
   not merely parsing or C type mappings. This is confirmed missing: the current
   Release compiler rejects `let x:f64 = 1.5f64` with LYC306 (Float). Complete it
   before numeric formatting and bootstrap readiness; raw I/O precedes this increment.
9. **Typed string formatting and convenient output.** Build on raw I/O and
   completed floating-point semantics. Support byte strings, integers, booleans,
   and floats with explicit precision, locale-independent conversion, and
   round-trip policy. Share formatting across byte buffers, standard streams,
   and files; propagate writer errors. Interpolation, if chosen, is a frontend
   to the same machinery. Variadics are not a prerequisite.
10. **Relation declarations and standard-library relationships.** Expose the
   relationship machinery earned through multi-class generics via relation
   statements. Build Rune-style families that do not need generic classes and
   compiler byte/string utilities. Keep these foundations distinct from later
   reusable graph-library mapping. The inventory below guides scope, not a
   requirement that all relationships fit in one chapter.
11. **Generic classes and required hash containers.** Demonstrate generic classes
   with `Dict<K,V>` and build the required `HashList` and `Sym` library support.
   Verify canonical type identity, collision equality, resizing, entry identity,
   replacement, ownership, and cleanup. The older `HashedList<Table,Entry>`
   representation is an option, not a prescribed design. Hashing foundations
   may support interning earlier; avoid a Dict/Sym prerequisite cycle.
12. **Full language review, coding cheat sheet, specification overhaul, then
   guided Lyric reconstruction.** Produce the Lyric cheat sheet for the modified
   coding skill, reconcile the specification with implemented behavior, and
   identify and close required self-hosting gaps. Audit real compiler
   needs against supported features; build representative compiler components,
   then reconstruct in Lyric under Bill's guidance. Improve the C# bootstrap and
   Edition 1 whenever a demonstrated gap warrants it. Add chapters rather than
   force architectural workarounds. Self-compilation and conformance/fixed-point
   verification remain distinct milestones, followed by human use and crossover.
13. **Reusable graph-library mapping — after the self-hosting crossover.**
    Demonstrate mapping an algorithm library's Graph/Vertex/Edge vocabulary and
    required operations onto application-chosen classes, relationships, methods
    and functions. This is not currently needed for a maintainable self-hosted
    compiler, so it must not delay self-hosting. Do not assume mapping must use
    the existing storage-contributing multi-class mechanism: it may share machinery
    or be distinct. Per-operation mapping is fundamental; whole-relationship
    mapping may be convenient shorthand. Start with a read-only directed cycle
    detector and explicit working storage; earn broader graph contracts through
    concrete examples. The earlier concrete graph emitted C only, and nested/generic
    impl probes demonstrated limits, not a completed reusable graph library.
14. **Dynamic Class Extensions — final planned chapter, after the self-hosting
    crossover.** Migrate real optimizer-specific IR working state from permanently
    allocated private fields into safely managed, layered extension storage.
    Data-structure definition groups, not packages or directories, supply the
    lifecycle motivation. Demonstrate AoS/SoA behavior and measure memory/runtime
    effects; replace unsafe manual Start/Stop ordering with an earned safety
    contract. Not a self-hosting prerequisite; accept static-field overhead until
    then. See the [dynamic-extension development notes](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/dynamic-class-extensions-development.md).

This is a construction plan, not an implemented-feature list. In particular,
audit numeric-library coverage beyond the floating-point chapter, byte parsing,
StringBuilder/bulk append, sorting/search, hash/key stability, filesystem/process
failure cleanup, and deterministic build/diagnostic behavior against actual
compiler use. Some belong within the chapters above; a missing substantive
capability deserves its own increment. Closures are not automatically required
for self-hosting; add nonescaping callbacks if a concrete API needs them.
Concurrency, dynamic dispatch, escaping closures, variadics, and the advanced
compacting allocator are not automatic prerequisites.

## Chapter 14 — Bounded patch chapter and safety closure

The [Chapter 14 draft](chapter-14.md) starts from the accepted Chapter 13 endpoint and the [starting plan](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch14-starting-plan.md). Ordinary containers own their counted elements; scalar participant borrowing does not propagate into containers. Production AoS uses C pointers with NULL; production SoA uses u32 indices with null zero, slot zero unused, and indices 1 through 2^32 - 1. Nonnullable value fields must be initialized before the constructor returns; cleanup-safe empty bits do not satisfy that rule. Mandatory relationship construction remains unsupported and is deferred beyond this book.

Close or explicitly reject remaining unsafe paths, and verify lifetime effects across calls, ownership boundaries, cleanup and cascades before claiming conditional single-threaded memory safety. The claim assumes a correct compiler/runtime and correct trusted relationship implementations, excludes unsafe/foreign contract violations, and promises neither leak freedom nor concurrency safety. The accepted gap in raw borrowed-address debug detection is not a substitute for ordinary safe-language protection. The author audit, post-migration cumulative Debug/Release checks, and scripted walkthrough have passed. Both independent reviews and fresh isolated reconstruction are complete. Bill has approved the prose and `spin14`; commit permission remains separate. See the [reconstruction receipt](https://github.com/waywardgeek/lyric-next/blob/6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd/book/notes/ch14-student-acceptance.md).

## Completed traversal foundation and upcoming I/O/formatting

Bill supports generators and iteration as the next direction after the bounded
safety chapter. Start with ordinary reusable traversal and correct suspension/cleanup.
The safe-generator modifier is removed; deletion-tolerant traversal is deferred.
Chapter numbering and precise boundaries remain provisional.

Near the end of the book, add practical I/O and richer `print`/`println`: standard
streams, file and byte operations, buffering and error handling as required by
compiler use. String interpolation supplies formatting, not the entire I/O
contract. Prefer shared formatting operations rather than separate conversion
rules for interpolation and printing. This is planned work, not implementation.

Variable-length parameter lists are deferred. Bill explicitly dropped them from
the current plan: add them later only when a concrete need justifies them.
Typed formatting and interpolation should not depend on variadic tuple packing.

## Relationship and container requirements after generic classes and structs

Generic classes and structs now come first as their own chapter. Later relationship and
container chapters use Rune's builtin library as a source of concrete
requirements, not as an implementation to copy blindly. Read-only source inventory
at `/Users/bill/projects/rune`, commit
`a8fb12f974736f20eaefb1f614df68411dac7bc8`, identifies LinkedList, TailLinked,
DoublyLinked, OneToOne, ArrayList, Hashed, HashedClass, and HeapqList transformers.
`Heapq` and `Dict` are containers layered on relationships; `array.rn` adds array
iteration rather than declaring an Array relationship. Source:
https://github.com/google/rune/tree/main/builtin .

Plan a comparable Lyric set: singly linked, tail-linked and doubly linked lists;
one-to-one; indexed array membership; hash-keyed membership; and priority-queue
membership. Decide whether the two Rune hashing forms need separate Lyric interfaces
or one appropriate key/hash/equality contract. Preserve automatic detachment,
owns/refs semantics, labeled independent memberships, collision-correct equality,
and traversal/cleanup behavior. Iteration must obey Lyric's own lifetime and cleanup
contracts; source inventory is not an audit or execution of Rune's algorithms.

The remaining standard-library work includes proper `Sym` support, as Bill
explicitly requests; its chapter boundary is not fixed here. Follow the existing specification's Symbols and interning
contract: counted value class, private immutable byte name and cached hash,
canonical program-lifetime interning, full-name equality under hash collisions,
valid empty names, independent name copies, and backtick literals equivalent to
`sym(text)`. The intern table owns counted references and follows Chapter 18
program lifetime: no implicit global-finalization sweep. If explicit table
teardown is provided, it releases its references rather than force-destroying
symbols still held by callers. Initialization and any teardown must be concrete
and tested, not hidden behind an assumed global runtime service.
A direct hash-relationship intern table can precede generic Dict; do not introduce
a circular prerequisite merely for implementation convenience. `Dict<Sym,V>` then
becomes a compiler-relevant test of the generic container.

`Dict<K,V>` will exercise the completed generic-class foundation, rather than
introduce generic classes and a hash algorithm in one chapter. `HashList` is a
required generic multi-class relationship with a Swiss-table parent index,
unique child keys, and ordered/unordered variants as described above. Rune's
`dict.rn` uses a generic nested Entry and a Hashed relationship; that does not
require nested generic classes in Lyric. Choose explicit generic entry classes
versus nesting from actual requirements, not source imitation.
Verify hashing/equality collisions, resize/rehash, key stability, entry identity
and lifetime, value replacement, removal, and cleanup in the relevant collection
chapter. Retained Lyric dictionary decisions remain authoritative unless explicitly
revised. Schedule module/library foundations and relationship composition where
their actual dependencies require them; do not expand Chapter 29 to implement
these later algorithms.

## First-edition readiness means a good self-hosted compiler

The goal is a clean, maintainable compiler developed in Lyric under Bill's guidance,
not merely the earliest executable that can compile its own source. Bill reports
that the original Lyric compiler self-hosted too early and left an implementation
he now wants to replace. Preserve that lesson without treating self-compilation
alone as evidence of architecture, safety, or maintainability.

Edition 1 must supply the language, library, bootstrap compiler, and construction
teaching needed to do this well. The Lyric reconstruction may reveal missing
capabilities or inadequate designs. When it does, develop and verify the needed
increment in the C# bootstrap, add or revise the corresponding first-edition
chapter and public graders, then resume the Lyric construction. Whole new chapters
are appropriate when the demonstrated gap warrants them. Do not force permanent
workarounds into the self-hosted compiler merely to keep the port moving, and do
not add speculative features without a concrete compiler use case.

Preserve the Common/functional-module architecture, authoritative relationships,
complete lifetimes, and readable teaching code in idiomatic Lyric rather than
mechanically translating C#. Working bootstrap, compiler written in Lyric,
self-compilation, and repeatable conformance/fixed-point evidence are separate
milestones. Edition 2 teaches the Lyric construction as it is developed; Edition 1
remains a maintained foundation, not a frozen artifact that cannot accept lessons.
This planning decision does not authorize starting that reconstruction now.

## Build lyriclang.org with knowledge patches, after self-hosting

Build the library ecosystem after the guided self-hosting work has produced a
maintainable working compiler. Use knowledge patches to develop the site and its
workflow, preserving canonical source, an executable construction book,
verification records, and visible spec-debt. This is a separate chapter from
Chapter 20's small C interface, native wrappers, and usable Lyric APIs.

Start from the [library ecosystem design](../docs/library-ecosystem.md): library
discovery and links to source repositories, usable pinned releases, executable
codebooks, attributed knowledge-patch contributions, and explicit ownership of
maintenance and release decisions. Distinguish ordinary CI from owner-authorized,
funded reconstruction. Official release admission validates recorded provenance
rather than automatically blessing repository HEAD. Exact hosting and service
implementation choices remain to be earned by this chapter; the design note is
not an already deployed service.

## Major library expansion, immediately after lyriclang.org

With that foundation working, build as many major Lyric libraries as Bill chooses
to fund. Initial ambitions include **cryptography, HTTP, WebSockets, JSON, and
more**. This is an ecosystem-building phase, not an assumption that one developer
must implement every library serially. Funded agents can work in parallel where
dependency and integration boundaries permit; priorities, budgets, and individual
execution authorization remain Bill's decisions.

Choose per library between a native wrapper with a usable Lyric API, a port, or
an original implementation. Compare upstream quality, licensing, safety, and
long-term maintenance cost rather than assuming translation is always best.
Cryptography should expose a secure usable API over appropriately vetted
implementations, not require inventing cryptographic primitives. Each library
carries its executable codebook, canonical source, tests and evidence,
knowledge-patch history, and a responsible maintenance owner. The website chapter
provides the workflow; these real libraries demonstrate it at useful scale.

## Performance storage after bootstrap

Ordinary C-heap array payloads are permitted for the bootstrap and do not block self-hosting. They are not the intended final allocation strategy. The specification’s field-specific payload heaps, append-at-end fast allocation with roughly 50% heap growth, two-index hole headers, alignment, generated compaction, bounded array counts, and selectable object-reference widths are planned upgrades needed for the benchmark-winning design. Measure representative applications rather than infer a gain from layout alone.

This work must reuse storage-effect checking: field-heap relocation can invalidate payload borrows across multiple owners, while descriptor borrows depend on whether their own storage moves. Compaction moves values without artificial retain/release or finalization. Source syntax, width limits/units, and hole policies must be settled before implementing the compact allocator. Capacity queries return u64; independent copies have capacity equal to length recursively, while references observe original capacity. Empty arrays may reserve capacity; resize(0) explicitly releases their block and resets capacity. The bootstrap implements that contract through the ordinary capacity query and resize cleanup path; verification is recorded separately from this future allocator roadmap. Preserve lazy zeroed allocation opportunities: reserve must not eagerly initialize spare capacity. Do not expand the current Chapter 8 bootstrap slice to implement this allocator.

## Future version: mandatory relationships

Outside this book: a mandatory parent exists throughout the child's live lifetime.
The intended child constructor receives the parent and calls its attachment
function before returning, establishing both sides rather than assigning a
backlink alone. Removal and parent-teardown policy still need design; no policy
restriction or implementation is implied by this plan. Chapter 14 retains
protected-write and definite-initialization rejection for unsupported construction.

Bill's motivation includes speed: a genuine mandatory-parent guarantee can avoid
null checks when accessing that parent. This is a design opportunity, not a
measured performance result; the lifetime guarantee must justify removing checks.
