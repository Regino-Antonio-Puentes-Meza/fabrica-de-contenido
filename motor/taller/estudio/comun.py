"""Lo que comparten las partes del estudio: puntos de la malla, colecciones, conductores (drivers) y nodos."""
import hashlib

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

PERSONAJE = "Character_Linked"      # la colección que se enlaza en los escenarios: el personaje entero y nada más


def coords(datos) -> np.ndarray:
    v = np.empty(len(datos) * 3); datos.foreach_get("co", v); return v.reshape(-1, 3)


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def lineal(hexa: str) -> tuple:
    """Un color de la ficha (#rrggbb, como se ve) al que usan los nodos."""
    c = [int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return (*(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c), 1.0)


def coleccion(nombre, padre=None):
    c = bpy.data.collections.get(nombre)
    if not c: c = bpy.data.collections.new(nombre); (padre or bpy.context.scene.collection).children.link(c)
    return c


def mete(o, col):
    """El objeto, en esa colección y en ninguna otra."""
    for c in list(o.users_collection): c.objects.unlink(o)
    col.objects.link(o); return o


def objeto(nombre, datos, col, padre=None):
    o = bpy.data.objects.new(nombre, datos); col.objects.link(o); o.parent = padre; return o


def malla(nombre, vs, fs, col, padre=None, mats=(), ix=None):
    me = bpy.data.meshes.new(nombre); me.from_pydata([tuple(v) for v in vs], [], fs); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    for m in mats: me.materials.append(m)
    if ix is not None: me.polygons.foreach_set("material_index", ix)
    return objeto(nombre, me, col, padre)


def arbol(*os) -> BVHTree:
    """Las mallas en reposo, para buscar el punto más cercano o tirar rayos."""
    vs, fs = [], []
    for o in os: b = len(vs); vs += [tuple(v) for v in coords(o.data.vertices)]; fs += [tuple(b + i for i in p.vertices) for p in o.data.polygons]
    return BVHTree.FromPolygons(vs, fs)


def conductor(dueno, ruta, expr, indice=-1, **variables):
    """Un driver. Cada variable es (objeto o dato, ruta de su propiedad). Las expresiones son de las simples: Blender las calcula
    aunque el fichero se abra sin permiso para ejecutar scripts."""
    d = (dueno.driver_add(ruta, indice) if indice >= 0 else dueno.driver_add(ruta)).driver
    d.type = "SCRIPTED"
    for n, (de, prop) in variables.items():
        v = d.variables.new(); v.name = n; t = v.targets[0]
        if isinstance(de, bpy.types.Key): t.id_type = "KEY"
        t.id = de; t.data_path = prop
    d.expression = expr
    return d


def propiedad(o, nombre, valor=0.0, minimo=-1.0, maximo=1.0, ayuda=""):
    """Un deslizador en el objeto, que también se puede mover en un escenario que lo tenga enlazado (library override)."""
    o[nombre] = float(valor); o.id_properties_ui(nombre).update(min=minimo, max=maximo, soft_min=minimo, soft_max=maximo, description=ayuda)
    o.property_overridable_library_set(f'["{nombre}"]', True)


def propiedad_color(o, nombre, ayuda=""):
    """Un color en el objeto, como parámetro: rojo, verde, azul (lineales) y alfa. Con alfa 0 no manda: queda el del material."""
    o[nombre] = [0.0, 0.0, 0.0, 0.0]; o.id_properties_ui(nombre).update(subtype="COLOR", min=0.0, max=1.0, soft_min=0.0, soft_max=1.0, description=ayuda); o.property_overridable_library_set(f'["{nombre}"]', True)


def corto(clave: str) -> str:
    """Un nombre corto para algo que se llama muy largo (los de Blender no pasan de 63 letras)."""
    return hashlib.sha1(clave.encode()).hexdigest()[:8]


def nodos(arbol_nodos):
    """Atajo para montar nodos: n('ShaderNodeMix', data_type='RGBA', _ent={'Factor': otro.outputs[0], ...})."""
    def n(tipo, _ent=None, _en=None, **k):
        x = arbol_nodos.nodes.new(tipo)
        for a, v in k.items(): setattr(x, a, v)
        for a, v in (_ent or {}).items():
            s = x.inputs[a]
            if isinstance(v, bpy.types.NodeSocket): arbol_nodos.links.new(v, s)
            else: s.default_value = v
        if _en: x.location = _en
        return x
    return n


def coloca(arbol_nodos):
    """Los nodos en columnas, de izquierda a derecha según lo lejos que estén de la salida: que se puedan leer al abrirlos."""
    lejos = {}
    def mide(n, d):
        if lejos.get(n.name, -1) >= d: return
        lejos[n.name] = d
        for s in n.inputs:
            for l in s.links: mide(l.from_node, d + 1)
    for n in arbol_nodos.nodes:
        if not any(s.links for s in n.outputs): mide(n, 0)
    alto = {}
    for n in arbol_nodos.nodes:
        d = lejos.get(n.name, 0); n.location = (-280 * d, -alto.get(d, 0)); alto[d] = alto.get(d, 0) + 320
