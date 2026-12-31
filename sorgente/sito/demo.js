"use strict";
// Demo nel browser: pagine già pronte, nessun dato salvato o inviato.
const root = document.documentElement;
try { root.dataset.theme = localStorage.getItem("tema") || root.dataset.theme; } catch { /* senza memoria */ }
for (const s of document.querySelectorAll("select[name=theme]")) s.value = root.dataset.theme;
document.addEventListener("submit", (e) => {
  e.preventDefault();
  const form = e.target, go = form.dataset.demo;
  if (go === "language") { location.href = location.pathname.split("/").pop().replace(/^[a-z]{2}-/, form.elements.code.value + "-"); return; }
  if (go === "log") { location.href = `${root.lang}-log${form.elements.show.value === "all" ? "" : "-show-" + form.elements.show.value}.html`; return; }
  if (go === "theme") {
    root.dataset.theme = form.elements.theme.value;
    try { localStorage.setItem("tema", root.dataset.theme); } catch { /* senza memoria */ }
    if (form.elements.code.value !== root.lang) location.href = `${form.elements.code.value}-settings.html`;
    return;
  }
  const n = document.getElementById("avviso-demo");
  n.scrollIntoView({ block: "center" });
  n.focus();
});
// app.js cambia lingua con form.submit(), che non passa dall'evento qui sopra
for (const s of document.querySelectorAll("#language")) s.form.submit = () => s.form.requestSubmit();
