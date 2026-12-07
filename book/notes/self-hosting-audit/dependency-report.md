# Self-hosting dependency and library boundary audit

## Scope, evidence, and conclusion

Baseline: `00b23a7`. This is the external/library-boundary review, not the separate compiler-functionality or specification inventory. Read `README.md`, `files.tsv`, and `driver-source.md` as the audit contract. All 103 non-compiler manifest entries are accounted for in `dependency-coverage.tsv`: **95 complete source/document/configuration reads, 13,798 lines**, and **8 data-boundary reviews, 96,927 lines**. Total: **110,725 lines**. The latter are five upstream Unicode datasets and three generated Ryu tables; no claim of line-by-line semantic validation of their constants is made. Every assigned file's SHA-256 matched `files.tsv`; all six entries in `unicode/SHA256SUMS` matched their local files. These are local consistency checks, not remote authenticity checks.

Supplementary reads trace the driver, source loading/decoding, Unicode consumers, project packaging, builtin registration, entrypoint and FFI emission. Their coverage is separately marked, including partial reads of large compiler files. No builds, tests, benchmark/numerical campaigns, downloads, network requests, installs, production edits, commits, or delegation were performed. Shell commands only inspected source, metadata and hashes and wrote these two audit artifacts. Unrelated untracked work was left alone. Several guessed filenames did not exist; those failed reads are not coverage. Oversized executable-source reads were recovered with bounded follow-up reads. The large Ryu provenance history was only partially inspected and is not credited as a complete read.

**Conclusion: corrections/additions are required for the existing CLI to be hosted wholly by the shipped Lyric libraries.** This is not evidence of a fundamental language inability. Existing native FFI provides an explicit extension route. A compiler that only transforms supplied source bytes to emitted C has a smaller boundary than the current command-line product. Keeping an external launcher is a legitimate staged bootstrap choice, but would not be full replacement of `Driver/Program.cs` unless explicitly accepted as the product boundary.

## 1. Actual command and dependency flow

`compiler/Driver/Program.cs:15–117` accepts argv, normalizes native compilation into the emission path, and separates ordered source arguments from library arguments. Explicit native file inputs become absolute paths (`38–55`); arguments are not concatenated into a shell command. Options include output, layout, debug/unsafe, optimization, native sources/libraries, and include/library search paths. Default output strips the final suffix for a file input but remains `a.out` for directory input (`70–75`).

For check/emission modes, the driver locates `stdlib` beside the compiler, **not relative to cwd**, and refuses a missing installation (`151–162`). `compiler/Source/ProgramLoading.cs:19–44,48–107` admits a module closure using canonical absolute directory strings, a map and queue. It loads only the selected root file for file input; directory and imported modules enumerate top-level `*.ly` files and sort them ordinally (`62–75`). Imports are relative to the program root or library root, not each importing file's parent (`95–100`). Loaded bytes are scanned and parsed before semantic checking; incomplete loading destroys owned sources/modules (`112–125`). This is lexical full-path normalization, not demonstrated physical symlink resolution.

`Program.cs:199–225` buffers native C/header output, reports diagnostics with JSON-quoted filenames, then calls `BuildExecutable`. `BuildExecutable:342–430` stages C, header and executable under a unique `.lyric-*` directory beside the destination, launches `cc`, drains stdout/stderr concurrently, publishes only after successful C compilation, and removes temporary files. It does **not** execute the user's resulting program. Adapter sources come from compiler-adjacent `stdlib/native`, sorted ordinally (`364–375`); user translation-unit arguments precede library arguments; `-lm` is appended (`376–386`). Cleanup failure changes the final status to failure even if publication already succeeded (`415–427`).

Required host services for this flow are argv; controllable exit status; stdout/stderr; cwd and executable/install-location discovery; path operations; byte file reads and writes; directory enumeration/existence; staging directory creation; rename/replace; deletion; unique staging-name generation; and child-process start, argument passing, exit observation and both-pipe draining. A GUID is one implementation of the staging-name requirement, not a necessary public language feature. Strings, builders, lists, maps, queues, sorting, JSON escaping and UTF-8 algorithms are implementable library/compiler logic rather than OS services.

