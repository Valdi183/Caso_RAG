"""Mide si la documentación cubre una batería de preguntas (tests/preguntas_cobertura.yaml).

No evalúa al LLM ni usa ninguna API: comprueba si la información necesaria para
responder está disponible, antes de invertir en la base vectorial.

- Claves (texto): cada pregunta enumera los hechos que debe contener la
  documentación (fechas, nombres, cifras), con sus formas alternativas.
    modo texto     busca las claves en el texto extraído de todo el corpus
                   (no necesita embeddings): ¿está la información? Una clave
                   solo cuenta si aparece en los 2 documentos que reúnen más
                   claves de la pregunta: «1944» en cualquier texto no prueba
                   nada; junto a «Bretton Woods» y «FMI», sí.
    modo busqueda  las busca en los k fragmentos que devuelve el buscador:
                   ¿la encuentra la recuperación? Necesita la base vectorial.
- Datos (series): comprueba que data/processed/economia.sqlite tiene
  observaciones del indicador, ámbito y años que pide la pregunta.

Estado de cada pregunta:
    completa      todas las claves y todos los datos
    parcial       al menos la mitad de las claves (y los datos que pida, si los pide)
    insuficiente  menos de la mitad
  Las preguntas sin_respuesta deben salir «sin respaldo»: si el corpus contiene
  todas sus claves en un mismo documento, se marcan «revisar».

Uso (desde la raíz del proyecto):
    python -m src.evaluacion.cobertura                   # modo texto → docs/cobertura_texto.md
    python -m src.evaluacion.cobertura --modo busqueda   # → docs/cobertura_busqueda.md
    python -m src.evaluacion.cobertura --solo u08 u13    # solo esas preguntas
"""

from __future__ import annotations

import argparse
import re
import sqlite3
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[2]
PREGUNTAS = RAIZ / "tests" / "preguntas_cobertura.yaml"
BASE_DATOS = RAIZ / "data" / "processed" / "economia.sqlite"
DIR_INFORMES = RAIZ / "docs"
K_BUSQUEDA = 10
DOCUMENTOS_MAX = 2   # modo texto: las claves deben reunirse en como mucho 2 documentos


@dataclass
class Resultado:
    pregunta: dict
    claves: list[tuple[list[str], list[str]]] = field(default_factory=list)  # (alternativas, dónde aparece)
    seleccion: list[str] = field(default_factory=list)   # documentos que reúnen más claves (como mucho DOCUMENTOS_MAX)
    datos: list[tuple[dict, list[tuple]]] = field(default_factory=list)      # (petición, filas encontradas)
    recuperados: list[str] = field(default_factory=list)                     # modo busqueda: fuentes
    similitud_maxima: float | None = None

    @property
    def claves_encontradas(self) -> int:
        """Claves presentes en los documentos seleccionados (no en cualquier parte del corpus)."""
        return sum(1 for _, donde in self.claves if set(donde) & set(self.seleccion))

    @property
    def claves_en_el_corpus(self) -> int:
        return sum(1 for _, donde in self.claves if donde)

    @property
    def mejor_documento(self) -> tuple[str, int] | None:
        if not self.seleccion:
            return None
        return self.seleccion[0], sum(1 for _, donde in self.claves if self.seleccion[0] in donde)

    @property
    def datos_encontrados(self) -> int:
        return sum(1 for _, filas in self.datos if filas)

    @property
    def estado(self) -> str:
        total, encontradas = len(self.claves), self.claves_encontradas
        datos_ok = self.datos_encontrados == len(self.datos)
        if self.pregunta.get("sin_respuesta"):
            juntas = bool(self.mejor_documento) and total and self.mejor_documento[1] == total
            return "revisar" if juntas or (self.datos and datos_ok) else "sin respaldo"
        if encontradas == total and datos_ok:
            return "completa"
        if (not total or encontradas * 2 >= total) and (not self.datos or self.datos_encontrados):
            return "parcial"
        return "insuficiente"


# --- Normalización y búsqueda de claves -------------------------------------------

def normalizar(texto: str) -> str:
    """Minúsculas, sin tildes, guiones y espacios unificados, «20 %» = «20%»."""
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(c for c in texto if not unicodedata.combining(c)).lower()
    texto = re.sub(r"[‐-―−]", "-", texto)
    texto = re.sub(r"\s+", " ", texto)
    return re.sub(r"(\d) ?%", r"\1 %", texto)


