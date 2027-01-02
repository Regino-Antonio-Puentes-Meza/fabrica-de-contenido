"""Los perfiles de canal: uno por canal o cuenta, cada uno con su nicho, su idioma, su contenido, su formato, sus plataformas,
su modelo, su tope de gasto y su programación. Lo que se puede configurar, y cómo se comprueba, está en `esquema.py`.

Cada perfil es un fichero, `panel/datos/perfiles/<id>.json` (nunca uno solo con todos: borrar, archivar o duplicar no
reescribe los demás). El primero, «Principal», se crea solo con lo que hubiera en los ajustes de antes (idioma, modelo y
voz por defecto), así que quien ya usaba el panel no nota el cambio.

Un vídeo **copia** de su perfil lo que necesita al crearse (`args_de` → los argumentos de `fabrica.py nuevo`, y
`instantanea` → el fichero de `--perfil`): cambiar un perfil después no toca los vídeos ya encargados.

La programación (`Programador`): cada perfil con la suya encendida encarga sus vídeos los días y a la hora que diga, a la
hora del servidor. Un turno se hace una vez (queda apuntado en `programacion.json`) y solo dentro de las dos horas
siguientes a su hora: si el panel estaba apagado, ese turno se salta (no se acumulan atrasados al encenderlo).
"""
from __future__ import annotations

import copy
import re
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path

from nucleo import AJUSTES, DATOS, escribe_json, lee_json, slug

import esquema
import formatos
import personajes as elenco

CARPETA = DATOS / "perfiles"
PROGRAMA = DATOS / "programacion.json"
VENTANA = 2 * 3600                 # cuánto después de su hora se hace todavía un turno
ID_PRINCIPAL = "principal"
ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,47}$")


class ErrorPerfil(ValueError):
    def __init__(self, mensaje: str, errores: dict | None = None):
        super().__init__(mensaje)
        self.errores = errores or {}


