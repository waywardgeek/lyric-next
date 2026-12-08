#!/usr/bin/env python3
"""Build the released manuscript as a reflowable EPUB, without the print renderer.

The print manifest is also the ebook's authority. Temporary assembly and raster
figures remain private until Pandoc and archive validation succeed; an old ebook
is not replaced by a failed build. No compiler build or network access is needed.
"""
import os
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile
import xml.etree.ElementTree as ET

BOOK = Path(__file__).resolve().parent
OUTPUT = Path(os.environ.get('BOOK_OUTPUT_DIR', str(BOOK / 'build'))).resolve()
NAME = 'An Evolving Programming Language for Superintelligence.epub'


def sources():
    """Resolve explicit release files; never discover draft chapters by glob."""
    names = [line.strip() for line in (BOOK / 'print-contents.txt').read_text().splitlines()
             if line.strip() and not line.lstrip().startswith('#')]
    if not names or names[0] != 'chapter-00.md' or len(names) != len(set(names)):
        raise ValueError('Invalid or duplicate release contents')
    paths = [BOOK / 'preface.md']
    for name in names:
        if Path(name).name != name or not name.endswith('.md'):
            raise ValueError(f'Invalid manuscript path: {name}')
        path = BOOK / name
        if not path.is_file():
            raise ValueError(f'Missing manuscript source: {name}')
        paths.append(path)
    return paths


def assemble(paths):
    """Assign stable chapter anchors before Pandoc generates split EPUB pages."""
    parts = []
    for path in paths:
        text = path.read_text()
        text, count = re.subn(r'^# (.+)$', lambda m: '# ' + m[1] + ' {#' + path.stem + '}',
                              text, count=1, flags=re.M)
        if count != 1:
            raise ValueError(f'Missing chapter title: {path}')
        # Pandoc resolves these document anchors to the appropriate split page.
        for target in paths:
            text = re.sub(r'\((?:\./)?' + re.escape(target.name) + r'(?:#([^)]*))?\)',
                          lambda m: '(#' + target.stem + ('--' + re.sub(r'^[0-9.-]+', '', m[1]) if m[1] else '') + ')', text)
        parts.append(text.rstrip())
    return '\n\n'.join(parts) + '\n'


def validate(path, expected):
    """Check actual packaged content, not just a successful Pandoc exit."""
    with zipfile.ZipFile(path) as archive:
        if archive.read('mimetype') != b'application/epub+zip':
            raise ValueError('Not an EPUB archive')
        pages = [name for name in archive.namelist() if name.endswith('.xhtml')]
        text = '\n'.join(archive.read(name).decode() for name in pages)
        for source in expected:
            if f'id="{source.stem}"' not in text:
                raise ValueError(f'Missing chapter: {source.name}')
        for name in pages:
            ET.fromstring(archive.read(name))
        if not any('nav' in name for name in pages):
            raise ValueError('Missing EPUB navigation')
        if '<pre' not in text or '<img' not in text:
            raise ValueError('Code or images missing from EPUB')
        if 'image/svg+xml' in archive.read(next(n for n in archive.namelist() if n.endswith('.opf'))).decode():
            raise ValueError('Unconverted SVG in Kindle edition')
    print(f'Validated {len(expected)} manuscript entries and {len(pages)} XHTML documents')


def main():
    paths = sources()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='lyric-epub-', dir=OUTPUT) as directory:
        work = Path(directory)
        text = assemble(paths)
        # Convert only figures actually referenced by the released manuscript.
        figures = sorted(set(re.findall(r'figures/[^\s)"<>]+\.svg', text)))
        for figure in figures:
            target = work / Path(figure).with_suffix('.png')
            target.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(['rsvg-convert', '--width', '2400', '--output', str(target),
                            str(BOOK / figure)], check=True)
            text = text.replace(figure, str(Path(figure).with_suffix('.png')))
        manuscript = work / 'manuscript.md'
        manuscript.write_text(text)
        css = work / 'epub.css'
        base_css = subprocess.check_output(['pandoc', '--print-default-data-file=epub.css'], text=True)
        css.write_text(base_css + '\n' + (BOOK / 'epub.css').read_text())
        result = work / NAME
        subprocess.run([
            'pandoc', str(manuscript), '--from=markdown+fenced_code_blocks', '--to=epub3',
            '--standalone', '--toc', '--toc-depth=1', '--split-level=1',
            '--epub-title-page=true', '--epub-cover-image=' + str(BOOK / 'cover.png'),
            '--css=' + str(css),
            '--resource-path=' + str(work) + os.pathsep + str(BOOK),
            '--lua-filter=' + str(BOOK.parent / 'scripts/epub-sections.lua'),
            '--lua-filter=' + str(BOOK.parent / 'scripts/publication-links.lua'),
            '--metadata=title:Lyric',
            '--metadata=subtitle:An Evolving Programming Language for Superintelligence',
            '--metadata=author:Bill Cox', '--metadata=lang:en-US',
            '--metadata=publication-revision:edition-1',
            '--metadata=description:An Agentic Construction Codebook. Book 7 in The Singularity as It Happened.',
            '--output', str(result)], check=True)
        validate(result, paths)
        result.replace(OUTPUT / NAME)
    print(OUTPUT / NAME)


if __name__ == '__main__':
    main()
