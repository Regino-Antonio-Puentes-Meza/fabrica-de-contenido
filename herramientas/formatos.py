"""El tamaño, la duración y lo que se cuenta en un vídeo, y las cifras que salen de ahí para cada puerta.

    python formatos.py                     los formatos, los tipos de contenido y los tonos
    python formatos.py <carpeta del vídeo> las cifras de ese vídeo (lo que miran las puertas: palabras, planos, subtítulos…)

Todo sale del `encargo.json`, y lo que falta vale lo de siempre: un vídeo de antes (sin `formato`) es un short vertical de
1080x1920, de 55 a 59,5 s, con la historia de la biblia y su tono. Así un encargo viejo da exactamente las cifras de antes.

    "formato":   {"clave": "vertical", "ancho": 1080, "alto": 1920}       (FORMATOS; «libre» con ancho y alto a mano)
    "contenido": {"tipo": "historia", "descripcion": ""}                  (CONTENIDOS; «propio» lo describe quien encarga)
    "tono":      {"clave": "jugueton", "nota": ""}                        (TONOS)
    "duracion_objetivo": 58, "duracion_max": 59.5                         (0 o sin él: sin tope)

**Con plataformas** (el vídeo se publica en alguna de `plataformas/`, todas verticales): 9:16 a la fuerza y por debajo de
60 s siempre (tope de la casa: 59,5). **Sin plataformas** (formato libre): el tamaño y la duración que se quiera, dentro de
LIMITES. Las guías de cada contenido están en `formato/CONTENIDOS.md`; la biblia (`formato/BIBLIA.md`) sigue valiendo para la
imagen y el sonido de todos.
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

FORMATOS = {
    "vertical": {"nombre": "Vertical 9:16", "ancho": 1080, "alto": 1920, "para": "YouTube Shorts, TikTok, Instagram y Facebook Reels"},
    "horizontal": {"nombre": "Horizontal 16:9", "ancho": 1920, "alto": 1080, "para": "YouTube normal, una web, una presentación"},
    "cuadrado": {"nombre": "Cuadrado 1:1", "ancho": 1080, "alto": 1080, "para": "el muro de Instagram o Facebook, anuncios"},
    "retrato": {"nombre": "Retrato 4:5", "ancho": 1080, "alto": 1350, "para": "el muro de Instagram y Facebook"},
    "libre": {"nombre": "Tamaño libre", "ancho": None, "alto": None, "para": "el ancho y el alto que digas"},
}
# Lo que admite el formato libre. El lado más largo, 1920 de momento: más grande se puede, pero el render tarda y cuesta
# mucho más en la máquina alquilada (se subirá cuando se haya medido). Lados pares: lo pide el códec del vídeo.
LIMITES = {"lado_min": 320, "lado_max": 1920, "duracion_min": 5.0, "duracion_max": 180.0}
TOPE_PLATAFORMAS = 59.5            # ningún vídeo para las plataformas llega a 60 s (el dueño, 19-11-2026)

CONTENIDOS = {
    "historia": {"nombre": "Historia con mecanismo", "lema": "Alguien hace algo absurdo, se ríen de él y al final tenía razón",
                 "guia": "formato/BIBLIA.md (§ 3 y § 4)"},
    "explicacion": {"nombre": "Explicación", "lema": "Cómo funciona algo, contado con un personaje y una comparación",
                    "guia": "formato/CONTENIDOS.md § Explicación"},
    "anuncio": {"nombre": "Anuncio", "lema": "Un producto, un servicio o una oferta: problema, solución y qué hacer",
                "guia": "formato/CONTENIDOS.md § Anuncio"},
    "presentacion": {"nombre": "Presentación", "lema": "Una empresa, un proyecto o una persona, en pocas ideas claras",
                     "guia": "formato/CONTENIDOS.md § Presentación"},
    "propio": {"nombre": "A tu manera", "lema": "Lo describes tú: de qué va, cómo se cuenta y cómo acaba",
               "guia": "formato/CONTENIDOS.md § A tu manera"},
}
TONOS = {
    "jugueton": {"nombre": "Juguetón", "carta": "con humor y chispa, como un amigo que cuenta algo increíble (el de la casa)"},
    "serio": {"nombre": "Serio", "carta": "serio y claro, sin chistes; las cifras y los hechos mandan"},
    "epico": {"nombre": "Épico", "carta": "épico y con tensión, como el tráiler de una película"},
    "didactico": {"nombre": "Didáctico", "carta": "didáctico y paciente, como un buen profesor: una idea cada vez"},
    "cercano": {"nombre": "Cercano", "carta": "cercano y cálido, hablando de tú a quien mira"},
    "misterio": {"nombre": "Misterio", "carta": "intrigante, guardando la respuesta hasta el final"},
}
# El ritmo de la casa (formato/BIBLIA.md § 3.5): 3,7 palabras por segundo, de 3,45 a 3,83 en la puerta del guion. En
# español de Latinoamérica la voz va más despacio y se escribe un 3,5 % menos. Con 58/59,5 s salen las cifras de siempre:
# 200-215 palabras (de 190 a 220 en la puerta), de 15 a 25 planos.
PPS_MIN, PPS_IDEAL, PPS_MAX = 3.45, 3.7, 3.83
LENTOS = ("es-419", "es-MX", "es-AR", "es-CO", "es-CL", "es-PE", "es-VE", "es-US")

# Quién habla (el dueño, 27-12-2026: con dos voces marcadas solo sonaba la primera, porque nada decía que fuera un diálogo).
# Se elige en el Estudio y en el perfil, y va en el encargo como "voces": {"modo", "narrador", "reparto": [{personaje, voz}]}.
# No hace falta elegir ninguna voz (el dueño, 28-12-2026): la que falte se elige sola, según quién sea cada personaje
# (herramientas/voces.py). En «diálogo con narrador», la 1.ª de las elegidas es la del narrador.
MODOS_VOCES = {
    "narrador": {"nombre": "Narrador", "lema": "Una sola voz cuenta la historia"},
    "dialogo": {"nombre": "Diálogo", "lema": "Los personajes actúan la escena y hablan entre ellos, sin narrador"},
    "dialogo_narrador": {"nombre": "Diálogo con narrador", "lema": "Un narrador cuenta y los personajes hablan"},
}
# El estilo de la imagen (plan de trabajo, docs/PLAN-DE-TRABAJO.md: F5 y F6). `disponible: False` lo enseña en el panel como
# «Pronto», sin dejar elegirlo. Un encargo de antes, sin `estilo`, es 2D. «3D realista» lo pinta Blender: si en esta máquina se
# puede, lo dice `estilos()`.
ESTILOS = {
    "2d": {"nombre": "2D", "lema": "Personajes de dibujo en un mundo 3D: el de siempre", "disponible": True},
    "3d": {"nombre": "3D", "lema": "Dibujos animados 3D que se giran y andan de perfil y de espaldas", "disponible": True},
    "realista": {"nombre": "3D realista", "lema": "Personas casi de verdad, con telas, luz y clima, pintadas en Blender: tarda horas, no minutos", "disponible": True},
}
# Los que ya no se hacen, y con cuál se hace hoy lo que los pide. Sin esto, un encargo o un perfil de antes pasaría a 2D sin que nadie se enterara.
# «3D detallado» se quitó el 31-12-2026 (docs/PLAN-PERSONAJES.md).
RETIRADOS = {"detallado": ("3D detallado", "3d")}
MAX_PERSONAJES = 6


def estilo_de(pedido) -> tuple[str, str]:
    """(el estilo con que se hace hoy lo que pide un encargo o un perfil, y lo que hay que decirle a quien lo pidió). Solo cambia uno que ya no se
    hace; los demás vuelven tal cual, y sin nada que decir."""
    if pedido not in RETIRADOS:
        return pedido, ""
    nombre, hoy = RETIRADOS[pedido]
    return hoy, f"El estilo «{nombre}» ya no se hace: va en {ESTILOS[hoy]['nombre']}"


def estilos() -> dict:
    """Los estilos tal como están en esta máquina: «3D realista» no se puede elegir donde no hay Blender, y `falta` dice por qué."""
    import taller                          # aquí, y no arriba: a quien solo quiere las cifras de un vídeo no le hace falta
    sin = taller.falta()
    return {k: {**e, "disponible": e["disponible"] and not (k == "realista" and sin), "falta": sin if k == "realista" and e["disponible"] else ""}
            for k, e in ESTILOS.items()}


def escena_hecha(video: Path) -> Path | None:
    """El reparto de un vídeo que ya tiene su escena escrita (la historia, el reparto y algún acto), o None. En «3D realista» van en JSON, y los
    actos también en Python; en los demás, en JavaScript."""
    e = Path(video) / "escena"
    for ext, de_actos in ((".js", (".js",)), (".json", (".json", ".py"))):
        if (e / f"historia{ext}").is_file() and (e / f"reparto{ext}").is_file() and any(f.suffix in de_actos for f in (e / "actos").glob("*")):
            return e / f"reparto{ext}"
    return None


def clave_personaje(nombre: str) -> str:
    """El nombre de un personaje como etiqueta del guion y del motor: «Lucía Pérez» -> «LUCIA_PEREZ» (sin tildes, sin espacios).
    `voz.py` compara las etiquetas así, en minúsculas."""
    import re
    import unicodedata
    s = unicodedata.normalize("NFD", str(nombre or "")).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_").upper()


def valida_reparto(modo: str, voces: list[str], personajes: list[str] | None = None) -> str:
    """'' si el reparto vale; si no, qué falla, dicho para quien lo elige en el panel."""
    if modo not in MODOS_VOCES:
        return "Elige narrador, diálogo o diálogo con narrador"
    voces = [v for v in voces if v]
    if modo == "narrador" and len(voces) > 1:
        return "Con narrador va una sola voz: para varias, elige «Diálogo»"
    if modo != "narrador" and max(len(voces) - (modo == "dialogo_narrador"), len(personajes or [])) > MAX_PERSONAJES:
        return f"Como mucho {MAX_PERSONAJES} personajes"
    vistos = set()
    for p in personajes or []:
        p = str(p or "").strip()
        if not p:
            continue
        k = clave_personaje(p)
        # solo letras, espacios, guion y apóstrofo: el nombre acaba en la carta al director y en el guion
        if not k or len(p) > 24 or not p[0].isalpha() or not all(c.isalpha() or c in " -'" for c in p):
            return f"«{p}» no vale como nombre de personaje: una o dos palabras, sin signos"
        if k == "NARRADOR":
            return "«Narrador» no es un personaje: para eso está «Diálogo con narrador»"
        if k in vistos:
            return f"Dos personajes se llaman igual ({p})"
        vistos.add(k)
    return ""


def reparto(modo: str, voces: list[str], personajes: list[str] | None = None) -> dict:
    """Lo que va en `encargo["voces"]`. `personajes` son los nombres de los que hablan, en el orden de sus voces (sin el
    narrador). Un nombre vacío lo pone el director; un nombre sin voz (puede haber más nombres que voces) la recibe al grabar."""
    voces = [v for v in voces if v]
    nombres = [str(p or "").strip() for p in personajes or []]
    if modo not in MODOS_VOCES or modo == "narrador":
        return {"modo": "narrador", "narrador": voces[0] if voces else "", "reparto": []}
    narrador, resto = ("".join(voces[:1]), voces[1:]) if modo == "dialogo_narrador" else ("", voces)      # sin voz, la de la casa
    resto = resto + [""] * (len(nombres) - len(resto))
    filas = [{"personaje": nombres[i] if i < len(nombres) else "", "voz": v} for i, v in enumerate(resto)]
    return {"modo": modo, "narrador": narrador, "reparto": [x for x in filas if x["personaje"] or x["voz"]]}


def voces_de(encargo: dict) -> dict:
    """El reparto de un encargo. Uno de antes (solo `voz`, una o varias separadas por comas) es de narrador, como siempre:
    con varias, el director decidía, y así se sigue leyendo."""
    v = encargo.get("voces")
    if isinstance(v, dict) and v.get("modo") in MODOS_VOCES:
        return v
    return {"modo": "narrador", "narrador": (str(encargo.get("voz") or "").split(",")[0]).strip(), "reparto": [],
            "antiguo": True}


class ErrorFormato(ValueError):
    pass


def _num(x, defecto: float) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return defecto


def resuelve(clave: str = "vertical", ancho: int | None = None, alto: int | None = None, *, plataformas: bool = True,
             duracion: float | None = None, duracion_max: float | None = None) -> dict:
    """Comprueba lo pedido y devuelve lo que va al encargo: {formato, duracion_objetivo, duracion_max}. ErrorFormato si no vale.
    Con plataformas: vertical 1080x1920 y por debajo de 60 s, siempre. Sin ellas: lo de LIMITES."""
    if clave not in FORMATOS:
        raise ErrorFormato(f"formato: {', '.join(FORMATOS)}")
    if plataformas and clave != "vertical":
        raise ErrorFormato("las plataformas (Shorts, TikTok, Reels) piden vertical 9:16: elige «vertical» o quita las plataformas")
    if clave == "libre":
        if not ancho or not alto:
            raise ErrorFormato("el tamaño libre necesita ancho y alto")
        ancho, alto = int(ancho), int(alto)
    else:
        ancho, alto = FORMATOS[clave]["ancho"], FORMATOS[clave]["alto"]
    L = LIMITES
    for lado in (ancho, alto):
        if not L["lado_min"] <= lado <= L["lado_max"] or lado % 2:
            raise ErrorFormato(f"cada lado, par y de {L['lado_min']} a {L['lado_max']} px (pedido: {ancho}x{alto})")
    if plataformas:
        tope = TOPE_PLATAFORMAS if duracion_max in (None, "") else _num(duracion_max, TOPE_PLATAFORMAS)
        if not 0 < tope <= TOPE_PLATAFORMAS:
            raise ErrorFormato(f"para las plataformas el tope es de {TOPE_PLATAFORMAS:g} s como mucho")
        obj = _num(duracion, 58) if duracion not in (None, "") else min(58.0, tope - 1.5)
        if not 15 <= obj <= tope:
            raise ErrorFormato(f"la duración, de 15 s al tope ({tope:g} s)")
    else:
        tope = _num(duracion_max, 0) if duracion_max not in (None, "") else 0
        obj = _num(duracion, 58) if duracion not in (None, "") else 58.0
        if not L["duracion_min"] <= obj <= L["duracion_max"]:
            raise ErrorFormato(f"la duración, de {L['duracion_min']:g} a {L['duracion_max']:g} s")
        if tope and not obj <= tope <= L["duracion_max"]:
            raise ErrorFormato(f"el tope, de la duración ({obj:g} s) a {L['duracion_max']:g} s (o 0: sin tope)")
        if not tope:
            tope = min(L["duracion_max"], round(obj * 1.1 + 1, 1))   # sin tope dado: un 10 % de margen, nunca sin límite
    return {"formato": {"clave": clave, "ancho": ancho, "alto": alto}, "duracion_objetivo": round(obj, 1), "duracion_max": round(tope, 1)}


def segundo_de(ref, palabras: list[dict]) -> float | None:
    """Un momento del vídeo, en segundos: 'p12' (cuando empieza la palabra 12 de la voz), 'p12f' (cuando acaba), 'p12+0.2', o un número tal
    cual. None si no se entiende o esa palabra no existe."""
    if isinstance(ref, (int, float)) and not isinstance(ref, bool):
        return float(ref)
    m = re.fullmatch(r"p(\d+)(f?)([+-][\d.]+)?", str(ref).strip())
    if not m or int(m.group(1)) >= len(palabras):
        return None
    p = palabras[int(m.group(1))]
    return float(p["fin"] if m.group(2) else p["ini"]) + float(m.group(3) or 0)


def _encargo(video_o_encargo) -> dict:
    if isinstance(video_o_encargo, dict):
        return video_o_encargo
    try:
        e = json.loads((Path(video_o_encargo) / "encargo.json").read_text(encoding="utf-8"))
        return e if isinstance(e, dict) else {}
    except (OSError, ValueError):
        return {}


def forma(ancho: int, alto: int) -> str:
    r = ancho / alto
    return "vertical" if r < 0.9 else "horizontal" if r > 1.1 else "cuadrado"


def subtitulos(ancho: int, alto: int) -> dict:
    """Dónde y cómo de anchos van los subtítulos (lo mismo que hace el motor por defecto: motor/src/subtitulos.js)."""
    f = forma(ancho, alto)
    return {"vertical": {"y": 0.70, "ancho_max": 0.76}, "cuadrado": {"y": 0.78, "ancho_max": 0.84},
            "horizontal": {"y": 0.82, "ancho_max": 0.86}}[f]


def reglas(video_o_encargo) -> dict:
    """Las cifras de un vídeo: tamaño, duraciones, palabras, planos, subtítulos, contenido y tono. Sin `formato` en el
    encargo, las de siempre (vertical, 58/59,5 s, 190-220 palabras, 15-25 planos)."""
    e = _encargo(video_o_encargo)
    f = e.get("formato") if isinstance(e.get("formato"), dict) else {}
    ancho = int(_num(f.get("ancho"), 1080)) or 1080
    alto = int(_num(f.get("alto"), 1920)) or 1920
    clave = f.get("clave") if f.get("clave") in FORMATOS else "vertical"
    obj = _num(e.get("duracion_objetivo"), 58) or 58
    tope = _num(e.get("duracion_max"), TOPE_PLATAFORMAS) if "duracion_max" in e else TOPE_PLATAFORMAS
    minimo = round(max(min(obj - 3, obj * 0.95), 3), 1)
    # Latinoamérica (BIBLIA § 3.5): 185-212 en la puerta y 195-210 lo ideal, frente a 190-220 y 200-215
    lmin, lmax, limax = (0.975, 0.963, 0.978) if e.get("idioma") in LENTOS else (1.0, 1.0, 1.0)
    techo = (tope or obj * 1.1) - (2 if obj > 20 else 0.5)
    palabras = (int(round(minimo * PPS_MIN * lmin)), int(round(techo * PPS_MAX * lmax)))
    ideal = (int(round(obj * PPS_MIN * lmin)), int(round(obj * PPS_IDEAL * limax)))
    planos = (max(1, math.ceil(obj / 3.9)), max(2, round(obj / 2.3)))
    contenido = e.get("contenido") if isinstance(e.get("contenido"), dict) else {}
    tipo = contenido.get("tipo") if contenido.get("tipo") in CONTENIDOS else "historia"
    tono = e.get("tono") if isinstance(e.get("tono"), dict) else {}
    clave_tono = tono.get("clave") if tono.get("clave") in TONOS else "jugueton"
    plataformas = e.get("plataformas") if isinstance(e.get("plataformas"), list) else ["(las cuatro: encargo de antes)"]
    return {
        "formato": clave, "nombre": FORMATOS[clave]["nombre"], "ancho": ancho, "alto": alto, "forma": forma(ancho, alto),
        "plataformas": bool(plataformas), "duracion_objetivo": obj, "duracion_min": minimo, "duracion_max": tope,
        "palabras": palabras, "palabras_ideal": ideal, "planos": planos, "subtitulos": subtitulos(ancho, alto),
        "zonas_seguras": bool(plataformas), "estilo": s if (s := estilo_de(e.get("estilo"))[0]) in ESTILOS else "2d",
        "idioma": re.sub(r"[^\w-]", "", str(e.get("idioma") or "")),
        "contenido": tipo, "contenido_nombre": CONTENIDOS[tipo]["nombre"], "guia": CONTENIDOS[tipo]["guia"],
        "contenido_descripcion": (contenido.get("descripcion") or "").strip(),
        "tono": clave_tono, "tono_carta": TONOS[clave_tono]["carta"], "tono_nota": (tono.get("nota") or "").strip(),
    }


def de_siempre(r: dict) -> bool:
    """Si el vídeo es el short de siempre (vertical para las plataformas, historia, unos 58 s): la skill vale tal cual."""
    return r["formato"] == "vertical" and r["plataformas"] and r["contenido"] == "historia" and 55 <= r["duracion_objetivo"] <= 59.5


def texto(r: dict) -> str:
    """Las cifras, para leerlas (lo que imprime `python formatos.py <vídeo>`)."""
    lineas = [
        f"formato        {r['nombre']}: {r['ancho']}x{r['alto']} ({r['forma']})",
        f"duración       unos {r['duracion_objetivo']:g} s · " + (f"de {r['duracion_min']:g} a {r['duracion_max']:g} s (la voz no pasa del tope)"
                                                                if r["duracion_max"] else f"{r['duracion_min']:g} s como mínimo, sin tope"),
        f"palabras       {r['palabras_ideal'][0]} a {r['palabras_ideal'][1]} lo ideal · la puerta del guion: de {r['palabras'][0]} a {r['palabras'][1]}",
        f"planos         {r['planos'][0]} como mínimo, unos {r['planos'][1]} como mucho",
        f"subtítulos     y {r['subtitulos']['y']:.2f} de la altura, ancho máximo {r['subtitulos']['ancho_max']:.0%}",
        f"zonas seguras  {'sí: las de § 5.5 de la biblia (botones de las plataformas)' if r['zonas_seguras'] else 'no (no va a las plataformas): todo el cuadro es útil'}",
        f"contenido      {r['contenido_nombre']} · guía: {r['guia']}",
        f"tono           {r['tono_carta']}" + (f" · nota: {r['tono_nota']}" if r["tono_nota"] else ""),
    ]
    if r["contenido_descripcion"]:
        lineas.append(f"lo que pide    {r['contenido_descripcion']}")
    if de_siempre(r):
        lineas.append("(el short de siempre: las cifras de la skill valen tal cual)")
    return "\n".join(lineas)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) == 1:
        print("formatos:")
        for k, f in FORMATOS.items():
            print(f"  {k:11} {f['nombre']:18} {(str(f['ancho']) + 'x' + str(f['alto'])) if f['ancho'] else 'a mano':10} {f['para']}")
        print("contenidos:")
        for k, c in CONTENIDOS.items():
            print(f"  {k:13} {c['nombre']:24} {c['lema']}")
        print("tonos:")
        for k, t in TONOS.items():
            print(f"  {k:11} {t['carta']}")
        print("voces:")
        for k, m in MODOS_VOCES.items():
            print(f"  {k:17} {m['nombre']:22} {m['lema']}")
        print("estilos:")
        for k, e in estilos().items():
            print(f"  {k:9} {e['lema']}{'' if e['disponible'] else ' (' + (e['falta'] or 'pronto') + ')'}")
        return 0
    video = Path(sys.argv[1]).resolve()
    if not (video / "encargo.json").is_file():
        print(f"no hay encargo.json en {video}")
        return 2
    print(texto(reglas(video)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
