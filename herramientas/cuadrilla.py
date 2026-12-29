"""La cuadrilla: varias máquinas alquiladas que pintan a la vez un vídeo en «3D realista». Un minuto de vídeo son horas en un portátil con tarjeta, y
minutos entre varias máquinas. No se llama a mano: es de `realista.py` (`estima` dice lo que costaría, sin alquilar nada).

La usa `realista.py render` cuando el encargo del vídeo dice `"pintar": "maquinas"`, y **solo si quien lo encargó ha dado permiso** para gastar
(`permiso_vast`, en dólares; lo pone el panel, desde la ficha del vídeo, a la vista de este presupuesto). Sin permiso no se alquila nada: deja
`renders/realista/presupuesto.json` y el vídeo se queda esperando la respuesta.

**Cuántas.** Las que de verdad adelantan (`cuantas_para`): se hace la cuenta con una, con dos, con tres… hasta veinte, y cada máquina de más tiene que ahorrar al
menos medio minuto (`AHORRA_S`). Lo decide lo que falta por pintar (lo que dura el vídeo), lo que tardan las que se alquilan hoy, lo que cuesta ponerlas en
marcha y lo que cabe en la conexión de aquí. Al repartir entre el doble, lo que se pinta tarda la mitad, así que crece con la raíz de la duración: cuatro veces
más vídeo, el doble de máquinas. Hasta el 29-12-2026 era una por cada seis minutos de trabajo, con tope de diez: un vídeo corto esperaba a una sola máquina, y a
partir de un minuto ya no subía.

**Cómo se reparte.** Los fotogramas que faltan, seguidos, en partes que cuesten lo mismo: cambiar de acto es volver a abrir Blender. Cada parte es una orden
`manos.py pinta`, con su máquina y su proceso, que la alquila, va trayendo los fotogramas según salen y la destruye al acabar, pase lo que pase. Eso es solo para
empezar: **el reparto cambia mientras pintan** (`Reparto`). A la que se va a quedar sin nada se le pasa el final de lo que le queda a la más retrasada, y lo de la
que no llega, se apaga o se queda callada se lo van quedando las demás: así acaban todas a la vez, y no se espera a la más lenta. Cada fotograma es de una sola,
y no se pinta dos veces. Lo que aun así no llegue se reparte en otra ronda.

**Lo que sube** es una copia ligera de cada acto (`motor/taller/estudio/viaje.py`): sin enlaces, sin los peinados que no salen y sin nada que diga de quién es
este ordenador. Van todos juntos en un paquete, el mismo para todas, con lo que se repite (la gente) una sola vez: subir por separado los de cada máquina tardaba
más que prepararla (29-12-2026: 258 MB y cinco minutos para una con tres actos; los seis juntos son 95).

**Lo que baja** son los fotogramas, y con diez máquinas pintando lo que se queda corto es la conexión de aquí: vienen en WebP sin pérdida (`recetas/envia.py`), que
es la misma imagen con un tercio menos de peso, y no se alquilan más de las que caben en ella (`BAJADA_MBS`; en otra instalación, `FABRICA_BAJADA_MBS`). Simulado
con una conexión de 5 MB/s: en PNG, diez máquinas habrían tardado 16 minutos y repetido 543 fotogramas; así, 11 y medio.

**Que lo pintado fuera sea lo mismo.** El primer fotograma que da cada máquina de cada acto se compara con el mismo pintado aquí, en pequeño: si no se parecen
(una textura que no ha viajado, una tarjeta que falla), se para esa máquina en ese momento, y no después de pagar el vídeo entero. Se pintan aquí mientras
las máquinas arrancan.
"""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import claves  # noqa: E402
import manos  # noqa: E402
import realista as R  # noqa: E402
import taller  # noqa: E402

