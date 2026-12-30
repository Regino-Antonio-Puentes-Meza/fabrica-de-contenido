"""    python panel/pruebas/prueba_sitios.py

Dónde va cada cosa de un sitio descrito, en el «3D realista» y con un Blender de mentira: que quien está delante de su cabaña la tiene a la
espalda y se la ve; que las casas de una calle no pisan la calzada, y las de una plaza miran al centro; que en el campo hay árboles y ninguno
tapa a nadie; que los que van juntos andan a la par, y más separados si llevan algo largo; que el sol da a quien trabaja al pie de un
ribazo; que por una calle se inunda la calzada y no las aceras; que de un temporal se elige la mejor ola y desde dónde mirarla; y que lo
que alguien coge va con quien lo coge, con su color y con el modelo que se sabe coger."""
import sys
import types
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
try:
    import numpy as np
except ImportError:
    print("SIN NUMPY: no se puede probar (viene con Blender; aquí, python3-numpy)")
    sys.exit(0)

AQUI = Path(__file__).resolve().parent
EST = AQUI.parents[1] / "motor" / "taller" / "estudio"
sys.path[:0] = [str(EST), str(AQUI)]
import bpy_falso  # noqa: E402

bpy_falso.pon()
import clima as CL  # noqa: E402
import corros as CO  # noqa: E402
import encuadre as EN  # noqa: E402
import escena as ES  # noqa: E402
import lugares as LU  # noqa: E402
import manejo as MJ  # noqa: E402
import movimiento as MV  # noqa: E402
import paisaje as PJ  # noqa: E402
import parajes as PA  # noqa: E402
import pedido as PD  # noqa: E402

fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if str(detalle) != "" and not ok else ""))
    if not ok:
        fallos.append(que)


def lee(frase, ident="x"):
    return PD.lee({"escena_id": ident, "indicacion": frase}, [])


def sitio(frase, ident="x", sol=30.0):
    """Lo que piensa `paisaje.piensa` de una frase, con alguien en el centro: (su descripción, la escena, [(clase, qué, x, y, giro, datos, radio)…])."""
    D = lee(frase, ident)["_lugar"]
    s = types.SimpleNamespace(sitios=ES.Sitios(), llano=[], mirada=[], honda=None, parajes=[], sol=sol, giro_sol=CL.GIRO, que_suelo=(D["suelo"] or {}).get("que"), nevado="nev" in frase, ind={})
    s.sitios.c.append((0.0, 0.0, 2.3))
    return D, s, [(c, q["que"], x, y, g, q, m) for c, q, x, y, g, _, m in PJ.piensa(D, s, MV.semilla_de(ident)) if c != "menuda"]


def esquinas(x, y, g, q):
    a = np.radians(g)
    d = np.array([[u * q["ancho"] / 2, v * q["fondo"] / 2] for u in (-1, 1) for v in (-1, 1)])
    return d @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]) + [x, y]


print("Dónde está la gente respecto de lo que se nombra")
for f, donde in (("delante de su cabaña", "justo detras"), ("junto a la iglesia", "al lado"), ("a la puerta de una casa", "justo detras"), ("a la sombra de un árbol", "justo detras"), ("detrás de una tapia", "al lado"), ("con una casa", None), ("en la casa", None)):
    w = LU.llano(f).split()
    i = next(k for k, x in enumerate(w) if (x,) in LU.TABLA)
    r = LU.respecto(w, i)
    comprueba(f"«{f}»: " + (f"cae {donde}" if donde else "no lo dice"), (r[2] if r else None) == donde, r)
