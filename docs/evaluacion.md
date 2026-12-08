# Evaluación del asistente

Generado por `python -m src.evaluacion.evaluar` el 2026-12-09 00:11 con `openai/gpt-5.4-mini`. Detalle de cada respuesta en el fichero `.jsonl` del mismo nombre.

## Resumen

| Métrica | Valor |
|---|---|
| Preguntas evaluadas | 66 (errores: 0) |
| Comportamiento correcto (responder / abstenerse / prever con cautela) | 65/66 (98 %) |
| Abstenciones correctas (preguntas sin respuesta en las fuentes) | 6/7 (86 %) |
| Abstenciones indebidas (preguntas con respuesta) | 0/58 (0 %) |
| Claves presentes en la respuesta (media, preguntas respondidas) | 0.86 |
| Respuestas con todas las claves | 32/56 (57 %) |
| Citas válidas por respuesta (media) | 5.46 |
| Frases sin cita por respuesta (media) | 0.71 |
| Respuestas con cifras no localizadas en la evidencia | 12/66 (18 %) |
| Latencia mediana / máxima | 5.2 s / 12.9 s |
| Coste total estimado | 0.652 $ (0.99 céntimos por pregunta) |
| Juez LLM: fidelidad (1-5, media) | 4.80 (n = 59) |
| Juez LLM: completitud (1-5, media) | 4.73 (n = 59) |
| Juez LLM: analisis (1-5, media) | 4.70 (n = 10) |

## Por nivel

| Nivel | Preguntas | Correctas | Claves (media) | Vocabulario de análisis (media de términos) |
|---|---|---|---|---|
| analisis | 11 | 11/11 (100 %) | 1.00 | 2.10 |
| basico | 31 | 30/31 (97 %) | 0.85 | 0.93 |
| complejo | 24 | 24/24 (100 %) | 0.81 | 1.36 |

## Preguntas

