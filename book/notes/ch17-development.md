# Chapter 17 — Modules and Packages: One Vocabulary, Separate Implementations

## Status and purpose

Bill approved this as the next chapter after accepting and committing Chapter 16.
This note began as adopted design decisions and construction intentions. It now
also records the personally developed reference increment and bounded verification
below: module discovery, package/member access, ordinary class contributions,
ordinary separate bodies, explicit entry selection, and native compilation.
Chapter 17 is not complete. Generic separate top-level bodies and consistent
counted contributions are implemented. Focused Debug/Release verification job1655
completed exit0. The third cumulative campaign, job1488, completed exit0 before
those two increments. Qualified enum tests and patterns now share package-access
resolution, with 123 focused scenarios and two C executions passing; the retained
Debug enum suite also passed. Fourth cumulative campaign job1706 finished with terminal exit 0, including
these increments. The compiler/grader freeze is lifted; no jobs remain live. The remaining access audit and finished
teaching are open.
No Chapter 17 review, reconstruction, installation, or commit has been performed.
Preserve the completed Chapter 16 trial and its evidence. The roadmap supplies
ordering, the language specification carries contracts, and the chapter will teach
what the implementation and independent graders actually demonstrate.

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
actual type. No `partial` or `extend` keyword and no privileged introducing part.
Whole-program collection establishes one identity by package identity and class
name before resolving members and bodies. First encounter may allocate the model
object, but must not decide semantics, visibility or conflict acceptance. Common
is the primary declaration by architectural convention, not language authority.
A class of the same name in a different package remains a distinct type.

Duplicate fields and conflicting members, including private members, are errors;
there is no first- or last-declaration-wins behavior. All contributing files must
explicitly import modules whose declarations they use. Contribution alone does
not expose members from unimported modules. Shared public parts can live in common
and private implementation parts elsewhere. The compiler sees the complete object
for layout, initialization and destruction even when a source file cannot access
every member. Bill clarified that contributors are files/modules within the same
package, not other packages extending the class. The accepted tradeoff is that a
misspelled class name can introduce a different class; there is no special extension
target check. Do not introduce explicit extension syntax merely to catch that case.
These static parts are distinct from the later dynamic-class-extensions feature.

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

Globals, default values, and program lifetime are assigned to the separate
Chapter 18 increment, not Chapter 17. See [Chapter 18 development
notes](ch18-development.md). Dynamic interfaces also remain outside this increment.
Chapter 17 demonstrates module organization using explicit driver construction
and cleanup, without requiring globals or a new startup system.

### Program discovery: adopted follow-up decision

Start from all immediate `.ly` files in the top-level module directory and follow
imports to discover other module directories and their `.ly` files. The import
closure selects the program; a separate explicit list of implementation modules
is not required. Declaration availability remains distinct from inclusion in the
program. Each module includes immediate `.ly` files, not an automatic recursive
subdirectory scan; subdirectories are separate modules selected by imports.

### Imports, qualification and aliases

Use quoted imports such as `import "common"`, resolved relative to the selected
program root, not the importing file or shell working directory. Prefer lowercase
module directories (`common`, `logging`, `parser`, `checker`); this is a convention,
not a mandatory lowercase-name rule or an inherited C# capitalization requirement.

Imports are file-local: every source file that needs common writes its own import.
Declarations in the same module are available subject to package privacy. Imports
do not transitively expose another module's imports; no re-export mechanism is
included. Import discovery loads program modules, but loading alone does not grant
source visibility. Declaration cycles remain legal.

Identifiers from other packages require package qualification. Bill approved
explicit file-local package aliases rather than implicit shortest unique prefixes.
Aliases shorten names; they do not import modules or grant access. This matters
because packages and modules have a many-to-many relationship. Agreed spelling:

```lyric
alias logical as l
alias physical as p
```

Then `l.Net` and `p.Net` refer to qualified package declarations, subject to the
file's imports and visibility. Do not infer aliases from unique prefixes. The
alias syntax is `alias package.name as shortName`, with an identifier rather than
a quoted string for the alias. An import such as `import "common" as co` is not
this mechanism: a module can contain multiple packages. Qualifier-collision
diagnostics remain to be finalized; prefer rejecting ambiguity rather than
resolving it by precedence guesses.

### Canonical compiler executable

Provide one canonical executable named `lyric`, callable without Python or Bash.
`lyric file.ly` retains single-file input behavior and must not sweep up neighboring
scratch files. `lyric directory` selects that directory as the top-level module
and compiles its import closure. Keep the existing wrappers temporarily compatible
while teaching and graders move to the canonical entry point.

For the C# bootstrap, a .NET apphost can enter the compiler directly. A
framework-dependent executable still needs .NET; self-contained packaging is a
separate choice, and emitted-C compilation still requires the C toolchain. Invoke
the toolchain directly, without a shell-script dependency. Building this executable
does not authorize installation on Bill's PATH. Bill settled default behavior:
compile to an executable without running it; the user runs the executable separately.
A combined run feature is not required by this chapter. Exact output naming and
output-option spelling should be checked against existing CLI behavior before
publication.

### Remaining construction decisions

The architecture, alias syntax and compile-only default are settled. Finalize
output naming/options, qualifier-collision diagnostics and the project-root rule
for imports in single-file mode. Recommended single-file
root is the input file's containing directory; imports may add explicit modules,
but sibling files are not implicitly included merely by selecting that file.
Inspect existing package/name grammar and reconcile obsolete specification text
with these decisions. Identity linking, cycle collection, source-order-independent
conflict detection and preservation of complete object lifecycle are implementation
obligations, not unanswered requests for Bill to design the symbol table.

Do not silently rewrite the existing C# Common/partial architecture in response
to these Lyric design decisions. The language increment and the existing compiler's
implementation architecture are distinct scopes.

## Why this precedes graph mapping

Reusable graph-library mapping is now planned after the self-hosting crossover,
immediately before the final dynamic-class-extensions chapter. Modules and relation
declarations remain earlier foundations; the general graph mapping mechanism is
not currently needed by the compiler and must not delay self-hosting. The design
direction below is retained for that later work, not a Chapter 17 obligation.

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

## Development evidence — diagnostic provenance prerequisite

The existing Compilation already owns multiple SourceFile objects, but Diagnostic
previously retained only code/message/position and the JSON driver supplied the
entry source's path. Added a required immutable SourcePath value, supplied at all
nine reader/lexer/parser/semantic creation sites; JSON reporting uses that value.
Diagnostics remain value-like and do not retain an owning SourceFile relationship.
Existing text formatting is unchanged at this prerequisite boundary; multi-file
text presentation still needs implementation.