for ident in ("x", "a", "b", "c"):
    _, s, r = sitio("Una mujer descansa delante de su cabaña", ident)
    c, _, x, y, g, q, m = r[0]
    comprueba(f"delante de su cabaña ({ident}): la tiene a la espalda, a unos pasos y de cara a la cámara", c == "obra" and g == 0 and abs(x) < 0.15 * q["ancho"] and 2.2 < y - q["fondo"] / 2 < 4.5, (x, y, g))
    en_medio = [(a, b) for k, _, a, b, _, d, _ in r if k == "planta" and b < y and abs(a) < 0.62 * m * (b + 8) / (y + 8) + 1.2]
    comprueba("    y ningún árbol se la tapa", not en_medio, en_medio)
    _, _, r = sitio("Un anciano espera junto a la iglesia", ident)
    _, _, x, y, g, q, _ = r[0]
    comprueba("    junto a la iglesia: asoma por un costado, entera y de frente", 0.5 * q["ancho"] < abs(x) < 0.5 * q["ancho"] + 1.0 and y - q["fondo"] / 2 > 2.2, (x, y))

print("Una calle, con sus casas")
for f, pegadas in (("Una mujer camina por una calle de adoquines", True), ("Un cartero camina por una calle de tierra", False), ("Un hombre camina por una avenida con palmeras", True)):
    D, s, r = sitio(f)
    calle = LU.calle(D)
    borde = calle["medio"] + calle["acera"]
    casas = [z for z in r if z[0] == "obra"]
    dentro = min(float(np.abs(esquinas(*z[2:6])[:, 0]).min()) for z in casas)
    comprueba(f"«{f}»: ninguna pisa la calzada ni las aceras", dentro >= borde - 1e-6, (round(dentro, 2), borde))
    comprueba("    a los dos lados, de cara a ella, hasta donde ya no se distinguen", {np.sign(z[2]) for z in casas} == {-1, 1} and all(z[4] == -90 * np.sign(z[2]) for z in casas) and max(z[3] for z in casas) > 50)
    hueco = []
    for lado in (-1, 1):
        y = sorted((float(e[:, 1].min()), float(e[:, 1].max())) for e in (esquinas(*z[2:6]) for z in casas if np.sign(z[2]) == lado))
        hueco += [b[0] - a[1] for a, b in zip(y, y[1:])]
    comprueba("    " + ("pegadas unas a otras" if pegadas else "cada una suelta") + ", y sin meterse una en otra", min(hueco) > -1e-6 and (max(hueco) < 0.01 if pegadas else min(hueco) > 1.0), (round(min(hueco), 2), round(max(hueco), 2)))
    arboles = [z for z in r if z[0] == "planta"]
    comprueba("    los árboles, en la acera", all(calle["medio"] < abs(z[2]) < borde for z in arboles), [z[2] for z in arboles][:4])
    s.calle = calle
    en = lambda n, p, metros=None: PJ.en_la_calle(s, n, p, metros)
    comprueba("    «el medio de la calle», «la acera» y «la otra acera» caen donde dicen", en("el medio de la calle", (2, 1))[0] == 0 and abs(en("la acera", (1, 1))[0] - calle["medio"] + 0.35) < 1e-9 and en("la otra acera", (-2, 1))[0][0] > calle["medio"])
    otra = en("la otra acera", (-calle["medio"], 1), 16.0)
    comprueba("    y a la otra se cruza y se sigue por ella, hacia la cámara", len(otra) == 2 and otra[1][1] < otra[0][1] - 1 and otra[1][0] == otra[0][0] and abs(sum(np.linalg.norm(np.diff(np.vstack([[-calle["medio"], 1], otra]), axis=0), axis=1)) - 16.0) < 1.0, otra)
s.calle = None
comprueba("fuera de una calle no hay otra acera", PJ.en_la_calle(s, "la otra acera", (0, 0)) is None)

print("Una plaza, un pueblo")
for f in ("Seis vecinos en la plaza de un pueblo", "Tres mujeres charlan en una aldea"):
    D, s, r = sitio(f)
    casas = [z for z in r if z[0] == "obra"]
    mira = [np.array([np.sin(np.radians(z[4])), -np.cos(np.radians(z[4]))]) @ -np.array(z[2:4]) for z in casas]
    comprueba(f"«{f}»: {len(casas)} casas, y todas miran al centro", len(casas) >= 5 and min(mira) > 0, np.round(mira, 1))
    comprueba("    ninguna encima de donde está la gente", min(float(np.hypot(*esquinas(*z[2:6]).T).min()) for z in casas) > 6.0)

