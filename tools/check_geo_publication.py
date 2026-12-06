#!/usr/bin/env python3
"""Check the staged, public GEO surface before Pages upload. No network calls."""
import argparse
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree

BASE = "https://audioreclamaru.github.io/sonic-infrastructure-report/"
NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
ORIGIN = urlsplit(BASE)
GEO = ORIGIN.path + "geo/"


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.links, self.canonicals, self.payloads, self.ids = [], [], [], set()
        self.noindex = self.capture = False
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        if tag == "a":
            if a.get("name"):
                self.ids.add(a["name"])
            if a.get("href"):
                self.links.append(a["href"])
        if tag == "link" and "canonical" in (a.get("rel") or "").lower().split():
            self.canonicals.append(a.get("href"))
        if tag == "meta" and (a.get("name") or "").lower() in {"robots", "googlebot", "bingbot"}:
            directives = (a.get("content") or "").lower().replace(",", " ").split()
            self.noindex |= bool({"noindex", "none"} & set(directives))
        if tag == "script" and (a.get("type") or "").lower() == "application/ld+json":
            self.payloads.append("")
            self.capture = True

    def handle_data(self, data):
        if self.capture:
            self.payloads[-1] += data

    def handle_endtag(self, tag):
        if tag == "script":
            self.capture = False


def geo_path(url):
    p = urlsplit(url)
    return p.scheme == ORIGIN.scheme and p.netloc == ORIGIN.netloc and p.path.startswith(GEO)


def local_path(root, url):
    suffix = unquote(urlsplit(url).path[len(ORIGIN.path):])
    path = (root / suffix).resolve()
    if not path.is_relative_to(root / "geo"):
        raise ValueError(f"Outside staged GEO: {url}")
    return path / "index.html" if path.is_dir() else path


def verify(root):
    root = root.resolve()
    errors, cache, edges = [], {}, set()

    def page(path):
        if path not in cache:
            cache[path] = Page(path)
        return cache[path]

    urls = [(e.text or "").strip() for e in ElementTree.parse(root / "geo/sitemap.xml").iter(NS + "loc")]
    if not urls or len(set(urls)) != len(urls):
        errors.append("Sitemap is empty or contains duplicate URLs")
    for url in dict.fromkeys(urls):
        try:
            if not geo_path(url) or urlsplit(url).query or urlsplit(url).fragment:
                raise ValueError("Noncanonical sitemap URL")
            p = local_path(root, url)
            if not p.is_file():
                raise FileNotFoundError(p)
            h = page(p)
            if h.canonicals != [url]:
                errors.append(f"{url}: canonical does not match sitemap")
            if h.noindex:
                errors.append(f"{url}: noindex conflicts with sitemap")
            for payload in h.payloads:
                try:
                    json.loads(payload)
                except json.JSONDecodeError:
                    errors.append(f"{url}: invalid JSON-LD")
            for href in h.links:
                target = urljoin(url, href)
                if not geo_path(target):
                    continue
                edges.add(target)
                q = local_path(root, target)
                if not q.is_file():
                    errors.append(f"{url}: missing internal target {href}")
                    continue
                anchor = unquote(urlsplit(target).fragment)
                if anchor and q.suffix == ".html" and anchor not in page(q).ids:
                    errors.append(f"{url}: missing anchor {href}")
        except (OSError, ValueError) as e:
            errors.append(f"{url}: {e}")
    case_page = root / "geo/knowledge/case-studies/index.html"
    case_data = root / "geo/knowledge/case-studies.json"
    try:
        cases = json.loads(case_data.read_text(encoding="utf-8"))["cases"]
        ids = [row["id"].lower() for row in cases]
        actual = {value for value in page(case_page).ids if value.startswith("cs-")}
        if not ids or len(ids) != len(set(ids)) or set(ids) != actual:
            errors.append("Case registry HTML and JSON disagree")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        errors.append(f"Could not compare case registry HTML and JSON: {e}")
    return errors, len(urls), len(edges)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    args = parser.parse_args()
    errors, pages, links = verify(args.site)
    if errors:
        print("\n".join(sorted(set(errors))))
        return 1
    print(f"GEO publication gate passed: {pages} sitemap pages, {links} internal destinations")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
