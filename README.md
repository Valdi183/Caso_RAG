# Caso_RAG

Asistente RAG sobre historia económica de los siglos XX y XXI (caso práctico *La memoria económica*).

## Estructura del proyecto

```text
Caso_RAG/
├── data/
│   ├── raw/          # Fuentes originales sin modificar (documentos, series descargadas)
│   └── processed/    # Datos limpios y normalizados (catálogo, observaciones)
├── docs/             # Documentación: arquitectura, decisiones, inventario de fuentes
├── notebooks/        # Exploración y análisis
├── src/              # Código fuente de la solución
├── tests/            # Pruebas automáticas y batería de evaluación
├── rag.py            # Código de referencia del profesor (punto de partida)
├── requirements.txt  # Dependencias de Python
└── README.md
```

## Instalación

Requiere Python 3.10 o superior.

```bash
python -m venv .venv
source .venv/Scripts/activate   # Git Bash en Windows
pip install -r requirements.txt
```
