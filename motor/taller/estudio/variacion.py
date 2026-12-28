"""De lo que pide el orquestador («robusto», «corto_oscuro», «overol_industrial», seed 48213) a una ficha del taller. Sin Blender:
la misma petición da siempre la misma ficha, y por eso la misma cara, el mismo cuerpo y el mismo peinado en cualquier escena."""
import copy
import hashlib
import json
import random
import re
from pathlib import Path

# rasgos de MakeHuman con dos sentidos (base-decr / base-incr), en un lado o en los dos
PARES = [("chin", "chin-width"), ("chin", "chin-height"), ("chin", "chin-prominent"), ("nose", "nose-scale-horiz"), ("nose", "nose-scale-vert"), ("nose", "nose-width1"), ("nose", "nose-volume"), ("nose", "nose-hump"), ("nose", "nose-flaring"),
         ("mouth", "mouth-scale-horiz"), ("mouth", "mouth-upperlip-volume"), ("mouth", "mouth-lowerlip-volume"), ("forehead", "forehead-scale-vert"), ("forehead", "forehead-temple"), ("head", "head-scale-horiz"), ("head", "head-scale-vert"), ("neck", "neck-scale-horiz")]
PARES_LR = [("cheek", "cheek-bones"), ("cheek", "cheek-volume"), ("eyes", "eye-scale"), ("eyes", "eye-height1"), ("ears", "ear-scale"), ("ears", "ear-wing")]
FORMAS = ["head/head-oval", "head/head-round", "head/head-square", "head/head-rectangular", "head/head-triangular", "head/head-diamond"]
COMPLEXION = {"delgado": (0.28, 0.40), "delgada": (0.28, 0.40), "normal": (0.47, 0.50), "medio": (0.47, 0.50), "atletico": (0.45, 0.80), "atletica": (0.45, 0.72), "robusto": (0.72, 0.72), "robusta": (0.72, 0.62), "corpulento": (0.88, 0.60), "corpulenta": (0.88, 0.55)}      # peso, músculo
PIEL = {"muy_claro": "#f6d7c3", "claro": "#f0c4a8", "medio_claro": "#dba67e", "medio": "#c08a62", "moreno": "#a26a48", "oscuro": "#7d4d32", "muy_oscuro": "#5c3524"}
PELO = {"negro": "#17110f", "oscuro": "#241812", "castano": "#4a2a1a", "castano_claro": "#7a4c2a", "pelirrojo": "#8a3d1e", "rubio": "#c79a4a", "gris": "#9c9893", "canoso": "#c9c5bf", "blanco": "#eceae6"}
COLOR = {"naranja": "#e06a1b", "rojo": "#b3121d", "azul": "#2f6fb5", "azul_marino": "#27345a", "amarillo": "#e0b02a", "verde": "#3f7a45", "gris": "#7c8086", "negro": "#26262a", "blanco": "#e9e6df", "marron": "#6b4a34", "rosa": "#dca0b0", "morado": "#6d4a86", "caqui": "#a08a5c", "beige": "#cdb893", "burdeos": "#6a1c2a"}
PEINADO = {"corto": ("short04", "corto"), "rapado": ("short01", "rapado"), "melena": ("toigo_blunt_bob_with_bangs", "melena"), "largo": ("long01", "largo"), "rizado_largo": ("long01", "rizado_largo"), "largo_rizado": ("long01", "rizado_largo"), "afro": ("afro01", "afro"), "rizado": ("afro01", "afro"), "coleta": ("ponytail01", "coleta")}
# prenda: (pieza de hombre, pieza de mujer, dónde va el color, color de la otra parte, calzado)
PRENDA = {"overol_industrial": ("male_worksuit01", "male_worksuit01", "mono", None, "toigo_ankle_boots_male"), "camiseta": ("male_casualsuit04", "female_casualsuit01", "arriba", None, "shoes05"), "camiseta_larga": ("male_casualsuit02", "male_casualsuit02", "arriba", "#27345a", "shoes05"),
          "camisa": ("male_casualsuit03", "male_casualsuit03", "arriba", None, "shoes03"), "chaqueta": ("male_casualsuit05", "male_casualsuit05", "arriba", None, "toigo_ankle_boots_male"), "traje": ("male_elegantsuit01", "female_elegantsuit01", None, None, "shoes01"), "vestido": (None, None, "vestido", None, "toigo_ballet_flats")}
