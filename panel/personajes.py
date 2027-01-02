"""Los personajes principales (Key, Regi y los que se guarden), los muñecos de la casa y la memoria del «3D realista», para las pantallas del panel.

La galería es `herramientas/principales.py` y la memoria, `herramientas/memoria.py`: aquí solo está lo que el panel les añade.

- **La decisión** «¿Guardar como personaje principal?»: se toma en la pantalla Personajes, o en el Estudio al elegir a alguien nuevo para
  un vídeo. Marcada, su maestro queda congelado en la galería con el nombre que se le dé; sin marcar, solo sale en ese vídeo (su copia va
  en el encargo) y no se vuelve a preguntar.
- **La voz** de cada uno, por idioma: la que se elige en la pantalla o, al entrar en la galería, la que mejor le va (herramientas/voces.py).
  Oírla no gasta: es la muestra que da Cartesia. No es parte de su maestro.
- **Desde una foto**: Claude lee los rasgos (`desde_foto.py`, que no la guarda en ningún sitio), sale uno nuevo que se le parece y se corrige con palabras, o
  comparando otra vez la foto con su retrato, antes de decidir si se guarda.
- **Los retratos**: los hace Blender (`motor/taller/estudio/maestro.py`) si esta máquina lo tiene, de uno en uno y en segundo plano. Si hay un vídeo
  pintándose, le deja pasar entre dos fotogramas. Sin Blender, la pantalla dibuja a cada uno con sus colores y dice la orden para hacerlos en otra. Dónde
  está y a quién le toca: `herramientas/taller.py`.
- **Los muñecos** (`herramientas/munecos.py`: Catalejo, Ocurrencio, Yavoy, Farándula, Edredona y los que se creen) pasan por la misma pregunta y se eligen en el
  mismo menú, pero van aparte: solo existen en «3D», su diseño y su voz quedan fijos al guardarlos, y su foto la hace el navegador de esta máquina.
"""
from __future__ import annotations

import os
import re
import subprocess
import threading
import time
from pathlib import Path

from nucleo import DATOS, RAIZ, SIN_VENTANA, mtime
import desde_foto as FOTO
import modelos
import idiomas  # noqa: E402   (de herramientas/, que nucleo pone en la ruta)
import memoria  # noqa: E402
import munecos  # noqa: E402
import parecido  # noqa: E402
import principales  # noqa: E402
import taller  # noqa: E402
import voces  # noqa: E402

MAESTRO = RAIZ / "motor" / "taller" / "estudio" / "maestro.py"
MAX_POR_VIDEO = 6
_cerrojo = threading.RLock()
_retratos: dict = {"en_marcha": False, "otra": False, "espera": False, "desde": 0.0, "ultimo": None}
_obrador = threading.RLock()                    # hacer un muñeco tarda unos segundos: van de uno en uno, sin parar a los demás personajes
_fotos: dict = {"en_marcha": False, "otra": False, "ultimo": None}
_parecidos: dict[str, dict] = {}


# ------------------------------------------------------------------------------------------------ lo que se enseña

def _con_foto(x: dict) -> dict:
    """La miniatura lleva su fecha: así, cuando se rehace, el navegador pide la nueva."""
    f = principales.foto(x["id"])
    return {**x, "foto": int(mtime(f)) if f else 0}


def elenco() -> dict:
    """Lo que necesita el Estudio para elegir: los principales y los nuevos que esperan la pregunta; y aparte los muñecos, que solo existen en «3D»."""
    corto = ("id", "nombre", "nombre_sugerido", "sexo", "descripcion", "colores", "foto", "tipo", "solo", "especie", "caracter")
    suya = lambda x: {i: {k: v.get(k) for k in ("nombre", "genero", "por")} for i, v in x["voces"].items()}      # noqa: E731
    breve = lambda x, voz=True: {**{k: x.get(k) for k in corto if k in x}, **({"voces": suya(x)} if voz else {})}      # noqa: E731
    r: dict = {"principales": [], "nuevos": [], "munecos": {"principales": [], "nuevos": []}}
    try:                                       # una ficha rota no puede dejar el panel sin arrancar, ni la de un muñeco quitar a los demás
        r |= {"principales": [breve(x) for x in map(_con_foto, principales.lista())], "nuevos": [breve(x, False) for x in map(_con_foto, principales.nuevos_publico())]}
    except Exception as e:                     # noqa: BLE001
        r["error"] = str(e)[:200]
    try:
        r["munecos"] = {"principales": [breve(_muneco(f)) for f in munecos.todos()], "nuevos": [breve(_muneco(f)) for f in munecos.nuevos()]}
    except Exception as e:                     # noqa: BLE001
        r["error"] = str(e)[:200]
    return r


