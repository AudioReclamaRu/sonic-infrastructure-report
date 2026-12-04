#!/usr/bin/env python3
"""Read-only public retrievability snapshot. NOT a ranking, AI-citation or production QA test."""
import argparse
import datetime as dt
from html.parser import HTMLParser
import json
from pathlib import Path
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

TARGETS = {
    "www.audio-reclama.ru": [
        ("home", "/", "html", True),
        ("voice_catalog", "/diktoryi/", "html", True),
        ("ivr", "/audio/golosovoe-privetstvie-menu-ivr.html", "html", True),
        ("robots", "/robots.txt", "text", False),
        ("sitemap", "/sitemap.xml", "xml", False),
        ("llms", "/llms.txt", "text", False),
    ],
    "audio.plus": [
        ("home", "/", "html", True),
        ("offer", "/offer.html", "html", True),
        ("robots", "/robots.txt", "text", False),
        ("sitemap", "/sitemap.xml", "xml", False),
        ("llms", "/llms.txt", "text", False),
    ],
}
MAX_BYTES = 750000


class HeadParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_title = False
        self.title = ""
        self.canonical = None
        self.description = None
        self.robots = None
        self.jsonld_blocks = 0
        self.h1_count = 0

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "title":
            self.in_title = True
        if tag == "h1":
            self.h1_count += 1
        if tag == "link" and "canonical" in (d.get("rel") or "").lower().split():
            self.canonical = d.get("href")
        if tag == "meta":
            name = (d.get("name") or "").lower()
            if name == "description":
                self.description = d.get("content")
            elif name == "robots":
                self.robots = d.get("content")
        if tag == "script" and (d.get("type") or "").lower() == "application/ld+json":
            self.jsonld_blocks += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data


def safe_url(host, path):
    if host not in TARGETS or not path.startswith("/") or "//" in path[:2]:
        raise ValueError("Not an allowlisted host/path")
    if any(v in path.lower() for v in ("/client/", "/manager/", "/admin/", "?")):
        raise ValueError("Private or parameterized path not permitted")
    return f"https://{host}{path}"


class AllowlistedRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parsed = urllib.parse.urlsplit(newurl)
        if parsed.scheme != "https" or parsed.hostname not in TARGETS:
            raise urllib.error.URLError("Redirect outside public HTTPS allowlist")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def classify(status_code, kind, body):
    if status_code != 200:
        return "FAIL", f"HTTP_{status_code}"
    if kind == "xml":
        try:
            ET.fromstring(body)
        except ET.ParseError:
            return "FAIL", "INVALID_XML"
    if kind == "html":
        h = HeadParser()
        h.feed(body.decode("utf-8", "replace"))
        if not h.title.strip():
            return "FAIL", "MISSING_HTML_TITLE"
        if h.robots and "noindex" in h.robots.lower():
            return "FAIL", "META_NOINDEX"
    return "PASS", "HTTP_200_AND_MINIMAL_BODY_CHECK"


def fetch_one(opener, host, name, path, kind, required, timeout):
    url = safe_url(host, path)
    row = {"host": host, "page": name, "url": url, "kind": kind, "required": required}
    req = urllib.request.Request(url, headers={"User-Agent": "GEO-ALL-001-ReadOnlyAudit/1.0", "Accept": "text/html,text/plain,application/xml,*/*"})
    try:
        with opener.open(req, timeout=timeout) as response:
            code = response.status
            final_url = response.geturl()
            body = response.read(MAX_BYTES + 1)
            row.update({"http_status": code, "final_url": final_url, "bytes_seen": len(body), "content_type": response.headers.get("Content-Type")})
            if len(body) > MAX_BYTES:
                row.update(status="FAIL", reason="BODY_EXCEEDS_READ_LIMIT")
                return row
            row["status"], row["reason"] = classify(code, kind, body)
            if kind == "html" and code == 200:
                h = HeadParser()
                h.feed(body.decode("utf-8", "replace"))
                row["html"] = {"title": h.title.strip(), "canonical": h.canonical, "meta_description_present": bool(h.description), "meta_robots": h.robots, "h1_count": h.h1_count, "jsonld_block_count": h.jsonld_blocks}
            if kind == "text" and name == "robots" and code == 200:
                s = body.decode("utf-8", "replace")
                row["robots_present_agents"] = sorted(set(line.split(":", 1)[1].strip() for line in s.splitlines() if line.lower().lstrip().startswith("user-agent:") and ":" in line))
                row["robots_manual_review_required"] = True
            return row
    except urllib.error.HTTPError as error:
        row.update(http_status=error.code, status="BLOCKED_AUTH" if error.code in (401, 403) else "FAIL", reason=f"HTTP_{error.code}")
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        row.update(status="BLOCKED_NETWORK", reason=type(error).__name__, detail=str(error)[:160])
    return row


def summarize(rows):
    required = [r for r in rows if r["required"]]
    if any(r["status"] == "BLOCKED_NETWORK" for r in required):
        return "BLOCKED_NETWORK"
    if any(r["status"] != "PASS" for r in required):
        return "FAIL"
    if any(r["status"] != "PASS" for r in rows):
        return "PARTIAL"
    return "PASS_RETRIEVAL_ONLY"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, help="Write dated evidence JSON locally")
    parser.add_argument("--timeout", type=float, default=10.0)
    args = parser.parse_args()
    if args.timeout <= 0 or args.timeout > 30:
        parser.error("--timeout must be in (0,30]")
    opener = urllib.request.build_opener(AllowlistedRedirects())
    rows = [fetch_one(opener, host, name, path, kind, required, args.timeout)
            for host, targets in TARGETS.items()
            for name, path, kind, required in targets]
    result = {"id": "GEO-ALL-001", "collected_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "scope": "public HTTP retrieval only; no AI citation, indexing or checkout proof", "overall": summarize(rows), "results": rows}
    dest = Path(args.output)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{result['overall']} :: {dest} :: {len(rows)} public endpoints")
    return 0 if result["overall"] == "PASS_RETRIEVAL_ONLY" else 2


if __name__ == "__main__":
    raise SystemExit(main())
