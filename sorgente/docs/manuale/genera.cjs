// Manuali in PDF, con schermate prese dal programma vero (dati di esempio).
// Uso: VIGILA=percorso/di/vigila node docs/manuale/genera.cjs    (serve Playwright con Chromium)
const { chromium } = require("playwright");
const { spawn } = require("child_process");
const fs = require("fs"), os = require("os"), path = require("path");

const ROOT = path.resolve(__dirname, "../..");
const VERSIONE = fs.readFileSync(path.join(ROOT, "vigila/__init__.py"), "utf8").match(/"(.+)"/)[1];
const ICONA = fs.readFileSync(path.join(ROOT, "pacchetti/icone/icona.svg"), "utf8");
const URL = "http://localhost:8420";
const TESTI = {
  it: { md: "manuale-it.md", pdf: `Manuale-Vigila-Backup-${VERSIONE}-ITA.pdf`, sotto: "Manuale d'uso", v: "versione", locale: "it-IT" },
  en: { md: "manual-en.md", pdf: `User-Guide-Vigila-Backup-${VERSIONE}-ENG.pdf`, sotto: "User guide", v: "version", locale: "en-GB" },
};

const CSS = `@page{size:A4;margin:18mm 18mm 20mm}body{font-family:Inter,"Segoe UI",Roboto,sans-serif;color:#0F172A;font-size:10.5pt;line-height:1.55;margin:0}
.cop{background:#0F1E36;color:#fff;border-radius:18px;padding:26px 30px;display:flex;gap:22px;align-items:center;margin-bottom:22px}.cop svg{width:84px;flex:none}
.cop h1{margin:0;font-size:25pt;line-height:1.15}.cop p{margin:6px 0 0;color:#CBD5E1}.beta{background:#60A5FA;color:#0F1E36;font-weight:800;font-size:9pt;padding:2px 8px;border-radius:4px;vertical-align:middle}
h2{font-size:15pt;margin:24px 0 6px;break-after:avoid}h3{font-size:11.5pt;margin:14px 0 4px;break-after:avoid}p{margin:6px 0}li{margin:3px 0}ul{padding-left:20px;margin:6px 0}
figure{margin:12px 0;break-inside:avoid}figure img{width:100%;border:1px solid #E2E8F0;border-radius:8px}figcaption{font-size:9pt;color:#475569;margin-top:4px}
.nota{background:#EFF6FF;border-radius:8px;padding:10px 14px;break-inside:avoid}code{background:#EEF2F6;border-radius:4px;padding:1px 4px;font-size:9.5pt}`;

const inline = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;")
  .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/`(.+?)`/g, "<code>$1</code>");

function rendi(testo, immagini) {
  let html = "", lista = false;
  for (const r of testo.split("\n")) {
    if (r.startsWith("- ") !== lista) { lista = !lista; html += lista ? "<ul>" : "</ul>"; }
    const f = r.match(/^!\[(.*)\]\((.*)\)$/);
    if (lista) html += `<li>${inline(r.slice(2))}</li>`;
    else if (f) html += `<figure><img src="data:image/png;base64,${immagini[f[2]]}"><figcaption>${inline(f[1])}</figcaption></figure>`;
    else if (r.startsWith("### ")) html += `<h3>${inline(r.slice(4))}</h3>`;
    else if (r.startsWith("## ")) html += `<h2>${inline(r.slice(3))}</h2>`;
    else if (r.startsWith("> ")) html += `<p class="nota">${inline(r.slice(2))}</p>`;
    else if (r.trim()) html += `<p>${inline(r)}</p>`;
  }
  return html + (lista ? "</ul>" : "");
}

async function schermate(browser, lingua) {
  const dati = fs.mkdtempSync(path.join(os.tmpdir(), "vigila-"));
  const p = spawn(process.env.VIGILA || "vigila", ["--config", path.join(dati, "config.yaml"), "run"],
    { env: { ...process.env, VIGILA_WOLMUTI_API: "http://127.0.0.1:9" }, stdio: "ignore" });
  try {
    for (let i = 0; ; i++) {
      try { await fetch(URL + "/health"); break; } catch (e) { if (i > 60) throw e; await new Promise((r) => setTimeout(r, 500)); }
    }
    const pagina = await browser.newPage({ viewport: { width: 1080, height: 600 }, deviceScaleFactor: 1.6, locale: TESTI[lingua].locale, timezoneId: "Europe/Rome" });
    const foto = {};
    const scatta = async (nome, clip) => { foto[nome] = (await pagina.screenshot({ fullPage: !clip, clip })).toString("base64"); };
    await pagina.goto(URL);
    await pagina.check("[name=accept]"); await pagina.check("[name=clauses]");
    await pagina.click("button.primary");
    await scatta("vuoto", { x: 0, y: 0, width: 1080, height: 480 });
    await pagina.goto(URL + "/settings/mailbox/new"); await scatta("casella");
    await pagina.goto(URL + "/edit-job"); await scatta("job");
    await pagina.goto(URL); await pagina.click("[name=on]");
    await scatta("oggi");
    await pagina.goto(URL + "/jobs"); await scatta("clienti");
    await pagina.goto(URL + "/jobs/studio-legale-aurora/server-gestionale"); await scatta("dettaglio", { x: 0, y: 0, width: 1080, height: 700 });
    await pagina.close();
    return foto;
  } finally {
    p.kill();
    await new Promise((r) => p.once("exit", r));
  }
}

(async () => {
  const uscita = path.join(ROOT, "docs");
  const browser = await chromium.launch();
  for (const [lingua, x] of Object.entries(TESTI)) {
    const corpo = rendi(fs.readFileSync(path.join(__dirname, x.md), "utf8"), await schermate(browser, lingua));
    const pagina = await browser.newPage();
    await pagina.setContent(`<!doctype html><html lang="${lingua}"><meta charset="utf-8"><title>Vigila Backup - ${x.sotto}</title><style>${CSS}</style><div class="cop">${ICONA}<div><h1>Vigila Backup <span class="beta">BETA</span></h1><p>${x.sotto} · ${x.v} ${VERSIONE} · by wolmuti</p></div></div>${corpo}</html>`);
    await pagina.pdf({ path: path.join(uscita, x.pdf), preferCSSPageSize: true, printBackground: true });
    await pagina.close();
    console.log(x.pdf);
  }
  await browser.close();
})();
