"""Obra: con lo que se escribe el guion de una escena que cambia. Es lo que en el 2D hacen los platós y los actos: aquí un fichero de Python
por escena, que se escribe a partir del texto, llama a `generadores.py` y `cambios.py`, y se fotografía hasta que se entiende.

    blender -b --python motor/taller/estudio/obra.py -- <guion.py> <carpeta de salida>
            [--foto 1,90,180] [--render] [--desde N --hasta N] [--ancho 720] [--muestras 48] [--motor cycles|eevee]
            [--sin-memoria] [--sin-medir] [--sin-miniaturas] [--acto <acto.json>]

El guion define `SEGUNDOS`, si quiere `TAMANO` (1080, 1920), `SEMILLA` e `IDIOMA` (el de lo que se dice: «es-MX»), y una función `haz(ob)`. Lo que se genera se apunta en la memoria de la fábrica
(herramientas/memoria.py), como en `escena.py`: la gente que salió vuelve a salir, y de la nueva queda la pregunta «¿guardar como personaje principal?».

**El acto de un vídeo** (`--acto`, lo escribe `herramientas/realista.py`): la duración, el tamaño y el idioma salen de ahí, y cada persona del reparto llega con su ficha, sus
palabras de la voz grabada y la expresión que pide el guion. Los tiempos se pueden dar en palabras: `ob.t("p14")` es cuando empieza la palabra 14 de la voz."""
import json
import runpy
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import bpy
import numpy as np
from mathutils import Vector

AQUI = Path(__file__).resolve().parent; sys.path.insert(0, str(AQUI))
import actuacion as AT      # noqa: E402
import cambios as CA      # noqa: E402
import clima as CL      # noqa: E402
import encuadre as EN      # noqa: E402
import escena as E      # noqa: E402
import faena as FA      # noqa: E402
import formatos      # noqa: E402, de herramientas/: actuacion.py la deja en el camino
import libreria as LB      # noqa: E402
import marcha as MA      # noqa: E402
import medidas as MD      # noqa: E402
import movimiento as MV      # noqa: E402
import reparto as RP      # noqa: E402
import variacion as V      # noqa: E402
from comun import coleccion, lineal, objeto      # noqa: E402

FPS = CA.FPS


