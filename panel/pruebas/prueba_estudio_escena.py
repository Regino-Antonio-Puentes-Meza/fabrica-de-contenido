"""    python panel/pruebas/prueba_estudio_escena.py

Lo que se puede comprobar sin Blender del modo «3D realista» (motor/taller/estudio): que la misma semilla da siempre el mismo personaje
y otra da otro, que piel, pelo, ropa y altura no piden un cuerpo nuevo, que un personaje se entiende igual venga en campos, en la forma del 2D
o en una frase, que los recurrentes no cambian si no se pide, que cada objeto del JSON se resuelve al que es (o queda pendiente, nunca a otro
parecido), y que los JSON de ejemplo piden cosas que existen o las dejan anotadas."""
import ast
import json
import re
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
EST = RAIZ / "motor" / "taller" / "estudio"
sys.path.insert(0, str(EST))
sys.stdout.reconfigure(encoding="utf-8")

import libreria as LB  # noqa: E402
import reparto as RP  # noqa: E402
import variacion as V  # noqa: E402

fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


base = RP.ficha("ref_hombre", [], "")[0]
original = json.dumps(base, sort_keys=True)
pide = json.loads((EST / "ejemplos" / "obra_tunel_lluvia_001.json").read_text(encoding="utf-8"))["personajes"][0]
avisos: list[str] = []
cuerpo, capa = V.personaje(pide, base, avisos)
comprueba("la misma semilla, la misma persona", (cuerpo, capa) == V.personaje(pide, base, []))
otro = V.personaje({**pide, "seed": 48214}, base, [])
comprueba("otra semilla, otra cara", capa["rasgos"] != otro[1]["rasgos"])
comprueba("…y el mismo cuerpo: la cara son deslizadores", V.huella(cuerpo) == V.huella(otro[0]))
comprueba("la ficha de la librería no se toca", json.dumps(base, sort_keys=True) == original)
comprueba("todo lo que pide el JSON de ejemplo se entiende", not avisos, avisos)
comprueba("el overol, naranja", capa["colores"]["arriba"] == V.COLOR["naranja"] and capa["ropa"]["entero"] == "male_worksuit01", capa["ropa"])
comprueba("los rasgos, entre -1 y 1", all(-1 <= v <= 1 for v in capa["rasgos"].values()))
comprueba("con variación 0 queda la cara de la base", V.personaje({"seed": 5, "rasgos": {"rostro_variacion": 0}}, base, [])[1]["rasgos"] == V.separa(base)[1]["rasgos"])

# si cambia el código que fabrica a un personaje, los guardados no valen. `variacion`, `reparto` y `escena` deciden qué se pide, no cómo se hace
locales = {m for f in V.CODIGO if f[0] != "." for m in re.findall(r"^\s*(?:from|import) (\w+)", (EST / f).read_text(encoding="utf-8"), re.M) if (EST / f"{m}.py").exists()} - {"variacion", "reparto", "escena"}
comprueba("si cambia el código que hace personajes, los guardados no valen", locales <= {f[:-3] for f in V.CODIGO}, locales - {f[:-3] for f in V.CODIGO})

# el cuerpo es genérico: nada de esto pide otra malla ni otro esqueleto
h0 = V.huella(V.personaje({"libre": True, "seed": 1}, base, [])[0])
for que, p in {"tono de piel": {"rasgos": {"tono_piel": "muy_oscuro"}}, "pelo": {"rasgos": {"cabello_estilo": "largo_rizado", "cabello_color": "rubio"}}, "ropa": {"ropa": {"estilo": "epoca"}}, "altura": {"rasgos": {"altura": 1.9}}, "ojos, gafas y bigote": {"rasgos": {"ojos": "verde", "gafas": True, "bigote": True}}}.items():
    av: list[str] = []
    c, k = V.personaje({"libre": True, "seed": 1, **p}, base, av)
    comprueba(f"cambiar {que} no cambia el cuerpo", V.huella(c) == h0 and not av, av)
