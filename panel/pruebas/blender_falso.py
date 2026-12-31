"""Un Blender de mentira, para probar el «3D realista» en segundos, sin Blender, sin librería y sin tarjeta (`prueba_realista.py`).

    env["FABRICA_BLENDER"] = str(blender_falso.pon(carpeta))

Entiende la orden de la casa, `-b [escena.blend] … --python <guion> -- <lo del guion>`:
    escena.py y obra.py   no montan nada: dejan un .blend que es un JSON (de qué acto, cuántos fotogramas), con su informe.json y su bocas.json
    rueda.py              corre la de verdad con un `bpy` de mentira: sale el PNG de un color que dice el acto y el fotograma (`color`)
    viaje.py              copia el .blend; con `--junta`, varios en un .tar sin comprimir
    revisor.py            aprueba la escena, o la rechaza (FALSO_FLOTA, FALSO_AGARRE, FALSO_NO_REVISA); con `--primeros-planos`, una foto por fotograma
    modela.py             no monta nada: mide y fotografía lo que diga el código en un comentario, `# FALSO: {"sueltas": …}` (`prueba_modelar.py`)

Cómo se porta, por el entorno. Lo de una máquina alquilada va por su dirección (MAQUINA: la pone vast_falso.py):
    FALSO_TARDA           lo que tarda cada fotograma, en segundos (0.01)
    FALSO_MUERE           «calle:31»: se cae la primera vez que pinta ese fotograma de ese acto; «calle:31!», siempre
    FALSO_LENTAS          máquinas que tardan cinco veces más
    FALSO_RARAS           máquinas que pintan otra cosa: «10.0.0.2,10.0.0.5»
    FALSO_CIEGAS          máquinas donde Blender no ve la tarjeta
    FALSO_SIN_MPS         máquinas donde no la ve si la comparte con otros (MPS): «10.0.0.2», desde el principio; «10.0.0.2!», solo al pintar
    FALSO_NO_MONTA        un acto que falla al montarse
    FALSO_FLOTA           un acto en el que el revisor ve algo flotando, se monte las veces que se monte
    FALSO_AGARRE          un acto en el que un frasco se coge mal hasta que se ha aprendido a cogerlo (memoria.py)
    FALSO_NO_REVISA       un acto en el que el revisor se cae
"""
from __future__ import annotations

import ast
import json
import os
import re
import runpy
import shutil
import stat
import struct
import sys
import tarfile
import time
import types
import zlib
from pathlib import Path

TARJETA = "NVIDIA GeForce RTX 3050 6GB Laptop GPU"


def pon(carpeta: Path) -> Path:
    """El ejecutable, en esa carpeta."""
    f = Path(carpeta) / "blender"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{Path(__file__).resolve()}" "$@"\n', encoding="utf-8", newline="\n")
    f.chmod(f.stat().st_mode | stat.S_IXUSR)
    return f


def color(acto: str, n: int) -> tuple[int, int, int]:
    """El de un fotograma: el verde dice el acto, y el rojo, por cuál va."""
    return 40 + n % 120, 30 + 45 * (zlib.crc32(acto.encode()) % 5), 60


def png(ancho: int, alto: int, rgb: tuple, raya: tuple[int, int] | None = None) -> bytes:
    """De un solo color. Con cuatro componentes, transparente menos una raya blanca entre esas dos filas."""
    fila = lambda c: b"\0" + bytes(c) * ancho      # noqa: E731
    filas = b"".join(fila((255,) * len(rgb)) if raya and raya[0] <= y < raya[1] else fila(rgb) for y in range(alto))
    trozo = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))      # noqa: E731
    return b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", ancho, alto, 8, 6 if len(rgb) == 4 else 2, 0, 0, 0)) + trozo(b"IDAT", zlib.compress(filas, 1)) + trozo(b"IEND", b"")


def _soy(cual: str) -> bool:
    return (os.environ.get("MAQUINA") or "-") in os.environ.get(cual, "").split(",")


def _ciega(pintando: bool = True) -> bool:
    return _soy("FALSO_CIEGAS") or bool(os.environ.get("CUDA_MPS_PIPE_DIRECTORY")) and (
        _soy("FALSO_SIN_MPS") or pintando and f"{os.environ.get('MAQUINA')}!" in os.environ.get("FALSO_SIN_MPS", "").split(","))