MAXIMO = int(os.environ.get("FABRICA_CUADRILLA_MAX", "20"))
AHORRA_S = 30                   # lo que tiene que adelantar el vídeo cada máquina de más: menos no compensa pagarla ni ponerla en marcha
PARTE_S = 2700                  # lo más que se le da a una máquina de una vez: manos.py da por perdida la que lleva 100 minutos cogida
HOLGURA = 1.4                   # lo menos que se le da a una máquina para acabar, respecto a lo que se espera de ella
DE_MAS = 1.1                    # lo que se va en abrir otros actos y en esperar a que acaben las demás: 40 y 30 s de cada 700 (simulado, 29-12-2026)
PASO_S = float(os.environ.get("FABRICA_CUADRILLA_PASO_S", "3"))      # cada cuánto se mira cómo van
SE_ENTERA_S = 2.2 * manos.CADA_TRAE_S + PASO_S                       # lo que puede tardar una máquina en saber que su cola ha cambiado
ABRE_S = float(os.environ.get("FABRICA_CUADRILLA_ABRE_S", "14"))     # lo que tarda en abrir otro acto (29-12-2026: de 10 a 20 s)
CALLA_S = 3.6 * SE_ENTERA_S                                          # sin traer nada en este rato, teniendo trabajo, no se cuenta con ella
ESPERA_S = 45                   # con todo pintado, lo que se les deja para acabar solas y dar sus tiempos
SUBIDA_MBS = 15.0               # lo que sube la conexión de aquí, entre todas (29-12-2026: 7,9 MB/s con un envío, 15 con cuatro y 19 con ocho)
RECIBE_MBS = 4.0                # y lo que recibe cada máquina, que suele estar lejos: de 1,7 a 9 en las siete primeras
BAJADA_MBS = float(os.environ.get("FABRICA_BAJADA_MBS", "8"))        # lo que baja, entre todas (29-12-2026: 4,6 MB/s con una y 8,9 con ocho): más máquinas de las que caben ahí, esperarían
POR_PUNTO = 0.7                 # los bytes de cada punto de un fotograma en el viaje, en WebP sin pérdida: 1,4 MB uno de 1080x1920 (en PNG, 2,2)
FIJO_S = 4.0                    # lo que cuesta preparar un fotograma con el procesador, si aquí no se ha medido (29-12-2026, dos personas en una calle)
CON_OPTIX = 0.25                # lo que queda de eso con OptiX, que lleva las mallas y el pelo a la tarjeta: 3,8 s aquí con CUDA; 1,1 en una alquilada con un procesador parecido
PIDE = {"final": 1800.0, "previa": 300.0}        # lo que pide un fotograma de 1080x1920 a la tarjeta (sus puntos por segundo), si aquí no se ha medido
DISTINTO = 14.0                 # de 0 a 255, en miniatura: entre la previa y el final de un mismo fotograma hay de 1 a 3; sin las texturas de la ropa, 50


class SinPermiso(R.Mal):
    """Falta que quien encargó el vídeo deje alquilar."""


def donde(v: R.Video) -> str:
    """Dónde se pinta este vídeo: «aqui» o «maquinas». Se puede cambiar desde el panel con el render en marcha."""
    return "maquinas" if (R._json(v.dir / "encargo.json") or {}).get("pintar") == "maquinas" else "aqui"


# ------------------------------------------------------------------------------------------------ cuánto cuesta

def pide(v: R.Video, a: R.Acto, cual: str) -> tuple[float, float]:
    """Lo que pide un fotograma de ese acto a la tarjeta (puntos por segundo) y al procesador (segundos), a partir de lo que tardan aquí."""
    d = R._tarda(v)
    fijo, (api, nombre) = float(d.get("·fijo") or FIJO_S), (str(d.get("·con") or "").split(" · ") + [""])[:2]
    aqui, medido = manos.puntos(nombre, api), any(isinstance(x, dict) and x.get(cual) for x in d.values())
    alli = fijo * (1.0 if api == "OPTIX" else CON_OPTIX)
    if aqui and medido:
        return max(0.1, R.por_fotograma(v, a, cual) - fijo - manos.BASE_S) * aqui, alli
    return PIDE[cual] * v.tam[0] * v.tam[1] / (1080 * 1920), alli


def empieza_en(o: dict, gb: float, cuantas: int) -> float:
    """Segundos desde que se pide esa máquina hasta que pinta: lo que tarda en estar lista o, si es más, en que le lleguen los actos."""
    return max(manos.prepara_en(o), manos.ENCIENDE_S + gb * 1000 / min(RECIBE_MBS, SUBIDA_MBS / cuantas))


def acaba_en(usa: list[dict], n: int, trabajo: dict, llegan: float) -> tuple[list[float], int, float]:
    """Cuánto está cogida cada una de esas máquinas en una ronda, cuántos fotogramas se pintan en ella y en cuántos segundos. Como se ayudan, acaban a la vez."""
    ritmo = min(llegan, sum(1 / (manos.segundos_en(o, trabajo) or 5.0) for o in usa))      # fotogramas por segundo, entre todas
    lote = min(n, max(1, int(PARTE_S * ritmo)))                             # lo que cabe en una ronda; si no cabe todo, hay más
    return [empieza_en(o, trabajo["sube_gb"], len(usa)) + ABRE_S + lote / ritmo * DE_MAS for o in usa], lote, lote / ritmo


def cuantas_para(hay: list[dict], n: int, trabajo: dict, llegan: float) -> int:
    """Con cuántas máquinas se pinta: con las que se acaba antes, contando cada una como `AHORRA_S` segundos de espera."""
    def pesa(k: int) -> float:
        dura, lote, _ = acaba_en(hay[:k], n, trabajo, llegan)
        return max(dura) * math.ceil(n / lote) + AHORRA_S * k
    return min(range(1, min(MAXIMO, n, len(hay)) + 1), key=pesa)


