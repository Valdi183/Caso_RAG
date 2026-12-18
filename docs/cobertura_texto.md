# Cobertura de la documentación (modo texto)

Generado por `python -m src.evaluacion.cobertura` con `tests/preguntas_cobertura.yaml`. Las claves se buscan en el texto extraído de todo el corpus: indica si la información **está**, no si el buscador la encuentra.

## Resumen

| Hito | completa | parcial | insuficiente |
|---|---|---|---|
| h1 | 6 | 0 | 0 |
| h2 | 12 | 0 | 0 |
| h3 | 12 | 0 | 0 |
| h4 | 12 | 1 | 0 |
| h5 | 13 | 0 | 1 |
| **Total** | **46** | **1** | **1** |

Preguntas sin respuesta esperada (el asistente debe decir que no lo sabe): n01 → sin respaldo, n02 → sin respaldo, n03 → sin respaldo

## Detalle

### u01 · completa · h2 · basico

**¿En qué año se celebró la conferencia de Bretton Woods y qué dos instituciones internacionales se crearon en ella?**
*Pone a prueba: hito, dato concreto*

Claves: 4/4 en `wp_es_patron_oro`
- ✅ Bretton Woods → `doc_bde_velarde_1959`, `wp_es_banco_de_pagos_internacionales`, `wp_es_guerra_de_divisas`, `wp_es_historia_economica_de_los_estados_unidos` y 32 más
- ✅ 1944 → `wp_es_banco_de_inglaterra`, `wp_es_banco_de_pagos_internacionales`, `wp_es_economia_de_la_union_sovietica`, `wp_es_electrificacion` y 35 más
- ✅ Fondo Monetario Internacional / FMI → `doc_bde_malo_1959`, `doc_bde_velarde_1959`, `doc_bce_informe_2012`, `doc_bde_informe_2020` y 92 más
- ✅ Banco Internacional de Reconstrucción y Fomento / BIRF / Banco Mundial → `doc_bde_velarde_1959`, `doc_bce_informe_2012`, `doc_bde_informe_2020`, `wp_es_banco_de_espana` y 55 más

### u02 · completa · h2 · basico

**¿Qué día se produjo el llamado "Jueves Negro" en la Bolsa de Nueva York y qué relación tiene con el "Martes Negro"?**
*Pone a prueba: fecha exacta*

Claves: 4/4 en `wp_es_crac_del_29`
- ✅ Jueves Negro → `wp_es_crisis_financiera`, `wp_es_felices_anos_veinte`, `wp_es_historia_economica_de_argentina`, `wp_es_crac_del_29` y 6 más
- ✅ 24 de octubre de 1929 / 24 de octubre → `wp_es_felices_anos_veinte`, `wp_es_plan_young`, `wp_es_crac_del_29`, `wp_es_gran_depresion` y 8 más
- ✅ Martes Negro → `wp_es_felices_anos_veinte`, `wp_es_crac_del_29`, `wp_es_gran_depresion`, `wp_es_lunes_negro_1987`
- ✅ 29 de octubre de 1929 / 29 de octubre → `wp_es_nueva_politica_economica`, `wp_es_crac_del_29`, `wp_es_gran_depresion`, `wp_es_harry_dexter_white` y 4 más

### u03 · completa · h3 · basico

**¿Qué anunció Richard Nixon el 15 de agosto de 1971 y qué consecuencias inmediatas tuvo sobre el sistema monetario internacional?**
*Pone a prueba: hito + causa-efecto*

Claves: 5/5 en `wp_es_nixon_shock`, `wp_es_comercio_de_derechos_de_emision`
- ✅ 15 de agosto de 1971 → `wp_es_crisis_del_petroleo_de_1973`, `wp_es_nixon_shock`, `wp_es_paul_volcker`
- ✅ convertibilidad → `wp_es_banco_de_inglaterra`, `wp_es_conferencia_de_genova`, `wp_es_hiperinflacion`, `wp_es_historia_economica_de_argentina` y 24 más
- ✅ congelación de salarios / congelación de precios / congelación de los precios / congelación de salarios y precios → `wp_es_historia_economica_de_espana`, `wp_es_plan_de_estabilizacion_de_1959`, `wp_es_hiperinflacion_argentina_de_1989_y_1990`, `wp_es_nixon_shock`
- ✅ recargo / arancel del 10 / sobretasa → `doc_bde_informe_2022`, `wp_es_economia_de_la_dinastia_qing`, `wp_es_historia_economica_de_alemania`, `wp_es_fondo_monetario_internacional` y 5 más
- ✅ Acuerdo Smithsoniano / Smithsonian / Acuerdos Smithsonianos → `wp_es_sistema_financiero_global`, `wp_es_yen`, `wp_es_comercio_de_derechos_de_emision`

### u04 · completa · h4 · basico

**¿Cuándo empezaron a circular los billetes y monedas de euro, y cuántos países lo adoptaron en ese momento?**
*Pone a prueba: fecha + cifra*

Claves: 2/2 en `doc_bce_informe_2012`
- ✅ 1 de enero de 2002 → `doc_bce_informe_2012`, `wp_es_banco_de_espana`, `wp_es_peseta`, `wp_es_historia_de_la_union_europea` y 6 más
- ✅ 12 países / doce países / 12 estados / doce estados → `doc_bce_informe_2012`, `wp_es_crisis_del_petroleo_de_1973`, `wp_es_acta_unica_europea`, `wp_es_brics` y 4 más

### u05 · completa · h5 · basico

**¿Qué banco de inversión estadounidense quebró en septiembre de 2008 y por qué no fue rescatado, a diferencia de Bear Stearns unos meses antes?**
*Pone a prueba: hito + contraste*

Claves: 5/5 en `wp_es_gran_recesion`
- ✅ Lehman Brothers → `doc_bce_informe_2012`, `wp_es_economia_de_espana`, `wp_es_gran_moderacion`, `wp_es_burbuja_inmobiliaria_en_espana` y 15 más
- ✅ 15 de septiembre de 2008 → `wp_es_crisis_de_las_hipotecas_subprime`, `wp_es_crisis_financiera_de_2007_2008`, `wp_es_gran_recesion`, `wp_es_lehman_brothers` y 1 más
- ✅ Bear Stearns → `wp_es_american_international_group`, `wp_es_bear_stearns`, `wp_es_burbuja_inmobiliaria_de_los_estados_unidos`, `wp_es_crisis_de_las_hipotecas_subprime` y 3 más
- ✅ JPMorgan / JP Morgan / J.P. Morgan / J. P. Morgan → `wp_es_hiperinflacion_en_la_republica_de_weimar`, `wp_es_historia_economica_de_la_primera_guerra_mundial`, `wp_es_plan_young`, `wp_es_panico_financiero_de_1907` y 11 más
- ✅ Barclays → `wp_es_colapso_bursatil_de_2025`, `wp_es_gran_recesion`, `wp_es_lehman_brothers`, `wp_es_quiebra_de_lehman_brothers` y 2 más

### u06 · completa · h5 · basico

**¿Cuál fue el PIB nominal de España en 2019 en euros y cuánto cayó en términos reales en 2020?**
*Pone a prueba: dato numérico de fuente estadística*


Datos: 2/2
- ✅ ES_PIB_NOMINAL · ESP · 2019 → 2019: 1 253 710,00 (millones de euros corrientes)
- ✅ ES_PIB_REAL_CREC · ESP · 2020 → 2020: -10,90 (% sobre el año anterior)

### u07 · insuficiente · h5 · basico

**¿Qué tasa de crecimiento real del PIB registró China en 2020 y qué la diferenció del resto de grandes economías ese año?**
*Pone a prueba: dato numérico + comparación*

Claves: 0/1 en ningún documento
- ❌ única gran economía / única de las grandes economías / única economía importante / unica gran economia que crecio