comprueba("la edad y la complexión, sí", len({V.huella(V.personaje({"libre": True, "seed": 1, "rasgos": x}, base, [])[0]) for x in ({}, {"edad": 72}, {"cuerpo_complexion": "corpulento"})}) == 3)
comprueba("dos edades cercanas comparten cuerpo", V.huella(V.personaje({"rasgos": {"edad": 70}}, base, [])[0]) == V.huella(V.personaje({"rasgos": {"edad": 74}}, base, [])[0]))
una, dos = (V.personaje({"libre": True, "seed": 4, "ropa": {"prenda": q}}, base, [])[1] for q in ("traje", "camiseta"))
comprueba("pedir otra ropa no le cambia la cara, la piel ni el pelo", all(una[q] == dos[q] for q in ("rasgos", "piel", "pelo", "ojos", "altura")) and una["ropa"] != dos["ropa"])
gentes = [V.personaje({"libre": True, "seed": s}, base, [])[1] for s in range(40)]
comprueba("cuarenta semillas, sin dos iguales", len({json.dumps(g, sort_keys=True) for g in gentes}) == 40)
comprueba("y con variedad de piel, pelo y ropa", len({g["piel"] for g in gentes}) >= 5 and len({g["pelo"]["peinado"] for g in gentes}) >= 4 and len({V.piezas(g)[0] for g in gentes}) >= 3)

# cada prenda, peinado y estilo que se puede pedir da piezas del armario, en él y en ella
for quien in ("ref_hombre", "ref_mujer"):
    b = RP.ficha(quien, [], "")[0]
    mal = []
    for p in [{"ropa": {"prenda": q}} for q in [*V.PRENDA, *V.IGUAL_PRENDA]] + [{"ropa": {"abajo": q}} for q in V.ABAJO] + [{"ropa": {"calzado": q}} for q in V.CALZADO] + [{"ropa": {"estilo": q}} for q in [*V.ESTILO, *V.IGUAL_ESTILO]] + [{"rasgos": {"cabello_estilo": q}} for q in V.PEINADO]:
        av = []
        k = V.personaje({"libre": True, **p}, b, av)[1]
        z = V.piezas(k)
        if av or not any(x.startswith(("arriba|", "entero|", "cosido|")) for x in z) or not any(x.startswith(("abajo|", "entero|", "cosido|")) for x in z) or len(z) != len(set(z)): mal.append((p, z, av))
    comprueba(f"{quien}: todo lo que se puede pedir viste", not mal, mal[:2])
raros: list[str] = []
V.personaje({"seed": 1, "rasgos": {"tono_piel": "violeta", "cabello_estilo": "cresta"}, "ropa": {"prenda": "armadura"}}, base, raros)
comprueba("lo que no existe se avisa y no se cae", len(raros) == 3, raros)

# una frase
FRASES = {
    "Mujer mayor, delgada, de piel morena, pelo rizado largo pelirrojo, vestido rojo largo y botas negras; camina nerviosa": {"sexo": "mujer", "rasgos": {"edad": 70, "cuerpo_complexion": "delgado", "tono_piel": "morena", "cabello_estilo": "rizado_largo", "cabello_color": "pelirrojo"}, "ropa": {"prenda": "vestido_largo", "color": "rojo", "calzado": "botas", "color_calzado": "negras"}},
    "hombre de 35 años, calvo, con bigote y gafas, traje azul marino con camisa blanca": {"sexo": "hombre", "rasgos": {"edad": 35, "cabello_estilo": "calvo", "bigote": True, "gafas": True}, "ropa": {"prenda": "traje", "color": "azul_marino", "color2": "blanca"}},
    "niña rubia con coleta, camiseta amarilla a rayas, pantalón corto azul claro": {"sexo": "mujer", "rasgos": {"edad": 9, "cabello_color": "rubio", "cabello_estilo": "coleta"}, "ropa": {"prenda": "camiseta", "color": "amarilla", "patron": "rayas", "abajo": "corto", "color_abajo": "azul_claro"}},
    "señora vestida de gala, corre bajo la lluvia": {"sexo": "mujer", "rasgos": {"edad": 52}, "ropa": {"estilo": "formal"}},
}
for q, sale in FRASES.items():
    av = []
    s = RP.frase(q, av)
    comprueba(f"«{q[:44]}…»", s == sale and not av, (s, av))
