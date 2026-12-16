"""Pruebas del orquestador sin red ni coste: el LLM se sustituye por uno simulado.

Usan las bases locales reales (SQLite y Chroma), así que comprueban también
que la recuperación entrega la evidencia esperada al modelo.
"""

import json

import pytest

from src.orquestador import datos, prompts
from src.orquestador.llm import Falso
from src.orquestador.orquestador import normalizar_plan, redondear_porcentajes, responder

PLAN_MIXTO = {"tipo": "mixta", "subpreguntas": ["Pactos de la Moncloa: moderación salarial"],
              "series": [{"concepto": "Inflación", "ambitos": ["ESP"], "desde": 1976, "hasta": 1978}]}


def simulado(plan: dict, respuesta: str, llamadas: list | None = None) -> Falso:
    def responder_(instrucciones, entrada, json_):
        if llamadas is not None:
            llamadas.append(entrada)
        return json.dumps(plan) if json_ else respuesta
    return Falso(responder_)


# --- Plan -------------------------------------------------------------------------

def test_plan_no_valido_busca_la_pregunta_en_documentos():
    plan, avisos = normalizar_plan({"tipo": "otra cosa"}, "¿Qué fue el Plan Marshall?")
    assert plan == {"tipo": "texto", "subpreguntas": ["¿Qué fue el Plan Marshall?"], "series": [], "analisis": False}
    assert avisos


def test_plan_de_datos_sin_series_pasa_a_documentos():
    plan, _ = normalizar_plan({"tipo": "datos", "series": []}, "pregunta")
    assert plan["tipo"] == "texto" and plan["subpreguntas"] == ["pregunta"]


def test_plan_normaliza_ambitos_y_anios():
    plan, _ = normalizar_plan({"tipo": "datos", "series": [
        {"concepto": "Inflación", "ambitos": ["esp", "WB:WLD"], "desde": "1970", "hasta": None}]}, "p")
    assert plan["series"] == [{"concepto": "Inflación", "ambitos": ["ESP", "WB:WLD"], "desde": 1970, "hasta": None}]


def test_plan_de_datos_tambien_busca_documentos():
    """Sin documentos, una pregunta de cifras («cómo evolucionó la prima de riesgo») no puede
    explicar los picos ni los giros: se buscan siempre, con la pregunta si el plan no da búsquedas."""
    plan, _ = normalizar_plan({"tipo": "datos", "series": [{"concepto": "Inflación", "ambitos": ["ESP"]}]}, "p")
    assert plan["tipo"] == "datos" and plan["subpreguntas"] == ["p"]
    llamadas = []
    r = responder("¿Cómo evolucionó la inflación en España tras los Pactos de la Moncloa?", simulado(
        {**plan, "subpreguntas": ["Pactos de la Moncloa"]}, "x [D1]", llamadas))
    assert any(e.tipo == "texto" for e in r.evidencias) and "[T1]" in llamadas[1]


# --- Datos ------------------------------------------------------------------------

def test_consulta_devuelve_todas_las_fuentes_del_concepto():
    series, avisos = datos.consultar("Inflación", ["ESP"], 1977, 1977)
    assert not avisos
    assert {s.indicador_id for s in series} == {"JST_INFLACION", "WB_INFLACION", "WB_INFLACION_DEFLACTOR"}
    assert all(s.valores[0][0] == "1977" and s.valores[0][3] for s in series)  # periodo y celda de origen


def test_consulta_avisa_de_lo_que_falta():
    series, avisos = datos.consultar("Inflación", ["ESP", "XXX"], 1977, 1977)
    assert series and any("XXX" in a for a in avisos)
    assert datos.consultar("Precio del oro", ["ESP"])[0] == []


def test_series_largas_se_muestrean():
    series, _ = datos.consultar("Población", ["ESP"], 1, 2022)
    maddison = next(s for s in series if s.indicador_id == "MPD_POBLACION")
    assert maddison.muestreo > 1 and len(maddison.valores) <= datos.MAX_PUNTOS + 1


def test_formato_espanol():
    assert [datos.formatear(v) for v in (17.674, 1234567.0, 0.01234)] == ["17,67", "1.234.567", "0,01234"]


# --- Respuesta y verificación -----------------------------------------------------

def test_respuesta_citada_con_cifras_y_textos():
    llamadas = []
    r = responder("¿Qué pasó con los salarios y la inflación en 1977?",
                  simulado(PLAN_MIXTO, "La inflación fue del 24,54 % en 1977 [D1]; los salarios se moderaron [T1].",
                           llamadas))
    assert not r.abstencion and r.citadas == ["D1", "T1"]
    evidencia = llamadas[1]
    assert "1977: 24,54" in evidencia and "[T1]" in evidencia
    assert "(documento oficial o primario)" in evidencia  # los Pactos de la Moncloa, frente a Wikipedia
    assert any("Moncloa" in e.fuente.get("titulo", "") for e in r.evidencias if e.tipo == "texto")


