"""    python panel/pruebas/prueba_suelo.py

Lo que hay en el suelo, en el «3D realista» y sin Blender: que se desentierra cualquier cosa, y se acaba viendo (trabajos.py, faena.py);
que las hojas se juntan con el rastrillo sin tocar la hierba, y con el cuerpo como lo pone quien rastrilla (golpes.py); que lo que suelta
un pico se queda donde cae; que una capa de nieve se quita a bloques y hasta el suelo, y que la lluvia hace charco en el hoyo (tierra.py); y que una calle tiene el sol a lo largo, y quien la cruza sale de su bordillo (lugares.py, clima.py, escena.py).
Los cuerpos, de `talles.json`."""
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
import faena as FA  # noqa: E402
import pedido as PD  # noqa: E402
import tierra as TI  # noqa: E402
import trabajos as TR  # noqa: E402
from esqueletos import talle  # noqa: E402

fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


print("== desenterrar cualquier cosa ==")
for frase, que in (("Un hombre desentierra una estatua en el desierto", "estatua"), ("Una mujer desentierra una vasija antigua en el jardín", "vasija"), ("Un pirata desentierra un tesoro en la playa", "cofre"),
                   ("Un hombre desentierra un esqueleto de dinosaurio con un pico", "esqueleto"), ("Una niña desentierra una pelota en la arena con las manos", "pelota")):
    W = TR.lee(frase, None, 5, 1.7)
    comprueba(f"«{frase}»: sabe qué hay debajo", W["verbo"] and que in str(W.get("que")), (W["verbo"], W.get("que")))
    J = PD.lee({"escena_id": "x", "indicacion": frase}, [])
    comprueba("    y no lo pone además de pie en la escena", not any(que in str(o.get("asset") or o.get("objeto_id")) for o in J["objetos"]), J["objetos"])
q = {k: TR.enterrado(k) for k in ("estatua", "espada", "pelota", "cofre", "vasija")}
comprueba("lo que se tiene de pie está tumbado, y a lo largo", q["estatua"]["tam"][0] > 2 * q["estatua"]["tam"][2] and q["espada"]["tam"][0] > 0.6 > q["espada"]["tam"][2], {k: v["tam"] for k, v in q.items()})
comprueba("lo redondo no pide un hoyo cuadrado", q["pelota"]["redondo"] and q["vasija"]["redondo"] and not q["cofre"]["redondo"])
seca, dura = (TR.lee(f"un hombre desentierra un cofre en {s}", None, 5, 1.7) for s in ("la arena", "tierra húmeda"))
comprueba("en la arena hay que abrir más: se queda tendida", seca["largo"] > 1.25 * dura["largo"] and seca["planta"] == "elipse" and dura["planta"] == "rectangulo", (seca["largo"], dura["largo"]))

for frase, cual, alto in (("Una niña desentierra una pelota en la arena con las manos", "baja", 1.30), ("Un hombre desentierra un cofre en el desierto con un pico", "alto", 1.76), ("Una mujer desentierra una espada en la nieve", "baja", 1.64)):
    D = FA.prepara(TR.lee(frase, None, 5, alto), talle(cual, alto), 14)
    c, e = D.cuentas, D.escondido
    print(f"  · {frase}: {c['paladas']} golpes, se ven {c['se_ven']}")
    comprueba("    al acabar se ve, casi entero y con su forma", c["a_la_vista"] >= 0.85 and c["por_los_lados_cm"] > 0.5, c)
    comprueba("    y al empezar no asoma", e["cima"] < float(np.min(D.Z0[e["ahi"]])) - 0.03, (e["cima"], float(np.min(D.Z0[e["ahi"]]))))
    comprueba("    lo que sale está en el montón", abs(c["esponja"] / D.M["esponja"] - 1) < 0.05, c)
    if "pico" in frase:
        vuela = [d for d in D.trozos if "t0" in d and np.ptp(d["t0"]) > 0]
        lejos = [(d, np.linalg.norm(d["fin"] - d["toca"], axis=1) > 0.30) for d in vuela]
        ultimo = D.partes[-1][0]
        comprueba("    lo que suelta el pico lejos del montón no va solo hasta él: espera al corte", vuela and all((d["t5"][q] >= d["t3"][q]).all() and all(any(abs(t - c_ - 0.5) < 0.01 for c_ in (*D.saltos, 1e6 + ultimo)) or t > 1e5 for t in d["t5"][q]) for d, q in lejos if q.any()), [d["t5"][:3] for d, _ in lejos])
        comprueba("    y lo que cae cerca rueda como siempre", all((d["t5"][~q] == d["t3"][~q]).all() for d, q in lejos))

