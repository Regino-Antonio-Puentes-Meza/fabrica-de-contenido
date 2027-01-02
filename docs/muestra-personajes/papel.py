"""Dirección 3, «Recortes»: los volúmenes de la dirección 2, cortados en hojas de papel puestas una delante de otra."""
from functools import partial

import semillas

TODOS = {n: partial(f, papel=True) for n, f in semillas.TODOS.items()}
