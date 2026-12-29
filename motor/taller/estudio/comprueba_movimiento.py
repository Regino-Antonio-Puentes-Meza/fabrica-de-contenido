"""El movimiento de una obra ya montada, medido en los huesos que deforman la piel. Sale con código 1 si algo falla.

    blender -b <obra.blend> --python motor/taller/estudio/comprueba_movimiento.py [-- suelo]     # «suelo»: el suelo es plano, a 0
"""
import json
import sys

import bpy
import numpy as np

mal = []
def mira(que, bien, dato=""):
    print(("  bien  " if bien else "  MAL   ") + que + (f" · {dato}" if dato != "" else ""))
    if not bien: mal.append(que)


esc = bpy.context.scene; plano = "suelo" in sys.argv[sys.argv.index("--"):] if "--" in sys.argv else False
for o in bpy.data.objects:
    for m in o.modifiers: m.show_viewport = m.type == "ARMATURE" and o.type != "MESH"      # solo hacen falta los huesos
gente = [o for o in esc.objects if o.type == "ARMATURE" and "alto" in o and o.animation_data and any(t.name.startswith("locomoción") for t in o.animation_data.nla_tracks)]
H = ["DEF-foot.L", "DEF-foot.R", "DEF-toe.L", "DEF-toe.R", "DEF-spine", "DEF-hand.L", "DEF-hand.R", "DEF-spine.006", "DEF-shin.L", "DEF-shin.R", "DEF-thigh.L", "DEF-thigh.R", "DEF-shin.L.001", "DEF-shin.R.001", "DEF-spine.004"]; N = esc.frame_end; X = {g.name: np.empty((N, len(H), 3)) for g in gente}; AV = {g.name: np.empty((N, 2)) for g in gente}; RU = {g.name: np.empty(N) for g in gente}
for f in range(1, N + 1):
    esc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    for g in gente: e = g.evaluated_get(dg); X[g.name][f - 1] = [e.matrix_world @ e.pose.bones[h].head for h in H]; AV[g.name][f - 1] = e.matrix_world.translation[:2]; RU[g.name][f - 1] = e.matrix_world.to_euler().z
