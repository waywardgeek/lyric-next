# Compiler self-hosting audit

Baseline: `00b23a7`. Scope: all tracked files under `compiler/`. Companion: `compiler-coverage.tsv`.

## Result and evidence limits

**65/65 files, 36,644/36,644 lines received complete source-range reads.** This includes the 6,166-line generated identifier data file, project metadata, and compiler README. The TSV records complete coverage range unions (not a transcript of every read call; retained batch boundaries are included for the largest passes); searches were follow-up cross-reference checks, not substitutes for reading implementations. Earlier failed reads of guessed filenames read nothing and received no credit. Final checkout inspection showed baseline unchanged and no tracked compiler diff. Only the two assigned compiler-audit artifacts were written.

This is a static audit, not a self-host demonstration. No build, test, native compiler invocation, network access, production edit, or commit was performed. Complete reading does not prove correctness of every path, constant, or emitted C program. In particular, generated Unicode tables were reviewed for provenance, representation, and integration, not independently compared with upstream data. References below are baseline source locations; complete surrounding context is identified by the coverage file. The driver/source note was read, but its coverage was not inherited. Spec-wide contracts and external runtime/source integration have independent sibling audits; their conclusions are not silently treated as this audit's evidence.

**Bottom line:** the compiler has substantial collection, text, numeric and control-flow obligations, but this audit does not establish that their library equivalents are absent. Most C# mechanisms are implementation choices rather than language blockers. The meaningful work is matching existing library facilities to compiler collection/text/numeric contracts, filling demonstrated gaps, and representing continuations explicitly. Existing lifetime/ownership rules are the design direction to preserve. This audit does not propose weakening them or adding inheritance, reflection, garbage collection, exposed addresses, general closures, exceptions, or member generators merely to resemble C#.

## 1. Functional inventory

All filenames in this section are relative to `compiler/`. The TSV is the exhaustive file ledger; this section groups their implemented responsibilities and porting implications.

