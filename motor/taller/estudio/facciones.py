"""Las facciones, dichas con palabras. Sin Blender.

«Nariz ancha», «los ojos un poco menos juntos», «la piel más clara», «cejas gruesas», «sin gafas»: salen en los campos de `rasgos` (ESCENAS.md).

- **A secas es un valor.** «Nariz ancha» deja `nariz_ancha` en 0,5; con «un poco», en 0,25; con «muy», en 0,85.
- **Comparando es un cambio** sobre lo que esa persona tenga: «la nariz más ancha» le suma 0,25, y va con su signo y entre comillas (`"nariz_ancha": "+0.25"`).
  Así una corrección afina en vez de saltar de un extremo al otro, y repetirla sigue avanzando. «Demasiado ancha» y «no tan ancha» son «menos ancha».

Lo que no es de esto (la ropa, el peinado, «ojos verdes») se queda en la frase, para quien la lee entera: reparto.frase()."""
import re

import variacion as V

SECO = {"poco": 0.25, "": 0.5, "bastante": 0.7, "mucho": 0.85}                # cuánto es «ancha», «un poco ancha», «muy ancha»
CAMBIO = {"poco": 0.5, "": 1.0, "bastante": 1.6, "mucho": 2.2}                # y cuántas veces lo de siempre, «más ancha», «un poco más ancha»…
MAS = 0.25


def _de(que, mas, menos=""): return {**{w: (que, 1) for w in mas.split()}, **{w: (que, -1) for w in menos.split()}}


# de cada parte, sus adjetivos en masculino singular: (rasgo, hacia dónde)
PARTE = {
    "ojos": {**_de("ojos_grandes", "grande", "pequeno chico"), **_de("ojos_separados", "separado", "junto"), **_de("ojos_rasgados", "rasgado", "caido"), "almendrado": ("ojos_rasgados", 0.6), "redondo": ("ojos_rasgados", -0.6)},
    "nariz": {**_de("nariz_ancha", "ancho", "fino estrecho delgado"), **_de("nariz_larga", "largo", "corto chato"), **_de("nariz_grande", "grande", "pequeno chico"), **_de("nariz_saliente", "saliente prominente", "plano achatado"), **_de("nariz_respingona", "respingon respingono respingado", "caido"), **_de("nariz_curva", "aguileno ganchudo"), "recto": ("nariz_curva", -0.4), **_de("nariz_volumen", "redondo", "afilado")},
    "boca": _de("boca_ancha", "ancho grande", "pequeno chico estrecho"),
    "labios": _de("labios_gruesos", "grueso carnoso lleno grande", "fino delgado"),
    "mandibula": _de("mandibula_ancha", "ancho marcado cuadrado fuerte", "estrecho fino suave"),
    "menton": {**_de("menton_largo", "largo", "corto"), **_de("menton_ancho", "ancho", "estrecho fino afilado puntiagudo"), **_de("menton_saliente", "saliente prominente marcado", "metido hundido")},
    "papada": _de("papada", "grande marcado gordo", "pequeno"),
    "mejillas": _de("mejillas_llenas", "lleno gordo redondo", "hundido delgado fino"),
    "pomulos": _de("pomulos", "alto marcado saliente prominente", "suave plano"),
    "cara": {**_de("cara_ancha", "ancho", "estrecho delgado fino alargado largo"), **_de("mejillas_llenas", "lleno gordo", "chupado"), **_de("cara_ovalada", "ovalado"), **_de("cara_redonda", "redondo"), **_de("cara_cuadrada", "cuadrado"), **_de("cara_rectangular", "rectangular"), **_de("cara_triangular", "triangular"), **_de("cara_diamante", "diamante")},
    "cejas": {**_de("cejas_gruesas", "grueso poblado ancho", "fino delgado"), **_de("cejas_altas", "alto", "bajo"), **_de("cejas_largas", "largo", "corto"), **_de("cejas_arqueadas", "arqueado", "recto")},
    "parpado": {"caido": ("parpado", "caido"), "marcado": ("parpado", "marcado"), "hundido": ("parpado", "marcado"), "normal": ("parpado", "normal")},
    "frente": _de("frente_alta", "alto ancho grande", "bajo pequeno estrecho"),
    "orejas": {**_de("orejas_grandes", "grande", "pequeno chico"), **_de("orejas_despegadas", "despegado salido", "pegado")},
    "piel": {}, "pelo": {}, "barba": {}, "bigote": {},
}
OTROS = {"ojo": "ojos", "labio": "labios", "quijada": "mandibula", "barbilla": "menton", "mejilla": "mejillas", "cachetes": "mejillas", "mofletes": "mejillas", "carrillos": "mejillas", "pomulo": "pomulos", "rostro": "cara", "ceja": "cejas", "oreja": "orejas", "parpados": "parpado", "tez": "piel", "cabello": "pelo", "melena": "pelo"}
SE_LLAMA = {**{n: n for n in PARTE}, **OTROS}
ELLOS = {"ojos", "ojo", "labios", "labio", "menton", "cachetes", "mofletes", "carrillos", "pomulos", "pomulo", "rostro", "parpado", "parpados", "pelo", "cabello", "bigote"}      # los demás son «ella»
# lo que solo se entiende comparando; a secas, «piel clara» o «pelo corto» los lee la frase: (campo, hacia dónde, cuánto es «más»)
COMPARA = {"piel": {**dict.fromkeys(("claro", "palido", "blanco"), ("tono_piel", 1, 0.10)), **dict.fromkeys(("oscuro", "moreno", "bronceado"), ("tono_piel", -1, 0.12))},
           "pelo": {"claro": ("cabello_color", 1, 0.14), "oscuro": ("cabello_color", -1, 0.30), "largo": ("cabello_largo", 1, 0.06), "corto": ("cabello_largo", -1, 0.06), "canoso": ("canas", 1, 0.25)},
           "barba": {**dict.fromkeys(("largo", "poblado", "espeso", "tupido", "cerrado"), ("barba", 1, 0.2)), **dict.fromkeys(("corto", "recortado"), ("barba", -1, 0.2)), "canoso": ("barba_canas", 1, 0.25), "claro": ("barba_color", 1, 0.14), "oscuro": ("barba_color", -1, 0.30)},
           "bigote": {**dict.fromkeys(("largo", "poblado", "espeso", "tupido", "grueso", "grande", "ancho"), ("bigote", 1, 0.2)), **dict.fromkeys(("corto", "fino", "delgado", "pequeno"), ("bigote", -1, 0.2)), "canoso": ("barba_canas", 1, 0.25), "claro": ("barba_color", 1, 0.14), "oscuro": ("barba_color", -1, 0.30)},
           "ojos": {"claro": ("ojos", 1, 0.20), "oscuro": ("ojos", -1, 0.30)}, "labios": {"claro": ("labios", 1, 0.14), "oscuro": ("labios", -1, 0.18)}}
