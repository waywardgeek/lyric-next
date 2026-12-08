# Chapter 17 graders — in development

Implementation language: C#. Grading logic: Python, not C# or Lyric. The temporary
C# observation adapter calls real compiler operations and reports raw observations;
Python owns expected results. This suite is incomplete and does not certify
Chapter 17 completion.

## Retained inventory

- `ch17-diagnostics`: diagnostic source paths and byte/line/column positions remain
  correct across multiple sources and survive compilation teardown. Includes a
  valid-source control. This is a retained model observation, not yet a test of
  module discovery or package visibility.

From the repository root, with Python 3 and an installed .NET 10 SDK:

```sh
python3 graders/ch17/diagnostics.py \
  --candidate-root /absolute/path/to/implementation \
  --dotnet /absolute/path/to/dotnet
```

The candidate must have compiler sources under `compiler/`. The grader creates an
isolated temporary build project with package feeds cleared; no dependency download
is needed. Each build/execution has a 180-second timeout. A nonzero exit, timeout,
malformed observation or incorrect value fails. JSON object key order is irrelevant;
source paths and positions must match exactly. A pass prints `PASS ch17-diagnostics`.
Students may read this grader but must not modify its expectations to pass.

## ch17-source-syntax (retained)

`syntax.json` tests the file-leading optional package header, quoted module
imports, and file-local package aliases. It rejects late/repeated headers,
malformed aliases and the superseded named-import form. Package and alias words
are contextual at declaration boundaries. Syntax acceptance does not establish
module discovery, package privacy or declaration visibility.

From the repository root, after building the candidate Debug compiler:

```sh
python3 graders/ch03/recognition.py --fixtures graders/ch17/syntax.json -- "$DOTNET" "$CANDIDATE/compiler/bin/Debug/net10.0/Lyric.dll"
python3 graders/ch03/trees.py -- "$DOTNET" "$CANDIDATE/compiler/bin/Debug/net10.0/Lyric.dll"
node tools/peg/test.mjs graders/ch17/syntax.json
```

Set `DOTNET` to the installed .NET 10 SDK/runtime executable and `CANDIDATE`
to the independent implementation root. The PEG check requires the documented
offline tooling dependencies in `tools/peg`. The existing Chapter 3 runners
own the comparison contracts: accepted syntax must return a valid tree;
rejections must produce located LYC201 diagnostics, not crashes. Tree cases
also check the exact component structure of package names and aliases.

## ch17-module-model (retained)

Compilation strongly owns modules and sources independently. Module membership
and file-local imports are reciprocal non-owning relationships. This grader
observes 33 endpoint conditions and six specific refused operations: cross-owner
membership/import, duplicate import, wrong membership removal, and premature
source/module removal. Refusal must preserve the graph. Module destruction must
not destroy sources; source destruction detaches imports; compilation destruction
cleans both groups and is idempotent. This does not test discovery or privacy.

```sh
python3 graders/ch17/module_model.py \
  --candidate-root /absolute/path/to/implementation \
  --dotnet /absolute/path/to/dotnet
```

The same offline project, timeout and exact JSON comparison rules as the diagnostic
probe apply. The observer exercises real model operations; Python owns expectations.

## ch17-discovery (retained)

`discovery.py` compiles the candidate sources with a read-only graph observer.
Python creates a directory fixture and compares exact source paths, module paths,
and direct imports. Four scenarios cover root-relative cyclic/duplicate imports,
immediate-file enumeration (not recursive), single-file isolation, imported parse
failure with source provenance, and missing-directory failure. Both failures must
leave empty source/module collections. No checker visibility or CLI integration is
certified by this model probe. Paths are normalized lexically; symlink identity is
not covered.

```sh
python3 graders/ch17/discovery.py \
  --candidate-root /absolute/path/to/implementation \
  --dotnet /absolute/path/to/dotnet
```

The temporary project clears package sources and each command has a 180-second
limit. Nonzero exits, timeouts, malformed JSON, unexpected failure categories or
unequal graph observations fail. JSON key order is ignored; array order and path
text are exact. No source fixture is executed as a Lyric program.

## Retained: ch17-package-model

Run from the repository root containing the public graders:

```sh
python3 graders/ch17/package_model.py \
  --candidate-root /absolute/path/to/implementation \
  --dotnet /absolute/path/to/dotnet
```