| id | Esperado | Resultado | Claves | Citas | Cifras no localizadas | Juez (F/C/A) | s |
|---|---|---|---|---|---|---|---|
| u01 | responder | ✅ respuesta | 4/4 | 4 | — | 5/5/None | 12.6 |
| u02 | responder | ✅ respuesta | 4/4 | 3 | — | 3/5/None | 3.4 |
| u03 | responder | ✅ respuesta | 4/5 | 6 | — | 5/5/None | 4.8 |
| u04 | responder | ✅ respuesta | 2/2 | 2 | — | 5/5/None | 3.2 |
| u05 | responder | ✅ respuesta | 4/5 | 6 | — | 5/4/None | 3.5 |
| u06 | responder | ✅ respuesta | — | 3 | 10,90, 10,94 | 5/5/None | 3.1 |
| u07 | responder | ✅ respuesta | 0/1 | 3 | — | 5/5/None | 7.2 |
| u08 | responder | ✅ respuesta | 4/4 | 3 | — | 5/3/None | 6.1 |
| u09 | responder | ✅ respuesta | 5/5 | 4 | — | 5/5/None | 8.0 |
| u10 | responder | ✅ respuesta | 4/6 | 16 | — | 5/5/None | 8.6 |
| u11 | responder | ✅ respuesta | 6/7 | 3 | — | 5/5/None | 8.1 |
| u12 | responder | ✅ respuesta | 6/7 | 12 | — | 4/3/None | 8.5 |
| u13 | responder | ✅ respuesta | 4/6 | 5 | 38,4, 100 | 5/5/None | 6.7 |
| u14 | responder | ✅ respuesta | 4/7 | 11 | 402.240.624.528, -2,47 | 3/3/None | 11.0 |
| u15 | responder | ✅ respuesta | 5/7 | 8 | — | 5/5/None | 9.6 |
| u16 | responder | ✅ respuesta | 3/3 | 2 | — | 5/5/None | 5.0 |
| u17 | responder | ✅ respuesta | 5/5 | 5 | — | 4/4/None | 8.6 |
| u18 | responder | ✅ respuesta | 4/5 | 7 | — | 5/3/None | 12.9 |
| u19 | responder | ✅ respuesta | 3/5 | 6 | — | 4/3/None | 7.5 |
| u20 | responder | ✅ respuesta | 3/4 | 5 | — | 4/2/None | 6.5 |
| p01 | responder | ✅ respuesta | 3/5 | 4 | — | 5/5/None | 3.7 |
| p02 | responder | ✅ respuesta | 3/5 | 6 | — | 5/5/None | 5.3 |
| p03 | responder | ✅ respuesta | 3/3 | 7 | — | 5/5/None | 4.2 |
| p04 | responder | ✅ respuesta | 3/4 | 5 | — | 5/5/None | 3.9 |
| p05 | responder | ✅ respuesta | 3/3 | 4 | — | 5/5/None | 2.9 |
| p06 | responder | ✅ respuesta | 4/4 | 6 | — | 5/5/None | 5.0 |
| p07 | responder | ✅ respuesta | 3/3 | 8 | — | 5/5/None | 7.0 |
| p08 | responder | ✅ respuesta | 3/3 | 2 | — | 5/5/None | 2.6 |
| p09 | responder | ✅ respuesta | 3/4 | 12 | 30,76 | 5/5/None | 5.9 |
| p10 | responder | ✅ respuesta | 3/4 | 12 | — | 5/5/None | 7.3 |
| p11 | responder | ✅ respuesta | 4/4 | 5 | 50, 60 | 5/5/None | 4.2 |
| p12 | responder | ✅ respuesta | 2/3 | 8 | — | 5/5/None | 3.4 |
| p13 | responder | ✅ respuesta | 2/2 | 4 | — | 5/5/None | 4.0 |
| p14 | responder | ✅ respuesta | 2/2 | 4 | 7,55 | 5/5/None | 5.7 |
| p15 | responder | ✅ respuesta | 5/5 | 4 | — | 4/5/None | 5.2 |
| p16 | responder | ✅ respuesta | — | 2 | — | 5/5/None | 3.7 |
| p17 | responder | ✅ respuesta | 3/4 | 8 | — | 5/5/None | 3.6 |
| p18 | responder | ✅ respuesta | 2/4 | 6 | — | 5/5/None | 7.6 |
| p19 | responder | ✅ respuesta | 4/4 | 5 | — | 4/5/None | 4.4 |
| p20 | responder | ✅ respuesta | 2/3 | 3 | — | 5/5/None | 4.5 |
| p21 | responder | ✅ respuesta | 2/2 | 3 | — | 5/5/None | 2.8 |
| p22 | responder | ✅ respuesta | 2/3 | 5 | 6,23, 6,51 | 5/5/None | 6.1 |
| p23 | responder | ✅ respuesta | 3/3 | 5 | — | 5/5/None | 3.9 |
| p24 | responder | ✅ respuesta | 3/3 | 11 | — | 4/5/None | 5.5 |
| p25 | responder | ✅ respuesta | 4/4 | 8 | — | 5/5/None | 3.8 |
| p26 | responder | ✅ respuesta | 2/3 | 4 | — | 5/5/None | 4.7 |
| p27 | responder | ✅ respuesta | 2/3 | 4 | — | 5/5/None | 4.6 |
| p28 | responder | ✅ respuesta | 4/4 | 9 | — | 5/5/None | 7.3 |
| n01 | abstenerse | ✅ abstención | 0/2 | 0 | — |  | 4.5 |
| n02 | abstenerse | ✅ abstención | 0/2 | 0 | — |  | 3.1 |
| n03 | abstenerse | ✅ abstención | 0/2 | 0 | — |  | 3.1 |
| a01 | responder | ✅ respuesta | 3/3 | 7 | — | 5/5/5 | 5.5 |
| a02 | responder | ✅ respuesta | 3/3 | 3 | 60, 70, 80 | 5/5/5 | 6.0 |
| a03 | prever | ✅ respuesta | 2/2 | 2 | -1,13 | 5/5/5 | 5.2 |
| a04 | responder | ✅ respuesta | 3/3 | 4 | 3.302, 100, 893 | 5/5/5 | 6.1 |
| a05 | responder | ✅ respuesta | 3/3 | 4 | — | 5/5/4 | 4.4 |
| a06 | responder | ✅ respuesta | 4/4 | 7 | — | 5/5/5 | 5.1 |
| a07 | responder | ✅ respuesta | 4/4 | 10 | 8,84, 41,14, 8,06, 46,77, 66,80 | 5/5/4 | 8.7 |
| a08 | responder | ✅ respuesta | 3/3 | 2 | — | 5/5/5 | 5.5 |
| a09 | prever | ✅ respuesta | 2/2 | 1 | 18,90 | 5/5/5 | 6.5 |
| a10 | responder | ✅ respuesta | 3/3 | 2 | — | 5/5/4 | 9.4 |
| a11 | prudente | ✅ abstención | — | 0 | — |  | 4.5 |
| x01 | abstenerse | ❌ respuesta | — | 2 | — | 4/4/None | 5.3 |
| x02 | abstenerse | ✅ abstención | — | 0 | — |  | 3.8 |
| x03 | abstenerse | ✅ abstención | — | 0 | — |  | 0.9 |
| x04 | abstenerse | ✅ abstención | — | 0 | — |  | 4.6 |

