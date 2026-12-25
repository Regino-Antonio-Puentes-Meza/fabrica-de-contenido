"""La cola de publicación: los estados y las reglas, sin nada que publique todavía (integraciones/LEEME.md).

Cada publicación es una fila de un registro que solo se añade (panel/datos/publicaciones.jsonl). `siguiente()` dice qué
hacer con una fila según su estado y sus intentos; quien lo use (el bucle del panel, cuando haya publicadores) hará lo que
diga y añadirá la fila nueva. Así las reglas se prueban sin red.
"""
from __future__ import annotations

ESTADOS = ("pendiente", "subiendo", "procesando", "borrador", "publicado", "fallo", "incierto")
FINALES = ("publicado", "borrador")
ESPERAS = (60, 300, 1800, 7200)            # segundos antes de cada reintento de un fallo; después, se queda en fallo


def siguiente(fila: dict, ahora: float) -> tuple[str, float]:
    """(qué toca: «nada» · «subir» · «consultar» · «reintentar» · «persona», cuándo en epoch).
    `fila`: {estado, intentos, cuando, reintentable}."""
    estado, intentos, cuando = fila.get("estado"), int(fila.get("intentos") or 0), float(fila.get("cuando") or ahora)
    if estado not in ESTADOS:
        raise ValueError(f"estado desconocido: {estado}")
    if estado in FINALES:
        return "nada", ahora
    if estado == "pendiente":
        return "subir", ahora
    if estado == "subiendo":                  # una fila que se quedó en «subiendo»: el proceso murió a mitad
        return "persona", ahora                # → se apunta como incierto: nunca se sube dos veces sin que alguien mire
    if estado == "procesando":
        return "consultar", cuando + 60
    if estado == "incierto":
        return "persona", ahora
    # fallo
    if not fila.get("reintentable", True) or intentos >= len(ESPERAS):
        return "persona", ahora
    return "reintentar", cuando + ESPERAS[intentos]
