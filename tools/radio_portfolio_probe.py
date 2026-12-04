"""First direct observation of the exact 65 distinct radio portfolio MP3 references.
No music/speech classifier, author attribution, brand recognition, rights or QC.
"""
import hashlib
import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from tools import public_music_probe as p

INVENTORY_BLOB="c6912c12bbbc37b9a637a44756304de695ffcb0f"
EXPECTED_IDS=["SRCMEDIA-012","SRCMEDIA-013","SRCMEDIA-014","SRCMEDIA-015","SRCMEDIA-016","SRCMEDIA-017","SRCMEDIA-018","SRCMEDIA-019","SRCMEDIA-020","SRCMEDIA-021","SRCMEDIA-022","SRCMEDIA-023","SRCMEDIA-024","SRCMEDIA-025","SRCMEDIA-026","SRCMEDIA-027","SRCMEDIA-028","SRCMEDIA-029","SRCMEDIA-030","SRCMEDIA-031","SRCMEDIA-032","SRCMEDIA-033","SRCMEDIA-034","SRCMEDIA-035","SRCMEDIA-036","SRCMEDIA-037","SRCMEDIA-038","SRCMEDIA-039","SRCMEDIA-040","SRCMEDIA-041","SRCMEDIA-042","SRCMEDIA-043","SRCMEDIA-044","SRCMEDIA-045","SRCMEDIA-046","SRCMEDIA-047","SRCMEDIA-048","SRCMEDIA-049","SRCMEDIA-050","SRCMEDIA-051","SRCMEDIA-052","SRCMEDIA-053","SRCMEDIA-054","SRCMEDIA-055","SRCMEDIA-056","SRCMEDIA-057","SRCMEDIA-058","SRCMEDIA-059","SRCMEDIA-060","SRCMEDIA-061","SRCMEDIA-062","SRCMEDIA-063","SRCMEDIA-064","SRCMEDIA-065","SRCMEDIA-066","SRCMEDIA-067","SRCMEDIA-068","SRCMEDIA-069","SRCMEDIA-070","SRCMEDIA-071","SRCMEDIA-072","SRCMEDIA-073","SRCMEDIA-074","SRCMEDIA-075","SRCMEDIA-076","SRCMEDIA-094","SRCMEDIA-119"]
MAX_BYTES=8*1024*1024
PATH=re.compile(r"/playerOk/mp3/(?:audio|igr)/[A-Za-z0-9_.-]+\.mp3")

def require(ok,msg):
    if not ok: raise ValueError(msg)

def targets(doc):
    require(doc["source"]["revision"]==p.REVISION,"inventory revision drift")
    rows=[x for x in doc["media_rows"] if x["source_context"]=="RADIO_PORTFOLIO_CARD"]
    require([x["id"] for x in rows]==EXPECTED_IDS,"radio source row drift")
    groups={}
    for x in rows:
        path=x["media_ref"]
        require(x["template"]=="ext/radioroliki-zakaz.php" and x["kind"]=="audio_href"
            and x["route_id"]=="radio_advertising_production" and PATH.fullmatch(path)
            and x["label_origin"]=="logo_alt_in_same_card" and bool(x["label"]),
            "out-of-scope radio source")
        row=groups.setdefault(path,{"id":x["id"],"path":path,"source_refs":[]})
        row["source_refs"].append({k:x[k] for k in ("id","template","line","card_line","label","label_origin","filter_tokens")})
    result=list(groups.values())
    require(len(result)==65 and len({x["label"] for z in result for x in z["source_refs"]})==34,
        "distinct path or label drift")
    return result

def bound_targets(raw):
    blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()
    require(blob==INVENTORY_BLOB,"frozen source inventory blob drift")
    return targets(json.loads(raw))

def observe(target,allowed):
    with TemporaryDirectory(prefix="studio-radio-") as directory:
        path=Path(directory)/"public.mp3"
        row=dict(target,**p.download(target["path"],path,max_bytes=MAX_BYTES,allowed_paths=allowed))
        row.update(p.measure(path) if row["body_status"]=="COMPLETE_READ" and row["bytes"] else
            {"decode_status":"NOT_DECODED","signal":None,"loudness_status":"NOT_MEASURED"})
        row.update(source_revision=p.REVISION,human_listening=False,music_presence_verified=False,
            language_verified=False,authorship_verified=False,rights_verified=False,quality_approved=False)
        return row

def summary(rows):
    return {"targets":len(rows),"source_rows":sum(len(x["source_refs"]) for x in rows),
        "http_200":sum(x["http_status"]==200 for x in rows),
        "complete_reads":sum(x["body_status"]=="COMPLETE_READ" for x in rows),
        "full_decodes":sum(x["decode_status"]=="FULL_DECODE_COMPLETED" for x in rows),
        "finite_loudness_estimates":sum(x["loudness_status"]=="ESTIMATES_RECORDED" for x in rows),
        "total_decoded_seconds":round(sum(x["signal"]["decoded_seconds"] for x in rows if x["decode_status"]=="FULL_DECODE_COMPLETED"),6),
        **p.duplicate_groups(rows)}

def main():
    selected=bound_targets((p.ROOT/p.INVENTORY).read_bytes())
    allowed=frozenset(x["path"] for x in selected)
    with ThreadPoolExecutor(max_workers=2) as pool:
        rows=list(pool.map(lambda x:observe(x,allowed),selected))
    for row in rows:
        print("RADIO_PORTFOLIO_ROW "+json.dumps(row,ensure_ascii=False,sort_keys=True,allow_nan=False),flush=True)
    s=summary(rows)
    print("RADIO_PORTFOLIO_SUMMARY "+json.dumps({"schema":"studio-radio-portfolio-observation/1",
        "observed_utc":datetime.now(timezone.utc).isoformat(),"source_inventory_blob":INVENTORY_BLOB,
        "source_revision":p.REVISION,"checkout_sha":p.run_command(["git","rev-parse","HEAD"],5).stdout.decode().strip(),
        "workflow_run_id":os.environ.get("GITHUB_RUN_ID"),"ffmpeg_version":p.run_command(["ffmpeg","-version"],10).stdout.decode().splitlines()[0],
        "max_bytes_per_source":MAX_BYTES,"workers":2,"request_retry_count":0,
        **s,"raw_media_retained":False,"human_listening":False,"music_presence_verified":False,
        "language_verified":False,"authorship_verified":False,"rights_verified":False,"quality_approved":False,
        "client_acceptance_verified":False,"site_publication":"NOT_AUTHORIZED"},
        ensure_ascii=False,sort_keys=True,allow_nan=False),flush=True)
    return 0 if s["full_decodes"]==65 and s["complete_reads"]==65 else 2

if __name__=="__main__":
    raise SystemExit(main())