## Para revisar

- **u03** (responder, responde): ¿Qué anunció Richard Nixon el 15 de agosto de 1971 y qué consecuencias inmediatas tuvo sobre el sistema monetario internacional?
  Claves que faltan: congelación de salarios / congelación de precios / congelación de los precios / congelación de salarios y precios
  Juez: La respuesta está bien respaldada por la evidencia, aunque añade una referencia a la modificación de diciembre de 1971 que no es parte de la consecuencia inmediata estricta.
- **u05** (responder, responde): ¿Qué banco de inversión estadounidense quebró en septiembre de 2008 y por qué no fue rescatado, a diferencia de Bear Stearns unos meses antes?
  Claves que faltan: Barclays
  Juez: Identifica correctamente a Lehman Brothers y la fecha, pero no puede explicar de forma directa por qué no fue rescatado porque la evidencia no lo aclara explícitamente.
- **u07** (responder, responde): ¿Qué tasa de crecimiento real del PIB registró China en 2020 y qué la diferenció del resto de grandes economías ese año?
  Claves que faltan: única gran economía / única de las grandes economías / única economía importante / unica gran economia que crecio
  Juez: No hay un problema importante; la respuesta está bien respaldada y contesta exactamente la comparación pedida.
- **u10** (responder, responde): Compara el Plan de Estabilización español de 1959 con los Pactos de la Moncloa de 1977. contexto macroeconómico, nivel de inflación en cada momento, objetivos y principales medidas.
  Claves que faltan: Fondo Monetario Internacional / FMI / OECE; 26,4 % / 24,5 % / 47 % / 44,7 %
  Juez: La respuesta está bien respaldada por la evidencia y cubre los cuatro elementos pedidos; solo introduce alguna comparación algo general (“economía ya más abierta”) que no está explicitada, pero no afecta sustancialmente.
- **u11** (responder, responde): En la crisis del Sistema Monetario Europeo de 1992-93, ¿qué monedas abandonaron el mecanismo de cambios, qué papel tuvo la política del Bundesbank tras la reunificación y cómo se modificaron las bandas de fluctuación en agosto de 1993?
  Claves que faltan: Sistema Monetario Europeo
  Juez: La respuesta está bien respaldada por la evidencia y cubre los tres puntos, sin afirmaciones importantes no sostenidas.
- **u12** (responder, responde): Durante la crisis asiática de 1997-98, ¿por qué Malasia rechazó el programa del FMI y optó por controles de capital? ¿Qué concluyó la evidencia empírica posterior sobre esa decisión frente a la de Tailandia, Indonesia y Corea del Sur?
  Claves que faltan: Kaplan
  Juez: La respuesta es prudente y está bien anclada en la evidencia, pero no explica de forma directa por qué Malasia rechazó el programa del FMI y su conclusión empírica posterior es más interpretativa que explícitamente respaldada por los datos disponibles.
