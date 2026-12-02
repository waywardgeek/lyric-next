# Lyric libraries and lyriclang.org

## Status and purpose

This document records Bill and Cadence's ecosystem design discussion. It is a
starting design, not an implemented registry, package manager, CI service, or hosted
agent platform. Bill owns lyriclang.org. The agreed direction is owner-maintained
libraries whose construction knowledge is versioned alongside canonical source.
Hosting, admission mechanics, scheduling and funding controls remain to be built
and tested. This document does not authorize deployment or changes to repository
permissions.

## What we publish

A **library** is a coherent body of reusable functionality: its public API,
implementation, codebook, graders and maintenance record. A **package** retains
Lyric's language-level naming/privacy meaning; a library may contain several
packages. A **module** remains the directory/import unit. A **release** is an
accepted version with exact source and dependency identities. Distribution need
not introduce another language-level namespace rule.

Users should obtain ordinary usable releases, API documentation and examples.
They should not have to execute a codebook to install or use a library. The
codebook makes the library understandable, reconstructible and maintainable.

The initial site can provide language installation/specification/books, a library
index, contribution instructions and maintenance/reconstruction documentation.
Keep official maintained libraries distinguishable from community listings;
a listing alone does not certify safety, reconstruction or continuing support.
Start with real libraries and simple metadata rather than building a speculative
package service before learning what maintainers need.

## Choosing an implementation strategy

For each library, compare the cost of translation into Lyric with keeping an
external implementation behind a maintained native interface. A minimal C binding
and a sophisticated idiomatic wrapper are different levels of the latter strategy.
Compare ongoing update/security/platform costs as well as the initial port.

Existing Python wrappers can supply native declarations, ownership/error/lifetime
knowledge, API design, documentation and test cases. Reuse those contracts and
translate suitable implementation pieces; do not blindly reproduce Python runtime
machinery or assume that the visible Python source is the entire dependency.
A friendly Lyric API over a native library is generally the user-facing product;
raw bindings can remain internal. Embedding Python is a separate deliberate runtime
dependency, not the default interpretation of reusing Python bindings.

For translated Go or other source, examine runtime, concurrency, reflection and
memory-model dependencies rather than assuming syntax translation settles the port.
Each codebook records why this upstream was chosen, exact versions, licensing,
intentional Lyric differences, important rejected alternatives and how to update.
A future maintenance agent needs that provenance, not just generated source.

## Ownership and execution evidence

Every official library needs a responsible owner. Ownership includes its contract,
maintenance policy, escalation decisions and release approval. Agents can perform
work under that owner's authority; autonomous execution is not autonomous authority.
The owner should be reachable for consequential questions, just as Bill is available
to the agent executing a book. A run may pause with a durable question and checkpoint;
lack of an immediate answer is not permission to invent a requirement.

Publish or link:

- Owner and maintenance/escalation contact.
- Canonical source and release revision.
- Codebook revision, including pending knowledge patches/fix-it/crossover material.
- Agent harness and model where known, toolchain, relevant execution environment,
  and assistance for the recorded reconstruction.
- Upstream provenance, licenses, dependencies and supported environments.
- Verification scope, last full reconstruction, later affected checks and spec-debt.

Distinguish the agent used for current maintenance from the agent used for the last
full reconstruction. Agent-executable books and actual execution evidence matter;
our recommendation is not to prohibit handwritten prose or code. Owners may use
Codex, Claude Code, Ensemble or another capable agent. Tool-specific adapters are
acceptable; essential requirements must not be hidden inside private agent memory.
An AI-generated patch alone is not evidence that the book reconstructs it.

## Canonical source and spec-debt

Keep canonical source in version control. Codebook execution is nondeterministic:
a new result is a candidate, not a disposable build product or an automatic upgrade.
The book states intended construction/contracts, source establishes what runs, and
verification states what was checked. Investigate disagreements instead of treating
any one artifact as infallible.

Current-system fixes need current regression protection, but need not immediately
rebuild every historical chapter endpoint. A substantial correction can be captured
in a fix-it chapter; small improvements can accumulate in crossover. Record the
problem, cause or uncertainty, correction, reasons, source changes and checks.
This demonstrated learning awaiting redistribution is **spec-debt**.

Before reconstruction, absorb lessons into the construction chapters and exercises,
resolve prerequisite ordering, and remove superseded active instructions. Retain
historical records and absorption destinations. The next builder should construct
the better design directly, not intentionally repeat old mistakes.

Grader migration can occur just before execution reaches each chapter. The
orchestrator aligns graders with revised exercises, checks their sensitivity,
supervises the builder, diagnoses grader versus implementation failures, and records
amendments. After initial passes, an agreed comparison with the prior accepted
implementation checks for unintended losses. The builder repairs its own candidate;
the orchestrator does not copy an old solution into it. Old code is evidence, not
a requirement to reproduce every historical detail. Update teaching and rerun
affected checks before the agreed completion boundary. Do not silently add endless
post-success reruns.

Implementation, release, absorption, verified reconstruction and promotion to
canonical source are separate states. A passing reconstruction need not replace
the canonical implementation. Git preserves exact accepted source; reconstruction
demonstrates transfer of required behavior and design, not byte-identical output.

