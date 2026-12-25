"""    python panel/pruebas/prueba_publicacion.py

Los textos por plataforma (`herramientas/publicacion.py`): los límites, los créditos en todos, y que volver a mezclar no se
lleve por delante lo escrito. Sobre un vídeo de mentira, sin red ni ffmpeg."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "herramientas"))
sys.stdout.reconfigure(encoding="utf-8")

import publicacion as pub  # noqa: E402

fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


v = Path(tempfile.mkdtemp(prefix="fabrica-publicacion-"))
pon = lambda f, d: (v / f).write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
lee = lambda f: (v / f).read_text(encoding="utf-8")
pon("encargo.json", {"nombre": v.name})
pon("sonido.json", {"musica": {"archivo": "audio/m.mp3"}, "efectos": [{"archivo": "audio/a.mp3"}, {"archivo": "audio/c.mp3"}]})
cred = [{"archivo": "m.mp3", "tipo": "musica", "titulo": "Tema", "autor": "Ana", "licencia": "CC BY 4.0"},
        {"archivo": "a.mp3", "tipo": "efecto", "titulo": "Golpe", "autor": "Luis", "licencia": "CC BY 3.0"},
        {"archivo": "b.mp3", "tipo": "efecto", "titulo": "Sin usar", "autor": "Eva", "licencia": "CC BY 3.0"},
        {"archivo": "c.mp3", "tipo": "efecto", "titulo": "Libre", "autor": "Leo", "licencia": "CC0"}]
pon("creditos.json", cred)


def bueno() -> dict:
    return {"youtube": {"titulos": ["Uno", "Dos", "Tres"], "texto": "Para YouTube.", "hashtags": ["historia", "#shorts"]},
            "tiktok": {"texto": "Para TikTok.", "hashtags": ["a1", "b1", "c1"]},
            "instagram": {"texto": "Para Instagram.", "hashtags": ["a1", "b1", "c1", "d1", "e1"]},
            "facebook": {"texto": "Para Facebook.", "hashtags": ["historia"]}}


print("un vídeo de antes, sin publicacion.json")
(v / "renders").mkdir()
(v / "renders" / "descripcion.txt").write_text('Mi título\n\nMi texto\n\nSound: "Viejo" by Otro, CC BY 3.0\n', encoding="utf-8")
pub.escribe(v)
d = lee("renders/descripcion.txt")
comprueba("se queda lo escrito a mano", d.startswith("Mi título\n\nMi texto\n"), d)
comprueba("los créditos se ponen al día", "Viejo" not in d and '"Golpe" by Luis' in d, d)
comprueba("ni lo que no se usa ni lo CC0", "Sin usar" not in d and "Libre" not in d, d)

print("los cuatro textos")
pon("publicacion.json", bueno())
comprueba("sin fallos", pub.escribe(v) == [], pub.escribe(v))
textos = {k: lee(f"renders/publicacion/{k}.txt") for k in pub.PLATAFORMAS}
comprueba("cada uno con el suyo", all(f"Para {n}." in textos[k] for k, n in (("youtube", "YouTube"), ("tiktok", "TikTok"), ("instagram", "Instagram"), ("facebook", "Facebook"))))
comprueba("los créditos, en los cuatro", all('Music: "Tema" by Ana, CC BY 4.0' in t for t in textos.values()))
comprueba("la almohadilla no se repite", "#historia #shorts" in textos["youtube"] and "##" not in textos["youtube"], textos["youtube"])
pub.escribe(v)
comprueba("volver a pasarla deja lo mismo", {k: lee(f"renders/publicacion/{k}.txt") for k in pub.PLATAFORMAS} == textos)

print("cambia un sonido y se vuelve a mezclar")
pon("creditos.json", [{**c, "titulo": "Golpe nuevo"} if c["archivo"] == "a.mp3" else c for c in cred])
pub.escribe(v)
comprueba("créditos nuevos y texto intacto", all("Golpe nuevo" in lee(f"renders/publicacion/{k}.txt") for k in pub.PLATAFORMAS)
          and lee("renders/descripcion.txt").startswith("Uno\nDos\nTres\n\nPara YouTube."))
pon("creditos.json", cred)

print("lo que no pasa")


def con(clave: str, **cambio) -> list[str]:
    d = bueno()
    d[clave].update(cambio)
    pon("publicacion.json", d)
    return pub.prepara(v)[1]


comprueba("seis hashtags en Instagram", any("instagram" in f and "6 hashtags" in f for f in con("instagram", hashtags=list("abcdef"))))
comprueba("un hashtag con espacio", len(con("tiktok", hashtags=["dos palabras", "b", "c"])) == 1)
comprueba("hashtags repetidos", len(con("tiktok", hashtags=["Arte", "arte", "c"])) == 1)
comprueba("hashtags metidos en el texto", len(con("facebook", texto="Mira esto #viral")) == 1)
comprueba("un número con almohadilla sí", con("facebook", texto="El caballo #7 ganó") == [])
comprueba("un título de 101", len(con("youtube", titulos=["x" * 101])) == 1 and con("youtube", titulos=["x" * 100]) == [])
hueco = pub.PLATAFORMAS["tiktok"]["texto"] - pub._mide(pub._monta("", ["a1", "b1", "c1"], pub.creditos(v))) - 2
comprueba("el tope cuenta los créditos, justo hasta el último", con("tiktok", texto="x" * hueco) == [] and len(con("tiktok", texto="x" * (hueco + 1))) == 1)
comprueba("un emoji cuenta dos", len(con("tiktok", texto="x" * (hueco - 1) + "😀")) == 1)
comprueba("otros alfabetos valen", con("tiktok", hashtags=["हिन्दी", "история", "歴史"]) == [], con("tiktok", hashtags=["हिन्दी", "история", "歴史"]))
comprueba("sin una de las plataformas", (lambda d: (d.pop("facebook"), pon("publicacion.json", d), pub.prepara(v)[1])[2])(bueno()) == ["facebook: falta"])
pub.escribe(v)
comprueba("la que falla no deja un texto viejo", not (v / "renders/publicacion/facebook.txt").exists() and (v / "renders/publicacion/tiktok.txt").exists())
for malo in ("{roto", "[]", '{"youtube": 3}', '{"youtube": {"texto": 5, "hashtags": "x", "titulos": "y"}}'):
    (v / "publicacion.json").write_text(malo, encoding="utf-8")
    try:
        ok = bool(pub.prepara(v)[1])
    except Exception as e:
        ok = False
        malo += f" ({e!r})"
    comprueba(f"mal escrito, lo dice y no revienta: {malo}", ok)

print("solo algunas plataformas")
pon("encargo.json", {"nombre": v.name, "plataformas": ["tiktok", "facebook"]})
pon("publicacion.json", {k: x for k, x in bueno().items() if k in ("tiktok", "facebook")})
comprueba("solo se piden las del encargo", pub.escribe(v) == [] and not (v / "renders/publicacion/youtube.txt").exists())
comprueba("la lista de la orden", pub.lista("facebook, YouTube") == ["youtube", "facebook"])
try:
    pub.lista("youtube,vimeo")
    comprueba("una que no existe se rechaza", False)
except ValueError:
    comprueba("una que no existe se rechaza", True)

print("la orden y el panel")
r = subprocess.run([sys.executable, str(RAIZ / "herramientas" / "publicacion.py"), str(v)], capture_output=True, text=True, encoding="utf-8")
comprueba("sale con 0 si todo está bien", r.returncode == 0, r.stdout + r.stderr)
pon("publicacion.json", {})
r = subprocess.run([sys.executable, str(RAIZ / "herramientas" / "publicacion.py"), str(v)], capture_output=True, text=True, encoding="utf-8")
comprueba("sale con 1 si falta algo", r.returncode == 1, r.stdout + r.stderr)

nombre = "prueba-publicacion-tmp"
hecho = RAIZ / "videos" / nombre
if not hecho.exists():
    import shutil
    r = subprocess.run([sys.executable, str(RAIZ / "fabrica.py"), "nuevo", nombre, "--idioma", "es-MX", "--plataformas", "tiktok,instagram"],
                       capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"})
    try:
        e = json.loads((hecho / "encargo.json").read_text(encoding="utf-8")) if (hecho / "encargo.json").is_file() else {}
        comprueba("el encargo guarda sus plataformas", e.get("plataformas") == ["tiktok", "instagram"], r.stdout + r.stderr)
        os.environ["NOCTURNO_DATOS"] = tempfile.mkdtemp(prefix="fabrica-publicacion-datos-")
        sys.path.insert(0, str(RAIZ / "panel"))
        (hecho / "publicacion.json").write_text(json.dumps({k: x for k, x in bueno().items() if k in ("tiktok", "instagram")}), encoding="utf-8")
        import videos
        comprueba("el panel recibe las suyas", [p["clave"] for p in videos.publicacion_de(hecho)] == ["tiktok", "instagram"])
    finally:
        shutil.rmtree(hecho, ignore_errors=True)

print("\n" + (f"FALLAN {len(fallos)}: {fallos}" if fallos else "todo bien"))
sys.exit(1 if fallos else 0)
