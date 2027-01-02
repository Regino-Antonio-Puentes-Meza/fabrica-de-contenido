"""Un personaje de la muestra: sus piezas, costuras y hebras, y cómo se guardan (un .json que dice qué hay y un .bin con los números)."""
import json
import multiprocessing as mp
from pathlib import Path

import numpy as np
from volumen import A, F, Vol, bola, giro, junto, linea, malla, mapa_frente, pon, rebanada, sombra_propia, tubo, une


def mano(s, cerrada=0.0):
    """Tres dedos y pulgar. La muñeca, en el origen; los dedos hacia arriba, la palma hacia +z; `s`, de qué lado cae el pulgar (1: el de la
    mano que se ve a la derecha); `cerrada`, de 0 a 1."""
    c = cerrada; dedo = lambda x, l, ab: tubo([(x, 0.054, 0), (x * 1.25 + ab, 0.054 + l * (0.55 - 0.12 * c), 0.003 + 0.022 * c), (x * 1.35 + ab * 1.5, 0.054 + l * (1 - 0.75 * c), 0.005 + 0.040 * c)], [0.0155, 0.0150, 0.0142], 10)
    return une(bola((0, 0.034, 0), (0.035, 0.041, 0.0235)), dedo(-0.0215, 0.046, -0.004), dedo(0, 0.056, 0), dedo(0.0215, 0.046, 0.004), tubo([(-s * 0.018, 0.022, 0.004), (-s * 0.046, 0.040, 0.012), (-s * (0.060 - 0.022 * c), 0.064, 0.016 + 0.02 * c)], [0.0165, 0.0160, 0.0148], 10), k=0.011)


EN_ESTO = None                                               # el personaje que se está calculando: los procesos lo heredan al nacer


def _calcula(i): return EN_ESTO._una(i)


