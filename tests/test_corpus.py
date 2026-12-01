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
- La recuperación funciona: preguntas en español encuentran el documento
  esperado aunque esté en inglés, los resultados combinan ambos idiomas y
  los filtros por hito e idioma se respetan.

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
# Casi todas en español sobre documentos en inglés: prueban la recuperación multilingüe.
PREGUNTAS = [
    ("¿Qué prometió Draghi para salvar el euro en 2012?", {"doc_draghi_2012"}),
    ("¿Por qué suspendió Nixon la convertibilidad del dólar en oro?", {"doc_nixon_1971", "doc_dos_fin_bretton_woods"}),
    ("¿Qué efectos tuvo el embargo de petróleo de la OPEP en 1973?", {"doc_dos_embargo_1973"}),
    ("¿Qué pensaba Keynes de las reparaciones de guerra impuestas a Alemania?", {"doc_keynes_paz_1919"}),
    ("¿Qué medidas de moderación salarial incluyeron los Pactos de la Moncloa?", {"doc_pactos_moncloa_1977"}),
    ("¿Qué objetivos tenía el Plan de Estabilización de 1959?", {"doc_bde_malo_1959", "doc_bde_velarde_1959"}),
    ("¿Qué papel tuvo el patrón oro en la Gran Depresión?", {"doc_bernanke_oro_2004"}),
    ("¿Qué etapas proponía el Informe Delors para la unión económica y monetaria?", {"doc_delors_1989"}),
    ("¿Cuándo entró España en la Comunidad Económica Europea?",
     {"doc_cvce_espana_ce", "doc_cvce_transicion_adhesion", "doc_cvce_negociaciones", "doc_cvce_firma_tratado"}),
    ("¿Qué causó la crisis financiera de 2008?", {"doc_fcic_2011", "doc_bernanke_causas_2010"}),
    ("What did the Federal Reserve do in response to the coronavirus pandemic?", {"doc_powell_2020"}),
]


@pytest.mark.parametrize("pregunta, esperados", PREGUNTAS)
def test_recupera_el_documento_esperado(pregunta, esperados):
    from src.indexacion.buscar import buscar

    recuperados = [r["fuente_id"] for r in buscar(pregunta, k=5)]
    assert esperados & set(recuperados), f"{pregunta!r} → {recuperados}"


def test_combina_evidencias_de_ambos_idiomas():
    from src.indexacion.buscar import buscar

    for pregunta in ("¿Cómo afectó la subida del petróleo a la inflación?", "How did oil prices affect inflation?"):
        idiomas = {r["idioma"] for r in buscar(pregunta, k=6)}
        assert idiomas == {"es", "en"}, f"{pregunta!r} → solo {idiomas}"


def test_filtros_por_hito_e_idioma():
    from src.indexacion.buscar import buscar

    for r in buscar("inflación", k=10, hitos=["h3"]):
        assert r["h3"], r["fragmento_id"]
    for r in buscar("crisis de deuda", k=10, idioma="es"):
        assert r["idioma"] == "es", r["fragmento_id"]
    for r in buscar("crisis", k=10, hitos=["h1", "h2"], idioma="en"):
        assert (r["h1"] or r["h2"]) and r["idioma"] == "en", r["fragmento_id"]
