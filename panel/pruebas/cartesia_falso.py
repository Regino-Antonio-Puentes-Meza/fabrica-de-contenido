"""Un Cartesia de mentira para las pruebas: su catálogo de voces, la muestra de cada una y la locución con el tiempo de cada palabra. Escucha en
127.0.0.1 y no gasta nada. Lo usan prueba_voces.py y quien necesite grabar un guion sin red:

    c = CartesiaFalso()                          # arranca en un puerto libre
    env = {**os.environ, **c.entorno(carpeta)}   # FABRICA_CARTESIA_API, una clave inventada y su propia caché
    c.pedidas("/tts")                            # las locuciones que se han pedido: [{"transcript", "voz", …}]
    c.quita("ximena")                            # esa voz deja de existir
    c.apaga()

El entorno se pone **antes** de importar nada de herramientas/ (`idiomas.API` se lee al cargarlo). `c.solo_yo(idiomas)` lo comprueba y corta la prueba si no:
así ninguna llama al Cartesia de verdad.

Las fichas son inventadas, con la forma de las de verdad (documentación de Cartesia, 28-12-2026). Las de la casa llevan su id de siempre.
La locución suena mientras hay una palabra (más fuerte en sus vocales) y calla entre frases: sirve para comprobar labios y pausas. Como el de verdad,
alarga la última palabra de una frase hasta que empieza la siguiente; y si se le piden, da los fonemas con su tiempo (inventados: uno por letra), menos en sueco.
"""
import ast
import base64
import json
import math
import re
import struct
import sys
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

RAIZ = Path(__file__).resolve().parents[2]
SR = 44100
PALABRA, HUECO, FRASE = 0.26, 0.04, 0.35      # segundos: lo que dura una palabra, lo que hay hasta la siguiente y lo que se calla al acabar una frase


def id_de(nombre: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"voz-de-mentira-{nombre}"))


def ficha(nombre: str, genero: str, acentos: str, lema: str, descripcion: str, vid: str = "") -> dict:
    """`acentos`: «es-MX es-CO?» — nativa del primero; con interrogación, uno que habla sin ser el suyo."""
    ac = [{"locale": a.rstrip("?"), "accent": a.rstrip("?"), "is_native": not a.endswith("?")} for a in acentos.split()]
    return {"id": vid or id_de(nombre), "name": nombre, "gender": {"F": "feminine", "M": "masculine", "N": "gender_neutral", "": None}[genero], "tagline": lema,
            "description": descripcion, "language": ac[0]["locale"].split("-")[0], "accents": ac, "status": "active", "is_owner": False, "is_pro": False,
            "access": "public", "visibility": "public", "created_at": "2026-01-01T00:00:00Z"}


def de_la_casa() -> dict[str, dict[str, str]]:
    """`VOCES` de herramientas/voces.py, leído sin importarlo: cargaría idiomas.py antes de que apunte aquí."""
    for x in ast.parse((RAIZ / "herramientas" / "voces.py").read_text(encoding="utf-8")).body:
        if isinstance(x, ast.Assign) and x.targets[0].id == "VOCES":
            return ast.literal_eval(x.value)
    raise RuntimeError("voces.py ya no tiene VOCES")


