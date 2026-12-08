# Chapter 17 — Modules and Packages

![Loading relationships](figures/ch17-modules.svg)

![Package relationships](figures/ch17-packages.svg)

**SourceModule** represents one directory/import unit. Compilation owns it, but it
does not own the source files it groups. A source belongs to one module and may
import several others; modules retain the reverse importer links.

**SemanticPackage** represents one logical naming and privacy identity. Analysis
owns it. Its source memberships and declaration-scope link are non-owning and
reciprocal. Rechecking a program replaces package identities without replacing the
loaded module graph.

**Compilation, SourceFile, SemanticAnalysis, and SemanticScope** keep their earlier
ownership roles. Compilation remains the one owner of source files. The new module
and package memberships do not create another source manager. The relationship
companion is [Chapter 17 relationships](figures/ch17-relationships.md).

**Historical Edition 1 evidence.** The reference has passed cumulative Debug/Release checks and the focused checks
recorded in the development notes; this is not a full eight-mode campaign.
The single code and chapter reviews are complete and their corrections are
incorporated. A fresh isolated student passed the applicable checks with documented
setup and contract clarifications. Bill ran and accepted the walkthrough. The
reference also passes the amended executable-output naming checks in both
configurations. These results do not imply installation or publication. These receipts do not certify the Edition 2 Lyric implementation or its human acceptance.

## TL;DR

A module tells the compiler **which files to load**. A package tells it **which
names belong together and who may use private declarations**. These are different
questions. A package may span modules, and a module may contain several packages.

Directory input loads immediate `.ly` files plus explicit quoted module imports.
Imports are file-local and nontransitive. Loading an implementation into the
program does not make its declarations visible in every file. Package aliases
shorten names; they do not import anything or grant permission.

Same-package class declarations contribute to one class identity and layout.
Every contribution must consistently say `class` or `value class`; discovery order
cannot choose the class's ownership semantics. Each member retains the source of
its own declaration. Separate callable
bodies implement the declaration's contract; they do not create another callable.
Parameter names, types, modes, and results must agree.

The native `lyric` command compiles to an executable without running it. Directory
programs enter through `main.main`; single-file programs enter through `main` in
that file's package. Inspection modes remain available.

## Load files without inventing visibility

Start with the existing Compilation and its ordered source list. Add a
compilation-owned module object with resident-file and importer collections. A
source retains its module and direct imports. Every relationship operation updates
both ends before returning and validates both endpoints before changing either.
`SourceModule.Destroy` detaches its resident files and incoming importer links;
it does not destroy the files. `Compilation.RemoveModule` only removes ownership
after both collections are empty; it refuses a still-linked module without changing
either endpoint. Compilation still owns and destroys its files exactly once.

Discovery requires an empty compilation. Normalize module directory paths, use a
local queue and lookup map to visit each module once, and parse its immediate
`.ly` files in ordinal order. Queue explicitly imported directories until the
closure is complete. A cycle in this loading graph is legal. Do not recursively
include arbitrary subdirectories, download modules, or invent a manifest.

Resolve every quoted import relative to the selected program root, even when the
import occurs in a nested module. Single-file input loads only that file and its
explicit imports; it must not sweep in adjacent experiments. Its parent directory
is the import root. Lexical path normalization is not proof that symlink aliases
identify the same physical directory.

Keep the map and queue local to discovery. The durable graph is the existing
Compilation, its modules, and its sources—not a parallel registry of filenames.
On a parse or I/O failure, destroy the partial graph so the compilation can be
retried. Return the original parse diagnostic. Diagnostics carry their own source
path as value data, so formatting them never substitutes the entry file's path.

## Parse package identities, not a directory convention

A file can start with one package header:

```lyric
package example.counter
import "common"
alias example.counter as counter
```

Comments and separators may precede the header. Omitting it means package `main`.
A later package header is an error. Dotted package names have no implicit
parent/child privileges. Lowercase directory names are a convention, not a rule
that identifies packages with directories.

Represent package and alias names as ordered syntax name components. An alias
stores its target components followed by its local name as flat children:
`alias library.model as m` contains `library`, `model`, then `m`. Validation and
lookup must consume every target component before the final alias child; treating
the first child as a nested package path loses `model`. An import
contains a decoded ordinary string literal. Keep package and alias recognition
contextual at declaration boundaries; do not turn useful ordinary identifiers
into global keywords unnecessarily. Update the handwritten parser and PEG together
and retain syntax-tree fixtures, not recognition results alone.

## Collect identities before checking bodies

Attach every source to its package first. Create one declaration scope per package
under the shared builtin scope. Then collect declarations before signatures and
bodies. This lets declaration cycles work without copying imported symbols into
local scopes.

