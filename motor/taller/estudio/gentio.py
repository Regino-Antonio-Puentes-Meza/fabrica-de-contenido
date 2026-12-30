"""La multitud: mucha gente a la vez, donde solo unos pocos son personajes («una playa llena de gente», «entre la multitud», «cientos de soldados»). Sin Blender: qué dice de ella una frase, y dónde se pone cada uno. La monta
`escena.multitud` con copias ligeras (`extras.py`) de ocho cuerpos: se mecen sobre los pies, pero no andan. Por eso, si la que anda o corre es la multitud, salen ocho personas de verdad.

Se ponen donde las cámaras los van a ver, detrás de los protagonistas y nunca delante, ni por donde alguien pasa; en lo seco (quien va de baño, también con el agua por la rodilla) y sin meterse en lo que haya."""
import re
import unicodedata

import numpy as np

from trabajos import NUMERO

CUANTOS = {"gente": 30, "publico": 30, "multitud": 40, "gentio": 40, "aglomeracion": 50, "muchedumbre": 60, "much": 30, "muchisim": 60, "monton": 40, "decena": 30, "docena": 30, "ciento": 120, "centenar": 100, "mil": 200}      # si no se dice cuántos; y la mitad más si es «una gran multitud» o está abarrotado
NADIE = {"gente", "persona", "personas", "publico"}            # no dicen cómo son
SUELTOS, ANDAN = 4, 8                                          # los que salen uno a uno: con la multitud detrás, y si es ella la que anda
_G = r"(?:(?:gran|enorme|inmensa|inmenso|densa|denso) )?"; _M = r"(?P<m>multitud|muchedumbre|gentio|aglomeracion|publico{0})(?: de (?!pie|noche|dia|fondo|espaldas|frente)(?P<q>\w+))?"
_VARIOS = r"(?P<m>much[oa]s?|muchisim[oa]s?|(?:un )?monton de|(?:unas |varias )?(?:decenas|docenas) de|(?:unos |varios )?(?:cientos|centenares) de|(?:unos |varios )?miles de)"
_ALREDEDOR = r"(?: (?:alrededor|detras|de fondo|al fondo|mirando|mirandol[aeo]s?|esperando|por todas partes|por todos lados))*"
DICEN = {k: re.compile(rf"(?<!\w){p}(?!\w)") for k, p in {
    "lleno": r"(?:(?:que )?esta )?(?:muy )?(?:(?P<m>llen|replet|abarrotad|atestad|atiborrad)[oa]s?(?: a reventar)?|a reventar) de (?:much[oa]s? )?(?P<q>\w+)" + _ALREDEDOR,
    "lleno_": r"(?:(?:que )?esta )?(?:muy )?(?P<m>abarrotad|atestad|concurrid)[oa]s?(?! de)",
    "entre": rf"(?P<que>entre|en medio de|rodead[oa]s? (?:de|por)|delante de|ante|frente a|enfrente de) (?:la |el |una |un |tanta |mucha )?{_G}{_M.format('|gente')}",
    "con": rf"(?:con|(?:donde |y |que )?hay) (?:(?:una |un )?{_G}{_M.format('')}|{_VARIOS.replace('<m>', '<m2>')} (?P<q2>\w+)){_ALREDEDOR}",
    "sujeto": rf"(?:(?<=^)|(?<=[.,;:] )|(?<= mientras )|(?<= donde )|(?<= y ))(?:(?:una |la |el |un |mucha )?{_G}{_M.format('|gente')}|(?:{_VARIOS.replace('<m>', '<m2>')}|(?P<n>\d+|{'|'.join(k for k, v in NUMERO.items() if v > 12)})) (?P<q2>\w+))"}.items()}


def _llano(t): return "".join(unicodedata.normalize("NFD", c)[:1] for c in t).lower()      # letra por letra: lo que se encuentra en uno está en el mismo sitio en el otro


