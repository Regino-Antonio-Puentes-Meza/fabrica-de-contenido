"""De un JSON de escena a un .blend listo para renderizar: el modo «3D realista».

    blender -b --python motor/taller/estudio/escena.py -- <escena.json> <carpeta de salida> --piezas <lo bajado de MakeHuman>
            [--libreria <carpeta>] [--reparto <fichero>] [--render] [--previa] [--desde N --hasta N] [--comprueba]

1. Lee el JSON y rellena lo que falte. Lo que no entiende lo apunta en `informe.json` y sigue: una palabra rara no tira la escena.
2. Resuelve: escenario por módulos, objetos de la librería y personajes (se fabrican la primera vez y quedan guardados por su huella).
   Lo que no existe sale como un bulto rayado con su etiqueta y una línea en `pendientes.log`; `reemplaza.py` lo cambia luego.
3. Monta: clima, suelo, reparto con su barro/mojado/polvo, acción, herramienta en la mano y cámaras.

`--previa`, pequeño y con pocas muestras. `--render` deja los fotogramas en `fotogramas/` (si se corta, al repetir sigue por donde iba)
y, al acabar, el vídeo. `--desde/--hasta` hacen solo un tramo: para repartirlo entre máquinas."""
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import bpy
import numpy as np
from mathutils import Matrix, Vector

AQUI = Path(__file__).resolve().parent; sys.path.insert(0, str(AQUI))
import acciones as AC      # noqa: E402
import actuacion as AT      # noqa: E402
import agarre as G      # noqa: E402
import camaras as K      # noqa: E402
import capa as CP      # noqa: E402
import clima as CL      # noqa: E402
import extras as EX      # noqa: E402
import libreria as LB      # noqa: E402
import modulos as MO      # noqa: E402
import movimiento as MV      # noqa: E402
import reparto as RP      # noqa: E402
import variacion as V      # noqa: E402
from comun import PERSONAJE, coleccion, conductor, corto, malla, nodos, objeto      # noqa: E402
from formas import bulto, material      # noqa: E402

POSTURAS = {"peso_izquierda", "peso_derecha", "mano_en_la_cadera", "relajado"}
SUPERFICIE = {"tierra_mojada": "tierra", "tierra_seca": "tierra", "lodo": "barro", "fango": "barro", "cesped": "hierba", "pasto": "hierba", "concreto": "hormigon", "cemento": "hormigon", "pavimento": "asfalto", "calle": "asfalto", "arena_seca": "arena"}
HUESO = {"mano_derecha": ("R", None), "mano_izquierda": ("L", None), "cabeza": (None, "DEF-spine.006"), "espalda": (None, "DEF-spine.003")}
CLAVES = {"escena_id", "escenario", "camara", "personajes", "multitud", "objetos", "superficie", "salida", "reparto"}
FPS = 30


def lee(ruta, avisos):
    J = json.loads(Path(ruta).read_text(encoding="utf-8"))
    if not isinstance(J, dict): raise SystemExit("el JSON de la escena tiene que ser un objeto { … }")
    for k in J.keys() - CLAVES: avisos.append(f"«{k}»: no sé qué es; no se usa")
    for k, v in (("escenario", {}), ("camara", {}), ("multitud", {}), ("superficie", {}), ("salida", {}), ("personajes", []), ("objetos", [])):
        if not isinstance(J.get(k), type(v)): J.get(k) is not None and avisos.append(f"«{k}» no tiene la forma esperada; queda vacío"); J[k] = v
    J["escena_id"] = V.limpio(J.get("escena_id") or Path(ruta).stem); return RP.une_2d(J)


# ---- los personajes: cada cuerpo, una vez; su carpeta se llama como su huella. La ropa y el pelo que pidan sus capas se añaden a su armario
def a_la_vez():
    """Cuántos Blender caben ahora en la memoria libre, de uno a tres: cada uno pide algo más de 1 GB."""
    try: return int(np.clip(int(next(l for l in open("/proc/meminfo") if l.startswith("MemAvailable")).split()[1]) / 1.3e6, 1, 3))
    except (OSError, StopIteration): return 3