print("El campo, y lo que crece")
for f, especie in (("Un pastor en el campo", "arbol"), ("Un hombre camina por un campo nevado", "abeto"), ("Un hombre cruza un barrizal", "arbol")):
    D = lee(f).get("_lugar")
    if D is None or not D["plantas"]:
        comprueba(f"«{f}»: a lo lejos, una fila de árboles", bool(D) and [q["que"] for q in D["fondos"]] == ["arboles"], D)
        continue
    _, s, r = sitio(f)
    a = [z for z in r if z[0] == "planta"]
    comprueba(f"«{f}»: {len(a)} árboles, de los de ahí", len(a) > 12 and {z[1] for z in a} == {especie}, {z[1] for z in a})
    comprueba("    ninguno encima de nadie, ni entre la gente y la cámara", all(np.hypot(z[2], z[3]) > 4 for z in a) and not [z for z in a if -13 < z[3] < 1.5 and abs(z[2]) < 3.4], [z[2:4] for z in a if abs(z[2]) < 3.4 and z[3] < 1.5])
_, _, r = sitio("Una mujer descansa delante de su cabaña")
arco = [z for z in r if z[5].get("donde") == "arco"]
comprueba("una casa sola en el campo trae sus árboles: detrás y a los costados, por donde mira la cámara a quien trabaja", len(arco) >= 6 and {np.sign(z[2]) for z in arco} == {-1, 1} and all(12 < np.hypot(z[2], z[3] + 3) < 40 for z in arco), len(arco))
D = lee("Un hombre camina por un campo desértico")["_lugar"]
comprueba("un campo desértico no es de hierba, ni tiene robles", (D["suelo"] or {}).get("que") == "arena" and {p["que"] for p in D["plantas"]} <= {"arbusto", "cactus"}, (D["suelo"], D["plantas"]))
for f in ("Una mujer pasea por un bosque nevado", "Un hombre camina por un campo cubierto de nieve", "Una niña juega delante de una cabaña con nieve"):
    J = lee(f)
    comprueba(f"«{f}»: lo que se pisa es nieve", J["superficie"]["tipo"] == "nieve" and not {p["que"] for p in J["_lugar"]["plantas"]} & {"arbol", "flores", "helecho"}, (J["superficie"], J["_lugar"]["plantas"]))

print("Los caminos")
D = lee("Un campesino anda por un camino de tierra entre árboles")["_lugar"]
for giro in (0.0, 70.0, -120.0):
    s = types.SimpleNamespace(sitios=ES.Sitios(), llano=[], mirada=[], honda=None, parajes=[], sol=30.0, giro_sol=CL.GIRO, que_suelo="hierba", nevado=False, ind={})
    s.camino = f, de = PJ.camino(D, s, [(0.5, -0.4, giro, 1.35)], 8.0)
    d = np.array(MV._hacia(giro)); t = np.linspace(-5.4, 5.4, 60); p = np.array([0.5, -0.4]) + t[:, None] * d; u = np.array([-d[1], d[0]])
    comprueba(f"por donde anda quien va por él ({giro:.0f}°), hay camino bajo sus pies de principio a fin", float(f(p[:, 0], p[:, 1]).min()) > 0.95 and de == "tierra_batida", float(f(p[:, 0], p[:, 1]).min()))
    q = p + 1.6 * u; lejos = np.array([0.5, -0.4]) + np.linspace(14, 40, 80)[:, None] * d
    comprueba("    y a metro y medio ya no", float(f(q[:, 0], q[:, 1]).max()) < 0.02, float(f(q[:, 0], q[:, 1]).max()))
    comprueba("    más allá serpentea", float(f(lejos[:, 0], lejos[:, 1]).min()) < 0.05)
    r = [(x, y, m) for c, _, x, y, _, _, m in PJ.piensa(D, s, MV.semilla_de("x")) if c != "menuda"]
    comprueba(f"    y no crece ningún árbol en él (hay {len(r)})", len(r) > 8 and max(float(f(np.array([x]), np.array([y]))[0]) for x, y, _ in r) < 0.05)
