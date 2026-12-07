# Validación del pórtico 2D de la app contra un modelo 3D de cáscaras (SAP2000)

> **DOCUMENTO GENERADO — no se edita a mano.** Lo escribe `python -m tests.apoyo.validacion_portico_3d --escribir` y `tests/test_validacion_portico_3d.py` lo regenera y lo compara. Las cifras de la app salen de la corrida en proceso de cada obra con las entradas de la validación estructural (`tests/fixtures/validacion_estructural/obra_*`) y sus criterios; las del modelo 3D, de `tests/fixtures/validacion_portico_3d/corrida_sap2000_3d.json`, que escribe el conductor de SAP2000 por la OAPI (`tests/apoyo/sap2000_portico_3d.py`). La diferencia y el juicio los calcula este generador.

## 1. La pregunta

La crítica: «el pórtico se analiza en 2D». Es el método de AASHTO LRFD para el cajón de concreto: el comentario C4.6.2.10.2 dice que los cajones «are normally analyzed as two-dimensional frames» y que los anchos de franja equivalentes simplifican la respuesta tridimensional a la carga viva; con 2.0 ft o más de relleno la rueda se reparte a través del relleno (3.6.1.2.6, al que remiten C4.6.2.10.1 y 12.11.2.1), y 3.6.1.2.6a admite métodos más precisos. La app analiza un metro de marco con la carga viva repartida en el ancho w_w de 3.6.1.2.6b (un carril, m = 1.20, 12.11.2.1). La pregunta es **cuánto se aparta ese 2D de la respuesta 3D, y hacia qué lado**.

La respuesta se mide con un modelo de cáscaras del conducto entero en SAP2000, con la rueda repartida a través del relleno en las dos direcciones (cada rueda como su huella, 3.6.1.2.6a) en vez del ancho de franja, y se compara por sección de diseño: el M_u y el V_u del 3D por metro, en el nudo más cargado de la línea de la sección, frente a los del 2D de la app.

## 2. Las dos obras y el modelo 3D

| Obra | Sección | Canto | Relleno H hasta la rasante | Longitud del conducto | Esviaje | Plataforma | k bajo / k alto (MN/m³) | Cáscaras | Posiciones de la carga viva |
|---|---|---|---|---|---|---|---|---|---|
| 1+100 | 2.00 x 0.90 m, 1 celda(s) | 0.30 m | 1.200 m | 20.50 m | 0.0° | 13.20 m | 47.7 / 77.0 | 15656 | 604 |
| D1 | 4.00 x 3.25 m, 1 celda(s) | 0.40 m | 2.200 m | 34.97 m | 28.4° | 13.20 m | 47.7 / 77.0 | 14700 | 596 |

SAP2000 24.2.0 (OAPI, `tests/apoyo/sap2000_portico_3d.py`), corrida del 2026-12-07; elemento Shell-Thick (Mindlin). Unidades kN y m.

- **Geometría.** Las cuatro caras del marco son cáscaras gruesas (Mindlin: con la deformación por cortante, como el pórtico de la app sobre resortes) sobre los ejes del pórtico de la app (las losas a la altura de sus ejes, las paredes en los ejes de las paredes), a lo largo de toda la longitud del conducto que calcula la app (7.B). Los extremos quedan libres: el cabezal no se modela, y sin él el borde es más flexible (lado seguro). Malla de 0.10 m en 1+100 y de 0.20 m en D1, con una línea de nudos en cada sección de diseño de la app.
- **Material.** E_c = 2500 f'c^0.33 (ksi, C5.4.2.4-1) y ν = 0.2 (5.4.2.5), los del pórtico de la app sobre resortes.
- **Suelo.** Un resorte vertical por nudo de la losa inferior con su área tributaria, con el k bajo y el k alto de la app (Figura 14.1 del Manual de Suelos con el CBR del terreno natural y del reemplazo, `M8.apoyos_del_portico`); cada k es una corrida. El 3D no tiene reacción lineal: es la del k → 0, que en 3D repartiría la carga viva en todo el conducto y no es comparable con la del 2D.
- **Cargas permanentes.** Las de la app sobre resortes (`M8._casos_de_carga(winkler=True)`: DC con el peso de la losa inferior, EV, EH, LS, WA y, en D1, WA_ext con la subpresión), uniformes a lo largo del conducto (el relleno real baja hacia las bocas: lado seguro).
- **Carga viva.** Los ejes del camión (los dos de 32 kip a 14 ft, como la app; el de 8 kip no llega a la losa con el de 32 kip) y del tándem del HL-93, con el IM y el m de la app. Cada RUEDA es su huella, el neumático aumentado en LLDF·H en cada sentido (3.6.1.2.6a), con su presión; las huellas que se solapan se suman. La franja del 2D lleva además el término 0.06·D_i de la Eq. 3.6.1.2.6b-2: el 3D lo reemplaza por la rigidez de la losa, que reparte sola. La parte de una huella fuera de la losa no carga el conducto. El vehículo transita en el sentido de la vía (con el esviaje del cruce: en D1, 28.4° respecto del vano).
- **Posiciones.** Cada vehículo recorre la losa en el sentido del vano con el paso de la app (L/24) y TODO su recorrido (desde que la huella entra por un borde hasta que sale por el otro), más las dos posiciones con un borde de huella en cada sección de la losa superior (el salto del cortante); el mismo barrido se aplica al 2D de la app para aislar el efecto 3D. A lo largo del conducto, por grupos:
  - «centro» (1+100, D1): un vehiculo centrado en el conducto, con el esviaje real del cruce.
  - «escuadra» (D1): un vehiculo centrado, con el trafico paralelo al vano (sin esviaje, como el 2D).
  - «plataforma» (1+100): un vehiculo con su rueda exterior a 2.0 ft del borde de la plataforma mas cercano a un extremo (3.6.1.3.1).
  - «extremo» (1+100, D1): un vehiculo con su rueda mas cercana a 2.0 ft del extremo del conducto (hipotetico: fuera de la plataforma; C12.11.2.1 pide vigas de borde con menos de 2.0 ft de relleno cuando la rueda pasa a menos de 24 in del extremo).
  - «dos_carriles» (1+100, D1): dos vehiculos en carriles contiguos, centrados, con m = 1.00 (Tabla 3.6.1.1.2-1).
- **Combinaciones.** Las de la app (C12.11.2.1, Resistencia I), con la misma función de combinación (`M8._envolvente_de_la_combinacion`) aplicada nudo por nudo a lo largo de cada línea: cada caso permanente en ese nudo más la envolvente de la carga viva en ese nudo.

**La carga viva en las dos representaciones** (por vehículo; P es un eje):

| Obra | Vehículo | P (kN) | IM | m | 2D: w_w × l_w (m) | 2D: P_L (kPa) | 3D: huella por rueda (m) | 3D: presión por rueda (kPa) |
|---|---|---|---|---|---|---|---|---|
| 1+100 | camion | 142.3 | 25.2 % | 1.20 | 3.837 × 1.634 | 34.12 | 1.888 × 1.634 | 34.67 |
| 1+100 | tandem | 111.2 | 25.2 % | 1.20 | 3.837 × 2.853 | 30.53 | 1.888 × 1.634 | 27.08 |
| D1 | camion | 142.3 | 11.7 % | 1.20 | 5.107 × 2.784 | 13.42 | 3.038 × 2.784 | 11.28 |
| D1 | tandem | 111.2 | 11.7 % | 1.20 | 5.107 × 4.003 | 14.58 | 3.038 × 2.784 | 8.81 |

## 3. Comprobación del modelo 3D: las cargas permanentes

Las cargas permanentes son uniformes a lo largo del conducto: en su centro, lejos de los extremos, la cáscara trabaja como el pórtico en deformación plana y tiene que dar lo que el 2D de la app sobre el mismo k. La rigidez a flexión de la placa es la de la viga por 1/(1 − ν²) (+4 %), que sobre resortes mueve los esfuerzos unas décimas: tolerancia 2 % del mayor esfuerzo del caso (M en kN·m/m y V en kN/m en las 12 secciones), M y V **con signo**: la comprobación fija también el signo de las lecturas (V13 de las losas va al revés que el cortante de la app y se le cambia el signo; V23 de las paredes va igual).

**El sesgo de lectura del cortante.** La lectura promedia los dos elementos que tocan la línea de la sección, cada uno con su cortante (la cáscara gruesa lo da constante en el elemento, el de su centro). Donde la carga del miembro empieza o termina justo en la línea —el agua interior WA arranca en la cara interior de la pared y de la losa inferior, que son secciones de diseño— el diagrama de V se quiebra allí y el promedio se queda corto en |q|·Δ/4 (Δ, el lado del elemento cargado): con WA, 0.22 kN/m en 1+100, 1.59 kN/m en D1. La cota exacta de ese sesgo con las cargas de cada miembro es `sesgo_del_cortante`; la columna «sin el sesgo» la descuenta del |ΔV| (nunca del ΔM, que no lo tiene).