The independent Python `ch17-diagnostics` grader builds a candidate-source observer,
checks one valid source and two malformed sources in one compilation, and reads
both diagnostics after compilation destruction. The initial observer incorrectly
assumed AddSource(path, bytes)/Validate conveniences; those did not exist. Corrected
to the actual SourceFile constructor and Scan(null). The corrected unchanged
baseline failed only on the absent SourcePath contract. The production edit first
used an out-of-scope `file` receiver in the parser's local helper; replacing it with
the containing SourceFile's Path fixed the build. Final observer passed, and the
normal Debug build completed with zero warnings/errors. Reader regression: 82
passed, zero failed. All 71 syntax-tree cases also passed; the serial regression
job completed with exit code 0. These are focused Debug prerequisite checks, not
full cumulative or Release verification.
No module discovery, package checking, apphost deployment or chapter completion is
claimed by this prerequisite.

### File syntax prerequisite (2026-11-30)

Implemented an optional single leading `package lyric.compiler` header,
`import "common"`, and `alias lyric.logical as l` in the handwritten parser
and PEG. Package/alias words are contextual declaration-boundary words.
Package components remain individual syntax children; an alias has target
components followed by its local name. Imports hold one string child, not a
synthetic identifier. Late/repeated package headers and legacy named imports
are rejected. This does not yet implement discovery, package identity,
privacy, aliases in lookup, class contributions, or callable linking.

Migrated Chapter 3's positive named-import fixture and import tree to the
agreed quoted-path syntax. Added retained `graders/ch17/syntax.json` (20
cases), and exact package/alias trees in the existing independent tree grader.
The Chapter 17 grader README records commands and evidence limits.

Observed checks: Debug build zero warnings/errors; job 700 terminal exit 0
with 20/20 new recognition, 161/161 existing recognition and then-current
71/71 trees. PEG job 702 terminal exit 0: 20/20 new, 50/50 baseline,
161/161 Chapter 3 fixtures. Final tree job 705 terminal exit 0: 73/73
including new package/alias tree assertions; `git diff --check` clean.
No Release or cumulative semantic/backend campaign for this syntax slice.

Failures retained: migration script changed parser/PEG before stopping on an
incorrect assumption that the import occupied an entire JSON fixture source.
Continued from actual decoded fixture rather than replaying partial edits.
Initial parser patch used invented `position`/`Need` helpers and removed impl/
relation dispatch in an overbroad replacement range; build caught both.
Restored both branches and used actual `Take`/`Expect` helpers. A subsequent
incorrect replacement of existing `SkipSeparators` calls also failed build
and was reversed before successful checks. Invoking recognition with
`--help` attempted that literal candidate command; no grader ran. The new
alias tree initially expected `packagealias`, but actual established
serialization is kebab-case `package-alias`; corrected expected spelling,
then reran. Recognition and exact tree structure are independent obligations.

### Module relationship prerequisite — implemented, discovery still pending

`Compilation` remains the sole strong source owner and now also owns `SourceModule`
objects. A module has immutable directory-path data and reciprocal non-owning source
and importing-file memberships. Each source has a module back-reference and explicit
imports. Relationship operations validate same-compilation/live membership before
mutating either endpoint; successful changes invalidate semantic analysis. Module
destruction detaches files without destroying them. Source destruction removes its
imports/module membership before compilation ownership; compilation destroys analysis,
sources and modules. Direct premature source/module removal is refused.

The first build failed because the new implementation accessed private `Analysis`;
source search found the existing `Compilation.ClearAnalysis()` operation. Using it
fixed the access error without widening fields or inventing another invalidation API.
Debug build job731 passed with zero warnings/errors. Independent Python model grader
job733, then readability-adjusted rerun738, passed 33 endpoint observations and six
specified refusals. Job735 passed existing diagnostic provenance and 73/73 syntax
trees. Whitespace check passed with738. No Release/full cumulative/discovery/privacy
claims; no reviewer, student, commit or installation. Public grader and invocation
are in `graders/ch17/module_model.py` and its README.

Lesson: directory grouping is not a second source manager or lifetime owner.
Availability belongs to file-local import relationships, independently of transitive
loading; package identity and permissions remain the next semantic work.

### Program discovery model increment

Added `Compilation.LoadProgram` (Common declaration; Source/ProgramLoading.cs
implementation). Requires an empty live compilation. Directory inputs load only
immediate .ly files, ordinally ordered; single-file input loads only that file.
Imports resolve from the selected root directory (file parent for file input).
A temporary normalized-directory map/queue terminates cycles and duplicate imports;
authoritative objects and reciprocal membership remain in the existing model.
Parsing precedes import traversal. Parse diagnostics survive teardown; parse and
I/O failures roll back partial sources/modules, preserving the live compilation.
Normalization is lexical, not a verified symlink-equivalence policy.

Debug build job770 passed with zero warnings/errors. Independent Python discovery
probe job775 passed four exact graph/failure scenarios: cyclic root-relative
closure with ignored nested directory, single-file isolation, imported parse
failure provenance/rollback, missing-directory rollback. The observer merely
serializes real collections; Python owns expectations. No driver integration or
package-aware checking is claimed yet. Compilation.Check still constructs one
global scope. No Release/cumulative suite, student, review, commit or install here.

Correction: initial chat inferred that the lexer stores decoded literal bytes
before inspecting the helper. Inspection subsequently confirmed SourceFile's
Model LiteralBytes uses the decoded token value; the loader reuses that operation.
Lesson: discovery establishes program membership, not visibility. Direct import
relationships must constrain subsequent package-aware lookup independently.

### Semantic package lifecycle prerequisite

Added `SemanticPackage` in Common with implementations in Semantics. Analysis owns
package identities; each package has an immutable dotted name and weak reciprocal
memberships with its sources and declaration scope. Scope symbols remain the sole
symbol authority. Duplicate package names and cross-compilation/cross-analysis
attachments refuse before mutation. Analysis destroys packages before scopes;
independent scope destruction detaches its package; source destruction invalidates
analysis and consequently retires package identities without affecting module
identity. No checker package collection, visibility, or alias behavior is wired yet.

A first Debug build failed because the new check guessed `source.Compilation`;
existing source ownership uses `Parent`. Corrected to the existing relationship
API and included the destroyed-source check. Debug build then passed with zero
warnings/errors (job 810). The independent Python package-model grader compiles
candidate sources offline and owns exact expectations: final job 816 passed 42
endpoint observations and six specific refusals. Discovery and module-model
regressions passed in terminal job 815 (four scenarios; 33 observations/six refusals).
No Release/full cumulative, CLI module semantics, reviewer, or reconstruction claim.
The next implementation step is package-aware collection and source-context lookup,
preserving raw lookup for collision checks and canonical implementation binding.

### Package collection prerequisite

The checker now establishes semantic package membership before collecting names.
Each package has one declaration scope parented by the shared builtin scope;
functions, classes, interfaces and enums enter that scope. Separate method and
multi-class implementation lookup use the declaring source's package. Package
lookup is an operation on SemanticAnalysis, the authoritative package owner, not
an identity reconstruction through source memberships. Entry selection currently
uses the first source's package; final directory CLI policy remains to be exercised.

