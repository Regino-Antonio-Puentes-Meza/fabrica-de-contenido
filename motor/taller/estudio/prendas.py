"""Prendas y accesorios que no están en las piezas CC0, hechos sobre el cuerpo de la ficha: vestidos, túnicas y togas (la misma costura, con otro
largo, manga, escote, vuelo y cierre), y un reloj. Nacen con los huesos de persona.py; el esqueleto les pasa los pesos a Rigify como a la demás ropa."""
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from comun import arbol, coords, malla, suave

HUESOS_TORSO = {"pelvis", "spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r", "upperarm_l", "upperarm_r", "neck_01"}


def pesos_de(o):
    """{hueso: peso por vértice} de una malla."""
    n = {g.index: g.name for g in o.vertex_groups}; W = {}
    for v in o.data.vertices:
        for g in v.groups: W.setdefault(n[g.group], np.zeros(len(o.data.vertices)))[v.index] = g.weight
    return W


def cose(o, W, rig):
    for n, w in W.items():
        g = o.vertex_groups.new(name=n)
        for i in np.nonzero(w > 1e-3)[0]: g.add([int(i)], float(w[i]), "REPLACE")
    o.parent = rig; o.modifiers.new("Armature", "ARMATURE").object = rig


def _contorno(q, an, centro):
    """Lo que sobresale un corte del cuerpo en cada dirección (su envolvente convexa, vista desde el centro)."""
    d = np.stack([np.cos(an), np.sin(an)], 1); s = (q - centro) @ d.T; h = s.max(axis=0); M = len(an); r = np.empty(M)
    for i in range(M): c = np.cos(an - an[i]); u = c > 0.05; r[i] = (h[u] / c[u]).min()
    return r


