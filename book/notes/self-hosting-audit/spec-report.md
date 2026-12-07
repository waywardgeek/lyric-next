# Root specification comparison — bounded source audit

Baseline: `00b23a7cf2897879ee3a2c18a64b75191d4251fc` (`00b23a7`).

## Conclusion

The repository contains a substantial executable compiler and ordinary-Lyric library, not merely a parser. It does **not** implement the entire root specification. The root also mixes present contracts, historical examples, explicit implementation boundaries, and future proposals. A missing future feature is not automatically a self-hosting prerequisite.

All text of `lyric-language-spec.md:1–3177` was read, including every Section 1–19 chunk. `spec-coverage.tsv` preserves all **171** supplied rows, ranges, headings, and order. Each has an individual assessment, implementation locations, public-grader candidates, and a separate execution-evidence field.

| Primary row classification | Rows |
|---|---:|
| implemented/source-supported | 56 |
| partial | 72 |
| missing | 14 |
| intentionally deferred | 11 |
| contradicted | 10 |
| uncertain | 8 |
| **Total** | **171** |

These are classifications of unequal-sized document chunks, **not a completion percentage, count of independent features, or test-pass count**. Parent introductions do not inherit proof for their children. `implemented/source-supported` means inspected source supports the stated core behavior; it is not an exhaustive correctness proof. `partial` often includes clearly supported behavior plus explicitly named unsupported or insufficiently traced scope. `uncertain` is an evidence limit, not a claim that implementation is absent.

**No builds, tests, downloads, installations, production/spec edits, delegation, or commits were performed.** Only this report and `spec-coverage.tsv` were written. Existing untracked work was preserved. No self-hosting or fixed-point claim is made. Chapter 32's human walkthrough remains pending under the audit README.

## Highest-value findings

### F1 — Unsafe allocation behavior contradicts an explicit retained-check requirement

**Requirement:** root lines 857–877 require allocation-size validation and fatal allocation failure handling. Lines 2353–2355 explicitly distinguish unchecked arithmetic/indexing from allocation: “Allocation failure and allocation-size validation … remain checked.”

**Source trace:** `compiler/Emission/Compilation.cs:400–460` emits `ly_array_new` and `ly_array_reserve`. Both size-limit checks and null-allocation checks sit inside `#if LYRIC_SAFE_CHECKS`. The emitter derives unsafe mode from `Analysis.Unsafe` and emits `LYRIC_SAFE_CHECKS` as zero in unsafe mode (`Compilation.cs:46,155–158`), disabling these guards. In reserve, the assignment `array->data = replacement` is outside the conditional guard. Thus failed `realloc` in that mode can overwrite the only descriptor pointer with null instead of taking the prescribed fatal diagnostic. `EmitArrayMutation:2869–2887` also suppresses the push length-overflow guard in unsafe mode. `ClassStorage:1907–1916` suppresses class-handle exhaustion checks there.

**Consequence:** the implementation's unsafe boundary is broader than the current root's explicit allocation exception. This is a source-level discrepancy, not an observed OOM crash. No allocation-failure experiment was run.

**Invariant to reconcile:** every mode promised by the root must validate allocation counts/bytes before narrowing or allocation, preserve the original allocation until replacement succeeds, and follow its stated fatal-failure policy. Alternatively changing that contract requires an explicit language decision, not this audit. Relevant public suites are under `graders/ch06`, `ch13`, `ch14`, and `ch27`; their entire unsafe allocation matrix was not inspected here. The compiler worker should integrate its independently inspected mode contract before deciding whether this is implementation debt or stale root prose.

### F2 — Three independent contract migrations leave contradictory root prose