| Obra | k | Caso | Mayor esfuerzo del caso (2D) | Máx. diferencia 3D − 2D | Sin el sesgo de lectura | Relativa | Juicio |
|---|---|---|---|---|---|---|---|
| 1+100 | k bajo | DC | 14.30 | 0.071 | 0.027 | +0.2 % | coincide |
| 1+100 | k bajo | EH | 8.05 | 0.069 | 0.006 | +0.1 % | coincide |
| 1+100 | k bajo | EV | 26.85 | 0.170 | 0.170 | +0.6 % | coincide |
| 1+100 | k bajo | LS | 3.69 | 0.031 | 0.002 | +0.1 % | coincide |
| 1+100 | k bajo | WA | 2.78 | 0.197 | 0.007 | +0.3 % | coincide |
| 1+100 | k alto | DC | 14.22 | 0.071 | 0.027 | +0.2 % | coincide |
| 1+100 | k alto | EH | 8.06 | 0.069 | 0.006 | +0.1 % | coincide |
| 1+100 | k alto | EV | 26.85 | 0.172 | 0.172 | +0.6 % | coincide |
| 1+100 | k alto | LS | 3.69 | 0.031 | 0.002 | +0.1 % | coincide |
| 1+100 | k alto | WA | 2.78 | 0.197 | 0.008 | +0.3 % | coincide |
| D1 | k bajo | DC | 48.18 | 0.229 | 0.229 | +0.5 % | coincide |
| D1 | k bajo | EH | 64.81 | 0.255 | 0.073 | +0.1 % | coincide |
| D1 | k bajo | EV | 94.83 | 0.317 | 0.317 | +0.3 % | coincide |
| D1 | k bajo | LS | 8.31 | 0.026 | 0.012 | +0.2 % | coincide |
| D1 | k bajo | WA | 35.04 | 1.517 | 0.073 | +0.2 % | coincide |
| D1 | k bajo | WA_ext | 3.12 | 0.122 | 0.037 | +1.2 % | coincide |
| D1 | k alto | DC | 47.18 | 0.277 | 0.277 | +0.6 % | coincide |
| D1 | k alto | EH | 65.09 | 0.252 | 0.089 | +0.1 % | coincide |
| D1 | k alto | EV | 94.83 | 0.413 | 0.413 | +0.4 % | coincide |
| D1 | k alto | LS | 8.35 | 0.026 | 0.015 | +0.2 % | coincide |
| D1 | k alto | WA | 35.13 | 1.513 | 0.067 | +0.2 % | coincide |
| D1 | k alto | WA_ext | 3.13 | 0.123 | 0.038 | +1.2 % | coincide |

## 4. La carga viva sola: el ancho que el 3D reparte

La carga viva sin factorar (con IM y m), un vehículo centrado en el conducto (grupo «centro»), k bajo. «2D» es el pórtico de la app con el mismo barrido; «3D», el pico en la línea de la sección. «Ancho efectivo» es la integral del esfuerzo a lo largo del conducto, en el patrón que da el pico, entre el pico: el ancho de una franja que con el pico uniforme llevaría lo mismo que el 3D. Si el 3D y el 2D llevan el mismo total, 3D/2D ≈ w_w / ancho efectivo: el 2D reparte en w_w y el 3D en el ancho efectivo.

**1+100** (w_w = 3.837 m; la huella de una rueda mide 1.888 m a lo largo del conducto):

| Sección | Esfuerzo | 2D | 3D | 3D/2D | Ancho efectivo 3D (m) | 3D/2D con k alto |
|---|---|---|---|---|---|---|
| losa superior, celda 1, izquierda | M+ (kN·m/m) | 0.46 | 1.26 | 2.76 | — | 2.73 |
| losa superior, celda 1, izquierda | M− (kN·m/m) | -4.89 | -5.81 | 1.19 | 2.96 | 1.18 |
| losa superior, celda 1, izquierda | \|V\| (kN/m) | 32.66 | 36.15 | 1.11 | 3.70 | 1.11 |
| losa superior, celda 1, centro | M+ (kN·m/m) | 11.68 | 12.83 | 1.10 | 4.04 | 1.10 |
| losa superior, celda 1, centro | \|V\| (kN/m) | 9.01 | 10.31 | 1.14 | 3.04 | 1.14 |
| losa superior, celda 1, derecha | M+ (kN·m/m) | 0.46 | 1.27 | 2.76 | — | 2.74 |
| losa superior, celda 1, derecha | M− (kN·m/m) | -4.89 | -5.81 | 1.19 | 2.96 | 1.18 |
| losa superior, celda 1, derecha | \|V\| (kN/m) | 32.66 | 36.15 | 1.11 | 3.70 | 1.11 |
| losa inferior, celda 1, derecha | M− (kN·m/m) | -3.74 | -2.15 | 0.57 | 4.11 | 0.60 |
| losa inferior, celda 1, derecha | \|V\| (kN/m) | 30.21 | 13.53 | 0.45 | 9.03 | 0.49 |
| losa inferior, celda 1, centro | M+ (kN·m/m) | 11.06 | 4.97 | 0.45 | 8.87 | 0.49 |
| losa inferior, celda 1, centro | \|V\| (kN/m) | 4.02 | 1.39 | 0.34 | 12.59 | 0.33 |
| losa inferior, celda 1, izquierda | M− (kN·m/m) | -3.74 | -2.15 | 0.57 | 4.11 | 0.60 |
| losa inferior, celda 1, izquierda | \|V\| (kN/m) | 30.21 | 13.53 | 0.45 | 9.03 | 0.49 |
| pared 0, superior | M− (kN·m/m) | -8.86 | -9.14 | 1.03 | 4.11 | 1.03 |
| pared 0, superior | \|V\| (kN/m) | 1.95 | 6.84 | 3.51 | 0.55 | 3.22 |
| pared 0, centro | M− (kN·m/m) | -8.75 | -6.29 | 0.72 | 5.77 | 0.74 |
| pared 0, centro | \|V\| (kN/m) | 1.95 | 6.49 | 3.33 | 0.51 | 3.05 |
| pared 0, inferior | M− (kN·m/m) | -8.67 | -4.39 | 0.51 | 6.83 | 0.53 |
| pared 0, inferior | \|V\| (kN/m) | 1.95 | 6.62 | 3.39 | 0.50 | 3.11 |
| pared 1, superior | M− (kN·m/m) | -8.86 | -9.14 | 1.03 | 4.11 | 1.03 |
| pared 1, superior | \|V\| (kN/m) | 1.95 | 6.84 | 3.51 | 0.55 | 3.22 |
| pared 1, centro | M− (kN·m/m) | -8.75 | -6.29 | 0.72 | 5.77 | 0.74 |
| pared 1, centro | \|V\| (kN/m) | 1.95 | 6.49 | 3.33 | 0.51 | 3.05 |
| pared 1, inferior | M− (kN·m/m) | -8.67 | -4.39 | 0.51 | 6.83 | 0.53 |
| pared 1, inferior | \|V\| (kN/m) | 1.95 | 6.62 | 3.39 | 0.50 | 3.11 |

**D1** (w_w = 5.107 m; la huella de una rueda mide 3.038 m a lo largo del conducto):