def vivos(ids, estilo: str | None = None) -> list[str]:
    """De una lista guardada en un perfil, los que siguen en la galería. Con `estilo`, solo los que existen en él: un muñeco, solo en «3D»."""
    g = elenco()
    hay = {x["id"] for x in [*g["principales"], *(g["munecos"]["principales"] if estilo in (None, munecos.ESTILO) else [])]}
    return [i for i in ids or [] if i in hay]


def datos() -> dict:
    ps, ns = [_con_foto(x) for x in principales.lista()], [_con_foto(x) for x in principales.nuevos_publico()]
    por_que = no_puede_retratar()
    return {"principales": ps, "nuevos": ns, "quitados": principales.quitados(),
            "retratos": {"puede": not por_que, "por_que": por_que, "haciendo": _retratos["en_marcha"], "espera": _retratos["espera"], "ultimo": _retratos["ultimo"],
                         "faltan": sum(not x["foto_al_dia"] for x in [*ns, *ps])}}


def _muneco(f: dict) -> dict:
    """Uno de los muñecos, para las pantallas: lo público, con la fecha de su foto."""
    foto = munecos.foto(f["id"])
    x = munecos.publico(f)
    for q in x["vestuario"]:
        q["foto"] = int(mtime(munecos.foto(f["id"], q["nombre"]))) if q["foto"] else 0
    return {**x, "foto": int(mtime(foto)) if foto else 0, "foto_al_dia": bool(foto)}      # al cambiar el diseño se borra: la que hay es la suya


def _de_cerca(f: dict) -> dict:
    """Y con el personaje conocido al que más se parece, y en qué: que se vea que es nuestro. Se mide una vez por diseño."""
    k = munecos._huella(f)
    if k not in _parecidos:
        try:
            _parecidos[k] = {**munecos.originalidad(f), "paleta": munecos.paleta(f)}
        except Exception:                      # noqa: BLE001 — sin numpy, o con una ficha rota: lo que se midió al hacerlo
            _parecidos[k] = {**(f.get("parecido") or {}), "paleta": [f["colores"][x] for x in ("principal", "piel", "arriba", "segundo", "pelo", "claro", "iris") if x in f["colores"]]}
    p = _parecidos[k]
    return {**_muneco(f), "paleta": p["paleta"], "parecido": {**{x: p.get(x) for x in ("pasa", "con", "de", "cuantos")}, "en": [parecido.DICE[x] for x in p["en"]], "tope": parecido.TOPE} if p.get("con") else None}


def datos_munecos() -> dict:
    haciendo = _fotos["en_marcha"]             # antes de mirar qué fotos hay: si acaba una mientras tanto, la pantalla vuelve a preguntar en vez de quedarse sin ella
    ps, ns, por_que = [_de_cerca(f) for f in munecos.todos()], [_de_cerca(f) for f in munecos.nuevos()], munecos.no_puede_retratar()
    return {"principales": ps, "nuevos": ns, "quitados": munecos.quitados(), "limites": {"velocidad": munecos.VELOCIDAD, "tono": munecos.TONO, "espera": munecos.ESPERA},
            "retratos": {"puede": not por_que, "por_que": por_que, "haciendo": haciendo, "ultimo": _fotos["ultimo"], "faltan": sum(not x["foto"] for x in (*ns, *ps))}}


