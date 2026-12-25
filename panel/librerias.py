"""Las librerías de JavaScript del panel (Preact, sus hooks y htm), guardadas en el repositorio: panel/web/vendor/.

El panel no tiene paso de compilación ni las baja de internet al instalarse: van commiteadas, como un fichero más, y el
navegador las carga del propio panel (la política de seguridad solo deja ejecutar lo que sirve el panel). Este script es la
única forma de cambiarlas, para que cambiar de versión sea una orden y no un copiar y pegar a mano:

    python panel/librerias.py                      comprueba que lo que hay es lo apuntado (sin red)
    python panel/librerias.py versiones            qué hay y cuál es la última de cada una (con red)
    python panel/librerias.py actualizar           sube cada una a su última versión DENTRO de su versión mayor
    python panel/librerias.py actualizar preact@10.26.4 htm@3.1.1    a una versión concreta
    python panel/librerias.py actualizar --mayor   deja pasar un cambio de versión mayor (lee antes sus notas: rompe cosas)

Lo baja del registro de npm (registry.npmjs.org), comprueba la huella sha512 que publica el registro, saca del paquete solo
los ficheros que hacen falta (sin descomprimir nada en disco), cambia el `import "preact"` de los hooks por la ruta del
fichero de al lado (el navegador no sabe qué es "preact" sin un import map, y un import map en línea lo prohíbe la política
de seguridad), quita la referencia al mapa de fuentes y apunta versiones y huellas en panel/web/vendor/VERSIONES.json.

**La licencia va dentro de cada fichero**, en un comentario al principio (`/*! … */`), con su texto entero: Preact es MIT y
htm Apache 2.0, y las dos piden que el aviso vaya con cada copia. Así no hacen falta ficheros LICENCIA aparte. Ese
comentario no se quita a mano: `comprueba()` mira que esté.
Después: correr las pruebas (panel/pruebas/prueba_librerias.py y las del navegador) y commitear vendor/ entero.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import re
import sys
import tarfile
import urllib.request
from pathlib import Path

VENDOR = Path(__file__).resolve().parent / "web" / "vendor"
APUNTE = VENDOR / "VERSIONES.json"
REGISTRO = "https://registry.npmjs.org"

# qué entrada de cada paquete se sirve y con qué nombre. El fichero de dentro no se escribe a mano: se lee del campo
# «exports» del propio paquete (su módulo ES), que es lo que cambia entre versiones (Preact 10 lo llamaba preact.module.js;
# la 11, preact.mjs). Los imports «desnudos» se cambian por la ruta del fichero servido.
PAQUETES = {
    "preact": {"entradas": {".": "preact.mjs", "./hooks": "hooks.mjs"}},
    "htm": {"entradas": {".": "htm.mjs"}},
}
LICENCIA = "package/LICENSE"
IMPORTS = {"preact": "./preact.mjs"}


def _huella(datos: bytes) -> str:
    return hashlib.sha256(datos).hexdigest()


def _lee_apunte() -> dict:
    try:
        return json.loads(APUNTE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _pide(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "fabrica-librerias", "Accept": "application/json, */*"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def _ficha(paquete: str, version: str) -> dict:
    """La ficha del registro de esa versión (o de la última, con «latest»)."""
    return json.loads(_pide(f"{REGISTRO}/{paquete}/{version}"))


def _ultima_de_su_mayor(paquete: str, mayor: int) -> str:
    """La versión estable más alta con esa versión mayor (sin -beta, -rc…)."""
    todas = json.loads(_pide(f"{REGISTRO}/{paquete}"))["versions"].keys()
    buenas = [v for v in todas if re.fullmatch(rf"{mayor}\.\d+\.\d+", v)]
    if not buenas:
        raise SystemExit(f"{paquete}: no hay ninguna versión {mayor}.x.y en el registro")
    return max(buenas, key=lambda v: tuple(int(x) for x in v.split(".")))


def _mayor(v: str) -> int:
    return int(v.split(".")[0])


def _con_licencia(texto: str, paquete: str, version: str, licencia: str) -> str:
    """El fichero con su licencia delante, entera, en un comentario que no quitan los minificadores (/*! … */)."""
    cuerpo = licencia.strip().replace("*/", "* /")
    return f"/*! {paquete} {version}. Su licencia, que va con el código (así lo pide):\n\n{cuerpo}\n*/\n{texto}"


def _limpia(texto: str) -> str:
    """Imports desnudos → ruta relativa; fuera el comentario del mapa de fuentes (el panel no sirve los .map)."""
    for desnudo, ruta in IMPORTS.items():
        texto = re.sub(rf"""(\bfrom\s*|\bimport\s*)(["']){re.escape(desnudo)}\2""", rf"\g<1>\g<2>{ruta}\g<2>", texto)
    return re.sub(r"\n?//# sourceMappingURL=\S+\s*$", "\n", texto)


def comprueba() -> list[str]:
    """Lo que falla entre lo apuntado y lo que hay en vendor/ (vacío: todo bien)."""
    apunte = _lee_apunte()
    if not apunte.get("paquetes"):
        return [f"no hay {APUNTE.name}: python panel/librerias.py actualizar"]
    fallos = []
    for paquete, info in apunte["paquetes"].items():
        for nombre, huella in info["ficheros"].items():
            f = VENDOR / nombre
            if not f.is_file():
                fallos.append(f"falta {nombre} ({paquete})")
            elif _huella(f.read_bytes()) != huella:
                fallos.append(f"{nombre} no es el de {paquete} {info['version']}: lo ha cambiado alguien a mano")
            elif re.search(r"""\bfrom\s*["'](?![./])""", f.read_text(encoding="utf-8").split("*/", 1)[-1]):
                fallos.append(f"{nombre} importa algo por nombre de paquete: el navegador no sabría de dónde")
            elif not f.read_text(encoding="utf-8").startswith(f"/*! {paquete} {info['version']}. Su licencia"):
                fallos.append(f"{nombre} ha perdido su licencia del principio: sin ella no se puede repartir")
    return fallos


def _modulo_es(ficha: dict, entrada: str) -> str:
    """Dónde está, dentro del paquete, el módulo ES de una entrada («.», «./hooks»), según su campo exports."""
    e = (ficha.get("exports") or {}).get(entrada)
    while isinstance(e, dict):                        # condiciones anidadas: la del navegador o la de import, si no default
        e = next((e[k] for k in ("browser", "import", "module", "default") if k in e), None)
    if not e and entrada == ".":
        e = ficha.get("module")
    if not isinstance(e, str) or not e.endswith((".js", ".mjs")):
        raise SystemExit(f"{ficha['name']} {ficha['version']}: no encuentro el módulo ES de «{entrada}» en su exports")
    return "package/" + e.removeprefix("./")


def baja(paquete: str, version: str) -> dict:
    ficha = _ficha(paquete, version)
    version = ficha["version"]
    integridad = ficha["dist"]["integrity"]                 # «sha512-<base64>»
    tar = _pide(ficha["dist"]["tarball"])
    algoritmo, esperado = integridad.split("-", 1)
    if algoritmo != "sha512" or base64.b64encode(hashlib.sha512(tar).digest()).decode() != esperado:
        raise SystemExit(f"{paquete} {version}: el paquete bajado no tiene la huella que publica el registro; no se toca nada")
    salida, licencia = {}, ""
    with tarfile.open(fileobj=io.BytesIO(tar), mode="r:gz") as t:
        nombres = set(t.getnames())
        for entrada, fuera in PAQUETES[paquete]["entradas"].items():
            dentro = _modulo_es(ficha, entrada)
            if dentro not in nombres:
                raise SystemExit(f"{paquete} {version} dice que trae {dentro} y no viene: hay que mirarlo a mano")
            salida[fuera] = _limpia(t.extractfile(dentro).read().decode("utf-8"))
        if LICENCIA not in nombres:
            raise SystemExit(f"{paquete} {version} no trae su LICENSE: sin ella no se puede repartir; hay que mirarlo a mano")
        licencia = t.extractfile(LICENCIA).read().decode("utf-8")
    salida = {k: _con_licencia(v, paquete, version, licencia).encode("utf-8") for k, v in salida.items()}
    return {"version": version, "integridad": integridad, "salida": salida, "licencia": licencia}


def actualizar(pedidas: list[str], mayor_libre: bool) -> int:
    apunte = _lee_apunte()
    actuales = {p: i["version"] for p, i in apunte.get("paquetes", {}).items()}
    pedidas_d = dict(x.split("@", 1) for x in pedidas)
    for p in pedidas_d:
        if p not in PAQUETES:
            raise SystemExit(f"no sé de {p}: solo de {', '.join(PAQUETES)}")
    nuevas = {}
    for p in PAQUETES:
        if p in pedidas_d:
            v = pedidas_d[p]
        elif p in actuales and not mayor_libre:
            v = _ultima_de_su_mayor(p, _mayor(actuales[p]))
        else:
            v = "latest"
        b = baja(p, v)
        if p in actuales and _mayor(b["version"]) != _mayor(actuales[p]) and not mayor_libre:
            raise SystemExit(f"{p}: {actuales[p]} → {b['version']} es un cambio de versión mayor. Lee sus notas y repite con --mayor.")
        nuevas[p] = b
    # todo bajado y comprobado: ahora sí se escribe (o todo o nada)
    VENDOR.mkdir(parents=True, exist_ok=True)
    paquetes = {}
    for p, b in nuevas.items():
        for nombre, datos in b["salida"].items():
            (VENDOR / nombre).write_bytes(datos)
        (VENDOR / f"LICENCIA-{p}.txt").unlink(missing_ok=True)   # las de antes: ahora va dentro de cada fichero
        paquetes[p] = {"version": b["version"], "integridad": b["integridad"],
                       "ficheros": {n: _huella(d) for n, d in b["salida"].items()}}
        antes = actuales.get(p)
        print(f"  {p}: {antes + ' → ' if antes and antes != b['version'] else ''}{b['version']}{' (sin cambios)' if antes == b['version'] else ''}")
    APUNTE.write_text(json.dumps({"origen": REGISTRO, "paquetes": paquetes}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    fallos = comprueba()
    for f in fallos:
        print("  ✗ " + f)
    print("Ahora: las pruebas (python panel/pruebas/prueba_librerias.py) y commitear panel/web/vendor/." if not fallos else "")
    return 1 if fallos else 0


def versiones() -> int:
    for p, info in _lee_apunte().get("paquetes", {}).items():
        ult = _ficha(p, "latest")["version"]
        misma = _ultima_de_su_mayor(p, _mayor(info["version"]))
        print(f"  {p}: hay {info['version']} · última de su mayor {misma} · última {ult}")
    return 0


def main(args: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if not args:
        fallos = comprueba()
        print("\n".join("  ✗ " + f for f in fallos) or "  ✓ las librerías son las apuntadas en VERSIONES.json")
        return 1 if fallos else 0
    if args[0] == "versiones":
        return versiones()
    if args[0] == "actualizar":
        resto = args[1:]
        return actualizar([x for x in resto if "@" in x], "--mayor" in resto)
    print((__doc__ or "").strip())
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
