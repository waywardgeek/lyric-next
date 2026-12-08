# Chapter 22 relationship inventory

`ch22-formatter.dot` introduces exactly one relationship:

- `SemanticFact.Formatter` selects an optional `SemanticSymbol`. The symbol retains the reciprocal `FormatterUses` collection. This is a non-owning semantic dependency: destroying the symbol invalidates its selecting facts; destroying a fact detaches its selection without destroying the symbol. The dotted edge represents that dependency once, not a second reverse relationship.

Historical Edition 1 source evidence: `compiler/Common/SemanticModel.cs` declares both endpoints; `compiler/Semantics/SemanticFact.cs` implements atomic admission and complete detach; `compiler/Semantics/SemanticSymbol.cs` invalidates selecting facts during destruction. Existing analysis, syntax, and ordinary symbol-use relationships are not redrawn here.

`FormattingOptions` is value-like metadata, not another relationship-bearing object. The local field-capture list in lowering is temporary algorithm state, not a persistent model relationship.

The public `formatter_model.py` observer checks both endpoints, refused admissions, and destruction. Rendering and visual inspection are separate checks.
