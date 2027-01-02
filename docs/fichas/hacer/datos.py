"""Los números de las fichas de diseño, sacados de donde se miden: los colores y las proporciones, de su modelo; el parecido, de la tabla de conocidos; las
siluetas, de sus fotos; y la voz, de su frase grabada (o de la muestra gratuita de Cartesia), ya con el tono y el ritmo de cada uno (no gasta).

    python docs/fichas/hacer/datos.py <fotos> [<carpeta con las siluetas de los personajes de antes>]          escribe <fotos>/datos.json, lo que lee ficha.js"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(RAIZ / "herramientas"), str(RAIZ / "motor" / "munecos")]
import idiomas  # noqa: E402
import munecos  # noqa: E402
import oido  # noqa: E402
import parecido  # noqa: E402

F, ANTES = Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None
RECUERDA = {"catalejo": ["El Gato con Botas"], "ocurrencio": ["Asno"], "yavoy": ["Bluey", "Chase"], "farandula": ["Blu", "Iago", "Zazú"], "edredona": ["Kevin", "Abelardo Montoya"],
            "tulipa": ["Dora", "Coraline"], "bellotti": ["Carl Fredricksen", "Geppetto"], "hojarasco": ["Nick Wilde", "Tails"], "guisandra": ["Baymax", "BMO"]}      # a quién podría recordar el encargo
tabla, fs = parecido.conocidos(), [f for f in munecos._de_serie().values()]
uno = lambda c, q: {"con": c["con"], "de": c["de"], "en": c["en"], "colores": [x for x in (q.get("color"), q.get("color2")) if x]}      # noqa: E731
sale = {"conocidos": len(tabla), "tope": parecido.TOPE, "solape": parecido.SOLAPE, "rasgos": list(parecido.RASGOS), "dice": parecido.DICE, "todos": {}}
for f in fs:
    r, d = munecos.rasgos(f), munecos._mira(f)
    todos = sorted(((munecos._contra(r, q), q) for q in tabla), key=lambda x: -len(x[0]["en"]))
    M, c, ve = d["medidas"], f["colores"], d["vista"]["colores"]
    suyas = [*(f.get("acentos") or []), *(i for i in f["voces"] if i not in (f.get("acentos") or []))]      # primero, la de su país
    pinta = {}
    for k in sorted(ve, key=lambda k: -ve[k]):
        if k in c:
            pinta[c[k]] = pinta.get(c[k], 0) + ve[k]
    voz = [{"idioma": i, "lengua": f"{idiomas.IDIOMAS[i]['idioma']} de {idiomas.IDIOMAS[i]['acento']}", "pais": idiomas.IDIOMAS[i]["acento"], **{k: v[k] for k in ("nombre", "velocidad", "tono", "espera")}, **(oido.mide(munecos.muestra(f["id"], i, ruidos=False)) or {})} for i in suyas for v in [f["voces"][i]]]
    sale["todos"][f["id"]] = {"liso": munecos.liso(f), **{k: f.get(k) for k in ("nombre", "dicho", "sexo", "edad", "signo", "descripcion", "caracter", "humor", "nunca", "frases", "suena")},
                              "talla": f["talla"], "cabezas": round(M["alto"] / (2 * M["radio"][1]), 2), "tope": round(M["tope"] / M["alto"], 4), "iris": c["iris"],
                              "colores": [[h, round(v, 3)] for h, v in sorted(pinta.items(), key=lambda x: -x[1])],
                              "cerca": [uno(*x) for x in todos[:3]], "recuerda": [uno(*x) for x in todos if x[1]["nombre"] in RECUERDA[f["id"]]], "pasa": munecos.originalidad(f)["pasa"], "voz": voz}
sil = {f["id"]: parecido.silueta(F / f"silueta-{f['id']}.png") for f in fs}
pares = sorted(((parecido.solape(sil[a], sil[b]), a, b) for i, a in enumerate(sil) for b in list(sil)[i + 1:]), reverse=True)
sale["entre"] = {"n": round(pares[0][0], 1), "a": pares[0][1], "b": pares[0][2]}
if ANTES:
    de_antes = {p.stem.replace("silueta-hoy-", ""): parecido.silueta(p) for p in ANTES.glob("silueta-hoy-*.png")}
    sale["con_los_de_antes"] = round(max(parecido.solape(a, b) for a in sil.values() for b in de_antes.values()), 1)
(F / "datos.json").write_text(json.dumps(sale, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
for i, x in sale["todos"].items():
    print(f"{i:11} {x['cabezas']} cabezas · el más cercano, {x['cerca'][0]['con']} ({len(x['cerca'][0]['en'])} de 10) · " + " · ".join(f"{v['idioma']} {v['nombre']} {v.get('hz')} Hz, {v.get('silabas')} síl/s" for v in x["voz"]))
print("siluetas: entre ellos", sale["entre"], "· con los de antes", sale.get("con_los_de_antes"))
