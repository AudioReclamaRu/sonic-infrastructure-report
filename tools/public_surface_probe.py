#!/usr/bin/env python3
"""Read-only public HTTP observations; never a search index or AI citation test."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
from html.parser import HTMLParser
import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from xml.etree import ElementTree

STUDIO = "https://www.audio-reclama.ru"
PAGES_ORIGIN = "https://audioreclamaru.github.io"
PAGES = PAGES_ORIGIN + "/sonic-infrastructure-report"
TARGETS = (
    ("studio_home", STUDIO, "html"),
    ("studio_robots", STUDIO + "/robots.txt", "robots"),
    ("studio_llms", STUDIO + "/llms.txt", "text"),
    ("studio_sitemap", STUDIO + "/sitemap.xml", "xml"),
    ("studio_faq", STUDIO + "/faq.html", "html"),
    ("studio_translation", STUDIO + "/perevodchiki/", "html"),
    ("studio_ivr", STUDIO + "/audio/golosovoe-privetstvie-menu-ivr.html", "html"),
    ("studio_feedback", STUDIO + "/feedbacks.html", "html"),
    # Targeted public follow-up: two historical reader 404s, observed empty
    # combinations, and Russian alias/positive controls from the release ledger.
    ("studio_old_profile_1", STUDIO + "/diktoryi/inostrannye-diktor-golosa/polish-diktor-renata-wojciechowska.html", "html"),
    ("studio_old_profile_2", STUDIO + "/diktoryi/muzhskie-diktor-golosa/russian-diktor-aleksey-lyapunov.html", "html"),
    ("studio_empty_child_en", STUDIO + "/diktoryi/filter/language-english/detskie-golosa.html", "html"),
    ("studio_empty_character_en", STUDIO + "/diktoryi/filter/language-english/characters.html", "html"),
    ("studio_alias_child_ru", STUDIO + "/diktoryi/filter/language-russian/detskie-golosa.html", "html"),
    ("studio_child_ru", STUDIO + "/diktoryi/filter/detskie-golosa.html", "html"),
    ("studio_alias_character_ru", STUDIO + "/diktoryi/filter/language-russian/characters.html", "html"),
    ("studio_character_ru", STUDIO + "/diktoryi/filter/characters.html", "html"),
    ("pages_home", PAGES + "/", "html"),
    ("pages_robots", PAGES + "/robots.txt", "project_robots"),
    ("pages_origin_robots", PAGES_ORIGIN + "/robots.txt", "pages_origin_robots"),
    ("pages_llms", PAGES + "/llms.txt", "text"),
    ("pages_sitemap", PAGES + "/geo/sitemap.xml", "xml"),
)
MAX_BYTES = 2 * 1024 * 1024
MAX_REDIRECTS = 3
REDIRECT = {301, 302, 303, 307, 308}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def allowed(url, source):
    a, b = urlsplit(url), urlsplit(source)
    return (a.scheme == "https" and a.netloc == b.netloc
            and not a.username and not a.password and not a.query
            and not a.fragment
            and (b.netloc != urlsplit(PAGES).netloc
                 or (a.path == "/robots.txt" if b.path == "/robots.txt"
                     else a.path.startswith(urlsplit(PAGES).path + "/"))))


class PageHead(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.canonicals = []
        self.robots = []
        self.title = False

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "link" and "canonical" in (d.get("rel") or "").lower().split():
            self.canonicals.append(d.get("href") or "")
        if tag == "meta" and (d.get("name") or "").lower() in {"robots", "googlebot"}:
            self.robots.append({"name": d["name"], "content": d.get("content")})
        if tag == "title":
            self.title = True


def safe_header(value):
    return str(value or "")[:512]


SEARCH_TOKENS = ("OAI-SearchBot", "Claude-SearchBot", "PerplexityBot",
                 "MistralAI-Index", "Googlebot", "Bingbot", "Yandex")
# User-triggered agents and training tokens are separate observations, not search scores.
POLICY_TOKENS = SEARCH_TOKENS + ("ChatGPT-User", "Claude-User", "Perplexity-User",
                               "MistralAI-User", "GPTBot", "ClaudeBot")
PUBLIC_PATHS = ("/", "/faq.html", "/perevodchiki/",
                "/audio/golosovoe-privetstvie-menu-ivr.html", "/feedbacks.html",
                "/llms.txt", "/sitemap.xml", "/robots.txt")
# Synthetic paths are NEVER requested. They are only evaluated against policy text.
SYNTHETIC_PATHS = ("/uploads/demos/observer-example.mp3",
                   "/invoices/observer-example",
                   "/chat/observer-example",
                   "/audioplus/order/observer-example",
                   "/faq.html?observer=1")


def parse_groups(text):
    groups, agents, rules, saw_rule = [], [], [], False
    for line in text.splitlines():
        field, sep, value = line.split("#", 1)[0].partition(":")
        if not sep:
            continue
        field, value = field.strip().lower(), value.strip()
        if field == "user-agent":
            if saw_rule:
                groups.append((agents, rules))
                agents, rules, saw_rule = [], [], False
            if value:
                agents.append(value.lower())
        elif field in {"allow", "disallow"} and agents:
            saw_rule = True
            if value:
                rules.append((field, value))
    if agents:
        groups.append((agents, rules))
    return groups


def policy_for(groups, token, path):
    # Scoped ASCII path model: exact product tokens and wildcard fallback only.
    # Unknown on ambiguous agent syntax, percent encodings, or unsupported rules.
    if path == "/robots.txt":
        return "ALLOW_IMPLICIT_ROBOTS"
    token = token.lower()
    exact = [r for a, r in groups if token in a]
    fallback = [r for a, r in groups if "*" in a]
    if any(a != "*" and a != token and
           (token.startswith(a.rstrip("*")) or a.rstrip("*").startswith(token))
           and ("*" in a or "/" in a)
           for agents, _ in groups for a in agents):
        return "UNKNOWN_AGENT_SYNTAX"
    selected = exact or fallback
    matches = []
    for rules in selected:
        for field, rule in rules:
            if (not rule.isascii() or "%" in rule or
                    not rule.startswith(("/", "*")) or "$" in rule[:-1]):
                return "UNKNOWN_RULE_SYNTAX"
            pattern = rule[:-1] if rule.endswith("$") else rule
            pattern = re.escape(pattern).replace(r"\*", ".*")
            if rule.endswith("$"):
                pattern += "$"
            if re.match(pattern, path):
                matches.append((len(rule), field == "allow"))
    if not matches:
        return "ALLOW_NO_MATCH"
    return "ALLOW_RULE" if max(matches)[1] else "DISALLOW_RULE"


def robots_matrix(text, *, public_paths=PUBLIC_PATHS, synthetic_paths=SYNTHETIC_PATHS):
    groups = parse_groups(text)
    if not groups:
        return {"status": "UNKNOWN_NO_PARSED_GROUPS"}
    return {"status": "SCOPED_ASCII_RULE_MODEL_NOT_CRAWLER_ACCESS",
            "model": "exact token groups merged; wildcard fallback; longest rule; allow tie",
            "search_tokens": list(SEARCH_TOKENS),
            "public_paths": list(public_paths),
            "synthetic_paths_not_requested": list(synthetic_paths),
            "tokens": {token: {"group": "EXACT" if any(token.lower() in a for a, _ in groups)
                               else "WILDCARD_OR_NONE",
                               "public": [policy_for(groups, token, p) for p in public_paths],
                               "synthetic": [policy_for(groups, token, p) for p in synthetic_paths]}
                       for token in POLICY_TOKENS}}


def analyze(kind, data, complete):
    # All markers are observations, not validity / indexability verdicts.
    text = data.decode("utf-8-sig", errors="replace")
    if kind == "html":
        p = PageHead()
        p.feed(text)
        return {"canonical_hrefs": p.canonicals[:8], "robots_meta": p.robots[:8],
                "title_tag_observed": p.title,
                "faq_heading_literal_observed": "часто задаваемые вопросы" in text.lower(),
                "brand_literal_observed": "Аудио-Реклама•ru" in text}
    if kind in {"robots", "project_robots", "pages_origin_robots"}:
        if kind == "project_robots":
            policy = {"status": "PROJECT_SUBPATH_FILE_NOT_ORIGIN_ROBOTS"}
        elif not complete:
            policy = {"status": "UNKNOWN_TRUNCATED"}
        elif kind == "pages_origin_robots":
            prefix = urlsplit(PAGES).path
            paths = tuple(prefix + p for p in ("/", "/llms.txt", "/geo/sitemap.xml", "/robots.txt"))
            policy = robots_matrix(text, public_paths=paths + ("/robots.txt",),
                                   synthetic_paths=())
        else:
            policy = robots_matrix(text)
        return {"user_agent_lines": len(re.findall(r"(?im)^\s*user-agent\s*:", text)),
                "sitemap_lines": [line.strip()[:512] for line in text.splitlines()
                                  if re.match(r"(?i)^\s*sitemap\s*:", line)][:16],
                "policy_matrix": policy}
    if kind == "text":
        return {"brand_literal_observed": "Аудио-Реклама•ru" in text,
                "repository_public_review_locator_observed":
                    "PUBLIC_SOURCE_QUERY_REVIEW" in text}
    if kind == "xml":
        if not complete:
            return {"xml_status": "TRUNCATED_NOT_PARSED"}
        try:
            root = ElementTree.fromstring(data)
        except ElementTree.ParseError:
            return {"xml_status": "NOT_WELL_FORMED"}
        tag = root.tag.rsplit("}", 1)[-1]
        loc = [x.text.strip() for x in root.iter()
               if x.tag.rsplit("}", 1)[-1] == "loc" and x.text and x.text.strip()]
        return {"xml_status": "WELL_FORMED", "root_tag": tag, "loc_count": len(loc),
                "unique_loc_count": len(set(loc)), "not_a_sitemap_index_expansion": True,
                "loc_sha256_sorted": sorted(sha256(u.encode("utf-8")).hexdigest()
                                            for u in set(loc)) if tag == "urlset" else [],
                "loc_identity": "EXACT_XML_DECODED_TRIMMED_TEXT_UTF8"}
    return {}


def observe(target, *, opener=None):
    ident, source, kind = target
    started = datetime.now(timezone.utc).isoformat()
    result = {"id": ident, "requested_url": source, "kind": kind,
              "started_utc": started, "redirects": [],
              "http_status": None, "transport": "NOT_COMPLETED"}
    opener = opener or build_opener(NoRedirect())
    current = source
    for _ in range(MAX_REDIRECTS + 1):
        try:
            request = Request(current, headers={
                "User-Agent": "PublicSurfaceObserver/1.0 (read-only HTTP verification)",
                "Accept": "*/*", "Accept-Encoding": "identity"}, method="GET")
            try:
                response = opener.open(request, timeout=10)
            except HTTPError as exc:
                response = exc
            with response:
                status = response.code
                result.update(http_status=status, final_requested_url=current,
                              transport="HTTP_RESPONSE_OBSERVED",
                              content_type=safe_header(response.headers.get("Content-Type")),
                              x_robots_tag=safe_header(response.headers.get("X-Robots-Tag")))
                if status in REDIRECT:
                    destination = urljoin(current, response.headers.get("Location", ""))
                    accepted = bool(response.headers.get("Location")) and allowed(destination, source)
                    result["redirects"].append({"status": status, "followed": accepted and
                                                len(result["redirects"]) < MAX_REDIRECTS})
                    if not result["redirects"][-1]["followed"]:
                        result["transport"] = "REDIRECT_NOT_FOLLOWED"
                        return result
                    current = destination
                    result["http_status"] = None
                    continue
                try:
                    raw = response.read(MAX_BYTES + 1)
                except (OSError, TimeoutError) as exc:
                    result.update(body_status="BODY_READ_ERROR", error_type=type(exc).__name__)
                    return result
                complete = len(raw) <= MAX_BYTES
                data = raw[:MAX_BYTES]
                result.update(body_status="COMPLETE_READ" if complete else "TRUNCATED_PREFIX",
                              captured_bytes=len(data), captured_sha256=sha256(data).hexdigest(),
                              markers=analyze(kind, data, complete) if status == 200 else {})
                return result
        except (URLError, OSError, TimeoutError, ValueError) as exc:
            result.update(transport="NO_HTTP_RESPONSE", error_type=type(exc).__name__)
            return result
    return result


def main():
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(observe, TARGETS))
    print(json.dumps({"schema": "public-surface-http-observation/1",
                      "observation_utc": datetime.now(timezone.utc).isoformat(),
                      "runner_commit": os.environ.get("GITHUB_SHA"),
                      "runner_run_id": os.environ.get("GITHUB_RUN_ID"),
                      "vantage": "HTTP_RUNNER_LOCATION_NOT_ATTESTED",
                      "method": "ORDINARY_GET_NOT_AI_CRAWLER",
                      "indexability": "NOT_MEASURED",
                      "ai_visibility": "NOT_MEASURED",
                      "rows": rows}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
