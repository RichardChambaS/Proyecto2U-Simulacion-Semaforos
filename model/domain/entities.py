from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


HORIZONTE_DIARIO_S: float = 86400.0
UMBRAL_COLA_CRITICA: int = 30


@dataclass(frozen=True)
class TramoDemanda:
    hora_inicio: float
    hora_fin: float
    tasa_via_1_vh: float
    tasa_via_2_vh: float


@dataclass(frozen=True)
class ConfiguracionDescarga:
    tipo: str
    a: float
    b: float
    moda: float | None = None

    @property
    def media_h(self) -> float:
        if self.tipo == "uniforme":
            return 0.5 * (self.a + self.b)
        if self.tipo == "triangular":
            assert self.moda is not None
            return (self.a + self.moda + self.b) / 3.0
        raise ValueError(f"Tipo de descarga no soportado: {self.tipo}")

    @property
    def varianza_h(self) -> float:
        if self.tipo == "uniforme":
            return ((self.b - self.a) ** 2) / 12.0
        if self.tipo == "triangular":
            assert self.moda is not None
            a, m, b = self.a, self.moda, self.b
            return (a * a + b * b + m * m - a * b - a * m - b * m) / 18.0
        raise ValueError(f"Tipo de descarga no soportado: {self.tipo}")

    @property
    def flujo_saturacion_vh(self) -> float:
        return 3600.0 / self.media_h

    @property
    def flujo_saturacion_vs(self) -> float:
        return 1.0 / self.media_h


@dataclass(frozen=True)
class EscenarioExperimental:
    clave: str
    nombre: str
    descripcion: str
    tramos: Tuple[TramoDemanda, ...]
    descarga: ConfiguracionDescarga
    tiempo_perdido_L: float = 10.0
    g1_min: float = 15.0
    g2_min: float = 15.0
    horizonte_T: float = HORIZONTE_DIARIO_S
    umbral_cola_critica: int = UMBRAL_COLA_CRITICA
    es_estacionario: bool = False

    def tasas_en_tiempo(self, t_segundos: float) -> Tuple[float, float]:
        hora = (t_segundos / 3600.0) % 24.0
        for tramo in self.tramos:
            if tramo.hora_inicio <= hora < tramo.hora_fin:
                return tramo.tasa_via_1_vh / 3600.0, tramo.tasa_via_2_vh / 3600.0
        ultimo = self.tramos[-1]
        return ultimo.tasa_via_1_vh / 3600.0, ultimo.tasa_via_2_vh / 3600.0

    def lambda_max_vs(self) -> Tuple[float, float]:
        max_1 = max(tramo.tasa_via_1_vh for tramo in self.tramos) / 3600.0
        max_2 = max(tramo.tasa_via_2_vh for tramo in self.tramos) / 3600.0
        return max_1, max_2

    def tasas_promedio_diarias_vh(self) -> Tuple[float, float]:
        total_h = sum(tr.hora_fin - tr.hora_inicio for tr in self.tramos)
        prom_1 = sum(tr.tasa_via_1_vh * (tr.hora_fin - tr.hora_inicio) for tr in self.tramos) / total_h
        prom_2 = sum(tr.tasa_via_2_vh * (tr.hora_fin - tr.hora_inicio) for tr in self.tramos) / total_h
        return prom_1, prom_2

    def tasas_hora_pico_vh(self) -> Tuple[float, float]:
        pico = max(self.tramos, key=lambda tr: tr.tasa_via_1_vh + tr.tasa_via_2_vh)
        return pico.tasa_via_1_vh, pico.tasa_via_2_vh

    def llegadas_esperadas_diarias(self) -> Tuple[float, float]:
        esp_1 = sum(tr.tasa_via_1_vh * (tr.hora_fin - tr.hora_inicio) for tr in self.tramos)
        esp_2 = sum(tr.tasa_via_2_vh * (tr.hora_fin - tr.hora_inicio) for tr in self.tramos)
        return esp_1, esp_2
