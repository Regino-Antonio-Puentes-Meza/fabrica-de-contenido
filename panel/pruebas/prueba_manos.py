"""    python panel/pruebas/prueba_manos.py

LAS MANOS NO PIERDEN MÁQUINAS (herramientas/manos.py, 24-11-2026), probado sin vast.ai ni SSH: una cuenta de vast.ai de
mentira (alquila, lista por páginas y destruye, y puede tardar en quitar una, decir que no o no contestar), procesos vivos y
muertos de mentira y máquinas que «contestan». El 23-11-2026 la fábrica de ARGOS, de la que estas manos son copia, dejó siete
máquinas encendidas sin trabajo unas 30 horas (80 $): el tope del día dijo que no a un trabajo que ya había sacado de la lista
su máquina guardada. Cada caso es una forma de perder una máquina, y que no se pierde. No alquila nada, no toca la cuenta y no
lanza ningún proceso (ni vigías, ni el repaso del panel)."""
from __future__ import annotations

import atexit
import importlib.util
import io
import json
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import types
from pathlib import Path
from urllib.parse import parse_qs, urlparse

RAIZ = Path(__file__).resolve().parents[2]
sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
TMP = Path(tempfile.mkdtemp(prefix="prueba-manos-"))
atexit.register(shutil.rmtree, TMP, ignore_errors=True)
os.environ.update({"MANOS_CASA": str(TMP / "casa"), "MANOS_TOPE_DIA": "6", "MANOS_GUARDAR_S": "600", "MANOS_GRACIA_S": "600",
                   "VAST_API_KEY": "de-mentira", "NOCTURNO_DATOS": str(TMP / "panel-datos")})
os.environ.pop("FABRICA_SIN_MAQUINAS", None)
sys.path.insert(0, str(RAIZ / "herramientas"))
spec = importlib.util.spec_from_file_location("manos", RAIZ / "herramientas" / "manos.py")
manos = importlib.util.module_from_spec(spec)
sys.modules["manos"] = manos            # el panel la importa por su nombre: que encuentre esta, la de mentira
spec.loader.exec_module(manos)          # type: ignore[union-attr]

fallos: list[str] = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


class Vast:
    """La cuenta de vast.ai de mentira: lo justo de /v0/asks, /v0/instances/<id> y /v1/instances/ (por páginas)."""

    def __init__(self) -> None:
        self.inst: dict[int, dict] = {}
        self.sig = 7000
        self.creadas: list[str] = []            # la etiqueta con que se alquiló cada una
        self.discos: list[int] = []             # y con cuánto disco
        self.borradas: list[int] = []           # las que de verdad dejaron de estar
        self.fallar_delete: set[int] = set()    # el DELETE contesta 500 y la máquina sigue
        self.miente: set[int] = set()           # el DELETE dice que sí y la máquina sigue
        self.dice_no: set[int] = set()          # el DELETE contesta 200 con «success: false» y la máquina sigue
        self.tarda: dict[int, int] = {}         # después del DELETE, cuántas lecturas más la sigue enseñando
        self.borrando: dict[int, int] = {}
        self.sin_lectura = False                # leer una máquina: vast.ai no contesta
        self.perder_respuesta = False           # el alquiler se hace, pero su respuesta no llega
        self.corta_al_alquilar = False          # llega un kill con el alquiler a medias
        self.pagina = 25
        self.cerrojo = threading.Lock()

    def pon(self, iid: int, label: str, dph: float = 0.45, edad: float = 3600.0) -> None:
        self.inst[iid] = {"id": iid, "label": label, "dph_total": dph, "actual_status": "running", "start_date": time.time() - edad,
                          "machine_id": 11, "host_id": 111, "gpu_name": "RTX 4070", "cpu_name": "AMD Ryzen 9 7950X",
                          "geolocation": "France, FR"}

    def _quita(self, iid: int) -> None:
        if self.inst.pop(iid, None) is not None:
            self.borradas.append(iid)

    def api(self, metodo: str, ruta: str, cuerpo: dict | None = None, timeout: int = 40) -> dict:
        with self.cerrojo:
            iid = int(ruta.split("?")[0].strip("/").split("/")[-1]) if ruta.startswith("/v0/instances/") else None
            if metodo == "GET" and ruta.startswith("/v1/instances/"):
                q = parse_qs(urlparse(ruta).query)
                limite = min(int(q.get("limit", ["25"])[0]), self.pagina)
                tras = q.get("after_token", [None])[0]
                ids = sorted(i for i in self.inst if not tras or i > int(tras))
                pag = ids[:limite]
                return {"instances": [dict(self.inst[i]) for i in pag], "next_token": str(pag[-1]) if len(ids) > len(pag) else None}
            if metodo == "DELETE" and iid is not None:
                if iid in self.fallar_delete:
                    raise manos.Fallo(f"vast.ai DELETE /v0/instances/{iid}/: 500 de mentira")
                if iid not in self.inst:
                    raise manos.Fallo(f"vast.ai DELETE /v0/instances/{iid}/: 404 no_such_instance")
                if iid in self.dice_no:
                    return {"success": False, "msg": "de mentira"}
                if iid not in self.miente:
                    if self.tarda.get(iid):
                        self.borrando[iid] = self.tarda.pop(iid)
                    else:
                        self._quita(iid)
                return {"success": True}
            if metodo == "GET" and iid is not None:
                if self.sin_lectura:
                    raise manos.Fallo(f"vast.ai no contesta (GET /v0/instances/{iid}/): timed out")
                if iid in self.borrando:
                    self.borrando[iid] -= 1
                    if self.borrando[iid] < 0:
                        del self.borrando[iid]
                        self._quita(iid)
                m = self.inst.get(iid)
                return {"instances": dict(m) if m else None}
            if metodo == "PUT" and ruta.startswith("/v0/asks/"):
                self.sig += 1
                self.pon(self.sig, (cuerpo or {})["label"], 0.45, edad=0)
                self.creadas.append((cuerpo or {})["label"])
                self.discos.append((cuerpo or {})["disk"])
                if self.corta_al_alquilar:
                    os.kill(os.getpid(), signal.SIGTERM)
                if self.perder_respuesta:
                    raise manos.Fallo("vast.ai no contesta (PUT /v0/asks/1/): timed out")
                return {"success": True, "new_contract": self.sig}
        raise AssertionError(f"llamada no esperada a vast.ai: {metodo} {ruta}")


class Hecho:
    def __init__(self, rc: int) -> None:
        self.returncode, self.stdout, self.stderr = rc, b"", b""


VAST = Vast()
VIVOS: set[int] = set()                     # los procesos «vivos»; los demás están muertos
SSH = {"pkill": 0, "azar": False}
POPEN: dict = {"falla": False, "vigias": []}
OFERTAS = {"caida": False, "llamadas": 0, "n": 3}
PREPARA: dict = {"rc": 0, "lanza": None, "azar": False, "rcs": [], "donde": []}
DICHO: list[str] = []
OFERTA = {"id": 100, "machine_id": 11, "host_id": 111, "gpu_name": "RTX 4070", "cpu_name": "AMD Ryzen 9 7950X",
          "cpu_cores_effective": 16, "cpu_ram": 64000, "geolocation": "France, FR", "dph_total": 0.45}
