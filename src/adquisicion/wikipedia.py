"""Genera las entradas de los artículos de Wikipedia del registro de fuentes.

Los artículos se eligen a mano en config/wikipedia.yaml, agrupados por hito.
Este script los resuelve con la API de MediaWiki y escribe una entrada por
artículo en config/fuentes_wikipedia.yaml, que src/adquisicion/descargar.py lee
junto a config/fuentes.yaml. No descarga ningún artículo: eso lo hace después
descargar.py, como con el resto de fuentes, de modo que el RAG sigue sin
llamar a ninguna API durante la recuperación.

- Fija la revisión: Wikipedia cambia a diario, así que cada entrada apunta a
  una revisión concreta (oldid) y el hash del manifiesto sigue siendo
  reproducible. Al volver a ejecutar el script se conservan las revisiones ya
  fijadas; --actualizar las mueve todas a la revisión vigente.
- Sigue las redirecciones y descarta las páginas de desambiguación y las que
  no existen (se informa de ellas para corregir la lista).
- Si la lista lo indica (completar_otro_idioma), añade también el artículo
  equivalente en el otro idioma del corpus, con los mismos hitos.
- Se cita el enlace permanente de la revisión (url) y se descarga la respuesta
  JSON de la API para esa revisión (url_descarga, action=parse): el HTML del
  artículo (parse.text) con su título, pageid, revid, secciones y categorías.

Uso (desde la raíz del proyecto):
    python -m src.adquisicion.wikipedia                  # resuelve la lista y escribe el registro
    python -m src.adquisicion.wikipedia --actualizar     # fija todas las revisiones de nuevo
    python -m src.adquisicion.wikipedia --explorar "Categoría:Crisis económicas"
    python -m src.adquisicion.wikipedia --explorar "sovereign debt crisis" --idioma en
Después:
    python -m src.adquisicion.descargar                  # descarga los artículos nuevos
"""

from __future__ import annotations

import argparse
import re
import sys
import time
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote

import requests
import yaml

from src.adquisicion.descargar import CABECERAS, RAIZ, REGISTRO_WIKIPEDIA, REINTENTOS, TIEMPO_ESPERA

LISTA = RAIZ / "config" / "wikipedia.yaml"
HITOS = ("h1", "h2", "h3", "h4", "h5")
IDIOMAS = ("es", "en")
API = "https://{idioma}.wikipedia.org/w/api.php"
LOTE = 50                 # títulos por consulta (límite de la API para clientes sin permisos especiales)
PAUSA = 0.5               # segundos entre consultas, por cortesía con los servidores
ESBOZO = 4000             # bytes de wikitexto: por debajo se avisa de que el artículo es muy corto

EDICION = {"es": "Wikipedia en español", "en": "Wikipedia en inglés"}
AUTOR = {"es": "Colaboradores de Wikipedia", "en": "Wikipedia contributors"}
LICENCIA = "CC BY-SA 4.0 (autoría en el historial del artículo; citar el enlace de la revisión)"
CARPETA = "wikipedia"
# Descarga de una revisión: HTML del artículo y metadatos, sin enlaces de edición ni índice.
PARSE = ("action=parse&format=json&formatversion=2&prop=text|sections|categories|displaytitle"
         "&disableeditsection=1&disabletoc=1&disablelimitreport=1")

# «[es:|en:] Título [h2, h3]»: idioma y hitos adicionales opcionales.
ENTRADA = re.compile(r"^(?:(es|en):)?\s*(.+?)\s*(?:\[([^\]]*)\])?$")

CABECERA_REGISTRO = """\
# GENERADO por src/adquisicion/wikipedia.py a partir de config/wikipedia.yaml: no editar a mano.
# Para añadir o quitar artículos, editar config/wikipedia.yaml y volver a ejecutar el script.
# Cada entrada fija una revisión del artículo (url: enlace permanente que se cita;
# url_descarga: JSON de la API con el artículo de esa revisión, que se guarda en data/raw/wikipedia/).
"""


@dataclass
class Pedido:
    idioma: str
    titulo: str
    hitos: set[str]


@dataclass
class Pagina:
    idioma: str
    titulo: str
    pageid: int
    revid: int
    fecha: str
    bytes: int
    descripcion: str | None
    equivalente: str | None                  # título del artículo en el otro idioma
    hitos: set[str] = field(default_factory=set)
    pedidos: list[str] = field(default_factory=list)
    seccion: str | None = None              # la redirección apunta a una sección del artículo


