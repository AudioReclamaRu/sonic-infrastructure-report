#!/usr/bin/env python3
"""Add the studio's official entry links to the staged public Pages artifact."""
import argparse
from pathlib import Path
import re
from xml.etree import ElementTree

PREFIX = "https://audioreclamaru.github.io/sonic-infrastructure-report/geo/"
NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
BODY = re.compile(r"<body(?:\s[^>]*)?>", re.I)
LANG = re.compile(r'<html\b[^>]*\blang\s*=\s*["\']?([a-zA-Z-]+)', re.I)
MARKER = 'data-studio-contact-entry="1"'

def with_contacts(html):
    matches = list(BODY.finditer(html))
    if len(matches) != 1:
        raise ValueError("Expected exactly one body")
    m = matches[0]
    lang = LANG.search(html)
    en = bool(lang and lang[1].lower().split("-")[0] == "en")
    text = ("Contact the studio", "Official studio website", "Request form (Russian)") if en else (
        "Связаться со студией", "Официальный сайт студии", "Форма запроса")
    banner = (
        f'\n<nav {MARKER} aria-label="{text[0]}" '
        'style="box-sizing:border-box;max-width:980px;margin:0 auto 8px;padding:9px 16px;'
        'background:#f3f6f4;border-bottom:1px solid #d5dad3;color:#17221e;'
        'font:14px/1.6 system-ui,sans-serif;overflow-wrap:anywhere">'
        f'<strong>{text[1]}:</strong> '
        '<a style="color:#104c3c" href="https://www.audio-reclama.ru/">audio-reclama.ru</a> · '
        '<a style="color:#104c3c" href="mailto:start@audio-reclama.ru">start@audio-reclama.ru</a> · '
        '<a style="color:#104c3c;white-space:nowrap" href="tel:+78007004652">+7 800 700-46-52</a> · '
        f'<a style="color:#104c3c" href="https://www.audio-reclama.ru/online-zakaz.html">{text[2]}</a>'
        '</nav>\n'
    )
    if MARKER in html:
        if html.count(MARKER) != 1 or not html[m.end():].startswith(banner):
            raise ValueError("Unexpected or duplicate contact block")
        return html
    return html[:m.end()] + banner + html[m.end():]

def install(root):
    root = root.resolve()
    geo = (root / "geo").resolve()
    urls = [e.text for e in ElementTree.parse(geo / "sitemap.xml").iter(NS + "loc")]
    if not urls or len(set(urls)) != len(urls):
        raise ValueError("Expected a nonempty sitemap with unique URLs")
    staged = {}
    for url in urls:
        if not url or not url.startswith(PREFIX) or not url.endswith("/"):
            raise ValueError(f"Unexpected public URL: {url}")
        path = (geo / url[len(PREFIX):] / "index.html").resolve()
        if not path.is_relative_to(geo):
            raise ValueError(f"Page outside GEO: {url}")
        staged[path] = with_contacts(path.read_text(encoding="utf-8"))
    for path, html in staged.items():
        path.write_text(html, encoding="utf-8")
    return len(staged)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    print(f"Studio contact links added or verified on {install(parser.parse_args().site)} public pages")