print("== las hojas, con el rastrillo ==")
for frase, m in (("Una mujer rastrilla la hierba", "hojas"), ("Un hombre recoge las hojas secas del jardín", "hojas"), ("Una anciana barre las hojas", "hojas"), ("Un hombre amontona la hojarasca con una pala", "hojas"), ("Un hombre rastrilla la arena", "arena")):
    W = TR.lee(frase, None, 5, 1.7)
    comprueba(f"«{frase}»", (W["verbo"], W["material"], W["herramienta"]) == ("rastrillar", m, "rastrillo"), (W["verbo"], W["material"], W["herramienta"]))
comprueba("«recoge una caja» no es rastrillar", TR.lee("Un hombre recoge una caja", None, 5, 1.7)["verbo"] is None)
comprueba("y en una hojarasca se cava como en la hierba", TR.lee("cava un hoyo entre las hojas secas", None, 5, 1.7)["material"] == "cesped", TR.lee("cava un hoyo entre las hojas secas", None, 5, 1.7)["material"])
D = FA.prepara(TR.lee("Una mujer rastrilla la hierba", None, 5, 1.64), talle("baja", 1.64), 12)
comprueba("el suelo se queda como estaba", not D.claves and float(np.abs(D.T.Z - D.T.Z0).max()) == 0.0, len(D.claves))
van = [d for d in D.trozos if "t0" in d]
vistas = [d for d in van if np.ptp(d["t0"]) > 0]
quietas = sum(d["n"] for d in D.trozos if "t0" not in d)
comprueba("se mueven muchas, y cada una una sola vez", len(vistas) == D.cuentas["se_ven"] and sum(d["n"] for d in van) > 300 and quietas > 100, (len(vistas), [d["n"] for d in van], quietas))
peor = [0.0, 0.0, 0.0]
for d in vistas:
    f0, S = next((a, S) for a, b, S in D.partes if a < d["t0"].min() <= b + 1)
    U = S.U

    def en(t, p):
        i = np.clip(np.round(t - 1 - f0).astype(int), 0, U.n - 1)
        return U.P[i] + np.einsum("nij,nj->ni", U.R[i], p)
    peor[0] = max(peor[0], float(np.linalg.norm(en(d["t0"], d["q0"]) - d["p0"], axis=1).max()))
    peor[1] = max(peor[1], float(np.linalg.norm(en(d["t2"], d["q1"]) - d["sale"], axis=1).max()))
    peor[2] = max(peor[2], float(np.linalg.norm(d["fin"] - d["sale"], axis=1).max()))
comprueba("las púas las cogen donde están y las dejan donde las levantan: ninguna da un salto", peor[0] < 0.012 and peor[1] < 0.03 and peor[2] < 0.45, [round(v, 3) for v in peor])
cy, an = D.F["centro"][1], D.F["ancho"]
fin = np.concatenate([d["fin"] for d in van])
comprueba("acaban juntas, en un cordón al borde de lo que se ha rastrillado", (np.abs(fin[:, 1] - np.median(fin[:, 1])) < 0.30).mean() > 0.95 and np.median(fin[:, 1]) > cy + 0.3 * an, (round(float(np.median(fin[:, 1])), 2), cy, an))
comprueba("    unas encima de otras", float(np.percentile(fin[:, 2], 95) - np.percentile(fin[:, 2], 5)) > 0.016 and float(np.ptp(fin[:, 2])) < 0.09, (round(float(np.percentile(fin[:, 2], 95) - np.percentile(fin[:, 2], 5)), 3), round(float(np.ptp(fin[:, 2])), 3)))
comprueba("suena a hojas, y no a tierra", {q["que"] for q in D.sucesos if "rastrill" in q["que"]} == {"rastrilla las hojas"}, {q["que"] for q in D.sucesos})

