"""Fail-closed regressions for PUB-128's planning baseline."""
import unittest
from tools.check_source_criterion_plan import validate, load, ROOT, PLAN


class SourceCriterionPlanTests(unittest.TestCase):
    def setUp(self):
        self.plan = load(ROOT, PLAN)

    def test_baseline(self):
        self.assertEqual(validate(plan=self.plan), [])

    def test_duplicate_and_missing_id(self):
        self.plan["items"][0]["id"] = self.plan["items"][1]["id"]
        self.assertTrue(validate(plan=self.plan))

    def test_product_mix(self):
        self.plan["items"][7]["product"] = "STUDIO"
        self.assertTrue(validate(plan=self.plan))

    def test_legacy_restriction_loss(self):
        row = next(x for x in self.plan["items"] if x["legacy_route_authorization"] == "DO_NOT_ROUTE")
        row["legacy_route_authorization"] = "EDITORIAL_CANDIDATE"
        self.assertTrue(validate(plan=self.plan))

    def test_missing_legacy(self):
        row = next(x for x in self.plan["items"] if x["legacy_id"])
        row.update(legacy_id=None, legacy_disposition=None, legacy_route_authorization=None)
        self.assertTrue(validate(plan=self.plan))

    def test_fictitious_publication(self):
        self.plan["items"][0]["planning_state"] = "PUBLISHED"
        self.assertTrue(validate(plan=self.plan))

    def test_source_reference_missing(self):
        self.plan["items"][0]["existing_refs"].append("nonexistent-proof.md")
        self.assertTrue(validate(plan=self.plan))

    def test_coverage_gap(self):
        self.plan["source_coverage"].pop()
        self.assertTrue(validate(plan=self.plan))

    def test_cycle(self):
        self.plan["items"][0]["dependencies"] = ["SC-002"]
        self.plan["items"][1]["dependencies"] = ["SC-001"]
        self.assertTrue(validate(plan=self.plan))

    def test_unknown_capability(self):
        self.plan["items"][0]["capability_ids"].append("CAP-999")
        self.assertTrue(validate(plan=self.plan))


if __name__ == "__main__":
    unittest.main()
