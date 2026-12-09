"""Construye la base vectorial del corpus documental (Chroma) con embeddings multilingües.

Lee los documentos de config/fuentes.yaml (tipo: documento), extrae su texto,
lo divide en fragmentos (src/indexacion/corpus.py), calcula sus embeddings con
intfloat/multilingual-e5-base y los guarda en una colección de Chroma junto
con su procedencia (documento, autor, fecha, hitos, idioma, página o párrafo,
URL y fecha de descarga). El corpus es solo en español (documentos de
config/fuentes.yaml y artículos de config/fuentes_wikipedia.yaml).

El texto extraído de cada documento se guarda en data/processed/textos/ con
la misma numeración de páginas y párrafos que la ubicación de los fragmentos,
para poder revisar a mano cualquier evidencia.

La base no se versiona: se reconstruye desde data/raw/. La primera vez descarga
el modelo (~1 GB) y calcula todos los embeddings (unos 20 minutos en CPU); los
guarda en data/processed/cache_embeddings.sqlite, de modo que las siguientes
reconstrucciones solo calculan los fragmentos nuevos o modificados.

Uso (desde la raíz del proyecto):
    python -m src.indexacion.indexar                   # reconstruye la base vectorial
    python -m src.indexacion.indexar --sin-embeddings  # solo extrae y fragmenta (rápido)
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sqlite3
import sys
import time
from datetime import datetime, timezone

from src.adquisicion.descargar import RAIZ, es_redistribuible, leer_manifiesto
from src.indexacion import corpus
from src.indexacion.corpus import MAX_TOKENS, MODELO_EMBEDDINGS, MODELO_REVISION  # noqa: F401 (se reexportan)

DIR_CHROMA = RAIZ / "data" / "processed" / "chroma"
DIR_TEXTOS = RAIZ / "data" / "processed" / "textos"
CACHE_EMBEDDINGS = RAIZ / "data" / "processed" / "cache_embeddings.sqlite"
COLECCION = "corpus"
HITOS = ("h1", "h2", "h3", "h4", "h5")
LOTE_EMBEDDINGS = 32
TANDA_CACHE = 512  # fragmentos que se calculan antes de guardarlos en la caché
LOTE_CHROMA = 1000


def texto_pasaje(fuente: dict, fragmento: corpus.Fragmento) -> str:
    return corpus.texto_pasaje(fuente, fragmento.texto)


def metadatos(fuente: dict, fragmento: corpus.Fragmento, manifiesto: dict[str, dict]) -> dict:
    # Chroma solo admite valores escalares: los hitos se guardan como texto
    # («h2,h4») y como un indicador booleano por hito para poder filtrar.
    # Las síntesis históricas sin fecha de publicación no llevan «fecha» ni «anio».
    fecha = {"fecha": str(fuente["fecha"]), "anio": int(str(fuente["fecha"])[:4])} if fuente.get("fecha") else {}
    # Artículos de Wikipedia: fecha de la revisión fijada, para saber cómo de actual es cada evidencia
    # (p. ej. al elegir entre dos cifras de un mismo dato, la más reciente).
    if fuente.get("fecha_revision"):
        fecha["fecha_revision"] = str(fuente["fecha_revision"])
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
    """Identifica el contenido exacto indexado (modelo, revisión y fragmentos)."""
    h = hashlib.sha256(f"{MODELO_EMBEDDINGS}@{MODELO_REVISION}".encode())
    for _, fragmentos in documentos:
        for f in fragmentos:
            h.update(f"{f.fragmento_id}\x00{f.ubicacion}\x00{f.texto}\x00".encode())
    return h.hexdigest()


def clave_cache(pasaje: str) -> str:
    return hashlib.sha256(f"{MODELO_EMBEDDINGS}@{MODELO_REVISION}\x00{pasaje}".encode()).hexdigest()


def embeddings(pasajes: list[str]) -> "np.ndarray":
    """Vectores de los pasajes, calculando solo los que no están en la caché.

    La caché guarda cada vector con la clave sha256(modelo + revisión + texto
    exacto del pasaje): un cambio en la extracción o en la fragmentación solo
    recalcula los fragmentos afectados. Se puede borrar sin perder nada.
    """
    import numpy as np

    claves = [clave_cache(p) for p in pasajes]
    CACHE_EMBEDDINGS.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(CACHE_EMBEDDINGS) as cache:
        cache.execute("CREATE TABLE IF NOT EXISTS vectores (clave TEXT PRIMARY KEY, vector BLOB NOT NULL)")
        guardados = {}
        for i in range(0, len(claves), 900):  # límite de parámetros de SQLite
            lote = claves[i:i + 900]
            guardados.update(cache.execute(
                f"SELECT clave, vector FROM vectores WHERE clave IN ({','.join('?' * len(lote))})", lote))
        pendientes = sorted({i for i, c in enumerate(claves) if c not in guardados})
        print(f"Embeddings en caché: {len(pasajes) - len(pendientes)}; por calcular: {len(pendientes)}")
        if pendientes:
            from sentence_transformers import SentenceTransformer

            print(f"Cargando {MODELO_EMBEDDINGS}...")
            modelo = SentenceTransformer(MODELO_EMBEDDINGS, revision=MODELO_REVISION, device="cpu")
            modelo.max_seq_length = MAX_TOKENS
            inicio = time.time()
            # Se calcula y se guarda por tandas: si se interrumpe (Ctrl+C, apagado),
            # lo ya calculado queda en la caché y la siguiente ejecución sigue desde ahí.
            for t in range(0, len(pendientes), TANDA_CACHE):
                tanda = pendientes[t:t + TANDA_CACHE]
                nuevos = modelo.encode([pasajes[i] for i in tanda], batch_size=LOTE_EMBEDDINGS,
                                       normalize_embeddings=True, show_progress_bar=False, convert_to_numpy=True)
                filas = [(claves[i], v.astype(np.float32).tobytes()) for i, v in zip(tanda, nuevos)]
                cache.executemany("INSERT OR REPLACE INTO vectores VALUES (?, ?)", filas)
                cache.commit()
                guardados.update(filas)
                hechos = t + len(tanda)
                transcurrido = time.time() - inicio
                print(f"  {hechos}/{len(pendientes)} embeddings guardados en caché "
                      f"({transcurrido / 60:.0f} min; quedan ~{transcurrido / hechos * (len(pendientes) - hechos) / 60:.0f} min)",
                      flush=True)
            print(f"Calculados {len(pendientes)} embeddings en {time.time() - inicio:.0f} s")
    return np.stack([np.frombuffer(guardados[c], dtype=np.float32) for c in claves])


def indexar(documentos: list[tuple[dict, list[corpus.Fragmento]]]) -> None:
    import chromadb

    manifiesto = leer_manifiesto()
    pares = [(fuente, f) for fuente, fragmentos in documentos for f in fragmentos]
    pasajes = [texto_pasaje(fuente, f) for fuente, f in pares]

    tokens = [n + 2 for n in corpus.contar_tokens(pasajes)]  # + tokens especiales de inicio y fin
    truncados = sum(t > MAX_TOKENS for t in tokens)
    print(f"\nTokens por fragmento: mediana {sorted(tokens)[len(tokens) // 2]}, máximo {max(tokens)}")
    if truncados:
        sys.exit(f"{truncados} fragmentos superan {MAX_TOKENS} tokens y el modelo los truncaría: revisar corpus.py")

    vectores = embeddings(pasajes)

    # Se construye en una colección temporal y solo al final sustituye a la
    # anterior, para que una interrupción no deje la base a medias.
    cliente = chromadb.PersistentClient(path=str(DIR_CHROMA), settings=chromadb.Settings(anonymized_telemetry=False))
    temporal = f"{COLECCION}_construccion"
    if temporal in [c.name for c in cliente.list_collections()]:
        cliente.delete_collection(temporal)
    coleccion = cliente.create_collection(
        name=temporal, configuration={"hnsw": {"space": "cosine"}}, embedding_function=None,
        metadata={"modelo": MODELO_EMBEDDINGS, "revision": MODELO_REVISION, "fragmentos": len(pares),
                  "huella": huella(documentos),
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
