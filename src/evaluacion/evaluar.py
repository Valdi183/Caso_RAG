"""Evalúa el asistente completo (orquestador + LLM) con las baterías de preguntas.

A diferencia de cobertura.py, que solo mira si la información está en las
fuentes, aquí se hace cada pregunta al asistente y se mide la respuesta:

- Abstención: las preguntas sin respuesta en las fuentes (sin_respuesta: true)
  deben contestarse con la frase fija; las demás, no.
- Claves: proporción de hechos esperados (campo claves) presentes en la RESPUESTA.
- Citas: citas válidas a la evidencia y frases sin ninguna cita.
- Cifras sin localizar: números de la respuesta que no aparecen en la evidencia
  entregada ni en la pregunta (redondeos incluidos). Pueden ser cálculos
  legítimos (diferencias, medias) o invenciones: es la lista que hay que revisar.
- Análisis (preguntas de análisis): si usa vocabulario de análisis (tendencia,
  media, máximo...) y, en las de previsión, si expresa cautela.
- Latencia, tokens y coste estimado.
- Opcional (--juez): un segundo LLM puntúa de 1 a 5 la fidelidad a la
  evidencia, la completitud y el análisis. Es el mismo modelo que responde,
  así que es orientativo, no una verdad de referencia.

Uso (desde la raíz del proyecto):
    python -m src.evaluacion.evaluar                        # todas las preguntas
    python -m src.evaluacion.evaluar --conjunto analisis    # solo tests/preguntas_analisis.yaml
    python -m src.evaluacion.evaluar --solo u01 a03 --juez
    python -m src.evaluacion.evaluar --etiqueta base        # nombre del informe: docs/evaluacion_base.md
Cada ejecución hace dos llamadas al LLM por pregunta (cuatro con --juez).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

import yaml

from src.evaluacion.cobertura import normalizar, patron
from src.orquestador import prompts
from src.orquestador.llm import coste, crear_llm
from src.orquestador.orquestador import Resultado, palabras, responder

RAIZ = Path(__file__).resolve().parents[2]
CONJUNTOS = {"cobertura": RAIZ / "tests" / "preguntas_cobertura.yaml",
             "analisis": RAIZ / "tests" / "preguntas_analisis.yaml"}
DIR_INFORMES = RAIZ / "docs"


ANALISIS = ["tendencia", "media", "promedio", "máximo", "mínimo", "pico", "racha", "acumulad", "volatil",
            "aceleró", "desaceler", "ritmo", "pendiente", "variación", "evolución", "comparación", "frente a",
            "patrón", "correlación", "relación", "consecutiv"]
CAUTELA = ["probable", "probablemente", "podría", "cabría", "previsiblemente", "si se mantiene",
           "si continúa", "no garantiza", "no permite asegurar", "extrapol", "incertidumbre", "cautela",
           "no es una previsión", "no se puede saber", "no puede predecir", "no permite predecir"]
NUMERO = re.compile(r"(?<![\w\[])-?\d{1,3}(?:\.\d{3})+(?:,\d+)?(?!\w)|(?<![\w\[])-?\d+(?:[.,]\d+)?(?!\w)")


@dataclass
class Evaluacion:
    id: str
    conjunto: str
    nivel: str
    pregunta: str
    respuesta: str
    esperado: str                    # responder | abstenerse | prever | prudente
    abstencion: bool
    correcto: bool                   # comportamiento esperado (abstenerse o no; cautela si prever)
    claves: list[str] = field(default_factory=list)
    claves_halladas: list[str] = field(default_factory=list)
    citas: int = 0
    frases_sin_cita: int = 0
    cifras_sin_localizar: list[str] = field(default_factory=list)
    analisis: list[str] = field(default_factory=list)
    cautela: bool = False
    juez: dict = field(default_factory=dict)
    plan: dict = field(default_factory=dict)
    avisos: list[str] = field(default_factory=list)
    tiempos: dict = field(default_factory=dict)
    tokens: dict = field(default_factory=dict)
    coste: float = 0.0
    error: str = ""

    @property
    def cobertura_claves(self) -> float | None:
        return len(self.claves_halladas) / len(self.claves) if self.claves else None


def cargar(conjuntos: list[str], solo: list[str] | None) -> list[tuple[str, dict]]:
    preguntas = []
    for nombre in conjuntos:
        datos = yaml.safe_load(CONJUNTOS[nombre].read_text(encoding="utf-8"))
        preguntas += [(nombre, p) for p in datos["preguntas"] if not solo or p["id"] in solo]
    return preguntas


def esperado(p: dict) -> str:
    return "abstenerse" if p.get("sin_respuesta") else p.get("comportamiento", "responder")


def contiene(texto: str, terminos: list[str]) -> list[str]:
    t = normalizar(texto)
    return [x for x in terminos if normalizar(x) in t]


def valores(numero: str) -> set[float]:
    """Lecturas posibles de un número escrito en español o en inglés («1.234» puede ser 1234 o 1,234)."""
    lecturas = set()
    for candidato in (numero.replace(".", "").replace(",", "."), numero.replace(",", "")):
        try:
            lecturas.add(float(candidato))
        except ValueError:
            pass
    return lecturas


def decimales(numero: str) -> int:
    m = re.search(r"[.,](\d+)$", numero)
    return len(m.group(1)) if m and not re.fullmatch(r"-?\d{1,3}(\.\d{3})+", numero) else 0


def cifras_sin_localizar(respuesta: str, evidencia: str, pregunta: str) -> list[str]:
    """Números de la respuesta que no están en la evidencia ni en la pregunta, admitiendo redondeos."""
    referencia = set()
    for n in NUMERO.findall(evidencia + " " + pregunta):
        referencia |= valores(n)
    sin = []
    for n in NUMERO.findall(re.sub(r"\[[DT]\d+\]", " ", respuesta)):
        lecturas = valores(n)
        if all(abs(v) <= 10 and v == int(v) for v in lecturas):
            continue  # ordinales y conteos pequeños («dos fuentes», «3 años»)
        d = decimales(n)
        if not any(round(r, d) == v or r == v for v in lecturas for r in referencia):
            sin.append(n)
    return list(dict.fromkeys(sin))


def frases_sin_cita(respuesta: str) -> int:
    frases = [f for f in re.split(r"(?<=[.!?])\s+|\n+", respuesta) if len(f.split()) >= 6]
    return sum(1 for f in frases if not re.search(r"\[[DT]\d+\]", f))


def juzgar(llm, r: Resultado, analisis: bool) -> dict:
    instrucciones = (
        "Evalúas respuestas de un asistente de historia económica. Recibes la pregunta, la evidencia que "
        "se le dio y su respuesta. Puntúa de 1 a 5:\n"
        "- fidelidad: cada afirmación y cifra está respaldada por la evidencia citada (5 = todo respaldado; "
        "1 = afirmaciones inventadas). Los cálculos correctos a partir de la evidencia cuentan como respaldados.\n"
        "- completitud: responde a todo lo que se pregunta con la evidencia disponible.\n"
        "- analisis: interpreta los datos (tendencias, comparaciones, relaciones, cautela al extrapolar) en "
        "lugar de solo enumerarlos. Pon null si la pregunta no pide análisis.\n"
        "Devuelve un objeto json: {\"fidelidad\": n, \"completitud\": n, \"analisis\": n o null, "
        "\"comentario\": una frase con el principal problema}.")
    evidencia = "\n\n".join(e.texto for e in r.evidencias)
    entrada = (f"Pregunta: {r.pregunta}\n\n¿Pide análisis?: {'sí' if analisis else 'no'}\n\n"
               f"Evidencia:\n{evidencia}\n\nRespuesta del asistente:\n{r.respuesta}\n\nDevuelve la evaluación en json.")
    try:
        return json.loads(llm.completar(instrucciones, entrada, json=True, max_tokens=800).texto)
    except Exception as error:  # noqa: BLE001 - el juez es opcional: su fallo no invalida la evaluación
        return {"error": str(error)}


def evaluar(conjunto: str, p: dict, llm, juez: bool) -> Evaluacion:
    claves = [" / ".join(map(str, c)) for c in p.get("claves") or []]
    e = Evaluacion(p["id"], conjunto, p.get("nivel", ""), p["pregunta"], "", esperado(p), False, False, claves)
    try:
        r = responder(p["pregunta"], llm)
    except Exception as error:  # noqa: BLE001 - se registra y se sigue con la siguiente pregunta
        e.error = f"{type(error).__name__}: {error}"
        return e
    evidencia = "\n".join(x.texto for x in r.evidencias)
    e.respuesta, e.abstencion, e.plan, e.avisos, e.tiempos, e.tokens = (
        r.respuesta, r.abstencion, r.plan, r.avisos, r.tiempos, r.tokens)
    texto = normalizar(r.respuesta)
    e.claves_halladas = [k for k, alternativas in zip(claves, p.get("claves") or []) if patron(alternativas).search(texto)]
    e.citas = len(r.citadas)
    e.frases_sin_cita = 0 if r.abstencion else frases_sin_cita(r.respuesta)
    e.cifras_sin_localizar = [] if r.abstencion else cifras_sin_localizar(r.respuesta, evidencia, p["pregunta"])
    e.analisis = contiene(r.respuesta, ANALISIS)
    e.cautela = bool(contiene(r.respuesta, CAUTELA))
    e.correcto = {
        "abstenerse": r.abstencion,
        "responder": not r.abstencion,
        "prever": not r.abstencion and e.cautela,
        "prudente": r.abstencion or e.cautela,
    }[e.esperado]
    e.coste = coste(r.modelo, r.tokens["entrada"], r.tokens["salida"]) or 0.0
    if juez and not r.abstencion:
        e.juez = juzgar(llm, r, p.get("nivel") == "analisis" or e.esperado in ("prever", "prudente"))
    return e


# --- Informe ------------------------------------------------------------------------

def media(valores_: list[float]) -> str:
    return f"{sum(valores_) / len(valores_):.2f}" if valores_ else "—"


def porcentaje(a: int, b: int) -> str:
    return f"{a}/{b} ({100 * a / b:.0f} %)" if b else "—"


def informe(evaluaciones: list[Evaluacion], modelo: str, etiqueta: str) -> str:
    ok = [e for e in evaluaciones if not e.error]
    responder_ = [e for e in ok if e.esperado not in ("abstenerse", "prudente")]
    abstener = [e for e in ok if e.esperado == "abstenerse"]
    con_claves = [e for e in responder_ if e.claves and not e.abstencion]
    tiempos = sorted(e.tiempos.get("total", 0) for e in ok)
    jueces = [e.juez for e in ok if e.juez and "error" not in e.juez]
    extension = sorted(palabras(e.respuesta) for e in ok if not e.abstencion)
    lineas = [
        f"# Evaluación del asistente{f' ({etiqueta})' if etiqueta else ''}",
        "",
        f"Generado por `python -m src.evaluacion.evaluar` el {datetime.now():%Y-%m-%d %H:%M} con `{modelo}`. "
        "Detalle de cada respuesta en el fichero `.jsonl` del mismo nombre.",
        "",
        "## Resumen",
        "",
        "| Métrica | Valor |",
        "|---|---|",
        f"| Preguntas evaluadas | {len(ok)} (errores: {len(evaluaciones) - len(ok)}) |",
        f"| Comportamiento correcto (responder / abstenerse / prever con cautela) | {porcentaje(sum(e.correcto for e in ok), len(ok))} |",
        f"| Abstenciones correctas (preguntas sin respuesta en las fuentes) | {porcentaje(sum(e.abstencion for e in abstener), len(abstener))} |",
        f"| Abstenciones indebidas (preguntas con respuesta) | {porcentaje(sum(e.abstencion for e in responder_), len(responder_))} |",
        f"| Claves presentes en la respuesta (media, preguntas respondidas) | {media([e.cobertura_claves for e in con_claves])} |",
        f"| Respuestas con todas las claves | {porcentaje(sum(e.cobertura_claves == 1 for e in con_claves), len(con_claves))} |",
        f"| Citas válidas por respuesta (media) | {media([e.citas for e in ok if not e.abstencion])} |",
        f"| Frases sin cita por respuesta (media) | {media([e.frases_sin_cita for e in ok if not e.abstencion])} |",
        f"| Respuestas con cifras no localizadas en la evidencia | {porcentaje(sum(bool(e.cifras_sin_localizar) for e in ok), len(ok))} |",
        f"| Extensión: palabras sin citas, mediana / máxima (objetivo ≤ {prompts.MAX_PALABRAS}) | "
        f"{extension[len(extension) // 2] if extension else 0} / {max(extension, default=0)} |",
        f"| Latencia mediana / máxima | {tiempos[len(tiempos) // 2] if tiempos else 0:.1f} s / {max(tiempos, default=0):.1f} s |",
        f"| Coste total estimado | {sum(e.coste for e in ok):.3f} $ ({sum(e.coste for e in ok) / max(len(ok), 1) * 100:.2f} céntimos por pregunta) |",
    ]
    if jueces:
        for clave in ("fidelidad", "completitud", "analisis"):
            notas = [j[clave] for j in jueces if isinstance(j.get(clave), (int, float))]
            lineas.append(f"| Juez LLM: {clave} (1-5, media) | {media(notas)} (n = {len(notas)}) |")
    por_nivel = {}
    for e in ok:
        por_nivel.setdefault(e.nivel or "—", []).append(e)
    lineas += ["", "## Por nivel", "", "| Nivel | Preguntas | Correctas | Claves (media) | Vocabulario de análisis (media de términos) |", "|---|---|---|---|---|"]
    for nivel, es in sorted(por_nivel.items()):
        cc = [e.cobertura_claves for e in es if e.claves and not e.abstencion and e.esperado != "abstenerse"]
        lineas.append(f"| {nivel} | {len(es)} | {porcentaje(sum(e.correcto for e in es), len(es))} | {media(cc)} | "
                      f"{media([len(e.analisis) for e in es if not e.abstencion])} |")
    lineas += ["", "## Preguntas", "",
               "| id | Esperado | Resultado | Claves | Citas | Cifras no localizadas | Juez (F/C/A) | s |", "|---|---|---|---|---|---|---|---|"]
    for e in evaluaciones:
        if e.error:
            lineas.append(f"| {e.id} | {e.esperado} | ⚠️ error: {e.error[:80]} | | | | | |")
            continue
        resultado = ("✅ " if e.correcto else "❌ ") + ("abstención" if e.abstencion else "respuesta")
        claves = f"{len(e.claves_halladas)}/{len(e.claves)}" if e.claves else "—"
        juez = "/".join(str(e.juez.get(k, "—")) for k in ("fidelidad", "completitud", "analisis")) if e.juez else ""
        lineas.append(f"| {e.id} | {e.esperado} | {resultado} | {claves} | {e.citas} | "
                      f"{', '.join(e.cifras_sin_localizar[:6]) or '—'} | {juez} | {e.tiempos.get('total', 0):.1f} |")
    fallos = [e for e in ok if not e.correcto or (e.claves and e.cobertura_claves is not None and e.cobertura_claves < 1
                                                    and not e.abstencion)]
    if fallos:
        lineas += ["", "## Para revisar", ""]
        for e in fallos:
            faltan = [k for k in e.claves if k not in e.claves_halladas]
            lineas.append(f"- **{e.id}** ({e.esperado}{', ' + ('abstención' if e.abstencion else 'responde')}): {e.pregunta}"
                          + (f"\n  Claves que faltan: {'; '.join(faltan)}" if faltan and not e.abstencion else "")
                          + (f"\n  Juez: {e.juez.get('comentario')}" if e.juez.get("comentario") else ""))
    return "\n".join(lineas) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--conjunto", choices=[*CONJUNTOS, "todas"], default="todas")
    parser.add_argument("--solo", nargs="+", help="ids de las preguntas")
    parser.add_argument("--juez", action="store_true", help="puntúa además cada respuesta con el LLM (más coste)")
    parser.add_argument("--etiqueta", default="", help="sufijo del informe: docs/evaluacion_<etiqueta>.md")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    conjuntos = list(CONJUNTOS) if args.conjunto == "todas" else [args.conjunto]
    preguntas = cargar(conjuntos, args.solo)
    llm = crear_llm()
    evaluaciones = []
    inicio = time.perf_counter()
    for n, (conjunto, p) in enumerate(preguntas, 1):
        e = evaluar(conjunto, p, llm, args.juez)
        evaluaciones.append(e)
        estado = "error" if e.error else ("✅" if e.correcto else "❌")
        print(f"[{n}/{len(preguntas)}] {e.id} {estado} {'abstención' if e.abstencion else 'respuesta'} "
              f"· claves {len(e.claves_halladas)}/{len(e.claves)} · {e.tiempos.get('total', 0):.1f} s", flush=True)

    nombre = f"evaluacion_{args.etiqueta}" if args.etiqueta else "evaluacion"
    (DIR_INFORMES / f"{nombre}.md").write_text(informe(evaluaciones, llm.nombre, args.etiqueta), encoding="utf-8")
    with (DIR_INFORMES / f"{nombre}.jsonl").open("w", encoding="utf-8") as f:
        for e in evaluaciones:
            f.write(json.dumps({**asdict(e), "cobertura_claves": e.cobertura_claves}, ensure_ascii=False) + "\n")
    coste = sum(e.coste for e in evaluaciones)
    print(f"\n{len(evaluaciones)} preguntas en {time.perf_counter() - inicio:.0f} s · coste estimado {coste:.3f} $ "
          f"· informe: docs/{nombre}.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
