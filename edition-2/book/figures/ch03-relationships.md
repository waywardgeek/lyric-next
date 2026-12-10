# Chapter 3: counted syntax lifetime and navigation

`SyntaxNode` is a counted value class. Parser locals retain drafts directly;
`SourceFile.syntax_root` directly retains the accepted root. The source is not an
arena owning every node. Failed alternatives release their draft holders normally.

An ordered `DoublyLinkedList` `refs` relationship supplies syntax children,
parent, and sibling navigation. Each child membership retains the child exactly
once. **The structural parent backlink does not retain the parent or contribute
to its reference count.** Sibling and first/last links add no counts either.
Removal clears structural links before releasing the membership's reference.
A child retained elsewhere survives that removal with no syntactic parent.

Last release of a node releases its child memberships. Application code does not
explicitly destroy counted nodes. Existing long-chain boundaries must exercise
cleanup as well as parsing and iterative serialization; compilation alone does
not prove deep-tree runtime tolerance.

Nodes store source coordinates, not retained source/token references. Parsing and
inspection receive a live source explicitly. A node alone does not keep its source
bytes alive. Clear the accepted root before re-tokenizing; source cleanup releases
its root field. All nodes constructed by a parse use that source's coordinates.

Other holders can use direct counted fields without fabricated reverse links.
Choose additional backlinks only when navigation needs them. An ordinary counted
field called `parent` is not automatically non-retaining; the maintained
relationship gives structural links their special semantics.

A speculation checkpoint contains token position, the half-consumed `>>` flag,
and recoverable diagnostics. Resource exhaustion stays sticky. Build drafts
without modifying a preexisting accepted tree until the alternative succeeds.
No attempt object, allocation count, rejected-node flag, or pending queue is needed.
