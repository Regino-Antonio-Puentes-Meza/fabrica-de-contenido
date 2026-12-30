"""    python panel/pruebas/prueba_agua.py

El agua y el mar del «3D realista» (motor/taller/estudio/agua.py, mar.py y parajes.py, sin Blender): cada agua de la tabla y cada
situación del mar corre un rato y se mide, que no asome por el suelo, que no salte, que ni crezca ni mengüe sola, que vaya hacia donde
baja y que ninguna gota se quede en el aire; la misma semilla da la misma agua; el cauce no deja charcos fuera; quien la pisa la mueve, se
moja hasta donde le llega y anda más despacio cuanto más le cubre; lo que pesa poco flota y se va con la corriente, y lo demás se hunde; el
mar crece con su estado, sigue más allá de lo calculado sin costura, y un lago es la misma orilla con otra enfrente."""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
try:
    import numpy as np
except ImportError:
    print("SIN NUMPY: no se puede probar (viene con Blender; aquí, python3-numpy)")
    sys.exit(0)

EST = Path(__file__).resolve().parents[2] / "motor" / "taller" / "estudio"
sys.path.insert(0, str(EST))
import agua as AL  # noqa: E402
import bpy_falso  # noqa: E402
import mar as MA  # noqa: E402
import movimiento as MV  # noqa: E402
import parajes as PA  # noqa: E402

fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


def sitio(J: dict, semilla: int = 3, libre=(), alto: float = 1.7):
    """El sitio con agua que pide ese JSON, asentado, y lo que se ha avisado al leerlo."""
    avisos = []
    D = PA.lee(J, avisos)
    return PA.prepara(D[0], semilla, libre, "previa", alto), avisos


def corre(P, segundos: float = 1.6, piernas=(), sueltas=()):
    PA.vive(P, int(segundos * MV.FPS), piernas, sueltas, "previa", 1.0)
    return PA.comprueba(P)


print("Cada agua de la tabla corre, y se mide")
hechas = {}
for n in AL.AGUAS:
    P, av = sitio({"agua": n})
    r = corre(P, 3.0 if AL.AGUAS[n]["clase"] == "sube" else 1.6)
    hechas[n] = P
    comprueba(f"{n}: {', '.join(f'{k} {v}' for k, v in r['medidas'].items())}", not r["fallos"] and not av, (r["fallos"], av))
for n in ("rio", "arroyo", "canal", "cascada"):
    m = PA.comprueba(hechas[n])["medidas"]
    comprueba(f"{n}: la corriente va hacia abajo (detrás de una piedra, algún remolino), y baja {m['cae_cm']} cm", m["cae_cm"] > 0 and m["hacia_abajo_pc"] >= 85, m)
q = [AL.AGUAS[n]["velocidad"] for n in ("arroyo", "canal")]
v = [float(np.hypot(*hechas[n].C.corriente())[hechas[n].C.h > 0.1].mean()) for n in ("arroyo", "canal")]
comprueba("la que se pide más rápida va más rápida, y a lo que se pide, poco más o menos", v[0] > v[1] and all(0.4 < a / b < 1.7 for a, b in zip(v, q)), (v, q))
fuera = {}
for n in ("arroyo", "cascada", "rio"):
    P = hechas[n]
    d, _ = P.traza.de(P.C.X, P.C.Y)
    fuera[n] = int(((np.abs(d) > P.D["ancho"] / 2 * 1.45) & (P.C.h > 0.01)).sum())
comprueba("ninguno se sale a los hoyos de la hierba", not any(fuera.values()), fuera)
A, _ = sitio({"agua": "arroyo"})
B, _ = sitio({"agua": "arroyo"}, 4)
comprueba("con la misma semilla, la misma agua; con otra, otras piedras", np.array_equal(A.C.h, sitio({"agua": "arroyo"})[0].C.h) and [p[:2] for p in A.piedras] != [p[:2] for p in B.piedras])
libre = ((0.0, 0.0, 0.8),)
comprueba("por donde va a pasar alguien no hay piedras", not [p for p in sitio({"agua": "arroyo"}, 5, libre)[0].piedras if np.hypot(p[0], p[1]) < 0.8 + p[2] * 0.5])

