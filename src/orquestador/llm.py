"""Capa de acceso al modelo de lenguaje, independiente del proveedor.

El resto del orquestador solo usa la interfaz LLM.completar(). Cambiar de
proveedor es escribir otra clase con ese método y añadirla a crear_llm().

El caso permite un único LLM por API siempre que se limite a interpretar la
pregunta y a redactar la respuesta con la evidencia que se le da: las llamadas
no activan herramientas (ni búsqueda web ni ejecución de código) y se hacen
con store=False: la respuesta no queda almacenada en la cuenta para consultarla
después. Que las consultas no se usen para entrenar depende de otro ajuste, el de
compartición de datos de la organización en OpenAI (debe estar desactivado), y el
proveedor puede conservarlas temporalmente por seguridad según su política.

Configuración en .env (ver .env.ejemplo):
    LLM_PROVEEDOR      openai (por defecto; el único por ahora)
    OPENAI_API_KEY     clave de la API
    OPENAI_MODEL       modelo, p. ej. gpt-5.4-mini
    OPENAI_RAZONAMIENTO  esfuerzo de razonamiento: none | low (por defecto) | medium | high
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Protocol

RAIZ = Path(__file__).resolve().parents[2]


# Precio en dólares por millón de tokens (entrada, salida), para estimar el coste de cada consulta.
PRECIOS = {"gpt-5.4-mini": (0.75, 4.50), "gpt-5.4-nano": (0.20, 1.25)}


def coste(modelo: str, tokens_entrada: int, tokens_salida: int) -> float | None:
    precio = next((v for k, v in PRECIOS.items() if k in modelo), None)
    return (tokens_entrada * precio[0] + tokens_salida * precio[1]) / 1e6 if precio else None


@dataclass
class Respuesta:
    texto: str
    modelo: str
    tokens_entrada: int
    tokens_salida: int
    segundos: float


class LLM(Protocol):
    nombre: str

    def completar(self, instrucciones: str, entrada: str, json: bool = False, max_tokens: int = 2000,
                  al_recibir: Callable[[str], None] | None = None) -> Respuesta:
        """Genera la respuesta. Con json=True, un objeto JSON. Con al_recibir, la va
        entregando por trozos según llega (para mostrarla en vivo) y la devuelve entera al final."""
        ...


class OpenAI:
    def __init__(self, modelo: str | None = None, razonamiento: str | None = None):
        import openai

        if not os.environ.get("OPENAI_API_KEY"):
            raise RuntimeError("Falta OPENAI_API_KEY: copiar .env.ejemplo como .env y poner la clave")
        self.modelo = modelo or os.environ.get("OPENAI_MODEL", "gpt-5.4-mini")
        self.razonamiento = razonamiento or os.environ.get("OPENAI_RAZONAMIENTO", "low")
        self.nombre = f"openai/{self.modelo}"
        self.cliente = openai.OpenAI(timeout=60, max_retries=2)

    def completar(self, instrucciones, entrada, json=False, max_tokens=2000, al_recibir=None):
        parametros = dict(model=self.modelo, instructions=instrucciones, input=entrada,
                          max_output_tokens=max_tokens, store=False)
        if self.razonamiento != "none":
            parametros["reasoning"] = {"effort": self.razonamiento}
        if json:
            # La API exige que la palabra «json» aparezca en la entrada para activar este modo.
            parametros["text"] = {"format": {"type": "json_object"}}
        inicio = time.perf_counter()
        if al_recibir is None:
            r = self.cliente.responses.create(**parametros)
        else:
            with self.cliente.responses.stream(**parametros) as flujo:
                for evento in flujo:
                    if evento.type == "response.output_text.delta":
                        al_recibir(evento.delta)
                r = flujo.get_final_response()
        if r.status == "incomplete":
            raise RuntimeError(f"Respuesta incompleta del modelo: {r.incomplete_details}")
        return Respuesta(r.output_text, r.model, r.usage.input_tokens, r.usage.output_tokens,
                         round(time.perf_counter() - inicio, 2))


class Falso:
    """Modelo simulado para pruebas sin red ni coste: una función decide la respuesta."""

    def __init__(self, responder: Callable[[str, str, bool], str]):
        self.responder = responder
        self.nombre = "falso"

    def completar(self, instrucciones, entrada, json=False, max_tokens=2000, al_recibir=None):
        texto = self.responder(instrucciones, entrada, json)
        if al_recibir:
            al_recibir(texto)
        return Respuesta(texto, "falso", 0, 0, 0.0)


def crear_llm() -> LLM:
    from dotenv import load_dotenv

    load_dotenv(RAIZ / ".env")
    proveedor = os.environ.get("LLM_PROVEEDOR", "openai")
    match proveedor:
        case "openai":
            return OpenAI()
        case _:
            raise ValueError(f"Proveedor de LLM desconocido: {proveedor} (admitidos: openai)")
