# Contrato de entradas de diseño — lo que el programa recibe y no rellena

**Para qué existe.** El programa calcula con datos que **no produce**: el caudal lo da un
estudio hidrológico, las cotas un levantamiento, el CBR una calicata, el nivel del dren la
Junta de Usuarios. Este documento lista **todas** esas entradas, dice **quién las aporta y
con qué procedimiento**, y deja escrita la regla que gobierna a la cadena T
(`proceso/planes_mejora/09_CADENA_PROMPTS_TESIS.md`, en `docs/planes_mejora/` hasta T-12) y a
cualquier sesión posterior:

> **Las entradas de diseño no se corrigen ni se rellenan.** La cadena T no las rellena:
> valida su forma y su dominio, declara de dónde salen y, cuando una falta y hace falta,
> detiene la etapa con `DatoFaltanteError` (falta el dato) o `CriterioPendienteError`
> (falta una declaración), con un mensaje que dice qué la destraba. **Ninguna entrada de
> esta lista tiene ni tendrá un valor por defecto.** Un número plausible puesto para que
> la corrida avance es el peor error posible en este proyecto (`CLAUDE.md`, «Fuente de
> verdad»).

Lo abrió T-0 (2026-11-11) y lo vigila `tests/test_t0_gobernanza.py`: cada columna de
`M0_carga.COLUMNAS`, cada clave de `servicio.CLAVES_EXTERNAS`, cada dato de
`datos_sitio.DATOS_SITIO` y cada criterio con etiqueta `[S]` tiene que estar nombrado
aquí. Una entrada nueva que no tenga fila en este contrato pone ese test en rojo.

**Lo que este documento NO es.** No es la guía de uso (esa es `docs/guia_perfil.md`, que
dice cómo se llena cada archivo y se ejecuta sola en la suite), ni la ficha de cada
variable (`src/variables_entrada.py` y la ayuda de entrada de la GUI). Es el reparto de
**responsabilidades**: qué estudio debe cada número.

---

## 1. Los cinco orígenes

| Origen | Quién lo aporta | Qué entrega |
|---|---|---|
| **Estudio hidrológico** | El proyectista (hidrología de la tesis), con series de SENAMHI | Caudal de diseño por cuenca, área de cuenca, tratamiento de los años FEN |
| **ANA / Junta de Usuarios** | Autoridad Nacional del Agua y Junta de Usuarios del Bajo Piura (Tablero 3.1 de la hoja de ruta) | Caudal de diseño y geometría de los drenes y canales: el del receptor de toda alcantarilla y el del canal que cruza una obra de Familia C |
| **EMS** | Estudio de Mecánica de Suelos del expediente: calicatas, SPT, ensayos de laboratorio | CBR, clasificación SUCS, nivel freático por cruce, química de suelo y agua, clase de sitio, parámetros de resistencia |
| **Topografía / QGIS** | Levantamiento con dron (MDT) y el script `cotas_esviaje_alcantarillas.py` del repositorio `Cotas-esviaje-alcantarillas` | Cotas de terreno y de fondo, pendiente del cauce, esviaje, coronación de canales |
| **Trazo** | Diseño geométrico de la vía (DG-2018): eje, perfil longitudinal, sección típica | Progresiva, rasante, subrasante, ancho de plataforma, clase de vía, derecho de vía |

Un sexto origen no es un estudio sino una **decisión del Propietario** de la obra (riesgo
admisible, desplazamiento sísmico admisible del cabezal, tipo de cabezal): entra por
criterios declarables y está en la §6.

---

## 2. El CSV de puntos críticos — 19 columnas

El encabezado es el de `M0_carga.COLUMNAS` (los campos de `modelos.PuntoCritico`, en su
orden) y **todas las columnas tienen que estar en el encabezado** aunque la celda vaya
vacía. Qué celdas pueden ir vacías, y en qué familia, lo fija `M0_carga.VACIOS_ADMITIDOS`;
la tabla familia por familia está en `docs/guia_perfil.md` §1.1.

| Columna | Unidad | Origen | Cómo se obtiene | Si falta |
|---|---|---|---|---|
| `id` | — | Trazo | Identificador de la obra en el inventario del proyecto | La carga se detiene |
| `progresiva_km` | km (`0+380` o `0.380`) | Trazo | Cruce del eje con el cauce, la cuneta o el canal | La carga se detiene |
| `familia` | A / B / C | Trazo | A: paso de quebrada. B: alivio de cuneta. C: cruce de canal o dren (hoja de ruta §2.3) | La carga se detiene |
| `Q_m3s` | m³/s | **Estudio hidrológico** (A y B) · **ANA / Junta** (C) | A y B: caudal de la cuenca o de la cuneta con el TR de la Fase 2. C: el caudal de diseño **del canal**, no uno hidrológico | A y B: celda obligatoria, **salvo** que la corrida traiga la cuenca de la obra y la serie de su estación (`--cuencas` y `--estacion`, §2-bis): entonces puede ir vacía y lo calcula el programa. Si viene llena, **gana la celda**. C: puede ir vacía y entra por `--datos-externos`; sin él el punto no se dimensiona |
| `area_ha` | ha | Estudio hidrológico | Delimitación de la cuenca aportante. En la Familia A clasifica la fila de la Tabla N° 02. En la Familia B es el **área tributaria de la cuneta** que descarga en el alivio | A y B: obligatoria. Desde T-1 la lee además el contraste de caudal específico Q/A del caudal declarado, en A y en B (cuando la obra no tiene fila en el CSV de cuencas). **Desde T-9 entra en una fórmula en la Familia B** (`INF-5.1.8`), y desde sus correcciones sólo donde es coherente: cuando el tramo de cuneta del alivio **no** se conoce, la Fase 10 reparte el caudal con la escorrentía específica q = Q/A por el ancho tributario y **avisa** si el área y el ancho implican un tramo (A·10⁶/b) mayor que el recorrido máximo de la cuneta —el área no es la faja del tramo—; con el tramo conocido el aporte se reparte como Q / s y el área no entra. C: puede ir vacía |
| `S_cauce` | m/m | Topografía / QGIS | Pendiente del cauce en el cruce (recta ajustada sobre el MDT, 75 m aguas arriba y abajo). En C, la del canal | A y B: obligatoria. C: puede ir vacía y entra por `--datos-externos` |
| `cota_terreno` | msnm | Topografía / QGIS | Cota del terreno natural en el eje, leída del MDT | La carga se detiene |
| `cota_rasante` | msnm | Trazo | Perfil longitudinal del diseño (Civil 3D), tras fijar la rasante en 7.A | La carga se detiene |
| `cota_subrasante` | msnm | Trazo | Rasante menos el espesor del paquete estructural | La carga se detiene |
| `cbr_subrasante` | % | **EMS** | CBR de diseño de la subrasante, de la calicata del tramo. Define el resguardo de V4 | La carga se detiene |
| `esviaje_grados` | ° | Topografía / QGIS | Ángulo entre el eje del conducto y la **perpendicular** al eje de la vía. Ver la §5 | La carga se detiene |
| `ancho_plataforma` | m | Trazo | Sección típica de la vía (DG-2018) | La carga se detiene |
| `cota_fondo_receptor` | msnm | Topografía / QGIS | Fondo del dren, quebrada o canal que recibe la descarga (el script la lee a 13 m del eje, aguas abajo). En un paso de canal (Familia C) es el fondo del **mismo canal** aguas abajo, y desde T-3 VC2 le contrasta la cota de salida en los dos sentidos (aviso, tolerancia `desajuste_empalme_canal_m`) | La carga se detiene |
| `Q_receptor_m3s` | m³/s | **ANA / Junta** | Caudal de diseño del cuerpo receptor. Es la vía 3 del TW (Manning en el receptor). **0 es un receptor seco** y se admite desde T-2 (TW = 0, salida libre); negativo, no | Puede ir vacía en las tres familias; el TW sale por otra vía |
| `cota_TW` | msnm | **ANA / Junta** | Nivel de agua del receptor durante la avenida, ya calculado fuera. Es la vía 2 del TW | Puede ir vacía en las tres familias |
| `sucs_fundacion` | texto | **EMS** | Clasificación SUCS del suelo de fundación, de la calicata más cercana | La carga se detiene. Desde T-4 la lee la matriz de durabilidad para el aviso «suelo de fundación deficiente → marco» (`INF-5.1.9`): compara el grupo con el conjunto del criterio `sucs_fundacion_deficiente` `[A]`; no cambia material ni sección |
| `NF_profundidad_m` | m | **EMS** | Profundidad del nivel freático **en el cruce**, medida por punto **bajo el terreno natural del cruce** (`cota_terreno`). La leen tres fases, y las tres la convierten en COTA (`cota_terreno − NF`): la **Fase 11**, que reparte con ella la excavación en seco y bajo agua; desde T-7b, la **Fase 9**, la estabilidad del cabezal (empuje del agua, subpresión y capacidad portante), que la compara con la base de cada zapata —la misma cota para los dos cabezales (cierre de T-7b, H1)— y de cuyas solicitaciones sale su armado; y desde T-5, la **Fase 8**, la presión del agua sobre la pared de un TMC o un HDPE, que supone el agua al menos hasta la clave y sólo la sube si el NF queda más alto (`M8.verificar_tmc`, `M8._evaluar_hdpe`). **V7 la lee sólo si el criterio `nivel_agua_diseno_v7` [A] declara `nf_del_punto`** (VE-2, c2): el nivel de agua de diseño lo especifica o aprueba el Propietario (Manual de Puentes núm. 2.4.3.8.1, pág. impresa 113), y con esa alternativa es `cota_terreno − NF + margen_estacional_nf_v7_m` —el margen es un [A] sin valor que detiene, porque esta columna es una **lectura de campo** y no necesariamente el freático más alto previsto de AASHTO 12.6.2.3—; V7 se evalúa sólo si el fondo exterior del conducto queda bajo ese nivel (AASHTO 12.6.1) y si no sale «no aplica» (`M8.cota_nivel_agua_v7_del_nf`). **Con el valor de archivo (`en_la_clave`), V7 no la lee** (corregido en VE-1, D2, cuando esta fila se la atribuía sin condición): la flotación supone el conducto sumergido hasta la clave sea cual sea el NF —«Tubería vacía, NF en su cota más alta», fila V7 de la Fase 5 de la hoja de ruta, con la subpresión del Manual de Puentes núm. 2.4.3.8.2 sobre lo que está «debajo del nivel de agua de diseño»— (`M8.empuje_flotacion_kn_m`; ficha VE2-C). Desde VE-5 (lote met) la lee también, **sólo a expediente**, el metrado de la excavación de la Fase 11, que parte el volumen en seco y bajo agua con la profundidad bajo el terreno (EG-2013 501.01; ficha VE5-MET-01): a perfil los metrados no corren y la columna no la exige (VE-6). Desde el diseño por desempeño de la licuación (2026-12-08) la lee también la **Fase 0-bis**, sólo si el punto licua, para la fila **V7-L**: la flotación del conducto vacío con la sobrepresión de poros del suelo lateral licuado, U<sub>d</sub> = r<sub>u</sub>·σ'<sub>v0</sub>·B<sub>c</sub>, con σ'<sub>v0</sub> del suelo lateral a la cota de la base exterior y el freático medido (AASHTO C10.5.4.2; E.050 38.1); si la base exterior queda sobre ese freático la fila sale «no aplica», y sin NF la fila queda como bloqueo «dato faltante» de la Fase 0-bis (`ML.flotacion_con_suelo_lateral_licuado`; ficha LIC-01). La hoja de ruta lo dice así en su §1.2 y en la fila V7 desde su corrección del 2026-11-18 (hasta entonces su §1.2 decía «la lee V7», sin condición: ficha VE1-01, D3, cerrada) | Puede ir vacía: con el valor de archivo de `nivel_agua_diseno_v7` V7 se calcula igual (con `nf_del_punto`, V7 se detiene: «dato faltante»), y la estabilidad de los dos cabezales del punto —y su armado— queda como bloqueo «dato faltante» (la geometría del cabezal sí se propone). En un TMC o un HDPE la Fase 8 sigue con el agua hasta la clave; a expediente el rubro de excavación de los metrados queda como bloqueo «dato faltante» y los demás rubros siguen |
| `cota_fondo_entrada` | msnm | Topografía / QGIS | Invert de entrada **medido** en el cauce, aguas arriba | Puede ir vacía: rige el criterio `origen_cota_fondo_entrada` (hoy «igual al terreno»), que es una adopción y no una medición (`INF-5.1.18`). Desde T-6 la memoria lo **avisa** («fondo de entrada adoptado igual al terreno de plataforma: medir en el cauce») y marca como provisional el delta de rasante de 7.A; con la celda llena, el dato medido gana y el aviso desaparece |
| `cota_coronacion_canal` | msnm | Topografía / QGIS | La más baja de las dos coronaciones del canal en el cruce. La compara VC1 | Puede ir vacía; en la Familia C, VC1 queda pendiente de ese dato (y con ella el punto: desde T-3 el marco ya no se detiene en sus criterios, sino aquí) |

---

## 2-bis. Las dos entradas de la hidrología — `--cuencas` y `--estacion` (T-1)

Son **opcionales y van juntas**. Sin ellas el caudal entra declarado por `Q_m3s`, como
siempre. Con ellas, un punto de Familia A o B que tenga fila en el CSV de cuencas puede
traer `Q_m3s` vacío y el programa lo calcula (`src/modulos/MH_hidrologia.py`, Manual
de Hidrología cap. III): por el **método racional** (núm. 3.12.2) si la cuenca tiene
menos de 10 km², y desde VE-2 por el **método racional modificado** (núm. 3.12.2.1,
ecuaciones 29 a 35) de 10 a 770 km², con el tiempo de concentración de Témez entre 0.25
y 24 h. La frontera de 10 km² es la del racional simple («Muy usado para cuencas,
A<10 Km2», pág. impresa 49); usar el modificado desde ahí es lectura del proyecto.
Desde 770 km² no se evalúa: el Manual describe el hidrograma de Snyder (30 a 30 000 km²,
pág. 58), el triangular del SCS (hasta 30 km², pág. 56) y HEC-HMS, y el programa no los
implementa; el caudal entra declarado (ficha `VE2-F`). **Ninguna columna tiene
valor por defecto**: las obligatorias detienen la carga si faltan, y las opcionales
vacías no se rellenan —lo que cada una habilita está en su fila—. Las líneas que
empiezan por `#` son comentarios. En la ventana son los campos «CSV de cuencas» y «CSV
de la estación» de la pestaña 1, y la sesión los guarda desde el formato 4 (UI-1).

**CSV de cuencas** — una fila por obra:

