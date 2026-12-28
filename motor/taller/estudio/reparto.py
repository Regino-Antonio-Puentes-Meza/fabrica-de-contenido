"""El reparto que manda el orquestador, leído. Sin Blender. Un personaje puede venir de tres formas, y se pueden mezclar:

- con los campos de este modo (`rasgos`, `ropa`, `actuacion`…, en ESCENAS.md);
- con la forma `reparto` del modo 2D (motor/API.md § 5): `{"rey": {"cuerpo": "tunica", "ropa": {"color": "#b3121d"}, "pelo": "largo", …}}`;
- con una frase: `"mujer mayor, piel morena, pelo rizado blanco, abrigo verde oscuro y botas negras; camina nerviosa"`.

Nadie es fijo: lo que no se dice lo decide su semilla, y sin semilla cada escena tiene la suya. Con `"recurrente": true`, la primera vez se guarda
quién salió (en `reparto.json`) y las demás tomas lo repiten tal cual, pida lo que pida el JSON. Solo cambia con `"cambios"`, y solo en esa
escena: `"cambio de ropa: traje negro"`, `{"envejece": 20}` o los campos de siempre."""
import copy
import json
import re
import zlib
from pathlib import Path

import variacion as V

HOMBRE = {"hombre", "senor", "chico", "nino", "muchacho", "abuelo", "anciano", "viejo", "joven_hombre", "varon", "caballero", "rey", "padre", "papa", "hermano", "hijo", "tio", "principe", "soldado", "obrero", "policia", "guerrero", "monje", "mago", "profesor", "medico", "ingeniero", "mecanico", "granjero", "campesino", "el"}
MUJER = {"mujer", "senora", "chica", "nina", "muchacha", "abuela", "anciana", "vieja", "dama", "reina", "madre", "mama", "hermana", "hija", "tia", "princesa", "obrera", "guerrera", "monja", "bruja", "profesora", "medica", "doctora", "ingeniera", "mecanica", "granjera", "campesina", "ella"}
EDAD = {"nino": 9, "nina": 9, "hijo": 9, "hija": 9, "infantil": 9, "adolescente": 14, "chico": 20, "chica": 20, "muchacho": 18, "muchacha": 18, "joven": 23, "adulto": 35, "adulta": 35, "maduro": 52, "madura": 52, "senor": 52, "senora": 52, "mayor": 70, "anciano": 78, "anciana": 78, "viejo": 74, "vieja": 74, "abuelo": 72, "abuela": 72}
OFICIO = {"obrero": "trabajo", "obrera": "trabajo", "mecanico": "trabajo", "mecanica": "trabajo", "policia": "uniforme", "soldado": "uniforme", "rey": "epoca", "reina": "epoca", "principe": "epoca", "princesa": "epoca", "guerrero": "epoca", "guerrera": "epoca", "campesino": "epoca", "campesina": "epoca", "mago": "epoca", "bruja": "epoca", "monje": "epoca", "monja": "epoca"}
VACIAS = {"de", "del", "la", "el", "los", "las", "un", "una", "unos", "unas", "color", "tono", "y", "e", "con", "su", "sus", "es", "lleva", "viste", "vestido_de", "tela"}
SIN = {"barba": "la barba", "perilla": "la perilla", "barbudo": "la barba", "sombrero": "el sombrero", "gorra": "la gorra", "corona": "la corona", "bufanda": "la bufanda", "guantes": "los guantes", "corbata": "la corbata suelta (el traje ya la trae)", "capa": "la capa", "delantal": "el delantal", "chaleco": "el chaleco", "tatuaje": "el tatuaje", "tatuajes": "los tatuajes", "cicatriz": "la cicatriz"}
CAMPOS = ("rasgos", "ropa")
IGUAL_LOS_DOS = {"persona", "atleta", "poeta", "alguien", "gente", "figura", "personaje", "color", "mayor"}
IGNORA = set("alguien algo anos aspecto aire bastante cada cara casi como complexion cuerpo donde edad entre estatura estilo forma gente gran llevando llevan media mediana mediano mientras muchos mucho metro metros para pelos persona personaje piel poco porque puesta puesto quien rostro ropa ropas siempre sobre tiene tienen tipo toda todo unas unos usa viste vistiendo".split())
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
    avisos.append(f"{quien}: {SIN[x]} {'no van' if s else 'no va'} con la persona en 3D realista; " + (f"si está en la librería, ponl{'a' if ella else 'o'}{s} en «objetos» con `constraint: cabeza`" if x in ("sombrero", "gorra", "corona") else f"sale sin {'ella' if ella else 'él' if not s else 'ellos'}{s if ella else ''}"))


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


