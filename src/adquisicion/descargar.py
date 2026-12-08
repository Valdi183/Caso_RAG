"""Descarga las fuentes declaradas en config/fuentes.yaml (y en config/fuentes_wikipedia.yaml,
generado por src/adquisicion/wikipedia.py) y registra su procedencia.

Se ejecuta una sola vez, antes de usar la aplicación: el RAG trabaja después
únicamente con los ficheros locales de data/raw/. Por cada fichero se anota en
data/raw/manifiesto.csv la URL de origen, la fecha de descarga, el tamaño y
el hash SHA-256, de modo que cualquier cifra pueda rastrearse hasta su origen.

Uso (desde la raíz del proyecto):
    python -m src.adquisicion.descargar                  # descarga lo que falte
    python -m src.adquisicion.descargar --solo es_pib    # solo esas fuentes
    python -m src.adquisicion.descargar --forzar         # vuelve a descargar todo
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
import yaml

RAIZ = Path(__file__).resolve().parents[2]
REGISTRO = RAIZ / "config" / "fuentes.yaml"
# Entradas de los artículos de Wikipedia, generadas por src/adquisicion/wikipedia.py.
REGISTRO_WIKIPEDIA = RAIZ / "config" / "fuentes_wikipedia.yaml"
DIR_RAW = RAIZ / "data" / "raw"
MANIFIESTO = DIR_RAW / "manifiesto.csv"

CAMPOS_MANIFIESTO = [
    "id", "institucion", "conjunto", "descripcion", "url", "fichero",
    "fecha_descarga", "bytes", "sha256", "tipo_contenido", "licencia", "redistribuible",
]
CAMPOS_OBLIGATORIOS = ["id", "institucion", "descripcion", "url", "carpeta", "fichero", "licencia"]
CAMPOS_DESCRIPTIVOS = ("institucion", "conjunto", "descripcion", "licencia")

# Las fuentes que no se pueden redistribuir se guardan aquí, carpeta excluida de git.
CARPETA_RESTRINGIDA = "restringido"

CABECERAS = {"User-Agent": "Caso-RAG-descargas/1.0"}
TIEMPO_ESPERA = 120
REINTENTOS = 3
PAUSA_ENTRE_DESCARGAS = 1  # segundos, por cortesía con los servidores


def leer_registro(rutas: tuple[Path, ...] = (REGISTRO, REGISTRO_WIKIPEDIA)) -> list[dict]:
    """Fuentes de todos los registros; los que no existen se omiten (salvo el principal)."""
    fuentes = []
    for ruta in rutas:
        if ruta != REGISTRO and not ruta.exists():
            continue
        fuentes += yaml.safe_load(ruta.read_text(encoding="utf-8"))["fuentes"] or []
    ids = set()
    for fuente in fuentes:
        faltan = [c for c in CAMPOS_OBLIGATORIOS if not fuente.get(c)]
        if faltan:
            raise ValueError(f"Fuente {fuente.get('id', '?')}: faltan campos {faltan}")
        if fuente["id"] in ids:
            raise ValueError(f"Identificador duplicado en el registro: {fuente['id']}")
        ids.add(fuente["id"])
        restringida = fuente["carpeta"].split("/")[0] == CARPETA_RESTRINGIDA
        if es_redistribuible(fuente) == restringida:
            raise ValueError(f"Fuente {fuente['id']}: las fuentes con redistribuible: false deben ir "
                             f"(solo ellas) en la carpeta '{CARPETA_RESTRINGIDA}/', que git ignora")
    return fuentes


def es_redistribuible(fuente: dict) -> bool:
    return fuente.get("redistribuible", True) is not False


def leer_manifiesto() -> dict[str, dict]:
    if not MANIFIESTO.exists():
        return {}
    with MANIFIESTO.open(encoding="utf-8", newline="") as f:
        return {fila["id"]: fila for fila in csv.DictReader(f)}


def escribir_manifiesto(filas: dict[str, dict]) -> None:
    MANIFIESTO.parent.mkdir(parents=True, exist_ok=True)
    with MANIFIESTO.open("w", encoding="utf-8", newline="") as f:
        escritor = csv.DictWriter(f, fieldnames=CAMPOS_MANIFIESTO, restval="")
        escritor.writeheader()
        for id_ in sorted(filas):
            escritor.writerow(filas[id_])


def descargar(url: str) -> requests.Response:
    for intento in range(1, REINTENTOS + 1):
        try:
            respuesta = requests.get(url, headers=CABECERAS, timeout=TIEMPO_ESPERA)
            if respuesta.status_code == 429 and intento < REINTENTOS:
                # Demasiadas peticiones: se espera lo que indique el servidor antes de reintentar.
                espera = int(respuesta.headers.get("Retry-After", "0") or 0) or 10 * intento
                print(f"    el servidor pide esperar (429): {espera} s...")
                time.sleep(espera)
                continue
            respuesta.raise_for_status()
            if not respuesta.content:
                raise ValueError("respuesta vacía")
            return respuesta
        except (requests.RequestException, ValueError) as error:
            if intento == REINTENTOS:
                raise
            print(f"    intento {intento} fallido ({error}); reintentando...")
            time.sleep(2 * intento)
    raise AssertionError("inalcanzable")


def procesar(fuente: dict, manifiesto: dict[str, dict], forzar: bool) -> str:
    destino = DIR_RAW / fuente["carpeta"] / fuente["fichero"]
    relativo = destino.relative_to(DIR_RAW).as_posix()

    origen = fuente.get("url_descarga") or fuente["url"]
    previo = manifiesto.get(fuente["id"])
    if not forzar and destino.exists() and previo and previo["url"] == origen:
        # Mismo origen: se conserva la descarga original y se refrescan solo los textos descriptivos.
        previo.update({c: fuente.get(c, "") for c in CAMPOS_DESCRIPTIVOS})
        previo["redistribuible"] = "sí" if es_redistribuible(fuente) else "no"
        return "existente"

    respuesta = descargar(origen)
    tipo = respuesta.headers.get("Content-Type", "")
    if "html" in tipo and fuente.get("formato") != "html":
        raise ValueError(f"se esperaba un fichero de datos y se recibió {tipo}")
    if fuente.get("formato") == "pdf" and not respuesta.content.startswith(b"%PDF"):
        raise ValueError(f"se esperaba un PDF y se recibió {tipo}")
    if fuente.get("formato") == "txt":
        try:
            respuesta.content.decode("utf-8")
        except UnicodeDecodeError:
            raise ValueError(f"se esperaba texto UTF-8 y se recibió {tipo}") from None
    if fuente.get("formato") == "json":
        try:
            datos = json.loads(respuesta.content)
        except ValueError:
            raise ValueError(f"se esperaba un JSON y se recibió {tipo}") from None
        if isinstance(datos, dict) and "error" in datos:  # las APIs de MediaWiki responden 200 con el error
            raise ValueError(f"la API devolvió un error: {datos['error']}")

    destino.parent.mkdir(parents=True, exist_ok=True)
    temporal = destino.with_suffix(destino.suffix + ".part")
    temporal.write_bytes(respuesta.content)
    temporal.replace(destino)

    manifiesto[fuente["id"]] = {
        "id": fuente["id"],
        "institucion": fuente["institucion"],
        "conjunto": fuente.get("conjunto", ""),
        "descripcion": fuente["descripcion"],
        "url": origen,
        "fichero": relativo,
        "fecha_descarga": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "bytes": len(respuesta.content),
        "sha256": hashlib.sha256(respuesta.content).hexdigest(),
        "tipo_contenido": tipo,
        "licencia": fuente["licencia"],
        "redistribuible": "sí" if es_redistribuible(fuente) else "no",
    }
    time.sleep(PAUSA_ENTRE_DESCARGAS)
    return "descargado"


def main() -> int:
    parser = argparse.ArgumentParser(description="Descarga las fuentes del registro y actualiza el manifiesto.")
    parser.add_argument("--solo", nargs="+", metavar="ID", help="descargar solo estos identificadores")
    parser.add_argument("--forzar", action="store_true", help="volver a descargar aunque el fichero exista")
    args = parser.parse_args()

    fuentes = leer_registro()
    if args.solo:
        desconocidos = set(args.solo) - {f["id"] for f in fuentes}
        if desconocidos:
            parser.error(f"identificadores no registrados: {', '.join(sorted(desconocidos))}")
        fuentes = [f for f in fuentes if f["id"] in args.solo]

    manifiesto = leer_manifiesto()
    errores = 0
    for fuente in fuentes:
        try:
            estado = procesar(fuente, manifiesto, args.forzar)
            print(f"[{estado:>10}] {fuente['id']}")
        except Exception as error:  # se informa y se continúa con el resto
            errores += 1
            print(f"[     ERROR] {fuente['id']}: {error}", file=sys.stderr)
        escribir_manifiesto(manifiesto)  # se guarda tras cada fuente

    print(f"\n{len(fuentes) - errores} correctas, {errores} con error. Manifiesto: {MANIFIESTO.relative_to(RAIZ)}")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
