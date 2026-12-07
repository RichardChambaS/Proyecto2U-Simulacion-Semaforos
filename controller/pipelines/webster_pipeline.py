from __future__ import annotations

import time
from typing import Dict, List, Tuple

from controller.exporters.csv_exporter import CsvExporter
from controller.pipelines.experiment_pipeline import ExperimentPipeline
from model.domain.entities import EscenarioExperimental
from model.domain.results import ResultadoPoliticaMC, ResultadoWebster
from model.simulation.montecarlo import evaluar_politica_montecarlo
from model.simulation.webster import calcular_demora_webster_acceso, calcular_webster_optimo
from view.consola_view import ConsolaView


class WebsterPipeline:
    def __init__(
        self,
        escenarios: Dict[str, EscenarioExperimental],
        consola: ConsolaView,
        exportador: CsvExporter,
        experimentos: ExperimentPipeline,
    ) -> None:
        self.escenarios = escenarios
        self.consola = consola
        self.exportador = exportador
        self.experimentos = experimentos

    def ejecutar_calibracion(
        self,
        n_replicas: int = 100,
        opt_ne: ResultadoPoliticaMC | None = None,
    ) -> Tuple[ResultadoWebster, ResultadoPoliticaMC, List[Tuple[float, float, float, float]]]:
        esc_est = self.escenarios["estacionario_calibracion"]
        q1_est, q2_est = esc_est.tasas_promedio_diarias_vh()
        s_vh = esc_est.descarga.flujo_saturacion_vh
        web_est = calcular_webster_optimo(q1_est, q2_est, s_vh, s_vh, L=esc_est.tiempo_perdido_L)

        llegadas_est = self.experimentos.generar_llegadas_crn(esc_est, n_replicas, offset_semilla=5000)
        des_en_web = evaluar_politica_montecarlo(
            escenario=esc_est,
            ciclo_C=web_est.C_optimo,
            verde_g1=web_est.g1_optimo,
            llegadas_crn=llegadas_est,
        )

        curva: List[Tuple[float, float, float, float]] = []
        prop_opt = web_est.y1 / web_est.Y_total
        q1_vs, q2_vs = q1_est / 3600.0, q2_est / 3600.0
        s_vs = s_vh / 3600.0

        ciclos = [50.0, 60.0, web_est.C_optimo, 80.0, 100.0, 120.0]
        t0 = time.time()
        for idx, C in enumerate(ciclos, start=1):
            g1 = prop_opt * (C - esc_est.tiempo_perdido_L)
            g2 = (C - esc_est.tiempo_perdido_L) - g1
            _, _, d1 = calcular_demora_webster_acceso(C, g1, q1_vs, s_vs)
            _, _, d2 = calcular_demora_webster_acceso(C, g2, q2_vs, s_vs)
            d_web = (q1_vs * d1 + q2_vs * d2) / (q1_vs + q2_vs)
            if C == web_est.C_optimo:
                res_c = des_en_web
            else:
                res_c = evaluar_politica_montecarlo(esc_est, C, g1, llegadas_est)
            curva.append((C, d_web, res_c.espera_promedio_s, res_c.error_estandar_mc))
            self.consola.mostrar_barra_progreso(
                idx,
                len(ciclos),
                etiqueta=f"C={C:5.1f}s",
                t_transcurrido=time.time() - t0,
            )

        esc_ne = self.escenarios["no_estacionario_triangular"]
        q1_prom, q2_prom = esc_ne.tasas_promedio_diarias_vh()
        q1_pico, q2_pico = esc_ne.tasas_hora_pico_vh()
        web_prom_ne = calcular_webster_optimo(q1_prom, q2_prom, s_vh, s_vh, L=esc_ne.tiempo_perdido_L)
        web_pico_ne = calcular_webster_optimo(q1_pico, q2_pico, s_vh, s_vh, L=esc_ne.tiempo_perdido_L)

        self.consola.mostrar_contraste_webster(web_est, des_en_web, web_prom_ne, web_pico_ne, opt_ne=opt_ne)

        ruta_cal = self.exportador.exportar_validacion_webster(curva)
        self.consola.mostrar_mensaje(f"  [CSV exportado] {ruta_cal}")

        return web_est, des_en_web, curva
