#!/usr/bin/env python3
"""Read-only measurements of the 16 fixed, public music references.

No audio is committed, uploaded as an artifact, played, transcribed, or used for training.
HTTP success and decoder success are separate observations. Input loudness is an
FFmpeg estimate; no listening, genre, motif, authorship, rights or QC conclusion.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256, file_digest
from http.client import HTTPException
import json
import math
import os
from pathlib import Path
import subprocess
import shutil
from tempfile import TemporaryDirectory
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://www.audio-reclama.ru"
INVENTORY = "knowledge/STUDIO_PORTFOLIO_SOURCE_INVENTORY.v1.json"
REVISION = "9d303e94fbc5bc8ac70e0e45e46f6cb74afc52c9"
MAX_BYTES = 32 * 1024 * 1024
MAX_SECONDS = 600
TARGETS = (
    ("SRCMEDIA-001", "/playerOk/mp3/gimn/lesopozharniy-centr-gimn.mp3", "ext/gimn-new-2.php", 45),
    ("SRCMEDIA-002", "/playerOk/mp3/gimn/001-gimn-luidor.mp3", "ext/gimn-new-2.php", 60),
    ("SRCMEDIA-003", "/playerOk/mp3/gimn/002-gimn-ruspolimet.mp3", "ext/gimn-new-2.php", 75),
    ("SRCMEDIA-004", "/playerOk/mp3/gimn/003-gimn-tns.mp3", "ext/gimn-new-2.php", 90),
    ("SRCMEDIA-005", "/playerOk/mp3/gimn/004-gimn-kub.mp3", "ext/gimn-new-2.php", 105),
    ("SRCMEDIA-006", "/playerOk/mp3/gimn/sovhoz-teplichniy.mp3", "ext/gimn-new-2.php", 120),
    ("SRCMEDIA-007", "/playerOk/mp3/gimn/sinerdzhi-pesnya.mp3", "ext/gimn-new-2.php", 135),
    ("SRCMEDIA-008", "/playerOk/mp3/gimn/005-song-fakel.mp3", "ext/gimn-new-2.php", 150),
    ("SRCMEDIA-009", "/playerOk/mp3/gimn/006-song-nizhegorodptica.mp3", "ext/gimn-new-2.php", 165),
    ("SRCMEDIA-010", "/playerOk/mp3/gimn/007-song-pesni-v-podarok.mp3", "ext/gimn-new-2.php", 198),
    ("SRCMEDIA-011", "/playerOk/mp3/gimn/008-song-kvn.mp3", "ext/gimn-new-2.php", 207),
    ("SRCMEDIA-213", "/playerOk/mp3/jingl/kaas-1.mp3", "ext/zvuk-dlya-media.php", 152),
    ("SRCMEDIA-214", "/playerOk/mp3/korporativnoe-radio.mp3", "ext/zvuk-dlya-media.php", 165),
    ("SRCMEDIA-215", "/playerOk/mp3/jingl/kaas-2.mp3", "ext/zvuk-dlya-media.php", 178),
    ("SRCMEDIA-216", "/playerOk/mp3/jingl/kaas-3.mp3", "ext/zvuk-dlya-media.php", 191),
    ("SRCMEDIA-217", "/playerOk/mp3/jingl/kaas-4.mp3", "ext/zvuk-dlya-media.php", 204),
)
ALLOWED = {x[1] for x in TARGETS}
MIME = {"audio/mpeg", "audio/mp3", "audio/x-mpeg", "audio/x-mp3",
        "application/octet-stream", "binary/octet-stream", ""}

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def source_targets(doc):
    if doc["source"]["revision"] != REVISION:
        raise ValueError("inventory revision drift")
    by_id = {x["id"]: x for x in doc["media_rows"]}
    if len(by_id) != len(doc["media_rows"]):
        raise ValueError("duplicate inventory id")
    out = []
    for ident, path, template, line in TARGETS:
        row = by_id[ident]
        if (row["media_ref"], row["template"], row["line"], row["kind"]) != (
                path, template, line, "audio_href"):
            raise ValueError("fixed music source drift: " + ident)
        out.append({"id": ident, "path": path, "source_template": template,
                    "source_line": line, "archived_label": row["label"],
                    "label_origin": row["label_origin"], "source_context": row["source_context"]})
    return out

def download(path, destination, *, opener=None, max_bytes=MAX_BYTES, allowed_paths=None):
    # The caller must bind any alternate scope to its frozen inventory before GET.
    # Preserve the default music allowlist and reject absolute URLs, query strings,
    # escapes and traversal even when an alternate scope is supplied.
    import re
    allowed = ALLOWED if allowed_paths is None else allowed_paths
    if path not in allowed or not re.fullmatch(r"/playerOk/mp3/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_.-]+\.mp3", path):
        raise ValueError("not a fixed public music URL")
    r = {"url": ORIGIN + path, "http_status": None, "transport": "NOT_COMPLETED",
         "body_status": "NOT_READ", "bytes": None, "sha256": None}
    opener = opener or build_opener(NoRedirect())
    deadline = time.monotonic() + 35
    try:
        try:
            response = opener.open(Request(r["url"], headers={
                "User-Agent": "StudioPublicMusicObserver/1.0 (read-only verification)",
                "Accept": "audio/mpeg,application/octet-stream;q=0.8",
                "Accept-Encoding": "identity"}, method="GET"), timeout=10)
        except HTTPError as exc:
            response = exc
        with response:
            r.update(http_status=response.code, transport="HTTP_RESPONSE_OBSERVED")
            mime = (response.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
            r["content_type"] = mime[:120]
            if response.code != 200:
                r["body_status"] = ("REDIRECT_NOT_FOLLOWED" if 300 <= response.code < 400
                                    else "NON_200_NOT_READ")
                return r
            if mime not in MIME:
                r["body_status"] = "UNEXPECTED_CONTENT_TYPE"
                return r
            if (response.headers.get("Content-Encoding") or "identity").lower() != "identity":
                r["body_status"] = "UNEXPECTED_CONTENT_ENCODING"
                return r
            raw_length = response.headers.get("Content-Length")
            if raw_length is not None:
                try:
                    length = int(raw_length)
                    if length < 0:
                        raise ValueError
                except ValueError:
                    r["body_status"] = "INVALID_CONTENT_LENGTH"
                    return r
                if length > max_bytes:
                    r["body_status"] = "SIZE_LIMIT"
                    return r
            else:
                length = None
            digest = sha256()
            count = 0
            with destination.open("wb") as file:
                while True:
                    if time.monotonic() > deadline:
                        r["body_status"] = "READ_DEADLINE"
                        return r
                    block = response.read(min(65536, max_bytes + 1 - count))
                    if not block:
                        break
                    count += len(block)
                    if count > max_bytes:
                        r["body_status"] = "SIZE_LIMIT"
                        return r
                    digest.update(block)
                    file.write(block)
            if length is not None and count != length:
                r["body_status"] = "CONTENT_LENGTH_MISMATCH"
                return r
            r.update(body_status="COMPLETE_READ", bytes=count, sha256=digest.hexdigest())
    except (OSError, URLError, TimeoutError, ValueError, HTTPException):
        r["transport"] = ("NO_HTTP_RESPONSE" if r["http_status"] is None
                          else "HTTP_RESPONSE_READ_FAILED")
        r["body_status"] = "READ_FAILED"
    return r

def finite_float(value):
    try:
        x = float(value)
        return x if math.isfinite(x) else None
    except (ValueError, TypeError):
        return None

def run_command(args, timeout):
    return subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          timeout=timeout, check=True)

def measure(path):
    result = {"decode_status": "NOT_DECODED", "signal": None,
              "loudness_status": "NOT_MEASURED"}
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        result["decode_status"] = "MEDIA_TOOLS_UNAVAILABLE"
        return result
    try:
        info = json.loads(run_command(["ffprobe", "-v", "error", "-protocol_whitelist", "file,pipe", "-f", "mp3",
            "-select_streams", "a:0", "-show_entries",
            "stream=codec_name,sample_rate,channels,bit_rate:format=duration,bit_rate",
            "-of", "json", str(path)], 15).stdout)
        stream = info["streams"][0]
        if stream["codec_name"] != "mp3":
            raise ValueError
        rate, channels = int(stream["sample_rate"]), int(stream["channels"])
        if rate not in {8000,11025,12000,16000,22050,24000,32000,44100,48000} or channels not in {1,2}:
            raise ValueError
    except (ValueError, KeyError, IndexError, OSError, subprocess.SubprocessError):
        result["decode_status"] = "MP3_PROBE_FAILED"
        return result
    reported_duration = finite_float(info.get("format", {}).get("duration"))
    if reported_duration is not None and reported_duration > MAX_SECONDS + 1:
        result["decode_status"] = "DURATION_LIMIT"
        return result
    common = ["ffmpeg", "-hide_banner", "-nostdin", "-xerror",
              "-protocol_whitelist", "file,pipe", "-f", "mp3", "-i", str(path),
              "-map", "0:a:0", "-vn", "-sn", "-dn", "-threads", "1"]
    pcm = path.with_suffix(".s16le")
    try:
        run_command(common + ["-v", "error", "-c:a", "pcm_s16le", "-t",
                    str(MAX_SECONDS + 1), "-f", "s16le", str(pcm)], 45)
        size = pcm.stat().st_size
        frames, remainder = divmod(size, channels * 2)
        if remainder or not frames:
            raise ValueError
        seconds = frames / rate
        if seconds > MAX_SECONDS:
            result["decode_status"] = "DURATION_LIMIT"
            return result
        with pcm.open("rb") as file:
            pcm_sha = file_digest(file, "sha256").hexdigest()
    except (ValueError, OSError, subprocess.SubprocessError):
        result["decode_status"] = "FULL_DECODE_FAILED"
        return result
    finally:
        pcm.unlink(missing_ok=True)
    signal = {"codec": "mp3", "sample_rate_hz": rate, "channels": channels,
              "reported_container_seconds": reported_duration,
              "reported_stream_bitrate_bps": finite_float(stream.get("bit_rate")),
              "decoded_frames": frames, "decoded_seconds": round(seconds, 6),
              "decoded_pcm_s16le_sha256": pcm_sha, "integrated_lufs_estimate": None,
              "true_peak_dbtp_estimate": None, "loudness_range_lu_estimate": None}
    result.update(decode_status="FULL_DECODE_COMPLETED", signal=signal)
    try:
        log = run_command(common + ["-v", "info", "-nostats", "-af",
                          "loudnorm=I=-23:TP=-1:LRA=7:print_format=json",
                          "-t", str(MAX_SECONDS + 1), "-f", "null", "-"], 60).stderr.decode("utf-8", "replace")
        left, right = log.rfind("{"), log.rfind("}")
        if left < 0 or right <= left:
            raise ValueError
        metrics = json.loads(log[left:right+1])
        signal["integrated_lufs_estimate"] = finite_float(metrics["input_i"])
        signal["true_peak_dbtp_estimate"] = finite_float(metrics["input_tp"])
        # LRA is not interpreted for very short files, even if the filter prints a value.
        if seconds >= 3:
            signal["loudness_range_lu_estimate"] = finite_float(metrics["input_lra"])
        result["loudness_status"] = ("ESTIMATES_RECORDED" if signal["integrated_lufs_estimate"] is not None
                                    else "NONFINITE_OR_TOO_SHORT")
    except (ValueError, KeyError, OSError, subprocess.SubprocessError):
        result["loudness_status"] = "ESTIMATE_FAILED"
    return result

def observe(target):
    with TemporaryDirectory(prefix="studio-music-") as directory:
        path = Path(directory) / "public.mp3"
        row = dict(target, **download(target["path"], path))
        row.update(measure(path) if row["body_status"] == "COMPLETE_READ" and row["bytes"]
                   else {"decode_status": "NOT_DECODED", "signal": None, "loudness_status": "NOT_MEASURED"})
        row.update(source_revision=REVISION, human_listening=False,
                   authorship_verified=False, rights_verified=False, quality_approved=False)
        return row

def duplicate_groups(rows):
    byte_groups, pcm_groups = {}, {}
    for row in rows:
        if row["body_status"] == "COMPLETE_READ" and row["sha256"]:
            byte_groups.setdefault(row["sha256"], []).append(row["id"])
        if row["decode_status"] == "FULL_DECODE_COMPLETED":
            s = row["signal"]
            key = (s["sample_rate_hz"], s["channels"], s["decoded_pcm_s16le_sha256"])
            pcm_groups.setdefault(key, []).append(row["id"])
    return {"identical_http_body_groups": [v for v in byte_groups.values() if len(v)>1],
            "identical_decoded_pcm_groups": [v for v in pcm_groups.values() if len(v)>1]}

def main():
    source = json.loads((ROOT / INVENTORY).read_text(encoding="utf-8"))
    targets = source_targets(source)
    available = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))
    version = (run_command(["ffmpeg", "-version"], 10).stdout.decode("utf-8", "replace").splitlines()[0]
               if available else None)
    with ThreadPoolExecutor(max_workers=2) as executor:
        rows = list(executor.map(observe, targets))
    for row in rows:
        print("MUSIC_ROW " + json.dumps(row, ensure_ascii=False, sort_keys=True), flush=True)
    print("MUSIC_SUMMARY " + json.dumps({
        "schema": "studio-public-music-observation/1",
        "observed_utc": datetime.now(timezone.utc).isoformat(),
        "checkout_sha": run_command(["git", "rev-parse", "HEAD"], 5).stdout.decode().strip(),
        "workflow_run_id": os.environ.get("GITHUB_RUN_ID"),
        "source_revision": REVISION, "inventory": INVENTORY, "ffmpeg_version": version,
        "targets": len(targets), "media_tools_available": available,
        "http_200": sum(x["http_status"] == 200 for x in rows),
        "complete_reads": sum(x["body_status"] == "COMPLETE_READ" for x in rows),
        "full_decodes": sum(x["decode_status"] == "FULL_DECODE_COMPLETED" for x in rows),
        "finite_loudness_estimates": sum(x["loudness_status"] == "ESTIMATES_RECORDED" for x in rows),
        **duplicate_groups(rows), "raw_media_retained": False, "human_listening_performed": False,
        "musical_structure_measured": False, "client_acceptance_measured": False,
        "site_publication": "NOT_AUTHORIZED", "ai_citations": None,
    }, ensure_ascii=False, sort_keys=True), flush=True)

if __name__ == "__main__":
    main()
