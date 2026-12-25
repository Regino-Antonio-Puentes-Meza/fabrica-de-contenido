"""Los textos para publicar un vídeo, uno por plataforma: YouTube Shorts, TikTok, Instagram Reels y Facebook Reels.

    python publicacion.py <carpeta del vídeo>        comprueba publicacion.json y escribe renders/publicacion/*.txt
    python publicacion.py limites                    lo que admite cada plataforma
    python publicacion.py huecos <carpeta>           cuántos hashtags escribir en cada una (descontados los del canal)

El vídeo es el mismo para todas; lo que cambia es el texto. Lo escribe quien hace el vídeo, en el idioma del vídeo, en
`<carpeta>/publicacion.json`, solo con las plataformas de su encargo (`plataformas` en encargo.json; sin él, las cuatro):

    {"youtube":   {"titulos": ["…", "…", "…"], "texto": "…", "hashtags": ["historia", "ingenieria", "shorts"]},
     "tiktok":    {"texto": "…", "hashtags": ["…", "…", "…"]},
     "instagram": {"texto": "…", "hashtags": ["…", "…", "…"]},
     "facebook":  {"texto": "…", "hashtags": ["…"]}}

Los créditos de la música y los efectos NO se escriben ahí: los añade esta herramienta a cada texto (la licencia los pide en
todos los sitios donde se publica) y cuentan para el límite. Deja `renders/publicacion/<plataforma>.txt` y
`renders/descripcion.txt` (los títulos, la descripción de la primera plataforma y los créditos). `mezcla.py` la vuelve a pasar sola, así
que si cambia un sonido los créditos se ponen al día y los textos no se pierden.

Lo fijo de cada canal lo pone también esta herramienta, del bloque `publicar` del encargo (lo copia el panel del perfil del
canal): `{"youtube": {"hashtags": ["minegocio"], "firma": "Más en minegocio.com"}}`. Los hashtags fijos se añaden a los
que escribe quien hace el vídeo (sin repetir) y cuentan para el tope; la firma va al final del texto, antes de los créditos.
`python publicacion.py huecos <carpeta>` dice cuántos hashtags le quedan por escribir en cada una.

Cada plataforma (sus topes, si lleva título…) está en su fichero de `plataformas/`: si una cambia sus reglas, se cambian
ahí y en ningún sitio más.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plataformas import PLATAFORMAS  # noqa: E402

CREDITO = re.compile(r'^(Music|Sound): ".*" by ')
HASHTAG_MALO = re.compile(r"[\s#.,;:!?¡¿/()\-]")


def _json(ruta: Path, defecto):
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return defecto


def _mide(texto: str) -> int:
    """Como cuentan las plataformas: en unidades UTF-16 (un emoji son dos)."""
    return len(texto.encode("utf-16-le")) // 2


def lista(texto: str, vacia: bool = False) -> list[str]:
    """«youtube,tiktok» → ["youtube", "tiktok"], en el orden de la casa. ValueError si hay alguna que no existe. «ninguna»
    (o nada, con vacia=True) → []: un vídeo de formato libre que no se publica en ninguna."""
    if texto.strip().lower() == "ninguna" or (vacia and not texto.strip()):
        return []
    pedidas = [x.strip().lower() for x in texto.split(",") if x.strip()]
    malas = [x for x in pedidas if x not in PLATAFORMAS]
    if malas or not pedidas:
        raise ValueError(f"plataformas: {', '.join(PLATAFORMAS)} o ninguna" + (f" (no existe: {', '.join(malas)})" if malas else ""))
    return [p for p in PLATAFORMAS if p in pedidas]


def del_encargo(video: Path) -> list[str]:
    """Las del encargo. Sin el campo (un vídeo de antes de que existiera), las cuatro; con una lista vacía, ninguna."""
    encargo = _json(video / "encargo.json", {})
    dadas = encargo.get("plataformas") if isinstance(encargo, dict) else None
    if not isinstance(dadas, list):
        return list(PLATAFORMAS)
    return [p for p in PLATAFORMAS if p in dadas]


def fijos(video: Path) -> dict[str, dict]:
    """Lo fijo del canal para cada plataforma del vídeo: {clave: {"hashtags": [...], "firma": "..."}}."""
    encargo = _json(video / "encargo.json", {})
    dados = encargo.get("publicar") if isinstance(encargo, dict) and isinstance(encargo.get("publicar"), dict) else {}
    salida = {}
    for clave in del_encargo(video):
        d = dados.get(clave) if isinstance(dados.get(clave), dict) else {}
        tags = [str(h).strip().lstrip("#") for h in d.get("hashtags") or [] if str(h).strip().lstrip("#")]
        tags = [h for h in tags if not h.isdigit() and not HASHTAG_MALO.search(h)]
        firma = d.get("firma") if isinstance(d.get("firma"), str) else ""
        salida[clave] = {"hashtags": list(dict.fromkeys(tags)), "firma": firma.strip()}
    return salida


def huecos(video: Path) -> dict[str, tuple[int, int]]:
    """Cuántos hashtags tiene que escribir quien hace el vídeo en cada plataforma, descontados los fijos del canal."""
    salida = {}
    for clave, f in fijos(video).items():
        de, a = PLATAFORMAS[clave]["hashtags"]
        n = len(f["hashtags"])
        salida[clave] = (max(0, de - n), max(0, a - n))
    return salida


def creditos(video: Path) -> str:
    """Los de la música y los efectos que de verdad entraron en la mezcla (creditos.json contra sonido.json)."""
    todos = _json(video / "creditos.json", [])
    plan = _json(video / "sonido.json", {})
    usados = {Path((plan.get("musica") or {}).get("archivo") or "").name} | {Path(e["archivo"]).name for e in plan.get("efectos") or []}
    lineas = []
    for c in todos:
        if c["archivo"] not in usados or c["licencia"] == "CC0":
            continue
        que = "Music" if c["tipo"] == "musica" else "Sound"
        linea = f"{que}: \"{c['titulo']}\" by {c['autor']}, {c['licencia']}"
        # los créditos de antes llevaban también de dónde salía y su página; los de la biblioteca, título, autor y licencia
        if c.get("fuente"):
            linea = linea.replace(f" by {c['autor']},", f" by {c['autor']} ({c['fuente']}),")
        lineas.append(linea + (f" - {c['pagina']}" if c.get("pagina") else ""))
    return "\n".join(lineas)


def _monta(texto: str, hashtags: list[str], cred: str, firma: str = "") -> str:
    return "\n\n".join(x for x in (texto.strip(), firma.strip(), " ".join("#" + h for h in hashtags), cred) if x)


def prepara(video: Path, cred: str | None = None) -> tuple[list[dict], list[str]]:
    """([{clave, nombre, titulos, texto}], fallos). `texto` ya lleva los hashtags y los créditos: es lo que se pega."""
    ruta = video / "publicacion.json"
    if not del_encargo(video):
        return [], []                                 # no se publica en ninguna: no hay textos que pedir
    if not ruta.is_file():
        return [], ["falta publicacion.json"]
    del_canal = fijos(video)
    datos = _json(ruta, None)
    if not isinstance(datos, dict):
        return [], ["publicacion.json no es un JSON válido"]
    cred = creditos(video) if cred is None else cred
    piezas, fallos = [], []
    for clave in del_encargo(video):
        p, d = PLATAFORMAS[clave], datos.get(clave)
        if not isinstance(d, dict):
            fallos.append(f"{clave}: falta")
            continue
        antes = len(fallos)
        texto = d.get("texto") if isinstance(d.get("texto"), str) else ""
        if not texto.strip():
            fallos.append(f"{clave}: falta el texto")
        if re.search(r"(?:^|\s)#[^\W\d]", texto):
            fallos.append(f"{clave}: los hashtags van en «hashtags», no dentro del texto")
        crudos = d.get("hashtags") if isinstance(d.get("hashtags"), list) else []
        tags = [str(h).strip().lstrip("#") for h in crudos]
        malos = [h for h in tags if not h or h.isdigit() or HASHTAG_MALO.search(h)]
        if malos:
            fallos.append(f"{clave}: hashtags que no valen (una palabra, sin espacios ni signos): {malos}")
        if len({h.casefold() for h in tags}) != len(tags):
            fallos.append(f"{clave}: hay hashtags repetidos")
        canal = del_canal.get(clave) or {"hashtags": [], "firma": ""}
        propios = {h.casefold() for h in tags}
        tags = tags + [h for h in canal["hashtags"] if h.casefold() not in propios]      # los fijos del canal, al final
        de, a = p["hashtags"]
        if not de <= len(tags) <= a:
            fijo = len(tags) - len(propios)
            fallos.append(f"{clave}: lleva {len(tags)} hashtags y van de {de} a {a}"
                          + (f" ({fijo} son los fijos del canal: escribe de {max(0, de - fijo)} a {max(0, a - fijo)})" if fijo else ""))
        titulos = []
        if p["titulo"]:
            crudos = d.get("titulos") if isinstance(d.get("titulos"), list) else []
            titulos = [str(t).strip() for t in crudos if str(t).strip()]
            if not titulos:
                fallos.append(f"{clave}: falta al menos un título")
            fallos += [f"{clave}: el título «{t[:40]}…» mide {_mide(t)} y el tope es {p['titulo']}" for t in titulos if _mide(t) > p["titulo"]]
        entero = _monta(texto, tags, cred, canal["firma"])
        if _mide(entero) > p["texto"]:
            fallos.append(f"{clave}: el texto con sus créditos mide {_mide(entero)} y el tope es {p['texto']}: sobran "
                          f"{_mide(entero) - p['texto']} (se recorta el texto; los créditos no se quitan)")
        if len(fallos) == antes:
            piezas.append({"clave": clave, "nombre": p["nombre"], "titulos": titulos, "texto": entero})
    return piezas, fallos


def escribe(video: Path) -> list[str]:
    """Deja los textos en renders/ y devuelve los fallos. Nunca pierde lo que ya estaba escrito a mano en descripcion.txt."""
    cred = creditos(video)
    renders = video / "renders"
    renders.mkdir(parents=True, exist_ok=True)
    piezas, fallos = prepara(video, cred)
    carpeta = renders / "publicacion"
    buenas = {p["clave"]: p for p in piezas}
    for clave in PLATAFORMAS:                       # solo las suyas: un texto viejo con otros créditos no se queda ahí
        f = carpeta / f"{clave}.txt"
        if clave in buenas:
            carpeta.mkdir(exist_ok=True)
            p = buenas[clave]
            f.write_text("\n".join(p["titulos"] + ([""] if p["titulos"] else []) + [p["texto"]]) + "\n", encoding="utf-8")
        else:
            f.unlink(missing_ok=True)
    general = renders / "descripcion.txt"
    if piezas:
        p = piezas[0]
        entero = "\n".join(p["titulos"] + ([""] if p["titulos"] else []) + [p["texto"]])
    else:
        # un vídeo de antes, o a medias: lo escrito a mano se queda y solo se cambian los créditos
        viejo = general.read_text(encoding="utf-8") if general.is_file() else ""
        propio = "\n".join(x for x in viejo.splitlines() if not CREDITO.match(x)).strip()
        entero = "\n\n".join(x for x in (propio, cred) if x)
    general.write_text(entero + ("\n" if entero else ""), encoding="utf-8")
    return fallos


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 2 and not (len(sys.argv) == 3 and sys.argv[1] == "huecos"):
        print((__doc__ or "").strip())
        return 2
    if sys.argv[1] == "limites":
        for clave, p in PLATAFORMAS.items():
            print(f"{clave:10} {p['nombre']:16} texto {p['texto']} · hashtags {p['hashtags'][0]} a {p['hashtags'][1]}"
                  + (f" · título {p['titulo']}" if p["titulo"] else "") + (" · la principal" if p["principal"] else ""))
        return 0
    if sys.argv[1] == "huecos" and len(sys.argv) == 3:
        video = Path(sys.argv[2]).resolve()
        h, f = huecos(video), fijos(video)
        if not h:
            print("este vídeo no se publica en ninguna plataforma: no lleva publicacion.json")
        for clave, (de, a) in h.items():
            print(f"{clave:10} escribe de {de} a {a} hashtags" + (f" (el canal añade: {' '.join('#' + x for x in f[clave]['hashtags'])})"
                                                                   if f[clave]["hashtags"] else "")
                  + (" · el canal firma al final" if f[clave]["firma"] else ""))
        return 0
    video = Path(sys.argv[1]).resolve()
    if not video.is_dir():
        print(f"no existe {video}")
        return 2
    fallos = escribe(video)
    for f in fallos:
        print("  ✗", f)
    if not fallos:
        print(f"{video.name}: textos listos en renders/publicacion/ ({', '.join(del_encargo(video))})")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
