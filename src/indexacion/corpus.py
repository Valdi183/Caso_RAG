"""Extrae el texto de los documentos del corpus y lo divide en fragmentos trazables.

Cada documento declarado en config/fuentes.yaml (tipo: documento) se convierte
en una secuencia de "unidades" (oraciones) que conservan su procedencia
(página del PDF o párrafo del texto extraído) y se agrupan en fragmentos de
tamaño adecuado para el modelo de embeddings:

- PDF: texto de cada página con PyMuPDF, quitando cabeceras y pies repetidos,
  líneas de índice ("Capítulo 3 ....... 45") y guiones de corte de línea, y
  reparando las ligaduras tipográficas partidas ("fi nancial"). Si una página
  sale ilegible (codificación de la tipografía rota), se prueba con pypdf; si
  tampoco es legible, se descarta y se informa.
- HTML: contenido principal con trafilatura (sin menús, pies ni avisos).
- JSON (artículos de Wikipedia, respuesta de la API action=parse): el HTML del
  artículo que trae el JSON, al que se quitan antes las fichas, tablas,
  imágenes, llamadas a notas, cajas de navegación y las secciones finales
  (Referencias, Véase también, Enlaces externos...); después, como un HTML.
- TXT: textos de Wikisource (leyes, tratados, declaraciones oficiales) en el
  wikitexto de una revisión fijada, al que se quitan plantillas, notas y
  marcado (limpiar_wikitexto); en otros TXT, el texto entre las marcas de
  inicio y fin de Project Gutenberg si las hay.

Los tamaños se miden en tokens del propio modelo de embeddings, no en
caracteres: un texto con muchas cifras o siglas tiene muchos más tokens por
carácter que la prosa, y lo que supera el límite del modelo se perdería. Los
fragmentos se cortan preferentemente al final de un párrafo; si un párrafo es
demasiado largo se corta entre oraciones y el fragmento siguiente repite las
últimas oraciones (solapamiento) para no perder el contexto.
"""

from __future__ import annotations

import html
import json
import re
from collections import Counter
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from src.adquisicion.descargar import DIR_RAW, leer_registro

MODELO_EMBEDDINGS = "intfloat/multilingual-e5-base"
# Revisión exacta del modelo en Hugging Face: si publicaran una nueva, los
# vectores cambiarían y la base dejaría de ser reproducible.
MODELO_REVISION = "d128750597153bb5987e10b1c3493a34e5a4502a"
MAX_TOKENS = 512        # longitud máxima de entrada del modelo (incluye los tokens especiales)
OBJETIVO_TOKENS = 250   # a partir de aquí se cierra el fragmento al acabar un párrafo
SOLAPE_TOKENS = 50      # oraciones repetidas cuando el corte cae dentro de un párrafo
MINIMO_TOKENS = 50      # un resto final más corto se une al fragmento anterior
MARGEN_TOKENS = 8       # la suma de tokens por oración puede diferir en alguno del texto unido

PROPORCION_LETRAS = 0.4  # por debajo, el fragmento es una tabla de cifras y se descarta
# Legibilidad = proporción de palabras funcionales (the, of, de, la...). La prosa
# normal está entre 0,2 y 0,5; el texto con la codificación rota, por debajo de 0,03.
LEGIBILIDAD_DUDOSA = 0.10    # por debajo se prueba otro extractor
LEGIBILIDAD_MINIMA = 0.03    # por debajo el texto se descarta
PALABRAS_PARA_JUZGAR = 40    # con menos palabras la medida no es fiable y no se aplica

PALABRAS_FUNCIONALES = frozenset("""
the of and to in a is that for it as was with by on are be this which or from at an not have has
were but their its they these been more than also had would will
de la que el en y a los del se las por un para con no una su al lo como más pero sus le ya o este
porque esta entre cuando muy sin sobre también hasta hay donde desde todo durante todos les ni
contra otros ese eso ante ellos e esto antes algunos unos otro otras otra tanto esa estos mucho
nada muchos cual poco estas algunas algo es son fue ha han
""".split())

