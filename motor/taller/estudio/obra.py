"""Obra: con lo que se escribe el guion de una escena que cambia. Es lo que en el 2D hacen los platós y los actos: aquí un fichero de Python
por escena, que se escribe a partir del texto, llama a `generadores.py` y `cambios.py`, y se fotografía hasta que se entiende.

    blender -b --python motor/taller/estudio/obra.py -- <guion.py> <carpeta de salida>
            [--foto 1,90,180] [--render] [--desde N --hasta N] [--ancho 720] [--muestras 48] [--motor cycles|eevee]

El guion define `SEGUNDOS`, si quiere `TAMANO` (1080, 1920) y `SEMILLA`, y una función `haz(ob)`."""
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
import escena as E      # noqa: E402
import movimiento as MV      # noqa: E402
import reparto as RP      # noqa: E402
from comun import coleccion, lineal, objeto      # noqa: E402

FPS = CA.FPS


class Persona:
    """Alguien de la librería, puesto en la escena, al que se le dan indicaciones: qué hace (`mueve`), a dónde mira (`mira`), qué cara pone
    (`siente`), qué dice (`dice`) y qué hace con las manos (`gesto`). Se guardan, y al cerrar la obra se convierten en claves. Segundos."""
    def __init__(s, ob, P):
        s.ob, s.P, s.rig, s.alto = ob, P, P.rig, P.alto; s.mandos = P.cosas["Cara_mandos"]; s.foco = objeto("Foco de " + P.id, None, ob.col("Camaras")); s.cuerpo = MV.Cuerpo.de(s.rig); s.suelo = lambda t, x, y: 0.0; s.miradas, s.gestos, s.caras, s.dichos, s.sueltos, s.plan = [], [], [], [], [], None; s.atento = None
        for l in "LR": s.rig.pose.bones["thigh_parent." + l]["IK_Stretch"] = 0.0      # las piernas no son de goma
        s.mueve([("espera", {})])

    def mueve(s, ordenes, sitio=(0, 0), giro=0.0, suelo=None, en_marcha=False, sigue=False):
        """`ordenes`: [("camina", {"a": (x, y)}), ("espera", {"seg": 1}), ("corre", {"metros": 6, "animo": "alegre"})…] (movimiento.py). `suelo(t, x, y)`:
        la altura que pisa. `en_marcha`: el plano empieza con la persona ya andando; `sigue`: acaba sin que se pare."""
        s.suelo = suelo or s.suelo; s.plan = Q = MV.plan(ordenes, s.cuerpo, sitio, giro, en_marcha, sigue, s.ob.total / FPS, semilla=MV.semilla_de(s.P.id)); a = slice(Q["n0"], Q["n0"] + Q["N"]); p = Q["p"][a]; z = MV.alisa(np.array([s.suelo(i / FPS, *q) for i, q in enumerate(p)], float), 3); s.sitios = np.c_[p, z]; s.rumbo = Q["h"][a]; s.cuando = dict((i, t) for i, t in Q["marcas"]); return s

    def camino(s, t):
        """Dónde está en el segundo `t`: para que la siga la cámara o le pase algo al llegar."""
        i = np.clip(t * FPS, 0, len(s.sitios) - 1); return np.array([np.interp(i, np.arange(len(s.sitios)), s.sitios[:, e]) for e in range(3)])

    def mira(s, *claves):
        """mira((segundo, (x, y, z)) | (segundo, (giro, sube)) | (segundo, otra persona) | (segundo, None)…): un punto, unos grados, alguien, o al frente.
        Un tercer número, de 0 a 1, dice cuánto de esa mirada hace la cabeza; si no se da, casi toda en quieto y un 40 % en marcha. El resto, los ojos."""
        for t, q, *x in claves: s.miradas.append((t, tuple(q.camino(t) + [0, 0, 0.93 * q.alto]) if isinstance(q, Persona) else q, *x))
        return s

    def atiende(s, objeto_, *claves, cuanto=0.4):
        """La cabeza sigue en vivo a un objeto de Blender (un Empty, una cosa que se mueve) sin perder el compás de andar: `cuanto` es la parte que
        pone el objeto y el resto queda del ciclo. `claves`: (segundo, 0 o 1). Los ojos no lo siguen: eso es `mira`."""
        p = s.rig.pose.bones["head"]; c = p.constraints.new("DAMPED_TRACK"); c.name = "Atiende a " + objeto_.name; c.target = objeto_
        frente = s.rig.data.bones["head"].matrix_local.to_3x3().inverted() @ Vector((0, -1, 0)); e = max(range(3), key=lambda x: abs(frente[x])); c.track_axis = "TRACK_" + ("" if frente[e] > 0 else "NEGATIVE_") + "XYZ"[e]; c.influence = 0.0
        s.atento = (c, claves or ((0, 1),), cuanto); return s

    def siente(s, *claves): s.caras += claves; return s                      # siente((2.9, "sorpresa"), (5, "contento", 0.6))

    def dice(s, t, que):
        """Los labios dicen `que`: un texto, o las palabras con su tiempo (`palabras.json` de la voz). Devuelve cuándo acaba."""
        s.dichos.append((t, que)); w = AT.palabras_de([(t, que)]); return w[-1]["fin"] if w else t

    def gesto(s, nombre, t, dura=1.6, a=None): s.gestos.append((nombre, t, dura, *([a] if a is not None else []))); return s      # gesto("saluda", 1.0)

    def mando(s, nombre, *claves):
        """Un músculo de la cara a mano, que se suma a lo demás: mando("browInnerUp", (0, 0), (2, 0.8)). Sin lado, los dos."""
        t, v = zip(*claves); x = np.interp(np.arange(s.ob.total) / FPS, t, v); s.sueltos += [(q, x) for q in ([nombre] if nombre in s.mandos else [nombre + "Left", nombre + "Right"])]; return s

    def cierra(s):
        su = {}
        for q, x in s.sueltos: su[q] = su.get(q, 0) + x
        s.info = i = AT.interpreta(s.P.id, s.rig, s.mandos, s.ob.total, s.plan, s.cuerpo, s.suelo, s.miradas, s.gestos, s.caras, s.dichos, su); b = s._foco(); [MV.curva(b, "location", e, i["raiz"][:, e] + [0, 0, s.alto * 0.93][e]) for e in range(3)]
        if s.atento:                                           # entra y sale en medio segundo
            c, cl, cu = s.atento; t = np.arange(s.ob.total) / FPS; x = np.zeros(s.ob.total)
            for t0, v in cl: p = MV.suave(t0, t0 + 0.5, t); x = x * (1 - p) + v * p
            MV.curva(i["bolsa"], f'pose.bones["head"].constraints["{c.name}"].influence', 0, cu * x, "head")

    def _foco(s): ac = bpy.data.actions.new("obra · foco · " + s.P.id); ra, b = MV.canal(ac, s.foco); ad = s.foco.animation_data_create(); ad.action = ac; ad.action_slot = ra; return b

    def aligera(s, t, hebras=7, grueso=1.7):
        """Desde el segundo `t` se le ve de lejos: menos hebras y más gruesas. Se ve igual y se prepara en la mitad de tiempo."""
        o = next(x for x in s.ob.esc.objects if x.type == "CURVES" and x.get("pieza", "").startswith("pelo|") and not x.hide_render and x.override_library and x.override_library.reference.library == s.P.lib)
        for m in o.modifiers:
            que = {"Duplicate Hair Curves": ("Amount", lambda v: hebras), "Set Hair Curve Profile": ("Radius", lambda v: v * grueso)}.get(m.name)
            if not que: continue
            i = next(x.identifier for x in m.node_group.interface.items_tree if x.item_type == "SOCKET" and x.in_out == "INPUT" and x.name == que[0]); v = m[i]
            for f, w in ((1, v), (round(CA.f(t)), que[1](v))): m[i] = w; o.keyframe_insert(f'modifiers["{m.name}"]["{i}"]', frame=f)
            for c in CA.curvas(o): [setattr(k, "interpolation", "CONSTANT") for k in c.keyframe_points]


