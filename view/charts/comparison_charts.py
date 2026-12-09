from __future__ import annotations

from typing import List, Tuple

from .style import guardar

import matplotlib.pyplot as plt
import numpy as np

from model.domain.results import ResultadoPoliticaMC, ResultadoWebster


def graficar_sensibilidad_descarga(
    directorio_salida: str,
    opt_triang: ResultadoPoliticaMC,
    opt_unif: ResultadoPoliticaMC,
) -> str:
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))

    etiquetas = [
        "Triangular(1.5, 2.0, 2.5)\n" + r"Var=0.0417 $s^2$",
        "Uniforme(1.5, 2.5)\n" + r"Var=0.0833 $s^2$",
    ]
    colores = ["#2E86C1", "#E67E22"]

    ax1 = axes[0]
    medias = [opt_triang.demora_media_veh_min, opt_unif.demora_media_veh_min]
    errores_ic = [
        opt_triang.ic95_sup - opt_triang.demora_media_veh_min,
        opt_unif.ic95_sup - opt_unif.demora_media_veh_min,
    ]
    bars = ax1.bar(etiquetas, medias, yerr=errores_ic, capsize=6, color=colores, width=0.52, alpha=0.9)
    ax1.set_ylabel(r"Demora diaria esperada $\bar{W}$ (veh-min)")
    ax1.set_title(r"Sensibilidad de $\bar{W}$ ante Varianza de Descarga (IC 95%)")
    for bar, val in zip(bars, medias):
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            val + max(errores_ic) * 1.15,
            f"{val:,.1f}",
            ha="center", va="bottom", fontweight="bold",
        )

    ax2 = axes[1]
    x = np.arange(2)
    ancho = 0.34
    p_t = [opt_triang.p_tiempo_critico * 100.0, opt_unif.p_tiempo_critico * 100.0]
    p_d = [opt_triang.p_dia_critico * 100.0, opt_unif.p_dia_critico * 100.0]
    b1 = ax2.bar(x - ancho / 2, p_t, ancho, label=r"$\hat{p}_{tiempo}$ (% del día con Q > 30)", color="#1F618D")
    b2 = ax2.bar(x + ancho / 2, p_d, ancho, label=r"$\hat{p}_{dia}$ (% de días con colapso Q > 30)", color="#C0392B")
    ax2.set_xticks(x)
    ax2.set_xticklabels(["Triangular", "Uniforme"])
    ax2.set_ylabel("Probabilidad estimada (%)")
    ax2.set_title(r"Indicadores de Congestión Crítica ($Q > 30$ vehículos)")
    ax2.legend()
    for b in list(b1) + list(b2):
        h = b.get_height()
        ax2.text(b.get_x() + b.get_width() / 2, h + 0.8, f"{h:.2f}%", ha="center", va="bottom", fontsize=8)

    return guardar(fig, directorio_salida, "06_sensibilidad_triangular_vs_uniforme.png")


def graficar_validacion_webster(
    directorio_salida: str,
    curva_calibracion: List[Tuple[float, float, float, float]],
    webster_est: ResultadoWebster,
    webster_prom_ne: ResultadoWebster,
    webster_pico_ne: ResultadoWebster,
    opt_ne: ResultadoPoliticaMC,
) -> str:
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.7))

    ax1 = axes[0]
    cs = [x[0] for x in curva_calibracion]
    d_web = [x[1] for x in curva_calibracion]
    d_des = [x[2] for x in curva_calibracion]

    ax1.plot(cs, d_web, "o-", color="#C0392B", linewidth=2.0, label=r"Fórmula analítica de Webster $d(C)$")
    ax1.plot(cs, d_des, "s--", color="#1F618D", linewidth=2.0, label="Simulación estocástica DES (Monte Carlo)")
    ax1.axvline(
        webster_est.C_optimo, color="#7F8C8D", linestyle=":", linewidth=1.4,
        label=rf"$C_W$ óptimo = {webster_est.C_optimo:.1f} s",
    )
    ax1.set_xlabel(r"Duración del ciclo $C$ (s)")
    ax1.set_ylabel("Demora media por vehículo (s/veh)")
    ax1.set_title(r"Calibración en Flujo Estacionario Subsaturado ($Y = 0.70$)")
    ax1.legend()

    ax2 = axes[1]
    categorias = ["Webster\n(Flujo prom. 24h)", "Óptimo DES\n(NHPP 24h)", "Webster\n(Hora pico tarde)"]
    valores_c = [webster_prom_ne.C_optimo, opt_ne.ciclo_C, webster_pico_ne.C_optimo]
    colores = ["#7FB3D5", "#1E8449", "#E74C3C"]
    bars = ax2.bar(categorias, valores_c, color=colores, width=0.52, alpha=0.92)
    ax2.set_ylabel(r"Ciclo semafórico recomendado $C$ (s)")
    ax2.set_title("Régimen No Estacionario: DES vs. Supuestos Estáticos de Webster")
    for bar, val in zip(bars, valores_c):
        ax2.text(
            bar.get_x() + bar.get_width() / 2, val + 2.0, f"{val:.1f} s",
            ha="center", va="bottom", fontweight="bold",
        )

    return guardar(fig, directorio_salida, "07_validacion_webster.png")
