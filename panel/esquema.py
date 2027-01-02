"""Lo que se configura en un perfil de canal, descrito una sola vez: de aquí salen el formulario de Configuración del panel
(GET /api/config/esquema), la validación al guardar (perfiles.py) y la página de ayuda (ayuda.py). Un campo nuevo es una
entrada en CAMPOS (y, si hace falta, su comprobación en `valida`): el formulario y la ayuda lo enseñan solos.

Cada campo:
    ruta       dónde va en el perfil («canal.idioma»)
    seccion    en qué pestaña de Configuración sale (SECCIONES)
    tipo       texto · largo (varias líneas) · elige (uno de `opciones`) · varios (algunos de `opciones`) · numero · si_no ·
               etiquetas (una lista de palabras) · hora («HH:MM») · dias (de la semana) · voz (un narrador del acento elegido:
               el panel ofrece los de ese acento, los mismos que en el Estudio) · principales (personajes de la galería, por su id)
    opciones   el nombre de un catálogo (CATALOGOS) para elige y varios
    titulo, ayuda    lo que lee quien configura (y la página de ayuda)
    defecto, min, max, max_largo, unidad
    si         {"ruta": valor}: el campo solo tiene sentido si otro vale eso (el formulario lo esconde si no)
"""
from __future__ import annotations

import re

from nucleo import ESFUERZOS, IDIOMAS, MODELOS

import formatos
import plataformas as _plataformas

SECCIONES = [
    {"clave": "canal", "titulo": "Canal", "lema": "Cómo se llama, de qué va y en qué idioma habla"},
    {"clave": "contenido", "titulo": "Contenido y tono", "lema": "Qué se cuenta y cómo suena"},
    {"clave": "formato", "titulo": "Formato y tamaño", "lema": "Vertical para las plataformas, o el tamaño que quieras"},
    {"clave": "plataformas", "titulo": "Plataformas", "lema": "Dónde se publica y lo fijo de cada una"},
    {"clave": "costes", "titulo": "Modelo y costes", "lema": "Con qué modelo se hace y cuánto puede gastar"},
    {"clave": "programacion", "titulo": "Programación", "lema": "Vídeos solos, los días y a la hora que digas"},
]
DIAS = {"lun": "lunes", "mar": "martes", "mie": "miércoles", "jue": "jueves", "vie": "viernes", "sab": "sábado", "dom": "domingo"}
MODOS = {"texto": {"nombre": "Escribe el guion, sin voz, y espera tu visto bueno", "lema": "Lo más barato: la voz se graba cuando lo apruebes"},
         "guion": {"nombre": "Prepara el guion y la voz y espera tu visto bueno", "lema": "Lo recomendado: nada se gasta en imagen sin que lo veas"},
         "todo": {"nombre": "Hace el vídeo entero", "lema": "Sin revisar: gasta cupo y máquinas sin que nadie mire"}}