_dormir = time.sleep


def run_falso(args, *a, **k):              # el SSH: la limpieza de una guardada y la mirada a los gráficos
    orden = " ".join(map(str, args))
    if "pkill" in orden:
        return Hecho(random.choice([0, 0, 0, 255]) if SSH["azar"] else SSH["pkill"])
    return Hecho(0)


def popen_falso(args, *a, **k):            # el vigía de una guardada: se apunta, no se lanza
    if POPEN["falla"]:
        raise OSError("de mentira: no se puede lanzar el vigía")
    if "vigia" in args:
        POPEN["vigias"].append(int(args[args.index("vigia") + 1]))
    return types.SimpleNamespace(pid=0)


def ofertas_falsas(n: int = 10, perfil: dict | None = None, valora=None) -> list[dict]:
    OFERTAS["llamadas"] += 1
    if OFERTAS["caida"]:
        raise manos.Fallo("vast.ai no contesta (POST /v0/bundles/): timed out")
    return [dict(OFERTA, id=100 + i) for i in range(min(n, OFERTAS["n"]))]


def prepara_falso(destino, paquete, orden, salida, max_s, oferta, fila, mientras=None, **_) -> int:
    PREPARA["donde"].append(oferta["id"])
    if PREPARA["lanza"] is not None:
        e, PREPARA["lanza"] = PREPARA["lanza"], None
        raise e
    rc = PREPARA["rcs"].pop(0) if PREPARA["rcs"] else random.choice([0, 0, 0, 1, 4]) if PREPARA["azar"] else PREPARA["rc"]
    fila.update(subir_s=1, orden_s=2, bajar_s=1, rc=rc)
    return rc


manos._api = lambda *a, **k: VAST.api(*a, **k)
manos.subprocess = types.SimpleNamespace(run=run_falso, Popen=popen_falso, DEVNULL=subprocess.DEVNULL, PIPE=subprocess.PIPE,
                                         STDOUT=subprocess.STDOUT, TimeoutExpired=subprocess.TimeoutExpired)
manos.time = types.SimpleNamespace(time=time.time, sleep=lambda s: _dormir(0.001) if s else None)   # sin esperar de verdad
manos._vivo = lambda pid: int(pid or 0) in VIVOS
manos.ofertas = ofertas_falsas
manos.esperar = lambda iid, limite=0: ["10.0.0.1", 22]
manos.prueba_red = lambda destino, mb=8: 50.0
prepara_de_verdad, manos._prepara_y_corre = manos._prepara_y_corre, prepara_falso
manos._di = lambda texto: DICHO.append(texto)
YO = manos.DE_AQUI
OTRA = manos.ETIQUETA + "-i" + ("000000" if not YO.endswith("000000") else "111111")      # otra instalación, misma cuenta


def lee(f: Path, defecto):
    return manos._lee(f, defecto)


def limpio(gastado_hoy: float = 0.0) -> None:
    VAST.__init__()
    for f in (manos.GUARDADAS, manos.EN_USO, manos.SIN_DUENO, manos.MALAS, manos.LIBRO):
        f.unlink(missing_ok=True)
    for gf in (manos.GUARDIAS.glob("*.json") if manos.GUARDIAS.is_dir() else []):
        gf.unlink()
    manos.CASA.mkdir(parents=True, exist_ok=True)
    if gastado_hoy:
        manos.LIBRO.write_text(json.dumps({"fecha": manos._ahora(), "trabajo": "antes", "estado": "hecho", "coste": gastado_hoy}) + "\n",
                               encoding="utf-8")
    VIVOS.clear()
    VIVOS.add(os.getpid())
    SSH.update(pkill=0, azar=False)
    POPEN.update(falla=False, vigias=[])
    OFERTAS.update(caida=False, llamadas=0, n=3)
    PREPARA.update(rc=0, lanza=None, azar=False, rcs=[], donde=[])


def guardada(iid: int, trabajo: str = "render-v1", hace_s: float = 60.0, dph: float = 0.45) -> None:
    VAST.pon(iid, f"{YO}-{trabajo}", dph)
    g = {"iid": iid, "destino": ["10.0.0.1", 22], "oferta": dict(OFERTA, dph_total=dph), "maquina": {"gpu_name": "RTX 4070", "dph_total": dph},
         "dph": dph, "trabajo": trabajo, "libre": time.time() - hace_s}
    manos._escribe(manos.GUARDADAS, lee(manos.GUARDADAS, []) + [g])


def en_uso(iid: int, pid: int, trabajo: str, hace_s: float = 60.0) -> None:
    manos._escribe(manos.EN_USO, lee(manos.EN_USO, []) + [{"iid": iid, "pid": pid, "trabajo": trabajo, "desde": time.time() - hace_s}])


def guardia_de(video: str, estado: str, pid: int, iid: int | None = None, hace_s: float = 300.0) -> None:
    manos.GUARDIAS.mkdir(parents=True, exist_ok=True)
    g: dict = {"estado": estado, "pid": pid, "ts": time.time()}
    if iid:
        g.update(iid=iid, destino=["10.0.0.1", 22], oferta=dict(OFERTA), maquina={"gpu_name": "RTX 4070"}, dph=0.4,
                 desde=time.time() - hace_s, uso=time.time(), tandas=0)
    manos._escribe(manos._guardia_f(video), g)


def sin_dueno() -> dict:
    return lee(manos.SIN_DUENO, {}) or {}


def atrasa_sin_dueno(s: float = 601) -> None:
    """Que lo apuntado como sin dueño se viera así hace `s` segundos (la gracia, pasada)."""
    manos._escribe(manos.SIN_DUENO, {k: {**v, "visto": float(v["visto"]) - s} for k, v in sin_dueno().items()})


def filas() -> list[dict]:
    return manos.libro(7)


def fila_de(iid: int) -> dict:
    suyas = [f for f in filas() if f.get("instancia") == iid and f.get("estado") != "alquilada"]
    return suyas[-1] if suyas else {}


def correr(nombre: str, max_min: float = 30) -> dict:
    return manos.correr(TMP / "trabajo.tar", "true", TMP / "salida", nombre, max_min)


def sin_fantasmas(que: str) -> None:
    comprueba(f"{que}: nada se queda en en-uso.json", not lee(manos.EN_USO, []), lee(manos.EN_USO, []))


print("1. El tope dice que no con una máquina guardada (lo del 23-11-2026)")
limpio(gastado_hoy=3.6)          # 3,6 × 1,6 + lo peor de esta (0,36) pasa de 6
guardada(5001)
try:
    correr("render-v2")
    comprueba("el tope tenía que decir que no", False)
except manos.Fallo as e:
    comprueba("el trabajo falla por el tope", "tope" in str(e), e)
