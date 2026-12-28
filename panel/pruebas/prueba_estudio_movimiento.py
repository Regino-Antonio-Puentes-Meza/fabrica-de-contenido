"""    python panel/pruebas/prueba_estudio_movimiento.py

Cómo se mueve la gente del «3D realista» (motor/taller/estudio/movimiento.py), sin Blender: que el pie apoyado no resbala vaya hacia
donde vaya, que de lado abre el pie de ese lado y el cuerpo sigue mirando al frente, que los pies no se atraviesan, que el tronco va
derecho, y que la cabeza, los brazos y las manos ocupadas hacen lo suyo. Los huesos de verdad los mide `comprueba_movimiento.py`."""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
try:
    import numpy as np
except ImportError:
    print("SIN NUMPY: no se puede probar el movimiento (viene con Blender; aquí, python3-numpy)")
    sys.exit(0)

EST = Path(__file__).resolve().parents[2] / "motor" / "taller" / "estudio"
sys.path.insert(0, str(EST))
import movimiento as MV  # noqa: E402

fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


# las medidas de los esqueletos de ref_mujer y ref_hombre: a una las rodillas le salen hacia fuera y al otro hacia dentro
CUERPOS = {
    "ella": MV.Cuerpo(1.6583, (0.0966, -0.0168, 0.8449), (0.1359, -0.0485, 0.475), (0.1637, -0.0264, 0.0679), (0.1704, -0.1341, 0.0109), (0.1637, 0.0175, 0), (0, 0.0034, 0.9891)),
    "él": MV.Cuerpo(1.8437, (0.1129, 0.0047, 0.9819), (0.154, -0.0306, 0.533), (0.2057, -0.0161, 0.0753), (0.2095, -0.1492, 0.0085), (0.2057, 0.0327, 0), (0, 0.0169, 1.1444)),
}
CASOS = {
    "camina": [("camina", {"metros": 3}), ("espera", {"seg": 1})],
    "corre": [("corre", {"metros": 8}), ("espera", {"seg": 1})],
    "lado_izquierda": [("espera", {"seg": 0.7}), ("lado", {"hacia": "izquierda", "metros": 2}), ("espera", {"seg": 1})],
    "lado_derecha": [("lado", {"hacia": "derecha", "metros": 2}), ("espera", {"seg": 1})],
    "cruza": [("cruza", {"hacia": "izquierda", "metros": 4}), ("espera", {"seg": 1})],
    "retrocede": [("retrocede", {"metros": 2.5}), ("espera", {"seg": 1})],
    "esquina": [("camina", {"metros": 2.5}), ("lado", {"hacia": "izquierda", "metros": 2}), ("camina", {"metros": 2.5})],
    "vector": [("dirige", {"vector": [(0.3, (0, 1)), (2.3, (-1, 0)), (4.3, (1, 0)), (6.3, (0, -1)), (8.3, (0.7, 0.7)), (10, (0, 0))], "seg": 11.5})],
    "mirando": [("camina", {"a": [(2, -2), (0, -4)], "mirando": (0, -8)})],
}


def mueve(c, ordenes, **k):
    q = MV.plan(ordenes, c)
    return MV.cuerpo_entero(q, c, **k)


def bola(c, r, i, l):
    """Dónde está la bola del pie en el mundo: es lo que pisa hasta el final del apoyo."""
    m = np.array([1 if l == "L" else -1, 1, 1])
    giro, sitio = r["foot_ik." + l]
    return np.einsum("nij,nj->ni", MV._rot("z", i["h"]), sitio + c.tobillo * m + np.einsum("nij,j->ni", giro, c.bola * m)) + i["raiz"]


def inclina(r):
    x = (r["torso"][0] @ r["chest"][0])[:, :, 2]
    return np.degrees(np.arctan2(-x[:, 1], x[:, 2]))


