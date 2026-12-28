"""Los trabajos con herramienta. Cada uno se graba una vez en el .blend del personaje (una acción de Blender en su pista NLA, cerrada,
silenciada) y la escena la abre y la repite. Andar, correr, saltar, saludar… no se graban: los hace `movimiento.py` a la medida.

    blender -b <personaje.blend> --python motor/taller/estudio/acciones.py -- excavar_con_pala [picar]

Las de herramienta van por una guía: un Empty lleva la herramienta por su recorrido, las dos manos van a dos puntos de su mango (IK de
Rigify) y, en la escena, la herramienta se queda con la mano por Child Of. Así las manos nunca se despegan del mango.
"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import esqueleto as S      # noqa: E402
from comun import conductor, objeto, propiedad      # noqa: E402

X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
# Cada clave: segundo; cadera [x, y, z]; tronco entero hacia delante; pecho (ladeo, giro, inclina); cabeza inclina; punta de la herramienta; hacia
# dónde va el mango; y cuánto gira la herramienta sobre él. Metros para 1,7 m; el personaje mira a -y y su derecha es -x
HERRAMIENTA = {
    "excavar_con_pala": dict(objeto="pala", dura=2.8, manos=(0.62, 1.03), radio=0.0175, pies=((0.13, -0.16, 12), (-0.10, 0.12, -22)), claves=[
        (0.00, (0.00, 0.00, -0.05), 12, (0, -6, 10), 12, (-0.06, -0.72, 0.30), (0.26, 0.50, 0.80), 0),
        (0.55, (0.00, -0.05, -0.12), 26, (0, -4, 16), 4, (-0.04, -0.66, -0.13), (0.20, 0.40, 0.88), 0),
        (0.80, (0.00, -0.06, -0.14), 28, (0, -4, 17), 4, (-0.04, -0.67, -0.17), (0.20, 0.42, 0.87), 0),
        (1.15, (0.00, 0.02, -0.16), 26, (0, -6, 16), 6, (-0.05, -0.80, -0.03), (0.26, 0.74, 0.60), 0),
        (1.55, (0.01, 0.03, -0.06), 12, (0, -16, 10), 10, (-0.22, -0.86, 0.50), (0.36, 0.78, 0.46), 0),
        (1.85, (-0.03, 0.02, -0.05), 10, (0, -38, 9), 8, (-0.74, -0.52, 0.66), (0.80, 0.42, 0.36), 0),
        (2.05, (-0.04, 0.02, -0.05), 10, (0, -44, 9), 10, (-0.80, -0.42, 0.62), (0.84, 0.36, 0.36), -62),
        (2.40, (-0.02, 0.01, -0.05), 11, (0, -22, 10), 10, (-0.40, -0.70, 0.46), (0.50, 0.52, 0.66), -14)], carga=(1.05, 2.02)),
    "picar": dict(objeto="pico", dura=1.9, manos=(0.50, 0.84), radio=0.018, invierte=True, pies=((0.14, -0.16, 12), (-0.12, 0.12, -22)), claves=[
        (0.00, (0.0, 0.03, -0.02), -4, (0, -6, -6), -6, (-0.12, -0.10, 1.95), (0.12, -0.28, -0.95), 0),
        (0.40, (0.0, 0.04, -0.01), -6, (0, -8, -8), -8, (-0.12, 0.02, 1.98), (0.12, -0.36, -0.92), 0),
        (0.58, (0.0, 0.00, -0.05), 8, (0, -6, 4), 0, (-0.12, -1.16, 1.50), (0.14, 0.92, -0.32), 0),
        (0.75, (0.0, -0.05, -0.10), 24, (0, -4, 16), 6, (-0.06, -0.92, 0.42), (0.14, 0.80, 0.55), 0),
        (0.85, (0.0, -0.06, -0.12), 28, (0, -4, 18), 6, (-0.06, -0.92, 0.16), (0.14, 0.76, 0.62), 0),
        (1.15, (0.0, -0.04, -0.10), 24, (0, -4, 15), 8, (-0.06, -0.86, 0.24), (0.14, 0.72, 0.66), 0),
        (1.50, (0.0, 0.00, -0.05), 8, (0, -6, 4), 2, (-0.12, -1.14, 1.08), (0.14, 0.97, 0.06), 0),
        (1.72, (0.0, 0.02, -0.03), 0, (0, -6, -2), -2, (-0.12, -0.92, 1.72), (0.13, 0.74, -0.62), 0)]),
}
SINONIMOS = {"excavar": "excavar_con_pala", "cavar": "excavar_con_pala", "de_pie_cavando": "excavar_con_pala", "cavar_con_pala": "excavar_con_pala", "palear": "excavar_con_pala", "picar_con_pico": "picar", "quieto": "esperar", "quieta": "esperar", "esperando": "esperar", "de_pie": "esperar", "parado": "esperar", "parada": "esperar"}


def _mira(d, giro):
    """La base de la herramienta: z, a lo largo del mango; la cara de la hoja, hacia fuera."""
    z = Vector(d).normalized(); x = Vector(X); x = (x - z * x.dot(z)).normalized(); return (Matrix((x, z.cross(x), z)).transposed() @ Matrix.Rotation(np.radians(giro), 3, "Z")).to_quaternion()


def _graba(rig, nombre):
    """Una acción nueva para grabar en ella, con las pistas NLA apartadas."""
    ad = rig.animation_data; ad.use_nla = False; v = bpy.data.actions.get("accion_" + nombre)
    for t in [t for t in ad.nla_tracks if t.name == "accion · " + nombre]: ad.nla_tracks.remove(t)
    if v: bpy.data.actions.remove(v)
    ac = bpy.data.actions.new("accion_" + nombre); ad.action = ac; ac.use_fake_user = True; return ad, ac


def _cierra(rig, ad, ac, nombre, dura):
    ranura = ad.action_slot; ad.action = None; t = ad.nla_tracks.new(); t.name = "accion · " + nombre; s = t.strips.new(nombre, 1, ac); s.action_slot = ranura; s.extrapolation = "HOLD"; t.mute = True; ad.use_nla = True; ac.use_cyclic = True; ac.asset_mark(); ac.asset_data.tags.new("accion"); S.reposo(rig); q = json.loads(rig.get("acciones", "{}")); q[nombre] = dura; rig["acciones"] = json.dumps(q)


def guia(rig, ctl):
    """Los Empties que llevan la herramienta y las manos: hijos del rig (de su sitio, no de sus huesos, así que no hay círculo)."""
    g = bpy.data.objects.get("Guia_herramienta")
    if g: return g, [bpy.data.objects["Guia_mano" + z] for z in ("", "_izq")]
    g = objeto("Guia_herramienta", None, ctl, rig); g.empty_display_type = "ARROWS"; g.empty_display_size = 0.12; g.rotation_mode = "QUATERNION"; propiedad(rig, "herramienta", 0, 0, 1, "1: las dos manos van al mango de la guía"); m = []
    for z in ("", "_izq"):
        o = objeto("Guia_mano" + z, None, ctl, g); o.empty_display_size = 0.05; m.append(o); c = bpy.data.objects["Agarre_objeto" + z].constraints.new("COPY_TRANSFORMS"); c.name = "Guía de la herramienta"; c.target = o; conductor(c.id_data, f'constraints["{c.name}"].influence', "h", h=(rig, '["herramienta"]'))
    return g, m


def cuerpo(rig, c, pies, s):
    _, (x, y, z), tr, (la, gi, inc), cab, *_ = c; S.reposo(rig); S.lleva(rig, "torso", (x * s, y * s, z * s)); S.gira(rig, "torso", X, tr); S.gira(rig, "chest", Y, la); S.gira(rig, "chest", Z, gi); S.gira(rig, "chest", X, inc); S.gira(rig, "neck", X, -(tr + inc) * 0.35); S.gira(rig, "head", X, cab - (tr + inc) * 0.25); S.gira(rig, "head", Z, -gi * 0.35)
    for l, (a, b, g) in zip("LR", pies): S.lleva(rig, "foot_ik." + l, (a * s * 0.6, b * s, 0)); S.gira(rig, "foot_ik." + l, Z, g)


def con_herramienta(rig, ctl, nombre):
    D = HERRAMIENTA[nombre]; s = rig["alto"] / 1.7; g, manos = guia(rig, ctl); fps = 30; ad, ac = _graba(rig, nombre); Q = {n: rig[n] for n in ("alcance", "alcance_izq", "agarre", "agarre_izq", "radio_objeto", "radio_objeto_izq", "herramienta")}; claves = [*D["claves"], (D["dura"], *D["claves"][0][1:])]; ga = bpy.data.actions.get("guia_" + nombre)
    if ga: bpy.data.actions.remove(ga)
    ga = bpy.data.actions.new("guia_" + nombre); ga.use_fake_user = True; g.animation_data_create().action = ga; antes = None
    for n, v in (("alcance", 1), ("alcance_izq", 1), ("agarre", 1), ("agarre_izq", 1), ("radio_objeto", D["radio"]), ("radio_objeto_izq", D["radio"]), ("herramienta", 1)): rig[n] = float(v)
    for m, z in zip(manos, D["manos"]): m.location = (0, 0, z)
    for c in claves:
        f = 1 + c[0] * fps; bpy.context.scene.frame_set(int(f)); cuerpo(rig, c, D["pies"], s); S.claves(rig, [b for b in S.MANDOS if "_fk" not in b and not any(b.startswith(d) for d in S.DEDOS.values())], f); q = _mira(c[6], c[7])
        if antes: q.make_compatible(antes)
        antes = q; g.location = Vector(c[5]) * s; g.rotation_quaternion = q; g.keyframe_insert("location", frame=f); g.keyframe_insert("rotation_quaternion", frame=f)
    # cómo coge cada mano el mango: el giro alrededor de él que menos dobla las muñecas y mejor alcanza en todo el recorrido
    esc = bpy.context.scene; fr = [int(1 + c[0] * fps) for c in D["claves"]]; nota = {0: [], 1: []}; angs = [(v, a) for v in (0, 180) for a in range(-180, 180, 20)]      # también con la mano del revés
    def mide(i):
        e = rig.evaluated_get(bpy.context.evaluated_depsgraph_get()); L = ".R" if i == 0 else ".L"; h, a, b = (e.pose.bones[n] for n in ("DEF-hand" + L, "DEF-forearm" + L + ".001", "DEF-upper_arm" + L)); mu = bpy.data.objects["Agarre_muneca" + ("" if i == 0 else "_izq")].evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.translation; dob = np.degrees(h.y_axis.angle(a.y_axis)); f = 1000 * ((e.matrix_world @ h.head) - mu).length; return dob, f
    for an in angs:
        for m in manos: m.rotation_euler = np.radians((an[0], 0, an[1]))
        r = {0: [], 1: []}
        for f in fr:
            esc.frame_set(f)
            for i in (0, 1): r[i].append(mide(i))
        for i in (0, 1): q = np.array(r[i]); nota[i].append(q[:, 0].max() + 0.5 * q[:, 0].mean() + 4 * q[:, 1].max())
    for i, m in enumerate(manos): v, a = angs[int(np.argmin(nota[i]))]; m.rotation_euler = np.radians((v, 0, a))
    r, cara = [], []
    for f in range(1, int(D["dura"] * fps) + 1, 2):
        esc.frame_set(f); r.append([*mide(0), *mide(1)]); dg = bpy.context.evaluated_depsgraph_get(); e = rig.evaluated_get(dg); b = e.pose.bones["DEF-spine.006"]; c = e.matrix_world @ (b.head * 0.45 + b.tail * 0.55); M = g.evaluated_get(dg).matrix_world
        for z in np.linspace(0, 1.15 if D["objeto"] == "pala" else 0.95, 24): cara.append((M @ Vector((0, 0, z)) - c).length)
    libre = min(cara) - 0.088 * rig["escala"]; print(f"  {'bien' if libre > 0 else 'MAL '} la herramienta pasa a {libre * 100:.0f} cm de la cabeza")
    r = np.array(r).max(axis=0); print(f"ACCION {nombre}: muñecas dobladas {r[0]:.0f}° y {r[2]:.0f}° como mucho; las manos se quedan a {r[1]:.1f} y {r[3]:.1f} mm de su sitio")
    rig["accion_" + nombre] = json.dumps({"objeto": D["objeto"], "radio": D["radio"], "carga": D.get("carga")})
    for n, v in Q.items(): rig[n] = v
    gd = g.animation_data; ra = gd.action_slot; gd.action = None
    for t in [t for t in gd.nla_tracks if t.name == "guia · " + nombre]: gd.nla_tracks.remove(t)
    t = gd.nla_tracks.new(); t.name = "guia · " + nombre; q = t.strips.new(nombre, 1, ga); q.action_slot = ra; t.mute = True
    _cierra(rig, ad, ac, nombre, D["dura"])


def graba(nombres):
    from resto import pelo_visible
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE" and "alto" in o); ctl = bpy.data.collections["Mandos"]; sub = bpy.data.objects["piel"].modifiers["Subdivisión"]; pelo_visible(False); sub.show_viewport = False; ocultas = [o for o in bpy.data.collections["Malla"].all_objects if not o.hide_viewport]
    for o in ocultas: o.hide_viewport = True      # medir los huesos no necesita deformar la piel
    for n in nombres:
        con_herramienta(rig, ctl, n)
    for o in ocultas: o.hide_viewport = False
    pelo_visible(True); sub.show_viewport = True; bpy.context.scene.frame_set(1); bpy.ops.wm.save_mainfile(compress=True)


if __name__ == "__main__": bpy.context.preferences.filepaths.save_version = 0; graba(sys.argv[sys.argv.index("--") + 1:])
