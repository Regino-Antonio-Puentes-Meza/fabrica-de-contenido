"""    python panel/pruebas/prueba_melena.py

El pelo suelto del «3D realista» (motor/taller/estudio/melena.py y retoques.suelto, sin Blender): con la cabeza derecha y quieta no se mueve; al
agacharse cuelga a plomo y se reparte por los dos lados del cuello, sin meterse en el cuerpo ni quedarse un trozo suelto en la espalda; al volver
la cabeza deprisa llega después, y se para; ni se estira ni salta de un fotograma a otro; a quien se tumba se le queda encima del suelo; un corte
no le da un latigazo; lo que se queda de pie o recogido no cuelga; y la misma escena da siempre lo mismo. Y las cejas de las primeras fichas, en su sitio."""
import json
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
try:
    import numpy as np
except ImportError:
    print("SIN NUMPY: no se puede probar (viene con Blender; aquí, python3-numpy)")
    sys.exit(0)

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "motor" / "taller" / "estudio"))
import bpy_falso  # noqa: E402

bpy_falso.pon()
import melena as ME  # noqa: E402
import retoques as RE  # noqa: E402

fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


# Una melena de juguete en una cabeza de persona mayor: sale del cráneo, baja pegada hasta la oreja y de ahí cae por detrás y por los lados hasta media espalda
CRANEO, RADIOS, NUCA = np.array([0, -0.02, 1.64]), np.array([0.078, 0.096, 0.115]), np.array([0, 0.03, 1.50])
MED = {"nuca": NUCA, "craneo": CRANEO, "radios": RADIOS + 0.004, "cuello": 0.050, "tronco": [0.18, 0.12, 0.0], "talla": 1.0}


def melena(pelos=900, largo=0.42, puntos=44, riza=0.004):
    az = np.random.default_rng(3); a = np.radians(az.uniform(-135, 135, pelos)); b = np.radians(np.where(np.abs(a) < 1.2, az.uniform(-40, 80, pelos), az.uniform(8, 80, pelos))); p = []      # alrededor de la cabeza (0, detrás), menos la cara
    for i in range(pelos):
        d = np.array([np.sin(a[i]), np.cos(a[i])]); baja = np.radians(np.linspace(np.degrees(b[i]), min(-12, np.degrees(b[i]) - 3), 16)); arriba = np.c_[d[0] * np.cos(baja) * (RADIOS[0] + 0.007), d[1] * np.cos(baja) * (RADIOS[1] + 0.007), np.sin(baja) * (RADIOS[2] + 0.007)] + CRANEO; arriba[0] = CRANEO + (arriba[0] - CRANEO) * 0.94
        z = np.linspace(0, largo, puntos - 15)[1:]; cae = arriba[-1] + np.c_[riza * np.sin(40 * z + i), riza * np.cos(40 * z + i), -z]; s = 1 if d[1] > -0.35 else -1      # por detrás o por delante del hombro, como la deja un peine
        for q in cae:
            while ME._tronco(q, MED)[0] < 0.004 + 0.02 * (i % 7) / 7: q[1] += s * 0.004
        p.append(np.r_[arriba, cae])
    return np.concatenate(p), np.arange(pelos + 1) * puntos


def gira(eje, g, centro):
    """Una matriz que gira alrededor de ese punto."""
    x, y, z = np.asarray(eje, float); c, s = np.cos(np.radians(g)), np.sin(np.radians(g)); K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); R = np.eye(3) + s * K + (1 - c) * K @ K; M = np.eye(4); M[:3, :3] = R; M[:3, 3] = np.asarray(centro) - R @ centro; return M


def cuerpo(n, tronco=lambda i: 0.0, cuello=lambda i: 0.0, vuelve=lambda i: 0.0, donde=lambda i: (0, 0, 0)):
    """La cabeza, el pecho y los brazos en `n` momentos. Grados que se echa delante el tronco, que baja la cabeza de más, y que la vuelve."""
    H, C, B = [], [], []; cadera = np.array([0, 0.0, 0.95])
    for i in range(n):
        T = np.eye(4); T[:3, 3] = donde(i); P = T @ gira((1, 0, 0), tronco(i), cadera); C.append(P); H.append(P @ gira((1, 0, 0), cuello(i), NUCA) @ gira((0, 0, 1), vuelve(i), NUCA)); br = np.array([[[s * x, 0.0, z] for x, z in ((0.17, 1.42), (0.24, 1.14), (0.24, 0.88))] for s in (1, -1)]); B.append(br @ P[:3, :3].T + P[:3, 3])
    return np.array(H), np.array(C), np.array(B)