comprueba("la guardada se destruye en el momento, no se queda alquilada", 5001 in VAST.borradas and 5001 not in VAST.inst)
comprueba("y no queda en guardadas.json", not lee(manos.GUARDADAS, []))
comprueba("lo que esperó va al libro", str(fila_de(5001).get("estado")).startswith("guardada, sin usar: el tope"), fila_de(5001))
comprueba("y no se alquiló nada ni se buscaron ofertas", not VAST.creadas and OFERTAS["llamadas"] == 0)
sin_fantasmas("tope con guardada")

print("2. La búsqueda de vast.ai no contesta")
limpio()
guardada(5002)
OFERTAS["caida"] = True
fila = correr("render-v3")
comprueba("con una guardada, el trabajo sale igual en ella", fila.get("estado") == "hecho" and fila.get("instancia") == 5002, fila)
comprueba("sin buscar ofertas", OFERTAS["llamadas"] == 0, OFERTAS)
comprueba("y la guardada queda guardada otra vez, con su vigía", [g["iid"] for g in lee(manos.GUARDADAS, [])] == [5002]
          and POPEN["vigias"] == [5002] and 5002 in VAST.inst)
sin_fantasmas("búsqueda caída con guardada")
limpio()
guardada(5003)
OFERTAS["caida"] = True
SSH["pkill"] = 255                  # la guardada ya no contesta, y la búsqueda tampoco
try:
    correr("render-v3b")
    comprueba("sin máquina que sirva, el trabajo tenía que fallar", False)
except manos.Fallo as e:
    comprueba("el trabajo falla porque vast.ai no contesta", "no contesta" in str(e), e)
comprueba("la guardada que no contestaba, destruida", 5003 in VAST.borradas and not lee(manos.GUARDADAS, []))
sin_fantasmas("búsqueda caída sin guardada que sirva")

print("3. El camino de siempre: la guardada se usa y se guarda; la nueva que sale se guarda; la que falla se destruye")
limpio()
guardada(5004)
fila = correr("render-v4")
comprueba("en la guardada, hecho, y guardada otra vez", fila.get("estado") == "hecho" and fila.get("instancia") == 5004
          and [g["iid"] for g in lee(manos.GUARDADAS, [])] == [5004])
limpio()
fila = correr("render-v5")
iid = fila.get("instancia")
comprueba("una nueva, con la etiqueta de esta instalación, hecha y guardada",
          fila.get("estado") == "hecho" and VAST.creadas == [f"{YO}-render-v5"] and [g["iid"] for g in lee(manos.GUARDADAS, [])] == [iid])
sin_fantasmas("nueva bien")
limpio()
PREPARA["rc"] = 4                   # el fallo es del vídeo: la máquina está bien y se guarda
fila = correr("render-v5b")
comprueba("rc 4: la máquina se guarda", fila.get("estado") == "falló" and len(lee(manos.GUARDADAS, [])) == 1)
limpio()
PREPARA["rc"] = 1
fila = correr("render-v5c")
comprueba("rc 1: se destruye", fila.get("estado") == "falló" and fila.get("instancia") in VAST.borradas and not VAST.inst)
sin_fantasmas("nueva mal")

print("4. El tope con una nueva no alquila nada")
limpio(gastado_hoy=3.6)
try:
    correr("render-v6")
    comprueba("el tope tenía que decir que no", False)
except manos.Fallo:
    pass
comprueba("ninguna máquina alquilada", not VAST.inst and not VAST.creadas)
sin_fantasmas("tope con nueva")

print("5. Un kill (SIGTERM: sys.exit) en cualquier momento")
limpio()
PREPARA["lanza"] = SystemExit(143)
try:
    correr("render-v7")
except SystemExit:
    pass
comprueba("a media orden, en una nueva: destruida al salir", VAST.creadas and not VAST.inst and VAST.borradas)
sin_fantasmas("kill en una nueva")
limpio()
guardada(5005)
PREPARA["lanza"] = SystemExit(143)
try:
    correr("render-v7b")
except SystemExit:
    pass
comprueba("a media orden, en una guardada: destruida al salir", 5005 in VAST.borradas and not lee(manos.GUARDADAS, []))
sin_fantasmas("kill en una guardada")
limpio()
guardada(5006)
reservado = manos._reservado_hoy
manos._reservado_hoy = lambda: (_ for _ in ()).throw(SystemExit(143))     # antes de que la guardada llegue al trabajo
try:
    correr("render-v7c")
except SystemExit:
    pass
manos._reservado_hoy = reservado
comprueba("antes de llegar al trabajo: la guardada, destruida", 5006 in VAST.borradas and not VAST.inst)
comprueba("y al libro, con el porqué", fila_de(5006).get("estado") == "guardada, sin usar: pararon el proceso", fila_de(5006))
sin_fantasmas("kill antes del trabajo")

if os.name != "nt":
    limpio()
    VAST.corta_al_alquilar, de_antes = True, signal.signal(signal.SIGTERM, lambda *a: sys.exit(143))      # como hace manos.py al arrancar
    try:
        correr("render-v7c")
        comprueba("el kill tenía que pararlo", False)
    except SystemExit as e:
        comprueba("mientras se está alquilando: se acaba de alquilar, se apunta y se destruye", e.code == 143 and VAST.creadas and not VAST.inst, (VAST.creadas, VAST.inst))
    signal.signal(signal.SIGTERM, de_antes)
    sin_fantasmas("kill al alquilar")

print("6. Si no se puede lanzar el vigía, la máquina no se queda guardada sin vigilar")
limpio()
POPEN["falla"] = True
fila = correr("render-v8")
comprueba("el trabajo sale", fila.get("estado") == "hecho")
comprueba("y la máquina se destruye en vez de guardarse", not lee(manos.GUARDADAS, []) and not VAST.inst and VAST.borradas)
sin_fantasmas("sin vigía")

print("7. Cada destrucción se comprueba releyendo la máquina")
limpio()
VAST.pon(8101, f"{YO}-render-a")
VAST.tarda[8101] = 2
comprueba("vast.ai tarda dos lecturas en quitarla: destruida, y comprobado", manos.destruir(8101) is True and 8101 not in VAST.inst)
VAST.pon(8102, f"{YO}-render-b")
VAST.miente.add(8102)
comprueba("dice que sí y sigue ahí: no se da por destruida", manos.destruir(8102) is False and 8102 in VAST.inst)
VAST.pon(8103, f"{YO}-render-c")
VAST.dice_no.add(8103)
comprueba("dice que no con un 200: tampoco", manos.destruir(8103) is False and 8103 in VAST.inst)
comprueba("contesta mal porque ya no estaba: destruida", manos.destruir(8199) is True)
VAST.pon(8104, f"{YO}-render-d")
VAST.sin_lectura = True
comprueba("no contesta al releerla: no se da por destruida", manos.destruir(8104) is False)
VAST.sin_lectura = False

