# Fase 10 con bordillo y tramos de los dos lados — lo que falta para darla por terminada

Estado al 2026-12-02. Rama `feat/fase10-bordillo-dos-tramos` (sin unir a `main`, a la
espera del visto bueno del dueño). Este archivo se borra cuando la rama se una.

## Commits de la rama

| Commit | Qué |
|---|---|
| `81260c1` | La funcionalidad: tipo de drenaje (cuneta \| bordillo), capacidad del bordillo por HEC-22 Ec. (5.2) [C], uso máximo, `fin_tramo_cuneta_km` con VB1+ y VB2/VB2+, HEC-22 4.ª ed. dada de alta como fuente, contrato, censo, ayuda, guía, JSON, texto y M11, `tests/test_fase10_bordillo.py` |
| `d10d72b` | Manifiestos, `trazabilidad.csv` e índice regenerados (sello PROVISIONAL) |
| `9089a94` | Censos que la suite completa pidió, quinta corrida de referencia con bordillo, línea base de la Familia C regenerada (solo huella de criterios y lista de vacíos) |
| `1c0178d` | `docs/validacion_integral.md` regenerado (tres filas nuevas) |
| `5b58fc7` | Índice y `trazabilidad.csv` regenerados con la quinta corrida (sello PROVISIONAL sobre `1c0178d`) |

Y en el repositorio de normas, la rama local `hec22-a-normas` (commit `7f6b3c0`):
`hif24006.pdf` (HEC-22 4.ª ed.) pasa de `normas_2/` a `normas/`. **No está subida.**

## Qué está hecho y verificado

- Valores de control del dueño reproducidos: Sx = 0.025 → T = 3.000 m, Q = 65.92 L/s;
  Sx = 0.058 → T = 2.586 m, Q = 180.84 L/s (`CP_F10_BORDILLO`, exponentes impresos 1.67 y
  2.67). Ejemplo 5.1 de HEC-22 reproducido dentro del redondeo de la fuente.
- `tests/test_fase10_bordillo.py`: 25 tests en verde (bordillo, VB1/VB2 cumple y no
  cumple, dos tramos con bordillo y con cuneta, fin no posterior, tramos superpuestos,
  sin criterio = igual que antes).
- Ejemplo del repositorio (`tests/ejemplo_puntos.csv`, perfil y expediente, solo / con
  `plantillas/datos_externos.json` / con la cuneta calculada): los cuatro puntos del JSON
  **idénticos** antes y después. Cambia solo lo global: 172 criterios en vez de 169,
  `seccion_bordillo` entre los vacíos, la huella `criterios_sha1`.
- Los 20 fallos reales de la primera suite completa sobre `d10d72b` (censos, línea base,
  quinta corrida, estilo E3, tolerancias de `approx`) se corrigieron en `9089a94`–`5b58fc7`
  y se verificaron archivo por archivo, no con la suite entera.

## Conteos medidos (PC «INGENIERIA», Windows 11 Pro, Python 3.12.10, 12 hilos)

| Árbol | `NORMAS_DIR` | passed | skipped | failed | Nota |
|---|---|---|---|---|---|
| `b1b296c` (main, antes) | clon de normas en `main` (`5e1e614`) | 9272 | 35 | 6 | los 6, de rutas largas: `LongPathsEnabled = 0` en esta PC |
| `d10d72b` (rama, primera medida) | worktree `hec22-a-normas` | 9283 | 37 | 28 | 6 de rutas largas + 2 de sello + 20 corregidos después |

La bitácora dice 9290 passed / 24 skipped porque se mide en la otra máquina (Windows 11
Home, Python 3.13.2, WeasyPrint operativo, rutas largas habilitadas). Aquí hay 11 saltos más
(WeasyPrint no operativo en este intérprete, etc.) y los 6 fallos de rutas largas, iguales
antes y después: no son del cambio.

**Esperado tras las correcciones, sin medir:** en esta PC, 9304 passed, 37 skipped y 8
failed (6 de rutas largas + 2 de sello); tras sellar, 9306 passed. Es decir, +34 pasados y
+2 saltos sobre la base: 25 de `test_fase10_bordillo.py`, 4 pasados y 2 saltos de diseño de
`test_familias_del_csv.py` (dos claves nuevas × tres familias), 1 ejemplo nuevo de
`test_guia_perfil.py` y los parametrizados que crecen con la fuente, las citas y los
criterios nuevos. En la otra máquina se esperaría del orden de 9290 + 34 passed y
24 + 2 skipped; el par exacto es el que se mida.