def otro(idioma: str) -> str:
    return IDIOMAS[1 - IDIOMAS.index(idioma)]


# --- Lista de artículos ------------------------------------------------------

def leer_lista(ruta: Path = LISTA) -> tuple[list[Pedido], bool]:
    datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    defecto = datos.get("idioma_por_defecto", "es")
    pedidos: dict[tuple[str, str], Pedido] = {}
    for grupo, entradas in (datos.get("articulos") or {}).items():
        for texto in entradas or []:
            coincidencia = ENTRADA.match(str(texto).strip())
            if not coincidencia:
                raise ValueError(f"Entrada no válida en '{grupo}': {texto!r}")
            idioma, titulo, extra = coincidencia.groups()
            hitos = set(re.findall(r"h[1-5]", extra or ""))
            if grupo in HITOS:
                hitos.add(grupo)
            elif not hitos:
                raise ValueError(f"{texto!r} (grupo '{grupo}'): indicar sus hitos entre corchetes, p. ej. [h2, h3]")
            clave = (idioma or defecto, titulo)
            if clave in pedidos:
                pedidos[clave].hitos |= hitos
            else:
                pedidos[clave] = Pedido(clave[0], titulo, hitos)
    return list(pedidos.values()), bool(datos.get("completar_otro_idioma", False))


# --- API de MediaWiki -----------------------------------------------------------

def peticion(idioma: str, parametros: dict) -> dict:
    """Una llamada a la API; ante un 429 (demasiadas peticiones) espera lo que pide el servidor."""
    for intento in range(1, REINTENTOS + 1):
        respuesta = requests.get(API.format(idioma=idioma), params=parametros, headers=CABECERAS, timeout=TIEMPO_ESPERA)
        if respuesta.status_code == 429 and intento < REINTENTOS:
            espera = int(respuesta.headers.get("Retry-After", 0) or 0) or 10 * intento
            print(f"    Wikipedia pide esperar ({idioma}, 429): {espera} s...")
            time.sleep(espera)
            continue
        respuesta.raise_for_status()
        datos = respuesta.json()
        if "error" in datos:
            raise RuntimeError(f"API de Wikipedia ({idioma}): {datos['error'].get('info', datos['error'])}")
        time.sleep(PAUSA)
        return datos
    raise AssertionError("inalcanzable")


def consultar(idioma: str, paginar: bool = True, **parametros) -> list[dict]:
    """Respuestas de una consulta (action=query); con paginar, todas las páginas de resultados."""
    parametros |= {"action": "query", "format": "json", "formatversion": 2}
    respuestas = [peticion(idioma, parametros)]
    while paginar and "continue" in respuestas[-1]:
        respuestas.append(peticion(idioma, parametros | respuestas[-1]["continue"]))
    return respuestas


def resolver(idioma: str, titulos: list[str]) -> tuple[dict[str, Pagina], dict[str, str]]:
    """{título pedido: página} y {título pedido: motivo por el que se descarta}."""
    encontrados, descartes = {}, {}
    for inicio in range(0, len(titulos), LOTE):
        lote = titulos[inicio:inicio + LOTE]
        paginas: dict[str, dict] = {}
        renombres: dict[str, tuple[str, str | None]] = {}
        for datos in consultar(idioma, titles="|".join(lote), redirects=1,
                               prop="revisions|pageprops|info|description|langlinks",
                               rvprop="ids|timestamp", ppprop="disambiguation",
                               lllang=otro(idioma), lllimit="max"):
            consulta = datos.get("query", {})
            for cambio in consulta.get("normalized", []) + consulta.get("redirects", []):
                renombres[cambio["from"]] = (cambio["to"], cambio.get("tofragment"))
            for pagina in consulta.get("pages", []):
                # Con paginación, cada respuesta trae una parte de las propiedades de la página.
                previa = paginas.setdefault(pagina["title"], {})
                for clave, valor in pagina.items():
                    if isinstance(valor, list):
                        previa.setdefault(clave, []).extend(valor)
                    else:
                        previa.setdefault(clave, valor)
        for pedido in lote:
            titulo, seccion = pedido, None
            for _ in range(5):  # normalización y redirecciones encadenadas
                if titulo not in renombres:
                    break
                titulo, fragmento = renombres[titulo]
                seccion = fragmento or seccion
            pagina = paginas.get(titulo)
            if pagina is None or pagina.get("missing") or pagina.get("invalid"):
                descartes[pedido] = "no existe"
            elif pagina.get("ns") != 0:
                descartes[pedido] = f"no es un artículo ({titulo})"
            elif "disambiguation" in pagina.get("pageprops", {}):
                descartes[pedido] = f"es una página de desambiguación ({titulo})"
            else:
                revision = pagina["revisions"][0]
                enlaces = pagina.get("langlinks", [])
                encontrados[pedido] = Pagina(
                    idioma=idioma, titulo=pagina["title"], pageid=pagina["pageid"], revid=revision["revid"],
                    fecha=revision["timestamp"][:10], bytes=pagina.get("length", 0),
                    descripcion=pagina.get("description"),
                    equivalente=enlaces[0]["title"] if enlaces else None, seccion=seccion)
    return encontrados, descartes


