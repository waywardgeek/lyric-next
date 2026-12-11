# Chapter 4 semantic comparison and focused upgrades

## Baseline limitation

Bill requested comparison with the C# checker immediately after Chapter 4. Local
history does not contain that checkpoint: the earliest semantic checker commit is
`7d01a3f0585d217b4d975325f154e43a1562a88d`, whose message describes Chapters 3–7
complete and Chapter 8 work in progress. Its parent has no semantic checker. The
saved Chapter 4 reference bundle also contains later features. Bill noted that we
probably forgot to commit while building the book, then requested a summary and
authorized the concrete improvements. Do not present this as a recovered Chapter 4
snapshot or exact same-scope whole-checker size comparison.

Lyric baseline: `82737b263d97a0b1e6084e5e2e40482278251cd5` plus documentation
follow-up `e483ef2b189b605225b192406501d7221ed980b5`. No retired candidate code reused.
The comparison reviewed current semantic/Common source, relevant integration,
applicable C# scalar/declaration/branch routines and supporting model/type/scope/
fact/symbol files. Later classes, arrays, loops, binding conditions and lifetime
analysis are outside the matched responsibilities. Source-cost analysis is not
measured speed parity.

## Corrections to the first comparison

Fresh exact inspection before editing found three recommendations were already
implemented in the baseline:

- `semantic_unique` returns the once-resolved permanent Sym; declaration callers
  already reuse it. There is no `scope_require_new` operation in this implementation.
- `semantic_require_type` is already declared in Common and used by body checking.
- `semantic_check` already obtains function-name spellings only in error branches.

These were comparison mistakes, not concurrent changes or implementation debt.
They were corrected in chat, and those paths are left alone. The initial draft also
used inaccurate function names and described four phases; the real expression walk
uses six states (0 through 5). Discard its matched-routine table rather than preserve
unreliable attributions. Inspect exact declarations before turning observations into
recommendations or edit anchors.

## Model: what held up

The new implementation avoided the retired effort's work-entry and membership graphs.
Scope-owned symbols use a genuine Sym-keyed HashIndex. Ordered parameter navigation
is a separate nonowning relationship over those same objects, not duplicate symbols.
Computed facts contain permanent type/category/integer values; ordinary identifier
bindings have two owning prerequisites, occurrence and symbol. No symbol handle is
hidden in a counted fact. Assignment facts and small value frames live on symbols.
Arithmetic scratch lives directly on syntax nodes as documented temporary extensions.

The C# reference owns facts in an analysis registry and destroys resolved facts with
symbols. Lyric deliberately separates dependency identity from computed values:
symbol destruction detaches bindings; independent facts may survive until fresh
analysis invalidates them. The completion lifecycle diagnostic verified that chosen
contract. A surviving fact is not evidence that its old name resolution survives.

Canonical permanent type identities add factory/index code absent from C# scalar
value descriptors. This is the agreed model, not justification for inventing another
registry. Nominal declaration lifetime remains a later-chapter question. Keep actual
navigation/dependency relationships and lookup-before-construction canonicalization.

## Confirmed improvements

### Bound branch traversal

Baseline `assignment_step` follows lexical parents through the global scope at every
Begin/Else/Finish stage. Filtering symbols inside the loop does not avoid scanning
that scope's index. With B branches and global index capacity G, unrelated declarations
add an avoidable O(B*G) scan component. Stop at the analysis's existing global-scope
relationship; no copied owner or new collection is needed.

Chapter 4 parameters are immutable and assigned on entry. Their flags never change,
so exclude Parameter symbols from branch frames. Select only stable Local kinds.
Do not select by mutable assigned flags: the selected set could then differ between
push and pop. Both arms still start from incoming state; continuing-arm joins and
error restoration/pop remain unchanged. Local scope membership is not mutated during
index traversal. Revisit this exclusion if later parameter semantics change.

### Avoid success-path spelling copies

Baseline `semantic_leaf` and `semantic_call` eagerly call `Sym.get_name()` before
knowing whether an error needs spelling. The actual library returns `copy self.text`;
generated C contains `ly_array_copy`. Move spelling acquisition into missing-name,
unassigned-read and wrong-arity branches. Type-as-value and nonfunction errors already
have fixed messages and need no spelling. This removes explicit requested copies and
temporaries; no measured allocation count or speedup is asserted.

### Name traversal phases and improve layout

