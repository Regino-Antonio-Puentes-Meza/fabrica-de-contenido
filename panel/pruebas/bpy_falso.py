"""Un `bpy` de mentira, para probar lo que solo son cuentas de los ficheros del «3D realista» que lo importan (paisaje.py, clima.py, escena.py,
encuadre.py…). Se llama a `pon()` antes de importarlos. Todo lo que se le pida a Blender contesta algo y no hace nada: con esto se comprueba
dónde va cada cosa, no cómo se ve."""
import sys
import types


class Nada:
    def __getattr__(self, _): return Nada()
    def __setattr__(self, *_): pass
    def __call__(self, *_, **__): return Nada()
    def __getitem__(self, _): return Nada()
    def __setitem__(self, *_): pass
    def __iter__(self): return iter(())
    def __len__(self): return 0


def pon() -> None:
    m = {n: types.ModuleType(n) for n in ("bpy", "bpy_extras", "bpy_extras.node_utils", "mathutils", "mathutils.bvhtree", "mathutils.kdtree", "mathutils.noise", "bmesh")}
    for n in ("Matrix", "Vector", "Quaternion", "Euler", "Color"):
        setattr(m["mathutils"], n, object)
    m["mathutils"].noise = m["mathutils.noise"]
    m["mathutils.bvhtree"].BVHTree = m["mathutils.kdtree"].KDTree = object
    for n in ("data", "context", "ops", "path", "utils", "props"):
        setattr(m["bpy"], n, Nada())
    m["bpy"].types, m["bpy"].app = types.SimpleNamespace(NodeSocket=object, Object=object), types.SimpleNamespace(version=(4, 5, 18))
    sys.modules.update(m)