av = []
RP.frase("hombre con barba y sombrero", av)
comprueba("lo que no va con la persona en 3D realista se avisa", len(av) == 2, av)
av = []
RP.frase("camarero gordo con pajarita", av)
comprueba("y lo que no se entiende, también", len(av) == 1 and "pajarita" in av[0], av)
for q, x in (("ejecutiva de 40 años", "mujer"), ("una policía rubia", "mujer"), ("profesor calvo", "hombre"), ("una persona mayor", None), ("vestido rojo", None)):
    comprueba(f"«{q}» → {x or 'no lo dice'}", RP.frase(q).get("sexo") == x, RP.frase(q))
s = RP.frase("niña con trenzas negras y camiseta a rayas rojas y blancas")
comprueba("trenzas, y rayas de dos colores", s["rasgos"]["cabello_estilo"] == "trenzas" and s["rasgos"]["cabello_color"] == "negras" and s["ropa"]["color"] == "rojas" and s["ropa"]["color2"] == "blancas", s)

# lo que no se dice, creíble: ni pelo naranja con piel morena, ni una rubia sin decir la piel de las oscuras
def sale(f, n): return RP.Reparto(RP.ficha, None, str(n)).quien({"personaje_id": "x", "descripcion": f}, [])


oscuros = {V.PELO[x] for x in ("negro", "oscuro", "castano_oscuro")}
comprueba("con la piel oscura, pelo y ojos oscuros si no se dicen otros", all(sale("mujer de piel oscura", n)["capa"]["pelo"]["color"] in oscuros for n in range(12)) and sale("mujer de piel oscura, pelo rubio", 1)["capa"]["pelo"]["color"] == V.PELO["rubio"])
comprueba("rubia, sin decir la piel: de las claras", all(sale("niña rubia", n)["capa"]["piel"] in list(V.PIEL.values())[:3] for n in range(12)))
gordo, normal = sale("hombre gordo", 1), sale("hombre", 1)
comprueba("un gordo lo es de cuerpo y de cara", gordo["cuerpo"]["rasgos"].get("stomach/stomach-pregnant-incr", 0) > 0.3 and "stomach/stomach-pregnant-incr" not in normal["cuerpo"]["rasgos"] and gordo["capa"]["rasgos"]["rasgo_carrillos"] >= 0.7, gordo["cuerpo"]["rasgos"])

# qué va por dentro de qué
def pares(f): return [[q.split("|")[0] for q in x.split("§")[1:]] for x in V.parejas(sale(f, 1)["capa"])]


for f, x in (("mujer con camiseta blanca, vaqueros y botas", [["abajo", "arriba"], ["abajo", "calzado"]]), ("mujer con camiseta blanca, vaqueros y botines", [["abajo", "arriba"], ["calzado", "abajo"]]), ("obrero con overol y botas", [["calzado", "entero"]]), ("niña con camiseta, falda y zapatillas", [["arriba", "abajo"]]), ("niño con camiseta, pantalón corto y zapatillas", [["abajo", "arriba"]])):
    comprueba(f"«{f}»: lo de dentro, por dentro", pares(f) == x, pares(f))

