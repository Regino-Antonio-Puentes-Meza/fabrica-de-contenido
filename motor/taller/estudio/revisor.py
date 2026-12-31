"""El revisor: antes de que una escena llegue al render final, mira fotograma a fotograma que lo que se sostiene se sostiene de verdad, que nada atraviesa nada y que lo que descansa, descansa en algo.

    blender -b <escena.blend> --python motor/taller/estudio/revisor.py -- [--a revision.json]          (desde la fábrica: python herramientas/realista.py revisa <vídeo> [acto])

**No sabe de qué va la historia.** Mide mallas: la piel de la mano (no sus huesos), lo que hay en ella, los muebles, las cosas y los cuerpos. Vale igual para quien cava, para quien charla sentado a una mesa y para un objeto
que se acaba de inventar para ese vídeo. Lo que cambia de una escena a otra son sus datos; estas reglas, no. Tres miradas por fotograma, y cada una da sus fallos:

    revisar_contacto_objeto(C)     lo que alguien sostiene: que los dedos lo tocan (`objeto_flotante`), que no están dentro de él ni él dentro de la mano (`objeto_incrustado`) y que va con la mano, sin girar por su cuenta
                                   ni quedar cruzado o pegado al dorso (`orientacion_incoherente`)
    revisar_clipping(C)            manos, cuerpos, cosas y muebles que se atraviesan (`solapamiento`)
    revisar_apoyo_superficie(C)    lo que está encima de algo: ni en el aire (`apoyo_flotante`), ni hundido (`apoyo_hundido`), ni donde se caería (`apoyo_inestable`)

`C` es un fotograma ya leído (`Lector.cuadro`), o uno hecho a mano: panel/pruebas/prueba_revisor.py las prueba sin Blender. `revisa()` elige qué fotogramas mirar (cuando se coge y se suelta, cuando la cosa se mueve dentro de la mano, y
cada tanto), y con un solo fallo que se vea la escena queda **«requiere corrección»**: `herramientas/realista.py` no la pinta en final hasta que se corrija. El registro (`revision.json`) lleva por cada fallo su fotograma, su objeto y cuánto:

    {"estado": "requiere corrección", "fallas": {"objeto_flotante": [{"frame": 42, "objeto_id": "botella_01", "distancia_mano": 4.2, "personaje_id": "ana", "mano": "derecha", "arreglo": "…"}]}}      (centímetros y grados)

Lo que falla fuera de cuadro se apunta en `avisos` y no para nada: no se va a ver. Y lo que no es macizo (humo, un chorro, una luz) o flota a propósito se dice en la escena con `ob.no_revisa(cosa, "por qué")`, y ese porqué queda escrito en el registro."""
import json
import re
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from solidos import Forma, se_montan, tapa      # noqa: E402

VERSION = 1                # si cambian las reglas, lo revisado con las de antes se revisa otra vez
BIEN, MAL = "aprobada", "requiere corrección"
TELA = re.compile(r"s[aá]bana|fald[oó]n|mantel|tela|cortina|manta|toalla|pañuelo|cobija|trapo|colcha|visillo", re.I)      # una tela encima de otra: se tocan en todas partes
# en metros, para alguien de 1,70. La carne cede: por eso se permite que un dedo entre un poco en lo que aprieta, y más un cuerpo vestido contra un mueble
TOPES = dict(flota=0.008,          # lo que puede faltarle a la mano para tocar lo que sostiene
             incrusta=0.007,       # lo que un dedo puede hundirse en ello, o ello en la mano
             suelto=14.0,          # grados que puede girar por su cuenta dentro de la mano
             corre=0.020,          # y metros que puede correrse por ella
             cruza=52.0,           # grados entre lo largo de la cosa y los nudillos: con más, los dedos no la rodean
             muneca=100.0,         # lo que se dobla la muñeca, en grados: más no hay quien
             mano=0.010,           # una mano dentro de un mueble o de otra cosa
             al_coger=0.022,       # la mano que se está cerrando sobre lo que va a coger, o abriendo después de dejarlo: un roce de unos pocos fotogramas
             manos=0.012,          # una mano en la otra de la misma persona: juntas o entrelazadas, la carne cede
             tela=0.030,           # una mano, o lo que lleva, dentro de un cuerpo (la ropa y la carne se aplastan)
             propio=0.040,         # una mano en el cuerpo de su dueño: descansa en el regazo, en la cadera, en la tripa
             cuerpo=0.045,         # un cuerpo dentro de un mueble
             cosas=0.010,          # una cosa dentro de otra
             aire=0.008,           # lo que puede quedar en el aire algo que descansa
             hunde=0.008,          # lo que puede hundirse en una superficie dura
             tierra=0.045,         # y en el suelo de fuera, que no es liso
             borde=0.015)          # lo que puede salirse su centro de donde se apoya
from agarres import CLASE as CATEGORIA      # noqa: E402, los agarres, por cómo se cogen: es por lo que se aprende
TIPOS = ("objeto_flotante", "objeto_incrustado", "orientacion_incoherente", "solapamiento", "apoyo_flotante", "apoyo_hundido", "apoyo_inestable")
LADO = {"L": "izquierda", "R": "derecha"}
DEDOS = ("f_index", "f_middle", "f_ring", "f_pinky", "thumb")


def cm(x): return round(100 * float(x), 1)


def _une(v): v = np.asarray(v, float); return v / max(1e-9, float(np.linalg.norm(v)))


# ------------------------------------------------------------------------------------------------ lo que alguien sostiene

def atraviesa(forma, m):
    """Si algo fino (una hoja, una ficha) cruza un dedo de lado a lado: (cuánta carne asoma por la cara en que menos, en qué punto), o (0, None). Medir lo que se hunde no lo ve: dentro de un dedo nada está a más de 7 mm de su piel,
    y eso mismo se aplasta una yema. Lo que lo distingue es que haya dedo a los dos lados; y no cuenta el canto, que se clava un poco en la carne de los dedos que lo rodean."""
    k = getattr(m, "k", 1.0)
    if forma.lamina is None or not m.forma.vale: return 0.0, None
    X = forma.puntos(0.004, m.forma.caja(0.002)); u = forma.R @ forma.lamina
    if not len(X): return 0.0, None
    X = X[np.argsort(-(d := m.forma.lejos(X, 0.05)))][:int((d > 0.0028 * k).sum())]; en = lambda P: m.forma._confirma(m.forma.dentro(P)); pasa = lambda P, h: en(P + u * h) & en(P - u * h)
    if not len(X): return 0.0, None
    X = X[:240]; X = X[en(X)]; X = X[pasa(X, 0.0065 * k)] if len(X) else X
    if not len(X): return 0.0, None
    a = np.cross(u, [0.3, 0.9, 0.1]); a /= np.linalg.norm(a); b = np.cross(u, a); r = np.arange(-0.003, 0.0031, 0.0015); Y = (X[:12, None] + (r[:, None, None] * a + r[None, :, None] * b).reshape(1, -1, 3)).reshape(-1, 3); Y = Y[forma.lejos(Y, 0.05) < 0.0015]
    Y = Y[m.forma.lejos(Y, 0.05) > 0.0045 * k] if len(Y) else Y; Y = Y[en(Y)] if len(Y) else Y; Y = Y[pasa(Y, 0.0065 * k)] if len(Y) else Y
    if not len(Y): return 0.0, None
    x, p = 0.0075 * k, Y[0]
    for h in (0.0105, 0.0145, 0.0185):
        v = pasa(Y, h * k)
        if not v.any(): break
        x, p = h * k, Y[int(v.argmax())]
    return x, p


def mide_agarre(forma, m):
    """Cómo está una mano en una cosa: {"partes": {dedo o palma: a cuánto queda; en negativo, lo que se mete}, "hondo": lo más que se mete una en otra, "donde": en qué punto, "en": con qué parte}. En metros."""
    partes = {}; peor = (0.0, None, "")
    for n, P in m.partes.items():
        if not len(P): continue
        x, p, _ = forma.hondo(P); partes[n] = -x if x > 0 else forma.arrimo(P, 0.30); peor = max(peor, (x, p, n), key=lambda q: q[0])
    x, p, _ = m.forma.hondo(forma.puntos(0.004, m.forma.caja(0.002)))      # y la cosa dentro de la mano: una cartulina que cruza los dedos no los tiene dentro, los corta
    if x > 0.003: y, o = atraviesa(forma, m); x, p = (y, o) if y > x else (x, p)
    if x > peor[0]: n = min(partes, key=lambda n: float(np.linalg.norm(m.partes[n] - p, axis=1).min())); peor = (x, p, n); partes[n] = min(partes[n], -x)
    return {"partes": partes, "hondo": peor[0], "donde": peor[1], "en": peor[2]}


