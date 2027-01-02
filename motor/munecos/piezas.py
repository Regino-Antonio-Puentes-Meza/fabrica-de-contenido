"""El catálogo de piezas de los muñecos: de una ficha (fichas/<id>.json) sale un personaje entero, con su esqueleto (muneco.py). Los hay de dos
acabados: de fieltro, y lisos, los de «Semillas» (`"acabado": "liso"`), que además tienen gente, robots, peinados y ropa de quitar y poner (semillas.py).

Cada pieza es una función con nombre en uno de los registros de abajo: `CABEZAS`, `HOCICOS`, `OREJAS`, `COPETES`, `CUERPOS`, `MANOS`, `PIES`, `COLAS`,
`MARCAS` y `PRENDAS`; y, para los de «Semillas», `PEINADOS` y `ROPA`. Añadir una es escribir su función y ponerle su nombre: la ficha ya puede pedirla (`herramientas/munecos.py` valida contra estos registros).
Todo se mide en metros, mirando a +z; `s` es el lado, 1 el derecho de quien mira (x > 0) y -1 el otro. Lo de la cabeza se mide desde su centro y a escala
de `cabeza.tamano`. Lo que lleva torcido va siempre en el mismo lado, s = 1: es la firma de la casa (docs/PLAN-PERSONAJES.md § 4).
"""
from __future__ import annotations

import numpy as np
from muneco import Muneco
from volumen import A, F, Vol, a_ras, al_frente, bola, corta, curva, engorda, giro, huevo, lados, menos, pico, pon, suave, tubo, une

PALMA = 42                                                   # a cuántos grados bajo la horizontal descansan los brazos


def _u(v): v = A(v); return v / max(float(np.linalg.norm(v)), 1e-9)
def azar(f, sal=0): return np.random.default_rng(int(f.get("semilla", 1)) * 1009 + sal)
def lado(s): return "d" if s > 0 else "i"


