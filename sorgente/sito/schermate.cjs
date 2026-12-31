// Schermate per la pagina del sito, dalla demo. Uso: node sito/schermate.cjs ../v<versione>/demo
// Serve Playwright e ImageMagick.
const { chromium } = require("playwright");
const { execFileSync } = require("child_process");
const fs = require("fs"), path = require("path");

(async () => {
  const demo = path.resolve(process.argv[2]);
  const browser = await chromium.launch({ args: ["--allow-file-access-from-files"] });
  await Promise.all(["it", "en", "fr", "pt", "es"].map(async (l) => {
    const page = await browser.newPage({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1.25 });
    const viste = [["inizio", "index"], ["clienti", "jobs"], ["dettaglio", "jobs-farmacia-del-ponte-gestionale-farmacia"]];
    for (const [nome, file] of viste) {
      await page.goto(`file://${demo}/${l}-${file}.html`);
      await page.addStyleTag({ content: "#avviso-demo{display:none}" });
      const png = path.join(demo, "assets", `schermata-${nome}-${l}.png`);
      await page.screenshot({ path: png });
      execFileSync("convert", [png, "-quality", "88", png.replace(/png$/, "webp")]);
      fs.rmSync(png);
    }
  }));
  await browser.close();
})();