def falta(medidas):
    """Lo que le falta a lo que se sostiene para estar cogido, en metros. Una mano sola necesita tocarlo con dos partes (dos dedos, o un dedo y la palma): con una no se sostiene nada. Entre dos manos basta con que lo toque cada una."""
    return max(sorted(max(0.0, v) for v in m["partes"].values())[min(int(len(medidas) == 1), len(m["partes"]) - 1)] for m in medidas)


def revisar_contacto_objeto(C, T=TOPES):
    """Cada cosa que alguien sostiene en este fotograma, contra la piel de su mano."""
    r = []
    for s in C.sostenidos:
        k = s.manos[0].k; de = getattr(s, "asidero", None) or s.forma; me = [mide_agarre(de, m) for m in s.manos]; s.medido = me; q = dict(frame=C.frame, objeto_id=s.objeto_id, personaje_id=s.manos[0].quien, mano=" y ".join(LADO[m.lado] for m in s.manos), agarre=s.categoria); f = falta(me); i = max(range(len(me)), key=lambda i: me[i]["hondo"])
        if f > T["flota"] * k: r.append({"tipo": "objeto_flotante", **q, "distancia_mano": cm(f), "_en": s.manos[0].centro, "arreglo": f"los dedos no llegan a tocar «{s.objeto_id}»: les faltan {cm(f)} cm. Que la coja `lleva` o `hace`, que miden la cosa; y si ya la cogen, dile por dónde (`por`)"})
        elif me[i]["hondo"] > T["incrusta"] * k:
            a = {"thumb": "el pulgar", "palma": "la palma"}.get(me[i]["en"], "los dedos"); r.append({"tipo": "objeto_incrustado", **q, "mano": LADO[s.manos[i].lado], "hondo": cm(me[i]["hondo"]), "parte": me[i]["en"], "_en": me[i]["donde"], "arreglo": f"{a} y «{s.objeto_id}» se atraviesan {cm(me[i]['hondo'])} cm: dale a la mano el grosor de verdad (sin `grosor` lo mide sola) o cógela por otro sitio (`por`)"})
        if s.gira > T["suelto"] or s.corre > T["corre"] * k: r.append({"tipo": "orientacion_incoherente", **q, "giro_suelto": round(float(s.gira), 1), "se_corre": cm(s.corre), "_en": s.manos[0].centro, "arreglo": f"«{s.objeto_id}» se mueve por su cuenta dentro de la mano ({s.gira:.0f}°, {cm(s.corre)} cm), que se queda quieta: no le pongas claves propias mientras la lleva; inclínala con la muñeca (`lleva(…, inclina=…)`)"})
        elif s.eje is not None and s.categoria == "cilindrico" and len(s.manos) == 1:
            g = float(np.degrees(np.arccos(np.clip(abs(_une(s.eje) @ s.manos[0].Z), 0, 1))))
            if g > T["cruza"]: r.append({"tipo": "orientacion_incoherente", **q, "cruzado": round(g, 1), "_en": s.manos[0].centro, "arreglo": f"«{s.objeto_id}» va cruzado {g:.0f}° respecto a los nudillos: los dedos no lo rodean. Que la mano lo coja a lo ancho"})
        if getattr(s, "muneca", 0) > T["muneca"]: r.append({"tipo": "orientacion_incoherente", **q, "muneca": round(float(s.muneca), 1), "_en": s.manos[0].centro, "arreglo": f"para coger así «{s.objeto_id}» la muñeca se dobla {s.muneca:.0f}°: cógela por otro sitio (`por`), con el pulgar por la otra cara (`pulgar`) o inclinada (`inclina`)"})
        if len(s.manos) == 1 and f <= T["flota"] * k and s.categoria != "palma":      # pegado al dorso, sin nada por la palma
            m = s.manos[0]; P = de.puntos(0.008, (m.centro - 0.09 * k, m.centro + 0.09 * k)); d = (P - m.centro) @ m.N if len(P) else np.zeros(1)
            if len(P) and (d > 0).mean() < 0.12: r.append({"tipo": "orientacion_incoherente", **q, "por_el_dorso": True, "_en": m.centro, "arreglo": f"«{s.objeto_id}» queda por el dorso de la mano, no en la palma"})
    return r


# ------------------------------------------------------------------------------------------------ lo que se atraviesa

def revisar_clipping(C, T=TOPES):
    """Las manos, los cuerpos y las cosas de este fotograma, unos contra otros. Lo que una mano sostiene no cuenta aquí: eso lo mira el contacto."""
    r = []; lleva = {(m.quien, m.lado): {x for s in C.sostenidos if any(x is m for x in s.manos) for x in (s.objeto_id, getattr(s, "asa", None))} for m in C.manos}; en = {s.objeto_id: s for s in C.sostenidos}
    def pon(x, p, tope, quien, con, arreglo, **mas):
        if x > tope: r.append({"tipo": "solapamiento", "frame": C.frame, "objeto_id": con, **mas, "con": quien, "hondo": cm(x), "_en": p, "arreglo": arreglo.format(cm(x))})
    memo = getattr(C, "memo", {})
    def entre(a, b, paso):                                     # de dos cosas que no se mueven basta con mirarlo una vez
        if not (getattr(a, "fija", False) and getattr(b, "fija", False)): return se_montan(a.forma, b.forma, paso)
        q = ("montan", a.objeto_id, b.objeto_id)
        if q not in memo: memo[q] = se_montan(a.forma, b.forma, paso)
        return memo[q]
    for m in C.manos:                                          # las manos libres, y las que llevan algo contra todo lo demás
        q = f"la mano {LADO[m.lado]} de {m.quien}"
        for c in C.cosas:
            if c.objeto_id in lleva[m.quien, m.lado]: continue
            x, p = se_montan(m.forma, c.forma, 0.005); pon(x, p, T["al_coger" if c.objeto_id in getattr(C, "casi", {}).get((m.quien, m.lado), ()) else "mano"] * m.k, q, c.objeto_id, f"{q} se mete {{}} cm en «{c.objeto_id}»: apóyala encima, sepárala o mueve la cosa", personaje_id=m.quien, mano=LADO[m.lado])
        otra = next((x for x in C.manos if x.quien == m.quien and x.lado > m.lado), None)
        if otra is not None: x, p = se_montan(m.forma, otra.forma, 0.004); pon(x, p, T["manos"] * m.k, "la mano derecha", "la mano izquierda", f"las manos de {m.quien} se atraviesan {{}} cm: sepáralas, o ponlas de una de las maneras que ya están medidas (`manos`: juntas, entrelazadas, sueltas)", personaje_id=m.quien)
        for b in C.cuerpos:
            if b.quien == m.quien:                             # en el suyo, sin contar lo que está junto a la muñeca, que es brazo y manga
                P = np.concatenate([v for v in m.partes.values() if len(v)] or [np.zeros((0, 3))]); P = P[(P - m.centro) @ m.F > 0.0]; x, p, _ = b.forma.hondo(P) if len(P) else (0.0, None, None); pon(x, p, T["propio"] * m.k, q, b.quien, f"{q} se le mete {{}} cm en su propio cuerpo: cambia el gesto o la postura", personaje_id=m.quien, mano=LADO[m.lado]); continue
            x, p = se_montan(m.forma, b.forma, 0.006); pon(x, p, T["tela"] * m.k, q, b.quien, f"{q} se mete {{}} cm en {b.quien}: sepáralos o cambia el gesto", personaje_id=m.quien, mano=LADO[m.lado])
    for s in C.sostenidos:                                     # lo que se lleva, contra los muebles, las otras cosas y los cuerpos
        for c in C.cosas:
            if c.objeto_id != s.objeto_id and not (c.objeto_id in en and c.objeto_id < s.objeto_id): x, p = se_montan(s.forma, c.forma, 0.006); pon(x, p, T["cosas"], s.objeto_id, c.objeto_id, f"«{s.objeto_id}», que va en la mano, atraviesa «{c.objeto_id}» {{}} cm: sube la mano (`baja`) o apártala", personaje_id=s.manos[0].quien)
        for b in C.cuerpos: x, p = se_montan(s.forma, b.forma, 0.008); pon(x, p, T["tela"] * b.k, s.objeto_id, b.quien, f"«{s.objeto_id}» se mete {{}} cm en {b.quien}: sepárala del cuerpo (`delante`)", personaje_id=b.quien)
    for b in C.cuerpos:                                        # un cuerpo metido en un mueble
        for c in C.cosas:
            if not c.suelo and not c.objeto_id in en: x, p = se_montan(b.forma, c.forma, 0.012); pon(x, p, (T["cuerpo"] + (0.035 if c.asiento or getattr(c, "llano", False) else 0.0)) * b.k, b.quien, c.objeto_id, f"{b.quien} se mete {{}} cm en «{c.objeto_id}»: sepáralo de él", personaje_id=b.quien)
    su = [c for c in C.cosas if c.suelta and c.objeto_id not in en]
    for i, a in enumerate(su):                                 # y las cosas sueltas entre sí
        for b in su[i + 1:]:
            if _son_una(a, b) or TELA.search(a.objeto_id) and TELA.search(b.objeto_id) or not (_propia(a) or _propia(b)) and _encima_de(C, a) != _encima_de(C, b): continue
            x, p = entre(a, b, 0.005); pon(x, p, T["cosas"], a.objeto_id, b.objeto_id, f"«{a.objeto_id}» y «{b.objeto_id}» ocupan el mismo sitio ({{}} cm): separa una; y si son piezas de una misma cosa, cuélgalas juntas (`ob.junta`)")
    return r