class Taller:
    """Lo que se sabe del personaje mientras se le van poniendo piezas."""

    def __init__(self, ficha: dict):
        self.f = ficha; self.liso = ficha.get("acabado") == "liso"; self.m = Muneco(ficha["id"], self.liso); self.e = float(ficha["cabeza"].get("tamano", 1)); self.caras, self.bajo_cara = [], []; self.boca = self.nariz = self.pico = None
        self.bajo = {}                                       # lo que una marca le deja dicho a otra pieza

    def haz(self) -> Muneco:
        f, ropa = self.f, self.f.get("ropa") or {}; self.cuerpo()
        for q in ("abajo", "arriba", "encima"):              # de dentro a fuera: cada prenda va por encima de la anterior
            if ropa.get(q): ROPA[q][ropa[q]["tipo"]](self, ropa[q])
        self.cabeza(); HOCICOS[f["hocico"]["tipo"]](self, f["hocico"]); OREJAS[f["orejas"]["tipo"]](self, f["orejas"])
        if f.get("pelo"): PEINADOS[f["pelo"]["tipo"]](self, f["pelo"])
        if ropa.get("gorro"): CARCASA(self); ROPA["gorro"][ropa["gorro"]["tipo"]](self, ropa["gorro"])
        COPETES[f["copete"]["tipo"]](self, f["copete"])
        if not (ropa.get("espalda") and f["cola"]["tipo"] in ("corta", "plumitas")): COLAS[f["cola"]["tipo"]](self, f["cola"])      # una cola corta queda debajo de la mochila
        for q in f.get("marcas", []): MARCAS[q["tipo"]](self, q)
        for q in f.get("prendas", []): PRENDAS[q["tipo"]](self, q)
        for q in ("cuello", "espalda", "cara"):
            if ropa.get(q): ROPA[q][ropa[q]["tipo"]](self, ropa[q])
        self.la_cara(); self.liso or self.etiqueta(); self.medidas(); self.m.mas = {"nombre": f.get("nombre", f["id"]), "talla": float(f.get("talla", 1)), "brio": float(f.get("brio", 1)), "colores": dict(f["colores"]), **({"huella": f["huella"]} if f.get("huella") else {}), **({"acabado": "liso"} if self.liso else {})}; return self.m

    # ---- el cuerpo: un solo fieltro con brazos y piernas, para que hombros y caderas no tengan junta
    def cuerpo(self):
        f, m = self.f, self.m; q = f["cuerpo"]; c = CUERPOS[q["forma"]]; an, al = float(q.get("ancho", 1)), float(q.get("alto", 1)); B, P = f["brazos"], f["piernas"]
        self.r = r = A(c["r"]) * A([an, al, an]); self.L = L = c["pierna"] * float(P.get("largo", 1)); self.yc = yc = L + r[1] * c["sube"]; inc = float(q.get("echado", c.get("echado", 0)))
        self.torso = huevo((0, yc, 0), r, ancho=c["ancho"], fondo=c.get("fondo"), n=c.get("n", 2.0)); self.cue_y = yc + r[1] * 0.93
        if c.get("panza"): x, y, z, a, b, d = c["panza"]; self.torso = une(self.torso, bola((x, yc + y * r[1], z * r[2]), A([a * r[0], b * r[1], d * r[2]])), k=0.08)
        W = lambda y: float(np.interp((y - yc) / r[1], *zip(*c["ancho"]))) * r[0] * float(np.sqrt(max(0.05, 1 - min(1, abs(y - yc) / r[1]) ** 2)))      # medio ancho del torso a esa altura
        self.W = W; hy = yc + r[1] * c["hombro"]; self.gb = gb = 0.0415 * float(B.get("grueso", 1)) * c.get("brazo", 1); self.gp = gp = 0.047 * float(P.get("grueso", 1)) * c.get("grueso", 1); hx = W(hy) - gb * 0.55; self.La = La = 0.262 * float(B.get("largo", 1)) * c.get("largo", 1)
        a = np.radians(PALMA); self.hombro = {}; self.muneca = {}; self.dir = {}
        self.codo = {}
        for s in (-1, 1): d = _u((s * np.cos(a), -np.sin(a), 0.10)); h = A([s * hx, hy, 0.0]); self.hombro[s], self.dir[s] = h, d; self.codo[s] = h + d * La * 0.5 + A([0, 0, -0.010]); self.muneca[s] = h + d * La
        self.hx = float(P.get("separa", 1)) * c["cadera"] * an; self.pie = {s: A([s * self.hx * 1.18, 0, 0.0]) for s in (-1, 1)}; self.tobillo = {s: A([s * self.hx * 1.14, 0.058, 0.0]) for s in (-1, 1)}; self.rodilla = {s: A([s * self.hx * 1.08, (L + 0.058) / 2, 0.012]) for s in (-1, 1)}
        an = (1.06, 1.10, 1.20) if B["tipo"] == "pluma" else (1.06, 1.0, 0.94); mano = (B.get("colores") or ["principal"])[0]
        corto = 0.030 * (self.liso and B["tipo"] == "manopla" and f["colores"].get(mano) != f["colores"].get(q.get("color", "principal")))      # con manoplas de otro color, al doblar la muñeca la punta del brazo asomaba por la palma
        bra = [tubo([self.hombro[s] - self.dir[s] * gb * 0.6, self.codo[s], self.muneca[s] - self.dir[s] * corto], [gb * q for q in an], 16) for s in (-1, 1)]; pie = [tubo([(s * self.hx, L + 0.03, 0), self.rodilla[s], self.tobillo[s]], [gp * 1.12, gp, gp * 0.92], 14) for s in (-1, 1)]; self.bra, self.pier = bra, pie
        # el esqueleto
        h = m.hueso; h("cadera", None, (0, L + 0.02, 0), (0, yc, 0), r[0] * 0.95); h("lomo", "cadera", (0, yc, 0), (0, yc + r[1] * 0.42, 0), r[0] * 0.95); h("pecho", "lomo", (0, yc + r[1] * 0.42, 0), (0, self.cue_y, 0), r[0] * 0.9); self.tronco = ["cadera", "lomo", "pecho"]
        for s in (-1, 1):
            l = lado(s); h("brazo_" + l, "pecho", self.hombro[s], self.codo[s], gb); h("ante_" + l, "brazo_" + l, self.codo[s], self.muneca[s], gb)
        for s in (-1, 1): l = lado(s); h("muslo_" + l, "cadera", (s * self.hx, L, 0), self.rodilla[s], gp); h("pierna_" + l, "muslo_" + l, self.rodilla[s], self.tobillo[s], gp); h("pie_" + l, "pierna_" + l, self.tobillo[s], self.pie[s] + A([0, 0.03, 0.09]), 0.05)
        todos = self.tronco + [n + l for n in ("brazo_", "ante_", "muslo_", "pierna_") for l in "id"]
        self.piel = une(self.torso, *bra, *pie, k=c.get("funde", 0.035)); col, paso = f["cuerpo"].get("color", "principal"), 0.0095 if r[0] < 0.25 else 0.0115
        if self.liso:                                        # con ropa encima, los brazos van aparte: en una pieza, al subir uno el costado se iba con él y asomaba por la manga
            pie, bra = DESNUDO(self, pie, bra); m.pieza("cuerpo", une(self.torso, *pie, k=c.get("funde", 0.035)), col, [n for n in todos if n[:3] not in ("bra", "ant")], paso)
            if bra: m.pieza("brazos", une(*bra), col, ["pecho"] + [n for n in todos if n[:3] in ("bra", "ant")], paso)
        else: m.pieza("cuerpo", self.piel, col, todos, paso)
        for s in (-1, 1): MANOS[B["tipo"]](self, s, B); PIES[P["pie"]](self, s, P)
        self.fuera = [self.torso]; self.bajos = [n for n in todos if n[:3] not in ("bra", "ant")]
        if f["cuerpo"].get("vaina"): VAINA(self, f["cuerpo"]["vaina"])

    def limbo(self, s, que, desde, color, borde=0.0, costura=True):
        """Un calcetín o un guante: el final de un brazo o de una pierna, de otro color. `desde`, a qué parte del largo empieza (0, el hombro)."""
        t = self.bra[s > 0] if que == "brazo" else self.pier[s > 0]; a, b = (self.hombro[s], self.muneca[s]) if que == "brazo" else (A([s * self.hx, self.L, 0]), self.tobillo[s]); d = _u(b - a); L = float(np.linalg.norm(b - a)); x = _u(np.cross(d, [0, 0, 1.0])); z = np.cross(x, d); g0 = self.gb if que == "brazo" else self.gp
        g = lambda P: desde * L - (P - a) @ d + (borde * pico(np.arctan2((P - a) @ z, (P - a) @ x) * 1.6) if borde else 0); v = corta(engorda(t, 0.0065), g, 0.007); n = f"{que}_{lado(s)}_punta"; hs = [f"brazo_{lado(s)}", f"ante_{lado(s)}"] if que == "brazo" else [f"muslo_{lado(s)}", f"pierna_{lado(s)}"]
        self.m.pieza(n, v, color, hs, 0.0075)
        if costura: self.m.costura(v, n, lambda P: g(P) + 0.013, 0.018)
        return g0

    # ---- la cabeza
    def cabeza(self):
        f, m, e = self.f, self.m, self.e; c = CABEZAS[f["cabeza"]["forma"]]; r = A(c["r"]) * e * A([float(f["cabeza"].get("ancho", 1)), float(f["cabeza"].get("alto", 1)), 1]); self.rc = r; m.C = self.C = A([0, self.cue_y + r[1] * c["sube"], float(f["cabeza"].get("delante", 0.012))])
        v = huevo((0, 0, 0), r, ancho=c["ancho"], n=c.get("n", 2.0))
        if c.get("moflete"): x, y, z, a, b, d = A(c["moflete"]) * e; v = une(v, lados(lambda s: bola((s * x, y, z), (a, b, d))), k=0.085 * e)
        if c.get("mas"): v = c["mas"](v, e)
        self.cab = self.craneo = v; piv = self.C + A([0, -r[1] * 0.80, -0.01]); m.hueso("cabeza", "pecho", piv, self.C + A([0, r[1], 0]), r[0]); m.pieza("cabeza", v, f["cabeza"].get("color", "principal"), "cabeza", 0.0105, cabeza=True); self.bajo_cara.append(v); self.piv = piv
        if f["cabeza"].get("costura", True): m.costura(v, "cabeza", lambda P: P[:, 0], 0.023, solo=lambda P: (P[:, 1] > 0.10 * e) | (P[:, 2] < -0.05))

    def al_ras(self, x, y, fuera=0.0): return al_frente(une(*self.bajo_cara), x, y, fuera)

    # ---- la cara: aquí solo se dice dónde va y de qué tamaño; la pone el motor (motor/src/caras3d.js)
    def la_cara(self):
        f, e = self.f, self.e; c = CABEZAS[f["cabeza"]["forma"]]["cara"]; o = f["ojos"]; k = float(o.get("tamano", 1)); x, y, w, h = [z * e for z in c["ojo"]]; h *= k * float(o.get("alto", 1)); w *= k; x = x * float(o.get("separa", 1)) + 0.35 * (w - w / k); y += float(o.get("sube", 0)) * e
        ojo = {"forma": o.get("forma", "canica"), "x": x, "y": y, "w": w, "h": h, "iris": min(w, h) * float(o.get("iris_tamano", 0.72)), "domo": 0.013 * e}
        for q in ("pestanas", "bizco", "alza", "pieza"):
            if o.get(q): ojo[q] = o[q]
        if self.bajo.get("parpado"): ojo["parpado_bajo"] = self.bajo["parpado"]      # el de abajo, del color de la piel que tiene debajo: fucsia sobre la mejilla rosa parecían ojeras
        j = f.get("cejas", {}); ceja = {"y": h * 1.0 + 0.017 * e + float(j.get("sube", 0)) * e, "w": w * float(j.get("largo", 0.66)), "g": 0.0060 * e * float(j.get("grueso", 1)), "sube": 0.7, **({"hebras": int(j["hebras"])} if j.get("hebras") else {}), **({"alto": j["alto"]} if j.get("alto") else {})}
        ru = f.get("rubor", {}); rx, ry = c["rubor"]; cara = {"ojo": ojo, "ceja": ceja, "rubor": {"x": rx * e * float(ru.get("separa", 1)), "y": ry * e + float(ru.get("sube", 0)) * e, "alza": float(ru.get("alza", 0)), **({"w": 0.027 * e, "h": 0.0165 * e} if self.liso else {})}}
        if self.boca: cara["boca"] = self.boca
        if self.nariz: cara["nariz"] = self.nariz
        if self.pico: cara["pico"] = self.pico
        red = lambda d: {q: red(v) if isinstance(v, dict) else round(float(v), 5) if isinstance(v, (float, np.floating)) else v for q, v in d.items()}; self.m.cara = red(cara); medio = round(0.33 * e, 4); self.m.frentes["mapa"] = (une(*self.bajo_cara), medio)
        # los ojos se cosen a la cabeza sin el hocico, que les tapa la esquina si llega. Sobre el hocico, el blanco se arrugaba en su borde (31-12-2026: Yavoy, de cerca)
        if len(self.bajo_cara) > 1: self.m.frentes["mapa_ojos"] = (self.bajo_cara[0], medio)

    def etiqueta(self):
        """La firma de la casa: la etiqueta ámbar, cosida al costado derecho, por encima de lo que lleve puesto (una prenda puede quedársela: `bajo["etiqueta"]`)."""
        if self.bajo.get("etiqueta"): self.m.etq = self.bajo["etiqueta"]; return
        fuera = une(self.torso, *self.bajo["falda"]) if self.bajo.get("falda") else self.torso; a = np.radians(66); y = self.yc - self.r[1] * 0.34; p = A([0, y, 0]) + A([np.sin(a), 0, np.cos(a)]) * 0.02
        for _ in range(80): p = p + A([np.sin(a), 0, np.cos(a)]) * float(np.clip(-fuera(p[None])[0], -0.03, 0.03)) * 0.8
        self.m.etq = {"en": [round(float(x), 4) for x in p], "ry": 66, "esc": 0.95 if self.r[0] < 0.25 else 1.25, "hueso": "cadera"}

    def medidas(self):
        m, C, r = self.m, self.C, self.rc; alto = float(C[1] + r[1]); boca = (self.boca or self.pico)["y"]; tope = max([alto] + [float(p["v"].hi[1] + (C[1] if p["cab"] else 0)) for p in m.piezas] + [float(h["p"][:, 1].max()) for h in m.pelos])
        R = lambda x: round(float(x), 4); v3 = lambda x: [R(q) for q in x]; fr = float(self.al_ras(0.0, boca)[2])
        m.medidas = {"alto": R(alto), "tope": R(tope), "cabeza": [R(2 * r[1] / alto), R((C[1] + boca) / alto), R((C[2] + fr) / alto)], "centro": v3(C), "cuello": v3(self.piv), "radio": v3(r), "hombro": v3(self.hombro[1]), "brazo": R(np.linalg.norm(self.codo[1] - self.hombro[1])), "ante": R(np.linalg.norm(self.muneca[1] - self.codo[1])),
                     "cadera": R(self.L), "ancho": R(self.hx), "muslo": R(np.linalg.norm(self.rodilla[1] - A([self.hx, self.L, 0]))), "pierna": R(np.linalg.norm(self.tobillo[1] - self.rodilla[1])), "tobillo": R(self.tobillo[1][1]), "torso": v3(self.r), "pecho": R(self.yc), "mano": R(self.bajo["mano"]), "pluma": self.f["brazos"]["tipo"] == "pluma", **({"manopla": True} if self.f["brazos"]["tipo"] == "manopla" else {}), **({"melena": self.melena()} if self.liso else {}),
                     "pisa": [R(max(self.r[0], self.hx + 0.06) * 3.0), R(max(self.r[2], 0.11) * 2.6)], "brazos": R(self.gb), "perfil": self.perfil()}

    def melena(self):
        """Lo ancha que es la cabeza con lo que lleva a los lados (el pelo, unos auriculares): una mano en alto tiene que salvarla (muneco3d.js)."""
        v = une(*[p["v"] for p in self.m.piezas if p["cab"] and p["nombre"] in ("cabeza", "pelo", "capucha", "orejas")]); return round(float(a_ras(v, [[1, 0, 0]] * 4, 0, desde=[(0, y * self.rc[1], 0) for y in (-.55, -.3, 0, .3)])[:, 0].max()), 4)

    def perfil(self):
        """Lo ancho del tronco, y lo hondo por delante y por detrás, a varias alturas: por ahí pasan los brazos y ahí descansan las manos."""
        t = une(*self.fuera); ys = np.linspace(self.yc - self.r[1] * .90, self.yc + self.r[1] * .90, 9); q = a_ras(t, np.repeat([[1, 0, 0], [0, 0, 1], [0, 0, -1]], 9, 0), 0, desde=[(0, y, 0) for y in ys] * 3)
        return [[round(float(v), 4) for v in (y, q[i][0], q[9 + i][2], -q[18 + i][2])] for i, y in enumerate(ys)]