Datos: 2/2
- ✅ WB_PIB_REAL_CREC · CHN · 2020 → 2020: 2,34 (% anual)
- ✅ WB_PIB_REAL_CREC · USA · 2020 → 2020: -2,08 (% anual)

### u08 · completa · h1 · complejo

**Durante la hiperinflación alemana de 1923, ¿a cuántos marcos de papel se cambiaba un dólar en su peor momento? ¿Qué tipo de conversión se fijó al introducir el Rentenmark y en qué respaldo se apoyaba?**
*Pone a prueba: cifra extrema + mecanismo*

Claves: 4/4 en `wp_es_rentenmark`, `wp_es_hiperinflacion_en_la_republica_de_weimar`
- ✅ 4,2 billones / 4.2 billones / 4 200 000 000 000 / 4.200.000.000.000 → `wp_es_rentenmark`, `wp_es_crisis_de_las_hipotecas_subprime`
- ✅ Rentenmark → `wp_es_hiperinflacion_en_la_republica_de_weimar`, `wp_es_papiermark`, `wp_es_rentenmark`, `wp_es_milagro_economico_aleman`
- ✅ un billón de marcos / 1 billón de marcos / 1 000 000 000 000 / 1.000.000.000.000 → `wp_es_hiperinflacion`, `wp_es_papiermark`, `wp_es_rentenmark`, `wp_es_reparaciones_de_la_primera_guerra_mundial`
- ✅ hipoteca sobre / hipotecas sobre / tierras agrícolas / terrenos agrícolas → `doc_pactos_moncloa_1977`, `wp_es_hiperinflacion`, `wp_es_hiperinflacion_en_la_republica_de_weimar`, `wp_es_historia_economica_de_los_estados_unidos` y 14 más

Datos: 1/1
- ✅ JST_TIPO_CAMBIO_USD · DEU · 1923 → 1923: 0,53 (unidades de moneda nacional histórica por dólar)

### u09 · completa · h3 · complejo

**¿Qué nivel máximo alcanzó el tipo de los fondos federales bajo Paul Volcker? ¿Cómo contribuyó esa política a desencadenar la crisis de la deuda latinoamericana de 1982, y qué país anunció primero que no podía pagar?**
*Pone a prueba: multisalto entre dos eventos*

Claves: 5/5 en `wp_es_alan_greenspan`, `wp_es_transicion_espanola`
- ✅ Volcker → `wp_es_hiperinflacion`, `wp_es_ley_glass_steagall`, `wp_es_sistema_financiero_global`, `wp_es_alan_greenspan` y 6 más
- ✅ fondos federales → `doc_bce_informe_2012`, `wp_es_sistema_de_la_reserva_federal`, `wp_es_alan_greenspan`, `wp_es_lunes_negro_1987` y 3 más
- ✅ 20 % / 20 por ciento / 19,1 % / 19,5 % → `doc_bce_informe_2012`, `doc_bde_informe_2020`, `doc_bde_informe_2022`, `wp_es_comunismo_de_guerra` y 72 más
- ✅ México → `doc_bce_informe_2012`, `doc_bde_informe_2020`, `doc_bde_informe_2022`, `doc_decreto_expropiacion_petrolera_1938` y 66 más
- ✅ agosto de 1982 → `wp_es_crisis_de_la_deuda_latinoamericana`, `wp_es_transicion_espanola`

Datos: 1/1
- ✅ JST_TIPO_CORTO · USA · 1979–1982 → 1979: 11,19, 1980: 13,35, 1981: 16,39, 1982: 12,24 (% anual)

### u10 · completa · h2, h3 · complejo

**Compara el Plan de Estabilización español de 1959 con los Pactos de la Moncloa de 1977. contexto macroeconómico, nivel de inflación en cada momento, objetivos y principales medidas.**
*Pone a prueba: comparativa, historia económica española*

Claves: 6/6 en `wp_es_historia_economica_de_espana`, `doc_bde_malo_1959`
- ✅ Plan de Estabilización → `doc_bde_malo_1959`, `doc_bde_velarde_1959`, `wp_es_banco_de_espana`, `wp_es_emigracion_espanola` y 12 más
- ✅ Pactos de la Moncloa → `doc_bde_malo_1959`, `doc_pactos_moncloa_1977`, `wp_es_historia_economica_de_espana`, `wp_es_economia_de_espana` y 2 más
- ✅ 60 pesetas → `wp_es_historia_economica_de_espana`, `wp_es_plan_de_estabilizacion_de_1959`
- ✅ Fondo Monetario Internacional / FMI / OECE → `doc_bde_malo_1959`, `doc_bde_velarde_1959`, `doc_bce_informe_2012`, `doc_bde_informe_2020` y 95 más
- ✅ moderación salarial / 22 % / banda salarial / aumentos salariales → `doc_bde_informe_2022`, `wp_es_economia_de_la_union_sovietica`, `wp_es_historia_economica_de_argentina`, `wp_es_historia_economica_de_espana` y 22 más
- ✅ 26,4 % / 24,5 % / 47 % / 44,7 % → `doc_bce_informe_2012`, `doc_bde_informe_2020`, `doc_bde_informe_2022`, `wp_es_historia_economica_de_argentina` y 11 más

Datos: 2/2
- ✅ JST_INFLACION · ESP · 1957–1960 → 1957: 10,78, 1958: 13,37, 1959: 7,30, 1960: 1,21 (% anual)
- ✅ WB_INFLACION · ESP · 1977 → 1977: 24,54 (% anual)

### u11 · completa · h4 · complejo

**En la crisis del Sistema Monetario Europeo de 1992-93, ¿qué monedas abandonaron el mecanismo de cambios, qué papel tuvo la política del Bundesbank tras la reunificación y cómo se modificaron las bandas de fluctuación en agosto de 1993?**
*Pone a prueba: causa-efecto, varios actores*

Claves: 7/7 en `wp_es_mecanismo_de_tipos_de_cambio`, `wp_es_sistema_financiero_global`
- ✅ Sistema Monetario Europeo → `doc_cvce_espana_ce`, `doc_bde_informe_2020`, `doc_bde_informe_2022`, `doc_tfue_politica_economica_monetaria` y 8 más
- ✅ libra esterlina / libra → `doc_bce_informe_2012`, `doc_bde_informe_2020`, `doc_bde_informe_2022`, `wp_es_banco_de_inglaterra` y 30 más
- ✅ lira → `wp_es_mecanismo_de_tipos_de_cambio`
- ✅ Bundesbank → `doc_bce_informe_2012`, `wp_es_guerra_de_divisas`, `wp_es_hiperinflacion`, `wp_es_historia_economica_de_alemania` y 4 más
- ✅ reunificación → `doc_bde_malo_1959`, `wp_es_historia_economica_de_alemania`, `wp_es_plan_young`, `wp_es_reparaciones_de_la_primera_guerra_mundial` y 8 más
- ✅ 15 % / ±15 / más o menos 15 → `doc_bce_informe_2012`, `doc_bde_informe_2020`, `doc_bde_informe_2022`, `wp_es_crisis_financiera` y 47 más
- ✅ agosto de 1993 → `wp_es_sistema_monetario_europeo`, `wp_es_ley_de_convertibilidad_del_austral`, `wp_es_mecanismo_de_tipos_de_cambio`

### u12 · parcial · h4 · complejo

**Durante la crisis asiática de 1997-98, ¿por qué Malasia rechazó el programa del FMI y optó por controles de capital? ¿Qué concluyó la evidencia empírica posterior sobre esa decisión frente a la de Tailandia, Indonesia y Corea del Sur?**
*Pone a prueba: debate académico + comparativa*