def _claro(texto: str) -> str:
    """Un aviso de las voces, dicho para el panel: sin clave no hay catálogo, y la clave se pone en Ajustes."""
    return "Falta la clave de Cartesia: ponla en Ajustes para poder elegirle una voz" if "CARTESIA_API_KEY" in texto else texto[:1].upper() + texto[1:]


def propone_voces(quien: str, idioma: str) -> dict:
    r = principales.propone_voces(quien, idioma)
    return {**r, "aviso": _claro(r["aviso"])}


def muestra(idioma: str, voz: str) -> tuple[Path | None, str, str]:
    """La muestra de una voz, por su nombre o su id: (el fichero, qué audio es, por qué no la hay)."""
    x = voces.busca(idioma, voz) if idioma in idiomas.IDIOMAS and voz else {"id": ""}
    if not voces.ID.fullmatch(x["id"]):
        return None, "", "Esa voz no está en el catálogo de Cartesia"
    try:
        f = voces.muestra(x["id"])
    except ValueError as e:
        return None, "", str(e)[:1].upper() + str(e)[1:]
    except Exception as e:                     # noqa: BLE001 — sin clave, sin red, o Cartesia no contesta
        falta = "Falta la clave de Cartesia: ponla en Ajustes" if e.__class__.__name__ == "FaltaClave" else f"Cartesia no dio la muestra ({str(e)[:80]})"
        return None, "", falta
    return (f, voces.TIPOS[f.suffix], "") if f else (None, "", "Cartesia no tiene muestra de esta voz")


def propone_voces_muneco(quien: str, idioma: str) -> dict:
    r = munecos.propone_voces(quien, idioma)
    return {**r, "aviso": _claro(r["aviso"])}


def muestra_muneco(quien: str, idioma: str, voz: str = "", velocidad: str = "", tono: str = "") -> tuple[Path | None, str]:
    """Cómo suena un muñeco, o cómo sonaría con otra voz, otra velocidad u otro tono: (el fichero, por qué no lo hay). No gasta."""
    try:
        return munecos.muestra(quien, idioma, voz[:80], **{k: float(v) for k, v in (("velocidad", velocidad), ("tono", tono)) if v}), ""
    except ValueError as e:
        return None, _claro(str(e)) if "convert" not in str(e) else "La velocidad y el tono son números"
    except Exception as e:                     # noqa: BLE001 — sin clave, sin red, o Cartesia no contesta
        return None, "Falta la clave de Cartesia: ponla en Ajustes" if e.__class__.__name__ == "FaltaClave" else f"Cartesia no dio la muestra ({str(e)[:80]})"


# ------------------------------------------------------------------------------------------------ lo que se hace

def _dicho(d: dict, k: str, tope: int) -> str:
    return " ".join(str(d.get(k) or "").split())[:tope]


def _sin_muneco(nombre: str) -> None:
    """Un nombre es de uno solo: el de un muñeco no lo lleva una persona, que la idea que lo nombre no sabría a quién llamar. Tampoco el de uno de la fábrica que
    se haya quitado, que puede volver. (Al revés lo mira `munecos._nombre_libre`.)"""
    q = principales.slug(nombre)
    if q and (munecos.busca(nombre) or any(q in (x["id"], principales.slug(x["nombre"])) for x in munecos.quitados())):
        raise ValueError(f"ya hay un muñeco que se llama «{nombre}»")


def _con_voz(quien: str, d: dict, avisos: list[str]) -> None:
    """Al entrar en la galería, su voz en el idioma de la pantalla: la que se eligió o la que mejor le va. Si no se puede (sin catálogo de
    Cartesia), entra sin ella y se dice: la tendrá en su primer diálogo."""
    idioma = _dicho(d, "idioma", 10)
    if idioma not in idiomas.IDIOMAS:
        return
    try:
        aviso = principales.elige_voz(quien, idioma, _dicho(d, "voz", 80) or "auto", d.get("a_proposito") is True)[1]
    except ValueError as e:
        aviso = str(e)
    if aviso:
        avisos.append(_claro(aviso))


