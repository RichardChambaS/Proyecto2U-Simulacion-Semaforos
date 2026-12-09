from __future__ import annotations

from typing import Dict, Tuple

from model.domain.entities import ConfiguracionDescarga, EscenarioExperimental, TramoDemanda


TRAMOS_NO_ESTACIONARIOS: Tuple[TramoDemanda, ...] = (
    TramoDemanda(0.0, 6.0, 200.0, 140.0),
    TramoDemanda(6.0, 7.0, 480.0, 320.0),
    TramoDemanda(7.0, 9.0, 860.0, 580.0),
    TramoDemanda(9.0, 17.0, 450.0, 300.0),
    TramoDemanda(17.0, 19.0, 900.0, 600.0),
    TramoDemanda(19.0, 24.0, 280.0, 190.0),
)

TRAMOS_ESTACIONARIOS: Tuple[TramoDemanda, ...] = (
    TramoDemanda(0.0, 24.0, 720.0, 540.0),
)

DESCARGA_TRIANGULAR = ConfiguracionDescarga(tipo="triangular", a=1.5, moda=2.0, b=2.5)
DESCARGA_UNIFORME = ConfiguracionDescarga(tipo="uniforme", a=1.5, b=2.5, moda=None)
TASA_MAXIMA_VS = (
    max(max(tramo.tasa_via_1_vh, tramo.tasa_via_2_vh) for tramo in TRAMOS_NO_ESTACIONARIOS)
    / 3600.0
)


def obtener_escenarios() -> Dict[str, EscenarioExperimental]:
    return {
        "no_estacionario_triangular": EscenarioExperimental(
            clave="no_estacionario_triangular",
            nombre="Escenario 1: Demanda No Estacionaria + Descarga Triangular",
            descripcion="Horas pico 07:00-09:00 y 17:00-19:00 con H ~ Triangular(1.5, 2.0, 2.5) s.",
            tramos=TRAMOS_NO_ESTACIONARIOS,
            descarga=DESCARGA_TRIANGULAR,
            es_estacionario=False,
        ),
        "no_estacionario_uniforme": EscenarioExperimental(
            clave="no_estacionario_uniforme",
            nombre="Escenario 2: Demanda No Estacionaria + Descarga Uniforme",
            descripcion="Horas pico 07:00-09:00 y 17:00-19:00 con H ~ Uniforme(1.5, 2.5) s.",
            tramos=TRAMOS_NO_ESTACIONARIOS,
            descarga=DESCARGA_UNIFORME,
            es_estacionario=False,
        ),
        "estacionario_calibracion": EscenarioExperimental(
            clave="estacionario_calibracion",
            nombre="Escenario 3: Demanda Estacionaria Subsaturada (Calibración Webster)",
            descripcion="Flujos constantes q1=720 veh/h y q2=540 veh/h con H ~ Triangular(1.5, 2.0, 2.5) s.",
            tramos=TRAMOS_ESTACIONARIOS,
            descarga=DESCARGA_TRIANGULAR,
            es_estacionario=True,
        ),
    }