def _ofertas(trabajo: dict) -> tuple[list[dict], str]:
    """Las máquinas de ahora mismo, las mejores primero, y por qué no las hay."""
    if not claves.clave("VAST_API_KEY", obligatoria=False):
        return [], "falta la clave de Vast.ai (Ajustes, Claves)"
    try:
        o = manos.ofertas(6 * MAXIMO, manos.PERFIL_BLENDER, manos.valora_blender({**trabajo, "fotogramas": min(250, trabajo["fotogramas"])}))      # lo que le toca a una
    except manos.Fallo as e:
        return [], str(e)[:200]
    return o, "" if o else "ahora mismo no hay ninguna máquina que sirva"


def presupuesto(v: R.Video, actos: list, previa: bool, cada: int, ofertas: list | None = None) -> dict:
    """Lo que falta por pintar, y cuánto tardaría y costaría aquí y en máquinas alquiladas. No alquila nada. El de la previa dice también lo que costará luego el
    final (`luego`): quien quiera, da el permiso de una vez, y el vídeo no se para a preguntar dos veces."""
    cual = "previa" if previa else "final"
    faltan = {a.nombre: len(R._faltan(a, cual, cada)) for a in actos}
    n = sum(faltan.values())
    r = {"cual": cual, "fotogramas": n, "aqui_s": round(sum(faltan[a.nombre] * R.por_fotograma(v, a, cual) for a in actos)), "cuando": round(time.time()),
         "permiso": manos.permiso_video(v.dir.name), "gastado": round(manos.gastado_video(v.dir.name), 2), "puede": False, "por_que": ""}
    if not n:
        return {**r, "por_que": "no falta nada por pintar"}
    q = [(faltan[a.nombre], *pide(v, a, cual)) for a in actos if faltan[a.nombre]]
    pesan = [(a.carpeta / "viaje.blend").stat().st_size if (a.carpeta / "viaje.blend").is_file() else 80e6 for a in actos if faltan[a.nombre]]
    peso = max(pesan) * 0.85 + 6e6 * (len(pesan) - 1)                        # todos juntos, con la gente una sola vez
    llegan = BAJADA_MBS / (v.tam[0] * v.tam[1] * (0.25 if previa else 1) * POR_PUNTO / 1e6)      # los fotogramas por segundo que caben en la conexión de aquí
    trabajo = {"fotogramas": n, "puntos_s": sum(k * p for k, p, _ in q) / n, "fijo_s": sum(k * f for k, _, f in q) / n, "cpu": round(manos.cpu_de_aqui()),
               "sube_gb": round(peso / 1e9, 3), "baja_gb": round(n / llegan * BAJADA_MBS / 1000, 3)}
    hay, r["por_que"] = (ofertas, "") if ofertas else _ofertas(trabajo)
    r["puede"], r["trabajo"] = bool(hay), trabajo
    cuales = hay or [manos.TIPICA] * MAXIMO
    cuantas = cuantas_para(cuales, n, trabajo, llegan)
    usa = cuales[:cuantas]
    dura, lote, pintan = acaba_en(usa, n, trabajo, llegan)
    rondas = math.ceil(n / lote)
    limite = round(min(90.0, (pintan * 2 + max(dura) - pintan) / 60 + 8), 1)      # a los minutos que se corta una máquina: el doble de lo que se espera
    dph = [float(o["dph_total"]) for o in usa]
    r.update(maquinas=cuantas, tarjeta=", ".join(dict.fromkeys(str(o["gpu_name"]) for o in usa)), por_hora=round(sum(dph), 3), minutos=round(max(dura) / 60 * rondas),
             dolares=round(sum(p * t for p, t in zip(dph, dura)) / 3600 * rondas * manos.MARGEN_CUADRILLA, 2))
    # lo que hay que dejarle gastar: lo peor de una ronda (todas hasta el límite, y algo más caras que ahora), encima de lo que se espera de las demás
    por_min, demas = max(dph) * 1.25 / 60 * manos.MARGEN_CUADRILLA * cuantas, r["dolares"] * (rondas - 1) / rondas
    # el permiso se dio a la vista de unos precios que cambian de un minuto a otro (29-12-2026: de 0,06 a 0,07 $ en dos segundos, y volvía a preguntar):
    # si ahora no cabe por poco, se aprieta el límite de tiempo, que lleva de sobra
    if r["permiso"] and max(dura) / 60 * HOLGURA <= (cabe := (r["permiso"] - r["gastado"] - demas) / por_min) < limite:
        limite = math.floor(cabe * 10) / 10
    peor = por_min * limite + demas
    r.update(lote=lote, limite_min=limite, peor=round(peor, 3), hasta=math.ceil((r["gastado"] + peor) * 4) / 4)
    if r["puede"] and manos._reservado_hoy() + peor > manos.TOPE_DIA:
        r.update(puede=False, por_que=f"hoy no cabe en el tope del día de la instalación ({manos.TOPE_DIA:g} $)")
    if previa and r["puede"] and (l := presupuesto(v, actos, False, R.CADA["final"], hay)).get("peor"):
        r["luego"] = {**{k: l[k] for k in ("minutos", "dolares", "maquinas")}, "hasta": math.ceil((r["gastado"] + r["peor"] + l["peor"]) * 4) / 4}
    return r