def corre(m, q, **mas):
    D = ME.cae(m, *q, MED, **mas); return D, np.stack([ME.a_plomo(m, q[0][i]) + D[i] @ q[0][i][:3, :3].T for i in range(len(D))])


def hondo(X, C):
    """Lo que se mete en el tronco, en metros, el punto que más, en cada momento."""
    r = []
    for x, c in zip(X, C): R, t = ME._al_reves(c); r.append(max(0.0, -float(ME._tronco(x @ R.T + t, MED)[0][:, 1:].min())))
    return np.array(r)


estira = lambda X, m: float((np.linalg.norm(np.diff(X, axis=2), axis=-1) / np.linalg.norm(np.diff(m.R, axis=1), axis=-1)).max())
tirones = lambda X: np.linalg.norm(np.diff(X, 2, axis=0), axis=-1) / ME.PASO ** 2
suave = lambda a, b, v: float(ME.suave(a, b, v))

print("== qué cuelga, y sus mechas")
p, de = melena(); k, s, c, ce, ra = RE.suelto(p, de)
comprueba("una melena cuelga casi entera, y desde la altura de la oreja", (c > 0.6).mean() > 0.95 and abs(float(np.median(p[de[:-1] + k][:, 2])) - (CRANEO[2] - 0.25 * RADIOS[2])) < 0.03, (round(float((c > 0.6).mean()), 2), round(float(np.median(p[de[:-1] + k][:, 2])), 3)))
comprueba("y de sus raíces se saca el cráneo", np.abs(ce - CRANEO).max() < 0.02 and np.abs(ra / RADIOS - 1).max() < 0.2, (ce.round(3), ra.round(3)))
corto = p.copy(); corto = np.concatenate([corto[a:a + 9] for a in de[:-1]]); comprueba("un corte corto, no", (RE.suelto(corto, np.arange(len(de)) * 9)[2] > 0.3).mean() < 0.04)
pie = np.concatenate([np.linspace(CRANEO + (q - CRANEO) * 0.95, CRANEO + (q - CRANEO) * 1.9, 20) for q in p[de[:-1]]]); comprueba("ni lo que se queda de pie, como un afro", (RE.suelto(pie, np.arange(len(de)) * 20)[2] > 0.3).mean() < 0.12, round(float((RE.suelto(pie, np.arange(len(de)) * 20)[2] > 0.3).mean()), 3))
m = ME.mechas(p, de, k, s, c); Q, L = ME.repasa(p, de, s)
comprueba("cada pelo va con tres mechas, y entre las tres suman uno", m.R.shape[1:] == (ME.PUNTOS, 3) and np.allclose(m.pesa.sum(1), 1) and m.de.max() < len(m.R))
comprueba("las que tiene al lado: no se aparta de ellas ni tres dedos", np.percentile(np.linalg.norm(np.einsum("ij,ijkl->ikl", m.pesa, m.R[m.de]) - Q, axis=-1), 99) < 0.05, round(float(np.percentile(np.linalg.norm(np.einsum("ij,ijkl->ikl", m.pesa, m.R[m.de]) - Q, axis=-1), 99)), 3))
comprueba("empiezan donde el pelo deja de apoyarse: ahí no se separa de la cabeza", np.allclose(m.w[:, 0], 0) and (m.w[:, -1] > 0.5).all(), m.w[:, -1].min())

print("== derecha y quieta")
q = cuerpo(40); D, X = corre(m, q)
comprueba("no se mueve ni un pelo", np.abs(D).max() < 0.002, round(float(np.abs(D).max()), 4))

