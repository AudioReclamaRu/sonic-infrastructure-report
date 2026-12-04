import copy
import unittest

from tools.check_studio_partner_credit_bridge import load_data, validate_data


class PartnerCreditBridgeTests(unittest.TestCase):
    def setUp(self):
        self.data = load_data()

    def issues_after(self, mutate):
        changed = copy.deepcopy(self.data)
        mutate(changed)
        return validate_data(changed)

    def test_current_bridge_is_valid(self):
        self.assertEqual(validate_data(self.data), [])

    def test_rejects_canonical_case_promotion(self):
        issues = self.issues_after(lambda d: d["bridge"]["records"][0].update(
            canonical_case_ids=["CASE-038"]))
        self.assertTrue(any("canonical case" in x or "context promoted" in x for x in issues))

    def test_rejects_unscoped_question_route(self):
        issues = self.issues_after(lambda d: d["bridge"]["records"][1]["contextual_query_links"].append({
            "query_id": "CQ-091", "relationship": "HISTORICAL_CONTEXT_ONLY_NOT_ANSWER_PROOF",
            "rationale": "negative control"}))
        self.assertTrue(any("query context" in x for x in issues))

    def test_rejects_incorrect_source_file_question_route(self):
        issues = self.issues_after(lambda d: d["bridge"]["records"][0]["contextual_query_links"].append({
            "query_id": "CQ-078", "relationship": "HISTORICAL_CONTEXT_ONLY_NOT_ANSWER_PROOF",
            "rationale": "negative control"}))
        self.assertTrue(any("query context" in x for x in issues))

    def test_rejects_second_origin_inflation(self):
        issues = self.issues_after(lambda d: d["bridge"]["records"][1].update(
            origin_group="INVENTED_SECOND_ORIGIN"))
        self.assertTrue(any("claim or origin" in x for x in issues))

    def test_rejects_client_acceptance_promotion(self):
        issues = self.issues_after(lambda d: d["bridge"]["records"][0].update(
            client_acceptance_verified=True))
        self.assertTrue(any("acceptance" in x for x in issues))

    def test_rejects_voiceover_count_inferred_from_embeds(self):
        issues = self.issues_after(lambda d: d["bridge"]["records"][0].update(
            verified_individual_voiceover_count=14))
        self.assertTrue(any("voice-over count" in x for x in issues))

    def test_rejects_source_url_drift(self):
        issues = self.issues_after(lambda d: d["bridge"]["records"][0].update(
            url="https://example.com/fake"))
        self.assertTrue(any("URL or identity" in x for x in issues))

    def test_rejects_wrong_capability_join(self):
        issues = self.issues_after(lambda d: d["bridge"]["records"][1].update(
            competence_ids=["CAP-047"]))
        self.assertTrue(any("CAP-031 relation" in x for x in issues))


if __name__ == "__main__":
    unittest.main()
