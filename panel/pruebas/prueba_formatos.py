"""    python panel/pruebas/prueba_formatos.py

Los formatos, las plataformas y el tope de gasto de cada vídeo, sobre una copia de la fábrica (no toca videos/ ni el HOME):
que un encargo de antes y uno nuevo sin opciones dan exactamente las cifras de siempre (las de la skill y la biblia); que
un vídeo horizontal, sin plataformas o con otro contenido lleva su tamaño hasta la escena, el banco, la carta del agente y
el control de calidad; que el registro de plataformas se valida; que los hashtags fijos y la firma del canal entran en los
textos; y que manos.py no alquila por encima del tope de un vídeo. Sin red, sin máquinas y sin voz."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ORIGEN = Path(__file__).resolve().parents[2]
sys.stdout.reconfigure(encoding="utf-8")
fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


T = Path(tempfile.mkdtemp(prefix="fabrica-formatos-"))
R = T / "fabrica"
shutil.copytree(ORIGEN, R, ignore=shutil.ignore_patterns(".git", "videos", "node_modules", "datos", "__pycache__", "sonidos", "biblioteca"))
HOME = T / "home"
HOME.mkdir()
ENV = {**os.environ, "HOME": str(HOME), "USERPROFILE": str(HOME), "PYTHONUTF8": "1", "FABRICA_SIN_MAQUINAS": "1"}


def py(*args: str, cwd: Path = R) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *args], cwd=cwd, env=ENV, capture_output=True, text=True, encoding="utf-8", timeout=120)


def en_herramientas(codigo: str) -> str:
    """Corre código con herramientas/ en el camino (en otro proceso: los módulos de la copia, no los del repositorio)."""
    r = py("-c", "import sys, json; sys.path.insert(0, 'herramientas'); sys.path.insert(0, '.')\n" + codigo)
    if r.returncode:
        return "ERROR " + r.stderr[-800:]
    return r.stdout.strip()


try:
    # -- las cifras de siempre
    d = json.loads(en_herramientas("import formatos as f; print(json.dumps([f.reglas({}), f.reglas({'idioma': 'es-MX'})]))"))
    r, lat = d
    comprueba("sin formato: 1080x1920, de 55 a 59,5 s, 190-220 palabras (200-215 lo ideal), 15-25 planos — las de la skill",
              (r["ancho"], r["alto"], r["duracion_min"], r["duracion_max"], r["palabras"], r["palabras_ideal"], r["planos"])
              == (1080, 1920, 55, 59.5, [190, 220], [200, 215], [15, 25]), r)
    comprueba("en español de Latinoamérica, 185-212 y 195-210, las de la biblia", (lat["palabras"], lat["palabras_ideal"]) == ([185, 212], [195, 210]), lat)
    comprueba("y los subtítulos, al 70 % y no más anchos que el 76 %", r["subtitulos"] == {"y": 0.7, "ancho_max": 0.76}, r["subtitulos"])

    # -- lo que se rechaza
    malos = en_herramientas("""import formatos as f
casos = [dict(clave='horizontal'), dict(clave='libre', ancho=1001, alto=500, plataformas=False),
         dict(clave='libre', ancho=4000, alto=2000, plataformas=False), dict(duracion_max=61), dict(duracion=5),
         dict(clave='cuadrado', plataformas=False, duracion=200), dict(clave='nada'), dict(clave='libre', plataformas=False)]
fuera = []
for c in casos:
    try: f.resuelve(**c); fuera.append('PASA ' + str(c))
    except f.ErrorFormato as e: fuera.append('no: ' + str(e))