def _propia(c): return bool(getattr(c, "propia", True))      # una cosa con la que se hace algo (de la librería, del JSON, que alguien coge o que se mueve), y no una pieza del decorado


def _son_una(a, b):
    """Si son dos piezas de una misma cosa que nadie ha dicho que lo sean: se llaman igual y algo más («Sábana» y «Sábana cabeza»), una rodea a la otra (la faja de un fajo de billetes) o la lleva dentro (los frascos de un botiquín, un cajón)."""
    n, m = (re.sub(r"\.\d+$", "", x.objeto_id) for x in (a, b))
    if n != m and (n.startswith(m + " ") or m.startswith(n + " ")): return True
    (a0, a1), (b0, b1) = a.forma.caja(), b.forma.caja(); t = np.minimum(a1 - a0, b1 - b0); e = 0.12 * t + 0.002
    return bool((np.abs((a0 + a1) - (b0 + b1)) / 2 < 0.30 * t + 0.002).all() or (a0 > b0 - e).all() and (a1 < b1 + e).all() or (b0 > a0 - e).all() and (b1 < a1 + e).all())


# ------------------------------------------------------------------------------------------------ lo que descansa en algo

def _por_debajo(forma, n=9):
    """Los puntos de su cara de abajo, repartidos por lo que ocupa: de cada casilla, el más bajo."""
    P = forma.puntos(max(0.004, float(max(forma.tam)) / 60)); lo, hi = P.min(0), P.max(0); c = np.minimum(((P[:, :2] - lo[:2]) / np.maximum(1e-6, hi[:2] - lo[:2]) * n).astype(int), n - 1) @ [1, n]; o = np.lexsort((P[:, 2], c)); return P[o[np.unique(c[o], return_index=True)[1]]], P


def _cae(P, c):
    """Si, apoyado en esos puntos (N, 2), se sostiene un peso que cae en `c`: lo que se sale de ellos, en metros (0, está dentro)."""
    if len(P) < 3 or np.linalg.matrix_rank(P - P.mean(0), tol=1e-4) < 2:
        if len(P) < 2: return float(np.linalg.norm(P[0] - c)) if len(P) else 9.0
        i = int(np.linalg.norm(P - P[0], axis=1).argmax()); u = P[i] - P[0]; return float(np.linalg.norm(P[0] + np.clip((c - P[0]) @ u / max(1e-12, u @ u), 0, 1) * u - c))
    a = np.linspace(0, 2 * np.pi, 48, endpoint=False); D = np.stack([np.cos(a), np.sin(a)], 1); return max(0.0, float((D @ c - (P @ D.T).max(0)).max()))


def _debajo(C, c):
    """Lo que tiene debajo una cosa: (a cuánto le queda cada punto de su cara de abajo, en negativo lo hundido; de qué es; esos puntos; todos los suyos)."""
    abajo, todos = _por_debajo(c.forma); lo, hi = c.forma.caja(); alto = float(hi[2] - lo[2]); g = np.full(len(abajo), 9.0); de = [None] * len(abajo); sube = min(alto, 0.6) * 0.98      # se mira desde lo alto de ella: así se ve también lo que la corta por la mitad
    for o in C.cosas:
        if o is c: continue
        a, b = o.forma.caja()
        if (a[:2] > hi[:2]).any() or (b[:2] < lo[:2]).any() or a[2] > lo[2] - 0.001: continue
        y = np.array([9.0 if (x := o.forma.rayo(p + [0, 0, sube], (0, 0, -1), 30.0)) is None else x - sube for p in abajo]); hondo = y < -T_ROZA
        if hondo.any() and (hondo.mean() < 0.6 or _son_una(c, o) or o.forma.hondo([abajo[int(y.argmin())] + [0, 0, sube]])[0] > 0): y[hondo] = 9.0      # una superficie es más grande que lo que descansa en ella; y un cajón está dentro de su mueble, no hundido en él
        m = y < g; g[m] = y[m]; de = [o if z else d for z, d in zip(m, de)]
    return g, de, abajo, todos


T_ROZA = 0.004


def _apoyo(C, c):
    if not getattr(c, "fija", False): return _debajo(C, c)
    memo = getattr(C, "memo", {}); q = ("debajo", c.objeto_id)
    if q not in memo: memo[q] = _debajo(C, c)
    return memo[q]


def _encima_de(C, c):
    """En qué mueble descansa (su nombre), si descansa en uno. En el suelo no cuenta: ahí las piezas del decorado se montan unas en otras a propósito."""
    g, de, *_ = _apoyo(C, c); i = int(g.argmin()); return de[i].objeto_id if de[i] is not None and not de[i].suelo and g[i] < 0.02 else c.objeto_id


def revisar_apoyo_superficie(C, T=TOPES):
    """Cada cosa suelta y quieta de este fotograma, contra lo que tiene debajo; y las manos que descansan en una mesa. Lo que cuelga o se apoya en algo por un lado (un cuadro, una escoba contra la pared) vale: toca algo."""
    r = []; en = {s.objeto_id for s in C.sostenidos}; memo = getattr(C, "memo", {})
    for m in C.manos:                                          # la que descansa toca la mesa, o la otra mano, que es la que está en ella
        if (m.quien, m.lado) not in getattr(C, "apoyan", ()): continue
        P = np.concatenate([p for p in m.partes.values() if len(p)]); d = min([(c.forma.arrimo(P[::3], 0.30), c.objeto_id) for c in C.cosas if c.objeto_id not in en] + [(x.forma.arrimo(P[::3], 0.30), "la otra mano") for x in C.manos if x.quien == m.quien and x is not m], default=(0.30, None))
        if d[0] > T["aire"] * m.k: r.append({"tipo": "apoyo_flotante", "frame": C.frame, "objeto_id": f"mano {LADO[m.lado]}", "personaje_id": m.quien, "superficie": d[1], "distancia_superficie": cm(d[0]), "_en": m.centro, "arreglo": f"la mano {LADO[m.lado]} de {m.quien} descansa en el aire, a {cm(d[0])} cm de «{d[1]}»: dile la mesa (`mesa`, `en`) o cambia el gesto"})
    for c in C.cosas:
        if not c.suelta or not c.quieta or c.objeto_id in en: continue
        g, de, abajo, todos = _apoyo(C, c); lo, hi = c.forma.caja(); alto = float(hi[2] - lo[2]); q = dict(frame=C.frame, objeto_id=c.objeto_id)
        i = int(g.argmin()); o = de[i]; blando = bool(o is not None and o.suelo)
        if o is not None and -g[i] > (T["tierra"] if blando else T["hunde"]): r.append({"tipo": "apoyo_hundido", **q, "superficie": o.objeto_id, "hundido": cm(-g[i]), "_en": abajo[i], "arreglo": f"«{c.objeto_id}» está hundido {cm(-g[i])} cm en «{o.objeto_id}»: súbelo eso (z + {-g[i]:.3f})"}); continue
        def tocan():
            f = [x for x in C.cosas if x is not c and getattr(x, "fija", False) and getattr(c, "fija", False)]; k = ("toca", c.objeto_id)
            if k not in memo: memo[k] = [x.objeto_id for x in f if _se_tocan(todos, x.forma, 0.006)]
            return [x for x in f if x.objeto_id in memo[k]] + [x for x in C.cosas if x is not c and x not in f and _se_tocan(todos, x.forma, 0.006)] + [b for b in C.cuerpos if _se_tocan(todos, b.forma, 0.02)] + [m for m in C.manos if _se_tocan(todos, m.forma, 0.01)]
        toca = tocan()
        if g[i] > (T["tierra"] if blando else T["aire"]):
            if not toca: r.append({"tipo": "apoyo_flotante", **q, "superficie": o.objeto_id if o is not None else None, "distancia_superficie": cm(g[i]) if o is not None else None, "_en": abajo[i], "arreglo": f"«{c.objeto_id}» está en el aire" + (f", a {cm(g[i])} cm de «{o.objeto_id}»: bájalo eso (z - {g[i]:.3f})" if o is not None else " y no tiene nada debajo") + ". Si flota a propósito: ob.no_revisa(cosa, \"por qué\")"})
            continue
        if any(x is not o for x in toca): continue             # además lo sujeta algo
        if o is None: continue
        sale = _cae(abajo[g < g[i] + max(0.006, 0.03 * alto)][:, :2], todos[:, :2].mean(0))
        if sale > T["borde"] + 0.10 * float(max(hi[:2] - lo[:2])): r.append({"tipo": "apoyo_inestable", **q, "superficie": o.objeto_id, "fuera": cm(sale), "_en": abajo[i], "arreglo": f"«{c.objeto_id}» se caería de «{o.objeto_id}»: su peso queda {cm(sale)} cm fuera de donde se apoya. Llévalo hacia dentro o ponlo derecho"})
    return r


