"""Un muñeco con su esqueleto: piezas, costuras y lana, y cómo se guarda para el motor (<id>.json, qué hay, y <id>.bin, los números).

Lo que se guarda va en una postura neutra (de pie, los brazos abiertos hacia abajo, la cara sin poner) y el motor lo mueve: `motor/src/muneco3d.js`
decide cuánto tira cada hueso de cada punto, con la distancia a él, y cose la cara encima. Por eso aquí no hay pesos: solo los huesos, lo gordos que
son y de cuáles puede tirar cada pieza.
"""
from __future__ import annotations

import json
import multiprocessing as mp
from pathlib import Path

import numpy as np
from volumen import A, F, Vol, junto, linea, malla, mapa_frente, pon, sombra_propia

EN_ESTO = None                                               # el que se está calculando: los procesos lo heredan al nacer


def _calcula(i): return EN_ESTO._una(i)


class Muneco:
    def __init__(self, nombre: str, liso: bool = False):
        self.liso = liso                                     # «Semillas»: sin pelusa y sin costuras
        self.nombre = nombre; self.huesos, self.piezas, self.lineas, self.pelos = [], [], [], []; self.C = A([0, 0, 0])      # C: el centro de la cabeza
        self.frentes, self.etq = {}, None; self.cara, self.medidas, self.mas = {}, {}, {}      # mas: lo que la ficha le dice al motor tal cual (colores, talla, cómo se llama)

    # ---- lo que lleva
    def hueso(self, nombre, padre, de, a, r):
        """Un hueso: de quién cuelga, dónde nace y hasta dónde llega (metros) y lo gordo que es lo que lleva encima."""
        self.huesos.append({"n": nombre, "p": padre, "de": A(de), "a": A(a), "r": float(r)}); return nombre

    def en(self, nombre): return next(h for h in self.huesos if h["n"] == nombre)

    def pieza(self, nombre, v, color, huesos, paso=0.009, cabeza=False, pelusa=True):
        """`huesos`: de cuáles puede tirar (uno: va rígida con él); `cabeza`: el volumen está medido desde el centro de la cabeza."""
        self.piezas.append({"nombre": nombre, "v": v, "color": color, "huesos": [huesos] if isinstance(huesos, str) else list(huesos), "paso": paso, "cab": cabeza, "pelusa": pelusa and not self.liso}); return nombre

    def costura(self, v, pieza, g, cada=0.02, hilo="hilo", solo=None):
        """Puntadas sobre una pieza, por donde `g` vale cero; `solo`, en qué puntos (los demás se quedan sin coser)."""
        if not self.liso: self.lineas.append((pieza, v, g, cada, hilo, solo))

    def hebras(self, hs, r, color, huesos, cabeza=False):
        """Lana: cada hebra, sus puntos; `r`, el grueso, o [(t, grueso), …] de la raíz a la punta."""
        for h in hs: self.pelos.append({"p": A(h) + (self.C if cabeza else 0), "r": r, "color": color, "huesos": [huesos] if isinstance(huesos, str) else list(huesos)})

    def _todo(self, p): return pon(p["v"], self.C) if p["cab"] else p["v"]

    # ---- el cálculo
    def _una(self, i):
        """Una pieza: su malla, lo que la tapan las demás y sus costuras."""
        if i < 0: return mapa_frente(*list(self.frentes.values())[i])
        q = self.piezas[i]; C = self.C if q["cab"] else A([0, 0, 0]); cose = []
        try: m = malla(q["v"], q["paso"] * self.basto)
        except ValueError as e: raise ValueError(f"{self.nombre}: la pieza «{q['nombre']}» sale vacía") from e
        V, _, N, Q = m
        for pieza, w, g, cada, hilo, solo in self.lineas:
            if pieza != q["nombre"]: continue
            for p, n, _ in linea(w, m, g, cada):
                s = np.ones(len(p), bool) if solo is None else solo(p); c = np.flatnonzero(np.diff(np.r_[False, s, False].astype(int)))
                cose += [(p[a:b] + C, n[a:b], hilo) for a, b in zip(c[::2], c[1::2]) if b - a > 2]
        return V + C, Q, N, sombra_propia(V + C, N, self.todo, Q=Q), cose

    def vista(self, mallas, celda=0.004) -> dict:
        """Lo que se ve de frente, en reposo y sin contar la cara: qué parte ocupa cada color, y lo ancha que es la cabeza por cada metro que mide de alto. De
        aquí salen el «segundo color» y la forma de la cabeza con que se compara a uno con los personajes conocidos (herramientas/munecos.py): se miden, no se
        opinan. `mallas`: por pieza, (puntos, cuadros)."""
        ps, zs, cs, nombres = [], [], [], []; pon_en = lambda P, c: (ps.append(P[:, :2]), zs.append(P[:, 2]), cs.append(np.full(len(P), nombres.index(c) if c in nombres else (nombres.append(c), len(nombres) - 1)[1])))
        for q, (V, Q) in zip(self.piezas, mallas):
            a, b, c, d = (V[Q[:, i]] for i in range(4))
            for u in (1 / 6, 0.5, 5 / 6):
                for w in (1 / 6, 0.5, 5 / 6): pon_en((a * (1 - u) + b * u) * (1 - w) + (d * (1 - u) + c * u) * w, q["color"])
        for h in self.pelos:
            r = h["r"] if np.isscalar(h["r"]) else h["r"][0][1]
            for x in (-0.7, 0, 0.7): pon_en(h["p"] + A([x * r, 0, r]), h["color"])
        P, z, c = np.vstack(ps), np.concatenate(zs), np.concatenate(cs); k = np.rint(P / celda).astype(np.int64); k = k[:, 0] * 100000 + k[:, 1]; o = np.lexsort((z, k)); k, c = k[o], c[o]; delante = np.r_[k[1:] != k[:-1], True]; n = np.bincount(c[delante], minlength=len(nombres))
        for x in ("nariz", "boca", "lengua"):
            if x in nombres: n[nombres.index(x)] = 0
        C = next(V for q, (V, _) in zip(self.piezas, mallas) if q["nombre"] == "cabeza"); an, al = C[:, 0].max() - C[:, 0].min(), C[:, 1].max() - C[:, 1].min()
        return {"colores": {nombres[i]: round(float(n[i] / n.sum()), 3) for i in np.argsort(-n) if n[i]}, "cabeza": round(float(an / al), 2)}

    def mira(self, basto=2.0) -> dict:
        """`vista` y `medidas` sin hacer el modelo entero: ni sombras ni costuras. Alrededor de un segundo."""
        ms = [malla(q["v"], q["paso"] * basto) for q in self.piezas]; return {"vista": self.vista([(m[0] + (self.C if q["cab"] else 0), m[3]) for q, m in zip(self.piezas, ms)]), "medidas": self.medidas}

    def guarda(self, carpeta: Path, procesos=5, basto=1.0) -> dict:
        """Lo calcula y lo escribe. `basto`: cuántas veces más gruesa la malla (para mirar deprisa). Devuelve lo que ha salido."""
        global EN_ESTO
        self.basto = basto; t = junto([self._todo(p) for p in self.piezas]); self.todo = Vol(lambda P: np.minimum(t(P), P[:, 1] + 0.004), t.lo, t.hi); EN_ESTO = self; que = range(-len(self.frentes), len(self.piezas))
        if procesos > 1:
            with mp.get_context("fork").Pool(procesos) as ej: sale = ej.map(_calcula, que, 1)
        else: sale = [_calcula(i) for i in que]
        mapas = dict(zip(self.frentes, sale)); sale = sale[len(mapas):]; trozos, pos = [], 0

        def mete(x, tipo):
            nonlocal pos
            b = np.ascontiguousarray(x).astype(tipo).tobytes(); b += b"\0" * (-len(b) % 4); trozos.append(b); r = [pos, int(np.size(x))]; pos += len(b); return r
        lo = np.min([s[0].min(0) for s in sale] + [h["p"].min(0) for h in self.pelos], 0) - 0.01; hi = np.max([s[0].max(0) for s in sale] + [h["p"].max(0) for h in self.pelos], 0) + 0.01; grano = float((hi - lo).max() / 65535)
        sitio = lambda P: np.clip(np.rint((P - lo) / grano), 0, 65535)      # las posiciones, en enteros: a centésimas de milímetro
        ns = {h["n"]: i for i, h in enumerate(self.huesos)}
        dato = {"v": 1, "id": self.nombre, **self.mas, "desde": [round(float(x), 5) for x in lo], "grano": grano, "medidas": self.medidas, "vista": self.vista([(s[0], s[1]) for s in sale]), "cara": self.cara, "etiqueta": self.etq, "piezas": [], "costuras": [], "hebras": [],
                "huesos": [{"n": h["n"], "p": ns[h["p"]] if h["p"] else -1, "de": [round(float(x), 4) for x in h["de"]], "a": [round(float(x), 4) for x in h["a"]], "r": round(h["r"], 4)} for h in self.huesos]}
        for q, (V, Q, N, ao, cose) in zip(self.piezas, sale):
            if len(V) > 65535: raise ValueError(f"{self.nombre}: la pieza «{q['nombre']}» tiene {len(V)} puntos, y caben 65535")
            hs = [ns[h] for h in q["huesos"]]
            dato["piezas"].append({"nombre": q["nombre"], "color": q["color"], "huesos": hs, **({} if q["pelusa"] else {"pelusa": False}), "p": mete(sitio(V), np.uint16), "n": mete(np.rint(N * 127), np.int8), "a": mete(np.rint(ao * 255), np.uint8), "q": mete(Q, np.uint16)})
            for p, n, hilo in cose: dato["costuras"].append({"hilo": hilo, "huesos": hs, "p": mete(sitio(p), np.uint16), "n": mete(np.rint(n * 127), np.int8)})
        for h in self.pelos: dato["hebras"].append({"color": h["color"], "huesos": [ns[x] for x in h["huesos"]], "r": h["r"] if np.isscalar(h["r"]) else [list(x) for x in h["r"]], "p": mete(sitio(h["p"]), np.uint16)})
        for k, z in mapas.items(): dato[k] = {"medio": self.frentes[k][1], "n": len(z), "z": mete(np.where(z < -5, -9999, np.rint(z * 1e4)), np.int16)}
        carpeta.mkdir(parents=True, exist_ok=True); (carpeta / f"{self.nombre}.bin").write_bytes(b"".join(trozos)); (carpeta / f"{self.nombre}.json").write_text(json.dumps(dato, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
        return {"puntos": sum(len(s[0]) for s in sale), "piezas": len(sale), "costuras": len(dato["costuras"]), "hebras": len(self.pelos), "bytes": pos}
