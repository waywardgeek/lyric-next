# Chapter 2 fresh implementation review

## Inputs and verified behavior

Cadence personally implemented this increment alongside the Edition 2 book. No
retired candidate implementation was reused. Original C# reference revision:
`058a3ab899a0e5bee1b18c02bbc5a92d093edfd7`. Approved bootstrap SHA-256:
`98ea1a44bc4a3ae42d9d6b37234b40721a09fafbc1e25adf62848be17e355f08`.
The build uses the existing ch07-struct-key-r1 bootstrap snapshot and its matching
standard library/native file support; no bootstrap change was made.

Run from edition-2 with LYRIC_BOOTSTRAP pointing to that DLL and DOTNET to the
existing dotnet executable. For OPT=0 and OPT=2, run `bash build.sh`, then:

```sh
python3 graders/ch02/tokens.py -- build/O0/lyric
python3 graders/ch02/unicode.py -- build/O0/lyric
python3 graders/ch01/grade.py -- build/O0/lyric
python3 graders/ch01/check_comparisons.py
```

Use O2 instead of O0 for the second configuration. Both are safe builds.
Build output is selected by OPT; build.sh does not take a positional output path.

Final receipts: `build/ch02/final-O0-r2` (job 3817) and
`build/ch02/final-O2` (job 3821). Both commands completed exit 0; every saved stderr
stream is empty. Each build passes 58/58 tokens, 99,826 NFC vectors, all 1,112,064
Unicode scalars, seven malformed requests, and 82/82 source cases. The comparison
self-check passes in the O0 campaign. Graders were unchanged. Human walkthrough,
self-compilation, later chapters and measured performance parity are not claimed.

## Model and execution

Common declares value-like positions/spans/results, token vocabulary and callable
operations. SourceFile owns ordered Token objects through a maintained ArrayList;
constructors initialize fields before publishing membership. Source spelling and
suffixes are spans, not copied strings. Literal payload is copied once from a
reusable buffer into its token. A separate presence bit distinguishes absent
payload from an empty literal. Generated cleanup detaches destroyed tokens.

Scanning uses a local value cursor and byte-valued delimiter stack, not a graph of
scanner objects. The top mode controls newline suppression; nested ordinary braces
sit above the interpolation marker. Two braces in string text decode to one;
expression tokens retain normal lexer behavior. Raw triple strings trim outer
ASCII whitespace and preserve interior bytes. Symbols preserve literal bytes.
Source validation runs before lexing. Lexing finishes before inspection output,
so lexical errors never publish partial token output. End tokens carry the full
inspection schema. Re-lexing destroys the previous stream through fresh relation
lookups, with no saved handle across deletion.

Identifiers decode to reusable scalar buffers. Canonical decomposition, stable
combining-class insertion ordering and blocked composition implement NFC, with
algorithmic Hangul handling. Immutable generated tables use binary search. Three
separate local buffers avoid treating independent mutable arrays as one storage
root; no snapshot/wrapper workaround is needed. The generator validates the
maximum two-scalar canonical decomposition record before emitting tables.

Unicode inspection accepts scalar data rather than applying source-character
restrictions. It validates every request before output, then reparses with reused
buffers. This intentional second pass preserves the no-partial-output contract
without retaining a request object graph.

## Personal comparison and coverage

Read all changed handwritten Lyric files: Common declarations, six lexer files,
Unicode normalization/inspection, driver and the span-output change. Read the
Python table generator. Generated table role and construction were reviewed,
not every numeric entry manually proofread; the full Unicode corpus supplies
behavioral evidence. Read the original reference Lexer/SourceFile.cs (including
WriteTokens), Common/Token.cs, Model/Token.cs, Unicode/IdentifierRules.cs and driver.

Lexer/model/token inspection: 888 handwritten Lyric lines versus 672 C# lines
(589 lexer/output + 25 Common token + 58 model token), about 32% larger. This is
not size parity. Lyric explicitly threads cursor/failure state between functions,
encodes decoded scalars, and writes JSON byte lists; C# uses local functions,
exceptions and framework serialization. The split keeps these responsibilities
visible. Considered consolidating helpers into one scanner; rejected line-count
compression that leaves the same operations less clear. Removed unused constants,
a dead cursor, stale comments and unsupported legacy operators instead. No
membership lookup wrappers, retained continuation graph or duplicate scanner was
introduced. NFC implementation is 159 Lyric versus 161 C# lines, excluding tables.
Additional Unicode request parsing replaces framework JSON facilities; it is not
part of that NFC-only count. Physical lines are an accounting aid, not complexity.

Both scanners advance directly over authoritative source bytes. Lyric keyword and
punctuation matching uses fixed immutable arrays, like the reference's bounded
vocabulary; no per-token table construction. Lyric reuses normalization buffers
rather than allocating a spelling string and normalization lists per identifier.
Binary search has logarithmic table lookup instead of the reference dictionaries'
expected constant-time lookup; it is the chapter's explicit permitted alternative,
not a claim of equal speed. Combining-mark insertion ordering can be quadratic
in a long mark run in both implementations. Span JSON avoids copying token text.
Payload copy, token allocations, two-pass request handling and Chapter 1 loading
costs remain explicit. No benchmark or unmeasured performance parity is claimed.

## Failures and lessons

Early lexer work implemented incorrect forms and initially attributed them to a
mismatched reference revision. Full rereading disproved that attribution: 058a3ab
already implements triple raw strings, literal backticks, doubled braces and
{expression} interpolation. The error was the implementation assumptions/reading,
not the reference. Establish contracts from actual source before coding or blaming
version drift. Book, unchanged grader, and complete reference now agree on these
forms.

Preserved attempts include failed syntax/type builds, a successful build followed
by 58 launch failures from a nonexistent positional output path, then actual
4/58, 41/58, 57/58 and 58/58 token runs. Shared protocol errors explained many
failures: complete End fields, exact diagnostic wording and tuple-index category.
Review after green fixtures removed extra unsupported compound operators, showing
why fixtures do not replace contract review. The final-O0 cleanup build failed
because one assignment to a removed cursor remained; final-O0-r2 corrects it.
Guarded multi-file scripts can save earlier files before a later guard fails;
partial edits and shell wrapper statuses were reported separately. Failed receipts
remain under build/ch02 and were not overwritten.