Verification: Debug build job862 succeeded with zero warnings/errors; the new
independent package_check probe passed five exact scenarios. Job865 passed the
current ch04 --chapter=8 selection (82/82) and package lifecycle probe (42 endpoint
observations/six refusals), followed by clean diff whitespace. No Release or full
cumulative campaign was run for this slice. Discovery remains disconnected from
the driver; package qualification, aliases, file-local module availability and
privacy are not implemented. Header collection is not access-control evidence.

Failures retained: repeated exact-anchor scripts refused before writing; the
first shell subsequently built unchanged code because it lacked fail-fast. Later
commands used set -e. Stubbed tool reads were incorrectly treated as exact source;
small visible reads resolved the actual anchors. Initial new fixtures omitted
function return arrows (LYC201); corrected fixture syntax before interpreting
semantics. Unknown-name expected code was corrected from duplicate-name LYC302
to actual LYC301, and a distinct LYC302 duplicate case added. A Chapter 4 runner
invocation wrongly used --; a later default milestone run failed its two now
superseded unsupported-feature expectations (80/82). The actual Makefile-selected
--chapter=8 run passed 82/82. No grader requirement was weakened.

### File-local lexical availability prerequisite

`SemanticScope.LookupVisible` resolves through the existing canonical lexical lookup,
then admits package-scope declarations only from the referring source, its own
module, or a directly imported module. Raw `Lookup` remains available for
structural duplicate and identity operations. No imported symbol copies or mutable
current-file context were introduced. Syntax-based lexical references in checking
now use the referring node's source. Remaining string-based inference lookups,
member access, package qualification, aliases, public/private access, and class
contributions still require explicit work; this is not complete access enforcement.

The package semantic probe now covers eight cases, including direct same-package
import, rejection of a loaded-but-only-indirectly-imported function, and access
restored by a direct import. Fixture setup creates nested module directories.
Initial multi-file editing stopped after adding the shared operation because a
checker call-site anchor was wrong; the unapplied checker/fixture edits were then
corrected against actual source. The first successful probe exposed a verification
gap: its compilation allowed warnings, whereas the production project treats them
as errors. The normal build rejected nullable source/scope dereferences. Explicit
live-source/live-symbol checks corrected those invariants, and the probe now also
uses TreatWarningsAsErrors.

Terminal job 890: normal Debug build zero warnings/errors, strict package probe
8/8, current ch04 checker selection `--chapter=8` 82/82, and `git diff --check`
clean. No Release, full cumulative campaign, CLI integration, or reconstruction
claim for this slice. Compiler inputs were unchanged during verification.

### Enum shorthand candidate visibility

Extracted the unqualified access decision into `SemanticSymbol.IsLexicallyVisible`;
`SemanticScope.LookupVisible` still resolves canonical identity using raw lookup.
Declaration scans now enforce the same-package and own-module/direct-import rules
before considering enum shorthand candidates. Inaccessible declarations must not
resolve shorthand or cause false ambiguity. This is not qualified cross-package
public/private access, which remains unfinished.

Three new public scenarios cover direct enum imports, hidden transitive enum
imports, and a hidden same-variant enum that must not create ambiguity. The grader
summary now uses the actual case count rather than a hardcoded eight.
Verification: job 907 Debug build, zero warnings/errors; job 910 terminal exit 0,
11 package scenarios and 82/82 current Chapter 4–8 semantic checks, clean whitespace.
No Release or cumulative claim. Three edit attempts refused anchors before writing;
using exact small reads resolved the mismatches. Remaining raw inference lookup
paths are still pending audit.

Follow-on raw-lookup audit routed array-generator admission, type-pattern precheck,
impl template selection, expected generic-template inference, and enum lexical
shadow detection through source-aware lookup. Structural duplicate checks remain
raw. Initial build failed because the pattern branch was mistakenly passed
`typeNode.Source`; corrected to its actual `pattern.Source`. Job 916 terminal 0:
Debug build zero warnings/errors, 11 package scenarios, 82 current semantic cases,
clean whitespace. Targeted multi-file generic/generator coverage is still pending;
these bounded regressions do not certify those paths independently.

### Targeted generic and generator availability checks

The package checker now has 15 scenarios. Added paired direct-import successes
and transitively-loaded-but-unimported LYC301 rejections for an inferred generic
function call and a generic generator consumed by `for`. Fresh candidate probe
job 927 exited 0. The first fixture run (923) stopped with LYC302 because caller
`value` shadowed generic parameter `value`; renamed the caller to `consume`,
without changing expected access diagnostics or compiler behavior. Lesson: paired
positive controls must satisfy unrelated naming rules before their negatives can
establish access enforcement. These are semantic checks, not emitted-C execution
or a complete qualification/privacy audit. No full cumulative or Release run in
this slice.


### Qualified types and aliases: bounded implementation

The parser already represents dotted types as nested TypeMember nodes; the initial
claim that it needed extending was corrected after inspection. ReadType now
resolves those nodes and qualified generic enum names to canonical package symbols,
without alias symbols or copied scopes. File-local aliases name whole packages,
not prefix-rewriting rules. Availability still requires the same module or a direct
import; cross-package access additionally requires pub. Alias validation follows
package collection, before signature checking. Duplicate aliases and collisions
with loaded package qualifier prefixes reject with LYC302. Unknown alias targets
reject with LYC301 (not yet a dedicated fixture). HasPackageQualifier queries the
SemanticAnalysis-owned collection rather than reconstructing identity through files.

Public enum tests exposed Visibility rejection in both DeclareEnumVariants and
ValidateEnumTemplateHeader. Both now skip metadata, while actual variant counting
preserves empty-enum rejection, including public generic templates. Qualified
expressions and complete member access remain unfinished.

Failures: anchor refusals wrote nothing; the first actual build caught an invented
Child helper and nullable declaration access. Replaced with explicit live-model
validation and child traversal. Generic fixture Value(T) was malformed; corrected
to Value(value:T) without changing expected success. The nonexistent checking.py
runner executed no regression; corrected to ch04/check.py. Guessed variants.py
and Model/SemanticPackage.cs paths supplied no evidence. A documentation anchor
refusal also wrote nothing before correction against the actual heading.

Evidence: job 974 fresh probe passed 28 scenarios and Debug built cleanly before
stopping on the incorrect regression filename. Corrected job 980 terminal 0:
ch04 --chapter=8 82/82 semantic cases; ch15/enums.py 197/197 execution and
168/168 specified rejection cases, Debug/default. After moving qualifier lookup
onto its owner, job 985 terminal 0: strict fresh-source package probe 28/28,
normal Debug build zero warnings/errors, whitespace clean. Broader regressions
preceded that last lookup refactoring. No Release/full cumulative/eight-mode/CLI,
student, human acceptance, commit, installation or publication claim.

Lessons: qualification does not grant availability or privacy privileges;
metadata must not count as declaration contents; generic templates need the same
metadata treatment as concrete declarations. Inspect existing parser structure
before proposing additional syntax machinery.


### Qualified function-call increment