SINONIMO = {"overol": "overol_industrial", "mono": "overol_industrial", "uniforme_obra": "overol_industrial", "vestido_cruzado": "vestido", "jeans": "camiseta", "casual": "camiseta", "henley": "camiseta_larga", "abrigo": "chaqueta"}


def limpio(t):
    return re.sub(r"[^a-z0-9]+", "_", str(t).lower().translate(str.maketrans("áéíóúüñ", "aeiouun"))).strip("_")


def hexa(c, por_defecto, avisos, que):
    if not c: return por_defecto
    if re.fullmatch(r"#[0-9a-fA-F]{6}", str(c)): return c
    n = limpio(c)
    if n in COLOR: return COLOR[n]
    avisos.append(f"{que}: no conozco el color «{c}»; queda el de serie"); return por_defecto


def rasgos(r, base, amp):
    """Los de la base, movidos al azar hasta `amp` (0, la cara de la base; 1, otra persona)."""
    q = dict(base)
    for (c, n), lr in [(p, False) for p in PARES] + [(p, True) for p in PARES_LR]:
        v = r.uniform(-1, 1) * amp
        for l in (("l-", "r-") if lr else ("",)):
            a, b = f"{c}/{l}{n}-decr", f"{c}/{l}{n}-incr"; x = q.pop(b, 0) - q.pop(a, 0) + v
            if abs(x) > 0.02: q[b if x > 0 else a] = round(min(1.0, abs(x)), 3)
    f = r.choice(FORMAS); fuerza = r.uniform(0.35, 0.8) * amp
    for k in FORMAS:
        if k in q: q[k] = round(q[k] * (1 - amp), 3)
    q[f] = round(min(1, q.get(f, 0) + fuerza), 3); return q


def ficha(pide: dict, base: dict, avisos: list) -> dict:
    """La ficha del personaje que pide el JSON, a partir de la ficha `base` de la librería."""
    F = copy.deepcopy(base); r = random.Random(f"persona-{pide.get('seed', 0)}"); R, C, P = pide.get("rasgos") or {}, F["cuerpo"], F.setdefault("pinta", {}); E = F.setdefault("estudio", {}); amp = min(1.0, max(0.0, float(R.get("rostro_variacion", 0)))); hombre = C.get("gender", 1) > 0.5; quien = pide.get("personaje_id", "personaje")
    if amp: F["rasgos"] = rasgos(r, F.get("rasgos", {}), amp); C["height"] = round(min(0.75, max(0.25, C.get("height", 0.5) + r.uniform(-0.14, 0.14) * amp)), 3); C["proportions"] = round(r.uniform(0.55, 0.85), 2)
    k = limpio(R.get("cuerpo_complexion", ""))
    if k in COMPLEXION: C["weight"], C["muscle"] = (round(v + r.uniform(-0.04, 0.04), 3) for v in COMPLEXION[k])
    elif k: avisos.append(f"{quien}: no conozco la complexión «{k}»")
    if "edad_factor" in R: e = min(1, max(0, float(R["edad_factor"]))); C["age"] = round(0.46 + 0.46 * e, 3)
    k = limpio(R.get("tono_piel", ""))
    if k in PIEL: P["piel"] = PIEL[k]
    elif k: avisos.append(f"{quien}: no conozco el tono de piel «{k}»")
    k = limpio(R.get("cabello_estilo", ""))
    if k:
        n = next((n for n in sorted(PEINADO, key=len, reverse=True) if k.startswith(n)), None); c = next((c for c in sorted(PELO, key=len, reverse=True) if k.endswith(c)), None)
        if n: F["pelo"], E["peinado"] = PEINADO[n]
        else: avisos.append(f"{quien}: no hay peinado para «{k}»; queda el de la base")
        if c: P["pelo"] = PELO[c]
    pr = pide.get("ropa") or {}; k = limpio(pr.get("prenda", "")); k = SINONIMO.get(k, k)
    if k in PRENDA:
        el, ella, donde, otra, zapato = PRENDA[k]; pz = el if hombre else ella; F["ropa"] = [pz] if pz else []; F["calzado"] = zapato; E.pop("vestido", None); E.pop("mono", None); col = {"contraste": 0.35, "contrasteAbajo": 0.5}
        c = hexa(pr.get("color"), None, avisos, quien)
        if donde == "vestido": E["vestido"] = {"color": c or "#b3121d"}
        elif donde == "mono": E["mono"] = c or "#2f6fb5"; col["calzado"] = "#5a4030"      # peto y camiseta son una sola pieza: el peto se tiñe aparte
        elif donde: col[donde] = c; col["abajo" if donde == "arriba" else "arriba"] = otra
        F["colores"] = col
    elif k: avisos.append(f"{quien}: la prenda «{k}» no está; queda la ropa de la base")
    if any(limpio(a).startswith("reloj") for a in pide.get("accesorios") or []): E["reloj"] = "L"      # los demás accesorios son objetos de la librería: los pone la escena
    return F


