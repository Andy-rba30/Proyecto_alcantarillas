# Validación de la hidrología de la app con HEC-HMS 4.12 (iteración 16)

> **DOCUMENTO GENERADO — no se edita a mano.** Lo escribe `py -3.13 -m tests.apoyo.validacion_hms --escribir` y `tests/test_validacion_hms.py` lo regenera y lo compara. Las cifras de HMS son LECTURAS de la corrida de HEC-HMS 4.12 del 2026-12-05 (`tests/fixtures/corrida_hms.py`, escrito desde los XML de resultados de HMS por `tests/fixtures/hms/leer_resultados.py`); el proyecto de HMS está en `tests/fixtures/hms/validacion_hms/`. Las de la app las calcula este generador con el código del commit que lo regenera. Las entradas son las de la iteración 16 del proyecto (**DATOS DEL PROYECTO**): `tests/fixtures/hms/cuencas_iter16.csv` (copia sin editar de `CORRIDAS_CIERRE_FINAL/iter16/entradas/cuencas_unificado.csv`), la serie de Bernal (`tests/fixtures/hidrologia/`) y la geometría vigente de las obras (`tests/fixtures/hms/obras_iter16.csv`).

## 1. Qué se valida y qué no

Se valida el **caudal pico de diseño** de las 21 cuencas de la familia A contra un programa externo que calcula el hidrograma completo, y se mide cuánto baja ese pico si el agua se almacena aguas arriba del terraplén. La validación de las piezas (lluvia, K-S, Témez, Dick y Peschke) contra tesis publicadas, Hydrognomon y HidroEsta está en `docs/validacion_hidrologica.md`; la de la hidráulica contra HY-8, en `docs/validacion_hy8.md`.

No se valida aquí: la lluvia de diseño (la de la app entra igual en los dos lados), el Tc (también), las ocho obras de la familia C (su caudal es el del canal) ni la hidráulica de la alcantarilla, que en el embalse de HMS calculan las cartas del HDS-5 de HMS y no se compara con la app.

## 2. Cómo calcula la app y cómo se armó HMS

| Pieza | App (`MH_hidrologia`) | HMS, corrida CN | HMS, corrida C |
|---|---|---|---|
| Lluvia | P24 de TR 35 = Log Pearson III × 1.13 = 93.816 mm | la misma P24 | la misma |
| Reparto en el tiempo | intensidad media en la duración Tc (mínimo 5 min), de Dick y Peschke: Pd = P24 (d/1440)^0.25 (núm. 3.8.1, ec. 16) | la misma curva lluvia-duración, en bloques alternos de 1 min con el mayor a las 12:00 (posición 50 %), 24 h | la misma |
| Tc | por cuenca, `metodo_tc`: Témez, Kirpich o retardo SCS | el de la app: retardo = 0.6 Tc (NEH-630, cap. 15) | el mismo |
| Pérdida | C de la Tabla N.º 08 (cobertura, suelo, pendiente) | número de curva del SCS, CN del CSV (AMC III), Ia = 0.2 S | (1 − C) de cada bloque, con el C de la app |
| Transformación | racional, Q = 0.278 C I A, por K de Témez donde Tc es de Témez | hidrograma unitario del SCS (PRF 484), intervalo de 1 min, 48 h | la misma que la corrida CN |

La corrida C emula la pérdida del racional en HMS: la parte impermeable de la subcuenca es el C de la app y la permeable lo pierde todo (pérdida inicial de 1000 mm, más que toda la lluvia). Su exceso es exactamente C × P (§7). Con la misma pérdida y el mismo Tc, lo que separa a HMS de la app en esa corrida es **solo la transformación**; y lo que separa la corrida CN de la C es **solo la pérdida**. El cociente del caudal de HMS con CN al de la app es el producto de los dos factores, y así se explica cada discrepancia (§5).

## 3. Entradas por cuenca (las calcula la app)

