"""Las cámaras: una grúa que da la vuelta al personaje y sube o baja (Empty con giro Z y altura), y un dron sobre una curva Bézier
(Follow Path). Las dos miran al pivote con Track To y enfocan la cabeza."""
import bpy
import numpy as np
from mathutils import Matrix, Vector

from agarre import anima
from comun import objeto


def _camara(nombre, col, pivote, rig, lente, f, padre=None):
    c = bpy.data.cameras.new(nombre); c.lens = lente; c.clip_start = 0.02; c.dof.use_dof = True; c.dof.focus_object = rig; c.dof.focus_subtarget = "DEF-spine.006"; c.dof.aperture_fstop = f; o = objeto(nombre, c, col, padre)
    t = o.constraints.new("TRACK_TO"); t.target = pivote; t.track_axis, t.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"; return o


def orbita(col, rig, alto, f0, f1):
    """El pivote, en el centro del personaje; la grúa, su padre de cámara. Vuelta entera, de contrapicado a picado."""
    pi = objeto("Pivote_personaje", None, col); pi.empty_display_type = "SPHERE"; pi.empty_display_size = 0.08; pi.location = (0, 0, alto * 0.56)
    gr = objeto("Grua_orbita", None, col); gr.empty_display_type = "CIRCLE"; gr.empty_display_size = 0.5; gr.location = (0, 0, alto * 0.56); c = _camara("Camara_orbita", col, pi, rig, 60, 2.0, gr); c.location = (0, -3.4 * alto / 1.7, 0)
    anima(gr, "rotation_euler", (f0, 0.0), (f1, 2 * np.pi), indice=2, curva="LINEAR"); anima(gr, "location", (f0, alto * 0.18), (f0 + (f1 - f0) * 0.55, alto * 1.35), (f1, alto * 0.62), indice=2); return pi, gr, c


def dron(col, rig, pivote, alto, f0, f1):
    """Una pasada flotante: entra desde arriba y lejos, y acaba cerca de la cara."""
    cu = bpy.data.curves.new("Vuelo_dron", "CURVE"); cu.dimensions = "3D"; cu.resolution_u = 24; s = cu.splines.new("BEZIER"); q = np.array([(3.4, -3.6, 3.1), (0.9, -3.9, 2.3), (-1.7, -2.4, 1.55), (-0.75, -1.75, 1.02)]) * alto / 1.7; s.bezier_points.add(len(q) - 1)
    for b, p in zip(s.bezier_points, q): b.co = p; b.handle_left_type = b.handle_right_type = "AUTO"
    cu.use_path = True; cu.path_duration = f1 - f0; v = objeto("Vuelo_dron", cu, col); c = _camara("Camara_dron", col, pivote, rig, 45, 2.4); f = c.constraints.new("FOLLOW_PATH"); f.target = v; f.use_fixed_location = True; c.constraints.move(1, 0)
    c.location = (0, 0, 0); f.offset_factor = 0.0; f.keyframe_insert("offset_factor", frame=f0); f.offset_factor = 1.0; f.keyframe_insert("offset_factor", frame=f1); return c


def corta(escena, *planos):
    """Un marcador por plano (fotograma, cámara): Blender cambia de cámara solo al llegar."""
    for f, c in planos: m = escena.timeline_markers.new(c.name, frame=f); m.camera = c
    escena.camera = planos[0][1]


# ---- las de escena.py: cada modo, de dónde a dónde va la cámara alrededor del personaje. Metros para 1,7 m, medidos desde sus pies; él mira a -y
def _orb(t): a = 2 * np.pi * t - 0.35; return (3.3 * np.sin(a), -3.3 * np.cos(a), 1.15 + 0.75 * np.sin(np.pi * t) ** 2)
def _entre(*q): q = np.array(q, float); return lambda t: tuple(np.array([np.interp(t, np.linspace(0, 1, len(q)), q[:, e]) for e in range(3)]))
MODOS = {      # recorrido, a qué altura mira, lente
    "orbital_360": (_orb, 0.88, 32), "contrapicado": (_entre((-1.5, -2.15, 0.28), (0.9, -2.25, 0.34)), 1.12, 26), "dron_aereo": (_entre((4.6, -6.2, 5.6), (1.2, -5.4, 4.2), (-1.6, -4.0, 2.7)), 0.85, 30), "picado": (_entre((-1.4, -2.3, 3.3), (0.6, -2.5, 3.2)), 0.8, 30),
    "estatica": (_entre((-0.9, -3.5, 1.35), (-0.9, -3.5, 1.35)), 0.9, 35), "primer_plano": (_entre((-0.55, -1.35, 1.52), (0.15, -1.30, 1.50)), 1.47, 50), "travelling": (_entre((-2.8, -3.2, 1.3), (2.8, -3.2, 1.3)), 0.95, 32), "acercamiento": (_entre((-0.8, -5.2, 1.8), (-0.4, -2.2, 1.45)), 1.05, 35), "seguimiento": (_entre((1.5, 3.0, 1.7), (-1.5, 3.0, 1.7)), 1.1, 32)}
SINONIMOS = {"orbital": "orbital_360", "orbita": "orbital_360", "360": "orbital_360", "contra_picado": "contrapicado", "low_angle": "contrapicado", "dron": "dron_aereo", "aereo": "dron_aereo", "drone": "dron_aereo", "cenital": "picado", "fija": "estatica", "frontal": "estatica", "plano_general": "estatica", "close_up": "primer_plano", "zoom_in": "acercamiento", "dolly": "acercamiento", "dolly_in": "acercamiento", "lateral": "travelling", "tracking": "seguimiento"}


