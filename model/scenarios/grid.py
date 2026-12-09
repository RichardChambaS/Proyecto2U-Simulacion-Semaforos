from __future__ import annotations

from typing import List, Tuple


def generar_malla_factible(
    ciclos: List[int] | None = None,
    tiempo_perdido_L: float = 10.0,
    g1_min: float = 15.0,
    g2_min: float = 15.0,
    proporciones_g1: Tuple[float, ...] = (0.40, 0.50, 0.55, 0.60, 0.65, 0.70),
) -> List[Tuple[float, float, float]]:
    if ciclos is None:
        ciclos = [50, 60, 70, 80, 90, 100, 120, 140]

    malla: List[Tuple[float, float, float]] = []
    vistos: set[Tuple[float, float]] = set()

    for c in ciclos:
        verde_disponible = c - tiempo_perdido_L
        if verde_disponible < g1_min + g2_min:
            continue
        for prop in proporciones_g1:
            g1 = round(verde_disponible * prop)
            g2 = verde_disponible - g1
            if g1 >= g1_min and g2 >= g2_min and (float(c), float(g1)) not in vistos:
                vistos.add((float(c), float(g1)))
                malla.append((float(c), float(g1), float(g2)))

    malla.sort(key=lambda x: (x[0], x[1]))
    return malla
