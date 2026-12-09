from __future__ import annotations

import math
from typing import List

import numpy as np

from model.domain.entities import EscenarioExperimental
from model.domain.results import EventoDES, ResultadoReplicaDES
from model.rng.transformada_inversa import GeneradorTransformadaInversa


INF = float("inf")


def simular_dia_des(
    llegadas_1: List[float],
    llegadas_2: List[float],
    ciclo_C: float,
    verde_g1: float,
    escenario: EscenarioExperimental,
    rng_descarga: GeneradorTransformadaInversa,
    registrar_trayectoria: bool = False,
    paso_muestreo_s: float = 300.0,
    registrar_eventos: bool = False,
) -> ResultadoReplicaDES:
    L = escenario.tiempo_perdido_L
    g1 = verde_g1
    g2 = ciclo_C - L - g1
    if g1 <= 0.0 or g2 <= 0.0:
        raise ValueError(f"Política infactible: C={ciclo_C}, g1={g1}, g2={g2}, L={L}")

    L1 = 0.5 * L
    T = escenario.horizonte_T
    q_crit = escenario.umbral_cola_critica
    desc = escenario.descarga

    es_triangular = desc.tipo == "triangular"
    d_a = desc.a
    d_b = desc.b
    d_rango = d_b - d_a
    if es_triangular:
        assert desc.moda is not None
        d_m = desc.moda
        d_fc = (d_m - d_a) / d_rango
        d_c1 = d_rango * (d_m - d_a)
        d_c2 = d_rango * (d_b - d_m)
    else:
        d_fc = 0.0
        d_c1 = 0.0
        d_c2 = 0.0

    n_aleatorios = (
        len(llegadas_1)
        + len(llegadas_2)
        + 4 * int(math.ceil(T / (escenario.tiempo_perdido_L + escenario.g1_min + escenario.g2_min)))
        + 16
    )
    uniformes = rng_descarga.generar_uniformes_01(max(64, n_aleatorios))
    indice_uniforme = 0

    def next_h() -> float:
        nonlocal uniformes, indice_uniforme
        if indice_uniforme >= uniformes.size:
            uniformes = rng_descarga.generar_uniformes_01(4_096)
            indice_uniforme = 0
        u = float(uniformes[indice_uniforme])
        indice_uniforme += 1
        if es_triangular:
            if u < d_fc:
                return d_a + math.sqrt(u * d_c1)
            return d_b - math.sqrt((1.0 - u) * d_c2)
        return d_a + d_rango * u

    n1 = len(llegadas_1)
    n2 = len(llegadas_2)
    idx1 = 0
    idx2 = 0
    t_arr1 = llegadas_1[0] if n1 > 0 else INF
    t_arr2 = llegadas_2[0] if n2 > 0 else INF

    q1 = 0
    q2 = 0
    max_q1 = 0
    max_q2 = 0
    atendidos_1 = 0
    atendidos_2 = 0

    fase = 0
    k_ciclo = 0
    t_fase = g1 if g1 < T else T
    t_dep = INF
    t_libre_1 = 0.0
    t_libre_2 = 0.0

    t = 0.0
    area_q1 = 0.0
    area_q2 = 0.0
    tiempo_critico = 0.0
    eventos = [] if registrar_eventos else None
    if eventos is not None:
        eventos.append(EventoDES(t, "inicio", 0, fase, q1, q2, atendidos_1, atendidos_2, t_fase))

    if registrar_trayectoria:
        n_puntos = int(T // paso_muestreo_s) + 1
        tray_t = np.linspace(0.0, T / 3600.0, n_puntos)
        tray_q1 = np.zeros(n_puntos, dtype=float)
        tray_q2 = np.zeros(n_puntos, dtype=float)
        idx_muestra = 0
        t_muestra = 0.0
    else:
        n_puntos = 0
        tray_t = None
        tray_q1 = None
        tray_q2 = None
        idx_muestra = 0
        t_muestra = INF

    while t < T:
        t_next = t_fase
        if t_arr1 < t_next:
            t_next = t_arr1
        if t_arr2 < t_next:
            t_next = t_arr2
        if t_dep < t_next:
            t_next = t_dep
        if T < t_next:
            t_next = T

        dt = t_next - t
        if dt > 0.0:
            area_q1 += q1 * dt
            area_q2 += q2 * dt
            if q1 > q_crit or q2 > q_crit:
                tiempo_critico += dt

        if registrar_trayectoria and tray_q1 is not None and tray_q2 is not None:
            while idx_muestra < n_puntos and t_muestra <= t_next:
                tray_q1[idx_muestra] = q1
                tray_q2[idx_muestra] = q2
                idx_muestra += 1
                t_muestra += paso_muestreo_s

        t = t_next
        if t >= T:
            break

        if t == t_dep:
            if fase == 0:
                via = 1
                q1 -= 1
                atendidos_1 += 1
                h = next_h()
                t_libre_1 = t + h
                if q1 > 0 and t_libre_1 < t_fase:
                    t_dep = t_libre_1
                else:
                    t_dep = INF
            elif fase == 2:
                via = 2
                q2 -= 1
                atendidos_2 += 1
                h = next_h()
                t_libre_2 = t + h
                if q2 > 0 and t_libre_2 < t_fase:
                    t_dep = t_libre_2
                else:
                    t_dep = INF
            else:
                via = 0
                t_dep = INF
            tipo = "salida"

        elif t == t_fase:
            tipo, via = "fase", 0
            fase = (fase + 1) & 3
            if fase == 0:
                k_ciclo += 1
                t_fase = k_ciclo * ciclo_C + g1
                if q1 > 0:
                    t_cand = t + 0.5 * next_h()
                    t_dep = t_cand if t_cand <= t_fase else INF
                else:
                    t_dep = INF
                t_libre_1 = t
            elif fase == 1:
                t_fase = k_ciclo * ciclo_C + g1 + L1
                t_dep = INF
            elif fase == 2:
                t_fase = k_ciclo * ciclo_C + g1 + L1 + g2
                if q2 > 0:
                    t_cand = t + 0.5 * next_h()
                    t_dep = t_cand if t_cand <= t_fase else INF
                else:
                    t_dep = INF
                t_libre_2 = t
            else:
                t_fase = (k_ciclo + 1) * ciclo_C
                t_dep = INF

            if t_fase > T:
                t_fase = T

        elif t == t_arr1:
            tipo, via = "llegada", 1
            if fase == 0 and q1 == 0 and t >= t_libre_1:
                tipo = "paso"
                atendidos_1 += 1
                t_libre_1 = t + next_h()
            else:
                q1 += 1
                if q1 > max_q1:
                    max_q1 = q1
                if fase == 0 and q1 == 1 and t_dep == INF:
                    t_cand = t_libre_1 if t_libre_1 > t else (t + next_h())
                    t_dep = t_cand if t_cand <= t_fase else INF
            idx1 += 1
            t_arr1 = llegadas_1[idx1] if idx1 < n1 else INF

        else:
            tipo, via = "llegada", 2
            if fase == 2 and q2 == 0 and t >= t_libre_2:
                tipo = "paso"
                atendidos_2 += 1
                t_libre_2 = t + next_h()
            else:
                q2 += 1
                if q2 > max_q2:
                    max_q2 = q2
                if fase == 2 and q2 == 1 and t_dep == INF:
                    t_cand = t_libre_2 if t_libre_2 > t else (t + next_h())
                    t_dep = t_cand if t_cand <= t_fase else INF
            idx2 += 1
            t_arr2 = llegadas_2[idx2] if idx2 < n2 else INF

        if eventos is not None:
            eventos.append(EventoDES(t, tipo, via, fase, q1, q2, atendidos_1, atendidos_2, t_fase))

    if eventos is not None:
        eventos.append(EventoDES(T, "fin", 0, fase, q1, q2, atendidos_1, atendidos_2, T))

    if registrar_trayectoria and tray_q1 is not None and tray_q2 is not None:
        while idx_muestra < n_puntos:
            tray_q1[idx_muestra] = q1
            tray_q2[idx_muestra] = q2
            idx_muestra += 1

    demora_1_vm = area_q1 / 60.0
    demora_2_vm = area_q2 / 60.0
    demora_total_vm = demora_1_vm + demora_2_vm

    total_llegadas = n1 + n2
    espera_prom_s = (area_q1 + area_q2) / total_llegadas if total_llegadas > 0 else 0.0
    espera_prom_1_s = area_q1 / n1 if n1 > 0 else 0.0
    espera_prom_2_s = area_q2 / n2 if n2 > 0 else 0.0

    return ResultadoReplicaDES(
        demora_total_veh_min=demora_total_vm,
        demora_via_1_veh_min=demora_1_vm,
        demora_via_2_veh_min=demora_2_vm,
        espera_promedio_s=espera_prom_s,
        espera_promedio_via_1_s=espera_prom_1_s,
        espera_promedio_via_2_s=espera_prom_2_s,
        llegadas_1=n1,
        llegadas_2=n2,
        atendidos_1=atendidos_1,
        atendidos_2=atendidos_2,
        cola_max_1=max_q1,
        cola_max_2=max_q2,
        cola_residual_1=q1,
        cola_residual_2=q2,
        fraccion_tiempo_critico=tiempo_critico / T,
        supero_cola_critica=(max_q1 > q_crit or max_q2 > q_crit),
        trayectoria_t_horas=tray_t,
        trayectoria_q1=tray_q1,
        trayectoria_q2=tray_q2,
        eventos=eventos,
    )
