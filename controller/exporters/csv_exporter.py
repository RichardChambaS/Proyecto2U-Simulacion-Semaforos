from __future__ import annotations

import os
from typing import List, Tuple

import pandas as pd

from model.domain.results import ResultadoBondadAjuste, ResultadoPoliticaMC


class CsvExporter:
    def __init__(self, directorio_resultados: str) -> None:
        self.directorio_resultados = directorio_resultados

    def exportar_resultados_escenario(
        self,
        clave_escenario: str,
        resultados: List[ResultadoPoliticaMC],
    ) -> str:
        filas = []
        for r in sorted(resultados, key=lambda x: x.demora_media_veh_min):
            filas.append({
                "ciclo_C_s": r.ciclo_C,
                "verde_g1_s": r.verde_g1,
                "verde_g2_s": r.verde_g2,
                "n_replicas": r.n_replicas,
                "demora_media_veh_min": round(r.demora_media_veh_min, 3),
                "desv_est_veh_min": round(r.desv_est_demora, 3),
                "error_estandar_mc": round(r.error_estandar_mc, 3),
                "ic95_inf": round(r.ic95_inf, 3),
                "ic95_sup": round(r.ic95_sup, 3),
                "espera_promedio_s": round(r.espera_promedio_s, 3),
                "espera_via1_s": round(r.espera_promedio_via_1_s, 3),
                "espera_via2_s": round(r.espera_promedio_via_2_s, 3),
                "llegadas_promedio": round(r.llegadas_promedio, 2),
                "atendidos_promedio": round(r.atendidos_promedio, 2),
                "cola_max_prom_via1": round(r.cola_max_promedio_1, 2),
                "cola_max_prom_via2": round(r.cola_max_promedio_2, 2),
                "cola_residual_promedio": round(r.cola_residual_promedio, 3),
                "p_tiempo_critico_pct": round(r.p_tiempo_critico * 100.0, 4),
                "p_dia_critico_pct": round(r.p_dia_critico * 100.0, 2),
            })
        ruta = os.path.join(self.directorio_resultados, f"resultados_{clave_escenario}.csv")
        pd.DataFrame(filas).to_csv(ruta, index=False, encoding="utf-8-sig")
        return ruta

    def exportar_validacion_webster(
        self,
        curva: List[Tuple[float, float, float, float]],
    ) -> str:
        df_cal = pd.DataFrame([
            {
                "ciclo_C_s": round(c, 2),
                "demora_webster_s": round(dw, 3),
                "demora_des_s": round(dd, 3),
                "error_relativo_pct": round(abs(dd - dw) / dw * 100.0, 2),
            }
            for c, dw, dd, _ in curva
        ])
        ruta_cal = os.path.join(self.directorio_resultados, "validacion_webster_estacionario.csv")
        df_cal.to_csv(ruta_cal, index=False, encoding="utf-8-sig")
        return ruta_cal

    def exportar_validacion_transformada_inversa(
        self,
        resultados: List[ResultadoBondadAjuste],
    ) -> str:
        filas = [
            {
                "distribucion": r.nombre_distribucion,
                "parametros": r.parametros_texto,
                "n_muestra": r.n_muestra,
                "alpha": r.alpha,
                "media_teorica": round(r.media_teorica, 6),
                "media_empirica": round(r.media_empirica, 6),
                "varianza_teorica": round(r.varianza_teorica, 6),
                "varianza_empirica": round(r.varianza_empirica, 6),
                "chi2_obs": round(r.chi2_obs, 6),
                "chi2_crit": round(r.chi2_crit, 6),
                "chi2_gl": r.chi2_gl,
                "chi2_p_valor": round(r.chi2_p_valor, 6),
                "chi2_aprueba": r.chi2_aprueba,
                "ks_estadistico": round(r.ks_estadistico, 6),
                "ks_p_valor": round(r.ks_p_valor, 6),
                "ks_aprueba": r.ks_aprueba,
                "cvm_estadistico": round(r.cvm_estadistico, 6),
                "cvm_p_valor": round(r.cvm_p_valor, 6),
                "cvm_aprueba": r.cvm_aprueba,
                "aprueba_global": r.aprueba_global,
                "nota_metodologica": r.nota_metodologica,
            }
            for r in resultados
        ]
        ruta = os.path.join(
            self.directorio_resultados, "validacion_transformada_inversa.csv"
        )
        pd.DataFrame(filas).to_csv(ruta, index=False, encoding="utf-8-sig")
        return ruta
