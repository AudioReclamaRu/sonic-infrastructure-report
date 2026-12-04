"""Frozen recurrence and relative energy support observation, not verified musical sections."""
import hashlib
import json
from copy import deepcopy
try:
    from . import music_portfolio_context as music
    from . import music_recurrence_waveform_context as waveform
    from .music_temporal_context import canonical, require
except ImportError:
    import music_portfolio_context as music
    import music_recurrence_waveform_context as waveform
    from music_temporal_context import canonical, require

LEDGER="knowledge/STUDIO_MUSIC_RECURRENCE_OBSERVATION.v1.json"
FILES=(LEDGER,waveform.LEDGER)
BLOB="b7ea24c8045197931af00be4c3af3420bea4e3c0"
SOURCE=json.loads(r'''{"repository":"AudioReclamaRu/sonic-infrastructure-report","pr":232,"pr_head":"c440606fd085a8e7472a9979ac70011e840564ac","checkout_sha":"34e6cdbcbbe87408e551b3fa1f0aac74163e8c9b","workflow_run_id":46869403688,"job_id":143419259433,"run_url":"https://github.com/AudioReclamaRu/sonic-infrastructure-report/actions/runs/46869403688","original_observation_blob":"1ed3eaa7b18269ff9545e3ad860e75c5c880a94c","temporal_observation_blob":"79a2e66660aed74e7a1a4525b88252eb1b0f3985","extraction":"EXACT_RECURRENCE_ROW_AND_SUMMARY_JSON_FROM_SUCCESSFUL_JOB"}''')
POLICY=json.loads(r'''{"scope":"HISTORICAL_HASH_BOUND_MIXTURE_MEASUREMENT","verified_silence":false,"musical_sections_verified":false,"melody_identity_established":false,"significance_established":false,"rights_verified":false,"quality_approved":false,"human_listening":false,"raw_audio_retained":false,"recognition_measured":false,"publication_allowed":false,"new_named_cases":0,"independent_client_acceptance_verified":false}''')
SUMMARY=json.loads(r'''{"checkout_sha":"34e6cdbcbbe87408e551b3fa1f0aac74163e8c9b","hash_bound_measured":16,"human_listening":false,"melody_identity_established":false,"missing":0,"musical_sections_verified":false,"parameters":{"alignment_search":false,"bin_frames":50,"bin_seconds":0.5,"control_quantile":0.95,"cyclic_control_count":15,"feature_source":"tools/music_rhythm_probe.py","low_energy_db":-30,"max_reported_candidates":5,"min_cosine_both":0.8,"min_cyclic_margin_both":0.15,"min_variation_db":0.5,"relative_reference_quantile":0.75,"source_temporal_run":46861802366,"window_bins":16,"window_seconds":8,"window_stride_seconds":8},"quality_approved":false,"raw_audio_retained":false,"rights_verified":false,"schema":"studio-music-recurrence-observation/1","significance_established":false,"site_publication":"NOT_AUTHORIZED","targets":16,"verified_silence":false,"workflow_run_id":"46869403688"}''')

def validate(doc,snapshot,temporal,waveform_doc):
    raw=(canonical(doc)+"\n").encode("utf-8")
    actual=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()
    require(actual==BLOB,"recurrence historical observation drift")
    require(doc["schema"]=="studio-kb/music-recurrence-observation/1" and doc["source"]==SOURCE
            and doc["policy"]==POLICY and doc["summary"]==SUMMARY,
            "recurrence provenance or policy drift")
    original=snapshot["rows"]
    prior=temporal["rows"]
    require(len(original)==len(prior)==len(doc["rows"])==16
            and snapshot["source"]["workflow_run_id"]==46770109932
            and temporal["source"]["workflow_run_id"]==46861802366,"recurrence source scope drift")
    for row,orig,t in zip(doc["rows"],original,prior):
        require(row["id"]==orig["id"]==t["id"] and row["status"]=="MEASURED"
                and row["expected_sha256"]==orig["sha256"]==t["expected_sha256"]
                and row["attempts"]==[{"http_status":200,"body_status":"COMPLETE_READ","sha256":orig["sha256"]}],
                "recurrence original identity drift")
        z=row["metrics"]; s=z["relative_energy_support"]; n=z["eligible_windows"]
        require(z["fixed_windows"]==n+z["low_support_windows"]+z["insufficient_variation_windows"]
                and z["tested_nonoverlap_pairs"]==n*(n-1)//2
                and len(z["candidates"])==min(z["candidate_count"],5)
                and s["bins"]==s["active_bins"]+s["low_energy_bins"]
                and s["low_energy_bins"]==2*(s["leading_low_energy_s"]+s["trailing_low_energy_s"])+s["interior_low_energy_bins"]
                and z["recurrence_is_not_verified_musical_section_identity"] is True
                and z["relative_low_energy_is_not_verified_silence"] is True,
                "recurrence support or interpretation drift")
    return doc,{x["id"]:x for x in original},waveform.validate(waveform_doc,doc)

def packet(ids,validated):
    doc,original,waveform_doc=validated
    rows={x["id"]:x for x in doc["rows"]}
    records=[]
    for ident in ids:
        x=original[ident]
        records.append(dict(deepcopy(rows[ident]["metrics"]),id=ident,archived_label=x["archived_label"],
            url=x["url"],sha256=x["sha256"],source_context=x["source_context"],historical_observation_only=True))
    chain=doc["derived"]["contiguous_retained_candidate_chain"]
    return {"status":"HISTORICAL_RECURRENCE_MIXTURE_CONTEXT" if records else "NO_MAPPED_RECURRENCE_CONTEXT",
            "source":LEDGER if records else None,"workflow_run_id":SOURCE["workflow_run_id"] if records else None,
            "records":records,"selected_waveform_followup":waveform.packet(ids,waveform_doc),
            "descriptive_candidate_chain":deepcopy(chain) if chain["id"] in ids else None,
            "verified_silence":False,"musical_sections_verified":False,"melody_identity_established":False,
            "significance_established":False,"recognition_measured":False,"rights_verified":False,
            "quality_approved":False,"independent_proof_of_answer":False,"publication_allowed":False}

def for_task(task,validated):
    if task["id"] not in music.TASKS:
        return packet((),validated)
    ids,cases=music.TASKS[task["id"]]
    require(tuple(task["case_ids"])==cases,"recurrence task case boundary drift")
    return packet(ids,validated)

def for_query(query_id,validated):
    return packet(music.CAAS if query_id in music.QUERIES else (),validated)
