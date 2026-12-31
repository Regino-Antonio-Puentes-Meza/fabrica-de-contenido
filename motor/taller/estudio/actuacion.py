"""La cara, a partir de indicaciones: qué siente y qué dice en cada momento. Si no se dice nada, está neutra, parpadea y respira.

    expresiones = [(0, "neutro"), (2.9, "sorpresa"), (5, "contento", 0.7)]        # segundo, expresión, cuánta (1 si no se dice)
    dichos      = [(1.0, "Este puente está hecho para durar décadas.")]              # o (segundo, [{"texto", "ini", "fin"}…]) de la voz

Las expresiones llevan los nombres de las del 2D (motor/API.md). Los labios siguen las letras de cada palabra, en cualquier idioma, con la
tabla y el cálculo de toda la fábrica (herramientas/labios.py): con la voz hecha, a los tiempos de `palabras.json`; sin ella, a un ritmo
calculado. Todo acaba en los mandos de `Cara_mandos`, una clave por fotograma; y las palabras, en la escena (`dichos`), para que `medidas.py`
compruebe que la boca va con ellas."""
import json
import re
import sys
import unicodedata
from pathlib import Path

import numpy as np

from movimiento import FPS, alisa, curva, suave

if (_h := str(Path(__file__).resolve().parents[3] / "herramientas")) not in sys.path: sys.path.append(_h)      # al final: aquí mandan los módulos del taller
import labios as LB      # noqa: E402


def dos(n, v, w=None): return {n + "Left": v, n + "Right": v if w is None else w}


