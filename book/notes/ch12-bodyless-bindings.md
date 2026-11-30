# Chapter 12 correction: bodyless implementation bindings

Bill approved a targeted correction without rerunning students: preserve interface
declarations and binding semantics, but remove impl bodies. A binding selects the
interface, participant classes/labels and optional ownership policy; it does not
supply overrides or adapters. Empty braces add no information. Mapping ordinary
algorithms onto application data remains a separate future design.

The handwritten parser now returns the binding after its optional policy; the PEG
matches that boundary. Obsolete adapter-only parser helpers and PEG productions
were removed. Supplied empty and nonempty bodies are rejected. Existing participant
identity, scope placement, ownership and destruction semantics are unchanged.

Current Chapter 12 teaching, active examples and executable fixtures use bodyless
bindings. Historical development records, background proposals and isolated student
bundles remain unchanged. Two old Chapter 3 adapter parse trees were replaced by
bodyless binding trees. Chapter 12's missing-body rejection became a positive,
and two explicit body-rejection fixtures were added. This is an agreed syntax
contract change, not weakening a valid behavioral regression.

Verification completed: focused job 564 passed the Debug build, 71 syntax trees,
161 general recognition cases, and all 18 Chapter 12 recognition/PEG cases.
Serial frozen-input campaign 568 reached terminal exit 0 with all requested checks
passed: retained cumulative tests through Chapter 15 in Debug and Release (each
ending with 197 execution cases, 168 rejection cases, 37 model/IR observations and
16 syntax checks); separate Chapter 16 default-mode generators (45 execution,
20 rejection) and array iteration (18 execution, 16 rejection) in both configurations;
and PEG Chapter 3 (161 fixtures) and Chapter 13 (6 fixtures). Logs are retained in
`/tmp/impl-body-verification/`. The freeze ended only after terminal completion.
This is not a new eight-mode campaign. No student was rerun, and no new review,
commit or human walkthrough is implied.

Edit failures: an initial script changed the handwritten parser then stopped on a
PEG anchor mismatch; further refused anchors changed nothing. The first completed
edit failed compilation because it used the wrong local parser name and omitted
TypeArguments' required roles argument. Corrected to the existing Impl dispatcher
and TypeArguments(roles: true), then built and verified syntax successfully.
JSON fixture migration was completed on decoded source strings so escaped newlines
could not cause cross-declaration matching. These were editing/setup failures,
not evidence of a compiler semantic regression.
