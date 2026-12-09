"""Recupera los fragmentos del corpus más parecidos a una pregunta.

Trabaja solo con ficheros locales: la base vectorial de data/processed/chroma
y el modelo de embeddings ya descargado durante la indexación. Se fuerza el
modo sin conexión de Hugging Face para que la recuperación no haga ninguna
llamada a la red, como exige el caso.

Uso (desde la raíz del proyecto):
    python -m src.indexacion.buscar "¿Por qué abandonó Nixon la convertibilidad del dólar en oro?"
    python -m src.indexacion.buscar "inflación y salarios" --hito h3 --idioma es -k 8
"""

from __future__ import annotations

import argparse
import os
from functools import lru_cache

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

from src.indexacion.indexar import (  # noqa: E402
    COLECCION, DIR_CHROMA, HITOS, MAX_TOKENS, MODELO_EMBEDDINGS, MODELO_REVISION,
)

IDIOMAS = ("es",)      # idiomas del corpus (solo español)
RRF_K = 60              # constante habitual de la fusión por rangos recíprocos


@lru_cache(maxsize=1)
def modelo():
    from sentence_transformers import SentenceTransformer

    m = SentenceTransformer(MODELO_EMBEDDINGS, revision=MODELO_REVISION, device="cpu")
    m.max_seq_length = MAX_TOKENS
    return m


@lru_cache(maxsize=1)
def coleccion():
    import chromadb

    if not DIR_CHROMA.exists():
        raise FileNotFoundError("Falta la base vectorial: ejecutar python -m src.indexacion.indexar")
    cliente = chromadb.PersistentClient(path=str(DIR_CHROMA), settings=chromadb.Settings(anonymized_telemetry=False))
    c = cliente.get_collection(COLECCION)
    construida_con = (c.metadata.get("modelo"), c.metadata.get("revision"))
    if construida_con != (MODELO_EMBEDDINGS, MODELO_REVISION):
        raise RuntimeError(f"La base se construyó con {construida_con}, no con {MODELO_EMBEDDINGS}@{MODELO_REVISION}: "
                           "reindexar con python -m src.indexacion.indexar")
    return c


def con_coleccion(operacion):
    """Ejecuta operacion(coleccion) y, si la colección ya no existe, la vuelve a abrir y repite.

    La reindexación sustituye la colección por una nueva (con otro identificador): un proceso
    que la tenía abierta, como el servidor de la demo, fallaría con «Collection [...] does not
    exist» hasta reiniciarse.
    """
    try:
        return operacion(coleccion())
    except Exception as e:  # chromadb.errors.NotFoundError (la clase cambia entre versiones)
        if "does not exist" not in str(e):
            raise
        coleccion.cache_clear()
        return operacion(coleccion())


def filtro(hitos: list[str] | None = None, idioma: str | None = None,
           fuentes: list[str] | None = None) -> dict | None:
    condiciones = []
    if hitos:
        desconocidos = set(hitos) - set(HITOS)
        if desconocidos:
            raise ValueError(f"Hitos desconocidos: {sorted(desconocidos)}")
        por_hito = [{h: True} for h in hitos]
        condiciones.append(por_hito[0] if len(por_hito) == 1 else {"$or": por_hito})
    if idioma:
        condiciones.append({"idioma": idioma})
    if fuentes:
        condiciones.append({"fuente_id": {"$in": list(fuentes)}})
    if not condiciones:
        return None
    return condiciones[0] if len(condiciones) == 1 else {"$and": condiciones}


def buscar(consulta: str, k: int = 5, hitos: list[str] | None = None, idioma: str | None = None,
           fuentes: list[str] | None = None) -> list[dict]:
    """Devuelve los k fragmentos más relevantes con su texto, similitud (coseno) y procedencia.

    Si el corpus tuviera varios idiomas, sin filtro de idioma se buscaría por
    separado en cada uno y las listas se combinarían por posición (fusión por
    rangos recíprocos): el modelo puntúa más alto cualquier texto del idioma
    de la pregunta, así que las similitudes no son comparables entre idiomas.
    Con el corpus solo en español es una única búsqueda.
    """
    vector = modelo().encode([f"query: {consulta}"], normalize_embeddings=True, convert_to_numpy=True)
    idiomas = [idioma] if idioma else list(IDIOMAS)
    listas = [consultar(vector, k, filtro(hitos, i, fuentes)) for i in idiomas]
    return listas[0][:k] if len(listas) == 1 else fusionar(listas, k)


def consultar(vector, k: int, where: dict | None) -> list[dict]:
    resultado = con_coleccion(lambda c: c.query(query_embeddings=vector, n_results=k, where=where,
                                                include=["documents", "metadatas", "distances"]))
    return [
        {"fragmento_id": id_, "similitud": round(1 - distancia, 4), "texto": texto, **meta}
        for id_, texto, meta, distancia in zip(resultado["ids"][0], resultado["documents"][0],
                                              resultado["metadatas"][0], resultado["distances"][0])
    ]


def fusionar(listas: list[list[dict]], k: int) -> list[dict]:
    """Fusión por rangos recíprocos: cada resultado suma 1 / (RRF_K + posición) en cada lista.

    Con una lista por idioma equivale a intercalarlas (el 1.º de cada idioma,
    después el 2.º...); a igual posición, primero el de mayor similitud.
    Sirve también para combinar varias consultas (p. ej. subpreguntas).
    """
    puntos: dict[str, float] = {}
    resultados: dict[str, dict] = {}
    for lista in listas:
        for posicion, r in enumerate(lista, 1):
            puntos[r["fragmento_id"]] = puntos.get(r["fragmento_id"], 0) + 1 / (RRF_K + posicion)
            resultados[r["fragmento_id"]] = r
    orden = sorted(puntos, key=lambda id_: (-puntos[id_], -resultados[id_]["similitud"]))
    return [{**resultados[id_], "rrf": round(puntos[id_], 5)} for id_ in orden[:k]]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("consulta")
    parser.add_argument("-k", type=int, default=5)
    parser.add_argument("--hito", action="append", choices=HITOS, help="restringe a uno o varios hitos")
    parser.add_argument("--idioma", choices=IDIOMAS)
    args = parser.parse_args()
    for i, r in enumerate(buscar(args.consulta, args.k, args.hito, args.idioma), 1):
        print(f"\n[{i}] {r['similitud']:.3f} · {r['referencia']} · {r['ubicacion']} "
              f"· {r['idioma']} · {r['hitos']}\n    {r['url']}\n    {r['texto'][:400].replace(chr(10), ' ')}…")


if __name__ == "__main__":
    main()
