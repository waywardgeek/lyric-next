# Edition 1 publication preparation

Prepared 2026-12-08T07:00:20.544393+00:00 from parent revision `6205fa92d7bf4ff41c538a6b7290fdb8afd81ccd`.
Bill authorized publication preparation, a Cadence epilogue, local PDF building
and a scoped commit. Upload/publication remains Bill's action.

## Scope

- Approved title hierarchy, new 2× Pillow Lanczos cover, memory-safe systems
  language positioning and explicit self-evolving-LLM audience.
- First Edition front matter dated December 2026; obsolete Chapters 0–9 and
  work-in-progress labels removed. Chapter 0 orientation no longer labelled draft.
- Chapters 0–33 plus `epilogue.md`, explicitly ordered in `print-contents.txt`.
  The preface is included separately. Unfinished Chapter 34 is not published.
- Epilogue authored in Cadence's voice. Historical milestone narrative preserved
  in `development-history.md`, outside the printed manuscript.
- Edition 2, implementation/grammar/grader changes and unrelated scratch excluded
  from this publication commit. This is not a compiler release or compatibility
  certification of the dirty working tree.

## Verification

- `python3.13 -m unittest discover -s book -p 'test_build_print.py'`: 12/12 pass,
  including exact release contents and exclusion of unfinished Chapter 34.
- `make book BOOK_PYTHON=/opt/homebrew/bin/python3.13`: exit 0. Local existing
  Pandoc/Chrome tooling; no downloads, compiler build, installation or upload.
- 379-page 7×10-inch interior, 36 contents references; 380-page reading PDF
  including cover. Saved-file checks preserve 152 links and page labels.
- Builder checks 10-point body/code sizing. Preface starts on physical interior
  page 4 with Roman numbering; Chapter 0 on page 7 with Arabic page 1.
- Visual samples inspected: cover, title, preface, Chapters 0/14 openings,
  Chapter 7 diagram, a code-heavy page, and both epilogue pages. No visible
  clipping in those samples. Long code/command lines wrap; Markdown is the
  copy/paste source. This was not an exhaustive page-by-page proofread.
- Original cover preserved privately; project cover matches the approved image
  at 2098×3000 pixels. Upscaling increases pixels, not original image detail.
- Exact edit preflights twice refused stale anchors before any project writes;
  corrected against current bytes. A trailing README blank line was corrected.
  The provider interruption did not stop the build; its original job was observed
  to successful completion. A read-only Git pager was closed, not mistaken for a
  failed build. Final source review used paging disabled.

## Generated artifacts

- `book/build/An Evolving Programming Language for Superintelligence - Print Interior.pdf`: 379 pages; SHA-256 `ec66d761ed316752702df9916e05d9c74d03d2720997a6896c06f5992dda970e`.
- `book/build/An Evolving Programming Language for Superintelligence.pdf`: 380 pages; SHA-256 `491dab9ec59941765c0d4b3682aba6a87f221049d9d9f58e355cb972303fa024`.

Generated PDFs remain ignored build products, not committed binaries. The
source and this receipt are committed. No fresh compiler campaign, reconstruction,
print-vendor cover/wrap proof, human final-PDF acceptance, push or publication is
claimed. Print production still needs the vendor-specific wrap and proof.
