"""Validate the frozen first direct public music measurement snapshot."""
import json
import math
import re
from pathlib import Path
try:
    from .public_music_probe import TARGETS, INVENTORY, duplicate_groups, source_targets
except ImportError:
    from public_music_probe import TARGETS, INVENTORY, duplicate_groups, source_targets

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = "knowledge/STUDIO_MUSIC_MEDIA_OBSERVATION.v1.json"
RUN = 46770109932
JOB = 143081094453
PR_HEAD = "69bee8c410971ddfda2ebdb6c7c46e921882d116"
CHECKOUT = "92c98bdf9a71d87e00e1eb81c67789383f430f34"
SOURCE_BLOB = "c6912c12bbbc37b9a637a44756304de695ffcb0f"
CAAS = ("SRCMEDIA-213","SRCMEDIA-215","SRCMEDIA-216","SRCMEDIA-217")

def require(ok, message):
    if not ok:
        raise ValueError(message)

def read(path):
    return json.loads((ROOT/path).read_text(encoding="utf-8"))

def validate(doc, inv):
    require(doc["schema"]=="studio-kb/music-media-observation/1", "schema drift")
    source, summary, rows, policy = (doc[k] for k in ("source","summary","rows","policy"))
    require(source["workflow_run_id"]==RUN and source["job_id"]==JOB
            and source["pr"]==223 and source["pr_head"]==PR_HEAD
            and source["checkout_sha"]==CHECKOUT and summary["checkout_sha"]==CHECKOUT
            and summary["workflow_run_id"]==str(RUN) and source["inventory_blob"]==SOURCE_BLOB
            and source["source_revision"]==inv["source"]["revision"]==summary["source_revision"],
            "measurement provenance drift")
    targets=source_targets(inv)
    require(len(rows)==len(targets)==16 and [x["id"] for x in rows]==[x["id"] for x in targets],
            "measured target set drift")
    for x,t in zip(rows,targets):
        require(all(x[k]==v for k,v in t.items()) and
                x["http_status"]==200 and x["body_status"]=="COMPLETE_READ"
                and x["decode_status"]=="FULL_DECODE_COMPLETED"
                and x["loudness_status"]=="ESTIMATES_RECORDED" and x["bytes"]>0
                and x["url"]=="https://www.audio-reclama.ru"+t["path"]
                and x["source_revision"]==source["source_revision"]
                and all(x[k] is False for k in ("authorship_verified","human_listening","quality_approved","rights_verified")),
                "row scope or target drift")
        s=x["signal"]
        require(s["codec"]=="mp3" and s["channels"]==2 and s["sample_rate_hz"]==44100
                and type(s["decoded_frames"]) is int and s["decoded_frames"]>0
                and abs(s["decoded_seconds"]-s["decoded_frames"]/44100)<1e-6
                and all(math.isfinite(s[k]) for k in ("integrated_lufs_estimate","true_peak_dbtp_estimate","loudness_range_lu_estimate"))
                and all(re.fullmatch(r"[a-f0-9]{64}",v) for v in (x["sha256"],s["decoded_pcm_s16le_sha256"])),
                "signal metric drift")
    for k in ("targets","http_200","complete_reads","full_decodes","finite_loudness_estimates"):
        require(summary[k]==16, "summary count drift")
    require(duplicate_groups(rows)=={"identical_http_body_groups":[],"identical_decoded_pcm_groups":[]}
            and all(summary[k]==[] for k in ("identical_http_body_groups","identical_decoded_pcm_groups")),
            "duplicate measurement drift")
    a=doc["derived"]
    require(a["total_bytes"]==sum(x["bytes"] for x in rows)==86865628
            and abs(a["total_decoded_seconds"]-sum(x["signal"]["decoded_seconds"] for x in rows))<1e-6
            and a["positive_true_peak_estimates"]==sum(x["signal"]["true_peak_dbtp_estimate"]>0 for x in rows)==14
            and a["all_stereo_44100"] is True, "derived totals drift")
    require(a["caas"]=={"existing_case_id":"CASE-025","sample_ids":list(CAAS),"distinct_body_hashes":4,
                       "distinct_s16le_hashes":4,"musical_relation":None}, "CAAS musical relation promoted")
    require(policy["scope"]=="HISTORICAL_PUBLIC_SAMPLE_BYTES_AND_SIGNAL_MEASUREMENT"
            and policy["site_publication"]=="NOT_AUTHORIZED" and policy["current_ai_citations"] is None
            and all(policy[k] is False for k in ("current_availability_guaranteed","independent_client_acceptance_verified",
                "human_listening_performed","musical_structure_verified","master_clipping_verified","rights_verified","raw_media_retained"))
            and all(summary[k] is False for k in ("raw_media_retained","human_listening_performed","musical_structure_measured","client_acceptance_measured")),
            "measurement promoted to quality, rights or musical structure")
    return {x["id"]:x for x in rows}

def load():
    return validate(read(SNAPSHOT), read(INVENTORY))

if __name__=="__main__":
    print(json.dumps({"validated_observations":len(load()),"workflow_run_id":RUN},allow_nan=False))