| Sección | Esfuerzo | 2D | 3D | 3D/2D | Ancho efectivo 3D (m) | 3D/2D con k alto |
|---|---|---|---|---|---|---|
| losa superior, celda 1, izquierda | M− (kN·m/m) | -7.58 | -10.18 | 1.34 | 4.36 | 1.32 |
| losa superior, celda 1, izquierda | \|V\| (kN/m) | 29.16 | 39.66 | 1.36 | 3.96 | 1.36 |
| losa superior, celda 1, centro | M+ (kN·m/m) | 21.82 | 21.99 | 1.01 | 5.74 | 1.01 |
| losa superior, celda 1, centro | \|V\| (kN/m) | 7.53 | 7.93 | 1.05 | 3.60 | 1.05 |
| losa superior, celda 1, derecha | M− (kN·m/m) | -7.58 | -10.18 | 1.34 | 4.36 | 1.32 |
| losa superior, celda 1, derecha | \|V\| (kN/m) | 29.16 | 39.66 | 1.36 | 3.96 | 1.36 |
| losa inferior, celda 1, derecha | M+ (kN·m/m) | 0.00 | 1.07 | — | — | — |
| losa inferior, celda 1, derecha | M− (kN·m/m) | -4.78 | -1.49 | 0.31 | 11.37 | 0.34 |
| losa inferior, celda 1, derecha | \|V\| (kN/m) | 27.40 | 7.58 | 0.28 | 19.11 | 0.30 |
| losa inferior, celda 1, centro | M+ (kN·m/m) | 17.73 | 5.22 | 0.29 | 17.01 | 0.31 |
| losa inferior, celda 1, centro | \|V\| (kN/m) | 3.36 | 0.86 | 0.26 | — | 0.22 |
| losa inferior, celda 1, izquierda | M+ (kN·m/m) | 0.00 | 1.07 | — | — | — |
| losa inferior, celda 1, izquierda | M− (kN·m/m) | -4.78 | -1.49 | 0.31 | 11.37 | 0.34 |
| losa inferior, celda 1, izquierda | \|V\| (kN/m) | 27.40 | 7.58 | 0.28 | 19.11 | 0.30 |
| pared 0, superior | M− (kN·m/m) | -13.07 | -14.34 | 1.10 | 5.01 | 1.09 |
| pared 0, superior | \|V\| (kN/m) | 1.20 | 4.84 | 4.03 | 1.42 | 3.54 |
| pared 0, centro | M− (kN·m/m) | -11.71 | -5.94 | 0.51 | 10.32 | 0.52 |
| pared 0, centro | \|V\| (kN/m) | 1.20 | 3.19 | 2.66 | 2.12 | 2.33 |
| pared 0, inferior | M− (kN·m/m) | -10.36 | -2.87 | 0.28 | 17.11 | 0.29 |
| pared 0, inferior | \|V\| (kN/m) | 1.20 | 3.37 | 2.81 | 2.00 | 2.46 |
| pared 1, superior | M− (kN·m/m) | -13.07 | -14.34 | 1.10 | 5.01 | 1.09 |
| pared 1, superior | \|V\| (kN/m) | 1.20 | 4.84 | 4.03 | 1.42 | 3.54 |
| pared 1, centro | M− (kN·m/m) | -11.71 | -5.94 | 0.51 | 10.32 | 0.52 |
| pared 1, centro | \|V\| (kN/m) | 1.20 | 3.19 | 2.66 | 2.12 | 2.33 |
| pared 1, inferior | M− (kN·m/m) | -10.36 | -2.87 | 0.28 | 17.11 | 0.29 |
| pared 1, inferior | \|V\| (kN/m) | 1.20 | 3.37 | 2.81 | 2.00 | 2.46 |

**Por grupo de posiciones** (k bajo; el pico de la carga viva de cada grupo entre el del grupo «centro»):

| Obra | Sección | Esfuerzo | centro | escuadra | plataforma | extremo | dos_carriles |
|---|---|---|---|---|---|---|---|
| 1+100 | losa superior, celda 1, izquierda | M+ | 1.26 | — | 1.00 | 1.65 | 1.32 |
| 1+100 | losa superior, celda 1, izquierda | M− | 5.81 | — | 1.00 | 1.22 | 1.13 |
| 1+100 | losa superior, celda 1, izquierda | \|V\| | 36.15 | — | 1.00 | 1.03 | 1.19 |
| 1+100 | losa superior, celda 1, centro | M+ | 12.83 | — | 1.00 | 1.12 | 1.16 |
| 1+100 | losa superior, celda 1, centro | \|V\| | 10.31 | — | 1.00 | 1.06 | 1.28 |
| 1+100 | losa superior, celda 1, derecha | M+ | 1.27 | — | 1.00 | 1.65 | 1.32 |
| 1+100 | losa superior, celda 1, derecha | M− | 5.81 | — | 1.00 | 1.22 | 1.13 |
| 1+100 | losa superior, celda 1, derecha | \|V\| | 36.15 | — | 1.00 | 1.03 | 1.19 |
| 1+100 | losa inferior, celda 1, derecha | M− | 2.15 | — | 1.01 | 2.43 | 1.43 |
| 1+100 | losa inferior, celda 1, derecha | \|V\| | 13.53 | — | 1.02 | 2.36 | 1.51 |
| 1+100 | losa inferior, celda 1, centro | M+ | 4.97 | — | 1.02 | 2.12 | 1.50 |
| 1+100 | losa inferior, celda 1, centro | \|V\| | 1.39 | — | 1.17 | 1.13 | 1.68 |
| 1+100 | losa inferior, celda 1, izquierda | M− | 2.15 | — | 1.01 | 2.43 | 1.43 |
| 1+100 | losa inferior, celda 1, izquierda | \|V\| | 13.53 | — | 1.02 | 2.36 | 1.51 |
| 1+100 | pared 0, superior | M− | 9.14 | — | 1.00 | 1.14 | 1.15 |
| 1+100 | pared 0, superior | \|V\| | 6.84 | — | 0.99 | 1.15 | 0.98 |
| 1+100 | pared 0, centro | M− | 6.29 | — | 1.01 | 1.49 | 1.26 |
| 1+100 | pared 0, centro | \|V\| | 6.49 | — | 0.99 | 0.91 | 0.98 |
| 1+100 | pared 0, inferior | M− | 4.39 | — | 1.02 | 2.03 | 1.43 |
| 1+100 | pared 0, inferior | \|V\| | 6.62 | — | 0.99 | 1.44 | 0.96 |
| 1+100 | pared 1, superior | M− | 9.14 | — | 1.00 | 1.14 | 1.15 |
| 1+100 | pared 1, superior | \|V\| | 6.84 | — | 0.99 | 1.15 | 0.98 |
| 1+100 | pared 1, centro | M− | 6.29 | — | 1.01 | 1.49 | 1.26 |
| 1+100 | pared 1, centro | \|V\| | 6.49 | — | 0.99 | 0.91 | 0.98 |
| 1+100 | pared 1, inferior | M− | 4.39 | — | 1.02 | 2.03 | 1.43 |
| 1+100 | pared 1, inferior | \|V\| | 6.62 | — | 0.99 | 1.44 | 0.96 |
| D1 | losa superior, celda 1, izquierda | M− | 10.18 | 1.03 | — | 1.18 | 1.16 |
| D1 | losa superior, celda 1, izquierda | \|V\| | 39.66 | 1.00 | — | 0.98 | 0.96 |
| D1 | losa superior, celda 1, centro | M+ | 21.99 | 1.01 | — | 1.22 | 1.15 |
| D1 | losa superior, celda 1, centro | \|V\| | 7.93 | 1.08 | — | 1.12 | 1.09 |
| D1 | losa superior, celda 1, derecha | M− | 10.18 | 1.03 | — | 1.27 | 1.16 |
| D1 | losa superior, celda 1, derecha | \|V\| | 39.66 | 1.00 | — | 1.02 | 0.96 |
| D1 | losa inferior, celda 1, derecha | M+ | 1.07 | 1.06 | — | 1.62 | 1.61 |
| D1 | losa inferior, celda 1, derecha | M− | 1.49 | 1.00 | — | 3.21 | 1.45 |
| D1 | losa inferior, celda 1, derecha | \|V\| | 7.58 | 1.01 | — | 3.04 | 1.63 |
| D1 | losa inferior, celda 1, centro | M+ | 5.22 | 1.03 | — | 2.41 | 1.59 |
| D1 | losa inferior, celda 1, izquierda | M+ | 1.07 | 1.06 | — | 1.45 | 1.61 |
| D1 | losa inferior, celda 1, izquierda | M− | 1.49 | 1.00 | — | 3.03 | 1.45 |
| D1 | losa inferior, celda 1, izquierda | \|V\| | 7.58 | 1.01 | — | 3.05 | 1.63 |
| D1 | pared 0, superior | M− | 14.34 | 1.01 | — | 1.15 | 1.16 |
| D1 | pared 0, superior | \|V\| | 4.84 | 1.02 | — | 1.60 | 0.95 |
| D1 | pared 0, centro | M− | 5.94 | 1.02 | — | 1.79 | 1.45 |
| D1 | pared 0, centro | \|V\| | 3.19 | 1.02 | — | 1.15 | 1.22 |
| D1 | pared 0, inferior | M− | 2.87 | 1.01 | — | 2.85 | 1.55 |
| D1 | pared 0, inferior | \|V\| | 3.37 | 1.02 | — | 2.72 | 1.22 |
| D1 | pared 1, superior | M− | 14.34 | 1.01 | — | 1.24 | 1.16 |
| D1 | pared 1, superior | \|V\| | 4.84 | 1.02 | — | 1.61 | 0.95 |
| D1 | pared 1, centro | M− | 5.94 | 1.02 | — | 1.79 | 1.45 |
| D1 | pared 1, centro | \|V\| | 3.19 | 1.02 | — | 1.22 | 1.22 |
| D1 | pared 1, inferior | M− | 2.87 | 1.01 | — | 2.94 | 1.55 |
| D1 | pared 1, inferior | \|V\| | 3.37 | 1.02 | — | 2.82 | 1.22 |