# ---------------------------------------------------------------- las formas
CUERPOS = {                                                  # r: medio ancho, medio alto y medio fondo · sube: del final de la pierna al centro · hombro: a qué altura del torso
    "gota": dict(r=(0.124, 0.208, 0.110), ancho=((-1, 1.10), (-.45, 1.17), (.1, .98), (.6, .80), (1, .62)), sube=0.80, hombro=0.60, pierna=0.215, cadera=0.060),
    "barril": dict(r=(0.180, 0.208, 0.160), ancho=((-1, .98), (-.4, 1.10), (.1, 1.08), (.55, .92), (1, .70)), sube=0.80, hombro=0.52, pierna=0.190, cadera=0.088, grueso=1.12, brazo=1.10, largo=1.22),
    "compacto": dict(r=(0.142, 0.160, 0.126), ancho=((-1, 1.0), (-.3, 1.08), (.3, 1.02), (1, .80)), sube=0.78, hombro=0.50, pierna=0.170, cadera=0.070, grueso=1.12, brazo=1.08, largo=0.98),
    "ese": dict(r=(0.128, 0.214, 0.120), ancho=((-1, .86), (-.5, .98), (.15, 1.14), (.6, .96), (1, .64)), sube=0.84, hombro=0.52, pierna=0.215, cadera=0.056, grueso=0.74, brazo=1.0, largo=1.06),
    "bola": dict(r=(0.330, 0.318, 0.300), ancho=((-1, .84), (-.45, 1.02), (0, 1.03), (.5, .90), (1, .58)), sube=0.86, hombro=0.46, pierna=0.150, cadera=0.135, grueso=1.30, brazo=1.20, largo=0.86, funde=0.05),
}
CABEZAS = {                                                  # cara.ojo: x, y, medio ancho y medio alto · cara.rubor: x, y
    "guijarro": dict(r=(0.238, 0.190, 0.198), ancho=((-1, .58), (-.55, .92), (-.1, 1.06), (.35, .99), (.7, .85), (1, .66)), moflete=(0.140, -0.066, 0.085, 0.098, 0.082, 0.090), sube=0.78, cara=dict(ojo=(0.100, 0.022, 0.060, 0.064), rubor=(0.176, -0.066))),
    "semilla": dict(r=(0.226, 0.206, 0.206), ancho=((-1, .88), (-.5, 1.06), (0, 1.0), (.5, .88), (1, .74)), moflete=(0.120, -0.078, 0.100, 0.103, 0.090, 0.090), sube=0.76, cara=dict(ojo=(0.092, 0.024, 0.056, 0.064), rubor=(0.170, -0.074))),
    "pera": dict(r=(0.198, 0.232, 0.200), ancho=((-1, 1.0), (-.55, 1.14), (-.1, 1.05), (.4, .90), (1, .78)), moflete=(0.112, -0.100, 0.085, 0.100, 0.090, 0.088), sube=0.76, cara=dict(ojo=(0.082, 0.070, 0.052, 0.062), rubor=(0.168, -0.030))),
    "huevo": dict(r=(0.184, 0.200, 0.182), ancho=((-1, .90), (-.4, 1.04), (.1, 1.0), (.55, .90), (1, .74)), moflete=None, sube=0.80, cara=dict(ojo=(0.084, 0.052, 0.054, 0.064), rubor=(0.136, -0.056))),
}


# ---- hocicos y picos
def h_corto(T, p):
    e = T.e; v = une(lados(lambda s: bola((s * 0.040 * e, -0.082 * e, 0.176 * e), (0.062 * e, 0.045 * e, 0.047 * e))), bola((0, -0.118 * e, 0.146 * e), (0.060 * e, 0.040 * e, 0.052 * e)), k=0.034 * e); T.m.pieza("hocico", v, p.get("color", "claro"), "cabeza", 0.0072, cabeza=True); T.bajo_cara.append(v)
    z = al_frente(une(T.cab, v), 0, -0.050 * e)[2]; T.m.pieza("nariz", une(lados(lambda s: bola((s * 0.0125 * e, -0.044 * e, z + 0.004), A([0.0195, 0.0145, 0.0150]) * e)), bola((0, -0.053 * e, z + 0.005), A([0.0125, 0.0125, 0.0130]) * e), k=0.012 * e), "nariz", "cabeza", 0.0046, cabeza=True, pelusa=False); T.boca = {"y": -0.108 * e, "w": 0.049 * e, "h": 0.050 * e}


def h_medio(T, p):
    e = T.e; v = une(huevo((0, -0.076 * e, 0.176 * e), A([0.108, 0.072, 0.104]) * e, ancho=((-1, .90), (0, 1.02), (1, .78))), bola((0, -0.124 * e, 0.150 * e), A([0.074, 0.044, 0.080]) * e), k=0.035 * e); T.m.pieza("hocico", v, p.get("color", "claro"), "cabeza", 0.0082, cabeza=True); T.bajo_cara.append(v)
    z = al_frente(v, 0, -0.036 * e)[2]; T.m.pieza("nariz", une(lados(lambda s: bola((s * 0.0165 * e, -0.030 * e, z), A([0.0290, 0.0235, 0.0220]) * e)), bola((0, -0.043 * e, z + 0.003), A([0.019, 0.018, 0.018]) * e), k=0.02 * e), "nariz", "cabeza", 0.0055, cabeza=True, pelusa=False); T.boca = {"y": -0.112 * e, "w": 0.058 * e, "h": 0.058 * e}


def h_largo(T, p):
    e = T.e; v = huevo((0, -0.116 * e, 0.150 * e), A([0.150, 0.110, 0.140]) * e, ancho=((-1, .88), (-.3, 1.05), (.4, .98), (1, .72)), n=2.3); T.m.pieza("hocico", v, p.get("color", "claro"), "cabeza", 0.0095, cabeza=True); T.bajo_cara.append(v)
    oll = [al_frente(v, s * 0.050 * e, -0.066 * e, -0.002) for s in (-1, 1)]; T.m.pieza("nariz", une(*[pon(bola((0, 0, 0), A([0.0175, 0.0125, 0.0085]) * e), o, giro(-18, s * 14, -s * 16)) for s, o in zip((-1, 1), oll)]), "nariz", "cabeza", 0.0050, cabeza=True, pelusa=False); T.boca = {"y": -0.150 * e, "w": 0.076 * e, "h": 0.062 * e}


def h_punta(T, p):
    e = T.e; v = tubo(A([(0, -0.062, 0.08), (0, -0.072, 0.20), (0, -0.060, 0.285)]) * e, A([0.108, 0.076, 0.046]) * e); m = une(T.cab, v, k=0.05 * e); T.bajo_cara.append(v); T.m.pieza("hocico", v, p.get("color", "claro"), "cabeza", 0.0085, cabeza=True)
    T.m.pieza("nariz", une(lados(lambda s: bola((s * 0.014 * e, -0.026 * e, 0.312 * e), A([0.030, 0.0235, 0.022]) * e)), bola((0, -0.040 * e, 0.314 * e), 0.018 * e), k=0.02 * e), "nariz", "cabeza", 0.005, cabeza=True, pelusa=False); T.boca = {"y": -0.108 * e, "w": 0.044 * e, "h": 0.050 * e}; del m


def h_ninguno(T, p):
    e = T.e; T.boca = {"y": -0.118 * e, "w": 0.058 * e, "h": 0.062 * e}; T.nariz = {"y": -0.066 * e, "w": 0.0185 * e, "h": 0.015 * e, "alto": 0.014 * e}


def _pico(T, sup, inf, dentro, lengua, bis, y, w, p, funda=None):
    """Un pico de dos piezas: la de arriba va con la cabeza y la de abajo cuelga de su bisagra; dentro, la boca oscura y la lengua. `tamano`: encoge o crece
    desde donde sale de la cara."""
    k = float(p.get("tamano", 1))
    if k != 1: c0 = A([0, y, .105 * T.e]); sup, inf, dentro, lengua, funda = [v and pon(v, c0 * (1 - k), esc=k) for v in (sup, inf, dentro, lengua, funda)]; w *= k
    m, C = T.m, T.C; m.hueso("pico", "cabeza", C + A(bis), C + A([0, bis[1], bis[2] + 0.12 * T.e]), 0.05); c = p.get("color", "acento"); m.pieza("pico_sup", sup, c, "cabeza", 0.0075, cabeza=True); m.pieza("pico_inf", inf, p.get("color2", c), "pico", 0.0070, cabeza=True); m.pieza("pico_dentro", dentro, "boca", "pico", 0.0070, cabeza=True, pelusa=False); m.pieza("pico_lengua", lengua, "lengua", "pico", 0.0060, cabeza=True, pelusa=False)
    if funda: m.pieza("pico_punta", funda, p.get("punta", "segundo"), "cabeza", 0.0065, cabeza=True)
    T.pico = {"y": y, "w": w, "x": w}