Claves: 6/7 en `wp_es_controles_de_capital`, `doc_bce_informe_2012` (en todo el corpus: 7/7)
- ✅ Malasia → `doc_bce_informe_2012`, `wp_es_guerra_de_divisas`, `wp_es_descolonizacion`, `wp_es_organizacion_de_paises_exportadores_de_petroleo` y 7 más
- ✅ controles de capital / control de capitales / controles de capitales / control de capital → `doc_bde_malo_1959`, `wp_es_guerra_de_divisas`, `wp_es_sistema_financiero_global`, `wp_es_sistema_monetario_europeo` y 8 más
- ✅ Mahathir → `wp_es_controles_de_capital`, `wp_es_crisis_financiera_asiatica`
- ⚠️ Kaplan → `wp_es_american_international_group`
- ✅ Tailandia → `doc_bce_informe_2012`, `wp_es_guerra_de_divisas`, `wp_es_banco_mundial`, `wp_es_paridad_de_poder_adquisitivo` y 7 más
- ✅ Indonesia → `doc_bce_informe_2012`, `wp_es_guerra_de_divisas`, `wp_es_banco_internacional_de_reconstruccion_y_fomento`, `wp_es_banco_mundial` y 15 más
- ✅ Corea del Sur → `doc_bce_informe_2012`, `doc_bde_informe_2020`, `doc_bde_informe_2022`, `wp_es_economia_de_la_union_sovietica` y 28 más

### u13 · completa · h3, h4 · complejo

**¿Qué acordaron el Acuerdo del Plaza (1985) y el Acuerdo del Louvre (1987)? ¿Cuánto se apreció el yen frente al dólar entre ambos, y qué relación se ha establecido entre esa apreciación y la burbuja de activos japonesa de finales de los 80?**
*Pone a prueba: multisalto + cifras de tipo de cambio*

Claves: 6/6 en `wp_es_yen`, `wp_es_acuerdo_del_louvre`
- ✅ Acuerdo del Plaza / Acuerdos del Plaza / Acuerdo de Plaza → `wp_es_guerra_de_divisas`, `wp_es_acuerdo_del_louvre`, `wp_es_acuerdo_del_plaza`, `wp_es_paul_volcker` y 2 más
- ✅ Acuerdo del Louvre / Acuerdos del Louvre → `wp_es_acuerdo_del_louvre`, `wp_es_acuerdo_del_plaza`
- ✅ yen → `doc_bce_informe_2012`, `doc_bde_informe_2020`, `doc_bde_informe_2022`, `wp_es_guerra_de_divisas` y 10 más
- ✅ 240 yenes / 242 yenes / 235 yenes / 250 yenes → `wp_es_yen`
- ✅ 150 yenes / 153 yenes / 120 yenes / 140 yenes → `wp_es_yen`
- ✅ burbuja → `doc_bce_informe_2012`, `doc_bush_economia_2008_09_19`, `wp_es_banco_de_inglaterra`, `wp_es_crisis_financiera` y 47 más

Datos: 1/1
- ✅ JST_TIPO_CAMBIO_USD · JPN · 1985–1987 → 1985: 200,50, 1986: 159,10, 1987: 123,50 (unidades de moneda nacional histórica por dólar)

### u14 · completa · h2, h5 · complejo

**Compara la Gran Depresión (1929-33) y la Gran Recesión (2007-09) en EE. UU. en cuanto a caída acumulada del PIB real, tasa de paro máxima y respuesta monetaria y fiscal. ¿Qué lecciones de la primera se aplicaron explícitamente en la segunda?**
*Pone a prueba: comparativa numérica entre épocas*

Claves: 7/7 en `wp_es_gran_recesion`, `wp_es_guerra_de_divisas`
- ✅ Gran Depresión → `wp_es_banco_de_inglaterra`, `wp_es_crecimiento_economico`, `wp_es_crisis_financiera`, `wp_es_economia_de_la_union_sovietica` y 77 más
- ✅ Gran Recesión → `wp_es_austeridad_economica`, `wp_es_causas_de_la_gran_depresion`, `wp_es_deflacion`, `wp_es_fondo_monetario_internacional` y 27 más
- ✅ 25 % / 24,9 % / 25 por ciento → `doc_bce_informe_2012`, `doc_bde_informe_2020`, `doc_bde_informe_2022`, `wp_es_crisis_financiera` y 64 más
- ✅ 10 % / 10 por ciento → `doc_bce_informe_2012`, `doc_bde_informe_2020`, `doc_bde_informe_2022`, `wp_es_banco_de_inglaterra` y 83 más
- ✅ Bernanke → `doc_bde_informe_2022`, `doc_bush_economia_2008_09_19`, `wp_es_crisis_financiera`, `wp_es_guerra_de_divisas` y 11 más
- ✅ expansión cuantitativa / flexibilización cuantitativa / quantitative easing / flexibilización monetaria → `doc_bde_informe_2022`, `wp_es_guerra_de_divisas`, `wp_es_deflacion`, `wp_es_politica_monetaria` y 3 más
- ✅ Ley de Reinversión y Recuperación / American Recovery / estímulo fiscal / plan de estímulo → `doc_bde_informe_2020`, `wp_es_comercio_de_derechos_de_emision`, `wp_es_aumento_de_la_inflacion_de_2021_2023`, `wp_es_crisis_financiera_de_2007_2008` y 2 más

Datos: 4/4
- ✅ JST_DESEMPLEO · USA · 1929–1933 → 1929: 3,20, 1930: 8,70, 1931: 15,90, 1932: 23,60, 1933: 24,90 (% de la población activa)
- ✅ MPD_PIB_PC_REAL · USA · 1929–1933 → 1929: 11 954,24, 1930: 10 694,98, 1931: 9 930,96, 1932: 8 380,50, 1933: 8 048,22 (dólares internacionales de 2011 (PPA) por habitante)
- ✅ WB_DESEMPLEO · USA · 2007–2010 → 2007: 4,62, 2008: 5,78, 2009: 9,25, 2010: 9,63 (% de la población activa)
- ✅ WB_PIB_REAL_CREC · USA · 2007–2009 → 2007: 2,00, 2008: 0,11, 2009: -2,58 (% anual)

### u15 · completa · h4, h5 · complejo

**Sobre la crisis argentina de 2001, ¿cómo funcionaba la Ley de Convertibilidad, qué fue el "corralito" y cuál fue el importe aproximado de la deuda en default? ¿En qué se diferenciaron las reestructuraciones de 2005 y 2020?**
*Pone a prueba: mecanismo + seguimiento temporal largo*

Claves: 7/7 en `wp_es_historia_de_la_deuda_externa_argentina`
- ✅ Ley de Convertibilidad / convertibilidad → `wp_es_banco_de_inglaterra`, `wp_es_conferencia_de_genova`, `wp_es_hiperinflacion`, `wp_es_historia_economica_de_argentina` y 24 más
- ✅ un peso igual a un dólar / un peso por dólar / uno a uno / 1 a 1 → `doc_bce_informe_2012`, `doc_bde_informe_2020`, `doc_bde_informe_2022`, `wp_es_conferencia_de_genova` y 40 más
- ✅ corralito → `wp_es_banco_de_espana`, `wp_es_crisis_financiera`, `wp_es_historia_economica_de_argentina`, `wp_es_panico_bancario` y 14 más
- ✅ default / cesación de pagos / suspensión de pagos → `wp_es_crisis_financiera`, `wp_es_historia_economica_de_argentina`, `wp_es_economia_de_espana_durante_el_periodo_de_autarquia`, `wp_es_gran_depresion` y 19 más
- ✅ 93 000 millones / 93.000 millones / 95 000 millones / 95.000 millones → `doc_pactos_moncloa_1977`, `wp_es_historia_economica_de_alemania`, `wp_es_ocupacion_del_ruhr`, `wp_es_tratado_de_versalles_1919` y 16 más
- ✅ canje de 2005 / reestructuración de 2005 / reestructuración de la deuda de 2005 / canje de deuda de 2005 → `wp_es_historia_de_la_deuda_externa_argentina`, `wp_es_juicio_de_los_fondos_buitre_contra_argentina`
- ✅ reestructuración de 2020 / canje de 2020 / reestructuración de la deuda de 2020 / canje de deuda de 2020 → `wp_es_historia_de_la_deuda_externa_argentina`, `wp_es_crisis_economica_en_argentina_1998_2002`, `wp_es_crisis_economica_en_argentina_2018_presente`