| Cuenca | Área (km²) | CN (AMC III) | C | Método de Tc | Tc (min) | Duración de la lluvia (min) | I (mm/h) | K de Témez | Retardo en HMS (min) | Q de la app (m³/s) |
|---|---|---|---|---|---|---|---|---|---|---|
| 0+200 | 0.011156 | 82.4 | 0.30 | retardo_scs | 8.52 | 8.52 | 183.23 | — | 5.112 | 0.170 |
| 0+320 | 0.022031 | 82.4 | 0.25 | temez | 20.46 | 20.46 | 94.99 | 1.018 | 12.275 | 0.148 |
| E-03 | 0.020469 | 82.4 | 0.25 | temez | 17.25 | 17.25 | 107.96 | 1.015 | 10.350 | 0.156 |
| 0+776 | 0.019978 | 82.4 | 0.30 | temez | 18.93 | 18.93 | 100.68 | 1.017 | 11.359 | 0.171 |
| 1+100 | 0.322969 | 87.1 | 0.30 | temez | 51.20 | 51.20 | 47.74 | 1.055 | 30.720 | 1.357 |
| 1+490 | 0.047969 | 89.1 | 0.45 | temez | 15.24 | 15.24 | 118.45 | 1.013 | 9.146 | 0.720 |
| 1+552 | 0.023900 | 89.1 | 0.50 | temez | 17.35 | 17.35 | 107.47 | 1.015 | 10.413 | 0.362 |
| 1+680 | 0.031719 | 89.1 | 0.50 | kirpich | 5.40 | 5.40 | 257.78 | — | 3.243 | 1.137 |
| 1+822 | 0.014507 | 89.1 | 0.50 | temez | 16.92 | 16.92 | 109.52 | 1.014 | 10.153 | 0.224 |
| 1+979 | 0.028520 | 89.1 | 0.50 | temez | 40.03 | 40.03 | 57.42 | 1.041 | 24.017 | 0.237 |
| 2+055 | 0.032279 | 94.9 | 0.60 | temez | 39.99 | 39.99 | 57.46 | 1.041 | 23.995 | 0.322 |
| E-10 | 0.372656 | 94.2 | 0.55 | temez | 88.34 | 88.34 | 31.71 | 1.104 | 53.005 | 1.994 |
| 2+576 | 0.024139 | 94.9 | 0.60 | temez | 37.07 | 37.07 | 60.82 | 1.038 | 22.242 | 0.254 |
| 2+820 | 0.041228 | 89.1 | 0.50 | temez | 58.01 | 58.01 | 43.47 | 1.064 | 34.806 | 0.265 |
| E-15 | 0.120000 | 92.9 | 0.45 | temez | 38.04 | 38.04 | 59.66 | 1.039 | 22.824 | 0.930 |
| 3+480 | 0.063336 | 89.1 | 0.50 | temez | 40.10 | 40.10 | 57.35 | 1.041 | 24.058 | 0.526 |
| 3+660 | 0.199375 | 83.2 | 0.50 | temez | 61.59 | 61.59 | 41.56 | 1.069 | 36.956 | 1.231 |
| 3+920 | 0.096875 | 82.4 | 0.25 | temez | 31.84 | 31.84 | 68.18 | 1.031 | 19.102 | 0.473 |
| 4+080 | 0.021562 | 82.4 | 0.30 | kirpich | 3.52 | 5.00 | 273.28 | — | 2.112 | 0.491 |
| 4+205 | 0.005572 | 94.9 | 0.75 | kirpich | 2.40 | 5.00 | 273.28 | — | 1.442 | 0.317 |
| 4+396 | 0.013993 | 94.9 | 0.75 | kirpich | 4.55 | 5.00 | 273.28 | — | 2.729 | 0.797 |

## 4. Tolerancia: criterio de esta validación, NO normativo (aceptado por el autor el 2026-12-06)

Ninguna norma fija cuánto puede diferir un caudal de diseño entre dos métodos. La diferencia se mide contra la app (HMS / app − 1).

1. **Hasta 10 %: coincide.** Es el tamaño del coeficiente de uniformidad K de Témez que la propia app pone sobre el racional en estas cuencas (hasta 1.104): la app ya admite que el pico del racional se mueva ese orden según cómo se reparte la lluvia dentro de Tc.
2. **De 10 % a 25 %: explicar** con su causa antes de darla por buena.
3. **Más de 25 %: discrepancia**, que se investiga y se reporta con su causa.
4. La regla se aplica al **caudal pico**. El tiempo al pico va sin veredicto: el racional no tiene hidrograma (su pico «llega» a Tc) y HMS lo da al minuto.
5. Una fila que no coincide sin su causa escrita deja la suite en rojo.

## 5. El cuadro de las 21 cuencas

HEC-HMS 4.12, corrida del 2026-12-05 (obligatorios). Tiempo al pico: minutos desde el inicio del bloque mayor de lluvia (12:00); el del hidrograma unitario del SCS es tp = Δt/2 + 0.6 Tc.

### 5.1 Corrida CN (pérdida del SCS e hidrograma unitario del SCS)

| Cuenca | Q app (m³/s) | Q HMS (m³/s) | Diferencia (%) | Tiempo al pico HMS (min) | Tc app (min) | tp SCS (min) | Juicio (§4) |
|---|---|---|---|---|---|---|---|
| 0+200 | 0.170 | 0.377 | +121.3 | 6 | 8.5 | 5.6 | discrepancia |
| 0+320 | 0.148 | 0.400 | +169.8 | 14 | 20.5 | 12.8 | discrepancia |
| E-03 | 0.156 | 0.420 | +169.3 | 12 | 17.2 | 10.8 | discrepancia |
| 0+776 | 0.171 | 0.383 | +124.8 | 13 | 18.9 | 11.9 | discrepancia |
| 1+100 | 1.357 | 3.561 | +162.4 | 33 | 51.2 | 31.2 | discrepancia |
| 1+490 | 0.720 | 1.380 | +91.7 | 10 | 15.2 | 9.6 | discrepancia |
| 1+552 | 0.362 | 0.625 | +72.6 | 12 | 17.4 | 10.9 | discrepancia |
| 1+680 | 1.137 | 1.861 | +63.8 | 4 | 5.4 | 3.7 | discrepancia |
| 1+822 | 0.224 | 0.387 | +72.7 | 11 | 16.9 | 10.7 | discrepancia |
| 1+979 | 0.237 | 0.405 | +70.9 | 26 | 40.0 | 24.5 | discrepancia |
| 2+055 | 0.322 | 0.540 | +67.6 | 26 | 40.0 | 24.5 | discrepancia |
| E-10 | 1.994 | 3.396 | +70.3 | 56 | 88.3 | 53.5 | discrepancia |
| 2+576 | 0.254 | 0.427 | +68.1 | 24 | 37.1 | 22.7 | discrepancia |
| 2+820 | 0.265 | 0.444 | +67.3 | 38 | 58.0 | 35.3 | discrepancia |
| E-15 | 0.930 | 1.983 | +113.1 | 25 | 38.0 | 23.3 | discrepancia |
| 3+480 | 0.526 | 0.899 | +70.9 | 26 | 40.1 | 24.6 | discrepancia |
| 3+660 | 1.231 | 1.645 | +33.7 | 40 | 61.6 | 37.5 | discrepancia |
| 3+920 | 0.473 | 1.269 | +168.1 | 21 | 31.8 | 19.6 | discrepancia |
| 4+080 | 0.491 | 1.278 | +160.0 | 3 | 3.5 | 2.6 | discrepancia |
| 4+205 | 0.317 | 0.623 | +96.3 | 2 | 2.4 | 1.9 | discrepancia |
| 4+396 | 0.797 | 1.050 | +31.7 | 3 | 4.5 | 3.2 | discrepancia |

