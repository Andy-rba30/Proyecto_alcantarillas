# Validación estructural externa: el marco contra SAP2000 y el cabezal contra GEO5

> **DOCUMENTO GENERADO — no se edita a mano.** Lo escribe `python -m tests.apoyo.validacion_estructural --escribir` y `tests/test_validacion_estructural.py` lo regenera y lo compara. Las cifras de la app salen de la corrida en proceso de cada obra con sus entradas en `tests/fixtures/validacion_estructural/obra_*`; las de SAP2000, de `corrida_sap2000.json`, que escribe el conductor por la OAPI; las de GEO5, de `corrida_geo5.json`, que se llena a mano con lo que GEO5 imprime al correr la hoja de la sección 5 (GEO5 no tiene interfaz programable). La diferencia y el juicio los calcula este generador.

## 1. Qué se valida y qué no

La parte estructural del diseño de las alcantarillas, que es de donde salen el concreto y el acero del metrado, en dos obras de la iteración 16:

- **El marco (pórtico cerrado, M8):** los esfuerzos de cada caso de carga sin factorar, los esfuerzos de diseño de Resistencia I (M_u por cara y V_u) en las esquinas y los centros de vano, y el acero de flexión. Contra **SAP2000**, con las mismas cargas y combinaciones que la app (exportadas de la app, no reescritas), en dos modelos: el **igual al de la app** (comprueba el análisis) y el **pórtico sobre resortes de Winkler** (mide la hipótesis de la reacción lineal del suelo, que la app adopta del ejemplo de MnDOT §12.5).
- **El cabezal con aleros y su zapata (M9):** factores de seguridad al vuelco y al deslizamiento, tensión en la base, empuje activo y la zapata B, contra **GEO5** (Muro en voladizo), en el cabezal de salida (el que fija B en las dos obras) y en la franja del arranque de su alero.

No se valida: la hidráulica (ver `docs/validacion_hy8.md`), la carga viva enterrada (la app la exporta ya distribuida: SAP2000 la recibe, no la calcula), la condición sísmica del cabezal, la estabilidad global (E4 y E5, diferidas al expediente) ni la fisuración.

**Tolerancias (criterio del proyecto, no normativo).** Mismo modelo: 0.5% (resuelve el mismo sistema lineal; más es un defecto de modelo o de signo). Modelo o método distinto: las bandas de la validación con HY-8, hasta 3% «coincide», de 3% a 10% «difiere, se explica» y más de 10% «DISCREPANCIA», que pide su causa. Una diferencia que revela un error o un exceso de conservadurismo de la app va como ficha a `docs/decisiones_diferidas.md`, sin cambiar el cálculo. Bajo 1 kN·m/m o kN/m se juzga la diferencia absoluta.

## 2. Las dos obras

| Obra | Sección | Canto t | Relleno sobre la losa | Paquete | Origen de las entradas |
|---|---|---|---|---|---|
| 1+100 | marco 2.00 x 0.90 m, 1 celda(s) | 0.30 m | 0.575 m | 0.625 m | banco/e20_200x090 de la iteracion 16 (seccion fijada 2.00 x 0.90 m, la de tabla_final.md) |
| D1 | marco 4.00 x 3.25 m, 1 celda(s) | 0.40 m | 1.575 m | 0.625 m | iter16/entradas (fila D1 del CSV unificado) |

La corrida de cada obra en proceso reproduce el informe de la iteración 16 (pórtico, cabezal y metrado idénticos). En D1 el nivel freático pasa el eje de la losa inferior: la app suma el agua exterior (caso WA_ext), y SAP2000 la recibe igual.

## 3. SAP2000: los modelos

SAP2000 24.2.0 (OAPI, `tests/apoyo/sap2000_portico.py`), corrida del 2026-12-05; diseño con «AASHTO Concrete 07». Unidades kN y m; un metro de marco.

- **Modelo igual a la app** («app»): pórtico plano de ejes, las mismas barras (de i a j como en la app), articulación en el nudo inferior izquierdo y rodillo en el derecho, la reacción lineal del suelo aplicada como carga en la losa inferior (la arma la app en cada caso), sin deformación por cortante (área de cortante × 1000) y sin zonas rígidas. Cada caso de la app es un patrón; cada posición de cada vehículo, otro (25 por vehículo), con su envolvente y un patrón NULO para que la carga viva pueda no estar, como en la app.
- **Modelos de Winkler** («winkler_ks»): el mismo pórtico sobre resortes verticales cada ~0.10 m bajo la losa inferior, con ks = 10, 30, 100 MN/m³ (Bowles, Tabla 9-1: arena medianamente densa 9.6 a 80, densa 64 a 128; se juzga con 30), la deformación por cortante de SAP2000 y sin la reacción aplicada: la losa inferior lleva su peso y el agua interior, y el suelo responde. La app no usa ningún módulo de reacción: no lo hay en su catálogo.
- **Combinaciones:** las de la app (C12.11.2.1: Resistencia I y Servicio I) como combinaciones lineales de SAP2000; las que reducen el EH al 50 % en el positivo de la losa superior (3.11.7) van duplicadas con EH × 0.5, y esa variante solo se lee en el centro de la losa superior, como en la app.
- **Acero:** SAP2000 diseña cada barra como viga de 1 m de ancho con «AASHTO Concrete 07» (la edición de AASHTO LRFD que trae; la app usa la 9.a, 2020), con el recubrimiento al centro de las barras igual a h − d de la app en cada sección.

Modelo de 1+100: `tests/fixtures/validacion_estructural/modelo_sap2000_1100.json` (huella `bd148a317fca`); modelos de SAP2000 en `tests/fixtures/validacion_estructural/sap2000/1100_*.sdb`.

Modelo de D1: `tests/fixtures/validacion_estructural/modelo_sap2000_D1.json` (huella `f16aa1b76987`); modelos de SAP2000 en `tests/fixtures/validacion_estructural/sap2000/D1_*.sdb`.

## 4. SAP2000: resultados

### 4.1 1+100

**Casos sin factorar, modelo igual a la app.** La mayor diferencia en las 12 secciones de diseño, contra el mayor esfuerzo del caso.

| Caso | Mayor esfuerzo del caso | máx. ΔM (kN·m/m) | máx. Δ|V| (kN/m) | máx. ΔN (kN/m) | Relativa | Juicio |
|---|---|---|---|---|---|---|
| DC | 14.44 | 3.6e-05 | 5.9e-05 | 5.9e-05 | 4.1e-06 | coincide |
| EV | 26.85 | 3.6e-11 | 1.3e-10 | 1.3e-10 | 4.9e-12 | coincide |
| EH | 8.04 | 1.8e-07 | 3.1e-07 | 3.1e-07 | 3.8e-08 | coincide |
| LS | 3.68 | 5.7e-12 | 2.8e-11 | 2.7e-11 | 7.7e-12 | coincide |
| WA | 2.79 | 4.8e-06 | 7.9e-06 | 7.9e-06 | 2.9e-06 | coincide |

**Esfuerzos de diseño, Resistencia I** (la envolvente de las cinco combinaciones; M_u en la cara que tracciona, V_u en la sección). «Winkler» es ks = 30 MN/m³, y el rango, el de ks = 10 a 100. «App» es la app con los mismos patrones de carga viva que corrió SAP2000 (el modelo igual, contra el que se juzga); donde la cifra con que la app arma es otra, va entre paréntesis («arma con»): desde el cierre C5 la carga viva recorre más posiciones.

