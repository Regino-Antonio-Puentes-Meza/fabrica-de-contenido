"""Los trabajos: crear vídeos, lanzarlos, ponerlos en cola, pararlos, reanudarlos y volver a grabar la voz.

Cada producción es `fabrica.py lanzar` (el orquestador suelto, que sobrevive aunque se reinicie el panel). El panel apunta
su proceso en `datos/trabajos.json` y un bucle cada pocos segundos: lanza lo que hay en cola si cabe, se entera de los que
acaban y, si así está en Ajustes, reanuda solo los que se pararon por falta de cupo cuando el cupo se reinicia.

Cuántos a la vez no se configura (`a_la_vez`): uno por núcleo de la máquina (una KVM 2 de Hostinger, 2; una KVM 4, 4; una KVM 8,
8; hasta 8 como mucho), siempre que quepan en su memoria, y nunca más de lo que cabe en lo que queda del cupo del modelo
hasta el tope, con margen.
"""
from __future__ import annotations

import json
import os
import re
import secrets
import shutil
import subprocess
import threading
import time
from pathlib import Path

from nucleo import (modelo_en_plan, AJUSTES, DATOS, ESFUERZOS, HERRAMIENTAS, MODELOS, PYTHON, RAIZ, VIDEOS, WINDOWS, corre, escribe_json, lee_json, lineas_json,
                    mata_arbol, slug, vivo)
import entrega  # noqa: E402   (de herramientas/, que nucleo pone en la ruta)
import escenarios_guardados as escenarios  # noqa: E402
import formatos  # noqa: E402
import personajes  # noqa: E402
import voces  # noqa: E402
from voz import turnos_de  # noqa: E402

# hasta qué puerta de la skill llega cada encargo: solo el guion escrito, con su voz, o el vídeo entero. Con otro modo, no se lanza nada
HASTA = {"texto": 2, "guion": 3, "todo": 8}


def limpia_ideas(ideas: list) -> list[dict]:
    """Lo que llega del Estudio, con solo lo que puede elegir quien encarga (lo demás, como `programado`, lo pone el panel).
    27-12-2026: aquí solo pasaban los textos de siete campos, y el razonamiento, quién habla, los nombres y el estilo que se
    elegían en el Estudio se perdían por el camino (el vídeo salía con lo del perfil)."""
    textos = ("texto", "perfil", "idioma", "modelo", "esfuerzo", "voz", "nicho", "modo", "modo_voces", "estilo")
    salida = []
    for i in ideas:
        if not isinstance(i, dict):
            continue
        x = {k: v for k, v in i.items() if k in textos and isinstance(v, str)}
        p = i.get("personajes")
        if isinstance(p, list) and len(p) <= formatos.MAX_PERSONAJES and all(isinstance(n, str) and len(n) <= 24 for n in p):
            x["personajes"] = [n.strip() for n in p]
        q = i.get("principales")                   # personajes de la galería, o nuevos sin decidir, por su id
        if isinstance(q, list):
            x["principales"] = list(dict.fromkeys(n for n in q if isinstance(n, str) and re.fullmatch(r"[a-z0-9_]{1,80}", n)))[:personajes.MAX_POR_VIDEO]
        s = i.get("escenarios")                    # los guardados donde pasa, por su id
        if isinstance(s, list):
            x["escenarios"] = list(dict.fromkeys(n for n in s if isinstance(n, str) and re.fullmatch(r"[a-z0-9_]{1,60}", n)))[:escenarios.MAX_POR_VIDEO]
        g = i.get("guardar")                       # los nuevos marcados «¿Guardar como personaje principal?»: {id: nombre}
        if isinstance(g, dict):
            x["guardar"] = {str(k): " ".join(str(v or "").split())[:60] for k, v in list(g.items())[:personajes.MAX_POR_VIDEO]}
        salida.append(x)
    return salida


REDES = re.compile(r"(youtube\.com|youtu\.be|tiktok\.com|instagram\.com|facebook\.com|fb\.watch)", re.I)
URL = re.compile(r"https?://\S+")


class ErrorTrabajo(RuntimeError):
    """Algo que la pantalla puede enseñar tal cual."""


GB_POR_VIDEO = 1.3          # el CLI de Claude con sus subagentes y el Chrome de las fotos, en su pico
GB_RESERVA = 1.5            # el sistema y el panel
MARGEN = 1.25               # cada vídeo, como si gastara un 25 % más de cupo de lo normal


def memoria_gb() -> float:
    try:
        if WINDOWS:
            import ctypes

            class Estado(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong), ("ullTotalPhys", ctypes.c_ulonglong),
                            ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong),
                            ("ullAvailPageFile", ctypes.c_ulonglong), ("ullTotalVirtual", ctypes.c_ulonglong),
                            ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            e = Estado()
            e.dwLength = ctypes.sizeof(Estado)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(e))
            return e.ullTotalPhys / 1024 ** 3
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1024 ** 3
    except Exception:
        return 8.0


def nucleos() -> int:
    """Los núcleos que este proceso puede usar de verdad (en un contenedor pueden ser menos que los del anfitrión)."""
    try:
        return max(1, len(os.sched_getaffinity(0)))
    except (AttributeError, OSError):
        return max(1, os.cpu_count() or 2)


