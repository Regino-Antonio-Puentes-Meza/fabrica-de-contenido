"""El reparto que manda el orquestador, leído. Sin Blender. Un personaje puede venir de tres formas, y se pueden mezclar:

- con los campos de este modo (`rasgos`, `ropa`, `actuacion`…, en ESCENAS.md);
- con la forma `reparto` del modo 2D (motor/API.md § 5): `{"rey": {"cuerpo": "tunica", "ropa": {"color": "#b3121d"}, "pelo": "largo", …}}`;
- con una frase: `"mujer mayor, piel morena, pelo rizado blanco, abrigo verde oscuro y botas negras; camina nerviosa"`.

Con `"tipo_personaje": "fijo"` (o si se llama como uno de la galería), es un personaje principal: Key, Regi o cualquiera que se haya guardado. Sale con su
maestro congelado y del JSON solo se le aplican la ropa, lo menor del pelo, la expresión, la actuación y el estado (`herramientas/principales.py`).

Los demás son dinámicos: lo que no se dice lo decide su semilla, y sin semilla cada escena tiene la suya, pero mirando antes la memoria
(`herramientas/memoria.py`): quien ya se aprobó con esa misma petición vuelve a salir, y la ropa que nadie ha pedido se elige de la que está hecha. Con `"recurrente": true`, la primera vez se guarda
quién salió (en `reparto.json`) y las demás tomas lo repiten tal cual, pida lo que pida el JSON. Solo cambia con `"cambios"`, y solo en esa
escena: `"cambio de ropa: traje negro"`, `{"envejece": 20}` o los campos de siempre."""
import copy
import json
import re
import sys
import zlib
from pathlib import Path

import facciones as FA
import variacion as V

if (_h := str(Path(__file__).resolve().parents[3] / "herramientas")) not in sys.path: sys.path.append(_h)      # al final: aquí mandan los módulos del taller
import principales as PR      # noqa: E402

HOMBRE = {"hombre", "senor", "chico", "nino", "muchacho", "abuelo", "anciano", "viejo", "joven_hombre", "varon", "caballero", "rey", "padre", "papa", "hermano", "hijo", "tio", "principe", "soldado", "obrero", "policia", "guerrero", "monje", "mago", "profesor", "medico", "ingeniero", "mecanico", "granjero", "campesino", "nadador", "surfero", "el"}
MUJER = {"mujer", "senora", "chica", "nina", "muchacha", "abuela", "anciana", "vieja", "dama", "reina", "madre", "mama", "hermana", "hija", "tia", "princesa", "obrera", "guerrera", "monja", "bruja", "profesora", "medica", "doctora", "ingeniera", "mecanica", "granjera", "campesina", "nadadora", "surfera", "ella"}
EDAD = {"nino": 9, "nina": 9, "hijo": 9, "hija": 9, "infantil": 9, "adolescente": 14, "chico": 20, "chica": 20, "muchacho": 18, "muchacha": 18, "joven": 23, "adulto": 35, "adulta": 35, "maduro": 52, "madura": 52, "senor": 52, "senora": 52, "mayor": 70, "anciano": 78, "anciana": 78, "viejo": 74, "vieja": 74, "abuelo": 72, "abuela": 72, **dict.fromkeys(("padre", "madre", "papa", "mama", "tio", "tia"), 42)}
OFICIO = {"obrero": "trabajo", "obrera": "trabajo", "mecanico": "trabajo", "mecanica": "trabajo", "policia": "uniforme", "soldado": "uniforme", "rey": "epoca", "reina": "epoca", "principe": "epoca", "princesa": "epoca", "guerrero": "epoca", "guerrera": "epoca", **dict.fromkeys(("campesino", "campesina", "granjero", "granjera"), "campo"), "mago": "epoca", "bruja": "epoca", "monje": "epoca", "monja": "epoca", "nadador": "bano", "nadadora": "bano", "banista": "bano", "surfista": "surf", "surfero": "surf", "surfera": "surf", "buzo": "surf"}
ella = lambda x: {"emperador": "emperatriz"}.get(x) or (x[:-1] + "a" if x.endswith("o") else x + "a" if x[-1:] in ("r", "n") else x)      # «vecino» → «vecina», «vendedor» → «vendedora»
for _e, _os in {None: "amigo vecino novio esposo companero vendedor alumno invitado pasajero viajero explorador aventurero escritor conductor investigador inventor cientifico maestro", "trabajo": "trabajador jardinero minero pescador marinero cocinero carpintero herrero fontanero plomero panadero zapatero alfarero soldador lenador camionero barrendero", "campo": "agricultor ganadero pastor labrador vaquero", "uniforme": "bombero enfermero camarero mesero capitan cartero", "formal": "abogado empresario banquero",
                "deportivo": "jugador escalador patinador entrenador boxeador", "epoca": "vikingo romano emperador arquero esclavo mercader escudero gladiador conquistador"}.items():      # con su femenino; y cómo visten, si es que lo dice el oficio
    for _o in _os.split(): HOMBRE.add(_o); OFICIO.update({_o: _e} if _e else {}); ella(_o) != "cartera" and (MUJER.add(ella(_o)), OFICIO.update({ella(_o): _e} if _e else {}))      # una cartera es otra cosa
OFICIO.update({**dict.fromkeys(("pirata", "corsario", "corsaria", "bucanero", "bucanera"), "pirata"), "noble": "epoca", "deportista": "deportivo", "gimnasta": "deportivo", "tenista": "deportivo", "futbolista": "deportivo", "ciclista": "deportivo", "piloto": "uniforme", "guardia": "uniforme", "albanil": "trabajo", "electricista": "trabajo", **dict.fromkeys(("persona", "alguien", "gente", "turista", "excursionista", "campista", "artista", "pareja", "familia", "estudiante", "cantante", "comerciante", "habitante", "visitante", "caminante", "cliente", "guia"))})      # estos no dicen si es hombre o mujer
for _e, _os in {None: "dueno primo nieto sobrino suegro cunado bisabuelo voluntario mendigo vagabundo refugiado naufrago peregrino prisionero socio mensajero repartidor reportero forastero extranjero desconocido cirujano veterinario farmaceutico ermitano", "trabajo": "carnicero cerrajero tapicero", "uniforme": "portero", "deportivo": "bailarin"}.items():      # más parientes y más oficios
    for _o in _os.split(): HOMBRE.add(_o); MUJER.add(ella(_o)); OFICIO.update({_o: _e, ella(_o): _e} if _e else {})
HOMBRE.update("marido actor jefe juez musico politico presidente sacerdote obispo samurai padrino yerno cazador ladron preso amo payaso hermanito".split()); MUJER.update("actriz jefa jueza presidenta clienta madrina nuera azafata senorita ninera payasa hermanita".split())      # los que no hacen el femenino así, o en femenino son otra cosa
OFICIO.update({**dict.fromkeys(("azafata", "vigilante", "sargento", "teniente", "coronel", "almirante", "agente"), "uniforme"), **dict.fromkeys(("juez", "jueza", "politico", "presidente", "presidenta", "sacerdote"), "formal"), **dict.fromkeys(("samurai", "obispo"), "epoca"), **dict.fromkeys(("paciente", "indigena", "superviviente", "sobreviviente", "adolescente", "testigo", "acompanante", "ayudante"))})
EDAD.update({**dict.fromkeys(("hermanito", "hermanita"), 8), **dict.fromkeys(("nieto", "nieta"), 10), **dict.fromkeys(("sobrino", "sobrina"), 12), "senorita": 23, **dict.fromkeys(("marido",), 40), **dict.fromkeys(("dueno", "duena", "amo"), 44), **dict.fromkeys(("jefe", "jefa"), 48), **dict.fromkeys(("padrino", "madrina"), 50), **dict.fromkeys(("juez", "jueza", "presidente", "presidenta", "sacerdote"), 56), **dict.fromkeys(("suegro", "suegra", "obispo"), 64), **dict.fromkeys(("bisabuelo", "bisabuela"), 86)})
SIN_TRAJE = {"payaso": "de payaso", "payasa": "de payasa", "astronauta": "de astronauta", "samurai": "de samurái", "sacerdote": "de sacerdote", "obispo": "de obispo", "juez": "de juez", "jueza": "de jueza"}      # a quien se conoce por un traje que no hay
SOLO_EL = set("hombre senor chico muchacho varon caballero rey padre papa principe monje mago tio el marido padrino yerno sacerdote obispo".split())      # en plural siguen diciendo que son hombres
NO_OFICIO = set("revista entrevista conquista reconquista autopista arista amatista prologo monologo boligrafo telegrafo autografo cinematografo sismografo".split())


