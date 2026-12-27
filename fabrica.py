"""La fábrica de contenido: del encargo al vídeo, con un agente de Claude que lo hace todo.

    python fabrica.py nuevo <nombre> --idioma es-ES|es-MX|en --nicho "<de qué>" [--idea "<la idea>"] [--fuente <url o fichero>]
                                     [--duracion 58] [--voz <nombre>[,<nombre>…]] [--modelo claude-opus-5-5|claude-opus-5-6|claude-sonnet-5-6|claude-fable-5-2]   (Opus 5.5, si no se dice)
                                     [--esfuerzo low|medium|high]   (alto, si no se dice)
                                     [--modo-voces narrador|dialogo|dialogo_narrador --personajes "Mateo,Lucía"]   quién habla:
                                         un narrador (la 1.ª voz de --voz), un diálogo (una voz por personaje, en orden) o un
                                         narrador (la 1.ª) y los personajes (las demás); los nombres, opcionales, en el orden de sus voces
                                     [--estilo 2d|3d]   el estilo de la imagen (2d, el de siempre; 3d, dibujos animados 3D)
                                     [--plataformas youtube,tiktok,instagram,facebook|ninguna]   dónde se publicará (las cuatro)
                                     [--formato vertical|horizontal|cuadrado|retrato|libre --ancho 1920 --alto 1080]
                                     [--duracion-max 59.5]   el tope (con plataformas, 59,5 como mucho: vertical y < 60 s)
                                     [--contenido historia|explicacion|anuncio|presentacion|propio --descripcion "<cómo>"]
                                     [--tono jugueton|serio|epico|didactico|cercano|misterio --tono-nota "<matiz>"]
                                     [--perfil <fichero.json>]   lo fijo del canal: {id, nombre, publicar: {youtube: {hashtags, firma}}}
                                     [--tope-vast 1.5]   lo más que puede gastar en máquinas alquiladas (en dólares)
        (los formatos, contenidos y tonos, y las cifras que salen de ellos: python herramientas/formatos.py)
        crea videos/<nombre>/ con su encargo y su escena (una copia del motor y la plantilla). El modelo queda en el encargo:
        el vídeo entero (subagentes incluidos) se hace con él, y quien lo retome sigue con el mismo
    python fabrica.py producir <nombre> [--modelo <el del encargo>] [--esfuerzo high] [--cuenta <carpeta>] [--max-min 300]
                                        [--hasta 3]   para después de esa puerta de la skill (3: con la voz hecha)
                                        [--max-sesiones 5]   cuántas veces se retoma si acaba sin pasar la puerta
                                        [--retomar <id>]     seguir esa conversación del CLI (su session_id, en el evento init
                                                             de sesion-N.jsonl) cuando el proceso murió desde fuera: no se
                                                             vuelve a leer todo, y el agente sabe lo que estaba haciendo
                                        [--tope-cupo 80]     no gastar la cuenta más allá de ese % del cupo que usa el modelo (el
                                                             de Fable para Fable; el semanal general para Opus y los demás): no
                                                             empieza una sesión por encima, y la corta si llega (se mira cada 5 min)
        lanza al agente (el CLI de Claude, con todos los permisos: subagentes, web, consola) y espera a que acabe; si ya había
        trabajo hecho, sigue por donde iba (ESTADO.md). Al acabar destruye las máquinas alquiladas que quedaran
    python fabrica.py analizar <nombre> [--cuenta <carpeta>] [--tope-cupo 92]
        lo que aprende la fábrica de un vídeo terminado: sus medidas, y el analista (Sonnet 5.6, esfuerzo bajo) propone
        lecciones y piezas para la biblioteca (herramientas/aprendizaje.py). Se hace solo al acabar `producir` (salvo con
        FABRICA_SIN_ANALISTA=1); esta orden lo repite
    python fabrica.py estado
        los vídeos y en qué punto está cada uno
    python fabrica.py seguir <nombre>
        lo último que ha hecho su agente
    python fabrica.py producir <nombre> --cambio <fichero>   aplicar a un vídeo terminado el cambio escrito en ese fichero,
                                                             tocando lo mínimo (lo usa el panel: «Feedback»)
    python fabrica.py lanzar <nombre> [lo mismo que producir]
        `producir` suelto, fuera del proceso que lo lanza, con su salida en videos/<nombre>/orquestador.log. Así una
        producción de horas no muere si se cierra la terminal o la sesión desde la que se lanzó (20-11-2026: los tres vídeos
        de la prueba de Opus murieron a la vez al cerrarse la sesión de escritorio que los había lanzado)

El agente trabaja con la skill `.claude/skills/short-animado` (el procedimiento), `formato/BIBLIA.md` (el formato) y
`motor/API.md` (el motor), y con las herramientas de `herramientas/` (voz, sonido, fotos, manos, mezcla, hoja). No pregunta
nada: decide con lo que dice la skill y lo deja todo apuntado en `videos/<nombre>/INFORME.md`.

La cuenta de Claude: la de `--cuenta` (una carpeta de configuración del CLI); si no, las de FABRICA_CUENTAS (varias, separadas
por `;`), y si no, la del CLI tal cual esté (en la VPS, la del usuario) o, en el PC del dueño, la de la rotación
(C:\\Servidor\\cuentas-claude\\activa). Si una se queda sin cupo de ese modelo, se sigue con la siguiente.

**Los límites de Claude no tumban un vídeo** (el dueño, 21-11-2026: «cuando se alcance cualquier límite, horas o semanal, se
queden en standby a la espera que vuelva el uso»). Si la cuenta llega a la ventana de 5 horas, a la semanal, a la de su modelo
o al tope de cupo, y no hay otra cuenta con la que seguir, `producir` no acaba: apaga las máquinas alquiladas del vídeo, deja
`videos/<nombre>/espera.json` (por qué y hasta cuándo; lo enseña el panel) y espera a la hora de reinicio, que dice el propio
CLI en sus avisos de límite. Entonces retoma la misma conversación. Si el proceso muere mientras espera (un reinicio del
servidor), el panel lo vuelve a lanzar a esa hora. Borrar `espera.json` es «inténtalo ya».
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "herramientas"))
import cupo  # noqa: E402
VIDEOS = RAIZ / "videos"
MOTOR = RAIZ / "motor"
# el de los encargos nuevos sin --modelo (el mismo que el panel y CLAUDE.md: rinde más con el mismo plan). Un encargo de
# antes sin `modelo` se hizo con Fable, que era el de entonces: quien lo retome sigue con él (MODELO_DE_ANTES)
MODELO = "claude-opus-5-5"
MODELO_DE_ANTES = "claude-fable-5-2"
# Los dos modelos de la fábrica (el dueño, 20-11-2026): el sistema con Fable no se desecha; quien lo use elige en el panel
# entre Fable 5.2 y Opus 5.5. Fable gasta su propio cupo (la mitad del semanal) y Opus el semanal general (herramientas/cupo.py).
MODELOS = {"claude-fable-5-2": "Fable 5.2", "claude-opus-5-5": "Opus 5.5", "claude-opus-5-6": "Opus 5.6",
           "claude-sonnet-5-6": "Sonnet 5.6"}
ESFUERZOS = ("low", "medium", "high")        # el `--effort` de cada sesión; el de antes de poder elegirlo, high
# solo en el PC del dueño (Windows): fuera, sería una ruta relativa a la carpeta en curso, y mirarla puede dar un error
ROTACION = Path(r"C:\Servidor\cuentas-claude") if os.name == "nt" else Path("/nonexistent/cuentas-claude")
import aprendizaje  # noqa: E402
import formatos  # noqa: E402
import idiomas  # noqa: E402
import publicacion  # noqa: E402
IDIOMAS = {k: i["guion"] for k, i in idiomas.IDIOMAS.items()}     # todos los acentos (herramientas/idiomas.py)
# lo que desviaría al CLI fuera de la cuenta elegida (lo que hereda de la app de escritorio o de otra sesión)
FUERA = re.compile(r"^(ANTHROPIC_|CLAUDE_|CLAUDECODE$)")
# Los textos con los que el CLI dice que la cuenta no puede seguir (los de su versión 2.1.322: «usage limit reached»,
# «You've hit your limit», «out of usage credits», «out of extra usage»…) y los de un servicio saturado. «Context limit
# reached» o «Concurrent subagent limit reached» no son límites de uso: no se espera por ellos.
SIN_CUPO = re.compile(r"out of (extra )?usage|usage credit|usage limit|reached your .{0,24}limit|hit your .{0,24}limit|"
                      r"(hour|session|weekly|opus|sonnet|fable|haiku) limit reached|limit will reset|rate limit|quota|overloaded",
                      re.I)
SILENCIO_TRAS_RECHAZO = float(os.environ.get("FABRICA_SILENCIO_RECHAZO", "180"))   # s callado tras un rechazo: está esperando él
ESPERA = "espera.json"                 # el vídeo, en espera de que vuelva el uso de Claude: {desde, hasta, tipo, motivo, …}
MARGEN_ESPERA = float(os.environ.get("FABRICA_ESPERA_MARGEN", "90"))     # segundos de más tras la hora de reinicio
PASO_ESPERA = float(os.environ.get("FABRICA_ESPERA_PASO", "30"))         # cada cuánto se mira si hay que seguir
MAX_ESPERAS = 60                       # por vídeo: de sobra para una semana entera de ventanas de 5 horas
MAX_SIN_HORA = 6                       # esperas seguidas sin saber cuándo vuelve (10, 20, 30 min…) antes de rendirse


def _arg(nombre: str, defecto: str | None = None) -> str | None:
    return sys.argv[sys.argv.index(nombre) + 1] if nombre in sys.argv else defecto


def _num(x: str | None) -> float | None:
    try:
        return float(x) if x not in (None, "") else None
    except ValueError:
        sys.exit(f"no es un número: {x}")


def _slug(texto: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", texto.lower()).strip("-")[:48]


# --- nuevo ---

def nuevo() -> int:
    nombre = _slug(sys.argv[2])
    idioma = _arg("--idioma")
    if idioma not in IDIOMAS:
        sys.exit("falta --idioma: uno de los de `python herramientas/idiomas.py` (es-ES, es-MX, en, de-DE…)")
    try:
        plataformas = publicacion.lista(_arg("--plataformas") or ",".join(publicacion.PLATAFORMAS))
    except ValueError as e:
        sys.exit(f"--{e}")
    try:
        medida = formatos.resuelve(_arg("--formato") or "vertical", _num(_arg("--ancho")), _num(_arg("--alto")),
                                   plataformas=bool(plataformas), duracion=_arg("--duracion"), duracion_max=_arg("--duracion-max"))
    except formatos.ErrorFormato as e:
        sys.exit(f"--formato: {e}")
    contenido = _arg("--contenido") or "historia"
    if contenido not in formatos.CONTENIDOS:
        sys.exit(f"--contenido: {', '.join(formatos.CONTENIDOS)}")
    descripcion = (_arg("--descripcion") or "").strip()[:2000]
    if contenido == "propio" and not descripcion:
        sys.exit("--contenido propio necesita --descripcion: de qué va, cómo se cuenta y cómo acaba")
    tono = _arg("--tono") or "jugueton"
    if tono not in formatos.TONOS:
        sys.exit(f"--tono: {', '.join(formatos.TONOS)}")
    voces = [v.strip() for v in (_arg("--voz") or "").split(",") if v.strip()]
    personajes = [p.strip() for p in (_arg("--personajes") or "").split(",")]
    # sin --modo-voces, como antes: un narrador (con varias voces, la 1.ª; el director decidía)
    modo_voces = _arg("--modo-voces") or "narrador"
    if (fallo := formatos.valida_reparto(modo_voces, voces if modo_voces != "narrador" else voces[:1], personajes)):
        sys.exit(f"--modo-voces: {fallo}")
    estilo = _arg("--estilo") or "2d"
    if estilo not in formatos.ESTILOS:
        sys.exit(f"--estilo: {', '.join(formatos.ESTILOS)}")
    if not formatos.ESTILOS[estilo]["disponible"]:
        sys.exit(f"--estilo {estilo}: todavía no se puede (docs/PLAN-DE-TRABAJO.md)")
    perfil = {}
    if _arg("--perfil"):                            # lo que el panel copia del perfil del canal (una instantánea)
        try:
            perfil = json.loads(Path(_arg("--perfil") or "").read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            sys.exit(f"--perfil: no se puede leer ({e})")
        if not isinstance(perfil, dict):
            sys.exit("--perfil: tiene que ser un objeto JSON")
    tope_vast = _num(_arg("--tope-vast"))
    video = VIDEOS / nombre
    if (video / "encargo.json").exists():
        sys.exit(f"{video} ya existe")
    fuente = _arg("--fuente")
    texto_fuente = None
    if fuente and not re.match(r"https?://", fuente):
        ruta = Path(fuente)
        if not ruta.is_file():
            sys.exit(f"--fuente no es una dirección ni un fichero que exista: {fuente}")
        video.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ruta, video / f"fuente{ruta.suffix or '.txt'}")
        texto_fuente = f"fuente{ruta.suffix or '.txt'}"
    # El encargo es una instantánea: lleva todo lo decidido (también lo que venía del perfil del canal), y lo que cambie
    # después en el panel no toca a un vídeo ya creado. Lo que no lleve un encargo de antes vale lo de siempre
    # (herramientas/formatos.py): vertical, 58 s, historia, tono juguetón, las cuatro plataformas.
    encargo = {"esquema": 2, "nombre": nombre, "idioma": idioma, "idioma_nombre": IDIOMAS[idioma], "nicho": _arg("--nicho") or "",
               "idea": _arg("--idea") or "", "fuente_url": fuente if fuente and not texto_fuente else "",
               "fuente_fichero": texto_fuente or "",
               # el tope: ningún vídeo para las plataformas llega a 60 s (el dueño, 19-11-2026). Lo hacen cumplir voz.py
               # (acelera un poco o manda recortar), mezcla.py y el control de calidad. Sin plataformas, el que se elija.
               **medida,
               "contenido": {"tipo": contenido, "descripcion": descripcion},
               "tono": {"clave": tono, "nota": (_arg("--tono-nota") or "").strip()[:300]},
               "voz": _arg("--voz") or "", "voces": formatos.reparto(modo_voces, voces, personajes), "estilo": estilo,
               "modelo": _arg("--modelo", MODELO) or MODELO, "esfuerzo": _arg("--esfuerzo", "high") or "high",
               "plataformas": plataformas,
               "publicar": {k: v for k, v in (perfil.get("publicar") or {}).items() if k in plataformas and isinstance(v, dict)},
               "perfil": {k: perfil[k] for k in ("id", "nombre") if isinstance(perfil.get(k), str)},
               # lo más que puede gastar este vídeo en máquinas alquiladas (manos.py no alquila por encima); 0: sin tope propio
               "tope_vast": round(tope_vast, 2) if tope_vast and tope_vast > 0 else 0,
               "creado": datetime.now().strftime("%Y-%m-%d %H:%M")}
    if encargo["modelo"] not in MODELOS:
        sys.exit(f"--modelo: {', '.join(MODELOS)}")
    if encargo["esfuerzo"] not in ESFUERZOS:
        sys.exit(f"--esfuerzo: {', '.join(ESFUERZOS)}")
    video.mkdir(parents=True, exist_ok=True)
    (video / "encargo.json").write_text(json.dumps(encargo, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if not _monta_escena(video):
        print("  (el motor no tiene plantilla todavía: la escena se montará al producir)")
    print(f"{video}\n  lo siguiente: python fabrica.py producir {nombre}")
    return 0


def _monta_escena(video: Path) -> bool:
    """La escena del vídeo: la plantilla del motor y una copia del motor dentro (lo que viaja a la máquina alquilada). El
    motor se copia, no se enlaza: el vídeo se puede volver a renderizar aunque el motor cambie después."""
    escena = video / "escena"
    plantilla = MOTOR / "plantilla"
    if not (plantilla / "index.html").is_file():
        return False
    shutil.copytree(plantilla, escena, dirs_exist_ok=True)
    manifiesto = MOTOR / "COPIAR.txt"            # qué carpetas del motor viajan con cada vídeo, una por línea
    carpetas = [x.strip() for x in manifiesto.read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#")] \
        if manifiesto.exists() else ["src", "kit", "vendor", "fuentes"]
    if formatos.reglas(video)["estilo"] == "detallado":      # sus personajes son ficheros (34 MB): solo los lleva quien los usa
        carpetas.append("modelos")
    for c in carpetas:
        if (MOTOR / c).is_dir():
            shutil.copytree(MOTOR / c, escena / "motor" / c, dirs_exist_ok=True)
    if (video / "voz" / "palabras.json").is_file():
        shutil.copyfile(video / "voz" / "palabras.json", escena / "palabras.json")
    _pon_tamano(video)
    return True


def _pon_tamano(video: Path) -> None:
    """El tamaño (y el estilo) del encargo en la página de la escena (la plantilla viene en 1080x1920): lo que leen el motor, el render
    y el banco de fotos. Un encargo de antes, sin formato, se queda en vertical."""
    pagina = video / "escena" / "index.html"
    if not pagina.is_file():
        return
    r = formatos.reglas(video)
    t = pagina.read_text(encoding="utf-8")
    t = re.sub(r'content="width=\d+, height=\d+"', f'content="width={r["ancho"]}, height={r["alto"]}"', t)
    t = re.sub(r'data-width="\d+" data-height="\d+"', f'data-width="{r["ancho"]}" data-height="{r["alto"]}"', t)
    # y su estilo, 3D o 3D detallado si lo pide (el motor y el banco de platós lo leen de aquí; sin él, 2D)
    t = re.sub(r' data-estilo="\w+"', "", t)
    if r["estilo"] != "2d":
        t = t.replace(' data-width="', f' data-estilo="{r["estilo"]}" data-width="', 1)
    pagina.write_text(t, encoding="utf-8")


# --- producir ---

def _hito(video: Path, puerta: int) -> bool:
    """Si lo que deja esa puerta de la skill está en la carpeta del vídeo."""
    n = video.name
    que = {1: ["investigacion.md"], 2: ["guion.txt", "guion.md"], 3: ["voz/voz.wav", "voz/palabras.json"], 4: ["planos.md"],
           5: ["escena/historia.js", "escena/reparto.js"], 6: ["sonido.json", "audio/mezcla.wav"], 7: ["renders/previa.mp4"],
           8: [f"renders/{n}.mp4", "INFORME.md"]}[puerta]
    if puerta == 5 and not list((video / "escena" / "actos").glob("*.js")):
        return False
    if puerta == 7 and not list(video.glob("critica*.json")):
        return False
    return all((video / f).is_file() for f in que)


def _claude() -> list[str]:
    ruta = os.environ.get("FABRICA_CLAUDE_BIN") or shutil.which("claude")
    if not ruta:
        sys.exit("no encuentro el CLI `claude` (FABRICA_CLAUDE_BIN o en el PATH)")
    if os.name == "nt" and ruta.lower().endswith((".cmd", ".ps1")):
        # el .exe de npm y no su .cmd: por `cmd /c` un argumento se corta en su primer salto de línea
        exe = Path(ruta).parent / "node_modules" / "@anthropic-ai" / "claude-code" / "bin" / "claude.exe"
        if exe.is_file():
            return [str(exe)]
    return [ruta]


def _cuentas() -> list[Path | None]:
    if _arg("--cuenta"):
        return [Path(_arg("--cuenta") or "")]
    if os.environ.get("FABRICA_CUENTAS"):
        return [Path(c) for c in os.environ["FABRICA_CUENTAS"].split(";") if c.strip()]
    if (ROTACION / "activa" / ".credentials.json").exists():
        lista: list[Path | None] = [ROTACION / "activa"]
        activa = (ROTACION / "activa").resolve()
        for c in sorted((ROTACION / "cuentas").iterdir()) if (ROTACION / "cuentas").is_dir() else []:
            if (c / ".credentials.json").exists() and c.resolve() != activa:
                lista.append(c)
        return lista
    return [None]                       # la del CLI tal cual esté (la VPS de un usuario: su propia sesión)


def _entorno(cuenta: Path | None, modelo: str = MODELO) -> dict:
    env = {k: v for k, v in os.environ.items() if not FUERA.match(k)}
    if cuenta is not None:
        env["CLAUDE_CONFIG_DIR"] = str(cuenta)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["FABRICA_RAIZ"] = str(RAIZ)
    # sin nadie delante, lo que se lanza en segundo plano no despierta al agente a tiempo: el CLI espera 10 minutos a las
    # tareas de fondo y las mata (19-11-2026: una sesión acabó «bien» con sus dos subagentes de investigación a medias y sin
    # haber escrito nada). Todo en primer plano, y las órdenes largas (un render) con tiempo de sobra
    env["CLAUDE_CODE_DISABLE_BACKGROUND_TASKS"] = "1"
    # Todo con el modelo del encargo, también los subagentes y el lector de páginas (el dueño, 19-11-2026: «tiene que ser con
    # Fable, que es quien da los mejores resultados»). Sin esto, el 5 % del trabajo (leer páginas web) se iba a Haiku
    env["CLAUDE_CODE_SUBAGENT_MODEL"] = modelo
    env["ANTHROPIC_DEFAULT_HAIKU_MODEL"] = modelo
    env["ANTHROPIC_SMALL_FAST_MODEL"] = modelo
    env["BASH_DEFAULT_TIMEOUT_MS"] = "600000"
    env["BASH_MAX_TIMEOUT_MS"] = "3000000"
    return env


def _carta_voces(e: dict, rel: str) -> list[str]:
    """Quién habla, cuando el encargo pide un diálogo (el dueño, 27-12-2026: con dos voces marcadas solo sonaba la primera,
    porque nada decía que fuera un diálogo). Con narrador, nada: es lo de siempre."""
    v = formatos.voces_de(e)
    if v["modo"] == "narrador":
        return []
    rep = v["reparto"]
    nombrados = [x for x in rep if x["personaje"]]
    quien = []
    for i, x in enumerate(rep, 1):
        quien.append(f"`[{formatos.clave_personaje(x['personaje'])}]` ({x['personaje']}) con la voz «{x['voz']}»" if x["personaje"]
                     else f"el {i}.º personaje que hable con la voz «{x['voz']}» (su nombre lo eliges tú)")
    lineas = [
        "**Este vídeo es un diálogo** (lo eligió quien lo encarga, y manda sobre lo que diga la skill de un solo narrador): "
        + ("un narrador cuenta y los personajes hablan entre sus frases. " if v["modo"] == "dialogo_narrador"
           else "lo cuentan los personajes hablando entre ellos, sin narrador. ")
        + "Los que hablan: " + "; ".join(quien) + "."
        + (f" El narrador es `[NARRADOR]`, con la voz «{v['narrador']}», y no dice más de 6 de cada 10 palabras."
           if v["modo"] == "dialogo_narrador" else ""),
        "En `guion.txt`, cada línea empieza por la etiqueta de quien habla (`formato/CONTENIDOS.md` § Varios personajes). "
        "**Habla cada personaje del reparto, al menos dos veces**, y con su voz: en el plan de planos y en la escena, el actor "
        "que habla lleva el nombre de su etiqueta en minúsculas. Marca las expresiones que importen (`[LUCIA · sorpresa]`, "
        "`[risa]`; `formato/CONTENIDOS.md` § Expresiones): pocas, y escritas también en la frase.",
        f"En la puerta 3, `python herramientas/voz.py {rel} --idioma {e['idioma']}` toma el reparto del encargo sola (no le "
        "pases `--voz`)"
        + (". Si nombras tú a los personajes, dile qué voz lleva cada uno: `--voces " + ",".join(
            f"<nombre>={x['voz']}" for x in rep if not x["personaje"]) + "`" if len(nombrados) < len(rep) else "")
        + ". `voz.py` no graba (ni gasta) si una voz del reparto no habla: entonces se arregla el guion, no la voz.",
        "",
    ]
    return lineas


def _carta(video: Path, continuar: bool, hasta: int = 8) -> str:
    e = json.loads((video / "encargo.json").read_text(encoding="utf-8"))
    rel = video.relative_to(RAIZ).as_posix()
    r = formatos.reglas(e)
    que = "un short" if r["formato"] == "vertical" else f"un vídeo {r['nombre'].lower()} ({r['ancho']}x{r['alto']})"
    lineas = [
        "Eres la Fábrica de Contenido: haces vídeos cortos animados para YouTube Shorts, TikTok, Instagram Reels y Facebook Reels "
        "(y, cuando el encargo lo pide, en otros tamaños). Nadie va a contestarte: decides tú, con lo que dicen tu skill y la "
        "biblia del formato.",
        "",
        f"Tu encargo es el vídeo `{rel}/` (su `encargo.json`): {que} de unos {r['duracion_objetivo']:g} s en {e['idioma_nombre']}"
        f" (`{e['idioma']}`), del nicho «{e['nicho'] or 'libre'}»."
        + (f" **Nunca pasa de {r['duracion_max']:g} s**: se escribe para que quepa (unas {r['palabras'][1]} "
           "palabras como mucho), y `voz.py` lo comprueba." if r["duracion_max"] else "")
        + (f" La idea: «{e['idea']}»." if e["idea"] else " No hay idea dada: la historia la eliges tú dentro del nicho.")
        + (f" La fuente de partida: {e['fuente_url']}." if e["fuente_url"] else "")
        + (f" La fuente de partida está en `{rel}/{e['fuente_fichero']}`." if e["fuente_fichero"] else ""),
        "",
    ]
    if not formatos.de_siempre(r):
        lineas += [
            f"**Este vídeo no es el short de siempre.** Lo que se cuenta: {r['contenido_nombre']} (la guía: `{r['guia']}`; léela "
            "antes de la puerta 1)."
            + (f" Lo que pide quien lo encarga, y manda: «{r['contenido_descripcion']}»." if r["contenido_descripcion"] else "")
            + f" Las cifras de cada puerta (duración, palabras, planos, subtítulos) son las de `python herramientas/formatos.py {rel}`"
            " y mandan sobre las que da la skill como ejemplo para el short de 58 s."
            + ("" if r["zonas_seguras"] else " No va a ninguna plataforma: no hay zonas que tapen sus botones, todo el cuadro es útil."),
            "",
        ]
    if r["tono"] != "jugueton" or r["tono_nota"]:
        lineas += [f"El tono: {r['tono_carta']}." + (f" Además: {r['tono_nota']}." if r["tono_nota"] else ""), ""]
    lineas += _carta_voces(e, rel)
    if r["estilo"] == "3d":
        lineas += ["**El estilo es 3D** (lo eligió quien lo encarga): los personajes son dibujos animados 3D, que se giran y se ven de "
                   "perfil y de espaldas. Carga también la skill `estilo-3d` (`.claude/skills/estilo-3d/SKILL.md`): dice lo que cambia "
                   "en el plan de planos y en la escena. `escena/index.html` ya lleva el estilo puesto; no lo quites.", ""]
    elif r["estilo"] == "detallado":
        lineas += ["**El estilo es 3D detallado** (lo eligió quien lo encarga): personas y animales con cuerpo, dedos, gestos de cara y "
                   "movimiento de verdad. Carga también la skill `estilo-detallado` (`.claude/skills/estilo-detallado/SKILL.md`): dice "
                   "qué personajes hay, qué saben hacer y lo que cambia en el plan de planos y en la escena. `escena/index.html` ya "
                   "lleva el estilo puesto; no lo quites.", ""]
    try:                                   # lo aprendido de los vídeos anteriores (F3); si falla, la carta sigue sin ello
        aprendido, ids = aprendizaje.para_carta(e)
        lineas += aprendido
        aprendizaje.usa(video.name, ids)
    except Exception as x:                 # noqa: BLE001
        print(f"    (sin lo aprendido: {x})", flush=True)
    if publicacion.fijos(video) and any(f["hashtags"] or f["firma"] for f in publicacion.fijos(video).values()):
        lineas += [f"El canal pone hashtags fijos o una firma en sus textos: antes de escribir `publicacion.json`, mira "
                   f"`python herramientas/publicacion.py huecos {rel}` (cuántos hashtags te quedan en cada plataforma).", ""]
    lineas += [
        "Carga la skill `short-animado` (`.claude/skills/short-animado/SKILL.md`), léela entera y síguela de principio a fin: "
        "investigar, guion, voz, plan de planos, platós, historia, fotos, sonido, previa, crítica, render final, mezcla y control "
        f"de calidad, hasta dejar el máster en `{rel}/renders/{e['nombre']}.mp4` y tu `{rel}/INFORME.md`.",
        "",
        "Tienes todos los permisos: lanza los subagentes que te hagan falta (y a la vez cuando no dependan uno de otro), busca y "
        "lee en internet, ejecuta lo que necesites. Lo que cuesta dinero (la voz, las máquinas alquiladas) úsalo con cabeza y "
        "apunta lo gastado. No toques nada fuera de la carpeta de tu vídeo, salvo leer.",
        "",
        "**Todo en primer plano.** Aquí no hay nadie que te despierte: los subagentes se lanzan con `run_in_background: false` "
        "(varios en el mismo mensaje corren a la vez y vuelven todos antes de que sigas) y las órdenes largas, en primer plano con "
        "su `timeout` (hasta 50 minutos). **No termines tu turno «a la espera» de nada**: cuando dejas de llamar herramientas la "
        "sesión se cierra, y lo que quedara en marcha se pierde. Tu turno acaba cuando la puerta que te toca está pasada.",
    ]
    if hasta < 8:
        i = next(n for n, x in enumerate(lineas) if x.startswith("Carga la skill"))
        lineas[i] = ("Carga la skill `short-animado` (`.claude/skills/short-animado/SKILL.md`), léela entera y síguela "
                     f"**solo hasta la puerta {hasta} incluida**. Ahí paras: deja `{rel}/ESTADO.md` al día (lo hecho, lo decidido y que "
                     f"lo siguiente es la puerta {hasta + 1}) y termina. Otra sesión seguirá desde ahí."
                     + ("" if hasta >= 5 or (MOTOR / "API.md").is_file() else
                        " `motor/API.md` todavía no existe (el motor se está terminando): para saber qué podrá hacer, lee "
                        "`motor/ENCARGO.md` (§ «Lo que tiene que saber hacer»: platós, kit de piezas, personajes, cámara, "
                        "efectos, subtítulos) y la cabecera de `motor/src/personaje.js` (expresiones, poses, sombreros y objetos "
                        "de los personajes, por su nombre)."))
    if continuar:
        lineas += ["", f"Este vídeo ya estaba empezado: lee `{rel}/ESTADO.md` y lo que hay en su carpeta, comprueba qué está hecho "
                       "de verdad y sigue por donde iba. No rehagas lo que ya está bien."]
    return "\n".join(lineas)


def _carta_cambio(video: Path, cambio: str) -> str:
    """La carta de una sesión que aplica a un vídeo ya terminado un cambio que pide quien lo encargó (el panel, «Feedback»).
    Lo que manda: tocar lo mínimo y reutilizar todo lo demás, para que salga rápido y barato."""
    e = json.loads((video / "encargo.json").read_text(encoding="utf-8"))
    rel = video.relative_to(RAIZ).as_posix()
    return "\n".join([
        "Eres la Fábrica de Contenido: haces vídeos cortos animados para YouTube Shorts, TikTok, Instagram Reels y Facebook Reels. Nadie va a contestarte: decides tú.",
        "",
        f"El vídeo `{rel}/` ya está TERMINADO (su máster es `{rel}/renders/{e['nombre']}.mp4`). Quien lo encargó lo ha visto y pide "
        "este cambio:",
        "",
        "<cambio>",
        cambio.strip(),
        "</cambio>",
        "",
        "Tu trabajo es aplicar ese cambio, y solo ese, tocando lo mínimo y aprovechando todo lo que ya está hecho. Carga la skill "
        f"`short-animado` (para saber cómo se toca cada cosa), lee `{rel}/ESTADO.md`, `{rel}/INFORME.md` y `{rel}/planos.md`, y elige "
        "el arreglo más pequeño que lo cumple:",
        "",
        "- **De imagen** (un plano, un personaje, un cartel, un color, la cámara): toca solo el acto, el plató o la pieza que "
        "cambia; compruébalo con una tanda de fotos de ese tramo (`herramientas/fotos.py`); pasa la puerta (`--comprobar`) y "
        "renderiza el vídeo final (`herramientas/manos.py render`). Sin previa y sin críticos.",
        "- **De sonido** (la música, un efecto, los volúmenes): toca `sonido.json` y vuelve a mezclar (`herramientas/mezcla.py`). "
        "Si la imagen no cambia no hay que renderizar: la mezcla se hace sobre el `renders/render.mp4` que ya existe.",
        "- **De guion o de voz**: cambia del guion lo justo, vuelve a locutar (`herramientas/voz.py`) y ajusta solo los planos "
        "cuyas palabras se hayan movido; después, render y mezcla.",
        "- Si pide algo que obliga a rehacer una parte grande, hazlo, pero reutiliza todo lo que siga valiendo (platós, reparto, "
        "sonido, planos que no cambian).",
        "",
        "No rehagas nada que no haga falta: ni la investigación, ni los platós que no cambian, ni previas, ni las tres críticas. "
        f"Lo que el vídeo afirma tiene que seguir siendo verdad (`{rel}/investigacion.md`)"
        + (f", y el vídeo sigue sin pasar de {formatos.reglas(e)['duracion_max']:g} s" if formatos.reglas(e)["duracion_max"] else "")
        + (" (sus cifras: `python herramientas/formatos.py " + rel + "`)" if not formatos.de_siempre(formatos.reglas(e)) else "")
        + ". Si el cambio que piden no se puede hacer o estropearía el vídeo, haz lo más "
        "parecido que sí funcione y dilo en el informe.",
        "",
        f"Al acabar: el control de calidad (`herramientas/hoja.py qa`) sobre el máster nuevo, que queda en el mismo sitio "
        f"(`{rel}/renders/{e['nombre']}.mp4`); `publicacion.json` al día si el cambio lo pide (y `herramientas/publicacion.py`); en `{rel}/INFORME.md`, una "
        "sección «Cambio pedido» con lo que se pidió y lo que has tocado; y `python herramientas/manos.py limpiar`.",
        "",
        "Tienes todos los permisos. **Todo en primer plano**: los subagentes, con `run_in_background: false`; las órdenes "
        "largas, con su `timeout`. No termines tu turno «a la espera» de nada: cuando dejas de llamar herramientas la sesión se "
        "cierra. Tu turno acaba cuando el máster nuevo está hecho.",
    ])


def _mata(p: subprocess.Popen) -> None:
    """El CLI y todo lo que tenga lanzado (en Windows, kill() solo mata al padre y sus órdenes se quedan vivas)."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True)
    else:
        p.kill()


