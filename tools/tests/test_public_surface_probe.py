import io
import unittest
from urllib.error import URLError
from tools.public_surface_probe import analyze, allowed, observe, STUDIO, PAGES, parse_groups, policy_for, robots_matrix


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

    def test_pages_project_robots_not_host_policy(self):
        r = analyze("project_robots", b"User-agent: *\nAllow: /", True)
        self.assertEqual(r["policy_matrix"]["status"],
                         "PROJECT_SUBPATH_FILE_NOT_ORIGIN_ROBOTS")
        self.assertNotIn("tokens", r["policy_matrix"])

    def test_pages_origin_policy_evaluates_real_project_paths(self):
        r = analyze("pages_origin_robots",
                    b"User-agent: *\nDisallow: /sonic-infrastructure-report/", True)
        p = r["policy_matrix"]
        self.assertEqual(p["public_paths"][0], "/sonic-infrastructure-report/")
        self.assertEqual(p["tokens"]["OAI-SearchBot"]["public"][0], "DISALLOW_RULE")
        self.assertEqual(p["tokens"]["OAI-SearchBot"]["public"][-1], "ALLOW_IMPLICIT_ROBOTS")
        self.assertEqual(p["synthetic_paths_not_requested"], [])
        self.assertTrue(allowed("https://audioreclamaru.github.io/robots.txt",
                                "https://audioreclamaru.github.io/robots.txt"))
        self.assertFalse(allowed(PAGES + "/robots.txt",
                                 "https://audioreclamaru.github.io/robots.txt"))

    def test_exact_sitemap_identity_hashes(self):
        from hashlib import sha256
        data = b"<urlset><url><loc> https://example.invalid/a?x=1&amp;y=2 </loc></url><url><loc>https://example.invalid/a?x=1&amp;y=2</loc></url></urlset>"
        r = analyze("xml", data, True)
        self.assertEqual(r["loc_count"], 2)
        self.assertEqual(r["loc_sha256_sorted"], [sha256(b"https://example.invalid/a?x=1&y=2").hexdigest()])
        self.assertEqual(analyze("xml", b"<sitemapindex/>", True)["loc_sha256_sorted"], [])

    def test_robot_exact_groups_merge_and_ignore_wildcard(self):
        g = parse_groups("User-agent: *\nDisallow: /\nUser-agent: A\nDisallow: /hidden\nUser-agent: a\nAllow: /hidden/public")
        self.assertEqual(policy_for(g, "A", "/"), "ALLOW_NO_MATCH")
        self.assertEqual(policy_for(g, "A", "/hidden"), "DISALLOW_RULE")
        self.assertEqual(policy_for(g, "A", "/hidden/public"), "ALLOW_RULE")
        self.assertEqual(policy_for(g, "B", "/"), "DISALLOW_RULE")

    def test_robot_longest_tie_and_wildcard_anchor(self):
        g = parse_groups("User-agent: *\nDisallow: /assets/\nAllow: /assets/*.mp3$\nDisallow: /same\nAllow: /same")
        self.assertEqual(policy_for(g, "A", "/assets/a.mp3"), "ALLOW_RULE")
        self.assertEqual(policy_for(g, "A", "/assets/a.mp3?x=1"), "DISALLOW_RULE")
        self.assertEqual(policy_for(g, "A", "/same"), "ALLOW_RULE")

    def test_robot_empty_and_unknown_are_distinct(self):
        g = parse_groups("User-agent: *\nDisallow: /encoded%20path")
        self.assertEqual(policy_for(g, "A", "/"), "UNKNOWN_RULE_SYNTAX")
        self.assertEqual(robots_matrix("<html>error</html>")["status"], "UNKNOWN_NO_PARSED_GROUPS")
        self.assertEqual(analyze("robots", b"User-agent: *", False)["policy_matrix"]["status"],
                         "UNKNOWN_TRUNCATED")

    def test_sitemap_counts_and_truncation(self):
        x = b"<urlset><url><loc>https://example.invalid/a</loc></url></urlset>"
        self.assertEqual(analyze("xml", x, True)["loc_count"], 1)
        self.assertEqual(analyze("xml", x, False)["xml_status"], "TRUNCATED_NOT_PARSED")
        self.assertEqual(analyze("xml", b"<html>", True)["xml_status"], "NOT_WELL_FORMED")


if __name__ == "__main__":
    unittest.main()