CAMPOS = [
    # -- canal
    {"ruta": "nombre", "seccion": "canal", "tipo": "texto", "titulo": "Nombre del perfil", "max_largo": 60, "defecto": "Principal",
     "ayuda": "Cómo lo verás en el panel. Un perfil es un canal o una cuenta: cada uno con su nicho, su idioma y sus plataformas."},
    {"ruta": "canal.nicho", "seccion": "canal", "tipo": "texto", "titulo": "Nicho", "max_largo": 200, "defecto": "",
     "ayuda": "De qué va el canal, en una frase («inventos que salvaron vidas», «la panadería de mi barrio»). Se usa cuando un "
              "vídeo no trae idea: el agente busca la historia dentro del nicho."},
    {"ruta": "canal.categorias", "seccion": "canal", "tipo": "varios", "opciones": "nichos", "titulo": "Categorías que rotan",
     "defecto": [], "ayuda": "Si eliges varias, los vídeos programados van turnándose entre ellas (sin repetir hasta dar la "
                             "vuelta). Sin ninguna, se usa el nicho de arriba."},
    {"ruta": "canal.idioma", "seccion": "canal", "tipo": "elige", "opciones": "idiomas", "titulo": "Idioma y acento",
     "defecto": "es-ES", "ayuda": "En qué idioma y con qué acento habla el narrador, y en qué idioma se escriben los textos."},
    {"ruta": "canal.voz", "seccion": "canal", "tipo": "voz", "titulo": "Voces", "defecto": "",
     "ayuda": "Quién habla: un narrador (una voz; sin ninguna, la de la casa), un diálogo entre personajes o un diálogo con "
              "narrador (la primera voz es la del narrador y las demás, de los personajes). En un diálogo no hace falta elegir "
              "ninguna: a cada personaje se le busca una de su sexo, su edad y su papel, y los principales llevan la suya. Las "
              "que elijas hablan todas: si el guion se deja una, el vídeo se para antes de gastar en imagen. Son del idioma de "
              "arriba: si lo cambias, elige otra vez."},
    # los dos van dentro del campo de las voces (el formulario no los enseña aparte)
    {"ruta": "canal.modo_voces", "seccion": "canal", "tipo": "elige", "opciones": "modos_voces", "titulo": "Quién habla",
     "defecto": "narrador", "oculto": True, "ayuda": "Narrador, diálogo o diálogo con narrador (en el campo Voces)."},
    {"ruta": "canal.personajes", "seccion": "canal", "tipo": "nombres", "titulo": "Nombres de los personajes", "defecto": [],
     "oculto": True, "ayuda": "Opcionales, en el orden de sus voces (en el campo Voces); puede haber más nombres que voces. Sin "
                              "nombre, lo pone el director."},
    # -- contenido y tono
    {"ruta": "contenido.tipo", "seccion": "contenido", "tipo": "elige", "opciones": "contenidos", "titulo": "Qué se cuenta",
     "defecto": "historia", "ayuda": "La historia con mecanismo es la fórmula de la casa. Los demás tienen su propia guía "
                                     "(formato/CONTENIDOS.md); «A tu manera» lo describes tú."},
    {"ruta": "contenido.descripcion", "seccion": "contenido", "tipo": "largo", "titulo": "Cómo lo quieres", "max_largo": 2000,
     "defecto": "", "ayuda": "Lo que el agente tiene que saber: de qué va, cómo se cuenta, cómo acaba, qué no puede faltar. En "
                             "un anuncio o una presentación, los datos del producto o la empresa: el vídeo solo dirá lo que "
                             "pongas aquí o en la idea. Obligatorio con «A tu manera»."},
    {"ruta": "tono.clave", "seccion": "contenido", "tipo": "elige", "opciones": "tonos", "titulo": "Tono", "defecto": "jugueton",
     "ayuda": "Cómo suena el guion. El de la casa es juguetón."},
    {"ruta": "tono.nota", "seccion": "contenido", "tipo": "texto", "titulo": "Un matiz del tono", "max_largo": 300, "defecto": "",
     "ayuda": "Opcional: «nada de bromas sobre la competencia», «tutea siempre»…"},
    {"ruta": "contenido.estilo", "seccion": "contenido", "tipo": "estilo", "opciones": "estilos", "titulo": "Estilo de imagen",
     "defecto": "2d", "ayuda": "2D: personajes de dibujo, planos, en un mundo 3D (el de siempre). 3D: los mismos personajes con "
                               "cuerpo, que se giran, andan de perfil y de espaldas y se miran al hablar. Los dos cuestan lo mismo de "
                               "pintar. 3D realista: personas casi de verdad, hechas y pintadas en Blender; pide Blender en este "
                               "servidor y horas de tarjeta. En el Estudio se puede cambiar para un vídeo."},
    {"ruta": "contenido.principales", "seccion": "contenido", "tipo": "principales", "opciones": "principales",
     "titulo": "Personajes principales", "defecto": [],
     "ayuda": "Opcional. Los de la galería que salen en los vídeos de este canal, siempre iguales. Las personas (Key, Regi y las que "
              "guardes) valen para cualquier estilo; los muñecos (Catalejo, Tulipa y los que guardes) solo existen en 3D, y llevan también su "
              "voz. Si no eliges a ninguno, no sale ninguno: los personajes de cada vídeo se inventan a partir de su idea. En el Estudio se "
              "puede cambiar para un vídeo."},
    # -- formato
    {"ruta": "formato.clave", "seccion": "formato", "tipo": "elige", "opciones": "formatos", "titulo": "Formato", "defecto": "vertical",
     "ayuda": "Con plataformas marcadas, solo vertical 9:16 (lo que piden Shorts, TikTok y Reels). Para otro tamaño, quita "
              "todas las plataformas: el vídeo sale igual de animado, pero no tendrá textos para publicar."},
    {"ruta": "formato.ancho", "seccion": "formato", "tipo": "numero", "titulo": "Ancho", "unidad": "px", "min": 320, "max": 1920,
     "defecto": 1920, "si": {"formato.clave": "libre"}, "ayuda": "Par, de 320 a 1920 píxeles."},
    {"ruta": "formato.alto", "seccion": "formato", "tipo": "numero", "titulo": "Alto", "unidad": "px", "min": 320, "max": 1920,
     "defecto": 1080, "si": {"formato.clave": "libre"}, "ayuda": "Par, de 320 a 1920 píxeles."},
    {"ruta": "formato.duracion", "seccion": "formato", "tipo": "numero", "titulo": "Duración", "unidad": "s", "min": 5, "max": 180,
     "defecto": 58, "ayuda": "Lo que dura más o menos. Para las plataformas, de 15 a 59 s (lo que mejor va: unos 58)."},
    {"ruta": "formato.duracion_max", "seccion": "formato", "tipo": "numero", "titulo": "Tope", "unidad": "s", "min": 0, "max": 180,
     "defecto": 59.5, "ayuda": "Lo más que puede durar: la voz no lo pasa nunca. Para las plataformas, 59,5 como mucho (ningún "
                               "vídeo llega a 60 s). Sin plataformas, 0 deja un 10 % de margen sobre la duración."},
    # -- plataformas
    {"ruta": "plataformas.activas", "seccion": "plataformas", "tipo": "varios", "opciones": "plataformas", "titulo": "Dónde se publica",
     "defecto": list(_plataformas.PLATAFORMAS), "ayuda": "Un mismo vídeo para todas; un texto para cada una. YouTube Shorts es "
                                                        "la principal. Ninguna marcada: el vídeo es de formato libre."},
    # (lo fijo de cada plataforma, plataformas.opciones.<clave>.hashtags y .firma, va aparte: lo genera `campos()`)
    # -- modelo y costes
    {"ruta": "costes.modelo", "seccion": "costes", "tipo": "elige", "opciones": "modelos", "titulo": "Modelo",
     "defecto": "claude-opus-5-5", "ayuda": "Opus 5.5 hace muchos más vídeos con el mismo plan; Fable 5.2 da la mejor calidad "
                                            "medida y gasta su propio cupo, pero solo entra en los planes Max (con Pro, solo "
                                            "pagando aparte con créditos de uso: el panel no deja encargar con él). El vídeo "
                                            "entero, subagentes incluidos, se hace con el modelo elegido."},
    {"ruta": "costes.esfuerzo", "seccion": "costes", "tipo": "elige", "opciones": "esfuerzos", "titulo": "Razonamiento",
     "defecto": "high", "ayuda": "Cuánto razona el director en cada paso. Alto es lo de siempre y da el mejor guion y los mejores "
                                 "planos; medio y bajo gastan menos cupo de tu plan (con medio, unos tres cuartos; con bajo, la mitad: "
                                 "es una estimación hasta que haya vídeos medidos con ese nivel) y salen algo más simples."},
    {"ruta": "costes.tope_vast", "seccion": "costes", "tipo": "numero", "titulo": "Lo más que gasta un vídeo en máquinas",
     "unidad": "$", "min": 0, "max": 50, "defecto": 0, "ayuda": "Las máquinas alquiladas de vast.ai que hacen las fotos y el "
     "render. Un vídeo normal gasta céntimos. Si se llega, el vídeo se para y te avisa para que lo subas. 0: sin tope propio "
     "(queda el del día, 6 $ para toda la instalación)."},
    {"ruta": "costes.pintar", "seccion": "costes", "tipo": "elige", "opciones": "pintar", "titulo": "Dónde se pinta el 3D realista",
     "defecto": "aqui", "ayuda": "Solo cuenta en los vídeos en 3D realista, que pinta Blender. En este equipo es gratis y tarda horas. "
     "En varias máquinas alquiladas a la vez tarda alrededor de media hora y cuesta dinero: antes de alquilar, el vídeo se para, te enseña "
     "el precio y espera a que digas que sí. Se puede cambiar en cada vídeo mientras se pinta."},
    # -- programación
    {"ruta": "programacion.activa", "seccion": "programacion", "tipo": "si_no", "titulo": "Programación encendida", "defecto": False,
     "ayuda": "Encendida, el panel encarga vídeos solo, los días y a la hora que digas, con el nicho o las categorías del perfil."},
    {"ruta": "programacion.dias", "seccion": "programacion", "tipo": "dias", "titulo": "Qué días", "defecto": ["lun", "mie", "vie"],
     "ayuda": "Los días de la semana en que se encargan."},
    {"ruta": "programacion.hora", "seccion": "programacion", "tipo": "hora", "titulo": "A qué hora", "defecto": "09:00",
     "ayuda": "La hora del servidor. Si a esa hora el panel está apagado, ese turno se salta (no se acumulan atrasados)."},
    {"ruta": "programacion.por_dia", "seccion": "programacion", "tipo": "numero", "titulo": "Vídeos cada vez", "min": 1, "max": 5,
     "defecto": 1, "ayuda": "Cuántos se encargan en cada turno. Esperan en la cola si el cupo de Claude no deja."},
    {"ruta": "programacion.modo", "seccion": "programacion", "tipo": "elige", "opciones": "modos", "titulo": "Qué hace cada uno",
     "defecto": "guion", "ayuda": "Lo recomendado: que prepare el guion y la voz y espere a que lo apruebes (o solo el texto, sin gastar en la voz). «Entero» lo hace "
                                  "todo sin que nadie lo mire."},
]


