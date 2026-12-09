from __future__ import annotations

import math
import sys
from typing import Dict, List, Tuple

import pandas as pd

from model.domain.entities import EscenarioExperimental
from model.domain.results import (
    ResultadoBondadAjuste,
    ResultadoPoliticaMC,
    ResultadoReplicaDES,
    ResultadoWebster,
)
from view import ascii_charts


class ConsolaView:
    @staticmethod
    def mostrar_encabezado() -> None:
        linea = "=" * 82
        print(f"\n{linea}")
        print("  OPTIMIZACIÓN DE UN CRUCE SEMAFORIZADO DE ALTA CONGESTIÓN (MVC - PYTHON)")
        print("  Simulación Estocástica DES (NHPP) + Monte Carlo + Transformada Inversa")
        print(linea)

    @staticmethod
    def mostrar_menu() -> str:
        print("\nSeleccione una opción:")
        print("  [1] Ejecutar estudio completo (Validación Transformada Inversa + 3 Escenarios + Gráficas + CSV)")
        print("  [2] Ejecutar modo rápido de prueba (20 réplicas por política)")
        print("  [3] Solo validación de Transformada Inversa (Chi-cuadrado + K-S + Cramér-von Mises)")
        print("  [4] Solo Escenario 1 (No estacionario + Descarga Triangular)")
        print("  [5] Solo Escenario 3 (Calibración estacionaria vs. Fórmula de Webster)")
        print("  [6] Probar configuración manual interactiva (C, g1) con gráficos ASCII")
        print("  [0] Salir")
        return input("\nOpción -> ").strip()

    @staticmethod
    def mostrar_mensaje(texto: str) -> None:
        print(texto)

    @staticmethod
    def mostrar_barra_progreso(
        actual: int,
        total: int,
        etiqueta: str = "",
        t_transcurrido: float = 0.0,
        ancho: int = 28,
    ) -> None:
        linea = ascii_charts.render_barra_progreso(
            actual,
            total,
            etiqueta=etiqueta,
            t_transcurrido=t_transcurrido,
            ancho=ancho,
        )
        interactivo = bool(getattr(sys.stdout, "isatty", lambda: False)())
        if interactivo:
            fin = "\n" if total > 0 and actual >= total else ""
            sys.stdout.write("\r" + linea + fin)
            sys.stdout.flush()
        else:
            intervalo = 1 if total <= 10 else 10
            if actual == 1 or actual >= total or actual % intervalo == 0:
                print(linea)

    @staticmethod
    def mostrar_top_politicas_ascii(
        resultados: List[ResultadoPoliticaMC],
        top_n: int = 8,
    ) -> None:
        print("\n" + ascii_charts.render_top_politicas_ascii(resultados, top_n=top_n))

    @staticmethod
    def mostrar_malla_heatmap_ascii(
        resultados: List[ResultadoPoliticaMC],
        tiempo_perdido_L: float = 10.0,
    ) -> None:
        print(
            "\n"
            + ascii_charts.render_malla_heatmap_ascii(
                resultados, tiempo_perdido_L=tiempo_perdido_L
            )
        )

    @staticmethod
    def mostrar_perfil_colas_ascii(
        trayectoria: ResultadoReplicaDES,
        umbral: int = 30,
        alto: int = 10,
    ) -> None:
        print(
            "\n"
            + ascii_charts.render_perfil_colas_24h_ascii(
                trayectoria, umbral=umbral, alto=alto
            )
        )

    @staticmethod
    def _leer_texto(mensaje: str, defecto: str) -> str | None:
        try:
            valor = input(mensaje).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return None
        if valor.lower() in {"q", "quit", "cancelar", "salir"}:
            return None
        return valor if valor else defecto

    @staticmethod
    def _leer_float(mensaje: str, defecto: float) -> float | None:
        while True:
            texto = ConsolaView._leer_texto(mensaje, f"{defecto:g}")
            if texto is None:
                return None
            try:
                valor = float(texto.replace(",", "."))
            except ValueError:
                print("  Valor numerico invalido. Intente de nuevo o escriba 'q' para cancelar.")
                continue
            if not math.isfinite(valor) or valor <= 0.0:
                print("  El valor debe ser un numero positivo. Intente de nuevo o escriba 'q'.")
                continue
            return valor

    @staticmethod
    def _leer_entero(mensaje: str, defecto: int, minimo: int, maximo: int) -> int | None:
        while True:
            texto = ConsolaView._leer_texto(mensaje, str(defecto))
            if texto is None:
                return None
            try:
                valor = int(texto)
            except ValueError:
                print(
                    f"  Entero invalido. Use un valor entre {minimo} y {maximo} "
                    "o escriba 'q' para cancelar."
                )
                continue
            if not (minimo <= valor <= maximo):
                print(
                    f"  Fuera de rango. Use un valor entre {minimo} y {maximo} "
                    "o escriba 'q' para cancelar."
                )
                continue
            return valor

    @staticmethod
    def pedir_configuracion_manual(
        escenarios: Dict[str, EscenarioExperimental],
    ) -> Tuple[EscenarioExperimental, float, float, int] | None:
        mapa = {
            "1": "no_estacionario_triangular",
            "2": "no_estacionario_uniforme",
            "3": "estacionario_calibracion",
        }
        print("\n" + "-" * 82)
        print("  PRUEBA MANUAL DE CONFIGURACION (C, g1)")
        print("  Escriba 'q' en cualquier momento para cancelar.")
        print("-" * 82)

        while True:
            opcion = ConsolaView._leer_texto(
                "Escenario [1] Triangular, [2] Uniforme, [3] Estacionario (por defecto 1): ",
                "1",
            )
            if opcion is None:
                return None
            if opcion in mapa:
                break
            print("  Escenario invalido: use 1, 2 o 3.")

        escenario = escenarios[mapa[opcion]]
        perdido = escenario.tiempo_perdido_L
        minimo_c = perdido + escenario.g1_min + escenario.g2_min

        while True:
            ciclo = ConsolaView._leer_float(
                f"Ciclo C en segundos (por defecto 90, minimo factible {minimo_c:.0f}): ",
                90.0,
            )
            if ciclo is None:
                return None
            verde_1 = ConsolaView._leer_float(
                f"Verde via 1 g1 en segundos (por defecto 48, minimo {escenario.g1_min:.0f}): ",
                48.0,
            )
            if verde_1 is None:
                return None

            verde_2 = ciclo - perdido - verde_1
            if ciclo < minimo_c:
                print(
                    f"  Invalido: C={ciclo:.0f}s < minimo factible {minimo_c:.0f}s "
                    "(L + g1_min + g2_min)."
                )
                continue
            if verde_1 < escenario.g1_min:
                print(f"  Invalido: g1={verde_1:.0f}s < g1_min={escenario.g1_min:.0f}s.")
                continue
            if verde_2 < escenario.g2_min:
                print(
                    f"  Invalido: g2 = C - L - g1 = {verde_2:.0f}s "
                    f"< g2_min={escenario.g2_min:.0f}s."
                )
                continue
            break

        replicas = ConsolaView._leer_entero(
            "Replicas Monte Carlo [5-100] (por defecto 20): ", 20, 5, 100
        )
        if replicas is None:
            return None
        return escenario, ciclo, verde_1, replicas

    @staticmethod
    def mostrar_validacion_transformada_inversa(
        resultados: List[ResultadoBondadAjuste],
    ) -> None:
        print("\n" + "-" * 82)
        print("  1. VALIDACIÓN DE LA TRANSFORMADA INVERSA (PCG64 + SeedSequence)")
        print("-" * 82)
        if not resultados:
            print("  No hay resultados de validación.")
            return

        print(
            f"  Tamaño de muestra N = {resultados[0].n_muestra:,} | "
            f"Nivel de significancia alpha = {resultados[0].alpha:.2f}"
        )
        print(
            "  Distribuciones: Exponencial(lambda=0.25 s^-1), "
            "Triangular(1.5, 2.0, 2.5) y Uniforme(1.5, 2.5)"
        )

        filas = []
        for r in resultados:
            veredicto = "APRUEBA" if r.aprueba_global else "RECHAZA"
            filas.append({
                "Distribución": r.nombre_distribucion,
                "Media T": f"{r.media_teorica:.4f}",
                "Media E": f"{r.media_empirica:.4f}",
                "Var T": f"{r.varianza_teorica:.4f}",
                "Var E": f"{r.varianza_empirica:.4f}",
                "Chi2": f"{r.chi2_obs:.2f} (p={r.chi2_p_valor:.4f})",
                "K-S": f"{r.ks_estadistico:.4f} (p={r.ks_p_valor:.4f})",
                "CvM": f"{r.cvm_estadistico:.4f} (p={r.cvm_p_valor:.4f})",
                "Veredicto": veredicto,
            })
        print()
        print(pd.DataFrame(filas).to_string(index=False))

        for r in resultados:
            print(
                f"\n  • {r.nombre_distribucion} ({r.parametros_texto}), "
                f"k={len(r.frecuencias_obs)}, gl={r.chi2_gl}:"
            )
            print(
                f"      chi2_obs = {r.chi2_obs:8.4f} | chi2_crit = {r.chi2_crit:8.4f} | "
                f"p-valor = {r.chi2_p_valor:.4f} -> "
                f"{'APRUEBA' if r.chi2_aprueba else 'RECHAZA'} H0"
            )
            print(
                f"      K-S  D = {r.ks_estadistico:.4f} | p-valor = {r.ks_p_valor:.4f} -> "
                f"{'APRUEBA' if r.ks_aprueba else 'RECHAZA'} H0"
            )
            print(
                f"      CvM W² = {r.cvm_estadistico:.4f} | p-valor = {r.cvm_p_valor:.4f} -> "
                f"{'APRUEBA' if r.cvm_aprueba else 'RECHAZA'} H0"
            )
        print(f"\n  Nota: {resultados[0].nota_metodologica}")

    @staticmethod
    def mostrar_verificacion_nhpp(
        escenario: EscenarioExperimental,
        esp_1: float,
        esp_2: float,
        obs_1: float,
        obs_2: float,
        ef_1: float,
        ef_2: float,
    ) -> None:
        print(f"\n  Verificación de llegadas NHPP ({escenario.nombre}):")
        print(f"    Vía 1 -> Esperado: {esp_1:7.1f} veh/día | Simulado prom.: {obs_1:7.1f} | Eficiencia thinning: {ef_1*100:5.1f}%")
        print(f"    Vía 2 -> Esperado: {esp_2:7.1f} veh/día | Simulado prom.: {obs_2:7.1f} | Eficiencia thinning: {ef_2*100:5.1f}%")

    @staticmethod
    def mostrar_resumen_escenario(
        escenario: EscenarioExperimental,
        resultados: List[ResultadoPoliticaMC],
        top_n: int = 8,
    ) -> None:
        ordenados = sorted(resultados, key=lambda r: r.demora_media_veh_min)
        opt = ordenados[0]
        peor = ordenados[-1]

        print("\n" + "-" * 82)
        print(f"  RESULTADOS MONTE CARLO: {escenario.nombre}")
        print(f"  Réplicas: N_rep = {opt.n_replicas} | Políticas evaluadas: {len(resultados)}")
        print("-" * 82)

        filas = []
        seleccion = ordenados[:top_n]
        if peor not in seleccion:
            seleccion.append(peor)

        for idx, r in enumerate(seleccion):
            etiqueta = "ÓPTIMA" if r is opt else ("PEOR" if r is peor else f"#{idx + 1}")
            filas.append({
                "Rank": etiqueta,
                "C(s)": int(r.ciclo_C),
                "g1(s)": int(r.verde_g1),
                "g2(s)": int(r.verde_g2),
                "W_med(v-m)": round(r.demora_media_veh_min, 1),
                "SE": round(r.error_estandar_mc, 1),
                "d_prom(s)": round(r.espera_promedio_s, 2),
                "Atend.": round(r.atendidos_promedio, 0),
                "maxQ1": round(r.cola_max_promedio_1, 1),
                "maxQ2": round(r.cola_max_promedio_2, 1),
                "p_t(%)": round(r.p_tiempo_critico * 100, 2),
                "p_d(%)": round(r.p_dia_critico * 100, 1),
            })

        print(pd.DataFrame(filas).to_string(index=False))

        ahorro_pct = (1.0 - opt.demora_media_veh_min / peor.demora_media_veh_min) * 100.0
        print(
            f"\n  Política óptima theta* = (C={opt.ciclo_C:.0f}s, g1={opt.verde_g1:.0f}s, g2={opt.verde_g2:.0f}s) | "
            f"W = {opt.demora_media_veh_min:.1f} veh-min | IC 95%: [{opt.ic95_inf:.1f}, {opt.ic95_sup:.1f}]"
        )
        print(
            f"  Reducción de demora frente a la peor configuración evaluada: {ahorro_pct:.1f}% "
            f"(cola residual media óptima: {opt.cola_residual_promedio:.2f} veh)"
        )

    @staticmethod
    def mostrar_sensibilidad(
        opt_triang: ResultadoPoliticaMC,
        opt_unif: ResultadoPoliticaMC,
    ) -> None:
        print("\n" + "-" * 82)
        print("  ANÁLISIS DE SENSIBILIDAD: DESCARGA TRIANGULAR vs. UNIFORME (mismo E[H]=2.0 s)")
        print("-" * 82)
        diff_w = opt_unif.demora_media_veh_min - opt_triang.demora_media_veh_min
        diff_pct = (diff_w / opt_triang.demora_media_veh_min) * 100.0
        print(
            f"  • Triangular (Var=0.0417 s^2): theta*=({opt_triang.ciclo_C:.0f}, {opt_triang.verde_g1:.0f}) | "
            f"W = {opt_triang.demora_media_veh_min:.1f} +- {opt_triang.error_estandar_mc:.1f} | "
            f"p_tiempo = {opt_triang.p_tiempo_critico*100:.2f}% | p_dia = {opt_triang.p_dia_critico*100:.1f}%"
        )
        print(
            f"  • Uniforme   (Var=0.0833 s^2): theta*=({opt_unif.ciclo_C:.0f}, {opt_unif.verde_g1:.0f}) | "
            f"W = {opt_unif.demora_media_veh_min:.1f} +- {opt_unif.error_estandar_mc:.1f} | "
            f"p_tiempo = {opt_unif.p_tiempo_critico*100:.2f}% | p_dia = {opt_unif.p_dia_critico*100:.1f}%"
        )
        print(f"  • Variación en demora esperada: {diff_w:+.1f} veh-min ({diff_pct:+.2f}%)")

    @staticmethod
    def mostrar_contraste_webster(
        webster_est: ResultadoWebster,
        des_en_webster: ResultadoPoliticaMC,
        webster_prom_ne: ResultadoWebster,
        webster_pico_ne: ResultadoWebster,
        opt_ne: ResultadoPoliticaMC | None = None,
    ) -> None:
        print("\n" + "-" * 82)
        print("  VALIDACIÓN ANALÍTICA CONTRA LA FÓRMULA DE WEBSTER")
        print("-" * 82)
        err_d = abs(des_en_webster.espera_promedio_s - webster_est.d_ponderada_s) / webster_est.d_ponderada_s * 100.0
        print("  A) Régimen estacionario subsaturado (q1=720, q2=540 veh/h, Y=0.70):")
        print(
            f"     Webster -> C_W={webster_est.C_optimo:.2f}s, g1={webster_est.g1_optimo:.2f}s, g2={webster_est.g2_optimo:.2f}s | "
            f"d_pond={webster_est.d_ponderada_s:.2f}s (d1={webster_est.d1_s:.2f}s, d2={webster_est.d2_s:.2f}s)"
        )
        print(
            f"     DES MC  -> d_pond={des_en_webster.espera_promedio_s:.2f}s "
            f"(d1={des_en_webster.espera_promedio_via_1_s:.2f}s, d2={des_en_webster.espera_promedio_via_2_s:.2f}s) | "
            f"Error relativo vs. Webster: {err_d:.2f}%"
        )

        print("\n  B) Régimen no estacionario (contraste con supuestos estáticos de Webster):")
        print(
            f"     Webster (flujo promedio diario, Y={webster_prom_ne.Y_total:.3f}): "
            f"C_W={webster_prom_ne.C_optimo:.1f}s, g1={webster_prom_ne.g1_optimo:.1f}s, g2={webster_prom_ne.g2_optimo:.1f}s"
        )
        print(
            f"     Webster (flujo hora pico tarde, Y={webster_pico_ne.Y_total:.3f}): "
            f"C_W={webster_pico_ne.C_optimo:.1f}s, g1={webster_pico_ne.g1_optimo:.1f}s, g2={webster_pico_ne.g2_optimo:.1f}s"
        )
        if opt_ne is not None:
            print(
                f"     Óptimo Estocástico DES (24 h NHPP): "
                f"C*={opt_ne.ciclo_C:.0f}s, g1*={opt_ne.verde_g1:.0f}s, g2*={opt_ne.verde_g2:.0f}s"
            )

    @staticmethod
    def mostrar_prueba_manual(
        escenario: EscenarioExperimental,
        resultado: ResultadoPoliticaMC,
        webster_politica: ResultadoWebster,
        webster_promedio: ResultadoWebster,
        webster_pico: ResultadoWebster,
        trayectoria: ResultadoReplicaDES,
    ) -> None:
        print("\n" + "-" * 82)
        print(f"  PRUEBA MANUAL DE POLITICA: {escenario.nombre}")
        print("-" * 82)
        print(
            f"  Politica: (C={resultado.ciclo_C:.0f}s, g1={resultado.verde_g1:.0f}s, "
            f"g2={resultado.verde_g2:.0f}s) | N_rep={resultado.n_replicas}"
        )
        print(
            f"  W_media = {resultado.demora_media_veh_min:.1f} veh-min | "
            f"IC 95%: [{resultado.ic95_inf:.1f}, {resultado.ic95_sup:.1f}] | "
            f"SE = {resultado.error_estandar_mc:.1f}"
        )
        print(
            f"  Espera promedio total = {resultado.espera_promedio_s:.2f}s | "
            f"via 1 = {resultado.espera_promedio_via_1_s:.2f}s | "
            f"via 2 = {resultado.espera_promedio_via_2_s:.2f}s"
        )
        print(
            f"  Atendidos = {resultado.atendidos_promedio:.0f} de "
            f"{resultado.llegadas_promedio:.0f} | "
            f"maxQ1 = {resultado.cola_max_promedio_1:.1f} | "
            f"maxQ2 = {resultado.cola_max_promedio_2:.1f}"
        )
        print(
            f"  p_tiempo = {resultado.p_tiempo_critico * 100.0:.2f}% | "
            f"p_dia = {resultado.p_dia_critico * 100.0:.1f}%"
        )

        print("\n  A) Contraste directo en la politica evaluada (C, g1):")
        print(
            f"    Tasas promedio diarias: q1={webster_politica.q1_vh:.1f} veh/h, "
            f"q2={webster_politica.q2_vh:.1f} veh/h | "
            f"Politica (C={webster_politica.C_optimo:.0f}s, "
            f"g1={webster_politica.g1_optimo:.0f}s, "
            f"g2={webster_politica.g2_optimo:.0f}s)"
        )
        if webster_politica.x1 < 1.0 and webster_politica.x2 < 1.0:
            if webster_politica.d_ponderada_s > 0.0:
                error = (
                    abs(resultado.espera_promedio_s - webster_politica.d_ponderada_s)
                    / webster_politica.d_ponderada_s
                    * 100.0
                )
                detalle_error = f"error relativo real = {error:.2f}%"
            else:
                detalle_error = "error relativo real no calculable (d_pond = 0)."
            print(
                f"    Subsat. (x1={webster_politica.x1:.3f} < 1, "
                f"x2={webster_politica.x2:.3f} < 1): "
                f"DES MC d_pond={resultado.espera_promedio_s:.2f}s vs "
                f"Webster(C, g1) d_pond={webster_politica.d_ponderada_s:.2f}s | "
                f"{detalle_error}"
            )
        else:
            print(
                f"    Sobresaturada (x1={webster_politica.x1:.3f}, "
                f"x2={webster_politica.x2:.3f}): la formula estacionaria de "
                "Webster diverge (x >= 1); no se calcula error relativo."
            )

        print("\n  B) Referencia óptima de Webster:")
        if webster_promedio.factible:
            print(
                f"    Flujo promedio diario -> C_W={webster_promedio.C_optimo:.1f}s, "
                f"g1_W={webster_promedio.g1_optimo:.1f}s, "
                f"g2_W={webster_promedio.g2_optimo:.1f}s, "
                f"d_pond={webster_promedio.d_ponderada_s:.2f}s"
            )
            diferencia = resultado.espera_promedio_s - webster_promedio.d_ponderada_s
            print(
                f"    Diferencia respecto al óptimo de Webster (flujo promedio): "
                f"{diferencia:+.2f}s/vehiculo "
                "(mezcla suboptimidad de la politica y error de simulacion; "
                "no es un error relativo)"
            )
        else:
            print("    Flujo promedio diario -> Webster infactible (Y >= 1).")
        if webster_pico.factible:
            print(
                f"    Flujo hora pico      -> C_W={webster_pico.C_optimo:.1f}s, "
                f"g1_W={webster_pico.g1_optimo:.1f}s, "
                f"g2_W={webster_pico.g2_optimo:.1f}s, "
                f"d_pond={webster_pico.d_ponderada_s:.2f}s"
            )
        else:
            print("    Flujo hora pico      -> Webster infactible (Y >= 1).")

        if escenario.es_estacionario:
            print("    Nota: en regimen estacionario Webster es una referencia directa.")
        else:
            print("    Nota: en regimen no estacionario Webster es solo una referencia estatica.")

        ConsolaView.mostrar_perfil_colas_ascii(
            trayectoria, umbral=escenario.umbral_cola_critica
        )
