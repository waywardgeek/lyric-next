# Edition 1 EPUB preparation

Adapted the local Ensemble EPUB approach without modifying Ensemble: Pandoc
EPUB3, retained default CSS plus Kindle code spacing, explicit release contents,
embedded cover and rasterized SVG figures. The Lyric implementation uses the
print release manifest, chapter-qualified section anchors, and the edition-1 tag
for external source links. Legacy numbered fragment links are normalized to
Pandoc heading identifiers. No print PDFs or compiler sources were rebuilt.

`make book-epub` passed. `python3.13 book/test_epub.py` passed two tests,
including every packaged local link and image, all 36 manuscript entries,
exclusion of Chapter 34, and deliberate missing-chapter detection.
`make book-print-test` passed all 16 tests. Earlier probes used an unavailable
pytest module and a wrong remembered print-test filename; neither was a test pass.
Initial EPUB checks exposed stale subsection links, fixed by chapter-qualified
anchors, and an incorrect test CSS selector, corrected to the actual stylesheet.

Artifact: `book/build/An Evolving Programming Language for Superintelligence.epub`

SHA256: `203ef9dcead11946fe86b8304e9e5d705626af933dadb0082e2447860cc5bd71`

Kindle Previewer/Amazon conversion and device rendering are not yet inspected.
Archive and print regression checks are not proof of ebook screen legibility.
No downloads, installations, publication, commit, or tag movement performed.
