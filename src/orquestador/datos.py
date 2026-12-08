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
    resumen: str = ""   # estadísticos calculados sobre todos los valores (ver resumir)
    valores_completos: list[tuple[str, float, str | None, str]] = field(default_factory=list)  # antes de muestrear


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
            lineas.append(f"- Concepto «{concepto}». Indicadores:")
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


def clave(texto: str) -> str:
    import unicodedata

    texto = unicodedata.normalize("NFKD", texto)
    return " ".join("".join(c for c in texto if not unicodedata.combining(c)).lower().split())


@lru_cache(maxsize=1)
def nombres_de_concepto() -> dict[str, str]:
    """Cualquier forma de nombrar una serie (concepto, nombre o id del indicador) → concepto."""
    filas = conexion().execute("SELECT concepto, nombre, indicador_id FROM indicadores").fetchall()
    return {clave(n): f["concepto"] for f in filas for n in (f["concepto"], f["nombre"], f["indicador_id"])}


def resolver_concepto(nombre: str) -> str | None:
    """El planificador a veces escribe el nombre del indicador en vez del concepto, o lo
    abrevia: se acepta cualquiera de las formas y, si no, la más parecida (o ninguna)."""
    import difflib

    nombres, buscado = nombres_de_concepto(), clave(nombre)
    if buscado in nombres:
        return nombres[buscado]
    # «Tasa de desempleo» → «Tasa de desempleo (JST)»: vale si todos los que empiezan así son del mismo concepto.
    por_prefijo = {c for n, c in nombres.items() if n.startswith(buscado)}
    if len(por_prefijo) == 1:
        return por_prefijo.pop()
    # Solo erratas o variantes mínimas: «Precio del oro» no debe convertirse en «Precio del petróleo».
    parecido = difflib.get_close_matches(buscado, list(nombres), n=1, cutoff=0.9)
    return nombres[parecido[0]] if parecido else None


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
    resuelto = resolver_concepto(concepto)
    if resuelto is None:
        return [], [f"No hay ninguna serie del concepto «{concepto}» en la base de datos"]
    concepto = resuelto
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
        s.valores_completos = list(s.valores)
        s.resumen = resumir(s)  # sobre la serie completa, antes de muestrear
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


# --- Análisis calculado ------------------------------------------------------------
# El LLM interpreta mejor de lo que calcula: medias, tasas compuestas, rachas,
# caídas y recuperaciones se calculan aquí, de forma exacta y reproducible, sobre
# la serie completa (aunque al modelo se le muestre muestreada), y se le dan como
# parte de la evidencia citable.

def es_tasa(s: Serie) -> bool:
    """Series que ya son tasas o porcentajes (crecimiento, inflación, paro, % del PIB...)."""
    return "%" in s.unidad


def pendiente(ys: list[float]) -> float:
    """Pendiente de la recta de mínimos cuadrados, en unidades por periodo."""
    n = len(ys)
    xm, ym = (n - 1) / 2, sum(ys) / n
    den = sum((x - xm) ** 2 for x in range(n))
    return sum((x - xm) * (y - ym) for x, y in enumerate(ys)) / den if den else 0.0


def racha_mas_larga(periodos: list[str], condicion: list[bool]) -> tuple[int, str, str]:
    mejor, inicio, actual = (0, "", ""), 0, 0
    for i, c in enumerate(condicion):
        actual = actual + 1 if c else 0
        if c and actual == 1:
            inicio = i
        if actual > mejor[0]:
            mejor = (actual, periodos[inicio], periodos[i])
    return mejor


def racha_final(ys: list[float]) -> tuple[int, str]:
    """Periodos consecutivos al final de la serie subiendo (o bajando) respecto al anterior."""
    if len(ys) < 2:
        return 0, ""
    sentido = ys[-1] > ys[-2]
    n = 0
    for a, b in zip(reversed(ys[:-1]), reversed(ys[1:])):
        if (b > a) != sentido or b == a:
            break
        n += 1
    return n, "al alza" if sentido else "a la baja"