def _monta(guion: str, a: list[str]) -> None:
    carpeta = Path(a[1])
    if guion == "escena.py":
        J = json.loads(Path(a[0]).read_text(encoding="utf-8"))
        n, tam, huella = round(J["salida"]["duracion_segundos"] * 30), [int(x) for x in J["salida"]["resolucion"].split("x")], J["acto"]["huella"]
        dicen = {p["personaje_id"]: p.get("dice") or [] for p in J["personajes"]}
        id_, acto = J["escena_id"], Path(a[0]).parent.name
    else:
        J = json.loads(Path(a[a.index("--acto") + 1]).read_text(encoding="utf-8"))
        compile(Path(a[0]).read_text(encoding="utf-8"), a[0], "exec")
        n, tam, huella, id_, acto = J["fotogramas"], J["tamano"], J["huella"], J["escena_id"], J["acto"]
        dicen = {k: p["dice"] for k, p in J["personajes"].items()}
    if acto == os.environ.get("FALSO_NO_MONTA"):
        raise SystemExit("ValueError: de mentira, este acto no se monta")
    dicen = {k: l for k, l in dicen.items() if l}
    corte = max(1, n // 2)
    planos = [{"n": i, "de": de, "a": hasta, "plano": p, "quien": list(dicen)} for i, (de, hasta, p) in enumerate([(1, corte, "conjunto"), (corte + 1, n, "medio")], 1) if hasta >= de]
    suena = lambda l, f: any(w["ini"] <= (f - 1) / 30 < w["fin"] for w in l)      # noqa: E731
    bocas = {"fps": 30, "ancho": tam[0], "alto": tam[1], "planos": planos, "huella": huella, "calla": [], "dice": {k: [w["i"] for w in l] for k, l in dicen.items()},
             "fotogramas": [[{"actor": k, "plano": 1 if f <= corte else 2, "abre": 0.8 if suena(l, f) else 0.0, "giro": 20, "alto": 0.2 * tam[1], "en": [tam[0] // 2, tam[1] // 3], "dentro": True,
                              "oculto": False} for k, l in dicen.items()] for f in range(1, n + 1)]}
    carpeta.mkdir(parents=True, exist_ok=True)
    escribe = lambda f, d: f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")      # noqa: E731
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "herramientas"))
    import memoria
    escribe(carpeta / f"{id_}.blend", {"acto": acto, "fotogramas": n, "tam": tam, "sabe": sorted(memoria.agarres()["objetos"])})
    escribe(carpeta / "informe.json", {"escena_id": id_, "fotogramas": n, "clase": "despejado|dia|calle", "avisos": [], "generacion": None})
    escribe(carpeta / "bocas.json", bocas)


def _revisa(blend: Path, a: list[str]) -> None:
    """Lo que deja revisor.py, sin medir nada."""
    d, es = json.loads(blend.read_text(encoding="utf-8")), lambda x: os.environ.get(x) == json.loads(blend.read_text(encoding="utf-8"))["acto"]
    if "--primeros-planos" in a:
        sale = Path(a[a.index("--primeros-planos") + 1])
        sale.mkdir(parents=True)
        for n in a[a.index("--cuadros") + 1].split(",") if "--cuadros" in a else ["1"]:
            (sale / f"frasco-ana-{int(n):04d}-frente.png").write_bytes(png(48, 48, (90, 90, 90)))
        return
    if es("FALSO_NO_REVISA"):
        raise SystemExit("ValueError: de mentira, este acto no se puede revisar")
    fuente = (Path(__file__).resolve().parents[2] / "motor/taller/estudio/revisor.py").read_text(encoding="utf-8")
    mal = lambda t, o, cuanto: {t: [{"frame": 12, "objeto_id": o, "personaje_id": "ana", "mano": "derecha", **cuanto, "arreglo": f"«{o}» no está bien cogido"}]}      # noqa: E731
    r = {"version": int(re.search(r"^VERSION = (\d+)", fuente, re.M)[1]), "estado": "aprobada", "fallas": {}, "avisos": {}, "sostenidos": []}
    if es("FALSO_FLOTA"):
        r |= {"estado": "requiere corrección", "fallas": mal("objeto_flotante", "Botella", {"distancia_mano": 4.2})}
    if es("FALSO_AGARRE"):
        r["sostenidos"] = [{"objeto_id": "Frasco", "personaje_id": "ana", "lado": "R", "categoria": "cilindrico"}]
        if "frasco" not in d["sabe"]:
            r |= {"estado": "requiere corrección", "fallas": mal("objeto_incrustado", "Frasco", {"hondo": 1.6}), "agarres": [
                {"objeto": "frasco", "objeto_id": "Frasco", "personaje_id": "ana", "mano": "derecha", "agarre": "cilindrico", "tipo": "puno", "corrige": {"palma_mm": 12.0, "cierre": {"thumb": -8.0}},
                 "antes": {"falta": 0.0, "hondo": 1.6}, "despues": {"falta": 0.0, "hondo": 0.3}, "a_prueba": True}]}
    Path(a[a.index("--a") + 1]).write_text(json.dumps({**r, "sello": a[a.index("--sello") + 1]}, ensure_ascii=False), encoding="utf-8")


