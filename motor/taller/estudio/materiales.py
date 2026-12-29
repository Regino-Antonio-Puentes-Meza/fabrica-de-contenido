"""Los materiales. Piel: Principled con dispersión bajo la piel (SSS) y la rugosidad en un mapa. Ojos: iris con su textura y
córnea de Glass BSDF. Todos llevan el grupo «Color de semilla»: en una multitud, cada copia elige su color de una paleta."""
import time
from pathlib import Path

import bpy
import numpy as np

import arrugas as AR
from comun import coloca, coords, lineal, nodos, suave

PIELES = ["#f6d7c3", "#f0c4a8", "#e8b48e", "#d9a077", "#c58c62", "#a8683f", "#8a5636", "#6b3f27"]
PELOS = ["#1d1614", "#2b1c18", "#4a2a1a", "#6b3a1d", "#8a4526", "#b5762f", "#d9a441"]
IRIS = ["#3a2416", "#5a3a22", "#6b4526", "#4a7fb5", "#4f9a86", "#5b7f9a", "#6b7a3a"]


def nuevo(nombre):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; m.node_tree.nodes.clear(); return m, nodos(m.node_tree), m.node_tree.links


def imagen(nombre, a, carpeta, color=True):
    """Una textura hecha con numpy (de abajo arriba, como las UV), guardada en su PNG y también dentro del .blend."""
    al, an = a.shape[:2]; im = bpy.data.images.new(nombre, an, al, alpha=False); im.colorspace_settings.name = "sRGB" if color else "Non-Color"
    if a.ndim == 2: a = np.repeat(a[..., None], 3, 2)
    im.pixels.foreach_set(np.concatenate([np.clip(a, 0, 1), np.ones((al, an, 1))], 2).astype(np.float32).ravel()); f = Path(carpeta) / f"{nombre}.png"; f.parent.mkdir(parents=True, exist_ok=True)
    im.filepath_raw = str(f); im.file_format = "PNG"; im.save(); im.pack(); return im


def de_semilla(n, base, paleta, clave):
    """El color del personaje; y en una multitud (el atributo `en_multitud` de la copia vale 1), uno de la paleta según `semilla`."""
    s = n("ShaderNodeAttribute", attribute_type="INSTANCER", attribute_name="semilla"); hay = n("ShaderNodeAttribute", attribute_type="INSTANCER", attribute_name="en_multitud")
    az = n("ShaderNodeTexWhiteNoise", noise_dimensions="2D", _ent={"Vector": n("ShaderNodeCombineXYZ", _ent={"X": s.outputs["Fac"], "Y": float(clave)}).outputs[0]})
    r = n("ShaderNodeValToRGB", _ent={"Fac": az.outputs["Value"]}); cr = r.color_ramp; cr.interpolation = "CONSTANT"
    while len(cr.elements) < len(paleta): cr.elements.new(0.5)
    for i, c in enumerate(paleta): cr.elements[i].position = i / len(paleta); cr.elements[i].color = lineal(c)
    return n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": hay.outputs["Fac"], 6: lineal(base) if isinstance(base, str) else base, 7: r.outputs[0]}).outputs[2]


def parametro(n, cual, base):
    """El color que diga la propiedad `cual` del objeto (la copia del rig por un driver, capa.py); con alfa 0 o sin ella, `base`."""
    a = n("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name=cual); return n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": a.outputs["Alpha"], 6: lineal(base) if isinstance(base, str) else base, 7: a.outputs["Color"]}).outputs[2]