# Fin de oración: signo final, comillas o paréntesis de cierre opcionales y un
# espacio seguido de mayúscula o cifra. Se corta en el espacio (grupo 1), de modo
# que las oraciones unidas con un espacio reproducen el párrafo exacto.
FIN_ORACION = re.compile(r"[.!?…:;][\"'»”)\]]*(\s+)(?=[\"'«“(¿¡]?[A-ZÁÉÍÓÚÑÜ0-9])")
LINEA_INDICE = re.compile(r"(\.\s?){4,}\s*\d+\s*$|…{2,}")
LINEA_NUMERICA = re.compile(r"[\d\s.,%–-]+")
# Ligadura tipográfica (fi, fl, ff, ffi, ffl, Th) seguida de un espacio espurio.
LIGADURA = re.compile(r"\b(\w*(?:ffi|ffl|fi|fl|ff|Th)) ([a-záéíóúñü]\w*)")
PALABRA = re.compile(r"[^\W\d_]+")


@dataclass(frozen=True)
class Unidad:
    texto: str
    posicion: int          # página del PDF o número de párrafo del texto extraído
    fin_parrafo: bool
    tokens: int


@dataclass(frozen=True)
class Fragmento:
    fragmento_id: str
    fuente_id: str
    orden: int
    texto: str
    ubicacion: str
    desde: int
    hasta: int


@dataclass
class Extraccion:
    bloques: list[list[str]]                 # páginas (PDF) o párrafos (HTML, TXT), cada uno con sus párrafos
    paginas_pypdf: list[int] = field(default_factory=list)       # leídas con pypdf por ser ilegibles con PyMuPDF
    paginas_descartadas: list[int] = field(default_factory=list)  # ilegibles con ambos extractores


def documentos(registro: list[dict] | None = None) -> list[dict]:
    return [f for f in (registro or leer_registro()) if f.get("tipo") == "documento"]


def ruta_documento(fuente: dict) -> Path:
    return DIR_RAW / fuente["carpeta"] / fuente["fichero"]


def autor(fuente: dict) -> str:
    return fuente.get("autor") or fuente["institucion"]


def referencia(fuente: dict) -> str:
    """«Título (autor, fecha)». Las síntesis históricas sin fecha de publicación la omiten."""
    datos = ", ".join(str(d) for d in (autor(fuente), fuente.get("fecha")) if d)
    return f"{fuente['titulo']} ({datos})"


def texto_pasaje(fuente: dict, texto: str) -> str:
    """Texto que se convierte en vector: el modelo e5 exige el prefijo «passage: ».

    Se antepone el título, el autor y la fecha del documento para que el
    fragmento conserve su contexto (un párrafo suelto de un informe no dice
    de qué año ni de qué institución es).
    """
    return f"passage: {referencia(fuente)}. {texto}"


def legibilidad(texto: str) -> tuple[float, int]:
    """Proporción de palabras funcionales y número de palabras (separadas por espacios).

    Se separa por espacios y no por cualquier signo porque el texto con la
    codificación rota a veces sustituye los espacios por otro carácter
    ("ristory2of2the2iighties"), y así no cuenta como legible.
    """
    palabras = [p.strip(".,;:()[]«»“”\"'¿?¡!").lower() for p in texto.split()]
    palabras = [p for p in palabras if p and not LINEA_NUMERICA.fullmatch(p)]
    if not palabras:
        return 0.0, 0
    return sum(p in PALABRAS_FUNCIONALES for p in palabras) / len(palabras), len(palabras)


def ilegible(texto: str, umbral: float = LEGIBILIDAD_MINIMA) -> bool:
    proporcion, palabras = legibilidad(texto)
    return palabras >= PALABRAS_PARA_JUZGAR and proporcion < umbral


# --- Tokens -----------------------------------------------------------------

