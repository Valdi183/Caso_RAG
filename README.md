# Caso_RAG

Asistente RAG sobre historia económica de los siglos XX y XXI (caso práctico *La memoria económica*).

## Estructura del proyecto

```text
Caso_RAG/
├── config/
│   ├── fuentes.yaml      # Registro de fuentes descargables (URL, institución, licencia)
│   ├── indicadores.yaml  # Catálogo de indicadores: unidad, precios, año base, origen
│   └── ambitos.yaml      # Nombres de agregados y composición de los de Eurostat
├── data/
│   ├── raw/          # Fuentes originales sin modificar + manifiesto.csv de procedencia
│   │   ├── documentos/   # PDF, TXT y HTML del corpus documental
│   │   └── restringido/  # Fuentes sin permiso de redistribución (no se versiona)
│   └── processed/    # economia.sqlite (generada, no se versiona)
├── docs/             # Documentación: arquitectura, decisiones, inventario de fuentes
├── notebooks/        # Exploración y análisis
├── src/
│   ├── adquisicion/  # Descarga de fuentes y manifiesto
│   └── preparacion/  # Normalización a SQLite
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

## Adquisición de datos

Las series se descargan **una sola vez, antes de usar la aplicación**; el asistente trabaja después solo con los ficheros locales (el caso no permite llamar a APIs durante la recuperación).

```bash
python -m src.adquisicion.descargar                  # descarga las fuentes que falten
python -m src.adquisicion.descargar --solo es_pib    # solo las fuentes indicadas
python -m src.adquisicion.descargar --forzar         # vuelve a descargarlo todo
```

- Las fuentes se declaran en [config/fuentes.yaml](config/fuentes.yaml). Para añadir una, basta con una nueva entrada.
- Los ficheros se guardan sin modificar en `data/raw/<institución>/`.
- [data/raw/manifiesto.csv](data/raw/manifiesto.csv) registra por cada fichero la URL de origen, la fecha de descarga (UTC), el tamaño, el hash SHA-256 y la licencia.
- Los ficheros ya descargados no se vuelven a pedir, para conservar su fecha de descarga original. Si cambia la URL de una fuente en el registro, se descarga de nuevo.
- **Licencias.** Solo se publican en el repositorio las fuentes de dominio público o con permiso explícito de reutilización. Las demás llevan `redistribuible: false`, se guardan obligatoriamente en `data/raw/restringido/` (excluida de git) y quien clone el repositorio las obtiene con el mismo script; el hash del manifiesto garantiza que son idénticas.

### Corpus documental

43 documentos (PDF, TXT y HTML) en inglés y español, clasificados por los cinco hitos del anexo 2 del enunciado (campo `hitos` de cada entrada en `fuentes.yaml`): discursos e informes de la Reserva Federal, el BCE, el Banco de España, la Comisión Europea, el FMI y el Gobierno de EE. UU., y textos sobre la historia económica de España (Plan de Estabilización, Pactos de la Moncloa, adhesión a la CEE). Las páginas HTML se guardan sin modificar; el texto se extrae en la fase de indexación.

## Normalización de series

```bash
python -m src.preparacion.normalizar   # construye data/processed/economia.sqlite (~15 s)
python -m pytest tests                 # verifica la trazabilidad contra los ficheros originales
```

El script lee los originales de `data/raw/` y los carga en una base SQLite con un esquema común:

| Tabla | Contenido |
|---|---|
| `fuentes` | Procedencia de cada fichero: institución, URL, fecha de descarga, SHA-256, licencia |
| `indicadores` | Qué mide cada serie: concepto, unidad, nominal/real, año base, definición, transformación |
| `ambitos` | Países (código ISO alfa-3, nombre en español) y agregados de cada fuente |
| `composicion` | Países que forman cada agregado (regiones del Banco Mundial y Maddison, zona euro y UE de Eurostat) |
| `observaciones` | Un valor por indicador, ámbito y periodo, con su ubicación exacta en el fichero original |
| `v_observaciones` | Vista que une todo lo anterior: cada cifra con su unidad y su procedencia |

Criterios de diseño:

- **Un indicador pertenece a una sola fuente.** Si varias fuentes miden lo mismo, son indicadores distintos con el mismo `concepto` (p. ej. `Desempleo` en Banco Mundial, Eurostat y JST). Así se pueden mostrar todas las cifras y sus diferencias sin elegir una en silencio.
- **Los agregados no se fusionan.** La zona euro del Banco Mundial (`WB:EMU`) y la de Eurostat (`ESTAT:EA21`) tienen composición y metodología distintas; los países sí se comparten mediante su código ISO.
- **Los datos ausentes no se cargan**; nunca se convierten en ceros.
- **Las transformaciones son explícitas** y se limitan a las declaradas en `indicadores.yaml` (solo en tres indicadores de JST).
- **La base no se versiona**: se reconstruye en segundos a partir de `data/raw/`, que sí está en el repositorio.

Los tests comprueban, para una muestra de cada indicador, que el valor de la base coincide con la celda original indicada en `ubicacion` (o se reproduce aplicando la transformación declarada), y que los ficheros no han cambiado desde su descarga.