## 5. Esfuerzos de diseño (Resistencia I) por metro: el 3D frente a lo que la app diseña

«App» es lo que la app diseña hoy: la envolvente de Resistencia I sobre sus apoyos ('reaccion_suelo_portico' = envolvente: la reacción lineal y los resortes del k bajo y del k alto) con sus posiciones de la carga viva. «2D barrido» es ese mismo 2D con el barrido del 3D. «3D» es la envolvente del k bajo y del k alto con la carga viva de los grupos que la obra permite (centro, plataforma): «pico», en el nudo más cargado de la línea; «franja», el promedio en 1 m alrededor del pico. «Resistencia»: M_r de la cara (φM_n del acero adoptado) o V_r (φV_c). Juicio: hasta 3 % «coincide»; más allá, el 3D por debajo deja el 2D «del lado seguro» y por encima («3D MAYOR») pide su causa. En V_u el juicio y la diferencia toman el 3D MÁS la cota de su sesgo de lectura («Sesgo»: el de las cargas permanentes de la sección 3 y, en la losa superior, el de la carga viva, q_máx·Δ/4 con la mayor presión de una huella, todos con los factores de Resistencia I que más lo agrandan): el 3D real queda entre «3D pico» y «3D pico» + «Sesgo», y el juicio toma el extremo desfavorable para el 2D.

### 5.1 1+100

| Sección | Cara | | App | 2D barrido | 3D pico | 3D franja | Sesgo | Dif. | Juicio | Resistencia | (3D + sesgo) / resistencia | Causa |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| losa superior, celda 1, izquierda | exterior | M_u (kN·m/m) | 16.40 | 16.40 | 18.03 | 17.90 | — | +10.0 % | 3D MAYOR | 37.33 | 0.48 | reparto 3D: junto a la pared la losa lleva la rueda en un ancho menor que w_w (seccion 4) |
| losa superior, celda 1, izquierda | — | V_u (kN/m) | 107.24 | 107.37 | 113.58 | 112.53 | 4.44 | +10.1 % | 3D MAYOR | 191.65 | 0.62 | reparto 3D: junto a la pared la losa lleva la rueda en un ancho menor que w_w (seccion 4) |
| losa superior, celda 1, centro | interior | M_u (kN·m/m) | 39.24 | 39.24 | 41.35 | 41.03 | — | +5.4 % | 3D MAYOR | 55.62 | 0.74 | reparto 3D: el centro de la luz lleva algo mas que la franja w_w (seccion 4) |
| losa superior, celda 1, centro | — | V_u (kN/m) | 15.16 | 16.55 | 18.94 | 18.34 | 4.15 | +52.3 % | 3D MAYOR | 190.38 | 0.12 | cortante del centro de la luz, casi nulo: lo pone la rueda junto al centro, que el 3D reparte menos; V_u muy por debajo de V_r |
| losa superior, celda 1, derecha | exterior | M_u (kN·m/m) | 16.40 | 16.40 | 18.03 | 17.90 | — | +10.0 % | 3D MAYOR | 37.33 | 0.48 | reparto 3D: junto a la pared la losa lleva la rueda en un ancho menor que w_w (seccion 4) |
| losa superior, celda 1, derecha | — | V_u (kN/m) | 107.24 | 107.37 | 113.58 | 112.53 | 4.44 | +10.1 % | 3D MAYOR | 191.65 | 0.62 | reparto 3D: junto a la pared la losa lleva la rueda en un ancho menor que w_w (seccion 4) |
| losa inferior, celda 1, derecha | exterior | M_u (kN·m/m) | 16.54 | 16.54 | 13.42 | 12.70 | — | -18.9 % | 2D del lado seguro | 35.86 | 0.37 |  |
| losa inferior, celda 1, derecha | — | V_u (kN/m) | 113.12 | 113.12 | 82.93 | 82.84 | 0.28 | -26.4 % | 2D del lado seguro | 184.10 | 0.45 |  |
| losa inferior, celda 1, centro | interior | M_u (kN·m/m) | 40.86 | 40.86 | 29.08 | 29.04 | — | -28.8 % | 2D del lado seguro | 55.62 | 0.52 |  |
| losa inferior, celda 1, centro | — | V_u (kN/m) | 7.49 | 7.50 | 3.04 | 2.99 | 0.00 | -59.4 % | 2D del lado seguro | 190.38 | 0.02 |  |
| losa inferior, celda 1, izquierda | exterior | M_u (kN·m/m) | 16.54 | 16.54 | 13.42 | 12.70 | — | -18.9 % | 2D del lado seguro | 35.86 | 0.37 |  |
| losa inferior, celda 1, izquierda | — | V_u (kN/m) | 113.12 | 113.12 | 82.93 | 82.84 | 0.28 | -26.4 % | 2D del lado seguro | 184.10 | 0.45 |  |
| pared 0, superior | exterior | M_u (kN·m/m) | 29.67 | 29.70 | 30.18 | 29.99 | — | +1.7 % | coincide | 44.68 | 0.68 |  |
| pared 0, superior | — | V_u (kN/m) | 18.47 | 18.47 | 26.95 | 26.77 | 0.14 | +46.7 % | 3D MAYOR | 191.14 | 0.14 | cortante de la pared: la rueda entra a la pared concentrada bajo ella; en 2D, con la carga simetrica, casi no la corta. V_u bajo frente a V_r |
| pared 0, centro | exterior | M_u (kN·m/m) | 29.78 | 29.78 | 25.13 | 25.02 | — | -15.6 % | 2D del lado seguro | 44.68 | 0.56 |  |
| pared 0, centro | — | V_u (kN/m) | 4.03 | 4.61 | 9.99 | 9.80 | 0.02 | +148.1 % | 3D MAYOR | 191.14 | 0.05 | cortante de la pared: la rueda entra a la pared concentrada bajo ella; en 2D, con la carga simetrica, casi no la corta. V_u bajo frente a V_r |
| pared 0, inferior | exterior | M_u (kN·m/m) | 32.01 | 32.01 | 23.74 | 23.69 | — | -25.8 % | 2D del lado seguro | 44.68 | 0.53 |  |
| pared 0, inferior | — | V_u (kN/m) | 22.41 | 22.98 | 28.89 | 26.58 | 0.25 | +30.1 % | 3D MAYOR | 191.14 | 0.15 | cortante de la pared: la rueda entra a la pared concentrada bajo ella; en 2D, con la carga simetrica, casi no la corta. V_u bajo frente a V_r |
| pared 1, superior | exterior | M_u (kN·m/m) | 29.67 | 29.70 | 30.18 | 29.99 | — | +1.7 % | coincide | 44.68 | 0.68 |  |
| pared 1, superior | — | V_u (kN/m) | 18.47 | 18.47 | 26.95 | 26.77 | 0.14 | +46.7 % | 3D MAYOR | 191.14 | 0.14 | cortante de la pared: la rueda entra a la pared concentrada bajo ella; en 2D, con la carga simetrica, casi no la corta. V_u bajo frente a V_r |
| pared 1, centro | exterior | M_u (kN·m/m) | 29.78 | 29.78 | 25.13 | 25.02 | — | -15.6 % | 2D del lado seguro | 44.68 | 0.56 |  |
| pared 1, centro | — | V_u (kN/m) | 4.03 | 4.61 | 9.99 | 9.80 | 0.02 | +148.1 % | 3D MAYOR | 191.14 | 0.05 | cortante de la pared: la rueda entra a la pared concentrada bajo ella; en 2D, con la carga simetrica, casi no la corta. V_u bajo frente a V_r |
| pared 1, inferior | exterior | M_u (kN·m/m) | 32.01 | 32.01 | 23.74 | 23.69 | — | -25.8 % | 2D del lado seguro | 44.68 | 0.53 |  |
| pared 1, inferior | — | V_u (kN/m) | 22.41 | 22.98 | 28.89 | 26.58 | 0.25 | +30.1 % | 3D MAYOR | 191.14 | 0.15 | cortante de la pared: la rueda entra a la pared concentrada bajo ella; en 2D, con la carga simetrica, casi no la corta. V_u bajo frente a V_r |

**Con el mismo apoyo** (el efecto 3D aislado: el 2D de la app y el 3D sobre el mismo k, con el mismo barrido, grupo «centro»):

