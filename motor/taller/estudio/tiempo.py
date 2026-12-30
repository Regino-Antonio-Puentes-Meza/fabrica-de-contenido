"""El tiempo que hace y la hora, en datos: lo que usa `clima.py` para montar el cielo, y lo que tiene que saber quien solo lee una escena (`pedido.py`, `valida.py`). Sin Blender."""
import numpy as np

# altura del sol en grados, color del sol, y del horizonte y del cenit con cielo despejado
HORAS = {"amanecer": (6, "#ffb98a", "#ffc9a0", "#6f8fc0"), "manana": (32, "#fff0d8", "#cfe3f2", "#4f86c6"), "mediodia": (66, "#fffaf0", "#d6e8f4", "#3f7cc4"), "tarde": (30, "#ffe2b8", "#dfe3e0", "#5b8cc4"), "atardecer": (7, "#ff9a5a", "#ffb27c", "#5d6fa6"), "noche": (35, "#9db8e8", "#1b2740", "#070c18")}
# sol, tamaño del sol en grados, cielo, cuánto cubren las nubes, niebla
CONDICION = {"soleado": (4.2, 0.6, 0.85, 0.15, 0.0), "despejado": (4.2, 0.6, 0.85, 0.0, 0.0), "nublado": (0.9, 25, 0.95, 0.95, 0.004), "lluvia": (0.8, 30, 1.05, 1.0, 0.008), "tormenta": (0.25, 40, 0.5, 1.0, 0.018), "niebla": (0.5, 40, 0.9, 1.0, 0.035), "nevada": (0.7, 35, 1.0, 1.0, 0.012)}
SINONIMO = {"lluvioso": "lluvia", "lloviendo": "lluvia", "llovizna": "lluvia", "nieve": "nevada", "nevando": "nevada", "nieva": "nevada", "ventisca": "nevada", "nevado": "nevada", "sol": "soleado", "nubes": "nublado", "cubierto": "nublado", "claro": "despejado", "dia": "mediodia", "ocaso": "atardecer", "anochecer": "atardecer", "puesta_de_sol": "atardecer", "alba": "amanecer", "madrugada": "amanecer", "medio_dia": "mediodia"}


def lee(cl, avisos):
    from variacion import limpio
    c, h = (SINONIMO.get(limpio(x), limpio(x)) for x in (cl.get("condicion") or "soleado", cl.get("hora_dia") or "tarde"))
    if c not in CONDICION: avisos.append(f"clima «{c}»: no lo conozco; queda nublado"); c = "nublado"
    if h not in HORAS: avisos.append(f"hora «{h}»: no la conozco; queda la tarde"); h = "tarde"
    return c, h, float(np.clip(cl.get("intensidad", 0.6), 0, 1))
