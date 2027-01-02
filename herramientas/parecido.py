"""¿Se parece un personaje nuestro a uno que ya existe? Se mide, no se opina (docs/PLAN-PERSONAJES.md § 4).

    python herramientas/parecido.py tabla                          los conocidos, y cuántos de sus rasgos tienen fuente
    python herramientas/parecido.py mira <personajes.json>         cada uno de los nuestros contra todos: en qué coincide con el más cercano, y si pasa
                                                                   (con --json, para otra herramienta)
    python herramientas/parecido.py siluetas <a.png> <b.png> …     cuánto se parecen las siluetas (100, iguales), todas contra todas
    python herramientas/parecido.py color '#d62f5d' '#c2337f'      la distancia entre dos colores (0, el mismo; hasta 15, a la vista son el mismo)

Los conocidos están en `conocidos.json`: diez rasgos cada uno, con su fuente. No es un informe legal de marcas: dice si a un niño que mira la
miniatura se le puede ir la cabeza a otro personaje. Tres reglas:

  - coincidimos en CUATRO rasgos de diez como mucho con cada conocido;
  - nunca en especie, color y emblema a la vez, aunque el resto sea distinto: eso es lo que se recuerda de un personaje;
  - en negro y a la misma altura, dos siluetas no se solapan más del 80 %.

Que ninguno lleve ropa, o que ninguno tenga pelo, no es parecerse: lo que falta no cuenta. Lo que no sabemos de un conocido, tampoco (y se dice).

Un personaje nuestro es un objeto con los mismos campos que los de la tabla: { "nombre", "especie", "color", "color2", "emblema": [...], "prenda",
"pelo", "ojos", "borde", "acabado", "cabeza": [forma, cabezas de alto] }. En los ojos, `iris #2fae93` es un iris de ese color.
"""
from __future__ import annotations

import functools
import json
import math
import re
import subprocess
import sys
from pathlib import Path

CONOCIDOS = Path(__file__).resolve().parent / "conocidos.json"
RASGOS = ("especie", "color", "color2", "emblema", "prenda", "pelo", "ojos", "borde", "acabado", "cabeza")
DICE = {"especie": "lo que es", "color": "el color principal", "color2": "el segundo color", "emblema": "lo que lo identifica", "prenda": "la ropa", "pelo": "el pelo o las orejas",
        "ojos": "los ojos", "borde": "la línea del borde", "acabado": "de qué está hecho", "cabeza": "la forma de la cabeza"}
TOPE, SOLAPE = 4, 80                                         # rasgos iguales con un conocido; y lo que se solapan dos siluetas, en %
MISMO_COLOR, MISMO_IRIS = 15.0, 20.0                         # CIEDE2000: hasta ahí, a la vista es el mismo color (en un iris, tan pequeño, cuesta más distinguirlo)
NADA = {"nada", "ninguna", "ninguno", ""}
DE_TELA = {"fieltro", "lana", "trapo"}                      # a la vista, lo mismo: un muñeco cosido


# ---- colores
@functools.lru_cache(4096)
def _lab(hexa: str) -> tuple[float, float, float]:
    m = re.fullmatch(r"#?([0-9a-fA-F]{6})", hexa.strip())
    if not m: raise ValueError(f"«{hexa}» no es un color: se escribe como #d62f5d")
    c = [int(m[1][i:i + 2], 16) / 255 for i in (0, 2, 4)]; r, g, b = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    f = lambda t: t ** (1 / 3) if t > (6 / 29) ** 3 else t / (3 * (6 / 29) ** 2) + 4 / 29
    x, y, z = f((0.4124564 * r + 0.3575761 * g + 0.1804375 * b) / 0.95047), f(0.2126729 * r + 0.7151522 * g + 0.0721750 * b), f((0.0193339 * r + 0.1191920 * g + 0.9503041 * b) / 1.08883)
    return 116 * y - 16, 500 * (x - y), 200 * (y - z)