| Sección | Cara | | 2D k bajo | 3D k bajo | Dif. | 2D k alto | 3D k alto | Dif. |
|---|---|---|---|---|---|---|---|---|
| losa superior, celda 1, izquierda | exterior | M_u | 16.36 | 18.03 | +10.2 % | 16.40 | 17.96 | +9.5 % |
| losa superior, celda 1, izquierda | — | V_u | 107.35 | 113.47 | +5.7 % | 107.35 | 113.56 | +5.8 % |
| losa superior, celda 1, centro | interior | M_u | 39.18 | 41.33 | +5.5 % | 39.14 | 41.35 | +5.7 % |
| losa superior, celda 1, centro | — | V_u | 16.55 | 18.94 | +14.4 % | 16.55 | 18.87 | +14.0 % |
| losa superior, celda 1, derecha | exterior | M_u | 16.36 | 18.03 | +10.2 % | 16.40 | 17.96 | +9.5 % |
| losa superior, celda 1, derecha | — | V_u | 107.35 | 113.47 | +5.7 % | 107.35 | 113.56 | +5.8 % |
| losa inferior, celda 1, derecha | exterior | M_u | 15.86 | 12.94 | -18.4 % | 15.53 | 12.88 | -17.1 % |
| losa inferior, celda 1, derecha | — | V_u | 112.01 | 81.03 | -27.7 % | 111.35 | 82.67 | -25.8 % |
| losa inferior, celda 1, centro | interior | M_u | 39.91 | 28.73 | -28.0 % | 39.28 | 29.00 | -26.2 % |
| losa inferior, celda 1, centro | — | V_u | 7.38 | 2.55 | -65.5 % | 7.35 | 2.42 | -67.1 % |
| losa inferior, celda 1, izquierda | exterior | M_u | 15.86 | 12.94 | -18.4 % | 15.53 | 12.88 | -17.1 % |
| losa inferior, celda 1, izquierda | — | V_u | 112.01 | 81.03 | -27.7 % | 111.35 | 82.67 | -25.8 % |
| pared 0, superior | exterior | M_u | 29.66 | 30.15 | +1.7 % | 29.65 | 30.18 | +1.8 % |
| pared 0, superior | — | V_u | 18.15 | 26.95 | +48.5 % | 18.47 | 26.59 | +44.0 % |
| pared 0, centro | exterior | M_u | 29.45 | 24.93 | -15.4 % | 29.27 | 25.10 | -14.3 % |
| pared 0, centro | — | V_u | 4.08 | 9.99 | +144.9 % | 3.86 | 9.64 | +149.8 % |
| pared 0, inferior | exterior | M_u | 31.34 | 23.50 | -25.0 % | 31.00 | 23.70 | -23.6 % |
| pared 0, inferior | — | V_u | 22.46 | 24.29 | +8.1 % | 22.26 | 24.12 | +8.4 % |
| pared 1, superior | exterior | M_u | 29.66 | 30.15 | +1.7 % | 29.65 | 30.18 | +1.8 % |
| pared 1, superior | — | V_u | 18.15 | 26.95 | +48.5 % | 18.47 | 26.59 | +44.0 % |
| pared 1, centro | exterior | M_u | 29.45 | 24.93 | -15.4 % | 29.27 | 25.10 | -14.3 % |
| pared 1, centro | — | V_u | 4.08 | 9.99 | +144.9 % | 3.86 | 9.64 | +149.8 % |
| pared 1, inferior | exterior | M_u | 31.34 | 23.50 | -25.0 % | 31.00 | 23.70 | -23.6 % |
| pared 1, inferior | — | V_u | 22.46 | 24.29 | +8.1 % | 22.26 | 24.12 | +8.4 % |

### 5.2 D1

| Sección | Cara | | App | 2D barrido | 3D pico | 3D franja | Sesgo | Dif. | Juicio | Resistencia | (3D + sesgo) / resistencia | Causa |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| losa superior, celda 1, izquierda | exterior | M_u (kN·m/m) | 78.85 | 78.85 | 83.07 | 82.87 | — | +5.4 % | 3D MAYOR | 106.18 | 0.78 | reparto 3D: junto a la pared la losa lleva la rueda en un ancho menor que w_w (seccion 4) |
| losa superior, celda 1, izquierda | — | V_u (kN/m) | 212.75 | 212.75 | 232.11 | 230.04 | 3.24 | +10.6 % | 3D MAYOR | 272.57 | 0.86 | reparto 3D: junto a la pared la losa lleva la rueda en un ancho menor que w_w (seccion 4) |
| losa superior, celda 1, centro | interior | M_u (kN·m/m) | 166.08 | 166.08 | 164.15 | 163.63 | — | -1.2 % | coincide | 192.48 | 0.85 |  |
| losa superior, celda 1, centro | — | V_u (kN/m) | 13.64 | 13.84 | 14.58 | 14.14 | 3.24 | +30.6 % | 3D MAYOR | 266.92 | 0.07 | cortante del centro de la luz, casi nulo: lo pone la rueda junto al centro, que el 3D reparte menos; V_u muy por debajo de V_r |
| losa superior, celda 1, derecha | exterior | M_u (kN·m/m) | 78.85 | 78.85 | 83.07 | 82.87 | — | +5.4 % | 3D MAYOR | 106.18 | 0.78 | reparto 3D: junto a la pared la losa lleva la rueda en un ancho menor que w_w (seccion 4) |
| losa superior, celda 1, derecha | — | V_u (kN/m) | 212.75 | 212.75 | 232.11 | 230.04 | 3.24 | +10.6 % | 3D MAYOR | 272.57 | 0.86 | reparto 3D: junto a la pared la losa lleva la rueda en un ancho menor que w_w (seccion 4) |
| losa inferior, celda 1, derecha | exterior | M_u (kN·m/m) | 93.06 | 93.11 | 78.06 | 76.13 | — | -16.1 % | 2D del lado seguro | 123.41 | 0.63 |  |
| losa inferior, celda 1, derecha | — | V_u (kN/m) | 252.43 | 252.72 | 208.76 | 203.55 | 1.59 | -16.7 % | 2D del lado seguro | 264.01 | 0.80 |  |
| losa inferior, celda 1, centro | interior | M_u (kN·m/m) | 176.97 | 176.97 | 130.37 | 130.35 | — | -26.3 % | 2D del lado seguro | 192.48 | 0.68 |  |
| losa inferior, celda 1, centro | — | V_u (kN/m) | 6.45 | 6.45 | 1.58 | 1.58 | 0.00 | -75.5 % | 2D del lado seguro | 266.92 | 0.01 |  |
| losa inferior, celda 1, izquierda | exterior | M_u (kN·m/m) | 93.06 | 93.11 | 78.06 | 76.13 | — | -16.1 % | 2D del lado seguro | 123.41 | 0.63 |  |
| losa inferior, celda 1, izquierda | — | V_u (kN/m) | 252.43 | 252.72 | 208.76 | 203.55 | 1.59 | -16.7 % | 2D del lado seguro | 264.01 | 0.80 |  |
| pared 0, superior | exterior | M_u (kN·m/m) | 104.32 | 104.32 | 106.29 | 106.00 | — | +1.9 % | coincide | 126.94 | 0.84 |  |
| pared 0, superior | — | V_u (kN/m) | 88.19 | 88.19 | 94.57 | 94.43 | 0.15 | +7.4 % | 3D MAYOR | 271.55 | 0.35 | cortante de la pared: la rueda entra a la pared concentrada bajo ella; en 2D, con la carga simetrica, casi no la corta. V_u bajo frente a V_r |
| pared 0, centro | interior | M_u (kN·m/m) | 24.02 | 24.02 | 25.40 | 24.53 | — | +5.7 % | 3D MAYOR | 64.18 | 0.40 | momento interior de la pared, pequeño: la rueda concentrada flexiona la pared bajo ella |
| pared 0, centro | exterior | M_u (kN·m/m) | 83.47 | 83.48 | 67.43 | 67.38 | — | -19.2 % | 2D del lado seguro | 126.94 | 0.53 |  |
| pared 0, centro | — | V_u (kN/m) | 8.82 | 8.82 | 9.11 | 9.06 | 0.07 | +4.1 % | 3D MAYOR | 274.59 | 0.03 | cortante de la pared: la rueda entra a la pared concentrada bajo ella; en 2D, con la carga simetrica, casi no la corta. V_u bajo frente a V_r |
| pared 0, inferior | exterior | M_u (kN·m/m) | 120.39 | 120.42 | 96.31 | 96.30 | — | -20.0 % | 2D del lado seguro | 157.79 | 0.61 |  |
| pared 0, inferior | — | V_u (kN/m) | 117.82 | 117.82 | 121.45 | 119.04 | 1.64 | +4.5 % | 3D MAYOR | 270.03 | 0.46 | cortante de la pared: la rueda entra a la pared concentrada bajo ella; en 2D, con la carga simetrica, casi no la corta. V_u bajo frente a V_r |
| pared 1, superior | exterior | M_u (kN·m/m) | 104.32 | 104.32 | 106.29 | 106.00 | — | +1.9 % | coincide | 126.94 | 0.84 |  |
| pared 1, superior | — | V_u (kN/m) | 88.19 | 88.19 | 94.57 | 94.43 | 0.15 | +7.4 % | 3D MAYOR | 271.55 | 0.35 | cortante de la pared: la rueda entra a la pared concentrada bajo ella; en 2D, con la carga simetrica, casi no la corta. V_u bajo frente a V_r |
| pared 1, centro | interior | M_u (kN·m/m) | 24.02 | 24.02 | 25.40 | 24.53 | — | +5.7 % | 3D MAYOR | 64.18 | 0.40 | momento interior de la pared, pequeño: la rueda concentrada flexiona la pared bajo ella |
| pared 1, centro | exterior | M_u (kN·m/m) | 83.47 | 83.48 | 67.43 | 67.38 | — | -19.2 % | 2D del lado seguro | 126.94 | 0.53 |  |
| pared 1, centro | — | V_u (kN/m) | 8.82 | 8.82 | 9.11 | 9.06 | 0.07 | +4.1 % | 3D MAYOR | 274.59 | 0.03 | cortante de la pared: la rueda entra a la pared concentrada bajo ella; en 2D, con la carga simetrica, casi no la corta. V_u bajo frente a V_r |
| pared 1, inferior | exterior | M_u (kN·m/m) | 120.39 | 120.42 | 96.31 | 96.30 | — | -20.0 % | 2D del lado seguro | 157.79 | 0.61 |  |
| pared 1, inferior | — | V_u (kN/m) | 117.82 | 117.82 | 121.45 | 119.04 | 1.64 | +4.5 % | 3D MAYOR | 270.03 | 0.46 | cortante de la pared: la rueda entra a la pared concentrada bajo ella; en 2D, con la carga simetrica, casi no la corta. V_u bajo frente a V_r |

