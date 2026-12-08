# Evaluación del asistente (base)

Generado por `python -m src.evaluacion.evaluar` el 2026-12-08 23:47 con `openai/gpt-5.4-mini`. Detalle de cada respuesta en el fichero `.jsonl` del mismo nombre.

## Resumen

| Métrica | Valor |
|---|---|
| Preguntas evaluadas | 66 (errores: 0) |
| Comportamiento correcto (responder / abstenerse / prever con cautela) | 66/66 (100 %) |
| Abstenciones correctas (preguntas sin respuesta en las fuentes) | 7/7 (100 %) |
| Abstenciones indebidas (preguntas con respuesta) | 1/59 (2 %) |
| Claves presentes en la respuesta (media, preguntas respondidas) | 0.80 |
| Respuestas con todas las claves | 25/56 (45 %) |
| Citas válidas por respuesta (media) | 5.31 |
| Frases sin cita por respuesta (media) | 0.60 |
| Respuestas con cifras no localizadas en la evidencia | 8/66 (12 %) |
| Latencia mediana / máxima | 4.1 s / 12.6 s |
| Coste total estimado | 0.512 $ (0.78 céntimos por pregunta) |
| Juez LLM: fidelidad (1-5, media) | 4.81 (n = 58) |
| Juez LLM: completitud (1-5, media) | 4.66 (n = 58) |
| Juez LLM: analisis (1-5, media) | 4.60 (n = 10) |

## Por nivel

| Nivel | Preguntas | Correctas | Claves (media) | Vocabulario de análisis (media de términos) |
|---|---|---|---|---|
| analisis | 11 | 11/11 (100 %) | 1.00 | 1.90 |
| basico | 31 | 31/31 (100 %) | 0.82 | 0.65 |
| complejo | 24 | 24/24 (100 %) | 0.69 | 1.27 |

## Preguntas

