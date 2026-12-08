# Chapter 16 — expansion relationship inventory

Original Edition 1 source mapping: `compiler/Common/GeneratorExpansion.cs`, the expansion relationships in
`Common/SemanticModel.cs` and `Common/SyntaxNode.cs`, and lifecycle implementations
in `Semantics/GeneratorExpansion.cs`, `Semantics/SemanticModel.cs`,
`Semantics/SemanticSymbol.cs`, `Semantics/FunctionScope.cs`, and
`Syntax/SyntaxNode.cs`.

`ch16-expansions.dot` is the maintained figure source. Regenerate its SVG with:

```sh
dot -Tsvg book/figures/ch16-expansions.dot -o book/figures/ch16-expansions.svg
```

This is a new figure, not a refresh of earlier source-pinned manifests. Nodes
with the same type name show distinct roles, not subclasses. The book's existing
heavy ownership, thin dashed dependency, and one/many arrowheads apply. Dependency
meaning is also written in the edge label; color is not required to read it.

## New relationships, drawn once

- `analysis-expansions`: analysis owns many expansions; each expansion retains
  its analysis parent. Analysis teardown retires expansions.
- `site-expansion`: a `For` syntax site owns at most one expansion; the expansion
  retains its site. Site retirement retires the expansion, not the original
  producer. An unexpanded site has no expansion.
- `producer-uses`: the selected producer records dependent expansion uses;
  each expansion retains that producer. Producer retirement invalidates the
  uses. Expansion destruction only detaches this link, never destroys the producer.
- `expansion-declaration`: the expansion owns one fresh checked declaration,
  absent during initial construction; the declaration retains its expansion owner.
  Direct retirement of that declaration retires its expansion as well.
- `expansion-syntax`: the expansion owns cloned syntax nodes; every clone retains
  its expansion owner. Clones retain original source anchors but not checking facts.
- `expansion-scopes`: the expansion owns its checking scopes; every scope retains
  its expansion owner. Analysis ownership and lexical-parent relationships of
  scopes remain the established model, not duplicate new arrows here.

Destruction invalidates IR before retiring declaration identities, marks the
expansion retired before recursive destruction, retires declaration/scopes and
syntax, then detaches producer, site, and analysis through reciprocal operations.
No duplicate reverse arrows are needed to show these maintained back-references.

## Reused model, not new relationships

`Scope` and `Leave` are new `IrKind` values, not new model classes. A leave uses
existing `IrNode.Target` and incoming-transfer relationships. Region children,
operands/users, semantic facts, scope-symbol ownership, lexical parents, and syntax
source/tree relationships remain existing model relationships. Built-in array
iteration uses those structures without a new persistent iterator object.

## Coverage checks

The six edge IDs above correspond exactly to the six edges in the DOT source.
The public expansion-model probe checks reciprocal attachment, refusal, hidden
fresh declarations, independent consumptions, and retirement paths; the scope
probe checks target relationships and execution restrictions. These tests do not
replace visual inspection or prove coverage of every pre-existing book figure.

The retirement marker guards reentry only while the expansion is alive during teardown. It is not a liveness registry or permission to inspect destroyed Lyric objects.
