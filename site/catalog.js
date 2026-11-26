"use strict";
const voices = document.querySelector("#voices");
const statusLine = document.querySelector("#status");
const search = document.querySelector("#search");
const collator = new Intl.Collator("ja", {numeric: true});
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
    const icon = document.createElement("span");
    icon.textContent = v.simpleIcon.value + " ";
    icon.setAttribute("aria-hidden", "true");
    title.append(icon, v.name);
    const description = document.createElement("p");
    description.textContent = v.description || "説明はありません。";
    const audio = document.createElement("audio");
    audio.controls = true;
    audio.preload = "none";
    audio.src = new URL(v.referenceWav, document.baseURI);
    audio.setAttribute("aria-label", v.name + "の試聴");
    audio.addEventListener("play", () => {
      if (activeAudio && activeAudio !== audio) activeAudio.pause();
      activeAudio = audio;
    });
    card.append(title, description, audio);
    return card;
  });
  voices.replaceChildren(...nodes);
}
fetch(new URL("catalog.json", document.baseURI), {cache: "no-cache"}).then(r => {
  if (!r.ok) throw Error(r.status);
  return r.json();
}).then(c => {
  entries = [...c.voices].sort((a, b) => collator.compare(a.name, b.name) || a.id.localeCompare(b.id));
  search.addEventListener("input", render);
  search.disabled = false;
  render();
}).catch(() => { statusLine.textContent = "カタログを読み込めませんでした。ページを再読み込みしてください。"; });