def test_respuesta_sin_citas_validas_se_convierte_en_abstencion():
    r = responder("pregunta", simulado(PLAN_MIXTO, "Afirmación inventada [T99]."))
    assert r.abstencion and r.respuesta == prompts.ABSTENCION and not r.citadas
    assert any("T99" in a for a in r.avisos)


def test_abstencion_del_modelo():
    r = responder("pregunta", simulado(PLAN_MIXTO, prompts.ABSTENCION + "."))
    assert r.abstencion and r.citadas == []


def test_fuera_de_ambito_no_llama_a_responder():
    llamadas = []
    r = responder("¿Quién ganó el Mundial de 2010?", simulado({"tipo": "fuera_de_ambito"}, "no debería usarse", llamadas))
    assert r.abstencion and r.respuesta == prompts.ABSTENCION and len(llamadas) == 1


@pytest.mark.parametrize("plan", [{"tipo": "mixta", "subpreguntas": ["Pactos de la Moncloa"], "series": []}])
def test_ampliacion_con_vecinos(plan):
    r = responder("pregunta", simulado(plan, "x [T1]"))
    vecinos = [e for e in r.evidencias if e.fuente["similitud"] is None]
    assert vecinos, "los mejores fragmentos deben ampliarse con el anterior y el siguiente"


# --- Análisis calculado -------------------------------------------------------------

def test_resumen_calculado_de_una_serie():
    series, _ = datos.consultar("PIB real", ["ESP"], 2007, 2019)
    wb = next(s for s in series if s.indicador_id == "WB_PIB_REAL")
    assert "recupera el nivel de 2008 en 2017" in wb.resumen
    assert "tasa media anual compuesta" in wb.resumen


def test_resumen_de_tasas_con_rachas():
    series, _ = datos.consultar("Crecimiento del PIB real", ["ESP"], 1994, 2013)
    wb = next(s for s in series if s.indicador_id == "WB_PIB_REAL_CREC")
    assert "racha más larga de valores positivos: 15 (1994–2008)" in wb.resumen


def test_el_resumen_usa_la_serie_completa_aunque_se_muestree():
    series, _ = datos.consultar("Población", ["ESP"], 1, 2022)
    maddison = next(s for s in series if s.indicador_id == "MPD_POBLACION")
    assert maddison.muestreo > 1 and f"{len(maddison.valores_completos)} valores" in maddison.resumen


def test_correlacion_entre_conceptos_del_mismo_ambito():
    from src.orquestador.orquestador import evidencias

    inflacion, _ = datos.consultar("Inflación", ["USA"], 1965, 1985)
    paro, _ = datos.consultar("Desempleo", ["USA"], 1965, 1985)
    bloques = evidencias(inflacion + paro, [])
    relaciones = [b for b in bloques if "Relaciones calculadas" in b.texto]
    assert len(relaciones) == 1 and "r = " in relaciones[0].texto
    assert "en variaciones anuales r = " in relaciones[0].texto


def test_medias_por_decadas_y_cambio_de_nivel():
    series, _ = datos.consultar("Crecimiento del PIB real", ["CHN"], 1980, 2024)
    wb = next(s for s in series if s.indicador_id == "WB_PIB_REAL_CREC")
    assert "media por décadas: 1980-1989: 9,74" in wb.resumen
    assert "cambio de nivel más marcado" in wb.resumen and "tendencia lineal" not in wb.resumen


def test_picos_del_paro_en_cada_crisis():
    series, _ = datos.consultar("Desempleo", ["ESP"], 1970, 2020)
    jst = next(s for s in series if s.indicador_id == "JST_DESEMPLEO")
    assert all(f"({anio})" in jst.resumen.split("picos:")[1].split("valles:")[0] for anio in (1985, 1994, 2013))


def test_cruce_entre_paises():
    from src.orquestador.orquestador import comparaciones

    series, _ = datos.consultar("Deuda pública", ["DEU", "ESP"], 2005, 2015)
    lineas = comparaciones([s for s in series if s.indicador_id.startswith("ES_")])
    assert len(lineas) == 1 and "supera a Alemania en 2012" in lineas[0]


def test_proporcion_entre_paises_a_lo_largo_del_tiempo():
    """No solo los extremos: Argentina casi alcanza a Australia hacia 1930 y la brecha se dispara después."""
    from src.orquestador.orquestador import comparaciones

    series, _ = datos.consultar("PIB real por habitante", ["ARG", "AUS"], 1900, 2000)
    linea = next(l for l in comparaciones(series) if "Maddison" in l)
    assert "máxima cercanía 115 % (1930)" in linea and "máxima distancia 267 % (1990, 2,7 veces)" in linea
    assert "trayectoria: 1900: 140 %" in linea and "la distancia relativa se reduce" in linea