def haz(d: dict) -> dict:
    """Una acción de la pantalla Personajes. Devuelve la galería como queda, con `avisos` (lo que no se entendió) y `dice`. ValueError si no se puede."""
    que, quien, nombre = str(d.get("accion") or ""), _dicho(d, "id", 80), _dicho(d, "nombre", 60)
    avisos: list[str] = []
    retrata_luego = False
    if que in ("crea", "guarda", "voz"):
        idiomas.catalogo()                     # por si hay que pedirlo a Cartesia: fuera del cerrojo, que puede tardar
    if que in ("crea", "guarda", "renombra"):
        _sin_muneco(nombre)
    with _cerrojo:
        if que == "crea":
            r = principales.de_indicaciones(str(d.get("texto") or "").strip()[:600], nombre, bool(d.get("principal")))
            avisos, retrata_luego = r["avisos"], True
            if "ficha" in r:
                _con_voz(r["ficha"]["id"], d, avisos)
            dice = f"{r['ficha']['nombre']} ya es un personaje principal" if "ficha" in r else "Creado: decide si se guarda como principal"
        elif que == "guarda":
            f = principales.decide(quien, True, nombre or None)
            _con_voz(f["id"], d, avisos)
            dice, retrata_luego = f"{f['nombre']} ya es un personaje principal", True
        elif que == "voz":                     # su voz en un idioma: un nombre, «auto» (la que mejor le va) o nada (se queda sin ella)
            idioma = _dicho(d, "idioma", 10)
            try:
                f, aviso = principales.elige_voz(quien, idioma, _dicho(d, "voz", 80), d.get("a_proposito") is True)
            except ValueError as e:
                raise ValueError(_claro(str(e))) from None
            avisos, v = [_claro(aviso)] if aviso else [], f["voces"].get(idioma)
            dice = f"{f['nombre']} habla con «{v['nombre']}»" if v else f"{f['nombre']} ya no tiene voz en ese idioma"
        elif que == "descarta":
            principales.decide(quien, False)
            dice = "No se guarda: se queda solo donde ya salió"
        elif que == "renombra":
            dice = f"Ahora se llama {principales.renombra(quien, nombre)['nombre']}"
        elif que == "edita":
            c = d.get("cambios") if isinstance(d.get("cambios"), dict) else {}
            c = {k: v for k, v in c.items() if k in ("descripcion", "nota", "ropa", "vestuario", "maestro")}
            if not c:
                raise ValueError("no hay nada que cambiar")
            r = principales.edita(quien, c)
            avisos, retrata_luego = r["avisos"], not r["ficha"]["foto_al_dia"]
            dice = f"{r['ficha']['nombre']}: guardado"
        elif que == "corrige":                 # uno nuevo, antes de guardarlo: «la nariz un poco más ancha, sin gafas»
            avisos, retrata_luego = principales.corrige(quien, str(d.get("texto") or "").strip()[:300])["avisos"], True
            dice = "Corregido"
        elif que == "deshace":
            dice, retrata_luego = f"{principales.deshace(quien)['nombre']} vuelve a como estaba", True
        elif que == "elimina":
            dice = f"{principales.elimina(quien)} ya no está en la galería"
        elif que == "restaura":
            dice, retrata_luego = f"De vuelta: {', '.join(principales.restaura(quien or None)) or 'nadie'}", True
        elif que == "retrata":
            if (por_que := no_puede_retratar()):
                raise ValueError(por_que)
            dice, retrata_luego = "Blender está haciendo los retratos", True
        else:
            raise ValueError("acción desconocida")
        if retrata_luego:
            retrata()
        return {"ok": True, "dice": dice, "avisos": avisos, **datos()}


def _voz_fija(quien: str, d: dict, avisos: list[str]) -> None:
    """Al guardar un muñeco, su voz en el idioma de la pantalla: la que se eligió, o la que mejor le va si no traía ya la de su escena. Desde aquí es la suya."""
    idioma, voz = _dicho(d, "idioma", 10), _dicho(d, "voz", 80)
    if idioma not in idiomas.IDIOMAS:
        return
    try:
        aviso = munecos.elige_voz(quien, idioma, voz, True, **_como(d))[1] if voz else munecos.asegura_voz(quien, idioma)[1]
    except ValueError as e:
        aviso = str(e)
    if aviso:
        avisos.append(_claro(aviso))


