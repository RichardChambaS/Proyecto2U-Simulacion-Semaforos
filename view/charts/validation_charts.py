from __future__ import annotations

from typing import List

import matplotlib.pyplot as plt

from model.domain.results import ResultadoBondadAjuste
from .style import guardar


COLORES = ("#2B5B84", "#B36A2B", "#2E7D4F")


def graficar_validacion_transformada_inversa(
    directorio_salida: str,
    resultados: List[ResultadoBondadAjuste],
) -> str:
    fig, axes = plt.subplots(3, 2, figsize=(14.0, 12.0))

    for fila, resultado in enumerate(resultados):
        color = COLORES[fila % len(COLORES)]
        ax_hist = axes[fila, 0]
        ax_cdf = axes[fila, 1]

        ax_hist.hist(
            resultado.muestra_grafica,
            bins=60,
            density=True,
            color=color,
            alpha=0.35,
            edgecolor="white",
            label="Histograma empírico",
        )
        ax_hist.plot(
            resultado.malla_grafica,
            resultado.pdf_teorica,
            color=color,
            linewidth=2.0,
            label="PDF teórica",
        )
        ax_hist.set_xlabel("x")
        ax_hist.set_ylabel("Densidad")
        ax_hist.set_title(
            f"{resultado.nombre_distribucion} ({resultado.parametros_texto}) | "
            f"$\\chi^2$ p = {resultado.chi2_p_valor:.4f}"
        )
        ax_hist.legend(loc="best")

        ax_cdf.step(
            resultado.ecdf_x,
            resultado.ecdf_y,
            where="post",
            color=color,
            linewidth=1.6,
            label="ECDF empírica",
        )
        ax_cdf.plot(
            resultado.malla_grafica,
            resultado.cdf_teorica,
            color="#C0392B",
            linewidth=2.0,
            label="CDF teórica",
        )
        ax_cdf.set_xlabel("x")
        ax_cdf.set_ylabel("F(x)")
        ax_cdf.set_title(
            f"K-S D = {resultado.ks_estadistico:.4f} (p = {resultado.ks_p_valor:.4f}) | "
            f"CvM $W^2$ = {resultado.cvm_estadistico:.4f} (p = {resultado.cvm_p_valor:.4f})"
        )
        ax_cdf.legend(loc="best")
        ax_cdf.text(
            0.02,
            0.96,
            f"χ² obs = {resultado.chi2_obs:.2f} / crit = {resultado.chi2_crit:.2f}\n"
            f"Veredicto global: {'APRUEBA' if resultado.aprueba_global else 'RECHAZA'}",
            transform=ax_cdf.transAxes,
            va="top",
            fontsize=8.5,
            bbox={"boxstyle": "round", "facecolor": "white", "alpha": 0.85},
        )

    fig.suptitle(
        "Validación de la Transformada Inversa (PCG64 + SeedSequence)\n"
        f"N = {resultados[0].n_muestra:,} | α = {resultados[0].alpha:.2f} | "
        "χ², Kolmogorov-Smirnov y Cramér-von Mises",
        fontsize=13,
    )
    return guardar(fig, directorio_salida, "01_validacion_transformada_inversa.png")