def h_gancho(T, p):
    e = T.e; sup = tubo(A([(0, -0.030, 0.105), (0, -0.018, 0.188), (0, -0.042, 0.252), (0, -0.136, 0.258)]) * e, [(0, .064 * e), (.38, .058 * e), (.68, .041 * e), (1, .008 * e)], 26, plano=(0, 1.04)); g = lambda P: P[:, 1] + 0.074 * e + 0.0035 * pico(P[:, 0] * 26); fun = corta(engorda(sup, 0.0045), g, 0.007)
    inf = tubo(A([(0, -0.092, 0.100), (0, -0.116, 0.160), (0, -0.112, 0.208)]) * e, A([0.047, 0.038, 0.013]) * e, 14); den = tubo(A([(0, -0.082, 0.100), (0, -0.096, 0.156), (0, -0.100, 0.192)]) * e, A([0.041, 0.031, 0.010]) * e, 12); len_ = bola(A([0, -0.080, 0.158]) * e, A([0.019, 0.014, 0.036]) * e); _pico(T, sup, inf, den, len_, (0, -0.072 * e, 0.092 * e), -0.092 * e, 0.064 * e, p, fun)


def h_ancho(T, p):
    e = T.e; sup = huevo(A([0, -0.034, 0.184]) * e, A([0.104, 0.041, 0.100]) * e, ancho=((-1, 1.0), (0, 1.0), (1, .62))); sup = corta(sup, lambda P: -0.060 * e - P[:, 1] - 0.35 * np.maximum(0, np.abs(P[:, 0]) - 0.03 * e), 0.012); inf = huevo(A([0, -0.074, 0.170]) * e, A([0.086, 0.030, 0.088]) * e); inf = corta(inf, lambda P: P[:, 1] + 0.064 * e, 0.010)
    den = huevo(A([0, -0.062, 0.166]) * e, A([0.074, 0.0135, 0.076]) * e); len_ = bola(A([0, -0.052, 0.184]) * e, A([0.032, 0.013, 0.044]) * e); _pico(T, sup, inf, den, len_, (0, -0.056 * e, 0.088 * e), -0.062 * e, 0.100 * e, p)


HOCICOS = {"ninguno": h_ninguno, "corto": h_corto, "medio": h_medio, "largo": h_largo, "punta": h_punta, "gancho": h_gancho, "ancho": h_ancho}


# ---- orejas
def _oreja(T, s, v, dentro, base, medio, fin, r, color, color2, paso=0.008):
    l, m, C = lado(s), T.m, T.C; m.hueso("oreja_" + l + "1", "cabeza", C + A(base), C + A(medio), r); m.hueso("oreja_" + l + "2", "oreja_" + l + "1", C + A(medio), C + A(fin), r * 0.8); hs = ["oreja_" + l + "1", "oreja_" + l + "2"]; n = m.pieza("oreja_" + l, v, color, hs, paso, cabeza=True)
    if dentro: m.pieza("oreja_" + l + "_dentro", dentro, color2, hs, paso * 0.92, cabeza=True)
    return n


def o_punta(T, p):
    """De gato o de zorro. `firma`: la derecha, `girada` (escucha otra cosa) o `doblada` por la mitad."""
    e, k = T.e, float(p.get("largo", 1)); q = lambda s, x, y, z: A([s * x, 0.100 + (y - 0.100) * k, z]) * e
    for s in (-1, 1):
        base, med, fin = q(s, .112, .100, -.012), q(s, .160, .232, -.018), q(s, .194, .352, -.030); v = tubo([base, med, fin], A([.094, .074, .010]) * e, plano=(2, .36)); d = tubo([q(s, .118, .128, .014), q(s, .158, .226, .008), q(s, .186, .312, -.008)], A([.057, .046, .007]) * e, plano=(2, .40)); f = p.get("firma") if s > 0 else None
        if f == "girada": M = giro(0, 58, -20); mueve = lambda x: pon(pon(x, -base), base + A([0.022, -0.012, 0.004]) * e, M); v, d = mueve(v), mueve(d); med, fin = [M @ (x - base) + base for x in (med, fin)]
        if f == "doblada":
            v = tubo([base, q(s, .154, .205, -.018), q(s, .182, .262, -.014)], A([.092, .084, .060]) * e, plano=(2, .36)); caida = pon(tubo(A([(0, 0, 0), (.050, -.044, 0), (.118, -.150, 0)]) * e, A([.062, .055, .007]) * e, plano=(2, .28)), q(s, .186, .266, .020), giro(-12, 14, 6)); v = une(v, caida, k=0.022 * e); d = tubo([q(s, .120, .130, .013), q(s, .150, .185, .010), q(s, .164, .215, .008)], A([.052, .046, .026]) * e, plano=(2, .40)); med, fin = q(s, .180, .262, .0), q(s, .290, .150, .03)
        _oreja(T, s, v, d, base, med, fin, 0.07 * e, p.get("color", "principal"), p.get("dentro", "claro"))


def o_largas(T, p):
    """De burro o de conejo: las dos juntas hacen un paréntesis. `abre`, cuánto se separan por el medio."""
    e, k, a = T.e, float(p.get("largo", 1)), float(p.get("abre", 1)); q = lambda s, x, y, z: A([s * x, 0.150 + (y - 0.150) * k, z]) * e
    for s in (-1, 1):
        P = [q(s, .078, .150, -.020), q(s, .078 + .092 * a, .272, -.034), q(s, .078 + .112 * a, .398, -.034), q(s, .078 + .040 * a, .520, -.016)]; v = tubo(P, [(0, .040 * e), (.35, .061 * e), (.68, .054 * e), (1, .012 * e)], 30, plano=(2, .44)); D = [x + A([0, 0, .0165 * e]) for x in curva(P, 40)[5:36]]; d = tubo(D, [(0, .020 * e), (.4, .036 * e), (.7, .031 * e), (1, .006 * e)], 26, plano=(2, .44))
        _oreja(T, s, v, d, P[0], P[2] * 0.5 + P[1] * 0.5, P[3], 0.055 * e, p.get("color", "principal"), p.get("dentro", "claro"))


def o_dispares(T, p):
    """De perro: una cuelga y la otra se levanta, con la punta doblada."""
    e, k = T.e, float(p.get("largo", 1)); P = [A(x) * e for x in ((-.128, .128, -.004), (-.222, .110, .004), (-.262, .006, .020), (-.262, -.106 * k, .034))]; v = tubo(P, A([.040, .062, .078, .050]) * e, 22, plano=(0, .46)); _oreja(T, -1, v, None, P[0], P[1] * 0.5 + P[2] * 0.5, P[3], 0.06 * e, p.get("color", "segundo"), None)
    P = [A(x) * e for x in ((.112, .104, -.012), (.150, .196, -.018), (.172, .248 * k, -.012))]; tip = tubo(A([(0, 0, 0), (.050, -.026, .014), (.084, -.112, .026)]) * e, A([.058, .058, .017]) * e, plano=(2, .36)); v = une(tubo(P, A([.090, .078, .057]) * e, plano=(2, .40)), pon(tip, P[2] + A([.002, .006, .018]) * e, giro(-10, 10, 0)), k=0.026 * e)
    _oreja(T, 1, v, None, P[0], P[2], P[2] + A([.100, -.10, .02]) * e, 0.06 * e, p.get("color2", p.get("color", "segundo")), None)


def o_caidas(T, p):
    e, k = T.e, float(p.get("largo", 1))
    for s in (-1, 1): P = [A(x) * e for x in ((s * .128, .128, -.004), (s * .222, .110, .004), (s * .262, .006, .020), (s * .262, -.106 * k, .034))]; _oreja(T, s, tubo(P, A([.040, .062, .078, .050]) * e, 22, plano=(0, .46)), None, P[0], P[1] * 0.5 + P[2] * 0.5, P[3], 0.06 * e, p.get("color", "segundo"), None)


def o_viento(T, p):
    """Las dos volcadas hacia la derecha y ondeando, como si ya fuera corriendo: ni caídas ni de punta."""
    e, k = T.e, float(p.get("largo", 1)); q = lambda x, y, z, b: A([b[0] + (x - b[0]) * k, b[1] + (y - b[1]) * k, z]) * e
    for s, c in ((-1, ((-.120, .110, -.006), (-.142, .222, -.012), (-.062, .300, -.016), (.040, .286, -.010), (.120, .330, -.002))), (1, ((.130, .108, -.012), (.202, .196, -.018), (.290, .206, -.016), (.362, .160, -.008), (.436, .182, .004)))):
        P = [q(*x, c[0]) for x in c]; v = tubo(P, [(0, .050 * e), (.30, .068 * e), (.58, .064 * e), (.84, .042 * e), (1, .014 * e)], 34, plano=(2, .40)); _oreja(T, s, v, None, P[0], P[2], P[4], 0.06 * e, p.get("color", "segundo"), None)


