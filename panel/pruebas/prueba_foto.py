"""    python panel/pruebas/prueba_foto.py

Un personaje a partir de una foto (panel/desde_foto.py): que la foto se limpia (sin EXIF, comentarios ni nada escondido detrás) y que lo que no es una foto
no pasa; que de lo que contesta Claude solo quedan los rasgos que conoce el taller, en su rango; que sin permiso no se lee; que se corrige con palabras y
comparando con el retrato, y se deshace; que lo que no sirve (nadie, varias personas, un menor, alguien público) no crea a nadie y dice por qué; y que la foto no
queda en ningún fichero, tampoco cuando algo falla. Con un Claude y un Blender de mentira: sin red, sin cupo y sin tarjeta."""
import base64
import hashlib
import json
import os
import random
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zlib
from pathlib import Path

ORIGEN = Path(__file__).resolve().parents[2]
sys.stdout.reconfigure(encoding="utf-8")
fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {str(detalle)[:600]}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


def falla(hace, *a) -> str:
    """Lo que dice el error de una llamada que tiene que fallar («» si no falla)."""
    try:
        hace(*a)
    except (ValueError, RuntimeError) as e:
        return str(e)
    return ""


T = Path(tempfile.mkdtemp(prefix="fabrica-foto-"))
R = T / "fabrica"
shutil.copytree(ORIGEN, R, ignore=shutil.ignore_patterns(".git", "videos", "node_modules", "datos", "__pycache__", "sonidos", "biblioteca"))
TMP = T / "tmp"
[(T / x).mkdir() for x in ("home", "datos", "piezas", "tmp")]
os.environ.update(NOCTURNO_DATOS=str(T / "datos"), HOME=str(T / "home"), USERPROFILE=str(T / "home"), FABRICA_SIN_MAQUINAS="1", FABRICA_CACHE=str(T / "cache"), PYTHONUTF8="1",
                  **dict.fromkeys(("TMPDIR", "TEMP", "TMP"), str(TMP)))
sys.path[:0] = [str(R / "panel"), str(R / "herramientas"), str(R / "panel" / "pruebas")]
import claude_pregunta_falso  # noqa: E402
import desde_foto as F  # noqa: E402

# -- una foto con todo lo que no tiene que salir de aquí. Lo pintado lleva un trozo único: es lo que se busca luego por todas partes
SECRETO = " ".join(("GPS", "4.60971", "-74.08175", "HECHA", "POR", "FULANO")).encode()      # a trozos: si no, la prueba se encuentra a sí misma
azar = random.Random(7)
buena = (ORIGEN / "motor" / "taller" / "estudio" / "fichas" / "key.jpg").read_bytes()
UNICO = bytes(azar.randrange(1, 255) for _ in range(96))
sitio = buena.index(b"\xff\xda") + 4000
buena = buena[:sitio] + UNICO + buena[sitio + 96:]
trozo = lambda que, d: bytes((0xFF, que)) + (len(d) + 2).to_bytes(2, "big") + d      # noqa: E731
FOTO = buena[:2] + trozo(0xE1, b"Exif\0\0" + SECRETO) + trozo(0xE2, b"ICC_PROFILE\0" + SECRETO) + trozo(0xFE, SECRETO) + buena[2:] + b"PK\x03\x04" + SECRETO


def png(ancho: int, alto: int, mas: bytes = b"") -> bytes:
    pieza = lambda t, d: len(d).to_bytes(4, "big") + t + d + zlib.crc32(t + d).to_bytes(4, "big")      # noqa: E731
    pinta = zlib.compress(b"".join(b"\0" + bytes((x * 3 + y) % 251 for x in range(ancho)) for y in range(alto)))
    return b"\x89PNG\r\n\x1a\n" + pieza(b"IHDR", ancho.to_bytes(4, "big") + alto.to_bytes(4, "big") + bytes((8, 0, 0, 0, 0))) + mas + pieza(b"IDAT", pinta) + pieza(b"IEND", b"")


