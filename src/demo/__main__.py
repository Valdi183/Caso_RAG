"""Arranca la demo: python -m src.demo [--puerto 8000] [--no-abrir]."""

import argparse
import threading
import webbrowser

import uvicorn


def main() -> None:
    parser = argparse.ArgumentParser(description="Servidor local de la demo del asistente RAG")
    parser.add_argument("--puerto", type=int, default=8000)
    parser.add_argument("--no-abrir", action="store_true", help="no abrir el navegador al arrancar")
    args = parser.parse_args()
    url = f"http://127.0.0.1:{args.puerto}"
    print(f"Cargando el modelo de embeddings y las bases... la demo estará en {url}")
    if not args.no_abrir:
        threading.Timer(15, lambda: webbrowser.open(url)).start()
    # Solo en 127.0.0.1: la demo no queda expuesta a la red del laboratorio.
    uvicorn.run("src.demo.servidor:app", host="127.0.0.1", port=args.puerto, log_level="warning")


if __name__ == "__main__":
    main()
