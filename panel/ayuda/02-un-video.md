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

## La prueba y el vídeo final

Hasta que el vídeo final está pintado entero, lo que enseña la ficha es la **prueba**: lleva su letrero, y no se puede publicar ni pedirle cambios. Si ya
no falta más que pintarlo, el vídeo sale como **Pendiente de render final** y dice por qué: espera tu permiso, se paró, o faltan fotogramas. «Terminado» quiere decir
que la fábrica ha contado los fotogramas del máster y son los del vídeo entero, todos pintados y de la última versión de la escena.

**En el «3D realista», una escena mal cogida no llega al final.** Cada escena se revisa al montarla: que lo que alguien tiene en la mano no flote ni se le clave, que nadie atraviese una mesa ni a otro, y que lo que está
encima de algo lo esté de verdad. Con un solo fallo que se vea, el vídeo sigue como **Pendiente de render final** y dice que **requiere corrección** y en qué escena, y el render final no empieza ni gasta nada hasta que se arregle. Lo arregla quien
hace el vídeo; si es cómo se coge una cosa, casi siempre se corrige solo, y queda aprendido para los siguientes. Si lo miras y te parece bien como está, lo decides tú:
`python herramientas/realista.py acepta <vídeo> <acto> "por qué"`.

Cuando el final está listo **ocupa el sitio de la prueba él solo**: no hay que volver a mezclar ni a pedir nada, y te llega el aviso de vídeo terminado. Los
fotogramas de la prueba no valen para el final, porque se pintan con menos calidad. A los **tres días** se borra lo que dejó, y en la carpeta del vídeo queda apuntado qué y cuándo
(`limpieza.log`). Los fotogramas del vídeo final se guardan: con ellos, un cambio en una escena no obliga a pintar las demás.

## Revisar el guion

Al encender «Revisar guion» eliges qué se prepara antes de pararse:

- **Solo texto**: escribe y comprueba el guion, y se para sin gastar en la voz. En su ficha lo cambias, eliges voces y pulsas
  **Guardar texto**, **Guardar y grabar voz** (para oírlo antes) o **Generar vídeo**, que graba la voz y sigue hasta el final.
- **Texto y voz**: se para con las dos cosas hechas. Es lo que hace también la programación por defecto.

De las dos maneras, nada se gasta en imagen sin que lo veas.

## Los tiempos de la tarjeta

Cada vídeo lleva a la vista lo **transcurrido** (solo el trabajo, sin las esperas), lo **restante**, con el total estimado debajo, y la
hora a la que **termina**. Lo que falta es una estimación: sale de lo que tardaron aquí los vídeos anteriores y se corrige sola.

## Quién habla: narrador, diálogo o diálogo con narrador

En el Estudio, el menú de las voces empieza por **quién habla**; el perfil del canal pone lo de partida (Configuración →
Canal → Voces):

- **Narrador**: una voz cuenta la historia (sin elegir ninguna, la de la casa).
- **Diálogo**: los personajes actúan la escena y hablan entre ellos. No es una historia narrada y repartida entre voces; si el guion
  sale así, no se graba y el agente lo reescribe.
- **Diálogo con narrador**: la primera voz es la del narrador y las demás, de los personajes.

En un diálogo **no hace falta elegir voces**. Los [personajes principales](#/ayuda/personajes) llevan la suya, y a los demás
se les busca una de su sexo, su edad y su papel: una mujer habla con voz de mujer y un hombre, con voz de hombre. El menú
enseña quién habla y con qué voz. Si un personaje es de otro sitio, lleva una voz con su acento, dentro del idioma del vídeo; el triángulo toca una muestra, que no gasta. Si eliges alguna, **habla seguro**: si el guion se
la deja, el vídeo se para al grabar la voz, antes de gastar nada en imagen, y el agente arregla el guion.

En **Guion y voz**, cada personaje tiene su fila, con la voz que lleva y por qué. Ahí se cambia, y **Guardar y regrabar voz**
solo vuelve a pagar las frases que cambian. Una voz de otro sexo se respeta si la eliges tú, y queda avisado. La de un
[muñeco](#/ayuda/personajes/los-munecos) es parte de él: su fila la enseña, y solo se cambia en su ficha.

**Los labios** siguen las letras de cada palabra, en cualquier idioma, y cada personaje mueve la boca solo con lo suyo. Antes de dar
el vídeo por bueno se comprueba contra el sonido: con más de 2 fotogramas de diferencia, el control de calidad falla.

Al lado del modelo está el **estilo**: **2D**
es el de siempre; **3D** son los mismos personajes con cuerpo, que se giran, andan de perfil y se miran al hablar, y es donde salen
los [muñecos de la casa](#/ayuda/personajes/los-munecos) y los [escenarios guardados](#/ayuda/escenarios). **3D realista**
son personas casi de verdad, con telas, luz y clima, que se inventan a partir de una frase. El sitio también: una playa con palmeras,
un bosque nevado o la plaza de un pueblo, con su agua y su mar.

El estilo **3D detallado** se quitó el 31-12-2026. Lo que lo pedía va en 3D, y el panel lo dice; un vídeo con la escena ya escrita acaba en
el suyo.

Si en el Estudio el 3D realista sale con «Aquí no», a este servidor le falta Blender; al pasar por encima dice qué.

{{formato/CONTENIDOS.md § Varios personajes con voz propia}}

## Dónde se pinta el 3D realista

Lo pinta Blender, fotograma a fotograma, y eso son horas y no minutos. Hay dos sitios:

- **En este equipo**, lo de partida: gratis, y los vídeos van de uno en uno. El Estudio dice cuánto tardaría aquí. Mientras se
  hace un vídeo, la fábrica le pide al ordenador que no se suspenda por no tocarlo. Si es un portátil, déjalo enchufado y con la
  tapa abierta. Si aun así se para, al volver sigue por donde iba.
- **En máquinas alquiladas** de Vast.ai, varias a la vez. Cuántas lo decide la fábrica según lo que dura el vídeo: unas 3 para 5 segundos, 5 para 15 y 10 para un minuto.
  Uno de un minuto son alrededor de media hora y de medio dólar, contando la previa. **No se alquila nada hasta que dices que
  sí**. Con la escena hecha, el vídeo se para («Espera tu permiso», o «Pendiente de render final» si ya solo falta el final) y su ficha enseña lo que costaría y lo que tardaría. Pones
  lo más que puede gastar y pulsas **Alquilar y pintar**, o **Pintar en este equipo**. Con la previa te dice también lo que
  será luego el vídeo final: si el permiso da para los dos, no vuelve a preguntar.

El sitio de partida se elige en Configuración → Modelo y costes. En la ficha se cambia cuando quieras, también a mitad: lo que ya
está pintado vale. Mientras pinta, el agente descansa (no gasta cupo) y la ficha dice cuántos fotogramas lleva y cuánto falta. Si se corta,
sigue por donde iba. Y si es Blender el que se cierra (suele ser por falta de memoria), la fábrica lo vuelve a abrir sola.

## Pedir un cambio a un vídeo terminado

En su ficha, **Feedback**: escribe lo que quieres cambiar. El agente toca lo mínimo (un plano, la música, una frase) y
rehace solo lo necesario.

## Lo que se cuenta, en el formato de siempre

{{formato/BIBLIA.md § 1. El formato en cuatro líneas}}