print("8. Un destruir que no se confirma, al acabar un trabajo")
limpio()
PREPARA["rc"] = 1
VAST.fallar_delete = {7001}         # la que se va a alquilar
fila = correr("render-v9")
comprueba("vast.ai no la destruyó: sigue cobrando", 7001 in VAST.inst)
comprueba("queda apuntada para el repaso, sin esperar la gracia", (sin_dueno().get("7001") or {}).get("ya") is True, sin_dueno())
comprueba("y el trabajo lo dice", any("SIN DESTRUIR" in d for d in DICHO[-3:]), DICHO[-3:])
sin_fantasmas("destruir que falla")
comprueba("el repaso lo intenta, falla y la sigue teniendo apuntada", manos.repaso() == 0 and "7001" in sin_dueno())
VAST.fallar_delete.clear()
comprueba("en cuanto vast.ai deja, destruida (sin esperar la gracia)", manos.repaso() == 1 and not VAST.inst and not sin_dueno())

print("9. Un alquiler cuya respuesta no llega (vast.ai la creó igual)")
limpio()
VAST.perder_respuesta = True
OFERTAS["n"] = 2
try:
    correr("render-v10")
    comprueba("sin ninguna oferta que conteste, el trabajo tenía que fallar", False)
except manos.Fallo as e:
    comprueba("el trabajo falla", "ninguna" in str(e), e)
comprueba("en vast.ai quedan dos alquiladas que aquí nadie conoce", sorted(VAST.inst) == [7001, 7002], sorted(VAST.inst))
sin_fantasmas("respuesta perdida")
comprueba("la primera vez el repaso solo las apunta (puede ser un alquiler en curso)", manos.repaso() == 0
          and set(sin_dueno()) == {"7001", "7002"})
atrasa_sin_dueno()
comprueba("pasada la gracia, destruidas", manos.repaso() == 2 and not VAST.inst)
comprueba("y al libro, a nombre de su trabajo y con su coste", fila_de(7001).get("trabajo") == "render-v10"
          and fila_de(7001).get("estado") == "sin dueño, destruida en el repaso" and float(fila_de(7001).get("coste") or 0) > 0,
          fila_de(7001))

print("10. El vigía de una guardada")
limpio()
guardada(5101, "render-x", hace_s=0)
manos.vigia(5101, lee(manos.GUARDADAS, [])[0]["libre"])
comprueba("nadie la tomó: destruida, comprobado, y al libro", 5101 not in VAST.inst and not lee(manos.GUARDADAS, [])
          and fila_de(5101).get("estado") == "guardada, sin otro trabajo")
limpio()
guardada(5102, "render-y", hace_s=0)
libre = lee(manos.GUARDADAS, [])[0]["libre"]
tomada = manos._toma("render-z")
manos.vigia(5102, libre)
comprueba("la tomó un trabajo: el vigía no la toca", 5102 in VAST.inst and tomada and lee(manos.EN_USO, [])[0]["iid"] == 5102)
limpio()
guardada(5103, "render-w", hace_s=0)
VAST.fallar_delete.add(5103)
manos.vigia(5103, lee(manos.GUARDADAS, [])[0]["libre"])
comprueba("vast.ai no la destruye: queda para el repaso", (sin_dueno().get("5103") or {}).get("ya") is True
          and "sin destruir" in str(fila_de(5103).get("estado")))

print("11. El repaso: lo que no tiene dueño, fuera; lo que tiene uno, y lo ajeno, nunca")
limpio()
VIVOS.update({990003})
guardada(6001, "render-a", hace_s=60)                       # en su tiempo
guardada(6002, "render-b", hace_s=600 + 121 + 5)            # pasó su tiempo: su vigía murió
VAST.pon(6003, f"{YO}-render-c")
en_uso(6003, os.getpid(), "render-c")                       # la tiene un trabajo vivo
VAST.pon(6004, f"{YO}-render-d")
en_uso(6004, 990002, "render-d")                            # la tenía un trabajo que ya no vive
VAST.pon(6005, f"{YO}-fotos-v1")
guardia_de("v1", "lista", 990003, 6005)                     # guardia viva…
en_uso(6005, 990004, "render-v1")                           # …cuyo render, que la usaba, murió
VAST.pon(6006, f"{YO}-fotos-v2")
guardia_de("v2", "lista", 990005, 6006)                     # guardia cuyo vigía murió
en_uso(6006, 990005, "fotos-v2")
guardia_de("v3", "no", 0)                                   # la que no encontró máquina (sin proceso ni máquina)
VAST.pon(6007, f"{YO}-render-e")                            # sin dueño
VAST.pon(6008, f"{OTRA}-render-x")                          # de otra instalación con la misma cuenta
VAST.pon(6009, "fabrica-manos-render-y")                    # de la fábrica de ARGOS
VAST.pon(6010, "baldur-oyente", 0.07)                       # el oído de Baldur
n = manos.repaso()
comprueba("destruye la guardada sin vigía, la del trabajo muerto y la guardia sin vigía", n == 3
          and {6002, 6004, 6006} <= set(VAST.borradas), (n, VAST.borradas))
comprueba("y deja la guardada en su tiempo, la del trabajo vivo y la de la guardia viva",
          all(i in VAST.inst for i in (6001, 6003, 6005)))
comprueba("la sin dueño, la primera vez, solo apuntada", 6007 in VAST.inst and set(sin_dueno()) == {"6007"}, sin_dueno())
comprueba("lo de otra instalación, ARGOS y Baldur, intacto", all(i in VAST.inst for i in (6008, 6009, 6010)))
comprueba("la guardia sin vigía, fuera de guardias/; la viva y la de «no», en su sitio",
          not manos._guardia_f("v2").exists() and manos._guardia_f("v1").exists() and manos._guardia_f("v3").exists())
comprueba("cada una al libro, con su porqué", fila_de(6002).get("estado") == "guardada, su vigía no la destruyó"
          and fila_de(6004).get("estado") == "cogida por un proceso que ya no vive" and float(fila_de(6004).get("coste") or 0) > 0
          and fila_de(6006).get("estado") == "guardia (su vigía había muerto)", [fila_de(i).get("estado") for i in (6002, 6004, 6006)])
atrasa_sin_dueno()
comprueba("pasada la gracia, la sin dueño también", manos.repaso() == 1 and 6007 not in VAST.inst
          and all(i in VAST.inst for i in (6001, 6003, 6005, 6008, 6009, 6010)))
VAST.pon(6011, f"{YO}-render-f")
manos.repaso()
en_uso(6011, os.getpid(), "render-f")                       # la apunta su trabajo antes de que pase la gracia
atrasa_sin_dueno()
comprueba("la que encuentra dueño a tiempo no se toca, y deja de estar apuntada", manos.repaso() == 0 and 6011 in VAST.inst
          and "6011" not in sin_dueno())

print("12. La lista de vast.ai va por páginas")
limpio()
VAST.pagina = 2
for i in range(5):
    VAST.pon(8000 + i, f"{YO}-render-p{i}")