A canonical symbol remains authoritative. Raw lexical/member lookup still serves
collision checks, no-shadowing rules, and structural body binding. Source-name
resolution is a different operation: it uses the referring syntax's source and
skips declarations whose modules are unavailable to that source while continuing
the lexical search. If raw lookup finds a declaration but no accessible candidate
exists, preserve the visibility diagnostic rather than reporting an unknown name.
Never hide duplicates by filtering before duplicate detection. This distinction
also prevents an unrelated loaded package member from shadowing a usable package
name; Chapter 28's library integration exposed that case.

For a declaration to be available, its source must be the referring source, belong
to the same module, or belong to a directly imported module. Same-package access
may then use private declarations. Cross-package use requires `pub` and an
explicit package-qualified name, possibly shortened by a file-local alias.
Aliases confer neither loading nor permission.

Before treating a name as a package qualifier, check whether any source module
in that package is available to the referring file: its own module, a direct
import, or an automatically available standard-library module. Loading a package
elsewhere in the program does not make it a qualifier here. For example, an
application's `package state` must not break `state.lower` inside a library that
uses a local variable named `state` and does not import that application module.
Use the package's existing source memberships and each file's module/import
relationships for this check; no second visibility registry is needed.

A visible package and lexical declaration with the same qualifier are still
ambiguous. Once a visible package qualifier is selected, check the requested
member's module availability and privacy as before: rejection must not fall back
to an unrelated receiver expression. Package visibility does not expose all its
contributing modules, and an alias does not widen visibility.

Apply that same resolution rule to enum constructors, `is` tests, and match
patterns. Resolve the enum's package or alias before looking up its variant;
then compare the canonical enum identity (or specialize the named template).
Obtaining an enum value through a bridge does not authorize naming its hidden
declaration in a test or pattern. A qualified name is not an object receiver,
and must not bypass the source file's direct-import and privacy checks.

A function can return a type without granting access to all that type's members.
The bridge tests demonstrate this: importing a bridge that returns a record does
not import the record's declaring module. Field and method access still consult
their own canonical declarations. Provisional type hints must follow the same
policy, while leaving diagnostics to normal expression checking.

## Combine classes without making the first file special

A class contribution joins the existing same-package class symbol and member
scope. Every contributing header must agree on countedness: all say `class`, or
all say `value class`. Compare the incoming header's `value` modifier with the
canonical class before attaching the new declaration or collecting its members.
Reject a mismatch in either discovery order. The first declaration can remain a
diagnostic anchor only because all accepted declarations agree on this policy. Do not clone the symbol, concatenate generated source, or invent a
primary declaration category. Duplicate fields and conflicting members remain
errors in the shared scope.

The symbol retains all contributing syntax declarations, and every declaration
points back to that symbol. Destruction clears every endpoint. Extending this
relationship from one declaration to several must preserve its existing live
source, same-analysis, and same-compilation validation; passing a build cannot
prove those preconditions survived an edit.

An available public contribution can expose the class identity, independently of
which file was encountered first. Each field and method still has its own source
and privacy check. Whole-object initialization, storage, and cleanup enumerate the
complete member scope, including members invisible to the caller.

This distinction matters during construction. Reject an explicit initializer for
an inaccessible field before checking its value, but do not remove the field from
the object's completeness check. An omitted private field with a valid declared
default can initialize internally; an omitted required field is still missing.
Likewise, an accessible class does not automatically expose a private constructor.

Lower and emit each canonical class once. Otherwise accepting duplicate syntax
would create duplicate destruction functions or layouts. Find final hooks in the
complete member scope, not only the first declaration's syntax. The runtime split
class test initializes fields from two contributions, calls the combined method,
and observes its final hook during explicit destruction.

Counted contributions use the same complete layout and cleanup rules. In the
runtime check, a `value class` owns two counted leaf fields declared in different
files. A copied alias keeps the parent alive; leaving the helper runs its final
hook once and releases both leaves once. Header consistency lets existing counted
copy/drop behavior operate on the complete canonical class without a new runtime
mechanism.

## Attach bodies to contracts

A semicolon declares a body elsewhere; an empty block supplies a real no-op body.
Register bodyless top-level contracts before binding definitions, so file order
cannot make a body become the authority for the signature. A direct definition
with no separate contract still declares its own callable normally.

A separate body must have the declaration module available in the same package.
Attach it through the existing reciprocal Implementation relationship. The caller
uses Declaration for access and does not need to import the body module. Require
exactly one body, including for unused ordinary declarations. Reject undeclared,
duplicate, missing, or conflicting bodies with the documented contract diagnostic.

