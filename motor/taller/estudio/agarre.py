"""Coger cosas. Un Empty en el centro del objeto dice a dónde va la mano; el IK de Rigify lleva el brazo; los dedos copian el giro
de otro Empty, que se cierra más o menos según el radio de la cosa; y el objeto se queda con la mano por un Child Of. Tres
números en el rig lo mandan todo por drivers: `alcance`, `agarre` y `radio_objeto`. No hay parentesco directo en ningún sitio."""
import bpy
import numpy as np
from mathutils import Matrix, Vector

from comun import conductor, malla, objeto, propiedad
from esqueleto import DEDOS


def prepara(rig, col, k, lado="R"):
    """Va con el personaje: los Empties, las restricciones y sus drivers."""
    z = "" if lado == "R" else "_izq"; L = "." + lado; pb = rig.pose.bones; p = lambda n: (rig, f'["{n}{z}"]')
    propiedad(rig, "alcance" + z, 0, 0, 1, "0: el brazo hace su postura. 1: la mano está en el objeto"); propiedad(rig, "agarre" + z, 0, 0, 1, "Cuánto se han cerrado los dedos. Al pasar de 0,6 el objeto empieza a quedarse con la mano"); propiedad(rig, "radio_objeto" + z, 0.035, 0.005, 0.12, "Radio de la cosa en metros: cuanto más gorda, menos se cierran los dedos")
    en = objeto("Agarre_objeto" + z, None, col); en.empty_display_type = "SPHERE"; en.empty_display_size = 0.04; mu = objeto("Agarre_muneca" + z, None, col, en); mu.empty_display_type = "ARROWS"; mu.empty_display_size = 0.05
    # la mano: hacia dónde van los dedos y a dónde mira la palma, en reposo; y cómo tiene que estar para coger algo de pie
    B = rig.data.bones; m = B["ORG-hand" + L].head_local; f = (B["ORG-f_middle.01" + L].head_local - m).normalized(); an = B["ORG-f_index.01" + L].head_local - B["ORG-f_pinky.01" + L].head_local; n = an.cross(f).normalized(); punta = B["ORG-f_middle.03" + L].tail_local - B["ORG-f_middle.01" + L].head_local
    if n.dot(punta - f * punta.dot(f)) < 0: n.negate()
    s = 1 if lado == "R" else -1; f2 = Vector((s * 0.30, -1, 0.04)).normalized(); n2 = Vector((s, 0.30, -0.06)); n2 = (n2 - f2 * n2.dot(f2)).normalized(); base = lambda a, b: Matrix((a.cross(b), a, b)).transposed()
    n = (n - f * n.dot(f)).normalized(); R = (base(f2, n2) @ base(f, n).inverted()).to_4x4() @ B["hand_ik" + L].matrix_local.to_quaternion().to_matrix().to_4x4(); largo = (B["ORG-f_middle.01" + L].head_local - m).length; mu.rotation_mode = "QUATERNION"; mu.rotation_quaternion = R.to_quaternion()
    for q in range(3): conductor(mu, "location", f"{-f2[q] * largo * 1.02:.6f}+({-n2[q]:.6f})*(r+{0.011 * k:.6f}){-0.009 * k if q == 2 else 0:+.6f}", q, r=p("radio_objeto"))      # la palma, a un radio del centro
    # el brazo: por IK cuando alcanza, y el mando de la mano, en el Empty
    conductor(rig, f'pose.bones["upper_arm_parent{L}"]["IK_FK"]', "1-a", a=p("alcance")); h = pb["hand_ik" + L]
    for t in ("COPY_LOCATION", "COPY_ROTATION"): c = h.constraints.new(t); c.name = "Agarre: " + ("sitio" if t.endswith("LOCATION") else "giro"); c.target = mu
    # los dedos: Copy Rotation del Empty de cierre, sumado a lo que haga la postura
    ci = objeto("Agarre_cierre" + z, None, col); ci.empty_display_size = 0.03; ci.location = (0.5 * -s, 0, 0.1); conductor(ci, "rotation_euler", f"{rig['cierra']:.0f}*g*max(0.12,1.02-{9.5 / k:.4f}*r)", 0, g=p("agarre"), r=p("radio_objeto"))
    for d in DEDOS.values():
        for j, w in ((1, 0.62), (2, 1.0), (3, 0.72)):
            c = pb[f"{d}.0{j}{L}"].constraints.new("COPY_ROTATION"); c.name = "Agarre: cierre"; c.target = ci; c.owner_space = c.target_space = "LOCAL"; c.use_y = c.use_z = False; c.mix_mode = "ADD"; c.influence = w * (0.55 if d == "thumb" else 1)
    return en