## 2. Confirmed gaps against shipped behavior

### D1 — CLI argument delivery and intentional exit status are not shipped

**Requirement:** preserve the current CLI's input/options and 0/1/2 success/error/usage statuses.

**Evidence:** `compiler/Emission/Compilation.cs:623–643` emits `int main(void)`, calls the Lyric entry function as `(void)...()`, and returns zero on normal completion. `compiler/Common/SemanticModel.cs:68–94` closes builtin identity over printing, array sizes, conversion/bit extraction, primitive operations, and assert. `compiler/Semantics/Check.cs:840–981` registers the corresponding supported overloads; none receives argv or exposes deliberate process exit. Complete reads of all shipped stdlib modules and native adapter entrypoints confirm that none supplies these services either.

**Consequence:** a normal Lyric program cannot read the invocation's source path/options through the shipped interface, and a normal diagnostic-return path cannot deliberately produce the reference CLI's nonzero status. Triggering a runtime assertion is not equivalent: it adds a runtime failure diagnostic and does not supply usage status 2.

**Invariant for an addition:** explicit argument lifetime/encoding and explicit status propagation must be defined. This could be an entrypoint contract or a trusted native adapter; merely adding a pure Lyric function cannot recover argv that startup never saved. This is a product-boundary gap, not a recommendation to copy .NET's API.

### D2 — File I/O exists; filesystem discovery and transactional publication are incomplete

**Already available:** `stdlib/io-files.ly:27–85,92–165` owns file descriptors with shared counted handles, reports close errors, exposes reads, one-write and write-all with prefix progress, opens read-only, and creates write-only exclusively. `stdlib/native/files.c:25–69` rejects embedded NUL and adds a C terminator, then calls `open` with `O_RDONLY` or `O_WRONLY|O_CREAT|O_EXCL` (0600). Reads/writes use explicit lengths and bounds; close is never retried after EINTR (`71–130`). File reads can be accumulated into arrays; absence of a convenience `read_all` is not a missing host capability.

`stdlib/io-directories.ly:25–100` and `stdlib/native/directories.c:29–122` provide owned directory streams, independent copied name bytes, explicit end/error distinction, dot-entry skipping and close. Ordering is explicitly unspecified (`io-directories.ly:51–52`). A Lyric implementation can sort enumerated names; it need not add an OS sorting service.

**Gap:** complete adapter/library reads show no cwd/install-location query, directory creation, filesystem metadata/existence query with the reference behavior, rename/replace or unlink/tree cleanup. `File.create` deliberately refuses an existing target. Directory entries provide names, not a full `Directory.GetFiles` classification contract. Byte path concatenation is implementable, but an absolute-path operation still needs a cwd anchor, and install discovery needs a supplied or queried location. Byte filenames also need a deliberate policy relative to .NET path strings and ordinal ordering; identical behavior on non-UTF-8 names or unusual Unicode filenames was not established.

**Consequence:** enough primitives exist for basic reads and fresh-file writes, but not for reproducing `LoadProgram` and `BuildExecutable` end to end. For example, a second successful compile replacing an existing executable cannot be expressed by calling the shipped exclusive `create_file` on that destination. Nor can that API remove staging artifacts after a failed compile.

**Invariant:** preserve compiler-relative library discovery, deterministic module/adapter enumeration, nonpublication on C-compiler failure, overwrite-on-success, and explicit cleanup ownership. Do not replace the reference's staging design with destructive direct output merely to fit today's library.

### D3 — Native compilation requires a process service, not a new compiler backend

**Requirement/evidence:** `Program.cs:354–408` uses a non-shell `ProcessStartInfo.ArgumentList`, invokes `cc`, captures both pipes concurrently, waits for exit, relays both streams to stderr, and publishes on zero exit only. The shipped builtins and all native adapters are the closed surfaces described above; none starts/waits for processes or exposes pipes.

**Consequence:** the same native command cannot currently be implemented using only the shipped APIs. A naive shell-string substitution would lose argument separation, and sequential drain-to-EOF would reintroduce the deadlock explicitly avoided at `389–395`.