def catalogo() -> list[dict]:
    casa = [ficha(n.title(), "M", {"en": "en-US"}.get(k, k), "Clear Narrator", "Confident adult male narrator", i) for k, vs in de_la_casa().items() for n, i in vs.items()]
    return casa + [
        ficha("Ximena", "F", "es-MX", "Lively Friend", "Young woman, playful and conversational"),
        ficha("Laura", "F", "es-MX", "Warm Storyteller", "Adult woman with a warm, natural tone"),
        ficha("Graciela", "F", "es-MX", "Wise Grandmother", "Elderly woman, calm and patient"),
        ficha("Jefa Norma", "F", "es-MX", "Commanding Boss", "Mature woman, authoritative and confident"),
        ficha("Voz Atenta", "F", "es-MX", "Customer Support Agent", "Professional adult woman, perfect for kids' hotlines"),
        ficha("Ramon", "M", "es-MX", "Gruff Elder", "Older man with a raspy voice"),
        ficha("Beto", "M", "es-MX", "Class Clown", "Young man, funny and energetic"),
        ficha("Paquito", "M", "es-MX", "Curious Kid", "Little boy, bright and curious"),
        ficha("Alex", "N", "es-MX", "Neutral Friend", "Adult, conversational and natural"),
        ficha("Valentina", "F", "es-CO es-MX?", "Bright Host", "Young woman from Bogotá, cheerful"),
        ficha("Carmen", "F", "es-ES", "Expressive Neighbor", "Adult woman, expressive and authentic"),
        ficha("Emma", "F", "en-US", "Upbeat Friend", "Young woman, upbeat and conversational"),
        ficha("Margaret", "F", "en-US", "Gentle Grandma", "Senior woman, gentle and wise"),
        ficha("Susan", "F", "en-US", "Confident Leader", "Mature woman, confident and warm"),
        ficha("Walter", "M", "en-US", "Old Storyteller", "Elderly man, calm storyteller"),
        ficha("Tyler", "M", "en-US", "Casual Student", "Young man, casual and relatable"),
        ficha("Camille", "F", "fr-FR", "Lively Parisian", "Young woman, lively and natural"),
        ficha("Hélène", "F", "fr-FR", "Warm Narrator", "Adult woman, warm and expressive"),
        ficha("Simone", "F", "fr-FR", "Kind Grandmother", "Elderly woman, kind and patient"),
        ficha("Antoine", "M", "fr-FR", "Friendly Voice", "Adult man, friendly and conversational"),
        ficha("Marcel", "M", "fr-FR", "Old Sailor", "Older man, gravelly and humorous"),
        ficha("Lucas", "M", "fr-FR", "Playful Teen", "Young man, playful and casual"),
        ficha("Lars", "M", "sv-SE", "Calm Narrator", "Adult man, calm"),
        ficha("Nova", "N", "sv-SE", "Neutral Guide", "Adult, clear and natural"),
        ficha("Ghost", "", "es-MX", "Experimental", "No one knows"),
    ]


def locucion(texto: str) -> tuple[bytes, list[str], list[float], list[float]]:
    """Un audio inventado para un texto (PCM de 16 bits) y el tiempo de cada palabra."""
    palabras, t, ini, fin, pcm = [x for x in texto.split() if not re.fullmatch(r"\[[^\]]*\]", x)], 0.05, [], [], []
    trozo = lambda s, amp: pcm.append(struct.pack(f"<{(n := int(SR * s))}h", *(int(amp(k / n) * math.sin(2 * math.pi * 180 * k / SR)) for k in range(n))))      # noqa: E731
    trozo(0.05, lambda x: 0)
    for p in palabras:
        ini.append(round(t, 3))
        trozo(PALABRA, lambda x: 9000 * math.sin(math.pi * x) ** 0.5)
        t += PALABRA
        calla = FRASE if p[-1:] in ".!?…" else HUECO
        fin.append(round(t + (calla if calla == FRASE and p is not palabras[-1] else 0), 3))
        trozo(calla, lambda x: 0)
        t += calla
    return b"".join(pcm), palabras, ini, fin


def fonemas(palabras: list[str], ini: list[float]) -> dict:
    """Uno por letra, repartidos en lo que dura cada palabra."""
    r = {"phonemes": [], "start": [], "end": []}
    for p, a in zip(palabras, ini):
        letras = [c for c in p.lower() if c.isalpha()]
        for k, c in enumerate(letras):
            r["phonemes"].append(c)
            r["start"].append(round(a + PALABRA * k / len(letras), 3))
            r["end"].append(round(a + PALABRA * (k + 1) / len(letras), 3))
    return r