def o_redondas(T, p):
    e, k = T.e, float(p.get("largo", 1))
    for s in (-1, 1): c = A([s * .168, .150 + .02 * k, -.02]) * e; _oreja(T, s, bola(c, A([.070 * k, .070 * k, .030]) * e), bola(c + A([0, 0, .016]) * e, A([.044 * k, .044 * k, .024]) * e), A([s * .130, .115, -.02]) * e, c, c + A([s * .04, .05, 0]) * e, 0.06 * e, p.get("color", "principal"), p.get("dentro", "claro"))


OREJAS = {"ninguna": lambda T, p: None, "punta": o_punta, "largas": o_largas, "dispares": o_dispares, "caidas": o_caidas, "viento": o_viento, "redondas": o_redondas}


# ---- lo de arriba: lana o plumas, y siempre cae a la derecha
def _pluma(P, r, n=20, k=.34, eje=2): return tubo(P, r, n, plano=(eje, k))


def _hueso_copete(T, base, alto=0.2): T.m.hueso("copete", "cabeza", T.C + A(base), T.C + A(base) + A([0.03, alto, 0]) * T.e, 0.08)


def c_tupe(T, p):
    """Un flequillo de lana gorda que sube y se vuelca a la derecha; con `crin`, sigue por detrás hasta la nuca."""
    e, m, R = T.e, T.m, azar(T.f, 3); col = p.get("color", "segundo"); ry, k = T.rc[1], float(p.get("largo", 1)); _hueso_copete(T, (0, ry * 0.9, 0.02), 0.1); hs = []
    for i in range(int(p.get("hebras", 17))):
        a, b = R.uniform(-1, 1), R.uniform(-1, 1); x0, z0 = a * 0.056 * e, (0.030 + 0.052 * b) * e; y0 = ry * (0.965 - 0.10 * (abs(a) + abs(b)) * 0.5); L = k * e * (1 + 0.16 * R.uniform(-1, 1)); f = R.uniform(-1, 1)
        hs.append(curva([(x0, y0 - 0.02 * e, z0), (x0 + 0.010 * L, y0 + 0.060 * L, z0 + 0.014 * L), (x0 + 0.062 * L, y0 + (0.088 + 0.018 * f) * L, z0 + 0.038 * L), (x0 + 0.128 * L, y0 + (0.052 + 0.022 * f) * L, z0 + (0.052 + 0.016 * f) * L), (x0 + 0.160 * L, y0 + (-0.012 + 0.026 * f) * L, z0 + (0.056 + 0.020 * f) * L)], 20))
    m.hebras(hs, [(0, .0150 * e), (.75, .0150 * e), (1, .0100 * e)], col, "copete", cabeza=True)
    if p.get("crin"):
        cr = []; base = engorda(T.cab, 0.004)
        for i in range(26):                                  # de la coronilla a la nuca, a un lado y a otro
            t = i / 25; a = np.radians(82 + 118 * t); d = A([0.10 * R.uniform(-1, 1), np.sin(a), np.cos(a)]); q = a_ras(base, d)[0]; n = _u(q); g = (1 if i % 2 else -1) * R.uniform(0.35, 1); l = 0.062 * e * R.uniform(0.85, 1.15); cr.append(curva([q - n * 0.012, q + n * l * 0.55 + A([g * 0.012, 0, 0]) * e, q + n * l + A([g * 0.034, -0.014, 0]) * e, q + n * l * 0.86 + A([g * 0.056, -0.046, -0.004]) * e], 14))
        m.hebras(cr, [(0, .0135 * e), (.7, .0135 * e), (1, .0095 * e)], col, "cabeza", cabeza=True)


def c_abanico(T, p):
    """Cresta de guacamaya: un abanico de plumas que se vence a la derecha."""
    e, m = T.e, T.m; ry = T.rc[1]; _hueso_copete(T, (0, ry * 0.86, -0.02), 0.22); cols = p.get("colores", ["segundo", "acento", "segundo"]); n = int(p.get("plumas", 6)); k = float(p.get("largo", 1))
    for i in range(n):
        t = i / (n - 1); a = np.radians(112 - 128 * t); L = k * e * (0.205 + 0.085 * np.sin(np.pi * min(1, t * 1.15 + 0.10))); u, w = A([np.cos(a), np.sin(a), 0]), A([np.sin(a), -np.cos(a), 0]); o = A([(-0.050 + 0.112 * t) * e, ry * (0.90 - 0.14 * abs(2 * t - 0.9)), (-0.030 + 0.012 * i - 0.02 * t) * e])
        P = [o - u * 0.03 * e, o + u * L * 0.45 + w * L * 0.05, o + u * L * 0.80 + w * L * 0.14, o + u * L * 1.06 + w * L * 0.27]; m.pieza(f"cresta{i}", _pluma(P, [(0, .018 * e), (.35, .033 * e), (.60, .041 * e), (.78, .038 * e), (.90, .027 * e), (1, .010 * e)], 26), cols[i % len(cols)], "copete", 0.0070, cabeza=True)


def c_penacho(T, p):
    """Tres plumas despeinadas que caen a la derecha."""
    e, m = T.e, T.m; ry = T.rc[1]; _hueso_copete(T, (0, ry * 0.92, 0.0), 0.12); cols = p.get("colores", ["segundo"]); k = float(p.get("largo", 1)) * e
    for i, (a, L, dz) in enumerate(((100, .150, -.022), (68, .180, .0), (34, .160, .022))):
        a = np.radians(a); u, w = A([np.cos(a), np.sin(a), 0]), A([np.sin(a), -np.cos(a), 0]); o = A([(-0.018 + 0.020 * i) * e, ry * 0.95, dz * e]); L = L * k; P = [o - u * 0.03 * e, o + u * L * 0.5 + w * L * 0.02, o + u * L * 0.88 + w * L * 0.14, o + u * L * 1.08 + w * L * 0.36]; m.pieza(f"penacho{i}", _pluma(P, [(0, .016 * e), (.4, .029 * e), (.64, .032 * e), (.82, .027 * e), (.93, .018 * e), (1, .009 * e)], 26, .42), cols[i % len(cols)], "copete", 0.0066, cabeza=True)


COPETES = {"ninguno": lambda T, p: None, "tupe": c_tupe, "abanico": c_abanico, "penacho": c_penacho}


# ---- manos, alas y pies
def _ejes(s, d):
    """Los ejes de una mano en reposo: los dedos siguen al brazo, la palma mira al cuerpo y el pulgar, hacia delante."""
    y = _u(d); z = A([-s * np.sin(np.radians(PALMA)), -np.cos(np.radians(PALMA)), 0]); z = _u(z - y * float(z @ y)); return np.stack([np.cross(y, z), y, z], 1).astype(F)


def _huesos_mano(T, s, M, en, k, dedos, pulgar, r):
    l, m = lado(s), T.m; g = lambda p: en + M @ (A(p) * k); m.hueso("mano_" + l, "ante_" + l, en, g((0, .050, 0)), 0.034 * k); hs = ["mano_" + l]
    for n, (a, b, c) in list(zip(("ind", "med", "men"), dedos)) + [("pul", pulgar)]: m.hueso(f"{n}_{l}1", "mano_" + l, g(a), g(b), r * k); m.hueso(f"{n}_{l}2", f"{n}_{l}1", g(b), g(c), r * k); hs += [f"{n}_{l}1", f"{n}_{l}2"]
    return hs


def m_dedos(T, s, p):
    """Tres dedos y pulgar. En su sitio: la muñeca en el origen, los dedos hacia arriba y la palma hacia +z."""
    k = 1.10 * float(p.get("mano", 1)); M = _ejes(s, T.dir[s]); en = T.muneca[s] - T.dir[s] * 0.012; col = (p.get("colores") or ["principal", "principal"])[s > 0]; D = [((x, .054, 0), (x * 1.25 + ab, .054 + l * .55, .003), (x * 1.35 + ab * 1.5, .054 + l, .005)) for x, l, ab in ((s * -.0215, .046, s * -.004), (0, .056, 0), (s * .0215, .046, s * .004))]; pul = ((-s * .018, .022, .004), (-s * .046, .040, .012), (-s * .060, .064, .016))
    v = une(bola((0, .034, 0), (.036, .042, .0245)), *[tubo(d, [.0160, .0155, .0146], 10) for d in D], tubo(pul, [.0170, .0165, .0152], 10), k=.011); hs = _huesos_mano(T, s, M, en, k, D, pul, .0165); T.m.pieza("mano_" + lado(s), pon(v, en, M, k), col, ["ante_" + lado(s)] + hs, 0.0062); T.bajo["mano"] = 0.088 * k
    if p.get("guante"): T.limbo(s, "brazo", float(p["guante"]), col, 0.005)