This offline source-compiled observer exercises real package, source, scope, and
analysis relationships. Python requires 42 true endpoint observations and six
specific `InvalidOperationException` refusals. It covers duplicate package names,
cross-owner attachments, unchanged endpoints after refusal, independent package
and scope destruction, analysis destruction, and source-driven analysis retirement.
Package membership does not own the source or scope. This check does not establish
source-language package resolution, visibility, aliases, or class contributions.

## Package collection, qualified types and function calls (retained)

`python3 graders/ch17/package_check.py --candidate-root /absolute/candidate --dotnet /absolute/dotnet`

The independent Python grader builds fresh candidate sources offline with warnings
as errors and runs 127 semantic scenarios through real discovery and checking.
Python compares exact diagnostic codes and, where specified, source/package scope
membership. The observer also reports diagnostic messages and offsets for failure
investigation. It also emits a program using full qualification, an alias, and a
generic function call. A C11 compiler named `cc` must be available on PATH. Python
compiles at both `-O0` and `-O2`, runs each executable with a 180-second timeout,
and requires exit zero, stdout exactly `777EFMDSXBVCLL` (no newline), and empty stderr.
The observer uses production `LoadProgram`, `Check`, and `EmitC`; it does not
implement a parallel evaluator.

Coverage includes canonical package identity, implicit main, dotted names,
duplicate declarations, same-package direct-import availability, nontransitive
loading, enum shorthand candidate filtering, generic calls and generator dispatch.
Qualified named types and generic enums work through full package names and
file-local aliases. Cross-package types require pub and module availability;
same-package private types still require availability. Aliases do not load modules
or grant access. Duplicate aliases and collisions with existing package qualifiers
are errors. Public empty enums and generic enum templates remain invalid:
visibility metadata does not count as a variant. Qualified ordinary function
calls use the same import/privacy rule; denied package members do not fall back
to receiver dispatch. A qualifier naming both a package and a lexical declaration
is rejected with LYC302.

This is not complete Chapter 17 acceptance. The remaining access audit and
chapter-completion work are unfinished. Top-level generic separate bodies,
ordinary/class/struct separate bodies, consistent ordinary and counted class
contributions, and native CLI behavior have the bounded coverage recorded below.
Generic class contributions and generic methods are not certified by this slice.

Qualified enum coverage includes full and alias-qualified constructors, explicit generic specialization, payload-free variant expressions, variant tests and match patterns, and private/unimported rejections. The emitted program tests plain and generic variants and extracts a generic payload through an alias-qualified pattern, requiring its value to be seven before printing `E`.

Field-access coverage checks public and private fields across packages, same-package
private access, public fields with defaults, and a factory-returned type whose
field module is loaded transitively but not directly imported. Adding that direct
import restores access. The emitted program's F marker requires the returned
record's public field to equal seven. Conditional-expression cases retain public
and private field/method behavior while inference previews respect access.

Method-access coverage checks public/private struct and class instance methods,
same-package access, static-method type availability, and bridge-returned types
whose methods remain unavailable until a direct import. A separate-body case
loads the implementation from another file without requiring the caller to
import that body module. The runtime marker `M` checks a public instance method
returns its receiver's stored field at both C optimization levels. Qualified
static calls remain outside this coverage.

Construction coverage checks explicit public/private/same-package struct fields
and class constructors. Omitted private fields still require an initializer or
produce LYC304; privacy does not remove completeness obligations. The runtime
marker `D` reads a private default-initialized field through a public method and
checks its value.

Ordinary-class contribution coverage verifies one canonical symbol with reciprocal
declaration links, duplicate-field/method rejection, and duplicate final-hook
rejection. A later imported public contribution exposes class identity even when
the first contribution is private and unavailable; members still require their
own declaring modules. The runtime markers `S` and `X` check construction across
two contributions, a sum using both fields, and exactly one later-declared final
hook on explicit destruction. The observer retains actual symbols and syntax,
destroys the compilation, and reports declaration-list/backlink retirement;
Python checks both endpoints. Counted contributions must consistently repeat
`value class`; mixed headers reject with LYC302 in either order, and duplicate
fields remain errors. The runtime suffix `VCLL` checks the sum through two aliases,
then one parent final hook and release of both counted leaf fields, one from each
contribution. Generic class contributions are not certified by this bounded slice.

