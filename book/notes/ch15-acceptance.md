# Chapter 15 acceptance

Bill accepted Chapter 15 and `make spin15`, and authorized a scoped Git commit.
He will push; this acceptance does not authorize a push by the collaborator.

Implemented scope: named and generic enums, anonymous tagged unions, copied
patterns, exhaustive statement/value match, guards and alternatives, active-tag
ownership and cleanup, and supported compositional payload storage. Conditional
binding and let-else were deliberately removed from both grammars. Explicit
borrowed-payload patterns remain deferred.

## Evidence and limits

- Match-only cumulative campaign 2226 passed Debug and Release, including retained
  earlier chapters. Chapter 15 contributed 197 execution cases, 168 rejections,
  37 model/IR observations, and then 14 syntax fixtures per configuration.
- Its changed 30 execution / 18 rejection slice passed the three additional
  layout/runtime-debug modes per configuration, with C at O0 and O2. This was
  not the entire suite in every mode. The automated walkthrough passed four modes.
- Subsequent parser-removal campaign 2339 passed full default Chapter 15 checks
  in both configurations with the updated 16 syntax fixtures, plus 70 parser
  trees, 157 recognition cases, and 7 boundary cases per configuration. PEG/parser
  comparison passed 50 base and 16 Chapter 15 fixtures. No whole-book cumulative
  rerun after that parser-only change is claimed.
- One consolidated code review completed before match-only reduction. One text
  review completed after reduction and before parser removal; its justified
  corrections were incorporated. Neither is claimed as a later re-review.
- Bill reported that the current chapter and `make spin15` look good.
- Fresh student reconstruction and rendered-page inspection were not performed.

No student result, formal safety proof, performance measurement, or new review
is inferred from acceptance. Scratch programs and local caches are excluded.