print(json.dumps(fuera))""")
    malos = json.loads(malos) if not malos.startswith("ERROR") else [malos]
    comprueba("se rechaza: horizontal con plataformas, lados impares o enormes, pasar de 59,5 con plataformas, duraciones "
              "imposibles, formatos que no existen y el libre sin tamaño", all(x.startswith("no: ") for x in malos) and len(malos) == 8, malos)
    libre = json.loads(en_herramientas("import formatos as f; print(json.dumps(f.resuelve('horizontal', plataformas=False, duracion=30)))"))
    comprueba("un libre sin tope recibe uno con margen, nunca «sin límite»", libre["duracion_max"] == 34.0 and libre["formato"]["ancho"] == 1920, libre)

    # -- el registro de plataformas
    p = en_herramientas("import plataformas as p; print(json.dumps([p.PRINCIPAL, list(p.PLATAFORMAS), [x['publicar'] for x in p.PLATAFORMAS.values()]]))")
    p = json.loads(p) if not p.startswith("ERROR") else [p]
    comprueba("cuatro plataformas, YouTube la principal y la primera", p[:2] == ["youtube", ["youtube", "tiktok", "instagram", "facebook"]], p)
    comprueba("y cada una dice cómo se publica (TikTok, como borrador)", p[2] == ["api", "borrador", "api", "manual"], p)
    malo = R / "herramientas" / "plataformas" / "mala.py"
    malo.write_text('PLATAFORMA = {"clave": "otra", "nombre": "X"}\n', encoding="utf-8")
    comprueba("una plataforma mal hecha no se carga a medias: para y dice qué le falta",
              "le falta" in en_herramientas("import plataformas"), en_herramientas("import plataformas")[-200:])
    malo.write_text(open(R / "herramientas" / "plataformas" / "tiktok.py", encoding="utf-8").read()
                    .replace('"tiktok"', '"mala"').replace('"principal": False', '"principal": True'), encoding="utf-8")
    comprueba("y dos principales, tampoco", "una plataforma principal y solo una" in en_herramientas("import plataformas"))
    malo.write_text(open(R / "herramientas" / "plataformas" / "tiktok.py", encoding="utf-8").read()
                    .replace('"tiktok"', '"mala"').replace('"TikTok"', '"Mala"'), encoding="utf-8")
    comprueba("una plataforma nueva bien hecha sale sola, sin tocar nada más",
              "mala" in en_herramientas("import plataformas as p; print(list(p.PLATAFORMAS))"))
    malo.unlink()

    # -- un vídeo nuevo sin opciones: como siempre
    c = py("fabrica.py", "nuevo", "de-siempre", "--idioma", "es-ES", "--nicho", "historia", "--idea", "un herrero")
    V = R / "videos" / "de-siempre"
    e = json.loads((V / "encargo.json").read_text(encoding="utf-8")) if c.returncode == 0 else {}
    comprueba("fabrica.py nuevo sin opciones sale bien", c.returncode == 0, c.stderr[-400:])
    comprueba("y su encargo es el de siempre: vertical, 58 s, 59,5 de tope, historia, juguetón, las cuatro plataformas",
              e.get("formato") == {"clave": "vertical", "ancho": 1080, "alto": 1920} and e.get("duracion_objetivo") == 58
              and e.get("duracion_max") == 59.5 and e.get("contenido", {}).get("tipo") == "historia"
              and e.get("tono", {}).get("clave") == "jugueton" and e.get("plataformas") == ["youtube", "tiktok", "instagram", "facebook"]
              and e.get("tope_vast") == 0, e)
    pagina = (V / "escena" / "index.html").read_text(encoding="utf-8") if (V / "escena" / "index.html").is_file() else ""
    comprueba("su escena, en 1080x1920", 'data-width="1080" data-height="1920"' in pagina and "width=1080, height=1920" in pagina)
    carta = en_herramientas("import fabrica; from pathlib import Path; print(fabrica._carta(Path('videos/de-siempre').resolve(), False))")
    comprueba("la carta del agente no le cambia nada (sin «no es el short de siempre», sin tono, con el tope y 220 palabras)",
              "no es el short de siempre" not in carta and "El tono:" not in carta and "Nunca pasa de 59.5 s" in carta
              and "220 palabras" in carta and "un short de unos 58 s" in carta, carta[:600])
    carta3 = en_herramientas("import fabrica; from pathlib import Path; print(fabrica._carta(Path('videos/de-siempre').resolve(), False, 3))")
    comprueba("y con --hasta 3, se para en la puerta 3 (la línea de la skill, cambiada en su sitio)",
              "solo hasta la puerta 3 incluida" in carta3 and "síguela de principio a fin" not in carta3, carta3[-900:])

    # -- un encargo de antes (sin formato, sin contenido, sin tono, sin plataformas)
    viejo = R / "videos" / "viejo"
    viejo.mkdir()
    (viejo / "encargo.json").write_text(json.dumps({"nombre": "viejo", "idioma": "en", "idioma_nombre": "inglés", "nicho": "", "idea": "x",
                                                    "fuente_url": "", "fuente_fichero": "", "duracion_objetivo": 58, "duracion_max": 59.5,
                                                    "voz": "", "modelo": "claude-opus-5-5", "creado": "2026-11-20 10:00"}), encoding="utf-8")
    rv = json.loads(en_herramientas("import formatos as f; print(json.dumps(f.reglas('videos/viejo')))"))
    comprueba("un encargo de antes da las cifras de siempre", (rv["ancho"], rv["alto"], rv["palabras"], rv["planos"], rv["duracion_max"])
              == (1080, 1920, [190, 220], [15, 25], 59.5), rv)
    pv = en_herramientas("import publicacion as p; from pathlib import Path; print(p.del_encargo(Path('videos/viejo')))")
    comprueba("y sin plataformas en su encargo, sigue yendo a las cuatro", pv == "['youtube', 'tiktok', 'instagram', 'facebook']", pv)
    cv = en_herramientas("import fabrica; from pathlib import Path; print(fabrica._carta(Path('videos/viejo').resolve(), False))")
    comprueba("su carta sale como siempre", "no es el short de siempre" not in cv and "Nunca pasa de 59.5 s" in cv, cv[:300])

    # -- horizontal, sin plataformas, anuncio, serio, con tope de gasto
    c = py("fabrica.py", "nuevo", "anuncio-h", "--idioma", "es-MX", "--idea", "una panadería", "--formato", "horizontal",
           "--plataformas", "ninguna", "--duracion", "30", "--duracion-max", "32", "--contenido", "anuncio", "--tono", "serio",
           "--tono-nota", "sin bromas sobre el precio", "--tope-vast", "1.5")
    H = R / "videos" / "anuncio-h"
    eh = json.loads((H / "encargo.json").read_text(encoding="utf-8")) if c.returncode == 0 else {}
    comprueba("un anuncio horizontal sin plataformas se crea", c.returncode == 0, c.stderr[-400:])
    comprueba("con su tamaño, su duración, su contenido, su tono y su tope de gasto en el encargo",
              eh.get("formato", {}).get("ancho") == 1920 and eh.get("duracion_max") == 32 and eh.get("plataformas") == []
              and eh.get("contenido", {}).get("tipo") == "anuncio" and eh.get("tono") == {"clave": "serio", "nota": "sin bromas sobre el precio"}
              and eh.get("tope_vast") == 1.5, eh)
    ph = (H / "escena" / "index.html").read_text(encoding="utf-8") if (H / "escena" / "index.html").is_file() else ""
    comprueba("su escena, en 1920x1080 (lo que leen el motor, el render y el banco)", 'data-width="1920" data-height="1080"' in ph and "width=1920, height=1080" in ph)
    ch = en_herramientas("import fabrica; from pathlib import Path; print(fabrica._carta(Path('videos/anuncio-h').resolve(), False))")
    comprueba("la carta le dice que no es el de siempre, su guía, sus cifras, su tono y que todo el cuadro es útil",
              "no es el short de siempre" in ch and "CONTENIDOS.md § Anuncio" in ch and "formatos.py videos/anuncio-h" in ch
              and "serio y claro" in ch and "sin bromas sobre el precio" in ch and "todo el cuadro es útil" in ch
              and "un vídeo horizontal 16:9 (1920x1080)" in ch, ch[:1500])
    cc = en_herramientas("import fabrica; from pathlib import Path; print(fabrica._carta_cambio(Path('videos/anuncio-h').resolve(), 'más rojo'))")
    comprueba("y la de un cambio, su tope (32 s) y sus cifras", "sin pasar de 32 s" in cc and "formatos.py videos/anuncio-h" in cc, cc[-900:])
    sin = en_herramientas("import publicacion as p; from pathlib import Path; print(json.dumps(p.prepara(Path('videos/anuncio-h'))))")
    comprueba("sin plataformas no se piden textos ni publicacion.json", sin == "[[], []]", sin)
    for args, que in ((["--formato", "horizontal"], "horizontal para las plataformas"), (["--contenido", "propio"], "«a tu manera» sin descripción"),
                      (["--tono", "gritón"], "un tono que no existe"), (["--plataformas", "myspace"], "una plataforma que no existe")):
        c = py("fabrica.py", "nuevo", "malo-" + str(abs(hash(que)) % 1000), "--idioma", "es-ES", *args)
        comprueba(f"no se crea un vídeo con {que}", c.returncode != 0 and not list((R / "videos").glob("malo-*/encargo.json")), c.stderr[-200:])

    # -- lo fijo del canal en los textos
    canal = T / "perfil.json"
    canal.write_text(json.dumps({"id": "panaderia", "nombre": "La panadería", "publicar": {
        "youtube": {"hashtags": ["#pan", "masamadre"], "firma": "Más en lapanaderia.example"}, "tiktok": {"hashtags": ["pan"]}}}), encoding="utf-8")
    c = py("fabrica.py", "nuevo", "con-canal", "--idioma", "es-ES", "--idea", "pan", "--plataformas", "youtube,tiktok", "--perfil", str(canal))
    CC = R / "videos" / "con-canal"
    ec = json.loads((CC / "encargo.json").read_text(encoding="utf-8")) if c.returncode == 0 else {}
    comprueba("el perfil del canal entra en el encargo (solo de sus plataformas)", ec.get("perfil") == {"id": "panaderia", "nombre": "La panadería"}
              and set(ec.get("publicar") or {}) == {"youtube", "tiktok"}, ec)
    hu = en_herramientas("import publicacion as p; from pathlib import Path; print(json.dumps(p.huecos(Path('videos/con-canal'))))")
    comprueba("huecos: en YouTube (1 a 3) quedan de 0 a 1; en TikTok (3 a 5), de 2 a 4", hu == '{"youtube": [0, 1], "tiktok": [2, 4]}', hu)
    (CC / "publicacion.json").write_text(json.dumps({"youtube": {"titulos": ["El pan"], "texto": "Pan de verdad.", "hashtags": ["horno", "harina"]},
                                                     "tiktok": {"texto": "Pan.", "hashtags": ["horno", "harina"]}}), encoding="utf-8")
    pz = json.loads(en_herramientas("import publicacion as p; from pathlib import Path; print(json.dumps(p.prepara(Path('videos/con-canal'), '')))"))
    yt = next((x for x in pz[0] if x["clave"] == "youtube"), {"texto": ""})
    tt = next((x for x in pz[0] if x["clave"] == "tiktok"), {"texto": ""})
    comprueba("TikTok: sus dos hashtags y el fijo, sin repetir", tt["texto"].endswith("#horno #harina #pan"), tt)
    comprueba("YouTube: pasarse de hashtags con los fijos dice cuántos tocan", any("son los fijos del canal: escribe de 0 a 1" in f for f in pz[1]), pz[1])
    (CC / "publicacion.json").write_text(json.dumps({"youtube": {"titulos": ["El pan"], "texto": "Pan de verdad.", "hashtags": ["horno"]},
                                                     "tiktok": {"texto": "Pan.", "hashtags": ["horno", "harina"]}}), encoding="utf-8")
    pz = json.loads(en_herramientas("import publicacion as p; from pathlib import Path; print(json.dumps(p.prepara(Path('videos/con-canal'), 'Music: \"x\" by y, CC BY 4.0')))"))
    yt = next((x for x in pz[0] if x["clave"] == "youtube"), {"texto": ""})
    comprueba("YouTube: texto, firma, hashtags (los suyos y los fijos) y créditos, en ese orden",
              yt["texto"] == 'Pan de verdad.\n\nMás en lapanaderia.example\n\n#horno #pan #masamadre\n\nMusic: "x" by y, CC BY 4.0' and not pz[1], (yt, pz[1]))
    ca = en_herramientas("import fabrica; from pathlib import Path; print(fabrica._carta(Path('videos/con-canal').resolve(), False))")
    comprueba("y la carta le avisa de mirar los huecos", "publicacion.py huecos videos/con-canal" in ca)

    # -- el control de calidad mide el tamaño del encargo
    if shutil.which("ffmpeg"):
        def qa(video: Path, ancho: int, alto: int) -> str:
            (video / "renders").mkdir(exist_ok=True)
            mp4 = video / "renders" / f"{video.name}.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=s={ancho}x{alto}:r=30:d=2", "-pix_fmt", "yuv420p", str(mp4)], check=True)
            return py("herramientas/hoja.py", "qa", str(mp4), "--sin-audio").stdout
        q = qa(H, 1920, 1080)
        comprueba("un máster horizontal con encargo horizontal pasa de tamaño", "no es 1920x1080" not in q and "1920x1080 ·" in q, q[:300])
        q = qa(V, 1920, 1080)
        comprueba("y en un vídeo vertical, un máster horizontal no pasa", "no es 1080x1920 (1920x1080)" in q, q[:300])
        q = qa(viejo, 1080, 1920)
        comprueba("un encargo de antes sigue pidiendo 1080x1920", "no es 1080x1920" not in q, q[:300])
    else:
        print("  (sin ffmpeg: el control de calidad no se prueba)")

    # -- el tope de gasto de un vídeo
    casa = HOME / ".fabrica-shorts"
    casa.mkdir()
    (casa / "manos-gasto.jsonl").write_text("".join(json.dumps(x) + "\n" for x in [
        {"fecha": "2026-12-20T10:00:00", "trabajo": "fotos-anuncio-h", "coste": 0.25},
        {"fecha": "2026-12-21T10:00:00", "trabajo": "previa-anuncio-h", "coste": 0.25},
        {"fecha": "2026-12-21T10:00:00", "trabajo": "render-otro", "coste": 5.0}]), encoding="utf-8")
    m = json.loads(en_herramientas("""import manos
