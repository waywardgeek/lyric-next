# Source and lifecycle audit — Cadence

Source inspection only; no new execution checks. Complete reads recorded separately in files.tsv; partial Check.cs/Lexer reads are not complete-file coverage.

## Source and module boundaries

- Check.cs ValidateSource (lines 50–79) rejects lone CR with LYC001. Scanner location handling does not determine source acceptance.
- SourceRules maps forbidden properties from pinned tables; IdentifierRules implements explicit NFC decomposition/reordering/composition, including Hangul, rather than host normalization. Lexer/SourceFile.cs around 436 rejects non-NFC identifiers instead of rewriting them. Runtime rune decoding/output accumulation still needs Lyric mapping.
- SourceModule collections have reciprocal SourceFile.Module and ImportEdge.From/To links. Compilation owns source files and modules separately; module deletion detaches weak sources/import edges rather than destroying separately owned files. SemanticPackage similarly owns membership, analysis owns package identity, with teardown before source-membership mutation.

## Canonical specializations

Complete reads: Common/GenericSpecialization.cs, Semantics/GenericSpecialization.cs, Common/MultiClassInstantiation.cs. The implementation and Common/Semantics MultiClassArguments files have now also been read completely.

- Specialization identity uses the original template and every ordered canonical type argument. Repeated type arguments are separate binding occurrences, not deduplicated memberships.
- Constructor validates arguments before publication, attaches analysis and template, then builds bindings/cloned syntax; failure destroys the partial specialization. CloneSyntax already uses an explicit stack with source/copy/next-index frames. A C# local helper does not establish a need for runtime closures.
- Destroy invalidates IR, marks retirement before cascades, destroys declaration/scopes/nodes/bindings, and detaches template/analysis. GenericBinding destruction retires its still-live specialization, preventing stale dependencies. Preserve this model in Lyric rather than relying on allocation reclamation.
- MultiClass participant bindings represent role occurrences: one class can occupy multiple distinct roles. Ordinary type arguments are distinct from participants. Preserve this distinction during reconstruction.
- ConcreteEnums/ConcreteFunctions (Semantics/GenericSpecialization.cs295–315) are C# member generators. Actual Lyric member-generator availability and direct traversal alternatives need evaluation with callers; this is an open translation question, not an approved new feature.

Established ownership rules are the design foundation; the audit concerns faithful implementation and required expressiveness, not reopening those rules.

## Relationship instance retirement

- MultiClassInstantiation validates endpoint roles/labels and complete canonical arguments before registration; construction failures invoke retirement to roll back partial memberships. Matches compares all ordered arguments, endpoints, labels and policy, not just endpoint types.
- Destroy marks retirement first, removes argument dependencies, clears contributed view links, destroys scopes and cloned roots, then detaches participants and analysis. Endpoint identities remain available while contributed scopes retire.
- MultiClassArgument establishes both instance and type memberships in its constructor. Destroying a live published argument retires its owning instance. Type-side removal rejects a published live detach before mutation; only unpublished rollback or retirement can detach it.
- Preserve these explicit operations in the Lyric model. The relationship semantics are established requirements; these source reads do not constitute new leak or rollback execution tests.

## Open mapping: canonical identity hashing

CanonicalTypes.cs153–158 uses RuntimeHelpers.GetHashCode only as a bucket selector; InternType35–54 compares the full key using actual object identities. Need map stable identity-key hashing to supported Lyric operations or an explicit alternative without weakening equality. CanonicalTypes.cs and Common/SemanticTypes.cs are now read completely; this remains a mapping question, not a demonstrated language gap.

The canonical bucket collection is authoritative ownership, not an auxiliary cache. Component types and declarations are non-owning dependencies with reverse memberships; retirement cascades to dependent users, not to component types. Canonical enumeration forbids creating or retiring types during traversal. Preserve these contracts regardless of the chosen Lyric container.

## Structured IR ownership and mutation — parent source review

Complete reads: `compiler/Common/IR.cs` and `compiler/IR/Model.cs` (file lengths and baseline hashes verified).

- IR functions own node arenas, including detached construction drafts. Structured tree links are weak; destroying one node detaches its children rather than recursively deleting them. Function destruction drains operands before arena nodes.
- Each operand is an owned occurrence under its consumer and has a weak definition link with a reverse-use membership. Repeated operands are distinct relationships, not a set of value identities. Definition destruction detaches uses without deleting consumers.
- Constructors roll back partial registration. Add/remove operations validate ownership and same-function identity before mutation; tree attachment rejects cycles. `IrOperand.SetDefinition` reserves the new reverse-use slot before detaching the old definition, preserving the original edge on allocation failure.
- Managed relationship-slot classification uses participant and selected-field metadata, not a blanket rule for all class-valued expressions. Preserve this distinction when reconstructing lifetime operations.

Self-hosting mapping: these are explicit arena, tree, operand, and reverse-use relationships, expressible through the established ownership model. Preserve validation-before-mutation and complete two-way retargeting, but do not import C# allocation-exception recovery as a language requirement. The specification's dynamic-array backing contract (line 875 at this baseline) makes nonzero allocation failure process-fatal and promises no normal cleanup. Explicit capacity reservation may remain useful, but recovering the original edge after allocation failure is not a promised Lyric behavior. This source inspection does not establish a working Lyric translation, allocation-failure experiment, or general leak proof. No new language feature is declared necessary by this slice.

## Ownership rewriting — confirmed translation hazard, design choice pending

Complete read: `compiler/IR/Ownership.cs` (baseline hash and length verified). The pass snapshots nodes before mutation, removes aggregate/participant borrowed holds, and delays receiver-holder release until after call argument effects. Rewriting uses the declared operand/tree operations rather than raw collection mutation.

The completed compiler audit confirms a concrete translation hazard: rewriting can retire a node that appears later in a captured snapshot. C# can still inspect that object's fields because garbage collection has not reclaimed it. Lyric must not dereference a destroyed handle, including merely reading its kind or destruction flag. See `compiler-report.md` for the two-pass call-path evidence; neither pass should rely on readable retired objects.

Possible translations use non-reused work identifiers resolved through the live arena, or mutation-safe/restartable traversal. That choice remains pending: no implementation has been selected or tested. Preserve the boundary between rewrite passes, avoid accidentally processing newly inserted operations, and retain delayed release after call-argument effects. This is a compiler traversal-design obligation, not a reason to relax established lifetime rules. No execution probe was run.
