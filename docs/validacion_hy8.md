# Validación con HY-8: procedimiento y corrida del autor (T-11)

> **DOCUMENTO GENERADO — no se edita a mano.** Lo escribe `python -m tests.apoyo.validacion_externa --escribir` y `tests/test_t11_validacion_externa.py` lo regenera y lo compara. §1 a §5 dicen qué entradas de cada punto hay que cargar en HY-8, qué salida comparar y con qué tolerancia. §6 y §7 traen **la corrida que el autor hizo con HY-8 8.0.1.2 (build del 18 de febrero de 2025) el 2026-11-28**: las cifras de HY-8 son las que HY-8 imprimió (`tests/fixtures/corrida_hy8.py`), y la diferencia y el juicio los calcula este generador contra las cifras del programa del commit que lo regenera. §8 repite la comparación de la carga de control de salida, y la de la velocidad a la salida bajo control de entrada, con el criterio `metodo_control_salida` = `perfil_hy8` (fichas EA-03 y T11-04). Las entradas son las de la corrida del juego de la validación integral, que son **DATOS DE PRUEBA, NO DEL PROYECTO** (`tests/fixtures/juego_validacion_integral.py`).

## 1. Qué se valida y qué no

HY-8 es el programa de la FHWA para el análisis hidráulico de alcantarillas, que implementa los procedimientos del HDS-5. La comparación valida la **hidráulica del conducto** de cada punto dimensionado: la carga a la entrada con control de entrada, la carga con control de salida, cuál gobierna, HW/D, los tirantes normal y crítico, y la velocidad a la salida donde los dos programas la sacan del mismo modo (§5, regla 4). No valida nada de lo que HY-8 no calcula: la clasificación, el TR, la Fase 8, el cabezal, la protección, la Fase 10, ni las verificaciones V1 a V10 como veredictos.

## 2. Las convenciones del programa que hay que reproducir

- **Doble n (hoja de ruta §4.1).** El programa calcula la carga, los tirantes y el control con el n **máximo** del material (la estimación alta de la pérdida). En HY-8 cada barril se corre con el n que se le carga: la corrida que se compara con veredicto es la de **n máximo** (el «Tirante normal» de §4 está calculado con él). La velocidad de erosión del programa usa el n **mínimo** con su propio tirante (§5, regla 4): una segunda corrida de HY-8 con n mínimo es opcional e informativa. Con `metodo_control_salida` = `perfil_hy8` el programa saca la velocidad de salida bajo control de entrada del perfil del barril con los dos n, y la rama de n **máximo** es la que se compara con HY-8 (§8).
- **El TW es un tirante sobre el fondo de la salida**, no una cota: en HY-8 se carga como cota de agua constante del receptor = cota de salida + TW.
- **El cabezal es normal al eje del conducto** (alcance declarado): no se declara esviaje de la embocadura en HY-8; el esviaje del cruce ya está en la longitud del conducto.
- **Longitud.** El programa calcula la longitud por extremo (7.B) sobre el eje del barril; la proyección horizontal es más corta en 1 − 1/√(1 + S²) ≈ S²/2, que §3 da por punto (del orden de milésimas de por ciento). Cargar en HY-8 la estación de salida igual a la longitud y las dos cotas de fondo de la tabla.
- **Roadway Data.** HY-8 la exige: perfil de cota constante, **cota de la cresta = la rasante del punto** y **ancho = el de la plataforma** (§3); la longitud de la cresta es la del tramo de vía sobre el cauce, que no es dato del programa (cualquiera vale si no hay desborde). Con los caudales de diseño **no debe haber desborde** (en el programa V5 y V8 lo exigen); si HY-8 reporta caudal sobre la vía, la corrida no es comparable y se dice.

## 3. Entradas por punto (corrida del juego, `--alcance expediente`)

