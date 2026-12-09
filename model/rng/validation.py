from __future__ import annotations

from typing import Callable, List, Sequence

import numpy as np
from scipy.stats import chi2, cramervonmises, expon, kstest, triang, uniform

from model.domain.results import ResultadoBondadAjuste
from model.rng.transformada_inversa import GeneradorTransformadaInversa
from model.scenarios.presets import (
    DESCARGA_TRIANGULAR,
    DESCARGA_UNIFORME,
    TASA_MAXIMA_VS,
)


NOTA_METODOLOGICA = (
    "No rechazar H0 indica consistencia estadística con la distribución teórica "
    "al nivel alpha; no demuestra igualdad determinista."
)


def evaluar_bondad_ajuste(
    muestra: Sequence[float],
    *,
    nombre_distribucion: str,
    parametros_texto: str,
    cdf_teorica: Callable[[np.ndarray], np.ndarray],
    ppf_teorica: Callable[[np.ndarray], np.ndarray],
    pdf_teorica: Callable[[np.ndarray], np.ndarray],
    media_teorica: float,
    varianza_teorica: float,
    alpha: float = 0.05,
    k: int = 10,
    n_grafica: int = 5_000,
) -> ResultadoBondadAjuste:
    datos = np.asarray(muestra, dtype=float)
    n = int(datos.size)
    if not 0.0 < alpha < 1.0:
        raise ValueError("alpha debe estar en el intervalo (0, 1).")
    if k < 2 or n < 5 * k:
        raise ValueError("El tamaño de muestra es insuficiente para la prueba chi-cuadrado.")
    if not np.all(np.isfinite(datos)):
        raise ValueError("La muestra contiene valores no finitos.")

    probabilidades = np.linspace(0.0, 1.0, k + 1)
    bordes_teoricos = np.asarray(ppf_teorica(probabilidades), dtype=float)
    bordes_interiores = bordes_teoricos[1:-1]
    indices = np.searchsorted(bordes_interiores, datos, side="right")
    frecuencias_obs = np.bincount(indices, minlength=k).astype(float)
    frecuencia_esp = n / k
    chi2_obs = float(np.sum((frecuencias_obs - frecuencia_esp) ** 2 / frecuencia_esp))
    chi2_gl = k - 1
    chi2_crit = float(chi2.ppf(1.0 - alpha, df=chi2_gl))
    chi2_p_valor = float(chi2.sf(chi2_obs, df=chi2_gl))
    chi2_aprueba = bool(chi2_p_valor >= alpha)

    ks_resultado = kstest(datos, cdf_teorica)
    ks_estadistico = float(ks_resultado.statistic)
    ks_p_valor = float(ks_resultado.pvalue)
    ks_aprueba = bool(ks_p_valor >= alpha)

    cvm_resultado = cramervonmises(datos, cdf_teorica)
    cvm_estadistico = float(cvm_resultado.statistic)
    cvm_p_valor = float(cvm_resultado.pvalue)
    cvm_aprueba = bool(cvm_p_valor >= alpha)

    bordes_bins = bordes_teoricos.copy()
    bordes_bins[0] = float(np.min(datos))
    bordes_bins[-1] = float(np.max(datos))

    datos_ordenados = np.sort(datos)
    cantidad_grafica = min(n, n_grafica)
    indices_grafica = np.linspace(0, n - 1, cantidad_grafica).astype(int)
    ecdf_x = datos_ordenados[indices_grafica]
    ecdf_y = (indices_grafica + 1.0) / n

    limite_inferior = float(ppf_teorica(0.0005))
    limite_superior = float(ppf_teorica(0.9995))
    if not np.isfinite(limite_inferior):
        limite_inferior = float(np.min(datos))
    if not np.isfinite(limite_superior):
        limite_superior = float(np.max(datos))
    malla_grafica = np.linspace(limite_inferior, limite_superior, 400)
    pdf_valores = np.asarray(pdf_teorica(malla_grafica), dtype=float)
    cdf_valores = np.asarray(cdf_teorica(malla_grafica), dtype=float)

    return ResultadoBondadAjuste(
        nombre_distribucion=nombre_distribucion,
        parametros_texto=parametros_texto,
        n_muestra=n,
        alpha=alpha,
        media_teorica=media_teorica,
        media_empirica=float(np.mean(datos)),
        varianza_teorica=varianza_teorica,
        varianza_empirica=float(np.var(datos, ddof=1)),
        chi2_obs=chi2_obs,
        chi2_crit=chi2_crit,
        chi2_gl=chi2_gl,
        chi2_p_valor=chi2_p_valor,
        chi2_aprueba=chi2_aprueba,
        frecuencias_obs=frecuencias_obs,
        frecuencia_esp=frecuencia_esp,
        bordes_bins=bordes_bins,
        ks_estadistico=ks_estadistico,
        ks_p_valor=ks_p_valor,
        ks_aprueba=ks_aprueba,
        cvm_estadistico=cvm_estadistico,
        cvm_p_valor=cvm_p_valor,
        cvm_aprueba=cvm_aprueba,
        aprueba_global=bool(chi2_aprueba and ks_aprueba and cvm_aprueba),
        nota_metodologica=NOTA_METODOLOGICA,
        muestra_grafica=ecdf_x,
        malla_grafica=malla_grafica,
        pdf_teorica=pdf_valores,
        cdf_teorica=cdf_valores,
        ecdf_x=ecdf_x,
        ecdf_y=ecdf_y,
    )