def patron(alternativas: list[str]) -> re.Pattern:
    """Cualquiera de las alternativas como palabra completa (no «nep» dentro de «Nepal»)."""
    partes = (re.escape(normalizar(str(a))) for a in alternativas)
    return re.compile(r"(?<!\w)(?:" + "|".join(partes) + r")(?!\w)")


def comprobar_claves(resultado: Resultado, textos: dict[str, str], documentos_max: int | None) -> None:
    """Para cada clave, en qué textos aparece; y los textos que juntos reúnen más claves.

    Una clave genérica («1944», «3 %») aparece en muchos documentos; lo que importa
    es que esté junto a las demás en los pocos documentos que el RAG recuperaría.
    Se elige la combinación de hasta documentos_max textos que reúne más claves
    (búsqueda exhaustiva). Con None (modo busqueda) cuentan todos los textos.
    """
    from itertools import combinations

    por_texto: dict[str, set[int]] = {}
    for i, alternativas in enumerate(resultado.pregunta.get("claves") or []):
        expresion = patron(alternativas)
        donde = [nombre for nombre, texto in textos.items() if expresion.search(texto)]
        resultado.claves.append((alternativas, donde))
        for nombre in donde:
            por_texto.setdefault(nombre, set()).add(i)
    if documentos_max is None:
        resultado.seleccion = sorted(por_texto, key=lambda n: -len(por_texto[n]))
        return
    mejor: tuple = ()
    for n in range(1, documentos_max + 1):
        for combinacion in combinations(por_texto, n):
            cubiertas = set().union(*(por_texto[c] for c in combinacion))
            # Más claves; a igualdad, menos documentos y con más claves el primero.
            clave = (len(cubiertas), -n, max(len(por_texto[c]) for c in combinacion))
            if not mejor or clave > mejor[0]:
                mejor = (clave, combinacion)
    if mejor:
        resultado.seleccion = sorted(mejor[1], key=lambda n: -len(por_texto[n]))


def textos_del_corpus() -> dict[str, str]:
    """Texto extraído y normalizado de cada documento del corpus, por fuente."""
    from src.indexacion import corpus

    fuentes = corpus.documentos()
    print(f"Extrayendo el texto de {len(fuentes)} documentos...")
    textos = {}
    for fuente in fuentes:
        extraccion = corpus.extraer(fuente)
        textos[fuente["id"]] = normalizar(" ".join(p for bloque in extraccion.bloques for p in bloque))
    return textos


# --- Datos de la SQLite ----------------------------------------------------------

def comprobar_datos(resultado: Resultado, conexion: sqlite3.Connection | None) -> None:
    for peticion in resultado.pregunta.get("datos") or []:
        desde, hasta = peticion.get("anios") or (peticion["anio"], peticion["anio"])
        filas = [] if conexion is None else conexion.execute(
            "SELECT anio, periodo, valor, unidad FROM v_observaciones "
            "WHERE indicador_id = ? AND ambito_id = ? AND anio BETWEEN ? AND ? ORDER BY periodo",
            (peticion["indicador"], peticion["ambito"], desde, hasta)).fetchall()
        resultado.datos.append((peticion, filas))


# --- Informe ---------------------------------------------------------------------

def formatear_valor(valor: float) -> str:
    return f"{valor:,.2f}".replace(",", " ").replace(".", ",") if abs(valor) < 1e15 else f"{valor:.3e}"