**Con el mismo apoyo** (el efecto 3D aislado: el 2D de la app y el 3D sobre el mismo k, con el mismo barrido, grupo «centro»):

| Sección | Cara | | 2D k bajo | 3D k bajo | Dif. | 2D k alto | 3D k alto | Dif. |
|---|---|---|---|---|---|---|---|---|
| losa superior, celda 1, izquierda | exterior | M_u | 77.89 | 82.40 | +5.8 % | 78.85 | 83.07 | +5.4 % |
| losa superior, celda 1, izquierda | — | V_u | 212.75 | 232.04 | +9.1 % | 212.75 | 232.11 | +9.1 % |
| losa superior, celda 1, centro | interior | M_u | 163.62 | 164.15 | +0.3 % | 162.41 | 163.21 | +0.5 % |
| losa superior, celda 1, centro | — | V_u | 13.83 | 14.58 | +5.4 % | 13.84 | 14.51 | +4.9 % |
| losa superior, celda 1, derecha | exterior | M_u | 77.89 | 82.40 | +5.8 % | 78.85 | 83.07 | +5.4 % |
| losa superior, celda 1, derecha | — | V_u | 212.75 | 232.04 | +9.1 % | 212.75 | 232.11 | +9.1 % |
| losa inferior, celda 1, derecha | exterior | M_u | 82.82 | 78.06 | -5.7 % | 77.68 | 73.52 | -5.4 % |
| losa inferior, celda 1, derecha | — | V_u | 244.64 | 208.76 | -14.7 % | 240.49 | 206.53 | -14.1 % |
| losa inferior, celda 1, centro | interior | M_u | 152.65 | 130.37 | -14.6 % | 140.28 | 120.60 | -14.0 % |
| losa inferior, celda 1, centro | — | V_u | 6.17 | 1.58 | -74.4 % | 6.02 | 1.31 | -78.3 % |
| losa inferior, celda 1, izquierda | exterior | M_u | 82.82 | 78.06 | -5.7 % | 77.68 | 73.52 | -5.4 % |
| losa inferior, celda 1, izquierda | — | V_u | 244.64 | 208.76 | -14.7 % | 240.49 | 206.53 | -14.1 % |
| pared 0, superior | exterior | M_u | 103.71 | 105.82 | +2.0 % | 104.32 | 106.29 | +1.9 % |
| pared 0, superior | — | V_u | 86.55 | 93.27 | +7.8 % | 88.19 | 94.57 | +7.2 % |
| pared 0, centro | interior | M_u | 23.20 | 24.52 | +5.7 % | 24.02 | 25.40 | +5.7 % |
| pared 0, centro | exterior | M_u | 78.07 | 67.43 | -13.6 % | 75.34 | 65.34 | -13.3 % |
| pared 0, centro | — | V_u | 4.91 | 7.75 | +57.8 % | 5.96 | 9.11 | +52.8 % |
| pared 0, inferior | exterior | M_u | 110.00 | 96.31 | -12.4 % | 104.78 | 92.43 | -11.8 % |
| pared 0, inferior | — | V_u | 114.55 | 121.45 | +6.0 % | 113.15 | 119.43 | +5.6 % |
| pared 1, superior | exterior | M_u | 103.71 | 105.82 | +2.0 % | 104.32 | 106.29 | +1.9 % |
| pared 1, superior | — | V_u | 86.55 | 93.27 | +7.8 % | 88.19 | 94.57 | +7.2 % |
| pared 1, centro | interior | M_u | 23.20 | 24.52 | +5.7 % | 24.02 | 25.40 | +5.7 % |
| pared 1, centro | exterior | M_u | 78.07 | 67.43 | -13.6 % | 75.34 | 65.34 | -13.3 % |
| pared 1, centro | — | V_u | 4.91 | 7.75 | +57.8 % | 5.96 | 9.11 | +52.8 % |
| pared 1, inferior | exterior | M_u | 110.00 | 96.31 | -12.4 % | 104.78 | 92.43 | -11.8 % |
| pared 1, inferior | — | V_u | 114.55 | 121.45 | +6.0 % | 113.15 | 119.43 | +5.6 % |

## 6. Lo que la norma no pide: la rueda junto al extremo y dos carriles

3.6.1.2.6a manda un solo carril cargado con su m para el tráfico paralelo al vano (cita `AASHTO_LRFD_9.3.6.1.2.6a#UN_CARRIL`), y la rueda no pasa más allá de la plataforma. Los grupos «extremo» (la rueda a 2.0 ft del extremo del conducto, fuera de la plataforma) y «dos carriles» (m = 1.00) no entran en el diseño; aquí, las secciones donde cualquiera de ellos sube el 3D de diseño en más de 3 %, frente a lo que la app diseña y a la resistencia.