1. **Borrowing versus copying.** Lines 1213–1225 require ordinary aggregate arguments to borrow mutable storage by default. Line **1847** still says ordinary Lyric array parameters retain value-copy rules. Lines 2656–2658 also retain an older “shared array backing … not restored” statement that needs to distinguish ownership-sharing from bounded borrowing. `Check.cs:6749–6851`, especially 6816–6844, implements the current borrowing rule, preserves permissions, and requires exact reference storage types. This is not evidence that default borrowing itself is unsafe or undecided.
2. **Relationship refusal/result protocol.** Lines 1557–1588 promise `Single.set/remove` and many-child attachment/removal returning `Result<unit>` with recoverable refusal. Lines **2251–2257** explicitly describe the later unit-returning `add`/`remove`, `prepare`, checked-fatal preconditions, and deferred mandatory relationships. `CheckSignatureCore:792–831` requires unit. `stdlib/relations-one-to-one.ly:14–29` and `relations-array-list.ly:16–46` implement that later contract. The two-ended mutation and destruction rules are implemented; the disagreement is the public operation/protocol surface.
3. **Assertions/testing commands.** Lines 2641–2643 specify implemented `assert(bool)` with no custom message and unsafe condition erasure. Lines **3044–3052** still propose `test_` discovery, `assert(condition,message)`, and `assert_eq`. `Check.cs:847–851` declares one bool parameter; `Emission/Compilation.cs:315–330` emits fatal `LYR010`. The driver has no `lyric test` discovery/runner. Public Python graders are not an implementation of that source command.

These should be reconciled as documentation/contract debt before using root examples as self-host chapter acceptance fixtures. This audit makes no spec edits and does not select replacement designs.

### F3 — Bodyless contribution binding is current; braced mapping examples are not interchangeable

Root **1950–1954** says executable `impl` contributions are bodyless and mapping syntax is future design. Lines 1968–1972, 1985, 2014, 2158, 2170–2190, and 2202 still show braced bodies or mappings. Section 13 itself bounds Chapter 31 to single-participant existing-method capabilities at **2273–2283**.

`CheckStructuralInterface:445–653` requires one plain type parameter, ordinary methods, exact signatures, permissions, receiver acquisition, and visibility. It rejects unsupported structural contract shapes. Explicit multi-class storage/relationship binding is a different mechanism from general structural multi-role conformance. The shipped Dict uses bodyless generic `impl` declarations (`stdlib/dict.ly:82–86`).

Consequently, abstract `Collection`, general interface-qualified multi-role calls, labeled structural constraints, field mappings, and inline adapter bodies cannot be counted implemented merely because explicit role-labeled storage contributions work. The ledger distinguishes missing whole surfaces from mappings expressly identified as future. Public Chapter 31 capability fixtures test actual narrower admission, including negative signature/visibility/receiver cases.

### F4 — Settled language requirements still missing from executable admission

These are real specification gaps, but their self-host necessity needs a concrete port use:

- **Slices/fixed windows/overlap-safe whole-window assignment:** root 232–247 and 981–1057. `CheckExpressionNode:7068–8108` has indexing but no admitted slice/window case; the default is `Unsupported`. `stdlib/io-files.ly:89–92` explicitly keeps offset selection inside the native boundary until borrowed windows exist. Ordinary writable whole arrays and element borrows are not fixed windows.
- **General optionals:** root composite/optional and `Point?` examples at 1058–1080 exceed the current `ReadType:5118–5125` restriction to nullable class handles. Explicit postfix unwrap at 7545–7551 enforces the same boundary.
- **Callable values/nonescaping closures:** `ReadType:5090–5266` does not admit function types; ordinary function names are rejected as values at 7774–7777. Root 1227–1243's concrete nonescaping environments are therefore not executable. Escaping closures and resumable generators are separately deferred and must not inflate this gap.
- **Fallible constructors:** root 1625–1651 requires `Result<Class>` construction and partial-object error cleanup. `ValidateFunctionReceiver:1696–1700` rejects non-unit constructor results, and class calls at 8025–8072 produce class identity directly. Existing ordinary Result propagation is not fallible-constructor support.
- **Array/string concatenation:** root 2686–2697 requires independent value `+`; binary arithmetic at 7368–7385 accepts numeric operands, not arrays. Formatting's own assembly loops do not implement general array `+`.
- **Compound field/index assignments:** root 2320–2325 states their once-only destination/lifetime behavior; `CheckAssignment:4732–4907` admits the local subset but rejects compound field/index forms. Plain assignment and local compounds do not satisfy that broader clause.
- **Runtime library surface:** no shipped `Sym`/interner, dictionary-literal lowering, StringBuilder/push_bytes, general `str_*` package, or strict `parse_int`/`parse_float` Result APIs. This conclusion combines the complete shipped-library read with semantic type/expression admission, not search absence alone. Lexer symbol tokens and compiler numeric literal parsing are not runtime implementations.