# lo que va en un lado y en otro no es igual del todo: una cara simétrica parece de goma
EXPRESIONES = {
    "neutro": {"mouthSmileLeft": 0.28, "mouthSmileRight": 0.25, **dos("eyeBlink", 0.03)},
    "contento": {**dos("mouthSmile", 0.52, 0.46), **dos("cheekSquint", 0.30), **dos("mouthDimple", 0.15), "browInnerUp": 0.06},
    "sonrisa": {**dos("mouthSmile", 0.80, 0.74), **dos("cheekSquint", 0.45), **dos("mouthUpperUp", 0.32), **dos("mouthLowerDown", 0.26), "jawOpen": 0.03, **dos("eyeSquint", 0.18)},
    "risa": {**dos("mouthSmile", 0.95, 0.9), "jawOpen": 0.36, **dos("cheekSquint", 0.7), **dos("eyeSquint", 0.45), **dos("mouthUpperUp", 0.35), "browInnerUp": 0.15, **dos("browOuterUp", 0.2)},
    "sorpresa": {"browInnerUp": 0.75, **dos("browOuterUp", 0.75), **dos("eyeWide", 0.75), "jawOpen": 0.26, "mouthFunnel": 0.18},
    "miedo": {"browInnerUp": 0.95, **dos("browOuterUp", 0.2), **dos("eyeWide", 0.9), **dos("mouthStretch", 0.45), "jawOpen": 0.10, **dos("mouthFrown", 0.25)},
    "preocupado": {"browInnerUp": 0.75, **dos("browDown", 0.18), **dos("mouthFrown", 0.22), **dos("mouthPress", 0.25)},
    "enfado": {**dos("browDown", 0.85), **dos("noseSneer", 0.28), **dos("mouthFrown", 0.38), **dos("mouthPress", 0.45), **dos("eyeSquint", 0.4)},
    "triste": {"browInnerUp": 0.85, **dos("mouthFrown", 0.6), "mouthShrugLower": 0.25, **dos("eyeBlink", 0.2), "mira": (0, -0.3)},
    "pensativo": {"browOuterUpLeft": 0.45, "browInnerUp": 0.15, "browDownRight": 0.3, "mouthPucker": 0.18, "mouthLeft": 0.25, "mira": (0.45, 0.45)},
    "sospecha": {"browDownRight": 0.7, "browOuterUpLeft": 0.45, **dos("eyeSquint", 0.6), **dos("mouthPress", 0.35), "mouthRight": 0.18, "mira": (0.5, 0)},
    "serio": {**dos("browDown", 0.25), **dos("mouthPress", 0.28), **dos("mouthFrown", 0.08)},
    "dormido": {**dos("eyeBlink", 1.0), "jawOpen": 0.05},
    "guino": {"eyeBlinkLeft": 1.0, "cheekSquintLeft": 0.6, "mouthSmileLeft": 0.75, "mouthSmileRight": 0.45, "browOuterUpRight": 0.3},
    "pillo": {"mouthSmileLeft": 0.7, "mouthSmileRight": 0.15, "browOuterUpLeft": 0.6, "browDownRight": 0.3, **dos("eyeSquint", 0.3)},
    "llorando": {"browInnerUp": 0.95, **dos("eyeBlink", 0.6), **dos("mouthFrown", 0.75), **dos("mouthStretch", 0.3), "jawOpen": 0.18, **dos("cheekSquint", 0.5)},
    "grito": {"jawOpen": 0.85, **dos("browDown", 0.6), **dos("noseSneer", 0.45), **dos("mouthUpperUp", 0.4), **dos("mouthLowerDown", 0.45), **dos("eyeSquint", 0.3)},
    "asco": {**dos("noseSneer", 0.8), **dos("mouthUpperUp", 0.4), **dos("browDown", 0.45), **dos("mouthFrown", 0.35), **dos("eyeSquint", 0.4)},
    "dolor": {**dos("eyeBlink", 0.7), **dos("eyeSquint", 0.7), **dos("mouthStretch", 0.6), **dos("browDown", 0.5), "jawOpen": 0.08, **dos("mouthUpperUp", 0.3)},
    "esfuerzo": {**dos("browDown", 0.60), **dos("eyeSquint", 0.55), **dos("cheekSquint", 0.30), **dos("noseSneer", 0.22), **dos("mouthPress", 0.45), **dos("mouthStretch", 0.25), **dos("mouthFrown", 0.15)},
    "cansado": {"browInnerUp": 0.40, **dos("eyeBlink", 0.24), "jawOpen": 0.11, **dos("mouthLowerDown", 0.16), **dos("mouthFrown", 0.14), **dos("mouthStretch", 0.10)},
    "aburrido": {**dos("eyeBlink", 0.4), **dos("mouthFrown", 0.18), "mouthLeft": 0.12},
    "orgulloso": {**dos("mouthSmile", 0.42, 0.36), **dos("eyeBlink", 0.18), **dos("browOuterUp", 0.3)},
    "nervioso": {**dos("mouthStretch", 0.42), "browInnerUp": 0.6, **dos("mouthSmile", 0.2), **dos("eyeWide", 0.25)},
}
IGUALES = {"neutra": "neutro", "normal": "neutro", "contenta": "contento", "feliz": "sonrisa", "sonrie": "sonrisa", "sonriendo": "sonrisa", "rie": "risa", "riendo": "risa", "sorprendida": "sorpresa", "sorprendido": "sorpresa", "asustada": "miedo", "asustado": "miedo", "preocupada": "preocupado", "enfadada": "enfado", "enfadado": "enfado", "enojada": "enfado", "enojado": "enfado", "seria": "serio", "pensativa": "pensativo", "orgullosa": "orgulloso", "nerviosa": "nervioso", "aburrida": "aburrido", "cansada": "cansado", "agotado": "cansado", "agotada": "cansado", "dormida": "dormido", "guiño": "guino"}
BOCA = ("mouth", "jaw", "tongue")
# la cara de quien actúa así, si nadie pide otra: acompaña, sin llegar al extremo
CARA_DE = {"alegre": ("contento", 0.7), "cansado": ("aburrido", 0.7), "triste": ("triste", 0.7), "orgulloso": ("orgulloso", 0.8), "miedo": ("miedo", 0.75), "sigiloso": ("serio", 0.6), "nervioso": ("nervioso", 0.75), "confiado": ("orgulloso", 0.55), "enfadado": ("enfado", 0.75), "timido": ("preocupado", 0.5)}


def expresion(n):
    q = str(n).lower().strip(); q = IGUALES.get(q, q)
    if q not in EXPRESIONES: raise ValueError(f"no conozco la expresión «{n}»; hay: {', '.join(EXPRESIONES)}")
    return q


def cara_de(estilos, n):
    """Las expresiones que van con la actuación: {estilo: peso por fotograma} a [(segundo, expresión, cuánta)]."""
    r, antes = [], "neutro"
    for f in range(0, n, 3):
        e, w = max(((e, float(w[f])) for e, w in estilos.items() if e in CARA_DE), key=lambda q: q[1], default=("", 0.0)); x = CARA_DE[e][0] if w > 0.3 else "neutro"
        if x != antes: r.append((f / FPS, x, CARA_DE[e][1] * min(1.0, w) if w > 0.3 else 1.0)); antes = x
    if r and r[0][0] < 0.35: r[0] = (0.0, *r[0][1:])      # la actuación entra poco a poco; la cara, ya puesta
    return r


