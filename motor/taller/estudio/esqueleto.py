"""El esqueleto de Rigify a la medida del personaje, y sus posturas. El metarig humano se ajusta a los huesos de persona.py; los
pesos pasan a los huesos DEF. Las posturas son acciones de un fotograma: van a la biblioteca de poses y, cada una, en su pista NLA."""
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

from comun import coleccion, conductor, coords, mete, propiedad, suave

DEDOS = {"index": "f_index", "middle": "f_middle", "ring": "f_ring", "pinky": "f_pinky", "thumb": "thumb"}
_1 = {"pelvis": "spine", "spine_01": "spine.001", "spine_02": "spine.002", "spine_03": "spine.003", "head": "spine.006"}
_LADO = {"clavicle": "shoulder", "hand": "hand", "foot": "foot", "ball": "toe"}
_PARTIDOS = {"upperarm": "upper_arm", "lowerarm": "forearm", "thigh": "thigh", "calf": "shin"}      # Rigify los parte en dos: el giro se reparte


def genera(viejo, piel, col, nombre):
    """El rig de control de Rigify. Devuelve (rig, metarig)."""
    B = {b.name: (b.head_local.copy(), b.tail_local.copy()) for b in viejo.data.bones}; bpy.ops.object.select_all(action="DESELECT"); antes = set(bpy.data.objects)
    bpy.ops.object.armature_human_metarig_add(); meta = bpy.context.object; meta.location = (0, 0, 0); meta.name = nombre + "_metarig"; bpy.ops.object.mode_set(mode="EDIT"); e = meta.data.edit_bones
    def quita(b):
        for c in list(b.children): quita(c)
        e.remove(b)
    for n in ("face", "breast.L", "breast.R", "pelvis.L", "pelvis.R"):      # la cara va con Shape Keys, no con huesos
        if n in e: quita(e[n])
    def pon(n, a, b): e[n].head, e[n].tail = a, b
    H = lambda n: B[n][0]; medio = H("neck_01").lerp(H("head"), 0.5); cadena = [H("pelvis"), H("spine_01"), H("spine_02"), H("spine_03"), H("neck_01"), medio, H("head"), B["head"][1]]
    for i, n in enumerate(["spine", "spine.001", "spine.002", "spine.003", "spine.004", "spine.005", "spine.006"]): pon(n, cadena[i], cadena[i + 1])
    for l, L in (("l", "L"), ("r", "R")):
        h = lambda n: H(f"{n}_{l}"); s = 1 if l == "l" else -1; pon("shoulder." + L, h("clavicle"), h("clavicle").lerp(h("upperarm"), 0.92)); pon("upper_arm." + L, h("upperarm"), h("lowerarm")); pon("forearm." + L, h("lowerarm"), h("hand")); pon("hand." + L, h("hand"), h("hand").lerp(h("middle_01"), 0.85))
        for i, d in enumerate(("index", "middle", "ring", "pinky")): pon(f"palm.0{i + 1}.{L}", h("hand").lerp(h(d + "_01"), 0.25), h("hand").lerp(h(d + "_01"), 0.9))
        for d, D in DEDOS.items():
            pts = [h(f"{d}_01"), h(f"{d}_02"), h(f"{d}_03"), B[f"{d}_03_{l}"][1]]
            for i in range(3): pon(f"{D}.0{i + 1}.{L}", pts[i], pts[i + 1])
            eje = (pts[1] - pts[0]).cross(pts[3] - pts[2])
            for i in range(3): b = e[f"{D}.0{i + 1}.{L}"]; b.align_roll(eje.cross(b.vector))      # el eje X, el de cerrar el dedo
        pon("thigh." + L, h("thigh"), h("calf")); pon("shin." + L, h("calf"), h("foot")); pon("foot." + L, h("foot"), h("ball")); pon("toe." + L, h("ball"), B["ball_" + l][1]); t = h("foot"); z = h("ball").z - 0.008
        pon("heel.02." + L, (t.x - 0.035, t.y + 0.035, z), (t.x + 0.035, t.y + 0.035, z))
    bpy.ops.object.mode_set(mode="POSE"); bpy.ops.pose.rigify_generate(); bpy.ops.object.mode_set(mode="OBJECT")
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE" and o not in antes and o != meta); rig.name = nombre + "_rig"; mete(rig, col); rig.show_in_front = True; ap = coleccion("Metarig (para regenerar)"); mete(meta, ap); ap.hide_render = True; bpy.context.view_layer.layer_collection.children[ap.name].exclude = True
    # la malla se queda con los huesos DEF
    for o in [o for o in bpy.data.objects if o.type == "MESH" and any(m.type == "ARMATURE" and m.object == viejo for m in o.modifiers)]:
        pesos(o, B); o.parent = rig
        for m in o.modifiers:
            if m.type == "ARMATURE": m.object = rig
    for o in list(viejo.children): o.parent = rig
    bpy.data.objects.remove(viejo); return rig