def sin_ito(x):
    """«abuelito» es un abuelo, y «mujercita», una mujer: la palabra sin su diminutivo, si es alguien; si no, como está. `x`: llana y en singular."""
    m = None if x in HOMBRE | MUJER or x in EDAD else re.match(r"(\w{3,}?)c?it([oa])$", x); return next((b for b in (m[1] + m[2], m[1]) if b in HOMBRE | MUJER or b in EDAD), x) if m else x


def oficio(x):
    """Si una palabra que no está en las listas dice lo que es alguien, por cómo acaba: «arqueóloga», «periodista», «astronauta». "hombre", "mujer", o "" si vale para los dos; None si no lo es."""
    m = None if x in NO_OFICIO else re.search(r"\w{2}(?:(ologo|grafo|cultor)|(ologa|grafa|cultora)|(ista|nauta|iatra))$", x); return None if not m else "hombre" if m[1] else "mujer" if m[2] else ""


def mezcla(dice, n):
    """La descripción de cada uno de un grupo: «seis vecinos», «dos niños», «cuatro arqueólogos» son ellos y ellas, por turnos. Si la palabra dice que son hombres («hombres», «reyes»), si es de un oficio con su ropa o si llevan barba, todos iguales."""
    w = str(dice).split(); q = V.limpio(w[0]) if w else ""
    if n < 2 or not (q in HOMBRE and not OFICIO.get(q) and q not in SOLO_EL or oficio(q) == "hombre") or re.search(r"barb|bigot|calv", V.limpio(dice)): return [dice] * n
    como = w[1:2] and w[1].lower().endswith("o") and [ella(w[1])] or w[1:2]; de_ella = " ".join([ella(w[0]), *como, *w[2:]]); return [de_ella if (i + zlib.crc32(q.encode())) % 2 else dice for i in range(n)]


VACIAS = {"de", "del", "la", "el", "los", "las", "un", "una", "unos", "unas", "color", "tono", "y", "e", "con", "su", "sus", "es", "lleva", "viste", "vestido_de", "tela"}
SIN = {"sombrero": "el sombrero", "corona": "la corona", "bufanda": "la bufanda", "guantes": "los guantes", "corbata": "la corbata suelta (el traje ya la trae)", "capa": "la capa", "delantal": "el delantal", "chaleco": "el chaleco", "tatuaje": "el tatuaje", "tatuajes": "los tatuajes", "cicatriz": "la cicatriz"}
CAMPOS = ("rasgos", "ropa")
DE_NADIE = {"hombre", "mujer", "nino", "nina", "chico", "chica", "persona", "gente", "alguien", "senor", "senora", "joven", "anciano", "anciana"}      # «un hombre de negocios»: aquí el «de» sí dice cómo es
IGUAL_LOS_DOS = {"persona", "atleta", "poeta", "alguien", "gente", "figura", "personaje", "color", "mayor"}
IGNORA = set("alguien algo anos aspecto aire bastante cada cara casi como complexion cuerpo donde edad entre estatura estilo forma gente gran llevando llevan media mediana mediano mientras muchos mucho metro metros para pelos persona personaje piel poco porque puesta puesto quien rostro ropa ropas siempre sobre tiene tienen tipo toda todo unas unos usa viste vistiendo hazle hazlo hazla ponle ponlo ponla dale dejale dejalo dejala cambiale quiero quisiera tenga tener deberia ligeramente".split())
AQUI = Path(__file__).resolve().parent
ALIAS = {"personaje_ref_h3": "ref_hombre", "personaje_ref": "ref_mujer", "personaje_ref_m1": "ref_mujer", "hombre": "ref_hombre", "mujer": "ref_mujer"}


def ficha(nombre, avisos, quien):
    """La ficha de una persona de la librería, y su nombre."""
    n = V.limpio(nombre or "ref_hombre"); q = ALIAS.get(n, n)
    for d in (AQUI / "fichas", AQUI.parent / "fichas"):
        if (d / f"{q}.json").exists():
            f = json.loads((d / f"{q}.json").read_text(encoding="utf-8"))
            if "cuerpo" in f: return f, q
    avisos.append(f"{quien}: la base «{nombre}» no está en la librería; uso ref_hombre"); return json.loads((AQUI / "fichas/ref_hombre.json").read_text(encoding="utf-8")), "ref_hombre"


def _falta(x, avisos, quien):
    ella = SIN[x].startswith(("la ", "las ")); s = "s" if SIN[x].startswith(("los ", "las ")) else ""
    avisos.append(f"{quien}: {SIN[x]} {'no van' if s else 'no va'} con la persona en 3D realista; " + (f"si está en la librería, ponl{'a' if ella else 'o'}{s} en «objetos» con `constraint: cabeza`" if x in ("sombrero", "corona") else f"sale sin {'ella' if ella else 'él' if not s else 'ellos'}{s if ella else ''}"))


def _junta(a, b):
    """`b` encima de `a`, también por dentro."""
    r = copy.deepcopy(a)
    for k, v in (b or {}).items(): r[k] = _junta(r[k], v) if isinstance(v, dict) and isinstance(r.get(k), dict) else copy.deepcopy(v)
    return r


def _color(q, tabla):                                          # el nombre del color tal como lo lee variacion.hexa, o None
    a = []; h = V.hexa(q, None, a, "", tabla); return q if h else None


def _prenda(q):
    """Una palabra (o varias) a su sitio en la ropa: («prenda» | «abajo» | «calzado», nombre)."""
    for que, *t in (("prenda", V.PRENDA, V.IGUAL_PRENDA), ("abajo", V.ABAJO, V.IGUAL_ABAJO), ("calzado", V.CALZADO, V.IGUAL_CALZADO)):
        if n := V.busca(q, *t): return que, (q if que == "prenda" and q in ("vestido_largo", "vestido_corto", "henley") else n)
    return None


def con_color(que, valor) -> dict:
    """«botas negras», «pantaloneta de baño azul de flores» o «vestido de baño» en un campo de una sola prenda: lo que dice, en los campos de la ropa."""
    color = {"calzado": "color_calzado", "abajo": "color_abajo"}.get(que, "color"); parte = lambda p: V.CORTES[p[1]][0] if p[1] in V.CORTES else p[0]; es = lambda t: p[1] if (p := _prenda(t)) and (p[0] == que or parte(p) == que or que == "arriba" and p[1] in V.ARRIBA) else None; todo = V.limpio(valor).split("_"); algo = {que: valor}
    if es("_".join(todo)): return {que: valor} if que == "prenda" else {que: es("_".join(todo))}
    for w in ([x for x in todo if x not in VACIAS], todo):
        for i in range(len(w), 0, -1):
            if n := es("_".join(w[:i])):
                c = "_".join(x for x in w[i:] if x not in VACIAS)
                if not c or _color(c, V.COLOR): return {que: n, **({color: c} if c else {})}
                algo = {que: n}; break
    x = frase(valor, [], "").get("ropa") or {}; n = x.get("prenda") or x.get("abajo")      # y si dice algo más, se lee como una frase
    if que == "prenda" and "dibujo" in V.ESTILO.get(x.get("estilo"), {}): return x
    if n and n in V.CORTES and que in ("prenda", V.CORTES[n][0]): return {**{k: v for k, v in x.items() if k not in ("prenda", "abajo", "color", "color_abajo")}, que: n, **({color: x.get("color") or x["color_abajo"]} if {"color", "color_abajo"} & x.keys() else {})}
    return algo


# «pelo largo y rizado», «pelo castaño, corto, liso»: lo que sigue a la coma o a la «y» también es del pelo, si concuerda («pelo largo, negra» no)
DEL_PELO = r"(?:muy |bastante |algo |poco )?(?:(?:lis|laci|rizad|cresp|ondulad|larg|cort|suelt|recogid|mojad|negr|castañ|rubi|pelirroj|roj|canos|blanc|oscur|clar)%s|gris)"