def con_color(que, valor):
    """«botas negras» o «pantalón gris oscuro» en un campo de una sola prenda: la prenda y su color, por separado."""
    w = [x for x in V.limpio(valor).split("_") if x not in VACIAS]
    for i in range(len(w), 0, -1):
        if (p := _prenda("_".join(w[:i]))) and p[0] == que: c = "_".join(w[i:]); return p[1], (c if c and _color(c, V.COLOR) else None)
    return valor, None


def frase(texto, avisos=None, quien="personaje") -> dict:
    """Lo que dice una frase de un personaje, en los campos de este modo. Cada color es de lo último que se ha nombrado."""
    avisos = [] if avisos is None else avisos; t = str(texto).lower(); R, ro, S = {}, {}, {"rasgos": {}, "ropa": {}}; R, ro = S["rasgos"], S["ropa"]; sin = set()
    t = re.sub(r"\bvestid[oa]s? (de|con|como)\b", " ", t)      # «vestida de gala» no es un vestido
    if m := re.match(r"\s*(una?)\s+(?!persona)", t): S["sexo"] = "mujer" if m[1] == "una" else "hombre"      # «una policía»
    if "moño" in t: t = t.replace("moño", "coleta"); avisos.append(f"{quien}: el moño sale como coleta")
    if m := re.search(r"(\d{1,2})\s*años", t): R["edad"] = int(m[1]); t = t.replace(m[0], " ")
    if m := re.search(r"(\d[.,]\d{1,2})\s*(m\b|metros)", t): R["altura"] = float(m[1].replace(",", ".")); t = t.replace(m[0], " ")
    if (m := re.search(r"\b(?:rayas|franjas)\s+(\w+)\s+y\s+(\w+)", t)) and _color(V.limpio(m[1]), V.COLOR) and _color(V.limpio(m[2]), V.COLOR): ro["color2"] = V.limpio(m[2]); t = t.replace(m[0], "rayas " + m[1])      # «de rayas rojas y blancas»
    raro = []
    for trozo in re.split(r"[,;.:()\n]| y | con | pero ", t):
        w = [x for x in V.limpio(trozo).split("_") if x]; i = 0; de = None; hace = False      # `de`: a qué le toca el siguiente color
        while i < len(w):
            for n in (4, 3, 2, 1):                             # primero las expresiones largas: «azul marino», «pantalón corto», «por los hombros»
                q = "_".join(w[i:i + n]); q2 = "_".join(x for x in w[i:i + n] if x not in VACIAS)
                if len(w) - i < n or (n > 1 and (w[i] in VACIAS or w[i + n - 1] in VACIAS)): continue
                if _toma(q, n, de, R, ro, S, sin) or (q2 != q and q2 and _toma(q2, n, de, R, ro, S, sin)): de = S.pop("_de", de); i += n; break
            else: hace = hace or _actua(w[i]); hace or raro.append(w[i]); i += 1      # «corre bajo la lluvia»: desde el verbo, no es aspecto
        S.pop("_de", None)
    if raro := [x for x in dict.fromkeys(raro) if len(x) > 3 and x not in IGNORA | VACIAS]: avisos.append(f"{quien}: de su frase no entiendo «{'», «'.join(raro)}»; sale sin eso")
    if "sexo" not in S and (w := [x for x in V.limpio(texto).split("_") if x]):      # «ejecutiva de 40 años»: lo dice la primera palabra
        x = w[0]; o = None if x in IGUAL_LOS_DOS or V.busca(x, V.PEINADO) or x in ("pelo", "piel", "ojos", "ropa", "cara") or _prenda(x) else "mujer" if re.search(r"(iva|ora|era|ina|esa|eta|ica|ogada|nera)$", x) else "hombre" if re.search(r"(ivo|or|ero|ico|ogado|nero)$", x) else None
        if o: S["sexo"] = o
    for x in sorted(sin): _falta(x, avisos, quien)
    if "estilo" not in ro and "prenda" not in ro and S.get("_oficio"): ro["estilo"] = S["_oficio"]
    S.pop("_oficio", None)
    if R.pop("_calvo", None): R["cabello_estilo"] = "calvo"
    return {k: v for k, v in S.items() if v}