Type and expression qualification now share `ResolveQualifiedDeclaration` in
`Check`. A separate recognized-package result prevents private or unimported
members from falling back to runtime receiver lookup. Canonical symbols flow into
the existing generic specialization, generator-call rejection, argument checks,
and call facts. A package qualifier conflicting with a lexical declaration is
LYC302 rather than a precedence guess. No runtime package or alias symbols added.

Execution exposed two lowering barriers not covered by semantic-only probes:
file package/import/alias headers reached the unsupported-declaration fallback,
and the ordinary call whitelist rejected dotted package function syntax. Lowering
now skips these compile-time headers and admits a dotted call bound to a canonical
function in a package scope. Receiver and specialization cases remain intact.

The public package probe now covers 36 semantic scenarios and emits a real program
using full/dotted qualification, alias calls, and an inferred generic call. Python
compiles and runs that program at O0/O2, requiring exit 0, exact stdout `777`, and
empty stderr. Job 1042 terminal 0 passed all 36 plus both executions. Job 1043
terminal 0 then passed normal Debug build (0 warnings/errors), current ch04
`--chapter=8` 82/82, ch15 enums 197 executions/168 specified rejects, and whitespace.
Logs: /tmp/ch17-qualified-calls-execution.log, /tmp/ch17-calls-build.log,
/tmp/ch17-calls-checking.log, /tmp/ch17-calls-enums.log. No Release, full cumulative,
all-layout campaign, CLI integration, review, student run, commit or installation.

Failures retained: guarded lowering edit refused its guessed target-based anchor;
actual guard uses fact.Symbol. The next script changed lowering then refused the
observer anchor (no grader ran). Observer corrections used its actual explicit-if
flow. Harness calls initially assumed a three-argument subprocess-style helper;
actual local helper takes one command and returns stdout text. Corrected both arity
and return use, and used explicit subprocess capture for executable stderr. An
invented print_i32 fixture was rejected LYC301; replaced with demonstrated print
and conditional integer-result checks. These were fixture/setup failures, not
compiler evidence. Subsequent LYC340 on import metadata was the genuine lowering
failure described above. Passing semantic checks are not proof of emission.

Next: qualified enum constructors/member references through the same canonical
resolver, followed by complete member/contribution access and later class parts,
separate bodies and CLI. This is a bounded milestone, not Chapter 17 completion.

### Qualified enum resolution increment

`ResolveVariant` now resolves ordinary and explicitly specialized qualified enum bases through the existing qualified-declaration resolver. It retains canonical enum identity and specialization, and rejects recognized-but-inaccessible package enum names with LYC301 rather than falling through to receiver handling. Bare enum names preserve lexical resolution.

Focused fresh-candidate suite: 44 semantic scenarios and two emitted-C executions (-O0/-O2), exact stdout `777E`, zero exit, empty stderr; job 1065 terminal zero also normal Debug build and whitespace check. Enum constructions complete in the emitted program; this is not a payload-value assertion. No Release/full cumulative/CLI or Chapter 17 completion claim. Retained enum regression job 1066 completed terminal zero: 197/197 execution cases and 168/168 specified rejections. Log: /tmp/ch17-enum-qualified-regression.log.

Failures: first private-enum test returned LYC306 through receiver fallback; retaining the recognized package denial corrected it. An invented Error helper then failed compilation; corrected to the existing Fail(node, code, message) API. Lesson: qualified denial must remain a denial at every dispatch boundary, including enum selection, rather than become an unrelated receiver error.


### Field declaration access prerequisite

Added `SemanticSymbol.IsDeclarationAccessible`: permission follows Declaration,
never the separate Implementation body. Same-file access remains valid; otherwise
the declaring module must be the caller's module or a direct import. Cross-package
access also requires pub metadata. Qualified resolution now delegates to this same
predicate. CheckField enforces it before publishing the field fact; managed-link
write restrictions and definite initialization remain in force.

The focused public-field case exposed metadata being treated as a struct default
expression. Struct validation now counts content children excluding trailing
Visibility, both for shape validation and initializer-scope creation. Class field
shape validation likewise excludes visibility, and class collection skips its
header metadata. The default control proves pub does not suppress an initializer.
These changes do not establish complete method/constructor/contribution privacy.

Failures retained: anchor validations refused before writing; the first predicate
used a nonexistent SyntaxNode.Text instead of SourceText; public-field metadata
first caused LYC306, then the earlier raw-child-count guard rejected a real default.
Each was corrected against actual source. No failed invocation is counted as a pass.

Fresh-candidate job1107 passed 50 semantic scenarios and two emitted-C executions
(O0/O2), exactly 777EF, zero exit and empty stderr. Factory bridge negative proves
that receiving a type through a public function does not grant access to its field's
transitively loaded module. Direct-import positive restores access. Job1108 terminal
zero: Debug zero warnings/errors, current ch04 --chapter=8 82/82, ch15 enums 197/197
executions and 168/168 specified rejections, whitespace clean. After consolidating
qualified access into the shared predicate, job1114 terminal zero repeated 50+2,
normal Debug build and whitespace; broad regressions preceded that small refactor.
Logs /tmp/ch17-field-{access,build,check,enums,final,final-build}.log.
No Release/full cumulative, class-part/member-method completeness, new student,
review, commit, CLI integration, install or acceptance claim.

Lesson: source visibility belongs to the actual member declaration, not to the
route by which a value reached the caller. Visibility metadata must not alter
initializer arity. Next audit method invocation and named-construction access,
including declaration versus separate-body import requirements.

## Method declaration access

The static-struct, instance-struct, and class-instance call paths now check
`IsDeclarationAccessible` before processing arguments. Class final-hook rejection
remains earlier. Raw member lookup remains structural; permission is a separate
check against the canonical declaration, never the separate implementation.

A hidden bare static receiver initially fell through to unsupported Member
(LYC306). Rejecting the unresolved bare name at receiver lookup restores LYC301.
Several guessed edit anchors refused before writing; exact source reads supplied
the corrected anchors. No passing tests were weakened.

Fresh package grader: 61 semantic cases and two C executions (-O0/-O2), exact
stdout 777EFM, zero exit and empty stderr (job 1166). Bridge hidden/direct-import
pairs establish member availability independent of propagated type identity.
A separate-body test establishes no additional body-module import requirement.
Debug build and retained Chapter 10 struct-value checks passed: 34 executions,
39 specified rejections; whitespace clean (job 1169). Earlier job 1151 also
passed 82 current Chapter 4 semantic checks. No Release/full cumulative claim.
Chapter 10 renamed-parameter compatibility remains intentionally unchanged for
the later coordinated migration. Construction/contribution access and qualified
static calls remain unfinished.

## Construction declaration access

`BindRecord` now checks explicit field access before publishing initializer facts.
Its all-fields completeness pass remains unchanged, including inaccessible fields.
Class calls check the resolved constructor declaration before specialization or
argument checking. The declaration remains authority, not a separate body.