def maquina() -> dict:
    """Cuántos vídeos caben a la vez en esta máquina, y por qué: {n, nucleos, gb, por}.

    Uno por núcleo: así lo entiende cualquiera (una KVM 2 de Hostinger, 2; una KVM 4, 4; una KVM 8, 8) y se ajusta solo
    a cualquier otro servidor. Aunque las fotos vayan a la GPU alquilada, el servidor sigue mezclando la voz, comprobando
    y subiendo cada escena a la máquina de render, y con más vídeos que núcleos se pisan y todos tardan más. Además:
      · que quepan en la memoria (1,3 GB cada uno en su pico, y 1,5 GB para el sistema y el panel);
      · si las fotos se pintan aquí con el procesador (sin tarjeta y sin GPU alquilada), uno por cada dos núcleos;
      · 8 como mucho: más allá frenan el tope de 5 horas de Claude y la subida de escenas, no el servidor."""
    gb, cores = memoria_gb(), nucleos()
    por_memoria = int((gb - GB_RESERVA) // GB_POR_VIDEO)
    n, por = cores, "nucleos"
    try:
        import videos
        if videos._SIN_TARJETA and videos._ritmo_fotos() >= videos.RITMO_SIN_TARJETA:
            n, por = max(1, cores // 2), "fotos"
    except Exception:
        pass
    if por_memoria < n:
        n, por = por_memoria, "memoria"
    if n > 8:
        n, por = 8, "tope"
    return {"n": max(1, n), "nucleos": cores, "gb": round(gb), "por": por}


def capacidad_maquina() -> int:
    return maquina()["n"]


class Trabajos:
    def __init__(self, cuentas, costes):
        self.cuentas = cuentas
        self.costes = costes
        self.estados = None                       # videos.Estados (inyectado)
        self.perfiles = None                      # perfiles.Perfiles (inyectado: sin él, como antes de los perfiles)
        self.programador = None                   # perfiles.Programador (inyectado)
        self.ruta = DATOS / "trabajos.json"
        self.d: dict = lee_json(self.ruta, {}) or {}
        self._cerrojo = threading.RLock()
        self.avisos: list[dict] = []              # lo que pasa solo (lanzado, terminado, sin cupo): la pantalla lo enseña
        self._tipico: tuple[float, dict] = (0.0, {})

    # -- registro --
    def _guarda(self) -> None:
        escribe_json(self.ruta, self.d)

    def de(self, n: str) -> dict:
        t = dict(self.d.get(n) or {})
        if t.get("pid"):
            t["pid_vivo"] = vivo(t["pid"])
        return t

    def _pon(self, n: str, **campos) -> None:
        with self._cerrojo:
            t = self.d.setdefault(n, {"origen": "panel"})
            t.update(campos)
            self._guarda()

    def _aviso(self, n: str, texto: str, tono: str = "info", movil: bool = False) -> None:
        self.avisos.append({"ts": time.time(), "video": n, "texto": texto, "tono": tono})
        self.avisos = self.avisos[-40:]
        if movil:                                   # lo que merece sacar el móvil del bolsillo: ha acabado, te espera o ha fallado
            try:
                import empuje
                titulo = ""
                if self.estados:
                    titulo = (self.estados.resumen(VIDEOS / n) or {}).get("titulo") or ""
                empuje.avisa(titulo, texto, n, tono)
            except Exception:
                pass

    # -- crear --
    def crea(self, ideas: list[dict]) -> list[str]:
        """Una idea: {texto (la idea o un enlace), perfil, idioma, modelo, voz, nicho, modo, principales}. Lo que no traiga lo pone su perfil
        (perfiles.py; sin perfil, el principal). Una idea sin texto vale si hay nicho (en la idea o en el perfil): el agente
        busca la historia dentro de él (así encarga la programación)."""
        import perfiles as _perfiles
        nombres = []
        try:
            ideas, sueltos = personajes.prepara(ideas)
        except ValueError as e:
            raise ErrorTrabajo(str(e)) from None
        for idea in ideas:
            texto = (idea.get("texto") or "").strip()
            perfil = None
            if self.perfiles is not None:
                try:
                    perfil = self.perfiles.lee(idea["perfil"]) if idea.get("perfil") else self.perfiles.por_defecto()
                except _perfiles.ErrorPerfil as e:
                    raise ErrorTrabajo(str(e))
            nicho = (idea.get("nicho") or "").strip() or (perfil["canal"]["nicho"] if perfil else "")
            if not texto and not nicho:
                continue
            idioma = idea.get("idioma") or (perfil["canal"]["idioma"] if perfil else AJUSTES.get("produccion", "idioma"))
            modelo = idea.get("modelo") or (perfil["costes"]["modelo"] if perfil else AJUSTES.get("produccion", "modelo"))
            if modelo not in MODELOS:
                raise ErrorTrabajo("Ese modelo no está disponible")
            esfuerzo = idea.get("esfuerzo") or (perfil["costes"].get("esfuerzo") if perfil else AJUSTES.get("produccion", "esfuerzo")) or "high"
            if esfuerzo not in ESFUERZOS:
                raise ErrorTrabajo("Ese nivel de esfuerzo no existe (bajo, medio o alto)")
            if (motivo := modelo_en_plan(modelo, self._plan_claude())):
                raise ErrorTrabajo(motivo)
            if not isinstance(idea.get("personajes") or [], list) or not all(isinstance(x, str) for x in idea.get("personajes") or []):
                raise ErrorTrabajo("Los nombres de los personajes tienen que ser una lista de textos")
            if "personajes" in idea and not idea.get("modo_voces"):
                idea = {**idea, "modo_voces": "dialogo" if "," in str(idea.get("voz") or "") else "narrador"}
            if "voz" in idea and idea.get("modo_voces"):
                pedidas = [x for x in str(idea.get("voz") or "").split(",") if x.strip()]
                if (fallo := formatos.valida_reparto(idea["modo_voces"], pedidas, idea.get("personajes") or [])):
                    raise ErrorTrabajo(fallo)
            estilo, aviso = formatos.estilo_de(idea.get("estilo") or (perfil["contenido"].get("estilo") if perfil else "2d") or "2d")
            if perfil and not idea.get("estilo"):         # el del perfil, que ya viene cambiado: lo que hubiera que decir, también
                aviso = perfil.get("aviso_estilo") or ""
            if not (este := formatos.estilos().get(estilo) or {}).get("disponible"):
                raise ErrorTrabajo(f"{este['nombre']}: {este['falta'][0].lower() + este['falta'][1:]}. Elige otro estilo" if este.get("falta")
                                   else f"El estilo {este.get('nombre', estilo)} llega más adelante: de momento, elige otro")
            url = URL.search(texto)
            fuente = url.group(0).rstrip(".,);") if url else ""
            if fuente and REDES.search(fuente):
                raise ErrorTrabajo("Los vídeos de YouTube, TikTok, Instagram o Facebook no se pueden usar como fuente: los servidores no "
                                   "pueden descargarlos. Pega un artículo, la transcripción o la idea con tus palabras.")
            idea_txt = URL.sub("", texto).strip() if fuente else texto
            base = slug(idea_txt or fuente.split("//", 1)[-1] or nicho)
            nombre = f"{base}-{secrets.token_hex(2)}"
            fichero_perfil = None
            if perfil:
                args = [PYTHON, RAIZ / "fabrica.py", "nuevo", nombre,
                        *_perfiles.args_de(perfil, {**idea, "idioma": idioma, "modelo": modelo, "esfuerzo": esfuerzo, "nicho": nicho, "estilo": estilo})]
                fichero_perfil = DATOS / f"perfil-{nombre}.json"
                escribe_json(fichero_perfil, _perfiles.instantanea(perfil))
                args += ["--perfil", fichero_perfil]
            else:                                      # sin perfiles (un panel de antes, una prueba): como siempre
                args = [PYTHON, RAIZ / "fabrica.py", "nuevo", nombre, "--idioma", idioma, "--modelo", modelo, "--esfuerzo", esfuerzo]
                if nicho:
                    args += ["--nicho", nicho[:200]]
                if (idea.get("voz") or "").strip():
                    args += ["--voz", idea["voz"].strip()]
                if idea.get("modo_voces") and idea["modo_voces"] != "narrador":
                    args += ["--modo-voces", idea["modo_voces"]]
                    if any(str(x).strip() for x in idea.get("personajes") or []):
                        args += ["--personajes", ",".join(str(x).strip() for x in idea["personajes"])]
                if idea.get("principales"):
                    args += ["--principales", ",".join(idea["principales"])]
                if idea.get("escenarios") and estilo == escenarios.ESTILO:
                    args += ["--estilo", estilo, "--escenarios", ",".join(idea["escenarios"])]
            if idea_txt:
                args += ["--idea", idea_txt[:1500]]
            if fuente:
                args += ["--fuente", fuente]
            try:
                r = corre(args, timeout=180)
            finally:
                if fichero_perfil:
                    fichero_perfil.unlink(missing_ok=True)
            if r.returncode != 0 or not (VIDEOS / nombre / "encargo.json").is_file():
                raise ErrorTrabajo("No se pudo crear el vídeo: " + (r.stderr or r.stdout)[-300:])
            modo = idea.get("modo") or "guion"
            self._pon(nombre, estado="nuevo", creado=time.time(), modo=modo,
                      perfil=perfil["id"] if perfil else None, programado=idea.get("programado"))
            for x in (aviso, personajes.sin_salir(idea_txt, estilo)):
                if x:
                    self._aviso(nombre, x, "warn")
            if modo in HASTA:
                self.encola(nombre, HASTA[modo])
            nombres.append(nombre)
        if nombres:
            personajes.descarta(sueltos)
        return nombres

    # -- la cola --
    def encola(self, n: str, hasta: int, retomar: str | None = None) -> None:
        self._pon(n, estado="en_cola", hasta=hasta, encolado=time.time(), retomar=retomar, motivo=None, pid=None)

    def _corriendo(self) -> int:
        n = sum(1 for k, t in self.d.items() if t.get("estado") == "corriendo" and vivo(t.get("pid")))
        if self.estados:                                   # los lanzados desde fuera también ocupan sitio y cupo
            try:
                n += sum(1 for v in self.estados.lista() if v.get("estado") in ("trabajando", "atascado") and
                         not (self.d.get(v["nombre"]) or {}).get("pid"))
            except Exception:
                pass
        return n

    def _cupo_lleno(self, modelo: str) -> tuple[bool, str, float | None]:
        """¿Hay un límite de Claude que no deja empezar ahora un vídeo de ese modelo? (lleno, por qué, cuándo vuelve).
        Cualquiera: la ventana de 5 horas o la semanal llenas (paran a todos los modelos), el cupo de ese modelo por encima
        del tope del dueño, o un vídeo en marcha que ya está esperando por un límite que también es suyo."""
        cupo = (MODELOS.get(modelo) or {}).get("cupo", "semanal")
        tope = float(AJUSTES.get("produccion", "tope_cupo", 92) or 92)
        ahora = time.time()
        for x in (self.costes.uso or {}).get("limites") or []:
            pct, cuando = float(x.get("pct") or 0), x.get("reinicio")
            if cuando and cuando < ahora:
                continue                                 # una lectura de antes de que esa ventana se reiniciara
            if x.get("tipo") in ("session", "weekly_all") and pct >= 100:
                return True, ("Tope de 5 horas de Claude" if x.get("tipo") == "session" else "Cupo semanal de Claude") + " al 100 %.", cuando
            es = (x.get("tipo") == "weekly_scoped" and (x.get("modelo") or "").lower() == cupo) or \
                 (cupo == "semanal" and x.get("tipo") == "weekly_all")
            if es and pct >= tope:
                return True, (f"Cupo {'de ' + cupo.capitalize() if cupo != 'semanal' else 'semanal'} al "
                              f"{pct:.0f} % (tope {tope:.0f} %)."), cuando
        for n, t in self.d.items():
            if t.get("estado") == "corriendo" and vivo(t.get("pid")):
                e = lee_json(VIDEOS / n / "espera.json", None)
                if isinstance(e, dict) and float(e.get("hasta") or 0) > ahora and (
                        e.get("tipo") in ("five_hour", "session", "seven_day", "weekly_all", "") or e.get("modelo") == modelo):
                    return True, str(e.get("motivo") or "Claude está en espera") + ".", float(e["hasta"])
        return False, "", None

    @staticmethod
    def _conversacion_cortada(n: str) -> str | None:
        """La conversación de la última sesión de un vídeo, para seguirla en vez de empezar otra."""
        filas = lineas_json(VIDEOS / n / "sesiones.jsonl")
        return (filas[-1].get("conversacion") or None) if filas else None

    def _en_marcha(self) -> list[str]:
        """Los modelos de los vídeos que están trabajando (lanzados desde el panel o desde fuera)."""
        nombres = {k for k, t in self.d.items() if t.get("estado") == "corriendo" and vivo(t.get("pid"))}
        modelos = {}
        if self.estados:
            try:
                for v in self.estados.lista():
                    if v.get("estado") in ("trabajando", "atascado", "voz") or v["nombre"] in nombres:
                        modelos[v["nombre"]] = v.get("modelo")
            except Exception:
                pass
        for k in nombres - set(modelos):
            modelos[k] = (lee_json(VIDEOS / k / "encargo.json", {}) or {}).get("modelo")
        return [m or AJUSTES.get("produccion", "modelo") for m in modelos.values()]

    def a_la_vez(self, modelo: str, en_marcha: list[str] | None = None) -> dict:
        """Cuántos vídeos pueden ir a la vez si el siguiente es de este modelo: {n, maquina, cupo, por}."""
        maquina = capacidad_maquina()
        cupo = (MODELOS.get(modelo) or {}).get("cupo", "semanal")
        tope = float(AJUSTES.get("produccion", "tope_cupo", 92) or 92)
        pct, parte = {}, 0.5
        for x in (self.costes.uso or {}).get("limites") or []:
            if x.get("tipo") == "weekly_all":
                pct["semanal"] = float(x.get("pct") or 0)
            elif x.get("tipo") == "weekly_scoped" and (x.get("modelo") or "").lower() == "fable":
                pct["fable"] = float(x.get("pct") or 0)
                parte = float(x.get("parte") or 50) / 100
        if time.time() - self._tipico[0] > 60 and self.estados:
            try:
                self._tipico = (time.time(), self.costes.gasto_tipico(self.estados.lista()))
            except Exception:
                pass
        por_video = ((self._tipico[1] or {}).get(modelo) or {}).get("video")
        en_marcha = self._en_marcha() if en_marcha is None else en_marcha
        mismos = sum(1 for m in en_marcha if (MODELOS.get(m) or {}).get("cupo", "semanal") == cupo)
        if not por_video or cupo not in pct:
            return {"n": maquina, "maquina": maquina, "cupo": None, "por": "maquina"}
        libre = tope - pct[cupo]
        if cupo == "fable" and "semanal" in pct:         # Fable también sube el semanal (a su parte)
            libre = min(libre, (tope - pct["semanal"]) / max(0.1, parte))
        libre -= mismos * por_video * 0.5                # lo que les queda, de media, a los que ya van
        por_cupo = mismos + int(max(0.0, libre) // (por_video * MARGEN))
        n = max(1, min(maquina, por_cupo))
        return {"n": n, "maquina": maquina, "cupo": por_cupo, "por": "cupo" if por_cupo < maquina else "maquina"}

    def _plan_claude(self) -> str | None:
        """La clave del plan de la cuenta de Claude conectada (pro, max_5x…), o None si no se sabe."""
        try:
            from costes import plan_actual
            c = self.cuentas.carpeta_claude()
            p = plan_actual(c) if c else {}
            return p.get("clave") if p.get("detectado") else None
        except Exception:
            return None

    def lanza(self, n: str, hasta: int, retomar: str | None = None) -> int:
        cuenta = self.cuentas.carpeta_claude()
        if not cuenta:
            raise ErrorTrabajo("Conecta una cuenta de Claude antes de generar (Ajustes → Cuentas).")
        e = lee_json(VIDEOS / n / "encargo.json", {}) or {}
        motivo = modelo_en_plan(e.get("modelo") or "", self._plan_claude())
        if motivo:
            raise ErrorTrabajo(motivo)
        # encargado en un estilo que ya no se hace: si no tiene escrita la escena, `producir` lo pasa al que lo sustituye
        aviso = "" if formatos.escena_hecha(VIDEOS / n) else formatos.estilo_de(e.get("estilo"))[1]
        p = AJUSTES.get("produccion")
        args = [PYTHON, RAIZ / "fabrica.py", "lanzar", n, "--hasta", str(hasta), "--cuenta", str(cuenta),
                "--tope-cupo", str(p.get("tope_cupo") or 92), "--max-min", str(p.get("max_min") or 300)]
        if retomar:
            args += ["--retomar", retomar]
        pedido = (self.d.get(n) or {}).get("feedback")
        if pedido:                                       # un cambio pedido sobre un vídeo terminado: su propia carta
            args += ["--cambio", str(VIDEOS / n / "feedback-actual.txt")]
        # las fotos de comprobación van siempre a la GPU alquilada en una máquina sin tarjeta (ya no se elige en Ajustes;
        # FOTOS_EN_GPU=0 en el entorno del panel lo sigue apagando, para pruebas)
        r = corre(args, timeout=90)
        m = re.search(r"proceso (\d+)", r.stdout or "")
        if r.returncode != 0 or not m:
            raise ErrorTrabajo("No se pudo lanzar: " + ((r.stderr or "") + (r.stdout or ""))[-300:])
        pid = int(m.group(1))
        self._pon(n, estado="corriendo", pid=pid, hasta=hasta, lanzado=time.time(), motivo=None, retomar=None)
        self._aviso(n, "Aplica tu cambio" if pedido else "Empieza " + ("el guion" if hasta <= 3 else "el vídeo"), "run")
        if aviso:
            self._aviso(n, aviso, "warn")
        return pid

    def bucle(self) -> None:
        def gira():
            while True:
                try:
                    self.paso()
                except Exception as e:
                    print("trabajos:", e)
                try:                                  # fuera del cerrojo: encargar llama a fabrica.py y tarda
                    if self.programador is not None:
                        for n in self.programador.paso():
                            self._aviso(n, "Encargado por la programación de su perfil", "info")
                except Exception as e:
                    print("programación:", e)
                time.sleep(5)
        threading.Thread(target=gira, name="trabajos", daemon=True).start()

    def paso(self) -> None:
        with self._cerrojo:
            # los que han acabado
            for n, t in list(self.d.items()):
                if t.get("estado") == "corriendo" and t.get("pid") and not vivo(t["pid"]):
                    t.update(estado="fin", pid=None, acabado=time.time())
                    self._guarda()
                    self._al_acabar(n, t)
            # la cola: cada uno entra si cabe en la máquina y en lo que queda del cupo de su modelo
            cola = sorted((t.get("encolado", 0), n) for n, t in self.d.items() if t.get("estado") == "en_cola")
            en_marcha = self._en_marcha() if cola else []
            for _, n in cola:
                if not (VIDEOS / n / "encargo.json").is_file():
                    self.d.pop(n, None)
                    self._guarda()
                    continue
                modelo = (lee_json(VIDEOS / n / "encargo.json", {}) or {}).get("modelo") or AJUSTES.get("produccion", "modelo")
                lleno, motivo, cuando = self._cupo_lleno(modelo)
                if lleno:
                    self._pon(n, motivo=motivo + " Empieza al reiniciarse.", espera_hasta=cuando)
                    continue
                cabe = self.a_la_vez(modelo, en_marcha)
                cupo = (MODELOS.get(modelo) or {}).get("cupo", "semanal")
                mismos = sum(1 for m in en_marcha if (MODELOS.get(m) or {}).get("cupo", "semanal") == cupo)
                if len(en_marcha) >= cabe["maquina"] or (mismos and mismos >= cabe["n"]):
                    self._pon(n, motivo=f"Esperando turno ({cabe['n']} a la vez con {(MODELOS.get(modelo) or {}).get('nombre', modelo)})")
                    continue
                t = self.d[n]
                try:
                    self.lanza(n, int(t.get("hasta") or 8), t.get("retomar"))
                    en_marcha.append(modelo)
                except ErrorTrabajo as e:
                    self._pon(n, estado="fin", motivo=str(e))
                    self._aviso(n, str(e), "err")
            # los que trabajan se miran aunque nadie tenga la pantalla abierta: así queda apuntado cuándo acaba cada parte
            if self.estados and not AJUSTES.get("produccion", "reanudar_solo") and any(
                    t.get("estado") == "corriendo" for t in self.d.values()):
                try:
                    self.estados.lista()
                except Exception:
                    pass
            self._barre_maquinas()
            self._barre_previas()
            # los que se quedan en espera de Claude y los que vuelven: se dice una vez (el que espera sigue vivo: `fabrica.py`
            # duerme hasta la hora de reinicio y retoma él solo)
            for n, t in self.d.items():
                if t.get("estado") != "corriendo":
                    continue
                e = lee_json(VIDEOS / n / "espera.json", None)
                hasta = float(e.get("hasta") or 0) if isinstance(e, dict) else 0.0
                if hasta and t.get("espera_dicha") != hasta:
                    t["espera_dicha"] = hasta
                    self._guarda()
                    falta = max(0, int(hasta - time.time()))
                    en = f"{falta // 3600} h {falta % 3600 // 60} min" if falta >= 3600 else f"{max(1, falta // 60)} min"
                    self._aviso(n, f"En espera: {str(e.get('motivo') or 'Claude ha llegado a un límite')}. Sigue solo en {en}",
                                "warn", movil=True)
                elif not hasta and t.get("espera_dicha"):
                    t["espera_dicha"] = None
                    self._guarda()
                    self._aviso(n, "Claude ha vuelto: sigue donde lo dejó", "run")
            # Reanudar solos los que se quedaron sin cupo y ya no tienen quien espere por ellos (se reinició el servidor
            # mientras esperaban, o pararon antes de que la fábrica supiera esperar): a su hora, siguiendo la misma
            # conversación, y como mucho cada diez minutos (si no arranca, que no se relance en bucle)
            if AJUSTES.get("produccion", "reanudar_solo") and self.estados:
                for v in self.estados.lista():
                    t = self.d.get(v["nombre"]) or {}
                    if v.get("estado") == "sin_cupo" and t.get("origen") == "panel" and t.get("estado") == "fin":
                        esp = lee_json(VIDEOS / v["nombre"] / "espera.json", None)
                        esp = esp if isinstance(esp, dict) else {}
                        if float(esp.get("hasta") or 0) > time.time() or time.time() - float(t.get("reintento") or 0) < 600:
                            continue
                        lleno, _, _ = self._cupo_lleno(v.get("modelo"))
                        uso = self.costes.uso or {}
                        # (sin nadie trabajando, el acceso de la cuenta caduca y el uso no se puede leer: se prueba igual)
                        if not lleno and (uso.get("ok") or uso.get("caducado") or esp.get("hasta")):
                            self.encola(v["nombre"], int(t.get("hasta") or 8),
                                        retomar=esp.get("conversacion") or self._conversacion_cortada(v["nombre"]))
                            self._pon(v["nombre"], reintento=time.time())
                            self._aviso(v["nombre"], "El cupo se ha reiniciado: sigue donde lo dejó", "run")

    def _barre_maquinas(self) -> None:
        """La red de seguridad de las máquinas alquiladas, cada 5 minutos, haya vídeos trabajando o no: `manos.py repaso`
        destruye lo que se ha quedado sin dueño (la guardada cuyo vigía murió, la cogida por un proceso que ya no vive, la
        guardia sin vigía, y lo que vast.ai tiene con la etiqueta de esta instalación sin que la conozca ningún fichero desde
        hace 10 minutos) y nunca lo que tiene uno. Hasta el 24-11-2026 se barría solo sin ningún vídeo en marcha y si quedaba
        alguna de guardia o cogida: una guardada sin vigía (guardadas.json no se miraba) o una que solo conocía vast.ai
        esperaban al final de la sesión, y con vídeos seguidos, horas."""
        if time.time() - getattr(self, "_barrido", 0) < 300:
            return
        self._barrido = time.time()
        if os.environ.get("FABRICA_SIN_MAQUINAS") == "1":            # las pruebas: no se toca la cuenta de vast.ai
            return
        anterior = getattr(self, "_repaso", None)
        if anterior is not None and anterior.is_alive():             # (el de hace 5 minutos aún no ha acabado: vast.ai lento)
            return
        try:
            import manos
            if not manos.clave("VAST_API_KEY", obligatoria=False):  # sin vast.ai no hay máquinas que mirar
                return
        except Exception:
            return

        def repasa() -> None:
            try:
                r = corre([PYTHON, HERRAMIENTAS / "manos.py", "repaso"], timeout=300)
            except Exception as e:
                print(f"máquinas: el repaso no acabó: {e}", flush=True)
                return
            dicho = "\n".join(x for x in ((r.stdout or "").strip(), (r.stderr or "").strip()) if x)
            if dicho or r.returncode:                                # lo que destruyó (o por qué no pudo), al registro
                print(f"máquinas (repaso, rc {r.returncode}):\n{dicho[-3000:]}", flush=True)

        self._repaso = threading.Thread(target=repasa, daemon=True)
        self._repaso.start()

    def _barre_previas(self) -> None:
        """Lo que dejó la previa de los vídeos terminados hace más de tres días, una vez por hora (entrega.py, `limpia`): sus mp4 y sus fotogramas. Queda dicho en
        la limpieza.log de cada vídeo y en el registro del servidor."""
        if time.time() - getattr(self, "_barrido_previas", 0) < 3600:
            return
        self._barrido_previas = time.time()
        for v in VIDEOS.iterdir() if VIDEOS.is_dir() else []:
            t = self.de(v.name)
            if not (v / "encargo.json").is_file() or t.get("pid_vivo") or t.get("estado") in ("en_cola", "voz"):
                continue
            try:
                if borrado := entrega.limpia(v)[0]:
                    print(f"previas: de {v.name}, ya terminado, borrado {', '.join(borrado)}", flush=True)
            except OSError as e:
                print(f"previas: no se han podido borrar las de {v.name}: {e}", flush=True)

    def _cierra_feedback(self, n: str, t: dict, parado: bool = False) -> bool | None:
        """Cómo acabó el cambio pedido: aplicado si el máster es nuevo y lleva el render final de ahora. Lo apunta en su historial y lo da por cerrado."""
        pedido = t.get("feedback")
        if not pedido:
            return None
        master = VIDEOS / n / "renders" / f"{n}.mp4"
        try:
            hecho = not parado and master.stat().st_mtime > float(pedido.get("ts") or 0) and entrega.al_dia(VIDEOS / n)
        except OSError:
            hecho = False
        with self._cerrojo:
            reg = self.d.get(n) or {}
            hist = list(reg.get("feedbacks") or [])
            if hist:
                hist[-1] = {**hist[-1], "estado": "hecho" if hecho else "fallo"}
            reg.update(feedback=None, feedbacks=hist)
            self._guarda()
        return hecho

    def feedback(self, n: str, texto: str) -> None:
        """Un cambio que pide el dueño sobre un vídeo terminado: se guarda, se aparta el máster de antes y se pone en cola una
        sesión que lo aplica tocando lo mínimo (`fabrica.py producir --cambio`)."""
        v = VIDEOS / n
        master = v / "renders" / f"{n}.mp4"
        texto = re.sub(r"[ \t]+", " ", (texto or "").strip())[:1500]
        if len(texto) < 8:
            raise ErrorTrabajo("Cuenta un poco más qué quieres cambiar")
        if not (v / "encargo.json").is_file():
            raise ErrorTrabajo("Ese vídeo no existe")
        if malo := entrega.falta(v):
            raise ErrorTrabajo(f"Este vídeo todavía no está terminado: {malo[0]}")
        t = self.de(n)
        if t.get("estado") in ("en_cola", "voz") or (t.get("estado") == "corriendo" and t.get("pid_vivo")):
            raise ErrorTrabajo("Espera a que termine lo que está haciendo")
        try:                                               # el de antes se queda al lado, por si el cambio no convence
            shutil.copy2(master, v / "renders" / f"{n}.anterior.mp4")
        except OSError:
            pass
        ahora = time.time()
        with (v / "feedback.md").open("a", encoding="utf-8") as f:
            f.write(f"\n## {time.strftime('%d-%m-%Y %H:%M')}\n\n{texto}\n")
        (v / "feedback-actual.txt").write_text(texto + "\n", encoding="utf-8")
        hist = list((self.d.get(n) or {}).get("feedbacks") or []) + [{"ts": ahora, "texto": texto, "estado": "aplicando"}]
        self._pon(n, estado="en_cola", hasta=8, encolado=ahora, retomar=None, motivo=None, pid=None,
                  feedback={"ts": ahora, "texto": texto}, feedbacks=hist[-20:])

    def _al_acabar(self, n: str, t: dict) -> None:
        try:
            e = self.estados.resumen(VIDEOS / n).get("estado") if self.estados else None
        except Exception:
            e = None
        # (esperando a que dejen alquilar, un cambio pedido sigue abierto: aún no se ha pintado)
        aplicado = self._cierra_feedback(n, t) if e != "permiso" else None
        if aplicado is not None:
            self._aviso(n, "Cambio aplicado: mira el vídeo nuevo" if aplicado else "No se pudo aplicar el cambio: el vídeo sigue como estaba",
                        "done" if aplicado else "err", movil=True)
            return
        textos = {"revision": ("Guion listo para revisar", "review"), "terminado": ("¡Vídeo terminado!", "done"),
                  "permiso": ("Te pide permiso para alquilar máquinas", "review"),
                  "sin_cupo": ("Parado: sin cupo de Claude", "warn"),
                  "error": ("Ha fallado", "err")}
        if e in textos:
            self._aviso(n, *textos[e], movil=True)

    # -- acciones --
    def sube_tope(self, n: str, tope) -> dict:
        """Sube el tope de gasto en máquinas de un vídeo (el que manos.py no dejó pasar) y lo pone a seguir si estaba parado.
        Es lo único del encargo que el panel cambia después de crearlo, y solo cuando lo pide quien lo encargó."""
        ruta = VIDEOS / n / "encargo.json"
        e = lee_json(ruta)
        if not isinstance(e, dict):
            raise ErrorTrabajo("Ese vídeo no existe")
        if isinstance(tope, bool) or not isinstance(tope, (int, float)) or not 0 < tope <= 50:
            raise ErrorTrabajo("El tope va de 0 a 50 $")
        if tope <= float(e.get("tope_vast") or 0):
            raise ErrorTrabajo(f"Tiene que ser más que el de ahora ({float(e.get('tope_vast') or 0):g} $)")
        e["tope_vast"] = round(float(tope), 2)
        escribe_json(ruta, e)
        (VIDEOS / n / "tope-vast.json").unlink(missing_ok=True)
        t = self.de(n)
        if not t.get("pid_vivo") and t.get("estado") != "en_cola":
            self.accion(n, "reanudar")
        return {"ok": True, "tope_vast": e["tope_vast"]}

    def pinta_en(self, n: str, donde, hasta=None) -> dict:
        """Dónde se pinta un vídeo en «3D realista»: «aqui», o «maquinas», con permiso para gastar en alquilarlas hasta `hasta` dólares en todo
        el vídeo. Vale también con el render en marcha: realista.py lo mira mientras pinta, y lo ya pintado sirve. Si el vídeo estaba parado
        esperando la respuesta, sigue."""
        ruta = VIDEOS / n / "encargo.json"
        e = lee_json(ruta)
        if not isinstance(e, dict):
            raise ErrorTrabajo("Ese vídeo no existe")
        if e.get("estilo") != "realista":
            raise ErrorTrabajo("Eso solo se elige en los vídeos en 3D realista")
        if donde not in ("aqui", "maquinas"):
            raise ErrorTrabajo("Se pinta aquí o en máquinas alquiladas")
        if donde == "maquinas":
            if isinstance(hasta, bool) or not isinstance(hasta, (int, float)) or not 0 < hasta <= 50:
                raise ErrorTrabajo("El permiso va de 0 a 50 $")
            e["permiso_vast"] = round(float(hasta), 2)
            if 0 < float(e.get("tope_vast") or 0) < e["permiso_vast"]:       # quien da permiso para más sube también su tope: si no, se pararía ahí
                e["tope_vast"] = e["permiso_vast"]
                (VIDEOS / n / "tope-vast.json").unlink(missing_ok=True)
        espera = self.estados and self.estados.resumen(VIDEOS / n).get("estado") == "permiso"
        e["pintar"] = donde
        escribe_json(ruta, e)
        if espera:                                       # (antes de darlo por contestado: por estar esperando, retoma la misma conversación)
            self.accion(n, "reanudar")
        f = VIDEOS / n / "renders" / "realista" / "presupuesto.json"
        if (p := lee_json(f, None)) and p.get("pide"):
            escribe_json(f, {**p, "pide": False})
        return {"ok": True, "pintar": donde, "permiso_vast": e.get("permiso_vast") or 0}

    def accion(self, n: str, que: str) -> dict:
        if not (VIDEOS / n / "encargo.json").is_file():
            raise ErrorTrabajo("Ese vídeo no existe")
        t = self.de(n)
        v = self.estados.resumen(VIDEOS / n) if self.estados else {}
        estado = v.get("estado")
        if que in ("generar_guion", "generar_texto"):
            self.encola(n, 3 if que == "generar_guion" else 2)
        elif que in ("generar_todo",):
            self.encola(n, 8)
        elif que == "generar_video":
            self.encola(n, 8)
        elif que == "reanudar":
            if estado == "sin_cupo" and t.get("pid_vivo") and (VIDEOS / n / "espera.json").is_file():
                # está vivo y esperando a Claude: «Reintentar ahora» es quitarle la espera; lo ve y prueba ya
                (VIDEOS / n / "espera.json").unlink(missing_ok=True)
                return {"ok": True}
            hasta = int(t.get("hasta") or (HASTA.get(t.get("modo"), 8) if 4 not in (v.get("hitos") or []) else 8))
            sid = None
            if estado in ("interrumpido", "detenido", "atascado", "permiso") and self.estados:
                sid = self.estados.sesiones(VIDEOS / n).get("sesion_id") or (t.get("guardado") or {}).get("sesion_id")
            if estado == "atascado":
                self.detener(n, silencioso=True)
            self.encola(n, hasta, retomar=sid)
        elif que == "detener":
            self.detener(n)
        elif que == "quitar_cola":
            self._pon(n, estado="detenido" if t.get("lanzado") else "nuevo", motivo=None)
        elif que == "borrar":
            if estado in ("trabajando", "atascado", "voz"):
                raise ErrorTrabajo("Detén el vídeo antes de borrarlo")
            if t.get("pid_vivo"):                        # vivo pero en espera de Claude: que no se despierte sin carpeta
                mata_arbol(t["pid"])
            destino = DATOS / "papelera" / f"{n}-{time.strftime('%Y%m%d-%H%M%S')}"
            shutil.move(str(VIDEOS / n), str(destino))
            with self._cerrojo:
                self.d.pop(n, None)
                self._guarda()
            return {"ok": True, "borrado": True}
        elif que == "duplicar":
            e = lee_json(VIDEOS / n / "encargo.json", {}) or {}
            texto = " ".join(x for x in (e.get("idea"), e.get("fuente_url")) if x) or e.get("nicho") or n
            nuevos = self.crea([{"texto": texto, "idioma": e.get("idioma"), "modelo": e.get("modelo"),
                                 "nicho": e.get("nicho"), "modo": "borrador"}])
            return {"ok": True, "nuevo": nuevos[0] if nuevos else None}
        else:
            raise ErrorTrabajo("Acción desconocida")
        return {"ok": True}

    def detener(self, n: str, silencioso: bool = False) -> None:
        """Para un vídeo al momento y deja apuntado por dónde retomarlo. No hay nada que guardar pensando: cada parte deja
        sus ficheros en la carpeta del vídeo según la hace y el CLI guarda la conversación solo, así que basta con apuntar
        qué conversación era (para seguirla, no empezar otra) y cortar. La pantalla no espera a que mueran los procesos:
        eso y apagar las máquinas alquiladas va por detrás (`silencioso`, al reanudar, sí espera: no puede haber dos)."""
        t = self.de(n)
        pid = t.get("pid") if t.get("pid_vivo") else None
        pid = pid or _busca_pid(n)
        sid = (t.get("guardado") or {}).get("sesion_id")
        try:
            sid = (self.estados.sesiones(VIDEOS / n).get("sesion_id") if self.estados else None) or sid
        except Exception:
            pass
        self._pon(n, estado="detenido", pid=None, detenido=time.time(), motivo=None, guardado={"sesion_id": sid, "ts": time.time()})
        if not silencioso:
            self._cierra_feedback(n, t, parado=True)       # un cambio a medias no se retoma: se vuelve a pedir

        def apaga():
            # las máquinas de ese vídeo: la de guardia (la que pinta sus fotos) y las que se quedaran cogidas; limpiar respeta
            # las que usa otro vídeo vivo
            corre([PYTHON, HERRAMIENTAS / "manos.py", "guardia-fin", n], timeout=120)
            corre([PYTHON, HERRAMIENTAS / "manos.py", "limpiar"], timeout=300)

        def corta():
            if pid:
                mata_arbol(pid)
            apaga()

        if silencioso:                # al reanudar: la guardia se queda (el vídeo sigue ahora mismo y la vuelve a usar)
            if pid:
                mata_arbol(pid)
        else:
            threading.Thread(target=corta, daemon=True).start()
            self._aviso(n, "Detenido: lo hecho está guardado", "idle")

    # -- el guion y la voz --
    def _reparto_a_mano(self, v: Path, texto: str, quienes: dict[str, str]) -> None:
        """Un guion con personajes cambiado desde el panel. La voz que alguien elige ahí para uno es la pedida para este vídeo: queda en su encargo, de
        donde la toma voz.py (que respeta lo que elige una persona, y avisa si no es de su género). Y de quien ya no tiene líneas no se espera que hable."""
        hablan = {t["personaje"] for t in turnos_de(texto)}
        if not hablan:
            return
        e, antes = lee_json(v / "encargo.json", {}) or {}, (lee_json(v / "voz" / "voz.json", {}) or {}).get("reparto") or {}
        r = formatos.voces_de(e)
        lleva = lambda x: voces.clave(x.get("personaje")) or next((p for p, a in antes.items() if a.get("voz") == x.get("voz")), "")      # noqa: E731
        filas = [dict(x) for x in r.get("reparto") or [] if lleva(x) in hablan | {""}]
        for p, voz in quienes.items():
            if p == "narrador" or p not in hablan:
                continue
            if (fila := next((x for x in filas if lleva(x) == p), None)) is None:
                filas.append(fila := {"personaje": ""})
            fila.update(personaje=fila["personaje"] or p.replace("_", " ").title(), voz=voz)
        nuevo = {"modo": r["modo"], "narrador": quienes.get("narrador") or r.get("narrador") or "", "reparto": filas}
        if nuevo != {k: r.get(k) for k in nuevo}:
            e["voces"] = nuevo
            (v / "encargo.json").write_text(json.dumps(e, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    def guarda_guion(self, n: str, texto: str, voz: str | None = None, quienes: dict[str, str] | None = None, grabar: bool = True) -> None:
        """El guion corregido a mano y su voz otra vez (o, con `grabar` a False y sin voz aún, solo el guion: no gasta). `voz`: la del narrador; `quienes`: en un guion con personajes, la voz nueva de cada uno."""
        v = VIDEOS / n
        if not (v / "encargo.json").is_file():
            raise ErrorTrabajo("Ese vídeo no existe")
        t = self.de(n)
        if t.get("estado") in ("corriendo", "voz") and (t.get("pid_vivo") or t.get("estado") == "voz"):
            raise ErrorTrabajo("Espera a que termine lo que está haciendo")
        if (v / "planos.md").exists():
            raise ErrorTrabajo("El vídeo ya está en marcha con este guion: para cambiarlo, duplica la idea")
        con_voz = (v / "voz" / "voz.wav").is_file()
        if not grabar and con_voz:
            raise ErrorTrabajo("Este vídeo ya tiene su voz: guarda y vuelve a grabarla, para que diga lo mismo que el guion")
        texto = re.sub(r"[ \t]+", " ", (texto or "").strip())
        if len(texto.split()) < 40:
            raise ErrorTrabajo("El guion es demasiado corto")
        if any(not re.fullmatch(r"[a-z0-9_]{1,40}", p) or not re.fullmatch(r"[\w-]{1,80}", x) for p, x in (quienes or {}).items()):
            raise ErrorTrabajo("Esa voz no vale")
        viejo = (v / "guion.txt").read_text(encoding="utf-8") if (v / "guion.txt").exists() else ""
        cambiado = viejo.strip() != texto
        if cambiado:
            if viejo:
                (v / f"guion.antes-{time.strftime('%Y%m%d-%H%M%S')}.txt").write_text(viejo, encoding="utf-8")
            (v / "guion.txt").write_text(texto + "\n", encoding="utf-8")
            with (v / "ESTADO.md").open("a", encoding="utf-8") as f:
                f.write(f"\n\n## Cambio del dueño ({time.strftime('%d-%m-%Y %H:%M')})\n\nEl guion se cambió a mano desde el panel: "
                        "manda `guion.txt`. Antes de seguir, comprueba que lo nuevo que afirma tiene fuente en "
                        "`investigacion.md` (si no la tiene, búscala o quítalo)" + (" y que la voz está regrabada con él.\n" if con_voz or grabar else
                                                                                               ". La voz aún no está grabada.\n"))
        self._reparto_a_mano(v, texto, quienes or {})
        if not grabar:
            return
        self._pon(n, estado="voz", voz_inicio=time.time(), voz_msg=None)
        threading.Thread(target=self._graba_voz, args=(n, voz), daemon=True).start()

    def _graba_voz(self, n: str, voz: str | None) -> None:
        v = VIDEOS / n
        e = lee_json(v / "encargo.json", {}) or {}
        args = [PYTHON, HERRAMIENTAS / "voz.py", v, "--idioma", e.get("idioma") or "es-ES", "--guion-a-mano"]
        if voz:
            args += ["--voz", voz]
        try:
            r = corre(args, timeout=600)
            salida = (r.stdout or "") + (r.stderr or "")
            if "pedida a Cartesia" in salida:
                tomas = lee_json(DATOS / "voz-tomas.json", {}) or {}
                tomas[n] = int(tomas.get(n, 0)) + 1
                escribe_json(DATOS / "voz-tomas.json", tomas)
            lineas = salida.strip().splitlines()
            if r.returncode == 0:
                msg, tono = next((x for x in lineas if x.startswith(f"{n}: ")), lineas[0] if lineas else "Voz grabada")[:300], "done"
            elif r.returncode in (4, 5):               # el guion no cumple el reparto, o una voz no va con quien la lleva: no se ha gastado nada
                que = [x.strip(" ·") for x in lineas if x.startswith("  · ")] or re.findall(r"no lo cumple: (.+?)\. No se ha", salida)
                que = [re.sub(r"Dilo en personajes\.json: .*, o elige su voz$", "Elígele una voz en la lista de abajo", x) for x in que]
                msg, tono = ("No se ha grabado, ni gastado, nada: " + "; ".join(que))[:400], "warn"
            elif r.returncode == 3:
                m = re.search(r"quita unas (\d+) palabras", salida)
                msg = (f"El guion es largo para menos de 60 s: quita unas {m.group(1)} palabras y vuelve a grabar." if m
                       else "El guion es demasiado largo para menos de 60 s: acórtalo.")
                tono = "warn"
            else:
                msg, tono = "No se pudo grabar la voz: " + salida.strip()[-240:], "err"
        except subprocess.TimeoutExpired:
            msg, tono = "Cartesia no contestó a tiempo. Prueba otra vez.", "err"
        self._pon(n, estado="fin", voz_msg=msg, voz_tono=tono, voz_fin=time.time())
        self._aviso(n, msg if tono != "done" else "Voz grabada de nuevo", tono)


def _busca_pid(n: str) -> int | None:
    """El orquestador de un vídeo lanzado desde fuera del panel (una consola), por su línea de órdenes. El de esta fábrica y de ese vídeo: hasta el
    28-12-2026 bastaba con que dijera «producir gato», y detener «gato» podía cortar «gato-2», o el de otra instalación en la misma máquina."""
    mia = (RAIZ / "fabrica.py").resolve()
    try:
        if WINDOWS:
            r = subprocess.run(["powershell", "-NoProfile", "-Command",
                                "Get-CimInstance Win32_Process -Filter \"Name='python.exe' or Name='cmd.exe'\" | "
                                "Select-Object ProcessId,CommandLine | ConvertTo-Json -Compress"],
                               capture_output=True, text=True, timeout=30, creationflags=0x08000000)
            filas = json.loads(r.stdout or "[]")
            filas = filas if isinstance(filas, list) else [filas]
            orden = re.compile(rf'(?:"([^"]*fabrica\.py)"|(\S*fabrica\.py))\s+producir\s+"?{re.escape(n)}(?![\w-])')
            guion = lambda f: next((Path(m.group(1) or m.group(2)) for m in [orden.search(str(f.get("CommandLine") or ""))] if m), None)      # noqa: E731
            pids = [f["ProcessId"] for f in filas if (g := guion(f)) and (not g.is_absolute() or g.resolve() == mia)]
        else:
            pids = []
            for p in Path("/proc").iterdir():
                if p.name.isdigit():
                    try:
                        a = (p / "cmdline").read_bytes().decode(errors="ignore").split("\0")
                        if any(a[i:i + 2] == ["producir", n] and a[i - 1].endswith("fabrica.py") and ((p / "cwd").resolve() / a[i - 1]).resolve() == mia for i in range(1, len(a) - 1)):
                            pids.append(int(p.name))
                    except OSError:
                        pass
        return min(pids) if pids else None
    except Exception:
        return None