def _corta(texto: str, n: int) -> str:
    """Corta por una palabra entera y lo marca con «…», para que no se lea como una frase acabada."""
    if len(texto) <= n:
        return texto
    return texto[:n].rsplit(" ", 1)[0].rstrip(" ,;:·-") + "…"


def _resume(evento: dict) -> str | None:
    """Una línea legible de un evento del CLI, para progreso.log."""
    t = evento.get("type")
    if t == "assistant":
        trozos = []
        for c in (evento.get("message") or {}).get("content") or []:
            if c.get("type") == "text" and c.get("text", "").strip():
                trozos.append(_corta(c["text"].strip().replace("\n", " "), 260))
            elif c.get("type") == "tool_use":
                i = c.get("input") or {}
                detalle = i.get("command") or i.get("file_path") or i.get("description") or i.get("query") or i.get("url") or i.get("skill") or ""
                trozos.append(f"[{c.get('name')}] {str(detalle).replace(chr(10), ' ')[:200]}")
        quien = "  └ " if evento.get("parent_tool_use_id") else ""
        return quien + " · ".join(trozos) if trozos else None
    if t == "result":
        return (f"== fin: {evento.get('subtype')} · {evento.get('num_turns')} turnos · {round((evento.get('duration_ms') or 0) / 60000, 1)} min "
                f"(lo que cuesta de cupo: python herramientas/cupo.py coste) ==")
    return None


