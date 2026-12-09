# Edition 2 PEG comparison adapter

This copy preserves the independent recognizer and token adapter from `tools/peg`, but selects the implementation explicitly through `LYRIC_LEXER_COMMAND`, a JSON command array. There is no implicit reference compiler fallback or shell invocation. `LYRIC_CANDIDATE_ROOT` selects the directory containing `lyric-grammar.peg`. Use the supplied pinned Peggy package through `NODE_PATH`; checks perform no installation.

See [Chapter 3](../../book/chapter-03.md) for exact commands. Always pass `edition-2/graders/ch03/cases.json` for the chapter workload; the local development default is smaller. Stable serialized token/node names need not equal source keywords. These checks establish syntax observations, not semantic admission or ownership correctness.