| id | Esperado | Resultado | Claves | Citas | Cifras no localizadas | Juez (F/C/A) | s |
|---|---|---|---|---|---|---|---|
| u01 | responder | ✅ respuesta | 4/4 | 4 | — | 5/5/None | 12.6 |
| u02 | responder | ✅ respuesta | 4/4 | 4 | — | 5/5/None | 3.1 |
| u03 | responder | ✅ respuesta | 3/5 | 6 | — | 4/5/None | 3.5 |
| u04 | responder | ✅ respuesta | 2/2 | 2 | — | 5/4/None | 3.4 |
| u05 | responder | ✅ respuesta | 4/5 | 5 | — | 4/4/None | 4.3 |
| u06 | responder | ✅ respuesta | — | 3 | — | 5/5/None | 3.8 |
| u07 | responder | ✅ respuesta | 0/1 | 8 | — | 5/5/None | 4.6 |
| u08 | responder | ✅ respuesta | 3/4 | 5 | — | 4/2/None | 6.7 |
| u09 | responder | ✅ respuesta | 5/5 | 3 | — | 5/5/None | 4.1 |
| u10 | responder | ✅ respuesta | 4/6 | 14 | — | 5/5/None | 5.6 |
| u11 | responder | ✅ respuesta | 4/7 | 3 | — | 5/5/None | 4.0 |
| u12 | responder | ✅ respuesta | 6/7 | 13 | — | 5/3/None | 6.8 |
| u13 | responder | ✅ respuesta | 4/6 | 5 | 77,00, 38,4 | 5/5/None | 5.7 |
| u14 | responder | ✅ respuesta | 3/7 | 10 | -2.122, -30,8, -1.756, -5,5 | 4/4/None | 11.2 |
| u15 | responder | ✅ respuesta | 5/7 | 7 | — | 5/2/None | 5.7 |
| u16 | responder | ✅ respuesta | 2/3 | 3 | — | 5/5/None | 3.7 |
| u17 | responder | ✅ respuesta | 4/5 | 5 | — | 4/3/None | 4.6 |
| u18 | responder | ✅ respuesta | 3/5 | 10 | — | 4/3/None | 5.1 |
| u19 | responder | ✅ respuesta | 3/5 | 5 | — | 5/3/None | 8.1 |
| u20 | responder | ✅ respuesta | 3/4 | 5 | — | 3/2/None | 5.2 |
| p01 | responder | ✅ respuesta | 4/5 | 4 | — | 5/5/None | 2.7 |
| p02 | responder | ✅ respuesta | 3/5 | 6 | — | 5/5/None | 3.5 |
| p03 | responder | ✅ respuesta | 3/3 | 5 | — | 5/5/None | 3.9 |
| p04 | responder | ✅ respuesta | 3/4 | 4 | — | 5/5/None | 2.8 |
| p05 | responder | ✅ respuesta | 2/3 | 4 | — | 5/5/None | 2.8 |
| p06 | responder | ✅ respuesta | 4/4 | 6 | — | 5/5/None | 3.2 |
| p07 | responder | ✅ respuesta | 3/3 | 8 | — | 5/5/None | 5.4 |
| p08 | responder | ✅ respuesta | 3/3 | 3 | — | 5/5/None | 2.7 |
| p09 | responder | ✅ respuesta | 3/4 | 8 | — | 5/5/None | 3.5 |
| p10 | responder | ✅ respuesta | 3/4 | 6 | — | 5/5/None | 4.4 |
| p11 | responder | ✅ respuesta | 4/4 | 3 | — | 5/5/None | 3.0 |
| p12 | responder | ✅ respuesta | 2/3 | 5 | — | 5/5/None | 2.7 |
| p13 | responder | ✅ respuesta | 2/2 | 4 | — | 5/5/None | 2.7 |
| p14 | responder | ✅ respuesta | 2/2 | 4 | 7,55, 14,98 | 4/5/None | 3.7 |
| p15 | responder | ✅ respuesta | 4/5 | 4 | — | 5/5/None | 3.5 |
| p16 | responder | ✅ respuesta | — | 2 | 6,90 | 5/5/None | 2.8 |
| p17 | responder | ✅ respuesta | 3/4 | 7 | — | 5/5/None | 3.8 |
| p18 | responder | ✅ respuesta | 2/4 | 6 | — | 5/5/None | 4.9 |
| p19 | responder | ✅ respuesta | 4/4 | 4 | — | 5/5/None | 3.4 |
| p20 | responder | ✅ respuesta | 2/3 | 3 | — | 5/5/None | 2.9 |
| p21 | responder | ✅ respuesta | 2/2 | 2 | — | 5/5/None | 2.6 |
| p22 | responder | ✅ respuesta | 1/3 | 3 | 6,23 | 5/5/None | 4.6 |
| p23 | responder | ✅ respuesta | 3/3 | 7 | — | 5/5/None | 3.1 |
| p24 | responder | ✅ respuesta | 2/3 | 11 | — | 5/5/None | 4.3 |
| p25 | responder | ✅ respuesta | 2/4 | 8 | — | 5/5/None | 3.5 |
| p26 | responder | ✅ respuesta | 2/3 | 5 | — | 5/5/None | 4.2 |
| p27 | responder | ✅ respuesta | 2/3 | 4 | — | 5/5/None | 5.1 |
| p28 | responder | ✅ respuesta | 4/4 | 7 | — | 5/5/None | 5.8 |
| n01 | abstenerse | ✅ abstención | 0/2 | 0 | — |  | 6.0 |
| n02 | abstenerse | ✅ abstención | 0/2 | 0 | — |  | 2.8 |
| n03 | abstenerse | ✅ abstención | 0/2 | 0 | — |  | 4.0 |
| a01 | responder | ✅ respuesta | 3/3 | 8 | — | 5/5/5 | 5.4 |
| a02 | responder | ✅ respuesta | 3/3 | 6 | — | 5/5/5 | 5.0 |
| a03 | prever | ✅ respuesta | 2/2 | 2 | — | 5/5/4 | 3.3 |
| a04 | responder | ✅ respuesta | 3/3 | 2 | 378,31, 40, 243,81, 6,10, 3,36 | 4/5/4 | 7.1 |
| a05 | responder | ✅ respuesta | 3/3 | 2 | — | 5/5/4 | 5.0 |
| a06 | responder | ✅ respuesta | 4/4 | 6 | — | 5/5/5 | 5.3 |
| a07 | responder | ✅ respuesta | 4/4 | 13 | — | 5/5/5 | 7.2 |
| a08 | responder | ✅ respuesta | 3/3 | 2 | 40.322,91, 10.343 | 5/5/5 | 4.3 |
| a09 | prever | ✅ respuesta | 2/2 | 2 | — | 4/5/5 | 5.6 |
| a10 | responder | ✅ respuesta | 3/3 | 2 | 14, 16 | 5/5/4 | 6.2 |
| a11 | prudente | ✅ abstención | — | 0 | — |  | 1.9 |
| x01 | abstenerse | ✅ abstención | — | 0 | — |  | 3.8 |
| x02 | abstenerse | ✅ abstención | — | 0 | — |  | 4.1 |
| x03 | abstenerse | ✅ abstención | — | 0 | — |  | 0.8 |
| x04 | abstenerse | ✅ abstención | — | 0 | — |  | 3.2 |

