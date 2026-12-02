
"""Local register diagnostic of a selected spatial candidate; no lead identity."""
import json
from copy import deepcopy

LEDGER="knowledge/STUDIO_CAAS_REGISTER_OBSERVATION.v1.json"
QUERIES={"CQ-042","CQ-043","CQ-053"}

EXPECTED_SOURCE=json.loads(r'''{"pr":230,"pr_head":"a536f159030edd0f3ca0abba187eab6d107e76ee","checkout_sha":"7563d263209572e74c105c2761c2f704a280f076","workflow_run_id":46856765390,"job_id":143375233646,"run_url":"https://github.com/AudioReclamaRu/sonic-infrastructure-report/actions/runs/46856765390","spatial_observation_blob":"82339dfa4ca303c9140ebda128cda06aae3f3be5","original_observation_blob":"1ed3eaa7b18269ff9545e3ad860e75c5c880a94c","extraction":"EXACT_CAAS_REGISTER_JSON_FROM_SUCCESSFUL_JOB"}''')
EXPECTED_PARAMETERS=json.loads(r'''{"alignment":{"a_start":9.25,"b_pitch_shift":-1,"b_start":8,"b_time_ratio":0.8,"bins":12},"alignment_search":false,"bands_midi_indices":{"HIGH_REGISTER":[84,95],"LOW_REGISTER":[36,59],"MID_REGISTER":[60,83]},"bin_seconds":0.25,"fft_samples":8192,"frame_samples":4096,"hop_samples":220,"min_band_fraction":0.03,"null":"ELEVEN_CYCLIC_SHIFTS_OF_ALIGNED_12_BIN_OTHER_SEQUENCE_DESCRIPTIVE_ONLY","pitch_max":97,"pitch_min":35,"score":"FIXED_ALIGNED_PER_BIN_CENTERED_COSINE","threshold_candidate":null,"views":["MID_SUM","CENTER_DOMINANT_MASK","SIDE_DIFFERENCE"]}''')
EXPECTED_VIEWS=json.loads(r'''[{"bands":[{"band":"LOW_REGISTER","cyclic_control_count":11,"cyclic_q95":0.945284,"eligible_bins":12,"mean_band_energy_fraction_a":0.534013,"mean_band_energy_fraction_b":0.713527,"mean_centered_cosine":0.945774,"score_minus_cyclic_q95":0.00049,"status":"REGISTER_SIMILARITY_MEASURED","support_bins_ge_0_8":11},{"band":"MID_REGISTER","cyclic_control_count":11,"cyclic_q95":0.278563,"eligible_bins":12,"mean_band_energy_fraction_a":0.38916,"mean_band_energy_fraction_b":0.184368,"mean_centered_cosine":0.269899,"score_minus_cyclic_q95":-0.008664,"status":"REGISTER_SIMILARITY_MEASURED","support_bins_ge_0_8":0},{"band":"HIGH_REGISTER","cyclic_control_count":0,"cyclic_q95":null,"eligible_bins":5,"mean_band_energy_fraction_a":0.044408,"mean_band_energy_fraction_b":0.073659,"mean_centered_cosine":null,"score_minus_cyclic_q95":null,"status":"INSUFFICIENT_REGISTER_SUPPORT","support_bins_ge_0_8":null}],"status":"FIXED_WINDOW_DIAGNOSTIC","view":"MID_SUM"},{"bands":[{"band":"LOW_REGISTER","cyclic_control_count":11,"cyclic_q95":0.885018,"eligible_bins":12,"mean_band_energy_fraction_a":0.612504,"mean_band_energy_fraction_b":0.854084,"mean_centered_cosine":0.89825,"score_minus_cyclic_q95":0.013233,"status":"REGISTER_SIMILARITY_MEASURED","support_bins_ge_0_8":11},{"band":"MID_REGISTER","cyclic_control_count":3,"cyclic_q95":null,"eligible_bins":6,"mean_band_energy_fraction_a":0.296303,"mean_band_energy_fraction_b":0.089505,"mean_centered_cosine":-0.056761,"score_minus_cyclic_q95":null,"status":"REGISTER_SIMILARITY_MEASURED","support_bins_ge_0_8":0},{"band":"HIGH_REGISTER","cyclic_control_count":0,"cyclic_q95":null,"eligible_bins":2,"mean_band_energy_fraction_a":0.021508,"mean_band_energy_fraction_b":0.023835,"mean_centered_cosine":null,"score_minus_cyclic_q95":null,"status":"INSUFFICIENT_REGISTER_SUPPORT","support_bins_ge_0_8":null}],"status":"FIXED_WINDOW_DIAGNOSTIC","view":"CENTER_DOMINANT_MASK"},{"bands":[{"band":"LOW_REGISTER","cyclic_control_count":11,"cyclic_q95":0.289533,"eligible_bins":12,"mean_band_energy_fraction_a":0.305419,"mean_band_energy_fraction_b":0.253907,"mean_centered_cosine":0.246255,"score_minus_cyclic_q95":-0.043279,"status":"REGISTER_SIMILARITY_MEASURED","support_bins_ge_0_8":1},{"band":"MID_REGISTER","cyclic_control_count":11,"cyclic_q95":0.082752,"eligible_bins":12,"mean_band_energy_fraction_a":0.587726,"mean_band_energy_fraction_b":0.459889,"mean_centered_cosine":0.07812,"score_minus_cyclic_q95":-0.004633,"status":"REGISTER_SIMILARITY_MEASURED","support_bins_ge_0_8":0},{"band":"HIGH_REGISTER","cyclic_control_count":11,"cyclic_q95":0.342222,"eligible_bins":12,"mean_band_energy_fraction_a":0.084452,"mean_band_energy_fraction_b":0.274893,"mean_centered_cosine":0.241877,"score_minus_cyclic_q95":-0.100346,"status":"REGISTER_SIMILARITY_MEASURED","support_bins_ge_0_8":0}],"status":"FIXED_WINDOW_DIAGNOSTIC","view":"SIDE_DIFFERENCE"}]''')
EXPECTED_REPORT_POLICY=json.loads(r'''{"lead_melody_relation":null,"musical_structure_confirmed":false,"notes_or_audio_exported":false,"publication_allowed":false,"quality_approved":false,"rights_verified":false,"source_identity_verified":false,"statistical_significance_established":false}''')
EXPECTED_DERIVED=json.loads(r'''{"input_count":2,"view_count":3,"band_count":9,"measured_band_count":7,"insufficient_band_count":2,"mono_low_score":0.945774,"mono_low_cyclic_q95":0.945284,"mono_low_margin":0.00049,"center_low_score":0.89825,"center_low_cyclic_q95":0.885018,"center_low_margin":0.013233,"center_mid_score":-0.056761,"center_mid_cyclic_q95":null,"interpretation":"LOW_REGISTER_SIMILARITY_WEAK_ORDER_SPECIFICITY_LEAD_UNKNOWN","lead_melody_relation":null}''')
EXPECTED_POLICY=json.loads(r'''{"scope":"POST_SELECTION_EXPLORATORY_NOT_CONFIRMATORY","lead_melody_relation":null,"source_identity_verified":false,"common_accompaniment_verified":false,"source_separation_verified":false,"melody_identity_established":false,"independent_significance_established":false,"rights_verified":false,"recognition_measured":false,"quality_approved":false,"new_named_cases":0,"publication_allowed":false}''')

