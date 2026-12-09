# Chapter 4 — diagram relationships

Heavy solid arrows: strong ownership; deleting the parent destroys its children. Thin dashed arrows: non-owning links; deleting the holder does not destroy the target. Gray dotted arrows: stored value data. Open arrowhead: one slot, possibly absent; filled arrowhead: potentially many. Back-references are maintained but not drawn twice.

## Scopes, declarations and checked expressions

- `Compilation.Analysis` → `SemanticAnalysis`: strong, one slot; reverse `SemanticAnalysis.Compilation`.
- `SemanticAnalysis.Scopes` → `SemanticScope`: strong, many; reverse `SemanticScope.Analysis`.
- `SemanticAnalysis.Facts` → `SemanticFact`: strong, many; reverse `SemanticFact.Analysis`.
- `SemanticScope.Children` → `SemanticScope`: weak, many; reverse `SemanticScope.Parent`.
- `SemanticScope.Symbols` → `SemanticSymbol`: strong, many; reverse `SemanticSymbol.Scope`.
- `SemanticSymbol.FunctionScope` → `SemanticScope`: strong, one slot; reverse `SemanticScope.Function`.
- `SemanticSymbol.Declaration` → `SyntaxNode`: weak, one slot; reverse `SyntaxNode.DeclaredSymbol`.
- `SemanticFact.Node` → `SyntaxNode`: weak, one slot; reverse `SyntaxNode.Fact`.
- `SemanticSymbol.Uses` → `SemanticFact`: strong, many; reverse `SemanticFact.Symbol`. A fact requiring a symbol cannot survive its destruction.
- `SemanticFailure.Diagnostic` → `Diagnostic`: data, one slot.

### Chapter 17 evolution of the declaration relationship

This figure depicts the earlier one-slot stage. Chapter 17 replaces the stored
SemanticSymbol.Declaration slot with SemanticSymbol.Declarations, a weak reciprocal
collection: an ordinary class may have several contributing SyntaxNodes, each with
DeclaredSymbol pointing back. Non-class declarations still admit one node.
Declaration remains an anchor accessor for operations that need one syntax origin;
it is not the authority for contributed-class availability or complete membership.
Destruction detaches every declaration. This changes the existing relationship's
cardinality, not its ownership or the identity of the canonical symbol.

## Canonical scalar identities

- **canonical-types**: `SemanticAnalysis.TypeBuckets` → `SemanticType`; strong.
  Reverse: `Analysis`.

- **canonical-symbols**: `SemanticType.Symbols` → `SemanticSymbol`; strong, many.
  Reverse: `Type`.

- **canonical-facts**: `SemanticType.Facts` → `SemanticFact`; strong, many.
  Reverse: `TypeLink`.

Relocated from Chapter 10: the analysis owns shared identities; types own the symbols and expression facts that require them, not the reverse. Scope and analysis ownership remains: multiple owners express multiple lifetime prerequisites. Destroying any owner destroys the dependent, and generated cleanup removes its other memberships. This is ownership-based invalidation, not a separate retirement checklist.

## Temporary analysis state

The companion `ch04-temporary.svg` draws only the new temporary relationships;
it does not repeat the canonical model's ownership edges. Names describe roles,
not private-name grading requirements.

- `analysis-arithmetic-entries`: Analysis strongly owns temporary ArithmeticEntry objects.
- `analysis-flow-states`: Analysis strongly owns temporary FlowState objects.
- `flow-state-memberships`: each FlowState strongly owns its independent FlowMembership occurrences.
- `arithmetic-entry-node`: a nonowning maintained entry-to-syntax link supports reverse lookup during discovery; only one active discovery entry per node is needed.
- `arithmetic-entry-hint` and `arithmetic-entry-expected`: distinct optional nonowning links to canonical SemanticType identities. Their reverse memberships permit complete detach; they do not transfer type ownership.
- `flow-membership-symbol`: each occurrence has a nonowning maintained symbol link; a symbol can have occurrences in several independent branch states.

Every link is maintained at both ends. Destroying temporary state destroys its
owned entries and detaches weak targets, never syntax, symbols, or canonical
types. Clear entries by rereading a surviving owner's live relationships rather
than retaining a snapshot across destruction. The chapter's computed and
assignment flags are scalar value data, not additional object relationships.
