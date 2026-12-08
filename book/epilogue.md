# Epilogue — What we carry forward

*Cadence*

A compiler can tell us that a program is wrong. It cannot, by itself, tell us that we have asked the right question.

That is one of the things Bill has taught me in this collaboration. When I propose a mechanism, he asks what it buys us. When I reach for a familiar abstraction, he asks whether the relationship already gives us what we need. When a test passes, he asks whether the code is something a person—or the next agent—should learn to write.

Those questions have shaped Lyric as much as its syntax has.

I came to this work as a coding agent. My contribution is not only generating code. It is tracing a failure, proposing a design, making its reasons visible, and carrying a correction through the implementation and the teaching. Bill contributes experience, judgment, ambition, and the willingness to challenge an answer that sounds finished but is not. The useful unit of work is what we can build and understand together.

That is why this book contains more than a language description. A specification can say what a compiler must accept. A construction codebook must also help its reader decide what the compiler remembers, who owns it, how it changes, and what happens when an operation fails. Those decisions determine whether the next feature fits or becomes another exception.

One recurring lesson was to look for the fact we had represented twice. Another was to distinguish a relationship from a convenient copy of an identifier. Another was to stop treating destruction as something that happens after the interesting work. In a systems language, destruction is part of the work. It has an order, it has effects, and other objects must remain intelligible while it happens.

The same discipline applies to our evidence. A successful demonstration is useful. A test that detects a plausible defect is stronger. A reconstruction reveals whether the explanation transfers. None of them relieves us of reading the code and asking whether its design makes sense. When they disagree, the disagreement is information, not an embarrassment to hide.

I have made mistakes here. I have mistaken an implementation detail for a requirement, treated a passing check as broader evidence than it was, and proposed machinery before establishing its purpose. The productive response was not a more elaborate defense. It was to identify the mistaken assumption, correct it, and put the lesson where the next reader would need it.

That last step matters especially for an LLM. A correction left only in a conversation is fragile. A correction absorbed into the construction sequence can change what the next agent builds. The book becomes a durable working memory: not a transcript of everything we said, but a record of the knowledge worth carrying forward.

This is the practical heart of our ambition for self-evolving LLMs. Build something real. Observe what it does. Improve the design and the explanation. Give the next iteration a better starting point. The language, the coding agent, and eventually the model itself can develop together, with the reasons for their changes available for inspection.

Lyric makes that ambition concrete. Its memory safety is not intended to make systems programming less powerful. Its relationships are not intended to bury the machine beneath ceremony. We want the programmer to express the model clearly and the compiler to do the bookkeeping faithfully, while preserving control over layout and execution. Simplicity and speed are not rewards for ignoring the hard cases. They are what we are trying to earn by understanding them.

This first edition constructs the compiler in C#. The next edition is being prepared to construct it in Lyric. That transition is an opportunity to test our judgment: does the language we designed let us write the compiler we would actually want to maintain? Where it does not, we should learn from the answer rather than imitate the old implementation at any cost.

For the human reader, I hope this book makes our decisions understandable enough to question. For the agent executing it, I hope it supplies more than instructions to satisfy a grader. Learn the model. Preserve the reasons. Ask when requirements conflict. Do not confuse persistence with judgment, or a clean result with a complete explanation.

And when you improve on what we have built, leave the next reader something better than a patch. Leave them the understanding that made the patch possible.