class CartesiaFalso:
    def __init__(self, voces: list[dict] | None = None):
        self.voces, self.visto = voces if voces is not None else catalogo(), []
        falso = self

        class Servidor(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def contesta(self, codigo: int, cuerpo: bytes, tipo: str = "application/json"):
                self.send_response(codigo)
                self.send_header("Content-Type", tipo)
                self.send_header("Content-Length", str(len(cuerpo)))
                self.end_headers()
                self.wfile.write(cuerpo)

            def do_GET(self):
                u, q = urlparse(self.path), parse_qs(urlparse(self.path).query)
                falso.visto.append({"ruta": u.path, "clave": bool(self.headers.get("X-Api-Key") or self.headers.get("Authorization"))})
                if u.path == "/voices":
                    desde = next((i + 1 for i, v in enumerate(falso.voces) if v["id"] == (q.get("starting_after") or [""])[0]), 0)
                    lote = falso.voces[desde:desde + 20]                 # a trozos, como el de verdad
                    return self.contesta(200, json.dumps({"data": lote, "has_more": desde + 20 < len(falso.voces)}).encode())
                m = re.fullmatch(r"/(voices|muestras)/([0-9a-f-]{36})", u.path)
                v = next((v for v in falso.voces if m and v["id"] == m.group(2)), None)
                if not v:
                    return self.contesta(404, b'{"error": "not found"}')
                if m.group(1) == "voices":
                    con = "preview_file_url" in (q.get("expand[]") or [])
                    sin = v["name"] == "Voz Atenta"                      # una sin muestra: el campo puede venir vacío
                    return self.contesta(200, json.dumps({**v, **({"preview_file_url": None if sin else f"{falso.url}/muestras/{v['id']}"} if con else {})}).encode())
                pcm = locucion("Una muestra de esta voz.")[0]
                cab = struct.pack("<4sI4s4sIHHIIHH4sI", b"RIFF", 36 + len(pcm), b"WAVE", b"fmt ", 16, 1, 1, SR, SR * 2, 2, 16, b"data", len(pcm))
                return self.contesta(200, cab + pcm, "audio/wav")

            def do_POST(self):
                d = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
                falso.visto.append({"ruta": self.path, "clave": bool(self.headers.get("X-Api-Key")), "transcript": d.get("transcript"),
                                    "voz": next((v["name"] for v in falso.voces if v["id"] == (d.get("voice") or {}).get("id")), None), "idioma": d.get("locale") or d.get("language")})
                if self.path != "/tts/sse":
                    return self.contesta(404, b"{}")
                pcm, w, a, b = locucion(d["transcript"])
                evs = [{"type": "chunk", "data": base64.b64encode(pcm).decode()}, {"type": "timestamps", "word_timestamps": {"words": w, "start": a, "end": b}}]
                if d.get("add_phoneme_timestamps") and falso.visto[-1]["idioma"] not in ("sv", "sv-SE"):
                    evs.append({"type": "phoneme_timestamps", "phoneme_timestamps": fonemas(w, a)})
                evs.append({"type": "done"})
                return self.contesta(200, "".join(f"data: {json.dumps(e)}\n\n" for e in evs).encode(), "text/event-stream")

        self.servidor = ThreadingHTTPServer(("127.0.0.1", 0), Servidor)
        self.url = f"http://127.0.0.1:{self.servidor.server_address[1]}"
        threading.Thread(target=self.servidor.serve_forever, daemon=True).start()

    def entorno(self, cache: Path) -> dict[str, str]:
        return {"FABRICA_CARTESIA_API": self.url, "CARTESIA_API_KEY": "clave-de-mentira", "FABRICA_CACHE": str(cache)}

    def solo_yo(self, idiomas) -> None:
        if idiomas.API != self.url:
            sys.exit(f"esta prueba iba a llamar a {idiomas.API}: pon el entorno antes de importar herramientas/")

    def pedidas(self, ruta: str) -> list[dict]:
        return [x for x in self.visto if x["ruta"].startswith(ruta)]

    def quita(self, nombre: str) -> None:
        self.voces = [v for v in self.voces if v["name"].lower() != nombre.lower()]

    def apaga(self) -> None:
        self.servidor.shutdown()
        self.servidor.server_close()
