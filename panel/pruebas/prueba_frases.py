"""    python panel/pruebas/prueba_frases.py

De la frase a la escena, entera y sin Blender (motor/taller/estudio/pedido.py): las frases con que se pidió el agua, el mar, la tierra y las
manos, y otras inventadas después. De cada una sale quién hay, qué hace cada uno, con qué, dónde y con qué tiempo; todo lo que nombra se sabe
pintar; la misma frase da siempre la misma escena; y ninguna está escrita en el código. Y las mismas piezas, combinadas de otra manera, salen
igual de bien: quién, qué, con qué y sobre qué van cada uno por su lado."""
import ast
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
try:
    import numpy as np  # noqa: F401
except ImportError:
    print("SIN NUMPY: no se puede probar (viene con Blender; aquí, python3-numpy)")
    sys.exit(0)

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from esqueletos import EST  # noqa: E402
import indicacion as IN  # noqa: E402
import pedido as PD  # noqa: E402
import trabajos as TR  # noqa: E402
import valida as VA  # noqa: E402

fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


def lee(frase: str) -> dict:
    return PD.lee({"escena_id": "x", "indicacion": frase}, [])


def falta(pide, hay, donde: str = "") -> list:
    """Lo que se pide y no está, o está de otra manera. En las listas, lo mismo y en el mismo orden; los números, casi iguales."""
    if isinstance(pide, dict):
        return [x for k, v in pide.items() for x in falta(v, (hay or {}).get(k) if isinstance(hay, dict) else None, f"{donde}.{k}")]
    if isinstance(pide, list):
        return [f"{donde}: {len(pide)} y hay {len(hay or [])}"] if len(pide) != len(hay or []) else [x for i, (a, b) in enumerate(zip(pide, hay)) for x in falta(a, b, f"{donde}[{i}]")]
    bien = abs(pide - hay) < 0.011 if isinstance(pide, float) and isinstance(hay, (int, float)) else pide == hay
    return [] if bien else [f"{donde}: {pide!r} y hay {hay!r}"]


def trabajo(J: dict) -> dict:
    return TR.lee(next(p["trabajo"] for p in J["personajes"] if "con" not in (p.get("trabajo") or {"con": 0})), None, 1)