| Columna | Unidad | Origen | Qué es | Si falta |
|---|---|---|---|---|
| `id` | — | Trazo | El `id` de la obra en el CSV de puntos | La carga se detiene |
| `area_km2` | km² | **Estudio hidrológico** | Área de la cuenca aportante, delimitada sobre plano. En una alcantarilla de alivio, el área tributaria de la cuneta (plataforma y talud). Por debajo de 10 km² el caudal sale del método racional; de 10 a 770 km², del racional modificado; desde 770 km² no se evalúa. El aporte de una cuneta es siempre del racional simple (núm. 4.1.2.1 b), con su límite de 10 km². **Tiene que decir lo mismo que `area_ha` del CSV de puntos**, que es la que fija el periodo de retorno | La carga se detiene. Si las dos áreas difieren más de un 1 % (un redondeo), el punto se detiene nombrando el par |
| `L_cauce_m` | m | Estudio hidrológico | Longitud del cauce principal, o del recorrido del flujo sobre la superficie cuando el método es de flujo superficial | La carga se detiene |
| `S_cauce_cuenca` | m/m | Estudio hidrológico | Pendiente media del cauce principal, o de la superficie por la que corre el flujo: la que acompaña a `L_cauce_m`. Entra a la fórmula del tiempo de concentración (Kirpich, FAA, Témez) | La carga se detiene |
| `S_terreno` | m/m | Estudio hidrológico | Pendiente media del **terreno** de la cuenca. Con ella la Tabla Nº 08 elige columna, y es la «pendiente promedio de la cuenca» de la ecuación de retardo. **No es** la del cauce y no se rellena con ella | La carga se detiene |
| `cobertura` | clave | Estudio hidrológico | (Desde 10 km² se valida y no se lee: el racional modificado da su propio C por el número de curva.) Fila de cobertura de la Tabla Nº 08 —`sin_vegetacion`, `cultivos`, `pastos_vegetacion_ligera`, `hierba_grama`, `bosques_densa_vegetacion`— **o** una superficie de la plataforma vial, que esa tabla no tiene: `pavimento`, `berma_de_tierra`, `talud_de_tierra`, `talud_con_cesped` (criterio [C] `coeficiente_escorrentia_superficie_vial`, WSDOT Table 2-2, con su incremento por periodo de retorno) | La carga se detiene |
| `suelo` | clave | Estudio hidrológico · EMS | Tipo de suelo de la Tabla Nº 08: `impermeable`, `semipermeable`, `permeable`. **Vacía** cuando `cobertura` es una superficie vial | La carga se detiene (con cobertura de cuenca vacía; con superficie vial, llena) |
| `estacion` | texto | Estudio hidrológico | Nombre de la estación cuya serie representa a la cuenca; tiene que estar en el CSV de la estación | La carga se detiene |
| `metodo_tc` | clave | Estudio hidrológico | Método del tiempo de concentración, **por cuenca**: `kirpich` y `california_culverts_practice` (cauce; salieron de cuencas con pendientes de 3 a 10 %), `federal_aviation_administration` (flujo superficial: plataforma, talud, cuenca plana), `retardo_scs` (pide `CN`; cuencas de menos de 800 ha), `temez` (0.25 a 24 h; trae consigo el coeficiente K), o —desde VE-5, ficha `T1-07`— `izzard` (flujo superficial en caminos y céspedes; pide `c_retardo_izzard`, y la intensidad por la longitud no pasa de 3800) u `onda_cinematica` (flujo superficial; pide `n_manning_superficial` y lee la pendiente del **terreno**, `S_terreno`). Esas dos llevan la intensidad dentro de la fórmula: el programa itera tc ↔ I con la relación intensidad-duración del criterio (punto fijo). **Desde 10 km² tiene que ser `temez`**: es la ecuación (30) del racional modificado, y otra fórmula detiene el punto. Fuera de la población de una fórmula decide el criterio `tc_fuera_de_la_poblacion_del_metodo` | La carga se detiene |
| `H_desnivel_m` | m | Topografía / QGIS | **Opcional.** Desnivel entre la divisoria y la salida | Sólo lo exige el método de California: sin él, ese punto se detiene. No se deduce de S·L |
| `ajuste_kirpich` | clave | Estudio hidrológico | **Obligatoria con `metodo_tc = kirpich`**, vacía con cualquier otro: `ninguno`, `superficie_de_concreto_o_asfalto` (×0.4) o `canal_de_concreto` (×0.2), de la observación de la Tabla Nº 05. «`ninguno`» es una clave y se escribe | La carga se detiene: una celda vacía no elige la fila sin factor |
| `c_retardo_izzard` | — | Estudio hidrológico | **Opcional.** Coeficiente de retardo de la superficie de la fórmula de Izzard (Tabla Nº 05, pág. impresa 39), mayor que 0; la tabla lo describe de 0.0070 (pavimento muy liso) a 0.012 (pavimento de concreto) y 0.06 (pasto denso), y el programa no lo elige ni lo juzga contra esos valores | La exige `metodo_tc = izzard`: sin él, ese punto se detiene. **Vacía con cualquier otro método**: escrita, la carga se detiene (dato contradicho) |
| `n_manning_superficial` | — | Estudio hidrológico | **Opcional.** Coeficiente de rugosidad de Manning del flujo superficial de la onda cinemática (Tabla Nº 05, pág. impresa 40), mayor que 0 | La exige `metodo_tc = onda_cinematica`: sin él, ese punto se detiene. **Vacía con cualquier otro método**: escrita, la carga se detiene |
| `subareas` | cobertura/suelo[/S]:ha;… | Estudio hidrológico | **Opcional (VE-7, ficha VE7B-06).** Subáreas de la cuenca con distinta cobertura, escritas `cobertura/suelo:area_ha` o `cobertura/suelo/S_terreno:area_ha` (claves de la Tabla Nº 08; sin S, la `S_terreno` de la cuenca) y, en una superficie de la plataforma vial, `cobertura:area_ha`; separadas por `;` (p. ej. `pastos_vegetacion_ligera/semipermeable:150;pavimento:60`). **El coeficiente no se teclea**: cada C sale de su tabla (la vial con su incremento por periodo de retorno) y el de la cuenca es el ponderado por área, C = ΣC·A/ΣA (superposición de la ecuación (28) con la misma I y el mismo tc). Con `subareas`, las celdas `cobertura` y `suelo` de la fila **van vacías**; vacía o ausente, como siempre | La carga se detiene si una subárea no tiene esa forma o nombra una cobertura o un suelo que la tabla no tiene, si `cobertura` o `suelo` de la fila traen valor, o si **las subáreas no suman el área de la cuenca** (`area_km2`, que es el `area_ha` del CSV de puntos) con la tolerancia del área escrita dos veces (1 %) |
| `CN` | — | Estudio hidrológico | **Opcional.** Número de curva de la cuenca (mayor que 0, hasta 100), dato de sitio [S]: el estudio lo lee en la Tabla Nº 07 del Manual (pág. impresa 47) por grupo hidrológico de suelo y uso de la tierra; el programa no tiene tabla de la que leerlo. La misma columna sirve a la ecuación de retardo y, desde VE-2, al racional modificado (umbral de escorrentía Po = 5000/CN − 50 y coeficiente C de la ecuación 35) | La exigen `retardo_scs` y toda cuenca de 10 km² o más: sin él, ese punto se detiene. Bajo 10 km² y con otro método, puede ir vacía |

**CSV de la estación** — una fila por año; un archivo puede traer varias estaciones:

| Columna | Unidad | Origen | Qué es | Si falta |
|---|---|---|---|---|
| `estacion` | texto | **SENAMHI** | Nombre de la estación | La carga se detiene |
| `anio` | año | SENAMHI | Año del registro; uno por año y estación | La carga se detiene |
| `p24_mm` | mm | SENAMHI | Precipitación máxima en 24 horas de ese año. Un **0** es un dato y se admite (excluye a la log normal, y la memoria lo dice) | La carga se detiene |
| `fen` | `si` / `no` | **Estudio hidrológico** | Si ese año fue del fenómeno El Niño. Es un **hecho** que declara quien entrega la serie; el programa no lo deduce del valor | La carga se detiene: la serie tiene que declarar sus años FEN, **año por año**. Una celda vacía no se lee como «no» |

La relación con que la lluvia de 24 horas se lleva a la intensidad tampoco es una
columna: es el criterio `relacion_intensidad_duracion`. Desde VE-5 admite
`idf_regional_ec17`, la ecuación (17) del Manual (I = K·T^m / t^n), y entonces los tres
factores de la zona son el criterio `factores_idf_regional` [S], sin valor de archivo,
que se declara como diccionario `{"K": …, "m": …, "n": …}` (I en mm/h, T en años, t en
minutos) con la trazabilidad del estudio regional de curvas IDF del que salen.

Qué se hace con los años FEN **no** es una columna: es el criterio
`homogeneidad_serie_fen` (`serie_completa`, `serie_sin_fen` o `dos_poblaciones`), sin
valor de archivo, que se declara con `--declarar`. Rige sólo el caudal que el programa
**calcula**: a un `Q_m3s` declarado no se le atribuye ningún tratamiento. Declarar
`serie_sin_fen` cuando da **menos** lluvia que la serie completa incumple la regla de
la hoja de ruta (adoptar el más conservador) y **detiene** el cálculo hidrológico del
punto, con las dos lluvias en el mensaje: el remedio es declarar `serie_completa` o
traer el caudal del estudio en `Q_m3s` (ficha `T1-09`). Si da igual o más, pasa. Los años faltantes de la serie no se rellenan: la serie entra
como está, y la memoria imprime de qué periodo es, cuántos años tiene y cuáles le
faltan. Con menos de 5 años no hay ajuste; con menos de 25, un aviso.

Cuatro criterios más gobiernan el cálculo y tienen valor de archivo: la duración mínima
de la lluvia de diseño (`duracion_minima_lluvia_min`, [C], 5 min), el trato de una
cuenca fuera de la población de su fórmula (`tc_fuera_de_la_poblacion_del_metodo`, [A],
«no evaluar»), el coeficiente de uniformidad con la fórmula de Témez
(`coeficiente_uniformidad_temez`, [A], «aplicar»; rige sólo el uso híbrido bajo 10 km²:
en el racional modificado K es parte de la ecuación 29 y va siempre) y el coeficiente de
las superficies viales (`coeficiente_escorrentia_superficie_vial`, [C]). Los tres
primeros no los lee el racional modificado, que trae su propia intensidad (ecuación 34)
y su tiempo de concentración desde 0.25 h. Desde VE-2, un quinto: el factor de intervalo
fijo de la serie (`factor_intervalo_fijo_p24`, [A], 1.00, ventana 1.00-1.13), que
multiplica cada máximo anual de `p24_mm` antes del ajuste; con 1.00 la serie entra tal
cual, como la usa el Manual (ficha `VE2-D`).

---

## 3. Datos externos — `--datos-externos` y sus banderas

Lo que no es columna del CSV entra por un JSON aparte (`servicio.CLAVES_EXTERNAS`), por
punto o global, o por su bandera de línea de comandos. Las veintiuna claves (ocho hasta
T-2, que sumó `seccion_receptor_medida` y `acceso_mantenimiento_previsto`; doce hasta
T-6, que sumó `bombeo` y `peralte`; dieciocho desde T-8, que sumó las seis de la Fase 6;
veintiuna desde T-9, que sumó las tres de la cuneta de la Fase 10, las tres últimas de
la tabla; y dos más desde la Fase 10 con bordillo, `Sx_bordillo` y `fin_tramo_cuneta_km`,
que siguen a esas tres):

