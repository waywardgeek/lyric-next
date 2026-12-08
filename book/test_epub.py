"""Publication checks against the real EPUB, not compiler behavior tests.

Run after make book-epub. Deliberate corruption proves missing chapters fail.
"""
import importlib.util
from pathlib import Path
import posixpath
import unittest
from urllib.parse import unquote, urlsplit
import zipfile
import xml.etree.ElementTree as ET

BOOK = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('ebook', BOOK / 'build-epub.py')
ebook = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ebook)


class EpubTests(unittest.TestCase):
    def test_release_selection(self):
        names = [p.name for p in ebook.sources()]
        self.assertEqual(len(names), 36)
        self.assertEqual(names[-2:], ['chapter-33.md', 'epilogue.md'])
        self.assertNotIn('chapter-34.md', names)

    def test_archive(self):
        path = ebook.OUTPUT / ebook.NAME
        ebook.validate(path, ebook.sources())
        with zipfile.ZipFile(path) as archive:
            names = set(archive.namelist())
            pages = {n: ET.fromstring(archive.read(n)) for n in names if n.endswith('.xhtml')}
            ids = {n: {e.get('id') for e in tree.iter() if e.get('id')} for n, tree in pages.items()}
            images = 0
            for name, tree in pages.items():
                for element in tree.iter():
                    tag = element.tag.rsplit('}', 1)[-1]
                    target = element.get('src') if tag == 'img' else element.get('href') if tag == 'a' else None
                    if not target:
                        continue
                    url = urlsplit(target)
                    if url.scheme or url.netloc:
                        continue
                    destination = posixpath.normpath(posixpath.join(posixpath.dirname(name), unquote(url.path))) if url.path else name
                    self.assertIn(destination, names, (name, target))
                    if url.fragment and destination in ids:
                        self.assertIn(unquote(url.fragment), ids[destination], (name, target))
                    images += tag == 'img'
            self.assertGreater(images, 30)
            css = '\n'.join(archive.read(n).decode() for n in names if n.endswith('.css'))
            self.assertIn('pre > code.sourceCode', css)
            self.assertIn('max-width', css)
        with self.assertRaisesRegex(ValueError, 'Missing chapter'):
            ebook.validate(path, [Path('absent-chapter.md')])


if __name__ == '__main__':
    unittest.main()