class _Limites:
    """Lo que el CLI va diciendo de los límites de la cuenta mientras trabaja (sus `rate_limit_event`): cuánto lleva gastado
    de cada ventana (`five_hour`, `seven_day`, la de un modelo), a qué hora se reinicia y si ya ha rechazado una petición."""

    def __init__(self) -> None:
        self.ventanas: dict[str, dict] = {}
        self.rechazo: dict | None = None

    def mira(self, info: dict) -> None:
        for tipo, v in (info.get("unifiedWindows") or {}).items():
            if isinstance(v, dict):
                self.ventanas[str(tipo)] = {"uso": v.get("utilization"), "reinicio": cupo._instante(v.get("resetsAt")),
                                            "estado": str(v.get("status") or "")}
        tipo, estado = str(info.get("rateLimitType") or ""), str(info.get("status") or "")
        if tipo:
            v = self.ventanas.setdefault(tipo, {})
            if info.get("utilization") is not None:
                v["uso"] = info.get("utilization")
            if info.get("resetsAt"):
                v["reinicio"] = cupo._instante(info.get("resetsAt"))
            v["estado"] = estado or v.get("estado") or ""
        # un rechazo de verdad: si la cuenta sigue con uso extra de pago, no está parada
        if estado and not estado.startswith("allowed") and not info.get("isUsingOverage") and info.get("overageStatus") != "allowed":
            self.rechazo = {"tipo": tipo, "reinicio": cupo._instante(info.get("resetsAt")), "visto": time.time()}

    def llena(self) -> dict | None:
        """La ventana que el CLI da por agotada (ha rechazado una petición, o va al 100 %); si son varias, la que más
        tarda en volver."""
        paradas = [{"tipo": t, "reinicio": v.get("reinicio")} for t, v in self.ventanas.items()
                   if (v.get("estado") and not str(v["estado"]).startswith("allowed"))
                   or (isinstance(v.get("uso"), (int, float)) and v["uso"] >= 0.995)]
        if self.rechazo:
            paradas.append(self.rechazo)
        return max(paradas, key=lambda x: x.get("reinicio") or 0) if paradas else None