def fabrica(lista, lib, piezas):
    """`lista`: (cuerpo, capa, acciones, ¿extra?). Varios Blender a la vez, si caben. Devuelve sus .blend en el mismo orden."""
    def uno(h, cuerpo, capas, acc, extras):
        d = lib / "personajes" / h; b = d / f"{h}.blend"; d.mkdir(parents=True, exist_ok=True); fj = d / f"{h}.json"; log = d / "hazlo.log"; percha = d / "percha.blend"; persona = AQUI.parent / "persona.py"
        def bl(*a):
            with log.open("a", encoding="utf-8") as f: r = subprocess.run([bpy.app.binary_path, "-b", "--python-exit-code", "3", *map(str, a)], stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
            if r.returncode: raise RuntimeError(f"no salió el personaje {h}: mira {log}")
        if not b.exists(): fj.write_text(json.dumps(cuerpo, indent=1, ensure_ascii=False), encoding="utf-8"); (d / "armario.json").unlink(missing_ok=True); (d / "acciones.json").unlink(missing_ok=True); bl("--python", persona, "--", fj, "-", "--piezas", piezas, "--estudio", "--blend", percha); bl(percha, "--python", AQUI / "hazlo.py", "--", fj, d)
        ar = d / "armario.json"; ya = json.loads(ar.read_text(encoding="utf-8")) if ar.exists() else []; faltan = list(dict.fromkeys(c for k in capas for c in [*V.piezas(k), *V.parejas(k)] if c not in ya and c not in ("gafas", "bigote")))
        if faltan:
            su = list(dict.fromkeys(c.split("|")[1].partition("+")[0] for c in faltan if c.startswith(("arriba|", "abajo|", "entero|", "calzado|")) and c.partition("+")[0] not in ya)); tmp = d / "prendas.blend"; tmp.unlink(missing_ok=True)
            if su: bl("--python", persona, "--", fj, "-", "--piezas", piezas, "--vestir", ",".join(su), "--blend", tmp)
            bl(b, "--python", AQUI / "armario.py", "--", "--percha", percha, *(("--sueltas", tmp) if su else ()), *faltan); tmp.unlink(missing_ok=True)
            ar.write_text(json.dumps(list(dict.fromkeys([*ya, *faltan, *(f"{p}|{n}" for c in faltan if c.startswith(("arriba|", "abajo|")) for n in [c.split("|")[1].partition("+")[0]] for p in ("arriba", "abajo"))])), ensure_ascii=False, indent=1), encoding="utf-8")      # un conjunto entra entero: su parte de arriba y la de abajo
        he = d / "acciones.json"; hechas = json.loads(he.read_text()) if he.exists() else []; nuevas = [a for a in acc if a not in hechas]
        if nuevas: bl(b, "--python", AQUI / "acciones.py", "--", *nuevas); he.write_text(json.dumps(hechas + nuevas))
        for k in extras:
            e = de_extra(h, k)
            if not e.exists(): e.parent.mkdir(parents=True, exist_ok=True); kj = e.with_suffix(".json"); kj.write_text(json.dumps(k, ensure_ascii=False), encoding="utf-8"); bl(b, "--python", AQUI / "extras.py", "--", e, "x" + e.stem, kj)
    de_extra = lambda h, k: lib / "extras" / f"{h}{corto(json.dumps(k, sort_keys=True))}.blend"; juntos = {}
    for c, k, a, ligero in lista: q = juntos.setdefault(V.huella(c), (c, [], [], [])); q[1].append(k); q[2].extend(x for x in a if x not in q[2]); ligero and k not in q[3] and q[3].append(k)
    with ThreadPoolExecutor(a_la_vez()) as ex: list(ex.map(lambda x: uno(x[0], *x[1]), juntos.items()))
    return [de_extra(V.huella(c), k) if l else lib / "personajes" / V.huella(c) / f"{V.huella(c)}.blend" for c, k, _, l in lista]


base = RP.ficha


# ---- cosas en la escena
class Sitios:
    """Qué suelo está ocupado (círculos), para no poner una cosa encima de otra."""
    def __init__(s): s.c = []
    def libre(s, x, y, r): return all(np.hypot(x - a, y - b) >= r + q for a, b, q in s.c)
    def busca(s, x, y, r, lejos=9.0):
        for d in np.arange(0, lejos, 0.35):
            for a in np.linspace(0, 2 * np.pi, max(1, int(d * 7)), endpoint=False):
                if s.libre(x + d * np.sin(a), y + d * np.cos(a), r): return float(x + d * np.sin(a)), float(y + d * np.cos(a))
        return float(x), float(y)


def enlazada(ruta, nombre):
    with bpy.data.libraries.load(str(ruta), link=True, relative=True) as (hay, trae):
        if nombre not in hay.collections: raise SystemExit(f"{ruta} no tiene una colección «{nombre}»")
        trae.collections = [nombre]
    return trae.collections[0]


def pon(nombre, col, cole, sitio, giro=0.0, escala=1.0):
    e = objeto(nombre, None, col); e.instance_type = "COLLECTION"; e.instance_collection = cole; e.location = sitio; e.rotation_euler.z = np.radians(giro); e.scale = (escala,) * 3; e.empty_display_size = 0.3; return e


def bulto_pendiente(tag, tam, palabras):
    """El sitio de algo que aún no está modelado: su tamaño aproximado, a rayas, y su nombre encima."""
    from formas import caja, cilindro
    c = bpy.data.collections.get(tag)
    if c: return c
    c = bpy.data.collections.new(tag); m = material("Pendiente de modelado", "#e8b21c", 0.6); t = m.node_tree; n = nodos(t); w = n("ShaderNodeTexWave", wave_type="BANDS", bands_direction="DIAGONAL", _ent={"Vector": n("ShaderNodeTexCoord").outputs["Object"], "Scale": 1.6}); r = n("ShaderNodeValToRGB", _ent={"Fac": w.outputs[1]}); r.color_ramp.interpolation = "CONSTANT"; r.color_ramp.elements[0].color = (0.75, 0.40, 0.01, 1); r.color_ramp.elements[1].position = 0.5; r.color_ramp.elements[1].color = (0.03, 0.03, 0.03, 1); t.links.new(r.outputs[0], t.nodes["Principled BSDF"].inputs["Base Color"]); x, y, z = tam
    if any(p in palabras for p in ("tubo", "tuberia", "cano", "cilindro", "tanque", "columna")): d = min(x, z); cilindro(tag + "_malla", c, d / 2, y, (0, 0, d / 2), m, (90, 0, 0), 40)
    else: caja(tag + "_malla", c, tam, (0, 0, z / 2), m, canto=0.02)
    f = bpy.data.curves.new(tag + "_texto", "FONT"); f.body = tag.replace("PENDIENTE_", "PENDIENTE\n").replace("_", " "); f.align_x = "CENTER"; f.size = min(0.22, max(x, y) / 8); f.extrude = 0.004; o = objeto(tag + "_texto", f, c); o.location = (0, 0, z + 0.38); o.rotation_euler = (np.radians(90), 0, 0); f.materials.append(material("Letra pendiente", "#fff3c4", 0.5, luz=0.8)); caja(tag + "_cartel", c, (f.size * 0.62 * max(len(l) for l in f.body.split("\n")) + 0.12, 0.02, f.size * 2.7), (0, 0.02, z + 0.38 - f.size * 0.35), material("Cartel", "#2a2620", 0.8)); q = objeto(tag + "_texto_detras", f, c); q.location = (0, 0.04, z + 0.38); q.rotation_euler = (np.radians(90), 0, np.pi); return c


TAMANOS = {"vehiculos": (1.9, 4.4, 1.7), "construccion": (1.4, 2.6, 1.4), "herramienta": (0.15, 0.15, 1.0), "naturaleza": (1.6, 1.6, 2.2), "urbano": (0.8, 0.8, 2.2), "interior": (1.0, 0.6, 0.9), "industria": (1.2, 1.2, 1.4)}


def resuelve_objetos(J, ind, S, col, avisos, inf, sal, estado0):
    """Cada objeto del JSON, puesto: el de la librería o su bulto pendiente. Devuelve {objeto_id: (empty, dato, nombre)}."""
    hechos, pend = {}, []
    for i, o in enumerate(J["objetos"]):
        oid = str(o.get("objeto_id") or f"objeto_{i + 1}"); n = LB.busca(o.get("asset") or oid, ind); tag = None; asig = o.get("asignado_a_personaje")
        if n and not o.get("existe_en_libreria", True): avisos.append(f"{oid}: el JSON lo da por no hecho, pero la librería ya tiene «{n}»; uso ese")
        if n: c = enlazada(ind[n]["blend"], n); q = np.array(ind[n].get("caja") or [[-0.5] * 3, [0.5] * 3])
        else:
            if o.get("accion_si_no_existe", "placeholder") in ("omitir", "ignorar", "skip"): avisos.append(f"{oid}: no existe y el JSON pide omitirlo"); inf["objetos"].append({"id": oid, "estado": "omitido"}); continue
            tag = o.get("placeholder_tag") or f"PENDIENTE_{V.limpio(oid)}"; cat = V.limpio(o.get("categoria", "")); tam = o.get("tamano") or TAMANOS.get(cat, (1, 1, 1)); c = bulto_pendiente(tag, tam, V.limpio(oid).split("_")); q = np.array([[-tam[0] / 2, -tam[1] / 2, 0], [tam[0] / 2, tam[1] / 2, tam[2]]]); pend.append((oid, tag, o.get("categoria", "")))
        gi = float(o.get("rotacion_z", o.get("rotacion_y", 0)) or 0); es = float(o.get("escala", 1)); r = float(np.hypot(*np.abs(q[:, :2]).max(axis=0)) * 0.72 * es); p = o.get("posicion")
        if asig: x, y, z = 0, 0, 0
        elif isinstance(p, list) and len(p) >= 2: x, y, z = (float(v) for v in (*p, 0)[:3])
        else: x, y = S.sitios.busca(-4.2 if i % 2 else 4.2, 0.6, r); z = 0
        e = pon(oid, col, c, (x, y, z + (0 if asig else S.alto(x, y))), gi, es); e["objeto_id"] = oid; e["categoria"] = str(o.get("categoria", ""))
        if tag: e["pendiente"] = tag
        if not asig: centro = Matrix.Rotation(np.radians(gi), 2) @ Vector(q[:, :2].mean(axis=0) * es); S.sitios.c.append((x + centro.x, y + centro.y, float(np.hypot(*np.ptp(q[:, :2], axis=0)) * 0.42 * es)))
        for k, v in {**estado0, **(o.get("estado") or {})}.items(): e["estado_" + k] = float(v)
        hechos[oid] = (e, o, n); inf["objetos"].append({"id": oid, "estado": "pendiente" if tag else "librería", "de": tag or n, "sitio": [round(v, 2) for v in e.location]})
    if pend:
        with (sal / "pendientes.log").open("w", encoding="utf-8", newline="\n") as f:
            for oid, tag, cat in pend: l = f"pendiente de modelado: {oid} (categoría: {cat or 'sin decir'}) · en la escena, el Empty «{oid}» con la colección «{tag}»"; f.write(l + "\n"); print("  " + l)
    else: (sal / "pendientes.log").unlink(missing_ok=True)
    return hechos


def reparto(per, col, total, tapados=None):
    """Los personajes, enlazados y con library override: se posan y animan aquí sin copiar su malla. Con una lista en `tapados`, su piel, su ropa y
    su pelo se quedan ocultos y apuntados en ella: montar la escena no necesita deformarlos, y así va más rápido y con la mitad de memoria."""
    esc, vl = bpy.context.scene, bpy.context.view_layer
    for P in per:
        antes = set(bpy.data.objects); c = enlazada(P.blend, PERSONAJE); e = objeto(P.id, None, col); e.instance_type = "COLLECTION"; e.instance_collection = c; vl.update(); c.override_hierarchy_create(esc, vl, reference=e, do_fully_editable=True); e.instance_type = "NONE"; e.instance_collection = None; vl.update(); nuevos = [o for o in bpy.data.objects if o not in antes and o.library is None]
        P.rig = next(o for o in nuevos if o.type == "ARMATURE" and "alto" in o); P.cosas = {o.name.split(".")[0]: o for o in nuevos if o.type == "EMPTY"}; P.lib = P.rig.override_library.reference.library; P.rig.location = P.sitio; P.rig.rotation_euler.z = np.radians(P.giro); CP.aplica(P.rig, nuevos, P.capa, P.cosas["Cara_mandos"]); P.alto = P.rig["alto"] * P.rig.scale[0]
        for o in nuevos if tapados is not None else ():
            if o.type in ("MESH", "CURVES", "CURVE") and not o.hide_viewport: o.hide_viewport = True; tapados.append(o.name)
        for k, v in P.estado.items():
            if isinstance(v, list): G.anima(P.rig, f'["estado_{k}"]', (1, v[0]), (total, v[-1]))      # de… a…: se va ensuciando durante el plano
            else: P.rig["estado_" + k] = float(v)


def pista(o, lib, nombre, total):
    """Una acción de su .blend, en una pista NLA nueva de esta escena, repetida hasta el final."""
    a = next((a for a in bpy.data.actions if a.name == nombre and a.library == lib), None)
    if not a: raise SystemExit(f"falta la acción {nombre} en {lib.filepath}")
    if not o.animation_data: o.animation_data_create()
    t = o.animation_data.nla_tracks.new(); t.name = "escena · " + nombre; s = t.strips.new(nombre, 1, a); s.action_slot = a.slots[0]; s.extrapolation = "HOLD"; largo = max(1.0, s.action_frame_end - s.action_frame_start); s.repeat = max(1.0, total / largo + 1) if largo > 1 else 1.0


def cabe(sitio, d, largo, S):
    """Cuánto hay libre desde `sitio` hacia `d` antes de topar con una pared, en metros (hasta `largo`), dejando sitio para el cuerpo."""
    hay, donde, *_ = bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((sitio[0], sitio[1], S.alto(*sitio[:2]) + 1.0)), Vector((*d, 0)).normalized(), distance=largo + 0.8); return min(largo, max(0.0, np.hypot(donde.x - sitio[0], donde.y - sitio[1]) - 0.8)) if hay else largo


