"""Aplicación de la demostración: servidor FastAPI y página web local.

El navegador pide /api/preguntar?q=... y recibe la respuesta como un flujo de
eventos (Server-Sent Events) según avanza el orquestador:

    fase         planificar | recuperar | responder | regenerar
    plan         el plan del LLM (tipo, búsquedas, series)
    evidencias   los bloques recuperados ([D1], [T1]...)
    texto        un trozo de la respuesta, según la escribe el LLM
    final        respuesta definitiva verificada, fuentes, gráficos, tiempos,
                 coste y lo que se envió al LLM
    error        mensaje de error

Los gráficos no los genera el LLM: se dibujan en el navegador con los valores de
la SQLite de las series que cita la respuesta. Cada consulta se guarda en
data/registro/consultas.jsonl (registro de auditoría) y se puede descargar en CSV
para la plantilla Excel desde /api/registro.csv.

Uso: python -m src.demo   (y abrir http://127.0.0.1:8000)
"""

from __future__ import annotations

import asyncio
import csv
import io
import json
import queue
import threading
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, Query
from fastapi.responses import FileResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles

from src.orquestador import datos
from src.orquestador.llm import RAIZ, coste, crear_llm
from src.orquestador.orquestador import Evidencia, Resultado, responder

ESTATICOS = Path(__file__).parent / "static"
REGISTRO = RAIZ / "data" / "registro" / "consultas.jsonl"
MAX_PREGUNTA = 1000
estado: dict = {}
turno = threading.Lock()   # una consulta cada vez: el modelo de embeddings y Chroma se comparten


@asynccontextmanager
async def ciclo(app: FastAPI):
    """Al arrancar: crea el cliente del LLM y carga el modelo de embeddings, para que la
    primera pregunta de la demo no pague los ~10 s de carga."""
    from src.indexacion.buscar import buscar, coleccion

    estado["llm"] = crear_llm()
    await asyncio.to_thread(buscar, "calentar el modelo de embeddings", 1)
    estado["fragmentos"] = coleccion().count()
    estado["documentos"] = len({m["fuente_id"] for m in coleccion().get(include=["metadatas"])["metadatas"]})
    c = datos.conexion()
    estado["indicadores"] = c.execute("SELECT COUNT(*) FROM indicadores").fetchone()[0]
    estado["observaciones"] = c.execute("SELECT COUNT(*) FROM observaciones").fetchone()[0]
    datos.catalogo()
    yield


app = FastAPI(title="La memoria económica — asistente RAG", lifespan=ciclo)
app.mount("/static", StaticFiles(directory=ESTATICOS), name="static")


@app.get("/")
def inicio():
    return FileResponse(ESTATICOS / "index.html")


@app.get("/api/estado")
def ver_estado():
    return {"modelo": estado["llm"].nombre, "fragmentos": estado["fragmentos"], "documentos": estado["documentos"],
            "indicadores": estado["indicadores"], "observaciones": estado["observaciones"]}


