"""    python panel/pruebas/prueba_sentarse.py

Sentarse en algo en el «3D realista» (motor/taller/estudio/asientos.py), sin Blender: qué asiento se entiende de una frase o de un JSON y cuándo se
elige solo; dónde se ponen las sillas de una mesa, los de una fogata y los de una banca; y que el cuerpo acabe de verdad en el asiento, con los
pies en el suelo si llegan, sin atravesar la mesa con lo que tiene en la mano, y se levante para irse."""
import sys
from pathlib import Path
from types import SimpleNamespace

sys.stdout.reconfigure(encoding="utf-8")
try:
    import numpy as np
except ImportError:
    print("SIN NUMPY: no se puede probar (viene con Blender; aquí, python3-numpy)")
    sys.exit(0)

AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parents[1] / "herramientas")]
import bpy_falso  # noqa: E402

bpy_falso.pon()
from esqueletos import cuerpo, talle  # noqa: E402
import agarres as AG  # noqa: E402
import asientos as AS  # noqa: E402
import escena as E  # noqa: E402
import manejo as MJ  # noqa: E402
import pedido as PD  # noqa: E402
import valida as VA  # noqa: E402

fallos = []
IND = {"silla": {"caja": [[-0.22, -0.22, 0], [0.22, 0.22, 0.95]], "palabras": []}, "banca": {"caja": [[-0.8, -0.3, 0], [0.8, 0.35, 0.92]], "palabras": ["banco"]}, "mesa": {"caja": [[-0.75, -0.4, 0], [0.75, 0.4, 0.76]], "palabras": ["escritorio"]}, "roca": {"caja": [[-0.8, -0.7, -0.1], [1, 0.7, 0.74]], "palabras": ["piedra"]}}


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


def lee(que):
    av = []; J = PD.lee({"escena_id": "x", **({"indicacion": que} if isinstance(que, str) else que)}, av)
    return J, av


def sienta(J):
    """{quién: su orden de sentarse, o None}."""
    return {p["personaje_id"]: AS.primera(p.get("hace") if isinstance(p.get("hace"), list) else [p.get("hace")])[0] for p in J["personajes"]}


print("En qué se sienta, según la frase")
FRASES = {      # la frase: en qué, si ya está sentado, y lo demás que tiene que decir la orden
    "Una mujer se sienta en una banca del parque": ("banca", False, {}), "Un hombre sentado en una silla de ruedas": ("silla_rueda", True, {}), "Un pescador sentado en una roca junto al río": ("roca", True, {}), "Un campesino se sienta en un tronco a descansar": ("tronco", False, {}),
    "Una mujer se sienta en el suelo": ("suelo", False, {}), "Una mujer está sentada bajo un árbol": ("suelo", True, {}), "Un viejo descansa en una mecedora": ("mecedora", True, {}), "Un oficinista sentado en su escritorio": ("silla", True, {"mesa": "escritorio"}), "Una mujer sentada a la mesa": ("silla", True, {"mesa": "mesa"}),
    "Un hombre camina hasta una banca y se sienta": ("banca", False, {"lejos": True}), "Un hombre se levanta de la silla y se va": ("silla", True, {"se_levanta": True}), "Un hombre lee el periódico sentado en una banca": ("banca", True, {}), "Un hombre lee un libro en un banco": ("banco", True, {}),
}
for f, (en, ya, mas) in FRASES.items():
    J, av = lee(f); o = next(iter(sienta(J).values())); comprueba(f"«{f}»", bool(o) and o["sienta"] == en and bool(o.get("ya")) == ya and all(o.get(k) == v for k, v in mas.items()) and not any("no entiendo" in a for a in av), (o, av))