def _nombre_limite(tipo: str, modelo: str = "") -> str:
    if tipo in ("five_hour", "session"):
        return "el límite de 5 horas"
    if tipo in ("seven_day", "weekly_all"):
        return "el límite semanal"
    if tipo == "tope":
        return "tu tope de cupo"
    quien = modelo or (tipo[len("seven_day_"):] if tipo.startswith("seven_day_") else "")
    if quien in ("opus", "sonnet", "fable", "haiku"):
        return f"el límite semanal de {quien.capitalize()}"
    return "el límite semanal" if tipo.startswith("seven_day") or tipo == "weekly_scoped" else "un límite de uso"


def _ha_llegado(tipo: str, modelo: str = "") -> str:
    """«La cuenta ha llegado al límite de 5 horas de Claude» (con «al», no «a el»: así salió la primera espera de verdad)."""
    que = _nombre_limite(tipo, modelo)
    return ("La cuenta ha llegado " + ("al " + que[3:] if que.startswith("el ") else "a " + que)
            + (" de Claude" if que in ("el límite de 5 horas", "el límite semanal", "un límite de uso") else ""))


def _corte(resultado: str, hubo_final: bool, con_error: bool, limites: _Limites, cuenta: Path | None, modelo: str,
           tope: float) -> dict | None:
    """Si la sesión paró porque la cuenta no puede seguir (un límite de Claude, o el tope de cupo del dueño): qué límite y
    cuándo vuelve, {tipo, hasta, motivo}; `hasta` es None si no se sabe la hora. None si paró por otra cosa.

    Tres señales, de más a menos fiable: el CLI rechazó una petición por un límite (y dice a qué hora se reinicia); el
    texto con el que acabó es el de un límite (una línea corta, o un error: el resumen largo de un trabajo que nombra un
    «límite» no cuenta); o murió sin decir nada. En las dos últimas la hora sale de la ventana que va al 100 %, o de
    preguntar el uso de la cuenta."""
    por_tope = "tope de cupo" in resultado
    dicho = bool(SIN_CUPO.search(resultado)) and (con_error or len(resultado) < 200)
    if not (limites.rechazo or dicho or por_tope or not hubo_final):
        return None
    parada = None if por_tope else limites.llena()
    if not parada:
        d = cupo.leer(cuenta)
        b = cupo.bloqueo(d, modelo, tope) if d.get("disponible") else None
        if b:
            parada = {"tipo": "tope" if b["por"] == "tope" else str(b.get("tipo") or ""), "reinicio": b.get("reinicio"),
                      "modelo": b.get("modelo") or ""}
    if not parada:
        # lo dice el texto, o el CLI murió sin decir nada, pero ninguna ventana aparece llena: el servicio saturado, la red…
        dijo = _corta(resultado.replace("\n", " ").strip(), 90) or "sin respuesta"
        return {"tipo": "", "hasta": None, "motivo": f"Claude no responde ahora ({dijo})"}
    return {"tipo": parada["tipo"], "hasta": parada.get("reinicio"),
            "motivo": _ha_llegado(parada["tipo"], parada.get("modelo") or "")}


