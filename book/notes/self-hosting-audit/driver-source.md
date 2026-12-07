# Driver and source-loading readiness slice

Status: source review, not implementation or behavioral certification. Baseline is the commit recorded in README.md. No compiler changes or new tests were made for this slice.

## Complete reads

- `compiler/Driver/Program.cs` (432 lines).
- `compiler/Common/Model.cs` (100 lines).
- `compiler/Model/Model.cs` (134 lines).
- `compiler/Source/ProgramLoading.cs` (129 lines).
- `compiler/Source/SourceFile.cs` (109 lines).
- `stdlib/README.md` (38 lines).

The inventory records file hashes. Other partial Compilation declarations and collaborators remain pending; reading these files does not establish complete ownership correctness.

## Required behavior and provisional translation

### Native compilation boundary

`Driver/Program.cs:74–297` handles source/native argument separation and compilation. Preserve shell-free argument passing, source/object arguments before trailing link inputs, compiler selection from CC with cc fallback, concurrent draining of stdout and stderr before process completion, exit-status propagation, and cleanup of temporary files. Output is staged in the destination directory and replaces the destination only after successful compilation.

A native process operation can provide deadlock-free output collection without exposing C# Task, closures, or general concurrency in Lyric. This is a required host behavior; its precise public API is not decided. Existing stdlib overview lists files, directories, writes and formatting, not a process service. Native implementation and builtin audit must finish before declaring a confirmed missing capability.

### CLI and inspection output

`Driver/Program.cs:13–72,299–431` dispatches modes, loads the program or single source, selects target layout/optimization/debug state, emits C or inspection JSON, and destroys the Compilation in finally cleanup. Preserve command/diagnostic compatibility needed by public graders. JSON serialization is a host convenience, not yet justification for a general serialization library; explicit escaped emission may suffice. Inspect relevant writers and graders before choosing.

### Source/module discovery

`Source/ProgramLoading.cs:10–129` maintains a temporary discovery dictionary and queue. Persistent Compilation/Module/SourceFile relationships remain the model. The loader normalizes input paths, sorts directory source filenames ordinally, admits modules before following imports (allowing cyclic discovery), recognizes optional standard-library inputs, and rolls back newly added sources/modules after failure. A Lyric implementation can use its real collections and direct loops rather than reproduce LINQ or .NET collection interfaces.

Required path behavior, directory enumeration, and error handling must be compared with actual std.io capabilities. Ordinal sorting is a concrete use case for a small sorting operation; it does not require ordered hashing.

### Bytes, Unicode and diagnostics

`Source/SourceFile.cs:7–83` scans strict UTF-8, retains byte offsets separately from scalar columns, and produces stable located diagnostics. Scanner location tracking is not the final source-acceptance policy; SourceRules and lexer validation still require review, particularly the specified rejection of lone CR. EscapeForDiagnostic and EscapedText are distinct output contracts: safe human diagnostic text versus JSON strings. Preserve these distinctions rather than treating all strings as Unicode-normalized names.

`Common/Model.cs:42–100` declares original source bytes and scalar records, plus value-like Token, SourceLocation and Diagnostic. Diagnostics retain location values rather than destroyed source objects. Generated Unicode tables, normalization algorithms and their tools remain to be audited.

### Ownership

`Model/Model.cs:7–134` initializes subordinate state, establishes reciprocal Compilation/SourceFile membership with rollback, and explicitly destroys modules/sources and semantic children. SourceFile destruction detaches through the parent's method. These observations support a direct relationship-based Lyric design. They do not justify reconsidering the established relationship rules or prove all other partial cleanup paths correct.

## Decisions still open

- Confirm process/environment/path equivalents through all native declarations and compiler builtins.
- Follow inspection writers before deciding whether reusable JSON support is necessary.
- Review Module lifecycle and semantic loading before closing source organization specification rows.
- Check existing byte/Unicode utilities and generated-data provenance before proposing additions.

## Coverage-record correction

An attempted TSV update used wrong column names and truncated files.tsv after ten entries. The inventory was rebuilt from tracked source/dependency paths, restored to 168 unique entries including lyric-grammar.peg, and all recorded hashes were verified. Eight completely read files are marked read; remaining files stay pending. Subsequent updates serialize fully before atomic replacement. No production source or specification text was changed.
