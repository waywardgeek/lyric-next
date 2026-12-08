# Lyric

## An Evolving Programming Language for Superintelligence

*An Agentic Construction Codebook*

Book 7 in *The Singularity as It Happened*

**Lyric is a memory-safe systems programming language designed to make safe, high-performance software easier to write. This book is a construction manual for self-evolving LLMs: it teaches them to build the compiler, improve the language, and preserve what they learn for the next iteration.** Like Rust, Lyric takes memory safety seriously without relying on a tracing garbage collector. Its approach is different: explicit object relationships, compiler-managed lifetime checks, and data layouts designed for efficient execution.

**Our ambition is straightforward: Rust’s safety, a simpler programming experience, and better performance—with the language, the coding agent, and the model evolving together.**

[Chapter 14](chapter-14.md) explains the precise single-threaded safety boundary, including the responsibilities of unsafe and foreign code.

## First Edition

This edition teaches the construction of a Lyric compiler written in C# and targeting C. It contains Chapters 0–33, from source decoding and syntax through memory safety, generic relationships, HashIndex and Dict, and create-only symbols, followed by an epilogue from Cadence.

Edition 2 is being prepared to teach a compiler written in Lyric. It is separate work, not a prerequisite for reading or using this edition. The later relationship-keyword crossover draft is not part of this publication.

## Contents

- [Preface](preface.md)
- [Chapter 0 — The Compiler We Will Build](chapter-00.md)
- [Chapter 1 — Read the Source Faithfully](chapter-01.md)
- [Chapter 2 — Recognize Tokens Without Parser Feedback](chapter-02.md)
- [Chapter 3 — Parse the Language](chapter-03.md)
- [Chapter 4 — Give the Program Meaning](chapter-04.md)
- [Chapter 5 — Run the Program](chapter-05.md)
- [Chapter 6 — Expressions and Control Flow](chapter-06.md)
- [Chapter 7 — Arrays, Ownership, and Stable References](chapter-07.md)
- [Chapter 8 — Classes, Lifetimes, and Two Storage Layouts](chapter-08.md)
- [Chapter 9 — Make Execution Explicit](chapter-09.md)
- [Chapter 10 — Composite Types and Canonical Type Identity](chapter-10.md)
- [Chapter 11 — Generic Functions and Compile-Time Type Selection](chapter-11.md)
- [Chapter 12 — Multi-Class Generics and Explicit Links](chapter-12.md)
- [Chapter 13 — Maintained Relationships and Generated Teardown](chapter-13.md)
- [Chapter 14 — Closing the Single-Threaded Safety Boundary](chapter-14.md)
- [Chapter 15 — Tagged values and patterns](chapter-15.md)
- [Chapter 16 — Loops without an iterator object](chapter-16.md)
- [Chapter 17 — Modules and Packages](chapter-17.md)
- [Chapter 18: Globals, Default Values, and Explicit Program Lifetime](chapter-18.md)
- [Chapter 19: Ordinary Errors and Fallible Functions](chapter-19.md)
- [Chapter 20 — A synchronous C boundary and practical byte I/O](chapter-20.md)
- [Chapter 21 — Real floating-point values](chapter-21.md)
- [Chapter 22 — Typed byte-string formatting](chapter-22.md)
- [Chapter 23 — Immutable Static Data and Floating-Point Bits](chapter-23.md)
- [Chapter 24: Explicit Copies and Default Borrowing](chapter-24.md)
- [Chapter 25 — Transferring Local Ownership](chapter-25.md)
- [Chapter 26 — Making the Semantic Checker Navigable](chapter-26.md)
- [Chapter 27 — Optimization, execution contracts, and exact numerical primitives](chapter-27.md)
- [Chapter 28 — Standard-Library Floating-Point Formatting](chapter-28.md)
- [Chapter 29 — Generic Classes and Structs](chapter-29.md)
- [Chapter 30 — Structural Relationship Library](chapter-30.md)
- [Chapter 31 — Static capabilities](chapter-31.md)
- [Chapter 32 — Hashing Relationships and a Real Dictionary](chapter-32.md)
- [Chapter 33 — Permanent names without counted handles](chapter-33.md)
- [Epilogue — What we carry forward](epilogue.md)

## Construction and evidence

The chapters explain the design, exercises and verification boundaries. Historical implementation checks are evidence for their recorded versions, not a claim that every later change has undergone a fresh whole-book reconstruction. The precise safety contract is taught in Chapter 14.

The [development history](development-history.md) preserves the earlier milestone narrative, including pending reviews and experiments. It is historical authoring material, not the release contents or a set of additional reader instructions.

## Build the PDF locally

From the repository root:

```sh
make book
make book-print-test
```

The PDF is written to `book/build/An Evolving Programming Language for Superintelligence.pdf`. `make book-pdf` is an
alias for the same build. Each build assembles the Preface and ordered files in `print-contents.txt` afresh and copies their SVG figures; no stale assembled manuscript is
used. `book/build/` contains disposable local publication output, not source.

The local pipeline is adapted from Ensemble's book scripts. It requires existing
Pandoc, Google Chrome (the macOS application), Poppler (`pdftotext` and `pdfinfo`),
and Python with PyMuPDF. `BOOK_PYTHON` defaults to `python3.13`, the installed Python
with PyMuPDF on the development machine; override it for another environment:

```sh
make book BOOK_PYTHON=/path/to/python
```

For this development machine, ignored `.book-tools.mk` selects the existing Node
and Playwright paths because direct Chrome CLI teardown fails. Other machines
can supply the environment overrides below or their own `.book-tools.mk`.

No packages are installed. Chrome runs headlessly with a temporary private profile,
not the reader's browser session. An optional controlled renderer uses an existing
Playwright installation, with no downloads:

```sh
BOOK_NODE=/path/to/node BOOK_PLAYWRIGHT_MODULE=/path/to/playwright make book
```

The 7×10-inch PDF retains ten-point body and code text. Title, dedication and
contents are unnumbered; the Preface starts at Roman i; Chapter 0 starts Arabic
page 1 on a right-hand physical page. The builder measures pagination before
stamping contents references and footers, then verifies the saved PDF labels,
links, footer clearance and text sizes. Diagram colors are preserved. The reading PDF prepends `book/cover.png`, while
the separate print-interior PDF starts with the title page. Cover insertion
preserves and checks the interior's page labels and navigation links.

The cover master is a 2× Lanczos enlargement of the approved generated artwork:
2098×3000 pixels, approximately 300 PPI at 7×10 inches. Upscaling preserves the
composition but does not create original detail. This is front-cover art, not a
KDP hardcover wrap; final spine, hinge and wrap dimensions require the KDP template
for the selected paper and final page count.

`make diagrams DOTNET=/path/to/dotnet` regenerates the source-checked diagrams
separately when Common declarations change. Building a PDF does not compile the
Lyric compiler, certify its behavior, publish the book, or commit generated files.

### Kindle / reflowable EPUB

`make book` now builds both PDF and EPUB. For the Kindle edition alone, run:

```sh
make book-epub
python3.13 book/test_epub.py
```

The output is `book/build/An Evolving Programming Language for Superintelligence.epub`.
It uses the same explicit release contents as print, including the epilogue and
excluding unfinished Chapter 34. Pandoc and `rsvg-convert` must already be installed;
the EPUB-only build needs neither Chrome nor a compiler build. The approved cover,
rasterized diagrams, navigation, and reflowable code styling are embedded. Inspect
it in Kindle Previewer before publication: package checks do not certify Amazon
conversion, font-size choices, or small-screen legibility.