def dice(r: dict) -> str:
    aqui = f"aquí, {R._largo(r['aqui_s'])}"
    if "maquinas" not in r:
        return f"{r['por_que'] or 'nada que pintar'}"
    fuera = f"en {r['maquinas']} {'máquina alquilada' if r['maquinas'] == 1 else 'máquinas alquiladas'} ({r['tarjeta']}), unos {r['minutos']} min y {r['dolares']:.2f} $"
    return f"{r['fotogramas']} fotogramas por pintar: {aqui}; {fuera}" + ("" if r["puede"] else f" (sin comprobar: {r['por_que']})")


# ------------------------------------------------------------------------------------------------ el reparto

def reparte(faltan: list[tuple[str, int, float]], partes: int) -> list[list[tuple[str, list[int]]]]:
    """Lo que falta [(acto, fotograma, segundos)…], en trozos seguidos que cuesten lo mismo. Cada trozo: [(acto, [fotogramas])…]."""
    total, lleva = sum(s for *_, s in faltan), 0.0
    r: list[list[tuple[str, list[int]]]] = [[] for _ in range(partes)]
    for acto, n, s in faltan:
        suyo = r[min(partes - 1, int((lleva + s / 2) / total * partes))]
        if not suyo or suyo[-1][0] != acto:
            suyo.append((acto, []))
        suyo[-1][1].append(n)
        lleva += s
    return [p for p in r if p]


class Reparto:
    """Quién pinta cada fotograma, mientras se pinta. Cada máquina empieza con su parte, y a la que le queda poco se le pasa el final de lo que le falta a la más
    retrasada, lo justo para que acaben a la vez. Lo primero de cada cola no se toca: cuando la máquina se enterase, ya lo estaría pintando.

    Con un orden fijo para que se ayudaran, siete máquinas pintaron 2.675 fotogramas para un vídeo de 1.738, y tardaron veinte minutos: al final iban todas a por los
    mismos, y cada una tardaba unos segundos en saber lo que habían hecho las otras. Con las mismas y así, serían quince (simulado con sus tiempos, 29-12-2026)."""

    def __init__(self, partes: list, esperado: list[tuple[float, int, float]], pesa: dict[str, float] | None = None) -> None:
        """`partes`: lo de cada una para empezar (`reparte`). `esperado`: de cada una, sus segundos por fotograma, cuántos Blender abre y a los cuántos segundos
        empezará. `pesa` {acto: lo que cuesta uno suyo respecto a los demás}."""
        self.cola = [[(acto, n) for acto, l in p for n in l] for p in partes]
        self.esperado, self.pesa, self.t = esperado, pesa or {}, 0.0
        self.va = [{"trajo": 0, "desde": 0, "en": 0.0, "cuando": e[2]} for e in esperado]      # lo medido: desde cuántos se cuenta, en cuánto tiempo, y cuándo trajo el último
        self.dobles: set[tuple[str, int]] = set()

    def _uno(self, k: int, x: tuple[str, int]) -> float:
        """Lo que tarda esa máquina en ese fotograma: lo medido desde que trajo los primeros o, mientras no haya bastante, lo que se espera de ella."""
        m = self.va[k]
        n = m["trajo"] - m["desde"]
        return (m["en"] / n if n >= 6 and m["en"] else self.esperado[k][0]) * self.pesa.get(x[0], 1.0)

    def mira(self, t: float, hechos: set, medias: dict[int, set], vivas: set[int], trajo: list[int]) -> None:
        """Cómo va todo a los `t` segundos, y a quién le toca qué. `hechos`: los fotogramas que ya están aquí. `medias`: los que tiene empezados cada máquina que ya
        pinta. `vivas`: las que no han acabado ni se han caído. `trajo`: cuántos ha traído cada una."""
        dt, self.t = t - self.t, t
        queda = [[x for x in c if x not in hechos] for c in self.cola]
        cuanto = lambda k: (0.0 if k in medias else max(0.0, self.esperado[k][2] - t)) + sum(self._uno(k, x) for x in queda[k])      # noqa: E731 (segundos)
        falta = []
        for k, q in enumerate(queda):
            m = self.va[k]
            if trajo[k] and not m["trajo"]:
                m["desde"] = trajo[k]
            elif trajo[k] and q:
                m["en"] += dt
            if trajo[k] > m["trajo"] or not q:
                m.update(trajo=trajo[k], cuando=max(t, m["cuando"]))
            falta.append(math.inf if q and (k not in vivas or t - m["cuando"] > CALLA_S) else cuanto(k))
        acaban = sorted((k for k in medias if k in vivas and falta[k] < SE_ENTERA_S + ABRE_S), key=falta.__getitem__)
        for k in acaban:
            for v in sorted((v for v, q in enumerate(queda) if q and v != k), key=lambda v: -falta[v]):
                if falta[v] == math.inf:
                    da = queda[v][-math.ceil(len(queda[v]) / len(acaban)):]
                else:
                    r = self._uno(v, queda[v][-1])
                    cabeza = math.ceil(SE_ENTERA_S / r) + self.esperado[v][1] if v in medias or self.esperado[v][2] - t < SE_ENTERA_S else 0
                    libres = [x for x in queda[v] if x not in medias.get(v, ())][cabeza:]
                    n = min(len(libres), int((falta[v] - falta[k] - ABRE_S) / (r + self._uno(k, queda[v][-1]))))
                    da = libres[-n:] if n > 0 else []
                if da:
                    suyos = set(da)
                    self.cola[v], queda[v] = [x for x in self.cola[v] if x not in suyos], [x for x in queda[v] if x not in suyos]
                    break
            else:
                # ya no hay nada que repartir. Si a alguna le queda para más de lo que tardaría esta, lo último suyo lo pintan las dos, y vale el que llegue antes
                da, v = [], max((v for v, q in enumerate(queda) if q and v != k), key=falta.__getitem__, default=None)
                if v is not None and not queda[k]:
                    da = [x for x in queda[v] if x not in self.dobles][-self.esperado[k][1]:]
                    if da and falta[v] <= ABRE_S + len(da) * self._uno(k, da[0]):
                        da = []
                    self.dobles.update(da)
            if da:
                self.cola[k] += da
                queda[k] += da
                falta[k] = cuanto(k)
                if falta[v] < math.inf:
                    falta[v] = cuanto(v)

    def dice(self, k: int, hechos: set) -> str:
        """Su cola, como la lee la receta de la máquina: «<acto> 1,2,3», un trozo por línea. Al estar todo, que acabe."""
        if all(x in hechos for c in self.cola for x in c):
            return "fin\n"
        l: list[tuple[str, list[int]]] = []
        for acto, n in self.cola[k]:
            if (acto, n) not in hechos:
                if not l or l[-1][0] != acto:
                    l.append((acto, []))
                l[-1][1].append(n)
        return "".join(f"{acto} {','.join(map(str, q))}\n" for acto, q in l)