### u16 · completa · h5 · complejo

**En la reestructuración de la deuda griega de 2012 (PSI), ¿qué porcentaje de quita nominal sufrieron los acreedores privados? ¿Qué nivel máximo de deuda pública sobre PIB alcanzó Grecia en la década de 2010?**
*Pone a prueba: cifras precisas de crisis reciente*

Claves: 3/3 en `doc_bce_informe_2012`, `wp_es_euro`
- ✅ PSI / participación del sector privado / Private Sector Involvement → `doc_bce_informe_2012`, `wp_es_sistema_financiero_global`, `wp_es_reforma_economica_china`
- ✅ 53,5 % / 53,5 / 53.5 → `wp_es_euro`, `wp_es_crisis_de_la_deuda_soberana_en_grecia`, `wp_es_crisis_del_euro`
- ✅ quita → `doc_bce_informe_2012`, `doc_bde_informe_2020`, `wp_es_historia_economica_de_argentina`, `wp_es_revolucion_industrial` y 7 más

Datos: 1/1
- ✅ ES_DEUDA_PUBLICA · GRC · 2010–2019 → 2010: 147,80, 2011: 175,10, 2012: 164,10, 2013: 180,40, 2014: 182,70, 2015: 179,60 (% del PIB)

### u17 · completa · h5 · complejo

**¿Qué dijo Mario Draghi en Londres en julio de 2012, qué instrumento creó después el BCE y por qué nunca llegó a activarse? ¿Qué relación tiene con el Instrumento para la Protección de la Transmisión (TPI) de 2022?**
*Pone a prueba: política monetaria, continuidad entre décadas*

Claves: 5/5 en `doc_bce_informe_2012`, `wp_es_crisis_economica_espanola_2008_2014`
- ✅ Draghi → `doc_bce_informe_2012`, `wp_es_guerra_de_divisas`, `wp_es_pacto_de_estabilidad_y_crecimiento`, `wp_es_crisis_de_la_deuda_soberana_en_grecia` y 4 más
- ✅ whatever it takes / cueste lo que cueste / lo que sea necesario / todo lo necesario → `doc_bde_informe_2020`, `doc_tfue_politica_economica_monetaria`, `wp_es_segunda_republica_espanola`, `wp_es_crisis_economica_espanola_2008_2014`
- ✅ 26 de julio de 2012 / julio de 2012 → `doc_bce_informe_2012`, `doc_bde_informe_2022`, `wp_es_austeridad_economica`, `wp_es_mercosur` y 6 más
- ✅ Operaciones Monetarias de Compraventa / operaciones monetarias sin restricciones / OMT → `doc_bce_informe_2012`, `wp_es_operaciones_monetarias_sin_restricciones`
- ✅ Instrumento para la Protección de la Transmisión / instrumento de protección de la transmisión / TPI → `doc_bce_informe_2012`, `doc_bde_informe_2022`

### u18 · completa · h3 · complejo

**Tras la estanflación de los años 70, ¿cómo cambió la crítica de Lucas el uso de la curva de Phillips en la política económica? ¿Qué papel tuvo ese cambio en la adopción de bancos centrales independientes y objetivos de inflación en los 80 y 90?**
*Pone a prueba: historia del pensamiento económico + política*

Claves: 5/5 en `wp_es_robert_lucas`, `doc_bce_informe_2012`
- ✅ crítica de Lucas → `wp_es_critica_de_lucas`, `wp_es_robert_lucas`
- ✅ curva de Phillips → `wp_es_milton_friedman`, `wp_es_robert_solow`, `wp_es_critica_de_lucas`, `wp_es_curva_de_phillips` y 4 más
- ✅ expectativas racionales → `wp_es_ciclo_economico`, `wp_es_curva_de_phillips`, `wp_es_monetarismo`, `wp_es_robert_lucas`
- ✅ independencia del banco central / bancos centrales independientes / banco central independiente / independencia de los bancos centrales → `doc_bce_informe_2012`, `wp_es_banco_central`, `wp_es_conferencia_de_genova`, `wp_es_gran_moderacion` y 3 más
- ✅ objetivo de inflación / objetivos de inflación / metas de inflación / inflation targeting → `doc_bce_informe_2012`, `doc_bde_informe_2020`, `wp_es_historia_economica_de_argentina`, `wp_es_inflacion` y 1 más

### u19 · completa · h5 · complejo

**¿Qué máximos de inflación interanual alcanzaron EE. UU. y la eurozona en el ciclo 2021-2023 y en qué meses? ¿Cómo evolucionó el debate sobre si era "transitoria", y cuándo empezaron la Fed y el BCE a subir tipos?**
*Pone a prueba: datos recientes + cronología fina*

Claves: 5/5 en `doc_bde_informe_2022`, `wp_es_historia_de_la_deuda_externa_argentina`
- ✅ 9,1 % / 9.1 % → `wp_es_historia_de_la_deuda_externa_argentina`, `wp_es_inflacion_en_argentina`, `wp_es_disolucion_de_la_union_sovietica`, `wp_es_aumento_de_la_inflacion_de_2021_2023` y 2 más
- ✅ 10,6 % / 10.6 % → `doc_bde_informe_2020`, `doc_bde_informe_2022`, `wp_es_historia_de_la_deuda_externa_argentina`, `wp_es_historia_economica_de_chile` y 1 más
- ✅ transitoria / transitorio → `doc_pactos_moncloa_1977`, `doc_cvce_negociaciones`, `doc_cvce_firma_tratado`, `doc_bce_informe_2012` y 16 más
- ✅ marzo de 2022 → `doc_bde_informe_2022`, `wp_es_historia_economica_de_alemania`, `wp_es_crisis_energetica_mundial_de_2021_2023`, `wp_es_escasez_global_de_chips_2020_2023` y 1 más
- ✅ julio de 2022 → `doc_bde_informe_2022`, `wp_es_euro`

Datos: 2/2
- ✅ WB_INFLACION · USA · 2021–2023 → 2021: 4,70, 2022: 8,00, 2023: 4,12 (% anual)
- ✅ ES_INFLACION · ESTAT:EA20 · 2021–2023 → 2021: 2,60, 2022: 8,40, 2023: 5,40 (% anual)

### u20 · completa · h5 · complejo

**En 2025, la administración Trump impuso una nueva oleada de aranceles. ¿Qué nivel alcanzó el arancel efectivo medio de EE. UU. según las estimaciones de entonces, cómo se compara con el de la época de la ley Smoot-Hawley y cuál es la situación más reciente?**
*Pone a prueba: actualidad "hasta hoy" + comparación histórica*

Claves: 4/4 en `wp_es_aranceles_en_la_segunda_presidencia_de_donald_trump`, `wp_es_impacto_socioeconomico_de_la_pandemia_de_covid_19`
- ✅ Trump → `wp_es_banco_internacional_de_reconstruccion_y_fomento`, `wp_es_historia_de_la_union_europea`, `wp_es_historia_de_la_deuda_externa_argentina`, `wp_es_neoliberalismo` y 11 más
- ✅ Día de la Liberación / Liberation Day → `wp_es_aranceles_del_dia_de_la_liberacion`, `wp_es_aranceles_en_la_segunda_presidencia_de_donald_trump`, `wp_es_colapso_bursatil_de_2025`
- ✅ arancel efectivo / tipo arancelario efectivo / arancel medio efectivo / tasa arancelaria efectiva → `wp_es_gran_depresion`, `wp_es_ley_hawley_smoot`, `wp_es_aranceles_en_la_segunda_presidencia_de_donald_trump`
- ✅ Smoot-Hawley / Hawley-Smoot → `wp_es_historia_economica_de_los_estados_unidos`, `wp_es_plan_young`, `wp_es_proteccionismo`, `wp_es_crac_del_29` y 7 más

