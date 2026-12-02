"""Frozen first temporal observation; scoped retrieval without claims of tempo or quality."""
import hashlib
import json
import math
from copy import deepcopy
try:
    from . import music_portfolio_context as music
except ImportError:
    import music_portfolio_context as music

LEDGER="knowledge/STUDIO_MUSIC_TEMPORAL_OBSERVATION.v1.json"
BLOB="79a2e66660aed74e7a1a4525b88252eb1b0f3985"
SOURCE=json.loads(r'''{"repository":"AudioReclamaRu/sonic-infrastructure-report","pr":231,"pr_head":"f02c974e09eb3338ab741ebed270dc361de76de4","checkout_sha":"d4b0d52c163288fba7e5d06fa28ecd0c39df4fa1","workflow_run_id":46861802366,"job_id":143392751027,"run_url":"https://github.com/AudioReclamaRu/sonic-infrastructure-report/actions/runs/46861802366","original_observation_blob":"1ed3eaa7b18269ff9545e3ad860e75c5c880a94c","extraction":"EXACT_TEMPORAL_ROW_AND_SUMMARY_JSON_FROM_SUCCESSFUL_JOB"}''')
POLICY=json.loads(r'''{"scope":"HISTORICAL_HASH_BOUND_MIXTURE_MEASUREMENT","verified_bpm":false,"artistic_sections_verified":false,"rights_verified":false,"quality_approved":false,"human_listening":false,"raw_audio_retained":false,"recognition_measured":false,"publication_allowed":false,"new_named_cases":0,"independent_client_acceptance_verified":false}''')
SUMMARY=json.loads(r'''{"artistic_sections_verified":false,"checkout_sha":"d4b0d52c163288fba7e5d06fa28ecd0c39df4fa1","hash_bound_measured":16,"human_listening":false,"missing":0,"parameters":{"bands_hz_half_open":{"high":[2000,8001],"low":[40,250],"mid":[250,2000]},"energy_segments":10,"frame_samples":1024,"hop_samples":160,"max_reported_candidates":3,"pulse_lag_frames":[30,100],"pulse_min_duration_s":8,"pulse_min_score":0.2,"sample_rate_hz":16000,"source_run":46770109932,"window_seconds":20},"quality_approved":false,"raw_audio_retained":false,"rights_verified":false,"schema":"studio-music-temporal-observation/1","site_publication":"NOT_AUTHORIZED","targets":16,"verified_bpm":false,"workflow_run_id":"46861802366"}''')

def require(ok,message):
    if not ok:
        raise ValueError(message)

def canonical(v):
    if v is None or type(v) in (str,bool):
        return json.dumps(v,ensure_ascii=False,separators=(",",":"))
    if type(v) is int:
        return str(v)
    if type(v) is float:
        require(math.isfinite(v),"nonfinite historical metric")
        return "0" if v==0 else format(v,".6f").rstrip("0").rstrip(".")
    if type(v) is list:
        return "["+",".join(canonical(x) for x in v)+"]"
    if type(v) is dict:
        return "{"+",".join(canonical(k)+":"+canonical(v[k]) for k in sorted(v))+"}"
    raise ValueError("invalid historical metric type")

def validate(doc,snapshot):
    raw=(canonical(doc)+"\n").encode("utf-8")
    # Git blob object ID of the exact committed, canonicalized log extraction.
    actual=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()
    require(actual==BLOB,"temporal historical observation drift")
    require(doc["schema"]=="studio-kb/music-temporal-observation/1" and doc["source"]==SOURCE
            and doc["policy"]==POLICY and doc["summary"]==SUMMARY,
            "temporal provenance or policy drift")
    original=snapshot["rows"]
    require(len(original)==len(doc["rows"])==16 and snapshot["source"]["workflow_run_id"]==46770109932,
            "temporal original scope drift")
    for row,orig in zip(doc["rows"],original):
        require(row["id"]==orig["id"] and row["status"]=="MEASURED"
                and row["expected_sha256"]==orig["sha256"]
                and row["attempts"]==[{"http_status":200,"body_status":"COMPLETE_READ","sha256":orig["sha256"]}]
                and abs(row["metrics"]["decoded_seconds_resampled"]-orig["signal"]["decoded_seconds"])<0.1
                and row["metrics"]["pulse_is_not_verified_tempo"] is True
                and row["metrics"]["energy_is_not_artistic_dramaturgy"] is True,
                "temporal original identity drift")
    return doc,{x["id"]:x for x in original}

def packet(ids,validated):
    doc,original=validated
    summaries={x["id"]:x for x in doc["derived"]["record_summaries"]}
    rows={x["id"]:x for x in doc["rows"]}
    records=[]
    for ident in ids:
        x=original[ident]
        records.append(dict(deepcopy(summaries[ident]),archived_label=x["archived_label"],
            url=x["url"],sha256=x["sha256"],source_context=x["source_context"],
            relative_energy_deciles_db=[d["relative_mean_square_db"] for d in rows[ident]["metrics"]["equal_duration_deciles"]],
            historical_observation_only=True))
    return {"status":"HISTORICAL_TEMPORAL_MIXTURE_CONTEXT" if records else "NO_MAPPED_TEMPORAL_CONTEXT",
            "source":LEDGER if records else None,"workflow_run_id":SOURCE["workflow_run_id"] if records else None,
            "records":records,"verified_tempo":None,"artistic_sections_verified":False,
            "recognition_measured":False,"rights_verified":False,"quality_approved":False,
            "independent_proof_of_answer":False,"publication_allowed":False}

def for_task(task,validated):
    if task["id"] not in music.TASKS:
        return packet((),validated)
    ids,cases=music.TASKS[task["id"]]
    require(tuple(task["case_ids"])==cases,"temporal task case boundary drift")
    return packet(ids,validated)

def for_query(query_id,validated):
    return packet(music.CAAS if query_id in music.QUERIES else (),validated)
