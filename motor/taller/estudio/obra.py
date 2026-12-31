"""Obra: con lo que se escribe el guion de una escena que cambia. Es lo que en el 2D hacen los platós y los actos: aquí un fichero de Python
por escena, que se escribe a partir del texto, llama a `generadores.py` y `cambios.py`, y se fotografía hasta que se entiende.

    blender -b --python motor/taller/estudio/obra.py -- <guion.py> <carpeta de salida>
            [--foto 1,90,180] [--render [--acepta "por qué"]] [--desde N --hasta N] [--ancho 720] [--muestras 48] [--motor cycles|eevee]
            [--sin-memoria] [--sin-medir] [--sin-miniaturas] [--acto <acto.json>]

El guion define `SEGUNDOS`, si quiere `TAMANO` (1080, 1920), `SEMILLA` e `IDIOMA` (el de lo que se dice: «es-MX»), y una función `haz(ob)`. Lo que se genera se apunta en la memoria de la fábrica
(herramientas/memoria.py), como en `escena.py`: la gente que salió vuelve a salir, y de la nueva queda la pregunta «¿guardar como personaje principal?».
Con `--render`, antes la revisa (revisor.py): si algo flota, se clava o se atraviesa, no se pinta. `--acepta`: quien la ha mirado la da por buena.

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
import agarrado as AD      # noqa: E402
import agarres as AG      # noqa: E402
import agua as AL      # noqa: E402
import asientos as AS      # noqa: E402
import cambios as CA      # noqa: E402
import clima as CL      # noqa: E402
import corros as CO      # noqa: E402
import encuadre as EN      # noqa: E402
import equilibrio as EQ      # noqa: E402
import escena as E      # noqa: E402
import faena as FA      # noqa: E402
import formatos      # noqa: E402, de herramientas/: actuacion.py la deja en el camino
import gotas as GO      # noqa: E402
import huellas as HU      # noqa: E402
import libreria as LB      # noqa: E402
import lugares as LU      # noqa: E402
import manejo as MJ      # noqa: E402
import marcha as MA      # noqa: E402
import medidas as MD      # noqa: E402
import movimiento as MV      # noqa: E402
import nube as NU      # noqa: E402
import objetos as OB      # noqa: E402
import paisaje as PJ      # noqa: E402
import parajes as PA      # noqa: E402
import pedido as PD      # noqa: E402
import reparto as RP      # noqa: E402
import retoques as RE      # noqa: E402
import ribera as RB      # noqa: E402
import trabajos as TR      # noqa: E402
import variacion as V      # noqa: E402
from comun import coleccion, lineal, objeto      # noqa: E402

FPS = CA.FPS


class Persona:
    """Alguien de la librería, puesto en la escena, al que se le dan indicaciones: qué hace (`mueve`), a dónde mira (`mira`), qué cara pone
    (`siente`), qué dice (`dice`) y qué hace con las manos (`gesto`). Se guardan, y al cerrar la obra se convierten en claves. Segundos."""
    def __init__(s, ob, P):
        s.ob, s.P, s.rig, s.alto = ob, P, P.rig, P.alto; s.mandos = P.cosas["Cara_mandos"]; s.foco = objeto("Foco de " + P.id, None, ob.col("Camaras")); s.cuerpo = MV.Cuerpo.de(s.rig); s.suelo = HU.Blando(lambda x, y: ob.pisa(0, x, y), lambda x, y: None if P.sobre else ob.que_pisa and ob.que_pisa(x, y), s.cuerpo); s.en_agua = ob.sitio is not None; s.manos = None; s.con, s.jefe = (), None; s.miradas, s.gestos, s.caras, s.dichos, s.sueltos, s.en_mano, s.plan = [], [], [], [], [], [], None; s.atento = s.faena = None; P.sobre = P.apoyo = P.objeto = None; s.de_la_voz, s.charla = False, True
        for l in "LR": s.rig.pose.bones["thigh_parent." + l]["IK_Stretch"] = 0.0      # las piernas no son de goma
        s.mueve([("espera", {})])

    def mueve(s, ordenes, sitio=(0, 0), giro=0.0, suelo=None, en_marcha=False, sigue=False):
        """`ordenes`: [("camina", {"a": (x, y)}), ("espera", {"seg": 1}), ("corre", {"metros": 6, "animo": "alegre"})…] (movimiento.py). `suelo(t, x, y)`:
        la altura que pisa. `en_marcha`: el plano empieza con la persona ya andando; `sigue`: acaba sin que se pare. En vez de `seg`, `hasta`: el segundo en que acaba
        esa orden, o la palabra ("p14"); con `a`, ajusta el paso para estar allí a esa hora."""
        ordenes = [(v, {**o, **({"hasta": s.ob.t(o["hasta"])} if "hasta" in o else {})}) for v, o in MV.lee(ordenes)]
        if any(v == "sienta" and o.get("en") is not None for v, o in ordenes): s.mueve([("espera", {})], sitio, giro, suelo); return s.hace(*ordenes, sitio=sitio, giro=giro)      # en una silla de la obra: {"en": silla}
        s.suelo = suelo or s.suelo; s.pedidas = ordenes; s.plan = Q = MV.plan(ordenes, s.cuerpo, sitio, giro, en_marcha, sigue, s.ob.total / FPS, semilla=MV.semilla_de(s.P.id)); a = slice(Q["n0"], Q["n0"] + Q["N"]); p = Q["p"][a]; z = MV.alisa(np.array([s.suelo(i / FPS, *q) for i, q in enumerate(p)], float), 3); s.sitios = np.c_[p, z]; s.rumbo = Q["h"][a]; s.cuando = dict((i, t) for i, t in Q["marcas"]); return s

    def hace(s, *ordenes, lleva=None, sitio=None, giro=None, mano=None, animo=None, en=None):
        """Coger, llevar, llenar, dar y dejar cosas, y andar entre medias: nina.hace({"coge": "cubo"}, {"llena": "cubo", "en": "mar"}, {"da": "cubo", "a": padre}) (ESCENAS.md § Coger, llevar y dar). `lleva`: lo que ya trae al empezar
        («caja», {"que": "saco", "modo": "hombro"}). `sitio` y `giro`, dónde empieza; `en`, si es un sitio con nombre («muelle», «orilla»). Lo de todos se calcula a la vez, al cerrar."""
        suyo = lambda x: x.P.id if isinstance(x, Persona) else x.name if isinstance(x, bpy.types.Object) else x
        q = [{k: suyo(x) for k, x in o.items()} if isinstance(o, dict) else (o[0], {k: suyo(x) for k, x in o[1].items()}) if isinstance(o, (tuple, list)) and len(o) == 2 and isinstance(o[1], dict) else o for o in ordenes]; MJ.lee(q); s.manos = dict(hace=q, lleva=lleva, mano=mano, animo=animo, en=en, pos=None if sitio is None else [float(v) for v in sitio[:2]], giro=giro); return s

    def trabaja(s, que="", suelo=None, con=(), **campos):
        """Un trabajo, con una frase o con campos (ESCENAS.md): regi.trabaja("cava un hoyo hondo en tierra húmeda, cansado, y deja el montón a su izquierda"). La herramienta, cómo la coge, las paladas, el hoyo y el montón
        salen de ahí. Lo hace donde esté (`mueve([("espera", {})], sitio, giro)`) y durante todo el plano. `suelo`: el objeto que pisa; si no se dice, el que se llame «Suelo». `con`: quienes abren lo mismo con él, luis.trabaja("abre una zanja de
        tres metros", con=[ana]): se ponen solos a su lado."""
        s.con = tuple([con] if isinstance(con, Persona) else con); [setattr(q, "jefe", s) for q in s.con]; s.faena = (que, campos, suelo); return s

    def sube_a(s, cosa, **campos):
        """De pie sobre algo que se mueve: ana.sube_a("tabla de surf"), luis.sube_a(lancha), leo.sube_a("monopatín", vel=3, hacia="izquierda") (ESCENAS.md § De pie en algo que se mueve). `cosa`: lo que se haya puesto con `pon` o `flota`, o su nombre, y sale sola. Los pies van clavados
        a ella y el cuerpo compensa. En una tabla de surf, con su ola: hace falta `ob.mar`. Por el suelo, desde donde esté (`mueve`)."""
        ob, av = s.ob, []; e = cosa if isinstance(cosa, bpy.types.Object) else None; que = str(e.get("que") or e.name) if e else str(cosa); D = EQ.lee({"que": que, **campos}, av, s.P.id); mar = next((A for A in ob.parajes if A.clase == "mar"), None)
        if D["sobre"] == "ola" and (not mar or float(mar.D["ola"]) < 0.15): av.append(f"{s.P.id}: aquí no hay ola que surfear; va de pie en la tabla, que se deja llevar"); D = {**D, "sobre": "agua" if ob.parajes else "suelo", "vel": 0.6}
        if D["sobre"] == "agua" and not ob.parajes: raise ValueError(f"{s.P.id}: para ir en «{que}» hace falta agua: ob.mar(…), ob.rio(…) o ob.lugar(…), antes")
        if e is None: e = ob.flota(que, velocidad=float(D.get("vel") or 0)) if D["sobre"] == "agua" else ob.pon(que, (0, 0), cartel=False)
        ob.avisos += av; [print("  aviso:", x) for x in av]; s.P.sobre = {**D, "objeto": e.name, "puesto": sum(bool(q.P.sobre) and q.P.sobre["objeto"] == e.name for q in ob.gente)}; return s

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

    def gesto(s, nombre, t, dura=1.6, a=None, **como):
        """gesto("saluda", 1.0); gesto("gesticula", "p4", 2.5, fuerza=0.6, mano="izquierda"). `a`: el punto que señala. Los de una conversación, y qué se les puede decir, en conversa.py. `en`: la mesa o el mostrador en que se apoya (lo que devuelve `ob.pon`, su nombre o una altura)."""
        en = como.get("en"); en = bpy.data.objects.get(en) if isinstance(en, str) else en
        if en is not None and not isinstance(en, (int, float)): como["en"] = float(en.location.z + (en["mide"][2] if en.get("mide") else en.dimensions.z / 2))
        s.gestos.append((nombre, s.ob.t(t), dura, *([{**como, "a": a} if como else a] if como or a is not None else []))); return s

    def lleva(s, cosa, mano="derecha", delante=0.34, baja=None, grosor=None, hasta=None, inclina=(), por=None, margen=None, pulgar=None):
        """Algo en la mano, de pie o andando: viejo.lleva(paraguas, baja=0.25). `cosa`: lo que devuelve `ob.pon`, o un objeto hecho con formas.py. Se mide y se coge como pida su forma (agarrado.py), por su origen o por donde diga `por`: (x, y, z), en sus ejes, o con palabras: «arriba», «abajo», «el lado», «la esquina». `mano`: también «las dos», una a cada lado: una hoja, un cuadro.
        Lo plano se coge por el margen: los dedos no entran más de `margen` metros (0,016), para no tapar lo impreso; y el pulgar va por la cara de `pulgar`: «delante» (la que ve quien está enfrente) o «detrás».
        Va a un sitio fijo del cuerpo: `delante` y `baja` son metros desde el hombro, para alguien de 1,70 (0,34 y 0,42; sentado, si se le dice `baja`, cuenta desde donde tendría el hombro de pie). **La mano va con la cosa**: si la cosa gira (sus claves de giro) o se `inclina` [(cuándo, grados)…], que es como se vierte, gira la muñeca con ella.
        `hasta`: cuándo lo suelta; lo que haga después (volar, caer) se le dice con sus claves, en los ejes de la mano. `grosor`: solo cuenta en lo que no tiene malla que medir."""
        dos = "dos" in V.limpio(mano).split("_") or V.limpio(mano) == "ambas"
        for l in "RL" if dos else ("L",) if V.limpio(mano).startswith("izq") else ("R",): s.en_mano.append((cosa, l, dict(p=por if por is not None else s.ob.agarres.get(cosa.name, (0, 0, 0)), delante=delante, baja=baja, grosor=grosor, margen=margen, pulgar=pulgar, dos=dos or None, inclina=[(s.ob.t(t), g) for t, g in inclina], hasta=None if hasta is None else s.ob.t(hasta))))
        return s

    def mando(s, nombre, *claves):
        """Un músculo de la cara a mano, que se suma a lo demás: mando("browInnerUp", (0, 0), (2, 0.8)). Sin lado, los dos."""
        t, v = zip(*claves); t = [s.ob.t(x) for x in t]; x = np.interp(np.arange(s.ob.total) / FPS, t, v); s.sueltos += [(q, x) for q in ([nombre] if nombre in s.mandos else [nombre + "Left", nombre + "Right"])]; return s

    def cierra(s):
        su = {}
        for q, x in s.sueltos: su[q] = su.get(q, 0) + x
        D = getattr(s, "trabajo", None) if s.jefe else None
        if s.faena and not s.jefe:                             # lo que hace con las manos sale de su frase; el suelo se abre de verdad
            que, campos, suelo = s.faena; animo = lambda q: (q.faena[1].get("animo") if q.faena else None); D, av, pend = FA.de_indicacion(que, campos, s.rig, s.sitios[0], float(s.rumbo[0]), s.ob.total / FPS, suelo, MV.semilla_de(s.P.id), [q["de"] for q in s.ob.cortes if q["de"] > 0] if s.ob.cortes is not None else next(([f0 / FPS for f0, *_ in q.trabajo.partes[1:]] for q in s.ob.gente if q is not s and getattr(q, "trabajo", None)), None), E.aprobados() if s.ob.mira else None, [(q.rig, animo(q), MV.semilla_de(q.P.id)) for q in s.con], s.ob.altura, s.ob.calidad, pisa=s.ob.que_pisa); [setattr(q, "trabajo", d) for q, d in zip(s.con, D.otros if D else ())]; s.ob.avisos += (a := [f"{s.P.id}: {x}" for x in av]); [print("  aviso:", x) for x in a]; s.ob.no_sabe += pend; s.trabajo = D
        if D and not s.caras: s.caras = FA.caras(D)
        talle = FA.Talle.de(s.rig) if s.en_mano else None; suyas = AD.en_sus_manos(s.P, s.en_mano, s.ob.total, talle, s.gestos, AT.palabras_de(s.dichos)); suyas += AD.las_que_reposan(s.P, s.plan if D is None else None, s.gestos, s.ob.total, talle, {x[1] for x in s.en_mano} | set(MJ.ocupadas(s.ob.manejo, s.P.id) if s.manos is not None else ()))
        s.info = i = AT.interpreta(s.P.id, s.rig, s.mandos, s.ob.total, s.plan, s.cuerpo, s.suelo, s.miradas, s.gestos, s.caras, s.dichos, su, idioma=s.ob.idioma, cortes=[q["de"] for q in s.ob.cortes or ()], faena=D, manejo=s.ob.manejo if s.manos is not None else None, lleva={x[1] for x in s.en_mano}, apoyo=EQ.sube(s.P.apoyo, s.rig) if s.P.apoyo else None, sostiene=suyas); i["avisos"] += [x for q in suyas for x in q.avisos]; s.ob.avisos += (a := [f"{s.P.id}: {x}" for x in i["avisos"]]); [print("  aviso:", x) for x in a]; b = s._foco(); [MV.curva(b, "location", e, i["raiz"][:, e] + [0, 0, s.alto * 0.93][e]) for e in range(3)]
        if s.manos is not None: MJ.monta(s.ob.manejo, s.P.id, s.rig, s.P.cosas, i["bolsa"])
        for x in suyas: x.monta(i)
        if s.ob.lluvia and s.P.id not in s.ob.lluvia[1] and not any(c.data_path == '["estado_mojado"]' for c in i["bolsa"].fcurves): MV.curva(i["bolsa"], '["estado_mojado"]', 0, np.maximum(s.ob.lluvia[0], float(s.rig["estado_mojado"])))
        if s.atento:                                           # entra y sale en medio segundo
            c, cl, cu = s.atento; t = np.arange(s.ob.total) / FPS; x = np.zeros(s.ob.total)
            for t0, v in cl: p = MV.suave(t0, t0 + 0.5, t); x = x * (1 - p) + v * p
            MV.curva(i["bolsa"], f'pose.bones["head"].constraints["{c.name}"].influence', 0, cu * x, "head")

    def _abre(s):
        """La herramienta, el hoyo, el montón y los terrones. Cuando el suelo ya está puesto: con agua, lo pone ella."""
        D = getattr(s, "trabajo", None)
        if not D: return
        ind = LB.indice(s.ob.lib); D.suelo = D.suelo or (E.suelo_del(SimpleNamespace(suelo_del_agua=True), s.sitios[0]) if s.ob.sitio else FA.suelo_de(s.sitios[0])); s.obra = FA.monta(D, s.rig, s.P.cosas, lambda n, *a: E.del_catalogo(n, ind, *a), s.ob.col("Trabajo"), s.P.id, s.info["bolsa"]); s.ob.trabajos[s.P.id] = FA.dicho(D); getattr(D, "falta", None) and (s.ob.objetos.append((D.falta, None, {})), s.ob.avisos.append(f"{s.P.id}: «{D.falta}» aún no está modelado: lo que desentierra es su bulto rayado")); D.W["plantilla"] and print(f"MEMORIA trabajo «{D.W['plantilla']}», ya validado"); print("TRABAJA", s.P.id, json.dumps(D.cuentas, ensure_ascii=False))

    def _foco(s): ac = bpy.data.actions.new("obra · foco · " + s.P.id); ra, b = MV.canal(ac, s.foco); ad = s.foco.animation_data_create(); ad.action = ac; ad.action_slot = ra; return b


class Cara(tuple): de_la_voz = True      # una expresión que viene del guion del vídeo: se quita si el acto pide otra


class Obra:
    def __init__(s, sal, nombre, segundos, tam, semilla, lib, piezas, mira=True, idioma="", acto=None):
        s.acto, s.cortes, s.quita, s.avisos, s.calla, s.objetos, s.bultos, s.no_sabe, s.trabajos, s.agarres, s.lluvia, s.agua = acto or {}, None, [], [], [], [], [], [], {}, {}, None, None; s.parajes, s.sitio, s.manejo, s.maquinas, s.dejado, s.calidad, s.calle = [], None, None, [], [], "normal", None; s.asientos, s.asientos_ = {}, {}; s.terreno, s.flotan, s.informe_lugar, s.corros_, s.descrito = None, [], None, {}, []; s.que_pisa, s.pasos, s.cruzan = None, [], False; s.gentio, s.ocupado = None, []; s.gente, s.idioma, s.tapados = [], idioma, []; s.nombre, s.t0, s.pedidos, s.hizo, s.mira = nombre, time.monotonic(), [], {}, mira; s.sal, s.lib, s.piezas, s.total, s.az = sal, lib, piezas, int(round(segundos * FPS)), np.random.default_rng(semilla); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; s.fichero = sal / f"{nombre}.blend"; s.esc = bpy.context.scene; bpy.ops.wm.save_as_mainfile(filepath=str(s.fichero)); s.esc.frame_start, s.esc.frame_end = 1, s.total
        s.quienes = RP.Reparto(E.base, sal.parent / "reparto.json", nombre, E.MM.DeEscena(nombre, lib) if mira else None, s.acto.get("principales")); E.salida(s.esc, {"salida": {"resolucion": "x".join(map(str, tam))}}, segundos, [], False); E.lo_aprendido(mira)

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
        quien = {**({"descripcion": quien} if isinstance(quien, str) else quien), **lleva}; av = []; q = s.quienes.quien(quien, av, nombre); s.quienes.guarda(); [print("  aviso:", x) for x in av]; hizo = {}; b = E.fabrica([(q["cuerpo"], q["capa"], [], False)], s.lib, s.piezas, hizo)[0]; [s.hizo.setdefault(h, x) for h, x in hizo.items()]; s.pedidos.append((quien, q)); P = SimpleNamespace(id=q["id"], capa=q["capa"], blend=b, sitio=(0, 0, 0), giro=0.0, estado={}); E.reparto([P], s.col("Reparto"), s.total, s.tapados); q = Persona(s, P); s.gente.append(q)
        if suyo:
            habla = suyo.get("habla", True) if habla is None else habla; di = suyo.get("dice") if habla is True else [w for w in s.acto["palabras"] if any(s.t(a) - 1e-3 <= w["ini"] < s.t(b) for a, b in habla or ())]
            q.de_la_voz = True; q.dichos = [(0.0, di)] if di else []; s.calla += [q.P.id] * bool(suyo.get("dice") and not di); q.caras = [Cara(x) for x in suyo.get("expresion") or []]
        return q

    # ---- el agua, las máquinas y una frase entera
    def pisa(s, t, x, y): return s.sitio.alto(x, y) if s.sitio else float(s.terreno(x, y)) if s.terreno else 0.0      # la altura del suelo: la del sitio con agua o la del que se haya descrito

    @property
    def altura(s): return s.terreno and np.vectorize(s.terreno, otypes=[float]) if s.sitio is None else lambda x, y: s.sitio.suelo(np.asarray(x, float), np.asarray(y, float))

    def rio(s, que="arroyo", libre=(), alto=None, **campos):
        """Un sitio con agua: ob.rio("arroyo", hasta="rodilla"), ob.rio("cascada", ancho=4), ob.rio("inundacion", hasta="tobillo", segundos=8) (las clases y los campos, en ESCENAS.md § El agua). Va antes que la gente, que ya pisa su suelo.
        `libre`: círculos (x, y, radio) por donde va a pasar alguien, sin piedras. Devuelve el sitio: `.alto(x, y)`, `.honda(x, y)` y `.sitio("otra orilla", (x, y))`."""
        return s._paraje({"agua": {"tipo": que, **campos}}, libre, alto)

    def mar(s, estado="rizada", libre=(), alto=None, **campos):
        """El mar, al fondo: ob.mar("temporal", situacion="rocas", muelle=True), ob.mar("calma", barcas=2) (ESCENAS.md § El mar). Como `rio`."""
        return s._paraje({"mar": {"estado": estado, **campos}}, libre, alto)

    def _paraje(s, J, libre, alto):
        av = []; D = PA.lee(J, av)[0]; s.avisos += av; [print("  aviso:", x) for x in av]; suyo = PA.trae_suelo(D); alto = alto or max((q.alto for q in s.gente), default=1.7)
        if suyo and s.sitio: raise ValueError(f"«{D['tipo']}»: esta obra ya tiene un sitio con agua, y cada uno trae su suelo")
        P = PA.prepara(D, MV.semilla_de(s.nombre) + 7 * len(s.parajes), libre, D.get("calidad") or s.calidad, alto, None if suyo else (lambda x, y: s.pisa(0, x, y))); s.parajes.append(P); s.sitio = P if suyo else s.sitio
        if suyo: s.que_pisa = HU.que_se_pisa(None, P=P, de_que=RB.de_que)
        return P

    def lugar(s, como="", libre=(), alto=None, **campos):
        """Cómo es el sitio, con palabras: ob.lugar("una cala con palmeras altas, tres chozas a la derecha y montañas al fondo"), o con los campos de `escenario` (ESCENAS.md § El sitio): ob.lugar(suelo="nieve", plantas=["pinos"]). Pone su agua, su suelo, lo que crece, lo construido y las cosas que
        nombre. Va antes que la gente, que ya pisa su suelo; `libre`: círculos (x, y, radio) por donde va a pasar. El cielo se pide aparte."""
        av = []; J = {"escenario": {**({"descripcion": como} if como else {}), **campos}, "objetos": []}; D = LU.lee(J, av); s.avisos += av; [print("  aviso:", x) for x in av]; return s._lugar(J, D, libre, alto)

    def _lugar(s, J, D, libre=(), alto=None, mirada=()):
        """Un sitio ya leído (lugares.py), montado como en `escena.py`."""
        for k in ("mar", "agua"):
            for x in J[k] if isinstance(J.get(k), list) else [J[k]] if J.get(k) else []:
                if not (s.sitio and PA.trae_suelo(PA.lee({k: x}, [])[0])): su = V.limpio((J.get("superficie") or {}).get("tipo") or ""); s._paraje({k: {**({"tipo" if k == "agua" else "estado": x} if isinstance(x, str) else x if isinstance(x, dict) else {}), **({"alrededor": E.SUPERFICIE.get(su, su)} if su and k == "agua" else {})} or True}, libre, alto)
        su = J.get("superficie") or {}; ts = V.limpio(su.get("tipo") or "tierra"); ts = E.SUPERFICIE.get(ts, ts)
        A_, sem = s.sitio, MV.semilla_de(s.nombre); mar = bool(A_ and A_.clase == "mar" and A_.otra is None); S = SimpleNamespace(az=s.az, id=s.nombre, ind=LB.indice(s.lib), sin_hierba=[], nevado=ts == "nieve", que_suelo=ts, sitios=E.Sitios(), llano=[tuple(map(float, c)) for c in libre] or [(0.0, 0.0, 2.4)], parajes=s.parajes, honda=(lambda x, y: float(A_.honda(x, y))) if A_ else None, alto=lambda x, y: s.pisa(0, x, y), mirada=mirada); S.sitios.c += list(S.llano); s.que_pisa = HU.que_se_pisa(ts, float(su.get("charcos") or 0), float(su.get("barro_en_piso") or 0), A_, RB.de_que)
        if D and not (mar and A_.D["situacion"] == "abierto"):
            if not A_ and not LU.calle(D): S.camino = PJ.camino(D, S)
            plan = PJ.piensa(D, S, sem, mar); s.descrito.append((D, plan, mar))
            if not A_: s.terreno = CL.suelo(s.col("Escenario"), ts if ts in CL.SUELOS else "tierra", float(su.get("charcos") or 0), float(su.get("barro_en_piso") or 0), 0.0, s.az, S.llano + list(S.sitios.c), PJ.relieve(D, sem), camino=getattr(S, "camino", None))[1]
            if not A_ and LU.calle(D):                          # una calle, con sus aceras: más altas que la calzada, y se pisan
                S.alto = s.terreno; PJ.aceras(D, s.col("Escenario"), S); s.terreno, s.calle = S.alto, S.calle; m = s.calle["medio"] + 0.30
                if s.calle["alta"] and "poste" in S.ind: [s.pon("poste", (a * m, y), -90 * a, nombre=f"farola_{i + 1}", cartel=False) for i, (a, y) in enumerate(((-1, 5.5), (1, 15.0), (-1, 25.0), (1, 36.0)))]
            s.quita += PJ.monta(D, plan, s.col("Escenario"), S, sem, mar, E.enlazada, ts == "hierba" and not A_); s.informe_lugar = PJ.dicho(D, plan, s.avisos)
            if ts == "nieve": CL.nieva_en(s.col("Escenario"))
        r = {}
        for i, o in enumerate(PD.una_a_una(J.get("objetos") or [], s.avisos)):
            que, n = o.get("asset") or o["objeto_id"], o["objeto_id"]; mas = {k: o[k] for k in ("tamano", "categoria") if o.get(k)}; p = o.get("posicion")
            if E.va_al_agua(o, [A.D for A in s.parajes], S): r[n] = s.flota(que, p, float(o.get("velocidad") or 0), o.get("rumbo"), n, **mas); continue
            r[n] = e = s.pon(que, (0, 0), float(o.get("rotacion_z") or 0), nombre=n, cartel=not o.get("_lleva"), **mas); ra = 0.5 * float(np.hypot(*list(e["mide"])[:2]))
            if o.get("_lleva"): continue
            x, y = (float(v) for v in p[:2]) if p else E.donde_va(o, i, ra, float(e["mide"][2]), S); S.sitios.c.append((x, y, ra)); e.location = (x, y, s.pisa(0, x, y))
        s.ocupado += S.sitios.c; return r

    def flota(s, que, sitio=None, velocidad=0.0, rumbo=None, nombre=None, **mas):
        """Algo que flota en el agua que ya hay: lancha = ob.flota("lancha", velocidad=4), ob.flota("barco", (12, 30), rumbo=180). Sube, cabecea y se balancea con lo que tiene debajo, y deja estela. Sin `sitio`, donde le cubra. Devuelve su Empty."""
        if not s.parajes: raise ValueError(f"«{que}» no tiene dónde flotar: ob.mar(…), ob.rio(…) o ob.lugar(…), antes")
        e = s.pon(que, (0, 0), nombre=nombre, cartel=False, **mas); s.flotan.append((e, sitio, float(velocidad or 0), rumbo)); return e

    def corros(s, *gente, centro=(0.0, 0.0), mira=None, charlan=False):
        """La gente que está sin hacer nada en particular: ob.corros(ana, eva, luz, leo, sol, mira=surfista). Se juntan de dos en dos o de tres en tres y charlan; si son bastantes, alguien pasea y alguien mira: a otra persona, a una cosa de `pon` o a un punto;
        sin decirlo, al agua que haya (corros.py). Con `charlan`, charlan todos. Aquí se les da su sitio y lo que hacen: a quien ya tenga algo que hacer, que no se le pase."""
        gente = [q for x in gente for q in (x if isinstance(x, (list, tuple)) else [x])]; A_ = s.sitio; seco = lambda x, y, r: A_ is None or bool(A_.seco(x, y) and A_.seco(x, y + 0.6 * r)); T = s.total / FPS; hay = E.Sitios(); hay.c += [(float(q.sitios[0][0]), float(q.sitios[0][1]), 0.8) for q in s.gente if q not in gente] + [(*e.location[:2], 0.5 * float(np.hypot(*list(e.get("mide") or (1, 1, 1))[:2]))) for n in s.agarres if (e := bpy.data.objects.get(n)) and not any(e is x[0] for x in s.flotan)]
        def busca(x, y, r):
            q = (x, y) if hay.libre(x, y, r) and seco(x, y, r) else hay.busca(x, y, r, 7.0, lambda u, v: seco(u, v, r))
            if not (hay.libre(*q, r) and seco(*q, r)): return None
            hay.c.append((*q, r)); return q
        z = (mira.P.id, *map(float, mira.camino(0)[:2]), 1.2) if isinstance(mira, Persona) else tuple(float(v) for v in (*mira.location[:2], mira.location[2] + 0.8)) if isinstance(mira, bpy.types.Object) else mira if mira is not None else A_.mira("mar" if A_.clase == "mar" else "agua", centro) if A_ else None
        D = CO.reparte([q.P.id for q in gente], np.random.default_rng(MV.semilla_de(s.nombre) + 23 + len(s.corros_)), T, 7.5 if s.esc.render.resolution_x >= s.esc.render.resolution_y else 3.3, centro, busca, lambda x, y, r: hay.libre(x, y, r) and (A_ is None or float(A_.honda(x, y)) < 0.03), z, charlan); ahi = {q.P.id: q for q in s.gente}
        for q in gente:
            d = D[q.P.id]; x, y = d["sitio"]; h = MV._hacia(d["giro"]); L = CO.PASO * T / 2; pasea = d["papel"] == "pasea"; q.mueve([("pasea", {"seg": T})] if pasea else [("espera", {"seg": T})], (x - h[0] * L, y - h[1] * L) if pasea else (x, y), d["giro"], en_marcha=pasea, sigue=pasea); [q.gesto(*g) for g in d["gestos"]]; q.corro = d["corro"]
        for q in gente: q.mira(*[(t, ahi[a] if a in ahi else a, *c) for t, a, *c in D[q.P.id]["mira"]])
        s.corros_.update({k: {**d, "corro": None if d["corro"] is None else (len(s.corros_), d["corro"])} for k, d in D.items()}); return s

    def andan(s, *gente, verbo="pasea", centro=(0.0, 0.0), giro=0.0, animo=None):
        """Van andando todo el plano: ob.andan(ana, luis), ob.andan(leo, verbo="corre", giro=30). Si son varios, juntos, al paso del más lento y mirándose de vez en cuando. `centro`: por dónde pasan a mitad del plano."""
        if verbo not in MV.VELOCIDAD: raise ValueError(f"«{verbo}» no es una manera de andar; hay: {', '.join(MV.VELOCIDAD)}")
        T = s.total / FPS; az = np.random.default_rng(MV.semilla_de(s.nombre + gente[0].P.id) + 41); van = CO.juntos(len(gente), giro, az) if len(gente) > 1 else [(0.0, 0.0)]; v = min(MV.vel_de(verbo, animo, q.cuerpo.k) for q in gente); h = np.array(MV._hacia(giro + MV.RUMBO.get(verbo, 0))) * v * T / 2; ahi = {q.P.id: q for q in s.gente}; mira = CO.se_ojean([q.P.id for q in gente], az, T) if len(gente) > 1 else {}
        for q, p in zip(gente, van):
            q.mueve([(verbo, {"seg": T, "vel": v, **({"animo": animo} if animo else {})})], (float(centro[0] + p[0] - h[0]), float(centro[1] + p[1] - h[1])), giro, en_marcha=True, sigue=True); q.anda = True
            if mira.get(q.P.id) and not q.miradas: q.mira(*[(t, ahi.get(a, a), *c) for t, a, *c in mira[q.P.id]])
        return gente

    def multitud(s, cantidad=30, descripcion=None, **campos):
        """Mucha gente detrás de los personajes: ob.multitud(40, "turistas"), ob.multitud(60, ropa="invierno"), ob.multitud(24, zona=[-8, 8, 1.4, 3.8]) (los campos, los de `multitud` en ESCENAS.md). Se mece, pero no anda. Se coloca al cerrar, cuando ya se sabe lo que ve cada plano."""
        s.gentio = {"activa": True, "cantidad": int(cantidad), **({"descripcion": descripcion} if descripcion else {}), **campos}

    def _gentio(s):
        A_ = s.sitio; arq, bano = E.de_fondo(s.gentio, s.avisos); r = s.esc.render; S = SimpleNamespace(techo=None, sitios=E.Sitios(), parajes=[A_] if A_ else [], honda=(lambda x, y: float(A_.honda(x, y))) if A_ else None, calle=s.calle, alto=lambda x, y: s.pisa(0, x, y), pisa=s.que_pisa)
        S.sitios.c += s.ocupado + [(*e.location[:2], 0.5 * float(np.hypot(*list(e.get("mide") or (1, 1, 1))[:2]))) for n in s.agarres if (e := bpy.data.objects.get(n))]; E.multitud({"multitud": s.gentio, "maquinas": s.maquinas}, s.lib, E.fabrica(arq, s.lib, s.piezas), s.col("Reparto"), S, s.avisos, {}, {"mojado": 0.6} if s.lluvia else {}, *E.se_ve(s.esc, [q.P for q in s.gente], s.total, r.resolution_x / r.resolution_y), bano)

    def maquina(s, que="excavadora", trabajo="abre una zanja", sitio=(0.0, 0.0), giro=0.0, suelo=None):
        """Una máquina que trabaja sola: ob.maquina("excavadora", "abre una zanja de cuatro metros en tierra seca", (1, 3), 20)."""
        k = next((k for k in E.MAQUINAS if k in V.limpio(que)), None)
        if not k: raise ValueError(f"«{que}»: no sé moverla; sé: {', '.join(E.MAQUINAS)}")
        W = TR.lee(trabajo, {"herramienta": k}, MV.semilla_de(f"{s.nombre}·{k}{len(s.maquinas)}"), aprobado=E.aprobados() if s.mira else None); s.avisos += [f"{k}: {x}" for x in W["avisos"]]; s.no_sabe += W["pendientes"]; m = SimpleNamespace(id=f"{k}_{len(s.maquinas) + 1}" if s.maquinas else k, que=k, W=W, sitio=(float(sitio[0]), float(sitio[1]), s.pisa(0, *sitio[:2])), giro=float(giro), suelo=suelo, D=None); s.maquinas.append(m); return m

    def deja(s, que, sitio, giro=0.0, nombre=None, **mas):
        """Una cosa que alguien va a coger (`hace`): ob.deja("cubo", (0.6, -0.4)). Sin esto, quien la coge la encuentra cerca."""
        s.dejado.append({"objeto_id": nombre or que, "nombre": nombre or que, "asset": que, "posicion": [float(v) for v in (*sitio, 0.0)[:3]], "rotacion_z": float(giro), **mas}); return nombre or que

    def indica(s, frase, sitios=None, **quienes_):
        """La escena de una frase: ob.indica("Una niña coge un cubo con asa, lo llena en el mar y se lo da a su padre"). Pone el agua, la gente y lo que hace cada uno; el cielo y los planos se piden aparte (o salen solos). Quien ya está en la obra
        con ese nombre es quien lo hace; a los demás se les puede decir quién son: `indica("…", niña=lucia, padre=regi)`. `sitios`: {"niña": (x, y)}. Devuelve {nombre: Persona}."""
        av = []; J = PD.lee({"escena_id": s.nombre, "indicacion": frase}, av, nombres=[q.P.id for q in s.gente]); s.avisos += av; [print("  aviso:", x) for x in av]; s.no_sabe += [tuple(x) for x in J.pop("_pendientes", None) or []]; quienes_ = {V.limpio(k): q for k, q in quienes_.items()}; r = {}; libre = []
        fichas = {str(p["personaje_id"]): p for p in J.get("personajes") or [] if isinstance(p, dict)}; ya = lambda k, p: quienes_.get(V.limpio(k)) or next((q for q in s.gente if V.limpio(q.P.id) in (V.limpio(k), V.limpio(p.get("principal") or p.get("descripcion") or ""))), None)
        S = SimpleNamespace(alto=lambda x, y: s.pisa(0, x, y)); van = [SimpleNamespace(id=k, hace=p.get("hace") or [], pos=None, en=p.get("en"), sitio=(0.0, 0.0, 0.0), alto=(q := ya(k, p)) and q.alto or 1.7, trabajo=p.get("trabajo")) for k, p in fichas.items()]
        for J_ in ({"mar": J["mar"]} if J.get("mar") else None, *({"agua": x} for x in (J["agua"] if isinstance(J.get("agua"), list) else [J["agua"]] if J.get("agua") else []))):
            if J_: D = PA.lee(J_, [])[0]; libre = E.en_su_sitio(D, van, S) if PA.trae_suelo(D) else []; P = s._paraje(J_, libre, max((q.alto for q in van if q.hace), default=1.7)); PA.trae_suelo(D) and E.situa(P, D, van, s.avisos)
        solo_andan = {}                                        # «dos amigas pasean por un bosque»: andan todo el plano, y juntas
        for k, p in fichas.items(): p.get("animacion") in MV.VELOCIDAD and not (p.get("hace") or p.get("trabajo") or p.get("_sobre")) and solo_andan.setdefault((str(p.get("_grupo") or k), p["animacion"], p["animo"] if isinstance(p.get("animo"), str) else None), []).append(k)
        cruzan, por_ella = E.al_bordillo(van, LU.calle(J.get("_lugar")) if not s.sitio else None); libre = [*libre, *por_ella]; s.cruzan = s.cruzan or bool(cruzan)
        paso = SimpleNamespace(sitios=SimpleNamespace(c=[]), mirada=[]); por = [((sitios or {}).get(q[0]) or ((i - (len(solo_andan) - 1) / 2) * 2.6, 0.0), *k[1:], q) for i, (k, q) in enumerate(solo_andan.items())]; [E.deja_paso(paso, c, 0.0, v, s.total / FPS, 0.55 + 0.4 * (len(q) > 1)) for c, v, _, q in por]
        J["objetos"], cogen = E.suyas({"objetos": PD.una_a_una(J.get("objetos") or [], s.avisos)}, [SimpleNamespace(hace=p.get("hace") or [], lleva=p.get("lleva")) for p in fichas.values()]); s.dejado += cogen      # lo que alguien coge lo pone manejo.py, con su color
        sientan = [v for v in van if AS.primera(v.hace)[0]]    # quien se sienta: su silla, su mesa o su corro, y él en su sitio (escena.asienta)
        if sientan:
            Z = SimpleNamespace(id=s.nombre, sitios=E.Sitios(), llano=[], hierba_baja=[], calle=LU.calle(J.get("_lugar")) if not s.sitio else None, asientos=s.asientos, sentados=set(), alto=lambda x, y: s.pisa(0, x, y)); Z.sitios.c = [*libre, *paso.sitios.c]
            for v in sientan: v.hace, v.miradas, v.giro = [dict(o) if isinstance(o, dict) else o for o in v.hace], None, 0.0; v.pos = (sitios or {}).get(v.id); v.pos = [float(x) for x in v.pos[:2]] if v.pos else None
            E.asienta(sientan, J, LB.indice(s.lib), Z, None, s.avisos, {}, None, {}, s.total / FPS, (lambda x, y: bool(s.sitio.seco(x, y))) if s.sitio else None, bool((J.get("acto") or {}).get("turnos")), lambda os: {o["objeto_id"]: s.pon(o.get("asset") or o["objeto_id"], (*o["posicion"][:2], s.pisa(0, *o["posicion"][:2])), float(o.get("rotacion_z") or 0), float(o.get("escala", 1)), o["objeto_id"], **{k: o[k] for k in ("tamano", "categoria", "color") if o.get(k)}) for o in os})
            J["objetos"] = [o for o in J["objetos"] if not isinstance(o.get("posicion"), list)]; libre = Z.sitios.c
        cosas = s._lugar({**J, "mar": None, "agua": None}, J.get("_lugar"), [*libre, *paso.sitios.c], None, paso.mirada) if J.get("_lugar") or J.get("objetos") else {}
        for i, (k, p) in enumerate(fichas.items()):
            q = ya(k, p) or s.persona({"tipo_personaje": "fijo", "principal": p["principal"]} if p.get("principal") else {x: p[x] for x in ("descripcion", "ropa", "rasgos", "sexo") if p.get(x)} or {"descripcion": k}, k); r[k] = q; v = van[i]; x, y = (sitios or {}).get(k) or (v.sitio[:2] if s.sitio or v in cruzan or v in sientan else ((i - (len(van) - 1) / 2) * 1.7, 0.0)); q.mueve([("espera", {"seg": s.total / FPS})], (float(x), float(y)), float(p.get("rotacion_z", getattr(v, "giro", 0.0)))); v in sientan and v.miradas and setattr(q, "ojea", v.miradas); p.get("animo") and setattr(q, "de_frase", p["animo"])
        for c, v, a, q in por: s.andan(*[r[k] for k in q], verbo=v, centro=c, animo=a)
        for k, p in fichas.items():
            q = r[k]; w = p.get("trabajo"); [q.gesto(*g) for g in p.get("gestos") or []]; ex = p.get("expresion"); ex and q.siente(*([(0, ex)] if isinstance(ex, str) else map(tuple, ex))); so = p.get("_sobre"); so and q.sube_a(cosas.get(so["objeto"]) or so["que"], **{x: so[x] for x in ("vel", "hacia", "pie", "ola", "curva") if so.get(x)})
            for t, j in (J.get("acto") or {}).get("turnos") or []: j != k and j in r and q.mira((t, r[j]))      # hablan: mira al que habla
            if isinstance(w, dict) and w.get("con"): continue
            if w: w = dict(w) if isinstance(w, dict) else {"indicacion": w}; q.trabaja(w.pop("indicacion", ""), con=[r[j] for j, o in fichas.items() if isinstance(o.get("trabajo"), dict) and o["trabajo"].get("con") == k], **w)
            elif p.get("hace") or p.get("lleva") or any(k in map(str, o.values()) for z in fichas.values() for o in z.get("hace") or [] if isinstance(o, dict)): q.hace(*[{a: r[b].P.id if a in ("a", "con") and b in r else b for a, b in o.items()} if isinstance(o, dict) else o for o in p.get("hace") or []], lleva=p.get("lleva"), animo=p.get("animo"))
            for t, j, *c in getattr(q, "ojea", None) or () if not q.miradas and not p.get("mira") else (): q.mira((t, r.get(j), *c))
            if p.get("mira"): q.quiere_mirar = r.get(p["mira"], p["mira"])
        estan = [r[k] for k, p in fichas.items() if p.get("_grupo") and not (sitios or {}).get(k) and not any(p.get(x) for x in ("trabajo", "hace", "lleva", "_sobre", "gestos", "mira", "en", "ordenes", "animacion", "dice", "actuacion")) and r[k].manos is None and not r[k].jefe]
        if len(estan) > 1: s.corros(*estan, mira=next((q for q in r.values() if q.P.sobre or q.faena or q.manos), None), charlan=any(p.get("_charla") for p in fichas.values()))
        for m in J.get("maquinas") or []: s.maquina(m["que"], m["trabajo"])
        if J["multitud"].get("activa"): s.gentio = J["multitud"]
        return r

    def pon(s, que, sitio, giro=0.0, escala=1.0, nombre=None, **mas):
        """Una cosa de la librería (mesa, silla, carro, banca, semaforo… `libreria.py`), en (x, y) o (x, y, z), con el frente hacia la cámara y `giro` en grados. Devuelve su Empty: se
        mueve, y se le puede apuntar una cámara. Lo que no está sale como un bulto rayado y queda pedido: `tamano=(ancho, fondo, alto)` y `categoria` ayudan a quien lo modele."""
        ind = LB.indice(s.lib)
        if not ind: print("LIBRERÍA vacía: hago los objetos"); subprocess.run([bpy.app.binary_path, "-b", "--python-exit-code", "3", "--python", str(AQUI / "libreria.py"), "--", str(s.lib)], check=True, stdout=subprocess.DEVNULL, stdin=subprocess.DEVNULL); ind = LB.indice(s.lib)
        k = nombre or que; k = k if k not in bpy.data.objects else next(f"{k}_{i}" for i in range(2, 999) if f"{k}_{i}" not in bpy.data.objects); n = LB.busca(que, ind); x, y, z = (*sitio, 0.0)[:3]; cartel = mas.pop("cartel", True); tam, forma = E.tamano_de({"asset": que, **mas}); crece = None if n and ind[n].get("propio") else LU.planta(que)
        if crece: n = crece; c, q = PJ.suelta(crece, MV.semilla_de(f"{s.nombre}|{k}") % 99991, mas["tamano"][2] if mas.get("tamano") else None); tam = np.ptp(q, axis=0); ind = {**ind, n: {}}      # un árbol crece aquí (arboles.py), con sus hojas
        elif not n and (m_ := AS.ASIENTOS.get(AS.busca(que), {}).get("modelo") or E.con_receta(que, ind)): n = m_; c = E.del_catalogo(n, ind); q = np.array(LB._caja(c)); tam = np.ptp(q, axis=0); ind = {**ind, n: OB.CATALOGO.get(n, {})}      # tiene receta, aunque la librería sea de antes
        elif n: c = E.enlazada(ind[n]["blend"], n); tam = np.ptp(np.array(ind[n].get("caja") or [[-0.5] * 3, [0.5] * 3]), axis=0)
        else: tag = "PENDIENTE_" + V.limpio(que); c = E.bulto_pendiente(tag, tam, V.limpio(que).split("_"), forma, cartel); s.avisos.append(f"«{que}» no está en la librería: sale un bulto rayado. Modélalo en el guion con formas.py, o usa otra cosa")
        if n and mas.get("color"): from formas import pintada; c = pintada(c, V.hexa(mas["color"], None, s.avisos, k))
        e = E.pon(k, s.col("Objetos"), c, (x, y, z), giro, escala); e["mide"], e["que"] = [float(v * escala) for v in tam], que; s.objetos.append((que, n, mas)); s.agarres[e.name] = ((ind[n].get("agarre") if n else None) or {}).get("abajo", (0, 0, 0))
        if not n: e["objeto_id"], e["pendiente"] = V.limpio(que), tag; s.bultos.append((e.name, tag, mas.get("categoria", "")))      # así lo encuentra `reemplaza.py` cuando esté modelado
        return e

    def no_revisa(s, cosa, por_que):
        """Esa cosa flota, atraviesa o se hunde a propósito, o no es maciza (una luz, un chorro, un fantasma): el revisor no la mira, y el porqué queda en su registro."""
        if not str(por_que or "").strip(): raise ValueError(f"di por qué no se revisa «{cosa.name}»: ob.no_revisa(cosa, \"es un fantasma\")")
        cosa["no_revisa"] = str(por_que); return cosa

    def junta(s, *cosas):
        """Varias piezas que son una sola cosa: un maletín y lo que lleva dentro, un ramo. Van con la primera, que es la que se mueve, se coge y se revisa."""
        a = cosas[0]; bpy.context.view_layer.update()
        for b in cosas[1:]: M = b.matrix_world.copy(); b.parent = a; b.matrix_parent_inverse = a.matrix_world.inverted(); b.matrix_world = M
        return a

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

    def nube(s, sitio, clase="tormenta", viaja=None, **mas):
        """Una nube con volumen: ob.nube((0, 330, 58), ancho=260, llueve=0.9). `clase`: tormenta, cumulo o techo. `viaja`: ((x, y, z), segundos), hasta dónde llega y cuándo. Lo demás, en `nube.py`."""
        o = NU.nube(s.esc, s.col("Nubes"), sitio, clase, **{"semilla": int(s.az.integers(1, 9999)), **mas}); s.quita += [o, *o.children]
        if viaja: CA.clave(o, "location", [(0, sitio), (s.t(viaja[1]), viaja[0])], "LINEAR")
        return o

    def llueve(s, *claves, viento=(0.10, 0.04), salpica=None, secos=(), moja=None, oscurece=1.0, gotas=True):
        """Lluvia, de 0 a 1: llueve((0, 0.7)); o que los coja a la vista, llueve(("p40", 0.0), ("p46", 0.8)). Con ella va lo demás: la luz se va (`oscurece`: 0, el cielo se queda como esté; 1, lo suyo), la ropa se moja
        gota a gota donde da la lluvia (`gotas=False`: por igual, como antes; para mucha gente de lejos), y se mojan las cosas y la madera, la piedra y el asfalto de la escena. `secos`: quien tiene techo o paraguas.
        `moja`: solo estos materiales, en vez de los que diga su nombre; () si no se moja nada. `salpica`: (x0, x1, y0, y1, z), dónde salpica, si no es en el suelo de alrededor. Un cielo que ya cambia a lluvia
        (ob.cielo((0, "tarde"), (("p36", "p42"), "tarde lluviosa"))) se respeta: solo se le quita la luz que le sobre."""
        q = [(s.t(t), float(v)) for t, v in claves]; t = np.arange(s.total) / FPS; f = np.interp(t, *zip(*q)); o = CL.lluvia(s.esc, s.col("Clima"), float(f.max()), None, s.az, viento, salpica); s.quita.append(o); m = o.modifiers["Lluvia"]; ruta = f'modifiers["Lluvia"]["{next(x.identifier for x in m.node_group.interface.items_tree if x.name == "Intensidad")}"]'
        ac = bpy.data.actions.new("obra · lluvia"); ra, b = MV.canal(ac, o); ad = o.animation_data_create(); ad.action = ac; ad.action_slot = ra; MV.curva(b, ruta, 0, f); mo = 0.85 * np.maximum(np.clip(np.cumsum(f) / FPS / 6.0, 0, f.max()), f[0]); s.lluvia = (mo, {x.P.id if isinstance(x, Persona) else x for x in secos}); s.agua = SimpleNamespace(f=f, viento=viento, oscurece=float(oscurece), gotas=gotas, solo=moja is None, caen=o)
        for x in moja or (): CL.se_moja(bpy.data.materials[x] if isinstance(x, str) else x, [(float(t[k]), float(mo[k] / 0.85)) for k in range(0, s.total, 6)])
        return o

    def nieva(s, *claves, viento=(0.32, 0.10)):
        """Nieve que cae, de 0 a 1: nieva((0, 0.6)); o que empiece a la vista, nieva(("p40", 0.0), ("p46", 0.8)). Solo los copos: lo blanco del suelo y de los tejados es del sitio (ob.lugar("un pueblo nevado")), y el cielo, suyo (ob.cielo((0, "tarde nevada")))."""
        q = [(s.t(t), float(v)) for t, v in claves]; o = CL.nevada(s.esc, s.col("Clima"), max(v for _, v in q), None, s.az, viento); s.quita.append(o); m = o.modifiers["Nevada"]; ruta = f'modifiers["Nevada"]["{next(x.identifier for x in m.node_group.interface.items_tree if x.name == "Intensidad")}"]'
        if len(q) > 1: ac = bpy.data.actions.new("obra · nevada"); ra, b = MV.canal(ac, o); ad = o.animation_data_create(); ad.action = ac; ad.action_slot = ra; MV.curva(b, ruta, 0, np.interp(np.arange(s.total) / FPS, *zip(*q)))
        return o

    def camara(s, puntos, foco=None): return CA.camara(s.esc, s.col("Camaras"), [(s.t(t), *q) for t, *q in puntos], s.total, foco=foco)

    def luz(s, quien, sitio, tam, color, *claves):
        """Una luz suave que acompaña a una persona, en `sitio` respecto a su cara. `claves`: (segundo, vatios)."""
        l = bpy.data.lights.new("Luz de cara", "AREA"); l.size = tam; l.color = lineal(color)[:3]; o = objeto("Luz de cara", l, s.col("Clima"), quien.foco); o.location = sitio; o.rotation_euler = (-Vector(sitio)).to_track_quat("-Z", "Y").to_euler(); CA.clave(l, "energy", [(s.t(t), v) for t, v in claves]); return o

    def cierra(s):
        E.apunta_pendientes(s.sal, s.bultos); turnos = [tuple(x) for x in s.acto.get("turnos") or []]; ahi = {q.P.id: q for q in s.gente}; s._juntos(); s._manos(); s._corre()
        for q in sorted(s.gente, key=lambda q: q.jefe is not None):                                      # en una charla, sin decir a dónde miran, se miran
            if turnos and q.charla and not q.miradas and len(ahi) > 1: q.mira(*[(t, ahi[a], c) for t, a, c in AT.se_miran(q.P.id, turnos, {k: x.camino(0)[:2] for k, x in ahi.items()})])
            q.cierra()
        s._pon_cosas(); s._moja(); s.quita += EQ.monta([q.P for q in s.gente], SimpleNamespace(parajes=s.parajes, calidad=s.calidad), s.col("Escenario"), s.total, s.esc) if any(q.P.apoyo for q in s.gente) else []; s._maquinas(); [q._abre() for q in sorted(s.gente, key=lambda q: q.jefe is not None)]; s._huellas(); RE.peina(s.esc, [(q.P.id, q.rig) for q in s.gente], s.total, lambda x, y: s.pisa(0, x, y))
        for e in (bpy.data.objects[k] for k in s.agarres if s.lluvia and k not in s.lluvia[1]):      # las cosas también se mojan
            e["estado_mojado"] = 0.0; ac = bpy.data.actions.new("obra · mojado · " + e.name) if not e.animation_data else None
            if ac: ra, b = MV.canal(ac, e); ad = e.animation_data_create(); ad.action = ac; ad.action_slot = ra; MV.curva(b, '["estado_mojado"]', 0, s.lluvia[0])
        if s.agua: s._agua()
        if s.calle and (sol := bpy.data.objects.get("Sol")): CA.sol_por_la_calle(sol, s.calle)
        s.esc["personajes"] = json.dumps({q.P.id: q.rig.name for q in s.gente}); s.esc["voz"] = json.dumps(s.acto.get("voz") or {})
        if s.cortes is None and not s.acto and not s.esc.camera:      # nadie ha dicho los planos: a quien trabaja, a quien coge algo, a la máquina o al agua
            asp = s.esc.render.resolution_x / s.esc.render.resolution_y
            if van := [(q.trabajo, q.P.id) for q in sorted(s.gente, key=lambda q: q.jefe is not None) if (q.faena or q.jefe) and getattr(q, "trabajo", None)]:
                with EN.despejado(s.esc, EN.gente_de(s.esc), [*s.quita, *s.col("Trabajo").objects]) as libre: s.cortes = FA.planos(*van[0], asp, van[1:], libre)
            elif (van := [q.P for q in s.gente if q.P.apoyo]) or s.corros_ and not s.manejo: T = s.total / FPS; hasta = 0.42 * T if van else T; s.cortes = [*(CO.planos(s.corros_, 0.0, hasta) if s.corros_ else ()), *(EQ.planos(van[0], s.total, hasta if s.corros_ else 0.0) if van else ())]
            elif s.manejo: s.cortes = MJ.planos(s.manejo, s.total, asp, s.parajes[0] if s.parajes else None); s.cruzan and s.cortes and s.cortes[0].update(E.CRUZANDO)
            elif van := [q.P.id for q in s.gente if getattr(q, "anda", False)]: s.cortes = CO.planos_andando(van, s.total / FPS)
            elif s.maquinas: m = s.maquinas[0]; s.cortes = E.MAQUINAS[m.que].planos(m.D, m.id, asp, m.sitio, m.giro)
            elif s.parajes and not s.gente: s.cortes = PA.planos(s.parajes[0], s.total, asp)
            if s.cortes and s.descrito and s.gente: en = [q for q in s.gente if not q.P.apoyo] or s.gente; ve = [PJ.a_la_vista(*q) for q in s.descrito]; s.cortes = CO.situa(s.cortes, sum((q[0] for q in ve), []), sum((q[1] for q in ve), []), {q.P.id: float(q.rumbo[0]) for q in en}, np.mean([q.sitios[0][:2] for q in en], 0), asp, s.total / FPS, bool(s.manejo or any(q.faena for q in s.gente)))
        if s.cortes is not None or s.acto and not s.esc.camera:
            G = EN.gente_de(s.esc)
            if s.cortes is None: s.avisos.append("no pide sus planos: se corta a quien habla")
            _, notas = EN.planos(s.esc, s.col("Camaras"), s.cortes if s.cortes is not None else EN.por_turnos(turnos, G, s.total), G, s.total, s.quita, None, (lambda x, y: max([s.pisa(0, x, y) + 0.22] + [z for A_ in s.parajes if (z := A_.sobre_el_agua(x, y)) is not None])) if s.parajes or s.terreno else None); s.avisos += notas; [print("  aviso:", x) for x in notas]
        if s.gentio: s._gentio()
        if s.parajes or s.manejo or s.pasos: s.esc["sucesos"] = json.dumps(s._sucesos(), ensure_ascii=False)
        for n in s.tapados: bpy.data.objects[n].hide_viewport = False      # montar no necesita deformar a la gente: con la mitad de memoria (escena.reparto)
        MD.apunta_movidos(s.esc)
        s.esc.frame_set(1); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_as_mainfile(filepath=str(s.fichero), compress=True); print("OBRA", s.fichero)

    def _juntos(s):
        """Quienes abren lo mismo, cada uno a su lado del que lleva el trabajo."""
        for q in s.gente:
            if not q.con: continue
            W = TR.lee(q.faena[0], q.faena[1], MV.semilla_de(q.P.id), aprobado=E.aprobados() if s.mira else None); g = float(q.rumbo[0]); a = np.radians(g); x0, y0 = q.sitios[0][:2]
            if W["verbo"]: [o.mueve([("espera", {"seg": s.total / FPS})], (float(x0 + x * np.cos(a)), float(y0 + x * np.sin(a))), g) for o, x in zip(q.con, FA.juntos(W, [z.alto for z in (q, *q.con)])[1:])]

    def _manos(s):
        """Los que cogen, llevan, llenan o dan: todos a la vez, con el agua que haya."""
        van = [q for q in s.gente if q.manos is not None]; nombra = {AG._llano(str(x[k])) for q in van for _, x in MJ.lee(q.manos["hace"]) for k in ("a", "con") if isinstance(x.get(k), str)}
        for q in s.gente:
            if q.manos is None and not q.faena and not q.jefe and AG._llano(q.P.id) in nombra: q.manos = dict(hace=[], lleva=None, mano=None, animo=None, en=None, pos=None, giro=None); van.append(q)      # a quien se lo dan
        if not van: return
        ind = LB.indice(s.lib); A_ = s.parajes[0] if s.parajes else None; gente = []; sitios_ = s._asientos(van)      # antes que nada: les pone su hueco en las órdenes
        for q in van:
            m = q.manos; x, y = m["pos"] or q.sitios[0][:2]
            if m["en"] and A_ and (z := A_.sitio(m["en"], (x, y))) is not None: x, y = z
            gente.append(SimpleNamespace(id=q.P.id, rig=q.rig, sitio=(float(x), float(y), s.pisa(0, x, y)), giro=float(q.rumbo[0] if m["giro"] is None else m["giro"]), hace=m["hace"], lleva=m["lleva"], mano=m["mano"], animo=m["animo"] or getattr(q, "de_frase", None), gestos=q.gestos, caras=q.caras))
        el_mundo = PA.mundo(A_) if A_ else MJ.mundo(lambda x, y: s.pisa(0, x, y)); el_mundo.pisa = s.que_pisa; el_mundo.asientos = sitios_; sabe = el_mundo.sitios; el_mundo.sitios = lambda n, p, ho=None: r if (r := sabe(n, p, ho)) is not None else PJ.en_la_calle(s, n, p, el_mundo.tramo); av = []; D = s.manejo = MJ.de_escena(gente, s.dejado, el_mundo, s.total / FPS, av, lambda n: E.ficha_de(n, ind)); s.avisos += av; [print("  aviso:", x) for x in av]; s.no_sabe += [("objeto", n) for n, c in D.cosas.items() if c.d.get("calculado")]
        for q in van: g = D.gente[q.P.id]; q.plan, q.cuerpo = g.Q, g.c; a = slice(g.Q["n0"], g.Q["n0"] + g.Q["N"]); p = g.Q["p"][a]; q.sitios = np.c_[p, MV.alisa(np.array([s.pisa(i / FPS, *z) for i, z in enumerate(p)], float), 3)]; q.rumbo = g.Q["h"][a]; q.pedidas = [(v, x) for v, x in MJ.lee(q.manos["hace"])]

    def _asientos(s, van):
        """Dónde se sienta cada uno: en el objeto de la obra que diga su orden (`ob.pon`), por su nombre o por lo que es, y cada uno en su hueco."""
        usa = {}; que = lambda e: str(e.get("que") or e.name); cosas = [e for e in s.col("Objetos").objects if e.get("que")]; llano = lambda x: AG._llano(str(x))
        for q in van:
            h = [dict(o) if isinstance(o, dict) else (o[0], dict(o[1])) if isinstance(o, (tuple, list)) and len(o) > 1 else o for o in q.manos["hace"]]; q.manos["hace"] = h
            for o in h:
                o = o if isinstance(o, dict) else o[1] if isinstance(o, tuple) and o[0] == "sienta" else {}; k = "sienta" if "sienta" in o else "en"; n = o.get(k) if "sienta" in o or o in [x[1] for x in h if isinstance(x, tuple) and x[0] == "sienta"] else None
                if not n or n in s.asientos or AS.en_el_suelo(n): continue
                e = next((e for e in cosas if e.name == n), None) or next((e for e in cosas if (AS.busca(que(e)) or llano(que(e))) == (AS.busca(n) or llano(n)) and len(usa.get(e.name, [])) < AS.plazas(AS.ficha(que(e), tuple(e["mide"])) or {"largo": 0}, e.scale.x)), None)
                if e is None: s.avisos.append(f"{q.P.id}: no hay «{n}» en que sentarse; se sienta en el suelo"); o[k] = "suelo"; continue
                f = AS.ficha(que(e), tuple(e["mide"]))
                if f is None: s.avisos.append(f"{q.P.id}: en «{n}» no se sienta nadie, que yo sepa; se sienta en el suelo"); o[k] = "suelo"; continue
                y = usa.setdefault(e.name, []); q.P.id in y or y.append(q.P.id); o[k], x = e.name, y.index(q.P.id); o.setdefault("hueco", x); esc = float(e.scale.x) / AS.ASIENTOS.get(f["que"], {}).get("escala", 1.0) if AS.busca(que(e)) else 1.0
                A = s.asientos_[e.name] = AS.puesto(que(e), e.location, float(np.degrees(e.rotation_euler.z)), e.location.z, esc, None if AS.busca(que(e)) else tuple(e["mide"])); A.van = max(len(y), 1 + int(o["hueco"])); me = bpy.data.objects.get(str(o.get("mesa"))); A.mesa = float(me["mide"][2]) if me and me.get("mide") else 0.0
        return {**s.asientos_, **s.asientos}

    def _corre(s):
        """El agua durante todo el plano, con quien se mete en ella y lo que flota; y por dónde va lo que lleva a alguien encima."""
        van = [q for q in s.gente if q.P.sobre]
        for q in van: q.P.sitio, q.P.giro, q.P.alto = tuple(float(v) for v in q.sitios[0]), float(q.rumbo[0]), q.alto
        encima = lambda: van and EQ.de_escena([q.P for q in van], {q.P.sobre["objeto"]: (bpy.data.objects[q.P.sobre["objeto"]], {}, None) for q in van}, SimpleNamespace(parajes=s.parajes, alto=lambda x, y: s.pisa(0, x, y)), s.total, MV.semilla_de(s.nombre), s.avisos)
        if not s.parajes: encima(); return
        c = [dict(nombre=e.name, eslora=max(list(e["mide"])[:2]), manga=min(list(e["mide"])[:2]), calado=min(PA.calado(min(list(e["mide"])[:2])), 0.45 * e["mide"][2]), objeto=e, p=p, rumbo=r, va=v) for e, p, v, r in s.flotan]; c and PA.atraca(s.parajes[0], c, s.avisos)
        pi = [x for q in s.gente if not EQ.flota(q.P.sobre) for x in (PA.piernas_de(s.manejo.gente[q.P.id].S.info, q.plan[1] if isinstance(q.plan, tuple) else q.cuerpo, q.P.id) if q.manos is not None else PA.piernas_de(MV.cuerpo_entero(q.plan, q.cuerpo, suelo=q.suelo)[1], q.cuerpo, q.P.id))] + (MJ.en_el_agua(s.manejo) if s.manejo else [])
        for A_ in s.parajes: PA.vive(A_, s.total, pi, PA.sueltas_de(A_, s.avisos), A_.D.get("calidad") or s.calidad)
        encima()
        if s.manejo: MJ.a_nivel(s.manejo, lambda x, y, f: AL.altura(s.parajes[0].A, x, y, f))
        for q in s.gente:
            if (x := getattr(q, "quiere_mirar", None)) is not None and not q.miradas:
                if isinstance(x, Persona): q.mira((0.0, x))
                elif (z := s.parajes[0].mira(x, q.sitios[0][:2])): q.mira((0.0, z))

    def _pon_cosas(s):
        if not s.manejo: return
        ind = LB.indice(s.lib); cosas = MJ.pon_cosas(s.manejo, lambda n: E.del_catalogo(n, ind), s.col("Objetos")); s.quita += list(cosas.values()); s.informe_manejo = MJ.dicho(s.manejo)

    def _moja(s):
        """El agua, montada: su suelo, su superficie, las gotas; y la ropa de cada uno, mojada hasta donde le llega."""
        if not s.parajes: return
        inf = {}; S = SimpleNamespace(az=s.az, sitios=E.Sitios(), llano=[(float(x), float(y), 1.6) for q in s.gente for x, y, _ in q.sitios[::30]], alto=lambda x, y: s.pisa(0, x, y), parajes=s.parajes, calidad=s.calidad); quita, van = E.moja(S, [q.P for q in s.gente], s.total, s.col("Escenario"), s.esc, s.avisos, inf); s.quita += quita; s.informe_agua = inf.get("aguas"); va = {}
        for i, A_ in enumerate(s.parajes): va[A_.D["tipo"] + (f" {i + 1}" if A_.D["tipo"] in va else "")] = PA.comprueba(A_)
        s.esc["aguas"] = json.dumps(va, ensure_ascii=False)

    def _huellas(s):
        """Las de quien pisa nieve, arena o barro, si el suelo es el de la obra y no uno que se le haya dado."""
        if not s.que_pisa: return
        T = lambda q: getattr(q, "trabajo", None); van = [SimpleNamespace(id=q.P.id, capa=q.P.capa, plan=(q.plan, q.cuerpo) if not isinstance(q.plan, tuple) else q.plan, faena=T(q)) for q in s.gente if isinstance(q.suelo, HU.Blando) and not q.P.sobre]; n, s.pasos = E.huellas_de(van, SimpleNamespace(suelo_propio=s.sitio is not None, parajes=[s.sitio], pisa=s.que_pisa), s.total)

    def _maquinas(s):
        for m in s.maquinas:
            su = m.suelo or (E.suelo_del(SimpleNamespace(suelo_del_agua=True), m.sitio) if s.sitio else FA.suelo_de(m.sitio)); M = E.MAQUINAS[m.que]; m.D = M.prepara(m.W, s.total / FPS, FA.altura_en(s.altura, su, m.sitio, m.giro), [q["de"] for q in s.cortes if q["de"] > 0] if s.cortes else None, s.calidad); s.avisos += [f"{m.id}: {x}" for x in m.D.avisos]; M.monta(m.D, s.col("Trabajo"), m.id, m.sitio, m.giro, su); s.trabajos[m.id] = M.dicho(m.D); print("TRABAJA", m.id, json.dumps(m.D.cuentas, ensure_ascii=False))

    def _sucesos(s):
        """Lo que suena y cuándo, para quien pone el sonido."""
        return sorted(s.pasos + [{"s": x["seg"], "que": x["que"], "fuerza": x["fuerza"], **{k: x[k] for k in ("quien", "hasta") if k in x}} for A_ in s.parajes for x in A_.sucesos] + [{k: x[k] for k in ("s", "que", "fuerza")} for x in (s.manejo.sucesos if s.manejo else [])], key=lambda x: x["s"])

    def _agua(s):
        """Lo que trae la lluvia, cuando ya está todo puesto: la luz, los materiales y las gotas en la ropa."""
        A = s.agua; mo = s.lluvia[0]; t = np.arange(s.total) / FPS; sol = next((o for o in s.col("Clima").objects if o.type == "LIGHT" and o.data.type == "SUN"), None)
        if A.oscurece > 0 and sol: q = CL.oscurece(s.esc, sol, A.f, A.oscurece); print(f"LLUVIA del sol queda el {q[0]:.0%} y del cielo el {q[1]:.0%}")
        if A.solo: [CL.se_moja(m, [(float(t[k]), float(mo[k] / 0.85)) for k in range(0, s.total, 6)]) for m in CL.a_la_intemperie()]
        if A.gotas:
            hechas, cu = GO.en_ropa(s.esc, s.col("Gotas en la ropa"), [(q.P.id, q.rig) for q in s.gente if q.P.id not in s.lluvia[1]], A.f, A.viento, MV.semilla_de(s.nombre), {q.P.id: float(q.rig["estado_mojado"]) for q in s.gente if q.rig["estado_mojado"]}, [A.caen]); s.quita += hechas
            for k, x in cu.items(): print("GOTAS", k, json.dumps(x, ensure_ascii=False))

    def apunta(s, dice="", mide=True):
        """Lo generado, a la memoria, con sus medidas; y un `informe.json` al lado del .blend. Se llama con la obra ya guardada."""
        abre = {}; seg = time.monotonic() - s.t0; med = MD.mide(s.esc, abre=abre) if mide and (s.gente or s.parajes or s.maquinas) else {}; hace = {q.P.id: {"ordenes": [[v, {k: x for k, x in o.items() if isinstance(x, (int, float, str, dict))}] for v, o in q.pedidas], "gestos": [g[0] for g in q.gestos]} for q in s.gente}; quienes = E.cuentas([({**p, **hace[q["id"]]}, q) for p, q in s.pedidos], s.hizo, {}, med); inf = {"escena_id": s.nombre, "fotogramas": s.total, "segundos": round(seg, 1), "personajes": [{"id": q["id"], "tipo": q["tipo"], "cuerpo": V.huella(q["cuerpo"]), "seed": q["seed"], "capa": q["capa"]} for _, q in s.pedidos], "medidas": med, "nuevos": [], **({"trabajos": s.trabajos} if s.trabajos else {}), **({"sucesos": s._sucesos()} if s.parajes or s.manejo else {}), **({"manejo": s.informe_manejo} if s.manejo else {}), **({"aguas": s.informe_agua} if s.parajes else {}), **({"lugar": s.informe_lugar} if s.informe_lugar else {}), **({"corros": CO.dicho(s.corros_)} if s.corros_ else {}), **({"apoyos": json.loads(s.esc["apoyos"])} if s.esc.get("apoyos") else {}), "avisos": s.avisos + [f"medido: {k} {f}" for k, m in med.items() for f in m["fallos"]]}
        if s.acto: EN.escribe(s.esc, abre, s.sal / "bocas.json", huella=s.acto.get("huella"), calla=s.calla)
        try:
            gid = E.apunta_escena(s.nombre, {"obra": s.nombre, "dice": dice, "personajes": [p for p, _ in s.pedidos]}, s.fichero, quienes, med, seg, [f"objeto§{n}" for _, n, _ in s.objetos if n], [f"bulto§{q}" for q, n, _ in s.objetos if not n], **E.sin_sucesos(s.trabajos)); [E.MM.no_sabe(q, n, s.nombre, gid) for q, n in dict.fromkeys(s.no_sabe)]; inf["generacion"] = gid; inf["nuevos"] = E.apunta_gente(quienes, s.nombre, gid)
            for q, n, m in {q: (q, n, m) for q, n, m in s.objetos if not n}.values(): x = E.MM.falta(q, s.nombre, V.limpio(m.get("categoria") or ""), m.get("tamano"), gid); x["toca"] and inf["avisos"].append(f"«{x['objeto']}» ya lo han pedido {x['veces']} escenas y no está modelado: toca hacerlo (python herramientas/memoria.py encargo {x['objeto']})")
        except (OSError, TimeoutError) as e: print("  aviso: no se ha podido apuntar en la memoria:", e)
        (s.sal / "informe.json").write_text(json.dumps(inf, indent=1, ensure_ascii=False, default=float), encoding="utf-8", newline="\n"); [print("MEDIDAS", k, json.dumps(m["medidas"]), "·", "; ".join(m["fallos"]) or "bien") for k, m in med.items()]


def renderiza(fichero, sal, fotos, ancho, muestras, motor, desde, hasta, acepta=""):
    bpy.ops.wm.open_mainfile(filepath=str(fichero)); fotos or E.pinta_en_final(fichero, sal, fichero.stem, acepta); esc = bpy.context.scene; r = esc.render; r.resolution_y = 2 * round(ancho * r.resolution_y / r.resolution_x / 2); r.resolution_x = 2 * round(ancho / 2); r.resolution_percentage = 100; r.image_settings.file_format = "PNG"
    if motor == "eevee": r.engine = "BLENDER_EEVEE_NEXT"; esc.eevee.taa_render_samples = muestras; esc.eevee.use_raytracing = True
    else: print("RENDER con", E.gpu(esc)); esc.cycles.samples = muestras; esc.cycles.adaptive_threshold = 0.05; esc.cycles.max_bounces = 4; esc.cycles.diffuse_bounces = 2; esc.cycles.glossy_bounces = 2; esc.cycles.transparent_max_bounces = 12; esc.cycles.use_light_tree = True
    import rueda as RU
    if fotos:
        [(sal / f"foto-{k:04d}.png").unlink(missing_ok=True) for k in fotos]; [print(f"FOTO {k} {s:.1f} s", flush=True) for k, s in RU.uno_a_uno(esc, fotos, lambda k: sal / f"foto-{k:04d}.png")]; return
    d = sal / "fotogramas"; d.mkdir(exist_ok=True); esc.frame_start, esc.frame_end = desde or 1, hasta or esc.frame_end; hay = len(list(d.glob("f*.png"))); t0 = time.monotonic(); list(RU.uno_a_uno(esc, range(esc.frame_start, esc.frame_end + 1), lambda k: d / f"f{k:04d}.png")); s, n = time.monotonic() - t0, len(list(d.glob("f*.png")))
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
    if fotos or "--render" in a: renderiza(F, SAL, fotos, int(arg("--ancho", 720)), int(arg("--muestras", 48)), arg("--motor", "cycles"), int(arg("--desde", 0)), int(arg("--hasta", 0)), arg("--acepta", ""))
    if "--sin-miniaturas" not in a and "--solo-render" not in a: E.miniaturas(F.stem, LIB)
