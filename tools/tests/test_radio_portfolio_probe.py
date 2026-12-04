import copy
import json
import unittest
from pathlib import Path
from unittest.mock import Mock,patch
from tempfile import TemporaryDirectory
from tools import radio_portfolio_probe as r
from tools import public_music_probe as p

class RadioPortfolioTests(unittest.TestCase):
    def setUp(self):
        self.raw=(p.ROOT/p.INVENTORY).read_bytes()
        self.doc=json.loads(self.raw)

    def test_exact_frozen_scope_and_aliases(self):
        rows=r.bound_targets(self.raw)
        self.assertEqual(len(rows),65)
        self.assertEqual(sum(len(x["source_refs"]) for x in rows),67)
        duplicate=[x for x in rows if len(x["source_refs"])>1]
        self.assertEqual(len(duplicate),1)
        self.assertEqual([x["id"] for x in duplicate[0]["source_refs"]],
                         ["SRCMEDIA-037","SRCMEDIA-094","SRCMEDIA-119"])

    def test_frozen_bytes_fail_closed(self):
        with self.assertRaises(ValueError):
            r.bound_targets(self.raw+b" ")

    def test_ref_identity_and_path_guards(self):
        for value in ("https://example.com/a.mp3","/playerOk/mp3/audio/../a.mp3","/playerOk/mp3/audio/a.mp3?x=1"):
            d=copy.deepcopy(self.doc)
            row=next(x for x in d["media_rows"] if x["id"]=="SRCMEDIA-012")
            row["media_ref"]=value
            with self.assertRaises(ValueError): r.targets(d)

    def test_default_music_scope_remains_closed(self):
        path=r.bound_targets(self.raw)[0]["path"]
        with self.assertRaises(ValueError): p.download(path,Path("unused.mp3"),opener=Mock())

    def test_scoped_download_rejects_external_and_traversal(self):
        for path in ("https://example.com/a.mp3","/playerOk/mp3/audio/../a.mp3","/playerOk/mp3/audio/a.mp3?x=1"):
            opener=Mock()
            with self.assertRaises(ValueError): p.download(path,Path("unused.mp3"),allowed_paths={path},opener=opener)
            opener.open.assert_not_called()

    def test_failed_transport_never_becomes_measurement(self):
        target=r.bound_targets(self.raw)[0]
        with patch.object(p,"download",return_value={"http_status":None,"body_status":"READ_FAILED","sha256":None,"bytes":None}),patch.object(p,"measure") as measure:
            row=r.observe(target,{target["path"]})
            measure.assert_not_called()
        self.assertEqual(row["decode_status"],"NOT_DECODED")
        self.assertIsNone(row["signal"])
        self.assertFalse(row["music_presence_verified"])

    def test_summary_deduplicates_distinct_paths_only_after_hash_match(self):
        rows=[]
        for ident in ("A","B"):
            rows.append({"id":ident,"source_refs":[{}],"http_status":200,"body_status":"COMPLETE_READ",
                "sha256":"a"*64,"decode_status":"FULL_DECODE_COMPLETED","loudness_status":"ESTIMATES_RECORDED",
                "signal":{"sample_rate_hz":44100,"channels":2,"decoded_pcm_s16le_sha256":"b"*64,"decoded_seconds":20}})
        s=r.summary(rows)
        self.assertEqual(s["identical_http_body_groups"],[["A","B"]])
        self.assertEqual(s["identical_decoded_pcm_groups"],[["A","B"]])
        self.assertEqual(s["total_decoded_seconds"],40)

if __name__=="__main__":
    unittest.main()
