from __future__ import annotations

from typing import Tuple

from model.domain.results import ResultadoWebster


INF = float("inf")


def calcular_demora_webster_acceso(
    C: float,
    g_i: float,
    q_i_vs: float,
    s_i_vs: float,
) -> Tuple[float, float, float]:
    phi_i = g_i / C
    capacidad = phi_i * s_i_vs
    x_i = q_i_vs / capacidad if capacidad > 0 else INF
    if x_i >= 1.0 or q_i_vs <= 0.0:
        return phi_i, x_i, INF

    termino_uniforme = (C * (1.0 - phi_i) ** 2) / (2.0 * (1.0 - phi_i * x_i))
    termino_aleatorio = (x_i ** 2) / (2.0 * q_i_vs * (1.0 - x_i))
    termino_correccion = 0.65 * ((C / (q_i_vs ** 2)) ** (1.0 / 3.0)) * (x_i ** (2.0 + 5.0 * phi_i))
    d_i = max(0.0, termino_uniforme + termino_aleatorio - termino_correccion)
    return phi_i, x_i, d_i


def calcular_webster_en_politica(
    q1_vh: float,
    q2_vh: float,
    s1_vh: float,
    s2_vh: float,
    C: float,
    g1: float,
    L: float = 10.0,
    horizonte_T: float = 86400.0,
) -> ResultadoWebster:
    y1 = q1_vh / s1_vh
    y2 = q2_vh / s2_vh
    Y_total = y1 + y2
    g2 = C - L - g1

    q1_vs = q1_vh / 3600.0
    q2_vs = q2_vh / 3600.0
    s1_vs = s1_vh / 3600.0
    s2_vs = s2_vh / 3600.0

    phi1, x1, d1 = calcular_demora_webster_acceso(C, g1, q1_vs, s1_vs)
    phi2, x2, d2 = calcular_demora_webster_acceso(C, g2, q2_vs, s2_vs)

    q_tot_vs = q1_vs + q2_vs
    factible = x1 < 1.0 and x2 < 1.0 and d1 < INF and d2 < INF
    if factible and q_tot_vs > 0.0:
        d_pond = (q1_vs * d1 + q2_vs * d2) / q_tot_vs
        demora_diaria_vm = (q_tot_vs * horizonte_T * d_pond) / 60.0
    else:
        d_pond = INF
        demora_diaria_vm = INF

    return ResultadoWebster(
        q1_vh=q1_vh, q2_vh=q2_vh, s1_vh=s1_vh, s2_vh=s2_vh,
        y1=y1, y2=y2, Y_total=Y_total, L=L, factible=factible,
        C_optimo=C, g1_optimo=g1, g2_optimo=g2,
        phi1=phi1, phi2=phi2, x1=x1, x2=x2,
        d1_s=d1, d2_s=d2, d_ponderada_s=d_pond,
        demora_diaria_estimada_veh_min=demora_diaria_vm,
    )


def calcular_webster_optimo(
    q1_vh: float,
    q2_vh: float,
    s1_vh: float,
    s2_vh: float,
    L: float = 10.0,
    horizonte_T: float = 86400.0,
) -> ResultadoWebster:
    y1 = q1_vh / s1_vh
    y2 = q2_vh / s2_vh
    Y_total = y1 + y2

    if Y_total >= 1.0:
        return ResultadoWebster(
            q1_vh=q1_vh, q2_vh=q2_vh, s1_vh=s1_vh, s2_vh=s2_vh,
            y1=y1, y2=y2, Y_total=Y_total, L=L, factible=False,
            C_optimo=INF, g1_optimo=INF, g2_optimo=INF,
            phi1=0.0, phi2=0.0, x1=INF, x2=INF,
            d1_s=INF, d2_s=INF, d_ponderada_s=INF,
            demora_diaria_estimada_veh_min=INF,
        )

    C_opt = (1.5 * L + 5.0) / (1.0 - Y_total)
    g1_opt = (y1 / Y_total) * (C_opt - L)
    g2_opt = (y2 / Y_total) * (C_opt - L)

    q1_vs = q1_vh / 3600.0
    q2_vs = q2_vh / 3600.0
    s1_vs = s1_vh / 3600.0
    s2_vs = s2_vh / 3600.0

    phi1, x1, d1 = calcular_demora_webster_acceso(C_opt, g1_opt, q1_vs, s1_vs)
    phi2, x2, d2 = calcular_demora_webster_acceso(C_opt, g2_opt, q2_vs, s2_vs)

    q_tot_vs = q1_vs + q2_vs
    d_pond = (q1_vs * d1 + q2_vs * d2) / q_tot_vs if q_tot_vs > 0 else 0.0
    demora_diaria_vm = (q_tot_vs * horizonte_T * d_pond) / 60.0

    return ResultadoWebster(
        q1_vh=q1_vh, q2_vh=q2_vh, s1_vh=s1_vh, s2_vh=s2_vh,
        y1=y1, y2=y2, Y_total=Y_total, L=L, factible=True,
        C_optimo=C_opt, g1_optimo=g1_opt, g2_optimo=g2_opt,
        phi1=phi1, phi2=phi2, x1=x1, x2=x2,
        d1_s=d1, d2_s=d2, d_ponderada_s=d_pond,
        demora_diaria_estimada_veh_min=demora_diaria_vm,
    )