def actua(P, hechos, col, S, total, avisos, inf):
    """La acción, la postura y lo que lleva en la mano o en la cabeza. Lo que va por Child Of se fija al reabrir (`fija_todo`)."""
    rig = P.rig; suyas = {k: v for k, v in hechos.items() if v[1].get("asignado_a_personaje") == P.id}; P.fija = []; P.plan = None; P.gestos = [(n, t, d or max(1.0, min(2.4, total / FPS - t)), *q) for n, t, d, *q in P.gestos]
    if P.accion in AC.HERRAMIENTA:
        d = json.loads(rig.override_library.reference["accion_" + P.accion]); her = next(((k, v) for k, v in suyas.items() if v[2] == d["objeto"]), None) or next(((k, v) for k, v in suyas.items() if V.limpio(v[1].get("constraint", "")).startswith("mano")), None); pista(rig, P.lib, "accion_" + P.accion, total); g = P.cosas["Guia_herramienta"]; pista(g, P.lib, "guia_" + P.accion, total)
        for n, v in (("alcance", 1), ("alcance_izq", 1), ("agarre", 1), ("agarre_izq", 1), ("herramienta", 1), ("radio_objeto", d["radio"]), ("radio_objeto_izq", d["radio"])): rig[n] = float(v)
        if not her: e = pon(f"{d['objeto']}_{P.id}", col, enlazada(S.ind[d["objeto"]]["blend"], d["objeto"]), (0, 0, 0)); avisos.append(f"{P.id}: «{P.accion}» pide una herramienta y el JSON no le da ninguna; le pongo «{d['objeto']}»")
        else: e = her[1][0]; suyas.pop(her[0])
        P.fija.append([e.name, rig.name, "R", None, g.name]); P.carga = d.get("carga")
    elif P.accion != "esperar" or P.ordenes or P.gestos or (P.animo and not P.postura):                  # se mueve: el plan sale de lo que pide, con el suelo que hay
        c = MV.Cuerpo.de(rig); giro = P.giro
        if P.ordenes: Q = MV.plan(P.ordenes, c, P.sitio[:2], giro, segundos=total / FPS, semilla=MV.semilla_de(P.id))
        else:                                                  # una sola cosa, con un modo de hacerla; o varios seguidos: [[0, "caminar confiado"], [3, "correr asustado"]]
            T = total / FPS; de = "espera" if P.accion == "esperar" else P.accion; tr = [(t, v or de, a) for t, v, a in P.animo] if isinstance(P.animo, list) else [(0, de, P.animo)]; hasta = [q[0] for q in tr[1:]] + [T]; anda = lambda v: v in MV.VELOCIDAD; ha = giro + MV.RUMBO.get(tr[0][1], 0)
            ords = [(v, {"animo": a, **({"seg": z - t} if anda(v) or len(tr) > 1 else {})}) for (t, v, a), z in zip(tr, hasta) if z > t]; d = np.array(MV._hacia(ha)); L = sum(MV.vel_de(v, o["animo"], c.k) * o["seg"] for v, o in ords if anda(v)); sigue = anda(ords[-1][0]); atras = L / 2
            if L:                                              # pasa por su sitio a mitad del plano, salvo que ahí detrás (o delante) haya una pared
                ha_, ad = cabe(P.sitio, -d, L, S), cabe(P.sitio, d, L, S); atras = max(min(atras, ha_), min(ha_, L - ad))
                if ha_ + ad < L - 0.05: ords = [(v, {**o, "seg": o["seg"] * (ha_ + ad) / L} if anda(v) else o) for v, o in ords]; sigue = False; avisos.append(f"{P.id}: hacia donde va solo hay {ha_ + ad:.1f} m libres y su recorrido son {L:.1f}; se para al llegar")
            Q = MV.plan(ords, c, np.array(P.sitio[:2]) - d * atras, giro, anda(ords[0][0]), sigue, T, MV.semilla_de(P.id))
        for l in "LR": rig.pose.bones["thigh_parent." + l]["IK_Stretch"] = 0.0
        P.plan = (Q, c)
    elif P.postura: pista(rig, P.lib, "postura_" + P.postura, total)
    manos = {HUESO.get(V.limpio(o.get("constraint") or "mano_derecha"), HUESO["mano_derecha"])[0] for _, o, _ in suyas.values()} - {None}
    Q, c = P.plan or (None, None); info = AT.interpreta(P.id, rig, P.cosas["Cara_mandos"], total, Q, c, lambda t, x, y: S.alto(x, y), (), P.gestos, P.caras, P.dichos, lleva=manos)
    for k, (e, o, n) in suyas.items():                       # lo demás: a la mano que diga, a la cabeza o a la espalda
        q = V.limpio(o.get("constraint") or "mano_derecha"); lado, hueso = HUESO.get(q, HUESO["mano_derecha"]); q in HUESO or avisos.append(f"{k}: no conozco el sitio «{q}»; va a la mano derecha")
        if lado:
            z = "" if lado == "R" else "_izq"; a = P.cosas["Agarre_objeto" + z]; s = rig["alto"] / 1.7; B = rig.data.bones["ORG-upper_arm." + lado].head_local; ag = (S.ind.get(n, {}).get("agarre") or {}).get("abajo", [0, 0, 0.05]); p = Vector((B.x * 1.25, B.y - 0.34 * s, B.z - 0.42 * s)); a.location = rig.matrix_world @ p; a.rotation_euler.z = np.radians(P.giro)
            if info:                                           # si anda, lo que lleva va con él: el sitio de la mano sigue al cuerpo, sin mecerse con el brazo
                g = info["h"]; A = bpy.data.actions.new(f"obra · {P.id} · {a.name}"); ra, bo = MV.canal(A, a); ad = a.animation_data or a.animation_data_create(); ad.action = A; ad.action_slot = ra; W = info["raiz"] + np.einsum("nij,j->ni", MV._rot("z", g), np.array(p) * rig.scale[0]); [MV.curva(bo, "location", x, W[:, x]) for x in range(3)]; MV.curva(bo, "rotation_euler", 2, np.radians(g)); a.location = W[0]; a.rotation_euler.z = np.radians(g[0])
            for m, v in (("alcance", 1), ("agarre", 1), ("radio_objeto", 0.018)): rig[m + z] = float(v)
            e.matrix_world = Matrix.LocRotScale(a.location - Vector((0, 0, ag[2])), a.rotation_euler, e.scale); P.fija.append([e.name, rig.name, lado, None, None])
        elif hueso.endswith("006"): k = rig["escala"]; e.scale = (k * 0.98 * rig.scale[0],) * 3; e.location = rig.matrix_world @ Vector((0, rig.data.bones["DEF-spine.006"].head_local.y - 0.010 * k, rig["alto"] - 0.098 * k)); e.rotation_euler = (np.radians(-6), 0, np.radians(P.giro)); P.fija.append([e.name, rig.name, None, hueso, None])
        else: e.location = rig.matrix_world @ (rig.data.bones[hueso].head_local + Vector((0, 0.16, -0.2))); P.fija.append([e.name, rig.name, None, hueso, None])