class Persona:
    """Alguien de la librería, puesto en la escena, al que se le dan indicaciones: qué hace (`mueve`), a dónde mira (`mira`), qué cara pone
    (`siente`), qué dice (`dice`) y qué hace con las manos (`gesto`). Se guardan, y al cerrar la obra se convierten en claves. Segundos."""
    def __init__(s, ob, P):
        s.ob, s.P, s.rig, s.alto = ob, P, P.rig, P.alto; s.mandos = P.cosas["Cara_mandos"]; s.foco = objeto("Foco de " + P.id, None, ob.col("Camaras")); s.cuerpo = MV.Cuerpo.de(s.rig); s.suelo = lambda t, x, y: 0.0; s.miradas, s.gestos, s.caras, s.dichos, s.sueltos, s.en_mano, s.plan = [], [], [], [], [], [], None; s.atento = s.faena = None; s.de_la_voz, s.charla = False, True
        for l in "LR": s.rig.pose.bones["thigh_parent." + l]["IK_Stretch"] = 0.0      # las piernas no son de goma
        s.mueve([("espera", {})])

    def mueve(s, ordenes, sitio=(0, 0), giro=0.0, suelo=None, en_marcha=False, sigue=False):
        """`ordenes`: [("camina", {"a": (x, y)}), ("espera", {"seg": 1}), ("corre", {"metros": 6, "animo": "alegre"})…] (movimiento.py). `suelo(t, x, y)`:
        la altura que pisa. `en_marcha`: el plano empieza con la persona ya andando; `sigue`: acaba sin que se pare. En vez de `seg`, `hasta`: el segundo en que acaba
        esa orden, o la palabra ("p14"); con `a`, ajusta el paso para estar allí a esa hora."""
        ordenes = [(v, {**o, **({"hasta": s.ob.t(o["hasta"])} if "hasta" in o else {})}) for v, o in MV.lee(ordenes)]; s.suelo = suelo or s.suelo; s.pedidas = ordenes; s.plan = Q = MV.plan(ordenes, s.cuerpo, sitio, giro, en_marcha, sigue, s.ob.total / FPS, semilla=MV.semilla_de(s.P.id)); a = slice(Q["n0"], Q["n0"] + Q["N"]); p = Q["p"][a]; z = MV.alisa(np.array([s.suelo(i / FPS, *q) for i, q in enumerate(p)], float), 3); s.sitios = np.c_[p, z]; s.rumbo = Q["h"][a]; s.cuando = dict((i, t) for i, t in Q["marcas"]); return s

    def trabaja(s, que="", suelo=None, **campos):
        """Un trabajo, con una frase o con campos (ESCENAS.md): regi.trabaja("cava un hoyo hondo en tierra húmeda, cansado, y deja el montón a su izquierda"). La herramienta, cómo la coge, las paladas, el hoyo y el montón
        salen de ahí. Lo hace donde esté (`mueve([("espera", {})], sitio, giro)`) y durante todo el plano. `suelo`: el objeto que pisa; si no se dice, el que se llame «Suelo»."""
        s.faena = (que, campos, suelo); return s

    def camino(s, t):
        """Dónde está en el segundo `t`: para que la siga la cámara o le pase algo al llegar."""
        i = np.clip(t * FPS, 0, len(s.sitios) - 1); return np.array([np.interp(i, np.arange(len(s.sitios)), s.sitios[:, e]) for e in range(3)])

    def mira(s, *claves):
        """mira((segundo, (x, y, z)) | (segundo, (giro, sube)) | (segundo, otra persona) | (segundo, None)…): un punto, unos grados, alguien, o al frente.
        Un tercer número, de 0 a 1, dice cuánto de esa mirada hace la cabeza; si no se da, casi toda en quieto y un 40 % en marcha. El resto, los ojos."""
        s.charla = False
        for t, q, *x in claves: t = s.ob.t(t); s.miradas.append((t, tuple(q.camino(t) + [0, 0, 0.93 * q.alto]) if isinstance(q, Persona) else q, *x))
        return s

    def atiende(s, objeto_, *claves, cuanto=0.4):
        """La cabeza sigue en vivo a un objeto de Blender (un Empty, una cosa que se mueve) sin perder el compás de andar: `cuanto` es la parte que
        pone el objeto y el resto queda del ciclo. `claves`: (segundo, 0 o 1). Los ojos no lo siguen: eso es `mira`."""
        p = s.rig.pose.bones["head"]; c = p.constraints.new("DAMPED_TRACK"); c.name = "Atiende a " + objeto_.name; c.target = objeto_
        frente = s.rig.data.bones["head"].matrix_local.to_3x3().inverted() @ Vector((0, -1, 0)); e = max(range(3), key=lambda x: abs(frente[x])); c.track_axis = "TRACK_" + ("" if frente[e] > 0 else "NEGATIVE_") + "XYZ"[e]; c.influence = 0.0
        s.atento = (c, [(s.ob.t(t), v) for t, v in claves or ((0, 1),)], cuanto); return s

    def siente(s, *claves):
        """siente((2.9, "sorpresa"), ("p14", "contento", 0.6)). En un acto, manda sobre la expresión que traía de la voz."""
        s.caras = [q for q in s.caras if not getattr(q, "de_la_voz", False)] + [(s.ob.t(t), *q) for t, *q in claves]; return s

    def dice(s, t, que):
        """Los labios dicen `que`: un texto, o las palabras con su tiempo (`palabras.json` de la voz). Devuelve cuándo acaba."""
        if s.de_la_voz: print(f"  aviso: {s.P.id}: lo que dice sale de la voz del vídeo; «{str(que)[:40]}» no se usa"); return s.dichos[-1][1][-1]["fin"] if s.dichos else 0.0
        t = s.ob.t(t); s.dichos.append((t, que)); w = AT.palabras_de([(t, que)]); return w[-1]["fin"] if w else t

    def gesto(s, nombre, t, dura=1.6, a=None): s.gestos.append((nombre, s.ob.t(t), dura, *([a] if a is not None else []))); return s      # gesto("saluda", 1.0)

    def lleva(s, cosa, mano="derecha", delante=0.34, baja=0.42, grosor=0.018, hasta=None):
        """Algo en la mano, de pie o andando: viejo.lleva(paraguas, baja=0.25). `cosa`: lo que devuelve `ob.pon`, o un objeto hecho con formas.py, que se coge por su origen. La mano va a un sitio fijo del cuerpo: `delante` y `baja` son
        metros desde el hombro, para alguien de 1,70. `hasta`: cuándo lo suelta; lo que haga después (volar, caer) se le dice con sus claves, en los ejes de la mano."""
        cosa.location = -Vector(s.ob.agarres.get(cosa.name, (0, 0, 0))); s.en_mano.append((cosa, "L" if V.limpio(mano).startswith("izq") else "R", dict(delante=delante, baja=baja, grosor=grosor), None if hasta is None else s.ob.t(hasta))); return s

    def mando(s, nombre, *claves):
        """Un músculo de la cara a mano, que se suma a lo demás: mando("browInnerUp", (0, 0), (2, 0.8)). Sin lado, los dos."""
        t, v = zip(*claves); t = [s.ob.t(x) for x in t]; x = np.interp(np.arange(s.ob.total) / FPS, t, v); s.sueltos += [(q, x) for q in ([nombre] if nombre in s.mandos else [nombre + "Left", nombre + "Right"])]; return s

    def cierra(s):
        su = {}
        for q, x in s.sueltos: su[q] = su.get(q, 0) + x
        D = None
        if s.faena:                                            # lo que hace con las manos sale de su frase; el suelo se abre de verdad
            que, campos, suelo = s.faena; D, av, pend = FA.de_indicacion(que, campos, s.rig, s.sitios[0], float(s.rumbo[0]), s.ob.total / FPS, suelo, MV.semilla_de(s.P.id), [q["de"] for q in s.ob.cortes if q["de"] > 0] if s.ob.cortes is not None else next(([f0 / FPS for f0, *_ in q.trabajo.partes[1:]] for q in s.ob.gente if q is not s and getattr(q, "trabajo", None)), None), E.aprobados() if s.ob.mira else None); s.ob.avisos += (a := [f"{s.P.id}: {x}" for x in av]); [print("  aviso:", x) for x in a]; s.ob.no_sabe += pend; s.trabajo = D
        if D and not s.caras: s.caras = FA.caras(D)
        s.info = i = AT.interpreta(s.P.id, s.rig, s.mandos, s.ob.total, s.plan, s.cuerpo, s.suelo, s.miradas, s.gestos, s.caras, s.dichos, su, idioma=s.ob.idioma, cortes=[q["de"] for q in s.ob.cortes or ()], faena=D, lleva={x[1] for x in s.en_mano}); s.ob.avisos += (a := [f"{s.P.id}: {x}" for x in i["avisos"]]); [print("  aviso:", x) for x in a]; b = s._foco(); [MV.curva(b, "location", e, i["raiz"][:, e] + [0, 0, s.alto * 0.93][e]) for e in range(3)]
        if D: ind = LB.indice(s.ob.lib); s.obra = FA.monta(D, s.rig, s.P.cosas, lambda n: E.enlazada(ind[n]["blend"], n), s.ob.col("Trabajo"), s.P.id, i["bolsa"]); s.ob.trabajos[s.P.id] = FA.dicho(D); D.W["plantilla"] and print(f"MEMORIA trabajo «{D.W['plantilla']}», ya validado"); print("TRABAJA", s.P.id, json.dumps(D.cuentas, ensure_ascii=False))
        for cosa, lado, donde, hasta in s.en_mano:
            z = "" if lado == "R" else "_izq"; cosa.parent = E.a_la_mano(s.P, lado, i, **donde)
            if hasta is not None: t = np.arange(s.ob.total) / FPS; [MV.curva(i["bolsa"], f'["{m}{z}"]', 0, 1 - MV.suave(hasta + a, hasta + b, t)) for m, a, b in (("agarre", 0.0, 0.12), ("alcance", 0.25, 0.9))]
        if s.ob.lluvia and s.P.id not in s.ob.lluvia[1] and not any(c.data_path == '["estado_mojado"]' for c in i["bolsa"].fcurves): MV.curva(i["bolsa"], '["estado_mojado"]', 0, np.maximum(s.ob.lluvia[0], float(s.rig["estado_mojado"])))
        if s.atento:                                           # entra y sale en medio segundo
            c, cl, cu = s.atento; t = np.arange(s.ob.total) / FPS; x = np.zeros(s.ob.total)
            for t0, v in cl: p = MV.suave(t0, t0 + 0.5, t); x = x * (1 - p) + v * p
            MV.curva(i["bolsa"], f'pose.bones["head"].constraints["{c.name}"].influence', 0, cu * x, "head")

    def _foco(s): ac = bpy.data.actions.new("obra · foco · " + s.P.id); ra, b = MV.canal(ac, s.foco); ad = s.foco.animation_data_create(); ad.action = ac; ad.action_slot = ra; return b