def mayor_caida(periodos: list[str], ys: list[float]) -> str:
    """Mayor caída desde un máximo previo y cuándo (o si) se recuperó ese máximo."""
    pico, i_pico, peor = ys[0], 0, (0.0, 0, 0)
    for i, y in enumerate(ys):
        if y > pico:
            pico, i_pico = y, i
        elif pico > 0 and (y / pico - 1) < peor[0]:
            peor = (y / pico - 1, i_pico, i)
    caida, i_max, i_min = peor
    if caida > -0.03:
        return ""
    recuperado = next((periodos[i] for i in range(i_min, len(ys)) if ys[i] >= ys[i_max]), None)
    return (f"mayor caída desde un máximo: {formatear(100 * caida)} % (de {periodos[i_max]} a {periodos[i_min]}); "
            + (f"recupera el nivel de {periodos[i_max]} en {recuperado}" if recuperado
               else f"sin recuperar el nivel de {periodos[i_max]} al final de la serie"))


def resumir(s: Serie) -> str:
    periodos = [v[0] for v in s.valores]
    ys = [v[1] for v in s.valores]
    if len(ys) < 3:
        return ""
    if s.unidad.startswith("indicador"):  # p. ej. crisis bancaria: 1 = año de inicio
        anios = [p for p, y in zip(periodos, ys) if y == 1]
        return f"años marcados (valor 1) entre {periodos[0]} y {periodos[-1]}: {', '.join(anios) or 'ninguno'}"
    partes = [f"{len(ys)} valores, {periodos[0]}–{periodos[-1]}"]
    i_max, i_min = ys.index(max(ys)), ys.index(min(ys))
    partes.append(f"máximo {formatear(ys[i_max])} ({periodos[i_max]}); mínimo {formatear(ys[i_min])} ({periodos[i_min]})")
    media = sum(ys) / len(ys)
    if es_tasa(s):
        desviacion = (sum((y - media) ** 2 for y in ys) / len(ys)) ** 0.5
        partes.append(f"media {formatear(media)}; desviación típica {formatear(desviacion)}")
        negativos = sum(y < 0 for y in ys)
        if negativos:
            n, a, b = racha_mas_larga(periodos, [y > 0 for y in ys])
            partes.append(f"{negativos} valores negativos; racha más larga de valores positivos: {n} ({a}–{b})")
    else:
        if ys[0] > 0 and ys[-1] > 0:
            anios = len(ys) - 1
            partes.append(f"variación total {formatear(100 * (ys[-1] / ys[0] - 1))} %; "
                          f"tasa media anual compuesta {formatear(100 * ((ys[-1] / ys[0]) ** (1 / anios) - 1))} %"
                          if anios else "")
        n, a, b = racha_mas_larga(periodos[1:], [y > x for x, y in zip(ys, ys[1:])])
        if n >= 3:
            partes.append(f"racha más larga de subidas consecutivas: {n} periodos ({a}–{b})")
        caida = mayor_caida(periodos, ys)
        if caida:
            partes.append(caida)
    partes.append(f"tendencia lineal {formatear(pendiente(ys))} por periodo en todo el tramo")
    if len(ys) >= 15:
        partes.append(f"en los 10 últimos periodos {formatear(pendiente(ys[-10:]))} por periodo")
    n, sentido = racha_final(ys)
    if n >= 2:
        partes.append(f"al final de la serie lleva {n} periodos seguidos {sentido}")
    return "; ".join(p for p in partes if p)


def correlacion(a: Serie, b: Serie) -> tuple[float, int] | None:
    """Correlación de Pearson en los periodos comunes (al menos 8)."""
    va = {p: v for p, v, *_ in a.valores_completos}
    comunes = [(va[p], v) for p, v, *_ in b.valores_completos if p in va]
    if len(comunes) < 8:
        return None
    xs, ys = zip(*comunes)
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    sx = sum((x - mx) ** 2 for x in xs) ** 0.5
    sy = sum((y - my) ** 2 for y in ys) ** 0.5
    if not sx or not sy:
        return None
    return sum((x - mx) * (y - my) for x, y in comunes) / (sx * sy), len(comunes)
