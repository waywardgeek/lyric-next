# Chapter 7 — diagram relationships

Heavy solid arrows: strong ownership; deleting the parent destroys its children. Thin dashed arrows: non-owning links; deleting the holder does not destroy the target. Gray dotted arrows: stored value data. Purple dashed arrows: dependencies retired when their declaration is destroyed. Open arrowhead: one slot, possibly absent; filled arrowhead: potentially many. Back-references are maintained but not drawn twice.

## Canonical array dependency

- **array-types**: `SemanticType.Arrays` → `SemanticType`; strong ownership of zero or more dependent array identities.
  Reverse: `Element`.

Relocated from Chapter 10. The analysis owns both identities. The element identity also strongly owns array identities that require it, following Chapter 4’s prerequisite-to-dependent rule. Generated cascades and reverse detachment destroy dependent arrays when their element is destroyed; destroying an array does not destroy its shared element. Symbol and fact users were introduced in Chapter 4.