f, de = PJ.camino({"camino": {"que": "sendero", "ancho": 0.8, "hacia": 90, "por": [0, 3], "de": "grava"}}, types.SimpleNamespace(sitios=ES.Sitios(), sol=30.0))
comprueba("el JSON puede decir por dónde pasa, hacia dónde y de qué es", de == "grava" and float(f(np.array([0.0]), np.array([3.0]))[0]) > 0.95 and float(f(np.array([0.0]), np.array([0.0]))[0]) == 0.0)
f, _ = PJ.camino(D, types.SimpleNamespace(sitios=ES.Sitios(), sol=30.0), [(-0.9, 0, 0.0, 1.3), (0.9, 0.2, 0.0, 1.3)], 8.0)
comprueba("si van dos a la par, caben los dos", float(f(np.array([-0.9, 0.9]), np.array([0.0, 0.2])).min()) > 0.9)

print("El relieve")
g = np.linspace(-60, 60, 241)
X, Y = np.meshgrid(g, g)
for que in ("lomas", "dunas"):
    for ident in ("x", "a", "b"):
        Z = PJ.relieve({"relieve": {"que": que}}, MV.semilla_de(ident))(X, Y)
        d = Z[1:-1, 1:-1]
        cimas = int(((d > Z[:-2, 1:-1]) & (d > Z[2:, 1:-1]) & (d > Z[1:-1, :-2]) & (d > Z[1:-1, 2:]) & (d > 0.5 * Z.max())).sum())
        cae = np.degrees(np.arctan(np.hypot(*np.gradient(Z, g[1] - g[0])))).max()
        comprueba(f"{que} ({ident}): llano donde se pisa, varias cimas y nada de paredes", np.abs(Z[np.hypot(X, Y) < 6]).max() < 0.05 and cimas >= 3 and cae < (40 if que == "lomas" else 48), (cimas, round(float(cae), 1)))

D = {f: bool(lee(f)["_lugar"]["corta"]) for f in ("Una mujer lee en un parque", "Un hombre camina por el césped de un jardín", "Un hombre camina por un prado")}
comprueba("en un parque o en un jardín el césped está corto, y en un prado no", list(D.values()) == [True, True, False], D)
pasa = types.SimpleNamespace(location=None, rotation_euler=None, claves=[], animation_data=types.SimpleNamespace(action=types.SimpleNamespace(fcurves=[])))
pasa.keyframe_insert = lambda canal, frame: canal == "location" and pasa.claves.append((frame, *pasa.location))
cosa = type("Cosa", (dict,), {"__getattr__": lambda s, k: getattr(pasa, k), "__setattr__": lambda s, k, v: setattr(pasa, k, v)})(mide=(1.8, 4.4, 1.5))
s = types.SimpleNamespace(sitios=ES.Sitios(), alto=lambda x, y: 0.0)
ES.se_mueven([{"objeto_id": "coche", "velocidad": 8, "_va": True}], {"coche": [cosa]}, s, [types.SimpleNamespace(sitio=(0.0, 0.0, 0.0))], 121)
va = np.array(pasa.claves)
comprueba("un coche que pasa cruza por detrás de la gente, a su velocidad, y a mitad del plano está en el centro", abs(np.ptp(va[:, 1]) - 8 * 120 / 30) < 0.01 and va[:, 2].min() > 2.0 and abs(np.interp(61, va[:, 0], va[:, 1])) < 0.05, (np.round(va[[0, -1]], 2).tolist()))

