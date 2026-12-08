"""Consulta de las series numéricas en data/processed/economia.sqlite.

Las cifras nunca pasan por el índice vectorial ni las escribe el LLM de
memoria: el modelo solo elige QUÉ consultar (concepto, ámbitos y años, de un
vocabulario cerrado que se le da) y este módulo lee los valores de la base,
con su fuente y la celda original de cada uno.

Si varias fuentes miden el mismo concepto (p. ej. la deuda pública en
Eurostat, el FMI, JST y el Banco Mundial), se devuelven todas: la respuesta
debe poder mostrar las diferencias en lugar de elegir una cifra en silencio.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from functools import lru_cache

from src.orquestador.llm import RAIZ

BASE = RAIZ / "data" / "processed" / "economia.sqlite"
MAX_PUNTOS = 60   # valores por serie que se pasan al LLM; si hay más, se muestrean a intervalos regulares


@dataclass
class Serie:
    indicador_id: str
    concepto: str
    indicador: str
    unidad: str
    ambito_id: str
    ambito: str
    institucion: str
    conjunto: str
    url: str
    fichero: str
    fecha_descarga: str
    transformacion: str | None
    valores: list[tuple[str, float, str | None, str]] = field(default_factory=list)  # (periodo, valor, nota, ubicación)
    muestreo: int = 1   # 1 = todos los valores; n = uno de cada n


@lru_cache(maxsize=1)
def conexion() -> sqlite3.Connection:
    if not BASE.exists():
        raise FileNotFoundError("Falta la base de datos: ejecutar python -m src.preparacion.normalizar")
    c = sqlite3.connect(f"file:{BASE.as_posix()}?mode=ro", uri=True, check_same_thread=False)
    c.row_factory = sqlite3.Row
    return c


@lru_cache(maxsize=1)
def catalogo() -> str:
    """Descripción compacta de conceptos, indicadores y ámbitos agregados, para el planificador."""
    filas = conexion().execute("""
        SELECT i.concepto, i.indicador_id, i.nombre, i.unidad, i.frecuencia, f.institucion,
               MIN(o.anio) AS desde, MAX(o.anio) AS hasta, COUNT(DISTINCT o.ambito_id) AS ambitos
        FROM indicadores i JOIN fuentes f USING (fuente_id) JOIN observaciones o USING (indicador_id)
        GROUP BY i.indicador_id ORDER BY i.concepto, i.indicador_id""").fetchall()
    lineas, concepto = [], None
    for f in filas:
        if f["concepto"] != concepto:
            concepto = f["concepto"]
            lineas.append(f"- {concepto}:")
        lineas.append(f"    {f['institucion']}: {f['nombre']} ({f['unidad']}; {f['frecuencia']}; "
                      f"{f['desde']}-{f['hasta']}; {f['ambitos']} ámbitos)")
    agregados = conexion().execute("""
        SELECT ambito_id, nombre_es FROM ambitos
        WHERE tipo != 'pais' AND nombre_es IS NOT NULL ORDER BY ambito_id""").fetchall()
    lineas.append("\nÁmbitos: países por su código ISO 3166-1 alfa-3 (ESP, USA, DEU, GBR, FRA, ARG...). "
                  "Agregados y Estados desaparecidos (cada fuente tiene los suyos; no son intercambiables):")
    lineas += [f"    {a['ambito_id']}: {a['nombre_es']}" for a in agregados]
    return "\n".join(lineas)


@lru_cache(maxsize=1)
def conceptos() -> set[str]:
    return {r[0] for r in conexion().execute("SELECT DISTINCT concepto FROM indicadores")}


@lru_cache(maxsize=1)
def ambitos() -> set[str]:
    return {r[0] for r in conexion().execute("SELECT ambito_id FROM ambitos")}


def consultar(concepto: str, ambitos_ids: list[str], desde: int | None = None, hasta: int | None = None,
              trimestral: bool = False) -> tuple[list[Serie], list[str]]:
    """Series de un concepto para los ámbitos y años pedidos, una por indicador y ámbito.

    Devuelve las series con datos y los avisos (concepto o ámbito desconocido,
    sin datos en el periodo) para que la respuesta pueda decir qué falta.
    """
    avisos = []
    if concepto not in conceptos():
        return [], [f"No hay ninguna serie del concepto «{concepto}» en la base de datos"]
    validos = [a for a in ambitos_ids if a in ambitos()]
    avisos += [f"Ámbito desconocido en la base de datos: {a}" for a in ambitos_ids if a not in ambitos()]
    if not validos:
        return [], avisos
    desde, hasta = desde or -10_000, hasta or 10_000
    filas = conexion().execute(f"""
        SELECT v.*, i.frecuencia FROM v_observaciones v JOIN indicadores i USING (indicador_id)
        WHERE v.concepto = ? AND v.ambito_id IN ({",".join("?" * len(validos))})
          AND v.anio BETWEEN ? AND ? AND (i.frecuencia = 'anual' OR ?)
        ORDER BY v.indicador_id, v.ambito_id, v.anio, v.trimestre""",
        [concepto, *validos, desde, hasta, trimestral]).fetchall()
    series: dict[tuple[str, str], Serie] = {}
    for f in filas:
        clave = (f["indicador_id"], f["ambito_id"])
        if clave not in series:
            series[clave] = Serie(f["indicador_id"], f["concepto"], f["indicador"], f["unidad"], f["ambito_id"],
                                  f["ambito"], f["institucion"], f["conjunto"] or "", f["url"], f["fichero"],
                                  f["fecha_descarga"], f["transformacion"])
        series[clave].valores.append((f["periodo"], f["valor"], f["nota"], f["ubicacion"]))
    for a in validos:
        if not any(s.ambito_id == a for s in series.values()):
            avisos.append(f"Sin datos de «{concepto}» para {a} entre {max(desde, 0)} y {min(hasta, 9999)}")
    for s in series.values():
        if len(s.valores) > MAX_PUNTOS:
            s.muestreo = -(-len(s.valores) // MAX_PUNTOS)  # división entera hacia arriba
            ultimo = s.valores[-1]
            s.valores = s.valores[::s.muestreo]
            if s.valores[-1] != ultimo:
                s.valores.append(ultimo)
    return list(series.values()), avisos


def formatear(valor: float) -> str:
    """Valor legible en notación española (1.234,56), redondeado a 2 decimales o 4 cifras
    significativas si es menor que 1 (la base conserva el valor original)."""
    if valor == int(valor) or abs(valor) >= 1000:
        texto = f"{valor:,.0f}"
    elif abs(valor) < 1:
        texto = f"{valor:.4g}"
    else:
        texto = f"{valor:,.2f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")