class Cara(tuple): de_la_voz = True      # una expresión que viene del guion del vídeo: se quita si el acto pide otra


class Obra:
    def __init__(s, sal, nombre, segundos, tam, semilla, lib, piezas, mira=True, idioma="", acto=None):
        s.acto, s.cortes, s.quita, s.avisos, s.calla, s.objetos, s.bultos, s.no_sabe, s.trabajos, s.agarres, s.lluvia = acto or {}, None, [], [], [], [], [], [], {}, {}, None; s.gente, s.idioma = [], idioma; s.nombre, s.t0, s.pedidos, s.hizo, s.mira = nombre, time.monotonic(), [], {}, mira; s.sal, s.lib, s.piezas, s.total, s.az = sal, lib, piezas, int(round(segundos * FPS)), np.random.default_rng(semilla); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; s.fichero = sal / f"{nombre}.blend"; s.esc = bpy.context.scene; bpy.ops.wm.save_as_mainfile(filepath=str(s.fichero)); s.esc.frame_start, s.esc.frame_end = 1, s.total
        s.quienes = RP.Reparto(E.base, sal.parent / "reparto.json", nombre, E.MM.DeEscena(nombre, lib) if mira else None, s.acto.get("principales")); E.salida(s.esc, {"salida": {"resolucion": "x".join(map(str, tam))}}, segundos, [], False)

    def col(s, n): return coleccion(n)

    def t(s, cuando):
        """Un momento de la voz, en segundos de este acto: "p14" es cuando empieza la palabra 14 del vídeo; "p14f", cuando acaba; "p14+0.2". Un número se queda como está."""
        if not isinstance(cuando, str): return cuando
        x = formatos.segundo_de(cuando, s.acto.get("palabras") or [])
        if x is None: raise ValueError(f"«{cuando}» no es una palabra de la voz: van de p0 a p{len(s.acto.get('palabras') or []) - 1}, y solo dentro de un vídeo")
        return round(x, 4)

    def persona(s, quien, nombre=None, **lleva):
        """`quien`: un personaje principal ("Key", "Regi": `ob.persona("Key", ropa="sueter_rosa", cabello="recogido")`), alguien de la librería ("ref_mujer"), una frase ("hombre mayor, piel oscura, traje gris") o los campos del JSON (ESCENAS.md).
        Con {"recurrente": True}, en todas las obras de la misma carpeta sale igual. En el acto de un vídeo, `quien` es su nombre en `reparto.json`, y llega con sus palabras y su
        expresión; `habla=False`, si ahí se le oye pero no mueve la boca (piensa, o su voz va por encima); `habla=[("p3", "p7f")]`, si imita al narrador en esas palabras."""
        suyo, habla = next((x for k, x in (s.acto.get("personajes") or {}).items() if isinstance(quien, str) and V.limpio(k) == V.limpio(quien)), None), lleva.pop("habla", None)
        if suyo: nombre = nombre or quien; quien = dict(suyo["ficha"]); lleva = {"cambios": lleva} if lleva and quien.get("recurrente") and "cambios" not in lleva else lleva      # solo en este acto
        if isinstance(quien, str) and " " not in quien.strip(): quien, nombre = {"tipo_personaje": "fijo", "principal": quien} if RP.PR.busca(quien) else {"libreria_base": quien}, nombre or quien
        quien = {**({"descripcion": quien} if isinstance(quien, str) else quien), **lleva}; av = []; q = s.quienes.quien(quien, av, nombre); s.quienes.guarda(); [print("  aviso:", x) for x in av]; hizo = {}; b = E.fabrica([(q["cuerpo"], q["capa"], [], False)], s.lib, s.piezas, hizo)[0]; [s.hizo.setdefault(h, x) for h, x in hizo.items()]; s.pedidos.append((quien, q)); P = SimpleNamespace(id=q["id"], capa=q["capa"], blend=b, sitio=(0, 0, 0), giro=0.0, estado={}); E.reparto([P], s.col("Reparto"), s.total); q = Persona(s, P); s.gente.append(q)
        if suyo:
            habla = suyo.get("habla", True) if habla is None else habla; di = suyo.get("dice") if habla is True else [w for w in s.acto["palabras"] if any(s.t(a) - 1e-3 <= w["ini"] < s.t(b) for a, b in habla or ())]
            q.de_la_voz = True; q.dichos = [(0.0, di)] if di else []; s.calla += [q.P.id] * bool(suyo.get("dice") and not di); q.caras = [Cara(x) for x in suyo.get("expresion") or []]
        return q

    def pon(s, que, sitio, giro=0.0, escala=1.0, nombre=None, **mas):
        """Una cosa de la librería (mesa, silla, carro, banca, semaforo… `libreria.py`), en (x, y) o (x, y, z), con el frente hacia la cámara y `giro` en grados. Devuelve su Empty: se
        mueve, y se le puede apuntar una cámara. Lo que no está sale como un bulto rayado y queda pedido: `tamano=(ancho, fondo, alto)` y `categoria` ayudan a quien lo modele."""
        ind = LB.indice(s.lib)
        if not ind: print("LIBRERÍA vacía: hago los objetos"); subprocess.run([bpy.app.binary_path, "-b", "--python-exit-code", "3", "--python", str(AQUI / "libreria.py"), "--", str(s.lib)], check=True, stdout=subprocess.DEVNULL, stdin=subprocess.DEVNULL); ind = LB.indice(s.lib)
        k = nombre or que; k = k if k not in bpy.data.objects else next(f"{k}_{i}" for i in range(2, 999) if f"{k}_{i}" not in bpy.data.objects); n = LB.busca(que, ind); x, y, z = (*sitio, 0.0)[:3]
        if n: c = E.enlazada(ind[n]["blend"], n)
        else: tag = "PENDIENTE_" + V.limpio(que); c = E.bulto_pendiente(tag, mas.get("tamano") or E.TAMANOS.get(V.limpio(mas.get("categoria", "")), (1, 1, 1)), V.limpio(que).split("_")); s.avisos.append(f"«{que}» no está en la librería: sale un bulto rayado. Modélalo en el guion con formas.py, o usa otra cosa")
        e = E.pon(k, s.col("Objetos"), c, (x, y, z), giro, escala); s.objetos.append((que, n, mas)); s.agarres[e.name] = ((ind[n].get("agarre") if n else None) or {}).get("abajo", (0, 0, 0))
        if not n: e["objeto_id"], e["pendiente"] = V.limpio(que), tag; s.bultos.append((e.name, tag, mas.get("categoria", "")))      # así lo encuentra `reemplaza.py` cuando esté modelado
        return e

    def marcha(s, que, **mas):
        """Algo que va en marcha, con el mundo que pasa a su lado: V = ob.marcha("tren"), ob.marcha("carro", paisaje="desierto"), o las piezas de este vídeo, ob.marcha([vagon, …], por="via", pisa=-1.2).
        Se enseña entero con una toma aérea: {"plano": "aerea", "a": V, "llega": [ana, luis]}. Lo demás, en `marcha.py`."""
        return MA.marcha(s, que, **mas)

    def charla(s, *gente, sitio=(0.0, 0.0), separa=0.95, suelo=None):
        """Los pone a hablar entre ellos: en fila, de tres cuartos al público, y cada uno mirando a quien habla (salvo que se le diga otra cosa con `mira`)."""
        n = len(gente)
        for i, q in enumerate(gente): x = (i - (n - 1) / 2) * separa; q.mueve([("espera", {"seg": s.total / FPS})], (sitio[0] + x, sitio[1] + 0.16 * abs(x)), -42 * np.sign(x) * min(1.0, abs(x) / 0.3) if n > 1 else 0, suelo)
        return gente

    def planos(s, *cortes, quita=()):
        """Los cortes: (cuándo, encuadre, a quién, {lo demás})…, (cuándo, encuadre, {lo demás}) si son todos, o los campos de `encuadre.py`. Cada uno es una cámara: ob.planos((0, "conjunto"), ("p7", "primer", key), ("p12", "medio", regi,
        {"tras": key})). `quita`: objetos que no cuentan como obstáculo."""
        cortes = [(*q[:2], None, q[2]) if not isinstance(q, dict) and len(q) == 3 and isinstance(q[2], dict) else q for q in cortes]
        r = [dict(q) if isinstance(q, dict) else {"de": q[0], **({"plano": q[1]} if len(q) > 1 else {}), **({"a": q[2]} if len(q) > 2 and q[2] is not None else {}), **(q[3] if len(q) > 3 else {})} for q in cortes]; s.cortes = [{**q, "de": s.t(q.get("de", 0))} for q in r]; s.quita += list(quita); return s

    def cielo(s, *c): return CA.cielo(s.esc, s.col("Clima"), *[(tuple(s.t(x) for x in t) if isinstance(t, (tuple, list)) else s.t(t), q) for t, q in c])      # cielo((0, "tarde"), (("p20", "p26"), "noche"))

    def llueve(s, *claves, viento=(0.10, 0.04), salpica=None, secos=(), moja=()):
        """Lluvia, de 0 a 1: llueve((0, 0.7)); o que los coja a la vista, llueve(("p40", 0.0), ("p46", 0.8)). La gente y las cosas se van mojando desde la primera gota, menos `secos` (quien tiene techo o paraguas). `moja`: los
        materiales del suelo que se oscurecen y brillan. `salpica`: (x0, x1, y0, y1, z), dónde salpica, si no es en el suelo de alrededor. El cielo no lo toca: ob.cielo((0, "tarde"), (("p36", "p42"), "tarde lluviosa"))."""
        q = [(s.t(t), float(v)) for t, v in claves]; t = np.arange(s.total) / FPS; f = np.interp(t, *zip(*q)); o = CL.lluvia(s.esc, s.col("Clima"), float(f.max()), None, s.az, viento, salpica); s.quita.append(o); m = o.modifiers["Lluvia"]; ruta = f'modifiers["Lluvia"]["{next(x.identifier for x in m.node_group.interface.items_tree if x.name == "Intensidad")}"]'
        ac = bpy.data.actions.new("obra · lluvia"); ra, b = MV.canal(ac, o); ad = o.animation_data_create(); ad.action = ac; ad.action_slot = ra; MV.curva(b, ruta, 0, f); mo = 0.85 * np.maximum(np.clip(np.cumsum(f) / FPS / 6.0, 0, f.max()), f[0]); s.lluvia = (mo, {x.P.id if isinstance(x, Persona) else x for x in secos})
        for x in moja: CL.se_moja(bpy.data.materials[x] if isinstance(x, str) else x, [(float(t[k]), float(mo[k] / 0.85)) for k in range(0, s.total, 6)])
        return o

    def camara(s, puntos, foco=None): return CA.camara(s.esc, s.col("Camaras"), [(s.t(t), *q) for t, *q in puntos], s.total, foco=foco)

    def luz(s, quien, sitio, tam, color, *claves):
        """Una luz suave que acompaña a una persona, en `sitio` respecto a su cara. `claves`: (segundo, vatios)."""
        l = bpy.data.lights.new("Luz de cara", "AREA"); l.size = tam; l.color = lineal(color)[:3]; o = objeto("Luz de cara", l, s.col("Clima"), quien.foco); o.location = sitio; o.rotation_euler = (-Vector(sitio)).to_track_quat("-Z", "Y").to_euler(); CA.clave(l, "energy", [(s.t(t), v) for t, v in claves]); return o

    def cierra(s):
        E.apunta_pendientes(s.sal, s.bultos); turnos = [tuple(x) for x in s.acto.get("turnos") or []]; ahi = {q.P.id: q for q in s.gente}
        for q in s.gente:                                      # en una charla, sin decir a dónde miran, se miran
            if turnos and q.charla and not q.miradas and len(ahi) > 1: q.mira(*[(t, ahi[a], c) for t, a, c in AT.se_miran(q.P.id, turnos, {k: x.camino(0)[:2] for k, x in ahi.items()})])
            q.cierra()
        for e in (bpy.data.objects[k] for k in s.agarres if s.lluvia and k not in s.lluvia[1]):      # las cosas también se mojan
            e["estado_mojado"] = 0.0; ac = bpy.data.actions.new("obra · mojado · " + e.name) if not e.animation_data else None
            if ac: ra, b = MV.canal(ac, e); ad = e.animation_data_create(); ad.action = ac; ad.action_slot = ra; MV.curva(b, '["estado_mojado"]', 0, s.lluvia[0])
        s.esc["personajes"] = json.dumps({q.P.id: q.rig.name for q in s.gente}); s.esc["voz"] = json.dumps(s.acto.get("voz") or {})
        if s.cortes is None and not s.acto and not s.esc.camera and (van := [(q.trabajo, q.P.id) for q in s.gente if q.faena and q.trabajo]):      # trabajan, y nadie ha dicho los planos
            with EN.despejado(s.esc, EN.gente_de(s.esc), [*s.quita, *s.col("Trabajo").objects]) as libre: s.cortes = FA.planos(*van[0], s.esc.render.resolution_x / s.esc.render.resolution_y, van[1:], libre)
        if s.cortes is not None or s.acto and not s.esc.camera:
            G = EN.gente_de(s.esc)
            if s.cortes is None: s.avisos.append("no pide sus planos: se corta a quien habla")
            _, notas = EN.planos(s.esc, s.col("Camaras"), s.cortes if s.cortes is not None else EN.por_turnos(turnos, G, s.total), G, s.total, s.quita); s.avisos += notas; [print("  aviso:", x) for x in notas]
        MD.apunta_movidos(s.esc)
        s.esc.frame_set(1); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_as_mainfile(filepath=str(s.fichero), compress=True); print("OBRA", s.fichero)

    def apunta(s, dice="", mide=True):
        """Lo generado, a la memoria, con sus medidas; y un `informe.json` al lado del .blend. Se llama con la obra ya guardada."""
        abre = {}; seg = time.monotonic() - s.t0; med = MD.mide(s.esc, abre=abre) if mide and s.gente else {}; hace = {q.P.id: {"ordenes": [[v, {k: x for k, x in o.items() if isinstance(x, (int, float, str, dict))}] for v, o in q.pedidas], "gestos": [g[0] for g in q.gestos]} for q in s.gente}; quienes = E.cuentas([({**p, **hace[q["id"]]}, q) for p, q in s.pedidos], s.hizo, {}, med); inf = {"escena_id": s.nombre, "fotogramas": s.total, "segundos": round(seg, 1), "personajes": [{"id": q["id"], "tipo": q["tipo"], "cuerpo": V.huella(q["cuerpo"]), "seed": q["seed"], "capa": q["capa"]} for _, q in s.pedidos], "medidas": med, "nuevos": [], **({"trabajos": s.trabajos} if s.trabajos else {}), "avisos": s.avisos + [f"medido: {k} {f}" for k, m in med.items() for f in m["fallos"]]}
        if s.acto: EN.escribe(s.esc, abre, s.sal / "bocas.json", huella=s.acto.get("huella"), calla=s.calla)
        try:
            gid = E.apunta_escena(s.nombre, {"obra": s.nombre, "dice": dice, "personajes": [p for p, _ in s.pedidos]}, s.fichero, quienes, med, seg, [f"objeto§{n}" for _, n, _ in s.objetos if n], [f"bulto§{q}" for q, n, _ in s.objetos if not n], **E.sin_sucesos(s.trabajos)); [E.MM.no_sabe(q, n, s.nombre, gid) for q, n in dict.fromkeys(s.no_sabe)]; inf["generacion"] = gid; inf["nuevos"] = E.apunta_gente(quienes, s.nombre, gid)
            for q, n, m in {q: (q, n, m) for q, n, m in s.objetos if not n}.values(): x = E.MM.falta(q, s.nombre, V.limpio(m.get("categoria") or ""), m.get("tamano"), gid); x["toca"] and inf["avisos"].append(f"«{x['objeto']}» ya lo han pedido {x['veces']} escenas y no está modelado: toca hacerlo (python herramientas/memoria.py encargo {x['objeto']})")
        except (OSError, TimeoutError) as e: print("  aviso: no se ha podido apuntar en la memoria:", e)
        (s.sal / "informe.json").write_text(json.dumps(inf, indent=1, ensure_ascii=False, default=float), encoding="utf-8", newline="\n"); [print("MEDIDAS", k, json.dumps(m["medidas"]), "·", "; ".join(m["fallos"]) or "bien") for k, m in med.items()]