def validar_distribucion_inversa(
    n_muestra: int = 20_000,
    alpha: float = 0.05,
    semilla_base: int = 123456789,
    k: int = 10,
) -> List[ResultadoBondadAjuste]:
    semillas = GeneradorTransformadaInversa.derivar_semillas(semilla_base, 3)

    tasa_exponencial = TASA_MAXIMA_VS
    rng_exponencial = GeneradorTransformadaInversa(semillas[0])
    muestra_exponencial = rng_exponencial.generar_exponenciales(tasa_exponencial, n_muestra)
    distribucion_exponencial = expon(scale=1.0 / tasa_exponencial)
    resultado_exponencial = evaluar_bondad_ajuste(
        muestra_exponencial,
        nombre_distribucion="Exponencial",
        parametros_texto=(
            f"lambda={tasa_exponencial:g} s^-1 "
            f"({tasa_exponencial * 3600.0:.0f} veh/h)"
        ),
        cdf_teorica=distribucion_exponencial.cdf,
        ppf_teorica=distribucion_exponencial.ppf,
        pdf_teorica=distribucion_exponencial.pdf,
        media_teorica=1.0 / tasa_exponencial,
        varianza_teorica=1.0 / tasa_exponencial**2,
        alpha=alpha,
        k=k,
    )

    triangular_a = DESCARGA_TRIANGULAR.a
    triangular_moda = DESCARGA_TRIANGULAR.moda
    triangular_b = DESCARGA_TRIANGULAR.b
    if triangular_moda is None:
        raise ValueError("La descarga triangular necesita un valor de moda.")
    rng_triangular = GeneradorTransformadaInversa(semillas[1])
    muestra_triangular = rng_triangular.generar_triangulares(
        triangular_a, triangular_moda, triangular_b, n_muestra
    )
    distribucion_triangular = triang(
        c=(triangular_moda - triangular_a) / (triangular_b - triangular_a),
        loc=triangular_a,
        scale=triangular_b - triangular_a,
    )
    resultado_triangular = evaluar_bondad_ajuste(
        muestra_triangular,
        nombre_distribucion="Triangular",
        parametros_texto=f"a={triangular_a:g}, moda={triangular_moda:g}, b={triangular_b:g} s",
        cdf_teorica=distribucion_triangular.cdf,
        ppf_teorica=distribucion_triangular.ppf,
        pdf_teorica=distribucion_triangular.pdf,
        media_teorica=(triangular_a + triangular_moda + triangular_b) / 3.0,
        varianza_teorica=(
            triangular_a**2
            + triangular_b**2
            + triangular_moda**2
            - triangular_a * triangular_b
            - triangular_a * triangular_moda
            - triangular_b * triangular_moda
        )
        / 18.0,
        alpha=alpha,
        k=k,
    )

    uniforme_a = DESCARGA_UNIFORME.a
    uniforme_b = DESCARGA_UNIFORME.b
    rng_uniforme = GeneradorTransformadaInversa(semillas[2])
    muestra_uniforme = rng_uniforme.generar_uniformes(uniforme_a, uniforme_b, n_muestra)
    distribucion_uniforme = uniform(loc=uniforme_a, scale=uniforme_b - uniforme_a)
    resultado_uniforme = evaluar_bondad_ajuste(
        muestra_uniforme,
        nombre_distribucion="Uniforme",
        parametros_texto=f"a={uniforme_a:g}, b={uniforme_b:g} s",
        cdf_teorica=distribucion_uniforme.cdf,
        ppf_teorica=distribucion_uniforme.ppf,
        pdf_teorica=distribucion_uniforme.pdf,
        media_teorica=(uniforme_a + uniforme_b) / 2.0,
        varianza_teorica=(uniforme_b - uniforme_a) ** 2 / 12.0,
        alpha=alpha,
        k=k,
    )

    return [resultado_exponencial, resultado_triangular, resultado_uniforme]
