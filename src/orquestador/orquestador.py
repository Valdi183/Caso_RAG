"""Orquestador del RAG: de la pregunta a una respuesta citada o a la abstención.

Pasos:
1. Planificar (LLM): clasifica la pregunta (cifras, documentos, ambas o fuera
   de ámbito), la descompone en búsquedas en español y elige las series
   numéricas del catálogo. Así se traduce también una pregunta en otro idioma:
   el corpus está solo en español.
2. Recuperar (local, sin red):
   - documentos: una búsqueda por subpregunta en Chroma, combinadas por
     rangos recíprocos (RRF), y ampliación de los mejores fragmentos con el
     anterior y el siguiente de su documento (campo «orden»), para no dar al
     modelo frases sin su contexto;
   - cifras: consulta a la SQLite de cada serie pedida, con todas las fuentes
     que miden el concepto.
3. Responder (LLM): redacta en español solo con la evidencia numerada, citando
   cada afirmación, o se abstiene con la frase fija del caso.
4. Verificar (local): las citas deben corresponder a bloques entregados; una
   respuesta sin ninguna cita válida se convierte en abstención. La lista de
   fuentes la genera el código a partir de las citas, no el LLM.

Uso:
    python -m src.orquestador "¿Qué medidas incluyeron los Pactos de la Moncloa?"
    python -m src.orquestador "¿Cómo evolucionó la deuda pública de Grecia entre 2007 y 2015?" --detalle
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from typing import Callable

from src.orquestador import datos, prompts
from src.orquestador.llm import LLM, Respuesta, crear_llm

K_SUBPREGUNTA = 6        # fragmentos recuperados por subpregunta
MAX_FRAGMENTOS = 10      # fragmentos tras combinar las subpreguntas
AMPLIAR = 3              # de los mejores, cuántos se amplían con sus vecinos
MAX_SERIES = 16          # series numéricas como máximo en la evidencia (con varias fuentes por concepto)
TIPOS = ("datos", "texto", "mixta", "fuera_de_ambito", "ambigua")
CITA = re.compile(r"\[([DT]\d+)\]")
# Letras de alfabetos no latinos (devanagari, cirílico, árabe, CJK...): no deben aparecer en una respuesta en español.
OTRA_ESCRITURA = re.compile(r"[Ͱ-ϿЀ-ӿ֐-ۿऀ-෿฀-๿぀-ヿ一-鿿가-힯]")
REGENERADA = "La respuesta contenía texto en otro alfabeto y se ha regenerado"
CONDENSADA = "La respuesta era demasiado larga y se ha condensado"
CORREGIDA = "La respuesta regenerada seguía con palabras en otro alfabeto: se han corregido"
# Palabra que contiene algún carácter de otro alfabeto («विवादios»), para eliminarla si todo falla
PALABRA_OTRA_ESCRITURA = re.compile(r"\S*[Ͱ-ϿЀ-ӿ֐-ۿऀ-෿฀-๿぀-ヿ一-鿿가-힯]\S*")
# Aperturas que niegan tener evidencia para lo preguntado: si después se añade «lo más cercano…»,
# es una abstención con contexto cercano (regla 5), no una respuesta parcial (que empieza por lo que sí responde).
INICIO_ABSTENCION = re.compile(r"(No (hay|dispongo de|tengo|se dispone de) (evidencia|información|datos|constancia)|No consta|La evidencia (disponible )?no (menciona|recoge|incluye|contiene|permite|dice|trata|aporta))\b", re.IGNORECASE)


@dataclass
class Evidencia:
    id: str              # D1, T3...
    tipo: str            # "datos" | "texto"
    texto: str           # lo que lee el LLM
    fuente: dict         # procedencia para citar (título, institución, URL, ubicación...)


@dataclass
class Resultado:
    pregunta: str
    respuesta: str
    abstencion: bool
    plan: dict
    evidencias: list[Evidencia]
    citadas: list[str]
    avisos: list[str] = field(default_factory=list)
    tiempos: dict[str, float] = field(default_factory=dict)
    tokens: dict[str, int] = field(default_factory=dict)
    modelo: str = ""
    enviado: dict = field(default_factory=dict)   # instrucciones y entrada de cada llamada al LLM, tal cual

    def fuentes_citadas(self) -> list[Evidencia]:
        por_id = {e.id: e for e in self.evidencias}
        return [por_id[c] for c in self.citadas]


# --- 1. Planificar -------------------------------------------------------------

def peticion_plan(pregunta: str) -> tuple[str, str]:
    """Instrucciones y entrada de la llamada de planificación."""
    return prompts.PLANIFICAR.format(catalogo=datos.catalogo()), f"Pregunta: {pregunta}\n\nDevuelve el plan en json."


def planificar(pregunta: str, llm: LLM) -> tuple[dict, list[str], Respuesta]:
    instrucciones, entrada = peticion_plan(pregunta)
    r = llm.completar(instrucciones, entrada, json=True, max_tokens=1500)
    try:
        plan = json.loads(r.texto)
    except ValueError:
        plan = {}
    return *normalizar_plan(plan if isinstance(plan, dict) else {}, pregunta), r


def normalizar_plan(plan: dict, pregunta: str) -> tuple[dict, list[str]]:
    """Valida el plan del LLM; lo que no encaja se corrige o se descarta con un aviso."""
    avisos = []
    tipo = plan.get("tipo") if plan.get("tipo") in TIPOS else None
    if tipo is None:
        avisos.append("Plan no válido: se busca la pregunta tal cual en los documentos")
        tipo = "texto"
    subpreguntas = [s.strip() for s in plan.get("subpreguntas") or [] if isinstance(s, str) and s.strip()][:6]
    series = []
    for s in plan.get("series") or []:
        if not isinstance(s, dict) or not s.get("concepto"):
            continue
        ambitos = [str(a).strip().upper() if ":" not in str(a) else str(a).strip() for a in s.get("ambitos") or []]
        series.append({"concepto": str(s["concepto"]), "ambitos": ambitos,
                       "desde": entero(s.get("desde")), "hasta": entero(s.get("hasta"))})
    if tipo == "datos" and not series:  # sin series que consultar, se buscan documentos
        tipo = "texto"
    # Los documentos se consultan siempre, también en las preguntas de cifras: sin ellos la
    # respuesta describe los números pero no puede explicar sus picos y giros.
    if tipo not in ("fuera_de_ambito", "ambigua") and not subpreguntas:
        subpreguntas = [pregunta]
    return {"tipo": tipo, "subpreguntas": subpreguntas, "series": series,
            "analisis": plan.get("analisis") is True}, avisos


def entero(valor) -> int | None:
    try:
        return int(valor)
    except (TypeError, ValueError):
        return None


# --- 2. Recuperar ----------------------------------------------------------------

def recuperar_textos(subpreguntas: list[str]) -> list[dict]:
    from src.indexacion.buscar import buscar, fusionar

    if not subpreguntas:
        return []
    listas = [buscar(s, k=K_SUBPREGUNTA) for s in subpreguntas]
    if len(listas) == 1:
        mejores = listas[0][:MAX_FRAGMENTOS]
    else:
        # El primero de cada búsqueda entra siempre: la fusión premia lo que sale en varias búsquedas
        # generales y perdería el único fragmento que responde a una búsqueda concreta (p. ej. Draghi).
        fusion = fusionar(listas, len(listas) * K_SUBPREGUNTA)
        primeros = {l[0]["fragmento_id"] for l in listas if l}
        mejores = [r for r in fusion if r["fragmento_id"] in primeros]
        mejores += [r for r in fusion if r["fragmento_id"] not in primeros][:max(0, MAX_FRAGMENTOS - len(mejores))]
        mejores.sort(key=lambda r: -r["rrf"])
    vecinos = ampliar(mejores[:AMPLIAR], {r["fragmento_id"] for r in mejores})
    # Se agrupan por documento y en el orden del texto, para que los vecinos se lean seguidos.
    primero = {}
    for i, r in enumerate(mejores):
        primero.setdefault(r["fuente_id"], i)
    return sorted(mejores + vecinos, key=lambda r: (primero[r["fuente_id"]], r["orden"]))


def ampliar(fragmentos: list[dict], ya: set[str]) -> list[dict]:
    """Fragmento anterior y siguiente de cada uno, si no se han recuperado ya."""
    from src.indexacion.buscar import con_coleccion

    resultado = []
    for r in fragmentos:
        where = {"$and": [{"fuente_id": r["fuente_id"]}, {"orden": {"$in": [r["orden"] - 1, r["orden"] + 1]}}]}
        vecinos = con_coleccion(lambda c: c.get(where=where, include=["documents", "metadatas"]))
        for id_, texto, meta in zip(vecinos["ids"], vecinos["documents"], vecinos["metadatas"]):
            if id_ not in ya:
                ya.add(id_)
                resultado.append({"fragmento_id": id_, "similitud": None, "texto": texto, "vecino": True, **meta})
    return resultado


# Conceptos cuyas series empiezan tarde (1960, 1975) y el concepto que cubre el periodo anterior.
LARGO_PLAZO = {"PIB real": "PIB real por habitante", "Crecimiento del PIB real": "PIB real por habitante",
               "PIB nominal": "PIB real por habitante", "PIB por habitante nominal": "PIB real por habitante"}


def recuperar_series(consultas: list[dict]) -> tuple[list[datos.Serie], list[str]]:
    series, avisos = [], []
    pedidos = {datos.resolver_concepto(c["concepto"]) for c in consultas}
    for c in consultas:
        s, a = datos.consultar(c["concepto"], c["ambitos"], c["desde"], c["hasta"])
        series += s
        avisos += a
        # Si ninguna serie del concepto llega al inicio del periodo pedido (p. ej. el PIB real
        # del Banco Mundial empieza en 1960 y se pregunta por 1929), se añade el concepto de largo
        # plazo: el planificador no siempre lo recuerda.
        concepto = datos.resolver_concepto(c["concepto"])
        alternativo = LARGO_PLAZO.get(concepto)
        if c["desde"] and alternativo and alternativo not in pedidos \
                and (not s or min(datos.anio(x.valores_completos[0][0]) for x in s) > c["desde"] + 2):
            extra, a = datos.consultar(alternativo, c["ambitos"], c["desde"], c["hasta"])
            if extra:
                pedidos.add(alternativo)
                series += extra
                avisos.append(f"Las series de «{concepto}» empiezan después de {c['desde']}: se añade "
                              f"«{alternativo}», que cubre el periodo anterior")
    if len(series) > MAX_SERIES:
        avisos.append(f"Se han encontrado {len(series)} series; se usan las {MAX_SERIES} primeras")
    return series[:MAX_SERIES], avisos


def correlaciones(series: list[datos.Serie], maximo: int = 6) -> list[str]:
    """Correlación entre series de conceptos distintos del mismo ámbito (p. ej. inflación y paro
    en EE. UU.). De cada par de conceptos se usa el par de indicadores con más años en común."""
    ids = {id(s): f"D{n}" for n, s in enumerate(series, 1)}
    mejores: dict[tuple, tuple] = {}
    for i, a in enumerate(series):
        for b in series[i + 1:]:
            if a.ambito_id != b.ambito_id or a.concepto == b.concepto or a.unidad.startswith("indicador") \
                    or b.unidad.startswith("indicador"):
                continue
            r = datos.correlacion(a, b)
            par = (a.ambito_id, *sorted((a.concepto, b.concepto)))
            if r and (par not in mejores or r[2] > mejores[par][1][2]):
                mejores[par] = ((a, b), r)
    lineas = []
    for (a, b), (r, r_cambios, n) in list(mejores.values())[:maximo]:
        linea = (f"- {a.concepto} [{ids[id(a)]}] y {b.concepto} [{ids[id(b)]}] en {a.ambito} ({n} años): "
                 f"en niveles r = {datos.coeficiente(r)} ({fuerza(r)})")
        if r_cambios is not None:
            linea += f"; en variaciones anuales r = {datos.coeficiente(r_cambios)} ({fuerza(r_cambios)})"
            if abs(r) >= 0.4 and abs(r_cambios) < 0.25:
                linea += (". La relación en niveles no se mantiene año a año: puede deberse solo a que ambas "
                          "series tienen tendencia (correlación espuria)")
        lineas.append(linea)
    return lineas


def fuerza(r: float) -> str:
    grado = "fuerte" if abs(r) >= 0.7 else "moderada" if abs(r) >= 0.4 else "débil"
    return f"{grado}, {'positiva' if r > 0 else 'negativa'}"


REFERENCIAS = ("DEU", "USA", "ESTAT:EA20", "ESTAT:EA", "WB:EMU", "ESTAT:EU27_2020", "WB:WLD", "MPD:WORLD")


def comparaciones(series: list[datos.Serie], maximo: int = 8) -> list[str]:
    """Para cada indicador con varios ámbitos, cada uno frente a un ámbito de referencia
    (Alemania, EE. UU., la zona del euro... o el primero): cruces y diferencias."""
    ids = {id(s): f"D{n}" for n, s in enumerate(series, 1)}
    grupos: dict[str, list[datos.Serie]] = {}
    for s in series:
        if not s.unidad.startswith("indicador"):
            grupos.setdefault(s.indicador_id, []).append(s)
    lineas = []
    for grupo in grupos.values():
        if len(grupo) < 2:
            continue
        ref = next((s for r in REFERENCIAS for s in grupo if s.ambito_id == r), grupo[0])
        for s in grupo:
            if s is not ref and (texto := datos.comparar(s, ref)):
                lineas.append(f"- {s.indicador} [{ids[id(s)]}] frente a [{ids[id(ref)]}]: {texto}")
    return lineas[:maximo]


def evidencias(series: list[datos.Serie], textos: list[dict]) -> list[Evidencia]:
    resultado = []
    for n, s in enumerate(series, 1):
        cabecera = (f"[D{n}] {s.indicador} — {s.ambito} ({s.ambito_id}). Unidad: {s.unidad}. "
                    f"Fuente: {s.institucion}{', ' + s.conjunto if s.conjunto else ''}.")
        if s.transformacion:
            cabecera += f" Transformación: {s.transformacion}."
        if s.muestreo > 1:
            cabecera += f" Valores mostrados: uno de cada {s.muestreo} años."
        valores = "; ".join(f"{p}: {datos.formatear(v)}{f' ({nota})' if nota else ''}" for p, v, nota, _ in s.valores)
        resumen = f"\nResumen calculado sobre todos los valores: {s.resumen}." if s.resumen else ""
        resultado.append(Evidencia(f"D{n}", "datos", f"{cabecera}\n{valores}{resumen}", {
            "titulo": f"{s.indicador} — {s.ambito}", "institucion": s.institucion, "conjunto": s.conjunto,
            "unidad": s.unidad, "url": s.url, "fichero": s.fichero, "fecha_descarga": s.fecha_descarga,
            "periodos": f"{s.valores[0][0]}–{s.valores[-1][0]}", "ubicacion": s.valores[0][3],
            "indicador_id": s.indicador_id, "ambito": s.ambito, "concepto": s.concepto,
            "valores": [[p, v] for p, v, *_ in s.valores_completos],  # serie completa, para los gráficos
        }))
    calculados = [
        (comparaciones(series), "Comparaciones calculadas entre ámbitos (cruces: año en que una serie pasa "
         "a estar por encima o por debajo de la otra; diferencias en puntos para las tasas; para los niveles, "
         "proporción entre ambos a lo largo de todo el periodo, con su máxima cercanía y distancia):",
         "Comparaciones calculadas por el asistente entre las series citadas"),
        (correlaciones(series), "Relaciones calculadas entre series (correlación de Pearson en los años "
         "comunes; no implica causalidad):",
         "Correlaciones calculadas por el asistente entre las series citadas"),
    ]
    for lineas, encabezado, titulo in calculados:
        if lineas:
            n = len(resultado) + 1
            resultado.append(Evidencia(f"D{n}", "datos", f"[D{n}] {encabezado}\n" + "\n".join(lineas), {
                "titulo": titulo, "institucion": "Cálculo propio a partir de las series anteriores",
                "conjunto": "", "unidad": "", "url": "", "fichero": "", "fecha_descarga": "",
                "periodos": "", "ubicacion": "",
            }))
    for n, r in enumerate(textos, 1):
        # El tipo de fuente decide qué cifra prevalece si discrepan (regla 3 del prompt): Wikipedia
        # tiene errores puntuales (p. ej. un paro máximo del 11 % en EE. UU. en 2009, que fue del 10 %).
        clase = "Wikipedia, fuente terciaria" if r["fuente_id"].startswith("wp_") else "documento oficial o primario"
        cabecera = f"[T{n}] {r['referencia']} — {r['ubicacion']} ({clase})"
        resultado.append(Evidencia(f"T{n}", "texto", f"{cabecera}\n{r['texto']}", {
            "titulo": r["titulo"], "referencia": r["referencia"], "institucion": r["institucion"],
            "ubicacion": r["ubicacion"], "url": r["url"], "fecha_descarga": r["fecha_descarga"],
            "licencia": r["licencia"], "fragmento_id": r["fragmento_id"], "similitud": r.get("similitud"),
        }))
    return resultado


def palabras(texto: str) -> int:
    """Palabras de una respuesta sin contar las citas [D1][T3]."""
    return len(CITA.sub(" ", texto).split())


# --- 3 y 4. Responder y verificar ------------------------------------------------

def responder(pregunta: str, llm: LLM | None = None, al_recibir: Callable[[str], None] | None = None,
              al_evento: Callable[[str, object], None] | None = None) -> Resultado:
    """al_recibir: trozos de la respuesta según llegan. al_evento(tipo, datos): avance por fases
    («fase», «plan», «evidencias»), para mostrarlo en la interfaz."""
    llm = llm or crear_llm()
    avisar = al_evento or (lambda tipo, datos: None)
    tiempos, tokens = {}, {"entrada": 0, "salida": 0}
    inicio = time.perf_counter()

    avisar("fase", "planificar")
    instrucciones, entrada_plan = peticion_plan(pregunta)
    enviado = {"plan": {"instrucciones": instrucciones, "entrada": entrada_plan}}
    plan, avisos, r = planificar(pregunta, llm)
    avisar("plan", plan)
    tiempos["planificar"] = round(time.perf_counter() - inicio, 2)
    tokens["entrada"] += r.tokens_entrada
    tokens["salida"] += r.tokens_salida

    if plan["tipo"] == "fuera_de_ambito":
        return terminar(Resultado(pregunta, prompts.ABSTENCION, True, plan, [], [], avisos + ["Pregunta fuera del ámbito del caso"],
                                  enviado=enviado), tiempos, tokens, inicio, llm, al_recibir)
    if plan["tipo"] == "ambigua":
        # «¿Qué pasó en la crisis?»: sin país, fecha ni episodio no hay a qué responder, y la
        # abstención por falta de evidencia no describiría el problema.
        return terminar(Resultado(pregunta, prompts.AMBIGUA, True, plan, [], [], avisos + ["Pregunta ambigua: no indica a qué episodio se refiere"],
                                  enviado=enviado), tiempos, tokens, inicio, llm, al_recibir)

    avisar("fase", "recuperar")
    t = time.perf_counter()
    series, avisos_datos = recuperar_series(plan["series"]) if plan["tipo"] in ("datos", "mixta") else ([], [])
    textos = recuperar_textos(plan["subpreguntas"])  # siempre, también en las de «datos»
    pruebas = evidencias(series, textos)
    avisos += avisos_datos
    tiempos["recuperar"] = round(time.perf_counter() - t, 2)
    avisar("evidencias", pruebas)

    if not pruebas:
        return terminar(Resultado(pregunta, prompts.ABSTENCION, True, plan, [], [], avisos + ["No se ha recuperado ninguna evidencia"],
                                  enviado=enviado), tiempos, tokens, inicio, llm, al_recibir)

    t = time.perf_counter()
    entrada = (f"Pregunta: {pregunta}\n\n"
               + (f"Avisos de la consulta a la base de datos:\n" + "\n".join(f"- {a}" for a in avisos_datos) + "\n\n" if avisos_datos else "")
               + "Evidencia:\n\n" + "\n\n".join(e.texto for e in pruebas))
    enviado["respuesta"] = {"instrucciones": prompts.RESPONDER, "entrada": entrada}
    avisar("fase", "responder")
    r = llm.completar(prompts.RESPONDER, entrada, max_tokens=2500, al_recibir=al_recibir)
    tokens["entrada"] += r.tokens_entrada
    tokens["salida"] += r.tokens_salida
    if OTRA_ESCRITURA.search(r.texto):
        # Fallo ocasional de estos modelos: una palabra en otro alfabeto («दिशा»). Se regenera una vez.
        avisos.append(REGENERADA)
        avisar("fase", "regenerar")
        r = llm.completar(prompts.RESPONDER, entrada, max_tokens=2500)
        tokens["entrada"] += r.tokens_entrada
        tokens["salida"] += r.tokens_salida
    if INICIO_ABSTENCION.match(r.texto.strip()) and r.texto.strip().rstrip(".") != prompts.ABSTENCION:
        # Empieza negando la evidencia: o es una abstención con contexto cercano añadido (regla 5)
        # o una respuesta parcial mal ordenada (regla 4). Se pide al modelo que decida.
        avisar("fase", "regenerar")
        d = llm.completar(prompts.RESPONDER, entrada + "\n\n" + prompts.DECIDIR.format(respuesta=r.texto), max_tokens=2500)
        tokens["entrada"] += d.tokens_entrada
        tokens["salida"] += d.tokens_salida
        avisos.append("La respuesta empezaba negando la evidencia: se ha pedido al modelo que responda o se abstenga")
        r = d
    if palabras(r.texto) > prompts.LIMITE_PALABRAS and r.texto.strip().rstrip(".") != prompts.ABSTENCION:
        # Respuesta demasiado larga para leerla en pantalla (el profesor pidió unas 10 líneas como
        # máximo): una segunda llamada la condensa conservando citas y cifras.
        avisar("fase", "condensar")
        c = llm.completar(prompts.CONDENSAR, f"Pregunta: {pregunta}\n\nRespuesta demasiado larga:\n{r.texto}",
                          max_tokens=1200)
        tokens["entrada"] += c.tokens_entrada
        tokens["salida"] += c.tokens_salida
        validas = {e.id for e in pruebas}
        if CITA.search(c.texto) and not OTRA_ESCRITURA.search(c.texto) \
                and set(CITA.findall(c.texto)) <= set(CITA.findall(r.texto)) & validas:
            avisos.append(f"{CONDENSADA} ({palabras(r.texto)} → {palabras(c.texto)} palabras)")
            r = c
        else:
            avisos.append("La versión condensada no conservaba bien las citas: se mantiene la original")
    if OTRA_ESCRITURA.search(r.texto):
        # La regeneración puede repetir el fallo (pasó con «mecanismo de विवादios»): se pide una
        # corrección mínima de esas palabras y, si aun así quedan, se eliminan.
        avisar("fase", "regenerar")
        c = llm.completar(prompts.CORREGIR_ESCRITURA, r.texto, max_tokens=1500)
        tokens["entrada"] += c.tokens_entrada
        tokens["salida"] += c.tokens_salida
        if not OTRA_ESCRITURA.search(c.texto) and set(CITA.findall(c.texto)) == set(CITA.findall(r.texto)):
            r = c
            avisos.append(CORREGIDA)
        else:
            r = Respuesta(re.sub(r" {2,}", " ", PALABRA_OTRA_ESCRITURA.sub("", r.texto)), r.modelo, 0, 0, 0.0)
            avisos.append("Quedaban palabras en otro alfabeto y se han eliminado")
    tiempos["responder"] = round(time.perf_counter() - t, 2)

    texto = r.texto.strip()
    validos = {e.id for e in pruebas}
    citadas = list(dict.fromkeys(c for c in CITA.findall(texto) if c in validos))
    inventadas = sorted({c for c in CITA.findall(texto) if c not in validos})
    if inventadas:
        avisos.append(f"El modelo citó bloques inexistentes: {', '.join(inventadas)}")
    abstencion = texto.rstrip(".").strip() == prompts.ABSTENCION
    if not abstencion and INICIO_ABSTENCION.match(texto):
        # Tras pedirle que decida, sigue empezando por «No hay evidencia…» y añadiendo contexto:
        # se trata como abstención (regla 5).
        avisos.append("La respuesta seguía empezando con la abstención y añadía contexto: se deja solo la abstención")
        texto, abstencion, citadas = prompts.ABSTENCION, True, []
    if not abstencion and not citadas:
        avisos.append("Respuesta sin ninguna cita válida: se sustituye por la abstención")
        texto, abstencion = prompts.ABSTENCION, True
    if not abstencion:
        texto = nota_medias_anuales(redondear_porcentajes(texto), citadas, pruebas)
    return terminar(Resultado(pregunta, texto, abstencion, plan, pruebas, citadas, avisos, enviado=enviado),
                    tiempos, tokens, inicio, llm, None)


# Porcentajes y puntos con dos decimales («17,67 %», «-30,76 %»): el modelo los copia de los
# cálculos aunque la regla 3 pide uno. Se redondean a uno si el valor es 1 o más (en «0,68 %»
# el segundo decimal sí distingue).
DOS_DECIMALES = re.compile(r"(?<![\d.,])(-?)(\d{1,3}(?:\.\d{3})+|\d+),(\d{2})(?=\s?(?:%|puntos\b))")


def redondear_porcentajes(texto: str) -> str:
    def un_decimal(m: re.Match) -> str:
        valor = float(m.group(2).replace(".", "") + "." + m.group(3))
        if valor < 1:
            return m.group(0)
        cifra = f"{valor:,.1f}".replace(",", "_").replace(".", ",").replace("_", ".")
        return m.group(1) + cifra
    partes = re.split(r"(\[[DT]\d+\])", texto)  # las citas no se tocan
    return "".join(t if CITA.fullmatch(t) else DOS_DECIMALES.sub(un_decimal, t) for t in partes)


FINANCIERAS = ("Tipo de interés a largo plazo", "Tipo de interés a corto plazo",
               "Tipo de cambio frente al dólar", "Precio del petróleo")
MEDIAS_ANUALES = re.compile(r"medias? anual", re.IGNORECASE)


def nota_medias_anuales(texto: str, citadas: list[str], pruebas: list[Evidencia]) -> str:
    """Si la respuesta cita series financieras anuales y no lo advierte, se añade la nota fija:
    la media anual esconde los picos de una crisis (el tipo irlandés a 10 años de 2011 es del 9,6 %
    en media anual y rozó el 14 % en julio). El modelo no la incluye de forma fiable."""
    por_id = {e.id: e for e in pruebas}
    financieras = [c for c in citadas if por_id[c].fuente.get("concepto") in FINANCIERAS]
    if not financieras or MEDIAS_ANUALES.search(texto):
        return texto
    return (texto + f"\n\nNota: las cifras de {''.join(f'[{c}]' for c in financieras)} son medias anuales, "
            "que suavizan los picos: los máximos dentro de cada año fueron mayores.")


def terminar(resultado: Resultado, tiempos, tokens, inicio, llm: LLM, al_recibir) -> Resultado:
    if al_recibir and resultado.abstencion and "responder" not in tiempos:
        al_recibir(resultado.respuesta)  # abstención sin pasar por el LLM: también se muestra
    tiempos["total"] = round(time.perf_counter() - inicio, 2)
    resultado.tiempos, resultado.tokens, resultado.modelo = tiempos, tokens, llm.nombre
    return resultado