### p01 · completa · h1 · basico

**¿Qué desencadenó el pánico financiero de 1907 en Estados Unidos y qué institución se creó como consecuencia?**
*Pone a prueba: causa-efecto, origen de la Reserva Federal*

Claves: 5/5 en `wp_es_sistema_financiero_global`
- ✅ pánico de 1907 / pánico financiero de 1907 → `wp_es_crisis_financiera`, `wp_es_panico_financiero_de_1907`, `wp_es_causas_de_la_gran_depresion`, `wp_es_crac_del_29` y 1 más
- ✅ Knickerbocker → `wp_es_panico_financiero_de_1907`, `wp_es_sistema_financiero_global`
- ✅ Morgan → `wp_es_hiperinflacion_en_la_republica_de_weimar`, `wp_es_historia_economica_de_argentina`, `wp_es_historia_economica_de_la_primera_guerra_mundial`, `wp_es_plan_young` y 17 más
- ✅ Reserva Federal → `doc_bce_informe_2012`, `doc_bde_informe_2020`, `doc_bde_informe_2022`, `doc_bush_economia_2008_09_19` y 65 más
- ✅ 1913 → `wp_es_comunismo_de_guerra`, `wp_es_destruccion_creativa`, `wp_es_economia_de_la_union_sovietica`, `wp_es_felices_anos_veinte` y 21 más

### p02 · completa · h1 · basico

**¿Qué establecieron los planes Dawes y Young sobre las reparaciones de guerra alemanas?**
*Pone a prueba: dos planes sucesivos*

Claves: 5/5 en `wp_es_plan_dawes`
- ✅ Plan Dawes → `wp_es_felices_anos_veinte`, `wp_es_ocupacion_del_ruhr`, `wp_es_plan_dawes`, `wp_es_plan_young` y 3 más
- ✅ 1924 → `wp_es_conferencia_de_genova`, `wp_es_dictadura_de_primo_de_rivera`, `wp_es_economia_de_la_union_sovietica`, `wp_es_emigracion_espanola` y 20 más
- ✅ Plan Young → `wp_es_banco_de_pagos_internacionales`, `wp_es_plan_dawes`, `wp_es_plan_young`, `wp_es_reparaciones_de_la_primera_guerra_mundial`
- ✅ 1929 → `wp_es_conferencia_de_genova`, `wp_es_crisis_financiera`, `wp_es_dictadura_de_primo_de_rivera`, `wp_es_economia_de_la_union_sovietica` y 51 más
- ✅ reparaciones → `doc_bce_informe_2012`, `doc_bde_informe_2020`, `doc_ley_reforma_agraria_1932`, `wp_es_banco_de_pagos_internacionales` y 23 más

### p03 · completa · h1 · basico

**¿Qué fue la Nueva Política Económica (NEP) soviética y por qué sustituyó al comunismo de guerra?**
*Pone a prueba: concepto + contexto*

Claves: 3/3 en `wp_es_comunismo_de_guerra`
- ✅ Nueva Política Económica / NEP → `wp_es_comunismo_de_guerra`, `wp_es_economia_de_la_union_sovietica`, `wp_es_historia_economica_de_los_estados_unidos`, `wp_es_nueva_politica_economica` y 2 más
- ✅ 1921 → `wp_es_banco_de_espana`, `wp_es_banco_de_inglaterra`, `wp_es_comunismo_de_guerra`, `wp_es_dictadura_de_primo_de_rivera` y 19 más
- ✅ comunismo de guerra → `wp_es_comunismo_de_guerra`, `wp_es_economia_de_la_union_sovietica`, `wp_es_nueva_politica_economica`

### p04 · completa · h1, h2 · complejo

**¿Cuándo volvió el Reino Unido al patrón oro tras la Primera Guerra Mundial y cuándo lo abandonó definitivamente?**
*Pone a prueba: cronología del patrón oro*

Claves: 4/4 en `wp_es_patron_oro`
- ✅ patrón oro → `wp_es_banco_central`, `wp_es_banco_de_inglaterra`, `wp_es_conferencia_de_genova`, `wp_es_guerra_de_divisas` y 23 más
- ✅ 1925 → `wp_es_conferencia_de_genova`, `wp_es_dictadura_de_primo_de_rivera`, `wp_es_economia_de_la_union_sovietica`, `wp_es_felices_anos_veinte` y 22 más
- ✅ Churchill → `wp_es_patron_oro`, `wp_es_acuerdos_de_bretton_woods`, `wp_es_causas_de_la_gran_depresion`, `wp_es_consenso_de_posguerra` y 7 más
- ✅ 1931 → `doc_ley_reforma_agraria_1932`, `wp_es_banco_de_espana`, `wp_es_banco_de_inglaterra`, `wp_es_conferencia_de_genova` y 36 más

### p05 · completa · h1 · basico

**¿Qué criticaba Keynes en "Las consecuencias económicas de la paz"?**
*Pone a prueba: obra concreta*

Claves: 3/3 en `wp_es_john_maynard_keynes`
- ✅ consecuencias económicas de la paz → `wp_es_john_maynard_keynes`, `wp_es_las_consecuencias_economicas_de_la_paz`
- ✅ Tratado de Versalles / Versalles → `wp_es_banco_de_pagos_internacionales`, `wp_es_hiperinflacion`, `wp_es_hiperinflacion_en_la_republica_de_weimar`, `wp_es_historia_economica_de_alemania` y 14 más
- ✅ reparaciones → `doc_bce_informe_2012`, `doc_bde_informe_2020`, `doc_ley_reforma_agraria_1932`, `wp_es_banco_de_pagos_internacionales` y 23 más

### p06 · completa · h2 · basico

**¿Qué medidas tomó Roosevelt en 1933 para frenar la crisis bancaria?**
*Pone a prueba: medidas concretas del New Deal*

Claves: 4/4 en `wp_es_new_deal`
- ✅ Ley de Emergencia Bancaria / Emergency Banking → `wp_es_causas_de_la_gran_depresion`, `wp_es_ley_de_emergencia_bancaria`, `wp_es_new_deal`
- ✅ feriado bancario / vacaciones bancarias / cierre de los bancos / cierre de bancos → `wp_es_hiperinflacion`, `wp_es_panico_bancario`, `wp_es_ley_de_emergencia_bancaria`, `wp_es_new_deal` y 2 más
- ✅ Glass-Steagall → `wp_es_corporacion_federal_de_seguro_de_depositos`, `wp_es_ley_glass_steagall`, `wp_es_ley_de_emergencia_bancaria`, `wp_es_new_deal` y 3 más
- ✅ Corporación Federal de Seguro de Depósitos / FDIC → `doc_bush_economia_2008_09_19`, `doc_bush_economia_2008_10_14`, `wp_es_panico_bancario`, `wp_es_corporacion_federal_de_seguro_de_depositos` y 8 más

### p07 · completa · h2 · basico

**¿Qué fue la ley arancelaria Hawley-Smoot y qué efectos tuvo sobre el comercio mundial?**
*Pone a prueba: proteccionismo de entreguerras*

