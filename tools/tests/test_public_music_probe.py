import io
import json
from pathlib import Path
import subprocess
import shutil
from unittest.mock import patch
from http.client import IncompleteRead
from tempfile import TemporaryDirectory
import unittest
from urllib.error import URLError

from tools.public_music_probe import (ROOT, INVENTORY, TARGETS, download, source_targets,
                                      measure, duplicate_groups, finite_float)

class Response(io.BytesIO):
    def __init__(self, status, body=b"", headers=None):
        super().__init__(body)
        self.code = status
        self.headers = headers or {}

class Opener:
    def __init__(self, response):
        self.response = response
        self.calls = []
    def open(self, request, timeout):
        self.calls.append(request.full_url)
        if isinstance(self.response, Exception):
            raise self.response
        return self.response

class MusicProbeTest(unittest.TestCase):
    def get(self, response, **kwargs):
        opener = Opener(response)
        with TemporaryDirectory() as d:
            r = download(TARGETS[0][1], Path(d) / "x.mp3", opener=opener, **kwargs)
        return r, opener.calls

    def test_exact_inventory(self):
        rows = source_targets(json.loads((ROOT/INVENTORY).read_text(encoding="utf-8")))
        self.assertEqual(len(rows), 16)
        self.assertEqual(len({x["path"] for x in rows}), 16)

    def test_unlisted_path_rejected(self):
        with TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError, "not a fixed public music URL"):
                download("/private.mp3", Path(d)/"x", opener=Opener(Response(200)))

    def test_dns_does_not_invent_http(self):
        r, _ = self.get(URLError("DNS"))
        self.assertIsNone(r["http_status"])
        self.assertEqual(r["transport"], "NO_HTTP_RESPONSE")

    def test_redirect_never_followed(self):
        r, calls = self.get(Response(302, headers={"Location": "https://example.invalid/x"}))
        self.assertEqual(len(calls), 1)
        self.assertEqual(r["body_status"], "REDIRECT_NOT_FOLLOWED")

    def test_error_and_html_200_are_not_audio(self):
        for code in (403,404,429,503):
            r, _ = self.get(Response(code))
            self.assertEqual(r["http_status"], code)
            self.assertIsNone(r["sha256"])
        r, _ = self.get(Response(200, b"<html>not audio</html>", {"Content-Type":"text/html"}))
        self.assertEqual(r["body_status"], "UNEXPECTED_CONTENT_TYPE")
        self.assertIsNone(r["sha256"])

    def test_truncated_or_oversized_body_not_hashed_as_complete(self):
        r, _ = self.get(Response(200, b"abc", {"Content-Length":"4"}))
        self.assertEqual(r["body_status"], "CONTENT_LENGTH_MISMATCH")
        self.assertIsNone(r["sha256"])
        for headers in ({}, {"Content-Length":"4"}):
            r, _ = self.get(Response(200, b"abcd", headers), max_bytes=3)
            self.assertEqual(r["body_status"], "SIZE_LIMIT")
            self.assertIsNone(r["sha256"])

    def test_complete_body_hash_is_not_a_decode_claim(self):
        from hashlib import sha256
        r, _ = self.get(Response(200, b"abc", {"Content-Length":"3"}))
        self.assertEqual(r["body_status"], "COMPLETE_READ")
        self.assertEqual(r["sha256"], sha256(b"abc").hexdigest())

    def test_incomplete_chunked_read_never_becomes_complete(self):
        class Broken(Response):
            def read(self, *args):
                raise IncompleteRead(b"abc", 9)
        r, _ = self.get(Broken(200))
        self.assertEqual(r["transport"], "HTTP_RESPONSE_READ_FAILED")
        self.assertIsNone(r["sha256"])

    def test_missing_tool_is_not_corrupt_audio(self):
        with patch("tools.public_music_probe.shutil.which", return_value=None):
            self.assertEqual(measure(Path("sample.mp3"))["decode_status"],
                             "MEDIA_TOOLS_UNAVAILABLE")

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "media tools unavailable")
    def test_actual_synthetic_mp3_decode(self):
        with TemporaryDirectory() as d:
            path = Path(d)/"synthetic.mp3"
            subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i",
                            "sine=frequency=440:sample_rate=44100:duration=4",
                            "-c:a","libmp3lame","-b:a","128k",str(path)],check=True,timeout=20)
            r = measure(path)
            self.assertEqual(r["decode_status"], "FULL_DECODE_COMPLETED")
            self.assertEqual(r["signal"]["sample_rate_hz"],44100)
            self.assertEqual(r["signal"]["channels"],1)
            self.assertAlmostEqual(r["signal"]["decoded_seconds"],4,places=2)
            self.assertEqual(r["loudness_status"],"ESTIMATES_RECORDED")
            self.assertIsNotNone(r["signal"]["true_peak_dbtp_estimate"])
            self.assertEqual(len(r["signal"]["decoded_pcm_s16le_sha256"]),64)
            self.assertFalse(path.with_suffix(".s16le").exists())

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "media tools unavailable")
    def test_fake_mp3_not_promoted(self):
        with TemporaryDirectory() as d:
            path=Path(d)/"not.mp3"
            path.write_bytes(b"<html>not music</html>")
            self.assertNotEqual(measure(path)["decode_status"],"FULL_DECODE_COMPLETED")

    def test_pcm_group_includes_channel_shape(self):
        def row(id, digest, ch):
            return {"id":id,"body_status":"COMPLETE_READ","sha256":digest,
                    "decode_status":"FULL_DECODE_COMPLETED",
                    "signal":{"sample_rate_hz":44100,"channels":ch,"decoded_pcm_s16le_sha256":"same"}}
        groups=duplicate_groups([row("a","x",1),row("b","y",1),row("c","z",2)])
        self.assertEqual(groups["identical_http_body_groups"],[])
        self.assertEqual(groups["identical_decoded_pcm_groups"],[["a","b"]])

    def test_nonfinite_metrics_null(self):
        self.assertIsNone(finite_float("-inf"))
        self.assertIsNone(finite_float("NaN"))
        self.assertIsNone(finite_float(None))

if __name__ == "__main__":
    unittest.main()
