"""Normaliza las fuentes descargadas en una base SQLite con un esquema común.

Lee los ficheros originales de data/raw/ (sin modificarlos), los interpreta
según config/indicadores.yaml y config/ambitos.yaml, y construye
data/processed/economia.sqlite con las tablas:

    fuentes        procedencia de cada fichero (URL, fecha de descarga, hash)
    indicadores    qué mide cada serie: concepto, unidad, precios, año base
    ambitos        países (ISO alfa-3) y agregados de cada fuente
    composicion    países que forman cada agregado, cuando se conoce
    observaciones  un valor por indicador, ámbito y periodo, con su ubicación
                   exacta en el fichero original

Principios:
  - Un dato ausente no se carga; nunca se convierte en cero.
  - No se fusionan fuentes ni agregados: cada cifra conserva su procedencia.
  - Las únicas transformaciones son las declaradas en indicadores.yaml.

Uso (desde la raíz del proyecto):
    python -m src.preparacion.normalizar
"""

from __future__ import annotations

import csv
import gettext
import json
import math
import re
import sqlite3
import sys
import zipfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pycountry
import yaml
from openpyxl.utils import get_column_letter

RAIZ = Path(__file__).resolve().parents[2]
CONFIG = RAIZ / "config"
DIR_RAW = RAIZ / "data" / "raw"
MANIFIESTO = DIR_RAW / "manifiesto.csv"
BASE_DATOS = RAIZ / "data" / "processed" / "economia.sqlite"

ESQUEMA = """
CREATE TABLE fuentes (
    fuente_id       TEXT PRIMARY KEY,
    institucion     TEXT NOT NULL,
    conjunto        TEXT,
    descripcion     TEXT,
    url             TEXT NOT NULL,
    fichero         TEXT NOT NULL,
    fecha_descarga  TEXT NOT NULL,
    sha256          TEXT NOT NULL,
    licencia        TEXT
);

CREATE TABLE indicadores (
    indicador_id    TEXT PRIMARY KEY,
    fuente_id       TEXT NOT NULL REFERENCES fuentes(fuente_id),
    concepto        TEXT NOT NULL,
    nombre          TEXT NOT NULL,
    unidad          TEXT NOT NULL,
    precios         TEXT CHECK (precios IN ('nominal', 'real')),
    anio_base       INTEGER,
    frecuencia      TEXT NOT NULL CHECK (frecuencia IN ('anual', 'trimestral')),
    definicion      TEXT,
    transformacion  TEXT,
    medida          TEXT,     -- media anual, fin de año, diciembre sobre diciembre, tasa anualizada...
    prioridad       INTEGER   -- 1 = serie de referencia del concepto; mayor = serie de contraste
);

CREATE TABLE ambitos (
    ambito_id       TEXT PRIMARY KEY,
    nombre          TEXT NOT NULL,
    nombre_es       TEXT,
    tipo            TEXT NOT NULL CHECK (tipo IN ('pais', 'pais_historico', 'agregado')),
    definido_por    TEXT,
    nota            TEXT
);

CREATE TABLE composicion (
    agregado_id     TEXT NOT NULL REFERENCES ambitos(ambito_id),
    miembro_id      TEXT NOT NULL REFERENCES ambitos(ambito_id),
    criterio        TEXT NOT NULL,
    PRIMARY KEY (agregado_id, miembro_id)
);

CREATE TABLE observaciones (
    observacion_id  INTEGER PRIMARY KEY,
    indicador_id    TEXT NOT NULL REFERENCES indicadores(indicador_id),
    ambito_id       TEXT NOT NULL REFERENCES ambitos(ambito_id),
    periodo         TEXT NOT NULL,
    anio            INTEGER NOT NULL,
    trimestre       INTEGER CHECK (trimestre BETWEEN 1 AND 4),
    valor           REAL NOT NULL,
    nota            TEXT,
    ubicacion       TEXT NOT NULL,
    UNIQUE (indicador_id, ambito_id, periodo)
);

CREATE INDEX idx_observaciones_ambito ON observaciones (ambito_id, anio);

CREATE TABLE construccion (
    clave           TEXT PRIMARY KEY,
    valor           TEXT
);

CREATE VIEW v_observaciones AS
SELECT o.observacion_id,
       i.concepto,
       i.indicador_id,
       i.nombre                          AS indicador,
       a.ambito_id,
       COALESCE(a.nombre_es, a.nombre)   AS ambito,
       a.tipo                            AS tipo_ambito,
       o.periodo, o.anio, o.trimestre,
       o.valor,
       i.unidad, i.precios, i.anio_base, i.transformacion, i.medida, i.prioridad,
       o.nota,
       f.fuente_id, f.institucion, f.conjunto, f.url, f.fecha_descarga,
       f.fichero, o.ubicacion
FROM observaciones o
JOIN indicadores i ON i.indicador_id = o.indicador_id
JOIN fuentes f     ON f.fuente_id    = i.fuente_id
JOIN ambitos a     ON a.ambito_id    = o.ambito_id;
"""