@lru_cache(maxsize=1)
def tokenizador():
    from transformers import AutoTokenizer

    return AutoTokenizer.from_pretrained(MODELO_EMBEDDINGS, revision=MODELO_REVISION)


def contar_tokens(textos: list[str]) -> list[int]:
    """Tokens de cada texto, sin los especiales de inicio y fin."""
    if not textos:
        return []
    return [len(ids) for ids in tokenizador()(textos, add_special_tokens=False)["input_ids"]]


def presupuesto(fuente: dict) -> int:
    """Tokens disponibles para el texto del fragmento tras la cabecera y los especiales."""
    return MAX_TOKENS - 2 - contar_tokens([texto_pasaje(fuente, "")])[0] - MARGEN_TOKENS


# --- Extracción --------------------------------------------------------------

def extraer(fuente: dict) -> Extraccion:
    """Texto del documento por bloques (páginas o párrafos), ya limpio y reparado."""
    extraccion = extraer_bruto(fuente)
    if fuente["formato"] == "pdf":
        vocabulario = vocabulario_corpus()
        extraccion = Extraccion([[reparar_ligaduras(p, vocabulario) for p in b] for b in extraccion.bloques],
                                extraccion.paginas_pypdf, extraccion.paginas_descartadas)
    return extraccion


_extracciones: dict[str, Extraccion] = {}


def extraer_bruto(fuente: dict) -> Extraccion:
    if fuente["id"] not in _extracciones:
        ruta = ruta_documento(fuente)
        match fuente["formato"]:
            case "pdf":
                _extracciones[fuente["id"]] = paginas_pdf(ruta)
            case "html":
                _extracciones[fuente["id"]] = Extraccion([[p] for p in parrafos_html(ruta.read_bytes(), ruta.name)])
            case "json":
                _extracciones[fuente["id"]] = Extraccion([[p] for p in parrafos_wikipedia(ruta)])
            case "txt":
                wikitexto = fuente.get("marcado") == "wikitexto"
                _extracciones[fuente["id"]] = Extraccion([[p] for p in parrafos_txt(ruta, wikitexto)])
            case _:
                raise ValueError(f"{fuente['id']}: formato no soportado {fuente['formato']}")
    return _extracciones[fuente["id"]]


def paginas_pdf(ruta: Path) -> Extraccion:
    """Párrafos de cada página, sin cabeceras ni pies repetidos.

    Se usa PyMuPDF porque pypdf pierde los espacios entre palabras en algunos
    PDF (p. ej. EMU@10 de la Comisión Europea). Pero PyMuPDF interpreta mal la
    codificación de la tipografía de otros (el informe de la FDIC: "History of
    the Eighties" sale como "ristory2of2the2iighties"): en las páginas con
    legibilidad dudosa se prueba pypdf y se queda el texto más legible.
    """
    import pymupdf
    from pypdf import PdfReader

    with pymupdf.open(ruta) as pdf:
        paginas = [[b[4].translate(CARACTERES_PRIVADOS) for b in p.get_text("blocks") if b[6] == 0] for p in pdf]
    lector = None
    alternativas: dict[int, list[str]] = {}  # página → líneas de pypdf
    for n, bloques in enumerate(paginas):
        proporcion, palabras = legibilidad(" ".join(bloques))
        if palabras >= PALABRAS_PARA_JUZGAR and proporcion < LEGIBILIDAD_DUDOSA:
            lector = lector or PdfReader(ruta)
            texto = (lector.pages[n].extract_text() or "").translate(CARACTERES_PRIVADOS)
            if legibilidad(texto)[0] > proporcion:
                alternativas[n] = texto.splitlines()

    firma = lambda texto: re.sub(r"\d+", "#", normalizar(texto).lower())  # noqa: E731
    repetidos = repeticiones([[firma(b) for b in bs] for n, bs in enumerate(paginas) if n not in alternativas])
    repetidas = repeticiones([[firma(l) for l in ls] for ls in alternativas.values()])

    resultado = Extraccion([], paginas_pypdf=[n + 1 for n in sorted(alternativas)])
    for n, bloques in enumerate(paginas):
        if n in alternativas:
            lineas = [l for l in alternativas[n] if firma(l) not in repetidas and linea_util(l)]
            parrafos = parrafos_por_lineas(lineas)
        else:
            parrafos = []
            for bloque in bloques:
                if firma(bloque) not in repetidos:
                    if parrafo := unir_lineas([l for l in bloque.splitlines() if linea_util(l)]):
                        parrafos.append(parrafo)
        if ilegible(" ".join(parrafos)):
            resultado.paginas_descartadas.append(n + 1)
            parrafos = []  # la página se conserva vacía para no alterar la numeración
        resultado.bloques.append(parrafos)
    return resultado