## Lo que falta, en orden

1. **Subir y unir la rama de normas.** En `Andy-rba30/Normas`, subir `hec22-a-normas`
   (`7f6b3c0`) y unirla a `main` (decisión del dueño: el repositorio de normas es central).
   En cada máquina donde se mida, actualizar el clon. Sin `normas/hif24006.pdf`, los tests
   `-m pdf` de HEC22 **se saltan** y el conteo cambia.
2. **Regenerar el anexo de sensibilidad** (pesado, del orden de la parte lenta de la suite):

       python -m tests.apoyo.sensibilidad --escribir

   Entran tres filas en la tabla de no barribles (`tipo_drenaje_longitudinal`,
   `uso_max_capacidad_bordillo`, `seccion_bordillo`). Se detuvo a mitad para cerrar la
   sesión. Commit: `docs: validacion_sensibilidad.md regenerado (...)`.
3. **Si el paso 2 cambió algo más que esas tres filas**, revisar por qué antes de seguir.
4. **Suite completa** en un worktree limpio de la punta de la rama, con `NORMAS_DIR` al
   clon que ya tiene `normas/hif24006.pdf`, Git Bash al frente del `PATH` y el venv con
   `requirements.txt` y `requirements-dev.txt`:

       pytest -n auto --dist loadfile
       pytest -m aislado        # sin -n, con la máquina en reposo

5. **Sellar** con el par medido (la suma de las dos invocaciones, ficha EXT-8-06) y su
   entorno, hacer commit y volver a correr las cuatro de sincronía:

       python -m src.normativa.manifiesto --escribir --suite "<N passed, M skipped (entorno)>"
       python -m src.indice_formulas --escribir --suite "<N passed, M skipped (entorno)>"
       pytest tests/test_indice_formulas.py tests/test_trazabilidad_csv.py tests/test_manifiesto_citas.py tests/test_ext9_paquete_servicio.py

6. **Bitácora**: entrada en `proceso/bitacora_conteos_y_entorno.md` con el par medido y el
   entorno, como las anteriores.
7. **Visto bueno del dueño** y unión a `main`. Borrar este archivo en ese commit.

## Criterio de «terminado»

- La suite completa (paralelo + `-m aislado`) sobre la punta, con la rama de normas unida,
  da **0 fallos** salvo los ambientales declarados de la máquina (aquí, los 6 de rutas
  largas), y los 2 de sello quedan en verde tras sellar.
- Los conteos son los de la base de esa misma máquina **más** los tests nuevos (≈ +34
  pasados, +2 saltos de diseño), sin ningún test que antes pasaba y ahora se salte.
- `git status` limpio; documentos generados sincronizados; bitácora escrita.

## Decisiones tomadas que el dueño tiene que revisar

1. **HEC-22 4.ª edición, Ec. (5.2)** (núm. 5.3.1, pág. impresa 47): es la ecuación que la
   3.ª edición numera «4-2». Etiqueta [C]: el PDF está en el repositorio de normas y se
   verificó por texto y por imagen.
2. **`long_max_cuneta` (200 m) sigue limitando VB1 con bordillo**: el espaciamiento máximo
   es min(200 m, L por capacidad del bordillo). Si con bordillo no debe regir, es otra
   decisión.
3. **La pendiente longitudinal del bordillo es `S_cuneta`** (en HEC-22 el triángulo
   pavimento-bordillo es la cuneta, «gutter»); la transversal tiene clave propia,
   `Sx_bordillo`.
4. **La banda 0.5 % < i < 2 % del Manual se conserva con bordillo** (es del drenaje
   longitudinal entero, núm. 4.1.2 c)), con el 0.5 % deseable / 0.3 % mínimo de HEC-22 al
   lado. Con SL = 0.005 exacto el Manual avisa (desigualdad estricta) y HEC-22 no.
5. **El tipo de drenaje es de corredor** (un criterio para toda la corrida). Una obra con
   tramos en corte y en terraplén corre los alivios por separado.
6. **Con los dos tramos el caudal del punto se reparte por longitud** entre ellos (VB2 y
   VB2+). Si el caudal lo calcula la Fase 1-bis, la longitud por capacidad sigue el método
   del área (q · b), como antes.
7. Los commits de esta sesión llevan como autor `analista.ti` con el correo de la cuenta
   de esta PC (la PC no tiene identidad git configurada).