def _viaje(a: R.Acto) -> Path:
    """La copia ligera del acto, la de este montaje."""
    f, m = a.carpeta / "viaje.blend", a.montado()
    if not f.is_file() or (R._json(a.carpeta / "viaje.json") or {}).get("sello") != m["sello"]:
        f.unlink(missing_ok=True)
        rc = taller.corre("viaje.py", f, blend=a.carpeta / m["blend"], registro=a.carpeta / "viaje.log")
        if rc or not f.is_file():
            raise R.Mal(f"{a.nombre}: no se ha podido preparar para que viaje. {R._por_que(a.carpeta / 'viaje.log')}")
        R._escribe(a.carpeta / "viaje.json", {"sello": m["sello"], "roce": bool(re.search(r"^VIAJE .* roce$", _lee_texto(a.carpeta / "viaje.log"), re.M))})
    return f


def _juntos(v: R.Video, actos: list) -> Path:
    """Esos actos en un solo paquete, con lo que se repite una sola vez."""
    copias, f, g = {a.nombre: _viaje(a) for a in actos}, v.sale / "actos.tar.zst", v.sale / "actos.json"
    sellos = {a.nombre: a.montado()["sello"] for a in actos}
    if not f.is_file() or R._json(g) != sellos:
        f.unlink(missing_ok=True)
        rc = taller.corre("viaje.py", "--junta", f, *(f"{acto}={c}" for acto, c in copias.items()), registro=v.sale / "actos.log")
        if rc or not f.is_file():
            f.unlink(missing_ok=True)
            raise R.Mal(f"no se han podido juntar los actos para que viajen. {R._por_que(v.sale / 'actos.log')}")
        R._escribe(g, sellos)
    return f


def _mini(f: Path) -> np.ndarray:
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-vf", "scale=54:54:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, stdin=subprocess.DEVNULL)
    return np.frombuffer(r.stdout, np.uint8).astype(float)


def distancia(a: Path, b: Path) -> float:
    """Lo que se diferencian dos imágenes vistas en miniatura, de 0 a 255."""
    x, y = _mini(a), _mini(b)
    return float(np.abs(x - y).mean()) if x.size and x.size == y.size else 255.0


