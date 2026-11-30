# Chapter 17 — Modules and Packages: One Vocabulary, Separate Implementations

## Status and purpose

Bill approved this as the next chapter after accepting and committing Chapter 16.
These are adopted design decisions and construction intentions, not claims of
implemented multi-file support. This note preserves reasons and open questions;
the roadmap supplies ordering, the language specification will carry contracts,
and the chapter will teach the implementation we actually demonstrate.
No compiler work, grader campaign, review, reconstruction, or commit is performed
by creating this note. Preserve the completed Chapter 16 trial and its evidence.

The useful increment is organizing one program across modules while preserving
one authoritative shared vocabulary. Complete and demonstrate this organization
before beginning the self-hosted Lyric compiler reconstruction; do not flatten
that compiler or substitute naming conventions to bypass missing language support.

## Modules, packages, and visibility

- A module is a directory-based source organization/import unit, not necessarily
  a separately compiled binary. Import modules, not packages.
- A package is a logical name and access boundary. It can span modules; a module
  can contain files belonging to several packages. Moving a file does not silently
  change the package identity of its declarations.
- Use one file-wide header, for example `package lyric`, before imports and
  declarations; comments may precede it. No nested package blocks, reopening blocks,
  or mid-file package switching. Omission means package `main`.
- Dotted names such as `lyric.syntax` identify distinct packages. They do not grant
  parent/child private access.
- Package membership grants access permission; importing the declaring module
  makes a declaration available. Private declarations are accessible across modules
  of the same package only with the necessary import. Imports by other packages
  do not reveal private declarations. Private does NOT mean module-only or
  accessible automatically from every contribution to the same class.
- Allow circular declaration imports rather than making acyclicity a language rule.
  Collecting declarations before checking bodies is a candidate implementation,
  not a specification requirement. Initialization dependencies are a separate
  problem: allowing import cycles must not permit uninitialized reads.

## The shared-module hub and functional spokes

The hub is a set of shared modules, not necessarily one directory named Common.
Common declares the shared data vocabulary; Logging, Utility and other cohesive
shared facilities can have their own modules, public contracts and private
implementation. Business-logic modules form the spokes and depend on this shared
foundation rather than on one another's implementation details. Common is an
architectural convention, not a special package name or compiler privilege.
Common may hold declarations from multiple packages. Importing Common does not
expose private contributions declared in other modules.

Bill explained that the coding skill's original single-Common description was
written for Go. To accommodate Go's package/import-cycle restrictions, he puts
shared facilities together in the Common package. Its resulting bulk is legitimate
shared utility code, not business logic misplaced from the spokes. That is a
language-specific accommodation, not a requirement of hub-and-spoke architecture.
Lyric should preserve the architectural intent without inheriting that workaround.
This note does not change the installed coding skill or authorize reorganizing the
existing C# compiler.

A practical legal-cycle example is Common and Logging: Common declarations may
need a logging type, while Logging needs workspace data declared in Common, such
as the authoritative workspace directory. Allowing those declaration dependencies
preserves their separation without duplicating workspace state, adding callback
plumbing solely to evade an import cycle, or merging all logging machinery into
Common. Importing Logging makes declarations available; actual state and services
are still reached through real object relationships, not invented globals.
Distinguish this from a call through a Common-declared operation whose body lives
in Logging: that direct call alone does not require a reverse import. Neither case
justifies uninitialized reads; declaration cycles and initialization cycles remain
separate questions.

Do not put every program data structure in Common. Module-internal classes,
relationships, state and helper methods belong in their functional modules.
A relationship used across modules belongs in Common by convention; a relationship
between module-internal classes need not. Every fact still has one authoritative
home, and all relationships still require complete two-way maintenance and lifetime
management. Privacy is not an exemption from initialization or destruction.

Class declarations naming the same class in the same package contribute to one
actual type. No `partial` keyword: distributed definitions are normal practice,
not an exceptional opt-in. The compiler must distinguish legitimate contributions
from conflicting or duplicate members; there is no last-declaration-wins behavior.
Shared public parts can live in Common and private implementation parts elsewhere.
The compiler sees the full object for layout, initialization and destruction even
when individual source modules cannot access every member. Import/identity rules
must prevent silently attaching an unrelated same-spelled class; resolve the exact
binding procedure during construction rather than inventing name-based merging.