def _modela(a: list[str]) -> None:
    codigo, carpeta = Path(a[0]).read_text(encoding="utf-8"), Path(a[1])
    if "1 / 0" in codigo:
        print('Traceback (most recent call last):\n  File "/un/sitio/pieza.py", line 3, in cubo\nZeroDivisionError: division by zero')
        raise SystemExit(3)
    if "# CUELGA" in codigo:
        time.sleep(600)
    dec = next(d for f in ast.parse(codigo).body if isinstance(f, ast.FunctionDef) for d in f.decorator_list)
    n, categoria, *palabras = [ast.literal_eval(x) for x in dec.args]                  # type: ignore[attr-defined]
    dicho = re.search(r"# FALSO: (.*)", codigo)
    m = {"ficha": {"categoria": categoria, "palabras": palabras, "caja": [[-0.15, -0.15, 0], [0.15, 0.15, 0.42]], "agarre": None}, "piezas": 2, "vertices": 900, "tamano": [0.3, 0.3, 0.42], "suelo": 0.0,
         "centro": [0.0, 0.0], "sueltas": [], "sin_material": [], "junto_a": "lata", **(json.loads(dicho[1]) if dicho else {})}
    (carpeta / f"{n}.blend").write_text(codigo, encoding="utf-8")
    (carpeta / "medidas.json").write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")
    for i, f in enumerate(("frente", "lado", "detras", "tamano")):
        (carpeta / f"{f}.jpg").write_bytes(png(56, 56, (70 + 40 * i, zlib.crc32(codigo.encode()) % 200, 120)))
    print("HECHO", n)


def _bpy(blend: Path) -> types.SimpleNamespace:
    """Lo justo de `bpy` para que corra rueda.py."""
    N, d, va = types.SimpleNamespace, json.loads(blend.read_text(encoding="utf-8")), {"n": 1}
    r = N(resolution_x=d["tam"][0], resolution_y=d["tam"][1], image_settings=N(), use_motion_blur=True, filepath="")

    class Tarjetas:
        devices = [] if _ciega() else [N(type="CUDA", name=TARJETA, use=False)]

        def get_devices(self) -> None:
            pass

        @property
        def compute_device_type(self) -> str:
            return "CUDA"

        @compute_device_type.setter
        def compute_device_type(self, t: str) -> None:
            if t != "CUDA":                                  # como en WSL: ni OPTIX
                raise TypeError(t)

    def pinta(write_still: bool = True) -> None:
        apagada = os.environ.get("TRABAJO") and (Path(os.environ["TRABAJO"]).parent / "muerta").exists()
        time.sleep(float(os.environ.get("FALSO_TARDA") or 0.01) * (5 if _soy("FALSO_LENTAS") else 1))
        ya = blend.with_suffix(".cayo")
        este, muere = f"{d['acto']}:{va['n']}", os.environ.get("FALSO_MUERE")
        if apagada or muere == este + "!":
            os._exit(139)
        if muere == este and not ya.exists():
            ya.touch()
            os._exit(139)
        if r.use_motion_blur:
            print(f"ESTELA {va['n']}", flush=True)
        c = color(d["acto"], va["n"])
        Path(r.filepath).write_bytes(png(r.resolution_x, r.resolution_y, tuple(255 - x for x in c) if _soy("FALSO_RARAS") else c))

    cosa = lambda t: N(type=t, instance_type="NONE", material_slots=[], animation_data=None, get=lambda k: None, data=N(attributes={}))      # noqa: E731
    esc = N(render=r, cycles=N(device="CPU", transparent_max_bounces=8), frame_end=d["fotogramas"], frame_set=lambda n: va.update(n=n), get={"movidos": json.dumps(d.get("movidos"))}.get)
    return N(context=N(scene=esc, preferences=N(addons={"cycles": N(preferences=Tarjetas())})), data=N(libraries=[], materials=[], objects=[cosa("MESH"), cosa("CAMERA")]), path=N(abspath=lambda x: x), ops=N(render=N(render=pinta)))


def main() -> int:
    a = sys.argv[1:]
    if "--version" in a:
        print("Blender 4.5.18 (de mentira)")
        return 0
    guion, suyo = Path(a[a.index("--python") + 1]), a[a.index("--") + 1:]
    blend = next((Path(x) for x in a[:a.index("--")] if x.endswith(".blend")), None)
    if guion.name in ("escena.py", "obra.py"):
        _monta(guion.name, suyo)
    elif guion.name == "revisor.py":
        _revisa(blend, suyo)
    elif guion.name == "modela.py":
        _modela(suyo)
    elif guion.name == "viaje.py" and suyo[0] == "--junta":
        with tarfile.open(suyo[1], "w") as t:
            for acto, f in (x.split("=", 1) for x in suyo[2:]):
                t.add(f, f"actos/{acto}.blend")
    elif guion.name == "viaje.py":
        shutil.copyfile(blend, suyo[0])
    elif "--calienta" in suyo:                               # solo lo que dice: aquí no hay nada que preparar
        print("RUEDA lista, con CPU, en 0 s" if _ciega(False) else f"RUEDA lista, con OPTIX · {TARJETA}, en 0 s")
    elif guion.name == "rueda.py":
        sys.modules["bpy"] = _bpy(blend) if blend else types.SimpleNamespace(context=types.SimpleNamespace(scene=None))      # type: ignore[assignment]
        runpy.run_path(str(guion), run_name="__main__")
    else:
        print(f"no sé hacer {guion.name}")
        return 3
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit as e:
        if isinstance(e.code, str):                          # como `--python-exit-code 3`
            print(e.code)
            sys.exit(3)
        raise
