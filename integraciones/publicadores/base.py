"""El contrato de un publicador: cómo se conecta la cuenta de un canal a una red y cómo se le sube un vídeo.

Un publicador nuevo es un fichero de esta carpeta, con el nombre de la plataforma (`youtube.py` para la de
herramientas/plataformas/youtube.py), con una clase que hereda de Publicador. Ninguno está escrito todavía: el diseño
completo (las cuentas OAuth, dónde van los tokens, la cola y sus estados) está en integraciones/LEEME.md.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Tokens:
    """Lo que devuelve una red al conectar una cuenta. Va a panel/datos/conexiones/ (0600) y nunca al navegador."""
    acceso: str
    refresco: str = ""
    caduca: float = 0.0                    # epoch; 0: no caduca
    cuenta: str = ""                       # el nombre o id de la cuenta en la red (esto sí se enseña)
    alcances: tuple[str, ...] = ()
    extra: dict = field(default_factory=dict)


@dataclass
class Pieza:
    """Lo que se publica: el máster y el texto de esa plataforma, ya preparado por herramientas/publicacion.py."""
    video: Path
    mp4: Path
    titulo: str
    texto: str                             # con los hashtags, la firma del canal y los créditos
    privacidad: str = "publico"            # publico · oculto · privado (lo que la red admita)


@dataclass
class Resultado:
    """`estado`: publicado · procesando (la red lo está tragando) · borrador (subido, se publica desde la app) ·
    fallo (se puede reintentar) · incierto (se cortó a mitad: NO se reintenta solo)."""
    estado: str
    id_externo: str = ""
    url: str = ""
    error: str = ""
    reintentable: bool = True


class Publicador:
    OBLIGATORIOS = ("clave", "alcances")
    clave: str = ""                        # la de su plataforma (herramientas/plataformas/<clave>.py)
    alcances: tuple[str, ...] = ()         # los permisos OAuth que pide, los mínimos
    claves_app: tuple[str, ...] = ()       # el id y el secreto de la aplicación OAuth (herramientas/claves.py)

    # -- conectar una cuenta
    def url_autorizacion(self, state: str, vuelta: str) -> str:
        """Adonde se manda a quien conecta su cuenta. `state`: de un solo uso, ligado a su sesión. `vuelta`: la URL
        pública del panel que recibe el código (NOCTURNO_URL_PUBLICA + /api/conexiones/<clave>/vuelta)."""
        raise NotImplementedError

    def canjea(self, codigo: str, vuelta: str) -> Tokens:
        """El código de la vuelta, por los tokens."""
        raise NotImplementedError

    def refresca(self, tokens: Tokens) -> Tokens:
        """Tokens nuevos antes de que caduquen los de ahora."""
        raise NotImplementedError

    # -- publicar
    def publica(self, pieza: Pieza, tokens: Tokens) -> Resultado:
        """Sube y publica (o deja como borrador, si la red solo deja eso). Si se corta a mitad, `incierto`."""
        raise NotImplementedError

    def consulta(self, resultado: Resultado, tokens: Tokens) -> Resultado:
        """Cómo va algo que quedó en `procesando` (o en `incierto`, si la red deja buscarlo)."""
        raise NotImplementedError
