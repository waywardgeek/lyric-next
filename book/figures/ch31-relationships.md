# Chapter 31 — canonical primitive member scopes

## New relationship

- **type-member-scope**: `SemanticType.MemberScope` → `SemanticScope`; strong ownership, one optional slot. Reverse: `SemanticScope.TypeOwner`.
- Shared declarations: `compiler/Common/SemanticTypes.cs` and `compiler/Common/SemanticModel.cs`.
- Type-side add/remove and destruction: `compiler/Semantics/CanonicalTypes.cs`.
- Scope constructor and destruction: `compiler/Semantics/SemanticModel.cs`.

The constructor takes the owning type, registers with analysis, then attaches to the type. Failure destroys the partially constructed scope. Add/remove maintain both ends. Type destruction destroys the scope; scope destruction clears its type backlink and analysis membership. Analysis also strongly owns the scope. Its existing relationship is drawn in Chapter 4 and is not repeated here; neither is scope ownership of symbols. This is not an ownership tree.

The figure draws the new edge once; the reverse reference is documented rather than drawn as a duplicate edge. The heavy solid line denotes strong ownership; the open head denotes one optional slot. See Chapter 0 for the full notation.

## Reproduction and evidence

From the repository root:

```sh
dot -Tsvg book/figures/ch31-capabilities.dot -o book/figures/ch31-capabilities.svg
```

This scoped inventory covers the new Chapter 31 relationship. It does not modify historical chapter extraction snapshots or claim a new whole-model lifecycle fingerprint audit. The constructor/add/remove/destruction paths were inspected in current source; focused capability execution tests are not dedicated destruction-order or leak tests.