### 5.2 Corrida C (la pérdida de la app; aísla la transformación)

| Cuenca | Q app (m³/s) | Q app sin K (m³/s) | Q HMS (m³/s) | Diferencia (%) | Tiempo al pico HMS (min) | Juicio (§4) |
|---|---|---|---|---|---|---|
| 0+200 | 0.170 | 0.170 | 0.180 | +5.8 | 6 | coincide |
| 0+320 | 0.148 | 0.145 | 0.160 | +8.2 | 13 | coincide |
| E-03 | 0.156 | 0.154 | 0.168 | +7.9 | 11 | coincide |
| 0+776 | 0.171 | 0.168 | 0.184 | +8.0 | 12 | coincide |
| 1+100 | 1.357 | 1.286 | 1.443 | +6.3 | 32 | coincide |
| 1+490 | 0.720 | 0.711 | 0.776 | +7.7 | 10 | coincide |
| 1+552 | 0.362 | 0.357 | 0.391 | +7.9 | 11 | coincide |
| 1+680 | 1.137 | 1.137 | 1.157 | +1.8 | 4 | coincide |
| 1+822 | 0.224 | 0.221 | 0.242 | +8.0 | 11 | coincide |
| 1+979 | 0.237 | 0.228 | 0.255 | +7.4 | 25 | coincide |
| 2+055 | 0.322 | 0.309 | 0.346 | +7.4 | 25 | coincide |
| E-10 | 1.994 | 1.807 | 2.038 | +2.2 | 55 | coincide |
| 2+576 | 0.254 | 0.245 | 0.274 | +7.6 | 24 | coincide |
| 2+820 | 0.265 | 0.249 | 0.280 | +5.6 | 37 | coincide |
| E-15 | 0.930 | 0.896 | 1.001 | +7.6 | 24 | coincide |
| 3+480 | 0.526 | 0.505 | 0.564 | +7.4 | 26 | coincide |
| 3+660 | 1.231 | 1.152 | 1.295 | +5.2 | 39 | coincide |
| 3+920 | 0.473 | 0.459 | 0.511 | +8.0 | 20 | coincide |
| 4+080 | 0.491 | 0.491 | 0.607 | +23.6 | 3 | explicar |
| 4+205 | 0.317 | 0.317 | 0.497 | +56.5 | 2 | discrepancia |
| 4+396 | 0.797 | 0.797 | 0.839 | +5.2 | 3 | coincide |

### 5.3 Las dos causas, cuenca por cuenca

| Cuenca | Factor pérdida (CN / C, en HMS) | Factor transformación (HMS C / app) | Producto = HMS CN / app | C que el racional necesitaría |
|---|---|---|---|---|
| 0+200 | ×2.09 | ×1.06 | ×2.21 | 0.63 |
| 0+320 | ×2.49 | ×1.08 | ×2.70 | 0.62 |
| E-03 | ×2.50 | ×1.08 | ×2.69 | 0.62 |
| 0+776 | ×2.08 | ×1.08 | ×2.25 | 0.62 |
| 1+100 | ×2.47 | ×1.06 | ×2.62 | 0.74 |
| 1+490 | ×1.78 | ×1.08 | ×1.92 | 0.80 |
| 1+552 | ×1.60 | ×1.08 | ×1.73 | 0.80 |
| 1+680 | ×1.61 | ×1.02 | ×1.64 | 0.80 |
| 1+822 | ×1.60 | ×1.08 | ×1.73 | 0.80 |
| 1+979 | ×1.59 | ×1.07 | ×1.71 | 0.80 |
| 2+055 | ×1.56 | ×1.07 | ×1.68 | 0.94 |
| E-10 | ×1.67 | ×1.02 | ×1.70 | 0.92 |
| 2+576 | ×1.56 | ×1.08 | ×1.68 | 0.94 |
| 2+820 | ×1.58 | ×1.06 | ×1.67 | 0.79 |
| E-15 | ×1.98 | ×1.08 | ×2.13 | 0.89 |
| 3+480 | ×1.59 | ×1.07 | ×1.71 | 0.80 |
| 3+660 | ×1.27 | ×1.05 | ×1.34 | 0.64 |
| 3+920 | ×2.48 | ×1.08 | ×2.68 | 0.62 |
| 4+080 | ×2.10 | ×1.24 | ×2.60 | 0.63 |
| 4+205 | ×1.25 | ×1.57 | ×1.96 | 0.94 |
| 4+396 | ×1.25 | ×1.05 | ×1.32 | 0.94 |

**Causa de cada fila que no coincide.**

