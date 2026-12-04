"""Frozen selected waveform diagnostic; negative screen is not source identity."""
import hashlib
import json
from copy import deepcopy
try:
    from .music_temporal_context import canonical, require
except ImportError:
    from music_temporal_context import canonical, require

LEDGER="knowledge/STUDIO_MUSIC_RECURRENCE_WAVEFORM_OBSERVATION.v1.json"
BLOB="64dd9c5fa6bc71e278553b4a0720646e041875a8"
SOURCE=json.loads(r'''{"repository":"AudioReclamaRu/sonic-infrastructure-report","pr":233,"pr_head":"7061b8ff8508e1936d76bd241803d4acd62e35b8","checkout_sha":"2df35f873d4b3b00d4f7f9d1d402755d020e8915","workflow_run_id":46870506856,"job_id":143423104158,"run_url":"https://github.com/AudioReclamaRu/sonic-infrastructure-report/actions/runs/46870506856","recurrence_observation_blob":"b7ea24c8045197931af00be4c3af3420bea4e3c0","extraction":"EXACT_WAVEFORM_REPEAT_ROW_AND_SUMMARY_JSON_FROM_SUCCESSFUL_JOB"}''')
SUMMARY=json.loads(r'''{"checkout_sha":"2df35f873d4b3b00d4f7f9d1d402755d020e8915","hash_bound_measured":2,"human_listening":false,"melody_identity_established":false,"musical_sections_verified":false,"parameters":{"chunk_seconds":2,"control_lag_samples_relative_to_fit":[-8000,-4000,-2000,2000,4000,8000],"fit_lag_samples":400,"fit_on_first_chunk_only":true,"holdout_chunks":3,"minimum_channel_rms":0.0032,"minimum_margin_over_control_max":0.15,"minimum_positive_correlation":0.95,"post_selection_exploratory":true,"sample_rate_hz":8000,"source_ledger_blob":"b7ea24c8045197931af00be4c3af3420bea4e3c0","source_run":46869403688},"quality_approved":false,"raw_audio_retained":false,"rights_verified":false,"schema":"studio-selected-recurrence-waveform/1","selected_pairs":10,"site_publication":"NOT_AUTHORIZED","statistical_significance_established":false,"stem_identity_verified":false,"targets":2,"workflow_run_id":"46870506856"}''')
POLICY=json.loads(r'''{"scope":"POST_SELECTION_EXPLORATORY_MIXTURE_DIAGNOSTIC","same_recording_verified":false,"different_recording_verified":false,"stem_identity_verified":false,"melody_identity_established":false,"musical_sections_verified":false,"statistical_significance_established":false,"rights_verified":false,"quality_approved":false,"human_listening":false,"raw_audio_retained":false,"recognition_measured":false,"publication_allowed":false,"new_named_cases":0}''')

def validate(doc,prior):
    raw=(canonical(doc)+"\n").encode("utf-8")
    require(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()==BLOB,
            "waveform recurrence historical observation drift")
    require(doc["schema"]=="studio-kb/music-recurrence-waveform-observation/1"
            and doc["source"]==SOURCE and doc["summary"]==SUMMARY and doc["policy"]==POLICY,
            "waveform recurrence provenance or policy drift")
    selected=[x for x in prior["rows"] if x["metrics"]["candidate_count"]>0]
    require(len(selected)==len(doc["rows"])==2 and prior["source"]["workflow_run_id"]==46869403688,
            "waveform selection source drift")
    for row,p in zip(doc["rows"],selected):
        require(row["id"]==p["id"] and row["status"]=="MEASURED"
                and row["expected_sha256"]==p["expected_sha256"]
                and row["attempts"]==[{"body_status":"COMPLETE_READ","http_status":200,"sha256":p["expected_sha256"]}]
                and len(row["pairs"])==len(p["metrics"]["candidates"])==5,
                "waveform selected input drift")
        for a,b in zip(row["pairs"],p["metrics"]["candidates"]):
            require((a["a_start_s"],a["b_start_s"])==(b["a_start_s"],b["b_start_s"])
                    and a["candidate"] is False and a["status"]=="NO_CANDIDATE_AT_SCREEN"
                    and abs(a["fit"]["lag_samples"])<=400 and len(a["holdouts"])==3
                    and all(q["chunk"]==k and q["control_count"]==6 and q["hit"] is False
                            for k,q in enumerate(a["holdouts"],1)),"waveform holdout drift")
    return doc

def packet(ids,doc):
    rows=[deepcopy(x) for x in doc["derived"]["record_summaries"] if x["id"] in ids]
    return {"status":"HISTORICAL_SELECTED_WAVEFORM_CONTEXT" if rows else "NO_MAPPED_SELECTED_WAVEFORM_CONTEXT",
            "source":LEDGER if rows else None,"workflow_run_id":SOURCE["workflow_run_id"] if rows else None,
            "records":rows,"same_recording_verified":False,"different_recording_verified":False,
            "melody_identity_established":False,"musical_sections_verified":False,
            "independent_proof_of_answer":False,"publication_allowed":False}
