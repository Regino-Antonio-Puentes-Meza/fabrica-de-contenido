"""YouTube Shorts: la plataforma principal de la fábrica (el dueño, 25-12-2026)."""
PLATAFORMA = {
    "clave": "youtube",
    "nombre": "YouTube Shorts",
    "orden": 1,
    "principal": True,
    "texto": 5000,
    "hashtags": (1, 3),
    "titulo": 100,
    "vertical": True,
    # la API de datos de YouTube (videos.insert) sube y publica; desde noviembre de 2026 un proyecto sin verificar ya no
    # queda limitado a vídeos privados (developers.google.com/youtube/data/revision_history)
    "publicar": "api",
    "nota": "La principal: va marcada por defecto. Lleva título (hasta 100 caracteres).",
}