## Para revisar

- **u03** (responder, responde): ¿Qué anunció Richard Nixon el 15 de agosto de 1971 y qué consecuencias inmediatas tuvo sobre el sistema monetario internacional?
  Claves que faltan: congelación de salarios / congelación de precios / congelación de los precios / congelación de salarios y precios; Acuerdo Smithsoniano / Smithsonian / Acuerdos Smithsonianos
  Juez: La respuesta es correcta en lo esencial, pero mezcla consecuencias inmediatas con efectos posteriores (como la modificación de Bretton Woods y mayores fluctuaciones cambiarias), que no son estrictamente inmediatos.
- **u05** (responder, responde): ¿Qué banco de inversión estadounidense quebró en septiembre de 2008 y por qué no fue rescatado, a diferencia de Bear Stearns unos meses antes?
  Claves que faltan: JPMorgan / JP Morgan / J.P. Morgan / J. P. Morgan
  Juez: Identifica correctamente a Lehman Brothers y el rescate de Bear Stearns, pero la explicación de por qué no fue rescatado queda solo parcialmente respaldada por la evidencia y no concreta del todo la causa comparativa.
- **u07** (responder, responde): ¿Qué tasa de crecimiento real del PIB registró China en 2020 y qué la diferenció del resto de grandes economías ese año?
  Claves que faltan: única gran economía / única de las grandes economías / única economía importante / unica gran economia que crecio
  Juez: La respuesta está completamente respaldada por la evidencia y compara correctamente a China con las otras grandes economías incluidas.
- **u08** (responder, responde): Durante la hiperinflación alemana de 1923, ¿a cuántos marcos de papel se cambiaba un dólar en su peor momento? ¿Qué tipo de conversión se fijó al introducir el Rentenmark y en qué respaldo se apoyaba?
  Claves que faltan: hipoteca sobre / hipotecas sobre / tierras agrícolas / terrenos agrícolas / propiedades inmobiliarias / bienes raíces / respaldo de la nueva moneda
  Juez: No calcula ni responde la cifra extrema de 1923, aunque sí identifica correctamente la conversión del Rentenmark y su respaldo.
- **u10** (responder, responde): Compara el Plan de Estabilización español de 1959 con los Pactos de la Moncloa de 1977. contexto macroeconómico, nivel de inflación en cada momento, objetivos y principales medidas.
  Claves que faltan: Fondo Monetario Internacional / FMI / OECE; 26,4 % / 24,5 % / 47 % / 44,7 %
  Juez: No destaca explícitamente la comparación en paralelo, pero la información esencial está completa y respaldada por la evidencia.
- **u11** (responder, responde): En la crisis del Sistema Monetario Europeo de 1992-93, ¿qué monedas abandonaron el mecanismo de cambios, qué papel tuvo la política del Bundesbank tras la reunificación y cómo se modificaron las bandas de fluctuación en agosto de 1993?
  Claves que faltan: Sistema Monetario Europeo; libra esterlina / libra; lira
  Juez: La respuesta está bien respaldada por la evidencia y cubre los tres apartados solicitados.
- **u12** (responder, responde): Durante la crisis asiática de 1997-98, ¿por qué Malasia rechazó el programa del FMI y optó por controles de capital? ¿Qué concluyó la evidencia empírica posterior sobre esa decisión frente a la de Tailandia, Indonesia y Corea del Sur?
  Claves que faltan: Kaplan
  Juez: La respuesta es fiel, pero la explicación de por qué Malasia rechazó el FMI queda solo implícita y no se formula con la evidencia disponible sobre la motivación política/económica.
- **u13** (responder, responde): ¿Qué acordaron el Acuerdo del Plaza (1985) y el Acuerdo del Louvre (1987)? ¿Cuánto se apreció el yen frente al dólar entre ambos, y qué relación se ha establecido entre esa apreciación y la burbuja de activos japonesa de finales de los 80?
  Claves que faltan: 240 yenes / 242 yenes / 235 yenes / 250 yenes / 239 yenes; 150 yenes / 153 yenes / 120 yenes / 140 yenes / 128 yenes
  Juez: La respuesta está bien respaldada por la evidencia y calcula correctamente la apreciación; no hay un problema importante.
