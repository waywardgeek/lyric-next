# Chapter 4 relationships and stored facts

This is the fresh Edition 2 model, not the historical C# arena model. Solid
`owns` edges cascade ordinary destruction; dotted counted edges retain a value
class; dashed edges are nonowning navigation or permanent handles. Labels, not
color, carry the meaning. Maintained relationships supply structural backlinks.

- `CanonicalTypes` is created once in `main` and survives for the process. Its
  `types` HashIndex refers to create-only `SemanticType` identities. Lookup of the
  complete key precedes construction, so no duplicate permanent candidate leaks.
  Its `compilations` relationship owns ordinary `Compilation` objects; each
  compilation reaches the table through `types`.
- `Compilation.analysis` owns `SemanticAnalysis`, with reverse `compilation`.
  Analysis owns scopes through `scopes` / `analysis`; `global_scope` / `global_of`
  is a separate nonowning role selecting the global scope.
- `SemanticScope.nested` / `lexical_parent` is nonowning navigation.
  Each scope owns its symbols through `HashIndex<..., Sym>` (`symbols` / `scope`).
  A symbol stores its permanent name and permanent canonical type handle.
- A function symbol additionally owns its parameter scope through `function_scope`
  / `function`. The analysis and function refer to the same scope. Generated
  destruction removes both memberships; it does not destroy the scope twice.
- `SemanticSymbol.parameters` / `parameter_function` is an ordered nonowning view of the
  parameter symbols owned by that scope. The name index and call order refer to
  the same objects, not copies of parameter records.
- `SemanticSymbol.declaration` / `SyntaxNode.declaration` is a counted `refs`
  membership: it retains the syntax node once. The structural reverse link does
  not retain the symbol. Source root and tree-child retention remain Chapter 3's
  responsibility; syntax spans do not retain source bytes.
- `SyntaxNode.fact` directly retains a counted `SemanticFact`. Facts hold a
  permanent type, value category, and value-only signed-magnitude constant. They
  have no symbol or syntax handle and no analysis-owned registry.
- An ordinary `IdentifierBinding` has two owning parents: `SyntaxNode.binding`
  / `identifier`, and `SemanticSymbol.uses` / `symbol`. Destroy either prerequisite
  and generated cleanup destroys the binding and detaches the survivor. Its
  constructor borrows the counted identifier explicitly; a binding does not
  prolong the symbol's lifetime.
- The analysis holds one located diagnostic value and a nonowning
  `diagnostic_source` / `diagnostic_analyses` source relationship. Diagnostics do
  not own sources. The current command driver checks one source file.

## Temporary algorithm state, not temporary object graphs

The bootstrap lacks dynamic extensions, so syntax nodes carry resident scratch
fields `semantic_phase`, `semantic_hint`, and `semantic_expected`. Hints and
expected types are permanent handles. The expression entry captures its result,
clears scratch across its subtree, then returns it, including on failure. Accepted
facts remain separate from this scratch.

Local and parameter symbols carry definite/possible assignment flags. Only Local
symbols need branch frames: parameters are immutable and assigned on entry. The
branch walk stops before the global scope and stores an array
of plain `AssignmentFrame` values on each participating local. A frame contains only four booleans: incoming
and then-arm definite/possible state. Begin pushes incoming state; Else saves then
and restores incoming; Finish merges only continuing arms and pops. Both continuing
arms use AND for definite and OR for possible; one continuing arm supplies its own
state. Errors restore incoming state and pop before propagating.

These operations enumerate the current scope and lexical ancestors through the
owning HashIndex. They change payload only, not membership or keys. Branch-local
symbols are outside that outer chain. Nested branches use nested value frames;
there are no copied sets, membership objects, retained work entries, or symbol maps.