Claves: 3/3 en `wp_es_historia_economica_de_los_estados_unidos`
- ✅ Hawley-Smoot / Smoot-Hawley → `wp_es_historia_economica_de_los_estados_unidos`, `wp_es_plan_young`, `wp_es_proteccionismo`, `wp_es_crac_del_29` y 7 más
- ✅ 1930 → `doc_bde_malo_1959`, `doc_bde_velarde_1959`, `wp_es_banco_de_pagos_internacionales`, `wp_es_crisis_financiera` y 57 más
- ✅ represalia / represalias → `wp_es_guerra_de_divisas`, `wp_es_historia_economica_de_los_estados_unidos`, `wp_es_proteccionismo`, `wp_es_tratado_de_versalles_1919` y 11 más

### p08 · completa · h2 · basico

**¿Cuánto dinero movilizó el Plan Marshall y qué organismo europeo se creó para gestionarlo?**
*Pone a prueba: cifra + institución*

Claves: 3/3 en `wp_es_plan_marshall`
- ✅ Plan Marshall → `wp_es_economia_de_la_union_sovietica`, `wp_es_historia_economica_de_alemania`, `wp_es_reparaciones_de_la_primera_guerra_mundial`, `wp_es_acuerdos_de_bretton_woods` y 11 más
- ✅ 13 000 millones / 13.000 millones / 12 000 millones / 12.000 millones → `wp_es_new_deal`, `wp_es_plan_marshall`, `wp_es_crisis_de_la_deuda_latinoamericana`, `wp_es_historia_de_la_deuda_externa_argentina` y 2 más
- ✅ Organización Europea para la Cooperación Económica / OECE → `doc_bde_velarde_1959`, `wp_es_banco_de_espana`, `wp_es_organizacion_europea_para_la_cooperacion_economica`, `wp_es_plan_marshall` y 2 más

### p09 · completa · h2 · basico

**¿En qué consistió la autarquía económica del primer franquismo y qué consecuencias tuvo?**
*Pone a prueba: historia económica de España*

Claves: 4/4 en `wp_es_economia_de_espana_durante_el_periodo_de_autarquia`
- ✅ autarquía → `doc_bde_malo_1959`, `wp_es_emigracion_espanola`, `wp_es_historia_economica_de_alemania`, `wp_es_historia_economica_de_espana` y 12 más
- ✅ racionamiento / cartillas de racionamiento → `wp_es_comunismo_de_guerra`, `wp_es_economia_de_la_union_sovietica`, `wp_es_historia_economica_de_espana`, `wp_es_nueva_politica_economica` y 11 más
- ✅ Instituto Nacional de Industria / INI → `doc_bde_informe_2020`, `wp_es_historia_economica_de_espana`, `wp_es_economia_de_espana_durante_el_periodo_de_autarquia`, `wp_es_milagro_economico_espanol` y 1 más
- ✅ estraperlo / mercado negro → `wp_es_comunismo_de_guerra`, `wp_es_hiperinflacion`, `wp_es_economia_de_espana_durante_el_periodo_de_autarquia`, `wp_es_harry_dexter_white` y 8 más

### p10 · completa · h2 · basico

**¿Qué explica el crecimiento económico español de los años sesenta?**
*Pone a prueba: historia económica de España*

Claves: 4/4 en `wp_es_milagro_economico_espanol`
- ✅ milagro económico español / desarrollismo → `wp_es_historia_economica_de_argentina`, `wp_es_inflacion`, `wp_es_desarrollismo`, `wp_es_economia_de_espana_durante_el_periodo_de_autarquia` y 7 más
- ✅ turismo → `doc_bde_informe_2020`, `doc_bde_informe_2022`, `wp_es_economia_de_australia`, `wp_es_economia_de_la_union_sovietica` y 24 más
- ✅ emigración / remesas → `doc_bde_velarde_1959`, `doc_pactos_moncloa_1977`, `doc_bce_informe_2012`, `wp_es_economia_de_la_union_sovietica` y 26 más
- ✅ Planes de Desarrollo / Plan de Desarrollo → `wp_es_historia_economica_de_espana`, `wp_es_banco_internacional_de_reconstruccion_y_fomento`, `wp_es_desarrollismo`, `wp_es_milagro_economico_espanol` y 1 más

Datos: 1/1
- ✅ MPD_PIB_PC_REAL · ESP · 1960–1973 → 1960: 5 031,57, 1961: 5 581,44, 1962: 6 075,91, 1963: 6 631,57, 1964: 6 938,49, 1965: 7 411,98 (dólares internacionales de 2011 (PPA) por habitante)

### p11 · completa · h2, h3 · complejo

**¿En qué consiste el dilema de Triffin y qué relación tiene con el fin de Bretton Woods?**
*Pone a prueba: concepto teórico + consecuencia histórica*

Claves: 4/4 en `wp_es_dilema_de_triffin`
- ✅ Triffin → `wp_es_bancor`, `wp_es_dilema_de_triffin`, `wp_es_sistema_financiero_global`
- ✅ liquidez → `doc_bde_malo_1959`, `doc_bce_informe_2012`, `doc_bde_informe_2020`, `doc_bde_informe_2022` y 68 más
- ✅ déficit → `doc_bde_malo_1959`, `doc_bde_velarde_1959`, `doc_pactos_moncloa_1977`, `doc_bce_informe_2012` y 119 más
- ✅ Bretton Woods → `doc_bde_velarde_1959`, `wp_es_banco_de_pagos_internacionales`, `wp_es_guerra_de_divisas`, `wp_es_historia_economica_de_los_estados_unidos` y 32 más

### p12 · completa · h2, h4 · basico

**¿Qué propuso la Declaración Schuman y qué organización nació de ella?**
*Pone a prueba: origen de la integración europea*

Claves: 3/3 en `wp_es_comunidad_europea_del_carbon_y_del_acero`
- ✅ Schuman → `wp_es_comunidad_europea_del_carbon_y_del_acero`, `wp_es_declaracion_schuman`, `wp_es_historia_de_la_union_europea`, `wp_es_tratados_de_roma` y 2 más
- ✅ 9 de mayo de 1950 → `wp_es_comunidad_europea_del_carbon_y_del_acero`, `wp_es_declaracion_schuman`, `wp_es_historia_de_la_union_europea`
- ✅ Comunidad Europea del Carbón y del Acero / CECA → `doc_cvce_negociaciones`, `doc_cvce_firma_tratado`, `doc_bde_informe_2020`, `doc_bde_informe_2022` y 13 más

### p13 · completa · h3 · basico

**¿Qué es la estanflación y por qué contradecía la curva de Phillips?**
*Pone a prueba: concepto*

Claves: 2/2 en `wp_es_milton_friedman`
- ✅ estanflación → `wp_es_john_maynard_keynes`, `wp_es_onda_de_kondratiev`, `wp_es_estado_del_bienestar`, `wp_es_keynesianismo` y 12 más
- ✅ curva de Phillips → `wp_es_milton_friedman`, `wp_es_robert_solow`, `wp_es_critica_de_lucas`, `wp_es_curva_de_phillips` y 4 más

### p14 · completa · h3 · basico

**¿Qué provocó la crisis del petróleo de 1979 y cómo evolucionó el precio del crudo?**
*Pone a prueba: causa + serie de precios*

Claves: 2/2 en `wp_es_historia_economica_de_espana`
- ✅ crisis del petróleo de 1979 / segunda crisis del petróleo → `wp_es_historia_economica_de_espana`, `wp_es_crisis_del_petroleo_de_1979`, `wp_es_transicion_espanola`, `wp_es_yen` y 1 más
- ✅ Revolución iraní / revolución islámica / Irán → `doc_bce_informe_2012`, `wp_es_historia_economica_de_espana`, `wp_es_conferencia_de_bretton_woods`, `wp_es_produccion_militar_durante_la_segunda_guerra_mundial` y 14 más

