# Hoja de ruta de la Familia C — sección de marco a nivel de perfil

*Proyecto_alcantarillas — Vía de evitamiento, distrito de La Unión (Piura).*

*Objetivo: que un punto de Familia C (cruce de canal o dren, Sec. 2.3) recorra el mismo
pipeline que hoy recorren A y B y salga con **sección adoptada, control gobernante,
hidráulica, cotas y protección de salida** a `--alcance perfil`, **con cada paso del
procedimiento y cada valor de cálculo sostenidos por un numeral y visibles en la
memoria**, y con la verificación estructural del conducto y el cabezal diferidos al
expediente.*

**Alcance deliberadamente recortado.** Este documento NO cubre el diseño del pórtico por
AASHTO LRFD Sec. 5 / 12.11, ni el predimensionamiento del cabezal, ni la verificación
VC1 de no alteración de la rasante del canal. Los tres están en §13 como deuda
declarada, con el motivo.

---

## 0. Cómo usar este documento

| Parte | Qué es | Quién la lee |
|---|---|---|
| **I — Diagnóstico y diseño** (§1–§7) | Dónde se detiene hoy la Familia C, cómo debe quedar, y las reglas que impiden que arreglar una cosa rompa otra | Tú, y Claude Code cuando un prompt lo manda aquí |
| **II — Ejecución** (§8–§10) | Diez sesiones de Claude Code con su prompt, modelo y esfuerzo | Tú, al abrir cada sesión |
| **III — Cierre** (§11–§15) | Criterios de aceptación, antipatrones, deuda declarada, defectos abiertos | El revisor |

**Convivencia con lo que ya existe.** `CLAUDE.md` sigue siendo la constitución y manda
sobre este archivo. `docs/hoja_de_ruta_alcantarillas_v8.md` sigue siendo la fuente
normativa única; lo que este documento hace es declarar, punto por punto, **dónde la v8
no dice nada sobre el marco** y por qué eso obliga a abrir un criterio vacío en vez de
inventar un número. **La v8 no se edita desde aquí**: los defectos se acumulan en §15.

**Advertencia de nombre de archivo.** `M11_reporte.ruta_hoja_de_ruta()` busca en `docs/`
el patrón `hoja_de_ruta_alcantarillas_v*.md` y **falla si encuentra más de uno**. Este
archivo se llama `ruta_familia_c.md` y no colisiona. No lo renombres a
`hoja_de_ruta_alcantarillas_*`.

---

# PARTE I — DIAGNÓSTICO Y DISEÑO

## 1. Estado de partida, medido

### 1.1 Dónde se detiene hoy un punto de Familia C

Medido sobre `origin/main` con el fixture del repositorio:

```
python3 cli.py tests/ejemplo_puntos.csv --luz 2.75
→ C-01: [DatoFaltanteError] tirante en el receptor (TW, Sec. 1.3)
         Falta el dato 'S_cauce' en el punto C-01
```

Eso es un **síntoma**, no el bloqueo: `S_cauce` va vacía en Familia C a propósito
(`M0_carga._VACIAS_FAMILIA_C`) y `cli._resolver_tw` solo la exige cuando tiene que
calcular la cota de fondo de la salida. Declarando `Q_m3s`, `S_conducto` y `TW_m` por
`--datos-externos`, el punto llega al bloqueo real:

```
→ C-01: [DisenoNoFactibleError] material y diametro (bucle de MD)
         M2 (Sec. 3.4) no ofrece material candidato para la Familia C:
         Sec. 2.3 le asigna seccion de marco o multicelda, y el catalogo
         de Sec. 3.2 es de conductos circulares. El punto no es
         no-factible, es de otra forma de estructura.
```

### 1.2 Lo que ya funciona para C y no hay que tocar

- `M0_carga._familia` la valida contra el enum y `_VACIAS_FAMILIA_C` acepta la fila con
  `Q_m3s`, `area_ha` y `S_cauce` vacías.
- `M1_clasificacion.PERFILES[Familia.C]` está completo, incluida la nota «Sección: marco
  o multicelda». `periodo_retorno_de` devuelve `procede=False` con fundamento escrito.
  La Fase 2 de C-01 sale **verde** hoy.
- El TW de Sec. 1.3 entero (`M3.tw_seccion_1_3`, las cuatro vías, `SeccionReceptor`): es
  del receptor, no del barril.
- `M6_proteccion`: `laushey_d50(V)` es función solo de la velocidad.
- `M9_cabezal` entero: cadena sísmica, Mononobe-Okabe, estabilidad.
- `M11_reporte`, el registro de criterios, `PasoDeMemoria`, `Verificacion`, el gobierno
  de vacíos.
- `--alcance perfil` ya difiere completas la Fase 8 y la Fase 9, más V5 y V8, y lo deja
  escrito en el informe (`cli._cabezal_diferido`, `cli._fase8_diferida`).

### 1.3 El andamio que nadie usó todavía

- **`M3.area_trapecial` / `perimetro_trapecial` / `caudal_manning_trapecial` /
  `tirante_normal_trapecial` + `modelos.SeccionReceptor`.** El patrón «una sección que no
  es un círculo» ya existe, aunque solo del lado del receptor.
- **`criterios_adoptados['factores_carga_aashto']`** trae escrito: *«No es "Pórticos
  rígidos" (1.35/0.90): un pórtico es un marco con patas, y el catálogo de Sec. 3.2 es
  circular — la Familia C, de marco o multicelda, sale sin candidatos»*.
- **`constantes_normativas.alcantarilla_cajon_prefab_*`** (2.5 in / 2.0 in / 1.0 in) ya
  transcritos de la Tabla 5.10.1-1 de AASHTO y la 2.9.1.5.5.3-1 del Manual de Puentes.
- **Los subagentes `.claude/agents/verificador-normativo.md` y `auditor-adversarial.md`**,
  ambos con `model: opus` y `effort: high` ya fijados en su frontmatter. Ninguna sesión
  de este plan puede cerrarse sin haberlos usado.

---

## 2. El diagnóstico en una frase

**No existe el concepto de «sección» como abstracción: el diámetro está cableado en la
geometría del motor hidráulico**, y todo lo demás — el catálogo de M2, el bucle de MD,
las tablas transcritas, los criterios — deriva de esa única decisión.

| Símbolo | Qué supone |
|---|---|
| `M4_control.area_llena(D)` | `A = π·D²/4` |
| `M4_control.radio_hidraulico_lleno(D)` | `R = D/4` |
| `M4_control.caudal_adimensional(Q, D)` | deriva `A` de `D` internamente |
| `M4_control.tirante_critico(Q, D)` | brentq sobre θ con `_residuo_critico(D, θ, Q)` |
| `modelos.Geometria` | `(D, theta, A, P, R, y)`, parametrizada por ángulo mojado |

Y la consecuencia declarada: `M2_material.materiales_candidatos()` devuelve `()` para
`Familia.C`, con la razón escrita en el docstring del módulo bajo el epígrafe *«Familia C
queda sin candidatos — por DOS razones, y la normativa faltaba»*.


---

## 2-bis. Censo de acoplamiento al diámetro (C0)

La tabla de §2 nombra cinco símbolos como muestra. Éste es el barrido de `src/`,
`cli.py` y `gui/`, y es **lo que C1 tiene delante**. Todo va anclado por **nombre de
símbolo**, nunca por línea — regla 4 de `CLAUDE.md`, y aquí importa el doble porque C1
mueve cientos de líneas.

> **SU ALCANCE REAL, declarado por C4, porque decía «completo» y no lo era.** Este censo
> cubre el acoplamiento al diámetro del **motor hidráulico** — M3, M4, `modelos`, MD, M5 y
> la capa de presentación —, que es lo que C1 tenía que refactorizar. **No cubre
> `M8_estructural`**, que codifica geometría circular en producción por dos símbolos
> nombrados y verificados contra el árbol:
>
> - `M8_estructural.empuje_flotacion_kn_m` — `GAMMA_AGUA_KN_M3 * (math.pi / 4) * D_exterior ** 2`, o sea el área del **círculo**;
> - `M8_estructural.peso_relleno_kn_m` — `gamma_relleno * D_exterior * altura_relleno`, un prisma de ancho `D_ext`.
>
> Los dos son de la Fase 8 y el frente que los abre es **F4** (§5), no C1 ni C4. Lo que
> corrige C4 es la palabra: **«completo» era falso**, y quien ejecute F4 no puede leer este
> censo como exhaustivo. La anotación venía de la auditoría de C1 (§16.4) y se confirmó
> midiendo de nuevo los dos símbolos en esta sesión.

**Cómo leer la columna (d).** Marca los símbolos que hoy tienen al menos un localizador
`archivo:línea` en `docs/manifiesto_citas.md`. **No son los que más acoplan: son los que
van a romper `tests/test_manifiesto_citas.py` en cuanto C1 mueva una línea**, aunque el
número no cambie. Las cifras y el procedimiento están en §16.3.

**Lo primero que hay que saber, y no estaba escrito:** de las veinte funciones de M3 y M4
que tocan el diámetro, **una sola emite la traza de memoria de toda la hidráulica** —
`M4_control._pasos_hidraulicos`, que construye los tres pasos `F4.MANNING`, `F4.CONTROL` y
`F4.HO`—. La obligación de C1 de que «el `PasoDeMemoria` siga imprimiendo lo mismo» se
concentra ahí, no está repartida.

### (a) Geometría del barril — lo que C1 abstrae detrás de `Seccion`

| (b) símbolo | (c) paso que emite | (d) manifiesto |
|---|---|---|
| `M3_hidraulica.area(D, theta)` | — | |
| `M3_hidraulica.perimetro(D, theta)` | — | |
| `M3_hidraulica.tirante(D, theta)` | — | |
| `M3_hidraulica.geometria(D, theta)` | — | |
| `M3_hidraulica._caudal_manning(D, theta, n, S)` | — | |
| `M3_hidraulica._validar_parametros(D, Q, S, n)` | — | |
| `M3_hidraulica.tirante_normal(D, Q, S, n)` | — | |
| `M3_hidraulica.resolver_manning(D, Q, S, material)` | — | |
| `M4_control.area_llena(D)` | — | |
| `M4_control.radio_hidraulico_lleno(D)` | — | |
| `M4_control._residuo_critico(D, theta, Q)` | — | |
| `M4_control.tirante_critico(Q, D)` | — | |
| `M4_control._geometria_de_referencia(Q, D)` | — | |
| `M4_control._validar_Q_D(Q, D)` | — | |
| `modelos.Geometria` | — | |
| `modelos.Geometria.y_sobre_D` | — | **conserva el nombre** (§4.1) |
| `modelos.Geometria.T` | — | |
| `modelos.TiranteNormal` | — | |
| `modelos.TiranteCritico` | — | |

### (b) Consumidores de la geometría

| (b) símbolo | (c) paso que emite | (d) manifiesto |
|---|---|---|
| `M4_control.caudal_adimensional(Q, D)` | — | |
| `M4_control._hw_sobre_D_no_sumergido(q*, H_c, D, S, hds5)` | — | **SÍ** |
| `M4_control._resolver_hw_fuera_de_rango(HW/D, m, Q, S, D, q*, hds5, critico)` (hasta PF-1, `_exigir_hw_no_negativo`) | — | |
| `M4_control.control_entrada(Q, D, S, hds5, critico)` | — | **SÍ** |
| `M4_control.control_salida(Q, D, S, L, TW, n, ke, critico)` | — | |
| `M4_control._pasos_hidraulicos(...)` | **`F4.MANNING`, `F4.CONTROL`, `F4.HO`** | |
| `M4_control.resolver_control(D, Q, S, L, TW, material, normal)` | — | |
| `modelos.ControlEntrada` · `ControlSalida` · `ResultadoHidraulico` | — | |
| `M5_verificaciones.v1_borde_libre(D, resultado)` | `F5.V1` | |
| `M5_verificaciones.v2_velocidad_minima(resultado)` | `F5.V2` | **SÍ** |
| `M5_verificaciones._paso_v3(...)` | `F5.V3` | |
| `M5_verificaciones.cota_clave(punto, material, D)` | — | |
| `M5_verificaciones.altura_relleno_sobre_clave(punto, material, D)` | — | |
| `M5_verificaciones.v4b_relacion_hw_d(D, resultado)` | — | |
| `M5_verificaciones.v7_flotacion(punto, material, D, resultado)` | `F5.V7` | |
| `M5_verificaciones.v9_disponibilidad_diametro(D, material)` | — | |
| `M5_verificaciones.verificar(punto, material, D, resultado)` | — | |
| `M2_material.espesor_pared(material, D)` | — | |
| `M2_material.diametro_exterior(material, D)` | — | |
| `M2_material.siguiente_diametro(material, D)` | — | |
| `M2_material.catalogo(material)` | — | |
| `M7_geometria.cobertura_minima_aashto(material, D)` | — | |
| `M7_geometria.altura_recubrimiento(material, D)` | — | **SÍ** |
| `M7_geometria.criterio_recubrimiento(material)` | — | |
| `M7_geometria.tamizado_rasante(punto, material, D_supuesto, HW)` | — | **SÍ** |
| `M7_geometria.compatibilidad_geometrica(punto, material, D, resultado, longitud)` | — | |
| `modelos.TamizadoRasante` · `CompatibilidadGeometrica` · `Material.D_max` | — | |
| `MD.disenar_material(...)` — el bucle «para cada D» | — | |
| `MD._motivo_sin_flujo_libre(D, Q, S, material)` | — | |
| `MD._motivo_incumplimiento(D, verificaciones)` | — | |
| `MD._motivo_escalon_fallido(D, exc)` | — | |

### (c) Presentación — no calcula, formatea

| (b) símbolo | (c) paso que emite | (d) manifiesto |
|---|---|---|
| `M11_reporte._pasos_hidraulicos_del_punto(informe)` | — | |
| `M11_reporte.memoria_de_punto(informe)` | — | |
| `M11_reporte.memoria_html(informe, ...)` | — | |
| `M11_reporte._tabla_diseno(...)` — consume `y_sobre_D` | — | **SÍ** |

### Constantes y criterios que SON un diámetro

`constantes_normativas.DIAMETRO_MIN` (0.90 m) · `DIAMETRO_MIN_TMC_SELVA_ALTA_RECOMENDADO`
(1.22 m) · `D_PASO` (0.15) · `D_INICIO` (0.90) · y los criterios
`diametros_normalizados`, `D_max_catalogo`, `espesor_pared_conducto` y
`cobertura_minima_aashto`, los cuatro indexados por diámetro o por material.

### Dos símbolos que NO acoplan al diámetro y aun así rompen

`M4_control.perdida_carga(V, R, n, L, ke)` recibe **R ya calculado**, no `D`; y
`modelos.PuntoCritico` es la fila del CSV. **Ninguno de los dos toca el diámetro** — pero
los dos viven en archivos que C1 reescribe y los dos tienen localizador en el manifiesto.
Están aquí para que C1 no los busque como acoplamiento y no se sorprenda cuando el test del
manifiesto los señale.

**Las 54 filas nombran 59 símbolos, y los 59 se comprobaron uno a uno contra el árbol:
los 59 existen.** Ninguno es inventado; el censo se midió, no se recordó.

---

## 3. Principio rector

**Generalizar, no bifurcar, y no aplicar nada sin numeral.**

Tres corolarios operativos, y ninguno es opcional:

1. **El refactor de sección se hace sin cambiar ningún número.** Primero `SeccionCircular`
   con `casos_patron` en verde y todos los valores idénticos; después la rama rectangular.
   Un segundo motor de cálculo sin tests es exactamente lo que `SIS-A-07` cerró.
2. **Todo procedimiento aplicado al marco declara qué numeral lo sostiene.** Si el numeral
   habla de «alcantarilla» sin distinguir forma, se cita la frase. Si habla solo de
   tubería, es un vacío y va como `[N→]` con analogía declarada o como `[A]`. Si no hay
   numeral, el paso no se aplica «porque es lo que se hace»: se detiene.
3. **Todo vacío se declara, ninguno se rellena.** `Criterio(valor=None, ...)` con `nivel`,
   `sensibilidad` y `resolucion`, y el cálculo se detiene con `CriterioPendienteError`.
   El tesista los declara después. Eso no es una limitación del plan: es el contrato.

---

## 4. Arquitectura objetivo

### 4.1 El tipo `Seccion`

En `modelos.py`, un protocolo con dos implementaciones. **Modela UNA celda**; el número
de celdas vive fuera y se reparte el caudal (regla vinculante #3 de §6).

```
Seccion (Protocol)
    altura           float   m — el "D" de HDS-5: altura interior del barril
    area(y)          float   m²
    perimetro(y)     float   m
    ancho_superficial(y)     m   — el T que necesita el tirante crítico
    area_llena       float   m²
    radio_hidraulico_lleno   m
    etiqueta()       str     — "Ø 0.90 m" | "marco 2.00 × 1.50 m"

SeccionCircular(D)
    altura = D
    area(y), perimetro(y), ancho_superficial(y) por θ, como hoy
    area_llena = π·D²/4        radio_hidraulico_lleno = D/4

SeccionRectangular(B, H)
    altura = H
    area(y) = B·y              perimetro(y) = B + 2y
    ancho_superficial(y) = B   (constante — el tirante crítico se cierra)
    area_llena = B·H           radio_hidraulico_lleno = B·H / (2(B+H))
```

`Geometria` pasa a llevar la `Seccion` en vez de `D` + `theta`. La propiedad `y_sobre_D`
conserva el nombre y cambia de definición a `y / seccion.altura`: **no se renombra**.

> **Corregido en C1 contra lo medido, porque el argumento estaba inflado y C4 y C8 lo van
> a citar.** Esta línea decía que `y_sobre_D` «lo consumen V1, `M11._tabla_diseno` y las
> dos plantillas HTML». De las tres, **la única exacta es la del medio**, y ni siquiera
> sobre esta propiedad:
>
> - **Las dos plantillas: 0 apariciones.** Medido sobre `src/plantillas/memoria_perfil.html`
>   y `src/plantillas/memoria_alcantarillas.html` — la cadena `y_sobre_D` no está en
>   ninguna de las dos.
> - **V1 no consume la propiedad: la recalcula.** `M5_verificaciones.v1_borde_libre`
>   escribe `y_sobre_D = resultado.y_normal / D` por su cuenta.
> - **`M11._tabla_diseno` y el CSV de resumen sí leen el número, pero de
>   `ResultadoPunto.y_sobre_D`**, que es una tercera expresión (`y_normal / self.D`), no
>   la de `Geometria`.
>
> Los consumidores reales de `Geometria.y_sobre_D` son **los tests del motor**
> (`test_modelos`, `test_M3_hidraulica`, `test_M5_verificaciones`).
>
> **La conclusión no cambia: no se renombra.** Se sostiene sobre dos hechos, y son
> suficientes — es el nombre bajo el que el número viaja al entregable
> (`M11_reporte.COLUMNAS_RESUMEN_CSV` lo lleva como columna `y_sobre_D`) y es el nombre
> que la suite pinea. Lo que se retira es el argumento de las plantillas, que era falso.
> Y queda anotado que **el mismo número está escrito tres veces** —`Geometria.y_sobre_D`,
> `ResultadoPunto.y_sobre_D` y el cálculo interno de V1—; unificarlas no es de C1 ni de
> C4, pero quien las toque tiene que saber que son tres.

### 4.2 El tirante crítico rectangular es cerrado

`y_c = (q²/g)^(1/3)` con `q = Q/B`. Exacto, sin brentq. Elimina la clase de fallos que
`LimiteNumericoError` cubre en `M4.tirante_critico` (`SIS-G-02`). La guardia de finitud
va a la **salida**, con la forma que fijó `MAT-D13`: umbral medido, condición escrita en
positivo y negada, mensaje que nombra al par culpable.

### 4.3 HDS-5 gana una forma de ecuación

`modelos.ConstantesHDS5` tiene hoy `K, M, c, Y, Ks` y **ningún campo de forma**. Gana
`forma: int` (1 o 2).

- La **Forma 1** es la de hoy: `HWi/D = Hc/D + K·(q*)^M + Ks·S`.
- La **Forma 2** es `HWi/D = K·(q*)^M`, **sin el término `Ks·S`** (num. A.2.1, ec. A.2,
  pág. impresa A.1). Regla vinculante #2.
- `_hw_sobre_D_sumergido` (ec. A.3) no cambia: es común a las dos formas y sí lleva `Ks·S`.
- `caudal_adimensional` pasa a recibir la `Seccion`: `q* = Ku·Q / (A_llena · √altura)`.

### 4.4 El catálogo de M2 gana forma

Las claves de `constantes_normativas.HDS5_INLET` ya codifican la forma
(`"circular_concreto_square_edge_headwall"`); se extienden con `"cajon_concreto_*"` por
carta y escala de la Tabla A.1. `Material.D_max` conserva el nombre (lo consumen V9 y el
reporte) y su semántica pasa a ser *dimensión máxima de catálogo*.

### 4.5 Contrato de memoria — qué tiene que salir en el reporte

**Esta sección es tan vinculante como §6.** El entregable de la tesis no es que el número
salga: es que el revisor pueda reconstruir de dónde salió, igual que ya ocurre con la
Familia A. Todo lo que este plan añada tiene que aparecer por **los mismos siete vehículos
que el proyecto ya usa**, sin inventar uno nuevo:

| Qué se declara | Vehículo | Qué exige del código nuevo |
|---|---|---|
| **El procedimiento**, paso a paso | `PasoDeMemoria` emitido por la función de cálculo, impreso por `M11.bloque_paso` | qué, **por qué** (de un `Fundamento` de `normativa/fundamentos.py`, con `verbo` sostenido por el `caracter` de alguna de sus citas), fórmula con `cita_id`, sustitución con **procedencia de cada valor**, umbral con su **carácter en la fuente**, veredicto con margen |
| **Cada valor elegido** | `M11.bloque_criterios` (marcador `bloque_criterios`) | cada criterio nuevo con etiqueta, concepto, fuente, sensibilidad y `resolucion`; el valor **efectivo**, con marca si se declaró en caliente |
| **Lo adoptado donde la norma calla** | `M11.bloque_acotaciones` (marcador `bloque_acotaciones`) | el criterio nuevo debe llevar `vacio_verificado`, o **no aparece en este bloque**: `acotaciones_declaradas()` lo lee del catálogo, no de la plantilla. Y además **tener valor**: el filtro exige `valor is not None`, así que un criterio vacío no aparece aquí por mucho `vacio_verificado` que lleve |
| **El carácter de cada umbral** | `M11.bloque_umbrales` (marcador `bloque_umbrales`) | si el numeral *recomienda* y el proyecto lo aplica como umbral duro, tiene que decirlo — es lo que ya hacen V1 y V2 |
| **Lo que falta y a quién** | `M11.bloque_pendientes` + `criterios_bloqueantes` | cada vacío nuevo con concepto, fuente, qué lo resuelve, qué bloquea y en qué puntos |
| **Lo que la fuente dice / lee / hace** | tres clases CSS separadas: `fuente`, `interpretacion`, y lo que el proyecto hace | pegar las tres es `NOR-HID-04` |
| **Lo que el proyecto hace más estrecho que la norma** (la norma habla, y el proyecto cubre solo parte) | `M11.bloque_alcance` (marcador `bloque_alcance`, imprime con el expediente abierto) + `PasoDeMemoria.nota_del_proyecto` en el punto | el campo `nota_del_proyecto` se imprime bajo «Lo que pone el proyecto» con clase CSS `interpretacion`. **No es acotación**: acotaciones es «lo adoptado donde la norma calla», y aquí la norma habla. Y **no es `Cita.interpretacion`**, que existe como campo pero **no tiene impresor** en la memoria: su único consumidor en `M11_reporte` es `_interpretacion_tabla_10()`, cableado a `MC_HHD.T10` |

Dos reglas que se rompen sin querer:

- **Ningún texto literal se transcribe dos veces.** Toda frase entrecomillada sale de
  `Registro.textos_literales()`, verificada contra su página. Copiarla a un docstring
  crea una segunda transcripción que diverge sin que nada avise.
- **M11 no hace aritmética sobre magnitudes.** Un test barre su AST. Si un valor nuevo
  hay que calcularlo, lo calcula el módulo y lo emite en su paso.

---

## 5. Los cinco frentes y qué se rompe si tocas cada uno

| Frente | Símbolos que toca | Qué se rompe |
|---|---|---|
| **F0 · Procedimiento normativo** | `docs/ruta_familia_c.md` §15, `normativa/fundamentos.py`, `normativa/citas.py` | nada de código; es la sesión CN |
| **F1 · Abstracción de sección** | `modelos.Geometria`, `M3.area/perimetro/tirante/geometria/_caudal_manning/tirante_normal/resolver_manning`, `M4.area_llena/radio_hidraulico_lleno/caudal_adimensional/_residuo_critico/tirante_critico/_geometria_de_referencia/control_entrada/control_salida/perdida_carga` | el motor completo bajo `casos_patron`. Es el frente de riesgo |
| **F2 · Registro normativo del cajón** | `normativa/tablas.py` (los `Acotada` de Tabla A.1 y C.2), `constantes_normativas.HDS5_INLET`, `modelos.ConstantesHDS5` | `test_normativa_pdf.py` (32 tests), `test_manifiesto_citas.py`, `docs/manifiesto_citas.md` |
| **F3 · Catálogo y criterios** | `M2.materiales_candidatos/catalogo`, `criterios_adoptados` (4 criterios nuevos), `M5.v1/v6/v9`, `MD._motivo_sin_candidatos` | `test_M2_material.py:283`, `test_MD.py:719/743/747`, `test_M1_clasificacion.py:394`, `test_criterios_adoptados.py`, `test_cierre_perfil.py` |
| **F4 · Camino a perfil** | `M7.cobertura_minima_aashto/altura_recubrimiento/compatibilidad_geometrica`, `M8.empuje_flotacion_kn_m/peso_relleno_kn_m/factores_carga_flotacion`, `M5.v7_flotacion` | `test_M7_geometria.py`, `test_M5_verificaciones.py`. **V7 SÍ corre a perfil** |
| **F5 · Entradas y reporte** | `variables_entrada`, `dominios`, `cli.CLAVES_EXTERNAS`, `M11.fila_resumen/_tabla_diseno/_fila_resumen_csv/bloque_criterios/bloque_acotaciones/bloque_umbrales`, las dos plantillas, `gui/app.py` | `test_variables_entrada.py`, `test_cli.py`, `test_M11_reporte.py`, `test_gui_contrato.py`, `test_memoria_sustentada.py` |

---

## 6. Reglas vinculantes — donde la corrección «obvia» es la equivocada

Estas doce sustituyen al criterio de quien ejecute la sesión. Si tu solución contradice
una, párate y explica por qué antes de seguir. (Eran diez cuando se escribió esta línea:
CP añadió la **#11** y C1 la **#12**, y el número de arriba se corrige con cada alta —
un encabezado que dice «diez» sobre doce reglas es la misma clase de símbolo colgado que
`CLAUDE.md` denuncia en su cláusula de taxonomía.)

**#1 — El cajón NO hereda el piso de 0.90 m.** El num. 4.1.1.3.4 a) lo escribe así: *«…se
adoptará una sección mínima circular de 0.90 m (36") de diámetro o su equivalente de otra
sección, **salvo en cruces de canales de riego donde se adoptarán secciones de acuerdo a
cada diseño particular**»*. La Familia C **es** el conjunto de cruces de canal. El literal
y su ámbito ya viven en `constantes_normativas.DIAMETRO_MIN_TEXTO` y `DIAMETRO_MIN_AMBITO`.

**#2 — La Forma 2 de HDS-5 no lleva el término `Ks·S`.** Verificado contra
`normas/hif12026.pdf`, num. A.2.1, ecuaciones (A.1) y (A.2), pág. impresa A.1–A.2. De las
cinco cartas de cajón de la Tabla A.1, **solo la Carta 8 usa Forma 1**; las Cartas 9, 10,
11 y 12 usan Forma 2.

**#3 — Multicelda se resuelve por barril, no por conjunto.** Los coeficientes de HDS-5, el
radio hidráulico y el control de entrada son **por barril**. Con N celdas se diseña una
celda con `Q/N` y se declara N.

**#4 — `D` en `q* = Ku·Q/(A·√D)` es la ALTURA interior, y `A` es el área LLENA del
barril.** No hay «diámetro equivalente». HDS-5: *«D — Interior height of culvert barrel»*,
*«A — Full cross sectional area of culvert barrel»*.

**#5 — No se cruzan coeficientes entre GEOMETRÍAS. Y eso NO es lo mismo que «entre
formas de ecuación»: son dos ejes distintos y esta regla los confundía.**

Lo que el num. A.3 prohíbe, literal: *«coefficients for rectangular (box) shapes should not
be used for nonrectangular (circular, arch, pipe-arch, etc.) shapes and vice-versa»*. Habla
de **formas geométricas** —cajón frente a no-cajón—, y en esa lectura la regla es
vinculante y directa para la Familia C: **el cajón usa una carta de cajón**, no la circular
de concreto con otras constantes.

**Lo que el num. A.3 NO dice, y esta regla llegó a decir: no prohíbe nada sobre las dos
FORMAS DE ECUACIÓN** (la (A.1) y la (A.2) del num. A.2.1). Cuál de las dos aplica lo decide
la **columna «Equation Form» de la Tabla A.1, fila por fila**, y nada más.

**La prueba de que son ejes ortogonales está en la propia Tabla A.1**, medida sobre sus 36
filas en C3:

| `Shape and Material` | Formas en que aparece |
|---|---|
| **`Rect. Box Concrete`** | **1 y 2** — Carta 8 es Forma 1; Cartas 9 a 11 son Forma 2 |
| **`Circular`** | **1 y 2** — Carta 3 es Forma 1; Carta 55 es Forma 2 |
| `Circular Concrete`, `Circular CM` | 1 |
| `Rect. Box 3/4" chamf. Conc.`, `Rect. Box Top Bev. Conc.`, `Rectangular Concrete`, `Ellipital Face` | 2 |

La misma geometría vive en las dos formas, y la misma forma cubre geometrías distintas. Una
prohibición sobre geometrías **no puede** ser la regla que separa las formas.

> **Por qué se corrige aquí y no en una nota al pie.** La enunciación vieja la escribió esta
> hoja, la repitió el comentario de la cita `HDS5_3ED.A.3#FORMAS` en `normativa/citas.py`, y
> C3 la copió a tres sitios de código creyendo que verificaba —incluido un docstring que
> declaró «releído entero»—. Es una cita que **dice algo que la fuente no dice**, propagada
> por cuatro archivos: exactamente lo que `NOR-PUE-01` dejó por escrito sobre el numeral que
> vivía en seis sitios como seis cadenas independientes. C4 y C5 citan esta regla.

**#6 — La Tabla Nº 09 NO tiene fila de cajón, y el vacío es DE FILA, NO DE GRUPO.** El
grupo «A. CONDUCTO CERRADO CON ESCURRIMIENTO PARCIALMENTE LLENO» ya cubre al marco por su
propio título: un cajón es un conducto cerrado. Lo que falta es la fila. De las siete
subfilas de «a. Concreto», seis dicen «tubo» y la séptima —`afinado`— no dice nada de
forma. **Esto hace la analogía más estrecha que la del HDPE**, que sí estaba fuera de la
tabla entera: aquí el conducto está dentro del grupo y solo falta su acabado. El n de
Manning del marco se cubre con un criterio `[N→]` cuya justificación tiene que declarar
las dos cosas — que el grupo aplica y que la fila no existe — y no puede copiar el
argumento de `n_manning_hdpe` tal cual.

**#7 — La Tabla Nº 10 SÍ sirve tal cual, y no se le crea criterio.** Clasifica por **tipo
de revestimiento** («Concreto 3.0 – 6.0 m/s»), no por forma. V3 no se toca y **no** se
abre un `v_max_cajon`: sería inventar un vacío que no existe.

**#8 — La fila de γ_EV del cajón es «Pórticos rígidos» (1.35/0.90) — Y ES UNA ELECCIÓN, NO
UNA LECTURA DE LA TABLA.** Las dos mitades van juntas, porque quedarse con una sola es lo que
esta regla hacía mal: estaba escrita como si la tabla impusiera la fila.

- **No se refuta:** verificado que **ninguna fila encaja mejor**. El único «cajón» de la Tabla
  2.4.5.3.1-2 es *«Alcantarillas cajón **metálicas**»*, que cuelga de «Estructuras flexible
  enterradas» — la categoría **opuesta** a un marco de concreto —, y no hay ninguna fila que
  diga alcantarilla de concreto, cajón ni vaciado in situ. Confirmados los cuatro números:
  «Estructura rígida enterrada» **1.30 / 0.90** y «Pórticos rígidos» **1.35 / 0.90**.
- **No se sostiene:** **ninguna fuente define** esas dos filas. Barridas las 673 páginas del
  Manual de Puentes, fuera de la propia tabla las únicas apariciones son un párrafo de
  estructuras de contención (impresa 103) y un detalle de armadura (impresa 212), y **ninguno
  clasifica una alcantarilla**. La frontera entre las dos filas es **lectura del proyectista**.

Es `[A]` legítimo y así está etiquetado en `factores_carga_aashto`; lo que **no** corresponde es
imprimirlo con `class="fuente"`. Por eso C7 abre `F5.V7_FILA`, un `Fundamento` propio con verbo
`DEFINE`, separado del de V7: que haya que verificar la flotación es EXIGENCIA de tres
numerales, y a qué fila pertenece esta obra no lo dice nadie. Lo más cercano a un apoyo textual
está en AASHTO y **no prescribe**: el comentario C3.11.7 habla de *«top slab of culverts and
frames»*, tratando alcantarillas y pórticos como una familia.

**#9 — RETIRADA POR LA FUENTE PRIMARIA. NO era una regla pendiente: estaba MAL ENUNCIADA
desde que se escribió.** Decía: *«En `cobertura_minima_aashto` vuelve el segundo término
`B'c/8`; el criterio lo omite porque en un conducto circular `B'c = Bc`, y para un cajón deja
de valer»*. La primera mitad es cierta y la segunda no lleva a donde decía, porque **la tabla
entera no aplica a un marco**. Verificado contra AASHTO LRFD 9ª ed. por `verificador-normativo`
(C7, punto 0), con la tabla leída **renderizada** —el volcado lineal pierde la prima de `B'c`—:

- **No hay fila de cajón de concreto.** Las dos filas de concreto de la Tabla 12.6.6.3-1 dicen
  `Reinforced Concrete **Pipe**` (12-22 / PDF 1660). La fila `Structural Plate **Box**
  Structures` es **metálica**, y su celda de cobertura dice *«1.4 ft. as specified in Article
  12.9.1»* — o sea que **sí** da cobertura, y además remite. Esta frase decía «ni siquiera da
  cobertura» hasta que la auditoría adversarial de C7 la refutó sobre la propia página: el
  hecho negativo no cambia —esa fila es metálica y no cubre a un marco de concreto—, pero se
  sostiene por lo que la fila **es**, no por un vacío que no tiene.
- **`B'c` se define «of pipe», no «of the structure».** *«B′c = out-to-out vertical rise of
  **pipe** (ft)»* frente a *«Bc = outside diameter or width of **the structure** (ft)»*
  (12-21 / PDF 1659). La asimetría es del documento. Y `B'c` **no está definido para sección
  rectangular** en ninguna de las 110 páginas de la Sec. 12.
- **El «whichever is greater» vive en la CELDA**, con **una sola ocurrencia** en toda la
  Sec. 12. Ningún articulado lo impone, de modo que sólo alcanza lo que alcanza su fila.
- **12.11 es el artículo de cajones** (*«REINFORCED CONCRETE CAST-IN-PLACE AND PRECAST BOX
  CULVERTS…»*, 12-68) y **no remite a 12.6.6.3 ni lo excluye**. Cuidado con el falso amigo
  **12.11.5.4 «Minimum Cover for Precast Box Structures»** (12-74): su cuerpo entero es *«The
  provisions of Article 5.10.1 shall apply»*, y 5.10.1 es `Concrete Cover` — **recubrimiento de
  concreto sobre la armadura**, no altura de relleno. Título correcto, pregunta equivocada.

**Traer `B'c/8` a un cajón sería aplicar una fila rotulada «Pipe» a algo que no lo es**, que es
el defecto que este proyecto declara no cometer. **AASHTO LRFD 9ª no fija cobertura mínima de
suelo para un cajón de concreto vaciado in situ**: lo único que fija es qué hacer cuando NO hay
cobertura (*«If soil cover is not provided, the top of precast or cast-in-place reinforced
concrete box structures shall be designed for direct application of vehicular loads»*, 12-22).

#### La #9 estuvo mal enunciada por DOS motivos distintos, y ésta es la segunda corrección

**Conviene decirlo con ese filo, porque es la segunda vez que se corrige la misma regla y la
tercera persona que la lea no tiene por qué volver a empezar.** No fue un error con dos
síntomas: fueron dos errores, cometidos por dos personas, en dos momentos, y sobre la misma
frase.

- **Motivo 1 — el de quien escribió la regla (§6, antes de C5).** Se escribió creyendo que **al
  criterio le faltaba un término**: que `cobertura_minima_aashto` había dejado fuera el
  `B'c/8` y que para un cajón había que devolverlo. Es la corrección que C7 refutó en el punto
  0: no falta ningún término, porque **la fila entera es de `Pipe`** y no hay de dónde
  devolverlo.
- **Motivo 2 — el de C5, y es OTRO.** C5 midió *«un marco de 3.00 × 1.50 m: el código exigiría
  0.3048 m y la tabla exige 0.4125 m»* y llamó a ese 0.4125 **«el segundo término `B'c/8`»**.
  No lo es. Con `t = 0.15` ese marco tiene `Bc = 3.30` y `B'c = 1.80`, de modo que
  **`3.30/8 = 0.4125` es el PRIMER término, `Bc/8`**, y `B'c/8 = 0.225` es **el menor de los
  tres números en juego**. C5 midió el número correcto y lo llamó por el nombre del otro.

**Y los dos motivos llevan a arreglos distintos, que es por lo que separarlos no es pedantería.**
Del motivo 1 sale el vacío declarado. Del motivo 2 sale algo que el motivo 1 no habría
encontrado nunca: **lo que le faltaba al código no era el término omitido, sino que al único
término que conserva le entraba la dimensión equivocada**. `M7` recibía un escalar `D` que en un
marco vale la ALTURA, y `diametro_exterior` lo convertía en `H + 2t = B'c`, metido en la ranura
de `Bc`. Medido: para ese marco la cobertura salía **0.3048 m y sin que el ancho entrara
siquiera en el cálculo** —`B` no era argumento de la función—. Por eso el arreglo de C7 son
**dos piezas y no una**: el vacío declarado (punto 4) y `M7` llevando la `Seccion` en vez del
escalar (punto 5). Con sólo la primera, un marco habría seguido midiendo su cobertura sobre el
canto.

**Lo que la sustituye:** por la regla 3 de §15.1 —el vacío se abre donde el valor sale de una
tabla cuyas filas enumeran un objeto que el marco no es— C7 abre `cobertura_minima_cajon` como
`[A]` sin valor, con su `AfirmacionNegativa` que fija el barrido. **La afirmación falsa estaba
repetida en SIETE sitios de tres archivos** y la medición que la acompañaba en dos; el censo
está en §16.12.

**#10 — `MD._motivo_sin_candidatos` no se borra: se estrecha.** Y
`M5.v6_material_solido_arrastre` deja de ser trivial en cuanto exista multibarril: su
docstring ya lo avisa. Mientras N esté fijado en 1 por criterio declarado, V6 sigue
valiendo y **hay que decirlo en el criterio**, no darlo por hecho.

**#11 — `ke_entrada` = 0.5 es de TUBO, y para el cajón el número puede coincidir pero la
cita no.** Su campo `fuente` lo ata explícitamente al bloque «Pipe, Concrete» de la Tabla
C.2, fila «Square-edge» **sangrada bajo el rótulo de agrupación «Headwall or headwall and
wingwalls»** — el propio criterio documenta que la fila suelta, sin su encabezado, pierde
la condición. El bloque «Box, Reinforced Concrete» tiene once filas propias, con cuatro
rótulos de aletas y siete valores.

**Y aquí está la trampa, que es peor que un valor equivocado.** Para la embocadura que el
proyecto adopta —cabezal a ras, sin aletas (Sec. 9.1 de la v8: «tubo a ras del muro (*square edge*)»)—
la fila del cajón es «Headwall parallel to embankment (no wingwalls) → Square-edged on 3
edges» y vale **0.5 también**. El número coincide; **lo que no coincide es la procedencia**,
porque `resolucion` apunta a `fila_id='concreto_headwall_square_edge'`, del bloque de tubo.
Es exactamente el precedente `NOR-HID-01`: *el número es defendible y la cita no lo era*.
**Y la coincidencia hace el defecto PEOR, no menor:** un valor que acierta por casualidad
no falla nunca de forma ruidosa, de modo que nadie lo comprueba, **mientras la cita sigue
siendo falsa**. Quien lea esta regla sin leer §15 tiene que salir sabiendo esto.

**Lo que lo hace peligroso es que no se detiene.** El criterio tiene `valor=0.5`,
`etiqueta="C"`, `nivel=NIVEL_PERFIL` y **`sensibilidad=None`**: con un cajón corre el
control de salida sin bloqueo, sin ventana y sin nada que lo señale en la memoria. Y en
cuanto `embocadura_cajon` declare **aletas** —que es lo que la Lámina Nº 03 dibuja— el
valor deja de coincidir: 0.4 con aletas a 30°–75°, 0.5 a 10°–25° y **0.7 con aletas
paralelas**. Con 0.5 → 0.7 y **V = 3 m/s**, `H` sube `0.2·V²/2g` = **0.092 m** de carga
que el cálculo no vería, contra V4 y contra el tamizado de 7.A.

**Y arrastra una premisa muerta.** `T_HDS5_C2.alcance` está `Acotada` con la razón «el
catálogo de conductos de la Sec. 3.2 **no ofrece sección cajón**» — exactamente la premisa
que C5 destruye. Un `Acotada` que describe un alcance que ya no es el suyo es el
antipatrón de §12.

C5 tiene que abrir `ke_entrada` por forma, emparejado con la fila que `embocadura_cajon`
declare. Las dos decisiones se mueven juntas con la embocadura de Sec. 9.1, igual que ya
lo hacen la carta de HDS-5 y el detalle del cabezal.

> **Dos cifras de esta regla las corrigió CP contra la fuente, y conviene saber cuáles.**
> El parche v2 escribía «once filas propias, **de 0.4 a 0.7** según aletas y borde»: leído
> sobre la pág. impresa C.6 (PDF 216), los siete valores del bloque van de **0.2 a 0.7**
> —0.4–0.7 es el rango de las variantes *square-edged at crown* solamente—. Y escribía los
> 0.09 m sin la velocidad: `0.2·V²/2g` no es un número hasta que se dice **V = 3 m/s**.
> Un umbral sin su condición es lo que esta misma regla denuncia.

**#12 — `Seccion` tiene DOS parametrizaciones y NO son intercambiables. La canónica es la
del parámetro propio.** La añadió C1 y la va a pisar C4.

`Seccion` expone la geometría por dos vías:

| Vía | Miembros | Estado |
|---|---|---|
| **Por parámetro propio — CANÓNICA** | `bracket_llenado()`, `geometria_en(llenado)`, `ancho_superficial_en_llenado(llenado)` | La que consumen M3 y M4. Es la que resuelve Brent |
| **Por tirante — de lectura** | `area(y)`, `perimetro(y)`, `ancho_superficial(y)` | **TRES consumidores desde EXT-3: dos dentro de `SeccionRectangular.geometria_en`** *(medido en C4; hasta entonces eran cero)* **y uno en `M4.velocidad_de_salida`** *(EXT-3: el área al TW para la velocidad de salida de HDS-5 3.1.6, y el TW es un tirante sin `Geometria`; las áreas crítica y llena de esa misma función salen de la vía canónica)*. Es el vocabulario de la Sec. 4.1 |

> **La celda decía «cero consumidores» y C4 le dio dos.** Los dos están en el único sitio
> donde esta vía no puede equivocarse — `SeccionRectangular.geometria_en`, donde el
> parámetro propio **es** el tirante y las dos vías coinciden bit a bit —, y **están
> censados**: `tests/test_seccion_rectangular.py::test_la_via_por_tirante_no_gana_consumidores_sin_declararlos`
> barre el AST de `src/`, `cli.py` y `gui/` y falla si aparece un tercero sin declararlo.
> El censo lo obligó la auditoría de C4: hasta entonces la regla la vigilaba **un
> comentario**, y el auditor demostró que no bastaba — sustituyó `g.A` por
> `seccion.area(g.y)` en `M4._pasos_hidraulicos`, ocho líneas debajo del comentario que
> dice que eso *«es exactamente lo que la regla vinculante #12 existe para impedir»*, y la
> suite quedó **en verde**. Es la propia regla cumpliéndose sobre sí misma: «no se detecta
> mirando».

**Por qué la canónica es la del parámetro propio, y no la del tirante** —que es la que
«se lee mejor» y por eso es la trampa—:

1. **Es la que conserva los números.** En la circular el parámetro propio es θ y Brent
   resuelve sobre θ. Pasar el solver al tirante mueve la raíz en los últimos bits y con
   ella todo lo que cuelga de ella: es un cambio de método numérico, no un refactor.
2. **`geometria_en()` devuelve A, P, R e y calculados de una vez y mutuamente
   consistentes.** La vía por tirante entrega piezas sueltas, y cada pieza vuelve a
   derivar θ desde y por su cuenta: tres viajes de ida y vuelta por una inversa mal
   condicionada donde antes había uno solo, directo.
3. **No es una vía «circular».** En la rectangular el parámetro propio **es** el tirante,
   de modo que `geometria_en(y)` es directa y las dos vías coinciden exactamente. Elegir
   la canónica no le cuesta nada al marco.

**La medición que lo sostiene, hecha en C1 y con su grilla declarada.** En la circular,
`area(y)` / `perimetro(y)` / `ancho_superficial(y)` pasan por `theta_desde_tirante(y)`,
que es la inversa **algebraica** de `_tirante_en_theta` pero **no** su inversa en punto
flotante. El error del viaje de ida y vuelta **no está acotado por una constante**: es un
problema de **condicionamiento** que se concentra en los dos extremos del llenado.

| Dónde | Divergencia relativa máxima entre las dos vías |
|---|---|
| `y/D` ∈ [0.10, 0.75] — la ventana de diseño, la que V1 admite | **A 9.7e-16 · P 3.9e-16 · T 4.0e-16** (últimos bits) |
| `y/D` ∈ [0.05, 0.95] | A 1.2e-15 · P 4.6e-16 · T 1.9e-15 |
| `y/D` ∈ [0.01, 0.99] | A 5.2e-15 · P 1.5e-15 · T 8.8e-15 |
| θ = 1e-5 rad (`y/D` ≈ 6e-12) | **P y T: 4.1e-8** |
| θ = 1e-6 rad | **P y T: 4.4e-5** |
| **Extremo INFERIOR de `bracket_llenado()`** (θ = 1e-9) | **100 %: la vía por tirante devuelve `0.0` EXACTO para P y para T**, donde la canónica devuelve D·5e-10 |
| **Extremo SUPERIOR** (θ = 2π − 1e-9) | **P: 1.5915e-10 relativo — NO se anula.** `T` cae a 2.45e-7 de la canónica (6.6 órdenes) y **tampoco llega a cero** |

> **Esta enunciación decía de más, y la corrigió C4 con su medición.** La tabla decía «en
> los **dos** extremos … devuelve `0.0` exacto para P y para T», y eso vale **entero en uno
> solo**. Medido sobre **siete diámetros de 0.30 a 3.00 m**, no sobre uno:
>
> | | extremo INFERIOR (θ = 1e-9) | extremo SUPERIOR (θ = 2π − 1e-9) |
> |---|---|---|
> | `perimetro(y)` | **`0.0` exacto en los siete** | **1.5915e-10 relativo en los siete** — no se anula |
> | `ancho_superficial(y)` | **`0.0` exacto en los siete** | 2.45e-7 de la canónica en los siete — no llega a cero |
>
> Para D = 0.90: en el superior `y = D` exactamente, `theta_desde_tirante` devuelve 2π y el
> perímetro sale 2.827433388230814 frente a los 2.8274333877808138 de la canónica — los
> últimos bits —, mientras `T` da 1.1021821192326179e-16 frente a 4.500001474513789e-10.
> **La razón de que el inferior sí se anule y el superior no** es que en el inferior
> `y ≈ 0` y la inversa devuelve `theta = 0`, con lo que P = D·0/2 y T = D·sen(0) son **cero
> por construcción**; en el superior la inversa devuelve 2π y P = πD, que es el perímetro
> completo y verdadero.
>
> **La consecuencia no cambia ni un ápice** —el cero exacto está en el extremo
> **inferior**, que es de los primeros puntos donde Brent evalúa, y `T` es el
> denominador de `A³/T`—, pero el enunciado sí, y se corrige por la misma razón por la
> que se corrigió la #5 en C3.5: **una regla vinculante que dice de más se deja de creer
> entera**, y ésta la cita C5. La medición está fijada en
> `tests/test_seccion_rectangular.py::test_que_coincidan_en_el_marco_no_las_hace_intercambiables`
> y en el docstring de `modelos.Seccion`; el docstring de `SeccionRectangular` llevaba una
> **tercera copia** del enunciado viejo y se corrigió también.

Grilla: 8 diámetros de 0.30 a 3.00 m; las filas de rango, sobre 20 000 ángulos repartidos
en `bracket_llenado()` (73 896 a 139 592 puntos según la ventana); las tres últimas, sobre
el punto exacto. **La cota depende de la grilla y por eso se da por tramos y no como un
número suelto**: una malla más fina encuentra siempre un punto peor cerca de los extremos.

**Lo que esto significa en la práctica, y es peor que una deriva.** El último renglón no
es un error pequeño: es la vía por tirante devolviendo **cero** donde la vía por θ devuelve
un positivo. Y `T` es exactamente el denominador de `A^3/T` en
`M4_control._residuo_critico`. Quien reescriba el residuo sobre `seccion.ancho_superficial(y)`
no introduce un 1e-12: **divide por cero en el extremo inferior del bracket**, que es de los
primeros puntos donde Brent evalúa — reintroduciendo la clase de fallo que `SIS-G-02`
cerró y que el propio módulo documenta haber esquivado.

**La regla, en dos líneas:**

- El valor que ya viene en un `Geometria` —`g.A`, `g.P`, `g.T`, `g.R`— **no se recalcula**.
  Sustituir `g.A` por `seccion.area(g.y)` es el error que esta regla existe para impedir.
- La vía por tirante solo puede usarse donde el llamador tenga **un tirante y ningún
  `Geometria`**, y nunca dentro de un solver ni cerca de los extremos del llenado.

En el centro del rango las dos vías **coinciden bit a bit** (θ = π: divergencia 0.0
exacta en A, P y T), de modo que **una comprobación puntual las aprueba**. Ése es el
motivo de que esto sea una regla vinculante y no un comentario: no se detecta mirando.

---

## 7. Las cinco trampas que este trabajo va a destapar

1. **El refactor bajo 1538 tests.** `collected = passed + skipped` y hay cuatro
   configuraciones de entorno (PyMuPDF × ventana Tk). El número que se reporta es un
   **par**, leído de `origin/main`, con el entorno declarado.
2. **`tests/test_sin_literales.py` rechaza cualquier literal nuevo** fuera de
   `constantes_normativas.py`, `criterios_adoptados.py` y `datos_sitio.py`. Los literales
   de fórmula transcrita van marcados `# literal-ok: <razón>`. El barrido corre sobre el
   **AST**: un símbolo en un comentario no lo satisface.
3. **La memoria la emite el cálculo.** Ver §4.5. Un paso sin `por_qué` no se construye, y
   un umbral sin `cita_id` tampoco.
4. **Ningún texto literal se transcribe dos veces.** Sale de `Registro.textos_literales()`.
5. **`test_cierre_perfil.py` corre el pipeline y contrasta lo invocado contra
   `Criterio.nivel`.** Un criterio que una corrida `--alcance perfil` invoque y esté
   marcado `NIVEL_EXPEDIENTE` rompe la suite. Todo `[A]` de perfil necesita `sensibilidad`
   y `resolucion`, tenga valor o no.

---

# PARTE II — EJECUCIÓN CON CLAUDE CODE

## 8. Preparación, antes de la primera sesión

1. **El contenedor de sesión arranca sin dependencias.** CN tuvo que instalarlas para
   poder correr la suite. Deja resuelto, o instruye en el prompt, `numpy`, `scipy`,
   `pytest` y **`pymupdf`**. Sin PyMuPDF los 32 tests de `test_normativa_pdf.py` se
   saltan y las transcripciones de C2 pasarían sin verificar.
2. Guardar la salida de `python3 cli.py tests/ejemplo_puntos.csv --luz 2.75 --alcance
   perfil` y el par `passed / skipped` leído de `origin/main`. Es la línea base contra la
   que C1 se mide con un diff.
3. **CN va primero.** Es la sesión que contesta qué numeral sostiene cada paso del
   procedimiento cuando la sección es un marco. Sin ella, C5 escribe criterios cuya
   justificación habría que rehacer.
4. **La configuración de referencia de este plan es «PyMuPDF sí / ventana Tk no»**, que
   da `1536 passed / 2 skipped` (collected 1538). Es la que midió CN. Cualquier sesión
   que reporte otro par tiene que decir con qué configuración corrió, no solo el número.

**Convención de commit:** `familiaC(Cn): resumen — símbolos tocados`. Una tarea no está
terminada hasta que su trabajo está en `origin/main`; el conteo de tests se lee de ahí.

---

## 9. Tabla maestra de sesiones

| Sesión | Trabajo | Frente | Modelo | Esfuerzo | Plan mode | Estado |
|---|---|---|---|---|---|---|
| **CN** | Procedimiento normativo del marco | F0 | Opus 5 *(corrida real; el plan proponía Fable 5.1)* | max | sí | **Cerrada** — `e2da067`, PR #2 |
| **C0** | Censo de acoplamiento y línea base | — | Sonnet 5 | high | no | |
| **C1** | Refactor de sección, sin cambiar ningún número | F1 | Opus 5 | **ultracode** | sí | |
| **C2** | Registro normativo del cajón (Tabla A.1 y C.2) | F2 | Opus 5 | **xhigh** | sí | |
| **C3** | HDS-5 Forma 2 en M4 | F1+F2 | Opus 5 | high | sí | |
| **C4** | `SeccionRectangular`: hidráulica del marco | F1 | Opus 5 | xhigh | sí | |
| **C5** | Catálogo, criterios y verificaciones del cajón | F3 | Opus 5 | xhigh | sí | |
| **C6** | Entradas: CSV, CLI, variables, dominios | F5 | Sonnet 5 | high | no | |
| **C7** | Camino a perfil: M7, M8 y V7 | F4 | Opus 5 | high | sí | |
| **C8** | Reporte, GUI, corrida completa y cierre | F5 | Opus 5 | ultracode | no | |

> **Nota de calibración, medida y no supuesta.** CN corrió con Opus 5 a `max` en lugar de
> Fable 5.1 a `high`, y salió bien: cuatro `verificador-normativo` en paralelo, cuatro
> autocorrecciones antes de cerrar y una refutación propia retirada (R-5). Para las
> sesiones de volumen (C2, C8) **no repitas `max`**: cuesta sin dar más que `xhigh`, que
> es lo que `ultracode` ya envía.

**Por qué este reparto.** El modelo es aproximadamente *cuán capaz* y el esfuerzo
aproximadamente *cuán exhaustivo*: el esfuerzo no controla solo el tiempo de pensamiento,
sino cuánto trabajo hace Claude en total — cuántos archivos lee, cuántas herramientas usa
y cuánto verifica antes de volver a ti. En Opus 5 y Fable 5.1 el default es `high` y se
ajusta desde ahí. `ultracode` no es un nivel del modelo sino un ajuste de Claude Code:
envía `xhigh` y además orquesta flujos dinámicos, que es lo que quieres en C1 y C8, las
dos sesiones de amplitud multiarchivo.

Fable se reserva para **CN** y solo para CN: es la única sesión cuyo valor está en
reconocer qué numeral sostiene qué, no en ser exhaustiva. C2, que parece el candidato
obvio por ser normativa, es en realidad volumen de transcripción con verificación contra
PDF: eso es exhaustividad, y se resuelve con Opus a `xhigh` más el subagente
`verificador-normativo`.

**Cómo corregir sobre la marcha.** Si Claude tenía el contexto, se esforzó y aun así se
equivocó, sube de modelo. Si falló por saltarse un archivo, no correr los tests o no
verificar su trabajo, sube el esfuerzo.

**Los subagentes ignoran el nivel de la sesión.** `effort` en el frontmatter de un
subagente sobrescribe el de la sesión, así que `verificador-normativo` y
`auditor-adversarial` corren a `opus` / `high` aunque tú bajes la sesión a Sonnet. Por eso
C0 y C6 pueden ir con Sonnet sin perder rigor normativo.

---

## 9-bis. Cláusula normativa común

**Pégala al final de los prompts de C1 a C8.** CN ya la contiene desarrollada.

```
CLÁUSULA NORMATIVA (aplica a toda esta sesión):

1. Antes de aceptar cualquier valor [N] o [N->] que toques o crees, invocá el
   subagente `verificador-normativo` sobre su cita. No es opcional: su
   frontmatter existe para esto.

2. Todo procedimiento que apliques al marco tiene que decir QUÉ NUMERAL lo
   sostiene, y la respuesta sale de §15 de docs/ruta_familia_c.md, que cerró la
   sesión CN. Si lo que necesitás no está ahí, PARÁ y decilo: no lo apliques
   "porque es lo que se hace para el circular".

3. CONTRATO DE MEMORIA (§4.5 de docs/ruta_familia_c.md). Nada de lo que agregues
   puede quedar invisible en el reporte:
   - toda función de cálculo nueva emite su PasoDeMemoria con por_qué de un
     Fundamento, fórmula con cita_id, sustitución con procedencia de cada valor,
     umbral con su carácter en la fuente y veredicto con margen
   - todo criterio nuevo aparece en bloque_criterios con etiqueta, concepto,
     fuente, sensibilidad y resolución
   - todo criterio que cubra un vacío normativo verificado lleva
     `vacio_verificado`, o NO SALDRÁ en bloque_acotaciones
   - todo umbral que el numeral RECOMIENDA y el proyecto endurece lo declara,
     para que salga en bloque_umbrales
   - toda frase entrecomillada sale de Registro.textos_literales(), nunca
     copiada a un docstring
   - lo que la fuente DICE, lo que el proyecto LEE y lo que el proyecto HACE van
     separados (NOR-HID-04)

4. Al cerrar, reportá el DEFECTO CONTRA docs/hoja_de_ruta_alcantarillas_v8.md:
   qué tendría que decir la v8 sobre el marco y no dice. NO la edites — es la
   fuente normativa única y M11 la localiza por patrón de nombre. Acumulá los
   defectos en §15 de docs/ruta_familia_c.md, con el símbolo del código donde la
   discrepancia se ve.

5. Antes de cerrar, invocá el subagente `auditor-adversarial` sobre tu propio
   trabajo y reportá qué encontró, lo cierre o no.
```

---

## 10. Los prompts

### CN · Procedimiento normativo del marco

**Fable 5.1 · `high` · plan mode SÍ.** Ninguna otra sesión decide tanto con tan poco
código. Va primero.

```
Lee CLAUDE.md, docs/ruta_familia_c.md (§3, §4.5 y §6) y los num. 4.1.1.3.1 a
4.1.1.3.7 de normas/Hidrología, Hidráulica y Drenaje (Versión Libro).pdf.

No escribas código de cálculo. Esta sesión decide si el procedimiento de diseño
que el proyecto aplica hoy a un conducto circular está sostenido por la norma
cuando la sección es un marco de concreto.

1. Fase por fase (2, 3, 4, 5, 6, 7), y paso por paso dentro de cada una, decí:
   - qué numeral lo sostiene
   - si ese numeral habla de "alcantarilla" en general, de "tubería", o de
     "marco / sección rectangular"
   - si aplica al cajón DIRECTAMENTE, POR ANALOGÍA declarable, o NO APLICA
   - qué etiqueta le corresponde en consecuencia: [N], [N->] o [A]
   Usá `verificador-normativo` para cada cita. Anotá página impresa y página PDF,
   que no son la misma.

   Presta atención especial a estos cuatro, que son los que deciden:
   - 4.1.1.3.4 a) elección de tipo y sección: nombra el marco de concreto como
     tipo común, dice que las secciones usuales son "circulares, rectangulares y
     cuadradas", recomienda el marco con suelos de fundación de mala calidad, y
     EXCEPTÚA los cruces de canal de riego del piso de 0.90 m
   - 4.1.1.3.6 Manning y velocidades: comprobá si la Tabla Nº 09 tiene fila de
     cajón (yo sostengo que NO: el subgrupo "a. Concreto" trae solo filas de
     "tubo") y si la Tabla Nº 10 clasifica por revestimiento y no por forma
   - 4.1.1.3.7 b) borde libre: comprobá si dice "altura, diámetro o flecha"
   - 4.1.1.3.7 c) protección de salida (d50 de Laushey): si es función solo de V

2. Lámina Nº 03 de los Anexos. Una de sus figuras se titula "ALCANTARILLA TIPO
   MARCO DE CONCRETO EN CRUCE DE CANAL DE RIEGO". Verificá que existe y en qué
   página, y evaluá si debe entrar al registro normativo como respaldo del tipo
   de estructura de la Familia C. Hoy no está citada en ninguna parte del repo.

3. Sec. 3.1 de la hoja de ruta dice "suelo de fundación deficiente -> orientar a
   marco de concreto", y el num. 4.1.1.3.4 a) lo respalda. La columna
   `sucs_fundacion` del CSV se carga, se valida y NO LA LEE NINGÚN MÓDULO.
   Evaluá si ese numeral es su primer consumidor y qué haría falta para cablearlo.
   No lo cablees en esta sesión.

4. LA PREGUNTA QUE MÁS IMPORTA. Sec. 2.3 dice que la Familia C "no puede alterar
   la rasante hidráulica ni el borde libre del canal". Difiriendo VC1 (§13), el
   marco se dimensionará por V1/V4/V4b, que es el criterio de una alcantarilla de
   paso, NO el de un cruce de canal. Eso es admisible a nivel de perfil solo si se
   DECLARA. Proponé el texto exacto de esa declaración y por qué vehículo del §4.5
   sale en la memoria — mi lectura es que es una `Interpretacion` más una entrada
   de acotaciones, pero decidilo vos y justificalo.

5. Redactá los `Fundamento` de normativa/fundamentos.py que las sesiones C3, C4 y
   C5 van a necesitar para el `por_qué` de sus pasos. Recordá que el `verbo` de un
   Fundamento tiene que estar sostenido por el `caracter` de alguna de sus citas:
   no se escribe "la norma obliga a" encima de un párrafo que dice "se recomienda".

Entregable: §15 de docs/ruta_familia_c.md, con (a) la tabla numeral-por-paso, (b)
los Fundamento redactados, (c) la declaración del punto 4, y (d) la lista de
defectos abiertos contra docs/hoja_de_ruta_alcantarillas_v8.md.

Criterio de salida: ningún paso del procedimiento queda como "se aplica igual" sin
numeral o sin analogía declarada. Invocá `auditor-adversarial` sobre tu propio
resultado antes de cerrar.
```

---

### C0 · Censo de acoplamiento y línea base

**Sonnet 5 · `high` · sin plan mode.** Amplitud mecánica; el esfuerzo alto es lo que hace
que no se salte archivos.

```
Lee CLAUDE.md, docs/ruta_familia_c.md (§1, §2, §6 y §15) y la Sec. 2.3 y la Fase 8
de docs/hoja_de_ruta_alcantarillas_v8.md.

No escribas código de cálculo en esta sesión.

1. Reproduce y documenta el estado de partida de la Familia C:
   - corre `python3 cli.py tests/ejemplo_puntos.csv --luz 2.75` y anota dónde se
     detiene C-01 y con qué excepción
   - corre lo mismo declarando Q_m3s, S_conducto y TW_m para C-01 por
     --datos-externos, y anota el bloqueo real
   Cita el símbolo que produce cada uno.

2. GUARDA LA LÍNEA BASE que C1 va a usar como diff: la salida completa de
   `python3 cli.py tests/ejemplo_puntos.csv --luz 2.75 --alcance perfil`, en un
   archivo versionado bajo tests/ o docs/, y el par passed/skipped leído de
   origin/main con el entorno declarado (PyMuPDF sí/no, ventana Tk sí/no).

3. Censo de acoplamiento al diámetro. Barre src/ y lista TODA función y todo
   dataclass que reciba, devuelva o derive un diámetro de conducto. Ancla por
   NOMBRE DE SÍMBOLO, nunca por línea. Usá el subagente `explorador`. Separa en:
   (a) geometría del barril, (b) consumidores de la geometría, (c) presentación.
   Añadí una cuarta columna: si el símbolo emite PasoDeMemoria, cuál.

4. Deja escritas en docs/ruta_familia_c.md, en §14, las dos decisiones de alcance
   con su argumento, para que las sesiones siguientes las lean en vez de volver a
   decidirlas:
   - marco VACIADO IN SITU o PREFABRICADO. normas/ tiene AASHTO LRFD 9a ed. y NO
     tiene ninguna norma de producto de cajón prefabricado (M 259, M 273, ASTM
     C1433/C1577), y la Fase 8 de la hoja de ruta ya dice "diseño completo por
     AASHTO LRFD Sección 5" para el marco.
   - número de celdas: si se fija N = 1 por criterio declarado, o si se abre
     multicelda. Lee la regla vinculante #10 de §6 antes de proponer.
   Si eliges prefabricado o multicelda, di qué trabajo adicional añade a cada
   sesión posterior.

Criterio de salida: ninguna entrada del censo anclada solo a un número de línea, y
la línea base del punto 2 guardada y reproducible.
```

---

### C1 · Refactor de sección, sin cambiar ningún número

**Opus 5 · `ultracode` · plan mode SÍ.** El frente de riesgo. El criterio de éxito es que
**ningún valor cambie**.

```
Lee CLAUDE.md y docs/ruta_familia_c.md (§2, §2-bis, §4.1, §4.5, §5-F1, §7 y §16.3).
§2-bis es el censo que C0 midió: los 59 símbolos que tocan el diámetro, con
cuáles emiten PasoDeMemoria y cuáles tienen localizador en el manifiesto.

Objetivo: introducir la abstracción `Seccion` y hacer que M3 y M4 dejen de saber
qué forma tiene el barril. En esta sesión NO se añade la sección rectangular.
El comportamiento del cálculo tiene que quedar IDÉNTICO, valor por valor.

1. En modelos.py, define el protocolo `Seccion` con la forma de §4.1, y
   `SeccionCircular(D)` como su única implementación. Los literales de fórmula
   transcrita (el 8 de A=(D²/8)(θ−senθ), el 4 de R=D/4, el π del área llena) van
   marcados `# literal-ok: <razón>`.

2. `modelos.Geometria` pasa a llevar la `Seccion` en vez de D + theta sueltos.
   `y_sobre_D` CONSERVA EL NOMBRE y pasa a definirse como y / seccion.altura: lo
   consumen M5.v1_borde_libre, M11._tabla_diseno y las dos plantillas de
   src/plantillas/. Renombrarlo rompe la memoria.

3. Reescribe para que consuman `Seccion` en vez de D:
   M3: area, perimetro, tirante, geometria, _caudal_manning, tirante_normal,
       resolver_manning
   M4: area_llena, radio_hidraulico_lleno, caudal_adimensional,
       _residuo_critico, tirante_critico, _geometria_de_referencia,
       control_entrada, control_salida
   NO toques M3.area_trapecial / perimetro_trapecial / caudal_manning_trapecial /
   tirante_normal_trapecial ni SeccionReceptor: son del receptor, no del barril.
   Y NO toques M4.perdida_carga: figuraba en esta lista y NO recibe ningún
   diámetro — le llega la R ya calculada, como el censo de §2-bis ya había
   medido. No hay nada que migrar ahí. (Corregido en C1: la lista estaba
   desactualizada respecto del propio censo que C0 dejó.)

4. Los PasoDeMemoria que estas funciones emiten tienen que seguir imprimiendo lo
   MISMO: misma fórmula, misma cita, misma sustitución con la misma procedencia,
   mismo umbral con el mismo carácter. Si una sustitución nombraba "D" y ahora la
   magnitud viene de la sección, el rótulo impreso no cambia.
   ATAJO QUE C0 MIDIÓ: toda la traza hidráulica sale de UNA función,
   `M4_control._pasos_hidraulicos`, que construye los tres pasos F4.MANNING,
   F4.CONTROL y F4.HO. No está repartida por el módulo; comprobala ahí.

5. EL MANIFIESTO VA EN COMMIT APARTE DEL REFACTOR. `docs/manifiesto_citas.md`
   ancla por archivo:línea y vos vas a mover cientos de líneas: 12 localizadores
   viven en los tres archivos que reescribís y 23 más en los consumidores que
   arrastrás (§16.3). Regeneralo con
       python3 -m src.normativa.manifiesto --escribir
   y ponelo en su PROPIO commit, después del refactor.
   POR QUÉ, y no es orden por gusto: si van juntos, un rojo de
   test_manifiesto_citas.py NO SE PUEDE ATRIBUIR — puede ser el anclaje corrido
   o puede ser un número que se movió, y tu criterio de salida entero depende de
   poder separar esas dos cosas. CP lo topó con TRES ediciones de docstring:
   rompió cuatro tests y hubo que regenerar 12 localizadores.
   No arregles el anclaje por línea: es un defecto conocido del manifiesto y su
   corrección no es de esta sesión.

Criterio de salida, y es duro:
- tests/fixtures/casos_patron.py en verde SIN tocar un solo valor esperado
- el par passed/skipped idéntico al de C0
- `sh tests/linea_base_familia_c/regenerar.sh` y después
  `git diff --stat tests/linea_base_familia_c/` : VACÍO, los dos archivos.
  La línea base está NORMALIZADA — C0 le quitó los tres campos volátiles, uno de
  ellos un mtime que cambia por clon —, de modo que aquí no se admite "salvo
  marcas de tiempo": el diff es vacío o el refactor movió algo

Si algún caso patrón exige cambiar un número esperado, PARATE y explicá por qué
antes de tocarlo. Un valor que se mueve en un refactor puro es un defecto
introducido, no un ajuste.

[pegar aquí la CLÁUSULA NORMATIVA COMÚN de §9-bis]
```

---

### C2 · Registro normativo del cajón

**Opus 5 · `xhigh` · plan mode SÍ.** Volumen de transcripción con verificación contra PDF.
Ningún cálculo.

```
Lee CLAUDE.md, docs/diseno_registro_normativo.md, docs/manifiesto_citas.md y
docs/ruta_familia_c.md (§4.3, §4.5, §5-F2, §15 y las reglas vinculantes #2, #5 y
#6 de §6).

Requisito de entorno: PyMuPDF instalado. Si tests/test_normativa_pdf.py se está
saltando, PARÁ y decilo: sin él las transcripciones de esta sesión no se verifican
y pasarían en falso.

No toques ningún módulo de cálculo en esta sesión.

1. Tabla A.1 de HDS-5 (normas/hif12026.pdf, pág. impresa A.8, PDF 197). Su objeto
   en src/normativa/tablas.py está declarado `Acotada` con que_queda_fuera = "las
   cartas de secciones cajón, elíptica, pipe-arch, arco y long span". Ensanchá ese
   alcance SOLO al cajón rectangular de concreto y transcribí las filas de las
   Cartas 8, 9, 10, 11 y 12 con sus escalas, sus constantes K, M, c, Y y su
   COLUMNA DE FORMA DE ECUACIÓN. La elíptica, el pipe-arch, el arco y el long span
   SIGUEN FUERA: reescribí `razon` y `que_queda_fuera` para que digan la verdad
   nueva. Un `Acotada` que describe un alcance que ya no es el suyo es un defecto.

2. Tabla C.2 de HDS-5 (coeficientes ke, pág. impresa C.6, PDF 216). Su `Acotada`
   nombra hoy como fuera «Box, Reinforced Concrete» con sus once filas de aletas y
   bordes. Transcribilas y ensanchá el alcance igual que en el punto 1. Ojo con la
   precisión que la propia transcripción ya documenta: el valor 0.5 aparece siete
   veces en esa tabla, en siete filas distintas. Cada fila queda identificada por
   su BORDE, no por su valor.
   Dejá anotado en el reporte de la sesión que el consumidor de esta tabla es el
   criterio `ke_entrada`, que hoy tiene valor 0.5 tomado del bloque «Pipe,
   Concrete», y que C5 tendrá que abrirlo por forma (regla vinculante #11). NO lo
   toques en esta sesión: aquí solo se transcribe.

3. LAS SEIS CITAS DEL MANUAL MTC QUE §15.7 ENUMERA, Y QUE HOY NO EXISTEN. Sin
   ellas, TRES de los ocho Fundamento de §15.7 no se pueden construir y C5 se
   detiene: está medido en §15.7. Sus páginas están en §15.3 y §15.4.
   - `MC_HHD.4.1.1.3.4a#TIPOS` (impresa 71 / PDF 74), DEFINICION
   - `MC_HHD.4.1.1.3.4a#NIVELES` (impresa 72 / PDF 75), PERMISO
   - `MC_HHD.4.1.1.3.4a#MARCO` (impresa 72 / PDF 75), RECOMENDACION
     Ojo: son DOS citas y no una. El párrafo tiene dos caracteres —«pueden
     ubicarse» y «Generalmente, se recomienda»— y `Cita.caracter` es escalar.
   - `MC_HHD.4.1.1.3.4a#MULTIPLES` (impresa 72 / PDF 75), RECOMENDACION
   - `MC_HHD.4.1.1.3.7d` (impresa 80 / PDF 83), EXIGENCIA. Es la única exigencia
     sin número que acota la sección del cajón una vez levantado el piso de 0.90 m.
   - `MC_HHD.LAMINA_03` (impresa 209 / PDF 212), DEFINICION, `metodo=IMAGEN`.
     Es un plano: leerlo por extracción de texto es lo que MetodoDeVerificacion
     existe para obligar a declarar. Cuelga de ella una `AfirmacionNegativa`: la
     lámina NO acota ninguna dimensión —el único token numérico de la página es el
     folio y el número de lámina—, de modo que sostiene el TIPO y ninguna magnitud.
   Y una `Discrepancia` de estado ABIERTA: el cuerpo del Manual describe mal su
   propia Lámina Nº 03 —dice «secciones típicas de alcantarillas tipo marco de
   concreto» (impresa 73) y la primera de sus TRES figuras es tubería metálica
   corrugada—. Es contradicción interna de la fuente primaria, no contra la v8.

4. Tabla Nº 09, dos cosas que faltan y son de esta sesión:
   - transcribí la fila `afinado` del ítem «a. Concreto» del grupo A. Es la única
     del ítem cuyo rótulo no dice «tubo», y por eso es candidata a la analogía del
     cajón (regla #6). C5 elige y declara cuál toma; vos solo la ponés disponible.
   - `constantes_normativas.TABLA_09_FILAS` no remite a
     `DIS-MCHHD-T09-A2-DESPLAZADA`, que sí está declarada en `normativa/tablas.py`.
     Sus valores de A.2 son la lectura CORREGIDA del corrimiento, y quien lea solo
     `constantes_normativas` y abra la página encuentra otros tres números. Una
     línea de remisión; la discrepancia ya existe y NO hay que volver a demostrarla.

5. En modelos.ConstantesHDS5 añadí el campo `forma: int` (1 o 2) y actualizá
   `desde_dict`. Poné Forma 1 en las tres filas circulares existentes: es lo que
   hoy hacen, y así el cambio no mueve ningún número.

6. En constantes_normativas.HDS5_INLET añadí las filas del cajón con la misma
   convención de clave que las circulares ("cajon_concreto_<borde>"), DERIVADAS de
   la transcripción del punto 1, nunca escritas a mano. Es el mismo patrón que
   MANNING deriva de TABLA_09_FILAS.

7. Actualizá docs/manifiesto_citas.md y comprobá test_manifiesto_citas.py.

Criterio de salida:
- test_normativa_pdf.py corre COMPLETO (no saltado) y en verde
- cada fila nueva tiene numeral, página impresa y página PDF verificadas
- el par passed/skipped sube solo por tests nuevos, ninguno rojo
- ningún módulo de cálculo tocado, y ningún número de cálculo movido

[pegar aquí la CLÁUSULA NORMATIVA COMÚN de §9-bis]
```

---

### C3 · HDS-5 Forma 2 en M4

**Opus 5 · `high` · plan mode SÍ.** Corta, y es donde está el error fácil.

```
Lee CLAUDE.md, docs/ruta_familia_c.md (§4.3, §4.5, §15 y la regla vinculante #2 de
§6) y el num. A.2.1 de normas/hif12026.pdf, ecs. (A.1) y (A.2), pág. impresa
A.1-A.2.

1. Bifurcá M4._hw_sobre_D_no_sumergido por `hds5.forma`:
   Forma 1 (la de hoy): HWi/D = Hc/D + K·(q*)^M + Ks·S
   Forma 2:             HWi/D = K·(q*)^M
   LA FORMA 2 NO LLEVA EL TÉRMINO Ks·S. Verificalo vos contra la ec. (A.2) antes
   de escribir la línea, y dejá la cita en el docstring. Copiar la Forma 1 y
   cambiarle las constantes es el defecto que esta sesión existe para evitar.

2. _hw_sobre_D_sumergido (ec. A.3) NO cambia: es común a las dos formas y sí lleva
   Ks·S.

3. La zona de transición entre 3.5 y 4.0 (Q_LIM_NO_SUMERGIDO / Q_LIM_SUMERGIDO,
   escala inglesa a propósito) interpola entre las dos ramas. Comprobá que la
   interpolación sigue siendo correcta cuando la rama no sumergida es la Forma 2.

4. El PasoDeMemoria del control de entrada tiene que IMPRIMIR QUÉ FORMA SE USÓ Y
   POR QUÉ, con su cita. Un lector de la memoria no puede tener que deducirlo. El
   por_qué sale de un Fundamento de normativa/fundamentos.py — de los que CN dejó
   redactados en §15 —, no se escribe en el módulo.

5. Añadí casos patrón para la Forma 2 en tests/fixtures/casos_patron.py,
   calculados A MANO desde la ecuación, nunca desde la salida del código.

Criterio de salida: los casos patrón circulares existentes intactos; al menos un
caso patrón nuevo por rama (Forma 2 no sumergida, transición, sumergida); y la
memoria de un punto que use Forma 2 imprime la forma, su cita y su por_qué.

[pegar aquí la CLÁUSULA NORMATIVA COMÚN de §9-bis]
```

---

### C4 · `SeccionRectangular`: la hidráulica del marco

**Opus 5 · `xhigh` · plan mode SÍ.**

```
Lee CLAUDE.md y docs/ruta_familia_c.md (§4.1, §4.2, §4.5, §15 y las reglas
vinculantes #3, #4 y #12 de §6). La #12 es de C1 y es la que más caro sale
en esta sesión: leela antes de escribir la primera línea.

0. LA VÍA CANÓNICA ES LA DEL PARÁMETRO PROPIO, NO LA DEL TIRANTE (regla #12).
   `Seccion` expone la geometría por dos caminos y NO son intercambiables:
     - CANÓNICA, la que consumen M3 y M4 y sobre la que resuelve Brent:
       `bracket_llenado()`, `geometria_en(llenado)`,
       `ancho_superficial_en_llenado(llenado)`
     - DE LECTURA, hoy con CERO consumidores en producción:
       `area(y)`, `perimetro(y)`, `ancho_superficial(y)`
   `SeccionRectangular` implementa LAS DOS. Su parámetro propio ES el tirante,
   así que para el marco las dos coinciden exactamente y no hay nada que elegir.
   PRECISAMENTE POR ESO ES LA TRAMPA: vas a ver que en la rectangular
   `geometria_en(y)` y `area(y)` dan lo mismo, y la conclusión natural —
   "entonces M3 y M4 pueden llamar a la vía por tirante y queda más legible" —
   ES FALSA PARA LA CIRCULAR y mueve todos sus números. En la circular esa vía
   pasa por `theta_desde_tirante`, que está MAL CONDICIONADA en los extremos: en
   los dos extremos de `bracket_llenado()` devuelve 0.0 exacto para P y para T, y
   T es el denominador de A^3/T en `M4_control._residuo_critico`. No es una
   deriva de 1e-12: es una división por cero donde Brent evalúa primero.
   Lo que NO podés hacer en esta sesión, aunque parezca una simplificación:
     - reescribir M3 o M4 sobre `area(y)` / `perimetro(y)` / `ancho_superficial(y)`
     - recalcular con esos métodos un valor que un `Geometria` YA trae
       (`g.A`, `g.P`, `g.T`, `g.R`)
     - pasar el solver de la circular de theta al tirante
   Si creés que alguna de las tres hace falta, PARÁ y explicá por qué antes de
   tocarla: el criterio de salida de esta sesión incluye "todo lo circular
   intacto", y `sh tests/linea_base_familia_c/regenerar.sh` lo comprueba.

1. Implementá `SeccionRectangular(B, H)` según §4.1. MODELA UNA CELDA: los
   coeficientes de HDS-5, el radio hidráulico y el control de entrada son POR
   BARRIL. El número de celdas no entra en la sección; se reparte el caudal fuera.
   Dejá esa razón escrita en el docstring de la clase.

2. Tirante crítico cerrado: y_c = (q²/g)^(1/3) con q = Q/B. No uses brentq: para
   la rectangular la solución es exacta. El exponente 1/3 y el 2 del cuadrado van
   marcados `# literal-ok`.
   La guardia de finitud va a la SALIDA del cálculo, con la forma que fijó
   MAT-D13: umbral MEDIDO (nunca un != 0 genérico), condición escrita en positivo
   y negada (un NaN es falso frente a <= igual que frente a >), y mensaje que
   nombra al PAR culpable. Si desborda, LimiteNumericoError.

3. Comprobá que M3.tirante_normal converge para la rectangular. Manning es
   monótono en y para esta sección; si el resolutor por Brent que usa la circular
   no encaja, decilo y proponé el cambio en vez de forzarlo.

4. caudal_adimensional con la sección: q* = Ku·Q / (A_llena · √altura), donde
   `altura` es la altura INTERIOR del barril (el "D" de HDS-5) y A_llena es el
   área llena del barril. No hay diámetro equivalente.

5. CADA FUNCIÓN PÚBLICA NUEVA EMITE SU PasoDeMemoria: qué, por_qué (de un
   Fundamento de normativa/fundamentos.py, con verbo sostenido por el `caracter`
   de alguna de sus citas — usá los que CN dejó redactados en §15), fórmula con
   cita_id, sustitución con la PROCEDENCIA de cada valor, umbral con su carácter
   en la fuente, y veredicto con margen. Un paso sin por_qué no se construye; un
   umbral sin cita_id tampoco. Esto no es opcional ni se difiere a C8.

6. Casos patrón nuevos para la rectangular: tirante normal, tirante crítico,
   control de entrada por las dos formas, control de salida. Calculados a mano.

Criterio de salida: todo lo circular intacto —y eso se mide, no se declara:
`sh tests/linea_base_familia_c/regenerar.sh` tiene que dejar el diff VACÍO,
igual que en C1—; la rectangular con al menos un caso patrón por función
pública nueva; y `tests/test_memoria_sustentada.py` en verde sobre los pasos
nuevos.

[pegar aquí la CLÁUSULA NORMATIVA COMÚN de §9-bis]
```

> **Dos frases de este prompt envejecieron con la sesión que lo ejecutó, y se dicen aquí en
> vez de reescribirlo** — un prompt es el encargo tal como se dio, y corregirlo por dentro
> borraría lo que la sesión tuvo delante:
>
> - *«DE LECTURA, hoy con CERO consumidores en producción»* — **desde C4 tiene dos**, los dos
>   dentro de `SeccionRectangular.geometria_en`, que es el único sitio donde esa vía no puede
>   equivocarse. Que sigan siendo dos lo vigila un censo del AST, no un comentario.
> - *«en los dos extremos de `bracket_llenado()` devuelve 0.0 exacto para P y para T»* —
>   **vale entero en el inferior y no en el superior**, medido sobre siete diámetros. La
>   consecuencia que el prompt saca de ahí —la división por cero donde Brent evalúa primero—
>   **es correcta**, porque el cero exacto está justamente en el inferior.
>
> Las dos están corregidas en la **regla vinculante #12 de §6**, que es la que C5 cita.

---

### C5 · Catálogo, criterios y verificaciones del cajón

**Opus 5 · `xhigh` · plan mode SÍ.** Cuatro criterios nuevos y **ninguno se rellena**.

```
Lee CLAUDE.md (la taxonomía de cinco etiquetas y el bloque "Nivel de entrega"),
docs/ruta_familia_c.md (§4.5, §5-F3, §15 y las reglas vinculantes #1, #6, #7 y #10
de §6) y el docstring de M2_material.py bajo "Familia C queda sin candidatos".

REGLA QUE MANDA EN TODA LA SESIÓN: donde la hoja de ruta v8 no habla del marco, se
abre un Criterio(valor=None) con nivel, sensibilidad, resolución y justificación,
y el cálculo se detiene con CriterioPendienteError. NO elijas vos ningún valor.
El tesista los declara después, y la memoria imprime de dónde vino cada uno.

1. Criterios nuevos en criterios_adoptados.py, los cuatro NIVEL_PERFIL, los cuatro
   SIN VALOR, y los cuatro con `sensibilidad` y `resolucion` (lo exige
   _verificar_nivel para todo [A] de perfil). Los que cubran un vacío normativo
   verificado llevan `vacio_verificado`, o no saldrán en bloque_acotaciones:

   - `secciones_cajon_normalizadas` [A]. La progresión B×H. Justificación
     OBLIGATORIA: el num. 4.1.1.3.4 a) EXCEPTÚA los cruces de canal de riego del
     piso de 0.90 m ("se adoptarán secciones de acuerdo a cada diseño
     particular"). El literal ya está en constantes_normativas.DIAMETRO_MIN_TEXTO
     y DIAMETRO_MIN_AMBITO: CITALO, no lo transcribas de nuevo. Este criterio NO
     hereda el piso circular.
   - `n_manning_cajon` [N->]. La Tabla Nº 09 NO TIENE FILA DE CAJÓN: §15 lo
     verificó en CN. Declará de qué fila se toma la analogía y por qué, con la
     forma exacta de `n_manning_hdpe`, y dejá la divergencia visible en la memoria.
   - `embocadura_cajon` [A]. Qué carta y escala de la Tabla A.1 aplica (aletas,
     chaflán, bisel, esviaje). Acoplado a Sec. 9.1 igual que la circular: cambiar
     el detalle obliga a cambiar las constantes, y las dos decisiones se mueven
     juntas. Dejalo escrito en el criterio.
   - `n_celdas_cajon` [A]. Con la razón de Sec. 3.1 ("con palizada: sección única
     mayor, no múltiple") y lo que implica para V6.

   NO abras `v_max_cajon`. La Tabla Nº 10 clasifica por REVESTIMIENTO, no por
   forma, y "Concreto 3.0 – 6.0" sirve tal cual. Abrirlo sería inventar un vacío.

2. M2_material: `materiales_candidatos` deja de devolver () para Familia.C y
   devuelve el candidato de marco de concreto. `catalogo` gana la forma. REESCRIBÍ
   el epígrafe "Familia C queda sin candidatos" del docstring del módulo: describe
   un estado que deja de ser cierto, y dejarlo es peor que no haberlo escrito.
   Y por lo mismo, en el MISMO barrido: el comentario de
   criterios_adoptados['factores_carga_aashto'] justifica la fila del tubo diciendo
   «No es "Pórticos rígidos" ... la Familia C, de marco o multicelda, sale sin
   candidatos». Esa premisa la destruye esta sesión. Reescribilo y añadí la clave
   del cajón; QUÉ fila le toca lo fija la regla vinculante #8 y lo aplica C7.

3. MD._motivo_sin_candidatos: NO lo borres. Se estrecha — sigue siendo el camino
   correcto para una familia futura sin candidatos — y su rama de Familia C sale.

4. M5_verificaciones:
   - v1_borde_libre: el 25 % es "de la altura, diámetro o flecha de la estructura"
     (num. 4.1.1.3.7 b). Para el cajón la magnitud es la altura interior. §15 lo
     verificó. Comprobá que el umbral, su cita Y SU CARÁCTER (el numeral
     RECOMIENDA y el proyecto lo endurece) siguen saliendo en bloque_umbrales.
   - v9_disponibilidad_diametro: pasa a ser disponibilidad de SECCIÓN. Si le
     cambiás el nombre, arrastrá los marcadores de las plantillas.
   - v6_material_solido_arrastre: mientras `n_celdas_cajon` fije 1, V6 sigue
     valiendo trivialmente, PERO su docstring tiene que decir que ahora depende de
     un criterio declarado y no de que MD no sepa hacer multibarril.
     OJO CON EL ANCLA DE V6: la fila V6 de la Fase 5 de la v8 lleva etiqueta «[N]»
     y NINGÚN numeral, y su enunciado —«con palizada: sección única mayor»— sale de
     una frase que RECOMIENDA («recomendándose utilizar obras con mayor sección
     transversal libre, sin subdivisiones», num. 4.1.1.3.4 a, impresa 72 / PDF 75).
     No escribas un Fundamento con verbo=OBLIGA sobre ella. El que corresponde es
     `F3.CELDAS` con verbo=RECOMIENDA, que funda el paso que ADOPTA el número de
     celdas; `F5.V6` se queda en SIN_FUNDAMENTO, porque V6 no es un cálculo. Está
     redactado en §15.7 y el defecto contra la v8 es D-3 de §15.8.

5. Implementá la declaración que CN redactó en §15 punto 4, por el vehículo que CN
   determinó: `bloque_alcance` más `PasoDeMemoria.nota_del_proyecto` en el punto.
   Lo que se declara: Sec. 2.3 NO le da a la Familia C un conjunto de
   verificaciones de aceptación —`PERFILES[Familia.C].verificaciones_aceptacion`
   es None, y el comentario del propio código lo dice—, de modo que a nivel de
   perfil el marco se acepta con V1/V4/V4b, que es el conjunto de una alcantarilla
   de paso. Eso LLENA UN HUECO, no sustituye a un criterio declarado, y el
   requisito de Sec. 2.3 que sí existe (no alterar la rasante hidráulica ni el
   borde libre del canal) queda diferido como VC1 (§13).
   Esto NO puede quedar en un docstring.

6. `ke_entrada` (regla vinculante #11). Hoy vale 0.5 con etiqueta [C],
   NIVEL_PERFIL y sensibilidad None, y su `fuente` lo ata al bloque «Pipe,
   Concrete» de la Tabla C.2, fila «Square-edge» bajo el rótulo de agrupación
   «Headwall or headwall and wingwalls». OJO: para el cabezal a ras sin aletas
   que adopta la Sec. 9.1 de la v8, la fila del cajón vale 0.5 TAMBIÉN — el número coincide y la
   PROCEDENCIA no, que es el precedente NOR-HID-01. Y en cuanto la embocadura
   declare aletas deja de coincidir (0.4 / 0.5 / 0.7 según el ángulo). Con un
   cajón NADA lo detiene: no hay bloqueo, no hay ventana, no hay marca en la
   memoria.
   Abrilo por forma: el ke del marco sale del bloque «Box, Reinforced Concrete»
   que C2 transcribió, emparejado con la fila que `embocadura_cajon` declare. Las
   dos decisiones se mueven juntas.
   Comprobá que el ke elegido sale en la memoria con SU FILA Y SU RÓTULO DE
   AGRUPACIÓN: el propio criterio ya documenta que la fila suelta pierde la
   condición.
   Y comprobá que `T_HDS5_C2.alcance` dejó de decir «el catálogo de Sec. 3.2 no
   ofrece sección cajón»: esa premisa la destruye esta misma sesión, y un
   `Acotada` que describe un alcance que ya no es el suyo es el antipatrón de §12.

7. Actualizá los tests que pinnean el contrato viejo, y decí en el reporte cuál
   cambiaste y por qué: test_M2_material.py:283, test_MD.py:719/743/747,
   test_M1_clasificacion.py:394.

Criterio de salida: `cli.py tests/ejemplo_puntos.csv --luz 2.75` sobre C-01 ya NO
dice "no ofrece material candidato". Dice que faltan declarar los criterios
nuevos, con su concepto, su fuente y qué los resuelve, en el bloque de pendientes.

[pegar aquí la CLÁUSULA NORMATIVA COMÚN de §9-bis]
```

---

### C6 · Entradas: CSV, CLI, variables y dominios

**Sonnet 5 · `high` · sin plan mode.**

```
Lee CLAUDE.md y docs/ruta_familia_c.md (§4.5 y §5-F5).

1. cli.CLAVES_EXTERNAS es hoy ("luz_m","TW_m","longitud_m","Q_m3s","S_conducto",
   "L_hidraulico_m") + CLAVES_TEXTO. Añadí las claves que el marco necesita y que
   Sec. 1.2 no trae como columna. Cada clave nueva se documenta en el docstring
   del módulo, en el bloque "Datos que NO están en el CSV", con la misma forma que
   las cinco de hoy: unidad, de dónde sale, y qué se detiene sin ella. Ninguna
   lleva valor por defecto.

2. variables_entrada.py: una entrada _Columna por dato nuevo, con concepto, unidad
   y `resolucion` (qué lo fija y su dominio). Ese archivo es lo que la memoria y la
   GUI leen para explicar de dónde sale cada dato: una entrada pobre aquí es un
   hueco en el reporte, no un detalle interno.

3. dominios.py: rango FÍSICO posible de cada dato nuevo. Ojo con la regla: ese
   archivo acota lo que un dato PUEDE SER, no lo que la aritmética puede llevar.
   No le pongas techos para evitar desbordes; eso es LimiteNumericoError a la
   salida del cálculo.

4. M0_carga._VACIAS_FAMILIA_C: revisá si sigue siendo la lista correcta ahora que
   la Familia C se dimensiona. Si una columna deja de poder ir vacía, decilo.

5. `sucs_fundacion` NO SE CABLEA EN ESTA SESIÓN, y este punto existe para que no
   la cablees. Vas a encontrarte una columna OBLIGATORIA que se carga, se valida y
   NO LA LEE NINGÚN MÓDULO, con `criterio_destino="c_phi_fundacion"`, que es de
   EXPEDIENTE. Es tentador conectarla, porque el num. 4.1.1.3.4 a) recomienda el
   marco «cuando se tiene la presencia de suelos de fundación de mala calidad» y
   la Sec. 3.1 de la v8 lo recoge. NO LO HAGAS, por tres razones medidas en §15.5:
   - LA NORMA NO DEFINE «MALA CALIDAD». No da umbral, ni lista de símbolos SUCS,
     ni CBR. El mapeo SUCS -> «mala calidad» habría que INVENTARLO, que es el peor
     error posible de este proyecto. Y la tabla de calidad por CBR del Manual de
     Suelos num. 4.5.4 NO sirve: clasifica la SUBRASANTE, no el suelo de
     FUNDACIÓN, y confundirlas es el género de NOR-PUE-01.
   - EL CARÁCTER NO SOPORTA UNA REGLA DURA. El párrafo es recomendación atenuada
     («Generalmente, se recomienda»). Autoriza a ORIENTAR, no a imponer ni a
     descartar. Un Fundamento con verbo=OBLIGA sobre él lo rechaza T11.
   - NO CAMBIARÍA NINGÚN RESULTADO. En la Familia C el tipo ya lo fija Sec. 2.3.
   Y NO ABRAS el criterio de mapeo «para declarar el vacío»: `Criterio(valor=None)`
   detiene el cálculo si alguien lo invoca, y si no lo invoca nadie entra en
   `criterios_sin_valor()` y la memoria y la GUI lo anuncian como vacío bloqueante
   que nadie tiene obligación de contestar. `opcional=True` tampoco vale: el
   catálogo lo define para el criterio que «refina un valor que la norma ya fija»,
   y aquí no hay valor normativo por defecto.
   LO QUE SÍ HACÉS: comprobar y REPORTAR que `variables_entrada._Columna.
   criterio_destino` es `Optional[str]` —un solo destino—, de modo que un segundo
   consumidor exige decidir si el campo pasa a tupla. Es CAMBIO DE ESQUEMA, toca
   `variables_entrada` y su test, y no se decide de paso: proponelo y pará.

6. Añadí al fixture tests/ejemplo_puntos.csv lo que haga falta para que C-01
   corra, SIN inventar valores de proyecto: si un dato es del expediente, va vacío
   y el informe lo reclama.

Criterio de salida: una clave mal escrita en --datos-externos sigue siendo
DatoInvalidoError y no un aviso; test_variables_entrada.py y test_cli.py en verde;
y cada dato nuevo aparece en la memoria con su procedencia, no como un número
suelto.

[pegar aquí la CLÁUSULA NORMATIVA COMÚN de §9-bis]
```

---

### C7 · Camino a perfil: M7, M8 y V7

**Opus 5 · `high` · plan mode SÍ.** Lo que todo el mundo asume diferido y no lo está.

```
Lee CLAUDE.md y docs/ruta_familia_c.md (§4.5, §5-F4, §15 y las reglas vinculantes
#8 y #9 de §6).

CONTEXTO QUE IMPORTA: `--alcance perfil` difiere la Fase 8 COMPLETA y la Fase 9
COMPLETA, pero V7 (flotación) SÍ SE EVALÚA a perfil — se comprueba corriendo
`cli.py ... --alcance perfil` sobre A-01. O sea que M8.empuje_flotacion_kn_m y
M8.peso_relleno_kn_m están en el camino de perfil y no son diferibles.

1. M8.empuje_flotacion_kn_m y M8.peso_relleno_kn_m reciben hoy `D_exterior` y
   suponen un cilindro. Generalizalos a la sección exterior. Para un prisma
   rectangular es más simple, no más difícil: no lo compliques.

2. M8.factores_carga_flotacion: la fila de γ_EV del cajón es «Pórticos rígidos»
   (1.35/0.90), NO «Estructura rígida enterrada». El comentario de
   criterios_adoptados['factores_carga_aashto'] ya lo anticipa por escrito —
   citalo al abrir la rama. Verificá el par de valores contra el Manual de
   Puentes, Tablas 2.4.5.3.1-1/-2, pág. impresa 143, con
   `verificador-normativo`. Y comprobá que la elección de fila sale en la memoria
   como elección del proyecto, no como si la tabla la impusiera.

3. M7.cobertura_minima_aashto. [ESTE PUNTO SE EJECUTO Y SU PREMISA ERA FALSA. Pedia
   traer el segundo termino B'c/8 para el cajon; la verificacion contra AASHTO
   demostro que la Tabla 12.6.6.3-1 NO TIENE FILA DE CAJON DE CONCRETO -- las dos
   de concreto dicen «Pipe» -- y que B'c se define «of pipe». Lo que C7 hizo en su
   lugar: abrir `cobertura_minima_cajon` como vacio declarado. Ver la regla #9
   corregida en §6 y §16.12. Se conserva el texto original tachado arriba porque
   el prompt es el registro de lo que se pidio, no de lo que resulto.]

4. M7.altura_recubrimiento y M7.compatibilidad_geometrica: generalizalos a la
   sección. La regla del mayor entre EG-2013 y AASHTO no cambia, y su PasoDeMemoria
   tiene que seguir diciendo CUÁL de los dos gobernó.

5. constantes_normativas.SECCION_EG2013 mapea material -> sección 505/506/507/508,
   todas de tubería. Un marco vaciado in situ se paga por Sec. 503 (concreto
   estructural) + 504 (acero) y no tiene sección de tubería. Abrí la rama con la
   cita; si la decisión de C0 fue prefabricado, declaralo como vacío: EG-2013 no
   tiene sección de cajón prefabricado.

6. M5.v7_flotacion: que consuma lo anterior sin suponer forma.

Criterio de salida: C-01 llega a Fase 6 y Fase 7 con cotas y protección de salida,
y V7 se evalúa con un veredicto real (cumple o no), no con un bloqueo.

[pegar aquí la CLÁUSULA NORMATIVA COMÚN de §9-bis]
```

---

### C8 · Reporte, GUI, corrida completa y cierre

**Opus 5 · `ultracode` · sin plan mode.** Amplitud multiarchivo con corrida de cierre.

```
Lee CLAUDE.md (los bloques "La memoria la EMITE el cálculo" y "Tres cosas se
imprimen separadas") y docs/ruta_familia_c.md (§4.5, §5-F5, §7, §11 y §15).

1. M11_reporte: fila_resumen, _fila_resumen_csv y _tabla_diseno imprimen hoy un
   diámetro. Tienen que imprimir la sección adoptada con su etiqueta ("marco
   2.00 × 1.50 m", "Ø 0.90 m") sin que M11 haga aritmética sobre magnitudes: el
   test que barre su AST sigue vigente. La columna "Tipo" de las dos plantillas de
   src/plantillas/ y los marcadores de MARCADORES acompañan el cambio.

2. AUDITORÍA DEL CONTRATO DE MEMORIA (§4.5), bloque por bloque, sobre un punto de
   Familia C ya dimensionado. Comprobá y reportá, con la evidencia pegada:
   - bloque_criterios: los cuatro criterios nuevos, con etiqueta, concepto,
     fuente, sensibilidad, resolución y valor EFECTIVO con marca de procedencia
   - bloque_acotaciones: aparecen los que llevan `vacio_verificado`. Si alguno
     falta, el criterio no lo declaró: arreglalo en el criterio, no en el bloque
   - bloque_umbrales: el carácter de cada umbral nuevo (recomendación endurecida
     por el proyecto vs exigencia)
   - bloque_pendientes: qué falta, quién lo resuelve, qué bloquea, en qué puntos
   - los pasos del punto: cada uno con su por_qué, su fórmula citada y la
     procedencia de cada valor sustituido
   - la declaración de §15 punto 4 (que a perfil el marco se dimensiona por
     V1/V4/V4b y no por el criterio de Sec. 2.3) sale visible
   - fuente / interpretacion / lo que el proyecto hace, separados (NOR-HID-04)

3. Comprobá que toda frase entrecomillada nueva sale de
   Registro.textos_literales() y no de una transcripción a mano en un docstring.

4. gui/app.py y gui/componentes.py: que la Familia C aparezca en el tablero de
   resumen y que sus criterios nuevos sean declarables en caliente por la ventana
   emergente, como cualquier otro [A] de perfil. test_gui_contrato.py manda.

5. CORRIDA DE CIERRE. Con los criterios de C5 declarados con valores de tanteo
   pasados por --datos-externos o por la GUI (NO escritos en
   criterios_adoptados.py), corré:
       python3 cli.py tests/ejemplo_puntos.csv --datos-externos <json> --alcance perfil
   y comprobá que C-01 sale con: sección adoptada, control gobernante, hidráulica,
   longitud y cotas, protección de salida, y las verificaciones de perfil con
   veredicto. Generá también la memoria HTML y pegá el bloque del punto C-01.

6. Actualizá docs/ruta_familia_c.md §11 con lo cerrado, §13 con lo abierto y §15
   con los defectos contra la v8 que acumularon las sesiones, y
   docs/decisiones_diferidas.md con cada objeto que se conserve sin consumidor. No
   transcribas la razón: citá el símbolo donde ya está escrita, como exige
   test_decisiones_diferidas.py.

Criterio de salida: el par passed/skipped leído de origin/main con el entorno
declarado, la corrida del punto 5 pegada entera, y la auditoría del punto 2 con
las siete comprobaciones respondidas una por una.

[pegar aquí la CLÁUSULA NORMATIVA COMÚN de §9-bis]
```

---

# PARTE III — CIERRE

## 11. Criterios de aceptación del conjunto

Sobre `origin/main`:

1. Un punto de Familia C con sus criterios declarados sale de `cli.py --alcance perfil`
   con **sección adoptada, control gobernante, hidráulica, longitud, cotas de entrada y
   salida, y protección de salida**.
2. Las verificaciones de perfil (V1, V2, V2b, V3, V4, V4b, V6, V7, V9, G1, G2) dan
   veredicto real para ese punto, no bloqueo.
3. La Fase 8 y la Fase 9 salen marcadas como **diferidas por alcance**, con motivo escrito.
4. **Cada paso del procedimiento aplicado al marco tiene numeral en §15**, y ese numeral
   sale impreso en el `por_qué` del paso correspondiente de la memoria.
5. **Cada valor de cálculo sale en la memoria con su procedencia**: los cuatro criterios
   nuevos en `bloque_criterios`, los que cubren vacío en `bloque_acotaciones`, y los
   umbrales con su carácter en `bloque_umbrales`.
6. El **hueco de aceptación de la Familia C** está declarado y visible: que Sec. 2.3 no
   le da conjunto propio, que a perfil se acepta con V1/V4/V4b, y que el requisito de
   Sec. 2.3 queda diferido como VC1. Por `bloque_alcance` + `nota_del_proyecto`, no
   implícito y no en un docstring.
7. Ningún criterio nuevo tiene valor escrito en `criterios_adoptados.py`.
8. `test_normativa_pdf.py` corre completo, no saltado, y en verde.
9. El par `passed / skipped` se reporta leído de `origin/main`, con el entorno declarado,
   y `collected = passed + skipped` se mantiene.
10. `casos_patron.py` cubre la sección rectangular en cada función pública nueva.

### 11-bis. Cómo quedaron las diez, medido al cierre de C8

| # | Estado | Con qué se comprueba |
|---|---|---|
| 1 | **CERRADA** | C-01 sale con **marco 1.20 × 0.90 m**, control de entrada, HW 0.589 m, L 21.246 m, cotas 36.900 / 36.773 y d50 0.218 m. C7 la cerró; C8 arregló lo que faltaba: el titular decía «Diámetro adoptado D = 0.900 m» sobre ese marco |
| 2 | **CERRADA** | las once dan veredicto real para C-01. VC1 **no** está entre ellas y nunca lo estuvo: es §13 |
| 3 | **CERRADA** | `bloque_alcance`, 14 etapas diferidas en la corrida del entregable |
| 4 | **CERRADA** | §15.2.1–15.2.7, tabla numeral-por-paso. Las que **no** tienen numeral se declaran así: «NO APLICA / sin numeral», con el barrido que lo sostiene |
| 5 | **CERRADA, y C8 le añadió lo que le faltaba.** Los criterios y los umbrales llegaban desde C5; lo que no llegaba era **por qué el proyecto lee la fuente como la lee cuando dos fuentes discrepan** | siete discrepancias vivas en la memoria de C-01, por su canal (§16.15) |
| 6 | **CERRADA** | `bloque_alcance` + `nota_del_proyecto` del paso de V7 |
| 7 | **CERRADA** | los siete criterios del cajón sin valor en archivo; se declaran por `--declarar` o por la ventana |
| 8 | **CERRADA** en la configuración «PyMuPDF sí»; **se salta** sin PyMuPDF, que es dependencia de TEST |
| 9 | **CERRADA** | el par se lee de `origin/main` en clon limpio, con la configuración declarada |
| 10 | **CERRADA** | `casos_patron.py` cubre la rectangular; el caso patrón del prisma de V7 lo añadió C7 |

**Y una comprobación que estos diez criterios NO tenían, y que C8 tuvo que
añadir al descubrirla:** que **el titular diga la sección y no un diámetro**.
Los diez criterios hablan de que la sección se adopte, se verifique y se
imprima con su procedencia, y los diez se cumplían mientras la memoria
titulaba «Diámetro adoptado D = 0.900 m» encima de un marco de 1.20 × 0.90 m.
La línea era **numéricamente cierta y geométricamente falsa** —`D` valía la
altura— y además perdía la luz, que es la mitad que gobierna la capacidad. Un
criterio de salida que se cumple mientras el producto miente en su primera
línea es un criterio incompleto, no un producto correcto.

## 12. Lo que conviene NO hacer

- **No escribir un `M3_hidraulica_cajon.py` paralelo.** Es `SIS-A-07`.
- **No aplicar un paso del procedimiento sin numeral** «porque es lo que se hace para el
  circular». Es el defecto que CN existe para impedir.
- **No editar `docs/hoja_de_ruta_alcantarillas_v8.md`.** Los defectos van a §15.
- **No heredar el piso de 0.90 m para el cajón.** Regla #1.
- **No copiar la Forma 1 de HDS-5 con constantes de cajón.** Regla #2.
- **No abrir un `v_max_cajon`.** Regla #7.
- **No inventar el n de Manning del marco.** Regla #6.
- **No renombrar `Geometria.y_sobre_D`.** Lo consumen V1, M11 y las dos plantillas.
- **No poner techos en `dominios.py` para evitar desbordes.**
- **No escribir valores en `criterios_adoptados.py`.** Los declara el tesista.
- **No dejar un `Acotada` describiendo un alcance que ya no es el suyo.**
- **No dejar `ke_entrada` en 0.5 cuando la sección es un cajón.** Tiene valor y no tiene
  sensibilidad: no se detiene solo. Regla #11.
- **No llamar «sustitución» al conjunto de aceptación de la Familia C.** Sec. 2.3 nunca
  declaró uno; V1/V4/V4b llena un hueco.

## 13. Deuda declarada, fuera de este alcance

**VC1 — no alteración de la rasante hidráulica ni del borde libre del canal.
IMPLEMENTADA en la sesión VC1. SALE de esta lista como deuda de implementación y
SIGUE en ella como deuda de alcance**, que no es lo mismo y conviene no fundirlo:
la verificación existe, corre y emite veredicto; lo que no cubre son dos cosas
concretas que hay que poder nombrar.

> **Cerrado (2026-12-06, ficha `RHC-01` de `docs/decisiones_diferidas.md`).** La
> deuda de alcance de la rasante hidráulica ya no existe: la juzga **VC3** (pérdidas de
> la obra frente al desnivel F del perfil del canal, USBR 1978 núm. 2-6), leída como
> sobreelevación de la energía del canal aguas arriba con límite cero (HDS-5 3ª ed.
> núm. 3.1.4), y la etapa «diferida por alcance» se retiró. El remanso de 7.B.R usa la
> misma lectura de energía. Lo que sigue es el texto histórico.

**Qué quedó cubierto.** `M5.vc1_borde_libre_canal`:

    cota_entrada + HW  ≤  cota_coronacion_canal − borde_libre_canal

con `Verificacion` completa y margen en metros. Ocupa la posición de V5 en la tabla
de Fase 5 —V5 **no aplica** en esta familia, ficha VC1-02— y es **obligatoria también
a `--alcance perfil`**: sin la columna `cota_coronacion_canal` [S] o sin el criterio
`borde_libre_canal_m` [A] se detiene con la excepción que corresponda, no devuelve
«no evaluable». Medido sobre C-01 con datos reales: cumple por **5 mm** con la
coronación en 37.48, y con 37.30 el punto entero sale `DisenoNoFactibleError`.

**Qué NO cubre — son DOS huecos y son de naturaleza distinta.**

1. **La magnitud de la alteración (vertical).** VC1 acota el **nivel** que el agua
   alcanza; no mide **en cuánto** la obra levanta el pelo de agua del canal respecto
   del que tendría sin ella. Un punto puede cumplir VC1 con holgura y haber subido la
   rasante hidráulica en una fracción apreciable del calado. Medirlo exige el tirante
   normal del canal en la sección del cruce, y para eso su **geometría trapecial**
   (ancho de solera y talud) y su **n de Manning** — ninguno de los dos es columna de
   la Sec. 1.2, aunque el levantamiento ya midió la sección.

2. **La extensión del remanso (longitudinal), y ésta no la cubría NADIE.**
   **VC1 mide EN LA SECCIÓN DEL CRUCE.** No acota cuánto se extiende el remanso aguas
   arriba, de modo que un tercero situado varios centenares de metros arriba —donde el
   canal tenga la coronación más baja, o donde la sección se estreche— puede quedar
   afectado por un remanso que en el cruce cumple con margen. Y es importante decir que
   **V5 tampoco lo cubría**: su umbral era un **ancho** de derecho de vía, no una
   **longitud** aguas arriba. Así que la sustitución de V5 por VC1 no pierde alcance
   aquí — pero tampoco lo gana, y este hueco lleva abierto desde el inicio del proyecto
   sin que ninguna de las dos verificaciones lo mirara. Cerrarlo exige un **perfil de
   remanso** (paso a paso o HEC-RAS) y la coronación del canal **a lo largo** del
   tramo, no solo en el cruce.

> **Cerrados (VE-3.6 y VE-3.7, 2026-11-17).** El hueco 1 lo cierra **VC3**: las pérdidas
> de la obra —(cota de entrada + HW) − (fondo del canal aguas abajo + TW)— contra el
> desnivel F que el perfil del canal provee en el cruce, criterio [C] del USBR *Design of
> Small Canal Structures* (1978), núm. 2-6; F es dato del canal (`desnivel_perfil_canal_m`)
> y VC3 va en la tabla de la Fase 5, de modo que agranda la sección. El hueco 2 lo cierra
> el **perfil por paso directo** del canal (`M3.perfil_remanso_trapecial`): en un canal de
> pendiente fuerte la S1 hasta el resalto (el conjugado del normal) ya concluye, y en uno
> suave la M1 se da hasta (1 + f) y_n con el criterio opcional
> `fraccion_fin_remanso_canal`. Lo que sigue abierto: la coronación del canal **a lo largo**
> del tramo (el perfil supone el canal prismático, con la coronación paralela al fondo, y
> con esa hipótesis el cruce es la sección crítica) y el mismo perfil en V5 de las Familias
> A y B, que necesita la sección del cauce de aproximación.

**Lo que este apartado decía y era inexacto**, dicho porque la inexactitud dirigió mal
la planificación: «VC1 necesita **el nivel de agua de diseño** y el borde libre del
canal». El nivel de agua de diseño **no hace falta** para la mitad del borde libre
—basta la **coronación**— y sí haría falta, con la geometría y el n, para la mitad de
la rasante hidráulica. El borde libre tampoco «se necesita» como dato: el Manual **no
fija ninguno para un canal**, verificado por ausencia sobre sus 225 páginas
(`citas.SIN_BORDE_LIBRE_DE_CANAL`), y el proyecto lo **adopta** por analogía con el
badén del num. 4.1.1.4.1 e).

La ficha entera —qué está cerrado, qué no y qué haría falta— está en
`docs/decisiones_diferidas.md`, VC1-01 y VC1-02. De la redacción anterior sigue en pie
que `remanso_derecho_via` habla solo de DG-2018 y no de la faja marginal ni de la
Ley 29338 — pero eso es deuda de V5 **en las Familias A y B**, no de la C.

**Diseño estructural del pórtico.** AASHTO LRFD Sec. 5 y 12.11: factor de interacción
suelo-estructura, distribución de carga viva a través del relleno (3.6.1.2.6), momentos y
cortantes del marco. La Fase 8 de la v8 ya dice *«Para el marco de concreto del canal de
2.75 m no aplica la simplificación: diseño completo por AASHTO LRFD Sección 5»*.
`--alcance perfil` lo difiere entero, y la 9.ª ed. está en `normas/`.

**Predimensionamiento del cabezal.** El programa **no dimensiona cabezales de ninguna
familia**: `M9.geometria_adoptada()` lee el criterio `predimensionamiento_cabezal`, cuya
ficha dice *«Lo resuelve: Plano de encofrado del cabezal, acotado»*. M9 verifica la
estabilidad de una geometría que el proyectista propone. Para el perfil, el cabezal se
predimensiona por plano tipo o regla de práctica y se declara como criterio `[A]` con su
sensibilidad y su procedencia; la memoria lo imprime como valor adoptado y trazado.
Convertirlo en salida del cálculo sería un módulo nuevo cuyas reglas serían todas `[A]` o
`[C]`, porque ni el Manual de Hidrología ni el de Puentes tabulan un predimensionamiento.

**Elección de tipo a partir del suelo de fundación.** El num. 4.1.1.3.4 a) recomienda el marco
*«cuando se tiene la presencia de suelos de fundación de mala calidad»* y la columna
`sucs_fundacion` del CSV se carga, se valida y no la lee nadie. Ese numeral es su **primer
consumidor plausible con numeral**, pero entre los dos falta un mapeo SUCS → «mala calidad»
que la fuente **no da**, y cablearlo obliga además a cambiar el esquema de
`variables_entrada._Columna.criterio_destino`, que hoy admite un solo destino. **No se abre en
este alcance**: en la Familia C el tipo ya lo fija la Sec. 2.3, de modo que el criterio no
cambiaría ningún resultado y sí frenaría el pipeline. El análisis completo, con las tres cosas
que faltan, está en **§15.5**.

**`DIS-AASHTO-GAMMA-EV-12.6.1` — el extremo de γ_EV en una estructura
enterrada.** La abrió la auditoría adversarial de C7 y **sigue ABIERTA al
cerrar el plan**, a propósito. AASHTO LRFD 9.ª, Art. 12.6.1, dice con `shall`
que para el empuje vertical de tierra aplica el factor **máximo** de la Tabla
3.4.1-2; el Art. 3.4.1 —Manual de Puentes 2.4.5.3.1— dice con `shall` que
cuando la carga permanente aumenta la estabilidad hay que investigar el
**mínimo**. V7 aplica el mínimo, y **eso es una lectura del proyecto**: la
12.6.1 no trae esa salvedad. El argumento no es de jerarquía —las dos son
`shall`, y la 12.6.1 es además la especial para estructuras enterradas— sino
de qué magnitud se verifica: en V7, EV es lo que **sujeta** al conducto contra
la subpresión, o sea resistencia y no solicitación, y ahí el extremo
desfavorable es el mínimo. **Medido sobre C-01 (marco 1.20 × 0.90):** seguir
la 12.6.1 al pie de la letra llevaría el lado estabilizante de 23.256 a
34.884 kN/m contra los mismos 20.405 de subpresión, o sea que **ablanda** la
verificación, que es la dirección insegura.

No se cierra en este alcance porque cerrarla es una de dos cosas, y ninguna es
de C8: o el proyecto encuentra el numeral que sostiene la salvedad —no lo
hay en las 110 páginas de la Sec. 12— o la consulta al MTC la resuelve.
Mientras tanto **tiene que poder defenderse en una sustentación sin que nadie
la descubra leyendo el PDF**, y por eso C8 la lleva a la memoria por su canal:
con sus dos partes, quién gana, por qué, y el efecto medido de seguir a la
otra. Antes de C8 llegaba por un id escrito a mano dentro de una lista de
citas, sin ninguna de esas cuatro cosas.

## 14. Decisiones de alcance

*Las cerró **C0**. Se escriben aquí para que las sesiones siguientes las LEAN en vez de
volver a decidirlas — y para que quien quiera reabrirlas tenga contra qué argumentar.*

### 14.1 El marco es VACIADO IN SITU, no prefabricado

**Decisión: vaciado in situ.** Y el argumento no es constructivo, es de trazabilidad.

**Lo que decide, medido sobre `normas/`:** el directorio tiene trece documentos, y **ninguno
es una norma de producto de cajón prefabricado**. No están AASHTO M 259 ni M 273, ni ASTM
C1433 ni C1577. Lo que sí está es **AASHTO LRFD 9.ª ed. (2020)**, que es una norma de
**diseño**, no de producto.

Elegir prefabricado sin su norma de producto obligaría a que **cada dimensión del cajón
—ancho, altura, espesores, clases por altura de relleno— fuera un `[A]` sin fuente
verificable**. Es exactamente lo que este proyecto persigue: `NOR-PRO-01` y `NOR-PRO-02`
retiraron ya la atribución de los topes de diámetro a AASHTO M170 y ASTM A760 *porque esas
normas tabulan otra cosa*. Repetirlo con un catálogo de cajón que ni siquiera está en
`normas/` sería el mismo defecto, cometido a sabiendas.

**Tres cosas más apuntan al mismo lado, y ninguna es opinión:**

1. La **Fase 8 de la v8** ya lo dice para este cruce: *«Para el **marco de concreto** del
   canal de 2.75 m no aplica la simplificación: diseño completo por AASHTO LRFD Sección
   5»*. Un elemento que se diseña por Sección 5 es un elemento **diseñado**, no elegido de
   un catálogo.
2. El **num. 4.1.1.3.4 a)** manda, en cruces de canal de riego, adoptar *«secciones de
   acuerdo a cada diseño particular»* (regla vinculante **#1**). Ése es el lenguaje de una
   estructura que se proyecta, no de un producto que se pide.
3. La **Lámina Nº 03** dibuja el marco en cruce de canal de riego con **todas sus cotas
   como `VARIABLE`** y ninguna dimensión numérica (§15.4). Un producto de catálogo no se
   dibuja así.

**Qué se sigue de la decisión, y es lo que las sesiones necesitan:**

- `secciones_cajon_normalizadas` es un **`[A]` honesto**: una progresión B×H **adoptada por
  el proyectista**, no una serie de catálogo. Su `sensibilidad` es la ventana de esa
  adopción y su `resolucion` no es `DeCatalogo`.
- **`espesor_pared_conducto` no aplica al marco**, y no hay que buscarle una fila: el
  espesor de un cajón vaciado in situ es **salida del diseño estructural**, no entrada. La
  Fase 8 lo produce, y `--alcance perfil` la difiere entera. `M2.espesor_pared` ya levanta
  `DatoFaltanteError` para un material sin fila (§15.2.2), que es el comportamiento
  correcto: pide un dato que hay que conseguir, no inventa uno.
- **`V9` no aplica al marco tal como está escrita.** Verifica `D ≤ D_max` contra un tope de
  catálogo, y un cajón vaciado in situ no tiene tope de catálogo. C5 la reescribe como
  disponibilidad de **sección**; lo que la acota no es un producto sino el propio diseño.

**Qué habría costado prefabricado, para que la decisión sea auditable.** Traer M 259 / M 273
o C1433 / C1577 a `normas/`, transcribir sus tablas de clases por altura de relleno con
verificación contra PDF —trabajo de **C2**, del mismo orden que la Tabla A.1 entera—, y
volver a abrir `espesor_pared_conducto` y `V9` por forma en **C5**. No se descarta por caro:
se descarta porque **hoy no hay fuente**, y sin fuente el trabajo no se puede hacer bien.

### 14.2 Una sola celda, `N = 1` por criterio declarado

**Decisión: `n_celdas_cajon` se declara y se fija en 1 para este alcance. La multicelda
queda diferida, no descartada.**

**Lo que lo decide es la propia fuente.** El num. 4.1.1.3.4 a), impresa 72 / PDF 75, ante
capacidad de arrastre del curso *«recomienda utilizar obras con mayor sección transversal
libre, **sin subdivisiones**»*. La Sec. 2.3 dice «marco o multicelda», de modo que **la
elección es del proyecto y la norma ya tomó partido sobre cuál prefiere**. Eso es
exactamente lo que `F3.CELDAS` funda, con `verbo=RECOMIENDA` (§15.7): la multicelda no está
prohibida, pero **quien la adopte tiene que decir por qué**, y no al revés.

**Y hay una razón de alcance que pesa igual.** La regla vinculante **#10** lo deja escrito:
mientras `N = 1` esté fijado **por criterio declarado**, `V6` sigue valiendo — pero *«hay
que decirlo en el criterio, no darlo por hecho»*. Hoy V6 es trivialmente verdadera **por una
propiedad del programa** (MD no sabe hacer multibarril), no por una decisión de diseño. Fijar
N = 1 en un criterio convierte esa casualidad en una declaración, que es lo que la regla #10
pide y lo que hace que V6 no se vuelva falsa en silencio el día que MD aprenda.

**Qué costaría abrir multicelda, sesión por sesión.** Se escribe aunque la decisión sea no
abrirla, porque una deuda sin precio no se puede planificar:

| Sesión | Trabajo adicional que añade la multicelda |
|---|---|
| **C4** | El reparto `Q/N` y su `PasoDeMemoria`: qué caudal entra en cada barril y por qué. La `Seccion` **no** cambia — regla **#3**: modela UNA celda, y el número de celdas vive fuera |
| **C5** | `n_celdas_cajon` deja de ser un valor fijo y pasa a ser una **elección con ventana**; y `V6` deja de ser una constancia y pasa a ser una **verificación real** contra la recomendación de sección única, con umbral y veredicto que hoy **no tienen método escrito** |
| **C7** | La separación entre barriles entra en la geometría. El num. 4.1.1.3.4 a) trae una regla de separación **escrita para tuberías** y **no dice nada del marco**: sería otro `[N→]` con analogía declarada, o un `[A]`. *C0 NO verificó sus valores y por eso no los transcribe aquí — es alcance de C2, con `verificador-normativo`* |
| **C8** | El reporte deja de tener «una sección adoptada» y pasa a tener N; `M11._tabla_diseno`, el CSV resumen y las dos plantillas cambian de forma |

**El precio de diferirla es bajo y el de abrirla no**: la regla #3 ya garantiza que el motor
hidráulico no cambia —se diseña **una celda** con `Q/N`—, de modo que abrirla más tarde no
invalida nada de C1 a C4. Es una decisión reversible, y por eso se difiere.

## 15. Numeral por paso, y defectos abiertos contra la hoja de ruta v8

*Abierta por la sesión **CN**. Cuatro apartados: **(a)** la tabla numeral-por-paso (§15.2),
**(b)** los `Fundamento` redactados (§15.7), **(c)** la declaración de la sustitución del
criterio de dimensionamiento de la Familia C (§15.6), y **(d)** los defectos abiertos contra
la v8 (§15.8). Las sesiones C1–C8 la alimentan; **ninguna la contradice sin pararse antes**.*

> **Cómo se citan aquí los textos literales.** Este documento es un documento de trabajo y
> entrecomilla la frase que sostiene cada lectura, porque sin ella la tabla no se puede
> revisar. **En el código no se transcribe ninguna otra vez**: toda frase que la memoria
> imprima entre comillas sale de `Registro.textos_literales()`, verificada contra su página
> (§4.5, y la regla de `CLAUDE.md`). Cuando abajo aparece una cita **que todavía no está en
> el registro**, va marcada `POR TRANSCRIBIR (C2)` y **no se puede usar hasta que C2 la
> transcriba y `test_normativa_pdf.py` la verifique**.

### 15.0 Con qué se leyó, y qué se verificó

| | |
|---|---|
| Fuente primaria | `normas/Hidrología, Hidráulica y Drenaje (Versión Libro).pdf` |
| SHA-1 | `a31e853b8171b931863d7afa4379bbbc57cacb0d` — 225 páginas |
| Desfase de paginación | **página PDF = página impresa + 3**, medido leyendo el folio impreso en ocho páginas del tramo (PDF 73→70, 74→71, 75→72, 76→73, 77→74, 78→75, 79→76, 80→77) y en la lámina (PDF 212→209). **No supuesto.** |
| Tramo barrido | num. 4.1.1.3 completo: impresas **70–83** = PDF **73–86**; más Anexos, Lámina Nº 03: impresa **209** = PDF **212** |
| Método | cuatro corridas de `verificador-normativo`, cada una con el extractor del repositorio (`python3 -m src.normativa.extraccion`). **Las tablas y la lámina se leyeron sobre la página RENDERIZADA**, y la Tabla Nº 09 además contra las coordenadas de línea base de cada palabra: la extracción lineal pierde la alineación fila↔valor, que es justo lo que aquí se discute. |
| Contraprueba de las citas | Las **23 frases** que §15 entrecomilla se buscaron una a una, normalizadas, **en la página que cada una declara**, con `extraccion.aparece_en_pagina`: **23 de 23 aparecen**. Ninguna cita de esta sección manda al revisor a una página donde no está lo que promete — que es el género de defecto de `NOR-HID-05` y `DIS-HR-G-LAUSHEY`. |

**Resultado global del barrido, y es el que ordena toda la tabla:** en los numerales
**4.1.1.3.1, .2, .3, .5, .6 y .7 completos** —impresas 70 a 83— las palabras **«marco»,
«cajón», «rectangular» y «cuadrada» aparecen CERO veces**. Aparecen concentradas en un solo
sitio, el **4.1.1.3.4 a) «Tipo y sección»** (impresas 71–73), que es precisamente el numeral
que **autoriza y recomienda** el marco. Y en los numerales .1, .2, .3 y .5 tampoco aparecen
«tubería», «tubo» ni «sección»: el término que usan es «**estructura**» y, una vez,
«**conducto**».

### 15.1 La regla de lectura, y por qué no es «se aplica igual»

El principio rector de §3 dice *«no aplicar nada sin numeral»*. Aplicado a la forma de la
sección, se concreta en una regla con tres tramos, y el orden importa:

**1. El marco ES una alcantarilla para este Manual, y eso no es analogía.** El num. 4.1.1.3.1
define la alcantarilla por **luz y función**, sin forma ni material: *«Se define como
alcantarilla a la estructura cuya luz sea menor a 6.0 m…»*. Y el 4.1.1.3.4 a) nombra el
**marco de concreto en primer lugar** entre los tipos comúnmente utilizados, y las secciones
**«rectangulares y cuadradas»** entre las usuales. Un cruce de canal de 2.75 m de luz
resuelto con un marco cae dentro de la definición por su propio texto.

**2. Por tanto, un numeral de 4.1.1.3 que dice «alcantarilla» y no se restringe a una forma
aplica al marco DIRECTAMENTE, y su etiqueta es [N] — la misma que para el circular.**
Declarar una analogía donde no hace falta es **un defecto simétrico al de omitirla**:
degradaría a `[N→]` algo que el Manual ya dice, y una memoria que declara analogías de más se
vuelve indistinguible de una que las declara de menos.

**3. El vacío se abre en un solo sitio, y siempre con la misma forma: donde el valor sale de
una TABLA cuyas FILAS están enumeradas por un objeto que el marco no es.** Son **cuatro** en
todo el procedimiento —CN escribió «tres» y la auditoría adversarial encontró la cuarta; ver
§15.10—:

- **Tabla Nº 09** (Manning): sus filas de concreto dicen «tubo». → `n_manning_cajon` **[N→]**.
- **Tabla A.1 del HDS-5** (control de entrada): sus cartas son por forma y material. → **hay
  cartas de cajón** (Cartas 8–12), de modo que **no es un vacío**: es una fila distinta de la
  misma tabla. **[C]**, la misma etiqueta que hoy. *Este dato no lo verificó CN —su fuente es
  `normas/hif12026.pdf`, no el Manual MTC—: se toma de la regla vinculante **#2** de §6, y
  **C3 lo re-verifica** contra las ecs. (A.1) y (A.2) antes de escribir la bifurcación.*
- **Tabla C.2 del HDS-5** (`k_e`, pérdida de entrada, control de salida): tiene una familia
  **«Box, Reinforced Concrete»** aparte de la de **«Pipe, Concrete»** de la que el proyecto toma
  hoy su 0.5. → como la Tabla A.1, **no es un vacío**: es otra familia de la misma tabla. **[C]**,
  pero con un valor y una elección nuevos. **Ésta es la que CN no vio** (§15.10, punto 1).
- **Normas de producto** (AASHTO M170 = *pipe*): no tabulan un marco vaciado in situ. →
  `V9` y `espesor_pared_conducto` quedan **fuera de su alcance declarado**, no en analogía.

Todo lo demás del Manual —borde libre, velocidades, Laushey, mantenimiento, pendiente,
ubicación, palizada— es **neutro respecto de la forma**, verificado por ausencia sobre las
páginas declaradas arriba.

### 15.2 (a) Numeral por paso — Fases 2 a 7

Convenciones de las columnas: **«De qué habla»** es lo que el numeral **nombra**, no lo que
se le puede aplicar. **«Al cajón»** es `DIRECTO` (el numeral no distingue forma),
`ANALOGÍA` (hay que declararla), `NO APLICA` (la fuente lo excluye o queda fuera de su
alcance) o `FUERA DEL MANUAL` (lo sostiene otra fuente). Las páginas son **impresa / PDF**.

#### 15.2.1 Fase 2 — Clasificación y periodo de retorno

| Paso (símbolo) | Numeral, pág. impresa / PDF | De qué habla | Al cajón | Etiq. |
|---|---|---|---|---|
| Denominación por luz (`M1.PERFILES`, `F2.LUZ`) | **4.1.1.3.1** «Aspectos generales», 70 / 73 · **4.1.1.5.1**, 87 / 90 | «**alcantarilla**» / «**estructura**». Cero ocurrencias de forma o material | **DIRECTO** | **[N]** |
| Perfil de familia y sus notas (`M1.perfil_de`, `PERFILES[Familia.C]`) | **Sec. 2.3 de la v8** — *no hay numeral del Manual* | La v8 asigna a C «marco o multicelda» y el requisito de no alterar el canal | **DIRECTO**, pero de la **hoja de ruta**, no del Manual | **[A]** (decisión de la v8) |
| «Sección: marco o multicelda» respaldado por norma | **4.1.1.3.4 a)**, 71 / 74 y 72 / 75 · **Lámina Nº 03**, 209 / 212 | Nombra el marco como tipo, y lo dibuja **en cruce de canal de riego** | **DIRECTO** | **[N]** |
| Periodo de retorno (`M1.periodo_retorno_de`, `F2.TR`) | **3.6**, Tabla Nº 02, 25 / 28 | Riesgo admisible y vida útil. No distingue forma | **DIRECTO**… y **no procede** en C: su caudal es el del canal, no hidrológico | **[N]** |

> **Ninguno de los cuatro cambia por la forma de la sección.** La Fase 2 de un punto de
> Familia C ya sale verde hoy (§1.2) y **este trabajo no la toca**.

#### 15.2.2 Fase 3 — Tipo, material y durabilidad

| Paso (símbolo) | Numeral, pág. impresa / PDF | De qué habla | Al cajón | Etiq. |
|---|---|---|---|---|
| **Elección del tipo de estructura** (`M2.materiales_candidatos`, criterio nuevo) | **4.1.1.3.4 a)**, 71 / 74: *«Los tipos de alcantarillas comúnmente utilizadas … son; marco de concreto, tuberías metálicas corrugadas, tuberías de concreto y tuberías de polietileno de alta densidad.»* | Enumera el **marco de concreto** como primer tipo | **DIRECTO** | **[N]** |
| **Orientación a marco por suelo de fundación** (hoy sin consumidor — §15.5) | **4.1.1.3.4 a)**, 72 / 75: *«Generalmente, se recomienda emplear este tipo de alcantarillas cuando se tiene la presencia de suelos de fundación de mala calidad.»* | El marco, por nombre | **DIRECTO**, pero es **RECOMENDACIÓN atenuada** («Generalmente,») | **[N]** el enunciado; **[A]** el umbral de «mala calidad», que la fuente **no define** |
| **Libertad de cota de emplazamiento** | **4.1.1.3.4 a)**, 72 / 75: *«pueden ubicarse a niveles que se requiera, como colocarse de tal manera que el nivel de la rasante coincida con el nivel superior de la losa o debajo del terraplén»* | El marco, por nombre. Verbo **«pueden»** | **DIRECTO** — carácter **PERMISO** | **[N]** |
| **Sección mínima: el piso de 0.90 m** (`constantes_normativas.DIAMETRO_MIN`, `F3.D_MIN`) | **4.1.1.3.4 a)**, 72 / 75 | *«…sección mínima circular de 0.90 m (36”) de diámetro o su equivalente de otra sección, **salvo en cruces de canales de riego** donde se adoptarán secciones de acuerdo a cada diseño particular.»* | **NO APLICA** a la Familia C. La excepción es **expresa** y la Familia C **es** el conjunto de cruces de canal | — (queda **excluida**, no pendiente: `COND-DMIN-CANAL-RIEGO`, `Efecto.EXCLUYE`) |
| **Sección mínima: lo que SÍ la acota igualmente** | **4.1.1.3.7 d)** «Mantenimiento y limpieza», 80 / 83: *«Las dimensiones de las alcantarillas **deben permitir** efectuar trabajos de mantenimiento y limpieza en su interior de manera factible.»* | «alcantarillas», «dimensiones». **Cero** forma | **DIRECTO**, y es **EXIGENCIA sin número** | **[N]** la exigencia; **[A]** el valor → `secciones_cajon_normalizadas` |
| **Progresión de secciones normalizadas** (`M2.catalogo`, criterio nuevo) | *ninguno* — el 4.1.1.3.4 a) remite a «cada diseño particular» | — | **NO APLICA** ningún catálogo normativo | **[A]** con `vacio_verificado` |
| **Materiales** (`M2.catalogo`) | **4.1.1.3.4 b)**, 73 / 76: *«…no es posible dar una regla general para la elección del tipo de material…»* | Material, no forma | **DIRECTO** | **[N]** (y lo que fija es que **no hay regla**) |
| **Durabilidad** (`M2`, sulfatos/cloruros) | **E.060** Cap. 4, Tabla 4.4 | Concreto, no forma | **DIRECTO** | **[N]** |
| **Espesor de pared** (`M2.espesor_pared`) | **AASHTO M170 / ASTM C76** | ***pipe*** | **NO APLICA** a marco vaciado in situ | *fuera de alcance declarado* — `DatoFaltanteError`, ya previsto en `espesor_pared_conducto` |

#### 15.2.3 Fase 4 — Dimensionamiento hidráulico

| Paso (símbolo) | Numeral, pág. impresa / PDF | De qué habla | Al cajón | Etiq. |
|---|---|---|---|---|
| **Manning** (`M3.resolver_manning`, `F4.MANNING`) | **4.1.1.3.6**, 74 / 77: *«El cálculo hidráulico considerado para establecer las dimensiones mínimas de la sección para **las alcantarillas a proyectarse**, es lo establecido por la fórmula de Robert Manning\* **para canales abiertos y tuberías**…»* | El numeral **declara su propio ámbito**: «las alcantarillas a proyectarse». Cero adjetivos de forma en sus cuatro páginas | **DIRECTO por el ámbito que el numeral se da a sí mismo**, no por analogía: el marco es una alcantarilla (4.1.1.3.1 y 4.1.1.3.4 a). *Refuerzo, y va marcado como lectura del proyecto: un marco con `y < H` escurre como canal abierto, una de las dos clases que la oración nombra.* | **[N]** |
| **Área, perímetro y radio hidráulico** (`Seccion.area/perimetro`, `R = A/P`) | **4.1.1.3.6**, 74 / 77: *«A : Área de la sección hidráulica (m2)»*, *«P : Perímetro mojado (m)»*, *«R : Radio hidráulico (m)»*, `R = A/P` | Define las variables **sin geometría**: no dice cómo se calcula A ni P | **DIRECTO** — y por eso la abstracción `Seccion` de §4.1 **no inventa nada**: rellena lo que el numeral deja al cálculo | **[N]** las definiciones; las fórmulas de A y P del rectángulo son geometría elemental, `# literal-ok` |
| **n de Manning del cajón** (criterio nuevo `n_manning_cajon`) | **Tabla Nº 09**, 75 / 78 — **grupo A**: *«A.CONDUCTO CERRADO CON ESCURRIMIENTO PARCIALMENTE LLENO»* | **El grupo es neutro** («conducto cerrado»): el marco cae dentro. **Las FILAS de «a. Concreto» no**: seis de siete dicen «tubo» | **ANALOGÍA declarable, DENTRO del grupo que ya lo cubre** | **[N→]** — ver §15.3.2, que es el hallazgo que corrige la regla #6 |
| **Tirante crítico** (`M4.tirante_critico`) | *ninguno del Manual* — HDS-5 | — | **FUERA DEL MANUAL**; la solución cerrada rectangular es álgebra, no norma | **[C]** (como hoy) |
| **Control de entrada** (`M4.control_entrada`) | **HDS-5** num. A.2/A.2.1, Tabla A.1 (A.8) | Cartas **por forma y material**; hay cartas de cajón (regla #2 de §6, **no verificada por CN**: su fuente es `hif12026.pdf`) | **DIRECTO a otra fila de la misma tabla** — **no** es analogía | **[C]** |
| **Control de salida** (`M4.control_salida`, `F4.HO`) | **HDS-5** 3.1.4 y 3.3.3 · **Tabla C.2** (`k_e`), pág. impresa C.6 / PDF 216 | La fricción y `h_o` son neutros. **`k_e` NO lo es**: la Tabla C.2 lo tabula por **familia de conducto**, y el 0.5 del proyecto sale de la fila `Square-edge` del bloque **«Pipe, Concrete»** | **DIRECTO** salvo `k_e`, que **cambia de familia de tabla**: hay un bloque «Box, Reinforced Concrete» con once filas por configuración de aletas | **[C]**, y **`ke_entrada` deja de ser un valor fijo**: para el cajón depende de la embocadura, o sea queda acoplado a `embocadura_cajon` |
| **HW gobernante** (`M4.hw_gobernante`, `F4.CONTROL`) | **HDS-5** | Neutro | **DIRECTO** | **[C]** |

> **DOS pasos de la Fase 4 cambian, no uno, y el segundo lo encontró la auditoría (§15.10).**
> El **n de Manning** cambia de **etiqueta** —pasa a `[N→]`—; y **`ke_entrada` cambia de fila y de
> valor** sin cambiar de etiqueta, que es la forma más peligrosa de las dos porque nada se
> detiene: hoy vale `0.5` fijo, con `sensibilidad=None`, leído de `DeTabla(fila_id=
> "concreto_headwall_square_edge")` — una fila de **tubo**. En la familia «Box, Reinforced
> Concrete» de la misma Tabla C.2 el coeficiente va de **0.4 a 0.7** según las aletas, y el 0.7
> sube `H = (1 + k_e + 19.63·n²L/R^(4/3))·V²/2g` en `0.2·V²/2g`, o sea del orden de una décima de
> metro **menos** de HW que el real — contra V4 y contra el tamizado de 7.A. Todo lo demás de la
> Fase 4 conserva lo que ya tiene para el circular.
>
> **Y el repositorio ya lo había anticipado, con la premisa que este plan destruye.**
> `normativa/tablas.py::T_HDS5_C2.alcance` es `Acotada` con esta razón, literal: *«la tabla trae
> ademas la familia "Box, Reinforced Concrete" con sus once filas de aletas y bordes, y **el
> catalogo de conductos de la Sec. 3.2 no ofrece seccion cajon**: ninguna de esas filas puede
> aplicarse a un punto de este corredor»*. En cuanto C5 haga que M2 devuelva un candidato de
> marco, esa razón deja de ser cierta. Es exactamente el antipatrón que §12 enumera —**«No dejar
> un `Acotada` describiendo un alcance que ya no es el suyo»**— y **C5 tiene que ampliar la
> `Acotada` y transcribir las filas de cajón**, o el punto de Familia C tomará el `k_e` de un
> tubo sin que nada se detenga.

#### 15.2.4 Fase 5 — Verificaciones

| V | Numeral, pág. impresa / PDF | De qué habla | Al cajón | Etiq. |
|---|---|---|---|---|
| **V1** Borde libre (`M5.v1_borde_libre`, `F5.V1`) | **4.1.1.3.7 b)**, 79 / 82: *«Se recomienda que el diseño hidráulico considere como mínimo el 25 % de **la altura, diámetro o flecha** de la estructura.»* | **Nombra las tres magnitudes**, una por familia de forma. **Cero** mención de forma en el apartado | **DIRECTO — y el numeral es MÁS general que el código.** Para el marco la magnitud es **«altura»**, que es la primera que la fuente escribe | **[N]** (RECOMENDACIÓN endurecida por el proyecto) |
| **V2** Velocidad mínima (`M5.v2_velocidad_minima`, `F5.V2`) | **4.1.1.3.6**, 76 / 79 + 77 / 80 | *«Se deberá verificar…»* (EXIGENCIA) + *«recomendándose que la velocidad mínima sea igual a 0.25 m/s.»* (RECOMENDACIÓN). Habla del «conducto» | **DIRECTO** | **[N]** |
| **V2b** Sedimentación (`M5.v2b_sedimentacion`) | **HDS-5** 5.3.3, 5.11 | Pendiente y rugosidad del barril frente al cauce. Neutro | **DIRECTO** | **[C]** |
| **V3** Velocidad máxima (`M5.v3_velocidad_maxima`) | **Tabla Nº 10**, 76 / 79. Columna: **`TIPO DE REVESTIMIENTO`**. Fila **«Concreto 3.0 – 6.0»** | **Clasifica por revestimiento, NO por forma** — confirmado sobre la página renderizada | **DIRECTO, sin criterio nuevo** | **[N]** |
| **V4** Carga a la entrada (`M5.v4_carga_entrada`, `F5.V4`) | **Manual de Suelos** 4.5.4, 42 | Separación subrasante–napa freática. Ni forma ni conducto | **DIRECTO**, con la analogía que **ya** está declarada (napa → HW). La forma **no añade** una segunda analogía | **[N→]**, sin cambio |
| **V4b** Relación HW/altura (`M5.v4b_relacion_hw_d`) | *ninguno* — HDS-5 2.2.5 d) **describe**, no prescribe | — | **NO APLICA** ningún numeral; adopción del proyectista | **[A]**, sin cambio |
| **V5** Remanso en el derecho de vía | DG-2018 + Ley 29338 — **fuentes ausentes** del registro | — | **DIFERIDA** por alcance de perfil | — |
| **V6** Material sólido de arrastre (`M5.v6_material_solido_arrastre`) | **4.1.1.3.4 a)**, 72 / 75: *«…recomendándose utilizar obras con mayor sección transversal libre, sin subdivisiones.»* | «obras», «sección transversal libre». **Neutro respecto de forma** — y es exactamente el numeral que gobierna **multicelda** | **DIRECTO** | **[N]** el enunciado; **[A]** el `n_celdas_cajon` que lo hace evaluable |
| **V7** Flotación (`M5.v7_flotacion`) — **descompuesta paso por paso en §15.2.7 (C7)** | Manual de Puentes, Tablas 2.4.5.3.1-1/-2, 143 | La tabla desglosa por **tipo de estructura**, no por forma de sección | **DIRECTO, pero CAMBIA DE FILA**: por la regla vinculante **#8**, la del cajón es **«Pórticos rígidos»** y no «Estructura rígida enterrada», que es la del tubo | **[N]** los γ; **[A]** la fila (`factores_carga_aashto`) |
| **V8** Evento extremo | *ninguno* | — | **DIFERIDA** | **[A]** |
| **V9** Disponibilidad de sección (`M5.v9_disponibilidad_diametro`) | **Catálogo**, no norma (`NOR-PRO-01`/`-02`) | — | **NO APLICA** a marco vaciado in situ | **[A]** de catálogo |

> **La fila de V7, con los dos números medidos, porque la regla #8 conviene entenderla bien.**
> `EV_estructura_rigida_enterrada` es **1.30 / 0.90** y `EV_porticos_rigidos` es **1.35 / 0.90**
> (`constantes_normativas.TABLA_GAMMA_P_FILAS`; las dos filas **ya están transcritas**, C5 sólo
> añade la clave del cajón a `factores_carga_aashto`). **V7 lee el MÍNIMO**, y el mínimo es
> **0.90 en las dos**: por tanto **el número de V7 no cambia** al pasar al cajón. Lo que cambia
> es el **máximo**, 1.35 frente a 1.30, y ése gobierna la **Fase 8**, que `--alcance perfil`
> difiere. Cambiar la fila igualmente **no es cosmético**: dejarla mal la haría entrar mal el día
> que la Fase 8 se ejecute, y el comentario que hoy justifica la fila del tubo —*«No es "Pórticos
> rígidos" … la Familia C, de marco o multicelda, sale sin candidatos»*— **describe un estado que
> C5 deja de ser cierto** y hay que reescribirlo, igual que el epígrafe de `M2_material`.

#### 15.2.5 Fase 6 — Protección de entrada y salida

| Paso (símbolo) | Numeral, pág. impresa / PDF | De qué habla | Al cajón | Etiq. |
|---|---|---|---|---|
| **d₅₀ de Laushey** (`M6.laushey_d50`, `F6.LAUSHEY`) | **4.1.1.3.7 c)**, ec. (49), 80 / 83 | **Variables: solo `d50`, `V` y `g`.** Ninguna dimensión de la estructura entra en la fórmula. El único «diámetro» del apartado es el de **la piedra** | **DIRECTO, sin matiz alguno.** `M6.laushey_d50(*, V)` ya es función de **una sola** variable: **el módulo no se toca** | **[N]** |
| **g de Laushey** (`G_LAUSHEY = 9.8`) | **3.12.5**, 63 / 66 y **4.1.1.5.4 b.2.4)**, 111 / 114 — **NO** el 4.1.1.3.7 c) | — | **DIRECTO** | **[N]**, con `DIS-HR-G-LAUSHEY` abierta contra la v8 |
| **Espesor y longitud del enrocado** | *ninguno* | — | **NO APLICA** | **[A]**, sin cambio |
| **Protección de entrada y salida, y solado** | **Lámina Nº 03**, 209 / 212 (fig. 3) | **Dibuja** el solado y la protección del cruce de canal. **Cero cotas numéricas** | **DIRECTO** como respaldo **tipológico**; **NO** sostiene ninguna magnitud | **[N]** el tipo; nada más |

> **La Fase 6 es la que menos trabajo da y conviene que quede dicho:** el paso que más se
> parecía a «esto seguro depende del diámetro» resulta ser el único del procedimiento cuya
> fórmula **no lleva ninguna dimensión de la obra**.

#### 15.2.6 Fase 7 — Compatibilidad geométrica

| Paso (símbolo) | Numeral, pág. impresa / PDF | De qué habla | Al cajón | Etiq. |
|---|---|---|---|---|
| **Pendiente longitudinal** (`ResultadoHidraulico.S`) | **4.1.1.3.3**, 71 / 74: *«La pendiente longitudinal de la alcantarilla **debe ser tal que** no altere desmesuradamente los procesos geomorfológicos…»* | «alcantarilla». Cero forma, cero tubería. **Y cero valores numéricos** | **DIRECTO** | **[N]** el enunciado; **ningún número** sale de aquí |
| **Ubicación en planta y esviaje** (`M7.factor_esviaje`) | **4.1.1.3.2**, 71 / 74 (numeral íntegro, un párrafo) | Dirección de la corriente. Cero forma | **DIRECTO** | **[N]** |
| **Longitud del conducto** (`M7.longitud_conducto`) | *sin numeral*: ancho de plataforma + taludes | — | **DIRECTO** (geometría) | — |
| **Cobertura mínima sobre la clave** (`M7.cobertura_minima_aashto`, `F7.RELLENO`) | **AASHTO LRFD** Tabla 12.6.6.3-1 | Conductos enterrados, por tipo | **DIRECTO PARA EL CIRCULAR Y NO APLICA AL CAJON.** Sus filas de concreto dicen `Reinforced Concrete **Pipe**` y `B'c` se define *«out-to-out vertical rise of **pipe**»*: no hay fila de cajón de concreto en la tabla. La regla **#9** decía lo contrario y **se retiró en C7** contra la fuente primaria, por DOS motivos distintos —ver §6—: no falta ningún término, y el 0.4125 que C5 midió es `Bc/8`, no `B'c/8`. El cajón va por `cobertura_minima_cajon`, vacío declarado | **[C]** el circular; **[A]** el cajón |
| **Qué dimensión entra en `Bc`** (`M7.cobertura_minima_aashto`) | **12.6.6.3**, 12-21 / PDF 1659: *«Bc = outside diameter or **width** of the structure (ft)»* | La dimensión **HORIZONTAL** | **DIRECTO, y era el segundo defecto de la #9.** Hasta C7, `M7` recibía un escalar `D` que en un marco vale la ALTURA y `diametro_exterior` lo convertía en `H + 2t = B'c`, metido en la ranura de `Bc`. En un círculo ancho y canto coinciden y no se veía. Desde C7 sale de `seccion.ancho_exterior(t)` | **[N]** la definición |
| **Tamizado de rasante 7.A** (`M7.tamizado_rasante`) | composición de V4 + cobertura | Neutro | **DIRECTO** | mezcla, ya declarada |
| **Cotas de entrada y salida** (`M5.cota_entrada_supuesta`, `M7.cota_salida`) | **4.1.1.3.3** + criterio `origen_cota_fondo_entrada` | Neutro | **DIRECTO** | **[A]** el origen de la cota |
| **G1 / G2** (`M7.g1_rasante_congelada`, `g2_cota_salida`) | reglas de la v8, sin numeral | — | **DIRECTO** | — |

#### 15.2.7 Fase 5 — V7 (flotación), paso por paso

*Abierta por **C7**. Es la **descomposición de UNA fila** de §15.2.4 —la de V7— y por eso
**no altera el conteo de 42 pasos** de abajo: no añade pasos al procedimiento, desarma el que
ya estaba contado. Se abre porque `--alcance perfil` difiere las Fases 8 y 9 enteras **y V7
no**: V7 corre a perfil desde el inicio del proyecto, de modo que su procedimiento se venía
ejecutando sin tabla que lo sostuviera. El defecto es anterior a la Familia C.*

Paginación **medida** folio a folio: Manual de Puentes impresa 140→PDF 141, 141→142, 142→143,
143→144, 144→145 (desfase +1); AASHTO Sec. 12 `PDF = N + 1638`, verificado en 16 páginas. Las
tablas se leyeron **renderizadas**, no sobre el volcado lineal.

| Paso (símbolo) | Numeral, pág. impresa / PDF | De qué habla | Al cajón | Etiq. |
|---|---|---|---|---|
| **Que la flotación se verifique** (`M5.v7_flotacion`) | **MP 2.4.3.8.2 «Subpresiones»**, 113 / 114: *«La subpresión (flotabilidad) **se deberá considerar** como una fuerza de levantamiento…»* | «**todos los componentes de la estructura** que se encuentran debajo del nivel de agua de diseño». Cero forma, cero material | **DIRECTO** — el numeral se da a sí mismo un ámbito neutro | **[N]** EXIGENCIA |
| **La misma obligación, en el corpus que Sec. 0.2 adopta** | **AASHTO 12.6.1 «Loading»**, 12-14 / 1652: *«Water buoyancy loads **shall be evaluated** for buried structures with inverts below the water table to control flotation…»* · **12.6.2.3 «Uplift»**, 12-19 / 1657: *«Uplift **shall be considered** where structures are installed below the highest anticipated groundwater level.»* | «**buried structures**», las dos con condición de disparo expresa | **DIRECTO** — y **12.1 SCOPE** nombra el cajón: *«reinforced concrete cast-in-place and precast arch, **box** and elliptical structures»* | **[C]** EXIGENCIA |
| **La fuerza U** (`M8.empuje_flotacion_kn_m`) | **MP 2.4.3.8.2**, 113 / 114 · gemelo **AASHTO 3.7.2 «Buoyancy»**, 3-45 / 99 | Define **U** sobre el volumen bajo el agua. **No** fija estado límite ni criterio de aceptación | **DIRECTO** — la superficie exterior de un prisma es la misma regla que la de un cilindro | **[N]** / **[C]** |
| **Que el relleno estabiliza, y por eso se MINORA** | **MP 2.4.5.3.1**, 142 / 143: *«Si la carga permanente **aumenta la estabilidad** … también **se deberá investigar el valor mínimo** del factor de carga…»* | La regla del extremo desfavorable. Neutra de forma | **DIRECTO** — **es el eslabón que faltaba**: sin él, minorar EV sería elección sin respaldo | **[N]** EXIGENCIA |
| **Qué es EV** | **MP 2.4.5.2 «Cargas y Denominación de las Cargas»**, 140 / 141: *«presión vertical del peso propio del suelo de relleno»* | Define el símbolo | **DIRECTO** | **[N]** DEFINICION |
| **Que EV sea el relleno SOBRE la estructura** | *ninguno* — la definición no dice «sobre», «encima» ni «cobertura» | — | **NO APLICA** ningún texto: lectura del proyecto | **[A]** `Interpretacion` |
| **Los valores de γ** | **MP Tablas 2.4.5.3.1-1 y -2**, 143 / 144 | Factores. **No nombran flotación ni subpresión** — barridas 673 págs. | **DIRECTO** | **[N]** |
| **Qué FILA de γ_EV describe a un marco** (`factores_carga_aashto`, `F5.V7_FILA`) | **MP Tabla 2.4.5.3.1-2**, 143 / 144 | Siete filas EV. **Ninguna dice alcantarilla de concreto, cajón ni vaciado in situ**; el único «cajón» es *Alcantarillas cajón **metálicas***, que cuelga de las **flexibles** — la categoría opuesta | **NO APLICA** ninguna definición: **ni el Manual ni AASHTO definen** «Pórticos rígidos» ni «Estructura rígida enterrada» | **[A]** |
| **γ_WA en Resistencia I** | **MP Tabla 2.4.5.3.1-1**, 143 / 144 | **1.00** | **DIRECTO** | **[N]** |
| **La FORMA de la comparación** (peso de la clave contra empuje) | **AASHTO C12.6.2.3**, 12-19 / 1657 — **COMENTARIO**: *«the dead load on the crown of the structure **should** exceed the buoyancy of **the culvert**…»* | Lo más cercano a la inecuación del proyecto que existe en las dos fuentes. Dice «the culvert», **no «pipe»** | **DIRECTO** en ámbito… pero es **comentario y `should`** | **[C]** RECOMENDACION |
| **La desigualdad, escrita** `γ_DC·DC + γ_EV·EV ≥ γ_WA·U` | *ninguno* | — | **NINGUNA FUENTE LA ESCRIBE.** Ensamblaje sobre (a) los γ, (b) la regla del mínimo, (c) la U y (d) la forma de C12.6.2.3 | **[A]** `Interpretacion` |
| **La delimitación del prisma de suelo** (`M8.peso_relleno_kn_m`) | *ninguno* | La fuente no delimita el prisma ni distingue forma | **NO APLICA** — convención declarada: ancho = el exterior en planta | **[A]** |
| **Espesor de pared del marco** (`M2.espesor_pared`) | **AASHTO M170 / ASTM C76** | ***pipe*** | **NO APLICA** a marco vaciado in situ | **[A]** → `espesor_pared_cajon` |
| **`DC = 0`** | *ninguno* | Omisión deliberada del peso propio | **NO APLICA** — decisión del proyecto, conservadora | **[A]** declarada |

**Lo que la tabla cierra, y lo que destapa.** El numeral que obliga **existe y dice lo que se
le atribuía**, y AASHTO lo refuerza con **dos exigencias más** que el proyecto no citaba, sobre
«buried structures» cuyo alcance **nombra el cajón**. Nada de eso estaba en el registro:
`num. 2.4.3.8.2` aparecía **doce veces como cadena** en el código —`M8.NUMERAL_V7`,
`M5.NUMERAL_V7`, `M9.NUMERAL_SUBPRESION`, docstrings— y **cero veces como `Cita`**, de modo que
ningún test lo había contrastado nunca contra su página. Se transcribe en C7, con las otras
seis.

**Y la desigualdad es el hallazgo, con el matiz que lo afina.** Su forma existe —en
**C12.6.2.3**, que es **un comentario y dice `should`**—, pero **escrita, con sus γ y sus
extremos, no la imprime ninguna fuente**. O sea: la obligación de verificar es EXIGENCIA por
tres vías, y la forma con que se verifica descansa en una recomendación de comentario más el
ensamblaje del proyecto. Va como `Interpretacion`, no con `class="fuente"`: es **NOR-HID-04**.

**Una asimetría de la misma Sección 12, dicha para que nadie la lea como incoherencia:**
obliga a verificar la flotación de un cajón de concreto (12.6.1 + 12.1 SCOPE) y **no tabula su
cobertura mínima** (Tabla 12.6.6.3-1, sin fila de cajón — ver la corrección de la regla #9).
Las dos cosas se sostienen a la vez.

**Lo que el `Fundamento` decía, y por qué T11 no lo veía.** `F5.V7` llevaba `verbo=OBLIGA` y
sus **dos únicas citas eran las tablas de factores**, cuyos textos literales son
*«Combinaciones de Carga y Factores de Carga»* y *«Factores de carga para cargas permanentes»*:
dan γ, no obligan a verificar nada. Las dos son `EXIGENCIA`, así que **T11 pasaba** — T11
comprueba el **`caracter`** de la cita, **no de qué trata**. Medido sobre el registro: de **25**
`Fundamento`, **8** tienen el verbo sostenido sólo por rótulos; **6** de ellos con verbo
`DEFINE`, donde un título de tabla *es* la cita correcta; quedan **2** con verbo fuerte, y de
esos **sólo uno era el defecto** —`F5.V3` cuelga de *«TABLA Nº 10: Velocidades máximas
admisibles»*, cuyo asunto **sí** es el que el paso verifica—. **El agujero de T11 es
estructural y hoy mordía una sola vez.** No se cierra aquí: se deja medido.

---

**Criterio de salida de §15.2, contado fila por fila.** La tabla tiene **42 pasos** y
**ninguno** queda como «se aplica igual» sin numeral ni analogía declarada. Se reparten así:

| | Pasos | Cuáles |
|---|---|---|
| **DIRECTO**, con numeral del Manual MTC verificado contra el PDF | **19** | luz, tipo, TR, orientación por suelo, cota de emplazamiento, mantenimiento, materiales, Manning, A/P/R, V1, V2, V3, V6, Laushey, g, Lámina 03, pendiente, ubicación, respaldo del tipo |
| **ANALOGÍA declarable** | **1** | `n_manning_cajon` — y **dentro** del grupo de la Tabla Nº 09 que ya cubre al marco (§15.3.2) |
| **NO APLICA**, con la exclusión citada | **6** | piso de 0.90 m, progresión de secciones, espesor de pared, V4b, V9, espesor/longitud del enrocado |
| **FUERA DEL MANUAL**, con su fuente propia y su etiqueta ya vigente | **9** | E.060 durabilidad, tirante crítico, controles de entrada y salida, HW gobernante, V2b, V4, V7, cobertura AASHTO |
| **DIFERIDOS por alcance**, con su constancia | **2** | V5, V8 |
| **Sin numeral por naturaleza** (geometría elemental o regla de la propia v8) | **5** | perfil de familia, longitud, tamizado 7.A, cotas, G1/G2 |

**Del Manual MTC, un solo paso de los 42 cambia de etiqueta**, y es el **n de Manning**. Ése es
el resultado de esta sesión y conviene decirlo así de crudo: **el procedimiento del Manual
peruano es casi enteramente neutro respecto de la forma de la sección**, y lo poco que no lo
es, no lo es por descuido sino porque copia sus filas de Ven Te Chow.

**Pero un segundo paso cambia de FILA sin cambiar de etiqueta, y CN no lo vio.** Es
`ke_entrada`, del control de salida, y su fuente no es el Manual MTC sino el HDS-5: la
auditoría adversarial lo encontró y está en §15.10, punto 1. Que la etiqueta no cambie es
justamente lo que lo hace peligroso — **nada se detiene** —, y la lección general es la que
conviene llevarse de esta sección: *no basta con preguntar qué numeral sostiene un paso; hay
que preguntar además si la TABLA de la que sale su valor enumera sus filas por algo que el
marco no es.* Con esa segunda pregunta, `ke_entrada` salta a la primera lectura.

### 15.3 Los cuatro numerales que deciden — resultado literal

#### 15.3.1 · 4.1.1.3.4 a) «Tipo y sección» — impresas 71–73 / PDF 74–76

Las cuatro afirmaciones que §6 y §10-CN dan por buenas **se confirman las cuatro**, y el
apartado resulta ser **el numeral más favorable a la Familia C de todo el Manual**. Pero no
es un bloque homogéneo: **tiene tres caracteres normativos distintos en tres párrafos
consecutivos**, y colapsarlos en uno es la forma exacta de `NOR-MEM-01`.

| Párrafo, pág. | Texto | Carácter | Qué autoriza |
|---|---|---|---|
| impresa 71 / PDF 74 | *«Los tipos de alcantarillas comúnmente utilizadas en proyectos de carreteras en nuestro país son; marco de concreto, tuberías metálicas corrugadas, …»* | **DEFINICIÓN / enumeración** | Que el marco de concreto es un tipo del catálogo del Manual, no una importación |
| impresa 72 / PDF 75 | *«Las secciones mas usuales son circulares, rectangulares y cuadradas.»* | **DEFINICIÓN** | Que la sección rectangular y la cuadrada son usuales, no excepcionales |
| impresa 72 / PDF 75 | *«…se adoptará una sección mínima circular de 0.90 m (36”) de diámetro o su equivalente de otra sección, salvo en cruces de canales de riego donde se adoptarán secciones de acuerdo a cada diseño particular.»* | **EXIGENCIA condicionada** | Que en un cruce de canal de riego **el piso no rige** y la sección se adopta caso por caso |
| impresa 72 / PDF 75 | *«Las alcantarillas tipo marco de concreto de sección rectangular o cuadrada **pueden** ubicarse a niveles que se requiera…»* | **PERMISO** | Libertad de cota de emplazamiento — que es justo lo que un cruce de canal necesita |
| impresa 72 / PDF 75 | *«Generalmente, **se recomienda** emplear este tipo de alcantarillas cuando se tiene la presencia de suelos de fundación de mala calidad.»* | **RECOMENDACIÓN atenuada** | La orientación a marco por suelo — ver §15.5 |

**Cuatro precisiones de transcripción**, porque son exactamente donde una segunda copia
diverge. El original escribe **«son;» con punto y coma**; **«mas» sin tilde** (errata del
Manual: reproducirla es la transcripción fiel, corregirla en silencio es alterar la fuente);
el **`36”` con comilla tipográfica U+201D**, no con comilla recta; y **«Nº» con o volada
(U+00BA)**.

> **POR QUÉ SON DOS IDS Y NO UNO, y es la corrección que la auditoría obligó (§15.10, punto 5).**
> `Cita.caracter` es un campo **escalar**: un id lleva un solo carácter. El párrafo de la pág.
> impresa 72 tiene **dos**, permiso y recomendación, en dos oraciones. Meterlos en un id obliga
> a elegir uno, y entonces la fila «Libertad de cota de emplazamiento — carácter PERMISO» de
> §15.2.2 quedaría apoyada sobre una cita cuyo carácter es RECOMENDACION: **el mismo defecto que
> el párrafo de abajo denuncia**, cometido dos páginas después de denunciarlo. Son dos ids, y
> `F3.TIPO_MARCO` cita los dos. Es la misma partición que el registro ya hizo con
> `MC_HHD.4.1.1.3.6#VMIN_INICIO` / `#VMIN`, por la misma razón exacta.

> **CONSECUENCIA VINCULANTE PARA C5, y es nueva.** La cita
> `MC_HHD.4.1.1.3.4a` del registro **transcribe hoy sólo el tercer párrafo** —el del 0.90 m—
> y declara `caracter=EXIGENCIA`. Los párrafos de **PERMISO** y de **RECOMENDACIÓN**, que son
> los que sostienen el tipo de estructura de la Familia C, **no están transcritos en ninguna
> parte del repositorio**. Un `Fundamento` para «el tipo es marco de concreto» que cuelgue
> hoy de `MC_HHD.4.1.1.3.4a` **estaría apoyando un permiso sobre una exigencia**, y T11 lo
> dejaría pasar porque el carácter que lee es el de la cita, no el del párrafo. **C2 tiene que
> transcribir dos citas nuevas** antes de que C5 escriba su fundamento — ver §15.7.

#### 15.3.2 · 4.1.1.3.6, Tablas Nº 09 y Nº 10 — impresas 74–77 / PDF 77–80

**La Tabla Nº 10 sirve tal cual: CONFIRMADO, y la regla #7 queda en pie sin matices.** Su
título es *«TABLA Nº 10: Velocidades máximas admisibles (m/s) en conductos revestidos»* y el
encabezado de su primera columna es literalmente **`TIPO DE REVESTIMIENTO`**. Sus tres filas
son «Concreto 3.0 – 6.0», «Ladrillo con concreto 2.5 – 3.5» y «Mampostería de piedra y
concreto 2.0» (un solo valor). **Nada en ella nombra una forma.** No se abre `v_max_cajon`.
Confirmado también que la Tabla Nº 11 clasifica por **`TIPO DE TERRENO`** y su título dice
«en canales **no revestidos**»: no trata del conducto en absoluto.

**La Tabla Nº 09 NO tiene fila de cajón: CONFIRMADO. Pero la razón que la regla #6 escribe
es inexacta, y hay que corregirla antes de que llegue a la memoria.**

El barrido sobre las dos páginas que ocupa la tabla (impresas 75–76 / PDF 78–79) devuelve
**cero ocurrencias** de `marco`, `cajon`, `rectangul`, `cuadrad` y `box`. Hasta ahí, la regla
#6 acierta. Lo que no acierta es en el porqué. Leídas por coordenadas de línea base sobre la
página renderizada, **las siete filas hoja del ítem «a. Concreto» del grupo A son**:

| Fila (rótulo literal) | ¿Dice «tubo»? |
|---|---|
| `tubo recto y libre de basuras` | sí |
| `tubo con curvas, conexiones` | sí |
| **`afinado`** | **NO** |
| `tubo de alcantarillado con cámaras, entradas.` | sí |
| `Tubo con moldaje de acero.` | sí |
| `Tubo de moldaje madera cepillada` | sí |
| `Tubo con moldaje madera en bruto` | sí |

**Seis de siete dicen «tubo». La séptima, `afinado`, no dice nada de forma** — verificado por
coordenadas: en su línea hay **una sola palabra** en la columna de rótulos, y es `afinado`.

Y hay un segundo hecho que la regla #6 no recoge y que es el que de verdad decide: **el
GRUPO que contiene esas filas ya cubre al marco por su propio título**. Se llama
*«A.CONDUCTO CERRADO CON ESCURRIMIENTO PARCIALMENTE LLENO»* (así, **sin espacio tras el punto**, que es como el PDF lo imprime) — «conducto cerrado», no
«tubería» —, y `constantes_normativas.TABLA_09_GRUPO` ya lo tiene declarado como *«el único
grupo de la tabla que describe una alcantarilla»*.

**Reformulación de la regla #6, que C5 debe usar en vez de la actual:**

> El vacío de la Tabla Nº 09 **no es de grupo, es de fila**. El grupo A cubre al marco por su
> propio título («conducto cerrado con escurrimiento parcialmente lleno»); lo que la tabla no
> tiene es una fila que nombre la sección rectangular. Seis de sus siete filas de concreto
> están enumeradas por **tubo**; la séptima, `afinado`, está enumerada por **acabado** y no
> menciona forma alguna. Por eso `n_manning_cajon` es **[N→]**: una analogía **dentro del
> grupo que ya lo cubre**, entre filas enumeradas por un atributo que no es la forma. Es una
> analogía **más estrecha** que la de `n_manning_hdpe`, que cruza material.

**Las dos filas candidatas, con sus valores, para que C5 declare cuál toma y por qué** —y no
las elige esta sesión, porque elegir es lo que el tesista declara:

| Fila candidata | (n_mín, n_máx) | Argumento a favor | Argumento en contra |
|---|---|---|---|
| `tubo recto y libre de basuras` | **(0.010, 0.013)** | Es la que el proyecto **ya usa** para el concreto (`MANNING["concreto_tubo_recto"]`) y la que `n_manning_hdpe` toma por analogía: una obra con dos n distintos para el mismo concreto es peor que una analogía discutible | Su rótulo dice **tubo**, que es exactamente lo que el marco no es |
| **`afinado`** | **(0.011, 0.014)** | Es la **única fila del ítem sin forma en el rótulo**, y describe el acabado que un marco vaciado in situ tiene | El repositorio **no la transcribe todavía** (`TABLA_09_FILAS` sólo trae cuatro filas): exige transcripción y verificación en C2 |

> **Aviso a C5, y no es menor: `afinado` NO es «más conservador» sin más.** Y el mecanismo hay
> que decirlo bien, porque CN lo escribió mal en su primera redacción (§15.10, punto 8): **las
> dos ramas se mueven en el MISMO sentido** —con n mayor, los dos tirantes suben y las dos
> velocidades bajan, porque `V = Q/A` es monótona decreciente en n—. Lo que cambia de signo es
> **el sentido de la exigencia de cada verificación**. Recomputado a mano sobre un marco
> B = 2.00 m, H = 1.50 m, S = 0.001, Q = 2.0 m³/s:
>
> | | y/H (rama n_máx) | V de sedimentación (n_máx) | V de erosión (n_mín) | d₅₀ |
> |---|---|---|---|---|
> | `tubo recto` (0.010, 0.013) | 0.4870 | 1.3689 m/s | 1.6509 m/s | 0.0897 m |
> | `afinado` (0.011, 0.014) | **0.5139** | **1.2973 m/s** | **1.5430 m/s** | **0.0784 m** |
>
> O sea: `afinado` **aprieta** V1 (y/H sube un 5.5 %, se acerca al techo de 0.75) y **aprieta
> V2** (la velocidad de la rama n_máx, que es la que evalúa el piso de autolimpieza, baja un
> 5.2 %); y **afloja** V3 (la velocidad de erosión baja un 6.5 %, pasa con más holgura) y
> **afloja el d₅₀ de Laushey** (cae un **12.6 %**, o sea piedra más chica). **Son cuatro
> verificaciones afectadas, dos en cada sentido.** La dirección **no es uniforme** y el criterio
> tiene que decirlo, igual que `DIAMETRO_MIN_AMBITO` lo dice del piso de 0.90 m.

**Dónde NO se puede ir a buscar el n, y conviene dejarlo escrito antes de que a alguien se le
ocurra:** el grupo **B. CANALES REVESTIDOS** tiene un ítem «b. Concreto» con la fila
`afinado con plana`, que suena a la fila ideal para un marco de concreto. **No lo es**: el
grupo B describe **el cauce revestido**, no el conducto, y `TABLA_09_GRUPO` ya lo declara.
Tomar de B lo que se dimensiona con A sería cambiar de objeto a mitad de tabla.

**Advertencia de lectura que arrastra cualquier valor de A.2, y ya está declarada.** La
columna de valores del bloque A.2 está impresa **un renglón más arriba** que sus rótulos, de
modo que los números que se leen en la línea de `afinado` (0.013/0.015/0.017) **no son los
suyos**: los suyos, corrigiendo el corrimiento, son **0.011/0.012/0.014**. Esto **no es un
hallazgo nuevo**: el repositorio lo tiene declarado como `DIS-MCHHD-T09-A2-DESPLAZADA`
(`ERRATA_DE_IMPRENTA`), con las cuatro pruebas y con la correspondencia fila a fila contra
Ven Te Chow 1983 — donde `finished` es exactamente 0.011/0.012/0.014. C5 **cita esa
discrepancia**; no la vuelve a demostrar. *(Corregido por la auditoría de T-3, H10: Chow no
está en `normas/` y la correspondencia no es verificable aquí; la errata se sostiene en la
evidencia **interna** de la página —el bloque A.1 alineado, los rótulos de categoría del A.2
con terna y sus últimas hojas en blanco— y el mismo corrimiento alcanza a los bloques B.1,
B.2 y C. Ver §16.22.)*

#### 15.3.3 · 4.1.1.3.7 b) «Borde libre» — impresa 79 / PDF 82

**Dice «altura, diámetro o flecha»: CONFIRMADO, literal y exacto.**

> *«El borde libre en alcantarillas es un parámetro muy importante a tomar en cuenta durante
> su diseño hidráulico, por ello, las alcantarillas **no deben** ser diseñadas para trabajar a
> sección llena, ya que esto incrementa su riesgo de obstrucción, afectando su capacidad
> hidráulica.*
> *Se recomienda que el diseño hidráulico considere como mínimo el 25 % de la altura,
> diámetro o flecha de la estructura.»*

Tres cosas que este apartado resuelve de un golpe:

1. **V1 no necesita ninguna analogía para el marco.** La fuente enumera **tres** magnitudes,
   una por familia de forma, y **«altura» es la primera que escribe**. Para el marco la
   magnitud es la altura interior, **por texto expreso**, no por extensión.
2. **El numeral es MÁS general que el código, no menos.** `Geometria.y_sobre_D` conserva su
   nombre (§4.1) y pasa a `y / seccion.altura`. Lo que el nombre `y/D` sugiere —que el
   Manual habla de un diámetro— **nunca fue cierto**: la nota de `MC_HHD.4.1.1.3.7b` ya
   declara que la fuente no escribe «y/D» y que el 0.75 es derivación del 25 %.
3. **Dos caracteres en dos oraciones.** La primera **prohíbe** («no deben ser diseñadas para
   trabajar a sección llena»); la segunda **recomienda** el 25 %. El proyecto endurece la
   segunda y eso ya sale en `bloque_umbrales`. **No cambia con la forma.**

#### 15.3.4 · 4.1.1.3.7 c) «Socavación local a la salida» — impresa 80 / PDF 83

**d₅₀ es función sólo de V (y de g): CONFIRMADO sobre la página renderizada.**

La ec. (49) es `d50 = V² / (3.1 · g)` y su lista de variables completa es:

> *«d₅₀ : Diámetro medio de los elementos de protección (m) · V : Velocidad media del flujo a
> la salida de la alcantarilla (m/s) · g : Aceleración de la gravedad (m/s2)»*

**Ninguna dimensión de la estructura entra en la fórmula.** El único «diámetro» del apartado
es el de la **piedra**, no el del conducto. `M6_proteccion.laushey_d50(*, V)` ya tiene esa
firma exacta: **la Fase 6 no se toca en todo este plan**, y eso es un resultado, no una
omisión.

Se confirma además, por segunda vía independiente, que **este numeral define `g` sin
número** — sólo con su unidad —, que es el objeto de la discrepancia `DIS-HR-G-LAUSHEY`, hoy
`ABIERTA_CONTRA_HOJA_DE_RUTA`. **La v8 sigue mal en ese punto mientras no se corrija**: quien
la lea sin leer el código creerá que el 9.8 es cita de la pág. impresa 80, y no lo es.

### 15.4 Lámina Nº 03 — existe, y hay que decir con precisión qué sostiene y qué no

**Existe. Página impresa 209 / página PDF 212**, en el Capítulo V — ANEXOS (portada del
capítulo: impresa 204 / PDF 207). Leída sobre la página renderizada a escala 4, y el cajetín
a escala 8.

**El cajetín tiene tres celdas** y su título general, literal, es:

> **«SECCIONES TÍPICAS DE ALCANTARILLAS CON PROTECCIÓN A LA ENTRADA Y SALIDA»**

**Trae TRES figuras, no dos**, apiladas verticalmente, cada una con su título centrado
debajo:

1. **ALCANTARILLA TIPO TUBERÍA METÁLICA CORRUGADA**
2. **ALCANTARILLA TIPO MARCO DE CONCRETO**
3. **ALCANTARILLA TIPO MARCO DE CONCRETO EN CRUCE DE CANAL DE RIEGO**

**El título de la tercera aparece exacto, carácter por carácter.** Es la sección típica del
caso exacto de la Familia C, dibujada en la norma peruana vigente, y hoy **no está citada en
ninguna parte del repositorio**.

Rótulos legibles en esa tercera figura, leídos sobre recorte a escala 9: `BORDE DE CANAL`
(dos veces, a izquierda y derecha), `EJE`, `ENTRADA`, `SALIDA`, `S%`, `SOLADO`, `a`, y
`VARIABLE` cuatro veces. **No** aparecen en ella `CALZADA`, `EMBOQUILLADO LONGITUDINAL` ni
`CAMA DE APOYO`: ésos pertenecen a las figuras 1 y 2 y el volcado de texto plano de la página
los mezcla, que es el error fácil aquí.

#### ¿Debe entrar al registro normativo? **Sí, y como `Cita` de tipología, con su alcance acotado por escrito.**

**Lo que sostiene:** que el Manual **reconoce, nombra y dibuja** la alcantarilla tipo marco de
concreto **en cruce de canal de riego** como sección típica, con solado y con protección de
entrada y salida. Es el respaldo normativo directo del **tipo de estructura de la Familia C**,
y hoy ese tipo se apoya sólo en la Sec. 2.3 de la hoja de ruta, que **no es fuente primaria**.
Con la lámina citada, «la Familia C es de marco» deja de ser una decisión del proyecto y pasa
a ser una lectura del Manual.

**Lo que NO sostiene, y hay que escribirlo en el propio objeto:** **ninguna magnitud**. Barrido
con expresión regular sobre todo token con dígito de la página PDF 212, el resultado completo
es `['209', '03']` — el folio y el número de lámina. **Cero cotas numéricas en las tres
figuras.** Toda dimensión está acotada como `VARIABLE` o con literal alfabético `a`, `b`, `c`
sin tabla de valores. El contraste que fija el punto y demuestra que la ausencia es deliberada
y no un fallo del extractor: **la Lámina Nº 04 sí acota** (`0.15m`, `0.20m`, `0.30m`, `0.40m`,
`0.60m`, `0.80 min.`, `1.00m`).

**Forma en que entra (para C2):**

- Una **`Cita`** `MC_HHD.LAMINA_03`, `pagina_impresa="209"`, `pagina_pdf=212`,
  `titulo_numeral` = el cajetín, `texto_literal` = `Verbatim` del rótulo de la tercera figura,
  `caracter=Caracter.DEFINICION`, **`metodo=IMAGEN`** — es un plano; leerla por extracción de
  texto es exactamente lo que `MetodoDeVerificacion` existe para obligar a declarar.
- Una **`AfirmacionNegativa`** colgada de ella: `que_no_dice="la Lámina Nº 03 no acota ninguna
  dimensión"`, `ambito_barrido="las tres figuras de la página impresa 209 (PDF 212), leídas
  sobre la página renderizada; el único token numérico de la página es el folio y el número de
  lámina, frente a la Lámina Nº 04 que sí acota siete cotas"`. Sin ella, la cita se leerá
  antes o después como si respaldara una geometría.
- Una **`Discrepancia`** interna del Manual — ver §15.8, defecto **D-6**.

> **Y la contrapartida honesta, porque esta cita es tentadora:** con la lámina en el registro,
> `secciones_cajon_normalizadas` **sigue siendo `[A]` sin valor**. La lámina respalda el
> **tipo**, no el **tamaño**. Cualquier constante `[N]` que se apoye en la Lámina Nº 03 para un
> ancho, una altura, un espesor o una longitud de solado tendría la etiqueta equivocada.

### 15.5 `sucs_fundacion` — el numeral es su primer consumidor PLAUSIBLE, y todavía no basta

**El planteo de §10-CN punto 3 es correcto en su premisa y hay que matizarlo en su
conclusión.** La premisa: la Sec. 3.1 de la v8 dice «suelo de fundación deficiente → orientar
a marco de concreto», y el num. 4.1.1.3.4 a) **sí lo respalda**, literal e impreso (impresa 72
/ PDF 75). Confirmado.

**Estado medido de la columna hoy:**

- `variables_entrada.py::_Columna["sucs_fundacion"]` la declara con `criterio_destino=
  "c_phi_fundacion"` y `DeEnsayo(...)`, y su `trazabilidad_exigida` ya dice literalmente que
  *«es obligatoria en el encabezado de Sec. 1.2 aunque hoy ningún módulo la lea: su consumidor
  previsto es `c_phi_fundacion`, todavía vacío»*.
- `c_phi_fundacion` es `NIVEL_EXPEDIENTE` y `sin_consumidor` declarado: lo consumen E1–E5 de
  la Sec. 9.3, que esta CLI no ensambla.
- `modelos.py` ya declara por escrito que la obligatoriedad y la ausencia de lector **son las
  dos correctas a la vez**.

**Lo que falta para cablearlo, y son tres cosas, no una.** Ninguna la hace esta sesión:

1. **El numeral no define «mala calidad».** Dice *«suelos de fundación de mala calidad»* y no
   da ni un umbral, ni una lista de símbolos SUCS, ni un CBR. **El mapeo SUCS → «mala calidad»
   no está en el Manual**, y ponerlo sin declararlo es rellenar un vacío en silencio. Hace
   falta un criterio nuevo — llamémoslo `sucs_fundacion_deficiente` — con la lista de símbolos
   que el proyecto considera deficientes, **`[A]` o `[C]` según la fuente que lo respalde**, y
   **sin valor** hasta que el tesista lo declare. El candidato de fuente peruana es la **E.050**;
   la tabla de calidad por CBR del **Manual de Suelos num. 4.5.4** *no* sirve: clasifica la
   **subrasante**, no el suelo de **fundación**, y confundirlas sería el mismo género de error
   que `NOR-PUE-01`.
2. **El carácter no soporta una regla dura.** El párrafo es **RECOMENDACIÓN atenuada**
   («**Generalmente**, se recomienda»). No autoriza a **descartar** un tipo de estructura ni a
   **imponer** el marco: autoriza a **orientar**, y la memoria tiene que decir «orienta», no
   «obliga». Un `Fundamento` con `verbo=OBLIGA` sobre este párrafo **quedaría sin sostén y T11
   lo rechazaría** — que es exactamente lo que T11 existe para hacer.
3. **`_Columna.criterio_destino` es `Optional[str]`, uno solo.** Cablear un segundo consumidor
   obliga a decidir si el campo pasa a tupla o si el destino cambia. **Es cambio de esquema**,
   toca `variables_entrada` y su test, y **no cabe en C5**: pertenece a **C6** (frente F5,
   entradas), que es donde `variables_entrada` y `dominios` se tocan.

> **Veredicto de §15.5.** El num. 4.1.1.3.4 a) es hoy el **primer consumidor plausible y el
> único candidato con numeral** de `sucs_fundacion` — hasta ahora su único destino declarado
> era `c_phi_fundacion`, de **expediente**, de modo que la columna no tenía ningún consumidor
> de **perfil**. Pero **no es todavía un consumidor**: entre el numeral y la columna falta un
> criterio de mapeo que la norma no da.
>
> **Y lo correcto en este alcance es NO crear ese criterio todavía**, que es la conclusión
> contraria a la que se llega por inercia. Un `Criterio(valor=None)` **detiene el cálculo**
> (`CriterioPendienteError`), y la única salida a esa regla —`opcional=True`— **no encaja
> aquí**: el catálogo la define para el criterio que *«refina un valor que la norma ya fija»*,
> de modo que sin declarar *«el consumidor aplica el valor normativo por defecto y el cálculo
> sigue»*. Aquí **no hay valor normativo por defecto**: el Manual no define «mala calidad».
> Crearlo como bloqueante deja las dos salidas malas: si algún módulo lo invocara, **detendría
> la corrida** por una elección de tipo que en la Familia C **ya está tomada** por la Sec. 2.3;
> y si no lo invoca ninguno —que es lo que pasaría hoy—, entraría en `criterios_sin_valor()` y
> la memoria y la GUI lo anunciarían como **vacío bloqueante que nadie tiene obligación de
> contestar**, que es literalmente el defecto que la bandera `opcional` se creó para retirar.
> Y marcarlo `opcional=True` sería usar la bandera para lo que no es, que es exactamente la
> confusión que su propio docstring llama *«grave»* en los dos sentidos.
>
> **Por tanto: la columna queda sin cablear, y el hueco queda registrado** —numeral, mapeo
> ausente y cambio de esquema de `criterio_destino`— como deuda de §13, para abrirla el día
> que una sesión implemente de verdad la elección de tipo a partir del suelo. **Cablearla en
> C5 sería inventar el mapeo; declarar el criterio ahora sería frenar el pipeline entero por
> una decisión ya tomada.**

### 15.6 (c) La declaración de la sustitución del criterio de dimensionamiento de la Familia C

Ésta es la pregunta que más importa de §10-CN, y la respuesta tiene dos mitades: **el texto**
y **el vehículo**. El vehículo se decidió **midiendo el código**, no por estilo.

#### 15.6.1 El hecho que hay que declarar, dicho con precisión

Conviene enunciarlo mejor de como lo enuncia el prompt, porque la formulación exacta cambia
lo que se declara. **No es que el criterio de la Sec. 2.3 se sustituya por el de la Familia A.**
Medido sobre `M1_clasificacion.PERFILES`:

- `PERFILES[Familia.A].verificaciones_aceptacion = ("V1", "V2", "V4", "V5")`
- `PERFILES[Familia.C].verificaciones_aceptacion = **None**`, con el comentario ya escrito
  *«Sec. 2.3 no declara conjunto propio»*

Es decir: **la Sec. 2.3 nunca le dio a la Familia C un conjunto de aceptación.** Le dio **un
requisito** —*«No puede alterar la rasante hidráulica ni el borde libre del canal»*— y ninguna
verificación lo implementa. Lo que hace este alcance no es cambiar un conjunto por otro: es
**correr la batería general de la Fase 5 sobre un punto cuyo único requisito propio queda sin
evaluar**. Dicho así, la declaración se puede escribir sin exagerar ni suavizar.

#### 15.6.2 El texto exacto de la declaración

> **SUSTITUCIÓN DEL CRITERIO DE DIMENSIONAMIENTO — FAMILIA C (cruces de canal y dren).**
>
> La Sec. 2.3 de la hoja de ruta enuncia, para la Familia C, un requisito que ninguna otra
> familia tiene: la obra **no puede alterar la rasante hidráulica ni el borde libre del
> canal**. **Esta corrida no evalúa ese requisito.** La verificación que lo evaluaría —VC1—
> necesita el nivel de agua de diseño del canal y su borde libre, que no son columna de la
> Sec. 1.2 ni los aporta ningún tablero, y queda **diferida al expediente**.
>
> Lo que esta corrida evalúa en su lugar es la batería general de la Fase 5, cuyos numerales
> son neutros respecto de la forma de la sección: **V1** acota el tirante dentro del barril al
> 75 % de su altura interior (num. 4.1.1.3.7 b); **V4** acota la carga a la entrada bajo la
> subrasante de la **vía** (Manual de Suelos num. 4.5.4, por la analogía ya declarada); y
> **V4b** acota la relación entre esa carga y la altura del barril contra un tope adoptado por
> el proyectista. Los tres son el criterio de aceptación de una **alcantarilla de paso**.
>
> **La sustitución no es conservadora, y por eso se declara en vez de suponerse.** Los tres
> protegen la carretera y el conducto; **ninguno protege el canal**. Y no lo hacen porque
> **miden contra otra cota**: V1 compara el tirante contra la altura del propio barril, y V4
> compara la carga a la entrada contra la subrasante de la **vía**. El nivel que el requisito de
> la Sec. 2.3 protege —la rasante hidráulica del canal más su borde libre— **es un dato que este
> cálculo no tiene**, y ningún umbral puede acotar un nivel que no conoce. Por tanto no hay
> relación de orden garantizada entre los tres umbrales evaluados y el que no se evalúa: un
> punto puede cumplir V1, V4 y V4b **y aun así** elevar el nivel de agua aguas arriba por encima
> del borde del canal, sin que nada en esta memoria lo señale.
>
> **Por tanto, y mientras VC1 no exista: un veredicto «cumple» en un punto de Familia C
> significa que la obra es admisible como alcantarilla de paso. NO significa que sea admisible
> como cruce de canal.**
>
> **Qué cierra esta declaración:** el nivel de agua de diseño y el borde libre del canal (ANA
> o Junta de Usuarios del Bajo Piura), y la implementación de VC1 (§13).

#### 15.6.3 El vehículo: `bloque_alcance`, y por qué no los dos que el prompt proponía

**Mi lectura difiere de la del prompt en la primera mitad y coincide en el fondo de la
segunda.** Las tres razones son medidas, no de criterio:

**(1) `bloque_acotaciones` NO puede llevarla, por dos motivos y cada uno basta.**

- *Mecánico, medido corriendo el código:* `M11.acotaciones_declaradas()` filtra
  `c.vacio_verificado and criterio_efectivo(k).valor is not None`. Ejecutado sobre el catálogo
  actual devuelve **`['cobertura_minima_aashto']`**, y **no existe hoy ningún criterio con
  `vacio_verificado` y `valor=None`**. Los cuatro criterios que C5 crea son **todos sin valor
  por mandato**. Una acotación sería, por tanto, **invisible exactamente durante todo el nivel
  de perfil** —que es cuando la advertencia hace falta— y aparecería sólo después, cuando el
  tesista declare los valores.
- *Categórico, y es el que manda:* `bloque_acotaciones` es *«lo que el proyectista adoptó donde
  la norma no dice nada»*. Aquí **la fuente no calla**: la Sec. 2.3 habla, dice qué hay que
  cumplir, y el proyecto **no lo cumple todavía**. Eso no es una adopción sobre un vacío, es un
  **diferimiento de una exigencia declarada**. Meterlo en acotaciones sería reetiquetar una
  deuda como una decisión.

**(2) `esquema.Interpretacion` no tiene dónde colgarse ni dónde imprimirse.** Medido:
`Interpretacion` sólo es campo de `Cita` y de `TablaNormativa`; y en `M11_reporte` hay **un
solo** consumidor, `_interpretacion_tabla_10()`, **cableado a `MC_HHD.T10`**. Un
`Cita.interpretacion` llega hoy a `ventana_normativa` y al manifiesto, **no a la memoria**.
Y además **no hay `Cita` de la que colgarla**: la Sec. 2.3 es la hoja de ruta, no un documento
de `normas/`; el requisito de no alterar el canal se apoyaría en la Ley 29338 y la DG-2018,
que son **fuentes ausentes** del registro — el mismo motivo por el que `F5.V5` está en
`SIN_FUNDAMENTO`.

**(3) `bloque_umbrales` tampoco, y por una razón concreta que conviene dejar escrita.** Sus
funciones toleran `citas=()` (`caracter_del_umbral` devuelve `"SIN CITA"`), pero
**`fundamento_del_umbral` es incondicional**: llama a `_reg.fundamento(umbral["fundamento"])`,
y un `Fundamento` **exige al menos una cita del registro**. VC1 no tiene ninguna. Una entrada
de VC1 en `UMBRALES_DE_VERIFICACION` **rompería la construcción del bloque**.

**Lo que SÍ la lleva, y es el vehículo del §4.5 «Lo que falta y a quién» en su variante de
alcance:**

| Pieza de la declaración | Vehículo | Por qué ése |
|---|---|---|
| **La declaración entera**, una vez por punto de Familia C | **`bloque_alcance`**, vía un `Bloqueo(fase="Fase 5 - Verificaciones", etapa="VC1 - no alteración de la rasante hidráulica ni del borde libre del canal", tipo="DiferidoPorAlcance", diferido_por_alcance=True, mensaje=<el texto de §15.6.2>)` emitido por `cli` | Es el bloque que **imprime SIEMPRE** —su propio docstring dice que en alcance de expediente tampoco desaparece— y **no depende de que ningún criterio tenga valor**. Es **por punto**, de modo que nombra los puntos afectados. Y ya existen los precedentes exactos: `cli._cabezal_diferido` (cli.py) y `cli._diferir_fase_8` — **ese es el nombre; CN escribió `_fase8_diferida`, que no existe (§15.10, punto 4)**. `diferido_por_alcance=True` es lo que impide que además cuente como defecto del expediente en `Informe.cerrado` |
| **La advertencia junto al número**, en el desarrollo de V1 y de V4b del punto | **`PasoDeMemoria.nota_del_proyecto`**, que M11 imprime bajo `<dt class="interpretacion">Lo que pone el proyecto</dt>` (`M11_reporte`, ~1076) | **Aquí el prompt tenía razón: es una interpretación.** Sólo que el objeto que lleva una interpretación **por punto** a la memoria no es `esquema.Interpretacion` sino este campo, que M4 y M5 ya usan. Y es la lección de `NOR-HDS-05`: *un aviso que no señala el punto afectado es el «nadie se entera»* |
| **La deuda, para que no se pierda de vista** | **§13 de este documento** (ya está) + la actualización del tracker | El registro de deuda no es la memoria |

> **Regla NOR-HID-04 en este caso.** Las tres tipografías son «lo que la fuente **dice**», «lo
> que el proyecto **lee**» y «lo que el proyecto **hace**». Aquí **la primera no aplica**: no
> hay cita de `normas/` que entrecomillar, porque el requisito es de la hoja de ruta. Por eso
> la declaración puede viajar en un solo `mensaje` sin pegarse a ninguna cita — y por eso
> mismo **no puede** presentarse como si fuera norma: el texto de §15.6.2 nombra su fuente
> («la Sec. 2.3 de la hoja de ruta») en su primera línea, deliberadamente.

**La premisa del vehículo está MEDIDA, no supuesta.** Corriendo hoy
`python3 cli.py tests/ejemplo_puntos.csv --luz 2.75 --alcance perfil --html …` sobre el fixture
—una corrida que termina con *«El expediente NO cierra»* porque quedan criterios sin valor— el
HTML generado **sí trae** el bloque de alcance, con su encabezado «Alcance declarado de la
corrida» y el conteo «Etapas diferidas al expediente: **8**». Es decir: **el bloque imprime
con el expediente abierto**, que es exactamente la condición en la que la declaración tiene que
verse y en la que una acotación no se vería.

**Cómo se le da forma al mensaje, porque el vehículo tiene una restricción que hay que
respetar.** `bloque_alcance` pinta el fundamento con `_esc(b.mensaje)`: **escapa el HTML y lo
mete en UNA celda de tabla**. El texto de §15.6.2 son siete párrafos con negritas; volcado tal
cual saldría con los asteriscos literales y en un solo bloque ilegible. **C5 tiene dos salidas
y ninguna es reescribir `_esc`:** o el `mensaje` se redacta en prosa corrida sin marcas —
perdiendo la jerarquía visual pero conservando entero el argumento —, o `bloque_alcance` gana
una rama para el diferimiento de una verificación, como ya tiene una para el diferimiento por
criterio (`if b.criterio: … else: …`). **La segunda es la que conserva el texto**, y es un
cambio de M11 que C8 puede absorber; la primera cabe en C5 sola. Que se elija una u otra,
pero que **no se deje el texto entrando por `_esc` con las negritas puestas**.

**Comprobación que C5 debe dejar en verde** (criterio de aceptación #6 de §11), y son **dos**,
porque la auditoría mostró que una sola verifica media declaración (§15.10, punto 4):

1. **El primer vehículo.** Repetir la corrida de arriba y comprobar que la cadena «no evalúa ese
   requisito» aparece en el HTML **antes** de que ningún criterio nuevo tenga valor. Si sólo
   aparece con los criterios declarados, el vehículo elegido está mal.
2. **El segundo vehículo, que hoy NO se puede ejercitar con el fixture tal como está.** C-01
   trae `Q_m3s` vacío a propósito (`M0_carga._VACIAS_FAMILIA_C`) y **se detiene antes de llegar a
   V1 y a V4b**, de modo que su `nota_del_proyecto` no se emite nunca. Hace falta un caso —fila
   nueva del fixture o `--datos-externos` en el test— que **llegue a las verificaciones**, y
   comprobar allí que la nota sale junto al número. Sin ese segundo caso, la mitad del diseño de
   §15.6.3 queda sin prueba.

### 15.7 (b) Los `Fundamento` que C3, C4 y C5 necesitan

**Regla que gobierna los ocho, y es T11:** `Registro.problemas_de_integridad` exige que
**al menos una** de las citas de un `Fundamento` tenga un `caracter` compatible con su
`verbo` (`VERBO_COMPATIBLE_CON`; verificado en `registro.py`: la condición es
`any(...)`, no `all(...)`, precisamente para que V2 pueda colgar de su exigencia y de su
recomendación a la vez). Por eso **cada bloque de abajo lleva el carácter de cada cita
anotado**: es lo que hay que comprobar antes de escribirlo, no después.

**Ocho citas no existen todavía.** Van marcadas `⛔ POR TRANSCRIBIR (C2)` y **ningún
fundamento que dependa de ellas se puede construir hasta que C2 las transcriba y
`test_normativa_pdf.py` las verifique** — cuáles quedan bloqueados y cuáles no está medido más
abajo. Sus páginas están en §15.3 y §15.4:

| Id propuesto | Qué transcribe | Impresa / PDF | `caracter` |
|---|---|---|---|
| `MC_HHD.4.1.1.3.4a#TIPOS` | *«Los tipos de alcantarillas comúnmente utilizadas … son; marco de concreto, …»* | 71 / 74 | `DEFINICION` |
| `MC_HHD.4.1.1.3.4a#NIVELES` | *«Las alcantarillas tipo marco de concreto de sección rectangular o cuadrada **pueden** ubicarse a niveles que se requiera…»* | 72 / 75 | `PERMISO` |
| `MC_HHD.4.1.1.3.4a#MARCO` | *«Generalmente, **se recomienda** emplear este tipo de alcantarillas cuando se tiene la presencia de suelos de fundación de mala calidad.»* | 72 / 75 | `RECOMENDACION` |
| `MC_HHD.4.1.1.3.4a#MULTIPLES` | *«…recomendándose utilizar obras con mayor sección transversal libre, sin subdivisiones.»* | 72 / 75 | `RECOMENDACION` |
| `MC_HHD.4.1.1.3.7d` | *«Las dimensiones de las alcantarillas deben permitir efectuar trabajos de mantenimiento y limpieza en su interior de manera factible.»* | 80 / 83 | `EXIGENCIA` |
| `MC_HHD.LAMINA_03` | rótulo de la 3.ª figura, `metodo=IMAGEN` | 209 / 212 | `DEFINICION` |
| `HDS5_3ED.A.3#FORMAS` | *«coefficients for rectangular (box) shapes should not be used for nonrectangular … shapes and vice-versa»* | A.3 | `EXIGENCIA` |
| `HDS5_3ED.TC2#cajon_*` | **las once filas de la familia «Box, Reinforced Concrete»** de la Tabla C.2, con sus configuraciones de aletas (0.4 – 0.7). Obliga además a **ampliar el `Acotada` de `T_HDS5_C2`**, cuya razón deja de ser cierta | C.6 / 216 | `DEFINICION` |

**Comprobación ejecutada de los ocho, contra el registro construido** (no a ojo): los **ocho ids
están libres** —ninguno colisiona con los diecisiete de `fundamentos.py`— y las seis citas que
§15.7 da por **existentes** existen con el `caracter` que se les atribuye: `HDS5_3ED.A.2`
`definicion`, `HDS5_3ED.TA.1` `definicion`, `HDS5_3ED.3.3.3#HO` **`aproximacion`** (que
`VERBO_COMPATIBLE_CON` admite para `DEFINE`, junto con `definicion`), `MC_HHD.4.1.1.3.6`
`definicion`, `MC_HHD.4.1.1.3.6#T09` `definicion` y `MC_HHD.4.1.1.3.4a` `exigencia`.

**Y el reparto de dependencias, que es lo que ordena a C2 y C5:** cinco de los ocho
—`F4.FORMA_HDS5`, `F4.SECCION`, `F4.YC_RECT`, `F3.SECCION_CANAL` y `F4.N_CAJON`— **ya se pueden
construir hoy**, porque al menos una cita existente sostiene su verbo. Los otros **tres**
—`F3.TIPO_MARCO`, `F3.MANTENIMIENTO` y `F3.CELDAS`— tienen **todas** sus citas por transcribir y
**están completamente bloqueados por C2**. Son justamente los tres que sostienen el tipo de
estructura, el mínimo de mantenimiento y el número de celdas: **C2 no es opcional antes de C5.**

**Y un patrón del archivo que los ocho tienen que respetar, medido sobre los diecisiete
vigentes:** ninguno de sus `por_qué` entrecomilla texto de la fuente — `F5.V1` dice *«El Manual
lo escribe como el 25 % de la altura de la estructura»*, que es **paráfrasis sin comillas**. El
`por_qué` se imprime en la memoria, de modo que una frase entrecomillada ahí sería una **segunda
transcripción** fuera de `Registro.textos_literales()`. Los bloques de abajo llevan ya la
corrección; la denuncia y su origen están en §15.10, punto 5.

---

#### Para C3 — HDS-5 Forma 2

```python
FORMA_HDS5 = _fundamento(
    id="F4.FORMA_HDS5",
    fase=F4,
    que_paso=("Forma de la ecuacion de control de entrada del HDS-5 que "
              "aplica a esta seccion, y por que"),
    por_que=(
        "El HDS-5 no tiene UNA ecuacion de control de entrada no sumergido: "
        "tiene DOS formas, y cual se usa no lo elige el proyectista, lo fija "
        "la carta de la Tabla A.1 a la que pertenece la seccion. La Forma 1 "
        "arranca del tirante critico y corrige por pendiente; la Forma 2 es "
        "un ajuste directo sobre el caudal adimensional y NO lleva el termino "
        "Ks*S. La diferencia no es de precision: son dos regresiones "
        "distintas sobre dos conjuntos de ensayos, y sus constantes K y M "
        "estan ajustadas cada una a SU forma. Por eso la memoria imprime que "
        "forma se uso: un lector que vea K y M sin saber en que ecuacion "
        "entraron no puede rehacer el numero."),
    verbo=Verbo.DEFINE,
    citas=("HDS5_3ED.A.2",          # DEFINICION -> sostiene DEFINE
           "HDS5_3ED.TA.1",         # DEFINICION
           "HDS5_3ED.A.3#FORMAS"),  # EXIGENCIA  # ⛔ POR TRANSCRIBIR (C2)
    que_pasa_si_no_se_hace=(
        "Es el error que la sesion C3 existe para evitar: copiar la Forma 1 y "
        "cambiarle las constantes. El termino Ks*S sobreviviria en una "
        "ecuacion que no lo tiene, y con Ks = -0.5 RESTA carga: el HW saldria "
        "menor que el real y V4, V4b y el tamizado de 7.A se evaluarian del "
        "lado no conservador, sin que nada avise -- exactamente la forma de "
        "MAT-D10, pero por una via que ninguna guardia de signo detecta, "
        "porque el resultado sigue siendo positivo."),
)
```

> **Cuidado con el `verbo` aquí.** Es `DEFINE` y no `OBLIGA` aunque la cita `#FORMAS` sea una
> exigencia: lo que el paso hace es **elegir una ecuación**, y el HDS-5 la **define**. La
> exigencia (`no cruzar coeficientes entre formas`) es la **restricción** sobre esa elección,
> no el motivo del paso. Escribir `OBLIGA` pasaría T11 y diría algo falso.

---

#### Para C4 — `SeccionRectangular`

```python
SECCION = _fundamento(
    id="F4.SECCION",
    fase=F4,
    que_paso=("Area, perimetro mojado y radio hidraulico de la seccion, para "
              "el tirante de trabajo"),
    por_que=(
        "El num. 4.1.1.3.6 prescribe Manning y define sus tres variables de "
        "seccion -- area hidraulica, perimetro mojado y radio hidraulico -- "
        "por su significado y su unidad, y escribe R = A/P como unica "
        "relacion entre ellas. Lo que NO dice es como se calcula A ni como se "
        "calcula P: eso depende de "
        "la forma, y ESTE numeral no fija ninguna. Ahi es donde entra la "
        "seccion como abstraccion: no es una generalizacion que el proyecto "
        "se inventa para que le quepan dos formas, es el hueco que el propio "
        "numeral deja al calculo. Un circulo lo llena por el angulo mojado y "
        "un rectangulo por B*y; el numeral es el mismo para los dos, y por "
        "eso el procedimiento tambien."),
    verbo=Verbo.DEFINE,
    citas=("MC_HHD.4.1.1.3.6",),    # DEFINICION -> sostiene DEFINE
    que_pasa_si_no_se_hace=(
        "Se escribe un segundo motor de calculo para la otra forma. Es "
        "SIS-A-07 y es el antipatron numero uno de la §12: dos motores, uno "
        "con casos patron y otro sin ellos, que empiezan iguales y divergen "
        "en la primera correccion que solo se aplique a uno."),
)

YC_RECT = _fundamento(
    id="F4.YC_RECT",
    fase=F4,
    que_paso="Tirante critico de la seccion, y la energia critica H_c",
    por_que=(
        "El tirante critico no se calcula porque interese por si mismo: se "
        "calcula porque DOS pasos posteriores lo consumen. La Forma 1 del "
        "control de entrada arranca de H_c/D, y el control de salida necesita "
        "h_o = max(TW, (d_c + D)/2). En la seccion circular no hay solucion "
        "cerrada y hace falta un segundo Brent; en la rectangular el ancho "
        "superficial es constante y la condicion de energia minima se "
        "despeja: y_c = (q^2/g)^(1/3) con q = Q/B. Que sea exacta no es un "
        "lujo de elegancia -- retira la clase entera de fallos de "
        "convergencia que LimiteNumericoError cubre en la circular "
        "(SIS-G-02), donde un Q diminuto lleva el resolutor a un angulo "
        "donde el area se cancela."),
    verbo=Verbo.DEFINE,
    citas=("HDS5_3ED.3.3.3#HO",     # sostiene DEFINE (definicion/aproximacion)
           "HDS5_3ED.A.2"),         # DEFINICION
    que_pasa_si_no_se_hace=(
        "El control de salida se queda sin h_o y la Forma 1 sin H_c: los dos "
        "pasos que producen el HW gobernante. Y si en vez de la solucion "
        "cerrada se reusa el Brent de la circular, se arrastra a la "
        "rectangular una fragilidad numerica que en ella NO existe."),
)
```

> **Qué NO lleva un `Fundamento` en C4, y es la mitad del trabajo.** `y_c = (q²/g)^(1/3)` es
> **álgebra**, no norma: sale de la condición de energía mínima, no de un numeral. El
> `Fundamento` funda **por qué el paso existe** (dos pasos posteriores lo consumen); la fórmula
> viaja en `PasoDeMemoria.formula` y su `formula_cita_id` apunta al numeral que **la exige**,
> no a uno que la imprima. Inventarle una cita a la fórmula sería la clase de defecto que
> `SIN_FUNDAMENTO` existe para no cometer.

---

#### Para C5 — catálogo, criterios y verificaciones del cajón

```python
TIPO_MARCO = _fundamento(
    id="F3.TIPO_MARCO",
    fase=F3,
    que_paso=("Tipo de estructura del cruce: alcantarilla tipo marco de "
              "concreto de seccion rectangular"),
    por_que=(
        "El marco de concreto no es una importacion ni una excepcion en este "
        "Manual: lo nombra el PRIMERO entre los tipos comunmente utilizados "
        "en carreteras del pais, cuenta la seccion rectangular y la cuadrada "
        "entre las mas usuales, PERMITE expresamente ubicarlo a la cota que "
        "se requiera -- que es justo lo que un cruce a nivel de canal "
        "necesita -- y RECOMIENDA emplearlo con suelos de fundacion de mala "
        "calidad. Ademas lo DIBUJA para este caso exacto: la Lamina N 03 "
        "trae una figura de marco de concreto en cruce de canal de riego. La "
        "asignacion del tipo a la Familia C la hace la Sec. 2.3 de la hoja "
        "de ruta; lo que estas citas aportan es que esa asignacion tiene "
        "respaldo en la fuente primaria y no solo en la hoja."),
    verbo=Verbo.RECOMIENDA,
    citas=("MC_HHD.4.1.1.3.4a#TIPOS",     # DEFINICION    ⛔ POR TRANSCRIBIR (C2)
           "MC_HHD.4.1.1.3.4a#NIVELES",   # PERMISO       ⛔ POR TRANSCRIBIR (C2)
           "MC_HHD.4.1.1.3.4a#MARCO",     # RECOMENDACION -> sostiene RECOMIENDA
           "MC_HHD.LAMINA_03"),           # DEFINICION    ⛔ POR TRANSCRIBIR (C2)
    que_pasa_si_no_se_hace=(
        "El tipo de estructura de la Familia C se apoya solo en la Sec. 2.3 "
        "de la hoja de ruta, que no es fuente primaria, y la memoria no "
        "puede citar ningun numeral para la decision que gobierna todo lo "
        "demas del punto."),
)

SECCION_CANAL = _fundamento(
    id="F3.SECCION_CANAL",
    fase=F3,
    que_paso=("Adopcion de la seccion del cajon en un cruce de canal de "
              "riego, fuera del piso de 0.90 m"),
    por_que=(
        "El piso de 0.90 m del num. 4.1.1.3.4 a) NO se aplica aqui, y no "
        "porque el proyecto decida saltarselo: el mismo numeral que lo fija "
        "lo EXCEPTUA, en la misma oracion, para los cruces de canales de "
        "riego, y ordena adoptar alli la seccion segun cada diseno "
        "particular. La Familia C ES ese conjunto de cruces. Lo que el "
        "numeral hace no es liberar la seccion: la traslada del catalogo al "
        "diseno, y por eso la progresion B*H de este proyecto es una "
        "adopcion declarada y no una lectura de la norma."),
    verbo=Verbo.OBLIGA,
    citas=("MC_HHD.4.1.1.3.4a",),   # EXIGENCIA -> sostiene OBLIGA
    que_pasa_si_no_se_hace=(
        "Se hereda al cajon un piso que su propio numeral le levanta, o -- al "
        "reves -- se lee 'de acuerdo a cada diseno particular' como si fuera "
        "un valor. Las dos contradicen la fuente, por lados opuestos."),
)

MANTENIMIENTO = _fundamento(
    id="F3.MANTENIMIENTO",
    fase=F3,
    que_paso=("Cota inferior de la progresion de secciones: dimension "
              "interior que permite mantener y limpiar el conducto"),
    por_que=(
        "Levantado el piso de 0.90 m, la seccion del cajon NO queda sin cota "
        "inferior normativa. El num. 4.1.1.3.7 d) exige, sin distinguir "
        "forma alguna, que las dimensiones permitan efectuar el "
        "mantenimiento y la limpieza EN SU INTERIOR de manera factible. Es "
        "una exigencia SIN NUMERO: obliga a que exista un minimo y deja al "
        "proyecto decir cual. Esa es exactamente la forma de un vacio "
        "declarable -- la norma pide el requisito y no da la cifra --, y por "
        "eso 'secciones_cajon_normalizadas' es [A] con vacio verificado y no "
        "una eleccion libre."),
    verbo=Verbo.OBLIGA,
    citas=("MC_HHD.4.1.1.3.7d",),   # EXIGENCIA  ⛔ POR TRANSCRIBIR (C2)
    que_pasa_si_no_se_hace=(
        "La progresion de secciones del cajon se lee como una decision "
        "puramente economica o hidraulica, y el minimo se fija por el caudal. "
        "Es como se llega a un cruce que pasa el agua y no se puede limpiar, "
        "que es el mismo fallo que el piso de 0.90 m evita en las Familias A "
        "y B por otra via."),
)

N_CAJON = _fundamento(
    id="F4.N_CAJON",
    fase=F4,
    que_paso=("Coeficiente de rugosidad de Manning del cajon de concreto, "
              "por analogia declarada dentro del grupo A de la Tabla N 09"),
    por_que=(
        "La Tabla N 09 SI cubre al cajon por el TITULO DE SU GRUPO, que "
        "habla de conducto cerrado con escurrimiento parcialmente lleno y no "
        "de tuberia: es el unico grupo de la tabla que describe una "
        "alcantarilla. Lo que no tiene es una FILA que nombre la seccion "
        "rectangular. El vacio es de fila y no de grupo, y por eso la "
        "analogia se declara DENTRO del grupo que ya cubre la estructura "
        "-- entre filas separadas por un atributo que no es la forma -- y es "
        "mas estrecha que la de 'n_manning_hdpe', que cruza material. El "
        "rango se toma completo, minimo y maximo: la regla de doble n pide "
        "los dos extremos, porque n_max es conservador para capacidad y "
        "n_min para velocidad y socavacion."),
    verbo=Verbo.DEFINE,
    citas=("MC_HHD.4.1.1.3.6",          # DEFINICION -> sostiene DEFINE
           "MC_HHD.4.1.1.3.6#T09"),     # DEFINICION
    que_pasa_si_no_se_hace=(
        "Se toma el n del concreto 'porque el cajon es de concreto', que es "
        "una analogia igual de real pero SIN DECLARAR: la memoria imprimiria "
        "un valor [N] apoyado en una fila cuyo rotulo dice 'tubo', y un "
        "revisor que abra la pag. impresa 75 no encontraria el cajon por "
        "ninguna parte."),
)

CELDAS = _fundamento(
    id="F3.CELDAS",
    fase=F3,
    que_paso="Numero de celdas del cajon: una sola, o multicelda",
    por_que=(
        "El Manual toma partido y hay que citarlo donde se decide: ante "
        "capacidad de arrastre del curso -- palizada, troncos, material de "
        "cauce -- RECOMIENDA usar obras con mayor seccion transversal libre, "
        "SIN SUBDIVISIONES, porque cada tabique es un punto donde la palizada "
        "se traba. La multicelda no esta prohibida; lo que el numeral hace es "
        "invertir la carga de la prueba: quien la adopte tiene que decir por "
        "que, y no al reves. Por eso el numero de celdas es un criterio "
        "declarado y no un supuesto del codigo."),
    verbo=Verbo.RECOMIENDA,
    citas=("MC_HHD.4.1.1.3.4a#MULTIPLES",),  # RECOMENDACION  ⛔ POR TRANSCRIBIR (C2)
    que_pasa_si_no_se_hace=(
        "V6 sigue siendo trivialmente verdadera porque MD no sabe hacer "
        "multibarril -- que es una propiedad del PROGRAMA, no del diseno --, "
        "y el dia que sepa, la verificacion se vuelve falsa en silencio. Es "
        "la trampa que la regla vinculante #10 anticipa."),
)
```

#### Lo que C5 **no** tiene que escribir, y conviene que quede dicho

**`F5.V1` no necesita ningún cambio para el marco, y ésa es la comprobación más útil de esta
sesión.** Su `por_que` ya está escrito en términos de **altura de la estructura**, no de
diámetro, y el numeral que lo sostiene enumera las tres magnitudes. **La única mejora es de
paráfrasis:** hoy dice *«El Manual lo escribe como el 25 % de la altura de la estructura»* y
el Manual escribe *«de la altura, diámetro o flecha»*. Es paráfrasis, no cita entrecomillada,
de modo que no viola la regla de la doble transcripción — pero elide justo las dos palabras
que hacen general al numeral. **Completar las tres es una línea, y C5 debería hacerlo.**

**`F5.V6` sigue en `SIN_FUNDAMENTO` y no sale de ahí.** Su razón censada —*«lo que el proyecto
ejecuta no es un cálculo: es una constatación declarativa sin magnitud ni umbral»*— **sigue
siendo cierta** después de C5: `n_celdas_cajon` no convierte a V6 en un cálculo, le da una
procedencia. Lo que C5 añade es `F3.CELDAS`, que funda **el paso que adopta el número de
celdas**, no la verificación. Confundirlos metería un `Fundamento` en un paso que no existe.

> **Defecto menor que se ve al hacer esto, y va a §15.8 (D-7):** la ficha de `F5.V6` en
> `SIN_FUNDAMENTO` remite al num. **4.1.1.3.7 a)**, que es el de la recomendación de TMC Ø48"
> en selva alta. La frase que sostiene lo que la fila V6 de la v8 realmente enuncia —«con
> palizada: sección única mayor»— está en el num. **4.1.1.3.4 a), pág. impresa 72 / PDF 75**,
> que es otro numeral y hoy **no está transcrito**.

### 15.8 (d) Defectos abiertos contra `docs/hoja_de_ruta_alcantarillas_v8.md`

**La v8 no se edita desde aquí** (§0). Se acumulan, con el símbolo del código donde cada
discrepancia se ve, para que quien la corrija sepa contra qué contrastarla. Ninguno de los
ocho duplica una `Discrepancia` ya registrada: las nueve `DIS-HR-*` de
`normativa/discrepancias.py` se revisaron una a una. *(C3 añadió D-10, C4 añadió D-11 y D-12,
C5 añadió D-13 y D-14 y C6 añade D-15 y D-16; los dieciséis siguen sin duplicar ninguna
`DIS-HR-*` — **con una excepción que ya no es duplicado sino ascenso: D-9 está REGISTRADA
desde I3 como `DIS-HR-FORMAS-HDS5`**, declarada en el paso `de_forma` de M4 (la vía 2 del
canal), de modo que su fila de abajo es historia de origen y el objeto vivo es el del
registro. **D-13 roza
`DIS-HR-D-MAX` y no la duplica**, y conviene decir por qué: aquella discrepancia es contra las
tres normas de producto —A760 y M170M no topan el diámetro donde el Anexo B decía—, y D-13 es
contra la **forma de la pregunta**, que presupone que lo que se verifica es un diámetro.)*

| Id | Dónde | Qué dice la v8 | Qué dice la fuente primaria | Dónde se ve en el código |
|---|---|---|---|---|
| **D-1** | **Sec. 3.1**, «Reglas duras **[N]**» · y **Sec. 3.2** | *«**Diámetro mínimo 0.90 m (36")** — num. 4.1.1.3.4 a), pág. 72»*, sin condición; y *«desde 0.90 m (mínimo normativo MTC)»* | La misma oración lo condiciona **dos veces**: *«En carreteras de alto volumen de tránsito…»* y *«**salvo en cruces de canales de riego**…»*. Impresa 72 / PDF 75 | `constantes_normativas.DIAMETRO_MIN_AMBITO` y las dos `CondicionAplicacion` de `MC_HHD.4.1.1.3.4a` ya llevan las dos condiciones. **La v8 no.** Un lector de la v8 aplicaría el piso a la Familia C |
| **D-2** | **Sec. 3.1**, bajo «Reglas duras **[N]**» | *«Suelo de fundación deficiente → orientar a marco de concreto»* | *«**Generalmente, se recomienda** emplear este tipo de alcantarillas cuando se tiene la presencia de suelos de fundación de mala calidad.»* — **recomendación atenuada**, impresa 72 / PDF 75. Y la fuente **no define «mala calidad»** | El párrafo **no está transcrito en el repositorio**: `MC_HHD.4.1.1.3.4a` sólo transcribe el del 0.90 m. Es `NOR-MEM-01` en su forma exacta: una regla dura escrita encima de un «se recomienda» |
| **D-3** | **Sec. 3.1** y **fila V6 de la Fase 5** | *«Con palizada: sección única mayor, no múltiple»* como regla dura, y la fila V6 con ancla **«[N]» y NINGÚN numeral** | La frase que más se le parece dice *«…**recomendándose** utilizar obras con mayor sección transversal libre, sin subdivisiones»* (impresa 72 / PDF 75): **recomendación, no exigencia**. Y el requisito lo sostienen **dos** párrafos de **dos** numerales distintos — ése, y el de 4.1.1.3.7 a) que habla de *«alcantarillas de mayor sección hidráulica»* (impresa 78 / PDF 81) | Un `[N]` sin numeral es lo que `CLAUDE.md` prohíbe de entrada. **La v8 no nombra ninguno de los dos.** Lo que falta transcribir es el de la 72, que es el único que habla de **subdivisiones**, o sea de multicelda |
| **D-4** | **Sec. 3.4**, «Matriz de decisión de material» | *«Concreto reforzado · Vacíos normativos: **Ninguno.** n y velocidad máxima en Tablas Nº 09 y Nº 10…»* | Cierto para la sección **circular** y **falso para el marco**: la Tabla Nº 09 no tiene fila de sección rectangular (§15.3.2). La velocidad de la Tabla Nº 10 sí sirve, porque clasifica por revestimiento | El criterio nuevo `n_manning_cajon` **[N→]** es la prueba: si el concreto no tuviera vacíos, no haría falta |
| **D-5** | **Fase 4, §4.1**, tabla «Tabla Nº 09 — Manning» | Lista cuatro filas y ninguna nota sobre el ámbito de la tabla | El grupo que gobierna se titula *«A.CONDUCTO CERRADO CON ESCURRIMIENTO PARCIALMENTE LLENO»* y **cubre al marco**; lo que falta es la **fila**. La v8 no distingue una cosa de la otra | `constantes_normativas.TABLA_09_GRUPO` ya declara que el grupo A es *«el único grupo de la tabla que describe una alcantarilla»*. La v8 no lo recoge |
| **D-6** | **todo el documento** | La **Lámina Nº 03 no se menciona ni una vez** en la v8, ni en su Fase 3, ni en su Fase 6, ni en su Anexo B | El Manual trae, impresa 209 / PDF 212, una figura titulada **«ALCANTARILLA TIPO MARCO DE CONCRETO EN CRUCE DE CANAL DE RIEGO»**: el respaldo gráfico normativo del tipo de estructura de la Familia C | Hoy no está citada **en ninguna parte del repositorio**. Ver §15.4 para la forma en que entra |
| **D-7** | **Sec. 2.3**, Familia C | Enuncia el requisito *«No puede alterar la rasante hidráulica ni el borde libre del canal»* **sin etiqueta, sin numeral y sin verificación asignada**, mientras que a la Familia A sí le da conjunto de aceptación (V1+V2+V4+V5) | El requisito no sale de ningún numeral del Manual: se apoyaría en la Ley 29338 y la DG-2018, **fuentes ausentes** del registro | `M1_clasificacion.PERFILES[Familia.C].verificaciones_aceptacion = None`, con el comentario *«Sec. 2.3 no declara conjunto propio»*. Es el hueco que §13 llama **VC1** y lo que obliga a la declaración de §15.6 |
| **D-8** | **Fila V7 de la Fase 5** | Enumera cuatro filas de la Tabla 2.4.5.3.1-2 —«Estructura rígida enterrada» 1.30/0.90, «Alcantarillas termoplásticas» 1.30/0.90, flexibles «Entre otros» 1.95/0.90 y «Muros y estribos de retención» 1.35/1.00— y **omite «Pórticos rígidos» (1.35/0.90)** | Es la fila que la regla vinculante **#8** asigna al cajón: la v8 desglosa la tabla por tipo de estructura y deja fuera precisamente el tipo de la Familia C | `constantes_normativas.TABLA_GAMMA_P_FILAS` **sí la tiene** (`EV_porticos_rigidos`, 1.35/0.90). El que no la contempla es el desglose de la v8 |

| **D-9** *(C2, redacción corregida por C3; **REGISTRADA en I3 como `DIS-HR-FORMAS-HDS5`**, `ABIERTA_CONTRA_HOJA_DE_RUTA`, declarada en el paso `de_forma` de M4 — el paquete de corrección de la v8 está en la entrada I3 de §16; **RESUELTA en D9** (§16.20): los cinco puntos del paquete aplicados a la v8 con nota «Corregido (`DIS-HR-FORMAS-HDS5`, D9)», la declaración retirada del paso y la vía 2 censada sin usuario, ficha D9-01)* | **Fase 4, §4.2**, control de entrada | Escribe **una** ecuación de control de entrada no sumergido —la que lleva `Ks·S`— y presenta las constantes `K, M, c, Y` de la Tabla A.1 como si una sola ecuación las consumiera. **C2 escribió que «no menciona que HDS-5 tiene DOS formas», y eso es inexacto: la v8 rotula su ecuación «Forma 1».** Medido sobre el documento entero: la palabra «Forma» aparece **tres veces** y las tres son «Forma 1»; **«Forma 2» no aparece nunca**. La omisión no es más leve por eso, es **más aguda**: rotula una forma y jamás dice que exista otra, de modo que el lector no tiene por dónde enterarse. Y en la línea del `MAT-D10` usa «las dos formas» para nombrar las dos **ramas** (no sumergida y sumergida), que **colisiona con el término del propio HDS-5** | La Tabla A.1 tiene una columna **«Equation Form»** con valores 1 y 2, y el num. A.3 (pág. impresa **A.2** / PDF 191) prohíbe cruzarlas: *«coefficients for rectangular (box) shapes should not be used for nonrectangular … shapes and vice-versa»*. Para el cajón la cosa es inmediata: **la Carta 8 es Forma 1 y las Cartas 9, 10, 11 y 12 son Forma 2**, y la Forma 2 **no lleva `Ks·S`** | `modelos.ConstantesHDS5.forma` y la columna `equation_form` de `T_HDS5_A1`, ambos añadidos por C2. Con la v8 en la mano, quien implemente el cajón copiará la ec. (A.1) y le cambiará las constantes. **La dirección del daño que esta celda escribía quedó REFUTADA por la auditoría de I3**: decía que con `Ks = -0.5` el HW salía «menor que el real, del lado no conservador», mirando el término chico sin mirar el `H_c/D` que la copia arrastra — medido sobre el marco de la línea base (2.00×1.50, Q = 6, S = 0.004, Carta 10 esc. 1), la copia da **3.047 m frente a 1.592 m reales, +91 %, lado CONSERVADOR**: sobrediseño y falsos no-factibles. La dirección corregida vive en `DIS-HR-FORMAS-HDS5.efecto_si_se_sigue_la_otra` y en `F4.FORMA_HDS5` |

| **D-10** *(C3)* | **Fase 4, §4.2**, encabezado «Fuente a citar», y el bloque de código de la §12 | Cita la Tabla A.1 como *«Apéndice A, Tabla A.1, **pág. A.8**»*, en **dos** sitios | **Esa página no lleva folio impreso.** La numeración del Apéndice A termina en **A.7**; las cuatro hojas de tablas (PDF 197–200 — tres apaisadas y la cuarta vertical, que hasta I3 esta celda llamaba «cuatro apaisadas») y la página en blanco que las sigue (201) van **sin numerar** y el Apéndice B reinicia en B.1. Verificado tres veces y de tres formas independientes: en C2 por render del pie, en C3 midiendo el rango vertical de todo el texto de la página —no hay una sola palabra en la banda del pie— y en I3 por texto con coordenadas más render de la página entera, los cuatro bordes (§16.19) | El repositorio ya lo declara en la `nota` de `citas.HDS5_TA1` y en el `donde_leerlo` de `T_HDS5_A1`: «A.8» es una **inferencia por secuencia**, correcta y predicha por la regla de paginación, pero **no una lectura**. La v8 la escribe como si lo fuera, y es la única referencia que le da al lector para encontrar la tabla |

| **D-11** *(C4)* | **«Notas críticas de programación»** (la lista que un programador lee como checklist) | Enuncia **sin condición** dos propiedades que sólo valen para la sección circular: *«**Q(y/D) no es monótona** cerca de sección llena (máximo en y/D ≈ 0.938)»* y *«**M4 necesita tirante crítico:** Q²T/(gA³) = 1, **segundo Brent sobre θ**»* | Las dos son **falsas para el marco**, medido: barrido de 400 tirantes entre 0 y H sobre 2.00 × 1.50 → **Q(y) es estrictamente creciente, sin pico**; y el crítico **se despeja**, `y_c = (q²/g)^(1/3)`, sin segundo solver y sin θ. **La v8 se contradice a sí misma**: su §4.2.1 lo condiciona bien —*«El tirante crítico **en sección circular** no tiene solución cerrada»*—, pero la versión sin condición es la que está en el checklist | `SeccionRectangular.llenado_critico_cerrado` y `M4.tirante_critico`, que bifurca por lo que la sección responde. **La consecuencia no es cosmética:** quien implemente desde el checklist pone un Brent donde hay fórmula cerrada, y con él **reintroduce la clase de fallo de `SIS-G-02`** que la forma cerrada retira |
| **D-12** *(C4)* | **Fase 4, §4.3**, ecuación de pérdida de carga | Escribe `H = (1 + k_e + 19.63·n²·L/R^(4/3))·V²/(2g)` **sin decir qué `R`**, y la única R que la v8 define es la de §4.1, `R = A/P` de la sección circular parcialmente llena | Para un marco hay **dos R distintas y las dos son correctas**, cada una en su régimen: la de **lámina libre** (`P = B + 2y`, sin la losa superior) y la de **sección llena a presión** (`P = 2(B+H)`, con ella). Medido sobre 2.00 × 1.50 m: en `y = H` valen **0.600 m** y **0.4286 m** — un **40 %** —. En la circular **convergen** (en θ = 2π el ancho de la lámina se anula y el perímetro de lámina libre ya es πD), y por eso la ambigüedad de la v8 no se nota | `SeccionRectangular.radio_hidraulico_lleno` frente a `geometria_en(y).R`, con la distinción escrita en el docstring de la clase y fijada en `CP2R_GEOMETRIA_MANNING_RECTANGULAR`. El proyecto **sí** la resuelve, por el criterio `geometria_control_salida = "seccion_llena"`; lo que no la resuelve es la v8, y quien generalice su `R = A/P` al marco se equivoca en un 40 % en el término de fricción |

| **D-13** *(C5)* | **Fase 5, fila V9** | *«**V9** · **Disponibilidad de diámetro** · D requerido ≤ **tope de la norma de producto del material** · **[C]** — nuevo en v7»* (línea 523 de la v8) | Tres cosas y las tres son falsas para el marco. **(a)** La atribución a la norma de producto ya estaba desmentida para el tubo (`DIS-HR-D-MAX`, `NOR-PRO-01`/`-02`) y la v8 la conserva. **(b)** Lo que un marco vaciado in situ tiene no es un tope de producto sino una **serie declarada por el proyectista**: la dimensión que se arma es la que se encofra. **(c)** La etiqueta **[C]** —vacío cubierto con fuente técnica— no se sostiene: no hay fuente técnica ninguna detrás, es **[A]** | `M5.v9_disponibilidad_diametro` bifurca desde C5: para el tubo cita `'D_max_catalogo'`, para el marco `'secciones_cajon_normalizadas'`, y `M2.catalogo` resuelve el `D_max` del marco como la mayor altura de esa serie. La v8 sigue mandando a leer una norma de producto que ni topa el tubo ni existe para el marco |
| **D-14** *(C5)* | **Fase 4, §4.3** (la nota de `k_e`, línea 503) y **el Anexo de etiquetas** (línea 872) | *«Ningún numeral del Manual MTC ni del Manual de Puentes fija el coeficiente de pérdida de entrada k_e. Para la embocadura *square edge with headwall* (adoptada en §9.1), se toma **k_e = 0.5** de **las tablas** de coeficiente de pérdida de entrada del HDS-5»* | **Ni número de tabla, ni página, ni fila, ni rótulo de agrupación** — «las tablas», en plural, para un valor que sale de **una** fila de **una** tabla (C.2, pág. impresa C.6 / PDF 216) —. Y sobre todo: **no dice que esa tabla tenga un bloque propio para el cajón**. Medido: el bloque «Box, Reinforced Concrete» tiene **siete filas con coeficiente** bajo **cuatro rótulos de agrupación**, con valores **0.2, 0.4, 0.5 y 0.7**; una de ellas vale 0.5, igual que la del tubo | Es la regla vinculante **#11** escrita como defecto de la v8. `M4.criterio_ke_de` elige hoy el criterio por forma y `M4.ke_declarado` resuelve el del marco desde una **clave de fila** de `constantes_normativas.KE_HDS5_C2`. Con la v8 en la mano, quien implemente el cajón escribe `ke = 0.5` y **acierta el número con la cita equivocada** — el precedente `NOR-HID-01` —, y deja de acertar en cuanto la embocadura declare aletas |

| **D-15** *(C6, reformulado tras la auditoría)* | **Sec. 2.3 (Familia C)** | La Sec. 2.3 dice de la Familia C que su *«Q = caudal de diseño del canal (ANA / Junta)»* y que está *«Bloqueada por falta del dato de ANA — ver Tablero 3»*: **nombra un dato, en singular** | **Son dos, y el segundo no aparece en ninguna lista.** Medido sobre el pipeline: un punto de Familia C con el caudal declarado **no** se dimensiona — se detiene en **V2b**, que necesita la **pendiente del cauce**, y en un cruce de canal el «cauce» es el canal —. **El defecto es de la Sec. 2.3 y NO del Tablero 3.1**, y la primera redacción de esta fila lo acusaba a él: citaba sólo su columna de alcance («TW de todas las alcantarillas + la Familia C completa») y concluía que «la v8 sólo enumera uno», cuando el **título** de esa fila es *«Caudal de diseño **y geometría** de los drenes y canales receptores»* y la pendiente longitudinal de un canal es geometría suya. Citar una columna de una tabla e ignorar la vecina que cambia la conclusión es el patrón que este repositorio persigue por su nombre; lo encontró la auditoría adversarial de C6 | `cli.CLAVES_EXTERNAS` (la clave `S_cauce`, nueva) y `M1_clasificacion.PERFILES[Familia.C].campos_requeridos`, que pasó de `("Q_m3s",)` a `("Q_m3s", "S_cauce")`. **El tablero sí cubre el dato; lo que no lo enumeraba era el proyecto**: `datos_pendientes` reclamaba sólo el caudal, y la nota de `PERFILES[Familia.C]` decía «el dato» en singular. Quien preparase el pedido a la Junta leyendo la Sec. 2.3 pedía el caudal y no la pendiente |

| **D-16** *(C6)* | **Fase 5, fila V2b** y **Sec. 7.B** | V2b se apoya **sólo en el HDS-5** (num. 5.3.3 «Sedimentation»), y la Sec. 7.B enuncia que la alcantarilla sigue la pendiente del cauce **sin numeral** | **La norma peruana dice explícitamente lo que el proyecto hace, en tres sitios, y la v8 no nombra ninguno.** Verificado con `verificador-normativo` contra el PDF: **(a)** el num. **4.1.1.3.3**, cuyo título impreso es literalmente **«Pendiente longitudinal»** (impresa 71 / PDF 74), liga pendiente con **sedimentación** con verbo `debe` — *«La pendiente longitudinal de la alcantarilla debe ser tal que no altere desmesuradamente los procesos geomorfológicos, como la erosión y sedimentación…»* —, o sea es el numeral nacional del objeto exacto de V2b; **(b)** el num. **4.1.1.3.1** (impresa 70 / PDF 73) trae *«La ubicación óptima de las alcantarillas depende de su alineamiento y pendiente, la cual se logra proyectando dicha estructura siguiendo la alineación y pendiente del cauce natural»*, que es la fuente peruana directa de la regla de Sec. 7.B; **(c)** el num. **4.1.1.3.7 a)** (impresa 78 / PDF 81) recomienda *«no modificar la pendiente natural del curso de agua a lo largo de la alcantarilla»* | Medido: **`grep "4.1.1.3.3"` da CERO coincidencias en `src/` y en la v8** — o sea que **no existe en el código ni en la fuente normativa del proyecto**, que es lo que importa. La primera redacción de esta fila decía «no existe en **ninguna parte** del proyecto», y eso sobrepasaba la medición: el numeral y su frase ya estaban en la §15.2 de **este mismo documento**, anteriores a C6. Lo encontró la auditoría adversarial; se corrige aquí porque una fila de defectos que exagera su propia evidencia se deja de creer entera. De 4.1.1.3.1 el repositorio **sí** tiene la cita, pero transcribe **sólo** la oración de la luz de 6.0 m; la de la pendiente está en el mismo numeral y la misma página y no está registrada. La degradación de V2b de `[N]` a `[C]` **está bien hecha** —4.1.1.3.7 a) recomienda y no da umbral—, pero retirarlo como exigencia no era razón para dejarlo fuera del expediente de citas como recomendación concurrente |

**Recordatorio, no defecto nuevo:** `DIS-HR-G-LAUSHEY` sigue en estado
`ABIERTA_CONTRA_HOJA_DE_RUTA` y esta sesión la **reconfirmó por segunda vía independiente**
(§15.3.4): el num. 4.1.1.3.7 c) define `g` sin número. **La v8 sigue mal ahí.**

#### Huecos del repositorio que esta sesión destapó (no son de la v8)

| Id | Símbolo | Qué falta | Quién lo cierra |
|---|---|---|---|
| ~~**R-1**~~ **cerrado en C2** | `citas.MC_HHD_4_1_1_3_4a` | Transcribe **sólo** el párrafo del 0.90 m, con `caracter=EXIGENCIA`. Los párrafos de **PERMISO** y **RECOMENDACIÓN** que sostienen el tipo de la Familia C no están | **C2** — `#TIPOS`, `#MARCO`, `#MULTIPLES` (§15.7) |
| ~~**R-2**~~ **cerrado en C2** | `citas` / `tablas` | **No existe cita del num. 4.1.1.3.7 d)**, que es la única exigencia sin número que acota la sección del cajón tras levantarse el piso de 0.90 m | **C2** — `MC_HHD.4.1.1.3.7d` |
| ~~**R-3**~~ **cerrado en C2** | `constantes_normativas.TABLA_09_FILAS` | Transcribe cuatro filas del grupo A. **`afinado` no está**, y es la única fila del ítem sin forma en el rótulo: la candidata a la analogía del cajón | **C2**, y **C5** elige y declara cuál toma (§15.3.2) |
| ~~**R-4**~~ **cerrado en C2** | `constantes_normativas.TABLA_09_FILAS` | Sus valores de A.2 son la lectura **corregida** del corrimiento y el bloque **no remite a `DIS-MCHHD-T09-A2-DESPLAZADA`**, que está declarada en `normativa/tablas.py`. Quien lea sólo `constantes_normativas` y vaya a la página encuentra otros tres números | **C2** — una línea de remisión; la discrepancia ya existe y **no hay que volver a demostrarla** |
| ~~**R-5**~~ | ~~`SIN_FUNDAMENTO` de `F5.V6`~~ | **RETIRADO por la auditoría adversarial (§15.10, punto 7).** CN afirmó que la ficha remitía al numeral equivocado, y es falso por partida doble: el num. **4.1.1.3.7 a) se titula literalmente «Material sólido de arrastre»** —el mismo nombre que V6— y contiene *«alcantarillas de mayor sección hidráulica»*; y la cláusula prospectiva de la ficha apunta al Ø48" **para lo que esa cláusula dice**, que es un diámetro mínimo por zona. **La ficha está bien y no se toca.** *(De paso: `SIN_FUNDAMENTO` es una `Tuple[Tuple[str,str,str], ...]`, no un dict — la notación con corchetes que CN usó sería un `TypeError`.)* | — |
| **R-9** | `M6_proteccion.proteccion_salida` (docstring) | Afirma que `longitud_proteccion_salida` está *«hoy sin valor — la llamada se detiene con `CriterioPendienteError`»*. **Medido: vale `5.0` con `sensibilidad=(3.0, 8.0)`.** Docstring que describe un estado que dejó de ser cierto | fuera del alcance de este plan; se registra aquí porque salió al comprobar que la Fase 6 no se toca |
| ~~**R-10**~~ **cerrado del todo en C5** (transcripción en C2; acoplamiento y `Acotada`, en C5) | `normativa/tablas.py::T_HDS5_C2.alcance` | Es `Acotada` con la razón *«…el catálogo de conductos de la Sec. 3.2 **no ofrece sección cajón**: ninguna de esas filas puede aplicarse a un punto de este corredor»*. **C5 destruye esa premisa** en cuanto M2 devuelva un candidato de marco. Es el antipatrón que §12 enumera: *«No dejar un `Acotada` describiendo un alcance que ya no es el suyo»* | **C2** transcribió el bloque «Box, Reinforced Concrete» y **ya reescribió la `Acotada`**, que hoy dice *«desde C2 la transcripción cubre las tres familias que la tabla imprime»* — C5 lo comprobó y no había nada que ampliar allí —. Lo que **sí** quedaba era el comentario de cierre de la tabla, que decía *«ABRIRLO POR FORMA ES DE C5»*: eso ya pasó, y C5 lo reescribió declarando los **dos** consumidores. El acoplamiento lo cierra `ke_entrada_cajon`, criterio **nuevo**, y no una modificación de `ke_entrada` |
| **R-11** | `normativa/citas.py::HDS5_TA1`, campo `pagina_impresa` | Dice `"A.8"`, y **esa página no imprime folio**. C2 lo anotó en la `nota` de la cita; C3 lo reconfirmó por una vía distinta (rango vertical del texto de la página) y **sigue sin corregirse**: el campo afirma un número que el documento no imprime. Lo que sí es sólido e inequívoco es **PDF 197** más el título literal de la tabla | fuera del alcance de C3 (punto 9): tocar `pagina_impresa` mueve un campo que **T6** usa para predecir la página desde la regla de paginación, y esa interacción hay que resolverla, no esquivarla |
| **R-12** | `normativa/citas.py::HDS5_3ED.3.1.3#TRANSICION` | Su `Verbatim` termina en *«…connecting them with a line tangent to both curves»* y **la fuente continúa** *«, as shown in Figure 3.4.»*. Es una **elisión final sin marcar** bajo el rótulo «texto literal»: el mismo patrón que `CLAUDE.md` denuncia en la tercera condición de `h_o` y que C2 ya corrigió en `#MULTIPLES`. Las palabras citadas son exactas; lo que falta es la marca de corte. Verificado contra PDF 86 | **anotado y no corregido en C3** (punto 9). Es una línea, y va con quien cierre la familia de elisiones: arreglarla mezclada con la bifurcación de forma la volvería invisible, que es lo que C1 y C2 dejaron por escrito |
| **R-13** *(C4)* | `M3_hidraulica`, línea de import | Importa `SeccionCircular` y **no la usa**: las tres apariciones restantes del nombre en el archivo son comentarios, y un comentario no sostiene un import. Es **anterior a C4** —medido sobre `05d8a5e`, el `origin/main` con que arrancó la sesión— y es de C1, que mudó la geometría a `modelos` y dejó el import detrás | anotado y no corregido (punto 11 del prompt de C4: un defecto ajeno se anota y se sigue). Es una línea, y va con quien toque los imports de M3 — probablemente **C6**, que reescribe las entradas |
| **R-6** *(revisado en C6, propuesto y parado)* | `variables_entrada._Columna.criterio_destino` | Es `Optional[str]`, un solo destino. Un segundo consumidor de `sucs_fundacion` obliga a decidir tupla o cambio de destino: **es cambio de esquema** | **C6 lo midió y NO lo cambió**, que es lo que su brief pide: como `sucs_fundacion` **no se cablea** (C6-01), nada fuerza todavía el segundo destino, y mover el contrato que la memoria y la GUI leen sin un caso que lo pida sería cambiar el esquema por adelantado. Ficha **C6-02** en `docs/decisiones_diferidas.md` |
| ~~**R-7**~~ **cerrado en C2** (`DIS-MCHHD-LAMINA-03-TMC`) | `normativa/discrepancias.py` | El cuerpo del Manual describe **mal su propia Lámina Nº 03**: dice *«se aprecia secciones típicas de alcantarillas tipo marco de concreto»* (impresa 73) y la **primera de sus tres figuras es tubería metálica corrugada** (impresa 209). Contradicción **interna de la fuente primaria**, no contra la v8 | **C2** — una `Discrepancia` de estado `ABIERTA`, para que un revisor que cuente las figuras no crea que la cita está mal puesta |
| ~~**R-8**~~ **cerrado en C5** | `criterios_adoptados['factores_carga_aashto']` | Su comentario justificaba la fila del tubo diciendo *«No es "Pórticos rígidos" … la Familia C, de marco o multicelda, sale sin candidatos»*: describía un estado que C5 deja de ser cierto. Faltaba además la clave del cajón | **C5** reescribió el comentario —lo que separa las dos filas no era nunca el catálogo, era el **tipo de estructura**— y añadió `"cajon": {"EV": "EV_porticos_rigidos"}` por la regla vinculante **#8**. **La clave queda sin consumidor hasta C7**, y eso está escrito en los dos extremos: en el propio comentario y en el docstring de `M5.v7_flotacion`, que es quien consume `M8.factores_carga_flotacion` |
| **R-16** *(C6, encontrado por la auditoría)* | `normativa/manifiesto.py::_linea_por_mencion` | **El manifiesto puede reanclar una fila a un símbolo DISTINTO al regenerarse, y lo hizo.** Resuelve con `min(menciones, key=lambda n: abs(n - linea_actual))`: la mención más CERCANA, no la del símbolo correcto. Medido: la fila `↻ NF_profundidad_m` apuntaba a `M0:87`, que era `_VACIAS_ESTUDIO_GEOTECNICO` —el símbolo que sostiene lo que la fila afirma—; con las +30 líneas de C6 ese símbolo se fue a la 120, y la mención más cercana a 87 pasó a ser la **74** (Δ13), una entrada dentro de la tupla `_NUMERICAS`, en vez de la 120 (Δ30). El commit del manifiesto lo consolidó sin decirlo. **Los dos sitios mencionan el identificador**, de modo que `test_toda_fila_que_cita_un_identificador_lo_nombra_en_su_destino` **no puede distinguirlos**: por eso pasó | **CERRADA PARA ESTA FILA, Y NO POR EL NÚMERO.** La primera corrección le puso el número bueno (120) y declaró «comprobado que el generador la acepta: 0 referencias resincronizadas». La segunda auditoría demostró que esa prueba es **vacua** —cualquier mención es un punto fijo del regenerador, también la equivocada— y midió la caducidad: **22 líneas**. Lo que la cierra es anclar la fila al símbolo que la DEFINE, `_VACIAS_ESTUDIO_GEOTECNICO`, porque una definición tiene bloque y un bloque no se desliza; comprobado insertando esas mismas 22 líneas, el ancla siguió al símbolo. Con dos tests: uno concreto para esta fila y un **trinquete** (`MAX_REFERENCIAS_QUE_PUEDEN_DESLIZARSE`). **La heurística sigue igual** —es `manifiesto.py`, no entradas— pero ya no hace falta tocarla para cerrar una fila: basta citar la definición. Ver **R-17** |
| **R-17** *(C6, segunda auditoría)* | `docs/manifiesto_citas.md` — **17 referencias**, medidas | **El mismo deslizamiento de R-16, en otras diecisiete filas.** Son las que se resuelven POR MENCIÓN y cuyo archivo de destino menciona el símbolo en más de un renglón: hoy apuntan a donde dicen, y pueden dejar de hacerlo con la próxima inserción sin que nada falle. Las peores por número de candidatas: `M4:188` (41 menciones), `M9:617` (9), `M8:324` (8). Y una es asimétrica **dentro de su propia fila**: en `md:351`, `[M9:334]` ancla a la constante `CRITERIO_FACTORES_CARGA` y `[M8:324]` a un renglón de **docstring**, teniendo `M8` la constante homónima en la 198 | **no es de C6**, que es entradas. **La caducidad está medida y es la de R-16: 22 líneas.** Ese es el umbral exacto —`|120 − (77 + k)| < k` ⇒ `k > 21.5`— con que una inserción por encima devuelve un ancla al símbolo equivocado, y se comprobó insertando esas 22 líneas: bajo la fila vieja el ancla cayó dentro de `_NUMERICAS`; bajo la fila anclada a su definición siguió al símbolo. Las 17 restantes tienen la misma forma y cada una su propio umbral, que es la distancia a su mención vecina. Se deja **con trinquete**: `tests/test_manifiesto_citas.py::test_el_ancla_por_mencion_ambigua_solo_decrece` fija el techo en 17 y el mensaje dice cómo bajarlo — anclar la fila a un símbolo que el archivo DEFINA —. **A QUIÉN LE TOCA: a ninguna sesión de la familia C en particular, y por eso se dice así en vez de endosárselo a la siguiente.** No es una tarea de registro que haya que planificar entera: cada una de las 17 se cierra **por separado**, citando en su fila un símbolo que el archivo defina, sin tocar `manifiesto.py` y sin coordinar con las otras. Lo que sí es concreto es **quién las va a mover primero**: `C7` toca `M8_estructural` y ahí viven dos de las 17 (`M8:197` y `M8:324`), de modo que es la primera sesión que corre el riesgo; el trinquete la avisa si aparece una decimoctava y las dos que mueva son las suyas para cerrar |
| **R-18** *(C8)* | `normativa/registro.py` — **9 de 38 `Parte.cita_id`**, medidas | **Nueve partes de discrepancia anuncian una cita que nadie transcribió**, y el campo se documenta como «ancla al registro». Nadie lo notó porque la validación mete estos ids en el conjunto de `referenciadas` —para que una cita no cuente como huérfana— y **nunca comprobó que existieran**: un id que solo sirve para excusar a otro de estar huérfano no se comprueba jamás. Las nueve: `HDS5_SI_1985.EC4B#K`, `MP.A.11.3.1#KAE`, `MP.2.8.1.1.14.2.1#ROCA`, `MP.2.8.1.1.14.1#EXC`, `MP.2.3.1.1.12.3#EXC_ESTATICA`, `AASHTO_LRFD_9.11.6.3.3#EXC`, `ASTM_A760.T1#DIAMETROS`, `AASHTO_M170M.T1_T5#DIAMETROS`, `AASHTO_LRFD_9.3.11.6.4#LS` | **no se cierra inventando nueve citas** (regla 8 de `CLAUDE.md`). Se le dio el primer consumidor y se hizo VISIBLE: la memoria imprime «cita anunciada y NO transcrita al registro» en vez de un ancla rota, y `test_canal_discrepancias.py::test_el_censo_de_partes_sin_cita_transcrita_solo_decrece` pone trinquete en 9. Ficha **C8-01** |
| **R-19** *(C8)* | `tests/test_memoria_sustentada.py::test_M11_no_calcula_y_sobre_D` | **La guardia que persigue la aritmética de M11 excluía `ast.Attribute` a la izquierda de la división, que es la forma exacta del defecto que persigue.** `hidraulica.HW / resultado.D` —que estuvo en `_tabla_diseno` desde antes de SIS-A-07 y sobrevivió a su corrección— no la disparaba nunca. La exclusión se puso para dejar pasar rutas de `pathlib`, y un `Path` a la izquierda de `/` es casi siempre un `Name`; un **atributo** a la izquierda de `/`, en un módulo de reporte, es una magnitud | **CERRADA.** La exclusión se cambia por la lista cerrada de atributos que de verdad son rutas (`.parent`, `.parents`), y se añade un test que le da la expresión exacta y exige que la marque —la mutación que la guardia vieja no mataba—. El caso vivo se cerró además **por dato**: `ResultadoHidraulico.HW_sobre_D_salida`, que lo calcula M4 |
| **R-20** *(C8)* | `tests/test_sin_literales.py::_numeros_de_cuerpo` | **El barrido de literales de las plantillas llevaba desde SIS-C-11 en verde sobre un hueco.** El marcador de plantilla es `%%nombre` y NO lleva cierre; el patrón era `%%[^%]*%%`, que exige dos `%%` y por tanto **emparejaba cada marcador con el siguiente, borrando el cuerpo entero que hay entre los dos**. La plantilla de perfil tiene 14 marcadores: la mitad de su cuerpo no se miraba nunca. Es la misma forma del `FACTOR_MURO_TABLA` que `CLAUDE.md` cuenta —un test satisfecho por lo que no llega a mirar— | **CERRADA.** Patrón `%%\w+`. Lo destapó C8 al añadir un marcador, que cambió los emparejamientos y dejó a la vista un «13 647 caracteres» de prosa que llevaba ahí desde S18. Ese número queda censado por su nombre en la función, no exento por un patrón ancho |
| **R-21** *(C8)* | `tests/test_gui_contrato.py::test_la_GUI_corre_el_alcance_de_perfil_de_punta_a_punta` | **Un aserto obsoleto dentro de un test que se salta.** Afirmaba que el tablero de criterios pendientes de la ventana muestra exactamente dos claves (`TR_evento_extremo`, `remanso_derecho_via`) y son **TRES** desde que la Familia C entró en el CSV de perfil: falta `embocadura_cajon`, que es lo primero que le falta a C-01. No lo vio nadie porque el test se salta en cuanto no hay entorno gráfico, que es el caso del contenedor de desarrollo. **Un test saltado no defiende su aserto**, y la configuración «ventana Tk: no» de `CLAUDE.md` dice cuántos hay así: uno | **CERRADA en el aserto** (`tablero_antes`, tres claves) **y no verificada por ejecución**: en este contenedor no hay `tkinter` en ningún intérprete, de modo que el test sigue saltándose. Se dice así en vez de darlo por corrido |
| **R-22** *(C8)* | `normativa/registro.py::discrepancias_abiertas` | **Un docstring afirmaba un consumidor que no existía**: «M11 las imprime». M11 no importaba el módulo por ninguna parte, y de las 23 discrepancias declaradas llegaban DOS a la memoria, las dos por accidente —con el id escrito a mano dentro de la justificación de un criterio o de la nota de una cita—. Es la primera de las dos lecciones de §4.5 en su forma pura: **una declaración en un docstring no imprime nada** | **CERRADA.** El docstring dice ahora lo que la función es —el censo completo, material de manifiesto— y la memoria consume `discrepancias_que_tocan`, que filtra. Ficha **C8-02** |
| **R-23** *(C8, encontrado auditando el contrato de §4.5)* | `criterios_adoptados._verificar_criterio` frente a `M11.acotaciones_declaradas` | **Las dos mitades de `vacio_verificado` miran valores distintos, y eso lo hace INALCANZABLE para todo criterio que sea vacío POR DISEÑO.** `acotaciones_declaradas()` filtra por `criterio_efectivo(k).valor is not None` —o sea que una adopción declarada EN CALIENTE cuenta, y con razón: cubre el vacío igual que si estuviera en el archivo—; pero `_verificar_criterio` rechaza `vacio_verificado` cuando el valor **del archivo** es `None`. Los criterios del cajón no tienen valor en archivo **a propósito** —es el criterio de salida del nivel de perfil—, de modo que su valor de archivo es permanentemente `None` y el campo **nunca** se les puede poner. Tres de ellos llevan un comentario que dice «quien declare el valor tiene que añadirlo, con este texto», y **quien declara el valor lo declara con `--declarar`, que no toca el archivo**: la instrucción es infollowable justo para los criterios a los que se dirige. Medido sobre la corrida del entregable: `bloque_acotaciones` lista **uno** (`cobertura_minima_aashto`), y los siete del cajón no salen por ahí | **se reporta, no se cambia.** El vacío que `cobertura_minima_cajon` cubre **sí llega a la memoria** —por su ficha de `bloque_criterios`, con «De dónde sale (R1)» y el razonamiento entero en `fuente`—, de modo que no hay información perdida: hay un bloque que sub-reporta. Arreglarlo es cambiar qué SIGNIFICA `vacio_verificado` —de «este valor cubre un vacío» a «el valor de este criterio cubrirá un vacío»— y eso toca la semántica de `criterios_adoptados` para todo el proyecto, no solo para la Familia C. **El brief de C8 anticipaba el hallazgo con el remedio «si falta uno, se arregla EN EL CRITERIO», y el remedio no está disponible**: la guardia lo rechaza. Ésa es la mitad que hay que decidir, y no es de esta familia |
| **R-24** *(C8, y lo encontró la auditoría adversarial refutando el filtro)* | `M11_reporte.citas_en_que_descansa` --- antes, la lectura de `paso.citas_textuales` en `_discrepancias_que_toca` y en `bloque_discrepancias` | **UN PASO CARGA NUMERALES POR CUATRO PUERTAS Y EL CANAL LEÍA UNA.** `citas_textuales` es la puerta obvia; las otras tres son `formula_cita_id` —que se imprime al lado de la fórmula—, `umbral.cita_id` y, sobre todo, `Fundamento.citas`, que son los numerales que sostienen el `por_qué` **y el `por_qué` se imprime**. Medido: 13 citas llegan a la corrida de C-01 por las puertas indirectas. **Y no era teórico.** La memoria de C-01 nombra la **Tabla A.1 del HDS-5 cinco veces** —es de donde salen K, M, c, Y y Ks del control de entrada, que producen el único HW que C-01 publica, el gobernante— y `DIS-HDS5-APENDICE-G`, que dice que el título de esa tabla remite a un «Appendix G» que la 3.ª edición **no tiene**, no llegaba. El revisor que quisiera confirmar la fila seguía el título, buscaba el Apéndice G, no lo encontraba, y la memoria callaba | **CERRADA.** El arreglo no cablea ningún id: hace que el canal lea lo que ya existe, que es lo que el docstring de `discrepancias_que_tocan` prometía. El criterio queda dicho de una vez: **llega la discrepancia sobre un numeral en el que la memoria APOYA algo, no solo sobre el que ENTRECOMILLA.** Medido: cerrar el hueco añade EXACTAMENTE esa una y ninguna de las etapas que `--alcance perfil` difiere. De 7 a 8 en la memoria de C-01 |
| **R-25** *(C8, misma auditoría)* | `criterios_adoptados`, campo `resolucion` de `'clase_sitio'` y de `'F_pga'` | **El defecto que C8 dijo cerrar, sobreviviendo por un campo de texto.** La memoria imprimía el id `DIS-HR-30M-VS-100FT` dentro de la prosa de `resolucion`, que el bloque de criterios sin valor publica tal cual, y el filtro excluía la discrepancia **con razón** —esta corrida no invoca `clase_sitio`—. Resultado: una sigla que el lector no puede resolver en el documento, que es exactamente «un id suelto dentro de un párrafo» | **CERRADA.** Los ids salen de la prosa; el argumento se queda. El id se declara en `Criterio.discrepancias`, que es el canal, y un test nuevo fija la regla sobre el PRODUCTO: **si un id aparece en la memoria, tiene que tener su bloque** |
| **R-15** *(C6)* | `normativa/citas.py` — `MC_HHD.4.1.1.3.1` y el num. 4.1.1.3.3, ausente | Faltan **tres transcripciones** que la norma peruana sí imprime sobre la pendiente de la alcantarilla, y que hoy V2b y la Sec. 7.B sustituyen con el HDS-5 o con nada. Están **verificadas** —numeral, título literal, página impresa y página PDF— en D-16, de modo que quien las traiga no tiene que volver a medirlas: sólo transcribirlas como `Verbatim` con su test en `test_normativa_pdf.py` | **no es de C6**, que es entradas y no registro: traer un `Verbatim` nuevo es el oficio de una sesión de transcripción (el precedente es `C4-6`). Se anota con la evidencia entera para que sea barato |
| **R-14** *(C5)* | `M8.factores_carga_flotacion`, `M8.empuje_flotacion_kn_m`, `M8.peso_relleno_kn_m`, `M2.diametro_exterior` | **V7 corre sobre un marco y todavía no es correcta**, y el defecto lo **abre C5**: antes ningún punto de Familia C llegaba a la Fase 5. Son tres cosas: los dos cálculos de M8 suponen un **cilindro**; `diametro_exterior = D + 2t` y `espesor_pared` indexan por diámetro designado en mm, que es la columna «Wall Thickness» de una norma de **tubería**; y `factores_carga_flotacion` indexa por `material.tipo.value`, de modo que el marco recibe la fila del **tubo**. El mínimo de las dos filas es 0.90 y por eso **el número de V7 no cambia**: lo que sale mal es la **fila que la memoria imprime** (`NOR-HID-01` otra vez) | **C7**, puntos 1, 2 y 6 de su brief. C5 lo deja **declarado en el consumidor** —docstring de `M5.v7_flotacion`— y no lo silencia |

### 15.9 Correcciones a ESTE documento

Las cinco primeras salen de la verificación de CN y **se corrigen aquí porque §6 y §13 son
vinculantes**: una regla vinculante mal fundada se cita literal en una memoria y ahí ya es una
cita falsa. **La sexta y la séptima las añadió C4** y son de la misma familia, con el
agravante de que el texto corregido **se imprime**.

1. **Regla vinculante #6 de §6 — el porqué, no la conclusión.** Dice *«El subgrupo "a.
   Concreto" del grupo A trae solo filas de **tubo**»*. **Seis de sus siete filas dicen «tubo»;
   la séptima, `afinado`, no dice nada de forma.** La conclusión de la regla —no hay fila de
   cajón, y el n del marco es un vacío que se cubre con `[N→]`— **se sostiene entera**; lo que
   se sustituye es su justificación, por la reformulación de §15.3.2, que además es más
   fuerte: **el vacío es de fila, no de grupo.**
2. **§15 (encabezado anterior) y §10-CN punto 2 — «una de sus dos figuras».** La Lámina Nº 03
   trae **TRES** figuras (§15.4). La tercera es la del cruce de canal de riego y su título es
   exacto; la primera es de **tubería metálica corrugada**, que es lo que hace que el Manual se
   describa mal a sí mismo (**R-7**).
3. **§10-CN punto 4 y §13 — «el marco se dimensionará por V1/V4/V4b, que es el criterio de una
   alcantarilla de paso, NO el de un cruce de canal».** El fondo es correcto; la forma sugiere
   una **sustitución** de un conjunto por otro, y medido sobre `M1_clasificacion.PERFILES` **la
   Sec. 2.3 nunca le dio a la Familia C un conjunto de aceptación**. Lo que ocurre es que se
   corre la batería general sobre un punto cuyo **único requisito propio queda sin evaluar**.
   La declaración de §15.6.2 está redactada sobre esta lectura, no sobre la del prompt.

4. **§6 necesita una regla vinculante más, y la trae la auditoría (§15.10, punto 1).** Ninguna
   de las diez reglas cubre `k_e`. Propuesta de **#11**, con la forma de las otras: *«El `k_e` de
   la Tabla C.2 del HDS-5 tiene familia propia para el cajón. El 0.5 que el proyecto usa sale de
   la fila `Square-edge` del bloque «Pipe, Concrete»; el bloque «Box, Reinforced Concrete» tiene
   once filas y va de 0.4 a 0.7 según las aletas. `ke_entrada` deja de ser un valor fijo y queda
   acoplado a `embocadura_cajon`, y el `Acotada` de `T_HDS5_C2` — cuya razón es que el catálogo
   no ofrece sección cajón — hay que ampliarlo.»*
5. **§10-CN punto 1 pedía «fase por fase, paso por paso, qué numeral lo sostiene», y esa pregunta
   sola no basta.** `ke_entrada` tiene numeral, tiene fuente y tiene etiqueta correcta, y aun así
   cambia con la forma. La pregunta que hay que añadir, y que §15.1 ahora lleva, es: **¿la TABLA
   de la que sale el valor enumera sus filas por algo que el marco no es?** Con la primera
   pregunta sola, `ke_entrada` pasa desapercibido; con la segunda, salta a la primera lectura.

**Reglas que la verificación CONFIRMA sin matices, y conviene decirlo tan explícitamente como
las correcciones:** la **#1** (el cajón no hereda el piso de 0.90 m: la excepción es expresa y
está en la misma oración) y la **#7** (la Tabla Nº 10 clasifica por `TIPO DE REVESTIMIENTO`;
**no** se abre `v_max_cajon`).

6. **§15.7, `F4.SECCION` — el sujeto de la frase, corregido contra la fuente primaria (C4).**
   La redacción decía *«eso depende de la forma, y **el Manual** no fija ninguna»*, y ese texto
   **se imprime en la memoria**: es el `por_qué` de un paso. Verificado contra el PDF, num.
   **4.1.1.3.6**, pág. impresa **74** / PDF **77**: el numeral prescribe Manning, define A, P y
   R **por su significado y su unidad** —*«A : Área de la sección hidráulica (m2)»*, *«P :
   Perímetro mojado (m)»*, *«R : Radio hidráulico (m)»*—, escribe `R = A/P` como única relación
   entre ellos y **no escribe ninguna geometría de sección** (comprobado además sobre las cuatro
   páginas del numeral y sobre las 225 del PDF: los aciertos de `θ` están todos en la prueba de
   bondad de ajuste del Cap. III y en el capítulo de socavación). Hasta ahí la frase es exacta.
   **Lo que no lo es es el sujeto:** el Manual **sí** enumera formas y **sí** impone una, en el
   num. **4.1.1.3.4 a)**, pág. impresa 72 — *«Las secciones mas usuales son circulares,
   rectangulares y cuadradas…»* y la sección mínima de 0.90 m —, que este mismo repositorio cita
   en otro sitio. El que no fija ninguna es **este numeral**, y así queda escrito en
   `normativa/fundamentos.py` y en el docstring de **`Seccion.formula_geometria`** — el del
   **protocolo**, que es donde vive el texto; `SeccionRectangular.formula_geometria` solo
   lleva una línea, y la primera redacción de este punto la anclaba ahí (regla 4 de
   `CLAUDE.md`: se ancla por nombre de símbolo, y el símbolo tiene que llevar lo que se dice
   que lleva). Es una palabra, y es la diferencia entre una afirmación verificada y una
   sobreafirmación impresa bajo el rótulo «por qué se hace».

7. **§15.7, `F4.SECCION` otra vez — las comillas (C4, tras la auditoría).** La misma
   redacción entrecomillaba las tres variables: *«A 'area de la seccion hidraulica', P
   'perimetro mojado'»*. Eso es **transcribir texto de la fuente a mano y fuera del
   registro**, en el sitio peor: un `por_qué` **se imprime**. Ninguna de las dos frases está
   en `Registro.textos_literales()`, y la copia **ya divergía** de la página —la fuente
   imprime *«A : Área de la sección hidráulica (m2)»*, con tilde, con dos puntos y con la
   unidad—. Reescrito sin comillas, diciendo lo mismo. Traer las frases de verdad exige un
   `Verbatim` nuevo en la cita, verificado contra su página: anotado como **C4-6**.

8. **§15.2, fila V9 — «NO APLICA a marco vaciado in situ» es media verdad, y la media que
   falta cambia el código (C5).** Lo que no aplica a un marco es la **disponibilidad de
   mercado**: una alcantarilla que se encofra en obra no tiene catálogo de proveedor. Pero
   V9 **sí corre** sobre un marco, y tiene que correr, porque el bucle de MD recorre la serie
   que `secciones_cajon_normalizadas` declara y hace falta decir en la memoria **contra qué
   tope se aceptó la sección**. Lo que cambia no es si la verificación aplica: es **qué
   significa superar el tope**. En el tubo significa *«fuera del catálogo adoptado»*; en el
   marco, *«fuera de la serie que el expediente declaró»*, y se levanta declarando más serie,
   no buscando otro proveedor. Está escrito así en `M2.catalogo` (el rótulo de
   `D_max_de_catalogo` del marco) y en el docstring de `M5.v9_disponibilidad_diametro`.
   **El nombre del símbolo no cambió**, y es deliberado: `v9_disponibilidad_diametro` lo
   nombran la §4.4 del plan de correcciones, la fila V9 de la Fase 5 y los marcadores de las
   plantillas de M11; renombrarlo por precisión semántica costaba arrastrar cuatro sitios sin
   ganar un número.

9. **§15.9 punto 4, el borrador de la regla #11 — «va de 0.4 a 0.7» es falso; va de 0.2 a
   0.7 (C5).** El texto que este mismo apartado propuso para la #11 decía *«el bloque «Box,
   Reinforced Concrete» tiene once filas y **va de 0.4 a 0.7** según las aletas»*. Medido
   sobre la transcripción de `T_HDS5_C2`, los siete coeficientes del bloque son **0.5, 0.2,
   0.4, 0.2, 0.5, 0.7 y 0.2**: el mínimo es **0.2**, no 0.4. La regla #11 tal como quedó
   redactada en §6 **no repite el rango** y por eso no arrastra el error; se corrige aquí
   porque el borrador sigue impreso en este documento y porque el 0.2 es justamente el
   extremo que más pesa —es el de los bordes redondeados o biselados, el que **hay que
   dibujar** para poder cobrarlo—. La `sensibilidad` de `ke_entrada_cajon` lo declara así.
   *(El conteo «once filas» sí es correcto: son **once líneas impresas** — cuatro rótulos de
   agrupación más siete filas con coeficiente —, y así lo dice la #11 final.)*

10. **§15.6.3, la tabla de vehículos — la advertencia va en V1 y en **V4**, no en V1 y V4b
    (C5).** El apartado asigna la `nota_del_proyecto` a *«el desarrollo de V1 y de V4b del
    punto»*, y **V4b no puede llevarla**: no emite `PasoDeMemoria`. Su fundamento está
    censado en `normativa.fundamentos.SIN_FUNDAMENTO` con la razón exacta —el rango HW/D
    1.0–1.5 lo **describe** el HDS-5 y no lo prescribe, de modo que darle una cita para poder
    colgarle la nota **convertiría en exigencia una adopción del proyectista**—, y ésa es una
    decisión que no se revierte para hacerle sitio a un aviso. La segunda nota va en **V4**,
    que además sirve mejor al argumento de §15.6.2: V4 es **la** verificación que mide contra
    la subrasante de la **vía**, que es exactamente la cota que aquel párrafo contrapone a la
    del canal. `tests/test_M5_verificaciones.py::test_v4b_no_puede_llevar_la_advertencia_y_su_razon_esta_censada`
    fija el hueco como decisión comprobada: el día que V4b tenga fundamento, ese test cae y
    hay que ponerle la nota.

11. **§15.6.3, «Cómo se le da forma al mensaje» — se tomó la primera de las dos salidas
    (C5).** El apartado daba dos y prohibía una tercera: o prosa corrida sin marcas, o una
    rama nueva en `bloque_alcance`, pero *«que no se deje el texto entrando por `_esc` con
    las negritas puestas»*. `cli.DECLARACION_ALCANCE_FAMILIA_C` está redactado **en prosa
    corrida**, sin un solo asterisco, conservando entero el argumento y usando mayúsculas
    donde el original llevaba negrita. La jerarquía visual se pierde y M11 no se toca, que es
    lo que el punto 11 del brief de C5 exige. La rama de `bloque_alcance` sigue disponible
    para **C8**, que es quien abre el reporte.

### 15.10 Lo que la auditoría adversarial encontró

`auditor-adversarial` corrió sobre esta misma sección con el encargo de refutarla en ocho
frentes. **Encontró una refutación y cuatro ajustes**, y los cinco están ya incorporados
arriba. Se deja el registro entero —incluido lo que confirmó y lo que le refuté a él— porque
un informe de auditoría del que sólo se conserva lo cómodo no es una auditoría.

| # | Frente | Veredicto |
|---|---|---|
| 1 | La regla de lectura de §15.1 | **REFUTADO** |
| 2 | Las cuatro afirmaciones sobre la Tabla Nº 09 | CONFIRMADO, con una salvedad de transcripción |
| 3 | La prohibición de tomar el n del grupo B | CONFIRMADO |
| 4 | Las tres mediciones que deciden el vehículo | CONFIRMADO en las tres; **AJUSTADO** en tres detalles |
| 5 | Los ocho `Fundamento` | verbos e ids correctos; **AJUSTADO** en tres |
| 6 | «La Fase 6 no se toca» | CONFIRMADO |
| 7 | Los defectos D-1…D-8 | seis confirmados; **una mitad REFUTADA** |
| 8 | La dirección del conservadurismo de `afinado` | conclusión confirmada; **mecanismo AJUSTADO** |

#### 1 · La refutación, y es la que valía la sesión entera

**CN escribió que el vacío se abre en «tres, y sólo tres» tablas. Son cuatro.** La que faltaba
es la **Tabla C.2 del HDS-5**, de donde sale `k_e`, y el caso es idéntico al de la Tabla A.1
que CN sí resolvió: la tabla tiene una familia **«Box, Reinforced Concrete»** aparte de la
**«Pipe, Concrete»** de la que el proyecto toma su 0.5.

Lo que hace grave el descuido no es la omisión, es la **asimetría**: CN razonó correctamente
sobre la Tabla A.1 —«hay cartas de cajón, no es un vacío, es otra fila de la misma tabla»— y
**no aplicó el mismo razonamiento a la Tabla C.2**, que tiene `alcance=Acotada` por exactamente
la misma razón y la consume la misma función, `M4.control_salida`.

Comprobado sobre el registro construido, no sobre el PDF:

- `criterios_adoptados['ke_entrada']` → `valor=0.5`, **`sensibilidad=None`**, `etiqueta="C"`,
  `resolucion=DeTabla(tablas=('HDS5_3ED.TC2',), fila_id='concreto_headwall_square_edge')`.
- `registro.tabla("HDS5_3ED.TC2").filas` → **quince filas, todas de `Pipe, Concrete` o de
  `Pipe. or Pipe-Arch. Corrugated Metal`**. Ninguna de cajón.
- `…TC2.alcance.que_queda_fuera` → *«"Box, Reinforced Concrete": Headwall parallel to
  embankment (no wingwalls), Wingwalls at 30° to 75° to barrel, Wingwall at 10° to 25° to
  barrel y Wingwalls parallel (extension of sides), con sus sub-bordes»*.

**Por qué importa el número.** `H = (1 + k_e + 19.63·n²L/R^(4/3))·V²/2g`. Pasar de 0.5 a 0.7
—la fila de aletas paralelas— sube `H` en `0.2·V²/2g`: con V = 3 m/s son **0.092 m** de HW que
el cálculo no vería, contra V4 y contra el tamizado de 7.A. Es el mismo género y el mismo orden
de magnitud que el 0.18 m que `F4.FORMA_HDS5` invoca como *«exactamente la forma de MAT-D10»*.
Y con `sensibilidad=None` y etiqueta `[C]`, **nada se detiene**: un punto de Familia C tomaría
el `k_e` de un tubo en silencio, que es la regla nuclear del proyecto.

**Qué cambió arriba:** §15.1 punto 3 pasa a enumerar cuatro tablas; §15.2.3 gana la fila
corregida del control de salida y la nota de `T_HDS5_C2`; el recuento de §15.2 dice «un paso
del Manual MTC cambia de etiqueta, **y un segundo cambia de fila sin cambiarla**»; §15.8 gana
**R-10**; y §15.9 propone la **regla vinculante #11** para §6.

#### 2, 3 y 6 · Lo que confirmó

- **Tabla Nº 09**: las cuatro afirmaciones, leídas por coordenadas de línea base. Siete filas
  hoja, `afinado` es una sola palabra en la columna de rótulos, el grupo A cubre al marco por su
  título, y la lectura corregida de `afinado` es 0.011 / 0.012 / 0.014. Corroboró además por una
  vía interna que CN no usó: `T09.alcance.que_queda_fuera` dice «las **seis** subfilas restantes
  de "a. Concreto"», y 6 + la transcrita = 7. **Salvedad aceptada:** el PDF imprime
  `A.CONDUCTO` **sin espacio** tras el punto; corregido en las tres ocurrencias.
- **Grupo B**: la prohibición no la inventa §15, ya está en `TABLA_09_GRUPO` y en
  `T09.alcance.razon`.
- **Fase 6**: leyó el módulo entero y confirmó que sus dos funciones toman sólo `V`. Añadió un
  matiz correcto —«es cierto del código, no del resultado»: `V` sale de la rama n_mín y cambia
  con la sección— y, de paso, encontró **R-9**.

#### 4 y 5 · Los ajustes, todos aceptados

| Ajuste | Qué se corrigió |
|---|---|
| `cli._fase8_diferida` **no existe**; es `cli._diferir_fase_8` | §15.6.3. Es la regla 4 de `CLAUDE.md`: anclar por nombre de símbolo |
| El `mensaje` del `Bloqueo` entra por `_esc()` **a una celda de tabla** | §15.6.3 gana el párrafo de cómo se le da forma, con las dos salidas posibles |
| La comprobación de aceptación **no ejercita el segundo vehículo**: C-01 se detiene antes de V1 y V4b | §15.6.3 pasa a tener **dos** comprobaciones |
| «Cinco citas no existen» y la tabla tenía seis | corregido — y con las de la Tabla C.2 y la partición de `#MARCO` son **ocho** |
| `MC_HHD.4.1.1.3.4a#MARCO` llevaba **dos caracteres en un `Cita.caracter` escalar** | partido en `#NIVELES` (`PERMISO`) y `#MARCO` (`RECOMENDACION`). Era el defecto que §15.3.1 denuncia, cometido dos páginas después |
| Tres `por_qué` **transcribían texto literal a mano**, y ninguno de los 17 vigentes lo hace | reescritos en paráfrasis. Es la regla de `CLAUDE.md` que §15 se autoimpone en su propio encabezado |

#### 7 · Lo que le refuté al auditor, y lo que él me refutó a mí

**Me refutó, y tiene razón: la segunda mitad de D-3 y el hallazgo R-5 eran falsos.** CN escribió
que la ficha de `F5.V6` remitía al numeral equivocado. No es así: el num. **4.1.1.3.7 a) se
titula «Material sólido de arrastre»** —el mismo nombre que la fila V6; título en la pág.
impresa 77 / PDF 80— y su pág. impresa **78 / PDF 81** dice *«…mediante la construcción de
alcantarillas de mayor sección hidráulica acorde al estudio puntualizado de la cuenca de
aporte»*. La ficha del
repositorio está bien y **R-5 queda retirado**; D-3 se reescribe para decir lo que sí es cierto:
que la v8 pone `[N]` **sin numeral ninguno**, y que el requisito lo sostienen **dos** párrafos de
dos numerales, de los cuales el único que habla de **subdivisiones** —el de la impresa 72— no
está transcrito.

**Y una corrección menor suya que también acepto:** `SIN_FUNDAMENTO` es una
`Tuple[Tuple[str, str, str], ...]`, no un dict; la notación `SIN_FUNDAMENTO["F5.V6"]` que CN usó
sería un `TypeError`.

**Lo que NO acepto, y queda dicho para que nadie lo reabra:** el auditor apunta que §15 escribe
«Cartas 8–12» y que serían 8–13. **CN no verificó ese dato y lo declara así en dos sitios**: su
fuente es `normas/hif12026.pdf`, no el Manual MTC, y §15 lo toma de la regla vinculante #2 de §6
marcándolo como no verificado por esta sesión. **La numeración de cartas la cierra C3**, contra
las ecs. (A.1) y (A.2), que es donde el plan la puso.

#### 8 · El conservadurismo: conclusión confirmada, mecanismo mal explicado

El auditor recomputó a mano y obtuvo los mismos números que CN. **La conclusión se sostiene**:
`afinado` es más exigente para el tirante y más laxo para la velocidad y el d₅₀.

Pero encontró dos defectos en cómo estaba explicado, y los dos son de los que llevan a un lector
de la memoria a la conclusión contraria:

1. CN escribió que la regla de doble n *«mueve las dos ramas en sentidos opuestos»*. **Falso:
   las dos ramas se mueven en el mismo sentido** —con n mayor los dos tirantes suben y las dos
   velocidades bajan—. Lo que cambia de signo es **el sentido de la exigencia de cada
   verificación**.
2. CN enumeró tres verificaciones afectadas y **son cuatro**: faltaba **V2**, que sale de la rama
   n_máx (`MANNING`: *«El piso de velocidad (V2) NO sale de n_min: sale de n_max»*) y con
   `afinado` también se aprieta.

El aviso de §15.3.2 está reescrito con la tabla de los cuatro números y las cuatro
verificaciones.

---

**Estado de §15 tras la auditoría:** una refutación cerrada con una regla vinculante nueva
propuesta y dos entradas de tracker (`R-10`, y la #11 de §6), cuatro ajustes aplicados, un
hallazgo propio retirado por falso, y ninguna afirmación pendiente de resolver. **El criterio
de salida de §10-CN —que ningún paso quede como «se aplica igual» sin numeral o sin analogía
declarada— se cumple sobre los 42 pasos**, y la lección que la auditoría añade es que ese
criterio, solo, no basta: hay que preguntar además de qué tabla sale cada valor.

---

## 16. Bitácora de sesiones

Una fila por sesión cerrada. El estado de detalle vive en §15 (normativa) y en
`docs/decisiones_diferidas.md` (lo conservado sin consumidor); esta tabla es solo el índice
de qué se corrió, con qué y con qué resultado medido.

| Sesión | SHA | Suite (config) | Qué dejó | Qué queda abierto |
|---|---|---|---|---|
| **CN** | `e2da067` · PR #2, fusionado en `d469409` | 1536 p / 2 s, «PyMuPDF sí / Tk no» | §15: tabla numeral-por-paso, ocho `Fundamento`, la declaración del hueco de aceptación, 8 defectos contra la v8 y 10 huecos del repo (`R-5` retirado por la auditoría: 9 vivos) | nada de CN: lo que dejó propuesto lo aplicó CP |
| **CP** | `53e431a` (consolidación) · `bb8cdfa` (docstrings) · `a6d6543` (prompts) · PR #3 y #4 | 1536 p / 2 s, «PyMuPDF sí / Tk no» | Consolidación en §4.5, §6, §8, §9, §10, §11 y §12; los cuatro puntos de prompt de §16.2; y las tres correcciones de código de `R-9` | los 8 defectos contra la v8 (`D-1`…`D-8`): son de una **v9** |
| **C0** | medida sobre `origin/main` **`4f6cf69`** | 1536 p / 2 s, «PyMuPDF sí / Tk no» | §2-bis (censo de 59 símbolos), §14 (las dos decisiones de alcance), la línea base de `tests/linea_base_familia_c/`, el punto 5 de C1 y §16.3 | el anclaje por línea del manifiesto: **se mide, no se arregla** (§16.3) |
| **C1** | `56677a4` · `b535176` · `a25ce7a` · `f99764a` · `d46256f` · `C1f` · `C1g` · PR #6 | **refactor: 1536 p / 2 s** (collected 1538, el par de C0). **Cierre: 1540 p / 2 s** (collected **1542**), «PyMuPDF sí / Tk no» | La abstracción `Seccion` y su única implementación `SeccionCircular`; `Geometria` lleva la sección y el `llenado` en vez de `D` y `theta`; M3 y M4 dejan de saber la forma del barril; manifiesto regenerado dos veces (11 + 1 ocurrencias); **regla vinculante #12**; punto 0 nuevo en el prompt de C4; **Parte V** de `decisiones_diferidas.md` | ensanchar `regenerar.sh` (tira el JSON, no corre expediente, dimensiona 1 punto de 4) → **C4**. `M8_estructural` fuera del censo de §2-bis → **F4**. `_validar_parametros` sin la forma `not A > 0` de MAT-D13 |
| **C2** | `c8404ad` · `f7526be` · `1874d80` · `ebc114d` · `2018403` · `C2f` · `C2g` · PR #7 | **1540 p / 2 s** (collected 1542), «PyMuPDF sí / Tk no» — **y `test_normativa_pdf.py` corrió COMPLETO, 32 passed, ninguno saltado** | Tabla A.1: las 15 filas del cajón (Cartas 8–12) con su columna de **forma de ecuación**. Tabla C.2: el bloque Box, **7 filas con valor bajo 4 rótulos**. Las **7 citas** de §15.7, la fila `afinado` de la Tabla Nº 09, **4 `Fundamento`** (F3.TIPO_MARCO, F3.MANTENIMIENTO, F3.CELDAS, F4.FORMA_HDS5), `ConstantesHDS5.forma`, `HDS5_INLET` **derivado** de la transcripción, `DIS-MCHHD-LAMINA-03-TMC` y `SIN_COTAS_LAMINA_03`. Cierra R-1, R-2, R-3, R-4, R-7 y la mitad de R-10 | **D-9** nuevo contra la v8 (las dos formas de ecuación de HDS-5). `ke_entrada` sigue en 0.5 de tubo → **C5** (regla #11). La «pág. impresa A.8» de la Tabla A.1 es **inferida, no leída** — esa página no lleva folio |


> **Los dos pares de C1, y por qué son dos.** El refactor cierra con **el par de C0 sin mover**: `1536 passed / 2 skipped`, `collected 1538`, medido sobre los cuatro commits del refactor. Las correcciones de la auditoría añaden **cuatro tests y ni uno más**: las cuatro fichas nuevas de `docs/decisiones_diferidas.md` (`C1-01`…`C1-04`), de las que `tests/test_decisiones_diferidas.py` deriva una comprobación de existencia de símbolo por ficha — 34 fichas antes, 38 ahora. De ahí `collected 1542`. **Ningún test nuevo pinea comportamiento de cálculo**, que es lo que el criterio de salida protegía; los dos asserts de `motivo` que se añadieron caen dentro de casos parametrizados que ya existían y no cambian el conteo.

**No hay archivo de parche.** El parche v2 se aplicó y se retiró del repositorio, con el
precedente que `docs/hoja_de_ruta_correcciones_v12.md` fija en su primera línea para los
borradores v10 y v11 — *«no deben subirse: todo su contenido vivo está aquí»*. Un parche ya
aplicado es una **segunda copia** de lo que vive en §6 y §10, y puede divergir sin que nada
avise. Lo consolidado está en el commit **`53e431a`**; ahí se lee qué se cambió y contra qué.

### 16.1 Qué se cerró y qué sigue abierto

**Cerrado por CP en este documento.** Las diez ediciones del parche v2 —regla #6 reescrita,
regla #11 nueva, séptimo vehículo de memoria en §4.5, C5 punto 6, C2 punto 2 ampliado, §8,
§9, §11 y §12— más **cuatro puntos de prompt** decididos sobre los defectos y huecos de
§15.8, que §16.2 enumera. Y dos cifras del parche corregidas contra la fuente dentro de la
propia regla #11.

**Cerrado por CP en el código**, en su propio commit (`bb8cdfa`): las **tres** frases
«hoy sin valor» que describían un bloqueo inexistente. `R-9` de §15.8 nombraba una
—`M6_proteccion.proteccion_salida`—; el barrido encontró dos más, en el docstring de módulo
de `M1_clasificacion` (`umbral_area_quebrada_importante_ha`, que vale 100.0 con ventana
50–200) y en el epígrafe de V7 de `M8_estructural` (`espesor_pared_conducto`, que trae la
serie de concreto reforzado y se contradecía con el «ya está declarado» de su misma línea).
Las tres se cierran juntas porque son **un solo defecto de diseño**, no tres hallazgos.

**Abierto, y no se cierra desde aquí: los ocho defectos contra la v8** (`D-1`…`D-8`). La v8
es la fuente normativa única y `M11.ruta_hoja_de_ruta()` la localiza por patrón de nombre;
su corrección es una **v9**. Hasta que exista, cada defecto vive en §15.8 con el símbolo del
código donde se ve, y las reglas de §6 son lo que impide que una sesión los herede: **#1**
cubre `D-1`, **#6** cubre `D-4` y `D-5`, **#8** cubre `D-8`, y `D-3` y `D-7` viajan dentro
de los prompts de C5.

### 16.1-bis La línea base de la Familia C, y por qué está normalizada

Vive en **`tests/linea_base_familia_c/`**, medida sobre `origin/main` **`4f6cf69`** con la
configuración de referencia («PyMuPDF sí / ventana Tk no», `1536 passed / 2 skipped`,
collected 1538). Tres archivos:

| Archivo | Qué es |
|---|---|
| `cli_perfil.txt` | salida completa de `cli.py tests/ejemplo_puntos.csv --luz 2.75 --alcance perfil` |
| `memoria_perfil.html` | la memoria HTML de **esa misma** corrida |
| `regenerar.sh` | el comando exacto **y la normalización**. Se corre desde la raíz |

**Está normalizada, y no es cosmética.** Corrida cruda, la salida **no es reproducible**:
C0 la generó dos veces seguidas y difería. Tres campos, medidos:

1. `generado (UTC): <iso>` en la salida de la CLI.
2. `corrida UTC: <iso>` y la misma fecha en formato local, en el HTML.
3. **`Fecha de criterios_adoptados.py`** en el HTML, que `M11_reporte` saca de
   `ruta.stat().st_mtime`. **Éste es el que importa:** no cambia por corrida sino por
   **CLON** — en un checkout nuevo es la hora del clon —, de modo que el diff de C1 daría
   rojo en otra máquina con el código idéntico. Sin retirarlo, la línea base no sirve para
   lo único para lo que existe.

Los patrones de la normalización son específicos a propósito: un barrido de fechas genérico
pisaría texto normativo. Medido: en el HTML hay **tres** fechas y las tres son volátiles.

Con eso, el criterio de salida de C1 deja de ser «diff vacío salvo marcas de tiempo» y pasa
a ser **diff vacío**, que es comprobable.

### 16.2 Los cuatro puntos de prompt que CP añadió

| Punto | Sesión | Qué cubre de §15.8 | Por qué hacía falta |
|---|---|---|---|
| **P-1** | **C2**, puntos 3 y 4 nuevos | `D-6`, `R-1`, `R-2`, `R-3`, `R-4`, `R-7` | **Era bloqueante y está medido.** El prompt de C2 nombraba solo las Tablas A.1 y C.2, y **ninguna** de las seis citas que §15.7 exige. Sin ellas, `F3.TIPO_MARCO`, `F3.MANTENIMIENTO` y `F3.CELDAS` no se construyen y **C5 se detiene** |
| **P-2** | **C6**, punto 5 nuevo | `D-2`, `R-6` | El riesgo es el **inverso** del habitual: un C6 diligente ve una columna obligatoria sin lector y la conecta, **inventando** el mapeo SUCS → «mala calidad» que la norma no da. El punto existe para decir que NO se cablea, y por qué |
| **P-3** | **C5**, punto 2 | `R-8` | C7 ya resuelve *qué fila* de γ_EV toca al cajón (regla #8); nadie resolvía el **comentario rancio** de `factores_carga_aashto` ni la clave que falta |
| **D-3** | **C5**, punto 4 | `D-3` | La fila V6 de la v8 lleva «[N]» **sin numeral**, sobre una frase que recomienda. Sin el aviso, un `Fundamento` con `verbo=OBLIGA` sobre ella es el error natural |

### 16.3 El manifiesto ancla por línea, y C1 va a mover cientos

`docs/manifiesto_citas.md` referencia el código por **`archivo:línea`**. Es lo contrario de
la regla 4 de `CLAUDE.md` —*anclar por NOMBRE DE SÍMBOLO, nunca por número de línea*— y es
un defecto conocido del propio manifiesto, que **C0 mide y no arregla**: corregir el
esquema de anclaje no es de esta sesión ni de C1.

**Medido sobre `origin/main` `4f6cf69`:**

| | Localizadores |
|---|---|
| **Total en `docs/manifiesto_citas.md`** | **326**, en 19 archivos, que caen dentro de **38 símbolos** |
| En los **tres archivos que C1 reescribe** | **12** — `M4_control` 9, `M3_hidraulica` 2, `modelos` 1 |
| En los **consumidores que C1 arrastra** | **23** — `M5_verificaciones` 13, `M2_material` 4, `M7_geometria` 4, `MD` 1, `M11_reporte` 1 |
| Símbolos **del censo de §2-bis** que llevan uno | **6** — marcados «SÍ» en su columna (d) |

**Regeneración:** `python3 -m src.normativa.manifiesto --escribir`. Vuelve a calcular los
326 localizadores desde el árbol; el contenido del manifiesto no cambia, solo los números.

**Y va en COMMIT APARTE del refactor** (punto 5 de C1). No es orden por gusto: juntos, un
rojo de `test_manifiesto_citas.py` no se puede atribuir — puede ser el anclaje corrido o
puede ser un número que se movió, y el criterio de salida de C1 depende entero de poder
separar esas dos cosas. **CP lo topó con tres ediciones de docstring**: rompió cuatro tests
y hubo que regenerar 12 localizadores.
### 16.4 C1 — lo que se midió, lo que se decidió y lo que quedó anotado

**El criterio de salida se cumplió, y no de vista.** Diff contra la línea base normalizada
de C0, por su propio `regenerar.sh`: **vacío**, en la salida de la CLI y en el HTML de la
memoria. `tests/fixtures/casos_patron.py` verde **sin tocar un solo valor esperado**. Par
de la suite `1536 passed / 2 skipped`, `collected 1538`, configuración «PyMuPDF sí /
ventana Tk no» — el par de C0, sin mover.

**La traza de memoria se comparó campo por campo, no de vista** (punto 6 del prompt).
Sonda propia: los cinco `PasoDeMemoria` que emite `M4_control._pasos_hidraulicos` sobre
una malla de 5 diámetros × 4 caudales × 3 pendientes × 3 TW = **180 combinaciones**,
volcando de cada paso `codigo`, `fase`, `que`, `por_que`, `formula`, `formula_cita_id`,
`fundamento_id`, `nota_del_proyecto`, el `Umbral` entero con su `cita_id` y su `caracter`,
y **cada `Magnitud` con su valor en hexadecimal exacto** (`float.hex`), contra un
*worktree* de `8d5e54b`. Resultado: **12 564 líneas idénticas, `cmp` limpio**.

De las 180, **144 producen los cinco pasos (720 en total) y 36 no llegan a producirlos**:
son las ramas `None` de `resolver_manning` y las excepciones de diseño. El volcado las
registra con su causa y **también entraron en la comparación**, así que la cobertura no
las pierde — pero la primera redacción de esta sección escribió «144 combinaciones» donde
la malla tiene 180, sin decir que 36 caían ni por qué. Corregido. De los 720 pasos, 144
llevan `Umbral` real —el de `h_o`, `HDS5_3ED.3.3.3#HO_1_2D`— y también coincide. El
hexadecimal importa: `pytest.approx` habría aprobado una deriva de 1e-12, que es
exactamente la que este refactor podía introducir.

**Por qué no se movió nada — con la salvedad que la auditoría encontró.** La regla general
es que cada sustitución es un renombre con el mismo árbol de expresión:
`SeccionCircular.altura` es `return self.D`, y `_area_en_theta`, `_perimetro_en_theta`,
`_tirante_en_theta`, `area_llena`, `radio_hidraulico_lleno`, `ancho_superficial_en_llenado`
y `bracket_llenado` conservan operandos, paréntesis y orden. Brent recibe la misma `f` y el
mismo bracket, luego la misma sucesión de iterados y la misma raíz.

**Pero «renombre con el mismo árbol» es falso para tres funciones, y conviene decirlo
porque se escribió aquí como si fuera universal.** `M3.area`, `M3.perimetro` y `M3.tirante`
ya no evalúan su fórmula: devuelven un campo de `seccion.geometria_en(llenado)`, que
construye la `Geometria` entera y con ella el `R = A/P`. Donde antes había una
multiplicación ahora hay una **división**, y en `llenado = 0` eso es `ZeroDivisionError`
donde antes salía `0.0`. **No es alcanzable desde producción** —el bracket arranca en
`TOL_THETA_BORDE` y `M3.geometria` ya dividía igual antes de C1—, y ningún número se
movió; pero `ZeroDivisionError` no desciende de `ErrorProyecto`, de modo que es un modo de
fallo nuevo de esas tres funciones. **Queda anotado y no corregido**: evitarlo pide tres
miembros nuevos en el protocolo `Seccion`, y reestructurar el protocolo al cierre de la
sesión de mayor riesgo del plan arriesga más de lo que arregla. La nota completa está en
el comentario de las tres funciones en `M3_hidraulica`.

#### Las cuatro anotaciones (punto 9: se anota y se sigue)

| # | Qué | Dónde se ve | Por qué no se corrige aquí |
|---|---|---|---|
| **A-1** | `M4_control.perdida_carga` está en la lista de migración del punto 3 del prompt y **no recibe ningún diámetro**: le llega la `R` ya calculada. No se migró | `M4_control.perdida_carga(V, R, n, L, ke)` | No hay nada que migrar. La lista del prompt quedó **desactualizada respecto del propio §2-bis de C0**, que ya lo había medido |
| **A-2** | §4.1 y el punto 2 del prompt dicen que `y_sobre_D` «lo consumen `M5.v1_borde_libre`, `M11._tabla_diseno` y **las dos plantillas de `src/plantillas/`**». Medido: **0 apariciones** en las dos plantillas, y `M5.v1_borde_libre` **no consume la propiedad** — recalcula `resultado.y_normal / D` por su cuenta | `src/plantillas/memoria_perfil.html`, `src/plantillas/memoria_alcantarillas.html`, `M5_verificaciones.v1_borde_libre:447` | El nombre **se conservó igual**, que era la instrucción; lo inexacto es la razón, no la orden. Los consumidores reales de `Geometria.y_sobre_D` son **los tests del motor**; al reporte el número viaja por `ResultadoPunto.y_sobre_D`, que es otra expresión |
| **A-3** | El mismo `h_o` geométrico está escrito **dos veces**: `control_salida` lo calcula en `h_o_geometrico` y `_pasos_hidraulicos` lo vuelve a calcular para su `Magnitud("(y_c + D)/2", ...)`. `ControlSalida` no lo expone, y por eso el emisor lo repite | `M4_control.control_salida` (`h_o_geometrico`) y `M4_control._pasos_hidraulicos` (`Magnitud("(y_c + D)/2", ...)`) | **Es anterior a C1** —ya estaba escrito dos veces con `D` suelto— y arreglarlo movería la traza. Es la regla «M11 no hace aritmética sobre magnitudes» incumplida **del lado del emisor**: dos expresiones que hay que editar juntas para siempre, y solo una bajo los tests numéricos |
| **A-4** | `DatoInvalidoError.campo` **se imprime** —M11 lo pinta en la memoria y la CLI lo publica en el JSON—, de modo que renombrarlo a `"altura"` habría sido mover salida. C1b lo había renombrado en M3; **C1c lo devolvió a `"D"`** | Los dos sitios que lo levantan: `M3_hidraulica._validar_parametros` y `M4_control._validar_Q_D` (que llama a `_validar_positivo`). Los dos tests que lo pinean: `test_M3_hidraulica.test_parametros_invalidos_lanzan_dato_invalido` y `test_M4_control.test_tirante_critico_valida_sus_parametros`. Los dos impresores: `M11_reporte` (memoria) y `cli.py` (JSON) | Renombrarlo es una **corrección de vocabulario**, y C1 no corrige. **Queda para C4**, que es la primera sesión en que `"D"` es falso —una `SeccionRectangular` no tiene diámetro— y la única que puede elegir el nombre viendo las dos formas a la vez. Si C4 lo renombra, mueve salida: tiene que decirlo y no puede escudarse en el diff vacío de la línea base, que **no cubre las ramas de error** |

#### El arma cargada que C1 deja: **regla vinculante #12** de §6

`Seccion` expone **dos parametrizaciones** y no son intercambiables. Está desarrollado en
la **regla #12**, que es donde lo va a leer C4; aquí queda solo lo que C1 midió y la
corrección de una cifra propia.

**Primero la corrección, porque la cifra que esta sección publicó era falsa.** El primer
cierre de C1 escribió «divergencia relativa máxima A 5.4e-12, P 4.7e-12, T 9.3e-11 sobre
15 992 puntos» y **eso no es una cota**: es un artefacto de la grilla. Al afinarla, el
máximo **crece** —2.0e-8 en A y 5.3e-8 en P sobre 800 016 puntos—, porque no se trata de
una deriva de últimos bits sino de un **problema de condicionamiento** que se concentra en
los dos extremos del llenado. La pista estaba a la vista y no se leyó: un mapa previo del
refactor había medido A 2.1e-11 sobre otra grilla, y **dos grillas que dan máximos
distintos son la definición de que no hay cota**. Publicar un número suelto como si la
hubiera es exactamente el defecto que la regla #11 denuncia — una cifra sin su condición.

**Lo que sí se sostiene, por tramos** (8 diámetros de 0.30 a 3.00 m; las filas de rango
sobre 20 000 ángulos repartidos en `bracket_llenado()`):

| Dónde | Divergencia relativa máxima |
|---|---|
| `y/D` ∈ [0.10, 0.75] — la ventana que V1 admite | A 9.7e-16 · P 3.9e-16 · T 4.0e-16 |
| `y/D` ∈ [0.01, 0.99] | A 5.2e-15 · P 1.5e-15 · T 8.8e-15 |
| θ = 1e-6 rad | P y T: 4.4e-5 |
| **Extremo INFERIOR de `bracket_llenado()`** | **100 %: la vía por tirante devuelve `0.0` exacto para P y T** |
| **Extremo SUPERIOR** *(medido por C4)* | T ~100 % relativo y **no** cero exacto; **P: 1.6e-10** — no se anula. Ver la corrección en §6 #12 |

**Y la consecuencia es peor que una deriva.** `T` es el denominador de `A^3/T` en
`M4_control._residuo_critico`. Quien reescriba el residuo sobre
`seccion.ancho_superficial(y)` no mete un 1e-12: **divide por cero en el extremo inferior
del bracket**, que es de los primeros puntos donde Brent evalúa, reintroduciendo la clase
de fallo que `SIS-G-02` cerró.

En el centro del rango las dos vías **coinciden bit a bit** (θ = π: divergencia 0.0 exacta
en las tres magnitudes). Por eso es regla vinculante y no comentario: **no se detecta
mirando, y una comprobación puntual la aprueba**. El aviso, con la medición, está también
en el docstring de `modelos.Seccion`, que es donde lo lee quien esté a punto de hacerlo.

#### La auditoría adversarial del cierre, y lo que le encontró a C1

Se invocó `auditor-adversarial` sobre los cinco commits, con el encargo de refutar ocho
afirmaciones concretas de esta misma sección. **De las ocho, una salió limpia (el censo de
literales), dos quedaron refutadas y cinco ajustadas.** Todo lo de arriba ya está
corregido con lo que encontró. Lo que importa registrar:

**La refutación que valía la sesión entera: C1 movió salida impresa y no se dio cuenta.**
El revert de A-4 devolvió a `"D"` el **campo** de `DatoInvalidoError` y **dejó renombrado
el motivo** —de «el diametro debe ser positivo» a «la altura interior de la seccion debe
ser positiva»—. Los dos viajan juntos dentro de `str(exc)`, que `cli._bloqueo` guarda como
`mensaje`, `cli._bloqueo_json` publica y `M11._tabla_bloqueos` pinta: exactamente los tres
sitios que el propio argumento de A-4 invocaba para el campo. Es alcanzable con **un solo
argumento de CLI** —`--declarar 'diametros_normalizados={"inicio": -0.90, "paso": 0.15}'`—
y da **12 apariciones en el JSON y una en el HTML**. Y el resultado era peor que cualquiera
de las dos opciones puras: `campo: D` pegado a una frase que habla de «la altura interior
de la sección», dos vocabularios para el mismo dato en la misma línea. **Corregido**: la
rama de error ahora es idéntica a `8d5e54b`, verificada con `diff` de las dos corridas.

**Por qué la suite no lo vio, que es la lección reutilizable.** El test que cubre esa rama
comprobaba `exc.value.campo` **y no `exc.value.motivo`**. Un test que pinea la mitad de una
cadena impresa no defiende la cadena. Los dos tests
(`test_M3_hidraulica.test_parametros_invalidos_lanzan_dato_invalido` y
`test_M4_control.test_tirante_critico_valida_sus_parametros`) ahora comprueban las dos
mitades, con la razón escrita encima.

**Y por qué la línea base tampoco lo vio.** `regenerar.sh` genera el `--json` en un
temporal y **lo tira**; no genera el `--csv-resumen`; no corre `--alcance expediente`; y de
los 4 puntos de `tests/ejemplo_puntos.csv` **solo 1 llega a dimensionarse**. El diff vacío
es real, pero la ventana por la que mira es más estrecha de lo que esta sección daba a
entender, y **la rama de error no entra en ella en absoluto**: hace falta un `--declarar`
para llegar. La auditoría cerró esos huecos por su cuenta —los 3 CSV de `tests/`, × los dos
alcances, × `cli.txt` + `informe.json` + `memoria.html` + `resumen.csv`, contra un worktree
de la base— y **no encontró más movimiento**; y barrió además el régimen de transición
(`3.5 < q* < 4.0`), el sumergido, `h_o_fuera_de_rango`, `DisenoNoFactibleError` y
`LimiteNumericoError`, todos idénticos. **Ensanchar la línea base es trabajo de C4**, que
la va a usar con el mismo criterio de salida y con una forma más que verificar.

**Las demás, corregidas en el sitio que les toca:**

| Qué | Dónde quedó |
|---|---|
| Tres símbolos nuevos sin consumidor y sin ficha —la mitad por tirante de `Seccion`, `SeccionCircular.etiqueta` y `Geometria.y_sobre_D`—, más `M3.tirante`, que se quedó huérfana | **Parte V nueva de `docs/decisiones_diferidas.md`** (`C1-01` a `C1-04`). Lo exige `CLAUDE.md` para todo objeto conservado sin consumidor, y `tests/test_decisiones_diferidas.py` ya las vigila |
| El comentario de `M3.area/perimetro/tirante` decía que las tres son «la API pública que la suite contrasta contra `geometria()`». La suite contrasta **dos**; `tirante` no la llama nadie | Corregido y medido en el propio comentario. Es el antipatrón de «predecir un consumidor que no existe», que el repositorio ya tiene fichado |
| Dos referencias cruzadas que C1 dejó rancias: `M7_geometria` y `M2_material` mandaban a `modelos.Geometria` por cosas que se mudaron a `SeccionCircular` | Reapuntadas. Es el patrón `FACTOR_MURO_TABLA`: prosa que ningún barrido vigila |
| `SeccionCircular.etiqueta()` devolvía `"D 0.90 m"`; la §4.1 especifica `"Ø 0.90 m"` | Corregido. Era código nuevo que no cumplía la especificación desde la que se escribió |
| El mensaje del commit `f99764a` dice «10 localizadores en 3 archivos». El recuento real —conjunto de localizadores antes y después, no líneas del diff— es **11 ocurrencias en 4 archivos**: `M4_control` 7, `M3_hidraulica` 2, `MD` 1 y **`modelos.py` 1, que el mensaje omitía** | Corregido aquí. El commit está empujado y no se reescribe: el número bueno es éste |
| `M8_estructural` codifica geometría circular en producción (`(math.pi/4)·D_ext²` de la flotación, y el prisma de relleno de ancho `D_ext`) y **no figura en el censo de 59 símbolos de §2-bis**, que se presenta como el barrido completo de `src/`, `cli.py` y `gui/` | **Anotado, no corregido.** Es defecto del censo de C0, y §5 ya asigna esos símbolos al frente **F4**. Quien ejecute F4 no puede fiarse de que §2-bis sea exhaustivo |
| `_validar_parametros` conserva `if seccion.altura <= 0` en vez de la forma `not A > 0` que `CLAUDE.md` fija desde MAT-D13 (un `nan` la atraviesa) | **Anotado, no corregido**: es anterior a C1 y cambiarlo mueve el comportamiento de una rama de error |

#### Sobre la cláusula normativa de §9-bis

C1 **no tocó ni creó ningún valor `[N]` ni `[N→]`**, no aplicó ningún procedimiento al
marco, no añadió ninguna función de cálculo y no declaró ningún criterio nuevo: es un
refactor de tipos cuyo criterio de éxito es que la salida no se mueva, y no se movió. Por
eso no hubo cita que pasar por `verificador-normativo`, y por eso **no hay defecto nuevo
contra la v8 que sumar a §15.8**: los ocho (`D-1`…`D-8`) siguen siendo los de CN, sin
alta ni baja.
| **C3** | `df2edac` · `396a9b7` · `17d36ba` · `a9e9028` · `C3d` · `C3e` · PR #8 | **1554 p / 2 s**, «PyMuPDF sí / Tk no» | La **Forma 2** de HDS-5 implementada: `M4._hw_sobre_D_no_sumergido` bifurca por `hds5.forma`; el paso de memoria que dice **qué forma se usó y por qué**, con `F4.FORMA_HDS5`; casos patrón `CP5D_*` calculados a mano; y la **línea base ensanchada a 12 archivos** (JSON, CSV, expediente, rama de error, 3 de 4 puntos dimensionados) | La transición bajo Forma 2 **decrece con el caudal** para S > 0.2365 — declarada, no corregida: corregirla es sustituir el criterio `metodo_transicion_hds5`. **D-10** nuevo y **D-9** corregido contra la v8. `R-11` (pág. A.8 inferida) y `R-12` (elisión sin marcar) anotados |


| **C3.5** | `3050af8` · `e6e408c` · merge `7507991` | **1558 p / 2 s** (collected 1560), «PyMuPDF sí / Tk no» — **leído de `origin/main` en checkout limpio**, no del clon local | Dos correcciones de raíz pedidas al cerrar C3: la **regla vinculante #5** reenunciada con la medición de la Tabla A.1, y su origen corregido en `citas.py`; y **`tests/test_linea_base.py`**, que hace que la ventana deje de depender de que alguien corra el script | El límite de la ventana, **declarado y medido**: no ve cablear `forma = 1` porque ningún punto del fixture usa Forma 2 todavía. Lo cazan los tests unitarios; se vuelve visible aquí cuando C4 meta un cajón |
| **C4** | `07a9c7a` · `3fcff37` · `b5f4fbb` · `e567038` · `9eb65da` · `0065363` · merge `b8f94bf` · `386cd49` · `2cbaa47` · PR #9 | **1600 p / 2 s** (collected **1602**), «PyMuPDF sí / Tk no» — **leído de `origin/main` en checkout limpio** (`b8f94bf`), y los dos `skipped` son los dos documentados: el permanente de `test_MD.py:362` y el de ventana real de `test_gui_contrato.py:1027` | `SeccionRectangular(B, H)` con las dos parametrizaciones y el **tirante crítico cerrado**; cuatro miembros nuevos en `Seccion`; el **punto de cajón** en la línea base, que cierra la ceguera de C3.5; el **techo del crítico** que la forma cerrada había retirado; el **censo de la vía por tirante**, que pasa la regla #12 de comentario a test; la anotación **A-4** cerrada y la de `not A > 0` con ella; **D-11** y **D-12** contra la v8; **R-13**; y §15.9 puntos **6 y 7**. **`2cbaa47`, ya cerrada la sesión:** la enunciación de la #12 corregida en las **tres** copias —a C4 se le habían escapado el docstring de `SeccionRectangular` y el «cero consumidores» del protocolo—, con la medición pasada de **un** diámetro a **siete** | Los dos `Verbatim` que faltan para poder entrecomillar lo que hoy se parafrasea (**C4-5**, **C4-6**); `_validar_positivo` con `<= 0`, que deja pasar un NaN (**C4-7**); la cita de la fórmula de `h_o` (**C4-4**); el `formula_cita_id` de `de_critico` (**C4-1**) y el `id` de `F4.YC_RECT`, hoy más estrecho que su uso (**C4-2**). `M8_estructural` sigue en **F4** (**C4-3**) |
| **C5** | `884d5a1` · `42918aa` · `405d5a3` · `c9d6577` · merge **`ac65f1b`** · PR #10 | **1649 p / 2 s** (collected 1651), «PyMuPDF sí / Tk no» — **medida sobre `ac65f1b` en clon limpio**, no en el momento de la sesión | El **catálogo del cajón**: `M2` abre la Familia C con `FormaSeccion.RECTANGULAR`, y los **cinco criterios sin valor** que la gobiernan (`embocadura_cajon`, `ke_entrada_cajon`, `n_celdas_cajon`, `n_manning_cajon`, `secciones_cajon_normalizadas`), cada uno con nivel, sensibilidad, resolución y justificación: **ningún valor lo eligió la sesión**. La `DECLARACION_ALCANCE_FAMILIA_C`, que sale ANTES de declarar ningún criterio. El punto de cajón dimensionable en la línea base. **D-13**, **D-14**, **R-14** y §15.9 puntos 8–11 | **V7 corre sobre un marco y todavía no es correcta** (`R-14`): los dos cálculos de M8 suponen un cilindro y `espesor_pared` indexa por una norma de tubería → **C7**. La #3 de §6 sin test, que cerró C6 |

> **Esta fila la escribe C6, y C5 no la escribió.** No es un detalle de forma: §16 es el índice de qué se corrió y con qué resultado, y una sesión que cierra sin su fila deja el índice diciendo que no pasó. Se detectó al cerrar C6 —`grep "PR #10"` daba **cero** coincidencias en todo el documento— y por eso el par se **midió** sobre `ac65f1b` en un clon limpio en vez de copiarse de un mensaje de commit: un número que nadie vuelve a medir es un número que nadie puede desmentir.

| **C6** | `9868211` · `5d0335f` · `74879e0` · `3383d52` · `f003faa` · merge **`c342482`** · PR #11 | **1665 p / 2 s** (collected **1667**), «PyMuPDF sí / Tk no» — **leída de `origin/main` en clon limpio** (`c342482`), y los dos `skipped` son los dos documentados: el permanente de `test_MD.py` y el de ventana real de `test_gui_contrato.py:1027` | **Una clave nueva y cinco descartadas**: `S_cauce`, el único dato que el marco necesitaba y no tenía por dónde entrar. `_VACIAS_FAMILIA_C` revisada columna por columna —**la lista no cambia**— y `campos_requeridos` de la Familia C ampliado a `("Q_m3s", "S_cauce")`. `InformePunto.punto_de_calculo`, que lleva la fila completada al pipeline sin tocar la que la memoria imprime. `_DOMINIO_DE_CLAVE`, que cierra la puerta laxa por la que una pendiente en porcentaje entraba sin acotar. El **inventario de las doce reglas de §6 por mutación**, con las #1, #7 y #8 cerradas. **D-15**, **D-16**, **R-15**, **R-16**, **R-17** y las fichas **C6-01** y **C6-02** | **R-17**: 17 anclas del manifiesto expuestas al mismo deslizamiento que R-16, con trinquete puesto y sin tocar `manifiesto.py`. **R-15**: las tres transcripciones del num. 4.1.1.3.3, verificadas y sin transcribir. `sucs_fundacion` sigue **sin consumidor a propósito** — el vacío es del Manual —. Y el `collected = 1538` de `CLAUDE.md`, **desactualizado desde C1** — ver la nota de abajo — |
| **C7** | `11970ca` · `27455f3` · `27156a5` · `cd8d4f2` · `b2e86ad` · `7661e2f` · `985bcd4` · `edce33b` · `7a44c1e` · `0371717` · `bda37a8` · `eee01f8` · `c2a0057` · `0a46903` · `308419e` · `3d6918a` · merge **`e349e53`** · PR #13 | **1684 p / 2 s** (collected **1686**), «PyMuPDF sí / ventana Tk no» — **leída de `origin/main` en clon limpio** (`e349e53`), con las dos condiciones medidas en ese árbol (`import fitz` sí, `import tkinter` no) y los dos `skipped` nombrados: el permanente de `test_MD.py:371` y el de ventana real de `test_gui_contrato.py:1027` | **UN MARCO DIMENSIONA**: C-01 sale con sección **1.20 × 0.90 m**, control de entrada, HW 0.589 m, L 21.246 m, cotas 36.900 / 36.773 y d50 0.218 m. La geometría exterior entra en el `Protocol` `Seccion` (`ancho_exterior`, `canto_exterior`, `area_exterior`) y M7 y M8 quedan **ciegos a la forma**; `espesor_pared_cajon` y `cobertura_minima_cajon`, los dos `[A]` de perfil sin valor y con el signo contraintuitivo escrito; la fila de γ_p del cajón («Pórticos rígidos») y **D-8**; §15.2.7 con el numeral por paso de V7 y **once citas nuevas**; el EG-2013 `503 + 504`; **R-17 de 17 a 14**; y `DIS-AASHTO-GAMMA-EV-12.6.1` | El titular sigue diciendo «**Diámetro adoptado** D = 0.900 m» en un marco → **C8** (§16.13). `cota_clave` y `altura_relleno_sobre_clave` siguen con escalar, con `ResultadoPunto.D`. La discrepancia de γ_EV queda **ABIERTA**: es una lectura del proyecto, no un numeral |
| **C8** | `b59ae0e` · `9ad9de0` · `5228c2e` · `3ad6f38` · `6aef1dd` · merge **`4379f97`** · PR #15 — y la refutación: `2c91018` · `d07cd94` · merge **`de509c3`** · PR #16 | **1711 p / 2 s** (collected **1713**), «PyMuPDF sí / ventana Tk no» — **leída de `origin/main` en clon limpio** (`de509c3`), con las dos condiciones medidas en ese árbol (`import fitz` sí, `import tkinter` no) y los dos `skipped` nombrados: el permanente de `test_MD.py:372` y el de ventana real de `test_gui_contrato.py:1134` | **LA MEMORIA IMPRIME LA SECCIÓN.** El titular de C-01 dice «marco 1.20 × 0.90 m» y no «Diámetro adoptado D = 0.900 m». `ResultadoPunto.D` **retirado** con sus once consumidores movidos, y con él `CompatibilidadGeometrica.D`, `PasoDiseno.D`, los tres `MD._motivo_*`, `M5.cota_clave` y `M5.altura_relleno_sobre_clave`. **El canal de discrepancias**: tres vías de llegada (cita, paso, criterio) sobre las **cuatro puertas** por las que un paso carga numerales, filtro `viva` + `tocada`, `bloque_discrepancias` en las dos plantillas — **ocho** llegan a la memoria de C-01 donde antes llegaban dos por accidente. `M2.diametro_exterior` retirado (0 llamadas medidas). La GUI: columna «Sección» y el literal estructurado en la declaración en caliente. **R-18…R-25** y las fichas **C8-01…C8-04**; **C1-02 cerrada** | **VC1**, el pórtico y el cabezal siguen en §13, como estaban. `DIS-AASHTO-GAMMA-EV-12.6.1` queda **ABIERTA y visible**. **R-18** (9 anclas de discrepancia sin transcribir) y **R-17** (14 anclas del manifiesto) con trinquete; **R-23** sin decidir. **R-21 corregida y no ejecutada**: sin `tkinter` en este contenedor, el test de ventana sigue saltándose |
| **VC1** | `10ec74f` · `f434342` · merge **`abafe34`** · PR #18 | **1730 p / 2 s** (collected **1732**), «PyMuPDF sí / ventana Tk no» — y los dos `skipped` nombrados: el permanente de `test_MD.py:372` y el de ventana real de `test_gui_contrato.py:1134` — **leída de `origin/main` en clon limpio** (`abafe34`), con las dos condiciones medidas en ese árbol (`import fitz` sí, `import tkinter` no) | **LA FAMILIA C VERIFICA EL CANAL.** `M5.vc1_borde_libre_canal` compara `cota_entrada + HW` contra `cota_coronacion_canal − borde_libre_canal` y emite veredicto con margen. Columna `cota_coronacion_canal` [S] por punto (marcada en `pendientes_externos`, al revés que `cota_fondo_entrada`, y evaluado por qué); criterio `borde_libre_canal_m` [A] de corredor, 0.50 m, ventana (0.30, 0.50) **con el signo escrito**. **La verificación normativa cambió el diseño**: el num. 4.1.1.4.1 e) sí imprime el rango y su objeto es un **BADÉN** —mide contra la superficie de rodadura—, y el Manual **no fija borde libre para un canal** (barrido de 225 págs., `SIN_BORDE_LIBRE_DE_CANAL`); de ahí `[A]` y no `[N→]`. Dos citas del mismo apartado —EXIGENCIA la que obliga, RECOMENDACIÓN la que da el número— y `F5.VC1` colgado de la segunda: colgarlo de la primera **habría pasado T11 sin una queja**. **V5 NO APLICA** en esta familia y VC1 ocupa su hueco (`pieza_del_hueco_de_V5`). Las dos notas de alcance **reescritas enteras** (SIS-A-03). Fichas **VC1-01** y **VC1-02** | **VC1 sigue en §13 con DOS huecos nombrados**: la *magnitud* de la alteración de la rasante hidráulica (falta geometría trapecial y n del canal) y la *extensión* del remanso aguas arriba —que **V5 tampoco cubría**, porque su umbral era un ancho y no una longitud, y lleva abierto desde el inicio del proyecto—. Sin abrir: el chequeo de empalme de la cota de SALIDA contra `cota_fondo_receptor`, evaluado y medido en §16.17 y no implementado |

> **La auditoría adversarial de C7 no la confirmó: nueve defectos, dos graves**, y los nueve
> están en §16.14 con su medición. Los dos graves: la memoria de un marco **seguía citando la
> Tabla 12.6.6.3-1** por dos de sus tres canales —y uno de los dos lo había introducido la
> propia C7i—, y **sí se movió un número**, 1 ULP en el admisible de V7, que la regeneración de
> la línea base se tragó. El de más alcance no es ninguno de los dos: C7 citó el Art. 12.6.1 de
> AASHTO por su frase de flotación y **elidió la que está dos frases más abajo en el mismo
> párrafo** —*«For vertical earth pressure, the maximum load factor from Table 3.4.1-2 shall
> apply»*—, que apunta al revés que el mínimo con que V7 minora EV. De ahí sale
> `DIS-AASHTO-GAMMA-EV-12.6.1`.

> **Esa discrepancia queda ABIERTA y VISIBLE EN LA MEMORIA, no sólo en el registro.** Es una
> **lectura del proyecto** sobre dos `shall` del mismo corpus —uno de ellos el especial para
> estructuras enterradas— y tiene que poder defenderse en una sustentación sin que nadie la
> descubra abriendo el PDF. Por eso el paso de V7 imprime **las dos frases literales, juntas**,
> bajo «Lo que dice la fuente», y el `por_qué` de `F5.V7` dice en otro bloque cuál sigue el
> proyecto y con qué argumento —que es medible y no de autoridad: aplicar el máximo *ablanda*
> la verificación, de 23.256 a 34.884 kN/m contra los mismos 20.405 de subpresión—. Separadas,
> que es NOR-HID-04. Cerrarla exige una fuente que zanje el ámbito de esa frase; mientras
> tanto, sigue abierta y dicha.

> **Dos auditorías adversariales, y la segunda auditó a la primera.** La primera midió que la **tautología que la sesión existe para prohibir** —sustituir `S_cauce` por `S_conducto`— dejaba la suite entera en verde: el test que decía fijarla asertaba cadenas y el fixture ponía las dos pendientes iguales. Es la **inversión del veredicto de V2b** (NO cumple con margen −0.002 pasaba a «cumple» con 0.000). La segunda encontró que **tres de sus cinco refutaciones eran el defecto denunciado, cometido en el commit que lo denunciaba**: un conteo a mano reaparecido veinte líneas bajo el cambio, la frase retirada sobreviviendo pegada al símbolo, y un test-guardia que era una **lista negra de cadenas del pasado** —insertar «Son OCHO MAGNITUDES en total» pasaba en verde—. También que la corrección del manifiesto había arreglado **el valor y no el mecanismo**, con caducidad medida en **22 líneas**. Todo cerrado en `74879e0` y `f003faa`; el detalle en §16.11-bis y §16.11-ter.

> **El `collected = 1538` de `CLAUDE.md` lleva desactualizado desde C1, y se anota aquí en vez de
> corregirse.**
>
> **Desde cuándo, medido y no supuesto.** Se corrió `pytest --collect-only` sobre los commits de
> C1 en un clon limpio: `d46256f` (C1e) recolectaba **1538** y `80df827` (C1f, *las correcciones de
> la auditoría adversarial del cierre*) ya recolectaba **1542**. La divergencia empieza ahí, en el
> commit que añadió los cuatro tests de existencia de símbolo de las fichas `C1-01`…`C1-04`, y el
> propio §16 lo dice desde entonces: la fila de C1 registra «refactor 1536 p / 2 s (collected 1538)»
> y «cierre 1540 p / 2 s (collected **1542**)». O sea que **la cifra no se rompió en silencio**: se
> viene registrando bien en esta tabla, sesión tras sesión —C2, C3, C3.5, C4, C5 y C6— mientras la
> constitución conservaba el número de antes de C1f. Son **seis cierres de sesión** que citaron su par
> sin tocar el de `CLAUDE.md`.
>
> **Cuánto es hoy, en lo que este contenedor SÍ puede medir.** Sobre `origin/main` = `c342482`, en
> clon limpio, dos de las cuatro filas de esa tabla:
>
> | PyMuPDF | Ventana Tk | `passed` | `skipped` |
> |---|---|---|---|
> | sí | no | **1665** | **2** |
> | no | no | **1633** | **34** |
>
> `collected = 1667` en las dos, que es el invariante que la propia regla de `CLAUDE.md` pide
> comprobar (`collected = passed + skipped`: 1665 + 2 = 1633 + 34 = 1667). La segunda fila se midió
> **sin desinstalar nada**, con un plugin de pytest que bloquea el import de `pymupdf`/`fitz` en
> `sys.meta_path`, de modo que `pymupdf_disponible()` devuelve `False` y los **32** de
> `test_normativa_pdf.py` se saltan en bloque como la regla describe.
>
> **Qué haría falta para corregirla bien, y por qué no se hace aquí.** Las otras dos filas son las de
> «ventana Tk sí», y este contenedor **no tiene `tkinter` en ningún intérprete** —`sys.executable` ni
> `python3.12`—, de modo que no hay forma de medirlas: harían falta `tkinter`, `ttkbootstrap` y un
> entorno gráfico. Se podrían *deducir* restando uno al `skipped` y sumándolo al `passed`, y eso es
> exactamente lo que no se hace: la tabla de `CLAUDE.md` existe porque las cuatro configuraciones
> están **medidas sobre el mismo árbol**, y media tabla medida con media deducida sería peor que la
> cifra vieja, porque el lector no podría distinguir cuál es cuál. **La corrige la primera sesión que
> corra en un entorno con ventana**, y le bastan las dos corridas que faltan más el invariante de la
> suma; las dos de aquí quedan medidas y fechadas para que no las repita.

### 16.5 C2 — lo que se transcribió, lo que se corrigió y lo que se anotó

**El gate de entorno se comprobó antes de transcribir nada, y no es formalismo.** PyMuPDF
1.28.2 presente y `tests/test_normativa_pdf.py` corriendo **completo: 32 passed, ninguno
saltado**. Sin él, T2, T3, T5 y T6 se saltan en bloque y las 22 filas y 7 citas de esta
sesión habrían entrado **sin que nada las contrastara contra el PDF** — que es exactamente
la clase de defecto que el registro normativo existe para impedir.

#### Lo que la fuente primaria corrigió del repositorio y del propio plan

Cinco cosas, todas verificadas contra el PDF por `verificador-normativo` antes de
escribirlas:

| Qué decía | Qué dice la fuente | Dónde estaba |
|---|---|---|
| La Tabla A.1 «cubre todas las cartas del Apéndice C — cajón, **elíptica, arco, pipe-arch, long span**» y esas quedan fuera | Censadas sus **36 filas de datos**, la Tabla A.1 **no tiene ni una fila** de pipe-arch, arco ni long span —viven en las Tablas A.2 y A.4—, y **sí tiene 23 de cajón rectangular de concreto**. Las dos mitades de la frase estaban al revés | `T_HDS5_A1.alcance` |
| El bloque «Box, Reinforced Concrete» tiene **once filas** | **Siete** con coeficiente, bajo **cuatro rótulos de agrupación**. Once es el número de *líneas* | `T_HDS5_C2.alcance` |
| §15.7 sitúa `HDS5_3ED.A.3#FORMAS` en la página **«A.3»** | **A.3 es el numeral**; la página impresa es **A.2** (PDF 191), porque el numeral abre al pie de la anterior. Es la confusión numeral/folio que `NOR-HDS-01` ya cerró una vez | §15.7, tabla de citas |
| §15.7 propone citar `#MULTIPLES` como *«…recomendándose utilizar obras con mayor sección transversal libre, sin subdivisiones.»* | Es una **elisión sin marcar** bajo el rótulo «texto literal» — el defecto que `CLAUDE.md` nombra a propósito de la tercera condición de `h_o` — y además el recorte se lee como preferencia **general** por la celda única, cuando la recomendación está **condicionada** al supuesto de multicelda en cauce con arrastre. Se cita la oración entera | §15.7, y ahora `citas.CAJON_MULTIPLES` |
| La Tabla A.1 está en la **pág. impresa A.8** | **Esa página no lleva folio impreso**: las cuatro páginas apaisadas de tablas del apéndice (PDF 197–200) van sin numerar *(medida de C2 tal como se escribió; I3 la afinó: la 200 es vertical, y sin folio van también la en blanco 201 y la portadilla 202 — §16.19)*. «A.8» es una **inferencia por secuencia**, correcta y predicha por la regla de paginación, pero no una lectura. **Anotado, no corregido**: `pagina_impresa` es un campo que T6 usa *(en I3: verificada CORRECTO-INFERIDO y el método registrado en la nota)* | `citas.HDS5_TA1.nota` |

**Y una errata de la fuente que explica la primera fila de esa tabla**: el num. A.3.1 del
propio HDS-5 dice *«From Table A.1, Chart 34, Scale 3»*, y la carta 34 —*Pipe Arch CM*—
está en la **Tabla A.2** en esta 3.ª edición. Es una remisión no actualizada al reorganizar
el apéndice, hermana de `DIS-HDS5-APENDICE-G`. Queda **anotada en la nota de la cita y sin
ID propio**: abrir una `Discrepancia` nueva no era trabajo de C2.

#### Dos tests corregidos porque afirmaban algo falso, no para que pasaran

- **T21** (`test_T21_los_verbatim_del_registro_conservan_sus_diacriticos`) se declaraba a sí
  mismo *«la única forma barata que no da falsos positivos»*. Da uno: la frase del
  num. 4.1.1.3.7 d) tiene **133 caracteres y ni una sola tilde en la fuente**. Queda exenta
  **con su verificación escrita en el propio código**, no con una etiqueta. La guardia no se
  afloja: T2 sigue comprobando que el texto aparezca en su página, y lo que T21 añade —que
  la comparación de T2 normaliza sin diacríticos y por tanto aceptaría un verbatim
  de-acentuado— sigue en pie para todas las demás.
- El **rótulo de completitud** de la Tabla Nº 09 pasa de «2 de 4 filas» a «2 de 5». El
  rótulo lo **deriva la tabla de sus campos**; el número del test era la copia vieja.

#### Los ocho `Fundamento` de §15.7: construibles, y medido

Comprobado sobre el registro construido, cita por cita y verbo por verbo (no de vista):
**los ocho tienen todas sus citas en el registro y todos los verbos quedan sostenidos** por
el `caracter` de al menos una, que es lo que T11 exige.

| Escritos por C2 | Pendientes, y de quién |
|---|---|
| `F3.TIPO_MARCO`, `F3.MANTENIMIENTO`, `F3.CELDAS`, `F4.FORMA_HDS5` | `F4.SECCION`, `F4.YC_RECT` (**C4**) · `F3.SECCION_CANAL`, `F4.N_CAJON` (**C5**) |

**Por qué C2 escribió cuatro y no cero, que era lo que el alcance sugería:** `T4` del
registro rechaza una cita que nadie referencia. Transcribir `MC_HHD.4.1.1.3.7d`,
`MC_HHD.LAMINA_03` y `HDS5_3ED.A.3#FORMAS` **sin su consumidor deja el registro en rojo**.
Los otros cuatro no se escriben porque sus citas ya existían y no crean ninguna huérfana:
su sitio es la sesión que escribe el paso que los emite.

**Y quedan declarados como inalcanzables**, en `tests/test_memoria_sustentada.py`, con una
razón distinta de la de los que ya estaban ahí: aquéllos no se alcanzan porque al expediente
le falta un dato; **éstos porque el paso que los emitiría todavía no existe**. Salen de esa
lista en cuanto C4 y C5 escriban los pasos; **si en esas sesiones siguen ahí, es que el paso
se escribió sin su fundamento**.

#### Qué se movió en la salida, y por qué está bien

La línea base de la Familia C cambia en **dos líneas, y ninguna es un número de cálculo**:
el SHA-1 de `criterios_adoptados.py` —que cambió— y el criterio `hds5_embocadura_hdpe`, que
pasa a imprimir **`forma = 1`** junto a sus K, M, c, Y y Ks. Lo segundo **es el efecto
buscado**: el contrato de memoria de §4.5 exige que nada de lo que se añade quede invisible
en el reporte, y la forma de ecuación es justamente lo que un revisor necesita para poder
rehacer el número. HW, tirantes y velocidades no se mueven.

#### Anotado y no corregido (punto 8 del prompt)

- **`ke_entrada` sigue valiendo 0.5, tomado del bloque «Pipe, Concrete»**, fila
  «Square-edge» bajo el rótulo «Headwall or headwall and wingwalls». Con un cajón ese valor
  no corresponde, y lo que lo hace peligroso es que el bloque Box **tiene una fila que
  coincide en valor** —«Square-edged on 3 edges», también 0.5—: el número saldría igual y la
  cita sería falsa. **Abrirlo por forma es de C5** (regla vinculante #11). C2 solo transcribe,
  y lo deja escrito en el propio objeto.
- **La «pág. impresa A.8»** de la Tabla A.1 es inferida y no leída (arriba).
- **La remisión rancia del num. A.3.1** del propio HDS-5 (arriba).

#### Lo que la auditoría adversarial refutó, y estaba todo en pie

Se invocó `auditor-adversarial` sobre los commits de C2 con el encargo de refutar nueve
afirmaciones. **Cinco confirmadas, cuatro ajustadas, y cuatro refutaciones concretas — las
cuatro reales**, verificadas contra el PDF antes de corregir nada.

**La que podía mover un número, y es la lección de la sesión.** El docstring de
`ConstantesHDS5` escribía la Forma 2 como `HWi/D = K·(q*)^M + Ks·S` **y se contradecía a sí
mismo once líneas más abajo**, donde ya decía que la Forma 2 no lleva ese término. La ec.
(A.2), pág. impresa A.2 / PDF 191, es `HWi/D = K[Ku·Q/(A·D^0.5)]^M` y nada más; el contraste
está en la misma página, porque la ec. (A.3) sumergida **sí** extrae `+ Y + Ks·S`. Medido el
daño sobre la Carta 9 escala 1, cajón 2.00 × 2.00 m, `Q = 8 m³/s`, `S = 0.03`: **1.910 m
contra 1.880 m — 30 mm menos de carga, del lado no conservador**, creciendo lineal con la
pendiente. Es **exactamente el fallo que `F4.FORMA_HDS5` describe**, escrito por error en el
archivo que C3 abre primero. El campo `forma` se justificó como «la guardia», y la guardia
traía la fórmula mal transcrita dentro.

**La segunda decía una cosa y el programa hacía otra.** `#MARCO` declaraba `ADVIERTE` y en
ejecución **bloqueaba**: resolvía por `PorDatoDeSitio(clave="sucs_fundacion")` con el
comentario «la clave existe y hoy no tiene valor», y **las dos mitades eran falsas** —
`sucs_fundacion` no está en `datos_sitio`, es **columna del CSV**, porque varía punto a
punto—. `disponibilidad_de` corta por la rama «la clave no está en datos_sitio» **antes** de
mirar el efecto, de modo que la `justificacion_de_no_bloquear` que T15 obliga a escribir era
texto muerto y la ventana mandaba al revisor al archivo equivocado. Pasa a `NoEvaluable`,
que es lo que la condición dice de verdad: **el Manual no define «mala calidad»**.

**Las otras dos eran de explicación, no de valor.** El comentario de `afinado` aplicaba el
corrimiento de la errata **al revés** —la lectura literal a la altura de ese rótulo es
0.013/0.015/0.017, no lo que decía—, y el valor transcrito seguía siendo el correcto; y
`LAMINA_03` prometía que la segunda mitad del cajetín «viaja como `texto_previo`», campo que
`Cita` **no tiene**. La razón verdadera del recorte es otra y ahora está escrita: T3 busca
`titulo_numeral` en la capa de texto, que entrega los dos renglones como corridas
independientes y en orden inverso. **Es una limitación de la maquinaria, no una decisión de
lectura**, y §15.4 tiene razón al dar el título entero.

Y tres apuntes menores, corregidos: la `razon` del `Acotada` de la Tabla A.1 describía una
correspondencia fila↔material que no existe (el HDPE no tiene fila); la afirmación sobre la
**codificación** del grado era imprecisa —lo que es cero volado es el glifo *impreso*; la
capa de texto entrega un `0` ASCII—; y las siete filas de la Tabla C.2 colgaban de una
condición cuya evidencia era un `Verbatim` **de otra tabla y otra página**. Ahora tienen la
suya, anclada a la cita de la C.2.

#### Sobre la cláusula normativa de §9-bis

Los valores `[N]` que C2 crea son las 22 filas nuevas de las Tablas A.1 y C.2 más la fila
`afinado`. **Los tres lotes pasaron por `verificador-normativo` antes de aceptarse**, columna
por columna, y su informe corrigió cinco cosas —las de la tabla de arriba—. Ningún
procedimiento se aplicó al marco en esta sesión: C2 transcribe, y quien aplique tiene que
citar el numeral que §15 le asigna. Toda cita nueva entra por `Registro.textos_literales()`;
ninguna se copió a mano a un docstring.

### 16.6 C3 — la Forma 2, y lo que la auditoría encontró en ella

**El punto 0 fue primero y en su propio commit**, que era la instrucción y también la
lección de C1 y C2: la ventana con que se comprueba «no se movió nada» tiene que ser ancha
**antes** del cambio, o no prueba nada. Pasó de mirar una corrida a mirar **12 archivos** —
JSON, CSV de resumen, alcance expediente, rama de error, y de **1 a 3** puntos
dimensionados, con C-01 llegando a su bloqueo real—. Los dos archivos de C0 se conservan y
**se reprodujeron byte a byte** antes de tocar M4.

**La ecuación se verificó en la fuente, no en lo que dijo C2** — y con razón, porque C2 la
había escrito mal. La (A.2) es `HWi/D = K[Ku·Q/(A·D^0.5)]^M` y ahí termina; la sumergida
(A.3) es una sola, común a las dos formas.

#### Lo que la auditoría refutó, y era todo cierto

**La grave: el defecto de esta sesión se había mudado del docstring al reporte.** Bajo
Forma 2, el paso del control de entrada **imprimía la ec. (A.1) entera** —con su `H_c/D` y
su `Ks·S`— y metía `Ks` en la sustitución, para explicar un número salido de la (A.2). Y el
paso nuevo, dos líneas antes, **prometía por escrito que eso no pasaba**. Corregido: la
fórmula y la sustitución dependen ahora de la rama.

**El paso nuevo era el único bloque de la sesión sin cobertura.** Quitarlo del `return`
rompía un test, pero **cablear `forma = 1` dentro de él dejaba la suite en verde**, igual
que invertir la etiqueta de ecuación, igual que escribir «La Forma 2 SÍ lleva `Ks·S`» en su
nota. El paso que existe para que el defecto no vuelva sin auditor era, él mismo, invisible
a la suite. Cuatro tests nuevos matan las tres mutaciones.

**El num. A.3 no prohíbe cruzar coeficientes entre formas de ecuación, y yo lo escribí en
tres sitios.** Prohíbe cruzarlos entre **formas geométricas**. Y la Tabla A.1 lo zanja sola:
medido sobre sus 36 filas, **forma y geometría son ortogonales** — «Rect. Box Concrete»
aparece con Forma 1 y con Forma 2, y «Circular» también—. Una prohibición sobre geometrías
no puede ser la regla que separa las formas, porque la misma geometría vive en las dos.
Quien lo dice es la **columna «Equation Form»**, fila por fila. Uno de los tres sitios era
el docstring que yo había declarado «releído entero».

**Y el eje que motivaba el ensanche era el único que no ensanché**: C3a invoca que «la rama
de error necesita un `--declarar`», y las tres corridas nuevas usaban `--datos-externos`.
Añadida una cuarta con el comando exacto de la regresión de C1: la cadena
`Dato invalido en 'D': el diametro debe ser positivo` aparece ahora **3 veces en el CLI y
12 en el JSON**.

#### La propiedad que se declara y no se corrige

**Bajo Forma 2, la transición decrece con el caudal para `S > 0.236495 m/m`.** Con Forma 1
los dos extremos de la recta llevan `Ks·S` y el término se cancela en la diferencia; con
Forma 2 el extremo inferior lo pierde. Con `D = 0.90` y `S = 0.30`, un `q*` de 3.50 da
1.0585 m y uno de 4.00 da 1.0300 m: **28.6 mm menos de carga con 14 % más de caudal**, del
lado no conservador, y **ninguna guardia lo atrapa** porque el número es positivo.

No se corrige: sale de combinar la (A.2), la (A.3) y la recta del criterio `[C]`
`metodo_transicion_hds5`, y sustituir ese método no es de esta sesión. Se **declara**, con
caso patrón y test que fijan las dos mitades del umbral.

#### Lo que queda anotado y no corregido

- **La ventana sigue sin mirar** el código de salida (los cuatro comandos llevan `|| true`),
  `--pdf`, `--criterios`, y **ningún test la consume**: solo «mira» si alguien corre el
  script a mano. La auditoría lo demostró — una mutación que cambiaba la etiqueta de
  ecuación impresa en las tres memorias dejaba la suite verde.
- **La memoria generada no lleva la advertencia de fixture**: quien abra
  `memoria_perfil_ancha.html` suelto ve una memoria completa con TW = 0.300 m y nada que
  diga que es una sonda.
- **`R-11`** (la pág. impresa A.8, que no está impresa) y **`R-12`** (la elisión final sin
  marcar en el `Verbatim` de la zona de transición), en §15.8.
- La confusión «num. A.3 separa las formas» **nace antes de C3**: está en la `nota` de la
  cita `HDS5_3ED.A.3#FORMAS` que escribió C2 y en la **regla vinculante #5** de §6. C3
  corrigió sus tres sitios; **los dos anteriores siguen mal** y hay que corregirlos donde
  viven.

#### Sobre la cláusula normativa de §9-bis

Los valores `[N]` que C3 toca son las dos ecuaciones y los dos límites de rama.
**Pasaron por `verificador-normativo` antes de aceptarse**, punto por punto, y su informe
confirmó los ocho: numeral, título, páginas impresa y PDF, y el texto de cada ecuación. De
paso corrigió el defecto **D-9** que C2 había registrado contra la v8.

### 16.7 C3.5 — las dos correcciones de raíz

**Entregada en `origin/main` = `7507991`**, con los tres punteros coincidiendo: `main` y
`origin/main` en `7507991`, y la rama en `e6e408c`, **contenida en `main`** (cero commits
fuera), de modo que no queda PR abierto ni haría falta: uno de C3.5 tendría el diff vacío.

**El par, leído de un checkout limpio de `origin/main` y no del clon local:** `1558 passed /
2 skipped`, `collected 1560`, configuración «PyMuPDF sí / ventana Tk no» —
`test_normativa_pdf.py` corrió completo, 32 passed—. Sube 4 respecto de C3 por los cuatro
tests nuevos de `test_linea_base.py`, que **pasan desde el checkout limpio**: era lo que
había que comprobar, porque el test ejecuta el script y podía depender del árbol local.

> **El push falló primero, y conviene que quede escrito.** Al cerrar C3.5 el remoto devolvió
> **403** —«Claude doesn't have GitHub access… for your organization»— y se reintentó cuatro
> veces con espera creciente. No es transitorio: es un permiso. Durante ese rato el trabajo
> estuvo **commiteado y sin entregar**, y se reportó así, con rama y SHA, en vez de darlo por
> cerrado. Es exactamente el caso que la regla de cierre de `CLAUDE.md` anticipa —«si la
> fusión no se puede hacer, eso **no** convierte la tarea en terminada»— y la segunda vez que
> el proyecto lo ejerce.

**La regla vinculante #5 estaba mal enunciada, y es la que C4 y C5 citan.** Decía «no se
cruzan coeficientes entre formas» apoyándose en el num. A.3, y ese numeral prohíbe cruzarlos
entre **formas geométricas**, no entre formas de ecuación. La prueba está en la Tabla A.1,
medida sobre sus 36 filas: **`Rect. Box Concrete` aparece con Forma 1 y con Forma 2, y
`Circular` también**. La misma geometría vive en las dos formas y la misma forma cubre
geometrías distintas; una prohibición sobre geometrías no puede ser la regla que separa las
formas.

La regla reescrita conserva **lo que sí es vinculante y directo para la Familia C** —el
cajón usa una carta *de cajón*, no la circular con otras constantes— y separa los dos ejes
con la tabla de la medición. Corregido también el sitio donde nació: el **comentario** de la
cita `HDS5_3ED.A.3#FORMAS` (no su campo `nota`, que está vacío — al cerrar C3 lo dije mal).
De ahí lo copió C3 a otros tres archivos creyendo que lo verificaba. **Es `NOR-PUE-01` otra
vez**: una cita que dice algo que la fuente no dice, propagada por cuatro archivos.

**La línea base ya no depende de que alguien se acuerde.** `tests/test_linea_base.py` corre
el script contra un destino temporal y compara byte a byte. Para eso `regenerar.sh` admite
ahora un **argumento de destino**: sin él, el test tendría que repetir los cuatro comandos y
habría **dos** definiciones de la línea base que podrían divergir — el defecto que este
repositorio persigue en todas partes—. Con él hay una, y el test la ejecuta.

Cuatro comprobaciones: que la salida comprometida es la que produce el código; que no hay
salidas sin comprometer **ni** comprometidas que ya no se generen; que la corrida es
determinista —sin eso el primero sería intermitente y acabaría desactivado—; y que la
ventana **cubre los ejes que el README dice que cubre**, para que estrecharla rompa un test
en vez de pasar inadvertido, que es como llegó a estar estrecha.

**Y su límite, declarado en vez de tapado.** Medido con tres mutaciones: ve invertir la
etiqueta de ecuación y ve renombrar el `motivo` de un `DatoInvalidoError` —la regresión de
C1—, y **no** ve cablear `forma = 1`, porque hoy ningún punto del fixture usa Forma 2. A ésa
la caza un test unitario. Las dos capas son complementarias y ninguna sustituye a la otra;
**cuando C4 meta un cajón en el fixture, esa mutación se vuelve visible aquí también**.

---

### 16.8 C4 — `SeccionRectangular`, y las tres cosas que la medición corrigió

**Qué se implementó.** `modelos.SeccionRectangular(B, H)` con las dos parametrizaciones del
protocolo, el **tirante crítico cerrado** `y_c = (q²/g)^(1/3)`, y **cuatro** miembros nuevos
en `Seccion` que retiran del motor lo que quedaba de forma cableada. M3 y M4 no ganaron ni
un `isinstance`: la sección responde, el módulo pregunta.

| Miembro nuevo de `Seccion` | Qué retira del módulo |
|---|---|
| `exigir_dimensiones_positivas()` | **dos copias** de la pareja `("D", "el diametro debe ser positivo")`, una en `M3._validar_parametros` y otra en `M4._validar_Q_D`; y con ellas el `"D"` cableado en la validación |
| `magnitudes_de_forma()` | que la memoria supiera que una sección se define con **un** número |
| `formula_geometria()` | la frase «A, P y R son los de la sección circular parcialmente llena», que con un marco además sería falsa |
| `llenado_critico_cerrado(Q, g)` | que M4 tuviera que preguntar de qué forma es la sección para elegir método |

`g` llega **como argumento** y no se importa en `modelos.py`: la sección conoce el álgebra
de su forma, no cuánto vale la gravedad. Es la misma separación que `constantes_fisicas`
declara.

> **Eran cinco, y el quinto se retiró antes de cerrar.** El primer diseño añadía además
> `simbolo_altura` —`"D"` en la circular, `"H"` en el marco—, y al buscarle consumidores
> **no tenía ninguno**: ni en producción, ni en la suite. Lo habían dejado sin trabajo sus
> dos vecinos, `exigir_dimensiones_positivas()` (que ya emite el nombre dentro del mensaje)
> y `magnitudes_de_forma()` (que ya publica los símbolos para la memoria). Un miembro de
> protocolo sin consumidor es exactamente el símbolo colgado que `CLAUDE.md` denuncia en su
> cláusula de taxonomía, y **predecirle un consumidor futuro es el antipatrón que este
> repositorio ya tiene fichado**. Se retiró y su explicación —la distinción entre el `"D"`
> de las ecuaciones de HDS-5, que vale para cualquier forma, y el `"D"` del dato de
> entrada, que significa diámetro— se mudó al docstring de
> `Seccion.exigir_dimensiones_positivas`, que es el miembro que sí lo usa.

#### La trampa de la regla #12, y por qué la medición la corrigió a ella también

La regla se respetó: **M3 y M4 siguen entrando por el parámetro propio**, ningún valor que
un `Geometria` ya trae se recalcula, y el solver de la circular sigue recorriendo θ. Los
tests lo fijan (`test_que_coincidan_en_el_marco_no_las_hace_intercambiables`).

Pero al escribir ese test hubo que medir el enunciado, y **decía de más**: la tabla afirmaba
que «en los **dos** extremos de `bracket_llenado()` la vía por tirante devuelve `0.0` exacto
para P y para T», y eso vale entero **en uno solo**. En el superior `y = D` exactamente, la
inversa devuelve 2π y el **perímetro coincide en los últimos bits**. La consecuencia no
cambia —el cero exacto está en el extremo **inferior**, que es donde Brent evalúa primero, y
`T` es el denominador de `A³/T`—, pero el enunciado sí, y **una regla vinculante que dice de
más se deja de creer entera**. Corregida en §6 #12, en §16.4 y en el docstring de
`modelos.Seccion`, las tres con la medición.

#### El diff de la línea base, línea por línea

Se movieron **tres archivos** —las tres memorias HTML— y **ninguno de los otros nueve**: ni
las cuatro salidas de CLI, ni los tres JSON, ni los dos CSV. Contado sobre bloques `<div
class="paso">` y no sobre líneas, porque el HTML mete un punto entero por línea:

| Qué se movió | Cuántas veces | Por qué |
|---|---|---|
| **Bloque `4.1 — Área, perímetro mojado y radio hidráulico` NUEVO** | 3 por memoria (una por punto dimensionado) | el paso `de_seccion`, que emite `F4.SECCION` |
| Fórmula de `4.1 — Tirante normal` | 3 | decía «resuelta en theta … sección circular parcialmente llena»; ahora el paso de geometría lo dice y éste no lo repite |
| Procedencia de la magnitud `D` en `4.1` y en `4.2.1` | 3 + 3 | la pone la sección (`magnitudes_de_forma`) y ya no dice «diámetro probado por el bucle de diseño» |
| «Por qué se hace» de `4.2.1` | 3 | el paso dejó de tomar prestado `F4.CONTROL` |
| Fórmula de `4.2.1` | 3 | «resuelta en theta» → «sobre el parámetro de llenado de la sección» |
| Nota de `4.2.1` | 3 | se le añadió por qué vía se resolvió |

**Y no se movió ningún número, y eso se midió, no se declaró.** Multiconjunto de todos los
números impresos, antes y después, en las tres memorias: **«sólo en la base: {}»** en las
tres — ninguno desapareció ni cambió de valor —. Confirmado además por la auditoría con su
propio método y su propia expresión regular, y por `git show --stat`, que enseña que los
otros nueve artefactos (cuatro `.txt`, tres `.json`, dos `.csv`) **no aparecen en el commit**.

Lo que aparece son **15 magnitudes nuevas por memoria**, no 12 — la primera redacción de
este párrafo contaba de menos y lo corrigió la auditoría —: las 12 de `y`, `A`, `P` y `R`
de los tres puntos dimensionados, **más las tres del `D = 0.90 m`** que la sustitución del
paso de geometría añade. Las quince son números que el cálculo ya tenía y que la memoria no
imprimía.

#### El punto de cajón en el fixture, y la mutación que ahora muere

C3.5 dejó el límite escrito: la línea base **no veía** cablear `forma = 1`. C4 añade la
**quinta corrida**, `tests/linea_base_familia_c/punto_cajon.py`, y la ceguera se cierra.

**No pasa por la CLI, y hay que decir por qué:** `MD.disenar_material` construye
`SeccionCircular(D)` sobre la progresión de diámetros de M2, y abrir ese catálogo es **C5**
(punto 11 del prompt). El driver llama a M3 y a M4 con la sección que C4 sí trae. Es un
**fixture** —lleva la advertencia escrita, como `entradas_ampliadas.json`— y toma prestadas
tres decisiones de C5 sólo para poder correr: la fila `concreto_afinado` de la Tabla Nº 09,
la carta `cajon_concreto_aleta_45_d043` y el `ke_entrada` del bloque de tubo (regla #11).

Vueltas a medir las mutaciones sobre este mismo árbol:

| Mutación | Antes de C4 | Ahora |
|---|---|---|
| `forma = FORMA_1` en `_pasos_hidraulicos` (**la etiqueta**) | no movía un byte | **mueve `memoria_punto_cajon.html`** |
| la Forma 2 deja de bifurcar en el **cálculo** | no movía un byte | **HW de entrada 1.576717 m → 3.031241 m** |

El punto: marco 2.00 × 1.50 m, Q = 6.00 m³/s, S = 0.004 m/m, L = 20 m, TW = 0.30 m. Cae
donde se quiere mirar y se dice cuál es cada cosa: **y/H = 0.694** (dentro del 0.75 de V1),
régimen **subcrítico** (y_n = 1.040 m frente a y_c = 0.972 m) y **q\* = 2.957**, o sea la
rama no sumergida — la única en que la ec. (A.2) se aplica pura, sin interpolar —.

#### Lo que se contestó midiendo, y no opinando

**Manning converge en el marco sin tocar el solver** (punto 3). Brent resuelve sobre el
parámetro propio, que aquí es el propio tirante, y devuelve el tirante del caso patrón.
Barrido de 400 tirantes entre 0 y H: **Q(y) es estrictamente creciente, sin pico**. Es una
diferencia con la circular y no un detalle — allí la curva tiene un máximo en y/D = 0.938 y
después baja (MAT-O18) —: en el marco el `None` de `tirante_normal` significa, literalmente,
«no hay tirante que transporte ese caudal en lámina libre».

**Dos cosas que conviene saber del bracket.** No lleva margen de borde —en y = 0 el área
vale 0 pero el perímetro vale B > 0, de modo que R = 0/B está definido, a diferencia de la
circular, donde R = 0/0—; y `TOL_BRENT = 1e-10` se lee aquí **directamente en metros**,
porque el parámetro propio es el tirante (en la circular son radianes, ~1e-11 m sobre un
tubo de 0.90 m).

**Las dos «R» de un marco no son la misma, y en la circular la distinción no se ve.**
`geometria_en(y).R` es de **lámina libre** (P = B + 2y, sin la losa superior);
`radio_hidraulico_lleno` es de **presión** (P = 2(B+H), con ella). En y = H las dos existen
y **no coinciden**: con 2.00 × 1.50 dan **0.600 m y 0.4286 m, un 40 %**. En la circular
convergen —en θ = 2π el ancho de la lámina se anula y el perímetro de lámina libre ya es
πD—, y por eso nadie las había tenido que separar. Cada consumidor usa la suya: Manning la
primera, el control de salida de la Sec. 4.3 la segunda.

**La transición no monótona, sobre las cartas que de verdad son de cajón** (punto 8).
Barridas las **12 cartas de cajón con Forma 2** de la Tabla A.1:

    S* = (c·4² + Y − K·3.5^M) / |Ks|
    mínimo  0.215192 m/m   (cajon_concreto_aleta_18_337_d083)
    máximo  0.493306 m/m   (cajon_concreto_chaflan_aletas_184)

Las **3** cartas de cajón con Forma 1 no tienen umbral: con Forma 1 los dos extremos de la
recta llevan `Ks·S` y el término se cancela en la diferencia. **No muerde en este proyecto**:
la pendiente más alta del expediente de prueba es **0.010 m/m** y la de C-01, 0.004 — el
umbral más bajo está **21 veces** por encima. **Pero no está excluida por ninguna guardia**:
`dominios.S_CAUCE_MAX` vale 1.0, de modo que un CSV válido puede traer una pendiente por
encima del umbral y el cálculo la aceptaría sin decir nada, porque el número sigue siendo
positivo. Queda fijada como caso patrón (`CP5DR_TRANSICION_CAJON`) en vez de darse por
descartada de vista.

**Los CP5D_\* se repiten sobre la rectangular sin cambiar un número** (punto 7), y se
comprobó en vez de suponerse: para cada rama se despeja el B que produce **exactamente** el
q\* del caso y se contrasta el HW/D contra el mismo dorado que C3 calculó a mano. Las tres
ramas coinciden. Y la pareja carta/sección pasa a ser además la correcta: en C3 la Carta 9
—de cajón— se evaluaba sobre una circular como **sonda de la ecuación**, que el num. A.3 no
admitiría como diseño.

#### La anotación A-4, cerrada, y la respuesta no era renombrar

C1 dejó `DatoInvalidoError.campo = "D"` para C4, «la primera sesión en que "D" es falso».
Vistas las dos formas a la vez: **"D" no era falso en la circular**. Un tubo tiene diámetro y
el dato que un revisor corregiría se llama así. Lo falso era **suponer que hay un solo
nombre**. El nombre del dato es una propiedad de la forma, y por eso la validación entera
—campo y motivo— se le pide a la sección: `SeccionCircular` sigue diciendo `"D"` y `"el
diametro debe ser positivo"` **letra por letra** (por eso la rama de error de la línea base
no se movió) y `SeccionRectangular` dice `"B"` y `"H"` con sus propios motivos. De paso
retira una copia: la pareja estaba escrita **dos veces**.

Y con ella se cerró la **tercera anotación de C1**: la condición pasa a estar escrita en
positivo y negada (`not self.D > 0`), plantilla de MAT-D13. Con `<= 0` un NaN se colaba —es
falso frente a los dos operadores— y llegaba hasta Brent, que revienta fuera de
`ErrorProyecto`.

#### Las cuatro guardias del crítico cerrado, con su par medido

La solución cerrada retira la clase de fallos de **convergencia** (SIS-G-02); no retira la
aritmética. Cada guardia lleva umbral **medido**, condición en positivo y negada, y mensaje
que nombra al **par**. De las cuatro, **dos están fijadas por un test que muere si alguien
las reescribe con `<=`** — la de finitud, con un caudal NaN, y las de
`exigir_dimensiones_positivas` —; la del **área** no, y se dice: el auditor no encontró
ninguna entrada alcanzable que haga NaN el área ahí, porque un `y_c` NaN lo atrapa antes la
guardia de finitud, de modo que la forma negada en ese sitio es **defensiva** y no está
pineada. Decirlo es más honesto que inventarle un test:

| Qué falla | Par que lo dispara | Dónde está la guardia |
|---|---|---|
| `q ** 2` desborda | q ≥ 1.3407807929942597e+154 (con B = 2.00, Q ≥ 2.68e+154) | `SeccionRectangular.llenado_critico_cerrado` |
| `Q/B` da `inf` **sin excepción** y y_c sale `inf` | Q = 1e308 con B = 1e-5 | ídem |
| `q²/g` se cancela a `0.0` | q ≤ 4.715183354107886e-162 (el primero que deja y_c > 0 es …887e-162, y da y_c = 1.703e-108) | ídem |
| y_c positivo y **A = B·y_c nulo** | B = Q = 5e-324 → y_c = 0.4671363512679737 m, A = 0.0 | `M4._critico_cerrado` — la sección no puede guardarla sola |

#### Los `Fundamento`, y una lista que no era de C4

El prompt daba por hecho que alguno de los cuatro `Fundamento` que C2 dejó en `sin_alcanzar`
era de esta sesión. **Medido: ninguno.** `F4.FORMA_HDS5` salió en C3 y los tres que quedan
—`F3.TIPO_MARCO`, `F3.MANTENIMIENTO`, `F3.CELDAS`— son de **C5**, y sus propios comentarios
lo dicen. Los de C4 son `F4.SECCION` y `F4.YC_RECT`, que **no existían**: C2 los dejó sin
escribir a propósito («su sitio es la sesión que escribe el paso que los emite»). C4 los
escribe con el texto de §15.7 y los emite en **toda** corrida que dimensione un punto, sea
la sección circular o rectangular — que es lo que impide que entren en `sin_alcanzar` por la
puerta de atrás —.

`F4.YC_RECT` pasa a fundar el paso del crítico **también en la circular**, y eso movió la
memoria. No es cosmético: `F4.CONTROL` dice literalmente «Carga a la entrada HW por los dos
controles del HDS-5, entrada y salida, y adopción del mayor» — describe **otro paso**, y el
crítico lo tomaba prestado porque no había uno propio. Queda **anotado** que su `id` es hoy
más estrecho que su uso: se conserva el de §15.7 verbatim en vez de renombrarlo, porque C5
lo cita.

#### Lo que la verificación normativa encontró, y estaba en el texto que se IMPRIME

Se invocó `verificador-normativo` sobre las citas de los dos `Fundamento` nuevos. Las citas
—numeral, título, página impresa, página PDF y `caracter`— **salieron confirmadas las tres**
(`MC_HHD.4.1.1.3.6`, `HDS5_3ED.A.2`, `HDS5_3ED.3.3.3#HO`), y el `verbo` `DEFINE` está bien
elegido y sostenido por el `caracter`. **Lo que no salió limpio es la PROSA**, que es
justamente lo que T11 no gobierna: el invariante comprueba que el verbo declarado sea
compatible con el carácter de las citas, y no comprueba que las frases del `por_qué`
respeten ese carácter. Cuatro correcciones, todas verificadas de nuevo contra el PDF por
esta sesión antes de aplicarlas:

1. **El `Verbatim` de `HDS5_3ED.3.3.3#HO` estaba TRUNCADO, y la truncadura se llevaba la
   condición.** Terminaba en *«…can only be used if the barrel flows full for»* — que es
   donde el PDF parte la línea — y la oración de la fuente sigue: *«…**most of its
   length**.»* Leído bajo el rótulo «texto literal», publicaba un requisito **más laxo** que
   el de la fuente: «que el barril fluya lleno» en vez de «que fluya lleno **en la mayor
   parte de su longitud**». Es la elisión sin marcar que `CLAUDE.md` persigue, y
   `test_normativa_pdf` no la veía **porque verifica por subcadena y una truncadura siempre
   lo es**. Corregido contra la PDF 106.
2. **«h_o = max(TW, (d_c + D)/2)» no es la ecuación que escribe el num. 3.3.3.** Esa página
   escribe *«Approximate hydraulic gradeline ho = (dc + D)/2 can only be used if…»* — el
   símbolo atado **sólo a la semisuma** — y el máximo lo dice en **prosa**, en el párrafo
   siguiente y **sin nombrar `ho`**: *«the greater of tailwater or (dc + D)/2»*. Con forma de
   ecuación, el máximo está en **otros** numerales (impresas 3.12, 3.32 y 3.43). La v8 ya lo
   declaraba en su §4.3; el `Fundamento` lo había perdido. Reescrito: la fuente **aproxima**,
   y el máximo **lo toma el proyecto**.
3. **«DOS pasos posteriores lo consumen» es cierto de ESTE pipeline y falso del HDS-5**, que
   le da un tercer uso —el área para la velocidad de salida bajo control de salida, num.
   3.1.6, impresa 3.18 / PDF 100—. Acotado el sujeto.
4. **«La Forma 1 arranca de H_c/D» se imprimía igual bajo Forma 2**, donde la ec. (A.2) no
   usa `H_c`. Es el defecto que C3 corrigió en la **nota** del paso y que volvía por la
   puerta del **fundamento**, que es texto fijo. Condicionado.

Las cuatro mueven texto impreso y **ningún número**: multiconjunto vuelto a medir sobre las
cuatro memorias, «sólo en la base: {}» en las cuatro.

#### Dos cosas que encontró la propia sesión al auditarse, antes del auditor

- **`simbolo_altura` no tenía consumidor** — retirado; la razón completa está arriba.
- **Las dos implementaciones no eran sustituibles por palabra clave.** El `Protocol` nombra
  su parámetro `llenado`, `SeccionCircular` lo nombraba `theta` y la rectangular `y`: un
  `seccion.geometria_en(llenado=x)` habría reventado en una forma y no en la otra. Y nada lo
  comprobaba — `Seccion` no lleva `@runtime_checkable`, y aunque lo llevara, `isinstance`
  contra un `Protocol` mira los **nombres** y no las firmas —. Alineados los tres, y añadido
  `test_las_dos_secciones_implementan_el_protocolo_entero`, que compara miembro por miembro
  **y firma por firma**, y además que una propiedad sea propiedad en las dos. Sin él,
  «M3 y M4 quedan ciegos a la forma» es una intención y no una propiedad.

#### Lo que la auditoría adversarial encontró, y lo que le refuté

Se invocó `auditor-adversarial` sobre los dos primeros commits (`07a9c7a`, `3fcff37`), con
trece afirmaciones concretas que refutar y con el encargo de mutar el código nuevo. **Volvió
con cuatro mutaciones vivas y siete hallazgos.** Todos los que seguían abiertos están
corregidos; los que se cerraron mientras auditaba se marcan como tales.

**Lo que confirmó, y no es poco.** Los cuatro pares de las guardias, **bit a bit**
(`sqrt(sys.float_info.max) = 1.3407807929942596e+154`, de modo que el sucesor desborda y él
no); que `M4._critico_cerrado` **no es código muerto**; la corrección a la regla #12,
**medida sobre siete diámetros de 0.30 a 3.00 m** —el `0.0` exacto en el extremo inferior
vale para los siete, y el error relativo del perímetro en el superior es 1.592e-10 para los
siete—; la inmovilidad numérica de las tres memorias, con su propio método; la atribución
completa de los seis textos (21 *hunks* = 7 por punto × 3 puntos, mapeados uno a uno); los
veintitantos dorados nuevos, rehechos desde las ecuaciones; las dos mutaciones de la línea
base; el barrido de 12 + 3 cartas de cajón; y la neutralidad de forma de
`caudal_adimensional`.

**El hallazgo que valía la auditoría: la regla #12 estaba vigilada por un comentario.** El
auditor hizo la sustitución exacta que `M4._pasos_hidraulicos` declara prohibida ocho líneas
más arriba —`g.A` por `seccion.area(g.y)`— y **la suite quedó en verde**. Cerrado con
`test_la_via_por_tirante_no_gana_consumidores_sin_declararlos`, un censo del AST de `src/`,
`cli.py` y `gui/` con la misma forma que `CENSO_DE_MARCAS`: no prohíbe la vía —tiene un uso
legítimo— sino que obliga a que **añadir una llamada mueva un número en el diff**. Vuelto a
medir con la mutación del auditor: ahora **muere** (y además mueve la línea base, porque en
la circular las dos vías difieren en los últimos bits).

**El hallazgo que era un defecto de cálculo: el tirante crítico no tenía techo.** La forma
cerrada retiró, sin que nadie lo notara, un límite que en la circular ponía la **geometría
del bracket** (`y = (D/2)(1 − cos(θ/2)) ≤ D`; medido: Ø 0.90 da y_c = 0.8999649945 con
Q = 15 y 0.8999999823 con Q = 100). El despeje no lo tiene, y con el marco 2.00 × 1.50,
**Q = 15 m³/s y S = 0.05 m/m — un punto viable, y_n = 0.805 m, y/H = 0.54, dentro del 0.75
que admite V1 —** daba **y_c = 1.7899 m**, o sea un **área crítica de 3.58 m² sobre un
barril de 3.00 m²**. En silencio: el número es positivo y finito, y ninguna de las cuatro
guardias mira eso.

**Y no es una decisión del proyecto: lo escribe la fuente.** HDS-5 3.ª ed., num. 3.3.3, pág.
impresa **3.24** (PDF 106), en la misma lista de viñetas que la condición de `h_o`, dice que
el tirante crítico **no puede exceder D** — verificado con PyMuPDF por esta sesión, no sólo
por el agente —. Puesto el techo, con su caso patrón (`CP6R_TECHO_DEL_CRITICO`) y con la
frase que la memoria imprime **sólo cuando muerde**. Dos cosas que salieron de ponerlo:

- **el orden importa**, y se midió: con el `min` **antes** de las guardias, el par
  (Q = 1e308, B = 1e-5) devolvía «1.5 m» tan tranquilo en vez de lanzar
  `LimiteNumericoError`, porque `min(inf, H)` se traga el infinito. Va después;
- **el propio caso patrón `CP6R` tenía un caso imposible**: su tercer caudal, Q = 12 m³/s,
  daba y_c = 1.5425 m sobre un barril de 1.50 m, y el fixture lo daba por bueno. Sustituido
  por Q = 10 m³/s (y_c = 1.366 m, el 91 % de la altura), que es lo que ese caso quiere
  medir: la fórmula, no el tope.

**Dos defectos en el texto que se IMPRIME**, los dos míos y los dos de la misma familia que
las cuatro correcciones del verificador:

- **`F4.SECCION` entrecomillaba texto de la fuente transcrito a mano**: *«A 'area de la
  seccion hidraulica', P 'perimetro mojado'»*. Ninguna de las dos frases está en
  `Registro.textos_literales()`, y la copia **ya divergía** de la página (la fuente imprime
  *«A : Área de la sección hidráulica (m2)»*). Reescrito sin comillas. Es §15.9 punto 7.
- **`F4.YC_RECT` publicaba un identificador de auditoría (`SIS-G-02`) y un nombre de clase
  de excepción (`LimiteNumericoError`) bajo el rótulo «por qué se hace».** Medido: era el
  **único** `por_qué` del registro con un identificador interno, y los otros tres que los
  llevan (`F4.MANNING`, `F5.V2b`, `F4.FORMA_HDS5`) los tienen en `que_pasa_si_no_se_hace`,
  **que no se imprime**. Movidos ahí, con la convención escrita.

**Tres hallazgos menores, corregidos:** la celda de §6 #12 seguía diciendo «cero
consumidores en producción» cuando C4 le había dado dos; §16.8 contaba **12** apariciones
nuevas por memoria cuando son **15** (las tres del `D` de la sustitución nueva); y §15.9
punto 6 anclaba a `SeccionRectangular.formula_geometria` cuando el texto vive en el
**protocolo**.

**Uno que corregí en el fixture, no en el código:** el banner de `punto_cajon.py` enumeraba
**tres** decisiones prestadas de C5 y el auditor instrumentó `criterios_adoptados.valor`
para descubrir que la corrida invoca **dos** criterios, no uno: `ke_entrada` y
**`geometria_control_salida`**, que no estaba nombrado. Es un `[C]` de perfil cuya
justificación entera está escrita sobre un tubo —razona con `R = D/4 = 0.225 m`— y esta
corrida es lo primero del repositorio que lo aplica a una sección no circular, donde esa
`R` no existe. Nombrado, con la magnitud del asunto: no es el ~20 % de aquel razonamiento,
es el **40 %** que mide esta misma sección.

**Dos que le refuté, o que quedaron como estaban:**

- **«`_critico_por_brent` esconde la circular en un mensaje que llega a la GUI»** — cierto
  que el mensaje nombra `theta`, `(0, 2π)` y `D`, y **se queda**: la única sección que llega
  a esa función es la que **no** despeja su crítico, y hoy esa es la circular. Generalizar
  el texto sin una segunda forma sin solución cerrada sería cambiar salida impresa por una
  hipótesis. Queda dicho en el docstring, que es donde lo lee quien traiga la tercera forma.
- **«las mutaciones #4 y #11 sobreviven, luego la forma de MAT-D13 no está fijada para las
  guardias nuevas»** — medio cierto, y la mitad que no lo es importa. La #11 se fija ahora
  (`test_la_guardia_de_finitud_esta_escrita_en_positivo_y_negada`, con un caudal NaN, que
  `_validar_positivo` deja pasar porque `nan <= 0` es falso). La #4 **no se puede fijar**:
  el propio auditor no encontró ninguna entrada alcanzable que haga NaN el área ahí, porque
  un `y_c` NaN lo atrapa antes la guardia de finitud. Se corrige el texto de §16.8 en vez de
  inventarle un test: la forma negada en ese sitio es **defensiva**, y decirlo es más
  honesto que dar por fijado lo que no lo está.

#### Anotado y no corregido

| # | Qué | Por qué no aquí |
|---|---|---|
| **C4-1** | `de_critico` **no lleva `formula_cita_id`**, y §4.5 pide fórmula con cita. La cita correcta depende de la forma de ecuación: bajo Forma 1 la exige la (A.2) por `H_c`, bajo Forma 2 sólo `h_o` (`HDS5_3ED.3.3.3#HO`) | elegir entre dos citas según la forma es una decisión de reporte que toca los dos pasos; C4 ya mueve la memoria por otras cinco razones y mezclarlo la haría ilegible |
| **C4-2** | El `id` `F4.YC_RECT` nombra sólo a la rectangular y funda el paso de **las dos** formas | renombrar un `id` del registro a mitad del plan mueve las referencias de C5 |
| **C4-6** | Las tres variables del num. 4.1.1.3.6 —*«A : Área de la sección hidráulica (m2)»*, *«P : Perímetro mojado (m)»*, *«R : Radio hidráulico (m)»*— **no están en el registro**: el único `Verbatim` de `MC_HHD.4.1.1.3.6` es la línea del coeficiente de Manning. Sin ellas, ningún paso puede **citarlas**; sólo parafrasearlas, que es lo que hace `F4.SECCION` desde la auditoría | traerlas exige un `Verbatim` nuevo —derivado, como `#HO_SUMERGIDA`— verificado contra su página y con su test en `test_normativa_pdf.py`. Es transcripción, y la transcripción es el oficio de C2/C5, no el de la sesión que implementa la sección |
| **C4-5** | La frase de HDS-5 que fija el techo del tirante crítico —el num. 3.3.3 establece que no puede exceder la altura interior— **tampoco está transcrita**: el techo se aplica citando el numeral, sin `Verbatim` | mismo caso que C4-6, y la misma razón. El número ya no es falso; lo que falta es poder **entrecomillar** la frase en la memoria |
| **C4-7** | `M4._validar_positivo` usa `if dato <= 0`, que **deja pasar un NaN** — es la forma que MAT-D13 fijó y que C4 corrigió en `exigir_dimensiones_positivas`, pendiente en el resto. Medido: `Q = nan` atraviesa la validación y llega hasta el despeje, donde la guardia de finitud sí lo atrapa; en la circular llegaría hasta Brent | es **anterior a C4** y toca cinco llamadas de tres piezas distintas (`S`, `L`, `V`, `R`, `n`), cada una con su mensaje impreso. Corregirlas es una sesión de vocabulario, no un renglón |
| **C4-4** | El paso `de_salida` de `M4._pasos_hidraulicos` escribe la fórmula *«HW = H + h_o − S·L, con h_o = max(TW, (y_c + D)/2)»* con `formula_cita_id = "HDS5_3ED.3.3.3#HO"`, y **ese numeral no escribe el máximo como ecuación** (verificado en C4: lo dice en prosa y sin nombrar `ho`; con forma de ecuación está en las impresas 3.12, 3.32 y 3.43) | es **anterior a C4** y la v8 **ya lo declara** en su §4.3 —*«La forma con el máximo … la 3.ª ed. no la numera: la escribe en prosa»*—, de modo que no es una atribución oculta. Corregirlo es elegir entre citar el numeral que aproxima y citar el que imprime la igualdad, y esa decisión toca los tres pasos de salida a la vez |
| **C4-3** | `M8_estructural` sigue codificando geometría circular en producción (`(π/4)·D_ext²`, prisma de ancho `D_ext`) | es del frente **F4**. Lo que sí corrigió C4 es la palabra «completo» de §2-bis, que declaraba un alcance que el censo no tiene |


---

### 16.9 C5 — el catálogo y los criterios del cajón, y el vacío como entregable

**La regla que gobernó la sesión entera fue no elegir.** Donde la v8 no habla del marco se
abre un `Criterio(valor=None)` con nivel, sensibilidad, resolución y justificación, y el
cálculo se detiene con `CriterioPendienteError`. **Cinco criterios nuevos, cinco sin valor.**
El entregable de C5 no es un número: es que la lista de lo que al tesista le falta declarar
exista, esté completa y salga impresa con su fuente.

#### Los cinco criterios, y por qué son cinco y no cuatro

El brief pedía cuatro. El quinto —`ke_entrada_cajon`— sale de la regla vinculante **#11**,
que el propio brief manda aplicar en su punto 6, y es un criterio y no un valor nuevo del
existente por la razón que la #11 explica: `ke_entrada` está atado por su campo `fuente` al
bloque «Pipe, Concrete», y cambiarle el valor habría dejado la cita apuntando a la familia
equivocada.

| Clave | Etiqueta | Qué decide | Acoplado a |
|---|---|---|---|
| `secciones_cajon_normalizadas` | **[A]** | la progresión B×H, entera y en su orden | `n_celdas_cajon` (B×H es **por celda**) |
| `n_manning_cajon` | **[N→]** | de qué fila de la Tabla Nº 09 se toma la analogía | — |
| `embocadura_cajon` | **[A]** | qué carta y escala de la Tabla A.1 | `ke_entrada_cajon` y el detalle de Sec. 9.1 |
| `n_celdas_cajon` | **[A]** | una celda o multicelda (Sec. 3.1) | `secciones_cajon_normalizadas` |
| `ke_entrada_cajon` | **[C]** | qué **fila** del bloque «Box» de la Tabla C.2 | `embocadura_cajon` |

**`v_max_cajon` NO se abrió**, y el brief tenía razón: la Tabla Nº 10 clasifica por
`TIPO DE REVESTIMIENTO`, no por forma, y su fila «Concreto 3.0 – 6.0» sirve al marco tal
cual. Abrir un criterio ahí habría sido **inventar un vacío**, que es el error simétrico del
que los cinco evitan.

#### El catálogo del marco NO SE PUEDE LISTAR, y es deliberado

`M2.catalogo` tiene una regla escrita —*«un catálogo que no se puede ni listar no es un
catálogo, es un candado»*— y los cuatro campos opcionales se leen con `_valor_si_declarado()`.
**Con el marco esa salida no existe**, por dos razones que se acumulan: `Material.hds5` no es
`Optional` y **no hay carta por defecto que poner** (este repositorio tiene **quince** filas de
cajón de concreto **transcritas** de la Tabla A.1 —Cartas 8 a 12—, tres de Forma 1 y doce de
Forma 2; la tabla trae más, y lo que queda fuera lo censa el `Acotada` de `T_HDS5_A1`); y el
`n` del marco tiene el problema que el
propio módulo dejó advertido para `n_manning_hdpe` —un `None` que se desempaqueta en
`n_min, n_max` sale como `TypeError`, un fallo de **programa**, en vez de como
`CriterioPendienteError` del **expediente**—. Se lee primero la embocadura y no el `n`, y el
orden decide qué ve el revisor: `cli._etapa` registra **un** bloqueo por etapa, y la
embocadura es la que arrastra más decisiones detrás (la carta, la forma de ecuación y el ke).

#### El modo de fallo silencioso que `siguiente_seccion` cierra

Hasta C5, MD pedía `siguiente_diametro(material.tipo)` y construía `SeccionCircular(D)` con
lo que recibiera. **Un marco de concreto tiene el mismo `TipoMaterial` que un tubo de
concreto**, de modo que esa llamada le habría devuelto 0.90, 1.05, 1.20… —la progresión
**circular**— y el punto se habría dimensionado como un tubo con las constantes de HDS-5 de
un cajón. Ningún número habría salido negativo ni infinito: **sólo equivocado**. Preguntar
por la SECCIÓN y no por el diámetro cierra esa puerta, porque la progresión la elige la
forma.

El mismo patrón se repitió tres veces más y las tres se cerraron igual, preguntando por la
forma en vez de por el material:

- **`ke`** — `M4.criterio_ke_de(material)`. La trampa está medida: para la embocadura a ras
  sin aletas las dos filas valen **0.5**, de modo que un `ke` único habría dado el número
  correcto con la cita falsa, y **como acierta por casualidad no falla nunca de forma
  ruidosa**.
- **`D_max`** — `M2.catalogo`. El tope de un marco es la mayor altura de **su** progresión
  declarada; heredar el 2.70 m del tubo habría dado a V9 un umbral verdadero en número y
  falso en procedencia.
- **`n_celdas`** — `MD._caudal_por_barril` y `M5.v6_material_solido_arrastre`. El tubo **no
  consulta** el criterio: leerlo registraría como usado un criterio del marco en una corrida
  que no tiene ninguno.

#### El `ke` del marco se declara como FILA, no como coeficiente

Es la corrección de diseño que la sesión no tenía prevista y que sale de una medición. En el
bloque «Box, Reinforced Concrete» de la Tabla C.2 hay **siete filas con coeficiente** y los
valores se repiten: el **0.2 está en tres**, el **0.5 en dos**, y **tres filas comparten el
rótulo literal «Square-edged at crown»** bajo rótulos de agrupación distintos. Un criterio
que declarase «ke = 0.2» sería por tanto **indecidible**: la memoria no podría decir de qué
fila salió, que es exactamente la condición que el propio criterio advierte que se pierde.

Por eso `ke_entrada_cajon` declara **la clave de la fila** —igual que `embocadura_cajon`
declara una carta y no un juego de K, M, c, Y— y el número lo resuelve `M4.ke_declarado()`
desde `constantes_normativas.KE_HDS5_C2`, una vista **derivada** de la transcripción y no
copiada de ella (mismo patrón que `HDS5_INLET`). `ke_entrada` (el tubo) **sigue siendo un
número** y no se tocó: tiene valor, tiene consumidor y funciona, y cambiarle la forma por
simetría sería mover un dato de proyecto que nadie pidió mover. La asimetría queda escrita en
`KE_HDS5_C2`, con su condición de cierre.

**Y el `ke` no salía en la memoria en absoluto.** El paso de control de salida publicaba `H`
sin decir de dónde venía su término de entrada: es el único sumando de `H` que sale de una
**declaración** y no de la geometría. Ahora entra en la sustitución del paso 4.3, con su
fila y su rótulo de agrupación cuando la forma es rectangular. Se ve en la línea base
(`memoria_punto_cajon.html`), y es la única línea que ese artefacto movió en la regeneración
final.

#### La declaración de §15.6, por sus dos vehículos

**El primero, `bloque_alcance`**, vía un `Bloqueo(tipo="DiferidoPorAlcance",
diferido_por_alcance=True)` que `cli.correr_punto` emite **una vez por punto de Familia C**,
antes de intentar nada. Se eligió midiendo, no por estilo: `bloque_acotaciones` filtra por
`valor is not None` y la advertencia habría sido **invisible durante todo el nivel de
perfil**, que es justo cuando hace falta; y `bloque_umbrales` habría **roto la construcción
del bloque**, porque `fundamento_del_umbral` es incondicional y un `Fundamento` exige al
menos una cita, que VC1 no tiene. El texto va en **prosa corrida sin marcas**, que es la
primera de las dos salidas que §15.6.3 admite: `bloque_alcance` pinta el fundamento con
`_esc` en una celda de tabla, y volcar ahí siete párrafos con negritas los habría impreso con
los asteriscos puestos.

**Se emite aunque el punto no dimensione, y es deliberado**: hoy ningún punto de Familia C
dimensiona con el fixture, y es justamente cuando el revisor necesita saber con qué criterio
se va a aceptar el punto el día que declare los cinco criterios.

**El segundo, `PasoDeMemoria.nota_del_proyecto`**, en **V1 y V4** —no en V4b, por lo que
dice §15.9 punto 10—. Cada nota nombra **contra qué cota mide ese umbral**, que es lo que
convierte el argumento general de §15.6.2 («la sustitución no es conservadora porque los tres
umbrales miden contra otra cota») en una lectura del número que el revisor tiene delante.

Las **dos** comprobaciones que §15.6.3 exige están en verde y en `tests/test_cli.py`:
`test_la_declaracion_de_alcance_sale_antes_de_declarar_ningun_criterio` (con la premisa
asertada: los cinco criterios en `None`) y
`test_la_advertencia_de_alcance_sale_junto_al_numero_de_V1_y_de_V4`, que construye el punto
de Familia C **que llega a las verificaciones** —el que §15.6.3 declaraba imposible con el
fixture tal como está, porque C-01 trae `Q_m3s` vacío a propósito—.

#### V1, V6 y V9: lo que cambió y lo que no

- **V1** sigue siendo **[N] puro** también para el marco, y no por analogía: el num.
  4.1.1.3.7 b) escribe *«el 25 % de la altura, diámetro o flecha de la estructura»* —las
  **tres** magnitudes en la misma oración—, de modo que el cajón está cubierto por el
  **texto**. Lo único que cambia es **cuál de las tres se sustituye**, y la memoria lo dice
  (`y/H` frente a `y/D`). De paso se completó la paráfrasis de `F5.V1`, que decía «el 25 % de
  la altura de la estructura» y **recortaba justamente la enumeración** que hace que el
  numeral cubra al marco.
- **V6** no cambió de veredicto sino de **qué depende**. Decía que valía True porque *«M2/MD
  no ofrecen diseño multibarril»*, y esa premisa la destruyó esta misma sesión. Ahora lee
  `n_celdas_cajon` y **se pone en rojo con dos celdas declaradas**, que es lo que fija
  `test_v6_no_cumple_si_el_expediente_declara_multicelda`. Un veredicto que dependía de lo
  que el código no sabía hacer era el peor sitio donde tenerlo: se habría vuelto falso en
  silencio.
- **V9** pasó a ser disponibilidad de **sección** sin cambiar de nombre (§15.9 punto 8), y lo
  que se corrigió es **de dónde sale el tope**.

#### El diff de la línea base

Se movieron **once** de los trece archivos; los dos `.csv` de resumen quedaron **idénticos
byte a byte**. Cuatro categorías y ninguna más:

| Qué se movió | Dónde | Por qué |
|---|---|---|
| La declaración de alcance de la Familia C, **dos veces por corrida** (en los bloqueos del punto y en el bloque de alcance) | las 4 salidas de CLI, los 3 JSON y las 3 memorias | `_declarar_alcance_familia_c` |
| El contador «Diferidas por alcance» **+1** | las 4 salidas de CLI | la misma |
| El `valor_obtenido` de **V6** | las 4 salidas de CLI y las 3 memorias | ya no dice «M2/MD no ofrecen diseño multibarril» |
| El bloqueo de **C-01**: `DisenoNoFactibleError` → `CriterioPendienteError` con clave, concepto, fuente y puntos | `cli_perfil_ancho.txt` e `informe_perfil_ancho.json` | **es el criterio de salida de C5** |
| La paráfrasis de `F5.V1`, el `ke` en la sustitución del paso 4.3 y la magnitud de llenado nombrada | las 3 memorias | V1 y el `ke` |
| El **SHA-1 de `criterios_adoptados.py`** | las 3 memorias | el encabezado identifica el archivo por su hash; cambia siempre que el archivo cambia |

**Ningún número se movió en la regeneración final.** El único número que C5 movió en toda la
sesión es el `HW salida` del artefacto del cajón, **1.510203 → 1.489816 m**, y es exactamente
lo que la regla #11 existe para producir: el marco dejó de calcularse con el `ke = 0.5` del
**tubo** y pasó a usar el **0.4** de su propia fila. La diferencia, `(0.5 − 0.4)·V²/2g`, son
los 0.0204 m que se ven.

#### El criterio de salida, medido con precisión

El brief pide que `cli.py tests/ejemplo_puntos.csv --luz 2.75` sobre C-01 «ya NO diga *no
ofrece material candidato*» y que «diga que faltan declarar los criterios nuevos, con su
concepto, su fuente y qué los resuelve, en el bloque de pendientes». **La primera mitad se
cumple con el comando literal; la segunda necesita dos datos más, y no por culpa de C5.**

Medido sobre el árbol de cierre:

| Comando | Dónde se detiene C-01 |
|---|---|
| `--luz 2.75` | `DatoFaltanteError: falta 'S_cauce'` — al resolver el **TW** (Sec. 1.3), que va **antes** del bucle de diseño |
| `--luz 2.75 --tw 0.30` | `DatoFaltanteError: falta 'Q_m3s'` — en `MD.disenar_punto`, que exige el caudal **antes** de pedir candidatos a M2 |
| `--luz 2.75 --datos-externos …` (la corrida ancha de la línea base) | **`CriterioPendienteError: embocadura_cajon`**, con concepto, fuente, «lo resuelve», etapa bloqueada y puntos afectados |

La razón es `M0_carga._VACIAS_FAMILIA_C = ("Q_m3s", "area_ha", "S_cauce")`: la fila C-01 del
fixture deja **los tres vacíos a propósito**, porque el Tablero 3.1 es quien los aporta. El
mensaje que el brief quería ver desaparecido —*«M2 (Sec. 3.4) no ofrece material candidato
para la Familia C»*— **ya no existe en el repositorio para la Familia C** en ningún camino, y
eso sí se cumple con el comando desnudo. Lo que el comando desnudo no puede es *llegar* a los
criterios nuevos, porque el punto se detiene dos etapas antes por falta de datos de entrada.
Está visible en la línea base (`cli_perfil_ancho.txt` e `informe_perfil_ancho.json`), que es
la corrida que sí trae esos datos. **Revisar si `_VACIAS_FAMILIA_C` sigue siendo la lista
correcta ahora que la Familia C se dimensiona es el punto 4 del brief de C6**, y ahí es donde
esta observación tiene que aterrizar.

#### Lo que C5 abre y no cierra

**V7 corre sobre un marco y todavía no es correcta** (`R-14`). El defecto lo **abre esta
sesión** —antes ningún punto de Familia C llegaba a la Fase 5— y su arreglo es de **C7**:
los cálculos de flotación de M8 suponen un cilindro, `espesor_pared` indexa por diámetro
designado de una norma de **tubería**, y `factores_carga_flotacion` indexa por
`material.tipo.value`, de modo que el marco recibe la fila del tubo. El mínimo de las dos
filas es 0.90 y por eso **el número no cambia**; lo que sale mal es la **fila que la memoria
imprime**. Queda declarado en el consumidor —docstring de `M5.v7_flotacion`— y no silencioso,
y la clave `"cajon"` ya está puesta en `factores_carga_aashto` esperando a que C7 la lea.

**Y `ResultadoPunto.D` sigue siendo un float**, de modo que la CLI imprime «Diámetro
adoptado: D = 0.900 m» para un marco de 1.20 × 0.90 m. **El ancho no se pierde** —los pasos
de Fase 3 y 4 publican la sección entera, «1.20 × 0.90», y así se ve en la memoria—, pero la
tabla de diseño y el cuadro resumen siguen hablando de un diámetro. Es el punto 1 del brief
de **C8**, y por eso C5 no añadió un campo que ningún consumidor leería todavía.


---

### 16.10 C5 — lo que la auditoría adversarial refutó, y cómo quedó

`auditor-adversarial` corrió sobre C5 ya commiteado (`884d5a1`) con el encargo de romperla en
sus propios términos. **Encontró diez refutaciones y siete ajustes, y no eran de estilo: cuatro
tocaban números o citas que la sesión existía para proteger.** Todas están corregidas; lo que
sigue es qué eran y qué se hizo.

#### Las cuatro que rompían la sesión en su propio terreno

**R1 · `ke_declarado` aceptaba una fila del bloque «Pipe, Concrete» para el marco.** La guardia
validaba contra `KE_HDS5_C2` **entera** —las 22 filas de la Tabla C.2— y sólo usaba el filtro
por bloque para redactar el mensaje de error. Medido: declarando
`ke_entrada_cajon = "concreto_headwall_square_edge"` devolvía **ke = 0.5** sin quejarse, y
`_procedencia_ke` lo imprimía «del bloque «Box, Reinforced Concrete»» porque ese literal estaba
**cableado en el texto**. Es `NOR-HID-01` exacto —número plausible, cita falsa— y con el 0.5 del
que avisa la regla vinculante #11: **la guardia escrita para cerrar el defecto lo cometía**.
Cerrado con `constantes_normativas.KE_CAJON_C2` (las siete del bloque, derivadas del propio
campo `bloque` de la transcripción) y sacando el literal del texto: el bloque viaja ahora en
`ControlSalida.ke_bloque` y se **lee**, de modo que una procedencia que no puede desmentirse
dejó de existir.

**R2 · `M2.catalogo` aceptaba una carta CIRCULAR para `embocadura_cajon`.** Con
`"circular_concreto_square_edge_headwall"` el marco quedaba con las constantes de la Carta 1 y
con **Forma 1**, la que lleva `Ks·S`; y el paso `F4.N_CAJON` imprimía que la carta era «del
bloque de CAJON» **invocando el num. A.3**, que es la regla que se estaría violando. Éste es el
único punto del código donde la regla vinculante #5 se puede hacer cumplir. Cerrado con
`CARTAS_CAJON_TA1`, derivada del rótulo «Shape and Material» y no de un prefijo de clave.

**R3 · Una errata en una clave tumbaba la corrida entera.**
`--declarar embocadura_cajon=cajon_concreto_aleta_45_d04` salía como **`KeyError` desnudo**, que
no desciende de `ErrorProyecto`: `cli._etapa` no lo captura y la GUI no lo distingue de un fallo
del programa. Es la mina que S20 desactivó tres veces. Y `secciones_cajon_normalizadas`
declarado como escalar —**lo único que la GUI sabe ofrecer**— daba `TypeError`, con la guardia
modelo escrita tres funciones más arriba en el mismo archivo, para `espesor_pared_conducto`, y
sin replicar. Cerrado con `_carta_de_cajon`, `_fila_manning_de_cajon` y `progresion_de_cajon`,
las tres con `DatoInvalidoError` y la lista de claves admitidas.

**R4 · El marco recibía la pared de un TUBO y V7 se calculaba sobre un cilindro — y el número
era INSEGURO.** El docstring que C5 escribió en `M5.v7_flotacion` decía que «un marco vaciado in
situ no tiene fila ahí». Es verdadero sobre la **norma** y falso sobre el **dict**, que es lo que
el código lee: las alturas de marco plausibles caen sobre la misma serie de 900 + 150k mm. Un
marco de 2.00 × 1.50 m recibía **t = 0.150 m** —la pared del tubo de 1500 mm— y con ella
`diametro_exterior` le daba a V7 un cilindro de 1.80 m. Medido: la subpresión real de un prisma
es **40.6 kN/m** y la del cilindro **25.0 kN/m** (−63 %), mientras el peso de relleno cae sólo un
28 %, de modo que **V7 sobreestimaba la seguridad del marco alrededor de un 27 %**. Es la
dirección insegura, y es `MAT-D3` reintroducido para el cajón.

> **La lección, escrita porque es la que más cuesta:** una declaración en un docstring **no
> detiene ningún cálculo**. El propio brief de C5 lo dice de la declaración de §15 —«esto NO
> puede quedar en un docstring»— y aquí se repitió el error en el sitio contrario, sobre un
> número. La guardia va donde el número se lee: `M2.espesor_pared` levanta hoy
> `DatoFaltanteError` para toda sección rectangular, y **la Fase 5 de un marco se detiene en V7
> en vez de publicar un margen que no es**. Levantarla es de C7.

#### Las otras seis, y los siete ajustes

- **R5** · La declaración de alcance afirmaba que los numerales de la batería de la Fase 5 «son
  neutros respecto de la forma de la sección», y la corrida imprime **once** verificaciones, de
  las que **V7 y G1 no lo son**. Reescrita: nombra las tres que sostienen la aceptación y dice
  que las demás no son todas neutras y que por eso un marco **no cierra** la Fase 5 hoy.
- **R6** · El entregable reportaba el marco como un tubo («Diametro D = 0.900 m», ASTM C 76M-02,
  EG-2013 Sección 506, cabezal «tubo a ras del muro»), y `B` no aparecía en ninguna salida. Con
  R4 cerrado el punto ya no dimensiona, de modo que **ninguna de esas atribuciones llega al
  entregable**; las tres que quedan en el `Material` (`norma_producto`, `seccion_eg2013` y la
  fila de γ_EV) son de **C7**, que es quien abre esas ramas.
- **R7** · Segunda transcripción a mano de un literal del registro, con **elisión sin marcar** —
  el mismo defecto que `MC_HHD.4.1.1.3.4a#MULTIPLES` documenta y rechaza en su propio comentario,
  y sin acentos, o sea ya divergente de su `Verbatim`—, en `n_celdas_cajon.fuente` y en el
  docstring de V6. **Y salía impreso.** Retiradas las dos: se cita el símbolo.
- **R8** · «Cartas 9 a 11» donde son **9 a 12** —la 12 es `Rect. Box 3/4" chamf. Conc.`, tres
  filas— en la `sensibilidad` de `embocadura_cajon`, que es la ventana que el tesista lee para
  elegir. Corregido (la `justificacion` ya lo estaba).
- **R9** · **La regla vinculante #3 (Q/N) no tenía un solo test**: mutado
  `_caudal_por_barril` a `return Q`, la suite entera seguía verde. Tres tests nuevos en
  `test_MD.py`; la mutación ahora cae.
- **R10** · Tres comentarios que describían un estado que C5 destruyó, en archivos que C5 no
  tocó. El peor sostenía una **omisión de cálculo**: `cobertura_minima_aashto` justifica omitir
  el «or B'c/8, whichever is greater» diciendo que «la Familia C sale sin candidatos». Para un
  marco de 3.00 × 1.50 m el código exigiría 0.3048 m y la tabla exige 0.4125 m —**26 % menos de
  recubrimiento mínimo**—. Reescrito con la medición y apuntado a C7 (su punto 3); hoy no se
  alcanza porque la Fase 5 se detiene antes. Los otros dos: el docstring de módulo de `MD` y el
  `NoUsada` de la fila `MC_HHD.T09#concreto_afinado`, que pasó a `PendienteDeCondicion` con una
  condición nueva, `COND-N-MANNING-CAJON`, hermana de la de la Tabla C.2.
- **Ajustes** · `n_celdas_cajon` aceptaba **2.5 celdas** (guardia `not celdas >= 1`, que deja
  pasar un fraccionario) → `numero_de_celdas`, con integralidad, en **M2** y no en MD, para que
  el reparto del caudal y V6 lean **el mismo número con la misma guardia**. La progresión
  aceptaba dimensiones negativas → validada. `_siguiente_seccion_cajon` comparaba floats con
  `==`, contra la regla de estilo → `_misma_seccion`, con tolerancia. `T_HDS5_C2` declara ahora
  su vista de cálculo. Y el driver de la línea base del **cajón** llamaba a `control_salida` sin
  `criterio_ke`, o sea leyendo el `ke_entrada` del **tubo**: no movía ningún número impreso, y
  por eso justamente habría pasado inadvertido.

#### Lo que el auditor confirmó

Que **ningún valor del cajón se eligió** —los cinco criterios están `valor=None` en el archivo y
todo lo que probó exigió `--declarar`—, que no hay ningún `.get()` con fallback ni default
numérico silencioso en los criterios nuevos, que la regla vinculante #7 se respetó (no se abrió
`v_max_cajon`), que `criterio_ke_de`, `_magnitud_de_llenado`, `v9` y `siguiente_seccion` están
correctamente pinneados —sus mutaciones caen—, y que el censo de la Tabla C.2 es exacto contra
la transcripción.

#### Un efecto de segundo orden que conviene entender

Adjuntar `verificaciones_completadas` en `cli._verificador_perfil` **cambió lo que la memoria
publica de los puntos que no dimensionan**, y para bien. A-01 y B-01 pasaron de mostrar nueve
verificaciones a mostrar seis, y la razón es que las nueve **no eran del escalón que la memoria
decía**: el último escalón de A-01 es **HDPE, D = 0.90 m** —así lo nombra ya el bloque de
desarrollo hidráulico— y ese escalón revienta dentro de V7, de modo que sólo llegó a V6. Antes,
la excepción no llevaba nada, `_tabla_verificaciones` descartaba ese escalón por vacío y caía en
uno **anterior**, publicando sus nueve bajo el rótulo «último escalón evaluado». Los dos bloques
de la misma memoria describían escalones distintos. Ahora describen el mismo, que es la regla de
§4.5.


---

### 16.11 C6 — entradas del marco, y el inventario de reglas que nadie medía

**Sesión mecánica y de amplitud: ni un criterio nuevo, ni una línea de cálculo.** Lo que se
midió, sin embargo, movió tres cosas que no estaban previstas.

#### Qué necesita el marco: UNA clave, y las cinco que se descartaron

El brief pedía listar antes de añadir. Contrastado contra lo que C5 dejó abierto:

| Candidata | Veredicto |
|---|---|
| **`S_cauce`** | **SE AÑADE.** Medido: un punto de Familia C con `Q_m3s` y `S_conducto` declarados llega hasta **V2b** y se detiene con `DatoFaltanteError('S_cauce')`. Su columna va vacía por Tablero 3.1 y **no había vehículo** |
| `S_conducto` | **NO la cubre, y ése es el punto entero.** V2b compara la pendiente del barril **contra** la del cauce (num. 5.3.3 del HDS-5): igualarlas convierte la verificación en una tautología |
| `Q_m3s`, `TW_m`, `luz_m`, `longitud_m`, `L_hidraulico_m` | ya cubiertas; no se duplican |
| `ancho_derecho_via_m` (V5), `Q_evento_extremo_m3s` (V8) | **no.** No son del marco y, sobre todo, `v5_remanso` y `v8_evento_extremo` **no leen `externos`**: la clave no tendría consumidor |
| nivel de agua y borde libre del canal (VC1) | **no.** VC1 no existe (§15.6). Sería la clave que nadie lee — la lección de **C5-01** |

**De paso, dos afirmaciones falsas del propio docstring, anteriores a C6:** decía «cinco
magnitudes» sobre **siete** claves, y decía que ninguna es columna de Sec. 1.2 cuando `Q_m3s`
**sí** lo es. Reescrito distinguiendo las dos clases —magnitudes que no son columna, y
**columnas que una familia deja vacías por tablero**—, que es la distinción que la clave nueva
vuelve load-bearing.

#### `_VACIAS_FAMILIA_C`, columna por columna

**La lista no cambia**, y la decisión quedó escrita en el propio símbolo. El criterio no es si
el bloqueo incomoda: es si el dato es **exigible a quien escribe el CSV**, y quien lo escribe
es el proyectista vial, no la Junta.

| Columna | Decisión | Qué se detiene sin ella |
|---|---|---|
| `Q_m3s` | **sigue vacía.** El caudal de un cruce de canal no es el hidrológico de la cuenca (Sec. 2.3): poner el de la cuenca sería dimensionar con el caudal equivocado | `MD.disenar_punto`, que lo exige antes de pedir candidatos. Vehículo: clave `Q_m3s` |
| `area_ha` | **sigue vacía, y sin vehículo a propósito.** Su único lector es `M1._categoria_por_area`, que sirve a la Familia A para elegir fila de la Tabla Nº 02; la Familia C no tiene TR (`categoria_tr` es `None`) y **nunca llega** a ese lector | **nada.** Darle vehículo sería pedir un dato para no usarlo |
| `S_cauce` | **sigue vacía** — la pendiente del canal la da el mismo tablero — **pero lo que había que corregir no era la lista: era la ausencia de vehículo** | `M5.v2b_sedimentacion`, y con ella el material entero queda no evaluable |

Y como el dato hace falta, **hay que pedirlo**: `PERFILES[Familia.C].campos_requeridos` pasó de
`("Q_m3s",)` a `("Q_m3s", "S_cauce")`, que es lo que `datos_pendientes` existe para reclamar.
Un dato que hace falta y que nadie pide es un dato que nadie va a conseguir. Es también el
**defecto D-15** contra la v8, que **en su Sec. 2.3** nombra un solo dato de la Familia C. La
acusación va a la Sec. 2.3 y **no al Tablero 3.1**, cuyo título dice «Caudal de diseño **y
geometría**» y por tanto sí cubre la pendiente: la primera redacción de esta línea culpaba al
tablero y la retiró la auditoría adversarial de C6 — la ficha de §15.8 se reformuló ahí mismo
y **esta línea se quedó con la redacción vieja hasta que la segunda auditoría la encontró**,
que es exactamente cómo una retractación aplicada en un sitio deja viva la afirmación en el
otro.

#### El agujero que la clave nueva destapó

**La misma magnitud entraba por dos puertas y se acotaba distinto.** `M0` rechaza un `S_cauce`
de `6.0` en la columna contra `S_CAUCE_MAX` —que existe precisamente para atrapar «una celda
cargada en porcentaje», el error de transcripción más frecuente de esa columna— y
`cli._numero_externo` lo admitía sin más: sólo comprobaba finito y positivo. Medido antes de
cerrarlo. **Y la puerta laxa era justamente la que usan los puntos de Familia C**, que traen la
columna vacía. Cerrado con `_DOMINIO_DE_CLAVE`, escrito como mapa aunque hoy tenga una entrada
sola: las otras seis claves no son columnas y ninguna tiene dominio declarado —el de `Q_m3s`
está ausente **a propósito**—, y la forma de mapa es lo que hace que la próxima clave con
dominio lo herede en vez de que haya que acordarse.

#### Cómo llega el dato sin mentir en la memoria

`v2b_sedimentacion` lee `punto.exigir("S_cauce")`. Pasárselo por parámetro obligaría a cambiar
la firma de una función de **cálculo** para transportar un dato de **entrada**, que es lo que
este frente no hace. En su lugar: `InformePunto.punto_de_calculo` —la fila del CSV completada
con lo que el tablero aportó— va al pipeline, e `informe.punto` **no se toca**, de modo que la
tabla de datos de partida sigue diciendo «columna vacía — dato de un tablero externo». El valor
sale en su propia fila, por el mecanismo genérico que ya existía (`M11.DATOS_DECLARADOS`), con
su procedencia.

**La fila se llena SIEMPRE, y eso hubo que corregirlo sobre la marcha.** La primera versión sólo
la llenaba cuando el dato venía de fuera, y entonces A-01, A-02 y B-01 —que traen la columna
llena— imprimían *«sin resolver en esta corrida: el dato no se declaró o la etapa que lo fija
quedó bloqueada»*, que sobre un punto que la trae en su columna es **falso**. Hoy la fila dice
la pendiente **efectiva**, la que V2b comparó, con la procedencia que corresponda; el precio es
que para los puntos con columna llena repite el valor, y es un precio barato al lado de una fila
que miente.

#### El inventario de las doce reglas de §6

C5 descubrió que la **#3** no tenía un solo test. C6 recorrió las doce **por mutación**, no por
lectura:

| Regla | ¿La mide algún test? |
|---|---|
| **#1** cajón sin el piso de 0.90 m | **igual que la #7: es una regla sobre una AUSENCIA**, y esta fila lo decía mal. `M2._siguiente_seccion_cajon` y `M2.progresion_de_cajon` **no contienen ningún filtro de mínimo** —la segunda sólo valida positividad—, de modo que la mutación *real* (quitar la bifurcación por forma en `siguiente_seccion`, para que el marco caiga en la progresión circular) la mata un test **preexistente**, `test_siguiente_seccion_del_marco_recorre_la_progresion_declarada`. El test que **C6 añade**, `test_el_marco_no_hereda_el_piso_de_090_m`, es legítimo y **también la mata**: la segunda auditoría midió esa mutación y caen **cuatro** tests, el añadido entre ellos. Esta fila decía que era «otra cosa: una guardia contra un añadido futuro» —lo es *además*, con su serie de 0.60 a 0.80 m—, y decirlo restando en vez de sumando **subestimaba la guardia propia**, que es el error simétrico del que esta tabla persigue |
| **#2** Forma 2 sin `Ks·S` | sí — `test_la_forma_2_no_lleva_el_termino_Ks_por_S` |
| **#3** Q/N por barril | sí, **desde C5** |
| **#4** `D` = altura y `A` = área llena en `q*` | sí, **pero no por el test que esta fila citaba.** Decía «los casos patrón de `caudal_adimensional`», y esos casos construyen **sólo `SeccionCircular`**, donde `altura == B == D`: son estructuralmente incapaces de distinguir la altura del ancho, que es la mitad de la regla («no hay diámetro equivalente»). Quien la mata es `test_seccion_rectangular.py::test_caudal_adimensional_del_marco_no_usa_diametro_equivalente`, y quien no, los casos patrón: bajo la mutación que introduce un **diámetro equivalente** (`sqrt(4·A/π)` en vez de la altura) quedan **verdes**. Esta fila decía «la mutación que sustituye la altura por `B`», y la segunda auditoría la midió: no queda verde, **revienta** con `AttributeError: 'SeccionCircular' object has no attribute 'B'`. La sustancia se sostiene con la mutación que corresponde al nombre del test; el enunciado de la mutación era falso, y una medición que no se puede reproducir no es una medición |
| **#5** no cruzar geometrías | sí, **desde C5** |
| **#6** el vacío de la Tabla Nº 09 es de FILA | sí, **desde C5** |
| **#7** la Tabla Nº 10 sirve tal cual | **NINGUNO. Ni una mención en toda la suite.** Es una regla sobre una **ausencia** —no hay código que mutar, sólo la clave que alguien podría añadir— y por eso hacía falta un test que la nombrara. **C6 la cierra** |
| **#8** γ_EV del cajón = «Pórticos rígidos» | **ninguno dedicado.** Su mutación muere, pero **sólo por la línea base y el manifiesto**: los dos textos se imprimen, de modo que cambiarlos mueve bytes. Una línea base dice «algo cambió», no «la regla se rompió», **y se regenera en cada sesión**: el día que alguien regenere con la regla ya rota, la guardia desaparece sin que nada avise. **C6 la cierra** |
| **#9** vuelve `B'c/8` | **la regla era FALSA, no pendiente**, y esta fila lo clasificó mal — dijo «no implementada» de algo que no había que implementar. C7 la retiró contra la fuente primaria: la Tabla 12.6.6.3-1 no tiene fila de cajón de concreto. Lo que sí se mide ahora es su sustituta, `cobertura_minima_cajon` |
| **#10** `_motivo_sin_candidatos` se estrecha | sí — dos tests fijan el contenido del diagnóstico y su contraparte |
| **#11** `ke` por forma | sí, **desde C5** |
| **#12** dos parametrizaciones no intercambiables | sí, **desde C4** |

#### `sucs_fundacion`: revisada y NO cableada

C2 ya lo tenía bien donde importa —`COND-MARCO-SUELO-MALA-CALIDAD`, con el literal verificado y
resuelto como `NoEvaluable`—. Lo que faltaba eran dos cosas: `variables_entrada` no mencionaba
el **segundo** consumidor plausible, y la razón de C2 apuntaba a **C6** como quien abriría el
criterio de mapeo. C6 lo revisó y **no lo abrió**, con la razón escrita en los dos sitios: **el
vacío es del Manual, no del proyecto**, y abrirlo como `Criterio(valor=None)` lo dejaría en
`criterios_sin_valor()` como vacío bloqueante que nadie tiene obligación de contestar.
`_Columna.criterio_destino` sigue admitiendo un solo destino: **propuesto y parado** (fichas
C6-01 y C6-02 en `docs/decisiones_diferidas.md`).


### 16.11-bis C6 — lo que la auditoría adversarial refutó

Cuatro refutaciones y siete ajustes, todos corregidos. Las dos que importan:

**R1 · La sustitución que la sesión existe para prohibir no la detectaba ningún test.** C6
declara en cuatro sitios que `S_conducto` **no** puede sustituir a `S_cauce`, porque V2b
compara una contra otra. El auditor aplicó exactamente esa sustitución en
`cli._completar_s_cauce` y la suite entera quedó en **1657 passed** — idéntica a la línea
base. Dos cegueras a la vez:

- **El test que decía fijarlo no asertaba ningún número.** Su docstring afirma *«este test lo
  fija declarando las dos con valores DISTINTOS»*, y declaraba `S_conducto = 0.004` y
  `S_cauce = 0.006`… y después asertaba cuatro **cadenas**, todas las cuales se cumplen bajo
  la tautología, porque el `origen` de las dos claves es la misma. Declarar los valores
  distintos y no compararlos es tener el caso y tirarlo.
- **El fixture de la línea base los ponía iguales**, y por una decisión que C6 había escrito
  a propósito en `regenerar.sh`: la Sec. 7.B fija que la alcantarilla sigue la pendiente del
  cauce, así que `S_conducto = S_cauce` es el caso normal. Cierto, y aun así equivocado como
  fixture: con los dos números iguales, la sustitución **no mueve un solo byte** del
  artefacto. Un valor de fixture que hace indistinguible el defecto que su sesión existe para
  cerrar no es un caso normal, es un punto ciego.

El número medido: con `S_cauce = 0.006` contra `S_conducto = 0.004`, V2b da **NO cumple** con
margen −0.002; bajo la tautología daría «cumple» con margen 0.000. **Es la inversión del
veredicto de una verificación.** Cerrado por los dos lados: el test asierta ahora el número y
el veredicto, y el fixture usa pendientes distintas —el caso que el HDS-5 describe como
*«built with an upstream depression»*, o sea la rama en que V2b tiene algo que decir—.
Comprobado: la mutación **muere**, y la mata el test que dice fijarla.

**R2 · El párrafo escrito para retirar un conteo colgado lo dejó colgado otra vez.** El
encabezado decía «cinco magnitudes» sobre siete claves; C6 lo corrigió a «siete» **y añadió
la octava en la misma sesión**. Además dejó `S_conducto` **fuera de las dos clases** que el
propio párrafo define, diciendo a cuál no pertenece y no a cuál sí. Hoy el bloque no escribe
número: la cuenta que no envejece es `len(CLAVES_EXTERNAS)`.

**Y dos más que eran de entrega:** el JSON del expediente no publicaba `s_cauce` mientras
declaraba `S_cauce` pendiente —la trazabilidad vivía sólo en el HTML, o sea a medias—, y el
manifiesto **reancló una fila a un símbolo distinto** al regenerarse (**R-16**).

**Seis ajustes**, todos aplicados: `S_conducto` entró en `_DOMINIO_DE_CLAVE` —es la misma
magnitud física que `S_cauce`, con el mismo error de transcripción, y además **es la que va
directa a Manning**—; **D-15 se reformuló** porque citaba una columna del Tablero 3.1 e
ignoraba la vecina que cambia la conclusión (el título de esa fila dice «Caudal de diseño **y
geometría**», y la pendiente de un canal es geometría suya: el defecto es de la Sec. 2.3, no
del tablero); **D-16 se estrechó** a lo que de verdad midió; **dos filas del inventario de §6
estaban mal clasificadas** —la #4 citaba unos casos patrón que construyen sólo secciones
circulares y por tanto no pueden distinguir la altura del ancho, y la #1 es una regla sobre
una ausencia igual que la #7, no una que «sólo se rozaba»—; y tres comentarios describían el
estado anterior, incluida la tabla «dónde se detiene C-01 hoy» del README de la línea base,
que prometía un bloqueo que **C5 había retirado**. Re-medida entera.

**El séptimo ajuste (A6) · la declaración externa descartada se descartaba en silencio.**
Cuando la columna `S_cauce` del CSV trae valor, gana ella y el externo no la pisa: eso es
correcto y sigue igual —una fila del expediente no la corrige un JSON de corrida—. Lo que no
era defendible es que la memoria no lo dijera. Quien escribe el JSON veía V2b resuelta contra
un número que no es el suyo y no tenía dónde leer por qué. No detiene nada —no es un error
del expediente— pero tampoco es callable: la fila de procedencia nombra ahora el valor
descartado y su origen. Con dos tests, y el segundo es el contrapeso: sin declaración
externa la fila **no** arrastra la nota, para que un punto de columna llena no cargue en
cada corrida un texto sobre algo que nadie escribió.

**Lo que la re-medición del README encontró de la propia corrección.** La tabla re-medida
colapsó la fila `TW_m` + `Q_m3s` a «igual que la anterior», y no lo es: con `TW_m` declarado,
`_resolver_tw` ya no necesita `S_cauce` y el punto llega hasta *material y diámetro*, donde
lo que falta es **`S_cauce`**, no `Q_m3s`. La versión anterior del README lo tenía bien y la
re-escritura lo perdió. Corregido volviendo a correr las siete combinaciones, no leyendo la
tabla. Y se añadió lo que ninguna de las dos versiones decía: en las siete filas el bloqueo
sustantivo va **precedido** del `DiferidoPorAlcance` que C5 emite para todo punto de Familia
C, que no es un bloqueo del expediente y no distingue una fila de otra.

**Lo que NO se tocó, y por qué.** `punto.pendientes_externos` y
`clasificacion.datos_pendientes` siguen nombrando `S_cauce` en el JSON de C-01 aunque esa
corrida la haya declarado. No es contradicción: las dos son propiedades de **la fila del
CSV**, que efectivamente va vacía, y `informe.punto` es la fila del CSV a propósito (por eso
la tabla de datos de partida sigue mostrando la columna vacía). Lo que faltaba era el otro
lado —qué usó la corrida—, y eso es lo que publica ahora `datos_declarados.S_cauce`.

---

### 16.12 C7 punto 0 — el procedimiento de V7, y la regla que no estaba pendiente sino mal

**El punto 0 es un gate y se cerró antes de tocar una línea de M7 o de M8.** Lo que produjo
está en **§15.2.7** (la tabla numeral-por-paso de V7), en **siete citas nuevas** verificadas
contra su página, en **dos `Fundamento`** —`F5.V7` reescrito y `F5.V7_FILA` nuevo— y en las
**dos reglas vinculantes corregidas** contra la fuente primaria.

#### V7 corría a perfil sin fundamento verificado, y es anterior a la Familia C

`F5.V7` decía `OBLIGA` y sus **dos únicas citas eran tablas de factores**. Las dos son
`EXIGENCIA`, así que **T11 pasaba**: T11 comprueba el `caracter` de la cita, **no de qué
trata**. Y `num. 2.4.3.8.2` —el numeral que sí obliga— aparecía **doce veces como cadena** en
el código y **cero como `Cita`**: ningún test lo había contrastado nunca contra su página.

**El numeral dice lo que se le atribuía** —que es el resultado bueno, porque el malo habría
sido descubrir que no— y **AASHTO añade dos exigencias más** que el proyecto no citaba (12.6.1
y 12.6.2.3, las dos con `shall`), sobre «buried structures» cuyo 12.1 SCOPE **nombra el cajón**.
Lo que **ninguna fuente escribe** es la desigualdad: su forma está en **C12.6.2.3**, un
**comentario** que dice `should`. Se imprime como `Interpretacion`.

**El límite de T11, medido:** de **25** `Fundamento`, **8** tienen el verbo sostenido sólo por
rótulos; **6** con verbo `DEFINE`, donde eso es correcto; **2** con verbo fuerte, y de esos
**uno solo era el defecto**. `F5.V3` cuelga de *«TABLA Nº 10: Velocidades máximas admisibles»*,
cuyo asunto sí es el que verifica. **El agujero es estructural y mordía una vez.** No se cierra
aquí.

#### La regla #9 no estaba pendiente: estaba mal enunciada desde que se escribió

C6 la había clasificado como «la única de las doce sin test — no porque falte el test, sino
porque no está implementada». La conclusión correcta era que **no había nada que implementar**.
La detalla §6; aquí va el censo que el usuario pidió.

**La afirmación falsa estaba repetida en SIETE sitios de tres archivos**, y su medición
numérica en dos:

| # | Sitio | |
|---|---|---|
| 1 | `criterios_adoptados['cobertura_minima_aashto']`, comentario del `valor` | + la medición 0.3048 / 0.4125 |
| 2 | el `verificacion_pendiente` del **mismo criterio** | y **contradecía** al de arriba |
| 3 | `M7.cobertura_minima_aashto`, docstring | |
| 4 | §6, la regla vinculante **#9** | |
| 5 | §10, el prompt de C7 punto 3 | |
| 6 | §15.2.6, la fila de cobertura | |
| 7 | §16.11, el inventario de reglas de C6 | «no implementada todavía» |

**Las dos mitades de la medición de C5, separadas para que nadie tenga que rehacerlo.** Se
sostiene su lectura de `B'c` como *out-to-out vertical rise* —verificada, y fue la que corrigió
el `sqrt(Bc)/8` que NOR-VAC-01 había inventado—. **No** se sostiene que «la tabla exige
0.4125 m» a un marco: la tabla no le exige nada, su fila de concreto dice `Pipe`.

**Y HAY UNA TERCERA MITAD, que C7 midió y ninguna de las dos anteriores contenía: ese 0.4125
tampoco es `B'c/8`.** Es `Bc/8`. Con `t = 0.15`, el marco de 3.00 × 1.50 tiene `Bc = 3.30` y
`B'c = 1.80`: `3.30/8 = 0.4125` es el **primer** término y `B'c/8 = 0.225` es **el menor de los
tres**. O sea que **la #9 estuvo mal enunciada por DOS motivos distintos, no por uno**, y es la
segunda corrección a la misma regla:

| | quién | qué creyó | qué era |
|---|---|---|---|
| **Motivo 1** | quien escribió la #9 en §6 | que al criterio **le faltaba un término** y había que devolver `B'c/8` | no falta ninguno: **la fila entera es de `Pipe`** |
| **Motivo 2** | C5, midiendo | que su 0.4125 era **`B'c/8`** | es **`Bc/8`**; midió el número correcto y lo llamó por el nombre del otro |

**Separarlos no es pedantería: llevan a arreglos distintos.** Del motivo 1 sale el vacío
declarado. Del motivo 2 sale lo que el motivo 1 no habría encontrado nunca — que **lo que le
faltaba al código no era el término omitido sino que al único que conserva le entraba la
dimensión equivocada**: `M7` recibía un escalar `D` que en un marco vale la altura, y
`diametro_exterior` lo convertía en `H + 2t = B'c`, metido en la ranura de `Bc`. Medido, para
ese mismo marco: la cobertura salía **0.3048 m y sin que el ancho entrara siquiera en el
cálculo**, porque `B` no era argumento de la función. Por eso el arreglo de C7 son **dos piezas
y no una** —el vacío (punto 4) y `M7` a la `Seccion` (punto 5)—: con sólo la primera, un marco
habría seguido midiendo su cobertura sobre el canto. La versión larga está en §6.

**En qué se contradecían los dos textos del mismo criterio**, que es un dato sobre cómo se
escribió y no sólo un error a pisar: el comentario del `valor` decía que la premisa circular
**cayó**; el `verificacion_pendiente`, diez líneas más abajo y sin tocar desde antes de C5,
seguía diciendo que la reducción vale **porque el catálogo es circular**. **C5 reescribió el
comentario que leyó y no el campo que no leyó**, y el criterio afirmaba a la vez que el caso ya
llegó y que todavía no. Las dos versiones eran incorrectas por motivos distintos: la vieja por
obsoleta, la nueva por extender una fila fuera de su rótulo.

#### Los verificadores que mueren en silencio — y la evidencia que no evidenciaba

**Es un hallazgo, del mismo tipo que el «0 referencias resincronizadas» de C6.** Medido:

| | |
|---|---|
| Lanzamientos de `verificador-normativo` | **6** |
| Completados | **3** |
| **Muertos sin notificación, sin error y sin salida parcial** | **3** |
| Tiempo hasta detectar la primera muerte | **44 min**, y sólo porque el usuario preguntó |
| Los tres `Explore` lanzados en paralelo | 3 de 3 completaron — no es genérico de subagentes |

**El error de diagnóstico va escrito con el hallazgo, porque es la mitad que enseña.** El
primer veredicto —«murieron»— se dedujo de que el archivo de salida llevaba 44 minutos con
**133 bytes**. Después se midieron los seis: **los seis pesan 133 bytes, incluidos los tres que
completaron con éxito**. El archivo se escribe al arrancar y no se vuelve a tocar. **Se acertó
el veredicto con una evidencia que no lo sostenía**, que es exactamente el defecto que este
repositorio persigue, cometido mientras se hablaba de él.

**La señal válida es `ListAgents` sin el agente MÁS la ausencia de notificación.** Ni el tamaño
ni la fecha del archivo dicen nada.

**Y lo que sí correlaciona, medido:** los tres muertos salieron de lanzamientos **múltiples y
de encargo ancho** (barrer un PDF entero, renderizar varias páginas). El que se relanzó **solo
y con una sola pregunta** volvió en **2 minutos**. La mitigación queda escrita como regla de
sesión: **un verificador por mensaje, encargo de una sola pregunta.**

**Por qué importa fuera de esta sesión:** si esto pasa donde nadie mira el reloj, la fila se
cierra incompleta y la conclusión sale escrita **como si estuviera verificada**. La ausencia de
resultado es indistinguible de la ausencia de hallazgo.

---

### 16.11-ter C6 — la SEGUNDA auditoría, que auditó la corrección de la primera

Se invocó al `auditor-adversarial` sobre los commits de corrección (`C6c` y `C6d`), no sobre
la sesión. Trajo **cinco refutaciones y siete ajustes**, y lo que dejó claro de entrada es
por qué se audita la corrección y no sólo el trabajo: **tres de las cinco son el defecto que
la propia corrección denunciaba, cometido en el commit que lo denunciaba.**

**Lo que resistió, primero, porque también importa.** Las cuatro mutaciones de `S_cauce`
mueren (la tautología con **4 tests**, entre ellos el assert de igualdad
`_celda_de(...) == "0.006"`, que es numérico y no de cadena); la aritmética de V2b
recomputada a mano da los mismos −0.002 y 0.000; la tabla re-medida del README reproduce
**fila por fila**, incluida la corrección de `TW_m` + `Q_m3s`; y el delta de la línea base no
tiene **una sola línea** que el mensaje del commit no explique.

**R2 SE REPITIÓ DENTRO DEL COMMIT QUE LO CERRABA.** El comentario de `_DOMINIO_DE_CLAVE`
decía «el mapa tiene UNA entrada» y «las otras seis claves no son columnas de Sec. 1.2»…
veinte líneas por encima del sitio donde el mismo diff añadía la **segunda** entrada, y
contradiciendo al docstring que el mismo commit corrigió. Y el comentario de
`CLAVES_EXTERNAS` seguía diciendo «cada una es un dato que Sec. 1.2 no trae como columna»,
que es **la frase retirada**, pegada al símbolo, con un puntero al docstring que la
desmiente. Los dos reescritos: ninguno escribe número, y el segundo dice qué son las claves
en vez de qué no son.

**Y EL TEST QUE VIGILABA ESO ERA UNA LISTA NEGRA DEL PASADO.** Prohibía cinco **cadenas
literales** (`"cinco magnitudes"`, `"las siete"`, `"OCHO CLAVES"`…) mientras su docstring
declaraba fijar «que el bloque enumere las claves y no las cuente». Medido: insertar «Son
OCHO MAGNITUDES en total» pasaba **en verde**. Es el patrón que este proyecto persigue —una
declaración que ninguna guardia sostiene— cometido en la guardia. Ahora la prohibición es de
**forma**: tres expresiones regulares que rechazan un cardinal pegado al sustantivo, en
elipsis («las ocho») y como predicado («las claves son ocho»); las tres comprobadas contra
su mutante. Y `len(CLAVES_EXTERNAS)` —que la prosa llamaba «la cuenta que no envejece» y que
**nadie calculaba**: `grep` daba una sola aparición en el repositorio, la propia frase— se
calcula ahora en el test.

**LA CORRECCIÓN DEL MANIFIESTO ARREGLÓ EL VALOR Y NO EL MECANISMO,** y su evidencia era
vacua: «0 referencias resincronizadas» lo dice también un ancla al símbolo equivocado,
porque cualquier mención es un punto fijo del regenerador. La caducidad está **medida**: 22
líneas insertadas por encima devuelven el ancla a `_NUMERICAS`. Cerrado anclando la fila al
símbolo que la **define** —`_VACIAS_ESTUDIO_GEOTECNICO`, que tiene bloque—, comprobado con
esas mismas 22 líneas, y con dos tests. El barrido del auditor encontró **17 filas más** con
la misma exposición: es **R-17**, con trinquete.

**Los siete ajustes.** (1) El número de la declaración descartada salía del `repr` de Python
—`1e-05` conviviendo con `0.006` en la misma celda—: ahora usa el formato del documento y
sólo baja al número entero cuando el redondeo lo borraría, y **el umbral no se escribe, se
le pregunta a `_fmt`**. (2) Los dos asserts nuevos de A6 comparaban **substrings** donde el
propio commit exige números (`"0.999" in origen` lo cumple también `0.9995`): se extrae el
número y se compara como número. (3) La trazabilidad seguía publicada **a medias en el
tercer artefacto**: el volcado de texto imprimía `longitud` y `tw` con su procedencia y
`s_cauce` no. Corregido, con un test que mide **los tres formatos juntos**, porque el defecto
no fue olvidar uno sino no tener dónde ver que faltaba. (4) El test de las dos puertas
declaraba un invariante universal y recorría una tupla a mano, con un **nombre falso** para
la mitad de su contenido (`S_conducto` no es columna): renombrado a lo que mide, con el
motivo escrito —no existe un mapa clave → símbolo de `dominios.py` del que derivar el
universo— y con el borde añadido. (5) La retractación de **D-15** se aplicó en la ficha y
**no en la bitácora**, que veinte líneas más allá seguía acusando al Tablero 3.1. (6) La
fila **#4** del inventario de §6 afirmaba una mutación que **no se puede reproducir**:
`SeccionCircular` no tiene `B` y los casos patrón no quedan verdes, revientan; la sustancia
se sostiene con la mutación del diámetro equivalente, que es la que el nombre del test
nombra. (7) La fila **#1** decía que el test añadido por C6 «es otra cosa», y **también mata
la mutación real**: caen cuatro tests de `test_M2_material.py` y el añadido es uno de ellos.
Subestimar la guardia propia es el error simétrico del que esa tabla persigue.

**Una anotación que no es de C6 y se deja dicha:** `CLAUDE.md` fija `collected = 1538` y hoy
son **1665 passed / 2 skipped**. La cifra de la constitución envejeció con las sesiones de la
familia C; corregirla exige medir las **cuatro** configuraciones de su tabla, y aquí sólo se
midió **una** —«PyMuPDF sí, ventana Tk no»—, que es la única que este contenedor puede dar.
Se deja dicho y no se corrige a medias: media tabla medida y media supuesta sería peor que
la cifra vieja, porque no se distinguiría cuál es cuál.

---

### 16.13 · C7 — el marco dimensiona

**El entregable de C7 no es un refactor: es la primera corrida del plan en que un punto de
Familia C sale con sección adoptada.** Trece commits sobre `507994f`, seis de ellos de
manifiesto y en commit aparte (regla del punto 9 del brief).

| commit | punto del brief |
|---|---|
| `11970ca` C7a | **0** — §15.2.7, numeral por paso de V7; siete citas nuevas; la #9 retirada |
| `27156a5` C7c | **1** — `espesor_pared_cajon`, con el signo contraintuitivo escrito |
| `cd8d4f2` C7d | **2** — la geometría exterior entra en el protocolo, no en un `if` de M8 |
| `b2e86ad` C7e | **3** — la fila de γ_p del cajón; **D-8** cerrado |
| `985bcd4` C7g | **4** — `cobertura_minima_cajon` + `AfirmacionNegativa` |
| `7a44c1e` C7i | **5** — M7 a la `Seccion`; G1 dice cuál mínimo gobernó |
| `bda37a8` C7k | **6 y 7** — EG-2013 `503 + 504`; V7 ciega a la forma |
| `c2a0057` C7m | **8** — R-17 de **17 a 14** |
| `27455f3` `7661e2f` `edce33b` `0371717` `eee01f8` | **9** — manifiesto, con el delta atribuido |

**El par:** **1679 passed / 2 skipped**, `collected 1681`, configuración «PyMuPDF sí / ventana
Tk no». Los dos `skipped` son los dos documentados de siempre.

#### La comprobación del criterio de salida que NO pasa, y su destino

**Va aquí para que C8 la encuentre como TAREA y no como sorpresa.** El criterio de salida de C7
pedía que C-01 saliera con **sección adoptada (B × H)**. Sale con la sección — pero **partida en
dos sitios de distinto rango**:

- **Lo que sí publica:** `B = 1.20 m` y `H = 0.90 m`, con su procedencia («ancho interior de UNA
  celda; con N celdas se diseña una celda con Q/N»), **tres veces** dentro de los pasos de
  Fase 4, y la progresión entera (`1.20 × 0.90 ; 1.50 × 1.20 ; 2.00 × 1.50 m`) en el paso de
  Fase 3 que la adopta.
- **Lo que NO:** el TITULAR del punto dice «**Diámetro adoptado** D = 0.90 m interior». Para un
  marco ese 0.90 es la ALTURA, rotulada como diámetro, y el `B` no aparece en esa línea.

**Por qué no se corrigió aquí:** el titular sale de `ResultadoPunto.D` —un escalar— y de su
renderizado en `M11`, y el punto 11 del brief de C7 excluye los dos por su nombre («no se tocan
el reporte, la tabla de diseño, `ResultadoPunto.D` (C8)»). Tocarlo habría sido ensanchar la
sesión por la puerta que el propio brief cerró.

**Lo que C7 sí dejó hecho para que C8 pueda cerrarlo sin arqueología:** `ResultadoPunto` ya
lleva el campo `seccion` —añadido en C7i, **sin tocar `D`**—, con la invariante en el tipo de
que un resultado con `D` y sin `seccion` no se construye. O sea que el dato que el titular
necesita **ya está en el objeto**: lo que falta es que `M11` lo lea en vez de leer el escalar.
El único otro sitio de la cadena de V7 donde todavía viaja un número en vez de una sección
—`cota_clave` y `altura_relleno_sobre_clave`— está declarado en el docstring de
`M5.v7_flotacion` y va con esto mismo.

#### Los tres hallazgos que el plan no tenía

1. **La #9 estuvo mal enunciada por DOS motivos, no uno** (§6 y §15.2.6). El segundo es de C5 y
   nadie lo había separado: su `0.4125` es `Bc/8`, no `B'c/8`. De ahí salió que el arreglo son
   **dos piezas** —el vacío y `M7` a la `Seccion`— y no una.
2. **El punto 8 cerró TRES anclas, no dos.** `M9_cabezal:334` cae en la misma fila del
   manifiesto que la de M8 y su ancla ya apuntaba a su definición: sólo faltaba que la fila
   nombrara el símbolo (`CRITERIO_FACTORES_CARGA`). Verificado con la inserción de 22 líneas que
   C6 dejó establecida: las tres anclas se movieron 22 renglones y las tres siguieron en su
   línea de definición.
3. **El EG-2013 SÍ contempla el cajón**, de modo que el punto 6 salió por la rama positiva y no
   por el vacío que el plan también contemplaba. La prueba es el num. **503.10 h)** (impresa
   926): *«Placa superior en alcantarillas de cajón: 14 días»* — única mención del cajón de
   concreto en las 1282 páginas, con tres falsos amigos censados. El `+ 504` del acero sí es
   ensamblaje, y se imprime como tal.

#### El `ke`, medido con la trampa puesta

La comprobación que el usuario señaló como la que más podía fallar en silencio. Las dos filas
que **coinciden en valor** imprimen procedencia distinta, de modo que la memoria las distingue
aunque el número no lo haga:

| clave | `ke` | fila | agrupación | bloque |
|---|---|---|---|---|
| `cajon_sin_aletas_escuadra_3` | **0.5** | «Square-edged on 3 edges» | «Headwall parallel to embankment (no wingwalls)» | **«Box, Reinforced Concrete»** |
| `concreto_headwall_square_edge` | **0.5** | «Square-edge» | «Headwall or headwall and wingwalls» | **«Pipe, Concrete»** |

En la corrida del entregable, con aletas 30–75, la memoria imprime los tres rótulos: *«fila
"Square-edged at crown" bajo el rótulo de agrupación "Wingwalls at 30⁰ to 75⁰ to barrel" del
bloque "Box, Reinforced Concrete"»*. El número (0.40) tampoco coincide ahí con el del tubo, pero
**eso no es lo que lo salva**: lo que lo salva es que la cita nombra el bloque.

#### Por qué la corrida del entregable no usa el fixture de la línea base

**C-01 NO dimensiona con `entradas_ampliadas.json`, y es correcto.** Ese fixture declara
`S_conducto = 0.004` contra `S_cauce = 0.006` —C6 lo puso así a propósito, para que sustituir
una por otra no fuera invisible— y con el conducto más tendido que el cauce **V2b muerde**: los
tres escalones de la progresión se descartan por sedimentación antes de llegar a nada más.
Medido, escalón por escalón, en las iteraciones del JSON.

La corrida del entregable usa la pendiente del cauce para el conducto, que es lo que la Sec. 7.B
llama el caso normal. **Las siete declaraciones de esa corrida son declaraciones DE LA CORRIDA,
no valores del proyecto:** los siete criterios siguen vacíos en `criterios_adoptados.py` y así
tienen que seguir. Están elegidas para que el punto cierre, no medidas en campo, exactamente
como el TW y el caudal del fixture.

---

### 16.14 · La auditoría adversarial de C7 — nueve defectos, dos graves

Se invocó `auditor-adversarial` sobre los quince commits de `507994f..308419e` con el encargo
de **refutar**. Verificó las siete citas nuevas contra los PDF (las siete correctas, con página
impresa y `caracter` correctos), mató doce mutaciones, midió R-17 = 14 y confirmó el par
`1679 / 2`. **Y no confirmó la sesión: encontró nueve defectos.** Los nueve se corrigen aquí.

#### Los dos graves

**1 · La memoria de un marco SEGUÍA diciendo que su cobertura sale de la Tabla 12.6.6.3-1.**
El defecto que `cobertura_minima_cajon` existe para no cometer, impreso al lado del vacío que
lo declara. La memoria de G1 nombra su fuente por **tres canales** y C7 arregló uno:

| canal | estado tras C7 |
|---|---|
| `criterio_aplicado` ← `criterio_recubrimiento` | arreglado en C7g |
| `numeral` ← `NUMERAL_G1`, **lo único que M11 imprime en esa columna** | seguía citando AASHTO |
| procedencia de `h_rec` ← `altura_recubrimiento` | **lo introdujo C7i**, con un «AQUI GOBIERNA AASHTO LRFD Tabla 12.6.6.3-1» explícito |

Y el test homónimo —`test_la_memoria_de_un_marco_no_dice_que_su_h_rec_sale_de_aashto`—
asertaba **sólo el primero**: pasaba sin medir su propio título. Corregido: `numeral_g1` bifurca
por forma y viaja en el tamizado, `altura_recubrimiento` devuelve `MINIMO_CAJON_DECLARADO`
cuando no hay dos mínimos que comparar, y el test mide los tres canales.

**2 · Sí se movió un número, en 1 ULP, y el protocolo que lo habría visto no se aplicó.**
`GAMMA * (pi/4) * D²` —que Python asocia `(GAMMA*(pi/4)) * D²`— pasó a
`GAMMA * seccion.area_exterior(t)` = `GAMMA * (pi*d²/4)`. De los cuatro `D_ext` que la línea
base imprime **sólo uno cambia**, `1.976` → el admisible de V7 pasa de `30.083805296800858` a
`30.08380529680086`. Esa dispersión es la firma de una reasociación y no de una fórmula
equivocada. **No es recuperable** reordenando dentro de `area_exterior` —medido: `(pi/4)*d²` da
el mismo float que la forma actual—, porque la diferencia nace de la asociación *a través* del
`GAMMA *`; plegarla exigiría darle a `Seccion` el peso específico del agua. Se acepta y se
declara, y el censo de cuáles se mueven queda fijado en un test. El precedente contrario es
`M4_control`, que en un traslado equivalente **sí** conservó la identidad al último bit y lo
dijo: ahí se pudo y aquí no, y esa es la diferencia que no se puede dejar implícita.

#### Los otros siete

**3 · Una `AfirmacionNegativa` con dos afirmaciones falsas sobre su propia página.** La fila
`Structural Plate Box Structures` **sí da cobertura** —`1.4 ft. as specified in Article
12.9.1`—, y la frase «ni siquiera da cobertura» estaba en **cuatro sitios**. Y el desglose del
censo no cuadraba: decía «los cuatro umbrales de 2.0 ft y cinco backfill», que suma **nueve**
sobre un total declarado de **siete**. Remedido: `backfill` son **3**, sólo **2** de los cuatro
«2.0 ft» contienen `fill`, y faltaban los `compacted`/`uncompacted fill` del C12.11.2.2.1. El
hecho negativo central se sostiene —verificado de nuevo—; lo que fallaba era el barrido con que
se sostiene, que es justamente lo que el objeto existe para dar.

**4 · C7 citó el Art. 12.6.1 y elidió la frase que discute su propia lectura.** Dos frases más
abajo, **en el mismo párrafo**, está: *«For vertical earth pressure, the maximum load factor
from Table 3.4.1-2 shall apply»* (12-14 / PDF 1652, verificado). V7 usa el **mínimo**. Son dos
`shall`, y la 12.6.1 es además la especial para estructuras enterradas. Se abre
**`DIS-AASHTO-GAMMA-EV-12.6.1`**, estado `ABIERTA`, con la frase transcrita como cita propia
para que el párrafo no se pueda volver a citar sin ella. **El efecto, medido:** seguir la otra
parte llevaría el estabilizante de C-01 de 23.256 a 34.884 kN/m contra los mismos 20.405 de
subpresión — o sea que **ablanda** la verificación, no la endurece. Ésa es la razón de que el
proyecto lea esa frase como referida al diseño *por* empuje de tierra y no al equilibrio de
flotación; y es una **lectura**, porque el texto no trae la salvedad.

**5 · El `por_qué` centralizado de `F5.V7_FILA` era falso para la mitad del catálogo.** Decía
que «cinco filas las descarta la propia tabla», incluidas las tres flexibles — y
`factores_carga_aashto` pone justamente ahí al HDPE y al TMC. El `por_qué` anterior, escrito a
mano, era paramétrico y verdadero para los cuatro: **centralizar introdujo una regresión de
contenido**. Reescrito para que sea cierto de los cuatro elementos.

**6 · Seis mutaciones sobrevivían.** Las seis mueren ahora, con test propio: `Bc`↔`B'c`
intercambiables en V7 (la suite sólo ejecutaba V7 sobre secciones **circulares**, donde
coinciden — la forma exacta del defecto que la sesión dice cerrar); el desempate `>`→`>=` de
`altura_recubrimiento`; `not t > 0`→`>=` en la rama del cajón; y el `__post_init__` de
`ResultadoPunto` entero. **Y la razón escrita del desempate era falsa:** decía «es la misma
regla con que el tamizado adjudica su condición gobernante, y por la misma razón», y
`tamizado_rasante` desempata **al revés** y lo dice — prefiere la condición *estable*, no la
*movible*. Los dos criterios son defendibles y son opuestos; presentarlos como el mismo era
inventar una coherencia que no existe.

**7 · La bifurcación es por `material.forma`, no por la `Seccion`.** Medido:
`cobertura_minima_aashto(material=<circular>, seccion=SeccionRectangular(3.00, 1.50))` devuelve
`0.4125` — `Bc/8` de la fila `Reinforced Concrete PIPE`, **sobre un rectángulo**. En producción
el par siempre es coherente, así que ningún número publicado estuvo mal; lo que estaba mal era
la palabra «**POR CONSTRUCCIÓN**» con que los docstrings de C7 describían la corrección. Se
cierra con `modelos.exigir_seccion_coherente`, invocada en las dos puertas por las que el par
entra junto.

**8 · La invariante de `ResultadoPunto` era unidireccional.** Aceptaba `D` distinto de
`seccion.altura`. Mientras los dos campos convivan —M11, la CLI y la GUI leen `D`;
`cli._fase_7` lee `seccion`— una divergencia no la nota nadie. Cerrada la puerta de vuelta.

**9 · Cinco afirmaciones caducas y dos pérdidas silenciosas.** El «63 % MENOR» de
`empuje_flotacion_kn_m`, que es **39 %** —las dos formas de enunciar la misma diferencia, y el
propio CP10 advierte contra confundirlas—; el `Protocol` `MD.Verificador`, que seguía
declarando `D: float` mientras el docstring de módulo al que remite ya decía `seccion=`; el
bloque «Uso» de `M5_verificaciones`; el docstring del test que afirma esa firma; y el «en los
tres materiales» de `g1_rasante_congelada`. Más un `import math` muerto y el rótulo «**seis**
subfilas» de `TABLA_GAMMA_P_FILAS` contra las **siete** que `M8.filas_ev_de_la_tabla` deriva
del mismo dict.

**Y la pérdida que más pesa, porque la sesión se contradice a sí misma:** C7d borró, sin
sustituto y sin decirlo, el comentario de ocho líneas que justificaba
`M8.COMBINACION_V7 = "Resistencia I"` — por qué Strength I y no Servicio I ni Evento Extremo I,
y por qué la elección vive en M8 y no en `constantes_normativas`. Fue un reemplazo de bloque
que se llevó el comentario y dejó la constante; el `NameError` hizo restaurar la constante y
nadie miró lo de debajo. **La sesión que escribe «un defecto declarado que desaparece del
docstring sin decir cómo se cerró es indistinguible de uno que se borró» borró una
justificación entera sin decirlo.** Restaurada literal desde `cd8d4f2~1`, con la pérdida
contada encima.

---

### 16.15 · C8 — la memoria imprime la sección, y el canal que no existía

**Lo que C8 vino a arreglar era una línea, y detrás había un hueco estructural.**
El brief traía dos cosas: que el titular dijera la sección en vez de un
diámetro, y que las discrepancias llegaran a la memoria. La primera era una
línea; la segunda parecía un caso suelto —una discrepancia que no llegaba— y
la medición previa dijo que no lo era.

#### 1 · El canal de discrepancias, medido antes de tocar nada

De las **23** discrepancias declaradas en el registro, llegaban **dos** a la
memoria, y **las dos por accidente**: alguien había escrito el id a mano dentro
de la `justificacion` de un criterio o de la `nota` de una cita, y M11 imprime
esos campos tal cual. O sea que llegaban como un **código dentro de un
párrafo**: sin partes, sin quién gana, sin por qué y sin el efecto de seguir a
la otra. Las cuatro cosas que hacen sustentable una discrepancia no llegaban
ninguna.

`Registro.discrepancias_abiertas` decía en su docstring «M11 las imprime», y
**M11 no importaba el módulo por ninguna parte**. Es la primera de las dos
lecciones de §4.5 en su forma pura —una declaración en un docstring no imprime
nada— y quedó como **R-22**.

| estado | cuántas | llegaban |
|---|---|---|
| `abierta` | 1 | 1 (por un id escrito a mano en `citas_textuales`) |
| `abierta_contra_hoja_de_ruta` | 9 | 1 (por un id en prosa) |
| `errata_de_imprenta` | 8 | 0 |
| `resuelta` | 5 | 0 |

**El único canal que existía publica cinco de las veintitrés**, y no en la
memoria: `ventana_normativa._texto_de_errata` imprime las que una
`TablaNormativa` declara en su campo `erratas`. **Dieciocho de veintitrés no
tenían ningún canal.**

#### 2 · Qué se imprime y qué no, y por qué

El criterio no es de gravedad: **el manifiesto es para quien audita el código,
la memoria para quien sustenta**. De ahí salen dos filtros, y ninguno de los
dos es «imprímelas todas».

- **Vivas.** Lo `RESUELTA` no llega. Son cinco, y son historia del
  repositorio: el repositorio citó mal una página y se corrigió
  (`DIS-CN-EG-508-07`), o negó lo que la fuente dice y se retractó
  (`DIS-CN-CALICATAS`). Quien abra hoy el PDF por donde la memoria lo manda
  **encuentra lo que la memoria dice**: no hay nada que defender.
  El filtro hace trabajo de verdad: la cita de `DIS-CN-EG-508-07`
  —`EG2013.508.07#RELLENO_MIN`, el relleno mínimo del HDPE— **sí** se imprime
  en la memoria de todos los puntos, de modo que por el índice de citas
  llegaría sola.
- **Y las `ERRATA_DE_IMPRENTA` SÍ llegan**, que es la mitad menos obvia. Una
  errata no está resuelta: el PDF sigue imprimiendo lo que imprime. El caso
  que lo prueba con un número es `DIS-MCHHD-T09-A2-DESPLAZADA`: el revisor que
  abra la pág. impresa 75 y lea la Tabla Nº 09 al pie de la letra obtiene
  `n = (0.011, 0.014)` donde la memoria usó `(0.010, 0.013)` —un **+10 %** en
  el n que gobierna V3 y la socavación—. Si la memoria no lo declara antes, el
  revisor lo descubre solo, leyendo el PDF, y concluye que el cálculo está mal.
- **Tocadas por la corrida.** Que una corrida `--alcance perfil` no traiga las
  seis del cabezal no es un olvido: es que el cabezal está diferido y su
  memoria no afirma nada sobre ellas.

#### 3 · Tres vías, y cada una tiene su caso

Ninguna de las tres se mantiene a mano por duplicado.

1. **La cita.** El registro construye el índice inverso `cita_id →
   discrepancias` a partir de las `Parte.cita_id` que la discrepancia **ya
   declara**. Donde la memoria imprime una de esas citas, la discrepancia viaja
   con ella. Es el precedente de `test_cierre_perfil`: una clasificación
   derivada del código no se puede desincronizar; una escrita a mano sí.
2. **El paso** (`PasoDeMemoria.discrepancias`), para las que hablan de un
   **número** y no de un texto. El caso exacto que la obliga a existir:
   `DIS-HR-G-LAUSHEY` habla de `MC_HHD.4.1.1.3.7c#G` —el ancla del símbolo *g*
   dentro del numeral— y el paso de Laushey cita `MC_HHD.4.1.1.3.7c`, el
   numeral. **El mismo sitio del documento con dos ids**: por la vía de la cita
   pasa de largo por un sufijo.
3. **El criterio** (`Criterio.discrepancias`). `DIS-HR-D-MAX` dice que los
   topes de 2.70 / 2.10 / 1.50 m no son normativos sino de catálogo; quien los
   lleva es `criterios_adoptados` y quien los consume es **V9, que devuelve una
   `Verificacion` sin paso**. Sin esta vía no hay por dónde.

**Viaja el id y nunca el texto.** Escribir la discrepancia en prosa dentro de
un campo sería la segunda transcripción que §4.5 prohíbe —y es exactamente
como llegaban las dos que llegaban.

#### 4 · Qué llega hoy a la memoria de C-01, contado

**Ocho**, y las cuatro que el brief nombraba están entre ellas:

| id | estado | por qué vía |
|---|---|---|
| `DIS-AASHTO-GAMMA-EV-12.6.1` | abierta | cita (`MP.2.4.5.3.1#MINIMO`, `AASHTO_LRFD_9.12.6.1#GAMMA_EV_MAX`) |
| `DIS-HR-H-RELLENO-MIN` | abierta c/ hoja | cita (`AASHTO_LRFD_9.12.6.6.3#COBERTURA`) |
| `DIS-HR-D-MAX` | abierta c/ hoja | criterio (`D_max_catalogo`) |
| `DIS-HR-G-LAUSHEY` | abierta c/ hoja | paso (`F6.LAUSHEY`) |
| `DIS-MP-ERRATAS-GAMMA-P` | errata | cita (`MP.T2.4.5.3.1-2`) |
| `DIS-MCHHD-T09-A2-DESPLAZADA` | errata | cita (`MC_HHD.4.1.1.3.6#T09`) |
| `DIS-MCHHD-LAMINA-03-TMC` | errata | cita (`MC_HHD.4.1.1.3.4a`, `MC_HHD.LAMINA_03`) |
| `DIS-HDS5-APENDICE-G` | errata | cita del **fundamento** `F4.FORMA_HDS5` (`HDS5_3ED.TA.1`) |

> **La octava la añadió la auditoría adversarial, y la séptima versión de esta
> tabla no la tenía.** El canal leía solo `citas_textuales` y la Tabla A.1 del
> HDS-5 entra al paso por su `Fundamento`. Es **R-24**, y no era un caso de
> borde: esa tabla da los coeficientes del control de entrada que producen el
> único HW que C-01 publica. Lo que la refutación deja escrito, y vale más que
> la discrepancia recuperada: **llega la discrepancia sobre un numeral en el
> que la memoria APOYA algo, no solo sobre el que ENTRECOMILLA.**

**¿Hay más entre las diez abiertas que toquen un valor que la corrida usa?
No.** Las otras seis —`DIS-HR-CICLOPEO`, `DIS-HR-A807`, `DIS-HR-H-EQ`,
`DIS-HR-CLASE-DE-SITIO-F`, `DIS-HR-30M-VS-100FT`,
`DIS-HR-VIA-DE-LA-LICUEFACCION`— son del cabezal o de la Fase 8, que
`--alcance perfil` difiere enteras. En una corrida de expediente sí llegan, y
por la misma vía: `clase_sitio` y `F_pga` las declaran.

#### 4-bis · `DIS-HDS5-EDICIONES` sigue RESUELTA, y por qué

La misma auditoría propuso que está mal clasificada: las dos ediciones del
HDS-5 **conviven hoy en `normas/`** —declaradas con `Fuente.convive_con`— y la
que se llama «si» imprime 29 donde el proyecto usa 19.63, de modo que se
parecería a `DIS-MP-KAE-SIGNO`, que es `ERRATA_DE_IMPRENTA` y sí llega.

**No se reclasifica, y el argumento es el criterio de `viva` leído literal:**
quien abra el PDF **por donde la memoria lo manda** encuentra lo que la memoria
dice. La memoria cita `HDS5_3ED.3.1.4#K`, la 3.ª edición, que imprime
«KU = 29 in English Units (19.63 in SI)» — el 19.63 que el código usa. Ahí no
hay nada que defender. En `DIS-MP-KAE-SIGNO` es al revés: la página que la
memoria cita imprime un signo menos y el código usa el más, de modo que el
revisor que la abra encuentra una contradicción. Las dos formas se parecen y
no son la misma: una es un conflicto **entre documentos que el proyecto ya
eligió**, la otra es un conflicto **con la página que la memoria señala**.

Lo que la auditoría sí midió y conviene guardar: si algún día se declarara
viva, **seguiría sin llegar** por el mismo agujero de R-24 —su ancla
`HDS5_3ED.3.1.4#K` entra por el `Fundamento` `F4.CONTROL`, no por comillas—, y
eso ya está cerrado. Y midió el efecto por si alguien lo necesita: con 29
imperial, `HW_salida` de C-01 pasaría de 0.568 a 0.577 m y el margen entre los
dos controles se estrecharía de 0.021 a 0.012 m, **sin cambiar el veredicto**
—sigue gobernando la entrada con 0.589 m—.

#### 5 · Lo que abrir el canal destapó: nueve anclas rotas (**R-18**)

**Nueve de las 38 `Parte.cita_id` del registro nombran una cita que nadie
transcribió.** El campo se documenta como «ancla al registro» y en nueve casos
no ancla en nada. **Por qué no lo vio nadie:** la validación del registro mete
estos ids en el conjunto de `referenciadas` —para que una cita no cuente como
huérfana— y **nunca comprobó que existieran**. Un id que solo sirve para
excusar a otro de estar huérfano no se comprueba jamás. Se destapó al darles
el primer consumidor de verdad, y la primera generación de la memoria reventó
con `KeyError: no hay cita «ASTM_A760.T1#DIAMETROS»`.

No se cierra inventando nueve citas: transcribir una es leer el PDF y
verificar numeral, página impresa y texto literal. Lo que se hace es lo que
este proyecto hace con toda migración a medias —dejarla **visible y con
trinquete**—: la memoria imprime «cita anunciada y NO transcrita al registro»
en vez de un ancla rota.

#### 6 · `ResultadoPunto.D` fuera, y los once consumidores

C7 añadió `seccion` sin tocar `D` y cerró con una invariante de doble sentido
las dos puertas por las que podían divergir. Era correcto **mientras
convivieran**, y no resolvía el fondo: **un `D` coherente sigue siendo media
geometría**. De «0.90» no se recupera si el marco era de 1.20 o de 2.00 m de
luz, y la luz es la mitad que gobierna la capacidad.

Movidos: siete sitios de M11 (titular, HW/D, tabla de iteraciones, los dos
textos de «último escalón evaluado», tabla de diseño, CSV resumen), cuatro de
la CLI (`_fase_8`, las dos claves del JSON, el volcado de texto),
`CompatibilidadGeometrica.D`, `PasoDiseno.D`, los tres `MD._motivo_*`, y —de
propina, porque `_fase_8` los alimentaba con `resultado.D`— `M5.cota_clave` y
`M5.altura_relleno_sobre_clave`, que eran los otros dos escalares del
inventario. `Material.D_max` **conserva el nombre** (V9 y el reporte lo
consumen); su rótulo pasa a «dimensión máxima de catálogo».

`ResultadoPunto.y_sobre_D` **conserva el nombre y ahora lo declara**, como ya
hacía `Geometria.y_sobre_D`: «y/D» es como la Sec. 4.1 y el HDS-5 nombran la
relación de llenado, y la `D` del nombre es la de la **fuente**; el
denominador es `seccion.altura`.

#### 7 · Dos guardias que estaban en verde sobre un hueco

Las dos son de la misma familia que el `FACTOR_MURO_TABLA` de `CLAUDE.md`: un
test satisfecho por lo que no llega a mirar.

- **R-19.** `test_M11_no_calcula_y_sobre_D` excluía `ast.Attribute` a la
  izquierda de la división — y `hidraulica.HW / resultado.D`, que estuvo en
  `_tabla_diseno` **sobreviviendo a la corrección de SIS-A-07**, tiene
  exactamente esa forma. La exclusión existía para dejar pasar rutas de
  `pathlib`; se cambia por la lista cerrada de atributos que de verdad son
  rutas, y se añade el test que le da la expresión exacta y exige que la
  marque.
- **R-20.** El barrido de literales de las plantillas emparejaba cada marcador
  `%%nombre` con el **siguiente** —el patrón exigía dos `%%` y el marcador no
  lleva cierre—, de modo que **la mitad del cuerpo de la plantilla de perfil
  no se miraba nunca**. Lo destapó añadir un marcador, que cambió los
  emparejamientos.

#### 8 · La GUI

El tablero de puntos decía «D (m)» y leía `resultado.D`: dos marcos de
1.20 × 0.90 y 2.00 × 0.90 salían los dos «0.90». Ahora dice «Sección».

Y **uno de los siete criterios de la Familia C no cabía por la ventana**:
`secciones_cajon_normalizadas` es la serie de pares (B, H), y
`_interpretar_valor_declarado` solo tenía dos ramas —número o texto—, de modo
que lo tecleado volvía como **cadena**, la guardia de `criterios_adoptados` la
aceptaba (no valida la forma) y el bucle de MD se detenía después con un
`DatoInvalidoError` correcto **y sin salida**. La ventana ofrecía el campo y
por el campo no cabía el valor. Se añade la rama de literal estructurado, que
**solo se toma cuando el texto abre con `[`, `(` o `{`** —cosa que ningún
decimal escrito con coma hace—, de modo que la divergencia declarada con la
CLI (el `'1,5'` que `ast.literal_eval` leería como tupla) **sigue intacta** y
tiene su propio test.

**Y un aserto obsoleto dentro de un test que se salta (R-21).** El de ventana
real afirmaba que el tablero muestra exactamente dos criterios pendientes, y
son **tres** desde que la Familia C entró en el CSV de perfil. **Un test
saltado no defiende su aserto.** Corregido; y **no verificado por ejecución**,
porque en este contenedor no hay `tkinter` en ningún intérprete.

#### 9 · Línea base: qué se movió y qué no

**Cuatro de los trece archivos vienen byte a byte idénticos**
(`cli_expediente.txt`, `cli_rama_error.txt`, y ningún número de los otros
nueve se movió). Contado sobre los tres JSON hoja a hoja: **cero números
movidos**. Lo que cambia son seis cosas, todas nombrables:

1. el SHA1 de `criterios_adoptados.py` en la trazabilidad (el archivo cambió);
2. el bloque de discrepancias, nuevo;
3. la tabla de iteraciones: `D (m)` → `Sección`, y cada celda `0.90` → `Ø 0.90 m`;
4. el titular: `Diametro adoptado D = 0.90 m interior (tope de CATALOGO
   adoptado: …)` → `Seccion adoptada Ø 0.90 m (interior) — dimension maxima de
   CATALOGO adoptada: …`;
5. la cabecera y las celdas del cuadro resumen, en HTML y en CSV
   (`D_m` → `seccion`, `D_max_material_m` → `dimension_max_catalogo_m`);
6. las líneas de discrepancia en los pasos y en las fichas de criterio.

**Y un cambio de PRESENTACIÓN que conviene decir en vez de dejar que se lea
como un número movido:** en el volcado de texto de la CLI, `D = 0.900 m` pasa
a `Ø 0.90 m` — **tres decimales a dos**. `cli._fmt` imprimía con tres por
defecto y `Seccion.etiqueta()` fija dos, declarados en su docstring como
presentación. Dos decimales es lo que corresponde a un catálogo que avanza en
escalones de 0.15 m; el valor almacenado no cambia.

#### 10 · Balance del plan entero

**Lo que el plan entrega.** Un punto de Familia C sale de `--alcance perfil`
con sección de marco adoptada, las once verificaciones de perfil con veredicto
real, la geometría amarrada al perfil, la protección de salida, y una memoria
que dice de dónde sale cada número, contra qué se comparó, con qué carácter lo
escribe su fuente, qué eligió el proyectista y entre qué — y, desde C8, dónde
el proyecto **leyó** sus fuentes cuando dicen cosas distintas.

**Lo que no entrega, y está declarado en §13.** VC1 —que es la verificación
que de verdad gobierna a la Familia C—, el diseño estructural del pórtico, el
predimensionamiento del cabezal, y la elección de tipo a partir del suelo de
fundación. Ninguna de las cuatro se abrió, y ninguna se cerró en silencio.

**Deuda medida que queda.**

- **R-17: 14 anclas del manifiesto** por mención ambigua (C7 bajó de 17 a 14).
  Cada una se cierra por separado; el trinquete avisa si aparece una decimoquinta.
- **R-18: 9 `Parte.cita_id`** sin transcribir, con trinquete y visibles en la
  memoria.
- **El `collected = 1538` de `CLAUDE.md` está desactualizado desde C1**, y hoy
  es **1703**. La constitución sigue diciendo 1538 y su tabla de cuatro
  configuraciones sigue dando los pares de entonces. **No se corrige aquí**
  porque `CLAUDE.md` es la constitución del proyecto y no un archivo de esta
  familia; se reporta, que es lo que C6 y C7 ya hicieron y lo que hace que
  esta sea la **tercera** sesión que lo dice sin que nadie lo mueva. La regla
  que **sí** se mantiene en pie es la que no depende del entorno:
  `collected = passed + skipped`.
- **La tensión T8 entre «no commitear en rojo» y «manifiesto aparte» ha
  ocurrido ya CINCO veces** —la quinta, en el commit de la refutación—, y
  conviene decirlo con ese número. Las dos
  reglas son incompatibles por construcción: el manifiesto ancla
  `archivo:línea`, de modo que **cualquier** cambio de código lo desincroniza,
  y si su regeneración va en un commit aparte y posterior, el commit de
  contenido queda **necesariamente en rojo** en los cuatro tests de
  `test_manifiesto_citas.py`. No hay orden que salve las dos: regenerar antes
  del cambio no tiene sentido, porque el manifiesto describe el código que
  todavía no existe. Lo que se hace —y lo que se ha hecho las cuatro veces— es
  dejar el rojo acotado a **un solo commit** y decirlo. Cerrarla de verdad es
  una de dos: que el manifiesto deje de anclar por línea, o que la regla del
  commit aparte admita esta excepción por escrito. **Ninguna de las dos es de
  la Familia C**, y por eso se reporta en vez de decidirse aquí.
- **El hueco de T11 mira el `caracter` de la cita y no de qué trata.** Medido
  en C7 sobre los 25 `Fundamento` del registro: ocho tienen el verbo sostenido
  **solo por rótulos**; de esos, seis tienen verbo `DEFINE` —donde un título de
  tabla **es** la cita correcta— y dos tienen verbo fuerte. De los dos, uno es
  legítimo (`F5.V3`: el rótulo es «TABLA Nº 10: Velocidades máximas
  admisibles» y el paso verifica una velocidad contra un máximo) y el otro era
  el defecto que C7 cerró (`F5.V7`). **Hoy muerde cero veces**, y el hueco
  sigue ahí: un `Fundamento` con verbo fuerte sostenido por una cita que no
  habla del asunto pasa igual, siempre que el `caracter` encaje. Cerrarlo es
  tocar `registro.py`, que no es de esta familia.
- **El verificador ancho muere, y van 4 de 10.** C7 lo midió —3 de 6— y dejó la
  mitigación escrita: *un verificador por mensaje, encargo de una pregunta*. C8
  la ignoró justo en su cierre —nueve frentes en un encargo— y el agente murió
  sin notificación, sin error y sin salida parcial. Relanzado **estrecho**
  volvió en 8 minutos **y refutó la sesión**: encontró **R-24**, que es la
  discrepancia sobre la tabla que produce el HW gobernante de C-01. La medición
  nueva, que C7 no podía hacer: **quien lanza el agente tampoco distingue la
  ausencia de resultado de la ausencia de hallazgo** —C8 reportó «sigue
  corriendo» dos veces sobre un agente ya muerto—, y lo que lo detectó fue que
  el usuario preguntara. La señal válida sigue siendo `ListAgents` sin el
  agente más ausencia de notificación; nunca el tamaño ni la fecha del archivo
  de salida.

### 16.16 · VC1 — la verificación que gobierna a la Familia C, y la mitad que no cierra

Fuera del alcance del plan C0–C8: §13 la declaraba como deuda porque faltaba el
dato. El dato llegó —levantamiento propio de los seis cruces del corredor, con
cota de fondo, sección trapecial medida y coronación por punto— y con él la razón
del diferimiento dejó de sostenerse.

#### 1 · La verificación normativa dijo que NO, y eso cambió el diseño

El encargo daba por bueno el numeral: «se adopta 0.50 m, extremo superior del rango
0.30–0.50 del MC-HHD 4.1.1.4.1-e, mismo criterio ya usado para el resguardo sobre el
nivel de anegamiento». Verificado contra el PDF, **dos de las tres premisas eran
falsas y la tercera es la que decide la etiqueta**:

| Premisa del encargo | Medido |
|---|---|
| el rango 0.30–0.50 está en el num. 4.1.1.4.1 e) | **CIERTO**, literal y en texto corrido |
| «mismo criterio ya usado para el resguardo sobre el nivel de anegamiento» | **FALSO**: `4.1.1.4.1` no aparece en ningún archivo del repositorio, y `anegamiento` tampoco. No había tal uso previo |
| el numeral gobierna el borde libre de un canal | **FALSO**: el apartado cuelga de **«4.1.1.4  BADENES»** y su datum superior es la **superficie de rodadura** |

Y el barrido que lo cierra: **«borde libre» aparece en CUATRO páginas de las 225
del Manual, y dos son el índice.** Las otras dos son el num. 4.1.1.3.7 b)
(alcantarillas, relativo: ≥ 25 % de la altura del barril) y el 4.1.1.4.1 e)
(badenes, absoluto: 0.30–0.50 m contra la calzada). **El Manual no fija borde libre
para un canal.** Tampoco aparecen «faja marginal» ni «terceros» en ninguna página.
Queda como `AfirmacionNegativa` (`citas.SIN_BORDE_LIBRE_DE_CANAL`), que es lo que
autoriza a adoptar en vez de citar.

La palabra «canal» sí aparece junto al borde libre, **una vez**, y es la trampa:
`4.1.1.4.2 Diseño hidráulico` dice «se idealizará el badén **como un canal
trapezoidal**». Ese canal es una idealización de cálculo del badén, no el sujeto del
apartado anterior. Tomarla por el sujeto es exactamente el error que la nota de
`citas.py` existe para impedir.

#### 2 · Por qué `[A]` y no `[N→]`, que es el vecino con el que se confunde

El precedente de `[N→]` en el archivo es `resguardo_HW_subrasante`: un numeral que
regula el freático, aplicado por analogía a un nivel de avenida. Allí, **concedida
la analogía, la fuente determina el número** —la tabla del 4.5.4 entra con el CBR y
da 0.60 / 0.80 / 1.00 / 1.20—. Aquí no: concedida la analogía, la fuente sigue dando
una **banda** y ninguna regla para elegir dentro de ella. Son **dos saltos y no uno**,
y el de afuera es una elección. `[N→]` la escondería; `[A]` la publica con su ventana.

El reparto queda como CLAUDE.md lo escribe para `F_PGA_TABLA` / `'F_pga'`: la banda
es `[N]` (`constantes_normativas.BORDE_LIBRE_BADEN_RANGO_M`) y cuál valor aplica a
esta obra es `[A]` (`criterios_adoptados['borde_libre_canal_m']`).

**El signo va escrito en la ventana**, por la misma razón que en `espesor_pared_cajon`:
el borde libre se **resta** de la coronación, de modo que moverlo hacia 0.50 **acerca**
el punto al incumplimiento. Es la dirección contraria a la de la adopción de riesgo de
la Tabla Nº 02, donde adoptar el máximo recomendado afloja.

#### 3 · El `Fundamento` dice RECOMIENDA, y podía haber dicho OBLIGA sin que nada fallara

El apartado lleva **dos oraciones de carácter distinto**: «debe contemplar mantener un
borde libre mínimo» es EXIGENCIA, y «se recomienda adoptar valores entre 0.30 y 0.50m»
es RECOMENDACIÓN. Colgar `F5.VC1` de la primera habría pasado **T11 sin una queja**
—T11 mira el `caracter` de la cita, no de qué trata— y habría impreso el 0.50 con
fuerza de exigencia sobre un canal. Es el mismo agujero estructural que C7 midió en
`F5.V7`, aquí cerrado a propósito: dos citas, el verbo colgado de la que lleva el
número, y un test que lo fija
(`test_vc1_no_presenta_su_umbral_como_exigencia_sobre_un_canal`).

#### 4 · V5 no aplica en la Familia C, y la sustitución se declara con su resto

V5 verifica que el embalse quede dentro del **derecho de vía**, y esa formulación
presupone agua que se **extiende lateralmente** al remansarse contra el terraplén. En
un paso de canal el agua sube **confinada** entre las dos coronaciones: el ancho no
acota nada y lo que acota es la cota del labio. La preocupación —los terceros— no
desaparece, cambia de dirección, y es la que mide VC1.

**Lo que la sustitución NO cubre, dicho y no omitido:** VC1 mide **en la sección del
cruce** y no acota cuánto se extiende el remanso aguas arriba, donde el canal puede
tener la coronación más baja. V5 tampoco lo cubría —su umbral era un ancho, no una
longitud—, de modo que no se pierde alcance; pero decir que VC1 cierra el hueco entero
sería falso.

#### 5 · El agujero que solo se veía a `--alcance perfil`

Puesta la bifurcación en `M5.verificar`, la suite entera pasaba **y el entregable
seguía sin VC1**. `cli._verificador_perfil` mantiene su propia lista de piezas —vive
aparte a propósito, porque la decisión de DIFERIR es de la corrida— y esa lista
llevaba `M5.v5_remanso` escrito literalmente. Un cruce de canal corrido a
`--alcance perfil`, que es el alcance del entregable, seguía saliendo con «V5
diferida» y sin VC1 por ninguna parte: **la verificación existía y el producto no la
tenía.** Es la trampa de NOR-MEM-01 —cierto sobre el código, falso sobre el producto—
y lo encontró una corrida real, no un test.

La regla de familia vive hoy en un solo sitio, `M5.pieza_del_hueco_de_V5`, y devuelve
**el código además de la pieza** porque los dos llamadores no la tratan igual: para el
de perfil, V5 es DIFERIDA y VC1 es OBLIGATORIA. Diferir VC1 habría dejado pasar el
punto acreditado como alcantarilla de paso sin que nadie mirase el canal, que es el
estado que esta sesión cierra.

#### 6 · Las dos notas de alcance se reescribieron enteras, y por qué no se retiran

`M5.NOTA_ALCANCE_FAMILIA_C` y `cli.DECLARACION_ALCANCE_FAMILIA_C` afirmaban cinco
cosas que dejaron de ser ciertas de golpe: que «esta corrida NO EVALUA ese requisito»;
que VC1 «necesita el nivel de agua de diseño del canal y su borde libre»; que esos
datos «no son columna de la Sec. 1.2 ni los aporta ningún tablero»; que VC1 «queda
DIFERIDA AL EXPEDIENTE»; y que «mientras VC1 no exista» un cumple solo acredita
alcantarilla de paso.

**No se conserva nada de aquel texto y tampoco se borra el bloque.** Dejarlo mintiendo
es SIS-A-03 —un párrafo de alcance que describe un estado que ya no existe se lee con
la autoridad de una declaración—; borrarlo dejaría una memoria en la que un «cumple»
de VC1 se lee como el requisito entero satisfecho. Lo que cambió no es que el bloque
exista: es lo que dice.

#### 7 · Línea base: qué se movió y qué no

**Cero magnitudes.** Con la columna vacía en la fixture, ningún número calculado se
mueve — comprobado extrayendo los números de cada línea cambiada, artefacto a
artefacto. Lo que cambia son cinco cosas y las cinco son declarativas:

| Qué | Dónde |
|---|---|
| el texto de la declaración de alcance y el rótulo de su etapa | los cuatro `cli_*.txt`, los tres `informe_*.json`, las tres `memoria_*.html` |
| `cota_coronacion_canal` en `pendientes_externos` de los cuatro puntos | los tres `informe_*.json` |
| `borde_libre_canal_m` en la lista de criterios | los tres `informe_*.json` |
| una fila **VC1** nueva en «Umbrales normativos y su carácter» | las tres `memoria_*.html` |
| «68 criterios declarados» → «**69**», y los SHA-1 de los archivos | las tres `memoria_*.html` |

Idénticos byte a byte: `memoria_punto_cajon.html`, `resumen_expediente.csv` y
`resumen_perfil_ancho.csv`.

**Y el punto de prueba CON coronación, que es donde se ve el veredicto.** Medido sobre
C-01 con `Q = 0.85`, `S_cauce = 0.004`, fondo medido 36.28 y las declaraciones del
cajón, marco 1.50 × 1.20, control de salida, `HW = 0.695`:

| Coronación | Admisible (coronación − 0.50) | Alcanzado (36.28 + 0.695) | VC1 | El punto |
|---|---|---|---|---|
| **37.48** | 36.980 | 36.975 | **CUMPLE** por **5 mm** | dimensiona |
| **37.30** | 36.800 | 36.975 | **NO CUMPLE** por 0.175 m | `DisenoNoFactibleError`: ningún material candidato cumple la Fase 5 |

Los 18 cm de diferencia entre las dos coronaciones deciden si el cruce es admisible.
Y el contraste que justifica que VC1 exista: en el primer caso **V4 da el MISMO
`obtenido` —36.975— contra un admisible de 38.150**, o sea 1.17 m de holgura, porque
mide contra la subrasante de la vía. VC1 lo aprueba por 5 mm. Las dos miden el mismo
nivel de agua contra dos cotas distintas, y sin VC1 el punto salía con la holgura de
V4 como único margen publicado.

### 16.17 · La cota de SALIDA de un paso de canal — evaluado, medido, no implementado

Pregunta del encargo, planteada como lectura y no como tarea: la cota de salida se
calcula `cota_entrada − S·L`; en un paso de canal el conducto empalma con el canal en
**los dos** extremos y el proyecto tiene ambas cotas medidas, así que si la entrada
entra medida y la `S` viene de otro lado, la salida calculada no coincide con el fondo
del canal aguas abajo «y nada lo reporta».

**«Nada lo reporta» es medio falso, y la mitad falsa es la que importa.**
`M7.g2_cota_salida` ya compara `cota_salida` contra `cota_fondo_receptor` — pero con
`>=`. Medido sobre C-01 (fondo medido 36.28, `S_cauce` = 0.004, `L` = 21.246 m):

| S del conducto | cota_salida | fondo del canal (con `S_cauce`) | desajuste | G2 |
|---|---|---|---|---|
| 0.0040 (= la del canal) | 36.195 | 36.195 | +0.000 | **NO CUMPLE** |
| 0.0035 | 36.206 | 36.195 | +0.011 | CUMPLE |
| 0.0030 | 36.216 | 36.195 | +0.021 | CUMPLE |
| 0.0020 | 36.238 | 36.195 | +0.042 | CUMPLE |
| 0.0005 | 36.269 | 36.195 | **+0.074** | CUMPLE |
| 0.0060 | 36.153 | 36.195 | −0.042 | NO CUMPLE |

Los dos fallos caen en el lado ciego de G2. **Rechaza la geometría correcta**: con el
conducto tendido a la pendiente del propio canal la salida cae exactamente en el lecho
(36.195) y G2 falla, porque el `cota_fondo_receptor` del expediente está puesto a mano
en 36.20 y esos 5 mm no los concilia nadie. Y **acepta en silencio un escalón de 7 cm
hacia arriba** en el fondo de un canal, que no es un empalme.

**Lectura: el chequeo sí, la derivación de `S` no.** Derivar la pendiente de las dos
cotas y la longitud da `(36.28 − 36.20)/21.246 = 0.003766`, un **tercer** valor que no
es ni `S_cauce` (0.004) ni el `S_conducto` que se declare: dos medidas del mismo canal
discrepando un 6 %. Derivar la elegiría en silencio; el chequeo la reporta. Además `S`
es la variable con que se resolvió Manning —mueve `y_normal`, `V` y `HW`—, de modo que
derivarla no es un control sino otro método de diseño; y `L` depende de
`talud_terraplen`, que es `[A]`, así que la pendiente heredaría una adopción del
proyectista.

**Lo que se propondría, y no se hace aquí:** una **VC2** solo de Familia C, junto a G2
y sin sustituirla —G2 sigue sirviendo a A y B como control de entrega por gravedad—,
con la forma `|cota_salida − cota_fondo_receptor| ≤ desajuste_empalme_canal_m`, banda
de dos lados. Con dos avisos que no se pueden omitir al abrirla: (a) la tolerancia **no
la da ninguna norma de `normas/`** —es tolerancia constructiva de un fondo de concreto—,
así que entraría como `[A]` **sin valor** y **bloquearía todo punto de Familia C** hasta
declararse, que es la regla del proyecto y tiene coste; y (b) hay una **homonimia**
debajo: en un paso de canal `cota_fondo_receptor` no es «el fondo de un cuerpo
receptor» sino **el mismo canal aguas abajo**, y el proyecto ya tiene forma para eso
(`constantes_normativas.HOMONIMIA_TW`, que existe por el mismo género de confusión).

### 16.18 · Windows: la suite no era portable, y el eje que faltaba no es el que parece

Primera corrida del proyecto **fuera de Linux**. Reportada sobre este árbol
(`origin/main` = `4f31057`), con Python de Windows, PyMuPDF presente y **tkinter
presente**:

    1725 passed, 2 failed, 4 errors, 1 skipped     (collected 1732)

`1725 + 2 + 4 + 1 = 1732`, de modo que el invariante `collected = passed + skipped`
—el que CLAUDE.md declara como la regla que no depende del entorno— **no se cumplía**,
y ésa es la señal correcta: había fallos y errores, no dependencias ausentes.

**Ninguno era de cálculo.** Los seis salían de dos causas de entorno:

| Sitio | Qué pasaba |
|---|---|
| `test_linea_base.py` (4 **errors**) | la fixture `recien_generada` invoca `subprocess.run(["sh", …])` y en Windows sin Git Bash ni WSL no hay `sh`: `FileNotFoundError` al construir la fixture, que pytest reporta como **error** en los cuatro tests que la consumen |
| `test_seccion_rectangular.py::test_la_via_por_tirante_no_gana_consumidores_sin_declararlos` | el censo construía la clave con `str(ruta.relative_to(raiz))`, que usa el separador del sistema: `src\modulos\M4_control.py` |
| `test_sin_literales.py::test_sis_c_05_el_exento_se_reconoce_por_ruta_y_no_por_nombre` | `barrido()` devolvía la clave con `str(relativa)`, y el test la compara contra `"modulos/dominios.py"` |

Las dos de ruta tenían **la misma cara que un defecto de contenido**: la del censo
acusaba a la vez de «nuevas» y «desaparecidas» a TODAS las llamadas, o sea que se leía
como una violación de la regla vinculante #12; y la de `barrido` se leía como una
exención mal aplicada, que es literalmente lo que SIS-C-05 denuncia. Un fallo de
portabilidad disfrazado del defecto que el test existe para cazar.

#### Lo que se corrigió, y dónde estaba repartido

`as_posix()` en vez de `str()` en las dos claves; `shutil.which("sh") or
shutil.which("bash")` con `pytest.skip` **en la fixture** —un solo punto de decisión
para los cuatro tests, con el mismo motivo— en vez de reventar. Ninguna línea de
cálculo tocada, y el par del entorno de referencia **no se mueve**: 1730 / 2.

Dos cosas que el arreglo destapó y que van dichas porque son del mismo género:

- **La normalización ya existía, repartida en los extremos de la cadena.** `barrido()`
  normalizaba para comprobar la lista de exentos (`str(relativa).replace("\\", "/")`)
  y **un** test normalizaba por su cuenta las claves devueltas
  (`{k.replace("\\", "/") for k in faltas}`). Dos parches locales que, juntos, hacían
  parecer que el asunto estaba resuelto mientras la clave del diccionario —lo que el
  resto de los tests compara— seguía sin normalizar. Se normaliza **una vez**, donde
  se construye la clave, y el parche del test se retira.
- **`test_MD.py::_alcanza_MD` tiene el mismo defecto y NO falla**, que es peor. Es el
  cierre transitivo de imports; su semilla entra escrita con `/` y la recursión añadía
  a `vistos` la grafía del sistema. En Windows un mismo archivo alcanzado por dos vías
  entra al conjunto con dos nombres y **el corta-ciclos deja de cortar**: no da rojo,
  da una recursión que visita de más. Corregido en el mismo cambio.

**Lo que NO se tocó, habiéndolo mirado:** `src/normativa/manifiesto.py:169` construye
un `rel` con `str()`, y **no es un defecto** — ese `rel` solo se usa para leer
(`RAIZ / rel`, que en Windows acepta las dos grafías) y nunca se compara contra un
literal ni se escribe al manifiesto. Igual `test_manifiesto_citas.py:291` y
`test_guardias_de_la_suite.py:293`, donde la clave solo va a un mensaje.

#### El eje nuevo NO es «Windows», y esto es lo que hay que corregir en CLAUDE.md

La tabla de CLAUDE.md tiene **dos ejes y cuatro filas**: PyMuPDF (sí/no) × ventana Tk
(sí/no). La tentación es leer esta corrida como una **quinta fila**, y no lo es: un
Windows con tkinter y con PyMuPDF **ya tiene fila** en esa tabla (la primera). Lo que
esta corrida añade es un **TERCER EJE**, ortogonal a los otros dos:

> **¿hay intérprete POSIX (`sh` o `bash`) en el PATH?**

Y el eje es **el intérprete, no el sistema operativo**: un Windows con Git Bash o con
WSL lo tiene y corre la línea base igual que Linux; un contenedor mínimo de Linux
podría no tenerlo y saltársela igual que Windows. Escribirlo como «Windows» ataría la
tabla a una plataforma cuando lo que la mueve es una dependencia, que es justo el
criterio con que están escritos los otros dos ejes.

Con el tercer eje la tabla pasa de 2×2 a **2×2×2 = ocho** configuraciones. Las cuatro
nuevas —las de `sh` ausente— restan los mismos **4** tests a `passed` y se los suman a
`skipped`, sin mover `collected`. Sobre este árbol:

**Las cuatro casillas que faltaban por medir se midieron, y el par se dice SIEMPRE con
su árbol.** Un par no significa nada fuera del árbol donde se tomó: basta añadir un
test para moverlo, y en esta misma familia se añadió uno. Sobre `f56a555`, que es el
árbol en que se cerró la ventana de criterios y donde `collected` valía **1732**:

| PyMuPDF | Ventana Tk | `sh` en PATH | `passed` | `skipped` | procedencia |
|---|---|---|---|---|---|
| sí | no | sí | 1730 | 2 | medida — contenedor de desarrollo, árbol `4f31057` |
| sí | no | no | 1726 | 6 | medida — el mismo árbol, PATH recortado a un directorio vacío |
| sí | sí | sí | **1731** | **1** | medida — mismo contenedor tras instalar `python3-tk` y `ttkbootstrap` |
| sí | sí | no | **1727** | **5** | medida — **en el Windows del proyectista**, reportada por él |

Las dos en negrita nacieron derivadas y ésta es su medición. Coinciden con lo que la
aritmética predecía, y eso es lo único que una derivación puede aspirar a demostrar:
que no se equivocó. No la convierte en medición retroactivamente.

- **`sí / sí / sí` = 1731 / 1.** El test de ventana real dejó de saltarse en cuanto el
  contenedor tuvo con qué levantar un `Tk`. Era la fila de la que esta misma sección
  decía «hay que correrla ahí para escribirla como tal»; se corrió.
- **`sí / sí / no` = 1727 / 5.** La midió el proyectista en su Windows. No es un
  detalle de quién tenía la máquina: **en este contenedor esa fila NO SE PUEDE MEDIR**,
  y la razón es que los dos ejes no son independientes aquí. El sondeo de ventana de
  `_interprete_con_ventana` envuelve al intérprete en `xvfb-run`, y `xvfb-run` **es un
  script de shell**: al quitar `sh` del PATH para apagar el eje de la línea base se
  apaga también el de la ventana, y lo que se mide es `no / no`. En Windows la ventana
  no necesita servidor X, de modo que allí los dos ejes sí se separan. La única máquina
  del proyecto que puede tomar esa medición es aquélla.

#### El árbol de esta sesión: `collected` sube a 1744

Los pares de arriba **no se reescriben**: son medidas de `f56a555` y siguen siendo
ciertas de `f56a555`. Esta sesión añadió **doce** tests y `collected` pasa de 1732 a
**1744** — uno de selección real del `Treeview`, cinco del motor de declaración al pisar
un valor de archivo, cuatro del bloque de pisados en la memoria y dos del cuarto estado
de la GUI:

| PyMuPDF | Ventana Tk | `sh` en PATH | `passed` | `skipped` | procedencia |
|---|---|---|---|---|---|
| sí | sí | sí | **1743** | **1** | medida |
| sí | no | no | **1737** | **7** | derivada del delta conocido |
| sí | sí | no | 1739 | 5 | derivada (no medible aquí: ver `xvfb-run` arriba) |
| sí | no | sí | 1741 | 3 | derivada |

Solo **uno** de los doce depende de la ventana; los otros once corren en cualquier
configuración. De ahí que la columna «Ventana Tk = no» siga restando **2** —el de la
corrida de perfil y el de la selección— y no doce.

`collected` se mantiene en 1744 en las cuatro, que es la comprobación que no depende de
ninguna: si `passed + skipped` deja de dar `collected`, hay un fallo o un error de
recolección y no una dependencia ausente.

**CLAUDE.md no se corrige aquí**, por lo mismo que las tres sesiones anteriores no
corrigieron su `collected = 1538` (hoy 1732): es la constitución del proyecto y no un
archivo de esta familia. Se reporta, y con esto van **cuatro** sesiones diciéndolo. Lo
que esta añade a la deuda es que ya no es solo que los números estén viejos: la **forma**
de la tabla se quedó corta, porque le falta un eje.

### 16.19 · I3 — los tres residuos: A.8 verificada, D-9 al canal, fichas del cajón medidas

Sesión I3 (2026-09-13), commit «cierre(I3)». Cierra los tres abiertos que esta bitácora
arrastraba desde C2 (§16, entrada de C2: D-9, `ke_entrada` del cajón, y la «pág. impresa
A.8» inferida) más el cabo que I2 dejó anotado (la vía 2 del canal sin usuario de
producción).

#### 1 · La página A.8: verificada como inferencia, y la nota decía «cuatro apaisadas» donde el tramo sin folio son seis páginas

`verificador-normativo`, sobre `normas/hif12026.pdf`, método declarado por afirmación
(texto extraído con coordenadas + render de la página entera, los cuatro bordes):

- **PDF 197 no imprime folio en ningún borde.** La página está almacenada apaisada de
  forma nativa (rect 792×612, `rotation=0`), de modo que la extracción de texto no pierde
  nada por rotación. C2 (render del pie) y C3 (rango vertical del texto) quedan
  **confirmadas por una tercera vía**.
- Folios vecinos leídos: **A.5@194, A.6@195, A.7@196**; PDF 198–201 sin folio; **B.1@203**
  tras la portadilla del Apéndice B. La cadena «A.8» no aparece en ninguna página del PDF.
- **Veredicto: CORRECTO-INFERIDO.** Ningún esquema consistente con los folios impresos
  puede asignar a PDF 197 otro número; la única lectura alternativa no es otro folio, es
  «sin folio». `pagina_impresa` se queda en «A.8» — es el valor que la regla de paginación
  de T6 predice — y la nota de `HDS5_3ED.TA.1` pasa de «inferida, no leída» a «inferida,
  no leída, y VERIFICADA como la única asignación consistente», con el método escrito.
- **La imprecisión que la verificación destapó:** la nota decía «las cuatro páginas
  apaisadas de tablas del apéndice van sin numerar». Entre A.7@196 y B.1@203 van **seis**
  páginas sin folio, y no todas apaisadas: las tres apaisadas de tablas (197–199), la
  **vertical** de las Tablas A.4–A.6 (200), la en blanco (201) y la portadilla del
  Apéndice B (202), que por regla del documento nunca folia. Corregido en
  `citas.HDS5_TA1.nota` y en el `donde_leerlo` de `T_HDS5_A1`; la sustancia (197 sin
  folio) no cambia. *(La primera redacción de esta entrada decía «cinco», contando sólo
  el Apéndice A sin decirlo — la auditoría adversarial la remidió y aquí queda el
  recuento con su tramo declarado.)*
- Con esto **R-11 se cierra**: el campo ya no afirma una lectura — la nota que viaja con
  él declara la inferencia y su verificación. D-10 (la v8 escribe «pág. A.8» como si fuera
  una lectura, en dos sitios) sigue abierto contra la v8: es de la v8, no del registro.

#### 2 · D-9 registrada: `DIS-HR-FORMAS-HDS5`, y la vía 2 del canal gana su primer usuario de producción

- **Registrada** en `src/normativa/discrepancias.py` como `DIS-HR-FORMAS-HDS5`,
  `ABIERTA_CONTRA_HOJA_DE_RUTA`, con sus dos partes: la de `hoja_de_ruta` (remedida en I3
  sobre la v8 vigente: «Forma» aparece TRES veces y las tres son «Forma 1»; «Forma 2» no
  aparece nunca; «las dos formas» nombra dos veces a las RAMAS) y la de `HDS5_3ED`
  anclada en `HDS5_3ED.TA.1`.
- **Declarada en el paso `de_forma` de `M4._pasos_hidraulicos`**
  (`discrepancias=("DIS-HR-FORMAS-HDS5",)`): habla del NÚMERO que ese paso sustituye — la
  forma de la ecuación, la Magnitud «Equation Form» — que es el caso exacto para el que
  `PasoDeMemoria.discrepancias` existe. El cabo de I2 queda cerrado y FIJADO:
  `test_la_via_del_paso_tiene_usuario_de_produccion` falla si el paso deja de declararla
  sin reemplazo censado.
- **Llega además por la vía 1**, y se dice para que nadie lo lea como redundancia
  accidental: su parte ancla en TA.1, que toda corrida que dimensiona imprime por el
  `Fundamento` `F4.FORMA_HDS5` (el cierre de R-24). La declaración en el paso no depende
  de esa casualidad — si el fundamento cambiara sus citas, la discrepancia sigue viajando
  con el valor del que habla. `test_la_discrepancia_llega_por_la_cita_del_FUNDAMENTO`
  fija las dos llegadas.
- **Por qué NO se corrigió la v8 en esta sesión, teniendo la verificación a mano:**
  corregirla pasa D-9 a `RESUELTA`, y la guardia de `paso()` expulsa lo resuelto del canal
  — el mismo movimiento por el que `DIS-HR-G-LAUSHEY` dejó de declararse en I2, que es
  exactamente lo que dejó la vía 2 sin usuario. El mandato de I3 era el contrario
  («D-9 registrada», el cabo cerrado), así que la corrección queda DIFERIDA CON PAQUETE,
  no olvidada. La memoria, mientras tanto, declara la discrepancia en toda corrida que
  dimensiona: la tercera obligación de CLAUDE.md («dejar dicho que la hoja de ruta sigue
  mal») está cumplida por el canal.

**El paquete de corrección de la v8** (la sesión que lo aplique: editar con nota
«Corregido (…)», pasar `DIS-HR-FORMAS-HDS5` a `RESUELTA` con su parte en pretérito, y
retirar `discrepancias=(...)` del paso `de_forma` EN EL MISMO COMMIT — decidiendo ahí el
reemplazo de la vía 2 o censándola sin usuario):

1. **§4.2, bloque «Régimen no sumergido (q\* ≤ 3.5), Forma 1:»** — añadir tras la ec.
   (A.1) el bloque de la Forma 2: `HW_i/D = K·(q*)^M` (ec. (A.2), SIN `H_c/D` y SIN
   `K_s·S`), y la regla de selección: la Tabla A.1 trae una columna **«Equation Form»**
   con valores 1 y 2, fila por fila; cuál aplica lo fija la carta, no el proyectista.
   Decir que las tres configuraciones circulares que la §4.2 tabula (filas de las
   Cartas 1 y 2 — la auditoría corrigió el «tres cartas» de la primera redacción) son
   todas Forma 1 — por eso la omisión no se notaba en las Familias A y B — y que del
   cajón sólo la Carta 8 es Forma 1 (Cartas 9–12: Forma 2). Citas verificadas que lo sostienen: `HDS5_3ED.A.2`
   (num. A.2/A.2.1, pág. impresa A.2 / PDF 191), `T_HDS5_A1` (Tabla A.1, PDF 197, columna
   `equation_form` transcrita a método AMBOS), `HDS5_3ED.A.3#FORMAS`.
2. **Nota de la transición** («no entre las dos formas evaluadas en el q\* real») —
   sustituir «formas» por «RAMAS»: colisiona con el término «Equation Form» del HDS-5.
3. **Nota de MAT-D10** («llevan las dos formas a devolver HW_i/D negativo») — el mismo
   cambio «formas» → «ramas», y condicionar el umbral del signo que ya dice «para la
   Forma 1» dejando claro que bajo Forma 2 el término `K_s·S` no existe en la rama no
   sumergida (K_s entra sólo por la rama sumergida, ec. (A.3), común a las dos formas).
4. **§4.2.1, «Requisito de programación: la Forma 1 necesita H_c»** — añadir la mitad
   que falta: la Forma 2 NO usa `H_c` en control de entrada (el crítico se resuelve igual
   porque lo necesita `h_o` del control de salida, y sólo para eso).
5. Las constantes `K, M, c, Y` de la tabla de configuraciones de §4.2 — decir que `K` y
   `M` están ajustadas CADA UNA a su forma (dos regresiones distintas): con la v8 actual,
   quien implemente el cajón copiará la (A.1) y le cambiará las constantes, y el HW le
   saldrá **MAYOR que el real** — el `H_c/D` espurio domina por dos órdenes al `K_s·S`
   que resta (+91 % medido sobre el marco de la línea base, Carta 10 esc. 1) —:
   sobrediseño y falsos no-factibles con sus deltas de rasante inventados. **OJO: este
   punto decía la dirección contraria** («el HW sale menor, lado no conservador»,
   heredado de la fila D-9 de C2/C3) **hasta que la auditoría adversarial de I3 lo
   refutó con ese número**; la dirección corregida vive en
   `DIS-HR-FORMAS-HDS5.efecto_si_se_sigue_la_otra` y en `F4.FORMA_HDS5`.

#### 3 · `ke_entrada_cajon`: la ficha estaba completa; lo que faltaba era FIJAR la detención

- **Ficha confirmada declarable** (C7 la dejó completa): concepto, fuente (Tabla C.2,
  bloque «Box, Reinforced Concrete», pág. impresa C.6 / PDF 216, transcrita en
  `T_HDS5_C2`), sensibilidad simbólica (los dos extremos del bloque, 0.2 y 0.7, con el
  0.229 m de carga entre ellos a V = 3 m/s), `resolucion=DeTabla` emparejada con
  `embocadura_cajon`, `nivel=NIVEL_PERFIL`. El valor NO se eligió: es elección del
  proyectista y sigue en `None`.
- **Comportamiento con el criterio vacío, medido sobre el pipeline** (las declaraciones
  de la línea base menos el ke): el punto de cajón termina con `resultado=None` y
  `Bloqueo(tipo='CriterioPendienteError', criterio='ke_entrada_cajon', etapa='material y
  diametro (bucle de MD)')` — detención declarada, ningún default, y en particular NO
  hereda el 0.5 de `ke_entrada` de tubo (la trampa de la regla vinculante #11: el número
  coincide para el cabezal a ras y un default jamás fallaría ruidosamente). Fijado en
  `test_sin_ke_declarado_el_marco_se_detiene_y_no_hereda_el_del_tubo`.
- La declarabilidad desde la ventana real ya estaba fijada bajo Tk: el smoke de
  `test_gui_contrato` declara los siete del cajón «por el camino del ratón»,
  `ke_entrada_cajon` incluido.

#### 4 · Los nueve criterios de perfil sin valor, medidos y censados

`ca.criterios_de_perfil_sin_valor()` devuelve HOY nueve (el plan decía «hoy 9 — mide»:
medido, son nueve). Los nueve tienen ficha completa — concepto, justificación, fuente,
sensibilidad, resolución, nivel — y el censo queda FIJADO con igualdad exacta en
`test_todo_criterio_de_perfil_sin_valor_tiene_ficha_declarable`, que además extiende la
exigencia de ficha a los dos que NO son [A] y quedaban fuera de la guardia de
`_verificar_nivel` (`ke_entrada_cajon` [C], `n_manning_cajon` [N→]).

| criterio | clasificación I3 |
|---|---|
| `embocadura_cajon`, `ke_entrada_cajon`, `n_manning_cajon`, `n_celdas_cajon`, `secciones_cajon_normalizadas`, `espesor_pared_cajon`, `cobertura_minima_cajon` | **Declarables desde la ventana normativa** — elección del proyectista, ficha completa, camino del ratón probado bajo Tk |
| `TW_receptor` | Espera un DATO que este software no produce: el nivel del cuerpo receptor (ANA / Junta de Usuarios, o medición). **Pero la declaración del criterio no es ese dato**, y la primera redacción de esta celda lo confundía (lo señaló la auditoría): lo que se declara es el **ESCENARIO** (resolución `Libre`, ventana de escenarios en su ficha — mecánicamente declarable HOY), y cuando el dato exista **no se declara este criterio**: entra por `cota_TW` o por Manning con `seccion_receptor`, y el criterio queda por su `reemplazado_por` |
| `homogeneidad_serie_fen` | Espera el análisis de homogeneidad de la serie hidrológica — este software no hace hidrología. Declarable en cuanto el estudio exista |

#### 5 · Línea base y manifiestos: el diff, declarado

Regenerados con `regenerar.sh` y `python3 -m src.normativa.manifiesto --escribir`. El
diff completo: las cuatro memorias de la línea base ganan `DIS-HR-FORMAS-HDS5` en su
bloque «Discrepancias declaradas que toca esta corrida» (la de perfil, la ancha, la de
expediente y la traza del punto de cajón), y el manifiesto del registro recoge la
discrepancia nueva y las dos notas reescritas (A.8). **Ningún número de cálculo se movió
en los dorados.**

#### 6 · Auditoría adversarial: dos CIERRA, dos CIERRA EN PARTE — y una dirección refutada

Lanzada sobre el conjunto antes de fusionar, como manda el plan. Veredicto por pieza, y
lo que cada residuo obligó a corregir (todo corregido en este mismo commit):

- **A.8 — CIERRA EN PARTE, residuos corregidos.** (1) La celda histórica de la bitácora
  de C2 (§16.5) conservaba la frase «cuatro páginas apaisadas» ya divergente — se dejó
  con su anotación de época, igual que se había hecho con la fila D-10, porque la defensa
  «la historia no se toca» se estaba aplicando de forma inconsistente. (2) El recuento
  «cinco páginas sin folio» estaba acotado al Apéndice A sin decirlo: el tramo entre
  A.7@196 y B.1@203 son SEIS (la portadilla del Apéndice B, 202, tampoco folia). Nota de
  la cita, `donde_leerlo` y esta entrada, remedidos.
- **D-9 — CIERRA EN PARTE, con un campo REFUTADO y corregido.** El registro, el canal,
  el censo y la fidelidad de las partes quedaron verificados al dígito (la auditoría
  remidió la v8 y las 18 filas de `T_HDS5_A1` contra el PDF). Pero
  `efecto_si_se_sigue_la_otra` heredó de la fila D-9 de C2/C3 una dirección FALSA: decía
  «HW menor que el real, lado no conservador» y la copia naive de la (A.1) con constantes
  de Forma 2 da HW **mayor** (+91 % sobre el marco de la línea base: 3.047 m frente a
  1.592 m — el `H_c/D` espurio domina por dos órdenes al `K_s·S` que resta; para
  invertir la dirección haría falta `S > 2·H_c/D`, fuera incluso de
  `dominios.S_CAUCE_MAX`). Corregidos: el campo del registro, el
  `que_pasa_si_no_se_hace` de `F4.FORMA_HDS5` (que repetía la misma frase y la memoria
  imprime), la fila D-9 de §15.8(d), el punto 5 del paquete de corrección de arriba, y
  los dorados regenerados. También el «tres cartas circulares» → tres configuraciones
  de las Cartas 1 y 2.
- **ke_entrada_cajon — CIERRA.** La auditoría buscó el camino de herencia del 0.5 de
  tubo y no existe: la cadena `criterio_ke_de` → `resolver_control` → `control_salida`
  está fijada por tests y la fila declarada del fixture (0.4 ≠ 0.5) hace la herencia
  detectable por valor. Residuo declarado sin acción: la medición de la corrida entera
  vive en el docstring del test nuevo, no como test propio.
- **Censo de fichas — CIERRA**, con la celda de `TW_receptor` reescrita: atribuía al
  dato externo el papel que la ficha reserva al reemplazo (arriba, ya corregida).

#### El árbol de esta sesión

Tres tests nuevos (`collected` +3): el usuario de producción de la vía 2, la detención
sin ke, y el censo de fichas de perfil. Suite local sobre este árbol: **1863 passed,
4 skipped (= 1867 collected)**, con PyMuPDF y ventana Tk (python3-tk instalado según el
procedimiento de CLAUDE.md; los 4 saltos son los tres de diseño de
`test_familias_del_csv` más el permanente de `test_MD`). El par desde `origin/main` se
reporta en el cierre del commit.

### 16.20 · D9 — la v8 gana la Forma 2: `DIS-HR-FORMAS-HDS5` resuelta y la vía 2 censada sin usuario

Sesión D9 (2026-09-14), commit «cierre(D9)». Cierra el cabo que §16.19 dejó abierto con
paquete: la corrección de la v8 que I3 difirió para no dejar muda la vía 2 del canal. El
prompt que la abrió está en `docs/planes_mejora/prompt_D9_forma2_hds5.md`.

#### 0 · Antes de editar: la lectura sigue en pie

`verificador-normativo` sobre `normas/hif12026.pdf`, texto con coordenadas más página
renderizada, folios leídos del pie (A.1@190, A.2@191, A.7@196, 197 sin folio):

- **`HDS5_3ED.A.3#FORMAS` — CONFIRMADA.** El num. A.3 abre en PDF 191 = folio A.2 (tras la
  ec. (A.3), antes de A.3.1), con el título literal «A.3  INLET CONTROL DIMENSIONLESS
  DESIGN CURVES», y el texto «Note that coefficients for rectangular (box) shapes should
  not be used for nonrectangular (circular, arch, pipe-arch, etc.) shapes and vice-versa.»
  está palabra por palabra en esa página.
- **Las dos formas del num. A.2.1** quedan repartidas entre dos páginas vecinas, y conviene
  saberlo para citar: el párrafo que las rotula —«The unsubmerged equation has two forms.
  Form (1) is based on the specific head at critical depth, adjusted with correction
  factors. Form (2) is an exponential equation similar to a weir equation. Form (1) is
  preferable from a theoretical standpoint, but Form (2) is easier to apply and is the only
  documented form of equation for some of the inlet control equations.»— y la ec. (A.1)
  cierran **PDF 190 / folio A.1**; la ec. (A.2), «Where:» y la lista de variables de
  `HDS5_3ED.A.2` abren **PDF 191 / folio A.2**. La cita del registro declara
  `pagina_pdf=191, pagina_pdf_titulo=190`: coherente. El HDS-5 no da más regla de selección
  que la columna: el ejemplo A.3.1 lo usa así («From Table A.1, Chart 34, Scale 3:
  Unsubmerged: Equation Form (1) with K = .0340 and M = 1.5»).
- **Columna «Equation Form» de la Tabla A.1 (PDF 197, sin folio) — CONFIRMADA, 18 de 18.**
  Las tres circulares (Cartas 1 y 2) Forma 1; la Carta 8 (tres escalas) Forma 1; las
  Cartas 9, 10, 11 y 12 (doce filas) Forma 2, todas con M = 0.667. Las nueve columnas
  coinciden fila por fila con `T_HDS5_A1`, referencias incluidas.
- Precisión del verificador que no cambia nada: la fuente escribe `K_u` **dentro** del
  corchete, `K [K_u·Q/(A·D^0.5)]^M`, en las dos formas; la v8 lo lleva absorbido en su
  `q* = K_u·Q/(A·D^0.5)`, de modo que su `K·(q*)^M` es la misma expresión.

#### 1 · Los cinco puntos del paquete, aplicados a la v8

Edición quirúrgica, cada punto con su nota «Corregido (`DIS-HR-FORMAS-HDS5`, D9)» como las
de I2 y N1; el archivo conserva su nombre (M11 lo localiza por patrón y exige exactamente
uno) y nada fuera del paquete se tocó:

1. **§4.2**, tras la ec. (A.1): el bloque de la **Forma 2**, ec. (A.2), `HW_i/D = K·(q*)^M`,
   sin `H_c/D` y sin `K_s·S`, con el párrafo literal del num. A.2.1 que rotula las dos
   formas y la **regla de selección**: la columna «Equation Form» de la Tabla A.1, fila
   por fila, la fija la carta y no el proyectista; las tres circulares que la sección
   tabula son Forma 1 (por eso no se notaba en A y B) y del cajón sólo la Carta 8 lo es.
   Dice además qué prohíbe de verdad el num. A.3 (cruzar geometrías, no formas) y que
   `K_s` sigue entrando bajo las dos formas por la rama sumergida, ec. (A.3), común. Los
   tres encabezados de régimen llevan ahora el número de su ecuación.
2. **Nota de la transición**: «la forma no sumergida» → «la rama no sumergida» y «las dos
   formas» → «las dos ramas», con nota de vocabulario: «Forma» queda reservado a la
   Forma 1 / Forma 2 de la ecuación.
3. **Nota de MAT-D10**: «las dos formas» → «las dos ramas», y el umbral del signo
   **condicionado a la Forma 1**: bajo Forma 2 el término `K_s·S` no existe en la (A.2),
   la rama no sumergida no puede hacerse negativa por pendiente, y `K_s` entra sólo por la
   (A.3) y por el extremo superior de la recta.
4. **§4.2.1, requisito de programación**: la mitad que faltaba — la Forma 2 **no** usa
   `H_c` en control de entrada; el crítico se resuelve igual porque lo necesita `h_o` del
   control de salida, y sólo para eso.
5. **Tabla de constantes**: `K` y `M` están ajustadas **cada una a su forma** (dos
   regresiones; las doce filas de Forma 2 del cajón llevan M = 0.667), y la dirección del
   error **corregida**: quien copie la (A.1) con constantes de Forma 2 obtiene un HW
   **MAYOR** que el real, +91 % sobre el marco de la línea base (3.047 m frente a
   1.592 m), porque el `H_c/D` espurio domina por dos órdenes al `K_s·S` que resta; la
   inversión exigiría `S > 2·H_c/D`, fuera de `dominios.S_CAUCE_MAX`. La nota deja dicho
   que la fila D-9 decía lo contrario hasta la auditoría de I3.

Medido sobre el documento después: «Forma 1» aparece 13 veces y «Forma 2» 12; antes,
«Forma 2» no aparecía nunca.

#### 2 · La discrepancia, RESUELTA

`DIS-HR-FORMAS-HDS5` pasa a `EstadoDiscrepancia.RESUELTA` con su parte `hoja_de_ruta` en
pretérito —qué decía, qué dice ahora y en qué commit («cierre(D9)»)—, como `DIS-HR-A807`
en N1; el `por_que` recoge la relectura de D9 y los comentarios de cabecera del módulo
dicen que **hoy no queda ninguna `ABIERTA_CONTRA_HOJA_DE_RUTA`**: la única viva es la
`ABIERTA` de γ_EV, que es un conflicto entre dos `shall` de AASHTO, no contra la hoja de
ruta. `Registro.discrepancias_abiertas()` pasa de 2 a 1, y
`test_lo_que_la_corrida_no_toca_no_se_vuelca` fija además, por primera vez, que el conjunto
de `ABIERTA_CONTRA_HOJA_DE_RUTA` está vacío. M11 y la memoria dejan de imprimirla: ver el
diff de la línea base en el apartado 5.

**De las tres obligaciones de CLAUDE.md cuando la fuente primaria gana, la tercera deja de
hacer falta** —«dejar dicho que la hoja de ruta sigue mal mientras no se corrija»—, porque
la hoja de ruta ya no está mal en ese punto. Las otras dos se conservan y son ahora
historia verificable: el punto de uso sigue declarando por qué bifurca (`F4.FORMA_HDS5`,
que la memoria imprime en toda corrida que dimensiona) y el defecto quedó reportado contra
la hoja de ruta y corregido en ella, con la ficha `RESUELTA` como constancia.

#### 3 · La vía 2 del canal: el candidato medido, y el censo

La tupla `discrepancias=("DIS-HR-FORMAS-HDS5",)` sale del paso `de_forma` de M4 **en el
mismo commit** (la guardia de `paso()` no admite resueltas), y con ella la vía 2 vuelve a
quedarse sin usuario de producción. Las dos salidas del docstring del test, evaluadas:

- **Usuario real — descartado, y medido, no supuesto.** La única viva que queda,
  `DIS-AASHTO-GAMMA-EV-12.6.1`, habla del extremo de γ_EV en la flotación. Sonda con
  `M11.pasos_del_informe` sobre la corrida del canal (perfil, C-01 dimensionado): V7 **sí
  emite paso** —cinco, uno por punto que llega a la Fase 5—, y la discrepancia **ya le
  llega por la vía 1**: sus `citas_textuales` llevan **a propósito** las citas de las dos
  partes (`MP.2.4.5.3.1#MINIMO` y `AASHTO_LRFD_9.12.6.1#GAMMA_EV_MAX`), de modo que
  `Registro.discrepancias_que_tocan` la alcanza sin que nadie la cablee. Declararla además
  por la vía 2 imprimiría el mismo objeto del registro por una segunda puerta: un
  duplicado, no un usuario. Y la vía 2 existe para el caso contrario —una discrepancia
  sobre un número que el paso sustituye **a la que el cruce por cita no alcanza**—.
  Ningún otro paso de producción está en ese caso.
- **Censo sin usuario — la salida elegida**, calcando N1-01: ficha **D9-01** en
  `docs/decisiones_diferidas.md` (Parte XV: qué se difirió, por qué, qué haría falta,
  dónde vive) y el test reescrito como
  `test_la_via_del_paso_quedo_sin_usuario_al_resolver_FORMAS`, con la forma del de la
  vía 3: la resuelta no llega ni pedida por id ni a la memoria; la viva llega a V7 por la
  vía 1 (aserción sobre las citas reales del paso, que falla si V7 dejara de citar una de
  las dos partes —y entonces la vía 2 tendría un candidato honesto—); y **ningún paso de
  producción declara ninguna**, igualdad exacta que falla el día que uno la declare. La
  guardia «un paso no puede declarar una resuelta» seguía probada con `DIS-CN-EG-508-07`.

No se inventó ningún usuario para conservar el test.

#### 4 · Dos residuos del registro, corregidos en la misma sesión

- El comentario del bloque de Cartas 8–12 de `T_HDS5_A1` seguía diciendo «el HW saldría
  **menor** que el real»: era la **última copia** de la dirección que la auditoría de I3
  refutó (las otras —registro, `F4.FORMA_HDS5`, fila D-9, §16.19— ya estaban corregidas).
  Dice ahora MAYOR, con el +91 % y la razón, y deja constancia de lo que decía. No confundir
  con `modelos.ConstantesHDS5` (~«30 mm menos, Carta 9»), que mide **otra** mutación —añadir
  `K_s·S` a la (A.2)— y es correcta.
- La columna `equation_form` de `T_HDS5_A1` seguía rotulada `NoUsada` con la razón de C0
  («las tres filas del catálogo son Form 1 y M4 implementa esa forma»), cuando
  `constantes_normativas.HDS5_INLET` la lee a `ConstantesHDS5.forma` desde C3 y
  `M4.control_entrada` bifurca por ella. Pasa a `Usada(por=("M4.control_entrada",))`, el
  mismo consumidor que declaran K y M; T24 lo resuelve. Un «no usada» sobre la columna que
  decide la ecuación era la huella del mismo defecto, esta vez en el propio registro.

#### 5 · Línea base y documentos generados: el diff, declarado

`regenerar.sh` y `python3 -m src.normativa.manifiesto --escribir --suite "…"`. El diff
completo de la línea base, medido a nivel de palabra sobre los trece archivos: en las cuatro
memorias (perfil, ancha, expediente y traza del punto de cajón) **desaparece el bloque
`DIS-HR-FORMAS-HDS5`** —la fila de la lista «Discrepancias declaradas que toca esta corrida»
y su ficha de cuatro campos—, y en las tres de la CLI cambia el **SHA-1 de la hoja de ruta**
que M11 imprime en la cabecera, porque la v8 cambió. **Ningún número cambió**: el
multiconjunto de decimales de los cuatro HTML es idéntico (lo remidió la auditoría). El
manifiesto del registro recoge la discrepancia en `resuelta`, la columna `equation_form`
como usada y la parte reescrita; `trazabilidad.csv` mueve la fila de `HDS5_3ED.TA.1`
(`DIS-HR-FORMAS-HDS5 [resuelta]`, consumidor `M4.control_entrada` de la columna) y su
sello. El índice de fórmulas no cambia de cuerpo —el paso `de_forma` imprime lo mismo sin la
tupla— y sólo se re-sella con el par.

#### 6 · Auditoría adversarial: tres CIERRA, un CIERRA EN PARTE — y dos copias más de la dirección refutada

Lanzada sobre el conjunto antes de fusionar. Veredicto por pieza y lo que cada residuo
obligó a corregir (todo en este mismo commit):

- **La edición de la v8 contra sus citas — CIERRA EN PARTE, residuos corregidos.** Los
  literales son literales y las páginas correctas (el párrafo de las dos formas en PDF 190 /
  A.1; la (A.2) y el «vice-versa» en PDF 191 / A.2; las 18 filas en PDF 197); los cinco
  puntos están y no hay hunk fuera de §4.2/§4.2.1. Tres imprecisiones: «M = 2.00, 1.33, 1.0
  o 0.75» era exacto sólo sobre las 18 filas transcritas y la frase parecía describir la
  tabla entera (la Forma 1 trae además 1.50 y 2.50 en las Cartas 2 y 3) — acotado; «la
  (A.3) sí **extrae** `+ Y + K_s·S`» — verbo heredado del docstring de `ConstantesHDS5`,
  ahora «lleva» en los dos sitios; «se leyeron en C2» — las tres circulares son de C0.
  **Declarado y no corregido**, porque está fuera del paquete y la regla dura de la sesión
  prohíbe tocar la v8 en otros puntos: el bloque de código de la **§12** transcribe un
  `HDS5_INLET` sin la clave `forma`, que el código lleva desde C2; es una copia envejecida
  de código, no una afirmación sobre el HDS-5, y la parte `hoja_de_ruta` de la discrepancia
  lo deja dicho.
- **La dirección del error — CIERRA, con dos residuos de prosa.** Reproducida con el código
  del repositorio: q\* = 2.957, H_c = 1.4575 m, HW real 1.5922 m, copia 3.0467 m, **+91.35 %**;
  `H_c/D` = 0.9717 frente a `K_s·S` = −0.002; inversión en `S > 1.943`, fuera de
  `S_CAUCE_MAX = 1.0`. Pero el «era la última copia» que esta sesión escribió en el
  comentario de `T_HDS5_A1` era **falso**: quedaban dos más, y las dos en el sitio que más
  duele — el docstring de `M4._hw_sobre_D_no_sumergido` (la función que bifurca) adjudicaba
  al escenario de la copia de la (A.1) el número de la mutación de 30 mm y la dirección
  MENOR; y el último párrafo del docstring de `modelos.ConstantesHDS5` repetía la frase que
  D9 acababa de corregir en `tablas.py`. Corregidos los dos separando las **dos** mutaciones
  —copiar la (A.1) entera: MAYOR, +91 %; sumar sólo `K_s·S` a la (A.2): MENOR, 30 mm,
  `CP5D_FORMA2_KS_ESPUREO`—, y el comentario de `tablas.py` dice ahora dónde estaban las
  otras copias en vez de que no las había. Queda, histórico y sin marca en el punto, el
  borrador de `F4.FORMA_HDS5` en §15.7 de este documento; §16.19 lo declara refutado.
- **El estado de la discrepancia — CIERRA.** Parte en pretérito; `discrepancias_abiertas()`
  = {γ_EV}; ninguna `ABIERTA_CONTRA_HOJA_DE_RUTA`; la memoria no la imprime; ningún paso ni
  criterio la declara; cabeceras coherentes. Matiz atendido: la parte cita el commit por su
  mensaje («cierre(D9)») y no por SHA, como la bitácora hace con todas las sesiones; el
  commit de cierre se llama así.
- **La vía 2 censada sin usuario — CIERRA.** V7 se emite y `viva.citas ⊆
  citas_en_que_descansa(V7)`; no hay otro paso de producción en el caso de la vía 2 (las
  otras vivas son erratas de imprenta ancladas por cita); ficha D9-01 con sus cuatro campos
  y símbolo anclado; el test prueba las dos direcciones y el censo; no se inventó usuario.
- **El rótulo `Usada` de `equation_form` — CIERRA.**

Y lo que la auditoría comprobó de las reglas fijas: ningún objeto de la hoja `Conflictos`
tocado; el test retirado sólo se nombra como historia; ningún literal nuevo en código;
ningún vacío rellenado; ningún valor de cálculo cambia.

#### El árbol de esta sesión

Un test nuevo neto (`collected` +1): la ficha D9-01 en el parametrizado de
`test_decisiones_diferidas`; el test de la vía 2 se reescribió uno por uno. Suite local
sobre este árbol: **1971 passed, 4 skipped (= 1975 collected)**, con PyMuPDF y ventana Tk
(python3-tk instalado según el procedimiento de CLAUDE.md; los 4 saltos son los tres de
diseño de `test_familias_del_csv` más el permanente de `test_MD`). El par desde
`origin/main` y las cuatro configuraciones se reportan en el cierre del commit.

**Entrega.** El push desde el entorno de D9 fue rechazado por GitHub con 403 y el mensaje
literal «Claude doesn't have GitHub access to Andy-rba30/Proyecto_alcantarillas for your
organization»: la lectura funciona y la escritura no, y la solución —instalar la Claude
GitHub App o reconectar GitHub en claude.ai— es del dueño del repositorio, no del código.
El acceso se restauró en la misma sesión y el push entró después por fast-forward:
`origin/main` pasó de `5a76dac` a `80f2bc9` (los dos commits de D9: el del trabajo,
`749311c`, y el de sellos), y la suite remedida sobre ese árbol dio el mismo par,
1971 passed, 4 skipped. La rama de trabajo ya no existe en el remoto.

### 16.21 · T-3 de la cadena T — el marco se dimensiona sin declarar nada, y la progresión que no se adoptó

*Fuera del plan C0–C8: lo pidió la cadena T (`docs/planes_mejora/09_CADENA_PROMPTS_TESIS.md`,
bloque T-3; ID canónico `INF-0.4`). Se escribe aquí porque levanta un criterio de salida
que esta ruta dejó escrito.*

#### 1 · El criterio 7 de §11 se levanta, y por qué no mueve nada

§11 decía «Ningún criterio nuevo tiene valor escrito en `criterios_adoptados.py`» y §11-bis
lo dio por CERRADO: los siete del cajón sin valor, declarables. **T-3 lo levanta por mandato
de la cadena T** —que la Familia C se dimensione sin que el tesista teclee siete
declaraciones— y lo levanta sin mover nada: cada valor de archivo es el que la guía de
perfil, la suite y la corrida del entregable de C7 declaraban en caliente, y C-01 sigue
saliendo como **marco 1.20 × 0.90 m, control de entrada, HW 0.589 m** con los datos de la
guía (coronación 38.30, Q = 0.85, S = 0.006). Cada valor lleva su fila nombrada por clave,
su cita y su ventana:

| Criterio | Valor | Etiqueta | De dónde |
|---|---|---|---|
| `n_manning_cajon` | `concreto_afinado` (0.011, 0.014) — **corregido en §16.22: `concrete_boxes` (0.012, 0.015) [C]** | [N→] | Tabla N° 09, fila «afinado» leída con el corrimiento corregido (§15.3.2, `DIS-MCHHD-T09-A2-DESPLAZADA`) |
| `embocadura_cajon` | `cajon_concreto_aletas_30_75` | [A] | Tabla A.1, Carta 8 escala 1, Forma 1 (PDF 197) |
| `ke_entrada_cajon` | `cajon_aletas_30_75_escuadra` (0.4) | [C] | Tabla C.2, la misma embocadura (pág. impresa C.6) |
| `n_celdas_cajon` | 1 | [A] | num. 4.1.1.3.4 a), recomendación de sección única ante arrastre |
| `secciones_cajon_normalizadas` | 1.20 × 0.90 · 1.50 × 1.20 · 2.00 × 1.50 | [A] | la de C7; **la de la cadena T no se adopta** (punto 2) |
| `espesor_pared_cajon` | 0.20 m | [A] | E.060 num. 14.5.3.2 (200 mm, muros exteriores de sótanos y cimentaciones), por analogía |
| `cobertura_minima_cajon` | 0.3048 m | [A] | piso de la fila del tubo de concreto de la Tabla 12.6.6.3-1, por analogía rotulada |

Con valor de archivo, `vacio_verificado` ya se puede poner, y se pone en los cuatro que
cubren un vacío verificado (`secciones`, `n_manning`, `espesor_pared` y `cobertura`): **R-23
de §15.8 se cierra por esa vía**, y los cuatro salen por `bloque_acotaciones`.

#### 2 · La progresión de la cadena T, medida, y la parada (c)

La cadena T proponía anchos de 1.00 a 4.00 m con paso 0.50 por alturas de 1.00 a 3.00 m con
paso 0.25. **No contiene el 1.20 × 0.90**, y medida sobre C-01 de la guía (por área
creciente) **lo deja sin dimensionar**: V7 incumple en los siete primeros escalones —con
H ≥ 1.00 m el relleno sobre la losa baja bajo la rasante del fixture— y el octavo
(1.00 × 2.00 m) deja la clave 0.150 m por encima de la subrasante y detiene el material. Es la parada (c): queda como alternativa en la `sensibilidad` del
criterio y la decide el dueño (ficha T3-01 de `docs/decisiones_diferidas.md`).

#### 3 · La embocadura: aletas, la de hoy; el cabezal recto, medido

La cadena T sugería «por ahora square edge headwall 90°». Medido sobre C-01: con la Carta 8
escala 2 («90° and 15° wingwall flares») y el ke del cajón sin aletas (0.5), **HW = 0.629 m
frente a 0.589 m**. Como la carga cambia, se dejó la de hoy; la coherencia entre aleros,
carta y ke la cierra T-7a (ficha T3-02).

#### 4 · VC2 y el remanso, por fin implementados — los dos como aviso

**VC2** es lo que §16.17 dejó «evaluado, medido, no implementado»: banda de dos lados
`|cota_salida − cota_fondo_receptor| ≤ desajuste_empalme_canal_m`, con la tolerancia
**0.010 m** [A] por analogía con la de aceptación de la cota superior de una placa de
concreto (EG-2013 503.11 g) 2., pág. impresa 934) y ventana hasta 0.020 m (501.07, la cota
de la excavación). Los dos avisos de §16.17 se respetan: la tolerancia no es de una norma
de empalmes, y la homonimia de `cota_fondo_receptor` se declara en el paso. VC2 **avisa y no
detiene**: el desajuste lo fijan la cota de entrada y la pendiente, no la sección. En C-01
del fixture sale **+0.571 m** —la cota de entrada adoptada del terreno (36.90) frente al
fondo del canal (36.20)—, que es exactamente el defecto de datos que VC2 existe para decir.

**El remanso** cierra a medias el hueco 2 de §13: con la sección medida del canal
(`seccion_receptor_medida`, que en un paso de canal es la del mismo canal) se publica la
sobreelevación en el cruce `dh = HW − y_n` y la longitud **mínima** `dh / S` —cota inferior:
el perfil M1 real llega más lejos—. Sin la sección, «no se evaluó», con aviso. El hueco 1 de
§13 (la magnitud vertical de la alteración) queda medido por `dh`; el 2 (la extensión),
acotado sólo por abajo.

#### 5 · La geometría del marco y V6

`modelos.GeometriaMarco` (paso 7.B.M) publica B, H, N, el espesor —uno para paredes, losas
y tabique—, el ancho y el canto exteriores, las cotas de fondo, clave interior, clave
exterior (la misma de `M5.cota_clave`) y base, y el relleno sobre la losa, para la Fase 8
del marco (T-5) y el cabezal por punto (T-7a). M8 no se toca. V6 con N > 1 publica el
reparto Q/N, el tabique y el ancho total y **sigue sin aceptar** la multicelda (EXT-2-01);
la regla de separación del num. 4.1.1.3.4 a) es de tuberías y la fila dice por qué no la
aplica a un marco monolítico.

#### 6 · Lo que T-3 deja abierto

La parada (c) de la progresión; la embocadura por punto (T-7a); el perfil de remanso paso
a paso; el dato de arrastre que destrabaría la multicelda; y la cota de fondo de la entrada
medida en cada cruce, sin la cual VC2 seguirá avisando en el fixture.

### 16.22 · Las correcciones de la auditoría adversarial de T-3 (2026-11-13)

*Doce hallazgos (H1 a H12) sobre la FASE A de §16.21, con las resoluciones del orquestador y
las decisiones del dueño del 2026-11-12. Aceptación: `tests/test_t3_correcciones_auditoria.py`.
**Ninguna sección se mueve**: C-01 sigue en marco 1.20 × 0.90 m donde dimensiona.*

- **El n del marco (H1).** `n_manning_cajon` pasa a **[C]** con la fila **propia** del cajón,
  HDS-5 Tabla B.1 «Concrete Boxes | Smooth | 0.012–0.015 | FHWA 1961» (pág. impresa B.6),
  la misma fuente de la carta (A.1) y del ke (C.2) del marco; el num. B.3 del HDS-5 (0.012 a
  0.022 en un cajón vaciado in situ, según el encofrado, pág. impresa B.2) es la ventana
  hacia arriba del n de capacidad, y la fila «afinado» de la Tabla N° 09 queda como
  alternativa barrible. Se retiró la frase «describe el acabado que tiene un marco vaciado
  in situ», que no tenía sustento. Sobre C-01: la sección y el HW de control de entrada no
  se mueven; se mueven el tirante normal y el HW de control de salida.
- **La errata de la Tabla N° 09 (H10).** Se sostiene en la evidencia interna de la página;
  Chow no se invoca. Alcanza también a B.1, B.2 y C, y la lectura literal sería más
  conservadora para capacidad. La v8 lo dice debajo de su tabla de Manning.
- **El remanso (H2, H3).** `M7.remanso_canal` calcula el tirante crítico del canal; **no
  concluye**, sin cifra, cuando el canal es de pendiente fuerte (S1 que termina en resalto:
  el auditor midió 15.2 m reales donde dh/S decía «al menos 33.4 m») o cuando VC2 está
  fuera de tolerancia (el HW sale de una descarga libre que el canal no tiene).
- **G2 frente a VC2 (H4).** VC2 gobierna el empalme: en la Familia C G2 admite por debajo la
  tolerancia de VC2 y la banda es de dos lados de verdad. A y B no cambian.
- **La cobertura del marco (H5).** 0.3048 m se mantiene como umbral de **aviso**: G1 del
  marco avisa (INDICADOR) cuando sólo falta esa cobertura, porque la fuente admite el marco
  sin relleno (num. 4.1.1.3.4 a), Lámina N° 03, AASHTO LRFD 12.6.6.3); el resguardo sigue
  bloqueando y G1 del tubo no cambia. Con la geometría de C-01 y sumersión completa el aviso
  no se alcanza en una corrida: V7 exige sobre ese marco unos 0.83 m de relleno (0.9 · 17 ·
  1.60 · h ≥ 9.81 · 1.60 · 1.30) y rechaza antes el escalón (siguiente punto).
- **V7 sin peso propio (H6).** La causa de que la progresión de la cadena deje a C-01 sin
  dimensionar no es que el marco «no quepa»: `M5.v7_flotacion` lleva DC = 0 (lado seguro).
  V7 no se toca; las fichas dicen la causa real y la ficha T3-08 la difiere al dueño.
- **Citas de fórmula (H7), mutantes (H8), pendiente de cierre de VC2 (H9).** Los pasos 7.B.R,
  7.B.M y VC2 dejan vacía la cita de la fórmula; el test vacuo de la pendiente del canal mide
  ahora su guardia; el aviso de VC2 imprime la S que cerraría el empalme.
- **Textos (H11, H12).** La progresión es la decisión del dueño, no «provisional»;
  `espesor_pared_cajon` queda [A] con la razón en la ficha.