def test_nota_de_medias_anuales_en_series_financieras():
    plan = {"tipo": "datos", "subpreguntas": ["rescate de Irlanda 2010"],
            "series": [{"concepto": "Tipo de interés a largo plazo", "ambitos": ["IRL"], "desde": 2009, "hasta": 2012}]}
    r = responder("prima irlandesa", simulado(plan, "El tipo irlandés llegó al 9,6 % en 2011 [D1]."))
    assert r.respuesta.endswith("los máximos dentro de cada año fueron mayores.") and "[D1]" in r.respuesta.split("Nota:")[1]
    r = responder("prima irlandesa", simulado(plan, "En media anual, el tipo llegó al 9,6 % en 2011 [D1]."))
    assert "Nota:" not in r.respuesta  # ya lo advierte el modelo
    r = responder("inflación", simulado(PLAN_MIXTO, "La inflación fue del 24,54 % en 1977 [D1]."))
    assert "Nota:" not in r.respuesta  # la inflación no es una variable financiera


def test_formato_de_cifras_grandes_y_pequenas():
    assert datos.formatear(16_312_522_122_670.0) == "16,31 billones"
    assert datos.formatear(-0.6769) == "-0,68"


def test_respuesta_en_otro_alfabeto_se_regenera():
    respuestas = iter(["Va en la दिशा de la integración [T1].", "Va en la dirección de la integración [T1]."])
    plan = {"tipo": "texto", "subpreguntas": ["Keynes sistema monetario"], "series": []}
    llm = Falso(lambda instrucciones, entrada, json_: json.dumps(plan) if json_ else next(respuestas))
    r = responder("pregunta", llm)
    assert r.respuesta == "Va en la dirección de la integración [T1]."
    assert any("otro alfabeto" in a for a in r.avisos)


def test_regenerada_en_otro_alfabeto_se_corrige():
    respuestas = iter(["Un mecanismo de विवादios reforzado [T1].", "Un mecanismo de विवादios reforzado [T1].",
                       "Un mecanismo de disputas reforzado [T1]."])
    plan = {"tipo": "texto", "subpreguntas": ["GATT y OMC"], "series": []}
    llm = Falso(lambda instrucciones, entrada, json_: json.dumps(plan) if json_ else next(respuestas))
    r = responder("pregunta", llm)
    assert r.respuesta == "Un mecanismo de disputas reforzado [T1]."
    assert any("se han corregido" in a for a in r.avisos)


def test_si_la_correccion_falla_se_eliminan_las_palabras_en_otro_alfabeto():
    plan = {"tipo": "texto", "subpreguntas": ["GATT y OMC"], "series": []}
    llm = Falso(lambda instrucciones, entrada, json_: json.dumps(plan) if json_
                else "Un mecanismo de विवादios reforzado [T1].")
    r = responder("pregunta", llm)
    assert r.respuesta == "Un mecanismo de reforzado [T1]."
    assert any("se han eliminado" in a for a in r.avisos)


def test_respuesta_demasiado_larga_se_condensa():
    larga = " ".join(["La integración avanzó de forma gradual en aquellos años [T1]."] * 25)
    corta = "La integración avanzó de forma gradual [T1]."
    plan = {"tipo": "texto", "subpreguntas": ["integración monetaria europea"], "series": []}
    llm = Falso(lambda instrucciones, entrada, json_: json.dumps(plan) if json_
                else corta if instrucciones == prompts.CONDENSAR else larga)
    r = responder("pregunta", llm)
    assert r.respuesta == corta and any("condensado" in a for a in r.avisos)


def test_condensada_que_inventa_citas_se_descarta():
    larga = " ".join(["La integración avanzó de forma gradual en aquellos años [T1]."] * 25)
    plan = {"tipo": "texto", "subpreguntas": ["integración monetaria europea"], "series": []}
    llm = Falso(lambda instrucciones, entrada, json_: json.dumps(plan) if json_
                else "Resumen [T99]." if instrucciones == prompts.CONDENSAR else larga)
    r = responder("pregunta", llm)
    assert r.respuesta.startswith("La integración avanzó")


def test_abstencion_con_contexto_anadido_queda_en_abstencion():
    texto = ("No dispongo de evidencia suficiente para saber qué opinaba Keynes del euro. "
             "La evidencia solo indica que propuso el bancor [T1].")
    plan = {"tipo": "texto", "subpreguntas": ["Keynes euro"], "series": []}
    llm = Falso(lambda instrucciones, entrada, json_: json.dumps(plan) if json_ else texto)
    r = responder("¿Qué opinaba Keynes del euro?", llm)
    assert r.abstencion and r.respuesta == prompts.ABSTENCION and not r.citadas


