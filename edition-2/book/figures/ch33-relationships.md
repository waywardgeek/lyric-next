# Chapter 33 relationship coverage

`ch33-symbols.dot` draws only the new library relationships:

- Private global `table:SymTab?` stores a nullable permanent handle. Dashed
  single-head link is non-owning; null means the table has not yet been created.
- `SymTab.names` / `Sym.table` is maintained HashIndex refs membership. Dashed
  many-head link is not cascade ownership or counting. The reverse endpoint is
  supplied by the existing relationship. Its buffers represent this membership,
  not another ownership relationship to symbols.
- Sym's private spelling and cached hash are stored value data. The ordinary
  byte array is an independent owned value, not an identity-bearing child with
  a back-reference. Its label identifies the value relationship explicitly.

Source: `stdlib/sym.ly`, `stdlib/relations-hash-index.ly`. Both class instances
are create-only; the figure deliberately has no owning-table destruction arrow.
Policy queries are derived from existing declarations, not new model objects.
The Symbol syntax node's string argument uses the already-taught source/node/tree
relationships rather than introducing another expansion graph.

Regenerate with `dot -Tsvg edition-2/book/figures/ch33-symbols.dot -o edition-2/book/figures/ch33-symbols.svg`.
This inventory does not certify full-book relationship coverage.
