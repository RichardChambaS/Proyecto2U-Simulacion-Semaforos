from __future__ import annotations

import math
from typing import List

import numpy as np


SEMILLA_MAXIMA = int(np.iinfo(np.uint32).max)
_U_MIN = float(np.nextafter(0.0, 1.0))
_U_MAX = float(np.nextafter(1.0, 0.0))


class GeneradorTransformadaInversa:
    def __init__(self, semilla: int = 123456789) -> None:
        if not isinstance(semilla, (int, np.integer)) or semilla < 0 or semilla > SEMILLA_MAXIMA:
            raise ValueError(
                f"La semilla debe ser un entero en el rango [0, {SEMILLA_MAXIMA}]. "
                f"Valor recibido: {semilla}"
            )
        self.semilla = int(semilla)
        self._generador = np.random.Generator(np.random.PCG64(self.semilla))

    @staticmethod
    def derivar_semillas(semilla_base: int, n_flujos: int) -> List[int]:
        if not isinstance(n_flujos, (int, np.integer)) or n_flujos <= 0:
            raise ValueError("El número de flujos debe ser un entero positivo.")
        secuencia = np.random.SeedSequence(int(semilla_base))
        return [
            int(hijo.generate_state(1, dtype=np.uint32)[0])
            for hijo in secuencia.spawn(int(n_flujos))
        ]

    def uniforme_01(self) -> float:
        u = float(self._generador.random())
        if u <= 0.0:
            return _U_MIN
        if u >= 1.0:
            return _U_MAX
        return u

    def generar_uniformes_01(self, n: int) -> np.ndarray:
        if not isinstance(n, (int, np.integer)) or n <= 0:
            raise ValueError("El tamaño de muestra n debe ser positivo.")
        return np.clip(self._generador.random(int(n)), _U_MIN, _U_MAX)

    def exponencial(self, tasa: float) -> float:
        if tasa <= 0.0:
            raise ValueError("La tasa de la distribución exponencial debe ser > 0.")
        u = self.uniforme_01()
        return -math.log1p(-u) / tasa

    def uniforme(self, a: float, b: float) -> float:
        if b <= a:
            raise ValueError("En Uniforme(a, b) se requiere b > a.")
        return a + (b - a) * self.uniforme_01()

    def triangular(self, a: float, moda: float, b: float) -> float:
        if not (a < moda < b):
            raise ValueError("En Triangular(a, moda, b) se requiere a < moda < b.")
        u = self.uniforme_01()
        rango = b - a
        fc = (moda - a) / rango
        if u < fc:
            return a + math.sqrt(u * rango * (moda - a))
        return b - math.sqrt((1.0 - u) * rango * (b - moda))

    def generar_exponenciales(self, tasa: float, n: int) -> np.ndarray:
        if tasa <= 0.0:
            raise ValueError("La tasa de la distribución exponencial debe ser > 0.")
        return -np.log1p(-self.generar_uniformes_01(n)) / tasa

    def generar_uniformes(self, a: float, b: float, n: int) -> np.ndarray:
        if b <= a:
            raise ValueError("En Uniforme(a, b) se requiere b > a.")
        return a + (b - a) * self.generar_uniformes_01(n)

    def generar_triangulares(self, a: float, moda: float, b: float, n: int) -> np.ndarray:
        if not (a < moda < b):
            raise ValueError("En Triangular(a, moda, b) se requiere a < moda < b.")
        u = self.generar_uniformes_01(n)
        rango = b - a
        fc = (moda - a) / rango
        valores = np.empty_like(u)
        mascara = u < fc
        valores[mascara] = a + np.sqrt(u[mascara] * rango * (moda - a))
        valores[~mascara] = b - np.sqrt((1.0 - u[~mascara]) * rango * (b - moda))
        return valores