def _barbas(t, R):
    """«Barba larga y canosa», «poblado bigote gris», «perilla»: con lo que sigue al nombre y el adjetivo de delante, a `barba` y `bigote`. Devuelve la frase sin ello."""
    w = [(V.limpio(m[0]) or m[0], m.start(), m.end()) for m in re.finditer(r"\d+(?:[.,]\d+)?\s*(?:cm|mm|cent[ií]metros?|mil[ií]metros?)\b|[a-záéíóúüñ]+|[^\sa-záéíóúüñ]", t)]; fuera, i = [], 0
    while i < len(w):
        if w[i][0] not in V.SE_LLAMAN: i += 1; continue
        que, d = V.SE_LLAMAN[w[i][0]]; d = dict(d); ella = que == "barba" and w[i][0] != "candado"; a, ult, j, coma = i, i, i + 1, False; casa = lambda x: x.rstrip("s")[-1:] not in ("o" if ella else "a")      # «barba, moreno»: el moreno es él
        if i and w[i - 1][0] not in V.SE_LLAMAN and casa(w[i - 1][0]) and (x := V.de_cara(que, w[i - 1][0])) and (i < 2 or w[i - 2][0] not in ("pelo", "cabello", "piel", "ojos")): d.update(x); a = i - 1      # «larga barba blanca»
        cm = {}                                                # lo que mide, si lo dice con números, manda sobre «corta» o «cuidada»
        while j < len(w):
            if re.fullmatch(r"\d+(?:[.,]\d+)?\s*[a-zí]+", t[w[j][1]:w[j][2]]): cm = V.pelo_de_cara(que, t[w[j][1]:w[j][2]]) or {}; ult = j; j += 1; continue
            for n in (3, 2, 1):
                q = "_".join(x[0] for x in w[j:j + n])
                if j + n <= len(w) and q.replace("_", "").isalnum() and (x := V.de_cara(que, q)) and (casa(w[j + n - 1][0]) and (ella or not coma) or w[j - 1][0] == "de"): d.update(x); ult = j + n - 1; j += n; break
            else:
                if w[j][0] not in ("de", "y", "e", "con", "muy", "un", "poco", "algo", "bastante", "bien", "las", "puntas", ","): break
                coma = coma or w[j][0] == ","; j += 1
        d.update(cm); R[que] = {**R[que], **d} if isinstance(R.get(que), dict) else R[que] if R.get(que) is not None and not d else d or True; fuera.append((w[a][1], w[ult][2])); i = ult + 1
    for a, b in reversed(fuera): t = t[:a] + " " * (b - a) + t[b:]
    return t


# «vestido de novia»: cómo es, con las palabras de siempre. Y las telas: un vestido, una túnica o una toga pueden ser de raso o de algo sin brillo; en lo demás, el algodón y el lino son lo que ya parece
DE_VESTIDO = {**dict.fromkeys(("novia", "boda"), "largo blanco de raso"), **dict.fromkeys(("noche", "gala"), "largo de raso"), "coctel": "de raso sin mangas", "fiesta": "de raso sin mangas", "tubo": ""}
TELA = {**dict.fromkeys(("raso", "saten", "satin", "seda", "gasa"), "raso"), **dict.fromkeys(("algodon", "lino", "lana", "punto", "franela", "terciopelo", "tela"), "lana")}
DICE_QUE_ES = r"(?:\bun|\bunos|\bcon|\ben|\bsu|\bsus|\bel|\blos|\bllevan?|\bllevando|\blucen?|\bluciendo|\busan?|\bde|\bponle)\s+$"
ES_DE_TELA = r"(?:flores|florecitas|lunares|puntos|topos|rayas|rayitas|franjas|cuadros|cuadritos|hojas)\b"


def _vestido(t):
    """«Vestida de gala» y «un hombre vestido de negro» dicen cómo va alguien, y eso es de toda su ropa: queda como «vadecolor». «Vestido de flores» es una prenda, y se deja como está: lo es si lo dice un artículo o si quien lo lleva es una mujer, que si no iría «vestida»."""
    w = V.limpio(t).split("_"); ella = w[0] == "una" or any(x in MUJER or oficio(x) == "mujer" for x in w); el = not ella and (w[0] == "un" or any(x in HOMBRE or oficio(x) == "hombre" for x in w)); color = lambda m: _color(V.limpio((t[m.end():].split() or [""])[0]), V.COLOR)
    t = re.sub(r"\bvestid([oa])s? (de|con|como)\b", lambda m: m[0] if m[1] == "o" and m[2] != "como" and (re.search(DICE_QUE_ES, t[:m.start()]) or ella or not el and not color(m)) else " vadecolor ", t)
    t = re.sub(r"\b(vestidos?) de (\w+)\b", lambda m: f"{m[1]} {DE_VESTIDO[V.limpio(m[2])]}" if V.limpio(m[2]) in DE_VESTIDO else m[0], t)
    return re.sub(rf"\b(\w+)( con| en| a) (?:un )?(?:dibujos? de |estampados? de )?(?={ES_DE_TELA})", lambda m: f"{m[1]} de " if _prenda(V.limpio(m[1])) or _color(V.limpio(m[1]), V.COLOR) else m[0], t)      # «azul con flores blancas»


def frase(texto, avisos=None, quien="personaje") -> dict:
    """Lo que dice una frase de un personaje, en los campos de este modo. Cada color es de lo último que se ha nombrado."""
    avisos = [] if avisos is None else avisos; t = str(texto).lower(); R, ro, S = {}, {}, {"rasgos": {}, "ropa": {}, "cabello": {}}; R, ro = S["rasgos"], S["ropa"]; sin = set(); t, ra, ca = FA.saca(re.sub(r"\bel\b", " ", t)); R.update(ra); S["cabello"].update(ca); t = _barbas(t, R)
    t = re.sub(r"\b\w{3,}it[oa]\b", lambda m: b if (b := sin_ito(V.limpio(m[0]))) != V.limpio(m[0]) else m[0], _vestido(t))
    t = re.sub(r"\bdel? siglos? (?:i{1,3}|iv|vi{0,3}|ix|xi{0,3}|xiv|xvi?)\b", " medieval ", t)      # «un mercader del siglo XV»
    if m := re.match(r"\s*(una?)\s+(?!persona|poco|poquito|pel[ií]n)", t): S["sexo"] = "mujer" if m[1] == "una" else "hombre"      # «una policía»
    for que, fin in (("pelo|cabello", "o"), ("melena", "a")):
        while (n := re.sub(rf"\b((?:{que})(?: \w+){{1,6}}?)(?:\s*,\s*|\s+y\s+)(?={DEL_PELO % fin}\b)", r"\1 ", t)) != t: t = n
    t = re.sub(r"\bmoñ(?:o|ito)\b", "rodete", t)               # sin la tilde, «mono» es el de trabajo
    if m := re.search(r"(\d{1,2})\s*años", t): R["edad"] = int(m[1]); t = t.replace(m[0], " ")
    if m := re.search(r"(\d[.,]\d{1,2})\s*(m\b|metros)", t): R["altura"] = float(m[1].replace(",", ".")); t = t.replace(m[0], " ")
    if (m := re.search(r"\b(?:rayas|franjas)\s+(\w+)\s+y\s+(\w+)", t)) and _color(V.limpio(m[1]), V.COLOR) and _color(V.limpio(m[2]), V.COLOR): ro["color2"] = V.limpio(m[2]); t = t.replace(m[0], "rayas " + m[1])      # «de rayas rojas y blancas»
    for m in re.finditer(r"((?:\w+\s+){0,3})\b(\w+)\s+y\s+(\w+)\b", t):      # «neopreno negro y azul»: el segundo es el segundo color de lo mismo
        if "color2" not in ro and not re.search(r"pelo|cabello|melena|barba|ojos|bigote", m[1]) and _color(V.limpio(m[2]), V.COLOR) and _color(V.limpio(m[3]), V.COLOR): ro["color2"] = V.limpio(m[3]); t = t.replace(f"{m[2]}{m[0].split(m[2], 1)[1]}", m[2], 1); break
    raro = []
    for trozo in re.split(r"[,;.:()\n]| y | con | pero ", t):
        w = [x for x in V.limpio(trozo).split("_") if x]; i = 0; de = None; hace = False      # `de`: a qué le toca el siguiente color
        while i < len(w):
            for n in (4, 3, 2, 1):                             # primero las expresiones largas: «azul marino», «pantalón corto», «por los hombros»
                q = "_".join(w[i:i + n]); q2 = "_".join(x for x in w[i:i + n] if x not in VACIAS)
                if len(w) - i < n or (n > 1 and (w[i] in VACIAS or w[i + n - 1] in VACIAS)): continue
                if _toma(q, n, de, R, ro, S, sin) or (q2 != q and q2 and _toma(q2, n, de, R, ro, S, sin)): de = S.pop("_de", de); i += n; break
            else: hace = hace or _actua(w[i]); hace or i > 1 and w[i - 1] == "de" and w[i - 2] not in DE_NADIE and (w[i - 2] in HOMBRE | MUJER or w[i - 2] in OFICIO) or raro.append(w[i]); i += 1      # «corre bajo la lluvia»: desde el verbo, no es aspecto. Y «un vendedor de frutas», «el hermano de Ana»: de qué o de quién lo es no se le ve
        S.pop("_de", None)
    if raro := [x for x in dict.fromkeys(raro) if len(x) > 3 and x not in IGNORA | VACIAS]: avisos.append(f"{quien}: de su frase no entiendo «{'», «'.join(raro)}»; sale sin eso")
    if "sexo" not in S and (w := [x for x in V.limpio(texto).split("_") if x]):      # «ejecutiva de 40 años»: lo dice la primera palabra
        x = w[0]; o = None if x in IGUAL_LOS_DOS or V.busca(x, V.PEINADO) or x in ("pelo", "piel", "ojos", "ropa", "cara") or _prenda(x) else "mujer" if re.search(r"(iva|ora|era|ina|esa|eta|ica|ogada|nera)$", x) else "hombre" if re.search(r"(ivo|or|ero|ico|ogado|nero)$", x) else None
        if o: S["sexo"] = o
    for x in sorted(sin): _falta(x, avisos, quien)
    if "estilo" not in ro and "prenda" not in ro and S.get("_oficio"): ro["estilo"] = S["_oficio"]
    if (x := S.pop("_traje", None)) and not {"prenda", "arriba", "abajo"} & ro.keys(): avisos.append(f"{quien}: no hay un traje {SIN_TRAJE[x]}; sale con {'ropa de calle' if not ro.get('estilo') else 'lo más parecido'}. Lo que lleva se dice en «ropa»")
    S.pop("_oficio", None); todo = S.pop("_todo", None)
    if todo and S.get("sexo") == "mujer" and todo not in V.NEUTROS and not {"prenda", "estilo", "arriba", "abajo"} & ro.keys(): ro["prenda"] = "vestido"      # «vestida de rojo»
    if "color2" in ro and {"patron", "patron_abajo"} & ro.keys() and V.busca(ro["color2"], V.COLOR) not in ("blanco", "crema"):      # «de flores rojas»: de la tela no dice nada, y es blanca
        for k, d in (("color", "patron"), ("color_abajo", "patron_abajo")): d in ro and ro.setdefault(k, "blanco")
    if "sexo" not in S and str(ro.get("prenda", "")).startswith("vestido"): S["_quiza"] = "mujer"
    if R.pop("_calvo", None): R["cabello_estilo"] = "calvo"
    return {k: v for k, v in S.items() if v}