@functools.lru_cache(65536)                                   # buscarle a uno otra versión compara los mismos colores miles de veces
def distancia(a: str, b: str) -> float:
    """CIEDE2000: cuánto se distinguen dos colores a la vista (la fórmula de Sharma, Wu y Dalal, 2005)."""
    (l1, a1, b1), (l2, a2, b2) = _lab(a), _lab(b); rad, gra = math.radians, math.degrees
    cm = (math.hypot(a1, b1) + math.hypot(a2, b2)) / 2; g = 0.5 * (1 - math.sqrt(cm ** 7 / (cm ** 7 + 25 ** 7))); a1, a2 = a1 * (1 + g), a2 * (1 + g)
    c1, c2 = math.hypot(a1, b1), math.hypot(a2, b2); h1, h2 = [gra(math.atan2(y, x)) % 360 if (x or y) else 0.0 for x, y in ((a1, b1), (a2, b2))]
    dl, dc = l2 - l1, c2 - c1; dh = 0.0 if not c1 * c2 else (h2 - h1 + 180) % 360 - 180; dH = 2 * math.sqrt(c1 * c2) * math.sin(rad(dh / 2))
    lm, cm = (l1 + l2) / 2, (c1 + c2) / 2; hm = h1 + h2 if not c1 * c2 else ((h1 + h2) / 2 if abs(h1 - h2) <= 180 else (h1 + h2 + (360 if h1 + h2 < 360 else -360)) / 2)
    t = 1 - 0.17 * math.cos(rad(hm - 30)) + 0.24 * math.cos(rad(2 * hm)) + 0.32 * math.cos(rad(3 * hm + 6)) - 0.20 * math.cos(rad(4 * hm - 63))
    sl, sc, sh = 1 + 0.015 * (lm - 50) ** 2 / math.sqrt(20 + (lm - 50) ** 2), 1 + 0.045 * cm, 1 + 0.015 * cm * t
    rt = -2 * math.sqrt(cm ** 7 / (cm ** 7 + 25 ** 7)) * math.sin(rad(60 * math.exp(-(((hm - 275) / 25) ** 2))))
    return math.sqrt((dl / sl) ** 2 + (dc / sc) ** 2 + (dH / sh) ** 2 + rt * (dc / sc) * (dH / sh))


# ---- rasgos
def conocidos() -> list[dict]: return json.loads(CONOCIDOS.read_text(encoding="utf-8"))["personajes"]


def valida(p: dict) -> None:
    """Un personaje a medio describir pasaría la prueba sin merecerlo: lo que falta no coincide con nadie."""
    faltan = [r for r in RASGOS if p.get(r) in (None, "")]
    if faltan: raise ValueError(f"a «{p.get('nombre', '?')}» le falta {', '.join(faltan)}")
    for r in ("color", "color2"): _lab(p[r])


def igual(rasgo: str, a, b) -> bool | None:
    """Si dos valores de un rasgo son el mismo a la vista. None: de uno de los dos no lo sabemos."""
    if a is None or b is None: return None
    if rasgo in ("color", "color2"): return distancia(a, b) <= MISMO_COLOR
    if rasgo == "emblema": return bool(set(a) & set(b))
    if rasgo == "cabeza": return a[0] == b[0] and abs(a[1] - b[1]) <= 0.5
    if rasgo == "ojos":
        (ta, *ca), (tb, *cb) = a.split(), b.split()
        if ta != tb: return False
        return True if ta != "iris" else None if not (ca and cb) else distancia(ca[0], cb[0]) <= MISMO_IRIS
    if rasgo == "acabado" and a in DE_TELA: return b in DE_TELA
    return None if a in NADA and b in NADA else a == b        # que los dos vayan sin ropa no es parecerse


def compara(p: dict, q: dict) -> dict:
    """En qué coincide uno nuestro con un conocido, y si se le parece demasiado."""
    r = {k: igual(k, p[k], q.get(k)) for k in RASGOS}
    if not r["color2"]:                                      # los mismos colores en otro orden también se parecen: la camisa de uno, del color del chaleco del otro
        cruz = [igual("color", p["color2"], q.get("color")), igual("color", p["color"], q.get("color2"))]; r["color2"] = any(cruz) or r["color2"]; r["color"] = r["color"] or all(cruz)
    en = [k for k in RASGOS if r[k]]; clave = all(r[k] for k in ("especie", "color", "emblema"))
    return {"con": q["nombre"], "de": q["de"], "en": en, "sin_saber": [k for k in RASGOS if q.get(k) is None], "clave": clave, "pasa": len(en) <= TOPE and not clave}


def mira(p: dict, tabla: list[dict] | None = None) -> dict:
    """Uno nuestro contra todos: el más cercano primero. Pasa si no se parece demasiado a ninguno."""
    valida(p); c = sorted((compara(p, q) for q in tabla or conocidos()), key=lambda x: (x["pasa"], -len(x["en"])))
    return {"nombre": p["nombre"], "pasa": all(x["pasa"] for x in c), "cerca": c}


