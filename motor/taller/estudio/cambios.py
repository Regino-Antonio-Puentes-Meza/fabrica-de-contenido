"""Los cambios: cosas que se arman, se deshacen o se convierten en otras, y lugares que cambian de forma, de hora y de luz sin cortar.

Todo son claves de animación normales (se ven y se tocan en Blender) y salen de los fotogramas que se le den: un render repartido entre
máquinas da lo mismo. Los tiempos van en segundos."""
import json
import re

import bpy
import numpy as np

from comun import coloca, lineal, nodos, objeto

FPS = 30
CIELOS = {      # horizonte, cenit, nubes (luz y sombra), cuánta nube, fuerza del cielo; sol: color, energía, altura y giro en grados, tamaño
    "atardecer_rosa": ("#f2b9a8", "#5a78bf", "#ff9fae", "#7d7fb0", 0.42, 0.75, "#ffb48a", 1.3, 9, -60, 3.0),
    "manana_andina": ("#cfe3f2", "#2f6cb8", "#ffffff", "#b9c8d8", 0.30, 0.95, "#fff1d6", 4.2, 42, 48, 0.8),
    "noche_clara": ("#22335a", "#070c1c", "#2d3a5c", "#0d1428", 0.25, 0.35, "#9db8e8", 0.8, 38, -30, 1.0),
    "mediodia": ("#d6e8f4", "#3f7cc4", "#ffffff", "#c4d0dc", 0.25, 0.95, "#fffaf0", 4.6, 64, 30, 0.6),
}


def de_cielo(q):
    """Los números de un cielo: el que se llama así en CIELOS, o la hora y el tiempo de `clima.py` («tarde», «mañana nublada», «noche despejada»)."""
    import clima as CL
    from variacion import limpio
    k = limpio(q)
    if k in CIELOS: return CIELOS[k]
    w = [CL.SINONIMO.get(y, y) for x in (k, *k.split("_")) for y in (x, re.sub("a$", "o", x))]; h, c = (next((x for x in w if x in t), None) for t in (CL.HORAS, CL.CONDICION))
    if not h and not c: raise ValueError(f"no hay un cielo «{q}». Hay {', '.join(CIELOS)}; o una hora ({', '.join(CL.HORAS)}), con su tiempo si no está despejado ({', '.join(CL.CONDICION)})")
    alt, csol, hor, cen = CL.HORAS[h or "tarde"]; sol, tam, luz, nubes, _ = CL.CONDICION[c or "soleado"]; k, noche = 0.86 if c in ("lluvia", "tormenta") else 0.75 * max(0.0, nubes - 0.2), h == "noche"; gris = lambda x: "#" + "".join(f"{round(int(x[i:i + 2], 16) * (1 - k) + g * k * (0.2 if noche else 1)):02x}" for i, g in zip((1, 3, 5), {"lluvia": (0x7c, 0x88, 0x95), "tormenta": (0x66, 0x71, 0x7e)}.get(c, (0xb4, 0xba, 0xc2))))      # unas nubes que traen agua no son blancas
    return (gris(hor), gris(cen), "#2d3a5c" if noche else gris("#ffffff"), "#0d1428" if noche else gris("#c0ccd8"), nubes, (0.4 if noche else 1.0) * luz * 1.05, csol, (0.2 if noche else 1.0) * sol, alt, 38, max(0.6, tam))


def _claridad(q):
    """La claridad media de un cielo (la de sus colores por su fuerza): alrededor de 0,5 la de un día de sol."""
    ho, ce, nl, ns, cub, fz = q[:6]; y = lambda h: float(np.dot(lineal(h)[:3], (0.2126, 0.7152, 0.0722))); return fz * ((1 - cub) * (y(ho) + y(ce)) + cub * (y(nl) + y(ns))) / 2


def _azul_de_mas(q, tope=2.1):
    """Cuánto hay que quitarle de color a la luz de un cielo para que lo blanco a la sombra no salga azul de pintura: de 0 a 1. Un cielo despejado da, sobre un suelo blanco, unas dos veces más azul que rojo; estos, vistos en la foto como tienen que verse,
    daban de tres a cinco (medido, 30-12-2026). La noche se queda azul."""
    ho, ce, nl, ns, cub = (np.array(lineal(x)[:3]) if isinstance(x, str) else x for x in q[:5]); w = float(np.clip((cub - 0.2) / 0.75, 0, 1)) ** 1.6; r, g, b = (1 - w) * (0.09 * ho + 0.91 * ce) + w * (nl + ns) / 2; y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return 0.0 if y < 0.03 else float(np.clip((b - tope * r) / max(1e-6, (b - y) + tope * (y - r)), 0, 1))