def vestido(rig, piel, col, mats, largo=0.5, manga=0.52, escote=0.30, vuelo=1.0, cierre="lazo"):
    """Cuerpo pegado con escote en pico, manga, falda con vuelo, y un lazo a un lado o un cinturón. `largo`: 0, medio muslo; 0,5, la rodilla; 1, el
    tobillo. `manga`: 1, el codo; 1,9, la muñeca. `mats`: la tela, y la del lazo o el cinturón. Devuelve la prenda y qué piel tapa."""
    B = {b.name: (np.array(b.head_local), np.array(b.tail_local)) for b in rig.data.bones}; p = coords(piel.data.vertices); W = pesos_de(piel); N = np.empty(len(p) * 3); piel.data.vertices.foreach_get("normal", N); N = N.reshape(-1, 3)
    cad, cin, hom = B["thigh_l"][0][2], B["spine_02"][0][2] + 0.035, B["upperarm_l"][0][2]; H = hom - cad; tor = sum(W.get(n, 0) for n in HUESOS_TORSO | ({"lowerarm_l", "lowerarm_r"} if manga > 0.95 else set())) > 0.5; brazo = np.zeros(len(p))
    for s in "lr": a, b = B["upperarm_" + s]; e = b - a; t = (p - a) @ e / (e @ e); a2, b2 = B["lowerarm_" + s]; e2 = b2 - a2; t = np.where((t > 0.97) & (manga > 0.95), 1 + np.maximum(0, (p - a2) @ e2 / (e2 @ e2)), t); brazo = np.maximum(brazo, np.where(W.get("upperarm_" + s, np.zeros(len(p))) + W.get("lowerarm_" + s, np.zeros(len(p))) > 0.5, t, 0)); tor |= W.get("lowerarm_" + s, np.zeros(len(p))) > 0.9
    cue = B["neck_01"][0]; dentro = tor & (brazo < manga) & (p[:, 2] > cin - 0.03) & (p[:, 2] < cue[2] + 0.02); frente = p[:, 1] < cue[1] + 0.005; pico = hom - escote * H
    alto = p[(np.abs(np.abs(p[:, 0]) - 0.075) < 0.008) & tor & (p[:, 2] < cue[2] + 0.03), 2].max() - pico; cae = max(1.75, alto / 0.075); ancho = max(0.052, alto / cae)      # en lo alto del hombro, el pico de delante y el escote de detrás llegan al mismo sitio
    dentro &= ~(frente & (p[:, 2] > pico + np.abs(p[:, 0]) * cae)) & ~(np.linalg.norm((p - cue) * [0.052 / ancho, 1, 0.55], axis=1) < 0.052)
    fs = [tuple(f.vertices) for f in piel.data.polygons if all(dentro[i] for i in f.vertices)]; ix = np.unique(np.concatenate([np.array(f) for f in fs])); pos = {int(v): i for i, v in enumerate(ix)}; fs = [tuple(pos[v] for v in f) for f in fs]
    ar = np.array(list({tuple(sorted((f[i], f[(i + 1) % len(f)]))) for f in fs for i in range(len(f))})); n = np.maximum(1, np.bincount(ar.ravel(), minlength=len(ix))); borde = np.zeros(len(ix), bool); cu = {}
    for f in fs:
        for i in range(len(f)): e = tuple(sorted((f[i], f[(i + 1) % len(f)]))); cu[e] = cu.get(e, 0) + 1
    borde[[v for e, c in cu.items() if c == 1 for v in e]] = True; lib = ~borde; br = np.array([[a, b] for (a, b), c in cu.items() if c == 1])
    es = p[ix][borde & (brazo[ix] < 0.7 * manga) & (p[ix][:, 2] > cin + 0.03)]; pega = np.concatenate([suave(0.030, 0.0, np.linalg.norm(x[:, None] - es[None], axis=2).min(axis=1)) for x in np.array_split(p[ix], 1 + len(ix) // 500)]); q = p[ix] + N[ix] * (0.007 - 0.0045 * pega)[:, None]      # el escote, pegado a la piel: si no, se le vería el hueco por dentro
    for _ in range(6): m = np.stack([np.bincount(ar[:, 0], q[ar[:, 1], k], len(q)) + np.bincount(ar[:, 1], q[ar[:, 0], k], len(q)) for k in range(3)], 1) / n[:, None]; q[lib] += 0.5 * (m - q)[lib]
    nb = np.maximum(1, np.bincount(br.ravel(), minlength=len(q)))                                 # el borde (escote y mangas), alisado a lo largo: sin dientes de sierra
    for _ in range(14): m = np.stack([np.bincount(br[:, 0], q[br[:, 1], k], len(q)) + np.bincount(br[:, 1], q[br[:, 0], k], len(q)) for k in range(3)], 1) / nb[:, None]; q[borde] += 0.5 * (m - q)[borde]
    T = arbol(piel)
    for i in np.nonzero(pega > 0.05)[0]: c, nn, _, d = T.find_nearest(Vector(q[i])); h = (Vector(q[i]) - c).dot(nn); q[i] = c + nn * (0.0025 if borde[i] else max(h, 0.0025))      # al alisarlo, el borde se despega o se mete en la piel
    q += N[ix] * (0.003 - 0.0022 * pega + 0.010 * suave(0.05, manga, brazo[ix]))[:, None]; Wc = {k: w[ix] for k, w in W.items() if w[ix].max() > 0.01}
    # la falda: cada corte, la envolvente de las caderas o de las dos piernas; hacia abajo nunca se estrecha, y con pliegues
    zk, zt = B["calf_l"][0][2], B["foot_l"][0][2]; zf = float(np.interp(largo, [0, 0.5, 1], [cad - 0.5 * (cad - zk), zk + 0.02, zt + 0.03])); M, F = 120, int(np.clip(round(34 * (cin - zf) / (cin - zk - 0.02)), 26, 64)); an = np.linspace(0, 2 * np.pi, M, endpoint=False); zc = cin + 0.012; vuelo = vuelo * float(np.clip((cad - zf) / (cad - zk - 0.02), 0.7, 1.7)); zs = np.linspace(zc, zf, F); cen = np.array([0.0, B["pelvis"][0][1]]); cuerpo = sum(W.get(h, 0) for h in ("pelvis", "spine_01", "spine_02", "spine_03", "thigh_l", "thigh_r", "calf_l", "calf_r")) > 0.5;      # ni brazos ni dedos: cuelgan a la altura de la cadera
    r = np.zeros((F, M))
    for i, z in enumerate(zs):
        c = p[cuerpo & (np.abs(p[:, 2] - z) < 0.014)][:, :2]; r[i] = _contorno(c, an, cen) + 0.010
    bajo = np.argmax(r.mean(axis=1) >= r.mean(axis=1).max() - 1e-9)
    for i in range(1, F): r[i] = np.maximum(r[i], r[i - 1] * (1.0 if zs[i] < cad + 0.06 else 0.0))
    for _ in range(4): r[1:-1] = (r[:-2] + 2 * r[1:-1] + r[2:]) / 4
    v = np.clip((zc - zs) / (zc - zf), 0, 1)[:, None]; az = np.random.default_rng(2); fase = np.cumsum(az.uniform(0.6, 1.4, M)); fase = fase / fase[-1] * 2 * np.pi * 15; r = r + vuelo * 0.030 * v ** 1.6 + vuelo * v ** 1.3 * 0.011 * np.sin(fase)[None] + 0.004 * np.sin(np.pi * v) * np.sin(3 * an + 9 * v); x = cen[0] + r * np.cos(an); y = cen[1] + r * np.sin(an); Z = np.repeat(zs[:, None], M, 1) + 0.006 * np.sin(an * 2 + 1) * v ** 3
    fal = np.stack([x, y, Z], -1).reshape(-1, 3); b0 = len(q); ff = [(b0 + i * M + (j + 1) % M, b0 + i * M + j, b0 + (i + 1) * M + j, b0 + (i + 1) * M + (j + 1) % M) for i in range(F - 1) for j in range(M)]
    lad = suave(-0.10, 0.10, fal[:, 0]); mus = suave(cad + 0.05, cad - 0.12, fal[:, 2]) * 0.94; pan = suave(zk + 0.05, zk - 0.16, fal[:, 2]) * 0.7; Wf = {"pelvis": (1 - mus) * suave(cin + 0.03, cin - 0.10, fal[:, 2]), "spine_01": (1 - mus) * (1 - suave(cin + 0.03, cin - 0.10, fal[:, 2])), "thigh_l": mus * lad * (1 - pan), "thigh_r": mus * (1 - lad) * (1 - pan), "calf_l": mus * lad * pan, "calf_r": mus * (1 - lad) * pan}      # por debajo de la rodilla, también con la pantorrilla
    vs = np.concatenate([q, fal]); W2 = {k: np.concatenate([Wc.get(k, np.zeros(len(q))), Wf.get(k, np.zeros(len(fal)))]) for k in {*Wc, *Wf}}
    # la cinta y el lazo
    def tira(c, d, ancho, grueso):                    # una cinta a lo largo de los puntos `c`, ancha hacia `d`
        c = np.array(c, float); t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); d = np.array(d, float) - t * np.sum(t * d, axis=1, keepdims=True); d /= np.linalg.norm(d, axis=1, keepdims=True); g = np.cross(t, d); vs, fs = [], []; a = np.broadcast_to(ancho, len(c))[:, None]
        for i in range(len(c)): vs += [c[i] + d[i] * a[i] * w + g[i] * h for w, h in ((-1, 0), (-0.9, grueso), (0, grueso * 1.3), (0.9, grueso), (1, 0), (0.9, -grueso), (0, -grueso * 1.3), (-0.9, -grueso))]
        return vs, [(i * 8 + j, i * 8 + (j + 1) % 8, (i + 1) * 8 + (j + 1) % 8, (i + 1) * 8 + j) for i in range(len(c) - 1) for j in range(8)]
    c0 = p[cuerpo & (np.abs(p[:, 2] - cin) < 0.014)][:, :2]; rc = _contorno(c0, an, cen) + 0.021; an2 = np.r_[an, 2 * np.pi]; cin3 = np.stack([cen[0] + np.r_[rc, rc[0]] * np.cos(an2), cen[1] + np.r_[rc, rc[0]] * np.sin(an2), np.full(M + 1, cin)], 1); piezas = [tira(cin3, np.tile([0, 0, 1.0], (M + 1, 1)), 0.022, 0.003)] if cierre != "nada" else []; lazo = cierre == "lazo"
    a = np.radians(-62); jr = np.interp(a % (2 * np.pi), an, rc) + 0.008; nu = np.array([cen[0] + jr * np.cos(a), cen[1] + jr * np.sin(a), cin]); f = np.array([np.cos(a), np.sin(a), 0]); l = np.array([-np.sin(a), np.cos(a), 0]); t = np.linspace(0, 1, 18)[:, None]
    for s in (-1, 1) if lazo else (): s3 = np.sin(np.pi * t); piezas.append(tira(nu + l * s * 0.052 * np.sin(np.pi * t) + np.array([0, 0, 0.020]) * np.sin(2 * np.pi * t) + f * (0.006 + 0.012 * s3) + np.array([0, 0, -0.008]) * s3, np.tile([0, 0, 1.0], (18, 1)) + f * 0.4, (0.010 + 0.011 * s3[:, 0]), 0.0016))
    for s, L in ((-0.6, 0.20), (0.9, 0.25)) if lazo else (): piezas.append(tira(nu + l * s * 0.030 * t ** 0.7 + np.array([0, 0, -L]) * t + f * (0.010 + 0.040 * t ** 0.8 + 0.006 * np.sin(7 * t + s)), np.tile(l, (18, 1)), 0.012 + 0.009 * t[:, 0], 0.0016))
    if lazo: piezas.append(tira(nu + f * 0.012 + np.array([0, 0, 1.0]) * (0.014 * np.linspace(-1, 1, 9)[:, None]) + f * 0.006 * np.cos(np.linspace(-1.5, 1.5, 9))[:, None], np.tile(l, (9, 1)), 0.012, 0.005))
    caras = fs + ff; ix_mat = [0] * len(caras)
    for v2, f2 in piezas:
        b = len(vs); vs = np.concatenate([vs, v2]); caras += [tuple(b + i for i in f) for f in f2]; ix_mat += [1] * len(f2)
        for k in W2: W2[k] = np.concatenate([W2[k], np.full(len(v2), {"spine_01": 0.6, "pelvis": 0.4}.get(k, 0.0))])
    o = malla("Vestido", vs, caras, col, mats=mats, ix=ix_mat); o["nudo"] = [float(x) for x in nu]; o["bajo"] = float(zf); suma = sum(W2.values()); cose(o, {k: w / np.maximum(1e-6, suma) for k, w in W2.items()}, rig); g = o.modifiers.new("Tela", "SOLIDIFY"); g.thickness = 0.003; g.offset = 1; s = o.modifiers.new("Suave", "SUBSURF"); s.levels, s.render_levels = 1, 1
    capa = o.data.color_attributes.new(name="Color", type="FLOAT_COLOR", domain="POINT"); capa.data.foreach_set("color", np.tile([1.0, 0, 0, 1], len(vs)))
    # la piel de debajo no se ve: fuera al renderizar (no se borra)
    tapa = (tor & (brazo < manga - (0.28 if manga > 0.95 else 0.14)) & (p[:, 2] < pico - 0.02) & (p[:, 2] > cad)) | ((p[:, 2] < cad) & (p[:, 2] > zf + 0.05) & cuerpo)      # los muslos, hasta casi el bajo: al andar atravesarían la tela
    return o, np.nonzero(tapa)[0]


def reloj(rig, piel, col, lado, mats):
    """Reloj de esfera redonda en la muñeca: correa ajustada al antebrazo y caja por fuera."""
    b = rig.data.bones["lowerarm_" + lado]; a, c = np.array(b.head_local), np.array(b.tail_local); e = (c - a) / np.linalg.norm(c - a); o = a + (c - a) * 0.90; p = coords(piel.data.vertices); W = pesos_de(piel); w = W["lowerarm_" + lado] + W["hand_" + lado] > 0.6; t = (p - o) @ e; q = p[w & (np.abs(t) < 0.012)] - o; q = q - (q @ e)[:, None] * e
    h = rig.data.bones; f = np.array(h["middle_01_" + lado].head_local) - np.array(h["hand_" + lado].head_local); d = np.array(h["index_01_" + lado].head_local) - np.array(h["pinky_01_" + lado].head_local); n = np.cross(d, f); n /= np.linalg.norm(n); punta = np.array(h["middle_03_" + lado].tail_local) - np.array(h["middle_01_" + lado].head_local); n = -n if n @ punta > 0 else n; u = n - e * (n @ e); u /= np.linalg.norm(u); v = np.cross(e, u)      # u, el dorso de la mano
    M = 40; an = np.linspace(0, 2 * np.pi, M, endpoint=False); r = _contorno(np.stack([q @ u, q @ v], 1), an, np.zeros(2)) + 0.0018; D = np.cos(an)[:, None] * u + np.sin(an)[:, None] * v; an3 = 0.0085; vs, fs, ix = [], [], []
    for s, g in ((-1, 0), (-1, 0.0022), (0, 0.0030), (1, 0.0022), (1, 0)): vs += list(o + D * (r + g)[:, None] + e * s * an3)
    fs += [(i * M + j, i * M + (j + 1) % M, (i + 1) * M + (j + 1) % M, (i + 1) * M + j) for i in range(4) for j in range(M)]; ix += [0] * len(fs); cj = o + u * (r[0] - 0.001); R = 0.0155; pe = [(R * 0.9, 0), (R, 0.002), (R, 0.0065), (R * 0.93, 0.0082), (R * 0.86, 0.0082), (R * 0.84, 0.0072), (0.0001, 0.0074)]
    b0 = len(vs)
    for a1, z in pe: vs += [cj + u * z + a1 * (np.cos(x) * e + np.sin(x) * v) for x in an]
    k = [(b0 + i * M + j, b0 + i * M + (j + 1) % M, b0 + (i + 1) * M + (j + 1) % M, b0 + (i + 1) * M + j) for i in range(len(pe) - 1) for j in range(M)]; fs += k; ix += [1] * (5 * M) + [2] * M; x = malla("reloj", vs, fs, col, mats=mats, ix=ix); cose(x, {"lowerarm_" + lado: np.ones(len(vs))}, rig); return x


def borde_gorra(p, cara):
    """A qué altura queda el borde de una gorra alrededor de la cabeza: a media frente, por encima de las orejas y bajo por detrás."""
    return cara.ojos[0][2] + cara.k * np.interp(cara.alrededor(p), [0, 60, 100, 180], [0.051, 0.043, 0.030, 0.008])


def gorra(rig, piel, col, cara, mat):
    """Una gorra de visera a la medida de esta cabeza: el casco sigue el cráneo con sitio para el pelo, seis gajos con su costura, el botón y la visera curva."""
    A = arbol(piel); k = cara.k; e = cara.ojos[0]; cy = e[1] + 0.052 * k; c = np.array([0, cy, e[2] + 0.030 * k]); M, R = 72, 13; an = np.linspace(0, 2 * np.pi, M, endpoint=False); d = np.stack([np.sin(an), -np.cos(an), np.zeros(M)], 1); zb = borde_gorra(np.array([0, cy, 0]) + d, cara)
    def lejos(o, v): q = A.ray_cast(Vector(o), Vector(v))[0]; return np.linalg.norm(np.array(q) - o) if q else 0.085 * k
    alisa = lambda r: (np.roll(r, 2, -1) + 2 * np.roll(r, 1, -1) + 3 * r + 2 * np.roll(r, -1, -1) + np.roll(r, -2, -1)) / 9; r0 = alisa(alisa(np.array([lejos(np.array([0, cy, z]), v) for z, v in zip(zb, d)]))) + 0.0085 * k; f0 = np.arctan2(zb - c[2], r0); vs, fs = [], []
    costura = sum(np.exp(-(((an - x + np.pi) % (2 * np.pi) - np.pi) / 0.05) ** 2) for x in np.arange(6) * np.pi / 3)
    for i in range(R):
        t = i / R; f = f0 + (np.pi / 2 - f0) * t; v = d * np.cos(f)[:, None] + np.stack([0 * f, 0 * f, np.sin(f)], 1); r = alisa(np.array([lejos(c, x) for x in v])) + k * (0.0085 + 0.007 * np.sin(f) + 0.007 * np.exp(-((f - 0.95) / 0.42) ** 2) * np.maximum(0, np.cos(an)) ** 2) - 0.0011 * k * costura * (t > 0.05)
        vs += list(c + v * (r0 / np.cos(f0) if i == 0 else r)[:, None])
    vs.append(c + [0, 0, lejos(c, np.array([0, 0, 1.0])) + 0.0135 * k]); alto = len(vs) - 1; fs = [(i * M + j, i * M + (j + 1) % M, (i + 1) * M + (j + 1) % M, (i + 1) * M + j) for i in range(R - 1) for j in range(M)] + [((R - 1) * M + j, (R - 1) * M + (j + 1) % M, alto) for j in range(M)]
    # el botón de arriba
    B = 12; b0 = len(vs); bo = np.linspace(0, 2 * np.pi, B, endpoint=False); vs += [vs[alto] + np.array([q * np.cos(x), q * np.sin(x), z]) * k for q, z in ((0.0075, -0.001), (0.0070, 0.0028), (0.0040, 0.0042)) for x in bo] + [vs[alto] + np.array([0, 0, 0.0045 * k])]; fs += [(b0 + i * B + j, b0 + i * B + (j + 1) % B, b0 + (i + 1) * B + (j + 1) % B, b0 + (i + 1) * B + j) for i in range(2) for j in range(B)] + [(b0 + 2 * B + j, b0 + 2 * B + (j + 1) % B, b0 + 3 * B) for j in range(B)]
    # la visera
    U, T = 25, 8; v0 = len(vs); u = np.linspace(-1, 1, U); borde = np.stack([np.interp(np.radians(56) * u, np.r_[an[M // 2:] - 2 * np.pi, an[:M // 2]], np.r_[np.array(vs[:M])[M // 2:, x], np.array(vs[:M])[:M // 2, x]]) for x in range(3)], 1); largo = 0.072 * k * np.clip(1 - u ** 2, 0, 1) ** 0.42
    for i in range(T): t = i / (T - 1); vs += list(borde + np.stack([0.05 * borde[:, 0] * t, -largo * t - 0.001 * k * (i == 0) + 0.004 * k * (i == 0), 0.0025 * k + k * (0.004 * (1 - u ** 2) * np.sin(np.pi * t / 2) - (0.005 + 0.016 * u ** 2) * t - 0.007 * t * t)], 1))
    fs += [(v0 + i * U + j, v0 + (i + 1) * U + j, v0 + (i + 1) * U + j + 1, v0 + i * U + j + 1) for i in range(T - 1) for j in range(U - 1)]
    x = malla("gorra", vs, fs, col, mats=[mat]); cose(x, {"head": np.ones(len(vs))}, rig); s = x.modifiers.new("Grosor", "SOLIDIFY"); s.thickness = 0.0020 * k; s.offset = -1; return x


def _cuello(cue, camisa, piel, k):
    """El cuello de un polo: la tirilla sube desde el escote de la camiseta y se dobla hacia fuera; la hoja cae y se apoya en la tela, con sus dos picos por delante.
    Devuelve los puntos, las caras y de qué son (0, la tela; 2, el ribete del borde)."""
    p = coords(camisa.data.vertices); cu = {}; A, P = arbol(camisa), arbol(piel)
    for f in camisa.data.polygons:
        for e in f.edge_keys: cu[e] = cu.get(e, 0) + 1
    b = p[sorted({v for e, c in cu.items() if c == 1 for v in e})]; b = b[(b[:, 2] > cue[2] - 0.05 * k) & (np.hypot(b[:, 0], b[:, 1] - cue[1]) < 0.115 * k)]; an = np.degrees(np.arctan2(b[:, 0], b[:, 1] - cue[1])); o = np.argsort(an); an, b = an[o], b[o]; M = 73; th = np.linspace(-173, 173, M); a = np.abs(th)
    base = np.stack([np.interp(th, np.r_[an - 360, an, an + 360], np.tile(b[:, i], 3)) for i in range(3)], 1); fu = np.stack([np.sin(np.radians(th)), np.cos(np.radians(th)), 0 * th], 1); arriba = np.array([0, 0, 1.0])
    def alisa(q, v):
        for _ in range(v): q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
        return q
    def aparta(q, T, h):                                        # fuera de esa superficie, al menos `h`
        for i in range(M):
            c, n, _, d = T.find_nearest(Vector(q[i]))
            if (Vector(q[i]) - c).dot(n) < h: q[i] = c + n * h
        return q
    base = alisa(base, 6); alto = np.interp(a, [0, 90, 140, 173], [0.031, 0.027, 0.018, 0.009]) * k; largo = np.interp(a, [0, 90, 130, 160, 173], [0.047, 0.048, 0.054, 0.066, 0.069]) * k; f = suave(125, 172, a)[:, None]; baja = fu * 0.85 * (1 - f) + np.sign(th)[:, None] * np.array([0.62, 0, 0]) * f - arriba * (0.62 + 0.38 * f); baja /= np.linalg.norm(baja, axis=1, keepdims=True)
    tirilla = [alisa(aparta(base + arriba * (alto * t)[:, None] - fu * (0.10 * alto * t + 0.001 * k)[:, None] - arriba * 0.006 * k * (t == 0), P, 0.0035 * k), 3) for t in (0, 0.35, 0.7, 1.0)]; q = tirilla[-1] + fu * 0.0045 * k; ts = np.array([0, 0.10, 0.22, 0.36, 0.50, 0.64, 0.78, 0.88, 0.94, 1.0]); hoja, bajo = [], []
    for i, t in enumerate(ts):
        q = q + baja * (largo * (t - (ts[i - 1] if i else 0)))[:, None]; h = np.maximum(0.0042 * k, alto * (1 - t / 0.42)); q = aparta(q, P, 0.007 * k); nn = np.empty((M, 3))
        for j in range(M):
            c, n, _, d = A.find_nearest(Vector(q[j])); nn[j] = n; d = (Vector(q[j]) - c).dot(n)
            if d < 0.0042 * k or d > h[j]: q[j] = c + n * min(max(d, 0.0042 * k), h[j])
        q = alisa(q, 2); hoja.append(q.copy()); bajo.append(q - nn * 0.0017 * k)
    an = [*tirilla, tirilla[-1] + fu * 0.0018 * k + arriba * 0.0022 * k, *hoja, *bajo[::-1]]; T = len(tirilla) + 1; H = len(hoja); fs = [(i * M + j, i * M + j + 1, (i + 1) * M + j + 1, (i + 1) * M + j) for i in range(len(an) - 1) for j in range(M - 1)]; ix = [2 if i == T + H - 3 else 0 for i in range(len(an) - 1) for _ in range(M - 1)]
    for j in (0, M - 1): x = [((T + i) * M + j, (T + i + 1) * M + j, (T + 2 * H - 2 - i) * M + j, (T + 2 * H - 1 - i) * M + j) for i in range(H - 1)]; fs += [y if j else y[::-1] for y in x]; ix += [2 if i == H - 3 else 0 for i in range(H - 1)]
    return np.concatenate(an), fs, ix


def botonadura(cue, camisa, col, mat, boton, n=3, largo=0.125, ancho=0.0135, polo=None):
    """La tira con botones de una camiseta de cuello panadero (`cue`: dónde está el cuello): baja desde el cuello por delante, pegada a la tela y con sus mismos pesos. Con `polo` (la piel, su escala y la tela del ribete), también el cuello doblado."""
    A = BVHTree.FromPolygons([v.co for v in camisa.data.vertices], [tuple(f.vertices) for f in camisa.data.polygons]); p = coords(camisa.data.vertices); y0 = p[:, 1].min() - 0.3; yc, cue = cue[1], cue[2]; toca = lambda x, z: A.ray_cast(Vector((x, y0, z)), Vector((0, 1, 0)))
    arriba = next(z for z in np.arange(cue + 0.08, cue - 0.2, -0.002) if (q := toca(0, z)[0]) is not None and q.y < yc - 0.02); K, M = 26, 7; vs, fs = [], []
    for i in range(K + 1):
        z = arriba - 0.002 - largo * i / K
        for j in range(M): x = ancho * (2 * j / (M - 1) - 1); q = toca(x, z)[0]; vs.append((x, (q.y if q else 0) - (0.0004 if j in (0, M - 1) else 0.0026), z))
    fs = [(i * M + j, i * M + j + 1, (i + 1) * M + j + 1, (i + 1) * M + j) for i in range(K) for j in range(M - 1)]; ix = [0] * len(fs); B = 14; an = np.linspace(0, 2 * np.pi, B, endpoint=False)
    for t in np.linspace(0.10, 0.80, n):
        z = arriba - largo * t; y = toca(0, z)[0].y; b0 = len(vs)
        for ra, d in ((0.0052, 0.0024), (0.0054, 0.0044), (0.0044, 0.0052), (0.0030, 0.0044), (0.0001, 0.0044)): vs += [(ra * np.cos(a), y - d, z + ra * np.sin(a)) for a in an]
        k = [(b0 + i * B + j, b0 + i * B + (j + 1) % B, b0 + (i + 1) * B + (j + 1) % B, b0 + (i + 1) * B + j) for i in range(4) for j in range(B)]; fs += k; ix += [1] * len(k)
    if polo: v2, f2, i2 = _cuello((0, yc, cue), camisa, *polo[:2]); b0 = len(vs); vs = [*vs, *v2]; fs += [tuple(b0 + i for i in f) for f in f2]; ix += i2
    o = malla("Botonadura", np.array(vs), fs, col, mats=[mat, boton, *(polo[2:] if polo else ())], ix=ix); W = pesos_de(camisa); D = np.array([np.argmin(((p - v) ** 2).sum(1)) for v in np.array(vs)]); cose(o, {n: w[D] for n, w in W.items()}, camisa.parent); return o
