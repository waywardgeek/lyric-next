# Chapter 18 — Globals, Default Values, and Program Lifetime

## Status and purpose

Bill chose this as a standalone chapter immediately after Chapter 17's modules
and packages. These notes record agreed contracts and construction intentions,
not implemented globals, a completed chapter, or verified behavior. Chapter 17
must not depend on this increment. Later roadmap numbering remains provisional.

The chapter asks when allocated storage contains a valid language value and who
controls application initialization and teardown. Globals fit naturally after
modules, but their storage, ownership and cross-call effects deserve a separate
working increment and explanation. Removing initializer expressions removes
hidden startup execution; it does not remove lifetime-analysis work.

## Adopted contracts

Globals have no initializer expressions. They require a valid default initial
value; object globals must be nullable and start null. Startup should require only
zero initialization of global storage, not execution of arbitrary user code.
All admitted defaults have an all-zero representation, including Boolean false,
nullable null and empty array descriptors. Named tagged enums are defaultable only
when tag zero names a valid variant whose payload is recursively zero-defaultable.
Anonymous unions and nonnullable object references have no default value, and thus
cannot themselves be global types. Anonymous-union canonical identity remains an
unordered set; no deterministic tag sorting is needed for default initialization.
Tuples require defaultable components. Struct default admission remains to be
settled against construction requirements; zeroed bytes must not bypass them.

Arrays have an empty default even when their element type is non-defaultable, so
an array of anonymous unions or nonnullable objects may be a global. Reserve only
allocates capacity; it does not create live elements. To grow an array of
non-defaultable elements, the user must push explicitly initialized values rather
than request default growth through resize. Shrinking remains valid. Newly exposed
defaultable elements must be zero-initialized, including reused storage: fresh
calloc storage can avoid redundant writes, but old contents must not reappear.
Physically zeroed nonnullable slots are not valid initialized Lyric values and
must not be observable before explicit initialization. These rules do not make
unassigned locals or unfinished constructor fields readable.

Users perform application initialization through explicit calls in their desired
order. Global assignment during execution remains supported for admitted global
types; it is global declaration with a non-defaultable type that is prohibited.

Generate class-backing-storage initialization and graceful storage teardown as
needed. Do not automatically destroy remaining objects or release global values
at process exit. Users may explicitly destroy an application root to obtain
cascade destruction and finalizer effects. The current compiler root is named
Compilation. Backing-storage disposal is not logical object destruction and must
not invoke user finalizers. Normal local cleanup and normal copy/drop on assignment
remain required; a global's exemption from exit cleanup is not an exemption from
ownership or lifetime safety during execution.

Implementation must cover parser/PEG, shared global declaration identities,
checking/default admission, named IR storage, code emission, and cross-call
lifetime/effect analysis. In particular, helpers replacing global arrays or
invalidating objects reached through globals must not leave accepted stale borrows.
No implementation or grading success is claimed by these decisions.

## Important distinctions and reasons

- Default initialization is not definite assignment. Physically cleared locals
  and unfinished constructor fields are not thereby readable.
- A struct field's explicit construction-default expression is not a type's
  all-zero default. Existing defaults can execute expressions during explicit
  construction. Do not invoke them at startup or silently change constructor
  requirements to admit a global.
- All-zero defaults deliberately constrain representation. Fresh calloc storage
  may already contain valid default elements, but reserve does not publish them
  and no operating-system allocation or performance behavior is guaranteed.
- Anonymous union identity already canonicalizes flattened, deduplicated sets.
  The current layout retains first canonical construction order; rejecting default
  construction means no sorting or stable tag order is needed for this chapter.
  Explicitly initialized unions remain supported. Do not ban a union merely
  because it appears in an inactive variant of a defaultable named enum.
- Global holders are long-lived, not lifetime-safety exemptions. Replacing an
  owned global value must perform normal copy/move/drop behavior even though
  process exit does not release it. No automatic exit finalizer sweep is added.
- Explicit root destruction provides application-selected cleanup and ordering.
  Remaining counted objects held by globals can survive to process termination.
  Backing-storage teardown must not masquerade as object destruction or invoke
  user finalizers. External-resource cleanup remains the application's duty.

## Starting evidence and implementation work

Inspection during planning found SyntaxKind.Global already parsed, with an
initializer required, but semantic global support is absent (Bill observed
LYC306 Unsupported semantic construct: Global). The current defaultability query
rejects named enums and anonymous unions alike. Enabling selected named-enum
zero defaults is therefore an actual contract change, not existing behavior.
The current emitted main calls the Lyric entry point and returns; no implicit
object destruction sweep was observed. Reinspect these paths after Chapter 17,
rather than assuming today's file offsets or implementation are unchanged.

Use Chapter 17's declaration identities, module availability and package privacy
for globals; do not invent a parallel global registry or resolve names in the
backend. Common owns shared declarations and relationships. Implement named
storage and its operations through the existing semantic/IR architecture.
Account for aliases and transitive helper effects in lifetime analysis, including
replacement of global arrays and destruction of objects reachable from globals.
Runtime initialization and teardown must cover both supported storage layouts.

## Bounded demonstration and independent graders

Build a small multi-module program with zero-default globals, explicit application
initialization, an application root, helper-driven mutations and arrays. Show both
explicit root destruction and deliberate process exit without finalizing remaining
objects. Keep this a compiler/language demonstration, not a generic startup framework.

Develop independent public graders alongside the implementation. Cover:

- Scalar false/zero, nullable null, empty arrays, recursive tuple defaults, and
  named-enum tag-zero payloads, including inactive non-defaultable variants.
- Rejection of initializer expressions and non-defaultable global types, including
  anonymous unions and nonnullable object references through aggregate wrappers.
- Empty global arrays of non-defaultable elements; reserve, push and shrink;
  specified rejection of default growth before any invalid elements are published.
- Fresh default growth and shrink/regrowth without stale values. Preserve the
  established resize(0) versus truncate(0) distinction.
- Global declaration uniqueness, cross-module access, package privacy and shared
  identity using Chapter 17 rules.
- Normal copying, replacement and release during execution; explicit destruction
  and finalizer effects; absence of an exit-time global/object finalization sweep.
- Helper-driven invalidation of global storage or referenced objects, including
  aliases and backedges. Unsafe lifetime negatives are compile-only checks, not
  permission to execute invalid accesses.
- Both AoS and SoA, applicable runtime-debug modes and cumulative retained checks.

These are planned checks, not receipts. Coordinate intentional defaultability
changes with existing graders and teaching; do not weaken an old rejection merely
to make a new implementation pass. Follow the normal chapter development,
review, reconstruction and human-acceptance process when this increment begins.

## Questions to settle during construction

- Exact typed global declaration syntax and whether immutable globals have a useful
  supported form without initializer expressions. Do not silently invent delayed
  assignment privileges.
- Struct default admission: preserve explicit construction and invariants unless
  a separate, agreed zero-default rule is demonstrated.
- The exact generated backing-storage startup/teardown contract, including the
  treatment of allocations owned by still-live values. Freeing class backing alone
  is not proof every allocation has been reclaimed; process exit is not a leak audit.
- Precise diagnostics and observation interfaces for the independent graders.

No executable global initializer expressions, arbitrary module initialization
order, anonymous-union sorting, dynamic interfaces, or dynamic class extensions
are part of this increment.