def repeticiones(paginas: list[list[str]]) -> set[str]:
    """Textos que aparecen en muchas páginas: cabeceras y pies."""
    if len(paginas) < 8:
        return set()
    apariciones = Counter(f for firmas in paginas for f in set(firmas) if f)
    return {f for f, n in apariciones.items() if n >= max(4, 0.25 * len(paginas))}


def linea_util(linea: str) -> bool:
    linea = linea.strip()
    return bool(linea) and not LINEA_INDICE.search(linea) and not LINEA_NUMERICA.fullmatch(linea)


def unir_lineas(lineas: list[str]) -> str:
    """Une las líneas de un bloque reparando las palabras cortadas con guion a final de línea."""
    texto = ""
    for linea in (l.strip() for l in lineas):
        if texto.endswith("-") and linea[:1].islower():
            texto = texto[:-1] + linea
        else:
            texto = f"{texto} {linea}".strip()
    return normalizar(texto)


def parrafos_por_lineas(lineas: list[str]) -> list[str]:
    """Reconstruye párrafos a partir de líneas sueltas (pypdf no da bloques).

    Una línea que acaba en punto y es más corta que la mayoría cierra párrafo.
    """
    if not lineas:
        return []
    ancho = sorted(len(l.strip()) for l in lineas)[len(lineas) // 2]
    parrafos, actual = [], []
    for linea in lineas:
        actual.append(linea)
        if re.search(r"[.!?:»”\"]$", linea.strip()) and len(linea.strip()) < 0.8 * ancho:
            parrafos.append(unir_lineas(actual))
            actual = []
    if actual:
        parrafos.append(unir_lineas(actual))
    return [p for p in parrafos if p]


@lru_cache(maxsize=1)
def vocabulario_corpus() -> frozenset[str]:
    """Palabras que aparecen al menos dos veces en el corpus (en minúsculas)."""
    palabras = Counter()
    for fuente in documentos():
        for bloque in extraer_bruto(fuente).bloques:
            for parrafo in bloque:
                palabras.update(PALABRA.findall(parrafo.lower()))
    return frozenset(p for p, n in palabras.items() if n >= 2)


def reparar_ligaduras(texto: str, vocabulario: frozenset[str]) -> str:
    """Une «fi nancial» → «financial» solo si la palabra unida existe en el corpus.

    Algunos PDF (FCIC, BCE) dejan un espacio tras las ligaduras tipográficas. Unir
    a ciegas estropearía «staff calculations» u «off the»; por eso se exige que la
    palabra resultante aparezca completa en algún otro lugar del corpus.
    """
    def unir(m: re.Match) -> str:
        return m[1] + m[2] if (m[1] + m[2]).lower() in vocabulario else m[0]
    return LIGADURA.sub(unir, texto)


# Algunos PDF (el informe de la FCIC, con la tipografía Minion Pro) codifican las
# cifras de estilo antiguo y ciertos signos en la zona Unicode de uso privado de
# Adobe; sin esta tabla, «$31 billion» se extraería como « billion».
CARACTERES_PRIVADOS = {0xF643 + i: str(i) for i in range(10)} | {
    0xF642: "%", 0xF653: "$", 0xF64E: "€", 0xF6BA: "-", 0xF6B0: "", 0xF6B1: "", 0xF0B7: "•",
}


def parrafos_wikipedia(ruta: Path) -> list[str]:
    """Artículo de Wikipedia guardado como respuesta JSON de la API (action=parse): el HTML va en parse.text.

    No se usa trafilatura: tras limpiar_wikipedia solo queda el artículo, y sus
    heurísticas de contenido principal descartaban listas y párrafos con muchos
    enlaces. Se toman los párrafos, elementos de lista y citas en su orden.
    """
    import lxml.html

    datos = json.loads(ruta.read_text(encoding="utf-8"))
    if "parse" not in datos:
        raise ValueError(f"{ruta.name}: no es una respuesta action=parse de la API de Wikipedia")
    arbol = lxml.html.fromstring(datos["parse"]["text"])
    limpiar_wikipedia(arbol)
    bloques = ("p", "li", "dd", "blockquote")
    parrafos = []
    for elemento in arbol.iter(*bloques):
        if any(ancestro.tag in bloques for ancestro in elemento.iterancestors()):
            continue  # ya incluido en el bloque que lo contiene (lista anidada, cita con párrafos)
        texto = normalizar(elemento.text_content())
        if texto:
            parrafos.append(f"- {texto}" if elemento.tag == "li" else texto)
    if not parrafos:
        raise ValueError(f"{ruta.name}: el artículo no tiene texto")
    return parrafos


def parrafos_html(contenido: bytes | str, nombre: str) -> list[str]:
    import trafilatura

    arbol = trafilatura.load_html(contenido)  # con bytes, detecta la codificación de la página
    # Las páginas antiguas de la Reserva Federal maquetan el discurso dentro de una
    # tabla; trafilatura la trataría como una única celda y perdería los párrafos.
    for tabla in arbol.xpath("//table[.//p]"):
        for elemento in [tabla, *tabla.xpath(".//tbody | .//tr | .//td | .//th")]:
            elemento.tag = "div"
    texto = trafilatura.extract(arbol, output_format="txt", include_comments=False,
                                include_tables=True, include_links=False, deduplicate=False)
    if not texto:
        raise ValueError(f"{nombre}: trafilatura no encontró contenido principal")
    parrafos = (normalizar(RUIDO_EN_LINEA.sub("", p).strip(" |")) for p in texto.splitlines())
    return [p for p in parrafos if p and not RUIDO_HTML.search(p)]


# Secciones de los artículos de Wikipedia que no son texto del artículo (se comparan en minúsculas).
SECCIONES_FINALES_WIKIPEDIA = frozenset("""
referencias|notas|notas y referencias|referencias y notas|bibliografía|bibliografía adicional|fuentes
|enlaces externos|véase también|lecturas adicionales|lectura adicional|para saber más|obras citadas
|references|notes|notes and references|footnotes|citations|bibliography|sources|works cited
|further reading|external links|see also
""".replace("\n", "").split("|"))
# Elementos de Wikipedia que no son prosa: fichas, tablas, imágenes, llamadas a notas,
# cajas de navegación, avisos de mantenimiento, enlaces «Artículo principal: ...».
CLASES_NO_PROSA_WIKIPEDIA = (
    "infobox", "navbox", "vertical-navbox", "sidebar", "metadata", "ambox", "hatnote", "dablink",
    "noprint", "mw-editsection", "reference", "references", "reflist", "mw-references-wrap",
    "mw-authority-control", "sistersitebox", "thumb", "gallery", "toc", "shortdescription",
    "mw-empty-elt", "mwe-math-element", "rellink", "navbar",
)


def limpiar_wikipedia(arbol) -> None:
    """Deja solo la prosa del artículo en el HTML de Wikipedia (parse.text de la API)."""
    for titulo in arbol.xpath("//h2"):
        if titulo.text_content().strip().lower() in SECCIONES_FINALES_WIKIPEDIA:
            seccion = next(iter(titulo.xpath("ancestor::section[1]")), None)
            if seccion is not None:
                quitar(seccion)
            else:  # HTML sin <section>: se quita el título y todo lo que le sigue
                bloque = titulo.getparent() if "mw-heading" in (titulo.getparent().get("class") or "") else titulo
                for siguiente in list(bloque.itersiblings()):
                    quitar(siguiente)
                quitar(bloque)
    condicion = " or ".join(f"contains(concat(' ', normalize-space(@class), ' '), ' {c} ')"
                            for c in CLASES_NO_PROSA_WIKIPEDIA)
    # Avisos de mantenimiento en superíndice que enlazan a las páginas internas de
    # Wikipedia («[cita requerida]» → Wikipedia:Verificabilidad, «[¿cuándo?]»...).
    avisos = ("//sup[.//a[starts-with(@href, '/wiki/Wikipedia:') or starts-with(@href, '/wiki/Ayuda:')"
              " or starts-with(@href, '/wiki/Help:')]]")
    for elemento in arbol.xpath(f"//table | //figure | //style | //link | //math | {avisos} | //*[{condicion}]"):
        quitar(elemento)


def quitar(elemento) -> None:
    """Elimina el elemento sin perder el texto que le sigue (tail), p. ej. tras una llamada a nota."""
    padre = elemento.getparent()
    if padre is None:
        return
    if elemento.tail:
        previo = elemento.getprevious()
        if previo is not None:
            previo.tail = (previo.tail or "") + elemento.tail
        else:
            padre.text = (padre.text or "") + elemento.tail
    padre.remove(elemento)


# Restos de navegación y avisos de las webs de origen que trafilatura conserva.
RUIDO_HTML = re.compile(
    r"^(“Milestones in the History of U\.S\. Foreign Relations” has been retired"
    r"|Watch Live$|Return to top|Media contacts$|Reproduction is permitted provided"
    r"|European Central Bank$|Directorate General Communications$|- (Sonnemannstrasse|60314|\+49|media@))")
RUIDO_EN_LINEA = re.compile(r"\s*Return to text\s*")


def parrafos_txt(ruta: Path, wikitexto: bool = False) -> list[str]:
    texto = ruta.read_text(encoding="utf-8-sig")
    if wikitexto:
        return [normalizar(p) for p in limpiar_wikitexto(texto) if normalizar(p)]
    inicio = re.search(r"^\*\*\* ?START OF.*\*\*\*$", texto, re.M)
    fin = re.search(r"^\*\*\* ?END OF.*\*\*\*$", texto, re.M)
    if inicio and fin:
        texto = texto[inicio.end():fin.start()]
    return [normalizar(p) for p in re.split(r"\n\s*\n", texto) if normalizar(p)]


def limpiar_wikitexto(texto: str) -> list[str]:
    """Párrafos del texto plano de una página de Wikisource (wikitexto de action=raw).

    Los textos elegidos son casi solo prosa: se quitan las plantillas (cabecera
    de navegación, licencia), las notas <ref>, las categorías y el marcado de
    negrita, cursiva y enlaces (se queda el texto visible). «{{Artículo|128}}»
    pasa a «Artículo 128» y las listas numeradas («# ...») se numeran como se
    ven en la página. Cada línea es un párrafo, como en la página renderizada
    (en estos textos no hay párrafos partidos en varias líneas).
    """
    texto = html.unescape(texto)
    texto = re.sub(r"<ref[^>/]*/>|<ref[^>]*>.*?</ref>", "", texto, flags=re.S)
    texto = re.sub(r"<br\s*/?>", "\n", texto)
    texto = re.sub(r"</?(noinclude|includeonly|onlyinclude|center|small|big|span|div|poem)[^>]*>", "", texto)
    texto = re.sub(r"\{\{\s*Art[ií]culo\s*\|\s*([^}|]+?)\s*\}\}", r"Artículo \1", texto)
    while (sin := re.sub(r"\{\{[^{}]*\}\}", "", texto)) != texto:  # plantillas, de dentro afuera
        texto = sin
    texto = re.sub(r"\[\[(?:Categoría|Category|Archivo|File|Imagen):[^\]]*\]\]", "", texto)
    texto = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", texto)
    texto = re.sub(r"\[https?://\S+\s+([^\]]*)\]", r"\1", texto)
    texto = re.sub(r"'{2,}", "", texto)
    texto = re.sub(r"__[A-Z]+__", "", texto)
    parrafos, numero = [], 0
    for linea in texto.splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("<<"):  # «<< Autor: ...» es navegación de Wikisource
            numero = 0
            continue
        if encabezado := re.fullmatch(r"(=+)\s*(.*?)\s*\1", linea):
            linea = encabezado.group(2)
        if linea.startswith("#"):
            numero += 1
            linea = f"{numero}. {linea.lstrip('#').strip()}"
        else:
            numero = 0
            linea = linea.lstrip(";:*").strip()
        parrafos.append(linea)
    return parrafos


def normalizar(texto: str) -> str:
    return re.sub(r"\s+", " ", texto.translate(LIMPIEZA)).strip()


# Caracteres que se sustituyen en todo el texto extraído:
# - ligaduras tipográficas Unicode («Gráﬁco» → «Gráfico»), que los PDF del Banco de
#   España conservan como un solo carácter y ensuciarían las citas;
# - caracteres de control (p. ej. \x07, \x08 en esos mismos informes y en los
#   Pactos de la Moncloa), que pasan a ser un espacio;
# - guion blando (U+00AD), invisible, que se elimina.
LIGADURAS_UNICODE = {0xFB00: "ff", 0xFB01: "fi", 0xFB02: "fl", 0xFB03: "ffi", 0xFB04: "ffl", 0xFB05: "st", 0xFB06: "st"}
LIMPIEZA = LIGADURAS_UNICODE | {c: " " for c in [*range(0x20), 0x7F]} | {0x00AD: None}


# --- Fragmentación -----------------------------------------------------------

def unidades(bloques: list[list[str]], limite: int) -> list[Unidad]:
    """Divide cada párrafo en oraciones; las que superan el límite, en tramos de palabras."""
    piezas = [(posicion, o, i == len(os_) - 1)
              for posicion, parrafos in enumerate(bloques, 1) for parrafo in parrafos
              for os_ in [oraciones(normalizar(parrafo))] for i, o in enumerate(os_)]
    resultado = []
    for (posicion, oracion, fin), tokens in zip(piezas, contar_tokens([o for _, o, _ in piezas])):
        trozos = [(oracion, tokens)] if tokens <= limite else partir(oracion)
        for j, (trozo, n) in enumerate(trozos):
            resultado.append(Unidad(trozo, posicion, fin and j == len(trozos) - 1, n))
    return resultado


def oraciones(parrafo: str) -> list[str]:
    resultado, inicio = [], 0
    for m in FIN_ORACION.finditer(parrafo):
        resultado.append(parrafo[inicio:m.start(1)])
        inicio = m.end(1)
    resultado.append(parrafo[inicio:])
    return [o for o in resultado if o]


def partir(oracion: str) -> list[tuple[str, int]]:
    """Corta una oración demasiado larga (tablas, listas) en tramos de ~OBJETIVO_TOKENS."""
    palabras = oracion.split()
    trozos, actual, n = [], [], 0
    for palabra, tokens in zip(palabras, contar_tokens(palabras)):
        if actual and n + tokens > OBJETIVO_TOKENS:
            trozos.append(" ".join(actual))
            actual, n = [], 0
        actual.append(palabra)
        n += tokens
    if actual:
        trozos.append(" ".join(actual))
    return list(zip(trozos, contar_tokens(trozos)))


def fragmentar(fuente: dict, extraccion: Extraccion) -> tuple[list[Fragmento], int]:
    """Agrupa las unidades en fragmentos. Devuelve los fragmentos y cuántos se descartaron."""
    maximo = presupuesto(fuente)
    grupos: list[list[Unidad]] = []
    actual: list[Unidad] = []
    largo = lambda us: sum(u.tokens for u in us)  # noqa: E731

    for unidad in unidades(extraccion.bloques, maximo):
        if largo(actual) + unidad.tokens > maximo:
            nuevas = [u for u in actual if u not in grupos[-1]] if grupos else actual
            if nuevas:
                grupos.append(actual)
                actual = solape(actual) if not actual[-1].fin_parrafo else []
            if largo(actual) + unidad.tokens > maximo:
                actual = []  # el solapamiento no cabe junto a esta oración
        actual.append(unidad)
        if largo(actual) >= OBJETIVO_TOKENS and unidad.fin_parrafo:
            grupos.append(actual)
            actual = []
    resto = [u for u in actual if not grupos or u not in grupos[-1]]
    if resto:
        if grupos and largo(resto) < MINIMO_TOKENS and largo(grupos[-1]) + largo(resto) <= maximo:
            grupos[-1] = grupos[-1] + resto
        else:
            grupos.append(actual)

    fragmentos, descartados = [], 0
    for grupo in grupos:
        texto = componer(grupo)
        if sum(c.isalpha() for c in texto) < PROPORCION_LETRAS * len(texto) or ilegible(texto):
            descartados += 1
            continue
        desde, hasta = grupo[0].posicion, grupo[-1].posicion
        orden = len(fragmentos) + 1
        fragmentos.append(Fragmento(
            fragmento_id=f"{fuente['id']}:{orden:04d}", fuente_id=fuente["id"], orden=orden,
            texto=texto, ubicacion=describir(fuente["formato"], desde, hasta), desde=desde, hasta=hasta))
    return fragmentos, descartados


def solape(grupo: list[Unidad]) -> list[Unidad]:
    """Últimas oraciones del grupo que caben en SOLAPE_TOKENS (nunca el grupo entero)."""
    cola = []
    for unidad in reversed(grupo[1:]):
        if sum(u.tokens for u in cola) + unidad.tokens > SOLAPE_TOKENS:
            break
        cola.insert(0, unidad)
    return cola


def componer(grupo: list[Unidad]) -> str:
    partes = []
    for i, unidad in enumerate(grupo):
        partes.append(unidad.texto)
        if i < len(grupo) - 1:
            partes.append("\n" if unidad.fin_parrafo else " ")
    return "".join(partes)


def describir(formato: str, desde: int, hasta: int) -> str:
    nombre = ("página", "páginas") if formato == "pdf" else ("párrafo", "párrafos")
    return f"{nombre[0]} {desde}" if desde == hasta else f"{nombre[1]} {desde}–{hasta}"


def texto_extraido(fuente: dict, extraccion: Extraccion) -> str:
    """Texto extraído en un formato legible, numerado como las ubicaciones de los fragmentos."""
    cabecera = f"# {referencia(fuente)}\n"
    if fuente["formato"] == "pdf":
        def titulo(n: int) -> str:
            if n in extraccion.paginas_descartadas:
                return f"=== página {n} (descartada: texto ilegible) ==="
            return f"=== página {n} (extraída con pypdf) ===" if n in extraccion.paginas_pypdf else f"=== página {n} ==="
        cuerpo = "\n\n".join(titulo(n) + "\n" + "\n".join(b) for n, b in enumerate(extraccion.bloques, 1))
    else:
        cuerpo = "\n\n".join(f"[{n}] {b[0]}" for n, b in enumerate(extraccion.bloques, 1))
    return cabecera + "\n" + cuerpo + "\n"
