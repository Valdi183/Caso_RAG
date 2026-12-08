"""Pregunta al RAG desde la consola: python -m src.orquestador "pregunta" [--detalle]."""

from __future__ import annotations

import argparse
import sys

from src.orquestador.orquestador import responder


def main() -> int:
    parser = argparse.ArgumentParser(description="Responde una pregunta de historia económica con evidencia citada.")
    parser.add_argument("pregunta")
    parser.add_argument("--detalle", action="store_true", help="muestra el plan y la evidencia entregada al modelo")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    print(f"\n{args.pregunta}\n")
    r = responder(args.pregunta, al_recibir=lambda trozo: print(trozo, end="", flush=True))
    print()
    if any("sin ninguna cita" in a or "otro alfabeto" in a for a in r.avisos):
        print(f"\nRespuesta definitiva (la anterior se ha descartado, ver avisos):\n{r.respuesta}")

    if r.citadas:
        print("\nFuentes:")
        for e in r.fuentes_citadas():
            f = e.fuente
            if e.tipo == "datos" and not f["url"]:
                print(f"  [{e.id}] {f['titulo']}")
            elif e.tipo == "datos":
                print(f"  [{e.id}] {f['titulo']} ({f['periodos']}). {f['institucion']}"
                      f"{', ' + f['conjunto'] if f['conjunto'] else ''}. {f['url']} (descargado {f['fecha_descarga'][:10]})")
            else:
                print(f"  [{e.id}] {f['referencia']}, {f['ubicacion']}. {f['url']}")
    if r.avisos:
        print("\nAvisos:\n" + "\n".join(f"  - {a}" for a in r.avisos))
    if args.detalle:
        print(f"\nPlan: {r.plan}")
        print("\nEvidencia entregada al modelo:")
        for e in r.evidencias:
            print(f"\n{e.texto[:600]}{'…' if len(e.texto) > 600 else ''}")
    t = r.tiempos
    print(f"\n[{r.modelo} · {t.get('total')} s (planificar {t.get('planificar')} s, recuperar {t.get('recuperar', '-')} s, "
          f"responder {t.get('responder', '-')} s) · tokens {r.tokens['entrada']} entrada / {r.tokens['salida']} salida]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