- **0+200, corrida CN (discrepancia).** Pérdida (×2.09 entre las dos corridas de HMS). El CN 82.4 (AMC III) deja escurrir 50.2 de 93.8 mm en la tormenta (0.53) y, en el bloque mayor, con 53.6 mm ya caídos, el 69 % de lo que llueve; el C 0.30 de la Tabla N.º 08 deja escurrir siempre el 30 %. Para dar el pico de HMS el racional necesitaría C = 0.63. La transformación coincide (×1.06, dentro del 10 %).
- **0+320, corrida CN (discrepancia).** Pérdida (×2.49 entre las dos corridas de HMS). El CN 82.4 (AMC III) deja escurrir 50.2 de 93.8 mm en la tormenta (0.53) y, en el bloque mayor, con 53.6 mm ya caídos, el 69 % de lo que llueve; el C 0.25 de la Tabla N.º 08 deja escurrir siempre el 25 %. Para dar el pico de HMS el racional necesitaría C = 0.62. La transformación coincide (×1.08, dentro del 10 %).
- **E-03, corrida CN (discrepancia).** Pérdida (×2.50 entre las dos corridas de HMS). El CN 82.4 (AMC III) deja escurrir 50.2 de 93.8 mm en la tormenta (0.53) y, en el bloque mayor, con 53.6 mm ya caídos, el 69 % de lo que llueve; el C 0.25 de la Tabla N.º 08 deja escurrir siempre el 25 %. Para dar el pico de HMS el racional necesitaría C = 0.62. La transformación coincide (×1.08, dentro del 10 %).
- **0+776, corrida CN (discrepancia).** Pérdida (×2.08 entre las dos corridas de HMS). El CN 82.4 (AMC III) deja escurrir 50.2 de 93.8 mm en la tormenta (0.53) y, en el bloque mayor, con 53.6 mm ya caídos, el 69 % de lo que llueve; el C 0.30 de la Tabla N.º 08 deja escurrir siempre el 30 %. Para dar el pico de HMS el racional necesitaría C = 0.62. La transformación coincide (×1.08, dentro del 10 %).
- **1+100, corrida CN (discrepancia).** Pérdida (×2.47 entre las dos corridas de HMS). El CN 87.1 (AMC III) deja escurrir 60.1 de 93.8 mm en la tormenta (0.64) y, en el bloque mayor, con 53.6 mm ya caídos, el 80 % de lo que llueve; el C 0.30 de la Tabla N.º 08 deja escurrir siempre el 30 %. Para dar el pico de HMS el racional necesitaría C = 0.74. La transformación coincide (×1.06, dentro del 10 %).
- **1+490, corrida CN (discrepancia).** Pérdida (×1.78 entre las dos corridas de HMS). El CN 89.1 (AMC III) deja escurrir 64.7 de 93.8 mm en la tormenta (0.69) y, en el bloque mayor, con 53.6 mm ya caídos, el 84 % de lo que llueve; el C 0.45 de la Tabla N.º 08 deja escurrir siempre el 45 %. Para dar el pico de HMS el racional necesitaría C = 0.80. La transformación coincide (×1.08, dentro del 10 %).
- **1+552, corrida CN (discrepancia).** Pérdida (×1.60 entre las dos corridas de HMS). El CN 89.1 (AMC III) deja escurrir 64.7 de 93.8 mm en la tormenta (0.69) y, en el bloque mayor, con 53.6 mm ya caídos, el 84 % de lo que llueve; el C 0.50 de la Tabla N.º 08 deja escurrir siempre el 50 %. Para dar el pico de HMS el racional necesitaría C = 0.80. La transformación coincide (×1.08, dentro del 10 %).
- **1+680, corrida CN (discrepancia).** Pérdida (×1.61 entre las dos corridas de HMS). El CN 89.1 (AMC III) deja escurrir 64.7 de 93.8 mm en la tormenta (0.69) y, en el bloque mayor, con 53.6 mm ya caídos, el 84 % de lo que llueve; el C 0.50 de la Tabla N.º 08 deja escurrir siempre el 50 %. Para dar el pico de HMS el racional necesitaría C = 0.80. La transformación coincide (×1.02, dentro del 10 %).
- **1+822, corrida CN (discrepancia).** Pérdida (×1.60 entre las dos corridas de HMS). El CN 89.1 (AMC III) deja escurrir 64.7 de 93.8 mm en la tormenta (0.69) y, en el bloque mayor, con 53.6 mm ya caídos, el 84 % de lo que llueve; el C 0.50 de la Tabla N.º 08 deja escurrir siempre el 50 %. Para dar el pico de HMS el racional necesitaría C = 0.80. La transformación coincide (×1.08, dentro del 10 %).
- **1+979, corrida CN (discrepancia).** Pérdida (×1.59 entre las dos corridas de HMS). El CN 89.1 (AMC III) deja escurrir 64.7 de 93.8 mm en la tormenta (0.69) y, en el bloque mayor, con 53.6 mm ya caídos, el 84 % de lo que llueve; el C 0.50 de la Tabla N.º 08 deja escurrir siempre el 50 %. Para dar el pico de HMS el racional necesitaría C = 0.80. La transformación coincide (×1.07, dentro del 10 %).
- **2+055, corrida CN (discrepancia).** Pérdida (×1.56 entre las dos corridas de HMS). El CN 94.9 (AMC III) deja escurrir 79.2 de 93.8 mm en la tormenta (0.84) y, en el bloque mayor, con 53.6 mm ya caídos, el 96 % de lo que llueve; el C 0.60 de la Tabla N.º 08 deja escurrir siempre el 60 %. Para dar el pico de HMS el racional necesitaría C = 0.94. La transformación coincide (×1.07, dentro del 10 %).
- **E-10, corrida CN (discrepancia).** Pérdida (×1.67 entre las dos corridas de HMS). El CN 94.2 (AMC III) deja escurrir 77.3 de 93.8 mm en la tormenta (0.82) y, en el bloque mayor, con 53.6 mm ya caídos, el 94 % de lo que llueve; el C 0.55 de la Tabla N.º 08 deja escurrir siempre el 55 %. Para dar el pico de HMS el racional necesitaría C = 0.92. La transformación coincide (×1.02, dentro del 10 %).
- **2+576, corrida CN (discrepancia).** Pérdida (×1.56 entre las dos corridas de HMS). El CN 94.9 (AMC III) deja escurrir 79.2 de 93.8 mm en la tormenta (0.84) y, en el bloque mayor, con 53.6 mm ya caídos, el 96 % de lo que llueve; el C 0.60 de la Tabla N.º 08 deja escurrir siempre el 60 %. Para dar el pico de HMS el racional necesitaría C = 0.94. La transformación coincide (×1.08, dentro del 10 %).
- **2+820, corrida CN (discrepancia).** Pérdida (×1.58 entre las dos corridas de HMS). El CN 89.1 (AMC III) deja escurrir 64.7 de 93.8 mm en la tormenta (0.69) y, en el bloque mayor, con 53.6 mm ya caídos, el 84 % de lo que llueve; el C 0.50 de la Tabla N.º 08 deja escurrir siempre el 50 %. Para dar el pico de HMS el racional necesitaría C = 0.79. La transformación coincide (×1.06, dentro del 10 %).
- **E-15, corrida CN (discrepancia).** Pérdida (×1.98 entre las dos corridas de HMS). El CN 92.9 (AMC III) deja escurrir 74.0 de 93.8 mm en la tormenta (0.79) y, en el bloque mayor, con 53.6 mm ya caídos, el 92 % de lo que llueve; el C 0.45 de la Tabla N.º 08 deja escurrir siempre el 45 %. Para dar el pico de HMS el racional necesitaría C = 0.89. La transformación coincide (×1.08, dentro del 10 %).
- **3+480, corrida CN (discrepancia).** Pérdida (×1.59 entre las dos corridas de HMS). El CN 89.1 (AMC III) deja escurrir 64.7 de 93.8 mm en la tormenta (0.69) y, en el bloque mayor, con 53.6 mm ya caídos, el 84 % de lo que llueve; el C 0.50 de la Tabla N.º 08 deja escurrir siempre el 50 %. Para dar el pico de HMS el racional necesitaría C = 0.80. La transformación coincide (×1.07, dentro del 10 %).
- **3+660, corrida CN (discrepancia).** Pérdida (×1.27 entre las dos corridas de HMS). El CN 83.2 (AMC III) deja escurrir 51.8 de 93.8 mm en la tormenta (0.55) y, en el bloque mayor, con 53.6 mm ya caídos, el 71 % de lo que llueve; el C 0.50 de la Tabla N.º 08 deja escurrir siempre el 50 %. Para dar el pico de HMS el racional necesitaría C = 0.64. La transformación coincide (×1.05, dentro del 10 %).
- **3+920, corrida CN (discrepancia).** Pérdida (×2.48 entre las dos corridas de HMS). El CN 82.4 (AMC III) deja escurrir 50.2 de 93.8 mm en la tormenta (0.53) y, en el bloque mayor, con 53.6 mm ya caídos, el 69 % de lo que llueve; el C 0.25 de la Tabla N.º 08 deja escurrir siempre el 25 %. Para dar el pico de HMS el racional necesitaría C = 0.62. La transformación coincide (×1.08, dentro del 10 %).
- **4+080, corrida CN (discrepancia).** Pérdida (×2.10 entre las dos corridas de HMS). El CN 82.4 (AMC III) deja escurrir 50.2 de 93.8 mm en la tormenta (0.53) y, en el bloque mayor, con 53.6 mm ya caídos, el 69 % de lo que llueve; el C 0.30 de la Tabla N.º 08 deja escurrir siempre el 30 %. Para dar el pico de HMS el racional necesitaría C = 0.63. Transformación (×1.24): Tc corto. La app evalúa la intensidad a la duración mínima de 5 min (criterio `duracion_minima_lluvia_min`), no a su Tc de 3.52 min: el racional toma una intensidad menor que la que el Tc pediría. HMS transita con el retardo 0.6 Tc = 2.11 min, y el intervalo de 1 min (el mínimo de HMS) pasa de 0.29 veces ese retardo (aviso 41784 del registro de la corrida): el hidrograma unitario queda mal resuelto con ese intervalo y su pico es poco fiable. Diferencia: +23.6 %.
- **4+205, corrida CN (discrepancia).** Pérdida (×1.25 entre las dos corridas de HMS). El CN 94.9 (AMC III) deja escurrir 79.2 de 93.8 mm en la tormenta (0.84) y, en el bloque mayor, con 53.6 mm ya caídos, el 96 % de lo que llueve; el C 0.75 de la Tabla N.º 08 deja escurrir siempre el 75 %. Para dar el pico de HMS el racional necesitaría C = 0.94. Transformación (×1.57): Tc corto. La app evalúa la intensidad a la duración mínima de 5 min (criterio `duracion_minima_lluvia_min`), no a su Tc de 2.40 min: el racional toma una intensidad menor que la que el Tc pediría. HMS transita con el retardo 0.6 Tc = 1.44 min, y el intervalo de 1 min (el mínimo de HMS) pasa de 0.29 veces ese retardo (aviso 41784 del registro de la corrida): el hidrograma unitario queda mal resuelto con ese intervalo y su pico es poco fiable. Diferencia: +56.5 %.
- **4+396, corrida CN (discrepancia).** Pérdida (×1.25 entre las dos corridas de HMS). El CN 94.9 (AMC III) deja escurrir 79.2 de 93.8 mm en la tormenta (0.84) y, en el bloque mayor, con 53.6 mm ya caídos, el 96 % de lo que llueve; el C 0.75 de la Tabla N.º 08 deja escurrir siempre el 75 %. Para dar el pico de HMS el racional necesitaría C = 0.94. La transformación coincide (×1.05, dentro del 10 %).
- **4+080, corrida C (explicar).** Tc corto. La app evalúa la intensidad a la duración mínima de 5 min (criterio `duracion_minima_lluvia_min`), no a su Tc de 3.52 min: el racional toma una intensidad menor que la que el Tc pediría. HMS transita con el retardo 0.6 Tc = 2.11 min, y el intervalo de 1 min (el mínimo de HMS) pasa de 0.29 veces ese retardo (aviso 41784 del registro de la corrida): el hidrograma unitario queda mal resuelto con ese intervalo y su pico es poco fiable. Diferencia: +23.6 %.
- **4+205, corrida C (discrepancia).** Tc corto. La app evalúa la intensidad a la duración mínima de 5 min (criterio `duracion_minima_lluvia_min`), no a su Tc de 2.40 min: el racional toma una intensidad menor que la que el Tc pediría. HMS transita con el retardo 0.6 Tc = 1.44 min, y el intervalo de 1 min (el mínimo de HMS) pasa de 0.29 veces ese retardo (aviso 41784 del registro de la corrida): el hidrograma unitario queda mal resuelto con ese intervalo y su pico es poco fiable. Diferencia: +56.5 %.

