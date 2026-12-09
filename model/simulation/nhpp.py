from __future__ import annotations

from typing import List, Tuple

from model.domain.entities import EscenarioExperimental
from model.domain.results import ResultadoLlegadasNHPP
from model.rng.transformada_inversa import GeneradorTransformadaInversa


def generar_llegadas_nhpp(
    escenario: EscenarioExperimental,
    rng: GeneradorTransformadaInversa,
) -> ResultadoLlegadasNHPP:
    t_fin = escenario.horizonte_T
    lam1_max, lam2_max = escenario.lambda_max_vs()

    tramos_seg = [
        (
            tr.hora_inicio * 3600.0,
            tr.hora_fin * 3600.0,
            tr.tasa_via_1_vh / 3600.0,
            tr.tasa_via_2_vh / 3600.0,
        )
        for tr in escenario.tramos
    ]

    def _simular_via(lam_max: float, idx_tasa: int) -> Tuple[List[float], int]:
        if lam_max == 0.0:
            return [], 0
        llegadas: List[float] = []
        candidatos = 0
        t = 0.0
        idx_tramo = 0
        n_tramos = len(tramos_seg)
        inv_lam_max = 1.0 / lam_max

        while True:
            t += rng.exponencial(lam_max)
            if t >= t_fin:
                break
            candidatos += 1
            while idx_tramo + 1 < n_tramos and t >= tramos_seg[idx_tramo][1]:
                idx_tramo += 1
            lam_t = tramos_seg[idx_tramo][idx_tasa]
            if lam_t >= lam_max:
                llegadas.append(t)
            else:
                u2 = rng.uniforme_01()
                if u2 <= lam_t * inv_lam_max:
                    llegadas.append(t)
        return llegadas, candidatos

    llegadas_1, cand_1 = _simular_via(lam1_max, 2)
    llegadas_2, cand_2 = _simular_via(lam2_max, 3)

    return ResultadoLlegadasNHPP(
        tiempos_via_1=llegadas_1,
        tiempos_via_2=llegadas_2,
        candidatos_via_1=cand_1,
        candidatos_via_2=cand_2,
    )