CUERPO = {**dict.fromkeys(("alto",), ("altura", 1, 0.03)), **dict.fromkeys(("bajo", "bajito"), ("altura", -1, 0.03)), **dict.fromkeys(("delgado", "flaco"), ("cuerpo_complexion", -1, 0.12)), **dict.fromkeys(("gordo", "relleno", "corpulento", "robusto"), ("cuerpo_complexion", 1, 0.12)), **dict.fromkeys(("fuerte", "musculoso"), ("musculo", 1, 0.15)), "joven": ("edad", -1, 5), **dict.fromkeys(("mayor", "viejo"), ("edad", 1, 5))}
SOLO = {"papada": "papada", "mandibula": "mandibula_ancha", "mejillas": "mejillas_llenas", "labios": "labios_gruesos", "pomulos": "pomulos", "menton": "menton_saliente", "frente": "frente_alta", "boca": "boca_ancha", "cejas": "cejas_gruesas", "nariz": "nariz_grande", "barba": "barba", "bigote": "bigote"}      # «más mandíbula»
LABIOS = {"rojo": "#a8242c", "rosado": "#b8606a", "rosa": "#c0707c", "vino": "#7a2434", "granate": "#7a2434", "marron": "#8a4a3c"}
CUANTO = {"poco": "poco", "poquito": "poco", "pelin": "poco", "algo": "poco", "bastante": "bastante", "mucho": "mucho", "mucha": "mucho", "muy": "mucho"}
RELLENO = {"es", "son", "sea", "sean", "esta", "estan", "queda", "quedan", "tiene", "tienen", "que", "ser", "debe", "deberia", "deberian", "de", "en", "forma"}
ARTICULO = {"el", "la", "los", "las", "su", "sus"}
QUITA = {"gafas": ("gafas", False), "lentes": ("gafas", False), "anteojos": ("gafas", False), "bigote": ("bigote", False), "barba": ("barba", 0.0), "perilla": ("barba", 0.0), "candado": ("barba", 0.0), "reloj": ("reloj", False), "canas": ("canas", 0.0), "papada": ("papada", 0.0)}
SOMBRA = r"\b(?:una? )?(?:barba|perilla) (?:de (?:un|dos|tres|pocos|unos|\d+) d[ií]as?|incipiente)|\b(?:una )?sombra de barba|\bsin afeitar|\bmal afeitad[oa]"
AFEITADO = r"\b(?:(?:muy )?bien |reci[eé]n )?(?:afeitad[oa]|rasurad[oa])\b|\blampiñ[oa]\b"      # sin ella: a un hombre del que no se dice nada se la pone la semilla


