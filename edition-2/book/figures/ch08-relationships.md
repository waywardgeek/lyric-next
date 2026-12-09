# Chapter 8 — diagram relationships

Heavy solid arrows: strong ownership; deleting the parent destroys its children. Thin dashed arrows: non-owning links; deleting the holder does not destroy the target. Gray dotted arrows: stored value data. Purple dashed arrows: dependencies retired when their declaration is destroyed. Open arrowhead: one slot, possibly absent; filled arrowhead: potentially many. Back-references are maintained but not drawn twice.

## Class scopes and nominal types

- `SemanticSymbol.MemberScope` → `SemanticScope`: strong, one slot; reverse `SemanticScope.Class`.

- **nominal**: `SemanticSymbol.NominalType` → `SemanticType`; strong.
  Reverse: `Declaration`. The declaration and analysis own the dependent nominal type. Destroying either prerequisite cascades to the type; generated teardown detaches surviving memberships. The dependent type does not destroy its declaration.