J, av = lee("Tres amigos se sientan alrededor de una fogata"); q = sienta(J); comprueba("«alrededor de una fogata»: los tres en el suelo, y la fogata en medio", len(q) == 3 and all(o and o["sienta"] == "suelo" and o["alrededor"] == "fogata" for o in q.values()) and len(J["objetos"]) == 1, (q, J["objetos"]))
J, av = lee("Un hombre se sienta junto a una mujer en una banca"); q = list(sienta(J).values()); comprueba("«junto a una mujer en una banca»: ella ya estaba, y cada uno en su hueco", len(q) == 2 and {o["sienta"] for o in q} == {"banca"} and [bool(o.get("ya")) for o in q] == [False, True] and {o.get("hueco", 0) for o in q} == {0, 1}, q)
J, av = lee("Una niña camina hasta su padre, sentado en una banca, y le da una flor"); q = {p["personaje_id"]: p.get("hace") for p in J["personajes"]}; comprueba("«va hasta su padre, sentado en una banca, y le da una flor»: el sentado es él, y la da ella", any("da" in o for o in q["niña"] if isinstance(o, dict)) and all("da" not in o for o in q["padre"]), q)
J, av = lee("Un hombre coge una silla y se sienta"); comprueba("quien coge una silla se sienta en ella, y no en otra", not J["objetos"] and sienta(J)["hombre"]["sienta"] == "silla", (J["objetos"], sienta(J)))
J, av = lee("Un hombre lee un libro sentado en un tronco del bosque"); comprueba("quien lee ya tiene el libro en las manos: no se levanta a cogerlo", J["personajes"][0].get("lleva") == "libro", J["personajes"][0])
J, av = lee({"objetos": [{"objeto_id": "libro", "posicion": [1, 1]}], "personajes": [{"personaje_id": "a", "descripcion": "mujer", "hace": [{"lee": "libro"}]}]}); comprueba("pero si el libro está puesto en un sitio, va a por él", not J["personajes"][0].get("lleva"), J["personajes"][0])
for f, en in {"Una familia sentada a la mesa": "interior", "Una familia sentada a la mesa bajo la lluvia": "otro", "Una familia sentada a la mesa en el jardín": "otro", "Tres amigos se sientan alrededor de una fogata": "otro"}.items():
    J, av = lee(f); comprueba(f"«{f}»: {'en una casa' if en == 'interior' else 'al aire libre'}", (J["escenario"].get("tipo") == "interior") == (en == "interior"), J["escenario"])
J, av = lee("Una mujer sentada a la mesa bebe agua"); comprueba("«bebe agua»: de un vaso", {"bebe": "vaso"} in J["personajes"][0]["hace"] and not J.get("agua"), J["personajes"][0]["hace"])

print("Y según el JSON")
J, av = lee({"escenario": {"tipo": "parque"}, "personajes": [{"personaje_id": "a", "descripcion": "mujer", "hace": ["sienta"]}, {"personaje_id": "b", "descripcion": "hombre", "animacion": "sentado"}]}); q = sienta(J)
comprueba("sin decir en qué: en un parque, en una banca, los dos en la misma, y se avisa", q["a"]["sienta"] == q["b"]["sienta"] == "banca" and q["b"].get("ya") and sum("no se dice en qué se sienta" in a for a in av) == 1, (q, av))
J, av = lee({"personajes": [{"personaje_id": "a", "descripcion": "mujer", "hace": [{"sienta": "farola"}]}]}); comprueba("en una farola no se sienta nadie: en el suelo, y se dice", sienta(J)["a"]["sienta"] == "suelo" and any("farola" in a for a in av), (sienta(J), av))
J, av = lee({"objetos": [{"objeto_id": "s1", "asset": "silla", "color": "rojo"}], "personajes": [{"personaje_id": k, "descripcion": "mujer", "hace": [{"sienta": "silla", "ya": True}]} for k in "abc"]}); comprueba("tres con una silla: se piden dos más, como la primera", len(J["objetos"]) == 3 and all(o.get("color") == "rojo" for o in J["objetos"]) and len({o["sienta"] for o in sienta(J).values()}) == 3, J["objetos"])
comprueba("lo que tiene receta no sale como pendiente; el sofá, sí, con forma de asiento", "taburete" not in (P := VA.valida("Un hombre sentado en un taburete junto a una mujer sentada en un sofá")["por_modelar"]) and "sofa" in P, P)