def _actua(x):
    import movimiento as MV
    return any(MV.entiende(x))                                 # «camina nerviosa» no es aspecto: lo lee la actuación


def _peinado(q, R, S):
    """Rizado y recogido son dos cosas, y se dicen en cualquier orden: «pelo rizado en una coleta», «coleta rizada»."""
    riza = lambda x: x in ("rizado", "rizos", "ondulado", "rizado_largo", "largo_rizado", "rizos_sueltos", "tirabuzones", "afro"); ata = lambda x: x in ("coleta", "recogido"); ya = R.get("cabello_estilo")
    if riza(ya) and ata(q) or ata(ya) and riza(q): R["cabello_estilo"] = "rizos"; S["cabello"].setdefault("recogido", True)
    else: R["cabello_estilo"] = q
    return True


def _toma(q, n, de, R, ro, S, sin) -> bool:
    """Una expresión de la frase: si se entiende, a su campo. `S["_de"]` queda diciendo de qué se está hablando."""
    tono = {"claro": "claro", "clara": "claro", "oscuro": "oscuro", "oscura": "oscuro", "claros": "claro", "oscuros": "oscuro", "claras": "claro", "oscuras": "oscuro"}; de_ropa = de in ("prenda", "abajo", "nada", "dibujo", "dibujo_abajo")
    if q == "vadecolor": S["_de"] = "todo"; return True
    if q in ("pelo", "cabello", "melena", "cabellera"): S["_de"] = "pelo"; q == "melena" and R.setdefault("cabello_estilo", "melena"); return True
    if q in ("piel", "tez"): S["_de"] = "piel"; return True
    if q in ("ojos", "mirada"): S["_de"] = "ojos"; return True
    if de == "piel":
        if V.busca(q, V.PIEL, V.IGUAL_PIEL): R["tono_piel"] = q; return True
    if q == "gorra": S["cabello"]["gorra"] = "#22304c"; S["_de"] = "gorra"; return True
    if de == "gorra" and _color(q, V.COLOR): S["cabello"]["gorra"] = V.hexa(q, None, [], "", V.COLOR); return True
    if q in V.MONO and not q.startswith("mono"): S["cabello"]["recogido"] = V.MONO[q]; S["_de"] = "pelo"; R.get("cabello_estilo") == "recogido" and R.pop("cabello_estilo"); return True      # «recogido en un moño alto»
    if de == "pelo" and (x := V.busca(q, V.MENOR)) and x not in ("coleta", "mono", "recogido", "atado"): S["cabello"][V.MENOR[x][0]] = V.MENOR[x][1]; return True
    if q in ("amotilado", "motilado", "amotilada") or q in ("a_los_lados", "los_lados"): q[0] in "am" and "lados" not in q and S["cabello"].update(lados=0.0); S["_de"] = "pelo"; return True
    if de == "ojos" and V.busca(q, V.OJOS): R["ojos"] = V.busca(q, V.OJOS); return True
    if de == "ojos" and q in tono: R["ojos"] = "avellana" if tono[q] == "claro" else "oscuro"; return True
    if de == "pelo":
        if q in V.LARGO: R["cabello_largo"] = q; return True
        if q in ("largo", "larga"): R["cabello_largo"] = "largo"; return True
        if q in ("corto", "corta", "muy_corto"): R["cabello_largo"] = "corto"; return True
        if _color(q, V.TINTE) and not V.busca(q, V.PEINADO): R["cabello_color"] = q; return True
        if p := V.busca(q, V.PEINADO): return p == "recogido" and isinstance(S["cabello"].get("recogido"), str) or _peinado(p, R, S)
    if q in ("rubio", "rubia", "pelirrojo", "pelirroja", "castano", "castana", "canoso", "canosa") and de not in V.CALZADO: R["cabello_color"] = V.busca(q, V.PELO); return True
    if q in ("calvo", "calva"): R["_calvo"] = True; return True
    if q in ("rapado", "rapada", "coleta", "rizos", "afro", "flequillo", "tirabuzones", "trenza", "trenzas"): S["_de"] = "pelo"; return _peinado(V.busca(q, V.PEINADO), R, S)
    if q in ("moreno", "morena") and de in (None, "persona"): R["tono_piel"] = "moreno"; R.setdefault("cabello_color", "oscuro"); return True
    if q in ("negro", "negra", "blanco", "blanca") and de == "persona": R["tono_piel"] = q; return True
    if q in ("gafas", "lentes", "anteojos"): R["gafas"] = True; S["_de"] = "gafas"; return True
    if q in ("reloj", "reloj_de_pulsera"): S["accesorios"] = ["reloj"]; S["_de"] = "nada"; return True
    if q in SIN and not (q == "capa" and de): sin.add(q); S["_de"] = "nada"; return True
    if q in ("manga_larga", "mangas_largas") and ro.get("prenda") == "camiseta": ro["prenda"] = "camiseta_larga"; return True
    if q in V.COMO_ES and (de_ropa or de is None and re.search("mang|tirant|rodill|tobill|cuello|escote", q)) and {"prenda", "abajo", "estilo"} & ro.keys(): ro.update(V.COMO_ES[q]); return True      # «sin mangas», «hasta la rodilla»: cómo es la prenda
    if q in ("largo", "larga", "corto", "corta") and ro.get("prenda", "").startswith("vestido"): ro["prenda"] = "vestido_" + ("largo" if q[0] == "l" else "corto"); return True
    if (x := "rayas" if q in ("rayas", "a_rayas", "franjas", "de_rayas") else V.busca(q, V.DIBUJO, V.IGUAL_DIBUJO) if de_ropa or de == "todo" else None) and x != "liso": en = "_abajo" if de in ("abajo", "dibujo_abajo") else ""; ro["patron" + en] = x; S["_de"] = "dibujo" + en if de_ropa else de; return True      # «de flores», «a cuadros»: de la prenda de que se habla
    if de in ("dibujo", "dibujo_abajo") and (c := _color(q, V.COLOR)):      # «de flores rojas» son las flores; «azul de flores blancas», también; «de flores azul», la tela
        k = "color" if de == "dibujo" else "color_abajo"; k2 = "color2" if "color2" not in ro and (k in ro or q[-1] == "s" and q not in ("gris", "burdeos")) else k; ro[k2] = c; return True
    if de_ropa and q in ("fresco", "fresca", "ligero", "ligera", "frescos", "frescas", "ligeros", "ligeras"): ro.setdefault("estilo", "verano"); return True
    if q in TELA and de_ropa and (ro.get("prenda", "").startswith(("vestido", "tunica", "toga")) or q in ("algodon", "lino", "punto", "tela")):
        if ro.get("prenda", "").startswith(("vestido", "tunica", "toga")): ro["tela"] = TELA[q]
        return True
    if q == "descalzo" or q == "descalza": ro["calzado"] = "descalzo"; return True
    if q in ("mono", "mono_naranja") and de is None and "prenda" not in ro and n == 1: ro["prenda"] = "overol_industrial"; S["_de"] = "prenda"; return True
    if p := _prenda(q):
        que, v = p; ropa_ya = ro.get("prenda"); parte = lambda x: V.CORTES[x][0] if x in V.CORTES else "arriba" if x in V.ARRIBA else "entero"
        if que == "prenda" and parte(v) == "abajo" and ropa_ya and parte(ropa_ya) == "arriba": que = "abajo"      # «camiseta blanca y pantaloneta azul»: cada una, en su sitio
        elif que == "prenda" and parte(v) == "arriba" and ropa_ya and parte(ropa_ya) == "abajo": ro["abajo"] = ro.pop("prenda"); "color" in ro and ro.update(color_abajo=ro.pop("color")); ropa_ya = None
        if que == "prenda" and q in ("casual",): ro["estilo"] = "casual"; return True
        if not (que == "prenda" and ropa_ya and q in ("camisa", "camiseta")): ro[que] = v      # «traje con camisa blanca»: la camisa ya va debajo
        else: S["_de"] = "segundo"; return True
        S["_de"] = que; return True
    if (e := V.busca(q, V.ESTILO, V.IGUAL_ESTILO)) and q not in OFICIO: ro["estilo"] = e; S["_de"] = "prenda" if q in V.SE_VISTE else de if de in ("prenda", "abajo", "dibujo", "dibujo_abajo") else "nada"; return True      # «vestido de verano amarillo»: el amarillo sigue siendo del vestido
    if c := _color(q, V.COLOR):
        donde = {"prenda": "color", "abajo": "color_abajo", "calzado": "color_calzado", "segundo": "color2"}.get(de)
        if donde: ro[donde] = c; S["_de"] = de; return True
        if de == "todo":                                       # «vestido de negro», «vestida de rojo»
            S["_todo"] = x = V.busca(c, V.COLOR) or c; ro["color"] = c; x in V.NEUTROS and ro.setdefault("color_abajo", c); S["_de"] = de; return True
        if de is None and n > 1: return False
    if q in tono and de in ("prenda", "abajo", "calzado"):
        k = {"prenda": "color", "abajo": "color_abajo", "calzado": "color_calzado"}[de]
        if k in ro: ro[k] += "_" + tono[q]
        return True
    if q in HOMBRE or q in MUJER or q in EDAD or q in OFICIO:
        if q in HOMBRE | MUJER: S.setdefault("sexo", "hombre" if q in HOMBRE else "mujer")
        if q in EDAD and ("edad" not in R or q in ("mayor", "anciano", "anciana", "joven")): R["edad"] = EDAD[q]
        if OFICIO.get(q): S["_oficio"] = OFICIO[q]
        if q in SIN_TRAJE: S["_traje"] = q
        S["_de"] = "persona"; return True
    if n == 1 and (o := oficio(q)) is not None: q in SIN_TRAJE and S.update(_traje=q); o and S.setdefault("sexo", o); S["_viste"] = q; S["_de"] = "persona"; return True
    if k := V.busca(q, V.COMPLEXION, V.FLACO):
        if k not in ("medio", "normal"): R["cuerpo_complexion"] = k; S["_de"] = de; return True
    if q in ("alto", "alta", "bajito", "bajita", "baja"): R["altura"] = 1.06 if q.startswith("alt") else 0.93; return True
    return False


