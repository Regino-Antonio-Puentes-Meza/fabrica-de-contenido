"""Una cala, solo con palabras: tres vecinas que charlan en la arena, uno que coge una ola detrás y una lancha que pasa.

El sitio no está hecho de antes: sale de la frase de `ob.lugar`, con su mar. Lo que falta en la librería (la tabla, la lancha) sale como un bulto rayado y queda pedido."""
SEGUNDOS, SEMILLA = 8, 4


def haz(ob):
    ob.lugar("una cala con palmeras altas, dos chozas a la derecha y colinas al fondo"); ob.cielo((0, "mediodia"))
    ana, eva, luz = ob.persona("mujer de 35 años, vestido de verano", "ana"), ob.persona("mujer de 42 años, blusa y falda", "eva"), ob.persona("mujer de 50 años, vestido largo", "luz")
    leo = ob.persona("hombre de 30 años, bermuda de baño", "leo"); leo.sube_a("tabla de surf")
    ob.corros(ana, eva, luz, mira=leo); ob.flota("lancha", velocidad=4)