print("Dónde se pone cada uno")


def coloca(frase):
    J, av = lee(frase); per = [SimpleNamespace(id=p["personaje_id"], hace=E.hace_de(p, av, p["personaje_id"]), pos=None, giro=0.0, sitio=(0.0, 0.0, 0.0), miradas=None) for p in J["personajes"]]
    S = SimpleNamespace(id="x", sitios=E.Sitios(), llano=[], hierba_baja=[], calle=None, asientos={}, sentados=set(), alto=lambda x, y: 0.0); E.asienta([P for P in per if P.hace and AS.primera(P.hace)[0]], J, IND, S, None, av, {}, None, {}, 8.0, pone=lambda os: {})
    return J, per, S


J, per, S = coloca("Una familia sentada a la mesa"); si = [o for o in J["objetos"] if o["objeto_id"].startswith("silla")]; fuera = lambda p: abs(p[0]) > 0.75 or abs(p[1]) > 0.40
comprueba("cuatro a una mesa: una silla para cada uno, ninguna dentro de la mesa ni encima de otra, y mirando a ella", len(si) == 4 and all(fuera(o["posicion"]) for o in si) and min(np.hypot(*np.subtract(a["posicion"], b["posicion"])) for a in si for b in si if a is not b) > 0.6 and all(np.dot(E.MV._hacia(o["rotacion_z"]), -np.array(o["posicion"])) > 0 for o in si), si)
comprueba("  y nadie da la espalda a la cámara", all(abs(P.giro) <= 90 for P in per), [P.giro for P in per])
J, per, S = coloca("Tres amigos se sientan alrededor de una fogata"); r = [np.hypot(*P.sitio[:2]) for P in per]; comprueba("en corro: a la misma distancia del fuego, sin los pies en él, y cada uno mirándolo", np.ptp(r) < 0.01 and min(r) > 0.62 + 0.7 and all(np.dot(E.MV._hacia(P.giro), -np.array(P.sitio[:2])) > 0.95 * np.hypot(*P.sitio[:2]) for P in per), [(P.sitio, P.giro) for P in per])
J, per, S = coloca("Un pescador sentado en una roca"); comprueba("la roca, a la escala en que uno se sienta", abs(S.asientos["roca"].z - 0.44) < 0.01 and J["objetos"][0]["escala"] == 0.62, (S.asientos["roca"].z, J["objetos"]))
d = AS.medido(AS.ficha("sofa"), np.array([(x, y, z) for x in np.linspace(-1, 1, 9) for y, z in ((-0.45, 0), (-0.45, 0.5), (-0.2, 0.5), (0.0, 0.5), (0.2, 0.5), (0.3, 0.9), (0.45, 0.9))])); comprueba("de un sofá que alguien modele, la altura sale de su malla", abs(d["alto"] - 0.5) < 0.01 and abs(d["borde"] - 0.45) < 0.01, d)

print("Y el cuerpo, en su asiento")


def mueve(frase, altos, cosas=()):
    J, per, S = coloca(frase); G = [MJ.persona(P.id, (t := talle(*a)), cuerpo(t), P.sitio[:2], P.giro, P.hace) for P, a in zip(per, altos) if P.hace]; M = MJ.mundo(asientos=S.asientos); MJ.ya_sentados(G, M)
    return J, G, S, MJ.prepara(G, {n: MJ.cosa(n, AG.de(n), puesta=False) for n in cosas}, M, None)


def cadera(g): s = g.S; c = 0.5 * (s.q["cadera"]["L"] + s.q["cadera"]["R"]); return s.raiz + np.einsum("nij,nj->ni", s.Rh, c)