def f(t): return 1 + t * FPS


def curvas(dato):
    """Las curvas de animación de un dato (con las acciones por capas de Blender 4.4 en adelante). Las de un nudo o una Shape Key están en su árbol o en su malla."""
    ad = dato.id_data.animation_data
    return ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves if ad and ad.action else []


def clave(dato, ruta, valores, interp="BEZIER", facil="AUTO", indice=-1):
    """`valores`: [(segundo, valor)…] para una propiedad de un objeto, de una Shape Key («value») o de la entrada o salida de un nudo («default_value»)."""
    cu = dato.path_from_id(ruta) if not ruta.startswith('["') else None
    for t, v in valores:
        if cu is None: dato[ruta[2:-2]] = v
        elif indice >= 0: getattr(dato, ruta)[indice] = v
        else: setattr(dato, ruta, v)
        dato.keyframe_insert(ruta, index=indice, frame=f(t))
    for c in curvas(dato):
        if c.data_path == (cu or ruta) and (indice < 0 or c.array_index == indice):
            for k in c.keyframe_points: k.interpolation = interp; k.easing = facil


def ola(objetos, desde, dura, centro=0.0, eje=1):
    """Cuándo le toca a cada objeto: una ola que sale de `centro` a lo largo de un eje y llega al último en `dura` segundos."""
    d = np.array([abs(o.location[eje] - centro) for o in objetos]); return desde + dura * d / max(1e-6, d.max())


def deshace(objetos, cuando, az, dura=1.1, cae=9.0, aparta=1.2, giro=2.2):
    """Se sueltan y caen dando vueltas, cada uno a su hora, hasta desaparecer."""
    for o, t in zip(objetos, cuando):
        p, r, s = o.location.copy(), o.rotation_euler.copy(), o.scale.copy(); lado = np.sign(p.x) if abs(p.x) > 0.2 else az.choice([-1, 1]); g = az.normal(0, giro, 3)
        fin = (p.x + lado * aparta * az.uniform(0.8, 1.4), p.y + az.normal(0, 0.4), p.z - cae * az.uniform(0.8, 1.2))
        for e in range(3): clave(o, "location", [(t, p[e]), (t + dura, fin[e])], "QUAD" if e < 2 else "CUBIC", "EASE_OUT" if e < 2 else "EASE_IN", e)      # primero se aparta y luego cae
        clave(o, "rotation_euler", [(t, r), (t + dura, [a + b for a, b in zip(r, g)])], "SINE", "EASE_IN"); clave(o, "scale", [(t + dura * 0.55, s), (t + dura, (0, 0, 0))], "QUAD", "EASE_IN"); _apaga(o, t + dura, True)


def arma(objetos, cuando, az, dura=0.45, desde=(0, 0, -0.6), giro=0.8):
    """Llegan a su sitio desde `desde`, creciendo, con un pequeño rebote."""
    for o, t in zip(objetos, cuando):
        p, r, s = o.location.copy(), o.rotation_euler.copy(), o.scale.copy(); q = az.uniform(0.7, 1.3); clave(o, "location", [(t, [a + b * q for a, b in zip(p, desde)]), (t + dura, p)], "BACK", "EASE_OUT"); clave(o, "rotation_euler", [(t, [a + b for a, b in zip(r, az.normal(0, giro, 3))]), (t + dura, r)], "CUBIC", "EASE_OUT"); clave(o, "scale", [(t, (0, 0, 0)), (t + dura * 0.8, s)], "CUBIC", "EASE_OUT"); _apaga(o, t, False)


def _apaga(o, t, despues):
    """Fuera del render antes de aparecer (o después de irse): lo que no está no cuesta."""
    for q, v in ((t - 1 / FPS, not despues), (t + 1 / FPS if despues else t, despues)): o.hide_render = v; o.keyframe_insert("hide_render", frame=round(f(q)))


def teje(sogas, cuando, dura=0.9, desde=0.5):
    """Las sogas crecen a lo largo, desde el punto `desde` (0 a 1) hacia las dos puntas."""
    for o, t in zip(sogas, cuando): clave(o.data, "bevel_factor_start", [(t, desde), (t + dura, 0.0)], "SINE", "EASE_IN_OUT"); clave(o.data, "bevel_factor_end", [(t, desde), (t + dura, 1.0)], "SINE", "EASE_IN_OUT"); _apaga(o, t, False)


