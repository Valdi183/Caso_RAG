"""Prueba de la aplicación de la demo sin red ni coste: el LLM es simulado."""

import json

import pytest
from fastapi.testclient import TestClient

from src.demo import servidor
from src.orquestador.llm import Falso

PLAN = {"tipo": "mixta", "subpreguntas": ["Pactos de la Moncloa"],
        "series": [{"concepto": "Inflación", "ambitos": ["ESP"], "desde": 1976, "hasta": 1978}]}


@pytest.fixture
def cliente(tmp_path, monkeypatch):
    llm = Falso(lambda instrucciones, entrada, json_: json.dumps(PLAN) if json_ else
                "La inflación fue del 24,54 % en 1977 [D1] y se pactó moderar los salarios [T1].")
    monkeypatch.setattr(servidor, "crear_llm", lambda: llm)
    monkeypatch.setattr(servidor, "REGISTRO", tmp_path / "consultas.jsonl")
    with TestClient(servidor.app) as c:
        yield c


def eventos(texto: str) -> list[tuple[str, object]]:
    resultado = []
    for bloque in texto.strip().split("\n\n"):
        lineas = dict(linea.split(": ", 1) for linea in bloque.splitlines())
        resultado.append((lineas["event"], json.loads(lineas["data"])))
    return resultado


def test_estado(cliente):
    e = cliente.get("/api/estado").json()
    assert e["modelo"] == "falso" and e["fragmentos"] > 0 and e["indicadores"] > 0


def test_pregunta_completa_con_fases_grafico_y_registro(cliente):
    r = cliente.get("/api/preguntar", params={"q": "¿Qué pasó con la inflación en 1977?"})
    lista = eventos(r.text)
    tipos = [t for t, _ in lista]
    assert tipos[0] == "fase" and "plan" in tipos and "evidencias" in tipos and tipos[-1] == "final"
    final = lista[-1][1]
    assert final["fuentes"][0]["id"] == "D1" and not final["abstencion"]
    assert final["graficos"] and final["graficos"][0]["series"][0]["valores"]  # valores de la SQLite
    assert set(final["enviado"]) == {"plan", "respuesta"}
    assert "Evidencia:" in final["enviado"]["respuesta"]["entrada"]
    # Registro de auditoría y exportación para Excel
    assert len(cliente.get("/api/registro").json()) == 1
    csv = cliente.get("/api/registro.csv").text
    assert csv.startswith("﻿ID;") and "P01;" in csv and "[D1]" in csv


def test_pregunta_demasiado_corta(cliente):
    assert cliente.get("/api/preguntar", params={"q": "x"}).status_code == 422