def test_respuesta_parcial_que_empieza_negando_se_reordena():
    respuestas = iter(["No dispongo de evidencia sobre el TPI. Draghi prometió salvar el euro [T1].",
                       "Draghi prometió salvar el euro [T1]. No hay evidencia sobre el TPI."])
    plan = {"tipo": "texto", "subpreguntas": ["Draghi 2012"], "series": []}
    llm = Falso(lambda instrucciones, entrada, json_: json.dumps(plan) if json_ else next(respuestas))
    r = responder("¿Qué dijo Draghi y qué es el TPI?", llm)
    assert not r.abstencion and r.respuesta.startswith("Draghi prometió")


def test_periodo_anterior_a_la_serie_anade_el_concepto_de_largo_plazo():
    from src.orquestador.orquestador import recuperar_series

    series, avisos = recuperar_series([{"concepto": "PIB real", "ambitos": ["USA"], "desde": 1927, "hasta": 1940}])
    assert any(s.concepto == "PIB real por habitante" for s in series)
    assert any("empiezan después de 1927" in a for a in avisos)


def test_comparacion_de_regularidad_entre_paises():
    from src.orquestador.orquestador import comparaciones

    series, _ = datos.consultar("Crecimiento del PIB real", ["CHN", "IND"], 1980, 2019)
    lineas = comparaciones([s for s in series if s.indicador_id == "WB_PIB_REAL_CREC"])
    assert "más regular (menos volátil) India" in lineas[0]


def test_recuperacion_posterior_al_periodo_consultado():
    series, _ = datos.consultar("PIB real", ["ESP"], 2000, 2015)
    wb = next(s for s in series if s.indicador_id == "WB_PIB_REAL")
    assert "recupera el nivel de 2008 en 2017 (después del periodo consultado)" in wb.resumen


def test_fases_de_una_serie_de_nivel_muestran_la_recaida():
    periodos = [str(a) for a in range(1929, 1941)]
    ys = [100, 91, 85, 74, 72, 80, 87, 95, 98, 94, 99, 106]  # caída, recuperación, recaída de 1938
    texto = datos.fases(periodos, ys)
    assert "cae 1929–1933 -28" in texto
    assert "sube 1933–1937 +36,1 %" in texto
    assert "cae 1937–1938" in texto and "sube 1938–1940" in texto
    assert datos.fases(periodos, [100 + i for i in range(12)]) == ""  # sin giros: nada que añadir


def test_pregunta_ambigua_pide_concretar():
    plan = {"tipo": "ambigua", "subpreguntas": [], "series": []}
    r = responder("¿Qué pasó en la crisis?", Falso(lambda i, e, j: json.dumps(plan)))
    assert r.respuesta == prompts.AMBIGUA and r.abstencion and not r.evidencias


def test_aviso_de_territorio_y_factor_multiplicador():
    s = datos.Serie("JST_PIB_PC_REAL", "PIB real por habitante", "PIB", "US$", "DEU", "Alemania", "JST", "", "", "", "",
                    None, valores=[(str(a), 1000.0 + 300 * (a - 1960), None, "") for a in range(1960, 1981)])
    texto = datos.resumir(s)
    assert "República Federal" in texto
    assert "se multiplica por 7,0" in texto


def test_comparacion_anual_entre_paises_da_las_excepciones():
    def serie(ambito, ys):
        v = [(str(2008 + i), y, None, "") for i, y in enumerate(ys)]
        return datos.Serie("WB_PIB_REAL_CREC", "Crecimiento del PIB real", "Crecimiento", "% anual", ambito, ambito,
                           "BM", "", "", "", "", None, valores=v, valores_completos=v)
    esp = serie("España", [0.8, -3.8, 0.1, -0.6, -2.9, -1.4])
    deu = serie("Alemania", [0.9, -5.7, 4.1, 3.8, 0.5, 0.5])
    assert "España por encima de Alemania en 1 de 6 años (solo en 2009)" in datos.comparar(esp, deu)


def test_porcentajes_con_dos_decimales_se_redondean():
    texto = "Cayó un 17,67 % en 2008 y un -30,76 % desde 1929 [D5]; la inflación, 3.046,14 %; el tipo, 0,68 %; diferencia de 2,35 puntos."
    assert redondear_porcentajes(texto) == ("Cayó un 17,7 % en 2008 y un -30,8 % desde 1929 [D5]; la inflación, "
                                           "3.046,1 %; el tipo, 0,68 %; diferencia de 2,4 puntos.")
    assert redondear_porcentajes("Del 4,4 % al 1,75 billones [D1].") == "Del 4,4 % al 1,75 billones [D1]."