# --- Registro generado ----------------------------------------------------------

def identificador(idioma: str, titulo: str) -> str:
    ascii_ = unicodedata.normalize("NFKD", titulo).encode("ascii", "ignore").decode()
    return f"{idioma}_" + re.sub(r"[^a-z0-9]+", "_", ascii_.lower()).strip("_")[:70].rstrip("_")


def entrada(pagina: Pagina, id_base: str) -> dict:
    base = f"https://{pagina.idioma}.wikipedia.org/w/index.php"
    titulo_url = quote(pagina.titulo.replace(" ", "_"), safe="")
    descripcion = f"Artículo de Wikipedia: {pagina.descripcion}" if pagina.descripcion else "Artículo de Wikipedia"
    return {
        "id": f"wp_{id_base}",
        "tipo": "documento",
        "titulo": pagina.titulo,
        "autor": AUTOR[pagina.idioma],
        "idioma": pagina.idioma,
        "hitos": sorted(pagina.hitos),
        "institucion": "Wikipedia",
        "conjunto": EDICION[pagina.idioma],
        "descripcion": f"{descripcion} (revisión {pagina.revid}, {pagina.fecha})",
        "url": f"{base}?title={titulo_url}&oldid={pagina.revid}",
        "url_descarga": f"https://{pagina.idioma}.wikipedia.org/w/api.php?{PARSE}&oldid={pagina.revid}",
        "pageid": pagina.pageid,
        "revision": pagina.revid,
        "fecha_revision": pagina.fecha,
        "carpeta": CARPETA,
        "fichero": f"{id_base}.json",
        "formato": "json",
        "licencia": LICENCIA,
    }


def leer_generado(ruta: Path = REGISTRO_WIKIPEDIA) -> dict[tuple[str, int], dict]:
    if not ruta.exists():
        return {}
    fuentes = yaml.safe_load(ruta.read_text(encoding="utf-8")).get("fuentes") or []
    return {(f["idioma"], f["pageid"]): f for f in fuentes}


def escribir_generado(entradas: list[dict], ruta: Path = REGISTRO_WIKIPEDIA) -> None:
    cuerpo = yaml.safe_dump({"fuentes": entradas}, allow_unicode=True, sort_keys=False, width=200,
                            default_flow_style=None)  # listas cortas en una línea: hitos: [h1, h2]
    temporal = ruta.with_suffix(".tmp")
    temporal.write_text(CABECERA_REGISTRO + "\n" + cuerpo, encoding="utf-8")
    temporal.replace(ruta)


# --- Programa -------------------------------------------------------------------