def _se_tocan(P, forma, a):
    lo, hi = forma.caja(a); Q = P[((P >= lo) & (P <= hi)).all(1)]; Q = Q[np.linspace(0, len(Q) - 1, min(len(Q), 400)).astype(int)] if len(Q) else Q; return bool(len(Q)) and forma.arrimo(Q, 1.0) < a


REGLAS = (revisar_contacto_objeto, revisar_clipping, revisar_apoyo_superficie)      # siempre las mismas y todas: lo que cambia de una escena a otra son sus datos


def revisa_cuadro(C, T=TOPES): return [x for regla in REGLAS for x in regla(C, T)]


# ------------------------------------------------------------------------------------------------ el registro

class SinEscena(RuntimeError):
    """No hay nada que revisar: el fichero no se ha abierto, o no es una escena montada. No es una aprobación."""


PEOR = ("distancia_mano", "hondo", "giro_suelto", "cruzado", "muneca", "distancia_superficie", "hundido", "fuera")


def junta(fallos, ve=lambda f: True):
    """De los fallos de todos los fotogramas, uno por cosa y por clase: el peor, con desde y hasta cuándo pasa. {tipo: [fallo…]}, y aparte los que no se ven en cámara."""
    de = {}
    for f in fallos: de.setdefault((f["tipo"], f["objeto_id"], f.get("con"), f.get("personaje_id"), f.get("mano")), []).append(f)
    si, no = {}, {}
    for (t, *_), l in de.items():
        visto = [f for f in l if ve(f)]; m = lambda f: max((float(f.get(k) or 0) for k in PEOR), default=0.0); p = max(visto or l, key=m); fr = sorted(f["frame"] for f in l); x = {k: v for k, v in p.items() if k != "tipo" and not k.startswith("_")}
        if len(set(fr)) > 1: x["desde"], x["hasta"] = fr[0], fr[-1]
        (si if visto else no).setdefault(t, []).append(x)
    o = lambda d: {t: sorted(d[t], key=lambda x: x["frame"]) for t in TIPOS if t in d}; return o(si), o(no)


def informe(fallos, ve=lambda f: True, **mas):
    si, no = junta(fallos, ve); return {"version": VERSION, "estado": MAL if si else BIEN, "unidades": "centímetros y grados", "fallas": si, "avisos": no, **mas}


def frases(rev, avisos=False):
    """El registro, en una línea por fallo, para leerlo."""
    r = []
    for t, l in (rev.get("fallas") or {}).items(): r += [f"{t} · fotograma {x['frame']}" + (f" (del {x['desde']} al {x['hasta']})" if "desde" in x else "") + f": {x['arreglo']}" for x in l]
    if avisos: r += [f"(fuera de cuadro) {t} · fotograma {x['frame']}: «{x['objeto_id']}»" + (f" con {x['con']}" if x.get("con") else "") for t, l in (rev.get("avisos") or {}).items() for x in l]
    return r


# ------------------------------------------------------------------------------------------------ de una escena de Blender a sus fotogramas

GUIAS = re.compile(r"^(Agarre_|Guia_)")
NO_SON = re.compile(r"^(Humo|Gota|Salpic|Espuma|Bruma|Lluvia|Niebla|Nube|Copo|Vaho|Rayo|Estela)", re.I)      # lo que no es macizo y pone el propio taller
CADA = 10                  # se mira al menos un fotograma de cada tantos, además de los que importan
MIRA = 48                  # y no más de estos por escena, repartidos