| Punto | Fam. | Sección | Material | n mín. / máx. | Embocadura (HDS-5 Tabla A.1) | ke | Barriles | Q (m³/s) | Longitud (m) y su diferencia con la horizontal | Pendiente (m/m) | Cota de fondo entrada / salida (msnm) | TW (m) y cota del receptor (msnm) | Roadway Data: cota de cresta (msnm) / ancho (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A-01 | A | Ø 0.90 m | Concreto reforzado | 0.01 / 0.013 | Chart 1, scale 1: Circular Concrete, Square edge w/headwall (`circular_concreto_square_edge_headwall`; K 0.0098, M 2.0, c 0.0398, Y 0.67, Forma 1) | 0.5 | 1 | 1.167 | 18.467 (0.0018%) | 0.0060 | 42.100 / 41.989 | 0.300 → 42.289 | 44.200 / 9.60 |
| A-02 | A | Ø 0.90 m | Concreto reforzado | 0.01 / 0.013 | Chart 1, scale 1: Circular Concrete, Square edge w/headwall (`circular_concreto_square_edge_headwall`; K 0.0098, M 2.0, c 0.0398, Y 0.67, Forma 1) | 0.5 | 1 | 0.480 | 18.176 (0.0032%) | 0.0080 | 39.850 / 39.705 | 0.300 → 40.005 | 42.000 / 9.60 |
| B-01 | B | Ø 0.90 m | Concreto reforzado | 0.01 / 0.013 | Chart 1, scale 1: Circular Concrete, Square edge w/headwall (`circular_concreto_square_edge_headwall`; K 0.0098, M 2.0, c 0.0398, Y 0.67, Forma 1) | 0.5 | 1 | 0.095 | 18.384 (0.0050%) | 0.0100 | 38.400 / 38.216 | 0.300 → 38.516 | 40.600 / 9.60 |
| C-01 | C | marco 1.20 × 0.90 m | Concreto reforzado | 0.012 / 0.015 | Chart 8, scale 1: Rect. Box Concrete, 30° to 75° wingwall flares (`cajon_concreto_aletas_30_75`; K 0.026, M 1.0, c 0.0347, Y 0.81, Forma 1) | 0.4 | 1 | 0.850 | 20.997 (0.0008%) | 0.0040 | 36.900 / 36.816 | 0.410 → 37.226 | 39.100 / 9.60 |

## 4. Salidas del programa que hay que comparar

Las cargas son alturas sobre el fondo de la entrada (HW), en metros. En HY-8, «headwater elevation» menos la cota de fondo de la entrada. HW/D es la carga entre la ALTURA interior del conducto: el D del tubo o la altura de la celda del marco. El tirante normal es el de **n máximo**.

| Punto | Altura D (m) | HW control de entrada (m) · HW/D | HW control de salida (m) · HW/D | HW que gobierna (m) · HW/D | Control | Tirante normal, n máx. (m) | Tirante crítico (m) | Velocidad a la salida (m/s) | Cómo sale la velocidad | ¿Lleva veredicto? | Régimen del barril |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A-01 | 0.900 | 1.042 · 1.158 | 0.993 · 1.104 | 1.042 · 1.158 | entrada | 0.627 | 0.640 | 3.040 | control de entrada: V_erosión = Q/A(y_n), con el tirante normal resuelto con n_mín (HDS-5 3.3.2 y HEC-14 3.2.2: la velocidad a tirante normal; `M3.resolver_manning`, desde VE-2), la estimación alta para V3 y el d50 de la regla de doble n. No es la velocidad de un perfil: HY-8 la saca del perfil supercrítico del barril. Con `perfil_hy8` el programa también la saca del perfil y se compara en §8 | no | parcialmente lleno |
| A-02 | 0.900 | 0.572 · 0.636 | 0.314 (envolvente: rige el perfil, H + y_salida − S·L; el perfil S1 no alcanza la entrada) · 0.349 | 0.572 · 0.636 | entrada | 0.336 | 0.403 | 2.681 | control de entrada: V_erosión = Q/A(y_n), con el tirante normal resuelto con n_mín (HDS-5 3.3.2 y HEC-14 3.2.2: la velocidad a tirante normal; `M3.resolver_manning`, desde VE-2), la estimación alta para V3 y el d50 de la regla de doble n. No es la velocidad de un perfil: HY-8 la saca del perfil supercrítico del barril. Con `perfil_hy8` el programa también la saca del perfil y se compara en §8 | no | parcialmente lleno |
| B-01 | 0.900 | 0.232 · 0.258 | 0.118 (envolvente: rige el perfil, H + y_salida − S·L; el perfil S1 no alcanza la entrada) · 0.132 | 0.232 · 0.258 | entrada | 0.140 | 0.175 | 1.809 | control de entrada: V_erosión = Q/A(y_n), con el tirante normal resuelto con n_mín (HDS-5 3.3.2 y HEC-14 3.2.2: la velocidad a tirante normal; `M3.resolver_manning`, desde VE-2), la estimación alta para V3 y el d50 de la regla de doble n. No es la velocidad de un perfil: HY-8 la saca del perfil supercrítico del barril. Con `perfil_hy8` el programa también la saca del perfil y se compara en §8 | no | parcialmente lleno |
| C-01 | 0.900 | 0.590 · 0.656 | 0.623 (remanso, perfil M2) · 0.692 | 0.623 · 0.692 | salida | 0.425 | 0.371 | 1.728 | control de salida: Q/A en la sección de salida con el tirante y_salida = 0.410 m (HDS-5 3.1.6; el perfil de la lámina arranca ahí), sin n: la misma magnitud que HY-8 da en la salida | sí | parcialmente lleno |

## 5. Tolerancia de la comparación: criterio del proyecto, NO normativo (aceptado por el dueño el 2026-11-13)

Ninguna norma fija estas cifras. Son un **criterio del proyecto**, propuesto por T-11 y aceptado por el dueño, coherente con la tolerancia de lectura del 3% con que se juzgan los ejemplos publicados del HDS-5 (`docs/validacion_hds5.md`). La diferencia se mide contra el programa (HY-8 / programa − 1), con dos decimales.

1. **Hasta 3%**: coincidencia. Entre 3% y 10%: diferencia que hay que **explicar** con su causa antes de darla por buena (la forma de la ecuación de control de entrada, la regla del HDS-5 núm. 3.3.3 para la carga de salida entre 0.75 D y 1.2 D, el perfil de la lámina, la entrada sumergida o no). **Más de 10%** —el ±10 % en carga que el HDS-5 declara para su propio procedimiento, pág. impresa 3.1, PDF 83—: **discrepancia** que se investiga y se reporta contra el programa con el caso.
2. La regla se aplica a **HW y a HW/D** (las dos columnas de §4).
3. Si el **tipo de control** (entrada o salida) de HY-8 no es el del programa, el punto va a **«explicar» sea cual sea el porcentaje**: las cargas salen de ecuaciones distintas.
4. La **velocidad de salida** se informa **sin veredicto** donde el programa no la saca del mismo modo que HY-8 (columna «¿Lleva veredicto?» de §4): bajo control de entrada, con el valor de archivo de `metodo_control_salida`, el programa da la estimación alta de la regla de doble n (el tirante normal de n mínimo) y HY-8 la del perfil del barril. Donde sí lleva veredicto (control de salida, sección de salida con el mismo tirante; y bajo control de entrada con `perfil_hy8`, la rama de n máximo del perfil, §8) se juzga con las bandas de la regla 1, por la misma razón que HW: lectura de T-11 sobre la decisión del dueño, que nombra HW y HW/D.
5. La **versión de HY-8** y la **fecha de la corrida** son campo obligatorio del encabezado de cada tabla de §6: sin ellas la tabla no vale.

## 6. El resultado de la corrida

Una tabla por punto. La columna HY-8 es la lectura de su «Culvert Summary Table» en la fila del caudal de diseño, impresa en pies y convertida a metros (0.01 ft = 3 mm; en metros HY-8 imprime ±5 mm); HW de HY-8 = «Headwater Elevation» − cota de fondo de la entrada. La diferencia y el juicio los calcula el generador (§5): si un número del programa cambia, este documento cambia con él, y la comparación vale para el commit cuyo sello lleve. Desborde: «Roadway Discharge» = 0 en los cuatro puntos hasta 1.3·Q; las cuatro corridas son comparables.

### A-01 — versión de HY-8: 8.0.1.2 (build del 18 de febrero de 2025) · fecha de la corrida: 2026-11-28 (obligatorios) · tipo de flujo: 5-S2n

| Magnitud | Programa | HY-8 | Diferencia (%) | Juicio (§5) |
|---|---|---|---|---|
| HW que gobierna (m) | 1.042 | 1.044 | +0.23 | coincide |
| HW/D que gobierna | 1.158 | 1.160 | +0.23 | coincide |
| Control | entrada | entrada | — | coincide |
| HW control de entrada (m) | 1.042 | 1.045 | +0.33 | coincide |
| HW control de salida (m) | 0.993 | 0.863 | -13.15 | discrepancia |
| Velocidad a la salida (m/s) — sin veredicto | 3.040 | 2.472 | -18.69 | sin veredicto (§5, regla 4) |
| Tirante normal, n máx. (m) | 0.627 | 0.625 | -0.36 | informativo |
| Tirante crítico (m) | 0.640 | 0.640 | +0.02 | informativo |

**A-01, HW control de salida (m).** Causa identificada: el tirante de salida h_o de HW = H + h_o − S·L. Con la envolvente (valor de archivo de `metodo_control_salida`) el programa calcula las dos cargas de salida y rige la mayor, la de la aproximación del HDS-5, h_o = max(TW, (d_c + D)/2) = (0.640 + 0.900)/2 = 0.770 m; HY-8 calcula el perfil del barril y su tirante de salida es el crítico, d_c = 0.640 m. La diferencia entre las dos, (D − d_c)/2 = 0.130 m, es la de las cargas, 0.131 m. Con HW/D = 1.10, entre 0.75 y 1.2, la fuente admite la aproximación con cautela: «If a more accurate headwater is necessary, backwater calculations (Section 3.5) should be used to check the result from the approximate method» (HDS-5 3.ª ed., núm. 3.3.3, pág. impresa 3.24, PDF 106; hoja de ruta §4.3, `NOR-HDS-05`). HY-8 hace ese cálculo. El programa queda del lado seguro (carga mayor) y esta carga no gobierna el punto: el control y la carga que gobierna coinciden. Con el criterio `metodo_control_salida` = `perfil_hy8` el programa usa el tirante del perfil y la carga coincide con la de HY-8 (§8).

### A-02 — versión de HY-8: 8.0.1.2 (build del 18 de febrero de 2025) · fecha de la corrida: 2026-11-28 (obligatorios) · tipo de flujo: 1-S2n

| Magnitud | Programa | HY-8 | Diferencia (%) | Juicio (§5) |
|---|---|---|---|---|
| HW que gobierna (m) | 0.572 | 0.582 | +1.70 | coincide |
| HW/D que gobierna | 0.636 | 0.646 | +1.70 | coincide |
| Control | entrada | entrada | — | coincide |
| HW control de entrada (m) | 0.572 | 0.579 | +1.24 | coincide |
| HW control de salida (m) | 0.314 | 0.314 | -0.03 | coincide |
| Velocidad a la salida (m/s) — sin veredicto | 2.681 | 2.167 | -19.16 | sin veredicto (§5, regla 4) |
| Tirante normal, n máx. (m) | 0.336 | 0.335 | -0.16 | informativo |
| Tirante crítico (m) | 0.403 | 0.402 | -0.20 | informativo |

### B-01 — versión de HY-8: 8.0.1.2 (build del 18 de febrero de 2025) · fecha de la corrida: 2026-11-28 (obligatorios) · tipo de flujo: 1-JS1t

| Magnitud | Programa | HY-8 | Diferencia (%) | Juicio (§5) |
|---|---|---|---|---|
| HW que gobierna (m) | 0.232 | 0.236 | +1.92 | coincide |
| HW/D que gobierna | 0.258 | 0.263 | +1.92 | coincide |
| Control | entrada | entrada | — | coincide |
| HW control de entrada (m) | 0.232 | 0.238 | +2.48 | coincide |
| HW control de salida (m) | 0.118 | 0.119 | +0.42 | coincide |
| Velocidad a la salida (m/s) — sin veredicto | 1.809 | 0.512 | -71.69 | sin veredicto (§5, regla 4) |
| Tirante normal, n máx. (m) | 0.140 | 0.140 | +0.07 | informativo |
| Tirante crítico (m) | 0.175 | 0.174 | -0.61 | informativo |

### C-01 — versión de HY-8: 8.0.1.2 (build del 18 de febrero de 2025) · fecha de la corrida: 2026-11-28 (obligatorios) · tipo de flujo: 3-M2t

| Magnitud | Programa | HY-8 | Diferencia (%) | Juicio (§5) |
|---|---|---|---|---|
| HW que gobierna (m) | 0.623 | 0.624 | +0.14 | coincide |
| HW/D que gobierna | 0.692 | 0.693 | +0.14 | coincide |
| Control | salida | salida | — | coincide |
| HW control de entrada (m) | 0.590 | 0.573 | -2.90 | coincide |
| HW control de salida (m) | 0.623 | 0.622 | -0.20 | coincide |
| Velocidad a la salida (m/s) | 1.728 | 1.728 | +0.03 | coincide |
| Tirante normal, n máx. (m) | 0.425 | 0.424 | -0.26 | informativo |
| Tirante crítico (m) | 0.371 | 0.372 | +0.18 | informativo |

## 7. Resumen

- **La carga que gobierna, su HW/D y el tipo de control**: 12 de 12 comparaciones coinciden.
- **Todas las magnitudes con veredicto**: coinciden 20; para explicar, 0; discrepancias, 1. Cada fila que no coincide lleva su causa debajo de su tabla.
- **Sin veredicto o no comparables**: las velocidades que el programa no saca del mismo modo que HY-8 con el valor de archivo (§5, regla 4; con el perfil se juzgan en §8) y la carga de control de salida donde el programa no la forma (§4).

## 8. Con el perfil en el barril (`metodo_control_salida` = `perfil_hy8`)

La misma corrida de §3 con el criterio `metodo_control_salida` [A] declarado en `perfil_hy8` (el valor de archivo es `envolvente`, el de §4 a §7: la mayor de la carga de salida de la aproximación y la del perfil, paso 4.3e). Con el perfil, la carga de control de salida es la del remanso por paso directo cuando alcanza la entrada (HDS-5 3.ª ed., pág. impresa 3.12) y, cuando no la alcanza —barril supercrítico, que la opción de perfiles de HY-8 calcula en control de entrada (núm. 3.5.3, pág. impresa 3.39)—, H + y_salida − S·L: la ecuación del paso 4.3 con el tirante de la frontera del perfil, max(TW, d_c), en lugar de h_o = max(TW, (d_c + D)/2). La diferencia y el juicio son los de §5, contra la carga con el perfil.

| Punto | HW control de salida con la envolvente (m) y método que rige | Con el perfil (m) | HY-8 (m) | Diferencia (%) | Juicio (§5) | Cómo sale con el perfil | HW que gobierna con la envolvente | Con el perfil | ¿Cambia lo que gobierna? | Sección con la envolvente / con el perfil |
|---|---|---|---|---|---|---|---|---|---|---|
| A-01 | 0.993 (rige la aproximación) | 0.863 | 0.863 | -0.07 | coincide | H + y_salida − S·L (el perfil S1 no alcanza la entrada) | 1.042 (entrada) | 1.042 (entrada) | no | Ø 0.90 m / Ø 0.90 m |
| A-02 | 0.314 (rige el perfil) | 0.314 | 0.314 | -0.03 | coincide | H + y_salida − S·L (el perfil S1 no alcanza la entrada) | 0.572 (entrada) | 0.572 (entrada) | no | Ø 0.90 m / Ø 0.90 m |
| B-01 | 0.118 (rige el perfil) | 0.118 | 0.119 | +0.42 | coincide | H + y_salida − S·L (el perfil S1 no alcanza la entrada) | 0.232 (entrada) | 0.232 (entrada) | no | Ø 0.90 m / Ø 0.90 m |
| C-01 | 0.623 (rige la aproximación) | 0.623 | 0.622 | -0.20 | coincide | remanso, perfil M2 | 0.623 (salida) | 0.623 (salida) | no | marco 1.20 × 0.90 m / marco 1.20 × 0.90 m |

Bajo control de **entrada**, con el perfil la velocidad a la salida sale también del perfil del barril, como en HY-8: la S2 arranca en el crítico justo aguas abajo de la boca (HDS-5 3.ª ed., núm. 3.1.3, pág. impresa 3.2) y baja por paso directo hasta la salida; vale el normal si lo alcanza antes y el TW si el resalto queda dentro del barril. La regla de doble n queda declarada: la rama de **n mínimo** es la de diseño (la que recibe la Fase 6 y juzga V3) y la de **n máximo**, la de registro y la que se compara con HY-8, corrido con n máximo (§2). El juicio es el de §5 contra la rama de n máximo.

| Punto | Tipo de flujo de HY-8 | n mín. / máx. | Velocidad con la aproximación, tirante normal de n mín. (m/s) | Con el perfil, n mín. (diseño) (m/s) | Con el perfil, n máx. (m/s) | HY-8 (m/s) | Diferencia (%) | Juicio (§5) | Cómo termina la lámina, n máx. (tirante a la salida, m) | Cómo termina, n mín. |
|---|---|---|---|---|---|---|---|---|---|---|
| A-01 | 5-S2n | 0.01 / 0.013 | 3.040 | 2.833 | 2.465 | 2.472 | +0.27 | coincide | la S2 llega a la salida sin alcanzar el normal (0.627) | la S2 llega a la salida sin alcanzar el normal |
| A-02 | 1-S2n | 0.01 / 0.013 | 2.681 | 2.426 | 2.170 | 2.167 | -0.13 | coincide | la S2 llega a la salida sin alcanzar el normal (0.341) | la S2 llega a la salida sin alcanzar el normal |
| B-01 | 1-JS1t | 0.01 / 0.013 | 1.809 | 0.512 | 0.512 | 0.512 | +0.06 | coincide | resalto dentro del barril: la salida va al TW (0.300) | resalto dentro del barril: la salida va al TW |

- **Carga de control de salida con el perfil**: coinciden 4 de 4 con HY-8 (§5, regla 1).
- **Velocidad a la salida bajo control de entrada con el perfil, n máximo**: coinciden 3 de 3 con HY-8 (§5, reglas 1 y 4). La de diseño (n mínimo) es la estimación alta de la regla de doble n y no se compara.
- **Lo que gobierna**: no cambia en ningún punto: la carga que gobierna y el control son los de §6.