class Obra:
    def __init__(s, sal, nombre, segundos, tam, semilla, lib, piezas):
        s.gente = []; s.sal, s.lib, s.piezas, s.total, s.az = sal, lib, piezas, int(round(segundos * FPS)), np.random.default_rng(semilla); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; s.fichero = sal / f"{nombre}.blend"; s.esc = bpy.context.scene; bpy.ops.wm.save_as_mainfile(filepath=str(s.fichero)); s.esc.frame_start, s.esc.frame_end = 1, s.total
        s.quienes = RP.Reparto(E.base, sal.parent / "reparto.json", nombre); E.salida(s.esc, {"salida": {"resolucion": "x".join(map(str, tam))}}, segundos, [], False)

    def col(s, n): return coleccion(n)

    def persona(s, quien, nombre=None):
        """`quien`: alguien de la librería ("ref_mujer"), una frase ("hombre mayor, piel oscura, traje gris") o los campos del JSON (ESCENAS.md).
        Con {"recurrente": True}, en todas las obras de la misma carpeta sale igual."""
        if isinstance(quien, str) and " " not in quien.strip(): quien, nombre = {"libreria_base": quien}, nombre or quien
        av = []; q = s.quienes.quien(quien, av, nombre); s.quienes.guarda(); [print("  aviso:", x) for x in av]; b = E.fabrica([(q["cuerpo"], q["capa"], [], False)], s.lib, s.piezas)[0]; P = SimpleNamespace(id=q["id"], capa=q["capa"], blend=b, sitio=(0, 0, 0), giro=0.0, estado={}); E.reparto([P], s.col("Reparto"), s.total); q = Persona(s, P); s.gente.append(q); return q

    def cielo(s, *c): return CA.cielo(s.esc, s.col("Clima"), *c)

    def camara(s, puntos, foco=None): return CA.camara(s.esc, s.col("Camaras"), puntos, s.total, foco=foco)

    def luz(s, quien, sitio, tam, color, *claves):
        """Una luz suave que acompaña a una persona, en `sitio` respecto a su cara. `claves`: (segundo, vatios)."""
        l = bpy.data.lights.new("Luz de cara", "AREA"); l.size = tam; l.color = lineal(color)[:3]; o = objeto("Luz de cara", l, s.col("Clima"), quien.foco); o.location = sitio; o.rotation_euler = (-Vector(sitio)).to_track_quat("-Z", "Y").to_euler(); CA.clave(l, "energy", claves); return o

    def cierra(s): [q.cierra() for q in s.gente]; s.esc.frame_set(1); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_as_mainfile(filepath=str(s.fichero), compress=True); print("OBRA", s.fichero)