**Invariant:** a small trusted process adapter or retained external launcher must preserve argv boundaries, stream ownership, nonzero-exit handling, and bounded resource cleanup. This does not require making threads or .NET Tasks into Lyric features: those are one way to achieve concurrent draining. An external C compiler is compatible with self-hosting a C-emitting compiler; requiring Lyric to implement a C compiler would expand the task without justification.

### D4 — UTF-8, Unicode and JSON have porting work, not unavoidable host-runtime dependence

`compiler/Source/SourceFile.cs:35–68` requires strict UTF-8 decoding, rejects malformed sequences without replacement, folds CRLF to a single newline retaining a two-byte span, rejects lone CR, and applies pinned forbidden-character classification. Byte offsets and scalar columns are separate (`84–93`). `stdlib` provides byte arrays and byte-based comparison/hash, not a shipped scalar codec or NFC implementation. Thus the implementation must port these algorithms, not reinterpret arbitrary bytes as host strings or silently replace bad input.

`compiler/Unicode/IdentifierRules.cs` contains executable XID lookup and NFC: binary search over ranges, canonical decomposition/combining classes, canonical ordering, composition exclusions/table lookup, and algorithmic Hangul handling. `Rune` supplies scalar representation/enumeration; the normalization algorithm is already table-driven rather than delegated to host `string.Normalize`. `compiler/Source/SourceRules.cs` consumes generated ban ranges. The table port is needed inside the compiler, but the generators and raw upstream datasets do not need to run at compile time.

For JSON, normal diagnostics require safe quoting of filenames (`Program.cs:207–214`); source inspection emits fixed-key records (`SourceFile.cs:19–29,71–105`); other inspection modes delegate to their writers. `--inspect-unicode` specifically reads newline-delimited JSON integer arrays, validates all requests/scalar values before emitting success records, and emits normalization/classification results (`Program.cs:259–324`). A JSON parser is therefore needed for parity with that inspection command, **not for ordinary Lyric source compilation**. No general JSON library is shipped in the assigned stdlib. Both the required codec and bounded JSON read/write logic are expressible over byte arrays/integer arithmetic; the audit does not claim a language barrier from absent API spellings. Exact .NET JSON escaping compatibility, source-inspection record parity, and non-BMP/error edge cases were not executed here and remain verification obligations.

### D5 — `run` is not equivalent to the current native driver

`run:45–53` compiles only the temporary emitted C with `cc -std=c11 -O2 ... -o ...`; it does not generate/pass the shared native header, compile installed native adapters, or append the driver's `-lm`. Compare `Program.cs:350–386`. Since e.g. `io-files.ly:22–25` declares foreign file functions whose definitions live in `stdlib/native/files.c`, a program reaching those calls cannot link through that wrapper unchanged. This is a static dependency trace, not an executed reproducer. Math-dependent generated code may similarly need the omitted math library; no claim that every program requires it is made.

`run` also executes the produced user program, whereas native `lyric` only builds it. It is a bootstrap/demo convenience, not proof of native-driver parity. The invariant is to document its narrower scope or keep wrapper dependency handling aligned if it is offered as the normal path. This observation does not authorize changing it in this audit.

## 3. What is already available and should not be called missing