def dicho(texto, persona, verbo):
    """Si la frase habla de mucha gente: (la frase sin ella, o con unos pocos en su lugar; los campos de `multitud` o None; lo que conviene saber). `persona(palabra)`: si es alguien. `verbo(trozo)`: con qué verbo empieza, y si es de los de ir de un sitio a otro: (hay, anda)."""
    t = re.sub(r"\s+", " ", str(texto).strip()); n = _llano(t)
    for clase, p in DICEN.items():
        for m in p.finditer(n):
            d = m.groupdict(); k = "q2" if d.get("q2") else "q"; q = d.get(k); como = d.get("m") or d.get("m2") or ""
            if q and not persona(q): continue                  # «llena de flores», «una multitud de luces»
            cuantos = NUMERO.get(d["n"]) or int(d["n"]) if d.get("n") else next((v for x, v in sorted(CUANTOS.items(), key=lambda x: -len(x[0])) if x in como), 40) * (1.5 if re.search(r"\b(?:gran|enorme|inmens|dens|abarrotad|atestad|a reventar)", m[0]) else 1)
            if d.get("n") and cuantos <= 12: continue
            M = {"activa": True, "cantidad": int(min(cuantos, 200)), **({"descripcion": t[m.start(k):m.end(k)]} if q and q not in NADIE else {}), **({"miran": "a ellos"} if como == "publico" or d.get("que") in ("ante", "frente a", "delante de", "enfrente de") or "mirando" in m[0] else {})}
            if clase == "sujeto":
                hay, anda = verbo(n[m.end():].strip()); van = ANDAN if anda else SUELTOS; r = f"{t[:m.start()]}{next(x for x, v in NUMERO.items() if v == van)} {M.get('descripcion', 'personas')}{t[m.end():]}"
                if anda: return r, None, f"una multitud no anda toda a la vez; sale con {van} personas, una a una"
                return r, {**M, "cantidad": max(10, M["cantidad"] - van)}, ""
            r = re.sub(r"\s+([.,;])", r"\1", re.sub(r"\s+", " ", f"{t[:m.start()]} {t[m.end():]}")).strip(" ,;"); return r, M, ""
    return t, None, ""


def sitios(n, az, vistas, libre, zona=None, pasan=(), cerca=0.72):
    """Dónde va cada uno: [(x, y)…], como mucho `n`. `vistas`: de cada plano, en varios momentos, (dónde está la cámara, hacia dónde mira, cuánto abre a cada lado por metro, a qué distancia queda el último de los protagonistas).
    `libre(x, y)`: si ahí se puede estar. `zona`, [x0, x1, y0, y1], si se dice; si no, lo que se ve detrás de ellos. `pasan`: por dónde anda alguien, [((x, y), (x, y))…]."""
    r = []; V = [(np.array(c, float), np.array(d, float) / max(1e-6, np.hypot(*d)), float(a), float(s)) for c, d, a, s in vistas]
    for _ in range(40):
        if len(r) >= n: break
        if zona: p = np.stack([az.uniform(zona[0], zona[1], 400), az.uniform(zona[2], zona[3], 400)], 1)
        elif not V: p = np.stack([az.uniform(-7, 7, 400), az.uniform(1.6, 9.0, 400)], 1)
        else:                                                  # de lo que ve cada cámara, por igual en todo el suelo: cuanto más lejos, más ancho
            k = az.integers(0, len(V), 400); s = np.array([v[3] for v in V])[k]; a, b = s + 1.0, s + 15.0; u = np.sqrt(az.uniform(a * a, b * b)); C, D, A = (np.array([v[i] for v in V])[k] for i in range(3)); w = az.uniform(-1, 1, 400) * (A * u + 0.35); p = C + D * u[:, None] + np.stack([-D[:, 1], D[:, 0]], 1) * w[:, None]
        va = np.ones(len(p), bool)
        for c, d, a, s in V: q = p - c; u, w = q @ d, np.abs(q @ np.array([-d[1], d[0]])); va &= ~((u > -0.4) & (u < s + 0.6) & (w < a * np.maximum(u, 0) + 0.5))      # delante de ellos, en ningún plano
        for i, j in pasan: i, j = np.array(i, float), np.array(j, float); e = j - i; t = np.clip((p - i) @ e / max(1e-9, e @ e), 0, 1); va &= np.hypot(*(p - i - t[:, None] * e).T) > 0.95
        for x, y in p[va]:
            if len(r) >= n: break
            if all((x - a) ** 2 + (y - b) ** 2 > cerca ** 2 for a, b in r) and libre(float(x), float(y)): r.append((float(x), float(y)))
    return r
