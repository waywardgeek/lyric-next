# Chapter 15 relationship companion

This chapter adds tagged-type kinds and broadens existing relationships. It does
not add a persistent enum registry, alternative registry, pattern tree, or pending
storage-validation list. Consequently it introduces no new relationship arrows.
Earlier figures remain the record of where each relationship was introduced;
the field-name changes below are explicit cross-references, not duplicate figures.

## Canonical components: Chapter 10

The `tuple-positions` relationship in `ch10-canonical.dot` now uses
`SemanticTypeComponent.Container`, rather than `Tuple`. The container strongly
owns component occurrences in its `Components` list. Each occurrence retains
`Container` and `Component`; position comes from the ordered collection, not a
stored index field. Its component retains the reciprocal `ComponentUses`
relationship. Both tuple and union types use these same links.

Tuple identity remains ordered. Union identity is an unordered set of canonical
types; its retained component order is an internal representation choice. A
container's destruction removes occurrences without destroying shared component
types. Component retirement invalidates dependent containers. This changes the
allowed parent kind and equality policy, not the ownership topology.

The canonical nominal-declaration relationship introduced in
[Chapter 8](ch08-relationships.md) now also
connects an enum type with its enum declaration. Existing symbol, semantic-fact,
and IR type users continue using their reciprocal canonical-type relationships.

## Concrete declarations: Chapter 11

The `specialized-function` relationship in `ch11-specializations.dot` is now
`GenericSpecialization.Declaration` ↔ `SemanticSymbol.Specialization`. The
specialization still strongly owns one concrete declaration, now of the same
kind as its function or enum template. Its existing analysis/template parents,
owned syntax clone, type-binding occurrences, and reverse type dependencies are
unchanged.

The old figure's “concrete callable” label describes the Chapter 11 subset. In
Chapter 15 read it as “concrete declaration.” Callable enumeration explicitly
filters function templates; an enum specialization must not enter lowering as a
function. Destruction retires the concrete declaration before its clone and type
bindings and detaches reciprocal memberships. No second specialization cache is
introduced.

## Variant declarations: existing symbol/scope relationships

An enum declaration owns its member scope. That scope owns variant declarations.
Each variant owns its member scope, which owns the actual payload field symbols.
These use the already introduced declaration/member-scope and scope/symbol
relationships. `Variants()` enumerates actual declarations, and `VariantOrdinal()`
derives source order from those relationships rather than storing a second tag
inventory.

Enum pattern and construction facts refer to actual variant or field symbols
through existing fact/symbol relationships. Tagged IR does the same through its
existing symbol link. Union IR instead uses its existing canonical type link and
integer literal index. New operation kinds add no persistent edges.

## Direct pattern syntax: no new persistent edges

The match-only implementation uses original syntax nodes directly. The earlier transient conditional-pattern view was removed; it never introduced persistent model relationships.

## Source audit and limits

The original C# construction draft was checked against `Common/GenericSpecialization.cs`,
`Common/SemanticTypes.cs`, `Common/SemanticModel.cs`, `Common/IR.cs`,
`Semantics/GenericSpecialization.cs`,
`Semantics/EnumModel.cs`, and `Semantics/UnionTypes.cs`, with existing Chapter 10
and 11 inventories consulted for duplicate-edge avoidance. This is an author
source mapping, not an independent structural review or rendered-page inspection.
Historical figure manifests have not been refreshed or relabeled as current
verification receipts. Before chapter publication, verify the book's rendered
cross-references and class-guide placement at reading size.