def pesos(o, B):
    p = coords(o.data.shape_keys.key_blocks[0].data if o.data.shape_keys else o.data.vertices); W = {}; nombres = {g.index: g.name for g in o.vertex_groups}
    for v in o.data.vertices:
        for g in v.groups: W.setdefault(nombres[g.group], []).append((v.index, g.weight))
    otros = {n: W.pop(n) for n in list(W) if n not in B}; o.vertex_groups.clear(); grupos = {}      # los que no son de un hueso (la piel tapada) se quedan como están
    for n, lista in otros.items():
        g = o.vertex_groups.new(name=n); g.add([i for i, _ in lista], 1.0, "REPLACE")
    def suma(n, i, w):
        if w > 1e-4: (grupos.get(n) or grupos.setdefault(n, o.vertex_groups.new(name="DEF-" + n))).add([int(i)], float(w), "ADD")
    for n, lista in W.items():
        base, l = (n[:-2], n[-1].upper()) if n[-2:] in ("_l", "_r") else (n, ""); d = base.split("_")[0]
        if n in _1 or n == "Root": [suma(_1.get(n, "spine"), i, w) for i, w in lista]; continue
        if n == "neck_01" or base in _PARTIDOS:                # dos huesos: el peso cruza de uno a otro a mitad de camino
            a, b = ("spine.004", "spine.005") if n == "neck_01" else (f"{_PARTIDOS[base]}.{l}", f"{_PARTIDOS[base]}.{l}.001"); h0, h1 = (np.array(x) for x in B[n]); eje = h1 - h0
            for i, w in lista: t = suave(0.3, 0.7, float((p[i] - h0) @ eje / (eje @ eje))); suma(a, i, w * (1 - t)); suma(b, i, w * t)
        else: q = f"{_LADO[base]}.{l}" if base in _LADO else f"{DEDOS[d]}.{base[-2:]}.{l}"; [suma(q, i, w) for i, w in lista]


# ---- mover huesos pensando en el mundo, no en los ejes de cada uno
def _ya(): bpy.context.view_layer.update()


def gira(rig, n, eje, grados):
    pb = rig.pose.bones[n]; _ya(); M = pb.matrix.copy(); c = M.translation.copy(); pb.matrix = Matrix.Translation(c) @ Matrix.Rotation(np.radians(grados), 4, Vector(eje)) @ Matrix.Translation(-c) @ M; _ya()


def apunta(rig, n, hacia, tuerce=0):
    """El hueso mira hacia ahí, sin torcerse más de lo que ya iba (y `tuerce` grados sobre sí mismo)."""
    pb = rig.pose.bones[n]; _ya(); M = pb.matrix.copy(); d = Vector(hacia).normalized(); q = Quaternion(d, np.radians(tuerce)) @ M.col[1].xyz.normalized().rotation_difference(d); R = q.to_matrix().to_4x4() @ M.to_quaternion().to_matrix().to_4x4(); R.translation = M.translation; pb.matrix = R; _ya()