def se_miran(yo, turnos, gente):
    """A quién mira cada uno en una charla: quien escucha, a quien habla; quien habla, a quien acaba de hablarle o al que tiene más cerca. `turnos`: [(segundo,
    quién)…]; `gente`: {quién: (x, y)}. Devuelve [(segundo, quién, cuánto pone la cabeza)…]: la mitad, y el resto los ojos, que si no queda de perfil. Si habla
    alguien que no está (el narrador), nadie se mueve."""
    cerca = lambda: min((o for o in gente if o != yo), key=lambda o: (gente[o][0] - gente[yo][0]) ** 2 + (gente[o][1] - gente[yo][1]) ** 2, default=None); r, antes = [], None
    for t, k in turnos:
        if k not in gente: continue
        a = k if k != yo else antes if antes and antes != yo else cerca()
        if a and (not r or r[-1][1] != a): r.append((max(0.0, t + (0.12 if k != yo else -0.15)) if r else 0.0, a, 0.55))      # quien habla mira un poco antes; quien escucha, al oírlo
        antes = k
    return r


def ritmo(texto, desde):
    """Cuándo sonaría cada palabra si todavía no hay voz: unas 3,3 por segundo, y las pausas de los signos."""
    t, r = desde, []
    for w in str(texto).split():
        n = sum(3 if LB._ideograma(ord(c)) else 2 if "\u3040" <= c <= "\u30ff" or "\uac00" <= c <= "\ud7a3" else 1 for c in w if unicodedata.category(c)[0] in "LN"); d = 0.10 + 0.052 * n      # un ideograma o una sílaba escrita de una vez duran más que una letra
        if n: r.append({"texto": w, "ini": t, "fin": t + d}); t += d + 0.02
        t += 0.32 if re.search(r"[.!?…。！？؟।]$", w) else 0.16 if re.search(r"[,;:、，،]$", w) else 0
    return r


def palabras_de(dichos):
    r = []
    for t, q in dichos: r += ritmo(q, t) if isinstance(q, str) else [mueve(w, t) for w in q]
    return sorted(r, key=lambda w: w["ini"])


def mueve(w, t):
    """Una palabra de la voz, `t` segundos más tarde: con lo que se haya medido de ella (`suena`, `fonemas`)."""
    w = {**w, "ini": w["ini"] + t, "fin": w["fin"] + t}
    if w.get("suena"): w["suena"] = [x + t for x in w["suena"]]
    if w.get("fonemas"): w["fonemas"] = [[s, a + t, b + t] for s, a, b in w["fonemas"]]
    return w


def labios(palabras, n, idioma=""):
    """{viseme_X: peso por fotograma} y cuánto está hablando (0..1): la boca de herramientas/labios.py, la misma que en los demás estilos. Se calcula a
    120 por segundo, para que una «p» cierre de verdad."""
    X = 4; b = LB.boca(palabras, np.arange(n * X) / (FPS * X), idioma); baja = lambda x: alisa(x, X * 0.45).reshape(n, X).mean(1); return {"viseme_" + v: baja(x) for v, x in b["pesos"].items()}, baja(b["habla"])