# la forma del 2D (motor/API.md § 5), y las dos juntas
J = RP.une_2d({"personajes": [{"personaje_id": "rey", "animacion": "caminar", "rasgos": {"edad": 62}}], "reparto": {"rey": {"cuerpo": "tunica", "ancho": 1.1, "altura": 1.75, "ropa": {"color": "#b3121d", "color2": "#f2c230"}, "pelo": "largo", "colorPelo": "#6b3a1d", "piel": "#f2c3a4"}, "guardia": "hombre joven, overol azul"}})
comprueba("el reparto del 2D se une a los personajes por su nombre", [p["personaje_id"] for p in J["personajes"]] == ["rey", "guardia"] and J["personajes"][0]["animacion"] == "caminar" and "reparto" not in J)
R = RP.Reparto(RP.ficha, None, "prueba")
rey = R.quien({k: v for k, v in J["personajes"][0].items() if k != "rasgos"}, [])
comprueba("el rey del 2D: túnica de su rojo, con su piel y su pelo", rey["base"] == "ref_hombre" and rey["capa"]["ropa"]["entero"] == "tunica" and rey["capa"]["colores"]["arriba"] == "#b3121d" and rey["capa"]["piel"] == "#f2c3a4" and rey["capa"]["pelo"]["color"] == "#6b3a1d", rey["capa"])
comprueba("y el guardia sale de su frase", R.quien(J["personajes"][1], [])["capa"]["ropa"]["entero"] == "male_worksuit01")

# recurrentes
with tempfile.TemporaryDirectory() as t:
    fijo = Path(t) / "reparto.json"
    ana = {"personaje_id": "ana", "descripcion": "mujer joven, piel oscura, pelo rizado largo, vestido verde"}
    sueltas = [RP.Reparto(RP.ficha, None, e).quien(ana, [])["capa"] for e in ("uno", "dos")]
    comprueba("sin marcarla, en cada escena sale otra (con lo que se pide)", sueltas[0]["rasgos"] != sueltas[1]["rasgos"] and sueltas[0]["piel"] == sueltas[1]["piel"])
    R1 = RP.Reparto(RP.ficha, fijo, "uno")
    ana1 = R1.quien({**ana, "recurrente": True}, [])
    R1.guarda()
    R2 = RP.Reparto(RP.ficha, fijo, "dos")
    av = []
    ana2 = R2.quien({"personaje_id": "ana", "recurrente": True, "descripcion": "mujer rubia con traje"}, av)
    comprueba("recurrente: en otra escena, la misma aunque el guion diga otra cosa", (ana1["cuerpo"], ana1["capa"]) == (ana2["cuerpo"], ana2["capa"]) and len(av) == 1, av)
    otra = R2.quien({"personaje_id": "ana", "cambios": "cambio de ropa: traje negro"}, [])["capa"]
    comprueba("«cambio de ropa» cambia la ropa y nada más", otra["ropa"]["arriba"] == "male_elegantsuit01" and otra["colores"]["arriba"] == V.COLOR["negro"] and all(otra[q] == ana1["capa"][q] for q in ("piel", "pelo", "rasgos", "ojos", "altura")), otra)
    vieja = R2.quien({"personaje_id": "ana", "cambios": {"envejece": 40}}, [])
    comprueba("«envejece»: más años y canas, con su misma cara y su ropa", vieja["cuerpo"]["cuerpo"]["age"] > ana1["cuerpo"]["cuerpo"]["age"] and vieja["capa"]["pelo"]["canas"] > 0.3 and vieja["capa"]["rasgos"] == ana1["capa"]["rasgos"] and vieja["capa"]["ropa"] == ana1["capa"]["ropa"], vieja["capa"]["pelo"])
    comprueba("y el cambio no se queda para la siguiente", R2.quien({"personaje_id": "ana"}, [])["capa"] == ana1["capa"])

gente = [V.extra(s, 3) for s in range(1000, 1050)]
comprueba("cada extra sale igual de su semilla", gente == [V.extra(s, 3) for s in range(1000, 1050)])
comprueba("cincuenta extras, sin dos iguales", len({json.dumps(g) for g in gente}) == 50)
extras = [V.personaje(V.arquetipo(n), RP.ficha(V.arquetipo(n)["libreria_base"], avisos, "")[0], avisos) for n in range(V.ARQUETIPOS)]
comprueba("ocho extras distintos", len({json.dumps(e, sort_keys=True) for e in extras}) == V.ARQUETIPOS and not avisos, avisos)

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
    for p in RP.une_2d(j)["personajes"]:
        av: list[str] = []
        RP.Reparto(RP.ficha, None, f.stem).quien(p, av)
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