def hunde(objetos, cuando, dura=1.4, baja=3.0):
    """Los edificios (con el origen en el suelo) se recogen hacia abajo hasta quedar en nada."""
    for o, t in zip(objetos, cuando): p = o.location.copy(); clave(o, "scale", [(t, o.scale.copy()), (t + dura, (0.92, 0.92, 0.0))], "CUBIC", "EASE_IN_OUT"); clave(o, "location", [(t, p), (t + dura, (p.x, p.y, p.z - baja))], "CUBIC", "EASE_IN"); _apaga(o, t + dura, True)


def crece(objetos, cuando, dura=0.8):
    for o, t in zip(objetos, cuando): s = o.scale.copy(); clave(o, "scale", [(t, (0, 0, 0)), (t + dura, s)], "BACK", "EASE_OUT"); _apaga(o, t, False)


def transforma(terreno, a, desde, hasta):
    """El suelo pasa a su Shape Key `a`; la propiedad `cambio` (su material) lo acompaña."""
    k = terreno.data.shape_keys; b = k.key_blocks[a]
    for t, v in ((desde, 0.0), (hasta, 1.0)): b.value = v; b.keyframe_insert("value", frame=f(t))
    for c in curvas(k):
        for q in c.keyframe_points: q.interpolation, q.easing = "CUBIC", "EASE_IN_OUT"
    clave(terreno, '["cambio"]', [(desde, 0.0), (desde + 0.8 * (hasta - desde), 1.0)], "SINE", "EASE_IN_OUT")


def cielo(esc, col, *claves):
    """El cielo y el sol, por momentos: cielo(esc, col, (0, "atardecer_rosa"), ((3, 5.5), "manana_andina")). Cada momento es el segundo en
    que está, o el tramo (desde, hasta) en que llega. Un cielo de CIELOS, o una hora con su tiempo: «tarde», «mañana nublada»."""
    w = bpy.data.worlds.new("Cielo"); esc.world = w; w.use_nodes = True; w.cycles.sampling_method = "MANUAL"; w.cycles.sample_map_resolution = 256; t = w.node_tree; t.nodes.clear(); n = nodos(t); v = n("ShaderNodeTexCoord").outputs["Generated"]; z = n("ShaderNodeSeparateXYZ", _ent={"Vector": v}).outputs["Z"]; mez = lambda q, a, b: n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": q, 6: a, 7: b}).outputs[2]; ram = lambda x, a, b: n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": x, "From Min": a, "From Max": b}).outputs[0]
    pl = n("ShaderNodeVectorMath", operation="DIVIDE", _ent={0: v, 1: n("ShaderNodeCombineXYZ", _ent={k: n("ShaderNodeMath", operation="MAXIMUM", _ent={0: n("ShaderNodeMath", operation="ADD", _ent={0: z, 1: 0.12}).outputs[0], 1: 0.05}).outputs[0] for k in "XYZ"}).outputs[0]}).outputs[0]; nu = n("ShaderNodeTexNoise", _ent={"Vector": pl, "Scale": 0.55, "Detail": 8.0, "Roughness": 0.52, "Distortion": 0.5}).outputs[0]; c = None; l = bpy.data.lights.new("Sol", "SUN"); sol = objeto("Sol", l, col); en, co, an, gi, fu, luces = [], [], [], [], [], []; lp = n("ShaderNodeLightPath").outputs; mf = lambda op, a, b: n("ShaderNodeMath", operation=op, _ent={0: a, 1: b}); alumbra = mf("SUBTRACT", 1.0, mf("MAXIMUM", mf("MAXIMUM", lp["Is Camera Ray"], lp["Is Glossy Ray"]).outputs[0], lp["Is Transmission Ray"]).outputs[0]).outputs[0]      # lo que llega a las cosas como luz; el cielo que se ve, en la foto o en un reflejo, no cambia
    for cu, cual in claves:
        a, b = cu if isinstance(cu, tuple) else (cu, cu); ho, ce, nl, ns, cub, fz, sc, se, alt, gir, tam = de_cielo(cual); luces.append([float(a), float(b), _claridad(de_cielo(cual)), float(se), float(cub), float(fz)]); q = mez(ram(z, -0.02, 0.55), lineal(ho), lineal(ce)); q = mez(n("ShaderNodeMath", operation="MULTIPLY", _ent={0: ram(nu, 0.72 - 0.5 * cub, 0.90 - 0.5 * cub), 1: ram(z, 0.0, 0.10)}).outputs[0], q, mez(ram(nu, 0.45, 0.75), lineal(nl), lineal(ns))); de_mas = _azul_de_mas(de_cielo(cual))
        if de_mas > 0.02: m = mf("MULTIPLY", alumbra, de_mas); m.name = m.label = "Azul que se le quita a su luz · " + cual; q = mez(m.outputs[0], q, n("ShaderNodeRGBToBW", _ent={"Color": q}).outputs[0])
        if c is None: c = q
        else: m = n("ShaderNodeValue"); m.name = "Cambio de cielo a " + cual; s = m.outputs[0]; [(setattr(s, "default_value", x), s.keyframe_insert("default_value", frame=f(y))) for y, x in ((a, 0.0), (b, 1.0))]; c = mez(s, c, q)
        for lista, x in ((en, se), (co, lineal(sc)[:3]), (an, np.radians(tam)), (gi, (np.radians(90 - alt), 0, np.radians(gir))), (fu, fz)):
            if lista and a != b: lista.append((a, lista[-1][1]))
            lista.append((b, x))
    w["luces"] = json.dumps(luces); clave(l, "energy", en, "SINE", "EASE_IN_OUT"); clave(l, "color", co); clave(l, "angle", an); clave(sol, "rotation_euler", gi, "SINE", "EASE_IN_OUT"); fo = n("ShaderNodeBackground", _ent={"Color": c}); s = fo.inputs["Strength"]
    for y, x in fu: s.default_value = x; s.keyframe_insert("default_value", frame=f(y))
    t.links.new(fo.outputs[0], n("ShaderNodeOutputWorld").inputs[0]); coloca(t); return sol


