"""Pruebas del verificador sin red ni coste, con los errores que encontró la evaluación."""

import json

from src.orquestador import datos
from src.orquestador.llm import Falso
from src.orquestador.orquestador import Evidencia, evidencias
from src.orquestador.verificar import formato_espanol, reglas, verificar


def texto(id_: str, contenido: str) -> Evidencia:
    return Evidencia(id_, "texto", f"[{id_}] Documento — párrafo 1\n{contenido}", {"titulo": "Documento"})


def series(concepto: str, ambitos: list[str], desde: int, hasta: int, indicador: str) -> list[Evidencia]:
    s, _ = datos.consultar(concepto, ambitos, desde, hasta)
    return evidencias([x for x in s if x.indicador_id == indicador], [])


def test_cifra_que_no_esta_en_el_bloque_citado():
    pruebas = series("Desempleo", ["USA"], 2007, 2011, "WB_DESEMPLEO")
    problemas = reglas("El paro de EE. UU. llegó al 12,5 % en 2010 [D1].", "p", pruebas)
    assert len(problemas) == 1 and "12,5" in problemas[0]


def test_cifras_redondeadas_y_calculadas_son_validas():
    pruebas = series("Desempleo", ["USA"], 2007, 2011, "WB_DESEMPLEO")
    valores = {p: v for p, v in pruebas[0].fuente["valores"]}
    es = lambda x: f"{x:.1f}".replace(".", ",")
    respuesta = (f"El paro pasó del {es(valores['2007'])} % en 2007 al {es(valores['2010'])} % en 2010, "
                 f"{es(valores['2010'] - valores['2007'])} puntos más [D1].")
    assert reglas(respuesta, "p", pruebas) == []


def test_tendencia_que_contradice_la_serie():
    """«Se aceleró desde 1938» cuando el PIB de EE. UU. cayó en 1938."""
    pruebas = series("PIB real por habitante", ["USA"], 1930, 1942, "MPD_PIB_PC_REAL")
    problemas = reglas("La recuperación se aceleró desde 1938 [D1].", "p", pruebas)
    assert any("1938" in p for p in problemas)
    assert not any("1938" in p for p in reglas("La economía cayó en 1938 [D1].", "p", pruebas))


def test_devaluacion_en_la_direccion_equivocada():
    """De 42 a 60 pesetas por dólar: la peseta pierde un 30 %, no un 42,9 %."""
    pruebas = [texto("T1", "El tipo de cambio pasó de 42 a 60 pesetas por dólar en julio de 1959.")]
    mal = reglas("La peseta se devaluó un 42,9 % [T1].", "p", pruebas)
    assert any("se encarece el dólar" in p for p in mal)
    bien = reglas("La peseta se devaluó un 30 %: pasó de 42 a 60 pesetas por dólar [T1].", "p", pruebas)
    assert not any("se encarece el dólar" in p for p in bien)


def test_pib_trimestral_de_eeuu_sin_anualizar():
    pruebas = [texto("T1", "En el cuarto trimestre de 2008 el PIB real de EE. UU. cayó un 8.4%.")]
    problemas = reglas("El PIB de EE. UU. cayó un 8,4 % en el cuarto trimestre de 2008 [T1].", "p", pruebas)
    assert any("anualizada" in p for p in problemas)
    assert not any("anualizada" in p for p in reglas(
        "El PIB de EE. UU. cayó un 8,4 % anualizado en el cuarto trimestre de 2008 [T1].", "p", pruebas))


def test_formato_espanol_de_los_numeros():
    assert formato_espanol("Cayó un 8.4% [T1] y costó 700,000 millones o 85 000 millones.") == \
        "Cayó un 8,4 % [T1] y costó 700.000 millones o 85.000 millones."


def test_correccion_con_el_llm():
    """El revisor encuentra un problema y la corrección se acepta si conserva citas válidas."""
    pruebas = [texto("T1", "Islandia: el paro llegó al 12,1 %. Irlanda: el paro llegó al 11,8 %.")]
    revision = {"problemas": [{"frase": "Islandia sufrió menos [T1].", "problema": "12,1 % es más que 11,8 %"}]}
    llm = Falso(lambda instrucciones, entrada, json_: json.dumps(revision) if json_
                else "Islandia sufrió algo más: un 12,1 % frente al 11,8 % [T1].")
    v = verificar("¿Quién sufrió más?", "Islandia sufrió menos: un 12,1 % frente al 11,8 % [T1].", pruebas, llm, True)
    assert v.corregida and v.texto.startswith("Islandia sufrió algo más") and v.problemas


def test_sin_llm_los_problemas_quedan_como_avisos():
    pruebas = series("Desempleo", ["USA"], 2007, 2011, "WB_DESEMPLEO")
    v = verificar("p", "El paro llegó al 12,5 % en 2010 [D1].", pruebas, None, False)
    assert not v.corregida and v.problemas and v.texto == "El paro llegó al 12,5 % en 2010 [D1]."


def test_mil_millones_en_ingles_en_la_fuente():
    from src.orquestador.verificar import numeros_de
    assert 110000 in numeros_de("aumentaron de €15bn a €110bn en 2004-08")
    assert 15000 in numeros_de("de 15 mil millones de euros")