print("Lo que se pide se cumple, y lo que no se entiende se avisa")
P, av = sitio({"agua": {"tipo": "arroyo", "hasta": "rodilla"}}, alto=1.7)
honda = float(np.percentile(P.media[P.media > 0.02], 95))
comprueba("«con el agua por la rodilla»: cubre lo que hay hasta la rodilla de quien la cruza", 0.32 < honda < 0.62 and not av, (honda, av))
nino = float(np.percentile((q := sitio({"agua": {"tipo": "arroyo", "hasta": "rodilla"}}, alto=1.2)[0]).media[q.media > 0.02], 95))
comprueba("y a un niño, menos: es su rodilla", nino < honda - 0.05, (nino, honda))
_, av = sitio({"agua": {"tipo": "rio", "sabor": "limón"}})
comprueba("un campo que no existe se dice", any("sabor" in a for a in av), av)
av = []
comprueba("un agua que no existe se queda en la más parecida, o en ninguna, y se avisa", (PA.lee({"agua": "géiser"}, av) is not None) and av, av)

print("La gente la mueve, y se moja")


def cruza(honda_de: str, alto: float = 1.7, seg: float = 4.0):
    """Alguien entra en un arroyo con el agua por ahí y sigue cruzando: el sitio, y lo que se ha medido."""
    P, _ = sitio({"agua": {"tipo": "arroyo", "hasta": honda_de}}, 3, ((0, 0, 0.8),), alto)
    k = alto / 1.75
    c = MV.Cuerpo(alto, *(tuple(k * v for v in p) for p in ((0.095, 0.01, 0.93), (0.10, -0.02, 0.50), (0.105, 0.02, 0.08), (0.11, -0.11, 0.02), (0.105, 0.065, 0.0), (0, 0.0, 0.98))))
    Q = MV.plan([("camina", {"seg": seg})], c, (0.0, 2.3), 0.0, True, segundos=seg, semilla=3, medio=P.honda)
    _, info = MV.cuerpo_entero(Q, c, suelo=lambda t, x, y: P.alto(x, y))
    return P, corre(P, seg, PA.piernas_de(info, c, "ana")), info


P, r, info = cruza("rodilla")
comprueba("cruzando con el agua por la rodilla, nada falla", not r["fallos"], r["fallos"])
s = [x for x in P.sucesos if x.get("quien") == "ana"]
comprueba("cada pisada suena en su momento", len([x for x in s if x["que"] == "pisada en agua"]) + len([x for x in s if x["que"] == "pierna que empuja el agua"]) >= 2 and all(0 <= x["seg"] <= 4.0 for x in s), s)
comprueba("salpica, y ninguna gota se queda en el aire", P.gotas and len(P.gotas["t0"]) > 40 and r["medidas"]["en_el_aire_pc"] <= 2, r["medidas"])
L = P.lineas["ana"]
comprueba("la ropa se moja hasta donde le llega el agua, y no se seca a mitad del plano", all(0.30 < v.max() < 0.75 and (np.diff(v) >= -1e-9).all() for v in L.values()), {k: round(float(v.max()), 2) for k, v in L.items()})
f = [float(MV.freno(h, 1.7)) for h in (0.0, 0.10, 0.30, 0.47, 0.80)]
comprueba("cuanto más le cubre, más despacio va; por la rodilla, a la mitad", f[0] == 1 and all(a > b for a, b in zip(f, f[1:])) and 0.4 < f[3] < 0.65, f)

P, _ = sitio({"mar": {"estado": "rizada", "situacion": "orilla"}}, libre=[(0, y, 0.6) for y in np.arange(-2.5, 2.6, 0.5)])
c = MV.Cuerpo(1.78, *(tuple(1.017 * v for v in p) for p in ((0.095, 0.01, 0.93), (0.10, -0.02, 0.50), (0.105, 0.02, 0.08), (0.11, -0.11, 0.02), (0.105, 0.065, 0.0), (0, 0.0, 0.98))))
Q = MV.plan([("espera", {"seg": 1.0}), ("corre", {"a": [0.0, float(P.y0) + 1.6], "vel": 3.8}), ("espera", {"seg": 4.0})], c, (0.0, float(P.y0) - 4.0), 180.0, segundos=5, medio=lambda x, y: float(P.honda(x, y)))
r = corre(P, 5.0, PA.piernas_de(MV.cuerpo_entero(Q, c, lambda t, x, y: P.alto(x, y))[1], c, "él"))
comprueba("alguien entra corriendo en el mar: el agua se levanta sin quebrarse en picos", r["medidas"]["picos_pc"] < 30 and not r["fallos"], r)
quieta = AL.tiende
AL.tiende = lambda C, z, ya, vueltas=6: (z, C.h > AL.SECO)
P2, _ = sitio({"mar": {"estado": "rizada", "situacion": "orilla"}})
roto = corre(P2, 5.0, PA.piernas_de(MV.cuerpo_entero(Q, c, lambda t, x, y: P2.alto(x, y))[1], c, "él"))["medidas"]["picos_pc"]
AL.tiende = quieta
comprueba("(sin tender los saltos, sí se quebraba: la medida lo ve)", roto > 1.5 * r["medidas"]["picos_pc"], (roto, r["medidas"]["picos_pc"]))

