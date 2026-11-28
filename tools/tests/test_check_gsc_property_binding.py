import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_gsc_property_binding import inspect_record


class PropertyBindingTests(unittest.TestCase):
    def valid(self, key="audio_plus"):
        return {
            "project_key": key,
            "selected_site_url": "https://audio.plus/" if key == "audio_plus" else "https://www.audio-reclama.ru/",
            "permission_level": "siteOwner",
            "owner_verification_confirmed": True,
            "observed_at_utc": "2026-11-28T22:30:00Z",
        }

    def test_correct_property(self):
        self.assertEqual(inspect_record(self.valid()), [])

    def test_corporate_data_cannot_pass_as_audio_plus(self):
        record = self.valid()
        record["selected_site_url"] = "https://www.audio-reclama.ru/"
        self.assertTrue(any("CROSS_PROPERTY" in e for e in inspect_record(record)))

    def test_unverified_audio_plus_fails(self):
        record = self.valid()
        record["permission_level"] = "siteUnverifiedUser"
        record["owner_verification_confirmed"] = False
        self.assertEqual(len(inspect_record(record)), 2)

    def test_unverified_even_with_correct_property(self):
        record = self.valid()
        record["owner_verification_confirmed"] = False
        self.assertTrue(inspect_record(record))

    def test_missing_timestamp_fails(self):
        record = self.valid()
        del record["observed_at_utc"]
        self.assertTrue(inspect_record(record))

    def test_corporate_property_passes_when_verified(self):
        self.assertEqual(inspect_record(self.valid("studio")), [])

    def test_unknown_property_fails(self):
        record = self.valid()
        record["project_key"] = "other"
        self.assertEqual(inspect_record(record), ["unknown project_key"])

    def test_missing_url_fails(self):
        record = self.valid()
        del record["selected_site_url"]
        self.assertTrue(inspect_record(record))

    def test_unverified_status_without_recorded_permission(self):
        record = self.valid()
        record["permission_level"] = ""
        self.assertTrue(inspect_record(record))


if __name__ == "__main__":
    unittest.main()