print("Donde acaba el terreno")
for que, ident in (("dunas", "x"), ("lomas", "a")):
    Z = PJ.relieve({"relieve": {"que": que}}, MV.semilla_de(ident))
    s = types.SimpleNamespace(alto=lambda x, y, z=Z: float(z(np.array([x]), np.array([y]))[0]), cuesta=True)
    llano, sal = PJ._lejos(s), []
    for g in np.linspace(0, 2 * np.pi, 48, endpoint=False):
        u = np.array([np.cos(g), np.sin(g)]) / max(abs(np.cos(g)), abs(np.sin(g)))
        z = np.array([PJ._lejos(s, *(u * m)) for m in np.linspace(CL.LADO, 80, 71)])
        sal.append((abs(z[0] - s.alto(*(u * CL.LADO))), np.abs(np.diff(z)).max(), abs(z[-1] - llano)))
    a, b, c = np.max(sal, axis=0)
    comprueba(f"{que}: la llanura sale del borde del terreno, a su altura, y llega a la suya sin escalones", a < 1e-6 and b < 0.25 and c < 1e-6, (a, b, c))
comprueba("las filas del terreno llegan justo hasta donde empieza la llanura", CL.rejilla()[-1] == CL.LADO == PJ.CUESTA[0] and CL.rejilla()[0] == -CL.LADO)

print("Los que van juntos")


def grupo(n, **q):
    return [types.SimpleNamespace(**{**dict(id=f"g{i}", grupo="g", accion="pasea", hace=None, ordenes=None, pos=None, sobre=None, trabajo=None, hacia=None, jefe=None, en=None, giro=0.0, lleva=None, miradas=None, sitio=(0.0, 0.0, 0.0)), **q}) for i in range(n)]


q = grupo(2)
comprueba("una pareja que pasea anda junta", ES.andan_juntos(q) == [q])
comprueba("    también si lleva algo, o si va a un sitio con nombre", all(ES.andan_juntos(z) == [z] for z in (grupo(2, lleva="cesta"), grupo(3, accion="esperar", hace=[{"camina": "orilla"}]))))
comprueba("    y a quien se le dice dónde, qué hacer o que hable, no", not any(ES.andan_juntos(z) for z in (grupo(2, pos=[1, 2]), grupo(2, ordenes=[{"camina": 2}]), grupo(2, accion="sentarse"), grupo(1))) and not ES.andan_juntos(q, {"g0", "g1"}))
for lleva, lo, hi in ((None, 0.6, 1.0), ("tabla de surf", 1.2, 1.6)):
    q = grupo(2, lleva=lleva)
    s = types.SimpleNamespace(id="x", sitios=ES.Sitios(), llano=[], mirada=[], parajes=[], calle=None)
    ES.pon_juntos(q, 0.0, 0.0, 1.0, s, 8.0)
    a = float(np.linalg.norm(np.subtract(q[0].sitio, q[1].sitio)))
    comprueba(f"dos a la par{' con sus tablas' if lleva else ''}: a {a:.2f} m, mirándose de vez en cuando", lo < a < hi and all(P.con is q and P.miradas for P in q))
az = np.random.default_rng(3)
for n, filas in ((2, 1), (3, 1), (4, 2), (7, 3)):
    p = np.array(CO.juntos(n, 40.0, az))
    d = p @ np.array(MV._hacia(40.0))
    comprueba(f"{n} que andan juntos: {filas} fila{'s' * (filas > 1)}, y nadie encima de otro", len(np.unique(np.round((d - d.min()) / CO.DETRAS))) == filas and min(np.linalg.norm(p[i] - p[j]) for i in range(n) for j in range(i)) > 0.6, np.round(p, 2).tolist())
R = {k: np.zeros((20, 8, 3)) for k in "ab"}
for giro, bien in ((0.0, lambda g: abs(g) < 1), (-90.0, lambda g: -52 <= g < -40), (170.0, lambda g: abs(g) < 1)):
    for i, k in enumerate("ab"):
        R[k][:, :, 0], R[k][:, 5] = i * 0.8, [*MV._hacia(giro), 0]
    comprueba(f"a dos que van a la par hacia {giro:.0f}° se les mira " + ("de frente" if bien(0) else "de tres cuartos y por delante"), bien(EN._de_lado(R, ["a", "b"], slice(None))), EN._de_lado(R, ["a", "b"], slice(None)))
