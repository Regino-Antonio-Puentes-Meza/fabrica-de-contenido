"""La capa de un personaje: quién es, puesto encima de un cuerpo genérico. Piel, pelo, ojos y ropa son propiedades del rig; cada pieza las copia
con drivers y su material las lee, así que cambiar de tono o de color no crea nada nuevo. Los rasgos son Shape Keys, la altura es la escala
del rig, y las prendas y peinados del armario se encienden o se apagan.

Lo usa la escena con cada personaje del JSON. Y suelto, de un personaje (o una frase) a su .blend, y a su foto:

    blender -b --python motor/taller/estudio/capa.py -- <personaje.json | ficha.json | "una frase"> <carpeta de salida>
            [--id nombre] [--foto [cuerpo|cara|perfil|espalda]…] [--libreria <carpeta>] [--piezas <lo bajado de MakeHuman>] [--reparto <fichero>]
"""
import json
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rasgos as RG      # noqa: E402
import variacion as V      # noqa: E402
from comun import conductor, corto, lineal, propiedad, propiedad_color      # noqa: E402

COLORES = {"piel": "El tono de piel", "labios": "Los labios", "pelo": "El pelo, las cejas y el bigote", "puntas": "Las puntas del pelo", "cejas": "Las cejas, si no son del color del pelo", "ojos": "El iris", "arriba": "La prenda de arriba, o la entera", "abajo": "El pantalón o la falda", "calzado": "El calzado", "segundo": "La camisa de debajo, el lazo o el cinturón", "gafas": "La montura", "gorra": "La gorra", "tira": "La tira de botones", "barba": "La barba y el bigote con volumen"}
NUMEROS = {"rubor": (1.0, "Lo sonrosado de las mejillas"), "canas": (0.0, "De 0 a 1, cuántas hebras blancas"), "canas_barba": (0.0, "Lo mismo, en la barba y el bigote"), "con_pelo": (1.0, "0: calvo, sin la sombra del pelo en el cuero cabelludo"), "rayas": (0.0, "1: la prenda de arriba, a rayas con el segundo color"), "barba": (0.0, "La sombra de una barba de unos días, de 0 a 1"), "raya": (0.55, "La línea de las pestañas: 0, sin ella; 1, ojos pintados"), "pelo_mojado": (0.0, "El pelo, mojado aunque lo demás esté seco"), "pelo_seco": (0.0, "Y al revés: seco aunque llueva"), "patillas": (0.0, "1: el pelo corto, con su sombra por delante de la oreja"), "labial": (0.52, "Cuánto tapa el color de los labios al de la piel; de 0,6 en adelante, labios bien rosados o pintados")}


def en_rig(rig):
    """Los parámetros, en el rig: los que le falten. Se pueden mover en cualquier escena que lo tenga enlazado (library override)."""
    for n, que in COLORES.items(): "color_" + n in rig or propiedad_color(rig, "color_" + n, que + ". Con alfa 0, el de serie")
    for n, (v, que) in NUMEROS.items(): n in rig or propiedad(rig, n, v, 0, 1, que)


def _suyos(o):
    """Qué lee cada pieza: {propiedad suya: la del rig}."""
    p = (o.get("pieza") or "").split("|")[0]; tela = lambda c: {"color_tela": "color_" + c, "color_segundo": "color_segundo", **({"rayas": "rayas"} if c == "arriba" else {})}; pelo = {"color_pelo": "color_pelo", "canas": "canas"}
    if p in ("barba", "bigote") and "|" in o["pieza"]: return {"color_pelo": "color_barba", "canas": "canas_barba"}
    if p: return {"arriba": tela("arriba"), "entero": tela("arriba"), "cosido": tela("arriba"), "abajo": tela("abajo"), "calzado": tela("calzado"), "pelo": {**pelo, "color_puntas": "color_puntas", "pelo_mojado": "pelo_mojado", "pelo_seco": "pelo_seco"}, "gorra": {"color_gorra": "color_gorra"}, "bigote": pelo, "gafas": {"color_gafas": "color_gafas"}, "tira": {"color_tira": "color_tira", "color_tela": "color_arriba", "color_segundo": "color_segundo"}}.get(p, {})
    if o.name.startswith("piel"): return {**{q: q for q in ("color_piel", "color_labios", "rubor", "con_pelo", "barba", "raya", "labial", "patillas")}, **pelo}
    return {**pelo, "color_cejas": "color_cejas"} if o.name.startswith("Cejas") else {"color_ojos": "color_ojos"} if o.name.startswith("Iris") else {}


