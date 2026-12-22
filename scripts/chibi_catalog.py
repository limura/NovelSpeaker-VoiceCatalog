"""The engine-specific portion of shared voice catalog schemaVersion 1."""
import hashlib, io, json, re, struct, wave
from pathlib import Path

FORMAT="chibi-tts-gguf/1"
MINIMUM_RUNTIME="0.1.0"
LICENSE={"id":"Apache-2.0","url":"licenses/chibi-tts/LICENSE.txt","notice":"licenses/chibi-tts/NOTICE.txt"}
BASE_REVISION="0742bc4f0a53d39597806fc383bbac3ead26c267"
LICENSE_SHA256="36dbd4235ba07efde1f88e70f553403b04a0d964892d21afbcdb28f41bcd3bd8"
MAX_MODEL=16*1024*1024
MAX_PREVIEW=16*1024*1024

def digest(data):
    return hashlib.sha256(data).hexdigest()

def metadata(data):
    """Read bounded GGUF v3 metadata only; do not treat model contents as code."""
    f=io.BytesIO(data)
    def take(n):
        if n<0 or n>len(data): raise ValueError("GGUF length")
        b=f.read(n)
        if len(b)!=n: raise ValueError("truncated GGUF")
        return b
    def integer(fmt):
        return struct.unpack("<"+fmt,take(struct.calcsize("<"+fmt)))[0]
    def string(limit):
        n=integer("Q")
        if n>limit: raise ValueError("GGUF string too long")
        return take(n).decode("utf-8")
    sizes={0:"B",1:"b",2:"H",3:"h",4:"I",5:"i",6:"f",7:"B",10:"Q",11:"q",12:"d"}
    def value(kind):
        if kind in sizes: return integer(sizes[kind])
        if kind==8: return string(65536)
        if kind==9:
            k=integer("I"); n=integer("Q")
            if k==9 or n>16384: raise ValueError("GGUF array")
            return [value(k) for _ in range(n)]
        raise ValueError("unknown GGUF type")
    if take(4)!=b"GGUF" or integer("I")!=3: raise ValueError("GGUF version")
    tensors=integer("Q"); n=integer("Q")
    if not 0<tensors<=4096 or not 0<n<=512: raise ValueError("GGUF header bounds")
    result={}
    for _ in range(n):
        key=string(256)
        if key in result: raise ValueError("duplicate GGUF key")
        result[key]=value(integer("I"))
    if f.tell()>=len(data): raise ValueError("missing tensors")
    return result

def validate_model(data,voice_id):
    assert len(data)<=MAX_MODEL
    assert re.fullmatch(r"[A-Za-z0-9_-]{1,64}",voice_id) and voice_id not in ("mio","yamato")
    m=metadata(data)
    assert m["general.architecture"]=="chibi-tts" and m["general.type"]=="model"
    assert m["chibi.layout"]==2 and m["chibi.weights"]=="q4"
    assert m["general.license"].lower()=="apache-2.0"
    assert m["chibi-tts.sample_rate"]==24000
    speakers=m["chibi-tts.voices"]
    # Existing three-speaker artifacts and single-speaker exports (same layout 2).
    assert speakers==[voice_id] or (len(speakers)==3 and set(speakers)=={"yamato","mio",voice_id})
    return m

def preview_check(data):
    assert 0<len(data)<=MAX_PREVIEW
    assert data[:4]==b"RIFF" and data[8:12]==b"WAVE" and struct.unpack_from("<I",data,4)[0]+8==len(data)
    with wave.open(io.BytesIO(data)) as f:
        assert f.getframerate()==24000 and f.getnchannels()==1 and f.getsampwidth()==2
        assert 0<f.getnframes()<=24000*60
        assert any(f.readframes(f.getnframes()))

def validate_voice(site,voice,expected):
    """Called from the existing publication validator. Missing optional engine is okay."""
    engines=voice["engines"]
    if "chibi-tts" not in engines: return
    e=engines["chibi-tts"]
    assert isinstance(e,dict) and set(e)=={"model","previewAudio","license","provenance","rightsStatus"}
    assert e["rightsStatus"]=="approved" and voice["terms"]["status"]=="approved"
    assert e["license"]==LICENSE
    for p in (LICENSE["url"],LICENSE["notice"]):
        q=site/p;assert q.is_file() and not q.is_symlink(); expected.add(p)
    assert digest((site/LICENSE["url"]).read_bytes())==LICENSE_SHA256
    notice=(site/LICENSE["notice"]).read_text("utf-8")
    assert all(s in notice for s in ("simulacra-inc/chibi-tts","Irodori-TTS","Int4","Apache License 2.0"))
    model=e["model"];preview=e["previewAudio"]
    assert set(model)=={"url","bytes","sha256","format","voiceID","minimumRuntime"}
    assert model["format"]==FORMAT and model["minimumRuntime"]==MINIMUM_RUNTIME
    assert set(preview)=={"url","bytes","sha256"}
    prefix="assets/"+voice["id"]
    def asset(spec,stem,suffix,maximum):
        sha=spec["sha256"]
        assert re.fullmatch("[0-9a-f]{64}",sha)
        assert type(spec["bytes"]) is int and 0<spec["bytes"]<=maximum
        path=f"{prefix}/{stem}-{sha[:16]}{suffix}"
        assert spec["url"]==path
        p=site/path;assert p.is_file() and not p.is_symlink()
        data=p.read_bytes(); assert len(data)==spec["bytes"] and digest(data)==sha
        expected.add(path)
        return data
    m=validate_model(asset(model,"chibi-model",".gguf",MAX_MODEL),model["voiceID"])
    preview_check(asset(preview,"chibi-preview",".wav",MAX_PREVIEW))
    p=e["provenance"]
    assert p["baseModel"]=="https://huggingface.co/simulacra-inc/chibi-tts" and p["baseRevision"]==BASE_REVISION
    assert p["teacherModel"]=="https://huggingface.co/Aratako/Irodori-TTS-v4.1-Small"
    assert p["teacherReferenceModel"]=="https://huggingface.co/Aratako/Irodori-TTS-v4.1-Small-MF"
    assert p["sourceVoiceSHA256"]==engines["irodori-tts"]["sha256"]
    assert p["candidateTrainingSentences"]==700 and p["additionalSteps"]==1000 and p["quantization"]=="Int4"
    assert type(p["acceptedTrainingSentences"]) is int and 500<=p["acceptedTrainingSentences"]<=700
    assert p["checkpointSHA256"]==m["chibi.checkpoint.sha256"] and re.fullmatch("[0-9a-f]{64}",p["checkpointSHA256"])