def actua(mandos, n, expresiones=(), dichos=(), ojos=None, propia=None, semilla=5, sueltos=None, idioma="", cortes=()):
    """Los mandos de la cara por fotograma ({mando: valores}) y el cabeceo de quien habla (segundos, grados). `ojos`: hacia dónde miran, en grados,
    respecto a la cabeza. `propia`: cómo sonríe esta persona. `sueltos`: {mando: valores} que se suman a mano. `cortes`: los segundos en que cambia el plano; ninguno
    empieza en mitad de un parpadeo."""
    az = np.random.default_rng(semilla); t = np.arange(n) / FPS; EX = dict(EXPRESIONES)
    if propia: EX["sonrisa"] = propia
    pide = sorted([(float(q[0]), expresion(q[1]), float(q[2]) if len(q) > 2 else 1.0) for q in expresiones], key=lambda q: q[0])
    if not pide or pide[0][0] > 0: pide = [(0.0, "neutro", 1.0), *pide]
    todos = {k for _, e, _ in pide for k in EX[e] if k != "mira"} | set(EX["neutro"]); W = {k: np.full(n, float(EX[pide[0][1]].get(k, 0)) * pide[0][2]) for k in todos}; mi = np.zeros((n, 2)) + np.array(EX[pide[0][1]].get("mira", (0, 0)))
    for t0, e, c in pide[1:]:                                  # las cejas y los ojos van delante; la boca llega después
        rapida = e in ("sorpresa", "miedo", "grito", "dolor", "guino"); d = 0.20 if rapida else 0.42
        for k in todos: r = 0.06 if k.startswith(BOCA) else 0.0; p = suave(t0 + r, t0 + r + d, t); W[k] = W[k] * (1 - p) + EX[e].get(k, 0) * c * p
        p = suave(t0, t0 + 0.15, t)[:, None]; mi = mi * (1 - p) + np.array(EX[e].get("mira", (0, 0))) * p
    pal = palabras_de(dichos); cab = (t, np.zeros(n))
    if pal:
        L, hab = labios(pal, n, idioma)
        for k in W:                                            # hablando, la boca es de las letras; de la expresión queda el gesto de las comisuras
            if k.startswith(BOCA): W[k] = W[k] * (1 - hab * (0.90 if k in ("jawOpen", "mouthFunnel", "mouthPucker") or "Press" in k or "Upper" in k or "Lower" in k else 0.0 if "Smile" in k and pide[0][1] == "neutro" and len(pide) == 1 else 0.30))
        W |= L; W["jawOpen"] = W.get("jawOpen", np.zeros(n)) + 0.20 * L.get("viseme_aa", 0) + 0.12 * L.get("viseme_O", 0) + 0.10 * L.get("viseme_E", 0); [W.__setitem__(k, W.get(k, np.zeros(n)) + 0.16 * (L.get("viseme_aa", 0) + L.get("viseme_E", 0) + 0.6 * L.get("viseme_I", 0))) for k in ("mouthUpperUpLeft", "mouthUpperUpRight")]; fuertes = [w for w in pal if len(w["texto"]) > 5][::2]; g = np.zeros(n); ce = np.zeros(n)
        for w in fuertes: q = np.exp(-0.5 * ((t - w["ini"] - 0.10) / 0.11) ** 2); g += q * az.uniform(2.0, 4.2); ce += q * az.uniform(0.04, 0.16)
        cab = (t, g - 0.8 * hab); W["browInnerUp"] = W.get("browInnerUp", np.zeros(n)) + ce; [W.__setitem__(k, W.get(k, np.zeros(n)) + ce * 1.3) for k in ("browOuterUpLeft", "browOuterUpRight")]
    # la mirada: a donde se le diga, con los saltitos que dan siempre los ojos
    sac = np.zeros((n, 2)); x = 0.0
    while x < n / FPS: d = az.uniform(0.5, 1.7); sac[int(x * FPS):] = az.normal(0, (0.045, 0.025)); x += d
    o = np.zeros((n, 2)) if ojos is None else np.asarray(ojos) / np.array([24.0, 17.0]); mir = np.clip(alisa(o + mi, 0.7) + alisa(sac, 0.5), -1, 1); W["mira_x"], W["mira_y"] = mir[:, 0], mir[:, 1]
    baja = np.clip(-mir[:, 1], 0, 1) * 0.35                    # al mirar abajo, el párpado acompaña
    # el parpadeo: cada pocos segundos, y casi siempre al cambiar la mirada de golpe
    v = np.abs(np.gradient(o[:, 0])) + np.abs(np.gradient(o[:, 1])); salta = [i / FPS for i in range(2, n - 2) if v[i] > 0.10 and v[i] == v[max(0, i - 8):i + 9].max()]; pa = []; x = az.uniform(0.8, 2.4)
    while x < n / FPS: pa.append(x); x += az.uniform(1.8, 4.6) if az.random() > 0.12 else 0.32
    pa = sorted([*[q for q in pa if all(abs(q - s) > 0.7 for s in salta)], *salta]); bl = np.zeros(n)
    for c in cortes: caen = [q for q in pa if c - 0.19 < q < c + 0.33]; pa = sorted([*(q for q in pa if q not in caen), *([c + 0.45] if caen and all(abs(q - c - 0.45) > 0.5 for q in pa if q not in caen) else [])])
    for q in pa: bl = np.maximum(bl, np.where(t < q, suave(q - 0.075, q, t), suave(q + 0.19, q + 0.035, t)))
    for k in ("eyeBlinkLeft", "eyeBlinkRight"): W[k] = np.maximum(np.maximum(W.get(k, np.zeros(n)), baja), bl)
    for k in ("eyeWideLeft", "eyeWideRight"):
        if k in W: W[k] = W[k] * (1 - bl)
    for k, x in (sueltos or {}).items(): W[k] = W.get(k, np.zeros(n)) + x
    return {k: np.clip(x, -1 if k.startswith(("mira", "rasgo")) else 0, 1) for k, x in W.items() if k in mandos}, cab


