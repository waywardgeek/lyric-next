# Chapter 31 — canonical primitive member scopes

## New relationship

- **type-member-scope**: `SemanticType.MemberScope` → `SemanticScope`; strong ownership, one optional slot. Reverse: `SemanticScope.TypeOwner`.
- Historical Edition 1 source map (not Lyric file-layout requirements):
- Shared declarations: `compiler/Common/SemanticTypes.cs` and `compiler/Common/SemanticModel.cs`.
- Type-side add/remove and destruction: `compiler/Semantics/CanonicalTypes.cs`.
- Scope constructor and destruction: `compiler/Semantics/SemanticModel.cs`.

In the original C# implementation, the constructor takes the owning type, registers with analysis, then attaches to the type; failure destroys the partially constructed scope. That failure-unwind mechanism is historical, not a requirement to introduce fallible Lyric constructors. Add/remove maintain both ends. Type destruction destroys the scope; scope destruction clears its type backlink and analysis membership. Analysis also strongly owns the scope. Its existing relationship is drawn in Chapter 4 and is not repeated here; neither is scope ownership of symbols. This is not an ownership tree.

The figure draws the new edge once; the reverse reference is documented rather than drawn as a duplicate edge. The heavy solid line denotes strong ownership; the open head denotes one optional slot. See Chapter 0 for the full notation.

## Reproduction and evidence

From the repository root:

```sh
dot -Tsvg edition-2/book/figures/ch31-capabilities.dot -o edition-2/book/figures/ch31-capabilities.svg
```

This scoped inventory covers the new Chapter 31 relationship. It does not modify historical chapter extraction snapshots or claim a new whole-model lifecycle fingerprint audit. The constructor/add/remove/destruction paths were inspected in the original Edition 1 source; its focused capability execution tests were not dedicated destruction-order or leak tests. This adaptation has not rerun those tests or rendered a new figure.