def _como(d: dict) -> dict:
    """Velocidad, tono y espera, los que vengan. Que valgan lo mira munecos.py."""
    return {k: d[k] for k in ("velocidad", "tono", "espera") if d.get(k) is not None}


def haz_muneco(d: dict) -> dict:
    """Una acción sobre un muñeco, en la pantalla Personajes o en el Estudio. Devuelve cómo quedan todos, con `avisos` (lo que no se entendió o no se sabe hacer),
    `dice` y su `id`. ValueError si no se puede. Crear o corregir uno tarda unos segundos: se modela y se mide que no se parezca a nadie."""
    que, quien, nombre, texto = str(d.get("accion") or ""), _dicho(d, "id", 80), _dicho(d, "nombre", 60), _dicho(d, "texto", 600)
    avisos: list[str] = []
    f: dict | None = None
    if que in ("crea", "guarda", "voz", "pais"):
        idiomas.catalogo()                     # fuera del cerrojo, como en `haz`
    try:
        with _obrador:
            if que == "crea":
                r = munecos.crea(texto, nombre, principal=d.get("principal") is True, estilo=_dicho(d, "estilo", 12))
                f, avisos = r["ficha"], [_claro(x) for x in r["avisos"]]
                if f.get("espera"):
                    dice = f"{f['nombre']} está hecho: míralo y decide si se guarda como principal"
                else:
                    _voz_fija(f["id"], d, avisos)
                    dice = f"{f['nombre']} ya es un personaje principal"
            elif que == "guarda":
                f = munecos.decide(quien, True, nombre or None)
                _voz_fija(f["id"], d, avisos)
                dice = f"{f['nombre']} ya es un personaje principal: su diseño y su voz quedan fijos"
            elif que == "descarta":
                munecos.decide(quien, False)
                dice = "No se guarda: se queda solo donde ya salió"
            elif que == "corrige":             # uno nuevo, antes de guardarlo: «las orejas más largas; sin pañuelo»
                r = munecos.corrige(quien, texto[:300])
                f, avisos, dice = r["ficha"], [_claro(x) for x in r["avisos"]], "Corregido"
            elif que == "deshace":
                f = munecos.deshace(quien)
                dice = f"{f['nombre']} vuelve a como estaba"
            elif que == "renombra":
                f = munecos.renombra(quien, nombre)
                dice = f"Ahora se llama {f['nombre']}"
            elif que == "edita":
                f = munecos.edita(quien, d["cambios"] if isinstance(d.get("cambios"), dict) else {})
                dice = f"{f['nombre']}: guardado"
            elif que == "voz":                 # su voz en un idioma, o cómo la usa. Está fija: cambiarla es a propósito (`a_proposito`)
                idioma = _dicho(d, "idioma", 10)
                f, aviso = munecos.elige_voz(quien, idioma, _dicho(d, "voz", 80), d.get("a_proposito") is True, **_como(d))
                avisos, v = [_claro(aviso)] if aviso else [], munecos.voz_de(f, idioma)
                dice = f"{f['nombre']} habla con «{v['nombre']}»" if v else f"{f['nombre']} ya no tiene voz en ese idioma: se le busca la primera vez que hable"
            elif que == "pais":                # de dónde es su voz en un idioma, o la del acento de cada vídeo
                if not isinstance(d.get("pais"), str):
                    raise ValueError("falta decir de qué país es su voz")
                f, aviso = munecos.pais(quien, _dicho(d, "idioma", 10), _dicho(d, "pais", 10))
                avisos, dice = [_claro(aviso)] if aviso else [], f"{f['nombre']}: su voz ya es {'de allí' if d.get('pais') else 'la del acento de cada vídeo'}"
            elif que == "ropa":                # su vestuario: guardar o quitar un conjunto (`cambios`: {nombre: frase o null}) y con cuál sale siempre (`puesto`)
                cambios = {str(k)[:60]: None if v is None else str(v)[:300] for k, v in list(d["cambios"].items())[:munecos.MAX_CONJUNTOS]} if isinstance(d.get("cambios"), dict) else None
                if cambios is None and not isinstance(d.get("puesto"), str):
                    raise ValueError("falta decir qué ropa se le cambia")
                f, avisos = munecos.vestuario(quien, cambios, _dicho(d, "puesto", 60) if "puesto" in d else None)
                avisos, dice = [_claro(x) for x in avisos], f"{f['nombre']} sale {'con «' + f['puesto'] + '»' if f.get('puesto') else 'con su ropa de siempre'}" if "puesto" in d else f"El vestuario de {f['nombre']} está al día"
            elif que == "elimina":
                dice = f"{munecos.elimina(quien)} ya no está en la galería"
            elif que == "restaura":
                dice = f"De vuelta: {', '.join(munecos.restaura(quien or None)) or 'nadie'}"
            elif que == "retrata":
                if (por_que := munecos.no_puede_retratar()):
                    raise ValueError(por_que)
                dice = "Se están haciendo los retratos"
            else:
                raise ValueError("acción desconocida")
    except ImportError:                        # el instalador lo pone; en un ordenador cualquiera puede faltar
        raise ValueError("Para hacer un muñeco, a este servidor le falta numpy") from None
    except ValueError as e:
        raise ValueError(_claro(str(e))) from None
    retrata_munecos()
    return {"ok": True, "id": (f or {}).get("id") or quien, "dice": dice, "avisos": avisos, **datos_munecos()}