def renderiza(fichero, sal, fotos, ancho, muestras, motor, desde, hasta):
    bpy.ops.wm.open_mainfile(filepath=str(fichero)); esc = bpy.context.scene; r = esc.render; r.resolution_y = 2 * round(ancho * r.resolution_y / r.resolution_x / 2); r.resolution_x = 2 * round(ancho / 2); r.resolution_percentage = 100; r.image_settings.file_format = "PNG"
    if motor == "eevee": r.engine = "BLENDER_EEVEE_NEXT"; esc.eevee.taa_render_samples = muestras; esc.eevee.use_raytracing = True
    else: print("RENDER con", E.gpu(esc)); esc.cycles.samples = muestras; esc.cycles.adaptive_threshold = 0.05; esc.cycles.max_bounces = 4; esc.cycles.diffuse_bounces = 2; esc.cycles.glossy_bounces = 2; esc.cycles.transparent_max_bounces = 12; esc.cycles.use_light_tree = True
    if fotos:
        for k in fotos: t0 = time.monotonic(); esc.frame_set(k); r.filepath = str(sal / f"foto-{k:04d}.png"); bpy.ops.render.render(write_still=True); print(f"FOTO {k} {time.monotonic() - t0:.1f} s", flush=True)
        return
    d = sal / "fotogramas"; d.mkdir(exist_ok=True); esc.frame_start, esc.frame_end = desde or 1, hasta or esc.frame_end; r.filepath = str(d) + "/f"; r.use_overwrite = False; hay = len(list(d.glob("f*.png"))); t0 = time.monotonic(); bpy.ops.render.render(animation=True); s, n = time.monotonic() - t0, len(list(d.glob("f*.png")))
    try:
        if gid := json.loads((sal / "informe.json").read_text(encoding="utf-8")).get("generacion"): n > hay and E.MM.apunta("render", fichero.stem, {"de": esc.frame_start, "a": esc.frame_end, "ancho": ancho}, s, [f"fotogramas§{hay}"] * bool(hay), [f"fotogramas§{n - hay}"], en=fichero.stem, escena=gid, fotogramas=n - hay, por_fotograma=round(s / (n - hay), 2), muestras=muestras); E.foto(gid, d)
    except (OSError, TimeoutError, ValueError, RuntimeError) as e: print("  aviso: no se ha podido apuntar el render en la memoria:", e)
    video(sal, fichero.stem)


