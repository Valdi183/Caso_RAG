"""Comprueba que cada observación de la base se puede rastrear hasta su fichero original.

Para una muestra aleatoria (con semilla fija) de observaciones de cada
indicador, abre el fichero de data/raw/ en la ubicación registrada y verifica
que el valor coincide, o que se reproduce aplicando la transformación
declarada. También comprueba que los ficheros no han cambiado desde la
descarga (hash SHA-256 del manifiesto).

Requiere haber ejecutado antes: python -m src.preparacion.normalizar
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import re
import sqlite3
import zipfile
from functools import lru_cache
from pathlib import Path

import pandas as pd
import pytest
from openpyxl.utils import column_index_from_string

RAIZ = Path(__file__).resolve().parents[1]
BASE_DATOS = RAIZ / "data" / "processed" / "economia.sqlite"
DIR_RAW = RAIZ / "data" / "raw"
MUESTRA_POR_INDICADOR = 25

pytestmark = pytest.mark.skipif(not BASE_DATOS.exists(), reason="falta la base; ejecutar src.preparacion.normalizar")


@pytest.fixture(scope="module")
def con():
    conexion = sqlite3.connect(BASE_DATOS)
    conexion.row_factory = sqlite3.Row
    yield conexion
    conexion.close()


def indicadores() -> list[str]:
    if not BASE_DATOS.exists():
        return []
    with sqlite3.connect(BASE_DATOS) as c:
        return [fila[0] for fila in c.execute("SELECT indicador_id FROM indicadores ORDER BY 1")]


# --- Lectura de celdas originales -------------------------------------------

@lru_cache(maxsize=None)
def lineas_texto(fichero: str, miembro: str | None = None) -> list[str]:
    ruta = DIR_RAW / fichero
    if miembro:
        texto = zipfile.ZipFile(ruta).read(miembro).decode("utf-8-sig")
    else:
        texto = ruta.read_text(encoding="utf-8-sig")
    return texto.splitlines()


@lru_cache(maxsize=None)
def json_dbnomics(fichero: str) -> list[dict]:
    return json.loads((DIR_RAW / fichero).read_text(encoding="utf-8"))["series"]["docs"]


@lru_cache(maxsize=None)
def hoja(fichero: str, nombre: str | int = 0) -> pd.DataFrame:
    return pd.read_excel(DIR_RAW / fichero, sheet_name=nombre, header=None)


def celda_excel(fichero: str, hoja_nombre: str | int, referencia: str) -> float:
    letras, fila = re.fullmatch(r"([A-Z]+)(\d+)", referencia).groups()
    return float(hoja(fichero, hoja_nombre).iat[int(fila) - 1, column_index_from_string(letras) - 1])


def valor_original(obs: sqlite3.Row) -> list[float]:
    """Devuelve el valor o valores originales a los que apunta la ubicación."""
    ubicacion, fichero = obs["ubicacion"], obs["fichero"]

    if m := re.fullmatch(r"(API_.+\.csv), línea (\d+), columna (\d{4})", ubicacion):  # Banco Mundial
        lineas = lineas_texto(fichero, m[1])
        cabecera = next(csv.reader([lineas[4]]))
        fila = next(csv.reader([lineas[int(m[2]) - 1]]))
        return [float(fila[cabecera.index(m[3])])]

    if m := re.fullmatch(r"(.+\.csv), línea (\d+)", ubicacion):  # Eurostat (OBS_VALUE) o FRED (última columna)
        lineas = lineas_texto(fichero)
        cabecera = next(csv.reader([lineas[0]]))
        fila = next(csv.reader([lineas[int(m[2]) - 1]]))
        columna = cabecera.index("OBS_VALUE") if "OBS_VALUE" in cabecera else len(cabecera) - 1
        return [float(fila[columna])]

    if m := re.fullmatch(r".+\.json, serie (\S+), periodo (\S+)", ubicacion):  # DBnomics
        serie = next(s for s in json_dbnomics(fichero) if s["series_code"] == m[1])
        return [float(serie["value"][serie["period"].index(m[2])])]

    if m := re.fullmatch(r".+, hoja '(.+)', celda ([A-Z]+\d+)", ubicacion):  # Maddison
        return [celda_excel(fichero, m[1], m[2])]

    if m := re.fullmatch(r".+, celdas (.+)", ubicacion):  # JST (primera hoja)
        return [celda_excel(fichero, 0, ref) for ref in m[1].split(", ")]

    raise AssertionError(f"Formato de ubicación desconocido: {ubicacion}")


def reproducir(obs: sqlite3.Row, originales: list[float]) -> float:
    """Aplica la transformación declarada del indicador a los valores originales."""
    match obs["indicador_id"]:
        case "JST_INFLACION":
            anterior, actual = originales
            return 100 * (actual / anterior - 1)
        case "JST_DEUDA_PUBLICA":
            return 100 * originales[0]
        case "JST_COMERCIO":
            importaciones, exportaciones, pib = originales
            return 100 * (importaciones + exportaciones) / pib
        case _:
            assert obs["transformacion"] is None, f"{obs['indicador_id']} tiene transformación sin verificar"
            assert len(originales) == 1
            return originales[0]


# --- Tests ------------------------------------------------------------------

@pytest.mark.parametrize("indicador_id", indicadores())
def test_observaciones_rastreables(con, indicador_id):
    muestra = con.execute(
        """SELECT o.*, i.transformacion, f.fichero FROM observaciones o
           JOIN indicadores i USING (indicador_id) JOIN fuentes f USING (fuente_id)
           WHERE o.indicador_id = ? ORDER BY (o.observacion_id * 2654435761) % 4294967296 LIMIT ?""",
        (indicador_id, MUESTRA_POR_INDICADOR)).fetchall()
    assert muestra, f"{indicador_id} no tiene observaciones"
    for obs in muestra:
        esperado = reproducir(obs, valor_original(obs))
        assert math.isclose(obs["valor"], esperado, rel_tol=1e-9, abs_tol=1e-12), \
            f"observación {obs['observacion_id']}: base={obs['valor']} original={esperado} ({obs['ubicacion']})"


def test_ficheros_sin_modificar_desde_la_descarga(con):
    for fuente in con.execute("SELECT fuente_id, fichero, sha256 FROM fuentes"):
        contenido = (DIR_RAW / fuente["fichero"]).read_bytes()
        assert hashlib.sha256(contenido).hexdigest() == fuente["sha256"], f"{fuente['fichero']} ha cambiado"


def test_valores_finitos(con):
    no_finitos = con.execute(
        "SELECT count(*) FROM observaciones WHERE valor IS NULL OR valor != valor OR abs(valor) > 1e300").fetchone()[0]
    assert no_finitos == 0


def test_ambitos_de_cada_agregado_existen(con):
    huerfanos = con.execute(
        "SELECT count(*) FROM composicion c LEFT JOIN ambitos a ON a.ambito_id = c.miembro_id WHERE a.ambito_id IS NULL"
    ).fetchone()[0]
    assert huerfanos == 0
