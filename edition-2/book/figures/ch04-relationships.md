# Chapter 4 — diagram relationships

Heavy solid arrows: strong ownership; deleting the parent destroys its children. Thin dashed arrows: non-owning links; deleting the holder does not destroy the target. Gray dotted arrows: stored value data. Purple dashed arrows: dependencies retired when their declaration is destroyed. Open arrowhead: one slot, possibly absent; filled arrowhead: potentially many. Back-references are maintained but not drawn twice.

## Scopes, declarations and checked expressions

- `Compilation.Analysis` → `SemanticAnalysis`: strong, one slot; reverse `SemanticAnalysis.Compilation`.
- `SemanticAnalysis.Scopes` → `SemanticScope`: strong, many; reverse `SemanticScope.Analysis`.
- `SemanticAnalysis.Facts` → `SemanticFact`: strong, many; reverse `SemanticFact.Analysis`.
- `SemanticScope.Children` → `SemanticScope`: weak, many; reverse `SemanticScope.Parent`.
- `SemanticScope.Symbols` → `SemanticSymbol`: strong, many; reverse `SemanticSymbol.Scope`.
- `SemanticSymbol.FunctionScope` → `SemanticScope`: strong, one slot; reverse `SemanticScope.Function`.
- `SemanticSymbol.Declaration` → `SyntaxNode`: weak, one slot; reverse `SyntaxNode.DeclaredSymbol`.
- `SemanticFact.Node` → `SyntaxNode`: weak, one slot; reverse `SyntaxNode.Fact`.
- `SemanticFact.Symbol` → `SemanticSymbol`: weak, one slot; reverse `SemanticSymbol.Uses`.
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

- **canonical-symbols**: `SemanticType.Symbols` → `SemanticSymbol`; dependency.
  Reverse: `Type`.

- **canonical-facts**: `SemanticType.Facts` → `SemanticFact`; dependency.
  Reverse: `TypeLink`.

Relocated from Chapter 10: the analysis owns shared identities; symbols and expression facts are users, not owners of their types.
