#!/usr/bin/env python3
"""Regenerate the reviewed 136-CQ router only from its existing source packs.

--check is read-only and suitable for CI. --write changes a local JSON file,
never a website or GitHub remotely; review the diff before opening a PR.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
if str(PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(PACKAGE_ROOT))

from tools.check_agent_answer_router import (
    ROOT, ROUTER, QUERY, ANCHORS, PACKS, rebuild, check,
)


def construct(current: dict, questions: dict, anchors: dict, sources: dict) -> dict:
    entries,clusters,issues=rebuild(questions,anchors,sources)
    if issues:
        raise ValueError("; ".join(issues))
    data=dict(current)
    data["routes"]=entries
    data["cluster_coverage"]=clusters
    data["statistics"]={
        "query_count":len(entries),"cluster_count":len(clusters),
        "specific_draft_count":sum(x["specific"] for x in clusters),
        "anchor_only_count":sum(x["anchor_only"] for x in clusters),
        "ready_for_site_count":0,
        "real_query_volume_observations":0,
    }
    return data


def main(args: list[str] | None = None, root: Path = ROOT) -> int:
    p=argparse.ArgumentParser(description="Review-only CQ router rebuild")
    mode=p.add_mutually_exclusive_group()
    mode.add_argument("--check",action="store_true",help="verify exact reproducibility")
    mode.add_argument("--write",action="store_true",help="rewrite local JSON after source changes")
    options=p.parse_args(args)
    read=lambda rel: json.loads((root / rel).read_text(encoding="utf-8"))
    try:
        current=read(ROUTER)
        questions=read(QUERY)
        anchors=read(ANCHORS)
        sources={path:read(path) for path,_,_,_,_ in PACKS}
        expected=construct(current,questions,anchors,sources)
        issues=check(expected,questions,anchors,sources,root)
        if issues:
            print("FAIL: invalid regenerated router:",issues)
            return 1
        if not options.write:
            if current!=expected:
                print("FAIL: router drift; regenerate via --write then inspect the git diff.")
                return 1
            print("PASS: router reproducible from source packs; 136 routes, draft statuses preserved.")
            return 0
        target=root / ROUTER
        target.write_text(json.dumps(expected,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print("WROTE LOCAL JSON only:",target)
        print("Review source diffs and run full repo-integrity before committing.")
        return 0
    except (OSError,ValueError) as exc:
        print("FAIL:",exc)
        return 1


if __name__=="__main__":
    raise SystemExit(main())