Baseline job 1176 accepted a private cross-package field initializer (expected
LYC301). Seven new public/private/same-package/default scenarios passed after the
checks (job 1183). Added an omitted-required-private-field LYC304 case and a runtime
read of a private default through a public method. Final job 1185 passed 69 package
scenarios, two C executions O0/O2 (exact 777EFMD, exit zero, empty stderr), clean Debug
build, 34 retained struct executions, 39 specified rejections, 82 current semantic
cases, and whitespace validation. No Release/full cumulative/CLI claim.

Lesson: visibility limits caller naming, not whole-object storage, initialization,
or cleanup. Declaration-scope defaults can initialize hidden fields; callers cannot
explicitly name those fields. Remaining audit includes provisional member type hints,
class contributions, and separate-body parameter-name migration.

### Inference previews respect member access

The preview traversal can suggest field/method types before ordinary expression
checking. It now suppresses inaccessible member hints, leaving located diagnostics
to the ordinary checker. Four paired conditional-join cases (public/private fields
and methods) passed before and after: these are regression coverage, not evidence
of a newly reproduced behavioral failure. An initial exact-anchor edit refused
before writing because the traversal assigns hints rather than returning them.

Job 1215 completed with exit 0: 73 package scenarios and two C executions
(`777EFMD`, O0/O2), Debug build, 82 current Chapter 4/8 semantic checks, and
whitespace validation. No Release/full cumulative claim.

Class-contribution inspection: canonical member scopes already drive class
storage checks, but lowering/emission enumerate parsed class declarations, and
FinalHook currently scans a single declaration. These must change together with
multi-declaration identity; simply allowing duplicate class names is insufficient.

### Ordinary class contributions: identity, visibility, and lifetime

One SemanticSymbol now retains its reciprocal declaration collection; Declaration
is a first syntax anchor for existing single-declaration/diagnostic operations.
Ordinary same-package classes attach to that identity and contribute fields and
methods to one existing member scope. All member collection precedes signatures
and bodies. Class access considers every declaration; individual fields/methods
still check their own declaration. Lowering/emission enumerate the canonical
class once; FinalHook enumerates its member scope, including later contributions.
Destroy detaches every declaration. No synthesized merged syntax or second class
registry is used. Counted/generic contributions remain outside this slice.

The positive baseline rejected the second class with LYC302. Checked patch
preflights repeatedly refused stale anchors without writing. Source review caught
that replacing attachment methods had dropped live-source/same-analysis checks;
these were restored before final verification. An early observer assertion used
the wrong Python result variable, and the runtime fixture lacked a separator
between methods: neither was a compiler semantic failure. The final runtime
checks both field values and a later-declared final hook, not only compilation.

Job 1302 terminal exit 0: 80 package scenarios plus two emitted-C executions
(O0/O2, exact 777EFMDSX, exit 0 and empty stderr), diagnostic provenance, module
model, package model and discovery graders, clean Debug build, 34 retained struct
executions/39 specified rejections, 82 current semantic checks, and whitespace.
The class observer checks shared identity/backlinks and both declaration endpoints
after actual Compilation.Destroy. Logs: /tmp/ch17-contributions-{final,diagnostics,
module_model,package_model,discovery,final-build,structs,check}.log. No Release,
whole cumulative campaign, normal CLI discovery, or human acceptance claimed.

## Exact parameter names and ordinary top-level separate bodies

Chapter 10 previously permitted renamed separate-body parameters. The agreed
Chapter 17 contract now requires exact names as well as order, types and modes.
The specification, Chapter 10 teaching, checker and retained fixtures changed
together: three positive fixtures retain their runtime assertions with matching
names; three targeted renamed value/ref/static negatives require LYC342. The
duplicate-name fixture now duplicates the declaration too, preserving its LYC302
purpose rather than accidentally testing an earlier mismatch. Distinct declaration
and implementation parameter symbols remain; identical spelling does not merge
their scope ownership.

Top-level collection now registers bodyless function contracts before collecting
definitions. A later pass attaches bodies to the same canonical function through
the existing reciprocal Implementation relationship. This removes file-order
dependence without a second persistent registry. The shared attachment operation
checks the body file's declaration-module availability and exactly-one-body rule;
callers still need only the declaration. Missing bodies are rejected before
template processing even when unused. Lowering already consumes BodySyntax and
skips implementation syntax, demonstrated by an emitted-C separate function call.

The initial ordinary-function pair reproduced LYC302, not supported binding.
Checked edit scripts refused guessed anchors before writing; after the corrected
edit, the build caught nullable BodySyntax passed into HasBlock. An explicit null
check now reports missing-body LYC342. No failed build was counted as coverage.

Job 1350 completed exit 0: fresh-source package grader 92 semantic scenarios and
two emitted-C executions (-O0/-O2, exact 777EFMDSXB, exit 0, empty stderr), retained
Chapter 10 34 executions/42 specified rejections, Chapter 4 current selection
82/82, and whitespace. Debug build passed in job 1347 before this campaign.
Subsequent edits are comments/documentation only. Generic separate-body agreement,
Release/full cumulative checks, and normal CLI discovery remain unverified.
Logs: /tmp/ch17-functions-final.log, functions-structs.log, functions-check.log
(with ch17- prefix), and /tmp/ch17-functions-build.log.


### Actual CLI module checking

Driver check modes now call the existing `Compilation.LoadProgram`, rather than
reading the selected path as one file. Discovery owns source creation and parse
rollback; the driver owns compilation lifetime and sanitized I/O diagnostics.
Only file-inspection paths retain a distinguished SourceFile. They are checked
explicitly before writing token/tree output. Emission remains unchanged.

The new independent `graders/ch17/cli_check.py` has six retained cases using
`--check-library`: directory immediate files, nested root-relative imports,
nontransitive denial, single-file scratch isolation, imported diagnostic source
paths, and missing-import rejection. Baseline job1371 failed with LYC004 on the
first directory case. Earlier job1365 used an invented JSON option and proved
only a harness setup error; it was corrected to the actual CLI text protocol.
Several checked edit anchors refused before writing. Job1380 applied the actual
span but failed nullable inspection references; an explicit post-check source
invariant fixed them. Job1382 passed a clean Debug build and all six CLI cases.

Frozen campaign1383 completed exit zero: semantic82, struct34 executions and42
specified rejections, package92 scenarios plus two C executions. Whitespace
passed. No Release/full cumulative/native emission or entry-selection proof.
Subsequent edits corrected only grader documentation and this evidence record.

Generic separate bodies remain explicitly rejected. Source inspection showed
specialization clones BodySyntax alone, so simply removing the rejection would
lose declaration authority; a future implementation must retain/check both
contracts. Directory executable entry selection also needs a decision: proposed
default-package main for directory input versus preserving an explicit file's
package for single-file input. Current check-library tests intentionally avoid
claiming that decision is settled.

### Explicit entry policy and CLI emission (2026-11-30)

Bill approved directory entry `main.main`; single-file input retains its declared
package entry. `Check` now accepts an optional entry package and records its name
as a value in analysis; emission selects only that package's canonical main.
Previously the checker selected the first source package while emission selected
the last function named main. Discovery now feeds every semantic CLI mode, while
token/syntax inspection remains single-file. Empty libraries are accepted; empty
executables reject with LYC305 and source-less `<program>` provenance.

