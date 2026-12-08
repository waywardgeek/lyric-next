# Chapter 7 — diagram relationships

Heavy solid arrows: strong ownership; deleting the parent destroys its children. Thin dashed arrows: non-owning links; deleting the holder does not destroy the target. Gray dotted arrows: stored value data. Purple dashed arrows: dependencies retired when their declaration is destroyed. Open arrowhead: one slot, possibly absent; filled arrowhead: potentially many. Back-references are maintained but not drawn twice.

## Canonical array dependency

- **array-types**: `SemanticType.Arrays` → `SemanticType`; dependency.
  Reverse: `Element`.

Relocated from Chapter 10. The analysis owns both identities. Element retirement retires dependent arrays; retiring an array does not destroy its shared element. Symbol and fact users were introduced in Chapter 4.