# lo que tiene que salir de cada una: `W`, el trabajo, ya entendido; lo demás, tal como queda en el JSON
FRASES = {
    "Regi cava un hoyo hondo en tierra húmeda, cansado, y deja el montón a su izquierda": dict(personajes=[{"principal": "Regi"}], W=dict(verbo="cavar", herramienta="pala", material="tierra_humeda", forma="hoyo", lado="izquierda", animo="cansado")),
    "Key hace un hoyo en la arena con las manos, junto a la orilla, y se le llena de agua": dict(personajes=[{"principal": "Key"}], W=dict(verbo="cavar", herramienta="manos", material="arena_humeda", agua="mana"), mar={"situacion": "orilla"}),
    "Una mujer mayor planta un árbol y tapa las raíces con la pala": dict(personajes=[{"descripcion": "Una mujer mayor"}], W=dict(verbo="plantar", herramienta="pala", que="arbolito")),
    "Dos hombres abren una zanja de tres metros bajo la lluvia": dict(personajes=[{"personaje_id": "hombre_1"}, {"trabajo": {"con": "hombre_1"}}], W=dict(verbo="cavar", forma="zanja", largo=3.0, material="tierra_humeda", agua="llueve"), escenario={"clima": {"condicion": "lluvia"}}),
    "Un hombre cruza un arroyo con el agua por la rodilla cargando una caja": dict(personajes=[{"hace": [{"cruza": "arroyo"}], "lleva": "caja"}], agua={"tipo": "arroyo", "hasta": "rodilla"}),
    "Temporal: las olas rompen contra las rocas y mojan el muelle": dict(personajes=[], mar={"estado": "temporal", "situacion": "rocas", "muelle": True}, escenario={"clima": {"condicion": "tormenta"}}),
    "Una niña coge un cubo con asa, lo llena en el mar y se lo da a su padre": dict(personajes=[{"descripcion": "Una niña", "hace": [{"coge": "cubo"}, {"llena": "cubo", "en": "agua"}, {"da": "cubo", "a": "padre"}]}, {"personaje_id": "padre"}], mar={"situacion": "orilla"}),
    # las tres que pone de ejemplo la regla de la fase
    "Cava rápido una zanja de dos metros en barro": dict(personajes=[{}], W=dict(verbo="cavar", forma="zanja", largo=2.0, material="barro")),
    "El mar golpea las rocas al atardecer": dict(personajes=[], mar={"situacion": "rocas"}, escenario={"clima": {"hora_dia": "atardecer"}}),
    "Cruza el río con el agua por la rodilla": dict(personajes=[{"hace": [{"cruza": "rio"}]}], agua={"tipo": "rio", "hasta": "rodilla"}),
    # y otras, inventadas después
    "Un anciano quita la nieve delante de su cabaña con una pala y la echa a su derecha": dict(personajes=[{"descripcion": "Un anciano"}], W=dict(verbo="palear", herramienta="pala", material="nieve", forma="capa", lado="derecha"), _lugar={"obras": [{"que": "cabana"}]}),
    "Dos mujeres llevan un cofre entre las dos por la orilla de un lago al atardecer": dict(personajes=[{"hace": [{"coge": "cofre", "con": "mujer_2", "ya": True}]}, {"personaje_id": "mujer_2"}], agua={"tipo": "lago"}, escenario={"clima": {"hora_dia": "atardecer"}}),
    "La calle de un pueblo se inunda y un cartero la cruza con el agua por los tobillos": dict(personajes=[{"personaje_id": "cartero", "hace": [{"cruza": "calle"}]}], agua={"tipo": "inundacion", "hasta": "tobillo"}, _lugar={"obras": [{"que": "casa"}]}),
    "Un hombre desentierra un cofre en el desierto con un pico": dict(personajes=[{}], W=dict(verbo="desenterrar", herramienta="pico", que="cofre", material="arena"), _lugar={"relieve": {"que": "dunas"}}),
    "Una mujer rastrilla la hierba junto a una cascada": dict(personajes=[{}], W=dict(verbo="rastrillar", herramienta="rastrillo"), agua={"tipo": "cascada"}),
    "Dos surfistas caminan por la orilla de la playa con sus tablas de surf bajo el brazo": dict(personajes=[{"lleva": {"que": "tabla de surf", "modo": "costado"}}, {"lleva": {"que": "tabla de surf 2", "modo": "costado"}}], mar={"situacion": "orilla"}),
    "Un surfista coge su tabla y corre hacia el mar": dict(personajes=[{"hace": [{"coge": "tabla de surf"}, {"corre": "agua"}]}], mar={"situacion": "orilla"}),
    "Dos amigas cruzan corriendo una avenida con palmeras": dict(personajes=[{"hace": [{"corre": "otra acera"}]}] * 2, _lugar={"plantas": [{"que": "palmera"}], "obras": [{"que": "edificio"}]}),
    "Un jardinero recoge su azada del suelo, da un paseo y vuelve a posar la azada en el suelo": dict(personajes=[{"hace": [{"coge": "azada"}, {"verbo": "pasea"}, {"deja": "azada"}]}]),
    "Un hombre empuja un sofá por la calle de un pueblo": dict(personajes=[{"lleva": "sofá"}], _lugar={"obras": [{"que": "casa"}]}),
}

print("Cada frase, su escena")
for frase, pide in FRASES.items():
    J = lee(frase)
    mal = falta({k: v for k, v in pide.items() if k != "W"}, J) + (falta(pide["W"], trabajo(J), "trabajo") if "W" in pide else [])
    v = VA.valida(frase)
    comprueba(f"«{frase}»", not mal and v["cuentas"]["no"] == 0 and json.dumps(lee(frase), sort_keys=True, default=str) == json.dumps(J, sort_keys=True, default=str), (mal, v["veredicto"]))