J, G, S, D = mueve("Dos ancianos sentados en una banca", [("alto", 1.76), ("baja", 1.58)]); c = [cadera(g) for g in G]; comprueba("dos en una banca: la cadera encima del asiento, uno a cada lado y quietos", all(0.05 < x[0, 2] - 0.465 < 0.16 and abs(x[0, 1] - 0.0) < 0.20 and np.ptp(x, axis=0).max() < 0.03 for x in c) and abs(abs(c[0][0, 0] - c[1][0, 0]) - 0.52) < 0.03, [x[0] for x in c])
comprueba("y el plano dura lo bastante para verlos", D.n / 30 >= 6.0, D.n / 30)
modos, era = [], MJ.MV._reposan
MJ.MV._reposan = lambda c, l, J_, K, k, modo, *r: (modos.append(modo), era(c, l, J_, K, k, modo, *r))[1]
J, G, S, D = mueve("Un hombre camina hasta una banca y se sienta", [("alto", 1.78)])
MJ.MV._reposan = era
comprueba("sus manos, en los muslos o en el regazo: delante de las rodillas las pone quien se sienta en el suelo, y no quien antes estaba de pie", modos and "rodillas" not in modos, set(modos))
x = cadera(G[0]); se = G[0].S.info["sentado"]; comprueba("quien llega: empieza lejos y de pie, y acaba en el asiento", np.hypot(*x[0, :2]) > 2.5 and se[0] == 0 and se[-1] > 0.98 and abs(x[-1, 1]) < 0.2 and abs(x[-1, 2] - 0.565) < 0.06, (x[0], x[-1]))
J, G, S, D = mueve("Un hombre se levanta de la silla y se va", [("alto", 1.78)]); x = cadera(G[0]); se = G[0].S.info["sentado"]; comprueba("quien se levanta: empieza sentado, se pone de pie y se va", se[0] > 0.98 and se[-1] == 0 and np.hypot(*(x[-1] - x[0])[:2]) > 2.0 and x[-1, 2] > 0.85, (x[0], x[-1]))
J, G, S, D = mueve("Una mujer sentada a la mesa bebe agua", [("baja", 1.64)], ["vaso"]); v = D.cosas["vaso"].P; comprueba("a la mesa: el vaso sale de encima de ella, no la atraviesa y llega a la boca", v[:, 2].min() > 0.755 and v[:, 2].max() > 1.0 and G[0].S.info["sentado"].min() > 0.98, (v[:, 2].min(), v[:, 2].max()))
p = MJ.planos(D, D.n); comprueba("sin pedir cámara, los planos salen solos", len(p) >= 1 and p[0]["de"] == 0, p)

# una librería de antes no tiene lo que se ha añadido luego al catálogo: se hace con su receta, como dice `valida.py`, y no con una caja a rayas (31-12-2026)
import libreria as LB  # noqa: E402
import valida as VA  # noqa: E402

cat = VA.catalogo()
comprueba("lo que el catálogo sabe hacer sale aunque la librería sea de antes", [n for n in cat if E.con_receta(n, {}) != LB.busca(n, cat)] == [])
comprueba("lo que ya está en la librería, de ella; y lo que nadie ha modelado, pendiente", E.con_receta("mesa", {"mesa": {}}) is None and E.con_receta("tubo_concreto_grande", {}) is None)
monta, caja = E.del_catalogo, LB._caja
try:
    E.del_catalogo = lambda n, ind: n
    LB._caja = lambda c: [[-0.22, -0.22, 0.0], [0.22, 0.22, 0.4]]
    comprueba("con su número y con sus otros nombres también", [E.con_receta(n, {}) for n in ("botella_01", "paquete_02")] == ["botella", "caja_carton"])
    LB._caja = lambda c: [[-4.0, -4.0, 0.0], [4.0, 4.0, 9.0]]
    comprueba("y si no mide como lo que se pide, no es eso", E.con_receta("paquete_02", {}) is None)
finally:
    E.del_catalogo, LB._caja = monta, caja

print("\nTODO BIEN" if not fallos else f"\nFALLAN {len(fallos)}: " + "; ".join(fallos))
sys.exit(1 if fallos else 0)