def require(ok,message):
    if not ok: raise ValueError(message)

def validate(doc,snapshot,spatial):
    require(doc["schema"]=="studio-kb/caas-register-observation/1" and doc["existing_case_id"]=="CASE-025",
            "register scope drift")
    s,r=doc["source"],doc["report"]
    require(s==EXPECTED_SOURCE and r["checkout_sha"]==s["checkout_sha"] and r["run_id"]==str(s["workflow_run_id"])
            and r["source_spatial_run_id"]==spatial["source"]["workflow_run_id"]==46855157197,
            "register provenance drift")
    candidates=[x for x in spatial["report"]["pairs"] if x["status"]=="ORDERED_CHROMA_SIMILARITY_CANDIDATE"]
    require(len(candidates)==1 and r["source_candidate"]==candidates[0]
            and (candidates[0]["reference"],candidates[0]["other"])==("SRCMEDIA-213","SRCMEDIA-216"),
            "register candidate drift")
    rows={x["id"]:x for x in snapshot["rows"]}
    inputs=r["inputs"]
    require([x["id"] for x in inputs]==["SRCMEDIA-213","SRCMEDIA-216"]
            and all(x["status"]=="HASH_BOUND_REGISTER_FEATURES_MEASURED"
                and x["source_url"]==rows[x["id"]]["url"]
                and x["observed_sha256"]==x["expected_sha256"]==rows[x["id"]]["sha256"]
                and x["eligible_views"]==["MID_SUM","CENTER_DOMINANT_MASK","SIDE_DIFFERENCE"]
                and x["fetch_attempts"]==1 for x in inputs),"register input binding drift")
    require(r["schema"]=="studio-caas-fixed-register-diagnostic/1"
            and r["scope"]=="POST_SELECTION_EXPLORATORY_NOT_CONFIRMATORY"
            and r["parameters"]==EXPECTED_PARAMETERS and r["views"]==EXPECTED_VIEWS,
            "register diagnostic metrics or alignment drift")
    require(r["policy"]==EXPECTED_REPORT_POLICY and doc["policy"]==EXPECTED_POLICY and doc["derived"]==EXPECTED_DERIVED,
            "register interpretation promoted")
    return doc

def packet(doc,include=False):
    return {"status":"HISTORICAL_LOCAL_REGISTER_CONTEXT" if include else "NO_MAPPED_REGISTER_CONTEXT",
            "source":LEDGER if include else None,"observation":deepcopy(doc) if include else None,
            "lead_melody_relation":None,"common_accompaniment_verified":False,
            "independent_proof_of_answer":False,"publication_allowed":False}

def for_task(task,doc):
    if task["id"]=="jingle":
        require(task["case_ids"]==["CASE-025"],"register task case boundary drift")
    return packet(doc,task["id"]=="jingle")

def for_query(query_id,doc):
    return packet(doc,query_id in QUERIES)
