"""Una toma aérea: un dron ve entero algo que va en marcha y se acerca sin cortar. Cambia QUE por carro, camion, moto, autobus, barco, avion… y vale igual."""
SEGUNDOS = 4
QUE, PAISAJE = "tren", "campo seco"      # de marcha.py: MODELOS o la librería, y PAISAJES


def haz(ob):
    V = ob.marcha(QUE, paisaje=PAISAJE)
    ob.cielo((0, "mediodia"))
    ob.planos({"de": 0, "plano": "aerea", "a": V})
