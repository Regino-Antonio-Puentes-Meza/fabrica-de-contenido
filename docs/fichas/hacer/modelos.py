"""Los modelos que salen en las fichas: los nueve de la fábrica, los de «Semillas» con otra ropa u otro pelo, y unos cuantos genéricos hechos con una frase
(ejemplos.json). Todo con las mismas funciones que usan los vídeos (herramientas/munecos.py), en una carpeta de datos aparte.

    python docs/fichas/hacer/modelos.py <carpeta de modelos>          deja ahí los modelos, y en hechos.json qué salió de cada frase y qué hubo que avisar"""
import json
import os
import shutil
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

AQUI, A = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
sys.path.insert(0, str(AQUI.parents[2] / "herramientas"))
import munecos as M  # noqa: E402


def vestido(x: tuple) -> dict:
    quien, n, ropa = x
    f = M._uno(quien)
    g, avisos, frase = M._se_pone(f, ropa) if ropa else (f, [], "")
    M._pon_modelo(f, M._hecho(f, g) if ropa else M.MODELOS, A, f"{quien}-{n}")
    return {"foto": f"ropa-{quien}-{n}.jpg", "titulo": ropa if ropa in f["vestuario"] else "", "dice": frase, "avisos": avisos}


def generico(x: tuple) -> dict:
    n, frase = x
    r = M.crea(frase)
    f = r["ficha"]
    M._pon_modelo(f, M._sitio(f), A, f"frase-{n}")
    return {"foto": f"frase-{n}.jpg", "dice": frase, "liso": M.liso(f), "avisos": r["avisos"], "cuantos": f["parecido"]["cuantos"], "con": f["parecido"]["con"]}


if __name__ == "__main__":
    A.mkdir(parents=True, exist_ok=True)
    for f in M.MODELOS.iterdir():
        shutil.copyfile(f, A / f.name)
    E = json.loads((AQUI / "ejemplos.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory(prefix="fichas-") as t:
        os.environ["NOCTURNO_DATOS"] = t
        with ProcessPoolExecutor(6) as P:
            ropa = {q: P.map(vestido, [(q, n, x) for n, x in enumerate(xs)]) for q, xs in E["ropa"].items()}
            frases = P.map(generico, enumerate(E["frases"]))
            sale = {"ropa": {q: list(v) for q, v in ropa.items()}, "frases": list(frases)}
    (A / "hechos.json").write_text(json.dumps(sale, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    for x in (*(y for v in sale["ropa"].values() for y in v), *sale["frases"]):
        print(x["foto"], "·", x["dice"], "·", "; ".join(x["avisos"]))