def numero(n, cual): return n("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name=cual).outputs["Fac"]


def ruido(n, celdas, r):
    """Ruido suave de n x n: una rejilla al azar, ampliada."""
    g = r.random((celdas + 1, celdas + 1)); x = np.linspace(0, celdas - 1e-6, n); i = x.astype(int); f = x - i; f = f * f * (3 - 2 * f)
    a = g[i][:, i] * (1 - f)[None] + g[i][:, i + 1] * f[None]; b = g[i + 1][:, i] * (1 - f)[None] + g[i + 1][:, i + 1] * f[None]; return a * (1 - f)[:, None] + b * f[:, None]


def mapa_iris(n=2048):
    """El iris en gris, de borde a borde: fibras que salen de la pupila, el collarete, criptas y el anillo oscuro de fuera."""
    r = np.random.default_rng(11); y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1; R = np.hypot(x, y); A = np.arctan2(y, x) / (2 * np.pi) + 0.5; l = np.full((n, n), 0.42)
    def fibras(m, ondas, fuerza):
        g = r.random(m); a = (A * m + ondas * np.sin(R * 9 + g[(A * 40).astype(int) % m] * 6)) % m; i = a.astype(int); f = a - i; return fuerza * ((g[i % m] * (1 - f) + g[(i + 1) % m] * f) - 0.5)
    l += fibras(900, 1.5, 0.30) + fibras(320, 0.9, 0.34) + fibras(90, 0.35, 0.20); col = 0.55 + 0.03 * np.sin(A * 2 * np.pi * 23) + 0.02 * np.sin(A * 2 * np.pi * 57)
    l += 0.22 * np.exp(-((R - col) / 0.045) ** 2) - 0.10 * suave(col, col - 0.12, R)          # el collarete, y más oscuro por dentro
    for _ in range(60):                                         # las criptas, cada una en su ventana
        a, q, t = r.uniform(0, 2 * np.pi), r.uniform(0.62, 0.86), r.uniform(0.010, 0.026); cx, cy, v = q * np.cos(a), q * np.sin(a), 6 * t; px = lambda u: int(np.clip((u + 1) / 2 * n, 0, n)); w = np.s_[px(cy - v):px(cy + v), px(cx - v):px(cx + v)]
        dx, dy = x[w] - cx, y[w] - cy; ra, ta = dx * np.cos(a) + dy * np.sin(a), -dx * np.sin(a) + dy * np.cos(a); l[w] -= 0.16 * np.exp(-((ra / (2.4 * t)) ** 2 + (ta / t) ** 2))
    l += 0.16 * suave(0.1, -0.9, y); l *= 1 - 0.82 * suave(0.80, 0.985, R)                      # la luz se junta abajo; el anillo de fuera
    return np.clip(l * (0.35 + 0.65 * suave(0.36, 0.46, R)), 0, 1)


def en_uv(piel, v, n, vale=None):
    """Lo que vale cada punto de la piel (`v`: un número, o varios, por vértice) llevado a sus UV: la imagen, de `n` por lado, y en qué píxeles hay piel. Se sale un poco de cada triángulo,
    para que no asomen las costuras. Con `vale` (qué vértices interesan), lo que se sale no pisa lo que ya está en su sitio."""
    me = piel.data; v = np.asarray(v).reshape(len(v), -1); uv = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2) * n; lo = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", lo)
    m = np.zeros((n, n, v.shape[1]), v.dtype); hay = np.zeros((n, n), bool); suyo = np.zeros((n, n), bool); me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("loops", T); T = T.reshape(-1, 3); T = T if vale is None else T[vale[lo[T]].all(axis=1)]
    for t in T:
        a, b, c = uv[t]; x0, y0 = np.floor(np.minimum(np.minimum(a, b), c)).astype(int) - 1; x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 2; x0, y0, x1, y1 = max(0, x0), max(0, y0), min(n, x1), min(n, y1)
        d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-9 or x1 <= x0 or y1 <= y0: continue
        Y, X = np.mgrid[y0:y1, x0:x1] + 0.5; A = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / d; B = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / d; C = 1 - A - B; w = (A > -0.35) & (B > -0.35) & (C > -0.35); que = np.s_[y0:y1, x0:x1]
        if vale is not None: den = (A >= 0) & (B >= 0) & (C >= 0); w &= den | ~suyo[que]; suyo[que] |= den
        z = v[lo[t]]; m[que][w] = A[w][:, None] * z[0] + B[w][:, None] * z[1] + C[w][:, None] * z[2]; hay[que] |= w
    return m, hay