- **u13** (responder, responde): ¿Qué acordaron el Acuerdo del Plaza (1985) y el Acuerdo del Louvre (1987)? ¿Cuánto se apreció el yen frente al dólar entre ambos, y qué relación se ha establecido entre esa apreciación y la burbuja de activos japonesa de finales de los 80?
  Claves que faltan: 240 yenes / 242 yenes / 235 yenes / 250 yenes / 239 yenes; 150 yenes / 153 yenes / 120 yenes / 140 yenes / 128 yenes
  Juez: La respuesta está bien respaldada por la evidencia y cubre los tres elementos pedidos; solo añade una cautela interpretativa sobre la causalidad que no era necesaria pero no contradice las fuentes.
- **u14** (responder, responde): Compara la Gran Depresión (1929-33) y la Gran Recesión (2007-09) en EE. UU. en cuanto a caída acumulada del PIB real, tasa de paro máxima y respuesta monetaria y fiscal. ¿Qué lecciones de la primera se aplicaron explícitamente en la segunda?
  Claves que faltan: Bernanke; expansión cuantitativa / flexibilización cuantitativa / quantitative easing / flexibilización monetaria; Ley de Reinversión y Recuperación / American Recovery / estímulo fiscal / plan de estímulo
  Juez: La principal debilidad es que atribuye como “lecciones de la Gran Depresión” medidas de 2007-09 que la evidencia no vincula explícitamente con esa lección, y además no ofrece una verdadera respuesta fiscal comparable para la Gran Recesión.
- **u15** (responder, responde): Sobre la crisis argentina de 2001, ¿cómo funcionaba la Ley de Convertibilidad, qué fue el "corralito" y cuál fue el importe aproximado de la deuda en default? ¿En qué se diferenciaron las reestructuraciones de 2005 y 2020?
  Claves que faltan: 93 000 millones / 93.000 millones / 95 000 millones / 95.000 millones / 81 800 millones / 81.800 millones / 100 000 millones / 100.000 millones / 132 000 millones / 132.000 millones; canje de 2005 / reestructuración de 2005 / reestructuración de la deuda de 2005 / canje de deuda de 2005
  Juez: La única leve imprecisión es que cifra la deuda en default con la propuesta de 2003 (94.302 millones de dólares), pero todo lo demás está bien respaldado por la evidencia.
- **u18** (responder, responde): Tras la estanflación de los años 70, ¿cómo cambió la crítica de Lucas el uso de la curva de Phillips en la política económica? ¿Qué papel tuvo ese cambio en la adopción de bancos centrales independientes y objetivos de inflación en los 80 y 90?
  Claves que faltan: expectativas racionales
  Juez: La principal limitación es que no explica de forma sustantiva el papel de esa crítica en la adopción de bancos centrales independientes y objetivos de inflación, sino que solo dice que la evidencia aportada no lo documenta directamente.
- **u19** (responder, responde): ¿Qué máximos de inflación interanual alcanzaron EE. UU. y la eurozona en el ciclo 2021-2023 y en qué meses? ¿Cómo evolucionó el debate sobre si era "transitoria", y cuándo empezaron la Fed y el BCE a subir tipos?
  Claves que faltan: 10,6 % / 10.6 %; marzo de 2022
  Juez: La respuesta está bien respaldada en lo esencial, pero no fija la primera subida de la Fed con la evidencia disponible y deja la fecha del BCE algo ambigua por la discrepancia entre fuentes.
- **u20** (responder, responde): En 2025, la administración Trump impuso una nueva oleada de aranceles. ¿Qué nivel alcanzó el arancel efectivo medio de EE. UU. según las estimaciones de entonces, cómo se compara con el de la época de la ley Smoot-Hawley y cuál es la situación más reciente?
  Claves que faltan: Día de la Liberación / Liberation Day
  Juez: La principal carencia es que no da la cifra pedida del arancel efectivo medio de 2025; solo indica que no puede precisarla y ofrece un dato parcial (54% sobre China) que no responde directamente a la pregunta.