# Significado de los indicadores de estado de Eurostat (OBS_FLAG).
BANDERAS_EUROSTAT = {
    "b": "ruptura de serie",
    "c": "confidencial",
    "d": "definición diferente",
    "e": "estimado",
    "f": "previsión",
    "n": "no significativo",
    "p": "provisional",
    "r": "revisado",
    "s": "estimación de Eurostat",
    "u": "baja fiabilidad",
    "z": "no aplicable",
}

_TRADUCCION_ES = gettext.translation("iso3166-1", pycountry.LOCALES_DIR, languages=["es"], fallback=True)


# ---------------------------------------------------------------------------
# Ámbitos geográficos
# ---------------------------------------------------------------------------

class Ambitos:
    """Registro de países y agregados, con su composición."""

    def __init__(self, config: dict):
        self.nombres_es: dict[str, str] = config.get("nombres_es", {})
        self.filas: dict[str, dict] = {}
        self.composicion: dict[tuple[str, str], str] = {}

    def pais(self, iso3: str, nombre_origen: str | None = None) -> str:
        if iso3 not in self.filas:
            oficial = pycountry.countries.get(alpha_3=iso3)
            historico = None if oficial else next(
                (h for h in pycountry.historic_countries if h.alpha_3 == iso3), None)
            if oficial:
                nombre, tipo = oficial.name, "pais"
                nombre_es = self.nombres_es.get(iso3) or _TRADUCCION_ES.gettext(oficial.name)
            else:
                nombre = nombre_origen or (historico.name if historico else iso3)
                tipo = "pais_historico" if historico else "pais"
                nombre_es = self.nombres_es.get(iso3)
            self.filas[iso3] = {"ambito_id": iso3, "nombre": nombre, "nombre_es": nombre_es,
                                "tipo": tipo, "definido_por": None, "nota": None}
        return iso3

    def agregado(self, ambito_id: str, nombre: str, definido_por: str, nota: str | None = None) -> str:
        if ambito_id not in self.filas:
            self.filas[ambito_id] = {"ambito_id": ambito_id, "nombre": nombre,
                                     "nombre_es": self.nombres_es.get(ambito_id), "tipo": "agregado",
                                     "definido_por": definido_por, "nota": nota}
        return ambito_id

    def miembro(self, agregado_id: str, miembro_id: str, criterio: str) -> None:
        self.composicion.setdefault((agregado_id, miembro_id), criterio)


def clave_region(nombre: str) -> str:
    return re.sub(r"[^A-Z0-9]+", "_", nombre.upper()).strip("_")


# ---------------------------------------------------------------------------
# Lectores por fuente. Cada uno devuelve una lista de observaciones:
# (indicador_id, ambito_id, periodo, anio, trimestre, valor, nota, ubicacion)
# ---------------------------------------------------------------------------

def es_numero(valor) -> bool:
    """True si el valor es un número finito. Textos como "NA" o "." cuentan como ausentes."""
    try:
        return valor is not None and math.isfinite(float(valor))
    except (TypeError, ValueError):
        return False