class _Controles(threading.Thread):
    """El primer fotograma de cada trozo, pintado aquí en pequeño, para compararlo con el que mande su máquina. Aparte: mientras, las máquinas arrancan."""

    def __init__(self, v: R.Video, partes: list) -> None:
        super().__init__(daemon=True)
        self.v, self.mal, self.para, self.son = v, None, threading.Event(), {}
        for p in partes:
            for acto, l in p:
                self.son.setdefault(acto, []).append(l[0])
        self.start()

    def _sigue(self, *_) -> None:
        if self.para.is_set():
            raise InterruptedError("ya no hace falta")

    def run(self) -> None:
        try:
            for a in self.v.actos:
                if l := self.son.get(a.nombre):
                    self._sigue()
                    R.rueda(self.v, a, "control", ["--fotos", ",".join(map(str, l)), "--previa", "--ancho", 270, "--muestras", 16, "--umbral", 0.2], self._sigue)
        except InterruptedError:
            pass
        except Exception as e:  # noqa: BLE001 (el que mira cómo van lo cuenta)
            self.mal = e

    def foto(self, acto: str, n: int) -> Path | None:
        """La de aquí, si ya está."""
        if self.mal:
            raise self.mal
        f = next(a for a in self.v.actos if a.nombre == acto).carpeta / "control" / f"f{n:04d}.png"
        return None if self.is_alive() or not f.is_file() else f

    def suelta(self) -> None:
        self.para.set()
        self.join(60)


# ------------------------------------------------------------------------------------------------ pintar

def _suelta(procesos: list[subprocess.Popen]) -> None:
    """Que cada una pare y destruya su máquina. En Windows no se les puede pedir: se cortan, y `limpiar` destruye lo que dejan."""
    vivos = [p for p in procesos if p.poll() is None]
    for p in vivos:
        p.terminate()
    for p in vivos:
        try:
            p.wait(timeout=90)
        except subprocess.TimeoutExpired:
            p.kill()
    if vivos and os.name == "nt":
        manos.limpiar()