def _raiz(w, tabla):
    """La palabra de esa tabla que es, venga en femenino o en plural; o None."""
    r = [w] + ([w[:-1]] if w.endswith("s") else []); r += [x[:-1] + "o" for x in r if x.endswith("a")]
    return next((x for x in r if x in tabla), None)


def _casa(nombre, w):
    """¿Concuerdan? «Cara ancha, delgado» son dos cosas: lo segundo es de la persona."""
    if w.endswith("s") != (nombre.endswith("s")): return False
    f = w.rstrip("s")[-1:]; return f not in "oa" or f == ("o" if nombre in ELLOS or nombre.rstrip("s") in ELLOS else "a")


class _Lee:
    def __init__(s, t): s.t, s.R, s.fuera = t, {}, []; s.w = [(V.limpio(m[0]) or m[0], m.start(), m.end()) for m in re.finditer(r"[a-záéíóúüñ]+|[^\sa-záéíóúüñ]", t)]

    def p(s, j): return s.w[j][0] if 0 <= j < len(s.w) else ""

    def borra(s, a, b): s.fuera.append((s.w[a][1], s.w[b][2]))

    def grado(s, j):
        """Los «un poco más», «muy», «demasiado», «no tan»… que haya desde la palabra j: (cuánto, 1 más · -1 menos · 0 a secas, por dónde sigue)."""
        q, g = "", 0
        while True:
            x = s.p(j)
            if x == "un" and s.p(j + 1) in CUANTO: j += 1; continue
            if x in CUANTO: q = CUANTO[x]
            elif x in ("mas", "menos"): g = 1 if x == "mas" else -1
            elif _raiz(x, {"demasiado"}) or x == "tan": g = -1
            elif x == "no" and s.p(j + 1) in ("tan", "sea", "sean") or x in RELLENO: pass
            else: return q, g, j
            j += 1

    def apunta(s, que, hacia, q, g, mas=MAS):
        """Un rasgo: con «más» o «menos», cuánto cambia; a secas, cuánto es."""
        if que == "parpado": s.R[que] = hacia
        elif g: s.R[que] = f"{hacia * g * mas * CAMBIO[q]:+.3g}"
        elif que in V.RG.FORMAS: s.R["cara"] = que[5:]
        else: s.R[que] = round(hacia * SECO[q], 3)

    def adjetivo(s, n, nombre, j, de=("", 0)):
        """El adjetivo de esa parte que haya desde j, apuntado: su sitio, o None. `nombre`: cómo se la ha llamado. `de`: el grado del anterior, que vale también
        para el que va suelto detrás («más grandes y separados»)."""
        q, g, k = s.grado(j); x = s.p(k); q, g = (q, g) if g or q else de; s.ultimo = (q, g)
        if not x or not _casa(nombre, x): return None
        if n == "labios" and (c := _raiz(x, LABIOS)): s.R["labios"] = LABIOS[c]; return k
        if g and (c := _raiz(x, COMPARA.get(n, {}))): s.apunta(*COMPARA[n][c][:2], q, g, COMPARA[n][c][2]); return k
        if c := _raiz(x, PARTE[n]): s.apunta(*PARTE[n][c], q, g); return k
        return None

    def parte(s, i):
        """Lo que se dice de la parte de la cara que se nombra en i. Devuelve por dónde se sigue."""
        nombre = s.p(i); n = SE_LLAMA[nombre]; j, ultimo, de = i + 1, None, ("", 0)
        if s.p(j) == "y" and (m := j + 1 + (s.p(j + 1) in ARTICULO)) and s.p(m) in SE_LLAMA and s.p(s.grado(m + 1)[2]).endswith("s") and not s.p(m).endswith("s") and not nombre.endswith("s"):
            if [s.adjetivo(SE_LLAMA[x], x + "s", m + 1) for x in (nombre, s.p(m))].count(None) < 2: s.borra(i, s.grado(m + 1)[2]); return s.grado(m + 1)[2] + 1      # «la nariz y la boca más pequeñas»
        if s.p(j) == "," and s.grado(j + 1)[1]: j += 1           # «los ojos, más claros»
        if n == "ojos" and V.busca(s.p(j), V.OJOS): j += 1       # «ojos verdes grandes»: el color lo lee la frase
        if (c := _raiz(s.p(i - 1), PARTE[n])) and _casa(nombre, s.p(i - 1)) and s.p(i - 2) not in SE_LLAMA: s.apunta(*PARTE[n][c], "", 0); s.borra(i - 1, i - 1); ultimo = i      # «grandes ojos»
        while (k := s.adjetivo(n, nombre, j, de)) is not None:
            s.borra(j, k); ultimo, j, de = k, k + 1, s.ultimo
            if s.p(j) in ("y", "e", ",") and s.sigue(n, nombre, j): s.borra(j, j); j += 1
        if ultimo is None and n in SOLO:                         # «más mandíbula», «un poco menos de labios»
            b = i
            while s.p(b - 1) in CUANTO or s.p(b - 1) in ("mas", "menos", "un", "de"): b -= 1
            q, g, k = s.grado(b)
            if g and k == i: s.apunta(SOLO[n], 1, q, g); s.borra(b, i); return i + 1
            if n == "papada": s.apunta(n, 1, "", 0); s.borra(i, i); return i + 1      # «con papada»
        if ultimo is not None and n not in ("ojos", "pelo", "piel"): s.borra(i, i)      # a los otros les puede seguir el color: «ojos grandes y verdes»
        return max(j, i + 1)

    def sigue(s, n, nombre, j):
        """Tras una «y» o una coma, ¿se sigue hablando de lo mismo? «Ojos grandes y separados», «ojos grandes y verdes»; no en «cara redonda, delgada»."""
        _, g, k = s.grado(j + 1); x = s.p(k)
        if not x or not _casa(nombre, x) or s.p(j) == "," and not g and (V.busca(x, V.COMPLEXION, V.FLACO) or _raiz(x, CUERPO)): return False
        color = {"ojos": (V.OJOS, {"claro", "oscuro"}), "pelo": (V.PELO, V.PEINADO, {"claro", "oscuro", "corto", "largo"})}.get(n, ()); return bool(_raiz(x, PARTE[n]) or g and _raiz(x, COMPARA.get(n, {})) or n == "labios" and _raiz(x, LABIOS) or any(_raiz(x, c) for c in color))

    def cuerpo(s, i):
        """«Más alto», «un poco más joven»; y «más finos los labios», con la parte detrás."""
        q, g, k = s.grado(i); x = s.p(k)
        if not g or k == i: return i + 1
        if s.p(k + 1) in ARTICULO and (nombre := s.p(k + 2)) in SE_LLAMA and s.adjetivo(SE_LLAMA[nombre], nombre, i) == k: s.borra(i, k + 2); return k + 3
        if c := _raiz(x, CUERPO): que, hacia, mas = CUERPO[c]; s.apunta(que, hacia, q, g, mas); s.borra(i, k); return k + 1
        return i + 1


def saca(texto) -> tuple[str, dict, dict]:
    """(la frase sin lo que se ha entendido, lo que toca en `rasgos`, lo que toca en `cabello`)."""
    H, sin = {}, {}
    def quita(m):
        if m["que"] in QUITA: sin.update([QUITA[m["que"]]])
        else: H["gorra"] = None
        return " "
    t = re.sub(SOMBRA, lambda m: sin.update(barba=0.6) or " ", texto); t = re.sub(AFEITADO, lambda m: sin.update(barba=0.0) or " ", t)
    t = re.sub(r"\b(?:sin|ni|(?:que )?no (?:lleva|tiene|lleve|tenga)|qu[ií]t\w*)\s+(?:(?:la|las|el|los|su|sus) )?(?P<que>gafas|lentes|anteojos|bigote|barba|perilla|candado|reloj|canas|papada|gorra)\b", quita, t)
    L = _Lee(t); i = 0
    while i < len(L.w): i = L.parte(i) if L.p(i) in SE_LLAMA else L.cuerpo(i)
    for a, b in sorted(L.fuera, reverse=True): t = t[:a] + " " * (b - a) + t[b:]
    return t, {**sin, **L.R}, H