def m_pluma(T, s, p):
    """Un ala que hace de mano: tres plumas largas por dedos y una corta por pulgar."""
    k = 1.30 * float(p.get("mano", 1)); M = _ejes(s, T.dir[s]); en = T.muneca[s] - T.dir[s] * 0.02; cols = p.get("colores") or ["segundo", "acento", "segundo"]; vol = p.get("volante"); D = [((x, .040, 0), (x * 1.5 + ab, .040 + l * .52, .004), (x * 1.9 + ab * 2.2, .040 + l, .010)) for x, l, ab in ((-s * .030, .118, -s * .010), (0, .140, 0), (s * .030, .108, s * .012))]; pul = ((-s * .024, .016, .004), (-s * .056, .046, .010), (-s * .072, .086, .012))
    hs = _huesos_mano(T, s, M, en, k, D, pul, .027); l = lado(s); m = T.m; m.pieza("ala_" + l, pon(une(bola((0, .022, 0), (.050, .050, .024)), tubo([(0, -.05, 0), (0, .02, 0)], [T.gb * .96 / k, .040], 6), k=.02), en, M, k), vol or "principal", ["ante_" + l, "mano_" + l], 0.0075); T.bajo["mano"] = 0.115 * k
    if vol: T.limbo(s, "brazo", .50, vol, .014, costura=False)
    for i, (n, d) in enumerate(zip(("ind", "med", "men"), D)): m.pieza(f"pluma_{l}{i}", pon(_pluma(d, [(0, .024), (.55, .030), (.85, .025), (1, .009)], 14, .42), en, M, k), cols[i % len(cols)], [f"mano_{l}", f"{n}_{l}1", f"{n}_{l}2"], 0.0066)
    m.pieza(f"pluma_{l}p", pon(_pluma(pul, [(0, .020), (.6, .023), (1, .009)], 12, .5), en, M, k), cols[0], [f"mano_{l}", f"pul_{l}1", f"pul_{l}2"], 0.0066)


MANOS = {"dedos": m_dedos, "pluma": m_pluma}


def _en_el_suelo(v): return corta(v, lambda P: 0.004 - P[:, 1], 0.012)


def p_pata(T, s, p):
    """Una pata blanda; tres dedos cosidos. `calcetin`, hasta dónde sube el color del pie."""
    k = float(p.get("pie_tamano", 1)); col = (p.get("colores") or ["principal", "principal"])[s > 0]; G = giro(0, s * 14); v = _en_el_suelo(une(bola((0, .036, .040), (.056, .044, .076)), bola((0, .050, -.006), (.048, .050, .050)), k=.045)); w = pon(v, T.pie[s] * A([1, 0, 1]), G, k); n = T.m.pieza("pie_" + lado(s), w, col, ["pie_" + lado(s)], 0.0080)
    for x in (-.018, .018): T.m.costura(w, n, lambda P, x=x: ((P - T.pie[s]) @ G)[:, 0] / k - x, 0.015, solo=lambda P: ((P - T.pie[s]) @ G)[:, 2] / k > .072)
    if p.get("calcetin"): T.limbo(s, "pierna", float(p["calcetin"]), col, 0.006)


def p_pezuna(T, s, p):
    k = float(p.get("pie_tamano", 1)); col = (p.get("colores") or ["oscuro", "oscuro"])[s > 0]; G = giro(0, s * 12); v = _en_el_suelo(une(huevo((0, .034, .022), (.058, .052, .070), ancho=((-1, 1.06), (0, 1.0), (1, .80)), n=2.7), k=.02)); w = pon(v, T.pie[s] * A([1, 0, 1]), G, k); n = T.m.pieza("pie_" + lado(s), w, col, ["pie_" + lado(s)], 0.0082); T.m.costura(w, n, lambda P: ((P - T.pie[s]) @ G)[:, 0], 0.016, solo=lambda P: ((P - T.pie[s]) @ G)[:, 2] / k > .062)
    if p.get("calcetin"): T.limbo(s, "pierna", float(p["calcetin"]), col, 0.0)


def p_garra(T, s, p):
    """De ave: tres dedos gordos por delante y uno corto detrás."""
    k = float(p.get("pie_tamano", 1)); col = (p.get("colores") or ["acento", "acento"])[s > 0]; G = giro(0, s * 10); g = T.gp / k; v = une(*[tubo([(0, .034, 0), (np.sin(a) * L * .55, .034, np.cos(a) * L * .55), (np.sin(a) * L, .024, np.cos(a) * L)], [.028, .027, .023], 10) for a, L in ((np.radians(-36), .088), (0, .102), (np.radians(36), .088), (np.pi, .046))], tubo([(0, .075, 0), (0, .034, 0)], [g * 1.02, .032], 6), k=.018); T.m.pieza("pie_" + lado(s), pon(_en_el_suelo(v), T.pie[s] * A([1, 0, 1]), G, k), col, ["pierna_" + lado(s), "pie_" + lado(s)], 0.0078)
    T.limbo(s, "pierna", float(p.get("calcetin", 0.35)), col, 0.006, costura=False)


PIES = {"pata": p_pata, "pezuna": p_pezuna, "garra": p_garra}


# ---- colas
def _hueso_cola(T, c, r, n=4):
    q = curva(c, n + 1); prev = "cadera"
    for i in range(n): T.m.hueso(f"cola{i + 1}", prev, q[i], q[i + 1], r); prev = f"cola{i + 1}"
    return [f"cola{i + 1}" for i in range(n)]


def q_larga(T, p):
    """De gato: sube por la derecha y acaba en gancho, como una interrogación."""
    k = float(p.get("largo", 1)); y0, z0 = T.L + T.r[1] * .22, -T.r[2] * .80; c = [(0, y0, z0), (.10 * k, y0 - .055, z0 - .085), (.235 * k, y0 - .015, z0 - .075), (.300 * k, y0 + .110 * k, z0 - .045), (.292 * k, y0 + .235 * k, z0 - .035), (.330 * k, y0 + .350 * k, z0 - .035), (.420 * k, y0 + .415 * k, z0 - .035), (.505 * k, y0 + .360 * k, z0 - .035), (.495 * k, y0 + .262 * k, z0 - .035), (.430 * k, y0 + .232 * k, z0 - .035)]
    v = tubo(c, [(0, .034), (.3, .036), (.75, .036), (1, .026)], 70); hs = _hueso_cola(T, c, .04, 5); T.m.pieza("cola", v, p.get("color", "principal"), ["cadera"] + hs, 0.0082); q = curva(c, 90)
    if p.get("punta"): t = tubo(q[int(90 * .74):], [(0, .0425), (.7, .0405), (1, .031)], 26); T.m.pieza("cola_punta", t, p["punta"], hs, 0.0075)


def q_mechon(T, p):
    """De burro: un cordón y un mechón de lana en la punta."""
    k = float(p.get("largo", 1)); y0, z0 = T.L + T.r[1] * .55, -T.r[2] * .86; c = [(0, y0, z0), (.10 * k, y0 + .035, z0 - .085), (.215 * k, y0 - .010, z0 - .080), (.292 * k, y0 - .110 * k, z0 - .045), (.330 * k, y0 - .165 * k, z0 - .030)]; T.m.pieza("cola", tubo(c, [(0, .024), (1, .0175)], 34), p.get("color", "principal"), ["cadera"] + _hueso_cola(T, c, .03, 4), 0.0068); R = azar(T.f, 5); fin = A(c[-1]); d = _u(A(c[-1]) - A(c[-2])); x = _u(np.cross(d, [0, 0, 1.0])); z = np.cross(x, d); hs = []
    for i in range(20): a = i * 2.39996; q = np.sqrt((i + .5) / 20); o = x * np.cos(a) * q + z * np.sin(a) * q; L = .100 + .024 * R.random(); hs.append(curva([fin - d * .020 + o * .010, fin + d * .030 + o * .026, fin + d * L * .7 + o * .040, fin + d * L + o * .026], 12))
    T.m.hebras(hs, [(0, .0105), (.7, .0110), (1, .0070)], p.get("punta", "segundo"), "cola4")


def q_corta(T, p):
    """De perro: gorda, corta y siempre en alto."""
    k = float(p.get("largo", 1)); y0, z0 = T.L + T.r[1] * .52, -T.r[2] * .78; c = [(0, y0, z0), (.060 * k, y0 + .035, z0 - .085), (.128 * k, y0 + .115 * k, z0 - .105), (.170 * k, y0 + .215 * k, z0 - .085), (.226 * k, y0 + .268 * k, z0 - .070)]; v = tubo(c, [(0, .040), (.45, .046), (.8, .037), (1, .014)], 34); hs = _hueso_cola(T, c, .045, 3); T.m.pieza("cola", v, p.get("color", "principal"), ["cadera"] + hs, 0.0082)
    if p.get("punta"): t = tubo(curva(c, 60)[36:], [(0, .0500), (.45, .0425), (1, .0195)], 20); T.m.pieza("cola_punta", t, p["punta"], hs, 0.0075)


def q_vestido(T, p):
    """De guacamaya: plumas largas hasta el suelo, que arrastra como la cola de un vestido."""
    k = float(p.get("largo", 1)); y0, z0 = T.L + T.r[1] * .30, -T.r[2] * .72; cols = p.get("colores", ["segundo", "acento", "principal"]); eje = [(0, y0, z0), (.02, y0 - .10, z0 - .10), (.05, y0 - .20, z0 - .18), (.10, .035, z0 - .30)]; hs = _hueso_cola(T, eje, .07, 3); n = int(p.get("plumas", 7))
    for i in range(n):
        t = 2 * i / (n - 1) - 1; o = 1 - abs(t); x = t * .215 * k + .075; P = [(t * .050, y0 + .010, z0 - .010 * o), (t * .125 + .015, y0 - .110, z0 - .085 - .030 * o), (x * .86, y0 - .205 * 1.0, z0 - .150 - .060 * o), (x * 1.22, max(.030, y0 - .30), z0 - (.215 + .120 * o) * k)]; T.m.pieza(f"cola{i}", _pluma(P, [(0, .022), (.45, .040), (.82, .045), (1, .012)], 24, .40, 2), cols[int(abs(i - (n - 1) / 2)) % len(cols)], ["cadera"] + hs, 0.0082)