def pinta(v: R.Video, actos: list, previa: bool, cada: int) -> bool:
    """Los fotogramas que falten de esos actos, en máquinas alquiladas. False si a mitad han dicho que se siga pintando aquí."""
    cual, tam = "previa" if previa else "final", [2 * round(x / 4) for x in v.tam] if previa else v.tam
    total = sum(len(range(1, a.n + 1, cada)) for a in actos)
    sin_avance = 0
    for ronda in range(1, 9):
        b = presupuesto(v, actos, previa, cada)
        if not b["fotogramas"]:
            break
        pone = lambda **q: R._escribe(v.sale / "presupuesto.json", {**b, **q})      # noqa: E731
        if not b["puede"]:
            raise R.Mal(f"no se puede pintar en máquinas alquiladas: {b['por_que']}")
        if manos._sin_permiso(f"render-{v.dir.name}", b["peor"]):
            pone(pide=True)
            raise SinPermiso(f"PERMISO: pintar {'la previa' if previa else 'el vídeo final'} en máquinas alquiladas costaría unos {b['dolares']:.2f} $ (hasta {b['hasta'] - b['gastado']:.2f} $ si algo "
                             f"se tuerce) y unos {b['minutos']} min; aquí, {R._largo(b['aqui_s'])}. Lo decide quien encargó el vídeo, en su ficha del panel")
        pone(pide=False)
        # quién pinta qué
        por = {a.nombre: a for a in actos}
        s_de = {a.nombre: manos.segundos_en(manos.TIPICA, {**b["trabajo"], **dict(zip(("puntos_s", "fijo_s"), pide(v, a, cual)))}) for a in actos}
        faltan = [(a.nombre, n, s_de[a.nombre]) for a in actos for n in R._faltan(a, cual, cada)]
        partes = reparte(faltan[:b["lote"]], b["maquinas"])
        media = sum(s for *_, s in faltan) / len(faltan)
        for a in actos:                                      # lo de otro montaje, fuera: lo nuevo no se puede mezclar con ello
            if not R._pintados(a, cual):
                shutil.rmtree(a.carpeta / cual, ignore_errors=True)
        print(f"  {dice(b)}" + (f" (ronda {ronda})" if ronda > 1 else ""), flush=True)
        van = [a for a in actos if any(a.nombre == acto for p in partes for acto, _ in p)]
        paquete = _juntos(v, van)
        roces = {a.nombre for a in van if (R._json(a.carpeta / "viaje.json") or {}).get("roce")}
        sellos = {a.nombre: a.montado()["sello"] for a in van}
        con = {a.nombre: ["--huella", sellos[a.nombre], *(["--previa"] if previa else R._calidad(a))] for a in van}
        calienta = sorted({e + ",roce" * (acto in roces) for acto in con for e in (["nada"] if previa else ["estela", "nada"])})
        hay = _ofertas(b["trabajo"])[0]                      # las de ahora: preparar los actos lleva un rato
        sitio = v.sale / "maquinas" / f"{cual}-{time.strftime('%m%d-%H%M%S')}"
        antes, t0 = {(a.nombre, n) for a in actos for n in R._pintados(a, cual)}, time.monotonic()
        procesos, tandas, control = [], [], _Controles(v, partes)
        van_a = [hay[k] if k < len(hay) else manos.TIPICA for k in range(len(partes))]
        reparto = Reparto(partes, [(manos.segundos_en(o, b["trabajo"]) or 5.0, manos.cuantos_blender(o), empieza_en(o, b["trabajo"]["sube_gb"], len(partes))) for o in van_a], {x: s / media for x, s in s_de.items()})
        try:
            for k, p in enumerate(partes):
                tanda = {"video": v.dir.name, "previa": previa, "salida": str(sitio / str(k)), "max_min": b["limite_min"], "a_la_vez": len(partes), "cual": k, "tam": tam,
                         "trabajo": {**b["trabajo"], "fotogramas": sum(len(l) for _, l in p)}, "huellas": sellos,
                         "ofertas": hay[k::len(partes)][:4],
                         "viajan": {"kit/rueda.py": str(taller.ESTUDIO / "rueda.py"), "actos.tar.zst": str(paquete)},
                         "tareas": list(con.items()), "calienta": calienta, "adonde": {a.nombre: str(a.carpeta / cual) for a in van}}
                f = sitio / str(k) / "tanda.json"
                R._escribe(f, tanda)
                (f.parent / "cola.txt").write_text(reparto.dice(k, set()), encoding="utf-8", newline="\n")
                tandas.append(tanda)
                with (f.parent / "proceso.log").open("w", encoding="utf-8") as log:
                    procesos.append(subprocess.Popen([sys.executable, str(Path(manos.__file__).resolve()), "pinta", str(f)], stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL))
            seguimos = _vigila(v, actos, cual, cada, total, antes, partes, tandas, procesos, control, reparto)
        finally:
            _suelta(procesos)
            control.suelta()
            (v.sale / "marcha.json").unlink(missing_ok=True)
        ahora = {(a.nombre, n) for a in actos for n in R._pintados(a, cual)}
        _aprende(tandas, b["trabajo"])
        for a in actos:
            if any(x == a.nombre for x, _ in ahora - antes):
                R._a_la_memoria(a, cual, [])
        gastado = sum(float((R._json(Path(t["salida"]) / "resultado.json") or {}).get("coste") or 0) for t in tandas) * manos.MARGEN_CUADRILLA
        print(f"  ronda {ronda}: {len(ahora - antes)} fotogramas en {R._largo(time.monotonic() - t0)}, unos {gastado:.2f} $ · {_por_maquina(tandas)}", flush=True)
        if not seguimos:
            print("  se sigue pintando aquí", flush=True)
            return False
        sin_avance = 0 if ahora - antes else sin_avance + 1
        if sin_avance >= 2:
            raise R.Mal("las máquinas alquiladas no han pintado nada en dos intentos. Lo que dijo cada una, en " + str(sitio) + ". " + _cola(tandas))
    if quedan := sum(len(R._faltan(a, cual, cada)) for a in actos):
        raise R.Mal(f"faltan {quedan} fotogramas después de varias rondas: vuelve a lanzarlo y sigue por donde iba")
    (v.sale / "presupuesto.json").unlink(missing_ok=True)
    return True


def _traidos(tanda: dict) -> list[tuple[str, int]]:
    """Lo que ha pintado esa máquina, por orden de llegada."""
    return [(x.split("/")[0], int(x[-8:-4])) for x in _lee_texto(Path(tanda["salida"]) / "traidos.txt").split()]


def _a_medias(tanda: dict) -> set[tuple[str, int]] | None:
    """Los que tiene empezados. None: aún no pinta."""
    l = R._json(Path(tanda["salida"]) / "medias.json")
    return {(x.split("/")[0], int(x[-8:-4])) for x in l} if isinstance(l, list) else None