**Lectura.** Con la misma pérdida (corrida C), el hidrograma unitario del SCS da el pico del racional en 19 de 21 cuencas dentro del 10 %: con el Tc de la app, la transformación de la app y la de HMS dicen lo mismo, y HMS queda unos puntos por encima porque la tormenta de bloques alternos sigue lloviendo antes y después de la ventana de Tc que el racional mira (el K de Témez recupera parte de esa diferencia). Las que no coinciden (4+080, 4+205) tienen Tc menor que la duración mínima de 5 min; de las otras cuencas con Tc corto (4+396) HMS da el mismo pico. La diferencia grande de la corrida CN es **la pérdida**: el CN del CSV es de condición de humedad III (suelo húmedo), y en el bloque mayor, con la mitad de la tormenta ya caída, deja escurrir entre el 69 % y el 96 % de lo que llueve, mientras el C de la Tabla N.º 08 es una fracción fija de 0.25 a 0.75. No es un defecto de la app: es la diferencia entre dos pérdidas declaradas. Qué hace el proyecto con ella es una decisión del dueño (§8).

## 6. Almacenamiento aguas arriba del terraplén

**Qué se modeló.** Cada subcuenca entra a un embalse de HMS («Controlled Outflow») cuyo conducto es la alcantarilla vigente de la iteración 16 (sección, largo, fondos y n máximo de `obras_iter16.csv`; cartas del HDS-5: tubo con anillo biselado a 45°, carta 3, ke 0.2; marco con aleros, carta 8, ke 0.4) y descarga libre aguas abajo (sin TW: la obra desagua más y el embalse atenúa menos, lado seguro). El embalse arranca lleno hasta el fondo de entrada.