def del_2d(d, avisos, quien) -> dict:
    """Una entrada del `reparto` del modo 2D, en los campos de este. Lo que allí es un dibujo y aquí no existe, se avisa."""
    R, ro = {}, {}; r = d.get("ropa") if isinstance(d.get("ropa"), dict) else {}
    if d.get("piel"): R["tono_piel"] = d["piel"]
    if d.get("ojos") and isinstance(d["ojos"], str): R["ojos"] = d["ojos"]
    if d.get("labios"): R["labios"] = d["labios"]
    if "pelo" in d: R["cabello_estilo"] = d["pelo"] or "calvo"
    if d.get("colorPelo"): R["cabello_color"] = d["colorPelo"]
    if "gafas" in d: R["gafas"] = bool(d["gafas"])
    if "bigote" in d: R["bigote"] = {"fino": "fino", "grande": "poblado"}.get(d["bigote"], bool(d["bigote"]))
    if d.get("barba"): R["barba"] = {**({"forma": "perilla"} if d["barba"] == "perilla" else {"largo": 0.8 if d["barba"] == "larga" else 0.3}), **({"color": d["colorBarba"]} if d.get("colorBarba") else {})}
    a = d.get("altura"); an = float(d.get("ancho") or 1)
    if a and float(a) <= 1.45: R["edad"] = 9 if float(a) > 1.1 else 6
    elif a: R["altura"] = float(a)
    if an >= 1.25 or an <= 0.88 or an >= 1.1: R["cuerpo_complexion"] = "corpulento" if an >= 1.25 else "robusto" if an >= 1.1 else "delgado"
    pa = V.limpio(r.get("patron") or "")
    ro["prenda"] = "tunica" if d.get("cuerpo") == "tunica" else {"traje": "traje", "chaleco": "traje", "peto": "overol", "botones": "camisa"}.get(pa) or ("camisa" if r.get("cuello") else "camiseta")
    if r.get("corbata"): ro["prenda"] = "traje"
    if pa in ("rayas", "franjas"): ro["patron"] = "rayas"
    elif pa not in ("", "liso", "traje", "peto", "botones", "chaleco"): avisos.append(f"{quien}: el dibujo de tela «{pa}» es del 2D; aquí va liso")
    for de, a in (("color", "color"), ("color2", "color2")):
        if r.get(de): ro[a] = r[de]
    if d.get("piernas"): ro["color_abajo"] = d["piernas"]
    if d.get("calzado"): ro["calzado"] = d["calzado"]
    if d.get("colorCalzado"): ro["color_calzado"] = d["colorCalzado"]
    if d.get("sombrero"): _falta("sombrero", avisos, quien)
    s = {"rasgos": R, "ropa": ro}
    if not d.get("sexo") and (d.get("pestanas") is True or V.limpio(d.get("pelo") or "") in ("coleta", "largo", "flequillo")): s["_quiza"] = "mujer"
    return s


CLAVES_2D = {"cuerpo", "ancho", "pelo", "colorPelo", "piernas", "calzado", "colorCalzado", "piel", "barba", "colorBarba", "sombrero"}


def _es_2d(d): return bool(CLAVES_2D & d.keys()) and "rasgos" not in d


