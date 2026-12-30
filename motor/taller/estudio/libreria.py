"""La librería de objetos: un .blend por objeto, con una colección de su mismo nombre. Se hace una vez y las escenas la enlazan.

    blender -b --python motor/taller/estudio/libreria.py -- <carpeta de la librería> [excavadora pala …]

Para añadir uno hecho a mano (o cambiar el que hay) basta con dejar `<librería>/objetos/<nombre>.blend` con una colección llamada
`<nombre>`: suelo en z = 0, centro en el origen, frente hacia -y, en metros. Las escenas lo encuentran por ese nombre sin tocar nada más.

Los que ha modelado Claude y ha aprobado una persona (`herramientas/modelar.py`) están en la memoria del 3D realista, con su código: si la librería se borra,
se rehacen de ahí con los demás.
"""
import json
import os
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
if str(AQUI) not in sys.path: sys.path.insert(0, str(AQUI))
if (_h := str(AQUI.parents[2] / "herramientas")) not in sys.path: sys.path.append(_h)
import memoria as MM      # noqa: E402
from variacion import limpio      # noqa: E402

ADORNO = {"grande", "pequeno", "pequena", "viejo", "vieja", "nuevo", "nueva", "objeto", "el", "la", "de", "rojo", "roja", "azul", "amarillo", "amarilla", "verde", "blanco", "blanca", "negro", "negra", "gris"}      # no cambian de qué objeto se habla


def indice(lib: Path) -> dict:
    """{nombre: lo que se sabe de él}. Manda lo que hay en la carpeta; `libreria.json` solo añade categoría, sinónimos y medidas. `propio`: no es del catálogo de la fábrica (objetos.py), sino uno modelado y aprobado, o el que alguien ha dejado ahí a mano."""
    f = lib / "libreria.json"; d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    return {p.stem: {"categoria": "", "palabras": [], **(x := d.get(p.stem, {})), "blend": str(p), "propio": not x or bool(x.get("modelado")) or x.get("peso", (y := p.stat().st_size)) != p.stat().st_size} for p in sorted((lib / "objetos").glob("*.blend"))}


def _cuadra(pedido, d) -> bool:
    """Si ese modelo puede ser lo que se pide, por lo que mide: «fuente» es otra palabra para una bandeja, y la de una plaza tiene cuatro metros. Si de uno de los dos no se sabe, sí."""
    from tipos import mide
    m, c = mide(pedido), d.get("caja")
    if not m or not c: return True
    a, b = max(m[:3]), max(float(y) - float(x) for x, y in zip(*c)); return b <= 0 or 1 / 3.5 < a / b < 3.5


def busca(pedido: str, ind: dict) -> str | None:
    """El objeto de la librería que corresponde a «excavadora_01» u «objeto_pala_01». Solo si es ese: un «tubo_concreto_grande» no
    es el tubo de acero, y prefiero dejarlo pendiente a poner otra cosa."""
    n = re.sub(r"(_\d+)+$", "", limpio(pedido)); n2 = "_".join(p for p in n.split("_") if p not in ADORNO)
    for q in (n, n2):
        if q in ind: return q
        for k, d in ind.items():
            if q != k and not _cuadra(q, d): continue
            if q in [limpio(p) for p in (*d["palabras"], k)] or (q.endswith("s") and (q[:-1] in (k, *map(limpio, d["palabras"])) or q[:-2] == k)): return k
    return None


def _caja(col):
    import numpy as np
    from comun import coords
    q = np.concatenate([np.c_[coords(o.data.vertices), np.ones(len(o.data.vertices))] @ np.array(o.matrix_world).T for o in col.all_objects if o.type == "MESH"])[:, :3]; return [[round(float(v), 3) for v in q.min(axis=0)], [round(float(v), 3) for v in q.max(axis=0)]]


def carga(ruta) -> str:
    """Al catálogo, un objeto que está escrito en su propio fichero: una función como las de objetos.py. Devuelve su nombre."""
    import objetos
    from comun import malla
    antes = dict(objetos.CATALOGO); exec(compile(Path(ruta).read_text(encoding="utf-8"), str(ruta), "exec"), {**vars(objetos), "malla": malla}); return next(n for n, d in objetos.CATALOGO.items() if antes.get(n) is not d)


def monta(n: str, ruta: Path) -> dict:
    """Uno del catálogo, en su .blend. Devuelve lo que se apunta de él en `libreria.json`."""
    import bpy
    import estados
    import objetos
    from comun import coleccion
    q = objetos.CATALOGO[n]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; c = coleccion(n); q["monta"](c); bpy.context.view_layer.update(); estados.en_objeto(list(c.objects)); c.asset_mark(); c.asset_data.description = f"{n} ({q['categoria']})"; c.asset_data.tags.new(q["categoria"])
    d = {"categoria": q["categoria"], "palabras": list(q["palabras"]), "caja": _caja(c), "agarre": q["agarre"]}; bpy.ops.wm.save_as_mainfile(filepath=str(ruta), compress=True); d["peso"] = ruta.stat().st_size; print("OBJETO", n, len(c.objects), "piezas", d["caja"]); return d


def apunta(lib: Path, fichas: dict) -> None:
    """En `libreria.json`, lo que se sabe de esos objetos; con None, se olvida. Entero o nada: puede haber una escena leyéndolo."""
    f = lib / "libreria.json"; d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}; d.update(fichas); t = f.with_suffix(".tmp"); t.write_text(json.dumps({n: x for n, x in d.items() if x is not None}, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n"); os.replace(t, f)


def haz(lib: Path, nombres):
    import objetos
    (lib / "objetos").mkdir(parents=True, exist_ok=True); suyos = set()
    for n, f in MM.modelados().items():
        if not nombres or n in nombres: suyos.add(carga(f))
    apunta(lib, {n: {**monta(n, lib / "objetos" / f"{n}.blend"), **({"modelado": True} if n in suyos else {})} for n in nombres or list(objetos.CATALOGO)})


if __name__ == "__main__": a = sys.argv[sys.argv.index("--") + 1:]; haz(Path(a[0]).resolve(), a[1:])