comprueba("a uno que viene, casi de frente; a uno que cruza, de tres cuartos; a uno que se aleja, de lado", CO.lado_de(5) == 12 and 40 < CO.lado_de(90) < 52 and CO.lado_de(-170) == -70, (CO.lado_de(5), CO.lado_de(90), CO.lado_de(-170)))
pl = CO.planos_andando(["a", "b"], 8.0)
comprueba("si solo andan: primero por dónde van, y luego más cerca, con los dos", [p["plano"] for p in pl] == ["general", "conjunto"] and all(p["a"] == ["a", "b"] for p in pl) and CO.planos_andando(["a"], 3.0) == [{"de": 0.0, "plano": "general", "a": "a"}])

print("Que se vea el sitio")
casas, pal = [("casa", x, 16.0, 5.0, 3.0) for x in (-5, 0, 5)], [("palmera", x, y, 7.0, 0.6) for x, y in ((-15, -6), (-17, -2), (-14, 1), (-18, 4))]
v, tapa = CO.se_ve(0.0, casas + pal, [], (0, 0), 9 / 16, 9.5, 28)
comprueba("de frente se ve lo que hay detrás de la gente, y no lo que cae a un lado", v.get("casa") == 3 and "palmera" not in v, v)
uno = [{"de": 0.0, "plano": "general", "a": ["a", "b"]}, {"de": 4.0, "plano": "conjunto", "a": ["a", "b"]}]
r = CO.situa(uno, pal, [], {"a": 0.0, "b": 0.0}, (0, 0), 9 / 16, 10.0)
comprueba("si lo que se describe queda fuera, un plano más lo enseña al empezar, desde el otro lado", len(r) == 3 and r[0]["alto"] == CO.ABIERTO[0] and r[0]["lado"] >= 55 and r[1]["de"] >= 2.0, r)
comprueba("    si ya se ve, no se añade nada; y en un plano corto, tampoco", CO.situa(uno, casas, [], {"a": 0.0, "b": 0.0}, (0, 0), 9 / 16, 10.0) == uno and CO.situa(uno, pal, [], {"a": 0.0, "b": 0.0}, (0, 0), 9 / 16, 5.0) == uno)
q = CO.reparte([f"p{i}" for i in range(7)], np.random.default_rng(5), 8.0, charlan=True)
comprueba("«siete vecinos charlan»: charlan los siete", {v["papel"] for v in q.values()} == {"charla"}, {v["papel"] for v in q.values()})

print("El sol")
llano = lambda x, y: 0.0
ribazo = lambda x, y: 2.4 if x < -2.0 else 0.0
comprueba("en llano, el de siempre", CL.sin_sombra(llano, [(0, 0, 0)], 30.0) == CL.GIRO)
g = CL.sin_sombra(ribazo, [(0, 0, 0)], 30.0)
u = CL.hacia_el_sol(g)
libre = all(ribazo(u[0] * e, u[1] * e) <= 0.15 + e * np.tan(np.radians(30)) for e in np.arange(0.6, 45, 0.4))
comprueba("al pie de un ribazo, por donde no se lo quita", CL.hacia_el_sol()[0] < 0 and libre, g)
comprueba("si no hay por dónde, el que menos quita, y no se cae", isinstance(CL.sin_sombra(lambda x, y: 9.0 * (np.hypot(x, y) > 1.0), [(0, 0, 0)], 30.0), float))
a = {c: CL.abre(c, "tarde", 1.0) for c in ("soleado", "nublado", "lluvia", "tormenta")}
comprueba("con tormenta se abre el diafragma, menos de lo que se va la luz; con sol, nada; y de noche, tampoco", a["soleado"] == a["nublado"] == 0 < a["lluvia"] < a["tormenta"] <= 2 and CL.abre("tormenta", "noche", 1.0) == 0, a)

