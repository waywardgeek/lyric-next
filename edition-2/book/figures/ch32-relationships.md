# Chapter 32 relationship coverage

These views add relationships introduced by Chapter 32; they do not redraw the
existing Analysis/scope ownership or participant binding model.
The C# filenames below identify original Edition 1 implementation evidence,
not a required source-file layout for the Lyric implementation.

- `MultiClassInstantiation.Arguments` owns ordered `MultiClassArgument` objects;
  reverse `MultiClassArgument.Instantiation`. Filled head means many, not stronger
  ownership. Source: Common/MultiClassArguments.cs and Semantics/MultiClassArguments.cs.
- `SemanticType.MultiClassArguments` retains reverse invalidation dependencies;
  each binding stores `Type`. Dotted edge is dependency, not owning containment.
  Type retirement destroys dependent instances; the relation is maintained at
  both ends. Source: the same files and CanonicalTypes.cs.
- Concrete Dict index/owner is a strong HashIndex relationship to actual entries.
- Concrete Dict entries/enumeration is a weak ArrayList relationship to those same
  entries. Each endpoint has the library-maintained reverse parent link.
  Source: stdlib/dict.ly and the two relationship implementations.

Key/value fields use generic ordinary value/handle semantics, not a fabricated
universal ownership edge to K or V classes. Buffer slots are the representation
of the drawn memberships, not additional strong entry owners. Figure inspection
and compiler lifecycle behavior are separate evidence; this inventory is not a
retroactive full-book coverage certification.