def desde_foto(d: dict, **claude) -> dict:
    """Uno nuevo a partir de las fotos de la petición; o, con `id`, el que ya se hizo con ellas comparado con su retrato y corregido. `claude`: con qué se lee
    (desde_foto.lee). Devuelve la galería, como `haz`, con el `id`. Claude tarda de medio a un par de minutos: va fuera del cerrojo."""
    quien, fotos = _dicho(d, "id", 80), FOTO.fotos_de(d)
    if not quien:
        x = FOTO.lee(fotos, _dicho(d, "sexo", 10), **claude)
        with _cerrojo:
            r = principales.de_indicaciones(x["campos"], origen="imagen", dice=x["descripcion"])
        quien, avisos, dice = r["nuevo"]["id"], [*x["avisos"], *r["avisos"]], "Creado a partir de la foto: míralo y corrígelo si hace falta"
    else:
        uno = next((x for x in principales.nuevos_publico() if x["id"] == quien), None)
        f = principales.foto(quien) if uno and uno["foto_al_dia"] else None
        if not f:
            raise ValueError("Espera a que esté su retrato para compararlo" if uno else "Ese personaje ya no espera respuesta")
        x, avisos = FOTO.compara(fotos, f.read_bytes(), **claude), []
        if x["campos"]:
            with _cerrojo:
                avisos = principales.corrige(quien, x["campos"])["avisos"]
        dice = f"Corregido{': ' + x['nota'] if x['nota'] else ''}" if x["campos"] else "Claude no ve nada importante que cambiarle"
    retrata()
    return {"ok": True, "id": quien, "dice": dice, "avisos": avisos, **datos()}


# ------------------------------------------------------------------------------------------------ del Estudio al encargo