CLI grader: nine checks and six emitted-C executions (O0/O2), including both
source sort orders with competing entries and explicit-package single-file entry.
A JSON-escape mismatch in the test was corrected by decoding the diagnostic path
before comparing it; suffix/location/code remain checked. Build initially caught
a wrong driver variable and a removed diagnostic fallback; corrected before pass.
Job1411 passed CLI; job1412 terminal0: 82 semantic, 34 struct executions/42
rejections, 92 package cases/two C executions, whitespace clean. Debug only;
no Release/full cumulative, native compile command, install, or commit claim.

### Native apphost and executable production

Driver normalizes ordinary `INPUT [-o OUTPUT]` to the existing checked C-emission
path, stages C/output beside the destination, invokes cc directly with ArgumentList,
drains both pipes concurrently, joins the process, and moves output only on success.
It never runs the generated program. Cleanup is explicit and can report failure.
An MSBuild output-item Link override names the apphost `lyric` without changing the
Lyric.dll protocol used by retained graders. No installed command was changed.

Job1422 terminal0: native six cases/three explicit program runs, CLI nine checks/six
C runs, whitespace. Review found LYC005 already reserved for Unicode inspection;
changed native failures to LYC006 and preserved compiler stderr on successful cc.
Job1425 terminal0 rebuilt Debug and reran both suites plus whitespace after that fix.
No Release/full cumulative yet. Tests use DOTNET_ROOT only for the existing runtime;
apphost execution does not invoke dotnet DLL or rebuild the compiler.

### Retained typeof migration discovered by cumulative verification

Campaign job 1429 exited 2 in Chapter 11: the retained positive
`typeof-separate-renamed-parameter` contradicted the newly agreed exact-name rule.
Later campaign stages did not run. Replaced that positive with a matching-name,
two-parameter typeof case, added a dedicated LYC342 renamed-parameter rejection,
and corrected the result-mismatch fixture's parameter name so it still tests
result disagreement rather than accidentally passing on name disagreement.
The first new fixture used unsupported source spelling Bool and failed LYC301;
corrected it to i32. Focused job 1445 exited 0: 17 executions and 9 specified
rejections. No compiler change was needed. Lesson: migrate later retained uses
of a changed contract, and ensure negative tests still reach their intended rule.


## Ordinary separate class bodies and second cumulative migration

Cumulative job 1448 terminated exit 2 in Chapter 14 call-admission safety:
`opaque-body-missing` expected the old unsupported-function diagnostic. The required
rejection remains; its expected diagnostic now names the precise LYC342 missing-body
contract. Later campaign stages did not run. Audited Chapters 10–16 for further
explicit missing-body/renamed expectations; no additional migration found by that
bounded search. This is not full cumulative evidence.

Class-body baseline job 1476 failed at the intended struct-only binder restriction.
`Check.cs` now admits Struct or Class owners through the unchanged
`AttachSeparateBody` operation. No parallel callable identity or body registry.
Ordinary receiver typing already used the canonical owner, so no receiver conversion
was added. Runtime Split keeps its two class contributions, while constructor,
method, and final hook bodies now live in the implementation module. Both fields
are initialized, sum is observed, and explicit destruction prints the hook marker;
callers do not import the body module.

Job 1484 terminal exit 0: fresh package101 scenarios/two C executions, clean Debug
build, Chapter14 call-admission3/3, struct34 execution/42 specified rejections, and
whitespace validation. Negative cases cover undeclared, duplicate, missing, renamed
class bodies and unavailable declaration modules. No new Release/full cumulative
claim. Generic separate bodies remain rejected: their unused symbolic signature
validation needs a demonstrated design before the current guard can be removed.


## Draft construction teaching and native hub/spoke demonstration

Job 1488 is the third serial cumulative campaign, following the two documented
retained-contract migrations. Compiler and grader inputs remain frozen until its
terminal receipt. Logs: /tmp/ch17-cumulative-third.log and
/tmp/ch17-third-{generators,arrays,native,cli}-{Debug,Release}.log, packages.log.

Added examples/ch17/hub-spoke: Common owns Counter state and declarations, worker
supplies qualified bodies in the same package and imports Common, caller imports
Common only, separate load.ly composes the worker. Job1491 executed the documented
native Debug apphost workflow in a disposable directory: exact seven newline,
exit0, empty stderr, cleanup completed. No install or human acceptance.

Added working book/chapter-17.md, not a completion claim. Includes model-first
figures/class guide, construction reasons, explicit remaining generic/counting
boundaries, command prerequisites and evidence distinctions, and Spin. Chapter
reviews/student/human acceptance not started. Two DOT/SVG figures and relationship
inventory capture six new module/package relationships; rendered PNGs inspected
for readable labels and hollow one-slot arrowhead. Actual chapter-page print/size
validation pending. Existing relationships are not redrawn. Local links and
whitespace checked. Changed symbol/declaration multiplicity still needs integration
into its original relationship documentation; no duplicate new edge was drawn.


## Third cumulative campaign — terminal receipt

Job 1488 completed with exit code 0 and `CH17 CAMPAIGN COMPLETE`. Inputs remained
frozen throughout. `make test` passed, followed by Debug and Release generator
checks (45 execution, 20 specified rejection cases each), array iteration checks
(18 execution, 16 specified rejection cases each), native CLI checks (6 cases and
3 separately executed programs each), and entry-policy CLI checks (9 checks and
6 emitted-C executions each). The final fresh package probe passed 101 semantic
scenarios and 2 emitted-C executions; whitespace validation passed. This was the
default configuration campaign, not a fresh eight-mode matrix.

The earlier jobs 1429 and 1448 remain failed campaigns. Their retained fixtures
encoded superseded parameter-renaming and opaque-body diagnostics; the repaired
fixtures preserve the intended behavioral coverage and rejection requirements.
Focused repairs alone did not establish cumulative success; this terminal run does.

The declaration-cardinality evolution is now recorded in the Chapter 4 and 10
relationship companions. Earlier figures remain explicitly historical one-slot
views. Chapter 17 figures were inspected separately; printed placement and Bill's
human walkthrough remain unverified. No review, student trial, installation,
commit, or push occurred. Generic separate bodies remain the next implementation
increment; no generic compiler changes were made during this campaign.

## Generic separate top-level bodies — focused verified increment

After terminal campaign 1488, added generic contract/body specialization personally.
The declaration is cloned first, implementation second, preserving original source
provenance. Both roots remain owned by GenericSpecialization.Nodes; a nonowning
ImplementationRoot role is cleared on node removal. Concrete symbols attach the
body through AddImplementedSymbol before signature checking. Generic methods remain
unsupported; this does not certify generic class contributions.