class Lector:
    """La escena abierta en Blender, leída para las reglas: quién sostiene qué y cuándo, qué cosas hay y dónde está todo en cada fotograma. No cambia nada: solo esconde y enseña mientras mide, y lo deja como estaba."""
    def __init__(s, esc=None):
        import bpy
        s.bpy = bpy; s.esc = esc or bpy.context.scene; s.N = s.esc.frame_end; O = bpy.data.objects; s.gente = {k: O[n] for k, n in json.loads(s.esc.get("personajes", "{}")).items() if n in O}; s.rigs = {o: k for k, o in s.gente.items()}; s.era = {o.name: o.hide_viewport for o in O}; s.f0 = s.esc.frame_current
        s.no = {o.name: str(o.get("no_revisa") or "aún no está modelado: es su bulto rayado") for o in O if o.get("no_revisa") or o.get("pendiente")}; s.formas, s.pieles, s.memo = {}, {}, {}; s._guias(); s._unidades(); s._sostiene()

    def cierra(s):
        for n, v in s.era.items():
            o = s.bpy.data.objects.get(n)
            if o and o.hide_viewport != v: o.hide_viewport = v
        s.esc.frame_set(s.f0)

    # ---- quién lleva qué
    def _guias(s):
        """De cada Empty de agarre, de qué persona y de qué mano es: lo dice la restricción de esa mano."""
        s.guia = {}
        for k, g in s.gente.items():
            for l in "LR":
                h = g.pose.bones.get("hand_ik." + l)
                for c in h.constraints if h else ():
                    if c.name.startswith("Agarre") and getattr(c, "target", None): t = c.target; s.guia[t.name] = (k, l); t.parent and s.guia.__setitem__(t.parent.name, (k, l))

    def _mano_de(s, o):
        """(persona, lado, la restricción) de lo que cuelga de una mano; None si no cuelga de ninguna."""
        while o:
            for c in o.constraints:
                t = getattr(c, "target", None)
                if t in s.rigs and "hand" in getattr(c, "subtarget", ""): return s.rigs[t], c.subtarget[-1], (o, c.name)
                if t and t.name in s.guia and c.type in ("CHILD_OF", "COPY_TRANSFORMS", "COPY_LOCATION"): return (*s.guia[t.name], (o, c.name))
            p = o.parent
            if p in s.rigs: return (s.rigs[p], o.parent_bone[-1], None) if o.parent_type == "BONE" and "hand" in o.parent_bone else None
            if p and p.name in s.guia: return (*s.guia[p.name], None)
            o = p
        return None

    def _raiz(s, o):
        """La cosa entera de la que es parte: el frasco, y no su etiqueta. Un Empty que solo ordena (el de un plató entero) no hace de todo una sola cosa."""
        while o.parent and o.parent not in s.rigs and o.parent.name not in s.guia and not GUIAS.match(o.parent.name):
            p = o.parent
            if p.type == "EMPTY" and p.instance_type != "COLLECTION" and len(p.children) > 12 and not (p.animation_data or p.constraints or s._mano_de(p)): break
            o = p
        return o

    def _unidades(s):
        """Las cosas de la escena: {su raíz: sus piezas}. Fuera, la gente, las cámaras, las luces y lo que no es macizo."""
        suyo = lambda o: any(p in s.rigs or p and p.type == "ARMATURE" for p in (o.parent, o.parent and o.parent.parent)) or any(p and p.name.startswith("Cabeza_ancla") for p in (o, o.parent, o.parent and o.parent.parent)); r = {}      # la cara de alguien (ojos, dientes, pestañas) cuelga de su ancla, y no es una cosa
        for o in s.esc.objects:
            if o.library or not (o.type in ("MESH", "CURVE", "FONT", "SURFACE") or o.type == "EMPTY" and o.instance_type == "COLLECTION" and o.instance_collection) or suyo(o) or GUIAS.match(o.name): continue
            z = s._raiz(o); r.setdefault(z.name, []).append(o)
        s.cosas = {}
        for n, l in r.items():
            z = s.bpy.data.objects[n]
            if n in s.no or NO_SON.match(n) or all(o.name in s.no or o.hide_render and not s._con_claves(o, "hide_render") for o in l): continue
            if s._crece(z) or all(m and s._es_aire(m) for o in l for m in ([q.material for q in o.material_slots] or [None])): continue
            s.cosas[n] = l

    def _con_claves(s, o, ruta):
        a = o.animation_data; a = a and a.action
        return bool(a and any(c.data_path == ruta and np.ptp([k.co[1] for k in c.keyframe_points] or [0]) > 0.02 for y in a.layers for t in y.strips for b in t.channelbags for c in b.fcurves))

    def _crece(s, o): return s._con_claves(o, "scale")      # aparece creciendo o se deshace: un chorro, un charco, una voluta; no una cosa que alguien coja

    @staticmethod
    def _es_aire(m):
        """Un material que no es de nada macizo: un volumen, o casi transparente del todo."""
        if not m.use_nodes: return False
        b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if b is None: return any(n.type in ("VOLUME_PRINCIPLED", "VOLUME_SCATTER") for n in m.node_tree.nodes)
        a = b.inputs.get("Alpha"); return bool(a and not a.is_linked and a.default_value < 0.45)

    def _sostiene(s):
        """[{persona, lado, objeto, categoria…}]: lo que la escena dice que alguien sostiene. Lo que coge `manejo.py` y las herramientas de quien trabaja traen sus horas; lo demás se ve en de dónde cuelga cada cosa."""
        s.apoyan = json.loads(s.esc.get("apoyan", "[]") or "[]"); s.coge = []; J = lambda n: json.loads(s.esc.get(n, "{}") or "{}"); cosas = J("cosas"); dicho = json.loads(s.esc.get("sostiene", "[]") or "[]"); fps = 30.0
        for k, d in J("manejo").items():
            for l, hs in d["manos"].items():
                for h in hs:
                    o = (cosas.get(h["cosa"]) or {}).get("objeto"); a, b = max(1, int(h["cierra"] * fps) + 4), min(s.N, int(min(h["suelta"], 1e5) * fps) - 3)
                    if k in s.gente and o in s.cosas and a < b: s.coge.append(SimpleNamespace(quien=k, lado=l, objeto=o, desde=a, hasta=b, categoria=h.get("clase") or CATEGORIA.get(h["tipo"], "cilindrico"), con=None, tipo=h["tipo"], ficha=h, asa=next((x for x in [o + " · asa"] if h["tipo"] == "gancho" and x in s.cosas), None)))      # un asa que gira es una pieza aparte: es ella la que está en la mano, y no el cubo
        for k, d in J("trabajos").items():
            o = d.get("herramienta")
            if k in s.gente and o in s.cosas and d.get("largo"): [s.coge.append(SimpleNamespace(quien=k, lado=l, objeto=o, desde=min(v), hasta=max(v), categoria="cilindrico", con=None, tipo="herramienta", solo=set(v))) for l, v in (d.get("cogida") or {}).items() if v]
        for d in dicho:                                        # lo de `lleva` (agarrado.py)
            if d["personaje"] in s.gente and d["objeto"] in s.cosas: s.coge.append(SimpleNamespace(quien=d["personaje"], lado=d["lado"], objeto=d["objeto"], desde=1, hasta=max(1, min(s.N, int(d.get("hasta") or s.N))), categoria=d.get("categoria"), con=None, tipo=d.get("tipo") or "puno", muneca=float(d.get("muneca") or 0)))
        ya = {(c.quien, c.lado, c.objeto) for c in s.coge}
        for n in s.cosas:
            q = s._mano_de(s.bpy.data.objects[n])
            if q and (*q[:2], n) not in ya: s.coge.append(SimpleNamespace(quien=q[0], lado=q[1], objeto=n, desde=1, hasta=s.N, categoria=None, con=q[2], tipo="colgado"))

    # ---- la primera pasada: solo matrices, en todos los fotogramas
    def recorre(s):
        O = s.bpy.data.objects; C = s.bpy.context; mueve = {n for n in s.cosas if s._se_mueve(O[n])} | {c.objeto for c in s.coge}; rigs = set(s.gente.values())
        for o in O:
            v = not (o in rigs or o.type == "CAMERA" or o.name in mueve)
            if o.hide_viewport != v: o.hide_viewport = v
        N = s.N; s.Mo = {n: np.empty((N, 4, 4)) for n in mueve}; s.Mm = {(k, l): np.empty((N, 4, 4)) for k in s.gente for l in "LR"}; s.va = [np.ones(N, bool) for _ in s.coge]; s.cam = np.empty((N, 4, 4)); s.K = np.empty(N); s.oculta = {n: np.zeros(N, bool) for n in mueve}; r = s.esc.render; cortes = sorted((m.frame, m.camera) for m in s.esc.timeline_markers if m.camera) or [(1, s.esc.camera)]
        for f in range(1, N + 1):
            s.esc.frame_set(f); dg = C.evaluated_depsgraph_get()
            for n in mueve: e = O[n].evaluated_get(dg); s.Mo[n][f - 1] = np.array(e.matrix_world); s.oculta[n][f - 1] = O[n].hide_render
            for k, g in s.gente.items():
                e = g.evaluated_get(dg)
                for l in "LR": s.Mm[k, l][f - 1] = np.array(e.matrix_world @ e.pose.bones["DEF-hand." + l].matrix)
            for i, c in enumerate(s.coge):
                if c.tipo == "colgado" or c.con:
                    if c.con: o, r_ = c.con; x = o.evaluated_get(dg).constraints.get(r_); ok = x is not None and x.influence > 0.98
                    else: e = s.gente[c.quien].evaluated_get(dg); z = "" if c.lado == "R" else "_izq"; ok = float(e.get("alcance" + z, 1.0)) > 0.98 and float(e.get("agarre" + z, 1.0)) > 0.98
                    s.va[i][f - 1] = ok
            cam = next((c for g, c in reversed(cortes) if g <= f), cortes[0][1])
            if cam: s.cam[f - 1] = np.array(cam.evaluated_get(dg).matrix_world); s.K[f - 1] = cam.data.lens / 36 * max(r.resolution_x, r.resolution_y)
        T = np.arange(1, N + 1); s.hay_camara = bool(cortes[0][1]); s.tam = (r.resolution_x, r.resolution_y)
        for i, c in enumerate(s.coge): s.va[i] &= (T >= c.desde) & (T <= c.hasta) & ~s.oculta[c.objeto]; s.va[i] &= np.isin(T, list(c.solo)) if getattr(c, "solo", None) else True
        for i, c in enumerate(s.coge): c.gira, c.corre = s._suelta(c, s.va[i])

    @staticmethod
    def _se_mueve(o):
        while o:
            a = o.animation_data
            if o.constraints or a and (a.action or a.drivers or a.nla_tracks): return True
            o = o.parent
        return False

    def _suelta(s, c, va):
        """Cuánto gira y se corre la cosa dentro de la mano, en cada fotograma, desde como la cogió. De un asa se permite que cuelgue: gira alrededor de los nudillos. Una herramienta corre por la mano a propósito."""
        N = s.N; g, d = np.zeros(N), np.zeros(N); i = np.flatnonzero(va)
        if not len(i) or c.tipo == "herramienta": return g, d
        for tramo in np.split(i, np.flatnonzero(np.diff(i) > 1) + 1):
            H, M = s.Mm[c.quien, c.lado][tramo], s.Mo[c.objeto][tramo]; n = lambda X: X / np.linalg.norm(X, axis=-2, keepdims=True); Rh, Ro = n(H[:, :3, :3]), n(M[:, :3, :3]); R = np.swapaxes(Rh, 1, 2) @ Ro; D = R @ R[0].T; t = np.einsum("nji,nj->ni", Rh, M[:, :3, 3] - H[:, :3, 3]); an = np.degrees(np.arccos(np.clip((np.trace(D, axis1=1, axis2=2) - 1) / 2, -1, 1)))
            if c.categoria in ("asa", "palma"): an = np.zeros(len(an))      # cuelga, rueda o se empuja: lo que cuenta es que siga tocándola
            g[tramo] = an; d[tramo] = 0.0 if c.categoria in ("asa", "palma") else np.linalg.norm(t - t[0], axis=1) * (an < 10)      # si gira, su origen se corre aunque la mano la tenga bien cogida por otro lado
        return g, d

    def cuales(s, cada=CADA, tope=MIRA):
        """Los fotogramas que se miran: al coger y al soltar, donde más se ha movido cada cosa dentro de la mano, el medio de cada rato, y uno de cada `cada`."""
        r = set()
        for i, c in enumerate(s.coge):
            q = np.flatnonzero(s.va[i])
            if len(q): r |= {int(q[0]) + 1, int(q[-1]) + 1, int(q[len(q) // 2]) + 1, int(q[c.gira[q].argmax()]) + 1, int(q[c.corre[q].argmax()]) + 1}
        otros = [f for f in range(min(5, s.N), s.N + 1, max(cada, s.N // max(1, tope - len(r)) if len(r) < tope else s.N)) if all(abs(f - x) > cada // 2 for x in r)]; return sorted(r | set(otros) | {1})

    # ---- la segunda: las mallas, en los fotogramas que se miran
    def _de_objeto(s, o, dg):
        """Los vértices y las caras de un objeto, o de la colección que pinta un Empty, en el mundo."""
        bl = lambda me, M: (_coords(me) @ np.array(M)[:3, :3].T + np.array(M)[:3, 3], _caras(me)) if len(me.vertices) else None; r = []
        if o.type == "EMPTY":
            M = o.evaluated_get(dg).matrix_world.copy()
            for x in o.instance_collection.all_objects: x.type == "MESH" and not x.hide_render and (q := bl(x.data, M @ x.matrix_world)) and r.append(q)
        else:
            e = o.evaluated_get(dg)
            try: me = e.to_mesh()
            except RuntimeError: return []
            if me: (q := bl(me, e.matrix_world)) and r.append(q); e.to_mesh_clear()
        return r

    def forma(s, n, dg_=None):
        """La malla de una cosa entera, en los ejes de su raíz y con la escala dentro. Se hace una vez: lo que se deforma de verdad (una tela) se mira como estaba al empezar."""
        if n in s.formas: return s.formas[n]
        O = s.bpy.data.objects; z = O[n]; l = [o for o in s.cosas[n] if not o.hide_render or s._con_claves(o, "hide_render")]; era = [(o, o.hide_viewport) for o in {*l, z}]
        for o, _ in era: o.hide_viewport = False
        s.bpy.context.view_layer.update(); dg = s.bpy.context.evaluated_depsgraph_get(); V, C, b = [], [], 0; P, _ = _rigida(np.array(z.evaluated_get(dg).matrix_world))
        for o in l:
            if any(m and s._es_aire(m) for m in [q.material for q in o.material_slots]): continue
            for v, c in s._de_objeto(o, dg): V.append((v - P[:3, 3]) @ P[:3, :3]); C.append(c + b); b += len(v)
        for o, v in era: o.hide_viewport = v
        s.formas[n] = Forma(np.concatenate(V), np.concatenate(C), P) if V else None; return s.formas[n]

    def _piel(s, k):
        """Qué vértices de su piel son de cada parte de cada mano, del antebrazo o del cuerpo, y las caras de cada uno. Los huesos lo dicen."""
        if k in s.pieles: return s.pieles[k]
        g = s.gente[k]; o = next((o for o in s.bpy.data.objects if o.library is None and o.type == "MESH" and o.name.startswith("piel") and g in (o.parent, o.parent and o.parent.parent)), None)
        if o is None: s.pieles[k] = None; return None
        o.hide_viewport = False; s.bpy.context.view_layer.update(); e = o.evaluated_get(s.bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); nom = {}
        for q in o.vertex_groups:
            x = re.match(r"DEF-(?:(hand|palm)[.\d]*|(f_index|f_middle|f_ring|f_pinky|thumb)\.(0\d)|(forearm)[.\d]*)\.([LR])", q.name.replace("..", "."))
            if x: nom[q.index] = (x.group(5), "palma" if x.group(1) else "brazo" if x.group(4) else x.group(2) + (x.group(3) if x.group(3) == "01" else ""))
        parte = [max(((nom.get(q.group), q.weight) for q in v.groups), key=lambda x: x[1], default=(None, 0))[0] for v in me.vertices]; caras = _caras(me); mano = np.array([p[0] if p and p[1] != "brazo" else "" for p in parte]); r = SimpleNamespace(o=o, partes={}, caras={}, cuerpo=caras[(mano[caras] == "").all(1)])
        for l in "LR": r.partes[l] = {n: np.array([i for i, p in enumerate(parte) if p == (l, n)], int) for n in ("palma", *DEDOS)}; r.caras[l] = caras[(mano[caras] == l).all(1)]
        r.ropa = [o for o in s.bpy.data.objects if o.library is None and o.type == "MESH" and not o.hide_render and str(o.get("pieza", "")).split("|")[0] in ("arriba", "abajo", "entero", "cosido", "calzado") and g in (o.parent, o.parent and o.parent.parent)]; e.to_mesh_clear(); s.pieles[k] = r; return r      # a la piel que tapa la ropa se le quita la malla: sin la ropa, a un cuerpo le faltaría la cadera

    def cuadro(s, f):
        """Ese fotograma, como lo quieren las reglas."""
        bpy, O = s.bpy, s.bpy.data.objects; pieles = {k: p for k in s.gente if (p := s._piel(k))}; ver = {p.o for p in pieles.values()} | {o for p in pieles.values() for o in p.ropa} | set(s.gente.values())
        for o in O:
            if o.hide_viewport == (o in ver): o.hide_viewport = o not in ver
        s.esc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); C = SimpleNamespace(frame=f, manos=[], cuerpos=[], cosas=[], sostenidos=[], memo=s.memo, apoyan={(a["personaje"], a["lado"]) for a in s.apoyan if a["desde"] <= f <= a["hasta"]}, casi={}); de = {}
        for i, c in enumerate(s.coge):
            if s.va[i][max(0, f - 13):f + 12].any(): C.casi.setdefault((c.quien, c.lado), set()).update({c.objeto, getattr(c, "asa", None)})      # la está cogiendo, o la acaba de dejar
        for k, p in pieles.items():
            e = p.o.evaluated_get(dg); me = e.to_mesh(); V = _coords(me); M = np.array(e.matrix_world); V = V @ M[:3, :3].T + M[:3, 3]; e.to_mesh_clear(); g = s.gente[k]; r = g.evaluated_get(dg); esq = lambda h, q="head": np.array(r.matrix_world @ getattr(r.pose.bones[h], q)); kk = float(g["alto"] * g.scale[0] / 1.7)
            C.cuerpos.append(SimpleNamespace(quien=k, forma=_juntas([(V, p.cuerpo), *(x for o in p.ropa for x in s._de_objeto(o, dg))]), k=kk))
            for l in "LR":
                w = esq("DEF-hand." + l); F = _une(esq("DEF-f_middle.01." + l) - w); Z = esq("DEF-f_index.01." + l) - esq("DEF-f_pinky.01." + l); Z = _une(Z - F * (Z @ F)); N = np.cross(F, Z); P = {n: V[i] for n, i in p.partes[l].items()}; punta = esq("DEF-f_middle.02." + l, "tail") - esq("DEF-f_middle.01." + l); N = N if N @ punta > 0 or abs(N @ punta) < 1e-3 and N @ (P["thumb"].mean(0) - w) > 0 else -N
                de[k, l] = SimpleNamespace(quien=k, lado=l, partes=P, forma=_parcial(V, p.caras[l]), centro=(w + esq("DEF-f_middle.01." + l)) / 2, F=F, N=N, Z=Z, k=kk); C.manos.append(de[k, l])
        coge = {}; [coge.setdefault(c.objeto, []).append(c) for i, c in enumerate(s.coge) if s.va[i][f - 1]]; zona = s._zona(C)
        for n in s.cosas:
            if n in s.Mo and s.oculta[n][f - 1]: continue
            x = s.forma(n)
            if x is None or not x.vale: continue
            if n in s.Mo: x.en(_rigida(s.Mo[n][f - 1])[0])
            lo, hi = x.caja(); t = hi - lo; quieta = n not in s.Mo or (np.abs(s.Mo[n][max(0, f - 6):f + 5] - s.Mo[n][f - 1]).max() < 1e-3); suelo = bool(t[0] > 3.0 and t[1] > 3.0 and t[2] < 0.35 * max(t[:2]))
            toca = O[n].get("interactuable"); C.cosas.append(SimpleNamespace(objeto_id=n, forma=x, quieta=quieta, fija=n not in s.Mo, propia=bool(toca) if toca is not None else bool(n in s.Mo or O[n].get("que") or O[n].get("objeto_id")), suelo=suelo, llano=bool(max(t[:2]) > 2.0 and t[2] < 0.35), suelta=bool((toca or max(t) < 1.2) and not suelo and (lo < zona[1]).all() and (hi > zona[0]).all()), asiento=bool(re.search(r"silla|sill[oó]n|banc|taburet|sof[aá]|asiento|butaca|cama|tronco", n, re.I))))
        for n, l in coge.items():
            x = next((c.forma for c in C.cosas if c.objeto_id == n), None); m = [de[c.quien, c.lado] for c in l if (c.quien, c.lado) in de]
            if x is None or not m: continue
            asa = next((a for c in l if (a := getattr(c, "asa", None))), None); coge_ = next((c.forma for c in C.cosas if c.objeto_id == asa), None)
            eje, largo = _eje_de(x, m[0].centro, 0.10 * m[0].k); C.sostenidos.append(SimpleNamespace(objeto_id=n, forma=x, asidero=coge_, asa=asa, manos=m, categoria=l[0].categoria or _categoria(x, m), gira=max(float(c.gira[f - 1]) for c in l), corre=max(float(c.corre[f - 1]) for c in l), eje=eje if largo > 2.2 else None, muneca=max(getattr(c, "muneca", 0.0) for c in l)))
        return C

    def _zona(s, C):
        """Donde pasa la escena: alrededor de la gente. Lo de más lejos no se mira de cerca."""
        if not C.cuerpos: return np.full(3, -1e9), np.full(3, 1e9)
        q = [b.forma.caja(2.5) for b in C.cuerpos if b.forma.vale]; return np.min([a for a, _ in q], 0), np.max([b for _, b in q], 0)

    def ve(s, f):
        """Si ese fallo cae dentro del cuadro, con un poco de margen."""
        p, i = f.get("_en"), f["frame"] - 1
        if p is None or not s.hay_camara: return True
        M = s.cam[i]; q = (np.asarray(p) - M[:3, 3]) @ (M[:3, :3] / np.linalg.norm(M[:3, :3], axis=0)); return bool(q[2] < -0.02 and (np.abs(s.K[i] * q[:2] / -q[2]) < 0.53 * np.array(s.tam)).all())


def _caras(me): me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); return t.reshape(-1, 3).astype(int)


def _coords(me): v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); return v.reshape(-1, 3).astype(float)


def _rigida(M):
    """La parte rígida de una matriz (sin su escala) y la escala."""
    M = np.array(M, float); e = np.linalg.norm(M[:3, :3], axis=0); R = np.eye(4); R[:3, :3] = M[:3, :3] / np.maximum(1e-12, e); R[:3, 3] = M[:3, 3]; return R, e


def _parcial(V, caras):
    """Un trozo de piel, como si estuviera cerrado: por dentro es carne."""
    if not len(caras): return Forma(np.zeros((0, 3)), [], maciza=True)
    u, i = np.unique(caras, return_inverse=True); return Forma(*tapa(V[u], i.reshape(-1, 3)), maciza=True)


def _juntas(trozos):
    V, C, b = [], [], 0
    for v, c in trozos: V.append(v); C.append(c + b); b += len(v)
    return _parcial(np.concatenate(V), np.concatenate(C))


def _eje_de(forma, centro, r):
    """Lo largo de una cosa donde la coge la mano: (hacia dónde, cuántas veces más larga que ancha)."""
    P = forma.puntos(0.010); P = P[np.linalg.norm(P - centro, axis=1) < max(r, 0.16)] if len(P) else P
    if len(P) < 12: return None, 0.0
    w, v = np.linalg.eigh(np.cov((P - P.mean(0)).T)); return v[:, 2], float(np.sqrt(w[2] / max(1e-12, w[1])))


def _categoria(forma, manos):
    """Cómo se coge algo de lo que nadie ha dicho nada, por su forma: lo fino, en pinza; lo que se rodea, cilíndrico; lo demás, con la palma."""
    if len(manos) > 1: return "palma"
    t = np.sort(forma.tam); return "pinza" if t[0] < 0.014 and t[1] > 0.03 or t[1] < 0.016 else "cilindrico" if t[1] < 0.11 or t[2] > 3 * t[1] else "palma"


def _estan(cuadros, N):
    """De los fotogramas que se piden, los que la escena tiene. Si no tiene ninguno, se dice: mirar cero fotogramas no es aprobar."""
    r = [n for n in cuadros if 1 <= n <= N]
    if cuadros and not r: raise SinEscena(f"la escena va del fotograma 1 al {N}: no hay ninguno de los que se piden ({', '.join(map(str, cuadros))})")
    return r


def revisa(esc=None, cuadros=None, dice=None):
    """La escena abierta, revisada: el registro de arriba. `cuadros`: solo esos fotogramas."""
    t = time.monotonic(); L = Lector(esc); f = []; cog = []
    if not (L.gente or L.cosas) or not L.esc.camera and not L.gente: L.cierra(); raise SinEscena("aquí no hay nada que revisar: ni gente ni cosas. ¿Se ha abierto la escena montada?")
    try:
        L.recorre(); mira = _estan(cuadros or [], L.N) or L.cuales()
        for n in mira:
            C = L.cuadro(n); q = revisa_cuadro(C); f += q; cog += [dict(frame=n, objeto_id=s.objeto_id, personaje_id=s.manos[0].quien, lado="".join(m.lado for m in s.manos), categoria=s.categoria, falta=cm(falta(s.medido)), hondo=cm(max(m["hondo"] for m in s.medido)), gira=round(s.gira, 1)) for s in C.sostenidos if getattr(s, "medido", None)]; dice and dice(n, C, q)
        cog = _resume(cog); corrige = [*_corregidos(L, cog), *propone(L, f)]; return informe(f, L.ve, mirados=[int(x) for x in mira], fotogramas=L.N, sostenidos=cog, **({"agarres": corrige} if corrige else {}), no_revisa=L.no, segundos=round(time.monotonic() - t, 1))
    finally: L.cierra()


# ---- lo que se aprende: qué agarre salía mal, cuánto hubo que corregirlo y cómo queda. Lo guarda herramientas/memoria.py (`aprende_agarres`), por objeto y por manera de coger, cuando la escena lo aprueba

def _corregidos(L, mirado):
    """Lo que ya se corrigió al montar (agarrado.py: `lleva`), que este registro da por bueno o no. Solo lo que se ha mirado (`mirado`, los `sostenidos`): de una botella sin modelar, que es una caja a rayas, se aprendía a coger la caja, y con ese agarre se cogía luego la botella de verdad (31-12-2026)."""
    vistos = {(x["objeto_id"], x["personaje_id"]) for x in mirado}; dicho = [d for d in json.loads(L.esc.get("sostiene", "[]") or "[]") if (d["objeto"], d["personaje"]) in vistos]; return [{"objeto": d["que"], "objeto_id": d["objeto"], "personaje_id": d["personaje"], "mano": LADO[d["lado"]], "agarre": d["categoria"], "tipo": d["tipo"], "corrige": d["corrige"], "antes": d.get("antes"), "despues": {k: d[k] for k in ("falta", "hondo") if k in d}, "sabido": bool(d.get("sabido"))} for d in dicho if d.get("sabido") or _algo(d.get("corrige"))]


def _algo(c): return bool(c and (c.get("palma_mm") or c.get("cierre") or c.get("mueve")))


def propone(L, fallos):
    """De lo que se coge con `manejo.py` (coger, dejar, dar, llenar…) y ha salido flotando o clavado: cuánto habría que mover esa mano y cerrar sus dedos para que quede bien. Es una prueba: se vuelve a montar con ello, se revisa otra vez, y solo entonces se aprende."""
    malos = {(f["objeto_id"], f.get("personaje_id")) for f in fallos if f["tipo"] in ("objeto_flotante", "objeto_incrustado")}; r = {}
    if not any(getattr(c, "ficha", None) and c.ficha.get("mano") and (c.objeto, c.quien) in malos for c in L.coge): return []
    import agarrado as AD
    import faena as FA
    for c in L.coge:
        h = getattr(c, "ficha", None)
        if not h or not h.get("mano") or (c.objeto, c.quien) not in malos or (h["que"], c.categoria) in r: continue
        rig = L.gente[c.quien]; t = FA.Talle.de(rig); piel, F = AD.piel_de(rig, c.lado), L.forma(getattr(c, "asa", None) or c.objeto)      # el asa que gira se modela en los ejes del cubo: vale el mismo agarre
        if piel is None or F is None or not F.vale: continue
        F.en(np.eye(4)); g = h["mano"]; m = t.mano[c.lado]; A = np.array(g["A"], float); W = np.array(g["W"], float); G = SimpleNamespace(W=W, G=W, M=np.eye(3), A=A, F=A @ m.f, N=A @ m.n, r=0.0, tipo=c.tipo, nu={d: np.array(v, float) for d, v in g["nu"].items()}); antes = AD.mide(t, c.lado, G, F, piel); _, co, de = AD.encaja(t, c.lado, G, F, piel)
        if _algo(co) and AD.malo(de) < 0.3 * AD.malo(antes): r[h["que"], c.categoria] = {"objeto": h["que"], "objeto_id": c.objeto, "personaje_id": c.quien, "mano": LADO[c.lado], "agarre": c.categoria, "tipo": c.tipo, "corrige": co, "antes": {k: cm(antes[k]) for k in ("falta", "hondo")}, "despues": {k: cm(de[k]) for k in ("falta", "hondo")}, "a_prueba": True}
    return list(r.values())


def _resume(cog):
    """De cada cosa cogida, lo peor de lo medido: es de lo que se aprende (agarrado.py) y lo que se compara de una vez a otra."""
    r = {}
    for c in cog: x = r.setdefault((c["personaje_id"], c["lado"], c["objeto_id"]), {**c, "veces": 0}); x["veces"] += 1; [x.__setitem__(k, max(x[k], c[k])) for k in ("falta", "hondo", "gira")]
    return [{k: v for k, v in x.items() if k != "frame"} for x in r.values()]


# de cerca y por todos lados, que es como se ve si una mano coge de verdad (los seis planos son del dueño, 30-12-2026): (metros, grados hacia su izquierda desde delante de quien la lleva, grados de altura, lente)
PLANOS = {"frente": (0.35, 15, 5, 50), "lado": (0.35, 90, 0, 50), "tres_cuartos": (0.65, -35, 12, 35), "desde_abajo": (0.45, 25, -25, 40), "desde_arriba": (0.45, 10, 35, 40), "contexto": (1.15, 20, 8, 35)}


def primeros_planos(carpeta, cuadros=None, planos=None, lado=480, muestras=8, esc=None):
    """Una foto por plano de cada cosa que alguien tiene en la mano y de cada mano apoyada: para mirarlas, y para saber cómo son los fallos que se aprenden. Con una cámara suya, y sin guardar nada en la escena. Devuelve los ficheros."""
    import bpy
    import rueda as RU
    from mathutils import Vector
    if malos := [x for x in planos or () if x not in PLANOS]: raise ValueError(f"no hay ningún plano «{', '.join(malos)}»; los que hay: {', '.join(PLANOS)}")
    L = Lector(esc); E = L.esc; L.recorre(); L.cierra(); justo = RU.la_gente(E); RU.sin_ventana(); RU.sin_manchas(); E.render.use_motion_blur = False; sal = Path(carpeta); sal.mkdir(parents=True, exist_ok=True); era = E.camera, E.render.filepath, E.render.resolution_x, E.render.resolution_y, E.render.resolution_percentage, E.cycles.samples, E.render.use_persistent_data; d = bpy.data.cameras.new("Revisor"); o = bpy.data.objects.new("Revisor", d); E.collection.objects.link(o); d.clip_start = 0.02; r = []; cortes = [(m, m.camera) for m in E.timeline_markers if m.camera]
    for m, _ in cortes: m.camera = None      # los cortes del plano cambian de cámara en cada fotograma, y mandan sobre esta
    try:
        E.camera, E.render.resolution_x, E.render.resolution_y, E.render.resolution_percentage, E.cycles.samples, E.render.use_persistent_data = o, lado, lado, 100, muestras, True
        for n in _estan(cuadros or [], L.N) or [max(1, L.N // 2)]:
            justo(n); E.frame_set(n); E.camera = o; G = {}; [G.setdefault((c.objeto, c.quien), []).append(c.lado) for i, c in enumerate(L.coge) if L.va[i][n - 1]]; G = [(*k, "".join(sorted(set(l)))) for k, l in G.items()]; G += [("manos", q, "LR") for q in dict.fromkeys(a["personaje"] for a in json.loads(E.get("apoyan", "[]")) if a["desde"] <= n <= a["hasta"]) if q in L.gente]
            for que, quien, l in G:
                g = L.gente[quien]; dg = bpy.context.evaluated_depsgraph_get(); e = g.evaluated_get(dg); P = np.mean([np.array(g.matrix_world @ e.pose.bones[f"DEF-{b}.{x}"].head) for x in l for b in ("hand", "f_middle.02", "f_index.02")], axis=0); f = np.array((g.matrix_world @ e.pose.bones["DEF-spine.003"].matrix).to_3x3())[:, 2]; pe = np.array(g.matrix_world @ e.pose.bones["DEF-spine.003"].head); f = (f if abs(f[2]) < 0.8 else np.array([0, -1.0, 0])) * [1, 1, 0]; f = -f if f @ (P - pe) < 0 else f; az0 = np.arctan2(f[0], -f[1])
                for p in planos or PLANOS:
                    di, az, el, le = PLANOS[p]; di *= 1.25 if len(l) > 1 else 1.0; az, el = az0 + np.radians(az), np.radians(el); o.location = Vector(P + di * np.array([np.cos(el) * np.sin(az), -np.cos(el) * np.cos(az), np.sin(el)])); d.lens = le; o.rotation_euler = (Vector(P) - o.location).to_track_quat("-Z", "Y").to_euler(); x = sal / f"{_limpio(que)}-{_limpio(quien)}-{n:04d}-{p}.png"; E.render.filepath = str(x); bpy.ops.render.render(write_still=True); r.append(x)
    finally:
        for m, x in cortes: m.camera = x
        E.camera, E.render.filepath, E.render.resolution_x, E.render.resolution_y, E.render.resolution_percentage, E.cycles.samples, E.render.use_persistent_data = era; bpy.data.objects.remove(o); bpy.data.cameras.remove(d); L.cierra()
    return r


def _limpio(s): return re.sub(r"[^a-z0-9_]+", "_", str(s).lower()).strip("_")


def main():
    try: _main()
    except SinEscena as e: print("REVISOR ✗", e); sys.exit(4)


def _main():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; arg = lambda n, d=None: a[a.index(n) + 1] if n in a else d; cu = [int(x) for x in arg("--cuadros", "").split(",") if x] or None
    if arg("--primeros-planos"): [print("REVISOR foto", x, flush=True) for x in primeros_planos(arg("--primeros-planos"), cu, [x for x in arg("--planos", "").split(",") if x] or None)]; return
    r = revisa(None, cu, (lambda n, C, q: print(f"REVISOR {n}: {len(C.manos)} manos, {len(C.cosas)} cosas, {len(C.sostenidos)} sostenidas, {len(q)} fallos", flush=True)) if "--habla" in a else None)
    if arg("--sello"): r["sello"] = arg("--sello")
    if arg("--a"): Path(arg("--a")).write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    for x in frases(r, True): print("REVISOR ✗", x)
    for x in r["sostenidos"]: print("REVISOR coge", json.dumps(x, ensure_ascii=False))
    print(f"REVISOR {r['estado']} · {len(r['mirados'])} fotogramas en {r['segundos']} s")


if __name__ == "__main__": main()