| Clave | Unidad | Origen | Qué es | Si no se declara |
|---|---|---|---|---|
| `luz_m` | m | Topografía / QGIS | Abertura libre que el cruce exige de la estructura. Decide alcantarilla o puente (umbral 6.0 m) | El punto no se clasifica ni se dimensiona |
| `TW_m` | m | **ANA / Junta** (o escenario declarado) | Tirante del receptor sobre el fondo de la salida, declarado a mano. Es la vía 1 del TW y manda sobre las demás | Se intenta `cota_TW`, luego `Q_receptor_m3s`, luego los dos escenarios acotados con `seccion_receptor`; por último, el criterio `TW_receptor` |
| `longitud_m` | m | Trazo | Longitud del conducto, cuando se quiere declarar en vez de calcular (medida sobre la sección transversal del cruce) | La calcula la Fase 7.B con el método del criterio `metodo_longitud_conducto` (por extremo: cotas, ancho, talud, esviaje y pendiente) |
| `Q_m3s` | m³/s | Estudio hidrológico · ANA / Junta | El mismo dato de la columna, para los puntos que la dejan vacía (Familia C) | Vale la celda del CSV |
| `procedencia_caudal_del_punto` | objeto: `componentes` (cada uno con `que`, `caudal_m3s`, `depende_de_la_lluvia` y `fuente`, y con `estacion` y `anios` [primero, último] si depende de la lluvia), `documento` y `fecha`; y, opcional, `confirmacion_operador` (`entidad`, `documento` y `fecha` ISO): el documento de quien opera el canal | Estudio hidrológico · ANA / Junta | Sólo por punto (2026-12-08): de qué partes se compone un Q **declarado** (p. ej. el caudal de un canal más el de una cuenca que cae en él) y cuáles se calcularon con la lluvia, con qué serie. El programa comprueba que las partes sumen el Q del punto (± 0.5 l/s; si no, el dato es inválido), lo imprime y la fila 3.2 del Tablero 3 lo lee; **no rehace el cálculo de las partes**. Desde la auditoría del 09/12/2026 (M-5) la fila **3.1** sólo se resuelve si todas las obras de la Familia C traen la `confirmacion_operador`; si no, sigue abierta y es una condición del cierre | El Q declarado se toma entero, sin partes: en la Familia C la fila 3.2 lo nombra «no depende de la serie» y la 3.1 queda abierta |
| `S_conducto` | m/m | Trazo | Pendiente del barril, cuando no es la del cauce. Admite **0** (barril horizontal, HDS-5 num. 3.3.4) desde T-2; negativa, no | Vale `S_cauce`, o el límite de pendiente adoptado (`pendiente_minima_conducto` / `pendiente_maxima_conducto`) cuando la del cauce lo traspasa; la memoria imprime cuál de los orígenes fue (T-6) |
| `S_cauce` | m/m | Topografía / QGIS · ANA / Junta | La misma de la columna, para la Familia C (pendiente del canal) | Vale la celda del CSV |
| `L_hidraulico_m` | m | Estudio hidrológico | Longitud de cuneta (o de bordillo) a la que se agota su capacidad (Familia B, Fase 10). Declarada **gana** | Desde T-9 la calcula la Fase 10 (M10) con la sección y el revestimiento de la cuneta (criterios `seccion_cuneta` [A], con el mínimo de la Tabla Nº 34 para región muy lluviosa como valor de archivo, y `revestimiento_cuneta` [A]), `S_cuneta` y el aporte del punto: con el tramo del alivio conocido y el caudal declarado, Q / s (Q / (s_menor + s_mayor) con `fin_tramo_cuneta_km`); si no, la escorrentía específica por `ancho_tributario_m`. Con `tipo_drenaje_longitudinal` = `bordillo` (§3.5) la capacidad es la del bordillo (HEC-22, Ec. (5.2)) y pide además `Sx_bordillo`. Si falta un dato que haga falta, la etapa de espaciamiento del punto se detiene nombrándolo |
| `bombeo` | m/m | Trazo | Bombeo de la plataforma en el cruce, como pendiente transversal media de la semiplataforma (sección típica; DG-2018 núm. 304.05). `0.02` = 2 %. Por el JSON, por `--bombeo` o por su campo de la pestaña 1 (VE-5). **Excluyente con `peralte`** en un mismo punto | La plataforma se toma horizontal a la cota de rasante, y la memoria lo **avisa** con lo que cada 1 % acortaría la longitud |
| `peralte` | m/m | Trazo | Peralte de la plataforma en el cruce, con signo (DG-2018 núm. 304.06): positivo sube el borde del lado de la **entrada** del conducto y baja el de la salida. Por el JSON, por `--peralte` o por su campo de la pestaña 1 (VE-5). **Excluyente con `bombeo`**: una sección tiene uno u otro, y el punto en curva anula un bombeo global declarando `bombeo` = 0 | Vale cero: los dos bordes a la misma cota |
| `categoria_tr` | texto | Estudio hidrológico | Fila de la Tabla N° 02 que corresponde al cauce (quebrada importante o menor) | Familia A: la decide `area_ha` contra el criterio `umbral_area_quebrada_importante_ha`. Familia B: fila fija |
| `desnivel_perfil_canal_m` | m (admite cero) | **ANA / Junta** (perfil longitudinal del canal) | Desnivel F de la lámina normal del canal entre aguas arriba y aguas abajo del cruce, que el perfil del canal provee (USBR *Design of Small Canal Structures* 1978, núm. 2-6). **Familia C**: VC3 (VE-3.6) lo compara con las pérdidas de la obra —(cota de entrada + HW) − (fondo del canal aguas abajo + TW)— en la tabla de la Fase 5, al lado de VC1, de modo que la progresión agranda la sección hasta no alterar la rasante hidráulica del canal | En un paso de canal, `DatoFaltanteError` (desde VE-3.10, decisión del dueño): el punto se detiene en el bucle de MD, a los dos alcances, pidiendo el dato; hasta VE-3.10 VC3 no tenía fila y 7.B lo avisaba. Con 0, la obra no puede perder nada respecto del canal |
| `borde_libre_canal_del_punto_m` | m (admite cero) | **Proyectista** (sección medida del canal y su Q) | Resguardo que el canal tiene HOY en el cruce: altura − tirante normal − v²/2g con su Q en la sección medida. Es una opción de la obra (`PuntoCritico.opciones`, `OpcionesDeObra.borde_libre_canal_m`). **Familia C**: VC1 lo usa EN LUGAR del criterio `borde_libre_canal_m` en esa obra; no pasa por la banda del criterio porque es un dato del cruce, no una elección | Vale el criterio `borde_libre_canal_m` |
| `carga_velocidad_canal_m` | m (admite cero) | **Proyectista** (solo para reemplazar el valor calculado) | v²/2g del canal aguas abajo DECLARADO a mano (`OpcionesDeObra.carga_velocidad_canal_m`). **Familia C**: VC3 suma la carga de velocidad del canal a la lámina de aguas abajo y compara energías: la obra no levanta la línea de energía del canal (USBR 1978, núm. 2-6). La app la CALCULA con el caudal del canal y su `seccion_receptor_medida` (tirante normal por Manning, v = Q/A; `M5.carga_velocidad_canal`); el valor declarado solo la reemplaza | VC3 la calcula con la sección medida del canal; sin sección medida, compara láminas (hv = 0) |
| `conducto_marco_del_punto` | booleano (`true` / `false`) | **Proyectista** | Opción de la obra (`OpcionesDeObra.conducto_marco`). `true`: la obra de las Familias A o B prueba el marco de concreto reforzado (la serie `secciones_cajon_normalizadas`) en lugar de los tubos (MC-HHD 4.1.1.3.4 a: suelo de fundación deficiente, o cuando ningún tubo cierra). `false`: solo tubos, también con la búsqueda de alternativas activa | Rige la familia: A y B tubos (con la búsqueda activa, tubos y al final el marco) |
| `perfil_via_sobre_conducto` | lista de pares `[distancia_m, cota_rasante_msnm]` | **Trazo** (diseño geométrico de la vía, modelo del corredor) | Perfil de la rasante sobre el eje del conducto, bajo la calzada, con la distancia horizontal medida desde la boca de entrada (`OpcionesDeObra.perfil_via`). Con él la cobertura se juzga en TODOS los puntos con la clave en su pendiente: la G1 usa la rasante equivalente R = min(z(s) + S·s) en lugar de la rasante del cruce (AASHTO LRFD 12.6.6.3 fija una cobertura mínima, no un punto donde medirla), V7 pesa el relleno mínimo y el pórtico del marco combina el mínimo y el máximo. Distancias ≥ 0 y estrictamente crecientes; cotas finitas. Se escribe con su fuente (el modelo del que sale) y no se ajusta a mano; el programa no lo contrasta con la rasante del CSV en el cruce, así que debe salir del mismo modelo. En un tubo, la clase, plancha o perfil elegido tiene que llegar del relleno mínimo al máximo | La cobertura se mide en el cruce con la rasante del CSV, como siempre, y la memoria no habla de perfil |
| `losa_portante_del_punto` | booleano (`true` / `false`) | **Proyectista** (planos de la obra) | Opción de la obra (`OpcionesDeObra.losa_portante`), solo en un marco: `true` declara que la losa superior soporta directamente el pavimento y que la obra lleva losas de aproximación. La G1 exige entonces solo clave ≤ rasante (la losa puede entrar en el paquete), el pórtico carga la rueda sin relleno (IM entero, 4.6.2.10) y arma la distribución de 9.7.3.2, y V4 admite su excepción CONDICIONADA si además el agua a la entrada queda bajo el techo interior (HW ≤ altura interior, que se calcula). Si falta una de las tres condiciones, V4 se verifica como siempre | `false`: la losa lleva su cobertura y V4 su resguardo |
| `via_de_entrada_confina_embalse_del_punto` | booleano (`true` / `false`) | **Proyectista** (plano de la obra) | Opción de la obra (`OpcionesDeObra.via_de_entrada_confina_embalse`), solo con `perfil_via_sobre_conducto`: `true` declara que la calzada del extremo de entrada del perfil es OTRA vía (un ramal, una glorieta) que confina el agua embalsada, con el eje detrás de su terraplén. V4 mide entonces el agua contra la subrasante de esa calzada aunque sea más alta que la del cruce, con tope en la subrasante del cruce: el agua nunca la pasa. Sin la declaración, con el perfil V4 usa la más baja entre el cruce y el borde de entrada (nunca se relaja) | `false`: V4 no se relaja por el perfil |
| `origen_cota_fondo_entrada_del_punto` | objeto `{tipo, fuente}`, con `tipo` `medida` o `de_proyecto` | **Proyectista** (el documento de la cota) | Opción de la obra (`OpcionesDeObra.origen_cota_fondo_entrada`), solo con la columna `cota_fondo_entrada` llena: dice si esa cota es una nivelación del fondo del cauce (`medida`) o la cota de proyecto del fondo de la obra (`de_proyecto`), y de qué documento sale (`fuente`: la libreta o el levantamiento; el informe o el plano, con su sección). La Fase 7 de la memoria, el JSON (`cota_entrada_origen`) y el volcado de la CLI la rotulan **DE PROYECTO** o **MEDIDA** con su fuente, y una cota de proyecto se avisa en el expediente. Declararla sin la columna es `DatoInvalidoError`: entonces la cota sale de la regla de `origen_cota_fondo_entrada` | La cota de la columna se rotula **MEDIDA** (el contrato de la columna) |
| `caja_entrada_del_punto` | objeto `{cota_borde_msnm, ancho_interior_m, largo_interior_m, alimentacion, espesor_m[, perimetro_vertedero_m, fuente]}` | **Proyectista** (planos de la obra) | Opción de la obra (`OpcionesDeObra.caja_entrada`), solo en las Familias A y B y no con el extremo cortado al talud: la boca de entrada es una caja en lugar del cabezal con aleros. El agua entra por el borde como vertedero (HEC-22 Ec. 7.14, Cw 0,37, perímetro de tres lados L + 2W salvo que se declare, sin pasar el contorno libre) o por la abertura como orificio (Ec. 7.15, Co 0,67), y se toma el tirante mayor (7.3: «el resultado más conservador»); dentro, el conducto con su control de entrada o de salida. El nivel aguas arriba es el borde más ese tirante o, con la caja ahogada por el conducto, el agua de la caja más ese tirante; lo usan V5 y V8. V4 usa ese nivel si la caja recibe el **terreno** (el agua se embalsa junto a la vía) y la carga del conducto en la caja si recibe un **canal revestido**, que además debe entregar sobre el nivel de la caja (CAJA.INGRESO). La caída del borde al fondo se verifica una vez, sobre el diseño adoptado, con HEC-14 11.1.3 (CAJA.CAIDA). Las medidas en planta salen de los planos; se escriben con su `fuente` | La boca de entrada es la del cabezal, como siempre |
| `secciones_cajon_del_punto` | objeto `{serie: [[B, H], ...], motivo}` (m, texto) | **Proyectista** | Serie de marcos de ESA obra (`OpcionesDeObra.secciones_cajon` y `motivo_secciones_cajon`); un solo par es una sección declarada. Gana sobre el criterio `secciones_cajon_normalizadas` solo en esa obra: el bucle de MD recorre esa serie y ninguna otra, y la verificación es la misma. Si ningún par cumple, la obra queda «no factible» (no cae a la serie del proyecto). El `motivo` es obligatorio y la memoria lo imprime («Sección DECLARADA por la obra …») en el paso de la progresión y en la tabla de diseño; el JSON lo publica en `diseno.seccion_declarada` y el resumen CSV en la columna `origen_seccion`. Pares positivos y sin repetidos (la misma guardia del criterio). En las Familias A y B exige `conducto_marco_del_punto` = `true` (`DatoInvalidoError` si no) | Rige la serie del proyecto |
| `canal_entrada_del_punto` | objeto `{longitud_m, ancho_fondo_m, talud_HV, cota_fondo_inicio_msnm, cota_fondo_fin_msnm, perfil_terreno, tipo_terreno, regimen_flujo, material_corte[, revestimiento, bordos, fuente]}` | **Proyectista** (traza y perfil del canal: levantamiento o MDT) | El **canal excavado de entrada**, que lleva el agua del terreno natural a la boca cuando la entrada queda bajo el terreno. Sección trapecial (solera `ancho_fondo_m`, talud `talud_HV` en H:V); fondo al inicio y al fin **en el sentido del agua** (el fin es la boca; el inicio tiene que ser más alto); `perfil_terreno` = `[[s, cota], ...]` a lo largo de la traza con s de 0 a `longitud_m`; `tipo_terreno` y `regimen_flujo`, fila y columna de la Tabla N° 11; `material_corte`, columna de la Tabla 304.10 del DG-2018 (`roca_fija`, `roca_suelta`, `grava`, `limo_arcilloso_o_arcilla`, `arenas`); `revestimiento` `ninguno` o `concreto` (sin él lo decide el cálculo); `bordos` `{altura_sobre_fondo_m, ancho_corona_m, talud_exterior_HV}`, los dos bordos de tierra si el terreno solo no contiene el agua. Con el caudal de diseño `MC_canales` calcula el tirante normal (Manning, n de la Tabla N° 32) y el crítico, y verifica: **CE1** velocidad frente a la Tabla N° 11 sin revestir o la N° 33 revestido (se reviste si la supera, núm. 4.1.2.1 e), o si la pendiente pasa del 2 %, núm. 4.1.2.2, por analogía); **CE2** el canal contiene el agua: **no cumple** si el tirante normal no cabe entre el terreno o los bordos; si solo falta el borde libre (0,1524 m, WSDOT 5-5 [C]), **aviso**; **CE3** talud frente a la Tabla 304.10 (una celda «\*» es método no evaluable: banquetas o estudio de estabilidad); **CE4** el fondo en la boca frente a la cota de entrada de 7.B (tolerancia `desajuste_empalme_canal_m`); **CE5** régimen de llegada (aviso si es supercrítico) y aviso si la entrada queda más de 0,61 m bajo el terreno (HEC-14 2.1.2). A expediente, metrado: 208.A (m³ de corte), 205.A (m³ de bordos, con el corte), 209.A (m³ al DME) y, revestido, 510.A (m). Familias A y B | La obra no tiene canal de entrada: nada cambia |
| `canal_salida_del_punto` | objeto: los campos del de entrada `[, cota_agua_fin_msnm, zona_inundada, rapida]` | **Proyectista** (traza y perfil hasta el receptor) | El **canal excavado de salida**, de la boca al receptor: los mismos campos, con el **inicio en la boca**, y opcional `cota_agua_fin_msnm`, el nivel del receptor donde entrega. Las mismas verificaciones (**CS1** a **CS4**, con la cota de salida de 7.B; **CS2** pide que el agua quepa en **todo** el canal, hasta donde entrega). `zona_inundada` `{tipo, cota_agua_msnm, documento, fecha, metodo}`, con `tipo` `embalse_de_obra` o `bajo_inundable`, declara el agua en que desemboca durante la crecida: donde cubre el nivel del canal, lo que el terreno no contiene es **aviso** y no incumplimiento, y CS5 exige que el TW de la obra no quede bajo ella; donde no llega, no excusa nada. `rapida` `{ancho_m, talud_HV, cota_entrega_msnm, perfil_terreno, espesor_concreto_m, profundidad_dentellon_m, receptor}`, la **rápida con bloques** (USBR Tipo IX, HEC-14 núm. 7.3) con que baja a un receptor más hondo: `perfil_terreno` arranca (s = 0) en el fin del canal y llega hasta el pie; se dimensiona sola y da **CS6** (los límites de HEC-14), **CS7** (la velocidad al pie frente a la Tabla Nº 11), un aviso con la autorización del cauce y su metrado. Y **CS5**: el TW con que se diseñó la obra (cota de salida + TW de la Sec. 1.3) no puede quedar bajo el nivel que impone el canal (z + y_n si es de pendiente suave, o el del receptor si es mayor; z + y_c si es de pendiente fuerte), con la misma tolerancia; por encima, aviso. El canal **no cambia** el TW ni la obra: los comprueba. Familias A y B | La obra no tiene canal de salida: nada cambia |
| `espesor_pared_cajon_del_punto_m` | m | **Proyectista** | Canto del marco de ESA obra (`OpcionesDeObra.espesor_pared_cajon_m`): gana sobre el criterio `espesor_pared_cajon` en esa obra, para que el marco grande que pide más canto (A2) no engrose los chicos. Pasa por la guardia del criterio al cargarse (`criterios_adoptados.verificar_declaracion`); el marco lo lleva en `Material.espesor_marco_m` | Vale el criterio `espesor_pared_cajon` |
| `n_barriles_del_punto` | entero (1 a `n_barriles_max_obra`) | **Proyectista** | Barriles de la obra (`OpcionesDeObra.n_barriles`): tubos en paralelo en las Familias A y B, o celdas del marco. Cada barril lleva Q/N (HDS-5 núm. 5.4.3). Gana sobre el criterio `n_celdas_cajon` en el marco. Con más de un barril, V6 (MC-HHD 4.1.1.3.4 a) sigue decidiendo: sin `arrastre_de_solidos` = `false` no se acepta. Los tubos se separan s = D/2 con un mínimo de 0,60 m en el concreto (EG-2013 506.08, exigencia, sin tope) y entre 0,40 y 1,00 m en el TMC y el HDPE (MC-HHD 4.1.1.3.4 a); el cabezal (M9) y la zanja (M12) toman el ancho n·Bc + (n − 1)·s | Un tubo, o `n_celdas_cajon` en el marco; con la búsqueda activa (`busqueda_alternativas_obra` = `activa`), de 1 al tope |
| `embocadura_conducto_del_punto` | texto: `escuadra`, `bisel`, `aletas` o `mitered` | **Proyectista** | Embocadura de la obra (`OpcionesDeObra.embocadura`). M2 la traduce a su carta de la Tabla A.1 y a su fila de la Tabla C.2 del HDS-5 según el conducto (`M2.EMBOCADURAS_DEL_TUBO`, `M2.EMBOCADURAS_DEL_MARCO`): en el tubo, escuadra o aletas = cabezal con borde a escuadra, bisel = anillo biselado de 45°, mitered = extremo cortado al talud (sin carta para el concreto: no se prueba); en el marco, escuadra = cabezal recto, aletas = aleros de 30 a 75°, bisel = cabezal recto con bisel de 45°. El cabezal (M9) y la protección de entrada (M6) la siguen; el extremo cortado al talud no lleva cabezal (la Fase 9 lo dice como método no evaluable) | La de los criterios del proyecto (`embocadura_cajon`, `ke_entrada`); con la búsqueda activa, escuadra, la mejorada y la tercera, en ese orden |
| `seccion_receptor_medida` | objeto: `b_m` (m), `z_HV` (H:V), `S` (m/m), `n` (—), `altura_total_m` (m) | Topografía / QGIS · **ANA / Junta** | Sección **medida** del cuerpo receptor (levantamiento): ancho de solera, talud, pendiente longitudinal, n de Manning y profundidad total. Gana sobre el criterio `seccion_receptor` en las vías 3 y 4 del TW (T-2, `INF-3.2.8`). **En un paso de canal (Familia C) es la sección del MISMO canal**, y desde T-3 la lee además 7.B para la sobreelevación de la lámina del canal y la longitud mínima del remanso aguas arriba (`M7.remanso_canal`, aviso; desde la auditoría de T-3 calcula además el tirante crítico del canal y **no concluye**, sin cifra, si el canal es de pendiente fuerte o si VC2 está fuera de tolerancia) | Rige la sección **adoptada** del criterio `seccion_receptor`, y la memoria lo dice con un aviso: «seccion adoptada [A] por falta de levantamiento». Si se declara incompleta, la carga se detiene: no se completa con la del criterio. En la Familia C, sin ella el remanso del canal sale «no se evaluo», con aviso: la sección adoptada de un dren no sustituye a la del canal |
| `acceso_mantenimiento_previsto` | booleano (`true` / `false`) | **Proyectista** (planos) | Si los planos del punto prevén el acceso de mantenimiento que declara el criterio `acceso_mantenimiento_v2b` (Manual, num. 4.1.1.3.7 d)) (T-2, `INF-0.5`) | No se afirma nada. Con `false`, la memoria y la CLI imprimen un aviso; no cambia ningún veredicto |
| `arrastre_de_solidos` | booleano (`true` / `false`) | **Estudio hidrológico** · reconocimiento del cauce (en un canal, Junta de Usuarios) | Si el cauce del punto arrastra palizada, troncos o material de cauce: la «capacidad de arrastre del curso natural» del Manual, núm. 4.1.1.3.4 a) (pág. impresa 72). [S] por punto, o global. Sólo cuenta con un marco de más de una celda (`n_celdas_cajon` > 1): con `false` V6 acepta la multicelda (VE-5, fichas EXT-2-01 y T3-05) | V6 no acepta la multicelda (la recomendación de sección única rige) y dice qué dato falta; con una celda no se consulta |
| `tipo_terreno_receptor` | texto: una fila de la Tabla N° 11 (`arena_fina_no_coloidal` … `graduado_grava_a_piedras_mayor_20cm`) | **EMS** · reconocimiento del cauce | Material del cauce **receptor**, sobre el que descarga la salida: la fila de la Tabla N° 11 del Manual (velocidades máximas admisibles en canales no revestidos, num. 4.1.1.3.6, pág. 77) (T-8, `INF-3.3.7`) | La Fase 6 dimensiona la protección igual y **avisa** que no comparó la velocidad de salida con la admisible del terreno. Con el dato, el contraste **informa**: si la velocidad la supera, el terreno necesita la protección; si no la supera, el terreno la resistiría según la tabla, y la protección **se mantiene** —suprimirla queda sujeto a inspección de campo (HDS-5 núm. 5.3.2)—. Si la velocidad se tomó al tirante crítico (control de salida con el TW bajo el crítico) es una cota inferior y el contraste no concluye |
| `tipo_terreno_entrada` | texto: una fila de la Tabla N° 11 | **EMS** · reconocimiento del cauce | Material del cauce de **aproximación**, aguas arriba de la entrada: la misma fila (T-8, `INF-5.1.13`) | La protección de entrada declara su revestimiento y **avisa** que no se comparó la velocidad en la boca con la admisible |
| `regimen_flujo_descarga` | texto: `intermitente` / `permanente` | **Estudio hidrológico** | La columna de la Tabla N° 11: si el cauce lleva agua sólo en avenidas o todo el año. Vale para la entrada y para la salida (T-8) | Sin él no se compara con la Tabla N° 11 (el aviso lo nombra) |
| `material_lecho_salida` | objeto: `tipo` (`no_cohesivo` con `D84_m` y `D16_m` en m, o `cohesivo` con `IP` y `Sv_Pa` en N/m²), `pasa_200_pct` (%) y, desde N3, `D85_m` y `D15_m` (m, juntos). Con `tipo`, además, `cota_superior` (texto: el ensayo que falta, cuando el suelo se declara por el lado que da la hoya mayor; solo con él vale `Sv_Pa` = 0) y `medida` contra la hoya (`cabezal`, por defecto: baja hasta su fondo; `enrocado`: llega hasta su final) | **EMS** (granulometría, límites de Atterberg, compresión no confinada saturada) | Suelo del lecho a la salida: con él se estima la hoya de socavación local por HEC-14 Cap. 5 (Ec. 5.1 no cohesivo; 5.2–5.4 cohesivo, IP de 5 a 16), se elige la columna del geotextil de filtro de EG-2013 (Tabla 511-06) (T-8) y, con `D85_m` y `D15_m`, se da la ventana del filtro granular de HEC-11 Sec. 4.4.1, Ec. (14) (N3) | La hoya **no se estima** —no se supone un suelo— y la corrida lo avisa; el filtro se declara como requisito sin elegir columna ni ventana granular. Un `tipo` sin sus dos campos, o un campo del otro tipo, detiene la carga; también cuatro percentiles fuera de orden (`D15_m` ≤ `D16_m` ≤ `D84_m` ≤ `D85_m`), y `D85_m` sin `D15_m` (o al revés), como dato faltante del otro. Con un lecho `cohesivo` la ventana granular no se declara: la Ec. (14) queda fuera del marco de HEC-11 y se avisa que la vía es el geotextil |
| `duracion_caudal_pico_min` | min | **Estudio hidrológico** | Duración del caudal pico del hidrograma de diseño: el tiempo t de la hoya de socavación de HEC-14 (T-8) | Rige el criterio [A] `duracion_caudal_pico_socavacion_min` (**360 min**, elección del proyecto en la ventana 30–360: HEC-14 num. 5.1.2 recomienda 30 min «lacking this knowledge» y dice que con ellos se alcanza de 2/3 a 3/4 de la hoya máxima): la corrida lo avisa con la profundidad a 30 min al lado. Por debajo de 30 min la fuente dice que sus exponentes no aplican: la hoya se estima con 30 min como cota superior, con aviso |
| `profundidad_socavacion_estimada_m` | m, un número positivo, o el objeto `{valor, documento, fecha, metodo}`; el 0 (lecho de roca) **sólo** entra con el objeto, porque apaga una condición del cierre (auditoría del 09/12/2026, m-3); **medida desde la cota que fija el criterio `referencia_profundidad_socavacion`** (por defecto, el fondo del cauce receptor al pie de la salida) | **Estudio de socavación** del cauce receptor | Profundidad de socavación a la salida de un estudio del cauce. **Gana** sobre la hoya que estima el programa y es la que se entrega al desplante del cabezal de salida (HEC-14 num. 5.1.3), con la cota del fondo de la hoya (T-8) | Se entrega la estimada (si el lecho está declarado) o ninguna, con aviso; si la declarada es menor que la estimada, la corrida lo avisa |
| `ancho_tributario_m` | m | **Trazo** | Ancho de la faja que drena a la cuneta por metro de cuneta: semiplataforma, berma y talud de corte que vierten a ella (sección típica, DG-2018). Familia B (T-9) | Hace falta sólo cuando el tramo del alivio no se conoce o el caudal se calcula: entonces, sin él (ni `L_hidraulico_m`), la Fase 10 no calcula la longitud por capacidad y se detiene nombrándolo. No se deduce del `ancho_plataforma` |
| `S_cuneta` | m/m | **Trazo** | Pendiente longitudinal de la cuneta que descarga en el alivio, la de la rasante en el tramo (perfil longitudinal). Entra a Manning. **No se deriva del CSV**: `cota_rasante` es la rasante en cada cruce, y la pendiente de la cuneta es la local del tramo, con sus curvas verticales. Con el **bordillo** es la S<sub>L</sub> de la Ec. (5.2) de HEC-22: la pendiente longitudinal de la cuneta de calzada junto al bordillo, que HEC-22 llama precisamente cuneta (*gutter*), y por eso no tiene nombre propio. Familia B (T-9) | Sin ella no hay capacidad de la cuneta: **VB2** (el caudal de aporte contra la capacidad, la condición literal del Manual) no se evalúa —con `L_hidraulico_m` declarado, sólo se avisa— y, sin la longitud declarada, la Fase 10 se detiene nombrándola. Fuera de 0.5 % < i < 2 % (Manual de Hidrología núm. 4.1.2 c)) la corrida **avisa**, con el mínimo del DG-2018 (núm. 304.11) al lado; con el bordillo, la misma banda —es del drenaje longitudinal entero— con el 0.5 % deseable y el 0.3 % mínimo absoluto de HEC-22 (núm. 5.2.2) al lado |
| `inicio_tramo_cuneta_km` | km (admite 0) | **Trazo** | Progresiva donde empieza, del lado de progresivas **menores**, el tramo de cuneta que descarga en el alivio (punto alto de la rasante, inicio del corte, otra obra de drenaje transversal). **Gana** sobre la obra anterior del CSV; no puede ser posterior a la obra (la etapa se detiene con `DatoInvalidoError`). Familia B (T-9) | El tramo empieza en la obra anterior en progresiva —de Familia B, o de Familia A por el criterio `obras_familia_a_extremo_de_cuneta` (`si` por defecto)—; si no hay ninguna, **VB1 no se evalúa** y es un **bloqueo** del punto que espera este dato: la longitud del tramo no se supone. La cuneta que VB1 no mira (entre la obra anterior y el inicio declarado, y la del lado de progresivas mayores cuando la obra siguiente no es otro alivio) se avisa |
| `Sx_bordillo` | m/m | **Trazo** (sección típica: bombeo o peralte del lado del bordillo) | Pendiente transversal del pavimento junto al bordillo, la S<sub>x</sub> de la Ec. (5.2) de HEC-22. Sólo con `tipo_drenaje_longitudinal` = `bordillo` (§3.5). Familia B (Fase 10 con bordillo) | Con la cuneta no se lee. Con el bordillo, sin ella no hay capacidad: VB2 no se evalúa —con `L_hidraulico_m` declarado, sólo se avisa— y, sin la longitud declarada, la Fase 10 se detiene nombrándola. Un valor ≥ 1 delata una pendiente en porcentaje y detiene la carga |
| `fin_tramo_cuneta_km` | km | **Trazo** (perfil longitudinal y proyecto de drenaje longitudinal) | Progresiva donde **termina**, del lado de progresivas **mayores**, el tramo de cuneta o de bordillo que llega al alivio en el otro sentido (punto alto de la rasante, fin del terraplén). Tiene que ser **posterior** a la obra (si no, la etapa se detiene con `DatoInvalidoError`). Familia B (Fase 10 con bordillo) | VB1 mide sólo el tramo del lado de progresivas menores y la corrida avisa del otro, como siempre. Declarado: **VB1+** mide este tramo contra el espaciamiento máximo del punto; con los dos tramos conocidos el caudal del punto se reparte entre ellos por longitud —**VB2** juzga la parte del lado menor y **VB2+** la del mayor— y la longitud por capacidad se calcula con q' = Q / (s_menor + s_mayor). Se avisa si el tramo pasa por la obra siguiente, si queda un hueco hasta una obra siguiente de Familia A, o si se superpone con el tramo del lado menor de otro alivio |