class Perfiles:
    def __init__(self, carpeta: Path = CARPETA):
        self.carpeta = Path(carpeta)
        self._cerrojo = threading.Lock()
        self.carpeta.mkdir(parents=True, exist_ok=True)
        if not any(self.carpeta.glob("*.json")):
            self._migra()

    # -- leer
    def _ruta(self, pid: str) -> Path:
        if not isinstance(pid, str) or not ID.match(pid):
            raise ErrorPerfil("Ese perfil no existe")
        return self.carpeta / f"{pid}.json"

    def lee(self, pid: str) -> dict:
        d = lee_json(self._ruta(pid))
        if not isinstance(d, dict):
            raise ErrorPerfil("Ese perfil no existe")
        limpio, _ = esquema.valida(d)                 # un perfil viejo recibe los campos nuevos con su valor por defecto
        aviso = formatos.estilo_de(esquema.toma(d, "contenido.estilo"))[1]      # pedía un estilo que ya no se hace: hasta que se guarde, se dice
        return {**limpio, "id": pid, "archivado": bool(d.get("archivado")), "creado": d.get("creado"), "cambiado": d.get("cambiado"),
                **({"aviso_estilo": aviso} if aviso else {})}

    def lista(self, con_archivados: bool = False) -> list[dict]:
        salida = []
        for f in sorted(self.carpeta.glob("*.json")):
            try:
                p = self.lee(f.stem)
            except ErrorPerfil:
                continue
            if con_archivados or not p["archivado"]:
                salida.append(p)
        return sorted(salida, key=lambda p: (p["id"] != ID_PRINCIPAL, p["archivado"], (p.get("creado") or 0)))

    def por_defecto(self) -> dict:
        activos = self.lista()
        return next((p for p in activos if p["id"] == ID_PRINCIPAL), activos[0] if activos else self._migra())

    # -- escribir
    def _escribe(self, pid: str, datos: dict) -> None:
        escribe_json(self._ruta(pid), datos)

    def guarda(self, pid: str | None, datos: dict) -> dict:
        """Crea (pid None) o cambia un perfil. ErrorPerfil con {ruta: qué está mal} si algo no vale: entonces no se guarda nada."""
        limpio, errores = esquema.valida(datos if isinstance(datos, dict) else {})
        if errores:
            raise ErrorPerfil("Hay cosas que revisar", errores)
        with self._cerrojo:
            ahora = time.time()
            if pid is None:
                pid = self._id_nuevo(limpio["nombre"])
                antes = {"creado": ahora}
            else:
                antes = lee_json(self._ruta(pid))
                if not isinstance(antes, dict):
                    raise ErrorPerfil("Ese perfil no existe")
            self._escribe(pid, {**limpio, "archivado": bool(antes.get("archivado")), "creado": antes.get("creado") or ahora,
                                "cambiado": ahora})
        return self.lee(pid)

    def _id_nuevo(self, nombre: str) -> str:
        base = slug(nombre, 4) or "perfil"
        pid, n = base, 2
        while self._ruta(pid).exists():
            pid, n = f"{base}-{n}", n + 1
        return pid

    def duplica(self, pid: str) -> dict:
        p = self.lee(pid)
        copia = {k: v for k, v in p.items() if k not in ("id", "archivado", "creado", "cambiado")}
        copia["nombre"] = (p["nombre"] + " (copia)")[:60]
        copia["programacion"] = {**copia["programacion"], "activa": False}      # dos perfiles no encargan lo mismo sin querer
        return self.guarda(None, copia)

    def elimina(self, pid: str) -> None:
        """Borra un perfil. El principal no (es el que se usa si no eliges otro). Los vídeos que ya hizo no se tocan: cada uno
        lleva su propia copia de lo que el perfil decía cuando se encargó (`--perfil`)."""
        with self._cerrojo:
            if pid == ID_PRINCIPAL:
                raise ErrorPerfil("El perfil principal no se elimina (es el que se usa si no eliges otro)")
            ruta = self._ruta(pid)
            if not isinstance(lee_json(ruta), dict):
                raise ErrorPerfil("Ese perfil no existe")
            ruta.unlink()

    def archiva(self, pid: str, si: bool = True) -> dict:
        with self._cerrojo:
            d = lee_json(self._ruta(pid))
            if not isinstance(d, dict):
                raise ErrorPerfil("Ese perfil no existe")
            if si and pid == ID_PRINCIPAL:
                raise ErrorPerfil("El perfil principal no se archiva (es el que se usa si no eliges otro)")
            d["archivado"] = bool(si)
            if si:
                d.setdefault("programacion", {})["activa"] = False
            d["cambiado"] = time.time()
            self._escribe(pid, d)
        return self.lee(pid)

    def _migra(self) -> dict:
        """El perfil «Principal», con lo que hubiera en los ajustes de antes (idioma, modelo, voz)."""
        d = esquema.defectos()
        prod = AJUSTES.get("produccion") or {}
        idioma = prod.get("idioma") or d["canal"]["idioma"]
        d["nombre"] = "Principal"
        d["canal"]["idioma"] = idioma
        d["canal"]["voz"] = ((prod.get("voces") or {}).get(idioma) or "") if isinstance(prod.get("voces"), dict) else ""
        d["costes"]["modelo"] = prod.get("modelo") or d["costes"]["modelo"]
        d["costes"]["esfuerzo"] = prod.get("esfuerzo") or d["costes"].get("esfuerzo") or "high"
        limpio, errores = esquema.valida(d)
        if errores:                                    # unos ajustes viejos raros: los defectos de la casa
            limpio, _ = esquema.valida(esquema.defectos())
            limpio["nombre"] = "Principal"
        ahora = time.time()
        self._escribe(ID_PRINCIPAL, {**limpio, "archivado": False, "creado": ahora, "cambiado": ahora})
        return self.lee(ID_PRINCIPAL)


# ------------------------------------------------------------------------------------------------ del perfil al encargo