for quien, c in CUERPOS.items():
    for n, ordenes in CASOS.items():
        r, i = mueve(c, ordenes)
        peor = 0.0
        for l in "LR":
            b, ap = bola(c, r, i, l), i["tobillos"][l][1]
            q = ap[1:] & ap[:-1] & (np.maximum(b[1:, 2], b[:-1, 2]) < c.tobillo[2] + c.bola[2] + 0.006)
            peor = max(peor, float(np.linalg.norm(np.diff(b[:, :2], axis=0), axis=1)[q].max()))
        comprueba(f"{quien}, {n}: el pie apoyado no resbala", peor < 0.004, f"{1000 * peor:.1f} mm")
        d = np.linalg.norm(i["tobillos"]["L"][0][:, :2] - i["tobillos"]["R"][0][:, :2], axis=1).min()
        comprueba(f"{quien}, {n}: los pies no se atraviesan", d > 0.09, f"{100 * d:.0f} cm")
        comprueba(f"{quien}, {n}: los pesos suman 1", np.allclose(i["mezcla"].sum(0), 1))
        comprueba(f"{quien}, {n}: el tronco, derecho", np.abs(inclina(r)).max() < (10 if n == "corre" else 5), np.abs(inclina(r)).max())

    for lado, primero, signo in (("lado_izquierda", "L", 1), ("lado_derecha", "R", -1)):
        r, i = mueve(c, CASOS[lado])
        sale = {l: int(np.argmin(i["tobillos"][l][1])) for l in "LR"}
        comprueba(f"{quien}, {lado}: abre el pie de ese lado", sale[primero] < sale["R" if primero == "L" else "L"], sale)
        comprueba(f"{quien}, {lado}: va hacia ese lado", signo * i["raiz"][-1, 0] > 1.9 and abs(i["raiz"][-1, 1]) < 0.05, str(i["raiz"][-1]))
        pecho = np.degrees(np.arctan2(*(r["torso"][0] @ r["chest"][0])[:, :, 1][:, :2].T * [[-1], [1]]))
        comprueba(f"{quien}, {lado}: el cuerpo sigue al frente", np.ptp(i["h"]) < 0.5 and np.abs(pecho).max() < 3, np.abs(pecho).max())
        cadera = np.degrees(np.arctan2(r["hips"][0][:, 1, 0], r["hips"][0][:, 0, 0]))
        comprueba(f"{quien}, {lado}: la cadera gira un poco hacia allí", 6 < signo * cadera[np.argmax(np.abs(cadera))] < 16, f"{cadera.min():.1f}..{cadera.max():.1f}")

    # quien espera para echar a correr tiene los dos pies planos: con el talón ya levantado parecía agachado
    r, i = mueve(c, [("espera", {"seg": 2}), ("corre", {"metros": 8, "animo": "alegre"})])
    planta = max(float(np.degrees(np.arccos(np.clip(r["foot_ik." + l][0][5:50, 2, 2], -1, 1))).max()) for l in "LR")
    comprueba(f"{quien}: esperando antes de correr, los talones en el suelo", planta < 2, f"{planta:.0f}°")

    # la cabeza va por delante del cuerpo al girar
    r, i = mueve(c, [("espera", {"seg": 0.5}), ("gira", {"grados": 90}), ("espera", {"seg": 0.5})])
    cab = i["h"] + np.degrees(np.arctan2((r["neck"][0] @ r["head"][0])[:, 1, 0], (r["neck"][0] @ r["head"][0])[:, 0, 0]))
    antes = np.argmax(i["h"] > 45) - np.argmax(cab > 45)
    comprueba(f"{quien}: al girar, la cabeza va de 2 a 5 fotogramas por delante", 2 <= antes <= 5, antes)

    # los brazos: contrarios a las piernas, más al correr, menos de lado, y quieta la mano que lleva algo
    mece = lambda i, l: np.ptp(np.degrees(np.arctan2(-i["brazos"][l][0][:, 1], -i["brazos"][l][0][:, 2]))[20:70])
    anda = MV.cuerpo_entero(MV.plan([("camina", {"seg": 3})], c, en_marcha=True, sigue=True), c)[1]
    corre = MV.cuerpo_entero(MV.plan([("corre", {"seg": 3})], c, en_marcha=True, sigue=True), c)[1]
    deLado = MV.cuerpo_entero(MV.plan([("lado", {"hacia": "izquierda", "seg": 3})], c, en_marcha=True, sigue=True), c)[1]
    carga = MV.cuerpo_entero(MV.plan([("camina", {"seg": 3})], c, en_marcha=True, sigue=True), c, lleva=("R",))[1]
    pie = np.einsum("nji,nj->ni", MV._rot("z", anda["h"]), anda["tobillos"]["L"][0] - anda["raiz"])[:, 1]
    comprueba(f"{quien}: el brazo va contrario a su pierna", np.corrcoef(anda["brazos"]["L"][0][:, 1], pie)[0, 1] < -0.8)
    comprueba(f"{quien}: los brazos se mecen más al correr y menos de lado", mece(corre, "L") > 1.3 * mece(anda, "L") > 2.5 * mece(deLado, "L"), (mece(anda, "L"), mece(corre, "L"), mece(deLado, "L")))
    comprueba(f"{quien}: la mano que lleva algo no se mece, la otra sí", mece(carga, "R") < 0.2 * mece(carga, "L"), (mece(carga, "R"), mece(carga, "L")))
    comprueba(f"{quien}: los dedos no están congelados", np.ptp(anda["dedos"]["L"][:, 1]) > 0.15)