**Sym remains the next agreed increment. Its representation, interner ownership, and design are not chosen here.**

### F5 — Significant implementation is source-supported across layers

The following are meaningful existing capabilities, not parser-only acceptance:

- **Explicit ownership/lifetime.** `LifetimeChecking.cs:1–430` establishes named and temporary storage identities, root/depth/component paths, contained-reference slot graphs, cleanup holders, class-growth/destruction separation, and ordered cross-call obligations. Selected later routines were also inspected, but not the complete solver as a formal safety audit. `IR/ExecutionValidation.cs:1–207` validates executed definitions and single consumption of pending transfers across branches, loops, scopes, and exits. `IR/Lowering.cs:117–135` validates before and after ownership simplification.
- **Complete generated destruction order for supported classes.** `IR/Lowering.cs:149–236` calls final first, all child-role detach fragments before all parent-role cleanup fragments, releases ordinary owned fields, then reclaims storage. Shipped templates re-read current membership after callbacks/cascades rather than caching a stale successor. This supports the established relationship model; it does not make unsupported fallible constructors complete.
- **Borrow-containing structs deliberately do not escape.** Root 421–450 explicitly bans their return/storage escape even if a target might live longer. `ValidateFunctionResult:1638–1645` is conforming conservatism, **not a missing lifetime inference feature**.
- **Typed storage modes.** `ClassStorage:1793–2091` implements fixed-chunk pointer AoS, production SoA index storage, separate fresh debug identities, refcounts, and reuse. Concurrent locking and field-specific payload compaction are separate future requirements.
- **Status/Result.** `stdlib/errors.ly:1–80` defines the closed codes, private counted ErrorDetails, nullable-handle Status, and canonical Result. `FunctionLowering:717–800` branches on success, extracts payload or preserved status, wraps Err explicitly where necessary, and uses normal return cleanup.
- **HashIndex/Dict.** `relations-hash-index.ly:85–157` filters by hash but calls equality, refuses duplicates before attachment, and maintains both endpoints. Rehash moves nonowning slot handles without changing identities/memberships. `dict.ly:10–86` updates actual entries, copies keys/values, owns through HashIndex, and enumerates through a nonowning ArrayList. No claim is made that compiler signatures prove arbitrary user hash/equality laws.
- **Formatting.** `CheckExpressionNode:7561–7717` type-checks options and binds actual formatter symbols. `FunctionLowering:828–894` captures all fields before conversion/assembly. `stdlib/format.ly:1–223` handles byte widths/padding/integer magnitudes and delegates original-width floats to ordinary `std.ryu`. `compiler/Lyric.csproj:21–28` installs Ryu under `stdlib/ryu`; its absence from the top-level stdlib source directory is not missing implementation.
- **Real I/O ownership.** File/Directory are counted owners with explicit close and final cleanup, and native adapters use generated declarations. `write_all_descriptor` preserves transferred-byte progress and does not retry the whole buffer after failure. General Reader/Writer/buffering/subprocess/path APIs are not thereby complete.

## Existing exercise evidence and public grader review

No grader was executed. Fixture source and passing receipts are different evidence.

Fully inspected focused grader files:

- `graders/ch31/arithmetic.py:1–30`: ordinary regression plus primitive add/mul overflow diagnostics.
- `graders/ch31/visibility.py:1–98`: actual imported-module visibility, inherited requirements, caller-defined types.
- `graders/ch31/static_capabilities.py:1–724`: structural constraints, modes, default struct receivers, inherited requirements, primitive capability support/exclusions, bytes and temporaries.
- `graders/ch32/argument_model.py:1–142`: **compiler-model dependency refusal and retirement**, not ordinary call argument semantics.
- `graders/ch32/hash_index.py:1–150`: growth/removal, independent keys, real collisions, duplicate refusal without membership mutation, private operations.
- `graders/ch32/dict.py:1–135`: update identity, key copies, collisions, removal/enumeration, counted release effects, private key and capability refusals.
- `graders/ch22/formatting.py:1–114`: exact byte output, original float width, nonfinite/precision/padding, eager snapshots/evaluation order and propagation.

Their imported harnesses and all other public suites were **not exhaustively audited here**. TSV `public_grader_candidates` lists existing relevant suite paths by subject; it deliberately does not claim every listed file was fully read or every row has a positive/negative fixture. The compiler worker owns complete compiler-file inventory; this worker does not claim its coverage. An exhaustive 59-numbered-case-to-fixture reconciliation remains unestablished (row 166).