def q_plumitas(T, p):
    k = float(p.get("largo", 1)); y0, z0 = T.L + T.r[1] * .62, -T.r[2] * .90; cols = p.get("colores", ["segundo"]); hs = _hueso_cola(T, [(0, y0, z0), (0, y0 + .09, z0 - .12)], .06, 2)
    for i, a in enumerate((-34, 0, 34)): x = np.sin(np.radians(a)); T.m.pieza(f"cola{i}", _pluma([(x * .03, y0 - .02, z0 + .03), (x * .11 * k, y0 + .05 * k, z0 - .075 * k), (x * .20 * k, y0 + (.150 - .03 * abs(x)) * k, z0 - .125 * k)], [(0, .026), (.6, .044), (1, .014)], 16, .40, 2), cols[i % len(cols)], ["cadera"] + hs, 0.0082)


COLAS = {"ninguna": lambda T, p: None, "larga": q_larga, "mechon": q_mechon, "corta": q_corta, "vestido": q_vestido, "plumitas": q_plumitas}


# ---- marcas: fieltro cosido encima
def k_barriga(T, p):
    r, yc = T.r, T.yc - T.r[1] * (.08 + float(p.get("baja", 0))); a, b = r[0] * .66 * float(p.get("ancho", 1)), r[1] * .70 * float(p.get("alto", 1)); v = engorda(T.torso, .0085); g = lambda P: np.maximum((np.sqrt((P[:, 0] / a) ** 2 + ((P[:, 1] - yc) / b) ** 2) - 1) * a + .0045 * pico(np.arctan2(P[:, 0], P[:, 1] - yc) * 3.5), -P[:, 2]); w = corta(v, g, .008); n = T.m.pieza("barriga", w, p.get("color", "claro"), T.tronco, .0078); T.m.costura(w, n, lambda P: g(P) + .013, .019, hilo=p.get("hilo", "hilo2"))


def k_catalejo(T, p):
    """Un catalejo: el aro alrededor del ojo derecho y el tubo, mejilla abajo."""
    e = T.e; o = CABEZAS[T.f["cabeza"]["forma"]]["cara"]["ojo"]; k = float(T.f["ojos"].get("tamano", 1)); x, y = (o[0] * float(T.f["ojos"].get("separa", 1)) + .35 * (o[2] * k - o[2])) * e, (o[1] + float(T.f["ojos"].get("sube", 0))) * e; R, t = (o[3] * k * 1.30 + .013) * e, .0135 * e; q = lambda P: np.hypot(P[:, 0] - x, (P[:, 1] - y) / 1.04); a = A([x, y]) + A([np.cos(np.radians(-50)), np.sin(np.radians(-50))]) * R; b = a + A([np.cos(np.radians(-50)), np.sin(np.radians(-50))]) * .105 * e

    def g(P):
        v = b - a; h = np.clip(((P[:, :2] - a) @ v) / float(v @ v), 0, 1); palo = np.linalg.norm(P[:, :2] - a - h[:, None] * v, axis=1) - (.0125 + .0085 * h) * e; aro = np.abs(q(P) - R) - t; d = np.minimum(aro, palo); return np.maximum(d, -P[:, 2] - .02)
    v = corta(engorda(T.cab, .0085), g, .007, ((x - .16 * e, -.25 * e, -.02), (x + .20 * e, .20 * e, .4))); n = T.m.pieza("catalejo", v, p.get("color", "segundo"), "cabeza", .0062, cabeza=True); T.m.costura(v, n, lambda P: q(P) - R, .0165, hilo=p.get("hilo", "hilo"))


def k_exclamacion(T, p):
    """Un «!»: la raya baja de la coronilla al entrecejo, y el punto es la nariz."""
    e, ry = T.e, T.rc[1]; w = lambda y: (.0135 + .0215 * suave(.02 * e, .17 * e, y)) * e; g = lambda P: np.maximum(np.maximum((np.abs(P[:, 0]) - w(P[:, 1])) + .003 * pico(P[:, 1] * 34), .022 * e - P[:, 1] + 6 * np.maximum(0, np.abs(P[:, 0]) - .006 * e) ** 1 * .25), -.45 * ry - P[:, 2] * 1.0); v = corta(engorda(T.cab, .0080), g, .008); n = T.m.pieza("exclamacion", v, p.get("color", "segundo"), "cabeza", .0066, cabeza=True); T.m.costura(v, n, lambda P: np.abs(P[:, 0]) - w(P[:, 1]) + .0095, .0175, hilo=p.get("hilo", "hilo"), solo=lambda P: P[:, 1] > .035 * e)


def k_comillas(T, p):
    """« »: dos galones a cada lado del pecho, abiertos hacia fuera."""
    yc = T.yc + T.r[1] * float(p.get("sube", .16)); v = engorda(T.torso, .0090); k = float(p.get("tamano", 1)); h, w, t = .036 * k, .031 * k, .0092 * k

    def g(P):
        d = np.full(len(P), 9., F); x, y = np.abs(P[:, 0]), np.abs(P[:, 1] - yc)
        for x0 in (.020 * k, .056 * k): a, b = np.array([x0, h]), np.array([x0 + w, 0.0]); u = b - a; q = np.clip(((x - a[0]) * u[0] + (y - a[1]) * u[1]) / (u @ u), 0, 1); d = np.minimum(d, np.hypot(x - a[0] - q * u[0], y - a[1] - q * u[1]) - t)
        return np.maximum(d, -P[:, 2])
    c = corta(v, g, .006, ((-.13 * k, yc - .07 * k, 0), (.13 * k, yc + .07 * k, .4))); T.m.pieza("comillas", c, p.get("color", "acento"), T.tronco, .0052)


def k_edredon(T, p):
    """La barriga acolchada, a rombos de retales, y tres botones en fila: «…»."""
    r, yc = T.r, T.yc - T.r[1] * .10; a, b = r[0] * .80, r[1] * .80; c = .124 * float(p.get("rombo", 1)); cols = p.get("colores", ["acento", "claro", "acento2", "segundo"]); rt = float(np.sqrt(.5)); borde = lambda P: np.maximum((np.sqrt((P[:, 0] / a) ** 2 + ((P[:, 1] - yc) / b) ** 2) - 1) * min(a, b), -P[:, 2]); y1 = yc + r[1] * float(p.get("botones", .36))

    def celda(P): u, v = (P[:, 0] + P[:, 1] - y1) * rt / c, (P[:, 0] - P[:, 1] + y1) * rt / c; i, j = np.floor(u), np.floor(v); return i, j, c * np.minimum(np.minimum(u - i, i + 1 - u), np.minimum(v - j, j + 1 - v))
    bulto = Vol(lambda P: T.torso(P) - .0085 - .0135 * np.sqrt(np.clip(celda(P)[2] / (c * .5), 0, 1)) * (borde(P) < .02), T.torso.lo - .03, T.torso.hi + .03)
    for k, col in enumerate(cols):
        def g(P, k=k): i, j, d = celda(P); mio = ((i * 1 + j * 2) % len(cols)) == k; return np.maximum(np.where(mio, -d, d) + .0009, borde(P))
        n = T.m.pieza(f"retal{k}", corta(bulto, g, .004), col, T.tronco, .0080); T.m.costura(bulto, n, lambda P: celda(P)[2] - .0125, .0235, hilo=p.get("hilo", "hilo"), solo=lambda P: borde(P) < -.022)
    rb = lambda P: (np.sqrt((P[:, 0] / a) ** 2 + ((P[:, 1] - yc) / b) ** 2) - 1) * min(a, b); q = Vol(lambda P: np.maximum(np.hypot(rb(P), T.torso(P) - .0125) - .0155, -P[:, 2] - .01), T.torso.lo - .04, T.torso.hi + .04);      # un cordón: tapa por igual el borde de todos los retales
    n = T.m.pieza("ribete", q, p.get("ribete", "segundo"), T.tronco, .0072)
    for i, x in enumerate((-1, 0, 1)): q = al_frente(bulto, x * c / rt, y1, .004); T.m.pieza(f"boton{i}", bola(q, (.0320, .0320, .0165)), p.get("boton", "oscuro"), T.tronco, .0055, pelusa=False)


def k_antifaz(T, p):
    """El claro sube por los mofletes y el color baja en pico hasta la nariz (zorro, mapache)."""
    T.bajo["parpado"] = p.get("color", "claro"); e = T.e; g = lambda P: P[:, 1] - (-.052 + .072 * suave(.040, .150, np.abs(P[:, 0]) / e) - .050 * suave(.20, .30, np.abs(P[:, 0]) / e) + .0045 * pico(P[:, 0] * 30)) * e - .7 * np.minimum(0, P[:, 2] + .03); v = corta(engorda(T.cab, .0065), g, .008); n = T.m.pieza("antifaz", v, p.get("color", "claro"), "cabeza", .0085, cabeza=True); T.m.costura(v, n, lambda P: g(P) + .012, .019, hilo=p.get("hilo", "hilo2"))