Unused template headers now require matching generic names/arity and parameter
names/arity/reference modes. Concrete parameter and result agreement remains a
specialization obligation. Contract parameter scope inherits concrete bindings but
retains distinct contract parameter symbols for typeof. ValidateSeparateResult is
shared by the normal queue and immediate specialization validation: deferring this
comparison let a mismatching result surface first as caller LYC304 instead of the
intended LYC342.

Evidence: job1558 baseline failed the minimal new case with LYC306. After changes,
job1592 passed 102 scenarios and two emitted-C runs. Expanded tests exposed the
result-ordering defect; job1607 passed 111 scenarios plus two C runs after fixing
it. Runtime identity now has its declaration in the library and body in the
separately loaded implementation module; caller still imports only declaration.
Job1610 terminal0: generics17 executions/10 rejections, typeof17/9, struct
layout20 checks, generators45/20 (Debug). Job1626 terminal0: final fresh111+2,
new specialization attachment/retirement observations, struct values34 executions/
42 specified rejections, whitespace. The normal Debug build was clean. Earlier
campaign1488 remains the cumulative Debug/Release receipt BEFORE this increment;
no new Release, cumulative, eight-mode, review, student or human acceptance claim.

Several exact-anchor preflights refused without writes; guessed helper/variable
names caused build errors corrected against actual source. A test observer first
accessed private Nodes from the wrong partial type; moved the snapshot operation
to the test-only GenericSpecialization partial. These were authoring/setup errors,
not behavioral passes. Lesson: inspect literal APIs and syntax representation
before drafting a multi-file edit; preflight prevented partial writes but did not
excuse repeatedly reconstructing names. No jobs remain live after1626.

Next decision remains counted contributions: recommendation is identical explicit
value-class headers on every contribution, with mixed headers rejected regardless
of discovery order. Not implemented or silently assumed. No commit/push/install,
worker/reviewer/student activity authorized or performed.

## Consistent counted contribution headers — verified

Bill explicitly agreed every value-class contribution must declare value class
consistently. Check.cs now compares the incoming value modifier with canonical
IsCountedClass before attaching the declaration or adding members. Mixed headers
reject LYC302 in either discovery order. All-value contributions are admitted;
ordinary class behavior and duplicate-member checks remain intact. No new runtime
counting, layout, or destruction mechanism was introduced.

Baseline1633 failed the new all-value positive at the previous ordinary-only gate.
After the edit,1638 passed114 scenarios. Runtime fixture initially failed LYC201
because adjacent method bodies lacked separators; corrected the fixture, not the
parser.1646 passed counted runtime at C O0/O2. Final1655 terminal0 passed116
scenarios plus2 C executions, clean Release build, whitespace, and Debug/Release
each generics17/10, typeof17/9, struct-values34/42, aggregate-participants16/2 in
default and combined SoA/runtime-debug mode. This is not a full eight-mode or new
cumulative campaign. Runtime stdout is exactly777EFMDSXBVCLL: V checks both aliases'
combined field values, C is the counted parent final hook once, LL are the two
counted leaf fields (from different contributions) released once each. This is a
specific lifecycle observation, not a leak audit.

Specification and construction teaching now state the consistent-header rule.
README inventory116 and runtime protocol updated. Several prose anchors failed;
README/chapter partial progress was inspected and repaired. One shell returned0
from a trailing diffcheck after a failed script; explicitly not treated as whole
edit success. Subsequent edits used fail-fast execution.

Lesson: enforce countedness as a class-wide invariant before graph mutation; then
one canonical complete member scope supports existing copy/drop behavior. No jobs
or freezes remain. Next authorized action is the remaining access audit, then
finished teaching and cumulative checks. No workers/reviews/student/commit/install.

### Qualified enum tests and patterns; fourth cumulative campaign

The access audit found two bare-name-only qualifier paths: variant `is` tests
and match patterns. Enum construction already used package resolution, so the
same public enum could be constructed but rejected when named in a test or
pattern. Both paths now resolve package/alias names through the existing
qualified-declaration resolver before comparing canonical enum/template identity.
Recognized inaccessible enum qualifiers produce LYC301, without receiver fallback.
The pattern path retains concrete generic specialization and identity checks.

Fresh package grading passed 123 semantic scenarios and two C executions at
-O0/-O2 (job 1699, terminal zero). Runtime now checks plain/generic variants and
extracts the generic payload seven through an alias-qualified pattern; exact
stdout remains 777EFMDSXBVCLL. The E marker now proves payload value, not merely
construction completion. New controls include alias qualification and private or
loaded-but-unimported enum names in variant tests. Pattern privacy controls have
not been independently expanded beyond the shared resolver's existing coverage.
Debug project build, retained enum 197 executions/168 specified rejections, and
whitespace check passed (job 1701, terminal zero).

Failed setup attempts are not compiler evidence: two new negative fixture tuples
initially supplied a diagnostic filename in the package-observations slot; a
pattern fixture initially omitted the required arm block. Both were corrected.
The valid pattern baseline then failed LYC304 at CheckPatternQualifier before
the semantic fix. One attempted edit anchor refused without changing source.

Lesson: source-level enum tests and patterns must enforce the same name access
as constructors; receiving a value through a bridge does not grant access to its
declaration. Preserve canonical identity comparisons after resolving names.

Fourth cumulative campaign job 1706 is RUNNING, not passed. Compiler and grader
inputs are frozen until its terminal receipt. It runs make test, Debug/Release
Chapter 16 generators and arrays, native CLI and entry-policy checks, fresh
package grading, then whitespace. Logs: /tmp/ch17-cumulative-fourth.log and
/tmp/ch17-fourth-*.log. The earlier successful cumulative campaign predates the
generic/counting/qualified-test changes. No review, student, commit, installation,
or human acceptance is claimed.

### Fourth cumulative campaign — terminal receipt

Job1706 finished with exit 0 after `CH17 FOURTH CAMPAIGN COMPLETE`. No compiler or
grader inputs changed during the run. `make test` passed its Debug/Release
cumulative suites. Each configuration then passed Chapter 16 generators (45
executions, 20 specified rejections), arrays (18 executions, 16 specified
rejections), native CLI (6 cases, 3 separately executed programs), and CLI entry
policy (9 checks, 6 emitted-C executions). Fresh-source package checking passed
123 scenarios and two C executions. Final whitespace check passed.

Logs: `/tmp/ch17-cumulative-fourth.log`,
`/tmp/ch17-fourth-{generators,arrays,native,cli}-{Debug,Release}.log`, and
`/tmp/ch17-fourth-packages.log`. The terminal tool receipt is job1706, not merely
the completion marker. This default-mode cumulative campaign now includes the
generic, counted-contribution, and enum-qualification changes; it is not a full
eight-mode campaign. Freeze lifted, no live jobs. No review, reconstruction,
commit, installation, or human acceptance is implied.

During the freeze, prose-only corrections made the TL;DR include consistent
`value class` contributions, supplied exact retained Chapter 16 commands, and
aligned the package-model command with the external candidate entry point.

### Qualified generic-parameter inference access audit