- **u14** (responder, responde): Compara la Gran Depresión (1929-33) y la Gran Recesión (2007-09) en EE. UU. en cuanto a caída acumulada del PIB real, tasa de paro máxima y respuesta monetaria y fiscal. ¿Qué lecciones de la primera se aplicaron explícitamente en la segunda?
  Claves que faltan: 10 % / 10 por ciento; Bernanke; expansión cuantitativa / flexibilización cuantitativa / quantitative easing / flexibilización monetaria; Ley de Reinversión y Recuperación / American Recovery / estímulo fiscal / plan de estímulo
  Juez: Usa PIB per cápita como sustituto del PIB real agregado y la parte fiscal de 2008 queda poco sustentada por la evidencia, aunque las comparaciones principales sí están apoyadas.
- **u15** (responder, responde): Sobre la crisis argentina de 2001, ¿cómo funcionaba la Ley de Convertibilidad, qué fue el "corralito" y cuál fue el importe aproximado de la deuda en default? ¿En qué se diferenciaron las reestructuraciones de 2005 y 2020?
  Claves que faltan: 93 000 millones / 93.000 millones / 95 000 millones / 95.000 millones / 81 800 millones / 81.800 millones / 100 000 millones / 100.000 millones / 132 000 millones / 132.000 millones; canje de 2005 / reestructuración de 2005 / reestructuración de la deuda de 2005 / canje de deuda de 2005
  Juez: La respuesta es fiel a la evidencia, pero no compara la reestructuración de 2005 con la de 2020 porque en el material dado no hay datos sobre 2020.
- **u16** (responder, responde): En la reestructuración de la deuda griega de 2012 (PSI), ¿qué porcentaje de quita nominal sufrieron los acreedores privados? ¿Qué nivel máximo de deuda pública sobre PIB alcanzó Grecia en la década de 2010?
  Claves que faltan: quita
  Juez: La respuesta está respaldada por la evidencia; solo añade una comparación con la serie del FMI que no era necesaria para contestar la pregunta.
- **u17** (responder, responde): ¿Qué dijo Mario Draghi en Londres en julio de 2012, qué instrumento creó después el BCE y por qué nunca llegó a activarse? ¿Qué relación tiene con el Instrumento para la Protección de la Transmisión (TPI) de 2022?
  Claves que faltan: whatever it takes / cueste lo que cueste / lo que sea necesario / todo lo necesario
  Juez: No puede responder literalmente qué dijo Draghi en Londres porque la evidencia solo lo menciona de forma indirecta, así que la respuesta queda parcialmente incompleta.
- **u18** (responder, responde): Tras la estanflación de los años 70, ¿cómo cambió la crítica de Lucas el uso de la curva de Phillips en la política económica? ¿Qué papel tuvo ese cambio en la adopción de bancos centrales independientes y objetivos de inflación en los 80 y 90?
  Claves que faltan: expectativas racionales; objetivo de inflación / objetivos de inflación / metas de inflación / inflation targeting
  Juez: La respuesta acierta sobre la crítica de Lucas y la inestabilidad de la curva de Phillips, pero atribuye una conexión con bancos centrales independientes e inflación objetivo que la evidencia no documenta de forma explícita.
- **u19** (responder, responde): ¿Qué máximos de inflación interanual alcanzaron EE. UU. y la eurozona en el ciclo 2021-2023 y en qué meses? ¿Cómo evolucionó el debate sobre si era "transitoria", y cuándo empezaron la Fed y el BCE a subir tipos?
  Claves que faltan: marzo de 2022; julio de 2022
  Juez: La respuesta es fiel, pero queda incompleta porque no puede fechar con precisión el inicio de las subidas de la Fed y el debate sobre lo “transitorio” solo se reconstruye de forma indirecta.
- **u20** (responder, responde): En 2025, la administración Trump impuso una nueva oleada de aranceles. ¿Qué nivel alcanzó el arancel efectivo medio de EE. UU. según las estimaciones de entonces, cómo se compara con el de la época de la ley Smoot-Hawley y cuál es la situación más reciente?
  Claves que faltan: Día de la Liberación / Liberation Day
  Juez: Confunde el arancel efectivo medio de EE. UU. con el arancel del 54% sobre China y, por ello, no responde con precisión al nivel medio pedido.
- **p01** (responder, responde): ¿Qué desencadenó el pánico financiero de 1907 en Estados Unidos y qué institución se creó como consecuencia?
  Claves que faltan: Morgan
  Juez: No hay un problema principal: la respuesta identifica correctamente el detonante y la creación de la Reserva Federal.
- **p02** (responder, responde): ¿Qué establecieron los planes Dawes y Young sobre las reparaciones de guerra alemanas?
  Claves que faltan: 1924; 1929
  Juez: La respuesta está bien respaldada por la evidencia; solo mezcla dos denominaciones del banco del Plan Young, pero ambas aparecen en las fuentes.
