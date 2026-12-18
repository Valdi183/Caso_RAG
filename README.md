# Caso_RAG

Asistente RAG sobre historia económica de los siglos XX y XXI (caso práctico *La memoria económica*).

Responde en español a preguntas sobre historia económica desde 1900 con **solo** la evidencia de sus fuentes locales (345 documentos y 40 indicadores estadísticos), cita cada afirmación y, si la evidencia no basta, responde «No dispongo de evidencia suficiente para responder».

| Documentación técnica | Dónde |
|---|---|
| Diagrama de arquitectura | [Arquitectura](#arquitectura) · [docs/presentacion/arquitectura_rag.png](docs/presentacion/arquitectura_rag.png) · [abrir la presentación en HTML](https://htmlpreview.github.io/?https://github.com/Valdi183/Caso_RAG/blob/main/docs/presentacion/arquitectura_rag.html) |
| Justificación de las decisiones | [Decisiones de diseño](#decisiones-de-diseño) |
| Inventario de fuentes | [docs/inventario_fuentes.md](docs/inventario_fuentes.md) (URL, fecha de descarga, licencia) |
| Ingesta | [Adquisición](#adquisición-de-datos), [Normalización](#normalización-de-series) e [Indexación](#indexación-del-corpus-documental) |
| Recuperación y generación | [Orquestador](#orquestador-preguntas-y-respuestas) |
| Configuración del LLM | [Instalación](#instalación) (`.env`) y [src/orquestador/llm.py](src/orquestador/llm.py) |
| Pruebas y evaluación | [Pruebas](#pruebas), [Evaluación](#evaluación-del-asistente) |
| Limitaciones | [Limitaciones](#limitaciones) |

## Arquitectura

![Arquitectura del RAG](docs/presentacion/arquitectura_rag.png)

**[▶ Abrir la presentación en HTML](https://htmlpreview.github.io/?https://github.com/Valdi183/Caso_RAG/blob/main/docs/presentacion/arquitectura_rag.html)** (en local: abrir [docs/presentacion/arquitectura_rag.html](docs/presentacion/arquitectura_rag.html) con el navegador)

- **Preparación (una vez, sin conexión durante el uso):** las fuentes se descargan con su URL, fecha, hash y licencia. Las series (CSV, Excel y ZIP de Banco Mundial, Eurostat, FMI, FRED, Maddison y JST) se normalizan en **SQLite**; los textos (PDF, TXT y artículos de Wikipedia) se extraen, se dividen en fragmentos de ~250 tokens y se indexan en **Chroma** con `multilingual-e5-base`, calculado en local.
- **Cada pregunta:** ① el LLM la interpreta y devuelve un plan en JSON; ② el código recupera fragmentos (Chroma) y series (SQLite) y calcula variaciones, comparaciones y periodos comunes; ③ el LLM redacta solo con esa evidencia numerada, citando `[D#]` (series) y `[T#]` (textos); ④ el código comprueba las cifras y las citas y el LLM revisa la respuesta. Si no hay evidencia, se abstiene.
- **Un único LLM** (`gpt-5.4-mini` por API de OpenAI) que solo interpreta, redacta y revisa: sin herramientas, sin búsqueda web y con `store=False`. La imagen se edita en [docs/presentacion/arquitectura_rag.html](docs/presentacion/arquitectura_rag.html).

## Decisiones de diseño

| Decisión | Por qué |
|---|---|
| **Dos bases: SQLite para las cifras y Chroma para los textos** | Las cifras no se buscan por parecido: se consultan por indicador, país y año, y cada valor guarda la celda exacta de su fichero original. Los cálculos se hacen en código sobre esos valores (el enunciado exige consultas reproducibles); los textos sí se buscan por significado |
| **Todas las fuentes de un mismo concepto, con una de referencia** | Banco Mundial, Eurostat, JST o FMI miden a veces lo mismo con otra definición. Se recuperan todas (no se elige una en silencio), se marca una serie de referencia por concepto y país (Eurostat en la UE, después Banco Mundial…) y se omiten las que coinciden con ella. Unidad, medida (media anual, fin de año) y año base van en cada bloque de evidencia, para no mezclar nominal y real |
| **Embeddings locales `multilingual-e5-base`** | Gratis, sin conexión y con buen rendimiento en español; 512 tokens de contexto. Se calculan una vez y se guardan en caché |
| **Corpus en español** | Indicación del profesor: un solo idioma en los embeddings evita conciliar textos en inglés y en español. Las preguntas en otro idioma las traduce el planificador |
| **Fragmentos de ~250 tokens cortados en párrafos, con título y fecha** | Lo bastante cortos para ser precisos y lo bastante largos para conservar el contexto; la cabecera del documento evita fragmentos huérfanos. Se recuperan además los fragmentos vecinos de los mejores resultados |
| **Varias búsquedas por pregunta, fusionadas por rangos (RRF)** | Una pregunta compleja («diferencias entre 1929 y 2008») necesita búsquedas distintas; el planificador las escribe en español y con los términos que usan los documentos |
| **Cálculos hechos por código, no por el LLM** | Variaciones, medias, periodos comunes, devaluaciones, crecimiento por habitante y comparaciones entre países llegan ya calculados como evidencia citable; el modelo no hace aritmética |
| **Verificación después de redactar** | Reglas sin coste (cada cifra en el bloque que cita, tendencias, sentido de las devaluaciones) y una revisión del mismo LLM que corrige si hace falta. Una respuesta sin citas válidas se convierte en abstención |
| **Abstención con frase fija** | El requisito prioritario del enunciado: si nada de la evidencia responde, «No dispongo de evidencia suficiente para responder»; si solo responde una parte, la respuesta lo distingue |
| **Un único LLM, `gpt-5.4-mini`, por API** | Buena calidad en español con latencia (6–12 s) y coste (1,5–3 céntimos por pregunta) adecuados para la demo; un modelo local de calidad similar exigiría una GPU para responder con esa latencia. El acceso está aislado en una clase: cambiar de proveedor es una clase nueva |
| **Procedencia en cada paso** | Manifiesto con URL, fecha, tamaño, SHA-256 y licencia de cada fichero; cada fragmento con su documento y página o párrafo; cada cifra con su celda. La interfaz muestra el texto exacto que se envía al LLM y el registro de auditoría guarda cada consulta |

## Estructura del proyecto

```text
Caso_RAG/
├── config/
│   ├── fuentes.yaml      # Registro de fuentes descargables (URL, institución, licencia)
│   ├── wikipedia.yaml    # Artículos de Wikipedia elegidos, por hito
│   ├── fuentes_wikipedia.yaml  # Sus entradas del registro (generado, revisiones fijadas)
│   ├── indicadores.yaml  # Catálogo de indicadores: unidad, precios, año base, origen
│   └── ambitos.yaml      # Nombres de agregados y composición de los de Eurostat
├── data/
│   ├── raw/          # Fuentes originales sin modificar + manifiesto.csv de procedencia
│   │   ├── documentos/   # PDF, TXT y HTML del corpus documental
│   │   ├── wikipedia/    # Artículos de Wikipedia (JSON de la API, revisión fija)
│   │   └── restringido/  # Fuentes sin permiso de redistribución (no se versiona)
│   └── processed/    # economia.sqlite, chroma/ y textos/ (generados, no se versionan)
├── docs/             # Inventario de fuentes, evaluaciones y diagrama de arquitectura (presentacion/)
├── notebooks/        # Exploración y análisis
├── src/
│   ├── adquisicion/  # Descarga de fuentes y manifiesto
│   ├── preparacion/  # Normalización a SQLite
│   ├── indexacion/   # Extracción de texto, fragmentación y base vectorial (Chroma)
│   ├── orquestador/  # Plan de la consulta, recuperación, respuesta citada con el LLM
│   ├── evaluacion/   # Cobertura de las fuentes y evaluación del asistente
│   └── demo/         # Aplicación de la demo: servidor FastAPI y página web
├── tests/            # Pruebas automáticas y batería de evaluación
├── rag.py            # Código de referencia del profesor (punto de partida)
├── requirements.txt  # Dependencias de Python
└── README.md
```

## Instalación

Requiere Python 3.12 (las versiones de `requirements.txt` están fijadas y verificadas con ella).

```bash
python -m venv .venv
source .venv/Scripts/activate   # Git Bash en Windows
pip install -r requirements.txt
cp .env.ejemplo .env            # y poner en .env la clave de la API de OpenAI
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

**Todo el corpus documental está en español** (por indicación del profesor: el embedding se hace sobre un único idioma y no hay que conciliar textos en inglés y en español). Lo forman 18 documentos primarios, clasificados por los cinco hitos del anexo 2 del enunciado (campo `hitos` de cada entrada en `fuentes.yaml`), y 327 artículos de la Wikipedia en español, que cubren todos los hitos. El texto se extrae en la fase de indexación.

- **10 en PDF**: informes del Banco de España y del BCE, el Plan de Estabilización de 1959, los Pactos de la Moncloa y la adhesión a la CEE.
- **8 en TXT** (*discursos y documentos de política económica*, anexo 1): la Ley de Reforma Agraria de 1932 y el decreto de expropiación petrolera de México de 1938 (h1–h2), el Título VII de la Constitución de 1978 con el artículo 135 reformado en 2011 (h3, h5), el título de política económica y monetaria del Tratado de Funcionamiento de la UE (h4, h5) y cuatro declaraciones de George W. Bush sobre el rescate financiero de 2008 en su traducción oficial (h5). Proceden de Wikisource: se descarga el texto plano (wikitexto, `action=raw`) de una revisión fijada y se cita su enlace permanente. Son textos legales u oficiales, sin derechos de autor (art. 13 de la LPI; obras del Gobierno de EE. UU.). Las series numéricas no dependen del idioma y se conservan todas.

### Artículos de Wikipedia

Complementan los documentos primarios (son fuentes terciarias: para los hechos clave conviene citar el documento original cuando exista). Solo de la Wikipedia en español. Se eligen a mano, por hito, en [config/wikipedia.yaml](config/wikipedia.yaml):

```bash
python -m src.adquisicion.wikipedia                   # genera config/fuentes_wikipedia.yaml
python -m src.adquisicion.descargar                   # descarga los artículos nuevos
python -m src.adquisicion.wikipedia --explorar "Categoría:Crisis económicas"   # buscar candidatos
python -m src.adquisicion.wikipedia --explorar "deuda soberana" --idioma es
```

- El script resuelve cada título con la API de MediaWiki (sigue redirecciones; descarta desambiguaciones y títulos inexistentes, e informa de ellos) y **fija la revisión** del artículo: Wikipedia cambia a diario y así la descarga es reproducible. Al volver a ejecutarlo conserva las revisiones ya fijadas; `--actualizar` las mueve a la vigente.
- Cada entrada cita el enlace permanente de la revisión (`url`) y descarga la respuesta **JSON** de la API para esa revisión (`url_descarga`, `action=parse`): el HTML del artículo en `parse.text`, con título, `pageid`, `revid`, secciones y categorías. Licencia CC BY-SA 4.0.
- Al indexar se quitan fichas, tablas, imágenes, llamadas a notas, avisos («[cita requerida]») y las secciones finales (Referencias, Véase también, Enlaces externos…).

## Normalización de series

```bash
python -m src.preparacion.normalizar   # construye data/processed/economia.sqlite (~15 s)
python -m pytest tests                 # verifica la trazabilidad contra los ficheros originales
```

El script lee los originales de `data/raw/` y los carga en una base SQLite con un esquema común:

| Tabla | Contenido |
|---|---|
| `fuentes` | Procedencia de cada fichero: institución, URL, fecha de descarga, SHA-256, licencia |
| `indicadores` | Qué mide cada serie: concepto, unidad, nominal/real, año base, definición, transformación, `medida` (media anual, fin de año, trimestral anualizada…) y `prioridad` (1 = serie de referencia de su concepto, ámbito y frecuencia) |
| `ambitos` | Países (código ISO alfa-3, nombre en español) y agregados de cada fuente |
| `composicion` | Países que forman cada agregado (regiones del Banco Mundial y Maddison, zona euro y UE de Eurostat) |
| `observaciones` | Un valor por indicador, ámbito y periodo, con su ubicación exacta en el fichero original |
| `v_observaciones` | Vista que une todo lo anterior: cada cifra con su unidad y su procedencia |

Criterios de diseño:

- **Un indicador pertenece a una sola fuente.** Si varias fuentes miden lo mismo, son indicadores distintos con el mismo `concepto` (p. ej. `Desempleo` en Banco Mundial, Eurostat y JST). Así se pueden mostrar todas las cifras y sus diferencias sin elegir una en silencio.
- **Los agregados no se fusionan.** La zona euro del Banco Mundial (`WB:EMU`) y la de Eurostat (`ESTAT:EA21`) tienen composición y metodología distintas; los países sí se comparten mediante su código ISO.
- **Una serie de referencia por concepto y país.** Todas las fuentes se conservan, pero la de menor `prioridad` (Eurostat para la UE, después el Banco Mundial, JST y FMI) se presenta como referencia y las demás como contraste; si una coincide con la de referencia (diferencia media < 0,3), se omite con un aviso. Así no aparecen dos cifras distintas de la misma variable sin explicar.
- **Frecuencia trimestral solo donde aporta**: el crecimiento del PIB de EE. UU. (FRED, `A191RL1Q225SBEA`, % trimestral anualizado) se usa solo si la pregunta pide trimestres; la respuesta advierte de que la tasa está anualizada.
- **Los datos ausentes no se cargan**; nunca se convierten en ceros.
- **Las transformaciones son explícitas** y se limitan a las declaradas en `indicadores.yaml` (solo en tres indicadores de JST).
- **La base no se versiona**: se reconstruye en segundos a partir de `data/raw/`, que sí está en el repositorio.

Los tests comprueban, para una muestra de cada indicador, que el valor de la base coincide con la celda original indicada en `ubicacion` (o se reproduce aplicando la transformación declarada), y que los ficheros no han cambiado desde su descarga.

## Indexación del corpus documental

```bash
python -m src.indexacion.indexar                  # construye data/processed/chroma (~20 min la primera vez)
python -m src.indexacion.buscar "¿Por qué abandonó Nixon la convertibilidad del dólar?"
python -m src.indexacion.buscar "inflación y salarios" --hito h3 -k 8
```

El script extrae el texto de los 345 documentos (18 primarios y 327 artículos de Wikipedia), lo divide en unos 7.100 fragmentos y guarda sus embeddings en una base vectorial **Chroma** con la procedencia de cada fragmento. Igual que la SQLite, la base no se versiona (incluye texto de fuentes restringidas) y se reconstruye desde `data/raw/`. La primera ejecución descarga el modelo de embeddings (~1 GB, en una revisión fija) y calcula todos los vectores, entre 20 minutos y 2 horas en CPU según el equipo (enchufado a la corriente; con batería va mucho más lento). Los guarda en una caché (`data/processed/cache_embeddings.sqlite`, indexada por el hash de modelo + revisión + texto) por tandas de 512: se puede interrumpir y reanudar, y las siguientes reconstrucciones solo calculan los fragmentos nuevos o modificados: segundos si no ha cambiado nada. Después la búsqueda funciona sin conexión.

| Paso | Cómo |
|---|---|
| Extracción PDF | PyMuPDF, página a página. Se quitan cabeceras y pies repetidos, líneas de índice y guiones de corte de línea; se recuperan las cifras que algunas tipografías codifican en la zona Unicode de uso privado (FCIC) y se reparan las ligaduras partidas («fi nancial» → «financial», solo si la palabra unida existe en el corpus) |
| Control de legibilidad | Proporción de palabras funcionales (*the*, *of*, *de*, *la*…): 0,2–0,5 en prosa, < 0,03 en texto con la codificación rota. Si una página baja de 0,10 se prueba pypdf y se queda el texto más legible (hay PDF cuya tipografía PyMuPDF decodifica mal: «History of the Eighties» sale como «ristory2of2the2iighties»); si aun así es ilegible, se descarta y se informa |
| Limpieza de caracteres | Ligaduras Unicode («Gráﬁco» → «Gráfico»), caracteres de control y guiones blandos, en todos los formatos |
| Extracción HTML | trafilatura (solo el contenido principal), más un filtro de los avisos y enlaces de navegación de cada web (el corpus actual no tiene documentos HTML; se conserva para añadirlos) |
| Extracción Wikipedia (JSON) | Del HTML de `parse.text` se quitan fichas, tablas, imágenes, llamadas a notas, avisos («[cita requerida]») y las secciones finales (Referencias, Véase también…); después se toman los párrafos y elementos de lista en orden, sin trafilatura (sus heurísticas descartaban listas y párrafos con muchos enlaces) |
| Extracción TXT | Wikitexto de Wikisource (`marcado: wikitexto`): se quitan plantillas (cabecera de navegación, licencia), notas `<ref>`, categorías y el marcado de negrita, cursiva y enlaces (queda el texto visible); `{{Artículo\|128}}` pasa a «Artículo 128» y las listas numeradas se numeran como en la página. Cada línea es un párrafo. Otros TXT: el texto entero, o el que hay entre las marcas de Project Gutenberg si las tiene |
| Fragmentación | Medida en **tokens del propio modelo**, no en caracteres (un texto con cifras o siglas tiene el doble de tokens por carácter que la prosa): ~250 tokens de objetivo, cortando al final de un párrafo siempre que se puede, y un máximo de 512 menos la cabecera. Si un párrafo es más largo, se corta entre oraciones y se repiten las últimas (~50 tokens) en el fragmento siguiente. Se descartan las tablas de cifras (menos de un 40 % de letras; las cifras se consultan en la SQLite) y el texto ilegible. La indexación se detiene si algún fragmento fuera a truncarse |
| Embeddings | `intfloat/multilingual-e5-base` (768 dimensiones, hasta 512 tokens, multilingüe). Cada fragmento se codifica precedido del título, el autor y la fecha del documento, para que conserve su contexto |
| Base vectorial | Chroma, distancia coseno, colección `corpus`. Se construye en una colección temporal que sustituye a la anterior solo al terminar |
| Búsqueda | Similitud coseno sobre el corpus en español, con filtros opcionales por hito y por documento |

Cada fragmento guarda como metadatos el documento (`fuente_id`, título, autor, institución, fecha), el idioma, los hitos (`hitos` y un booleano `h1`…`h5` para filtrar), la ubicación (`página 12`, `páginas 12–13` o `párrafos 3–5`), la URL, la fecha de descarga y la licencia. El texto extraído de cada documento se guarda en `data/processed/textos/` con la misma numeración, para revisar cualquier evidencia a mano.

Los tests (`tests/test_corpus.py`) comprueban que la base está al día con `data/raw/`, que cada línea de cada fragmento es texto literal de la página o párrafo indicado, que los metadatos coinciden con el registro, que ningún fragmento supera los 512 tokens del modelo ni es ilegible, que todo el corpus está en español y que una batería de preguntas (al menos una por hito) recupera el documento esperado.

## Orquestador: preguntas y respuestas

```bash
python -m src.orquestador "¿Qué medidas de moderación salarial incluyeron los Pactos de la Moncloa?"
python -m src.orquestador "¿Cómo evolucionó la deuda pública de Grecia entre 2007 y 2015?" --detalle
```

Un único LLM por API (OpenAI, `gpt-5.4-mini` por defecto; se configura en `.env`) que **solo interpreta la pregunta y redacta la respuesta**: las llamadas no activan herramientas ni búsqueda web y se hacen con `store=False`. La recuperación es local. El acceso al modelo está aislado en [src/orquestador/llm.py](src/orquestador/llm.py): cambiar de proveedor es añadir una clase con el método `completar`.

| Paso | Qué hace |
|---|---|
| 1. Planificar (LLM) | Clasifica la pregunta (`datos`, `texto`, `mixta`, `fuera_de_ambito` o `ambigua`: sin país, fecha ni episodio identificable, como «¿Qué pasó en la crisis?», se responde con una frase fija que pide concretar), la descompone en 1–6 búsquedas en español (así se traducen también las preguntas en otro idioma), fija la `ventana` (el periodo exacto que se pregunta, distinto del contexto que se recupera) y si pide datos `trimestral`es, nombrando los episodios, medidas y términos concretos que probablemente traten los documentos (p. ej. «whatever it takes», OMT): su conocimiento solo orienta la búsqueda, la respuesta usa únicamente lo recuperado y elige las series del catálogo de la base de datos: concepto, ámbitos y años. Si la pregunta pide análisis (`analisis: true`), amplía el periodo y añade series y países relacionados: para analizar, cuantos más datos mejor. Responde en JSON; el código valida el plan y corrige lo que no encaja |
| 2a. Recuperar documentos | Siempre, también en las preguntas de cifras (`datos`), para explicar sus picos y giros. Una búsqueda en Chroma por subpregunta (6 fragmentos), combinadas por rangos recíprocos (RRF) hasta 10, con el primer resultado de cada búsqueda garantizado (la fusión premia lo que sale en varias búsquedas generales y perdería el único fragmento de una búsqueda concreta); los 3 mejores se amplían con el fragmento anterior y el siguiente de su documento, y se ordenan como en el texto |
| 2b. Recuperar cifras | SQLite: todas las fuentes que miden el concepto pedido (no se elige una en silencio), con unidad, institución y celda de origen. El concepto se acepta también por nombre o código de indicador (el planificador a veces los confunde). Más de 60 valores por serie se muestrean a intervalos regulares. Se avisa de los ámbitos o periodos sin datos |
| 2c. Análisis calculado | Sobre cada serie completa (antes de muestrear), el código calcula máximo, mínimo, media, desviación típica, variación total y tasa media anual compuesta, media por décadas y cambio de nivel más marcado (para periodizar en vez de resumir un siglo con una sola pendiente), picos y valles locales (años representativos de cada episodio), rachas, fases de subida y caída de las series de nivel (giros de más del 3 %, con el % de cada tramo: muestran recaídas como la de EE. UU. en 1937-38), mayor caída desde un máximo y año de recuperación (también si llega después del periodo consultado), tendencia de los 10 últimos años, la racha con la que acaba la serie y las rupturas de serie que marca la fuente. Entre países con el mismo indicador: cruces («España supera a Alemania en 2012»), recuento año a año con las excepciones («España por encima de Alemania en 1 de 6 años: solo en 2009») y diferencias en puntos (p. ej. el diferencial de tipos); en niveles, la proporción entre ambos a lo largo del periodo (máxima cercanía y distancia con su año, trayectoria por décadas y tendencia de los últimos 10 años), no solo en el último año. Entre conceptos distintos del mismo país: correlación en niveles y en variaciones anuales, con aviso de posible correlación espuria si solo la primera es apreciable. Con la ventana del plan, un bloque «Cálculos en el mismo periodo» da para todas las series los mismos años (inicio, fin, media, variación), el sentido correcto de las devaluaciones (42 → 60 pesetas por dólar: la peseta se deprecia un 30 %, el dólar se encarece un 42,9 %) y el crecimiento por habitante a partir del PIB y la población. Van en la evidencia como «Resumen calculado» y bloques de comparaciones y relaciones, citables. Cada serie indica su medida y si es de referencia o de contraste, y un aviso de territorio en los países con fronteras cambiantes (Alemania, URSS, Yugoslavia, Checoslovaquia) |
| 3. Responder (LLM) | Redacta en español solo con la evidencia numerada (`[D1]` series, `[T1]` fragmentos), citando cada afirmación; si dos fuentes difieren, muestra ambas; si discrepan en una cifra, prevalece la serie de la base, después el documento oficial o primario y por último Wikipedia (cada fragmento lleva en su cabecera de qué tipo es). En las preguntas de análisis interpreta (tendencias, comparaciones, relaciones con los hechos de los documentos) separando el dato de la interpretación, y distingue la evolución observada tras una política de su efecto (solo atribuye efectos si los documentos los evalúan). Redondea con criterio, en formato español, y avisa de que las medias anuales de variables financieras suavizan los picos, y si se pregunta qué cabe esperar extrapola con cautela, sin dar cifras futuras como datos. Si la evidencia no responde directamente a nada de lo preguntado: «No dispongo de evidencia suficiente para responder». La extensión es proporcional a la pregunta: 1-3 frases para un dato, 80-200 palabras para una pregunta general y hasta 350 si pide análisis. Extensión breve, como pidió el profesor: como máximo unas 110 palabras sin contar las citas (7-8 líneas en pantalla), priorizando la respuesta directa, las 2-3 cifras clave y la causa de cada giro. Se transmite en *streaming* |
| 4. Revisar (código) | Si la respuesta pasa de 140 palabras (unas 10 líneas), una segunda llamada la condensa conservando citas y cifras; si la versión condensada pierde o inventa citas, se mantiene la original. Si empieza negando la evidencia («No hay evidencia directa de…») y añade contexto cercano, se le pide al modelo que decida entre responder empezando por lo que sí responde o abstenerse con la frase sola; si insiste, se deja la abstención. Si la respuesta cita tipos de interés, tipos de cambio o el petróleo y no advierte de cómo se miden, se añade una nota fija según su `medida`: las medias anuales suavizan los picos de las crisis y los valores de fin de año no muestran lo ocurrido durante el año. Los porcentajes y puntos con dos decimales se redondean a uno (salvo los menores de 1, donde el segundo decimal distingue). Se descartan las citas a bloques inexistentes y una respuesta sin ninguna cita válida se convierte en abstención. Si la respuesta contiene letras de otro alfabeto (fallo ocasional del modelo), se regenera una vez; si la nueva versión las repite, una llamada corta sustituye solo esas palabras por su equivalente en español y, si aun así quedan, se eliminan. Si la serie citada lleva aviso de territorio y la respuesta no lo dice, se añade una nota fija (p. ej. Alemania en Maddison: fronteras actuales). La lista de fuentes (título, ubicación, URL, fecha de descarga) la genera el código a partir de las citas, no el LLM |
| 5. Verificar cifras ([verificar.py](src/orquestador/verificar.py)) | Reglas sin coste: cada cifra de la respuesta debe estar en los bloques que cita (con tolerancia de redondeo, o como diferencia, cociente o variación de dos cifras citadas; «€110bn» de la fuente equivale a «110.000 millones»); los verbos de tendencia («subió», «cayó») deben coincidir con el signo de la serie en ese tramo; el sentido de las devaluaciones; la advertencia de tasa anualizada en los trimestres de EE. UU.; y el formato español de los números. Con `VERIFICAR_LLM=si` en `.env` (por defecto), una llamada revisa además la respuesta contra los bloques citados y, si encuentra problemas, otra la corrige; la corrección solo se acepta si mantiene citas válidas y no se convierte en abstención. Con `VERIFICAR_LLM=no` los problemas de las reglas quedan como avisos visibles |

Las preguntas fuera de ámbito se abstienen sin recuperar nada. Con el modelo de embeddings ya cargado, una pregunta tarda unos 6–12 s (≈2 s el plan, <0,3 s la recuperación, 2–4 s la respuesta y 3–7 s la verificación con el LLM) y consume unos 13.000 tokens: entre 1,5 y 3 céntimos con `gpt-5.4-mini` (unos 1,4 sin la verificación con el LLM). La primera pregunta de cada sesión añade ~10 s de carga del modelo de embeddings.

Los tests (`tests/test_orquestador.py`) sustituyen el LLM por uno simulado (sin red ni coste) y comprueban la validación del plan, la consulta de cifras con todas sus fuentes, la ampliación con vecinos, la conversión en abstención de las respuestas sin citas válidas y que las preguntas fuera de ámbito no llegan a la segunda llamada.

## Aplicación de la demo

```bash
python -m src.demo                 # abre http://127.0.0.1:8000 en el navegador
python -m src.demo --puerto 8080 --no-abrir
```

Servidor **FastAPI** con una página web propia (HTML, CSS y JavaScript sin librerías externas: funciona sin internet salvo la llamada al LLM). Solo escucha en `127.0.0.1`, así que no queda expuesto a la red del laboratorio. Al arrancar carga el modelo de embeddings, para que la primera pregunta no espere ~10 s.

- **Respuesta en vivo**: la página recibe por *Server-Sent Events* cada fase (interpretar → recuperar → redactar → verificar) y la respuesta según se escribe; al final se sustituye por la versión verificada.
- **Citas clicables** (`[D1]` series, `[T1]` documentos) que resaltan su fuente: título, ubicación (página o párrafo), institución, URL y fecha de descarga.
- **Gráficos de las series citadas**, dibujados con los valores de la SQLite (no los genera el LLM), uno por unidad y recortados al periodo que se pregunta. Escala logarítmica si una serie es decenas de veces otra, y logarítmica simétrica (conserva el signo y el cero) si hay valores extremos y negativos, como una hiperinflación junto a años de deflación. Las cifras grandes se abrevian en español: «mil», «M», «mil M» y «bill.».
- **Trazabilidad**: desplegables con el plan, toda la evidencia recuperada y **el texto exacto que se envía al LLM** en cada llamada; tiempos por fase, tokens y coste.
- **Registro de auditoría**: cada consulta se añade a `data/registro/consultas.jsonl` (pregunta, respuesta, fuentes, plan, avisos, tiempos, coste y lo enviado al LLM). El enlace del pie descarga el registro en CSV para Excel (UTF-8, separador «;»), base para la plantilla de las cinco respuestas de la demostración.
- **Comodidad para la presentación**: modo oscuro (por defecto) o claro, con un botón que recuerda la elección; un cronómetro mientras se espera; un sello que indica si las cifras se han verificado, corregido o tienen avisos; las consultas anteriores se pliegan en su título; al pasar el ratón por un gráfico, una guía vertical muestra el valor de cada serie en ese año; un botón copia la respuesta con sus fuentes (para la plantilla de la entrega); y el pie suma las consultas y el coste de la sesión.
- Los ejemplos de la portada muestran lo que distingue al sistema: hiperinflación con escala simétrica, devaluación bien calculada, premisa falsa corregida, abstención sin datos y comparación en el mismo periodo.
- `/?q=pregunta` abre la página con esa pregunta ya lanzada; `/docs` documenta la API.

Los tests (`tests/test_demo.py`) usan un LLM simulado: comprueban el flujo de eventos, los gráficos, lo enviado al LLM y el registro con su exportación.

## Evaluación del asistente

```bash
python -m src.evaluacion.evaluar --juez                    # las 66 preguntas → docs/evaluacion.md y .jsonl
python -m src.evaluacion.evaluar --conjunto analisis       # solo las de análisis y las trampas de abstención
python -m src.evaluacion.evaluar --solo u08 a03 --etiqueta prueba
```

Hace cada pregunta al asistente completo y mide la respuesta (no solo la recuperación, que mide `cobertura.py`). Usa las 51 preguntas de [tests/preguntas_cobertura.yaml](tests/preguntas_cobertura.yaml) y 15 de [tests/preguntas_analisis.yaml](tests/preguntas_analisis.yaml): 10 de análisis (tendencias, rachas, recuperaciones, comparación de países, relación entre variables, qué cabe esperar), una de previsión imposible («¿cuál será la inflación exacta en 2030?») y 4 trampas de abstención (anacronismo, país sin datos, fuera de ámbito, dato local inexistente).

| Métrica | Cómo se mide |
|---|---|
| Comportamiento correcto | Abstenerse en las preguntas sin respuesta en las fuentes; responder en las demás; en las de previsión, responder con cautela explícita |
| Claves | Hechos esperados (fechas, nombres, cifras) presentes en la respuesta |
| Citas y frases sin cita | Citas válidas a la evidencia; frases de más de 5 palabras sin ninguna |
| Cifras no localizadas | Números de la respuesta que no están en la evidencia ni en la pregunta (admite redondeos). Suelen ser cálculos legítimos (diferencias, sumas); es la lista que hay que revisar a mano |
| Juez LLM (`--juez`) | El mismo modelo puntúa de 1 a 5 fidelidad, completitud y análisis. Orientativo: no es una referencia independiente |
| Latencia y coste | Tiempo total por pregunta y coste estimado por tokens |

Resultados con `gpt-5.4-mini` ([docs/evaluacion_base.md](docs/evaluacion_base.md): antes de la capa de análisis; [docs/evaluacion.md](docs/evaluacion.md): con ella, 9 de diciembre; [docs/evaluacion_final.md](docs/evaluacion_final.md): **versión entregada**, 18 de diciembre, tras ampliar el corpus, las series, los cálculos y las reglas con las pruebas manuales):

| | Base | Con análisis | Final |
|---|---|---|---|
| Comportamiento correcto | 66/66 | 65/66 (x01: corregido después con un ejemplo en la regla de abstención; 3 de 3 pasadas correctas) | 64/66 (u08 y u20, casos límite: repetidas dos veces, u08 responde 2 de 2 y u20 1 de 2) |
| Abstenciones correctas (preguntas sin respuesta) | 7/7 | 6/7 | 7/7 |
| Abstenciones indebidas | 0/58 | 0/58 | 2/58 |
| Claves en la respuesta (media) / respuestas con todas | 0,80 / 45 % | 0,86 / 57 % | 0,84 / 56 % |
| Frases sin cita por respuesta (media) | 0,60 | 0,71 | 0,21 |
| Respuestas con cifras no localizadas en la evidencia | 12 % | 18 % | 9 % |
| Juez: fidelidad / completitud / análisis | 4,81 / 4,66 / 4,60 | 4,80 / 4,73 / 4,70 | 4,75 / 4,57 / 4,10 |
| Latencia mediana / máxima | 4,1 s / 12,6 s | 5,2 s / 12,9 s | 6,4 s / 18,3 s |
| Coste por pregunta | 0,78 céntimos | 0,99 céntimos | 1,74 céntimos |

La versión final cita mejor: hay menos frases sin cita y menos cifras sin localizar, y responde bien todas las preguntas de análisis (11/11). A cambio es más lenta y más cara, porque las reglas de redacción y revisión han crecido. También es más prudente: en las preguntas al límite tiende a abstenerse en vez de dar una respuesta parcial. El juez puntúa el análisis más bajo, pero es una nota orientativa sobre solo 10 preguntas y la da el mismo modelo.

Las claves que faltan son sobre todo detalles que no llegan a recuperarse (p. ej. «Kaplan», «whatever it takes»): el margen de mejora está en la recuperación, no en el modelo. El modelo es no determinista: las preguntas al límite (respuesta parcial o abstención) pueden cambiar de una ejecución a otra, por eso las correcciones se comprueban con varias pasadas.

## Cobertura de la documentación

Antes de construir la base vectorial conviene saber si la documentación permite responder a las preguntas del caso. [tests/preguntas_cobertura.yaml](tests/preguntas_cobertura.yaml) reúne 51 preguntas (20 del equipo, 28 propias por hito y 3 cuya respuesta **no** está en el corpus, para comprobar que el asistente dice que no lo sabe). Cada una enumera las **claves** que debe contener el texto (fechas, nombres, cifras, con sus formas alternativas) y los **datos** que debe tener la SQLite (indicador, ámbito y años).

```bash
python -m src.evaluacion.cobertura                   # ¿está la información? (sin embeddings ni API) → docs/cobertura_texto.md
python -m src.evaluacion.cobertura --modo busqueda   # ¿la encuentra el buscador? (k = 10)    → docs/cobertura_busqueda.md
```

- **Modo texto**: busca las claves en el texto extraído del corpus. Una clave solo cuenta si aparece en los 2 documentos que reúnen más claves de la pregunta (un «1944» suelto no prueba nada). Un ❌ indica con seguridad que el dato falta; un ✅ es una cota optimista.
- **Modo búsqueda**: busca las claves en los fragmentos que devuelve el buscador; muestra además la similitud máxima, útil para fijar el umbral a partir del cual el asistente debe responder «no tengo información».
- No evalúa la redacción del LLM: eso requiere generar las respuestas.

## Pruebas

```bash
python -m pytest tests          # 128 pruebas; el LLM se sustituye por uno simulado: sin red ni coste
```

| Fichero | Qué comprueba |
|---|---|
| [tests/test_trazabilidad.py](tests/test_trazabilidad.py) | Cada cifra de la SQLite coincide con su celda original y los ficheros no han cambiado desde su descarga (hash) |
| [tests/test_corpus.py](tests/test_corpus.py) | La base vectorial está al día, cada fragmento es texto literal de su página, ninguno supera los 512 tokens y una batería de preguntas recupera el documento esperado |
| [tests/test_orquestador.py](tests/test_orquestador.py) | Plan, recuperación de series con todas sus fuentes, cálculos (periodo común, devaluaciones, por habitante), abstenciones y notas fijas |
| [tests/test_verificar.py](tests/test_verificar.py) | El verificador detecta cifras no citadas, tendencias contrarias a la serie, devaluaciones al revés y formato no español, y acepta redondeos y operaciones simples |
| [tests/test_demo.py](tests/test_demo.py) | Flujo de la aplicación web, gráficos, texto enviado al LLM y registro de auditoría |

Además, la [evaluación del asistente](#evaluación-del-asistente) hace 66 preguntas reales al sistema completo (incluidas trampas de abstención) y la [cobertura](#cobertura-de-la-documentación) mide si el corpus contiene las respuestas.

## Limitaciones

- **El LLM necesita conexión y es no determinista.** La recuperación es local, pero interpretar, redactar y revisar requieren la API de OpenAI; la misma pregunta puede dar respuestas algo distintas, sobre todo en los casos límite entre responder en parte y abstenerse.
- **La verificación no es total.** Comprueba cifras, citas, tendencias y devaluaciones, y el LLM revisa el resto; pero que cada frase interpretativa esté respaldada por el texto citado lo juzga el mismo modelo, no una regla.
- **Corpus documental con mucho peso de Wikipedia** (327 de 345 documentos, fuente terciaria). Los documentos primarios (bancos centrales, leyes, tratados, discursos) son 18 y cubren sobre todo España y Europa. Algunos temas no tienen artículo en la Wikipedia en español (p. ej. la Gold Reserve Act o el Kurzarbeit).
- **Datos anuales y nacionales.** Salvo el PIB trimestral de EE. UU., las series son anuales: los picos dentro del año (tipos de interés en una crisis) quedan suavizados y se avisa de ello. No hay datos regionales ni provinciales (el asistente se abstiene). Antes de 1960 la cobertura depende de Maddison y JST, con menos países.
- **Recuperación imperfecta.** Algunos detalles concretos que están en el corpus no siempre llegan a la evidencia (son las claves que faltan en la evaluación); entonces la respuesta es menos completa, no inventada.
- **Evaluación con juez del mismo modelo:** las notas del juez son orientativas, no una referencia independiente.
- **Reproducción:** la primera indexación tarda de 20 minutos a 2 horas en CPU, y las fuentes no redistribuibles deben descargarse con el script (no están en el repositorio).
