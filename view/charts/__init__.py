from __future__ import annotations

import os
from typing import List, Tuple

from model.domain.entities import EscenarioExperimental
from model.domain.results import (
    ResultadoBondadAjuste,
    ResultadoLlegadasNHPP,
    ResultadoPoliticaMC,
    ResultadoReplicaDES,
    ResultadoWebster,
)
from . import comparison_charts, optimization_charts, validation_charts


class GraficasView:
    def __init__(self, directorio_salida: str = "salidas/graficas") -> None:
        self.directorio_salida = directorio_salida
        os.makedirs(self.directorio_salida, exist_ok=True)

    def graficar_validacion_transformada_inversa(
        self,
        resultados: List[ResultadoBondadAjuste],
    ) -> str:
        return validation_charts.graficar_validacion_transformada_inversa(
            self.directorio_salida, resultados
        )

    def graficar_perfil_demanda_nhpp(
        self,
        escenario: EscenarioExperimental,
        llegadas_crn: List[ResultadoLlegadasNHPP],
    ) -> str:
        return optimization_charts.graficar_perfil_demanda_nhpp(
            self.directorio_salida, escenario, llegadas_crn
        )

    def graficar_convergencia_montecarlo(
        self,
        politica_optima: ResultadoPoliticaMC,
    ) -> str:
        return optimization_charts.graficar_convergencia_montecarlo(
            self.directorio_salida, politica_optima
        )

    def graficar_superficie_malla(
        self,
        resultados: List[ResultadoPoliticaMC],
        webster_prom: ResultadoWebster,
        webster_pico: ResultadoWebster,
        tiempo_perdido_L: float = 10.0,
    ) -> str:
        return optimization_charts.graficar_superficie_malla(
            self.directorio_salida,
            resultados,
            webster_prom,
            webster_pico,
            tiempo_perdido_L,
        )

    def graficar_perfil_colas_comparativo(
        self,
        trayectoria_opt: ResultadoReplicaDES,
        trayectoria_peor: ResultadoReplicaDES,
        politica_opt: ResultadoPoliticaMC,
        politica_peor: ResultadoPoliticaMC,
        umbral_critico: int = 30,
    ) -> str:
        return optimization_charts.graficar_perfil_colas_comparativo(
            self.directorio_salida,
            trayectoria_opt,
            trayectoria_peor,
            politica_opt,
            politica_peor,
            umbral_critico,
        )

    def graficar_sensibilidad_descarga(
        self,
        opt_triang: ResultadoPoliticaMC,
        opt_unif: ResultadoPoliticaMC,
    ) -> str:
        return comparison_charts.graficar_sensibilidad_descarga(
            self.directorio_salida, opt_triang, opt_unif
        )

    def graficar_validacion_webster(
        self,
        curva_calibracion: List[Tuple[float, float, float, float]],
        webster_est: ResultadoWebster,
        webster_prom_ne: ResultadoWebster,
        webster_pico_ne: ResultadoWebster,
        opt_ne: ResultadoPoliticaMC,
    ) -> str:
        return comparison_charts.graficar_validacion_webster(
            self.directorio_salida,
            curva_calibracion,
            webster_est,
            webster_prom_ne,
            webster_pico_ne,
            opt_ne,
        )
