"use strict";
const voices = document.querySelector("#voices");
const statusLine = document.querySelector("#status");
const search = document.querySelector("#search");
const collator = new Intl.Collator("ja", {numeric: true});
const engine = new URL(location.href).searchParams.get("engine") === "chibi-tts" ? "chibi-tts" : "irodori-tts";
const isChibi = engine === "chibi-tts";
const isChibiAvailable = v => {
  const chibi = v.engines?.["chibi-tts"];
  return v.terms?.status === "approved" && chibi?.rightsStatus === "approved" && Boolean(chibi.previewAudio?.url);
};
document.querySelector(isChibi ? "#engine-chibi" : "#engine-irodori").setAttribute("aria-current","page");
document.querySelector("#engine-description").textContent = isChibi
  ? "chibi-ttsで生成した実際の音声を試聴できます。Irodori-TTSで生成した声を教師音声として追加学習しています。"
  : "Irodori-TTSの声を試聴できます。";
if (isChibi) document.title = "chibi-tts 声カタログ";

const normalize = value => value.normalize("NFKC").toLocaleLowerCase("ja");
let activeAudio;
let entries;
function render() {
  if (activeAudio) activeAudio.pause();
  activeAudio = undefined;
  const query = normalize(search.value.trim());
  const shown = entries.filter(v => normalize(v.name + " " + v.description).includes(query));
  statusLine.textContent = shown.length ? `${shown.length}件${query ? " / 全" + entries.length + "件" : ""}` : "該当する声がありません。";
  const nodes = shown.map(v => {
    const card = document.createElement("li");
    const title = document.createElement("h2");
    title.textContent = v.name;
    const description = document.createElement("p");
    description.textContent = v.description || "説明はありません。";
    card.append(title, description);
    function preview(label, path) {
      const section = document.createElement("div");
      const caption = document.createElement("p");
      caption.className = "engine-label";
      caption.textContent = label;
      const audio = document.createElement("audio");
      audio.controls = true;
      audio.preload = "none";
      const url = new URL(path, document.baseURI);
      if (url.origin !== location.origin) return;
      audio.src = url.href;
      audio.setAttribute("aria-label", v.name + " (" + label + ") の試聴");
      audio.addEventListener("play", () => {
        if (activeAudio && activeAudio !== audio) activeAudio.pause();
        activeAudio = audio;
      });
      section.append(caption, audio);
      card.append(section);
    }
    if (isChibi) preview("chibi-tts", v.engines["chibi-tts"].previewAudio.url);
    else preview("Irodori-TTS", v.referenceWav);
    return card;
  });
  voices.replaceChildren(...nodes);
}
fetch(new URL("catalog.json", document.baseURI), {cache: "no-cache"}).then(r => {
  if (!r.ok) throw Error(r.status);
  return r.json();
}).then(c => {
  const chibiLegal = document.querySelector("#chibi-legal");
  if (isChibi && c.voices.some(isChibiAvailable)) chibiLegal.hidden = false;
  entries = (isChibi ? c.voices.filter(isChibiAvailable) : [...c.voices]).sort((a, b) => collator.compare(a.name, b.name) || a.id.localeCompare(b.id));
  search.addEventListener("input", render);
  search.disabled = false;
  render();
}).catch(() => { statusLine.textContent = "カタログを読み込めませんでした。ページを再読み込みしてください。"; });
