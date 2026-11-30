"""Read-only, private-source-safe candidate scan, not authorship inference."""
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = ROOT / "knowledge/DZEN_20261126_V2_SOURCE_BRIDGE.v1.json"
PATTERNS = {
    "BYLINE_OR_ROLE_LABEL": re.compile(r"^\s*(?:автор(?: статьи| текста)?|дикторы?|звукорежисс[её]р|режисс[её]р|композитор|переводчик|перевод|сценарий|сценарист|монтаж|продюсер|менеджер|voice(?:over)?|translator|author)\s*:", re.I),
    "COPYRIGHT_OR_QUOTE": re.compile(r"©|copyright", re.I),
    "NARRATIVE_CREDIT_CANDIDATE": re.compile(r"озвучено|переведено|подготовили|с участием|озвучивали|работал[аи]? над|другие статьи автора|диктор[а-яё]*\s+[А-ЯЁ]", re.I),
}

def blob_sha(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()

def scan_one(data, expected):
    if blob_sha(data) != expected:
        raise ValueError("archive blob mismatch")
    lines = data.decode("utf-8").splitlines()
    if not lines or lines[0] != "---":
        raise ValueError("missing frontmatter")
    try:
        start = lines.index("---", 1) + 1
    except ValueError as exc:
        raise ValueError("unclosed frontmatter") from exc
    return [{"line": i + 1, "kind": k} for i in range(start, len(lines))
            if not lines[i].lstrip().startswith("![")
            for k, pattern in PATTERNS.items() if pattern.search(lines[i])]

def scan(root, bridge):
    posts = [p for p in bridge["posts"] if p["type"] == "article"]
    if len(posts) != 153 or len({p["post_id"] for p in posts}) != len(posts):
        raise ValueError("archive inventory mismatch")
    root = root.resolve()
    rows = []
    for p in posts:
        path = (root / p["archived_markdown_path"]).resolve()
        if not path.is_relative_to(root):
            raise ValueError("unsafe archive path")
        rows.append({"post_id": p["post_id"], "candidates": scan_one(
            path.read_bytes(), p["archived_blob_sha"])})
    return {"articles_scanned": len(rows), "review_status": "MACHINE_CANDIDATES_ONLY",
            "source_commit": bridge["source_commit_sha"], "articles": rows}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-root", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(scan(args.archive_root, json.loads(BRIDGE.read_text(encoding="utf-8"))),
                     ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