- `stdlib/core.ly` exposes equality/order/hash and arithmetic traits. `stdlib/dict.ly` supplies a hash-indexed owning dictionary, not parallel key/value arrays or linear lookup: `set`, `get`, and `has` delegate lookup to `self.index.get` (`11–24`); `get` returns a nullable `DictEntry<K,V>` handle, not an optional copied value. Updating copies the value into the existing entry; insertion constructs an entry with copied key/value and admits it to both relationships (`10–17,61–66`). `remove` destroys the found entry (`27–33`). The generic `HashIndex` relationship owns entries (`82`); a separate non-owning `ArrayList` references the same entry identities for enumeration (`84–86`). `keys` enumerates that dense list, with no ordering promise (`40–50`). `stdlib/relations-hash-index.ly` implements hashing, fingerprint-filtered group probing and equality checks; rehashing moves borrowed slot handles rather than replacing entries. This establishes available hash-indexed lookup and explicit entry ownership, not measured performance equivalence to .NET `Dictionary` or a proved worst-case complexity bound.
- Six `relations-*.ly` modules implement array-list, linked, tail-linked, doubly-linked, one-to-one, and hash-index relations with explicit ownership/backlinks. These are library/compiler-model construction tools, not host services. Their complete bodies were read for dependencies; this is not an independent proof of every mutation invariant.
- `stdlib/errors.ly` supplies structured `Status`, `StatusCode`, and generic `Result`. This gives a normal error-return route even though CLI exit control remains missing.
- `stdlib/format.ly` delegates floating formatting to shipped `std.ryu`. All handwritten Ryu sources were read, including wide arithmetic, IEEE decoding, decimal intervals, shortest/fixed/scientific/general formatting and output sizing. They use Lyric arrays, arithmetic and immutable tables, plus explicit primitive bit extraction and wide multiplication; they do not call Python or a host formatter at runtime. Numerical correctness and performance are not newly evaluated here.
- `stdlib/io-write.ly:11–30` supplies borrowed descriptor output. In particular, stdout/stderr can be written by descriptor 1/2; **stderr is not absent**. This is a one-write operation, including short writes and errors, not buffered write-all. Its implementation and `native/write.c` retain arbitrary bytes and lengths. Emitter `ly_print` (`Emission/Compilation.cs:522–541`) uses length-based `fwrite`, newline and flush; on failure it diagnoses and exits. Startup ignores SIGPIPE where available (`631–639`). Output/error policy for a compiler can build on these primitives rather than require a language-level `Console`.
- Native extension is real: foreign signatures are validated in `Check.cs:773–790`; calls require trusted ffi bodies (`6751–6754`); `Emission/Compilation.cs:1100–1185` includes the special synchronous byte-buffer lowering, and declarations are emitted into C and the shared header (`555–559`). This does not automatically make arbitrary C APIs safe: owners, integer widths, buffer lengths and resource cleanup still need an explicit adapter contract.

## 4. Generated data, provenance and runtime packaging

### Unicode

`unicode/README.md:1–25`, `LICENSE.txt`, and `SHA256SUMS` pin Unicode 16.0.0 and identify upstream URLs and roles. The five datasets are upstream property records (`hex or hex range ; property`), UnicodeData semicolon fields, derived normalization properties/composition exclusions, and normalization test vectors. Headers and representative records were inspected; all file hashes were checked. The normalization test vectors are validation input, not compiler runtime data.

`tools/generate_source_properties.py` reads Default_Ignorable_Code_Point, Bidi_Control and Cc data, applies explicit scanner exceptions, and emits `compiler/Common/SourceRules.Data.cs`. `tools/generate_identifier_properties.py` reads XID_Start/XID_Continue, canonical decomposition/combining classes and Full_Composition_Exclusion, emitting `compiler/Common/IdentifierRules.Data.cs`. The executable consumers were read in full. Generated table declarations/shape and boundaries were inspected, not every mapping's semantic truth. Fixed data can be translated to Lyric static arrays; retain version/provenance and do not substitute the host's current Unicode database. Regeneration scripts may stay external.

### Ryu

The three table files cite upstream Ryu revision `4c0618b0e44f7ef027ebae05d2cc7812048f7c8f`, licenses, and local importers. Schemas are u64 factors for f32, low/high u64 pairs for f64, and offsets/minimum blocks/triple-limb factors for precision formatting. Declaration shapes, representative entries and ends were inspected alongside all consuming handwritten sources. Supplemental complete reads of `third_party/ryu/tools/import_{f32,f64,precision}_tables.py` show local pinned-header input, SHA checks and deterministic extraction/derivation. They do not fetch at invocation. The importer verification assertions were **read, not executed**; upstream headers and all table constants were not independently validated.

Only the source subtree is in the assigned Ryu inventory. `PROVENANCE.md:1–130` was additionally consulted for origin/context; its long history and numerical campaign are not a new audit of those experiments. The importer and header provenance describe the regeneration dependency, not a runtime dependency on Python or upstream C Ryu.