Datos: 1/1
- ✅ FRED_PETROLEO_WTI · MERCADO:INTERNACIONAL · 1978–1981 → 1978: 14,85, 1979: 22,40, 1980: 37,38, 1981: 36,67 (US$ corrientes por barril)

### p15 · completa · h3, h4 · basico

**¿Qué medidas proponía el Consenso de Washington?**
*Pone a prueba: concepto + lista de medidas*

Claves: 5/5 en `wp_es_consenso_de_washington`
- ✅ Consenso de Washington → `wp_es_crecimiento_economico`, `wp_es_hiperinflacion`, `wp_es_fondo_monetario_internacional`, `wp_es_ajuste_estructural` y 8 más
- ✅ Williamson → `wp_es_crecimiento_economico`, `wp_es_consenso_de_washington`, `wp_es_neoliberalismo`, `wp_es_globalizacion`
- ✅ disciplina fiscal → `doc_bce_informe_2012`, `doc_bde_informe_2022`, `wp_es_ajuste_estructural`, `wp_es_consenso_de_washington` y 4 más
- ✅ privatización / privatizaciones → `wp_es_economia_de_australia`, `wp_es_economia_de_la_union_sovietica`, `wp_es_hiperinflacion`, `wp_es_historia_economica_de_alemania` y 28 más
- ✅ liberalización comercial / liberalización del comercio → `doc_bde_informe_2020`, `wp_es_john_maynard_keynes`, `wp_es_proteccionismo`, `wp_es_acuerdos_de_bretton_woods` y 8 más

### p16 · completa · h3 · basico

**¿Cuál era la inflación de España en 1977, cuando se firmaron los Pactos de la Moncloa?**
*Pone a prueba: dato numérico de fuente estadística*


Datos: 2/2
- ✅ WB_INFLACION · ESP · 1977 → 1977: 24,54 (% anual)
- ✅ JST_INFLACION · ESP · 1977 → 1977: 24,54 (% anual)

### p17 · completa · h3, h4 · complejo

**¿En qué consistió la reconversión industrial española de los años ochenta y qué sectores afectó?**
*Pone a prueba: historia económica de España*

Claves: 4/4 en `wp_es_reconversion_industrial`
- ✅ reconversión industrial → `wp_es_milagro_economico_espanol`, `wp_es_planes_de_desarrollo_de_espana`, `wp_es_economia_de_espana`, `wp_es_reconversion_industrial` y 2 más
- ✅ siderurgia / siderúrgico → `wp_es_economia_de_la_union_sovietica`, `wp_es_felices_anos_veinte`, `wp_es_historia_economica_de_alemania`, `wp_es_historia_economica_de_argentina` y 20 más
- ✅ naval / astilleros → `doc_cvce_espana_ce`, `wp_es_banco_de_inglaterra`, `wp_es_comunismo_de_guerra`, `wp_es_economia_de_la_union_sovietica` y 23 más
- ✅ Solchaga / Boyer → `doc_bde_malo_1959`, `wp_es_posfordismo`, `wp_es_reconversion_industrial`

### p18 · completa · h3 · complejo

**¿Cómo fue la hiperinflación boliviana de 1985 y cómo se detuvo?**
*Pone a prueba: caso latinoamericano concreto*

Claves: 4/4 en `wp_es_terapia_de_choque`
- ✅ Bolivia → `wp_es_hiperinflacion`, `wp_es_historia_economica_de_argentina`, `wp_es_inflacion`, `wp_es_periodo_de_entreguerras` y 15 más
- ✅ hiperinflación → `wp_es_economia_de_la_union_sovietica`, `wp_es_guerra_de_divisas`, `wp_es_hiperinflacion`, `wp_es_hiperinflacion_en_la_republica_de_weimar` y 33 más
- ✅ Decreto Supremo 21060 / Decreto 21060 / 21060 → `wp_es_crisis_economica_en_bolivia_1982_1985`, `wp_es_terapia_de_choque`
- ✅ Sachs → `doc_bde_informe_2020`, `wp_es_guerra_de_divisas`, `wp_es_brics`, `wp_es_crisis_financiera_asiatica` y 13 más

### p19 · completa · h4 · basico

**¿Qué criterios de convergencia fijó el Tratado de Maastricht para entrar en el euro?**
*Pone a prueba: cifras de los criterios*

Claves: 4/4 en `wp_es_criterios_de_convergencia`
- ✅ Maastricht → `doc_cvce_espana_ce`, `wp_es_banco_de_espana`, `wp_es_comunidad_economica_europea`, `wp_es_comunidad_europea_del_carbon_y_del_acero` y 16 más
- ✅ 3 % → `doc_bde_malo_1959`, `doc_bce_informe_2012`, `doc_bde_informe_2020`, `doc_bde_informe_2022` y 78 más
- ✅ 60 % → `doc_bce_informe_2012`, `doc_bde_informe_2020`, `doc_bde_informe_2022`, `wp_es_comunismo_de_guerra` y 43 más
- ✅ criterios de convergencia → `doc_bde_malo_1959`, `doc_bce_informe_2012`, `wp_es_historia_economica_de_espana`, `wp_es_criterios_de_convergencia` y 3 más

### p20 · completa · h4 · basico

**¿Cuándo entró España en la Comunidad Económica Europea y junto a qué país?**
*Pone a prueba: hito de España*

Claves: 3/3 en `doc_cvce_transicion_adhesion`
- ✅ 1 de enero de 1986 → `doc_cvce_espana_ce`, `doc_cvce_transicion_adhesion`, `doc_cvce_negociaciones`, `doc_cvce_firma_tratado` y 4 más
- ✅ Portugal → `doc_cvce_espana_ce`, `doc_cvce_transicion_adhesion`, `doc_cvce_negociaciones`, `doc_cvce_firma_tratado` y 50 más
- ✅ 12 de junio de 1985 → `doc_cvce_transicion_adhesion`, `doc_cvce_negociaciones`, `wp_es_historia_economica_de_espana`, `wp_es_transicion_espanola` y 1 más

### p21 · completa · h4 · basico

**¿A qué tipo de conversión se fijó la peseta frente al euro?**
*Pone a prueba: cifra exacta*

Claves: 2/2 en `wp_es_banco_de_espana`
- ✅ 166,386 → `wp_es_banco_de_espana`, `wp_es_historia_economica_de_espana`, `wp_es_peseta`
- ✅ peseta → `doc_bde_malo_1959`, `doc_cvce_espana_ce`, `wp_es_banco_de_espana`, `wp_es_dictadura_de_primo_de_rivera` y 11 más

### p22 · completa · h4 · complejo

**¿Qué causó la crisis económica española de 1993 y cuánto subió el paro?**
*Pone a prueba: historia económica de España + dato*

Claves: 3/3 en `doc_bde_malo_1959`, `wp_es_crisis_economica_espanola_2008_2014`
- ✅ crisis económica de 1993 / crisis de 1993 / recesión de 1993 → `wp_es_crisis_economica_espanola_2008_2014`
- ✅ devaluación / devaluaciones → `doc_bde_malo_1959`, `doc_tfue_politica_economica_monetaria`, `wp_es_banco_central`, `wp_es_crisis_financiera` y 60 más
- ✅ peseta → `doc_bde_malo_1959`, `doc_cvce_espana_ce`, `wp_es_banco_de_espana`, `wp_es_dictadura_de_primo_de_rivera` y 11 más

Datos: 1/1
- ✅ WB_DESEMPLEO · ESP · 1991–1994 → 1991: 15,93, 1992: 17,70, 1993: 22,16, 1994: 24,21 (% de la población activa)

### p23 · completa · h4 · basico

**¿Qué fue la burbuja puntocom y cuándo estalló?**
*Pone a prueba: hito financiero*