@app.get("/api/preguntar")
async def preguntar(q: str = Query(..., min_length=3, max_length=MAX_PREGUNTA)):
    cola: queue.Queue = queue.Queue()

    def trabajar():
        try:
            with turno:
                r = responder(q.strip(), estado["llm"], al_recibir=lambda trozo: cola.put(("texto", trozo)),
                              al_evento=lambda tipo, d: cola.put((tipo, resumir_evento(tipo, d))))
            final = resultado_final(r)
            registrar(r, final)
            cola.put(("final", final))
        except Exception as error:  # noqa: BLE001 - el error se muestra en la página
            cola.put(("error", f"{type(error).__name__}: {error}"))
        finally:
            cola.put(None)

    threading.Thread(target=trabajar, daemon=True).start()

    async def eventos():
        while (evento := await asyncio.to_thread(cola.get)) is not None:
            tipo, contenido = evento
            yield f"event: {tipo}\ndata: {json.dumps(contenido, ensure_ascii=False)}\n\n"

    return StreamingResponse(eventos(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# --- Conversión del resultado para la página ---------------------------------------

def bloque(e: Evidencia) -> dict:
    f = {k: v for k, v in e.fuente.items() if k != "valores"}
    return {"id": e.id, "tipo": e.tipo, "texto": e.texto, "fuente": f}


def resumir_evento(tipo: str, contenido):
    if tipo == "evidencias":
        return [{"id": e.id, "tipo": e.tipo, "titulo": e.fuente.get("referencia") or e.fuente.get("titulo")}
                for e in contenido]
    return contenido


def graficos(r: Resultado) -> list[dict]:
    """Series citadas con sus valores, agrupadas por unidad (un gráfico por unidad)."""
    por_unidad: dict[str, list] = {}
    ventana = (r.plan or {}).get("ventana")
    for e in r.fuentes_citadas():
        valores = e.fuente.get("valores") or []
        if ventana:  # mismo periodo en todas las series del gráfico (el que se pregunta)
            recorte = [(p, v) for p, v in valores if ventana["desde"] <= int(str(p)[:4]) <= ventana["hasta"]]
            valores = recorte if len(recorte) >= 2 else valores
        if e.tipo == "datos" and len(valores) >= 2:
            por_unidad.setdefault(e.fuente["unidad"], []).append({
                "id": e.id, "nombre": f"{e.fuente['titulo']} ({e.fuente['institucion']})", "valores": valores})
    return [{"unidad": u, "series": s} for u, s in por_unidad.items()]


def resultado_final(r: Resultado) -> dict:
    return {
        "pregunta": r.pregunta, "respuesta": r.respuesta, "abstencion": r.abstencion,
        "fuentes": [bloque(e) for e in r.fuentes_citadas()],
        "evidencias": [bloque(e) for e in r.evidencias],
        "graficos": graficos(r), "plan": r.plan, "avisos": r.avisos, "tiempos": r.tiempos, "tokens": r.tokens,
        "coste": coste(r.modelo, r.tokens.get("entrada", 0), r.tokens.get("salida", 0)),
        "modelo": r.modelo, "enviado": r.enviado,
    }


# --- Registro de auditoría -----------------------------------------------------------

def referencia(f: dict) -> str:
    if f.get("referencia"):
        return f"{f['referencia']}, {f['ubicacion']}. {f['url']}"
    detalle = f"{f.get('institucion', '')}{', ' + f['conjunto'] if f.get('conjunto') else ''}"
    return f"{f['titulo']} ({f.get('periodos', '')}). {detalle}. {f.get('url', '')}".strip(" .")


def registrar(r: Resultado, final: dict) -> None:
    REGISTRO.parent.mkdir(parents=True, exist_ok=True)
    fila = {
        "fecha": datetime.now(timezone.utc).isoformat(timespec="seconds"), "pregunta": r.pregunta,
        "respuesta": r.respuesta, "abstencion": r.abstencion, "tipo": r.plan.get("tipo"),
        "fuentes": [{"id": e.id, "referencia": referencia(e.fuente)} for e in r.fuentes_citadas()],
        "plan": r.plan, "avisos": r.avisos, "tiempos": r.tiempos, "tokens": r.tokens, "coste": final["coste"],
        "modelo": r.modelo, "enviado": r.enviado,
    }
    with REGISTRO.open("a", encoding="utf-8") as f:
        f.write(json.dumps(fila, ensure_ascii=False) + "\n")


def leer_registro() -> list[dict]:
    if not REGISTRO.exists():
        return []
    return [json.loads(linea) for linea in REGISTRO.read_text(encoding="utf-8").splitlines() if linea.strip()]


@app.get("/api/registro")
def ver_registro(ultimas: int = 20):
    return [{k: v for k, v in fila.items() if k != "enviado"} for fila in leer_registro()[-ultimas:]][::-1]


@app.get("/api/registro.csv")
def registro_csv():
    """Consultas en CSV (UTF-8 con BOM, separador «;») para abrir directamente en Excel."""
    salida = io.StringIO()
    escritor = csv.writer(salida, delimiter=";")
    escritor.writerow(["ID", "Fecha", "Pregunta", "Tipo", "Respuesta obtenida", "Abstención", "Referencias",
                       "Latencia (s)", "Tokens entrada", "Tokens salida", "Coste ($)", "Modelo"])
    for n, fila in enumerate(leer_registro(), 1):
        escritor.writerow([
            f"P{n:02d}", fila["fecha"], fila["pregunta"], fila.get("tipo", ""), fila["respuesta"],
            "sí" if fila["abstencion"] else "no",
            "\n".join(f"[{x['id']}] {x['referencia']}" for x in fila["fuentes"]),
            fila["tiempos"].get("total", ""), fila["tokens"].get("entrada", ""), fila["tokens"].get("salida", ""),
            f"{fila['coste']:.4f}".replace(".", ",") if fila.get("coste") is not None else "", fila["modelo"],
        ])
    return Response("﻿" + salida.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=consultas_rag.csv"})