# ---- siluetas
def silueta(ruta, alto: int = 240):
    """Una figura oscura sobre fondo claro: a la misma altura que las demás y centrada en su peso."""
    import numpy as np
    n = 640; s = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(ruta), "-vf", f"scale={n}:{n}:force_original_aspect_ratio=decrease,pad={n}:{n}:(ow-iw)/2:(oh-ih)/2:white", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    m = np.frombuffer(s, np.uint8).reshape(n, n) < 128; ys, xs = np.nonzero(m)
    if not len(ys): raise ValueError(f"{ruta}: no hay ninguna figura")
    m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; k = alto / m.shape[0]; an = max(1, round(m.shape[1] * k))
    m = m[(np.arange(alto) / k).astype(int).clip(0, m.shape[0] - 1)][:, (np.arange(an) / k).astype(int).clip(0, m.shape[1] - 1)]
    fin = np.zeros((alto, alto * 3), bool); x0 = int(round(alto * 1.5 - np.nonzero(m)[1].mean())); a = max(0, x0); b = min(alto * 3, x0 + an); fin[:, a:b] = m[:, a - x0:b - x0]
    return fin


def solape(a, b) -> float:
    """Cuánto comparten dos siluetas, en % (lo común entre lo que ocupan juntas), tal cual o en espejo: mirar al otro lado no es ser distinto."""
    return max(100.0 * (a & x).sum() / max((a | x).sum(), 1) for x in (b, b[:, ::-1]))


# ---- la orden
def _tabla() -> int:
    t = conocidos()
    for q in t: print(f"  {q['nombre']:22} {q['de']:30} {q['especie']:9} {q['color'] or '¿color?':8} {', '.join(q['emblema']) or '—':32} con fuente: {len(q['confirma'])} de 10")
    print(f"\n{len(t)} conocidos. {sum(len(q['confirma']) for q in t)} de sus {len(t) * 10} rasgos los dice su fuente; el resto está puesto a ojo."); return 0


def _mira(ruta: str, datos: bool = False) -> int:
    ps = json.loads(Path(ruta).read_text(encoding="utf-8")); ps = ps["personajes"] if isinstance(ps, dict) else ps; mal = 0
    if datos: print(json.dumps([{**mira(p), "de": p.get("de", "")} for p in ps], ensure_ascii=False, indent=1)); return 0
    for p in ps:
        r = mira(p); mal += not r["pasa"]; print(f"  {'✓' if r['pasa'] else '✗'} {p['nombre']}{' (' + p['de'] + ')' if p.get('de') else ''}")
        for c in [x for x in r["cerca"] if not x["pasa"]] or r["cerca"][:1]:
            print(f"      {'se parece demasiado a' if not c['pasa'] else 'el más cercano,'} {c['con']} ({c['de']}): {len(c['en'])} de 10 — {', '.join(DICE[k] for k in c['en'])}" + (". Especie, color y emblema a la vez" if c["clave"] else ""))
    print(f"\n{len(ps) - mal} de {len(ps)} pasan."); return 1 if mal else 0


def _siluetas(rutas: list[str]) -> int:
    s = {Path(r).stem: silueta(r) for r in rutas}; n = list(s); pares = sorted(((solape(s[a], s[b]), a, b) for i, a in enumerate(n) for b in n[i + 1:]), reverse=True)
    for v, a, b in pares: print(f"  {'✗' if v > SOLAPE else '✓'} {v:5.1f} %  {a} · {b}")
    return 1 if pares and pares[0][0] > SOLAPE else 0


def main(arg: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if arg[:1] == ["tabla"]: return _tabla()
    if arg[:1] == ["mira"] and len([a for a in arg if a != "--json"]) == 2: return _mira(next(a for a in arg[1:] if a != "--json"), "--json" in arg)
    if len(arg) > 2 and arg[0] == "siluetas": return _siluetas(arg[1:])
    if len(arg) == 3 and arg[0] == "color": d = distancia(arg[1], arg[2]); print(f"{d:.1f}: {'a la vista, el mismo color' if d <= MISMO_COLOR else 'se distinguen'}"); return 0
    print(__doc__); return 2


if __name__ == "__main__":
    try: sys.exit(main(sys.argv[1:]))
    except (ValueError, OSError, subprocess.CalledProcessError) as e: sys.exit(f"parecido: {e}")