def leer_banco_mundial(ruta: Path, indicadores: list[dict], ambitos: Ambitos) -> list[tuple]:
    zip_ = zipfile.ZipFile(ruta)
    datos_csv = next(n for n in zip_.namelist() if n.startswith("API_"))
    meta_csv = next(n for n in zip_.namelist() if n.startswith("Metadata_Country"))

    meta = pd.read_csv(zip_.open(meta_csv), dtype=str, keep_default_na=False)
    es_agregado = {fila["Country Code"]: fila["Region"] == "" for _, fila in meta.iterrows()}
    codigo_por_nombre = {fila["TableName"]: fila["Country Code"] for _, fila in meta.iterrows() if fila["Region"] == ""}

    def ambito(codigo: str, nombre: str) -> str:
        if es_agregado.get(codigo, False):
            nota = meta.loc[meta["Country Code"] == codigo, "SpecialNotes"].iloc[0] or None
            return ambitos.agregado(f"WB:{codigo}", nombre, "Banco Mundial", nota)
        return ambitos.pais(codigo, nombre)

    # Composición de regiones y grupos de renta según la clasificación del propio fichero.
    for _, fila in meta[meta["Region"] != ""].iterrows():
        pais = ambitos.pais(fila["Country Code"], fila["TableName"])
        for campo, criterio in (("Region", "Región geográfica del Banco Mundial"),
                                ("IncomeGroup", "Grupo de renta del Banco Mundial")):
            codigo = codigo_por_nombre.get(fila[campo])
            if codigo:
                agregado = ambitos.agregado(f"WB:{codigo}", fila[campo], "Banco Mundial")
                ambitos.miembro(agregado, pais, criterio)

    # Línea 1-4: cabecera informativa; línea 5: nombres de columna; datos desde la 6.
    datos = pd.read_csv(zip_.open(datos_csv), skiprows=4)
    anios = [c for c in datos.columns if str(c).isdigit()]
    observaciones = []
    for indicador in indicadores:
        serie = indicador["origen"]["serie"]
        codigos = set(datos["Indicator Code"])
        if codigos != {serie}:
            raise ValueError(f"{ruta.name}: se esperaba la serie {serie} y contiene {codigos}")
        for i, fila in datos.iterrows():
            amb = ambito(fila["Country Code"], fila["Country Name"])
            for anio in anios:
                valor = fila[anio]
                if es_numero(valor):
                    observaciones.append((indicador["id"], amb, anio, int(anio), None, float(valor), None,
                                          f"{datos_csv}, línea {i + 6}, columna {anio}"))
    return observaciones


def leer_eurostat(ruta: Path, indicadores: list[dict], ambitos: Ambitos, a_iso3: dict) -> list[tuple]:
    datos = pd.read_csv(ruta, dtype=str, keep_default_na=False)

    def ambito(geo: str) -> str:
        if geo in a_iso3:
            return ambitos.pais(a_iso3[geo])
        pais = pycountry.countries.get(alpha_2=geo) if len(geo) == 2 else None
        if pais and geo != "EA":
            return ambitos.pais(pais.alpha_3)
        return ambitos.agregado(f"ESTAT:{geo}", geo, "Eurostat")

    observaciones = []
    for indicador in indicadores:
        mascara = pd.Series(True, index=datos.index)
        for dimension, valor in indicador["origen"]["filtro"].items():
            mascara &= datos[dimension] == valor
        seleccion = datos[mascara]
        if seleccion.empty:
            raise ValueError(f"{ruta.name}: el filtro de {indicador['id']} no selecciona ninguna fila")
        for i, fila in seleccion.iterrows():
            if fila["OBS_VALUE"] == "":
                continue
            periodo = fila["TIME_PERIOD"]
            anio, _, trimestre = periodo.partition("-Q")
            nota = "; ".join(BANDERAS_EUROSTAT.get(b, b) for b in fila["OBS_FLAG"]) or None
            observaciones.append((indicador["id"], ambito(fila["geo"]), periodo, int(anio),
                                  int(trimestre) if trimestre else None, float(fila["OBS_VALUE"]), nota,
                                  f"{ruta.name}, línea {i + 2}"))
    return observaciones


