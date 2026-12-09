from __future__ import annotations

from typing import List

from .style import guardar

import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import t as t_student

from model.domain.entities import EscenarioExperimental
from model.domain.results import (
    ResultadoLlegadasNHPP,
    ResultadoPoliticaMC,
    ResultadoReplicaDES,
    ResultadoWebster,
)


def graficar_perfil_demanda_nhpp(
    directorio_salida: str,
    escenario: EscenarioExperimental,
    llegadas_crn: List[ResultadoLlegadasNHPP],
) -> str:
    fig, ax = plt.subplots(figsize=(10.5, 4.6))
    horas_edges = np.arange(0, 25, 1)
    centros = horas_edges[:-1] + 0.5

    conteos_1 = np.zeros(24)
    conteos_2 = np.zeros(24)
    for rep in llegadas_crn:
        h1, _ = np.histogram(np.asarray(rep.tiempos_via_1) / 3600.0, bins=horas_edges)
        h2, _ = np.histogram(np.asarray(rep.tiempos_via_2) / 3600.0, bins=horas_edges)
        conteos_1 += h1
        conteos_2 += h2
    conteos_1 /= len(llegadas_crn)
    conteos_2 /= len(llegadas_crn)

    t_grid = np.linspace(0, 23.99, 500)
    lam1_teo = [escenario.tasas_en_tiempo(h * 3600.0)[0] * 3600.0 for h in t_grid]
    lam2_teo = [escenario.tasas_en_tiempo(h * 3600.0)[1] * 3600.0 for h in t_grid]

    ax.axvspan(7, 9, color="#E74C3C", alpha=0.12, label="Horas pico (07:00-09:00, 17:00-19:00)")
    ax.axvspan(17, 19, color="#E74C3C", alpha=0.12)

    ax.plot(t_grid, lam1_teo, color="#1F4E79", linewidth=2.2, label=r"Teórica $\lambda_1(t)$ (Vía Principal)")
    ax.plot(t_grid, lam2_teo, color="#D35400", linewidth=2.2, label=r"Teórica $\lambda_2(t)$ (Vía Secundaria)")
    ax.scatter(centros, conteos_1, color="#1F4E79", s=28, zorder=5, label="Simulada NHPP Vía 1 (prom. réplicas)")
    ax.scatter(centros, conteos_2, color="#D35400", s=28, marker="s", zorder=5, label="Simulada NHPP Vía 2 (prom. réplicas)")

    ax.set_xlim(0, 24)
    ax.set_xticks(range(0, 25, 2))
    ax.set_xlabel("Hora del día")
    ax.set_ylabel("Tasa de llegada (veh/h)")
    ax.set_title("Verificación del Proceso de Poisson No Homogéneo (Adelgazamiento Lewis-Shedler)")
    ax.legend(loc="upper left", ncol=2, frameon=True)

    return guardar(fig, directorio_salida, "02_perfil_demanda_nhpp.png")


def graficar_convergencia_montecarlo(
    directorio_salida: str,
    politica_optima: ResultadoPoliticaMC,
) -> str:
    demoras = politica_optima.demoras_por_replica
    n = len(demoras)
    indices = np.arange(1, n + 1)

    medias = np.cumsum(demoras) / indices
    errores_se = np.zeros(n)
    ic_inf = np.zeros(n)
    ic_sup = np.zeros(n)

    for i in range(n):
        if i >= 1:
            s = float(np.std(demoras[: i + 1], ddof=1))
            se = s / np.sqrt(i + 1)
            t_c = float(t_student.ppf(0.975, df=i))
            errores_se[i] = se
            ic_inf[i] = medias[i] - t_c * se
            ic_sup[i] = medias[i] + t_c * se
        else:
            errores_se[i] = np.nan
            ic_inf[i] = medias[i]
            ic_sup[i] = medias[i]

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))

    ax1 = axes[0]
    ax1.plot(indices, medias, color="#1B4F72", linewidth=2.0, label=r"Media acumulada $\bar{W}(n)$")
    ax1.fill_between(indices[1:], ic_inf[1:], ic_sup[1:], color="#5DADE2", alpha=0.28, label="IC 95%")
    ax1.axhline(medias[-1], color="#C0392B", linestyle="--", linewidth=1.2, label=f"Estimador final = {medias[-1]:.1f}")
    ax1.set_xlabel(r"Número de réplicas Monte Carlo ($n$)")
    ax1.set_ylabel(r"Demora diaria esperada $\bar{W}$ (veh-min)")
    ax1.set_title(
        rf"Convergencia de $\bar{{W}}$ para Política Óptima (C={politica_optima.ciclo_C:.0f}s, $g_1$={politica_optima.verde_g1:.0f}s)"
    )
    ax1.legend()

    ax2 = axes[1]
    n_valid = indices[4:]
    se_valid = errores_se[4:]
    curva_teo = se_valid[0] * np.sqrt(n_valid[0] / n_valid)
    ax2.plot(n_valid, se_valid, color="#196F3D", linewidth=2.0, label=r"Error estándar empírico $\mathrm{SE}(\bar{W})$")
    ax2.plot(n_valid, curva_teo, color="#7F8C8D", linestyle="--", linewidth=1.6, label=r"Referencia teórica $\propto n^{-1/2}$")
    ax2.set_xlabel(r"Número de réplicas Monte Carlo ($n$)")
    ax2.set_ylabel("Error estándar (veh-min)")
    ax2.set_title(r"Decaimiento del Error Estándar Monte Carlo $\mathcal{O}(N_{rep}^{-1/2})$")
    ax2.legend()

    return guardar(fig, directorio_salida, "03_convergencia_montecarlo.png")