comprueba("se leen las cinco, de dos en dos", len(manos._instancias()) == 5)
manos.repaso()
atrasa_sin_dueno()
comprueba("y el repaso destruye también las de la tercera página", manos.repaso() == 5 and not VAST.inst)

# las que arrancan a la vez preguntan todas juntas: vast.ai deja una petición por segundo
limpio()
for i in range(8):
    VAST.pon(8100 + i, f"{YO}-render-q{i}")
de_verdad, van, manos.CADA_MIRA_S = manos._instancias, [], 60.0
manos._instancias = lambda: (van.append(1), de_verdad())[1]
ven = [manos._arrancando(8100 + i).get("actual_status") for i in range(8)]
comprueba("ocho que arrancan se enteran con una sola pregunta", ven == ["running"] * 8 and len(van) == 1, (ven, len(van)))
VAST.pon(8200, f"{YO}-render-q8")
aun_no, manos.CADA_MIRA_S = manos._arrancando(8200), 0.0
comprueba("la recién alquilada sale a la siguiente", aun_no == {} and manos._arrancando(8200).get("actual_status") == "running" and len(van) == 2, (aun_no, len(van)))
manos._instancias, manos.CADA_MIRA_S = de_verdad, 3.0

print("13. `limpiar` (al acabar una sesión) y `limpiar --todas`")
limpio()
VIVOS.add(990010)
guardada(9001, "render-a", hace_s=30)                       # en su tiempo: al acabar no se deja nada caliente
VAST.pon(9002, f"{YO}-render-b")
en_uso(9002, os.getpid(), "render-b")                       # la usa un trabajo vivo de otro vídeo
VAST.pon(9003, f"{YO}-fotos-v")
guardia_de("v", "lista", 990010, 9003)                      # la guardia de otro vídeo vivo
VAST.pon(9004, f"{YO}-render-c")                            # sin dueño
VAST.pon(9005, f"{YO}-render-d", edad=30)                   # sin dueño y recién alquilada: puede ser el alquiler en curso de otro
VAST.pon(9006, "fabrica-shorts-render-viejo")               # de antes de las marcas de instalación
VAST.pon(9007, f"{OTRA}-render-e")
VAST.pon(9008, "fabrica-manos-render-f")
VAST.pon(9009, "baldur-oyente", 0.07)
n = manos.limpiar()
comprueba("destruye la guardada, la sin dueño y la de antes de las marcas", n == 3 and {9001, 9004, 9006} <= set(VAST.borradas),
          (n, VAST.borradas))
comprueba("deja lo de un trabajo vivo, la guardia viva y la recién alquilada", all(i in VAST.inst for i in (9002, 9003, 9005)))
comprueba("y lo ajeno", all(i in VAST.inst for i in (9007, 9008, 9009)))
comprueba("dice cuáles se quedan y por qué", any("9002" in d and "se queda" in d for d in DICHO)
          and any("9003" in d and "guardia" in d for d in DICHO))
n = manos.limpiar(todas=True)
comprueba("--todas: también lo de los vivos", n == 3 and not any(i in VAST.inst for i in (9002, 9003, 9005)), (n, sorted(VAST.inst)))
comprueba("--todas no toca lo ajeno", sorted(VAST.inst) == [9007, 9008, 9009])

print("14. La guardia de un vídeo")
ocio, prepara_guardia = manos.GUARDIA_OCIO_S, manos._prepara_guardia
manos.GUARDIA_OCIO_S = -1                                   # sin uso: que acabe a la primera vuelta
limpio()
manos._prepara_guardia = lambda d, hf: True
manos.guardia("video-g1")
comprueba("alquilada, preparada, y al quedarse sin uso destruida", VAST.creadas == [f"{YO}-fotos-video-g1"] and not VAST.inst
          and not manos._guardia_f("video-g1").exists() and str(fila_de(7001).get("estado")).startswith("guardia (sin uso)"))
sin_fantasmas("guardia normal")
for que, error in (("un kill a media preparación (SIGTERM: sys.exit)", SystemExit(0)),
                   ("un fallo de aquí a media preparación", ValueError("de mentira"))):
    limpio()

    def falla(d, hf, error=error):
        raise error
    manos._prepara_guardia = falla
    try:
        manos.guardia("video-g2")
    except (SystemExit, ValueError):
        pass
    comprueba(f"{que}: la máquina que se preparaba, destruida", VAST.creadas and not VAST.inst and VAST.borradas)
    sin_fantasmas(que)
manos.GUARDIA_OCIO_S, manos._prepara_guardia = ocio, prepara_guardia

print("15. Seis trabajos a la vez, con éxitos, fallos, guardadas que no contestan y el tope que se agota a media tanda")


def uno(k: int) -> None:
    try:
        correr(f"render-c{k % 4}")
    except manos.Fallo:
        pass


def treinta(semilla: int) -> list[str]:
    limpio()
    random.seed(semilla)
    SSH["azar"], PREPARA["azar"], OFERTAS["n"], tope = True, True, 6, manos.TOPE_DIA
    hilos = [threading.Thread(target=uno, args=(k,)) for k in range(30)]
    for i, h in enumerate(hilos):
        if i == 12:          # a media tanda, el tope se agota: lo del 23-11-2026, con trabajos y guardadas en marcha
            with open(manos.LIBRO, "a", encoding="utf-8") as fl:
                fl.write(json.dumps({"fecha": manos._ahora(), "trabajo": "x", "estado": "hecho", "coste": 3.6}) + "\n")
        if i == 24:          # y luego se sube (MANOS_TOPE_DIA): los últimos vuelven a trabajar y a guardar
            manos.TOPE_DIA = 100.0
        h.start()
        if i % 6 == 5:
            for x in hilos[i - 5:i + 1]:
                x.join()
    for h in hilos:
        h.join()
    manos.TOPE_DIA = tope
    return [str(f.get("estado")) for f in filas()]


# con hilos no sale dos veces igual, y una pasada de cada quince no llegaba a tener de todo (28-12-2026): se repite hasta que lo tenga,
# y ninguna, la que sea, puede perder una máquina
for semilla in range(7, 27):
    estados = treinta(semilla)
    if lee(manos.EN_USO, []) or set(VAST.inst) != {g["iid"] for g in lee(manos.GUARDADAS, [])}:
        break
    if VAST.inst and {"hecho", "falló"} <= set(estados) and all(any(x in e for e in estados) for x in ("guardada, sin usar: el tope", "de antes ya no contesta")):
        break
sin_fantasmas("seis a la vez")
comprueba("pasó lo del 23-11-2026: el tope dijo que no con guardadas ya tomadas",
          any(e.startswith("guardada, sin usar: el tope") for e in estados), sorted(set(estados)))
comprueba("y hubo de todo: hechos, fallos y guardadas que no contestaban",
          {"hecho", "falló"} <= set(estados) and any("de antes ya no contesta" in e for e in estados))
