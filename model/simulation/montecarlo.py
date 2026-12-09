from __future__ import annotations

import math
from typing import List

import numpy as np
from scipy.stats import t as t_student

from model.domain.entities import EscenarioExperimental
from model.domain.results import ResultadoLlegadasNHPP, ResultadoPoliticaMC
from model.rng.transformada_inversa import GeneradorTransformadaInversa
from model.simulation.des_engine import simular_dia_des


def evaluar_politica_montecarlo(
    escenario: EscenarioExperimental,
    ciclo_C: float,
    verde_g1: float,
    llegadas_crn: List[ResultadoLlegadasNHPP],
    semilla_base_descarga: int = 987654321,
) -> ResultadoPoliticaMC:
    n_rep = len(llegadas_crn)
    g2 = ciclo_C - escenario.tiempo_perdido_L - verde_g1

    demoras = np.empty(n_rep, dtype=float)
    esperas_s = np.empty(n_rep, dtype=float)
    esperas_1_s = np.empty(n_rep, dtype=float)
    esperas_2_s = np.empty(n_rep, dtype=float)
    atendidos = np.empty(n_rep, dtype=float)
    llegadas = np.empty(n_rep, dtype=float)
    max_q1 = np.empty(n_rep, dtype=float)
    max_q2 = np.empty(n_rep, dtype=float)
    residuales = np.empty(n_rep, dtype=float)
    frac_crit = np.empty(n_rep, dtype=float)
    dias_crit = np.empty(n_rep, dtype=float)

    semillas_descarga = GeneradorTransformadaInversa.derivar_semillas(
        semilla_base_descarga, n_rep
    )
    for r in range(n_rep):
        rng_desc = GeneradorTransformadaInversa(semillas_descarga[r])
        res = simular_dia_des(
            llegadas_1=llegadas_crn[r].tiempos_via_1,
            llegadas_2=llegadas_crn[r].tiempos_via_2,
            ciclo_C=ciclo_C,
            verde_g1=verde_g1,
            escenario=escenario,
            rng_descarga=rng_desc,
            registrar_trayectoria=False,
        )
        demoras[r] = res.demora_total_veh_min
        esperas_s[r] = res.espera_promedio_s
        esperas_1_s[r] = res.espera_promedio_via_1_s
        esperas_2_s[r] = res.espera_promedio_via_2_s
        atendidos[r] = res.atendidos_1 + res.atendidos_2
        llegadas[r] = res.llegadas_1 + res.llegadas_2
        max_q1[r] = res.cola_max_1
        max_q2[r] = res.cola_max_2
        residuales[r] = res.cola_residual_1 + res.cola_residual_2
        frac_crit[r] = res.fraccion_tiempo_critico
        dias_crit[r] = 1.0 if res.supero_cola_critica else 0.0

    media_w = float(np.mean(demoras))
    desv_w = float(np.std(demoras, ddof=1)) if n_rep > 1 else 0.0
    se_w = desv_w / math.sqrt(n_rep) if n_rep > 1 else 0.0
    t_crit = float(t_student.ppf(0.975, df=n_rep - 1)) if n_rep > 1 else 0.0

    return ResultadoPoliticaMC(
        ciclo_C=ciclo_C,
        verde_g1=verde_g1,
        verde_g2=g2,
        n_replicas=n_rep,
        demora_media_veh_min=media_w,
        desv_est_demora=desv_w,
        error_estandar_mc=se_w,
        ic95_inf=media_w - t_crit * se_w,
        ic95_sup=media_w + t_crit * se_w,
        espera_promedio_s=float(np.mean(esperas_s)),
        espera_promedio_via_1_s=float(np.mean(esperas_1_s)),
        espera_promedio_via_2_s=float(np.mean(esperas_2_s)),
        atendidos_promedio=float(np.mean(atendidos)),
        llegadas_promedio=float(np.mean(llegadas)),
        cola_max_promedio_1=float(np.mean(max_q1)),
        cola_max_promedio_2=float(np.mean(max_q2)),
        cola_residual_promedio=float(np.mean(residuales)),
        p_tiempo_critico=float(np.mean(frac_crit)),
        p_dia_critico=float(np.mean(dias_crit)),
        demoras_por_replica=demoras,
    )
