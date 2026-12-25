"""TikTok."""
PLATAFORMA = {
    "clave": "tiktok",
    "nombre": "TikTok",
    "orden": 2,
    "principal": False,
    "texto": 2200,
    "hashtags": (3, 5),
    "titulo": 0,
    "vertical": True,
    # su API de publicación directa, sin auditoría, solo publica en privado, y sus normas no admiten herramientas para subir
    # a cuentas propias (developers.tiktok.com/docs/en/content-sharing-guidelines): se sube como borrador y se publica en la app
    "publicar": "borrador",
    "nota": "Se sube como borrador y lo publicas tú desde la app de TikTok.",
}