def tierra_en_la_pala(P, col, total, az, S):
    """El terrón: sale con la hoja, viaja en ella, y cae de lado hasta el montón. Sus claves salen de la guía, fotograma a fotograma."""
    esc = bpy.context.scene; g = P.cosas["Guia_herramienta"]; s = P.rig["alto"] / 1.7; m = material("Tierra suelta", "#5d432e", 0.95, relieve=0.6, escala=14); D = AC.HERRAMIENTA[P.accion]; T = D["dura"] * FPS; a, b = (x * FPS for x in P.carga); G0 = P.rig.matrix_world.copy(); pa = [P.rig]; te = [bulto(f"Terron_{P.id}_{i}", col, r, (0, 0, 0), m, az, 0.16, (1, 1.2, 0.7), 3) for i, r in enumerate((0.075, 0.045, 0.04, 0.03, 0.03))]; off = [Vector(v) for v in ((0, -0.045, 0.15), (0.05, -0.04, 0.10), (-0.05, -0.04, 0.12), (0.03, -0.07, 0.20), (-0.03, -0.07, 0.08))]; sale = {}; fin = None
    for f in range(1, total + 1):
        t = (f - 1) % T; ci = int((f - 1) // T); esc.frame_set(f); M = g.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world
        for i, o in enumerate(te):
            q = M @ off[i]; e = 0.0
            if a <= t < b: e = min(1.0, (t - a) / 5 + 0.05); sale[i] = (q, q - sale.get((i, "antes"), q), t); p = q
            elif t >= b and i in sale:
                p0, v, t0 = sale[i]; u = (t - t0) / FPS; v = v * FPS * 0.8 + Vector((0, 0, 0.35)); p = p0 + v * u + Vector((0, 0, -4.9 * u * u)); e = 1.0
                if p.z < 0.10: e = 0.0; p.z = 0.10; fin = fin or p.copy()
            else: p = q
            sale[(i, "antes")] = q; o.location = p; o.scale = (max(e, 1e-3),) * 3; o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
    hoyo = G0 @ (Vector(D["claves"][2][5]) * s); c = bulto(f"Tierra_removida_{P.id}", col, 0.34, (hoyo.x, hoyo.y - 0.05, -0.035), m, az, 0.12, (1.1, 0.9, 0.36), 5)      # donde entra la hoja
    fin = fin or (G0 @ Vector((-1.2, -0.6, 0))); mo = bulto(f"Monton_{P.id}", col, 0.42, (fin.x, fin.y, -0.04), m, az, 0.10, (1.1, 1.0, 0.55), 5); mo.scale = (0.75,) * 3; mo.keyframe_insert("scale", frame=1); mo.scale = (1.15,) * 3; mo.keyframe_insert("scale", frame=total); return c, mo


def multitud(J, lib, extras_, col, S, avisos, inf, estado0):
    """Los extras: un punto por persona, con lo que dicta su semilla (cuerpo, postura, altura, giro, tono), y Geometry Nodes los pone."""
    M = J["multitud"]; n = int(np.clip(M.get("cantidad", 30), 1, 400)); a, b = (list(M.get("rango_seeds") or [1000, 2000]) + [2000])[:2]; az = np.random.default_rng(int(a)); sem = az.choice(np.arange(a, max(b, a + n)), n, replace=False); va = coleccion("Extras_variantes", col); k = 0
    for ruta in extras_:
        for i in range(len(EX.POSTURAS)): c = enlazada(ruta, f"x{ruta.stem}_{i}"); h = bpy.data.collections.new(f"v{k:03d}"); h.children.link(c); va.children.link(h); k += 1
    P, A = [], {q: [] for q in ("variante", "giro_z", "altura", "semilla", "estado_barro", "estado_mojado", "estado_polvo")}; zona = M.get("zona") or [-7, 7, 1.6, 7.5] if not S.techo or S.techo < 0 else M.get("zona") or [-8, 8, -7.5, 1.8]; sitios = Sitios(); sitios.c = list(S.sitios.c); perd = 0
    for s in sem:
        e = V.extra(int(s), len(EX.POSTURAS))
        for _ in range(60):
            x, y = az.uniform(zona[0], zona[1]), az.uniform(zona[2], zona[3])
            if sitios.libre(x, y, 0.34): break
        else: perd += 1; continue
        sitios.c.append((x, y, 0.34)); P.append((x, y, S.alto(x, y))); A["variante"].append(e["cuerpo"] * len(EX.POSTURAS) + e["postura"]); A["giro_z"].append(np.radians(60) * e["giro"] + np.arctan2(x, y + 9) * -0.6); A["altura"].append(e["altura"]); A["semilla"].append(e["tono"])
        for q in ("barro", "mojado", "polvo"): v = estado0.get(q, 0); A["estado_" + q].append(min(1, v * e["estado"]))
    if perd: avisos.append(f"multitud: {perd} de {n} no caben en la zona sin pisarse")
    o = malla("Multitud", P, [], col); [o.data.attributes.new(q, "FLOAT", "POINT").data.foreach_set("value", np.array(v, np.float32)) for q, v in A.items()]; g = bpy.data.node_groups.new("Extras", "GeometryNodeTree"); g.is_modifier = True; g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); q = nodos(g); at = lambda x: q("GeometryNodeInputNamedAttribute", data_type="FLOAT", _ent={"Name": x}).outputs[0]
    i = q("GeometryNodeInstanceOnPoints", _ent={"Points": q("GeometryNodeMeshToPoints", _ent={"Mesh": q("NodeGroupInput").outputs[0]}).outputs[0], "Instance": q("GeometryNodeCollectionInfo", _ent={"Collection": va, "Separate Children": True, "Reset Children": True}).outputs[0], "Pick Instance": True, "Instance Index": q("FunctionNodeFloatToInt", _ent={0: at("variante")}).outputs[0], "Rotation": q("ShaderNodeCombineXYZ", _ent={"Z": at("giro_z")}).outputs[0], "Scale": at("altura")}); x = q("GeometryNodeStoreNamedAttribute", data_type="FLOAT", domain="INSTANCE", _ent={"Geometry": i.outputs[0], "Name": "en_multitud", "Value": 1.0}).outputs[0]
    g.links.new(x, q("NodeGroupOutput").inputs[0]); from comun import coloca; coloca(g); o.modifiers.new("Extras", "NODES").node_group = g; bpy.context.view_layer.update(); oculta(va); inf["multitud"] = {"personas": len(P), "cuerpos_distintos": len(set(A["variante"])), "seeds": [int(s) for s in sem[:len(P)]]}; return o