Ordinary top-level functions and struct/class methods share this mechanism. Class
constructors and final hooks also use it; their normal initialization and cleanup
rules still apply. Distinct body-local parameter symbols remain useful, but their
spellings must match the declaration, just as types and reference modes must.
Earlier retained tests permitting renamed parameters have been migrated rather
than silently tolerated.

For a generic top-level callable, validate header obligations before removing the
unused template from the concrete checking queue. The body must repeat the same
generic parameter names and arity, value-parameter names and arity, and reference
modes. These are syntax-level obligations even when nobody calls the template.
Concrete parameter and result types are compared when the template is specialized;
we do not invent source-text type equality or a second symbolic type system.

Specialization clones the declaration first, then the separate implementation,
retaining each node's original source. The first root remains the callable's
contract. Both trees belong to the specialization's existing owned node collection;
a nullable implementation-root role identifies the second tree without owning it
again. Strip the generic header from both roots because they use the same concrete
type bindings. Attach the cloned body through the ordinary reciprocal implementation
relationship before checking the concrete signature.

Contract parameters and body parameters remain distinct symbols. The contract's
parameter scope inherits the specialized function scope so result types can resolve
concrete type parameters, while its own parameters determine contract `typeof`
expressions. Check the separate result immediately after the concrete signature,
before a caller consumes that result type; waiting for a later queue pass can let
an invalid result surface as an unrelated caller error. The regular queue uses the
same result validator. Generic methods remain outside this increment.

Generic argument inference also resolves names in the declaration file. For
`func extract<T>(item: local.Box<T>) -> T`, resolve `local.Box` through that
file's package alias and direct imports before comparing the argument's canonical
generic template and inferring `T`. Do not flatten the member chain into a bare
name, or use the caller's aliases and imports. The caller supplies the argument
type, not permission for the declaration to name another module's types.

Retirement destroys the concrete declaration before the cloned syntax, detaching
its implementation relationship first. Removing a derived node also clears the
implementation-root role when applicable. The node collection remains the sole
owner of both syntax trees.

## Select one entry point, then use it everywhere

The selected package is an explicit analysis policy. Directory input selects
package `main`; single-file input selects its declared package. Checking and C
emission must use the same policy. The old emitter independently selected a
function named `main`, which could execute a different package's function from the
one the checker approved. Competing-entry execution tests now prevent that.

An empty library can be checked. An empty executable has no entry and is rejected
with `LYC305`; its diagnostic identifies the absence of a source rather than
indexing an empty source list. Token and syntax inspection remain single-file
operations; semantic checking, IR inspection, and C emission load the module
closure. Loading the closure is separate from requiring an entry point:
`--inspect-ir` accepts library code without `main`, while executable checking and
emission validate the selected entry package. Preserve that distinction when
sharing the driver's loading path.

## Produce an executable without running it

Keep compilation orchestration in the driver. Build a real compiler executable named `lyric`, not a shell wrapper that rebuilds the compiler on every invocation. The original C# edition used a framework-dependent .NET apphost and kept `Lyric.dll` for inspection and grader entry points; that packaging is historical, not a required mechanism for the Lyric implementation. Preserve the inspection interfaces and migrate their invocation at chapter entry.

`lyric INPUT [-o OUTPUT]` defaults to the input file path with its final suffix removed: `lyric foo.ly` produces `foo`, and `lyric src/foo.part.ly` produces `src/foo.part`. Directory input defaults to `a.out`. Explicit `-o OUTPUT` overrides either default. Emit temporary C through the real
backend, invoke `cc` directly with an argument list, drain its output streams, and
wait for completion. Only a successful toolchain result may replace the requested
output. Preserve an existing output on compiler or toolchain failure. Clean up
temporary artifacts and report cleanup failures explicitly. Toolchain failure uses
`LYC006`, not the existing Unicode-inspection diagnostic code.

Compilation never executes the output. Bootstrap/build prerequisites, C-toolchain availability, source compilation, output production, and running that output are separate facts. No installation or PATH modification is needed for the chapter's demonstration.

## Exercises and verification (draft completion boundary)

**Historical Edition 1 invocation recipe.** Run from the repository root with Python 3, an installed .NET 10 SDK, and `cc`.
Set `DOTNET` to that SDK's executable and `CANDIDATE` to the absolute implementation
root. Supply your implementation to the independent graders; do not edit their
expectations to fit it. The Python graders own comparisons; thin C# observers
exercise the candidate's actual components. At chapter entry, align these commands and thin observation adapters with the accepted Lyric predecessor. Exercise the actual candidate components and retain the existing comparison contracts; these .NET commands are not claimed to run a Lyric candidate.