def mapa_rugosidad(piel, cara, n=1024):
    """La rugosidad de la piel en sus UV: la frente, la nariz y el mentón brillan algo más, los labios bastante más, y encima, poros."""
    p = coords(piel.data.vertices); k = cara.k; g = lambda c, s: np.exp(-((np.linalg.norm((p - c) / (np.array(s) * k), axis=1)) ** 2)); e = cara.ojos[0]
    v = 0.60 - 0.13 * g(cara.nariz, (0.010, 0.016, 0.02)) - 0.08 * g([0, cara.nariz[1] + 0.02 * k, e[2] + 0.045 * k], (0.03, 0.04, 0.02)) - 0.06 * g([0, cara.boca[1], cara.menton], (0.012, 0.02, 0.010)) + 0.05 * suave(cara.menton, cara.menton - 0.1, p[:, 2])
    c = piel.data.color_attributes["Color"]; q = np.empty(len(p) * 4, np.float32); c.data.foreach_get("color", q); v = np.where(q[::4] > 0.5, 0.42, v)
    m, hay = en_uv(piel, v, n); m = np.clip(m[..., 0], 0.2, 0.8); m[~hay] = 0.6; r = np.random.default_rng(3); poro = 0.6 * ruido(n, 340, r) + 0.4 * ruido(n, 150, r); return np.clip(m + 0.10 * (poro - 0.5) + 0.06 * (ruido(n, 40, r) - 0.5), 0, 1), poro


def mapa_arrugas(piel, cara, n=2048):
    """La altura de la piel en sus UV: 1, lisa; 0, el fondo de la arruga más honda. Se dibujan en cada píxel, y no en cada vértice: entre dos vértices caben cuatro."""
    p = coords(piel.data.vertices); k = cara.k; P, hay = en_uv(piel, p.astype(np.float32), n, (p[:, 1] < cara.ojos[0][1] + 0.056 * k) & (p[:, 2] > cara.menton - 0.075 * k) & (np.abs(p[:, 0]) < 0.1 * k)); m = np.ones((n, n), np.float32); m[hay] -= AR.hondura(P[hay], cara); return m


