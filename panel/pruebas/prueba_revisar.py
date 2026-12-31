"""    python panel/pruebas/prueba_revisar.py

Revisar el guion antes de gastar: solo el texto o el texto con su voz (hasta qué puerta llega cada encargo y cuándo sale «Para revisar»), y los
tiempos que enseña la tarjeta de cada vídeo: lo que lleva, lo que falta (también en cola, en espera o por revisar) y cuándo acabó. Sin Claude, sin
Cartesia y sin red: los vídeos son carpetas con los ficheros que dejaría cada puerta."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
T = Path(tempfile.mkdtemp(prefix="fabrica-revisar-"))
os.environ.update(NOCTURNO_DATOS=str(T / "datos"), HOME=str(T), USERPROFILE=str(T), FABRICA_SIN_MAQUINAS="1", FABRICA_CACHE=str(T / "cache"))
sys.path.insert(0, str(AQUI.parent))
sys.stdout.reconfigure(encoding="utf-8")

import trabajos  # noqa: E402
import videos  # noqa: E402

trabajos.VIDEOS = videos.VIDEOS = T / "videos"
fallos = []
GUION = "[ANA] " + "¿Me lo vendes o no me lo vendes? " * 5 + "\n[LUIS] " + "No está en venta, y lo sabes de sobra. " * 4 + "\n"


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


class Costes:
    uso: dict = {}


cola = trabajos.Trabajos(None, Costes())
estados = videos.Estados(cola, None)
cola.estados = estados


def video(nombre: str, *ficheros: str, **trabajo) -> Path:
    v = trabajos.VIDEOS / nombre
    v.mkdir(parents=True)
    (v / "encargo.json").write_text(json.dumps({"nombre": nombre, "idioma": "es-MX", "nicho": "prueba", "idea": "una prueba", "modelo": "claude-opus-5-5",
                                                "duracion_max": 59.5, "voces": {"modo": "dialogo", "narrador": "", "reparto": []}}), encoding="utf-8")
    for f in ficheros:
        (v / f).parent.mkdir(exist_ok=True)
        (v / f).write_text(GUION if f == "guion.txt" else "x", encoding="utf-8")
    cola.d[nombre] = {"origen": "panel", "estado": "fin", "lanzado": time.time() - 600, **trabajo}
    return v


def fallo(hace, *a, **k) -> str:
    try:
        hace(*a, **k)
    except trabajos.ErrorTrabajo as e:
        return str(e)
    return ""


try:
    print("Hasta dónde llega cada encargo")
    comprueba("solo texto para en el guion; con voz, en la voz; y entero, al final", trabajos.HASTA == {"texto": 2, "guion": 3, "todo": 8}, trabajos.HASTA)
    comprueba("el Estudio puede pedirlo", trabajos.limpia_ideas([{"texto": "x", "modo": "texto"}]) == [{"texto": "x", "modo": "texto"}])

    print("Solo el texto")
    texto = ("investigacion.md", "guion.txt", "guion.md")
    r = estados.resumen(video("a-medias", *texto, hasta=2, modo="texto"))
    comprueba("con el guion escrito pero sin verificar, aún no está para revisar", r["estado"] != "revision", r["estado"])
    v = video("texto", *texto, "verificacion.md", hasta=2, modo="texto")
    r = estados.resumen(v)
    comprueba("verificado, sale para revisar, sin voz", r["estado"] == "revision" and 3 not in r["hitos"] and r["revisa"] == "texto", (r["estado"], r["hitos"], r["revisa"]))
    comprueba("y se puede editar", estados.detalle("texto")["editable"])
    comprueba("dice lo que faltaría para el vídeo entero", r["eta_min"] is None and r["falta_min"] and r["falta_min"] > 20, r["falta_min"])
    r = estados.resumen(video("seguia", *texto, "verificacion.md", hasta=8, modo="todo"))
    comprueba("uno que iba a hacerse entero y se paró ahí no se da por listo para revisar", r["estado"] != "revision", r["estado"])

    nuevo = GUION.replace("de sobra", "muy bien")
    cola.guarda_guion("texto", nuevo, quienes={"ana": "laura"}, grabar=False)
    comprueba("el guion se guarda sin grabar: ni voz, ni «grabando»", (v / "guion.txt").read_text(encoding="utf-8").strip() == nuevo.strip()
              and cola.d["texto"]["estado"] == "fin" and not (v / "voz").exists(), cola.d["texto"])
    comprueba("con la voz elegida para cada uno, y avisando a quien siga de que la voz no está grabada",
              json.loads((v / "encargo.json").read_text(encoding="utf-8"))["voces"]["reparto"] == [{"personaje": "Ana", "voz": "laura"}]
              and "aún no está grabada" in (v / "ESTADO.md").read_text(encoding="utf-8"))
    comprueba("y sigue para revisar", estados.resumen(v)["estado"] == "revision")
    cola.accion("texto", "generar_video")
    comprueba("«Generar vídeo» desde ahí sigue hasta el final, con la voz incluida", cola.d["texto"]["estado"] == "en_cola" and cola.d["texto"]["hasta"] == 8, cola.d["texto"])
    comprueba("en cola también dice lo que falta", (estados.resumen(v)["falta_min"] or 0) > 20)

    print("El texto con su voz")
    v = video("voz", *texto, "verificacion.md", "voz/voz.wav", "voz/palabras.json", hasta=3, modo="guion")
    r = estados.resumen(v)
    comprueba("como siempre: para revisar, con la voz hecha", r["estado"] == "revision" and 3 in r["hitos"] and r["revisa"] == "guion", (r["estado"], r["revisa"]))
    comprueba("con voz no se puede guardar solo el texto: dirían cosas distintas", "vuelve a grabarla" in fallo(cola.guarda_guion, "voz", nuevo, grabar=False))
    cola.d["a-medias"].pop("hasta")
    cola.accion("a-medias", "reanudar")
    comprueba("reanudar uno de solo texto no se pasa del texto", cola.d["a-medias"]["hasta"] == 2, cola.d["a-medias"])
    v = video("borrador", estado="nuevo")
    cola.d["borrador"].pop("lanzado")
    comprueba("a uno sin empezar se le puede pedir solo el guion", "generar_texto" in estados.resumen(v)["acciones"], estados.resumen(v)["acciones"])
    cola.accion("borrador", "generar_texto")
    comprueba("y para ahí", cola.d["borrador"]["hasta"] == 2)

    print("Los tiempos de la tarjeta")
    v = video("corre", estado="corriendo", pid=os.getpid(), hasta=8)
    (v / "progreso.log").write_text(f"\n===== sesión 1 · {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(time.time() - 600))} · claude-opus-5-5 =====\n"
                                    f"{time.strftime('%H:%M:%S')} hace algo\n", encoding="utf-8")
    r = estados.resumen(v)
    comprueba("trabajando: lo que lleva, desde cuándo y lo que falta", r["estado"] == "trabajando" and 9 <= r["minutos"] <= 11 and abs(r["empezo"] - (time.time() - 600)) < 5
              and r["falta_min"] == r["eta_min"] > 5 and r["acabo"] is None, {k: r[k] for k in ("estado", "minutos", "empezo", "falta_min", "eta_min", "acabo")})
    v = video("hecho", *texto, "voz/voz.wav", "voz/palabras.json", "planos.md", "INFORME.md", hasta=8)
    (v / "renders").mkdir()                                    # un máster de verdad: con uno roto no estaría terminado (entrega.py)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=s=1080x1920:r=30", "-frames:v", "30", "-preset", "ultrafast", str(v / "renders" / "hecho.mp4")], check=True)
    r = estados.resumen(v)
    comprueba("terminado: cuándo acabó, y nada por hacer", r["acabo"] and abs(r["acabo"] - time.time()) < 60 and r["falta_min"] is None, {k: r[k] for k in ("estado", "acabo", "falta_min")})
finally:
    shutil.rmtree(T, ignore_errors=True)

print("\n" + ("TODO BIEN" if not fallos else f"{len(fallos)} FALLOS: " + "; ".join(fallos)))
sys.exit(1 if fallos else 0)