def escribe(bolsa, W): [curva(bolsa, f'["{k}"]', 0, x, "Cara") for k, x in sorted(W.items())]


def interpreta(nombre, rig, mandos, n, plan=None, cuerpo=None, suelo=lambda t, x, y: 0.0, miradas=(), gestos=(), caras=(), dichos=(), sueltos=None, lleva=(), idioma="", cortes=(), faena=None, manejo=None, apoyo=None, sostiene=()):
    """Todas las indicaciones de una persona, a claves en su esqueleto y en su cara. Sin `plan`, solo la cara. `lleva`: las manos ocupadas. `faena`: el trabajo que hace (faena.py), que manda sobre el cuerpo. `manejo`: lo que coge, lleva y da (manejo.py): va encima de lo que ande. `apoyo`: sobre qué va de pie (equilibrio.py), que le da el sitio, los pies y el tronco. `sostiene`: lo que lleva en cada mano (agarrado.py), que pone los dedos y el codo.
    Devuelve lo que hizo el cuerpo."""
    import bpy
    import movimiento as MV
    propia = json.loads(mandos.get("sonrisa", "null")); semilla = MV.semilla_de(nombre); info = None
    if plan is not None:
        if not caras and plan["estilos"]: caras = cara_de({e: w[plan["n0"]:] for e, w in plan["estilos"].items()}, n)
        _, cab = actua(mandos, n, caras, dichos, None, propia, semilla, idioma=idioma)
        if manejo is not None: import manejo as MJ; base = MJ.capas(manejo, nombre, *MV.cuerpo_entero(plan, cuerpo, suelo=suelo, mira=MJ.calla(manejo, nombre, miradas), gestos=gestos, cabeceo=cab, lleva=MJ.ocupadas(manejo, nombre), dice=palabras_de(dichos)), {l: np.array(rig.data.bones["upper_arm_ik_target." + l].head_local) * rig.scale[0] for l in "LR"}); capas, info = {}, base[1]
        else: base, capas, info = MV.por_capas(plan, cuerpo, suelo=suelo, mira=miradas, gestos=gestos, cabeceo=cab, lleva=lleva, dice=palabras_de(dichos))
        if faena is not None: import faena as FA; base = FA.capas(faena, *base, cuerpo.rodilla, {l: np.array(rig.data.bones["upper_arm_ik_target." + l].head_local) * rig.scale[0] for l in "LR"}); capas, info = {}, {**info, **base[1]}      # el tronco, los brazos y los pies los lleva el trabajo
        if apoyo is not None: import equilibrio as EQ; base = EQ.capas(apoyo, *base, cuerpo.rodilla); capas, info = {}, {**info, **base[1]}
        for x in sostiene: [x.capa(*q[:2]) for q in (base, *capas.values())]
        esc = bpy.context.scene
        for l, w in (info.get("plana") or {}).items():         # cuándo tiene cada mano apoyada: lo comprueba revisor.py
            f = np.flatnonzero(np.asarray(w) > 0.98) + 1; tramos = np.split(f, np.flatnonzero(np.diff(f) > 1) + 1) if len(f) and l not in lleva and not faena and not (manejo and l in MJ.ocupadas(manejo, nombre)) else []
            if tramos: esc["apoyan"] = json.dumps([*json.loads(esc.get("apoyan", "[]")), *({"personaje": nombre, "lado": l, "desde": int(x[0]), "hasta": int(x[-1])} for x in tramos)])
        info["bolsa"] = MV.escribe(rig, base, capas, info, nombre)
    W, _ = actua(mandos, n, caras, dichos, info and info["ojos"], propia, semilla, sueltos, idioma, cortes); ac = bpy.data.actions.new(f"obra · {nombre} · {mandos.name}"); ra, bolsa = MV.canal(ac, mandos); escribe(bolsa, W); ad = mandos.animation_data or mandos.animation_data_create(); ad.action = ac; ad.action_slot = ra
    if dichos: esc = bpy.context.scene; esc["dichos"] = json.dumps({**json.loads(esc.get("dichos", "{}")), nombre: {"mandos": mandos.name, "idioma": idioma, "palabras": palabras_de(dichos)}}, ensure_ascii=False)      # en la escena: lo enlazado no guarda propiedades nuevas
    if info: print(f"ACTÚA {nombre}: {info['fase'][-1] - info['fase'][0]:.1f} ciclos, hasta {info['v'].max():.1f} m/s, piernas al {100 * info['estira'].max():.0f} %")
    return info