| Obra | Grupo | Sección | Cara | | App | 3D de diseño | 3D con el grupo | Con el grupo / de diseño | (3D con el grupo + sesgo) / resistencia |
|---|---|---|---|---|---|---|---|---|---|
| 1+100 | extremo | losa superior, celda 1, izquierda | exterior | M_u (kN·m/m) | 16.40 | 18.03 | 20.82 | 1.15 | 0.56 |
| 1+100 | extremo | losa superior, celda 1, izquierda | — | V_u (kN/m) | 107.24 | 113.58 | 119.51 | 1.05 | 0.65 |
| 1+100 | extremo | losa superior, celda 1, centro | interior | M_u (kN·m/m) | 39.24 | 41.35 | 45.03 | 1.09 | 0.81 |
| 1+100 | extremo | losa superior, celda 1, centro | — | V_u (kN/m) | 15.16 | 18.94 | 20.06 | 1.06 | 0.13 |
| 1+100 | extremo | losa superior, celda 1, derecha | exterior | M_u (kN·m/m) | 16.40 | 18.03 | 20.82 | 1.15 | 0.56 |
| 1+100 | extremo | losa superior, celda 1, derecha | — | V_u (kN/m) | 107.24 | 113.58 | 119.51 | 1.05 | 0.65 |
| 1+100 | extremo | losa inferior, celda 1, derecha | exterior | M_u (kN·m/m) | 16.54 | 13.42 | 19.13 | 1.43 | 0.53 |
| 1+100 | extremo | losa inferior, celda 1, derecha | — | V_u (kN/m) | 113.12 | 82.93 | 121.11 | 1.46 | 0.66 |
| 1+100 | extremo | losa inferior, celda 1, centro | interior | M_u (kN·m/m) | 40.86 | 29.08 | 40.24 | 1.38 | 0.72 |
| 1+100 | extremo | losa inferior, celda 1, izquierda | exterior | M_u (kN·m/m) | 16.54 | 13.42 | 19.13 | 1.43 | 0.53 |
| 1+100 | extremo | losa inferior, celda 1, izquierda | — | V_u (kN/m) | 113.12 | 82.93 | 121.11 | 1.46 | 0.66 |
| 1+100 | extremo | pared 0, superior | exterior | M_u (kN·m/m) | 29.67 | 30.18 | 33.05 | 1.09 | 0.74 |
| 1+100 | extremo | pared 0, superior | — | V_u (kN/m) | 18.47 | 26.95 | 28.33 | 1.05 | 0.15 |
| 1+100 | extremo | pared 0, centro | exterior | M_u (kN·m/m) | 29.78 | 25.13 | 31.54 | 1.25 | 0.71 |
| 1+100 | extremo | pared 0, inferior | exterior | M_u (kN·m/m) | 32.01 | 23.74 | 32.66 | 1.38 | 0.73 |
| 1+100 | extremo | pared 0, inferior | — | V_u (kN/m) | 22.41 | 28.89 | 29.81 | 1.03 | 0.16 |
| 1+100 | extremo | pared 1, superior | exterior | M_u (kN·m/m) | 29.67 | 30.18 | 33.05 | 1.09 | 0.74 |
| 1+100 | extremo | pared 1, superior | — | V_u (kN/m) | 18.47 | 26.95 | 28.33 | 1.05 | 0.15 |
| 1+100 | extremo | pared 1, centro | exterior | M_u (kN·m/m) | 29.78 | 25.13 | 31.54 | 1.25 | 0.71 |
| 1+100 | extremo | pared 1, inferior | exterior | M_u (kN·m/m) | 32.01 | 23.74 | 32.66 | 1.38 | 0.73 |
| 1+100 | extremo | pared 1, inferior | — | V_u (kN/m) | 22.41 | 28.89 | 29.81 | 1.03 | 0.16 |
| 1+100 | dos_carriles | losa superior, celda 1, izquierda | exterior | M_u (kN·m/m) | 16.40 | 18.03 | 19.41 | 1.08 | 0.52 |
| 1+100 | dos_carriles | losa superior, celda 1, izquierda | — | V_u (kN/m) | 107.24 | 113.58 | 126.22 | 1.11 | 0.68 |
| 1+100 | dos_carriles | losa superior, celda 1, centro | interior | M_u (kN·m/m) | 39.24 | 41.35 | 45.22 | 1.09 | 0.81 |
| 1+100 | dos_carriles | losa superior, celda 1, centro | — | V_u (kN/m) | 15.16 | 18.94 | 24.23 | 1.28 | 0.15 |
| 1+100 | dos_carriles | losa superior, celda 1, derecha | exterior | M_u (kN·m/m) | 16.40 | 18.03 | 19.41 | 1.08 | 0.52 |
| 1+100 | dos_carriles | losa superior, celda 1, derecha | — | V_u (kN/m) | 107.24 | 113.58 | 126.22 | 1.11 | 0.68 |
| 1+100 | dos_carriles | losa inferior, celda 1, derecha | exterior | M_u (kN·m/m) | 16.54 | 13.42 | 14.63 | 1.09 | 0.41 |
| 1+100 | dos_carriles | losa inferior, celda 1, derecha | — | V_u (kN/m) | 113.12 | 82.93 | 96.02 | 1.16 | 0.52 |
| 1+100 | dos_carriles | losa inferior, celda 1, centro | interior | M_u (kN·m/m) | 40.86 | 29.08 | 33.72 | 1.16 | 0.61 |
| 1+100 | dos_carriles | losa inferior, celda 1, centro | — | V_u (kN/m) | 7.49 | 3.04 | 4.27 | 1.40 | 0.02 |
| 1+100 | dos_carriles | losa inferior, celda 1, izquierda | exterior | M_u (kN·m/m) | 16.54 | 13.42 | 14.63 | 1.09 | 0.41 |
| 1+100 | dos_carriles | losa inferior, celda 1, izquierda | — | V_u (kN/m) | 113.12 | 82.93 | 96.02 | 1.16 | 0.52 |
| 1+100 | dos_carriles | pared 0, superior | exterior | M_u (kN·m/m) | 29.67 | 30.18 | 32.64 | 1.08 | 0.73 |
| 1+100 | dos_carriles | pared 0, centro | exterior | M_u (kN·m/m) | 29.78 | 25.13 | 28.22 | 1.12 | 0.63 |
| 1+100 | dos_carriles | pared 0, inferior | exterior | M_u (kN·m/m) | 32.01 | 23.74 | 27.31 | 1.15 | 0.61 |
| 1+100 | dos_carriles | pared 1, superior | exterior | M_u (kN·m/m) | 29.67 | 30.18 | 32.64 | 1.08 | 0.73 |
| 1+100 | dos_carriles | pared 1, centro | exterior | M_u (kN·m/m) | 29.78 | 25.13 | 28.22 | 1.12 | 0.63 |
| 1+100 | dos_carriles | pared 1, inferior | exterior | M_u (kN·m/m) | 32.01 | 23.74 | 27.31 | 1.15 | 0.61 |
| D1 | extremo | losa superior, celda 1, izquierda | exterior | M_u (kN·m/m) | 78.85 | 83.07 | 88.67 | 1.07 | 0.84 |
| D1 | extremo | losa superior, celda 1, izquierda | — | V_u (kN/m) | 212.75 | 232.11 | 249.15 | 1.07 | 0.93 |
| D1 | extremo | losa superior, celda 1, centro | interior | M_u (kN·m/m) | 166.08 | 164.15 | 179.03 | 1.09 | 0.93 |
| D1 | extremo | losa superior, celda 1, centro | — | V_u (kN/m) | 13.64 | 14.58 | 16.38 | 1.12 | 0.07 |
| D1 | extremo | losa superior, celda 1, derecha | exterior | M_u (kN·m/m) | 78.85 | 83.07 | 90.54 | 1.09 | 0.85 |
| D1 | extremo | losa superior, celda 1, derecha | — | V_u (kN/m) | 212.75 | 232.11 | 255.94 | 1.10 | 0.95 |
| D1 | extremo | losa inferior, celda 1, derecha | exterior | M_u (kN·m/m) | 93.06 | 78.06 | 85.07 | 1.09 | 0.69 |
| D1 | extremo | losa inferior, celda 1, derecha | — | V_u (kN/m) | 252.43 | 208.76 | 250.83 | 1.20 | 0.96 |
| D1 | extremo | losa inferior, celda 1, centro | interior | M_u (kN·m/m) | 176.97 | 130.37 | 148.39 | 1.14 | 0.77 |
| D1 | extremo | losa inferior, celda 1, izquierda | exterior | M_u (kN·m/m) | 93.06 | 78.06 | 84.57 | 1.08 | 0.69 |
| D1 | extremo | losa inferior, celda 1, izquierda | — | V_u (kN/m) | 252.43 | 208.76 | 251.00 | 1.20 | 0.96 |
| D1 | extremo | pared 0, superior | exterior | M_u (kN·m/m) | 104.32 | 106.29 | 113.62 | 1.07 | 0.90 |
| D1 | extremo | pared 0, superior | — | V_u (kN/m) | 88.19 | 94.57 | 101.82 | 1.08 | 0.38 |
| D1 | extremo | pared 0, centro | exterior | M_u (kN·m/m) | 83.47 | 67.43 | 79.02 | 1.17 | 0.62 |
| D1 | extremo | pared 0, centro | — | V_u (kN/m) | 8.82 | 9.11 | 10.14 | 1.11 | 0.04 |
| D1 | extremo | pared 0, inferior | exterior | M_u (kN·m/m) | 120.39 | 96.31 | 108.97 | 1.13 | 0.69 |
| D1 | extremo | pared 1, superior | exterior | M_u (kN·m/m) | 104.32 | 106.29 | 115.91 | 1.09 | 0.91 |
| D1 | extremo | pared 1, superior | — | V_u (kN/m) | 88.19 | 94.57 | 102.98 | 1.09 | 0.38 |
| D1 | extremo | pared 1, centro | exterior | M_u (kN·m/m) | 83.47 | 67.43 | 79.03 | 1.17 | 0.62 |
| D1 | extremo | pared 1, centro | — | V_u (kN/m) | 8.82 | 9.11 | 10.50 | 1.15 | 0.04 |
| D1 | extremo | pared 1, inferior | exterior | M_u (kN·m/m) | 120.39 | 96.31 | 109.45 | 1.14 | 0.69 |
| D1 | dos_carriles | losa superior, celda 1, izquierda | exterior | M_u (kN·m/m) | 78.85 | 83.07 | 86.09 | 1.04 | 0.81 |
| D1 | dos_carriles | losa superior, celda 1, centro | interior | M_u (kN·m/m) | 166.08 | 164.15 | 170.41 | 1.04 | 0.89 |
| D1 | dos_carriles | losa superior, celda 1, centro | — | V_u (kN/m) | 13.64 | 14.58 | 15.91 | 1.09 | 0.07 |
| D1 | dos_carriles | losa superior, celda 1, derecha | exterior | M_u (kN·m/m) | 78.85 | 83.07 | 86.09 | 1.04 | 0.81 |
| D1 | dos_carriles | losa inferior, celda 1, derecha | — | V_u (kN/m) | 252.43 | 208.76 | 217.42 | 1.04 | 0.83 |
| D1 | dos_carriles | losa inferior, celda 1, centro | interior | M_u (kN·m/m) | 176.97 | 130.37 | 136.08 | 1.04 | 0.71 |
| D1 | dos_carriles | losa inferior, celda 1, centro | — | V_u (kN/m) | 6.45 | 1.58 | 2.62 | 1.66 | 0.01 |
| D1 | dos_carriles | losa inferior, celda 1, izquierda | — | V_u (kN/m) | 252.43 | 208.76 | 217.42 | 1.04 | 0.83 |
| D1 | dos_carriles | pared 0, superior | exterior | M_u (kN·m/m) | 104.32 | 106.29 | 110.45 | 1.04 | 0.87 |
| D1 | dos_carriles | pared 0, centro | exterior | M_u (kN·m/m) | 83.47 | 67.43 | 72.31 | 1.07 | 0.57 |
| D1 | dos_carriles | pared 0, centro | — | V_u (kN/m) | 8.82 | 9.11 | 10.38 | 1.14 | 0.04 |
| D1 | dos_carriles | pared 0, inferior | exterior | M_u (kN·m/m) | 120.39 | 96.31 | 99.21 | 1.03 | 0.63 |
| D1 | dos_carriles | pared 1, superior | exterior | M_u (kN·m/m) | 104.32 | 106.29 | 110.45 | 1.04 | 0.87 |
| D1 | dos_carriles | pared 1, centro | exterior | M_u (kN·m/m) | 83.47 | 67.43 | 72.31 | 1.07 | 0.57 |
| D1 | dos_carriles | pared 1, centro | — | V_u (kN/m) | 8.82 | 9.11 | 10.38 | 1.14 | 0.04 |
| D1 | dos_carriles | pared 1, inferior | exterior | M_u (kN·m/m) | 120.39 | 96.31 | 99.21 | 1.03 | 0.63 |