def prepara(ideas: list[dict]) -> tuple[list[dict], list[str]]:
    """Antes de crear una tanda de vídeos: comprueba que los elegidos existen y guarda en la galería a los nuevos que van marcados
    (`guardar`: {id: nombre}). Devuelve las ideas con sus ids de ahora y los nuevos sin marcar, que solo valen para estos vídeos."""
    elegidos = list(dict.fromkeys(x for i in ideas for x in i.get("principales") or []))
    if not elegidos:
        return ideas, []
    for i in ideas:
        if i.get("estilo") and (no := munecos.fuera_de_estilo(i.get("principales"), i["estilo"])):
            raise ValueError(no)
    with _obrador, _cerrojo:
        esperan, de_tela = {n["id"]: n for n in principales.nuevos_publico()}, {f["id"]: f for f in munecos.nuevos()}
        guardar = {k: v for i in ideas for k, v in (i.get("guardar") or {}).items() if k in elegidos and (k in esperan or k in de_tela)}
        for x in elegidos:
            if x not in esperan and x not in de_tela and not principales.busca(x) and not munecos.busca(x):
                raise ValueError(f"El personaje «{x}» ya no está en la galería: elígelo otra vez")
        nombres = []                           # todos valen, o no se guarda ninguno
        for k, v in guardar.items():
            if k in de_tela:
                nombres.append(munecos._nombre_libre(v or de_tela[k]["nombre"]))
            else:
                nombres.append(principales._nombre_libre(v or esperan[k]["nombre_sugerido"]))
                _sin_muneco(nombres[-1])
        if len({principales.slug(n) for n in nombres}) < len(nombres):
            raise ValueError("Dos personajes nuevos no pueden llamarse igual")
        ahora = {k: (munecos if k in de_tela else principales).decide(k, True, n)["id"] for k, n in zip(guardar, nombres)}
    if any(k in esperan for k in ahora):
        retrata()
    if any(k in de_tela for k in ahora):       # su voz se le pone al crear el vídeo, en su idioma (munecos.elenco)
        retrata_munecos()
    return ([{**i, "principales": [ahora.get(x, x) for x in i["principales"]]} if i.get("principales") else i for i in ideas],
            [x for x in elegidos if (x in esperan or x in de_tela) and x not in ahora])


def descarta(sueltos: list[str]) -> None:
    """Creados ya sus vídeos (que llevan su copia), los nuevos que nadie quiso guardar dejan de preguntar."""
    for x in sueltos:
        for galeria in (principales, munecos):
            try:
                galeria.decide(x, False)
            except ValueError:
                pass


def sin_salir(texto: str, estilo: str) -> str:
    """El aviso para quien nombra a un muñeco en la idea de un vídeo de otro estilo, donde no sale («» si no hay nada que decir)."""
    quien = [] if estilo == munecos.ESTILO else [f["nombre"] for f in munecos.nombrados(texto)]
    return f"{' y '.join(quien)} solo {'salen' if len(quien) > 1 else 'sale'} en el estilo 3D: en este vídeo no {'van' if len(quien) > 1 else 'va'}" if quien else ""


# ------------------------------------------------------------------------------------------------ los retratos

def no_puede_retratar() -> str:
    """Por qué esta máquina no puede hacer retratos («» si puede)."""
    return taller.falta()


def retrata() -> bool:
    """Los retratos que falten, en segundo plano. Si ya se están haciendo, da otra vuelta al acabar."""
    if no_puede_retratar():
        return False
    with _cerrojo:
        if _retratos["en_marcha"]:
            _retratos["otra"] = True
            return True
        _retratos.update(en_marcha=True, otra=False, espera=False, desde=time.time())
    threading.Thread(target=_retrata, name="retratos", daemon=True).start()
    return True


def _retrata() -> None:
    try:
        while True:
            _retratos["otra"] = False
            for cuales in ("--nuevos", "--todos"):
                if not (principales.sin_retrato() if cuales == "--nuevos" else principales.sin_maestro(taller.libreria())):
                    continue                   # abrir Blender para nada son diez segundos
                with taller.turno(avisa=lambda: _retratos.update(espera=True)):
                    _retratos["espera"] = False
                    r = subprocess.run(taller.orden(MAESTRO, cuales, "--libreria", taller.libreria(), "--piezas", taller.piezas()), capture_output=True, text=True,
                                       encoding="utf-8", errors="replace", timeout=3600, cwd=RAIZ, stdin=subprocess.DEVNULL,
                                       env={**os.environ, "NOCTURNO_DATOS": str(DATOS), "PYTHONUTF8": "1"}, **SIN_VENTANA)
                malas = [x for x in (r.stdout + r.stderr).splitlines() if re.search(r"Error|falta", x)]
                _retratos["ultimo"] = {"ok": r.returncode == 0, "cuando": time.time(), "dice": "" if r.returncode == 0 else (malas or ["Blender no terminó"])[-1][:200]}
            with _cerrojo:
                if not _retratos["otra"]:
                    _retratos["en_marcha"] = False
                    return
    except (OSError, TimeoutError, subprocess.TimeoutExpired) as e:
        _retratos["ultimo"] = {"ok": False, "cuando": time.time(), "dice": "Los retratos tardan demasiado" if isinstance(e, (TimeoutError, subprocess.TimeoutExpired)) else str(e)[:200]}
        _retratos.update(en_marcha=False, espera=False)


