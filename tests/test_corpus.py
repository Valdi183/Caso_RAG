"""Comprueba la base vectorial del corpus documental (data/processed/chroma).

- Está al día: contiene exactamente los fragmentos que produce hoy el corpus
  de data/raw/ con el modelo declarado (misma huella).
- Es trazable: cada línea de cada fragmento es texto literal de la página
  del PDF o del párrafo que indica su ubicación (en el texto extraído de
  data/processed/textos/, que solo difiere del original en la limpieza
  documentada en corpus.py).
- Sus metadatos coinciden con config/fuentes.yaml (hitos, idioma, URL...).
- Ningún fragmento supera la longitud máxima del modelo (no se trunca) ni es
  texto ilegible por una codificación rota del PDF.
- La recuperación funciona: cada pregunta encuentra el documento esperado
  (fuente primaria o artículo de Wikipedia) y los filtros por hito se respetan.
  El corpus es solo en español.

Requiere haber ejecutado antes: python -m src.indexacion.indexar
"""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("HF_HUB_OFFLINE", "1")

from src.indexacion import corpus  # noqa: E402
from src.indexacion.indexar import DIR_CHROMA, HITOS, MAX_TOKENS, MODELO_EMBEDDINGS, huella, texto_pasaje  # noqa: E402

pytestmark = pytest.mark.skipif(not DIR_CHROMA.exists(), reason="falta la base vectorial; ejecutar src.indexacion.indexar")


@pytest.fixture(scope="module")
def coleccion():
    from src.indexacion.buscar import coleccion as abrir
    return abrir()


@pytest.fixture(scope="module")
def indexado(coleccion):
    datos = coleccion.get(include=["documents", "metadatas"])
    return {id_: (texto, meta) for id_, texto, meta in zip(datos["ids"], datos["documents"], datos["metadatas"])}


@pytest.fixture(scope="module")
def actual():
    """Lo que produce hoy el corpus a partir de data/raw/: {fuente_id: (fuente, bloques, fragmentos)}."""
    resultado = {}
    for fuente in corpus.documentos():
        extraccion = corpus.extraer(fuente)
        resultado[fuente["id"]] = (fuente, extraccion.bloques, corpus.fragmentar(fuente, extraccion)[0])
    return resultado


def test_base_al_dia(coleccion, indexado, actual):
    assert (coleccion.metadata["modelo"], coleccion.metadata["revision"]) == (MODELO_EMBEDDINGS, corpus.MODELO_REVISION)
    esperados = {f.fragmento_id for _, _, fragmentos in actual.values() for f in fragmentos}
    assert set(indexado) == esperados, "la base no coincide con el corpus actual: reindexar"
    assert coleccion.metadata["huella"] == huella([(fuente, frs) for fuente, _, frs in actual.values()]), \
        "el texto de los fragmentos ha cambiado desde la indexación: reindexar"


def test_todos_los_documentos_indexados(indexado):
    con_fragmentos = {meta["fuente_id"] for _, meta in indexado.values()}
    assert con_fragmentos == {f["id"] for f in corpus.documentos()}


def test_fragmentos_trazables(indexado, actual):
    for id_, (texto, meta) in indexado.items():
        _, bloques, _ = actual[meta["fuente_id"]]
        parrafos = [p for bloque in bloques[meta["desde"] - 1:meta["hasta"]] for p in bloque]
        for linea in texto.split("\n"):
            assert any(linea in p for p in parrafos), f"{id_}: texto no encontrado en {meta['ubicacion']}: {linea[:80]!r}"


def test_metadatos_coinciden_con_el_registro(indexado):
    registro = {f["id"]: f for f in corpus.documentos()}
    for id_, (_, meta) in indexado.items():
        fuente = registro[meta["fuente_id"]]
        assert meta["idioma"] == fuente["idioma"] and meta["url"] == fuente["url"], id_
        assert meta["hitos"] == ",".join(fuente["hitos"]), id_
        assert all(meta[h] == (h in fuente["hitos"]) for h in HITOS), id_
        assert meta.get("fecha") == (str(fuente["fecha"]) if fuente.get("fecha") else None), id_
        assert meta["fecha_descarga"], id_


def test_ningun_fragmento_se_trunca(actual):
    from transformers import AutoTokenizer

    tokenizador = AutoTokenizer.from_pretrained(MODELO_EMBEDDINGS, revision=corpus.MODELO_REVISION)
    pasajes = [texto_pasaje(fuente, f) for fuente, _, fragmentos in actual.values() for f in fragmentos]
    largos = [len(ids) for ids in tokenizador(pasajes)["input_ids"]]
    assert max(largos) <= MAX_TOKENS, f"{sum(l > MAX_TOKENS for l in largos)} fragmentos superan {MAX_TOKENS} tokens"


def test_texto_sin_caracteres_de_control_ni_ligaduras(indexado):
    import re

    sucios = [id_ for id_, (texto, _) in indexado.items()
              if re.search(r"[\x00-\x09\x0b-\x1f\x7f­ﬀ-ﬆ]", texto)]
    assert not sucios, f"{len(sucios)} fragmentos con caracteres de control o ligaduras: {sucios[:5]}"