for texto, verbo in (("correr cansado", "corre"), ("caminar de lado izquierda", "lado_izquierda"), ("caminar hacia atrás", "retrocede"), ("cruza derecha", "cruza_derecha"), ("bailar", None)):
    comprueba(f"«{texto}» → {verbo}", MV.entiende(texto)[0] == verbo, MV.entiende(texto))

# cómo actúa: el mismo cuerpo, de muchas maneras, en capas que se suman a la locomoción sin tocar las piernas
comprueba("«correr asustada», «un poco nervioso y cansado»", MV.entiende("correr asustada") == ("corre", "miedo") and MV.actuacion("un poco nervioso y cansado") == {"nervioso": 0.35, "cansado": 0.7}, MV.actuacion("un poco nervioso y cansado"))
for quien, c in CUERPOS.items():
    va = {a: mueve(c, [("camina", {"seg": 4, "animo": a})]) for a in ("normal", "nervioso", "confiado", "miedo")}
    mira = {a: np.ptp(np.degrees(np.arctan2(r["head"][0][:, 1, 0], r["head"][0][:, 0, 0]))) for a, (r, _) in va.items()}
    comprueba(f"{quien}: nervioso mira a los lados; confiado, no", mira["nervioso"] > 3 * mira["confiado"], mira)
    v = {a: MV.vel_de("camina", a, c.k) for a in va}
    comprueba(f"{quien}: con miedo anda despacio y corre deprisa", v["miedo"] < 0.85 * v["normal"] and MV.vel_de("corre", "miedo", c.k) > 1.05 * MV.vel_de("corre", None, c.k))
    for a in MV.ANIMOS:
        r, i = mueve(c, [("camina", {"seg": 3, "animo": a}), ("corre", {"seg": 2, "animo": a})])
        d = np.linalg.norm(i["tobillos"]["L"][0][:, :2] - i["tobillos"]["R"][0][:, :2], axis=1).min()
        comprueba(f"{quien}, {a}: los pies no se atraviesan", d > 0.085, f"{100 * d:.0f} cm")
    Q = MV.plan([("camina", {"seg": 3, "animo": "confiado"}), ("camina", {"seg": 3, "animo": "muy nervioso"})], c)
    (R0, _), capas, info = MV.por_capas(Q, c)
    comprueba(f"{quien}: dos actuaciones seguidas, dos capas que se cruzan", set(capas) == {"confiado", "nervioso"} and all(w.min() < 0.02 and 0.98 < w.max() <= 1.001 for *_, w in capas.values()), {e: (w.min(), w.max()) for e, (*_, w) in capas.items()})
    total = MV.cuerpo_entero(Q, c)[0]
    comprueba(f"{quien}: las piernas de la base ya llevan su actuación", all(np.allclose(R0[h][q], total[h][q]) for h in ("foot_ik.L", "foot_ik.R") for q in (0, 1)))

print("\nTODO BIEN" if not fallos else f"\nFALLAN {len(fallos)}: {fallos}")
sys.exit(1 if fallos else 0)