| Files / group | Implemented responsibility and behavior to preserve |
|---|---|
| `README.md`, `Lyric.csproj`, `NuGet.Config` | Compiler usage, .NET 10 project/build metadata, package-source configuration. Host build configuration is not a Lyric runtime requirement. |
| `Common/Model.cs`, `SourceModule.cs`, `Token.cs` | Compilation/source/token declarations, byte locations, diagnostics and module import relationships. Byte positions must not become UTF-16 offsets. |
| `Common/SourceRules.Data.cs`, `IdentifierRules.cs`, `IdentifierRules.Data.cs` | Source policy constants, Unicode identifier interfaces and generated data. |
| `Common/SyntaxNode.cs` | Syntax kinds, payloads, node ownership and tree edges, traversal interfaces. |
| `Common/SemanticModel.cs`, `SemanticPackage.cs`, `SemanticTypes.cs` | Semantic graph owners, symbols/types, package ownership and canonical identity. |
| `Common/CheckingOperations.cs`, `LifetimeOperation.cs`, `LoweringOperations.cs`, `Emission.cs` | Declared checking/lifetime/lowering/emission vocabulary and contracts implemented by functional modules. |
| `Common/GenericSpecialization.cs`, `GeneratorExpansion.cs`, `MultiClassArguments.cs`, `MultiClassInstantiation.cs` | Specialization/expansion state, multi-class argument and instance ownership, destruction contracts. |
| `Common/IR.cs` | Typed structured IR, operands/use lists, sequences, functions, lifecycle operations and validation/emission interfaces. |
| `Driver/Program.cs` | CLI validation, diagnostics, load/check/lower/validate/inspect/emit orchestration and external compilation boundary. |
| `Source/ProgramLoading.cs`, `Source/SourceFile.cs`, `Source/SourceRules.cs` | File loading, import/module resolution, source acceptance policy and failure cleanup. Filesystem/path identity is a boundary service. |
| `Unicode/IdentifierRules.cs` | Unicode identifier classification and canonical normalization from generated data; range search, decomposition and composition algorithms. |
| `Model/Model.cs`, `Model/SourceModule.cs`, `Model/Token.cs` | Concrete compilation/source/token construction, registries, import attachment/detachment and destruction. |
| `Syntax/SyntaxNode.cs` | Syntax construction, reciprocal tree edges, destruction and inspection traversal. |
| `Lexer/SourceFile.cs` | Byte cursor, tokens/literals/escapes, delimiter/interpolation state, identifier canonicalization and diagnostics. |
| `Parser/SourceFile.cs` | Recursive-descent grammar, precedence, declarations/patterns/types and speculative rollback of cursor, split-token state and created nodes. |
| `Semantics/SemanticModel.cs`, `SemanticPackage.cs`, `SemanticSymbol.cs`, `SemanticTypes.cs` | Semantic graph construction/destruction, indexes, type links, ownership and symbol/type behavior. |
| `Semantics/ClassModel.cs`, `EnumModel.cs`, `FunctionScope.cs`, `CheckingFacts.cs`, `SemanticFact.cs` | Class/enum representation, function scopes and checking facts, their ownership and lookup/update behavior. |
| `Semantics/CanonicalTypes.cs`, `NativePointerTypes.cs`, `NullableTypes.cs`, `TupleTypes.cs`, `UnionTypes.cs` | Canonical type construction/interning, identity-key equality, ordered shape comparison and teardown. |
| `Semantics/GenericSpecialization.cs`, `GeneratorExpansion.cs`, `MultiClassArguments.cs`, `MultiClassInstantiation.cs` | Generic/producer expansion and concrete multi-class specialization, argument validation, syntax cloning and lifecycle. |
| `Semantics/Check.cs` | Binding, body consistency, generic/type checking, pattern exhaustiveness, exact constants, finite layout, generator admission, error carriers and format checking. |
| `Semantics/LifetimeEffects.cs`, `ParticipantArray.cs`, `ParticipantView.cs`, `LifetimeChecking.cs` | Effect summaries, participant representations, interprocedural fixed point, flow graph, alias/root facts and lifetime/mutation checks. |
| `IR/Model.cs`, `Lowering.cs`, `FunctionLowering.cs`, `Ownership.cs` | Owned IR graph, expression ordering, structured control/error/cleanup lowering, generator replay and ownership-operation simplification. |
| `IR/Validation.cs`, `StructuralValidation.cs`, `ExecutionValidation.cs`, `Inspection.cs` | Operation type/shape checks, graph/use consistency, execution availability through structured control flow and deterministic IR rendering. |
| `Emission/Compilation.cs` | C/native-header staging, names, layouts, prototypes/bodies, structured control output, runtime helper selection, primitive/aggregate/string/handle/lifetime operations. |

## 2. Existing Lyric facilities versus C# conveniences

The parser, checker, IR operation set, validation, and emitter together demonstrate existing support for direct functions/methods, Common/functional implementation separation, class/struct and enum representations, generics with concrete specialization, arrays, tuples, unions, tagged alternatives and matching, maintained object relationships, counted handles, explicit destruction/lifetime checks, strings/byte operations, integer and floating arithmetic, structured control flow, and `Status`/`Result<T>` propagation. Each has admission limits; this is not a claim that every C# type shape can be copied mechanically.

A fresh directory listing verifies `stdlib/README.md`, `core.ly`, `dict.ly`, `errors.ly`, `format.ly`, `io-directories.ly`, `io-files.ly`, `io-write.ly`, `native/`, and `relations-{array-list,doubly-linked,hash-index,linked-list,one-to-one,tail-linked}.ly`. `stdlib/dict.ly:3–14` implements `Dict<K,V>` using a `HashIndex` that **owns** entries and an `ArrayList` that **references** those same entries. Its methods provide set/get/has/remove/len/keys (`21–88`); removing an entry destroys it and detaches both relationships (`57–63`). Key enumeration deliberately promises no order (`72–73`). Thus a map is implemented, not missing. The compiler port must evaluate key constraints, identity-key choices, ordering, snapshots and fact-copy behavior against these existing components before proposing additional collection work. This bounded correction does not claim every compiler collection use already matches their contracts.