print("== se agacha a coger algo")
q = cuerpo(110, lambda i: 85 * suave(10, 34, i), lambda i: 20 * suave(10, 34, i)); D, X = corre(m, q); fin = X[-1]
comprueba("el pelo cuelga: las puntas, por debajo de donde sale", (fin[:, -1, 2] < fin[:, 0, 2] - 0.10).mean() > 0.9, round(float((fin[:, -1, 2] < fin[:, 0, 2] - 0.10).mean()), 2))
comprueba("y a plomo: de la mitad a la punta, casi derecho hacia abajo", np.median((fin[:, 4, 2] - fin[:, -1, 2]) / np.linalg.norm(fin[:, 4] - fin[:, -1], axis=1)) > 0.93, round(float(np.median((fin[:, 4, 2] - fin[:, -1, 2]) / np.linalg.norm(fin[:, 4] - fin[:, -1], axis=1))), 3))
h = hondo(X, q[1]); comprueba("no se mete en el cuerpo en todo el camino, ni al pasar de la espalda al frente", np.percentile(h, 95) < 0.012 and h.max() < 0.025, (round(float(np.percentile(h, 95)), 4), round(float(h.max()), 4)))
R, t = ME._al_reves(q[1][-1]); y = (fin @ R.T + t); detras = (y[:, -1, 1] > 0.10) & (y[:, -1, 2] < NUCA[2] - 0.05); comprueba("ningún trozo se queda solo en la espalda", detras.mean() < 0.03, round(float(detras.mean()), 3))
comprueba("se reparte por los dos lados del cuello", 0.25 < float((fin[:, -1, 0] > 0).mean()) < 0.75 and np.percentile(np.abs(fin[:, -1, 0]), 20) > 0.02, (round(float((fin[:, -1, 0] > 0).mean()), 2), round(float(np.percentile(np.abs(fin[:, -1, 0]), 20)), 3)))
comprueba("no se estira", estira(X, m) < 1.15, round(estira(X, m), 3))
comprueba("y no salta de un fotograma a otro", tirones(X).max() < 0.05 and np.percentile(tirones(X), 99) < 0.012, (round(float(tirones(X).max()), 3), round(float(np.percentile(tirones(X), 99)), 4)))
comprueba("quieta ya, el pelo también se queda quieto", np.linalg.norm(X[-1] - X[-4], axis=-1).max() < 0.004, round(float(np.linalg.norm(X[-1] - X[-4], axis=-1).max()), 4))
q2 = cuerpo(200, lambda i: 85 * (suave(10, 34, i) - suave(70, 100, i)), lambda i: 20 * (suave(10, 34, i) - suave(70, 100, i))); D2, X2 = corre(m, q2); comprueba("y al ponerse derecha vuelve a caer como la peinaron, casi toda", np.percentile(np.linalg.norm(D2[-1][:, -1], axis=-1), 60) < 0.05, str(np.percentile(np.linalg.norm(D2[-1][:, -1], axis=-1), [40, 60, 90]).round(3)))

print("== vuelve la cabeza deprisa")
q = cuerpo(90, vuelve=lambda i: 55 * suave(10, 14, i)); D, X = corre(m, q); lejos = np.linalg.norm(D[:, :, -1], axis=-1).mean(1); tiesa = np.stack([ME.a_plomo(m, H) for H in q[0]]); v = lambda X: np.linalg.norm(np.diff(X[:, :, -1], axis=0), axis=-1).mean(1)
comprueba("las puntas llegan después que la cabeza", lejos[14] > 0.03 and int(v(X).argmax()) >= int(v(tiesa).argmax()), (round(float(lejos[14]), 3), int(v(X).argmax()), int(v(tiesa).argmax())))
comprueba("y acaban parándose", v(X)[-3:].max() < 0.002, str(v(X)[-3:].round(4)))