def args_de(perfil: dict, idea: dict | None = None) -> list[str]:
    """Los argumentos de `fabrica.py nuevo` que salen del perfil, con lo que el compositor cambie para este vídeo (idioma,
    voz, modelo, nicho). No incluye ni la idea ni la fuente, ni --perfil (lo pone quien llama, con `instantanea`)."""
    idea = idea or {}
    p = perfil
    idioma = idea.get("idioma") or p["canal"]["idioma"]
    mismo = idioma == p["canal"]["idioma"]
    if "voz" in idea:                       # lo que se eligió en el Estudio para este vídeo
        voz = (idea.get("voz") or "").strip()
        modo = idea.get("modo_voces") or ("dialogo" if "," in voz else "narrador")
        personajes = idea.get("personajes") or []
    else:                                   # lo del perfil (sus voces son de su idioma: con otro, la de la casa)
        voz = p["canal"]["voz"] if mismo else ""
        modo = p["canal"].get("modo_voces") or "narrador" if mismo else "narrador"
        personajes = p["canal"].get("personajes") or [] if mismo else []
    args = ["--idioma", idioma, "--modelo", idea.get("modelo") or p["costes"]["modelo"],
            "--esfuerzo", idea.get("esfuerzo") or p["costes"].get("esfuerzo") or "high"]
    nicho = (idea.get("nicho") or "").strip() or p["canal"]["nicho"]
    if nicho:
        args += ["--nicho", nicho[:200]]
    if voz:
        args += ["--voz", voz]
    if modo != "narrador":
        args += ["--modo-voces", modo]
        if any(str(x).strip() for x in personajes):
            args += ["--personajes", ",".join(str(x).strip() for x in personajes)]
    estilo = idea.get("estilo") or p["contenido"].get("estilo") or "2d"
    args += ["--estilo", estilo]
    # los personajes principales: los elegidos para este vídeo (aunque sea ninguno), o los del perfil que sigan en la galería y existan en ese estilo
    fijos = idea["principales"] if "principales" in idea else elenco.vivos(p["contenido"].get("principales"), estilo)
    if fijos:
        args += ["--principales", ",".join(fijos)]
    if idea.get("escenarios") and estilo == "3d":          # los guardados, elegidos en el Estudio: solo existen en 3D
        args += ["--escenarios", ",".join(idea["escenarios"])]
    f = p["formato"]
    activas = p["plataformas"]["activas"]
    args += ["--plataformas", ",".join(activas) if activas else "ninguna", "--formato", f["clave"],
             "--duracion", f"{f['duracion']:g}"]
    if f["duracion_max"] or activas:
        args += ["--duracion-max", f"{(f['duracion_max'] or 59.5):g}"]
    if f["clave"] == "libre":
        args += ["--ancho", str(int(f["ancho"])), "--alto", str(int(f["alto"]))]
    c, t = p["contenido"], p["tono"]
    args += ["--contenido", c["tipo"], "--tono", t["clave"]]
    if c["descripcion"]:
        args += ["--descripcion", c["descripcion"]]
    if t["nota"]:
        args += ["--tono-nota", t["nota"]]
    if p["costes"]["tope_vast"]:
        args += ["--tope-vast", f"{p['costes']['tope_vast']:g}"]
    if p["costes"].get("pintar") == "maquinas":
        args += ["--pintar", "maquinas"]
    return args


def instantanea(perfil: dict) -> dict:
    """Lo que va en el fichero de `--perfil`: quién es y lo fijo de cada plataforma marcada."""
    ops = perfil["plataformas"]["opciones"]
    return {"id": perfil["id"], "nombre": perfil["nombre"],
            "publicar": {k: copy.deepcopy(ops[k]) for k in perfil["plataformas"]["activas"]
                         if ops.get(k, {}).get("hashtags") or ops.get(k, {}).get("firma")}}


# ------------------------------------------------------------------------------------------------ la programación