`stdlib/README.md:19–38` documents ordinary error values and POSIX file/directory/write adapters, including partial-write progress, explicit-close errors and best-effort finalization. It does not establish the previously asserted process/path/math/string/time service inventory. Exact boundary coverage remains with the separate runtime/source audit.

**Correction provenance:** the earlier library list was unsupported, not a verified reading of this checkout. I presented an assumed inventory as evidence and inferred missing collection facilities from it. That was an audit error; the missing-map inference and related blanket collection-gap claims are withdrawn. The correction uses the actual listing and full `dict.ly` read, not a new library audit campaign.

| C# usage | Actual required behavior | Translation / gap classification |
|---|---|---|
| `partial` types/methods | Shared declarations plus functional implementations without runtime glue | Existing Lyric Common/functional design. No partial-type runtime needed. |
| Classes, reference equality, nullable graph links | Stable node identity and detachable weak links | Existing object/relationship/handle model. Use deliberate graph ownership and identity indexes, not copy-by-value nodes or unmaintained ordinary-object fields. |
| Tuples, records, enums, switches, local helpers | Named temporary state and tagged alternatives | Structs/enums/union-like records plus direct methods. Syntax convenience, not a missing facility. |
| `List`, `Stack`, `Queue`, dictionaries, sets | Ordered storage; push/pop; identity/string-key lookup; union/intersection/copy; reserve/snapshot/remove | Existing `Dict` and relationship collection modules are the starting point. Check key, order, copy and mutation contracts for each use; additional wrappers/algorithms are contingent work, not an established missing-map gap. No LINQ-compatible ecosystem is required. |
| LINQ projection/filter/order/group/distinct | Explicit loops with stable output ordering and appropriate equality | Direct loops, scratch arrays and sorting. Preserve source/declaration order where observable; not every incidental enumeration order is semantic. |
| Lambdas/local captured functions | Callbacks and deferred work carrying state | Many become direct helpers; continuation-heavy passes need tagged work/continuation records. General closures are not automatically required. |
| `yield` members/local iterators | Visit finite collections, sometimes flattened across owners | Explicit traversal, visitor helper, or materialized scratch list. Current standalone generators do not make member generators implemented. See section 3. |
| Exceptions/catch/finally | Diagnostics, distinct speculative mismatch, cleanup, propagation | Existing `Status`/`Result<T>` plus explicit cleanup is a candidate for recoverable diagnostics and mismatch. Preserve cleanup on those paths; nonzero backing-allocation failure is fatal with no normal-cleanup promise. No blanket exception-language requirement. |
| `StringBuilder`, interpolation, JSON helpers | Efficient byte assembly, numeric spelling, escaping, deterministic output | String/array builder and direct escaping. Existing `std.format` is relevant but does not prove all formatting and float round-trip needs are covered. |
| `BigInteger` | Exact source constants/folding before target-width range checks | Genuine numerical-service work; a bounded compiler-specific signed magnitude with explicit overflow checking may suffice after specifying limits. No automatic requirement for public unbounded integers. |
| Regex | A small fixed lexer formatting grammar | Direct byte recognizer; no inherent regex-library gap. |
| Runtime identity hash | Efficient buckets keyed by canonical object identity | Stable IDs or direct search; no address exposure required. See section 4. |
| Streams, paths, console, filesystem, process APIs | Source identity/read failures, diagnostics, output artifacts, external C invocation | POSIX file/directory/write services are documented in the actual stdlib. Do not infer process/path or other API coverage from the withdrawn inventory; exact service/platform/error behavior remains a boundary audit item. |

## 3. Callbacks and generators: actual dependencies

### Member iterators and callers

The generator inventory is not a recommendation to add member generator support.