for frase, cual, alto in (("rastrilla la tierra del huerto", "alto", 1.80), ("Una mujer rastrilla la hierba", "baja", 1.64)):
    D = FA.prepara(TR.lee(frase, None, 5, alto), talle(cual, alto), 6)
    r = {k: 0.0 for k in ("muneca", "mano", "vencido", "brazo", "cuerpo")}
    r["cara"] = r["tira"] = 9.0
    for *_, S in D.partes:
        q, U, m = S.huesos, S.U, S.manos["R"]
        va = np.logical_or.reduce([(U.T >= a["dentro"]) & (U.T <= a["lanza"]) for a in S.A])
        r["muneca"] = max(r["muneca"], float(np.percentile(np.abs(m.dobla[va]), 95)))
        r["mano"] = max(r["mano"], float((m.muneca[:, 2] - q["hombro"]["R"][:, 2])[va].max()) + 1.0)
        r["cara"] = min(r["cara"], float(np.linalg.norm(U.P + U.u * D.H["largo"] - (q["cabeza"] + (q["cabeza"] - q["cuello"]) * 0.5), axis=1).min()))
        r["brazo"] = max(r["brazo"], *(float((np.linalg.norm(S.manos[x].muneca - q["hombro"][x], axis=1) / D.t.arm).max()) for x in "LR"))
        r["cuerpo"] = max(r["cuerpo"], float(FA.estorba(D.t, q, U, S.pies).max()))
        for a in S.A:
            i, j = int(a["dentro"] * 30), min(U.n - 1, int(a["lanza"] * 30))
            r["tira"], r["vencido"] = min(r["tira"], float(np.linalg.norm(U.P[i, :2] - U.P[j, :2]))), max(r["vencido"], float((S.x[:, 3] + S.x[:, 6])[j]))
    r = {k: round(v, 2) for k, v in r.items()}
    comprueba(f"«{frase}»: tira medio metro largo, y acaba erguido", r["tira"] > 0.48 and r["vencido"] < 34, r)
    comprueba("    con la mano de arriba por debajo del hombro y la muñeca casi recta", r["mano"] < 1.0 and r["muneca"] < 50, r)
    comprueba("    el mango, ni en la cara ni en el cuerpo, y sin que falte brazo", r["cara"] > 0.17 and r["cuerpo"] < 0.04 and r["brazo"] < 1.06, r)