class Muneco:
    def __init__(self, nombre, alto, cabeza_en, cabeza_gira, papel=False):
        self.papel = papel
        self.nombre, self.alto, self.en, self.gira = nombre, alto, A(cabeza_en), cabeza_gira; self.M = giro(*cabeza_gira); self.piezas, self.lineas, self.pelos = [], [], []; self.frente = None; self.etq = None; self.capas = []

    def cara(self, v, medio): self.frente = (v, medio)
    def _vol(self, v, grupo): return pon(v, self.en, self.M) if grupo == "cabeza" else v

    def pieza(self, nombre, v, color, paso=0.008, grupo="cuerpo", **op): self.piezas.append((nombre, v, paso, color, grupo, op)); return nombre

    def costura(self, v, pieza, g, cada=0.02, grupo="cuerpo", hilo="hilo", solo=None):
        """Puntadas sobre una pieza, por donde `g` vale cero; `solo`, en qué puntos (los demás se quedan sin coser)."""
        self.lineas.append((pieza, v, g, cada, grupo, hilo, solo))

    def miembros(self, nombre, vs, color, paso, k=0.012, **op):
        """Brazos y piernas, [(volumen, a qué z va)]: en volumen, una sola pieza; en papel, una hoja cada uno, a su distancia."""
        if not self.papel: return self.pieza(nombre, une(*[v for v, _ in vs], k=k), color, paso)
        for i, (v, z) in enumerate(vs): self.pieza(f"{nombre}{i}", v, color, paso, plana=z, **op)

    def hebras(self, hs, r, color, grupo="cuerpo", sale=0.0):
        for h in hs: self.pelos.append((A(h), r, color, grupo, sale))

    def etiqueta(self, en, ry, esc=1.0): self.etq = {"en": [float(x) for x in en], "ry": ry, "esc": esc}

    def _una(self, i):
        """Una pieza: su malla, lo que la tapan las demás y sus costuras."""
        if i < 0: return mapa_frente(*self.frente)
        if self.papel:                                       # hojas a la misma distancia unas de otras; las de cada pieza, un pelo más adelante que las de la anterior
            _, v, _, _, _, op = self.piezas[i]; paso = op.get("cada", 0.058)
            if op.get("plana") is not None: return [(float(q) + 0.0011 * i, c) for k, q in enumerate(np.atleast_1d(op["plana"])) for c in [rebanada(v, 0, entero=True, mete=0.013 * k)] if c]
            z = z = (np.arange(np.ceil(v.lo[2] / paso), np.floor(v.hi[2] / paso) + 1) * paso) if op.get("hojas") is None else np.atleast_1d(op["hojas"])
            if not len(z): z = np.array([(v.lo[2] + v.hi[2]) / 2])
            return [(float(q) + 0.0011 * i, c) for q in z for c in [rebanada(v, q)] if c]
        nombre, v, paso, _, grupo, _ = self.piezas[i]; m = malla(v, paso); V, T, N, _ = m; W, NW = (V @ self.M.T + self.en, N @ self.M.T) if grupo == "cabeza" else (V, N); cose = []
        for pieza, w, g, cada, gr, hilo, solo in self.lineas:
            if pieza != nombre: continue
            for p, n, _ in linea(w, m, g, cada):
                s = np.ones(len(p), bool) if solo is None else solo(p); c = np.flatnonzero(np.diff(np.r_[False, s, False].astype(int))); cose += [(p[a:b], n[a:b], gr, hilo) for a, b in zip(c[::2], c[1::2]) if b - a > 2]
        return V, T, N, sombra_propia(W, NW, self.todo, Q=m[3]), cose

    def guarda(self, carpeta: Path, procesos=5):
        global EN_ESTO
        t = junto([self._vol(v, g) for _, v, _, _, g, _ in self.piezas]); self.todo = Vol(lambda P: np.minimum(t(P), P[:, 1] + 0.004), t.lo, t.hi); EN_ESTO = self
        with mp.get_context("fork").Pool(procesos) as ej: sale = ej.map(_calcula, range(-1 if self.frente else 0, len(self.piezas)), 1)
        mapa = sale.pop(0) if self.frente else None; trozos, pos = [], 0
        dato = {"nombre": self.nombre, "alto": self.alto, "cabeza": {"en": self.en.tolist(), "gira": list(self.gira)}, "piezas": [], "costuras": [], "hebras": [], "etiqueta": self.etq, "capas": self.capas}

        def mete(x, tipo):
            nonlocal pos
            b = np.ascontiguousarray(x, tipo).tobytes(); b += b"\0" * (-len(b) % 4); trozos.append(b); r = [pos, int(np.size(x))]; pos += len(b); return r
        if self.papel:
            for (nombre, _, _, color, grupo, op), hs in zip(self.piezas, sale): dato["capas"].append({"nombre": nombre, "color": color, "grupo": grupo, "dibujo": op.get("dibujo"), "hojas": [{"z": round(z, 4), "c": [mete(c, F) for c in cs]} for z, cs in hs]})
        for (nombre, _, _, color, grupo, op), (V, T, N, ao, cose) in () if self.papel else zip(self.piezas, sale):
            dato["piezas"].append({"nombre": nombre, "color": color, "grupo": grupo, "op": op, "p": mete(V, F), "n": mete(N, F), "a": mete(ao, F), "i": mete(T, np.uint32)})
            for p, n, gr, hilo in cose: dato["costuras"].append({"grupo": gr, "hilo": hilo, "p": mete(p, F), "n": mete(n, F)})
        for p, r, color, grupo, sube in self.pelos: dato["hebras"].append({"color": color, "grupo": grupo, "sale": sube, "r": r if np.isscalar(r) else [list(x) for x in r], "p": mete(p, F)})
        if mapa is not None: dato["mapa"] = {"medio": self.frente[1], "n": len(mapa), "z": mete(mapa, F)}
        carpeta.mkdir(parents=True, exist_ok=True); (carpeta / f"{self.nombre}.bin").write_bytes(b"".join(trozos)); (carpeta / f"{self.nombre}.json").write_text(json.dumps(dato), encoding="utf-8")
        if self.papel: return sum(len(c) for hs in sale for _, cs in hs for c in cs), sum(len(hs) for hs in sale), 0, 0
        return sum(len(s[0]) for s in sale), sum(len(s[1]) for s in sale), len(dato["costuras"]), len(self.pelos)
