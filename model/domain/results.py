from __future__ import annotations

from dataclasses import dataclass
from typing import List, NamedTuple

import numpy as np


@dataclass
class ResultadoBondadAjuste:
    nombre_distribucion: str
    parametros_texto: str
    n_muestra: int
    alpha: float
    media_teorica: float
    media_empirica: float
    varianza_teorica: float
    varianza_empirica: float
    chi2_obs: float
    chi2_crit: float
    chi2_gl: int
    chi2_p_valor: float
    chi2_aprueba: bool
    frecuencias_obs: np.ndarray
    frecuencia_esp: float
    bordes_bins: np.ndarray
    ks_estadistico: float
    ks_p_valor: float
    ks_aprueba: bool
    cvm_estadistico: float
    cvm_p_valor: float
    cvm_aprueba: bool
    aprueba_global: bool
    nota_metodologica: str
    muestra_grafica: np.ndarray
    malla_grafica: np.ndarray
    pdf_teorica: np.ndarray
    cdf_teorica: np.ndarray
    ecdf_x: np.ndarray
    ecdf_y: np.ndarray


@dataclass
class ResultadoLlegadasNHPP:
    tiempos_via_1: List[float]
    tiempos_via_2: List[float]
    candidatos_via_1: int
    candidatos_via_2: int

    @property
    def eficiencia_via_1(self) -> float:
        return len(self.tiempos_via_1) / self.candidatos_via_1 if self.candidatos_via_1 > 0 else 0.0

    @property
    def eficiencia_via_2(self) -> float:
        return len(self.tiempos_via_2) / self.candidatos_via_2 if self.candidatos_via_2 > 0 else 0.0


class EventoDES(NamedTuple):
    tiempo_s: float
    tipo: str
    via: int
    fase: int
    cola_1: int
    cola_2: int
    atendidos_1: int
    atendidos_2: int
    fin_fase_s: float


@dataclass
class ResultadoReplicaDES:
    demora_total_veh_min: float
    demora_via_1_veh_min: float
    demora_via_2_veh_min: float
    espera_promedio_s: float
    espera_promedio_via_1_s: float
    espera_promedio_via_2_s: float
    llegadas_1: int
    llegadas_2: int
    atendidos_1: int
    atendidos_2: int
    cola_max_1: int
    cola_max_2: int
    cola_residual_1: int
    cola_residual_2: int
    fraccion_tiempo_critico: float
    supero_cola_critica: bool
    trayectoria_t_horas: np.ndarray | None = None
    trayectoria_q1: np.ndarray | None = None
    trayectoria_q2: np.ndarray | None = None
    eventos: List[EventoDES] | None = None


@dataclass
class ResultadoPoliticaMC:
    ciclo_C: float
    verde_g1: float
    verde_g2: float
    n_replicas: int
    demora_media_veh_min: float
    desv_est_demora: float
    error_estandar_mc: float
    ic95_inf: float
    ic95_sup: float
    espera_promedio_s: float
    espera_promedio_via_1_s: float
    espera_promedio_via_2_s: float
    atendidos_promedio: float
    llegadas_promedio: float
    cola_max_promedio_1: float
    cola_max_promedio_2: float
    cola_residual_promedio: float
    p_tiempo_critico: float
    p_dia_critico: float
    demoras_por_replica: np.ndarray


@dataclass
class ResultadoWebster:
    q1_vh: float
    q2_vh: float
    s1_vh: float
    s2_vh: float
    y1: float
    y2: float
    Y_total: float
    L: float
    factible: bool
    C_optimo: float
    g1_optimo: float
    g2_optimo: float
    phi1: float
    phi2: float
    x1: float
    x2: float
    d1_s: float
    d2_s: float
    d_ponderada_s: float
    demora_diaria_estimada_veh_min: float