`MatchTypePattern` resolved a generic parameter type's base with bare-name lookup;
valid `library.model.Box<T>` parameters failed inferred calls with LYC304. The
first fixture used unsupported leading-dot pattern syntax. Correcting it yielded
the intended semantic baseline (job1742 exit1). An edit preflight refused before
writing because the matcher is iterative and uses declarationScope, not the
guessed helper shape. The correction routes that one lookup through existing
ResolveTypeDeclaration, preserving canonical identity and declaration context.

Full names, aliases, a helper-file-only alias, and a caller-import negative cover
the behavior. The negative retains LYC304 template mismatch: caller imports cannot
authorize the declaration. Runtime calls an alias-qualified helper and checks its
payload equals seven. Job1755 exit0: 127 scenarios plus C O0/O2 executions with
unchanged exact output. A later prose preflight failed before writes; corrected
against literal anchors rather than treating shell invocation as saved evidence.

Raw lookups were classified as declaration merging, body binding, no-shadowing/
collision checks, or structural participant fallback. Concrete field, method and
constructor paths retain access guards. Namespace selection grants no member
access. Multi-class interface binding retains its existing bare-name syntax
boundary; no qualified binding extension is claimed here.

Job1758 completed with exit0: Debug and Release builds and retained checks passed
in both configurations: generics 17 executions/10 specified rejections, typeof 17/9,
and enums 197/168. The compiler/grader freeze is lifted; no jobs remain live.
Campaign1706 predates this correction: these targeted regressions are not a new
full cumulative or eight-mode campaign. Chapter construction teaching, exercises,
and fail-fast walkthrough commands are updated; all five local chapter links
resolve. Printed-page placement and Bill's walkthrough remain unperformed.
No review, student, commit or installation initiated.

### Single code review and fresh-candidate setup

The authorized code reviewer `ch17-code-review-1` submitted one consolidated report
and was shut down. It requested correction of the stale grader README sentence
claiming generic separate bodies remained unsupported. The sentence now limits
the unsupported case to generic methods and states top-level separate generic body
support. No compiler change followed this review. The report claimed no blocking
compiler defect, but included inaccurate descriptions (alpha-renamed generic
headers and a `lyric build` interface); those descriptions were not accepted as
source or verification evidence. No re-review was requested.

Author setup check: export prerequisite c0ca652 without Git history or build output;
restore its compiler with installed SDK, empty NuGet sources, and isolated local
CLI/package directories. Job 1782 exited 0. The chapter now supplies this offline
restore recipe instead of assuming existing restore artifacts. Prior trial's five
public PEG dependency versions match current package-lock.json (job 1806 exit 0);
student packaging and reconstruction have not yet been performed.

### Single chapter review

`ch17-text-review-1` submitted its one consolidated report and was shut down.
Required correction accepted: replace ambiguous “Removing a module detaches its
files” with explicit `SourceModule.Destroy` detachment and `Compilation.RemoveModule`
empty-relationship preconditions/refusal. Actual SourceModule.cs confirms refusal
before mutation. No compiler or grader contract changed. Optional presentation
suggestions did not create new implementation requirements. No re-review requested.
Student reconstruction and Bill's human walkthrough remain unperformed at this
boundary; no review is represented as reconstruction or human acceptance.

## Human prose and Spin acceptance
Bill reviewed Chapter 17 and said: “The chapter prose and spin for chapter 17 LGTM.” Bill then confirmed: “I ran it. Nice.” This records his acceptance of the prose and his successful human walkthrough of Take it for a Spin. The same reconstruction student remains in progress; no full reconstruction pass, commit, or installation is implied.


## Chapter 17 reconstruction completed

The same `ch17-student-1` submitted success through join 2316 after the documented host-limit resumptions. This was clarification-assisted reconstruction, not an unassisted trial. Parent assistance included offline/setup guidance, permission for a read-only public-grader symlink, and the documented native-output contract and README amendments. The student owned all candidate implementation edits.

Parent inspected the submission and saved completion evidence, final-check status, native/package/cumulative logs, and verified 23 receipt hashes, all 344 current public-input hashes, and all 20 candidate changed-source inventory entries. The final package receipt reports 127 scenarios and two emitted-C executions; the amended native receipt reports eight cases and five separately executed programs. Final cumulative Debug/Release verification and required Chapter 16, grammar, model, and CLI checks are recorded in the candidate receipts. Earlier failed package/PEG attempts remain recorded alongside corrected passes. No passing candidate was rerun.

Candidate evidence: `/Users/bill/ensemble-edition3-cadence/data/agents/Cadence/children/ch17-student-1/candidate/logs/completion-evidence.md`; final statuses in `final-check-status.tsv`, cumulative log `retained-final.log`, package log `final-package_check.log`. Student was gracefully shut down after submission and evidence inspection. No live student or join remains.

Bill separately confirmed he ran and accepted the Chapter 17 Spin; the student's unperformed-human-use statement describes its own observation, not the parent's recorded acceptance. No merge, commit, installation, or reference compiler edit was performed during reconstruction. In particular the new file-input executable naming is verified in the candidate, not installed in Bill's app. Further reference integration/packaging remains an explicit next decision.


## Final authoring closeout after reconstruction

Bill authorized return to reference pair-programming and teaching/render closeout, without commit or installation. Driver now derives an omitted file-input output path with `Path.ChangeExtension(input, null)` after option parsing; explicit `-o` wins and directory input retains `a.out`. No student code was copied or changed. Reference Debug and Release builds and the amended native grader each passed eight cases/five separately executed programs (job2490 exit0; `/tmp/ch17-final-reference-{build,native}-{Debug,Release}.log`). No fresh whole-suite/eight-mode claim is made for this narrow driver change. Existing untracked `a.out` and unrelated work were preserved.

Student feedback was integrated at construction points: aliases contain flat target-component children followed by the local alias; generic inference uses declaration context; semantic loading is distinct from entry validation, with library IR inspection entry-free. Canonical class lowering/emission was already taught and was not duplicated as a patch appendix. Stale review/reconstruction/human-use notices were corrected to actual completed evidence. No passing student rerun or new reviewer was launched.

Private rendered-page inspection used existing Python3.13/PyMuPDF and the documented `make book` setup with `BOOK_OUTPUT_DIR=/tmp/lyric-ch17-final-print`; no dependencies were downloaded or published output overwritten. Initial default Python lacked PyMuPDF; using the documented installed interpreter resolved setup. The original portrait figures pushed the class guide onto the following page. Both Graphviz sources were changed to landscape and SVGs regenerated; the final rendered opening has both relationship figures and adjacent class descriptions, readable labels, nonoverlapping edges, and a hollow declaration-scope arrowhead. The Spin command block was kept together with a scoped fenced-block print style. Final rendering job2518 exited0, verified PDF links/coordinates/page labels; reading PDF has239 physical pages (238-page interior), Chapter17 opening physical231 and Spin commands physical239. Actual page pixels were inspected.

These close the previously identified non-Git chapter-completion tasks. Scoped commit packaging remains pending; no installation, push, new review, or student rerun occurred.