| `ancho_derecho_via_m` | m | **Trazo** (la resolución que aprueba el derecho de vía del tramo; DG-2018 núm. 304.07.02) | Ancho **total** de la faja del derecho de vía en el cruce. V5 compara con su **mitad** la extensión del embalse aguas arriba, con el método que declare `remanso_derecho_via`. Familias A y B (en la C, V5 se sustituye por VC1). Por punto o global (T-7b) | Sólo se lee con `remanso_derecho_via` declarado y a nivel de expediente; entonces, sin él, V5 se detiene con `DatoFaltanteError`. **No tiene valor por defecto**: el mínimo de la Tabla 304.09 (si la clase de vía está declarada) y los 5.00 m del núm. 304.07.02 se **contrastan y se avisan**, no lo sustituyen |
| `Q_evento_extremo_m3s` | m³/s | **Estudio hidrológico** | Caudal del periodo de retorno que declare `TR_evento_extremo`, para V8. No puede ser menor que el de diseño. Por punto o global (T-7b) | Sólo se lee con `TR_evento_extremo` declarado; entonces, sin él, V8 se detiene con `DatoFaltanteError`. El programa **no lo escala** del caudal de diseño |
| `TW_minimo_m` | m (admite 0: salida libre) | **Estudio hidrológico** · hidráulico del receptor | Opcional. Tirante **mínimo** del receptor sobre el fondo de la salida que puede coincidir con el caudal de diseño (un bajo o un embalse que se llena después). Con él se dimensiona la **poza de enrocado** de HEC-14 (ejemplo del núm. 10.1: con varios TW, el más bajo); la protección aguas abajo sigue con el de diseño. No mayor que el TW de diseño | La poza se dimensiona con el TW de diseño y la memoria lo declara en su alcance |
| `enrase_enrocado_salida` | objeto `{cota_fin_msnm, perfil_terreno, fuente}` | **Topografía** (perfil del terreno desde la boca de salida) | Opcional. Donde el terreno queda **sobre la solera** y no hay canal de salida, el enrocado sube de la solera a `cota_fin_msnm` en su final y el agua sale sobre el terreno. `perfil_terreno` son pares `[s, cota]` desde la boca (s = 0) hasta el final del enrocado o más allá. La Fase 11 mide el corte (501) sobre el enrocado | El enrocado se mide horizontal, a la cota de la solera |
| `TW_evento_extremo_m` | m (admite 0: salida libre) | **Estudio hidrológico** · hidráulico del receptor | Tirante del receptor sobre el fondo de la salida **en ese evento**. No se reutiliza el de diseño: el receptor sube con la avenida (T-7b) | Con el caudal declarado y sin él, V8 se detiene con `DatoFaltanteError` |
| `cota_afectacion_aguas_arriba_msnm` | msnm (admite cero y signo: es una cota) | **Topografía** del cruce (levantamiento del cauce y del límite del derecho de vía aguas arriba) | La cota del terreno o del bien a proteger en el **límite del derecho de vía aguas arriba**. V5, con el método `cota_de_afectacion` de `remanso_derecho_via` —el criterio de nivel que el HDS-5 núm. 2.2.5 sostiene—, la compara con la cota del embalse de diseño (cota de entrada + HW de M4). Familias A y B. Por punto o global (cierre de T-7b, H2) | Sólo se lee con `remanso_derecho_via` = `cota_de_afectacion` y a nivel de expediente; entonces, sin ella, V5 se detiene con `DatoFaltanteError`. **No tiene valor por defecto** |
| `seccion_cauce_aproximacion` | objeto: `b_m` (m), `z_HV` (H:V), `S` (m/m), `n` (—), `altura_total_m` (m) | **Topografía** del cauce aguas arriba del cruce (una sección típica, HDS-5 núm. 2.2.3 a.) · rugosidad del cauce natural | Sección del **cauce de aproximación**, con los cinco campos de `seccion_receptor_medida`. V5, con el método `perfil_de_remanso_paso_a_paso` de `remanso_derecho_via`, corre sobre ella el perfil de remanso desde la boca (el HW de M4 como condición de borde, paso directo) y mide hasta dónde la obra eleva la lámina más de `sobreelevacion_admisible_remanso_m` [A] sobre el tirante natural (el normal de Manning), contra la mitad de `ancho_derecho_via_m`. Familias A y B. Por punto o global (VE-4c, ficha T7B-01). Desde VE-5 V2b compara además su `n` con el del conducto (segundo indicador de sedimentación del HDS-5 núm. 5.3.3, **como aviso**, sin veredicto) | Sólo se lee con `remanso_derecho_via` = `perfil_de_remanso_paso_a_paso` y a nivel de expediente; entonces, sin ella, V5 se detiene con `DatoFaltanteError`. **No tiene valor por defecto**; si se declara incompleta, la carga se detiene. Una lámina por encima de `altura_total_m` deja V5 «método no evaluable» |
| `longitud_cresta_desborde_m` | m | **Trazo** (perfil longitudinal de la vía en el cruce) | Longitud de la cresta por la que la plataforma desborda, medida **a lo largo de la vía**: la L de la Ec. 3.9 del HDS-5 (núm. 3.1.5), con la curva vertical en columpio representada por **un solo tramo horizontal** a la cota de desborde que V8 ya usa (Figura 3.12B). V8, con el umbral `desborde_admitido_con_terraplen_protegido`, reparte el caudal del evento extremo entre el conducto y la plataforma con ella. El ancho de la cresta en la dirección del flujo es la columna `ancho_plataforma`. **Coherencia con el tirante (VE-5 fixve4):** el programa mide HW_r sobre la cota de desborde, que en un columpio es el punto bajo y da el tirante MAYOR; con un solo tramo la fuente usa el tirante **hidráulico** (área de desborde en el columpio / ancho superficial, HDS-5 pág. 3.16), que el programa no calcula porque el perfil del columpio no es dato. Declarar el ancho superficial con el tirante máximo sobrestima Q_o: la L declarada tiene que ser la longitud equivalente al tirante sobre el punto bajo, L_eq = T·(y_h/HW_r)^1.5 con el ancho superficial T y el tirante hidráulico y_h al nivel del embalse esperado (la que da el mismo C_d·T·y_h^1.5 de la fuente), y su memoria lo dice. Por punto o global (VE-4d) | Sólo se lee con `umbral_no_colapso_evento_extremo` = `desborde_admitido_con_terraplen_protegido` y a nivel de expediente; entonces, sin ella, V8 se detiene con `DatoFaltanteError`. **No tiene valor por defecto** ni techo |

Las cuatro primeras claves de V5 y V8 las abrió T-7b (decisión del dueño del proyecto del
2026-11-13; la cuarta, la cota de afectación, en el cierre de T-7b), la quinta, la sección
del cauce de aproximación, VE-4c, y la sexta, la longitud de la cresta del desborde de V8, VE-4d. Cada método de V5 pide **sus** datos: `embalse_a_nivel` el
ancho del derecho de vía, `cota_de_afectacion` la cota, `perfil_de_remanso_paso_a_paso` el
ancho y la sección del cauce (y el criterio `sobreelevacion_admisible_remanso_m`, sin valor
de archivo). Los **criterios** que las habilitan —`remanso_derecho_via` (el método de V5),
`TR_evento_extremo` y `umbral_no_colapso_evento_extremo` (el periodo de retorno y el umbral
de V8)— **no tienen valor de archivo**: los declara el **proyectista** (el método), y el
**Propietario** con el estudio hidrológico (el periodo de retorno y qué se entiende por
«no colapsa»). Sin declararlos, V5 y V8 se detienen como siempre y nada cambia. Con el
umbral `desborde_admitido_con_terraplen_protegido` (desde VE-4d) V8 pide además el
criterio `caudal_unitario_admisible_desborde_m2s` [A] —el caudal por metro de cresta que
la protección del talud de aguas abajo admite, sin valor de archivo: lo da el diseño de
esa protección (HEC-23, fuera del repositorio de normas)— y la clave de la cresta.

### 3.1 Ensayos de durabilidad — opcionales, por el mismo JSON (T-4)

Seis claves más entran por `--datos-externos`, en la sección `globales` (valen para todo
el sitio) o en `puntos` (una calicata; pisa al del sitio). **Son opcionales y ninguna
tiene valor por defecto**: no están en `servicio.CLAVES_EXTERNAS` —esas son datos que
alguna etapa exige— sino en `servicio.CLAVES_DE_DURABILIDAD`, y su ausencia no detiene
nada. Las aplica la matriz de durabilidad de la Fase 3 (`M2.matriz_durabilidad`, hoja de
ruta §3.4). La cadena T no las rellena ni las deduce.

| Clave | Unidad | Origen | Qué es | Qué hace la matriz con ella |
|---|---|---|---|---|
| `sulfatos_suelo_ppm` | ppm (mg/kg) | **EMS** | Sulfato soluble en agua (SO₄) presente en el suelo. La Tabla 4.4 de E.060 lo lee en % en peso: 1 % = 10 000 ppm | Fija la exposición del concreto y le **exige** cemento, a/c y f'c. No excluye |
| `sulfatos_agua_ppm` | ppm | **EMS** | Sulfato (SO₄) en el agua, la otra escala de la misma tabla | Ídem; con las dos, rige la más exigente |
| `cloruros_ppm` | ppm | **EMS** | Cloruros en suelo o agua | Para el concreto **avisa** (E.060 4.4.2 no da umbral en ppm). Para la TMC, sobre 100 ppm el suelo cuenta como agresivo por analogía con AASHTO LRFD 11.10.6.4.2a: **aviso** y exigencia de protección (o exclusión, si se declara `suelo_agresivo_lrfd_sobre_tmc` = `excluye`) |
| `pH` | — | **EMS** | pH del suelo o del agua | Fuera de 5.0–8.5 **excluye la TMC**; menor de 5.8 le **exige** protección; fuera de 5–10, suelo agresivo por analogía |
| `resistividad_ohm_cm` | ohm·cm | **EMS** | Resistividad del suelo o del agua | Menor de 1000 **excluye la TMC**; menor de 3000, suelo agresivo por analogía (**aviso**) |
| `abrasion` | texto | **Estudio hidrológico · campo** | Nivel de abrasión del sitio, uno de los cuatro de la Tabla 8-4 del WSDOT Hydraulics Manual: `no_abrasivo`, `poco_abrasivo`, `moderadamente_abrasivo`, `severamente_abrasivo`. Depende de la carga de fondo y de la pendiente además de la velocidad: **no se deduce de la velocidad** | Severo **excluye el HDPE**; moderado o severo **avisa** al metal y al concreto |

