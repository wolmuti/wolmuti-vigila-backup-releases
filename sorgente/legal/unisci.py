"""Rifà il file unico LICENZA-LICENSE.txt, mostrato dagli installer, dalle condizioni nelle cinque lingue."""
import pathlib
Q = pathlib.Path(__file__).parent
FILE = [("ITALIANO", "CONDIZIONI-IT.txt"), ("ENGLISH", "CONDITIONS-EN.txt"), ("FRANÇAIS", "CONDITIONS-FR.txt"), ("PORTUGUÊS", "CONDICOES-PT.txt"), ("ESPAÑOL", "CONDICIONES-ES.txt")]
testa = "ITALIANO, ENGLISH, FRANÇAIS, PORTUGUÊS, ESPAÑOL: " + "tutte le lingue sono qui sotto / all languages are below."
(Q / "LICENZA-LICENSE.txt").write_text("\ufeff" + testa + "".join(f"\n\n========== {n} ==========\n\n{(Q / f).read_text(encoding='utf-8').strip()}" for n, f in FILE) + "\n", encoding="utf-8")