def _vigila(v: R.Video, actos: list, cual: str, cada: int, total: int, antes: set, partes: list, tandas: list, procesos: list, control: _Controles, reparto: Reparto) -> bool:
    """Mientras pintan: reparte lo que queda, cuenta cómo va, compara el primer fotograma de cada una y mira si han cambiado de idea. False si se vuelve a pintar aquí."""
    t0, dicho, sin_mirar = time.monotonic(), 0.0, {(acto, l[0]) for p in partes for acto, l in p}
    por, primero, acabado, buenas = {a.nombre: a for a in actos}, 0.0, 0.0, dict(enumerate(tandas))
    esperan, dice = {(acto, n) for p in partes for acto, l in p for n in l}, [""] * len(tandas)
    while any(p.poll() is None for p in procesos) or any(x in sin_mirar for t in buenas.values() for x in _traidos(t)):
        for k, t in list(buenas.items()):
            for acto, n in [x for x in _traidos(t) if x in sin_mirar]:
                f, aqui = por[acto].carpeta / cual / f"f{n:04d}.png", control.foto(acto, n)
                if not aqui or not f.is_file():
                    continue
                sin_mirar.discard((acto, n))
                if (d := distancia(f, aqui)) > DISTINTO:
                    print(f"  ✗ la máquina {k + 1} pinta «{acto}» distinto que aquí (diferencia de {d:.0f} sobre 255 en el fotograma {n}): se para, y lo suyo se rehace", flush=True)
                    _suelta([procesos[k]])
                    for a, x in _traidos(t):
                        (por[a].carpeta / cual / f"f{x:04d}.png").unlink(missing_ok=True)
                    m = (R._json(Path(t["salida"]) / "resultado.json") or {}).get("maquina") or {}
                    m.get("machine_id") and manos._apunta_mala(m, 24 * 7, anfitrion=False)
                    del buenas[k]
                    break
        estan = {(a.nombre, n) for a in actos for n in R._pintados(a, cual)}
        reparto.mira(time.monotonic() - t0, estan, {k: m for k, t in enumerate(tandas) if (m := _a_medias(t)) is not None}, {k for k, p in enumerate(procesos) if p.poll() is None},
                     [len(_traidos(t)) for t in tandas])
        for k, t in enumerate(tandas):
            if (x := reparto.dice(k, estan)) != dice[k]:
                f = Path(t["salida"]) / "cola.txt"
                medio = f.with_suffix(".medio")
                medio.write_text(x, encoding="utf-8", newline="\n")
                try:
                    os.replace(medio, f)
                    dice[k] = x
                except PermissionError:                      # (en Windows, si justo la están leyendo: a la siguiente)
                    pass
        hechos = total - sum(len(R._faltan(a, cual, cada)) for a in actos)
        if not sin_mirar and esperan <= estan:                         # está todo: unos segundos para que cierren solas
            acabado = acabado or time.monotonic()
            if time.monotonic() - acabado > ESPERA_S:
                return True
        nuevos, va = hechos - len(antes), time.monotonic() - t0
        primero = primero or (va if nuevos else 0.0)
        ritmo = nuevos / max(1.0, va - primero) if nuevos > 8 and va > primero + 20 else 0.0
        falta_s = (total - hechos) / ritmo if ritmo else None
        vivas = sum(p.poll() is None for p in procesos)
        R._escribe(v.sale / "marcha.json", {"cual": cual, "hechos": hechos, "total": total, "falta_s": round(falta_s) if falta_s is not None else None, "maquinas": vivas, "cuando": round(time.time())})
        if time.monotonic() - dicho > 60:
            dicho = time.monotonic()
            print(f"  en {vivas} {'máquina' if vivas == 1 else 'máquinas'}: {hechos} de {total} fotogramas" + (f" · faltan {R._largo(falta_s)}" if falta_s is not None else ""), flush=True)
        if donde(v) != "maquinas":
            return False
        time.sleep(PASO_S)
    return True


def _pintado(tanda: dict) -> tuple[int, float]:
    """Cuántos fotogramas pintó esa máquina y en cuántos segundos, según ella. (0, 0) si no llegó a decirlo."""
    m = re.findall(r"^pintar \((\d+) fotogramas\) (\d+)s", _lee_texto(Path(tanda["salida"]) / "tiempos.txt"), re.M)
    return (int(m[-1][0]), float(m[-1][1])) if m else (0, 0.0)


def _por_maquina(tandas: list) -> str:
    """Lo que ha hecho cada una, para el registro: su tarjeta, sus fotogramas y a cuánto le ha salido cada uno."""
    l = []
    for t in tandas:
        m, (n, s) = (R._json(Path(t["salida"]) / "resultado.json") or {}).get("maquina") or {}, _pintado(t)
        l.append(f"{m.get('gpu_name') or 'ninguna'}: {len(_traidos(t))}" + (f" a {s / n:.1f} s" if n else ""))
    return "; ".join(l)


def _aprende(tandas: list, trabajo: dict) -> None:
    """Lo que tardó de verdad cada máquina, para la próxima estimación."""
    for t in tandas:
        m, (n, s) = (R._json(Path(t["salida"]) / "resultado.json") or {}).get("maquina") or {}, _pintado(t)
        if n >= 20 and s and (esperado := manos.segundos_en(m, trabajo, aprendido=False)):
            manos.aprende_maquina(m.get("cpu_name"), s / n, esperado)


def _lee_texto(f: Path) -> str:
    try:
        return f.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _cola(tandas: list) -> str:
    l = [x for t in tandas for x in _lee_texto(Path(t["salida"]) / "proceso.log").splitlines() if x.strip()]
    return l[-1][:300] if l else ""
