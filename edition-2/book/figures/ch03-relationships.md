# Chapter 3 — diagram relationships

Heavy solid arrows: strong ownership; deleting the parent destroys its children. Thin dashed arrows: non-owning links; deleting the holder does not destroy the target. Gray dotted arrows: stored value data. Purple dashed arrows: dependencies retired when their declaration is destroyed. Open arrowhead: one slot, possibly absent; filled arrowhead: potentially many. Back-references are maintained but not drawn twice.

## Syntax ownership is not tree nesting

- `SourceFile.SyntaxNodes` → `SyntaxNode`: strong, many; reverse `SyntaxNode.Source`.
- `SyntaxNode.Children` → `SyntaxNode`: weak, many; reverse `SyntaxNode.Parent`.
- `SyntaxFailure.Diagnostic` → `Diagnostic`: data, one slot.

## Speculative parsing and deferred destruction

The source is the sole strong owner of nodes and attempts. The second figure
shows temporary state, not additional ownership. Each relationship is drawn
once across the two figures; reverse links are not duplicate arrows.

- `SourceFile.attempts` → `ParseAttempt`: strong, many; reverse `ParseAttempt.source`.
- `SourceFile.active_attempt` → `ParseAttempt`: weak, one optional slot; reverse `ParseAttempt.active_source`.
- `ParseAttempt.inner` → `ParseAttempt`: weak, one optional slot; reverse `ParseAttempt.outer`. This is the active nesting chain.
- `ParseAttempt.created` → `SyntaxNode`: weak, many; reverse `SyntaxNode.attempt`.
- `SourceFile.pending_syntax` → `SyntaxNode`: weak, many; reverse `SyntaxNode.pending_source`.
- `SourceFile.root` → `SyntaxNode`: weak, one optional slot; reverse `SyntaxNode.root_source`.

Inner commit transfers created memberships outward. Rejection transfers them to
pending destruction. Neither destroys objects during recursion. At phase end,
the source drains pending nodes and then completed attempts through fresh live
lookups. Generated destruction clears both ends of every membership. Read the
accepted root afresh afterward; a saved handle does not retain a node.
