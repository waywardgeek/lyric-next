# Dynamic Class Extensions — post-crossover chapter notes

## Status and placement

Bill explicitly selected this as the last proposed chapter, after the self-hosting
crossover, immediately following the deferred reusable graph-library mapping chapter.
The chapter number remains provisional. Dynamic extensions are NOT a
bootstrap prerequisite. These notes capture design experience and a future working
increment; no syntax, compiler implementation, safety proof or performance result
is established here.

The initial self-hosted compiler may retain ordinary private optimizer fields on
its IR objects throughout their lifetimes. Accept that storage overhead initially;
do not add a speculative extension framework before we have the actual workload.
The later chapter migrates demonstrated optimizer working state into dynamic
extensions, preserving algorithms and object identity while releasing that storage
when the optimizer finishes.

## Motivation: state belonging to a layer, not every base object's lifetime

Shared domain objects need different additional state for different activities.
A visited flag illustrates the issue: it is algorithm working state, not useful
persistent design data, so Bill kept it out of the shared design vocabulary.
Private static class contributions solve visibility and source organization, but
do not by themselves give the added storage an independent lifetime.

A balanced-tree visited set has logarithmic operations; a hash set can give expected
constant-time operations, and dense indexed storage can preserve linear traversal.
Those facts do not make their allocation, lookup and locality costs equal to a
simple indexed flag. Measure actual alternatives rather than claim all sets make
traversal superlinear or that equivalent asymptotic bounds mean equivalent speed.

## Bill's DataDraw / ViASIC experience

This is Bill's account, not a fresh audit of historical source. At ViASIC the
shared model had logical and physical data-structure groups. Logical supported
netlist parsing/writing and technology mapping; placing, routing, timing analysis
and GDSII output needed both logical and physical data. Physical extended logical
classes including Net, Inst and Netlist. Router-specific extensions could form a
second layer, and GUI extensions a third, displaying paths explored during A-star
routing. Bill reports that visualizing this activity was critical to debugging
and high-quality results. Extensions were not limited to short-lived scratch:
physical data itself was a substantial independently managed domain layer.

DataDraw targeted C, not formal language packages. Each .dd class-description file
generated one .c and one .h file. Logical and physical had separate .dd files in
Common. Handwritten high-level headers declared exported operations and included
either just the logical generated header, or both logical and physical headers.
Thus separate definition groups could coexist in one directory and shared package
organization; neither package nor module was the right activation boundary.

Bill generally extended classes collectively and destroyed extensions collectively
for an entire group, rather than allocating arbitrary independent per-invocation
attachments. He used layered extensions: A extended by B, then C, sometimes D.
Do not silently replace this model with keyed property maps or assume nested
invocations require independent extension instances; that is not an adopted need.

With AoS, common objects had void-pointer extension links. Generated per-class
extension-destructor callback chains were installed by generated Start functions.
Stop functions destroyed group extensions and restored the previous callback-chain
state. This was coordinated generated lifecycle machinery, not merely a void-pointer
cast. However, callers manually ordered Start/Stop, and getting that order wrong
could crash. Bill explicitly corrected the earlier broad memory-safety claim:
generated cleanup under expected ordering did NOT make the complete system safe.

With SoA, per-object extension pointers disappear. Extension field arrays cover
the same slot space/backing capacity as the class being extended; the base object's
index selects its added fields directly. This avoids per-object pointer traversal
or hash lookup. Shared slot identity expresses correspondence, not an independently
allocated extension-object identity. Coordinated growth, slot initialization/reuse,
object cleanup and group teardown still require a lifecycle contract. This is the
reported representation model, not a measured current Lyric implementation.

## Three independent boundaries

- Module: source organization and imports.
- Package: naming and access permission.
- Data-structure definition group: cooperating classes/extensions whose storage
  and lifecycle are managed together.

Bill naturally organizes these groups in DataDraw-style definition files. Preserve
that explicit grouping rather than inferring lifetime from directories or packages.
A definition file is the starting mental model; a new extension, keyword, descriptor
format, or physical file as a mandatory runtime boundary has NOT been selected.

## Intended safety and ownership obligations

The future feature must not rely on callers remembering an unsafe Start/Stop order.
A dependent layer must not continue using extension storage after its provider has
stopped. Destroying a base object must clean up its active extension state; ending
an extension group must not accidentally destroy the underlying domain objects.
Layered dependencies, owned contents and relationships must remain complete during
cleanup. References into extension storage must not outlive that storage, including
through helpers or derived aliases. Reallocation and slot reuse cannot revive stale
references. Existing ownership and lifetime guarantees remain requirements.

These are intended obligations, not an adopted algorithm. Rejecting an invalid stop,
ordered cascading teardown and owning scopes are alternatives to investigate with
Bill, not mechanisms already chosen. Decide activation over pre-existing objects,
construction while active, initialization failure, partial cleanup, dependency
ordering and valid access before claiming memory safety. Keep authoritative state
and genuine relationships; avoid duplicate registries or service bags as shortcuts.

## Demonstrated increment and evidence to earn

After crossover, inspect real optimizer state attached to IR classes and choose a
bounded useful pass. Establish behavior and memory/runtime baselines, then migrate
its working state without changing the algorithm or base-object identities.
Demonstrate activation, valid use, base-object destruction while active, group
teardown, and a concrete layered case. Include negative lifetime/order checks that
reject or safely fail before invalid access, not tests that execute unsafe paths.

Retain independent public graders for behavior, ownership and lifecycle. Verify
both AoS and SoA representation effects. Measure allocation/retained storage and
runtime on representative compiler work; distinguish reserved capacity, actual
resident memory and elapsed time. No speedup or memory-saving quantity is promised.
Show that state storage can be reclaimed after the optimizer finishes, and account
for any costs introduced during its execution. Teach the implementation only after
it works, including failures and reasons at their original construction points.

## Scope discipline

Do not delay self-hosting for this capability. Do not retrofit current compiler
storage, invent extension syntax, introduce dynamic dispatch or change package/module
semantics merely by recording this plan. Dynamic extension lifetime, runtime method
dispatch, compile-time class contributions, relationship declarations and graph
mapping are distinct requirements even if some implementation machinery is reusable.
