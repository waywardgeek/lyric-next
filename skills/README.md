# Lyric execution skills

Activate `lyric-spec-execution`, `lyric-coding`, and `lyric-visible-reasoning`
as persistent instructions. Explicitly load dependencies; on hosts without skill
activation, supply all three full bodies in persistent instructions. Reading a
file once is not activation. Supply the canonical public cheat sheet at
`docs/lyric-cheat-sheet.md`; no private author records are builder prerequisites.

Ensemble recursively discovers SKILL.md files under its host-selected directory
(`--skills-dir`); it does not automatically scan the workspace. The operator must
include this directory in the host catalog. Replacing the configured root may hide
other skills, so do not change it silently. These files are not installed or
live-load tested. Discovery grants no tools or filesystem authority: supply the
assignment's file/process permissions separately. No execution launch is implied.

Per-chapter language/reference feedback is advisory, not a new pass criterion.
The builder owns candidate code; Bill and the maintainer decide bootstrap changes.
Record actual accepted repairs and their evidence in `book/chapter-34.md`.

## Provenance

Forked from waywardgeek/dev-driven-specs revision
`3323fc1ed80ad7e729feac022ceac76d2ac6d83a`: spec-execution, coding and visible-reasoning.
The original Apache 2.0 license is retained in LICENSE. Changes use distinctive names,
add the cheat-sheet/feedback/bootstrap agreement and adapt C# mapping to Lyric.
The shared language reference stays outside the skill folder to avoid divergent
human and agent copies. These skills add no language features or student gates.