def _actua(x):
    import movimiento as MV
    return any(MV.entiende(x))                                 # «camina nerviosa» no es aspecto: lo lee la actuación


def _toma(q, n, de, R, ro, S, sin) -> bool:
    """Una expresión de la frase: si se entiende, a su campo. `S["_de"]` queda diciendo de qué se está hablando."""
    tono = {"claro": "claro", "clara": "claro", "oscuro": "oscuro", "oscura": "oscuro", "claros": "claro", "oscuros": "oscuro", "claras": "claro", "oscuras": "oscuro"}
    if q in ("pelo", "cabello", "melena", "cabellera"): S["_de"] = "pelo"; q == "melena" and R.setdefault("cabello_estilo", "melena"); return True
    if q in ("piel", "tez"): S["_de"] = "piel"; return True
    if q in ("ojos", "mirada"): S["_de"] = "ojos"; return True
    if de == "piel":
        if V.busca(q, V.PIEL, V.IGUAL_PIEL): R["tono_piel"] = q; return True
    if de == "ojos" and V.busca(q, V.OJOS): R["ojos"] = V.busca(q, V.OJOS); return True
    if de == "ojos" and q in tono: R["ojos"] = "avellana" if tono[q] == "claro" else "oscuro"; return True
    if de == "pelo":
        if q in V.LARGO: R["cabello_largo"] = q; return True
        if q in ("largo", "larga"): R["cabello_largo"] = "largo"; return True
        if q in ("corto", "corta", "muy_corto"): R["cabello_largo"] = "corto"; return True
        if _color(q, V.TINTE) and not V.busca(q, V.PEINADO): R["cabello_color"] = q; return True
        if p := V.busca(q, V.PEINADO): R["cabello_estilo"] = p; return True
    if q in ("rubio", "rubia", "pelirrojo", "pelirroja", "castano", "castana", "canoso", "canosa") and de not in V.CALZADO: R["cabello_color"] = V.busca(q, V.PELO); return True
    if q in ("calvo", "calva"): R["_calvo"] = True; return True
    if q in ("rapado", "rapada", "coleta", "rizos", "afro", "flequillo", "tirabuzones", "trenza", "trenzas"): R["cabello_estilo"] = V.busca(q, V.PEINADO); S["_de"] = "pelo"; return True
    if q in ("moreno", "morena") and de in (None, "persona"): R["tono_piel"] = "moreno"; R.setdefault("cabello_color", "oscuro"); return True
    if q in ("negro", "negra", "blanco", "blanca") and de == "persona": R["tono_piel"] = q; return True
    if q in ("gafas", "lentes", "anteojos"): R["gafas"] = True; S["_de"] = "gafas"; return True
    if q in ("bigote", "bigotudo"): R["bigote"] = True; S["_de"] = "pelo"; return True
    if q in ("reloj", "reloj_de_pulsera"): S["accesorios"] = ["reloj"]; S["_de"] = "nada"; return True
    if q in SIN and not (q == "capa" and de): sin.add(q); S["_de"] = "nada"; return True
    if q in ("manga_larga", "mangas_largas") and ro.get("prenda") == "camiseta": ro["prenda"] = "camiseta_larga"; return True
    if q in ("largo", "larga", "corto", "corta") and ro.get("prenda", "").startswith("vestido"): ro["prenda"] = "vestido_" + ("largo" if q[0] == "l" else "corto"); return True
    if q in ("rayas", "a_rayas", "franjas", "de_rayas"): ro["patron"] = "rayas"; return True
    if q == "descalzo" or q == "descalza": ro["calzado"] = "descalzo"; return True
    if q in ("mono", "mono_naranja") and de is None and "prenda" not in ro and n == 1: ro["prenda"] = "overol_industrial"; S["_de"] = "prenda"; return True
    if p := _prenda(q):
        que, v = p; ropa_ya = ro.get("prenda")
        if que == "prenda" and q in ("casual",): ro["estilo"] = "casual"; return True
        if not (que == "prenda" and ropa_ya and q in ("camisa", "camiseta")): ro[que] = v      # «traje con camisa blanca»: la camisa ya va debajo
        else: S["_de"] = "segundo"; return True
        S["_de"] = que; return True
    if (e := V.busca(q, V.ESTILO, V.IGUAL_ESTILO)) and q not in OFICIO: ro["estilo"] = e; S["_de"] = "nada"; return True
    if c := _color(q, V.COLOR):
        donde = {"prenda": "color", "abajo": "color_abajo", "calzado": "color_calzado", "segundo": "color2"}.get(de)
        if donde: ro[donde] = c; S["_de"] = de; return True
        if de is None and n > 1: return False
    if q in tono and de in ("prenda", "abajo", "calzado"):
        k = {"prenda": "color", "abajo": "color_abajo", "calzado": "color_calzado"}[de]
        if k in ro: ro[k] += "_" + tono[q]
        return True
    if q in HOMBRE or q in MUJER or q in EDAD or q in OFICIO:
        if q in HOMBRE | MUJER: S.setdefault("sexo", "hombre" if q in HOMBRE else "mujer")
        if q in EDAD and ("edad" not in R or q in ("mayor", "anciano", "anciana", "joven")): R["edad"] = EDAD[q]
        if q in OFICIO: S["_oficio"] = OFICIO[q]
        S["_de"] = "persona"; return True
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
    if "bigote" in d: R["bigote"] = bool(d["bigote"])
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
    for k in ("barba", "sombrero"):
        if d.get(k): _falta(k, avisos, quien)
    s = {"rasgos": R, "ropa": ro}
    if not d.get("sexo") and (d.get("pestanas") is True or V.limpio(d.get("pelo") or "") in ("coleta", "largo", "flequillo")): s["_quiza"] = "mujer"
    return s