ARQUETIPOS = 8


def arquetipo(n: int) -> dict:
    """Uno de los cuerpos de los extras: sexo, complexión, edad, pelo, ropa y colores, todo de su número."""
    r = random.Random(f"extra-{n}"); ella = n % 2 == 1; pelos = ["melena", "largo", "rizado_largo", "coleta", "afro"] if ella else ["corto", "rapado", "corto", "afro"]; ropas = ["camiseta", "vestido", "camiseta", "vestido"] if ella else ["camiseta_larga", "camisa", "camiseta", "chaqueta"]; tono = list(PIEL)[1:]
    return {"personaje_id": f"extra_{n}", "seed": 9000 + n, "libreria_base": "ref_mujer" if ella else "ref_hombre", "rasgos": {"rostro_variacion": 0.9, "cabello_estilo": f"{pelos[(n // 2) % len(pelos)]}_{r.choice(list(PELO)[:7])}", "cuerpo_complexion": ["normal", "delgado", "robusto", "atletico", "corpulento"][(n * 3) % 5], "edad_factor": round(r.uniform(0.1, 0.8), 2), "tono_piel": tono[(n * 2 + 1) % len(tono)]}, "ropa": {"prenda": ropas[(n // 2) % 4], "color": r.choice(["azul", "verde", "amarillo", "rosa", "morado", "burdeos", "beige", "blanco", "rojo", "gris"])}}


def extra(semilla: int, posturas: int) -> dict:
    """Quién es el extra de esa semilla: siempre el mismo cuerpo, la misma postura, la misma altura y los mismos colores."""
    r = random.Random(f"multitud-{semilla}"); return {"cuerpo": r.randrange(ARQUETIPOS), "postura": r.randrange(posturas), "altura": r.uniform(0.90, 1.08), "giro": r.uniform(-1, 1), "tono": r.random(), "estado": r.uniform(0.6, 1.3)}


# el código que fabrica a un personaje: si cambia, el que estaba guardado ya no vale
CODIGO = ("../persona.py", "hazlo.py", "acciones.py", "agarre.py", "cara.py", "comun.py", "esqueleto.py", "estados.py", "extras.py", "materiales.py", "pelo.py", "prendas.py", "resto.py")
VERSION = hashlib.sha1(b"".join((Path(__file__).resolve().parent / f).read_bytes().replace(b"\r\n", b"\n") for f in CODIGO)).hexdigest()[:10]


def huella(f: dict) -> str:
    """El nombre de un personaje fabricado: el de su ficha y el del código que lo hizo."""
    return hashlib.sha1((VERSION + json.dumps(f, sort_keys=True)).encode()).hexdigest()[:10]