**Si no se declara ninguna**, la matriz no actúa, los tres materiales siguen candidatos y
la memoria de cada punto imprime «durabilidad: sin ensayos, matriz no aplicada» (más el
aviso fijo del Manual para la TMC, que no depende de ensayos). Los sulfatos son **el
mismo ensayo** que el dato de sitio `exposicion_quimica_ems` (recubrimiento del cabezal):
si los dos están declarados y dan exposiciones distintas, la matriz lo avisa. Cada
concentración admite de 0 a 1 000 000 ppm.

### 3.2 Dimensiones del cabezal — opcionales, por el mismo JSON (T-7a)

Desde T-7a el cabezal es **por punto**: la Fase 9 propone la geometría de los dos cabezales
(entrada y salida) de cada punto dimensionado con las reglas declaradas del criterio
`predimensionamiento_cabezal` [A], y la memoria imprime cada dimensión como «propuesta por
regla». El proyectista puede **pisar** cualquier dimensión con la clave `cabezal_declarado`
(un objeto, en `globales` o en `puntos`), y entonces la memoria la imprime como «declarada»
—y como «derivada de dimensiones declaradas» la que la regla calcula a partir de ella—
y la verifica contra el conducto y contra los mínimos con número (CB1 a CB7). Como los ensayos de durabilidad, **no** está en
`servicio.CLAVES_EXTERNAS` sino en `servicio.CLAVES_DE_CABEZAL`: ninguna etapa la exige y su
ausencia no detiene nada.

| Campo | Unidad | Origen | Qué es |
|---|---|---|---|
| `altura_total_m`, `profundidad_desplante_m`, `longitud_m` | m | **Proyectista** (plano de encofrado) | Altura total (base de zapata a corona), profundidad de desplante bajo el pie del muro, longitud del muro |
| `espesor_corona_m`, `espesor_base_muro_m` | m | Proyectista | Espesores de la pantalla |
| `ancho_zapata_m`, `espesor_zapata_m`, `ancho_punta_m` | m | Proyectista | Zapata (el talón es lo que queda) |
| `longitud_aleros_m`, `altura_final_aleros_m`, `espesor_aleros_m` | m | Proyectista | Aleros (la longitud declarada vale para los dos) |
| `ancho_zapata_aleros_m`, `espesor_zapata_aleros_m` | m | Proyectista | La zapata PROPIA de los aleros (VE-7): gana y se usa tal como llega, sin cambiarla, aunque sea menor que la del cabezal; sin ella parte de la del cabezal y crece por su estabilidad y por el armado de su talón. El ancho no puede ser menor que el fuste del alero (más la punta y la base en gravedad); un espesor bajo el mínimo del tipo sale como fila CB6 del alero que no cumple |
| `angulo_alero_largo_grados` | grados con la pared del barril, en [0, 90) | Proyectista | El α del alero LARGO de un cruce esviado (el que forma α + θ con la bajada del talud): declararlo menor lo acorta (aleros asimétricos). Con un marco, el ke y la carta siguen con el α de la regla y la corrida lo avisa |
| `longitud_losa_m`, `espesor_losa_m`, `profundidad_dentellon_m` | m | Proyectista | Losa de entrega y dentellón |
| `tipo` | texto | **Propietario** · proyectista | `voladizo_armado` o `gravedad_ciclopeo` (sin él, la regla por altura) |

Los campos del nivel superior valen para los dos extremos; dentro de `"entrada"` o
`"salida"` valen para ese extremo y ganan. **Ninguno tiene valor por defecto**: cada
dimensión tiene que ser un número finito, mayor que cero y no mayor que
`dominios.DIMENSION_CABEZAL_MAX_M`; un texto, un booleano, un cero o una clave desconocida
detienen la carga (`M9.validar_cabezal_declarado`). Sin el objeto, rige la regla.

**Desde VE-3.5 el ancho de la zapata se DIMENSIONA** cuando la geometría de la regla no
cumple la estabilidad y el punto no declaró `ancho_zapata_m`: crece por el talón en pasos
hasta cumplir E1 a E3 o hasta un tope (`M9.dimensionar_zapata_por_estabilidad`). El paso y
el tope son el criterio `dimensionamiento_zapata_cabezal` [A], con valor de archivo desde
VE-3.9 (decisión del dueño: paso 0.10 m y tope 1.5·H_c), que el proyectista puede cambiar
dentro de su ventana. **Y desde VE-3.9 también el peralte de la zapata** crece con el mismo
paso cuando su armado (punta y talón) no cumple (`M9.dimensionar_peralte_por_armado`),
re-verificando la estabilidad con cada peralte; su tope es el físico (la zapata deja
pantalla sobre ella). Un ancho o un peralte declarados ganan: se usan tal como llegan, sin
cambiarlos, y si no cumplen la fila lo dice.

Lo que el cabezal **sí** necesita del sitio no es nuevo: la profundidad de socavación a la
salida (`material_lecho_salida` o `profundidad_socavacion_estimada_m`, §3, de T-8) baja su
desplante y el dentellón de su losa; sin ninguna de las dos, el desplante de salida queda
con el mínimo de 0.80 m de E.050 (aplicado por analogía, [N→]) y la corrida lo **avisa**
con el motivo que dio la Fase 6. El ancho del derecho de vía (`ancho_derecho_via_m`) lo lee
V5 desde T-7b: está en la tabla del §3.

### 3.3 Lo que la estabilidad del cabezal necesita — del EMS (T-7b)

Desde T-7b la Fase 9 verifica la **estabilidad** de cada cabezal (capacidad portante,
excentricidad o volteo, y deslizamiento; estática y sísmica) en dos marcos. Lo que el
programa **no** puede elegir, y de quién es:

| Entrada | Por dónde entra | Origen | Sin ella |
|---|---|---|---|
| Nivel freático del cruce | columna `NF_profundidad_m` del CSV | **EMS** | Bloqueo «dato faltante» de la estabilidad de los dos cabezales del punto y de su armado, que sale de las mismas solicitaciones (medido por T-11: `docs/validacion_integral.md` §4) |
| Ángulo de fricción del relleno del trasdós | criterio `phi_relleno_trasdos` (ensayo; ventana 30–38°) | **EMS** · especificación del relleno | `CriterioPendienteError`: es lo único de los cuatro ángulos del empuje que detiene, y detiene la estabilidad y el armado de los dos cabezales de cada punto |
| Suelo de fundación: `cohesivo` (sí/no), `c_kpa`, `phi_grados`, `gamma_kn_m3`; y, si el estudio las entrega, `q_n_kpa` (resistencia portante **nominal**, para el marco LRFD), `q_adm_kpa` (presión **admisible**, para el marco ASD); en el dato del punto, la traza `documento`, `fecha` y `metodo` (obligatoria) | clave `suelo_fundacion` de `--datos-externos` (objeto, por punto o global), o el criterio de corredor `c_phi_fundacion` | **EMS** (calicata del cruce) | `CriterioPendienteError` sobre `c_phi_fundacion`. El dato del punto **gana** sobre el de corredor. Un `q_n_kpa` o `q_adm_kpa` del estudio gana sobre el calculado, cada uno en **su** marco |
| Suelo de fundación **en dos estratos** (aud3 B-2): si los parámetros de `suelo_fundacion` son los de una capa de reemplazo, `espesor_capa_m` (m, > 0, desde el desplante) y `estrato_inferior`, el terreno natural de debajo, con los mismos campos y **su propia traza** (`documento`, `fecha`, `metodo`) y, opcional, `c_u_kpa` (resistencia no drenada, > 0) | dentro de `suelo_fundacion`, por punto, o del criterio de corredor `c_phi_fundacion` | **EMS** | Con los dos, la corrida añade a cada cabezal y a cada alero E1b (capacidad portante en dos estratos, AASHTO LRFD 10.6.3.1.2d y f) y E3b (deslizamiento en el contacto, 10.6.3.4 con el factor de suelo sobre suelo), en los dos marcos: deciden y entran al dimensionamiento de la zapata. Con `c_u_kpa`, las dos se evalúan también en esfuerzos totales (10.6.3.1.2a) y rige la menor. `espesor_capa_m` sin `estrato_inferior`: una condición del cierre por cabezal. Estrato inferior drenado sin `c_u_kpa` en un punto de SUCS fino: una condición por punto. Opcionales, solo con `espesor_capa_m` y solo para el metrado (11.14 y 11.15): `sobreancho_capa_m` (m, ≥ 0, a cada lado de la zapata; sin él, el de la cama del conducto) y `geomallas_capa` (entero ≥ 0, capas de geomalla). `estrato_inferior` sin `espesor_capa_m`, o un espesor que no es positivo: `DatoInvalidoError`. Una capa cohesiva no la cubre la ecuación: las dos filas se detienen (`MetodoNoEvaluableError`). Sin ninguno de los dos, todo corre como siempre: el suelo declarado se toma como indefinido en profundidad |
| Peso específico saturado del relleno | criterio `peso_especifico_saturado_relleno_kn_m3` (ensayo) | **EMS** | Sólo hace falta si hay agua en el relleno (freático sobre la zapata, o `drenaje_trasdos` = `sin_drenaje` declarado; desde VE-3.16 el valor de archivo es `drenado`): entonces, `CriterioPendienteError` |
| Resultado de la estabilidad global del muro (E4) y del talud (E5) de cada cabezal: el FS `estatico` y el `sismico`, con `documento`, `fecha` y `metodo` (y, si viene, `programa`) | clave `estabilidad_global_declarada` de `--datos-externos` (objeto, **sólo por punto**: `{"documento": …, "fecha": …, "metodo": …, "entrada": {"E4": {"estatico": 1.6, "sismico": 1.3}}, "salida": {…}}`; la traza vale para los dos extremos o va dentro de cada uno) | **EMS** · análisis externo de equilibrio límite (VE-4a) | Nada se detiene: E4 y E5 siguen **diferidas** al expediente, con su paso y su aviso. Declarado, el programa **no lo calcula**: lo contrasta con el FS de E.050 (ASD) y con 1/φ de AASHTO 11.6.3.7 / 11.5.8 (LRFD; la fila de φ estática es `fila_phi_estabilidad_global` [A], sin valor: sin ella la fila decide sólo si las dos dan lo mismo) |
| E4 y E5 bajo sismo **por desplazamiento** (2026-12-09): en cada código, `k_y` (la k_h con que el análisis da FS = 1) y `post_licuacion` (el FS con el suelo licuado), opcionales; y, arriba, `desempeno_sismico`: `desplazamiento_admisible_m`, `fecha_admisible` (ISO, no posterior a la `fecha` del análisis), `sustento`, `k_max`, `PGV_m_s`, `revision_consecuencias` (obligatoria si el admisible pasa de 2 in) y `aceptado_por` (lista de `{quien, rol, documento, fecha}`, `rol` en `autor`, `asesor` o `entidad`) | dentro de `estabilidad_global_declarada` | **EMS** (k_y y FS) · **Propietario** (el admisible) | Sin ellos todo sigue como siempre: un FS sísmico menor que 1/φ es NO CUMPLE. Con `k_y` sale la fila E4N (o E5N): el desplazamiento de Newmark (AASHTO A11.5.2-3) contra el admisible. Mayor: NO CUMPLE, también si el FS alcanza. Dentro, y FS < 1/φ: **riesgo aceptado** (nunca «cumple») si lo firma alguien distinto del autor; sin esa firma, **una condición del cierre por proyecto** (no por cabezal). El **estático no se acoge**. `k_y` sin `desempeno_sismico`, un admisible fijado después del análisis, o un k_y que contradice el FS sísmico: `DatoInvalidoError`. `post_licuacion` da la fila E4L (o E5L) contra 1/φ de 11.5.8: NO CUMPLE, o riesgo aceptado si la licuación del punto lo es; si el EMS dice que licúa y falta, una condición del cierre por cabezal, salvo que la licuación se trate por desempeño: la cuenta la fila 0B.1 |
| Losa de entrega **monolítica que arriostra un alero contra el otro** (boca en U): `unida_al_marco` (sí/no), `documento`, `fecha`, `metodo`; opcionales, `extremos` (lista con `entrada` o `salida`; sin ella, los dos) y `acero_transversal_mm2_m` (> 0, de alero a alero en cada cara; solo lo lee el metrado) | clave `losa_arriostrante_del_punto` de `--datos-externos` (objeto, por punto) | **Proyectista** (memoria de la losa) | Sin ella todo corre como siempre. Declarada, el deslizamiento de cada muro no lo toma solo su base: con un marco (`unida_al_marco`), ninguna parte del empuje queda en ella; sin marco, la del cabezal entera y la de los aleros según el seno de su ángulo. Los momentos y la excentricidad **no** se reducen. Salen LA0, LA1 (equilibrio del conjunto: el empuje que los aleros no se equilibran contra la fricción de su base) y, con marco, LA2 (el marco como tirante, AASHTO LRFD 5.6.6.1): pueden no cumplir. Las franjas del alero a las que la losa no llega se quedan con su empuje. `unida_al_marco` en un tubo, un extremo sin aleros o sin losa de entrega, o una caja de entrada: `DatoInvalidoError`. Lo que no calcula (flexión y flotación de la losa, uniones) lo dice el aviso y va en el documento (ficha E4E5-02) |
| Capacidad portante admisible del terreno de fundación | criterio `capacidad_portante_adm` ([S] pendiente de ensayo, desde VE-3.2) | **EMS** | Desde VE-5 (ficha T7B-04) es la presión admisible de CORREDOR: entra como el `q_adm_kpa` de `c_phi_fundacion` cuando éste no lo trae, y si los dos vienen y difieren la estabilidad se detiene (`DatoInvalidoError`). El `suelo_fundacion` de un punto no la hereda |
| Geometría del talud que baja delante de la zapata del cabezal | criterio `talud_delante_del_cabezal` ([S] sin valor): `{'H_s_m', 'beta_grados', 'b_m'}` | **Topografía** | Sólo con `terreno_delante_del_cabezal` = `talud_descendente`: la capacidad portante se reduce con la RC_BC de AASHTO 10.6.3.1.2c (Tablas -1 y -2). Sin ella, la estabilidad se detiene (VE-5; sustituye a `N_cq_N_gammaq_meyerhof`, retirado) |
| Factores de forma y de profundidad de la capacidad portante del cabezal | criterio `factores_forma_profundidad_portante` [A]: `corrida_sin_profundidad` (archivo), `forma_con_la_longitud_del_cabezal` o `forma_y_profundidad` | **Proyectista** (con el EMS) | Tabla 10.6.3.1.2a-3 y ec. 10.6.3.1.2a-10 de AASHTO; d_q sólo con el suelo sobre el desplante tan competente como el de debajo (VE-5) |
| Resultado de la evaluación de licuefacción del EMS (E.050 38.3): `resultado` (`no_licua` o `licua`), `Mw` y `periodo_retorno_anios` con que se evaluó, `mitigacion` (obligatoria si licua), `documento`, `fecha` y `metodo` | clave `licuefaccion_ems` de `--datos-externos` (objeto, por punto o global; el del punto **gana**), en `servicio.CLAVES_DE_LICUEFACCION`, validada al cargar por `ML.validar_licuefaccion_declarada` | **EMS** (VE-5, Fase 0-bis) | A nivel de **expediente** la Fase 0-bis (`ML.evaluar_licuefaccion`) lo **exige** donde AASHTO 10.5.4.2 exige la evaluación —zona sísmica 3 o 4 (`zona_sismica_aashto` [S]; sin leer no se supone 1 ni 2), NF en los 50 ft superiores y suelo que sólo el EMS descarta—: sin él, `DatoFaltanteError` sobre `licuefaccion_ems`; con `licua` y sin mitigación, sobre `licuefaccion_ems.mitigacion`. Declarado, se contrasta: `periodo_retorno_anios` ≥ `demanda_sismica_licuefaccion` y `Mw` ≥ `Mw_licuefaccion` (sin éste, `CriterioPendienteError`). El programa **no calcula** el potencial (la calculadora CSR/CRR queda fuera) ni verifica la mitigación. A nivel de perfil la fase se difiere entera. **Desempeño (2026-12-08):** con `enfoque` = `desempeno` (y `licua`) se declaran además `nivel_desempeno`, `estudio_desempeno` y `riesgo_residual` (obligatorios) y `aceptado_por`, una **lista** de aceptaciones `{"quien": …, "rol": "autor" \| "asesor" \| "entidad", "documento": …, "fecha": "AAAA-MM-DD"}` (auditoría del 09/12/2026, B-1); `mitigacion` lleva entonces las medidas del diseño. Con al menos una aceptación del **asesor** o de la **entidad**, la fila 0B.1 es un **riesgo aceptado por desempeño, evaluado fuera de la app**, ni cumplimiento ni condición; sin ninguna, o sólo con la del autor del diseño, es una condición del cierre (**una** para todo el proyecto si el dato es de `globales`). Sin `enfoque` rige `mitigacion` |
| Suelo lateral del conducto bajo el freático cuando el proyecto lo reemplaza (p. ej. un relleno granular compactado): `descripcion`, `ru` (razón de sobrepresión de poros con el sismo de evaluación, de 0 a 1), `documento`, `fecha` y `metodo`; y, opcional, `origen_ru` (`ensayo` o `adoptado`; sin él, `adoptado`) | clave `suelo_lateral_bajo_nf` de `--datos-externos` (objeto, **sólo por punto**), en `servicio.CLAVES_DE_LICUEFACCION`, validada al cargar por `ML.validar_suelo_lateral` | **Estudio de licuación** del proyecto | Sólo la lee la fila V7-L (flotación con la sobrepresión de poros, Fase 0-bis) en un punto que licua y cuya base exterior queda bajo el freático medido (con la base sobre él la fila sale «no aplica»). Si V7-L cumple con un `ru` **adoptado** y dejaría de cumplir con uno mayor, es una condición del cierre que dice con qué `ru` cumple (auditoría del 09/12/2026, m-5). En vez de `ru` y `origen_ru`, **`drenaje`**: el manto drenante sobre el que descansa el conducto (`k_dren_m_s`, `k_natural_m_s`, `gamma_sat_natural_kn_m3`, `semiancho_m`, `recorrido_m` y `espesor_m`, positivos). El programa calcula entonces el ru con el suelo natural licuado **entero** (Darcy con el gradiente crítico) y la fila puede no cumplir; si cumple con menos de diez veces de margen en las permeabilidades, es una condición del cierre. Sin ella el suelo lateral es el natural licuable, con `ru_suelo_lateral_licuado` [C] = 1 |
| Si el trasdós tiene drenaje | criterio `drenaje_trasdos` [A]: `drenado` (archivo desde VE-3.16) o `sin_drenaje` | **Proyectista** (y los planos: filtro y lloraderos, y su mantenimiento) | Rige `drenado` (AASHTO 11.6.6: el relleno «shall be drained»): el agua del relleno queda en el freático natural del punto, también bajo sismo, y la corrida avisa que no se modela el desembalse rápido tras la avenida. Adoptarlo compromete el filtro y los lloraderos en los planos. `sin_drenaje` se declara cuando el drenaje no puede darse: en la condición estática el relleno retenido se calcula lleno de agua hasta su superficie contra el trasdós, nunca por encima del muro, y pide el peso específico saturado del relleno; bajo sismo el agua es la del nivel medio en el tiempo que declara `nivel_agua_relleno_sin_drenaje_bajo_sismo` (ficha VE3-21) |
| Nivel medio del agua de un relleno sin drenar bajo sismo | criterio `nivel_agua_relleno_sin_drenaje_bajo_sismo` [A], **sin valor de archivo**: `superficie_del_relleno` o `freatico_natural` | **Proyectista**, con el EMS (permeabilidad del relleno y de la fundación, permanencia del agua en el trasdós) | Sólo con `drenaje_trasdos` = `sin_drenaje` declarado: AASHTO C11.6.5.3 recomienda para el sismo el nivel medio del agua en el tiempo y no dice cuál es en un relleno que no drena. Sin declararlo, la condición sísmica de los cabezales se detiene (`CriterioPendienteError`); con `drenado` no se lee (VE-4e, ficha VE3-21) |
| Si el muro admite desplazamiento bajo sismo | criterio `factor_muro_eleccion` [A] | **Propietario** | Rige `sin_reduccion` (k_h = k_h0). Desde el cierre de T-7b el empuje sísmico sale de la cuña de tanteo con la superficie real del relleno (`regla_pendiente_relleno_trasdos` = `cuna_de_tanteo`), que da cifra también con k_h0; Mononobe-Okabe con la pendiente equivalente queda como contraste |
| Si el cabezal se modela como muro que cede o que no cede | criterio `regimen_cabezal` [A]: `cedente` (archivo) o `no_cedente` | **Proyectista** (hipótesis de modelación) | Rige `cedente` (empuje activo, la hipótesis de 11.6.5.3). Desde VE-5 `no_cedente` se calcula (ficha T7B-14): empuje en reposo K0 = 1 − sen φ con el factor de la fila «En reposo» (o el activo si da más, porque K0 es de terreno horizontal) y, bajo sismo, k_h = 1.0·k_h0 sin reducción y la resultante no bajo h/2 (AASHTO 11.6.5.4 y C11.6.5.4). Las solicitaciones para T-7c llevan el coeficiente con que salieron y el K0 de referencia |
| Cómo se forma el empuje sísmico del cabezal que no cede | criterio `empuje_sismico_muro_que_no_cede` [A]: `reposo_mas_incremento` (archivo) o `mayor_de_reposo_y_total` | **Proyectista** | Sólo con `regimen_cabezal` = `no_cedente`. Rige el reposo más el incremento pseudoestático con 1.0·k_h0 (lado seguro: más que Mononobe-Okabe, como dice C11.6.5.4); la otra opción es la lectura literal de 11.6.5.4 sin bajar del reposo (VE-5, ficha T7B-14) |
| Orientación del muro frente al tráfico y distancia del borde de calzada al trasdós | `[S]` de corredor (§4.1); y, **por punto** (VE-6, ficha T7B-11), las claves `orientacion_muro_del_punto` (`paralelo_al_trafico` o `perpendicular_al_trafico`) y `distancia_borde_calzada_del_punto_m` (m, ≥ 0) de `--datos-externos`, por punto o en `globales`, con un valor para los dos cabezales o `{"entrada": …, "salida": …}` | **Trazo** (planta y sección del cruce) | La sobrecarga viva no se puede leer de su tabla: `CriterioPendienteError` del dato de sitio, que detiene la estabilidad y el armado de los dos cabezales de cada punto. Lo del punto **gana** sobre el corredor, extremo por extremo; lo que el punto no declara sale del corredor. El programa **no** deduce la orientación del esviaje: AASHTO 3.11.6.4 no tiene tabla para el muro oblicuo |