def graficar_superficie_malla(
    directorio_salida: str,
    resultados: List[ResultadoPoliticaMC],
    webster_prom: ResultadoWebster,
    webster_pico: ResultadoWebster,
    tiempo_perdido_L: float = 10.0,
) -> str:
    ciclos = sorted({r.ciclo_C for r in resultados})
    props = sorted({round(r.verde_g1 / (r.ciclo_C - tiempo_perdido_L), 2) for r in resultados})

    matriz = np.full((len(props), len(ciclos)), np.nan)
    for r in resultados:
        c_idx = ciclos.index(r.ciclo_C)
        p_val = round(r.verde_g1 / (r.ciclo_C - tiempo_perdido_L), 2)
        if p_val in props:
            p_idx = props.index(p_val)
            matriz[p_idx, c_idx] = r.demora_media_veh_min

    opt = min(resultados, key=lambda r: r.demora_media_veh_min)

    fig, ax = plt.subplots(figsize=(10.5, 5.2))
    im = ax.imshow(matriz, origin="lower", cmap="RdYlGn_r", aspect="auto")
    cbar = fig.colorbar(im, ax=ax)
    cbar.set_label(r"Demora diaria esperada $\bar{W}$ (veh-min)")

    ax.set_xticks(range(len(ciclos)))
    ax.set_xticklabels([f"{int(c)}" for c in ciclos])
    ax.set_yticks(range(len(props)))
    ax.set_yticklabels([f"{int(p*100)}%" for p in props])
    ax.set_xlabel(r"Duración del ciclo $C$ (s)")
    ax.set_ylabel(r"Proporción de verde efectivo en Vía 1: $g_1 / (C - L)$")
    ax.set_title(
        r"Superficie de Respuesta $\bar{W}(C, g_1)$ sobre la Malla Factible $\mathcal{G}$" + "\n"
        + rf"Óptimo DES: $C^*$={opt.ciclo_C:.0f}s, $g_1^*$={opt.verde_g1:.0f}s | "
        + rf"Webster prom.: $C_W$={webster_prom.C_optimo:.1f}s | Webster pico: $C_W$={webster_pico.C_optimo:.1f}s"
    )
    ax.grid(False)

    for i in range(len(props)):
        for j in range(len(ciclos)):
            val = matriz[i, j]
            if not np.isnan(val):
                es_opt = (
                    ciclos[j] == opt.ciclo_C
                    and props[i] == round(opt.verde_g1 / (opt.ciclo_C - tiempo_perdido_L), 2)
                )
                texto = f"{val:,.0f}\n*" if es_opt else f"{val:,.0f}"
                ax.text(
                    j, i, texto, ha="center", va="center",
                    fontsize=8, fontweight="bold" if es_opt else "normal",
                    color="black",
                )

    return guardar(fig, directorio_salida, "04_superficie_malla_demora.png")


def graficar_perfil_colas_comparativo(
    directorio_salida: str,
    trayectoria_opt: ResultadoReplicaDES,
    trayectoria_peor: ResultadoReplicaDES,
    politica_opt: ResultadoPoliticaMC,
    politica_peor: ResultadoPoliticaMC,
    umbral_critico: int = 30,
) -> str:
    assert trayectoria_opt.trayectoria_t_horas is not None
    assert trayectoria_peor.trayectoria_t_horas is not None

    t_h = trayectoria_opt.trayectoria_t_horas
    fig, axes = plt.subplots(2, 1, figsize=(11, 6.8), sharex=True)

    ax1 = axes[0]
    ax1.axvspan(7, 9, color="#E74C3C", alpha=0.10)
    ax1.axvspan(17, 19, color="#E74C3C", alpha=0.10)
    ax1.plot(
        t_h, trayectoria_peor.trayectoria_q1, color="#C0392B", alpha=0.85, linewidth=1.6,
        label=rf"Peor política (C={politica_peor.ciclo_C:.0f}s, $g_1$={politica_peor.verde_g1:.0f}s)",
    )
    ax1.plot(
        t_h, trayectoria_opt.trayectoria_q1, color="#1F618D", linewidth=1.9,
        label=rf"Política óptima (C={politica_opt.ciclo_C:.0f}s, $g_1$={politica_opt.verde_g1:.0f}s)",
    )
    ax1.axhline(umbral_critico, color="#2C3E50", linestyle="--", linewidth=1.2, label=f"Umbral crítico Q = {umbral_critico} veh")
    ax1.set_ylabel(r"Cola Vía 1: $Q_1(t)$ (veh)")
    ax1.set_title("Evolución Diaria de Colas (Réplica Representativa con CRN): Óptima vs. Peor Política")
    ax1.legend(loc="upper left")

    ax2 = axes[1]
    ax2.axvspan(7, 9, color="#E74C3C", alpha=0.10, label="Franjas pico (07:00-09:00 y 17:00-19:00)")
    ax2.axvspan(17, 19, color="#E74C3C", alpha=0.10)
    ax2.plot(
        t_h, trayectoria_peor.trayectoria_q2, color="#D35400", alpha=0.85, linewidth=1.6,
        label=rf"Peor política ($g_2$={politica_peor.verde_g2:.0f}s)",
    )
    ax2.plot(
        t_h, trayectoria_opt.trayectoria_q2, color="#1E8449", linewidth=1.9,
        label=rf"Política óptima ($g_2$={politica_opt.verde_g2:.0f}s)",
    )
    ax2.axhline(umbral_critico, color="#2C3E50", linestyle="--", linewidth=1.2)
    ax2.set_xlim(0, 24)
    ax2.set_xticks(range(0, 25, 2))
    ax2.set_xlabel("Hora del día")
    ax2.set_ylabel(r"Cola Vía 2: $Q_2(t)$ (veh)")
    ax2.legend(loc="upper left")

    return guardar(fig, directorio_salida, "05_perfil_colas_optima_vs_peor.png")
