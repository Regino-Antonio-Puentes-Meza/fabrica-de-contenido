# Cómo se hace un vídeo

Cada vídeo vive en su carpeta (`videos/<nombre>/`) y lo hace un agente de Claude de principio a fin, siguiendo un
procedimiento con **puertas**: no pasa a la siguiente hasta que lo suyo está bien.

## Los pasos que ves en la ficha

| Paso | Qué hace | Lo que deja |
|---|---|---|
| Historia | Busca la historia (o la de tu idea) y comprueba cada dato en dos fuentes | `investigacion.md` |
| Guion | Escribe el guion y un verificador repasa cada afirmación | `guion.txt` |
| Voz | Locuta el guion con Cartesia, palabra a palabra con su tiempo | `voz/voz.wav` |
| Animación | Decide cada plano, construye los decorados y anima cada acto | la escena |
| Sonido | Elige la música y un efecto por cada cosa que pasa | la mezcla |
| Revisión | Renderiza una prueba, tres críticos la miran, se corrige, y el render final | el máster |

Al acabar, el máster está en su ficha, con un texto para cada plataforma y un informe de lo hecho y lo gastado.

## Revisar el guion

Si encargas con «Revisar el guion», el vídeo se para con el guion y la voz hechos: los lees, cambias lo que quieras y
pulsas **Generar vídeo**. Es lo que hace también la programación por defecto: nada se gasta en imagen sin que lo veas.

## Pedir un cambio a un vídeo terminado

En su ficha, **Feedback**: escribe lo que quieres cambiar. El agente toca lo mínimo (un plano, la música, una frase) y
rehace solo lo necesario.

## Lo que se cuenta, en el formato de siempre

{{formato/BIBLIA.md § 1. El formato en cuatro líneas}}
