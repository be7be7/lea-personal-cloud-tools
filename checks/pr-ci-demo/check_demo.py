"""Self-contained smoke-check demo using synthetic temporary pages (stdlib only)."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import sys
import tempfile
import unittest


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.lang = ''
        self.viewport = False
        self.in_title = False
        self.title = ''
        self.headings = 0
        self.links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'html':
            self.lang = (attrs.get('lang') or '').strip()
        if tag == 'meta' and (attrs.get('name') or '').lower() == 'viewport':
            self.viewport = bool((attrs.get('content') or '').strip())
        if tag == 'title':
            self.in_title = True
        if tag == 'h1':
            self.headings += 1
        if tag == 'a' and attrs.get('href'):
            self.links.append(attrs['href'])

    def handle_endtag(self, tag):
        if tag == 'title':
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data


def check_site(root):
    root = Path(root).resolve()
    errors = []
    for name in ('index.html', 'privacy.html'):
        path = root / name
        if not path.is_file():
            errors.append(f'{name}: missing page')
            continue
        page = Page()
        page.feed(path.read_text(encoding='utf-8-sig'))
        for valid, message in ((page.lang, 'missing document language'),
                               (page.viewport, 'missing viewport'),
                               (page.title.strip(), 'missing page title'),
                               (page.headings == 1, 'expected one h1')):
            if not valid:
                errors.append(f'{name}: {message}')
        for href in page.links:
            link = urlsplit(href)
            if link.scheme or link.netloc or not link.path:
                continue  # External links are not fetched by this offline check.
            target = (path.parent / unquote(link.path)).resolve()
            if not target.is_relative_to(root) or not target.is_file():
                errors.append(f'{name}: broken local link: {href}')
    return errors


class CheckSiteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.html = '<html lang="en"><head><title>Page</title><meta name="viewport" content="width=device-width"></head><body><h1>Page</h1>{}</body></html>'
        for name in ('index.html', 'privacy.html'):
            (self.root / name).write_text(self.html.format(''), encoding='utf-8')

    def test_valid_pages(self):
        self.assertEqual(check_site(self.root), [])

    def test_missing_page(self):
        (self.root / 'privacy.html').unlink()
        self.assertIn('privacy.html: missing page', check_site(self.root))

    def test_blank_title(self):
        (self.root / 'index.html').write_text(self.html.format('').replace('>Page</title>', '> </title>'), encoding='utf-8')
        self.assertIn('index.html: missing page title', check_site(self.root))

    def test_broken_local_link(self):
        (self.root / 'index.html').write_text(self.html.format('<a href="missing.html">Missing</a>'), encoding='utf-8')
        self.assertTrue(any('broken local link' in error for error in check_site(self.root)))

    def test_external_link_is_not_fetched(self):
        (self.root / 'index.html').write_text(self.html.format('<a href="https://example.invalid/">External</a>'), encoding='utf-8')
        self.assertEqual(check_site(self.root), [])


if __name__ == '__main__':
    unittest.main(verbosity=2)
