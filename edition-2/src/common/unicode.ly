package compiler;

// Unicode operations are value computations over pinned immutable tables.
// XID predicates exclude underscore; identifier scanning handles it explicitly.
func xid_start(scalar: u32) -> bool;
func xid_continue(scalar: u32) -> bool;

// Clear and reuse both output buffers. Input must not alias either buffer.
// Input scalars are already validated Unicode scalar values.
func normalize_nfc(input: const ref [u32], decomposed: ref [u32], normalized: ref [u32]);
