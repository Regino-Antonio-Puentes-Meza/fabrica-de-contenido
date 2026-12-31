"""    python panel/pruebas/prueba_agarres.py

Coger, llevar, llenar, dar y dejar cosas en el «3D realista» (motor/taller/estudio/agarres.py y manejo.py, sin Blender): cada cosa dice por
dónde se coge y los dedos se cierran hasta tocarla, con la mano de un adulto y con la de una niña; lo que no lo dice se mide de su malla; se
llega con la mano abierta, la cosa no se mueve hasta que está cogida ni salta al dejarla; lo que pesa inclina el cuerpo; se pasa a otra
persona, se lleva entre dos y se usa mientras se anda. Y el pico, el rastrillo, las manos y la excavadora, que abren la tierra a su manera."""
import json
import subprocess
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
sys.path.insert(0, str(AQUI))
from esqueletos import EST, cuerpo, talle  # noqa: E402
import agarres as AG  # noqa: E402
import faena as FA  # noqa: E402
import manejo as MJ  # noqa: E402
import movimiento as MV  # noqa: E402
import tipos as TP  # noqa: E402
import trabajos as TR  # noqa: E402
from variacion import ABAJO, ENTERO, es_falda  # noqa: E402

fallos = []
GENTE = {"hombre": ("alto", 1.80), "mujer": ("baja", 1.64), "niña": ("baja", 1.17), "padre": ("alto", 1.82), "mayor": ("baja", 1.55)}


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


def quien(n: str, sitio: tuple, giro: float = 0, hace=(), **k):
    t = talle(*GENTE[n])
    return MJ.persona(n, t, cuerpo(t), sitio, giro, hace, **k)


def cosa(que: str, *a, **k) -> dict:
    return {que: MJ.cosa(que, {**AG.COSAS[que], "nombre": que}, *a, **k)}


def bulto(que: str, *a, **k) -> dict:
    """Algo que no está en `COSAS` ni modelado: se sabe lo que mide, y de ahí sale cómo se coge."""
    x, y, z, _ = TP.mide(que)
    v = [(a_ * x / 2, b * y / 2, c * z) for a_ in (-1, 1) for b in (-1, 1) for c in (0, 1)]
    return {que: MJ.cosa(que, {**AG.calcula(np.array(v), "", que), "nombre": que}, *a, **k)}


# lo que hace cada uno con cada cosa: gente, cosas, alrededores y segundos
MAR = dict(alto=lambda x, y: -0.12 * max(0, y), honda=lambda x, y: float(np.clip(0.12 * y, 0, 2)), sitios=lambda n, p, hondo=None: (p[0], 1.6), nivel=lambda x, y: 0.0)
CASOS = {
    "una caja, y se deja": lambda: ([quien("hombre", (0, 2.2), 0, [{"coge": "caja"}, ("camina", {"a": (0.6, -1.6)}), {"deja": "caja"}])], cosa("caja", (0, 0.4, 0)), {}, 10),
    "un cubo por el asa": lambda: ([quien("mujer", (0, 1.6), 0, [{"coge": "cubo"}, ("camina", {"a": (0.0, -2.2)}), {"deja": "cubo"}])], cosa("cubo", (0.1, 0.4, 0), 25), {}, 11),
    "un saco al hombro": lambda: ([quien("hombre", (0, 1.8), 0, [{"coge": "saco"}, ("camina", {"a": (0.2, -2.6)}), {"deja": "saco"}])], cosa("saco", (0, 0.4, 0)), {}, 15),
    "un cofre entre dos": lambda: ([quien("hombre", (0.9, 1.9), 0, [{"coge": "cofre", "con": "padre", "a": (0, -2.4)}, {"deja": "cofre"}]), quien("padre", (-1.2, 1.6), 0, [])], cosa("cofre", (0, 0.4, 0)), {}, 11),
    "una niña llena un cubo en el mar y se lo da a su padre": lambda: ([quien("niña", (0, -1.2), 180, [{"coge": "cubo"}, {"llena": "cubo", "en": "mar"}, {"da": "cubo", "a": "padre"}]), quien("padre", (0.8, -2.2), 180, [])], cosa("cubo", (0.0, -0.4, 0), 0), MAR, 17),
    "una caja, de una persona a otra": lambda: ([quien("mujer", (0, 1.8), 0, [{"coge": "caja"}, {"da": "caja", "a": "hombre"}]), quien("hombre", (0.3, -1.6), 180, [])], cosa("caja", (0.0, 0.7, 0), 0), {}, 9),
    "una pala, y se la cambia de mano": lambda: ([quien("mujer", (0, 1.6), 0, [{"coge": "pala"}, ("camina", {"metros": 1.5}), {"cambia": "pala"}, {"deja": "pala"}])], cosa("pala", (0.0, 0.4, 0.0), 70), {}, 10),
    "una azada, cogida al revés, y se la cambia de mano": lambda: ([quien("hombre", (0, 1.6), 0, [{"coge": "azada"}, ("camina", {"metros": 1.2}), {"cambia": "azada"}, {"deja": "azada"}])], cosa("azada", (0.0, 0.4, 0.0), 240), {}, 10),
    "un pico que no se dice dónde está": lambda: ([quien("mujer", (0, 1.6), 0, [{"coge": "pico"}, ("camina", {"metros": 1.2}), {"deja": "pico"}])], cosa("pico", puesta=False), {}, 9),
    "beber de una botella y seguir andando": lambda: ([quien("mujer", (0, 1.4), 0, [{"coge": "botella"}, {"bebe": "botella"}, ("camina", {"metros": 1.5})])], cosa("botella", (0.0, 0.4, 0.75)), {}, 8),
    "un paraguas abierto mientras anda": lambda: ([quien("niña", (0, 1.6), 0, [("camina", {"metros": 2.5}), ("espera", {"seg": 1})])], cosa("paraguas", (0, 0, 0), quien="niña"), {}, 5),
    "un cofre que ya llevan, por un camino con curvas": lambda: ([quien("hombre", (0.9, 1.9), 0, [{"coge": "cofre", "con": "padre", "ya": True, "a": [[-0.2, 1.0], [-0.5, -0.4], [-0.3, -1.8], [0.4, -3.0]]}]), quien("padre", (-0.9, 1.9), 0, [])], cosa("cofre", puesta=False), {}, 5),
    "un sofá que nadie ha modelado, entre dos": lambda: ([quien("hombre", (0.5, 1.9), 0, [{"coge": "sofa", "con": "padre", "ya": True}, ("camina", {"metros": 3.0}), {"deja": "sofa"}]), quien("padre", (-0.5, 1.9), 0, [])], bulto("sofa", puesta=False), {}, 9),
    "una canoa, del suelo, entre dos": lambda: ([quien("mujer", (0.5, 3.0), 0, [{"coge": "canoa", "con": "hombre"}, ("camina", {"metros": 2.0})]), quien("hombre", (-0.5, -3.0), 180, [])], bulto("canoa", (0, 0, 0)), {}, 9),
    "una tabla de surf bajo el brazo": lambda: ([quien("hombre", (0, 1.6), 0, [("camina", {"metros": 3.0}), ("espera", {"seg": 1})])], bulto("tabla de surf", (0, 0, 0), quien="hombre"), {}, 5),
    "una tabla de surf, del suelo al brazo": lambda: ([quien("mujer", (0, 2.0), 0, [{"coge": "tabla de surf"}, ("camina", {"metros": 2.0}), {"deja": "tabla de surf"}])], bulto("tabla de surf", (0, 0, 0), 20), {}, 12),
    "una tabla de surf, clavada en la arena": lambda: ([quien("hombre", (0.3, 2.2), 0, [{"coge": "tabla de surf"}, ("camina", {"metros": 2.0}), {"deja": "tabla de surf"}])], bulto("tabla de surf", (0, 0, 0), 20), {"pisa": lambda x, y: "arena"}, 12),
    "un sofá, empujado por una sola": lambda: ([quien("mujer", (0.4, 2.6), 0, [{"coge": "sofa"}, ("camina", {"metros": 2.0}), {"deja": "sofa"}])], bulto("sofa", (0, 0, 0), 15), {}, 11),
    "una carretilla": lambda: ([quien("hombre", (0, 1.8), 0, [{"coge": "carretilla"}, ("camina", {"metros": 3}), {"deja": "carretilla"}])], cosa("carretilla", (0, 0.0, 0), 0), {}, 9),
}