def informe(resultados: list[Resultado], modo: str, sin_base: bool) -> str:
    estados = ["completa", "parcial", "insuficiente"]
    normales = [r for r in resultados if not r.pregunta.get("sin_respuesta")]
    control = [r for r in resultados if r.pregunta.get("sin_respuesta")]
    lineas = [
        f"# Cobertura de la documentación (modo {modo})",
        "",
        "Generado por `python -m src.evaluacion.cobertura"
        + (" --modo busqueda" if modo == "busqueda" else "") + "` con `tests/preguntas_cobertura.yaml`. "
        + ("Las claves se buscan en el texto extraído de todo el corpus: indica si la información **está**, "
           "no si el buscador la encuentra." if modo == "texto" else
           f"Las claves se buscan en los {K_BUSQUEDA} primeros fragmentos que devuelve el buscador."),
        "",
    ]
    if sin_base:
        lineas += ["> **Aviso:** no existe `data/processed/economia.sqlite`; los datos numéricos no se han "
                   "comprobado (ejecutar `python -m src.preparacion.normalizar`).", ""]
    lineas += ["## Resumen", "", "| Hito | " + " | ".join(estados) + " |", "|---|" + "---|" * len(estados)]
    for hito in ("h1", "h2", "h3", "h4", "h5"):
        del_hito = [r for r in normales if hito in r.pregunta["hitos"]]
        lineas.append(f"| {hito} | " + " | ".join(str(sum(r.estado == e for r in del_hito)) for e in estados) + " |")
    lineas.append("| **Total** | " + " | ".join(f"**{sum(r.estado == e for r in normales)}**" for e in estados) + " |")
    lineas += ["", "Preguntas sin respuesta esperada (el asistente debe decir que no lo sabe): "
               + ", ".join(f"{r.pregunta['id']} → {r.estado}" for r in control), ""]

    lineas += ["## Detalle", ""]
    for r in resultados:
        p = r.pregunta
        lineas += [f"### {p['id']} · {r.estado} · {', '.join(p['hitos'])} · {p['nivel']}", "", f"**{p['pregunta']}**",
                   f"*Pone a prueba: {p.get('prueba', '')}*", ""]
        if r.claves:
            lineas.append(f"Claves: {r.claves_encontradas}/{len(r.claves)} en "
                          + (", ".join(f"`{d}`" for d in r.seleccion) or "ningún documento")
                          + (f" (en todo el corpus: {r.claves_en_el_corpus}/{len(r.claves)})"
                             if r.claves_en_el_corpus != r.claves_encontradas else ""))
            for alternativas, donde in r.claves:
                marca = "✅" if set(donde) & set(r.seleccion) else ("⚠️" if donde else "❌")
                lugares = ", ".join(f"`{d}`" for d in donde[:4]) + (f" y {len(donde) - 4} más" if len(donde) > 4 else "")
                lineas.append(f"- {marca} {' / '.join(str(a) for a in alternativas[:4])}"
                              + (f" → {lugares}" if donde else ""))
        if r.datos:
            lineas.append("")
            lineas.append(f"Datos: {r.datos_encontrados}/{len(r.datos)}")
            for peticion, filas in r.datos:
                anios = peticion.get("anios") or [peticion["anio"]]
                rango = "–".join(str(a) for a in anios)
                if filas:
                    muestra = ", ".join(f"{periodo}: {formatear_valor(valor)}" for _, periodo, valor, _ in filas[:6])
                    lineas.append(f"- ✅ {peticion['indicador']} · {peticion['ambito']} · {rango} → {muestra} ({filas[0][3]})")
                else:
                    lineas.append(f"- ❌ {peticion['indicador']} · {peticion['ambito']} · {rango} → sin observaciones")
        if r.recuperados:
            lineas += ["", f"Recuperados (similitud máxima {r.similitud_maxima:.3f}): "
                       + ", ".join(f"`{f}`" for f in dict.fromkeys(r.recuperados))]
        lineas.append("")
    return "\n".join(lineas)


# --- Programa --------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--modo", choices=("texto", "busqueda"), default="texto")
    parser.add_argument("-k", type=int, default=K_BUSQUEDA, help="fragmentos recuperados en modo busqueda")
    parser.add_argument("--solo", nargs="+", metavar="ID", help="evaluar solo estas preguntas")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    preguntas = yaml.safe_load(PREGUNTAS.read_text(encoding="utf-8"))["preguntas"]
    if args.solo:
        preguntas = [p for p in preguntas if p["id"] in args.solo]
    resultados = [Resultado(p) for p in preguntas]

    conexion = sqlite3.connect(BASE_DATOS) if BASE_DATOS.exists() else None
    for r in resultados:
        comprobar_datos(r, conexion)

    if args.modo == "texto":
        textos = textos_del_corpus()
        for r in resultados:
            comprobar_claves(r, textos, DOCUMENTOS_MAX)
    else:
        from src.indexacion.buscar import buscar

        for r in resultados:
            fragmentos = buscar(r.pregunta["pregunta"], k=args.k)
            r.recuperados = [f["fuente_id"] for f in fragmentos]
            r.similitud_maxima = max((f["similitud"] for f in fragmentos), default=0.0)
            comprobar_claves(r, {f["fragmento_id"]: normalizar(f["texto"]) for f in fragmentos}, None)

    DIR_INFORMES.mkdir(exist_ok=True)
    destino = DIR_INFORMES / f"cobertura_{args.modo}.md"
    destino.write_text(informe(resultados, args.modo, conexion is None), encoding="utf-8")

    for r in resultados:
        claves = f"claves {r.claves_encontradas}/{len(r.claves)}" if r.claves else ""
        datos = f"datos {r.datos_encontrados}/{len(r.datos)}" if r.datos else ""
        print(f"  {r.pregunta['id']}  {r.estado:13} {claves:12} {datos}")
    print(f"\nInforme: {destino.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
