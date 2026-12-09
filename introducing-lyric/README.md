# Introducing Lyric — paperback build

Run `make introducing-lyric` from the repository root.

The single manuscript is `../docs/introducing-lyric.md`. This directory owns its
print layout and builder; do not maintain a second manuscript here.

Outputs:
- `build/introducing-lyric.pdf`: reading copy with `cover.png` as its first page.
- `build/introducing-lyric-interior.pdf`: print interior without the cover.
- `build/introducing-lyric.html`: interior HTML preview.

The front cover is 1984 × 3172 pixels (about 397 DPI at 5 × 8 inches),
upscaled 2× with Lanczos resampling from the preserved `cover-original.png`
(992 × 1586 pixels). Upscaling smooths sampling but does not restore missing
original detail. It is embedded proportionally without cropping.
These files are not a claim of KDP acceptance. A paperback wraparound cover
(back, spine, front, and bleed) remains a separate publishing artifact.

The builder reuses `book/build-print.py`'s Chrome renderer and PDF font-size
verification. Prerequisites match that builder: Pandoc, Python with PyMuPDF,
Google Chrome, Georgia and Menlo fonts. No dependencies are installed by the target.
Existing BOOK_PLAYWRIGHT_MODULE / BOOK_NODE rendering overrides also work.

Layout: 5 × 8 inches, black text, no bleed, 11pt body / 9pt code. Tables become
labeled vertical entries for comfortable narrow-page reading. All cell content
is retained. Code wraps rather than shrinking the entire page.
The builder checks trim, page count (24–150), font size, and horizontal text bounds.
At this page count the mirrored side margins exceed KDP's .375-inch minimum gutter
and .25-inch outside minimum. Inspect KDP's previewer before publication.

KDP guidance: https://kdp.amazon.com/en_US/help/topic/G201834180
A cover should be sized separately once the interior page count and paper choice
are final. This build does not modify the construction book or publish anything.

## EPUB

`make introducing-lyric` builds both PDF and EPUB. For EPUB alone, run
`make introducing-lyric-epub`. Output: `build/introducing-lyric.epub`.
The reflowable ebook embeds the cover and provides linked contents rather than
fixed page numbers. It follows the construction book’s Pandoc EPUB approach and reuses its CSS and
publication-link filter, with guide-specific XHTML and code-preservation checks. Repository links point to GitHub. The builder also
checks packaged navigation targets and the EPUB cover designation before saving.
These structural checks are not a substitute for testing in ebook readers.

## Mirrored paperback margins

Inside .625 inch; outside .375 inch; top .55 inch; bottom .6 inch.
Odd physical interior pages have the larger margin on the left; even pages
have it on the right. This preserves the four-inch text width. KDP's minimums
for 24–150 page no-bleed interiors are .375 inch inside and .25 inch outside:
https://kdp.amazon.com/en_US/help/topic/GVBQ3CMEQW3W2VL6#margins
The builder checks text bounds against the alternating margins.
Use the interior PDF for printing: the reading copy's added front cover shifts
file-page parity and is not a duplex print master.
