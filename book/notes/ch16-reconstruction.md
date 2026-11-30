# Chapter 16 reconstruction: same-student completion and follow-up

The confined `ch16-student-1` trial submitted completion and was stopped without a post-success rerun. Its candidate remains separate; no student implementation was merged into the reference. The trial itself did not establish human acceptance, commit or publication; the later acceptance is recorded below.

## Evidence and limits

The retained submission and student `COMPLETION.md`, `STUDENT-NOTES.md`, and selected saved receipts were inspected. Final default Debug and Release suites report generator 44 execution / 17 specified rejection cases and arrays 18 / 15. Focused final tests cover immutable generator-binding rejection, mutable local copy, and rejection of tuple/indexed binding patterns. The retained Chapters 1–15 campaign completed successfully according to the collected receipt. Earlier eight-mode behavior/direct-C and model checks are preserved, but predate the final two narrow admission corrections; they are not represented as a repeated final-source eight-mode campaign.

The final local driver exited 1 because its walkthrough wrapper expected the wrong string. The published program correctly expects `ZbZd`. The student corrected its wrapper and verified the four existing binaries with exact stdout, empty stderr and exit 0. No candidate change or repeat of unrelated successful campaigns was needed. Performance comparisons are observational, not universal speed claims.

Parent independently verified all 531 entries in the final trial-input manifest. The student's complete evidence remains in its own trial workspace, with chronological commands and failed attempts retained. No additional reviewer campaign was requested.

## Assistance and lessons

- Isolation must include public grader data and executable dependencies: Unicode data and offline Peggy dependencies were missing from initial packaging. They were supplied without network installation or reference-implementation exposure. All earlier manifest hashes were preserved when adding resources.
- Exactly one syntactic yield site can execute zero or many times. This existing public requirement was clarified; multiple-site consumer cloning was not required.
- Copied generator binding mutability was underspecified in public prose. The intended immutable/let-like rule is now explicit in Chapter 16 before the IR section and in the language specification before consumer control flow. Copying specifies ownership, not write authority; a separate `var working = item` supplies a mutable working copy. Handle immutability does not freeze the object.
- Single-name array bindings were already required. Passing existing cases did not prevent the student accidentally admitting an indexed/tuple form; its bounded review caught and corrected this. Additional retained rejection coverage should be discussed, not silently used to rerun the passing trial.
- Wrapper flags and compiler flags have different positions. Invalid invocations are setup failures, not compiler results. Walkthrough expectations must come from the actual published program.

This is clarification-assisted reconstruction, not proof of unassisted sufficiency of the original prose.

## Authorized reference follow-up

Bill authorized a bounded reference repair after the passing student was stopped. Compile-only baselines confirmed that unused generic producers with zero and two yield sites were both incorrectly accepted with exit 0. The immutable-generator-binding and indexed-array-binding controls already rejected correctly; a separate mutable-copy positive passed.

The reference now shares `CheckGeneratorSyntax` between the pre-filter generic-template visit and guarded concrete signature checking. It counts the existing producer-body syntax without resolving type parameters; supported yielded types remain checked after substitution. No persistent registry, lowering, or ownership mechanism changed. This distinction is taught in the chapter's specialization section, and immutable binding semantics now sit beside checking rather than after retirement.

Public retained coverage is now 45 generator execution cases / 20 specified rejections and 18 array execution cases / 16 specified rejections. The focused repaired baseline passed. The serial frozen campaign completed with terminal exit 0. Saved logs numerically verify all eight Chapter 16 cells: generators 45/20, arrays 18/16, and the allocation-free numeric generator direct-C check plus its runtime case. This inline check is not the separate array-copy structural grader. Retained generics passed 17 executions/10 rejections in both configurations. The full cumulative Chapter 1–15 command passed in Debug and Release, each ending with Chapter 15 totals of 197 executions, 168 rejections, 37 model/IR observations, and 16 syntax checks. Receipts are in `/tmp/ch16-reference-followup/`; the input freeze is lifted. The stopped student's bundle and receipts are unchanged, and the passing candidate has not been rerun or edited.

This closes the authorized bounded reference repair, not human chapter acceptance. No further reviewer or student was launched, and no commit, push, installation, or human walkthrough was performed in this phase.

## Human acceptance and commit boundary

After the bounded reference repair, Bill approved both the chapter prose and Take it for a Spin, then explicitly authorized the scoped Chapter 16 commit including the agreed safe-iteration removal. No new student run or review was requested. The unrelated Makefile billtest customization, scratch sources, and Python caches are excluded. Commit authorization does not authorize pushing, installation or restart.