print("Un puente se cruza en seco")
for que in ({"tipo": "rio"}, {"tipo": "arroyo"}, {"tipo": "canal"}, {"tipo": "rio", "ancho": 5}):
    P, av = sitio({"agua": {**que, "puente": True}}, 3, [(0.0, float(y), 0.62) for y in np.arange(-5.5, 5.6, 0.35)])
    x0, x1, y0, y1, _ = P.muelle["caja"]
    ys = np.arange(y0 + 0.02, y1, 0.05)
    z = np.array([P.alto(0.0, y) for y in ys])
    agua = np.array([float(P.honda(0.0, y)) for y in ys])
    aire = min(z[i] - P.nivel_en(0.0, ys[i]) for i in np.flatnonzero(agua > 0.02))
    va = P.sitio("otra orilla", (0.0, y1 + 0.5))
    comprueba(f"{que}: de tierra a tierra ({y1 - y0:.1f} m), {100 * aire:.0f} cm por encima del agua, sin cubrir nada y sin escalones", not av and agua[[0, -1]].max() < 0.005 and agua.max() > 0.2 and aire > 0.15 and max(P.cubre(0.0, y) for y in ys) == 0
              and np.abs(np.diff(z)).max() < 0.02 and max(z[0] - P.alto(0.0, y0 - 0.05), z[-1] - P.alto(0.0, y1 + 0.05)) < 0.20, (av, aire, float(np.abs(np.diff(z)).max()), z[0], z[-1]))
    comprueba("    quien lo cruza va recto por él, y quien está a un lado, antes va hasta la entrada", np.shape(va) == (2,) and abs(va[0]) < 0.01 and va[1] < y0 - 0.5 and np.shape(P.sitio("otra orilla", (3.0, y1 + 1.0))) == (2, 2), str(va))
    comprueba("    si es largo, sobre pilares que el agua rodea; si no, de una pieza", len(P.muelle["pilotes"]) == (4 if y1 - y0 > 6.5 else 0) and all(float(P.C.h[int(np.argmin(np.abs(P.C.y - y))), int(np.argmin(np.abs(P.C.x - x)))]) < 0.02 for x, y in P.muelle["pilotes"]), P.muelle["pilotes"])
    r = corre(P)
    comprueba("    y el agua sigue corriendo bien", not r["fallos"], r["fallos"])
P, _ = sitio({"agua": {"tipo": "arroyo", "puente": True, "hasta": "rodilla"}})
comprueba("si se pide el agua por la rodilla, se cruza por el agua", np.shape(P.sitio("otra orilla", (0.0, 3.0))) == (2,) and P.cubre(1.5, 0.0) > 0.2)
P, _ = sitio({"agua": {"tipo": "lago", "muelle": True}})
a = P.muelle["caja"]
comprueba("y encima de un muelle, tampoco cubre", P.cubre(0.5 * (a[0] + a[1]), a[3] - 0.5) == 0 and float(P.honda(0.5 * (a[0] + a[1]), a[3] - 0.5)) > 0.1)

