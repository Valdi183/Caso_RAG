"""Inventario de fuentes para la documentación, generado a partir de data/raw/manifiesto.csv.

    python -m src.adquisicion.inventario      # → docs/inventario_fuentes.md

Una fila por fichero de datos y por documento primario (institución, contenido, formato, URL,
fecha de descarga y licencia), y los artículos de Wikipedia agrupados por hito.
"""
import csv
from collections import Counter
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[2]
MANIFIESTO = RAIZ / "data" / "raw" / "manifiesto.csv"
SALIDA = RAIZ / "docs" / "inventario_fuentes.md"
HITOS = {
    "h1": "Patrón oro, Primera Guerra Mundial y entreguerras",
    "h2": "Gran Depresión, Bretton Woods y posguerra",
    "h3": "Crisis del petróleo, estanflación y deuda latinoamericana",
    "h4": "Globalización, integración europea y euro",
    "h5": "Crisis de 2008, deuda europea, COVID-19 y pospandemia",
}


def celda(texto: str) -> str:
    return (texto or "").replace("|", "/").replace("\n", " ").strip()


def formato(fichero: str) -> str:
    return Path(fichero).suffix.lstrip(".").upper() or "—"


def main() -> None:
    filas = list(csv.DictReader(open(MANIFIESTO, encoding="utf-8")))
    wikipedia = yaml.safe_load(open(RAIZ / "config" / "fuentes_wikipedia.yaml", encoding="utf-8"))
    wikipedia = wikipedia["fuentes"] if isinstance(wikipedia, dict) else wikipedia
    # Los documentos se reconocen por su tipo en fuentes.yaml (algunos están en restringido/)
    registro = yaml.safe_load(open(RAIZ / "config" / "fuentes.yaml", encoding="utf-8"))["fuentes"]
    ids_documentos = {f["id"] for f in registro if f.get("tipo") == "documento"}
    articulos = [f for f in filas if f["fichero"].startswith("wikipedia/")]
    documentos = [f for f in filas if f["id"] in ids_documentos]
    datos = [f for f in filas if f not in articulos and f not in documentos]

    lineas = [
        "# Inventario de fuentes",
        "",
        "Generado por `python -m src.adquisicion.inventario` a partir de "
        "[data/raw/manifiesto.csv](../data/raw/manifiesto.csv), que guarda además el tamaño y el hash "
        "SHA-256 de cada fichero. Todo se descarga **una vez, antes de usar el asistente**; la recuperación "
        "trabaja solo con estas copias locales.",
        "",
        f"**Resumen:** {len(datos)} ficheros de datos estadísticos, {len(documentos)} documentos primarios y "
        f"{len(articulos)} artículos de Wikipedia en español.",
        "",
        "Los ficheros marcados como no redistribuibles se guardan en `data/raw/restringido/` (excluida de git) "
        "y se obtienen con `python -m src.adquisicion.descargar`; el hash del manifiesto garantiza que son idénticos.",
        "",
        "## Datos estadísticos (SQLite)",
        "",
        "| Institución | Conjunto | Contenido | Formato | Descarga | Licencia | Redistribuible |",
        "|---|---|---|---|---|---|---|",
    ]
    for f in sorted(datos, key=lambda f: (f["institucion"], f["id"])):
        lineas.append(f"| {celda(f['institucion'])} | {celda(f['conjunto'])} | [{celda(f['descripcion'])}]({f['url']}) | "
                      f"{formato(f['fichero'])} | {f['fecha_descarga'][:10]} | {celda(f['licencia'])} | {f['redistribuible']} |")

    lineas += ["", "## Documentos primarios (Chroma)", "",
               "| Institución | Documento | Formato | Descarga | Licencia | Redistribuible |", "|---|---|---|---|---|---|"]
    for f in sorted(documentos, key=lambda f: (f["institucion"], f["id"])):
        lineas.append(f"| {celda(f['institucion'])} | [{celda(f['descripcion'])}]({f['url']}) | "
                      f"{formato(f['fichero'])} | {f['fecha_descarga'][:10]} | {celda(f['licencia'])} | {f['redistribuible']} |")

    por_hito = Counter(h for w in wikipedia for h in (w.get("hitos") or []))
    lineas += ["", "## Artículos de Wikipedia en español (Chroma)", "",
               f"{len(articulos)} artículos con la revisión fijada (se cita su enlace permanente). La lista completa, "
               "con título, revisión y hitos, está en [config/fuentes_wikipedia.yaml](../config/fuentes_wikipedia.yaml); "
               "se eligen a mano en [config/wikipedia.yaml](../config/wikipedia.yaml). Licencia CC BY-SA 4.0. "
               "Un artículo puede cubrir varios hitos.", "",
               "| Hito del anexo 2 | Artículos |", "|---|---|"]
    for clave, nombre in HITOS.items():
        lineas.append(f"| {nombre} | {por_hito.get(clave, 0)} |")

    SALIDA.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print(f"Inventario: {SALIDA} ({len(datos)} datos, {len(documentos)} documentos, {len(articulos)} artículos)")


if __name__ == "__main__":
    main()
