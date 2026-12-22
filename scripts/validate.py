"""Validate the exact files shipped to Pages; fail on assets not in the manifest."""
import hashlib, io, json, re, struct, uuid, zipfile
from pathlib import Path
from chibi_catalog import validate_voice

site=Path("site")
read=lambda p:(site/p).read_bytes()
digest=lambda b:hashlib.sha256(b).hexdigest()
manifest=read("catalog.json")
assert len(manifest)<=4*1024*1024
c=json.loads(manifest)
assert c["schemaVersion"]==1 and c["publicationStatus"]=="published" and c["license"]
assert 0<len(c["voices"])<=1000
expected={"index.html","catalog.css","catalog.js","catalog.json"}
ids=set()
for v in c["voices"]:
    assert len(json.dumps(v,ensure_ascii=False).encode())<=32768
    ident=v["id"]
    assert str(uuid.UUID(ident))==ident and ident not in ids
    ids.add(ident)
    assert v["name"].strip() and len(v["name"].encode())<=1024
    assert len(v["description"].encode())<=4096
    assert not re.search(r'(/Users/|https?://(?:localhost|172\.21\.))',json.dumps(v))
    assert "simpleIcon" not in v
    assert v["image"] is None and set(v["attributes"])=={"voice_role","voice_features","age_impression","gender_impression"}
    assert all(isinstance(x,str) and len(x.encode())<=4096 for x in v["attributes"].values())
    e=v["engines"]["irodori-tts"]; a=e["archive"]; w=v["referenceAudio"]
    assert a["catalogID"]==ident==a["internalVoiceID"] and a["includesReferenceWav"] is False
    assert a["rightsStatus"]==v["terms"]["status"]=="approved" and v["terms"]["license"].strip()
    prefix=f"assets/{ident}"
    for key,path,maxsize,prefixname,suffix in (
        (w,v["referenceWav"],16*1024*1024,"preview",".wav"),
        (a,a["url"],32*1024*1024,"voice",".novelspeaker-voice+zip"),
        (None,e["compatibility"],65536,"compatibility",".json")):
        assert re.fullmatch(f"{prefix}/{prefixname}-[0-9a-f]{{16}}"+re.escape(suffix),path)
        p=site/path
        assert p.is_file() and not p.is_symlink()
        b=read(path); h=digest(b); assert 0<len(b)<=maxsize and f"-{h[:16]}{suffix}" in path
        if key: assert key["sha256"]==h and key["bytes"]==len(b)
        expected.add(path)
    wav=read(v["referenceWav"])
    assert wav[:4]==b"RIFF" and wav[8:12]==b"WAVE" and struct.unpack_from("<I",wav,4)[0]+8==len(wav)
    compat=json.loads(read(e["compatibility"]))
    assert set(compat)=={"source","layout","codecSHA256","checkpoint","minimumRuntime"}
    assert compat["source"]=="references" and compat["layout"] in (1,2)
    assert re.fullmatch(r"[0-9a-f]{64}",compat["codecSHA256"]) and re.fullmatch(r"\d+\.\d+\.\d+",compat["minimumRuntime"])
    with zipfile.ZipFile(io.BytesIO(read(a["url"]))) as z:
        name=f"{ident}.voice.gguf"
        assert sorted(z.namelist())==sorted(["manifest.json",name])
        assert z.getinfo(name).file_size<=2*1024*1024 and z.getinfo("manifest.json").file_size<=65536
        archive=json.loads(z.read("manifest.json"))
        assert archive["format"]=="irodori-voice-share/1" and archive["version"]==1 and len(archive["voices"])==1
        record=archive["voices"][0]; gguf=z.read(name)
        assert record["id"]==ident and record["displayName"]==v["name"] and record["isDeleted"] is False
        assert record["compatibility"]==compat and gguf.startswith(b"GGUF") and digest(gguf)==record["contentSHA256"]==e["sha256"]
    validate_voice(site,v,expected)
entries=list(site.rglob("*"))
assert not any(p.is_symlink() for p in entries)
assert {p.relative_to(site).as_posix() for p in entries if p.is_file()}==expected
print(f"Validated {len(ids)} catalog entries and {len(expected)} public files.")