def _sexo(p, s, avisos, quien, sem):
    """Hombre o mujer: lo que diga; si no, lo que diga su nombre; si no, la semilla."""
    x = V.limpio(p.get("sexo") or s.get("sexo") or "")
    if x: return "mujer" if x in MUJER or x[0] in "mf" and x != "masculino" else "hombre"
    for q in V.limpio(quien).split("_"):
        if q in MUJER: return "mujer"
        if q in HOMBRE: return "hombre"
    if s.get("_quiza"): return s["_quiza"]
    x = "mujer" if zlib.crc32(f"{sem}-sexo".encode()) & 1 else "hombre"; avisos.append(f"{quien}: no dice si es hombre o mujer; por su semilla, {x}"); return x


def campos(p, avisos, quien) -> dict:
    """La descripción, la forma 2D y los campos de este modo, juntos: gana lo más concreto."""
    s = {}
    for k in ("descripcion", "prompt", "aspecto"):
        if isinstance(p.get(k), str): s = _junta(s, frase(p[k], avisos, quien)); s.setdefault("_frase", p[k])
    for k in CAMPOS:                                           # «ropa»: «vestido rojo y botas negras» también vale
        if isinstance(p.get(k), str): s = _junta(s, {k: frase(p[k] if k == "ropa" else p[k], avisos, quien).get(k, {})}); p = {**p, k: {}}
    if _es_2d(p): s = _junta(s, del_2d(p, avisos, quien)); p = {k: v for k, v in p.items() if k not in CLAVES_2D | {"ropa", "ojos", "labios", "gafas", "barba", "bigote", "altura"}}
    s = _junta(s, {k: p[k] for k in ("rasgos", "ropa", "accesorios", "sexo") if p.get(k)}); s = _junta(s, {"cabello": V.menor(p["cabello"], avisos, quien)}) if p.get("cabello") else s; ro = s.setdefault("ropa", {}); s.setdefault("rasgos", {})
    for que in ("prenda", "arriba", "abajo", "calzado"):
        if isinstance(ro.get(que), str): x = con_color(que, ro.pop(que)); ro.update({k: v for k, v in x.items() if k in (que, "estilo") or k not in ro})
    if s["rasgos"].get("edad") and isinstance(s["rasgos"]["edad"], str): s["rasgos"]["edad"] = EDAD.get(V.limpio(s["rasgos"]["edad"]), s["rasgos"]["edad"])
    if (x := s.pop("_viste", None)) and (not {"prenda", "estilo", "arriba", "abajo"} & ro.keys() or ro.get("turno") and ro.get("estilo") == "casual"): avisos.append(f"{quien}: no sé cómo viste «{x}»; sale con ropa de calle. Si es otra, dila en «ropa»")
    return s


def canon(s) -> dict:
    """Lo pedido, con cada palabra en su forma de siempre: «jeans» y «vaqueros», o 40 y 42 años, piden lo mismo. Con esto compara la memoria."""
    R, ro = dict(s.get("rasgos") or {}), {x: y for x, y in (s.get("ropa") or {}).items() if x != "estado"}; pal = lambda *t: lambda v: V.busca(v, *t) or V.limpio(v); col = lambda t: lambda v: V.hexa(v, None, [], "", t) or V.limpio(v)
    if V.cambio(R.get("edad")) is None and (e := V.edad_de(R, [], "")) is not None: R.pop("edad_factor", None); R["edad"] = min(V.EDADES, key=lambda x: abs(x - e))
    for d, k, f in ((R, "tono_piel", pal(V.PIEL, V.IGUAL_PIEL)), (R, "cuerpo_complexion", pal(V.COMPLEXION, V.FLACO)), (R, "cabello_estilo", lambda v: list(V.PEINADO.get(V.busca(v, V.PEINADO) or "", [V.limpio(v)]))), (R, "cabello_color", col(V.TINTE)), (R, "ojos", col(V.OJOS)),
                    (ro, "prenda", lambda v: q if (q := V.limpio(v)) in ("vestido_largo", "vestido_corto", "henley", "polo") else V.busca(q, V.PRENDA, V.IGUAL_PRENDA) or q), (ro, "arriba", lambda v: V.busca(v, V.PRENDA, V.IGUAL_PRENDA) or V.limpio(v)), (ro, "patron", pal(V.DIBUJO, V.IGUAL_DIBUJO)), (ro, "patron_abajo", pal(V.DIBUJO, V.IGUAL_DIBUJO)), (ro, "abajo", pal(V.ABAJO, V.IGUAL_ABAJO)), (ro, "calzado", pal(V.CALZADO, V.IGUAL_CALZADO)), (ro, "estilo", pal(V.ESTILO, V.IGUAL_ESTILO)), *((ro, x, col(V.COLOR)) for x in ("color", "color2", "color_abajo", "color_calzado"))):
        if isinstance(d.get(k), str) and V.cambio(d[k]) is None: d[k] = f(d[k])
    for k in ("barba", "bigote"):
        if isinstance(R.get(k), (str, dict)) and V.cambio(R[k]) is None: R[k] = V.pelo_de_cara(k, R[k])
    return {**{x: s[x] for x in ("sexo", "cabello", "accesorios") if s.get(x)}, "rasgos": R, "ropa": ro}


def _aspecto(c, k): return c["cuerpo"].get("gender", 1) > 0.5, V.anos_de(c["cuerpo"]["age"]), k["piel"], k["pelo"]["color"], V.peinado(k["pelo"])      # lo que se ve de lejos