print("Una calle que se inunda")
J = lee("La calle de un pueblo se inunda y un cartero la cruza con el agua por los tobillos")
calle = LU.calle(J["_lugar"])
D = next(d for d in PA.lee(J, []) if d["clase"] == "sube")
base = lambda x, y: 0.14 if abs(float(x)) > calle["medio"] else 0.0
D |= {"hacia": "camara", "ya": 0.8}
P = PA.prepara(D, 3, (), "previa", 1.7, base)
en = lambda x, y: float(P.honda(x, y))
antes = (en(0, 4), en(4.6, 4))
comprueba("viene del fondo a la cámara", P.corriente[0] == 0 and P.corriente[1] < 0, P.corriente)
comprueba("si alguien ya anda por ella, el plano empieza con agua en la calzada", antes[0] > 0.5 * D["profundidad"] - 0.03, antes)
comprueba("    y no entra por las aceras mientras no las cubre", antes[1] < antes[0] - 0.05, antes)

print("El temporal, y desde dónde se mira")
J = lee("Temporal: las olas rompen contra las rocas y mojan el muelle")
P = PA.prepara(PA.lee(J, [])[0], MV.semilla_de("x"), (), "previa", 1.7)
PA.vive(P, 240, (), (), "previa")
go = PA._golpe(P, 8.0)
comprueba("la mejor ola llega con el plano a medias, y salta de verdad", go is not None and 1.0 < go[0] < 6.8 and np.percentile(go[1][:, 2], 96) - P.nv > 1.5, go and (round(go[0], 1), round(float(np.percentile(go[1][:, 2], 96) - P.nv), 1)))
pl = PA.planos(P, 240, 9 / 16)
comprueba("y el corte cae justo antes, desde otro lado", len(pl) >= 2 and go[0] - 1.6 < pl[1]["de"] < go[0] and abs(pl[1]["lado"] - pl[0]["lado"]) >= 25, [(p["de"], p["lado"], p["altura"]) for p in pl])
cams = [np.array(p["a"]) + p["alto"] * p["focal"] / 36 * np.array([np.sin(np.radians(p["lado"])) * np.cos(np.radians(p["altura"])), -np.cos(np.radians(p["lado"])) * np.cos(np.radians(p["altura"])), np.sin(np.radians(p["altura"]))]) for p in pl]
comprueba("    con la cámara por encima del agua y de las rocas", all(c[2] > max(P.alto(c[0], c[1]), P.nv + 0.5 * P.D["ola"]) for c in cams), [np.round(c, 1).tolist() for c in cams])
P.llueve = 0.0
seco = PA.mojado_de(P)
P.llueve = 1.0
comprueba("lo que no toca el agua está seco; y si llueve, empapado", seco == 0 and PA.mojado_de(P) > 0.7)

print("== lo que alguien coge ==")
J = lee("Un hombre coge un cubo azul y lo deja junto a una silla verde")
demas, suyos = ES.suyas(J, [types.SimpleNamespace(hace=p.get("hace") or [], lleva=p.get("lleva")) for p in J["personajes"]])
comprueba("el cubo va con quien lo coge, con su color; la silla, a su sitio", [(o["objeto_id"], o["color"]) for o in suyos] == [("cubo", "azul")] and [o["objeto_id"] for o in demas] == ["silla"], (suyos, demas))

for pide, modelo, sale in (("cubo", "cubo_con_asa", "cubo"), ("cubo_con_asa", "cubo_con_asa", None), ("caja", "caja_madera", "caja_carton"), ("caja_madera", "caja_madera", None)):
    C = MJ.elige_ficha({"asset": pide}, pide, lambda n, m=modelo: (m, {"palabras": [pide]}, np.array([[-0.2, -0.2, 0], [0.2, 0.2, 0.4]])), [])
    comprueba(f"«{pide}», con «{modelo}» en la librería: {'el que se sabe coger' if sale else 'ese, que se ha pedido por su nombre'}", (C["objeto"] if C else None) == (sale or modelo), C and C.get("objeto"))

print(f"FALLOS: {len(fallos)}: {fallos}" if fallos else "TODO BIEN")
sys.exit(1 if fallos else 0)
