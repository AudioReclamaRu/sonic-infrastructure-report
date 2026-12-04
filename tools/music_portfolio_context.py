"""Expose measured public music context only for related production briefs."""
from copy import deepcopy
from itertools import combinations
try:
    from .music_observation_snapshot import CAAS, SNAPSHOT, INVENTORY, RUN, validate as validate_snapshot
except ImportError:
    from music_observation_snapshot import CAAS, SNAPSHOT, INVENTORY, RUN, validate as validate_snapshot

COMPARISON = "knowledge/STUDIO_CAAS_WAVEFORM_COMPARISON.v1.json"
FILES = (SNAPSHOT, COMPARISON)
RUN2 = 46774328861
CHECKOUT = "4d1879159ee13e70e229429785948e8428d95683"
EXPECTED = [(23,0.185764),(23,0.28281),(23,0.087297),
            (45,0.160495),(45,0.105087),(24,0.077031)]
TASKS = {"corporate_song": (tuple("SRCMEDIA-%03d"%i for i in range(1,12)), ()),
         "jingle": (CAAS, ("CASE-025",)),
         "corporate_radio": (("SRCMEDIA-214",), ("CASE-026",))}
QUERIES = {"CQ-042", "CQ-043", "CQ-053"}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def validate(snapshot, comparison, inventory):
    rows=validate_snapshot(snapshot,inventory)
    source,report,derived,policy=(comparison[k] for k in ("source","report","derived","policy"))
    require(comparison["schema"]=="studio-kb/caas-waveform-observation/1"
            and comparison["existing_case_id"]=="CASE-025"
            and source["pr"]==224 and source["pr_head"]=="5675137161ad70caa562628718a0c27505ca8395"
            and source["workflow_run_id"]==RUN2 and source["job_id"]==143095728488
            and source["checkout_sha"]==report["checkout_sha"]==CHECKOUT
            and report["run_id"]==str(RUN2) and report["source_observation_run_id"]==RUN,
            "comparison provenance drift")
    require(report["parameters"]=={"hop_samples":4000,"lag_tolerance_samples":4,
             "method":"MONO_RESAMPLED_ZERO_MEAN_NORMALIZED_WAVEFORM_CORRELATION",
             "min_abs_correlation":0.95,"minimum_consistent_windows":3,"minimum_rms":0.0032,
             "rate_hz":8000,"reference_direction":"FIXED_ID_ORDER","window_samples":16000},
             "comparison method drift")
    inputs=report["inputs"]
    require(tuple(x["id"] for x in inputs)==CAAS
            and all(x["input_status"]=="HASH_BOUND_DECODED" and x["http_status"]==200
                and x["expected_sha256"]==x["observed_sha256"]==rows[x["id"]]["sha256"]
                and abs(x["decoded_seconds"]-rows[x["id"]]["signal"]["decoded_seconds"])<0.15
                for x in inputs), "comparison hash binding drift")
    pairs=report["pairs"]
    require([(x["reference"],x["other"]) for x in pairs]==list(combinations(CAAS,2))
            and [(x["tested_windows"],x["max_abs_correlation"]) for x in pairs]==EXPECTED
            and all(x["status"]=="NO_CANDIDATE_IN_TESTED_WINDOWS" and x["threshold_hits"]==0
                and x["longest_candidate"] is None for x in pairs), "comparison results drift")
    require(derived=={"pair_count":6,"reference_windows_tested":183,"threshold_hits":0,
                "aligned_candidates":0,"maximum_observed_abs_correlation":0.28281,"same_melody":None},
            "comparison musical relation promoted")
    require(all(report[k] is False for k in ("raw_media_retained","musical_identity_established",
                "melody_or_lyrics_transcribed","rights_verified","human_listening"))
            and report["site_publication"]=="NOT_AUTHORIZED"
            and policy["site_publication"]=="NOT_AUTHORIZED" and policy["ai_citations"] is None
            and all(policy[k] is False for k in ("musical_structure_verified","rights_verified",
                "current_capacity_verified","quality_approved","independent_client_acceptance_verified",
                "human_listening_performed")), "comparison scope promoted")
    return rows, comparison

def packet(ids, validated, include_comparison=False):
    rows,comparison=validated
    records=[]
    for ident in ids:
        x=rows[ident]
        records.append({"id":ident,"archived_label":x["archived_label"],
            "label_origin":x["label_origin"],"source_context":x["source_context"],
            "url":x["url"],"source_template":x["source_template"],"source_line":x["source_line"],
            "sha256":x["sha256"],"signal":deepcopy(x["signal"]),
            "observed_http_status":x["http_status"],"observed_decode_status":x["decode_status"],
            "workflow_run_id":RUN,"historical_observation_only":True,
            "rights_verified":False,"quality_approved":False,"current_availability_verified":False})
    return {"status":"HISTORICAL_MEASURED_MUSIC_CONTEXT" if records else "NO_MAPPED_MEASURED_MUSIC_CONTEXT",
            "source":SNAPSHOT if records else None,"records":records,
            "caas_waveform_comparison":deepcopy(comparison) if include_comparison else None,
            "new_named_client_cases":0,"independent_proof_of_answer":False,
            "musical_structure_verified":False,"brand_recognition_measured":False,
            "master_clipping_verified":False,"publication_allowed":False,"current_ai_citations":None}

def for_task(task, validated):
    if task["id"] not in TASKS:
        return packet((),validated)
    ids,cases=TASKS[task["id"]]
    require(tuple(task["case_ids"])==cases,"music context case boundary drift")
    return packet(ids,validated,task["id"]=="jingle")

def for_query(query_id, validated):
    return packet(CAAS if query_id in QUERIES else (),validated,query_id in QUERIES)