DIAS_SEMANA = list(esquema.DIAS)        # lun … dom, en el orden de datetime.weekday()


def turnos(perfil: dict, desde: datetime, hasta: datetime) -> list[datetime]:
    """Las horas de los turnos de un perfil entre dos momentos (hora del servidor)."""
    pr = perfil["programacion"]
    if not pr["activa"] or not pr["dias"]:
        return []
    h, m = (int(x) for x in pr["hora"].split(":"))
    salida, dia = [], desde.replace(hour=0, minute=0, second=0, microsecond=0)
    while dia <= hasta:
        t = dia.replace(hour=h, minute=m)
        if DIAS_SEMANA[t.weekday()] in pr["dias"] and desde <= t <= hasta:
            salida.append(t)
        dia += timedelta(days=1)
    return salida


def proximos(perfil: dict, n: int = 5, ahora: datetime | None = None) -> list[str]:
    ahora = ahora or datetime.now()
    return [t.strftime("%Y-%m-%d %H:%M") for t in turnos(perfil, ahora, ahora + timedelta(days=7 * n + 1))[:n]]


class Programador:
    """Lo que encarga cada perfil con su programación encendida. `paso()` lo llama el bucle de trabajos cada pocos segundos."""

    def __init__(self, perfiles: Perfiles, encarga, ruta: Path = PROGRAMA):
        self.perfiles, self.encarga, self.ruta = perfiles, encarga, Path(ruta)
        self._cerrojo = threading.Lock()
        self.d = lee_json(self.ruta, {}) or {}

    def _guarda(self) -> None:
        escribe_json(self.ruta, self.d)

    def estado(self, pid: str) -> dict:
        return self.d.get(pid) or {"hechos": {}, "rueda": 0}

    def _nicho(self, perfil: dict) -> str:
        """El nicho de este turno: las categorías del perfil, por turnos (la rueda se apunta), o su nicho si no hay."""
        import ideas
        cats = perfil["canal"]["categorias"]
        if not cats:
            return perfil["canal"]["nicho"]
        e = self.d.setdefault(perfil["id"], {"hechos": {}, "rueda": 0})
        k = cats[e.get("rueda", 0) % len(cats)]
        e["rueda"] = e.get("rueda", 0) + 1
        n = ideas.NICHOS.get(k)
        nombre = n[0] if n else k
        return f"{nombre}: {n[2]}" if n else nombre

    def paso(self, ahora: datetime | None = None) -> list[str]:
        """Encarga los turnos que tocan. Devuelve los vídeos encargados."""
        ahora = ahora or datetime.now()
        hechos = []
        with self._cerrojo:
            for p in self.perfiles.lista():
                for t in turnos(p, ahora - timedelta(seconds=VENTANA), ahora):
                    clave = t.strftime("%Y-%m-%d %H:%M")
                    e = self.d.setdefault(p["id"], {"hechos": {}, "rueda": 0})
                    if clave in e["hechos"]:
                        continue
                    # se apunta antes de encargar: si el encargo falla o el panel se cae a medias, no se repite en bucle
                    e["hechos"][clave] = {"cuando": time.time(), "videos": [], "error": ""}
                    self._guarda()
                    for _ in range(int(p["programacion"]["por_dia"])):
                        try:
                            nombres = self.encarga([{"perfil": p["id"], "texto": "", "nicho": self._nicho(p),
                                                     "modo": p["programacion"]["modo"], "programado": clave}])
                            e["hechos"][clave]["videos"] += nombres
                            hechos += nombres
                        except Exception as x:          # se apunta y se sigue con el siguiente perfil
                            e["hechos"][clave]["error"] = str(x)[:300]
                    # solo se guardan los turnos de los últimos 60 días
                    viejo = (ahora - timedelta(days=60)).strftime("%Y-%m-%d")
                    e["hechos"] = {k: v for k, v in e["hechos"].items() if k >= viejo}
                    self._guarda()
        return hechos