**La curva cota-volumen** (`tests/fixtures/hms/curvas_cota_volumen.py`, sobre el MDT del dron `SUPERFICIE_FINAL.tif` y la huella del terraplén de `04 DRENAJE INTEGRAL/embalse_al_pie.py`, leídos sin escribir nada): volumen sobre la superficie natural RELLENADA SIN VÍA (lo que el terreno ya embalsa no cuenta: solo el que crea el terraplén), del lado de entrada, en el tramo de la obra (de la mitad a la obra anterior a la mitad a la siguiente, con las 29), unido al pie del terraplén en la obra; cotas cada 0.05 m del fondo de entrada a la rasante. Para HMS la curva lleva una fila 0.05 m bajo el fondo con volumen cero y sube al menos 0.1 m³ por fila (HMS exige volumen estrictamente creciente).

**Obras sin embalse (3):** 1+680 (el terraplén no le crea volumen: 2.5 m³ hasta la rasante, menos de 10); 4+205 (su conducto, «TMC Ø 0,90 con caja de entrada de 1,3 m», no es un tubo ni un marco que HMS represente); 4+396 (el terraplén no le crea volumen: 0.0 m³ hasta la rasante, menos de 10).

### 6.1 Con la pérdida del SCS (corrida CN)

| Obra | Sección | V a la cota de diseño de la app (m³) | Q entrada (m³/s) | Q salida (m³/s) | Reducción (%) | Retraso del pico (min) | V máx. (m³) | HW máx. HMS (m) | HW app (m) | Margen a la cota de afectación (m) | Margen a la rasante (m) | Q salida / Q app |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0+200 | Ø 0,90 | 2181 | 0.377 | 0.011 | 97.2 | 101 | 806 | 0.08 | 0.34 | +0.26 | +1.93 | 0.06 |
| 0+320 | Ø 0,90 | 3432 | 0.400 | 0.028 | 93.1 | 80 | 526 | 0.14 | 0.32 | +0.26 | +3.52 | 0.19 |
| E-03 | Ø 0,90 | 0 | 0.420 | 0.316 | 24.7 | 5 | 47 | 0.47 | 0.30 | +0.43 | +2.07 | 2.03 |
| 0+776 | Ø 0,90 | 647 | 0.383 | 0.113 | 70.6 | 17 | 364 | 0.29 | 0.35 | +0.19 | +1.67 | 0.66 |
| 1+100 | marco 2,00 × 0,90 | 1290 | 3.561 | 1.882 | 47.1 | 25 | 3575 | 0.75 | 0.61 | +0.05 | +1.65 | 1.39 |
| 1+490 | marco 1,50 × 0,90 | 1069 | 1.380 | 0.551 | 60.0 | 11 | 599 | 0.41 | 0.45 | +0.10 | +2.09 | 0.77 |
| 1+552 | marco 1,20 × 0,60 | 1466 | 0.625 | 0.186 | 70.2 | 15 | 417 | 0.23 | 0.38 | +0.16 | +1.71 | 0.51 |
| 1+822 | Ø 0,90 | 56 | 0.387 | 0.250 | 35.5 | 7 | 93 | 0.41 | 0.39 | +0.30 | +2.26 | 1.11 |
| 1+979 | Ø 0,90 | 248 | 0.405 | 0.234 | 42.3 | 17 | 311 | 0.40 | 0.38 | +0.15 | +1.71 | 0.99 |
| 2+055 | Ø 0,90 | 704 | 0.540 | 0.280 | 48.1 | 19 | 542 | 0.44 | 0.48 | +0.92 | +1.59 | 0.87 |
| E-10 | marco 5,50 × 0,80 | 1992 | 3.396 | 2.806 | 17.4 | 21 | 3698 | 0.51 | 0.37 | -0.12 | +1.69 | 1.41 |
| 2+576 | Ø 0,90 | 2558 | 0.427 | 0.167 | 60.9 | 24 | 486 | 0.36 | 0.47 | +0.30 | +2.78 | 0.66 |
| 2+820 | marco 1,20 × 0,60 | 787 | 0.444 | 0.232 | 47.7 | 28 | 664 | 0.28 | 0.31 | +0.15 | +1.68 | 0.87 |
| E-15 | marco 4,00 × 0,90 | 4198 | 1.983 | 1.057 | 46.7 | 18 | 1485 | 0.32 | 0.43 | +0.12 | +1.99 | 1.14 |
| 3+480 | marco 1,50 × 0,80 | 1993 | 0.899 | 0.446 | 50.3 | 21 | 776 | 0.36 | 0.45 | +0.19 | +1.59 | 0.85 |
| 3+660 | marco 4,00 × 0,80 | 5765 | 1.645 | 0.580 | 64.8 | 48 | 4005 | 0.22 | 0.33 | +0.13 | +1.93 | 0.47 |
| 3+920 | marco 1,50 × 0,90 | 6002 | 1.269 | 0.209 | 83.5 | 46 | 1800 | 0.23 | 0.38 | +0.22 | +2.50 | 0.44 |
| 4+080 | Ø 0,90 | 697 | 1.278 | 0.207 | 83.8 | 6 | 259 | 0.37 | 0.57 | +0.63 | +1.93 | 0.42 |