print("== una capa que se quita, y el agua del hoyo ==")
for frase, cual, alto in (("Un anciano quita la nieve con una pala y la echa a su derecha", "alto", 1.74), ("Una mujer quita la arena con una pala", "baja", 1.64)):
    W = TR.lee(frase, None, 5, alto)
    D = FA.prepara(W, talle(cual, alto), 12)
    T, M = D.T, TR.MATERIALES[W["material"]]
    V = TI.Vista(T, D.es)
    F = {**D.F, "centro": (D.es * D.F["centro"][0], D.F["centro"][1])}
    baja = (T.Z0 - T.Z)[TI.dentro(D.F, V.X, V.Y) > 0.06]
    comprueba(f"«{frase}»: la quita hasta el suelo, y nada más", (baja > 0.8 * D.F["hondo"]).mean() > 0.6 and baja.max() < D.F["hondo"] + 0.05, (round(float((baja > 0.8 * D.F["hondo"]).mean()), 2), round(float(baja.max()), 2)))
    ps = FA.gestos()["palada"].corta(TI.Vista(TI.Terreno(*T.x[[0, -1]], *T.y[[0, -1]]), D.es), D.F, TI.perfil(TI.Vista(TI.Terreno(*T.x[[0, -1]], *T.y[[0, -1]]), D.es), D.F, D.M, 5), D.M, D.H, D.W, D.t, 5, (0.0, 0.0))
    y = [p["E"][1] for p in ps]
    comprueba("    a bloques, y empezando por lo que tiene más lejos", all(p.get("bloque") for p in ps) and np.mean(y[:len(y) // 3]) < np.mean(y[-len(y) // 3:]) - 0.12, (len(ps), round(float(np.mean(y[:len(y) // 3])), 2), round(float(np.mean(y[-len(y) // 3:])), 2)))
    van = [d for d in D.trozos if "t0" in d]
    comprueba("    y ningún terrón asoma antes de que lo muevan", max(float((d["p0"][:, 2] + 0.9 * d["r"] - T.alto(d["p0"][:, 0], d["p0"][:, 1], T.visto)).max()) for d in van) < 0)
comprueba("debajo de la nieve hay hierba y tierra, y no más nieve", TR.MATERIALES["nieve"]["debajo"] and TR.MATERIALES["nieve"]["debajo"] != TR.MATERIALES["nieve"]["colores"])
D = FA.prepara(TR.lee("Un hombre cava un hoyo en tierra húmeda bajo la lluvia", None, 5, 1.8), talle("alto", 1.8), 12)
fo = sorted(D.fondos)
fondo = np.array([q[1] for q in fo])[np.clip(np.searchsorted([q[0] for q in fo], np.arange(D.n), "right") - 1, 0, len(fo) - 1)]
sobra = D.agua - fondo
comprueba("bajo la lluvia, el hoyo hace un charco en el fondo: ni antes de abrirlo, ni lleno de golpe", D.W["agua"] == "llueve" and sobra[fondo > -0.05].max() < 0 and 0.01 < sobra[fondo < -0.05].max() < 0.07, (np.round(sobra[::30], 3).tolist(), np.round(fondo[::30], 2).tolist()))
t = talle("alto", 1.8)
for l in "LR":
    a, b = FA.nudillos(t, l, TR.HERRAMIENTAS["pala"]["radio"][0], 0.0, donde=True)
    comprueba(f"los cuatro dedos de la mano {'izquierda' if l == 'L' else 'derecha'} ocupan lo que ocupa una mano en la empuñadura", 0.06 < b - a < 0.10 and a < 0 < b, (round(a, 3), round(b, 3)))

print("== los terrones quietos, apoyados ==")
for frase, segundos in (("Un jardinero llena una carretilla de tierra", 14), ("Un hombre tapa un hoyo", 14)):
    D = FA.prepara(TR.lee(frase, None, 5, 1.76), talle("alto", 1.76), segundos)
    vaso, mal, al_vaso = D.vaso if hasattr(D, "vaso") else None, 0, 0
    for d in D.trozos:
        posa = np.asarray(d.get("posa", np.ones(d["n"])))
        en = np.zeros(d["n"], bool) if vaso is None else np.hypot(d["fin"][:, 0] - vaso.mo[0], d["fin"][:, 1] - vaso.mo[1]) < 0.75
        en &= d["fin"][:, 2] > 0.20                            # dentro de la carretilla, y no al lado
        mal += int(((posa == 1) & en).sum() + ((posa != 1) & ~en & (d.get("t3", np.zeros(d["n"])) < 1e5)).sum())
        al_vaso += int(en.sum())
    comprueba(f"«{frase}»: cada terrón sabe si acaba en el suelo o en la carretilla", mal == 0 and (al_vaso > 100) == (vaso is not None), (mal, al_vaso))
d = TI.espera({"fin": np.array([[2.0, 0, 0], [0.1, 0, 0], [2.0, 0, 0]]), "toca": np.zeros((3, 3)), "t2": np.array([80.0, 80, 99.8]), "t3": np.array([95.0, 95, 104]), "t4": np.array([110.0, 110, 120])}, 100)
comprueba("lo que aún volaba cuando se corta el plano ya ha caído en el siguiente", (d["t3"] < 100.5).all() and (d["t2"] < d["t3"]).all() and d["t5"][0] == d["t5"][2] == 100.5 and d["t5"][1] == 95.0, d)

print("== una calle ==")
import bpy_falso  # noqa: E402

bpy_falso.pon()
import clima as CL  # noqa: E402
import escena as ES  # noqa: E402
import lugares as LU  # noqa: E402

C = {k: LU.calle(PD.lee({"escena_id": "x", "indicacion": f"Un hombre camina por {k}"}, [])["_lugar"]) for k in ("una avenida con palmeras", "la calle de un pueblo")}
ave, pue = C["una avenida con palmeras"], C["la calle de un pueblo"]
comprueba("sabe lo alto que es lo que hay a los lados", ave["sube"] > 14 > 9 > pue["sube"] > 2.5, (ave["sube"], pue["sube"]))
for n, c in C.items():
    for alto in (66, 30, 7):
        g = CL.por_la_calle(c, alto)
        sombra = c["sube"] / np.tan(np.radians(alto)) * np.sin(np.radians(g))
        comprueba(f"{n}, con el sol a {alto}°: entra en la calzada", g <= CL.GIRO and (sombra < 0.7 * (c["medio"] + c["acera"]) or g <= 2.01), (round(g, 1), round(sombra, 1)))
comprueba("fuera de una calle, el sol donde siempre", np.allclose(CL.hacia_el_sol(), [-0.643, -0.766], atol=1e-3), str(CL.hacia_el_sol()))

gente = [types.SimpleNamespace(id=str(i), pos=None, sitio=(0, 0, 0), giro=0.0, hace=[{"cruza": "calle"}]) for i in range(2)]
quieto = types.SimpleNamespace(id="q", pos=None, sitio=(1, 2, 0), giro=0.0, hace=[])
van, por = ES.al_bordillo([*gente, quieto], ave)
comprueba("quien la cruza sale del bordillo, y de cara a la otra acera", van == gente and all(-ave["medio"] < P.sitio[0] < -ave["medio"] + 1.2 and P.giro == 90.0 for P in van), [(P.sitio, P.giro) for P in van])
comprueba("    si son dos, ni en fila ni uno tapando al otro", abs(van[0].sitio[1] - van[1].sitio[1]) > 0.9 and van[1].sitio[0] - van[0].sitio[0] > 0.4)
comprueba("    y por donde pasan queda libre: la calzada entera y la acera de enfrente", min(p[0] for p in por) <= -ave["medio"] and max(p[0] for p in por) > ave["medio"] and any(p[0] > ave["medio"] and p[1] < -6 for p in por))
comprueba("a quien no la cruza no se le toca", quieto.sitio == (1, 2, 0) and ES.al_bordillo([quieto], ave)[0] == [] and ES.al_bordillo(gente, None)[0] == [])

print(f"FALLOS: {len(fallos)}: {fallos}" if fallos else "TODO BIEN")
sys.exit(1 if fallos else 0)