def k_mejillas(T, p):
    """Dos óvalos claros alrededor de los ojos: la cara pelada de una guacamaya."""
    T.bajo["parpado"] = p.get("color", "claro"); e = T.e; o = CABEZAS[T.f["cabeza"]["forma"]]["cara"]["ojo"]; x, y = o[0] * 1.12 * e, (o[1] - .034) * e; a, b = .080 * e, .104 * e; g = lambda P: np.maximum((np.sqrt(((np.abs(P[:, 0]) - x) / a) ** 2 + ((P[:, 1] - y) / b) ** 2) - 1) * a, -P[:, 2]); v = corta(engorda(T.cab, .0065), g, .008); n = T.m.pieza("mejillas", v, p.get("color", "claro"), "cabeza", .0076, cabeza=True); T.m.costura(v, n, lambda P: g(P) + .010, .0175, hilo=p.get("hilo", "hilo2")); T.bajo_cara[0] = une(T.cab, v)


def k_remiendo(T, p):
    """Un retal cosido, algo torcido. Va por encima de la barriga: puede pillar su borde."""
    x, y = p.get("en", [.05, -.1]); c = al_frente(T.torso, x * T.r[0] / .14, T.yc + y); M = giro(0, 0, float(p.get("gira", 12))); l = .036; g = lambda P: np.maximum(np.max(np.abs(((P - c) @ M)[:, :2]), 1) - l, -P[:, 2]); v = corta(engorda(T.torso, .0145), g, .006, (c - .08, c + .08)); n = T.m.pieza("remiendo", v, p.get("color", "acento"), T.tronco, .0062); T.m.costura(v, n, lambda P: g(P) + .008, .015, hilo=p.get("hilo", "hilo"))


MARCAS = {"barriga": k_barriga, "catalejo": k_catalejo, "exclamacion": k_exclamacion, "comillas": k_comillas, "edredon": k_edredon, "antifaz": k_antifaz, "mejillas": k_mejillas, "remiendo": k_remiendo}


# ---- prendas y complementos: van con el cuerpo, no con los brazos
def v_bandolera(T, p):
    """Una correa de través y, en la cadera derecha, un bolsillo con su libreta."""
    r, col = T.r, p.get("color", "acento"); al = np.radians(54); n = A([np.sin(al), np.cos(al), 0]); y0 = T.cue_y - .020; d = float(n @ A([-.050, y0, 0])); g = lambda P: np.abs(P @ n - d) - .0165; v = corta(engorda(T.torso, .0125), lambda P: np.maximum(g(P), T.yc - r[1] * .55 - P[:, 1]), .006); m = T.m.pieza("correa", v, col, T.tronco, .0068); T.m.costura(v, m, lambda P: g(P) + .0068, .0165)
    a = np.radians(52); y = T.yc - r[1] * .30; o = a_ras(T.torso, A([np.sin(a), 0, np.cos(a)]), .012, desde=(0, y, 0))[0]; M = giro(0, 52, -7); caja = pon(huevo((0, 0, 0), (.049, .044, .021), n=3.6), o, M); T.m.pieza("libreta", pon(huevo((.004, .030, .0), (.034, .034, .0105), n=6), o, M), p.get("papel", "claro"), "cadera", .0055); b = T.m.pieza("bolso", caja, col, "cadera", .0062); T.m.costura(caja, b, lambda P: ((P - o) @ M)[:, 1] - .012, .0155); T.m.pieza("broche", bola(o + M @ A([0, .002, .0205]), (.0115, .0115, .0075)), p.get("broche", "etiqueta"), "cadera", .0042, pelusa=False); T.bajo["etiqueta"] = {"en": [round(float(x), 4) for x in o + M @ A([.046, -.014, .002])], "ry": 52, "esc": .9, "hueso": "cadera"}


def v_pajarita(T, p):
    """Torcida, claro. El nudo va al cuello."""
    y = T.cue_y - .012; z = float(al_frente(T.torso, 0, y - .078)[2]); M = giro(-14, 0, float(p.get("gira", -13))); o = A([.004, y - .070, z + .016]); k = 1.3 * float(p.get("tamano", 1)); lob = lambda s: une(tubo([(s * .014, 0, 0), (s * .058, .004, -.004), (s * .078, .004, -.008)], [.016, .034, .037], 10, plano=(2, .48)), k=.01); v = pon(lados(lob), o, M, k); col = p.get("color", "acento"); n = T.m.pieza("pajarita", v, col, "pecho", .0064); T.m.costura(v, n, lambda P: np.abs(((P - o) @ M)[:, 0]) - .066 * k, .0145); T.m.pieza("nudo", pon(bola((0, 0, .006), (.0175, .0215, .0175)), o, M, k), p.get("nudo", col), "pecho", .0055)
    t = np.linspace(0, 2 * np.pi, 21); R = T.W(y) + .012; T.m.pieza("cinta", tubo(A([(R * np.sin(x), y - .012 - .050 * np.cos(x), (z + .002) * np.cos(x) if np.cos(x) > 0 else (R * .9) * np.cos(x)) for x in t]), .0095, 34), p.get("nudo", col), "pecho", .0062)


def v_cuentas(T, p):
    """Un collar de bolas gordas, de varios colores."""
    y = T.cue_y - .030; R = max(T.W(y) + .014, .078); cols = p.get("colores", ["acento", "claro", "segundo"]); n = int(p.get("cuentas", 15)); r = min(.0215, np.pi * R / n * 1.02); por = {}
    for i in range(n): a = 2 * np.pi * (i + .5) / n; por.setdefault(cols[i % len(cols)], []).append(bola((R * np.sin(a), y - .026 * np.cos(a), R * .96 * np.cos(a)), r))
    for i, (c, b) in enumerate(por.items()): T.m.pieza(f"cuentas{i}", une(*b), c, "pecho", .0056, pelusa=False)


def v_panuelo(T, p):
    """Anudado al cuello, con el pico hacia la derecha."""
    y = T.cue_y - .026; R = T.W(y); t = np.linspace(0, 2 * np.pi, 21); col = p.get("color", "acento"); T.m.pieza("panuelo", tubo(A([((R + .012) * np.sin(x), y - .014 * np.cos(x), .006 + (R + .006) * np.cos(x)) for x in t]), [.030 + .0028 * np.cos(6 * x) for x in np.linspace(0, 6.28, 40)], 40), col, "pecho", .0080)
    pecho = une(engorda(T.torso, .017), bola((.012, y - .06, R * .8), (.085, .075, .055)), k=.05); a, b, c = A([-R - .02, y]), A([R + .036, y]), A([.040, y - .19]); L = lambda P, m, n: ((n[1] - m[1]) * (P[:, 0] - m[0]) - (n[0] - m[0]) * (P[:, 1] - m[1])) / np.linalg.norm(n - m); g = lambda P: np.maximum.reduce([L(P, a, c), L(P, c, b), P[:, 1] - y - .005, -P[:, 2]]); v = corta(pecho, g, .010); n = T.m.pieza("pico_panuelo", v, col, ["pecho", "lomo"], .0078); T.m.costura(v, n, lambda P: g(P) + .013, .0195)


def v_volantes(T, p):
    """Una falda de volantes: capas de fieltro con el borde ondulado, cada una más abierta que la de arriba."""
    cols = p.get("colores", ["segundo", "acento", "acento2"]); y0, h, paso, t0 = T.yc - T.r[1] * float(p.get("desde", .10)), .066, .043, T.torso
    for i, col in enumerate(cols):
        y1 = y0 - i * paso; onda = lambda P, i=i: np.cos(np.arctan2(P[:, 0], P[:, 2]) * 9 + i * 1.7)
        f = lambda P, y1=y1, i=i, onda=onda: np.abs(t0(P) - (.007 + .007 * i + (.030 + .009 * i) * np.clip((y1 - P[:, 1]) / h, 0, 1.3) ** 1.3 * (1 + .30 * onda(P)))) - .0085
        v = corta(Vol(f, t0.lo - .09, t0.hi + .09), lambda P, y1=y1, onda=onda: np.maximum(P[:, 1] - y1, y1 - h - .006 * onda(P) - P[:, 1]), .006, ((-.4, y1 - h - .02, -.4), (.4, y1 + .01, .4))); T.m.pieza(f"volante{i}", v, col, ["cadera", "lomo"], .0064); T.bajo.setdefault("falda", []).append(v)


PRENDAS = {"bandolera": v_bandolera, "pajarita": v_pajarita, "cuentas": v_cuentas, "panuelo": v_panuelo, "volantes": v_volantes}
REGISTROS = {"cabeza": CABEZAS, "cuerpo": CUERPOS, "hocico": HOCICOS, "orejas": OREJAS, "copete": COPETES, "cola": COLAS, "brazos": MANOS, "piernas": PIES, "marcas": MARCAS, "prendas": PRENDAS}
import semillas  # noqa: E402   (aquí, y no arriba: usa las ayudas de este fichero)

for _k, _v in semillas.PIEZAS.items(): REGISTROS[_k].update(_v)
PEINADOS, ROPA, VAINA, DESNUDO, CARCASA = semillas.PEINADOS, semillas.ROPA, semillas.vaina, semillas.desnudo, semillas.carcasa
REGISTROS |= {"pelo": PEINADOS, "ropa": ROPA}


def haz(ficha: dict) -> Muneco: return Taller(ficha).haz()
