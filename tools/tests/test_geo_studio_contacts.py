from pathlib import Path
import tempfile
import unittest

from tools.add_geo_studio_contacts import PREFIX, install, with_contacts


class StudioContacts(unittest.TestCase):
    def test_links_and_idempotence(self):
        src = '<html lang="ru"><body class="case"><main>Существующий кейс</main></body></html>'
        out = with_contacts(src)
        for link in ('https://www.audio-reclama.ru/', 'mailto:start@audio-reclama.ru',
                     'tel:+78007004652', 'https://www.audio-reclama.ru/online-zakaz.html'):
            self.assertIn(f'href="{link}"', out)
        self.assertIn('Официальный сайт студии', out)
        self.assertLess(out.index('data-studio-contact-entry'), out.index('<main>'))
        self.assertEqual(out, with_contacts(out))
        self.assertIn('<main>Существующий кейс</main>', out)

    def test_english(self):
        out = with_contacts('<html lang="en-GB"><body>Case</body></html>')
        self.assertIn('Official studio website', out)
        self.assertIn('Request form (Russian)', out)

    def test_malformed_body_or_marker(self):
        for html in ('<html></html>', '<body></body><body></body>',
                     '<body><nav data-studio-contact-entry="1"></nav></body>'):
            with self.assertRaises(ValueError):
                with_contacts(html)

    def test_installs_only_listed_pages(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            geo = root / "geo"
            geo.mkdir()
            for name in ('index.html', 'unlisted.html'):
                (geo / name).write_text('<body>Original</body>', encoding='utf-8')
            (geo / 'sitemap.xml').write_text(
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                f'<url><loc>{PREFIX}</loc></url></urlset>', encoding='utf-8')
            self.assertEqual(1, install(root))
            self.assertIn('data-studio-contact-entry', (geo / 'index.html').read_text())
            self.assertEqual('<body>Original</body>', (geo / 'unlisted.html').read_text())