print("Lo que cae al agua flota o se hunde, según lo que pesa")
P, _ = sitio({"agua": "rio"})
x0 = float(P.C.x[len(P.C.x) // 2])
y0 = float(P.C.y[int(np.argmax(P.media[:, len(P.C.x) // 2]))])
cosas = {n: PA.Suelta(n, x0, y0, 0.0, PA.FLOTAN[n][:3], PA.FLOTAN[n][3]) for n in ("tronco", "pelota", "piedra")}
r = corre(P, 2.0, (), list(cosas.values()))
z = {n: float(c.q[2]) - float(P.nivel_en(c.q[0], c.q[1])) for n, c in cosas.items()}
va = {n: float(np.hypot(c.va[-1][0] - c.va[0][0], c.va[-1][1] - c.va[0][1])) for n, c in cosas.items()}
comprueba("el tronco y la pelota se quedan arriba; la piedra baja", all(abs(z[n]) < 0.16 for n in ("tronco", "pelota")) and z["piedra"] < -0.25, z)
comprueba("y a los que flotan se los lleva la corriente; a la piedra, casi nada", va["tronco"] > 0.6 and va["pelota"] > 0.6 and va["piedra"] < 0.5 * va["tronco"], va)
P, _ = sitio({"agua": {"tipo": "arroyo", "flota": "barco de papel"}}); s_ = PA.sueltas_de(P, []); corre(P, 5.0, (), s_); q = np.array(s_[0].va)[:, :2]
comprueba("un barco de papel rodea las piedras: no se queda varado", np.linalg.norm(q[-1] - q[0]) > 1.2 and np.linalg.norm(q[149] - q[90]) > 0.4, q[[0, 60, 90, 120, 149]].round(2).tolist())
barco = PA.Suelta("barco de papel", x0, y0, 0.0, PA.FLOTAN["barco de papel"][:3], PA.FLOTAN["barco de papel"][3]); P, _ = sitio({"agua": "rio"}); corre(P, 5.0, (), [barco]); pl = PA.planos(P, 150)[1]
comprueba("si no hay nadie y algo baja con el agua, el segundo plano se va con ello", callable(pl["a"]) and np.allclose(pl["a"](4.0), np.array(barco.va)[120, :3]), pl)
c = PA.Suelta("caja", x0, y0, 0.0, (0.42, 0.32, 0.26), 0.4, cae=0.6)
P, _ = sitio({"agua": "rio"})
corre(P, 1.6, (), [c])
s = [x for x in P.sucesos if x["que"] == "algo cae al agua"]
comprueba("lo que cae, cae cuando se dice, y suena entonces", len(s) == 1 and abs(s[0]["seg"] - 0.6) < 0.1, s)

print("El mar")
O = {n: MA.Oleaje(d["ola"], semilla=5) for n, d in MA.ESTADOS.items()}
g = np.meshgrid(np.linspace(-60, 60, 90), np.linspace(-60, 60, 90))
alta = {n: 4 * float(np.std([o.altura(*g, t) for t in (0.0, 3.1, 7.7)])) for n, o in O.items()}
comprueba("cada estado levanta la ola que dice", all(abs(alta[n] / MA.ESTADOS[n]["ola"] - 1) < 0.35 for n in O), {n: (round(alta[n], 2), MA.ESTADOS[n]["ola"]) for n in O})
comprueba("y cuanto más grande, más separadas vienen", (np.diff([o.T for o in O.values()]) > 0).all(), [round(o.T, 1) for o in O.values()])
for n, J in (("orilla en calma", {"estado": "calma"}), ("orilla con marejada", {"estado": "marejada"}), ("temporal contra las rocas, con muelle", {"estado": "temporal", "situacion": "rocas", "muelle": True}), ("mar abierto con una barca", {"estado": "marejada", "situacion": "abierto", "barcas": 1})):
    P, av = sitio({"mar": {"situacion": "orilla", **J}})
    r = corre(P, 2.4)
    hechas[n] = P
    comprueba(f"{n}: {', '.join(f'{k} {v}' for k, v in r['medidas'].items())}", not r["fallos"] and not av, (r["fallos"], av))
P = hechas["orilla con marejada"]
que = {x["que"] for x in P.sucesos}
comprueba("la ola rompe y se retira, y queda dicho cuándo suena", "ola que rompe" in que and "mar de fondo" in que, que)
moja = P.C.b > P.nv + 0.03
comprueba("sube por la arena y la deja mojada", bool((P.C.moja[moja] > 0.3).any()))
P = hechas["temporal contra las rocas, con muelle"]
comprueba("contra las rocas choca y salta", "ola que choca contra la roca" in {x["que"] for x in P.sucesos} and P.gotas and len(P.gotas["t0"]) > 300, len(P.gotas["t0"]) if P.gotas else 0)
b = hechas["mar abierto con una barca"].barcas[0]
comprueba("la barca sube, cabecea y se balancea con la ola, sin dar saltos", np.ptp(b["z"]) > 0.1 and np.ptp(b["cabecea"]) > 1 and np.abs(np.diff(b["z"])).max() < 0.12, (np.ptp(b["z"]), np.ptp(b["cabecea"]), np.abs(np.diff(b["z"])).max()))

print("La costa sigue a los lados, y un lago tiene otra orilla")
P = hechas["orilla con marejada"]
if P.espejos:
    a, b = float(P.C.x[0]), float(P.C.x[-1])
    y = np.linspace(float(P.C.y[0]) + 1, float(P.C.y[-1]) - 1, 40)
    s = max(float(np.abs(P.superficie_en(np.full(40, x - 0.05), y, 1.0) - P.superficie_en(np.full(40, x + 0.05), y, 1.0)).max()) for x in (a, b))
    comprueba("donde acaba lo calculado no hay escalón", s < 0.06, s)
cam = P.sobre_el_agua(0.0, float(P.C.y[-1]) - 1.0)
comprueba("la cámara no se mete en el mar, y en la arena seca no estorba nadie", cam is not None and cam > P.nv + 0.2 and P.sobre_el_agua(0.0, float(P.C.y[0]) + 0.3) is None, cam)
L = hechas["lago"]
comprueba("un lago: la misma orilla, con otra enfrente; el mar no la tiene", L.clase == "mar" and L.otra is not None and P.otra is None)
comprueba("y en él no rompen olas", not {"ola que rompe", "agua que se retira de la arena"} & {x["que"] for x in L.sucesos}, L.sucesos)
ribera = [float(L.otra.alto(np.array(x), np.array(L.D["ancho"] + 25.0))) for x in (-20.0, 0.0, 20.0)]
comprueba("la de enfrente sale del agua", all(z > L.nv for z in ribera), ribera)

print("La nube de rocío de una ola no se apila")
bpy_falso.pon()
import superficie as SU  # noqa: E402
az = np.random.default_rng(3)
n, vi, T = 260, np.array([1.5, 0.0, -0.45]), 0.75
sitios, sale, t0, dura, talla = az.normal(0, 0.5, (n, 3)), az.normal(0, 1.0, (n, 3)) + [0, 0, 4.0], az.uniform(0, 1.2, n), az.uniform(1.5, 3.4, n), az.uniform(0.45, 0.9, n)
van = SU._sin_apilar(sitios, sale, t0, dura, talla, vi, T)


def tapan(j) -> int:
    """Desde el lado que más, cuántos jirones se ven uno detrás de otro, del principio al final."""
    peor = 0
    for t in np.linspace(0.1, 4.0, 14):
        e = t - t0[j]
        viva = (e > 0) & (e < dura[j])
        c = (sitios[j] + vi * e[:, None] + (sale[j] - vi) * T * (1 - np.exp(-e / T))[:, None])[viva]
        r = (talla[j] * (0.35 + 1.5 * np.sqrt(np.clip(e / dura[j], 0, 1))))[viva]
        for a in np.radians([0, 45, 90, 135]):
            lado, alto = c @ [np.cos(a), np.sin(a), 0], c[:, 2]
            peor = max(peor, max((int((np.hypot(lado - x, alto - z) < 0.75 * r).sum()) for x, z in zip(lado, alto)), default=0))
    return peor


todos, quedan = tapan(np.arange(n)), tapan(van)
comprueba("amontonados, quien pinta los vería negros: se quedan solo los que caben, y siguen siendo nube", todos > 30 and quedan <= 16 and len(van) >= 12, (todos, quedan, len(van)))
lejos = SU._sin_apilar(np.c_[np.arange(40) * 9.0, np.zeros(40), np.zeros(40)], np.tile([0, 0, 4.0], (40, 1)), np.linspace(0, 40, 40), np.full(40, 2.0), np.full(40, 0.6), vi, T)
comprueba("y si no se tapan, se quedan todos", len(lejos) == 40, len(lejos))

print("\nTODO BIEN" if not fallos else f"\nFALLAN {len(fallos)}: " + "; ".join(fallos))
sys.exit(1 if fallos else 0)
