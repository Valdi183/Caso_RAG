"""Construye la base vectorial del corpus documental (Chroma) con embeddings multilingües.

Lee los documentos de config/fuentes.yaml (tipo: documento), extrae su texto,
lo divide en fragmentos (src/indexacion/corpus.py), calcula sus embeddings con
intfloat/multilingual-e5-base y los guarda en una colección de Chroma junto
con su procedencia (documento, autor, fecha, hitos, idioma, página o párrafo,
URL y fecha de descarga). Una pregunta en español recupera así evidencias
escritas en inglés y viceversa.

El texto extraído de cada documento se guarda en data/processed/textos/ con
la misma numeración de páginas y párrafos que la ubicación de los fragmentos,
para poder revisar a mano cualquier evidencia.

La base no se versiona: se reconstruye desde data/raw/ (unos 20-25 minutos en CPU;
la primera vez descarga el modelo, ~1 GB).

Uso (desde la raíz del proyecto):
    python -m src.indexacion.indexar                   # reconstruye la base vectorial
    python -m src.indexacion.indexar --sin-embeddings  # solo extrae y fragmenta (rápido)
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
import time
from datetime import datetime, timezone

from src.adquisicion.descargar import RAIZ, es_redistribuible, leer_manifiesto
from src.indexacion import corpus
from src.indexacion.corpus import MAX_TOKENS, MODELO_EMBEDDINGS  # noqa: F401 (se reexportan)

DIR_CHROMA = RAIZ / "data" / "processed" / "chroma"
DIR_TEXTOS = RAIZ / "data" / "processed" / "textos"
COLECCION = "corpus"
HITOS = ("h1", "h2", "h3", "h4", "h5")
LOTE_EMBEDDINGS = 32
LOTE_CHROMA = 1000


def texto_pasaje(fuente: dict, fragmento: corpus.Fragmento) -> str:
    return corpus.texto_pasaje(fuente, fragmento.texto)


def metadatos(fuente: dict, fragmento: corpus.Fragmento, manifiesto: dict[str, dict]) -> dict:
    # Chroma solo admite valores escalares: los hitos se guardan como texto
    # («h2,h4») y como un indicador booleano por hito para poder filtrar.
    # Las síntesis históricas sin fecha de publicación no llevan «fecha» ni «anio».
    fecha = {"fecha": str(fuente["fecha"]), "anio": int(str(fuente["fecha"])[:4])} if fuente.get("fecha") else {}
    return {
        "fuente_id": fuente["id"], "titulo": fuente["titulo"], "referencia": corpus.referencia(fuente),
        "autor": corpus.autor(fuente), "institucion": fuente["institucion"], **fecha, "idioma": fuente["idioma"],
        "hitos": ",".join(fuente["hitos"]), **{h: h in fuente["hitos"] for h in HITOS},
        "formato": fuente["formato"], "ubicacion": fragmento.ubicacion,
        "desde": fragmento.desde, "hasta": fragmento.hasta, "orden": fragmento.orden,
        "url": fuente["url"], "fecha_descarga": manifiesto[fuente["id"]]["fecha_descarga"],
        "licencia": fuente["licencia"], "redistribuible": es_redistribuible(fuente),
    }


def preparar() -> list[tuple[dict, list[corpus.Fragmento]]]:
    """Extrae y fragmenta todos los documentos; guarda su texto extraído."""
    if DIR_TEXTOS.exists():
        shutil.rmtree(DIR_TEXTOS)
    DIR_TEXTOS.mkdir(parents=True)
    resultado, avisos = [], []
    print(f"{'documento':34} {'formato':7} {'bloques':>7} {'fragmentos':>10} {'descartados':>11}")
    for fuente in corpus.documentos():
        if not corpus.ruta_documento(fuente).exists():
            sys.exit(f"Falta {corpus.ruta_documento(fuente)}: ejecutar antes python -m src.adquisicion.descargar")
        extraccion = corpus.extraer(fuente)
        fragmentos, descartados = corpus.fragmentar(fuente, extraccion)
        if not fragmentos:
            sys.exit(f"{fuente['id']}: no se ha extraído texto")
        (DIR_TEXTOS / f"{fuente['id']}.txt").write_text(corpus.texto_extraido(fuente, extraccion), encoding="utf-8")
        print(f"{fuente['id']:34} {fuente['formato']:7} {len(extraccion.bloques):7} {len(fragmentos):10} {descartados:11}")
        if extraccion.paginas_pypdf:
            avisos.append(f"{fuente['id']}: {resumir(extraccion.paginas_pypdf)} con legibilidad dudosa "
                          f"en PyMuPDF, extraídas con pypdf")
        if extraccion.paginas_descartadas:
            avisos.append(f"{fuente['id']}: {resumir(extraccion.paginas_descartadas)} descartadas por ilegibles")
        resultado.append((fuente, fragmentos))
    total = sum(len(f) for _, f in resultado)
    print(f"\n{len(resultado)} documentos, {total} fragmentos. Texto extraído en {DIR_TEXTOS.relative_to(RAIZ)}")
    for aviso in avisos:
        print(f"  · {aviso}")
    return resultado


def resumir(paginas: list[int]) -> str:
    lista = ", ".join(map(str, paginas[:12])) + (", …" if len(paginas) > 12 else "")
    return f"página {lista}" if len(paginas) == 1 else f"{len(paginas)} páginas ({lista})"


def huella(documentos: list[tuple[dict, list[corpus.Fragmento]]]) -> str:
    """Identifica el contenido exacto indexado (modelo + fragmentos)."""
    h = hashlib.sha256(MODELO_EMBEDDINGS.encode())
    for _, fragmentos in documentos:
        for f in fragmentos:
            h.update(f"{f.fragmento_id}\x00{f.ubicacion}\x00{f.texto}\x00".encode())
    return h.hexdigest()


def indexar(documentos: list[tuple[dict, list[corpus.Fragmento]]]) -> None:
    import chromadb
    from sentence_transformers import SentenceTransformer

    manifiesto = leer_manifiesto()
    pares = [(fuente, f) for fuente, fragmentos in documentos for f in fragmentos]
    pasajes = [texto_pasaje(fuente, f) for fuente, f in pares]

    print(f"\nCargando {MODELO_EMBEDDINGS}...")
    modelo = SentenceTransformer(MODELO_EMBEDDINGS, device="cpu")
    modelo.max_seq_length = MAX_TOKENS
    tokens = [len(ids) for ids in modelo.tokenizer(pasajes, add_special_tokens=True)["input_ids"]]
    truncados = sum(t > MAX_TOKENS for t in tokens)
    print(f"Tokens por fragmento: mediana {sorted(tokens)[len(tokens) // 2]}, máximo {max(tokens)}")
    if truncados:
        sys.exit(f"{truncados} fragmentos superan {MAX_TOKENS} tokens y el modelo los truncaría: revisar corpus.py")

    inicio = time.time()
    vectores = modelo.encode(pasajes, batch_size=LOTE_EMBEDDINGS, normalize_embeddings=True,
                             show_progress_bar=True, convert_to_numpy=True)
    print(f"Embeddings: {vectores.shape[0]} × {vectores.shape[1]} en {time.time() - inicio:.0f} s")

    # Se construye en una colección temporal y solo al final sustituye a la
    # anterior, para que una interrupción no deje la base a medias.
    cliente = chromadb.PersistentClient(path=str(DIR_CHROMA), settings=chromadb.Settings(anonymized_telemetry=False))
    temporal = f"{COLECCION}_construccion"
    if temporal in [c.name for c in cliente.list_collections()]:
        cliente.delete_collection(temporal)
    coleccion = cliente.create_collection(
        name=temporal, configuration={"hnsw": {"space": "cosine"}}, embedding_function=None,
        metadata={"modelo": MODELO_EMBEDDINGS, "fragmentos": len(pares), "huella": huella(documentos),
                  "construida": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    for i in range(0, len(pares), LOTE_CHROMA):
        lote = pares[i:i + LOTE_CHROMA]
        coleccion.add(ids=[f.fragmento_id for _, f in lote], embeddings=vectores[i:i + LOTE_CHROMA],
                      documents=[f.texto for _, f in lote],
                      metadatas=[metadatos(fuente, f, manifiesto) for fuente, f in lote])
    if COLECCION in [c.name for c in cliente.list_collections()]:
        cliente.delete_collection(COLECCION)
    coleccion.modify(name=COLECCION)
    print(f"Base vectorial: {DIR_CHROMA.relative_to(RAIZ)} (colección '{COLECCION}', {coleccion.count()} fragmentos)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sin-embeddings", action="store_true", help="solo extrae y fragmenta el texto")
    args = parser.parse_args()
    documentos = preparar()
    if not args.sin_embeddings:
        indexar(documentos)


if __name__ == "__main__":
    main()
