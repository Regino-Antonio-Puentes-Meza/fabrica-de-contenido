"""La librería de objetos: un .blend por objeto, con una colección de su mismo nombre. Se hace una vez y las escenas la enlazan.

    blender -b --python motor/taller/estudio/libreria.py -- <carpeta de la librería> [excavadora pala …]

Para añadir uno hecho a mano (o cambiar el que hay) basta con dejar `<librería>/objetos/<nombre>.blend` con una colección llamada
`<nombre>`: suelo en z = 0, centro en el origen, frente hacia -y, en metros. Las escenas lo encuentran por ese nombre sin tocar nada más.
"""
import json
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent; sys.path.insert(0, str(AQUI))
from variacion import limpio      # noqa: E402

ADORNO = {"grande", "pequeno", "pequena", "viejo", "vieja", "nuevo", "nueva", "objeto", "el", "la", "de", "rojo", "roja", "azul", "amarillo", "amarilla", "verde", "blanco", "blanca", "negro", "negra", "gris"}      # no cambian de qué objeto se habla


def indice(lib: Path) -> dict:
    """{nombre: lo que se sabe de él}. Manda lo que hay en la carpeta; `libreria.json` solo añade categoría, sinónimos y medidas."""
    f = lib / "libreria.json"; d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    return {p.stem: {"categoria": "", "palabras": [], **d.get(p.stem, {}), "blend": str(p)} for p in sorted((lib / "objetos").glob("*.blend"))}


def busca(pedido: str, ind: dict) -> str | None:
    """El objeto de la librería que corresponde a «excavadora_01» u «objeto_pala_01». Solo si es ese: un «tubo_concreto_grande» no
    es el tubo de acero, y prefiero dejarlo pendiente a poner otra cosa."""
    n = re.sub(r"(_\d+)+$", "", limpio(pedido)); n2 = "_".join(p for p in n.split("_") if p not in ADORNO)
    for q in (n, n2):
        if q in ind: return q
        for k, d in ind.items():
            if q in [limpio(p) for p in (*d["palabras"], k)] or (q.endswith("s") and (q[:-1] in (k, *map(limpio, d["palabras"])) or q[:-2] == k)): return k
    return None


def _caja(col):
    import numpy as np
    from comun import coords
    q = np.concatenate([np.c_[coords(o.data.vertices), np.ones(len(o.data.vertices))] @ np.array(o.matrix_world).T for o in col.all_objects if o.type == "MESH"])[:, :3]; return [[round(float(v), 3) for v in q.min(axis=0)], [round(float(v), 3) for v in q.max(axis=0)]]


def haz(lib: Path, nombres):
    import bpy
    import estados
    import objetos
    from comun import coleccion
    f = lib / "libreria.json"; (lib / "objetos").mkdir(parents=True, exist_ok=True); d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    for n in nombres or objetos.CATALOGO:
        q = objetos.CATALOGO[n]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; c = coleccion(n); q["monta"](c); bpy.context.view_layer.update(); estados.en_objeto(list(c.objects)); c.asset_mark(); c.asset_data.description = f"{n} ({q['categoria']})"; c.asset_data.tags.new(q["categoria"])
        d[n] = {"categoria": q["categoria"], "palabras": list(q["palabras"]), "caja": _caja(c), "agarre": q["agarre"]}; bpy.ops.wm.save_as_mainfile(filepath=str(lib / "objetos" / f"{n}.blend"), compress=True); print("OBJETO", n, len(c.objects), "piezas", d[n]["caja"])
    f.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")


if __name__ == "__main__": a = sys.argv[sys.argv.index("--") + 1:]; haz(Path(a[0]).resolve(), a[1:])