`suelo_fundacion`, como `cabezal_declarado` y las dos claves de la sobrecarga del punto
(`orientacion_muro_del_punto`, `distancia_borde_calzada_del_punto_m`, validadas por
`M9.validar_sobrecarga_del_punto`), está en `servicio.CLAVES_DE_CABEZAL` y no en
`CLAVES_EXTERNAS`. Se valida en la puerta (`M9.validar_suelo_fundacion_del_punto`): los cuatro
campos obligatorios, φ entre 0 y 45° (el rango de la Tabla 10.6.3.1.2a-1 de AASHTO), γ > 0,
ninguna clave desconocida y, desde la auditoría de la memoria del 07/12 (M-05), **la traza del
documento de donde salen**: `documento`, `fecha` y `metodo`, textos no vacíos, como en
`estabilidad_global_declarada`. Sin ella el dato del punto no entra. La memoria la imprime como
origen del suelo en E1 y E3 de cada cabezal; el criterio de corredor `c_phi_fundacion` la admite
(opcional) y su procedencia la da la sesión. **La estabilidad global del muro y la del talud (E4,
E5) no las calcula el programa**: quedan diferidas al estudio de suelos (fuera del alcance del
programa), y el programa
lo imprime, salvo que el punto declare su resultado con `estabilidad_global_declarada` (VE-4a,
también en `CLAVES_DE_CABEZAL`, validada por `M9.validar_estabilidad_global_declarada`: los dos
FS de cada E declarada, finitos y positivos, y la traza del documento; un FS fuera de
`entrada`/`salida` o en `globales` se rechaza). Entonces cada cabezal lleva las filas `E4-LRFD`,
`E4-ASD`, `E5-LRFD` y `E5-ASD` de cada condición, y el paso dice de qué documento sale el FS.

Desde VE-7 (lote A) hay dos claves más en `CLAVES_DE_CABEZAL`, las dos **sólo por punto**:
`embocadura_cajon_del_punto` (`{"carta": …, "ke": …}`, una fila de cajón de la Tabla A.1 y una
de la C.2 del HDS-5, validadas por `M9.validar_embocadura_cajon_del_punto`), que en un marco pisa
`embocadura_cajon` y `ke_entrada_cajon` mientras corre ese punto (la coherencia con el cabezal
se comprueba igual; ficha VE7A-02), y `empuje_sismico_declarado` (ficha VE7A-05): por cabezal,
un objeto o una lista de hasta dos (de `k_h` distinto) con `P_AE_kn_m` — la componente
**horizontal** del empuje **total** del suelo (estático + sísmico, con la hidrodinámica si
aplica) sobre el plano vertical del talón de altura h (AASHTO 11.6.5.2.2), **sin** la
hidrostática, que el programa suma —, `altura_aplicacion_m` (de su resultante), `incluye_hidrodinamica`,
`k_h`, `k_v` y `altura_plano_m` del análisis, y la traza; sólo se usa donde el programa no
calcula el empuje y si casan k_h, k_v y el plano (h ≤ `altura_plano_m`). Y una
tercera, por punto **o en `globales`**, con un valor para los dos cabezales o
`{"entrada": …, "salida": …}`: `talud_delante_del_cabezal_del_punto` (la geometría
`{'H_s_m', 'beta_grados', 'b_m'}` del [S] `talud_delante_del_cabezal`, validada con su mismo
validador, o el texto `"horizontal"`), que **gana** sobre el corredor: un talud del punto activa
la zapata en talud aunque `terreno_delante_del_cabezal` diga horizontal, y `"horizontal"` la
desactiva aunque diga talud (ficha VE7A-06).

### 3.4 Lo que el armado del cabezal necesita (T-7c)

Desde T-7c cada cabezal de voladizo armado sale con el armado de su pantalla, de su
zapata y del arranque de sus aleros, y el de gravedad con su verificación como concreto
ciclópeo. **Ninguna entrada nueva es obligatoria**: el armado corre con las mismas del
§3.3. Lo que el programa no puede elegir, y qué hace mientras no lo tiene:

| Entrada | Por dónde entra | Origen | Sin ella |
|---|---|---|---|
| Análisis químico del suelo y del agua (sulfatos, cloruros) y condición de exposición | dato de sitio `exposicion_quimica_ems` [S] (§4) | **EMS** | **No se rellena.** La Fase 9 del **proyecto** queda **bloqueada** («criterio pendiente») en sus cuatro etapas de la 9.4 —los tres recubrimientos de diseño y el aviso de ambiente corrosivo—, que cuentan en «Etapas bloqueadas»; el armado de cada punto **sí** corre: el recubrimiento con que se calcula el peralte efectivo es la **cota más exigente** de la regla del mayor (91.4 mm: 3.0 in × 1.2), con aviso, y el f'c de cálculo no se contrasta con el mínimo por durabilidad de E.060 (aviso). Con el dato declarado, la fila A7 decide cuando la exposición impone un f'c mínimo (Tablas 4.2 y 4.4 de E.060); con exposición insignificante y ninguna fila de la Tabla 4.2, A7 sale «no aplica» con su razón (correcciones de T-11, H10: antes no aparecía). Corrección de T-11: decía «con aviso» y callaba el bloqueo del proyecto |
| Categoría del acero de refuerzo (sin recubrir, epóxico o galvanizado, M 334M) | criterio `categoria_refuerzo_aashto` [A] | **Proyectista** · especificación de materiales | La Fase 9 del **proyecto** queda **bloqueada** («criterio pendiente») en sus tres recubrimientos de diseño de la 9.4, que cuentan en «Etapas bloqueadas»; el armado de cada punto corre con la misma cota de recubrimiento, con el mismo aviso (corrección de T-11: decía sólo «aviso») |
| Resistencia del concreto del cabezal armado | criterio `fc_cabezal_mpa` [A]: 21 MPa (Clase D del EG-2013), ventana 17.5–35 | **Proyectista** · especificación de materiales | Rige 21 MPa |
| Designación del acero | criterio `acero_refuerzo_cabezal` [A]: `A615_grado_60` (archivo) o `A706_grado_60` | **Proyectista** | Rige A615 Grado 60 (fy 420 MPa) |
| Si la pantalla del cabezal cede o no ante el empuje | criterio `regimen_resistencia_elementos_cabezal` [A]: `no_cedente_k0` (archivo) o `cedente` | **Propietario** (decidido el 2026-11-13) | Rige el empuje en reposo, tomando en cada sección la mayor de esa solicitación y la del muro que cede |
| Barras y espaciamientos de donde se propone el armado | criterio `catalogo_barras_refuerzo_cabezal` [A] | **Proyectista** · ficha del proveedor de acero (las áreas nominales no se verificaron contra la norma de producto, que no está en `normas/`) | Rige el catálogo de archivo (3/8" a 1", de 0.30 a 0.10 m) |
| Clase de exposición para el control de fisuración (AASHTO 5.6.7) | criterio `clase_exposicion_fisuracion_cabezal` [A], **sin valor de archivo**: `clase_1` (γe 1.00) o `clase_2` (γe 0.75) | **Propietario** | **No se rellena.** La fila A6 se evalúa igual: la barra propuesta respeta la Clase 1 (la menos exigente) y A6 imprime los dos espaciamientos máximos. Si en el diseño final alguna fila cumple la Clase 1 y no la Clase 2, el punto se detiene con `CriterioPendienteError` sobre este criterio (auditoría de la memoria del 07/12, M-06; antes salía INDICADOR «no decidida»; ficha T7C-06) |
| Concreto ciclópeo del cabezal de gravedad: f'c de la matriz y fracción de piedra | criterio `concreto_ciclopeo_cabezal` [A]: 14 MPa y 30 % | **Proyectista** | Rigen los dos límites de la Clase G del EG-2013 |
| Cómo se vacía el arranque del cuerpo ciclópeo sobre su zapata | criterio `junta_arranque_cabezal_ciclopeo` [A]: `junta_de_construccion` (archivo) o `vaciado_monolitico` | **Proyectista** · especificación de obra | Rige la junta de construcción: la fila C2 decide siempre (E.060 22.4.7) |
| Lo que agregan al peso de las barras del cabezal los anclajes, ganchos y empalmes del despiece (fracción) | criterio `incremento_acero_por_despiece` [A], **sin valor de archivo** (VE-5 met; dictamen Fable de VE-7: lo declara quien tiene el despiece) | **Proyectista** · despiece de los planos (EG-2013 504.10) | **No se rellena.** El metrado del acero de los cabezales (partida 504.A, Fase 11) se detiene («criterio pendiente») en cada punto |
| Concreto de la losa de entrega (zampeado) y su dentellón: la clase de la Tabla 503-07 del EG-2013 o el f'c en MPa | criterio `clase_concreto_losa_entrega` [A], **sin valor de archivo**, clases C a G o un f'c en MPa (VE-5 met; dictamen Fable de VE-7; auditoría del 09/12, M-4) | **Proyectista** · especificación del zampeado | **No se rellena.** El metrado de la losa de entrega (partida 503.A, Fase 11) se detiene («criterio pendiente») en cada punto. Con `exposicion_quimica_ems` declarado, un f'c menor que el mínimo por sulfatos de la E.060 Tabla 4.4 detiene ese metrado con `DatoInvalidoError`; sin declararla, el renglón avisa que no se contrastó |
| Línea superior del relleno para estructuras sobre la clave exterior del conducto (m) | criterio `relleno_estructuras_sobre_clave_m` [A], **sin valor de archivo**, ventana 0 a 1 m (cierre C2) | **Proyectista** · sección típica del relleno (EG-2013 502.10) | **No se rellena.** El metrado del relleno para estructuras (partida 502.A, Fase 11) se detiene («criterio pendiente») en cada punto |
| Dimensiones del revestimiento (emboquillado) del talud de la entrada: ancho de cada franja, espesor y resguardo sobre HW (m) | criterio `revestimiento_talud_entrada` [A], **sin valor de archivo** (cierre C2) | **Proyectista** · detalle del emboquillado | **No se rellena.** El metrado del revestimiento de la entrada (partida especial, Fase 11) se detiene («criterio pendiente») en los puntos con protección de entrada |
| Canto del pórtico del marco de concreto (Familia C): uno solo para losas, paredes y tabiques | criterio `espesor_pared_cajon` [A]: 0.20 m de archivo | **Proyectista** | Rige 0.20 m. Si con él el pórtico no cumple (A1 a A6), la etapa del pórtico se detiene con `DatoInvalidoError` que **nombra** el menor canto de la grilla que lo cierra («declarar `espesor_pared_cajon` = X m y repetir»), sin adoptarlo, porque el canto mueve la clave, V4, V7 y G1 (VE-7, ficha VE7B-11); el acero del pórtico tampoco se metra. Es un criterio que se declara: el juego de prueba de T-11 declara el 0.30 m que la app pide para C-01 |

Desde el cierre de T-7c el armado imprime además tres filas que dependen de estas
entradas: **A6** (fisuración), **A7** (el f'c frente al mínimo por durabilidad, solo con
`exposicion_quimica_ems` declarado: sin él, un aviso; con él y sin mínimo aplicable, «no
aplica» con su razón) y **A8** (la altura de la zapata
sobre su refuerzo inferior frente a los 300 mm de E.060 15.7, con el recubrimiento con
que se arma: desde la verificación de fórmulas de T-7 la zapata de REGLA la cumple por
construcción —su piso es 300 mm + ese recubrimiento + medio diámetro de la mayor barra
del catálogo: 0.4041 m con la cota de 91.44 mm, 0.3827 m con 70 mm— y solo una zapata
declarada más delgada puede fallarla).