Ordinary top-level function contracts are collected before their bodies, so file
order does not choose the signature. Declaration/body parameter names must match
exactly (including separate struct methods); renamed parameters require LYC342.
The body file must itself have direct access to the declaration module. The
caller imports the contract, not the implementation. Missing unused bodies,
duplicate bodies, and parameter type/name mismatches are rejected. Marker `B`
executes a top-level body loaded through a separate root file. The runtime generic
identity call likewise uses a separately loaded implementation. Generic top-level
headers are checked even when unused; concrete parameter/result agreement and
`typeof` results are checked on specialization. The observer checks attached body
links and retirement of specialization nodes and body-root roles. Generic methods
remain unsupported.


## ch17-cli-check (retained)

`cli_check.py` invokes an independently supplied compiler command through the
actual `--check-library` interface. Run from the candidate repository root:

```sh
python3 graders/ch17/cli_check.py "$DOTNET" "$PWD/compiler/bin/Debug/net10.0/Lyric.dll"
```

The compiler must already be built. Six cases check immediate directory files,
explicit root-relative imports from nested modules, nontransitive visibility,
single-file isolation from scratch files, imported parse-diagnostic provenance,
and missing-import I/O rejection. The grader runs outside each program root.
Success requires exit zero and empty stdout/stderr. Located rejections require
exit one, empty stdout, and one stderr diagnostic with the expected code and
JSON-quoted absolute source path, positive line/column, and nonnegative byte
position. Message wording is not compared. Missing imports require exit one,
empty stdout, and exactly `error LYC004: Cannot read source file.` plus newline.
Each invocation has a 60-second timeout; crashes and timeouts are failures.

The driver loads module closures for all semantic modes. Token and syntax
inspection retain single-file behavior. The suite includes nine checks and six
emitted-C executions: entry selection is checked with competing package mains
in both source orders, and with an explicit-package single-file program.

### Explicit entry and native CLI

All semantic CLI modes now load the selected module closure, including C/IR
emission. Directory executables select `main` in package `main`; single-file
executables select `main` in that file's package. Inspection of tokens/syntax is
still single-file. `cli_check.py` now retains nine checks and six emitted-C
executions, covering competing entries in both file orders, single-file explicit
packages, empty-library success, and empty/wrong-package executable rejection.
Diagnostic paths are JSON-decoded before comparison; code/location/suffix remain
validated. A source-less entry rejection reports `<program>`.

The framework-dependent apphost is `compiler/bin/Debug/net10.0/lyric`; the assembly
remains `Lyric.dll`. Set `DOTNET_ROOT` to the existing runtime installation when it
is not discoverable automatically. No installation or wrapper is required:

```sh
DOTNET_ROOT=/path/to/dotnet-runtime compiler/bin/Debug/net10.0/lyric program-directory -o output-program
./output-program
python3 graders/ch17/native_cli.py \
  --compiler compiler/bin/Debug/net10.0/lyric --dotnet-root /path/to/dotnet-runtime
```

For file input, ordinary invocation removes the final suffix from the input path to name the executable (`foo.ly` becomes `foo`). Directory input defaults to `a.out`. Explicit `-o OUTPUT` overrides either default. It does not
run the program. Native options after INPUT: `--soa`, `--unsafe`, `--debug`.
`cc` must be available on PATH. Its arguments are passed without a shell; generated
C and output staging are temporary, and only successful compilation replaces the
requested output. Toolchain/start/output/cleanup failures use LYC006. Successful
toolchain diagnostics are relayed to stderr. Existing inspection commands remain.

The independent native grader retains eight cases, including five separately run
executables, spaced paths, default output, directory imports/entry, absence of an
automatic run, missing C-toolchain failure preserving prior output, semantic
rejection preserving output, usage rejection, and temporary-file cleanup. These
are local apphost/build checks, not installation, cross-platform or human-use proof.

### Separate class bodies

Ordinary class methods, constructors, and final hooks may declare their contract
in the class and supply a qualified body elsewhere in the same package. The body
file must have the declaration module available; callers need only the declaration.
The package grader checks missing, duplicate, undeclared, and renamed bodies and
executes a split constructor, method, and final hook at both C optimization levels.
Generic methods remain unsupported. Generic top-level functions may have separate
bodies, with early header checks and concrete signature validation on specialization,
as described above.

Qualified generic-parameter inference is checked with full names, aliases, and a
helper-file-only alias. A negative case confirms that importing the enum module
in the caller cannot authorize its use in an unimporting declaration file. The
emitted program also calls an alias-qualified generic helper and checks the
extracted payload value.
