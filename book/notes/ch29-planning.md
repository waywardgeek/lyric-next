# Chapter 29 planning — generic classes and structs

Historical planning record; implementation is now in progress. See
`ch29-development.md` for current changes and verification. No student trial has
started. Bill agreed to
introduce generic classes and structs after closing Chapter 28, separately from generic
relationships and collection algorithms.

## Bounded increment

Build generic classes and structs on the existing specialization machinery:
declarations, canonical specialization identity, fields, construction, methods,
existing inference rules, and cleanup. Agree on exact acceptance cases after
inspecting the current syntax and specification. Dict, HashList, nested type
declarations, new inference rules, and new capability machinery are not implicit
prerequisites for chapter completion.

Useful small examples must demonstrate class shared-handle identity and
reference-counted destruction, and struct aggregate storage, borrowing, explicit
copying, and ownership transfer—not merely print substituted types. Repeated identical type arguments should
select one concrete specialization; different arguments must remain distinct.
Existing static lifetime and ownership rules continue to apply.

## Inspected starting points

- `compiler/Common/GenericSpecialization.cs` declares the existing specialization
  identity and its relationships to the analysis, template symbol, cloned syntax,
  concrete declaration, bindings, and type dependencies. Reuse these authoritative
  relationships rather than adding a class-only specialization cache.
- `compiler/Semantics/GenericSpecialization.cs` currently admits Function and Enum
  template kinds. Its lifecycle publishes the concrete declaration and destroys
  the concrete declaration before owned cloned syntax and bindings. Extending the
  admitted kinds alone is not an implementation of generic classes.
- `compiler/Semantics/Check.cs` type application currently specializes enums
  (apart from the native-pointer form). Class admission merges class contributions
  and validates their declared ownership policy before attaching a contribution.
  Generic class admission must preserve that consistency.
- `docs/lyric-cheat-sheet.md` explicitly says generic functions and enums are
  supported, while generic classes and structs are not. An earlier conversational
  claim that generic structs were already supported was incorrect.

Before editing, trace class field/layout readiness, constructor and method lookup,
method type-parameter scope, recursive specialization, and multi-declaration class
contributions. Determine which paths already generalize and which require new
contracts. These are investigation questions, not approved additional features.

## Later relationship work

HashList will be a generic multi-class relationship: a parent Swiss hash table
indexes actual children by a selected child field. Keys are unique per parent.
The ordered variant preserves insertion/list order with explicit repositioning;
it is not sorted by key. The unordered variant promises no iteration order.
Bill agreed to defer the remaining relationship details until that chapter.

Read-only Rune references are `builtin/hashed.rn`, `hashedclass.rn`, `dict.rn`,
and `doublylinked.rn`. The inspected hash templates use bucket chains, not Swiss
tables. Borrow their explicit parent/child, key-update, and lifetime contracts,
not their storage algorithm, transformer machinery, or manual ref/unref code.
Ordered indexing must maintain hash membership and ordering together; rehashing
must not change child identity or list order. Detailed capability, mutation,
iteration, and ownership policies still require design with Bill.

Keep hash foundations ahead of dependent Sym/Dict work without a circular
prerequisite. The current decision fixes generic classes and structs first, not every later
library chapter's exact order.

## Additional source inspection

`Check.cs` admits ordinary structs as single declarations, but merges ordinary
class contributions into one symbol. It checks ownership-policy agreement before
attaching another contribution. Generic class specialization must preserve that
agreement and complete contribution identity; file order must not select semantics.
The present `GenericSpecialization` constructor clones a declaration and optional
implementation, so multiple class contributions are a concrete seam to investigate,
not justification for a separate class-specialization cache.

`InstantiateEnum` provides a reusable ordering pattern: find the canonical instance,
bind arguments, publish the concrete declaration and nominal type identity, then
resolve members. Publishing identity before member resolution lets recursive uses
reuse the same specialization. Classes and structs must retain their distinct
recursive-layout rules; this inspection does not establish that enum field resolution
can simply be reused unchanged.

These were the initial planning findings, not evidence of completed support.
The development record tracks the subsequent implementation and checks.

## Agreed contribution headers

Generic class contributions repeat identical type-parameter names and order. No positional renaming or mixing generic and nongeneric headers. Check agreement before attaching contributions to the one class identity. This keeps bindings explicit and follows the existing separate callable-header discipline. Teach this beside merged generic-class construction in Chapter 29.