def lleva(rig, n, d):
    pb = rig.pose.bones[n]; _ya(); M = pb.matrix.copy(); M.translation += Vector(d); pb.matrix = M; _ya()


def reposo(rig):
    for b in rig.pose.bones: b.matrix_basis = Matrix.Identity(4)
    _ya()


# Cada postura es asimétrica: el peso en una pierna, la cadera de ese lado más alta y los hombros al contrario. Grados y metros
# (para 1,7 m). `cad`: a dónde va la cadera [x, z] y cuánto se ladea; `pecho`: ladeo, giro; `pies`: [x, y, giro] de cada uno
POSTURAS = {
    "peso_izquierda": dict(cad=(0.040, -0.012, -5), pecho=(6, -4, 2), cabeza=(-4, 6, 2), pieL=(-0.075, 0.0, 6), pieR=(0.045, -0.055, -24), hombros=(-3, 4),
                           brazoL=((0.26, 0.05, -1), (0.12, -0.34, -1), 10), brazoR=((-0.30, 0.00, -1), (-0.08, -0.48, -1), -10)),
    "peso_derecha": dict(cad=(-0.042, -0.014, 6), pecho=(-7, 7, 1), cabeza=(5, -10, 0), pieL=(-0.040, -0.075, 28), pieR=(0.080, 0.01, -5), hombros=(5, -3),
                         brazoL=((0.32, -0.04, -1), (0.05, -0.62, -1), 15), brazoR=((-0.24, 0.07, -1), (-0.14, -0.26, -1), -10)),
    "mano_en_la_cadera": dict(cad=(0.046, -0.014, -7), pecho=(8, -8, -1), cabeza=(-6, 10, 1), pieL=(-0.080, 0.0, 4), pieR=(0.030, -0.03, -32), hombros=(-2, 7),
                              brazoL=((0.30, 0.02, -1), (0.10, -0.40, -1), 10), brazoR=((-0.86, 0.32, -0.72), (0.74, -0.42, -0.44), -60)),
    "relajado": dict(cad=(0.012, -0.006, -2), pecho=(2, 5, 3), cabeza=(2, -4, 4), pieL=(-0.050, -0.02, 12), pieR=(0.062, 0.02, -9), hombros=(1, -2),
                     brazoL=((0.22, 0.03, -1), (0.08, -0.22, -1), 5), brazoR=((-0.24, -0.03, -1), (-0.02, -0.42, -1), -15)),
}


def posa(rig, P, k=1.0):
    """Pone la postura en los mandos de Rigify: tronco, pies por IK y brazos por FK."""
    reposo(rig); X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1); x, z, lad = P["cad"]; lleva(rig, "torso", (x * k, 0.004 * k, z * k)); gira(rig, "hips", Y, lad)
    a, g, i = P["pecho"]; gira(rig, "chest", Y, a); gira(rig, "chest", Z, g); gira(rig, "chest", X, i); a, g, i = P["cabeza"]; gira(rig, "neck", Y, a * 0.4); gira(rig, "head", Y, a * 0.6); gira(rig, "head", Z, g); gira(rig, "head", X, i)
    for l in "LR":
        dx, dy, g = P["pie" + l]; lleva(rig, "foot_ik." + l, (dx * k, dy * k, 0)); gira(rig, "foot_ik." + l, Z, g)
        gira(rig, "shoulder." + l, Y, P["hombros"]["LR".index(l)]); b, an, tw = P["brazo" + l]; apunta(rig, "upper_arm_fk." + l, b); apunta(rig, "forearm_fk." + l, an, tw)
        for D, q in (("f_index", 9), ("f_middle", 14), ("f_ring", 18), ("f_pinky", 21), ("thumb", 6)):      # los dedos, sin tensar
            for j in (1, 2, 3): b = rig.pose.bones[f"{D}.0{j}.{l}"]; b.rotation_mode = "XYZ"; b.rotation_euler.x += np.radians(q * (0.7 if j == 1 else 1)) * rig["cierra"]
    _ya()


