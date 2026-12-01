import io
import unittest
from urllib.error import URLError
from tools.public_surface_probe import analyze, allowed, observe, STUDIO, PAGES


class Response(io.BytesIO):
    def __init__(self, status, body=b"", headers=None):
        super().__init__(body)
        self.code = status
        self.headers = headers or {}


class Opener:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.calls = []

    def open(self, request, timeout):
        self.calls.append(request.full_url)
        response = next(self.responses)
        if isinstance(response, Exception):
            raise response
        return response


class PublicSurfaceTest(unittest.TestCase):
    def run_probe(self, *responses):
        o = Opener(responses)
        return observe(("test", STUDIO + "/faq.html", "html"), opener=o), o

    def test_http_success_reports_markers_not_index_status(self):
        r, _ = self.run_probe(Response(200, b'<title>x</title><link rel="canonical" href="/faq.html">'))
        self.assertEqual(r["http_status"], 200)
        self.assertEqual(r["markers"]["canonical_hrefs"], ["/faq.html"])
        self.assertEqual(r["body_status"], "COMPLETE_READ")
        self.assertNotIn("indexable", r)

    def test_dns_unknown_is_not_404(self):
        r, _ = self.run_probe(URLError("DNS"))
        self.assertIsNone(r["http_status"])
        self.assertEqual(r["transport"], "NO_HTTP_RESPONSE")

    def test_http_errors_distinct(self):
        for status in (403, 404, 429, 503):
            with self.subTest(status=status):
                r, _ = self.run_probe(Response(status))
                self.assertEqual(r["http_status"], status)
                self.assertEqual(r["markers"], {})

    def test_same_host_redirect(self):
        r, o = self.run_probe(Response(301, headers={"Location": "/faq2.html"}), Response(200))
        self.assertEqual(r["final_requested_url"], STUDIO + "/faq2.html")
        self.assertEqual(len(o.calls), 2)

    def test_no_external_redirect_or_query(self):
        for location in ("https://example.invalid/", "/private?token=x", "http://example.invalid/"):
            with self.subTest(location=location):
                r, o = self.run_probe(Response(302, headers={"Location": location}))
                self.assertEqual(len(o.calls), 1)
                self.assertEqual(r["transport"], "REDIRECT_NOT_FOLLOWED")

    def test_pages_scope(self):
        self.assertTrue(allowed(PAGES + "/geo/", PAGES + "/"))
        self.assertFalse(allowed("https://audioreclamaru.github.io/other/", PAGES + "/"))

    def test_sitemap_counts_and_truncation(self):
        x = b"<urlset><url><loc>https://example.invalid/a</loc></url></urlset>"
        self.assertEqual(analyze("xml", x, True)["loc_count"], 1)
        self.assertEqual(analyze("xml", x, False)["xml_status"], "TRUNCATED_NOT_PARSED")
        self.assertEqual(analyze("xml", b"<html>", True)["xml_status"], "NOT_WELL_FORMED")


if __name__ == "__main__":
    unittest.main()