CLAVES_2D = {"cuerpo", "ancho", "pelo", "colorPelo", "piernas", "calzado", "colorCalzado", "piel", "barba", "sombrero"}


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
    if _es_2d(p): s = _junta(s, del_2d(p, avisos, quien)); p = {k: v for k, v in p.items() if k not in CLAVES_2D | {"ropa", "ojos", "labios", "gafas", "bigote", "altura"}}
    s = _junta(s, {k: p[k] for k in ("rasgos", "ropa", "accesorios", "sexo") if p.get(k)}); ro = s.setdefault("ropa", {}); s.setdefault("rasgos", {})
    for que, donde in (("prenda", "color"), ("abajo", "color_abajo"), ("calzado", "color_calzado")):
        if isinstance(ro.get(que), str): ro[que], c = con_color(que, ro[que]) if que != "prenda" or not _prenda(V.limpio(ro[que])) else (ro[que], None); c and ro.setdefault(donde, c)
    if s["rasgos"].get("edad") and isinstance(s["rasgos"]["edad"], str): s["rasgos"]["edad"] = EDAD.get(V.limpio(s["rasgos"]["edad"]), s["rasgos"]["edad"])
    return s


class Reparto:
    """Quiénes son los de una escena. `fichero`: dónde se guardan los recurrentes; `base`: función que da la ficha de un nombre de la librería."""
    def __init__(s, base, fichero=None, escena=""):
        s.base, s.escena, s.fichero = base, escena, Path(fichero) if fichero else None; s.fijos = json.loads(s.fichero.read_text(encoding="utf-8")) if s.fichero and s.fichero.exists() else {}; s.nuevos = False

    def quien(s, p, avisos, id_=None) -> dict:
        """Un personaje del JSON (o una frase) → {id, base, seed, cuerpo, capa, frase, recurrente}."""
        if isinstance(p, str): p = {"descripcion": p}
        pid = str(id_ or p.get("personaje_id") or p.get("id") or "personaje"); rec = bool(p.get("recurrente")) or pid in s.fijos and p.get("recurrente") is not False; F = s.fijos.get(pid) if rec else None
        if F:
            c, k = F["cuerpo"], F["capa"]; pide = {**campos(p, [], pid)}; q = {"base": F["base"], "seed": F["seed"]}
            if (pide.get("rasgos") or {k_: v for k_, v in pide.get("ropa", {}).items() if k_ != "estado"}) and s._huella(p) != F.get("pide"): avisos.append(f"{pid}: es recurrente y ya se sabe cómo es; lo que pide distinto no se aplica. Para cambiarlo en esta escena, va en «cambios»")
        else:
            pide = campos(p, avisos, pid); sem = p.get("seed"); sem = zlib.crc32(f"{pid}{'' if rec else '-' + s.escena}".encode()) % 100000 if sem is None else sem; b = p.get("libreria_base"); libre = not b
            if libre: b = {"hombre": "ref_hombre", "mujer": "ref_mujer"}[_sexo(p, pide, avisos, pid, sem)]
            f, b = s.base(b, avisos, pid); c, k = V.personaje({"personaje_id": pid, "seed": sem, "libre": libre, "accesorios": p.get("accesorios") or pide.get("accesorios"), "rasgos": pide["rasgos"], "ropa": pide["ropa"]}, f, avisos); q = {"base": b, "seed": sem}
            if rec: s.fijos[pid] = {**q, "pide": s._huella(p), "cuerpo": c, "capa": k}; s.nuevos = True
        if cam := p.get("cambios"):
            m = s._cambio(cam, avisos, pid); c, k = V.retoca({"personaje_id": pid, "seed": q["seed"], "rasgos": m["rasgos"], "ropa": m["ropa"], "accesorios": m.get("accesorios")}, c, k, avisos)
        return {"id": pid, **q, "cuerpo": c, "capa": k, "frase": pide.get("_frase"), "recurrente": rec}

    def _huella(s, p): return zlib.crc32(json.dumps({k: v for k, v in p.items() if k in {"rasgos", "ropa", "descripcion", "prompt", "aspecto", "sexo", "seed", "libreria_base"} | CLAVES_2D}, sort_keys=True).encode())

    def _cambio(s, c, avisos, pid):
        """«cambio de ropa: traje negro», «envejece 20 años», {"envejece": 20} o los campos de siempre."""
        if isinstance(c, list): r = {}; [r.update(_junta(r, s._cambio(x, avisos, pid))) for x in c]; return r
        if isinstance(c, str):
            t = re.sub(r"cambi(o|a|ar)\s+de\s+(ropa|peinado|pelo|vestuario)\s*:?", lambda m: " pelo " if m[2] in ("peinado", "pelo") else " ", c.lower()); m = re.search(r"envejec\w*\s*(\d+)?(\s*años)?", t); e = None
            if m: e = int(m[1] or 25); t = t.replace(m[0], " ")
            r = campos({"descripcion": t}, avisos, pid); r["rasgos"].update({"envejece": e} if e else {})
        else: r = campos({k: v for k, v in c.items() if k != "envejece"}, avisos, pid); r["rasgos"].update({"envejece": float(c["envejece"])} if c.get("envejece") else {})
        if not r["rasgos"] and not r["ropa"]: avisos.append(f"{pid}: no entiendo el cambio «{c}»; sigue igual")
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