## 7. Juicio

- **1+100:** de 24 esfuerzos de diseño, 2 coinciden, en 10 el 2D queda del lado seguro y en 12 el 3D es mayor.
  - losa superior: el 3D entre +5.4 % y +52.3 % de lo que la app diseña.
  - paredes: el 3D entre -25.8 % y +148.1 % de lo que la app diseña.
  - losa inferior: el 3D entre -59.4 % y -18.9 % de lo que la app diseña.
  - El exceso del 3D que más pesa (frente a la resistencia): losa superior, celda 1, derecha, V_u (kN/m): 113.58 + 4.44 de sesgo frente a 107.24 (+10.1 %).
  - La mayor demanda 3D frente a la resistencia adoptada: losa superior, celda 1, centro, M_u (kN·m/m) (interior): 0.74.
- **D1:** de 26 esfuerzos de diseño, 3 coinciden, en 10 el 2D queda del lado seguro y en 13 el 3D es mayor.
  - losa superior: el 3D entre -1.2 % y +30.6 % de lo que la app diseña.
  - paredes: el 3D entre -20.0 % y +7.4 % de lo que la app diseña.
  - losa inferior: el 3D entre -75.5 % y -16.1 % de lo que la app diseña.
  - El exceso del 3D que más pesa (frente a la resistencia): losa superior, celda 1, izquierda, V_u (kN/m): 232.11 + 3.24 de sesgo frente a 212.75 (+10.6 %).
  - La mayor demanda 3D frente a la resistencia adoptada: losa superior, celda 1, izquierda, V_u (kN/m): 0.86.

**Hacia qué lado.** El 2D de la app NO queda del lado seguro en todas las secciones. Queda del lado seguro, y con holgura, en la losa inferior y en el momento exterior de las paredes (salvo su arranque superior, que coincide): el 3D reparte a lo largo del conducto lo que el 2D carga en un metro, porque la losa inferior sobre resortes y las paredes tienen rigidez longitudinal y llevan la carga de la rueda a todo el conducto (anchos efectivos de 9 a 19 m en la losa inferior, sección 4, frente a un w_w de 3.8 a 5.1 m). Queda del lado INSEGURO en la losa superior, la que recibe la rueda: en el apoyo (M− y V_u junto a la pared) y, en 1+100, en el M+ del centro. Ahí la rueda repartida a través del relleno no se abre en todo w_w antes de llegar a la pared: el ancho efectivo del 3D junto a la pared es menor que w_w (sección 4: el término 0.06·D_i y el solape de las dos ruedas de un eje ensanchan la franja del 2D más de lo que la losa reparte en el apoyo), y la carga viva sola llega a ser 1.11 a 1.36 veces la del 2D en el apoyo. Diluida en las cargas permanentes, eso es +5.4 % a +10.6 % en el M_u y el V_u de diseño de la losa superior. El cortante de las paredes también sube en 3D, mucho en términos relativos porque en 2D casi no existe (la carga es simétrica), pero queda muy por debajo de su V_r.

**El efecto de borde.** El conducto mide 20.5 m en 1+100, 35.0 m en D1. Los picos de la losa superior caen lejos de los extremos: con la rueda en la plataforma, el borde libre no gobierna la losa. Sí caen junto a un extremo (a menos de 1.0 m) los picos de 1+100, pared 0, inferior, V_u (kN/m) a 0.50 m, 0.15 de la resistencia; 1+100, pared 1, inferior, V_u (kN/m) a 0.50 m, 0.15 de la resistencia; D1, pared 0, centro, M_u (kN·m/m) (interior) a 0.00 m, 0.40 de la resistencia; D1, pared 0, inferior, V_u (kN/m) a 0.80 m, 0.46 de la resistencia; D1, pared 1, centro, M_u (kN·m/m) (interior) a 0.00 m, 0.40 de la resistencia; D1, pared 1, inferior, V_u (kN/m) a 0.80 m, 0.46 de la resistencia: es el borde LIBRE del modelo (sin el cabezal, que en la obra rigidiza ese borde), y quedan muy por debajo de la resistencia. La rueda llevada al extremo (grupo «extremo», sección 6) es lo que haría falta para que el borde gobernara la losa, y la plataforma no la deja llegar.

**Contra la resistencia.** 1+100: la mayor demanda 3D es el 74 % de la resistencia adoptada (losa superior, celda 1, centro, M_u (kN·m/m)); D1: la mayor demanda 3D es el 86 % de la resistencia adoptada (losa superior, celda 1, izquierda, V_u (kN/m)). El armado que la app adopta cubre el 3D en las dos obras; el exceso del 3D se come parte del margen, no lo agota.

**Lo que se propone (no aplicado).** La app sigue el método de AASHTO (3.6.1.2.6 con un carril y m = 1.2) y no se cambia aquí. El 3D muestra que ese método queda corto en la losa superior junto a la pared; la corrección propuesta, sus opciones y lo que falta para decidirla están en la ficha VE-3D-01 de `docs/decisiones_diferidas.md`.

## 8. Cómo repetir el contraste

```
python -m tests.apoyo.validacion_portico_3d --modelos    # modelos 3D desde la app
py -3.14 -m tests.apoyo.sap2000_portico_3d               # SAP2000 (Python con comtypes)
python -m tests.apoyo.validacion_portico_3d --escribir   # este documento
```

El modelo 3D no depende de las posiciones de la carga viva ni de las combinaciones de la app (el barrido es el del 3D): si la app solo cambia eso (la rama del cierre C5 extiende el barrido a todo el recorrido y aplica la reducción de EH de 3.11.7 solo al M+), basta `--escribir`, y la columna «App» pasa a ser la nueva. Si cambian las cargas, la geometría, los k o la longitud, la huella del modelo cambia y el test pide volver a correr SAP2000 (unas dos horas por obra en esta PC; `--reusar` abre el `.sdb` ya resuelto del primer k si quedó en `tests/fixtures/validacion_portico_3d/sap2000/`).

Contrastado el 2026-12-07 con la rama del cierre C4–C6 (`claude/cierre-c4c6`, 45a14bf, unida a `main` en una copia temporal): la huella de los dos modelos es la misma, la columna «App» pasa a ser la del «2D barrido», y el exceso del 3D en la losa superior no cambia (V_u junto a la pared +9.9 % en 1+100 y +10.6 % en D1; M_u exterior +10.0 % y +5.4 %): no lo causan las posiciones de la carga viva sino el reparto 3D.

## 9. Lo que no se valida

- El cabezal y su unión con el conducto (los extremos van libres) y las juntas de construcción (el conducto va continuo).
- La variación del relleno a lo largo del conducto (las cargas permanentes van uniformes, con el relleno del cruce).
- El suelo como medio continuo (resortes de Winkler, como la app) y la reacción lineal del 2D (su límite k → 0).
- El armado: se comparan esfuerzos; la resistencia es la del acero que la app adopta.