def mide(D) -> list:
    """Lo que tiene que cumplir cualquiera que coja algo: [(qué, si va bien, lo medido)…]."""
    r, brazo, dobla, codo, antes, salta, bajo = [], 0.0, 0.0, 0.0, 0.0, 0.0, 9.0
    for g in D.gente.values():
        for l, m in getattr(g.S, "m", {}).items():
            c = m.cogida > 0.98
            brazo = max(brazo, float(m.largo[c].max(initial=0)))
            dobla = max(dobla, float(np.percentile(np.abs(m.dobla[c]), 98)) if c.any() else 0.0)
            codo = max(codo, float(np.linalg.norm(np.diff(m.codo, axis=0), axis=1).max()) / g.t.k)
    for c in D.cosas.values():
        cierra = min((m.cierra for g in D.gente.values() for l in "LR" for m in g.manos[l] if m.cosa is c), default=0)
        n = max(1, int(cierra * MJ.FPS))
        antes = max(antes, 1000 * float(np.abs(c.P[:n] - c.P[0]).max())) if cierra > 0 else antes
        salta = max(salta, 100 * float(np.linalg.norm(np.diff(c.P, 2, axis=0), axis=1).max()))
        bajo = min(bajo, float(min(p[2] - D.mundo.alto(p[0], p[1]) for p in c.P[::5])))
    roce = -999.0
    for g in D.gente.values():
        for c in {id(m.cosa): m.cosa for l in "LR" for m in g.manos[l] if MJ._bulto(m.cosa)}.values():
            s, (pierna, gordo) = g.S, MJ._piernas(g.S)
            en = s.raiz[:, None] + np.einsum("nij,nmj->nmi", s.Rh, pierna)
            roce = max(roce, 1000 * float((np.minimum(gordo, 0.085 * g.t.k) - MJ._a_cuanto(MJ._bulto(c), c.P, c.R, en)).max()))
    r.append(("ninguna pierna se mete en lo que coge, lleva o deja", roce < 30, f"{roce:.0f} mm"))
    pecho = 0.0                                                # al beber se echa hacia atrás, y la botella le cruzaba el pecho (30-12-2026)
    for c in D.cosas.values():
        for a in c.va:
            if a.tipo == "boca" and MJ._bulto(c):
                g, l, T = D.gente[a.quien], a.manos[0], np.arange(D.n) / MJ.FPS
                j = np.flatnonzero((T > a.t0) & (T < a.t1))
                pecho = max(pecho, 100 * float(MJ._en_el_pecho(g.S, c, l, MJ._suyo(g, l, c, a.t0), c.P, c.R, j).max()))
    r.append(("lo que se lleva a la boca no le cruza el pecho", pecho < 2.5, f"{pecho:.1f} cm"))
    tiron = max((1000 * float(np.linalg.norm(np.diff(g.S.x[:, :3], 2, axis=0), axis=1).max()) / g.t.k for g in D.gente.values()), default=0.0)
    r.append(("se agacha y se levanta sin tirones", tiron < 16, f"{tiron:.1f} mm"))
    r.append(("los brazos llegan, sin estirarse de más", brazo < 1.06, round(brazo, 3)))
    tripa = 0.0
    for g in D.gente.values():
        if any(g.manos.values()):
            L, gordo = MJ._piernas(g.S)
            tripa = max(tripa, 100 * float(MJ._en_la_tripa(g.t, g.S.q, L, gordo).max()) / g.t.k)
    r.append(("al agacharse, los muslos no se le meten en la tripa", tripa < 8, f"{tripa:.1f} cm"))      # algo se aprietan: ceden la tripa y el muslo
    pisa = 0.0                                                 # lo largo, ni bajo los pies ni entre ellos, al cogerlo y al dejarlo
    for c in D.cosas.values():
        for de, a in zip(c.va, c.va[1:]):
            if c.d.get("barra") and "sitio" in (de.tipo, a.tipo) and len({de.tipo, a.tipo}) == 2:
                g, i = D.gente[a.quien if a.tipo == "porte" else de.quien], min(D.n - 1, int((a.t0 - 0.05 if de.tipo == "sitio" else a.t1 + 0.05) * MJ.FPS))
                pisa = max(pisa, MJ._a_los_pies(g.t, c, g.S.Rh[i].T @ (c.P[i] - g.S.raiz[i]), g.S.Rh[i].T @ c.R[i]))
    r.append(("algo largo no se coge ni se deja con ello entre los pies", pisa < 1.1, round(pisa, 2)))
    encoge, tumba = 1.0, 0.0
    for g in D.gente.values():
        for l, m in getattr(g.S, "m", {}).items():
            recto = np.linalg.norm(m.W - g.S.q["hombro"][l], axis=1) / g.t.arm
            for x in g.manos[l]:                               # lo que está más abajo de lo que cuelga la mano de quien está de pie
                a, b = int(x.alcanza * MJ.FPS), int(x.toca * MJ.FPS)
                if a > 0 and b < D.n and g.S.q0["hombro"][l][b, 2] - m.W[b, 2] > 1.08 * g.t.arm:
                    encoge = min(encoge, float(recto[a:b + 1].min()))
    sube = lleva = 1.0
    for c in D.cosas.values():
        for de, a, b in zip([None, *c.va], c.va, [*c.va[1:], None]):
            if a.tipo == "porte" and len(a.manos) == 1 and a.modo in ("colgando", "lado", "costado"):      # al levantarlo y al dejarlo, mientras la mano va por debajo de donde cuelga. Del agua hay que sacarlo: ahí, al final, dobla algo el codo
                g, l = D.gente[a.quien], a.manos[0]
                m, T = g.S.m[l], np.arange(D.n) / MJ.FPS
                en = (m.cogida > 0.98) & (((T > a.t0) & (T < a.t1 + (1.0 if de.tipo == "sitio" else -0.15))) if de and de.tipo in ("sitio", "agua") else False) | ((T > b.t0 - 0.2) & (T < b.t1) & (m.cogida > 0.98) if b and b.tipo == "sitio" else False)
                en &= g.S.q0["hombro"][l][:, 2] - m.W[:, 2] > 1.08 * g.t.arm
                sube = min(sube, float((np.linalg.norm(m.W - g.S.q["hombro"][l], axis=1) / g.t.arm)[en].min(initial=1.0)))
                quieto = (T > (a.t1 + 0.6 if de else 0.2)) & (T < (b.t0 - 0.4 if b else D.n / MJ.FPS)) & (m.cogida > 0.98)
                if a.modo != "costado":
                    lleva = min(lleva, float((np.linalg.norm(m.W - g.S.q["hombro"][l], axis=1) / g.t.arm)[quieto].min(initial=1.0)))
            if a.tipo == "porte" and a.modo == "colgando":     # del agua sale tumbado, y se endereza al subir
                derecho = c.R[int((a.t1 if de and de.tipo == "agua" else a.t0) * MJ.FPS):int(b.t0 * MJ.FPS) if b else D.n, 2, 2]
                tumba = max(tumba, float(np.degrees(np.arccos(np.clip(derecho, -1, 1))).max(initial=0)))
    cara = 9.0                                                 # la cabeza, a lo que va bajo el brazo
    for c in D.cosas.values():
        for g in (D.gente[a.quien] for a in c.va if a.tipo == "porte" and a.modo == "costado"):
            s, h = g.S, np.array(c.d["tam"]) * c.e / 2
            p = np.einsum("nji,nj->ni", c.R, s.raiz + np.einsum("nij,nj->ni", s.Rh, s.q["cabeza"] + np.array([0, -0.03, 0.09]) * g.t.k) - c.P) - [0, 0, h[2]]
            cara = min(cara, float(np.linalg.norm(np.maximum(0, np.abs(p) - h), axis=1)[int(c.va[1].t0 * MJ.FPS) if c.va[1].t0 > 0 else 0:].min()) - 0.105 * g.t.k)
    r.append(("lo que se pone bajo el brazo no le pasa por la cara", cara > 0.07, f"{100 * cara:.0f} cm"))
    r.append(("a por lo que está bajo, el brazo va estirado y es el cuerpo el que lo acerca", encoge > 0.87, round(encoge, 2)))
    r.append(("y sigue estirado al levantarlo y al dejarlo: sube el cuerpo, no el codo", sube > 0.88, round(sube, 2)))
    r.append(("lo que cuelga de la mano se lleva con el brazo casi recto", lleva > 0.92, round(lleva, 2)))
    r.append(("lo que cuelga de un asa no se da la vuelta", tumba < 25, f"{tumba:.0f}°"))
    r.append(("la muñeca no se dobla más de lo natural", dobla < 78, round(dobla)))
    r.append(("ni el codo da latigazos", codo < 0.11, round(codo, 3)))
    r.append(("la cosa no se mueve antes de que la mano se cierre", antes < 3, f"{antes:.1f} mm"))
    r.append(("ni da saltos: arranca y frena poco a poco", salta < 4, f"{salta:.1f} cm"))
    r.append(("ni se mete en el suelo", bajo > -0.03, round(bajo, 3)))
    r.append(("y cabe en su tiempo, sin nada que avisar", not D.avisos and D.dura <= D.n / MJ.FPS + 0.2, (D.avisos, round(D.dura, 1))))
    return r