def retrata_munecos() -> bool:
    """Las fotos que les falten a los muñecos, en segundo plano, con el navegador de esta máquina: unos segundos cada una."""
    if not munecos.sin_foto() or munecos.no_puede_retratar():
        return False
    with _cerrojo:
        if _fotos["en_marcha"]:
            _fotos["otra"] = True
            return True
        _fotos.update(en_marcha=True, otra=False)
    threading.Thread(target=_retrata_munecos, name="retratos-munecos", daemon=True).start()
    return True


def _retrata_munecos() -> None:
    while True:
        _fotos["otra"], mal = False, ""
        for q in munecos.sin_foto():           # de uno en uno: si a uno no se le puede hacer, los demás la tienen
            try:
                munecos.retrata([q])
            except Exception as e:             # noqa: BLE001 — también si lo quitan mientras tanto; se dice y se sigue
                mal = mal or (_claro(str(e))[:200] if munecos.busca(q) or munecos._nuevo(q) else "")
        _fotos["ultimo"] = {"ok": not mal, "cuando": time.time(), "dice": mal}
        with _cerrojo:
            if not _fotos["otra"]:
                _fotos["en_marcha"] = False
                return


# ------------------------------------------------------------------------------------------------ la memoria del 3D realista

def generaciones() -> dict:
    """Lo que enseña Aprendizaje de las escenas de «3D realista»: las cuentas, lo último para opinar, lo que falta por modelar y los climas validados."""
    def bien(x):
        f = memoria.foto(x["id"])
        return {**x, "foto": int(mtime(f)) if f else 0}
    return {"resumen": memoria.resumen(), "escenas": [bien(x) for x in memoria.lista("escena", 500)], "personajes": memoria.lista("personaje", 24),
            "por_modelar": [{**x, "encargo": memoria.encargo(x["objeto"])} for x in memoria.por_modelar()[:100]],
            "modelos": modelos.publico(), "no_modela": modelos.no_puede(), "por_aprender": memoria.por_aprender()[:100],
            "plantillas": [{"nombre": n, **p, "escenas": len(p["escenas"])} for n, p in {**memoria.plantillas(), **memoria.trabajos()}.items()]}


def opina(d: dict) -> dict:
    """Aprobar o rechazar una generación (o varias, con `ids`), eliminar escenas, darle nombre a su clima, olvidar una plantilla o quitar de la lista algo que
    falta. ValueError si no se puede."""
    ids = [str(i)[:60] for i in (d.get("ids") if isinstance(d.get("ids"), list) else [d.get("id") or ""])]
    if len(ids) > 500:
        raise ValueError("Como mucho 500 de una vez")
    que, gid = str(d.get("accion") or ""), str(d.get("id") or "")[:60]
    with _cerrojo:
        if que in ("aprobar", "rechazar"):
            for i in ids:
                memoria.una(i)                 # todas o ninguna
            for i in ids:
                memoria.opina(i, que == "aprobar", _dicho(d, "nota", 300))
        elif que == "eliminar":
            memoria.elimina(ids)
        elif que == "olvidar_falta":
            memoria.olvida_falta(_dicho(d, "objeto", 80))
        elif que == "olvidar_por_aprender":
            memoria.olvida_por_aprender(_dicho(d, "que", 20), _dicho(d, "nombre", 80))
        elif que == "plantilla":
            memoria.plantilla_de(gid, _dicho(d, "nombre", 40))
        elif que == "olvidar":
            memoria.olvida(_dicho(d, "nombre", 80))
        else:
            raise ValueError("acción desconocida")
        return {"ok": True, **generaciones()}