### Native/runtime requirements and packaging

`compiler/Lyric.csproj:1–38` targets .NET 10/C# 14 with no package references and copies stdlib `.ly` sources, native `.c` adapters, Ryu `.ly` sources and the Ryu Apache license into output/publish. Ryu sources are placed in `stdlib/ryu`. `compiler/NuGet.Config` clears package sources. .NET and its SDK are bootstrap/reference implementation requirements, not a reason a Lyric compiler must embed a CLR. Generated Unicode tables are compiled C# source today; Ryu is loaded Lyric source from the installed library closure.

The emitted runtime (`Emission/Compilation.cs:160–182`) requires standard C headers, IEEE floating assumptions and rejects fast-math/finite-math-only modes. It uses native allocation/memory operations, stdio, signals and math support. Bundled `native/*.c` adapters additionally require POSIX (`unistd`, descriptors, `dirent`, errno, `open/read/write/close/opendir/readdir/closedir`). The current distribution is not demonstrated to be a portable non-POSIX implementation. The generated header must match the adapter ABI. These dependencies remain whether the frontend is C# or Lyric.

## 5. Complete tooling disposition

Every file below has an individual ledger row. None is invoked by `Driver/Program.cs` as part of normal compilation:

| Group | Observed role and dependencies | Self-host boundary |
|---|---|---|
| `Makefile` | Reference build/test, PEG and book targets; .NET, Python, Node/npm, Pandoc/publication helpers, Poppler `pdftotext`, PyMuPDF, shell filesystem commands as selected by target | May remain external; targets do not prove tests passed |
| `emit-c`, `run` | Python launch/build wrappers; both invoke dotnet build before the reference DLL; `run` adds cc and executes result | Bootstrap convenience; D5 limits `run` parity |
| `lyric-grammar.peg` | Canonical grammar input for teaching/cross-check tooling | Compiler parser behavior must match its own acceptance contract; production does not load PEG at runtime |
| `scripts/print-book.cjs`, `print-sidebars.lua`, `publication-links.lua` | Publication-only browser/PDF and Pandoc AST transformations; Node/Playwright/Chrome for PDF path | External documentation tools |
| `tools/spin01.py` … `spin15.py`, `spin21.py` | Walkthrough regression harnesses; compiler subprocess/JSON/text, temp files, and later cc/user executable invocations | External test harnesses, read only in this audit |
| `tools/peg/*` | Peggy/Node grammar conversion and harness, checked npm lock graph, cases; reference lexer subprocess for cross-checking | External parser development tool; no compiler npm dependency |
| `tools/common-diagrams/*` | JSON plans, Python migrations/generation/tests, shell regeneration; separate SDK Roslyn extractor, Git history and Graphviz SVG output | External documentation pipeline; compiler does not depend on Roslyn/Graphviz |
| `tools/probes/*` | C# model probes and Python temporary-project wrappers using SDK assemblies/source links; tuple-emission also compiles C | External development validation, not application reflection/runtime dependency |
| Unicode generators | Offline committed data to generated C# tables | External bootstrap regeneration; table semantics belong in compiler |

The diagram JSON plans were read completely, including chapter hashes/review anchors, rather than being dismissed by filename. Probe bodies were read completely; their assertions are not reported as passing. Package lockfiles and project files describe dependencies without establishing local availability or reproducible installation on a fresh machine.

## 6. Supplementary source coverage (outside the 103-file subtotal)