* `Semantics/GenericSpecialization.cs:295–315`: `ConcreteEnums` traverses module enums and specialization enums; callers are `Check.cs:1323,1898`. `ConcreteFunctions` traverses module/specialization functions; caller is `IR/Lowering.cs:108`.
* `Semantics/CanonicalTypes.cs:200–223`: `CanonicalTypes` visits canonical types across primitive/array/function/tuple/union tables. Caller is `Emission/Compilation.cs:417`.
* `Semantics/EnumModel.cs:41–46`: `Variants` yields enum symbols. Callers occur in checker coverage/type logic (`Check.cs:2237,2458,2744,2852,2966,3002,3422,3739,3807`) and enum emission (`Emission/Compilation.cs:386`).
* `Semantics/SemanticSymbol.cs:45–59`: `Fields` and `Methods` filter owned members. `Fields` is used throughout `Check.cs` for layout, patterns and initialization, plus `LifetimeChecking.cs:1645`, `IR/FunctionLowering.cs:2309`, and `Emission/Compilation.cs:336`. The cross-reference search found no `.Methods()` call in compiler source. Its declared helper is not evidence of a currently required consuming behavior.
* `Semantics/LifetimeChecking.cs:2838–2843,3087–3136`: local iterators enumerate sequence nodes and alias-destination expansions. They are finite traversal helpers, not external coroutine protocols.

`Check.cs:739–742` explicitly restricts admitted generator functions to top-level functions with inline bodies. Additional admission checks restrict generic/parameter/yield shapes. `IR/FunctionLowering.cs` implements admitted producer consumption/replay rather than a universal heap-allocated resumable iterator protocol. Existing standalone generator support therefore does **not** establish member-generator or arbitrary-object-yield support.

Direct alternative: loop over the module-owned collection, then each specialization-owned collection; use explicit nested loops for fields/variants/canonical buckets. If a traversal can mutate its owner, snapshot the identity list first or use a mutation-safe iteration protocol. Materializing all results adds allocation and ownership work; direct traversal is usually simpler. Neither approach changes the lifetime architecture.

### Captures needing real translation work

* Parser `Attempt<T>` accepts `Func<T>`; its essential contract is transaction-like speculative parsing, not an escaping closure. Saved state and a tagged/direct parse routine can replace it.
* `LifetimeEffects.cs` uses a predicate callback to test participant conditions. A small mode enum/direct test can replace the callback.
* `LifetimeChecking.cs` uses `Stack<Action>` in expression/alias traversal. The saved actions include child visits, continuation bookkeeping, and temporary releases. Their LIFO order is semantic.
* `IR/ExecutionValidation.cs` uses a work stack of actions and branch/loop fact merges. Facts must be copied and intersected at the same control boundaries.
* `IR/FunctionLowering.cs` uses `Action<IrNode>`, actions accepting node arrays, and a work stack. A faithful replacement needs explicit continuation tags and payloads, not only a node-visit stack. Operand evaluation order, saved results, cleanup scopes, and continuation dispatch must remain intact.
* `Emission/Compilation.cs` schedules node/sequence visits and closing delimiters via a work stack. Explicit emit-work variants are straightforward, provided push order is retained.

Proposed technique, not a new requirement: define a work-kind enum and owned work records containing the necessary node handles, indexes, temporary results and continuation ID; process them in one loop. Keep graph nodes under their existing owners. Scratch work references must follow the same relationship/lifetime discipline rather than introducing arbitrary strong cycles. `GenericSpecialization.CloneSyntax` already demonstrates explicit stack frames carrying source node, copy node and next-child index.

## 4. Identity-key hashing and collection semantics

Three explicit `RuntimeHelpers.GetHashCode` sites were verified:

* `Semantics/CanonicalTypes.cs:157–158`: symbol component of the canonical primitive/array/function key. Bucket lookup at `35–55` still compares kind, symbol identity, display name and generic count.
* `Semantics/TupleTypes.cs:49`: combines each member type's identity hash with ordinal field-name hash; collisions are resolved by ordered full-key comparison (`SameKey`).
* `Semantics/UnionTypes.cs:74`: combines ordered canonical member identities; full identity sequence comparison resolves collisions.

These hashes are **not** semantic IDs, persisted addresses, or emitted ABI values. Collisions are already permitted. String hashing is likewise only bucket selection. Other dictionaries/sets use compiler object keys (semantic symbols/types, source modules, syntax nodes, IR nodes/sequences) for visited sets, indexes, alias facts, generated names and validation. Default reference identity must not accidentally become structural value equality during translation.

Available alternatives, in increasing sophistication:

1. Linear lookup using existing object identity comparison: simplest correctness baseline, potentially slower for large programs.
2. Monotonic compilation-local IDs assigned at object creation, used as integer hashes. Keep full-key equality; avoid ID reuse while keys remain live; do not confuse debug/display IDs with lifecycle ownership.
3. Owned bucket tables keyed by those IDs and strings, with explicit resizing/collision handling.

The current emitter lowers class equality through handle identity (see `EmitEquality` and `EmitHandleIdentityValue`), so source-language object identity is not dependent on exposing C addresses. The sibling contract review can further bound identity guarantees, but the compiler source does not justify a new unsafe address-hash capability.

Collection behavior needed beyond append/get:

* Reserve before rewiring. `SemanticSymbol.SetType` reserves the incoming type's reverse-use capacity before detaching the previous type or invalidating dependent IR. `IR/Model.cs` similarly reserves operand-use capacity before replacement.
* Explicit snapshots before graph mutation (`IR/Ownership.cs`), not live lazy enumeration across removal/destruction.
* True copy of nested mutable alias/fact sets before branching; union at appropriate joins and intersection for values available on all paths. A shallow map copy is not enough.
* Fixed-point iteration until effect summaries stop changing; the current alternating sweep direction is an optimization, not a required collection API.
* Stable field/member/source ordering where it controls constructor operand evaluation, output layout, or diagnostics.
* Capacity and byte-size arithmetic must reject overflow before allocation. Per `lyric-language-spec.md:873–875`, failure of a nonzero backing allocation is fatal, not a recoverable refusal; it promises no normal cleanup/finalization. A failed `realloc` must not overwrite the only original pointer. These requirements do not impose C#-style recoverable OOM atomicity.

## 5. Text, numbers, algorithms, and emitted C

### Text and diagnostics

The lexer works from source bytes, not UTF-16 text. It handles escapes, nested delimiter/interpolation state and identifier normalization. Its fixed format-specifier regex can be a direct state machine. Diagnostics preserve source-file identity and byte offsets. Inspection JSON has a direct traversal/escaping implementation; no reflection metadata or generic serialization dependency was found.

A compiler-local byte builder must support efficient incremental output, decimal/hex conversion, quoting/escaping, and deterministic materialization. Avoid repeated immutable concatenation becoming quadratic on large emitted programs. Unicode identifier normalization is a separate compiler service; do not conflate it with the language's byte-string operations.

`Common/IdentifierRules.Data.cs:1–8` records generation by `tools/unicode/generate_identifier_tables.py` and Unicode 16.0.0. The full generated file contains XID start/continue ranges, combining classes, decomposition mappings and composition mappings. No digest appears in its header. Reading all entries establishes coverage, not independent correctness or provenance authentication. Sorted static arrays/binary search can replace generated dictionary initialization.

### Numeric services

`Check.cs` uses exact large integers for literal accumulation, constant arithmetic, range/coverage calculations and target-width wrapping. Source parsing must diagnose overflow rather than first overflow the compiler's host integer. Replacing arbitrary precision with a fixed integer blindly would change accepted/rejected programs. A smaller custom representation is viable only with explicit bounds and demonstrated equivalence for supported literal/folding operations.

Floating constants require invariant parsing and finite/range checks; emitted C needs suitable float/double spelling independent of locale. General .NET formatting is larger than the need. Validate the chosen byte-to-float conversion and round-trip spelling against the existing supported numeric domain before calling the service complete. This audit did not run those tests.

### Algorithms

Dependency traversal, topological/type layout ordering, visited sets, work stacks, interning, pattern usefulness/exhaustiveness specialization, recursive-product coverage, generic cloning, and lifetime fixed points are direct algorithms. They do not intrinsically require virtual dispatch, reflection, LINQ, exceptions, or arbitrary closures. Their scratch structures need explicit ownership and the same equality semantics as their C# versions.

### Emission contract

The emitter uses structured IR and per-node C names rather than recursively embedding every source expression. Lowering preserves single evaluation and source evaluation order, including record initialization where source operand order differs from field layout order. Error propagation builds success/error paths and runs ordinary cleanup on early exit. The port must preserve this intermediate sequencing.

