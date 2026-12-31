// Manuali in PDF, con schermate prese dal programma vero (dati di esempio).
// Uso: VIGILA=percorso/di/vigila node docs/manuale/genera.cjs    (serve Playwright con Chromium)
const { chromium } = require("playwright");
const { spawn } = require("child_process");
const fs = require("fs"), os = require("os"), path = require("path");

const ROOT = path.resolve(__dirname, "../..");
const VERSIONE = fs.readFileSync(path.join(ROOT, "vigila/__init__.py"), "utf8").match(/"(.+)"/)[1];
const LOGO = fs.readFileSync(path.join(ROOT, "vigila/web/static/logo-scuro.png")).toString("base64");
const URL = "http://localhost:8420";
const TESTI = {
  it: { sotto: "Manuale d'uso", v: "versione", locale: "it-IT" },
  en: { sotto: "User guide", v: "version", locale: "en-GB" },
  fr: { sotto: "Manuel d'utilisation", v: "version", locale: "fr-FR" },
  pt: { sotto: "Manual de utilização", v: "versão", locale: "pt-PT" },
  es: { sotto: "Manual de uso", v: "versión", locale: "es-ES" },
};
const carattere = (n) => `@font-face{font-family:${n};font-weight:100 900;src:url(data:font/woff2;base64,${fs.readFileSync(path.join(ROOT, "vigila/web/static/font", n.toLowerCase() + ".woff2")).toString("base64")})}`;

const CSS = `${carattere("Inter")}${carattere("Montserrat")}@page{size:A4;margin:18mm 18mm 20mm}body{font-family:Inter,sans-serif;color:#0B1F3A;font-size:10.5pt;line-height:1.55;margin:0}
h1,h2,h3,.beta{font-family:Montserrat,sans-serif}.cop{background:#0B1F3A;color:#fff;border-radius:12px;padding:26px 30px;display:flex;gap:22px;align-items:center;margin-bottom:22px}.cop img{width:84px;flex:none}
.cop h1{margin:0;font-size:23pt;line-height:1.15}.cop p{margin:6px 0 0;color:#B4C6DE}.beta{background:#5BB8FF;color:#0B1F3A;font-weight:800;font-size:9pt;padding:2px 8px;border-radius:5px;vertical-align:middle}
h2{font-size:15pt;margin:24px 0 6px;break-after:avoid}h3{font-size:11.5pt;margin:14px 0 4px;break-after:avoid}p{margin:6px 0}li{margin:3px 0}ul{padding-left:20px;margin:6px 0}
figure{margin:12px 0;break-inside:avoid}figure img{width:100%;border:1px solid #DCE3EC;border-radius:8px}figcaption{font-size:9pt;color:#4F5B70;margin-top:4px}
.nota{background:#E6F2FC;border-radius:8px;padding:10px 14px;break-inside:avoid}code{background:#F3F5F8;border-radius:5px;padding:1px 4px;font-size:9.5pt}`;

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
    const pagina = await browser.newPage({ viewport: { width: 1080, height: 640 }, deviceScaleFactor: 1.5, locale: TESTI[lingua].locale, timezoneId: "Europe/Rome" });
    const foto = {};
    const scatta = async (nome, clip) => { foto[nome] = (await pagina.screenshot({ fullPage: !clip, clip })).toString("base64"); };
    await pagina.goto(URL);
    await pagina.check("[name=accept]"); await pagina.check("[name=clauses]");
    await pagina.click("button.primary");
    await scatta("vuoto", { x: 0, y: 0, width: 1080, height: 470 });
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
    const testi = JSON.parse(fs.readFileSync(path.join(ROOT, `vigila/i18n/${lingua}.json`), "utf8"));
    const md = fs.readFileSync(path.join(ROOT, `vigila/web/texts/manual-${lingua}.md`), "utf8").replace(/\[\[(.+?)\]\]/g, (_, k) => testi[k]);
    const corpo = rendi(md, await schermate(browser, lingua));
    const pagina = await browser.newPage();
    await pagina.setContent(`<!doctype html><html lang="${lingua}"><meta charset="utf-8"><title>Wolmuti Vigila Backup BETA - ${x.sotto}</title><style>${CSS}</style><div class="cop"><img src="data:image/png;base64,${LOGO}" alt=""><div><h1>Wolmuti Vigila Backup <span class="beta">BETA</span></h1><p>${x.sotto} · ${x.v} ${VERSIONE} · wolmuti.com</p></div></div>${corpo}</html>`);
    await pagina.pdf({ path: path.join(uscita, `WolmutiVigilaBackup_${VERSIONE}_manual_${lingua}.pdf`), preferCSSPageSize: true, printBackground: true });
    await pagina.close();
    console.log(lingua);
  }
  await browser.close();
})();
