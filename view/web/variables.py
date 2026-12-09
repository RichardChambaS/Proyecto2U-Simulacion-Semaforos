"""Experimento reproducible de las distribuciones usadas por el simulador."""
import math

import numpy as np
from scipy.stats import chi2, expon, triang, uniform

from model.rng.transformada_inversa import GeneradorTransformadaInversa, SEMILLA_MAXIMA
from model.rng.validation import validar_distribucion_inversa
from model.scenarios.presets import DESCARGA_TRIANGULAR, DESCARGA_UNIFORME, TASA_MAXIMA_VS


def generar_variables(datos: dict) -> dict:
    def entero(clave, minimo, maximo, defecto):
        valor = datos.get(clave, defecto)
        if type(valor) is not int or not minimo <= valor <= maximo:
            raise ValueError(f"{clave}: selecciona un entero entre {minimo} y {maximo}.")
        return valor

    n = entero("n", 100, 100000, 20000)
    k = entero("k", 5, 30, 10)
    semilla = entero("semilla", 0, SEMILLA_MAXIMA, 123456789)
    alpha = datos.get("alpha", 0.05)
    if type(alpha) not in (float, int) or alpha not in (0.01, 0.05, 0.10):
        raise ValueError("Selecciona alpha = 0.01, 0.05 o 0.10.")
    if n / k < 5:
        raise ValueError("Cada clase necesita al menos 5 observaciones esperadas: aumenta n o reduce k.")

    resultados = validar_distribucion_inversa(n, alpha, semilla, k)
    semillas = GeneradorTransformadaInversa.derivar_semillas(semilla, 3)
    tri, uni = DESCARGA_TRIANGULAR, DESCARGA_UNIFORME
    distribuciones = [
        (expon(scale=1 / TASA_MAXIMA_VS), lambda rng: rng.generar_exponenciales(TASA_MAXIMA_VS, n),
         "X = −ln(1 − U) / λ", "Intervalos candidatos de llegada; después se aplica adelgazamiento. No son todos los intervalos de las llegadas aceptadas."),
        (triang(c=(tri.moda - tri.a) / (tri.b - tri.a), loc=tri.a, scale=tri.b - tri.a),
         lambda rng: rng.generar_triangulares(tri.a, tri.moda, tri.b, n),
         "X = a + √[U(b−a)(m−a)] si U < (m−a)/(b−a); X = b − √[(1−U)(b−a)(b−m)] en otro caso",
         "Intervalos de descarga triangular durante el verde; m es la moda."),
        (uniform(loc=uni.a, scale=uni.b - uni.a), lambda rng: rng.generar_uniformes(uni.a, uni.b, n),
         "X = a + (b − a)U", "Intervalos de descarga uniforme durante el verde."),
    ]
    salida = []
    for resultado, sem, (dist, generar, formula, uso) in zip(resultados, semillas, distribuciones):
        # Replay exacto del mismo flujo: U y X pertenecen a la muestra evaluada.
        uniformes = GeneradorTransformadaInversa(sem).generar_uniformes_01(n)
        muestra = generar(GeneradorTransformadaInversa(sem))
        # Histograma descriptivo: intervalos de igual ancho y todos los datos.
        inicio = float(dist.ppf(0))
        fin = float(dist.ppf(1))
        if not math.isfinite(fin):
            fin = max(float(np.max(muestra)), float(dist.ppf(0.999)))
        bordes_hist = np.linspace(inicio, fin, 31)
        conteos_hist, _ = np.histogram(muestra, bins=bordes_hist)
        densidades = conteos_hist / (n * np.diff(bordes_hist))
        x_pdf = np.linspace(inicio, fin, 301)
        histograma = {
            "bordes": bordes_hist.tolist(), "conteos": conteos_hist.tolist(),
            "densidades": densidades.tolist(),
            "curva": np.column_stack((x_pdf, dist.pdf(x_pdf))).tolist(),
        }
        # Distribucion del estadistico bajo H0; su cola derecha es el rechazo.
        fin_chi = max(float(chi2.ppf(0.9995, resultado.chi2_gl)), resultado.chi2_obs * 1.12)
        x_chi = np.unique(np.concatenate((np.linspace(0, fin_chi, 401),
                                        [resultado.chi2_obs, resultado.chi2_crit])))
        prueba_grafico = {
            "curva": np.column_stack((x_chi, chi2.pdf(x_chi, resultado.chi2_gl))).tolist(),
            "area_rechazo": float(chi2.sf(resultado.chi2_crit, resultado.chi2_gl)),
        }
        limites = dist.ppf(np.linspace(0, 1, k + 1))
        clases = []
        for i, observada in enumerate(resultado.frecuencias_obs):
            clases.append({
                "inferior": float(limites[i]),
                "superior": float(limites[i + 1]) if math.isfinite(limites[i + 1]) else None,
                "observada": int(observada), "esperada": resultado.frecuencia_esp,
                "aporte": float((observada - resultado.frecuencia_esp) ** 2 / resultado.frecuencia_esp),
            })
        salida.append({
            "nombre": resultado.nombre_distribucion, "parametros": resultado.parametros_texto,
            "semilla": sem, "formula": formula, "uso": uso,
            "ejemplos": [[i + 1, float(uniformes[i]), float(muestra[i])] for i in range(min(20, n))],
            "clases": clases, "chi2": resultado.chi2_obs, "critico": resultado.chi2_crit,
            "gl": resultado.chi2_gl, "p": resultado.chi2_p_valor, "no_rechaza": resultado.chi2_aprueba,
            "media": resultado.media_empirica, "media_teorica": resultado.media_teorica,
            "varianza": resultado.varianza_empirica, "varianza_teorica": resultado.varianza_teorica,
            "histograma": histograma, "prueba_grafico": prueba_grafico,
        })
    return {"n": n, "k": k, "alpha": alpha, "semilla": semilla, "generador": "NumPy PCG64",
            "distribuciones": salida}
