"""Fixed public catalogue observations; no CMS, private route, or release acceptance."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener
from xml.etree import ElementTree

from tools.public_surface_probe import STUDIO, MAX_BYTES, NoRedirect, PageHead

BASELINE_SHA256 = "2684c609b1610b90fad8601520e97076881d47d557130ac45c9fe7493868b6b8"
# Every address was already in the public 874-URL sitemap. No unpublished candidates.
TARGETS = (
    ("/diktoryi/filter/language-afrikaans/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-albanian/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-albanian/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-albanian/zhenskie-diktor-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-arabic/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-arabic/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-armenian/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-armenian/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-azerbaijan/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-azerbaijan/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-belorussian/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-belorussian/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-belorussian/zhenskie-diktor-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-bosnian/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-bulgarian/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-bulgarian/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-burmese/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-chinese/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-chinese/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-croatian/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-croatian/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-czech/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-czech/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-dutch/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-dutch/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-english/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-english/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-estonian/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-estonian/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-estonian/muzhskie-diktor-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-finnish/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-finnish/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-french/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-french/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-georgian/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-georgian/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-german/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-german/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-greek/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-greek/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-hebrew/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-hebrew/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-hebrew/zhenskie-diktor-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-hindi/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-hindi/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-hungarian/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-hungarian/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-hungarian/muzhskie-diktor-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-indonesian/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-indonesian/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-italian/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-italian/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-japanese/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-japanese/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-kazakh/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-kazakh/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-kyrgyz/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-kyrgyz/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-latvian/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-latvian/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-lithuanian/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-lithuanian/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-moldavian/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-moldavian/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-moldavian/zhenskie-diktor-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-norwegian/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-norwegian/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-norwegian/muzhskie-diktor-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-polish/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-polish/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-portuguese/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-portuguese/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-romanian/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-romanian/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-russian/characters.html", "alias_observation"),
    ("/diktoryi/filter/language-russian/detskie-golosa.html", "alias_observation"),
    ("/diktoryi/filter/language-russian/muzhskie-diktor-golosa.html", "alias_observation"),
    ("/diktoryi/filter/language-russian/zhenskie-diktor-golosa.html", "alias_observation"),
    ("/diktoryi/filter/language-serbian/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-serbian/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-slovenian/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-slovenian/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-slovenian/zhenskie-diktor-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-spanish/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-spanish/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-swedish/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-swedish/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-tagalog/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-tagalog/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-tagalog/muzhskie-diktor-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-tajik/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-tajik/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-turkish/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-turkish/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-turkmenian/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-turkmenian/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-turkmenian/zhenskie-diktor-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-ukrainian/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-ukrainian/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-urdu/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-urdu/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-urdu/zhenskie-diktor-golosa.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-uzbek/characters.html", "prior_zero_marker"),
    ("/diktoryi/filter/language-uzbek/detskie-golosa.html", "prior_zero_marker"),
    ("/diktoryi/inostrannye-diktor-golosa/polish-diktor-renata-wojciechowska.html", "prior_404_observation"),
    ("/diktoryi/muzhskie-diktor-golosa/russian-diktor-aleksey-lyapunov.html", "prior_404_observation"),
    ("/diktoryi/filter/characters.html", "alias_control"),
    ("/diktoryi/filter/detskie-golosa.html", "alias_control"),
    ("/diktoryi/filter/muzhskie-diktor-golosa.html", "alias_control"),
    ("/diktoryi/filter/zhenskie-diktor-golosa.html", "alias_control"),
)
COHORTS = {"prior_zero_marker": 100, "alias_observation": 4,
           "prior_404_observation": 2, "alias_control": 4}
PATH = re.compile(r"/diktoryi/(?:filter/(?:language-[a-z-]+/)?[a-z-]+|(?:inostrannye-diktor-golosa|muzhskie-diktor-golosa)/[a-z-]+)\.html")
PROFILE = re.compile(r"/diktoryi/(?:muzhskie|zhenskie|inostrannye)-diktor-golosa/[a-z0-9-]+\.html")


def validate_targets():
    if (Counter(c for _, c in TARGETS) != COHORTS
            or len(set(p for p, _ in TARGETS)) != 110
            or not all(PATH.fullmatch(p) for p, _ in TARGETS)):
        raise ValueError("fixed scope drift")
    controls = {p for p, c in TARGETS if c == "alias_control"}
    if controls != {p.replace("/language-russian/", "/")
                    for p, c in TARGETS if c == "alias_observation"}:
        raise ValueError("alias control drift")


class Catalogue(PageHead):
    def __init__(self):
        super().__init__()
        self.counts = []
        self.empty_styles = []
        self.profile_paths = set()

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        d = dict(attrs)
        if tag == "input" and d.get("name") == "found_speakers_count":
            val = d.get("value") or ""
            self.counts.append(int(val) if d.get("type") == "hidden"
                               and re.fullmatch(r"[0-9]{1,6}", val) else None)
        if tag == "div" and d.get("id") == "speaker-not-found":
            displays = [m.group(1).lower() for m in re.finditer(
                r"(?:^|;)\s*display\s*:\s*([a-z]+)\s*(?=;|$)",
                d.get("style") or "", re.I)]
            self.empty_styles.append(displays[0] if len(displays) == 1
                                     and displays[0] in {"block", "none"} else None)
        if tag == "a":
            possible = [d.get("data-name-link")]
            if (d.get("aria-label") or "").startswith("Профиль диктора "):
                possible.append(d.get("href"))
            for path in possible:
                if isinstance(path, str) and PROFILE.fullmatch(path):
                    self.profile_paths.add(path)


def extract(raw, complete):
    if not complete:
        return {"marker_status": "UNKNOWN_TRUNCATED", "displayed_count": None}
    p = Catalogue()
    p.feed(raw.decode("utf-8-sig", errors="replace"))
    p.close()
    n = p.counts[0] if len(p.counts) == 1 else None
    style = p.empty_styles[0] if len(p.empty_styles) == 1 else None
    if n is None or style is None:
        status = "UNKNOWN_MISSING_OR_AMBIGUOUS_MARKERS"
    elif n == 0 and style == "block" and not p.profile_paths:
        status = "ZERO_AND_EMPTY_BLOCK"
    elif n > 0 and style == "none":
        status = ("POSITIVE_AND_HIDDEN_EMPTY_BLOCK" if len(p.profile_paths) <= n
                  else "UNKNOWN_CONTRADICTORY_MARKERS")
    else:
        status = "UNKNOWN_CONTRADICTORY_MARKERS"
    return {"marker_status": status, "displayed_count": n,
            "empty_inline_display": style, "counter_elements": len(p.counts),
            "empty_block_elements": len(p.empty_styles),
            "profile_link_count": len(p.profile_paths),
            "profile_set_sha256": sha256("\n".join(sorted(p.profile_paths)).encode()).hexdigest(),
            "canonical_hrefs": p.canonicals[:8], "robots_meta": p.robots[:8]}


def get(path, *, opener=None):
    if path != "/sitemap.xml" and path not in {p for p, _ in TARGETS}:
        raise ValueError("outside fixed public scope")
    result = {"path": path, "http_status": None, "transport": "NOT_COMPLETED"}
    opener = opener or build_opener(NoRedirect())
    try:
        req = Request(STUDIO + path, headers={"User-Agent": "PublicSurfaceObserver/1.0 (read-only HTTP verification)",
                      "Accept": "*/*", "Accept-Encoding": "identity"}, method="GET")
        try:
            response = opener.open(req, timeout=8)
        except HTTPError as exc:
            response = exc
        with response:
            result.update(http_status=response.code, transport="HTTP_RESPONSE_OBSERVED",
                          content_type=str(response.headers.get("Content-Type") or "")[:120],
                          x_robots_tag=str(response.headers.get("X-Robots-Tag") or "")[:120])
            # Never follow redirects, never query a Location or fetch media.
            if response.code != 200:
                return result, None
            try:
                raw = response.read(MAX_BYTES + 1)
            except (OSError, TimeoutError) as exc:
                result.update(body_status="BODY_READ_ERROR", error_type=type(exc).__name__)
                return result, None
            complete = len(raw) <= MAX_BYTES
            raw = raw[:MAX_BYTES]
            result.update(body_status="COMPLETE_READ" if complete else "TRUNCATED_PREFIX",
                          captured_sha256=sha256(raw).hexdigest(), captured_bytes=len(raw))
            return result, raw
    except (URLError, OSError, TimeoutError, ValueError) as exc:
        result.update(transport="NO_HTTP_RESPONSE", error_type=type(exc).__name__)
        return result, None


def baseline_matches(row, raw):
    if (row["http_status"] != 200 or row.get("body_status") != "COMPLETE_READ"
            or row.get("captured_sha256") != BASELINE_SHA256 or raw is None):
        return False
    try:
        root = ElementTree.fromstring(raw)
    except ElementTree.ParseError:
        return False
    if root.tag.rsplit("}", 1)[-1] != "urlset":
        return False
    loc = {x.text.strip() for x in root.iter() if x.tag.rsplit("}", 1)[-1] == "loc"
           and x.text and x.text.strip()}
    return len(loc) == 874 and all(STUDIO + p in loc for p, _ in TARGETS)


def observe(target):
    path, cohort = target
    r, raw = get(path)
    r["cohort"] = cohort
    if raw is not None and r["content_type"].split(";")[0].strip().lower() in {
            "text/html", "application/xhtml+xml"}:
        r["markers"] = extract(raw, r["body_status"] == "COMPLETE_READ")
    else:
        r["markers"] = {"marker_status": "UNKNOWN_NO_COMPLETE_HTML", "displayed_count": None}
    return r


def alias_comparisons(rows):
    by_path = {r["path"]: r for r in rows}
    pairs = []
    for path, c in TARGETS:
        if c != "alias_observation":
            continue
        control = path.replace("/language-russian/", "/")
        a, b = by_path.get(path, {}), by_path.get(control, {})
        x, y = a.get("markers", {}), b.get("markers", {})
        status = "UNKNOWN_NO_COMPARABLE_FIRST_PAGE"
        if (a.get("http_status") == b.get("http_status") == 200 and
                x.get("marker_status") == y.get("marker_status") ==
                "POSITIVE_AND_HIDDEN_EMPTY_BLOCK" and
                x.get("profile_link_count", 0) > 0 and y.get("profile_link_count", 0) > 0):
            status = ("MATCH_OBSERVED_FIRST_PAGE" if x["displayed_count"] == y["displayed_count"]
                      and x["profile_set_sha256"] == y["profile_set_sha256"]
                      else "DIFFERENT_OBSERVED_FIRST_PAGE")
        pairs.append({"alias": path, "control": control, "status": status,
                      "alias_count": x.get("displayed_count"), "control_count": y.get("displayed_count")})
    return pairs


def main():
    validate_targets()
    baseline, raw = get("/sitemap.xml")
    accepted = baseline_matches(baseline, raw)
    rows = []
    stopped = None
    if accepted:
        # Bounded batches; stop before next batch on rate limit or unavailable service.
        with ThreadPoolExecutor(max_workers=2) as pool:
            for start in range(0, len(TARGETS), 8):
                batch = list(pool.map(observe, TARGETS[start:start + 8]))
                rows.extend(batch)
                if any(r["http_status"] in {429, 503} for r in batch):
                    stopped = "HTTP_429_OR_503_STOP_BEFORE_NEXT_BATCH"
                    break
                if all(r["http_status"] is None for r in batch):
                    stopped = "NO_HTTP_RESPONSES_IN_BATCH_STOP"
                    break
    else:
        stopped = "PUBLIC_BASELINE_CHANGED_OR_UNAVAILABLE"
    completed = {r["path"] for r in rows}
    rows.extend({"path": p, "cohort": c, "http_status": None,
                 "transport": "NOT_REQUESTED_AFTER_GATE",
                 "markers": {"marker_status": "UNKNOWN_NOT_REQUESTED", "displayed_count": None}}
                for p, c in TARGETS if p not in completed)
    print(json.dumps({"schema": "fixed-public-catalog-observation/1",
                      "observation_utc": datetime.now(timezone.utc).isoformat(),
                      "runner_commit": os.environ.get("GITHUB_SHA"),
                      "runner_run_id": os.environ.get("GITHUB_RUN_ID"),
                      "baseline": baseline, "baseline_matched": accepted,
                      "stop_reason": stopped, "attempted": len(completed),
                      "cms_verified": False, "staging_verified": False,
                      "indexability": "NOT_MEASURED", "release_authorized": False,
                      "alias_comparisons": alias_comparisons(rows), "rows": rows},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