def oculta(col):
    def baja(l):
        for h in l.children:
            if h.collection == col: h.exclude = True
            else: baja(h)
    baja(bpy.context.view_layer.layer_collection)


def fija_todo(fijas):
    """Con la escena reabierta (así la animación ya llega a los drivers del personaje enlazado), cada cosa en su mano por Child Of."""
    esc = bpy.context.scene; esc.frame_set(2); esc.frame_set(1); O = bpy.data.objects
    for ob, rig, lado, hueso, gu in fijas:
        e, r = O[ob], O[rig]; dg = bpy.context.evaluated_depsgraph_get()
        if gu: e.matrix_world = O[gu].evaluated_get(dg).matrix_world.copy(); bpy.context.view_layer.update()
        if lado: G.fija(e, r, lado); continue
        q = r.evaluated_get(dg); rep = r.data.bones[hueso].matrix_local; c = e.constraints.new("CHILD_OF"); c.name = "Puesto en " + hueso; c.target = r; c.subtarget = hueso; c.inverse_matrix = (r.matrix_world @ rep).inverted()      # colocado sobre la cabeza en reposo


def salida(esc, J, cam_s, avisos, previa):
    O = J["salida"]; r = esc.render; m = V.limpio(O.get("motor_render") or "cycles")
    try: w, h = (int(x) for x in str(O.get("resolucion") or "1920x1080").lower().split("x"))
    except ValueError: avisos.append(f"resolución «{O.get('resolucion')}»: no la entiendo; queda 1920x1080"); w, h = 1920, 1080
    r.resolution_x, r.resolution_y, r.fps, r.resolution_percentage = w, h, FPS, 100; r.engine = "BLENDER_EEVEE_NEXT" if m.startswith("eevee") else "CYCLES"; esc.cycles.samples = 128; esc.cycles.use_adaptive_sampling = True; esc.cycles.adaptive_threshold = 0.02; esc.cycles.use_denoising = True; esc.cycles.denoising_use_gpu = True; esc.cycles.max_bounces = 8; esc.cycles.transparent_max_bounces = 24; esc.cycles.volume_bounces = 0; esc.cycles.volume_step_rate = 4; r.use_motion_blur = True; r.motion_blur_shutter = 0.35; r.use_persistent_data = True; esc.view_settings.look = "AgX - Medium High Contrast"; esc.view_settings.exposure = 0.35
    d, d2 = O.get("duracion_segundos"), cam_s
    if d and d2 and d != d2: avisos.append(f"la cámara dura {d2} s y la salida {d} s; manda la salida")
    return w, h, int(round(float(d or d2 or 8) * FPS))


