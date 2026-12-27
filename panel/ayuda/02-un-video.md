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

## Quién habla: narrador, diálogo o diálogo con narrador

En el Estudio, el menú de las voces empieza por **quién habla**; el perfil del canal pone lo de partida (Configuración →
Canal → Voces):

- **Narrador**: una voz cuenta la historia (sin elegir ninguna, la de la casa).
- **Diálogo**: los personajes hablan entre ellos. Una voz por personaje, al menos dos, en el orden en que hablan; si
  quieres, ponles nombre.
- **Diálogo con narrador**: la primera voz es la del narrador y las demás, de los personajes.

En un diálogo **habla cada voz que elijas**: si el guion se deja una, el vídeo se para al grabar la voz, antes de gastar
nada en imagen, y el agente arregla el guion. Al lado del modelo está el **estilo**: **2D**
es el de siempre; **3D** son los mismos personajes con cuerpo, que se giran, andan de perfil y se miran al hablar;
**3D detallado** son personas y animales modelados, con dedos, gestos de cara y movimiento de verdad (andan, se sientan, cogen
cosas), a elegir entre ocho personas, un perro, un gato y un pájaro.

{{formato/CONTENIDOS.md § Varios personajes con voz propia}}

## Pedir un cambio a un vídeo terminado

En su ficha, **Feedback**: escribe lo que quieres cambiar. El agente toca lo mínimo (un plano, la música, una frase) y
rehace solo lo necesario.

## Lo que se cuenta, en el formato de siempre

{{formato/BIBLIA.md § 1. El formato en cuatro líneas}}
