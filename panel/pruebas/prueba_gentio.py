"""    python panel/pruebas/prueba_gentio.py

La multitud del estilo «3D realista» (motor/taller/estudio/gentio.py), sin Blender: qué se entiende de una frase que habla de mucha gente y qué
se queda para los demás, cómo es y cómo viste cada uno de los que se repiten, y dónde se pone cada persona: detrás de los protagonistas, nunca
delante de ellos en ningún plano, ni por donde alguien pasa, ni donde ya hay algo."""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
try:
    import numpy as np
except ImportError:
    print("SIN NUMPY: no se puede probar (viene con Blender; aquí, python3-numpy)")
    sys.exit(0)

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "motor" / "taller" / "estudio"))
import gentio as GT  # noqa: E402
import indicacion as IN  # noqa: E402
import pedido as PD  # noqa: E402
import reparto as RP  # noqa: E402
import valida as VA  # noqa: E402
import variacion as V  # noqa: E402

fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


def lee(frase: str, **mas) -> tuple[dict, list]:
    av = []
    return PD.lee({"escena_id": "x", "indicacion": frase, **mas}, av), av


print("Lo que dice la frase")
# de cada una: lo que queda para los demás, cuántos son la multitud, y cómo son si se dice
DICEN = {
    "Una playa llena de gente al sol": ("Una playa al sol", 40, None),
    "Una mujer camina entre la multitud en una plaza": ("Una mujer camina en una plaza", 40, None),
    "Un hombre saluda en una playa abarrotada de turistas": ("Un hombre saluda en una playa", 60, "turistas"),
    "Una calle muy concurrida": ("Una calle", 40, None),
    "Un músico saluda en una plaza con mucha gente alrededor": ("Un músico saluda en una plaza", 30, None),
    "Hay muchísima gente en el mercado": ("en el mercado", 60, None),
    "Una multitud espera en la plaza": ("cuatro personas espera en la plaza", 36, None),
    "Una gran multitud de campesinos mira la iglesia": ("cuatro campesinos mira la iglesia", 56, "campesinos"),
    "Cientos de soldados esperan en el desierto": ("cuatro soldados esperan en el desierto", 116, "soldados"),
    "Cincuenta niños esperan en el patio": ("cuatro niños esperan en el patio", 46, "niños"),
    "Un hombre habla ante el público": ("Un hombre habla", 30, None),
}
for frase, (queda, cuantos, como) in DICEN.items():
    r, M, _ = GT.dicho(frase, IN._persona, IN._empieza)
    comprueba(f"«{frase}»", (r, (M or {}).get("cantidad"), (M or {}).get("descripcion")) == (queda, cuantos, como), (r, M))
r, M, sabe = GT.dicho("Una multitud corre por la calle de un pueblo", IN._persona, IN._empieza)
comprueba("si la que corre es la multitud, corren ocho de verdad, y se dice", r.startswith("ocho personas corre") and M is None and "8 personas" in sabe, (r, M, sabe))
no = ("Una mesa llena de flores", "Una niña coge un cubo lleno de agua", "Una playa llena de palmeras", "Tres mujeres charlan entre los árboles", "Doce hombres esperan en la plaza", "Dos niños juegan en un parque público", "Un hombre camina entre la niebla")
q = {f: GT.dicho(f, IN._persona, IN._empieza) for f in no}
comprueba("y lo que no habla de mucha gente se queda como estaba", all(r == f and M is None for f, (r, M, _) in q.items()), {f: x for f, x in q.items() if x[1] or x[0] != f})

print("\nLa escena que sale")
J, av = lee("Una playa llena de gente al sol")
comprueba("si solo se habla de la multitud, cuatro salen de cerca, y los demás detrás", len(J["personajes"]) == 4 and J["multitud"] == {"activa": True, "cantidad": 40, "ropa": "bano"} and J.get("mar"), (len(J["personajes"]), J["multitud"]))
comprueba("y van de playa, que es donde están: ellos y la multitud", all(p["ropa"]["estilo"] == "bano" for p in J["personajes"]) and any("la multitud" in a and "de playa" in a for a in av), av)
J, _ = lee("Una mujer camina entre la multitud en una plaza nevada")
comprueba("en la nieve, de abrigo", len(J["personajes"]) == 1 and J["multitud"].get("ropa") == "invierno", (J["personajes"], J["multitud"]))
J, _ = lee("Una mujer camina entre la multitud", multitud={"cantidad": 12, "ropa": "formal"})
comprueba("lo que ya dice el JSON manda", J["multitud"] == {"activa": True, "cantidad": 12, "ropa": "formal"}, J["multitud"])
J, _ = lee("Una mujer cava un hoyo en una plaza llena de gente")
comprueba("y vale con quien mueve tierra", J["personajes"][0].get("trabajo") and J["multitud"]["cantidad"] == 40, J)
D = VA.valida("Una multitud de turistas espera en la plaza de un pueblo")
comprueba("la validación la cuenta, y no deja nada sin entender", any(c["clase"] == "multitud" and "turistas" in c["que"] for c in D["cosas"]) and not D["cuentas"]["no"], [c for c in D["cosas"] if c["estado"] == "no"])

print("\nCómo es cada uno")