For a fresh candidate, restore the prerequisite project offline first. The compiler
has no external package dependencies; the installed SDK supplies its framework
references. Keep restore state inside the candidate and clear package sources so
this step cannot silently download dependencies:

```sh
export DOTNET_CLI_HOME="$CANDIDATE/.dotnet-home"
export NUGET_PACKAGES="$CANDIDATE/.nuget-packages"
export DOTNET_GENERATE_ASPNET_CERTIFICATE=false
cat > "$CANDIDATE/NuGet.offline.config" <<'EOF'
<configuration><packageSources><clear /></packageSources></configuration>
EOF
"$DOTNET" restore "$CANDIDATE/compiler/Lyric.csproj" \
    --configfile "$CANDIDATE/NuGet.offline.config" --nologo || exit 1
```

Then run the public graders from their published repository root:

```sh
for grader in diagnostics module_model discovery package_model package_check; do
    python3 "graders/ch17/$grader.py" \
        --candidate-root "$CANDIDATE" --dotnet "$DOTNET" || exit 1
done
"$DOTNET" build "$CANDIDATE/compiler" --no-restore --nologo --tl:off -c Debug
python3 graders/ch17/cli_check.py "$DOTNET" \
    "$CANDIDATE/compiler/bin/Debug/net10.0/Lyric.dll"
python3 graders/ch17/native_cli.py \
    --compiler "$CANDIDATE/compiler/bin/Debug/net10.0/lyric" \
    --dotnet-root "$(dirname "$DOTNET")"
```

The offline build uses the prerequisite restore artifacts created above;
these commands do not authorize fetching dependencies. Read
[the public grader contract](../graders/ch17/README.md) for syntax/PEG commands,
stream comparisons, timeouts, fixture visibility, and each grader's evidence
boundary. A negative case passes only for its specified located diagnostic, not
any nonzero exit. Native execution tests check exit status, stdout, and stderr.

Implement discovery/rollback and lifecycle relationships first, then package
collection and access, then contributions and body binding, and finally the CLI.
Retain earlier behavior and run the cumulative repository checks as well as the
standalone Chapter 16 suites; the original `make test` target alone ended at Chapter
15. In particular, reject mixed `class`/`value class` contributions in either
source order without weakening duplicate-member checks. Preserve both generic
contract and body syntax during specialization; reject header mismatches before
use and concrete signature mismatches before publishing the specialized result.
A caller imports the declaration module, not the implementation-body module.
Exercise package qualification in types, calls, enum tests, and patterns, including
private and transitively loaded but unimported declarations.

From the same repository root, run the cumulative checks and the retained
Chapter 16 suites against both candidate configurations:

```sh
make -C "$CANDIDATE" test DOTNET="$DOTNET" || exit 1
for configuration in Debug Release; do
    DLL="$CANDIDATE/compiler/bin/$configuration/net10.0/Lyric.dll"
    python3 graders/ch16/generators.py "$DOTNET" "$DLL" || exit 1
    python3 graders/ch16/array_iteration.py "$DOTNET" "$DLL" || exit 1
done
```

These retained checks supplement, rather than replace, the Chapter 17 graders
above. Completion requires all applicable current and retained checks. The
authoring record separately documents the completed reviews, assisted
reconstruction, and Bill's executed walkthrough acceptance.

## Take it for a Spin

The working [hub-and-spoke example](../examples/ch17/README.md) places all Counter
state and declarations in Common. The worker imports Common and implements the
bodies. A separate composition file loads the worker, while the caller imports
only Common. Both module files use the same package; directory and package
identity are visibly different.

Historical Edition 1 walkthrough command, after building from the repository root (align the Lyric executable path at chapter entry):

```{.sh style="break-inside: avoid; page-break-inside: avoid;"}
work=$(mktemp -d) || exit 1
./compiler/bin/Debug/net10.0/lyric examples/ch17/hub-spoke -o "$work/counter" || exit 1
"$work/counter" || exit 1
rm -rf "$work"
```

Set `DOTNET_ROOT` to your existing .NET installation if the framework-dependent
apphost cannot locate it. The compiler command produces the executable but does not run it; invoking it
prints `seven` and a newline. The program explicitly destroys its Counter. The
last command removes only this walkthrough's temporary output directory. There
are no network requests, credentials, services, or paid external effects.

**Historical Edition 1 walkthrough receipt.** This exact Debug apphost walkthrough passed in the authoring session, including
exit zero and empty stderr. Bill subsequently ran and accepted it. The fresh
student also reported its own walkthrough; agent-run evidence remains distinct
from Bill's human-use acceptance.
The revised Lyric invocation remains to be aligned and exercised at chapter entry.