## Separate declarations and implementations

A function/method header ending in `;` declares an operation implemented elsewhere.
No `partial`, `extern`, wrapper or callback is needed merely to connect it to a body.
A header with `{}` instead is an actual empty implementation.

- The declaration owns visibility and the callable contract.
- The definition is in the same package, with the declaration accessible through
  imports, and supplies the body for that same operation.
- Parameter names MUST match, as must parameter count, canonical types, modes,
  generic contract, receiver and result. Bill's reason: renamed parameters across
  repeated headers usually represent bit-rot; the compiler should catch it.
- Require exactly one body in the assembled program for each ordinary required
  operation, including unused declarations. Missing and duplicate bodies are errors.
- Private helpers can be defined directly with bodies, without separate headers.
- A bodyless declaration is not permission for an unknown foreign implementation.
  FFI would need a separate explicit contract.

Compatibility change: the earlier separate-method implementation deliberately
allowed renamed implementation parameters and retained a positive fixture for it.
Today’s decision supersedes that rule. Inspect the actual checker and fixtures;
update specification, teaching, checker and retained tests together. Convert the
old renamed-parameter positive into targeted rejection coverage; do not quietly
remove or weaken a regression. Existing single-file separate-method support is
not evidence of complete module/package support.

## Direct calls versus runtime callbacks

A call through a declaration in Common need not import the module containing its
body. One known implementation is a direct call, not dynamic dispatch and not a
reverse source dependency. Whole-program assembly must nevertheless include it.

Runtime-selected callbacks are different. A Go-like dynamic interface could let
Common declare a contract, a functional module provide a concrete implementation,
and orchestration supply the participating object. This capability is separate
from compile-time multi-class generics and graph-library mappings. Earn it through
an actual runtime callback requirement, with ownership/lifetime and indirect-call
effects defined; do not add it solely to join declarations and bodies.

## Demonstration and grader intentions

Build a small multi-file program with Common and Logging as shared hub modules,
two business-logic spokes and a driver. Use Common/Logging for the legal declaration
import cycle, with workspace state authoritative in one place.
Show shared types and operations, a private helper, a private class contribution,
and permitted same-package imported access. Reject cross-package private access,
missing imports, mismatched parameter names/signatures, conflicting contributions,
and missing/duplicate implementations. Include a legal declaration-import cycle.
These are planned tests, not existing passing graders or settled CLI commands.
Use independent public graders and retain prior behavior except for explicitly
agreed contract changes. Explain the source organization before implementation.

## Boundaries and open decisions

Keep globals and dynamic interfaces out unless the demonstration needs them.
If globals are included, declaration versus storage ownership and initialization
order require explicit decisions, not extrapolation from function syntax.

Still to settle against actual source and bounded examples:
- Import spelling, path roots, module discovery, nested directories, aliases and
  whether/how availability is re-exported; do not invent transitive access.
- CLI/build entry points and how the complete program's modules are selected.
- Binding class contributions and separate bodies without duplicate identities;
  conflicts, source-order independence, and private member name collisions.
- Initialization-cycle handling if any executable initialization is in scope.
- Package-header parsing and reconciliation with the current specification.

Do not silently rewrite the existing C# Common/partial architecture in response
to these Lyric design decisions. The language increment and the existing compiler's
implementation architecture are distinct scopes.

## Why this precedes graph mapping

Data structures are the vocabulary. Existing multi-class generics contribute
relationship storage and maintenance operations; current impl bindings are
bodyless. Relation statements should expose that earned machinery. A reusable
graph library instead needs mappings from its Graph/Vertex/Edge roles and operations
to application classes and chosen relationships. Start from that mapping problem,
not a demand to reuse the existing multi-class mechanism. Reuse may be complete,
partial or absent. Per-method/function mapping comes before optional whole-relation
shorthand. A read-only directed cycle detector is a useful first consumer, not an
excuse to build another concrete graph and claim generic reuse.

The historical background design discusses both per-member adapters and relation
bindings, but mixes superseded proposals and earlier implementation claims. Treat
it as design evidence, not current compiler support. Modules let the application,
algorithm library and mapping be demonstrated separately rather than in one file.