def monta(ruta, sal, lib, piezas, quienes_=None):
    t0 = time.time(); avisos, inf = [], {"objetos": [], "personajes": []}; J = lee(ruta, avisos); inf["escena_id"] = J["escena_id"]; ind = LB.indice(lib)
    if not ind: print("LIBRERÍA vacía: hago los objetos"); subprocess.run([bpy.app.binary_path, "-b", "--python-exit-code", "3", "--python", str(AQUI / "libreria.py"), "--", str(lib)], check=True, stdout=subprocess.DEVNULL, stdin=subprocess.DEVNULL); ind = LB.indice(lib)
    con, hora, fuerza = CL.lee(J["escenario"].get("clima") or {}, avisos); llueve = fuerza if con in ("lluvia", "tormenta") else 0.0; su = J["superficie"]; barro, charcos = (float(np.clip(su.get(k, 0) or 0, 0, 1)) for k in ("barro_en_piso", "charcos")); estado0 = {"barro": 0.75 * barro, "mojado": 0.85 * llueve, "polvo": 0.0 if llueve else 0.25 * (barro == 0 and V.limpio(su.get("tipo", "")).startswith("tierra"))}
    # 1. los personajes (y los extras), que es lo que más tarda la primera vez
    per, pedidos = [], []; Rep = RP.Reparto(base, quienes_ or sal.parent / "reparto.json", J["escena_id"])
    for i, p in enumerate(J["personajes"]):
        pid = str(p.get("personaje_id") or f"personaje_{i + 1}"); q = Rep.quien(p, avisos, pid); ac = V.limpio(p.get("animacion") or p.get("pose") or "esperar"); de_frase = MV.entiende(q["frase"]) if q["frase"] else (None, None); ac = de_frase[0] or ac if ac == "esperar" else ac; ac = AC.SINONIMOS.get(ac, ac); po = V.limpio(p.get("pose") or ""); po = po if po in POSTURAS else None
        if ac in POSTURAS: po, ac = ac, "esperar"
        animo = None; ges = [(g[0], *(list(g[1:]) + [0.4, None][len(g) - 1:])) if not isinstance(g, str) else (g, 0.4, None) for g in p.get("gestos") or []]; orden = p.get("ordenes") or []; MV.lee(orden)
        if ac in MV.GESTO_DE: ges.append((MV.GESTO_DE[ac], 0.4, None)); ac = "esperar"
        elif ac not in AC.HERRAMIENTA and ac != "esperar" and MV.entiende(ac)[0]: ac, animo = MV.entiende(ac); ac = "esperar" if ac == "espera" else ac
        v, m = RP.actuacion(p.get("actuacion") or p.get("animo"), avisos, pid); ac = v if v and ac == "esperar" and v != "espera" else ac; animo = m or animo or de_frase[1]; orden = [(v, {"animo": animo, **(o or {})}) for v, o in MV.lee(orden)] if animo and not isinstance(animo, list) else orden
        if ac not in AC.HERRAMIENTA and ac != "esperar" and ac not in MV.VELOCIDAD and ac not in MV.QUIETO: q = AC.SINONIMOS.get(V.limpio(p.get("pose") or ""), "esperar"); avisos.append(f"{pid}: no hay animación «{ac}»; queda en «{q}»"); ac = q
        est = {**estado0, **{k: v for k, v in ((p.get("ropa") or {}).get("estado") or {}).items() if k in ("barro", "mojado", "polvo")}}
        if llueve and not isinstance(est["mojado"], list) and est["mojado"] < 0.15: avisos.append(f"{pid}: llueve y el JSON lo pide seco; se respeta")
        ex, di = p.get("expresion") or [], p.get("dice") or []; ex = [(0, ex)] if isinstance(ex, str) else ex; [AT.expresion(q[1]) for q in ex]; di = [(0.5, di)] if isinstance(di, str) else di
        P = SimpleNamespace(id=pid, capa=q["capa"], animo=animo, ordenes=orden, gestos=ges, caras=ex, dichos=di, accion=ac, postura=po, giro=float(p.get("rotacion_z", p.get("rotacion_y", 0)) or 0), pos=p.get("posicion"), estado=est, carga=None); per.append(P); pedidos.append((q["cuerpo"], q["capa"], [ac] if ac in AC.HERRAMIENTA else [], False)); inf["personajes"].append({"id": pid, "base": q["base"], "cuerpo": V.huella(q["cuerpo"]), "seed": q["seed"], "recurrente": q["recurrente"], "lleva": V.piezas(q["capa"]), "capa": q["capa"], "accion": ac, "actuacion": animo, "estado": est})
    mul = bool(J["multitud"].get("activa")); print(f"PERSONAJES {len(per)}" + (f" y {V.ARQUETIPOS} cuerpos de extras" if mul else "")); Rep.guarda(); arq = [(*V.personaje(V.arquetipo(n), base(V.arquetipo(n)["libreria_base"], avisos, "extra")[0], avisos), [], True) for n in range(V.ARQUETIPOS)] if mul else []; hechos = fabrica(pedidos + arq, lib, piezas); inf["segundos_personajes"] = round(time.time() - t0, 1)
    for P, b in zip(per, hechos): P.blend = b
    # 2. la escena, guardada antes de enlazar: así las rutas quedan relativas
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; esc = bpy.context.scene; F = sal / f"{J['escena_id']}.blend"; bpy.ops.wm.save_as_mainfile(filepath=str(F)); w, h, total = salida(esc, J, J["camara"].get("duracion_segundos"), avisos, False); esc.frame_start, esc.frame_end = 1, total; az = np.random.default_rng(int.from_bytes(J["escena_id"].encode()[-6:], "little")); C = {n: coleccion(n) for n in ("Escenario", "Objetos", "Reparto", "Clima", "Camaras")}
    S = SimpleNamespace(az=az, ocupa=[], alto=lambda x, y: 0.0, techo=None, suelo_propio=False, ind=ind, sitios=Sitios(), llano=[]); van, su0, faltan = MO.elige(J["escenario"].get("tipo", "obra"), J["escenario"].get("modulos"), avisos); inf["modulos"] = van
    for q in faltan: J["objetos"].append({"objeto_id": q, "categoria": "escenario"}); avisos.append(f"módulo «{q}»: no existe; lo busco como objeto o lo dejo pendiente")
    # primero, lo que el JSON coloca con números; luego los personajes, y el decorado se aparta de todos
    obj = resuelve_objetos({"objetos": [o for o in J["objetos"] if o.get("posicion") or o.get("asignado_a_personaje")]}, ind, S, C["Objetos"], avisos, inf, sal, estado0)
    for i, P in enumerate(per): x, y = P.pos[:2] if isinstance(P.pos, list) and len(P.pos) >= 2 else S.sitios.busca((i - (len(per) - 1) / 2) * 1.7, 0.0, 1.9 if len(per) == 1 else 0.95); P.sitio = (float(x), float(y), 0.0); S.sitios.c.append((x, y, 1.0)); S.llano.append((x, y, 1.6)); P.accion in MV.VELOCIDAD and S.sitios.c.extend((x + d[0] * q, y + d[1] * q, 0.55) for d in [MV._hacia(P.giro + MV.RUMBO.get(P.accion, 0))] for q in np.arange(*(MV.VELOCIDAD[P.accion] * 0.55 * total / FPS * np.array([-1, 1])), 0.5))      # su camino, libre
    def pon_decorado(n, p, giro=0, escala=1):
        q = np.array(ind[n]["caja"]) if n in ind and ind[n].get("caja") else np.array([[-0.5] * 3, [0.5] * 3]); r = float(np.hypot(*np.ptp(q[:, :2], axis=0)) * 0.40 * escala); x, y = S.sitios.busca(*p, r)
        if n not in ind: return avisos.append(f"decorado «{n}»: falta en la librería")
        S.sitios.c.append((x, y, r)); S.llano.append((x, y, r * 0.8)); e = pon("Decorado_" + n, C["Escenario"], enlazada(ind[n]["blend"], n), (x, y, S.alto(x, y)), giro, escala); [e.__setitem__("estado_" + k, float(v)) for k, v in estado0.items()]
    if per: S.sitios.c.append((per[0].sitio[0], per[0].sitio[1], 2.3))
    S.pon = pon_decorado
    for m in van: MO.MODULOS[m][0](coleccion("Modulo_" + m, C["Escenario"]), S)
    sin = {"objetos": [o for o in J["objetos"] if not (o.get("posicion") or o.get("asignado_a_personaje"))]}; pl = (sal / "pendientes.log").read_text(encoding="utf-8") if (sal / "pendientes.log").exists() else ""; obj |= resuelve_objetos(sin, ind, S, C["Objetos"], avisos, inf, sal, estado0)
    if pl: pl2 = (sal / "pendientes.log").read_text(encoding="utf-8") if (sal / "pendientes.log").exists() else ""; (sal / "pendientes.log").write_text(pl + pl2, encoding="utf-8", newline="\n")
    ts = V.limpio(su.get("tipo") or su0); ts = SUPERFICIE.get(ts, ts)
    if S.suelo_propio:
        if (llueve or charcos) and "interior" not in van: [CL.moja(bpy.data.materials[n], charcos or 0.4 * llueve, max(llueve, 0.5 * charcos)) for n in ("Losa", "Asfalto", "Piedra", "Tierra") if n in bpy.data.materials]
    else:
        if ts not in CL.SUELOS: avisos.append(f"superficie «{su.get('tipo')}»: no la conozco; queda {su0}"); ts = su0
        S.llano += [(x, y, r) for x, y, r in S.sitios.c]; o, S.alto = CL.suelo(C["Escenario"], ts, charcos or 0.5 * llueve, barro, llueve, az, S.llano)
    CL.cielo(esc, C["Clima"], con, hora, fuerza, (J["escenario"].get("clima") or {}).get("hdri"), lib, avisos, inf); quita = [o for o in C["Clima"].objects if o.type == "MESH"]
    if llueve and "interior" not in van: quita.append(CL.lluvia(esc, C["Clima"], fuerza, S.techo, az))
    # 3. el reparto, lo que hace, y las cámaras
    tapados = []; reparto(per, C["Reparto"], total, tapados); fijas = []
    for P in per:
        P.sitio = (*P.sitio[:2], S.alto(*P.sitio[:2])); P.rig.location = P.sitio; actua(P, obj, C["Objetos"], S, total, avisos, inf); fijas += P.fija
    bpy.ops.wm.save_as_mainfile(filepath=str(F)); mias = []
    for P in per:
        if P.carga: mias += tierra_en_la_pala(P, C["Objetos"], total, az, S)
    if mul: quita.append(multitud(J, lib, hechos[len(per):], C["Reparto"], S, avisos, inf, estado0))
    modos = []
    for q in J["camara"].get("secuencia") or ["orbital_360" if V.limpio(J["camara"].get("modo", "")) == "dinamica" else "estatica"]:
        n = V.limpio(q); n = K.SINONIMOS.get(n, n)
        if n in K.MODOS: modos.append(n)
        else: avisos.append(f"cámara «{q}»: no la conozco; va una estática"); modos.append("estatica")
    if per: foco, alto, gi = per[0].rig, per[0].alto, np.radians(per[0].giro)
    else: foco, alto, gi = objeto("Foco", None, C["Camaras"]), 1.7, 0.0
    ocultos = [o for o in C["Reparto"].all_objects if o not in quita and o.type != "ARMATURE"] + [bpy.data.objects[f[0]] for f in fijas] + [o for o in C["Objetos"].objects if o.name.startswith(("Terron", "Tierra_removida", "Monton_"))]; inf["camaras"] = K.secuencia(esc, C["Camaras"], foco, alto, modos, total, gi, w / h, quita + ocultos)
    if not per:
        for c in bpy.data.cameras: c.dof.focus_subtarget = ""
    quienes = [(P.id, P.rig.name) for P in per]; esc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=str(F)); bpy.ops.wm.open_mainfile(filepath=str(F)); bpy.context.preferences.filepaths.save_version = 0; fija_todo(fijas)
    for n in tapados: bpy.data.objects[n].hide_viewport = False
    esc = bpy.context.scene; esc["fijas"] = json.dumps(fijas); esc["personajes"] = json.dumps({P_id: n for P_id, n in quienes});      # en la escena: un personaje enlazado no guarda propiedades nuevas
    bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_as_mainfile(filepath=str(F), compress=True)
    inf["avisos"] = list(dict.fromkeys(avisos)); inf["fotogramas"] = total; inf["segundos"] = round(time.time() - t0, 1); (sal / "informe.json").write_text(json.dumps(inf, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
    for a in inf["avisos"]: print("  aviso:", a)
    print("ESCENA", F, f"{inf['segundos']} s"); return F


def gpu(esc):
    p = bpy.context.preferences.addons["cycles"].preferences
    for t in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try: p.compute_device_type = t
        except TypeError: continue
        p.get_devices(); q = [d for d in p.devices if d.type == t]
        if q:
            for d in p.devices: d.use = d.type == t
            esc.cycles.device = "GPU"; return t
    return "CPU"


def renderiza(F, sal, previa, desde, hasta, cada=1):
    if bpy.data.filepath != str(F): bpy.ops.wm.open_mainfile(filepath=str(F))
    esc = bpy.context.scene; r = esc.render; print("RENDER con", gpu(esc)); d = sal / ("previa" if previa else "fotogramas"); d.mkdir(exist_ok=True)
    if previa: r.resolution_percentage = max(10, round(100 * 854 / max(r.resolution_x, r.resolution_y))); esc.cycles.samples = 24; esc.cycles.adaptive_threshold = 0.08; r.use_motion_blur = False; r.use_simplify = True; r.simplify_subdivision_render = 1; r.simplify_child_particles_render = 0.5
    r.image_settings.file_format = "PNG"; esc.frame_start, esc.frame_end, esc.frame_step = desde or esc.frame_start, hasta or esc.frame_end, cada; r.filepath = str(d) + "/f"; r.use_overwrite = False; r.use_placeholder = False; t0 = time.time(); bpy.ops.render.render(animation=True); n = len(list(d.glob("f*.png"))); print(f"FOTOGRAMAS {n} · {time.time() - t0:.0f} s")
    total = json.loads((sal / "informe.json").read_text(encoding="utf-8"))["fotogramas"]
    if n >= total // cada and shutil.which("ffmpeg"): v = sal / f"{F.stem}{'_previa' if previa else ''}.mp4"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS / cada), "-pattern_type", "glob", "-i", str(d / "f*.png"), "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", str(v)], check=True, stdin=subprocess.DEVNULL); print("VIDEO", v)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; arg = lambda n, d=None: a[a.index(n) + 1] if n in a else d; SAL = Path(a[1]).resolve(); SAL.mkdir(parents=True, exist_ok=True); LIB = Path(arg("--libreria", str(Path.home() / "estudio3d/libreria"))).expanduser().resolve(); LIB.mkdir(parents=True, exist_ok=True)
    if "--solo-render" in a: FF = SAL / f"{V.limpio(json.loads(Path(a[0]).read_text(encoding='utf-8')).get('escena_id') or Path(a[0]).stem)}.blend"
    else: FF = monta(a[0], SAL, LIB, Path(arg("--piezas", str(Path.home() / "taller-3d/bajadas"))).expanduser().resolve(), arg("--reparto"))
    if "--render" in a or "--previa" in a: renderiza(FF, SAL, "--previa" in a, int(arg("--desde", 0)), int(arg("--hasta", 0)), int(arg("--cada", 1)))