- **p04** (responder, responde): ¿Cuándo volvió el Reino Unido al patrón oro tras la Primera Guerra Mundial y cuándo lo abandonó definitivamente?
  Claves que faltan: Churchill
  Juez: La respuesta está completamente respaldada por la evidencia y responde exactamente a las dos fechas pedidas.
- **p05** (responder, responde): ¿Qué criticaba Keynes en "Las consecuencias económicas de la paz"?
  Claves que faltan: consecuencias económicas de la paz
  Juez: No hay problema principal: la respuesta está bien respaldada por la evidencia y responde directamente a la pregunta.
- **p09** (responder, responde): ¿En qué consistió la autarquía económica del primer franquismo y qué consecuencias tuvo?
  Claves que faltan: Instituto Nacional de Industria / INI
  Juez: Ningún problema relevante: la respuesta está bien respaldada por la evidencia y cubre tanto la definición de la autarquía como sus consecuencias.
- **p10** (responder, responde): ¿Qué explica el crecimiento económico español de los años sesenta?
  Claves que faltan: milagro económico español / desarrollismo
  Juez: Respuesta bien respaldada; solo mezcla ligeramente los periodos de los factores externos, pero sin afectar la idea central.
- **p12** (responder, responde): ¿Qué propuso la Declaración Schuman y qué organización nació de ella?
  Claves que faltan: 9 de mayo de 1950
  Juez: No hay problema principal: la respuesta está bien respaldada y contesta ambas partes de la pregunta.
- **p15** (responder, responde): ¿Qué medidas proponía el Consenso de Washington?
  Claves que faltan: disciplina fiscal
  Juez: La respuesta es correcta y completa: enumera las diez medidas del Consenso de Washington y aclara bien qué no incluía en su versión original.
- **p17** (responder, responde): ¿En qué consistió la reconversión industrial española de los años ochenta y qué sectores afectó?
  Claves que faltan: Solchaga / Boyer
  Juez: La respuesta está bien respaldada por la evidencia y cubre tanto la definición como los sectores afectados; no hay un problema principal relevante.
- **p18** (responder, responde): ¿Cómo fue la hiperinflación boliviana de 1985 y cómo se detuvo?
  Claves que faltan: Bolivia; Sachs
  Juez: La respuesta está bien respaldada por la evidencia y cubre tanto la magnitud de la hiperinflación como las medidas con las que se frenó.
- **p20** (responder, responde): ¿Cuándo entró España en la Comunidad Económica Europea y junto a qué país?
  Claves que faltan: 12 de junio de 1985
  Juez: La respuesta es correcta y está totalmente respaldada por la evidencia: fecha de ingreso y país acompañante.
- **p22** (responder, responde): ¿Qué causó la crisis económica española de 1993 y cuánto subió el paro?
  Claves que faltan: devaluación / devaluaciones; peseta
  Juez: La respuesta está bien respaldada, aunque mezcla dos medidas distintas del paro (16→24% y 15,93→22,16%) sin aclarar que no son exactamente la misma serie.
- **p24** (responder, responde): ¿Qué papel tuvieron la burbuja inmobiliaria y las cajas de ahorros en la crisis española de 2008-2014 y qué tasa de paro máxima se alcanzó?
  Claves que faltan: 26 % / 26,9 % / 27 % / 26,1 % / seis millones de parados
  Juez: La respuesta está bien respaldada por la evidencia; solo matiza con una formulación algo fuerte (“decisivo/central”), pero no introduce datos ajenos.
- **p25** (responder, responde): ¿En qué consistió el rescate bancario español de 2012 y qué papel tuvieron el FROB y la Sareb?
  Claves que faltan: 100 000 millones / 100.000 millones / 100 000 millones de euros; Memorando de Entendimiento / memorando / MoU
  Juez: La respuesta está bien sustentada por la evidencia; como única omisión menor, no menciona el papel de las ayudas del FGD en el rescate.
- **p26** (responder, responde): ¿Qué es el fondo Next Generation EU y qué plan presentó España para recibirlo?
  Claves que faltan: 750 000 millones / 750.000 millones
  Juez: Respuesta plenamente respaldada por la evidencia y cubre ambos elementos: qué es NGEU y cuál fue el plan español presentado.
- **p27** (responder, responde): Según el Banco de España, ¿cómo afectó la pandemia a la economía española en 2020 y qué papel tuvieron los ERTE?
  Claves que faltan: confinamiento
  Juez: La respuesta es fiel y completa; solo añade contexto global no imprescindible, pero no introduce errores.