The real byte phases are: clear, hint-left pending, hint-right pending, ready,
value-left pending, value-right pending. Introduce named constants without changing
storage or numeric behavior. Pending means resume after the child; READY means
completed discovery and entry to evaluation. Cleanup prunes clear subtrees and resets
entered nodes on all exits. Expand dense multi-operation statements rather than
counting compact formatting as a size advantage. Preserve capture-before-cleanup
around Result propagation.

## Other comparison results

C# parameter views repeatedly scan symbol lists for count/index access. Lyric walks
an ordered parameter relationship directly, avoiding that potentially quadratic
argument traversal. This is an algorithmic comparison, not measured performance.

Both implementations resolve names during hint discovery and checking. Lyric's
source-to-Sym conversion copies spelling before the indexed lookup; cached hashes
avoid rehashing stored scope keys, not this conversion. Further caching would need
its own validity and cost rationale. Do not bind names during discovery merely to
save work: discovery is intentionally read-only and does not report read errors.
The simpler verified copy removal should come first.

C# uses BigInteger for literals and constant arithmetic. Lyric uses a sign and u64
magnitude, checking accumulation and operations before host overflow, then selected
scalar bounds. It keeps scanning an oversized literal to report the correct suffix
range. This is real low-level work, not an ownership workaround. No general numeric
framework is warranted just to shorten those operations.

The C# hint/evaluation machinery supports later syntax and uses stacks/dictionaries;
Lyric uses iterative tree navigation and resident phase/hint/expected fields. It pays
node storage and mandatory reset but has no separate arithmetic work graph. Calls
check arguments separately; the completed chapter's pruning fix avoids cleaning
already-cleared argument subtrees again. Parser depth, semantic call nesting and
recursive counted teardown are distinct bounds.

Diagnostic kind naming is explicit in Lyric, where C# can use enum-name conversion.
Exact unsupported-kind diagnostics are required; do not drop them to reduce lines.
A reflection or generation framework is not justified solely by that switch.
Located diagnostics remain authoritative on analysis; Result carries only status.

## Size and verification boundaries

The baseline semantic/Common inventory is 1601 physical lines across nine semantic
files and two Common files. Mechanical categories: 78 blank, 129 comment-only,
245 brace-only, 1149 other. This excludes driver/parser integration and existing
source code; it includes model contracts, comments and diagnostic naming. The available
C# support plus checker is 3315 lines with later behavior. Their ratio is NOT a
same-scope language or implementation comparison. No reliable after-Chapter-4 C#
total exists in the inspected history.

The upgrades are authorized, but build requests are not passes. Ignored evidence is
under `build/ch04/upgrades`: preserved baseline source/executable/revision/hashes,
guarded edit scripts, build receipts and exact diagnostic comparisons. Source stays
fixed during consumers. Existing O0/O2 semantic checks and same-path before/after
exit/stdout/stderr comparisons verify the affected behavior; no new public grader,
bootstrap change, performance gate or Chapter 5 work is implied.

## Completed upgrade verification

The final campaign (`build/ch04/upgrades/final.sh`, job 5353) completed with
all six stages at exit zero and empty stderr: O0 and O2 builds, the unchanged
82-case semantic suite for each, and 82 exact baseline/new comparisons for each.
Comparison uses identical source paths and compares exit status, stdout and stderr
without normalization. The saved baseline is revision `e483ef2`; no public grader
was changed. The earlier step01 build and semantic/comparison checks also passed.
Two initial guarded edit attempts refused before writing any source; their receipts
are preserved separately from successful builds.

Final semantic/Common physical inventory is 1665 lines versus 1601: 56 added lines
are layout-only expansion in bodies/literals (whitespace-stripped contents match
the baseline), and eight are the branch boundary/comments and error-only spelling
layout. Nine phase-constant lines in common/syntax.ly lie outside that inventory.
The six phase values remain identical bytes. This is not a line-count reduction
or a measured runtime-speed claim. No lexer, Unicode, or parser behavior changed;
the earlier full Chapter 4 retained campaign remains separately recorded.

The final review covers all six changed source files and the corresponding teaching.
No additional ownership relationships, caches, bootstrap changes, or Chapter 5
features were introduced.

## Lessons

- A correct model still needs economical traversal boundaries and success paths.
- Filtering irrelevant children does not remove the cost of scanning their parent.
- Stable frame-selection criteria are necessary for symmetric push/pop cleanup.
- Cached index hashes do not eliminate spelling conversion or diagnostic copies.
- Recheck exact current source before recommending a helper that may already exist.
- Preserve honest comparison limits; a missing historical checkpoint cannot be
  replaced by subtracting later features mentally and claiming exact parity.