Y las combinaciones de Resistencia I del cabezal llevan el modificador de carga de AASHTO
LRFD 1.3.2.1, que depende de tres clasificaciones:

| Dato | Clave | Quién lo debe | Mientras no llega |
|---|---|---|---|
| Importancia operativa del cruce (η_I), la misma del conducto | criterio `eta_importancia_operativa_conducto` [A]: 1.05 | **Propietario** | Rige 1.05, el extremo desfavorable de la graduación |
| Ductilidad del cabezal (η_D) | criterio `eta_ductilidad_cabezal` [A]: 1.00, ventana 0.95–1.05 | **Proyectista** estructural | Rige 1.00 («conventional designs and details», AASHTO 1.3.3) |
| Redundancia del cabezal (η_R) | criterio `eta_redundancia_cabezal` [A]: 1.00, ventana 0.95–1.05 | **Propietario** | Rige 1.00 («conventional levels of redundancy», AASHTO 1.3.4); 1.05 si clasifica la pantalla en voladizo como no redundante |

### 3.5 Drenaje longitudinal con bordillo (Fase 10, Familia B)

La Fase 10 supone que el agua de la plataforma llega a los alivios por una **cuneta**
(Manual de Hidrología, núm. 4.1.2.1). Una vía en terraplén sin cuneta la conduce por la
cuneta de calzada que forman el pavimento y un **bordillo** junto a la berma, hasta bajantes
por el talud que descargan en los alivios. Para esa obra:

| Dato | Clave | Quién lo debe | Mientras no llega |
|---|---|---|---|
| Tipo de drenaje longitudinal | criterio `tipo_drenaje_longitudinal` [A], **opcional**: `cuneta` o `bordillo` | **Proyectista** (sección típica) | Sin declarar es la cuneta, y la Fase 10 es exactamente la de siempre: ninguno de los otros datos de esta tabla se lee |
| Altura del bordillo, ancho admisible de inundación y n del pavimento | criterio `seccion_bordillo` [A], dict `{"altura_m", "ancho_inundacion_admisible_m", "n"}`, sin valor de archivo; ventanas 0.10–0.30 m, 0.50–3.90 m y 0.012–0.018 (Tabla 5.3 de HEC-22 y su nota «*») | **Proyectista** (sección típica y especificación del pavimento) | Con el bordillo declarado, la capacidad no se calcula: `CriterioPendienteError` |
| Uso máximo de la capacidad del bordillo | criterio `uso_max_capacidad_bordillo` [A], **opcional**, ventana 0.50–1.00 | **Proyectista** | Sin declarar, la capacidad admisible es la de la Ec. (5.2) entera (uso = 1) |
| Pendiente transversal junto al bordillo | dato externo `Sx_bordillo` (§3) | Trazo | Sin ella no hay capacidad (VB2 sin evaluar; sin `L_hidraulico_m`, la Fase 10 se detiene) |
| Pendiente longitudinal junto al bordillo | dato externo `S_cuneta` (§3) | Trazo | Ídem |

La capacidad es la de **HEC-22, 4.ª ed. (FHWA-HIF-24-006, 2024), núm. 5.3.1, Ec. (5.2),
pág. impresa 47** [C] —la misma ecuación que la 3.ª edición numera «4-2»—:
Q = (K<sub>u</sub>/n)·S<sub>x</sub><sup>1.67</sup>·S<sub>L</sub><sup>0.5</sup>·T<sup>2.67</sup>,
con K<sub>u</sub> = 0.376 en SI y T = min(ancho admisible, h/S<sub>x</sub>): los dos límites
que el paso 3 del núm. 7.4.2 de HEC-22 manda comparar. VB2 juzga el aporte contra
uso · Q, y VB1 la longitud del tramo contra el menor de `long_max_cuneta` y la longitud
por capacidad calculada con esa capacidad (`L_hidraulico_m` declarada sigue ganando). Con
el bordillo **no se aplican** la sección mínima de la Tabla Nº 34, las Tablas Nº 32 y 33
(revestimiento y velocidad límite) ni la Tabla 304.12 (talud interior), y la memoria dice
por qué; la banda de pendiente 0.5 % < i < 2 % del núm. 4.1.2 c) **sí**, porque es del
drenaje longitudinal entero, con el 0.5 % deseable y el 0.3 % mínimo de HEC-22 (núm. 5.2.2)
al lado.

Un alivio con bordillo y tramos de los dos lados, en `--datos-externos` (los criterios, con
`--declarar` o en la pestaña 2):

    {
      "globales": {"Sx_bordillo": 0.025},
      "puntos": {
        "B-01": {"S_cuneta": 0.005, "inicio_tramo_cuneta_km": 2.400,
                 "fin_tramo_cuneta_km": 2.550}
      }
    }

y, en la línea de órdenes (una sola línea):

    python cli.py puntos.csv --datos-externos datos.json
        --declarar tipo_drenaje_longitudinal=bordillo
        --declarar "seccion_bordillo={'altura_m': 0.15, 'ancho_inundacion_admisible_m': 3.0, 'n': 0.016}"
        --declarar uso_max_capacidad_bordillo=0.85

---

## 4. Datos de sitio `[S]`

Un `[S]` es un hecho determinado por un procedimiento normativo aplicado a **este** sitio:
no es elección del proyectista ni se defiende con un rango, sino con la trazabilidad de la
lectura (`CLAUDE.md`, «Taxonomía de etiquetas»).

### 4.1 De corredor — `src/datos_sitio.py`, o `--datos-sitio` para otra obra

| Clave | Origen | Procedimiento |
|---|---|---|
| `corredor_del_proyecto` | Trazo | El tramo de vía al que se aplica el expediente; ámbito de los demás `[S]` |
| `PGA_roca_B` | Lectura de mapa (Manual de Puentes, Apéndice A3) | Aceleración pico en roca, TR 1000 años, leída de la isolínea en las coordenadas del corredor |
| `ZONA_SISMICA_LA_UNION` | Lectura de tabla (E.030, zonificación por distritos) | Zona sísmica del distrito |
| `Z_E030` | **Derivado** de la zona | No se declara: sale de `ZONA_SISMICA_LA_UNION` por la Tabla N° 1 de E.030 |
| `orientacion_muro_respecto_al_trafico` | Trazo | Si el trasdós del cabezal es perpendicular o paralelo al tráfico (elige tabla de h_eq en AASHTO 3.11.6.4). Un punto distinto del corredor la declara con `orientacion_muro_del_punto` (§3.3, VE-6) |
| `distancia_borde_calzada_al_trasdos_m` | Trazo | Distancia del trasdós al borde de la calzada (sección típica). Por punto: `distancia_borde_calzada_del_punto_m` (§3.3, VE-6) |
| `carriles_por_sentido` | Trazo | De la sección típica; fija el número de calicatas (Manual de Suelos, Cuadro 4.1) |
| `clase_de_via` | Trazo (estudio de demanda, IMDA) | Clase de carretera; elige fila del Cuadro 4.1 y de la Tabla 304.09 del DG-2018 |
| `existe_informacion_secundaria_tramo` | EMS | Si hay estudios geotécnicos previos en el tramo (Manual de Suelos, num. 4.2) |
| `region_natural` | Ubicación de gabinete (VE-5) | Costa, sierra, selva alta o selva baja; en selva alta el catálogo del TMC arranca en Ф 48" (Manual de Hidrología, num. 4.1.1.3.7 a), recomendación) |
| `zona_sismica_aashto` | Lectura de mapa (S_1) y clase de sitio (AASHTO 3.10.4.2 y 3.10.6) | Zona sísmica de AASHTO (1 a 4) por S_D1, Tabla 3.10.6-1; no es la de E.030. Sin leer: la Fase 0-bis no supone zona 1 ni 2 |
| `cbr_fundacion_natural_min_pct` | **EMS** (paso 5) | El menor CBR del terreno natural bajo las obras (95 % de la MDS, 0.1 in; C-4: 7,19 %). Da el k **bajo** de los resortes de Winkler del pórtico por la Figura 14.1 del Manual de Suelos (criterio `reaccion_suelo_portico`). Lo cierra un ensayo de placa (ASTM D 1196 / AASHTO T 222) en el fondo de excavación |
| `cbr_material_reemplazo_pct` | Ensayo de cantera (paso 5) | El CBR del material de reemplazo bajo las obras (cantera Sojo–Sullana: 21,99 %). Da el k **alto** de los resortes del pórtico. Con «rigida» no se lee |
| `espesor_reemplazo_bajo_alcantarilla_m` y `sobreancho_reemplazo_bajo_alcantarilla_m` | **EMS** (cierre C2) | El reemplazo bajo cada alcantarilla que manda el estudio de suelos: 0,60 m de afirmado, 0,50 m más ancho a cada lado. Los mide la Fase 11 (renglón del reemplazo y su excavación) |
| `precipitacion_anual_corredor_mm` | Estudio hidrológico (VE-7, ficha VE7B-07) | **Opcional, sin valor de archivo.** Precipitación anual del corredor, mm/año: elige la fila de la Tabla Nº 34 (seca, lluviosa, muy lluviosa de 1600 a <3000, o más de 3000 —trapezoidal—) contra la que la Fase 10 contrasta `seccion_cuneta`. Sin declarar, la cuneta se contrasta con la fila que la sección supone y la Fase 10 avisa «fila no verificada» |

### 4.2 Pendientes de ensayo — en `src/criterios_adoptados.py`, con `trazabilidad`

| Clave | Origen | Qué ensayo lo cierra |
|---|---|---|
| `clase_sitio` | **EMS** | Caracterización de los 100 ft (30.48 m) superiores: Vs30 o N̄ (AASHTO LRFD 3.10.3.1). Sin valor: las fuentes prohíben suponerla |
| `PERFIL_SUELO_PRESUNTO` | **EMS** | Perfil de suelo de E.030 (S0–S5). Lleva un valor **presunto** declarado como tal, sin ensayo que lo cierre |
| `exposicion_quimica_ems` | **EMS** | Ensayo químico de suelo y de agua freática: sulfatos, cloruros, sales solubles, y la condición de exposición del elemento (E.060 Cap. 4) |

### 4.3 Por punto — son columnas del CSV

`NF_profundidad_m` y `cbr_subrasante` son `[S]` que varían de un cruce a otro y por eso
viajan en el CSV (§2).

---

## 5. La convención de esviaje

**En el programa, 0° = perpendicular.** `esviaje_grados` es el ángulo entre el eje del
conducto y la **perpendicular** al eje de la vía: un cruce a escuadra vale 0° y la longitud
del conducto se alarga con `1 / cos(esviaje)` (`M7_geometria.factor_esviaje`), que vale 1
en el cruce perpendicular. El dominio es `0 ≤ esviaje < 90` (`dominios.ESVIAJE_MAX`): a 90°
el conducto sería paralelo a la vía y no habría cruce. Es la convención de HDS-5, del
Manual de Hidrología del MTC y del script de QGIS, que mide «el ángulo entre la línea del
cauce y la perpendicular al eje».

**Muchos expedientes usan la contraria: 90° = perpendicular.** Miden el ángulo entre el
conducto y el **eje** de la vía, de modo que un cruce a escuadra se tabula como 90°. Es el
caso del expediente de referencia de la tesis («2.7 Estudio de Estructuras de Obras de
Arte y Drenaje», tablas 3 a 6), y de la mayoría de los inventarios viales. Antes de copiar
un esviaje de un expediente a la columna `esviaje_grados` hay que saber cuál de las dos
usa, y si es la segunda, convertir:

```
esviaje_app = 90° − esviaje_expediente
```

| En el expediente (90° = perpendicular) | En el programa (0° = perpendicular) |
|---|---|
| 90° (a escuadra) | 0° |
| 75° | 15° |
| 60° | 30° |
| 45° | 45° |

**El programa no puede detectar el error por sí solo**: 75° es un valor válido en las dos
convenciones. Copiado sin convertir, un cruce casi perpendicular entra como uno muy
esviado y el conducto sale 3.9 veces más largo de lo que es (`1 / cos 75°`). La única
defensa es este contrato y la revisión en planta: el script de QGIS avisa de todo esviaje
mayor de 45° justamente por eso.

---

## 6. Lo que la cadena T añade como entrada — y tampoco rellena

Los prompts T-1 a T-9 abren puertas nuevas para datos que hoy no tienen por dónde entrar.
Cada una nace **vacía**, opcional o con `DatoFaltanteError`, y ninguna trae valor de
archivo. Se listan aquí para que el reparto de responsabilidades quede escrito antes de
que existan; cuando cada prompt cierre, su entrada pasa a las tablas de arriba con su
nombre definitivo.

| Qué | Origen | Prompt | Mientras no exista |
|---|---|---|---|
| Cuencas por obra (área, longitud y pendiente del cauce, cobertura, suelo) y serie de precipitación máxima de la estación | Estudio hidrológico · SENAMHI | T-1 | **Hecho en T-1: ver la §2-bis.** Sin ellas el caudal entra ya calculado por `Q_m3s`, que sigue ganando cuando viene lleno |
| Tratamiento de los años FEN de la serie (`homogeneidad_serie_fen`) | Estudio hidrológico | T-1 | **Hecho en T-1.** El criterio sigue sin valor de archivo y ya tiene consumidor: detiene el cálculo hidrológico del punto cuando el caudal lo calcula el programa, y sólo avisa cuando el caudal entra declarado |
| Sección medida del receptor (ancho de fondo, talud, profundidad, n, pendiente) | Topografía / QGIS · ANA / Junta | T-2 — **hecho**: es `seccion_receptor_medida` de la sección 3 | Rige la sección **adoptada** del criterio `seccion_receptor`, con aviso en la memoria |
| Especificaciones del conducto para la Fase 8: tipo de instalación del tubo de concreto, fabricación del TMC (y, si es empernada, la resistencia de su costura), suelo y compactación del relleno del HDPE, qué hacer con la carga viva bajo relleno alto; importancia operativa de la vía | Especificaciones técnicas del expediente · **Propietario** (la importancia) | T-5 — **hecho**: criterios `[A]` de perfil con ventana (`instalacion_estandar_concreto`, `fabricacion_tmc`, `relleno_estructural_hdpe`, `parametros_diseno_hdpe`, `carga_viva_bajo_relleno_alto`, `eta_importancia_operativa_conducto`) | Rige el valor de archivo, que **no** es en todos «el más desfavorable» (ficha T5-09): Tipo 3 con el Tipo 4 impreso al lado; costura remachada simple —la más débil tabulada—, con aviso de que el EG-2013 507.02 a) describe tubería empernada; relleno granular `Si-95` (EG-2013 508.02 d)); carga viva conservada; η_I = 1.05. Una costura empernada detiene la Fase 8 pidiendo su resistencia |
| **Perfil del tubo de HDPE** que el expediente especifique: área de pared, momento de inercia y diámetro exterior por diámetro nominal (`perfil_hdpe_fabricante`) | **Fabricante** del tubo: catálogo o certificación (EG-2013 508.02 b)) | T-5 — criterio `[A]` **opcional, sin valor por defecto** | El HDPE queda **«no verificado con un producto real»** y **no se adopta**: el punto que solo pueda resolverse con HDPE se detiene con `DatoFaltanteError` sobre `perfil_hdpe_fabricante`, con la cota inferior del perfil mínimo de la Tabla A12-11 de AASHTO LRFD en el mensaje (AASHTO C12.12.3.2: esos mínimos «are not meaningful for design») |
| **Ejemplar LEGIBLE de AASHTO M 170M (vigente) o ASTM C76M** | **El dueño del proyecto**: el de `normas/` solo deja leer la D-load de la Clase II | T-5; VE-3.12 | Desde VE-3.12 las Clases III, IV y V (65, 100 y 140 N/m/mm) se transcriben desde la tabla de ASTM C76 de un ejemplo resuelto del USACE EM 1110-2-2902 (B-7), fuente SECUNDARIA [C]; la Clase V con pared B solo se ofrece hasta 1200 mm y la Clase IV queda **BLOQUEADA por encima de 300 mm** (su tabla no se lee): un tubo que la necesite **bloquea el punto** con `DatoFaltanteError` sobre `clases_producto_por_relleno` (decisión del dueño: no se sube de clase ni de diámetro para esquivarla). Con el ejemplar legible se confirman III a V, se lee la I y el tope de la IV |
| Parámetros de resistencia del suelo: φ, c, γ, capacidad portante admisible | EMS | T-7b — **hecho**: ver el §3.3 (`suelo_fundacion` por punto o `c_phi_fundacion` de corredor, `phi_relleno_trasdos`, `peso_especifico_saturado_relleno_kn_m3`) | Sin ellos la estabilidad del cabezal queda como bloqueo del punto, con el nombre de lo que falta; ninguno tiene valor de archivo |
| Profundidad de socavación estimada a la salida; tipo de terreno del cauce receptor | Estudio hidrológico · EMS | T-8 — **hecho**: son `tipo_terreno_receptor`, `tipo_terreno_entrada`, `regimen_flujo_descarga`, `material_lecho_salida`, `duracion_caudal_pico_min` y `profundidad_socavacion_estimada_m` de la sección 3 | Sin el terreno, la protección se dimensiona igual (envolvente de Laushey y de HEC-14) y se avisa que no se comparó con la Tabla N° 11; sin el lecho, la hoya no se estima |
| Sección de la cuneta, ancho tributario y pendiente longitudinal de la rasante | Trazo | T-9 — **hecho**: el ancho tributario y la pendiente son `ancho_tributario_m` y `S_cuneta` de la sección 3; la sección es el criterio `seccion_cuneta` [A], con el mínimo de la Tabla Nº 34 para región muy lluviosa (0.40 × 1.20 m) y talud exterior 1:1 adoptados hasta que la sección típica y el EMS digan otra cosa; desde VE-5 su campo `ancho_fondo_m` (> 0) declara la sección trapezoidal de la región > 3000 mm/año (fondo mínimo 0.30 m) | `L_hidraulico_m` entra declarado, y sigue ganando |
| **Región pluvial del corredor en año FEN**: la precipitación anual que decide la fila de la Tabla Nº 34 del Manual de Hidrología (mínimos de la cuneta) | **Estudio hidrológico** (lo debe el proyecto; no hay dato con trazabilidad en el repositorio) | Correcciones de T-9 — **pendiente** | La sección de archivo de `seccion_cuneta` supone región muy lluviosa (1600 a <3000 mm/año), coherente con los 200 m de `long_max_cuneta`; por encima de 3000 mm/año el mínimo es una sección **trapezoidal** que la Fase 10 no implementa |
| **Velocidad de diseño (V.D.) e IMDA de la vía**, para la fila de la Tabla 304.12 (talud interior de la cuneta) | **Trazo** (clasificación de la vía, DG-2018) · **estudio de tráfico** (lo debe el proyecto) | Correcciones de T-9 — **pendiente** | El talud interior 1:3 de la sección de archivo vale con V.D. < 70 km/h o IMDA < 750; con las dos mayores la tabla pide 1:4. La Fase 10 lo **avisa** en cada capacidad calculada |
| Talud de corte del tramo de cuneta (talud exterior Z2) | **EMS** | Correcciones de T-9 — **pendiente** | Rige Z2 = 1 adoptado (el más empinado de las filas de suelo fino o arenoso de la Tabla 304.10 del DG-2018, lado seguro para la capacidad) |
| Dónde empieza cada tramo de cuneta que descarga en un alivio (`inicio_tramo_cuneta_km`) | **Trazo** (perfil longitudinal y proyecto de drenaje longitudinal) | Correcciones de T-9 — **pendiente** | La obra anterior en progresiva cierra el tramo (B, o A por `obras_familia_a_extremo_de_cuneta`): en el fixture A-02 deja a B-01 con 530 m de cuneta y VB1 no cumple; sin ninguna obra, VB1 es un bloqueo que espera el dato |
| Riesgo admisible y vida útil (`riesgo_admisible_propietario`), desplazamiento sísmico admisible del cabezal, tipo de cabezal | **Propietario** | T-7a, T-7b | Rigen los máximos recomendados de la Tabla N° 02; el resto está sin declarar. **El tipo de cabezal, hecho en T-7a:** lo propone la regla por altura de `predimensionamiento_cabezal` (gravedad ciclópeo hasta 2.0 m) y se declara por punto en `cabezal_declarado` (§3.2); el desplazamiento admisible sigue siendo de T-7b |