print("== tumbada, un corte, y lo demás")
echada = cuerpo(40, lambda i: -90, donde=lambda i: (0, 0, -0.95 + 0.14)); D, X = corre(m, echada, suelo=[0.0] * 40); D0, X0 = corre(m, echada)
comprueba("a quien se tumba, el pelo se le queda encima del suelo", X[-1][:, 1:, 2].min() > -0.012 and X0[-1][:, 1:, 2].min() < -0.10, (round(float(X[-1][:, 1:, 2].min()), 3), round(float(X0[-1][:, 1:, 2].min()), 3)))
corta = cuerpo(60, donde=lambda i: (0, 0, 0) if i < 30 else (6, 3, 0)); D, X = corre(m, corta); comprueba("un corte a otro sitio no le da un latigazo", np.abs(D).max() < 0.004, round(float(np.abs(D).max()), 4))
comprueba("    y se sabe cuándo es", ME.saltos(corta[1], NUCA) == [30], ME.saltos(corta[1], NUCA))
tabla, otros = ME.entre(121, {30: True, 40: False}), [f for f in range(121) if f not in (59, 79)]
cae_en = (tabla[:, 0] * (1 - tabla[:, 2]) + tabla[:, 1] * tabla[:, 2]) * ME.PASO
comprueba("cada fotograma, entre los dos momentos que tiene al lado; y el de un corte, todo de uno o todo del otro", tabla.shape == (121, 3) and np.allclose(cae_en[otros], otros) and tabla[59].tolist() == [30, 30, 0] and tabla[79].tolist() == [39, 39, 0], str((tabla[59], tabla[79])))
corre_ = cuerpo(60, lambda i: 8, donde=lambda i: (0, -0.25 * i, 0.03 * np.sin(i))); D, X = corre(m, corre_); comprueba("corriendo a 3,7 m/s va con ella: ni se queda atrás ni sale volando", np.linalg.norm(D, axis=-1).max() < 0.30 and hondo(X, corre_[1]).max() < 0.02, (round(float(np.linalg.norm(D, axis=-1).max()), 3), round(float(hondo(X, corre_[1]).max()), 3)))
a = ME.cae(m, *q, MED); comprueba("la misma escena da siempre lo mismo", np.array_equal(a, ME.cae(ME.mechas(p, de, k, s, c), *q, MED)))
chica = dict(MED, nuca=NUCA * 0.7, craneo=CRANEO * 0.7, radios=(RADIOS + 0.004) * 0.7, cuello=0.035, tronco=[x * 0.7 for x in MED["tronco"]], talla=0.7); mc = ME.mechas(p * 0.7, de, k, s * 0.7, c); q = cuerpo(110, lambda i: 85 * suave(10, 34, i)); q = [np.array([np.block([[x[:3, :3], x[:3, 3:] * 0.7], [np.zeros((1, 3)), np.ones((1, 1))]]) for x in l]) for l in q[:2]] + [q[2] * 0.7]
D = ME.cae(mc, *q, chica); comprueba("y vale para un cuerpo de niña", np.isfinite(D).all() and np.linalg.norm(D, axis=-1).max() < 0.35, round(float(np.linalg.norm(D, axis=-1).max()), 3))

print("== las cejas")
az = np.random.default_rng(6); x = az.uniform(0.012, 0.044, 1200); z = 1.655 + 0.004 * np.sin((x - 0.012) / 0.032 * np.pi) - 0.004 * np.clip(1 - (x - 0.012) / 0.012, 0, 1) + az.uniform(-0.003, 0.003, 1200); cejas = np.concatenate([np.c_[s * x, -0.09 + 4 * x ** 2, z] for s in (1, -1)]); piel = lambda a, b: -0.09 + 4 * np.asarray(a) ** 2 + 0.2 * (np.asarray(b) - 1.655)
q = RE.baja_cejas(cejas, {"alto": 0.021, "largo": 0.030}, piel); dentro, fuera = np.abs(cejas[:, 0]) < 0.018, np.abs(cejas[:, 0]) > 0.036
comprueba("las de las dos primeras fichas, más bajas y con la punta de dentro menos caída", (q[fuera, 2] < cejas[fuera, 2]).all() and (cejas[:, 2] - q[:, 2])[dentro].mean() < (cejas[:, 2] - q[:, 2])[fuera].mean() and (cejas[:, 2] - q[:, 2]).max() < 0.012, (cejas[:, 2] - q[:, 2])[fuera].mean())
comprueba("por encima de la piel, las dos iguales y sin moverse de lado", np.allclose(q[:, 0], cejas[:, 0]) and np.allclose(q[:1200, 2], q[1200:, 2], atol=1e-3) and np.allclose(q[:, 1] - piel(q[:, 0], q[:, 2]), cejas[:, 1] - piel(cejas[:, 0], cejas[:, 2])))
with tempfile.TemporaryDirectory() as d:
    def ficha(nombre, **f): (Path(d) / f"{nombre}.json").write_text(json.dumps(f), encoding="utf-8"); return RE.ceja_de(Path(d) / f"{nombre}.blend")
    vieja = {"alto": 0.021, "largo": 0.03}; mujer = json.loads((Path(RE.__file__).parent / "fichas" / "ref_mujer.json").read_text(encoding="utf-8"))
    comprueba("solo a las antiguas: ni a un principal, ni a las que ya traen la nueva, ni a las dos fichas de partida tal cual", ficha("a", cuerpo={"age": 0.3}, ceja=vieja) == vieja and ficha("b", cuerpo={"age": 0.3}, ceja=vieja, maestro="key") is None and ficha("c", cuerpo={"age": 0.3}, ceja={**vieja, "dentro": 0.1}) is None and ficha("d", cuerpo=mujer["cuerpo"], rasgos=mujer.get("rasgos", {}), ceja=vieja) is None and RE.ceja_de(Path(d) / "nadie.blend") is None)

print()
print(f"FALLOS: {len(fallos)}: {fallos}" if fallos else "TODO BIEN")
sys.exit(1 if fallos else 0)