def video(sal, nombre): subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-pattern_type", "glob", "-i", str(sal / "fotogramas/f*.png"), "-c:v", "libx264", "-crf", "15", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(sal / f"{nombre}.mp4")], check=True, stdin=subprocess.DEVNULL); print("VIDEO", sal / f"{nombre}.mp4")


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; arg = lambda n, d=None: a[a.index(n) + 1] if n in a else d; g = Path(a[0]).resolve(); SAL = Path(a[1]).resolve(); SAL.mkdir(parents=True, exist_ok=True); F = SAL / f"{json.loads(Path(arg('--acto')).read_text(encoding='utf-8'))['escena_id'] if arg('--acto') else g.stem}.blend"
    if "--solo-render" not in a:
        ac = json.loads(Path(arg("--acto")).read_text(encoding="utf-8")) if arg("--acto") else {}; sys.path.insert(0, str(g.parent.parent)) if ac else None      # `from platos import …`: la carpeta del vídeo
        t0 = time.monotonic(); G = runpy.run_path(str(g)); LIB = Path(arg("--libreria", str(Path.home() / "estudio3d/libreria"))).expanduser().resolve(); LIB.mkdir(parents=True, exist_ok=True)
        ob = Obra(SAL, F.stem, ac.get("segundos") or G["SEGUNDOS"], ac.get("tamano") or G.get("TAMANO", (1080, 1920)), G.get("SEMILLA", 7), LIB, Path(arg("--piezas", str(Path.home() / "taller-3d/bajadas"))).expanduser().resolve(), "--sin-memoria" not in a, ac.get("idioma") or G.get("IDIOMA", ""), ac); G["haz"](ob); ob.cierra(); print(f"MONTADA en {time.monotonic() - t0:.1f} s"); ob.apunta(" ".join((G.get("__doc__") or "").split())[:160], "--sin-medir" not in a)
    fotos = [int(x) for x in arg("--foto", "").split(",") if x]
    if fotos or "--render" in a: renderiza(F, SAL, fotos, int(arg("--ancho", 720)), int(arg("--muestras", 48)), arg("--motor", "cycles"), int(arg("--desde", 0)), int(arg("--hasta", 0)))
    if "--sin-miniaturas" not in a and "--solo-render" not in a: E.miniaturas(F.stem, LIB)