PINTAR = {"aqui": {"nombre": "En este equipo", "lema": "Gratis. Tarda horas"},
          "maquinas": {"nombre": "En máquinas alquiladas", "lema": "Alrededor de media hora. Pide permiso con el precio delante"}}


def _catalogos() -> dict[str, dict]:
    """Las opciones de cada catálogo, {clave: {nombre, lema?}}. Se piden al momento: las voces y los nichos pueden cambiar."""
    import ideas
    import personajes
    return {
        "idiomas": {k: {"nombre": i["nombre"]} for k, i in IDIOMAS.items()},
        "modelos": {k: {"nombre": m["nombre"], "lema": m["lema"], "no_en_planes": m.get("no_en_planes") or [],
                        "probar": bool(m.get("probar"))} for k, m in MODELOS.items()},
        "esfuerzos": {k: {"nombre": e["nombre"], "lema": e["lema"]} for k, e in ESFUERZOS.items()},
        "nichos": {k: {"nombre": f"{n[1]} {n[0]}", "lema": n[2]} for k, n in ideas.NICHOS.items()},
        "contenidos": {k: {"nombre": c["nombre"], "lema": c["lema"]} for k, c in formatos.CONTENIDOS.items()},
        "tonos": {k: {"nombre": t["nombre"], "lema": t["carta"]} for k, t in formatos.TONOS.items()},
        "formatos": {k: {"nombre": f["nombre"], "lema": f["para"], "ancho": f["ancho"], "alto": f["alto"]} for k, f in formatos.FORMATOS.items()},
        "plataformas": {k: {"nombre": p["nombre"], "lema": p["nota"], "principal": p["principal"], "publicar": p["publicar"]}
                        for k, p in _plataformas.PLATAFORMAS.items()},
        "modos": MODOS,
        "dias": {k: {"nombre": v} for k, v in DIAS.items()},
        "modos_voces": formatos.MODOS_VOCES,
        "estilos": formatos.estilos(),
        "pintar": PINTAR,
        "principales": {x["id"]: {"nombre": x["nombre"], "lema": x.get("caracter") or x.get("descripcion") or "", "foto": x["foto"], "colores": x["colores"],
                                  **({"tipo": x["tipo"], "solo": x["solo"]} if x.get("solo") else {})}
                        for g in [personajes.elenco()] for x in (*g["principales"], *g["munecos"]["principales"])},
    }