def leer_maddison(ruta: Path, indicadores: list[dict], ambitos: Ambitos) -> list[tuple]:
    por_columna = {ind["origen"]["columna"]: ind["id"] for ind in indicadores}
    observaciones = []

    # Países: hoja "Full data" en formato largo.
    completo = pd.read_excel(ruta, sheet_name="Full data")
    columnas = list(completo.columns)
    for i, fila in completo.iterrows():
        pais = ambitos.pais(fila["countrycode"], fila["country"])
        region = f"MPD:{clave_region(fila['region'])}"
        ambitos.agregado(region, fila["region"], "Maddison Project")
        ambitos.miembro(region, pais, "Región del Maddison Project")
        for columna, indicador_id in por_columna.items():
            if es_numero(fila[columna]):
                anio = int(fila["year"])
                letra = get_column_letter(columnas.index(columna) + 1)
                observaciones.append((indicador_id, pais, str(anio), anio, None, float(fila[columna]), None,
                                      f"{ruta.name}, hoja 'Full data', celda {letra}{i + 2}"))

    # Regiones y Mundo: hoja "Regional data" en formato ancho con dos bloques.
    regional = pd.read_excel(ruta, sheet_name="Regional data", header=None)
    titulos, regiones = regional.iloc[0], regional.iloc[1]
    if not (str(titulos[1]).startswith("Regional GDPpc") and titulos[9] == "World GDP pc"
            and str(titulos[11]).startswith("Regional Population")):
        raise ValueError(f"{ruta.name}: la estructura de 'Regional data' no es la esperada")
    nota = "Agregado del Maddison Project calculado con todas las estimaciones de PIB por habitante y población disponibles."
    bloques = {"gdppc": [(c, regiones[c]) for c in range(1, 9)] + [(9, "World")],
               "pop": [(c + 10, regiones[c]) for c in range(1, 9)] + [(19, "World")]}
    for columna, celdas in bloques.items():
        indicador_id = por_columna[columna]
        for c, region in celdas:
            amb = ambitos.agregado(f"MPD:{clave_region(region)}", region, "Maddison Project", nota)
            for r in range(2, len(regional)):
                anio, valor = regional.iat[r, 0], regional.iat[r, c]
                if es_numero(anio) and es_numero(valor):
                    observaciones.append((indicador_id, amb, str(int(anio)), int(anio), None, float(valor), None,
                                          f"{ruta.name}, hoja 'Regional data', celda {get_column_letter(c + 1)}{r + 1}"))
    return observaciones


def leer_jst(ruta: Path, indicadores: list[dict], ambitos: Ambitos) -> list[tuple]:
    datos = pd.read_excel(ruta).sort_values(["iso", "year"])
    columnas = list(datos.columns)

    def celda(columna: str, i: int) -> str:
        return f"{get_column_letter(columnas.index(columna) + 1)}{i + 2}"

    observaciones = []
    for indicador in indicadores:
        origen = indicador["origen"]
        sumandos = origen["columna"] if isinstance(origen["columna"], list) else [origen["columna"]]
        divisor = origen.get("divisor")
        factor = origen.get("factor", 1)
        anterior: dict[str, tuple[int, int, float]] = {}  # iso -> (año, fila, valor) para variaciones

        for i, fila in datos.iterrows():
            pais = ambitos.pais(fila["iso"], fila["country"])
            anio = int(fila["year"])
            necesarias = sumandos + ([divisor] if divisor else [])
            if not all(es_numero(fila[c]) for c in necesarias):
                continue
            base = sum(float(fila[c]) for c in sumandos)
            celdas = [celda(c, i) for c in necesarias]

            if origen.get("operacion") == "variacion_anual":
                previo = anterior.get(pais)
                anterior[pais] = (anio, i, base)
                if not previo or previo[0] != anio - 1 or previo[2] == 0:
                    continue
                valor = 100 * (base / previo[2] - 1)
                celdas.insert(0, celda(sumandos[0], previo[1]))
            elif divisor:
                if float(fila[divisor]) == 0:
                    continue
                valor = factor * base / float(fila[divisor])
            else:
                valor = factor * base

            observaciones.append((indicador["id"], pais, str(anio), anio, None, valor, None,
                                  f"{ruta.name}, celdas {', '.join(celdas)}"))
    return observaciones


