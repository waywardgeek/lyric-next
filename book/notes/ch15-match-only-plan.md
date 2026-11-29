# Chapter 15: match-only scope reduction

Bill delegated the language choice to Cadence, approved the match-only recommendation, and authorized autonomous planning and execution. This is a deliberate language simplification, not a response to a known failing implementation.

## Decision and reasons

Keep exhaustive statement/value `match`, copied bindings, guards, alternatives, and typed union payload patterns. Defer `if let` and `let-else`. Value-producing match can keep the successful continuation flat without introducing special declaration scoping or annotation meaning. Multiple-field extraction can return a tuple; no-shadowing remains unchanged. Reconsider conveniences only from concrete Lyric use.

Bill subsequently authorized removing both forms from the PEG and recursive-descent parser as well: the grammar is repeatedly read as documentation and must teach the supported language. Both forms now reject during parsing. The former positive recognition/tree contracts are explicitly superseded by negative recognition and ordinary-if initializer controls. Borrowed payload patterns remain deferred independently.

## Execution plan

1. Preserve original verification/review receipts and Bill's accepted original spin15 walkthrough.
2. Replace conditional-binding behavior fixtures with match-based controls preserving evaluation order, independent copies, counted cleanup, returned values, scope isolation, reference last-use checks, and loop break/continue cleanup. Retain explicit deferred-syntax negatives. Do not weaken unrelated retained requirements.
3. Remove PatternMatchView and special if-let/let-else semantic, lifetime, and lowering branches. Use existing match syntax directly. Keep ordinary if/declarations and recursive pattern algorithms intact.
4. Update root spec, chapter, relationship companion, grammar review/roadmap, grader instructions and spin15. Preserve historical receipts as historical.
5. Verify focused controls in all layout/runtime modes and both configurations, parser/PEG recognition contracts, and complete cumulative suite. Run revised make spin15; automated success does not inherit human acceptance of the previous version.
6. Incorporate the single code review (original version: no required corrections) and perform the already-authorized single text review after fixes. No re-review campaign or fresh student without further authority.

## Boundaries

No commit, push, install, restart, or student reconstruction. Preserve scratch programs and unrelated work. Source/graders/assemblies frozen during each verification run. Record failures and exact terminal results. Current accepted receipts describe the pre-reduction version until explicitly superseded.

## Status

Implementation and fixture migration complete. Campaign2226 exited zero: cumulative Debug/Release, changed 30/18 slice in the remaining three modes per configuration, and revised spin15. Numerical receipts checked in2246. PEG2233 passed50 retained and14 Chapter15 fixtures. Code reviewer submitted once; no required corrections in the inspected pre-reduction version. The single text review is complete; its stale walkthrough-status finding and optional continuation-fact clarification are incorporated. No re-review was requested. Human accepted original spin15; revised walkthrough has automated verification only.

Parser removal is also complete: campaign2339 exited zero, including PEG/parser agreement, parser trees/recognition/boundaries, and full default Chapter 15 Debug/Release checks. This supersedes recognition compatibility, not the historical evidence recorded above. No new whole-book cumulative run, reviewer, or walkthrough acceptance is claimed.