def multitud(**M):
    av = []
    r = [V.personaje(A := V.arquetipo(n, c), RP.ficha(A["libreria_base"], av, "extra")[0], av) for n, c in enumerate(RP.de_la_multitud(M, av))]
    return r, av


va = lambda k: (k["ropa"]["entero"], k["ropa"]["arriba"], k["ropa"]["abajo"], k["colores"]["arriba"])  # noqa: E731
anos = lambda c: c["edad"]  # noqa: E731
for ropa in ("baño", "ropa de invierno", "verano"):
    q, av = multitud(ropa=ropa)
    comprueba(f"de «{ropa}», los ocho distintos", len({va(k) for _, k in q}) == 8, [va(k) for _, k in q][:3])
q, _ = multitud(ropa="baño")
comprueba("y la ropa de baño, solo en adultos y cortada a su medida", all("corte|" in str(va(k)) for _, k in q))
q, _ = multitud(ropa="uniforme")
comprueba("de uniforme, ellos iguales entre sí, y ellas también", all(len({va(k) for _, k in q[i::2]}) == 1 for i in (0, 1)), [va(k) for _, k in q][:4])
q, _ = multitud(ropa="camisa blanca y pantalón negro")
comprueba("con una frase, cada prenda de su color", all((k["colores"]["arriba"], k["colores"]["abajo"]) == (V.COLOR["blanco"], V.COLOR["negro"]) for _, k in q))
q, av = multitud(descripcion="niños", ropa="baño")
comprueba("unos niños son niños, y a ninguno se le pone ropa de baño: camiseta y pantalón corto", all("corte|" not in str(va(k)) and k["ropa"]["abajo"] for _, k in q) and all(RP.de_la_multitud({"descripcion": "niños"}, [])[i]["rasgos"]["edad"] < 13 for i in range(8)), [va(k) for _, k in q][:3])
q = [RP.de_la_multitud({"descripcion": d}, []) for d in ("vecinos", "campesinos")]
comprueba("unos vecinos son ellos y ellas; y unos campesinos van vestidos de lo que son", {c["sexo"] for c in q[0]} == {"hombre", "mujer"} and all(c["ropa"]["estilo"] == "campo" for c in q[1]), [x[:2] for x in q])
comprueba("sin decir nada, la de siempre: de calle, y los mismos cuerpos", RP.de_la_multitud({"activa": True, "cantidad": 24}, []) == [None] * 8 and [V.arquetipo(n)["ropa"]["estilo"] for n in range(8)] == ["casual"] * 4 + ["formal"] * 2 + ["casual"] * 2, [V.arquetipo(n)["ropa"] for n in range(8)])

print("\nDónde se ponen")
cam = [((0.0, -7.0), (0.0, 1.0), 0.28, 7.0), ((4.5, -4.0), (-0.75, 0.66), 0.22, 6.4)]
casa = (1.5, 9.0, 2.0)
libre = lambda x, y: np.hypot(x - casa[0], y - casa[1]) > casa[2] + 0.34 and y < 13  # noqa: E731
q = np.array(GT.sitios(40, np.random.default_rng(3), cam, libre, pasan=[((-3.0, 1.0), (0.0, 0.0)), ((0.0, 0.0), (2.0, 6.0))]))
lejos = np.array([[np.hypot(*(a - b)) for b in q] for a in q]) + 9 * np.eye(len(q))


def ve(p, c, d, a, s):
    d = np.array(d) / np.hypot(*d)
    u, w = (p - np.array(c)) @ d, abs((p - np.array(c)) @ np.array([-d[1], d[0]]))
    return u, w, a, s


comprueba("caben los cuarenta, separados unos de otros", len(q) == 40 and lejos.min() > 0.7, (len(q), lejos.min()))
comprueba("a todos los ve alguna cámara", all(any(0 < u and w < a * u + 0.4 for u, w, a, s in (ve(p, *c) for c in cam)) for p in q))
comprueba("ninguno delante de los protagonistas, en ningún plano", not any(-0.4 < u < s + 0.6 and w < a * u + 0.45 for p in q for u, w, a, s in (ve(p, *c) for c in cam)))
comprueba("ni dentro de una casa, ni donde alguien pasa", all(libre(*p) for p in q) and min(np.hypot(*(p - np.array([0.0, 0.0]) - t * np.array([2.0, 6.0]))) for p in q for t in np.linspace(0, 1, 50)) > 0.9)
comprueba("la misma semilla, los mismos sitios", np.array_equal(q, np.array(GT.sitios(40, np.random.default_rng(3), cam, libre, pasan=[((-3.0, 1.0), (0.0, 0.0)), ((0.0, 0.0), (2.0, 6.0))]))))
z = np.array(GT.sitios(24, np.random.default_rng(1), [], libre, zona=[-8, 8, 1.4, 3.8]))
comprueba("con una zona dicha, dentro de ella", len(z) == 24 and z[:, 0].min() >= -8 and z[:, 0].max() <= 8 and z[:, 1].min() >= 1.4 and z[:, 1].max() <= 3.8)
comprueba("y si no caben, los que quepan", 0 < len(GT.sitios(200, np.random.default_rng(1), [], libre, zona=[0, 3, 1, 4])) < 25)

print("\nTODO BIEN" if not fallos else f"\nFALLAN {len(fallos)}: " + "; ".join(fallos))
sys.exit(1 if fallos else 0)
