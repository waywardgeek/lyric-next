# Lyric Language Specification

**Draft 4 — reviewed reconstruction, with approved safety and library upgrades.**

This document specifies the current Lyric design. It consolidates the main rules and former appendices into one reading order; subsequent approved upgrades are integrated with their affected contracts. The [canonical specification](lyric-language-spec.md) is the current editing target. [Reviews and provenance](reviews/README.md) describe the retained comparisons and how to retrieve the historical reconstruction record from Git.

## Contents

- [1. Purpose, status, and design principles](#1-purpose-status-and-design-principles)
- [2. Source organization and declaration identity](#2-source-organization-and-declaration-identity)
- [3. Lexical structure, expressions, and parsing](#3-lexical-structure-expressions-and-parsing)
- [4. Types and data declarations](#4-types-and-data-declarations)
- [5. Bindings, arrays, and storage references](#5-bindings-arrays-and-storage-references)
- [6. Functions, generics, closures, and generators](#6-functions-generics-closures-and-generators)
- [7. Control flow and patterns](#7-control-flow-and-patterns)
- [8. Results, Status, and checked failures](#8-results-status-and-checked-failures)
- [9. Maintained relationships](#9-maintained-relationships)
- [10. Construction and mutation](#10-construction-and-mutation)
- [11. Lifetime policies and generated destruction](#11-lifetime-policies-and-generated-destruction)
- [12. Static safety and relationship iteration](#12-static-safety-and-relationship-iteration)
- [13. Interfaces, capabilities, and implementation bindings](#13-interfaces-capabilities-and-implementation-bindings)
- [14. Numeric operations and conversions](#14-numeric-operations-and-conversions)
- [15. Concurrency, class access, and storage](#15-concurrency-class-access-and-storage)
- [16. Standard-library contracts](#16-standard-library-contracts)
- [17. Compiler and toolchain](#17-compiler-and-toolchain)
- [18. Conformance and evidence](#18-conformance-and-evidence)
- [19. Unresolved decisions](#19-unresolved-decisions)

## 1. Purpose, status, and design principles

Lyric is a typed systems language built around explicit relationships, generated destruction, and readable programs. It is intended to be straightforward for AI collaborators to write and for humans to review. Its compiler should enforce mechanical invariants rather than ask programmers to recover them by convention. No garbage collector is introduced.

This is a design specification, not a description of a completed compiler or a proof of memory safety. Unless marked **Proposal**, **Open**, or **Deferred**, its rules describe the current intended language. Examples state contracts, not successful parser/compiler tests. Historical implementation behavior is evidence to examine, not permission to accept an unsafe construct.

The [PEG draft](lyric-grammar.peg) and [grammar review](grammar-review.md) accompany this document. PEG parsing, generic-first priority, and the concrete D1–D5 recommendations are adopted. Their explicitly unresolved details and D6 remain open. The grammar is a review dialect, not generator-ready input. Section 19 indexes unresolved contracts; their detailed boundaries remain beside the affected rules.

### Keep it simple

KISS is a requirement. Prefer an ordinary function, class, or relation over a new category or special case. A feature earns its place by solving a demonstrated problem. Fewer lines of syntax are not a simplification if they introduce more hidden rules.

The compiler must not accept unsupported features and emit placeholders. It should explain errors in terms of source declarations, not require the programmer to decipher generated C.

### Make relationships explicit

Shared declarations define types, stored state, relationships, and externally callable operations. Functional units implement those same declarations. They do not introduce wrappers, service bags, or duplicate mutable state merely to connect the program.

Constructors receive their owning parents and establish both ends of their relationships before returning. Relationship mutations maintain both ends. Refusal leaves the graph unchanged. Children navigate to services through their actual parents.

An object can have several owning parents. One authoritative home for a fact does not mean one parent per object.

### Make lifetime behavior predictable

- No garbage collector.
- Structural destruction is generated from declarations.
- A class may define a `final` method called before that object's structural destruction.
- Static analysis invalidates local references after calls that may destroy objects of their class.
- Ordinary generators grant no special deletion permission. Deletion-tolerant traversal is deferred; there is no `safe` generator modifier.
- Borrowed storage remains allocated, at a stable address, and valid for its referenced type until the borrow is no longer needed; potentially invalidating operations are rejected across a still-needed borrow.
- Indexing is bounds checked by default.

A `value class` uses reference counting. An ordinary `class` uses explicit/cascading destruction. A `create_only class` retains its instances until process termination and has no destruction or reference counting. The declaration states the lifetime policy; the compiler does not discover or change it by searching for owning relations. Value-like holders do not require backlinks solely for reclamation; this is not an excuse to omit relationships between components.

### Distinguish design from evidence

Self-hosting is useful evidence of capability, not proof of correctness or memory safety. A safe compiler must reject invalid programs as reliably as it runs valid ones. The compiler's own object model should demonstrate the discipline it implements.

### Provenance and deliberate exclusions

The original reference, original full specification, and multi-class interface redesign are preserved unchanged in `background/`. Earlier reconciliation drafts, frozen sources, and verification receipts are preserved in Git history at commit `d2cf0c0`. Their historical alternatives do not compete with the current rules.

The current design deliberately uses ordinary constructors instead of attach clauses, explicit `value class` instead of inferred lifetime policy or a root modifier, visible interface requirements instead of privileged hidden Collection contracts, and `ref` instead of a second view type. It does not impose an immutable-only restriction on counted values. There is no new declaration-file extension, manual application structural destructor, finalization-view type, or broad effect-annotation language.

The original implementation's admitted unchecked casts, stale references after destruction, and placeholder-supported constructs are not compatibility requirements. Nor are its performance claims established properties of this design. Parser, runtime, safety, and performance claims require their own evidence (Section 18).

## 2. Source organization and declaration identity

Lyric source uses `.ly` exclusively. There is no separate declaration-only source extension or extension-specific language mode. The former `.lyric` design-artifact functionality belongs to the separate Lyre tool, not the Lyric compiler. Ordinary declarations and separately supplied bodies remain supported in `.ly` files under the matching rules below; no `implement` keyword is introduced.

A module is a directory/import unit. A package is a logical naming and privacy identity, declared by one file-wide `package` header before imports and declarations; omission selects `main`. Comments may precede the header. A package may span modules, and one module may contain files in several packages. Dotted package names do not grant parent/child privileges. Declaration and file order do not affect meaning.

Directory input includes every immediate `.ly` file, not recursive subdirectories. Quoted imports load the immediate `.ly` files of the named module, continuing to the transitive closure and loading each normalized module directory once. Import paths are relative to the selected program root, not the importing file or process working directory. Single-file input loads that file and its explicit import closure, not adjacent scratch files; its parent directory is the import root. There is no manifest or dependency downloader in this contract. Declaration cycles are legal: collect declarations before checking bodies. Loading is not visibility.

Small programs may keep declarations and bodies in one file. Larger programs use shared declarations and functional implementations of those declarations:

```text
common/model.ly
parser/parser.ly
checker/checker.ly
application/main.ly
```

Files in these modules may declare the same logical package. Common owns shared declarations by architectural convention; functional files import that declaration module and supply bodies using ordinary names, such as `func Node.parse(...)`. Declaration and body identify one callable, not an extension object, duplicate storage, or forwarding wrapper. Package-private access still requires module availability: the declaring module must be the referring file's own module or a direct import of that file.

Same-package class declarations contribute to one canonical class identity and layout. Every contribution must agree on reference-counted ownership: either all declare `class`, or all declare `value class`. Mixing these headers is an error regardless of discovery order. There is no `partial`, `extend`, primary-introducer category, or last-wins rule. Duplicate fields and conflicting members are errors. Each contribution retains its own source and access requirements. An available class does not expose members from an unavailable contribution. Whole-object initialization and destruction nevertheless include all fields; privacy does not remove storage or cleanup obligations. Cross-package contributions are not permitted.

Implementation matching uses the resolved package, declaring type/interface where applicable, callable name, and generic parameter/signature contract. Parameter and return types, reference modes, generic arity and constraints, instance/static status must agree after resolving names and corresponding type parameters. A separate body must use exactly the declared parameter names in the same order, with matching types and reference modes; declaration and body bindings also obey the duplicate-name and no-shadowing rules. The `self` receiver role must remain explicit and agree. A differently spelled but equivalent alias does not create a different type. Signature mismatch is a diagnostic, not a new overload silently invented to satisfy the declaration. Every ordinary callable declaration requires exactly one body, even when unused; missing and duplicate implementations are errors. A bodyless declaration is not an external implementation escape. A body included directly with its declaration counts as that implementation. Interface abstract requirements and defaults follow their own satisfaction rules, rather than requiring a body for an abstract slot in the declaring package.

The architectural requirement remains that Common supplies shared vocabulary, state, relationships, and callable declarations; functional units consume those declarations rather than each other's implementation internals; application code composes the program. Package privacy alone does not enforce this internal dependency discipline. Any compiler/tooling check of Common-versus-functional-unit dependencies needs its own explicit contract; directory organization is not evidence that such a check exists.

The standard library's public exports are automatically available through unqualified global lookup in every package. No explicit `import std` or `std.` accessor is required. Private standard-library implementation names are not exported. These are ordinary visible declarations: the no-shadowing and ambiguity rules apply, and automatic availability does not create duplicate declaration identities. An incremental compiler must state which library operations it implements; automatic visibility is not permission to silently accept an unimplemented operation.

Names are private to their package unless marked `pub`. Imports are file-local and name modules, not packages. Availability is nontransitive: importing A does not expose B merely because A imports B. Cross-package access requires qualification and `pub` as well as module availability. Same-package names may be unqualified. Aliases are file-local spelling conveniences; they neither import modules nor grant access:

```lyric
package application
import "common"
alias logical.network as net
```

If `common` supplies a public `Net` in package `logical.network`, the file can name `logical.network.Net` or `net.Net`. A package competes with lexical names as a qualifier only when at least one of its source modules is available to the referring file: its own module, a directly imported module, or an automatically available standard-library module. Merely loading a package elsewhere in the program does not reserve its name in this file. A visible package qualifier that also names a lexical declaration is ambiguous and is rejected. Unknown, duplicate, or ambiguous qualifiers are diagnosed; the compiler does not guess a shortest unique prefix. After recognizing a visible package qualifier, inaccessible or private members are rejected, not reinterpreted as object receivers. Aliases use this same availability rule. There are no re-exports.

A bodyless concrete declaration ending in `;` is not an implemented empty `{}` body. The implementation must be in the same package and have access to the declaration module. Callers import the declaration module, not the implementation module; some input/import path must still load that body into the program.

Directory executable input selects `main` in package `main`. Single-file executable input selects `main` in that file's package. Entry must have the ordinary zero-argument, unit-result main signature. The native `lyric INPUT [-o OUTPUT]` command produces an executable without running it. Without `-o`, file input uses its path with the final suffix removed (`foo.ly` becomes `foo`); directory input uses `a.out`. Explicit `-o` overrides either default. Check and inspection commands remain separate; compiler construction requires the SDK, while the framework-dependent command requires the runtime and a C toolchain.

## 3. Lexical structure, expressions, and parsing

This section defines the lexical and expression baseline. Detailed value, numeric, reference, and cleanup semantics follow in their respective sections.

### Names, statements, and declaration spelling

Identifiers are case-sensitive. Capitalization does not determine visibility, type variables, or pattern meaning. A name must resolve to an actual declaration; unknown names are not inferred type variables.

Newlines terminate statements except inside parentheses and square brackets. Wrap a continued expression in parentheses; an operator at the end of a line does not introduce implicit continuation. Declaration clauses remain on the same logical line. Braces delimit blocks; semicolons may explicitly separate statements on one line. There is no backslash line continuation. The nearest unmatched delimiter controls newline handling: parentheses, square brackets, and interpolation-expression openings suppress ordinary newlines; nested block/record/dictionary braces restore significant newlines until they close.

`func` declares functions; `fn(T) -> U` spells callable types. Parameters and return values are typed; omission of a return type means `unit`. Local binding types may be inferred. Generic variables must be declared explicitly as in `func identity<T>(value: T) -> T`; they are never inferred from capitalization or a misspelled type name. `let`, `var`, and `ref` have the storage semantics in Section 5. `mut` and `let mut` are not alternate spellings.

### Library and example naming convention

Lyric libraries and published teaching examples are expected to use the following naming convention. This is a source-style standard, not a compiler-enforced restriction on otherwise valid identifiers:

- Use `PascalCase` for types and enum variants: `File`, `WriteProgress`, `StatusCode`, `Ok`, `Err`, and `InvalidArgument`.
- Use `snake_case` for functions, methods, variables, parameters, and fields: `make_path`, `write_all`, `global_path`, `bytes_written`, and `exponent_field`.
- Use lowercase package names, with dots separating package-name components where appropriate: `std` and `std.io`.

These conventions do not determine visibility or semantic meaning, change identifier matching, or restrict the permitted Unicode identifiers. Informal examples may use other naming styles; when incorporating them into libraries or published teaching, normalize their names to this convention consistently. The convention is not a requirement to rename established external APIs or retroactively rewrite historical examples.

### Tokens and literals

Source text is UTF-8; malformed UTF-8 is a source diagnostic, not silently replaced or interpreted using the host locale. An identifier begins with a Unicode XID_Start character or underscore and continues with Unicode XID_Continue characters or underscore. Standalone `_` is discard/wildcard, not an ordinary binding name. Identifier spelling must already be NFC-normalized. Reject a non-NFC spelling with a diagnostic suggesting the NFC form; do not silently rewrite it.

NFC (Normalization Form C) is an identifier-security rule separate from strict UTF-8 decoding. Each Unicode scalar has one valid UTF-8 encoding; overlong encodings are invalid. However, canonically equivalent scalar sequences can display identically: U+00E9 (e with acute) and U+0065 followed by U+0301 (e plus combining acute) are both valid UTF-8 text. Requiring NFC prevents those equivalent spellings from introducing distinct identifier identities. Rejecting rather than silently normalizing makes the discrepancy visible to the author.

These protections are layered, not a guarantee of visually unique names or complete protection against source impersonation. NFC does not equate Latin and Cyrillic lookalikes, or ASCII uppercase `I` and lowercase `l`; fonts can make even ASCII names indistinguishable. The source-wide exclusions below separately reject literal bidi controls and default-ignorable characters. XID membership determines identifier eligibility, not visual distinguishability. Confusable-name analysis and editor display aids are separate defenses, not guarantees supplied by NFC or by human or LLM review.

Names remain case-sensitive and match exactly after this validity check. There is no case folding, compatibility normalization, transliteration, or fuzzy matching. Keywords retain their exact ASCII spellings and are recognized as complete words, not prefixes of longer Unicode identifiers. The hard/contextual keyword split below is adopted; the no-shadowing rule in Section 5 applies to visible builtin names too.

```lyric
let café = "coffee"
let 温度 = 20
let Δtime = 0.1
```

Visually similar characters from different scripts remain distinct. When a name diagnostic would otherwise be ambiguous, it must expose the relevant Unicode code points as well as the spelling and source location. A mixed-script or confusable-name warning may assist users but does not merge identifiers or impose an unapproved script restriction.

XID membership and NFC validation must use one explicitly pinned Unicode data version for the language/toolchain release, including dependencies in a compilation. The compiler must report that version; host-library upgrades cannot silently change the accepted identifier set. The initial toolchain pins Unicode 16.0.0. This specifies requirements, not a normalization or character-classification algorithm.

These identifier rules do not normalize string contents, backtick-symbol names, or runtime sym(string) input. Symbols retain their literal/runtime text semantics. Numeric literal digits remain ASCII under the existing literal grammar; Unicode identifier continuations do not add Unicode numeric-literal spellings.

### Visible source characters

Literal source characters with Unicode Default_Ignorable_Code_Point or Bidi_Control properties are forbidden everywhere, including identifiers, comments, ordinary/interpolated strings, raw triple strings, and backtick-symbol literals. Literal control characters (General_Category Cc) are also forbidden except horizontal tab U+0009, line feed U+000A, and carriage return U+000D only as part of a CRLF line ending. LF and CRLF are accepted line endings; a lone CR is a source diagnostic. Ordinary space U+0020 remains permitted. These exceptions do not allow tabs or line endings inside identifiers or relax a literal's existing newline restrictions. A literal byte-order mark U+FEFF is rejected, including at the start of a source file; it is default-ignorable, not an invisible source prefix.

Identifier characters must pass these exclusions in addition to XID membership and NFC validation. Identifiers cannot contain escape sequences to bypass the exclusions. The checks use the same pinned Unicode version as identifier classification. Validate source text even where a comment or raw-literal scanner would otherwise skip its contents; do not silently delete prohibited characters.

Combining marks are not rejected merely because they combine with another character; they remain subject to XID/NFC and the prohibited-property rules. Arabic and Hebrew letters remain allowed. Their natural directionality is distinct from explicit bidi control characters; this rule does not guarantee left-to-right display or eliminate visible cross-script confusables.

A diagnostic identifies the source location and renders the prohibited character as a code point or visible escape, with its name/property where available. Diagnostic excerpts must escape prohibited controls rather than reproduce their display effects. Source validation is not a promise that arbitrary runtime text is safe to print unescaped.

String data may contain these characters when constructed through explicit escapes. This restriction is on literal source text, not the set of byte-string values or external input. Raw triple strings and backtick literals retain their adopted raw-content rules and cannot hide literal forbidden characters; use an ordinary escaped string, concatenation, or sym(escaped_string) when such data is needed.

The literal forms are:

| Kind | Form | Meaning |
|---|---|---|
| Integer | `42`, `1_000` | Decimal integer; default `i32` when context does not select another representable type |
| Float | `1.5` | Default `f64`; `1.` is not a float literal |
| Byte character | `'a'`, `'\n'`, `'\xFF'` | A `u8` byte |
| String | `"hello"` | Byte string, normally UTF-8 text |
| Triple string | `"""..."""` | Preserves internal newlines and trims boundary whitespace, retaining the original baseline |
| Interpolated string | `f"value={value:options}"` | Optional literal format suffix; produces a byte-string value. `{{` and `}}` escape braces. See the typed formatting contract below. |
| Symbol | `` `name` `` | Equivalent to `sym("name")` |
| Boolean | `true`, `false` | Boolean values |
| Absence | `null` | Optional absence; needs a nullable target type |

Supported byte escapes are `\n`, `\r`, `\t`, `\\`, `\'`, `\"`, `\0`, and `\xHH`.

Ordinary strings and f-string text additionally accept `\u{HEX}`, where HEX is one to six ASCII hexadecimal digits, with no sign, separators, or whitespace. The value must be a Unicode scalar in U+0000 through U+10FFFF, excluding surrogates U+D800 through U+DFFF. Append its UTF-8 encoding to the string value. Empty, oversized, malformed, surrogate, or out-of-range escapes are diagnostics. Uppercase and lowercase hexadecimal digits are accepted.

Unicode escapes do not occur in identifiers, comments, byte-character literals, or the raw triple/backtick literal forms. Byte-character literals retain the existing byte escapes and u8 contract. Within f-string text, recognize the Unicode escape as a whole: its braces are not interpolation delimiters. Decoded characters are data, not recursively scanned source; an escaped quote, brace, backslash, or bidi control cannot change the surrounding source grammar. Existing byte escapes may still construct arbitrary byte values and do not imply that every resulting byte string is valid UTF-8.

```lyric
let zero_width_space = "\u{200B}"
let right_to_left_override = "\u{202E}"
let special_symbol = sym("name\u{200B}")
// A literal U+200B or U+202E here would be rejected, even in a comment.
```

Numeric type suffixes are part of the lexed literal token, recognized without parser or name-resolution feedback. Decimal integers accept `u8`, `u16`, `u32`, `u64`, `i8`, `i16`, `i32`, or `i64`: `123u16` is one integer-literal token with explicit type u16. Floating-point literals accept `f32` or `f64`; both `1.5f32` and `123f32` are single floating-point literal tokens. Suffixes are exact lowercase ASCII spellings, directly adjacent to the digits with no separating underscore or whitespace. A decimal-point literal cannot take an integer suffix.

After the numeric spelling and optional suffix, a Unicode identifier-continuation character (including underscore) is a lexical error, not the start of an adjacent identifier. Thus `123u16name`, `123u128`, `123abc`, `123_u16`, and `1.5u16` are malformed numeric literals; the lexer must not accept a valid prefix and split off the rest. Whitespace can separate a literal from an identifier. Signs remain separate operator tokens: `-128i8` consists of `-` and `128i8`. The lexer preserves the magnitude and explicit suffix without imposing the signed positive-value limit; semantic checking handles representability and the signed-minimum case. A suffix fixes the literal type rather than inviting contextual inference of a different type.

Numeric base prefixes and exponent notation remain outside the initial grammar. Adding suffixes does not implicitly add those forms.

F-string interpolation accepts expressions, not a second restricted expression language. Nested braces belonging to an expression must be parsed correctly. Evaluation follows ordinary left-to-right expression order. Invalid escapes and unterminated literals are diagnostics, not malformed runtime strings.

Line comments begin with `//`; block comments are outside the initial language. Comments do not erase the statement-terminating newline. Nested delimiter/newline behavior follows D5 below.

### Precedence

Integer bitwise operators bind more tightly than comparisons: `a & 1 == 0` means `(a & 1) == 0`. Lowest precedence is first.

| Level | Operators |
|---|---|
| 1 | `\|\|` |
| 2 | `&&` |
| 3 | `==`, `!=` |
| 4 | `<`, `<=`, `>`, `>=` |
| 5 | bitwise `\|` |
| 6 | `^` |
| 7 | `&` |
| 8 | `<<`, `>>` |
| 9 | `+`, `-`, `!+`, `!-` |
| 10 | `*`, `/`, `%`, `!*` |
| 11 | unary `-`, `!-`, `!`; `~` when explicitly implemented |
| 12 | member access, calls, indexing, postfix `!`, postfix `?`, `is`, `as`, `!as` |

Binary arithmetic is left-associative. Logical operators short-circuit. Parentheses override precedence. Assignment is a statement, not a value-producing expression. The exact grammar of postfix casts/tests must disambiguate type expressions from neighboring operators; a precedence table is not a substitute for that grammar.

The compound assignments are `+=`, `-=`, `*=`, `/=`, plus explicit wrapping `!+=`, `!-=`, and `!*=`. Additional bitwise and remainder compound assignments are specified extensions, not silently accepted placeholders. Every compound assignment evaluates its destination once and preserves lifetime checks across evaluation of its right side. Wrapping forms follow Section 14's modular arithmetic rules.

### Indexing, slicing, and tuple access

```lyric
items[index]
items[low:high]
items[low:]
items[:high]
items[:]
pair.0
let (left, right) = pair
```

Slice endpoints are half-open: low is included, high excluded. Missing low means zero; missing high means current length. Invalid indices or ranges fail a checked bounds operation. An empty range is valid. Strings support the same byte-range forms.

These forms define selection. Ordinary array slices produce independent array values; `ref array[low:high]` borrows a fixed-length window, as specified in Section 5. Borrowed windows require stable backing storage throughout their usable lifetime and bounds-check accesses within their fixed length. String is [u8]; writable byte/range borrows require mutable storage and obey the same array value and stable-borrow rules.

### PEG parsing contract

Lyric uses a normative PEG grammar specifying its syntax and ordered parsing choices. Ordered alternatives are attempted in written order; the first syntactically successful alternative wins. Generic syntax is attempted before comparison syntax. Later name-resolution or type-checking failure does not cause the parser to reinterpret that successful syntax choice.

PEG supplies an inspectable recursive-descent roadmap. The implementation may execute, generate, or directly follow that grammar; a particular parser generator and a packrat/memoization strategy are not selected yet. A manually written parser must preserve the PEG's ordered choices, lookahead, and backtracking behavior rather than independently redefine the syntax. LLM assistance reduces maintenance cost but does not replace the grammar contract or conformance tests.

The grammar specifies lexical boundaries, declaration and expression forms, precedence/associativity, and newline handling. It must distinguish prefix/infix wrapping operators, !as from unwrap-plus-cast syntax, generic angle brackets from comparisons, unit expressions from calls, and labeled interface bindings. Prose specifies name resolution, type compatibility, lifetime/effect checks, and other semantic constraints that syntax grammar alone does not establish.

Within type-argument and binding-argument lists, `>>` supplies two closing `>` characters. The lexer still emits one shift token. The parser preserves source positions and restores its complete token-view position after a failed speculative parse; outside closing-angle context, `>>` remains one shift operator. A `>=` token is not split: separate a closing angle from a following `=`.

The parser implements the grammar rather than silently defining additional language rules. Maintain accepted and rejected conformance examples tied to grammar rules, including ambiguous-looking boundaries and useful source diagnostics. Update the grammar, explanatory prose, and corresponding tests together when syntax changes. The existence of handwritten parser code is not a substitute for the normative grammar, and a grammar document alone is not proof of parser conformance.

The active consolidated syntax draft is [lyric-grammar.peg](lyric-grammar.peg), with [grammar-review.md](grammar-review.md) documenting lexical conventions, remaining proposed syntax choices, coverage gaps, and example expectations. Generic-first ordering and the concrete D1–D5 rules are approved; explicitly unresolved details and D6 are not approved merely by appearing in the grammar. Historical grammar receipts, the superseded EBNF draft, and its review are preserved in Git history at commit `d2cf0c0`. Their structural checks do not establish parser conformance, and receipts apply only to their recorded revisions. The developer checker in [tools/peg](tools/peg/README.md) now executes the syntax grammar through Peggy using the real lexer. Its representative fixtures are executable evidence, not exhaustive conformance or a completed hand-written compiler parser.

### Adopted syntax rules and remaining decisions

The concrete recommendations in D1–D5 below are adopted. Explicitly open details remain decisions, and D6 remains a proposal. The detailed rules and G01–G60 example expectations are in [grammar-review.md](grammar-review.md); grammar productions alone do not approve additional semantics.

- **D1 — identifiers and keywords.** UTF-8/XID identifiers, required NFC, case sensitivity, ASCII keyword spellings, and standalone `_` are adopted. Hard words are `func class struct enum interface relation destructor import impl as is type where owns refs ref self from true false null pub let var if else for in while match return break continue yield extends`. They cannot be ordinary identifiers. `value`, `final`, `safe`, `field`, `gen`, and `fn` are contextual in their documented syntactic positions and ordinary names elsewhere. The old exceptions permitting hard keywords as identifiers are not retained. The initial Unicode data version is 16.0.0. Name shadowing is prohibited under Section 5.
- **D2 — literal edges.** Numeric underscores occur singly between digits, never leading, trailing, or consecutive. Ordinary strings exclude raw newlines. Triple strings contain raw text through the first closing triple quote, with no escape processing; trim only leading/trailing ASCII whitespace (U+0009–U+000D and U+0020), not internal indentation. Source-wide character validation precedes trimming, so prohibited controls cannot be hidden in trimmed text. Backtick symbols contain raw text without escapes or boundary trimming; empty symbols denote the canonical interned empty byte string. Unknown punctuation is a lexical diagnostic. Triple f-strings are not included. Ordinary-string Unicode escapes and source-character exclusions remain as specified above.
- **D3 — generic priority and header/body braces.** Generic-first parsing is adopted. Direct record/dictionary literals are excluded from unparenthesized `if`, `while`, `for ... in`, `match`, and guard headers. Parentheses and call arguments restore ordinary expressions: `match (Point { x: 1, y: 2 }) { ... }`. A body brace cannot be consumed as a direct header literal.
- **D4 — cast boundaries.** `x as u32 | y` means `(x as u32) | y`; a union target is grouped as `x as (A | B)`. `x as T?` names optional T, while `(x as T)?` applies propagation to a result-producing expression if its type permits it. A dotted target is a qualified type name; use `(x as T).member` for member access after conversion. These parse forms do not authorize arbitrary class/union casts.
- **D5 — separators and block values.** the nearest unmatched delimiter controls newline handling, so a block within a call has statement newlines. A trailing newline preserves an if/match branch's final expression value; an explicit trailing semicolon discards it. Ordinary function bodies still require explicit non-unit returns, except for the specified success fallthrough of Status and Result<unit> functions. Opening function braces stay on the signature's logical line. `else` may follow newlines but not a separating semicolon. Where requirements use commas; trailing commas are admitted in ordinary lists but not angle lists. CRLF is one logical newline; lone CR is rejected.
- **D6 — references and patterns.** Proposed: prefix `ref` has unary precedence, so `ref a[i]` references indexed storage and `ref a + b` parses as `(ref a) + b`, subject to checking. Bare enum-pattern names resolve by the matched type, with variant precedence over introducing a binding, without capitalization; see Patterns and optionals. They do not perform ordinary value-expression lookup. Explicit borrowed payload patterns are deferred beyond Chapter 15; that chapter implements immutable copied payload bindings. Their syntax remains unspecified; the payload-borrow safety requirements below remain the contract for future support.

Generic-first priority selects a syntactically complete generic angle list followed by a call or member continuation before comparison parsing: `a<b>(c)` is generic syntax; `(a < b) > c` requests comparisons. Later type failure does not trigger reinterpretation. `>>` can supply two generic closing brackets; speculative parsing must restore split tokens and source offsets on failure. The review draft does not split `>=` into a generic close and assignment: use separation in that case. Longest applicable punctuation tokens distinguish wrapping assignment, wrapping negation/subtraction, and contiguous `!as` with a word boundary; `!assert` is not a wrapping cast.

The grammar also leaves explicit coverage choices for read-only-borrow spelling, default/variadic parameters, generic external methods, struct/primitive methods, and historical alternate forms. Dictionary literals are included in the updated syntax draft. Section 19 lists them rather than treating omission as permanent rejection.

## 4. Types and data declarations

### Scalars

The initial scalar types are:

```text
bool
u8 u16 u32 u64
i8 i16 i32 i64
f32 f64
unit
```

Larger widths may be added when needed. Foreign interfaces must specify ABI widths explicitly rather than make ordinary code depend silently on C's integer sizes.

Unsuffixed integer literals default to `i32` unless context determines another representable integer type. Unsuffixed float literals default to `f64`. Explicit numeric suffixes select the type as specified in Section 3; representability is checked semantically. Decimal digits permit single underscores between digits. Hexadecimal, octal, binary, and exponent forms remain outside the initial grammar.

`true`, `false`, and `null` have their usual literal meanings. `nil` is not an alternative spelling.

Strings use double quotes. Byte characters use single quotes. F-strings interpolate expressions, as in `f"count={count}"`. Backticks construct interned symbols, as in `` `name` ``.

Literal syntax is specified in Section 3; numeric conversions and overflow are specified in Section 14. Backend accidents do not define source semantics.

### Strings are byte arrays

`string` is a transparent standard alias for `[u8]`, not a distinct nominal type or a separate immutable object category. String literals construct fresh writable byte-array owners, including when bound with `let`. Ordinary bindings and parameters borrow existing writable array storage; `const ref` restricts mutation through a readonly path. Explicit `copy` creates logically independent storage, including nested arrays of strings. The `string` alias does not change array mutation, equality, or stable-borrow rules.

```lyric
let original = "hello"
let changed = copy original
changed[0] = 'H'
assert_eq(original, "hello")
assert_eq(changed, "Hello")
let bytes: [u8] = original
let text: string = bytes
```

Here `changed` owns an independent copy. `bytes` and `text` are fixed-target aliases of `original`, not additional independent arrays.

Indexing returns u8 and len counts bytes. Runtime values may contain arbitrary bytes, including invalid UTF-8; source-file UTF-8 validation and Unicode-text operations are separate contracts. Explicit references into strings borrow ordinary byte-array storage and must not survive potentially invalidating resize, replacement, or owner destruction.

There is no type-based distinction between string and [u8] for overload selection or capability satisfaction. String-to-bytes and bytes-to-string conversions are ordinary value identity operations, not implicit shared mutable views or encoding conversions. The compatibility helpers string_to_bytes and bytes_to_string have those same value semantics. Explicit borrowing, not a conversion helper, requests shared access to existing storage.

### Unit and absence

`unit` has exactly one value, written `()`, which carries no information. It is the ordinary result type of a function with no declared return type; there is no separate `void` type. Bare `return` or reaching the end of a unit-returning function supplies this value. `null` instead denotes optional absence and is not the unit value.

Empty parentheses in expression position form a unit value. They use the ordinary separate `(` and `)` tokens, not a special two-character token; whitespace between them is permitted. Parentheses following a callable expression remain the call syntax:

```lyric
work()        // call with no arguments
let value = () // unit value
work(())      // call with one unit argument
```

The unit payload need not occupy runtime storage. A containing tagged type such as `Result<unit>` still distinguishes its success and failure alternatives. Section 8 specifies unit success for fallible functions.

### Composite types

```text
T?               optional T
T | U            tagged union
[T]              array
(T, U)           tuple
fn(T) -> U       callable type
gen T            generator result
ref T            borrow of existing T storage that must remain stable and valid
```

A single-element tuple is supported: its type is `(T,)` and its expression is `(value,)`. The trailing comma distinguishes a tuple from grouping: `(value)` is the grouped value, not a one-element tuple, and `(T)` does not introduce a tuple type. Empty parentheses `()` remain the unit value described above. This distinction is syntactic and must not depend on expected types or name resolution.

```lyric
let item: (i32,) = (42,)
let first = item.0       // i32
let grouped = (42)       // i32, not a tuple
let nothing = ()         // unit
// item.1                // rejected: a one-element tuple has only field .0
// grouped.0             // rejected: grouping did not create a tuple
```

The comma keeps grouping unambiguous while allowing tuple-based generic code to represent one component without excluding that arity.

Tuple type identity is structural: two tuple types are identical exactly when they have the same arity and the same ordered component types. Component types retain their own identity rules; two distinct nominal struct types do not become interchangeable merely because they occupy corresponding tuple positions.

Tuple fields use `.0`, `.1`, and so on, with zero-based positions. The selector is a nonnegative ASCII decimal digit sequence, not an expression; no sign, underscore, suffix, or numeric base prefix is accepted. Leading zeros do not change its decimal value. The tuple's statically known arity determines whether the position exists; an out-of-range selector is a compile-time error, not a runtime bounds check. The result has the selected component's type. There is no legacy underscore-prefixed tuple selector.

```lyric
let sample = (42, "hello")
let number = sample.0     // i32
let text = sample.1       // string
// sample.2              // rejected: no third field
let nested = ((1, 2), "label")
let second = nested.0.1   // two tuple-field selections, result i32
let (left, right) = sample
```

Tuple field selection has ordinary member/postfix precedence and evaluates its receiver once. Reading a selected value follows that type's ordinary copy/retention rules. Assignment to a tuple field requires mutable storage; borrowing a field uses the ordinary ref rules and depends on the containing tuple storage remaining stable and valid. Selecting a class-reference component does not clone or deep-freeze its object.

A tuple field selector is not array indexing: `tuple[index]`, including a literal index, is not an alternate tuple-access form. Runtime-indexed heterogeneous tuples are not introduced. Tuple destructuring remains available.

Tuple destructuring in a `let` or `var` declaration introduces new bindings; it does not assign to existing variables. `let` introduces immutable bindings and `var` introduces mutable bindings. Every name must satisfy the ordinary no-shadowing rule, and repeated binding names within the same pattern are rejected. `_` discards a component without introducing a name.

Evaluate the initializer exactly once. Check the tuple pattern against its statically known component shape: each tuple pattern must have the corresponding arity, and nested tuple patterns require tuple components of matching shape. Bindings follow their component types' ordinary copy, ownership, borrow, and cleanup rules; destructuring does not grant permission for a contained borrow to escape. Ignoring a component does not suppress required cleanup.

```lyric
let (x, y) = (1, 2)                  // new immutable bindings
var (a, b) = (3, 4)                  // new mutable bindings
let (_, second) = (5, 6)             // only second is bound
let ((u, v), label) = ((7, 8), "p")  // nested pattern
let (only,) = (9,)                   // one-element tuple pattern
// let (left, right) = (1,)          // rejected: arity mismatch
// let (same, same) = (1, 2)         // rejected: duplicate binding
// let (x, fresh) = (3, 4)           // rejected: x is already visible
```

Names in tuple binding patterns are new bindings, not lookups of existing variables or constants. This decision does not settle name resolution in enum/variant match patterns. Destructuring assignment to existing variables is not part of the Chapter 10 increment; do not infer it from binding syntax.


After a member-access dot, digits form one integer field selector and do not consume a following dot into a floating-point token. Consequently `nested.0.1` means `(nested.0).1`, whereas a numeric literal in expression position such as `1.25` remains a float. This lexical/syntactic boundary is independent of name resolution and whitespace; parsing must not depend on discovering that the receiver happens to be a tuple. Non-tuple receivers with numeric field selectors are rejected by type checking.

Transparent aliases use `type Name = Type`. An alias does not create a second nominal type.

Null is accepted only in nullable positions. Optional wrapping is implicit; unwrapping uses `!` or a checked conditional. No unsafe cast may manufacture an arbitrary live object reference.

Class-handle `==` and `!=` compare object identity, not field contents. Operands must name the same nominal class; either or both may be nullable. A nullable neighboring operand supplies the context for a `null` literal on either side. Two null handles compare equal, and null differs from every live handle. These comparisons observe their evaluated operands without transferring ownership. Ordering comparisons on handles are not defined. In the Chapter 12 increment, comparison does not narrow a nullable variable: a subsequent member access still requires explicit checked `!`. Ordinary link fields still require explicit detachment before endpoint destruction; equality does not establish relationship-aware lifetime safety.


### Structs

Struct instances are values without object identity. Struct types are nominal: each distinct struct declaration introduces a distinct type, even when another declaration has identical field names, field types, and layout. A transparent type alias preserves the original type identity. Structural interface satisfaction does not merge nominal struct identities.

For example, separately declared `Position { x: i32, y: i32 }` and `Velocity { x: i32, y: i32 }` structs are different types; a Position value cannot be assigned to a Velocity binding merely because their fields match. Explicit construction can express an intentional conversion.

```lyric
struct Position { x: i32, y: i32 }
struct Velocity { x: i32, y: i32 }

// In a function body:
let position = Position { x: 1, y: 2 }
// let velocity: Velocity = position  // rejected: distinct nominal types
let velocity = Velocity { x: position.x, y: position.y }
```

Struct fields may contain ordinary values, owned arrays, class handles, and borrowed `ref T` values. A class handle is not a borrowed storage alias and remains subject to its ordinary class lifetime policy and validity rules. A struct containing a borrow, directly or through nested value components, is a **nonescaping borrow-containing value**.

Borrow-containing structs may be constructed as local values, copied locally, and passed to synchronous functions. They must not be returned or stored in globals, object fields, or arrays. These are conservative initial language restrictions even when a particular target might live longer. Wrapping a borrow-containing struct in another struct, tuple, optional, or other value aggregate preserves the restriction; a wrapper cannot hide an escape. Ordinary structs without contained borrows are not subject to this additional restriction.

Copying such a struct copies its contained aliases, not their referents, and does not retain an owner or extend a target's lifetime. The checker must track contained borrows through local copies, nested aggregates, and synchronous calls. Every target must remain allocated, stable, and valid through the last possible use of any contained alias. Calls, array growth, object destruction, and other invalidating operations cannot be followed by a possible use of an invalid contained borrow. Being local is not by itself proof of safety; an unknown reference argument remains potentially stack-backed rather than acquiring an invented owning lifetime.

```lyric
struct BorrowedInt {
    target: ref i32
}

func read(holder: BorrowedInt) -> i32 {
    return holder.target           // copies the referred-to integer, not the borrow
}

func example() -> i32 {
    var number: i32 = 7
    let holder = BorrowedInt { target: ref number }
    let duplicate = copy holder    // copies the wrapper; number is still the referent
    return read(duplicate)         // borrows the wrapper; returns an ordinary integer
}

// Rejected: a borrow-containing struct cannot be returned.
// func escape() -> BorrowedInt {
//     var number: i32 = 7
//     return BorrowedInt { target: ref number }
// }
```

Passing a struct by `ref`, using a reference receiver, and borrowing a field also remain subject to the ordinary stable-storage rules. Supporting borrow-containing structs requires aggregate-aware escape and invalidation analysis; scalar-reference support alone does not establish this behavior.

A simple struct declaration is:

```lyric
struct Point {
    x: f64
    y: f64
}
```

Ordinary struct bindings and parameters borrow existing struct storage by default; fresh construction and explicit `copy` results own their storage. Explicit copying recursively copies the fields, but reference-valued fields retain the same referents and do not extend their lifetimes. Writable reference parameters may also use the explicit `ref` spelling in the type, with an explicit reference expression at the call site:

```lyric
func translate(point: ref Point, dx: f64) {
    point.x = point.x + dx
}
translate(ref p, 3.0)
```

Structs may have methods without acquiring object identity, class allocation, or an object lifetime. An instance method's unannotated `self` has the enclosing struct type and follows the ordinary aggregate-parameter default: it borrows mutable caller storage, rather than copying the struct. Changes through `self` affect that storage. This is a storage borrow, not a class handle, and obeys ordinary permissions, stable-storage, and last-use rules. The receiver passing mode is part of the signature and must match in a separately supplied body.

Struct methods follow Section 2's separate declaration/body model. Declare the callable with the struct in Common; a functional source file in another directory of the same explicitly configured package may supply its body using the qualified name `Point.method`. This is one callable on the original type, with exactly one matching body, not a wrapper or a duplicate type. Directory boundaries do not create package boundaries or extra access rights.

Calls to a method declaring plain `self` use ordinary member syntax, such as `point.sum()` or `point.translate(3, 4)`. Existing receiver storage must permit mutable borrowing, even when a particular body only reads it. A fresh computed struct is kept alive through the call and cleaned up afterward. The receiver storage is selected before later arguments: later in-place updates are visible to the method, but invalidating the selected storage before the call is rejected. Use an explicit `copy` when independent storage is wanted, by binding `var working = copy point` and calling `working.translate(3, 4)`.

Explicit receiver declarations remain available: `self: ref Point` requires `(ref point).method(...)`; `self: const ref Point` requires `(const ref point).method(...)` and forbids writes through the receiver. These explicit forms retain the ordinary reference-argument contract. They are not required for the default mutable borrow of plain `self`.

```lyric
// Common/Point.ly
struct Point {
    x: i32
    y: i32

    func sum(self) -> i32;
    func translate(self, dx: i32, dy: i32);
}

// Geometry/Point.ly — same explicitly configured package
func Point.sum(self) -> i32 {
    return self.x + self.y
}

func Point.translate(self, dx: i32, dy: i32) {
    self.x = self.x + dx
    self.y = self.y + dy
}

// In a function body:
var point = Point { x: 1, y: 2 }
let total = point.sum()             // borrowed receiver; total is 3
point.translate(3, 4)               // modifies point to x=4, y=6
var working = copy point
working.translate(1, 1)             // changes only the independent copy
```

A struct may also declare static methods: ordinary functions associated with its type namespace, declared without a `self` parameter and called as `Point.origin()`. No `static` keyword is required. A separate body uses the same qualified name and signature-matching rules as an instance method. Static methods have no receiver and gain no special allocation, initialization, ownership, or access privileges beyond ordinary package rules. A factory must construct its result under the same named-field and required-field rules as any other code.

```lyric
// Common/Point.ly
struct Point {
    x: i32
    y: i32
    func origin() -> Point;
}

// Geometry/Point.ly — same package
func Point.origin() -> Point {
    return Point { x: 0, y: 0 }
}

// In a function body:
let point = Point.origin()
```

Copying a struct does not exempt object references stored inside it from lifetime checking.

### Recursive composite types and finite layout

Recursive types are permitted, but every value must have a finite storage layout. Reject a direct or indirect containment cycle consisting entirely of inline value components. Struct fields and tuple components contribute inline containment edges; nesting one inside the other does not break a cycle. Transparent aliases do not introduce indirection or make an otherwise infinite layout finite.

An array descriptor or class handle has a finite-sized representation independent of the size of its referred-to contents. Such a boundary breaks inline containment, so recursive types through arrays or class handles are allowed. This is a layout rule, not permission to bypass initialization, value-copy, borrowing, ownership, or destruction requirements.

```lyric
struct Impossible {
    next: Impossible       // rejected: infinite inline containment
}

struct A {
    b: B
}
struct B {
    a: A                   // rejected: mutually recursive inline containment
}

struct Tree {
    children: [Tree]       // allowed: recursion crosses an array descriptor
}
```

A `Tree` still requires its `children` field at construction unless the field declares a default. Its array contents retain ordinary independent-value semantics. Allowing this recursive type neither makes copies share mutable backing storage nor introduces a cycle collector.

### Enums

Enums describe alternatives, with optional payloads:

```lyric
enum Shape {
    Circle(radius: f64)
    Rect(width: f64, height: f64)
}
```

Pattern matching supports variants, tuples, literals, bindings, guards, and `_`. Every match must be exhaustive, including a match used only as a statement. Use an explicit `_ => {}` arm when remaining alternatives intentionally do nothing. Expression branches must produce compatible result types. The compiler must not use the first branch's type without checking the others.

### Variant values, construction, and name resolution

A variant with no payload fields is a value without requiring parentheses: `Inner.Empty` constructs that enum value. `Inner.Empty()` is an equivalent spelling. The same rule applies to an unqualified name: `Empty` and `Empty()` are equivalent when variant lookup selects the same payload-free variant. Each expression follows ordinary enum value and ownership rules; this syntax does not introduce a shared singleton object. A variant with payload fields requires a call supplying those fields, such as `Inner.Number(42)`. Bare `Inner.Number` is an error, not a constructor function value.

An enum declaration introduces its type name into its enclosing scope; it does not inject its variants as ordinary lexical bindings. For an unqualified name in a value expression, with or without call parentheses, resolve in this order:

1. Ordinary lexical lookup wins. If it finds a binding, use that binding and apply ordinary value or call checking. A type or call error does not trigger a retry as an enum variant.
2. Otherwise, if there is one known expected enum type, select its named variant. A missing variant or invalid payload is an error; do not fall back to another enum.
3. Otherwise, search the accessible enum declarations. Exactly one variant with that name must exist. Zero candidates is an unknown-name error; multiple candidates are ambiguous and require enum qualification. Do not select by payload arity, argument types, or whether the variant is payload-free.

Generic enum templates participate in variant-name discovery even before any concrete instance has been used. Discovery counts declarations, not cached specializations, and occurs before payload checking. After selecting a generic variant, an expected concrete enum type supplies its type arguments, including for a template-qualified expression such as `Box.Item(42)` in a `Box<i64>` context. Otherwise, infer type parameters structurally from the selected variant's payload arguments using the generic inference rules: check arguments once, left to right; repeated occurrences of a parameter must bind the identical canonical type, with no widening, backtracking, or overload selection to reconcile them. Check concrete payload requirements against the completed specialization afterward. Written type arguments are authoritative: `Box<i32>.Item(42)`, `Box<i32>.Empty`, and `Box<i32>.Empty()` select that exact specialization without inference. An incompatible expected type is an error, not permission to replace written arguments. All type parameters must be determined; a payload-free generic variant cannot infer its missing arguments without a concrete type context. A missing inference is an error, not a default type or a search for another variant.

Thus a function in the same file can write `let x = Empty` without an annotation when exactly one accessible enum declares `Empty`. An expected type can disambiguate, and qualification always identifies the enum explicitly:

```lyric
enum Inner { Empty; Number(value: i32) }
enum Other { Empty }
let first: Inner = Empty       // expected type selects Inner.Empty
let second = Inner.Empty      // qualification selects Inner
let third = Inner.Empty()     // equivalent payload-free construction
// let ambiguous = Empty      // rejected: Inner and Other both declare Empty
// let missing = Inner.Number // rejected: payload arguments are required
```

Expected enum types come from an annotated binding or assignment destination, a parameter, or the enclosing function's declared return type. These contexts apply equally to bare payload-free values and called constructors. An expected tagged union containing several enums does not select between their same-named variants.

```lyric
enum Coordinates { Pair(x: i32, y: i32) }
enum Labels { Pair(left: string, right: string) }
let point: Coordinates = Pair(1, 2)       // Coordinates.Pair
let names = Labels.Pair("left", "right") // explicit qualification
// let ambiguous = Pair(1, 2)            // rejected if both names are visible
// let wrong: Coordinates = Pair("x", "y") // payload type error, no fallback
```

This is name resolution, distinct from Section 4's implicit wrapping of an untagged payload. It does not infer an expected enum by searching arbitrary conversions, does not depend on capitalization, and does not override an ordinary lexical value binding. New declarations cannot hide visible names under Section 5; qualification selects the intended enum when lookup is ambiguous. Qualified variant construction always identifies its enum explicitly.

### Classes

Classes have identity. Two objects with identical fields are still different objects.

```lyric
class Node {
    name: string
    func Node(self, graph: Graph, name: string) -> Result<unit>
}
```

The declaration makes lifetime policy explicit:

```lyric
value class Matrix {
    rows: i32
    columns: i32
    // Mutable, reference-counted value-like object.
}

class Node {
    // Explicitly destroyed or cascade-deleted through owning relations.
}
```

A value class may be mutable. The modifier does not imply stack allocation, deep copying, or immutability. An ordinary class does not become a value class merely because it currently has no parent. There is no separate `root class` category. Ordinary and value classes may have methods and a `final` hook. Create-only classes may have methods but cannot declare a final hook or be destroyed.

There is no classical inheritance. Interfaces describe capabilities; relations describe stored relationships.

Methods may be declared in a class and defined separately using qualified names. For a constructor declared as `func Node(self, ...)` inside Node, its external definition is `func Node.Node(self, ...)`. This uses the ordinary qualified-member rule, not a separate constructor grammar.

### Construction expressions

Named-field struct construction uses `Point { x: 1.0, y: 2.0 }`. Field names must match exactly, and fields cannot be specified twice. Every field must be supplied unless its declaration explicitly provides a default initializer. A supplied value overrides that field's declaration default. Omitting a field without a declaration default is a compile-time error: the compiler must not invent zero, an empty array, or null merely because the field was omitted.

```lyric
struct Point {
    x: i32
    y: i32 = 0
}

// In a function body:
let first = Point { x: 5 }          // accepted: y defaults to 0
let second = Point { x: 5, y: 8 }   // accepted: explicit y overrides the default
// let missing = Point { y: 8 }    // rejected: x has no declaration default
```

This rule makes required inputs visible and prevents a forgotten field from silently becoming a plausible but unintended value. It does not change the separate contracts for array-growth defaults or internal cleanup-safe initialization. A declaration default may be an expression, including a function call. For each construction that omits the field, evaluate its default exactly once for that construction. If the field is supplied explicitly, do not evaluate its default. Defaults are not evaluated once at declaration time and cached across instances; their results follow the ordinary value-copy and reference-ownership rules.

```lyric
struct Record {
    id: u64 = next_id()
}

// In a function body; next_id() is a declared function returning u64:
let generated = Record {}          // evaluates next_id() once
let supplied = Record { id: 42 }   // does not evaluate next_id()
```

Struct construction evaluates explicitly supplied field expressions left to right in their written order, preserving each resulting value before evaluating the next expression. It then evaluates defaults for omitted fields in field declaration order. Defaults for supplied fields are skipped. Field declaration order must not reorder explicitly supplied expressions.

```lyric
struct Sample {
    a: i32 = default_a()
    b: i32 = default_b()
    c: i32
}

// Calls supplied_c(), supplied_b(), then default_a(), in that order.
// default_b() is not called.
let sample = Sample { c: supplied_c(), b: supplied_b() }
```

This preserves visible left-to-right evaluation at the construction site while giving omitted defaults a deterministic order. Default initializers cannot access `self` or read sibling fields of the instance being constructed, whether those fields were supplied explicitly or have earlier defaults. They resolve otherwise available names in their declaration scope, not the caller's local scope, and may call functions under the ordinary rules. Declaration order determines evaluation order; it does not expose a partially initialized instance.

```lyric
struct Rectangle {
    width: i32
    // height: i32 = self.width   // rejected: defaults cannot access self
    // height: i32 = width        // rejected: no sibling-field lookup in defaults
    height: i32
}
```

When fields depend on one another, use an ordinary factory function to calculate their values and construct the struct with explicit named fields. Keeping defaults independent avoids field-dependency graphs, forward-reference rules, and escape of partially initialized `self`.

Struct construction uses named fields only. Positional struct construction is not supported: `Point { 1.0, 2.0 }` is rejected, and `Point(1.0, 2.0)` is not an alternative struct-construction form. Explicit field names make the meaning visible and independent of field declaration order. Use a tuple when an unnamed positional aggregate is intended.

A class with an explicit constructor uses `ClassName(arguments)`. Generic construction uses `ClassName<T>(arguments)`. Field-literal class construction is allowed only when it cannot bypass a required constructor, parent attachment, or initialization invariant. The exact eligibility check must be specified rather than treating all class literals as harmless records.

### Tagged unions

`T | U` is a tagged union. Each alternative injects into the union without reinterpretation. Extraction requires a type/variant match, not an unchecked cast. A union-to-union assignment requires every source alternative to be accepted by the target; it does not silently discard alternatives. Matching a union must respect its actual tag.

Anonymous union identity is set-like over canonical alternative types. Alternative order does not matter: `i32 | bool` and `bool | i32` are the same type. Nested unions flatten, so `i32 | (bool | Box)` is the same type as `i32 | bool | Box`. Duplicate alternatives collapse: `i32 | bool | i32` is `i32 | bool`, and a union with just one distinct alternative reduces to that alternative (`i32 | i32` is `i32`). These rules do not merge distinct nominal types merely because their layouts are alike.

Alternative order in source is not an observable tag identity. Use a named enum when alternatives with the same payload type need distinct meanings, such as `Width(i32)` and `Height(i32)`; anonymous unions do not preserve such duplicate alternatives.

An anonymous-union payload pattern is `binding: Type`. It selects the alternative whose canonical type is exactly `Type`, checks the active tag, and introduces an immutable copied payload binding using the ordinary ownership and cleanup rules. It does not perform payload conversion while matching. For example:

```lyric
let item: i32 | bool = 42
match item {
    number: i32 => { /* number is an i32 copy */ }
    flag: bool => { /* flag is a bool copy */ }
}
```

Union matches follow the same exhaustiveness and guard rules as other matches: every alternative must be covered, guarded arms alone do not prove coverage, and `_` can explicitly cover the remainder. A typed payload pattern must name an actual alternative; an unrelated type is an error.

### Unambiguous tagged wrapping

When an assignment, argument, or return supplies an expected enum or tagged-union type, an untagged value may be wrapped implicitly if exactly one alternative accepts its payload type. Enum inference applies to alternatives with one payload value; explicit variant construction remains available for every variant. A value already of the expected tagged type is passed normally, not wrapped again.

Match resolved payload types using ordinary type compatibility, including checked interface satisfaction. Do not search arbitrary conversion chains or use speculative numeric widening to choose a variant. Multiple matching alternatives are an ambiguity error; no match is a type error. Without an expected tagged type, do not search for an enum to invent as the expression's type. This rule only wraps values; it never implicitly unwraps a tagged value. A direct nullable conversion participates in this selection: a `Box` value can inject into `Box? | bool`, but injection into `Box | Box? | bool` is ambiguous. This differs from widening an existing union: `Box | bool` can widen to `Box | Box? | bool` by preserving each active alternative's exact type, without reselecting a compatible alternative.

```lyric
enum Measurement {
    Width(value: i32)
    Height(value: i32)
}

// let ambiguous: Measurement = 10  // rejected: both variants match
let width: Measurement = Width(10)
```

Similarly a Status value returned as `Result<Status>` requires explicit `Ok(status)` or `Err(status)`; Err still requires non-OK status. Tagged unions use the same unique-alternative requirement. Implicit wrapping preserves the ordinary value-copy, ownership, and effect rules of the selected payload; it does not create a new lifetime policy.

## 5. Bindings, arrays, and storage references

A binding names an owned value or a fixed storage alias. Ordinary aggregate bindings borrow existing writable storage; fresh constructions and explicit `copy` results provide owned storage. References name existing storage without inventing a new owner.

### Value bindings and definite assignment

```lyric
let x = 42
var count: i32 = 0
let later: i32
let _ = operation()
let (left, right) = pair()
```

A local declaration without an initializer is permitted only when definite-assignment analysis proves initialization before use. Scalar `let` bindings may be initialized once and cannot subsequently be assigned; scalar `var` bindings are mutable. Neither spelling makes a referenced class object immutable.

Arrays (including strings), tuples, and value structs have distinct ownership and permission rules. A fresh aggregate construction or explicit `copy` result creates writable owned local storage, including when bound with `let`. Binding existing writable aggregate storage instead creates a bounded mutable alias with a fixed target. Both `let alias = owner` and `var alias = owner` select that aliasing behavior: `var` does not make an alias retargetable. Explicit `const ref` selects a readonly alias, including to readonly storage; default mutable borrowing cannot escalate that permission. Scalars and class handles keep their existing value-binding behavior.

Reference aliases do not own cleanup, extend lifetimes, or escape their permitted scope. Existing `ref`, `const ref`, and `for ref` forms remain available; explicit scalar reference acquisition remains required. Ordinary aggregate fields remain owned fields, not implicit reference fields. Thus identical type spelling can denote owned storage in a field and borrowed storage in a parameter; the declaration context determines the mode.

### Globals and explicit program initialization

Global declarations use `var name: Type`, optionally prefixed by `pub`. All globals are mutable and explicitly typed; global `let` declarations and initializer `=` clauses are prohibited. This is a permanent language rule, not a bootstrap restriction. A global's type must admit a valid inert default; its storage starts in that default without executing user initialization expressions. An inert default is a valid value, not a guarantee that application initialization has occurred. This rule does not default-initialize local bindings or weaken definite assignment.

Application initialization is ordinary executable code called explicitly by the program. The caller determines initialization order and handles failure. Importing a module makes declarations available under the access rules; it does not execute application initialization. There is no implicit ordering of user initializer functions across modules.

Public globals may be accessed across modules. They follow the same declaration-based availability and package privacy rules as other top-level declarations: the declaring module must be the caller's own module or a direct import; cross-package access requires `pub` and package qualification or a file-local package alias. Loading a transitive dependency or declaring an alias does not grant access. All accesses refer to one authoritative global binding, not a per-import copy. A shared program-wide logger is a permitted use.

Global storage does not waive ownership or reference safety. Replacement stores the supplied owned value and releases the previous contents; an eligible named local owner transfers, while explicit `copy` supplies independent storage. Lifetime analysis accounts for calls that replace global storage or destroy objects reachable through it. Explicit application teardown may destroy meaningful roots and cascade through their owned relationships. Program exit does not perform an automatic logical-destruction or counted-global-release sweep and does not implicitly call user finalizers. Freeing allocator backing storage is distinct from logical destruction.

Inert defaults are recursively valid values: scalar zero/false, nullable null, and empty arrays. These are language-level values, not a requirement that every runtime representation be all-zero bytes. Runtime-debug mode retains its diagnostic null sentinel and explicitly constructs the same semantic defaults. Cleanup-only empty holders are not necessarily valid source-language defaults. Tuples and structs are defaultable exactly when every stored component is defaultable. Struct field-initializer expressions do not execute for inert initialization; explicit construction retains its existing field-default expression behavior. A named tagged enum is defaultable when its tag-zero variant has a recursively defaultable payload; inactive variants need not be defaultable. Nonnullable object references, storage borrows, and anonymous unions have no inert default and cannot directly be globals. An array of nondefaultable elements can still default to empty because it creates no elements. The same defaultability policy governs newly live array elements.

No program-exit teardown mechanism is required. Ordinary replacement and explicit destruction still perform their specified cleanup during execution; reaching process exit does not run a global release sweep or user finalizers.

### Immutable static constants

A module may declare `const name: Type = initializer`, optionally prefixed by
`pub`. The type and initializer are mandatory. This is distinct from mutable
`var` globals: constants do not introduce startup execution or permit global
`let` declarations. `const` retains its contextual uses, including `const ref`.

Supported constant values are booleans, fixed-width integers, `f32`, `f64`, byte
strings, and recursively eligible arrays, tuples, and value structs. Every stored
component must be eligible. Class handles, embedded storage borrows, native
pointers, and other unsupported value kinds are excluded. A recursive type through
array indirection is not itself an initializer cycle: finite values of such types
are permitted when all stored component types satisfy eligibility.

Initializers comprise typed literals, direct unary minus on numeric literals,
grouping, aggregate literals, and references to declared constants, including
qualified references. Ordinary type/range and import/privacy rules apply. Forward
references are permitted; constant dependency cycles are rejected. Every stored
struct field must be supplied explicitly, even if its declaration has a default
initializer. No field initializer, function call, constructor body, loop, or
arbitrary compile-time arithmetic is executed to produce constant data.

Constant backing is recursively immutable static storage. Establishing that
backing requires no runtime initialization, heap allocation, reference counting,
or shutdown cleanup. An explicit `const ref` can borrow it without copying;
writable acquisition and assignment through the constant are rejected. Use
`copy constant` to create independent writable owned storage. Default local or
parameter borrowing must not turn immutable static storage into a writable alias.
Copies may be changed and cleaned up without changing or freeing static backing. Static storage does
not imply a new native ABI representation or a general constant-propagation rule.

### No name shadowing

A declaration must not hide a name already visible through unqualified lookup at its declaration site. This applies to local bindings, function parameters, pattern-bound names, generic type parameters, and other declarations that introduce names, including import aliases. Visible builtin and standard-library type names receive the same protection as other visible names; they are not a special lexical keyword category. Duplicate declarations in the same scope remain errors except for explicitly supported declaration/body matching or other separately specified declaration groups.

Independent scopes and qualified namespaces may reuse names. Parameters in different functions, bindings in disjoint sibling blocks, and members of different classes do not hide one another. A member accessed only through an explicit receiver, such as self.name, is not implicitly introduced as an unqualified local name: a local name can coexist with it. Likewise ast.Node and graph.Node can coexist as qualified names. Import/name resolution must diagnose an ambiguous unqualified reference rather than silently choose one declaration.

```lyric
let count = 10
if ready {
    // let count = 20   // rejected: hides the outer count
    let remaining_count = 20
}

match maybe_node {
    null => {}
    live_node => { use(live_node!) }
}
// A match binding named maybe_node would shadow the subject and is rejected.
```

A name stops being available for reuse only according to its lexical visibility, not its last value use: ending a borrow does not permit a later declaration in that scope to hide the old name. Assignment to an existing mutable binding is not a declaration. Pattern extraction and value transformations use distinct names instead of shadowing. Inherited generic parameters and a callable's matching declaration/definition identify the same declarations; they do not redeclare fresh shadowing parameters.

Qualification and expected-type enum variant resolution retain their existing rules. Distinct enums may each declare the same member name in their own scopes; an unqualified variant reference must still be resolved unambiguously under Section 4. No-shadowing does not select one of several equally applicable variants or interface bindings.

### Aggregate aliases, explicit copies, and owned storage

Binding an existing writable aggregate borrows its storage; it does not create an independent value:

```lyric
let original = [1, 2]
let alias = original
alias[0] = 9
assert_eq(original[0], 9)
alias = [3, 4]  // replaces original through the fixed alias, not alias's target
assert_eq(original[0], 3)
```

The reserved unary prefix `copy` explicitly selects recursive independent value copying. It has the same operand grouping as the other prefix operators: `copy record.bytes` copies the selected field. Its operand is evaluated once. Fresh constructions and `copy` results supply owned storage; there is no implicit shared backing, copy-on-write array identity, or lifetime-extending owner for a borrow.

```lyric
let original = [[1, 2], [3, 4]]
let working = copy original
working[0][0] = 9
assert_eq(original[0][0], 1)
```

Copies recurse through arrays, tuples, and stored struct values. Class-reference leaves remain references to the same objects: counted references retain their objects; ordinary-class references remain subject to destruction invalidation. Replacing a copied array slot does not change the original slot, while mutating a shared referenced object is visible through either handle.

Assignment through a fixed alias replaces or mutates its original storage. Assignment to an owned field or array slot retains that destination's owned-value semantics; ordinary aggregate fields do not become borrow fields. Different object owners do not acquire shared mutable array backing merely by assigning a value. Explicit references do not change who owns cleanup.

An owning return or whole-global assignment consumes a whole named local aggregate owner of the exact destination type. For example, `return bytes` or `saved = bytes` transfers the local owner's storage without an implicit recursive copy. Parentheses around the name do not change this rule. Fresh constructions and fresh function results supply ownership directly. Borrowed parameters and local aliases, fields, indexed elements, and global sources are not eligible named owners: use explicit `copy` to obtain independent owned storage from those sources. Ordinary scalar and object-handle value behavior is unchanged.

Consumption is unconditional at that boundary, not a last-use optimization. Later reading, indexing, borrowing, modifying an element, or transferring the consumed local again is a compile-time error. Whole-local assignment may reinitialize it; a later use is permitted only when all incoming control-flow paths have reinitialized it. These checks include loop backedges. Aliases acquired before transfer become invalid and neither follow the transferred storage into the destination nor revive when the local is reinitialized. A new alias may be acquired after valid reinitialization.

Write `return copy bytes` or `saved = copy bytes` when an independent copy is intended and the source must remain available. There is no source `move` keyword and no policy of moving when possible but silently copying when later uses prevent a move. Transfer empties the source ownership holder, so local cleanup does not release the transferred contents again. Replacing a global still releases its old contents normally, and remaining cleanup/finalizer effects must be safe for the transferred result and subsequent uses. References cannot escape through results or globals; neither copying nor transferring a wrapper extends its contained referents' lifetimes or legalizes prohibited embedded references.

`len`, `capacity`, and scalar observations select the original aggregate storage without making a whole-container copy. Evaluation order still matters: selection occurs before later effects, and the selected storage must remain valid through use. A reference-valued field requires validity of its referent, not merely its containing record. A computed receiver is evaluated once and its owned temporary is cleaned up normally.

`capacity(array) -> u64` observes the selected descriptor without changing ownership. Independent copies preserve length and elements, but not spare reservation: their initial capacity equals length recursively. Copy elision must preserve these observable results. Ordinary slices retain independent owned values; explicit reference slices retain their separately specified borrowing rules.

### Elements, size, capacity, and resizing

An ordinary dynamic array distinguishes its size (also called length) from its capacity. Size counts initialized, live elements; capacity counts the element slots available in its backing allocation. The invariant is `0 <= size <= capacity`. Both size and capacity must be readable by source programs; capacity is not hidden implementation state. They are observations, not permission to write descriptor metadata directly or read uninitialized spare slots. `capacity(array)` returns `u64`, including when a future bounded representation stores a smaller count internally. The default size and capacity representation uses `u64` element counts, and `len(array)` returns `u64`. Planned bounded representations may store smaller counts as described under field-specific array storage in Section 15; this does not silently change the public `len` result type. A target need not be able to allocate every representable count: reject counts whose byte allocation cannot fit the target allocation size before converting to that size or calling the allocator. All indexing is bounds checked against size, never capacity. Spare capacity is raw storage, not additional readable elements, and does not require constructing values of the element type.

Appending a supplied value increases size by one and initializes that element with the supplied value under ordinary value semantics. It uses spare capacity when available; otherwise the backing allocation grows. Capacity growth alone does not change size or create live elements. Implementations should grow capacity geometrically rather than reallocate for every appended element. The initial backend uses approximately 50% growth, with a minimum increment of one and enough capacity for the requested size. The exact growth factor is an implementation choice, not an observable element-value guarantee. Capacity arithmetic and allocation-byte calculations must be checked for overflow before allocation or access.

Increasing size without supplied element values requires a valid default value for the element type. Core defaults are integer zero, positive floating-point zero, boolean false, and empty arrays (including strings and nested-array elements). Nullable object-reference elements default to null; no object is constructed. These are typed values, not a universal requirement that every representation can be initialized by clearing bytes. A tuple has a default value exactly when every component has a default value; its default consists of those component defaults in order. A struct has a default value exactly when every stored component has a default value; its inert default consists of those component defaults. Field initializer expressions belong to explicit struct construction and do not execute during array growth. A named enum defaults to its ordinal-zero variant exactly when that variant’s payload is recursively defaultable; other variants do not affect this rule. Anonymous unions have no default value. These are the same recursive defaultability rules used for globals.

Default initialization specifies observable values, not mandatory stores across reserved capacity. Reserving capacity must not eagerly initialize or touch every spare element. When the target representation makes an element’s default all-zero bytes, the backend may use zeroed allocation or demand-zero storage instead of explicit per-element stores. Large `calloc` allocations may be backed by lazy demand-zero mappings, depending on allocator and operating system; physical commitment, mapping thresholds, and shared-zero-page details are not language guarantees. Do not defeat this benefit with a redundant full-capacity zeroing loop. Freshly exposed live elements must still have their required defaults: reused holes or previously written storage cannot be assumed zero, and shrink/regrowth must not expose stale values. Nonzero defaults or representations not guaranteed to be all-bits-zero need suitable typed initialization.

Non-nullable object references have no default value. An array of such references therefore cannot grow its size by default initialization. It may still increase capacity, append supplied valid references, and shrink. It must never expose null or uninitialized storage as a live non-nullable element. This same rule applies to any other type without a valid default; no default for an arbitrary aggregate or class is implied here. A default-growing resize operation requires a defaultable element type, while shrinking is available independently of that capability. Safe execution checks this growth precondition and reports LYR011 when it is violated. Unsafe execution omits that dynamic guard; it does not make such growth valid or relax static initialization rules.

Shrinking releases removed elements, decrementing reference counts where applicable and cleaning up nested owned array storage. Any resulting destruction contributes its effects. Shrinking to a nonzero size normally retains capacity; retaining allocation bytes does not retain removed live elements. Explicit `resize(0)` releases all live elements and relinquishes the backing block, leaving size and capacity both zero, even if the array already had size zero with reserved capacity. No separate array `free` method is required. This release invalidates still-needed payload borrows and includes any element-cleanup effects; it does not move a descriptor that remains in stable storage. Subsequent size growth initializes new elements afresh rather than exposing stale contents. Ordinary array copying remains recursively independent as specified above; spare capacity is not part of the initialized element sequence.

Accepted cases include default-growing integer arrays with zero elements, default-growing nullable-reference arrays with null elements, reserving capacity for non-nullable references without changing size, and appending an explicitly supplied non-nullable reference. Default-growing a non-nullable-reference array and indexing unused capacity are rejected. These requirements specify behavior, not new source-level names or signatures for the array library.

### Dynamic backing versus class-property storage

Ordinary dynamic-array backing may relocate when it grows. The initial C backend uses `malloc`, `realloc`, and `free`; allocator calls alone do not implement element initialization, recursive value copying, or cleanup. A failed `realloc` must not overwrite the only pointer to the original allocation.

Failure to allocate a nonzero requested amount of backing storage is fatal: report an out-of-memory diagnostic and terminate the entire process with a nonzero exit status. This is not a recoverable `Result` and does not promise normal cleanup or finalization. Reporting uses the existing fatal-diagnostic convention, including the source location and call trace where available; its fallback must not require a successful heap allocation. Diagnostic output is best effort if the environment cannot write it. An empty array need not allocate storage; a null pointer for a zero-size allocation is not by itself evidence of failure. Reject an overflowing capacity or byte-size calculation before calling the allocator, with a size-overflow diagnostic rather than misreporting an observed allocator failure. “Out of memory” reports that the requested allocation could not be satisfied; it does not establish which physical-memory, address-space, or resource limit caused the refusal.

This backing is distinct from the class-property storage described in the object-storage rules. A dynamic-array descriptor in an object and its element backing have separate stability requirements; stability of the descriptor does not establish stability of its elements. Growth, replacement, shrinking, and destruction must obey the stable-storage borrow requirements below, including dependencies through nested arrays and helper calls. In particular, a potentially relocating append or capacity increase cannot cross a still-needed element borrow merely because spare capacity or an in-place allocator result happens to exist at runtime.

### Named references are fixed aliases

Default aggregate aliases introduced by either `let alias = owner` or `var alias = owner` also have fixed targets. This does not admit explicit `var alias = ref owner` or make an alias retargetable. Assignment through either admitted alias modifies its selected storage.

A named reference denotes fixed existing storage. Reading it in a value context reads the referenced value; assignment and compound assignment through a writable reference write through to that storage; a read-only reference rejects those writes. A `let` reference binding fixes the storage it denotes, not the contents of mutable source storage. It cannot grant write permission to immutable storage.

```lyric
var count = 1
let slot = ref count
slot = 2
let snapshot = slot
let alias = ref slot
alias += 1
assert_eq(count, 3)
assert_eq(snapshot, 2)
```

Here `snapshot` is an ordinary value copy. `ref slot` aliases the same storage as `slot`; it does not create a reference-to-reference. Forwarding that alias to a reference parameter uses the ordinary explicit argument form, such as `increment(ref slot)`. The alias carries the original storage provenance, permissions, and lifetime obligations; creating it does not revive an invalid reference.

The initial language has no rebindable reference variables. A reference local is declared with `let`, not `var`; `var slot: ref T` and inferred `var slot = ref storage` are rejected. Reference parameters are fixed aliases too. Assignment never retargets an existing reference binding, and a reference expression is not accepted as a retargeting assignment. To denote another location, introduce another binding. In a value context, ordinary reference reads still copy according to the referenced type's value semantics.

For a storage reference, fixed identity means the borrowed storage location, not a recipe for finding a replacement location. It cannot retarget after relocation or storage replacement. Borrowing an array element is distinct from borrowing the variable that holds the array value, as specified below.

The root's lifetime is checked, not automatically extended by inventing a new heap owner. References to local array storage cannot outlive that storage. References to object-owned arrays require the object to remain alive and, in concurrent code, its class lock to remain held. Global roots have program lifetime but still require protection against concurrent mutation.

### Read-only borrowing

A read-only borrow names existing storage without granting writes through that access path. It may borrow immutable or mutable storage, including arrays and fixed-length windows. Reading copies values under the ordinary value rules; the borrow itself neither copies the whole source nor extends its lifetime. It remains a fixed alias with the same stable-storage, bounds, active-payload, nonescape, and owner-lifetime obligations as other references.

Writes, compound assignment, resize, whole-value replacement, and forwarding to a writable-reference parameter through a read-only borrow are rejected. A writable borrow may supply a read-only requirement, but a read-only borrow cannot be promoted to writable access. These permissions survive helper calls, captures, and specialization. A read-only array borrow permits inspection of its value elements, not writes to nested value storage through that path.

Read-only access is not deep object immutability: reading a class-reference value does not freeze that separate object. Nor does a read-only borrow freeze the source against mutation through another permitted alias. It observes the current contents of the same valid storage; mutations through another alias are allowed only when they preserve that storage and satisfy all other safety requirements. In concurrent code, read-only access still requires protection against conflicting writes and destruction.

Accepted behavior includes inspecting a let-bound array without acquiring writable access, and passing a mutable array to a helper requiring only read access. Rejected behavior includes writing through that helper's borrow or forwarding it to a resize-capable helper. Ordinary non-foreign array, tuple, and value-struct parameters instead use the bounded mutable borrowing rules in “Ordinary parameter modes” below. Scalars and class handles retain value parameter behavior; an explicit aggregate `copy` supplies independent storage, not a readonly view.

The read-only type spelling is `const ref T`. At a call, `ref storage` explicitly borrows storage with the access permission required by the declared parameter: `const ref T` accepts initialized immutable or mutable storage, while `ref T` requires writable storage. Explicitly declared `ref` and `const ref` parameters require explicit acquisition at the call. This is distinct from an ordinary non-foreign aggregate parameter, whose unprefixed argument follows the default borrowing rule. Explicit `const ref storage` arguments remain accepted for readonly parameters but are not required in place of `ref storage`. For local aliases, unannotated `let view = ref storage` requests writable access; `let view = const ref storage` or an explicit `const ref T` annotation requests read-only access. `const` remains contextual only in the complete pair.

```lyric
func inspect(bytes: const ref [u8]) {
    // Inspect existing bytes without copying or mutating through this path.
}
func example() {
    let bytes = [65u8, 0u8, 255u8]
    inspect(ref bytes)
    let view = const ref bytes
    inspect(ref view)
}
```

`const ref view` forwards the same storage without creating a reference-to-reference. A writable reference argument can also satisfy a read-only parameter; the callee receives only read permission. Passing `ref view` to a read-only parameter is allowed; passing it to a writable parameter or acquiring an unannotated writable local alias is rejected. Named read-only aliases use `let`, just like writable fixed aliases. `const ref [u8]` is a read-only reference to an array, not an array of references. Existing restrictions on nested references, escape, and admissible reference storage remain unchanged. This spelling does not introduce borrowed-pattern syntax.

Implementation status: explicit const-reference parameters and local aliases are implemented through parsing, permission checking, lifetime analysis, lowering, and native execution. The retained Chapter 20 checks cover forwarding, generic and separate-body contracts, alias observation without a reference-boundary copy, and read-only native buffer prototypes. Const-reference fields and borrowed-pattern syntax remain outside this increment; these checks are not a proof of general memory safety.

### Stable-storage borrow requirement

Throughout a borrow's usable lifetime, the referenced storage must remain allocated, at a stable address, and valid for access as the referenced type. An operation that might free, relocate, or invalidate that storage is rejected if the borrow or an alias derived from it may subsequently be used. This is a static requirement for single-threaded code, not a runtime attempt to reconstruct an address after mutation. The checker algorithm is separate implementation work.

A usable lifetime is not necessarily the whole lexical scope of a reference variable. It extends through every possible use, including uses through aliases, parameters, captured environments, aggregates, compiler-generated temporaries, and required cleanup. After the last possible use, the borrow imposes no further storage-stability restriction. Control-flow joins, loop iterations, callbacks, and recursive calls must preserve this guarantee; inability to establish it requires conservative rejection.

Potentially relocating operations such as array growth are initially treated as invalidating regardless of whether a particular execution happens to have spare capacity. An implementation may accept additional cases only when it proves storage and type validity are preserved. The source cannot rely on unproved allocator behavior.

```lyric
var numbers = [1, 2]
let element = ref numbers[0]
element = 9
numbers.push(3)          // accepted: element has no later use

var other = [1, 2]
let held = ref other[0]
// other.push(3)        // rejected if followed by the use of held below
held = 9
```

An invalidated borrow is never revived by restoring the array length, inserting a new value at the same index, or reusing an allocation address. Obtain a new reference after the invalidating operation. Index and optional/tag checks occur when obtaining the borrow; invalid acquisition produces checked failure before any invalid access.

### Array variables, elements, and separate objects

`ref array` borrows the storage holding the array value (its descriptor), not every element in its backing allocation. A writable whole-array reference may resize or replace that array value when its own storage remains stable and no still-needed element, range, or nested-storage borrow would be invalidated. Resize permission alone is not proof that no such borrow exists.

`ref array[index]` borrows the selected element's storage. The array and index expressions evaluate once, in the normal left-to-right order, with bounds checking before acquisition. A range borrow similarly selects existing backing storage. These borrows do not follow future replacement allocations. A single-element borrow can be implemented as an ordinary pointer; no particular machine representation is required. A range needs its fixed length for bounds checking, but not a root/index reconstruction mechanism.

An object reference copied from an array selects the separate class object, not its array slot. Relocating the array need not invalidate that object reference, provided the object itself remains alive. Conversely, destroying the object invalidates its references even if the array slot remains allocated. Counted-element releases and all transitive destruction effects still apply.

### Nested storage and in-place mutation

For `ref matrix[0][1]`, the checker must account for every enclosing value or owner whose mutation can invalidate the selected element storage. Resizing or replacing the selected inner array, removing or replacing the enclosing value that owns it, and destroying the containing object can invalidate the borrow. Checking only the outermost allocation is insufficient. A conservative implementation may reject uncertain cases; it must not assume nested backing remains valid merely because an outer object is stable.

Stable storage does not mean immutable contents. Writing a new integer to an existing integer slot can preserve a borrow to that slot. Replacing an owning array value can free its former element storage and invalidate interior borrows even if the array descriptor's address is unchanged. Reordering values within demonstrably stable slots changes their contents, not the identity of a slot borrow; it is not an element-identity tracking mechanism. Sorting, insertion, removal, or replacement is permitted across a borrow only when all relevant storage, active-type, and transitive destruction requirements are established. There is no blanket permission for every in-place-looking operation.

```lyric
var matrix = [[1, 2], [3, 4]]
let slot = ref matrix[0][1]
slot = 99                  // accepted: ordinary write to existing storage
// matrix[0] = [10, 20]     // rejected if slot will be used afterward
let copied = slot
matrix[0] = [10, 20]        // accepted: slot has no subsequent use
let fresh = ref matrix[0][1]
fresh = 30
```

Owner destruction and class-access release retain their existing invalidation rules. Neither another object occupying the same slab slot nor reentering a protected region makes an old borrow usable again.

### Slices and borrowed ranges

An ordinary array slice `array[low:high]` produces an independent array value, recursively through nested array elements. Class-reference elements copy references, not objects. Missing low means zero; missing high means the array's length when the expression is evaluated. Bounds are half-open, and the evaluated endpoints must satisfy `0 <= low <= high <= length`. An empty range is valid. Invalid ranges produce a checked bounds failure.

```lyric
var numbers = [10, 20, 30, 40]
var middle = numbers[1:3]
middle[0] = 99
assert_eq(numbers[1], 20)

let window = ref numbers[1:3]
window[0] = 99
assert_eq(numbers[1], 99)
```

An explicit `ref array[low:high]` borrows a fixed-length window of existing mutable storage. Evaluate the array and endpoints once, left to right, and validate the half-open bounds before acquiring the borrow. The selected storage must remain allocated, stable, and valid throughout the window's usable lifetime. Each element access is checked against the fixed window length; out-of-window access produces checked failure. Resizing or replacing the source is rejected while the window is still needed if it might invalidate the selected storage. An empty window is valid but does not waive owner-lifetime or invalidation checks.

A borrowed window permits element reads and writes but cannot resize the source through the window. Operations that change the window's length, such as push, pop, clear, or length-changing replacement, are rejected. A source mutation through another alias must preserve the still-needed window's storage; the window cannot be retargeted or extended to make an invalidating operation safe. Owner-lifetime checks, nonescape rules, and continuous class-lock requirements apply just as for other borrowed references.

The window uses the `ref` mechanism, not a new user-visible view category. Its fixed-length permission remains enforced through helper calls using the inferred requirements below. Replacement is subject to the stable-storage requirements in this section.

### Whole-window assignment

Assignment to a borrowed window copies an equal-length array value into its existing slots without resizing or retargeting the window. The copy is overlap-safe: it has `memmove`, not `memcpy`, semantics for plain elements.

```lyric
var numbers = [1, 2, 3, 4]
let destination = ref numbers[1:4]
destination = numbers[0:3]
assert_eq(numbers, [1, 1, 2, 3])
```

Evaluate the destination array selection and endpoints once and validate its bounds, then evaluate the right-hand array value before writing destination elements. The destination borrow remains needed across right-hand evaluation: any effects that could invalidate its storage or owner are rejected, rather than followed by re-resolution. Require equal lengths before assignment changes any destination element. Bounds or length failure leaves the assignment's destination writes unperformed; effects already performed while evaluating expressions are not rolled back. Releases and callbacks during element assignment must also preserve every borrow still needed to complete the operation.

The result must be as if the right-hand value were preserved before destination writes, including when source and destination overlap. No temporary array allocation is required when an overlap-safe copy or another optimization preserves that behavior. Nested arrays retain independent value semantics; class-reference elements copy references rather than objects. Counted elements require correct retains/releases and their destruction effects, so raw bytewise `memmove` is not sufficient for every element type. This rule specifies overlap and pre-write bounds/length checks, not a general transaction or rollback guarantee for arbitrary finalizer effects.

Ordinary slice values may be moved or have copies elided when value independence and lifetime behavior are preserved. No mutable sharing is implied by ordinary slice syntax.

### Inferred resize requirements at function boundaries

Whole-array references and borrowed windows use the same source spelling, `ref [T]`. The compiler infers whether a function may resize storage denoted by each reference parameter. Element reads and writes alone require no resize permission. Operations such as push, pop, clear, or whole-array replacement that may change length require it. A whole-window assignment remains equal-length under the fixed-length window contract and does not grant resize permission.

```lyric
func fill(items: ref [i32], value: i32) {
    for item, index in items {
        items[index] = value
    }
}

func grow(items: ref [i32]) {
    items.push(0)
}

var numbers = [1, 2, 3, 4]
let window = ref numbers[1:3]
fill(ref window, 9)  // accepted: element writes only
// grow(ref window) // rejected: a fixed window cannot supply resize permission
grow(ref numbers)   // accepted: window has no subsequent use
```

Requirements propagate transitively through calls, retaining the actual reference arguments' storage origins and enclosing storage dependencies. Resize requirements must account for every reachable call in recursive groups; generic specialization and callbacks must not hide a resize requirement. The requirement belongs to the affected parameter and nested storage level, not indiscriminately to every array argument. Resizing an independently owned local copy does not require permission to resize the caller's storage. Nested-array operations must identify the affected level; permission to write window elements does not mean permission to change the window's own length.

At a call, the compiler checks that each actual argument supplies the inferred permissions. An ordinary mutable whole-array reference can supply resize permission; a fixed-length borrowed window cannot. No additional source keyword or separate slice type is required for ordinary functions. For external or otherwise opaque code, the conservative reference/resize requirements must be explicitly declared; unknown effects are not assumed harmless. The spelling of opaque boundary contracts remains part of the foreign-interface work.

These permissions complement rather than replace stable-borrow checking, bounds checks, and locking. A helper that does not resize may still destroy an owner through another argument. A helper with resize permission may use it only when it does not invalidate any borrow still needed inside or after the call. Overlapping arguments must not erase this obligation.

```lyric
func invalid_update(element: ref i32, items: ref [i32]) {
    items.push(0)
    element = 7
}
// invalid_update(ref numbers[0], ref numbers)
// rejected: this call would let push invalidate element before its write
```

This example establishes the required rejection for the overlapping call; it does not prescribe context specialization or a particular effect-analysis algorithm.

### References into optional and tagged payloads

A borrow into an optional or enum/union value requires its payload to be present and of the selected alternative at acquisition. Check this before obtaining the reference, unless already proven. Absence or the wrong alternative produces checked failure before an invalid access.

The selected payload storage must then remain live, stable, and valid for its type until the borrow is no longer needed. Clearing the optional, changing the active alternative, or replacing/reconstructing the enclosing payload is rejected across a still-needed interior borrow. The same tag and reused bytes are not sufficient to revive a borrow whose payload lifetime ended. Ordinary writes to fields of the existing active payload can preserve validity.

```lyric
struct Point { x: i32, y: i32 }
var point: Point? = Point { x: 1, y: 2 }
let x = ref point!.x
x = 99
// point = null          // rejected if followed by another use of x
let copied = x
point = null             // accepted: x has no later use
point = Point { x: 10, y: 20 }
let fresh = ref point!.x // new borrow of the new payload
fresh = 30
```

Nested field, array, and payload selections retain all enclosing storage dependencies. Read-only borrowing does not waive stability or active-payload requirements. The precise borrowed-pattern spelling remains open; ordinary value-pattern bindings do not silently become writable aliases.

Copying a class-reference value from a payload acquires a reference to that separate object, not to its containing value slot. Replacing the slot does not retarget that object reference, and any destruction caused by releasing the former value still contributes its full invalidation effects.

### Reference parameters and escape

```lyric
func increment(value: ref u32) {
    value += 1
}

var count: u32 = 0
increment(ref count)
```

A ref parameter borrows existing storage. A function cannot assume that storage is global or heap-owned; it treats the reference as potentially stack-backed. It cannot return that reference or store it in a persistent location. Passing it to a helper is allowed only when the helper preserves the same nonescape obligation.

In a value context, a scalar read through a reference produces its scalar value. To create an owned aggregate return or global value from borrowed aggregate storage, use explicit `copy`; that recursive independent value does not extend the borrow. A prohibited embedded reference does not become escapable merely because its wrapper is copied. In a reference context, an escaping borrowed reference is rejected rather than silently allocating replacement storage to satisfy a `ref T` result.

```lyric
func copy_value(value: ref u32) -> u32 {
    return value
}

// Rejected: the caller may have passed a reference to its stack.
func escape_reference(value: ref u32) -> ref u32 {
    return value
}
```

An array value copied out of a scope has independent value semantics; the implementation may move storage when safe. Copying a class-reference value does not clone its object and does not waive that object's lifetime rules.

### Storage categories

- **Stack:** the defining activation remains alive during a synchronous call. No reference into it may escape that lifetime. In-place value writes may preserve borrowed storage, but moves, enclosing-value replacement, or cleanup that invalidates it are prohibited while the borrow is still needed. Destruction of a separate owner still invalidates that owner's borrows.
- **Object-owned:** the object must outlive the reference. Calls that may destroy its class invalidate held references; no later access is allowed without reacquisition. Class locking prevents concurrent deletion, not same-thread invalidation.
- **Global:** the slot lives for the program's lifetime. Objects or arrays reached through its contents still have their own destruction and relocation rules. A global slot is not a guarantee that its current target lives forever.

For a reference into an object, invalidation follows the **owner's** class, not the scalar type of the field. A `ref u32` into a Node becomes invalid when Node may be destroyed. This provenance is compiler metadata even though the source type remains `ref u32`.

### Optimization

The implementation may use direct references when the stable-storage requirements hold. Optimizations must not move or reclaim borrowed storage before its last possible use. Bounds and acquisition-time tag checks can be removed when proven redundant; optimization cannot revive a borrow invalidated by a source operation.

The explicit `--unsafe` flag disables index bounds checks. Such builds are outside the safe-language guarantee and must be identified as unsafe in benchmark results.

## 6. Functions, generics, closures, and generators

### Declarations, calls, and methods

Ordinary functions, external methods, static functions, and generic functions use the same `func` mechanism. Instance methods declare `self`; static functions do not.

```lyric
func add(a: i32, b: i32) -> i32 {
    return a + b
}

func identity<T>(value: T) -> T {
    return copy value
}
```


Method calls use parentheses. Direct field access does not implicitly execute an arbitrary zero-argument action. A field can still satisfy an abstract getter requirement when the compiler binds an interface; that does not require universal property-call syntax.

Generic call arguments may be inferred or supplied explicitly when needed. `object.method<T>()` follows the same generic rules. No additional exception is needed solely because the call has a receiver.

### Generic declarations and constraints

```lyric
func first<T>(items: [T]) -> T?
func transform<T, U>(items: [T], operation: fn(T) -> U) -> [U]
func clamp<T: Comparable>(value: T, low: T, high: T) -> T
func count<P, C>(parent: P) -> i32 where Collection<P, C>
```

Type variables are declared explicitly. The canonical placement remains after the function name, not `func<T> name`. Both explicit call arguments and inference are supported:

```lyric
identity<i32>(42)
identity(42)
```

Inference matches parameter and argument type structure, including arrays, optionals, tuples, functions, and generic class or enum arguments. A nominal application such as `Box<T>` matches only a specialization of that same declared template; match its ordered type arguments recursively. A different template with identical fields is not a match. Repeated occurrences of a variable must agree; the first match cannot silently override a conflicting later match. Ambiguity or an uninferred variable is a diagnostic. Implicit conversions must not be used as arbitrary guesses between implementations.

Nested generic closing brackets must parse correctly, including `Outer<Inner<T>>`, without confusing them with a shift in expression context.

Inline `T: Capability` is shorthand for the corresponding single-participant interface requirement. A relational `where Capability<P, C>` names all participants. Multiple requirements can be listed in a where-clause; adding a separate top-level constraint-alias declaration is deferred.

### Compile-time type selection

`matchtype` selects a block by the static type of an unevaluated expression.
Its optional header declares the type variables available to its patterns:

```lyric
func classify<T>(value:T)->i32 {
    matchtype<U> value {
        i32 => { return 1 }
        (U,) => { return 2 }
        [U] => { return 3 }
        _ => { return 4 }
    }
}
```

The subject follows the same unevaluated checking rules as `typeof`: it must
be type-correct but is not executed, and may name uninitialized storage. A
subject's calls, assignments, and lifetime effects do not occur at runtime.
Within a generic function, selection uses the concrete specialization's types.

Header variables are explicitly declared, distinct, and obey no-shadowing.
An arm starts with fresh bindings. A variable matches any type; repeated uses
in that pattern must match the same canonical type. Thus `(U,U)` matches
`(i32,i32)` but not `(i32,bool)`. Array and tuple patterns match their component
structure without conversions. Other names must resolve to existing types;
unknown names never declare variables implicitly. `_` matches without binding.

Arms are tried in written order and the first match wins. Only variables bound
by that arm's pattern are visible in its body; those bindings do not escape the
arm. Declaring `<U>` does not make `U` available in a concrete or fallback arm
that never binds it. All patterns are validated, including names in arms after
the first match, and all bodies must parse. Only the selected body is semantically
checked and lowered; unselected bodies need not be valid for this specialization.
No match is a located compile-time error (`LYC346`). Separate arms with ordinary
newlines or semicolons.

The selected block follows ordinary block rules for results, initialization,
returns, loop transfers, borrows, and cleanup. It may be used as a value when
its selected block produces one. Selection neither merges flow from unselected
arms nor weakens lifetime checking. An outgoing owned value survives arm-local
cleanup; an escaping reference to expired arm-local storage is rejected.

### Ordinary parameter modes

Plain struct-method `self` uses the same mutable aggregate-borrow default described below. Explicitly annotated receiver forms retain their explicit acquisition syntax; see **Methods and separate bodies**.

Ordinary non-foreign parameters of array, tuple, and value-struct types are bounded mutable references by default. Their canonical parameter mode is established with their type, including generic specializations and separate declaration/body pairs. An unprefixed argument selects existing writable storage without copying, or supplies a scoped owner for a fresh construction or explicit `copy` result. Mutable borrowing cannot select a constant or readonly path. An explicitly declared `const ref` parameter instead permits readonly access; explicit scalar reference parameters still require reference acquisition.

```lyric
func change(bytes: [u8]) { bytes[0] = 9u8 }
let bytes = [1u8]
change(bytes)       // caller-visible mutation
change(copy bytes)  // independent call-bounded owner
change([2u8])       // fresh call-bounded owner
```

Arguments are evaluated once, left to right. A selected argument must remain valid through later arguments and callee effects. A computed aggregate's temporary storage has its own analysis identity even if no counted-content cleanup holder is needed; references contained in it retain their original dependencies. Borrowing the wrapper does not prolong any referent's lifetime. Expanded generators keep a computed argument's owner through the expansion, including yields and exit cleanup, rather than discarding it after initial capture.

Scalars and class handles retain ordinary value parameter behavior. Parameter assignment does not rebind a scalar caller variable; handle copying does not freeze or clone its referenced object. Foreign C declarations retain their separate ABI and acquisition rules: an ordinary C plain-data struct remains passed by value, and a writable native buffer still requires explicit reference acquisition. Default Lyric borrowing is not a change to C linkage.

### Nonescaping closures

The initial closure model uses a concrete compiler-generated environment type for each closure expression and an ordinary function implementing its body. Nonescaping closures may reference caller storage. Their environments can live on the stack or be eliminated by optimization; heap allocation is not required merely because a closure captures variables.

```lyric
let offset = 10
let add_offset = (x: i32) -> i32 {
    return x + offset
}
```

A statically known closure call is specialized for that concrete environment and body. It may become a direct call or be inlined. This is an opportunity for zero additional overhead, not a guarantee that every closure is free or every call is inlined.

The compiler must prove nonescape through helper calls: a borrowed closure cannot be returned or stored where it can outlive its captured storage. Capture does not freeze a referenced object or prevent destruction. Reference validity, mutation permissions, and transitive destruction effects apply to captures exactly as to other held references. Detailed capture-selection syntax remains to be specified; no ownership guarantee is inferred merely from the surface callable type.

Escaping closures are deferred. Unsupported escaping uses are rejected, not silently heap-boxed with unspecified lifetime semantics. Ordinary `return` inside an ordinary closure returns from that closure; the special consumer-loop behavior below does not change ordinary function semantics.

### Loop-only generators

A generator is consumed directly by a `for` loop. It is not an independently resumable object and cannot be stored, returned as suspended state, or manually advanced. Its body contains exactly one syntactic `yield` statement. That statement may execute repeatedly inside loops, or not execute on a particular path.

```lyric
func range(start: i32, end: i32) -> gen i32 {
    var i = start
    while i < end {
        yield i
        i += 1
    }
}

for number in range(0, 10) {
    println(number)
}
```

The generator is expanded at the consuming loop. At `yield`, the yielded expression is evaluated and bound to the consumer's iteration variable, then the consumer body runs. After that body completes normally, execution resumes immediately after `yield`. Generator arguments are evaluated once, in ordinary left-to-right order, before iteration; expansion must not duplicate their effects.

The compiler directly expands the generator and consumer into the caller. This initial implementation must not introduce a generator frame, resume-state dispatch, consumer callback, or per-element next call; it does not rely on backend inlining to remove those mechanisms. The old Duff's-device state-machine description is not the contract for this design.

Recursive expansion cycles between concrete generator instances, including mutual recursion, are unsupported and diagnosed. Ordinary recursive helper calls inside a generator remain ordinary calls. Finite nested generator expansion is supported; generic specialization remains subject to the existing expansion bound.

### No deletion-tolerant generator modifier

Generators have no `safe` modifier. Ordinary generators must preserve the normal memory-safety and lifetime rules across suspension, consumer execution, resumption, and early-exit cleanup. They grant no special permission to destroy the current item or other traversal elements. Invalidating consumer effects, including helper calls, cascades, final hooks, and counted releases, must be rejected when they violate active traversal obligations.

Deletion-tolerant traversal is deferred. A future design would need to tolerate arbitrary deletion of traversal elements, including cascades, rather than only direct destruction of the current item. No syntax or implementation mechanism is committed here. Representation-specific destructor fragments do not depend on application generators.

In `for item in producer()`, the single-name consumer binding is immutable (let-like). Copying the yielded value determines value ownership; it does not permit reassignment or mutation of array contents through that binding. Declare a separate `var working = item` when a mutable working copy is needed. As with other immutable object handles, the binding does not freeze the referenced object.

### Consumer control flow

- A `continue` targeting the consuming loop finishes the current consumer body and resumes the generator immediately after `yield`. It does not skip producer code such as the increment in `range`.
- A `break` targeting the consuming loop stops the entire generated iteration.
- A `return` in the consumer body returns from the enclosing consumer function, not from a synthetic callback.
- Control flow in nested consumer loops retains its normal lexical target. Producer-local `break`, `continue`, and `return` retain their producer targets; a producer return ends generation.

Every exit performs the required cleanup for the scopes it leaves. Ordinary callback substitution without preserving these control-flow targets is not a correct implementation.

### Safety and initial limits

Generator continuation and cleanup must satisfy the normal lifetime rules after every permitted consumer effect. Ordinary generators grant no special deletion permission. Captured or saved references must remain valid through their last possible use; reacquiring a fresh reference does not revive an invalidated one. Deletion-tolerant traversal is deferred.

The single-yield restriction counts yield statements belonging to the generator body, not the number of values produced. Multiple yield sites and independently resumable generators are deferred extensions. The language does not promise general coroutine behavior from the `gen T` spelling.

### Declaration details still open

Separate generic external-method definitions need a precise scope rule when both the receiver class and the method declare type parameters. Closure capture selection remains unfinished. Default arguments and variadic syntax must be resolved for library calls such as assertions and formatting; compiler intrinsics or overloads do not silently establish a general variadic mechanism. These are source-language contracts, distinct from selecting a closure lowering or specialization implementation.

## 7. Control flow and patterns

Blocks introduce lexical scope. `if`, `while`, `for`, `match`, `break`, `continue`, and `return` have structured behavior.

`match` provides conditional extraction through patterns. `if let` and `let-else` are deferred; pattern recognition uses resolved declarations, not capitalization.

Optional access is explicit. `x!` unwraps explicitly and checks for null in normal safe mode; `--unsafe` omits that runtime check. Implicit nullable dereference is not a language feature.

### Conditionals and loops

```lyric
if condition {
    action()
} else {
    alternative()
}

while condition {
    action()
}

for item in collection {
    use(item)
}

for item, index in array {
    use(item, index)
}
```

Conditions have boolean type. A two-variable array loop yields the element followed by its zero-based index. `break` exits the nearest loop; `continue` begins its next iteration. Required cleanup and validity analysis apply on both paths.

An if-expression requires an else branch and compatible branch result types. With an expected result type, each continuing branch must convert safely to that type; context may type unsuffixed literals but does not change an already-typed operation's width. Without an expected type, equal branch types retain that type. For differing integer branch types, use one existing branch type only if its entire range contains the other's; otherwise require explicit conversion. Do not invent a third wider type. A branch that transfers control instead of producing a value does not contribute a result type. A trailing newline preserves the final expression; a trailing semicolon discards it and leaves unit on a continuing branch:


```lyric
let name = if enabled { "enabled" } else { "disabled" }
```

Ordinary relationship iteration follows the lifetime rules in Section 12; it does not permit deletion that invalidates the producer's continuation.

Array iteration evaluates its iterable once and selects its original storage over the initial length; it does not copy the whole array. A computed array value is owned for the duration of the loop and cleaned on every exit. `for item in array` copies each selected element using ordinary recursive value semantics. `for ref item in array` borrows the actual element slot and requires writable selected storage, just like an explicit reference binding. Strings are `[u8]`, so iterating an array of strings follows these same rules without a special borrowing default.

In-place writes and reordering affect elements observed by subsequent iterations. Replacement, shrink, growth, or destruction that invalidates storage still needed by traversal or an element reference is rejected under the ordinary last-possible-use rules, including loop backedges. Exiting the loop can end that need; mutation is not forbidden merely because the loop's lexical scope has not ended. Recreating an address does not revive an invalidated traversal. This is neither a deep snapshot nor a live-length loop that visits appended elements.

### Patterns and optionals

```lyric
match shape {
    Circle(radius) => { use(radius) }
    Rect(width, height) => { use(width, height) }
}

// Extract a value and continue without nesting the successful path.
let radius = match shape {
    Circle(selectedRadius) => { selectedRadius }
    _ => { return }
}
```

`match` is the single conditional pattern-binding construct. Both statement and value matches are exhaustive; write `_ => {}` for intentional inaction. A value-producing match can initialize an ordinary local while a failure arm returns, breaks, or continues as permitted by its surrounding context. Only continuing arms contribute to the result type. Use distinct arm-local and enclosing-local names under the no-shadowing rule. Multiple extracted results can be returned as a tuple.

`if let` and `let-else` are deferred and absent from both the PEG and recursive-descent grammar. The compiler rejects them during parsing with `LYC201`. Ordinary `if`, including an `if` expression used as a declaration initializer, and ordinary declarations are unchanged.

Typed payload selection belongs inside a match, not in a declaration annotation:

```lyric
func show(value: i32 | bool) {
    let number = match value {
        selected: i32 => { selected }
        _ => { return }
    }
    // number is an immutable copy of the selected i32 payload.
}
```

The tag is tested before copying the payload. A nullable alternative matches by its tag even when its payload is null. `let number: i32 = value` always requires an initializer assignable to `i32`; it does not extract a payload or perform a checked cast.


Pattern-name resolution uses the type at that position in the pattern, recursively. If a bare name names a variant of that enum type, it selects the variant; otherwise a bare name introduces a new immutable local binding of the entire value at that position. This rule does not depend on capitalization. Variant selection takes precedence over introducing a binding: to bind the entire value instead, choose a name that is not a variant of its matched enum. New bindings still obey the ordinary duplicate-name and no-shadowing rules. An existing lexical value is never implicitly a constant-comparison pattern; use a binding and an explicit guard for that comparison. Patterns do not search unrelated enums for a unique variant name. At the root of a boolean, integer, nullable, enum, tuple, or anonymous-union match, such a binding copies the whole subject rather than extracting a payload. The match remains nonconsuming; copied owned contents follow ordinary copy and arm-cleanup rules, and copied references do not extend their targets' lifetimes.

Qualified variant names explicitly select a variant and must belong to the enum type being matched. For a matched `Box<i32>`, `Box.Item(value)` uses the subject's concrete type arguments, while `Box<i32>.Item(value)` names that exact specialization explicitly. `Box<bool>.Item(value)` is an error against `Box<i32>`, even if a particular variant has no payload. The same qualification rules apply inside nested patterns. A constructor-shaped pattern such as `Number(value)` must resolve to a variant, not a function call or a new binding. Payload-free variants accept `Empty` or `Empty()`; variants with payload fields require the matching payload pattern list, using `_` for unwanted fields. Missing payload patterns are errors, not a fallback to a binding. This resolution is identical at the outermost and every nested position:

```lyric
enum Inner { Empty; Number(value: i32) }
enum Outer { Wrapped(value: Inner); Missing }
// Wrapped(Empty) selects Outer.Wrapped containing Inner.Empty.
// Wrapped(Inner.Empty) selects exactly the same values.
// Wrapped(inner) copies the entire Inner payload into local inner.
// Wrapped(Number(value)) selects Number and binds its i32 payload.
```

Nested variant and tuple patterns recursively bind their payloads. Literal leaves match their values. A string literal pattern requires a `[u8]` subject or component and compares its length and decoded byte contents, not array identity or zero-terminated text; embedded zero bytes are ordinary contents. A `null` literal pattern requires a nullable subject or component and matches absence only; non-null values still require coverage by another pattern, such as an unrestricted binding or `_`. `_` discards. Guards run only after the structural pattern matches. Pattern-bound variables exist only in the arm. A value yielded by an arm can initialize an ordinary enclosing local.

Ordinary pattern bindings are value bindings, not implicit references or destructive moves from the scrutinee. Binding a payload follows ordinary value-copy rules: arrays have independent value storage and counted handles acquire ordinary ownership. Matching does not consume the original value. Borrowing requires explicit reference syntax and obeys the payload-storage lifetime rules in Section 5. Guards run with these bindings in scope; cleanup occurs when a guard fails as well as when an arm exits. A guarded arm alone does not establish coverage, because its guard may be false.

Alternatives in one arm must bind exactly the same names, with exactly the same canonical type for each name. Binding positions may differ. There is no implicit widening or per-alternative specialization of the shared body. Any number of alternatives may share an arm; alternatives that bind no names satisfy this rule, including payload-free variants and discarded payloads. Alternatives are tested in source order. The first matching alternative establishes the arm's bindings, then its guard is evaluated once. A false guard cleans up those bindings and continues to the next arm, not another alternative of the same arm.

`value is Variant` evaluates the enum value once and tests its tag, returning a boolean without extracting or binding a payload. The variant name is resolved within the subject's enum, not as an ordinary lexical value; a same-named local does not replace it. A qualified variant must belong to that enum (a generic template qualifier uses the subject's concrete arguments). Unknown variants and qualifiers naming a different enum are errors. The subject retains its ordinary ownership and cleanup behavior.

`isnull(x)`, `x == null`, and `x != null` test optional absence. `x!` unwraps or produces a checked failure. The lvalue form `object.data!.field = value` writes through an optional struct rather than modifying a discarded copy. Its receiver path is evaluated once and lifetime-checked.

A `T` can wrap implicitly into `T?`. `let x = null` without a determinable target type is an error. There is no implicit null dereference on class optionals.

## 8. Results, Status, and checked failures

### Fallible returns and propagation

Fallible functions without a success payload return `Status`; fallible value-producing functions return the ordinary tagged type `Result<T>`:

```lyric
enum Result<T> {
    Ok(value: T)
    Err(status: Status)
}

func divide(a: i32, b: i32) -> Result<i32> {
    if b == 0 {
        return invalid_argument("division by zero")  // unambiguously Err
    }
    return a / b                             // unambiguously Ok
}
```

Explicit `Ok(value)` and `Err(problem)` remain available. The implicit returns above use Section 4's general expected-type tagged wrapping rule, not Result-specific conversion magic. Only the active alternative has a payload; failure contains no dummy success value. `Result<unit>` represents success without additional information or failure with an error. `return ()` wraps as `Ok(())`; bare `return` and reaching the end also supply unit success for functions declared to return `Result<unit>`. Functions returning other Result success types must supply a success value or return/propagate an error; falling through is a diagnostic.

The postfix `?` operator evaluates its operand exactly once and accepts either canonical library type:

- On `Status`, OK yields unit and execution continues; a non-OK status propagates failure.
- On `Result<T>`, `Ok(value)` yields T; `Err(status)` propagates failure.

The enclosing function must return `Status` or `Result<U>`. A propagated failure returns the same non-OK status directly from a Status-returning function, or explicitly constructs `Err(status)` for a Result-returning function. All four operand/return-type combinations are supported; Result success types may differ. Propagation explicitly selects Err even for `Result<Status>`, where implicit wrapping would be ambiguous. Neither propagation nor cleanup copies the diagnostic string merely to transfer the failure. The status must remain valid through required cleanup, and other owned values are cleaned up exactly once according to the ordinary return rules.

The successful operand of `Status?` has type unit, not a status to be silently ignored. Ordinary tuples, optional values, and unrelated types named Status or Result do not acquire propagation behavior. These rules identify the canonical library declarations and their specializations, not spelling or structural resemblance. A function with any other return type, including a final hook returning unit, cannot use `?`.

For a function declared to return `Status`, bare `return` and reaching the end mean OK. `Result<unit>` remains legal, with the unit-success behavior described above, but Status is preferred when no success payload is needed. Ordinary non-unit return types retain their explicit-return requirements.

Conformance checks must exercise all four Status/Result operand and enclosing-return combinations, once-only evaluation, different Result success types, preserved failure identity and message, success fallthrough, and required cleanup on propagation. They must reject propagation from ordinary-returning functions and final hooks. Representation checks distinguish production SoA, production AoS, and runtime-debug; no test may impose the production SoA 32-bit layout on every mode.

### Concrete Status values

Failures use one concrete `Status` value type, not an open-ended `error` interface or a separate error hierarchy for each subsystem. An OK Status has no error details. A failing Status refers to immutable, counted error details containing exactly a non-OK standard code and a human-readable diagnostic string; the details contain no OK error case. Code-specific error factories take a string; ordinary string formatting includes additional diagnostic context, for example `not_found(f"symbol '{name}' was not found in {filename}:{line}")`.

Status has no structured-payload or attachment API. Callers make recovery decisions from the standard code, never by parsing message text. Rare operations needing additional machine-readable information return it separately through an explicitly declared function result contract, using ordinary types. That contract must define when the additional information is available, including failure cases; it is not smuggled through a diagnostic string. This keeps ordinary errors small and uniform without forbidding richer results where genuinely needed.

### Standard status codes

The standard code set is closed: projects and libraries cannot add enum cases. Diagnostic context belongs in the formatted message; additional machine-readable return data belongs in the specific function's declared result, not in Status. The codes describe failure categories shared across subsystems, not the identity of the subsystem that failed.

- `Ok`: success, never a valid Err payload.
- `Cancelled`: the operation was cancelled.
- `Unknown`: a failure occurred but no more specific category is known.
- `InvalidArgument`: a supplied argument is invalid independently of the current system state; the caller should correct it.
- `DeadlineExceeded`: the operation did not complete within its deadline.
- `NotFound`: the requested entity does not exist.
- `AlreadyExists`: an entity the operation would create already exists.
- `PermissionDenied`: the caller lacks permission for the operation.
- `Unauthenticated`: valid authentication credentials are absent or invalid.
- `ResourceExhausted`: a required resource or quota is exhausted.
- `FailedPrecondition`: the current system state does not permit the operation; that state must change before a retry can succeed.
- `Aborted`: the operation was aborted, for example because of a concurrency conflict; recovery may require restarting the larger operation or transaction rather than retrying its last step.
- `OutOfRange`: the requested position or value is outside an operation's valid range; unlike an intrinsically invalid argument, changing the relevant state may make it valid.
- `Unimplemented`: the requested operation or capability is unsupported.
- `Internal`: an internal invariant or expectation failed.
- `Unavailable`: the service or resource is presently unavailable; retry may succeed later.
- `DataLoss`: unrecoverable data loss or corruption was detected.

These codes categorize outcomes, not automatic retry policy. Cancellation, deadline expiry, or unavailability does not prove that an operation performed no effects. A caller must use the operation's contract to decide whether retry is safe. Messages supply useful context without becoming machine-parsed control flow. Standard codes are not replaced by per-library error enums and conversion hierarchies.

The source names above are normative; numeric serialization values and foreign-code mappings require a separate interoperability contract. Choosing these categories does not assert Abseil ABI compatibility.

### Status representation and Result invariants

Status has safe value semantics and is represented by a nullable counted handle to immutable error details: absence means OK. Copying a failing Status shares and retains those details rather than deep-copying the diagnostic string; release follows ordinary counted ownership. User code cannot mutate a shared code or message through a Status. Success requires no error allocation or retain/release of error details.

In production SoA, Status occupies one 32-bit handle, with zero meaning OK. Production AoS uses the existing nullable pointer representation; runtime-debug retains its existing diagnostic identity width and null sentinel. The 32-bit size and zero representation are therefore not universal ABI or debug-mode promises. Testing Status success compares the handle with its mode's null value without dereferencing error details.

Result retains ordinary tagged-enum representation, with `Ok` ordinal zero and `Err` ordinal one. Testing success examines the tag without accessing error details. Its total size depends on T, the selected handle representation, and alignment; it is not universally 64 bits. This contract does not introduce general enum-layout compression or promise a measured execution speed.

`Result<T>` contains either a T or a non-OK Status. Every entry into Err, including implicit tagged wrapping, requires this invariant. If the supplied status is statically known to be OK, compilation fails in every mode. Otherwise safe-mode Err construction checks whether the status is OK and produces a checked programming failure if it is; it never creates an invalid Result, silently supplies a missing T, or substitutes an Internal status. Unsafe mode omits this dynamic guard and trusts the non-OK precondition; violating it is outside the unsafe execution contract. The safe check follows the runtime's checked-failure contract, not ordinary Result error propagation.

A factory guaranteed to return a non-OK status, such as `invalid_argument(message)`, permits elimination of the check when that guarantee is proved. Success construction needs no invalid-OK check. The small validation cost belongs on the failure-construction path; exact performance remains an implementation measurement, not a specification claim.

Explicit `Ok(status)` remains valid for a function successfully returning a Status as data, including an OK status. It does not enter the failure alternative.

Fallible operations without a success value normally use `Status`; `Result<unit>` remains supported. Both use the same propagation and cleanup contract, with operand-specific success extraction and return-type-specific failure construction. This deliberately adopts the efficient concrete-status design direction associated with Abseil Status/StatusOr without claiming API or ABI compatibility. There is no additional open-ended runtime error-interface mechanism.

### Status and Result handling and explicit discard

Silently discarding a Status or Result<T> is a compile-time error. An expression statement whose value is either type must propagate it with ?, return it, retain it for use, handle it, or explicitly discard it. A Status or Result bound to a local but never used is also a diagnostic; merely introducing a name does not acknowledge the outcome. These obligations apply to both success and failure values.

```lyric
// save_file(path, data)             // rejected: Status or Result ignored
save_file(path, data)?              // propagate failure
let result = save_file(path, data)  // must subsequently be used
let _ = try_optional_cleanup()      // intentional discard
```

The existing `let _ = expression` syntax explicitly discards a result and performs the ordinary cleanup of its value. Returning, storing, or passing a Status or Result can transfer responsibility for handling it; it does not assert that the operation succeeded. No new discard keyword or per-function annotation is required for Status- or Result-returning operations.

Explicit discard is not proof of success and does not waive other checks. In particular, discarding a relation-attachment result cannot establish a constructor's required-parent postcondition. Generated structural destruction may not use explicit discard to bypass its invariant that memberships are removed before storage is reclaimed. The compiler diagnoses implicit omission, not the wisdom of every deliberate discard.

### Checked programming failures and stack traces

In the initial runtime, a checked programming failure reports a diagnostic and terminates the whole process with a nonzero exit status. This applies to failed bounds/payload checks, invalid Err(OK) construction, explicit panic, assertion failure, and detected teardown invariant failure. The invalid access or invalid Result construction must not occur. Such failures are not catchable exceptions and do not become ordinary Status returns.

The diagnostic includes the failure kind, a useful message, the source location of the failed check, and a stack trace of the calling chain. Diagnostic builds must retain the metadata needed to present Lyric function names and source locations. Optimized/inlined or stripped builds may have fewer recoverable frames or locations; report available frames and clearly indicate missing/truncated trace information rather than invent it. Stack-trace formatting and collection are diagnostic operations, not application stack unwinding. The default trace does not dump local variable values.

Reporting must not depend on successfully allocating large diagnostic objects or acquiring application class locks. If resource exhaustion or diagnostic-output failure prevents a complete trace, emit whatever minimal diagnostic is possible and terminate anyway. Failure to report must not authorize continuation. Exact backend unwinding/symbolization machinery is an implementation choice; source-level trace quality requires conformance checks, not just a native address dump called a complete trace.

There is no application cleanup guarantee on this abnormal path: no promised final hooks, lock-release sequence, or stack unwinding. Expected recoverable failures use Status or Result<T> and ordinary cleanup instead. A failure in any thread terminates the process, not merely that thread while leaving damaged shared state running. Future recoverable-panic support would require an explicit new safety contract; C longjmp is not a substitute.

An assertion failure therefore terminates its test process. A test runner that continues after failure must isolate tests in separate processes and collect their diagnostics and exit statuses. It cannot skip cleanup and run another test in the same process.

## 9. Maintained relationships

A relation describes both endpoint roles, representation, cardinality, and destruction behavior.

```lyric
relation ArrayList Team:roster owns [Player:team]
relation DoublyLinked Room:guests refs [Guest:room]
```

- The hint, such as `ArrayList`, chooses representation.
- `owns` applies only to ordinary children and means parent destruction cascades to them. An owns binding with a value-class child is rejected.
- `refs` means parent destruction removes membership. For an ordinary child this is non-owning. For a value-class child each membership contributes exactly one counted reference; removal releases it and may trigger destruction at zero.
- Brackets mean multiple children.
- Labels name roles on each participating class.

The child's destruction removes it from every parent relationship, owning or weak. Destroying a child does not destroy its parents.

### Labels are scopes

```lyric
team.roster.append(player)
player.team.parent
```

A label is a compile-time scope on the class, not an allocated adapter object. Two relations between the same types remain distinct through their endpoint roles.

Unlabeled endpoints inject their members directly into the class namespace. Any actual name collision is an error. Same labels on different classes are legal; colliding labels on the same class are not.

A scope does not implicitly convert to its parent. `player.team.parent` is explicit. A scope is not a first-class value that can be assigned to a variable.

### Representation is independent of lifetime

The standard representations begin with Single for an unbracketed zero-or-one child endpoint, and ArrayList, DoublyLinked, and HashedList for bracketed many-child endpoints. Every representation supports both `owns` and `refs`. A representation/cardinality mismatch is a diagnostic, not permission to silently change cardinality.

ArrayList uses an array and child index. DoublyLinked uses links at both ends and on each child. HashedList adds a hash index. All maintain backlinks and provide their operations through the same relation mechanism.

Application code cannot mutate the injected backing storage independently of the relationship operations. Such a write would bypass the very invariant the declaration establishes.

### Multiple parents

```lyric
relation DoublyLinked Graph:nodes owns [Node:graph]
relation DoublyLinked Node:outgoing owns [Edge:source]
relation DoublyLinked Node:incoming owns [Edge:target]
```

An Edge has two owning Node roles. Destroying either endpoint destroys the edge; the edge's generated cleanup removes both memberships. The two endpoints may be the same node instance without becoming the same relationship role.

### Single-child relationships

`Single` is the representation for a maintained relation with at most one child. The child endpoint is unbracketed:

```lyric
relation Single Server:connection owns Connection:server
```

The parent role exposes `server.connection.child: Connection?`; the child role exposes `connection.server.parent: Server?`. Both start null. Application code reads these endpoints but cannot independently assign the backing links.

`server.connection.set(child)` establishes both ends. Before mutation it requires that the parent's slot is empty and the child is detached through this child role. If either condition fails, it refuses and leaves both ends unchanged. In particular, setting an already-occupied slot is not a silent replacement or an idempotent success, even if it contains that same child. Other relationship roles remain independent: this rule does not prohibit multiple parents through distinct roles.

`server.connection.remove(child)` detaches both ends without destroying the child. It requires that this exact child occupies this parent's slot with the corresponding backlink; otherwise it refuses without mutation. It does not detach a child from some other parent as a side effect.

Both `set(child)` and `remove(child)` return `Result<unit>`. Success supplies unit. An occupied parent slot, an already-attached child role, or removal of the wrong membership returns a non-OK `FailedPrecondition` Status with a diagnostic string. Each refusal leaves both relationship ends unchanged. Callers handle the result explicitly or propagate it with `?`; these operations are not unchecked pointer assignments.

Generated destruction must establish the removal preconditions through the maintained relationship state. It must not ignore a failed removal and reclaim an object while stale memberships remain. An unexpected refusal during generated teardown is an invariant failure to handle under the checked-failure runtime contract, not ordinary successful cleanup.

A constructor establishes its required single-parent membership by calling the parent's `set(self)` operation and handling any refusal before successful return. Replacing a child is explicit: detach or destroy the old child, then attach the new child. These separate operations are not implicitly an atomic replacement transaction.

The `owns`/`refs` policy remains orthogonal to cardinality. Parent destruction through `owns` destroys the current child using its generated destructor; `refs` detaches it without destroying it. Child destruction removes its membership from the parent under the normal final-hook/destruction ordering. No new lifetime category, manual structural destructor, or unmaintained pointer exception is introduced.

### Many-child relationship operations

ArrayList, DoublyLinked, and HashedList expose maintained operations within the selected endpoint scopes. All supply Collection's ordinary `iter()`, `count()`, and child-side `parent()` behavior. Reading an endpoint does not authorize independent mutation of its backing fields. Both endpoint roles determine every operation; there is no ambiguous type-pair-only helper selecting an arbitrary relation.

`append(child)` on ArrayList or DoublyLinked, and `insert(child)` on HashedList, return `Result<unit>`. Successful insertion establishes the parent membership and the child's backlink together. The child must be detached in that child role. An already-attached child returns FailedPrecondition without changing either end, including an attempted duplicate attachment to the same parent. Other child roles remain independent. These operations do not silently reparent, replace, or destroy objects.

Each representation provides `remove(child) -> Result<unit>`. The exact child must belong to the receiver through the selected role with its matching backlink. Otherwise removal returns FailedPrecondition without mutation. Success detaches both ends without destroying the child. Recoverable capacity/resource refusal returns ResourceExhausted and leaves membership unchanged. Argument-evaluation effects are not rolled back. The runtime's general allocation-failure policy still requires its own contract; this does not promise recovery after every underlying allocation failure.

Generated destruction must establish removal preconditions and cannot discard refusal before freeing storage. It follows the same invariant-failure rule as Single. Constructors handle insertion failure before claiming successful attachment. Detach-then-attach is two operations, not an implicit atomic reparenting transaction.

### Representation-specific traversal and lookup

- **ArrayList:** append places the child last. Removing a nonlast child moves the last child into its position and updates that child's maintained index. Traversal visits current array order. Child-side `index` is readable while attached; detached index access is rejected when known invalid, otherwise a checked failure. `first()` and `last()` return the corresponding child or null when empty.
- **DoublyLinked:** append places the child last; removal preserves the relative order of remaining children. `first()` and `last()` return optional endpoints. Child-side `next()` and `prev()` return optional neighbors in the same selected relation; a detached child has no neighbors. Traversal follows append order unless a separately specified operation changes it.
- **HashedList:** the child provides `hash_key(self) -> u64`. Here the returned u64 is the actual lookup key, not permission to equate distinct application keys merely because their hashes collide. `lookup(key: u64)` returns the matching child or null. At most one child with a given key belongs to a parent in this role; insertion of a detached child whose key is occupied returns AlreadyExists without mutation. Membership preconditions are checked before the duplicate-key condition. The key must remain unchanged while attached; a key-changing operation must detach first or be rejected when it could violate this invariant. Unknown key-changing effects do not establish safety. The exact declaration/effect contract that establishes key stability remains to be specified. Traversal order is unspecified. No probing algorithm or load factor is part of this contract.

All operations retain the normal lifetime/effect and concurrent data-protection requirements. Standard iter rejects structural membership mutation by the consumer, including removal or destruction of its current child. Payload mutation is allowed when it preserves traversal and ordinary safety requirements. Removal through an independent helper must satisfy the same active-loop obligations. Deletion-tolerant traversal is deferred.

These interfaces are not permission for arbitrary user-written low-level representations to bypass memory checks. Representation implementations must preserve the stated contracts and remain within the checked or explicitly audited boundary described in Section 13.

## 10. Construction and mutation

Constructors are ordinary functions with checked postconditions. There is no `attach` clause or new construction language.

A constructor takes its owning parents and establishes their relationships before successful return:

```lyric
func Node.Node(self, graph: Graph, name: string) -> Result<unit> {
    self.name = name
    graph.nodes.append(self)?
}
```

The standard relation insertion returns Result<unit>; the constructor propagates refusal. Ignoring or explicitly discarding that result cannot satisfy the required-parent postcondition.

```lyric
func Edge.Edge(self, source: Node, target: Node) -> Result<unit> {
    source.outgoing.append(self)?
    target.incoming.append(self)?
}
```

The constructor body may initialize fields before establishing relationships. The requirement is that its returned object has all required state and both relationship ends established. A caller must not perform an additional attachment step.

A constructor can express an optional parent with a nullable parent argument. Its body must consistently establish the relationship when the argument is present. This is a constructor contract, not a blanket rule that every instance of a class must always have every possible parent.

### Fallible construction

A fallible construction expression has type `Result<ClassName>` (with the class's concrete generic arguments when applicable): successful construction supplies `Ok(object)`; failed construction cleans up the partial object and supplies `Err(problem)`, with no usable object payload. For example, `let connection = Connection(server)?` extracts the successfully constructed Connection or propagates failure through Section 8's Result rule.

The constructor body's success status is distinct from the construction expression's object result. A fallible constructor body declares `Result<unit>`:

```lyric
class Connection {
    func Connection(self, owner: Server) -> Result<unit> {
        owner.connection.set(self)?
        return ()
    }
}
```

Here the example uses the fallible Single.set operation with a Result<unit> contract. The body reports success, not `self`. `return ()`, bare `return`, or reaching the end supplies unit success. Only after checking definite initialization and required parent attachment does successful construction produce `Ok(object)` at the call site. Failure propagates Err after the partial-object cleanup below. An infallible constructor body returns unit and its construction expression supplies the object directly. An optional error return is not an alternate construction or propagation protocol.

The object is safe for generated destruction immediately after allocation. Relationship links start detached, reference fields start null, and containers start empty. Internal cleanup-safe defaults are not permission for application code to read a required field before initialization. Every completed initialization step leaves valid state for generated cleanup.

Returning an error, including propagation by `?`, automatically invokes that generated destructor. It detaches any established parent memberships, destroys already-attached owned children, releases stored value references, and frees the partial object's storage. It does **not** call the failed object's `final` hook. Fully constructed children destroyed during this cleanup run their own final hooks normally.

No separate rollback ledger or second destructor algorithm is needed. External effects not represented by initialized fields or relationships are not magically undone. Constructors must not publish a usable reference to a partial object or leave unowned work running after failure.

The compiler checks definite initialization and parent attachment on successful paths, rejects escape of an incompletely initialized object, and inserts the specified generated destruction on error paths. Construction-complete status determines whether final runs; it is not a per-field initialization ledger.

Parent add/remove operations update both ends. Invalid operations either fail before mutation or follow a documented infallible precondition. Removing an object from a relation does not, by itself, mean destroying it. Destruction and detachment are distinct operations.

## 11. Lifetime policies and generated destruction

### Ordinary classes

An ordinary `class` has explicit lifetime. Its generated `destroy()` may be called directly or through an owning relation's cascade. Holding a temporary reference does not prevent destruction. The static invalidation rules protect those references, and maintained relations protect persistent component links.

An ordinary class may be independently created or attached to owning parents. No `root` modifier is needed. Detachment does not free the object automatically or convert it to reference counting. Independent allocation still needs eventual explicit destruction; retaining an object indefinitely is a leak concern distinct from dangling-reference safety.

### Value classes

A `value class` is reference-counted and may be mutable. Copying an owning reference retains it; overwriting or dropping that reference releases it. Once no use or retention requires it to remain alive, it becomes eligible for automatic destruction. Destruction invokes its final hook and generated cleanup before freeing storage; the timing is specified below.

Ordinary code cannot call `destroy()` on a value-class instance. It releases references instead. This prevents a forced deletion from leaving other counted aliases pointing at freed storage and later attempting to release it again. Compiler-generated destruction at count zero is not a user-callable escape hatch.

The modifier does not require deep-copy assignment or immutable contents. Value-like vectors and matrices need not record each holder as a parent merely for memory reclamation. Their chosen sharing/copy operations must still be documented.

There is no owning relationship with a value-class child: such an owns binding is rejected. A refs relationship to a value object contributes exactly one retain per membership. Removing that membership releases exactly once; destruction occurs when the count reaches zero, never by forcing deletion of a retained value. Structural backlinks and sibling links do not each add counts. Ordinary locals, results and unrelated fields retain their usual counted semantics.

### Generated releases are observable lifetime operations

When an array or field releases a value-class object, destruction at count zero has the same transitive effects as any other destruction. Those effects include its final hook and any owned-resource cleanup. The compiler cannot treat release as harmless merely because it was generated.

### Create-only classes

A `create_only class` has process lifetime. Instances may be created but cannot be explicitly destroyed or destroyed through an ownership cascade. No final hook or generated teardown exists for this policy. Its storage remains allocated until process termination; there is no shutdown release sweep. The `create_only` and `value` modifiers are mutually exclusive, and all contributions to one class must agree on its lifetime policy.

Handles to create-only targets may be copied, passed, returned, or stored in fields and aggregates without reference counting or holder backlinks: the target cannot be destroyed. This permission depends on the target type, not the lifetime policy of the holder. Fields inside a create-only object still obey their own storage rules. Counted fields retain and release normally on replacement; destructible ordinary targets require maintained relationships. A create-only object cannot promise destructor-based cleanup of external resources.

An `owns` binding rejects a create-only child because ownership promises cascading destruction. A maintained `refs` binding may refer to a create-only child without counting it; both membership endpoints must still be updated on insertion and removal. A create-only parent may own destructible ordinary children, which can be explicitly destroyed and detached, but the parent has no automatic teardown that drains them.

Permanence protects object identity, not every storage location reachable through it. Array growth and structure-of-arrays allocation can still invalidate interior borrows. Initialization, access control, bounds, relationship invariants, and concurrency protections are unchanged. Constructors in the implemented create-only subset are infallible; this policy does not introduce rollback destruction for the separately proposed fallible-construction feature.

### Policy consistency

Ordinary and value classes have generated cleanup and may have a final hook; create-only classes have neither. No class changes lifetime policy when attached, detached, passed to a function, or stored in an array. Persistent links to destructible ordinary component objects still require maintained relationships; placing an unchecked ordinary-class pointer inside a value or create-only class is not a safety exception.

### Generated structural destruction

Application classes do not write structural destructors. Relationship implementations contribute policy-selected `partial owns destroy(self)` and `partial refs destroy(self)` fragments in their participant blocks; the compiler composes these with field cleanup. These fragments are trusted representation algorithms, not independently callable final hooks. Chapter 13 implementation and conformance coverage are in progress; the complete relationship guarantee is not yet established. The destruction order is:

1. If construction completed successfully, call the object's `final` hook.
2. Run all **detach-from-parents** fragments, in any order within this phase. These are declared in child participant blocks and remove the object from all owning and non-owning parent memberships through two-way removal.
3. Run all **cleanup-children** fragments, in any order within this phase. These are declared in parent participant blocks. Ordinary owned children are destroyed; non-owning memberships are detached; refs memberships to counted children release their counts rather than forcibly destroying retained values.
4. Release remaining ordinary fields.
5. Free the object's storage last.

Phase 2 must complete before phase 3 starts, including when one concrete class fills both roles. Each fragment reads current membership: earlier fragments or recursive cascades may already have removed members. No fragment frees the receiver or cancels destruction. Failed construction uses steps 2–5 and skips its own final hook. Parent code invoking a child's destruction must not detach that child first merely to simplify iteration: the child's final hook precedes the child's own structural teardown.

```lyric
class Connection {
    fd: i32
    final func close_resource(self) {
        close_fd(self.fd)
    }
}
```

A class has at most one final hook. Only generated destruction may invoke it; an explicit source call to the final-marked method is rejected. Applications needing an explicit close operation provide a separate ordinary method. During the final hook, the object and its fields remain allocated. Its own relationship teardown has not yet begun, but other objects reachable from it may already be partway through an enclosing cascade. The hook must obey ordinary reference-validity rules; it cannot assume every ancestor still satisfies a fully attached invariant.

Removing incoming relationships before destroying children prevents those maintained links from returning to a freed parent during the cascade. It does not erase temporary local references: static destruction analysis invalidates those. The implementation reexamines current child membership after recursive destruction, rather than preserving a stale list of pointers across callbacks or cascades.

Multiple parents, self-relations, and cyclic ownership must use these complete two-way operations. Each object must be reclaimed at most once. The ordering is decided; it still requires adversarial conformance cases rather than being declared correct merely from prose.

### Final-hook return and failure contract

A final hook returns `unit`; a declared Result or other return type is rejected. Bare return or normal completion ends the hook and continues generated structural destruction. The hook cannot veto destruction or return a recoverable failure to a cascade caller or counted-release site.

Fallible resource operations whose failures require caller decisions, such as flush or close, should be explicit ordinary methods returning `Status` (or `Result<unit>` where that form is useful). Callers invoke and handle them while the object is live. A final hook performs remaining cleanup under the resource's documented state contract; it does not retroactively turn an unsuccessful explicit operation into success.

A final hook may call fallible functions, but must handle their results locally. `?` cannot propagate from the hook because its return type is unit. Handling may report an operational failure as appropriate for the resource contract; an invariant violation invokes the checked-failure behavior. No generic promise of successful external I/O follows from finalization. Every normally returning hook proceeds to structural teardown, and checked process termination has the previously specified lack of cleanup guarantees.

### Final-hook effects and reentrancy

Final hooks may call ordinary functions. Their transitive destruction, mutation, and lock requirements are part of the generated destructor's requirements. Graph effects are permitted subject to these restrictions and ordinary reference-validity checks.

While a final hook for class C is executing, it may not call an operation whose transitive effects can destroy any instance of C. Such a call is a compile-time error, even if the programmer believes it would destroy a different instance. This deliberately uses the existing conservative class-wide destruction analysis rather than requiring instance-sensitive proof of reentrancy.

The rule includes direct destroy calls, indirect helper calls, callbacks, ownership cascades, other final hooks, and generated counted releases/cleanup that may destroy C during the hook. Infer effects through recursive call groups and generic specializations. Opaque boundaries require conservative contracts; unknown effects cannot be treated as harmless. Deferring a release cannot authorize a C finalizer to execute inside a C final hook.

The generated destructor's ordinary structural cascade is distinct from user final-hook execution. After the hook returns, generated teardown still detaches the current object from all parents before destroying its strong children, including same-class children where permitted by the maintained-graph rules. The prohibition does not accidentally ban every recursive same-class ownership structure. Generated cascade correctness and alias invalidation still require their specified checks.

A hook cannot publish a new usable alias that outlives an object whose lifetime is ending. The receiver and its storage remain valid through generated cleanup until final reclamation, even when a counted receiver has reached zero references. Observation-only use of that receiver, including maintenance helper calls, must not acquire and release redundant ownership that would restart destruction. This correctness requirement applies without optional optimization.

Normal safe execution trusts the compiler/runtime and relationship-generated code, but checks application errors such as array bounds (including arrays of object references), explicit nullable unwrap, and checked arithmetic. Unsafe execution additionally trusts application code and omits those runtime checks. Debug mode is intended to detect defects even in the compiler/runtime and trusted relationship implementations. Object-handle bounds, object-field lifetime validity, repeated destruction and other internal-invariant checks belong only in debug mode; normal safe output must contain no automatically generated invariant-checking code or debug-only lifecycle metadata. Debug mode checks object-handle access, including stale handles after slot reuse, while permitting legitimate access during destruction before reclamation. The current debug instrumentation validates object handles when acquiring field addresses but does not track subsequent raw borrowed-address dereferences; this is an accepted detection limit, not an exemption from safe-language lifetime rules. Debug detection is not a complete memory-error detector; see [Chapter 13's mode contract and implementation limits](book/chapter-13.md#safe-unsafe-and-debug-execution). Existing resource-exhaustion guards remain in place pending explicit resolution of their treatment under the revised unsafe contract.

Class locks required by any cascade or final hook must be acquired before the destruction operation begins, as specified in Section 15.

### Value-finalizer timing

A value object is destroyed when it is no longer used, but not necessarily at the earliest possible point. Eligible objects are eventually destroyed during continuing normal runtime execution; the language provides no exact scheduling or relative-order guarantee. This freedom does not permit a runtime to retain every eligible object indefinitely.

When destruction occurs, its final hook is invoked exactly once if construction succeeded, while the object remains valid, and before storage is reclaimed. Diagnostic output from value finalizers may therefore vary between builds or optimization levels. That is unspecified timing, not undefined behavior.

Reference-count cycles may prevent eligibility. Abnormal termination does not guarantee cleanup. The exact orderly-process-shutdown guarantee remains to be specified; do not use value-finalizer timing as a substitute for explicit timely resource management.

Retain/release elision, borrowing, and moves are permitted when reference validity and observable values are preserved. They may change finalizer timing within this contract. An optimizer need not preserve one exact debugging-output order.

A deferred finalizer cannot run at an arbitrary point that bypasses static effects or class locking. Every point at which it may execute must account for its transitive destruction effects and hold all required locks. If the compiler/runtime cannot establish that, it must defer to a suitable boundary or reject the unsafe use. No concurrent background reclamation mechanism is implied by unspecified timing.

Reference-count cycles can retain memory. Leak freedom is not identical to memory safety, and a blanket ban on recursive types is not justified. No tracing collector is introduced to reclaim cycles.

## 12. Static safety and relationship iteration

### Class-wide invalidation

If a function can destroy an object of class C, calling it invalidates previously acquired local references to C.

```lyric
let node = graph.nodes.first()
prune(graph)
println(node!.name)     // rejected if prune may destroy Node
```

This conservative rule does not need to prove which particular Node was destroyed. It is deliberately simpler than general alias analysis.

Effects include explicit destruction, ownership cascades, final hooks, and releases that may reach reference-count zero. Effects propagate through ordinary calls, recursive call groups, generic specialization, callbacks, and interface implementations.

The compiler infers these effects from bodies. It must include generated bodies and cleanup paths, not just user-written statements.

### No large effect language by default

This design does not require `pure`, `reads`, or `mutates` annotations on every operation. Track destruction and storage/iteration invalidation because they are needed for safety. Additional effect categories must earn their place.

For statically selected generic implementations, the compiler can analyze the actual specialized call graph. It does not need an explicit destruction annotation on every abstract getter.

Opaque boundaries are different. Foreign functions and runtime-selected callbacks must expose conservative effect contracts, or the compiler must reject operations whose safety depends on unknown effects. The spelling of these boundary annotations is secondary to the requirement that unknown effects never mean “none.”

### Native C boundary

A native declaration uses `extern "C" func name(...) -> Type;`; a trusted
Lyric implementation uses `ffi func name(...) -> Type { ... }`. These are distinct:
a foreign declaration supplies no Lyric body, while `ffi` grants native-call
permission to the implementation body, not to unrelated callers. Ordinary
bodyless functions still require a separate Lyric implementation.

Foreign declarations are top-level functions, not methods. The declared name is
the native C symbol, with no implicit renaming. It must be an ASCII C identifier
and cannot be a C11 keyword, start with `_` or `ly_`, or be `main`. These reserve
C's external-identifier namespace and Lyric's runtime and executable entry.
Other conflicts with platform headers are diagnosed by the native compiler;
an adapter can provide a compatible, distinctly named entry point. This does
not promise that a symbol exists on every platform.

The initial foreign interface supports synchronous calls into C through explicit
trusted declarations and wrapper code. Native memory access and foreign calls
require that explicit boundary; ordinary pointer transport, null tests, and
same-type equality do not. Package names or file locations grant no native-access
permission. Ordinary type and safety checks remain active wherever applicable.
Callbacks into Lyric, foreign threads, variadic declarations, and retention of
borrowed Lyric buffer addresses are outside this initial interface.

A byte is exactly eight bits. The C target must satisfy `CHAR_BIT == 8`;
`sizeof(char) == 1` alone is insufficient. Runtime byte strings may contain
arbitrary bytes and are not required to be UTF-8. Native path adapters reject
embedded NUL bytes instead of truncating paths.

Typed C pointers identify an element representation, not an allocation length or
ownership policy. A pointer to one element and a pointer to an array have the
same type. In trusted wrapper code, indexed access requires valid, initialized,
appropriately aligned and typed storage at the selected element; writes also
require writable storage. Null, bounds, lifetime, and native aliasing obligations
are part of the foreign contract. A raw pointer never silently becomes a checked
Lyric reference. Read-only and writable buffer permissions must remain explicit
at the Lyric boundary. General casts, pointer arithmetic, integer/pointer
conversions, and function pointers are not required by the initial interface.

`ptr<T>` admits the eight fixed-width integer types, recursively C-compatible
plain-data structs, and nominal opaque pointees. Struct-pointer eligibility is
independent of declaration order and is checked even for unused ordinary fields.
Native signatures using struct pointers expose the same generated struct definitions
as by-value signatures; adapters do not duplicate their layouts. Pointer-bearing
structs remain outside the plain-data subset. A pointer is a non-owning value:
copies do not acquire native resources, and
inert defaults are native null in every runtime layout. Integer and compatible
plain-data struct elements may be read as `p[i]` and written as `p[i] = value`
only inside an `ffi` implementation body. Struct reads produce detached value
copies; whole-struct writes copy the value into native storage. Inline field paths
such as `p[i].pair.signed` may also be read or written in that trusted body. A marker on a separate declaration does not grant authority to its body.
An immutable pointer binding still permits native pointee writes inside trusted
code; it prevents replacement of the binding, not modification of external memory.
The pointer expression and integer index are evaluated once, in that order;
assignment captures the selected address before evaluating the right-hand side.
No bounds, null, or lifetime check is implied. `ref p[i]` and references through
its inline field paths, such as `ref p[i].pair.signed`, are rejected even inside
`ffi`: a native address does not carry a checked Lyric borrow contract. Native
storage origin follows inline projections, not detached local copies. Compound
indexed assignment remains unsupported.

Foreign byte-buffer parameters have a deliberately narrow synchronous ABI mapping.
An `extern "C"` parameter of type `[u8]` lends read-only bytes. An explicit
`const ref [u8]` parameter also lends read-only bytes, with explicit reference
acquisition at the call site; a writable reference may satisfy that contract.
A `ref [u8]` parameter lends writable bytes and requires an explicit `ref`
argument selecting writable storage.
Each expands in place to adjacent C parameters: `const uint8_t *` (read-only) or
`uint8_t *` (writable), followed by `uint64_t` initialized length. Other arguments
retain their order. This mapping does not expose the array descriptor and does
not admit other array element types or array results.

Each argument is evaluated once, left to right. Read-only existing storage is
observed without an array-value copy; a computed read-only array remains owned by
a temporary through the call. Writable exposure borrows existing storage. The
compiler protects selected backing storage across later argument evaluation:
resizing or replacing it before the call consumes the borrow is rejected. These
borrows are not exclusive: read-only and writable parameters may refer to the same
still-valid buffer. Ordinary Lyric array parameters retain their value-copy rules.

The native callee may access only the initialized byte range during the call. It
must not retain either pointer, resize the array, or invalidate its storage through
reentry. Read-only exposure grants no write permission. For length zero, C must
not dereference the pointer; its identity is unspecified. These are trusted native
obligations, not runtime enforcement or a proof about arbitrary C code. Foreign
calls still require an actual `ffi` implementation body. Internal array length,
this ABI count type, and platform-native counts remain separate concepts.

Nominal opaque native types have no inspectable layout or size. Pointers to them
may be copied, stored in ordinary fields and containers, passed, and returned
where visibility permits. Null tests and equality/inequality between pointers of
the same opaque type are permitted; ordering, indexing, dereferencing, and casts
are not. Distinct opaque declarations are distinct types. Copying a pointer does
not retain or duplicate its native resource, and dropping it does not release
that resource. Even comparison requires pointer validity under the native
contract: stale pointers are not guaranteed to remain usable identity tokens.

`lyric --emit-c-header PROGRAM` writes the native declarations to stdout after
successful checking and emission. Native builds generate the same declarations
in a temporary `lyric_native.h` and supply its include directory to C adapters.
Adapters include that header instead of duplicating struct definitions. Ordinary
`--emit-c` remains self-contained. Compile both translation units for the same
target with compatible C ABI flags; the header does not bridge different ABIs.

A foreign-reachable struct has typedef name `ly_native_PACKAGE__NAME`. Each
component preserves ASCII letters and digits and encodes every other UTF-8 byte
as `_xx` (lowercase hexadecimal), including underscores. Fields are `item0`,
`item1`, and so on in declaration order. Nested types and types in unused foreign
signatures are included. Only native-facing declarations are public; runtime
array descriptors and managed layouts are not exported by this interface.

Foreign by-value struct interchange requires a compiler-checked C-compatible
plain-data subset: supported fixed-width integers and recursively compatible
structs with matching field order and target C layout. Floating-point fields may
join that subset when their language execution support is implemented. Compatible
C declarations must preserve size, alignment, offsets, and calling convention;
no marshaling is implied. This guarantee does not authorize arbitrary C copies
of Lyric owning arrays, counted handles, or borrowed references. Empty structs,
packed layouts, bit-fields, and flexible array members are not implicitly admitted
by this rule. Generated C declarations should prevent independently maintained
wrapper declarations from drifting from the Lyric contract.

Memory validity for safe Lyric callers depends on correct compiler/runtime code
and trusted foreign wrappers honoring their declared bounds, lifetime, ownership,
and effect contracts. A violation can compromise the entire process, not merely
the wrapper. The foreign interface is not a proof of arbitrary native code.

### Borrow validity across storage mutation

Section 5's stable-storage requirement applies to every storage borrow, not just references to ordinary class objects. Invalidation effects include potential relocation, backing-storage release, enclosing-value replacement, and active-payload lifetime changes. These effects must remain visible through calls, callbacks, generated cleanup, and specialization. Reject an operation/use combination that could access an invalidated borrow, including while a callee is running. A reference variable remaining in lexical scope after its last possible use does not by itself prohibit mutation. This requirement does not introduce exclusive mutable borrowing: multiple aliases are permitted when their uses preserve storage validity and obey mutation permissions and data synchronization.

### Track every held reference

Invalidation covers parameters, receivers, optionals, temporary expressions, references nested in permitted nonescaping local structs/tuples/enums, and captured borrows. Copying an invalid reference is not a way to restore it.

At a control-flow join, a reference is valid only if valid on all incoming paths. Reference validity must hold on every reachable loop iteration and recursive call, including effects carried across loop back edges and recursive calls. A returned reference must still be valid at the return point.

Evaluation order is defined left to right. In `f(node, destructive_call())`, the first argument is held across evaluation of the second and is invalidated if the second destroys Node. Compiler-generated temporaries are subject to the same rule.

### Reacquire through surviving structure

```lyric
prune(graph)
let current = graph.nodes.first()
match current {
    null => {}
    node => { println(node!.name) }
}
```

This is valid if graph remains valid. Reacquisition navigates maintained relationships; it does not dereference the old node to rediscover its parent.

### Persistent references are a separate obligation

Local invalidation does not clear a stale pointer hidden in an unrelated object's field. Persistent ordinary-object references therefore require maintained relations; unmanaged ordinary-object fields are rejected in the Chapter 13 safe subset. Containers and aggregates cannot hide such persistent references to bypass the rule. Ordinary counted fields remain permitted under counted lifetime rules. This closes Chapter 12's explicit temporary allowance; its historical implementation evidence is not a promise to preserve that unsafe allowance.

Arrays of borrowed object references are not automatically forbidden. If they are local, their elements can participate in invalidation as a group. If they escape or persist, their references need maintained links or appropriate reference counting. Distinguish lifetime obligations from a proliferation of collection types.

### Relationship iteration

Ordinary relation traversal grants no consumer removal/destruction permission. Structural membership mutation during an active standard relation traversal is rejected; payload mutation remains allowed when it preserves all traversal and lifetime obligations. Consumer effects include indirect calls, cascades, final hooks, and counted releases. Nested loops must satisfy every active traversal's obligations.

There is no `safe` generator modifier or removable traversal capability in the current language. Deletion-tolerant application iteration is deferred. Destruction instead uses representation-specific fragments that reacquire maintained state after callbacks; these fragments do not justify retaining a successor across a destruction cascade.

### Cross-call safety requirements

Owner provenance and transitive effects must remain available inside a callee, not merely invalidate references after it returns. The following schematic program must be rejected when `value` refers into `node`:

```lyric
func update(value: ref i32, node: Node) {
    node.destroy()
    value = 7
}

update(ref node.count, node)
```

The scalar type `ref i32` does not erase its Node owner. The checker must preserve owner-lifetime obligations across overlapping arguments, nested calls, callbacks, recursive functions, and generic specializations. It must reject accesses through invalidated references inside a callee as well as after the call returns. Calls that may release counted values or perform generated cleanup must be covered too. The algorithm used to establish these facts belongs in a separate implementation design. Any remaining uncertainty about which programs are accepted or rejected is a specification question; the absence of a chosen analysis procedure is not.

## 13. Interfaces, capabilities, and implementation bindings

Current contribution bindings are bodyless: `impl I<A:role, B:role> owns`
(or `refs`, or no policy where permitted). End the declaration with the ordinary
declaration separator. Neither an empty body nor an adapter body is accepted.
The selected interface supplies the implementation. Mapping syntax discussed below
is future design, not permission to attach a body to an executable `impl` binding.

A multi-class interface describes a contract among several participants. It is not an inheritance hierarchy.

A minimal method-based example is:

```lyric
interface Endpoint<E, N> {
    pub func E.target(self) -> N
}
```

It can be bound explicitly:

```lyric
impl Endpoint<Edge, Node> {
    E.target = Edge.target_node
}
```

A complete binding must supply every required operation, either explicitly, through an exact unambiguous match, or through a default body. Missing members are errors. Two applicable explicit implementations are ambiguous, not an invitation to pick the last one registered.

### Explicit participant-block storage contributions (Chapter 12)

The construction-stage storage-providing form groups contributed members by participant:

```lyric
interface Link<P, C> {
    class P { peer:C? }
    class C { parent:P? }
}
impl Link<Graph:links, Node:owner> { }
```

The `class P` and `class C` blocks are participant blocks, not new nested nominal classes. Their fields become physical members of the declared concrete classes. Optional endpoint labels select member namespaces (`graph.links.peer`, `node.owner.parent`); they create no runtime wrapper or extra storage object. Omitting a label places contributions directly in the class. Each class/label belongs to one instance, and all names must pass collision checks before contributions are published. Instance identity includes the interface and ordered concrete class/label occurrences, including distinct roles occupied by the same class. Endpoints must be nominal classes, not nullable or container types.

For this explicit storage-providing form, an empty `impl` requests the declared contributions; it is not merely a capability-conformance assertion. Supplied method bodies are specialized with private participant bindings. Fields are initialized by concrete constructors; contributed declaration initializers are not admitted by the Chapter 12 compiler even though the shared grammar recognizes them. Nonempty mapping/adaptor implementations, implicit structural conformance, and generic classes or structs are outside that construction increment. The broader capability forms below describe later language coverage, not Chapter 12 acceptance requirements.

Chapter 12 permits ordinary user-written link-field updates and explicit removal. Ordinary handles do not retain their endpoints; counted handles retain and may form cycles. Nullable access checks, definite initialization, counted ownership, and existing borrow checks still apply, but arbitrary persistent ordinary links are not yet fully memory-safe. This form provides neither automatic attachment tracking nor relationship-aware destruction. Examples detach before endpoint teardown. Relation statements will supply the stronger mutation and teardown protocol; they are not silently provided by this `impl`.

### Structural satisfaction

An interface can be satisfied without an explicit `impl` declaration. For the requested participant types and endpoint roles, resolve satisfaction as follows:

1. Use an applicable explicit implementation to select the intended bindings. Multiple applicable explicit implementations are an ambiguity error; declaration order does not decide.
2. In the absence of an explicit implementation, match requirements against accessible existing members and maintained relations by exact name, resolved type/signature, and endpoint role. Each required binding must be unambiguous. A field may satisfy a getter requirement under the ordinary field-binding rules, but a getter alone does not supply writable storage.
3. Use interface default bodies for otherwise unsupplied operations where the interface defines them. All requirements used by those defaults must themselves be satisfied, and all participant/role bindings must reach the specialized body.
4. Diagnose missing or ambiguous requirements. Do not guess by fuzzy names, implicit widening, declaration order, or receiver type alone.

```lyric
interface Named<T> {
    pub func T.name(self) -> string
}

class Widget {
    pub func name(self) -> string { return "widget" }
}

// Widget satisfies Named without a registration declaration.
// An optional checked assertion of the same conformance is:
impl Named<Widget> { }
```

For capability conformance (as distinct from the explicit participant-block storage form above), an empty impl is a checked assertion of conformance using the same derivation/default rules, not mandatory registration or permission to accept missing members. Mixed impls supply selected explicit mappings and derive the remaining requirements. Explicit mappings can adapt different concrete names or choose particular relation roles; they do not waive type, visibility, lifetime, or effect checks.

Structural satisfaction inspects existing capabilities. It does not inject fields, create relationships, or change destruction policy merely because a generic algorithm is used. Such changes require an explicit relation or storage-providing implementation declaration. Signature satisfaction is not proof that an implementation preserves behavioral invariants such as both-end relationship maintenance.

### Interface-qualified calls and ambiguity

A short interface method call is accepted only when the receiver, explicit type arguments if supplied, ordinary arguments, and applicable constraints determine one binding. The receiver's type alone must not silently select the other participants. If multiple bindings remain, compilation fails with the candidate bindings and a suggested qualified call.

Interface qualification explicitly selects the contract and its participants:

```lyric
// Given bindings for both graph interpretations:
// DirectedGraph<Network, Person, Follow>
// DirectedGraph<Network, City, Road>

DirectedGraph<Network, Person, Follow>.edge_count(network)
DirectedGraph<Network, City, Road>.edge_count(network)
// network.edge_count() is ambiguous when both remain applicable.
```

For an instance method, the qualified call supplies its receiver as the first ordinary argument. Static interface operations have no receiver argument. Qualification selects a compile-time binding; it allocates no adapter and performs no runtime interface conversion. The selected implementation, all participant types, and all relation-role mappings accompany specialization and effect checking.

Qualification uses the same satisfaction rules as an unqualified call and can select a structural binding without an explicit impl. It does not bypass visibility, type, lifetime, or effect requirements. Conflicting explicit implementations of the same fully specified binding remain an error; spelling the interface explicitly does not resolve that conflict. Declaration order never breaks ties.

Default algorithms belong to the same interface contract and use its abstract operations. Their definitions can be separated from declarations like other functions. All participant bindings must reach the specialized body; the receiver's type alone is insufficient.

### Abstract relations and Collection

Abstract relations declare required relationship capabilities without injecting concrete storage:

```lyric
interface DirectedGraph<G, N, E> {
    relation Collection G:nodes [N:graph]
    relation Collection N:outgoing [E:source]
    relation Collection N:incoming [E:target]

    pub func G.edge_count(self) -> u64 {
        var count: u64 = 0
        for node in self.nodes {
            for edge in node.outgoing {
                count = count + 1
            }
        }
        return count
    }
}
```

This compact example includes its default body. A shared-declaration `.ly` file may omit the body and a functional `.ly` file supply it, under the ordinary declaration/body matching rules. This is source organization, not a separate declaration-only language mode.

`Collection` is the ordinary declared capability for traversing a maintained parent/children relationship:

```lyric
interface Collection<P, C> {
    pub func P.iter(self) -> gen C
    pub func P.count(self) -> i32
    pub func C.parent(self) -> P?
}
```

All three operations refer to the same bound endpoint roles, not merely matching parent and child types:

- `iter()` visits the children belonging to the receiver through that relationship. It is a loop-only generator under Section 6, not an independently resumable iterator object.
- `count()` returns the current number of children in that relationship. This contract does not promise constant-time counting.
- `parent()` returns the child's parent through that relationship, or null when detached. A maintained parent field may satisfy this getter under the ordinary binding rules.
- Ordinary iter() does not permit consumer destruction of the current child. Standard relationship iterators additionally reject consumer structural membership mutation. Signature matching alone does not prove traversal correctness.
- Traversal order is defined by the representation. An algorithm constrained only by Collection cannot assume insertion, sorted, or any other particular order.

The capability requires no append/remove operations and no particular storage layout. Both owning and weak relationships can satisfy it. Required lifetime and lock checks remain in force throughout access and traversal.

For a relation scope satisfying this capability, `for child in owner.children` invokes that scope's `iter()`, and `len(owner.children)` invokes its `count()`. These are compile-time scope operations; the scope itself remains non-first-class. They select the complete relation binding, including both endpoint roles. The compiler does not infer capabilities from the identifier `Collection` alone: satisfaction requires the visible declarations and their contract.

Deletion-tolerant traversal is deferred; no removable-iteration capability is currently specified.

### Endpoint labels in constraints and qualified calls

A participating type argument may carry an endpoint label in a constraint, just as in an impl. Both endpoint roles are part of the binding identity:

```lyric
func outgoing_count<N, E>(node: N) -> i32 where Collection<N:outgoing, E:source> {
    return Collection<N:outgoing, E:source>.count(node)
}
```

The constraint selects the parent role `outgoing` on N and child role `source` on E. Exact existing roles can satisfy it structurally. Different concrete role names require an explicit binding mapping abstract roles to concrete roles; neither type coincidence nor a unique-looking unrelated relation authorizes guessing that mapping.

Omitting a label selects the unlabeled, flat scope. It is not a wildcard search across all relationships on the participating class. A label selects a compile-time scope, not a runtime argument or adapter object. Distinct labels on the same participating types remain distinct bindings throughout inference, satisfaction, specialization, and effect checking.

Interface-qualified calls accept the same labeled type arguments:

```lyric
Collection<Node:outgoing, Edge:source>.count(node)
```

All participant types and labels must select one valid binding under the ordinary rules. Whole-relation mappings in an enclosing interface impl carry both endpoint roles into its algorithms; per-member mappings must remain consistent with the selected binding. A constraint checks existing capabilities and never creates relation storage.

An interface's type parameters are in scope for all its member declarations and default bodies. A generic class's parameters are in scope for its fields and methods. Type-variable scope must be explicit across separately declared implementations.

### Storage-providing interfaces and relation hints

A storage hint is an interface that supplies endpoint fields, operations, and cleanup templates. There is no separate `hint interface` keyword.

```lyric
interface ArrayList<P, C> {
    field P.children: [C]
    field C.parent: P?
    field C.index: i32

    pub func P.append(self, child: C) -> Result<unit>
    pub func P.remove(self, child: C) -> Result<unit>
}
```

A relation binds both type variables and their labels. Members on P are injected into the parent role; members on C into the child role.

A parent-side append operation must be able to update the child's backlink through its child argument. The correct rule is that each access uses the right instance and the same relation binding, not a blanket prohibition on cross-side updates.

Ownership-sensitive cleanup templates distinguish `owns` from `refs`. Application classes still do not handwrite structural destructors.

The compiler checks hint shape, types, roles, and effects. That does not prove an arbitrary implementation maintains its data-structure invariants. Low-level representation code belongs to a small audited boundary. Merely spelling a function `trusted` must not grant arbitrary application code permission to bypass safety.

Capability requirements inspect an existing implementation. They do not silently add fields when an unrelated algorithm is called. Storage injection happens at the explicit relation or storage-implementation declaration.

### Generic structs and explicit nominal applications

Structs and classes may declare type parameters and be applied to explicit type arguments. An application supplies exactly one concrete type per declared parameter, in declaration order. Repeating an application of the same nominal declaration to the same ordered concrete types denotes the same type; changing an argument does not silently convert one specialization into another. A bare generic nominal name is not a concrete type. This increment does not add constructor type-argument inference.

The enclosing type parameters are visible in the specialized fields and ordinary method signatures and bodies. Concrete members must satisfy the same initialization, receiver, result, persistent-storage, and cleanup rules as nongeneric members. An independently generic method is a separate scope question, not implied by support for an ordinary method using its enclosing type parameters.

Specialization does not change ownership. A generic struct remains aggregate storage with the existing borrowing, explicit-copy, and whole-local ownership-transfer rules. A generic class retains its declared ordinary or counted handle policy. Recursive references may name a specialization while its members are being resolved, but every completed inline layout must be finite. Recursion through array storage or class handles can be legal; an invalid inline type remains invalid even when another type reaches it through an array. Nested type applications do not introduce nested type declarations.

### Generic classes and partial impls

All declarations contributing to one generic class must repeat the same type-parameter names in the same order. Corresponding parameters are not renamed positionally: `class Box<T>` and `class Box<U>` cannot contribute to the same class. Generic and nongeneric headers cannot be mixed for one class identity. Validate header agreement before attaching a contribution; a rejected contribution does not change the class.

```lyric
value class Box<T> {
    value: T
}

// Given an existing Container<B, T> contract satisfied by Box<T>:
impl<T> Container<Box<T>, T> { }
```

The impl's explicit type variables remain open and specialize at concrete use sites. Concrete type arguments, endpoint labels, and implementation identity all belong in the specialization key. Reusing a specialization with the same receiver but different other participants is incorrect.

The class category is part of generic checking: a value class instantiated with stored ordinary-class references cannot silently evade the relationship/lifetime obligations. This example describes generic syntax, not a waiver for every possible T.

### Method, field, and inline bindings

For a declared interface `Printable<P>` requiring `P.text(self) -> string`, an impl may bind the abstract member to an existing concrete operation. These are alternative examples, not simultaneous implementations:

```lyric
impl Printable<Widget> {
    P.text = Widget.text
}
```

Alternatively, given a Widget with an accessible string field `name`, the impl may define an adapter inline:

```lyric
impl Printable<Widget> {
    P.text = (self) -> string { return self.name }
}
```

For storage-providing interfaces, `<->` binds an abstract field to existing concrete storage:

```lyric
impl ArrayList<Team:roster, Player:team> {
    P.children <-> Team.members
    C.parent <-> Player.team_parent
    C.index <-> Player.team_index
}
```

A field binding is not a second copy or a synchronization callback. Read/write permission, types, and lifetime category must match. A getter alone cannot satisfy a writable field requirement.

For capability conformance rather than explicit participant-block storage contribution, an empty impl is an optional checked assertion requesting exact unambiguous derivation of remaining requirements; structurally matching types do not need one merely to satisfy a capability. Mixed-mode impls explicitly bind some members and derive the rest under Section 13's precedence rules. Diagnostics list every unsatisfied requirement and its expected signature. No fuzzy names, arbitrary widening, or declaration-order selection resolves ambiguity.

### Ownership-bearing impls and cleanup templates

The underlying storage-binding form remains available:

```lyric
impl ArrayList<Team:roster, Player:team> owns { }
```

A relation is the convenient spelling for the corresponding labeled, ownership-bearing binding. Its shape must satisfy the relation rules. A relation that names an unknown or malformed hint is an error, not a silently omitted declaration.

Relationship cleanup now uses partial destructor fragments inside explicitly declared participant roles:

```lyric
interface DoublyLinkedList<parent P, child C> {
    class P {
        first: C?
        last: C?

        partial owns destroy(self) {
            while self.first != null {
                self.first!.destroy()
            }
        }

        partial refs destroy(self) {
            while self.first != null {
                self.remove(self.first!)
            }
        }
    }
    class C {
        parent: P?
        previous: C?
        next: C?

        partial owns destroy(self) {
            if self.parent != null {
                self.parent!.remove(self)
            }
        }

        partial refs destroy(self) {
            if self.parent != null {
                self.parent!.remove(self)
            }
        }
    }
}
```

This syntax is implemented in Chapter 13. The excerpt omits add/remove methods. The implementation modifier selects the owns or refs fragment at specialization, without a runtime policy branch. owns requires an ordinary child. refs supports ordinary or counted children; its removal operation releases one membership count only for counted children. Both participants supply policy-selected fragments, even when their bodies coincide. The older `destructor owns P` / `destructor refs C` template spelling is superseded.

The child-block fragment detaches from parents; the parent-block fragment cleans up children. Section 11 defines their phase order. Fragments return unit, are callable only by generated destruction, and expose their actual effects to analysis. They are trusted library algorithms: the compiler does not prove arbitrary structural correctness. The standard library supplies the core relationship types.

All object-reference fields contributed by an explicitly parent/child relationship interface have protected write access, without per-field annotations; ordinary application code cannot write them or obtain a writable reference that bypasses the restriction. Scalar fields carrying a participant view of that relationship are nonowning structural links. Unrelated counted payload fields retain ordinary ownership on assignment, replacement, and destruction. Nullable fields begin null. Relationship-contributed scalar bookkeeping begins at its zero/default value; ordinary class fields retain their initialization requirements. Direct arrays of participant handles are permitted as managed membership buffers and begin empty. Their slots are nonowning structural links: designated attachment/removal performs membership accounting, while the array owns its backing storage. Whole-buffer replacement by an owning array value is rejected. Managed buffers require direct access: direct indexing, the built-in `len`, and direct `resize`, `reserve`, or `truncate` calls are permitted. The buffer itself cannot be grouped into an array value, copied, borrowed explicitly or implicitly, returned, or passed to an ordinary helper. These restrictions preserve the distinction between buffer ownership and membership accounting; they do not restrict ordinary arrays. The relationship implementation must clear removed slots before shrinking or freeing storage, and must maintain both endpoints; this is not a proof of arbitrary relationship algorithms. Other nonnullable fields still require valid constructor initialization. Mandatory relationships, in which the parent must exist throughout the child's live lifetime, are deferred beyond this book. Their intended future construction passes the parent to the child constructor and calls the parent's attachment function before returning; removal and teardown must also preserve that lifetime contract. Current protected-link and definite-initialization checks reject construction requiring this unsupported facility. All code in the declaring multi-class relationship interface is privileged to maintain its managed links, including its helpers; privilege is tied to the selected relationship binding, not arbitrary application code. This privilege does not disable type, initialization, or lifetime checks. Scalar participant values inside the declaring relationship borrow as described above; unrelated counted locals, arguments and fields retain ordinary ownership, and values crossing into an owning application boundary acquire ownership. A general multi-class generic without relationship roles does not acquire this policy implicitly.

Attachment uses `[pub] add func name(self, child: C)` and removal uses `[pub] remove func name(self, child: C)`, returning unit, with a leading `prepare { ... }` block. Both forms may declare additional trailing parameters, such as a predecessor or slot index. The parameter immediately after `self` is always the designated child whose membership and ownership accounting change; trailing arguments follow ordinary argument rules and do not acquire membership accounting. For example, positional insertion can declare `add func insert_after(self, child: C, previous: C?)`. Preparation checks preconditions and may prepare storage, but changes no logical membership. Its locals remain available in the structural body. Invalid membership is a checked fatal failure before mutation, not a Chapter 13 Result prerequisite. The structural body has no normal early return or recoverable propagation. Interface helpers share managed-link privilege. Correct sequencing while structure is temporarily inconsistent belongs to the trusted implementation contract; transitive lifetime effects remain visible to checking.

Ordinary arrays and tuples own their counted elements, including values copied from nonowning relationship links inside relationship maintenance code. Each element contributes ordinary ownership even when multiple elements refer to the same object. Container construction, element assignment, copying, parameters and results do not inherit the source link's nonowning policy. Scalar participant maintenance borrowing remains distinct; ordinary application copies acquire ownership. No mixed-source container restriction or per-element borrowing tag is implied.

For a refs membership to a counted child, the compiler retains once after successful preparation and before structural publication in add; it releases once after all structural updates in remove. Refused operations change neither links nor membership counts. No source manual ref/unref is introduced. refs to ordinary or create-only children adds no retain. Structural backlink/sibling fields do not each retain endpoints. owns accepts only ordinary children and uses cascading destruction. Full-operation local cleanup still follows normal ownership rules and must not access invalidated endpoints.

Representation-specific fragments replace the earlier requirement that generated teardown use a safe iterator. A linked-list fragment reacquires first after each destruction; it keeps no successor across cascades. An array fragment that scans for non-null children requires removal to clear stable slots; swap-removal needs a different traversal to avoid skipping moved elements. Deletion-tolerant application generators are deferred, not an automatic property of these fragments. See [the Chapter 13 design record](book/notes/ch13-development.md) for open contracts and verification plans.

### Composition, defaults, and static requirements

`extends Parent<...>` substitutes the parent's participants and carries its requirements and defaults. Same-signature override is explicit in the child declaration; incompatible signatures are errors. Initial composition is single-parent. Runtime subtype conversion is not implied.

An interface can require a static operation by omitting `self`, such as `T.zero()`. Calls on a type variable resolve through its bound capability. Numeric capabilities must list their supported operations and types; they must not be recognized only through a suggestive name.

The old `implements` clause is a declaration of conformance, not evidence of it. If retained, it must be checked using the same satisfaction rules as impls. Whether it remains useful alongside explicit impls is a simplification decision, not permission to leave an unchecked assertion in the language.

There is no separate constraint-alias mechanism in the initial design. Functions state their interface requirements directly. This chooses interface defaults and single-parent composition rather than maintaining two competing ways to name capability bundles. A shorthand can be considered if actual use demonstrates a need.

### Standard generic capabilities

**Chapter 31 implementation boundary.** The current reference supplies the four
ordinary public contracts below and primitive operations for integers, Boolean,
floating values, and byte arrays according to the stated support matrix.
Function annotations and `where` constraints check single-participant structural
requirements, including inherited requirements, against accessible existing
methods. This does not implement the larger adapter, collection-mapping, or
relationship-role constraint design elsewhere in this specification. Nominal
type-parameter annotations and independently generic method requirements remain
unsupported. Inheritance cycles are diagnosed during satisfaction, not by an
audit of unused contracts. The Chapter 31 focused suite is passing; broad
regression, reconstruction, and human acceptance are separate evidence boundaries.

The standard library declares these capabilities explicitly; their names alone do not confer privileged satisfaction. The compiler supplies conforming implementations for the listed primitive types and must apply the same signatures, effects, and behavior as ordinary implementations.

```lyric
interface Equatable<T> {
    pub func T.equals(self, other: T) -> bool
}

interface Comparable<T> extends Equatable<T> {
    pub func T.less(self, other: T) -> bool
}

interface Hashable<T> extends Equatable<T> {
    pub func T.get_hash(self) -> u64
}

interface Numeric<T> {
    pub func T.zero() -> T
    pub func T.one() -> T
    pub func T.add(self, other: T) -> T
    pub func T.mul(self, other: T) -> T
}
```

Numeric covers i8/i16/i32/i64, u8/u16/u32/u64, f32/f64. Its factories return zero and one in T; add/mul have the same checked, unchecked-in-unsafe-mode, or IEEE behavior as the corresponding ordinary operators in Section 14. The capability does not silently widen T or promise algebraic identities that floating-point rounding or checked overflow would violate. User-defined conforming types may also supply the capability.

Standard Equatable implementations cover those numeric types, bool, string (therefore [u8]), and Sym. Numeric equality follows Section 14, including NaN inequality; string equality compares bytes and symbol equality compares interned names. Comparable initially covers integers, bool (false before true), and byte arrays/string (lexicographic unsigned-byte order). It requires a total order consistent with equals. Floating-point types do not receive this total-order capability by default; IEEE comparisons remain available without it.

Standard Hashable implementations cover integers, bool, byte arrays/string, and Sym. Transparent aliasing means string and [u8] have the same equality, ordering, and hashing operations; no nominal string-only implementation is selected. Equal keys must have equal hashes; equal hashes need not mean equal keys. A dictionary always resolves collisions using equals. For dictionary keys, equals must be a stable equivalence relation and hashing/equality must remain stable while stored. Floats are not standard hash keys, avoiding an implicit policy for NaN keys. A user-defined key type needs a contract ensuring these laws and key stability; method signatures alone cannot prove them. Mutation or opaque effects that could invalidate stored-key identity are not accepted as harmless.

The capability methods do not authorize general user-defined operator overloading. Generic code can call the declared operations explicitly. Writable reference compatibility remains invariant in storage type. Custom callbacks and capability methods retain all ordinary lifetime, effect, and concurrency obligations.

## 14. Numeric operations and conversions

Operands evaluate left to right. Numeric operations specify mathematical values or fixed-width bits explicitly. Both safe and unsafe builds preserve every result accepted without a diagnostic in safe mode; only the explicitly unchecked exceptional cases below may inherit C behavior.

### Evaluation and compound assignment

Section 3 contains the precedence table. Operands and call arguments evaluate left to right; logical operators short-circuit.

Compound assignment evaluates its destination once. If that destination is an array slot, its storage borrow remains needed across right-hand evaluation; an operation that could relocate, free, or invalidate it is rejected. A lowering must preserve that stable-storage guarantee.

### Integer arithmetic and explicit wrapping

In safe builds, ordinary integer addition, subtraction, multiplication, and negation are checked against the result type's representable range. Statically known overflow is a compile-time error; dynamic overflow produces a checked programming failure under Section 8. Signed and unsigned arithmetic follow this rule. Debug and optimized safe builds have the same semantics. The compiler may remove checks proved redundant, but may not assume overflow cannot occur merely because the C backend would otherwise give it undefined behavior.

Intentional modular arithmetic uses wrapping operators rather than method-call ceremony:

```lyric
let total = a + b       // checked addition
var hash = a !+ b      // wrapping addition
var prior = a !- b     // wrapping subtraction
var mixed = a !* b     // wrapping multiplication
hash !+= contribution
prior !-= amount
mixed !*= factor
```

Wrapping arithmetic computes modulo 2^N for an N-bit integer type, interpreting the resulting bits in that type. `!+`, `!-`, and `!*` have the precedence and associativity of `+`, `-`, and `*` respectively. Their compound assignments evaluate the destination once and obey ordinary reference/lifetime rules. These explicit infix and assignment forms are distinct tokens; they do not change postfix optional unwrap.

Prefix `!-value` is wrapping integer negation in every mode. It retains the operand's type and width and computes zero minus the value modulo 2^N. The minimum signed value therefore negates to itself; for unsigned values it computes the modular additive inverse. Prefix `!-` has the precedence of ordinary unary minus. The parser distinguishes prefix negation from infix wrapping subtraction by position, just as for ordinary `-`. It is not logical-not applied to a negation and does not introduce a floating-point wrapping operation.

```lyric
let opposite = -value  // checked integer negation in safe mode
let wrapped = !-value  // modular negation in every mode
```

Numeric conversions, integer comparisons, shifts, division, and remainder are specified in this section.

Explicit `--unsafe` mode disables ordinary arithmetic overflow checks, numeric-conversion range checks, shift-count checks, zero-divisor checks, index bounds checks, and explicit nullable-unwrap null checks. For cases that safe mode would reject or diagnose, unchecked operations may inherit the C backend’s normal behavior, including implementation-defined or undefined behavior. Ordinary addition, subtraction, multiplication, and negation need not wrap on overflow. C optimizers may make their usual assumptions about those unchecked operations. This permission applies only to the exceptional inputs: valid safe-mode computations must retain their results. It does not disable type checking, initialization checking, ownership, or static lifetime checking.

Unchecked indexing and exceptional unchecked arithmetic are outside the safe-language guarantee, and unsafe execution must be identified in benchmark results. Unsafe shifts do not normalize counts; division and remainder do not retain zero-divisor checks. Explicit wrapping operators retain their defined modular meaning in every mode. Unsupported language features remain unsupported, and unsafe mode does not manufacture arbitrary object references or disable reference counting. Allocation failure and allocation-size validation are not index bounds checks and remain checked.

### Implicit integer conversions and mixed arithmetic

An already-typed integer value converts implicitly to another integer type only when the destination's representable range contains the source type's entire range. This is a type-level rule, not a value-dependent guess: u8 to u32, i16 to i64, and u32 to i64 are allowed; i32 to u32, u32 to i32, and i64 to i32 require explicit conversion. Transparent aliases retain their underlying type's rules.

Integer literals remain context-sensitive. A literal may take an expected integer type when its value is representable, so `let byte: u8 = 12` is valid. In a binary arithmetic expression, an already-typed neighboring operand supplies the type for an unsuffixed literal. When neither operand has a determined type, the surrounding expected integer type supplies the context, including a function's return type, an annotated binding, or a call parameter. Without either context, literals default to i32. Context flows through grouping and nested arithmetic expressions, but never changes the type of an already-typed operand or operation. This does not authorize narrowing an already-typed variable merely because its current value happens to fit.

For ordinary binary integer arithmetic, equal operand types retain that type. If the types differ and one operand's type can represent the entire range of the other, convert the latter to the former and perform the operation in that type. Otherwise reject the expression and require explicit conversion. The compiler does not invent a third wider type or let an assignment's destination silently widen an already-typed arithmetic operation.

For example, i64 plus u32 uses i64; i32 plus u32 is rejected even though both ranges fit in i64. To choose that calculation width, explicitly convert the operands to i64. Result overflow is checked or wrapped in the selected operation type under the integer arithmetic rules. The wrapping addition/subtraction/multiplication forms use the same operand-type selection as their ordinary counterparts.

Binary integer bitwise `&`, `|`, and `^` use the same whole-range operand-type selection and unsuffixed-literal context as integer arithmetic. They operate on the selected width's two's-complement bits, with no arithmetic overflow failure. Thus `u8 & u16` uses u16, while `i32 & u32` requires an explicit conversion; no third type is invented. Operands evaluate once, left to right.

Shift counts are the specified exception: the count may have a different integer type from the left operand, and never changes the result width. Implicit integer/float conversion is not permitted, as specified in the floating-point conversion rules. Mixed integer comparisons and explicit integer casts are specified below. Numeric widening does not supply writable reference compatibility: a ref u8 cannot become ref u32, because that would describe different storage. Nor does this rule authorize element-wise conversion of array storage or numeric conversion searches to disambiguate tagged alternatives.

### Mixed integer comparisons

Integer `==`, `!=`, `<`, `<=`, `>`, and `>=` compare mathematical values across signedness and widths. The result is bool; no common numeric result type or explicit cast is required. This rule applies even when neither operand type contains the other's entire range, such as i64 versus u64. Safe and unsafe modes have identical comparison semantics.

A negative signed value is less than every unsigned value and is never equal to one. Nonnegative signed values compare with unsigned values by magnitude, without truncation or conversion to a type that cannot represent them. For example, signed -1 compares less than unsigned 1, never as a large positive integer.

Operands evaluate once, left to right, under ordinary lifetime/effect rules. The backend must implement value-correct comparison rather than inherit C's usual mixed signed/unsigned conversions. A sign test followed by a suitable magnitude comparison can handle the mixed case without requiring a wider integer type. This specifies behavior, not a tested lowering implementation. Floating-point comparisons and integer/float mixtures are separate contracts.

### Unevaluated type queries

`typeof(expression)` is a type expression. It supplies the operand's checked
static type, not a value. Names and operations in the operand must be valid, but
no operand code executes: calls, assignments, allocation, destruction, and
reference acquisition have no runtime effect. A declared but uninitialized
variable can supply its type. Querying a reference's type does not read its
possibly expired referent. Neither operation initializes or revives storage for
subsequent evaluated expressions.

The operand is checked without a destination-type hint. Within a generic body,
the query is checked for the concrete specialization. The resulting type may
appear in a composite annotation or a cast target. An explicit function result
may use `typeof(parameter)`; this is not return-type inference from the body.
Calls used in signature queries require their target signatures, including
forward-declared functions. A cyclic signature dependency is rejected with
`LYC345`, rather than assigning a provisional result type or executing a body.

```lyric
var source:i64
let value:typeof(source) = 7
let converted = 3 as typeof(source)
// source is still uninitialized here.
```

### Explicit integer conversions

`value as Type` converts an integer value to the named integer type. The right operand is a type expression, including a declared generic type parameter, not a value expression whose type is inferred as the target. The target may use `typeof(expression)`, which supplies a type without evaluating its operand.

In safe mode, `as` preserves the mathematical value when it is representable in the destination type. A statically known out-of-range conversion is a compile-time error; a dynamic out-of-range conversion produces checked failure. In unsafe mode, integer `as` may use an unchecked C conversion. Representable values retain their mathematical value; out-of-range inputs inherit the backend conversion behavior rather than a promised modulo result.

`value !as Type` explicitly requests modulo-width conversion in every mode, including safe mode. It is appropriate for intentional truncation or signedness reinterpretation. It does not report overflow merely because bits are discarded. Widening a negative integer under modular conversion uses its mathematical value modulo the destination width, not zero-extension of the source bit pattern.

```lyric
let small = large as u8       // checked in safe mode
let low_byte = hash !as u8    // explicitly modulo 256
```

Evaluate the converted operand once. The target type expression is resolved statically and has no runtime evaluation. `as` and `!as` have the same cast precedence and association; `!as` is the wrapping-cast operator, not a postfix unwrap followed by a cast. Parenthesize an optional unwrap when needed, for example `(optional!) as u8`. No `!as` wrapping behavior is implied for floating-point, reference, or arbitrary class conversions.

The C backend must preserve representable ordinary conversions and the defined modulo result of every explicit `!as`, without relying on implementation-defined out-of-range signed casts for those guaranteed results. An out-of-range ordinary `as` in unsafe mode is the explicit exception. Integer casts do not manufacture object references or bypass reference/lifetime checks. Generic casts are valid only when the actual constrained/specialized operand and target types support the operation.

### Integer shifts

Shifts manipulate fixed-width bit patterns rather than perform checked multiplication or division. For an N-bit left operand, the result has the same integer type and width:

- `<<` discards bits shifted beyond the width and fills low bits with zeros, for signed and unsigned operands. Discarded bits do not cause arithmetic-overflow failure.
- `>>` on unsigned operands fills high bits with zeros.
- `>>` on signed operands replicates the sign bit (arithmetic right shift).

The shift count must be an integer. Safe mode requires `0 <= count < N`; a statically known invalid count is a diagnostic, and a dynamic invalid count produces checked failure. Unsafe mode omits the count check and does not normalize the count. Counts outside `[0, N)` may reach the C operator and inherit its behavior, including undefined behavior. Valid counts retain the same fixed-width result in both modes. Operand evaluation remains left to right and occurs once.

```lyric
// Division and arithmetic right shift intentionally differ for negatives:
assert_eq(-7 / 2, -3)
assert_eq(-7 >> 1, -4)
```

For valid counts, the backend must preserve these semantics without invoking C undefined behavior. Native signed right shift may be used when the supported C target guarantees arithmetic sign extension; otherwise lower sign extension explicitly. Left shift operates on an unsigned representation of the required width; small integer promotions must not accidentally turn it into overflowing signed arithmetic. Signed right shift must preserve sign extension explicitly where the backend's guarantees do not establish it. Reinterpretation of result bits must preserve the source signed type's defined representation, not rely on an unchecked out-of-range C conversion. Zero-count paths must not construct an auxiliary shift by N. These are lowering obligations, not evidence that a shift implementation has been tested.

### Integer division and remainder

Integer division truncates toward zero. A nonzero remainder has the dividend's sign: `-7 / 3` is -2 and `-7 % 3` is -1. Division or remainder by zero produces a checked programming failure in safe mode. Unsafe mode may execute the unchecked C operator for these invalid inputs.

For signed minimum divided by -1, safe division produces checked overflow failure; unsafe division may inherit unchecked C behavior. The remainder for signed minimum and -1 is zero in either mode: it is a valid safe-mode operation, so even unsafe emission must handle it before evaluating C `%`, which would otherwise have undefined behavior.

A safe C11 lowering can first reject a zero divisor, then handle the signed-minimum/-1 pair explicitly, and only then evaluate C `/` or `%`. Both safe operators require this guard, not just division. Unsafe division can use `/` directly; unsafe remainder retains only the signed-minimum/-1 result handling. The ordinary defined C cases provide truncation toward zero and the required remainder sign. The failure branches call the runtime's non-returning checked-failure diagnostic; they do not return a fake arithmetic value.

A standalone 64-bit C probe of this guarded arithmetic recipe passed 271 checks each under Apple Clang 21 on ARM64 at -O0, -O3, and -O3 with undefined-behavior sanitization. It checked failure classification rather than executing Lyric's not-yet-implemented fatal diagnostic. The local `gcc` executable is also Apple Clang, so this is not independent GNU GCC or cross-target verification. The test's wider-integer oracle is not required by the lowering recipe.

Overflow checks have a real potential cost, especially for signed arithmetic; no zero-cost claim is made. Safe default behavior and explicit wrapping/unsafe choices make that tradeoff visible rather than dependent on optimization level.

### Floating-point values and arithmetic

The floating-point type names are `f32` and `f64`; there is no built-in `float` alias. `float` remains an ordinary identifier. Unsuffixed floating literals default to `f64`.

`f32` and `f64` use IEEE 754 binary32 and binary64 behavior respectively. Ordinary floating-point arithmetic does not use the integer-overflow failure rule: overflow produces appropriately signed infinity, invalid operations such as 0.0/0.0 produce NaN, and underflow follows IEEE rounding with subnormal values rather than silently flushing them to zero. Positive and negative zero compare equal.

NaN compares unequal to every value, including itself. Equality with NaN is false, inequality is true, and ordered comparisons involving NaN are false. These rules apply in safe and unsafe modes; disabling integer/bounds checks does not authorize different floating-point values.

The backend must not silently enable fast-math assumptions that discard NaNs, infinities, signed zero, or subnormal behavior. C is a suitable lowering language on conforming supported targets, but portable C alone does not promise these properties. A C backend must verify that its float/double representations match binary32/binary64 and select compiler/runtime settings preserving the specified behavior. Targets or configurations that cannot provide it must be rejected or use an explicitly specified conforming implementation, not silently change the language.

### Original-width floating-point bit extraction

The builtins `f32_bits(value: f32) -> u32` and
`f64_bits(value: f64) -> u64` return the IEEE binary32 or binary64 encoding of
their parameter value. They evaluate their argument once. This is representation
extraction, not numeric conversion: in particular, the sign of negative zero is
preserved. Normal call conversions still apply; an f32 argument to `f64_bits`
is first widened under the ordinary f32-to-f64 rule. Use `f32_bits` to inspect
the original binary32 representation.

No reverse bit constructor or general reinterpretation operation is implied.
Unsupported target encodings must be rejected rather than silently return a
host-dependent integer. NaN payload preservation across preceding computations,
argument conversions, or platform ABI operations is not newly guaranteed.

### Full-width unsigned multiplication

`mul_wide_u64(left: u64, right: u64) -> (u64, u64)` returns the exact
128-bit mathematical product as `(low, high)`, where the product equals
`low + high * 2^64`. Both arguments follow ordinary call typing and are
evaluated exactly once, left to right. Every pair of `u64` values is valid;
there is no overflow failure. Results are identical in safe and unsafe modes,
at every optimization level. The operation allocates no dynamic storage and
does not introduce a public 128-bit scalar type. A backend may use a supported
wide integer extension or an equivalent portable limb algorithm.
Ordinary `u64` multiplication retains its existing overflow contract.

### Implicit floating-point conversions

`f32` converts implicitly to `f64`. Finite binary32 values are exactly representable in binary64; widening preserves infinities and signed zero and preserves NaN classification without promising preservation of a particular NaN payload encoding. Mixed f32/f64 arithmetic and comparisons widen the f32 operand to f64 and use f64 operations.

Conversions between integer and floating-point types require an explicit cast in either direction, even when a particular value or a particular source integer type could be represented exactly. Mixed integer/float arithmetic and comparisons are rejected until the programmer explicitly chooses a conversion. This is a simple category boundary, not an attempt to infer whether the current value happens to fit. Likewise f64-to-f32 narrowing requires an explicit cast.

```lyric
let wider: f64 = narrow_f32
let approximate = count as f64
let integer = measurement as i64
```

These examples specify when conversion must be explicit; the rounding and failure rules follow below. Ordinary literal contextual typing remains distinct from converting an already-typed integer variable. No implicit conversion changes writable reference or array-storage types.

### Explicit floating-point conversions

An explicit integer-to-float `as` conversion rounds to the destination floating-point precision. Low-order precision loss is permitted; exact representation is not required. Explicit f64-to-f32 conversion likewise rounds to f32, allowing sufficiently large finite magnitudes to become signed infinity and sufficiently small magnitudes to become subnormal or zero. Existing infinities and NaN classification are preserved where applicable; no particular NaN payload-bit mapping is promised. Detailed rounding-mode policy follows the floating-point environment contract rather than introducing a separate per-cast mode here.

A float-to-integer `as` conversion truncates toward zero, then requires that the resulting mathematical integer be representable in the destination type. For example, `3.9 as i32` is 3 and `(-3.9) as i32` is -3. NaN, infinity, or an unrepresentable truncated result produces checked failure. A statically known invalid conversion is a compile-time diagnostic.

Unsafe mode omits these float-to-integer runtime checks and uses an unchecked C cast for inputs that safe mode rejects. Statically invalid conversions are admitted in unsafe mode without the safe-mode conversion diagnostic. Finite representable values still truncate toward zero; NaN, infinity, and out-of-range inputs inherit backend behavior. This does not authorize fast-math changes to valid floating-point arithmetic. `!as` is restricted to integer-to-integer conversion; it does not define floating-point wrapping, saturation, or reinterpretation.

In safe mode, the C backend must establish finiteness and the representable range of the truncated value before executing a float-to-integer cast. It may not cast first and inspect the result afterward, or rely on an out-of-range C conversion. Boundary tests must include destination extrema, nearby fractional values, NaN, infinities, and the fact that converting a large integer bound to a float can round that bound outward. A naive comparison against a rounded integer maximum is not sufficient. These are required lowering/conformance cases. The focused Chapter 21 graders exercise implemented casts and their diagnostics; their scope and remaining limits are recorded in [the development evidence](book/notes/ch21-development.md).

### Initial C behavior and preferred contraction implementation

Initially, Lyric may use the selected C compiler's ordinary floating-point contraction and intermediate-evaluation behavior on a supported IEEE target. The toolchain must record the compiler/version and relevant floating-point options so this behavior can be reproduced. It does not initially promise identical last-bit results across compilers, optimization settings, or targets. In particular, `a * b + c` may be fused when the selected C configuration permits it. This is an explicit initial implementation allowance, not a claim that separate and fused evaluation are numerically identical.

The preferred later implementation is controlled contraction: preserve separately written operations by disabling implicit multiply-add contraction, and expose explicit `fma(a, b, c)` for one-rounding fused semantics. A C backend can map binary32/binary64 operations to C's `fmaf`/`fma` facilities and use compiler options such as `-ffp-contract=off` for ordinary expressions. Hardware acceleration is target-dependent; a library implementation may provide the semantics. This is a preferred implementation direction, not a tested or required initial intrinsic/API.

The initial allowance does not authorize general fast-math assumptions that violate the NaN, infinity, signed-zero, or subnormal requirements above. Detailed rounding-mode exposure and excess-precision policy remain to be specified. No initial cross-target bit-identical evaluation is promised. Local floating-point lowering and target checks are recorded in [Chapter 21 development evidence](book/notes/ch21-development.md); those bounded results are not an exhaustive IEEE-754 or cross-target proof. Explicit floating-point/integer casts, implicit conversions, and mixed operations follow the preceding conversion rules.

## 15. Concurrency, class access, and storage

### Memory-safety guarantee and its limits

Safe Lyric must prevent concurrent operations from violating memory validity. Accepted safe programs must not perform use-after-free, out-of-bounds access, double-free, uninitialized storage reads, or accesses through corrupted or incompatible references because of thread interleaving. A checked failure must stop the operation before an invalid memory access under Section 8's failure rules. This requirement covers generated code and runtime operations as well as source-level accesses.

Memory safety does not guarantee atomicity of multi-operation application logic, freedom from deadlock, deterministic results, or general concurrent application correctness. For example, separately valid atomic reads and writes may still lose an application-level update. Such a logical race is distinct from an unprotected memory access. Progress obligations stated elsewhere in this chapter still apply; the absence of a general deadlock-freedom guarantee does not waive them.

Class lifetime/allocation locks are necessary protection in this design, but are not alone sufficient for this guarantee. Payload accesses, dynamic-array storage, counted references, maintained relationships, and publication of initialized objects also require enforceable safety contracts. The compiler must reject safe-language operations whose required protection cannot be established; unchecked programmer discipline is not a substitute. The precise permitted mechanisms and source contracts remain open where identified below. Until those contracts are complete and enforced, the class-lock design alone does not establish memory safety for the full concurrent language.

The backend must preserve these requirements. In particular, ordinary conflicting non-atomic C accesses without the required synchronization can constitute a C data race with undefined behavior; they cannot be emitted as supposedly harmless nondeterminism in safe Lyric. Permitted concurrent operations must lower to defined accesses under their synchronization, atomicity, or confinement contracts. Explicit unchecked operations and foreign code that violates its declared contracts are outside the safe-language guarantee, not exceptions silently admitted within it.

### One per-class lifetime and allocation lock

The agreed starting point is one reader–writer lock per class, aligned with its allocation storage. It protects object lifetimes and allocator state, not every shared payload mutation:

- **Shared access** permits obtaining and using references to existing objects of the class. Multiple threads may hold shared access simultaneously. None may create or destroy an instance of that class while holding only shared access.
- **Exclusive access** permits creating, using, and destroying objects of the class. It excludes other threads' shared and exclusive access for the duration of the protected region.

“Reader” describes lifetime access, not field immutability. Shared lifetime access may accompany field writes when separate data-synchronization rules permit them. It does not by itself make conflicting reads and writes safe.

Creation and destruction both require exclusive class access. Allocation/free-list operations, slot reuse, allocator metadata growth, and SoA backing-storage updates occur under that protection. Generated allocator helpers therefore need no additional per-class allocator mutex or recursive locking: they require the caller's exclusive access and perform ordinary allocator-state updates within it. Create/delete are thread-safe complete operations because protection is established around them, not because each internal helper locks independently. Construction failure cleanup obeys the same access requirements.

Different classes have distinct locks. Generic specializations with distinct allocation storage have distinct lock identities; if an implementation shares allocator storage, it must also share its protection. The same physical mutable allocator state must never be accessed under unrelated locks.

This intentionally serializes creation against all existing users of the class. AoS chunk allocation preserves existing record addresses, whereas SoA growth may relocate property backing. Exclusive access prevents another thread from performing that growth while a user holds shared access; it does not preserve a field borrow across potentially invalidating allocation performed by the same thread. The stable-borrow rules still apply within an exclusive region. A region creating Nodes needs exclusive Node access, just like a region destroying Nodes. The simplicity trades away allocation/read concurrency; no throughput or latency benefit is claimed without measurement. Separating allocator synchronization later would be a deliberate design revision, not an implicit second lock in this model.

### Payload and relationship synchronization is separate

Shared lifetime access prevents another thread from deleting an object; it does not prevent other shared holders from mutating it. Shared mutable fields, relationship links, and object-owned dynamic arrays need independently checked data-synchronization contracts, such as guarded-by/must-hold rules, confinement, or supported atomic operations. The exact guard syntax and allowed mechanisms remain to be specified. Unknown protection is not permission to accept a data race.

A relationship update must preserve both ends under the relevant data guards as well as hold the required endpoint lifetime access. Following a relationship to acquire a reference must protect the relationship read too. Borrow acquisition and the entire usable lifetime of an array-element or range borrow must be protected against concurrent resize/replacement that could invalidate its storage. Class lifetime protection does not make ordinary owned-array backing stable. For example, one thread may resolve and bounds-check an element while another resizes the array and frees its old backing before the first thread accesses it. Shared lifetime access by both threads keeps the owner alive but does not make this sequence safe. The required data-protection contract must prevent invalidation from acquisition through the borrow's last possible use, not merely make the initial base-pointer load atomic. Single-threaded static checks do not by themselves exclude another thread's relocation.

Value classes follow the same lifetime/allocation modes. Concurrent counted retains/releases still require a safe count-update protocol: shared lifetime access alone does not serialize count changes. Any release that may run destruction requires exclusive access for the affected classes, or a specified deferred-finalization boundary that obtains it. Whether count updates use atomics or another checked protocol remains runtime design; no unsynchronized count updates or implicit shared-to-exclusive upgrade are authorized. An owning counted handle may preserve an object's lifetime across access regions, but it does not authorize unprotected mutable-payload access.

Thread-confined local scalar and array values need no class lifetime lock. Shared global mutable storage requires its own data guard. A global slot's lifetime does not guarantee the lifetime of the object it currently names. Object/class confinement-based lock elision requires proof covering actual shared allocator storage and lifetimes; it is not implied merely because two threads use different objects.

### Reference acquisition and use

Acquire at least shared class access **before** obtaining a borrowed reference to a shared object or object-owned storage. Reading a raw pointer first and locking afterward is unsafe: deletion and slot reuse could occur in between. Obtain references through a protected maintained relationship or another explicitly lifetime-safe source; root publication and acquisition contracts remain to be completed.

Lifetime protection remains continuously held across use of the borrow. Releasing it ends the validity of affected borrowed references, including references in aggregates, closures, array elements, and borrowed ranges. Reacquiring access does not resurrect them. Reacquire references through still-valid maintained state under the appropriate lifetime and data protection.

A reference passed into a helper carries its owner provenance and access requirements. Helpers reuse access already held rather than independently reacquiring the same lock. The checker must preserve these obligations through calls and specialization; opaque calls need conservative contracts. Exclusive access satisfies a shared requirement, but shared access cannot satisfy an exclusive requirement.

A region that may create or destroy instances must obtain exclusive access before those operations and before acquiring borrows it will retain across them. Do not upgrade shared access while retaining it: two upgrading readers could deadlock. Ending a shared region and starting an exclusive one is possible only after ending its borrows and then reacquiring/rechecking objects under the new protection; that gap is not an atomic upgrade.

The intended efficiency comes from amortizing protection across a region of work rather than locking at every field access or reference copy. Region boundaries and their source spelling remain to be finalized. Long-lived regions can delay creation/destruction, and class-wide exclusion affects unrelated objects of the same class. Writer progress and scheduling/fairness policy need an explicit implementation contract; a particular reader–writer lock's behavior must not be assumed.

### Layout-specific class storage

AoS and SoA both reuse a free object before extending the population; destruction completes cleanup before returning its storage to the free list. Live objects are not compacted by swap-removal. Reusing storage does not revive any destroyed object reference or borrow. Allocation/free-list operations remain under exclusive class access in concurrent programs; generated helpers do not acquire an additional allocator mutex. That concurrency protection is a separate requirement, not a claim that the single-threaded bootstrap implements it.

Production AoS handles are actual typed object pointers, with C `NULL` representing null and empty holders. Object records contain their allocator next-free pointer and, for counted classes, their reference count. Records live in fixed nonmoving chunks. A growable directory of chunk pointers may move without moving the records. Chunk positions are allocator bookkeeping, not the representation of live object handles.

Production SoA handles are 32-bit unsigned indices. Index zero is reserved for null and empty holders; valid object indices are 1 through `2^32 - 1`. Exhaustion must fail before narrowing or wrapping; this representation bound does not promise that the machine can allocate that many objects. Every property has its own growable array, including separate next-free metadata and reference-count metadata (the latter only for counted classes). Next-free entries use the 32-bit index format; reference counts remain 64-bit. Property backing may relocate when the class population grows; subsequent field accesses resolve against current backing. A previously acquired field borrow does not re-resolve, and cannot survive an operation that may relocate its selected storage if it is used afterward. Both layouts use the same conservative source acceptance rule: class allocation may invalidate existing field borrows even when the selected AoS representation or a particular spare-capacity state would avoid relocation. Creation alone does not destroy existing object identities.

Runtime-debug output may use a distinct representation: monotonically fresh 64-bit allocation identities, a mapping to reusable physical slots, and `UINT64_MAX` as its empty/null sentinel. Production output contains no identity mapping or debug lifecycle instrumentation. Neither representation's empty bits establish source-level initialization of a nonnullable value.

Object destruction invalidates object references and owner-dependent field borrows under the class destruction rules. Class accesses, allocation and destruction expose their storage/lifetime effects to checking, including through helpers and constructors. Generated operations and counted releases cannot conceal their transitive effects.

An ordinary dynamic array owned by an object may independently resize or relocate under Section 5. Its descriptor and its backing are distinct storage dependencies. Element and range borrows require stable backing throughout their usable lifetime, with acquisition checks and required data protection. Same-thread invalidating operations are rejected before a later stale use; concurrent interference must be excluded by the protection contract. Holding an object index alone protects neither its continued lifetime nor a borrowed field address.

This design does not require full-index-space virtual reservations. Allocation byte arithmetic and index capacity must be checked before allocation, and allocation failure follows the fatal-allocation contract. Shared-library unload and storage teardown must not release backing while live objects or accesses require it; exact module-lifetime coordination remains to be specified.

### Field-specific array payload storage and compact representations

**Planned performance requirement; implementation deferred beyond bootstrap.** Compiler-managed locality must extend beyond contiguous SoA descriptors to the dynamic-array payloads owned by the same field of a class. The bootstrap may use ordinary C heap allocation for each payload. That is a correctness-first implementation boundary, not the intended final performance design. Field-specific allocation, compaction, and compact metadata are required upgrades in the plan to win representative application benchmarks; no speedup is established merely by specifying them, and self-hosting need not wait for them.

Each array-valued class field has a dedicated growable payload heap. New nonempty payload blocks are appended at its high-water end, avoiding an independent general-purpose heap allocation for each object’s array. When the heap cannot accommodate the request, grow its backing by approximately 50%, or enough to satisfy the request if larger. Check index, capacity, alignment-rounding, and byte-size arithmetic before allocation; preferred extra capacity must not turn a valid request into a needless limit failure. This field heap is distinct from the SoA array containing the owner descriptors.

Deleting an array or moving its payload to a new, larger block at the heap end leaves a hole. Each hole stores two integers of the heap-index representation: the next-hole index and the hole’s size. Every allocated nonempty block must therefore reserve enough physical space to become such a hole later, even when its logical payload is smaller than that header. Round physical block extents and starts to the required alignment. Padding and hole headers are allocator metadata, never live elements or part of the array’s logical length. Exact index units, hole-size units, splitting/coalescing policy, and hole reuse policy remain implementation decisions to specify before building the allocator; the append-at-end fast path is the intended starting point.

Alignment must satisfy both the hole metadata’s index type and the array element type, including any wider alignment required by nested descriptors or other supported elements. Aligning only to a small index width is insufficient for a more strongly aligned element type. The initial allocation base and every block boundary must meet those requirements. Do not rely on unaligned typed C accesses or on a particular processor tolerating them. Checked alignment and minimum-block calculations must include their padding in heap-capacity accounting.

Compaction packs live payload blocks and updates their owning objects’ descriptors. Heap growth that relocates the backing must likewise preserve every live owner’s access to its payload, through the chosen indexed representation or complete descriptor updates. Neither operation may leave stale owner pointers. Object slots and object-reference indices are not compacted or renumbered. Payload relocation preserves logical values and ownership: it is a move, not an ordinary array-value copy, and must not invoke finalizers or introduce retain/release operations merely for moved elements. Removed elements still undergo their normal logical cleanup before their storage becomes a hole.

An explicit generated compaction operation is permitted only when no still-needed borrow points into storage it may move. Owner descriptors remain the authoritative holders and are updated as part of the operation. A borrow of a descriptor that stays in place is distinct from a borrow of its payload; nested descriptors inside moved payloads are themselves moved storage. Growing one array can relocate the shared heap for that field and therefore invalidate payload borrows from other objects’ arrays in that same heap. Checking must expose this shared allocation effect through helpers, constructors, and compaction; it cannot retain the bootstrap assumption that every payload reallocates independently. Concurrent protection must cover the actual shared heap; the full concurrency protocol remains separately unresolved.

Array declarations must eventually be able to select smaller maximum-length/count representations, including `u8`, `u16`, and `u32`. Object classes must likewise support a selectable object-reference index width, so arrays of object references and object fields do not pay for unnecessarily wide handles. These are separate limits: a short individual array does not imply that the entire field heap, or the class population, fits in that same width. The heap-index width controls its hole header. Define and check each applicable representable limit before truncating, allocating, or exposing a value. Explicit source spelling, defaults, generic/type compatibility, byte-layout consequences, and exhaustion diagnostics remain open; no new grammar is implied by this requirement.

The planned object-reference representation reserves index zero for null and does not allocate a live object in that slot. Smaller index widths must account for that reservation and any other internal sentinel in their usable capacity. Null representation does not make a nonnullable source reference accept null. The bootstrap currently uses a different internal empty-holder/free-list sentinel; adopting the compact representation requires an explicit backend transition, not a claim that zero is already reserved in the implementation.

**Empty and reserved arrays:** an array with zero capacity owns no payload block. An empty array may have nonzero capacity after explicit `reserve(n)`; length zero alone does not imply absence of allocated storage. Reserved capacity remains available until an operation relinquishes that storage. Explicit `resize(0)` releases the block and sets both size and capacity to zero, including when length was already zero. In a field-specific heap, releasing the block creates a hole; it need not return the shared heap backing to the operating system. The existing `truncate` operation retains capacity, including when truncating to zero. Ordinary destruction and replacement also perform their normal ownership cleanup.

**Observable capacity:** `capacity(array) -> u64` reads the selected descriptor. Independent value copies have initial capacity equal to length at every nested level; references observe the original reservation. Copy-elision must preserve those observations. Compact representations do not change the public query type.

### Cross-class requirements and acquisition proposal

The compiler infers conservative transitive class-access requirements from object use, creation, destruction, generated cleanup, callbacks, and final hooks. A class used without creation/destruction requires shared access; a class that may be created or destroyed requires exclusive access. Exclusive mode wins when requirements combine. Access requirements must cover all reachable calls in recursive groups, and generic specialization must carry all participant/role bindings. Unknown external effects cannot be treated as no effects.

A constructor or destructor may touch several classes. Destruction needs exclusive access for every class it may destroy, and at least shared access for surviving parent/other objects it uses. Detaching links also requires the appropriate data guards; exclusive access to the destroyed child's class alone does not protect every parent field. Generated counted releases and final hooks contribute their full requirements.

**Proposed initial acquisition discipline:** acquire the complete required lifetime-lock set and modes before a region, in one process-wide stable order. Helpers reuse held access. Nested regions use subsets with no stronger modes; no new class lock or shared-to-exclusive upgrade is acquired midway through the region. This is a proposed protocol, not an approved source grammar. Explicit outer regions with compiler-inferred sets/modes are the current recommendation; exact boundaries, syntax, and diagnostics remain for review.

Lock identities and their order must be consistent across dependencies and actual allocator storage. Ordering the lifetime locks alone does not establish safe ordering with payload guards, foreign locks, channels, or joins. Their combined acquisition/blocking contract remains to be specified. Do not infer deadlock freedom from the lifetime-lock ordering proposal alone.

### Same-thread destruction and safe loops

Lifetime locks exclude interfering threads; they do not make the current thread's destructive operations harmless. Ordinary class-wide invalidation applies inside exclusive regions. Creation alone does not invalidate existing object references, though constructor calls can have other destructive or mutating effects.

Exclusive class access does not authorize invalidating an active traversal. Ordinary relation loops do not permit consumer structural membership mutation or destruction of the current item. A non-destructive loop can share lifetime access with other threads, but its collection traversal also needs protection against conflicting structural mutation by other shared holders. Deletion-tolerant iteration is deferred.

### Finalizers, blocking, and thread communication

Every deferred-finalizer execution point must account for transitive destruction effects, exclusive lifetime access to classes it may destroy, and applicable data guards. A finalizer needing stronger modes or new locks must defer to a suitable specified boundary rather than upgrade or reclaim without protection. Exact boundaries and orderly-shutdown guarantees remain open.

Blocking waits, joins, foreign callbacks, and lock release need explicit checked contracts. In particular, a thread must not hold lifetime access while waiting for work that needs conflicting access without a protocol establishing safe progress. Compiler inference of lock requirements is not a proof of arbitrary external wait behavior.

Lifetime/allocation locking does not by itself specify publication, thread entry, spawn, channels, cancellation, or joining. These operations must transfer values or use maintained relationships/other explicitly safe lifetime mechanisms; borrowed pointers cannot be placed in queues as unchecked escapes. Full concurrent-language support is not established merely by specifying a class lock.

Foreign functions need truthful creation, destruction, mutation, escape, and lifetime/data-lock contracts. Unknown effects are not harmless. Native code violating its contracts is outside the safe-language guarantee; keep that trust boundary small and explicit.

## 16. Standard-library contracts

### Assertions

Native compilation and C emission accept one optimization level, `-O0`, `-O1`, `-O2`, or `-O3`, defaulting to `-O0`. Native compilation forwards the selected level to the C compiler. With standalone `--emit-c`, the level selects Lyric emission policy; the consumer must separately pass the corresponding optimization flag when compiling that C. Duplicate levels and optimization flags on non-emission inspection commands are rejected.

Optimization does not change the selected safety or numerical contract. Level zero retains Lyric diagnostic call-stack bookkeeping. Levels one through three omit that bookkeeping unless `--debug` explicitly requests diagnostics. Immediate source locations remain available for retained runtime checks; optimized non-debug failures need not include the source call chain. Debug diagnostics and optimization are independent: `-O3 --unsafe --debug` deliberately requests diagnostic overhead, while `-O3 --unsafe` omits that overhead. No optimization level implicitly enables fast-math or removes required ownership effects.

In safe mode, the ordinary standard function `assert(condition: bool) -> unit` evaluates its sole argument exactly once. True returns unit silently. False terminates the process with a fatal assertion diagnostic at the call site; it is not a recoverable error and promises no cleanup. Diagnostic instrumentation may additionally report the active call trace; optimized execution need not preserve a complete source-level stack. The compiler reports `LYR010: assertion failed` and exits 1. Constant false remains a runtime failure rather than a compile-time rejection. No custom-message parameter is provided.

Safe assertions remain enabled at every optimization level. In `--unsafe` mode, assertions return unit without evaluating their condition: the condition is still parsed and statically checked, but none of its runtime effects occur. Programs must not put required effects in assertion conditions if they are intended to run in unsafe mode. This erasure is a mode contract, not an optimizer inference that the condition is true. Lyric assertions are not C preprocessor assertions and do not depend on `NDEBUG`.


This section specifies the retained and upgraded compiler-oriented library surface while distinguishing completed behavior from explicitly incomplete API contracts. A signature inventory is not a complete library specification: every operation also needs defined failure, ownership, mutation, lifetime, and edge behavior. The numeric and storage rules elsewhere in this document apply to library code too. The numeric parsing APIs below use Result. Historical operating-system boolean/tuple signatures have not yet been uniformly revised; their presence does not select a second `?` propagation protocol.

String is the [u8] alias specified in Section 4. Unicode-aware iteration and transformations are separately specified library operations. A byte is not a Unicode character.

`Sym` interns strings and caches hashes. Hash collisions are resolved by actual key equality; interning does not make hash equality sufficient. `Dict<K,V>` requires consistent hashing and equality.

Library containers obey the same lifetime, effect, and relationship rules as user code. They are not exceptions that can hide stale references from the checker.

### Library source as the baseline

The inspected original `stdlib/std.ly` and `stdlib/string.ly` provide the baseline for these choices: relation-backed owned entries, interned names with cached hashes, entry-returning dictionary lookup, a byte-array StringBuilder, and byte-oriented string utilities. These are ordinary Lyric libraries, not compiler-privileged object categories. Their implementations must satisfy the same constructor, relation, value, borrow, and effect rules as application code. Effects are inferred from available bodies; public contracts state required behavior rather than prescribing their algorithms.

Porting does not copy every old behavior. In particular, equal hashes cannot substitute for key equality; manual trusted ref/unref operations and permanent classes are not restored; shared array backing on ordinary assignment/parameter passing is not restored; and parent teardown must not pre-detach children before their final hooks. Source-defined behavior is evidence for a contract, not authority to preserve an implementation defect. The comparison and adaptation decisions are recorded in [the stdlib adoption note](reviews/stdlib-adoption.md).

### Core and conversion

| Operation | Baseline contract |
|---|---|
| `len(array_or_string)` | Return byte/element count as `u64` |
| `append(array, element)` | Return an independent array value with element appended; no mutation of the input array. Use writable array push/append for in-place mutation |
| `print(text)`, `println(text)`, `eprint(text)`, `eprintln(text)` | Write one byte string to stdout/stderr; the `ln` forms append LF. Construct formatted text with an f-string. |
| `to_string(value)` | Default typed formatting of bytes, bool, integers, or f32/f64; no implicit user-object display. |
| `isnull(optional)` | Return whether absent |
| `panic(message)` | Report a checked programming failure with source location and stack trace, then terminate the process under Section 8 |
| `exit(code)` | Terminate process with explicit status |
| `itoa(i64)` | Decimal string |
| `parse_int(string)` | `Result<i64>`; strict full-input decimal parsing below |
| `atoi(string)` | Compatibility alias for parse_int, with the same Result return |
| `parse_float(string)` | `Result<f64>`; strict decimal parsing below |
| `char_to_string(u8)` | One-byte string |
| `string_to_bytes(string)` | `[u8]` identity-by-value helper; does not grant shared writable backing |
| `bytes_to_string([u8])` | string identity-by-value helper; no encoding validation or conversion |
| `hash_string(string)` | `u64` hash; not equality |
| `sym(string)` | Interned symbol |
| `invalid_argument(string)` | Non-OK Status for an invalid argument; the full standard-code factory inventory remains to be specified |

The initial output convenience functions accept exactly one byte-string value: `func print(text: string)` and `func println(text: string)`. Both return unit. `print` writes the supplied bytes to standard output without interpreting a format string or adding separators; `println` additionally writes LF. Output failure must report a diagnostic and terminate with a nonzero process status rather than silently succeed. These convenience operations are not recoverable Writer operations; the latter retain their Result-based contract. General formatting, multiple arguments, and the remaining output functions require their own completed contracts before implementation.

The original `any...` printing sketch is superseded by one-byte-string output and typed f-string construction. This increment introduces neither variadic arguments nor a dynamic `any` type. Application formatting remains explicit ordinary calls.

### Concatenation

String `+` concatenates bytes in left-to-right order. Array `+` concatenates two array values of the same element type, preserving each operand's element order. The operands evaluate once, left to right; the result is an independent value and neither operand is mutated by concatenation itself. Nested arrays copy by the ordinary recursive value semantics; class-reference elements copy references, with counted retention where applicable. No element-wise numeric coercion or implicit stringification is introduced by `+`.

```lyric
let greeting = "hello " + "Lyric"
var joined = [1, 2] + [3, 4]
assert_eq(joined, [1, 2, 3, 4])
```

Empty operands are valid. Result-length and allocation-size calculations must not overflow into invalid memory access; exceeding the supported length is a checked failure before constructing an invalid result. General allocation failure follows the runtime's separately specified policy. `+` uses additive precedence; this adds no general operator-overloading facility.

### Arrays

Preserve the operations `len`, `is_empty`, `push`, `append`, `pop`, `contains`, `index_of`, `first`, `last`, `sort`, `reverse`, `clear`, `remove`, `extend`, `slice`, and string-array `join`.

Array `len()` and its `length` alias return `u64`, matching the free `len(array)` operation.

The canonical growth methods require a writable array receiver and return `unit`: `reserve(n: u64)` ensures capacity of at least n without changing size or shrinking capacity; `resize(n: u64)` changes size, releasing removed elements or initializing added elements to their typed defaults, with `resize(0)` also releasing reserved backing and setting capacity to zero; `truncate(n: u64)` shrinks size to n when n is smaller and otherwise does nothing. `push(value: T)` appends one supplied element by value. `resize` growth requires a defaultable element type; `reserve`, `truncate`, and `push` do not require a default value. Growth may relocate backing storage and must respect live stable borrows. Allocation-count and byte-size overflow fail before allocation; allocator failure follows the fatal out-of-memory policy.

Baseline results: `first` and `last` return `T?`; `index_of` returns `i32` with -1 for not found; `pop` returns T; mutators return `unit`. Empty pop, equality requirements, sort ordering/stability, invalid ranges, and remove-not-found behavior need explicit rules rather than backend defaults.

Aliases such as `length`/`len`, `find`/`index_of`, and `push`/`append` are compatibility conveniences. KISS can select one canonical spelling, but removal must be documented rather than accidental.

### Byte-string utilities

The canonical text operations are the existing str_* free functions. Because string is [u8], an ordinary array method such as contains takes an element (u8), not a substring. Use str_contains for substring search; no nominal-string dispatch changes the meaning of an array method. Thin convenience aliases may be provided only when unambiguous and behaviorally identical, not as a second competing API.

Retain these source-defined contracts:

- `str_index_of(text, needle) -> i32` returns the first byte offset or -1; an empty needle matches at zero. `str_contains` tests this result. Empty prefix/suffix matches in str_has_prefix/str_has_suffix.
- `str_split(text, separator) -> [string]` preserves empty parts, including trailing empty parts. An empty separator splits into individual one-byte strings; empty input with empty separator yields an empty array.
- `str_split_n(text, separator, n) -> [string]` returns `[text]` for n == 1; n <= 0 has the same behavior as str_split. For n > 1 it yields at most n parts, with the final part retaining the unsplit remainder. With an empty separator, split at byte boundaries under that same limit, rather than repeatedly matching without advancing. Empty input with empty separator yields an empty array except the explicit n == 1 case.
- `str_trim`, `str_trim_left`, and `str_trim_right` remove only space, tab, LF, and CR bytes at the specified ends, matching string.ly. They preserve internal bytes. This library operation is distinct from source literal scanning/trimming.
- `str_to_lower` and `str_to_upper` transform ASCII letters only; other bytes are preserved. They return independent values rather than mutating the input.
- `str_replace(text, old, replacement)` replaces nonoverlapping matches from left to right; replacement text is not rescanned. Empty old returns the input value unchanged.
- `str_repeat(text, n)` returns empty for n <= 0 and n concatenated copies otherwise. `str_concat(a, b)` is the byte-array concatenation operation. `str_join(parts, separator)` places separators between parts, not at either end; no parts yields empty.
- `str_substr(text, low, high)` follows ordinary half-open slicing; `str_char_at(text, index)` returns a one-byte string, while indexing itself returns u8. Invalid bounds cause checked failure.

Returned arrays/strings use ordinary independent value semantics. Length/allocation arithmetic must be checked before invalid storage access; the general resource-failure contract still applies. Byte predicates char_is_digit/alpha/space/upper/lower/alnum retain explicit ASCII classification, not locale or Unicode classification.

### Numeric parsing utilities

`parse_int(text) -> Result<i64>` consumes the whole byte string: optional leading ASCII + or -, then at least one ASCII decimal digit. No whitespace, underscore, radix prefix, or trailing junk is accepted. Malformed input returns InvalidArgument; a mathematically out-of-range integer returns OutOfRange, including checking the signed minimum boundary correctly. It does not ignore nondigits or use zero as an error sentinel. atoi is an alias, not a second tuple-returning protocol.

`parse_float(text) -> Result<f64>` initially accepts an optional ASCII sign, one or more decimal digits, and optionally a decimal point followed by one or more digits. It requires full consumption and rejects whitespace, exponent notation, NaN/infinity spellings, and trailing junk with InvalidArgument. Finite decimal input that overflows to infinity returns OutOfRange; subnormal/zero underflow follows the normal rounding contract. Signed zero is preserved. Source float-literal grammar and library parsing are separate; no exponent syntax is added to either by implication. The old permissive str_to_float spelling may be a compatibility alias for this contract, not its old partial-input/sentinel behavior.

### Generic unordered HashIndex

`std.relations.HashIndex<parent P, child C, K>` indexes actual children by stable
keys. It is distinct from HashedList's raw-u64 key API. Bind it with an ordinary
key type satisfying `Hashable`, using an owning or reference relationship policy.

The parent provides `get_length() -> u64`, `get(key: K) -> C?`,
`try_insert(child: C, key: K) -> bool`, and `remove(child: C)`. The child provides
`get_parent() -> P?`. The child class supplies public `get_hash(self) -> u64`
and `key_equals(self, key: K) -> bool` methods agreeing with the key's hash and
equality operations. Hash collisions do not establish equality.

Insertion requires a detached child and a supplied key equal to its stored key.
A duplicate key returns false before changing either endpoint or membership
ownership. Success establishes both ends. Removal requires membership in that
parent and clears both endpoints before membership release. Owning destruction
cascades to children; reference destruction detaches them without destroying them.
Keys remain stable while attached; there is no rename operation in this increment.

Rehashing moves borrowed slot handles, not child identities or memberships. Slot
positions, probing layout and iteration order are not public guarantees. The
current scalar control-byte groups make no SIMD or benchmark-performance promise.
Ordered hashing is deferred to an executable relationship-composition increment;
structural interface inheritance alone does not compose relationship storage and
operations.

### Dictionaries and owned entries

Dict<K,V> and DictEntry<K,V> are ordinary identity classes. A dictionary maintains an owning relation to its entries; each entry has its matching backlink. Constructors attach new entries before success, destruction detaches both ends, and dictionary destruction cascades to its entries. Keys satisfy Hashable<K> and its equality/stability laws. This is ordinary library source, not a new compiler-owned lifetime category.

Public operations are:

```text
Dict<K,V>() -> Dict<K,V>
set(key: K, value: V) -> unit
get(key: K) -> DictEntry<K,V>?
has(key: K) -> bool
remove(key: K) -> bool
keys() -> [K]
len() -> i32
```

set inserts a new entry or updates the existing equal key's value in place. Updating preserves that entry's object identity; replacing its value still performs normal releases and their transitive destruction effects. A new entry copies its key/value under ordinary semantics. Hash collisions between unequal keys must preserve distinct entries. Hashing selects candidates; actual key equality determines the match for get, set, has, and remove. The old hash-only lookup path is not sufficient.

get returns the actual owned entry, not a copied entry or value. Its key is readable but not writable through the public API; its value is readable/writable subject to ordinary lifetime and storage rules. remove returns false without mutation for a missing key; otherwise it destroys the matching entry, whose generated teardown removes membership, and returns true. Destroying the dictionary destroys all remaining entries. Index growth or insertion alone must not move existing entry objects.

There is no special promise that a held entry reference survives every dictionary operation. The compiler derives invalidation from bodies and their transitive effects. Removing an entry can invalidate held references to that entry class under the conservative class-wide rule, even if the programmer believes a different key was removed. Value replacement can invalidate references into the old value or destroy other objects through counted release. Reacquire through a surviving dictionary after an invalidating operation. Conversely, an operation proven not to destroy or invalidate an entry need not be treated as destructive merely because it mutates the dictionary.

keys returns an independent array in unspecified order. Byte-array keys are copied by value; Sym keys are stable, uncounted create-only handles. Other user-defined keys must preserve hash/equality while stored; the exact contract for mutable reference-bearing keys remains open and unsupported uses must be rejected. Ordinary class references in K or V still require maintained lifetime relationships; generic storage is not a loophole for persistent unchecked pointers.

The unit-returning construction/set surface does not silently discard relation insertion failures: the library must establish its internal attachment preconditions or produce a checked invariant failure. Resource exhaustion for an operation with no Result return must terminate with checked failure, not return a partially successful dictionary. A separate recoverable-allocation API is not introduced. Internal indexes must remain consistent with maintained entry lifetime; they are not permission for arbitrary unchecked stored references.

A hash-table implementation may reuse suitable relation machinery, but Dict must not equate its arbitrary application keys with HashedList's raw-u64 lookup keys. The existing HashedList API treats u64 as an actual key. A collision-correct generic dictionary requires equality-aware candidate handling in its library representation; the probing or bucket algorithm is implementation design.

The Chapter 32 library is `std.collections.Dict<K,V>` and `DictEntry<K,V>`.
`get_key() -> K` returns an independent copy of an entry's private key; `value: V`
is public and writable. Dict owns entries through HashIndex and maintains a
separate non-owning ArrayList for unspecified-order key enumeration. Only the
hash membership owns entries. Ordinary destruction detaches both memberships.
The library does not prove user-defined equality/hash laws or deep immutability.

### Dictionary literals

Dictionary literal lowering is not established by the Chapter 32 library work.
The demonstrated construction surface uses explicit constructors and `set`.

A dictionary literal is `{ key: value, ... }`. Keys and values are expressions. Entries evaluate in source order, each key before its value, exactly once. Construction has the behavior of creating an empty dictionary and applying set in that order: later equal keys replace earlier values, while unequal colliding keys remain distinct. Earlier evaluation effects are not rolled back. The dictionary is not published as a successful value before construction completes; partial cleanup follows ordinary lifetime rules.

An expected Dict<K,V> supplies the key/value types. Without one, a nonempty literal must have one consistent inferred key type and one consistent inferred value type, using normal literal defaults and exact resolved types rather than searching for a third common type. An empty literal requires an expected Dict type. General literal defaulting is not arbitrary overload resolution. Normal copy/retain, key-stability, and stored-reference rules apply to every entry.

```lyric
let names = {`alice`: 1, `bob`: 2}  // Dict<Sym, i32>
let cities = {"NYC": 8, "SF": 1}   // Dict<string, i32>
let empty: Dict<Sym, string> = {}
// let unknown = {}                // rejected: no key/value types
// let mixed = {1: "one", "two": "two"} // rejected without compatible context
```

Braces in a block position remain a block; use a dictionary in an expression position or parenthesize it. The PEG applies the adopted header/body-brace rule to dictionaries as well as records: direct header literals are excluded, parentheses restore ordinary expressions. Entry separators follow the adopted record-member separator convention in D5.

### Symbols and interning

Sym is a create-only class with a private immutable name value and cached hash. sym(text) interns the byte-array value; a backtick literal such as `` `mySymName` `` means sym("mySymName"), not variable lookup. Equal names return the same canonical live symbol from the library's intern table. Unequal names remain distinct even when hashes collide. Name comparison is exact byte equality, with no Unicode normalization applied to symbol data.

`get_name(self) -> string` returns an independent value copy; `get_hash(self) -> u64` returns the cached hash. Application code cannot mutate the stored name/hash or destroy a Sym. Changing the caller's original byte array or a returned name copy cannot alter the interned name. Empty names are valid: sym("") and an empty backtick literal return the canonical empty symbol, distinct from null.

The standard library provides one create-only SymTab root, initialized before its first use. SymTab is the creation and canonicalization authority for create-only Sym instances; its maintained index membership is non-owning (`refs`), not a promise of cascade destruction. Callers and containers store uncounted permanent handles. Neither the table nor its symbols are destroyed, and no shutdown sweep is generated. Unused names intentionally remain interned until process termination. Initialization and concurrent synchronization must still satisfy the general runtime contracts; permanent lifetime does not itself make mutable table operations thread-safe.

Intern lookup must compare full names among hash candidates. Sym equality is consistent with name equality; canonical identity may implement it only while that invariant is maintained. The hash algorithm need not be exposed as a stable serialization format. Integer hashing must accept every value of its key type, including negative signed keys, without triggering a checked narrowing/sign-conversion failure.

### StringBuilder and bulk byte append

`new_string_builder()` constructs an empty mutable value class StringBuilder containing a string/[u8] buffer. `write(string)` and `write_byte(u8)` append bytes; `len()` returns byte length; mutators return unit. `to_string()` returns the buffer by ordinary value semantics. A later builder mutation cannot change a previously returned value: no separate string snapshot mechanism or shared-mutable-backing exception is required. Copying a builder handle shares the mutable counted builder object, not an independent builder state.

Retain `push_bytes(destination: ref string, source: string) -> unit` as an explicit writable-storage helper. It appends the source value's original bytes to the destination; source evaluation precedes mutation and follows value semantics, including self-append. The destination's array-variable storage must stay valid, and still-needed interior borrows that would be invalidated prohibit growth. Copy elision must preserve overlap/value behavior. No particular growth factor or memcpy lowering is required by this specification.

Length/allocation overflow or resource failure in these unit-returning operations produces checked failure rather than invalid memory access. Recoverable variants can be designed separately. Ordinary borrow/effect and concurrency checks apply to all methods.

### Typed string formatting and f-strings

This subsection defines the formatting contract. An f-string is a byte-string value expression, not an output operation, lazy template, dynamic format string, or variadic argument list. The same expression has the same meaning when assigned to a variable, returned, printed, or passed to a file writer. Its result has the ordinary `string` / `[u8]` value semantics; it carries no borrowed references to interpolation operands.

#### Fields and literal text

The source form is `f"literal {expression:options} literal"`. The `:options` part is optional. A field contains one ordinary value expression. Empty fields, positional placeholders such as `{}`, implicit variable capture beyond normal name lookup, and conversion prefixes such as Python's `!r` are not supported.

Literal text uses the existing string escapes. `{{` and `}}` emit literal opening and closing braces; a lone closing brace is a syntax error. An interpolation's closing brace is not part of its value expression. Nested parentheses, brackets, braces, quoted strings, and nested f-strings belong to the expression and must be balanced by the normal lexical/parser rules. A colon at the interpolation's outer delimiter level starts format options; colons inside nested expression delimiters do not. This does not restrict the expression language to names or simple arithmetic. If an expression form needs an outer-level colon, parentheses keep it inside the expression.

Whitespace belonging to the expression follows the ordinary expression rules. After the format colon, every character belongs to the option spelling: whitespace is not silently trimmed, and a single ASCII space can be a sign option. No escapes, replacement fields, comments, or runtime expressions occur in an option suffix. The suffix ends at the field's closing brace. An empty suffix (`{value:}`) is rejected; omit the colon for default formatting.

#### Evaluation, capture, and effects

Evaluate the fields' expressions exactly once, in source order, and capture their ordinary values before assembling the outer f-string. This is eager evaluation, not deferred execution when a writer later consumes the result. Captures obey ordinary value semantics: an array-valued field is an independent byte-array value, and later field evaluation cannot change that captured value through another alias. The compiler may elide copies only when observationally equivalent; formatting introduces no new borrowing or copy-on-write exemption.

After all expressions succeed, format the captured values and combine them with the literal bytes in source order. Do not reevaluate expressions while measuring output, allocating, or rendering. Nested f-strings are evaluated as part of their containing expression. Ordinary calls, side effects, and `?` propagation keep their existing semantics: an early propagated error prevents later field expressions from running, and normal cleanup applies. Effects already performed are not rolled back. Allocation failure and output-size overflow follow the existing checked allocation policy, not a new hidden `Status` result.

F-string construction does not write to a file or standard stream. Application code explicitly called by a field may do I/O; that is an ordinary visible call, not automatic display dispatch. `file.write_all(ref text)` begins after `text` has been constructed and uses the existing partial-progress/error contract. Constructing a string before writing does not make the subsequent write atomic or durable.

#### Supported values and customization

A field directly supports:

- `string` / `[u8]`: append its exact bytes, including embedded NUL and non-UTF-8 bytes. Do not add quotes, escapes, terminators, or encoding conversion.
- `bool`: lowercase `true` or `false`.
- Fixed-width signed and unsigned integers: decimal by default.
- `f32` and `f64`: the default float representation specified below, using the original operand's width.

There is no implicit pointer, nullable, symbol, tuple, enum, struct, class, unit, or other-array display. Such a field is a compile-time type error. There is no address-based fallback or recursive object-graph traversal. Acquire-and-forward reference expressions are not formatting operands; an ordinary value read through an existing reference uses the referent's value type and normal semantics.

Application formatting is explicit: write `f"{describe(node)}"` when `describe` returns bytes, or `f"{describe(node)?}"` when it returns `Result<string>`. A method returning bytes works the same way. These are ordinary calls with ordinary visibility and error handling. Naming a method `to_string` does not cause hidden dispatch. A symbol's name or an enum's chosen display can similarly be obtained explicitly. This keeps custom effects visible and avoids a formatter interface, dynamic erasure, or variadic prerequisite.

The standard `to_string(value)` operation uses these same default representations for the supported types; a byte-string input returns an independent value. It is not an implicit coercion for arbitrary user types. F-string construction and this operation must agree on bytes; implementations should share the conversion algorithms rather than develop separate formatting policies.

#### Literal option syntax

The option suffix has this order, with each component optional but at least one required after a colon:

```text
[alignment] [sign] [zero] [width] [.precision] [presentation]
alignment    = "<" | ">"
sign         = "+" | " "
zero         = "0"
width        = nonzero decimal digit followed by zero or more decimal digits
precision    = "0" or a nonzero decimal digit followed by zero or more decimal digits
presentation = "s" | "d" | "x" | "X" | "o" | "b" | "f" | "e" | "g"
```

The spaces separating components above are explanatory, not literal. Width and precision are unsigned decimal integer literals, without separators, signs, or leading zeros. Each must fit `u32`; width, when present, is at least one. A zero-padding option requires a width. Options and their applicability are checked at compile time, including inside generic instantiations. Unknown characters, duplicate components, wrong order, invalid combinations, or numeric overflow are diagnostics in safe and unsafe modes alike.

- Byte strings accept optional `s`, width, and alignment. They do not accept precision, sign, or zero-padding. There is no implicit truncation that might split text or discard binary bytes.
- Booleans accept only width and alignment; their spelling remains `true` or `false`.
- Integers accept optional `d`, `x`, `X`, `o`, or `b`, width, alignment, sign, and zero-padding. Precision and floating presentations are errors. Hexadecimal letters are lowercase for `x` and uppercase for `X`. Radix prefixes are not added. Negative values use a minus sign and the magnitude in the selected radix, not a two's-complement dump; signed minima must format correctly without overflowing a same-width signed negation.
- Floats accept optional `f`, `e`, or `g`, width, alignment, sign, zero-padding, and precision. Without presentation or precision, use shortest round-trip formatting. With precision but no presentation, use `g`.

An absent sign option prints `-` only for negative numeric values. `+` prints `+` for nonnegative values; the space option prints one ASCII space instead. These options apply to signed integers, unsigned integers, and floats. Explicit `-` is not another option spelling. Numeric zero-padding cannot be combined with an explicit alignment option. Arbitrary fill characters, centering, grouping, locale options, alternate-radix prefixes, percent conversion, and dynamic widths/precisions are outside this contract; reject them rather than guess.

#### Width and padding

Width is a minimum **byte count** for the complete field, including its sign. It is not Unicode code-point count, grapheme count, or terminal display width. A value longer than the minimum is not truncated. Literal bytes outside the field do not count toward its width.

Byte strings and booleans default to left alignment; numbers default to right alignment. `<` places any ASCII-space padding after the value, and `>` places it before the value. Numeric zero-padding places ASCII `0` bytes after the sign and before the magnitude. For NaN and infinity, zero-padding instead uses ordinary right-aligned ASCII spaces. Output-length arithmetic and allocation remain checked under the existing allocation rules; large literal options do not authorize overflow or unlimited resources.

#### Floating-point text

All numeric output is locale-independent ASCII. Decimal punctuation is `.`; digits are `0` through `9`; no grouping or localized names are used. Formatting uses the exact stored binary32 or binary64 value, not an assumed original decimal source spelling. It must not change the operand or depend on the process's current floating-point rounding mode. Decimal rounding is nearest, with exact ties going to an even final retained decimal digit.

Finite default formatting chooses the shortest significant decimal digit sequence that, when converted to the operand's original binary width with nearest/ties-to-even rounding, recovers the same value. Among equally short sequences, choose the one numerically closest to the exact magnitude; an exact tie chooses the sequence whose final digit is even. Use a canonical sequence without redundant leading or trailing zeros. This is a decimal conversion guarantee, not permission to narrow f64 or format f32 merely as an arbitrary double. It is also not a guarantee that emitted text is a Lyric source literal: source exponent syntax is a separate language decision.

Render that sequence in both ordinary decimal notation and scientific notation, and choose the shorter byte spelling; ties choose ordinary notation. Ordinary notation has a leading `0` before a fractional decimal point and no trailing decimal point. Scientific notation has one digit before the point, omits the point if there are no following digits, and uses lowercase `e`, an explicit exponent sign, and at least two exponent digits. Do not add a redundant `.0` to an integer-valued result. Examples of default output include `1`, `0.5`, and `1e+06`.

Explicit floating presentations have these rules:

- `f`: fixed-point, with exactly `precision` digits after the decimal point; default precision is six. Precision zero omits the point. No exponent notation is used.
- `e`: scientific, with exactly `precision` digits after the one leading digit; default precision is six. Precision zero omits the point. Use lowercase `e`, explicit exponent sign, and at least two exponent digits, including for zero. Rounding carry can change the exponent.
- `g`: round to `precision` significant digits; default precision is six and explicit precision must be at least one. Let `k` be the base-ten exponent of the rounded nonzero magnitude, or zero for zero. Use scientific form when `k < -4` or `k >= precision`, otherwise ordinary form. Remove trailing fractional zeros and a now-empty decimal point. Scientific exponent spelling is the same as `e`. This explicit `g` behavior is distinct from the default shortest-round-trip form.

Rounding is applied to the exact stored value; do not obtain fixed or scientific output by rounding an already rounded shortest-default string. Preserve a negative sign when a negative finite value rounds to zero. Negative zero has a negative sign in every float presentation: default `-0`, fixed precision two `-0.00`, and scientific precision two `-0.00e+00`. An exponent sign is not controlled by the field's sign option.

Positive and negative infinity use `inf` and `-inf`. Every NaN uses `nan`; its payload and sign bit are not exposed. The `+` or space sign option may prefix positive infinity and `nan`, as it does other nonnegative spellings. Precision and presentation do not add digits to these words. Width and padding still apply. All IEEE values, including NaN, infinity, subnormals, and negative zero, are valid formatting inputs in safe and unsafe mode; unsafe mode does not weaken these output rules.

#### Examples and boundaries

These examples define expected fields:

```text
name = "Ada"       {name:<6}       -> "Ada   "
count = 42         {count:6d}      -> "    42"
count = 42         {count:06d}     -> "000042"
count = -42        {count:06d}     -> "-00042"
value = 3.5f64     {value:8.2f}    -> "    3.50"
value = 12.5f64    {value:.1e}     -> "1.2e+01"   // decimal tie goes to even
value = -0.0f64    {value}         -> "-0"
value = true       {value:>6}      -> "  true"
```

For example, `f"Name: {name:<12} Count: {count:6d} Value: {value:9.3f}"` uses a single type-checked field syntax without matching a separate argument tuple to placeholders. `f"{{{count}}}"` encloses the default count text in literal braces. No `%`-tuple alternative or runtime `format(pattern, ...)` API is introduced.

Rejected examples include a byte string with `.3s` (no implicit truncation), a boolean with `d`, an integer with `.2f`, a float with `.0g`, `>06d` (explicit alignment plus zero-padding), an empty suffix, and a dynamic width such as `{value:{width}}`. These are compile-time contract errors, not runtime formatting failures.

A file client first constructs the value, then writes it:

```lyric
let text = f"Count: {count:6d} Value: {value:9.3f}\n";
let progress = file.write_all(ref text);
```

The caller must inspect `progress.status` and preserve `progress.written` on failure. The ordinary WriteProgress struct does not inherit Status's mandatory-handling rule. No hidden write occurs during interpolation, and retrying the entire string after partial failure may duplicate the prefix.

Implementation status: Chapter 22's reference implementation now supports option suffixes, eager byte-string/bool/integer interpolation, matching `to_string` conversion, and promoted `std.io` adapters. Focused public graders cover both parser paths, intended semantic rejections, evaluation order/value snapshots, exact formatted bytes, and real formatted-file output. Reference retained verification, one code review, one text review, and one clarification- and setup-assisted student reconstruction are complete; Bill has approved the chapter and walkthrough and authorized its scoped completion commit. The stopped student candidate has not replaced the reference implementation. Chapter 28 now connects f32/f64 formatting through typed `std.format` helpers to the ordinary-Lyric `std.ryu` package, replacing the temporary capability rejections while retaining incompatible-option errors. Focused Release checks pass all 13 exact-output cases in each safe/unsafe × ordinary/SoA/debug/both mode, including original-width spelling, nonfinite padding, and eager float-field capture. Full staged numerical, broader regression, and renewed performance verification remain separately tracked in `book/notes/ch28-development.md`; focused checks do not certify those pending campaigns. No C printf conversion, native formatting backend, or silent f32 widening is introduced.

### Text display and streaming-library scope

The typed formatting contract above defines scalar and byte-string display. Application representations of enums, symbols, structs, classes, and other values are explicit ordinary calls returning bytes, not automatically generated traversal or implicitly invoked formatter methods. Recursive diagnostic object dumps and a custom-dispatch protocol are not part of this increment. Diagnostic stack traces still do not dump locals by default.

F-strings always construct ordinary byte-string values; an output destination does not silently turn them into streaming templates. Writing a constructed value may still transfer a prefix and fail, as described by the Chapter 20 WriteProgress contract.

Reader/Writer-style byte streaming and buffered readers/writers are retained as the next library layer. Required capabilities include partial reads/writes, explicit end-of-input, flush, recoverable close, read_line/read_all, and buffered string/line writes. Operational failures use Result rather than the obsolete error interface. The final signatures must distinguish end-of-input from failure and preserve partial progress when an operation can both transfer bytes and fail; a bare Result<count> alone does not establish that contract. Read buffers require explicit writable access, including fixed windows; passing an ordinary array value must not silently mutate the caller's buffer. Resource ownership, close idempotence, buffering failure, and final cleanup must be specified before these APIs are treated as complete.

File/directory/path operations remain part of the compiler-oriented library. Retained next-layer operations include mkdir/mkdir_all, remove/remove_all, rename, stat, and standard input/output/error through Reader/Writer capabilities. Network I/O is deferred; naming streaming capabilities does not authorize an unreviewed network or concurrency API.

### Files and processes

The following original minimal I/O sketches are historical capability proposals, not implemented standard-library signatures or requirements to replace the demonstrated Chapter 20 Status/Result/WriteProgress APIs. Standard-library promotion must reuse the latter contracts and specify native-adapter linkage; it does not make these bool-returning sketches authoritative:

```text
read_file(path: string) -> (string, bool)
write_file(path: string, content: string) -> bool
os_args() -> [string]
os_getwd() -> string
exec_command(name: string, args: [string]) -> (string, bool)
path_join(parts: [string]) -> string
path_dir(path: string) -> string
path_base(path: string) -> string
path_ext(path: string) -> string
list_dir(path: string) -> ([string], bool)
file_exists(path: string) -> bool
mkdtemp() -> string
mkdtemp(prefix: string) -> string
```

The two mkdtemp forms preserve no-prefix and explicit-prefix construction; the prefix names the requested temporary-directory basename prefix, not an arbitrary destination path. Exact platform validation and error-return signatures remain open. These library call forms do not establish general default-argument syntax.

These signatures are not a complete operating-system contract. Define whether bool means success, how exit status differs from spawn failure, byte encoding, subprocess cancellation, resource cleanup, and failure of functions with no error result. A uniform error-returning API may be preferable, but that is a deliberate API revision.

Streaming/buffering and directory additions follow the requirements above; network I/O remains deferred. Concrete resource classes may use final hooks for handles, but recoverable flush/close belongs in explicit Result-returning operations. Their relationship and value lifetimes follow the ordinary language rules.

## 17. Compiler and toolchain

This specification defines the requirements on compiler analyses: the language behavior they must preserve, the programs they must accept or reject under the stated rules, and the guarantees and diagnostics they must provide. Algorithms and internal data structures for meeting those requirements belong in separate implementation-design documents. For example, the lifetime checker must enforce Section 12's validity and effect rules, but this specification does not prescribe its analysis algorithm. Observable evaluation and cleanup order remain language requirements, not optional implementation choices.

The compiler should follow the architecture the language supports:

- Shared declarations hold types, relations, and callable contracts.
- AST nodes have their structural parents.
- Symbols know their scopes.
- Bindings retain all participating types and endpoint roles.
- Functional passes navigate those relationships.
- There is one authoritative representation of each fact, not competing lookup tables compensating for absent links.

Parsing, resolution, elaboration, specialization, effect inference, safety checking, lowering, optimization, and emission are distinct responsibilities. Their exact pass arrangement is an implementation choice. No generated specialization may escape the safety checks.

Specialization substitutes resolved declarations and bindings, not ambiguous text. Generated name mangling is not the identity of a relationship. Interface satisfaction and complete participant/role binding are semantic responsibilities, not decisions deferred to C emission. Before backend emission, abstract operations must resolve to their selected concrete operations or specialized bodies, with binding provenance and the selected contract's permissions preserved. Defaults, adapters, explicit storage implementations, and generated cleanup remain subject to effect and lifetime checks; lowering cannot erase those obligations. The particular IR structure and transformation algorithms belong to the implementation design.

Compiler explanations should answer concrete questions:

```text
Show Node's parents and children.
Show what Graph.prune may destroy, and why.
Show which relation satisfies this abstract graph role.
Show the structural cleanup generated for Edge.
```

These answers come from the authoritative model. A separate tool should not have to guess them from text.

### A deliberate, durable C backend

C is Lyric's backend for its useful life as a human-guided language project, not temporary scaffolding on the way to direct LLVM IR or machine-code emission. We deliberately design Lyric to accommodate C's constraints because we intend to keep using Clang's frontend lowering and optimization pipeline. Lyric supplies the higher-level language guarantees, ownership analysis, and compiler-managed layouts; generated C expresses those decisions in a form Clang can optimize. Backend compatibility is a language-design consideration, not a reason to silently weaken established safe-program semantics.

A future superintelligence capable of surpassing Clang's optimization may also make human participation unnecessary and replace this specification with something better that we cannot predict. That possibility is outside Lyric's actionable roadmap, not a planned backend transition. For the useful life of Lyric with human input, we will use the C backend; our work is to improve Lyric's generated C and its use of Clang.

AoS and SoA are layout choices with the same source semantics. Bounds checks, arithmetic rules, evaluation order, and lifetime checks must survive lowering and optimization. Debug UAF sentinels are diagnostic aids, not a substitute for static safety.

### Initial executable entry point

An executable has exactly one top-level nongeneric `main` function with no parameters and a unit result, whether implicit or explicitly annotated. Its normal completion produces process exit status zero. Missing, duplicate, generic, parameterized, or non-unit entry points are diagnosed before executable emission. Library checking does not require an entry point. Additional entry signatures, argument delivery, and runtime linking mechanisms remain separate toolchain decisions.

### Commands and build contracts

The original command surface is:

```text
lyric compile <files-or-module> -o output
lyric test <files>
lyric fmt <files>
lyric help
```

Keep these names unless deliberately changed. `lyric fmt` formats `.ly` language source. Design artifacts, documentation annotations, and their formatting/verification belong to Lyre; the Lyric compiler does not provide a `.lyric` source mode or maintain Lyre's annotation layer.

The initial C-backend target scope is Clang on x86-64 and ARM64. Target-specific lowering may use established compiler/target guarantees, such as arithmetic signed right shift, but CPU instruction behavior alone is not a guarantee for a C expression with undefined behavior. Verification on one architecture does not establish execution or performance on the other.

`--soa` selects layout without changing language behavior. `--lir-dump` provides diagnostic output. A UAF-debug option is diagnostic support, not a substitute for static checking. `--unsafe` selects the explicitly unchecked numeric/index mode defined in Section 14; emitted C identifies this mode, and benchmarks must report it. Old RC-disable flags cannot silently change the accepted lifetime contract in an ordinary safe build.

A whole-module compile includes the declared files and resolves dependencies deterministically. Parser/checker errors prevent executable output. An example appearing in this document is not tested merely because it is fenced as Lyric; compiler validation remains future work.

## 18. Conformance and evidence

The cases below are requirements for a future implementation, not passing language tests. Mechanical document checks, a C lowering probe, self-hosting reports, and compiler conformance establish different things.

### Tests and checked failures

The baseline test is a no-argument, no-result function whose name starts with `test_`. Test files are ordinary `.ly` files. Functions named otherwise may serve as helpers but are not automatically tests.

```lyric
func test_add() {
    assert_eq(add(2, 3), 5)
}
```

`assert(condition, message)` produces a checked programming failure if false. `assert_eq(actual, expected, message?)` compares values and reports both, with the source file and line. A failing assertion reports a stack trace and terminates the test process under Section 8. A runner continuing the suite executes other tests in separate processes, not by recovering within the failed process. Suite exit status is 0 if all selected tests pass and nonzero if any fail or compilation fails.

### Required conformance cases

A specification must state both accepted and rejected behavior. Useful conformance cases include:

1. Constructors establish both endpoints, including two same-class parent roles.
2. Refused relationship changes leave both ends unchanged.
3. Destroying either parent of an edge removes both memberships exactly once.
4. Weak relationships detach without cascading destruction.
5. Final hooks run before their own object's structural teardown.
6. Direct, indirect, recursive, generated, and counted-release destruction invalidates local references.
7. Reacquisition through a surviving parent is accepted.
8. Aggregate-contained aliases and generated temporaries cannot evade invalidation.
9. Ordinary generators preserve lifetime obligations across consumer execution and cleanup; no special deletion permission is granted.
10. Each relation representation continues iteration correctly after permitted removal.
11. Array-element and range borrows reject potential backing relocation/release before a later use; mutation after their last possible use is accepted. Fresh acquisition after mutation is permitted, but an old borrow is not revived.
12. Nested array borrowing checks acquisition bounds at every level and rejects inner-array replacement or enclosing-owner changes that could invalidate the borrowed storage before its last use.
13. Two same-type relations specialize independently under distinct roles.
14. Multi-class default methods receive all type and relation bindings.
15. Hash collisions preserve distinct keys.
16. Incomplete constructors, unsafe escapes, invalid casts, and unsupported concurrent lifetimes are rejected.
17. A failed constructor detaches partial memberships and destroys initialized children without calling its own final hook; fully constructed children's hooks still run.
18. A shared-object reference is acquired only after shared or exclusive lifetime access; multiple threads may use existing objects under shared access. Payload accesses must separately satisfy their data guards.
19. A relationship update missing either endpoint's required lifetime access or the data protection needed for both ends is rejected.
20. Unlocking and reacquiring a class lock does not make a previously borrowed object or array-slot reference valid again.
21. Shared class lifetime access alone does not protect an element/range borrow against another shared holder's resize. Required data protection prevents invalidation from acquisition through last use; same-thread invalidating resize is statically rejected across the borrow.
22. A cascade's requirements include exclusive lifetime access for all classes it may destroy, at least shared access for other objects used, and the data guards required by detachment, releases, and final hooks.
23. Under the proposed complete-set discipline, nested regions cannot acquire new lifetime locks or stronger modes. Helpers reuse held access; shared-to-exclusive upgrades are not allowed.
24. Nested array assignment preserves independence at every array level; two object owners never require unrelated locks for shared mutable backing storage.
25. A C final hook calling a helper that may destroy C is rejected at compile time, including indirect cascades, callbacks, and counted releases; claiming a different C instance does not bypass the rule.
26. A final hook may perform checked operations on other classes whose transitive effects do not destroy its own class. Generated same-class child cascades after the hook remain possible under the normal detachment and lifetime rules.
27. A final hook declaring Result or another non-unit return type is rejected, as is using ? to propagate a fallible call from the hook. A locally handled failure may permit normal hook completion, after which structural destruction continues.
28. An implicitly discarded Status or Result, or a local of either type that is never used, is rejected. Explicit let _ discard is accepted but does not satisfy a required-success postcondition or permit generated teardown to ignore failed detachment.
29. Growing a class population preserves existing object indices but may relocate SoA property backing. A field borrow used after potentially invalidating class allocation is rejected in either layout; an ordinary object handle remains usable if its object has not been destroyed. AoS chunks remain nonmoving. Slot reuse never revives destroyed references. Object-owned dynamic arrays retain their separate resize and stable-borrow rules.

30. Creation or deletion with only shared class access is rejected. Exclusive access excludes all other class users and permits allocator/free-list updates without an additional per-class allocator mutex.
31. A non-destructive traversal can run alongside other shared class users; a traversal creating or destroying instances of that class requires exclusive access. Neither case bypasses payload/collection data guards.
32. Concurrent value-class count updates are not accepted solely on the basis of shared lifetime access. A potentially final release must satisfy exclusive destruction requirements or a specified deferred-finalization protocol.

33. Standard many-child insertion rejects already-attached children without changing either endpoint; removal of the wrong membership likewise refuses. A second Edge attachment failure cleans up its first membership during failed construction.
34. ArrayList swap-removal updates the moved child's index; DoublyLinked removal preserves remaining order. HashedList distinguishes actual keys and rejects duplicate keys without mutation.
35. A read-only borrow can inspect immutable storage but cannot write, resize, or forward writable access through helpers. It does not freeze separate class objects or waive destruction checks.
36. Concatenation evaluates operands once in order and preserves independent nested array values; mutations to its result do not mutate operand arrays.
37. Dictionary literals use expected types for empty construction, reject uninferred/incompatible key/value types, evaluate each key before its value, and apply last-equal-key replacement without confusing hash collisions with equality.
38. Numeric capability operations follow the corresponding primitive arithmetic rules; standard Hashable equality resolves collisions. NaN IEEE equality does not silently become a total-order or hash-key policy.
39. Expected enum type selects a same-named variant constructor; payload mismatch is an error rather than fallback to another enum. Missing type context requires unambiguous lookup or qualification.
40. Backtick symbols and sym(string) agree; unequal names survive hash collisions. StringBuilder snapshots remain unchanged after later writes to the builder.

41. Replacing or clearing an optional/tagged payload before a later interior-borrow use is rejected; restoring the same alternative does not revive it. Ordinary writes within an existing active payload may preserve valid borrows.
42. Borrowing an array variable permits resizing through that reference when no still-needed element/range borrow is invalidated. An overlapping element-and-array helper call that resizes and then writes through the element is rejected inside the call, not merely checked after return.
43. Aliases, captures, temporaries, loop paths, and generated cleanup extend usable borrow lifetimes as required; mere lexical scope without a possible later use does not. Replacing an integer in stable storage is distinct from replacing the backing of an owning array.

44. NFC Unicode identifiers using XID_Start/XID_Continue are accepted, including accented Latin, Greek, and CJK names; invalid starts/continuations and malformed UTF-8 are diagnosed. A decomposed non-NFC spelling is rejected with its NFC suggestion, not silently merged with another identifier.
45. Identifier comparison is case-sensitive and distinguishes cross-script confusables; diagnostics expose code points when needed. Keywords match complete ASCII spellings, so a longer valid Unicode identifier beginning with a keyword is not split. The pinned Unicode data version is reported and independent of host updates; string/symbol contents are not normalized by identifier rules.

46. Literal default-ignorable characters, bidi controls, and non-whitespace control characters are diagnosed in every source context, including comments and raw literals; a leading BOM is rejected. Diagnostics render code points/escapes rather than emitting the hidden controls.
47. Ordinary strings and f-string text decode valid Unicode scalar escapes into UTF-8 data, including characters prohibited literally in source. Invalid scalars and malformed escapes are rejected; identifiers have no escaped-character bypass. Combining marks and naturally right-to-left letters remain allowed under the identifier rules.

48. Local, parameter, pattern, generic-parameter, and import-alias declarations cannot hide names visible through unqualified lookup, including builtin type names. Disjoint scopes and separately qualified class/package namespaces may reuse names. Last use of a value does not end lexical name visibility.

49. Tuple `.0`/`.1` selection has the selected component's static type and rejects positions outside the tuple arity. Legacy underscore-prefixed access and bracket indexing are not tuple-access alternatives; destructuring remains supported.
50. `nested.0.1` parses as chained tuple fields, not a floating-point selector; ordinary `1.25` remains a float. Field assignment and ref borrowing enforce mutability and containing-storage validity.

51. Invalidating consumer effects are rejected, including indirect helper, cascade, final-hook, and counted-release effects.
52. The former safe generator modifier is rejected syntactically; ordinary identifiers named safe remain valid.
53. Interface requirements and implementations use ordinary generator declarations; the removed safe modifier is rejected in both contexts.
54. Collection.iter and relation-scope for sugar provide ordinary traversal; standard traversals reject consumer structural mutation.

55. String and [u8] are the same type. Ordinary aggregate bindings and parameters follow the same bounded-borrow rules for either spelling; explicit copies and owned conversion-helper results have independent byte storage. Byte-array equality/hashing/ordering do not distinguish the alias spelling.
56. Distinct keys and interned names with equal hashes remain distinct; updating an equal dictionary key preserves entry identity, while removal destroys its entry and triggers ordinary inferred invalidation. get returns the owned entry object.
57. Sym retains a private name value: modifying input or returned copies does not alter it. Empty names intern normally; symbols and their create-only table remain allocated until process termination, with no teardown sweep.
58. str_split_n with empty separator terminates and follows the byte-split/limit rules, including n <= 0, n == 1, and empty input. Integer/float parsing consumes the whole input and rejects malformed or out-of-range values rather than returning a success sentinel.
59. StringBuilder.to_string and push_bytes preserve ordinary byte-array value/overlap semantics; old manual ref/unref or shared-array assumptions do not bypass the current lifetime rules.

Self-hosting, fixed-point compilation, and benchmarks supplement these checks. They do not replace them.

### Evidence boundaries

The following probe descriptions preserve the pre-construction evidence boundary, not the current compiler status. Subsequent compiler, parser, and execution results are recorded by chapter in the [construction book](book/README.md), including [floating-point evidence](book/notes/ch21-development.md). The concurrent runtime and whole-language guarantees are not established by those focused results.

At the pre-construction boundary, the new Lyric compiler and concurrent runtime had not been implemented. At that boundary no PEG engine had executed the grammar examples. Historical grammar receipts record checks of rule references and, for some revisions, recursion/repetition hazards; they do not establish accepted-language behavior, semantic safety, or performance.

The standalone guarded 64-bit division/remainder C probe is the bounded executable evidence described in Section 14: 271 checks at each of -O0, -O3, and -O3 with undefined-behavior sanitization under Apple Clang 21 on ARM64. It classified failures rather than running Lyric's fatal diagnostic. The local `gcc` command was also Apple Clang; that standalone probe did not verify GNU GCC, other targets, shifts, floating-point conversions, or a complete compiler.

Full-index-space virtual reservations were an earlier design. A bounded ARM64 macOS probe reserved 52 GiB and touched nine pages under ordinary and sanitizer builds successfully; this is historical feasibility evidence, not the selected growable-array SoA implementation or an allocator benchmark. Document readback, cross-reference checks, source preservation hashes, and this rewrite's coverage review do not establish memory safety, race freedom, deadlock freedom, or runtime efficiency.

## 19. Unresolved decisions

Open decisions are grouped here so a settled semantic rule is not reopened merely because implementation has not begun. Closing each decision requires an accepted example, a rejected example, and its reason. Exact source syntax and runtime mechanisms must be earned rather than inferred from historical compiler accidents.

### Decision register

- **Syntax.** D1–D5 recommendations are adopted. The initial Unicode data version is 16.0.0; LF and CRLF are accepted and lone CR is rejected. Name shadowing is prohibited under Section 5. Enum/variant pattern-name resolution is adopted as specified in Patterns and optionals; explicit payload-reference patterns are deferred beyond Chapter 15, with syntax still unsettled. Tuple binding patterns introduce new names under the ordinary no-shadowing rule; they do not resolve names as existing variables or constants. Generic-first PEG priority, header-brace boundaries, cast boundaries, separators and block-value rules are settled.
- **Additional syntax coverage.** Explicit enum/union payload borrowing; generic external-method parameter scope; defaults/variadics; read-only-borrow type/argument/binding spelling. Dictionary literals and expected-type enum constructor resolution are retained; delimiter rules follow adopted D3/D5. Decide whether to retain pipe closures, optional lyric wrappers, bare import paths, `implements`, and bare destructor shorthand. Generic aliases, type-level null alternatives, multiple interface inheritance, and chained-comparison meaning must not be inferred from nearby features. The draft grammar folds ordinary comparisons left; Python-style chaining is not established. Struct methods and separately supplied bodies are adopted; the grammar must be brought into agreement with that contract. Plain struct `self` borrows mutable caller storage by default and uses ordinary `value.method(...)` calls. Explicit `self: ref StructName` retains explicit `(ref value).method(...)` call syntax. Struct static methods are declared without `self` and called through the type name, without a `static` keyword. Chapter 31 implements compiler-supplied primitive instance operations and numeric `zero`/`one` static methods; user-defined primitive extensions remain outside that implemented surface.
- **Package/toolchain contracts.** Manifest grammar, package membership/dependency configuration, additional entry signatures and runtime linking details, and any check of Common-versus-functional-unit dependency discipline. Package privacy and exact declaration/body matching are settled.
- **Construction and relations.** Eligibility of field-literal class construction without bypassing required constructors; nondefaultable field initialization and explicit bulk array-initializer APIs (default growth, capacity, and supplied-value append are settled in Section 5); the exact custom-hint/key-stability checking contract and deletion-tolerant traversal and other structural mutations during iteration. Standard many-child insertion/removal, representation ordering, Single set/remove, and the visible Collection iter/count/parent contract are specified in Section 9.
- **Reference safety contracts.** Complete the accepted/rejected cases and owner-provenance/effects requirements across overlapping arguments, calls, callbacks, recursive groups, and specialized bodies; the analysis algorithm is separate implementation work. Fixed aliases, value parameters, array value independence, stable-storage borrows through last possible use, fixed windows, inferred resize permissions, and overlap-safe assignment are settled. References do not reconstruct a location or revive after invalidating replacement. Array iteration selects original storage over its initial length, with explicit copied or reference element bindings and last-use invalidation checking as specified in Section 7.
- **Closures/generators.** Capture-selection syntax and complete safety, control-flow, and cleanup requirements. Nonescaping concrete environments and loop-only single-yield generators with lexical consumer control flow are settled. There is no `safe` modifier or special current-item destruction permission. Deletion-tolerant traversal, escaping closures, and independently resumable generators are deferred.
- **Interfaces.** Complete scope rules for separately defined generic methods, extension cycles/conflicts, and precise storage-requirement versus explicit-injection checks, and the complete hint-shape/arity/cardinality validation contract. Structural satisfaction, explicit-binding precedence, labeled constraints/calls, and complete participant/role specialization are settled; constraint use cannot silently inject storage.
- **Concurrency.** Lifetime-region boundaries and source spelling; complete-set/global-order acquisition; payload/global guards and ordering with lifetime locks; writer progress; safe counted updates; publication, spawn, channels, cancellation, joins, and blocking/FFI callback contracts. Shared existing-object access and exclusive creation/destruction under one class lock, without another per-class allocator mutex, are settled.
- **Finalization and runtime storage.** Checked deferred-finalizer boundaries, orderly shutdown, shared-library unload coordination, storage teardown, initialization/publication, resource failures, and index/null-sentinel capacity details. Final order, unit-only hooks, class-wide reentrant-destruction prohibition, failed-construction cleanup, and indexed class storage with growth-sensitive field borrows are settled.
- **Numeric environment.** Rounding-mode exposure and precise excess-precision policy; implementation validation across widths/targets. Integer arithmetic, shifts, conversions/comparisons, IEEE value behavior, and the initial C-contraction allowance are settled. Controlled explicit FMA is a preferred later direction, not an initial API requirement.
- **Library behavior.** Custom key-stability enforcement for mutable reference-bearing keys, size/count limits for i32 len/count versus the 32-bit class-index space, empty pop, sorting, remove-not-found, formatting/printing errors, and I/O/process result/cleanup/cancellation behavior. String-as-byte-array value/borrow behavior, dictionary owned-entry behavior, collision-safe lookup, byte-string utilities, numeric parsing, program-lifetime counted interning, concatenation, and standard generic capabilities are specified above. Finish the retained streaming/directory APIs and decide any uniform Result migration explicitly. The full standard-code factory inventory and numeric serialization/foreign Status mappings remain open; Status itself has no structured attachment facility.

### Completion standard

A complete specification must define the syntax, name resolution, typing, evaluation, and cleanup requirements of every supported construct, including its interactions and failure cases. It need not prescribe the algorithms used to implement or check those requirements. Unsupported forms must be rejected rather than emitted as placeholders. Grammar, prose, diagnostics, and accepted/rejected conformance cases must evolve together.

This rewrite organizes the existing design; it does not supply the missing contracts by assertion. KISS governs the number and interaction of mechanisms, not how few words are used to specify them. The preserved originals, retained reviews, and frozen drafts/coverage records in Git history remain available for checking that simplification has not discarded essential behavior.



### Structural ArrayList relationship

`std.relations.ArrayList` maintains a dense array of children. `append(self, child)`
adds a detached child at the end and records its parent and index. `remove(self,
child)` moves the last child into the removed position when necessary, updates
that child's index, clears the old last slot, and decrements the length. It then
clears the removed child's parent and resets its index to zero. Relocation does
not detach/reattach the moved child or change its membership reference count.
Append preserves order; removal may change it. The parent link determines
attachment; an index of zero alone does not. Storage, backlinks, and indices are
private. Public navigation provides length, indexed child access, parent, and
index; there is no public resize or writable slot access. Sorting and comparator
mechanisms are deferred.