def textos(f: Path) -> str:
    """Lo escrito entre comillas en un fichero, sin las explicaciones de cada función."""
    t = ast.parse(f.read_text(encoding="utf-8"))
    no = {id(n.body[0].value) for n in ast.walk(t) if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr)}
    return " ¶ ".join(n.value.lower() for n in ast.walk(t) if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in no)


escrito = {f.name: textos(f) for f in EST.glob("*.py")}
suyos = [" ".join(p[i:i + 4]) for frase in FRASES for p in [frase.lower().replace(",", "").split()] for i in range(len(p) - 3)]
hay = [(n, x) for n, t in escrito.items() for x in suyos if x in t]
comprueba("ninguna está escrita en el código, ni un trozo", len(suyos) > 150 and not hay, hay[:6])

print("De una frase, lo que no es el trabajo")
for dice, no, queda in (("cava un hoyo en un pueblo con palmeras", ("pueblo", "palmeras"), "cava un hoyo"), ("quita la nieve delante de su cabaña con una pala", ("delante", "cabaña"), "quita la nieve con una pala"), ("pica la roca, en una cueva", ("cueva",), "pica la roca,")):
    r = IN._sin(dice, no)
    comprueba(f"«{dice}» → «{queda}»", r.rstrip(",") == queda.rstrip(","), r)

print("Las mismas piezas, combinadas")
QUIENES = {"un hombre": 1, "dos mujeres": 2, "una anciana": 1}
SOBRE = {"en la arena": "arena", "en barro": "barro", "en tierra seca": "tierra_seca", "en la nieve": "nieve", "en grava": "grava"}
CON = {"con una pala": "pala", "con un pico": "pico", "con una azada": "azada", "con las manos": "manos"}
FORMAS = {"un hoyo": "hoyo", "una zanja de dos metros": "zanja"}
mal, van = [], 0
for q, n in QUIENES.items():
    for f, forma in FORMAS.items():
        for s, mat in SOBRE.items():
            for c, her in CON.items():
                frase = f"{q} {'cavan' if n > 1 else 'cava'} {f} {s} {c}"
                J = lee(frase[0].upper() + frase[1:])
                W, van = trabajo(J), van + 1
                if (len(J["personajes"]), W["forma"], W["herramienta"]) != (n, forma, her) or not W["material"].startswith(mat.split("_")[0]):
                    mal.append((frase, len(J["personajes"]), W["forma"], W["material"], W["herramienta"]))
comprueba(f"quién, qué, sobre qué y con qué: {van} frases que no ha escrito nadie", not mal, mal[:6])
AGUAS = {"un arroyo": "arroyo", "un río": "rio", "un canal": "canal"}
HASTA = {"por la rodilla": "rodilla", "por los tobillos": "tobillo", "por la cintura": "cintura"}
LLEVA = {"": None, " cargando un saco": "saco", " con una cesta": "cesta"}
mal, van = [], 0
for q, n in QUIENES.items():
    for a, tipo in AGUAS.items():
        for h, hasta in HASTA.items():
            for ll, que in LLEVA.items():
                frase = f"{q} {'cruzan' if n > 1 else 'cruza'} {a} con el agua {h}{ll}"
                J, van = lee(frase[0].upper() + frase[1:]), van + 1
                agua, p = J.get("agua") or {}, J["personajes"]
                lleva = p[0].get("lleva") if p else None
                sale = (len(p), agua.get("tipo"), agua.get("hasta"), lleva.get("que") if isinstance(lleva, dict) else lleva)
                if sale != (n, tipo, hasta, que):
                    mal.append((frase, sale))
comprueba(f"quién cruza qué agua, hasta dónde le llega y qué lleva: {van} frases más", not mal, mal[:6])

print("\nTODO BIEN" if not fallos else f"\nFALLAN {len(fallos)}: " + "; ".join(fallos))
sys.exit(1 if fallos else 0)