vivas, guardadas = set(VAST.inst), {g["iid"] for g in lee(manos.GUARDADAS, [])}
comprueba(f"cada máquina viva en vast.ai (quedan {len(vivas)}) está guardada, con su vigía", vivas and vivas == guardadas
          and guardadas <= set(POPEN["vigias"]), (sorted(vivas), sorted(guardadas)))
manos._escribe(manos.GUARDADAS, [{**g, "libre": g["libre"] - 1000} for g in lee(manos.GUARDADAS, [])])
comprueba("y si sus vigías murieran, el repaso las destruye todas", manos.repaso() == len(vivas) and not VAST.inst)

print("16. La cuadrilla: varias máquinas a la vez para un vídeo en «3D realista», y ninguna sin permiso")
TRABAJO = {"fotogramas": 100, "puntos_s": 20000.0, "fijo_s": 4.5, "sube_gb": 0.1, "baja_gb": 0.2}
manos._carpeta_video = lambda v: TMP / "videos" / v


def encargo(**k) -> None:
    (TMP / "videos" / "rea").mkdir(parents=True, exist_ok=True)
    (TMP / "videos" / "rea" / "encargo.json").write_text(json.dumps(k), encoding="utf-8")


def de_la_cuadrilla(cual: int = 0, a_la_vez: int = 2) -> dict | str:
    try:
        return manos.correr(TMP / "trabajo.tar", "true", TMP / "salida", "render-rea", 30,
                            tanda={"a_la_vez": a_la_vez, "cual": cual, "valora": manos.valora_blender(TRABAJO)})
    except manos.Fallo as e:
        return str(e)


for que, e, sale in (("sin permiso", {"pintar": "maquinas"}, False), ("con el permiso de uno que ahora se pinta aquí", {"pintar": "aqui", "permiso_vast": 5}, False),
                     ("con permiso para una, y son dos a la vez", {"pintar": "maquinas", "permiso_vast": 0.4}, False),
                     ("con permiso para las dos", {"pintar": "maquinas", "permiso_vast": 0.6}, True)):
    limpio()
    encargo(**e)
    r = de_la_cuadrilla()
    comprueba(f"{que}: {'se alquila' if sale else 'no se alquila ninguna, y lo dice'}",
              isinstance(r, dict) and len(VAST.creadas) == 1 if sale else isinstance(r, str) and "permiso" in r and not VAST.creadas, r)
comprueba("al acabar se destruye: no se guarda para otro trabajo", not VAST.inst and not lee(manos.GUARDADAS, []) and r["estado"] == "hecho", r)
comprueba("con el disco que pide Blender", VAST.discos == [manos.PERFIL_BLENDER["disco"]], VAST.discos)
comprueba("y su gasto, con el margen de las de la cuadrilla: su precio ya lleva el disco", manos.libro(1)[-1].get("margen") == manos.MARGEN_CUADRILLA, manos.libro(1)[-1])
q = manos._candidatas(None, "render-rea", {"a_la_vez": 1, "cual": 0, "valora": manos.valora_blender(TRABAJO), "ofertas": [{**OFERTA, "machine_id": 13}, {**OFERTA, "machine_id": 11}]})
van = [o["machine_id"] for o, _ in q]
comprueba("prueba primero las ofertas que ya traía elegidas, y no vuelve a ellas al buscar más", van == [13, 11] and OFERTAS["llamadas"] > 0, van)
limpio()
cara, barata = {**OFERTA, "machine_id": 13, "dph_total": 9.0}, {**OFERTA, "machine_id": 11}
r = manos.correr(TMP / "trabajo.tar", "true", TMP / "salida", "render-rea", 30, tanda={"a_la_vez": 2, "cual": 0, "valora": manos.valora_blender(TRABAJO), "ofertas": [cara, barata]})
comprueba("si una oferta se sale del permiso, no se alquila: se prueba la siguiente", r["estado"] == "hecho" and r["maquina"]["machine_id"] == 11 and len(VAST.creadas) == 1, r)
sin_fantasmas("cuadrilla")
limpio()
guardada(5100)
de_la_cuadrilla()
comprueba("ni toma la guardada: es para los otros estilos, con otra tarjeta", [g["iid"] for g in lee(manos.GUARDADAS, [])] == [5100] and 5100 in VAST.inst)
limpio()
OFERTAS["n"] = 6
PREPARA["rcs"] = [6, 0]
r = de_la_cuadrilla(cual=1)
comprueba("dos a la vez no van a por la misma, y la que no ve la tarjeta se cambia por otra", PREPARA["donde"] == [101, 103] and r["estado"] == "hecho", PREPARA["donde"])
comprueba("esa queda apuntada como mala, y las dos destruidas", "11" in (lee(manos.MALAS, {}) or {}) and len(VAST.creadas) == 2 and not VAST.inst)
limpio()
PREPARA["lanza"] = SystemExit(143)
try:
    de_la_cuadrilla()
except SystemExit:
    pass
comprueba("si la paran a mitad, destruida", VAST.creadas and not VAST.inst)
sin_fantasmas("cuadrilla parada")

comprueba("cada tarjeta se reconoce se llame como se llame", manos.puntos("RTX 4070S Ti") == manos.puntos("NVIDIA GeForce RTX 4070 Ti SUPER") == 7116
          and manos.puntos("RTX 4070 Ti") == 6369 and manos.puntos("GTX 1080") == 0 and manos.puntos("RTX 4090", "CUDA") < manos.puntos("RTX 4090"))
buena = {**OFERTA, "gpu_name": "RTX 4090", "gpu_ram": 24000, "dph_total": 0.40}
valora = manos.valora_blender({**TRABAJO, "puntos_s": 60000.0})
comprueba("gana la que sale más barata por el trabajo entero, no por hora: aquí, con una escena que pide mucha tarjeta", valora(buena) < valora({**buena, "gpu_name": "RTX 3090", "dph_total": 0.30}))
comprueba("una demasiado lenta no sirve", valora({**buena, "gpu_name": "RTX 3060"}) is None)
antes = manos.segundos_en(buena, TRABAJO)
for real in (antes * 2, antes * 2, antes * 9):
    manos.aprende_maquina(buena["cpu_name"], real, antes)
comprueba("lo que tardó de verdad una máquina corrige la próxima estimación, y una vez rara no la estropea", abs(manos.segundos_en(buena, TRABAJO) / antes - 2) < 0.05)
otra, suya = {**buena, "cpu_name": "Intel(R) Core(TM) i9-14900K"}, manos.segundos_en(buena, TRABAJO)
comprueba("y la de una clase de procesador que no ha salido aún, con lo que tardaron las demás", abs(manos.segundos_en(otra, TRABAJO) / manos.segundos_en(otra, TRABAJO, aprendido=False) - 2) < 0.05)
manos.aprende_maquina(otra["cpu_name"], antes, antes)
comprueba("hasta que sale: cada clase, lo suyo", manos.segundos_en(otra, TRABAJO) == manos.segundos_en(otra, TRABAJO, aprendido=False) and manos.segundos_en(buena, TRABAJO) == suya)
(manos.CASA / "procesadores.json").unlink()

