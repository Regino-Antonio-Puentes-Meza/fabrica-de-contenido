"""Los números de las láminas, sacados de donde se miden: el parecido y las siluetas (herramientas/parecido.py) y lo que tarda un fotograma (coste.mjs).

    python docs/muestra-personajes/datos.py <fotos>          escribe <fotos>/datos.json, que es lo que lee lamina.js"""
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1] / "herramientas"))
import parecido  # noqa: E402

F, N, H = Path(sys.argv[1]), ("nina", "abuelo", "zorro", "robot"), ("progra", "rey", "guardia", "banquero")
lee = lambda f: json.loads((AQUI / f).read_text(encoding="utf-8"))
cerca = lambda ps: [{"nombre": p["nombre"], "con": c["con"], "de": c["de"], "n": len(c["en"]), "pasa": c["pasa"]} for p in ps for c in parecido.mira(p)["cerca"][:1]]
todos, sale = lee("rasgos.json"), {"conocidos": len(parecido.conocidos()), "de_tela": sum(q["acabado"] in parecido.DE_TELA for q in parecido.conocidos()), "tope": parecido.TOPE, "solape": parecido.SOLAPE}
sil = {f"{d}-{n}": parecido.silueta(F / f"silueta-{d}-{n}.png") for d, ns in (("tela", N), ("semillas", N), ("papel", N), ("hoy", H)) for n in ns}
for i, d in enumerate(("tela", "semillas", "papel", "hoy")):
    suyas = [f"{d}-{n}" for n in (N if d != "hoy" else H)]; hoy = [f"hoy-{n}" for n in H]
    entre = max(parecido.solape(sil[a], sil[b]) for k, a in enumerate(suyas) for b in suyas[k + 1:])
    ms = [json.loads((F / f"coste-{d}-{v}.json").read_text(encoding="utf-8"))["mediana"] for v in (1, 2)]
    sale[d] = {"cerca": cerca(todos[i * 4:i * 4 + 4] if d != "hoy" else lee("rasgos-hoy.json")), "entre": round(entre), "con_hoy": None if d == "hoy" else round(max(parecido.solape(sil[a], sil[b]) for a in suyas for b in hoy)), "ms": round(sum(ms) / 2)}
(F / "datos.json").write_text(json.dumps(sale, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n"); print(json.dumps(sale, ensure_ascii=False)[:900])
