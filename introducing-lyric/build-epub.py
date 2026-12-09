#!/usr/bin/env python3
"""Build the reflowable guide with the construction book's Pandoc EPUB approach."""
import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile
import posixpath
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    guide = load('guide_print', HERE / 'build-print.py')
    output = Path(os.environ.get('INTRODUCING_LYRIC_OUTPUT_DIR', HERE / 'build')).resolve()
    output.mkdir(parents=True, exist_ok=True)
    destination = output / 'introducing-lyric.epub'
    with tempfile.TemporaryDirectory(prefix='introducing-lyric-epub-') as temporary:
        work = Path(temporary)
        source = (ROOT / 'docs/introducing-lyric.md').read_text()
        _, rest = source.split('\n', 1)
        _, body = rest.strip().split('\n', 1)
        manuscript = work / 'manuscript.md'
        manuscript.write_text('# Introducing Lyric\n\n' + guide.stack_tables(body))
        candidate = work / 'introducing-lyric.epub'
        subprocess.run([
            'pandoc', str(manuscript), '-o', str(candidate), '--to=epub3',
            '--standalone', '--toc', '--toc-depth=2', '--split-level=2',
            '--metadata', 'title=Introducing Lyric',
            '--metadata', 'subtitle=A language that evolves with the AI that writes it',
            '--metadata', 'author=Bill Cox', '--metadata', 'lang=en',
            '--metadata', 'publication-directory=docs',
            '--epub-cover-image', str(HERE / 'cover.png'),
            '--css', str(ROOT / 'book/epub.css'), '--css', str(HERE / 'epub.css'),
            '--lua-filter', str(ROOT / 'scripts/publication-links.lua'),
        ], check=True, cwd=ROOT)
        # Check packaged navigation targets rather than just the presence of a TOC.
        with zipfile.ZipFile(candidate) as archive:
            names = set(archive.namelist())
            if archive.read('mimetype') != b'application/epub+zip':
                raise ValueError('Not an EPUB archive')
            pages = [ET.fromstring(archive.read(n)) for n in names if n.endswith('.xhtml')]
            code_count = sum(1 for page in pages for node in page.iter() if node.tag.endswith('}pre'))
            expected_code = sum(1 for line in body.splitlines() if line.startswith('```') and line != '```')
            if code_count != expected_code:
                raise ValueError(f'Code block count mismatch: {code_count} != {expected_code}')
            if not any(n.attrib.get('id') == 'introducing-lyric' for page in pages for n in page.iter()):
                raise ValueError('Missing manuscript title anchor')
            if not any(archive.read(n) == (HERE / 'cover.png').read_bytes() for n in names if n.endswith('.png')):
                raise ValueError('Cover image bytes not preserved')
            navigation = next(n for n in names if n.endswith('/nav.xhtml'))
            tree = ET.fromstring(archive.read(navigation))
            count = 0
            for node in tree.iter():
                href = node.attrib.get('href')
                if not href or ':' in href:
                    continue
                path, _, fragment = href.partition('#')
                target = posixpath.normpath(posixpath.join(posixpath.dirname(navigation), unquote(path))) if path else navigation
                if target not in names:
                    raise ValueError('Missing navigation target: ' + href)
                if fragment:
                    ids = {n.attrib.get('id') for n in ET.fromstring(archive.read(target)).iter()}
                    if unquote(fragment) not in ids:
                        raise ValueError('Missing navigation anchor: ' + href)
                count += 1
            packages = [n for n in names if n.endswith('.opf')]
            if not any('cover-image' in archive.read(n).decode() for n in packages):
                raise ValueError('Missing EPUB cover designation')
            print(f'Validated {count} packaged navigation links and cover designation')
        destination.write_bytes(candidate.read_bytes())
    print(f'Built {destination}')


if __name__ == '__main__':
    main()