def leer_fred(ruta: Path, indicadores: list[dict], ambitos: Ambitos) -> list[tuple]:
    """CSV de FRED: observation_date + una columna por serie. Sin origen.pais, la serie es un
    precio de referencia internacional, que no pertenece a ningún territorio."""
    datos = pd.read_csv(ruta, dtype=str, keep_default_na=False)
    trimestral = any(ind["frecuencia"] == "trimestral" for ind in indicadores)
    if trimestral and not datos["observation_date"].str[5:].isin(["01-01", "04-01", "07-01", "10-01"]).all():
        raise ValueError(f"{ruta.name}: se esperaban observaciones trimestrales (AAAA-01-01, -04-01, -07-01, -10-01)")
    if not trimestral and not datos["observation_date"].str.endswith("-01-01").all():
        raise ValueError(f"{ruta.name}: se esperaban observaciones anuales (fechas AAAA-01-01)")
    mercado = ambitos.agregado("MERCADO:INTERNACIONAL", "International market (benchmark price)", "FRED",
                              "Precio de referencia internacional; no corresponde a un territorio.")
    observaciones = []
    for indicador in indicadores:
        columna = indicador["origen"]["columna"]
        ambito = ambitos.pais(indicador["origen"]["pais"]) if "pais" in indicador["origen"] else mercado
        for i, fila in datos.iterrows():
            if fila[columna] in ("", "."):  # FRED marca los valores ausentes con "."
                continue
            anio = int(fila["observation_date"][:4])
            trimestre = (int(fila["observation_date"][5:7]) - 1) // 3 + 1 if trimestral else None
            periodo = f"{anio}-Q{trimestre}" if trimestre else str(anio)
            observaciones.append((indicador["id"], ambito, periodo, anio, trimestre, float(fila[columna]), None,
                                  f"{ruta.name}, línea {i + 2}"))
    return observaciones


def leer_dbnomics(ruta: Path, indicadores: list[dict], ambitos: Ambitos) -> list[tuple]:
    """JSON de la API de DBnomics: una serie por país, con listas paralelas de periodos y valores."""
    datos = json.loads(ruta.read_text(encoding="utf-8"))["series"]
    if datos["num_found"] > len(datos["docs"]):
        raise ValueError(f"{ruta.name}: la descarga está incompleta ({len(datos['docs'])} de {datos['num_found']} series)")
    proveedor = "Fondo Monetario Internacional"
    observaciones = []
    for indicador in indicadores:
        codigo = indicador["origen"]["indicador"]
        series = [s for s in datos["docs"] if s["dimensions"].get("INDICATOR") == codigo]
        if not series:
            raise ValueError(f"{ruta.name}: no hay series con INDICATOR={codigo}")
        for serie in series:
            area = serie["dimensions"]["REF_AREA"]
            pais = pycountry.countries.get(alpha_2=area) if len(area) == 2 else None
            if pais:
                amb = ambitos.pais(pais.alpha_3)
            else:
                nombre = serie["series_name"].split(" – ")[1] if " – " in serie["series_name"] else area
                amb = ambitos.agregado(f"FMI:{area}", nombre, proveedor)
            for periodo, valor in zip(serie["period"], serie["value"]):
                if es_numero(valor):
                    observaciones.append((indicador["id"], amb, periodo, int(periodo), None, float(valor), None,
                                          f"{ruta.name}, serie {serie['series_code']}, periodo {periodo}"))
    return observaciones


# ---------------------------------------------------------------------------
# Construcción de la base de datos
# ---------------------------------------------------------------------------

def cargar_yaml(nombre: str) -> dict:
    return yaml.safe_load((CONFIG / nombre).read_text(encoding="utf-8"))


