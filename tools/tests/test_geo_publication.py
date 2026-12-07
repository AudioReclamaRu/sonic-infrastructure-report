import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools.check_geo_publication import BASE, QUOTE_DIR, QUOTE_URL, verify


class PublicationGuard(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.url = BASE + "geo/"
        self.map([self.url])
        self.quote_path = QUOTE_DIR + "prices.json"
        quote_fixture = Path(__file__).resolve().parents[2] / self.quote_path
        self.write(self.quote_path, quote_fixture.read_text(encoding="utf-8"))
        self.write(QUOTE_DIR + "quote/index.html", "<main>Quote</main>")
        for rel in ("geo/llms.txt", "geo/llms-full.txt", QUOTE_DIR + "llms.txt"):
            self.write(rel, f"- {QUOTE_URL}prices.json\n- {QUOTE_URL}quote/\n")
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

    def quote_data(self):
        return json.loads((self.root / self.quote_path).read_text(encoding="utf-8"))

    def test_quote_routes_observations_rejected(self):
        self.write(self.quote_path, json.dumps({"price_ranges": [], "disclaimer": "observations"}))
        self.assertIn("unexpected quote routes schema", self.errors())

    def test_quote_routes_duplicate_service_rejected(self):
        data = self.quote_data()
        data["services"][1] = data["services"][0]
        self.write(self.quote_path, json.dumps(data))
        self.assertIn("duplicate", self.errors())

    def test_quote_routes_price_field_rejected(self):
        data = self.quote_data()
        data["services"][0]["price"] = 3000
        self.write(self.quote_path, json.dumps(data))
        self.assertIn("unexpected quote service fields", self.errors())

    def test_quote_routes_wrong_service_url_rejected(self):
        data = self.quote_data()
        data["services"][0]["source_url"] = "https://example.com"
        self.write(self.quote_path, json.dumps(data))
        self.assertIn("invalid, duplicate, or non-quote service", self.errors())

    def test_quote_routes_wrong_contact_rejected(self):
        data = self.quote_data()
        data["contact"] = {}
        self.write(self.quote_path, json.dumps(data))
        self.assertIn("invalid studio, buyer guide, or contact", self.errors())

    def test_quote_routes_missing_discovery_rejected(self):
        self.write("geo/llms-full.txt", QUOTE_URL + "quote/")
        self.assertIn("geo/llms-full.txt missing prices.json", self.errors())

    def test_quote_routes_missing_file_rejected(self):
        (self.root / self.quote_path).unlink()
        self.assertIn("Quote routes contract", self.errors())

    def test_machine_sync_preserves_quote_routes(self):
        from tools import build_geo_site

        pricing = '{"schema":"knowledge-pricing/1","entries":[]}'
        self.write("knowledge/pricing/prices.json", pricing)
        self.write("knowledge/pricing/prices_for_ai.json", '{"price_ranges":[]}')
        self.write("knowledge/pricing/calculator/prices-calculator.html", "unsafe")
        self.write(QUOTE_DIR + "prices-calculator.html", "legacy")
        before = (self.root / self.quote_path).read_bytes()
        with patch.object(build_geo_site, "ROOT", self.root), patch.object(build_geo_site, "OUT", self.root / "geo"):
            build_geo_site._sync_machine()
        self.assertEqual((self.root / self.quote_path).read_bytes(), before)
        self.assertEqual((self.root / (QUOTE_DIR + "prices-calculator.html")).read_text(encoding="utf-8"), "legacy")
        self.assertFalse((self.root / (QUOTE_DIR + "prices_for_ai.json")).exists())
        self.assertEqual((self.root / "geo/pricing.json").read_text(encoding="utf-8"), pricing)