if "--caso" in sys.argv:                                     # cada uno tarda lo suyo: van en otros procesos, a la vez
    k, de = (int(x) for x in sys.argv[sys.argv.index("--caso") + 1].split("/"))
    for n in list(CASOS)[k::de]:
        G, C, M, seg = CASOS[n]()
        MJ.ya_lo_llevan(G, C, MJ.mundo(**M))
        D = MJ.prepara(G, C, MJ.mundo(**M), seg)
        otra = {}
        c = next(iter(D.cosas.values()))
        g = next(iter(D.gente.values()))
        if n == "un cubo por el asa":
            G2, C2, _, _ = CASOS[n]()
            next(iter(C2.values())).lleno = 1.0
            E = MJ.prepara(G2, C2, MJ.mundo(), seg)

            def lado(X):                                       # mientras anda con él: al cogerlo se inclina también con uno vacío
                s, va = next(iter(X.gente.values())).S, next(iter(X.cosas.values())).va
                i = slice(int(next(v for v in va if v.tipo == "porte").t1 * MJ.FPS) + 5, int(va[-1].t0 * MJ.FPS) - 8)
                return float((s.x[i, 4] - s.x0[i, 4]).mean())
            otra = {"lado": [lado(D), lado(E)]}
        if n.startswith("una niña llena"):
            otra = {"escala": c.e, "lleno": [float(c.lleno_[0]), float(c.lleno_[-1])], "sucesos": [x["que"] for x in D.sucesos], "acaba": [x.id for x in D.gente.values() if any(m.cosa is c and m.suelta > D.n / MJ.FPS for l in "LR" for m in x.manos[l])]}
            corren = [(x, l, m) for x in D.gente.values() for l in "LR" for m in x.manos[l] if m.cosa is c and getattr(m, "corre", None)]
            otra["corre"] = [[float(abs((c.R[i].T @ (x.S.raiz[i] + x.S.Rh[i] @ x.S.m[l].W[i] - c.P[i]) - m.corre[0].W) @ np.array(m.q["eje"], float))) for i in (int((m.corre[1] - 0.05) * MJ.FPS), -1)] for x, l, m in corren]      # a lo largo del asa, a cuánto del medio
            w = next(v for v in c.va if v.tipo == "agua"); pl = MJ.planos(D, D.n); i = max(k for k, p in enumerate(pl) if p["de"] <= w.t0 + 0.1); de = lambda p: float(((p["lado"] - w.hacia + 180) % 360 - 180) * (1 if w.manos[0] == "L" else -1)); otra["camara"] = [round(de(p)) if "lado" in p else None for p in pl[max(0, i - 1):i + 1]]; otra["cortes"] = [p["de"] for p in pl]
        if n.startswith("un cofre que ya llevan"):
            u, w = (x.S for x in D.gente.values())
            junto = np.linalg.norm((u.raiz - w.raiz)[:, :2], axis=1)
            otra = {"se separan": float(np.ptp(junto)), "se agachan": max(float((x.q0["cadera"]["L"] - x.q["cadera"]["L"])[:, 2].max()) for x in (u, w)), "asas": [round(q["p"][0], 2) for q in (next(iter(v.values())) for v in c.va[1].coge.values())]}
        if n.startswith("una tabla de surf, clavada"):
            largo = int(np.argmax(c.d["tam"]))
            otra = {"derecha": [abs(float(c.R[i, 2, largo])) for i in (0, D.n - 1)], "hundida": [float(c.P[i, 2] + min((c.R[i, 2] * (np.array(e) * c.d["tam"])).sum() for e in np.ndindex(2, 2, 2) for e in [(e[0] - 0.5, e[1] - 0.5, e[2])])) for i in (0, D.n - 1)], "tronco": float((g.S.x[:, 3] + g.S.x[:, 6]).max()), "suena": [x["que"] for x in D.sucesos]}
        if n == "un cofre entre dos":
            otra = {"entre": [q[2] for q in MJ.pasos(D)], "manos": [sum(len(x.manos[l]) > 0 for l in "LR") for x in D.gente.values()]}
        if n == "un saco al hombro":
            i = int(0.55 * D.n)
            otra = {"alto": float((c.P[i, 2] - g.S.raiz[i, 2]) / g.t.alto)}
        if n.startswith(("una pala", "una azada")):
            otra = {"manos": [bool(g.manos[l]) for l in "LR"]}
        print(json.dumps([n, [(q, bool(ok), str(x)) for q, ok, x in mide(D)], otra], ensure_ascii=False), flush=True)
    sys.exit(0)