# lo medido el 29-12-2026 con la misma escena (cuadrilla.py: PIDE y FIJO_S): la cuenta no se separa más de una cuarta parte; la de bajar, abrir y calentar Blender (sin lo que
# tardó apt, que ya no baja lo que tardaba), no más de la mitad
escena = {"fotogramas": 200, "puntos_s": 1800.0, "fijo_s": 0.95, "cpu": 3744}
medidas = {"rapida": ({"gpu_name": "RTX 4070S Ti", "gpu_ram": 16376, "cpu_name": "AMD Ryzen Threadripper PRO 5945WX 12-Cores", "cpu_ram": 128000, "cpu_cores_effective": 12, "dph_total": 0.273}, 1.50, 24),
           "servidor": ({"gpu_name": "RTX 4070", "gpu_ram": 12282, "cpu_name": "Xeon® E5-2698 v3 ", "cpu_ram": 64000, "cpu_cores_effective": 16, "dph_total": 0.10}, 4.34, 95)}
for que, (o, real, lista) in medidas.items():
    dice, pone = manos.segundos_en(o, escena), manos.prepara_en(o) - manos.ENCIENDE_S
    comprueba(f"la cuenta de la máquina {que} se parece a lo medido", abs(dice / real - 1) < 0.25 and abs(pone / lista - 1) < 0.5, (round(dice, 2), real, round(pone), lista))
v_ = manos.valora_blender(escena)
comprueba("y entre las dos gana la rápida, aunque cueste casi el triple por hora", v_(medidas["rapida"][0]) < v_(medidas["servidor"][0]))
comprueba("con la misma tarjeta y el mismo precio, el procesador de mesa antes que el de servidor", v_({**medidas["rapida"][0], "cpu_name": "AMD Ryzen 9 5950X"}) < v_({**medidas["rapida"][0], "cpu_name": "AMD EPYC 7K62 48-Core Processor"}))

# lo que vuelve de la máquina: es de un desconocido
png = lambda ancho, alto, entero=True: (b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR" + ancho.to_bytes(4, "big") + alto.to_bytes(4, "big") + b"\x08\x02\0\0\0" + b"x" * 50      # noqa: E731
                                        + (b"\0\0\0\0IEND\xaeB`\x82" if entero else b""))
suyo = {"calle/de.json": b'{"huella": "la-mia"}', "calle/f0001.png": png(90, 160), "calle/f0002.png": png(90, 160, False), "calle/f0003.png": png(80, 160),
        "calle/../../f0004.png": png(90, 160), "plaza/f0001.png": png(90, 160), "tienda/de.json": b'{"huella": "la-de-otro"}', "calle/guion.py": b"import os"}


def maquina_rara(args, input=None, **k):
    if "find" in args[-1]:
        return types.SimpleNamespace(returncode=0, stdout="\n".join(f"./{x}" for x in suyo).encode(), stderr=b"")
    b = io.BytesIO()
    with tarfile.open(fileobj=b, mode="w") as t:
        for n, datos in suyo.items():                 # manda de más: también lo que no se le ha pedido
            i = tarfile.TarInfo(n)
            i.size = len(datos)
            t.addfile(i, io.BytesIO(datos))
        i = tarfile.TarInfo("calle/f0005.png")
        i.type, i.linkname = tarfile.SYMTYPE, "/etc/passwd"
        t.addfile(i)
    return types.SimpleNamespace(returncode=0, stdout=b.getvalue(), stderr=b"")


manos.subprocess.run, casa = maquina_rara, TMP / "traido"
n, _ = manos._trae_pintados(["10.0.0.1", 22], {"calle": casa / "calle", "tienda": casa / "tienda"}, [90, 160], {"calle": "la-mia", "tienda": "la-mia"})
hay = sorted(str(f.relative_to(casa).as_posix()) for f in casa.rglob("*") if f.is_file())
comprueba("de la máquina solo se coge lo pedido, entero, de su tamaño y de este montaje", n == ["calle/f0001.png"] and hay == ["calle/de.json", "calle/f0001.png"], (n, hay))

# los fotogramas viajan en WebP sin pérdida, y aquí vuelven a ser el mismo PNG (este, de 90x160 y todo azul)
WEBP = bytes.fromhex("5249464624000000574542505650384c170000002f59c027000750b3ce94b9ff610012c2ffff4a44ff53bf00")
manda, ordenes = {}, []


def maquina_webp(args, input=None, **k):
    if args[0] == "ffmpeg":
        return subprocess.run(args, input=input, **k)
    if "find" in args[-1]:
        return types.SimpleNamespace(returncode=0, stdout=b"./calle/de.json\n./calle/f0001.png\n./calle/f0002.png\n", stderr=b"")
    ordenes.append(args[-1])
    van, b = manda["webp" if "envia" in args[-1] else "png"], io.BytesIO()
    if van is None:
        return types.SimpleNamespace(returncode=1, stdout=b"", stderr=b"de mentira: no puede")
    with tarfile.open(fileobj=b, mode="w") as t:
        for x in input.decode().split():
            nombre, datos = (x, b'{"huella": "la-mia"}') if x.endswith(".json") else van[x]
            i = tarfile.TarInfo(nombre)
            i.size = len(datos)
            t.addfile(i, io.BytesIO(datos))
    return types.SimpleNamespace(returncode=0, stdout=b.getvalue(), stderr=b"")


def trae_calle(donde: str) -> tuple[list, list, bool]:
    ordenes.clear()
    try:
        l = manos._trae_pintados(["10.0.0.1", 22], {"calle": TMP / donde / "calle"}, [90, 160], {"calle": "la-mia"})[0]
    except manos.Fallo:
        l = ["nada"]
    return l, ["envia" in x for x in ordenes], manos._en_webp