def test_fragmentos_legibles(indexado):
    """Detecta texto con la codificación de la tipografía rota (p. ej. «ristory2of2the2iighties»)."""
    ilegibles = [id_ for id_, (texto, _) in indexado.items() if corpus.ilegible(texto)]
    assert not ilegibles, f"{len(ilegibles)} fragmentos ilegibles: {ilegibles[:5]}"


# --- Recuperación ------------------------------------------------------------

# Pregunta → documentos de los que debe salir al menos uno entre los 5 primeros.
# Una o más por hito; las fuentes primarias se aceptan junto a su artículo de Wikipedia.
PREGUNTAS = [
    ("¿Qué pensaba Keynes de las reparaciones de guerra impuestas a Alemania?",
     {"wp_es_las_consecuencias_economicas_de_la_paz", "wp_es_tratado_de_versalles_1919", "wp_es_plan_dawes",
      "wp_es_reparaciones_de_la_primera_guerra_mundial"}),
    ("¿Cómo se produjo la hiperinflación alemana de 1923?", {"wp_es_hiperinflacion_en_la_republica_de_weimar"}),
    ("¿Qué papel tuvo el patrón oro en la Gran Depresión?", {"wp_es_gran_depresion", "wp_es_patron_oro"}),
    ("¿Qué objetivos tenía el Plan de Estabilización de 1959?",
     {"doc_bde_malo_1959", "doc_bde_velarde_1959", "wp_es_plan_de_estabilizacion_de_1959"}),
    ("¿Qué se acordó en la conferencia de Bretton Woods?",
     {"wp_es_acuerdos_de_bretton_woods", "wp_es_conferencia_de_bretton_woods"}),
    ("¿Por qué suspendió Nixon la convertibilidad del dólar en oro?",
     {"wp_es_nixon_shock", "wp_es_acuerdos_de_bretton_woods"}),
    ("¿Qué efectos tuvo el embargo de petróleo de la OPEP en 1973?", {"wp_es_crisis_del_petroleo_de_1973"}),
    ("¿Qué medidas de moderación salarial incluyeron los Pactos de la Moncloa?",
     {"doc_pactos_moncloa_1977", "wp_es_pactos_de_la_moncloa"}),
    ("¿Cuándo entró España en la Comunidad Económica Europea?",
     {"doc_cvce_espana_ce", "doc_cvce_transicion_adhesion", "doc_cvce_negociaciones", "doc_cvce_firma_tratado",
      "wp_es_adhesion_de_espana_a_las_comunidades_europeas"}),
    ("¿Qué causó la crisis financiera de 2008?",
     {"wp_es_crisis_financiera_de_2007_2008", "wp_es_crisis_de_las_hipotecas_subprime", "wp_es_gran_recesion"}),
    ("¿Cómo respondió el BCE a la crisis de la deuda soberana en 2012?",
     {"doc_bce_informe_2012", "wp_es_crisis_del_euro", "wp_es_operaciones_monetarias_sin_restricciones"}),
    ("¿Cómo afectó la pandemia de COVID-19 a la economía española?",
     {"doc_bde_informe_2020", "wp_es_recesion_por_la_pandemia_de_covid_19",
      "wp_es_impacto_socioeconomico_de_la_pandemia_de_covid_19"}),
    ("¿Por qué subió la inflación en España en 2022?", {"doc_bde_informe_2022"}),
    # Documentos TXT (Wikisource)
    ("¿Qué tierras podían expropiarse según la reforma agraria de la Segunda República?",
     {"doc_ley_reforma_agraria_1932"}),
    ("¿Por qué expropió Lázaro Cárdenas las compañías petroleras en 1938?",
     {"doc_decreto_expropiacion_petrolera_1938"}),
    ("¿Qué establece la Constitución española sobre la estabilidad presupuestaria y el pago de la deuda pública?",
     {"doc_constitucion_1978_titulo_vii"}),
    ("¿Qué prohíbe el Tratado de Funcionamiento de la UE sobre la financiación de los Estados por el BCE?",
     {"doc_tfue_politica_economica_monetaria"}),
    ("¿Cómo justificó el presidente Bush el plan de rescate financiero de 700.000 millones de dólares?",
     {"doc_bush_economia_2008_09_19", "doc_bush_rescate_2008_09_29", "doc_bush_ley_estabilizacion_2008_10_03",
      "doc_bush_economia_2008_10_14"}),
]


@pytest.mark.parametrize("pregunta, esperados", PREGUNTAS)
def test_recupera_el_documento_esperado(pregunta, esperados):
    from src.indexacion.buscar import buscar

    recuperados = [r["fuente_id"] for r in buscar(pregunta, k=5)]
    assert esperados & set(recuperados), f"{pregunta!r} → {recuperados}"


def test_corpus_solo_en_espanol(indexado):
    otros = {meta["fuente_id"] for _, meta in indexado.values() if meta["idioma"] != "es"}
    assert not otros, f"documentos que no están en español: {sorted(otros)}"


def test_filtros_por_hito():
    from src.indexacion.buscar import buscar

    for r in buscar("inflación", k=10, hitos=["h3"]):
        assert r["h3"], r["fragmento_id"]
    for r in buscar("crisis", k=10, hitos=["h1", "h2"]):
        assert r["h1"] or r["h2"], r["fragmento_id"]
