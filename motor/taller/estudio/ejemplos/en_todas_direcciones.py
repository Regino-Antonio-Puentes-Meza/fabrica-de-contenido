"""Banco de pruebas de andar: de frente, de lado, de espaldas y en diagonal sin dejar de mirar al mismo sitio, dirigida con un vector (x, y) como
el de una palanca, y con la cabeza siguiendo a una bola que se mueve. Es para mirar el movimiento, no para un vídeo."""
import generadores as GE
import cambios as CA

SEGUNDOS, TAMANO, SEMILLA = 11.5, (1080, 1080), 5


def haz(ob):
    lugar = ob.col("Lugar"); claro, oscuro = GE.material("Losa clara", "#9a9ca0"), GE.material("Losa oscura", "#84868b")
    for x in range(-8, 9):
        for y in range(-8, 9): GE.caja("Losa", lugar, (0.5, 0.5, 0.05), (x * 0.5, y * 0.5, -0.025), claro if (x + y) % 2 else oscuro)
    ella = ob.persona("ref_mujer"); bola = GE.bulto("Bola", lugar, 0.09, (-1.6, -2.4, 1.5), GE.material("Rojo bola", "#d8432f"), ob.az, 0.0)
    ella.mueve([("dirige", {"vector": [(0.3, (0, 1)), (2.3, (-1, 0)), (4.3, (1, 0)), (6.3, (0, -1)), (8.3, (0.7, 0.7)), (10.2, (0, 0))], "seg": SEGUNDOS})], (0, 1.2))
    CA.clave(bola, "location", [(0, (-1.6, -2.4, 1.5)), (6, (1.8, -2.4, 1.6)), (11, (-1.0, -2.4, 1.5))]); ella.atiende(bola, (1.0, 1), (10.0, 0))
    ob.cielo((0, "mediodia")); ob.camara([(0, (2.6, -5.2, 1.6), (0, 0, 0.85), 40), (SEGUNDOS, (2.6, -5.2, 1.6), (0, 0, 0.85), 40)], ella.foco)