mira("hay alguien a quien medir", bool(gente)); QUIEN = {n: k for k, n in json.loads(esc.get("personajes", "{}")).items()}; TRABAJOS = json.loads(esc.get("trabajos", "{}"))
for g in gente:
    junto = np.ones(N - 1, bool); junto[[int(c) - 1 for c in TRABAJOS.get(QUIEN.get(g.name), {}).get("saltos", []) if 0 < c < N]] = False      # quien trabaja salta en el tiempo cuando cambia el plano: ahí no se compara
    p = X[g.name]; k = g["alto"] / 1.7; bola = p[:, 2:4]; tob = p[:, 0:2]; print(g.name); v = np.linalg.norm(np.diff(p[:, 4], axis=0), axis=1) * 30
    # apoyado: la bola del pie a su altura de reposo sobre lo más bajo que pisa cerca (una zancada: con menos, un pie en el aire parece apoyado)
    r = g.data.bones["DEF-toe.L"].head_local.z; sue = np.zeros((N, 2)) if plano else np.stack([[bola[max(0, i - 10):i + 11, e, 2].min() - r for e in (0, 1)] for i in range(N)]); ap = bola[:, :, 2] - sue - r < 0.006 * k; res = []
    for e in (0, 1):
        q = ap[1:, e] & ap[:-1, e] & junto; res += list(np.linalg.norm(np.diff(bola[:, e, :2], axis=0), axis=1)[q] * 1000)
    res = np.array(res or [0]); mira("los pies apoyados no resbalan", np.percentile(res, 95) < 6 * k, f"{np.percentile(res, 95):.1f} mm por fotograma (el 95 %)")
    if plano: mira("no se hunden en el suelo", bola[:, :, 2].min() - r > -0.008, f"{1000 * (bola[:, :, 2].min() - r):.0f} mm")
    # tirones: cambios de velocidad de un fotograma a otro que un cuerpo no hace
    for n, i, tope in (("la cadera", 4, 40), ("la cabeza", 7, 60), ("la mano izquierda", 5, 160), ("la mano derecha", 6, 160)): a = np.linalg.norm(np.diff(p[:, i], 2, axis=0), axis=1) * 900 * (junto[1:] & junto[:-1]); mira(f"{n} no da tirones", np.percentile(a, 99) < tope * k, f"{np.percentile(a, 99):.0f} m/s² (el 99 %), en el {int(np.argmax(a)) + 2}")
    rod = []
    for a, b, c in ((10, 8, 0), (11, 9, 1)): u, w = p[:, a] - p[:, b], p[:, c] - p[:, b]; rod.append(180 - np.degrees(np.arccos(np.clip((u * w).sum(1) / np.linalg.norm(u, axis=1) / np.linalg.norm(w, axis=1), -1, 1))))
    # erguida: quien anda apoya con la pierna casi recta y quien corre la dobla poco más; agachada, solo si se pide (sigiloso, miedo)
    vh = np.linalg.norm(np.diff(AV[g.name], axis=0, prepend=AV[g.name][:1]), axis=1) * 30; ro = np.where(ap.T, np.array(rod), np.nan)
    for que, q, tope in (("andando", (vh > 0.6) & (vh < 1.8 * k ** 0.5), 38), ("corriendo", vh > 2.4 * k ** 0.5, 48)):
        if np.isfinite(ro[:, q]).sum() > 12: m = float(np.nanmean(ro[:, q])); mira(f"{que}, va erguida", m < tope + 250 * g.get("baja", 0), f"la rodilla que apoya, a {m:.0f}° de media (tope {tope + 250 * g.get('baja', 0):.0f}°)")
    # el tronco casi vertical, los pies a lo ancho de la cadera como mucho y las rodillas al frente (de lado los pies se abren: ahí no se mira el ancho)
    ru = RU[g.name]; de, fr = np.stack([np.cos(ru), np.sin(ru)], 1), np.stack([np.sin(ru), -np.cos(ru)], 1); av = np.diff(AV[g.name], axis=0, append=AV[g.name][-1:]) * 30; recto = np.abs((av * de).sum(1)) < 0.25 * np.abs((av * fr).sum(1)); tr = p[:, 14] - p[:, 4]; inc = np.degrees(np.arctan2((tr[:, :2] * fr).sum(1), tr[:, 2])); cad = np.linalg.norm(p[0, 10] - p[0, 11])
    for que, q, tope in (("andando", (vh > 0.6) & (vh < 1.8 * k ** 0.5) & recto, 5), ("corriendo", (vh > 2.4 * k ** 0.5) & recto, 10)):
        if q.sum() < 12: continue
        m = float(np.median(inc[q])); mira(f"{que}, el tronco no se echa encima", abs(m) < tope + g.get("pecho", 0), f"{m:.1f}° (tope {tope + g.get('pecho', 0):.0f}°)"); x = [((p[:, e, :2] - AV[g.name]) * de).sum(1) for e in (0, 1)]; an = float(np.median(x[0][q & ap[:, 0]]) - np.median(x[1][q & ap[:, 1]])); mira(f"{que}, los pies no se abren más que la cadera", 0.3 * cad < an < 1.05 * cad, f"{100 * an:.0f} cm (caderas, {100 * cad:.0f})")
        for e, l in enumerate(("izquierda", "derecha")):
            c0, r0, t0 = p[:, 10 + e, :2], p[:, 8 + e, :2], p[:, e, :2]; z = (p[:, 10 + e, 2] - p[:, 8 + e, 2]) / (p[:, 10 + e, 2] - p[:, e, 2]); s_ = r0 - c0 - (t0 - c0) * z[:, None]; do = np.linalg.norm(s_, axis=1) > 0.05 * k; q2 = q & do; gi = float(np.degrees(np.median(np.arctan2((s_ * de).sum(1), (s_ * fr).sum(1))[q2]))) if q2.any() else 0.0; mira(f"{que}, la rodilla {l} mira al frente", abs(gi) < 12, f"{gi:.0f}°")
    cerca = 100 * np.linalg.norm(p[:, 0, :2] - p[:, 1, :2], axis=1).min(); mira("los pies no se atraviesan", cerca > 8 * k, f"{cerca:.0f} cm entre tobillos como poco")
    d = np.abs(np.diff(np.array(rod), axis=1)) * junto; q = int(np.argmax(d.max(axis=0))); mira("las rodillas no saltan", d.max() < 42, f"{d.max():.0f}° en un fotograma como mucho, en el {q + 2} ({np.round(np.array(rod)[int(np.argmax(d.max(axis=1))), max(0, q - 3):q + 5]).astype(int).tolist()}); se doblan hasta {np.max(rod):.0f}°")
print("COMPRUEBA:", "TODO BIEN" if not mal else f"FALLA: {mal}"); sys.exit(1 if mal else 0)
