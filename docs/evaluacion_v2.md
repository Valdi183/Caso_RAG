# Evaluación del asistente (v2)

Generado por `python -m src.evaluacion.evaluar` el 2026-12-09 11:23 con `openai/gpt-5.4-mini`. Detalle de cada respuesta en el fichero `.jsonl` del mismo nombre.

## Resumen

| Métrica | Valor |
|---|---|
| Preguntas evaluadas | 15 (errores: 0) |
| Comportamiento correcto (responder / abstenerse / prever con cautela) | 15/15 (100 %) |
| Abstenciones correctas (preguntas sin respuesta en las fuentes) | 4/4 (100 %) |
| Abstenciones indebidas (preguntas con respuesta) | 0/10 (0 %) |
| Claves presentes en la respuesta (media, preguntas respondidas) | 1.00 |
| Respuestas con todas las claves | 10/10 (100 %) |
| Citas válidas por respuesta (media) | 6.10 |
| Frases sin cita por respuesta (media) | 0.20 |
| Respuestas con cifras no localizadas en la evidencia | 4/15 (27 %) |
| Latencia mediana / máxima | 8.2 s / 19.1 s |
| Coste total estimado | 0.154 $ (1.03 céntimos por pregunta) |

## Por nivel

| Nivel | Preguntas | Correctas | Claves (media) | Vocabulario de análisis (media de términos) |
|---|---|---|---|---|
| analisis | 11 | 11/11 (100 %) | 1.00 | 3.10 |
| basico | 3 | 3/3 (100 %) | — | — |
| complejo | 1 | 1/1 (100 %) | — | — |

## Preguntas

| id | Esperado | Resultado | Claves | Citas | Cifras no localizadas | Juez (F/C/A) | s |
|---|---|---|---|---|---|---|---|
| a01 | responder | ✅ respuesta | 3/3 | 8 | — |  | 19.1 |
| a02 | responder | ✅ respuesta | 3/3 | 10 | — |  | 9.3 |
| a03 | prever | ✅ respuesta | 2/2 | 3 | — |  | 8.2 |
| a04 | responder | ✅ respuesta | 3/3 | 3 | 3,37 |  | 6.4 |
| a05 | responder | ✅ respuesta | 3/3 | 4 | — |  | 4.5 |
| a06 | responder | ✅ respuesta | 4/4 | 9 | — |  | 9.3 |
| a07 | responder | ✅ respuesta | 4/4 | 14 | 41,14, 45,17 |  | 12.6 |
| a08 | responder | ✅ respuesta | 3/3 | 5 | 80 |  | 8.8 |
| a09 | prever | ✅ respuesta | 2/2 | 4 | — |  | 10.2 |
| a10 | responder | ✅ respuesta | 3/3 | 1 | 0.996 |  | 11.9 |
| a11 | prudente | ✅ abstención | — | 0 | — |  | 4.6 |
| x01 | abstenerse | ✅ abstención | — | 0 | — |  | 5.0 |
| x02 | abstenerse | ✅ abstención | — | 0 | — |  | 3.6 |
| x03 | abstenerse | ✅ abstención | — | 0 | — |  | 1.1 |
| x04 | abstenerse | ✅ abstención | — | 0 | — |  | 7.7 |
