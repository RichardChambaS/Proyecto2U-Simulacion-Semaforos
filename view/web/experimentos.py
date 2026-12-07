from __future__ import annotations

import csv
import math
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

from model.domain.entities import EscenarioExperimental
from model.domain.results import ResultadoLlegadasNHPP
from model.rng.transformada_inversa import SEMILLA_MAXIMA, GeneradorTransformadaInversa
from model.scenarios.presets import obtener_escenarios
from model.simulation.des_engine import simular_dia_des
from model.simulation.montecarlo import evaluar_politica_montecarlo
from model.simulation.nhpp import generar_llegadas_nhpp
from model.simulation.webster import calcular_webster_optimo


ESCENARIOS = obtener_escenarios()
REPLICAS = (5, 10, 20, 50, 100)
SEMILLA_DESCARGA = 987654321


def configuracion(semilla: int) -> dict:
    return {
        "escenarios": [
            {
                "clave": escenario.clave,
                "estacionario": escenario.es_estacionario,
                "descarga": escenario.descarga.tipo,
                "saturacion": escenario.descarga.flujo_saturacion_vh,
                "perdido": escenario.tiempo_perdido_L,
                "minimos": [escenario.g1_min, escenario.g2_min],
                "tramos": [
                    [tramo.hora_inicio, tramo.hora_fin, tramo.tasa_via_1_vh, tramo.tasa_via_2_vh]
                    for tramo in escenario.tramos
                ],
            }
            for escenario in ESCENARIOS.values()
        ],
        "semilla": semilla,
        "semilla_max": SEMILLA_MAXIMA,
        "politicas": [[90, 40], [90, 48]],
    }


def numero(valor: object, minimo: float, maximo: float, nombre: str) -> float:
    if (
        type(valor) not in (float, int)
        or not minimo <= valor <= maximo
        or not math.isfinite(valor)
    ):
        raise ValueError(f"{nombre} debe estar entre {minimo:g} y {maximo:g}.")
    return float(valor)


def parametros(datos: dict) -> tuple[EscenarioExperimental, int, tuple]:
    clave = datos.get("escenario")
    if not isinstance(clave, str) or clave not in ESCENARIOS:
        raise ValueError("Selecciona un escenario disponible.")
    base = ESCENARIOS[clave]
    perdido = numero(datos.get("perdido"), 0, 120, "El tiempo perdido")
    semilla = datos.get("semilla")
    if type(semilla) is not int or not 0 <= semilla <= SEMILLA_MAXIMA:
        raise ValueError("Ingresa una semilla entera válida.")

    tasas = datos.get("tasas")
    if not isinstance(tasas, list) or len(tasas) != len(base.tramos):
        raise ValueError("Ingresa la demanda de las dos vías en cada tramo horario.")
    tramos = []
    for tramo, tasas_vias in zip(base.tramos, tasas):
        if not isinstance(tasas_vias, list) or len(tasas_vias) != 2:
            raise ValueError("Cada tramo necesita dos tasas de llegada.")
        tasa_1 = numero(tasas_vias[0], 0, 3600, "La tasa de la vía 1")
        tasa_2 = numero(tasas_vias[1], 0, 3600, "La tasa de la vía 2")
        tramos.append(replace(tramo, tasa_via_1_vh=tasa_1, tasa_via_2_vh=tasa_2))
    escenario = replace(base, tiempo_perdido_L=perdido, tramos=tuple(tramos))

    entradas = datos.get("politicas")
    if not isinstance(entradas, list) or len(entradas) != 2:
        raise ValueError("Ingresa las políticas A y B.")
    politicas = []
    for nombre, entrada in zip(("A", "B"), entradas):
        if not isinstance(entrada, list) or len(entrada) != 2:
            raise ValueError(f"La política {nombre} necesita un ciclo y un verde para la vía 1.")
        ciclo = numero(entrada[0], base.g1_min + base.g2_min, 300, f"El ciclo de {nombre}")
        verde_1 = numero(entrada[1], base.g1_min, 300, f"El verde de la vía 1 en {nombre}")
        if ciclo - perdido - verde_1 < base.g2_min - 1e-9:
            raise ValueError(f"Política {nombre}. El verde de la vía 2 debe ser de al menos {base.g2_min:g} s.")
        politicas.append((ciclo, verde_1))
    return escenario, semilla, tuple(politicas)