def sol_por_la_calle(sol, calle):
    """El sol, a lo largo de la calle en que pasa todo (clima.por_la_calle), venga de delante o de detrás: de través, con casas a los dos lados, no llega al suelo."""
    import clima as CL
    def z(x, g):
        t = np.radians(CL.por_la_calle(calle, 90 - np.degrees(x))); g = (g + np.pi) % (2 * np.pi) - np.pi; return float(np.clip(g, -t, t) if abs(g) <= np.pi / 2 else np.sign(g) * (np.pi - min(np.pi - abs(g), t)))
    c = {q.array_index: q for q in curvas(sol) if q.data_path == "rotation_euler"}
    if {0, 2} <= c.keys():
        for a, b in zip(c[0].keyframe_points, c[2].keyframe_points): b.co.y = z(a.co.y, b.co.y)
        c[2].update()
    sol.rotation_euler.z = z(sol.rotation_euler.x, sol.rotation_euler.z)


def camara(esc, col, puntos, total, nombre="Camara", foco=None):
    """Una cámara que pasa por `puntos`: [(segundo, sitio, a dónde mira, lente en mm)…], con una curva suave (sin tirones) entre ellos.
    El sitio y la mirada pueden ser funciones del segundo: así acompaña a quien anda. Con un solo punto, se queda quieta."""
    from mathutils import Vector
    puntos = [*puntos, (puntos[0][0] + 1, *puntos[0][1:])] if len(puntos) == 1 else puntos
    ts = np.array([p[0] for p in puntos], float); val = lambda q, t: np.array(q(t) if callable(q) else q, float)
    def pasa(i, t):                                    # Hermite con las pendientes de Catmull-Rom, en lo que se añade a cada base
        V = np.array([np.atleast_1d(val(p[i], t)) for p in puntos]); j = int(np.clip(np.searchsorted(ts, t, "right") - 1, 0, len(ts) - 2)); h = ts[j + 1] - ts[j]; u = np.clip((t - ts[j]) / h, 0, 1); m = lambda k: np.zeros(V.shape[1]) if k in (0, len(ts) - 1) else (V[k + 1] - V[k - 1]) / (ts[k + 1] - ts[k - 1]); return (2 * u ** 3 - 3 * u ** 2 + 1) * V[j] + (u ** 3 - 2 * u ** 2 + u) * h * m(j) + (-2 * u ** 3 + 3 * u ** 2) * V[j + 1] + (u ** 3 - u ** 2) * h * m(j + 1)
    d = bpy.data.cameras.new(nombre); c = objeto(nombre, d, col); c.rotation_mode = "QUATERNION"; d.clip_start, d.clip_end = 0.05, 2000; esc.camera = c; antes = None
    for k in range(1, total + 1):
        t = (k - 1) / FPS; p, a = Vector(pasa(1, t)), Vector(pasa(2, t)); c.location = p; q = (a - p).to_track_quat("-Z", "Y")
        if antes and q.dot(antes) < 0: q.negate()
        antes = q; c.rotation_quaternion = q; d.lens = float(pasa(3, t)[0]); [c.keyframe_insert(x, frame=k) for x in ("location", "rotation_quaternion")]; d.keyframe_insert("lens", frame=k)
    if foco: d.dof.use_dof = True; d.dof.focus_object = foco; d.dof.aperture_fstop = 2.8
    return c