def campos() -> list[dict]:
    """CAMPOS más los de cada plataforma (sus hashtags fijos y su firma), que salen del registro de plataformas."""
    extra = []
    for clave, p in _plataformas.PLATAFORMAS.items():
        de, a = p["hashtags"]
        extra += [
            {"ruta": f"plataformas.opciones.{clave}.hashtags", "seccion": "plataformas", "tipo": "etiquetas", "grupo": p["nombre"],
             "titulo": "Hashtags fijos", "defecto": [], "max": a, "si": {"plataformas.activas": clave},
             "ayuda": f"Van siempre, además de los que escriba el agente (en {p['nombre']}, de {de} a {a} en total)."},
            {"ruta": f"plataformas.opciones.{clave}.firma", "seccion": "plataformas", "tipo": "texto", "grupo": p["nombre"],
             "titulo": "Firma", "max_largo": 300, "defecto": "", "si": {"plataformas.activas": clave},
             "ayuda": "Una línea al final del texto, antes de los créditos de la música («Más en mitienda.com»)."},
        ]
    return CAMPOS + extra


def esquema() -> dict:
    return {"secciones": SECCIONES, "campos": campos(), "catalogos": _catalogos(), "limites": formatos.LIMITES,
            "tope_plataformas": formatos.TOPE_PLATAFORMAS}