def _hueco(esc, dg, o, d, lado, largo):
    """Hasta dónde se puede ir desde `o` hacia `d` sin chocar, con 40 cm de margen. Cinco rayos: uno solo se cuela entre dos barras."""
    libre = largo
    for a, b in ((0, 0), (0.10, 0), (-0.10, 0), (0, 0.07), (0, -0.05)):
        bien, p, *_ = esc.ray_cast(dg, o, (d + lado * a + Vector((0, 0, b))).normalized(), distance=largo + 0.4)
        if bien: libre = min(libre, (p - o).length - 0.40)
    return libre


def secuencia(esc, col, rig, alto, modos, total, giro, ancho, quita=(), ras=None):
    """Un plano por modo, repartidos en `total` fotogramas. La cámara no atraviesa nada: desde el personaje se tiran rayos hacia donde
    querría estar y, si hay algo en medio, se queda antes; y todo se suaviza para que no dé tirones. `quita`: lo que no cuenta como obstáculo. `ras(x, y)`: lo más bajo que puede ir ahí una cámara, si el suelo no es llano o hay agua."""
    s = alto / 1.7; ce = objeto("Centro_camaras", None, col); ce.empty_display_size = 0.2; r = ce.constraints.new("COPY_LOCATION"); r.target = rig; lejos = 1.0 if ancho >= 1 else 1.22; cortes = np.linspace(1, total + 1, len(modos) + 1).round().astype(int); planos, G = [], Matrix.Rotation(giro, 3, "Z"); antes = {o: o.hide_viewport for o in quita}; notas = []
    for o in quita: o.hide_viewport = True
    for i, m in enumerate(modos):
        cam, mira_z, lente = MODOS[m]; f0, f1 = cortes[i], cortes[i + 1] - 1; pi = objeto(f"Mira_{i + 1}_{m}", None, col, ce); pi.empty_display_size = 0.08; pi.location = (0, 0, mira_z * s); c = _camara(f"Camara_{i + 1}_{m}", col, pi, rig, lente, 4.0, ce); fr = np.unique(np.r_[np.arange(f0, f1, 5), f1]); mejor_lado = None
        for desvio in (0, 40, -40, 80, -80):      # si desde donde toca algo la obliga a echarse encima, rueda el plano desde otro lado
          de, li, su, ce_ = [], [], [], []; Gd = G @ Matrix.Rotation(np.radians(desvio), 3, "Z")
          for f in fr:
              t = (f - f0) / max(1, f1 - f0); t = t if m == "orbital_360" else t * t * (3 - 2 * t) * 0.6 + 0.4 * t; esc.frame_set(int(f)); dg = bpy.context.evaluated_depsgraph_get(); o = ce.evaluated_get(dg).matrix_world.translation + Vector((0, 0, mira_z * s)); q = Vector(cam(t)) * s; v = Gd @ (Vector((q.x, q.y, q.z - mira_z * s)) * lejos); v0, mejor = v, None
              for sube in (0, 0.5, 1.0, 1.6, 2.3):      # si algo tapa, antes de acercarse prueba a pasar por encima
                  v = v0 + Vector((0, 0, sube * s)); d = v.normalized(); lado = d.cross(Vector((0, 0, 1))).normalized(); l = max(0.9 * s, _hueco(esc, dg, o, d, lado, v.length)) / v.length
                  if mejor is None or l > mejor[0] + 0.12: mejor = (l, v, sube)
                  if l > 0.8 or m == "contrapicado": break
              de.append(v0); li.append(mejor[0]); su.append(mejor[2]); ce_.append(o - Vector((0, 0, mira_z * s)))
          if mejor_lado is None or min(li) > mejor_lado[0] + 0.08: mejor_lado = (min(li), desvio, de, li, su, ce_)
          if min(li) > 0.6: break
        _, desvio, de, li, su, ce_ = mejor_lado
        if desvio: notas.append(f"{m}: rueda girada {desvio}° porque algo tapaba")
        li = np.array(li); W = 4; li2 = np.array([li[max(0, j - W):j + W + 1].min() for j in range(len(li))]); k = np.exp(-0.5 * (np.arange(-W, W + 1) / 2.0) ** 2); li2 = np.convolve(np.pad(li2, W, mode="edge"), k / k.sum(), "valid"); su = np.array([max(su[max(0, j - W):j + W + 1]) for j in range(len(su))], float); su = np.convolve(np.pad(su, W, mode="edge"), k / k.sum(), "valid")
        for f, v, l, z, b in zip(fr, de, li2, su, ce_): p = (v + Vector((0, 0, float(z) * s))) * float(l); p.z = max(p.z + mira_z * s, 0.22 if not ras else float(ras(b.x + p.x, b.y + p.y)) - b.z); c.location = p; c.keyframe_insert("location", frame=int(f)); c.data.lens = lente * float(np.clip(l, 0.55, 1)); c.data.keyframe_insert("lens", frame=int(f))      # si se acerca, abre la lente: el encuadre se mantiene
        if li.min() < 0.98: notas.append(f"{m}: se acerca hasta el {li2.min():.0%} de su distancia para no atravesar nada")
        planos.append((int(f0), c))
    for o, v in antes.items(): o.hide_viewport = v
    corta(esc, *planos); return notas