class Reparto:
    """Quiénes son los de una escena. `fichero`: dónde se guardan los recurrentes; `base`: función que da la ficha de un nombre de la librería; `memoria`: lo que
    se sabe de otras veces (memoria.DeEscena), o None para no mirarlo; `principales`: los ids de los que pueden salir, si es el acto de un vídeo (None: cualquiera)."""
    def __init__(s, base, fichero=None, escena="", memoria=None, principales=None):
        s.memoria, s.solo = memoria, principales; s.base, s.escena, s.fichero = base, escena, Path(fichero) if fichero else None; s.fijos = json.loads(s.fichero.read_text(encoding="utf-8")) if s.fichero and s.fichero.exists() else {}; s.nuevos = False; s.vistos = {}

    def quien(s, p, avisos, id_=None) -> dict:
        """Un personaje del JSON (o una frase) → {id, tipo, base, seed, cuerpo, capa, frase, recurrente, pide, memoria}. `pide`: su petición, para la memoria (None si no
        se puede repetir); `memoria`: de qué generación viene, si ya había salido."""
        if isinstance(p, str): p = {"descripcion": p}
        pid = str(id_ or p.get("personaje_id") or p.get("id") or "personaje")
        if f := s._principal(p, pid, avisos): return s._fijo(f, p, pid, avisos)
        rec = bool(p.get("recurrente")) or pid in s.fijos and p.get("recurrente") is not False; F = s.fijos.get(pid) if rec else None; como = de = None
        if F:
            c, k = F["cuerpo"], F["capa"]; pide = {**campos(p, [], pid)}; q = {"base": F["base"], "seed": F["seed"]}
            if (pide.get("rasgos") or {k_: v for k_, v in pide.get("ropa", {}).items() if k_ != "estado"}) and s._huella(p) != F.get("pide"): avisos.append(f"{pid}: es recurrente y ya se sabe cómo es; lo que pide distinto no se aplica. Para cambiarlo en esta escena, va en «cambios»")
        else:
            pide = campos(p, avisos, pid); sem = p.get("seed"); sem = zlib.crc32(f"{pid}{'' if rec else '-' + s.escena}".encode()) % 100000 if sem is None else sem; b = p.get("libreria_base"); libre = not b
            if libre: pide["sexo"] = _sexo(p, pide, avisos, pid, sem); b = {"hombre": "ref_hombre", "mujer": "ref_mujer"}[pide["sexo"]]
            M = s.memoria if libre and p.get("seed") is None else None; como = canon({**pide, "accesorios": p.get("accesorios") or pide.get("accesorios")}) if libre and p.get("seed") is None and not rec and not p.get("cambios") else None      # con semilla, siempre el mismo
            if M and como: de = M.persona(pid, como); sem = (sem + 7919 * M.vuelta(pid, como)) % 100000
            f, b = s.base(b, avisos, pid); sale = lambda x, av: V.personaje({"personaje_id": pid, "seed": x, "libre": libre, "accesorios": p.get("accesorios") or pide.get("accesorios"), "rasgos": pide["rasgos"], "ropa": pide["ropa"], "cabello": pide.get("cabello")}, f, av, M and (lambda y: M.hechas(V.sitio(M.lib, y)))); c, k = sale(sem, avisos)
            if libre and p.get("seed") is None and not de: c, k, sem = s._otro(pid, sale, c, k, sem)
            q = {"base": b, "seed": sem}
            if de: c, k = de; de = M.de[pid]
            if rec: s.fijos[pid] = {**q, "pide": s._huella(p), "cuerpo": c, "capa": k}; s.nuevos = True
        if cam := p.get("cambios"):
            m = s._cambio(cam, avisos, pid); c, k = V.retoca({"personaje_id": pid, "seed": q["seed"], "rasgos": m["rasgos"], "ropa": m["ropa"], "accesorios": m.get("accesorios"), "cabello": m.get("cabello")}, c, k, avisos)
        s.vistos[pid] = _aspecto(c, k); r = {"id": pid, "tipo": "dinamico", **q, "cuerpo": c, "capa": k, "frase": pide.get("_frase"), "recurrente": rec, "pide": como, "memoria": de}
        if g := p.get("guardar_como_principal"):               # la respuesta a «¿guardar como personaje principal?», si ya viene en el JSON
            if x := PR.propone(r, "escena", s.escena):
                try: return s._fijo(PR.decide(x["id"], True, g if isinstance(g, str) else None), p, pid, avisos)
                except ValueError as e: avisos.append(f"{pid}: no se guarda como principal: {e}")
        return r

    def _otro(s, pid, sale, c, k, sem):
        """Dos desconocidos de la misma escena no son la misma persona con otra camisa: si al segundo le tocan la piel y el pelo del primero, se le busca otro aspecto (siempre el mismo). Lo que se haya pedido igual para los dos no se toca."""
        def igual(c, k): x, e, *y, pe = _aspecto(c, k); return max((1 + (pe == v[4]) for n, v in s.vistos.items() if n != pid and v[0] == x and abs(v[1] - e) < 15 and [*v[2:4]] == y), default=0)
        r = igual(c, k), c, k, sem
        for j in range(1, 9):
            if not r[0]: break
            x = (sem + 104729 * j) % 100000; c, k = sale(x, []); r = min(r, (igual(c, k), c, k, x), key=lambda z: z[0])
        return r[1:]

    def _principal(s, p, pid, avisos):
        """El principal que le toca, o None si es de los dinámicos. Lo dice `tipo_personaje`; sin él, basta con llamarse como uno de la galería."""
        t = V.limpio(p.get("tipo_personaje") or ""); g = p.get("guardar_como_principal"); n = p.get("principal") or p.get("nombre") or (g if isinstance(g, str) else None) or pid
        if t == "dinamico": return None
        if t not in ("", "fijo"): avisos.append(f"{pid}: «tipo_personaje» es «fijo» o «dinamico», no «{p['tipo_personaje']}»")
        f = PR.busca(n)
        if f and s.solo is not None and f["id"] not in s.solo:                      # existe, pero quien encargó el vídeo no lo ha elegido
            if t == "fijo" or p.get("principal"): raise ValueError(f"{pid}: {f['nombre']} es un personaje principal, y este vídeo no lo lleva. Descríbelo con lo que se ve (edad, piel, pelo, ropa) y sale alguien nuevo")
            return None
        if t == "fijo" and not f: avisos.append(f"{pid}: no hay ningún personaje principal «{n}» (hay: {', '.join(x['nombre'] for x in PR.todos()) or 'ninguno'}); sale como dinámico")
        return f

    def _fijo(s, f, p, pid, avisos):
        """Un principal: su maestro tal cual, y encima solo la ropa, los accesorios y lo menor del pelo. El corte o el color del pelo, si el guion lo pide en «cambios»."""
        c, k = copy.deepcopy((f["cuerpo"], f["capa"])); c["maestro"] = PR.maestro(f); ve = f.get("vestuario") or {}; r = p.get("ropa"); con = V.limpio(r) if isinstance(r, str) else V.limpio(r.get("conjunto") or "") if isinstance(r, dict) else ""
        if con in ve: p = {**p, "ropa": {**ve[con], **({x: y for x, y in r.items() if x != "conjunto"} if isinstance(r, dict) else {})}}
        elif isinstance(r, dict) and r.get("conjunto"): avisos.append(f"{pid}: «{r['conjunto']}» no está en el vestuario de {f['nombre']}; hay: {', '.join(ve)}")
        pide = campos(p, avisos, pid); ro = {x: y for x, y in (pide.get("ropa") or {}).items() if x not in ("estado", "conjunto")}; ra = pide["rasgos"]; pe = dict(pide.get("cabello") or {}); viste = lambda ropa: V.retoca({"personaje_id": pid, "ropa": ropa}, c, k, avisos)[1]
        if (base := ve.get(f.get("ropa") or "")) and not {"prenda", "estilo"} & ro.keys(): k = viste(base)      # sin decir otra cosa, lo suyo; y «color» a secas le cambia el color
        if (x := V.busca(ra.get("cabello_estilo") or "", V.MONO)) or V.busca(ra.get("cabello_estilo") or "", V.PEINADO) in ("coleta", "recogido"): pe.setdefault("recogido", V.MONO[x] if x else True)
        if no := [x for x in ra if x not in ("gafas", "cabello_estilo") or x == "cabello_estilo" and not pe.get("recogido")]: avisos.append(f"{pid}: {f['nombre']} es un personaje fijo; no se le cambia {', '.join(no)}. Si el guion pide otro pelo, va en «cambios»")
        k = V.retoca({"personaje_id": pid, "ropa": ro, "cabello": pe, "accesorios": p.get("accesorios") or pide.get("accesorios"), "rasgos": {x: y for x, y in ra.items() if x == "gafas"}}, c, k, avisos)[1]
        if cam := p.get("cambios"):
            m = s._cambio(cam, avisos, pid); si = {x: y for x, y in m["rasgos"].items() if x.startswith("cabello_") or x == "canas"}
            if no := [x for x in m["rasgos"] if x not in si]: avisos.append(f"{pid}: {f['nombre']} es un personaje fijo; ni «cambios» le toca {', '.join(no)}")
            k = V.retoca({"personaje_id": pid, "rasgos": si, "ropa": m["ropa"], "cabello": m.get("cabello"), "accesorios": m.get("accesorios")}, c, k, avisos)[1]
        return {"id": pid, "tipo": "fijo", "principal": f["id"], "base": f["id"], "seed": 0, "cuerpo": c, "capa": k, "frase": pide.get("_frase"), "recurrente": True, "pide": None, "memoria": None}

    def _huella(s, p): return zlib.crc32(json.dumps({k: v for k, v in p.items() if k in {"rasgos", "ropa", "descripcion", "prompt", "aspecto", "sexo", "seed", "libreria_base"} | CLAVES_2D}, sort_keys=True).encode())

    def _cambio(s, c, avisos, pid):
        """«cambio de ropa: traje negro», «envejece 20 años», {"envejece": 20} o los campos de siempre."""
        if isinstance(c, list): r = {}; [r.update(_junta(r, s._cambio(x, avisos, pid))) for x in c]; return r
        if isinstance(c, str):
            t = re.sub(r"cambi(o|a|ar)\s+de\s+(ropa|peinado|pelo|vestuario)\s*:?", lambda m: " pelo " if m[2] in ("peinado", "pelo") else " ", c.lower()); m = re.search(r"envejec\w*\s*(\d+)?(\s*años)?", t); e = None
            if m: e = int(m[1] or 25); t = t.replace(m[0], " ")
            r = campos({"descripcion": t}, avisos, pid); r["rasgos"].update({"envejece": e} if e else {})
        else: r = campos({k: v for k, v in c.items() if k != "envejece"}, avisos, pid); r["rasgos"].update({"envejece": float(c["envejece"])} if c.get("envejece") else {})
        if not r["rasgos"] and not r["ropa"] and not r.get("cabello"): avisos.append(f"{pid}: no entiendo el cambio «{c}»; sigue igual")
        return r

    def guarda(s):
        if s.nuevos and s.fichero: s.fichero.parent.mkdir(parents=True, exist_ok=True); s.fichero.write_text(json.dumps(s.fijos, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")


def actuacion(que, avisos, quien):
    """Cómo actúa → (verbo o None, ánimo). `que`: «nervioso», «caminar nervioso», {"nervioso": 0.6, "cansado": 0.4}, o varios con su segundo,
    [[0, "caminar confiado"], [3, "correr asustado"]] → (None, [(0, "camina", "confiado"), (3, "corre", "miedo")])."""
    import movimiento as MV
    if isinstance(que, list):
        r = []
        for t, a in sorted(((float(x[0]), x[1]) for x in que), key=lambda x: x[0]): v, m = actuacion(a, avisos, quien); r.append((t, v, m))
        return (None, [(0.0, *r[0][1:]), *r[1:]]) if r else (None, None)
    if not que: return None, None
    v, a = MV.entiende(que) if isinstance(que, str) else (None, que)
    try: MV.actuacion(a)
    except ValueError as e: avisos.append(f"{quien}: {e}"); a = None
    if v is None and a is None: avisos.append(f"{quien}: no entiendo la actuación «{que}»; hay: {', '.join(MV.ANIMOS)}")
    return v, a


def uno(dice):
    """La descripción de varios, dicha de uno: «mujeres mayores con gafas» → «mujer mayor con gafas». Lo que llevan se queda como está."""
    from trabajos import singular
    w = str(dice).split(); k = next((i for i, x in enumerate(w) if V.limpio(x) in ("con", "de", "en", "que")), len(w)); return " ".join([re.sub(r"\w+", lambda m: singular(m[0]), x) for x in w[:k]] + w[k:])


def abre_grupos(J, avisos):
    """`{"personaje_id": "banista", "cantidad": 4, "descripcion": "mujer en vestido de baño"}` son cuatro personas, cada una con su semilla: otra cara, otro cuerpo, otro pelo. Un campo con una lista (`"color": ["rojo", "azul"]`)
    reparte uno a cada una."""
    r = []; reparte = lambda v, i: {k: reparte(x, i) if isinstance(x, dict) else x[i % len(x)] if isinstance(x, list) and x and k in ("color", "color2", "color_abajo", "color_calzado", "patron", "prenda", "estilo", "tono_piel", "cabello_estilo", "cabello_color", "cuerpo_complexion", "edad", "sexo", "descripcion") else x for k, x in v.items()}
    for p in J["personajes"]:
        try: n = int(p.get("cantidad") or 1)
        except (TypeError, ValueError): avisos.append(f"{p.get('personaje_id') or 'un grupo'}: no entiendo la cantidad «{p['cantidad']}»; sale uno"); n = 1
        if n > TOPE_GRUPO: avisos.append(f"{p.get('personaje_id') or 'un grupo'}: {n} personas una a una son muchas; salen {TOPE_GRUPO}, y las demás van mejor en «multitud»"); n = TOPE_GRUPO
        b = str(p.get("personaje_id") or p.get("grupo") or V.limpio(" ".join(str(p.get("descripcion") or "persona").split()[:2])) or "persona"); sitios = p.get("posiciones") or []
        d = p.get("descripcion"); d = d if d is not None or n < 2 else next((x for x in [uno(re.sub(r"[_\W]+", " ", b).strip())] if (y := V.limpio(x).split("_")[0]) in HOMBRE | MUJER | set(OFICIO) or oficio(y) is not None), None); dicen = None if n < 2 or not isinstance(d, str) else [uno(d)] * n if p.get("sexo") else mezcla(uno(d), n)      # {«personaje_id»: «pescadores», «cantidad»: 4} ya dice lo que son
        for i in range(max(1, n)): q = reparte({k: v for k, v in p.items() if k not in ("cantidad", "grupo", "posiciones", "variacion")}, i) if n > 1 or "cantidad" in p else p; r.append(q if n == 1 else {**copy.deepcopy(q), **({"descripcion": dicen[i]} if dicen else {}), "personaje_id": f"{b}_{i + 1}", "_grupo": b, **({"posicion": sitios[i]} if i < len(sitios) else {})})
    J["personajes"] = r; return J


def turnos(J):
    """A quienes se les pide la misma ropa, sean o no de un grupo, no les sale el mismo conjunto ni el mismo color mientras haya otros; ni a quienes llevan la misma prenda sin que se diga de qué color («tres mujeres con vestido»). A los de un grupo a quienes nadie viste, lo mismo, con ropa de calle; y si van de uniforme, al revés: todos iguales."""
    igual = {}
    for p in J["personajes"]:                                  # con qué se compara: la palabra con que se pide la ropa, si no dice más
        if p.get("principal") or V.limpio(p.get("tipo_personaje") or "") == "fijo" or p.get("seed") is not None or p.get("recurrente"): continue
        c = campos({k: v for k, v in p.items() if k in ("descripcion", "prompt", "aspecto", "ropa", "sexo")}, [], "x"); ro = c.get("ropa") or {}; pr = V.busca(ro["prenda"], V.PRENDA, V.IGUAL_PRENDA) if ro.get("prenda") else None; q = None if pr else V.busca(ro.get("prenda") or ro.get("estilo") or "", V.ESTILO, V.IGUAL_ESTILO)
        if not q and p.get("_grupo") and not {"prenda", "estilo", "arriba", "abajo"} & ro.keys(): q = "casual"
        if q and ("dibujo" in V.ESTILO[q] or p.get("_grupo")) or pr and not ro.get("color"): igual.setdefault((q, pr), []).append((p, V.limpio(c.get("sexo") or "")[:1]))
    for (q, pr), ps in igual.items():
        van = {}
        for i, (p, sx) in enumerate(ps if len(ps) > 1 else ()): ro = p.get("ropa"); k = van[sx] = van.get(sx, -1) + 1; p["ropa"] = {**({"estilo": q} if q else {}), **(ro if isinstance(ro, dict) else frase(ro, [], "x").get("ropa", {}) if isinstance(ro, str) else {}), "turno": [0, f"{p.get('_grupo')}-{q}", 0] if q == "uniforme" else [i, f"{J.get('escena_id', '')}-{q or pr}", k]}


def de_la_multitud(M, avisos) -> list:
    """Cómo es cada uno de los cuerpos de la multitud (variacion.arquetipo): su `descripcion` («turistas», «niños», «soldados») y su `ropa`, que es un estilo («invierno»), una prenda, una frase («camisa blanca y pantalón negro») o los campos de la de una persona. None, a quien le toque ser cualquiera."""
    d, ropa, r = M.get("descripcion"), M.get("ropa"), []; ropa = {"estilo": q} if isinstance(ropa, str) and (q := V.busca(ropa, V.ESTILO, V.IGUAL_ESTILO)) else ropa
    for i, x in enumerate(mezcla(uno(d), V.ARQUETIPOS) if d else [None] * V.ARQUETIPOS):
        c = campos({k: v for k, v in (("descripcion", x), ("ropa", ropa)) if v}, avisos if not i else [], "la multitud"); c["ropa"].pop("turno", None); r.append({k: c[k] for k in ("sexo", "rasgos", "ropa", "cabello") if c.get(k)} or None)
    return r


TOPE_GRUPO = 12         # personas de un grupo que salen una a una: cada una es un cuerpo entero con sus mandos


def une_2d(J):
    """El `reparto` de arriba del JSON (la forma del 2D: por nombre) dentro de `personajes`; los que solo están en él, también salen."""
    r = J.pop("reparto", None) or {}; r = r if isinstance(r, dict) else {}; ps = J["personajes"]; ps[:] = [{"descripcion": p} if isinstance(p, str) else p for p in ps]; ya = {}
    for p in ps: ya[str(p.get("personaje_id") or p.get("actor") or p.get("quien") or "")] = p
    for n, d in r.items():
        d = {"descripcion": d} if isinstance(d, str) else dict(d)
        if n in ya: m = {**d, **ya[n]}; ya[n].clear(); ya[n].update(m)      # lo que la escena diga de él manda sobre su ficha
        else: ps.append({**d, "personaje_id": n})
    return J


if __name__ == "__main__":
    import sys
    av = []; R = Reparto(ficha); q = R.quien(" ".join(sys.argv[1:]), av); print(json.dumps(frase(" ".join(sys.argv[1:])), ensure_ascii=False, indent=1)); print(json.dumps(q["capa"], ensure_ascii=False, indent=1)); print(V.piezas(q["capa"])); print(*av, sep="\n")
