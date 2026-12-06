import json
from pathlib import Path
import tempfile
import unittest

from tools.check_geo_publication import BASE, verify


class PublicationGuard(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.url = BASE + "geo/"
        self.map([self.url])
        self.write("geo/knowledge/case-studies.json", json.dumps({"cases": [{"id": "CS-QA"}]}))
        self.write("geo/knowledge/case-studies/index.html", '<main id="cs-qa"></main>')
        self.page('<a href="knowledge/case-studies/#cs-qa">See case</a>')

    def write(self, name, body):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")

    def map(self, urls):
        entries = "".join(f"<url><loc>{url}</loc></url>" for url in urls)
        self.write("geo/sitemap.xml", f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{entries}</urlset>')

    def page(self, body, canonical=None):
        self.write("geo/index.html", f'<link rel="canonical" href="{canonical or self.url}">{body}')

    def errors(self):
        return "\n".join(verify(self.root)[0])

    def test_valid(self):
        self.assertEqual(self.errors(), "")

    def test_missing_link(self):
        self.page('<a href="old-offer/">Old offer</a>')
        self.assertIn("missing internal target", self.errors())

    def test_missing_fragment(self):
        self.page('<a href="knowledge/case-studies/#not-here">Wrong fragment</a>')
        self.assertIn("missing anchor", self.errors())

    def test_wrong_canonical(self):
        self.page("", canonical=self.url + "elsewhere/")
        self.assertIn("canonical does not match sitemap", self.errors())

    def test_noindex(self):
        self.page('<meta name="robots" content="index, noindex">')
        self.assertIn("noindex conflicts with sitemap", self.errors())

    def test_case_drift(self):
        self.write("geo/knowledge/case-studies.json", json.dumps({"cases": [{"id": "CS-NEW"}]}))
        self.assertIn("HTML and JSON disagree", self.errors())

    def test_jsonld(self):
        self.page('<script type="application/ld+json">{bad}</script>')
        self.assertIn("invalid JSON-LD", self.errors())

    def test_duplicate_sitemap(self):
        self.map([self.url, self.url])
        self.assertIn("duplicate URLs", self.errors())

    def test_external_link_ignored(self):
        self.page('<a href="https://invalid.example/path">External</a>')
        self.assertEqual(self.errors(), "")