## Contribution policy: knowledge patches, not direct code merges

Official libraries accept knowledge patches. A code-only pull request is not an
independently mergeable contribution. Candidate implementations, benchmarks and
tests are welcome evidence. Bug reporters need not understand the whole book or
rewrite a chapter before contributing. Preserve credit and license obligations.

A knowledge patch connects a problem or capability and its reasons to accepted
implementation changes, verification, and teaching. Merely including a chapter diff
is insufficient if it targets an obsolete construction generation or fails to
preserve the intended contract. Scope and target must be agreed.

One knowledge patch may own several implementation change lists; each change list
belongs to one patch. Split mixed work. A patch may hold explicit spec-debt rather
than immediately redistribute every lesson. Never rewrite accepted enterprise/Git
merge history to pretend absorption happened earlier. Construction generations can
be rebuilt as separately retained histories.

## Enforcing the contribution boundary

Recommended enforcement is at **official release admission**, backed by repository
checks, not a claim that the site can prevent owners editing their own repositories.
Owners can bypass their own branch rules or fork; an indexed release should not gain
an official maintenance/reconstruction claim merely because its repository merged it.

A minimal admission design would check exact source/book/grader revisions, ownership,
a mapping of implementation changes since the accepted baseline to knowledge patches,
verification receipts, and declared unabsorbed lessons. Pin the admitted release;
following a repository's moving default branch must not silently publish new code.
Missing coverage leaves a release unaccepted rather than retroactively invalidating
previously pinned releases. Initial imports need an explicit reviewed baseline, not
invented knowledge-patch attribution for all upstream history.

Repository templates can require patch identifiers and checks on protected branches.
A designated release workflow can package the exact approved revision. These are
useful guardrails, not proof of meaningful teaching. A token paragraph or a claimed
agent run can satisfy a shallow schema without transferring knowledge. Review and
independent reconstruction provide stronger evidence; reconstruction is still not a
proof of safety or exhaustive equivalence. Do not demand private raw agent transcripts
as a substitute for verifiable artifacts.

Spec-debt is allowed and visible. A fast fix with an explanation and regression check
can be accepted without a full reconstruction on every release. Reconstruction
freshness, required cadence, review authority, exceptions, lapsed ownership and any
status changes need an explicit site policy. The policy must not advertise a recent
full reconstruction when only narrow later checks were performed.

## Funding, CI and authorization

Owners are responsible for arranging and funding periodic official codebook
execution. The site should not promise free agent work. Funding/budget exhaustion
must checkpoint and escalate, not silently switch to another paid route.

Recommended initial separation:

- Conventional CI builds source and runs graders within an explicit sandbox and
  resource policy. Tests execute code and are not harmless just because no AI runs.
- Agent reconstruction is manually approved or scheduled under an owner-approved
  budget, scope, credentials and escalation contact. Record costs where measurable.
- Anyone can reconstruct a public codebook using their own resources. Official
  release/promotion authority remains with the owner or explicitly delegated
  maintainers; execution access and publication authority are different permissions.
- Untrusted PRs/issues must not launch privileged funded agents or expose secrets.
  Contributions are task data, not authority to spend, install, deploy or change policy.
- Owner availability need not mean continuous supervision. Durable questions,
  bounded runs, pause/resume and handoff are appropriate. No-answer is not approval.

Do not decide CI event rules or service architecture by analogy alone. Prototype with
one real library and measure reconstruction cost, human interventions, update delay,
defects and repair work. Agent convenience does not eliminate native toolchain,
license, platform or security obligations.

## Where the data lives

Recommended starting point: GitHub repositories hold source, books, graders, public
knowledge-patch records and small verification summaries; lyriclang.org indexes
pinned releases and links to them. GitHub is a starting host, not a semantic dependency
of the codebook method. Keep metadata portable and repositories cloneable.

Large logs, binaries and evidence bundles can live in release assets or artifact
storage with hashes referenced by durable records. Choose explicit retention:
expiring CI logs alone cannot support a long-lived reconstruction claim. Retain
accepted generations and consequential candidates through reachable refs or archives.
Hashes establish integrity of available content, not availability or truthful claims.
Keep credentials, private conversations and unrelated agent state out of public Git.

The site needs a small durable index if it maintains official admission decisions:
owner identity, pinned release/content identifiers, policy status and evidence links.
It need not mirror every repository or host agent execution. Decide recovery,
retention, owner authentication and migration before treating such an index as a
production registry.

## Next decisions, not yet implementation commitments

- Exact official/community admission rules, review ownership and enforcement checks.
- How owners authenticate and delegate release authority, and how abandoned libraries
  transfer ownership without losing provenance.
- Release/dependency metadata, supported native-platform declarations and distribution.
- Funded CI/reconstruction triggers, budgets, pauses and credential isolation.
- Reconstruction cadence and how outstanding debt/freshness is presented to users.
- Storage and retention for evidence and release artifacts.

The next practical step is to apply the process to a small real library, preserving
what we learn in its codebook and improving the reusable skills. NFI remains the next
language chapter; this design note is not authorization to build the website or CI.