C and native-header text are staged in builders before final writer output. This avoids publishing a semantic-emission failure as a completed artifact, but does not itself guarantee atomic filesystem replacement after an I/O failure. Runtime helper names, concrete type layout, native-name mangling, UTF-8/byte escaping, integer widths and signed wrapping, finite float spelling, handle packing/unpacking, string ownership and retain/release must remain compatible with the C runtime. The external audit owns runtime-file and native-toolchain details; this report does not claim that reading the emitter validates its runtime implementation.

Class-field access retains a handle-based representation and resolves the payload for use, rather than assuming an indefinitely valid interior pointer. Maintained relationships and counted handles are lowered deliberately, not treated as ordinary C pointer fields. This is evidence for preserving the ownership architecture, not for bypassing it in the self-hosted compiler.

## 6. Lifecycle/error findings and bounded risks

Construction/destruction code generally uses concrete owners and reciprocal lists; type and IR rewiring explicitly reserves capacity before destructive mutation. Preserve validation-before-mutation and both ends of each relationship on successful operations and specified recoverable validation refusals. Reserve-first is an observed C# implementation technique, not a requirement to recover from Lyric backing-allocation failure. The earlier suggestion that sequential two-list updates create an OOM rollback audit obligation is withdrawn: `lyric-language-spec.md:875` makes nonzero backing-allocation failure fatal with no promise of normal cleanup or finalization. This does not weaken two-way-link invariants during continuing execution.

Exception translation is cross-cutting for paths that continue or return normally: speculative parse mismatch must discard speculative nodes; recoverable loading or semantic-validation failure must preserve the applicable ownership contracts; failed emission must not masquerade as complete output. Do not replace every `catch` with the same result code. Distinguish recoverable mismatch, user diagnostic, recoverable I/O failure, internal invariant failure, and fatal backing-allocation failure. The last is not a `Result` and has no normal-cleanup promise; its best-effort fatal diagnostic must not depend on successful heap allocation. Capacity/byte-size overflow is diagnosed before invoking the allocator, rather than misreported as an observed allocation failure.

Static reading cannot establish the final live-object count, allocation-failure behavior, generated C safety on every path, or a fully faithful Lyric port. Those need subsequent authorized tests. The ownership design itself is established direction, not an open speculative critique in this report.

### Ownership simplification: snapshots across logical retirement

`IR/Ownership.cs:91–99` copies `IrNode` references from the function registry. This is not by itself a safe Lyric snapshot recipe: C# keeps an object accessible after this compiler's logical `Destroy`.

* In the first loop (`10–59`), the current `Move` can be replaced and destroyed. More importantly, simplifying a `Ref` first snapshots its uses (`116–123`), destroys **other** nodes—the consuming `Unref` nodes—and then destroys the current `Ref` (`45–56`). Those `Unref` nodes may still occur later in the outer snapshot. The guard at `12–15` reads their `Destroyed` field and skips them. A refactoring that assumes every destroyed node is the current iteration entry would be wrong.
* The second loop takes a fresh snapshot (`63`) after the first rewrite phase. Its current node is a `Call`; it may destroy the call's operand-definition `Move` (`74–85`), not the current call. No destroyed-node guard precedes its `node.Kind` read at `65`. In an ordinary topological order the definition is earlier, but this loop's local contract does not establish that registry order must be topological. If a retired move occurs later, C# still permits reading its kind and skipping it as a non-call. Neither this nor the first loop's `Destroyed` read should be copied as dereferencing an invalid ordinary Lyric handle.
* `IR/Model.cs:173–203` detaches body/parent/children, operands/uses/transfers, symbol/origin/type links, sets `Destroyed`, and removes the node from its function; it does not physically free the C# object. `RemoveNode` removes registry membership and clears the function link (`284–292`). Graph retirement is thus explicit, while reference storage remains GC-managed.