*(La fila de T-4 —ensayos de durabilidad por sitio o por punto— pasó al §3.1 al cerrar T-4.)*

Al terminar la cadena, el programa deja de detenerse por criterios vacíos **que nadie
debe**: lo que lo detiene es una entrada de un estudio, una declaración que es del
Propietario o del proyectista, o un método diferido con su ficha. Es lo que un jurado
acepta: «este dato lo da el estudio X». La lista **medida**, no supuesta, está en la §7.

**Documentos que el repositorio de normas no tiene y que cerrarían una lectura de la
Fase 6** (segunda auditoría de T-8, 2026-11-12). No son datos del sitio: son fuentes que
hoy se leen de segunda mano, y cada una tiene declarada la lectura que rige mientras falte.

| Documento | Qué cerraría | Mientras falte |
|---|---|---|
| **AASHTO M 288** (Geotextile Specification for Highway Applications) | A qué columnas se aplica la nota de los suelos cohesivos (abertura de 0.30 mm) de la Tabla 511-06 de EG-2013, que es su traducción | Rige la lectura que no relaja: sólo en la columna «>50» (`Interpretacion` de la cita `EG2013.511.08#T511_06`) |
| **Manual de Carreteras de California** (la fuente que la Tabla N° 11 del Manual declara al pie) | Si las filas «Arcilla arenosa / limosa (no coloidal)» son suelos cohesivos o francos («loam») mal traducidos | Se clasifican por el nombre impreso; sólo alimentan el aviso de incoherencia entre el terreno y el lecho declarados |
| ~~**HEC 11** (Design of Riprap Revetment), al que HEC-14 remite el filtro~~ | **Cerrado en N3 (plan 12, 2026-11-24):** está en el repositorio de normas en su versión métrica (fuente `HEC11`) | El filtro granular se declara con la ventana de la Ec. (14) de su Sec. 4.4.1 cuando el lecho trae `D85_m` y `D15_m` (ficha N3-01) |

---

## 7. La lista exacta de lo que detiene una etapa si falta (T-11, medida)

T-11 corrió el fixture de punta a punta a `--alcance expediente` **sin** datos y con un
juego de **DATOS DE PRUEBA** completo, quitándole una entrada a la vez sobre **dos bases**:
el juego, y el juego con las **decisiones de archivo** que el juego pisa
(`factor_muro_eleccion` = `sin_reduccion`, con su armado en reposo; corrección H1 de la
auditoría de T-11). Hasta VE-3.16 la segunda base volvía también `drenaje_trasdos` a
`sin_drenaje`, entonces su valor de archivo, y destapaba el peso específico saturado del
relleno; desde que el archivo es `drenado` ninguna base lo lee y figura entre las
condicionales no medidas
(`tests/apoyo/validacion_integral.py`, documento generado `docs/validacion_integral.md`).
Esta es la lista de lo que, si falta, **detiene una etapa** (sale como `Bloqueo` y cuenta en
«Etapas bloqueadas») **además de las columnas obligatorias de la §2** (sin ellas M0 no
carga el CSV). `tests/test_t11_validacion_integral.py` la recalcula y exige que la
tabla de abajo nombre **exactamente** las mismas entradas: ni una de más, ni una de menos.
Lo que no está aquí no detuvo ninguna etapa al quitarlo de ninguna de las dos bases (el
resultado deja de ser del sitio, y la corrida lo avisa o adopta la regla escrita en la
ficha de su criterio), **salvo las condicionales no medidas** que se nombran debajo de la
tabla: detienen sólo en una rama que ninguna de las dos bases recorre.

| Entrada | Clase | Quién la debe | Qué detiene |
|---|---|---|---|
| `luz_m` | entrada del proyecto | Topografía / QGIS | La clasificación de la Fase 2: sin ella ningún punto pasa de ahí |
| `L_hidraulico_m` | entrada del proyecto | Estudio hidrológico (o, en su lugar, `S_cuneta` del trazo) | VB1 del alivio (Familia B) cuando la Fase 10 no puede calcular la longitud por capacidad |
| `S_cuneta` | entrada del proyecto | Trazo | Con el tramo del alivio conocido y sin `L_hidraulico_m`, VB1 (la Fase 10 la pide para calcular la longitud) |
| `Q_m3s` | entrada del proyecto | ANA / Junta (Familia C) | El dimensionamiento del marco de C-01 (la celda del CSV está vacía y entra por `--datos-externos`) |
| `S_cauce` | entrada del proyecto | Topografía / QGIS · ANA / Junta (Familia C) | Ídem |
| `cota_coronacion_canal` | entrada del proyecto | Topografía / QGIS | VC1 de la Familia C, y con ella el punto |
| `NF_profundidad_m` | entrada del proyecto | EMS | La estabilidad y el armado de los dos cabezales del punto |
| `phi_relleno_trasdos` | entrada del proyecto (ensayo) | EMS | La estabilidad y el armado de los dos cabezales de cada punto |
| `c_phi_fundacion` | entrada del proyecto (ensayo; o `suelo_fundacion` por punto) | EMS | La estabilidad de los dos cabezales de cada punto |
| `orientacion_muro_respecto_al_trafico` | entrada del proyecto ([S] de corredor) | Trazo | La estabilidad y el armado de los dos cabezales de cada punto (sobrecarga viva) |
| `distancia_borde_calzada_al_trasdos_m` | entrada del proyecto ([S] de corredor) | Trazo | Ídem |
| `exposicion_quimica_ems` | entrada del proyecto ([S] pendiente de ensayo) | EMS | Las cuatro etapas de la 9.4 de la Fase 9 del proyecto (§3.4) |
| `desnivel_perfil_canal_m` | entrada del proyecto (del canal) | ANA / Junta de Usuarios (perfil del canal) | VC3 de la Familia C, y con ella el punto, a los dos alcances (desde VE-3.10; hasta entonces sólo un aviso de 7.B) |
| `licuefaccion_ems` | entrada del proyecto | EMS (E.050 38.3) | La Fase 0-bis de cada punto (VE-5): con la zona sísmica de AASHTO sin leer y el NF en los 50 ft superiores, AASHTO 10.5.4.2 exige el resultado del EMS (§3.3) |
| `Mw_licuefaccion` | entrada del proyecto (estudio de peligro) | Desagregación del peligro sísmico (o la adopción justificada del sismo de subducción) | El contraste del resultado del EMS en la Fase 0-bis de cada punto |
| `incremento_acero_por_despiece` | criterio que se declara | Proyectista (despiece de los planos) | El metrado del acero de los cabezales de cada punto (Fase 11, §3.4) |
| `clase_concreto_losa_entrega` | criterio que se declara | Proyectista (especificación del zampeado) | El metrado de la losa de entrega de cada punto (Fase 11, §3.4) |
| `relleno_estructuras_sobre_clave_m` | criterio que se declara | Proyectista (sección típica del relleno) | El metrado del relleno para estructuras de cada punto (Fase 11, §3.4; cierre C2) |
| `revestimiento_talud_entrada` | criterio que se declara | Proyectista (detalle del emboquillado) | El metrado del revestimiento de la entrada de cada punto con protección de entrada (Fase 11, §3.4; cierre C2) |
| `espesor_pared_cajon` | criterio que se declara | Proyectista | El pórtico del marco de C-01 (y con él el metrado de su acero): con el de archivo, 0.20 m, el pórtico no cumple y la app pide declarar 0.30 m (§3.4; ficha VE7B-11). Lo mide quitar la declaración del juego |
| `Q_evento_extremo_m3s` | entrada del proyecto | Estudio hidrológico | V8, y con ella el punto (sólo con `TR_evento_extremo` declarado) |
| `TW_evento_extremo_m` | entrada del proyecto | Estudio hidrológico · hidráulico del receptor | Ídem |
| `cota_afectacion_aguas_arriba_msnm` | entrada del proyecto | Topografía | V5 con el método `cota_de_afectacion`, y con ella el punto (Familias A y B) |
| `TR_evento_extremo` | criterio que se declara | Propietario (con el estudio hidrológico) | V8, y con ella el punto |
| `umbral_no_colapso_evento_extremo` | criterio que se declara | Propietario | Ídem |
| `remanso_derecho_via` | criterio que se declara | Proyectista | V5, y con ella el punto (Familias A y B) |
| `categoria_refuerzo_aashto` | criterio que se declara | Proyectista · especificación de materiales | Los tres recubrimientos de diseño de la 9.4 de la Fase 9 del proyecto (§3.4) |

**Condicionales no medidas** — detienen una etapa si falta su dato, pero sólo en una rama
que **ninguna de las dos bases** recorre, y por eso no salen de la medida; cada una la fija
el test de su prompt (`tests/apoyo/validacion_integral.py::CONDICIONALES_NO_MEDIDAS`, y un
test exige que esta lista las nombre):

- `arrastre_de_solidos` ([S] por punto, estudio hidrológico · reconocimiento del cauce) —
  sólo con un marco de más de una celda (`n_celdas_cajon` > 1): sin el dato, V6 no acepta
  la multicelda (VE-5). El juego no tiene marcos multicelda, y por eso no sale de la medida
  (hasta VE-7 figuraba por error en la tabla de arriba).
- `homogeneidad_serie_fen` — sólo con el caudal **calculado** (`--cuencas` y `--estacion`
  con la celda `Q_m3s` vacía): sin declararlo, detiene el cálculo hidrológico del punto
  (T-1). La validación lo mide con la variante `caudal_calculado_sin_fen`.
- `perfil_hdpe_fabricante` — sólo si un punto no tiene otra solución que el HDPE (T-5).
- Un ejemplar legible de AASHTO M 170M (`clases_producto_por_relleno`) — sólo si un tubo
  de concreto de más de 300 mm pide la Clase IV, que queda bloqueada (VE-3.12; las III a V
  vienen hoy del USACE, fuente secundaria).
- La resistencia de la costura empernada del TMC (`resistencia_costura_empernada_tmc`) —
  sólo si se adopta un TMC con `fabricacion_tmc` = `anular_empernada` (T-5).
- `ancho_tributario_m` — sólo cuando el tramo del alivio no se conoce o el caudal se
  calcula (T-9).
- `ancho_derecho_via_m` — sólo con `remanso_derecho_via` = `embalse_a_nivel` (T-7b) o
  `perfil_de_remanso_paso_a_paso` (VE-4c).
- `seccion_cauce_aproximacion` y `sobreelevacion_admisible_remanso_m` [A] sin valor —
  sólo con `remanso_derecho_via` = `perfil_de_remanso_paso_a_paso` (VE-4c, ficha T7B-01):
  la sección del cauce de aproximación sobre la que corre el perfil de remanso de V5 y
  dónde termina.
- `TW_receptor` — sólo si **ninguna** vía de la Sec. 1.3 es recorrible: sin TW declarado,
  sin `cota_TW`, sin `Q_receptor_m3s`, sin sección medida y con `seccion_receptor` vacío
  (`servicio.tw_sin_via_de_sec_1_3`); con la sección de archivo de `seccion_receptor` nunca
  se lee.
- `h_eq_banda_intermedia_borde` [A] sin valor — sólo con el trasdós a menos de 1.0 ft
  (0.3048 m) del borde de la calzada, la banda intermedia de AASHTO 3.11.6.4.
- `talud_delante_del_cabezal` [S] sin valor — sólo con `terreno_delante_del_cabezal` =
  `talud_descendente` (la RC_BC de AASHTO 10.6.3.1.2c; desde VE-5 sustituye a
  `N_cq_N_gammaq_meyerhof`, retirado).
- `q_n_kpa` del EMS (`suelo_fundacion`) — sólo con la cimentación en **roca** (filas A o B
  declaradas en `F_pga`): la ecuación de AASHTO 10.6.3.1.2a es de suelo y, sin el dato,
  la capacidad portante es «método no evaluable».
- `margen_estacional_nf_v7_m` [A] sin valor — sólo con `nivel_agua_diseno_v7` =
  `nf_del_punto` (VE-2): detiene V7, y con ella el punto. Con esa alternativa V7 exige
  además `NF_profundidad_m` del punto y, si el nivel de agua de diseño queda sobre la clave,
  `peso_especifico_saturado_relleno_kn_m3` (ficha VE2-C).
- `peso_especifico_saturado_relleno_kn_m3` (ensayo del EMS, material de cantera del
  relleno) — sólo con agua en el relleno del cabezal: `drenaje_trasdos` = `sin_drenaje`
  declarado o el freático sobre la base de la zapata; entonces detiene la estabilidad
  (estática, y sísmica si el agua del sismo moja el plano de empuje) y el armado de los dos
  cabezales del punto (§3.3). Con el relleno drenado de archivo (VE-3.16) y el freático del
  juego bajo las zapatas ninguna base lo lee; la variante `sin_drenaje_declarado` de la
  validación corre con él declarado.
- `nivel_agua_relleno_sin_drenaje_bajo_sismo` [A] sin valor — sólo con `drenaje_trasdos` =
  `sin_drenaje` declarado (VE-4e, ficha VE3-21): detiene la condición sísmica de los dos
  cabezales del punto (el nivel medio del agua en el tiempo de AASHTO C11.6.5.3, que la
  fuente no da para un relleno sin drenar). Las variantes `sin_drenaje_declarado` y
  `sin_drenaje_sismo_en_el_freatico` de la validación declaran sus dos opciones.

**Una entrada que no detiene pero cambia el diseño:** sin `TW_m` (ni `cota_TW`, ni
`Q_receptor_m3s`) el TW sale de los dos escenarios acotados con la sección **adoptada** de
`seccion_receptor`, y con el fixture **ningún punto dimensiona**: el escenario de receptor
lleno lleva el diámetro hasta donde la clave queda sobre la subrasante. Es un resultado del
cálculo con la regla que rige sin el dato (`docs/validacion_integral.md` §4), y desde la
corrección de T11-03 el punto sale **«no factible por rasante»**, con el delta de 7.A del
escalón que no cabe cuando es geometría pura (ficha T11-03).