def fija(ob, rig, lado="R"):
    """El objeto se queda con la mano por Child Of. Se llama con la mano ya puesta en él (alcance 1): ahí se guarda la inversa y
    no pega ningún salto. La influencia sube sola, con el agarre."""
    r = rig.evaluated_get(bpy.context.evaluated_depsgraph_get()); c = ob.constraints.new("CHILD_OF"); c.name = "Agarre: en la mano"; c.target = rig; c.subtarget = "DEF-hand." + lado; c.inverse_matrix = (r.matrix_world @ r.pose.bones["DEF-hand." + lado].matrix).inverted()
    conductor(ob, f'constraints["{c.name}"].influence', "min(1,max(0,(g-0.6)/0.3))", g=(rig, '["agarre' + ("" if lado == "R" else "_izq") + '"]')); return c


def anima(dueno, ruta, *claves, indice=-1, curva="BEZIER"):
    """Claves (fotograma, valor) con entrada y salida suaves."""
    for f, v in claves:
        if ruta.startswith("["): dueno[ruta[2:-2]] = float(v)
        else:
            x = getattr(dueno, ruta)
            if indice >= 0: x[indice] = v
            else: setattr(dueno, ruta, v)
        dueno.keyframe_insert(ruta, index=indice, frame=f)
    ad = dueno.animation_data; capa = ad.action.layers[0].strips[0].channelbag(ad.action_slot)
    for fc in capa.fcurves:
        if fc.data_path == ruta and indice in (-1, fc.array_index):
            for q in fc.keyframe_points: q.interpolation = curva; q.easing = "EASE_IN_OUT"; q.handle_left_type = q.handle_right_type = "AUTO_CLAMPED"
            fc.update()


def taza(col, k, radio, alto):
    N = 40; pe = [(0.0, 0.0), (0.80, 0.0), (0.93, 0.03), (0.97, 0.12), (1.0, 0.95), (0.985, 1.0), (0.95, 1.0), (0.92, 0.95), (0.89, 0.14), (0.0, 0.10)]; an = np.linspace(0, 2 * np.pi, N, endpoint=False); vs, fs = [], []
    for r, z in pe: vs += [(radio * max(r, 1e-4) * np.cos(a), radio * max(r, 1e-4) * np.sin(a), alto * (z - 0.5)) for a in an]
    for i in range(len(pe) - 1): fs += [(i * N + j, i * N + (j + 1) % N, (i + 1) * N + (j + 1) % N, (i + 1) * N + j) for j in range(N)]
    b = len(vs); M, Q = 20, 10; r2, g = alto * 0.30, 0.0045 * k                       # el asa, al otro lado de la palma
    for i in range(M + 1):
        a = np.pi * (i / M - 0.5) * 1.08; c = np.array([radio * 0.95 + r2 * 0.95 * np.cos(a), 0, r2 * np.sin(a)]); u = np.array([np.cos(a), 0, np.sin(a)]); vs += [tuple(c + g * (np.cos(t) * u + np.sin(t) * np.array([0, 1, 0]))) for t in np.linspace(0, 2 * np.pi, Q, endpoint=False)]
    for i in range(M): fs += [(b + i * Q + j, b + (i + 1) * Q + j, b + (i + 1) * Q + (j + 1) % Q, b + i * Q + (j + 1) % Q) for j in range(Q)]
    return malla("Taza", vs, fs, col)
