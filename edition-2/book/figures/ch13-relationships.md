# Chapter 13 — diagram relationships

## Approved Lyric traversal adaptation

- **in-flight**: `IrFunction` → pending `IrNode` objects; nonowning, many.
  Each pending node records its function membership and predecessor/successor
  links. Complete relationship operations update both ends and neighboring links.
  Generated node destruction detaches pending membership; removing membership
  does not destroy the node. One active pass per function; fresh nodes wait until
  the next pass. Early exit drains memberships without destroying nodes.

The strong function-to-node ownership relationship is drawn only in Chapter 9.
This figure adds Bill's approved deletion-safe traversal design, not a claim about
stored relationships in the original C# implementation. Its implementation and
chapter-entry grader migration remain unperformed in this prose-only phase.