aparte = [subprocess.Popen([sys.executable, "-B", __file__, "--caso", f"{k}/3"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8") for k in range(3)]

print("Cada cosa dice por dónde se coge")
raras = [n for n, d in AG.COSAS.items() if not (d["puntos"] and d["peso"] > 0 and len(d["tam"]) == 3 and d["lleva"] in AG.COMO_SE_LLEVA and all(q["tipo"] in AG.TIPOS for q in d["puntos"]))]
comprueba("todas con sus puntos, su peso, lo que miden y cómo se llevan", not raras, raras)
comprueba("están los agarres que hacen falta: puño, dos manos en un mango, pinza, asa, palma, a los lados, gatillo, volante y mano apoyada", {"puno", "dos_manos", "pinza", "gancho", "palma", "lados", "gatillo", "volante", "apoyada"} <= set(AG.TIPOS), list(AG.TIPOS))
comprueba("se encuentran por su nombre de todos los días", all(AG.busca(a) == b for a, b in (("balde", "cubo"), ("zapapico", "pico"), ("costal", "saco"), ("canasta", "cesta"), ("un ramo", "flor"))), [AG.busca(a) for a in ("balde", "zapapico", "costal", "canasta", "un ramo")])

for n in ("cubo", "cesta"):      # cuando dos cogen la misma asa, cada mano va a un lado
    d, q = AG.COSAS[n], AG.COSAS[n]["puntos"][0]
    a, z0, al, _, r = d["arco"]
    otro, lejos = AG.en_el_arco(d, q, 0.088), AG.en_el_arco(d, q, 5.0)
    comprueba(f"por un lado del asa ({n}): en el asa, más abajo que por el medio, y la mano la sigue", abs(otro["p"][0]) == 0.088 and z0 < otro["p"][2] < q["p"][2] and otro["eje"][2] < -0.05 and abs(np.linalg.norm(otro["eje"]) - 1) < 1e-6 and otro["radio"] == r and abs(lejos["p"][0]) <= 0.8 * a + 1e-9, (otro, lejos["p"]))
recta = AG.en_el_arco(AG.COSAS["maleta"], AG.COSAS["maleta"]["puntos"][0], 0.05)
comprueba("un asa recta, recta", np.allclose(recta["p"], (0.05, 0, AG.COSAS["maleta"]["puntos"][0]["p"][2])), recta["p"])

print("Los dedos se cierran hasta tocar, y no la atraviesan")
mete, sueltos, tiesos = [], [], []
for cual, alto in (("alto", 1.82), ("baja", 1.64), ("baja", 1.17)):
    t = talle(cual, alto)
    for n, c in AG.COSAS.items():
        e = AG.talla(c, alto)
        for q in c["puntos"]:
            l = q["mano"] or "R"
            a = AG.toca(t, l, c, q, e)
            hondo, tocan = min(a.values()), sum(v < 0.008 for v in a.values())
            hondo < -0.009 - c.get("blando", 0) and mete.append((n, q["tipo"], alto, round(1000 * hondo)))
            tocan < 2 and sueltos.append((n, q["tipo"], alto, {k: round(1000 * v) for k, v in a.items()}))
            g = AG.mano(t, l, c, q, e)
            max(abs(v) for d in g.nu.values() for v, _ in d) > 100 and tiesos.append((n, alto))
comprueba("ninguno se mete más de nueve milímetros, contando lo que cede un saco", not mete, mete[:6])
comprueba("y al menos dos la tocan, en cualquier mano", not sueltos, sueltos[:4])
comprueba("ningún nudillo se dobla más de lo que puede", not tiesos, tiesos[:6])
comprueba("a una niña se le da un cubo de su talla, y el camión no encoge", AG.talla(AG.COSAS["cubo"], 1.17) < 0.75 and AG.talla(AG.COSAS["cubo"], 1.80) == 1.0)

print("Lo que no lo dice, se mide de su malla")


def caja(x: float, y: float, z: float, en=(0, 0, 0), n: int = 9) -> np.ndarray:
    u = np.linspace(-0.5, 0.5, n)
    p = np.stack(np.meshgrid(u, u, u), -1).reshape(-1, 3)
    return p[np.abs(p).max(1) > 0.49] * [x, y, z] + np.array(en) + [0, 0, z / 2]


av = []
c = AG.de("aparato", {"categoria": "interior"}, caja(0.36, 0.30, 0.25), av)
comprueba("una caja: por los lados, con las dos manos, y se avisa", c["puntos"][0]["tipo"] == "lados" and len(c["puntos"]) == 2 and av and "aparato" in av[0], (c, av))
c = AG.calcula(caja(0.03, 0.03, 1.3), "herramienta")
comprueba("un palo: en el puño, por donde pesa", c["puntos"][0]["tipo"] == "puno" and abs(c["puntos"][0]["p"][2] - 0.65) < 0.15, c)
c = AG.calcula(np.concatenate([caja(0.30, 0.26, 0.24), caja(0.16, 0.018, 0.02, (0, 0, 0.30))]), "interior")
comprueba("algo con un asa arriba: colgando del asa", c["puntos"][0]["tipo"] == "gancho" and c["lleva"] == "colgando", c)
c = AG.calcula(caja(0.05, 0.004, 0.02), "interior")
comprueba("algo menudo: con las yemas", c["puntos"][0]["tipo"] == "pinza", c)
comprueba("un camión no se coge", AG.calcula(caja(2.4, 7.0, 3.0), "vehiculos") is None)

print("Se coge, se lleva y se suelta como es debido")
otras = {}
for p in aparte:
    sale, mal = p.communicate(timeout=280)
    comprueba("se calculan aparte", p.returncode == 0, mal[-700:])
    for x in sale.splitlines():
        n, dice, otra = json.loads(x)
        otras[n] = otra
        comprueba(n, all(ok for _, ok, _ in dice), [(q, v) for q, ok, v in dice if not ok])
a, b = otras["un cubo por el asa"]["lado"]
comprueba("andando, un cubo lleno inclina el cuerpo al otro lado, y uno vacío no", b > a + 0.8, (round(a, 1), round(b, 1)))
o = otras["una niña llena un cubo en el mar y se lo da a su padre"]
comprueba("el cubo de la niña es más pequeño, se llena en el agua y acaba en la mano de su padre", o["escala"] < 0.8 and o["lleno"][0] < 0.05 and o["lleno"][1] > 0.6 and o["acaba"] == ["padre"], o)
comprueba("y a él, que lo coge por donde queda sitio, la mano le corre por el asa hasta el medio", len(o["corre"]) == 1 and o["corre"][0][0] > 0.05 and o["corre"][0][1] < 0.02, o["corre"])
comprueba("y queda dicho lo que suena", len(set(o["sucesos"])) >= 4, o["sucesos"])
comprueba("se la mira desde el lado del cubo, ya cuando entra en el agua y mientras lo llena, en planos que dan tiempo a ver", all(x is not None and 40 < x < 100 for x in o["camara"]) and min(np.diff(o["cortes"])) >= 2.0, (o["camara"], o["cortes"]))
comprueba("el cofre lo llevan los dos, cada uno por su asa", "entre" in otras["un cofre entre dos"]["entre"] and min(otras["un cofre entre dos"]["manos"]) >= 1, otras["un cofre entre dos"])
o = otras["un cofre que ya llevan, por un camino con curvas"]
comprueba("cada uno coge el asa que tiene a su lado, y no los dos la misma", np.prod(o["asas"]) < 0, o)
comprueba("y por una curva siguen a la par y derechos, sin separarse ni ir agachados", o["se separan"] < 0.04 and o["se agachan"] < 0.10, o)
o = otras["una tabla de surf, clavada en la arena"]
comprueba("en la arena, una tabla de surf está clavada de pie: se coge sin agacharse, y se vuelve a clavar", min(o["derecha"]) > 0.98 and all(-0.18 < x < -0.08 for x in o["hundida"]) and o["tronco"] < 15 and "clava tabla de surf" in o["suena"], o)
x, y, z, _ = TP.mide("tabla de surf")
v = np.array([(a * x / 2 * (1 - abs(b) ** 2.2) ** 0.55, b * y / 2, c * z + 1.8 * z * max(0.0, -b - 0.35) ** 2) for b in np.linspace(-1, 1, 25) for a in (-1, 1) for c in (0, 1)])      # con la punta levantada, como son: la caja que la rodea es casi el doble de gruesa que su canto
d = {**AG.calcula(v, "", "tabla de surf"), "nombre": "tabla de surf"}
canto = AG._caja((0, 0, z / 2), (x / 2, y / 2, z / 2))
quedan = [float(q) * 1000 for cual, alto in (("baja", 1.60), ("alto", 1.85)) for l, p in zip("LR", d["puntos"]) for t in [talle(cual, alto)] for g in [AG.mano(t, l, d, p)] for n, q in AG._toca(t, l, g.W, g.A, g.nu, canto, 1).items() if n != "thumb"]
comprueba("los dedos se cierran contra el canto de la tabla, y no contra la caja que la rodea", d["tam"][2] > 1.5 * z and -4 < min(quedan) and max(quedan) < 4, [round(q, 1) for q in quedan])
comprueba("el saco va al hombro", otras["un saco al hombro"]["alto"] > 0.68, otras["un saco al hombro"])
comprueba("la pala pasa de una mano a la otra; y la azada, cogida del otro lado, también", otras["una pala, y se la cambia de mano"]["manos"] == otras["una azada, cogida al revés, y se la cambia de mano"]["manos"] == [True, True])

print("Lo que no puede uno solo")
for n, que, si in (("niña", "cofre", True), ("hombre", "cofre", False), ("mujer", "caja", False)):
    av = MJ.prepara([quien(n, (0, 1.9), 0, [{"coge": que}])], cosa(que, (0, 0.4, 0)), MJ.mundo(), 7).avisos
    comprueba(f"{que}, {n}: {'se avisa de que pesa demasiado' if si else 'lo levanta sin avisos'}", any("demasiado para llevarlo a solas" in a for a in av) is si, av)

for que, donde in (("sofa", "en el canto de arriba"), ("piano", "en el canto de arriba"), ("cofre", "en el canto de arriba")):      # lo que pesa y no rueda, a pulso
    B = bulto(que, (0, 0, 0), 15)
    D = MJ.prepara([quien("mujer", (0.4, 2.6), 0, [{"coge": que}, ("camina", {"metros": 2.0}), {"deja": que}])], B, MJ.mundo(), 11)
    s, c = next(iter(D.gente.values())).S, B[que]
    a = next(v for v in c.va if v.tipo == "porte")
    i, j = int((a.t1 + 0.4) * MJ.FPS), int((c.va[-1].t0 - 0.2) * MJ.FPS)
    tronco = float(np.median((s.x[:, 3] + s.x[:, 6])[i:j]))
    comprueba(f"{que}: lo empuja con las manos {donde}, sin echarse hacia atrás, y donde para se queda", c.d["puntos"][0]["palma"][2] < -0.9 and tronco > -2 and float(np.abs(c.P[j:] - c.P[j]).max()) < 0.12 and np.linalg.norm(c.P[-1] - c.P[0]) > 1.7, (c.d["puntos"][0], round(tronco), np.round(c.P[[0, j, -1]], 2).tolist()))

print("Quien anda sin que se diga a dónde")
for que, lleva in (("con una caja", "caja"), ("con un cubo", "cubo"), ("empujando una carretilla", "carretilla")):
    D = MJ.prepara([quien("hombre", (0, 3.0), 0, [("camina", {"metros": 4.5, "sigue": True})])], cosa(lleva, (0, 0, 0), quien="hombre"), MJ.mundo(), 9)
    r = next(iter(D.gente.values())).S.raiz[:, :2]
    va = np.linalg.norm(np.diff(r, axis=0), axis=1) * MJ.FPS
    comprueba(f"{que}: sigue andando hasta que acaba el plano, y aunque se le digan pocos metros", va[-15:].min() > 0.55 and va[:15].min() > 0.55 and np.linalg.norm(r[-1] - r[0]) > 6.5, (round(float(va[-15:].min()), 2), round(float(np.linalg.norm(r[-1] - r[0])), 1)))

print("Quien empieza el plano andando ya viene andando, y de cara adonde va")
def primero(giro, *hace):
    g = next(iter(MJ.prepara([quien("mujer", (0, 0), giro, list(hace))], {}, MJ.mundo(sitios=lambda n, p, hondo=None: np.array([[1.5, 0.0], [3.0, 0.4], [6.0, 0.4]])), 4).gente.values()))
    return float(np.linalg.norm(g.S.raiz[1, :2] - g.S.raiz[0, :2]) * 30), (float(g.S.info["h"][0]) + 180) % 360 - 180, float(np.linalg.norm(g.S.raiz[0, :2]))


for que, r in (("por un camino con nombre", primero(0, {"camina": "por la orilla"})), ("por un camino con puntos", primero(0, {"camina": [[2.0, 0.0], [5.0, 0.3]]}))):
    comprueba(f"{que}: en el primer fotograma ya va a su paso, hacia donde va y en su sitio", r[0] > 0.8 and abs(r[1] - 90) < 12 and r[2] < 0.06, [round(x, 2) for x in r])
M = MJ.mundo()
M.sitios = lambda n, p, hondo=None: np.array([[6.6, p[1]], [6.6, p[1] - max(1.2, M.tramo - abs(6.6 - p[0]))]])      # la otra acera de una avenida, como la da paisaje.en_la_calle
G = [quien(n, (-4.9, 0.6 * i), 0, [{"corre": "otra acera"}]) for i, n in enumerate(("mujer", "hombre"))]
D = MJ.prepara(G, {}, M, 8)
for g in D.gente.values():
    va = np.linalg.norm(np.diff(g.S.raiz[:, :2], axis=0), axis=1) * 30
    comprueba(f"{g.id}: cruza la calle corriendo y sigue por la otra acera, andando y hacia la cámara, hasta que acaba el plano", va[20:60].max() > 2.4 and 0.9 < va[-1] < 2.0 and g.S.raiz[-1, 0] > 5.2 and g.S.raiz[-1, 1] < g.S.raiz[0, 1] - 3, [round(float(x), 2) for x in (va[20:60].max(), va[-1], *g.S.raiz[-1, :2])])
r = primero(180, {"camina": "por la orilla"})
comprueba("si se ha dicho que mira a otro lado, primero se vuelve", r[0] < 0.4 and abs(abs(r[1]) - 180) < 30, [round(x, 2) for x in r])

print("Con las dos manos ocupadas")
for n, que, e, sale in (("niña", "pelota", 1.0, True), ("hombre", "pelota", 1.0, True), ("mujer", "caja", 0.6, True), ("mujer", "caja", 1.0, False)):
    C = cosa(que, (0.1, 0.4, 0), 20)
    c = C[que]
    c.e = e
    D = MJ.prepara([quien(n, (0, 1.6), 0, [{"coge": que}, {"saluda": 2.0}, ("camina", {"a": (0.0, -2.0)})])], C, MJ.mundo(), 10)
    g = D.gente[n]
    if not sale:
        comprueba("con una caja grande no se puede saludar, y se dice", any("las dos manos ocupadas" in a for a in D.avisos) and not g.a_su_hora, D.avisos)
        continue
    a, t = c.va[-1], g.t
    X = np.einsum("nji,nj->ni", g.S.Rh, c.P - g.S.raiz)[int(a.t0 * MJ.FPS):]      # por dónde va, vista desde quien la lleva
    en = np.interp(X[:, 2] + c.d["tam"][2] * e / 2, np.linspace(t.cadera["L"][2], t.cuello[2], 11), range(11))
    ra = c.d["tam"][0] * e / 2
    fuera = np.hypot(X[:, 0] / (np.interp(en, range(11), t.bulto["a"]) + ra), X[:, 1] / (np.interp(en, range(11), t.bulto["f"]) + ra))
    brazo = np.linalg.norm(g.S.m["L"].W - g.S.q["hombro"]["L"], axis=1)[int(a.t1 * MJ.FPS):] / t.arm
    malos = [(q, x) for q, ok, x in mide(D) if not ok]
    todo = MJ.capas(D, n, *MV.cuerpo_entero(g.Q, g.c, lleva=MJ.ocupadas(D, n)), {l: np.zeros(3) for l in "LR"})[1]
    alli = g.manos["L"][-1].corre[0].nu                        # cómo se cierran los dedos con la cosa ya en la cadera
    comprueba(f"{n}, con «{que}»: los dedos se cierran como pide el sitio nuevo", all(np.allclose(todo["nudillos"]["L"][d][-1], alli[d], atol=0.02) for d in alli), {d: (np.round(todo["nudillos"]["L"][d][-1], 1).tolist(), np.round(alli[d], 1).tolist()) for d in alli})
    comprueba(f"{n}, con «{que}»: se la pasa a la cadera, sin que le atraviese la tripa, y saluda con la otra", a.modo == "cadera" and a.manos == ["L"] and g.manos["R"][-1].suelta < g.a_su_hora[0][1] and fuera.min() > 0.90, (a.modo, round(float(fuera.min()), 2), g.a_su_hora))
    comprueba("    con el brazo algo doblado, y lo demás como siempre", 0.70 < brazo.min() and brazo.max() < 1.0 and not malos, (round(float(brazo.min()), 2), round(float(brazo.max()), 2), malos))

print("Con falda")
rodillas, brazos, dentro = {}, {}, {}
for falda in (False, True):
    g = quien("mujer", (0.0, 1.6), 0, [{"coge": "caja"}])
    g.t.con_falda = falda
    c = MJ.cosa("caja", {**AG.COSAS["caja"], "nombre": "caja"}, (0.1, 0.4, 0), 0)
    D = MJ.prepara([g], {"caja": c}, MJ.mundo(), 7)
    s, i = D.gente["mujer"].S, int((D.gente["mujer"].manos["L"][0].toca + 0.1) * 30)
    K = FA._rodillas(g.t, s.q, s.tob, s.rod)
    rodillas[falda], brazos[falda] = float(K["L"][i][0] - K["R"][i][0]), float(np.linalg.norm(s.m["L"].W[i] - s.q["hombro"]["L"][i]) / g.t.arm)
    L, gr = MJ._piernas(s)
    W = s.raiz[:, None] + np.einsum("nij,nmj->nmi", s.Rh, L)
    dentro[falda] = float((np.minimum(gr, 0.085 * g.t.k) - MJ._a_cuanto(MJ._bulto(c), c.P, c.R, W)).max())
comprueba("se agacha con las rodillas juntas, y el brazo igual de estirado", rodillas[True] < 0.32 < 0.45 < rodillas[False] and min(brazos.values()) > 0.93, (rodillas, brazos))
comprueba("y sin que la caja le dé en las piernas", max(dentro.values()) < 0.004, dentro)
con = {n: es_falda(x) for n, x in {"falda": "abajo|" + ABAJO["falda"][0], "pareo": "abajo|" + ABAJO["pareo"][0], "bañador con falda": "entero|" + ENTERO["banador_falda"][0], "vestido": "cosido|vestido|largo=0.5", "vaquero": "abajo|" + ABAJO["vaquero"][0], "bañador": "entero|" + ENTERO["banador_entero"][0], "camisa que nació con una falda": "arriba|" + ABAJO["falda"][0]}.items()}
comprueba("y se sabe qué prendas lo son", con == {"falda": True, "pareo": True, "bañador con falda": True, "vestido": True, "vaquero": False, "bañador": False, "camisa que nació con una falda": False}, con)

print("Con pico, con rastrillo, con las manos: cada uno abre la tierra a su manera")
for frase, cual, alto, seg in (("un hombre pica un hoyo en tierra seca", "alto", 1.80, 8), ("una mujer cava un surco con la azada", "baja", 1.64, 8), ("una mujer nivela la tierra con un rastrillo", "baja", 1.64, 8), ("una mujer hace un hoyo en la arena con las manos", "baja", 1.634, 8)):
    W = TR.lee(frase, None, 5, alto)
    D = FA.prepara(W, talle(cual, alto), seg)
    q = D.cuentas
    brazo = max(float((np.linalg.norm(S.manos[l].muneca - S.huesos["hombro"][l], axis=1) / D.t.arm).max()) for _, _, S in D.partes for l in "LR")
    hoyo = [x for x in D.claves if x[0].startswith("Hoyo")]
    comprueba(f"«{frase}»: llega sin estirarse, y el suelo se abre cuando toca", brazo < 1.12 and not [a for _, _, a, _ in hoyo if not any(a > toca for toca, _, _ in D.van)] and (hoyo or W["verbo"] in ("nivelar", "tapar")), (round(brazo, 3), W["verbo"], W["herramienta"], len(hoyo)))
    if q.get("litros_sacados") and W["verbo"] != "nivelar":
        comprueba("    y lo que sale del hoyo está en el montón, más suelto", abs(q["litros_del_monton"] / q["litros_sacados"] / D.M["esponja"] - 1) < 0.08, q)

print("Una mesa entre dos")
v = np.vstack([caja(1.5, 0.8, 0.04, (0, 0, 0.72)), *[caja(0.06, 0.06, 0.72, (a * 0.68, b * 0.33, 0)) for a in (-1, 1) for b in (-1, 1)]])
d = AG.de("mesa", None, v)
comprueba("se coge por el tablero, y no por media pata", all(abs(z - 0.74) < 0.02 for *_, z in d["puntas"][1:]), d.get("puntas"))
D = MJ.prepara([quien("mujer", (-1.4, 0), hace=[{"coge": "mesa", "con": "hombre"}, {"deja": "mesa"}]), quien("hombre", (0.4, 0))], {"mesa": MJ.cosa("mesa", d, puesta=False)}, MJ.mundo(), None)
a, b = (D.gente[k].S.raiz[-1] for k in ("mujer", "hombre"))
comprueba("cada uno en una punta y de lado a lado, que se vea a los dos", abs(a[0] - b[0]) > 1.6 and abs(a[1] - b[1]) < 0.3, (a, b))
comprueba("y la cámara no se queda con uno solo cuando la dejan", all(set(q["a"]) == {"mujer", "hombre"} for q in MJ.planos(D, D.n)), MJ.planos(D, D.n))
pl = MJ.con_todos([{"de": 0.0, "plano": "conjunto", "a": ["mujer", "hombre"]}], ["mujer", "hombre", "hija"], 5.5)
comprueba("a quien solo mira se le ve al final; si ya salen todos, no se añade nada", len(pl) == 2 and "hija" in pl[-1]["a"] and len(MJ.con_todos(pl, ["mujer", "hombre", "hija"], 9.0)) == 2, pl)

print("La excavadora")
src = (EST / "objetos.py").read_text(encoding="utf-8")      # objetos.py pide Blender: de él solo hacen falta las medidas de la máquina
i = src.index("EXCAVA = ")
sys.modules["objetos"] = types.ModuleType("objetos")
exec(src[i:src.index("\n", i)], sys.modules["objetos"].__dict__)
import cazo as CZ  # noqa: E402
D = CZ.prepara(TR.lee("una excavadora abre una zanja de tres metros en tierra seca", None, 5), 10)
S = D.partes[0][2]
error = np.linalg.norm(S.Q.J.T - np.stack([S.Q.y, S.Q.z], 1), axis=1)
comprueba("los dientes van por donde se les pide al cavar", float(error[S.Q.z < 0.5].max()) < 0.01, round(float(error[S.Q.z < 0.5].max()), 3))
comprueba("y en el aire, si la pluma no da más de sí, se quedan cerca y sin tirones", float(error.max()) < 0.30 and float(np.abs(np.diff(S.Q.J.T, 2, axis=0)).max()) < 0.03, (round(float(error.max()), 3), round(float(np.abs(np.diff(S.Q.J.T, 2, axis=0)).max()), 3)))
comprueba("lo que sale de la zanja está en el montón, más suelto", abs(D.cuentas["litros_del_monton"] / D.cuentas["litros_sacados"] / D.M["esponja"] - 1) < 0.08, D.cuentas)
comprueba("y se dice qué suena y cuándo", len({x["que"] for x in D.sucesos}) >= 3 and [x["s"] for x in D.sucesos] == sorted(x["s"] for x in D.sucesos), [(x["s"], x["que"]) for x in D.sucesos][:6])

print("\nTODO BIEN" if not fallos else f"\nFALLAN {len(fallos)}: " + "; ".join(fallos))
sys.exit(1 if fallos else 0)