Retained historical evidence inspected: `third_party/ryu/evidence/verification-closeout.json`, specifically `reference_full_matrix`, `reference_post_review`, and `limits`. It records **53 checks with zero exit codes**, `complete: true`, and compiler SHA-256 `34531f759baa93a4118138ba5c8c7619f19b48045057a036b55de50a81eb3095`. It records eight later shortest-text/allocation checks, explicitly says the full matrix precedes readability edits, and disclaims a post-review full matrix/fresh benchmark/exhaustive proof. Current compiler/source hashes were not matched to that receipt here. Three TSV rows cite this bounded historical exercise; they are not three newly passing tests. No broad Chapter 32 campaign result is independently certified by this report.

## Deferred scope versus self-host entry criteria

- Root **2585–2606** explicitly allows ordinary per-payload allocation for bootstrap: field heaps, compaction and compact selectable widths need not delay self-hosting.
- Section 15's concurrent runtime remains unfinished. Single-threaded compiler construction does not automatically require its class locks, payload guards, channels, joins or cancellation protocol.
- Escaping closures, independently resumable generators, deletion-tolerant traversal, adapters/mapping bodies, controlled FMA, and network I/O have explicit future boundaries.
- C# callbacks/delegates, exception patterns, and convenience collections are **not automatically Lyric language requirements**. The other workers' concrete host-use inventory must determine which need an idiomatic translation, ordinary library addition, or real language increment.
- Source-supported Dict, relationships, bytes, formatting, numerics, Status/Result and bounded native I/O are useful readiness evidence. They do not prove a maintainable compiler port or fixed point.

Recommended integration order: reconcile contradictory current contracts; retain the agreed Sym increment without designing it here; map concrete compiler operations to the actually supported surface; then identify the smallest justified library/language additions and explicit bootstrap comparison criteria with Bill. No rewrite or new acceptance campaign is authorized by this recommendation.

## Coverage and verification limits

**Specification:** complete read of lines 1–3177. Reliable final contiguous recovery ranges were 1–28, 29–114, 115–700, 701–1300, 1301–1900, 1901–2500, and 2501–3177; no unreviewed root-spec range remains. Earlier capped reads were not counted as complete merely because their requested endpoint was larger.

**Implementation:** selected routines across lexer, loading, checker, lifetime analysis, specialization/composition, lowering, validation, emitter, and driver, plus all 13 top-level `.ly` files and three native C files in shipped `stdlib`. Fully retained final reads include `Lexer/SourceFile.cs:1–612`, `Driver/Program.cs:1–432`, `IR/Lowering.cs:1–238`, and `IR/ExecutionValidation.cs:1–207`. Large compiler files were not all reviewed end to end by this worker. Important retained checker ranges include 445–900, 1638–1730, 4880–5266, 6749–6854, and 7068–8108. Important retained backend ranges include 1–100, 315–523, 1793–2091, and 2869–2964; other selected ranges were read earlier. Lifetime analysis was reviewed selectively, not as a complete safety proof. TSV implementation locations can identify a larger relevant routine family than the fully retained source ranges; do not transfer them into shared `files.tsv` as complete-file coverage.

**Generated/numerical data:** this report traces formatting integration and reads retained verification metadata, but does not independently certify all Ryu numerical routines/tables or pinned Unicode generated-data provenance. The dependency worker owns that complete inventory.

**Audit recovery:** large unretained outputs and an incorrect assumed inventory schema led to two rejected draft mappings. Both failed before producing an output report. The actual schema/ranges were recovered; the entire root text was reread in complete retained batches; the final TSV was strictly compared against all original range/heading tuples. Earlier chat claims about indentation-sensitive syntax, nested block comments, Result-returning Dict lookup, and borrowed-struct returns were incorrect and are superseded by this report. Lesson: retaining actual source and checking the authoritative ledger is necessary; requested reads and remembered headings are not evidence.

**Bottom line:** a complete root-text, row-accounted comparison with concrete cross-layer findings is delivered, with explicit uncertainty and selective grader/source-review boundaries. It is not whole-language conformance certification or the other workers' complete implementation/dependency inventory.