An idiomatic alternative is a snapshot of non-reused function-local IDs plus a live-node registry: resolve each ID before use, skip IDs no longer registered, and keep all actual graph relationships under their existing owners. A registry lookup must not itself dereference a stale handle. Another simple alternative is to restart a direct traversal of live registry entries after each successful rewrite. That can cost more scans but avoids retained retired nodes. A work queue of live-reference relationships automatically detached on destruction is also possible if supported by the chosen container representation; it must not be assumed without implementing that relationship contract. These are translation choices, not evidence for a new language capability.

Preserve the second-loop optimization boundary: the comment and code at `60–85` deliberately process call operands only after earlier cleanup, and only finalize a move when it has one use, a source operand exists, and **no later argument contains an effectful operation**. `HasEffectfulArgumentAfter`/`HasEffectfulOperation` (`126–149`) recursively treat calls, stores, destruction, ref, and unref as effects. Moving finalization ahead of later argument evaluation would change observable behavior and lifetime safety. The snapshot fix must not merge these passes or weaken that effect check.

## 7. Priorities, not new requirements

**P0 — map compiler uses to the existing substrate before mechanical translation.** Start with implemented `Dict`, `HashIndex`, `ArrayList` and the other relationship modules. Check compiler-local identity keys, ordering, snapshot/copy behavior and graph-lifetime contracts; implement only demonstrated missing operations. Byte building and exact integer operations likewise need contract matching rather than an assumed absent library. Establish diagnostic/result conventions for recoverable errors separately from fatal backing-allocation behavior. These are porting checks, not evidence that maps must be invented or that recoverable OOM must be supported.

**P1 — prototype the hardest control-flow translation.** Translate a small parser speculation path and a continuation-heavy lowering path using direct state/continuation records. Check evaluation order, branch joins and failure cleanup against the C# behavior. This gives evidence about effort without requiring general closures or member generators.

**P1 — verify numeric/text/runtime boundaries.** Exact constants, float parsing/spelling, byte positions, identifier normalization, paths/import identity, output staging and C ABI helpers need explicit behavioral contracts. Integrate the independent source/runtime and spec-wide reports before marking any boundary gap confirmed.

**P2 — optimize after equivalence.** Replace linear interning with ID-key buckets, direct repeated traversals with safe cached indexes where justified, and simple buffers with tuned growth policies only after behavior is preserved. Generated Unicode data can remain generated. No audit evidence requires handwritten constants or identical C# collection APIs.

**Not established as necessary:** member generators, general closures/delegates, inheritance, exceptions, reflection, regex, runtime address hashes, a general-purpose big-number standard type, or a broad ownership relaxation. Some might be desirable independently; self-hosting source alone does not make them acceptance criteria.

## 8. Coverage reconciliation and lessons

The TSV contains one row per tracked compiler file with line count, full-read status and complete range union. Totals: 65 files / 36,644 lines; 6,166 lines are the large generated identifier table. The other generated policy file is also marked in the ledger. All executable source was read before the final generated-table ranges. Source ranges establish reading coverage only; generated data provenance and execution correctness have their separate limits above.

Lessons made explicit during the audit:

1. Port semantic obligations, not C# convenience APIs: identity, rollback, ordering, cleanup and exact constants are the irreducible requirements.
2. A callback used as a deferred continuation is materially different from a small captured helper; the former needs saved continuation data and dispatch.
3. Collections used in a maintained graph need validation-before-mutation, reciprocal links, mutation-safe traversal and deep fact copies, not just append and lookup. Existing `Dict` and relationship collections must be assessed before claiming a gap; capacity reservation does not imply recoverable backing-allocation failure.
4. Existing standalone generators do not establish member support; finite compiler traversals need not become generators at all.
5. Identity hashing is bucket selection, not a reason to expose addresses. Full-key equality and stable compilation-local IDs can preserve semantics.
6. Complete generated-table reading is coverage/provenance evidence, not certification of every constant.
7. Exact filenames and source references must be checked. A suspected mid-audit source change was resolved by checkout/status verification: it was a location transcription error; baseline source was unchanged.

Correction lesson: an assumed library inventory cannot support gap claims, and C# allocation exceptions cannot override Lyric's explicit fatal backing-allocation contract. The corrected report preserves ownership invariants without inventing recoverable OOM or normal-cleanup obligations.