def mandos_de_dedos(rig):
    """Hacia qué lado de su eje X se cierra un dedo en este rig (+1 o -1): se prueba con el corazón, midiendo si la punta se acerca."""
    b = rig.pose.bones["f_middle.02.L"]; b.rotation_mode = "XYZ"; M = rig.pose.bones["DEF-hand.L"]; d = []
    for q in (-0.6, 0.6): b.rotation_euler.x = q; _ya(); d.append((rig.pose.bones["DEF-f_middle.03.L"].tail - M.head).length)
    b.rotation_euler.x = 0; _ya(); rig["cierra"] = 1.0 if d[1] < d[0] else -1.0


def claves(rig, huesos, f):
    for n in huesos:
        b = rig.pose.bones[n]; b.keyframe_insert("location", frame=f, group=n); b.keyframe_insert({"QUATERNION": "rotation_quaternion", "AXIS_ANGLE": "rotation_axis_angle"}.get(b.rotation_mode, "rotation_euler"), frame=f, group=n)


MANDOS = ["torso", "hips", "chest", "neck", "head"] + [f"{n}.{l}" for l in "LR" for n in ["foot_ik", "shoulder", "upper_arm_fk", "forearm_fk"] + [f"{d}.0{j}" for d in DEDOS.values() for j in (1, 2, 3)]]


def posturas(rig, k, activa="peso_izquierda"):
    """Las posturas como acciones: marcadas como recurso (Pose Library) y en pistas NLA. Suena solo la `activa`; cambiar de postura
    es silenciar una pista y abrir otra. Encima, una respiración en bucle que se suma a la que haya."""
    for l in "LR": rig.pose.bones["upper_arm_parent." + l]["IK_FK"] = 1.0
    ad = rig.animation_data or rig.animation_data_create(); ad.use_nla = False      # sin NLA mientras se graban: si no, la pista abierta se cuela en las demás
    for n, P in POSTURAS.items():
        ac = bpy.data.actions.new("postura_" + n); ad.action = ac; posa(rig, P, k); claves(rig, MANDOS, 1); ac.use_fake_user = True; ac.asset_mark(); ac.asset_data.description = "Postura de pie asimétrica: " + n.replace("_", " "); ac.asset_data.tags.new("postura")
        ranura = ad.action_slot; ad.action = None; t = ad.nla_tracks.new(); t.name = "postura · " + n; s = t.strips.new(n, 1, ac); s.action_slot = ranura; s.extrapolation = "HOLD"; t.mute = n != activa
    reposo(rig); ac = bpy.data.actions.new("respira"); ad.action = ac
    for f in range(0, 97, 12):
        c = np.sin(f / 96 * 2 * np.pi); reposo(rig); gira(rig, "chest", (1, 0, 0), -1.1 * c); lleva(rig, "torso", (0.0035 * k * np.sin(f / 96 * 2 * np.pi + 0.8), 0, 0.0015 * k * c)); gira(rig, "head", (1, 0, 0), 0.8 * c)
        for l in "LR": gira(rig, "shoulder." + l, (0, 1, 0), (-0.9 if l == "L" else 0.9) * c)
        claves(rig, ["torso", "chest", "head", "shoulder.L", "shoulder.R"], 1 + f)
    ranura = ad.action_slot; ad.action = None; t = ad.nla_tracks.new(); t.name = "respira (se suma)"; s = t.strips.new("respira", 1, ac); s.action_slot = ranura; s.blend_type = "COMBINE"; s.extrapolation = "HOLD_FORWARD"; s.repeat = 20; reposo(rig); ad.use_nla = True; _ya()


def cambia_postura(rig, n):
    for t in rig.animation_data.nla_tracks:
        if t.name.startswith("postura"): t.mute = t.name != "postura · " + n
    _ya()