def generar(actualizar: bool) -> int:
    pedidos, completar = leer_lista()
    paginas: dict[tuple[str, int], Pagina] = {}
    descartes: list[str] = []

    def incorporar(lista: list[Pedido]) -> None:
        for idioma in IDIOMAS:
            del_idioma = {p.titulo: p for p in lista if p.idioma == idioma}
            if not del_idioma:
                continue
            encontrados, fallidos = resolver(idioma, list(del_idioma))
            descartes.extend(f"{idioma}: {t} → {motivo}" for t, motivo in fallidos.items())
            for titulo, pagina in encontrados.items():
                actual = paginas.setdefault((idioma, pagina.pageid), pagina)
                actual.hitos |= del_idioma[titulo].hitos
                actual.pedidos.append(titulo)

    print(f"Resolviendo {len(pedidos)} artículos de {LISTA.relative_to(RAIZ)}...")
    incorporar(pedidos)
    if completar:
        presentes = {(p.idioma, p.titulo) for p in paginas.values()}
        equivalentes: dict[tuple[str, str], Pedido] = {}
        for pagina in list(paginas.values()):
            if pagina.equivalente and (otro(pagina.idioma), pagina.equivalente) not in presentes:
                clave = (otro(pagina.idioma), pagina.equivalente)
                equivalentes.setdefault(clave, Pedido(*clave, set())).hitos |= pagina.hitos
        print(f"Añadiendo {len(equivalentes)} artículos equivalentes en el otro idioma...")
        incorporar(list(equivalentes.values()))

    previas = leer_generado()
    entradas, usados, conservadas = [], set(), 0
    for clave, pagina in sorted(paginas.items(), key=lambda kv: (min(kv[1].hitos), kv[1].idioma, kv[1].titulo)):
        previa = previas.get(clave)
        if previa and not actualizar:
            pagina.revid, pagina.fecha = previa["revision"], previa["fecha_revision"]
            conservadas += 1
        id_base = previa["id"].removeprefix("wp_") if previa else identificador(pagina.idioma, pagina.titulo)
        if id_base in usados:
            id_base = f"{id_base}_{pagina.pageid}"
        usados.add(id_base)
        entradas.append(entrada(pagina, id_base))
    escribir_generado(entradas)

    quitadas = [f["id"] for c, f in previas.items() if c not in paginas]
    print(f"\n{len(entradas)} artículos en {REGISTRO_WIKIPEDIA.relative_to(RAIZ)} "
          f"({conservadas} con la revisión ya fijada, {len(entradas) - conservadas} fijadas ahora).")
    for idioma in IDIOMAS:
        cuenta = {h: sum(1 for e in entradas if e["idioma"] == idioma and h in e["hitos"]) for h in HITOS}
        print(f"  {idioma}: " + ", ".join(f"{h} {n}" for h, n in cuenta.items()))
    avisos = [
        *(f"descartado   {d}" for d in descartes),
        *(f"duplicado    {p.idioma}: {' = '.join(p.pedidos)} (misma página: {p.titulo})"
          for p in paginas.values() if len(p.pedidos) > 1),
        *(f"sección      {p.idioma}: {p.pedidos[0]} → {p.titulo}#{p.seccion} (se toma el artículo entero)"
          for p in paginas.values() if p.seccion),
        *(f"muy corto    {p.idioma}: {p.titulo} ({p.bytes} bytes)" for p in paginas.values() if p.bytes < ESBOZO),
        *(f"ya no está   {i} (sigue en data/raw/{CARPETA}/ si se descargó)" for i in quitadas),
    ]
    if avisos:
        print("\nRevisar:\n  " + "\n  ".join(avisos))
    print("\nSiguiente paso: python -m src.adquisicion.descargar")
    return 0


def explorar(texto: str, idioma: str) -> int:
    """Lista artículos candidatos (de una categoría o de una búsqueda) que aún no están en la lista."""
    pedidos, _ = leer_lista()
    en_lista = {p.titulo for p in pedidos if p.idioma == idioma}
    en_lista |= {f["titulo"] for f in leer_generado().values() if f["idioma"] == idioma}
    if re.match(r"(Categoría|Category):", texto):
        subcategorias, articulos = [], []
        for datos in consultar(idioma, list="categorymembers", cmtitle=texto, cmtype="page|subcat", cmlimit="max"):
            for miembro in datos["query"]["categorymembers"]:
                (subcategorias if miembro["ns"] == 14 else articulos).append(miembro["title"])
        if subcategorias:
            print("Subcategorías:\n  " + "\n  ".join(subcategorias))
    else:
        datos = consultar(idioma, paginar=False, list="search", srsearch=texto, srnamespace=0, srlimit=50)[0]
        articulos = [r["title"] for r in datos["query"]["search"]]
    print("Artículos (✓ = ya en la lista):")
    for titulo in articulos:
        print(f"  {'✓' if titulo in en_lista else ' '} {titulo}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Genera config/fuentes_wikipedia.yaml a partir de config/wikipedia.yaml.")
    parser.add_argument("--actualizar", action="store_true", help="fijar todos los artículos en su revisión actual")
    parser.add_argument("--explorar", metavar="TEXTO", help="buscar candidatos: «Categoría:…» o texto libre")
    parser.add_argument("--idioma", choices=IDIOMAS, default="es", help="idioma para --explorar (por defecto es)")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    return explorar(args.explorar, args.idioma) if args.explorar else generar(args.actualizar)


if __name__ == "__main__":
    sys.exit(main())
