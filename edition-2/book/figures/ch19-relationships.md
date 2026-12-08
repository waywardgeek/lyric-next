# Chapter 19 relationship inventory

The error-library figure introduces five stored-value relationships. Dotted
edges use the book's stored-value notation; they are not weak object links.
The two Result edges are alternatives: only the selected variant has an active
payload. No existing compiler relationship is drawn again.

- `result-ok-value`: Result<T> stores T in its active Ok variant. Copy and cleanup
  follow T's ordinary value rules, including recursive array copies and counted
  retention where applicable.
- `result-err-status`: Result<T> stores Status in its active Err variant. Copying
  that status retains its non-null details; cleanup releases it.
- `status-details`: Status stores one nullable counted ErrorDetails handle. Null
  means OK. Multiple Status values may retain the same details. Releasing one
  handle does not destroy details still retained by another. The counted runtime
  destroys the details when their final owning reference is released. This is not
  a new parent/back-pointer relationship: Status is value-like and counted handles
  follow the previously taught value-class lifetime contract.
- `details-code`: ErrorDetails stores one StatusCode value. The library factory
  refuses Ok; the code is a recovery category, not a mutable relationship.
- `details-message`: ErrorDetails stores one owned byte-array value. Its ordinary
  cleanup drops that array. `Status.message()` returns an explicit independent copy,
  not a borrow into the shared details.

Historical Edition 1 source map: stdlib/errors.ly. ErrorDetails is private and its fields have no public
mutators; this is public-API immutability, not a new immutable-class mechanism.
Result and Status are ordinary source declarations, not mirrored compiler layouts.
The compiler uses their canonical symbols and validates the representation it
requires. SVG generation uses the adjacent DOT source. Printed placement and
legibility must also be checked; source coverage alone is not visual verification.
