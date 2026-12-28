"""    python panel/pruebas/prueba_estudio_escena.py

Lo que se puede comprobar sin Blender del modo «3D realista» (motor/taller/estudio): que la misma semilla da siempre el mismo personaje
y otra da otro, que cada objeto del JSON se resuelve al que es (o queda pendiente, nunca a otro parecido), y que los JSON de ejemplo
piden cosas que existen o las dejan anotadas."""
import ast
import json
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
EST = RAIZ / "motor" / "taller" / "estudio"
sys.path.insert(0, str(EST))
sys.stdout.reconfigure(encoding="utf-8")

import libreria as LB  # noqa: E402
import variacion as V  # noqa: E402

fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


base = json.loads((EST / "fichas" / "ref_hombre.json").read_text(encoding="utf-8"))
original = json.dumps(base, sort_keys=True)
pide = json.loads((EST / "ejemplos" / "obra_tunel_lluvia_001.json").read_text(encoding="utf-8"))["personajes"][0]
avisos: list[str] = []
a, b = V.ficha(pide, base, avisos), V.ficha(pide, base, [])
otro = V.ficha({**pide, "seed": 48214}, base, [])
comprueba("la misma semilla, la misma ficha", V.huella(a) == V.huella(b))
import re as _re
_locales = {m for f in ("hazlo", "acciones", "extras", "cara", "pelo", "prendas", "materiales", "comun", "esqueleto", "resto", "estados", "agarre") for m in _re.findall(r"^\s*(?:from|import) (\w+)", (V.Path(V.__file__).parent / f"{f}.py").read_text(encoding="utf-8"), _re.M) if (V.Path(V.__file__).parent / f"{m}.py").exists()}
comprueba("si cambia el código que hace personajes, los guardados no valen", _locales <= {f[:-3] for f in V.CODIGO}, _locales - {f[:-3] for f in V.CODIGO})
comprueba("otra semilla, otra cara", a["rasgos"] != otro["rasgos"])
comprueba("la ficha de la librería no se toca", json.dumps(base, sort_keys=True) == original)
comprueba("todo lo que pide el JSON de ejemplo se entiende", not avisos, avisos)
comprueba("el overol, naranja", a["estudio"].get("mono") == V.COLOR["naranja"] and a["ropa"] == ["male_worksuit01"], a["estudio"])
comprueba("los rasgos, entre 0 y 1", all(0 <= v <= 1 for v in a["rasgos"].values()))
comprueba("con variación 0 queda la cara de la base", V.ficha({"seed": 5, "rasgos": {"rostro_variacion": 0}}, base, [])["rasgos"] == base["rasgos"])
raros: list[str] = []
V.ficha({"seed": 1, "rasgos": {"tono_piel": "violeta", "cabello_estilo": "cresta"}, "ropa": {"prenda": "armadura"}}, base, raros)
comprueba("lo que no existe se avisa y no se cae", len(raros) == 3, raros)
gente = [V.extra(s, 3) for s in range(1000, 1050)]
comprueba("cada extra sale igual de su semilla", gente == [V.extra(s, 3) for s in range(1000, 1050)])
comprueba("cincuenta extras, sin dos iguales", len({json.dumps(g) for g in gente}) == 50)
comprueba("ocho cuerpos de extras distintos", len({V.huella(V.ficha(V.arquetipo(n), base, [])) for n in range(V.ARQUETIPOS)}) == V.ARQUETIPOS)

with tempfile.TemporaryDirectory() as t:
    lib = Path(t)
    (lib / "objetos").mkdir()
    for n in ("excavadora", "pala", "tubo_acero", "carro", "camion", "bidon"):
        (lib / "objetos" / f"{n}.blend").write_bytes(b"")
    (lib / "libreria.json").write_text(json.dumps({"carro": {"palabras": ["coche", "auto"]}, "tubo_acero": {"palabras": ["tuberia", "tubos"]}}), encoding="utf-8")
    ind = LB.indice(lib)
    for pedido, sale in (("excavadora_01", "excavadora"), ("objeto_pala_01", "pala"), ("pala_01", "pala"), ("Coche rojo", "carro"), ("camión_2", "camion"), ("bidones", "bidon"), ("tubo_concreto_grande", None), ("semaforo", None), ("carretilla", None)):
        comprueba(f"«{pedido}» → {sale or 'pendiente'}", LB.busca(pedido, ind) == sale, LB.busca(pedido, ind))
    (lib / "objetos" / "tubo_concreto_grande.blend").write_bytes(b"")
    comprueba("en cuanto se modela, se encuentra solo", LB.busca("tubo_concreto_grande", LB.indice(lib)) == "tubo_concreto_grande")

for f in sorted((EST / "ejemplos").glob("*.json")):
    j = json.loads(f.read_text(encoding="utf-8"))
    comprueba(f"{f.stem}: su nombre es su escena_id", j["escena_id"] == f.stem)
    for p in j["personajes"]:
        q = json.loads((EST / "fichas" / f"{'ref_mujer' if 'mujer' in p.get('libreria_base', '') else 'ref_hombre'}.json").read_text(encoding="utf-8"))
        av: list[str] = []
        V.ficha(p, q, av)
        comprueba(f"{f.stem}: {p['personaje_id']} se entiende entero", not av, av)

# los guiones de las obras: todo lo que llaman existe en los generadores, los cambios o la obra
def nombres(fichero: str) -> set[str]:
    return {n.name for n in ast.walk(ast.parse((EST / fichero).read_text(encoding="utf-8"))) if isinstance(n, ast.FunctionDef)}


hay = {"GE": nombres("generadores.py") | {"caja", "material", "bulto", "tubo"}, "CA": nombres("cambios.py"), "ob": nombres("obra.py") | {"az", "esc", "total"}}
for f in sorted((EST / "ejemplos").glob("*.py")):
    arbol = ast.parse(f.read_text(encoding="utf-8"))
    faltan = {f"{n.value.id}.{n.attr}" for n in ast.walk(arbol) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in hay and n.attr not in hay[n.value.id]}
    comprueba(f"{f.stem}: todo lo que llama existe", not faltan, faltan)
    comprueba(f"{f.stem}: tiene SEGUNDOS y haz", {"SEGUNDOS", "haz"} <= {t.id for n in ast.walk(arbol) if isinstance(n, ast.Assign) for q in n.targets for t in ast.walk(q) if isinstance(t, ast.Name)} | {n.name for n in arbol.body if isinstance(n, ast.FunctionDef)})

print("\nTODO BIEN" if not fallos else f"\nFALLAN {len(fallos)}: {fallos}")
sys.exit(1 if fallos else 0)
