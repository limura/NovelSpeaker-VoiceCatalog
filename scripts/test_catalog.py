"""End-to-end tests for validator with a real chibi fixture already in site/."""
import hashlib, json, re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
class CatalogTest(unittest.TestCase):
    def fixture(self, mutate=None, old=False):
        with tempfile.TemporaryDirectory(prefix="voice-test-") as t:
            t=Path(t);site=t/"site";shutil.copytree(ROOT/"site",site)
            m=site/"catalog.json";c=json.loads(m.read_text())
            chibi=[v for v in c["voices"] if "chibi-tts" in v["engines"]]
            if old:
                for v in chibi:
                    x=v["engines"].pop("chibi-tts")
                    for s in ("model","previewAudio"): (site/x[s]["url"]).unlink()
                if chibi: shutil.rmtree(site/"licenses")
            elif mutate:
                if not chibi: self.skipTest("No published chibi fixture")
                mutate(site,chibi[0],chibi[0]["engines"]["chibi-tts"])
            m.write_text(json.dumps(c,ensure_ascii=False))
            return subprocess.run([sys.executable,str(ROOT/"scripts/validate.py")],cwd=t,capture_output=True,text=True)
    def valid(self, result):
        self.assertEqual(result.returncode,0,result.stderr)
    def invalid(self, result):
        self.assertNotEqual(result.returncode,0,result.stdout)
    def test_app_name_spacing(self):
        # 日本語の通常文字に隣接する場合だけ半角空白で区切る。括弧・句読点は除外。
        japanese = r"[ぁ-ゖァ-ヺ一-龯々〆〇ー]"
        missing = re.compile(r"(?<=" + japanese + r")ことせかい|ことせかい(?=" + japanese + r")")
        for path in ("site/index.html", "site/catalog.js", "site/catalog.json", "README.md", "CHIBI-CATALOG.md"):
            with self.subTest(path=path):
                self.assertIsNone(missing.search((ROOT/path).read_text()), path)
    def test_current(self): self.valid(self.fixture())
    def test_current_has_one_speaker_per_model(self):
        from chibi_catalog import metadata
        site=ROOT/"site"
        for v in json.loads((site/"catalog.json").read_text())["voices"]:
            e=v["engines"].get("chibi-tts")
            if e:
                model=e["model"]
                self.assertEqual(metadata((site/model["url"]).read_bytes())["chibi-tts.voices"],[model["voiceID"]])
    def test_old_catalog(self): self.valid(self.fixture(old=True))
    def test_missing_model(self):
        self.invalid(self.fixture(lambda site,v,e:(site/e["model"]["url"]).unlink()))
    def test_missing_preview(self):
        self.invalid(self.fixture(lambda site,v,e:(site/e["previewAudio"]["url"]).unlink()))
    def test_corrupt_model(self):
        def mutate(site,v,e):
            p=site/e["model"]["url"];b=bytearray(p.read_bytes());b[-1]^=1;p.write_bytes(b)
        self.invalid(self.fixture(mutate))
    def test_corrupt_preview(self):
        def mutate(site,v,e):
            p=site/e["previewAudio"]["url"];b=bytearray(p.read_bytes());b[-1]^=1;p.write_bytes(b)
        self.invalid(self.fixture(mutate))
    def test_wrong_speaker(self):
        self.invalid(self.fixture(lambda _,v,e:e["model"].update(voiceID="catalog-unrelated")))
    def test_default_speaker(self):
        self.invalid(self.fixture(lambda _,v,e:e["model"].update(voiceID="yamato")))
    def test_path_escape(self):
        self.invalid(self.fixture(lambda _,v,e:e["model"].update(url="../model.gguf")))
    def test_unapproved(self):
        self.invalid(self.fixture(lambda _,v,e:e.update(rightsStatus="pending")))
    def test_wrong_license(self):
        self.invalid(self.fixture(lambda _,v,e:e["license"].update(id="MIT")))
    def test_missing_license(self):
        self.invalid(self.fixture(lambda site,v,e:(site/e["license"]["url"]).unlink()))
    def test_source_mismatch(self):
        self.invalid(self.fixture(lambda _,v,e:e["provenance"].update(sourceVoiceSHA256="0"*64)))
    def test_surplus_file(self):
        self.invalid(self.fixture(lambda site,v,e:(site/"unknown.gguf").write_bytes(b"GGUF")))
    def test_wrong_format(self):
        self.invalid(self.fixture(lambda _,v,e:e["model"].update(format="unknown")))
    def test_wrong_bytes(self):
        self.invalid(self.fixture(lambda _,v,e:e["model"].update(bytes=True)))
if __name__=="__main__": unittest.main()
