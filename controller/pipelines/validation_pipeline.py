from __future__ import annotations

from typing import List

from controller.exporters.csv_exporter import CsvExporter
from model.domain.results import ResultadoBondadAjuste
from model.rng.validation import validar_distribucion_inversa
from view.charts import GraficasView
from view.consola_view import ConsolaView


class ValidationPipeline:
    def __init__(
        self,
        semilla_maestra: int,
        consola: ConsolaView,
        graficas: GraficasView,
        exportador: CsvExporter,
    ) -> None:
        self.semilla_maestra = semilla_maestra
        self.consola = consola
        self.graficas = graficas
        self.exportador = exportador

    def ejecutar(
        self,
        n_muestra: int = 20_000,
        alpha: float = 0.05,
        generar_grafica: bool = True,
    ) -> List[ResultadoBondadAjuste]:
        resultados = validar_distribucion_inversa(
            n_muestra=n_muestra,
            alpha=alpha,
            semilla_base=self.semilla_maestra,
        )
        self.consola.mostrar_validacion_transformada_inversa(resultados)

        ruta_csv = self.exportador.exportar_validacion_transformada_inversa(resultados)
        self.consola.mostrar_mensaje(f"  [CSV exportado] {ruta_csv}")

        if generar_grafica:
            ruta = self.graficas.graficar_validacion_transformada_inversa(resultados)
            self.consola.mostrar_mensaje(f"  [Gráfica guardada] {ruta}")

        return resultados