### 6.2 Con la pérdida de la app (corrida C: el hidrograma equivalente al racional)

| Obra | Sección | V a la cota de diseño de la app (m³) | Q entrada (m³/s) | Q salida (m³/s) | Reducción (%) | Retraso del pico (min) | V máx. (m³) | HW máx. HMS (m) | HW app (m) | Margen a la cota de afectación (m) | Margen a la rasante (m) | Q salida / Q app |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0+200 | Ø 0,90 | 2181 | 0.180 | 0.005 | 97.3 | 69 | 690 | 0.06 | 0.34 | +0.29 | +1.95 | 0.03 |
| 0+320 | Ø 0,90 | 3432 | 0.160 | 0.019 | 88.5 | 39 | 171 | 0.11 | 0.32 | +0.29 | +3.54 | 0.12 |
| E-03 | Ø 0,90 | 0 | 0.168 | 0.168 | 0.0 | 0 | 1 | 0.33 | 0.30 | +0.57 | +2.20 | 1.08 |
| 0+776 | Ø 0,90 | 647 | 0.184 | 0.058 | 68.3 | 16 | 206 | 0.21 | 0.35 | +0.27 | +1.75 | 0.34 |
| 1+100 | marco 2,00 × 0,90 | 1290 | 1.443 | 1.126 | 22.0 | 14 | 407 | 0.53 | 0.61 | +0.27 | +1.87 | 0.83 |
| 1+490 | marco 1,50 × 0,90 | 1069 | 0.776 | 0.431 | 44.4 | 7 | 234 | 0.35 | 0.45 | +0.16 | +2.15 | 0.60 |
| 1+552 | marco 1,20 × 0,60 | 1466 | 0.391 | 0.137 | 64.9 | 13 | 228 | 0.19 | 0.38 | +0.21 | +1.75 | 0.38 |
| 1+822 | Ø 0,90 | 56 | 0.242 | 0.195 | 19.4 | 5 | 30 | 0.36 | 0.39 | +0.35 | +2.31 | 0.87 |
| 1+979 | Ø 0,90 | 248 | 0.255 | 0.182 | 28.4 | 13 | 141 | 0.35 | 0.38 | +0.20 | +1.76 | 0.77 |
| 2+055 | Ø 0,90 | 704 | 0.346 | 0.195 | 43.5 | 18 | 300 | 0.36 | 0.48 | +1.00 | +1.67 | 0.61 |
| E-10 | marco 5,50 × 0,80 | 1992 | 2.038 | 1.765 | 13.4 | 18 | 2015 | 0.37 | 0.37 | +0.02 | +1.83 | 0.88 |
| 2+576 | Ø 0,90 | 2558 | 0.274 | 0.136 | 50.2 | 19 | 262 | 0.33 | 0.47 | +0.33 | +2.81 | 0.54 |
| 2+820 | marco 1,20 × 0,60 | 787 | 0.280 | 0.148 | 47.0 | 27 | 390 | 0.21 | 0.31 | +0.22 | +1.74 | 0.56 |
| E-15 | marco 4,00 × 0,90 | 4198 | 1.001 | 0.759 | 24.2 | 11 | 416 | 0.26 | 0.43 | +0.19 | +2.05 | 0.82 |
| 3+480 | marco 1,50 × 0,80 | 1993 | 0.564 | 0.343 | 39.2 | 16 | 336 | 0.30 | 0.45 | +0.24 | +1.65 | 0.65 |
| 3+660 | marco 4,00 × 0,80 | 5765 | 1.295 | 0.439 | 66.1 | 46 | 3443 | 0.18 | 0.33 | +0.17 | +1.97 | 0.36 |
| 3+920 | marco 1,50 × 0,90 | 6002 | 0.511 | 0.180 | 64.8 | 24 | 425 | 0.21 | 0.38 | +0.24 | +2.52 | 0.38 |
| 4+080 | Ø 0,90 | 697 | 0.607 | 0.156 | 74.3 | 4 | 91 | 0.32 | 0.57 | +0.68 | +1.98 | 0.32 |

