"""Hermetic tests; no network and no paid AI calls."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from geo_all001_probe import HeadParser, safe_url, classify, summarize, AllowlistedRedirects
import urllib.error


class Tests(unittest.TestCase):
    def test_allowed_public_url(self):
        self.assertEqual(safe_url("audio.plus", "/offer.html"), "https://audio.plus/offer.html")

    def test_reject_other_hosts_and_private_paths(self):
        for host, path in [("localhost", "/"), ("audio.plus", "/tools/media/client/file.mp3"), ("audio.plus", "/manager/orders"), ("audio.plus", "/?q=token"), ("audio.plus", "//bad-host")]:
            with self.subTest(host=host, path=path), self.assertRaises(ValueError):
                safe_url(host, path)

    def test_html_metadata(self):
        p = HeadParser()
        p.feed('<title>Voice</title><link rel="canonical" href="https://audio.plus/"><h1>Hi</h1><script type="application/ld+json">{}</script>')
        self.assertEqual((p.title, p.canonical, p.h1_count, p.jsonld_blocks), ("Voice", "https://audio.plus/", 1, 1))

    def test_noindex_is_failure(self):
        self.assertEqual(classify(200, "html", b'<title>Voice</title><meta name="robots" content="noindex,follow">')[0], "FAIL")

    def test_xml_validation(self):
        self.assertEqual(classify(200, "xml", b'<urlset>')[1], "INVALID_XML")
        self.assertEqual(classify(200, "xml", b'<urlset/>')[0], "PASS")

    def test_http_failure(self):
        self.assertEqual(classify(404, "text", b"")[0], "FAIL")

    def test_summary_never_masks_required_blocker(self):
        self.assertEqual(summarize([{"required": True, "status": "BLOCKED_NETWORK"}]), "BLOCKED_NETWORK")
        self.assertEqual(summarize([{"required": True, "status": "PASS"}, {"required": False, "status": "FAIL"}]), "PARTIAL")

    def test_redirect_to_other_host_denied(self):
        h = AllowlistedRedirects()
        class R:
            full_url = "https://audio.plus/"
            def get_method(self): return "GET"
            def has_header(self, _): return False
            def get_header(self, *_): return None
            headers = {}
            origin_req_host = "audio.plus"
            unverifiable = False
        with self.assertRaises(urllib.error.URLError):
            h.redirect_request(R(), None, 302, "Found", {}, "https://example.com/")


if __name__ == "__main__":
    unittest.main()