| Sección | Cara | | App | SAP2000 igual | Dif. | Juicio | SAP2000 Winkler | Dif. | Juicio | Rango Winkler | Causa |
|---|---|---|---|---|---|---|---|---|---|---|---|
| losa superior, celda 1, izquierda | exterior | M_u (kN·m/m) | 16.29 | 16.29 | +0.0 % | coincide | 16.33 | +0.3 % | coincide | 16.31 a 16.42 |  |
| losa superior, celda 1, izquierda | — | V_u (kN/m) | 107.24 | 107.24 | -0.0 % | coincide | 107.22 | -0.0 % | coincide | 107.22 a 107.22 | phi V_c = 192 kN/m: V_u es el 56% (el mayor de los tres) |
| losa superior, celda 1, centro | interior | M_u (kN·m/m) | 39.24 | 39.24 | +0.0 % | coincide | 39.20 | -0.1 % | coincide | 39.12 a 39.23 |  |
| losa superior, celda 1, centro | — | V_u (kN/m) | 15.12 (arma con 16.51) | 15.12 | +0.0 % | coincide | 15.15 | +0.2 % | coincide | 15.15 a 15.16 | phi V_c = 190 kN/m: V_u es el 9% (el mayor de los tres); la app arma con V_u = 16.5, +9.2% sobre SAP2000: las posiciones de la carga viva del cierre C5 (todo el recorrido del vehiculo y un borde de huella en cada seccion de la losa superior), que el modelo de SAP2000 no lleva; del lado seguro |
| losa superior, celda 1, derecha | exterior | M_u (kN·m/m) | 16.29 | 16.29 | +0.0 % | coincide | 16.33 | +0.3 % | coincide | 16.31 a 16.42 |  |
| losa superior, celda 1, derecha | — | V_u (kN/m) | 107.24 | 107.24 | -0.0 % | coincide | 107.22 | -0.0 % | coincide | 107.22 a 107.22 | phi V_c = 192 kN/m: V_u es el 56% (el mayor de los tres) |
| losa inferior, celda 1, derecha | exterior | M_u (kN·m/m) | 16.54 | 16.54 | -0.0 % | coincide | 16.09 | -2.7 % | coincide | 15.36 a 16.31 |  |
| losa inferior, celda 1, derecha | — | V_u (kN/m) | 113.12 | 113.12 | +0.0 % | coincide | 115.62 | +2.2 % | coincide | 114.36 a 115.99 | phi V_c = 184 kN/m: V_u es el 63% (el mayor de los tres) |
| losa inferior, celda 1, centro | interior | M_u (kN·m/m) | 40.86 | 40.86 | +0.0 % | coincide | 40.35 | -1.3 % | coincide | 38.95 a 40.76 |  |
| losa inferior, celda 1, centro | — | V_u (kN/m) | 7.49 | 7.49 | +0.0 % | coincide | 10.00 | +33.5 % | DISCREPANCIA | 9.78 a 10.06 | phi V_c = 190 kN/m: V_u es el 5% (el mayor de los tres); reaccion del suelo: el modelo igual la toma lineal (rigida) y Winkler la concentra bajo las paredes; la reaccion lineal queda por debajo de Winkler (ficha VE-EST-02: desde el #56 la app arma con la envolvente) |
| losa inferior, celda 1, izquierda | exterior | M_u (kN·m/m) | 16.54 | 16.54 | -0.0 % | coincide | 16.09 | -2.7 % | coincide | 15.36 a 16.31 |  |
| losa inferior, celda 1, izquierda | — | V_u (kN/m) | 113.12 | 113.12 | -0.0 % | coincide | 109.32 | -3.4 % | difiere, se explica | 107.65 a 109.81 | phi V_c = 184 kN/m: V_u es el 61% (el mayor de los tres); reaccion del suelo: el modelo igual la toma lineal (rigida) y Winkler la concentra bajo las paredes; la reaccion lineal queda del lado seguro (ficha VE-EST-02: desde el #56 la app arma con la envolvente) |
| pared 0, superior | exterior | M_u (kN·m/m) | 29.67 | 29.67 | -0.0 % | coincide | 29.65 | -0.1 % | coincide | 29.62 a 29.66 |  |
| pared 0, superior | — | V_u (kN/m) | 17.56 | 17.56 | -0.0 % | coincide | 17.93 | +2.1 % | coincide | 17.71 a 18.64 | phi V_c = 191 kN/m: V_u es el 9% (el mayor de los tres) |
| pared 0, centro | exterior | M_u (kN·m/m) | 29.78 | 29.78 | -0.0 % | coincide | 29.57 | -0.7 % | coincide | 29.18 a 29.69 |  |
| pared 0, centro | — | V_u (kN/m) | 4.03 (arma con 4.61) | 4.03 | -0.0 % | coincide | 3.63 | -9.9 % | difiere, se explica | 3.08 a 3.80 | phi V_c = 191 kN/m: V_u es el 2% (el mayor de los tres); la app arma con V_u = 4.6, +14.3% sobre SAP2000: las posiciones de la carga viva del cierre C5 (todo el recorrido del vehiculo y un borde de huella en cada seccion de la losa superior), que el modelo de SAP2000 no lleva; del lado seguro; reaccion del suelo: el modelo igual la toma lineal (rigida) y Winkler la concentra bajo las paredes; la reaccion lineal queda del lado seguro (ficha VE-EST-02: desde el #56 la app arma con la envolvente) |
| pared 0, inferior | exterior | M_u (kN·m/m) | 32.01 | 32.01 | -0.0 % | coincide | 31.58 | -1.3 % | coincide | 30.82 a 31.80 |  |
| pared 0, inferior | — | V_u (kN/m) | 22.41 (arma con 22.98) | 22.41 | -0.0 % | coincide | 22.01 | -1.8 % | coincide | 21.48 a 22.17 | phi V_c = 191 kN/m: V_u es el 12% (el mayor de los tres); la app arma con V_u = 23.0, +2.6% sobre SAP2000: las posiciones de la carga viva del cierre C5 (todo el recorrido del vehiculo y un borde de huella en cada seccion de la losa superior), que el modelo de SAP2000 no lleva; del lado seguro |
| pared 1, superior | exterior | M_u (kN·m/m) | 29.67 | 29.67 | -0.0 % | coincide | 29.65 | -0.1 % | coincide | 29.62 a 29.66 |  |
| pared 1, superior | — | V_u (kN/m) | 17.56 | 17.56 | -0.0 % | coincide | 17.93 | +2.1 % | coincide | 17.71 a 18.64 | phi V_c = 191 kN/m: V_u es el 9% (el mayor de los tres) |
| pared 1, centro | exterior | M_u (kN·m/m) | 29.78 | 29.78 | -0.0 % | coincide | 29.57 | -0.7 % | coincide | 29.18 a 29.69 |  |
| pared 1, centro | — | V_u (kN/m) | 4.03 (arma con 4.61) | 4.03 | -0.0 % | coincide | 3.63 | -9.9 % | difiere, se explica | 3.08 a 3.80 | phi V_c = 191 kN/m: V_u es el 2% (el mayor de los tres); la app arma con V_u = 4.6, +14.3% sobre SAP2000: las posiciones de la carga viva del cierre C5 (todo el recorrido del vehiculo y un borde de huella en cada seccion de la losa superior), que el modelo de SAP2000 no lleva; del lado seguro; reaccion del suelo: el modelo igual la toma lineal (rigida) y Winkler la concentra bajo las paredes; la reaccion lineal queda del lado seguro (ficha VE-EST-02: desde el #56 la app arma con la envolvente) |
| pared 1, inferior | exterior | M_u (kN·m/m) | 32.01 | 32.01 | -0.0 % | coincide | 31.58 | -1.3 % | coincide | 30.82 a 31.80 |  |
| pared 1, inferior | — | V_u (kN/m) | 22.41 (arma con 22.98) | 22.41 | -0.0 % | coincide | 22.01 | -1.8 % | coincide | 21.48 a 22.17 | phi V_c = 191 kN/m: V_u es el 12% (el mayor de los tres); la app arma con V_u = 23.0, +2.6% sobre SAP2000: las posiciones de la carga viva del cierre C5 (todo el recorrido del vehiculo y un borde de huella en cada seccion de la losa superior), que el modelo de SAP2000 no lleva; del lado seguro |

**Acero de flexión** (mm²/m). «App» es el que exige la flexión: el mayor del de resistencia y del mínimo de flexión (5.6.3.3); el adoptado sale además de los mínimos constructivos y de la barra. SAP2000: «AASHTO Concrete 07» sobre el modelo igual a la app.

| Sección | Cara | d (m) | A_s resistencia | A_s mínimo flexión | App | SAP2000 | Combinación | Dif. | Juicio | Adoptado (barra) | Causa |
|---|---|---|---|---|---|---|---|---|---|---|---|
| losa superior, celda 1, izquierda | exterior | 0.2327 | 186 | 248 | 248 | 249 | R1 | +0.3 % | coincide | 360 (Ø 1/2" @ 0.300) |  |
| losa superior, celda 1, centro | interior | 0.2327 | 452 | 604 | 604 | 606 | R3r | +0.3 % | coincide | 604 (Ø 1/2" @ 0.200) |  |
| losa superior, celda 1, derecha | exterior | 0.2327 | 186 | 248 | 248 | 249 | R1 | +0.3 % | coincide | 360 (Ø 1/2" @ 0.300) |  |
| losa inferior, celda 1, derecha | exterior | 0.2236 | 197 | 262 | 262 | 263 | R1 | +0.2 % | coincide | 360 (Ø 1/2" @ 0.300) |  |
| losa inferior, celda 1, centro | interior | 0.2327 | 471 | 630 | 630 | 658 | R3 | +4.5 % | difiere, se explica | 630 (Ø 1/2" @ 0.200) | manda el MINIMO de flexion, que cambia de edicion: AASHTO 2007 5.7.3.3.2 (el menor de 1.2 M_cr con f_r = 0.37 raiz(f'c) ksi y 1.33 M_u) frente a la 9.a ed. 5.6.3.3 (M_cr = gamma_3 gamma_1 f_r S_c con f_r = 0.24 raiz(f'c), o 1.33 M_u); 1.33 A_s por resistencia = 627 |
| losa inferior, celda 1, izquierda | exterior | 0.2236 | 197 | 262 | 262 | 253 | R1 | -3.7 % | difiere, se explica | 360 (Ø 1/2" @ 0.300) | manda el MINIMO de flexion, que cambia de edicion: AASHTO 2007 5.7.3.3.2 (el menor de 1.2 M_cr con f_r = 0.37 raiz(f'c) ksi y 1.33 M_u) frente a la 9.a ed. 5.6.3.3 (M_cr = gamma_3 gamma_1 f_r S_c con f_r = 0.24 raiz(f'c), o 1.33 M_u); 1.33 A_s por resistencia = 262 |
| pared 0, superior | exterior | 0.2327 | 341 | 455 | 455 | 456 | R3 | +0.1 % | coincide | 455 (Ø 1/2" @ 0.250) |  |
| pared 0, centro | exterior | 0.2327 | 342 | 457 | 457 | 458 | R3 | +0.3 % | coincide | 457 (Ø 1/2" @ 0.250) |  |
| pared 0, inferior | exterior | 0.2327 | 368 | 491 | 491 | 493 | R3 | +0.3 % | coincide | 491 (Ø 1/2" @ 0.250) |  |
| pared 1, superior | exterior | 0.2327 | 341 | 455 | 455 | 456 | R3 | +0.1 % | coincide | 455 (Ø 1/2" @ 0.250) |  |
| pared 1, centro | exterior | 0.2327 | 342 | 457 | 457 | 458 | R3 | +0.3 % | coincide | 457 (Ø 1/2" @ 0.250) |  |
| pared 1, inferior | exterior | 0.2327 | 368 | 491 | 491 | 493 | R3 | +0.3 % | coincide | 491 (Ø 1/2" @ 0.250) |  |

SAP2000 pide estribos (A_v/s = 1187 mm²/m por metro) en las secciones de borde de las losas: es el **mínimo de estribos de una viga** (AASHTO 2007 5.8.2.4, 0.0316 raíz(f'c) b_v s/f_y), que la norma no exige en losas ni alcantarillas de cajón (la app verifica el cortante con V_c, sin estribos, 5.12.7.3 y 5.7). No es una diferencia de resultado sino de tipo de elemento.

### 4.2 D1

**Casos sin factorar, modelo igual a la app.** La mayor diferencia en las 12 secciones de diseño, contra el mayor esfuerzo del caso.

| Caso | Mayor esfuerzo del caso | máx. ΔM (kN·m/m) | máx. Δ|V| (kN/m) | máx. ΔN (kN/m) | Relativa | Juicio |
|---|---|---|---|---|---|---|
| DC | 50.12 | 7.4e-05 | 4.0e-05 | 4.0e-05 | 1.5e-06 | coincide |
| EV | 94.83 | 1.3e-09 | 1.2e-08 | 6.6e-09 | 1.3e-10 | coincide |
| EH | 64.25 | 4.8e-06 | 2.6e-06 | 2.6e-06 | 7.4e-08 | coincide |
| WA_ext | 3.11 | 8.6e-07 | 4.7e-07 | 4.7e-07 | 2.8e-07 | coincide |
| LS | 8.23 | 1.3e-10 | 4.6e-11 | 3.2e-10 | 3.8e-11 | coincide |
| WA | 34.87 | 1.7e-05 | 9.6e-06 | 9.6e-06 | 5.0e-07 | coincide |

**Esfuerzos de diseño, Resistencia I** (la envolvente de las cinco combinaciones; M_u en la cara que tracciona, V_u en la sección). «Winkler» es ks = 30 MN/m³, y el rango, el de ks = 10 a 100. «App» es la app con los mismos patrones de carga viva que corrió SAP2000 (el modelo igual, contra el que se juzga); donde la cifra con que la app arma es otra, va entre paréntesis («arma con»): desde el cierre C5 la carga viva recorre más posiciones.

| Sección | Cara | | App | SAP2000 igual | Dif. | Juicio | SAP2000 Winkler | Dif. | Juicio | Rango Winkler | Causa |
|---|---|---|---|---|---|---|---|---|---|---|---|
| losa superior, celda 1, izquierda | exterior | M_u (kN·m/m) | 75.89 | 75.89 | +0.0 % | coincide | 77.15 | +1.7 % | coincide | 76.41 a 79.31 |  |
| losa superior, celda 1, izquierda | — | V_u (kN/m) | 212.75 | 212.75 | +0.0 % | coincide | 212.75 | +0.0 % | coincide | 212.75 a 212.75 | phi V_c = 273 kN/m: V_u es el 78% (el mayor de los tres) |
| losa superior, celda 1, centro | interior | M_u (kN·m/m) | 166.08 | 166.08 | -0.0 % | coincide | 164.54 | -0.9 % | coincide | 161.83 a 165.48 |  |
| losa superior, celda 1, centro | — | V_u (kN/m) | 13.61 (arma con 13.82) | 13.61 | +0.0 % | coincide | 13.63 | +0.1 % | coincide | 13.62 a 13.64 | phi V_c = 267 kN/m: V_u es el 5% (el mayor de los tres); la app arma con V_u = 13.8, +1.5% sobre SAP2000: las posiciones de la carga viva del cierre C5 (todo el recorrido del vehiculo y un borde de huella en cada seccion de la losa superior), que el modelo de SAP2000 no lleva; del lado seguro |
| losa superior, celda 1, derecha | exterior | M_u (kN·m/m) | 75.89 | 75.89 | +0.0 % | coincide | 77.15 | +1.7 % | coincide | 76.41 a 79.31 |  |
| losa superior, celda 1, derecha | — | V_u (kN/m) | 212.75 | 212.75 | +0.0 % | coincide | 212.75 | +0.0 % | coincide | 212.75 a 212.75 | phi V_c = 273 kN/m: V_u es el 78% (el mayor de los tres) |
| losa inferior, celda 1, derecha | exterior | M_u (kN·m/m) | 93.06 | 93.06 | -0.0 % | coincide | 86.70 | -6.8 % | difiere, se explica | 75.15 a 90.73 | reaccion del suelo: el modelo igual la toma lineal (rigida) y Winkler la concentra bajo las paredes; la reaccion lineal queda del lado seguro (ficha VE-EST-02: desde el #56 la app arma con la envolvente) |
| losa inferior, celda 1, derecha | — | V_u (kN/m) | 252.43 | 252.43 | -0.0 % | coincide | 255.73 | +1.3 % | coincide | 248.50 a 258.22 | phi V_c = 264 kN/m: V_u es el 97% (el mayor de los tres) |
| losa inferior, celda 1, centro | interior | M_u (kN·m/m) | 176.97 | 176.97 | +0.0 % | coincide | 162.15 | -8.4 % | difiere, se explica | 134.35 a 171.89 | reaccion del suelo: el modelo igual la toma lineal (rigida) y Winkler la concentra bajo las paredes; la reaccion lineal queda del lado seguro (ficha VE-EST-02: desde el #56 la app arma con la envolvente) |
| losa inferior, celda 1, centro | — | V_u (kN/m) | 6.45 | 6.45 | +0.0 % | coincide | 13.12 | +103.5 % | DISCREPANCIA | 11.12 a 13.82 | phi V_c = 267 kN/m: V_u es el 5% (el mayor de los tres); reaccion del suelo: el modelo igual la toma lineal (rigida) y Winkler la concentra bajo las paredes; la reaccion lineal queda por debajo de Winkler (ficha VE-EST-02: desde el #56 la app arma con la envolvente) |
| losa inferior, celda 1, izquierda | exterior | M_u (kN·m/m) | 93.06 | 93.06 | -0.0 % | coincide | 86.70 | -6.8 % | difiere, se explica | 75.15 a 90.73 | reaccion del suelo: el modelo igual la toma lineal (rigida) y Winkler la concentra bajo las paredes; la reaccion lineal queda del lado seguro (ficha VE-EST-02: desde el #56 la app arma con la envolvente) |
| losa inferior, celda 1, izquierda | — | V_u (kN/m) | 252.43 | 252.43 | -0.0 % | coincide | 239.28 | -5.2 % | difiere, se explica | 227.89 a 243.21 | phi V_c = 264 kN/m: V_u es el 96% (el mayor de los tres); reaccion del suelo: el modelo igual la toma lineal (rigida) y Winkler la concentra bajo las paredes; la reaccion lineal queda del lado seguro (ficha VE-EST-02: desde el #56 la app arma con la envolvente) |
| pared 0, superior | exterior | M_u (kN·m/m) | 102.44 | 102.44 | +0.0 % | coincide | 103.25 | +0.8 % | coincide | 102.78 a 104.61 |  |
| pared 0, superior | — | V_u (kN/m) | 84.11 | 84.11 | +0.0 % | coincide | 85.30 | +1.4 % | coincide | 84.43 a 88.98 | phi V_c = 272 kN/m: V_u es el 31% (el mayor de los tres) |
| pared 0, centro | interior | M_u (kN·m/m) | 21.56 | 21.56 | -0.0 % | coincide | 22.57 | +4.7 % | difiere, se explica | 21.92 a 24.42 | reaccion del suelo: el modelo igual la toma lineal (rigida) y Winkler la concentra bajo las paredes; la reaccion lineal queda por debajo de Winkler (ficha VE-EST-02: desde el #56 la app arma con la envolvente) |
| pared 0, centro | exterior | M_u (kN·m/m) | 83.47 | 83.47 | -0.0 % | coincide | 80.14 | -4.0 % | difiere, se explica | 74.01 a 82.28 | reaccion del suelo: el modelo igual la toma lineal (rigida) y Winkler la concentra bajo las paredes; la reaccion lineal queda del lado seguro (ficha VE-EST-02: desde el #56 la app arma con la envolvente) |
| pared 0, centro | — | V_u (kN/m) | 8.82 | 8.82 | -0.0 % | coincide | 6.38 | -27.6 % | DISCREPANCIA | 6.38 a 7.91 | phi V_c = 272 kN/m: V_u es el 3% (el mayor de los tres); reaccion del suelo: el modelo igual la toma lineal (rigida) y Winkler la concentra bajo las paredes; la reaccion lineal queda del lado seguro (ficha VE-EST-02: desde el #56 la app arma con la envolvente) |
| pared 0, inferior | exterior | M_u (kN·m/m) | 120.39 | 120.39 | -0.0 % | coincide | 113.95 | -5.3 % | difiere, se explica | 102.23 a 118.04 | reaccion del suelo: el modelo igual la toma lineal (rigida) y Winkler la concentra bajo las paredes; la reaccion lineal queda del lado seguro (ficha VE-EST-02: desde el #56 la app arma con la envolvente) |
| pared 0, inferior | — | V_u (kN/m) | 117.82 | 117.82 | -0.0 % | coincide | 115.77 | -1.7 % | coincide | 112.12 a 117.05 | phi V_c = 270 kN/m: V_u es el 44% (el mayor de los tres) |
| pared 1, superior | exterior | M_u (kN·m/m) | 102.44 | 102.44 | +0.0 % | coincide | 103.25 | +0.8 % | coincide | 102.78 a 104.61 |  |
| pared 1, superior | — | V_u (kN/m) | 84.11 | 84.11 | +0.0 % | coincide | 85.30 | +1.4 % | coincide | 84.43 a 88.98 | phi V_c = 272 kN/m: V_u es el 31% (el mayor de los tres) |
| pared 1, centro | interior | M_u (kN·m/m) | 21.56 | 21.56 | -0.0 % | coincide | 22.57 | +4.7 % | difiere, se explica | 21.92 a 24.42 | reaccion del suelo: el modelo igual la toma lineal (rigida) y Winkler la concentra bajo las paredes; la reaccion lineal queda por debajo de Winkler (ficha VE-EST-02: desde el #56 la app arma con la envolvente) |
| pared 1, centro | exterior | M_u (kN·m/m) | 83.47 | 83.47 | -0.0 % | coincide | 80.14 | -4.0 % | difiere, se explica | 74.01 a 82.28 | reaccion del suelo: el modelo igual la toma lineal (rigida) y Winkler la concentra bajo las paredes; la reaccion lineal queda del lado seguro (ficha VE-EST-02: desde el #56 la app arma con la envolvente) |
| pared 1, centro | — | V_u (kN/m) | 8.82 | 8.82 | -0.0 % | coincide | 6.38 | -27.6 % | DISCREPANCIA | 6.38 a 7.91 | phi V_c = 272 kN/m: V_u es el 3% (el mayor de los tres); reaccion del suelo: el modelo igual la toma lineal (rigida) y Winkler la concentra bajo las paredes; la reaccion lineal queda del lado seguro (ficha VE-EST-02: desde el #56 la app arma con la envolvente) |
| pared 1, inferior | exterior | M_u (kN·m/m) | 120.39 | 120.39 | -0.0 % | coincide | 113.95 | -5.3 % | difiere, se explica | 102.23 a 118.04 | reaccion del suelo: el modelo igual la toma lineal (rigida) y Winkler la concentra bajo las paredes; la reaccion lineal queda del lado seguro (ficha VE-EST-02: desde el #56 la app arma con la envolvente) |
| pared 1, inferior | — | V_u (kN/m) | 117.82 | 117.82 | -0.0 % | coincide | 115.77 | -1.7 % | coincide | 112.12 a 117.05 | phi V_c = 270 kN/m: V_u es el 44% (el mayor de los tres) |

**Acero de flexión** (mm²/m). «App» es el que exige la flexión: el mayor del de resistencia y del mínimo de flexión (5.6.3.3); el adoptado sale además de los mínimos constructivos y de la barra. SAP2000: «AASHTO Concrete 07» sobre el modelo igual a la app.

| Sección | Cara | d (m) | A_s resistencia | A_s mínimo flexión | App | SAP2000 | Combinación | Dif. | Juicio | Adoptado (barra) | Causa |
|---|---|---|---|---|---|---|---|---|---|---|---|
| losa superior, celda 1, izquierda | exterior | 0.3327 | 611 | 817 | 817 | 819 | R1 | +0.3 % | coincide | 817 (Ø 1/2" @ 0.150) |  |
| losa superior, celda 1, centro | interior | 0.3311 | 1 367 | 868 | 1 367 | 1 367 | R3r | -0.0 % | coincide | 1 367 (Ø 5/8" @ 0.125) | manda la resistencia: el mismo bloque de compresiones y el mismo phi = 0.90 |
| losa superior, celda 1, derecha | exterior | 0.3327 | 611 | 817 | 817 | 823 | R1 | +0.8 % | coincide | 817 (Ø 1/2" @ 0.150) |  |
| losa inferior, celda 1, derecha | exterior | 0.3236 | 774 | 888 | 888 | 935 | R2 | +5.2 % | difiere, se explica | 888 (Ø 1/2" @ 0.125) | manda el MINIMO de flexion, que cambia de edicion: AASHTO 2007 5.7.3.3.2 (el menor de 1.2 M_cr con f_r = 0.37 raiz(f'c) ksi y 1.33 M_u) frente a la 9.a ed. 5.6.3.3 (M_cr = gamma_3 gamma_1 f_r S_c con f_r = 0.24 raiz(f'c), o 1.33 M_u); 1.33 A_s por resistencia = 1030 |
| losa inferior, celda 1, centro | interior | 0.3311 | 1 459 | 868 | 1 459 | 1 459 | R3 | +0.0 % | coincide | 1 459 (Ø 5/8" @ 0.125) | manda la resistencia: el mismo bloque de compresiones y el mismo phi = 0.90 |
| losa inferior, celda 1, izquierda | exterior | 0.3236 | 774 | 888 | 888 | 913 | R2 | +2.7 % | coincide | 888 (Ø 1/2" @ 0.125) |  |
| pared 0, superior | exterior | 0.3327 | 829 | 863 | 863 | 908 | R3 | +5.2 % | difiere, se explica | 863 (Ø 1/2" @ 0.125) | manda el MINIMO de flexion, que cambia de edicion: AASHTO 2007 5.7.3.3.2 (el menor de 1.2 M_cr con f_r = 0.37 raiz(f'c) ksi y 1.33 M_u) frente a la 9.a ed. 5.6.3.3 (M_cr = gamma_3 gamma_1 f_r S_c con f_r = 0.24 raiz(f'c), o 1.33 M_u); 1.33 A_s por resistencia = 1103 |
| pared 0, centro | interior | 0.3327 | 172 | 229 | 229 | 230 | R4 | +0.2 % | coincide | 480 (Ø 1/2" @ 0.250) |  |
| pared 0, centro | exterior | 0.3327 | 673 | 863 | 863 | 902 | R3 | +4.5 % | difiere, se explica | 863 (Ø 1/2" @ 0.125) | manda el MINIMO de flexion, que cambia de edicion: AASHTO 2007 5.7.3.3.2 (el menor de 1.2 M_cr con f_r = 0.37 raiz(f'c) ksi y 1.33 M_u) frente a la 9.a ed. 5.6.3.3 (M_cr = gamma_3 gamma_1 f_r S_c con f_r = 0.24 raiz(f'c), o 1.33 M_u); 1.33 A_s por resistencia = 896 |
| pared 0, inferior | exterior | 0.3327 | 978 | 863 | 978 | 978 | R1 | -0.0 % | coincide | 978 (Ø 1/2" @ 0.100) | manda la resistencia: el mismo bloque de compresiones y el mismo phi = 0.90 |
| pared 1, superior | exterior | 0.3327 | 829 | 863 | 863 | 908 | R3 | +5.2 % | difiere, se explica | 863 (Ø 1/2" @ 0.125) | manda el MINIMO de flexion, que cambia de edicion: AASHTO 2007 5.7.3.3.2 (el menor de 1.2 M_cr con f_r = 0.37 raiz(f'c) ksi y 1.33 M_u) frente a la 9.a ed. 5.6.3.3 (M_cr = gamma_3 gamma_1 f_r S_c con f_r = 0.24 raiz(f'c), o 1.33 M_u); 1.33 A_s por resistencia = 1103 |
| pared 1, centro | interior | 0.3327 | 172 | 229 | 229 | 230 | R4 | +0.2 % | coincide | 480 (Ø 1/2" @ 0.250) |  |
| pared 1, centro | exterior | 0.3327 | 673 | 863 | 863 | 902 | R3 | +4.5 % | difiere, se explica | 863 (Ø 1/2" @ 0.125) | manda el MINIMO de flexion, que cambia de edicion: AASHTO 2007 5.7.3.3.2 (el menor de 1.2 M_cr con f_r = 0.37 raiz(f'c) ksi y 1.33 M_u) frente a la 9.a ed. 5.6.3.3 (M_cr = gamma_3 gamma_1 f_r S_c con f_r = 0.24 raiz(f'c), o 1.33 M_u); 1.33 A_s por resistencia = 896 |
| pared 1, inferior | exterior | 0.3327 | 978 | 863 | 978 | 978 | R1 | -0.0 % | coincide | 978 (Ø 1/2" @ 0.100) | manda la resistencia: el mismo bloque de compresiones y el mismo phi = 0.90 |

SAP2000 pide estribos (A_v/s = 1187 mm²/m por metro) en las secciones de borde de las losas: es el **mínimo de estribos de una viga** (AASHTO 2007 5.8.2.4, 0.0316 raíz(f'c) b_v s/f_y), que la norma no exige en losas ni alcantarillas de cajón (la app verifica el cortante con V_c, sin estribos, 5.12.7.3 y 5.7). No es una diferencia de resultado sino de tipo de elemento.

### 4.3 Juicio del pórtico

- **El análisis de la app es correcto.** En los dos marcos, cada caso sin factorar coincide con SAP2000 en el modelo igual (diferencia máxima 4.1e-06 del mayor esfuerzo del caso), y los M_u de Resistencia I, también (0.0 %).
- **El cortante de la app coincide con SAP2000.** Desde el #52 la app suma el cortante de cada combinación con signo (AASHTO 1.3.2.1, `M8._esfuerzos_con_signo`), como SAP2000: en el modelo igual las 24 V_u de diseño coinciden (diferencia máxima 2.6e-05). Antes la app sumaba el |V| de cada caso y quedaba por encima, hasta 46 % en el centro de las paredes: ficha VE-EST-01, cerrada.
- **Con la carga viva del cierre C5 la app arma por encima de SAP2000, nunca por debajo.** Desde C5 la app mueve cada vehículo por todo su recorrido (el eje trasero solo sobre la losa, las huellas entrando y saliendo por los bordes) y pone un borde de huella en cada sección de la losa superior (`M8.posiciones_de_la_carga_viva`); SAP2000 corrió la rejilla de antes (L·k/n, que la nueva contiene). En 6 cifras la de diseño sube, hasta +14.3% (1+100, pared 1, centro, V_u); con los mismos patrones la app coincide con SAP2000 (columna «App»). Repetir SAP2000 con las posiciones nuevas queda pendiente; el contraste sigue del lado seguro.
- **La reacción lineal frente a Winkler (ks = 30 MN/m³).** La reacción lineal queda del lado seguro en 7 M_u (hasta 8%, en la losa inferior y el pie de las paredes de D1, donde los resortes concentran la reacción bajo las paredes); por debajo en 2 (hasta +5%). Con ks = 100 MN/m³ (suelo denso) el efecto crece (ver el rango). Donde Winkler da más que la reacción lineal, el acero de esa cara lo fija el mínimo, con holgura. Desde el #56 la app ya no arma solo con la reacción lineal: el valor de archivo de `reaccion_suelo_portico` es la envolvente de la reacción lineal y de los resortes con el k bajo y el k alto (`M8.ApoyoWinkler`, contrastado con estas mismas corridas de SAP2000 en `tests/test_winkler_portico.py`); la comparación de arriba fija la reacción lineal para tener el modelo igual: ficha VE-EST-02, cerrada.
- **El acero.** Donde manda la resistencia, SAP2000 da el mismo acero que la app (el bloque rectangular y phi = 0.90 son iguales en las dos ediciones). Donde manda el mínimo de flexión, difiere por la regla del mínimo de cada edición de AASHTO, no por el análisis.

## 5. GEO5: hoja de entrada paso a paso

GEO5 no tiene interfaz programable: la corrida se hace en pantalla con esta hoja, y lo que GEO5 imprime se registra en `tests/fixtures/validacion_estructural/corrida_geo5.json` (versión, fecha y, por obra y muro, los campos de la sección 6). Los archivos de GEO5 se guardan en `tests/fixtures/validacion_estructural/geo5/` con el nombre indicado. Todo es por metro de muro.

**Lo común a las cuatro corridas** (programa «Muro en voladizo» de GEO5 2026):

1. **Configuración** → «Estándar – Factores de seguridad». Presión activa: **Coulomb**. FS al vuelco 1.50, al deslizamiento 1.50. Sin reducción del empuje. Si pregunta por la cuña de tierra sobre el talón, **vertical** (la app pone el plano de empuje vertical por el extremo del talón, AASHTO C3.11.5.3).
2. **Material** → concreto con peso unitario **23.56 kN/m³** (el de la app; f'c = 35 MPa).
3. **Suelos** → dos suelos. *Relleno*: φ = 34°, c = 0, γ = 17.0 kN/m³, γ_sat = 22.0 kN/m³, ángulo de fricción estructura–suelo δ = 22.78°. *Fundación*: φ = 34°, c = 0, γ = 21.0 kN/m³, γ_sat = 22.0 kN/m³ (el `suelo_fundacion` de los datos externos de cada obra), fricción base–suelo con tan φ = tan 34° (la app desliza con N tan φ_f y sin pasivo).
4. **Perfil y Asignar** → el relleno detrás del muro y la fundación bajo la zapata (interfaz en la base de la zapata).
5. **Resistencia frontal** → **no considerar** (la app no cuenta el pasivo delante de la punta).
6. **Sobrecarga** → franja **variable** sobre la superficie del terreno, desde x = 0 y de 30 m de largo (toda la superficie), con la q de cada corrida (q = γ h_eq, la sobrecarga viva de la app, 3.11.6.4).
7. **Verificación** (vuelco y deslizamiento) y **Capacidad portante** (anotar la tensión en la base y la excentricidad). En «Fuerzas que actúan» anotar la componente **horizontal** del empuje activo del relleno.
8. **B mínima**: con todo lo demás igual, acortar el **talón** de 0.10 en 0.10 m y volver a verificar; anotar la menor B con la que GEO5 aún dice que cumple (FS ≥ 1.5 y tensión ≤ la admisible de la app).

### 5.1 1+100: cabezal de salida (archivo `1100_cabezal`)

| Dato | Valor | De dónde sale en la app |
|---|---|---|
| Altura de la pantalla sobre la zapata | 2.120 m | coronación − desplante − espesor de zapata |
| Espesor de la pantalla (corona = base, trasdós vertical) | 0.300 m | regla `espesor_pantalla_voladizo_m` |
| Espesor de la zapata | 0.383 m | H_c / 10 |
| Punta (delante de la pantalla) | 0.578 m | B − talón − pantalla |
| Talón (detrás de la pantalla) | 1.274 m | |
| **B** | **2.152 m** | dimensionada por estabilidad |
| Profundidad de la base bajo el terreno delante | 0.800 m | terreno del pie (losa de entrega) − desplante |
| Terreno detrás (puntos desde la arista superior del trasdós; x hacia el relleno, z arriba) | (0.000, -0.150); (1.450, 0.817); (21.450, 0.817) | el relleno queda 0.15 m bajo la corona (bordillo), sube con el talud 1:1.5 0.967 m hasta la plataforma |
| Nivel freático | bajo la base (0.080 m) → sin agua | cota_terreno − NF_profundidad_m |
| Sobrecarga q | 15.28 kPa | γ h_eq = 17.0 × 0.899 |

La app, con el mismo muro: K_A = 0.2724 por la cuña de Culmann sobre la superficie real (Coulomb con la pendiente equivalente daría 0.2934), plano de empuje de 3.202 m, δ = 22.78°. FS al vuelco 2.955, al deslizamiento 1.828, tensión 56.49 kPa (admisible 129.26).

### 5.2 1+100: alero del cabezal de salida, franja del arranque (0·L) (archivo `1100_alero`)

| Dato | Valor | De dónde sale en la app |
|---|---|---|
| Altura de la pantalla sobre la zapata | 2.120 m | coronación − desplante − espesor de zapata |
| Espesor de la pantalla (corona = base, trasdós vertical) | 0.300 m | regla `espesor_pantalla_voladizo_m` |
| Espesor de la zapata | 0.383 m | H_c / 10 |
| Punta (delante de la pantalla) | 0.000 m | B − talón − pantalla (muro en L: si GEO5 no admite punta nula, 0.01 m) |
| Talón (detrás de la pantalla) | 2.352 m | |
| **B** | **2.652 m** | dimensionada por estabilidad |
| Profundidad de la base bajo el terreno delante | 0.800 m | terreno del pie (losa de entrega) − desplante |
| Terreno detrás (puntos desde la arista superior del trasdós; x hacia el relleno, z arriba) | (0.000, -0.150); (1.450, 0.817); (21.450, 0.817) | el relleno queda 0.15 m bajo la corona (bordillo), sube con el talud 1:1.5 0.967 m hasta la plataforma |
| Nivel freático | bajo la base (0.080 m) → sin agua | cota_terreno − NF_profundidad_m |
| Sobrecarga q | 15.08 kPa | γ h_eq = 17.0 × 0.887 |

La app, con el mismo muro: K_A = 0.2542 por la cuña de Culmann sobre la superficie real (Coulomb con la pendiente equivalente daría 0.2934), plano de empuje de 3.320 m, δ = 22.78°. FS al vuelco 4.896, al deslizamiento 2.987, tensión 77.97 kPa (admisible 206.86).

### 5.3 D1: cabezal de salida (archivo `D1_cabezal`)

| Dato | Valor | De dónde sale en la app |
|---|---|---|
| Altura de la pantalla sobre la zapata | 4.410 m | coronación − desplante − espesor de zapata |
| Espesor de la pantalla (corona = base, trasdós vertical) | 0.300 m | regla `espesor_pantalla_voladizo_m` |
| Espesor de la zapata | 0.490 m | H_c / 10 |
| Punta (delante de la pantalla) | 1.132 m | B − talón − pantalla |
| Talón (detrás de la pantalla) | 3.298 m | |
| **B** | **4.730 m** | dimensionada por estabilidad |
| Profundidad de la base bajo el terreno delante | 0.800 m | terreno del pie (losa de entrega) − desplante |
| Terreno detrás (puntos desde la arista superior del trasdós; x hacia el relleno, z arriba) | (0.000, -0.150); (2.862, 1.758); (22.862, 1.758) | el relleno queda 0.15 m bajo la corona (bordillo), sube con el talud 1:1.5 1.908 m hasta la plataforma |
| Nivel freático, detrás y delante | 1.661 m sobre la base (3.239 m bajo la corona) | cota_terreno − NF_profundidad_m; trasdós drenado: el freático natural a los dos lados |
| Sobrecarga q | 10.36 kPa | γ h_eq = 17.0 × 0.610 |

La app, con el mismo muro: K_A = 0.2542 por la cuña de Culmann sobre la superficie real (Coulomb con la pendiente equivalente daría 0.2923), plano de empuje de 6.658 m, δ = 22.78°. FS al vuelco 3.058, al deslizamiento 2.083, tensión 91.57 kPa (admisible 149.84).

### 5.4 D1: alero del cabezal de salida, franja del arranque (0·L) (archivo `D1_alero`)

| Dato | Valor | De dónde sale en la app |
|---|---|---|
| Altura de la pantalla sobre la zapata | 4.410 m | coronación − desplante − espesor de zapata |
| Espesor de la pantalla (corona = base, trasdós vertical) | 0.300 m | regla `espesor_pantalla_voladizo_m` |
| Espesor de la zapata | 0.490 m | H_c / 10 |
| Punta (delante de la pantalla) | 0.000 m | B − talón − pantalla (muro en L: si GEO5 no admite punta nula, 0.01 m) |
| Talón (detrás de la pantalla) | 6.030 m | |
| **B** | **6.330 m** | dimensionada por estabilidad |
| Profundidad de la base bajo el terreno delante | 0.800 m | terreno del pie (losa de entrega) − desplante |
| Terreno detrás (puntos desde la arista superior del trasdós; x hacia el relleno, z arriba) | (0.000, -0.150); (2.862, 1.758); (22.862, 1.758) | el relleno queda 0.15 m bajo la corona (bordillo), sube con el talud 1:1.5 1.908 m hasta la plataforma |
| Nivel freático, detrás y delante | 1.661 m sobre la base (3.239 m bajo la corona) | cota_terreno − NF_profundidad_m; trasdós drenado: el freático natural a los dos lados |
| Sobrecarga q | 10.36 kPa | γ h_eq = 17.0 × 0.610 |

La app, con el mismo muro: K_A = 0.2542 por la cuña de Culmann sobre la superficie real (Coulomb con la pendiente equivalente daría 0.2923), plano de empuje de 6.658 m, δ = 22.78°. FS al vuelco 4.462, al deslizamiento 3.770, tensión 116.04 kPa (admisible 319.35).

## 6. GEO5: comparación

Corrida de GEO5 2026 (Muro en voladizo), versión 2026.77 (64 bit, licencia Educational), del 2026-12-05; configuración: Estandar - Factores de seguridad (ASD); presion activa Coulomb, pasiva Caquot-Kerisel (sin resistencia frontal); cuna de tierra siempre vertical; excentricidad permitida 0.333; SF vuelco, deslizamiento y portante 1.50; sobrecarga superficial, variable; tension en la base por rectangulo (Meyerhof); R = la admisible de la app (GEO5 la divide ademas por 1.50, que no se usa para juzgar).

| Obra | Muro | Magnitud | App | GEO5 | Dif. | Juicio | Causa |
|---|---|---|---|---|---|---|---|
| 1+100 | cabezal | FS al vuelco | 2.955 | 4.750 | +60.8 % | DISCREPANCIA | GEO5 cuenta como estabilizante el peso de la sobrecarga sobre el talon (19.4 kN/m) y la app no (LS_v = 0 en volteo y deslizamiento); sin el, GEO5 da 3.99; el resto: GEO5 inclina el empuje 31.6° sobre el plano virtual y la app 22.78° (mas componente vertical, que estabiliza, y menos horizontal), y la sobrecarga empuja 10.6 kN/m en GEO5, inclinada, y 13.3 en la app, horizontal. La app queda del lado seguro (ficha VE-EST-03) |
| 1+100 | cabezal | FS al deslizamiento | 1.828 | 2.720 | +48.8 % | DISCREPANCIA | GEO5 cuenta como estabilizante el peso de la sobrecarga sobre el talon (19.4 kN/m) y la app no (LS_v = 0 en volteo y deslizamiento); sin el, GEO5 da 2.30; el resto: GEO5 inclina el empuje 31.6° sobre el plano virtual y la app 22.78° (mas componente vertical, que estabiliza, y menos horizontal), y la sobrecarga empuja 10.6 kN/m en GEO5, inclinada, y 13.3 en la app, horizontal. La app queda del lado seguro (ficha VE-EST-03) |
| 1+100 | cabezal | Tension en la base (sigma = N/(B - 2e)) (kPa) | 56.49 | 57.96 | +2.6 % | coincide |  |
| 1+100 | cabezal | Empuje activo horizontal del suelo (sin la sobrecarga ni el agua; bajo el freatico, con el peso sumergido) (kN/m) | 21.90 | 20.27 | -7.4 % | difiere, se explica | el empuje TOTAL coincide (23.80 kN/m en GEO5 y 23.75 en la app, +0.2 %); GEO5 lo inclina 31.6° sobre el plano virtual vertical y la app delta = 22.78°, y eso cambia la componente horizontal |
| 1+100 | cabezal | B minima que cumple en GEO5 (FS >= 1.5), en pasos de 0.10 m de talon (m) | 2.152 | 1.352 | -37.2 % | coincide | la B de la app cumple en GEO5; en la app la B anterior de la grilla (2.05 m) no cumplia E3-LRFD.est.s: la B la fija el marco LRFD (o el sismo), que GEO5 en factores de seguridad no repite |
| 1+100 | alero | FS al vuelco | 4.896 | 7.520 | +53.6 % | DISCREPANCIA | GEO5 cuenta como estabilizante el peso de la sobrecarga sobre el talon (35.4 kN/m) y la app no (LS_v = 0 en volteo y deslizamiento); sin el, GEO5 da 6.22; el resto: GEO5 inclina el empuje 31.6° sobre el plano virtual y la app 22.78° (mas componente vertical, que estabiliza, y menos horizontal), y la sobrecarga empuja 10.8 kN/m en GEO5, inclinada, y 12.7 en la app, horizontal. La app queda del lado seguro (ficha VE-EST-03) |
| 1+100 | alero | FS al deslizamiento | 2.987 | 4.290 | +43.6 % | DISCREPANCIA | GEO5 cuenta como estabilizante el peso de la sobrecarga sobre el talon (35.4 kN/m) y la app no (LS_v = 0 en volteo y deslizamiento); sin el, GEO5 da 3.53; el resto: GEO5 inclina el empuje 31.6° sobre el plano virtual y la app 22.78° (mas componente vertical, que estabiliza, y menos horizontal), y la sobrecarga empuja 10.8 kN/m en GEO5, inclinada, y 12.7 en la app, horizontal. La app queda del lado seguro (ficha VE-EST-03) |
| 1+100 | alero | Tension en la base (sigma = N/(B - 2e)) (kPa) | 77.97 | 75.86 | -2.7 % | coincide |  |
| 1+100 | alero | Empuje activo horizontal del suelo (sin la sobrecarga ni el agua; bajo el freatico, con el peso sumergido) (kN/m) | 21.96 | 20.49 | -6.7 % | difiere, se explica | el empuje TOTAL coincide (24.06 kN/m en GEO5 y 23.82 en la app, +1.0 %); GEO5 lo inclina 31.6° sobre el plano virtual vertical y la app delta = 22.78°, y eso cambia la componente horizontal |
| 1+100 | alero | B minima que cumple en GEO5 (FS >= 1.5), en pasos de 0.10 m de talon (m) | 2.652 | 1.052 | -60.3 % | coincide | la B de la app cumple en GEO5; en la app la B anterior de la grilla (2.55 m) no cumplia E3-LRFD.est.s.alero.100: la B la fija el marco LRFD (o el sismo), que GEO5 en factores de seguridad no repite |
| D1 | cabezal | FS al vuelco | 3.058 | 6.170 | +101.8 % | DISCREPANCIA | GEO5 cuenta como estabilizante el peso de la sobrecarga sobre el talon (34.2 kN/m) y la app no (LS_v = 0 en volteo y deslizamiento); sin el, GEO5 da 5.71; el resto: GEO5 inclina el empuje 32.5° sobre el plano virtual y la app 22.78° (mas componente vertical, que estabiliza, y menos horizontal), y la sobrecarga empuja 14.9 kN/m en GEO5, inclinada, y 17.5 en la app, horizontal; la app suma el agua del trasdos (13.5 kN/m) sin el agua de delante, que GEO5 equilibra con el mismo nivel a los dos lados. La app queda del lado seguro (ficha VE-EST-03) |
| D1 | cabezal | FS al deslizamiento | 2.083 | 3.090 | +48.4 % | DISCREPANCIA | GEO5 cuenta como estabilizante el peso de la sobrecarga sobre el talon (34.2 kN/m) y la app no (LS_v = 0 en volteo y deslizamiento); sin el, GEO5 da 2.85; el resto: GEO5 inclina el empuje 32.5° sobre el plano virtual y la app 22.78° (mas componente vertical, que estabiliza, y menos horizontal), y la sobrecarga empuja 14.9 kN/m en GEO5, inclinada, y 17.5 en la app, horizontal; la app suma el agua del trasdos (13.5 kN/m) sin el agua de delante, que GEO5 equilibra con el mismo nivel a los dos lados. La app queda del lado seguro (ficha VE-EST-03) |
| D1 | cabezal | Tension en la base (sigma = N/(B - 2e)) (kPa) | 91.57 | 92.54 | +1.1 % | coincide |  |
| D1 | cabezal | Empuje activo horizontal del suelo (sin la sobrecarga ni el agua; bajo el freatico, con el peso sumergido) (kN/m) | 86.77 | 80.59 | -7.1 % | difiere, se explica | el empuje TOTAL coincide (95.56 kN/m en GEO5 y 94.11 en la app, +1.5 %); GEO5 lo inclina 32.5° sobre el plano virtual vertical y la app delta = 22.78°, y eso cambia la componente horizontal |
| D1 | cabezal | B minima que cumple en GEO5 (FS >= 1.5), en pasos de 0.10 m de talon (m) | 4.730 | 2.630 | -44.4 % | coincide | la B de la app cumple en GEO5; en la app la B anterior de la grilla (4.63 m) no cumplia E1-LRFD.sis.s: la B la fija el marco LRFD (o el sismo), que GEO5 en factores de seguridad no repite |
| D1 | alero | FS al vuelco | 4.462 | 11.690 | +162.0 % | DISCREPANCIA | GEO5 cuenta como estabilizante el peso de la sobrecarga sobre el talon (62.5 kN/m) y la app no (LS_v = 0 en volteo y deslizamiento); sin el, GEO5 da 10.78; el resto: GEO5 inclina el empuje 32.5° sobre el plano virtual y la app 22.78° (mas componente vertical, que estabiliza, y menos horizontal), y la sobrecarga empuja 14.9 kN/m en GEO5, inclinada, y 17.5 en la app, horizontal; la app suma el agua del trasdos (13.5 kN/m) sin el agua de delante, que GEO5 equilibra con el mismo nivel a los dos lados. La app queda del lado seguro (ficha VE-EST-03) |
| D1 | alero | FS al deslizamiento | 3.770 | 5.290 | +40.3 % | DISCREPANCIA | GEO5 cuenta como estabilizante el peso de la sobrecarga sobre el talon (62.5 kN/m) y la app no (LS_v = 0 en volteo y deslizamiento); sin el, GEO5 da 4.85; el resto: GEO5 inclina el empuje 32.5° sobre el plano virtual y la app 22.78° (mas componente vertical, que estabiliza, y menos horizontal), y la sobrecarga empuja 14.9 kN/m en GEO5, inclinada, y 17.5 en la app, horizontal; la app suma el agua del trasdos (13.5 kN/m) sin el agua de delante, que GEO5 equilibra con el mismo nivel a los dos lados. La app queda del lado seguro (ficha VE-EST-03) |
| D1 | alero | Tension en la base (sigma = N/(B - 2e)) (kPa) | 116.04 | 118.33 | +2.0 % | coincide |  |
| D1 | alero | Empuje activo horizontal del suelo (sin la sobrecarga ni el agua; bajo el freatico, con el peso sumergido) (kN/m) | 86.77 | 80.59 | -7.1 % | difiere, se explica | el empuje TOTAL coincide (95.56 kN/m en GEO5 y 94.11 en la app, +1.5 %); GEO5 lo inclina 32.5° sobre el plano virtual vertical y la app delta = 22.78°, y eso cambia la componente horizontal |
| D1 | alero | B minima que cumple en GEO5 (FS >= 1.5), en pasos de 0.10 m de talon (m) | 6.330 | 2.030 | -67.9 % | coincide | la B de la app cumple en GEO5; en la app la B anterior de la grilla (6.23 m) no cumplia E3-LRFD.sis.s.alero.100: la B la fija el marco LRFD (o el sismo), que GEO5 en factores de seguridad no repite |

**Los FS, desarmados.** GEO5 lista las fuerzas que entran en su verificación; con ellas se separa lo que cambia el FS. El análisis [2] de cada archivo es el mismo muro con la sobrecarga sobre el talón con coeficiente 0, que es lo que la app hace en volteo y deslizamiento (`LS_v = 0`).

| Obra | Muro | FS vuelco app | GEO5 | GEO5 sin LS sobre el talón | FS desliz. app | GEO5 | GEO5 sin LS sobre el talón | Empuje total app / GEO5 (kN/m) | Inclinación app / GEO5 | Sobrecarga, empuje H app / GEO5 (kN/m) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1+100 | cabezal | 2.95 | 4.75 | 3.99 | 1.83 | 2.72 | 2.30 | 23.75 / 23.80 | 22.78° / 31.6° | 13.33 / 10.59 |
| 1+100 | alero | 4.90 | 7.52 | 6.22 | 2.99 | 4.29 | 3.53 | 23.82 / 24.06 | 22.78° / 31.6° | 12.73 / 10.84 |
| D1 | cabezal | 3.06 | 6.17 | 5.71 | 2.08 | 3.09 | 2.85 | 94.11 / 95.56 | 22.78° / 32.5° | 17.54 / 14.89 |
| D1 | alero | 4.46 | 11.69 | 10.78 | 3.77 | 5.29 | 4.85 | 94.11 / 95.56 | 22.78° / 32.5° | 17.54 / 14.89 |

Lo que se lee en la tabla:

- **La tensión en la base coincide** en los cuatro muros (±3 %) y el **empuje total también** (≤ 2 %): el suelo, la geometría y la cuña de la app son los de GEO5.
- **Los FS de GEO5 son mayores, y ninguno es menor que el de la app.** La mayor parte viene de tres decisiones de la app, todas del lado seguro: (1) no cuenta el peso de la sobrecarga sobre el talón en volteo y deslizamiento (AASHTO C11.5.6: la sobrecarga viva sobre el talón no estabiliza); (2) aplica el empuje sobre el plano virtual con delta = 22.78° (el de la cara del muro), donde GEO5 usa unos 32°, más componente vertical que estabiliza; y (3) lleva la sobrecarga como empuje horizontal uniforme K_A·q·h en toda la altura del plano, sin componente vertical. En D1 se suma (4): la app empuja con el agua del trasdós sin restar la de delante, que GEO5 anula con el mismo nivel a los dos lados.
- **La B mínima de GEO5 es menor que la de la app en los cuatro muros**: la B de la app cumple en GEO5. La diferencia es la esperada: GEO5 juzga el estado estático en ASD y la app fija B con LRFD y con sismo (lista de abajo). Ninguna corrida obliga a cambiar el cálculo; las decisiones (1) a (4) quedan en la ficha VE-EST-03.

**Lo que fija la zapata B en la app** (la B anterior de su grilla, rechazada):

- 1+100, cabezal: en la app la B anterior de la grilla (2.05 m) no cumplia E3-LRFD.est.s: la B la fija el marco LRFD (o el sismo), que GEO5 en factores de seguridad no repite.
- 1+100, alero: en la app la B anterior de la grilla (2.55 m) no cumplia E3-LRFD.est.s.alero.100: la B la fija el marco LRFD (o el sismo), que GEO5 en factores de seguridad no repite.
- D1, cabezal: en la app la B anterior de la grilla (4.63 m) no cumplia E1-LRFD.sis.s: la B la fija el marco LRFD (o el sismo), que GEO5 en factores de seguridad no repite.
- D1, alero: en la app la B anterior de la grilla (6.23 m) no cumplia E3-LRFD.sis.s.alero.100: la B la fija el marco LRFD (o el sismo), que GEO5 en factores de seguridad no repite.

GEO5 en factores de seguridad juzga el estado estático en ASD; la app decide con LRFD (y con sismo) y da los FS de ASD como información (`marco_estabilidad_cabezal` = «lrfd_rige_asd_informa»). Por eso la B mínima de GEO5 no tiene por qué igualar la de la app: lo que se juzga es que la B de la app **cumpla** en GEO5.

## 7. Fichas en `docs/decisiones_diferidas.md`

- **VE-EST-01** (cerrada, #52): el cortante del pórtico se suma con signo y coincide con SAP2000.
- **VE-EST-02** (cerrada, #56): la losa inferior sobre resortes de Winkler, y el armado con la envolvente de los dos apoyos.
- **VE-EST-03** (diferida): la estabilidad del cabezal en ASD queda por debajo de GEO5 (sobrecarga sobre el talón, inclinación del empuje, empuje de la sobrecarga y agua de delante). El análisis [3] de GEO5 con los supuestos de la app se hará después de la corrida definitiva.

## 8. Cómo se regenera

1. `python -m tests.apoyo.validacion_estructural --modelos` (si la app cambia: el test lo pide al ver otra huella).
2. `py -3.14 -m tests.apoyo.sap2000_portico` con SAP2000 24 instalado (se conecta a la instancia abierta o arranca una).
3. Llenar `corrida_geo5.json` con la corrida de GEO5 (sección 5).
4. `python -m tests.apoyo.validacion_estructural --escribir`.
