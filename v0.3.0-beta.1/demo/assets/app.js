"use strict";
document.documentElement.classList.add("js");

// Fuso orario del computer, usato come valore iniziale. / Computer time zone, used as the initial value.
const zone = document.getElementById("timezone");
if (zone) zone.value = Intl.DateTimeFormat().resolvedOptions().timeZone || "";

// La lingua cambia appena si sceglie. / The language changes as soon as it is chosen.
const language = document.getElementById("language");
if (language) language.addEventListener("change", () => language.form.submit());

// Ricerca tra i clienti. / Customer search.
const search = document.getElementById("search");
if (search) {
  const plain = (s) => s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  const filter = () => {
    const words = plain(search.value).split(/\s+/).filter(Boolean);
    let found = 0;
    for (const section of document.querySelectorAll("[data-client]")) {
      let shown = 0;
      for (const row of section.querySelectorAll(".row")) {
        const text = plain(section.dataset.client + " " + row.textContent);
        row.hidden = !words.every((w) => text.includes(w));
        if (!row.hidden) shown++;
      }
      section.hidden = !shown;
      found += shown;
    }
    document.getElementById("no-match").hidden = found > 0;
  };
  search.addEventListener("input", filter);
  if (search.value) filter();
}

// La pagina iniziale si aggiorna da sola, ma non mentre qualcuno la sta usando.
// The home page refreshes by itself, but not while somebody is using it.
if (document.body.dataset.refresh) {
  let last = Date.now();
  for (const e of ["keydown", "pointerdown", "scroll"]) addEventListener(e, () => { last = Date.now(); }, { passive: true });
  setInterval(() => {
    if (!document.hidden && Date.now() - last > 60000 && !document.querySelector("details[open]")) location.reload();
  }, 15000);
}
