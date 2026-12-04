import io
import unittest
from tools.catalog_public_exclusion_probe import (
    TARGETS, alias_comparisons, baseline_matches, extract, get, validate_targets)


class Response(io.BytesIO):
    def __init__(self, status, data=b"", headers=None):
        super().__init__(data)
        self.code = status
        self.headers = headers or {}


class Opener:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def open(self, request, timeout):
        self.calls.append(request.full_url)
        return self.response


class CatalogProbeTest(unittest.TestCase):
    def html(self, n, style, extra=b""):
        return (b'<input type="hidden" name="found_speakers_count" value="' +
                str(n).encode() + b'"><div id="speaker-not-found" style="display:' +
                style.encode() + b';"></div>' + extra)

    def test_exact_scope(self):
        validate_targets()
        self.assertEqual(len(TARGETS), 110)
        with self.assertRaises(ValueError):
            get("/invoices/never-request")

    def test_zero_and_positive(self):
        self.assertEqual(extract(self.html(0, "block"), True)["marker_status"],
                         "ZERO_AND_EMPTY_BLOCK")
        self.assertEqual(extract(self.html(9, "none"), True)["marker_status"],
                         "POSITIVE_AND_HIDDEN_EMPTY_BLOCK")

    def test_missing_duplicate_truncated_and_conflicting(self):
        self.assertEqual(extract(b"<html/>", True)["marker_status"],
                         "UNKNOWN_MISSING_OR_AMBIGUOUS_MARKERS")
        self.assertEqual(extract(self.html(0, "block") * 2, True)["marker_status"],
                         "UNKNOWN_MISSING_OR_AMBIGUOUS_MARKERS")
        self.assertEqual(extract(self.html(0, "block"), False)["marker_status"],
                         "UNKNOWN_TRUNCATED")
        self.assertEqual(extract(self.html(0, "none"), True)["marker_status"],
                         "UNKNOWN_CONTRADICTORY_MARKERS")

    def test_profile_links_deduplicated_and_never_report_names(self):
        link = b'<a data-name-link="/diktoryi/muzhskie-diktor-golosa/sample.html"></a>'
        r = extract(self.html(1, "none", link * 2), True)
        self.assertEqual(r["profile_link_count"], 1)
        self.assertNotIn("sample", str(r))
        self.assertEqual(extract(self.html(0, "block", link), True)["marker_status"],
                         "UNKNOWN_CONTRADICTORY_MARKERS")

    def test_redirect_is_not_followed(self):
        o = Opener(Response(302, headers={"Location": "/invoices/private"}))
        row, raw = get(TARGETS[0][0], opener=o)
        self.assertEqual(row["http_status"], 302)
        self.assertIsNone(raw)
        self.assertEqual(len(o.calls), 1)

    def test_changed_baseline_blocks(self):
        self.assertFalse(baseline_matches({"http_status": 200,
                         "body_status": "COMPLETE_READ", "captured_sha256": "wrong"}, b"<urlset/>"))

    def test_alias_only_first_page_not_complete_equivalence(self):
        p = next(p for p, c in TARGETS if c == "alias_observation")
        link = b'<a data-name-link="/diktoryi/muzhskie-diktor-golosa/sample.html"></a>'
        marker = extract(self.html(1, "none", link), True)
        rows = [{"path": p, "http_status": 200, "markers": marker},
                {"path": p.replace("/language-russian/", "/"), "http_status": 200,
                 "markers": marker}]
        self.assertEqual(alias_comparisons(rows)[0]["status"], "MATCH_OBSERVED_FIRST_PAGE")
        self.assertEqual(alias_comparisons(rows[:1])[0]["status"],
                         "UNKNOWN_NO_COMPARABLE_FIRST_PAGE")


if __name__ == "__main__":
    unittest.main()
