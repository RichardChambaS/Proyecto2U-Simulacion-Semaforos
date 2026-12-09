from __future__ import annotations

import math
import unicodedata
from typing import List, Sequence

import numpy as np


def _solo_ascii(texto: str) -> str:
    normalizado = unicodedata.normalize("NFKD", str(texto))
    return normalizado.encode("ascii", "ignore").decode("ascii")


def _fmt_ciclo(ciclo: float) -> str:
    valor = float(ciclo)
    return f"{valor:.0f}" if valor.is_integer() else f"{valor:.1f}"


def render_barra_progreso(
    actual: int,
    total: int,
    etiqueta: str = "",
    t_transcurrido: float = 0.0,
    ancho: int = 28,
) -> str:
    total = int(total)
    actual = int(actual)
    ancho = max(1, int(ancho))
    if total > 0:
        actual = max(0, min(actual, total))
        pct = 100.0 * actual / total
        llenos = int(round(ancho * actual / total))
    else:
        pct = 100.0
        llenos = ancho

    llenos = max(0, min(ancho, llenos))
    barra = "#" * llenos + "-" * (ancho - llenos)

    if actual > 0 and total > actual and t_transcurrido > 0.0:
        eta = t_transcurrido * (total - actual) / actual
    else:
        eta = 0.0

    linea = f"[{barra}] {pct:5.1f}% ({actual}/{total})"
    etiqueta = _solo_ascii(etiqueta).strip()
    if etiqueta:
        linea += f" | {etiqueta}"
    return linea + f" | ETA: {eta:4.1f}s"


def render_top_politicas_ascii(
    resultados: Sequence,
    top_n: int = 8,
    ancho_max: int = 34,
) -> str:
    if not resultados:
        return "Top de politicas: sin resultados."

    top_n = max(1, int(top_n))
    ancho = max(4, int(ancho_max))
    ordenados: List = sorted(resultados, key=lambda r: r.demora_media_veh_min)[:top_n]
    optima = min(resultados, key=lambda r: r.demora_media_veh_min)
    max_demora = max(r.demora_media_veh_min for r in ordenados)

    lineas = ["Top de politicas por menor demora (veh-min):"]
    for r in ordenados:
        etiqueta = (
            f"(C={r.ciclo_C:3.0f}, g1={r.verde_g1:3.0f}, g2={r.verde_g2:3.0f})"
        )
        if max_demora > 0.0 and r.demora_media_veh_min > 0.0:
            largo = int(round(ancho * r.demora_media_veh_min / max_demora))
            largo = max(1, min(ancho, largo))
        else:
            largo = 0
        barra = "#" * largo + "-" * (ancho - largo)
        marca = "*" if r is optima else " "
        lineas.append(f"{marca} {etiqueta} |{barra}| {r.demora_media_veh_min:8.1f}")
    return "\n".join(lineas)


def render_malla_heatmap_ascii(
    resultados: Sequence,
    tiempo_perdido_L: float = 10.0,
) -> str:
    if not resultados:
        return "Mapa de calor: sin resultados."

    perdido = float(tiempo_perdido_L)
    celdas = {}
    for r in resultados:
        disponible = r.ciclo_C - perdido
        proporcion = r.verde_g1 / disponible if disponible > 0.0 else 0.0
        clave = (round(float(r.ciclo_C), 6), round(proporcion, 6))
        anterior = celdas.get(clave)
        if anterior is None or r.demora_media_veh_min < anterior.demora_media_veh_min:
            celdas[clave] = r

    ciclos = sorted({clave[0] for clave in celdas})
    proporciones = sorted({clave[1] for clave in celdas})
    optima = min(resultados, key=lambda r: r.demora_media_veh_min)
    disponible_opt = optima.ciclo_C - perdido
    prop_opt = optima.verde_g1 / disponible_opt if disponible_opt > 0.0 else 0.0
    clave_opt = (round(float(optima.ciclo_C), 6), round(prop_opt, 6))

    demoras = np.array([r.demora_media_veh_min for r in celdas.values()], dtype=float)
    q25, q50, q75 = (float(x) for x in np.quantile(demoras, [0.25, 0.5, 0.75]))

    def simbolo(clave, resultado) -> str:
        if clave == clave_opt:
            return "*"
        demora = resultado.demora_media_veh_min
        if demora <= q25:
            return "."
        if demora <= q50:
            return "o"
        if demora <= q75:
            return "+"
        return "#"

    encabezado = "g1/(C-L)|" + "".join(f"{_fmt_ciclo(c):>4}" for c in ciclos)
    lineas = ["Mapa de calor ASCII: demora relativa por politica", encabezado]
    for proporcion in proporciones:
        fila = [f"{proporcion:7.2f} |"]
        for ciclo in ciclos:
            clave = (round(ciclo, 6), round(proporcion, 6))
            resultado = celdas.get(clave)
            if resultado is None:
                fila.append("    ")
            else:
                fila.append(f" {simbolo(clave, resultado):>2} ")
        lineas.append("".join(fila))
    lineas.append("Leyenda: . baja  o media  + alta  # critica  * optima")
    return "\n".join(lineas)


def render_perfil_colas_24h_ascii(
    trayectoria,
    umbral: float = 30,
    alto: int = 10,
) -> str:
    tiempos = getattr(trayectoria, "trayectoria_t_horas", None)
    colas_1 = getattr(trayectoria, "trayectoria_q1", None)
    colas_2 = getattr(trayectoria, "trayectoria_q2", None)
    if tiempos is None or colas_1 is None or colas_2 is None or len(tiempos) == 0:
        return "Perfil de colas: sin trayectoria disponible."

    horas = [0.0] * 24
    for t, q1, q2 in zip(tiempos, colas_1, colas_2):
        hora = int(float(t))
        if 0 <= hora < 24:
            valor = max(float(q1), float(q2))
            if valor > horas[hora]:
                horas[hora] = valor

    umbral = max(0.0, float(umbral))
    alto = max(1, int(alto))
    max_q = max(max(horas), umbral, 1.0)
    niveles = [
        min(alto, max(0, int(math.ceil(q / max_q * alto - 1e-9)))) if q > 0.0 else 0
        for q in horas
    ]
    fila_umbral = int(round(umbral / max_q * alto)) if umbral > 0.0 else 0
    fila_umbral = max(0, min(alto, fila_umbral))
    indice_umbral = alto - fila_umbral

    lineas = ["Perfil de colas 24 h (max(Q1,Q2) por hora)"]
    for fila in range(alto):
        etiqueta = "     "
        if fila == 0:
            etiqueta = f"{max_q:4.0f} "
        if fila == indice_umbral and 0 <= fila < alto:
            etiqueta = f"{umbral:4.0f} "
        celdas = []
        for hora in range(24):
            if fila >= alto - niveles[hora]:
                celdas.append(" ! " if horas[hora] > umbral else " # ")
            elif fila == indice_umbral:
                celdas.append("-- ")
            else:
                celdas.append("   ")
        lineas.append(etiqueta + "|" + "".join(celdas))

    lineas.append("     +" + "-" * 72)
    lineas.append("      " + "".join(f"{hora:02d} " for hora in range(24)))
    lineas.append("Leyenda: # cola normal  ! sobre umbral  -- umbral critico")
    return "\n".join(lineas)