manos.subprocess.run = maquina_webp
los_dos = ["calle/f0001.png", "calle/f0002.png"]
en_png, en_webp = {x: (x, png(90, 160)) for x in los_dos}, {"calle/f0001.png": ("calle/f0001.webp", WEBP), "calle/f0002.png": ("calle/f0002.png", png(90, 160))}
manda.update(webp=en_webp, png=en_png)
r = trae_calle("webp")
llega = subprocess.run(["ffmpeg", "-v", "error", "-i", str(TMP / "webp" / "calle" / "f0001.png"), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
comprueba("lo que viaja en WebP llega siendo el mismo PNG, y el que no se pudo convertir, como estaba", r == (los_dos, [True], True) and llega == b"\x33\x66\xcc" * (90 * 160), (r, llega[:6], len(llega)))
comprueba("solo se abre un WebP sin pérdida, entero y de su tamaño", manos._de_webp(WEBP, [90, 160]) and not any(manos._de_webp(x, t) for x, t in ((WEBP, [80, 160]), (WEBP[:-14], [90, 160]),
          (WEBP.replace(b"VP8L", b"VP8 "), [90, 160]), (png(90, 160), [90, 160]), (b"", [90, 160]))))
manda.update(webp=None, png=None)
comprueba("si no contesta de ninguna de las dos maneras no es por el WebP: se dice, y se sigue intentando así", trae_calle("cortada") == (["nada"], [True, False], True))
manda.update(webp={**en_webp, "calle/f0002.png": ("calle/f0002.webp", b"RIFF" + b"x" * 60)}, png=en_png)
comprueba("si uno no se puede abrir, vienen como están", trae_calle("rota") == (los_dos, [True, False], False))
comprueba("y los siguientes también", trae_calle("luego") == (los_dos, [False], False))
manos._en_webp = True

# en el mismo viaje se le lleva su cola, que cambia mientras pinta, y dice lo que tiene a medias
dicho: list[tuple[str, bytes | None]] = []


def maquina_atenta(args, input=None, **k):
    dicho.append((args[-1], input))
    return types.SimpleNamespace(returncode=0, stdout=b"./calle/de.json\n./calle/va0001\n./calle/va0002\n./otra/va0003\n./calle/va../../x\n./calle/f0001.png\n", stderr=b"")


manos.subprocess.run = maquina_atenta
n = manos._trae_pintados(["10.0.0.1", 22], {"calle": casa / "calle"}, [90, 160], {"calle": "la-mia"}, "calle 2,3\n")
comprueba("a cada máquina se le lleva su cola antes de mirar qué ha pintado, en una sola orden, y entera o nada",
          len(dicho) == 1 and dicho[0][1] == b"calle 2,3\n" and re.match(r"cat > (\S+) && mv -f \1 /trabajo/cola\.txt; ", dicho[0][0]), dicho)
comprueba("y dice lo que tiene a medias: lo empezado que aún no ha pintado, y nada que no se le haya pedido", n == ([], ["calle/f0002.png"]), n)
manos.subprocess.run = run_falso

# lo pintado se trae mientras pinta, y al final, aunque el final sea que se acabó el tiempo
sube_de_verdad, manos.bajar = manos.subir, lambda destino, que: None
manos.subir = lambda destino, que, mas=False, minimo=0.0: subidas.append((que.name, mas, round(minimo, 3)))
subidas: list[tuple[str, bool, float]] = []
(TMP / "trabajo.tar").write_bytes(b"x" * 1000)
manos.CADA_TRAE_S, traido = 0.02, []


def trae(destino) -> None:
    traido.append(1)
    if len(traido) == 2:
        raise manos.Fallo("de mentira: esta vez no contesta")


def orden_larga(args, timeout=0, **k):
    _dormir(0.2)
    if timeout == 1:
        raise subprocess.TimeoutExpired(args, 1)
    return Hecho(0)


manos.subprocess.run = orden_larga
for que, max_s, sale in (("si acaba bien", 100, 0), ("si se acaba el tiempo", 1, "TimeoutExpired")):
    traido.clear()
    try:
        rc = prepara_de_verdad(["10.0.0.1", 22], TMP / "trabajo.tar", "true", TMP / "salida", max_s, OFERTA, {}, mientras=trae)
    except subprocess.TimeoutExpired as e:
        rc = type(e).__name__
    comprueba(f"lo pintado llega mientras se pinta y otra vez al acabar, {que}; que falle una vez no para nada", len(traido) >= 3 and rc == sale, (len(traido), rc))
manos.subprocess.run = run_falso

# lo que la máquina puede ir preparando sube antes, y a las dos subidas se les pide un mínimo: la octava parte de lo que daba al probarla, entre las que suben a la vez
subidas.clear()
(TMP / "previo.tar").write_bytes(b"x")
manos.subprocess = types.SimpleNamespace(**{**vars(manos.subprocess), "Popen": lambda *a, **k: types.SimpleNamespace(wait=lambda: 0, kill=lambda: None)})
prepara_de_verdad(["10.0.0.1", 22], TMP / "trabajo.tar", "true", TMP / "salida", 100, OFERTA, {"red_mb_s": 4.0}, previo=(TMP / "previo.tar", "bash receta.sh prepara"), a_la_vez=4)
comprueba("lo que prepara la máquina sube antes que los actos", subidas == [("previo.tar", False, 0.125), ("trabajo.tar", True, 0.125)], subidas)
# de verdad, con un programa que lee deprisa y otro que casi no lee
(TMP / "gordo.tar").write_bytes(os.urandom(3 << 20))
manos.time.monotonic, manos.LENTA_S, de_antes = time.monotonic, 1.0, (manos.subprocess, manos._ssh)
manos.subprocess = subprocess
for que, codigo, espera in (("la que lee deprisa la recibe entera", "import sys; sys.stdin.buffer.read()", ""),
                            ("la que se queda casi parada se deja a los pocos segundos, para probar otra", "import sys, time\nwhile sys.stdin.buffer.read(2000): time.sleep(0.2)", "Otra")):
    manos._ssh, t0, salio = lambda d, c=codigo: [sys.executable, "-c", c], time.monotonic(), ""
    try:
        sube_de_verdad(["10.0.0.1", 22], TMP / "gordo.tar", minimo=0.5)
    except manos.Otra as e:
        salio = "Otra"
        comprueba("y dice a cuánto iba", "KB/s" in str(e), str(e))
    comprueba(que, salio == espera and time.monotonic() - t0 < 12, (salio, round(time.monotonic() - t0, 1)))
manos.subprocess, manos._ssh = de_antes

print("17. El panel corre el repaso cada 5 minutos, también con vídeos en marcha")
sys.path.insert(0, str(RAIZ / "panel"))
import trabajos  # noqa: E402

llamadas: list[list[str]] = []
trabajos.corre = lambda args, timeout=120, **k: llamadas.append([str(a) for a in args]) or types.SimpleNamespace(
    returncode=0, stdout="", stderr="")
t = object.__new__(trabajos.Trabajos)
t.d, t.estados = {"un-video": {"estado": "corriendo", "pid": os.getpid()}}, None
t._barre_maquinas()
t._repaso.join(5)
comprueba("con un vídeo en marcha, corre `manos.py repaso`", len(llamadas) == 1 and llamadas[0][-1] == "repaso"
          and llamadas[0][-2].endswith("manos.py"), llamadas)
t._barre_maquinas()
comprueba("y no otra vez antes de 5 minutos", len(llamadas) == 1)
t._barrido = 0
os.environ["FABRICA_SIN_MAQUINAS"] = "1"
t._barre_maquinas()
os.environ.pop("FABRICA_SIN_MAQUINAS")
comprueba("en las pruebas (FABRICA_SIN_MAQUINAS=1), no", len(llamadas) == 1)
t._barrido, clave = 0, manos.clave
manos.clave = lambda *a, **k: None
t._barre_maquinas()
manos.clave = clave
comprueba("sin clave de vast.ai, no", len(llamadas) == 1)

print()
if fallos:
    print(f"✗ {len(fallos)} MAL:")
    for f in fallos:
        print("   -", f)
    sys.exit(1)
print("TODO BIEN")