def llegadas_replicas(escenario: EscenarioExperimental, semilla: int, replicas: int) -> list[ResultadoLlegadasNHPP]:
    base = semilla + (5000 if escenario.es_estacionario else 0)
    semillas = GeneradorTransformadaInversa.derivar_semillas(base, replicas)
    return [
        generar_llegadas_nhpp(escenario, GeneradorTransformadaInversa(semilla_replica))
        for semilla_replica in semillas
    ]


def simular(datos: dict) -> dict:
    escenario, semilla, politicas = parametros(datos)
    llegadas = llegadas_replicas(escenario, semilla, 1)[0]
    semilla_descarga = GeneradorTransformadaInversa.derivar_semillas(SEMILLA_DESCARGA, 1)[0]
    resultados = []
    for ciclo, verde_1 in politicas:
        resultado = simular_dia_des(
            llegadas.tiempos_via_1,
            llegadas.tiempos_via_2,
            ciclo,
            verde_1,
            escenario,
            GeneradorTransformadaInversa(semilla_descarga),
            registrar_eventos=True,
        )
        assert resultado.eventos is not None
        resultados.append({
            "eventos": resultado.eventos,
            "colas_max": [resultado.cola_max_1, resultado.cola_max_2],
            "llegadas": [resultado.llegadas_1, resultado.llegadas_2],
            "demora": resultado.demora_total_veh_min,
        })
    return {"horizonte": escenario.horizonte_T, "politicas": resultados}


@lru_cache(maxsize=8)
def estimar(
    escenario: EscenarioExperimental, semilla: int, politicas: tuple, replicas: int
) -> dict:
    llegadas = llegadas_replicas(escenario, semilla, replicas)
    resultados = []
    for ciclo, verde_1 in politicas:
        resultado = evaluar_politica_montecarlo(escenario, ciclo, verde_1, llegadas)
        resultados.append({
            "demora": resultado.demora_media_veh_min,
            "ic95": [resultado.ic95_inf, resultado.ic95_sup],
            "esperas": [resultado.espera_promedio_via_1_s, resultado.espera_promedio_via_2_s],
            "atendidos": resultado.atendidos_promedio,
            "llegadas": resultado.llegadas_promedio,
        })
    return {"replicas": replicas, "politicas": resultados}


def comparar(datos: dict) -> dict:
    escenario, semilla, politicas = parametros(datos)
    replicas = datos.get("replicas")
    if type(replicas) is not int or replicas not in REPLICAS:
        raise ValueError("Selecciona un número de réplicas de la lista.")
    return estimar(escenario, semilla, politicas, replicas)


def referencia_webster(directorio_salidas: str = "salidas") -> dict:
    escenario = ESCENARIOS["estacionario_calibracion"]
    q1, q2 = escenario.tasas_promedio_diarias_vh()
    s = escenario.descarga.flujo_saturacion_vh
    resultado = calcular_webster_optimo(q1, q2, s, s, L=escenario.tiempo_perdido_L)
    ruta_csv = (
        Path(directorio_salidas) / "resultados" / "validacion_webster_estacionario.csv"
    )
    puntos = []
    if ruta_csv.is_file():
        with ruta_csv.open(encoding="utf-8-sig", newline="") as archivo:
            puntos = [
                [float(fila[columna]) for columna in ("ciclo_C_s", "demora_webster_s", "demora_des_s")]
                for fila in csv.DictReader(archivo)
            ]
    return {
        "q": [q1, q2], "s": s, "perdido": resultado.L, "y": resultado.Y_total,
        "ciclo": resultado.C_optimo, "verdes": [resultado.g1_optimo, resultado.g2_optimo],
        "demora": resultado.d_ponderada_s, "puntos": sorted(puntos),
    }