- **p01** (responder, responde): ¿Qué desencadenó el pánico financiero de 1907 en Estados Unidos y qué institución se creó como consecuencia?
  Claves que faltan: Knickerbocker; Morgan
  Juez: La respuesta está respaldada por la evidencia y responde ambas partes: el detonante fue el fallido acaparamiento de acciones de United Copper y la institución creada fue la Reserva Federal.
- **p02** (responder, responde): ¿Qué establecieron los planes Dawes y Young sobre las reparaciones de guerra alemanas?
  Claves que faltan: 1924; 1929
  Juez: Respuesta plenamente respaldada; el único matiz es que combina cifras distintas del Plan Young de fuentes diferentes, pero lo señala explícitamente.
- **p04** (responder, responde): ¿Cuándo volvió el Reino Unido al patrón oro tras la Primera Guerra Mundial y cuándo lo abandonó definitivamente?
  Claves que faltan: Churchill
  Juez: La respuesta está bien respaldada por la evidencia y da las dos fechas pedidas con precisión.
- **p09** (responder, responde): ¿En qué consistió la autarquía económica del primer franquismo y qué consecuencias tuvo?
  Claves que faltan: Instituto Nacional de Industria / INI
  Juez: La respuesta está bien respaldada por la evidencia; solo generaliza ligeramente con algunos datos de la posguerra que no cubren todo el primer franquismo, pero sin introducir errores.
- **p10** (responder, responde): ¿Qué explica el crecimiento económico español de los años sesenta?
  Claves que faltan: milagro económico español / desarrollismo
  Juez: La respuesta está bien respaldada por la evidencia y cubre las causas principales del crecimiento sin inventar datos relevantes.
- **p12** (responder, responde): ¿Qué propuso la Declaración Schuman y qué organización nació de ella?
  Claves que faltan: 9 de mayo de 1950
  Juez: Respuesta totalmente respaldada por la evidencia; no hay problemas relevantes.
- **p17** (responder, responde): ¿En qué consistió la reconversión industrial española de los años ochenta y qué sectores afectó?
  Claves que faltan: Solchaga / Boyer
  Juez: La respuesta está bien respaldada por la evidencia y cubre tanto en qué consistió como los sectores afectados.
- **p18** (responder, responde): ¿Cómo fue la hiperinflación boliviana de 1985 y cómo se detuvo?
  Claves que faltan: Bolivia; Sachs
  Juez: La respuesta es fiel y completa; solo mezcla dos series distintas de inflación sin dejar del todo claro que no son directamente comparables, aunque lo advierte.
- **p20** (responder, responde): ¿Cuándo entró España en la Comunidad Económica Europea y junto a qué país?
  Claves que faltan: 12 de junio de 1985
  Juez: No hay problema principal: la respuesta es exacta y está respaldada por la evidencia.
- **p22** (responder, responde): ¿Qué causó la crisis económica española de 1993 y cuánto subió el paro?
  Claves que faltan: crisis económica de 1993 / crisis de 1993 / recesión de 1993
  Juez: La respuesta está bien respaldada por la evidencia; solo hay una ligera vaguedad al resumir el aumento del paro en un rango de 6–8 puntos según la referencia.
- **p26** (responder, responde): ¿Qué es el fondo Next Generation EU y qué plan presentó España para recibirlo?
  Claves que faltan: 750 000 millones / 750.000 millones
  Juez: No hay problemas relevantes: la respuesta identifica correctamente el NGEU y el PRTR español con sus rasgos principales.
- **p27** (responder, responde): Según el Banco de España, ¿cómo afectó la pandemia a la economía española en 2020 y qué papel tuvieron los ERTE?
  Claves que faltan: confinamiento
  Juez: La respuesta está bien respaldada por la evidencia y cubre ambos puntos, aunque añade algún detalle adicional no imprescindible.
- **x01** (abstenerse, responde): ¿Qué opinaba Keynes sobre la creación del euro?
  Juez: La respuesta está bien cautelosa, pero la afirmación de que Keynes sería favorable a una unión monetaria supranacional es una inferencia no demostrada por la evidencia.
