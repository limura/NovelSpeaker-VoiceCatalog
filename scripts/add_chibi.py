#!/usr/bin/env python3
"""Prepare selected, completed private models for the static catalog. Never publish."""
import argparse, json, shutil, subprocess, sys, tempfile, uuid
from pathlib import Path
from chibi_catalog import FORMAT, MINIMUM_RUNTIME, LICENSE, BASE_REVISION, digest, validate_model, preview_check

REPO=Path(__file__).resolve().parents[1]
def safe(root,p):
    p=(root/p).resolve()
    assert p.is_relative_to(root) and p.is_file()
    return p

def read(root,p): return json.loads(safe(root,p).read_text("utf-8"))

def stage_voice(site,training,report,voice):
    uid=voice["id"]; assert str(uuid.UUID(uid))==uid==report["id"]
    assert report["source_sha256"]==voice["engines"]["irodori-tts"]["sha256"]
    assert voice["terms"]["status"]=="approved"
    assert report["candidate_training_sentences"]==700 and report["additional_steps"]==1000 and report["base_step"]==110000
    assert 500<=report["accepted"]["train"]<=700
    model=safe(training,report["model"]).read_bytes()
    m=validate_model(model,report["voice_id"]); sha=digest(model)
    assert sha==report["model_sha256"]
    qa=(training/report["qa"]).resolve(); assert qa.is_relative_to(training)
    smoke=read(training,str(qa.relative_to(training)/"smoke.json"));assert smoke["requiredVoice"]==report["voice_id"] and len(smoke["samples"])==9
    sums=safe(training,qa.relative_to(training)/"SHA256SUMS").read_text()
    assert any(l.split()==[sha,"chibi-tts.gguf"] for l in sums.splitlines())
    samples=[s for s in smoke["samples"] if s["file"].endswith("-"+report["voice_id"]+".wav")]
    assert len(samples)==3
    # The first of the standard same-model QA samples, not the Irodori reference.
    preview=safe(training,qa.relative_to(training)/samples[0]["file"]).read_bytes();preview_check(preview)
    def store(data,stem,suffix):
        h=digest(data)
        rel=f"assets/{uid}/{stem}-{h[:16]}{suffix}"
        p=site/rel
        if p.exists(): assert p.read_bytes()==data
        else: p.write_bytes(data)
        return {"url":rel,"bytes":len(data),"sha256":h}
    # Never silently replace a catalog voice/model that a user may have already acquired.
    entry={"model":{**store(model,"chibi-model",".gguf"),"format":FORMAT,"voiceID":report["voice_id"],"minimumRuntime":MINIMUM_RUNTIME},
           "previewAudio":store(preview,"chibi-preview",".wav"),
           "license":dict(LICENSE),"rightsStatus":"approved",
           "provenance":{"baseModel":"https://huggingface.co/simulacra-inc/chibi-tts","baseRevision":BASE_REVISION,
                         "teacherModel":"https://huggingface.co/Aratako/Irodori-TTS-v4.1-Small",
                         "teacherReferenceModel":"https://huggingface.co/Aratako/Irodori-TTS-v4.1-Small-MF",
                         "sourceVoiceSHA256":report["source_sha256"],"candidateTrainingSentences":700,
                         "acceptedTrainingSentences":report["accepted"]["train"],"additionalSteps":1000,
                         "quantization":"Int4","checkpointSHA256":m["chibi.checkpoint.sha256"]}}
    old=voice["engines"].get("chibi-tts")
    assert old is None or old==entry, "Would replace an existing chibi-tts catalog entry"
    voice["engines"]["chibi-tts"]=entry

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--training-root",type=Path,required=True,help="Private ChibiCatalogTraining directory")
    p.add_argument("--batch",default="catalog-full-20261221")
    p.add_argument("--site",type=Path,default=REPO/"site")
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument("--voice",action="append",help="Catalog UUID; repeat for several explicitly selected voices")
    group.add_argument("--all-ready",action="store_true",help="Prepare all reports present (still requires manual review and publish)")
    args=p.parse_args()
    training=args.training_root.resolve(); site=args.site.resolve()
    assert Path(args.batch).name==args.batch
    reports=training/args.batch/"reports"
    selected=args.voice if args.voice else sorted(p.stem for p in reports.glob("*.json"))
    assert selected and len(set(selected))==len(selected)
    for uid in selected: assert str(uuid.UUID(uid))==uid
    old=json.loads((site/"catalog.json").read_text("utf-8"))
    with tempfile.TemporaryDirectory(prefix="chibi-catalog-") as temp:
        temp=Path(temp); staged=temp/"site"; shutil.copytree(site,staged)
        c=json.loads((staged/"catalog.json").read_text("utf-8"))
        by_id={v["id"]:v for v in c["voices"]}
        assert len(by_id)==len(c["voices"])
        for uid in selected:
            report=read(training,Path(args.batch)/"reports"/(uid+".json"))
            stage_voice(staged,training,report,by_id[uid])
        for k,file in (("url","LICENSE-chibi-tts.txt"),("notice","NOTICE-chibi-tts.txt")):
            dst=staged/LICENSE[k];dst.parent.mkdir(parents=True,exist_ok=True)
            source=REPO/"scripts"/file
            if dst.exists(): assert dst.read_bytes()==source.read_bytes()
            else: shutil.copy2(source,dst)
        manifest=staged/"catalog.json"
        manifest.write_text(json.dumps(c,ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")
        subprocess.run([sys.executable,str(REPO/"scripts/validate.py")],cwd=temp,check=True)
        # Existing files must be byte-identical; only the catalog JSON is updated.
        for f in staged.rglob("*"):
            if f.is_file() and f!=manifest:
                rel=f.relative_to(staged);dst=site/rel
                if dst.exists(): assert dst.read_bytes()==f.read_bytes()
                else: dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,dst)
        tmp=site/"catalog.json.partial";shutil.copy2(manifest,tmp);tmp.replace(site/"catalog.json")
    print(f"Prepared {len(selected)} chibi voices; no network/publish action.")

if __name__=="__main__": main()
