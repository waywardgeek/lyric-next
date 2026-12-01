# Chapter 17 relationship inventory

These figures add six relationships. Existing Compilation–SourceFile ownership,
Compilation–SemanticAnalysis ownership, and analysis–scope ownership are not drawn
again. SourceFile's repeated appearance connects two views, not duplicate edges.

- `compilation-modules`: Compilation strongly owns many SourceModule objects;
  each module's Parent points back. Module destruction detaches files and importers,
  but does not destroy the independently compilation-owned files.
- `module-sources`: a module weakly groups resident source files; each source's
  Module points back. This is not the import relation.
- `source-imports`: a source weakly links to directly imported modules; each module
  retains Importers. This many-to-many relation is file-local, not transitive.
- `analysis-packages`: SemanticAnalysis strongly owns package identities, which
  point back through Analysis. Reanalysis replaces these identities.
- `package-sources`: a package weakly groups sources; each source's Package points
  back. Removing the analysis clears this membership without deleting the files.
- `package-scope`: a package weakly links to one declaration scope while attached;
  the scope's Package points back. The analysis independently owns that scope.

Every Add/Remove validates endpoints before mutation and updates both directions.
The module grouping survives analysis retirement; package membership does not.
The optional one-slot scope arrow is hollow; the companion, not the arrow alone,
explains absence during construction/destruction. Filled arrowheads mean many.

Source checks: Common/SourceModule.cs, Common/SemanticPackage.cs,
Model/SourceModule.cs, Semantics/SemanticPackage.cs, Source/SourceFile.cs,
Model/Model.cs. Render from the adjacent DOT files with Graphviz; generated SVGs
are the manuscript assets. Chapter-page placement/print validation is still pending.

The existing symbol/declaration relationship changes cardinality, rather than being
introduced again here. See the evolution note in ch04-relationships.md (and the
existing Chapter 10 context view). Non-class symbols remain single-declaration;
ordinary contributed classes retain all reciprocal declaration links.