| Path | Extent and purpose |
|---|---|
| `compiler/Driver/Program.cs` | Complete 1–432; CLI, JSON inspection, native process/publication lifetime |
| `compiler/Source/ProgramLoading.cs` | Complete file; module closure, path policy, discovery/sorting and read boundary |
| `compiler/Source/SourceFile.cs` | Complete file; strict decode/scanning and inspection JSON |
| `compiler/Source/SourceRules.cs` | Complete file; source-property consumer |
| `compiler/Unicode/IdentifierRules.cs` | Complete file; XID and NFC executable algorithm |
| `compiler/Lyric.csproj`, `compiler/NuGet.Config` | Complete files; SDK and distribution boundary |
| `compiler/Common/SourceRules.Data.cs` | Complete short range-table file viewed; generated-data role, no independent derivation proof |
| `compiler/Common/IdentifierRules.Data.cs` | Data-boundary inspection: declarations, representative boundaries and consumer/generator; not a complete mapping audit |
| `compiler/Common/SemanticModel.cs` | Selected 65–120; complete BuiltinKind enum and adjacent array operation set only |
| `compiler/Semantics/Check.cs` | Selected 745–810, 830–987, 6740–6765 and boundary searches; foreign declarations, full builtin registration, trusted-ffi call restriction; not the complete checker |
| `compiler/Emission/Compilation.cs` | Selected 510–680, 1100–1185 and boundary searches at includes/native names/signatures; startup/output/FFI lowering; not the complete emitter |
| `third_party/ryu/tools/import_f32_tables.py`, `import_f64_tables.py`, `import_precision_tables.py` | Complete files; local pinned-input generation/schema, not executed |
| `third_party/ryu/PROVENANCE.md` | Partial, including initial 1–130; origin/regeneration context only, not its entire campaign history |

The ledger intentionally contains exactly the non-compiler manifest set, with no duplicate supplemental rows. Control documents (`README.md`, `files.tsv`, `driver-source.md`) were also read. Large compiler-functionality files remain owned by the separate review; keyword searches here establish only the stated boundary anchors.

### Correction record — dictionary evidence

The initial submission incorrectly described `dict.ly` as owned parallel arrays with linear lookup. That description is withdrawn. A fresh complete read of all 86 lines and the supporting `relations-hash-index.ly` / `relations-array-list.ly` bodies confirms the ownership, indexed lookup and nullable-entry API described in §3. The initial report contained no separate optional-value-return claim; such an interpretation is also explicitly excluded by the corrected API description. Searching this report for dictionary, parallel-array, linear, optional, complexity and synthesis claims found the false §3 paragraph; the final synthesis did not contain a separate simple-dictionary complexity claim. Any downstream synthesis based on the withdrawn description must likewise be corrected; no shared parent artifacts were edited here.

The current file and `git show 00b23a7:stdlib/dict.ly` are byte-identical, both SHA-256 `9445a233bd3248aa80fd5f7a27d2bb5abd800df5f650bbdad5959ba934551077`, matching `files.tsv` and this audit's coverage ledger. Thus this was an interpretation/synthesis failure, not a different baseline or hash mismatch. The source had been read, but the report substituted an unsupported implementation description; the final checks of identity and selected anchors did not catch it. No more specific cause is established. Complete-read coverage does not prove an accurate summary. The dictionary ledger row now records this correction without changing its valid file hash or read extent. Coverage totals are unchanged; no tests or performance measurements were run. The process/startup/filesystem boundary findings do not depend on the withdrawn dictionary claim.

## 7. Decision boundary and follow-up evidence (not executed work)

The smallest explicit decision is whether stage one preserves only `--emit-c`/check semantics behind an external launcher, or replaces the full CLI. For full CLI parity, D1–D3 need an agreed host-service contract; D4 needs pure algorithm/data ports and inspection/diagnostic compatibility. C/native adapters can remain trusted support while Lyric owns compiler logic. Do not accidentally equate “self-hosted frontend” with “no C, OS, shell tooling or external C compiler anywhere.”

A later authorized verification could cover: argv and status; compiler-relative stdlib under changed cwd; ordered multi-module discovery; malformed UTF-8/CRLF/non-BMP spans; Unicode vectors/version; diagnostics escaping and all-or-nothing Unicode inspection; short writes/error ownership; failed cc preserving an existing executable; successful replacement; both-pipe saturation; cleanup failures; and `run` versus native-driver linking. These are proposed evidence gaps, not tests run or requirements silently added by this review.

**Lesson:** distinguish host mechanisms from algorithms and development tools. The source demonstrates a narrow real host boundary (process, filesystem, startup/exit), a substantial already-shipped pure Lyric library, and versioned data that can remain generated externally. Unsupported shipped behavior is established from closed builtin/startup/native implementations, not from failure to find a familiar API spelling.