print(json.dumps([manos.tope_video('anuncio-h'), round(manos.gastado_video('anuncio-h'), 3), manos._cabe_en_su_tope('render-anuncio-h', 0.8),
                  __import__('os').path.isfile('videos/anuncio-h/tope-vast.json'), manos._cabe_en_su_tope('render-anuncio-h', 0.6),
                  __import__('os').path.isfile('videos/anuncio-h/tope-vast.json'), manos._cabe_en_su_tope('render-de-siempre', 99)]))"""))
    comprueba("manos.py: el tope del encargo (1,5 $) y lo gastado por ese vídeo, de cualquier día y con el factor de la factura (0,8 $)",
              m[0] == 1.5 and m[1] == 0.8, m)
    comprueba("no deja una máquina que lo pasaría, dice que se pare y lo apunta en la carpeta del vídeo",
              "PARA AQUÍ" in m[2] and m[3], m)
    comprueba("deja una que cabe, y quita el aviso", m[4] == "" and not m[5], m)
    comprueba("un vídeo sin tope propio no tiene límite (solo el del día)", m[6] == "", m)
finally:
    shutil.rmtree(T, ignore_errors=True)

print("\n" + ("TODO BIEN" if not fallos else f"{len(fallos)} FALLOS: " + "; ".join(fallos)))
sys.exit(1 if fallos else 0)