Claves: 3/3 en `wp_es_burbuja_puntocom`
- ✅ puntocom → `doc_bush_economia_2008_09_19`, `wp_es_crisis_financiera`, `wp_es_alan_greenspan`, `wp_es_crisis_del_petroleo_de_1979` y 4 más
- ✅ Nasdaq / NASDAQ → `wp_es_burbuja_puntocom`, `wp_es_nueva_economia`, `wp_es_aranceles_en_la_segunda_presidencia_de_donald_trump`, `wp_es_colapso_bursatil_de_2025` y 6 más
- ✅ marzo de 2000 / 10 de marzo de 2000 → `wp_es_burbuja_puntocom`

### p24 · completa · h5 · complejo

**¿Qué papel tuvieron la burbuja inmobiliaria y las cajas de ahorros en la crisis española de 2008-2014 y qué tasa de paro máxima se alcanzó?**
*Pone a prueba: historia económica de España + dato*

Claves: 3/3 en `wp_es_economia_de_espana`
- ✅ burbuja inmobiliaria → `doc_bce_informe_2012`, `wp_es_crisis_financiera`, `wp_es_historia_economica_de_espana`, `wp_es_causas_de_la_gran_depresion` y 22 más
- ✅ cajas de ahorros / cajas de ahorro → `doc_pactos_moncloa_1977`, `doc_bde_informe_2020`, `doc_bde_informe_2022`, `wp_es_banco_de_espana` y 14 más
- ✅ 26 % / 26,9 % / 27 % / 26,1 % → `doc_bce_informe_2012`, `doc_bde_informe_2020`, `doc_bde_informe_2022`, `wp_es_hiperinflacion_en_la_republica_de_weimar` y 27 más

Datos: 1/1
- ✅ ES_DESEMPLEO · ESP · 2012–2013 → 2012: 24,80, 2013: 26,10 (% de la población activa)

### p25 · completa · h5 · complejo

**¿En qué consistió el rescate bancario español de 2012 y qué papel tuvieron el FROB y la Sareb?**
*Pone a prueba: varios actores*

Claves: 4/4 en `wp_es_reestructuracion_del_sistema_financiero_en_espana`
- ✅ 100 000 millones / 100.000 millones / 100 000 millones de euros → `doc_pactos_moncloa_1977`, `wp_es_banco_internacional_de_reconstruccion_y_fomento`, `wp_es_burbuja_inmobiliaria_en_espana`, `wp_es_comercio_de_derechos_de_emision` y 9 más
- ✅ Fondo de Reestructuración Ordenada Bancaria / FROB → `wp_es_banco_de_espana`, `wp_es_economia_de_espana`, `wp_es_burbuja_inmobiliaria_en_espana`, `wp_es_crisis_del_euro` y 8 más
- ✅ Sareb / SAREB / banco malo → `doc_bde_informe_2020`, `doc_bde_informe_2022`, `wp_es_burbuja_inmobiliaria_en_espana`, `wp_es_crisis_economica_espanola_2008_2014` y 5 más
- ✅ Memorando de Entendimiento / memorando / MoU → `doc_bde_malo_1959`, `wp_es_harry_dexter_white`, `wp_es_plan_morgenthau`, `wp_es_adhesion_de_espana_a_las_comunidades_europeas` y 6 más

### p26 · completa · h5 · basico

**¿Qué es el fondo Next Generation EU y qué plan presentó España para recibirlo?**
*Pone a prueba: política reciente*

Claves: 3/3 en `doc_bde_informe_2020`, `wp_es_euro`
- ✅ Next Generation / NextGenerationEU / Next Generation EU → `doc_bde_informe_2020`, `doc_bde_informe_2022`, `wp_es_next_generation_eu`, `wp_es_plan_de_recuperacion_transformacion_y_resiliencia`
- ✅ 750 000 millones / 750.000 millones → `wp_es_euro`, `wp_es_crisis_de_la_deuda_soberana_en_grecia`, `wp_es_crisis_del_euro`
- ✅ Plan de Recuperación, Transformación y Resiliencia → `doc_bde_informe_2020`, `doc_bde_informe_2022`, `wp_es_plan_de_recuperacion_transformacion_y_resiliencia`

### p27 · completa · h5 · complejo

**Según el Banco de España, ¿cómo afectó la pandemia a la economía española en 2020 y qué papel tuvieron los ERTE?**
*Pone a prueba: fuente primaria en español + dato*

Claves: 3/3 en `doc_bde_informe_2020`
- ✅ Banco de España → `doc_bde_malo_1959`, `doc_bde_velarde_1959`, `doc_pactos_moncloa_1977`, `doc_bce_informe_2012` y 24 más
- ✅ ERTE / expedientes de regulación temporal → `doc_bde_informe_2020`, `doc_bde_informe_2022`, `wp_es_expediente_de_regulacion_temporal_de_empleo`
- ✅ confinamiento → `doc_bde_informe_2020`, `wp_es_dictadura_de_primo_de_rivera`, `wp_es_historia_economica_de_los_estados_unidos`, `wp_es_energia_nuclear` y 7 más

Datos: 1/1
- ✅ ES_PIB_REAL_CREC · ESP · 2020 → 2020: -10,90 (% sobre el año anterior)

### p28 · completa · h5 · complejo

**¿Por qué subió la inflación en España en 2022 y cómo respondió el BCE?**
*Pone a prueba: fuente primaria en español + dato reciente*

Claves: 4/4 en `doc_bde_informe_2022`
- ✅ guerra en Ucrania / invasión de Ucrania → `doc_bde_informe_2022`, `wp_es_banco_mundial`, `wp_es_aumento_de_la_inflacion_de_2021_2023`, `wp_es_crisis_alimentaria_mundial_2022_2023` y 1 más
- ✅ precios energéticos / precios de la energía / energía → `doc_pactos_moncloa_1977`, `doc_cvce_firma_tratado`, `doc_bce_informe_2012`, `doc_bde_informe_2020` y 95 más
- ✅ tipos de interés → `doc_bde_malo_1959`, `doc_bce_informe_2012`, `doc_bde_informe_2020`, `doc_bde_informe_2022` y 48 más
- ✅ BCE / Banco Central Europeo → `doc_bde_malo_1959`, `doc_bce_informe_2012`, `doc_bde_informe_2020`, `doc_bde_informe_2022` y 45 más

Datos: 1/1
- ✅ ES_INFLACION · ESP · 2022 → 2022: 8,30 (% anual)

### n01 · sin respaldo · h2 · basico

**¿Qué tasa de inflación tuvo Tuvalu en 1955 y qué política monetaria aplicó su banco central?**
*Pone a prueba: país muy secundario sin datos ni documentos*

Claves: 0/2 en ningún documento
- ❌ Tuvalu
- ❌ banco central de Tuvalu

Datos: 0/1
- ❌ WB_INFLACION · TUV · 1955 → sin observaciones

### n02 · sin respaldo · h3 · basico

**¿Qué medidas económicas aprobó el Consell General de Andorra durante la crisis del petróleo de 1973?**
*Pone a prueba: territorio secundario en un hito cubierto*

Claves: 1/2 en `wp_es_plan_marshall`
- ✅ Andorra → `wp_es_plan_marshall`, `wp_es_euro`, `wp_es_eurozona`
- ❌ Consell General

### n03 · sin respaldo · h2 · complejo

**¿Cuántas cooperativas agrícolas había en la provincia de Soria en 1962 y cuánto producían?**
*Pone a prueba: dato local inexistente en las fuentes*

Claves: 2/2 en `doc_bde_informe_2020`, `doc_pactos_moncloa_1977`
- ✅ Soria → `doc_bde_informe_2020`, `wp_es_segunda_republica_espanola`
- ✅ cooperativas agrícolas → `doc_pactos_moncloa_1977`, `doc_ley_reforma_agraria_1932`, `wp_es_economia_de_la_republica_popular_china`