def donde_queda(*que: bytes) -> list[str]:
    """Los ficheros de toda la instalación de prueba que llevan dentro alguno de esos bytes, tal cual o en base64."""
    busca = [x for q in que for x in (q, *(base64.b64encode(b"." * i + q)[4:-4] for i in range(3)))]

    def lleva(p: Path) -> bool:
        try:
            d = p.read_bytes()                                 # de una vez: leído a trozos, uno que se borra a medias parecería limpio
        except FileNotFoundError:                              # el panel sigue vivo y quita sus temporales (blender.espera-…): lo que ya no está no guarda la foto
            return False
        return any(b in d for b in busca)
    return [str(p.relative_to(T)) for p in T.rglob("*") if p.is_file() and lleva(p)]


panel = None
try:
    # -- la foto, limpia
    que, limpia = F.limpia(FOTO)
    comprueba("de un JPEG se va todo lo que no es la imagen: EXIF, perfil, comentario y lo de detrás", que == "image/jpeg" and SECRETO not in limpia and b"Exif" not in limpia
              and UNICO in limpia and limpia[-2:] == b"\xff\xd9", len(limpia))
    comprueba("y la imagen es la misma, sin volver a comprimir", F.limpia(limpia)[1] == limpia and limpia == F.limpia(buena)[1])
    if shutil.which("ffmpeg"):
        pinta = lambda b: subprocess.run(["ffmpeg", "-v", "quiet", "-i", "-", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], input=b, capture_output=True).stdout      # noqa: E731
        entera = (ORIGEN / "motor" / "taller" / "estudio" / "fichas" / "regi.jpg").read_bytes()
        comprueba("se abre y se ve igual", len(pinta(entera)) > 10000 and pinta(F.limpia(entera)[1]) == pinta(entera))
    con_texto = png(240, 220, (len(SECRETO) + 5).to_bytes(4, "big") + b"tEXt" + b"Nota\0" + SECRETO + zlib.crc32(b"tEXtNota\0" + SECRETO).to_bytes(4, "big"))
    que, p = F.limpia(con_texto)
    comprueba("de un PNG, también", que == "image/png" and SECRETO not in p and p == png(240, 220))
    comprueba("lo que no es una foto no pasa, se llame como se llame", all("JPG o PNG" in falla(F.limpia, b) for b in (b"GIF89a" + b"0" * 900, b"<svg onload=alert(1)>", b"MZ" + b"0" * 900, b"")))
    comprueba("cortada, estropeada, diminuta o enorme, tampoco", "cortada" in falla(F.limpia, FOTO[:len(FOTO) // 2]) and "cortada" in falla(F.limpia, con_texto[:-30])
              and "cortada" in falla(F.limpia, con_texto.replace(b"tEXt", b"tEXu")) and "pequeña" in falla(F.limpia, png(120, 300)) and "grande" in falla(F.limpia, png(2700, 300))
              and "pesa" in falla(F.limpia, FOTO + b"0" * F.MAX_BYTES))
    comprueba("bytes al azar con cabecera de JPEG o de PNG no la cuelan ni la cuelgan", all(falla(F.limpia, c + bytes(azar.randrange(256) for _ in range(3000)))
              for c in (b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n") for _ in range(200)))
    b64 = base64.b64encode(FOTO).decode()
    comprueba("sin marcar el permiso no se lee, ni más de cuatro, ni lo que no llega entero", "permiso" in falla(F.fotos_de, {"fotos": [b64]}) and "permiso" in falla(F.fotos_de, {"fotos": [b64], "permiso": "si"})
              and "al menos" in falla(F.fotos_de, {"fotos": [], "permiso": True}) and "Hasta 4" in falla(F.fotos_de, {"fotos": [b64] * 5, "permiso": True}) and "entera" in falla(F.fotos_de, {"fotos": ["ho!a"], "permiso": True}))

    # -- lo que contesta Claude, comprobado
    CARA = {"sirve": True, "sexo": "mujer", "edad": 34, "piel": "#d9a883", "ojos": "verde", "labios": None, "pelo": {"estilo": "rizos_sueltos", "hasta": "pecho", "color": "castano", "canas": 0},
            "cejas_color": "castano_oscuro", "parpado": "marcado", "cara": "ovalada", "complexion": "delgado", "rasgos": {"nariz_ancha": 0.4, "ojos_grandes": 0.3, "labio_abajo": 0.35, "menton_ancho": -0.3},
            "gafas": "#222222", "bigote": False, "barba": 0, "ropa": {"prenda": "camisa", "color": "blanco"}, "descripcion": "Mujer de unos treinta y tantos, de pelo castaño muy rizado y ojos verdes.", "no_va": ["pecas"]}
    c = F.campos(CARA)
    comprueba("los rasgos pasan a los campos de un personaje", c["sexo"] == "mujer" and c["libreria_base"] == "base_mujer" and c["rasgos"]["nariz_ancha"] == 0.4 and c["rasgos"]["tono_piel"] == F._luz("#d9a883", F.VISTA, F.PINTADA)
              and c["rasgos"]["cabello_estilo"] == "rizos_sueltos" and c["rasgos"]["cara"] == "ovalada" and c["ropa"]["prenda"] == "camisa" and "labios" not in c["rasgos"], c)
    c = F.campos({"sexo": "mujer", "edad": 7, "piel": "#3060ff", "ojos": "fluorescente", "pelo": {"estilo": "cresta", "hasta": "suelo", "color": 7}, "parpado": ["x"], "cara": "oval; rm -rf", "barba": 0.9, "bigote": True,
                  "rasgos": {"nariz_ancha": 9, "ojos_grandes": "mucho", "boca_ancha": float("nan"), "cuernos": 1, "menton_largo": True}, "gafas": None, "ropa": "nada", "descripcion": 5, "libreria_base": "../x"})
    comprueba("lo que no conoce el taller se tira, y lo que se pasa se recorta", c["rasgos"]["nariz_ancha"] == 0.85 and set(c["rasgos"]) == {"nariz_ancha", "edad", "tono_piel", "gafas"}
              and c["rasgos"]["edad"] == 23 and c["rasgos"]["tono_piel"] in F._taller().PIEL.values() and c["ropa"] == {} and c["libreria_base"] == "base_mujer", c)
    c = F.campos({"rasgos": {"nariz_ancha": 0.2, "boca_ancha": -0.9, "pomulos": 0.01}, "edad": -6, "sexo": "hombre"}, cambia=True)
    comprueba("al comparar, los números son lo que hay que sumar", c == {"rasgos": {"nariz_ancha": "+0.20", "boca_ancha": "-0.50", "edad": "-6"}}, c)
    HOMBRE = {**CARA, "sexo": "hombre"}
    c = F.campos({**HOMBRE, "barba": {"forma": "candado", "largo": "muy corta", "color": None, "canas": 0.3}, "bigote": "fino", "pelo": {"estilo": "mono_alto", "rizado": True, "hasta": "pecho"}, "piel": "#fbe9df"})
    comprueba("la barba, el bigote y el moño, con su forma; y una piel nunca sale de porcelana", c["rasgos"]["barba"] == {"forma": "candado", "largo": 0.1, "canas": 0.3} and c["rasgos"]["bigote"] == "fino" and c["cabello"] == {"recogido": "mono_alto"}
              and "cabello_largo" not in c["rasgos"] and c["rasgos"]["tono_piel"] == F._taller().PIEL["muy_claro"], c)
    barba = lambda v: F.campos({**HOMBRE, "barba": v})["rasgos"].get("barba")      # noqa: E731
    comprueba("la sombra de unos días es un número, y lo que no se entiende se tira", (barba({"forma": "sombra"}), barba({"forma": "sombra", "cerrada": 0.8}), barba("no"), barba({"forma": "rara"}), barba(None), barba(0.4)) == (0.5, 0.8, 0.0, None, None, 0.4))
    lejos = lambda a, b: max(abs(int(a[i:i + 2], 16) - int(b[i:i + 2], 16)) for i in (1, 3, 5))      # noqa: E731
    pieles = {q: json.loads((R / f"motor/taller/estudio/fichas/{q}.json").read_text(encoding="utf-8"))["pinta"]["piel"] for q in ("key", "regi")}
    comprueba("la piel se dice como se ve, y se pinta con la que se verá así: las de Key y Regi, leídas de su retrato", lejos(F._piel("#b17d6d"), pieles["key"]) <= 16 and lejos(F._piel("#c4958a"), pieles["regi"]) <= 8
              and F._piel("moreno") == F._taller().PIEL["moreno"] and all(lejos(F._luz(F._luz(v, F.PINTADA, F.VISTA), F.VISTA, F.PINTADA), v) <= 2 for v in F._taller().PIEL.values()), (F._piel("#b17d6d"), F._piel("#c4958a"), pieles))
    comprueba("si no dice si es hombre o mujer, se pide", "elígelo tú" in falla(F.campos, {**CARA, "sexo": None}) and F.campos({**CARA, "sexo": None}, "hombre")["libreria_base"] == "base_hombre")
    V = F._taller()
    encargo = F._pide_leer(2, "") + F._pide_comparar(1)
    comprueba("todo lo que se le ofrece existe en el taller", all(n in V.RG.TODOS or n.startswith("cejas_") for n in F.DESLIZADORES) and all(p in V.PEINADO for p in F.PEINADOS) and list(F.BARBAS) == list(V.BARBA) and list(F.BIGOTES) == list(V.BIGOTE)
              and all(h in V.LARGO for h in F.HASTA) and all(V.busca(r, V.PRENDA, V.IGUAL_PRENDA) for r in F.ROPAS) and "None" not in encargo and "{{" not in encargo)
    # -- la cara de partida: sus deslizadores están medidos, y los de antes no cambian
    RG = V.RG
    base = json.loads((R / "motor/taller/estudio/fichas/base_hombre.json").read_text(encoding="utf-8"))
    cuerpo, capa = V.separa(base)
    comprueba("las caras de partida llevan los rasgos medidos; Key, Regi y las de antes, los suyos", RG.son_medidos(cuerpo) and not any(RG.son_medidos(V.separa(json.loads(f.read_text(encoding="utf-8")))[0])
              for d in ("motor/taller/estudio/fichas", "motor/taller/fichas") for f in (R / d).glob("*.json") if not f.name.startswith("base_") and "cuerpo" in json.loads(f.read_text(encoding="utf-8"))))
    comprueba("todos los que se le ofrecen están medidos", all(n in RG.MEDIDOS or n in RG.DE_MALLA or n.startswith("cejas_") for n in F.DESLIZADORES) and all(len(x) in (2, 3) for x in F.DESLIZADORES.values()))
    comprueba("cada rasgo lo hace uno solo: MakeHuman o el campo de cara.py", all((n in RG.de_malla(True)) != (RG.veces(n, True) > 0) for n in RG.TODOS if n not in RG.DE_MALLA and n not in RG.FORMAS)
              and all(RG.veces(n) == 1 for n in RG.DE_CAMPO) and RG.de_malla() == [*RG.DE_MALLA, *RG.FORMAS] and all(RG.objetivos(n) == RG.objetivos(n, False) and len(RG.objetivos(n)) in (2, 4) for n in RG.DE_MALLA))
    joven, vieja = RG.con_anos(cuerpo["rasgos"], V._macro(25)), RG.con_anos(cuerpo["rasgos"], V._macro(75))
    comprueba("los años le llegan a la cara, y a un joven no le tocan nada", joven == cuerpo["rasgos"] and vieja["eyes/l-eye-bag-incr"] == 0.8 and "eyes/l-eye-bag-decr" not in vieja and "head/head-age-decr" not in vieja, vieja)
    import arrugas as AR
    import numpy as np
    from types import SimpleNamespace as Cara_
    una = Cara_(k=1.0, ojos=[np.array([0.030, -0.125, 1.500]), np.array([-0.030, -0.125, 1.500])], boca=np.array([0, -0.158, 1.437]), media=np.array([0.026, 0.02, 0.011]), nariz=np.array([0, -0.169, 1.465]), menton=1.407)
    x, z = (q.ravel() for q in np.meshgrid(np.linspace(-0.08, 0.08, 161), np.linspace(1.34, 1.60, 261)))
    cara_, nuca = (AR.hondura(np.stack([x, np.full(x.shape, y), z], 1), una) for y in (-0.13, 0.06))
    comprueba("antes de los 45 no hay arrugas, tampoco en Key ni en Regi; y luego, más cada año", [AR.cuantas(a) for a in (25, 44, 45)] == [0, 0, 0] and 0 < AR.cuantas(50) < AR.cuantas(60) < AR.cuantas(70) < AR.cuantas(78) == AR.cuantas(90) == 1
              and all(V.anos_de(V.separa(json.loads((R / f"motor/taller/estudio/fichas/{q}.json").read_text(encoding="utf-8")))[0]["cuerpo"]["age"]) < 45 for q in ("key", "regi", "base_mujer", "base_hombre")))
    comprueba("van en la frente, los ojos, la boca y el cuello, y nunca por detrás", cara_.min() == 0 and 0.85 < cara_.max() <= 1 and all(cara_[(np.abs(z - q) < 0.012) & (np.abs(x) < 0.06)].max() > 0.4 for q in (1.543, 1.500, 1.440, 1.368))
              and 0.02 < (cara_ > 0.3).mean() < 0.12 and nuca.max() == 0 and (AR.hondura(np.stack([x, np.full(x.shape, -0.13), z], 1), una) == cara_).all(), (cara_.max(), (cara_ > 0.3).mean()))
    mayor = V.retoca({"personaje_id": "x", "rasgos": {"edad": 66}}, cuerpo, capa, [])[0]["dibujo"]
    comprueba("a una persona mayor no se le alisa la cara más de lo que venía", mayor["alisa"] == 0 and mayor["luzSuave"] == base["dibujo"]["luzSuave"]
              and V.retoca({"personaje_id": "x", "rasgos": {"edad": 66}}, *V.separa(json.loads((R / "motor/taller/estudio/fichas/ref_mujer.json").read_text(encoding="utf-8"))), [])[0]["dibujo"]["alisa"] == 8, mayor)
    lee_ = lambda t, c=cuerpo: V.retoca({"personaje_id": "x", "rasgos": V_F.saca(t)[1]}, c, capa, [])[1]["rasgos"]      # noqa: E731
    import facciones as V_F
    antes_ = V.separa(json.loads((R / "motor/taller/estudio/fichas/ref_hombre.json").read_text(encoding="utf-8")))[0]
    comprueba("«la nariz más saliente», «con papada»: y en una cara de antes, el que más se le parece", lee_("la nariz más saliente, con papada") == {"rasgo_nariz_saliente": 0.25, "rasgo_papada": 0.5}
              and lee_("la nariz más saliente, con papada", antes_) == {"rasgo_nariz_larga": 0.25, "rasgo_carrillos": 0.5} and lee_("sin papada") == {"rasgo_papada": 0.0}, lee_("la nariz más saliente, con papada"))

    # -- desde el panel
    CLAUDE = T / "claude"
    exe = claude_pregunta_falso.pon(CLAUDE, {"lee": CARA})
    contesta = lambda **q: claude_pregunta_falso.pon(CLAUDE, q)      # noqa: E731
    recibido = lambda: [json.loads(x) for x in (CLAUDE / "recibido.jsonl").read_text(encoding="utf-8").splitlines()]      # noqa: E731
    falso = T / "blender-falso"
    falso.write_text(f"#!{sys.executable}\n" + f'''import sys
sys.path.insert(0, {str(R / "herramientas")!r})
import principales as P
from pathlib import Path
if "--nuevos" in sys.argv:
    for x in P.sin_retrato():
        (P.carpeta() / "nuevos" / (x["id"] + ".jpg")).write_bytes(b"\\xff\\xd8retrato " + repr(x["capa"]["rasgos"]).encode())
        P.retratado(x)
''', encoding="utf-8")
    falso.chmod(0o755)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        puerto = s.getsockname()[1]
    registro = (T / "panel.log").open("w")
    panel = subprocess.Popen([sys.executable, str(R / "panel" / "servidor.py"), "--puerto", str(puerto), "--datos", str(T / "datos")], stdout=registro, stderr=subprocess.STDOUT,
                             env={**os.environ, "NOCTURNO_REGISTRO": "1", "FABRICA_CLAUDE_BIN": str(exe), "FABRICA_BLENDER": str(falso), "FABRICA_PIEZAS": str(T / "piezas")})
    galleta = ""

    def pide(ruta: str, cuerpo: dict | None = None) -> tuple[int, dict]:
        global galleta
        cab = {"X-Nocturno": "1", "Content-Type": "application/json", **({"Cookie": galleta} if galleta else {})}
        q = urllib.request.Request(f"http://127.0.0.1:{puerto}{ruta}", data=json.dumps(cuerpo).encode() if cuerpo is not None else None, headers=cab)
        try:
            with urllib.request.urlopen(q, timeout=60) as x:
                galleta = (x.headers.get("Set-Cookie") or "").split(";")[0] or galleta
                return x.status, json.loads(x.read().decode() or "{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode() or "{}")

    def con_retrato() -> dict:
        for _ in range(100):
            d = pide("/api/principales")[1]
            if not d["retratos"]["haciendo"]:
                return d
            time.sleep(0.1)
        return d

    for _ in range(150):
        try:
            pide("/api/sesion")
            break
        except Exception:
            time.sleep(0.2)
    RUTA, va = "/api/principales/desde-foto", {"fotos": [b64], "permiso": True}
    comprueba("sin entrar en el panel no se lee ninguna foto", pide(RUTA, va)[0] == 401)
    pide("/api/alta", {"clave": "clave-de-prueba-local"})
    c, d = pide(RUTA, va)
    comprueba("sin Claude conectado lo dice, y no crea a nadie", c == 400 and "Conecta Claude" in d["error"] and not pide("/api/principales")[1]["nuevos"], d)
    (T / "datos" / "claude").mkdir(exist_ok=True)
    (T / "datos" / "claude" / ".credentials.json").write_text("{}", encoding="utf-8")
    c, d = pide(RUTA, {"fotos": [b64]})
    comprueba("sin marcar el permiso, tampoco", c == 400 and "permiso" in d["error"] and not (CLAUDE / "recibido.jsonl").exists(), d)
    c, d = pide(RUTA, {**va, "fotos": ["A" * (F.TOPE_PETICION + 10)]})
    comprueba("una petición enorme no pasa, y dice por qué", c == 400 and "pesa" in d["error"] and pide("/api/sesion")[0] == 200, (c, d))
    comprueba("las demás rutas siguen con su tope de siempre", pide("/api/principales", {"accion": "crea", "texto": "A" * 2_100_000})[0] == 400)
    otra = base64.b64encode(con_texto).decode()
    c, d = pide(RUTA, {**va, "fotos": [b64, "data:image/png;base64," + otra], "nombre": "no se usa"})
    uno = next((x for x in d.get("nuevos") or [] if x["id"] == d.get("id")), {})
    comprueba("con dos fotos sale un personaje nuevo, a la espera de la pregunta", c == 200 and uno.get("origen") == "imagen" and uno["sexo"] == "mujer" and "ojos verdes" in uno["descripcion"]
              and lejos(uno["colores"]["piel"], "#d9a883") <= 14 and uno["colores"]["gafas"] and any("pecas" in a for a in d["avisos"]), d)
    r = recibido()[-1]
    comprueba("a Claude le llegan limpias, por la entrada: sin herramientas, sin guardar la sesión y sin ficheros", [x[0] for x in r["fotos"]] == ["image/jpeg", "image/png"]
              and r["fotos"][0][1] == hashlib.sha256(limpia).hexdigest() and r["args"][r["args"].index("--tools") + 1] == "" and "--no-session-persistence" in r["args"] and "--strict-mcp-config" in r["args"]
              and r["aqui"] == [], r)
    d = con_retrato()
    uno = d["nuevos"][0]
    comprueba("y Blender le hace su retrato", uno["foto"] and uno["foto_al_dia"] and d["retratos"]["faltan"] == 0, d["retratos"])

    # -- corregirlo
    ficha = lambda: json.loads((T / "datos" / "principales" / "nuevos" / f"{uno['id']}.json").read_text(encoding="utf-8"))      # noqa: E731
    antes = ficha()
    c, d = pide("/api/principales", {"accion": "corrige", "id": uno["id"], "texto": "la nariz un poco más ancha, sin gafas"})
    ahora = ficha()
    comprueba("se corrige con palabras", c == 200 and ahora["capa"]["rasgos"]["rasgo_nariz_ancha"] > antes["capa"]["rasgos"]["rasgo_nariz_ancha"] and not ahora["capa"]["gafas"]
              and ahora["cuerpo"] == antes["cuerpo"] and ahora["id"] == antes["id"], d)
    d = con_retrato()
    comprueba("con su retrato rehecho", d["nuevos"][0]["foto_al_dia"] and d["nuevos"][0]["se_puede_deshacer"], d["nuevos"][0])
    c, d = pide("/api/principales", {"accion": "corrige", "id": uno["id"], "texto": "que cante mejor"})
    comprueba("si no se entiende, no se toca nada y lo dice", c == 400 and "no entiendo" in d["error"] and ficha() == ahora, d)
    contesta(lee=CARA, compara={"rasgos": {"cara_ancha": 0.3, "nariz_ancha": -0.1}, "ojos": "#4a2c19", "nota": "La cara era demasiado estrecha."})
    con_retrato()
    c, d = pide(RUTA, {**va, "id": uno["id"]})
    r, luego = recibido()[-1], ficha()
    comprueba("comparado otra vez con la foto, se le suma lo que falta", c == 200 and "demasiado estrecha" in d["dice"] and r["textos"][-2] == "Retrato:" and len(r["fotos"]) == 2
              and round(luego["capa"]["rasgos"]["rasgo_nariz_ancha"] - ahora["capa"]["rasgos"]["rasgo_nariz_ancha"], 2) == -0.1 and luego["capa"]["ojos"] == "#4a2c19", (d.get("dice") or d, r["textos"][0]))
    con_retrato()
    pide("/api/principales", {"accion": "deshace", "id": uno["id"]})
    comprueba("y se deshace, un paso cada vez", {k: ficha()[k] for k in ("cuerpo", "capa", "identidad")} == {k: ahora[k] for k in ("cuerpo", "capa", "identidad")}
              and pide("/api/principales", {"accion": "deshace", "id": uno["id"]})[0] == 200 and ficha()["capa"] == antes["capa"])
    contesta(compara={"rasgos": {}, "nota": "Se parecen."})
    con_retrato()
    c, d = pide(RUTA, {**va, "id": uno["id"]})
    comprueba("si ya se parece, no se cambia nada", c == 200 and "nada importante" in d["dice"] and ficha()["capa"] == antes["capa"], d.get("dice") or d)

    # -- lo que no sirve
    cuantos = lambda: len(pide("/api/principales")[1]["nuevos"])      # noqa: E731
    for motivo, dice in (("sin_cara", "no se ve bien"), ("varias", "varias personas"), ("menor", "menor de edad"), ("publica", "persona pública"), ("personaje", "personaje conocido"), ("no_vale", "no se puede usar"), ("otra", "no se ve bien")):
        contesta(lee={"sirve": False, "motivo": motivo})
        c, d = pide(RUTA, va)
        comprueba(f"«{motivo}» no crea a nadie y dice por qué", c == 400 and dice in d["error"] and cuantos() == 1, d)
    for que, contestacion, dice in (("sin cupo", {"falla": "Claude usage limit reached"}, "cupo"), ("con un error cualquiera", {"falla": "algo raro"}, "algo raro"), ("si contesta otra cosa", "No puedo ayudarte con eso.", "no ha contestado"),
                                    ("si contesta a medias", '{"sirve": true, "rasgos": {', "no ha contestado")):
        contesta(lee=contestacion)
        c, d = pide(RUTA, va)
        comprueba(f"{que}, se dice y no queda nadie a medias", c == 400 and dice in d["error"] and cuantos() == 1, d)

    # -- que no quede nada de la foto
    c, d = pide("/api/principales", {"accion": "guarda", "id": uno["id"], "nombre": "Marina"})
    comprueba("guardado, es uno más de la galería, y dice de dónde salió", c == 200 and d["principales"][-1]["nombre"] == "Marina" and d["principales"][-1]["origen"] == "imagen", d)
    filas = [json.loads(x) for x in (T / "datos" / "fotos.jsonl").read_text(encoding="utf-8").splitlines()]
    comprueba("de cada lectura se apunta lo que costó, y nada de la foto", len(filas) >= 9 and all(set(x) == {"ts", "que", "fotos", "modelo", "segundos", "coste_api_usd", "cuenta"} for x in filas)
              and filas[0]["coste_api_usd"] == 0.0312, filas[:1])
    registro.flush()
    comprueba("la foto no está en ningún fichero: ni datos, ni temporales, ni registros", not donde_queda(UNICO, SECRETO) and not list(TMP.iterdir()), (donde_queda(UNICO, SECRETO), list(TMP.iterdir())))
    (TMP / "a-proposito").write_bytes(b"x" * 11 + base64.b64encode(b"ab" + limpia))
    comprueba("(y si se quedara, esta prueba lo vería)", donde_queda(UNICO) == [str(Path("tmp") / "a-proposito")], donde_queda(UNICO))
finally:
    if panel:
        panel.terminate()
        panel.wait(10)
    if fallos and (T / "panel.log").exists():
        print((T / "panel.log").read_text(encoding="utf-8", errors="replace")[-1500:])
    shutil.rmtree(T, ignore_errors=True)
print("\nTODO BIEN" if not fallos else f"\n{len(fallos)} FALLOS")
sys.exit(1 if fallos else 0)