def renderiza(fichero, sal, fotos, ancho, muestras, motor, desde, hasta):
    bpy.ops.wm.open_mainfile(filepath=str(fichero)); esc = bpy.context.scene; r = esc.render; r.resolution_y = 2 * round(ancho * r.resolution_y / r.resolution_x / 2); r.resolution_x = 2 * round(ancho / 2); r.resolution_percentage = 100; r.image_settings.file_format = "PNG"
    if motor == "eevee": r.engine = "BLENDER_EEVEE_NEXT"; esc.eevee.taa_render_samples = muestras; esc.eevee.use_raytracing = True
    else: print("RENDER con", E.gpu(esc)); esc.cycles.samples = muestras; esc.cycles.adaptive_threshold = 0.05; esc.cycles.max_bounces = 4; esc.cycles.diffuse_bounces = 2; esc.cycles.glossy_bounces = 2; esc.cycles.transparent_max_bounces = 12; esc.cycles.use_light_tree = True
    if fotos:
        for k in fotos: t0 = time.time(); esc.frame_set(k); r.filepath = str(sal / f"foto-{k:04d}.png"); bpy.ops.render.render(write_still=True); print(f"FOTO {k} {time.time() - t0:.1f} s", flush=True)
        return
    d = sal / "fotogramas"; d.mkdir(exist_ok=True); esc.frame_start, esc.frame_end = desde or 1, hasta or esc.frame_end; r.filepath = str(d) + "/f"; r.use_overwrite = False; bpy.ops.render.render(animation=True); video(sal, fichero.stem)


def video(sal, nombre): subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-pattern_type", "glob", "-i", str(sal / "fotogramas/f*.png"), "-c:v", "libx264", "-crf", "15", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(sal / f"{nombre}.mp4")], check=True, stdin=subprocess.DEVNULL); print("VIDEO", sal / f"{nombre}.mp4")


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; arg = lambda n, d=None: a[a.index(n) + 1] if n in a else d; g = Path(a[0]).resolve(); SAL = Path(a[1]).resolve(); SAL.mkdir(parents=True, exist_ok=True); F = SAL / f"{g.stem}.blend"
    if "--solo-render" not in a:
        t0 = time.time(); G = runpy.run_path(str(g)); LIB = Path(arg("--libreria", str(Path.home() / "estudio3d/libreria"))).expanduser().resolve(); LIB.mkdir(parents=True, exist_ok=True)
        ob = Obra(SAL, g.stem, G["SEGUNDOS"], G.get("TAMANO", (1080, 1920)), G.get("SEMILLA", 7), LIB, Path(arg("--piezas", str(Path.home() / "taller-3d/bajadas"))).expanduser().resolve()); G["haz"](ob); ob.cierra(); print(f"MONTADA en {time.time() - t0:.1f} s")
    fotos = [int(x) for x in arg("--foto", "").split(",") if x]
    if fotos or "--render" in a: renderiza(F, SAL, fotos, int(arg("--ancho", 720)), int(arg("--muestras", 48)), arg("--motor", "cycles"), int(arg("--desde", 0)), int(arg("--hasta", 0)))
