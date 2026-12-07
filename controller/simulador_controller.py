from __future__ import annotations

import os
import time
from typing import List, Tuple

from controller.exporters.csv_exporter import CsvExporter
from controller.pipelines.experiment_pipeline import ExperimentPipeline
from controller.pipelines.validation_pipeline import ValidationPipeline
from controller.pipelines.webster_pipeline import WebsterPipeline
from model.domain.entities import EscenarioExperimental
from model.domain.results import ResultadoLlegadasNHPP, ResultadoPoliticaMC, ResultadoWebster
from model.rng.transformada_inversa import GeneradorTransformadaInversa
from model.scenarios.presets import obtener_escenarios
from model.simulation.des_engine import simular_dia_des
from model.simulation.montecarlo import evaluar_politica_montecarlo
from model.simulation.webster import calcular_webster_en_politica, calcular_webster_optimo
from view.charts import GraficasView
from view.consola_view import ConsolaView


SEMILLA_DESCARGA = 987654321


def _rng_descarga_replica_0() -> GeneradorTransformadaInversa:
    semilla = GeneradorTransformadaInversa.derivar_semillas(SEMILLA_DESCARGA, 1)[0]
    return GeneradorTransformadaInversa(semilla)


class SimuladorController:
    def __init__(
        self,
        semilla_maestra: int = 123456789,
        directorio_salidas: str = "salidas",
    ) -> None:
        self.semilla_maestra = semilla_maestra
        self.directorio_salidas = directorio_salidas
        self.dir_resultados = os.path.join(directorio_salidas, "resultados")
        self.dir_graficas = os.path.join(directorio_salidas, "graficas")
        os.makedirs(self.dir_resultados, exist_ok=True)
        os.makedirs(self.dir_graficas, exist_ok=True)

        self.consola = ConsolaView()
        self.graficas = GraficasView(directorio_salida=self.dir_graficas)
        self.escenarios = obtener_escenarios()
        self.exportador = CsvExporter(self.dir_resultados)
        self.validacion = ValidationPipeline(
            self.semilla_maestra, self.consola, self.graficas, self.exportador
        )
        self.experimentos = ExperimentPipeline(self.semilla_maestra, self.consola, self.exportador)
        self.webster = WebsterPipeline(
            self.escenarios, self.consola, self.exportador, self.experimentos
        )

    def ejecutar_validacion_transformada_inversa(
        self,
        n_muestra: int = 20_000,
        generar_grafica: bool = True,
    ):
        return self.validacion.ejecutar(
            n_muestra=n_muestra,
            generar_grafica=generar_grafica,
        )

    def ejecutar_escenario_malla(
        self,
        escenario: EscenarioExperimental,
        n_replicas: int = 100,
        llegadas_reutilizadas: List[ResultadoLlegadasNHPP] | None = None,
    ) -> Tuple[List[ResultadoPoliticaMC], List[ResultadoLlegadasNHPP]]:
        return self.experimentos.ejecutar_escenario_malla(
            escenario,
            n_replicas=n_replicas,
            llegadas_reutilizadas=llegadas_reutilizadas,
        )

    def ejecutar_calibracion_webster(
        self,
        n_replicas: int = 100,
        opt_ne: ResultadoPoliticaMC | None = None,
    ) -> Tuple[ResultadoWebster, ResultadoPoliticaMC, List[Tuple[float, float, float, float]]]:
        return self.webster.ejecutar_calibracion(n_replicas=n_replicas, opt_ne=opt_ne)

    def ejecutar_prueba_manual(self) -> None:
        configuracion = self.consola.pedir_configuracion_manual(self.escenarios)
        if configuracion is None:
            self.consola.mostrar_mensaje("Prueba manual cancelada.")
            return

        escenario, ciclo_C, verde_g1, n_replicas = configuracion
        t0 = time.time()
        self.consola.mostrar_mensaje(
            f"\n>>> Prueba manual: {escenario.nombre} | "
            f"C={ciclo_C:.0f}s, g1={verde_g1:.0f}s | N_rep={n_replicas}"
        )

        offset = 0 if not escenario.es_estacionario else 5000
        llegadas = self.experimentos.generar_llegadas_crn(
            escenario, n_replicas, offset_semilla=offset
        )
        resultado = evaluar_politica_montecarlo(
            escenario=escenario,
            ciclo_C=ciclo_C,
            verde_g1=verde_g1,
            llegadas_crn=llegadas,
        )

        trayectoria = simular_dia_des(
            llegadas[0].tiempos_via_1,
            llegadas[0].tiempos_via_2,
            ciclo_C,
            verde_g1,
            escenario,
            _rng_descarga_replica_0(),
            registrar_trayectoria=True,
            paso_muestreo_s=180.0,
        )

        s_vh = escenario.descarga.flujo_saturacion_vh
        q1_prom, q2_prom = escenario.tasas_promedio_diarias_vh()
        q1_pico, q2_pico = escenario.tasas_hora_pico_vh()
        webster_promedio = calcular_webster_optimo(
            q1_prom, q2_prom, s_vh, s_vh, L=escenario.tiempo_perdido_L
        )
        webster_pico = calcular_webster_optimo(
            q1_pico, q2_pico, s_vh, s_vh, L=escenario.tiempo_perdido_L
        )
        webster_politica = calcular_webster_en_politica(
            q1_prom,
            q2_prom,
            s_vh,
            s_vh,
            ciclo_C,
            verde_g1,
            L=escenario.tiempo_perdido_L,
        )

        self.consola.mostrar_prueba_manual(
            escenario,
            resultado,
            webster_politica,
            webster_promedio,
            webster_pico,
            trayectoria,
        )
        self.consola.mostrar_mensaje(
            f"  Prueba manual finalizada en {time.time() - t0:.1f} s "
            "(sin escribir CSV/PNG oficiales)."
        )

    def ejecutar_estudio_completo(self, n_replicas: int = 100) -> None:
        t_inicio = time.time()
        self.consola.mostrar_encabezado()
        self.consola.mostrar_mensaje(f"Iniciando estudio completo con N_rep = {n_replicas} réplicas por política...")

        self.ejecutar_validacion_transformada_inversa(n_muestra=20_000, generar_grafica=True)

        esc_tri = self.escenarios["no_estacionario_triangular"]
        res_tri, llegadas_ne = self.ejecutar_escenario_malla(esc_tri, n_replicas=n_replicas)
        opt_tri = min(res_tri, key=lambda r: r.demora_media_veh_min)
        peor_tri = max(res_tri, key=lambda r: r.demora_media_veh_min)

        esc_uni = self.escenarios["no_estacionario_uniforme"]
        res_uni, _ = self.ejecutar_escenario_malla(
            esc_uni, n_replicas=n_replicas, llegadas_reutilizadas=llegadas_ne
        )
        opt_uni = min(res_uni, key=lambda r: r.demora_media_veh_min)
        self.consola.mostrar_sensibilidad(opt_tri, opt_uni)

        web_est, _des_en_web, curva_cal = self.ejecutar_calibracion_webster(
            n_replicas=n_replicas, opt_ne=opt_tri
        )

        s_vh = esc_tri.descarga.flujo_saturacion_vh
        q1_prom, q2_prom = esc_tri.tasas_promedio_diarias_vh()
        q1_pico, q2_pico = esc_tri.tasas_hora_pico_vh()
        web_prom_ne = calcular_webster_optimo(q1_prom, q2_prom, s_vh, s_vh, L=esc_tri.tiempo_perdido_L)
        web_pico_ne = calcular_webster_optimo(q1_pico, q2_pico, s_vh, s_vh, L=esc_tri.tiempo_perdido_L)

        tray_opt = simular_dia_des(
            llegadas_ne[0].tiempos_via_1, llegadas_ne[0].tiempos_via_2,
            opt_tri.ciclo_C, opt_tri.verde_g1, esc_tri, _rng_descarga_replica_0(),
            registrar_trayectoria=True, paso_muestreo_s=180.0,
        )
        tray_peor = simular_dia_des(
            llegadas_ne[0].tiempos_via_1, llegadas_ne[0].tiempos_via_2,
            peor_tri.ciclo_C, peor_tri.verde_g1, esc_tri, _rng_descarga_replica_0(),
            registrar_trayectoria=True, paso_muestreo_s=180.0,
        )

        self.consola.mostrar_mensaje("\n>>> Generando gráficas científicas en alta resolución (300 DPI)...")
        rutas = [
            self.graficas.graficar_perfil_demanda_nhpp(esc_tri, llegadas_ne),
            self.graficas.graficar_convergencia_montecarlo(opt_tri),
            self.graficas.graficar_superficie_malla(res_tri, web_prom_ne, web_pico_ne, esc_tri.tiempo_perdido_L),
            self.graficas.graficar_perfil_colas_comparativo(tray_opt, tray_peor, opt_tri, peor_tri, esc_tri.umbral_cola_critica),
            self.graficas.graficar_sensibilidad_descarga(opt_tri, opt_uni),
            self.graficas.graficar_validacion_webster(curva_cal, web_est, web_prom_ne, web_pico_ne, opt_tri),
        ]
        for r in rutas:
            self.consola.mostrar_mensaje(f"  [Gráfica guardada] {r}")

        self.consola.mostrar_mensaje(
            f"\nEstudio finalizado exitosamente en {time.time() - t_inicio:.1f} s. "
            f"Revise la carpeta '{self.directorio_salidas}/'."
        )

    def iniciar_interactivo(self) -> None:
        self.consola.mostrar_encabezado()
        while True:
            opcion = self.consola.mostrar_menu()
            if opcion == "1":
                self.ejecutar_estudio_completo(n_replicas=100)
            elif opcion == "2":
                self.ejecutar_estudio_completo(n_replicas=20)
            elif opcion == "3":
                self.ejecutar_validacion_transformada_inversa(
                    n_muestra=20_000, generar_grafica=True
                )
            elif opcion == "4":
                esc_tri = self.escenarios["no_estacionario_triangular"]
                self.ejecutar_escenario_malla(esc_tri, n_replicas=100)
            elif opcion == "5":
                self.ejecutar_calibracion_webster(n_replicas=100)
            elif opcion == "6":
                self.ejecutar_prueba_manual()
            elif opcion == "0":
                self.consola.mostrar_mensaje("Saliendo del simulador.")
                break
            else:
                self.consola.mostrar_mensaje("Opción no válida. Intente nuevamente.")
