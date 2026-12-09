#!/usr/bin/env python3
"""Build the short guide using the construction book's renderer and font checks."""
import importlib.util
import os
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
spec = importlib.util.spec_from_file_location("lyric_print", ROOT / "book/build-print.py")
shared = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shared)
import pymupdf


def stack_tables(text):
    """Keep all table cells, but label them vertically for a narrow paperback."""
    lines = text.splitlines()
    result = []
    i = 0
    while i < len(lines):
        if lines[i].startswith('|') and i + 1 < len(lines) and re.match(r'^\|[\s:|\-]+$', lines[i + 1]):
            headers = [s.strip() for s in lines[i].strip('|').split('|')]
            i += 2
            while i < len(lines) and lines[i].startswith('|'):
                cells = [s.strip() for s in lines[i].strip('|').split('|')]
                if len(cells) != len(headers):
                    raise ValueError('Unexpected table shape: ' + lines[i])
                result.extend(['', '::: reference-entry', ''])
                for header, cell in zip(headers, cells):
                    if cell:
                        result.extend([f'**{header}:** {cell}', ''])
                result.extend([':::', ''])
                i += 1
        else:
            result.append(lines[i])
            i += 1
    return '\n'.join(result)


def main():
    output = Path(os.environ.get('INTRODUCING_LYRIC_OUTPUT_DIR', HERE / 'build')).resolve()
    output.mkdir(parents=True, exist_ok=True)
    FRONT_PAGES = 2  # title page + contents page; body numbering starts after these
    source = (ROOT / 'docs/introducing-lyric.md').read_text()
    title, body = source.split('\n', 1)
    subtitle, body = body.strip().split('\n', 1)
    body = stack_tables(body)
    # Manuscript links are relative to docs; generated HTML lives two levels down.
    body = re.sub(r'\]\(\.\./', '](../../', body)
    manuscript = output / 'interior.md'
    manuscript.write_text(body)
    titlefile = output / 'title.html'
    titlefile.write_text('<section class="title"><h1>Introducing Lyric</h1><p>' + subtitle.strip('*') + '</p></section>')
    header = output / 'style.html'
    header.write_text('<style>' + (HERE / 'print.css').read_text() + '</style>')
    html = output / 'introducing-lyric.html'
    pdf = output / 'introducing-lyric-interior.pdf'
    subprocess.run(['pandoc', str(manuscript), '--standalone', '--toc', '--toc-depth=2',
                    '--metadata', 'title=Introducing Lyric', '-V', 'pagetitle=Introducing Lyric',
                    '-V', 'title=', '--include-before-body', str(titlefile),
                    '--include-in-header', str(header), '-o', str(html)], check=True)
    # Resolve the contents against actual PDF destinations, then re-render.
    raw_html = html.read_text()
    toc_match = re.search(r'<nav id="TOC".*?</nav>', raw_html, re.S)
    if not toc_match:
        raise ValueError('Missing table of contents')
    toc = toc_match.group()
    anchors = re.findall(r'<a href="#([^"]+)"[^>]*>', toc)
    numbers = {anchor: '?' for anchor in anchors}
    for attempt in range(4):
        def numbered_link(match):
            anchor, attributes, label = match.groups()
            return (f'<a href="#{anchor}"{attributes}>{label}'
                    f'<span class="toc-page">{numbers[anchor]}</span></a>')
        numbered_toc = re.sub(r'<a href="#([^"]+)"([^>]*)>(.*?)</a>',
                              numbered_link, toc, flags=re.S)
        html.write_text(raw_html[:toc_match.start()] + numbered_toc + raw_html[toc_match.end():])
        shared.render(html, pdf)
        destinations = {}
        with pymupdf.open(pdf) as rendered:
            for page in rendered:
                for link in page.get_links():
                    name = link.get('nameddest')
                    if name in numbers and link.get('page', -1) >= 0:
                        destinations[name] = str(link['page'] + 1 - FRONT_PAGES)
        if set(destinations) != set(numbers):
            raise ValueError('Unresolved contents destinations: ' + str(set(numbers) - set(destinations)))
        if destinations == numbers:
            print(f'  verified {len(numbers)} contents page numbers against PDF destinations')
            break
        numbers = destinations
    else:
        raise ValueError('Contents pagination did not stabilize')
    shared.check_type_size(pdf, expected_body=11, expected_code=9)
    # Stamp page numbers on body pages and re-save.
    with pymupdf.open(pdf) as doc:
        for i in range(FRONT_PAGES, len(doc)):
            page = doc[i]
            # Chrome leaves a transformed graphics state in its page stream.
            # Isolate it so appended text uses normal PDF page coordinates.
            page.wrap_contents()
            page_num = str(i + 1 - FRONT_PAGES)
            tw = pymupdf.TextWriter(page.rect)
            font = pymupdf.Font(fontfile='/System/Library/Fonts/Supplemental/Georgia.ttf')
            text_width = font.text_length(page_num, fontsize=9)
            x = (page.rect.width - text_width) / 2
            y = page.rect.height - 28  # inside the bottom margin
            tw.append((x, y), page_num, font=font, fontsize=9)
            tw.write_text(page)
        doc.save(doc.name, incremental=True, encryption=0)
    with pymupdf.open(pdf) as doc:
        if len(doc) < 24 or len(doc) > 150:
            raise ValueError(f'{len(doc)} pages: outside this layout\'s 24–150 page specification')
        for page in doc:
            if abs(page.rect.width - 360) > 1 or abs(page.rect.height - 576) > 1:
                raise ValueError('Incorrect trim dimensions')
            for word in page.get_text('words'):
                left, right = (45, 333) if page.number % 2 == 0 else (27, 315)
                if word[0] < left - 1 or word[2] > right + 1:
                    raise ValueError(f'Text outside safe horizontal area on page {page.number + 1}: {word[4]}')
        # Verify visible geometry, not merely extractable footer text.
        for i in range(FRONT_PAGES, len(doc)):
            spans = [span for block in doc[i].get_text('dict')['blocks']
                     for line in block.get('lines', []) for span in line['spans']]
            expected = str(i + 1 - FRONT_PAGES)
            matches = [span for span in spans if span['text'] == expected
                       and abs(span['size'] - 9) < .1
                       and abs(span['origin'][1] - 548) < 1
                       and 165 < span['origin'][0] < 185]
            if len(matches) != 1:
                raise ValueError(f'Misplaced or missing printed page number: {expected}')
        print(f'Built {pdf}: {len(doc)} pages, 5 × 8 inches, no bleed')
        # Keep the print interior separate from the covered reading edition.
        with pymupdf.open() as reading:
            cover = reading.new_page(width=360, height=576)
            cover.draw_rect(cover.rect, color=None, fill=(1, 0.97, 0.91))
            cover.insert_image(cover.rect, filename=str(HERE / 'cover.png'), keep_proportion=True)
            reading.insert_pdf(doc)
            reading_path = output / 'introducing-lyric.pdf'
            reading.save(reading_path)
            print(f'Built {reading_path}: {len(reading)} pages including front cover')


if __name__ == '__main__':
    main()
