"""Verificación de la respuesta antes de mostrarla.

1. Reglas (código, sin coste):
   - cifras: cada número de una frase debe estar en los bloques que cita esa frase, con margen
     de redondeo, o salir de una operación sencilla entre dos de sus números (diferencia,
     cociente, variación en %);
   - tendencias: «subió», «cayó», «se aceleró»... con un año o un tramo deben coincidir con
     el sentido de la serie citada («se aceleró desde 1938» cuando el PIB cayó en 1938);
   - devaluaciones: «se devaluó un 42,9 %» cuando el tipo pasa de 42 a 60 por dólar es lo que
     sube el dólar; la moneda pierde un 30 %;
   - PIB trimestral de EE. UU. sin decir que es una tasa anualizada;
   - formato español de los números («8.4%» → «8,4 %»), que se corrige directamente.
2. Pasada con el LLM (si VERIFICAR_LLM=si en .env): revisa lo que las reglas no pueden ver
   (la cita respalda el argumento, actores bien atribuidos, conclusión coherente con las
   cifras, causas que coinciden en el tiempo) y devuelve los problemas en JSON.
3. Si hay problemas y la pasada está activa, una llamada de corrección los arregla con los
   mismos bloques citados. Si está desactivada, los problemas quedan en los avisos.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field

from src.orquestador import prompts
from src.orquestador.llm import LLM

CITA = re.compile(r"\[([DT]\d+)\]")
# Número en notación española en la respuesta: 1.234,5 / 24,5 / 1934 / −3,2
NUMERO_ES = re.compile(r"(?<![\w.,])([−-]?)(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?(?![\d])")
# Cualquier número en la evidencia (español o inglés): se prueban las dos lecturas.
NUMERO_LIBRE = re.compile(r"\d[\d.,]*\d|\d")
UNIDAD_TRAS = re.compile(r"^\s?(%|puntos|veces|por ciento|millones|mil|billones|dólares|euros|pesetas)")


def activa() -> bool:
    return os.environ.get("VERIFICAR_LLM", "si").strip().lower() not in ("no", "0", "false", "off")


@dataclass
class Verificacion:
    texto: str                      # la respuesta, con el formato de los números corregido
    problemas: list[str] = field(default_factory=list)
    tokens_entrada: int = 0
    tokens_salida: int = 0
    corregida: bool = False


# --- Utilidades ----------------------------------------------------------------------

def frases(texto: str) -> list[str]:
    """Frases de la respuesta, conservando las citas que van tras el punto («… 1977. [D1]»)."""
    # No se corta tras abreviaturas («EE. UU.», «p. ej.», «aprox.»).
    partes = re.split(r"(?<=[.!?])(?<!EE\.)(?<!\bp\.)(?<!ej\.)(?<!prox\.)\s+(?=[A-ZÁÉÍÓÚÑ¿«(])",
                      texto.replace("\n", " "))
    return [p.strip() for p in partes if p.strip()]


MIL_MILLONES = re.compile(r"\s?(?:bn\b|billion|mil millones|millardos)", re.IGNORECASE)


def lecturas(token: str) -> set[float]:
    """Valores posibles de un número escrito en español o en inglés («8.4», «1.234», «1,234.5»)."""
    valores = set()
    limpio = token.strip(".,")
    for decimal, miles in ((",", "."), (".", ",")):
        t = limpio.replace(miles, "")
        if t.count(decimal) <= 1:
            try:
                valores.add(float(t.replace(decimal, ".")))
            except ValueError:
                pass
    return valores


def numeros_de(texto: str) -> set[float]:
    resultado = set()
    texto = CITA.sub(" ", texto)
    for m in NUMERO_LIBRE.finditer(texto):
        valores = lecturas(m.group(0))
        # «€110bn» o «110 mil millones» en la fuente se escribe «110.000 millones» en la respuesta
        if MIL_MILLONES.match(texto, m.end()):
            valores |= {v * 1000 for v in valores}
        resultado |= valores
    return resultado


@dataclass
class Cifra:
    valor: float
    decimales: int
    texto: str
    unidad: str


def cifras_de_la_respuesta(frase: str) -> list[Cifra]:
    """Números de una frase que hay que comprobar: se omiten los años sueltos y los enteros
    pequeños sin unidad («3 años», «los 2 países»)."""
    sin_citas = CITA.sub(" ", frase)
    resultado = []
    for m in NUMERO_ES.finditer(sin_citas):
        signo, entero, decimales = m.groups()
        valor = float(entero.replace(".", "") + ("." + decimales if decimales else ""))
        valor = -valor if signo else valor
        unidad = (UNIDAD_TRAS.match(sin_citas[m.end():]) or [""])[0].strip()
        if not decimales and not unidad:
            if 1700 <= valor <= 2100 or abs(valor) < 13:
                continue
        resultado.append(Cifra(valor, len(decimales or ""), m.group(0), unidad))
    return resultado


def tolerancia(c: Cifra) -> float:
    # Redondeo al número de decimales mostrado, y un 0,5 % para cifras grandes redondeadas.
    return max(0.5 * 10 ** -c.decimales + 1e-9, abs(c.valor) * 0.005)


def respaldada(c: Cifra, numeros: set[float], extra: set[float]) -> bool:
    v, tol = abs(c.valor), tolerancia(c)
    candidatos = {abs(n) for n in numeros | extra}
    if any(abs(v - n) <= tol for n in candidatos):
        return True
    # Operaciones sencillas entre dos números de los bloques citados (limitadas para no
    # dar por buena cualquier cifra cuando los bloques tienen muchos números).
    lista = sorted(candidatos)[:250]
    for a in lista:
        for b in lista:
            if a == b or not b:
                continue
            for r in (a - b, a / b, 100 * (a / b - 1), 100 * (1 - a / b)):
                if abs(v - abs(r)) <= tol:
                    return True
    return False


# --- Reglas --------------------------------------------------------------------------

SUBE = re.compile(r"\b(sub(e|ió|ieron|ir)|aument\w+|crec(e|ió|ieron|er)|se aceler\w+|se dispar\w+|repunt\w+|"
                  r"se recuper\w+|alcanz\w+ un máximo)\b", re.IGNORECASE)
BAJA = re.compile(r"\b(ca(e|yó|yeron|er)|baj(a|ó|aron|ar)|disminu\w+|se reduj\w+|descend\w+|se contraj\w+|"
                  r"se desaceler\w+|retroced\w+|se hund\w+)\b", re.IGNORECASE)
TRAMO = re.compile(r"(?:entre|de) (\d{4}) (?:y|a) (\d{4})|(\d{4})[-–](\d{4})|desde (\d{4})|en (\d{4})")


def sentido(serie: list[list], concepto: str, unidad: str, a: int, b: int | None) -> int | None:
    """+1 si la serie sube (o la economía crece) en el año a o en el tramo a-b, −1 si baja."""
    valores = {int(str(p)[:4]): v for p, v in serie if "Q" not in str(p)}
    crecimiento = concepto.startswith("Crecimiento") or "variación" in unidad
    if b is None:  # un año: frente al anterior (o, si es una tasa de crecimiento, su signo)
        if crecimiento and a in valores:
            return 1 if valores[a] > 0 else -1 if valores[a] < 0 else 0
        if a in valores and a - 1 in valores:
            return 1 if valores[a] > valores[a - 1] else -1 if valores[a] < valores[a - 1] else 0
        return None
    if crecimiento:
        tramo = [valores[x] for x in range(a + 1, b + 1) if x in valores]
        return (1 if sum(tramo) > 0 else -1) if tramo else None
    if a in valores and b in valores:
        return 1 if valores[b] > valores[a] else -1 if valores[b] < valores[a] else 0
    return None


def tendencias(frase: str, bloques: list) -> list[str]:
    series = [e for e in bloques if e.fuente.get("valores")]
    if not series:
        return []
    problemas = []
    for verbo in list(SUBE.finditer(frase)) + list(BAJA.finditer(frase)):
        esperado = 1 if SUBE.fullmatch(verbo.group(0)) else -1
        acelera = re.search(r"aceler", verbo.group(0), re.IGNORECASE)
        m = TRAMO.search(frase, verbo.end(), verbo.end() + 60)
        if not m or acelera:
            continue
        g = m.groups()
        a, b = (int(g[0]), int(g[1])) if g[0] else (int(g[2]), int(g[3])) if g[2] else \
            (int(g[4]), None) if g[4] else (int(g[5]), None)
        sentidos = [sentido(e.fuente["valores"], e.fuente.get("concepto", ""), e.fuente.get("unidad", ""), a, b)
                    for e in series]
        evaluables = [s for s in sentidos if s is not None]
        if evaluables and all(s == -esperado for s in evaluables):
            tramo = f"{a}-{b}" if b else str(a)
            problemas.append(f"«{verbo.group(0)}» en {tramo} contradice la serie citada, que va en sentido "
                             f"contrario en ese periodo: «{frase[:140]}»")
    # «se aceleró desde 1938» cuando el nivel cae en 1938
    for m in re.finditer(r"se aceler\w+ (?:desde|a partir de|en) (\d{4})", frase, re.IGNORECASE):
        a = int(m.group(1))
        sentidos = [sentido(e.fuente["valores"], e.fuente.get("concepto", ""), e.fuente.get("unidad", ""), a, None)
                    for e in series]
        evaluables = [s for s in sentidos if s is not None]
        if evaluables and all(s == -1 for s in evaluables):
            problemas.append(f"Dice que se aceleró en {a}, pero la serie citada cae ese año: «{frase[:140]}»")
    return problemas


def devaluacion(frase: str, numeros: set[float]) -> list[str]:
    """«La peseta se devaluó un 42,9 %» con un tipo que pasa de 42 a 60 por dólar."""
    if not re.search(r"devalu|deprecia|pérdida de valor|perdió .{0,20}valor", frase, re.IGNORECASE):
        return []
    problemas = []
    candidatos = sorted(n for n in numeros if n > 0)[:200]
    for c in cifras_de_la_respuesta(frase):
        if c.unidad != "%":
            continue
        subida = any(abs(c.valor - 100 * (b / a - 1)) <= tolerancia(c) for a in candidatos for b in candidatos if b > a)
        perdida = any(abs(c.valor - 100 * (1 - a / b)) <= tolerancia(c) for a in candidatos for b in candidatos if b > a)
        if subida and not perdida:
            problemas.append(f"El {c.texto} % es lo que se encarece el dólar, no lo que pierde la moneda nacional "
                             f"(si el tipo pasa de A a B unidades por dólar, la moneda pierde (1 − A/B) × 100): «{frase[:140]}»")
    return problemas


def trimestral_eeuu(frase: str, bloques: list) -> list[str]:
    if not re.search(r"trimestr", frase, re.IGNORECASE) or re.search(r"anualizad", frase, re.IGNORECASE):
        return []
    eeuu = re.search(r"EE\. ?UU\.|Estados Unidos|estadounidense", frase) or \
        any(e.fuente.get("indicador_id") == "FRED_PIB_TRIM_USA" for e in bloques)
    if eeuu and any(c.unidad == "%" for c in cifras_de_la_respuesta(frase)):
        return [f"Da una tasa trimestral del PIB de EE. UU. sin decir que es anualizada (la variación del "
                f"trimestre es aproximadamente la cuarta parte): «{frase[:140]}»"]
    return []


def formato_espanol(texto: str) -> str:
    """Números en formato español fuera de las citas: «8.4%» → «8,4 %», «700,000 millones» →
    «700.000 millones», «85 000 millones» → «85.000 millones», «5%» → «5 %»."""
    def arreglar(t: str) -> str:
        t = re.sub(r"(?<![\d.,])(\d+)\.(\d{1,2})(?=\s?%)", r"\1,\2", t)
        t = re.sub(r"(?<![\d.,])(\d{1,3}),(\d{3})(?=\s(?:millones|mil\b|billones))", r"\1.\2", t)
        t = re.sub(r"(?<![\d.,])(\d{1,3}) (\d{3})(?=\s(?:millones|mil\b|billones))", r"\1.\2", t)
        t = re.sub(r"(\d)%", r"\1 %", t)
        return t
    partes = re.split(r"(\[[DT]\d+\])", texto)
    return "".join(p if CITA.fullmatch(p) else arreglar(p) for p in partes)


def reglas(texto: str, pregunta: str, pruebas: list) -> list[str]:
    por_id = {e.id: e for e in pruebas}
    todas = numeros_de("\n".join(e.texto for e in pruebas))
    de_la_pregunta = numeros_de(pregunta)
    problemas = []
    citadas_antes: list[str] = []
    for frase in frases(texto):
        ids = [c for c in CITA.findall(frase) if c in por_id] or citadas_antes
        if CITA.findall(frase):
            citadas_antes = ids
        bloques = [por_id[c] for c in ids]
        numeros = numeros_de("\n".join(e.texto for e in bloques))
        for c in cifras_de_la_respuesta(frase):
            if respaldada(c, numeros, de_la_pregunta):
                continue
            if any(abs(abs(c.valor) - abs(n)) <= tolerancia(c) for n in todas):
                problemas.append(f"La cifra {c.texto} no está en el bloque que cita la frase ({', '.join(ids) or 'ninguno'}), "
                                 f"sino en otro bloque de la evidencia: «{frase[:140]}»")
            else:
                problemas.append(f"La cifra {c.texto}{' ' + c.unidad if c.unidad else ''} no aparece en la evidencia "
                                 f"citada ni sale de un cálculo sencillo con ella: «{frase[:140]}»")
        problemas += tendencias(frase, bloques)
        problemas += devaluacion(frase, numeros)
        problemas += trimestral_eeuu(frase, bloques)
    return problemas


# --- Pasada con el LLM y corrección ---------------------------------------------------

def bloques_para_revisar(texto: str, pruebas: list) -> str:
    """Los bloques citados, completos, y de las demás series solo la cabecera y el resumen (para
    detectar que un texto de Wikipedia contradice una serie)."""
    citadas = set(CITA.findall(texto))
    partes = []
    for e in pruebas:
        if e.id in citadas:
            partes.append(e.texto)
        elif e.tipo == "datos" and e.fuente.get("valores"):
            lineas = e.texto.split("\n")
            partes.append("\n".join([lineas[0]] + [l for l in lineas if l.startswith("Resumen calculado")]))
    return "\n\n".join(partes)


def verificar(pregunta: str, texto: str, pruebas: list, llm: LLM | None, usar_llm: bool | None = None) -> Verificacion:
    texto = formato_espanol(texto)
    v = Verificacion(texto, reglas(texto, pregunta, pruebas))
    usar_llm = activa() if usar_llm is None else usar_llm
    if not usar_llm or llm is None:
        return v
    evidencia = bloques_para_revisar(texto, pruebas)
    entrada = (f"Pregunta: {pregunta}\n\nRespuesta:\n{texto}\n\n"
               + ("Problemas que ya han detectado las reglas automáticas (confírmalos o descártalos):\n"
                  + "\n".join(f"- {p}" for p in v.problemas) + "\n\n" if v.problemas else "")
               + f"Evidencia (bloques citados y resumen de las demás series):\n\n{evidencia}\n\n"
               "Devuelve el json.")
    r = llm.completar(prompts.VERIFICAR, entrada, json=True, max_tokens=1200)
    v.tokens_entrada += r.tokens_entrada
    v.tokens_salida += r.tokens_salida
    try:
        revision = json.loads(r.texto)
    except ValueError:
        revision = {}
    encontrados = revision.get("problemas") if isinstance(revision, dict) else None
    if isinstance(encontrados, list):
        # Lo que dice el LLM sustituye a las reglas: las ha visto y puede descartar falsos positivos.
        v.problemas = [f"{p.get('problema', '')} «{str(p.get('frase', ''))[:140]}»" if isinstance(p, dict) else str(p)
                       for p in encontrados if p]
    if not v.problemas:
        return v
    c = llm.completar(prompts.CORREGIR, f"Pregunta: {pregunta}\n\nRespuesta:\n{texto}\n\nProblemas:\n"
                      + "\n".join(f"- {p}" for p in v.problemas) + f"\n\nEvidencia:\n\n{evidencia}",
                      max_tokens=1500)
    v.tokens_entrada += c.tokens_entrada
    v.tokens_salida += c.tokens_salida
    nuevo = c.texto.strip()
    validos = {e.id for e in pruebas}
    citas = set(CITA.findall(nuevo))
    if citas and citas <= validos and nuevo.rstrip(".") != prompts.ABSTENCION:
        v.texto, v.corregida = formato_espanol(nuevo), True
    return v
