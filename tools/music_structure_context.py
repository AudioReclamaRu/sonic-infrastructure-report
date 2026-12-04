"""Bounded measured mixture-structure context, not a lead-melody classifier."""
from copy import deepcopy
from itertools import combinations
import json
import math
try:
    from .music_observation_snapshot import CAAS
except ImportError:
    from music_observation_snapshot import CAAS

LEDGER = "knowledge/STUDIO_CAAS_STRUCTURE_OBSERVATION.v1.json"
RUN = 46853070205
PARAMETERS = json.loads(r'''{"chroma_bin_seconds":0.25,"chroma_peak_weight":"SQUARED_MAGNITUDE","chroma_pitch_range_hz":[55,2500],"fft_samples":4096,"hop_samples":220,"min_above_shuffle_q95":0.1,"min_bin_score":0.8,"min_matched_bins":10,"min_score":0.9,"rate_hz":22050,"reference_direction":"BIDIRECTIONAL_MAX_CANONICAL_COORDINATES","reference_window_bins":12,"rhythm_min_autocorrelation":0.15,"rhythm_search_bpm":[60,200],"shuffle_draws":19,"shuffle_seed":26012026,"time_interpolation":"LINEAR_CHROMA_BEFORE_NORMALIZATION","time_ratios":[0.8,1,1.25]}''')
REPORT_POLICY = json.loads(r'''{"authorship_verified":false,"brand_recognition_measured":false,"harmonic_labels_verified":false,"human_listening_performed":false,"lead_melody_separated":false,"melody_identity_established":false,"quality_approved":false,"raw_media_exported":false,"rights_verified":false,"site_publication":"NOT_AUTHORIZED","tempo_verified":false}''')
POLICY = json.loads(r'''{"scope":"HISTORICAL_EXPLORATORY_MIXTURE_FEATURES","same_lead_melody":null,"distinct_lead_melodies":null,"verified_tempo":null,"verified_key":null,"authorship_verified":false,"rights_verified":false,"recognition_measured":false,"quality_approved":false,"human_listening_performed":false,"current_capacity_verified":false,"new_named_cases":0,"site_publication":"NOT_AUTHORIZED","ai_citations":null}''')
FEATURES = json.loads(r'''[{"duration_seconds":13.270204,"global_pitch_class_entropy_normalized":0.792301,"key_verified":false,"melody_transcribed":false,"nonzero_pitch_class_bins":53,"pitch_class_bins":53,"tempo_candidates":[{"autocorrelation":0.56506,"bpm_candidate":171.82,"lag_frames":35},{"autocorrelation":0.528501,"bpm_candidate":85.91,"lag_frames":70},{"autocorrelation":0.435842,"bpm_candidate":113.46,"lag_frames":53},{"autocorrelation":0.290347,"bpm_candidate":68.34,"lag_frames":88}],"tempo_verified":false},{"duration_seconds":24.739048,"global_pitch_class_entropy_normalized":0.855245,"key_verified":false,"melody_transcribed":false,"nonzero_pitch_class_bins":92,"pitch_class_bins":98,"tempo_candidates":[{"autocorrelation":0.388615,"bpm_candidate":113.46,"lag_frames":53},{"autocorrelation":0.29141,"bpm_candidate":154.2,"lag_frames":39},{"autocorrelation":0.279855,"bpm_candidate":76.12,"lag_frames":79},{"autocorrelation":0.254761,"bpm_candidate":92.52,"lag_frames":65}],"tempo_verified":false},{"duration_seconds":14.603537,"global_pitch_class_entropy_normalized":0.927057,"key_verified":false,"melody_transcribed":false,"nonzero_pitch_class_bins":50,"pitch_class_bins":58,"tempo_candidates":[{"autocorrelation":0.477642,"bpm_candidate":193.99,"lag_frames":31},{"autocorrelation":0.451749,"bpm_candidate":133.64,"lag_frames":45},{"autocorrelation":0.360262,"bpm_candidate":93.96,"lag_frames":64},{"autocorrelation":0.311363,"bpm_candidate":72.45,"lag_frames":83}],"tempo_verified":false},{"duration_seconds":12.06966,"global_pitch_class_entropy_normalized":0.883692,"key_verified":false,"melody_transcribed":false,"nonzero_pitch_class_bins":48,"pitch_class_bins":48,"tempo_candidates":[{"autocorrelation":0.369475,"bpm_candidate":133.64,"lag_frames":45},{"autocorrelation":0.345698,"bpm_candidate":113.46,"lag_frames":53},{"autocorrelation":0.29083,"bpm_candidate":95.45,"lag_frames":63},{"autocorrelation":0.27312,"bpm_candidate":79.13,"lag_frames":76}],"tempo_verified":false}]''')
PAIR_METRICS = json.loads(r'''[[0.85256,0.882615,-0.030055,9],[0.876899,0.681597,0.195302,9],[0.814205,0.780352,0.033852,8],[0.783954,0.682827,0.101126,8],[0.751713,0.709541,0.042173,6],[0.749921,0.718664,0.031257,5]]''')
DERIVED = json.loads(r'''{"pair_count":6,"shuffle_controls":114,"screen_candidates":0,"maximum_score":0.876899,"highest_scoring_pair":["SRCMEDIA-213","SRCMEDIA-216"],"lead_melody_relation":null}''')
BENCHMARK_COUNTS = {
    ("v01", "holdout"): {"TP":35,"FN":13,"TN":32},
    ("v01", "stress"): {"TP":8,"FP":8,"FN":8},
    ("v02", "holdout"): {"TP":43,"FN":5,"TN":32},
    ("v02", "stress"): {"TP":8,"FP":8,"FN":8},
}
QUERIES = {"CQ-042", "CQ-043", "CQ-053"}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def validate(doc, snapshot):
    source, report = doc["source"], doc["report"]
    require(doc["schema"]=="studio-kb/caas-structure-observation/1"
            and doc["existing_case_id"]=="CASE-025"
            and source["pr"]==226 and source["pr_head"]=="7684bf768408036a38de4e89d9fddbd207ccf031"
            and source["checkout_sha"]==report["checkout_sha"]==report["workflow_sha"]=="8de3051ba4565fbb75da8073be09d50aeb41324d"
            and source["workflow_run_id"]==RUN and source["job_id"]==143362494811
            and source["original_observation_blob"]=="1ed3eaa7b18269ff9545e3ad860e75c5c880a94c"
            and source["run_url"]=="https://github.com/AudioReclamaRu/sonic-infrastructure-report/actions/runs/"+str(RUN)
            and report["workflow_run_id"]==str(RUN)
            and report["source_run_id"]==snapshot["source"]["workflow_run_id"]==46770109932
            and report["waveform_run_id"]==46774328861,
            "structure observation provenance drift")
    require(report["schema"]=="studio-caas-structure-probe/2"
            and report["scope"]=="HASH_BOUND_PUBLIC_SAMPLE_EXPLORATORY_MEASUREMENT"
            and report["parameters"]==PARAMETERS and report["policy"]==REPORT_POLICY
            and report["numpy_version"]=="2.3.5" and report["scipy_version"]=="1.17.0"
            and doc["policy"]==POLICY and doc["derived"]==DERIVED,
            "structure scope or method promoted")
    rows={x["id"]:x for x in snapshot["rows"]}
    inputs=report["inputs"]
    require(tuple(x["id"] for x in inputs)==CAAS
            and report["hash_bound_input_count"]==4 and report["status"]=="ALL_INPUTS_BOUND"
            and [x["features"] for x in inputs]==FEATURES
            and all(x["status"]=="HASH_BOUND_FEATURES_MEASURED"
                and x["source_url"]==rows[x["id"]]["url"]
                and x["observed_sha256"]==x["expected_sha256"]==rows[x["id"]]["sha256"]
                and abs(x["features"]["duration_seconds"]-rows[x["id"]]["signal"]["decoded_seconds"])<0.20
                for x in inputs),"structure input or feature drift")
    pairs=report["pairs"]
    require([(x["reference"],x["other"]) for x in pairs]==list(combinations(CAAS,2))
            and [[x["best"]["score"],x["shuffled_max_q95"],x["score_minus_shuffled_q95"],
                  x["best"]["bins_at_or_above_support_threshold"]] for x in pairs]==PAIR_METRICS
            and all(x["status"]=="NO_CANDIDATE_UNDER_FIXED_SCREEN"
                and x["melody_identity_established"] is False and x["shuffle_controls"]==19
                and x["best"]["score"]<PARAMETERS["min_score"] for x in pairs),
            "structure comparison drift")
    bench=doc["synthetic_benchmarks"]
    require(len(bench)==4 and all(x["scope"]=="SYNTHETIC_ONLY_NOT_CAAS" for x in bench)
            and {(x["model"],x["split"]):x["counts"] for x in bench}==BENCHMARK_COUNTS,
            "structure control counts drift")
    for x in bench:
        if x["split"]=="stress":
            s={y["scenario"]:y for y in x["summaries"]}
            require(s["different_dominant_shared_backing"]["candidates"]==8
                    and s["same_melody_dominant_new_backing"]["candidates"]==0,
                    "dominant backing limitation concealed")
    return doc

def packet(doc, include=False):
    return {"status":"HISTORICAL_MEASURED_MIXTURE_FEATURE_CONTEXT" if include else "NO_MAPPED_STRUCTURE_CONTEXT",
            "source":LEDGER if include else None,
            "observation":deepcopy(doc) if include else None,
            "lead_melody_relation":None,"verified_tempo":None,"verified_key":None,
            "independent_proof_of_answer":False,"brand_recognition_measured":False,
            "publication_allowed":False,"current_ai_citations":None}

def for_task(task, doc):
    if task["id"]=="jingle":
        require(task["case_ids"]==["CASE-025"],"structure task case boundary drift")
    return packet(doc,task["id"]=="jingle")

def for_query(query_id, doc):
    return packet(doc,query_id in QUERIES)
