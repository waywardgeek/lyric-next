# Ryu port — completed automated boundary

Cadence personally implemented the reference port and Chapters 0–6. One code review
and one text review completed; justified corrections were incorporated and affected
checks rerun. One fresh confined student reconstructed the library from public inputs
and pinned upstream, without reference source. It passed all 53 checks and the
walkthrough, received a saved-evidence audit, and was stopped without rerunning.

The reference is slower than native Ryu; the successful student was substantially
slower and allocated much more than the reference. Correctness, cleanup evidence,
performance, reconstruction, and human acceptance are separate claims. See
../PROVENANCE.md and ../evidence/verification-closeout.json.

Bill authorized a scoped commit. Human library walkthrough acceptance, publication,
installation, and compiler integration remain separate. No student code replaces the
reference. Proposed compiler ownership-syntax fix-it chapters are later work, not
part of this completed port.

Preserve the seven-chapter construction sequence, independent exact oracles, pinned
imports/licenses, source-specific benchmark records, and historical failed attempts.
Do not claim exhaustive IEEE coverage, universal leak freedom, or a speed win.
