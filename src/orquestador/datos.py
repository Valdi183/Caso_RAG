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

import math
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
    medida: str | None = None      # media anual, fin de año, tasa anualizada... (indicadores.yaml)
    prioridad: int = 9             # 1 = serie de referencia del concepto; mayor = contraste
    frecuencia: str = "anual"
    papel: str = ""                # «referencia» o «contraste (...)» cuando hay varias fuentes del concepto
    valores: list[tuple[str, float, str | None, str]] = field(default_factory=list)  # (periodo, valor, nota, ubicación)
    muestreo: int = 1   # 1 = todos los valores; n = uno de cada n
    resumen: str = ""   # estadísticos calculados sobre todos los valores (ver resumir)
    valores_completos: list[tuple[str, float, str | None, str]] = field(default_factory=list)  # antes de muestrear
    posteriores: list[tuple[str, float]] = field(default_factory=list)  # tras el periodo pedido (solo para ver si se recupera)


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
        SELECT v.*, i.frecuencia AS frecuencia FROM v_observaciones v JOIN indicadores i USING (indicador_id)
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
                                  f["fecha_descarga"], f["transformacion"], f["medida"], f["prioridad"] or 9,
                                  f["frecuencia"])
        series[clave].valores.append((f["periodo"], f["valor"], f["nota"], f["ubicacion"]))
    for a in validos:
        if not any(s.ambito_id == a for s in series.values()):
            avisos.append(f"Sin datos de «{concepto}» para {a} entre {max(desde, 0)} y {min(hasta, 9999)}")
    for s in series.values():
        s.valores_completos = list(s.valores)
        if hasta < 10_000 and not es_tasa(s):
            # Si la caída no se recupera dentro del periodo pedido, el resumen dice cuándo se
            # recuperó después (el planificador corta a veces la serie al final del episodio).
            s.posteriores = [(r["periodo"], r["valor"]) for r in conexion().execute(
                "SELECT periodo, valor FROM v_observaciones WHERE indicador_id = ? AND ambito_id = ? "
                "AND anio > ? ORDER BY anio, trimestre", [s.indicador_id, s.ambito_id, hasta])]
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
    significativas si es menor que 0,1, y en miles de millones o billones si es muy grande
    (la base conserva el valor original)."""
    if abs(valor) >= 1e12:
        return formatear(round(valor / 1e12, 2)) + " billones"
    if abs(valor) >= 1e9:
        return formatear(round(valor / 1e9, 2)) + " miles de millones"
    if valor == int(valor) or abs(valor) >= 1000:
        texto = f"{valor:,.0f}"
    elif 0.1 <= abs(valor) < 1:
        texto = f"{valor:.2f}"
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


def mayor_caida(periodos: list[str], ys: list[float], posteriores: list[tuple[str, float]] = ()) -> str:
    """Mayor caída desde un máximo previo y cuándo (o si) se recuperó ese máximo; si no se
    recupera en el periodo, se busca en los valores posteriores."""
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
    if not recuperado and posteriores:
        despues = next((p for p, y in posteriores if y >= ys[i_max]), None)
        recuperado = f"{despues} (después del periodo consultado)" if despues else None
        if not recuperado:
            return (f"mayor caída desde un máximo: {formatear(100 * caida)} % (de {periodos[i_max]} a "
                    f"{periodos[i_min]}); sin recuperar el nivel de {periodos[i_max]} en el último dato "
                    f"disponible ({posteriores[-1][0]})")
    return (f"mayor caída desde un máximo: {formatear(100 * caida)} % (de {periodos[i_max]} a {periodos[i_min]}); "
            + (f"recupera el nivel de {periodos[i_max]} en {recuperado}" if recuperado
               else f"sin recuperar el nivel de {periodos[i_max]} al final de la serie"))


def fases(periodos: list[str], ys: list[float], umbral: float = 0.03, cuantas: int = 8) -> str:
    """Subidas y caídas sucesivas de una serie de nivel (giros de más del umbral, algoritmo
    zigzag): muestra recaídas dentro de una recuperación (EE. UU. 1937-38) y el ritmo de cada
    tramo (+35 % en 1933-37), que el máximo y el mínimo de toda la serie no dejan ver."""
    if len(ys) < 4 or min(ys) <= 0:
        return ""
    pivotes, sentido, cand, i_alto, i_bajo = [], 0, 0, 0, 0
    for i in range(1, len(ys)):
        if sentido == 0:
            i_alto = i if ys[i] > ys[i_alto] else i_alto
            i_bajo = i if ys[i] < ys[i_bajo] else i_bajo
            if ys[i] / ys[i_bajo] - 1 >= umbral and i_bajo < i:
                pivotes, sentido, cand = [i_bajo], 1, i
            elif ys[i] / ys[i_alto] - 1 <= -umbral and i_alto < i:
                pivotes, sentido, cand = [i_alto], -1, i
        elif (ys[i] - ys[cand]) * sentido >= 0:
            cand = i
        elif abs(ys[i] / ys[cand] - 1) >= umbral:
            pivotes.append(cand)
            sentido, cand = -sentido, i
    if sentido == 0:
        return ""
    pivotes.append(cand)
    tramos = [(a, b, ys[b] / ys[a] - 1) for a, b in zip(pivotes, pivotes[1:])]
    if len(tramos) < 2:
        return ""
    if len(tramos) > cuantas:
        tramos = sorted(sorted(tramos, key=lambda t: -abs(t[2]))[:cuantas])
        cabecera = f"fases principales (las {cuantas} de mayor cambio)"
    else:
        cabecera = "fases"
    return (f"{cabecera}: " + "; ".join(
        f"{'sube' if c > 0 else 'cae'} {periodos[a]}–{periodos[b]} {100 * c:+.1f} %".replace(".", ",")
        for a, b, c in tramos))


def anio(periodo: str) -> int:
    return int(periodo[:4])


def media(ys: list[float]) -> float:
    return sum(ys) / len(ys)


def desviacion(ys: list[float]) -> float:
    m = media(ys)
    return (sum((y - m) ** 2 for y in ys) / len(ys)) ** 0.5


def por_decadas(periodos: list[str], ys: list[float], tasa: bool) -> str:
    """Media de cada década (series en %) o tasa media anual compuesta (niveles): una sola
    pendiente para un siglo esconde los cambios de ritmo (China crece ~10 % hasta 2010 y ~5 % después)."""
    grupos: dict[int, list[tuple[str, float]]] = {}
    for p, y in zip(periodos, ys):
        grupos.setdefault(anio(p) // 10 * 10, []).append((p, y))
    if len(grupos) < 2:
        return ""
    partes = []
    for vals in grupos.values():
        a, b = anio(vals[0][0]), anio(vals[-1][0])
        if b - a < 2:  # tramos de 1-2 años en los extremos: no son una década
            continue
        rango = f"{a}-{b}" if a != b else str(a)
        if tasa:
            partes.append(f"{rango}: {formatear(media([y for _, y in vals]))}")
        elif len(vals) >= 2 and vals[0][1] > 0 and vals[-1][1] > 0 and b > a:
            partes.append(f"{rango}: {formatear(100 * ((vals[-1][1] / vals[0][1]) ** (1 / (b - a)) - 1))} % anual")
    if not partes:
        return ""
    return ("media por décadas: " if tasa else "tasa media anual compuesta por décadas: ") + "; ".join(partes)


def cambio_de_nivel(periodos: list[str], ys: list[float], desviacion: float) -> str:
    """El corte que mejor separa la serie en dos tramos de media distinta (como mínimo 5 valores
    por tramo). Solo se informa si la diferencia es apreciable (al menos media desviación típica)."""
    n = len(ys)
    if n < 12 or not desviacion:
        return ""
    mejor = (0.0, 0)
    for k in range(5, n - 4):
        dif = abs(media(ys[:k]) - media(ys[k:]))
        puntuacion = dif * (k * (n - k) / n) ** 0.5
        if puntuacion > mejor[0]:
            mejor = (puntuacion, k)
    k = mejor[1]
    antes, despues = media(ys[:k]), media(ys[k:])
    if not k or abs(antes - despues) < 0.5 * desviacion:
        return ""
    return (f"cambio de nivel más marcado: media {formatear(antes)} en {periodos[0]}–{periodos[k - 1]} "
            f"y {formatear(despues)} en {periodos[k]}–{periodos[-1]}")


def picos_y_valles(periodos: list[str], ys: list[float], ventana: int = 3, cuantos: int = 4) -> str:
    """Máximos y mínimos locales (los más extremos de cada tipo), en orden cronológico: los años
    representativos de cada episodio (p. ej. el paro máximo de 1985 y de 1994, no un año cualquiera)."""
    if len(ys) < 10:
        return ""
    def locales(mayor: bool) -> list[int]:
        idx = [i for i in range(len(ys))
               if all((ys[i] >= ys[j]) if mayor else (ys[i] <= ys[j])
                      for j in range(max(0, i - ventana), min(len(ys), i + ventana + 1)))]
        idx = sorted(idx, key=lambda i: ys[i], reverse=mayor)[:cuantos]
        return sorted(idx)
    fmt = lambda idx: ", ".join(f"{formatear(ys[i])} ({periodos[i]})" for i in idx)
    picos, valles = locales(True), locales(False)
    return f"picos: {fmt(picos)}; valles: {fmt(valles)}" if picos and valles else ""


# Territorio de las series de países divididos o con fronteras cambiantes, comprobado con la
# población de cada fuente (JST: 61-63 millones hasta 1990 y 80 en 1991; Maddison: 77,8 en 1970).
TERRITORIO = {
    ("JST_", "DEU"): "Alemania en JST: hasta 1945, con las fronteras de cada época; de 1946 a 1990, solo la "
                     "República Federal (Alemania Occidental, sin la RDA); desde 1991, la Alemania unificada",
    ("MPD_", "DEU"): "Alemania en Maddison: con las fronteras actuales (incluye el territorio de la RDA) en todo el periodo",
    ("WB_", "DEU"): "Alemania en el Banco Mundial: territorio de la Alemania unificada en todo el periodo (antes de "
                    "1991 es una reconstrucción retrospectiva que suma la RFA y la RDA)",
    ("ES_", "DEU"): "Alemania en Eurostat: territorio de la Alemania unificada (antes de 1991, reconstrucción retrospectiva)",
    ("MPD_", "SUN"): "Unión Soviética en Maddison: territorio de la antigua URSS (sus 15 repúblicas) en todo el periodo, "
                     "también después de 1991",
    ("MPD_", "YUG"): "Yugoslavia en Maddison: territorio de la antigua Yugoslavia en todo el periodo, también tras su disolución",
    ("MPD_", "CSK"): "Checoslovaquia en Maddison: territorio de la antigua Checoslovaquia (República Checa y Eslovaquia) en "
                     "todo el periodo",
    ("MPD_", "RUS"): "Rusia en Maddison: con las fronteras de la Federación de Rusia; no equivale a la URSS (SUN)",
}


def territorio(s: Serie) -> str:
    return next((f"AVISO de territorio: {nota}" for (prefijo, ambito), nota in TERRITORIO.items()
                 if s.indicador_id.startswith(prefijo) and s.ambito_id == ambito), "")


def rupturas(s: Serie) -> str:
    marcados = {}
    for p, _, nota, _ in s.valores:
        if nota in ("ruptura de serie", "definición diferente"):
            marcados.setdefault(nota, []).append(p)
    return "; ".join(f"AVISO: {nota} en {', '.join(ps)} (la fuente advierte de que los valores no son del todo "
                     "comparables con los anteriores)" for nota, ps in marcados.items())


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
    m = media(ys)
    if es_tasa(s):
        desviacion = (sum((y - m) ** 2 for y in ys) / len(ys)) ** 0.5
        partes.append(f"media {formatear(m)}; desviación típica {formatear(desviacion)}")
        partes.append(por_decadas(periodos, ys, True))
        partes.append(cambio_de_nivel(periodos, ys, desviacion))
        partes.append(picos_y_valles(periodos, ys))
        negativos = sum(y < 0 for y in ys)
        if negativos:
            n, a, b = racha_mas_larga(periodos, [y > 0 for y in ys])
            partes.append(f"{negativos} valores negativos; racha más larga de valores positivos: {n} ({a}–{b})")
    else:
        if ys[0] > 0 and ys[-1] > 0:
            anios = len(ys) - 1
            partes.append(f"variación total {formatear(100 * (ys[-1] / ys[0] - 1))} %"
                          + (f" (se multiplica por {ys[-1] / ys[0]:.1f})".replace(".", ",") if ys[-1] / ys[0] >= 2 else "")
                          + "; "
                          f"tasa media anual compuesta {formatear(100 * ((ys[-1] / ys[0]) ** (1 / anios) - 1))} %"
                          if anios else "")
        partes.append(por_decadas(periodos, ys, False))
        n, a, b = racha_mas_larga(periodos[1:], [y > x for x, y in zip(ys, ys[1:])])
        if n >= 3:
            partes.append(f"racha más larga de subidas consecutivas: {n} periodos ({a}–{b})")
        partes.append(fases(periodos, ys))
        caida = mayor_caida(periodos, ys, s.posteriores)
        if caida:
            partes.append(caida)
    if len(ys) >= 15:
        partes.append(f"tendencia en los 10 últimos periodos: {formatear(pendiente(ys[-10:]))} por periodo")
    n, sentido = racha_final(ys)
    if n >= 2:
        partes.append(f"al final de la serie lleva {n} periodos seguidos {sentido}")
    partes.append(rupturas(s))
    partes.append(territorio(s))
    return "; ".join(p for p in partes if p)


def variaciones(s: Serie) -> dict[str, float]:
    """Cambio respecto al periodo anterior: en puntos si la serie es una tasa, en % si es un nivel."""
    vals = s.valores_completos
    resultado = {}
    for (p0, y0, *_), (p1, y1, *_) in zip(vals, vals[1:]):
        if es_tasa(s):
            resultado[p1] = y1 - y0
        elif y0 > 0:
            resultado[p1] = y1 / y0 - 1
    return resultado


def pearson(pares: list[tuple[float, float]]) -> float | None:
    xs, ys = zip(*pares)
    mx, my = media(list(xs)), media(list(ys))
    sx = sum((x - mx) ** 2 for x in xs) ** 0.5
    sy = sum((y - my) ** 2 for y in ys) ** 0.5
    if not sx or not sy:
        return None
    return sum((x - mx) * (y - my) for x, y in pares) / (sx * sy)


def correlacion(a: Serie, b: Serie) -> tuple[float, float | None, int] | None:
    """Correlación de Pearson en los periodos comunes (al menos 8): de los niveles y de las
    variaciones anuales. Dos series con tendencia salen correlacionadas en niveles aunque no
    tengan relación; la de las variaciones dice si se mueven juntas año a año."""
    va = {p: v for p, v, *_ in a.valores_completos}
    comunes = [(va[p], v) for p, v, *_ in b.valores_completos if p in va]
    if len(comunes) < 8:
        return None
    r_niveles = pearson(comunes)
    if r_niveles is None:
        return None
    da, db = variaciones(a), variaciones(b)
    cambios = [(da[p], db[p]) for p in da if p in db]
    r_cambios = pearson(cambios) if len(cambios) >= 8 else None
    return r_niveles, r_cambios, len(comunes)


def coeficiente(r: float) -> str:
    return f"{r:.2f}".replace(".", ",").replace("-", "−")


def comparar(s: Serie, ref: Serie) -> str:
    """Cruces y diferencias entre dos ámbitos de un mismo indicador: «España supera a Alemania
    en 2012» o el diferencial de tipos (prima de riesgo) con su máximo."""
    vr = {p: v for p, v, *_ in ref.valores_completos}
    comunes = [(p, v, vr[p]) for p, v, *_ in s.valores_completos if p in vr]
    if len(comunes) < 3:
        return ""
    partes, signo = [], None
    cruces = []
    for p, a, b in comunes:
        actual = a > b if a != b else signo
        if signo is not None and actual != signo:
            cruces.append(f"{'supera a' if actual else 'queda por debajo de'} {ref.ambito} en {p}")
        signo = actual
    p0, a0, b0 = comunes[0]
    pn, an, bn = comunes[-1]
    if cruces:
        partes.append(f"{s.ambito} {'por encima' if a0 > b0 else 'por debajo'} de {ref.ambito} en {p0}; "
                      + "; ".join(cruces[-4:]))
    else:
        partes.append(f"{s.ambito} siempre {'por encima' if a0 > b0 else 'por debajo'} de {ref.ambito} en {p0}–{pn}")
    if es_tasa(s):
        # Recuento año a año, con las excepciones: el modelo elegía qué años mostrar y omitía
        # justo el que contradice la tendencia (2009: España cae menos que Alemania).
        encima = [p for p, a, b in comunes if a > b]
        if 0 < len(encima) < len(comunes):
            debajo = [p for p, a, b in comunes if a <= b]
            menos, texto = (encima, "solo en") if len(encima) <= len(debajo) else (debajo, "todos salvo")
            if len(menos) <= 12:
                partes.append(f"{s.ambito} por encima de {ref.ambito} en {len(encima)} de {len(comunes)} años "
                              f"({texto} {', '.join(menos)})")
        difs = [(p, a - b) for p, a, b in comunes]
        p_max, d_max = max(difs, key=lambda x: x[1])
        p_min, d_min = min(difs, key=lambda x: x[1])
        partes.append(f"diferencia {s.ambito} − {ref.ambito} (puntos): máxima {formatear(d_max)} ({p_max}), "
                      f"mínima {formatear(d_min)} ({p_min}), {formatear(an - bn)} en {pn}")
        if len(comunes) >= 8:
            # El modelo confunde a veces el sentido de la desviación típica («2,7 frente a 1,9:
            # más regular»): se le da la comparación ya hecha.
            sa, sb = desviacion([a for _, a, _ in comunes]), desviacion([b for _, _, b in comunes])
            partes.append(f"en {p0}–{pn}: media {s.ambito} {formatear(media([a for _, a, _ in comunes]))} y "
                          f"{ref.ambito} {formatear(media([b for _, _, b in comunes]))}; desviación típica "
                          f"{s.ambito} {formatear(sa)} y {ref.ambito} {formatear(sb)}: más regular (menos "
                          f"volátil) {s.ambito if sa < sb else ref.ambito}")
    elif all(a > 0 and b > 0 for _, a, b in comunes):
        partes.append(proporcion([(p, 100 * a / b) for p, a, b in comunes], s.ambito, ref.ambito))
    return "; ".join(partes)


def porcentaje(r: float) -> str:
    return f"{r:.0f} %"


def veces(r: float) -> str:
    """Una proporción en % como «N veces» (la mayor de las dos partes sobre la menor)."""
    return f"{max(r, 1e4 / r) / 100:.1f}".replace(".", ",") + " veces"


def proporcion(ratios: list[tuple[str, float]], nombre: str, ref: str) -> str:
    """Trayectoria de la proporción entre dos países (en % del de referencia), no solo sus extremos:
    máxima cercanía y máxima distancia con su año, la proporción por décadas y la tendencia de los
    últimos 10 años. Sin ella, el modelo comparaba el primer y el último año de un siglo y no veía
    que Argentina casi alcanza a Australia hacia 1930 ni que la brecha con China toca techo hacia 1978."""
    import math

    def distancia(x: tuple[str, float]) -> float:  # distancia relativa, simétrica: 50 % y 200 % igual de lejos
        return abs(math.log(x[1] / 100))

    (p0, r0), (pn, rn) = ratios[0], ratios[-1]
    cerca, lejos = min(ratios, key=distancia), max(ratios, key=distancia)
    texto = (f"{nombre} en % de {ref}: {porcentaje(r0)} en {p0} y {porcentaje(rn)} en {pn} "
             f"(uno es {veces(rn)} el otro en {pn}); máxima cercanía {porcentaje(cerca[1])} ({cerca[0]}); "
             f"máxima distancia {porcentaje(lejos[1])} ({lejos[0]}, {veces(lejos[1])})")
    # Un valor por década (o por tramos más largos si la serie abarca siglos), el primero disponible.
    anios = anio(pn) - anio(p0)
    paso = max(10, -(-anios // 120) * 10)
    por_tramo: dict[int, tuple[str, float]] = {}
    for p, r in ratios:
        por_tramo.setdefault(anio(p) // paso * paso, (p, r))
    if len(por_tramo) >= 3:
        texto += "; trayectoria: " + ", ".join(f"{p}: {porcentaje(r)}" for p, r in por_tramo.values())
    hace_10 = next(((p, r) for p, r in ratios if anio(p) >= anio(pn) - 10), None)
    if hace_10 and hace_10[0] != pn:
        sentido = "se reduce" if distancia((pn, rn)) < distancia(hace_10) else "se amplía"
        texto += (f"; últimos años: de {porcentaje(hace_10[1])} ({hace_10[0]}) a {porcentaje(rn)} ({pn}), "
                  f"la distancia relativa {sentido}")
    return texto


# --- Ventana común ------------------------------------------------------------------
# Para comparar países o medir el efecto de un episodio, todas las series se miden en el
# mismo periodo, el que se pregunta. Sin esto, el modelo comparaba la mayor caída de cada
# país, que tiene fechas distintas en cada uno (gripe de 1918: Alemania 1913-19, Francia
# 1916-18, EE. UU. 1918-21), y no son comparables.

def un_decimal(x: float, signo: bool = False) -> str:
    texto = f"{x:+,.1f}" if signo else f"{x:,.1f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".").replace("-", "−")


def en_ventana(s: Serie, desde: int, hasta: int) -> list[tuple[str, float]]:
    return [(p, y) for p, y, *_ in s.valores_completos if desde <= anio(p) <= hasta]


def es_tipo_de_cambio(s: Serie) -> bool:
    return "por dólar" in s.unidad


def depreciacion(y0: float, y1: float) -> str:
    """Un tipo en unidades de moneda nacional por dólar que pasa de y0 a y1, en las dos direcciones
    y con su nombre: de 42 a 60 pesetas por dólar, la peseta pierde un 30 % de su valor y el dólar se
    encarece un 42,9 %. El modelo daba el 42,9 % como «devaluación de la peseta»."""
    if y1 > y0:
        return (f"la moneda nacional se deprecia un {un_decimal(100 * (1 - y0 / y1))} % frente al dólar "
                f"(pierde ese porcentaje de su valor; el dólar se encarece un {un_decimal(100 * (y1 / y0 - 1))} %)")
    if y1 < y0:
        return (f"la moneda nacional se aprecia un {un_decimal(100 * (y0 / y1 - 1))} % frente al dólar "
                f"(el dólar se abarata un {un_decimal(100 * (1 - y1 / y0))} %)")
    return "sin cambio frente al dólar"


def resumen_ventana(s: Serie, desde: int, hasta: int) -> str:
    """Inicio, final, variación, máximo y mínimo de la serie dentro de la ventana."""
    vals = en_ventana(s, desde, hasta)
    if len(vals) < 2:
        return ""
    periodos, ys = [p for p, _ in vals], [y for _, y in vals]
    (p0, y0), (pn, yn) = vals[0], vals[-1]
    i_max, i_min = ys.index(max(ys)), ys.index(min(ys))
    partes = []
    if es_tasa(s):
        partes.append(f"{formatear(y0)} en {p0} y {formatear(yn)} en {pn} ({un_decimal(yn - y0, True)} puntos)")
        partes.append(f"media del periodo {un_decimal(media(ys))}")
    elif y0 > 0 and yn > 0:
        cambio = yn / y0
        texto = f"de {formatear(y0)} en {p0} a {formatear(yn)} en {pn}: {un_decimal(100 * (cambio - 1), True)} %"
        if cambio >= 2:
            texto += f" (se multiplica por {un_decimal(cambio)})"
        elif cambio <= 0.5:
            texto += f" (se divide por {un_decimal(1 / cambio)})"
        partes.append(texto)
        if len(ys) >= 3 and (caida := mayor_caida(periodos, ys)):
            partes.append(caida.split(";")[0] + " dentro del periodo")
    partes.append(f"máximo {formatear(ys[i_max])} ({periodos[i_max]}), mínimo {formatear(ys[i_min])} ({periodos[i_min]})")
    if es_tipo_de_cambio(s) and y0 > 0 and yn > 0:
        partes.append(f"de {p0} a {pn}, {depreciacion(y0, yn)}")
        saltos = [(a, b, ya, yb) for (a, ya), (b, yb) in zip(vals, vals[1:]) if ya > 0 and yb > 0]
        if saltos:
            a, b, ya, yb = max(saltos, key=lambda x: abs(math.log(x[3] / x[2])))
            if abs(yb / ya - 1) >= 0.05:
                partes.append(f"mayor cambio anual {a}–{b} (de {formatear(ya)} a {formatear(yb)}): {depreciacion(ya, yb)}")
    return "; ".join(partes)


def factor(s: Serie, a: str, b: str) -> float | None:
    """Cuánto se multiplica la magnitud entre los periodos a y b: con los niveles (b / a) o, si
    la serie es de crecimiento anual en %, acumulando las tasas de los años posteriores a a."""
    valores = {p: y for p, y, *_ in s.valores_completos}
    if es_tasa(s):
        anios = [p for p in valores if anio(a) < anio(p) <= anio(b)]
        if len(anios) != anio(b) - anio(a):
            return None
        return math.prod(1 + valores[p] / 100 for p in anios)
    if a in valores and b in valores and valores[a] > 0 and valores[b] > 0:
        return valores[b] / valores[a]
    return None


def por_habitante(pib: Serie, poblacion: Serie, desde: int, hasta: int) -> str:
    """Crecimiento implícito por habitante: un PIB que crece un 1,7 % anual con una población que
    crece un 2 % es una renta por habitante que cae (América Latina en los 80)."""
    anios_pob = {anio(p) for p, *_ in poblacion.valores_completos}
    anios_pib = {anio(p) for p, *_ in pib.valores_completos}
    comunes = sorted(a for a in anios_pob & anios_pib if desde <= a <= hasta)
    if len(comunes) < 2:
        return ""
    a, b = str(comunes[0]), str(comunes[-1])
    f_pib, f_pob = factor(pib, a, b), factor(poblacion, a, b)
    if not f_pib or not f_pob:
        return ""
    n = int(b) - int(a)
    anual = lambda f: 100 * (f ** (1 / n) - 1)
    f_pc = f_pib / f_pob
    sentido = "crece" if f_pc > 1 else "cae"
    return (f"{pib.ambito} {a}–{b}: PIB {un_decimal(anual(f_pib), True)} % anual y población "
            f"{un_decimal(anual(f_pob), True)} % anual → el PIB por habitante {sentido} "
            f"{un_decimal(anual(f_pc), True)} % anual ({un_decimal(100 * (f_pc - 1), True)} % acumulado)")
