"""Lo que la fábrica aprende de sus vídeos (plan de trabajo, F3): medidas, lecciones y una biblioteca de piezas que salieron
bien. No se reentrena ningún modelo: se apunta lo que pasó, se sacan lecciones, se reutiliza lo bueno y se mide si ahorra.

    python herramientas/aprendizaje.py lecciones [videos/<nombre>]     las lecciones activas (las que valen para ese vídeo)
    python herramientas/aprendizaje.py buscar [palabra]                 la biblioteca: platós, actos y repartos que pasaron la crítica
    python herramientas/aprendizaje.py copiar <id> videos/<nombre>      una pieza de la biblioteca, a la escena de ese vídeo
    python herramientas/aprendizaje.py origenes [pieza]                 de dónde viene la forma de cada pieza del decorado 3D
    python herramientas/aprendizaje.py elimina <id> [<id>…]             una lección, una pieza o algo que se pide al motor, para siempre (lo decide el dueño)
    python herramientas/aprendizaje.py medir videos/<nombre>            la fila de medidas de un vídeo terminado (la escribe la fábrica)
    python herramientas/aprendizaje.py registrar videos/<nombre>        lo que propuso el analista, a las lecciones (lo hace la fábrica)

Todo vive en `<datos del panel>/aprendizaje/` (NOCTURNO_DATOS, o panel/datos): es de esta instalación, no del repositorio.
    metricas.jsonl        una fila por vídeo terminado: modelo, esfuerzo, estilo, voces, minutos por parte, coste, críticas
    lecciones.json        {"analizados": n, "lecciones": [...]}  cada una: id, texto, cuando, evidencia, estado, veces, videos
    usos.jsonl            qué lecciones se le dieron a cada vídeo (para saber cuáles se usan y cuáles caducan)
    propuestas/<v>.json   lo que dejó el analista de cada vídeo (docs: .claude/agents/analista.md)
    biblioteca/<id>/      cada pieza guardada, con su ficha.json y su foto
    motor.json            lo que los vídeos piden al motor y no sabe hacer, con las veces y los estilos que lo piden
    eliminados.jsonl      lo que eliminó el dueño: una lección o una pieza de aquí no vuelve, aunque el analista la proponga otra vez

El ciclo de una lección (lo decidido por el dueño, 27-12-2026): nace «propuesta»; en los 10 primeros vídeos analizados
solo la activa el dueño desde el panel; después se activa sola al confirmarse en 2 vídeos. Se retira sola si se le echa la
culpa de un vídeo peor en 2 vídeos, y caduca si en 10 vídeos nadie la confirma ni se le da a ninguno. Nunca manda sobre CLAUDE.md, la biblia ni
la verdad de los hechos: el director lo sabe (skill `aprendizaje`).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys
import time
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
VIDEOS = RAIZ / "videos"
MANUAL_HASTA = 10          # los primeros vídeos analizados: las lecciones solo las activa el dueño
CONFIRMA = 2               # vídeos que confirman una lección para que se active sola
CULPAS = 2                 # vídeos peores por su culpa para que se retire sola
CADUCA = 10                # vídeos sin confirmarla para que caduque
MAX_CARTA = 15             # lecciones como mucho en la carta del director (más contexto también cuesta)
MAX_PALABRAS = 1500
ESTADOS = ("propuesta", "activa", "retirada", "caducada")


def carpeta() -> Path:
    base = Path(os.environ.get("NOCTURNO_DATOS") or RAIZ / "panel" / "datos")
    c = base / "aprendizaje"
    c.mkdir(parents=True, exist_ok=True)
    return c


def _lee(ruta: Path, defecto):
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return defecto


def _escribe(ruta: Path, datos) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(ruta.suffix + ".tmp")
    tmp.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, ruta)


def _apunta(ruta: Path, fila: dict) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("a", encoding="utf-8") as f:
        f.write(json.dumps(fila, ensure_ascii=False) + "\n")


def _filas(ruta: Path) -> list[dict]:
    if not ruta.is_file():
        return []
    salida = []
    for linea in ruta.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            salida.append(json.loads(linea))
        except ValueError:
            pass
    return salida


def _norma(s: str) -> str:
    s = unicodedata.normalize("NFD", str(s or "")).encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def _encargo(video: Path) -> dict:
    return _lee(video / "encargo.json", {}) or {}


# ------------------------------------------------------------------------------------------------ medidas

def medidas(video: Path) -> dict:
    """La fila de medidas de un vídeo, de lo que ya hay en su carpeta y en el progreso del panel. Los minutos por parte son
    los del panel (panel/videos.py, PARTES); el coste de Claude, lo que dijo el CLI de cada sesión («precio de API»: sirve
    para comparar vídeos entre sí, no es lo que se paga con suscripción)."""
    e = _encargo(video)
    ses = _filas(video / "sesiones.jsonl")
    voz = _lee(video / "voz" / "voz.json", {}) or {}
    criticas = {}
    for f in sorted(video.glob("critica*.json")):
        c = _lee(f, {}) or {}
        notas = c.get("notas") if isinstance(c.get("notas"), dict) else {}
        nums = [float(v) for v in notas.values() if isinstance(v, (int, float))]
        criticas[f.stem] = {"veredicto": c.get("veredicto"), "nota": round(sum(nums) / len(nums), 2) if nums else None}
    prog = _lee(Path(os.environ.get("NOCTURNO_DATOS") or RAIZ / "panel" / "datos") / "progreso" / f"{video.name}.json", {}) or {}
    # el libro de manos.py (lo que costó cada máquina alquilada; MANOS_CASA, como allí): render-<v>, previa-<v>, fotos-<v>
    libro = _filas(Path(os.environ.get("MANOS_CASA") or Path.home() / ".fabrica-shorts") / "manos-gasto.jsonl")
    vast = sum(float(f.get("coste") or 0) for f in libro
               if re.fullmatch(rf"(render|previa|fotos)-{re.escape(video.name)}", str(f.get("trabajo") or "")))
    notas = [c["nota"] for c in criticas.values() if c["nota"] is not None]
    v = e.get("voces") if isinstance(e.get("voces"), dict) else {}
    return {
        "video": video.name, "fecha": time.strftime("%Y-%m-%d %H:%M"), "modelo": e.get("modelo"), "esfuerzo": e.get("esfuerzo") or "high",
        "estilo": e.get("estilo") or "2d", "modo_voces": v.get("modo") or "narrador", "idioma": e.get("idioma"), "nicho": e.get("nicho") or "",
        "contenido": (e.get("contenido") or {}).get("tipo") if isinstance(e.get("contenido"), dict) else "historia",
        "sesiones": len(ses), "minutos": round(sum(float(f.get("minutos") or 0) for f in ses), 1),
        "api_usd": round(sum(float(f.get("coste_api_usd") or 0) for f in ses), 2),
        "partes": {k: round(float(x), 1) for k, x in (prog.get("duraciones") or {}).items() if isinstance(x, (int, float))},
        "caracteres": int(voz.get("caracteres") or 0), "vast_usd": round(vast, 3),
        "criticas": criticas, "nota": round(sum(notas) / len(notas), 2) if notas else None,
        "lecciones": usos_de(video.name),
    }


def mide(video: Path) -> dict:
    """Apunta (una sola vez por vídeo; la última manda) la fila de medidas de un vídeo terminado."""
    fila = medidas(video)
    ruta = carpeta() / "metricas.jsonl"
    resto = [f for f in _filas(ruta) if f.get("video") != video.name]
    ruta.write_text("".join(json.dumps(f, ensure_ascii=False) + "\n" for f in [*resto, fila]), encoding="utf-8")
    return fila


def metricas() -> list[dict]:
    return _filas(carpeta() / "metricas.jsonl")


def por_estilo() -> dict:
    """{estilo: {videos, minutos}}: cuántos vídeos medidos hay de cada estilo y la mediana de lo que tardaron."""
    por: dict[str, list] = {}
    for f in metricas():
        if f.get("minutos"):
            por.setdefault(f.get("estilo") or "2d", []).append(f["minutos"])
    return {k: {"videos": len(x), "minutos": sorted(x)[len(x) // 2]} for k, x in por.items()}


def tendencia(filas: list[dict] | None = None) -> dict:
    """La línea base (mediana de los 5 primeros vídeos medidos) contra lo de ahora (mediana de los 5 últimos), en minutos, en
    coste de API y en la nota de la crítica (si la tienen), por modelo. Con menos de 6 vídeos de un modelo no se compara (sería ruido)."""
    filas = filas if filas is not None else metricas()
    med = lambda x: sorted(x)[len(x) // 2] if x else None
    salida = {}
    por: dict[str, list] = {}
    for f in filas:
        por.setdefault(f.get("modelo") or "?", []).append(f)
    for m, fs in por.items():
        if len(fs) < 6:
            salida[m] = {"videos": len(fs)}
            continue
        base, ahora = fs[:5], fs[-5:]
        salida[m] = {"videos": len(fs)}
        for k in ("minutos", "api_usd"):
            a, b = med([f.get(k) or 0 for f in base]), med([f.get(k) or 0 for f in ahora])
            salida[m][k] = {"base": a, "ahora": b, "cambio": round((b - a) / a * 100, 1) if a else None}
        a, b = (med([f["nota"] for f in x if isinstance(f.get("nota"), (int, float))]) for x in (base, ahora))
        if a and b:                            # ahorrar sacando vídeos peores no es ahorrar
            salida[m]["nota"] = {"base": a, "ahora": b, "cambio": round((b - a) / a * 100, 1)}
    return salida


# ------------------------------------------------------------------------------------------------ lecciones

def lecciones() -> dict:
    d = _lee(carpeta() / "lecciones.json", None)
    if not isinstance(d, dict) or not isinstance(d.get("lecciones"), list):
        d = {"analizados": 0, "videos": [], "lecciones": []}
    d.setdefault("videos", [])
    return d


def _guarda(d: dict) -> None:
    _escribe(carpeta() / "lecciones.json", d)


def _id(texto: str) -> str:
    return "l-" + hashlib.sha1(_norma(texto).encode("utf-8")).hexdigest()[:8]


def manual(d: dict | None = None) -> bool:
    """Si las lecciones todavía solo las activa el dueño (los primeros vídeos analizados)."""
    return (d or lecciones())["analizados"] < MANUAL_HASTA


def _limpia_cuando(c) -> dict:
    c = c if isinstance(c, dict) else {}
    salida = {}
    if isinstance(c.get("puerta"), int) and 1 <= c["puerta"] <= 8:
        salida["puerta"] = c["puerta"]
    for k in ("estilo", "nicho", "idioma", "modo_voces", "contenido"):
        if isinstance(c.get(k), str) and c[k].strip():
            salida[k] = c[k].strip()[:60]
    return salida


def registra(video: str, propuesta: dict) -> dict:
    """Lo que propuso el analista de un vídeo, a las lecciones, la biblioteca y lo que se pide al motor. Devuelve qué cambió."""
    d = lecciones()
    nuevo_video = video not in d["videos"]
    if nuevo_video:
        d["videos"].append(video)
        d["analizados"] = len(d["videos"])
    por_id = {x["id"]: x for x in d["lecciones"]}
    cambios = {"nuevas": [], "confirmadas": [], "activadas": [], "retiradas": [], "caducadas": []}
    fuera = {x["id"] for x in eliminados("leccion")}
    for p in (propuesta.get("lecciones") or [])[:12]:
        if not isinstance(p, dict):
            continue
        texto = re.sub(r"\s+", " ", str(p.get("texto") or "")).strip()[:400]
        confirma = p.get("confirma") if p.get("confirma") in por_id else None
        if confirma or (texto and _id(texto) in por_id):
            x = por_id[confirma or _id(texto)]
            if video not in x["videos"]:
                x["videos"].append(video)
                x["veces"] = len(x["videos"])
                x["ultimo"] = d["analizados"]
                cambios["confirmadas"].append(x["id"])
            continue
        if len(texto) < 15 or _id(texto) in fuera:
            continue
        x = {"id": _id(texto), "texto": texto, "cuando": _limpia_cuando(p.get("cuando")), "evidencia": str(p.get("evidencia") or "")[:400],
             "ahorro_min": p.get("ahorro_min") if isinstance(p.get("ahorro_min"), (int, float)) else None,
             "estado": "propuesta", "veces": 1, "videos": [video], "culpas": [], "creado": time.strftime("%Y-%m-%d"),
             "ultimo": d["analizados"]}
        d["lecciones"].append(x)
        por_id[x["id"]] = x
        cambios["nuevas"].append(x["id"])
    for i in propuesta.get("empeora") or []:
        x = por_id.get(i)
        if x and video not in x["culpas"]:
            x["culpas"].append(video)
            if len(x["culpas"]) >= CULPAS and x["estado"] in ("activa", "propuesta"):
                x["estado"], x["motivo"] = "retirada", f"sus vídeos salieron peor en la crítica ({', '.join(x['culpas'])})"
                cambios["retiradas"].append(x["id"])
    for x in d["lecciones"]:
        if x["estado"] == "propuesta" and not manual(d) and x["veces"] >= CONFIRMA:
            x["estado"], x["motivo"] = "activa", f"confirmada en {x['veces']} vídeos"
            x["ultimo"] = d["analizados"]           # activa desde ahora: su plazo para caducar empieza aquí
            cambios["activadas"].append(x["id"])
        elif x["estado"] in ("activa", "propuesta") and d["analizados"] - int(x.get("ultimo") or 0) >= CADUCA:
            x["estado"], x["motivo"] = "caducada", f"nadie la confirmó en {CADUCA} vídeos"
            cambios["caducadas"].append(x["id"])
    _guarda(d)
    _motor(propuesta.get("motor") or [], _encargo(VIDEOS / video).get("estilo") or "")
    cambios["biblioteca"] = guarda_piezas(video, propuesta.get("biblioteca") or [])
    return cambios


def decide(lid: str, accion: str) -> dict:
    """Lo que decide el dueño desde el panel: aprobar (activar), retirar o volver a proponer una lección."""
    d = lecciones()
    x = next((y for y in d["lecciones"] if y["id"] == lid), None)
    if not x:
        raise KeyError("Esa lección no existe")
    if accion == "aprobar":
        x["estado"], x["motivo"] = "activa", "la aprobó el dueño"
        x["ultimo"] = d["analizados"]
    elif accion == "retirar":
        x["estado"], x["motivo"] = "retirada", "la retiró el dueño"
    elif accion == "proponer":
        x["estado"], x["motivo"], x["culpas"] = "propuesta", "vuelta a proponer por el dueño", []
        x["ultimo"] = d["analizados"]
    else:
        raise ValueError("aprobar, retirar o proponer")
    _guarda(d)
    return x


def eliminados(que: str) -> list[dict]:
    """Lo que eliminó el dueño: [{que, id, dice, fecha}], de lo más antiguo a lo último."""
    return [f for f in _filas(carpeta() / "eliminados.jsonl") if f.get("que") == que]


def elimina(que: str, ids: list[str]) -> int:
    """Borra lecciones, piezas de la biblioteca («pieza») o cosas que se piden al motor. Para siempre, y todo o nada: si un id no está, no se toca
    ninguno. Una lección o una pieza eliminada no vuelve a entrar. Lo que se pide al motor, sí: si otro vídeo lo necesita, hay que saberlo."""
    ids = list(dict.fromkeys(str(i) for i in ids))
    hay = {"leccion": lambda: {x["id"]: x["texto"] for x in lecciones()["lecciones"]}, "pieza": lambda: {x["id"]: x["nombre"] for x in biblioteca()},
           "motor": lambda: {x["id"]: x["pide"] for x in motor()}}
    if que not in hay:
        raise ValueError("se elimina una leccion, una pieza o algo del motor")
    dice = hay[que]()
    if not ids or any(i not in dice for i in ids):
        raise KeyError("Eso ya no está" if ids else "No has elegido nada")
    if que == "leccion":
        d = lecciones()
        d["lecciones"] = [x for x in d["lecciones"] if x["id"] not in ids]
        _guarda(d)
    elif que == "pieza":
        for i in ids:                          # el id es el de una ficha que está ahí, no una ruta que venga de fuera
            shutil.rmtree(carpeta() / "biblioteca" / i)
    else:
        d = _lee(carpeta() / "motor.json", {}) or {}
        _escribe(carpeta() / "motor.json", {k: x for k, x in d.items() if _id_motor(k) not in ids})
    for i in ids:
        _apunta(carpeta() / "eliminados.jsonl", {"que": que, "id": i, "dice": dice[i], "fecha": time.strftime("%Y-%m-%d %H:%M")})
    return len(ids)


def _vale(x: dict, e: dict) -> bool:
    c = x.get("cuando") or {}
    v = e.get("voces") if isinstance(e.get("voces"), dict) else {}
    tipo = (e.get("contenido") or {}).get("tipo") if isinstance(e.get("contenido"), dict) else "historia"
    if c.get("estilo") and c["estilo"] != (e.get("estilo") or "2d"):
        return False
    if c.get("idioma") and not str(e.get("idioma") or "").startswith(c["idioma"]):
        return False
    if c.get("modo_voces") and c["modo_voces"] != (v.get("modo") or "narrador"):
        return False
    if c.get("contenido") and c["contenido"] != (tipo or "historia"):
        return False
    if c.get("nicho") and _norma(c["nicho"]) not in _norma(e.get("nicho") or "") and _norma(e.get("nicho") or "") not in _norma(c["nicho"]):
        return False
    return True


def para_video(e: dict) -> list[dict]:
    """Las lecciones activas que valen para ese encargo: las más confirmadas primero, hasta MAX_CARTA y MAX_PALABRAS."""
    activas = sorted((x for x in lecciones()["lecciones"] if x["estado"] == "activa" and _vale(x, e)),
                     key=lambda x: (-x["veces"], x.get("cuando", {}).get("puerta") or 9))
    salida, palabras = [], 0
    for x in activas:
        n = len(x["texto"].split())
        if len(salida) >= MAX_CARTA or palabras + n > MAX_PALABRAS:
            break
        salida.append(x)
        palabras += n
    return salida


def usa(video: str, ids: list[str]) -> None:
    """Apunta qué lecciones se le dieron a un vídeo (una vez: la primera carta)."""
    if not ids or any(f.get("video") == video for f in _filas(carpeta() / "usos.jsonl")):
        return
    _apunta(carpeta() / "usos.jsonl", {"video": video, "lecciones": ids, "fecha": time.strftime("%Y-%m-%d %H:%M")})
    d = lecciones()                          # una lección que se usa no caduca: su plazo vuelve a empezar
    for x in d["lecciones"]:
        if x["id"] in ids:
            x["ultimo"] = d["analizados"]
    _guarda(d)


def usos_de(video: str) -> list[str]:
    return next((f.get("lecciones") or [] for f in _filas(carpeta() / "usos.jsonl") if f.get("video") == video), [])


def para_carta(e: dict) -> tuple[list[str], list[str]]:
    """(las líneas de «Lo aprendido» para la carta del director, los ids de las lecciones). Vacío si no hay nada."""
    ls = para_video(e)
    piezas = buscar(e.get("nicho") or "", limite=6) if e.get("nicho") else []
    if not ls and not piezas:
        return [], []
    lineas = ["**Lo aprendido en los vídeos anteriores** (skill `aprendizaje`): atajos que ya funcionaron aquí. No mandan sobre "
              "la biblia, `CLAUDE.md` ni la verdad de los hechos; si alguno choca con ellos, no lo sigas y dilo en el informe."]
    for x in ls:
        c = x.get("cuando") or {}
        donde = " · ".join(str(v) for v in ([f"puerta {c['puerta']}"] if c.get("puerta") else []) +
                           [c[k] for k in ("estilo", "nicho", "idioma", "modo_voces") if c.get(k)])
        lineas.append(f"- `{x['id']}`{f' [{donde}]' if donde else ''} {x['texto']}")
    if piezas:
        lineas.append("En la biblioteca hay piezas de vídeos que pasaron la crítica, para tu nicho (cópialas a tu escena y "
                      "adáptalas en vez de construir de cero: `python herramientas/aprendizaje.py buscar`):")
        lineas += [f"- `{p['id']}` {p['tipo']} «{p['nombre']}» (de {p['video']})" for p in piezas]
    return lineas + [""], [x["id"] for x in ls]


def _id_motor(k: str) -> str:
    return "m-" + hashlib.sha1(k.encode("utf-8")).hexdigest()[:8]


def _motor(pide: list, estilo: str = "") -> None:
    ruta = carpeta() / "motor.json"
    d = _lee(ruta, {}) or {}
    for p in pide[:10]:
        texto = re.sub(r"\s+", " ", str((p or {}).get("pide") if isinstance(p, dict) else p or "")).strip()[:240]
        if len(texto) < 8:
            continue
        k = _norma(texto)[:80]
        x = d.setdefault(k, {"pide": texto, "veces": 0})
        x["veces"] += 1
        if estilo and estilo not in x.setdefault("estilos", []):
            x["estilos"].append(estilo)
    _escribe(ruta, d)


def motor() -> list[dict]:
    return sorted(({"id": _id_motor(k), **x} for k, x in (_lee(carpeta() / "motor.json", {}) or {}).items()), key=lambda x: -x.get("veces", 0))


# ------------------------------------------------------------------------------------------------ biblioteca

TIPOS = {"plato": "platos", "acto": "actos", "reparto": ""}


def guarda_piezas(video: str, piezas: list) -> list[str]:
    """Copia a la biblioteca las piezas que propone el analista (solo ficheros .js de la escena del vídeo), con su ficha y,
    si la hay, la foto del banco de pruebas."""
    v = VIDEOS / video
    escena = (v / "escena").resolve()
    e = _encargo(v)
    guardadas, fuera = [], {x["id"] for x in eliminados("pieza")}
    for p in piezas[:8]:
        if not isinstance(p, dict) or p.get("tipo") not in TIPOS:
            continue
        ruta = (v / str(p.get("ruta") or "")).resolve()
        if not ruta.is_file() or ruta.suffix != ".js" or escena not in ruta.parents:
            continue
        pid = f"{p['tipo']}-{_norma(ruta.stem).replace(' ', '-')[:30]}-{hashlib.sha1(f'{video}/{ruta.name}'.encode()).hexdigest()[:6]}"
        if pid in fuera:
            continue
        destino = carpeta() / "biblioteca" / pid
        destino.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ruta, destino / ruta.name)
        foto = next(iter(sorted((v / "escena" / "fotos-banco" / ruta.stem).glob("*.jpg"))), None) if p["tipo"] == "plato" else None
        if foto:
            shutil.copyfile(foto, destino / "foto.jpg")
        _escribe(destino / "ficha.json", {"id": pid, "tipo": p["tipo"], "nombre": ruta.stem, "fichero": ruta.name, "video": video,
                                          "nicho": e.get("nicho") or "", "estilo": e.get("estilo") or "2d",
                                          "por_que": str(p.get("por_que") or "")[:300], "foto": bool(foto),
                                          "fecha": time.strftime("%Y-%m-%d")})
        guardadas.append(pid)
    return guardadas


def biblioteca() -> list[dict]:
    b = carpeta() / "biblioteca"
    return sorted(({**f, "id": x.name} for x in b.glob("*") if isinstance(f := _lee(x / "ficha.json", None), dict)) if b.is_dir() else [],
                  key=lambda f: f.get("fecha") or "", reverse=True)


def _vetados() -> set:
    """Los platós que se eliminaron de la galería de escenarios por malos: aquí tampoco se ofrecen."""
    try:
        import escenarios_guardados as escenarios      # aquí dentro: solo hace falta al buscar
        return escenarios.vetados()
    except Exception:                          # noqa: BLE001 — la biblioteca no depende de la otra galería
        return set()


COMO = {"desde_cero": "modelada desde cero", "heredada": "geometría de «3D realista» y material nuevo", "material": "la de siempre, con material nuevo"}


def origenes() -> list[dict]:
    """De dónde viene la forma de cada pieza del decorado del «3D» animado: [{pieza, dice, como (COMO), de, cambios, donde}]. Las del kit, de
    `motor/kit/origenes.json`; las hechas para un vídeo, de los escenarios que se guardaron."""
    import escenarios_guardados as escenarios
    dicho = (_lee(RAIZ / "motor" / "kit" / "origenes.json", {}) or {}).get("piezas") or {}
    salida = [{"pieza": n, "como": "material", "donde": f"motor/kit/{f}", **(dicho.get(n) or {})} for n, f in escenarios.del_kit().items()]
    salida += [{**p, "donde": f"escenario «{x['nombre']}»"} for x in escenarios.todos() for p in x.get("piezas_propias") or []]
    return sorted(({**x, "dice": escenarios.dice(x["pieza"])} for x in salida), key=lambda x: (list(COMO).index(x["como"]), x["pieza"]))


def buscar(palabra: str = "", limite: int = 50) -> list[dict]:
    q = _norma(palabra)
    todas = [f for f in biblioteca() if not (f.get("tipo") == "plato" and (f.get("video"), f.get("nombre")) in _vetados())]
    if not q:
        return todas[:limite]
    palabras = [w for w in q.split() if len(w) > 2]
    return [f for f in todas if any(w in _norma(" ".join(str(f.get(k) or "") for k in ("nombre", "nicho", "por_que", "tipo")))
                                    for w in palabras)][:limite]


def copiar(pid: str, video: Path) -> Path:
    """Copia una pieza de la biblioteca a la escena de un vídeo (platos/, actos/ o la raíz de la escena para un reparto)."""
    if not re.fullmatch(r"[a-z0-9-]{3,60}", pid):
        raise ValueError("ese id no es de la biblioteca")
    origen = carpeta() / "biblioteca" / pid
    ficha = _lee(origen / "ficha.json", None)
    if not isinstance(ficha, dict):
        raise ValueError(f"no hay ninguna pieza {pid} en la biblioteca")
    video = video.resolve()
    if video.parent != VIDEOS.resolve() or not (video / "encargo.json").is_file():
        raise ValueError("el destino tiene que ser la carpeta de un vídeo: videos/<nombre>")
    destino = video / "escena" / TIPOS[ficha["tipo"]] / ficha["fichero"]
    destino.parent.mkdir(parents=True, exist_ok=True)
    if destino.exists():
        destino = destino.with_name(f"{destino.stem}-de-{ficha['video'][:20]}{destino.suffix}")
    shutil.copyfile(origen / ficha["fichero"], destino)
    return destino


# ------------------------------------------------------------------------------------------------ la orden

def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    try:
        if a[0] == "lecciones":
            e = _encargo(Path(a[1])) if len(a) > 1 else {}
            ls = para_video(e) if len(a) > 1 else [x for x in lecciones()["lecciones"] if x["estado"] == "activa"]
            print("\n".join(f"{x['id']}  ({x['veces']} vídeos) {x['texto']}" for x in ls) or "ninguna lección activa todavía")
        elif a[0] == "buscar":
            ps = buscar(" ".join(a[1:]))
            print("\n".join(f"{p['id']}  {p['tipo']:7} «{p['nombre']}» · {p.get('nicho') or '-'} · de {p['video']}"
                            + (f" · {p['por_que']}" if p.get("por_que") else "") for p in ps) or "nada en la biblioteca con eso")
        elif a[0] == "copiar" and len(a) == 3:
            print(f"copiada en {copiar(a[1], Path(a[2]))}")
        elif a[0] == "elimina" and len(a) > 1:
            for que, ids in (("leccion", [i for i in a[1:] if i.startswith("l-")]), ("motor", [i for i in a[1:] if i.startswith("m-")]), ("pieza", [i for i in a[1:] if i[:2] not in ("l-", "m-")])):
                if ids:
                    print(f"{que}: {elimina(que, ids)} fuera")
        elif a[0] == "origenes":
            todas = [x for x in origenes() if len(a) < 2 or x["pieza"] == a[1]]
            for k, que in COMO.items():
                if (suyas := [x for x in todas if x["como"] == k]):
                    print(f"{que} ({len(suyas)})")
                    print("  " + ", ".join(x["pieza"] for x in suyas) if k == "material" else
                          "\n".join(f"  {x['pieza']:16}" + (f" de {x['de']} ({x.get('fichero', 'motor/taller/estudio/objetos.py')})" if x.get("de") else "") + (f" · {x['cambios']}" if x.get("cambios") else "") + f" · {x['donde']}" for x in suyas))
            if not todas:
                print("no hay ninguna pieza que se llame así")
        elif a[0] == "medir" and len(a) == 2:
            print(json.dumps(mide(Path(a[1]).resolve()), ensure_ascii=False, indent=1))
        elif a[0] == "registrar" and len(a) == 2:
            v = Path(a[1]).resolve()
            p = _lee(carpeta() / "propuestas" / f"{v.name}.json", None)
            if not isinstance(p, dict):
                print(f"el analista no dejó propuestas para {v.name}")
                return 1
            print(json.dumps(registra(v.name, p), ensure_ascii=False))
        else:
            print(__doc__)
            return 2
    except (ValueError, KeyError) as e:
        print(str(e))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