# ------------------------------------------------------------------------------------------------ leer y escribir por ruta

def toma(d: dict, ruta: str, defecto=None):
    for k in ruta.split("."):
        if not isinstance(d, dict) or k not in d:
            return defecto
        d = d[k]
    return d


def pon(d: dict, ruta: str, valor) -> None:
    partes = ruta.split(".")
    for k in partes[:-1]:
        if not isinstance(d.get(k), dict):
            d[k] = {}
        d = d[k]
    d[partes[-1]] = valor


def defectos() -> dict:
    d: dict = {}
    for c in campos():
        pon(d, c["ruta"], json_copia(c["defecto"]))
    return d


def json_copia(x):
    return list(x) if isinstance(x, list) else dict(x) if isinstance(x, dict) else x


# ------------------------------------------------------------------------------------------------ validar

HASHTAG = re.compile(r"^[^\s#.,;:!?¡¿/()\-]+$")
VOZ = re.compile(r"^[a-z0-9][a-z0-9 _.,-]{0,199}$", re.I)       # una voz, o varias separadas por comas (el diálogo)
HORA = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def valida(perfil: dict) -> tuple[dict, dict[str, str]]:
    """(el perfil limpio, solo con lo que conoce el esquema y con los defectos donde falta; {ruta: qué está mal}).
    Lo que llega de fuera nunca se guarda tal cual: lo que no está en el esquema se queda fuera."""
    cats = _catalogos()
    limpio: dict = {}
    errores: dict[str, str] = {}
    for c in campos():
        r, t = c["ruta"], c["tipo"]
        v = toma(perfil, r, None)
        if v is None:
            v = json_copia(c["defecto"])
        try:
            if t in ("texto", "largo"):
                if not isinstance(v, str):
                    raise ValueError("tiene que ser un texto")
                v = v.strip()
                if len(v) > c.get("max_largo", 500):
                    raise ValueError(f"como mucho {c.get('max_largo', 500)} caracteres")
            elif t in ("elige", "estilo"):
                if t == "estilo":
                    v = formatos.estilo_de(v)[0]        # uno que ya no se hace, el que lo sustituye (lo dice perfiles.py)
                if v not in cats[c["opciones"]]:
                    raise ValueError("no es una de las opciones")
                if t == "estilo" and not (x := cats[c["opciones"]][v]).get("disponible", True):
                    raise ValueError(f"{x['nombre']}: {x['falta'][0].lower() + x['falta'][1:]}" if x.get("falta") else f"el estilo {x['nombre']} llega más adelante: de momento, otro")
            elif t == "nombres":
                if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
                    raise ValueError("una lista de nombres")
                v = [x.strip() for x in v][:formatos.MAX_PERSONAJES]
            elif t == "varios":
                if not isinstance(v, list) or any(x not in cats[c["opciones"]] for x in v):
                    raise ValueError("alguna no es de las opciones")
                v = [k for k in cats[c["opciones"]] if k in v]          # en el orden del catálogo, sin repetir
            elif t == "principales":
                if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
                    raise ValueError("una lista de personajes de la galería")
                v = [k for k in dict.fromkeys(v) if k in cats[c["opciones"]]]      # si se eliminó de la galería, deja de estar
            elif t == "numero":
                if isinstance(v, bool) or not isinstance(v, (int, float)):
                    raise ValueError("tiene que ser un número")
                if not c.get("min", float("-inf")) <= v <= c.get("max", float("inf")):
                    raise ValueError(f"de {c.get('min'):g} a {c.get('max'):g}")
            elif t == "si_no":
                if not isinstance(v, bool):
                    raise ValueError("sí o no")
            elif t == "etiquetas":
                if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
                    raise ValueError("una lista de palabras")
                v = list(dict.fromkeys(x.strip().lstrip("#") for x in v if x.strip().lstrip("#")))
                malos = [x for x in v if x.isdigit() or not HASHTAG.match(x)]
                if malos:
                    raise ValueError(f"una palabra cada uno, sin espacios ni signos: {', '.join(malos)}")
                if len(v) > c.get("max", 30):
                    raise ValueError(f"como mucho {c['max']}")
            elif t == "voz":
                if not isinstance(v, str) or (v and not VOZ.match(v.strip())):
                    raise ValueError("el nombre de un narrador")
                v = v.strip()
            elif t == "hora":
                if not isinstance(v, str) or not HORA.match(v):
                    raise ValueError("una hora como 09:30")
            elif t == "dias":
                if not isinstance(v, list) or any(x not in DIAS for x in v):
                    raise ValueError("días de la semana")
                v = [k for k in DIAS if k in v]
        except ValueError as e:
            errores[r] = str(e)
            v = json_copia(c["defecto"])
        pon(limpio, r, v)
    # lo que depende de varios campos
    canal = limpio["canal"]
    if toma(perfil, "canal.modo_voces") is None and "," in canal["voz"]:
        canal["modo_voces"] = "dialogo"         # un perfil de antes con varias voces: eran los personajes de un diálogo
    voces = [x for x in canal["voz"].split(",") if x.strip()]
    if (fallo := formatos.valida_reparto(canal["modo_voces"], voces, canal["personajes"])):
        errores.setdefault("canal.voz", fallo)
    fmt = limpio["formato"]
    activas = limpio["plataformas"]["activas"]
    try:
        formatos.resuelve(fmt["clave"], fmt.get("ancho"), fmt.get("alto"), plataformas=bool(activas),
                          duracion=fmt["duracion"], duracion_max=fmt["duracion_max"] if (fmt["duracion_max"] or activas) else 0)
    except formatos.ErrorFormato as e:
        texto = str(e)
        donde = ("formato.clave" if "vertical" in texto else "formato.ancho" if "lado" in texto or "tamaño" in texto
                 else "formato.duracion_max" if "tope" in texto else "formato.duracion")
        errores.setdefault(donde, texto)
    if limpio["contenido"]["tipo"] == "propio" and not limpio["contenido"]["descripcion"]:
        errores.setdefault("contenido.descripcion", "con «A tu manera» hay que contar cómo lo quieres")
    for clave, p in _plataformas.PLATAFORMAS.items():
        tags = limpio["plataformas"]["opciones"][clave]["hashtags"]
        if len(tags) > p["hashtags"][1]:
            errores.setdefault(f"plataformas.opciones.{clave}.hashtags", f"{p['nombre']} admite {p['hashtags'][1]} en total")
    if limpio["programacion"]["activa"] and not limpio["programacion"]["dias"]:
        errores.setdefault("programacion.dias", "elige al menos un día")
    if limpio["programacion"]["activa"] and limpio["contenido"]["tipo"] in ("anuncio", "presentacion", "propio") \
            and not limpio["contenido"]["descripcion"]:
        errores.setdefault("contenido.descripcion", "los vídeos programados no traen idea: cuéntale aquí de qué va el anuncio o la presentación")
    if limpio["programacion"]["activa"] and not (limpio["canal"]["nicho"] or limpio["canal"]["categorias"]):
        errores.setdefault("canal.nicho", "los vídeos programados necesitan un nicho o alguna categoría")
    return limpio, errores
