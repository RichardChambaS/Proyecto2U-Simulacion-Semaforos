from __future__ import annotations

import time
from typing import List, Tuple

import numpy as np

from controller.exporters.csv_exporter import CsvExporter
from model.domain.entities import EscenarioExperimental
from model.domain.results import ResultadoLlegadasNHPP, ResultadoPoliticaMC
from model.rng.transformada_inversa import GeneradorTransformadaInversa
from model.scenarios.grid import generar_malla_factible
from model.simulation.montecarlo import evaluar_politica_montecarlo
from model.simulation.nhpp import generar_llegadas_nhpp
from view.consola_view import ConsolaView


class ExperimentPipeline:
    def __init__(
        self,
        semilla_maestra: int,
        consola: ConsolaView,
        exportador: CsvExporter,
    ) -> None:
        self.semilla_maestra = semilla_maestra
        self.consola = consola
        self.exportador = exportador

    def generar_llegadas_crn(
        self,
        escenario: EscenarioExperimental,
        n_replicas: int,
        offset_semilla: int = 0,
    ) -> List[ResultadoLlegadasNHPP]:
        llegadas: List[ResultadoLlegadasNHPP] = []
        semillas = GeneradorTransformadaInversa.derivar_semillas(
            self.semilla_maestra + offset_semilla, n_replicas
        )
        for semilla in semillas:
            rng = GeneradorTransformadaInversa(semilla)
            llegadas.append(generar_llegadas_nhpp(escenario, rng))
        return llegadas

    def ejecutar_escenario_malla(
        self,
        escenario: EscenarioExperimental,
        n_replicas: int = 100,
        llegadas_reutilizadas: List[ResultadoLlegadasNHPP] | None = None,
    ) -> Tuple[List[ResultadoPoliticaMC], List[ResultadoLlegadasNHPP]]:
        t0 = time.time()
        self.consola.mostrar_mensaje(f"\n>>> Ejecutando {escenario.nombre} (N_rep={n_replicas})...")

        if llegadas_reutilizadas is not None:
            llegadas_crn = llegadas_reutilizadas
        else:
            offset = 0 if not escenario.es_estacionario else 5000
            llegadas_crn = self.generar_llegadas_crn(escenario, n_replicas, offset_semilla=offset)

        esp_1, esp_2 = escenario.llegadas_esperadas_diarias()
        obs_1 = float(np.mean([len(x.tiempos_via_1) for x in llegadas_crn]))
        obs_2 = float(np.mean([len(x.tiempos_via_2) for x in llegadas_crn]))
        ef_1 = float(np.mean([x.eficiencia_via_1 for x in llegadas_crn]))
        ef_2 = float(np.mean([x.eficiencia_via_2 for x in llegadas_crn]))
        self.consola.mostrar_verificacion_nhpp(escenario, esp_1, esp_2, obs_1, obs_2, ef_1, ef_2)

        malla = generar_malla_factible(
            tiempo_perdido_L=escenario.tiempo_perdido_L,
            g1_min=escenario.g1_min,
            g2_min=escenario.g2_min,
        )

        resultados: List[ResultadoPoliticaMC] = []
        for idx, (C, g1, _g2) in enumerate(malla, start=1):
            res_pol = evaluar_politica_montecarlo(
                escenario=escenario,
                ciclo_C=C,
                verde_g1=g1,
                llegadas_crn=llegadas_crn,
            )
            resultados.append(res_pol)
            self.consola.mostrar_barra_progreso(
                idx,
                len(malla),
                etiqueta=f"C={C:3.0f}s g1={g1:.0f}s",
                t_transcurrido=time.time() - t0,
            )

        self.consola.mostrar_resumen_escenario(escenario, resultados)
        self.consola.mostrar_top_politicas_ascii(resultados)
        self.consola.mostrar_malla_heatmap_ascii(resultados, escenario.tiempo_perdido_L)
        ruta_csv = self.exportador.exportar_resultados_escenario(escenario.clave, resultados)
        self.consola.mostrar_mensaje(f"  [CSV exportado] {ruta_csv} (tiempo: {time.time() - t0:.1f} s)")
        return resultados, llegadas_crn