def ata(o, rig):
    """La pieza copia del rig lo que su material lee: un driver por número."""
    for suya, de in _suyos(o).items():
        if suya.startswith("color_"):
            propiedad_color(o, suya); [conductor(o, f'["{suya}"]', "v", i, v=(rig, f'["{de}"][{i}]')) for i in range(4)]
        else: propiedad(o, suya, 0, 0, 1); conductor(o, f'["{suya}"]', "v", v=(rig, f'["{de}"]'))


def aplica(rig, objetos, capa, mandos):
    """La capa, puesta. Vale en el .blend del personaje y en uno que lo tenga enlazado."""
    lleva, pares = set(V.piezas(capa)), {c.split("§")[2] for c in V.parejas(capa)}; K = capa["colores"]; col = {"piel": capa["piel"], "labios": capa["labios"], "pelo": capa["pelo"]["color"], "puntas": capa["pelo"].get("puntas"), "cejas": capa["pelo"].get("cejas"), "ojos": capa["ojos"], "gafas": capa["gafas"], "gorra": capa.get("gorra"), "tira": None if capa["ropa"]["tira"] == "igual" else capa["ropa"]["tira"], **K}; col["barba"], canas_barba = V.vello(capa)
    for n in COLORES:
        if "color_" + n not in rig: continue                   # un cuerpo hecho antes de que eso existiera: no lo lleva puesto
        for i, x in enumerate([*lineal(col[n])[:3], 1.0] if col.get(n) else [0.0] * 4): rig["color_" + n][i] = x
    for n, v in (("rubor", capa["rubor"]), ("canas", capa["pelo"]["canas"]), ("con_pelo", float(bool(capa["pelo"]["peinado"]))), ("rayas", float(capa["rayas"])), ("barba", capa.get("barba", 0.0)), ("pelo_mojado", max(0.0, capa["pelo"].get("mojado") or 0.0)), ("pelo_seco", max(0.0, -(capa["pelo"].get("mojado") or 0.0))), ("patillas", float(capa["pelo"]["peinado"] in V.CORTOS)), ("raya", capa.get("raya", 0.55)), ("labial", capa.get("labial", 0.52)), ("canas_barba", canas_barba)):
        if n in rig: rig[n] = float(v)
    hay = {o["pieza"] for o in objetos if o.get("pieza")}
    if lleva - hay: raise SystemExit(f"a este cuerpo le falta en el armario: {sorted(lleva - hay)}")
    for o in objetos:
        q = o.get("pieza")
        if q: o.hide_viewport = o.hide_render = q not in lleva
        for m in o.modifiers:
            if m.name.startswith("Tapa ") or m.name.startswith("Par "): m.show_viewport = m.show_render = m.name[m.name.index(" ") + 1:] in {corto(c) for c in (lleva if m.name[0] == "T" else pares)}
    for n in RG.TODOS:
        if "rasgo_" + n in mandos: mandos["rasgo_" + n] = float(capa["rasgos"].get("rasgo_" + n, 0.0))
    rig.scale = (capa["altura"] or 1.0,) * 3; rig.update_tag(); mandos.update_tag()