def haz(piel, cara, pinta, carpeta, nombre, anos=0):
    """Todos los materiales del personaje, por nombre."""
    t0 = time.time()
    M = {}; rug, poro = mapa_rugosidad(piel, cara); print(f"TIEMPO rugosidad: {time.time() - t0:.1f} s")
    # -- piel
    m, n, L = nuevo("Piel"); mas = n("ShaderNodeSeparateColor", _ent={"Color": n("ShaderNodeAttribute", attribute_name="Color").outputs["Color"]}); base = de_semilla(n, parametro(n, "color_piel", pinta.get("piel", "#f2c3a4")), PIELES, 1); por = lambda *v: n("ShaderNodeMath", operation="MULTIPLY", _ent=dict(enumerate(v))).outputs[0]; cano = lambda c, k: n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": por(numero(n, "canas"), k), 6: c, 7: lineal("#cfcac2")}).outputs[2]
    lab = n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": numero(n, "labial"), 6: base, 7: parametro(n, "color_labios", pinta.get("labios", "#b8404c"))}).outputs[2]; rub = n("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY", _ent={"Factor": por(mas.outputs["Green"], por(numero(n, "rubor"), 0.30)), 6: base, 7: lineal("#ff9a8c")}).outputs[2]
    lab = n("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY", _ent={"Factor": mas.outputs["Blue"], 6: lab, 7: (0.74, 0.64, 0.66, 1)}).outputs[2]; col = n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": mas.outputs["Red"], 6: rub, 7: lab}).outputs[2]; cuero = n("ShaderNodeAttribute", attribute_name="cuero"); pelo = cano(de_semilla(n, parametro(n, "color_pelo", pinta.get("pelo", "#6b3f26")), PELOS, 2), 0.8)
    col = n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": por(por(n("ShaderNodeMath", operation="ADD", _ent={0: cuero.outputs["Fac"], 1: por(n("ShaderNodeAttribute", attribute_name="patilla").outputs["Fac"], numero(n, "patillas"))}).outputs[0], 0.94), numero(n, "con_pelo")), 6: col, 7: pelo}).outputs[2]      # el cuero cabelludo, del tono del pelo: no clarea (a un calvo, no)
    ba = n("ShaderNodeMapRange", _ent={"Value": n("ShaderNodeTexNoise", _ent={"Vector": n("ShaderNodeAttribute", attribute_name="reposo").outputs["Vector"], "Scale": 900.0, "Detail": 1.0}).outputs["Fac"], "From Min": 0.35, "From Max": 0.65, "To Min": 0.55, "To Max": 1.0}).outputs[0]
    col = n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": por(por(n("ShaderNodeAttribute", attribute_name="barba").outputs["Fac"], por(numero(n, "barba"), 0.42)), ba), 6: col, 7: n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": 0.55, 6: pelo, 7: lineal("#5d5250")}).outputs[2]}).outputs[2]      # la sombra de la barba, gris y a puntos
    # la piel no es de un color: manchas suaves y grano fino, más rojizo unas veces y más dorado otras
    gn = n("ShaderNodeAttribute", attribute_name="reposo").outputs["Vector"]; man = n("ShaderNodeTexNoise", _ent={"Vector": gn, "Scale": 38.0, "Detail": 3.0}).outputs["Fac"]; gra = n("ShaderNodeTexNoise", _ent={"Vector": gn, "Scale": 520.0, "Detail": 2.0}).outputs["Fac"]; ran = lambda v, a, z: n("ShaderNodeMapRange", _ent={"Value": v, "From Min": 0.3, "From Max": 0.7, "To Min": a, "To Max": z}).outputs[0]
    col = n("ShaderNodeHueSaturation", _ent={"Hue": ran(man, 0.493, 0.507), "Saturation": ran(man, 1.06, 0.94), "Value": ran(gra, 0.90, 1.08), "Color": col}).outputs[0]
    hondo = n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": n("ShaderNodeAttribute", attribute_name="oculto").outputs["Fac"], "From Min": 0.38, "From Max": 0.90}).outputs[0]; col = n("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY", _ent={"Factor": hondo, 6: col, 7: lineal("#5a2a22")}).outputs[2]
    col = n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": por(n("ShaderNodeAttribute", attribute_name="raya").outputs["Fac"], por(numero(n, "raya"), 0.80)), 6: col, 7: lineal("#2a1a18")}).outputs[2]      # la línea de las pestañas
    print(f"TIEMPO nodos piel: {time.time() - t0:.1f} s"); t = n("ShaderNodeTexImage", image=imagen(f"{nombre}_piel_rugosidad", rug, carpeta, False)); po = n("ShaderNodeTexImage", image=imagen(f"{nombre}_piel_poros", poro, carpeta, False))
    relieve = n("ShaderNodeBump", _ent={"Strength": 0.05, "Distance": 0.001, "Height": po.outputs[0]})
    if hondas := AR.cuantas(anos):                             # los años: en el relieve, y algo más oscuras por dentro
        ar = n("ShaderNodeTexImage", image=imagen(f"{nombre}_piel_arrugas", mapa_arrugas(piel, cara), carpeta, False)).outputs[0]; L.new(n("ShaderNodeBump", _ent={"Strength": 1.0, "Distance": 0.0016 * cara.k * hondas, "Height": ar}).outputs[0], relieve.inputs["Normal"])
        col = n("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY", _ent={"Factor": n("ShaderNodeMapRange", _ent={"Value": ar, "To Min": 0.45 * hondas, "To Max": 0.0}).outputs[0], 6: col, 7: lineal("#a8766a")}).outputs[2]; print(f"TIEMPO arrugas: {time.time() - t0:.1f} s")
    b = n("ShaderNodeBsdfPrincipled", _ent={"Base Color": col, "Roughness": t.outputs[0], "Subsurface Weight": n("ShaderNodeMapRange", _ent={"Value": hondo, "To Min": 0.55, "To Max": 0.05}).outputs[0], "Subsurface Radius": (1.0, 0.45, 0.30), "Subsurface Scale": 0.011 * cara.k, "Specular IOR Level": 0.42, "Normal": relieve.outputs[0]})
    b.subsurface_method = "RANDOM_WALK"; L.new(b.outputs[0], n("ShaderNodeOutputMaterial").inputs[0]); M["piel"] = m
    # -- ojos
    m, n, L = nuevo("Esclera"); g = n("ShaderNodeTexCoord"); z = n("ShaderNodeSeparateXYZ", _ent={"Vector": g.outputs["Object"]}); q = n("ShaderNodeMapRange", _ent={"Value": z.outputs["Y"], "From Min": -0.95, "From Max": -0.35})
    c = n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": q.outputs[0], 6: lineal("#ddd5ce"), 7: lineal("#c9a79c")}).outputs[2]; c = n("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY", _ent={"Factor": n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": z.outputs["Z"], "From Min": 0.02, "From Max": 0.62, "To Min": 0.12, "To Max": 0.85}).outputs[0], 6: c, 7: lineal("#7a625a")}).outputs[2]      # el párpado y las pestañas le hacen sombra por arriba
    L.new(n("ShaderNodeBsdfPrincipled", _ent={"Base Color": c, "Roughness": 0.18, "Subsurface Weight": 0.25, "Subsurface Radius": (1.0, 0.5, 0.4), "Subsurface Scale": 0.004, "Coat Weight": 0.6, "Coat Roughness": 0.03}).outputs[0], n("ShaderNodeOutputMaterial").inputs[0]); M["esclera"] = m
    m, n, L = nuevo("Iris"); im = bpy.data.images.get("iris") or imagen("iris", mapa_iris(), carpeta); t = n("ShaderNodeTexImage", image=im); c = de_semilla(n, parametro(n, "color_ojos", pinta.get("ojos", "#4f9a86")), IRIS, 3)
    tono = n("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY", _ent={"Factor": 1.0, 6: n("ShaderNodeHueSaturation", _ent={"Saturation": 1.15, "Value": 3.4, "Color": c}).outputs[0], 7: t.outputs[0]}).outputs[2]
    L.new(n("ShaderNodeBsdfPrincipled", _ent={"Base Color": tono, "Roughness": 0.55, "Specular IOR Level": 0.2, "Emission Color": tono, "Emission Strength": 0.10, "Normal": n("ShaderNodeBump", _ent={"Strength": 0.4, "Distance": 0.01, "Height": t.outputs[0]}).outputs[0]}).outputs[0], n("ShaderNodeOutputMaterial").inputs[0]); M["iris"] = m
    m, n, L = nuevo("Pupila"); L.new(n("ShaderNodeBsdfDiffuse", _ent={"Color": (0.002, 0.002, 0.002, 1)}).outputs[0], n("ShaderNodeOutputMaterial").inputs[0]); M["pupila"] = m
    # la córnea: vidrio (Glass BSDF) mezclado con transparente en el borde; para las sombras y la luz difusa, transparente: el iris no queda a oscuras
    m, n, L = nuevo("Cornea"); vid = n("ShaderNodeBsdfGlass", _ent={"Roughness": 0.0, "IOR": 1.376}); tr = n("ShaderNodeBsdfTransparent"); lp = n("ShaderNodeLightPath"); g = n("ShaderNodeTexCoord"); z = n("ShaderNodeSeparateXYZ", _ent={"Vector": g.outputs["Object"]})
    sin = n("ShaderNodeMath", operation="MAXIMUM", _ent={0: lp.outputs["Is Shadow Ray"], 1: lp.outputs["Is Diffuse Ray"]}); L.new(n("ShaderNodeMixShader", _ent={0: sin.outputs[0], 1: vid.outputs[0], 2: tr.outputs[0]}).outputs[0], n("ShaderNodeOutputMaterial").inputs[0]); m.node_tree.nodes.remove(z); m.node_tree.nodes.remove(g); M["cornea"] = m
    print(f"TIEMPO ojos: {time.time() - t0:.1f} s")
    # -- pelo: el sombreado de fibra de Cycles
    for cual, osc, clave in (("Pelo", 1.0, 2), ("Cejas", 0.75, 2)):
        m, n, L = nuevo(cual); c = de_semilla(n, parametro(n, "color_pelo", pinta.get("pelo", "#6b3f26")), PELOS, clave); c = parametro(n, "color_cejas", c) if cual == "Cejas" else c; hi = n("ShaderNodeHairInfo")
        if cual == "Pelo": pu = n("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name="color_puntas"); c = n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": n("ShaderNodeMath", operation="MULTIPLY", _ent={0: pu.outputs["Alpha"], 1: n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": hi.outputs["Intercept"], "From Min": 0.30, "From Max": 1.05}).outputs[0]}).outputs[0], 6: c, 7: pu.outputs["Color"]}).outputs[2]      # las puntas de otro color, poco a poco desde la raíz
        gris = n("ShaderNodeMath", operation="LESS_THAN", _ent={0: n("ShaderNodeTexWhiteNoise", noise_dimensions="1D", _ent={"W": n("ShaderNodeMath", operation="MULTIPLY", _ent={0: hi.outputs["Random"], 1: 913.7}).outputs[0]}).outputs["Value"], 1: n("ShaderNodeMath", operation="MULTIPLY", _ent={0: numero(n, "canas"), 1: 1.0 if cual == "Pelo" else 0.6}).outputs[0]}).outputs[0]; c = n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": gris, 6: c, 7: lineal("#d8d4cc")}).outputs[2]      # las canas, hebra a hebra
        v = n("ShaderNodeMapRange", _ent={"Value": hi.outputs["Random"], "To Min": 0.55 * osc, "To Max": 0.95 * osc})
        c = n("ShaderNodeHueSaturation", _ent={"Value": v.outputs[0], "Color": c}); mo = n("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name="estado_mojado").outputs["Fac"]; mo = n("ShaderNodeMath", operation="SUBTRACT", use_clamp=True, _ent={0: n("ShaderNodeMath", operation="ADD", _ent={0: mo, 1: numero(n, "pelo_mojado")}).outputs[0], 1: numero(n, "pelo_seco")}).outputs[0] if cual == "Pelo" else mo; c = n("ShaderNodeHueSaturation", _ent={"Value": n("ShaderNodeMapRange", _ent={"Value": mo, "To Min": 1.0, "To Max": 0.45}).outputs[0], "Color": c.outputs[0]})      # mojado: más oscuro y con más brillo
        h = n("ShaderNodeBsdfHairPrincipled", _ent={"IOR": 1.42, "Color": c.outputs[0], "Roughness": n("ShaderNodeMapRange", _ent={"Value": mo, "To Min": 0.44 if cual == "Pelo" else 0.6, "To Max": 0.14}).outputs[0], "Radial Roughness": 0.55 if cual == "Pelo" else 0.8, "Random Roughness": 0.2, "Coat": 0.0}); h.parametrization = "COLOR"; L.new(h.outputs[0], n("ShaderNodeOutputMaterial").inputs[0]); M[cual.lower()] = m
    m, n, L = nuevo("Pestañas"); L.new(n("ShaderNodeBsdfPrincipled", _ent={"Base Color": lineal("#1c1210"), "Roughness": 0.45}).outputs[0], n("ShaderNodeOutputMaterial").inputs[0]); M["pestanas"] = m
    # los dientes: una tira de la malla base; las separaciones y el abombado de cada uno, en el material
    m, n, L = nuevo("Dientes"); mat = lambda op, a, b=0.0: n("ShaderNodeMath", operation=op, _ent={0: a, 1: b}).outputs[0]; x = mat("ABSOLUTE", mat("SUBTRACT", mat("FRACT", mat("ADD", n("ShaderNodeAttribute", attribute_name="diente").outputs["Fac"], 100.0)), 0.5)); raya = n("ShaderNodeMapRange", _ent={"Value": x, "From Min": 0.43, "From Max": 0.5}).outputs[0]
    L.new(n("ShaderNodeBsdfPrincipled", _ent={"Base Color": n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": raya, 6: lineal("#f7f2ea"), 7: lineal("#d9c8ba")}).outputs[2], "Roughness": 0.22, "Subsurface Weight": 0.15, "Subsurface Scale": 0.004, "Emission Color": lineal("#fff4e8"), "Emission Strength": 0.05, "Normal": n("ShaderNodeBump", _ent={"Strength": 0.5, "Distance": 0.0012, "Height": mat("SUBTRACT", 1.0, mat("POWER", mat("MULTIPLY", x, 2.0), 4.0))}).outputs[0]}).outputs[0], n("ShaderNodeOutputMaterial").inputs[0]); M["dientes"] = m
    for cual, color, ru in (("Lengua", "#c04a58", 0.4), ("Gafas", pinta.get("gafas", "#2a2430"), 0.3)):
        m, n, L = nuevo(cual); L.new(n("ShaderNodeBsdfPrincipled", _ent={"Base Color": parametro(n, "color_gafas", color) if cual == "Gafas" else lineal(color), "Roughness": ru, "Subsurface Weight": 0.15 if cual != "Gafas" else 0, "Subsurface Scale": 0.004}).outputs[0], n("ShaderNodeOutputMaterial").inputs[0]); M[cual.lower()] = m
    return M


def liso(nombre, color, rugosidad=0.5, metal=0.0):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = lineal(color); b.inputs["Roughness"].default_value = rugosidad; b.inputs["Metallic"].default_value = metal; return m


def de_vertices(nombre):
    """Cuero liso con el color que la prenda trae pintado en sus caras, o el que se pida."""
    m = liso(nombre, "#8a5a34", 0.55); t = m.node_tree; n = nodos(t); t.links.new(parametro(n, "color_tela", n("ShaderNodeAttribute", attribute_name="Color").outputs["Color"]), t.nodes["Principled BSDF"].inputs["Base Color"]); return m


def franjas(n, de, donde=1.0, f=1.0):
    """Rayas de 2,5 cm con el segundo color, si la capa las pide. Van con el atributo `franja` (armario.py): la altura en el cuerpo, y a lo largo del brazo en la manga."""
    mat = lambda op, a, b=0.0: n("ShaderNodeMath", operation=op, _ent={0: a, 1: b}).outputs[0]; banda = mat("LESS_THAN", mat("FRACT", mat("DIVIDE", n("ShaderNodeAttribute", attribute_name="franja").outputs["Fac"], 0.05)), 0.46)
    return n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": mat("MULTIPLY", mat("MULTIPLY", banda, numero(n, "rayas")), donde), 6: de, 7: n("ShaderNodeVectorMath", operation="SCALE", _ent={0: parametro(n, "color_segundo", "#e9e6df"), "Scale": f}).outputs[0]}).outputs[2]


def raso(nombre, color, cual="color_tela", mate=False):
    """Tela satinada: brillo suave, y arrugas finas que caen. `mate`: de lana, sin brillo. Su color es un parámetro: el que diga `cual`."""
    m = liso(nombre, color, 0.88 if mate else 0.40); t = m.node_tree; b = t.nodes["Principled BSDF"]; n = nodos(t); c = parametro(n, cual, color); c = franjas(n, c) if cual == "color_tela" else c; b.inputs["Sheen Weight"].default_value = 0.3 if mate else 0.12; b.inputs["Specular IOR Level"].default_value = 0.2 if mate else 0.42
    for x in ("Base Color", "Sheen Tint", "Specular Tint"): t.links.new(c, b.inputs[x])      # el brillo, del color de la tela: si no, el cielo la veta de morado
    r = n("ShaderNodeTexNoise", _ent={"Vector": n("ShaderNodeMapping", _ent={"Vector": n("ShaderNodeAttribute", attribute_name="reposo").outputs["Vector"], "Scale": (1.0, 1.0, 0.28)}).outputs[0], "Scale": 16.0, "Detail": 3.0, "Distortion": 0.8}); t.links.new(n("ShaderNodeBump", _ent={"Strength": 0.55, "Distance": 0.02, "Height": r.outputs[0]}).outputs[0], b.inputs["Normal"]); return m


def frunces(m, nudo):
    """Los pliegues que salen en abanico del lazo de un vestido cruzado y se apagan al alejarse."""
    t = m.node_tree; n = nodos(t); b = t.nodes["Principled BSDF"]; mat = lambda op, *a: n("ShaderNodeMath", operation=op, _ent=dict(enumerate(a))).outputs[0]
    p = n("ShaderNodeSeparateXYZ", _ent={"Vector": n("ShaderNodeAttribute", attribute_name="reposo").outputs["Vector"]}).outputs; x, z = mat("SUBTRACT", p["X"], nudo[0]), mat("SUBTRACT", p["Z"], nudo[2]); d = mat("SQRT", mat("ADD", mat("MULTIPLY", x, x), mat("MULTIPLY", z, z)))
    vaga = n("ShaderNodeTexNoise", _ent={"Vector": n("ShaderNodeAttribute", attribute_name="reposo").outputs["Vector"], "Scale": 9.0}).outputs["Fac"]; onda = mat("SINE", mat("ADD", mat("MULTIPLY", mat("ARCTAN2", x, mat("ABSOLUTE", z)), 17.0), mat("MULTIPLY", vaga, 9.0)))
    cae = mat("MULTIPLY", n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", _ent={"Value": d, "From Min": 0.02, "From Max": 0.24, "To Min": 1.0, "To Max": 0.0}).outputs[0], n("ShaderNodeMapRange", _ent={"Value": p["Y"], "From Min": 0.0, "From Max": -0.05}).outputs[0]); antes = b.inputs["Normal"].links[0].from_socket
    t.links.new(n("ShaderNodeBump", _ent={"Strength": 0.7, "Distance": 0.012, "Height": mat("MULTIPLY", onda, cae), "Normal": antes}).outputs[0], b.inputs["Normal"])


def tinte(n, o, de):
    """El color de la prenda y el segundo, encima de su textura: `tinte` (persona.py --vestir) dice dónde va cada uno y cuánto aclara la arruga."""
    t = n("ShaderNodeSeparateColor", _ent={"Color": n("ShaderNodeTexImage", image=bpy.data.images[o["tinte"]]).outputs[0]}).outputs; mat = lambda op, a, b: n("ShaderNodeMath", operation=op, _ent={0: a, 1: b}).outputs[0]
    f = mat("POWER", mat("MULTIPLY", t[0], 2.0), 2.2)
    for cual, donde in (("color_tela", t[1]), ("color_segundo", t[2])):
        a = n("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name=cual); de = n("ShaderNodeMix", data_type="RGBA", _ent={"Factor": mat("MULTIPLY", a.outputs["Alpha"], donde), 6: de, 7: n("ShaderNodeVectorMath", operation="SCALE", _ent={0: a.outputs["Color"], "Scale": f}).outputs[0]}).outputs[2]
    return franjas(n, de, t[1], f) if o["pieza"].startswith(("arriba", "entero")) else de


def ropa(o):
    """La tela: la textura que ya trae con el color que se pida, rugosa y con su pelusa (sheen). En una multitud, la prenda de arriba cambia de tono."""
    o.shadow_terminator_shading_offset, o.shadow_terminator_geometry_offset = 0.12, 0.3      # la luz rasante no recorta los polígonos
    for m in o.data.materials:
        if not m or not m.use_nodes: continue
        b = next((x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)
        if not b: continue
        n, L = nodos(m.node_tree), m.node_tree.links; zapato = o.get("pieza", "").startswith("calzado"); b.inputs["Roughness"].default_value = 0.45 if zapato else 0.85
        for e in ("Metallic",): b.inputs[e].default_value = 0
        for l in list(b.inputs["Alpha"].links): L.remove(l)
        b.inputs["Alpha"].default_value = 1
        s = b.inputs["Base Color"].links
        if not s: continue
        de = s[0].from_socket
        if o.get("tinte"): de = tinte(n, o, de); L.new(de, b.inputs["Base Color"])
        if zapato: coloca(m.node_tree); continue
        b.inputs["Sheen Weight"].default_value = 0.25; b.inputs["Sheen Roughness"].default_value = 0.5; se = n("ShaderNodeAttribute", attribute_type="INSTANCER", attribute_name="semilla"); hay = n("ShaderNodeAttribute", attribute_type="INSTANCER", attribute_name="en_multitud")
        arriba = n("ShaderNodeSeparateColor", _ent={"Color": n("ShaderNodeAttribute", attribute_name="Color").outputs["Color"]}); az = n("ShaderNodeTexWhiteNoise", noise_dimensions="2D", _ent={"Vector": n("ShaderNodeCombineXYZ", _ent={"X": se.outputs["Fac"], "Y": 4.0}).outputs[0]})
        mul = lambda x, y: n("ShaderNodeMath", operation="MULTIPLY", _ent={0: x, 1: y}).outputs[0]; al = n("ShaderNodeSeparateColor", _ent={"Color": az.outputs["Color"]}).outputs; en = lambda v, x, y: n("ShaderNodeMapRange", _ent={"Value": v, "To Min": x, "To Max": y}).outputs[0]
        c = n("ShaderNodeHueSaturation", _ent={"Hue": az.outputs["Value"], "Saturation": en(al[0], 0.35, 1.25), "Value": en(al[1], 0.35, 1.25), "Fac": mul(hay.outputs["Fac"], arriba.outputs["Red"]), "Color": de}).outputs[0]
        c = n("ShaderNodeHueSaturation", _ent={"Hue": 0.5, "Saturation": en(al[2], 0.1, 1.1), "Value": en(al[0], 0.4, 1.7), "Fac": mul(hay.outputs["Fac"], arriba.outputs["Green"]), "Color": c}).outputs[0]; L.new(c, b.inputs["Base Color"])      # el pantalón, más claro u oscuro y con más o menos color
        coloca(m.node_tree)


def ordena(M):
    for m in M.values(): coloca(m.node_tree)