def main() -> int:
    registro = {f["id"]: f for f in cargar_yaml("fuentes.yaml")["fuentes"]}
    indicadores = cargar_yaml("indicadores.yaml")["indicadores"]
    config_ambitos = cargar_yaml("ambitos.yaml")
    with MANIFIESTO.open(encoding="utf-8", newline="") as f:
        manifiesto = {fila["id"]: fila for fila in csv.DictReader(f)}

    ids = [ind["id"] for ind in indicadores]
    duplicados = {x for x in ids if ids.count(x) > 1}
    if duplicados:
        raise ValueError(f"Indicadores duplicados en indicadores.yaml: {duplicados}")

    por_fuente: dict[str, list[dict]] = defaultdict(list)
    for indicador in indicadores:
        if indicador["fuente"] not in registro:
            raise ValueError(f"{indicador['id']}: la fuente {indicador['fuente']} no está en fuentes.yaml")
        por_fuente[indicador["fuente"]].append(indicador)

    ambitos = Ambitos(config_ambitos)
    observaciones: list[tuple] = []
    cargados, pendientes = [], []
    for fuente_id, inds in por_fuente.items():
        if fuente_id not in manifiesto:
            pendientes.append(fuente_id)
            continue
        ruta = DIR_RAW / manifiesto[fuente_id]["fichero"]
        carpeta = Path(registro[fuente_id]["carpeta"]).name  # "restringido/fred" -> "fred"
        if carpeta == "banco_mundial":
            nuevas = leer_banco_mundial(ruta, inds, ambitos)
        elif carpeta == "eurostat":
            nuevas = leer_eurostat(ruta, inds, ambitos, config_ambitos["eurostat_a_iso3"])
        elif carpeta == "maddison":
            nuevas = leer_maddison(ruta, inds, ambitos)
        elif carpeta == "jst":
            nuevas = leer_jst(ruta, inds, ambitos)
        elif carpeta == "fred":
            nuevas = leer_fred(ruta, inds, ambitos)
        elif carpeta == "fmi":
            nuevas = leer_dbnomics(ruta, inds, ambitos)
        else:
            raise ValueError(f"No hay lector para la carpeta '{carpeta}' ({fuente_id})")
        print(f"  {fuente_id:<22} {len(nuevas):>8} observaciones")
        observaciones.extend(nuevas)
        cargados.extend(inds)

    # Composición declarada de los agregados de Eurostat.
    for agregado, miembros in config_ambitos.get("composicion_eurostat", {}).items():
        if agregado in ambitos.filas:
            for iso3 in miembros:
                ambitos.miembro(agregado, ambitos.pais(iso3), "Composición oficial (glosario de Eurostat)")

    sin_uso = sorted(k for k in ambitos.nombres_es if k not in ambitos.filas)

    # Se construye en un fichero temporal y se sustituye al final: nunca queda una base a medias.
    BASE_DATOS.parent.mkdir(parents=True, exist_ok=True)
    temporal = BASE_DATOS.with_suffix(".tmp")
    temporal.unlink(missing_ok=True)
    con = sqlite3.connect(temporal)
    try:
        con.execute("PRAGMA foreign_keys = ON")
        con.executescript(ESQUEMA)
        fuentes_usadas = sorted({ind["fuente"] for ind in cargados})
        con.executemany(
            "INSERT INTO fuentes VALUES (?,?,?,?,?,?,?,?,?)",
            [(f, m["institucion"], m["conjunto"], m["descripcion"], m["url"], m["fichero"],
              m["fecha_descarga"], m["sha256"], m["licencia"]) for f in fuentes_usadas for m in [manifiesto[f]]])
        con.executemany(
            "INSERT INTO indicadores VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            [(i["id"], i["fuente"], i["concepto"], i["nombre"], i["unidad"], i.get("precios"),
              i.get("anio_base"), i["frecuencia"], i.get("definicion"), i.get("transformacion"),
              i.get("medida"), i.get("prioridad", 9)) for i in cargados])
        con.executemany(
            "INSERT INTO ambitos VALUES (:ambito_id, :nombre, :nombre_es, :tipo, :definido_por, :nota)",
            list(ambitos.filas.values()))
        con.executemany("INSERT INTO composicion VALUES (?,?,?)",
                        [(a, m, c) for (a, m), c in sorted(ambitos.composicion.items())])
        con.executemany(
            "INSERT INTO observaciones (indicador_id, ambito_id, periodo, anio, trimestre, valor, nota, ubicacion) "
            "VALUES (?,?,?,?,?,?,?,?)", observaciones)
        con.executemany("INSERT INTO construccion VALUES (?,?)", [
            ("fecha", datetime.now(timezone.utc).isoformat(timespec="seconds")),
            ("script", "src/preparacion/normalizar.py"),
            ("fuentes_pendientes", ", ".join(pendientes)),
        ])
        if con.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("Hay referencias rotas entre tablas")
        con.commit()
    finally:
        con.close()
    temporal.replace(BASE_DATOS)

    tipos = defaultdict(int)
    for fila in ambitos.filas.values():
        tipos[fila["tipo"]] += 1
    print(f"\nBase creada: {BASE_DATOS.relative_to(RAIZ)} ({BASE_DATOS.stat().st_size / 1e6:.1f} MB)")
    print(f"  {len(cargados)} indicadores, {len(observaciones)} observaciones, "
          f"{len(ambitos.filas)} ámbitos {dict(tipos)}, {len(ambitos.composicion)} relaciones de composición")
    if pendientes:
        print(f"  Fuentes sin descargar (sus indicadores no se cargan): {', '.join(pendientes)}")
    if sin_uso:
        print(f"  Aviso: nombres de ambitos.yaml sin ámbito en los datos: {', '.join(sin_uso)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