def _apunta_progreso(video: Path, linea: str) -> None:
    print(f"[{datetime.now():%H:%M:%S}] {video.name}: {linea}", flush=True)
    try:
        with (video / "progreso.log").open("a", encoding="utf-8") as f:
            f.write(f"{datetime.now():%H:%M:%S} {linea}\n")
    except OSError:
        pass


def _apaga_maquinas(nombre: str) -> None:
    """Ninguna máquina alquilada se queda viva detrás de una sesión: la de guardia de este vídeo (la que pinta sus fotos) y
    las guardadas."""
    if os.environ.get("FABRICA_SIN_MAQUINAS") == "1":            # las pruebas: nada que apagar, y no se toca la cuenta
        return
    subprocess.run([sys.executable, str(RAIZ / "herramientas" / "manos.py"), "guardia-fin", nombre], cwd=RAIZ)
    subprocess.run([sys.executable, str(RAIZ / "herramientas" / "manos.py"), "limpiar"], cwd=RAIZ)


def _espera(video: Path, corte: dict, cuenta: Path | None, modelo: str, tope: float, conversacion: str | None,
            sin_hora: int) -> None:
    """El vídeo, en espera hasta que vuelva el uso de Claude. Antes apaga sus máquinas alquiladas (no se paga una tarjeta
    para esperar horas); deja `espera.json` en su carpeta (lo lee el panel: por qué y hasta cuándo) y duerme. Sigue antes
    de hora si alguien borra ese fichero («Reintentar ahora», en el panel) o si el uso de la cuenta ya se ha reiniciado.
    Sin hora sabida (el servicio saturado, la red caída) prueba a los 10 minutos, luego a los 20, y así hasta 30."""
    _apaga_maquinas(video.name)
    ahora = time.time()
    hasta = corte.get("hasta")
    sabida = bool(isinstance(hasta, (int, float)) and hasta > ahora - 300)
    hasta = (max(float(hasta), ahora) + MARGEN_ESPERA) if sabida else ahora + min(1800.0, float(os.environ.get("FABRICA_ESPERA_SIN_HORA", "600")) * max(1, sin_hora))
    ficha = {"desde": ahora, "hasta": hasta, "tipo": corte.get("tipo") or "", "motivo": corte.get("motivo") or "",
             "hora_sabida": sabida, "conversacion": conversacion, "modelo": modelo, "pid": os.getpid()}
    f = video / ESPERA
    f.write_text(json.dumps(ficha, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    cuando = datetime.fromtimestamp(hasta).strftime("%H:%M" if hasta - ahora < 20 * 3600 else "%d-%m a las %H:%M")
    _apunta_progreso(video, f"⏸ en espera: {ficha['motivo']}. Sigue solo a las {cuando}"
                            + ("" if sabida else " (no se sabe cuándo vuelve: entonces se prueba otra vez)"))
    mirado = ahora
    while time.time() < hasta:
        time.sleep(max(0.2, min(PASO_ESPERA, hasta - time.time())))
        if not f.exists():                               # lo ha borrado el panel: «Reintentar ahora»
            break
        if sabida and time.time() - mirado > 900:        # cada cuarto de hora: ¿ha vuelto ya el uso? (otro plan, un reinicio)
            mirado = time.time()
            d = cupo.leer(cuenta)
            if d.get("disponible") and not cupo.bloqueo(d, modelo, tope, lleno=90):
                break
    f.unlink(missing_ok=True)
    _apunta_progreso(video, "▶ vuelve de la espera")


def producir() -> int:
    nombre = _slug(sys.argv[2])
    video = VIDEOS / nombre
    if not (video / "encargo.json").exists():
        sys.exit(f"no existe {video}: antes, `python fabrica.py nuevo {nombre} ...`")
    e_modelo = json.loads((video / "encargo.json").read_text(encoding="utf-8")).get("modelo")
    modelo = _arg("--modelo", e_modelo or MODELO_DE_ANTES) or MODELO_DE_ANTES
    if e_modelo and modelo != e_modelo:
        print(f"    ojo: el encargo es de {e_modelo} y esta sesión va con {modelo}", flush=True)
    e_esfuerzo = json.loads((video / "encargo.json").read_text(encoding="utf-8")).get("esfuerzo")      # el del encargo; los de antes, high
    esfuerzo = _arg("--esfuerzo", e_esfuerzo if e_esfuerzo in ESFUERZOS else "high")
    max_s = int(float(_arg("--max-min", "300") or 300) * 60)
    hasta = int(_arg("--hasta", "8") or 8)
    if hasta >= 5 and not (video / "escena" / "index.html").is_file() and not _monta_escena(video):
        sys.exit(f"falta la plantilla del motor ({MOTOR / 'plantilla'}): sin ella solo se puede producir --hasta 4")
    master = video / "renders" / f"{nombre}.mp4"
    libro = video / "sesiones.jsonl"
    rc = 1
    cuentas = _cuentas()
    # --cambio <fichero>: aplicar a un vídeo terminado el cambio que pide el dueño (una sola sesión, con su carta)
    cambio = ""
    if _arg("--cambio"):
        try:
            cambio = Path(_arg("--cambio") or "").read_text(encoding="utf-8").strip()
        except OSError:
            cambio = ""
    i_cuenta, retomar, intento = 0, _arg("--retomar"), 0
    cortada_fuera = bool(retomar)
    max_sesiones = int(_arg("--max-sesiones", "5") or 5)
    tope = float(_arg("--tope-cupo", _arg("--tope-fable", "0")) or 0)
    # Las cuentas que han llegado a un límite: qué límite, cuándo vuelve y la conversación que dejó a medias. Cuando no queda
    # ninguna con la que seguir, el vídeo no se da por fallado: espera a la que vuelve antes y sigue con ella.
    paradas: dict[int, dict] = {}
    esperas = sin_hora = 0
    tras_espera = False
    (video / ESPERA).unlink(missing_ok=True)             # una espera vieja (quien esperaba murió): ya estamos aquí
    while intento < max_sesiones:
        if i_cuenta >= len(cuentas):
            if not paradas or esperas >= MAX_ESPERAS or sin_hora >= MAX_SIN_HORA:
                break
            i_cuenta = min(paradas, key=lambda i: paradas[i]["corte"].get("hasta") or 0)
            parada = paradas[i_cuenta]
            paradas.clear()
            esperas += 1
            sin_hora = 0 if parada["corte"].get("hasta") else sin_hora + 1
            _espera(video, parada["corte"], cuentas[i_cuenta], modelo, tope, parada["conversacion"], sin_hora)
            retomar, tras_espera = parada["conversacion"], True
            continue
        cuenta = cuentas[i_cuenta]
        if not tras_espera:
            # antes de lanzar: ¿puede trabajar esta cuenta ahora? (una ventana llena, o el tope del dueño). Al volver de una
            # espera no se pregunta: se prueba, y si el límite sigue ahí lo dirá el CLI con su hora
            lectura = cupo.leer(cuenta)
            b = cupo.bloqueo(lectura, modelo, tope) if lectura.get("disponible") else None
            if b:
                quien = cuenta.name if cuenta else "del CLI"
                tipo = "tope" if b["por"] == "tope" else str(b.get("tipo") or "")
                que = _nombre_limite(tipo, b.get("modelo") or "")
                if tipo == "tope":
                    print(f"    la cuenta {quien} va por el {b['pct']:g} % de su cupo y el tope es {tope:g} %: no se lanza con ella",
                          flush=True)
                else:
                    print(f"    la cuenta {quien} tiene lleno {que} de Claude: no se lanza con ella", flush=True)
                paradas[i_cuenta] = {"conversacion": retomar, "corte": {
                    "tipo": tipo, "hasta": b.get("reinicio"), "motivo": _ha_llegado(tipo, b.get("modelo") or "")}}
                i_cuenta, retomar = i_cuenta + 1, None
                continue
        intento += 1
        retomada = bool(retomar)
        continuar = bool(list(video.glob("sesion-*.jsonl"))) or (video / "ESTADO.md").exists()
        n = len(list(video.glob("sesion-*.jsonl"))) + 1
        registro = video / f"sesion-{n}.jsonl"
        cmd = _claude() + ["-p", "--model", modelo, "--dangerously-skip-permissions", "--output-format", "stream-json", "--verbose"]
        if esfuerzo:
            cmd += ["--effort", esfuerzo]
        if retomar:
            cmd += ["--resume", retomar]        # la misma conversación: no se vuelve a leer todo
        print(f"[{datetime.now():%H:%M:%S}] {nombre}: sesión {n} con {modelo}"
              f" · cuenta {cuenta.name if cuenta else 'la del CLI'}{' · retoma la anterior' if retomar else ' · continúa' if continuar else ''}", flush=True)
        t0 = time.time()
        antes = cupo.apunta(cuenta, f"{nombre} · sesión {n} · empieza")
        final: dict = {}
        limites = _Limites()
        with registro.open("w", encoding="utf-8") as crudo, (video / "progreso.log").open("a", encoding="utf-8") as progreso:
            progreso.write(f"\n===== sesión {n} · {datetime.now():%Y-%m-%d %H:%M:%S} · {modelo} =====\n")
            p = subprocess.Popen(cmd, cwd=RAIZ, env=_entorno(cuenta, modelo), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
            assert p.stdin and p.stdout
            if retomar and tras_espera:
                p.stdin.write("Tu sesión se paró porque la cuenta llegó a un límite de uso de Claude, y ya ha vuelto. Lo que "
                              "estuviera en marcha en ese momento (una orden, un subagente, un render) se perdió sin terminar, y la "
                              "máquina alquilada del vídeo se apagó mientras tanto (la próxima foto pide otra sola). Mira en la "
                              "carpeta del vídeo qué quedó hecho de verdad, pon `ESTADO.md` al día y sigue hasta pasar la puerta "
                              f"{hasta}, todo en primer plano (`run_in_background: false`). No rehagas lo que ya está bien.")
            elif retomar and cortada_fuera:
                cortada_fuera = False
                p.stdin.write(f"Tu sesión se cortó desde fuera (se cerró el proceso que la lanzó) a mitad de lo que hacías: lo que "
                              "estuviera en marcha (una orden, un subagente, un render) se perdió sin terminar. Lo primero, "
                              "`python herramientas/manos.py limpiar` (una máquina que alquilaste puede seguir viva y cobrando). "
                              "Luego mira en la carpeta del vídeo qué quedó hecho de verdad, pon `ESTADO.md` al día y sigue hasta pasar la puerta "
                              f"{hasta}, todo en primer plano (`run_in_background: false`). No rehagas lo que ya está bien.")
            elif retomar:
                p.stdin.write(f"No has terminado: la puerta {hasta} de tu encargo no está pasada (falta lo que deja en la carpeta del "
                              "vídeo). Lo que tuvieras en segundo plano se perdió al cerrar tu turno. Sigue desde donde lo dejaste, todo "
                              "en primer plano (`run_in_background: false`), y no termines hasta pasarla.")
            elif cambio:
                p.stdin.write(_carta_cambio(video, cambio))
            else:
                p.stdin.write(_carta(video, continuar, hasta))
            p.stdin.close()
            tras_espera = False
            sesion_id = None
            ultima_linea = [time.time()]
            callado = [False]

            def vigila_el_silencio(p=p, limites=limites, ultima_linea=ultima_linea, callado=callado) -> None:
                # Rechazado por un límite, el CLI puede no acabar y quedarse esperando él solo: el vídeo parecería atascado,
                # con su máquina alquilada encendida. Si lleva un rato callado desde el rechazo, se corta: la espera la
                # lleva la fábrica (y si sigue trabajando, con uso extra por ejemplo, no se toca)
                while p.poll() is None:
                    time.sleep(min(5.0, max(0.2, SILENCIO_TRAS_RECHAZO / 4)))
                    r = limites.rechazo
                    if r and time.time() - max(float(r.get("visto") or 0), ultima_linea[0]) > SILENCIO_TRAS_RECHAZO:
                        callado[0] = True
                        _mata(p)
                        return

            threading.Thread(target=vigila_el_silencio, daemon=True).start()
            mirado = ultima_buena = time.time()
            for linea in p.stdout:
                ultima_linea[0] = time.time()
                crudo.write(linea)
                crudo.flush()
                try:
                    ev = json.loads(linea)
                except ValueError:
                    continue
                r = _resume(ev)
                if r:
                    progreso.write(f"{datetime.now():%H:%M:%S} {r}\n")
                    progreso.flush()
                if ev.get("type") == "system" and ev.get("subtype") == "init":
                    sesion_id = ev.get("session_id")
                if ev.get("type") == "result":
                    final = ev
                if ev.get("type") == "rate_limit_event":
                    limites.mira(ev.get("rate_limit_info") or {})
                if time.time() - t0 > max_s:
                    _mata(p)
                    final = {"subtype": "cortado", "is_error": True, "result": f"cortado a los {max_s // 60} min"}
                    break
                # cada 5 min (con varios vídeos a la vez, cada 2 min el endpoint de uso contestaba 429); una lectura que
                # falla no corta nada, pero si se pasa 20 min sin ninguna buena se apunta, porque el tope está ciego
                if tope and time.time() - mirado > 300:
                    mirado = time.time()
                    va, _, cual = cupo.del_modelo(cupo.leer(cuenta), modelo)
                    if isinstance(va, (int, float)):
                        ultima_buena = time.time()
                        if va >= tope:
                            _mata(p)
                            final = {"subtype": "cortado", "is_error": True,
                                     "result": f"cortado por el tope de cupo: la cuenta llegó al {va:g} % de su cupo ({cual}; tope {tope:g} %)"}
                            break
                    elif time.time() - ultima_buena > 1200:
                        progreso.write(f"{datetime.now():%H:%M:%S} ⚠ el tope de cupo no puede leer la cuenta desde hace "
                                       f"{(time.time() - ultima_buena) / 60:.0f} min\n")
                        progreso.flush()
            p.wait()
            if callado[0] and not final:
                final = {"subtype": "cortado", "is_error": True,
                         "result": "cortado: usage limit de Claude (rechazó una petición y se quedó esperando)"}
        despues = cupo.apunta(cuenta, f"{nombre} · sesión {n} · acaba")
        c_antes, _, cual = cupo.del_modelo(antes, modelo)
        c_despues = cupo.del_modelo(despues, modelo)[0]
        # Lo que gastó ESTA sesión. Una que retoma la conversación de otra (`--resume`) dice al cerrar lo acumulado en toda
        # la conversación: se le quita lo que ya llevaban las anteriores (si no, un vídeo reanudado sale por el doble)
        acumulado = final.get("total_cost_usd")
        propio = acumulado
        if retomada and acumulado and sesion_id and libro.exists():
            llevaba = 0.0          # (se llamaba `antes`, como la lectura del cupo: una sesión retomada moría aquí abajo)
            for linea in libro.read_text(encoding="utf-8").splitlines():
                try:
                    x = json.loads(linea)
                except ValueError:
                    continue
                if x.get("conversacion") == sesion_id:
                    llevaba = max(llevaba, float(x.get("coste_api_acumulado") or x.get("coste_api_usd") or 0))
            if 0 < llevaba <= acumulado * 1.02:
                propio = max(0.0, acumulado - llevaba)
        fila = {"sesion": n, "cuenta": (cuenta.resolve().name if cuenta else cupo._carpeta(None).resolve().name), "modelo": modelo,
                "esfuerzo": esfuerzo, "minutos": round((time.time() - t0) / 60, 1), "cupo": cual, "cupo_antes": c_antes,
                "cupo_despues": c_despues, "fable_antes": antes.get("fable"), "fable_despues": despues.get("fable"),
                "turnos": final.get("num_turns"), "coste_api_usd": propio, "coste_api_acumulado": acumulado,
                "conversacion": sesion_id, "fin": final.get("subtype"),
                "error": bool(final.get("is_error")), "resultado": str(final.get("result") or "")[:400]}
        with libro.open("a", encoding="utf-8") as f:
            f.write(json.dumps(fila, ensure_ascii=False) + "\n")
        print(f"[{datetime.now():%H:%M:%S}] {nombre}: sesión {n} acabó ({fila['fin']}) en {fila['minutos']} min, {fila['turnos']} turnos"
              f" · máster {'sí' if master.exists() else 'NO'}", flush=True)
        if _hito(video, hasta):
            rc = 0
            break
        corte = _corte(str(final.get("result") or ""), bool(final), bool(final.get("is_error")), limites, cuenta, modelo, tope)
        if corte:
            # (la siguiente cuenta, si la hay, es otra carpeta de la rotación; con --cuenta no hay siguiente: el vídeo espera)
            print(f"    esta cuenta no puede seguir ({corte['motivo']}): "
                  + ("pruebo la siguiente" if i_cuenta + 1 < len(cuentas) else "el vídeo se queda en espera"), flush=True)
            paradas[i_cuenta] = {"corte": corte, "conversacion": sesion_id}
            i_cuenta, retomar = i_cuenta + 1, None
            intento -= 1                                 # parar por un límite no gasta un intento: no ha fallado el vídeo
            continue
        # acabó su turno sin pasar la puerta (casi siempre, «a la espera» de algo): se le dice y sigue en la misma conversación
        print(f"    acabó sin pasar la puerta {hasta}: «{fila['resultado'][:140]}». Se retoma", flush=True)
        retomar = sesion_id if not fila["error"] else None
    (video / ESPERA).unlink(missing_ok=True)
    _apaga_maquinas(nombre)
    if rc == 0 and hasta >= 8 and not cambio and os.environ.get("FABRICA_SIN_ANALISTA") != "1":
        _analiza(video, cuentas[min(i_cuenta, len(cuentas) - 1)], tope)
    return rc


# --- analizar: lo que aprende la fábrica de un vídeo terminado (plan de trabajo, F3) ---

MODELO_ANALISTA = "claude-sonnet-5-6"      # lo decidido por el dueño (27-12-2026): leer y resumir no pide más; gasta la mitad
ESFUERZO_ANALISTA = "low"


def _analiza(video: Path, cuenta: Path | None, tope: float = 0) -> int:
    """Mide el vídeo, lanza al analista (Sonnet, esfuerzo bajo) y pasa lo que propone a las lecciones. Nada de esto para un
    vídeo: si falla o no hay cupo, se dice y el vídeo sigue terminado (`python fabrica.py analizar <nombre>` lo repite)."""
    try:
        fila = aprendizaje.mide(video)
    except Exception as x:                 # noqa: BLE001
        print(f"    analista: no se pudo medir el vídeo ({x})", flush=True)
        return 1
    lectura = cupo.leer(cuenta)
    b = cupo.bloqueo(lectura, MODELO_ANALISTA, tope) if lectura.get("disponible") else None
    if b:
        print("    analista: la cuenta no tiene cupo ahora; se analiza después con `python fabrica.py analizar "
              f"{video.name}`", flush=True)
        return 1
    rel = video.relative_to(RAIZ).as_posix()
    salida = aprendizaje.carpeta() / "propuestas" / f"{video.name}.json"
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.unlink(missing_ok=True)
    papel = (RAIZ / ".claude" / "agents" / "analista.md").read_text(encoding="utf-8").split("---", 2)[-1].strip()
    carta = "\n".join([
        papel, "",
        f"El vídeo: `{rel}/`. Sus medidas:", "```json", json.dumps(fila, ensure_ascii=False, indent=1), "```",
        f"Las lecciones que ya existen (con su id y su estado): `{aprendizaje.carpeta() / 'lecciones.json'}`.",
        f"Escribe tus propuestas en `{salida}` (y nada más), y termina.",
    ])
    cmd = _claude() + ["-p", "--model", MODELO_ANALISTA, "--effort", ESFUERZO_ANALISTA, "--dangerously-skip-permissions",
                       "--output-format", "json"]
    print(f"[{datetime.now():%H:%M:%S}] {video.name}: el analista lee el vídeo ({MODELO_ANALISTA}, esfuerzo bajo)", flush=True)
    t0 = time.time()
    try:
        r = subprocess.run(cmd, input=carta, cwd=RAIZ, env=_entorno(cuenta, MODELO_ANALISTA), capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=1200)
    except subprocess.TimeoutExpired:
        print("    analista: cortado a los 20 min", flush=True)
        return 1
    try:
        fin = json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {}
    except ValueError:
        fin = {}
    try:
        propuesta = json.loads(salida.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        print(f"    analista: no dejó propuestas válidas ({str(fin.get('result') or r.stderr or '')[:160]})", flush=True)
        return 1
    cambios = aprendizaje.registra(video.name, propuesta if isinstance(propuesta, dict) else {})
    # lo que costó, con el resto del vídeo. `sesion` 0: el panel cuenta las sesiones por su número (sesion-N.jsonl) y esta
    # no tiene registro propio; `tipo` dice qué es
    with (video / "sesiones.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"sesion": 0, "tipo": "analista", "modelo": MODELO_ANALISTA, "esfuerzo": ESFUERZO_ANALISTA,
                            "minutos": round((time.time() - t0) / 60, 1),
                            "cuenta": (cuenta.resolve().name if cuenta else cupo._carpeta(None).resolve().name),
                            "coste_api_usd": fin.get("total_cost_usd"), "turnos": fin.get("num_turns"),
                            "fin": fin.get("subtype"), "error": bool(fin.get("is_error"))}, ensure_ascii=False) + "\n")
    print(f"    analista: {len(cambios['nuevas'])} lecciones nuevas, {len(cambios['confirmadas'])} confirmadas, "
          f"{len(cambios['activadas'])} activadas, {len(cambios['biblioteca'])} piezas a la biblioteca", flush=True)
    return 0


def analizar() -> int:
    video = VIDEOS / _slug(sys.argv[2])
    if not (video / "renders" / f"{video.name}.mp4").is_file():
        sys.exit(f"{video.name} no está terminado (falta su máster): el analista mira vídeos terminados")
    return _analiza(video, _cuentas()[0], float(_arg("--tope-cupo", "0") or 0))


# --- estado y seguir ---

def estado() -> int:
    if not VIDEOS.is_dir():
        print("no hay vídeos todavía")
        return 0
    costes = cupo.coste()
    for video in sorted(p for p in VIDEOS.iterdir() if (p / "encargo.json").exists()):
        e = json.loads((video / "encargo.json").read_text(encoding="utf-8"))
        hitos = [("investigación", "investigacion.md"), ("guion", "guion.txt"), ("voz", "voz/voz.wav"), ("planos", "planos.md"),
                 ("escena", "escena/reparto.js"), ("sonido", "audio/mezcla.wav"), ("previa", "renders/previa.mp4"),
                 ("render", "renders/render.mp4"),
                 ("máster", f"renders/{video.name}.mp4"), ("informe", "INFORME.md")]
        hechos = [n for n, f in hitos if (video / f).exists()]
        minutos = 0.0
        if (video / "sesiones.jsonl").exists():
            for linea in (video / "sesiones.jsonl").read_text(encoding="utf-8").splitlines():
                minutos += float(json.loads(linea).get("minutos") or 0)
        c = costes["videos"].get(video.name)
        print(f"{video.name:34} {e['idioma']:6} {MODELOS.get(e.get('modelo') or MODELO_DE_ANTES, e.get('modelo')):9} "
              f"{e['nicho'][:18]:18} llega a: {hechos[-1] if hechos else 'nada':13} "
              f"· {minutos:.0f} min de agente"
              + (f" · {cupo.texto_puntos(c)} = {c['usd']:.2f} $" if c else " · cupo sin medir"))
    return 0


def seguir() -> int:
    f = VIDEOS / _slug(sys.argv[2]) / "progreso.log"
    if not f.exists():
        sys.exit(f"no hay {f}")
    print("\n".join(f.read_text(encoding="utf-8", errors="replace").splitlines()[-int(_arg("-n", "40") or 40):]))
    return 0


def lanzar() -> int:
    nombre = _slug(sys.argv[2])
    video = VIDEOS / nombre
    if not (video / "encargo.json").exists():
        sys.exit(f"no existe {video}")
    log = video / "orquestador.log"
    args = [sys.executable, str(RAIZ / "fabrica.py"), "producir", nombre, *sys.argv[3:]]
    if os.name == "nt":
        # Por WMI: el proceso nace de su servicio, fuera del árbol y del «job» de quien lo lanza, que al cerrarse mata a sus
        # hijos (también a los lanzados con DETACHED_PROCESS). Hereda el entorno del usuario del registro, no el de aquí.
        linea = f'cmd.exe /c "set PYTHONUTF8=1&& {subprocess.list2cmdline(args)} >> "{log}" 2>&1"'
        env = {**os.environ, "FABRICA_LINEA": linea, "FABRICA_DIR": str(RAIZ)}
        r = subprocess.run(["powershell", "-NoProfile", "-Command",
                            "$r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments "
                            "@{CommandLine=$env:FABRICA_LINEA; CurrentDirectory=$env:FABRICA_DIR}; "
                            "Write-Output \"$($r.ReturnValue) $($r.ProcessId)\""],
                           env=env, capture_output=True, text=True)
        rc, _, pid = (r.stdout.strip() + "  ").partition(" ")
        if rc.strip() != "0":
            sys.exit(f"no se pudo lanzar: {r.stdout.strip()} {r.stderr.strip()[-300:]}")
    else:
        with log.open("a", encoding="utf-8") as salida:
            pid = str(subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=salida, stderr=subprocess.STDOUT, cwd=RAIZ,
                                       env={**os.environ, "PYTHONUTF8": "1"}, start_new_session=True).pid)
    print(f"{nombre}: lanzado suelto (proceso {pid.strip()}); su salida, en {log}")
    return 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ordenes = {"nuevo": nuevo, "producir": producir, "estado": estado, "seguir": seguir, "lanzar": lanzar, "analizar": analizar}
    if len(sys.argv) < 2 or sys.argv[1] not in ordenes or (sys.argv[1] in ("nuevo", "producir", "seguir", "lanzar", "analizar") and len(sys.argv) < 3):
        print(__doc__)
        return 2
    return ordenes[sys.argv[1]]()


if __name__ == "__main__":
    sys.exit(main())