**Lectura.** Una reducción cuenta como real si pasa el 10 % (la banda de «coincide»: lo que cabe en ella no se distingue de la diferencia entre métodos). Con el hidrograma equivalente al de la app (corrida C) la pasan 17 de 18 obras: 0+200, 0+320, 0+776, 1+100, 1+490, 1+552, 1+822, 1+979, 2+055, 2+576, 2+820, 3+480, 3+660, 3+920, 4+080, E-10, E-15; con el del CN, 18: 0+200, 0+320, 0+776, 1+100, 1+490, 1+552, 1+822, 1+979, 2+055, 2+576, 2+820, 3+480, 3+660, 3+920, 4+080, E-03, E-10, E-15. Con el hidrograma de la app el agua sube sobre el fondo de entrada entre 0.06 y 0.53 m (la app diseña con 0.30 a 0.61 m) y almacena de 1 a 3443 m³: la reducción sale de una lámina baja sobre el terreno casi plano del pie del terraplén, no de un embalse profundo. Las columnas de margen dicen si, al almacenar, el agua sube por encima de la cota de afectación declarada aguas arriba (`cota_afectacion_aguas_arriba_msnm`): un margen negativo es almacenamiento que el diseño vigente no admite, y una reducción conseguida así no se puede aprovechar. El criterio que proponía la ficha HMS-01 lo implementó el #54: `almacenamiento_aguas_arriba` [A], con valor de archivo «sin_almacenamiento» (el diseño vigente no cambia) y, declarado «transito_por_embalse», el tránsito de la app con la cota de afectación como límite (ficha TPE-01 de `docs/decisiones_diferidas.md`).

**Límites de la medición** (los que tienen sentido conocido apuntan a una reducción menor que la medida):

- La curva da por disponible toda la zona baja del tramo de la obra (parcelas, bordos y acequias, tal como los trae el MDT). Si una parte se rellena, se cerca o se cultiva con bordo alto, el volumen baja.
- En terreno casi plano el volumen depende de centímetros del MDT: un error vertical de 5 cm sobre una lámina de 1 ha son 500 m³.
- Cada obra recibe solo su cuenca. Si el embalse del tramo recibe además agua de la plataforma o de la cuenca vecina por encima del reparto a mitad de distancia, se llena antes.
- El embalse arranca lleno solo hasta el fondo de entrada: una lluvia previa que lo deje con agua le quita capacidad. La tormenta es una sola, de 24 h; no se modeló el evento de 5 días (TR 71, CN 92) del estudio de anegamiento (`anegamiento_por_obra.csv`), con el que el embalse llegaría al pico con parte de su volumen ocupado.
- La salida es la alcantarilla que la app dimensionó para el pico sin almacenamiento. Con la sección más chica que la reducción permitiría, el embalse sube más y la reducción cambia: el cálculo es iterativo (la app, desde el #54, transita con cada sección que prueba; ficha TPE-01).

## 7. Comprobaciones de la corrida

- Lluvia total que HMS aplicó a cada subcuenca: 93.816 mm de la app frente a 93.816 mm de HMS en las 21.
- Exceso de la corrida CN frente a la ecuación del SCS con el CN del CSV: diferencia máxima 0.0000 mm.
- Exceso de la corrida C frente a C × P: diferencia máxima 0.0000 mm.
- El caudal que entra a cada embalse es el pico de su subcuenca en la corrida sin embalse.
- Registros de HMS (`validacion_hms/Run_*.log`): 0 errores; avisos 41784 (intervalo de 1 min mayor que 0.29 veces el retardo) en 1+680, 4+080, 4+205, 4+396; otros avisos: 0.

## 8. Resumen

- **Corrida CN (método completo de HMS):** de 21 cuencas, coinciden 0, para explicar 0, discrepancias 21. HMS da entre ×1.32 y ×2.70 el caudal de la app; la causa es la pérdida (C de la Tabla N.º 08 frente a CN AMC III), cuantificada en §5.3.
- **Corrida C (misma pérdida):** coinciden 19, para explicar 1, discrepancias 1: la transformación de la app (racional con el Tc de la app) reproduce la del hidrograma unitario del SCS salvo en las cuencas de Tc menor de 5 min.
- **Almacenamiento:** 17 de 18 obras con embalse bajan el pico más del 10 % con el hidrograma de la app (§6.2). Ficha HMS-01, cerrada: el #54 implementó el tránsito (ficha TPE-01).
- **Ninguna cifra del diseño vigente cambia** con esta validación.