def _foto(rig, sal, nombre, cual, tam, lejos=1.15, jpg=False):
    """Una foto de estudio: luz grande delante y a un lado, contraluz y fondo gris. La de la cara mira a la cabeza de verdad: el reposo la deja ladeada."""
    from mathutils import Vector
    esc = bpy.context.scene; k = rig.scale[0]; alto = rig["alto"] * k
    if not bpy.data.objects.get("Foto"):
        c = bpy.data.objects.new("Foto", bpy.data.cameras.new("Foto")); esc.collection.objects.link(c); esc.camera = c; w = esc.world or bpy.data.worlds.new("Foto"); esc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.32, 0.34, 0.37, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.55
        for n, p, e, t in (("Principal", (-1.6, -2.4, 2.4), 130, 1.4), ("Relleno", (2.2, -1.8, 1.5), 35, 2.0), ("Contra", (1.0, 2.2, 2.5), 110, 0.9)): l = bpy.data.lights.new(n, "AREA"); l.energy, l.size = e, t; o = bpy.data.objects.new(n, l); esc.collection.objects.link(o); o.location = p; o.rotation_euler = (Vector((0, 0, 1.2)) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
        me = bpy.data.meshes.new("Suelo de foto"); me.from_pydata([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [], [(0, 1, 2, 3)]); esc.collection.objects.link(bpy.data.objects.new("Suelo de foto", me))
    c = bpy.data.objects["Foto"]; cara = cual.startswith("cara"); h = rig.pose.bones["DEF-spine.006"]; mira = rig.matrix_world @ h.head.lerp(h.tail, 0.3) if cara else Vector((0, 0, alto * 0.50)); d = {"perfil": (1, -0.05), "espalda": (0.25, 1)}.get(cual, (0.22, -1)); q = Vector((*d, 0)).normalized() * (lejos if cara else 4.6 * k); c.location = mira + q + Vector((0, 0, 0.02 if cara else 0.25)); c.data.lens = 85 if cara else 70; c.rotation_euler = (mira - c.location).to_track_quat("-Z", "Y").to_euler(); r = esc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = (tam, int(tam * (1.2 if cara else 1.9)), 100); r.filepath = str(sal / f"{nombre}-{cual}.{'jpg' if jpg else 'png'}"); r.image_settings.color_mode = "RGB"; r.image_settings.file_format = "JPEG" if jpg else "PNG"; r.image_settings.quality = 88 if jpg else 15
    for p in r.bl_rna.properties.keys():                       # sin la ruta del .blend ni la fecha dentro del fichero
        if p.startswith("use_stamp_"): setattr(r, p, False)
    bpy.ops.render.render(write_still=True); print("FOTO", r.filepath)


if __name__ == "__main__":
    import escena as E
    import reparto as R
    a = sys.argv[sys.argv.index("--") + 1:]; arg = lambda n, d=None: a[a.index(n) + 1] if n in a else d; SAL = Path(a[1]).resolve(); SAL.mkdir(parents=True, exist_ok=True); LIB = Path(arg("--libreria", str(Path.home() / "estudio3d/libreria"))).expanduser().resolve(); PZ = Path(arg("--piezas", str(Path.home() / "taller-3d/bajadas"))).expanduser().resolve(); av = []
    f = json.loads(Path(a[0]).read_text(encoding="utf-8")) if a[0].endswith(".json") else {"descripcion": a[0]}; nom = V.limpio(arg("--id") or f.get("personaje_id") or (Path(a[0]).stem if a[0].endswith(".json") else "personaje"))
    if "cuerpo" in f and isinstance(f["cuerpo"], dict): c, k = V.separa(f)                                  # una ficha del taller, tal cual
    else: re = R.Reparto(E.base, arg("--reparto")); q = re.quien(f, av, nom); re.guarda(); c, k = q["cuerpo"], q["capa"]
    b = E.fabrica([(c, k, [], False)], LIB, PZ)[0]; bpy.ops.wm.open_mainfile(filepath=str(b)); bpy.context.preferences.filepaths.save_version = 0; rig = next(o for o in bpy.data.objects if o.type == "ARMATURE" and "alto" in o); aplica(rig, list(bpy.data.collections["Malla"].objects), k, bpy.data.objects["Cara_mandos"]); rig["personaje"] = json.dumps({"cuerpo": c, "capa": k}, ensure_ascii=False); bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(SAL / f"{nom}.blend"), compress=True, copy=False); [print("  aviso:", x) for x in av]; print("HECHO", SAL / f"{nom}.blend")
    if "--foto" in a:
        cu = [x for x in a[a.index("--foto") + 1:] if x in ("cuerpo", "cara", "perfil", "espalda")] or ["cuerpo", "cara"]; esc = bpy.context.scene; esc.render.engine = "CYCLES"; print("RENDER con", E.gpu(esc)); esc.cycles.samples = int(arg("--muestras", 48)); esc.cycles.use_denoising = True; esc.view_settings.look = "AgX - Medium High Contrast"; [_foto(rig, SAL, nom, x, int(arg("--ancho", 480))) for x in cu]
