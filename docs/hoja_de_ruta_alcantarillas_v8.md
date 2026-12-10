# Hoja de ruta — Diseño de alcantarillas y cabezales · v8
**Vía de evitamiento, distrito de La Unión (Piura) — nivel de perfil**
*Cierres normativos integrados. Pendientes segregados por naturaleza.*

> **Corregido (`INF-5.1.11`, T-0, 2026-11-11).** Este encabezado decía «· v7» dentro de un archivo que se llama `hoja_de_ruta_alcantarillas_v8.md` y al que todo el repositorio —`CLAUDE.md`, el código, las notas de este mismo documento— cita como «la v8». Se corrige el título y **no se reescribe la tabla de versiones de abajo**: sus filas describen lo que integró cada versión hasta la v7 y son historia. Lo que distingue a la v8 no es una fila más sino las **enmiendas fechadas que cada apartado lleva como nota «Corregido (…)»**, cada una con el ID del hallazgo que la motivó; el clon del repositorio tiene un solo commit, de modo que qué cambió exactamente al renombrar el archivo de v7 a v8 no se puede reconstruir desde el historial, y aquí no se inventa. T-0 de la cadena T (`docs/planes_mejora/09_CADENA_PROMPTS_TESIS.md`) añade las de §1.1, §1.2, §2.3, la fila V5 de la Fase 5, §7.B, §9 y los Anexos A y B. Cuatro de ellas son **prospectivas**: declaran lo que la hoja pasa a pedir y qué prompt de la cadena lo implementa, y dicen qué hace hoy el código mientras tanto.

---

## Estado de esta versión

| Versión | Estado |
|---|---|
| v1–v2 | Ruta normativizada con numerales por verificar |
| v3 | Numerales verificados. Vacíos normativos identificados |
| v4 | Parche: PGA + constantes HDS-5 |
| v5 | Corrección de la clase de sitio. Control de salida incorporado |
| v6 | Gobierno centralizado de criterios. Cadena sísmica desagregada |
| **v7** | **Siete cierres integrados. Catálogo de diámetros normalizado. Tablero de pendientes segregado en tres categorías.** |
| **v8** | **Este archivo.** La v7 enmendada en sitio por las sesiones de corrección: cada cambio es una nota «Corregido (…)» en el apartado que corrige, con su ID. El encabezado decía «v7» hasta T-0 (`INF-5.1.11`) |

### Cambios respecto de la v6

| v6 decía | v7 corrige | Origen |
|---|---|---|
| "La Tabla A.1 organiza sus entradas **por geometría, no por material**" | **Sobreafirmación mía.** La Tabla A.1 organiza por **carta de material/forma** y, dentro de cada carta, por configuración de borde. Ver §4.2.1 | Autocorrección |
| Excepción de periodo corto: verificación pendiente | **Retirada — la regla no existe.** Verificado contra AASHTO LRFD 9.ª ed. (2020), Art. 3.10.3.1 y C3.10.3.1: la Clase F exige estudio de respuesta de sitio, sin dispensa. Pasa a adopción declarada `[A]` — ver §0.5 | Corrección posterior a la v7 |
| F_pga: valores por confirmar | **Confirmados** en Tabla 2.4.3.11.2.1.2-1: C=1.0, D=1.0, E=0.9 para PGA ≥ 0.50 | Cierre 3 |
| Catálogo comercial de diámetros bloquea M2, M7, M8 | **Desbloqueado.** Progresión normalizada 0.90 m + 0.15 m, con topes por norma de producto. Sin catálogo de proveedor | Cierre 7 |
| n de HDPE: vacío sin valor | **Rango declarado** (0.010–0.013) por analogía. **No un valor puntual** — ver §4.1.1. *Corregido en T-4 (`INF-3.2.1`): el rango ya no es una analogía; es `[C]` **0.009–0.015**, fila «Corrugated Polyethylene, Smooth» de la Table B.1 de HDS-5 (pág. B.6)* | Cierre 7, corregido |
| Lista única de 7 "verificaciones pendientes" | **Tres tableros separados** por naturaleza del pendiente, con dos ítems que faltaban | Reestructuración |

---

## Convención de etiquetas

| Etiqueta | Significado |
|---|---|
| **[N]** | Exigencia normativa peruana vigente, con numeral verificado |
| **[N→]** | Valor normativo aplicado **por analogía**. Requiere declaración expresa |
| **[C]** | Vacío normativo cubierto con fuente técnica reconocida (FHWA, AASHTO, ASTM), declarado |
| **[A]** | Sin norma ni fuente única. Adopción declarada + análisis de sensibilidad obligatorio |

**Regla de coherencia:** la etiqueta debe corresponder al origen real del valor. Un criterio justificado invocando una disposición normativa no puede etiquetarse `[A]`. Cuando una tabla normativa aporta los valores pero la elección entre ellos es del proyectista, se desdobla: **la tabla es [N], la elección es [A]**.

---

## 0. Marco normativo

### 0.1 Jerarquía

| Ámbito | Documento | Rol |
|---|---|---|
| Hidrología, TR, tipo de obra, Manning, velocidades, borde libre, protección de salida, cunetas | **Manual de Hidrología, Hidráulica y Drenaje** (RD 20-2011-MTC/14) | [N] Norma base |
| Resguardo napa–subrasante, compactación, densidad de calicatas, terraplén sobre NF somero | **Manual de Suelos, Geología, Geotecnia y Pavimentos** (RD 10-2014-MTC/14) | [N] |
| Cargas, combinaciones, HL-93, sobrecarga en trasdós, PGA, zapatas en talud, diseño del concreto | **Manual de Puentes** (RD 041-2016-MTC/14) | [N] |
| Clase de sitio sísmica (indeterminada; prohibido suponerla E o F, §0.5); Sección 12 (estructuras enterradas) | **AASHTO LRFD Bridge Design Specifications** | Norma matriz. `[C]` donde el Manual no tipifica; la clase de sitio **no** es uno de esos casos: es un dato de sitio `[S]` pendiente de ensayo, y la elección de filas de `F_pga` es `[A]` — ver §0.5 |
| Capacidad portante, FS de muros, licuefacción, c y φ, cimentación en talud | **RNE E.050** (RM 406-2018-VIVIENDA) | [N] en su ámbito (edificaciones); **[N→] por analogía** para el cabezal vial (corregido en el cierre de T-7b: nota de abajo) |
| Perfil de suelo licuable (señal técnica) | **RNE E.030** (RM 183-2026-VIVIENDA) | [N] con reserva de ámbito (0.4) |
| Durabilidad del concreto y recubrimientos | **RNE E.060**, Cap. 4 y Art. 7.7 | [N] por excepción declarada (0.2) |
| Materiales, camas, rellenos, ejecución, partidas | **EG-2013, Sección 500** (RD 22-2013-MTC/14) | [N] |
| Diámetros normalizados y clases de tubería | **ASTM C76 / AASHTO M170** (concreto), **AASHTO M36 / ASTM A760** (TMC), **AASHTO M294 / ASTM F2306** (HDPE) | [C] normas de producto |
| Control de entrada y salida, HW/D | **HDS-5 (FHWA), 3ª edición, abril 2012** | [C] |
| Velocidades máximas en materiales flexibles | **WSDOT Hydraulics Manual M 23-03.12, Tabla 8-4 «Pipe Abrasion Levels»** (fuente técnica; NO está en `normas/` de este repositorio — *desde T-0, 2026-11-11, sí está en el repositorio de normas y en el registro como fuente presente `WSDOT_HM`, con la Tabla 8-4 en las págs. impresas 8-27 y 8-28; la cita con su frase la transcribe T-4*) | [C] — 4.572 m/s (15 ft/s) para TMC y HDPE, `'v_max_tmc'` / `'v_max_hdpe'`. *Corregido desde* «PPI / FHWA — valores por extraer» (`R48-030`, `MAT-O14`): la fuente que cerró el criterio es WSDOT, no PPI/FHWA, y el valor está extraído |

> **Defecto declarado (T-7a, correcciones de la auditoría, 2026-11-13).** La fila de **RNE E.050** dice `[N]` sin la salvedad de su ámbito: E.050 establece los requisitos «con fines de cimentación de edificaciones y otras obras indicadas en esta Norma» (Art. 1, pág. 7) y su ámbito es el del Reglamento Nacional de Edificaciones (Art. 3, pág. 7). Aplicada a una obra **vial** —el cabezal de una alcantarilla— es **[N→] por analogía**, no [N]: lo que hace cercana la analogía es que la misma norma manda que el muro de contención cumpla su Capítulo IV (39.13.7, pág. 73). Desde T-7a el código lo aplica así a la profundidad mínima de desplante del cabezal (criterio `profundidad_cimentacion_min_cabezal_m` [N→], Art. 26.2, cita `E050.26.2#PROFUNDIDAD` con su `Interpretacion`), y el peralte mínimo de la zapata armada de E.060 15.7 entra también como [N→] (`peralte_min_zapata_armada_m`). **Esta tabla, y el rótulo «Estabilidad — E.050 [N]» de §9.3, siguen mal mientras no se corrijan** (es de T-7b, que decide el marco de estabilidad): quien diseñe leyendo solo esta hoja tomará E.050 como norma propia del cabezal vial. Ficha T7A-08.

> **Corregido (ficha T7A-08, cierre de T-7b, 2026-11-13).** La fila de arriba y el título de §9.3 ya dicen `[N→]` para el cabezal vial. En la estabilidad del cabezal E.050 entra solo en el **marco ASD**, que informa y no rige (Fase 9): el que rige es el LRFD de AASHTO 11.6.

### 0.2 Regla de consistencia carga–resistencia — RESUELTA

El Manual de Puentes establece que las combinaciones se rigen por **AASHTO LRFD Sección 3.4.1** y el diseño del concreto por **AASHTO LRFD Sección 5** (num. 2.4.5.3 y Sección 2.9, págs. 140-143 y 337).

**Vía 1 adoptada: AASHTO LRFD de extremo a extremo.** E.060 no gobierna el diseño estructural.

**Excepción declarada — durabilidad.** E.060 Cap. 4 y Art. 7.7 sí aplican, por ser especificación de **materiales**, no de la relación carga–resistencia, y por estar calibrados con cementos peruanos (Tipo V, nomenclatura NTP). Regla de conflicto: rige el recubrimiento **mayor** entre AASHTO y E.060. Única mezcla admitida; se escribe expresamente en la memoria.

### 0.3 Vacíos normativos y su estado

| Vacío | Estado en v7 |
|---|---|
| Control de entrada / salida | El Manual MTC no lo desarrolla. HDS-5 3ª ed. (2012) aplicado **por encima** del mínimo normativo `[C]`. **Aporte metodológico** |
| Relación HW/D | No existe en el Manual MTC. **`[A]` 1.2–1.5** (corregido desde `[C]`: el rango 1.0–1.5 **no lo prescribe el HDS-5**, lo describe — ver V4b en Fase 5. Ref. `NOR-HDS-02`, `MAT-D2`). Cableado en `M5.v4b_relacion_hw_d` desde S14. El control real del embalse sigue siendo V5: V4b es un tope de práctica y cumplirlo no dice nada sobre el remanso dentro del derecho de vía |
| Velocidad máxima en TMC y HDPE | Tabla Nº 10 no los cubre. **`[C]` 4.572 m/s** (15 ft/s, conversión exacta) para los dos, de la Tabla 8-4 del WSDOT Hydraulics Manual M 23-03.12, adoptado como techo conservador porque el catálogo de M2 no modela protección por calibre ni revestimiento (`'v_max_tmc'`, `'v_max_hdpe'`). *Corregido desde* «Fuentes identificadas (PPI, FHWA); valores numéricos aún por extraer» (`R48-030`, `MAT-O14`). ***Corregido en T-4 (`INF-3.2.4`):** los dos valen 4.572 m/s y **no son la misma cosa**. El del **HDPE** sigue `[C]`: la fuente **prohíbe** el termoplástico en abrasión severa (§8-3.3, pág. 8-13) y la Tabla 8-4 pone ese nivel por encima de 15 ft/s. El del **TMC** pasa a `[A]` con ventana (3.048, 4.572) m/s: para el metal la tabla no prohíbe nada, pide más calibre o solera de concreto, de modo que «techo conservador de la Tabla 8-4» no era lo que la fuente dice — ver la nota de §3.4* |
| n de Manning para HDPE | Tabla Nº 09 no lo lista. **Rango 0.010–0.013 aplicado por analogía al concreto** `[N→]` (corregido desde `[A]`: lo exige la **regla de coherencia** de §0.1 — un valor justificado invocando una fila de una tabla normativa no puede ser `[A]` —, y es el mismo caso que `resguardo_HW_subrasante` y `h_relleno_min_concreto_tmc`. Ref. SIS-D-11). ***Corregido en T-4 (`INF-3.2.1`):** hay fuente técnica que da el n del polietileno corrugado de interior liso —HDS-5 Table B.1, 0.009–0.015—, de modo que la analogía se retira y el criterio es `[C]`, con el rango de la fila* |
| Flotación de conductos | El Manual de Puentes define subpresión (2.4.3.8.2, pág. 113) pero no incorpora AASHTO LRFD Sec. 12. Definición `[N]`; la verificación se plantea como **equilibrio de factores de carga LRFD** (§Fase 5, V7), con los γ de las **Tablas 2.4.5.3.1-1 y 2.4.5.3.1-2 del propio Manual** (pág. impresa 143; son las 3.4.1-1/-2 de AASHTO, transcritas) `[N]`, y `factores_carga_aashto` `[A]` limitado a **qué fila** de γp describe a cada estructura. **Corrección de esta tabla** (`NOR-PUE-04`): decía «los γ … vía `factores_carga_aashto` `[A]`», y llamaba adoptado a lo que la norma peruana escribe. El Manual sí transcribe las dos tablas, en la misma página que este documento ya citaba. **Ya no un FS global:** un FS es lenguaje de tensión admisible y §0.2 adopta LRFD de extremo a extremo |
| Clase de sitio | **Cerrado en contra de lo que decía la v7, dos veces.** AASHTO no concede dispensa alguna para la Clase de Sitio F: exige estudio de respuesta de sitio específico. Y el expediente ya no se atribuye esa clase — suponerla E o F está vedado sin dato geotécnico —: la clase es `[S]` sin valor y leer los factores tabulados como envolvente C/D/E es adopción `[A]` del proyectista (`F_pga`) — §0.5 |

### 0.4 Marco sísmico — CERRADO

**Aceleración en roca.** Mapa **"Isoaceleraciones Espectrales Suelo Tipo B, AASHTO 2014 (Roca), periodo estructural 0.0 seg (PGA)"**, Manual de Puentes, Apéndice A3, Tr = 1000 años. Lectura para La Unión (Piura): **PGA = 0.50 g** `[N]`.

Se descartan expresamente los mapas de S_s (T = 0.2 s) y S₁ (T = 1.0 s), que corresponden a aceleraciones espectrales y no a la aceleración pico del terreno.

No se usa el Z = 0.45 de E.030 para las fuerzas sobre el muro, y el argumento **de ámbito va primero** — pero no es el que parece. El **Art. 4 «Ámbito de aplicación»** (pág. impresa 7) aplica la norma «a) al diseño de **edificaciones** nuevas. b) al reforzamiento de **edificaciones** existentes…», y un cabezal de alcantarilla no es una edificación: cierto, pero insuficiente. **E.030 no guarda silencio sobre lo que no es edificación.** Su **Art. 7.3** (pág. impresa 8) los nombra y se los **atrae**:

> «Mientras no se cuente con normas nacionales específicas para estructuras tales como reservorios, tanques, silos, **puentes**, torres de transmisión, muelles, **estructuras hidráulicas**, túneles y todas aquellas cuyo comportamiento sísmico difiera del de las edificaciones se deben utilizar los valores *Z* y *S* del Capítulo II de la presente Norma Técnica amplificados de acuerdo a la importancia de la estructura, debiendo ser sustentado por el proyectista tomando en cuenta estándares internacionales.»

Es decir: «no es una edificación» **no es lo que saca al cabezal de E.030 — es el disparador del artículo que lo mete**. Lo que lo saca es que la condición suspensiva **no se cumple**: el MTC *sí* cuenta con norma nacional específica, el Manual de Puentes, de modo que el mandato de usar *Z* y *S* nunca llega a activarse. Es un fundamento **positivo** y más fuerte que el silencio: la propia E.030 cede el paso ante la norma sectorial. El argumento por periodo de retorno es el tercero y el discutible (`NOR-E030-03`).

El periodo de retorno de referencia de Z **no lo escribe el Art. 11.1**: escribe «una probabilidad de 10 % de ser excedida en 50 años». Los 475 años son una derivación —Tr = −50/ln 0,90 = 474,6— y la cifra sólo aparece literal en el **Anexo III** de E.030 (pág. impresa 67), sobre estudios de microzonificación (`NOR-E030-01`).

> **Único resto pendiente:** registrar en la memoria las **coordenadas o la curva de isoaceleración** sobre la que se hizo la lectura. Las curvas varían dentro de un mismo departamento y el revisor puede querer reproducir la lectura. Es un dato de trazabilidad, no un cambio de valor.

**Factor de sitio.** Tabla 2.4.3.11.2.1.2-1 del Manual de Puentes, para PGA ≥ 0.50:

| Clase de sitio | F_pga | A_s resultante |
|---|---|---|
| C | 1.0 | 0.50 g |
| D | 1.0 | 0.50 g |
| E | 0.9 | 0.45 g |

Los valores de tabla son **[N]**. La **elección** de F_pga = 1.0 sin conocer la clase de sitio definitiva es **[A]**: conservadora o exacta frente a las tres clases plausibles, con incertidumbre acotada al 10 %.

**Alcance de "conservador":** lo es dentro del marco tabulado. El análisis de respuesta específica de sitio —el que la **Clase de Sitio F** exigiría, sin dispensa posible (§0.5)— podría arrojar valores mayores. Declararlo.

### 0.5 Clase de sitio sísmica — INDETERMINADA; las fuentes prohíben suponerla E o F

**Este expediente no se atribuye ninguna clase de sitio, y en particular deja de atribuirse la Clase de Sitio F.** No porque una fuente diga que el sitio no lo sea, sino por algo más fuerte: **las dos fuentes prohíben expresamente *suponer* la clase E o F sin dato geotécnico o determinación de la autoridad**, y este expediente no tiene ninguna de las dos — el SPT está pendiente (Tablero 3.6). AASHTO LRFD, articulado, al pie de la Tabla 3.10.3.1-1 (pág. impresa 3-102): «Site classes E or F should not be assumed unless the authority having jurisdiction determines that site classes E or F could be present at the site or in the event that site classes E or F are established by geotechnical data». El Manual de Puentes lo endurece (num. 2.4.3.11.2.1.1, pág. impresa 122): «Las clases de Sitio E o F no serán supuestas a no ser que la Entidaddetermine la clase de sitio E o F o estas sean establecidas por datos geotécnicos» *(«Entidaddetermine», sin espacio, es errata del impreso y se transcribe tal cual)*. La misma cláusula trae el deber positivo, que es el trabajo pendiente: «a site investigation shall be undertaken sufficient to determine the site class».

Los tres hechos que el expediente sí declara, cada uno con su cita y **sin traslado entre ellos**:

1. **E.030 clasifica el sitio como perfil S5** «Suelos excepcionales», por su primera viñeta («Suelos potencialmente licuables»): arenas saturadas con NF a 1.4 m en la llanura del Bajo Piura. Esa clasificación trae una prohibición condicionada de construir (Fase 0-bis) — y es un esquema **distinto** del de AASHTO: S0–S5 por descripción, no A–F por rigidez medida sobre los 100 ft superiores. Ninguna de las dos fuentes imprime una equivalencia «S5 = Clase F», y ambas coinciden en la consecuencia: ninguna tabula factor para su categoría excepcional (la Tabla Nº 4 de E.030 no tiene columna S5; la fila F son cinco asteriscos).
2. **La clase de sitio de AASHTO / Manual de Puentes está indeterminada**, y suponerla E o F está vedado (citas de arriba). La cierra la caracterización de los **100 ft (30.48 m) superiores** (Vs30 o N̄) — la profundidad que el Art. 3.10.3.1 escribe: «Sites shall be classified by their stiffness as determined by the shear wave velocity in the upper 100 ft». **No la cierra el SPT de 15 m** de E.050 Art. 38, que responde a otra pregunta (licuefacción) y se detiene a mitad de la columna que esta clase necesita.
3. **Mientras esté indeterminada, el factor de sitio se lee como envolvente de las filas C, D y E** (§0.4): la tabla es `[N]` y la elección de filas es `[A]` — el criterio `F_pga`, con su sensibilidad declarada. La fila F no está entre las leídas por dos razones que valen hoy: **no da factor** (cinco asteriscos y remisión a estudio) y **suponerla está vedado**. Si la campaña devolviera Clase F, no queda fila con factor: queda el estudio, y esta memoria no podría cerrarse sin él.

**La licuefacción entra por otra vía, no por la clase de sitio.** AASHTO la evalúa en su Sección 10 (Cimentaciones), Art. 10.5.4.2 «Liquefaction Design Requirements» (pág. impresa 10-34), disparada por *zona sísmica 3 o 4* más *napa freática en los 50 ft superiores* más *características del suelo*: ninguna de las tres condiciones es la clase de sitio, y «Site Class F» no aparece en ninguna página de la Sección 10. Y el propio 10.5.4.2 **espera** que a un sitio licuable le aplique un factor de sitio tabulado — manda analizar en configuración no licuada y licuada con «The design spectrum should be the same as that used in the nonliquefied configuration», acotado por «the site factors in Article 3.10.3.2» —, lo que es incompatible con que la licuefacción hiciera Clase F por sí sola: la fila F no tiene factor con que empezar. El reparto coherente es el que este expediente hace: clasificar por rigidez medida (pendiente) y evaluar la licuefacción aparte, con el SPT de la Fase 0-bis.

**Lo que sí cambió antes y se conserva anotado — la dispensa que no existe.** Las versiones previas de este apartado afirmaban que AASHTO LRFD, Art. 3.10.3.1, autoriza una dispensa por periodo fundamental corto (T ≤ 0.5 s) que permitiría clasificar el sitio como si los suelos no licuaran. **Esa regla no existe.** Se verificó contra la 9.ª edición (2020): no está en el Art. 3.10.3.1, ni en su comentario, ni en ninguna tabla o nota de clases de sitio. Para un sitio que clasifique F, el estudio de respuesta se exige con `shall` — y el anclaje correcto es el **Art. 3.10.2 «Seismic Hazard»** (pág. impresa 3-71), no la Nota 2 de las tablas de factores, que dice `should`. Esto no fue un vacío rellenado en silencio: fue una **autorización normativa atribuida a una norma que no la concede**, y es el error más grave que ha tenido este expediente. Un vacío se ve; una cita falsa se cree. Queda anotado aquí, y no borrado, para que nadie vuelva a cerrarlo por el mismo camino.

**Alcance de la adopción de `F_pga`, sin coartada.** Los factores tabulados permiten **dimensionar** el elemento estructural. **No constituyen una evaluación del riesgo de licuefacción**, que permanece como el condicionante técnico no resuelto del proyecto (Fase 0-bis), y los efectos de la licuefacción —asentamiento, desplazamiento lateral, pérdida de capacidad portante— quedan fuera del alcance del script y remitidos al estudio geotécnico del expediente. Un análisis de respuesta específica de sitio **puede arrojar valores mayores** que los tabulados: la adopción **no es conservadora por construcción**, y esa es exactamente la razón de que la elección de filas sea `[A]` y no `[N→]`.

**Lo que cierra este apartado — dos ensayos de profundidades distintas, pedirlos juntos:** (1) la caracterización de los 100 ft (30.48 m) superiores (Vs30 o N̄), con la que se lee la clase; y (2) solo si esa caracterización diera Clase F, el análisis de respuesta dinámica de sitio que el Art. 3.10.2 exige con `shall`.

> **Corregido (`DIS-HR-CLASE-DE-SITIO-F`, `DIS-HR-VIA-DE-LA-LICUEFACCION`, `DIS-HR-30M-VS-100FT`, I2; resolución vinculante del conflicto #8 en `docs/resolucion_clase_sitio.md`).** Este apartado se titulaba «Clase de sitio F — ADOPCIÓN DECLARADA, NO DISPENSA NORMATIVA» y abría con «El sitio clasifica como **Clase de Sitio F** por susceptibilidad a licuefacción […] Eso no ha cambiado». Tres defectos, cada uno con su cita en contra: (1) el salto «suelo licuable → Clase F» no lo escribe ninguno de los dos documentos que la cadena sísmica invoca — en las 1905 páginas de AASHTO, los conjuntos de páginas con `liquef` y con «Site Class F» son disjuntos — y las dos fuentes **prohíben suponer** la clase E o F sin dato geotécnico (`AASHTO_LRFD_9.3.10.3.1#EXCEPCIONES`, `MP.2.4.3.11.2.1.1#EXCEPCIONES`, verificadas); (2) la licuefacción se evalúa por el Art. 10.5.4.2, nunca por la clase de sitio (`AASHTO_LRFD_9.10.5.4.2`, `AASHTO_LRFD_9.10.5.4.2#ESPECTRO`); (3) el Art. 3.10.3.1 escribe «the upper 100 ft», no «30 m» (`AASHTO_LRFD_9.3.10.3.1`). El valor `clase_sitio = "F_con_factores_tabulados_por_adopcion"` que este apartado citaba ya no existe en el código: desde S14 `clase_sitio` es un dato de sitio **`[S]` sin valor**, pendiente de ensayo, y el `[A]` que sí existe es la elección de filas de `F_pga`. Nota de vocabulario (`NOR-VOC-04`): «Clase F» designa tres cosas sin relación en las normas de este expediente — la clase de sitio sísmica, la clase de resistencia del concreto (EG-2013 Tabla 503-07, la matriz del ciclópeo de §9.4) y una clase del acero ASTM A668 que el Manual tabula — y toda mención va calificada.

### 0.6 Demanda sísmica para la evaluación de licuefacción — CERRADO

**Adoptado: Tr = 1000 años** `[A]`, es decir a_max derivado del mismo PGA = 0.50 g usado para la estructura. Se descarta el sismo de 475 años de E.030.

**Fundamento:** al tratarse de infraestructura vial regida por el Manual de Puentes, se exige al suelo la misma demanda sísmica que a la estructura de concreto que soporta. Un terreno evaluado a 475 años bajo una estructura diseñada a 1000 años es una incoherencia de niveles de seguridad dentro del mismo expediente.

> **Parámetro adicional que esta decisión genera.** El procedimiento simplificado de evaluación de licuefacción no se alimenta solo de a_max: requiere también la **magnitud del sismo (M_w)** para el factor de escala de magnitud (MSF). El PGA del mapa no la entrega. Debe adoptarse y declararse una M_w —por desagregación del peligro sísmico o por adopción justificada del sismo de diseño de la zona de subducción del norte peruano— antes de que la evaluación sea ejecutable. **Nuevo criterio `[A]` en el tablero.**

### 0.7 Gobierno de criterios adoptados

**Regla arquitectónica:** todo parámetro que no sea una exigencia normativa verificada se declara **una sola vez**, en `criterios_adoptados.py`, y se propaga desde allí.

> **Corregido (`EXT-V-01`, EXT-10).** La regla es de **un solo punto de definición**, no de un solo archivo, y la frase de arriba se quedó corta dos veces. Primero, desde S14 los datos de sitio **[S]** de corredor —el PGA del mapa, la zona sísmica, el corredor mismo— viven en `datos_sitio.py` y no en `criterios_adoptados.py`, porque no se eligen: se leen (taxonomía [S] de `CLAUDE.md`). Segundo, la auditoría externa del 2026-09-19 (V-01) leyó esos [S] como «hardcoding indebido», y no lo son: el repositorio **es** el expediente de una obra y un [S] con trazabilidad en un archivo versionado es más revisable que un campo de formulario. Lo que faltaba era un **requisito de producto**: que el mismo despliegue calcule **otra obra** sin editar código. Desde EXT-10 un [S] de otra obra se declara **por sesión** —bloque `sitio` de la sesión JSON, formato 3, o `--datos-sitio sitio.json`— con **trazabilidad y fecha obligatorias**, por la misma guardia que el archivo (`datos_sitio.establecer_dato_dinamico`); la sesión aporta el **valor y su lectura**, la ficha (concepto, procedimiento, fuente, ámbito) sigue definida **una sola vez** en `datos_sitio.py`, y la memoria imprime de qué archivo salió cada [S] y advierte si el nombre del proyecto no coincide con `corredor_del_proyecto`. Un proyecto nuevo se crea cargando una sesión vacía, nunca vaciando `datos_sitio.py`. El defecto era de esta hoja: describía dos contenedores donde el código tiene tres, y ninguno para la obra que no es la del repositorio.

| Contenedor | Qué contiene |
|---|---|
| **Anexo B** | Solo constantes **[N]** con numeral verificado |
| **`criterios_adoptados.py`** | Todo **[N→]**, **[C]** y **[A]**, con valor, etiqueta, justificación, fuente, ensayo que lo sustituye, rango de sensibilidad y verificación pendiente |
| **`datos_sitio.py`** | Los **[S]** únicos para todo el corredor de la obra del repositorio, con procedimiento, fuente, trazabilidad, ámbito y nivel (EXT-10) |
| **Sesión JSON, bloque `sitio`** (formato 3, EXT-10) | Los **[S]** de OTRA obra, declarados por sesión con valor, trazabilidad y fecha; la memoria los imprime como «declarado (sesión)» con el valor del archivo al lado |

La inconsistencia Clase D/F que motivó la v5 no fue un error de cálculo: fue el mismo parámetro definido dos veces en dos lugares. Un único punto de definición hace esa contradicción estructuralmente imposible.

**Comportamiento exigido:** un criterio con valor `None` detiene el script con excepción, nunca sustituye por defecto. Cada invocación se registra para que M11 imprima solo los criterios usados. Los pendientes se imprimen en bloque aparte.

---

## Fase 0-bis — Licuefacción: el condicionante mayor del proyecto

**E.030 (RM 183-2026-VIVIENDA), Art. 14.6, Tabla Nº 2 — Perfil S5 "Suelos excepcionales".** La celda es una lista de diez viñetas; la primera nombra este suelo y el cierre trae la prohibición. Se transcriben esas dos partes, **con la elisión marcada**:

> Suelos potencialmente licuables. […] Estos casos no están cubiertos en la clasificación establecida en la Tabla Nº2 de la presente Norma Técnica. **Se prohíbe las construcciones apoyadas sobre estos perfiles, salvo que, se efectúe un estudio específico para el sitio, en el cual se debe considerar los mejoramientos en el estrato del perfil.**

> **Corregido (defectos de literalidad de `DIS-HR-CLASE-DE-SITIO-F`, I2; §3 de `docs/resolucion_clase_sitio.md`).** Este pasaje empalmaba la viñeta 1 y el cierre como texto contiguo, con ocho viñetas elididas y sin marca; escribía «en la clasificación de la Tabla Nº 2» donde la fuente imprime «en la clasificación establecida en la Tabla Nº2 de la presente Norma Técnica»; y «salvo que se efectúe» donde la fuente imprime «salvo que, se efectúe», con coma. El literal verificado es la cita `E030.T2#S5`; `constantes_normativas.E030_S5_TEXTO` ya lo transcribía exacto — el defecto era de esta hoja.

**E.050, Art. 38 — condiciones concurrentes:** suelo arenoso/limo arenoso no plástico o grava en esa matriz; sumergido bajo napa freática; historia sísmica que haga sospechar la posibilidad.

**E.050, Art. 38 — ensayo exigido:** **SPT (NTP 339.133), perforaciones ≥ 15 m, ensayos cada 1 m.** DPSH, CPT y Vs como preliminares o complementarios, con calibración previa contra SPT (salvo CPT y Vs, que pueden calcular directamente el potencial complementando al SPT).

**Demanda sísmica de evaluación:** a_max de Tr = 1000 años (§0.6), más M_w por declarar.

### Lo que significa

1. **El elemento en riesgo no es el cabezal: es el terraplén de 5 km.** El modo de falla es asentamiento y desplazamiento lateral del cuerpo del terraplén, con las alcantarillas como puntos de concentración de daño.
2. Sin ensayos no se cierra ninguna de las dos preguntas, **y son dos, de dos taxonomías que ninguna fuente empareja**: el SPT de 15 m evalúa la licuefacción (la que hace del sitio un perfil S5 de E.030); la clase de sitio de AASHTO se lee sobre los 100 ft (30.48 m) superiores, y suponerla E o F está vedado (§0.5). *(Esta línea decía «la condición S5 / Clase F»: la barra asimilaba las dos taxonomías — el defecto de fondo dicho en un signo de puntuación.)*
3. La conducta correcta a nivel de perfil es declararlo como condicionante principal, especificar el ensayo con su alcance normativo y remitir la solución al expediente.
4. Si se confirma, la solución es mejoramiento del terreno de fundación bajo el terraplén, con impacto en presupuesto y plazo. Va en las conclusiones.

**Reserva de ámbito.** E.030 es norma de edificaciones y una vía no lo es: la prohibición literal del S5 no es directamente exigible al bypass, pero la señal técnica sí. Declararlo en ambos sentidos.

---

## Fase 1 — Datos de entrada

### 1.1 Por punto crítico (fila del CSV)

| Dato | Unidad | Origen | Ancla |
|---|---|---|---|
| Progresiva del cruce | km | Red de cauces ∩ trazo (QGIS) | — |
| Caudal de diseño Q | m³/s | Tc.py + IDF con TR de Fase 2 | [N] |
| Área de cuenca | ha | r.watershed — **solo clasificador** | [N] |
| Pendiente del cauce S | m/m | DEM | — |
| Cota de terreno natural | msnm | DEM / topografía | — |
| Cota de rasante | msnm | Perfil longitudinal, tras 7.A | [N] DG-2018 |
| Cota de subrasante | msnm | Rasante − espesor del paquete estructural | [N] |
| **CBR de diseño de la subrasante** | % | Calicatas | [N] — define el resguardo de V4 |
| Ángulo de esviaje | ° | QGIS | [N] |
| Ancho de plataforma | m | Sección típica | [N] DG-2018 |
| Cota de fondo del receptor | msnm | Nivelación del dren/canal | — |
| Q de diseño del receptor | m³/s | ANA / Junta de Usuarios | [N] Ley 29338 |
| Cota TW | msnm | **Calculada** (1.3) | [C] |
| Clasificación SUCS de fundación | — | Calicata más cercana | [N] E.050 |
| Familia | A/B/C | Fase 2 | [N] |

> **Corregido (`INF-3.1.5`, `INF-5.2.5`, T-0, 2026-11-11).** La fila «Caudal de diseño Q» da como origen «Tc.py + IDF con TR de Fase 2». **El programa no calcula el caudal y `legacy/Tc.py` no corre en este repositorio** (importa `matplotlib` en su nivel superior, que no está en `requirements.txt`; `CLAUDE.md`, sección GUI): `Q_m3s` entra **ya calculado** por la columna del CSV, y lo único que el programa comprueba de él es que sea positivo y finito. Desde T-0 el origen que esta hoja declara es otro: **el caudal lo calculará el módulo de hidrología `MH_hidrologia` que crea T-1** de la cadena T —tiempo de concentración (Manual, §3.9 y Tabla 05), intensidad desde la serie de la estación y la relación IDF (§3.7, §3.8.1), coeficiente C (Tabla 08) y método racional (§3.12.2), con el TR de la Fase 2—, **sin quitar la vía actual**: si `Q_m3s` viene lleno, gana, y la memoria lo imprime como caudal declarado por el estudio hidrológico. `legacy/Tc.py` queda como antecedente. **Mientras T-1 no exista**, el único origen real del caudal es el estudio hidrológico externo que llena la columna, y `M1_clasificacion.PERFILES[Familia.A].origen_del_caudal` sigue nombrando a `Tc.py`: lo cambia T-1 con su test. Las entradas de diseño y quién las aporta están en `docs/contrato_entradas.md`.

> **Hecho (`INF-3.1.2` a `INF-3.1.6`, `INF-5.2.5`, T-1, 2026-11-11).** `MH_hidrologia` existe (`src/modulos/MH_hidrologia.py`, Fase 1-bis) y `PERFILES[Familia.A].origen_del_caudal` lo nombra. El caudal de un punto de Familia A o B tiene tres orígenes, en este orden: (1) `Q_m3s` declarado en `--datos-externos`; (2) la columna `Q_m3s` llena, que la memoria imprime como «Q declarado por el estudio hidrológico»; (3) la columna **vacía** y la corrida trae `--cuencas` y `--estacion`: lo calcula el programa con el TR de la Fase 2 y deja nueve pasos de memoria con su cita (ocho hasta la auditoría de T-1, que sumó el 1b.3b). Sin ninguna de las tres, `DatoFaltanteError('Q_m3s')` como antes. **Cuatro precisiones contra la fuente primaria, que corrigen la nota de T-0 de arriba y el prompt de T-1:** *la Tabla Nº 05 no lista a Témez* —sus filas son Kirpich, California Culverts Practice, Izzard, FAA, onda cinemática y retardo SCS—; la fórmula de Témez es la **ecuación (30) del núm. 3.12.2.1** (pág. impresa 51), con L en km y Tc en horas; *el método racional vale para «A<10 Km2»*, desigualdad estricta (pág. impresa 49); *la Tabla Nº 08 no tiene fila de pavimento*; y *de las ocho distribuciones del núm. 3.7.1 el Manual sólo imprime el estimador de tres* (Normal, Log Normal de 2 parámetros y Gumbel), que son las que el programa ajusta. **Y cinco que dejó la auditoría de T-1:** *la Tabla Nº 05 describe, no prohíbe* —el «(3 a 10%)» de Kirpich y las «800 Ha» de la ecuación de retardo son la población de la que salió cada fórmula, y qué se hace fuera lo decide el criterio [A] `tc_fuera_de_la_poblacion_del_metodo` (no evaluar, valor de archivo, o evaluar con aviso), con el mismo trato para California, que la tabla llama «esencialmente» la de Kirpich—; *de la tabla se implementan cuatro filas*, las dos de cauce más la de la FAA (flujo superficial) y la de retardo SCS (con el número de curva como columna opcional), para que una cuenca plana y una cuneta tengan un tiempo de concentración evaluable; Izzard y onda cinemática llevan la intensidad dentro de la fórmula y quedan diferidas (ficha `T1-07`); *la fórmula de Témez trae consigo el coeficiente de uniformidad K* de la ecuación (31), y usarla con el racional simple es un **uso híbrido** que se declara: K lo decide el criterio [A] `coeficiente_uniformidad_temez` (ficha `T1-08` para el método completo); *el Manual no fija una duración mínima de lluvia* y la cubre una fuente técnica [C], WSDOT Hydraulics Manual núm. 2-6.3 (5 minutos), criterio `duracion_minima_lluvia_min`; y *el coeficiente de una superficie de la plataforma vial* sale de la Table 2-2 de la misma fuente [C], criterio `coeficiente_escorrentia_superficie_vial`, nunca de una fila de la Tabla Nº 08 puesta por omisión. La fila de arriba, «Tc.py + IDF con TR de Fase 2», **sigue mal** en la tabla y se deja con esta nota: léase «declarado en `Q_m3s`, o calculado por `MH_hidrologia`». La serie, las cuencas y los años FEN son entradas del proyecto (`docs/contrato_entradas.md` §2-bis).

### 1.2 Encabezado del CSV

```
id,progresiva_km,familia,Q_m3s,area_ha,S_cauce,cota_terreno,cota_rasante,
cota_subrasante,cbr_subrasante,esviaje_grados,ancho_plataforma,
cota_fondo_receptor,Q_receptor_m3s,cota_TW,sucs_fundacion,
NF_profundidad_m,cota_fondo_entrada,cota_coronacion_canal
```

> **Corregido (`INF-5.1.11`, T-0, 2026-11-11).** Este encabezado listaba **16** columnas y el programa carga **19**: las de `M0_carga.COLUMNAS`, que no es una lista escrita a mano sino los campos de `modelos.PuntoCritico` en su orden. Las tres que faltaban aquí se añadieron al final del tipo, cada una por una corrección ya cerrada, y la hoja no se enteró: **`NF_profundidad_m`** (profundidad del nivel freático en el cruce, dato de sitio `[S]` medido punto a punto; la leen la Fase 9 —el cabezal— y la Fase 8 —la presión del agua sobre un TMC o un HDPE—, y V7 **sólo** con el criterio `nivel_agua_diseno_v7` = `nf_del_punto`; *corregido el 2026-11-18, ver la nota siguiente*), **`cota_fondo_entrada`** (el invert de entrada MEDIDO; vacía, rige el criterio `origen_cota_fondo_entrada`) y **`cota_coronacion_canal`** (la cota del labio del canal que compara `VC1` en la Familia C). Las tres admiten celda vacía; qué celdas pueden venir vacías, y en qué familia, lo fija `M0_carga.VACIOS_ADMITIDOS` y no esta hoja. Un test (`tests/test_t0_gobernanza.py`) compara este bloque con `M0_carga.COLUMNAS`, para que no vuelvan a separarse. El origen de cada columna —quién la mide y con qué— está en `docs/contrato_entradas.md`.

> **Corregido (`VE1-01` D3, `VE2-01` (3), dueño, 2026-11-18).** La nota de arriba decía de `NF_profundidad_m` «la lee V7», sin condición, contra la fila V7 de la Fase 5 de esta misma hoja («Tubería vacía, NF en su cota más alta») y contra el Manual de Puentes, núm. 2.4.3.8.2 (3.7.2 AASHTO), pág. impresa 113 (PDF 114), que hace actuar la subpresión sobre los componentes «que se encuentran debajo del nivel de agua de diseño», nivel que según el núm. 2.4.3.8.1 de la misma página «serán los especificados y/o aprobados por el Propietario». Lo que el código hace: con el valor de archivo del criterio [A] `nivel_agua_diseno_v7` (`en_la_clave`, el conducto sumergido entero) **V7 no lee la columna**; la lee sólo con `nf_del_punto` (`M8.cota_nivel_agua_v7_del_nf`, desde VE-2; ver la nota bajo la tabla de la Fase 5). La leen siempre la Fase 9 (la estabilidad del cabezal y su armado, desde T-7b) y la Fase 8 (la presión del agua sobre la pared de un TMC o un HDPE, desde T-5). Mientras esta hoja dijo «la lee V7» la discrepancia estuvo declarada en el punto de uso —la fila de la columna en `docs/contrato_entradas.md` y su concepto en `src/variables_entrada.py`— y reportada en las fichas VE1-01 y VE2-01 de `docs/decisiones_diferidas.md`; con esta corrección esas declaraciones se retiran.

### 1.3 TW: se calcula, no se mide

1. Obtener Q de diseño del receptor (ANA / Junta de Usuarios) **[N]**
2. Manning en la sección del receptor con ese Q y su pendiente → tirante normal → cota de agua **[N]**
3. Sin caudal documentado: **dos escenarios acotados** (salida libre / receptor a sección llena), cumplir en ambos **[A]**

> **Los tres pasos piden un dato que esta hoja no lista en ninguna parte, y el
> defecto es de esta hoja** (`SIS-B-04`, cerrado en S20). El paso 2 dice «Manning
> **en la sección del receptor**» y el paso 3 dice «receptor **a sección
> llena**»: los dos necesitan la **geometría de esa sección** —ancho de solera,
> talud, pendiente longitudinal, n de Manning y **profundidad total del cauce**,
> esta última porque sin ella «a sección llena» no es un nivel—. Ni la Sec. 1.1
> ni el encabezado de la Sec. 1.2 la traen, y ningún numeral la fija: es la
> geometría de una obra de terceros, el dren de la Junta de Usuarios, que hay
> que ir a levantar.
>
> **Cómo lo resolvió el código, para que quien lea la hoja sin leer el código no
> se quede con un procedimiento que no arranca.** La sección entra por el
> criterio `seccion_receptor` **[A]**, con su ventana y su trazabilidad, y el
> procedimiento vive en `M3_hidraulica.tw_seccion_1_3`, que recorre **cuatro**
> vías en orden de precedencia —de lo más determinado a lo más supuesto—:
>
> 1. TW declarado por el proyectista (`--tw`).
> 2. Columna **`cota_TW`** del CSV. El Tablero 3.1 la rotula «Calculada (1.3)»:
>    es el paso 2 resuelto fuera, y lo que faltaba era la resta que la convierte
>    en tirante, `TW = cota_TW − cota_fondo_salida`.
> 3. Columna **`Q_receptor_m3s`** + `seccion_receptor`: los pasos 1 y 2 enteros.
> 4. Sin caudal documentado: el paso 3, los dos escenarios acotados.
>
> **Sobre «cumplir en ambos» del paso 3.** El diseño corre con el escenario
> **gobernante** —el TW mayor— y los dos se imprimen en la memoria. No es un
> atajo: `h_o = max(TW, (y_c + D)/2)` no decrece con TW, `HW` de salida crece con
> `h_o`, y el control que gobierna es el mayor de los dos HW; luego V4 y V4b,
> que son las únicas verificaciones que dependen del TW, tienen su peor caso en
> el TW mayor. Cumplir con el mayor implica cumplir con el otro, y la memoria
> publica los dos números para que se pueda comprobar en vez de creerlo.
>
> **Corregido (`EXT-M-01`, `PC-04`, EXT-0).** «V4 y V4b, que son las únicas
> verificaciones que dependen del TW» es **falso bajo TW ahogante**. Cuando el
> TW alcanza la clave del conducto (TW ≥ D), o la carga a la entrada supera D
> con la salida sumergida, el barril fluye **lleno** —en la salida y en el tramo
> aguas abajo del resalto cuando gobierna el control de entrada, HDS-5 3.1.3,
> pág. 3.2; en toda la longitud sólo bajo control de salida, flujo tipo 4—, y
> entonces el tirante y la velocidad con que se comparan **V1 y V2** ya no son
> los del flujo uniforme de
> Manning (§4.1): son los del **régimen del barril**, que depende del TW. El
> Manual MTC lo dice de las dos: «las alcantarillas no deben ser diseñadas para
> trabajar a sección llena» (num. 4.1.1.3.7 b), pág. impresa 79, PDF 82) y la
> velocidad dentro del conducto y a la salida hay que verificarla (num.
> 4.1.1.3.6, págs. impresas 76-77, PDF 79-80). El HDS-5 fija con qué área se
> mide la velocidad a la salida bajo control de salida: la del tirante crítico,
> la del TW, o la sección entera del barril cuando el TW supera su clave (num.
> 3.1.6, pág. impresa 3.18, PDF 100). Hasta esta corrección el código seguía a
> esta hoja: con TW = 1.2 m sobre un D = 0.90 m la memoria imprimía «manda TW:
> la salida está ahogada» y, en la misma página, V1 [OK] con y/D = 0.135 y V2
> evaluada con la velocidad uniforme, cuando a sección llena la velocidad es
> Q/A_llena = 0.0786 m/s < 0.25 m/s y el borde libre no existe. El caso inverso
> también existe: en pendiente suave con salida libre (y_n > y_c) la velocidad
> de salida a y_c supera a la uniforme (1.508 frente a 1.184 m/s en el caso
> medido), de modo que la protección de salida de la Fase 6 recibía una
> velocidad **menor** que la real. Lo que cambia: (1) el TW gobierna también
> V1, V2 y la velocidad que entra a la Fase 6; (2) el «cumplir en ambos» del
> paso 3 sigue valiendo tal cual para V4 y V4b, y para V1/V2 el escenario de TW
> mayor es el gobernante sólo si el barril llena en los dos — si llena en uno
> solo, se evalúan los dos. **Implementado en EXT-3 (2026-09-20)** salvo la
> frase anterior: `M4.resolver_control` emite el régimen del barril
> (`modelos.RegimenBarril`) y la velocidad de salida (`M4.velocidad_de_salida`),
> V1/V2 se evalúan por régimen en `M5` y la Fase 6 recibe
> `ResultadoHidraulico.V_salida`. **Lo que EXT-3 NO hizo, y queda declarado:**
> la corrida sigue evaluando V1/V2 con el escenario de TW **gobernante** (el
> mayor) y no los dos por separado. Bajo «cumplir en ambos» eso no cambia la
> aceptación —si el mayor llena, V1 no cumple y el D se rechaza igual; si
> ninguno llena, el mayor es el que puede caer bajo control de salida y dejar
> V1/V2 pendientes, que ya impide cerrar—, pero sí deja sin imprimir el segundo
> escenario. Ficha `EXT-3-02` en `docs/decisiones_diferidas.md`. Ver la nota
> de §4.1 y las filas V1/V2 de la Fase 5.
>
> **Discrepancia con la fuente primaria, verificada (EXT-3, auditoría
> adversarial).** «El barril fluye lleno» con TW ≥ D no vale a secas bajo
> **control de entrada**: HDS-5 3.1.3, pág. impresa 3.2 (PDF 84), «In Figure
> 3.1C, submergence of the outlet end of the culvert does not assure outlet
> control. In this case, the flow just downstream of the inlet is supercritical
> and a hydraulic jump forms in the culvert barrel» —y la Fig. 3.1D: la
> sumergencia de los dos extremos «does not assure full flow»—. Lo que va lleno
> es la salida y el tramo aguas abajo del resalto; el de aguas arriba sigue
> supercrítico. El código (`modelos.RegimenBarril`, `M4.regimen_del_barril`)
> conserva LLENO para V1 y V2 también bajo control de entrada porque es ese
> tramo el que no tiene borde libre y el que fija la velocidad mínima
> (Q/A_llena), y lo declara así en el punto de uso con la cita
> `HDS5_3ED.3.1.3#SUMERGENCIA`; la velocidad de salida bajo control de entrada
> sigue siendo la del tirante normal (mayor: conservadora para d50). La frase
> de arriba («fluye lleno») lleva el matiz desde esta misma sesión; hasta EXT-3
> se leía como flujo a presión en toda la longitud.

> **Corregido (`INF-3.2.8`, `INF-5.1.7`, T-2, 2026-11-11).** Tres cosas de
> las vías 3 y 4, y las tres son de entrada o de impresión: ningún número de
> la línea base se mueve.
>
> **(a) La sección del receptor puede venir MEDIDA, y entonces gana.** Hasta
> T-2 la sección entraba sólo por el criterio `seccion_receptor` **[A]**, de
> modo que el TW de las vías 3 y 4 salía siempre de una geometría adoptada
> aunque existiera el levantamiento. Entra ahora, opcional y sin valor por
> defecto, por la clave **`seccion_receptor_medida`** de `--datos-externos`
> (global o por punto): un objeto con los cinco campos de
> `servicio.CAMPOS_SECCION_RECEPTOR` —`b_m`, `z_HV`, `S`, `n`,
> `altura_total_m`—, los mismos del criterio. Si está, `M3.seccion_del_receptor`
> la usa y el criterio no se invoca; si falta un campo, sobra uno o alguno
> queda fuera de su dominio, la carga se detiene (`DatoInvalidoError`): no se
> completa con el del criterio.
>
> **(b) La memoria dice de dónde salió la sección, y avisa.** El paso 1.3 y el
> JSON por punto (`tw_seccion_receptor`) llevan el origen
> —«seccion medida (levantamiento del receptor)» o «seccion adoptada [A] por
> falta de levantamiento» (`modelos.SECCION_RECEPTOR_MEDIDA` /
> `SECCION_RECEPTOR_ADOPTADA`)— y, cuando es adoptada, un **aviso**
> (`TWDeterminado.avisos`, `InformePunto.avisos()`): bajo la vía 4 el TW que
> gobierna el diseño es la profundidad total de una sección que nadie midió.
> El aviso no cambia el veredicto de ninguna verificación.
>
> **(c) `Q_receptor_m3s = 0` es un receptor seco, no un dato inválido.** M0
> rechazaba el cero junto con los negativos; un dren que no lleva agua durante
> la avenida es un hecho del sitio. Con 0 la vía 3 entrega TW = 0 (salida
> libre) y lo dice; el negativo se sigue rechazando.

### 1.4 Densidad de investigación geotécnica

**Manual de Suelos, num. 4.2, Cuadro 4.1** (pág. impresa 28). Nivel **Perfil**: **si no existe información secundaria en el tramo**, número de calicatas del Cuadro 4.1 **espaciadas cada 4.0 km** — el orden de prelación que la fuente imprime es usar *primero* la información secundaria existente. Ese 4.0 km **no está en el Cuadro 4.1** sino en un párrafo del num. 4.2, pág. impresa 29; el mismo párrafo fija **2.0 km** para factibilidad y prefactibilidad, ése sí incondicional.

| Clase | IMDA (veh/día) | Calicatas | Profundidad |
|---|---|---|---|
| Autopistas | > 6000 | 2 carriles/sentido: 4 · 3 carriles/sentido: 4 · **4 carriles/sentido: 6** — × km × sentido | 1.50 m |
| Duales / multicarril | 4001–6000 | 2 carriles/sentido: 4 · 3 carriles/sentido: 4 · **4 carriles/sentido: 6** — × km × sentido | 1.50 m |
| 1ª clase | 2001–4000 | 4 × km | 1.50 m |
| 2ª clase | 401–2000 | 3 × km | 1.50 m |
| 3ª clase | 201–400 | 2 × km | 1.50 m |
| Bajo volumen | ≤ 200 | 1 × km | 1.50 m |

La regla es **[N]** y está cerrada. Lo que sigue abierto es el **dato de entrada**: el IMDA de diseño, que proviene del estudio de demanda. Con 5 km y estaciones cada 4.0 km hay 2 estaciones; si la vía resulta de 2ª clase, el requisito es 6 calicatas. Si tienes 5, **decláralo como limitación**.

### 1.5 Aclaración de datos que se confunden

| Dato | **No** es | **Sí** es |
|---|---|---|
| γ, φ del trasdós | Suelo bajo la zapata | Material de cantera detrás del cabezal. Es el que **empuja** |
| c o φ de fundación | Material de cantera | Suelo natural bajo la zapata. Es el que **resiste** |
| γ del relleno | γd del Proctor | Peso unitario **húmedo en servicio**: γ = γd(1+w) |
| c y φ juntos | Ambos a la vez | Solo uno. E.050 Art. 20.2: φ=0 en cohesivos; 20.3: c=0 en friccionantes |
| Pendiente S | La de la alcantarilla | La del **cauce natural** |
| Cota de rasante | Cota de subrasante | Superficie de rodadura. El chequeo de HW va contra la **subrasante** |
| Cota TW | Nivel dentro de la alcantarilla | Nivel en el receptor **durante la avenida** |
| Diámetro mínimo | Diámetro de diseño | Piso normativo (0.90 m). El de diseño sale de la iteración |
| NF 1.4 m | Bajo la rasante | Bajo el **terreno natural**, antes del terraplén |
| PGA 0.50 g | Z de E.030, ni S_s | Aceleración pico en roca Clase B, Tr = 1000 años |
| **A_s** | **k_h** | Aceleración ajustada por sitio. k_h se obtiene aplicándole el factor de muro |
| a_max para licuefacción | Suficiente por sí solo | Requiere además **M_w** para el factor de escala de magnitud |

---

## Fase 1-bis — Hidrología: población mixta por FEN

La serie de precipitación máxima anual en Piura es de **población mixta**: los años con El Niño extraordinario (1983, 1998, 2017) no pertenecen estadísticamente a la misma población que los años neutros.

- Verificar si la serie SENAMHI **contiene** esos años.
  - **Si los contiene:** el ajuste K-S puede estar dominado por dos o tres outliers. Reportar el ajuste con y sin ellos, adoptar el más conservador, declarar el criterio.
  - **Si no los contiene:** el Q de diseño está subestimado de forma grave. Declararlo como limitación central.
- Registrar longitud de registro, estación y años faltantes.
- Va **antes** de la Fase 4. **Sigue abierto** — ver Tablero 3.

> **Corregido (`INF-3.1.4`, T-1, 2026-11-11).** El texto de arriba mezcla un **hecho** (qué años de El Niño contiene la serie) con una **decisión** (qué se hace con ellos), y el criterio `homogeneidad_serie_fen` heredaba la mezcla: su ventana eran dos frases y ningún módulo lo leía. Desde T-1 van separados y el criterio **tiene consumidor**. *El hecho* lo declara el archivo de la estación (`--estacion`), año por año, en su columna obligatoria `fen`. *La decisión* es el criterio, una categoría de tres valores: `serie_completa`, `serie_sin_fen` y `dos_poblaciones`; sigue **sin valor de archivo**, porque se decide con la serie delante. Qué hace el programa: si el caudal lo **calcula** (`Q_m3s` vacío con cuenca y estación) y el criterio no está declarado, el cálculo hidrológico del punto se **detiene** con `CriterioPendienteError`; si el caudal entra **declarado** por la columna, no se detiene nada —es responsabilidad del estudio hidrológico— y la memoria imprime **siempre** un aviso: el criterio rige sólo el caudal calculado, y al declarado el programa no le atribuye ningún tratamiento. **La regla de arriba sigue en pie y el programa la juzga** (la primera redacción de esta nota decía que no se imponía; la auditoría de T-1 la restauró, porque rebajar una regla de esta hoja no es decisión de una sesión). «Reportar el ajuste con y sin ellos» se cumple siempre que la serie trae años FEN: el paso 1b.1 imprime la lluvia de diseño de las dos series. «Adoptar el más conservador, declarar el criterio» lo juzga el paso **1b.3b**: `serie_sin_fen` se puede declarar —el criterio es del proyectista—, pero cuando da **menos** lluvia que la serie completa **el cálculo hidrológico del punto se detiene** (decisión del dueño de esta hoja, 2026-11-11, ficha `T1-09`): un punto no queda dimensionado sobre un caudal que incumple la exigencia del núm. 3.4 y la regla de arriba. Sale por la misma vía que un ajuste que no pasa K-S (`MetodoNoEvaluableError`), con las dos lluvias en el mensaje y el remedio: declarar `serie_completa`, o traer el caudal del estudio hidrológico por la columna `Q_m3s`. Si da igual o más que la completa, pasa, y el paso imprime las dos. Un caudal **declarado** por columna no cambia: avisa y no bloquea. Una serie sin ningún año FEN se avisa como limitación central. Y un tercer contraste que esta hoja no pedía y la auditoría sí: aun con la serie completa, la distribución que pasa K-S puede dejar la lluvia de diseño **por debajo** de un año ya registrado (medido en la serie de prueba: 99.8 mm para 71 años con 173.5 mm observados); el paso 1b.2 lo contrasta con la probabilidad observada de la ecuación (13) y lo avisa, con la advertencia del núm. 3.12.5 (pág. impresa 64) sobre Piura y Tumbes. `dos_poblaciones` se puede declarar y **no se evalúa**: ninguna fuente de `normas/` da el procedimiento (ficha `T1-02` de `docs/decisiones_diferidas.md`). La fuente normativa del mandato es el **núm. 3.4** del Manual de Hidrología (pág. impresa 22): la serie «deberá incluir» los años de El Niño y esa información «debe ser evaluada de tal manera que no se originen sobredimensionamientos»; el Manual no dice cómo. Este apartado deja de estar «abierto» en el programa; sigue abierto en el Tablero 3 mientras la serie de SENAMHI no llegue.

> **Corregido (`VE3-19`, dueño, 2026-11-18).** El aviso de consistencia de la serie, que no juzga ni tiene umbral, lista además los **máximos anuales repetidos** con sus años (`MH.maximos_anuales_repetidos`): la validación hidrológica con casos reales encontró una serie publicada con filas mensuales copiadas bajo otro año (UNTumbes, 2002 = 1989). El programa recibe sólo el máximo anual y dos máximos iguales son normales, de modo que **avisa**, no detiene ni deduplica; la misma etiqueta de año repetida sí es `DatoInvalidoError`. Ver `docs/validacion_hidrologica.md`.

---

## Fase 2 — Clasificación y periodo de retorno

### 2.1 Umbral de luz — binario [N]

**Manual MTC, num. 4.1.1.3.1 y 4.1.1.5.1** (págs. 70 y 88):

| Luz | Denominación |
|---|---|
| **< 6.0 m** | Alcantarilla → Manual de Hidrología |
| **≥ 6.0 m** | Puente → Manual de Puentes |

**No existe la categoría "pontón"** en la normativa MTC. El Manual de Puentes remite al Glosario de Términos (pág. 44).

- Canal de **12 m** → **puente**, fuera del alcance del script
- Canal de **2.75 m** y drenes de tierra → **alcantarillas**

### 2.2 Periodo de retorno — calculado [N]

**Manual MTC, num. 3.6, Tabla Nº 02** (pág. 25):

$$R = 1-\left(1-\frac{1}{T}\right)^{n} \quad\Longrightarrow\quad T = \frac{1}{1-(1-R)^{1/n}}$$

| Categoría | R | n | **TR de diseño** |
|---|---|---|---|
| Quebradas importantes / badenes | 30 % | 25 años | **71 años** |
| Quebradas menores / descarga de cunetas | 35 % | 15 años | **35 años** |

**No existe TR mínimo obligatorio independiente.** No adoptar 50 años "por costumbre".

### 2.3 Familias

**A — Alcantarillas de paso.** Q hidrológico propio. TR 71 o 35 años. Aceptación: V1 + V2 + V4 + V5.

**B — Alcantarillas de alivio.** Q del drenaje longitudinal. TR 35 años. Espaciamiento por Fase 10. Terraplén <1.5 m sin bordillo (geomalla); >1.5 m con bordillo y bajantes a ambos lados, a un solo lado en curvas peraltadas. Aceptación: V1 + V2 + V4 + V5 + espaciamiento de la Fase 10 (ver la nota).

> **Corregido (`INF-5.1.11`, T-0, 2026-11-11).** Esta sección declaraba el conjunto de verificaciones de aceptación de la Familia A («V1 + V2 + V4 + V5») y, con otra redacción, el de la C («No puede alterar la rasante hidráulica ni el borde libre del canal», que el código lee como `VC1`), y **no decía nada de la B**. El código lo refleja tal cual: `M1_clasificacion.PERFILES[Familia.B].verificaciones_aceptacion` vale `None`, con el comentario «Sec. 2.3 no declara conjunto propio». **Desde T-0 la hoja lo declara**, y lo que declara no es una elección nueva sino lo que sus otros apartados ya dicen: (a) una alcantarilla de alivio es el mismo conducto de cruce que una de paso con otro origen de caudal, y la tabla de la Fase 5 no exime a ninguna familia —de ahí **V1 + V2 + V4 + V5**, las que esta sección nombra para la A—; (b) lo que la B tiene de propio es que su posición no la fija un cauce sino la cuneta que descarga, y eso es el **espaciamiento de la Fase 10**, que esta misma frase ya nombraba. **Lo que NO cambia**: el conjunto es la *huella* de lo que esta sección nombra, no un filtro —la Fase 5 sigue aplicándose entera, punto por punto, a las tres familias, y ningún módulo despacha sobre ese campo (`modelos.PerfilFamilia`, `SIS-B-13`)—. **Lo que queda por hacer en el código**: `verificaciones_aceptacion` de la B sigue en `None` porque la verificación de espaciamiento no tiene todavía código de verificación propio (lo que hoy devuelve `M10_espaciamiento.espaciamiento_alivio` cumple siempre, por construcción: `INF-5.1.12`); lo cablea **T-9**, que es el prompt que la convierte en una verificación real, y hasta entonces la discrepancia entre esta frase y el `None` del código queda **declarada aquí** y en la ficha `T0-03` de `docs/decisiones_diferidas.md`.

> **Corregido (`INF-5.1.12`, T-9, 2026-11-12).** Hecho. La Fase 10 tiene desde T-9 una verificación que puede fallar —**VB1**, el espaciamiento ADOPTADO entre dos alcantarillas de alivio contra el máximo de la Fase 10, por tramo (ver la nota de la Fase 10)— y, desde las correcciones de su auditoría, una segunda —**VB2**, el caudal de aporte contra la capacidad de la cuneta, la condición literal del Manual—; `M1_clasificacion.PERFILES[Familia.B].verificaciones_aceptacion` vale `("V1", "V2", "V4", "V5", "VB1", "VB2")`. **Lo que NO cambia**, y es lo que esta sección ya decía: el conjunto es la huella de la frase, no un filtro —ningún módulo despacha sobre el campo, y un test lo comprueba por AST—, y VB1 vive fuera del bucle de diámetros: ningún diámetro la cambia, de modo que cablearla no mueve el dimensionamiento de ningún punto.

**C — Cruces de canales y drenes.** Q = caudal de diseño del canal (ANA / Junta). **No puede alterar la rasante hidráulica ni el borde libre del canal.** Requiere autorización de obras en fuente natural / faja marginal. Marco o multicelda. **Bloqueada por falta del dato de ANA** — ver Tablero 3.

> **Ampliado (`INF-0.4`, T-3, 2026-11-12; corregido por su auditoría el 2026-11-13).** Lo que bloquea un punto de esta familia es ya sólo el **dato** —el caudal y la pendiente del canal, su coronación—, no el programa: los siete criterios del marco (embocadura y su ke, n de Manning, número de celdas, progresión de secciones, espesor de pared y cobertura) tienen valor en `criterios_adoptados.py`, cada uno con su fila, su cita y su ventana, y con los datos del canal el marco se dimensiona sin declarar nada. Del requisito de esta sección, `VC1` sigue midiendo el **borde libre** contra la coronación en el cruce; para la **rasante hidráulica** el programa publica, como **aviso** y no como umbral —ninguna fuente de `normas/` fija uno—, la sobreelevación de la lámina del canal sobre su tirante normal y la longitud **mínima** del remanso aguas arriba, con la sección medida del canal (`seccion_receptor_medida`); sin ella lo avisa como no evaluado, y **no concluye** —lo dice, sin cifra— cuando el canal es de pendiente fuerte (tirante normal no mayor que el crítico: el remanso es una S1 que termina en resalto y la distancia de la horizontal no lo acota) o cuando `VC2` está fuera de tolerancia (la carga a la entrada sale de una descarga libre que el canal no tiene). `VC2` avisa cuando la cota de salida no empalma con el fondo del canal aguas abajo, con una tolerancia `[A]` tomada por analogía del EG-2013 (503.11 g), y **gobierna el empalme**: en esta familia `G2` admite por debajo esa misma tolerancia, de modo que la banda es de dos lados y los dos veredictos no se contradicen. La cobertura mínima del marco (0.3048 m, `[A]` por analogía con la fila del tubo de la Tabla 12.6.6.3-1) es **más restrictiva que la fuente** —el Manual admite la rasante a nivel de la losa (num. 4.1.1.3.4 a), la Lámina Nº 03 dibuja el marco en cruce de canal sin relleno acotado y AASHTO LRFD 12.6.6.3 admite el cajón sin cobertura con la losa diseñada para la carga vehicular directa—, y por eso `G1` del marco **avisa** cuando sólo falta esa cobertura; el resguardo bajo la subrasante sigue deteniendo. La progresión de secciones —(1.20, 0.90), (1.50, 1.20), (2.00, 1.50)— es la **decisión del dueño** del 2026-11-12, `[A]` con su ventana; ampliarla espera la sección real del canal (ANA / Junta), ficha `T3-01` de `docs/decisiones_diferidas.md`.

> **Ampliado (rasante hidráulica de la Familia C, 2026-12-06; ficha `RHC-01` de `docs/decisiones_diferidas.md`).** El requisito «no puede alterar la rasante hidráulica» se **verifica** y deja de diferirse por alcance. Lo juzga **`VC3`** (desde VE-3.6): las pérdidas de la obra, `(cota_entrada + HW) − (cota_fondo_receptor + TW)`, no pasan del desnivel `F` que el perfil del canal provee en el cruce (USBR, *Design of Small Canal Structures*, 1978, núm. 2-6). Leído con HDS-5 3ª ed. núm. 3.1.4 —«HW_o is the depth from the inlet invert to the energy grade line» y la pérdida de salida con las dos velocidades (ec. 3.4c / 3.6a)—, eso es decir que la **energía del canal aguas arriba con la obra no supera la que tiene sin ella**: sobreelevación `dE = E_con − E_sin ≤ 0`, y en la rama subcrítica la lámina sube si y sólo si sube la energía. El **límite es cero** (sólo la tolerancia numérica): ninguna norma peruana del repositorio fija una sobreelevación tolerable (MC-HHD, Manual de Puentes, DS 001-2010-AG, Ley 29338). La otra lectura, «rasante = fondo y pendiente», la cubren la entrada a la cota del fondo del canal y `VC2` en el empalme de salida (USBR núm. 2-5: la plantilla del conducto no más de D/2 bajo la del canal). El **remanso** que publicaba la sobreelevación como aviso (7.B.R) pasó a la misma lectura de energía: la lámina en la boca es el tirante subcrítico cuya energía específica es `HW` (antes se restaba `HW − y_n`, que mezclaba energía y tirante y contradecía a `VC3`).

---

## Fase 3 — Tipo, material y durabilidad

### 3.1 Reglas duras [N]

- Luz ≥ 6.0 m → fuera de alcance
- **Diámetro mínimo 0.90 m (36")** — num. 4.1.1.3.4 a), pág. 72
- Excepción de selva alta (TMC Ø48", cauces en V, pendientes 5–60 %) — num. 4.1.1.3.7 a), pág. 78: **no aplica en costa.** Programar la rama y declararla inactiva. *Nota (T-4, `INF-5.1.16`): la rama **no está programada** y no se programó en T-4 —ningún dato de entrada dice en qué región natural está la obra, y activarla por defecto sería inventarlo—. La constante `DIAMETRO_MIN_TMC_SELVA_ALTA_RECOMENDADO` se conserva sin consumidor; qué haría falta para cablearla está en la ficha T4-06 de `docs/decisiones_diferidas.md`*
- Suelo de fundación deficiente → orientar a marco de concreto
- Con palizada: sección única mayor, no múltiple

### 3.2 Catálogo de diámetros normalizado — **nuevo en v7** [C]

**Decisión: no se emplean catálogos de proveedores ni marcas.** El diseño opera con una progresión normalizada que garantiza neutralidad comercial, exigible en proyectos públicos.

**Progresión:** desde **0.90 m** (mínimo normativo MTC) con incrementos de **0.15 m**.

$$D \in \{0.90,\ 1.05,\ 1.20,\ 1.35,\ 1.50,\ 1.65,\ 1.80,\ ...\}$$

**Por qué funciona.** Las normas de producto avanzan en pasos de 6 pulgadas (0.1524 m) por encima de los 24–36", y AASHTO M 294 lo hace en pasos de 150 mm por encima de 750 mm (300, 375, 450, 525, 600, 675, 750 y, desde ahí, 900, 1050, 1200, 1350 y 1500 — num. 7.2.1, leído de la traducción no oficial de `normas/`). La progresión de 0.15 m reproduce esas series con error despreciable.

> **Corregido (`DIS-HR-M294-PASO`, N2).** Esta frase decía «en pasos de 150 mm por encima de 600 mm», con lo que tras el 600 vendría el 750 y no existiría el 675. El num. 7.2.1 de M 294-11 (traducción no oficial, cita `AASHTO_M294_TRAD.7.2.1`, sin firma) lista el 675: de 300 a 750 el paso es de 75 mm y el de 150 mm empieza en 750. Inocuo para el cálculo —ningún tamaño bajo 0.90 m se recorre— y se corrige igual, porque lo que la hoja de ruta dice y la fuente desmiente se reporta contra la hoja de ruta.

**Nota de conservadurismo:** usar 0.90 m redondo en lugar del equivalente exacto de 36" (0.9144 m) subestima el área en ~3 %. El error va del lado de la seguridad y debe declararse.

**Topes superiores de diámetro — de CATÁLOGO `[A]`, obligatorios en el script:**

| Material | Qué tabula la norma de producto (leída del PDF) | Tope de catálogo adoptado |
|---|---|---|
| Concreto reforzado | AASHTO M 170M, Tablas 1 a 5: el conjunto cubre de 300 a 3600 mm, y su Sec. 7.2 «Modified and Special Designs» prevé diseños por encima de lo tabulado | ~2.70 m |
| TMC | ASTM A760, Tabla 1: diámetros nominales de 100 mm (4 in) a 3600 mm (144 in); los 2100 mm son una fila más de la serie, no un máximo | ~2.10 m |
| **HDPE** | AASHTO M 294-11, num. 1.1.1 y 7.2.1: tamaños nominales **de 300 a 1500 mm**, doce diámetros, y el 1500 es la última fila — leído de la **traducción no oficial** que hay en `normas/` (cita `AASHTO_M294_TRAD.7.2.1`, sin firma; el original en inglés sigue ausente) | **~1.50 m** (coincide con el techo de la serie) |

> **Corregido (`DIS-HR-D-MAX`, I2).** Esta tabla se titulaba «Topes superiores por norma de producto» y atribuía los tres topes a ASTM C76 / AASHTO M170, AASHTO M36 / ASTM A760 y AASHTO M294, con la nota «deben confirmarse contra el texto de cada norma de producto antes de citarlos». Se confirmaron **en contra** (verificación por imagen renderizada de los PDF de `normas/`, citas `ASTM_A760.T1` y `AASHTO_M170M.T1_T5#DIAMETROS` del registro): las dos atribuciones contrastables tabulan hasta 3 600 mm, de modo que 2.70 y 2.10 m **no son topes de esas normas** sino topes de **catálogo** — y rotulados como norma descartaban material con una cita que ninguna norma sostiene. Viven como adopción `[A]` en `criterios_adoptados.py` (`'D_max_catalogo'`), con advertencia obligatoria en la memoria; el del HDPE queda además sin contrastar porque M294 está ausente (deuda de gabinete — §15 del plan de correcciones).
>
> **Actualizado (N2).** El tope del HDPE se contrastó sobre la **traducción no oficial** de AASHTO M 294-11 que entró en `normas/` (el original sigue ausente), y el resultado es el contrario que en los otros dos: la serie de tamaños nominales **termina en 1500 mm** (num. 1.1.1 y 7.2.1; tabla de 7.2.2 transcrita como `AASHTO_M294_TRAD.T7.2.2`). No devuelve el tope a la norma: los tres siguen siendo de catálogo `[A]` porque la elección es la misma para los tres y V9 descarta por catálogo; lo que cambia es que la sensibilidad del HDPE declara ese techo como su extremo, y que la memoria ya no puede decir que no se contrastó. Una traducción sin firma no sostiene el rótulo «por norma de producto».
>
> **Corregido (`INF-3.3.1`, T-4, 2026-11-11).** La tabla de arriba y las dos notas anteriores describen el estado hasta T-4, en que los tres topes eran de catálogo `[A]` (`'D_max_catalogo'` = 2.70 / 2.10 / 1.50 m) y dos de ellos no tenían respaldo. **Desde T-4 el tope de diámetro es el menor de tres cosas, y el programa dice cuál gobernó:** (1) el mayor diámetro que la **norma de producto** cubre —`'D_max_norma_producto'` `[C]`: **2.70 m** concreto, que es el último con **diseño estándar** de AASHTO M 170M (Tablas 1 y 3, leídas por imagen): su serie sigue hasta 3600 mm, pero esas filas llevan rayas y remiten a la Sección 7.2, «special designs» cuya pared da el fabricante (núm. 7.2.1 y 7.2.2, pág. M 170M-13); **3.60 m** TMC (AASHTO M 36 Table 6); **1.50 m** HDPE (AASHTO M 294 núm. 7.2.2, traducción no oficial)—; (2) en **TMC**, el mayor diámetro en que la **corrugación adoptada** es estándar según la Table 6 de M 36 —**2.10 m** con la de 68 por 13 mm, criterio `'corrugacion_y_espesor_tmc'` `[A]`; con la de 75 por 25 mm, 3.60 m—; (3) la **disponibilidad de mercado**, `'D_max_catalogo'` `[A]`, que pasa a ser **opcional y sin valor**: el proyectista la declara si la conoce y **sólo puede bajar** el tope (un valor por encima de (1) o (2) se rechaza). Consecuencia: **ninguno de los tres topes se mueve** (2.70 / 2.10 / 1.50 m) y ahora tienen de dónde salir. *(Una primera versión de esta nota llevaba el concreto a 3.60 m; la auditoría de T-4 lo refutó contra la fuente: por encima de 2700 mm la norma no tabula pared.)* El tope de 2.10 m del TMC es el de la **corrugación**, no el de la plancha: con 2.01 mm de espesor el factor de flexibilidad de ASTM A796 núm. 10.3 deja de cumplirse desde ~1.39 m, y eso lo verifica la Fase 8. Ningún punto del expediente de referencia cambia de diámetro.
>
> **Requisito de programación (vigente).** Sin tope superior, la iteración puede converger a un "diámetro" que no existe como producto. El caso especialmente restrictivo es el **HDPE**: si un punto crítico exige más de ~1.50 m, queda descartado por catálogo antes que por hidráulica. El módulo debe devolver *"material descartado por diámetro requerido"*, no un número imposible — y el descarte se rotula como catálogo, nunca como norma.

### 3.3 Durabilidad — E.060 Cap. 4 (excepción de 0.2)

**Tabla 4.4 — sulfatos** (Art. 4.3, pág. 38):

| Exposición | SO₄ suelo (% peso) | SO₄ agua (ppm) | Cemento | a/c máx | f'c mín |
|---|---|---|---|---|---|
| Insignificante | 0.00 – 0.10 | 0 – 150 | — | — | — |
| Moderada | 0.10 – 0.20 | 150 – 1500 | II, IP(MS), IS(MS), P(MS), I(PM)(MS), I(SM)(MS) | 0.50 | 28 MPa |
| Severa | 0.20 – 2.00 | 1500 – 10000 | **V** | 0.45 | 31 MPa |
| Muy severa | > 2.00 | > 10000 | **V + puzolana** | 0.45 | 31 MPa |

**Cloruros externos** (Art. 4.2 y 4.4, págs. 37 y 39): a/c ≤ **0.40**, f'c ≥ **35 MPa**.

**Concurrencia [N]:** con sulfatos y cloruros simultáneos rige la **a/c más baja y el f'c más alto**.

**Cloruros en concreto endurecido — Tabla 4.5** (% peso del cemento): preesforzado 0.06; armado expuesto a cloruros 0.15; armado seco o protegido 1.00; otras construcciones 0.30.

**Recubrimientos** (Art. 7.7.1, pág. 54):

| Condición | Recubrimiento |
|---|---|
| Vaciado contra el suelo, expuesto permanentemente a él | **70 mm** |
| Expuesto a suelo o intemperie, barras ≥ 3/4" | **50 mm** |
| Expuesto a suelo o intemperie, barras ≤ 5/8" y mallas | **40 mm** |
| Ambientes corrosivos (Art. 7.7.5.1) | Aumentar adecuadamente |

Con NF a 1.4 m y suelos salinos, el Art. 7.7.5.1 es directamente invocable.

### 3.4 Matriz de decisión de material

| Material | Vacíos normativos | Tope de diámetro (catálogo `[A]`, §3.2) | Durabilidad |
|---|---|---|---|
| **Concreto reforzado** | **Ninguno.** n y velocidad máxima en Tablas Nº 09 y Nº 10; carta propia en HDS-5 | ~2.70 m | Tabla 4.4 fija cemento, a/c y f'c según ensayo |
| **TMC galvanizada** | **Uno:** velocidad máxima (`[C]` 4.572 m/s, WSDOT M 23-03.12 Tabla 8-4; *corregido desde* «PPI/FHWA, valor por extraer», `R48-030`) | ~2.10 m | Requiere pH y resistividad; en suelos salinos la galvanización cae fuertemente |
| **HDPE** | **Tres:** velocidad máxima, n de Manning y carta propia en HDS-5 | **~1.50 m** | Inmune a agresividad química. Condicionantes: rigidez, flotación, relleno mínimo 0.30 m |

> **Corregido (`INF-3.3.1`, `INF-3.3.4`, `INF-3.2.4`, `INF-3.2.1`, `INF-5.1.17`, `INF-5.1.9`, T-4, 2026-11-11).** La matriz de arriba era una tabla de argumentos; desde T-4 es un **filtro que el programa aplica** (`M2.matriz_durabilidad` → `M2.materiales_candidatos`), y cuatro de sus celdas cambian:
>
> - **Tope de diámetro:** 2.70 m concreto (último diseño estándar de M 170M), 2.10 m TMC (por la corrugación adoptada), 1.50 m HDPE — ver la nota de §3.2.
> - **Vacíos del TMC:** su velocidad máxima es `[A]` (4.572 m/s, ventana 3.048–4.572), no `[C]`. Y ya **no se descarta por falta de espesor**: lo que separa su diámetro hidráulico del exterior es la profundidad de la corrugación más el espesor de la plancha (13 mm + 2.01 mm con la adopción `'corrugacion_y_espesor_tmc'`), porque el diámetro nominal se mide en la cresta interior (AASHTO M 36 núm. 8.1.1).
> - **Vacíos del HDPE:** el n de Manning deja de serlo (`[C]`, HDS-5 Table B.1, 0.009–0.015); la velocidad máxima sigue `[C]`; la carta de HDS-5 sigue siendo el vacío que era. Su espesor sale del diámetro exterior máximo de la Table A12-11 de AASHTO LRFD, que termina en 48 in: **1350 y 1500 mm no tienen fila** y se detienen por falta de ese dato. «Relleno mínimo 0.30 m» (EG-2013 508.07) **participa y no gobierna**: la cobertura de AASHTO para el termoplástico es 0.61 m bajo pavimento y 0.3048 m sin él.
> - **Durabilidad — entradas.** Seis ensayos **opcionales y sin valor por defecto**, del EMS y del estudio de campo, que entran por `--datos-externos` (sección `globales` para el sitio, `puntos` para una calicata): `sulfatos_suelo_ppm`, `sulfatos_agua_ppm`, `cloruros_ppm`, `pH`, `resistividad_ohm_cm` y `abrasion` (uno de los cuatro niveles de la Tabla 8-4 de WSDOT: `no_abrasivo`, `poco_abrasivo`, `moderadamente_abrasivo`, `severamente_abrasivo`). **Sin ensayos la matriz no actúa** y la memoria imprime «durabilidad: sin ensayos, matriz no aplicada».
> - **Durabilidad — reglas, cada una con su fuente.** pH fuera de 5.0–8.5 o resistividad menor de 1000 ohm-cm → **TMC excluida** (`[C]`, WSDOT §8-5.1 y §8-5.2; `'durabilidad_tmc_umbrales'`). pH menor de 5.8 → la TMC sigue y **exige protección** (`[N]`, EG-2013 507.10, pág. 974: es el único umbral numérico de durabilidad de tubería que la norma peruana escribe). Abrasión severa → **HDPE excluido** (WSDOT §8-3.3); al metal y al concreto, aviso de la protección que la Tabla 8-4 pide. Sulfatos → al concreto se le **exige** el cemento, la a/c y el f'c de la Tabla 4.4 de E.060; nunca se excluye. Cloruros → para el **concreto**, aviso: E.060 4.4.2 define la exposición por el origen del cloruro y no por un umbral en ppm. «Inmune a agresividad química» del HDPE se lee así: ningún ensayo químico lo excluye.
> - **Durabilidad — suelo agresivo para el acero, por analogía (auditoría de T-4).** AASHTO LRFD define el suelo no agresivo para **acero galvanizado enterrado** (Art. 11.10.6.4.2a, pág. 11-89; 11.12.8, pág. 11-134): pH 5 a 10, resistividad ≥ 3000 ohm-cm, cloruros ≤ 100 ppm, sulfatos ≤ 200 ppm. Son criterios de refuerzos de muros y anclajes, no de alcantarillas: se aplican por analogía (`'suelo_agresivo_acero_lrfd'` `[C]`) y, con uno incumplido, la TMC recibe **aviso** —o queda **excluida** si el proyectista declara `'suelo_agresivo_lrfd_sobre_tmc'` `[A]` = `excluye`; el valor adoptado es `aviso`, porque la exclusión se reserva a la fuente que habla de tubería—. Con ese suelo agresivo, o con sulfatos sobre la exposición insignificante de E.060, la TMC lleva además la **exigencia de protección** de EG-2013 507.10 («o que los suelos circundantes presenten sustancias agresivas»: la norma no las cuantifica y esa lectura es del proyecto).
> - **Aviso fijo del Manual para el metal.** Sin ensayo que lo dispare, toda TMC candidata lleva el aviso del núm. 4.1.1.3.7 f) y g): zonas costeras, aguas salinas o ácidas, suelos alcalinos o con turba — el Manual no recomienda alcantarillas metálicas; verificar la condición del sitio.
> - **Suelo de fundación deficiente → marco (§3.1): aviso, no filtro.** Lo lee de la columna `sucs_fundacion`. El Manual no define «mala calidad»; qué grupos SUCS cuentan lo declara `'sucs_fundacion_deficiente'` `[A]`, por defecto `OL`, `OH`, `PT` (los suelos sobre los que el Art. 24 de la E.050 no deja cimentar y manda remover y reemplazar). Un suelo fuera del conjunto **no queda calificado como apto**: la línea remite al Art. 38 de la E.050 (licuación de suelos granulares bajo la napa), que el programa no evalúa.
>
> **El nivel de abrasión no se deduce de la velocidad** —la Tabla 8-4 lo define también por la carga de fondo, y su nota dice que no hace falta que concurran todas las características—: es un dato de campo. V3 sigue comparando la velocidad contra su techo y no sustituye la protección de la solera.

**Argumento de defensibilidad:** el concreto reforzado es el único material cuyos parámetros hidráulicos están íntegramente dentro del marco normativo peruano, y el que admite mayores diámetros. Esto no descarta al HDPE —puede ganar por durabilidad y costo en los puntos de menor caudal—, pero el costo de defensibilidad debe entrar explícito en la matriz.

---

## Fase 4 — Dimensionamiento hidráulico

### 4.1 Manning — lo que exige la norma [N]

Sección circular parcialmente llena:

- A = (D²/8)(θ − sen θ)  ·  P = D·θ/2  ·  R = A/P
- Q = (1/n)·A·R^(2/3)·S^(1/2)

Resolver con **bisección o Brent sobre θ ∈ (0, 2π)**.

**Tabla Nº 09 — Manning** (num. 4.1.1.3.6, pág. 75):

| Material | n mín | n máx | Ancla |
|---|---|---|---|
| Metal corrugado (dren de lluvias) | 0.021 | 0.030 | [N] |
| Concreto, tubo recto | 0.010 | 0.013 | [N] |
| Madera (duelas) | 0.010 | 0.014 | [N] |
| **HDPE (interior liso)** | **0.010** | **0.013** | **[N→]** por analogía al concreto (ver §0.3 y la regla de coherencia de §0.1) |

> **Corregido (`INF-0.4`, auditoría de T-3, 2026-11-13).** Dos cosas que esta tabla no decía. **(1) Los valores del bloque A.2 son una lectura CORREGIDA, no la impresa.** La pág. impresa 75 (PDF 78) imprime la columna de valores del bloque «A.2 NO METÁLICOS» **un renglón más arriba** que sus rótulos —los rótulos de categoría «a. Concreto» y «b. Madera» llevan terna y la última hoja de cada categoría queda en blanco, al revés que en el bloque A.1 de la misma página, que está alineado—; corrido un renglón, cada hoja recibe su terna. Es la errata de imprenta `DIS-MCHHD-T09-A2-DESPLAZADA` del registro normativo, sostenida en esa evidencia **interna de la página** (la tabla se atribuye a Ven Te Chow 1983, que no está en `normas/` y no se usa para sostenerla). El mismo corrimiento se repite en los bloques B.1, B.2 y C, que el cálculo no usa. Leída al pie de la letra, «tubo recto» daría 0.011 – 0.014 y «afinado» 0.013 – 0.017: **más conservadora para capacidad** (n máximo mayor) y menos para la velocidad máxima. **(2) El marco de concreto (Familia C) no toma su n de esta tabla**, que no tiene fila de sección rectangular: lo toma de la fila **«Concrete Boxes / Smooth», 0.012 – 0.015**, de la Tabla B.1 del HDS-5 (pág. impresa B.6), `[C]`, criterio `n_manning_cajon`, con el num. B.3 del HDS-5 (0.012 – 0.022 en un cajón vaciado in situ, según el encofrado) como ventana hacia arriba del n de capacidad; la fila «afinado» de esta tabla, con la lectura corregida (0.011 – 0.014), queda como alternativa por analogía.

**Regla de doble n — adopción [A], no [N]** (criterio `columna_n_manning_concreto`, valor de archivo `doble_n_minimo_maximo`; *corregido el 2026-11-18: decía «Regla [N]», ver la nota siguiente*): **n máximo** para capacidad y tirante (conservador del lado de la inundación); **n mínimo** para velocidad máxima y socavación (conservador del lado de la erosión).

> **Corregido (`VE1-01` D3, `VE2-01` (1), dueño, 2026-11-18).** La línea de arriba rotulaba la doble n «Regla [N]», y ningún numeral la sostiene. El Manual de Hidrología, núm. 4.1.1.3.6 «Diseño hidráulico», pág. impresa 74 (PDF 77), sólo dice «n : Coeficiente de Manning (Ver Tabla Nº 09)», y la Tabla Nº 09, pág. impresa 75 (PDF 78), da para cada fila las columnas MÍNIMO, NORMAL y MÁXIMO sin decir cuál se usa ni para qué. Los **valores** de la tabla siguen siendo [N] (`constantes_normativas.TABLA_09_FILAS`); **qué columna rige cada verificación es adopción del proyecto**. Desde VE-2 esa adopción está escrita donde se hace: para el **tubo de concreto** es el criterio [A] de perfil `columna_n_manning_concreto` —`doble_n_minimo_maximo` de archivo (el MÍNIMO 0.010 para velocidad y el MÁXIMO 0.013 para capacidad: lo que dice la línea de arriba), `columna_normal` (0.011, la columna NORMAL de la misma fila) o `n_unico_hds5` (0.012 para las dos ramas, [C]: «Typical Manning's n values used for designing culverts are n = 0.012 for smooth walled culverts», HDS-5 núm. 3.1.4, pág. impresa 3.8)— (ficha VE2-A); el marco y el HDPE toman su rango de la Table B.1 del HDS-5 (`n_manning_cajon`, `n_manning_hdpe`, [C]) y le aplican la misma doble n. Lo que las fuentes sí dicen es **cómo** se obtiene la velocidad de cada extremo: a tirante normal (HDS-5 núm. 3.3.2, pág. impresa 3.24: «The velocity at normal depth is assumed to be the outlet velocity»; HEC-14 núm. 3.2.2, pág. impresa 3-7), y por eso cada extremo resuelve su propio tirante normal (ficha VE2-B). Mientras esta hoja la rotuló [N] la discrepancia estuvo declarada en el punto de uso —el fundamento `F4.MANNING`, los docstrings de `M3_hidraulica` y `M2_material`, la ficha del criterio— y reportada en las fichas VE1-01 y VE2-01; con esta corrección esas declaraciones se retiran.

> **Corregido (`EXT-M-01`, `PC-24`, EXT-0).** Esta sección presentaba la
> ecuación de Manning como **la** que produce el tirante y la velocidad que V1 y
> V2 comparan, y eso sólo es cierto cuando el barril fluye **parcialmente lleno
> en régimen uniforme**: bajo control de entrada, o bajo control de salida con
> salida libre y barril que no llena. Con TW ahogante —o con carga a la entrada
> superior a D y salida sumergida— el barril va lleno: el tirante es D y la
> velocidad Q/A_llena. Bajo control de salida con salida libre la velocidad **a
> la salida** es la del tirante crítico (HDS-5 num. 3.1.6, pág. impresa 3.18,
> PDF 100). **El tirante y la velocidad que se comparan salen del régimen del
> barril, no del uniforme**; Manning sigue siendo la herramienta del régimen
> parcialmente lleno y del control de entrada. Bajo control de salida con el
> barril parcialmente lleno, el tirante y la velocidad dentro del conducto no
> se conocen sin el perfil de la lámina de agua (§4.3): ahí V1 y V2 quedaban
> **pendientes**, no aprobadas con el tirante normal, y no se inventa un
> criterio de llenado para cerrarlas. **Corregido en E-A (2026-09-21):** el
> perfil existe (`M4.perfil_lamina`, paso 4.3c/4.3d de la memoria) y V1 y V2
> se evalúan sobre él: V1 con el **tirante máximo** del barril (`y_max`, D si
> hay tramo lleno) y V2 con la **velocidad mínima**, Q/A(y_max), las dos con
> n_max —más tirante y menos velocidad, el lado conservador de las dos—. La
> consecuencia medida en el corredor de referencia: B-01 con el TW ampliado
> de 1.00 m **no cierra en ningún diámetro** —la curva S1 arranca en el TW y
> deja V_min entre 0.06 y 0.11 m/s < 0.25— y termina en «no factible» con el
> motivo de V2, donde antes salía «dimensionado» con V1/V2 diferidas.
>
> Y las dos verificaciones no son [N] de una pieza. **El deber de verificar es
> [N]**: el Manual manda «verificar que la velocidad mínima del flujo dentro
> del conducto no produzca sedimentación» (num. 4.1.1.3.6, el párrafo arranca
> en la pág. impresa 76 y la cifra está en la 77; PDF 79-80) y tomar en cuenta
> el borde libre (num. 4.1.1.3.7 b), pág. impresa 79, PDF 82). Pero **el valor
> aplicado como umbral duro es [A]**, porque las dos cifras llegan con «se
> recomienda»: «recomendándose que la velocidad mínima sea igual a 0.25 m/s»
> (pág. 77) y «Se recomienda que el diseño hidráulico considere como mínimo el
> 25 % de la altura, diámetro o flecha de la estructura» (pág. 79). Aplicar una
> recomendación como rechazo es una adopción del proyectista y, como tal,
> lleva sensibilidad. La tabla de la Fase 5 lo recoge fila por fila.
> Precedentes: `NOR-HID-10` y `NOR-MEM-01` ya habían medido que las dos frases
> son del mismo tipo y que el matiz «recomienda, no prohíbe» tenía que
> imprimirse; aquí el matiz llega a la etiqueta. El código (`M5`) todavía lo
> lleva como [N] en `constantes_normativas` (`Y_SOBRE_D_MAX`, `V_MIN`).
> **EXT-3 (2026-09-20) NO lo cambió**, y esta frase decía que lo cambiaría:
> el reetiquetado toca 56 usos en 13 archivos, la tabla de criterios, el
> nivel medido y los manifiestos, y no cabía en la sesión que movía el
> régimen. Queda para una sesión propia, **EXT-3c**, con ficha `EXT-3-01` en
> `docs/decisiones_diferidas.md`. Mientras no exista, **esta hoja está
> corregida en la etiqueta y el código no**: la memoria imprime el matiz
> («recomienda») pero el valor sigue rotulado [N]. Lo que EXT-3 sí cambió del
> régimen —el tirante y la velocidad que V1/V2 comparan— está en el código.
>
> **Corregido (`PC-24`, cierre C05, 2026-09-22).** El párrafo anterior ya no
> describe el código: la adopción vive en `criterios_adoptados.py` como dos
> criterios [A] de perfil con el valor recomendado por defecto,
> `'borde_libre_y_sobre_d_max'` (0.75) y `'velocidad_minima_autolimpieza_m_s'`
> (0.25 m/s), que sólo se pueden endurecer (M5 rechaza un y/D máximo mayor o
> un piso menor); las cifras siguen [N] en `constantes_normativas` porque las
> escribe el Manual, y V1/V2 declaran `criterio_aplicado`. La ficha
> `EXT-3-01` quedó cerrada (C05-01).

#### 4.1.1 Por qué el n de HDPE es un rango y no 0.012 — **corrección**

Adoptar un **valor puntual** de n = 0.012 para HDPE rompe la regla de los dos valores: con un solo número, la verificación de capacidad y la de velocidad usan la misma rugosidad y **una de las dos deja de ser conservadora**. Concretamente, con n = 0.012 la velocidad calculada resulta menor que con n = 0.010, lo que subestima el riesgo de erosión y el d₅₀ de la protección de salida.

Si la analogía al concreto es el fundamento, hay que tomar **el rango completo del concreto** (0.010–0.013), no su valor medio. Así el HDPE se somete a la misma arquitectura de doble n que el resto de materiales.

> **Corregido (`INF-3.2.1`, T-4, 2026-11-11).** La analogía dejó de ser el fundamento. La Table B.1 de HDS-5 (3.ª ed., pág. B.6) da el n del polietileno corrugado de interior liso: **0.009 a 0.015**. El criterio `'n_manning_hdpe'` es `[C]`, su valor se deriva de esa fila del registro y la regla de doble n se conserva: capacidad con 0.015, velocidad contra el techo con 0.009. El rango es más ancho que el del concreto en los dos sentidos. La fila «HDPE (interior liso)» de la tabla de arriba se lee con estos dos números.

**Condición de validez:** la analogía solo aplica a HDPE de **interior liso**. El HDPE de interior corrugado tiene n del orden de 0.018–0.025 y la analogía sería gruesamente insegura. Especificar el tipo de producto en la memoria.

### 4.2 Control de entrada — HDS-5 [C]

**Fuente a citar:** FHWA, *Hydraulic Design of Highway Culverts*, 3ª edición, abril 2012, Apéndice A, Tabla A.1, pág. A.8.

**Caudal adimensional:**

$$q^* = \frac{K_u\,Q}{A\,D^{0.5}}, \qquad K_u = 1.811 \ \text{(SI)}$$

**Régimen no sumergido (q\* ≤ 3.5), Forma 1 — ec. (A.1):**

$$\frac{HW_i}{D} = \frac{H_c}{D} + K\,(q^*)^{M} + K_s\,S$$

**Régimen no sumergido (q\* ≤ 3.5), Forma 2 — ec. (A.2):**

$$\frac{HW_i}{D} = K\,(q^*)^{M}$$

> **Corregido (`DIS-HR-FORMAS-HDS5`, D9).** Hasta esta corrección, esta sección escribía **una** sola ecuación de control de entrada no sumergido —la (A.1), rotulada «Forma 1»— y nunca decía que existiera otra: medido sobre el documento entero, «Forma» aparecía tres veces y las tres eran «Forma 1». El HDS-5 tiene **dos**, y lo dice en el num. A.2.1 (pág. impresa A.1 / PDF 190, verificado en D9 contra el PDF): «The unsubmerged equation has two forms. Form (1) is based on the specific head at critical depth, adjusted with correction factors. Form (2) is an exponential equation similar to a weir equation. Form (1) is preferable from a theoretical standpoint, but Form (2) is easier to apply and is the only documented form of equation for some of the inlet control equations.» La Forma 2 es la ec. (A.2), pág. impresa A.2 / PDF 191 (cita `HDS5_3ED.A.2`, verificada): `HW_i/D = K·(q*)^M` **y nada más** — **sin `H_c/D` y sin `K_s·S`**; el contraste está en la misma página, porque la ec. (A.3) sumergida sí lleva `+ Y + K_s·S`. **Cuál de las dos aplica no lo elige el proyectista: lo fija la carta.** La Tabla A.1 trae una columna **«Equation Form»** con valores 1 y 2, **fila por fila** (transcrita en el registro como la columna `equation_form` de `T_HDS5_A1`; sus 18 filas —las tres circulares desde C0, las quince del cajón desde C2— se leyeron contra la tabla del PDF 197 y se releyeron en I3 y en D9). Las tres configuraciones circulares que esta sección tabula abajo —filas de las Cartas 1 y 2— son **todas Forma 1**, y por eso la omisión no se notaba en las Familias A y B. Del cajón rectangular de concreto **sólo la Carta 8 es Forma 1**; las Cartas **9, 10, 11 y 12 son Forma 2**. Lo que el num. A.3 sí prohíbe (`HDS5_3ED.A.3#FORMAS`, pág. impresa A.2 / PDF 191: «coefficients for rectangular (box) shapes should not be used for nonrectangular (circular, arch, pipe-arch, etc.) shapes and vice-versa») es cruzar coeficientes entre **geometrías**, no entre formas: la misma geometría vive en las dos formas —«Rect. Box Concrete» es Forma 1 en la Carta 8 y Forma 2 en las Cartas 9 a 11— y la regla que separa las formas es la columna, no ese numeral. `K_s` sigue entrando bajo las dos formas por la rama **sumergida**, ec. (A.3), que es común a ambas. El código bifurca por forma desde C3 (`modelos.ConstantesHDS5.forma`, `M4._hw_sobre_D_no_sumergido`) y la memoria imprime qué forma usó y por qué (`F4.FORMA_HDS5`); lo que estaba mal era esta hoja, y la discrepancia que lo decía queda resuelta con esta nota.

**Régimen sumergido (q\* ≥ 4.0) — ec. (A.3), común a las dos formas:**

$$\frac{HW_i}{D} = c\,(q^*)^{2} + Y + K_s\,S$$

**Transición (3.5 < q\* < 4.0):** interpolar linealmente **entre el valor de la rama no sumergida en q\* = 3.5 y el de la sumergida en q\* = 4.0** (no entre las dos ramas evaluadas en el q\* real: dentro de la ventana ninguna de las dos vale).

> *Corregido (`DIS-HR-FORMAS-HDS5`, D9): esta línea decía «la forma no sumergida» y «las dos formas» para nombrar las dos **ramas** —no sumergida y sumergida—, que colisiona con el término «Equation Form» de la Tabla A.1 del HDS-5. En esta hoja «Forma» queda reservado a la Forma 1 / Forma 2 de la ecuación no sumergida, y las ramas se llaman ramas. Bajo Forma 2 el extremo inferior de la recta sale de la ec. (A.2), sin `K_s·S`, y el superior de la (A.3), con él.*

> **La recta NO es el método del HDS-5, y esta línea la presentaba como si lo fuera** (`MAT-O10`). El HDS-5 empalma las dos ramas con una **curva tangente** ajustada sobre sus datos de laboratorio, **de la que no publica ecuación cerrada**. Quien prescribe la recta es esta hoja de ruta, no la fuente. Es una **simplificación adoptada** `[C]`, declarada en `criterios_adoptados` como `metodo_transicion_hds5` e invocada solo al entrar en la rama, de modo que la memoria la declara únicamente si algún punto del corredor cae de verdad en la transición. El error está acotado —la recta coincide con cada rama en su borde de validez— y acotado no es lo mismo que normativo.

> **Corregido (`EXT-M-04`, `PC-19`, EXT-0).** «El valor de la rama no sumergida
> en q\* = 3.5» era ambiguo, y el código lo resolvió mal: evaluaba la ec. (A.1)
> en q\* = 3.5 **con el H_c del caudal real** —el del q\* que cae en la
> transición—, cuando la rama no sumergida en q\* = 3.5 es la del **caudal que
> corresponde a q\* = 3.5**, `Q_lo = 3.5·A_llena·√D / K_u`, y por tanto con el
> **H_c de ese caudal**, `H_c(Q_lo)`. Con el H_c del caudal real el extremo
> inferior de la recta se mueve con q\*, y lo que la memoria imprime como
> «recta» es una curva (incrementos de 20.8 a 5.6 mm por paso de q\* en el caso
> medido). El error es **conservador** (+1.9 % de HW en CP-5: 1.129037883
> frente a 1.107921425 m, la media exacta de los dos extremos; +38.4 mm en el
> marco) y sólo afecta a la **Forma 1**, porque la ec. (A.2) de la Forma 2 no
> lleva H_c. Un test fijaba el extremo móvil con `rel=1e-12`
> (`test_la_interpolacion_reproduce_la_recta_entre_los_dos_extremos`): un
> oráculo con la misma lectura que el código, no una aceptación. Se corrige en
> EXT-2; hasta entonces, **hoja corregida y código no**, del lado conservador.

**K_s** = −0.5 para embocaduras no en inglete; **+0.7** para inglete. *(No figura en la Tabla A.1: proviene de la formulación de las ecuaciones. No omitirlo.)*

> **El término K_s·S no tiene tope, y una carga negativa no existe** (`MAT-D10`). Con K_s = −0.5, una pendiente grande y un caudal chico llevan las dos ramas a devolver **HW_i/D negativo** —una lámina de agua por debajo del fondo del conducto—. El umbral del signo, **para la Forma 1**, es `S > 2·(H_c/D + K·(q*)^M)`: con D = 0.90 m, Q = 0.05 m³/s y la carta de concreto vale `S > 0.3770624`, y hasta la corrección el diseño se **aceptaba entero** con HW = −0.010 m, o sea con V4 y el tamizado de 7.A evaluados 0.18 m del lado no conservador.
>
> *Corregido (`DIS-HR-FORMAS-HDS5`, D9): esta nota decía «las dos formas» por las dos **ramas**, y el umbral que escribe vale sólo bajo la **Forma 1**, que es la única que lleva `K_s·S` en la rama no sumergida. Bajo Forma 2 ese término **no existe** en la ec. (A.2), de modo que la rama no sumergida no puede hacerse negativa por pendiente; `K_s` entra entonces sólo por la rama sumergida, ec. (A.3), común a las dos formas, y por el extremo superior de la recta de transición (cita `HDS5_3ED.A.2`).*
>
> `M4.control_entrada()` **rechaza** ese resultado con `DisenoNoFactibleError`. Es un rechazo, no un piso: adoptar una carga en su lugar —la lectura física sería HW ≈ H_c— exige un valor que **ni esta hoja ni el HDS-5 fijan**, y ponerlo aquí sería rellenar un vacío en silencio. Y no es `DatoInvalidoError`: una S de 0.40 m/m es del tipo correcto, cae dentro de `dominios.S_CAUCE_MAX` y no contradice a nadie —no hay dato que el revisor tenga que corregir—; lo que no cierra es el **método** sobre esa combinación de Q, D y S.
>
> *Corregido (`PF-1`, PC-03, 2026-09-21): el párrafo anterior describía la conducta del software hasta PF-1 y ya no es la que hay. El rechazo era **definitivo y mudo** —descartaba el material entero y el bloqueo viajaba sin criterio, invisible en el tablero de pendientes—, y la regla de la constitución para un vacío que ni esta hoja ni la fuente fijan no es descartar: es la entrada con valor vacío, etiqueta [A] y la excepción que detiene el cálculo hasta que el proyectista declare. Desde PF-1 ese vacío es el criterio [A] de perfil `hw_entrada_fuera_de_rango` (`M4._resolver_hw_fuera_de_rango`): sin declarar, `CriterioPendienteError` con el par (Q, S) y el S* de la carta; declarado «energia_critica», HW = H_c —la energía específica crítica que el paso 4.2.1 ya resolvió— con el piso impreso en la memoria junto al HW/D que la ecuación devolvió; declarado «descartar», la conducta que este párrafo describía. El piso **acota el signo y no impone H_c como mínimo**: por debajo de S* la ecuación sigue entregando su carga, aunque sea menor que H_c, y por eso la carga salta en S*; la ficha del criterio lo declara. Sigue sin ponerse un piso en el código: lo que cambia es que ahora hay un sitio donde declararlo. El resto de esta nota —el umbral, lo que cierra y lo que queda abierto— no cambia.*
>
> *Corregido (`INF-0.5`, T-2, 2026-11-11): el criterio `hw_entrada_fuera_de_rango` ya no está vacío en el archivo: vale **`energia_critica`**, con etiqueta **[A]** y «descartar» en su ventana. La cadena T pedía etiquetarlo [C] citando una «nota de Ks·S de la Tabla A.1»; **esa nota no existe** —verificado contra la página (Tabla A.1, PDF 197: su única nota es bibliográfica)— y la fuente **no prescribe piso alguno**, de modo que la etiqueta sigue siendo [A]. Lo que la fuente sí dice, y sostiene la elección: «Form (1) is based on the specific head at critical depth, adjusted with correction factors.» (A.2.1, pág. impresa A.1 / PDF 190, cita `HDS5_3ED.A.2.1#FORMA_1`) y «the slope effect is small» (A.3, pág. impresa A.2 / PDF 191, cita `HDS5_3ED.A.3#PENDIENTE_2`). H_c es la base de la que la ecuación parte y un número que el paso 4.2.1 ya tiene. **No es una cota conservadora de la carga**: omite el término K·(q*)^M y queda por debajo de lo que la misma ecuación da con S = 0; sólo acota frente a la carga nula o negativa que la ecuación entregaba. Y con la pendiente del conducto limitada a 0.10 por V10 es prácticamente inalcanzable: con el tubo de 0.90 m la ecuación sólo deja de entregar carga por debajo de 0.10 con caudales menores de 0.005 m³/s. Ninguna corrida de la línea base cae fuera de rango, así que ningún número se movió.*
>
> *Corregido (`INF-5.1.6`, T-2, 2026-11-11): **S = 0 se admite** en `M3.resolver_manning`, `M4.control_entrada`, `M4.control_salida` y `M4.perfil_lamina`; la guardia (forma MAT-D13, `not S >= 0`) rechaza sólo la pendiente negativa y el NaN. Fuente: HDS-5 num. 3.3.4 «Culverts with Horizontal or Adverse Slopes», pág. impresa 3.25 / PDF 107, citas `HDS5_3ED.3.3.4#HORIZONTAL`, `#KS` y `#H_SIN_AJUSTE`. Con S = 0: (1) Manning no tiene tirante normal y M3 lo dice con `modelos.SinTiranteNormal` —ni excepción ni `None`—; (2) el término `K_s·S` vale cero —el «+0.01» que el numeral manda sumar al HW/D del nomograma es 0.5 × 0.02, la corrección que el nomograma lleva restada por haberse trazado al 2 %; el código resuelve la ecuación con la S real y no suma nada—; (3) la pérdida H del control de salida es la misma y la caída S·L desaparece; (4) el perfil de la lámina se integra con el mismo paso directo y se rotula **H2** (`TipoDePerfil.H2`; la fuente nombra los perfiles horizontales en 3.5.1, pág. impresa 3.37 / PDF 119); (5) V1 y V2 se juzgan sobre el perfil, y V3 y el d50 sobre la velocidad de salida. **Lo que la fuente admite y el proyecto no:** el mismo numeral aplica sus procedimientos a la pendiente **adversa**, que describe como asentamiento de la entrada («Adverse slopes can occur when entrances settle more than outlet»); este proyecto no diseña con ella y S < 0 sigue siendo dato inválido. `S_cauce = 0` tampoco se admite en el CSV: quien quiera el barril horizontal lo declara por `S_conducto` (ficha `T2-01` de `docs/decisiones_diferidas.md`, que registra además la discontinuidad con la convención de PC-06 para S pequeña y positiva).*
>
> **Cuánto cierra este rechazo, con números.** Cierra el signo y poco más. Con `S = 0.37706` el diseño se sigue aceptando con HW = +10⁻⁶ m, y V4 y 7.A quedan evaluados **0.1695 m** del lado no conservador —el 94 % del error—: de los 0.1798 m que el hallazgo denuncia, el rechazo retira 0.0103, el **5.7 %**. En el corredor de este expediente (S_cauce = 0.006–0.008) no se dispara nunca: en D = 0.90 hace falta `S > 0.27` y además Q = 0.025 m³/s. Acotar el rango de validez **entero** de la corrección exige una pendiente máxima que ni esta hoja ni el manual escriben, y ponerla sería inventarla: **queda abierto**.

| Configuración | K | M | c | Y | K_s |
|---|---|---|---|---|---|
| Circular Concrete — Square edge w/headwall | 0.0098 | 2.00 | 0.0398 | 0.67 | −0.5 |
| Circular CMP — con cabezal | 0.0078 | 2.00 | 0.0379 | 0.69 | −0.5 |
| Circular CMP — mitered to slope | 0.0210 | 1.33 | 0.0463 | 0.75 | +0.7 |

> **Corregido (`DIS-HR-FORMAS-HDS5`, D9).** Esta tabla presentaba `K, M, c, Y` como si **una sola** ecuación las consumiera. **`K` y `M` están ajustadas cada una a SU forma**: son dos regresiones distintas sobre dos conjuntos de ensayos, y la Tabla A.1 lo hace visible en la columna «Equation Form» de cada fila (de las 18 filas transcritas en `T_HDS5_A1`, las doce de Forma 2 del cajón llevan M = 0.667 y las seis de Forma 1 traen M = 2.00, 1.33, 1.0 o 0.75; la Tabla A.1 entera, con sus 36 filas, trae más valores en cada forma). Las tres filas de arriba son Forma 1 y con ellas la (A.1) es la ecuación correcta. Quien implemente el cajón leyendo sólo esta hoja copiará la (A.1) y le cambiará las constantes por las de una carta de Forma 2, y el HW le saldrá **MAYOR que el real**: la (A.1) arrastra dos términos que la (A.2) no tiene, `H_c/D` y `K_s·S`, y el que domina es el primero, por dos órdenes de magnitud. Medido en la auditoría de I3 sobre el marco de la línea base de la Familia C (2.00 × 1.50 m, Q = 6 m³/s, S = 0.004, Carta 10 escala 1): **3.047 m frente a 1.592 m reales, +91 %** — sobrediseño y falsos no-factibles, con sus deltas de rasante inventados. Para que la dirección se invirtiera haría falta `S > 2·H_c/D`, fuera incluso de `dominios.S_CAUCE_MAX`. **Ojo con la dirección**: la fila D-9 de `docs/ruta_familia_c.md` decía desde C2 «el HW sale menor, lado no conservador», mirando el término `K_s·S` sin mirar el `H_c/D` que la copia arrastra; la auditoría adversarial de I3 lo refutó con ese número, y la dirección corregida vive en `DIS-HR-FORMAS-HDS5.efecto_si_se_sigue_la_otra` y en `F4.FORMA_HDS5`. El error no falla ruidosamente: el resultado es positivo y plausible, y ninguna guardia de signo lo ve.

> **Corregido (`INF-3.2.2`, T-2, 2026-11-11).** La cadena T pedía transcribir las filas de la Tabla A.1 «para aleros (cajón y tubo, socket/bevel)». Verificado contra la página (HDS-5 3.ª ed., Tabla A.1, PDF 197): **la tabla no tiene filas de tubo circular con aleros** —los aleros («wingwall flares») sólo existen en las cartas de cajón (8, 9, 11, 12, 13)—. Lo que se transcribió, fila a fila contra la página, son las ocho que faltaban de las cartas en uso: Carta 1 esc. 2 y 3 (concreto, espiga «groove end» con cabezal y saliente), Carta 2 esc. 3 (CMP saliente), Carta 3 esc. A y B (anillos biselados de 45° y 33.7°) y Carta 13 esc. 1 a 3 (cajón con bisel superior y aletas desplazadas de 45°, 33.7° y 18.4°). `T_HDS5_A1` tiene ahora 26 filas de las 36 de la tabla (las diez que quedan fuera son las de entradas mejoradas «tapered», que el proyecto no diseña); la Tabla C.2 (`T_HDS5_C2`, pág. impresa C.6 / PDF 216) ya estaba transcrita entera, con sus 22 filas. **La embocadura adoptada no cambia** —la línea de abajo sigue valiendo—: las filas nuevas son elegibles para quien declare otra, y ninguna corrida de la línea base las usa.

**Configuración adoptada por diseño:** tubo a ras del muro (*square edge w/headwall*), coherente con el detalle de cabezal de la Fase 9.

#### 4.2.1 Corrección a la v6 sobre la organización de la Tabla A.1

En la v6 escribí que la Tabla A.1 *"organiza sus entradas por geometría de embocadura, no por material"*. **Eso fue una sobreafirmación mía y conviene corregirla**, porque es citable y es falsa tal como estaba redactada.

La Tabla A.1 se organiza en **cartas por forma y material** (*Circular Concrete*, *Circular CMP*, etc.) y, **dentro de cada carta**, por configuración de borde. Prueba de ello es que la misma configuración *square edge w/headwall* tiene constantes distintas en concreto (K = 0.0098) y en metal corrugado (K = 0.0078).

**Lo que sigue siendo cierto, y es lo que sostiene la adopción para HDPE:** esas diferencias entre materiales responden al **perfil de la pared en la boca** —una pared corrugada contrae el flujo de entrada distinto a una pared lisa—, **no a la fricción del barril a lo largo del conducto**, que interviene únicamente en el control de salida.

**Justificación correcta para el HDPE:** se adopta la carta *Circular Concrete, square edge w/headwall* porque el HDPE de **interior liso** con extremo cortado a ras del muro presenta, en la boca, una pared lisa y un borde cuadrado — es decir, la misma condición de entrada que el concreto, y no la del metal corrugado. Etiqueta **[C]**.

**Requisito de programación:** la Forma 1 necesita **H_c** (H_c = y_c + V_c²/2g). El tirante crítico en sección circular no tiene solución cerrada: se resuelve

$$\frac{Q^{2}\,T}{g\,A^{3}} = 1$$

con un segundo Brent sobre θ. **M4 requiere dos solvers, no uno.**

> **Corregido (`DIS-HR-FORMAS-HDS5`, D9).** Este requisito traía sólo la mitad de la Forma 1. La otra mitad: **la Forma 2 NO usa `H_c` en control de entrada** — la ec. (A.2) no lo lleva (cita `HDS5_3ED.A.2`, pág. impresa A.2 / PDF 191). El tirante crítico se resuelve igual bajo las dos formas, pero cuando gobierna la Forma 2 lo necesita **únicamente `h_o` del control de salida** (§4.3, `h_o = max(TW, (y_c + D)/2)`), y sólo para eso. Un M4 que exigiera `H_c` para el control de entrada de una carta de Forma 2 estaría calculando un término que la ecuación no tiene; el que lo pusiera en la (A.2) reproduciría el error de dirección de la nota de §4.2.

### 4.3 Control de salida [C]

$$HW = H + h_o - S\,L$$

$$H = \left(1 + k_e + \frac{19.63\,n^{2}L}{R^{4/3}}\right)\frac{V^{2}}{2g} \qquad \text{(SI)}$$

$$h_o = \max\left(TW,\ \frac{y_c + D}{2}\right)$$

> **h_o tiene numeral, y tiene una condición de uso que esta hoja no recogía** (`NOR-HDS-05`). La fórmula está en **HDS-5 3.ª ed., num. 3.3.3 «Outlet Control», pág. impresa 3.24** (el manifiesto marcaba la fila «⚠ sin numeral»), y allí mismo viene acotada:
>
> «Approximate hydraulic gradeline ho = (dc + D)/2 **can only be used if the barrel flows full for most of its length. It should not be used if the inlet is not submerged.**» (viñeta de la lista «The manual method has the assumptions:») · «If outlet control governs and the headwater depth (referenced to the inlet invert) is **less than 1.2D**, it is possible that the barrel flows partly full though its entire length. In this case, **caution should be used** in applying the approximate method of setting the downstream elevation based on the greater of tailwater or (dc + D)/2. If a more accurate headwater is necessary, backwater calculations (Section 3.5) should be used to check the result from the approximate method. If the headwater depth falls below **0.75D**, the approximate method should not be used.» (párrafo de prosa que sigue a esa lista) — son **tres** condiciones, no dos.
>
> **Corregido (`EXT-M-02`, `PC-25`, EXT-0).** La segunda cita estaba **elidida
> sin marcar**: entre «…(dc + D)/2.» y «If the headwater depth falls below
> 0.75D…» la fuente escribe «If a more accurate headwater is necessary,
> backwater calculations (Section 3.5) should be used to check the result from
> the approximate method.» (pág. impresa 3.24, PDF 106, verificada). Es la
> oración que dice **qué hacer** en la banda de cautela, y la elisión se
> repetía en `constantes_normativas.H_O_CONDICION_TEXTO` (corregida en la misma
> sesión; el registro, `HDS5_3ED.3.3.3#HO_1_2D`, ya la traía entera).
>
> La forma con el **máximo** —que es la que implementa `M4.control_salida`— la 3.ª ed. no la numera: la escribe en prosa («the greater of tailwater or (dc + D)/2»). Impresa como igualdad está en la edición de 1985 que también vive en `normas/`: «ho = TW or (dc + D)/2 whichever is larger.»
>
> **De las tres condiciones, el proyecto EVALÚA dos y declara la tercera.** Las dos evaluables son los límites sobre HW/D, que son una comparación entre dos números que `control_salida()` ya tiene: cuando el control de salida **gobierna** un punto y su HW/D cae bajo 1.2 o bajo 0.75, la memoria **de ese punto** lo dice junto al HW (`ResultadoHidraulico.h_o_fuera_de_rango`), no como advertencia general. Un aviso que no señala el punto afectado es el «nadie se entera» que el hallazgo denuncia. Los dos números son `[N]`: los escribe la fuente (`H_O_HW_SOBRE_D_MIN`, `H_O_HW_SOBRE_D_CAUTELA`) — y el 0.75 **no es** el 0.75 del borde libre de V1: aquél es del Manual MTC sobre el *tirante*, éste del HDS-5 sobre la *carga a la entrada*.
>
> La tercera —que el barril fluya lleno en la mayor parte de su longitud— **no se evalúa**, y ahí sí: exige un perfil de la lámina de agua a lo largo del conducto que este script no calcula. El criterio `geometria_control_salida = "seccion_llena"` **presupone lo mismo** que habría que verificar, de modo que esa premisa entra dos veces por dos puertas y no se comprueba por ninguna. Queda declarada en su `verificacion_pendiente`. Lo que la cerraría es el **procedimiento de barril parcialmente lleno del Cap. III**.
>
> **Circularidad que conviene ver:** el HW con que se evalúan los dos límites lo produce la propia aproximación, de modo que un h_o sobreestimado puede hacer que el control de salida gobierne un punto donde no gobernaría. El aviso se emite igual; deshacerla exige el procedimiento completo.
>
> **Decisión sobre HW/D < 0.75 bajo control de salida (`EXT-M-02`, `PC-27`,
> EXT-0; reabre `NOR-HDS-05`).** Hasta aquí esta hoja decía «el aviso se emite
> igual», y el código acepta el punto como dimensionado con
> `h_o_fuera_de_rango=True` mientras el `PasoDeMemoria` del mismo punto imprime
> NO_CUMPLE: memoria y pipeline dicen cosas distintas, que es lo que `SIS-A-07`
> prohíbe. **No es un aviso.** Cuando el control de salida gobierna y HW/D cae
> bajo 0.75 el método aproximado **no está definido** para ese punto —«should
> not be used»— y el HW que se publica no es un resultado sino un número fuera
> del dominio del método. **Tampoco es una `Verificacion(cumple=False)`**: subir
> de diámetro sólo baja HW/D (medido 0.589 → 0.526), y convertirlo en
> incumplimiento haría recorrer el catálogo hasta `DisenoNoFactibleError` por
> una condición que ningún diámetro puede cumplir. **Es un «método no
> evaluable»**, y viaja por la vía `Bloqueo`: **diferible a nivel de perfil** —el
> punto sale como dimensionado con HW no evaluable y el motivo «método no
> evaluable (HDS-5 3.24, Sección 3.5)» impreso junto al HW— **y no diferible a
> nivel de expediente**, donde el punto no cierra hasta que exista el cálculo de
> remanso (Sección 3.5) que la propia fuente manda usar. En la banda
> 0.75 ≤ HW/D < 1.2 el método sí se usa, con cautela, y el remanso es la
> comprobación que la fuente pide «if a more accurate headwater is necessary»;
> a nivel de expediente lo es. **Implementado en EXT-3 (2026-09-20)**:
> `modelos.MetodoNoEvaluableError` (sexta de la taxonomía) viaja como
> `Bloqueo` con `TipoDeBloqueo.METODO_NO_EVALUABLE`; la compuerta es
> `cli._compuerta_metodo_h_o`, que lee el MISMO campo que juzga el paso F4.HO
> (`ResultadoHidraulico.h_o_fuera_de_rango`, ahora con veredicto DIFERIDO y
> no NO_CUMPLE), diferible sólo a nivel de perfil. El punto B-01 del corredor
> de referencia sale como dimensionado **con** el bloqueo diferido y el motivo
> impreso junto al HW. El perfil por paso directo, que deshace la
> circularidad, sigue siendo la sesión EXT-3b / E-A.

> **Hecho en E-A (2026-09-21; cierra `NOR-HDS-05` entera).** El perfil de la
> lámina de agua se calcula por **paso directo** desde la salida hacia la
> entrada (`M4.perfil_lamina`, pasos 4.3c y 4.3d de la memoria), tal como la
> pág. impresa 3.12 del HDS-5 (PDF 94) lo escribe: la frontera aguas abajo es
> «critical depth at the culvert outlet or … the tailwater depth, whichever
> is higher», acotada a D; donde la lámina está sobre la clave rige «a
> straight, full flow hydraulic grade line» con la pendiente de fricción de
> la **Ec. 3.7** (S_f = K_u·n²·V²/(R^{4/3}·2g), el mismo término de fricción
> de H); y en la entrada «the inlet losses and the velocity head are added
> to the elevation of the hydraulic grade line» (HW = y_entrada +
> (1 + k_e)·V²/2g). Se integra sobre el parámetro propio de la sección
> (regla vinculante #12 de la Familia C) y los perfiles se rotulan como en la
> Sección 3.5.1 (M1, M2, S1, uniforme, llena). **De las tres condiciones de
> uso de h_o se evalúan las tres**: los dos límites sobre HW/D en el paso 4.3
> y la primera —«flows full for most of its length»— **medida** en el 4.3c
> como fracción de longitud a sección llena, leyendo «most» como más de la
> mitad (`'fraccion_llena_mayor_parte'` [A], 0.5 con sensibilidad 0.5–0.9;
> la lectura, con lo que juega en contra, en `citas.INTERPRETACION_MAYOR_PARTE`).
> **Bajo HW/D < 0.75 la aproximación no se usa**: el HW del punto es el del
> remanso (pág. 3.12: «For lower headwaters, backwater calculations are
> required»), y si el remanso **no alcanza la entrada** —la S1 corta el
> tirante crítico antes, o tiene longitud cero en un barril supercrítico con
> TW ≤ y_c— el control de salida no impone carga y **gobierna la entrada**:
> es la circularidad deshecha (el caso (b) del dictamen, Q = 0.3, S = 0.005,
> TW = 0, es un barril supercrítico —y_n = 0.2965 < y_c = 0.3157— que la
> aproximación clasificaba como control de salida con HW/D = 0.589). El
> bloqueo «método no evaluable» deja de producirse y queda como guardia de un
> resultado sin perfil. En la banda 0.75 ≤ HW/D < 1.2 la aproximación sigue
> siendo el método y el remanso es la comprobación que la fuente pide
> («should be used to check the result»): **si la comprobación pide más
> carga, manda ella** (`PerfilLamina.comprobacion_manda`; medido en E-A, en
> 165 de 228 combinaciones de la banda el remanso supera a la aproximación,
> hasta +5 %), porque del lado de la inundación no se publica la carga menor
> teniendo la mayor. Por encima de 1.2 la aproximación, con el remanso
> impreso. Y la asíntota de la lámina es la de su propia ley de fricción
> —la Ec. 3.7 con 19.63, un 0.05 % por encima del y_n de Manning con k = 1—,
> impresa como y_n' junto a y_n en el paso 4.3c (ficha EA-07).
>
> **Discrepancia dentro de la fuente, declarada.** La viñeta de la pág. 3.24
> dice que la aproximación «can only be used if the barrel flows full for
> most of its length»; la prosa de la pág. 3.12 dice que da «adequate
> results» hasta HW = 0.75D aun con el barril «partly full over its entire
> length». Esta hoja aplica la regla **cuantificada** de la 3.12 y **mide** la
> de la 3.24: cuando la aproximación se usa (HW/D ≥ 0.75) y el barril no va
> lleno en la mayor parte, el paso 4.3c lo dice con **NO CUMPLE sobre esa
> condición**, con la cita de la 3.12 que ampara el HW y el remanso al lado;
> el punto **no se rechaza** por ello, porque lo que no se cumple es la
> condición ideal de un método cuya validez la propia fuente extiende, no una
> exigencia sobre el diseño. Los dorados del perfil son límites de la propia
> fórmula —flujo lleno de punta a punta y flujo uniforme— y el balance de
> energía estación a estación; ninguna corrida HY-8 se fabrica (conflicto
> #7). Lo que el perfil **no** hace queda en `docs/decisiones_diferidas.md`
> (Parte XXVIII): no sitúa el resalto por momentum, no calcula S2 desde la
> entrada y no cambia V3.

> **Nota de unidades.** **19.63** es el valor SI. El **29** de la literatura FHWA es del sistema inglés. Usar 29 en métrico no falla ruidosamente: devuelve números plausibles y equivocados. **Test unitario obligatorio.**
>
> **Corregido desde 19.62** (conflicto #6 del plan de correcciones; `MAT-D12`, `MAT-X5`, `MAT-O12`, `NOR-COH-01`, `SIS-A-20`). Esta hoja escribía 19.62 en sus **cuatro** menciones y el código sostenía 19.63 desde antes, declarando la discrepancia. Gana la fuente primaria, verificada contra el PDF: **HDS-5 3.ª ed. (2012), num. 3.1.4, ec. (3.4b), pág. impresa 3.10** — «KU = 29 in English Units (19.63 in SI)» —, repetido en la ec. (DG 3.1), pág. DG3.3. **Ojo con la otra copia de `normas/`:** `fhwa_culvert_hydraulics_hds5si.pdf` es la edición de **1985** y, pese al «si» del nombre, imprime sus ecs. (4b) y (5) con **29** y rótulos duales «ft (m)»; leerla literal «en SI» reproduce el error que esta nota advierte: **×1.477 sobre el término de fricción (+47.7 %)**, que en CP-8 sube H de 0.4977 a 0.5455 m (+9.6 %).
>
> Y el parecido con **2·g no es una coincidencia**: `K = 2g/φ²`, con φ = 1.486 en el sistema inglés y φ = 1 en SI. De ahí `2·32.2/1.486² = 29.16` y `2·9.81456 = 19.629`. Lo único que separa 19.63 de 19.62 es **cuál g**: HDS-5 trabaja con 32.2 ft/s² = 9.81456 m/s² y el proyecto usa `constantes_fisicas.G = 9.81`. Se conserva el 19.63 **transcrito de la fuente**, no el 2·G derivado; la diferencia afecta al término de fricción en un +0.05 %, frente al **×1.477 sobre el mismo término (+47.7 %)** del 29 imperial, que en CP-8 sube H de 0.4977 a 0.5455 m (+9.6 %) y es el error que esta nota existe para advertir.
>
> *Corregido (`EXT-G-03`, EXT-0): estas dos frases decían «+9.6 %» a secas y
> comparaban con él el +0.05 % del término, mezclando bases: el 9.6 % es sobre
> **H** en CP-8 y el 47.7 % sobre el **término de fricción**; `M4_control` y el
> registro citan el 47.7 %. Ahora las dos bases van juntas y la comparación es
> término contra término.*

> **k_e — vacío que pasó inadvertido hasta la implementación.** Ningún numeral del Manual MTC ni del Manual de Puentes fija el coeficiente de pérdida de entrada k_e. Para la embocadura *square edge with headwall* (adoptada en §9.1), se toma **k_e = 0.5** de las tablas de coeficiente de pérdida de entrada del HDS-5. Etiqueta **[C]**, declarado en `criterios_adoptados.py` como `ke_entrada`.

**Relevancia en este proyecto:** con descarga a drenes con nivel propio, el TW puede ahogar la alcantarilla. Se puede cumplir y/D ≤ 0.75 en el barril y aun así embalsar más de un metro sobre terreno agrícola.

---

## Fase 5 — Verificaciones

| # | Verificación | Criterio | Ancla |
|---|---|---|---|
| **V1** | Borde libre | Mínimo **25 % de altura, diámetro o flecha** → **y/D ≤ 0.75**, evaluado sobre el **tirante del régimen del barril**: a sección llena **no cumple**; bajo control de salida con barril parcialmente lleno, sobre el **tirante máximo del perfil de lámina** (E-A; §4.1, §4.3) | **[N] el deber de verificar**, 4.1.1.3.7 b), pág. impresa 79 · **[A] el 0.75 como umbral duro** («Se recomienda…»). *Corregido desde* «[N] 4.1.1.3.7 b), pág. 79» (`EXT-M-01`, `PC-24`, EXT-0; ver la nota de §4.1) |
| **V2** | Velocidad mínima | **V ≥ 0.25 m/s**, con la **velocidad del régimen del barril**: a sección llena Q/A_llena; bajo control de entrada, la del tirante normal (n_max); bajo control de salida con barril parcialmente lleno, la **velocidad mínima del perfil de lámina**, Q/A(y_max) (E-A) | **[N] el deber de verificar**, 4.1.1.3.6, págs. impresas **76-77** · **[A] el 0.25 m/s como umbral duro** («recomendándose…»). *Corregido desde* «[N] 4.1.1.3.6, pág. 75» (`EXT-M-01`, `PC-24`, `NOR-HID-09`, EXT-0): la cifra está en la 77 y el párrafo arranca en la 76; la 75 es la Tabla Nº 09 |
| **V2b** | Sedimentación / colmatación | **S_conducto ≥ S_cauce** (indicador del HDS-5, num. 5.3.3) + **acceso de mantenimiento en planos** | **[C]** + [A] — *corregido desde* «Material sólido de arrastre + acceso de mantenimiento en planos», que era `[N] + [A]`; ver la nota de abajo (`SIS-A-13`, `MAT-O15`) |
| **V3** | Velocidad máxima | **Solo techo admisible.** Concreto **V ≤ 6.0 m/s**; ladrillo con concreto **V ≤ 3.5**; mampostería de piedra **V ≤ 2.0**. El par de la Tabla Nº 10 es un rango de valores MÁXIMOS según calidad del revestimiento, **no** un piso y un techo: el extremo inferior es el máximo admisible del acabado más pobre, y V3 no lo exige como mínimo. El piso universal de autolimpieza es **V2** (0.25 m/s). **TMC y HDPE: `[C]` V ≤ 4.572 m/s** (15 ft/s, WSDOT Hydraulics Manual M 23-03.12, Tabla 8-4; `'v_max_tmc'`, `'v_max_hdpe'`). *Corregido desde* «PPI/FHWA, valor por extraer» (`R48-030`, `MAT-O14`). ***Corregido en T-4 (`INF-3.2.4`):** HDPE `[C]` (prohibición en WSDOT §8-3.3, umbral en la Tabla 8-4); TMC `[A]`, mismo valor, ventana (3.048, 4.572) m/s — la fuente no fija una velocidad máxima para el metal* | [N] Tabla Nº 10, num. 4.1.1.3.6, pág. 76 / [C] WSDOT M 23-03.12 §8-3.3 y Tabla 8-4 (HDPE) / [A] `'v_max_tmc'` (TMC) |
| **V4** | Carga a la entrada HW | **cota de entrada + HW ≤ cota de subrasante − resguardo(CBR)** — *corregido desde* «HW ≤ cota de subrasante − resguardo(CBR)», que comparaba una **carga** con una **cota** (`MAT-O5`); ver la nota de datum en 5.1 | **[N→]** ver 5.1 |
| **V4b** | Relación HW/D | 1.2 – 1.5 | **[A]** — *corregido desde `[C]`.* El HDS-5 **no fija** HW/D: su num. 2.2.5 d) «Agency Constraints», pág. impresa **2.10** (la v8 citaba la 2.14, que trata de espolones de escombros y seguridad vial) **describe** lo que imponen las agencias viales de EE. UU. — «The allowable HW/D ratio varies throughout the country, but commonly ranges from 1.0 to 1.5» — y en el Perú la agencia es el MTC, que no fija ninguno. Elegir 1.5, que es el extremo **menos restrictivo**, es adopción del proyectista. **Implementada** en `M5.v4b_relacion_hw_d` (S14), una vez cerrada la procedencia del umbral: el HW que se divide entre D es el del control **gobernante**, porque lo que la fuente acota es el embalse que la obra produce. Ref. `NOR-HDS-02`, `MAT-D2`, `SIS-A-02`, `SIS-B-02` |
| **V5** | Remanso aguas arriba | Embalse dentro del **derecho de vía**, sin afectación a terceros ni a faja marginal | **Tres etiquetas, no una** — *corregido desde* «[N] DG-2018 + Ley 29338» (`EXT-N-04`, EXT-0). (a) **El requisito jurídico es [N]**: el derecho de vía es bien de dominio público (DG-2018 num. 304.07.01) y su ancho mínimo lo fija la **Tabla 304.09** por clase de carretera (16 a 40 m), incrementado en 5.00 m «del borde más alejado de las obras de drenaje» (num. **304.07.02**, págs. impresas 198-199, PDF 199-200; verificado); la faja marginal, Ley 29338. (b) **El método hidráulico** con que se decide si el embalse cabe en esa faja es **[A]** (`remanso_derecho_via`): el 304.07 no enuncia condición hidráulica alguna, y el código ya lo lleva como [A] de expediente (`SIN_FUNDAMENTO` F5.V5) — la contradicción viva era esta hoja. (c) **El ancho del derecho de vía de ESTE corredor es un dato de sitio [S]** (`ancho_derecho_via_m`), que hoy no llega por ninguna vía y detiene V5. En la Familia C V5 no se difiere: se sustituye (`VC1-02`). La DG-2018 está en `normas/` desde el 2026-09-18 y entra al registro en EXT-6. **Corregido (`INF-0.5`, T-0, 2026-11-11), dos precisiones sobre (b) y (c):** *el método de remanso* sigue siendo el criterio `[A]` `remanso_derecho_via`, **sin valor** —esta hoja no adopta ninguno: ni el nivel horizontal a la cota del HW proyectado sobre el terreno, ni una curva de remanso aguas arriba—, y elegirlo es del proyectista; *el ancho* `ancho_derecho_via_m` se declara aquí como **dato externo del proyecto, por punto** (lo fija la resolución que aprueba el derecho de vía del tramo, sobre el piso de la Tabla 304.09; no lo mide el programa ni es igual en todo el corredor): debe entrar como las demás claves de `--datos-externos`, y **hoy no es una de ellas** (`servicio.CLAVES_EXTERNAS` no lo lista; V5 lo reclama con `DatoFaltanteError` una vez declarado el método). Ningún prompt de la cadena T implementa V5: queda **diferida con este texto**, y T-11 la lista entre lo que sigue requiriendo entrada del proyecto (`docs/contrato_entradas.md`) **Corregido (`INF-4.2`, `INF-4.3`, T-7b, 2026-11-13; decisión del dueño del proyecto), que deja sin efecto la última frase:** V5 **tiene método, y es declarable**. `remanso_derecho_via` [A] sigue **sin valor de archivo** —sin declararlo, V5 se detiene como siempre y ningún resultado cambia— y elige entre dos métodos: **`embalse_a_nivel`**, implementado, y `perfil_de_remanso_paso_a_paso`, nombrado y no implementado (`MetodoNoEvaluableError`). Con el embalse a nivel, x = HW / S_cauce es la distancia sobre el eje, aguas arriba de la boca, en que un plano horizontal a la cota de la carga de diseño corta el fondo del cauce, y **d = (L_boca + x)·cos(esviaje) ≤ ancho_derecho_via / 2**, con L_boca la semilongitud de entrada de 7.B. Sus supuestos se imprimen en el paso: el fondo sube con `S_cauce` en la dirección del eje, la faja es simétrica respecto del eje de la vía, no hay topografía lateral, y **el plano horizontal no es la curva de remanso** (en un cauce de pendiente suave el perfil real se prolonga más allá; el programa no clasifica el régimen del cauce de aproximación y no presume el lado). El HDS-5 identifica la carga con la profundidad del embalse (núm. 2.2.5, pág. impresa 2.9); la extensión es método del proyecto. **`ancho_derecho_via_m` es desde T-7b clave de `--datos-externos`**, por punto o global, para las Familias A y B, sin valor por defecto; el piso de la Tabla 304.09 (si la clase de vía `[S]` está declarada) y los 5.00 m del núm. 304.07.02 son **contrastes que se avisan** y no sustituyen al dato. V5 **puede no cumplir**: con una faja estrecha el diámetro de la tabla no pasa y la progresión sigue. **Corregido (cierre de T-7b, 2026-11-13; auditoría adversarial, H2):** el embalse a nivel mide d hasta donde el plano corta el **fondo**, de modo que **incluye el tramo en que el cauce ya llevaría agua sin la obra**: como medida de lo que la obra añade es una **cota superior**, y con los anchos de la Tabla 304.09 (16 a 40 m) solo cumple en cauces de pendiente fuerte (en A-01 d = 176.75 m). Restar el tirante natural exige la sección del cauce de aproximación, que no es dato de entrada (diferido, ficha T7B-01). Lo que el HDS-5 **sí** sostiene (núm. 2.2.5, págs. impresas 2.9–2.10) es un criterio de **cota** —«The design headwater should not exceed the allowable headwater», y la admisible puede ser «the flood damage elevation of an upstream building or another upstream road crossing»—, y es el tercer método de la ventana, **`cota_de_afectacion`**: cota de entrada + HW de M4 ≤ cota de afectación aguas arriba, dato externo por punto **`cota_afectacion_aguas_arriba_msnm`** (la cota del terreno o del bien a proteger en el límite del derecho de vía aguas arriba, de la topografía; Familias A y B; sin valor por defecto: sin él, `DatoFaltanteError`), que puede fallar de verdad. `remanso_derecho_via` sigue **sin valor de archivo**. |
| **V6** | Material sólido de arrastre | Con palizada: sección única mayor | [N] |
| **V7** | Flotación del conducto | **γ_DC,min · DC + γ_EV,min · EV ≥ γ_WA · U.** Tubería vacía, NF en su cota más alta. *Corregido (`VE2-01` (2), dueño, 2026-11-18): la cota del agua no la fija la norma; el nivel de agua de diseño lo especifica o aprueba el Propietario (Manual de Puentes núm. 2.4.3.8.1, pág. impresa 113), y «NF en su cota más alta» es la hipótesis del valor de archivo `en_la_clave` del criterio [A] `nivel_agua_diseno_v7` —el conducto sumergido entero—, con la alternativa `nf_del_punto` (ver la nota bajo la tabla).* Las cargas que estabilizan (peso propio DC y peso del relleno EV) se **minoran**; la subpresión, que desestabiliza (WA), se **mayora**. Con el mínimo de la fila que corresponde a un **conducto enterrado** en la Tabla 2.4.5.3.1-2 es la forma 0.90·(DC + EV) ≥ 1.00·U. **Corrección** (`MAT-D8`, `NOR-PUE-03`): esa tabla no tiene un γ_EV único, lo desglosa por **tipo de estructura** —«Estructura rígida enterrada» 1.30/0.90, «Alcantarillas termoplásticas» 1.30/0.90, flexibles «Entre otros» 1.95/0.90, y **«Muros y estribos de retención» 1.35/1.00**, que es la del cabezal de §Fase 9—. El 0.90 de V7 es el del conducto y no vale para el cabezal. **Corrige la redacción anterior**, ΣW ≥ FS · U, que era un factor de seguridad global de tensión admisible dentro de un marco LRFD (§0.2) | [N] subpresión 2.4.3.8.2 + [N] los γ (Manual de Puentes, Tablas 2.4.5.3.1-1/-2, pág. impresa 143) + [A] la fila de γp por estructura (`factores_carga_aashto`) + [A] el nivel de agua de diseño (`nivel_agua_diseno_v7`) |
| **V8** | Evento extremo (FEN) | A TR mayor: la vía **no colapsa** aunque desborde | [N] verificación, no diseño |
| **V9** | **Disponibilidad de diámetro** | D requerido ≤ tope de la norma de producto del material | **[C]** — nuevo en v7 |
| **V10** | **Pendiente del conducto** | **`pendiente_minima_conducto` ≤ S ≤ `pendiente_maxima_conducto`**, con la pendiente con que se dimensionó (`ResultadoHidraulico.S`) | **[N] el deber**, 4.1.1.3.3 «Pendiente longitudinal», pág. impresa 71 (sin cifra) · **[A] la banda**: 0.0 (HDS-5 3.3.4, barril horizontal) a 0.10 (HDS-5 5.4.4, pág. impresa 5.16) — nuevo en T-2 (`INF-5.1.6`, `INF-3.2.7`) |

> **Corregido (`VE2-01` (2), ficha VE2-C, dueño, 2026-11-18).** La fila **V7** decía «Tubería vacía, NF en su cota más alta», y la Fase 8, ítem 3, «obligatoria con NF a 1.4 m», como si la cota del agua con que se evalúa la flotación la diera la norma o el sitio. No la da ninguno de los dos: el Manual de Puentes, núm. 2.4.3.8.1 «Presión Hidrostática» (3.7.1 AASHTO), pág. impresa 113 (PDF 114), dice «Los niveles de agua de diseño para los diferentes estados límites serán los especificados y/o aprobados por el Propietario», y el núm. 2.4.3.8.2 de la misma página hace actuar la subpresión sobre lo que está «debajo del nivel de agua de diseño». El nivel es por eso una **elección [A]** del Propietario, desde VE-2 el criterio de perfil `nivel_agua_diseno_v7`: **`en_la_clave`** (archivo) pone el nivel en la clave exterior del conducto —sumergido entero, que es lo que esta fila escribía y lo que V7 calculaba antes de VE-2: el lado conservador— y **`nf_del_punto`** lo pone en `cota_terreno − NF_profundidad_m + margen_estacional_nf_v7_m`, con el margen un [A] sin valor que detiene, porque la columna es una lectura de campo y no el freático más alto previsto; con esa alternativa V7 se evalúa sólo si el fondo exterior del conducto queda bajo el nivel, y si no sale «no aplica» (`M8.cota_nivel_agua_v7_del_nf`). Los 1.4 m del Bajo Piura son un dato de sitio y no el nivel de diseño de V7. Mientras esta hoja lo calló la discrepancia estuvo declarada en el punto de uso —el docstring de `M8_estructural`, «Por que U asume sumersion completa»— y reportada en las fichas VE2-C y VE2-01; con esta corrección esa declaración se retira.

> **Corregido (`INF-4.2`, T-7b, 2026-11-13).** La fila **V8** pide la verificación y no dice **con qué caudal**, **con qué nivel del receptor** ni **cómo se juzga** «no colapsa». Nada de eso se inventa: (a) el periodo de retorno es `TR_evento_extremo` [A], sin valor; (b) el caudal y el tirante del receptor de ese evento son **datos externos por punto** (`Q_evento_extremo_m3s`, `TW_evento_extremo_m`), del estudio hidrológico —el programa no escala el caudal de diseño ni reutiliza su tirante—; (c) el umbral es `umbral_no_colapso_evento_extremo` [A], **sin valor**, con dos opciones: `sin_desborde_de_la_plataforma` —la lectura más exigente: cota de entrada + HW(Q_ext) ≤ cota del borde de la plataforma del lado de la entrada, con la sección adoptada y la pendiente y longitud del diseño— y `desborde_admitido_con_terraplen_protegido`, que es lo que la fila literalmente admite y que **no está implementado** (exige repartir el caudal entre el conducto y la plataforma, HDS-5 núm. 3.1.5). Sin declarar, V8 se detiene en el primero que falte, en ese orden, y nunca con un fallo de programa.

> **Corregido (verificación de las fórmulas de T-7b, 2026-11-13).** Cuando el caudal del evento extremo no cabe en flujo uniforme, la carga se calculaba con la aproximación de barril lleno **sin** las dos reglas del HDS-5 núm. 3.3.3 (pág. impresa 3.24) que §4.3 aplica en lámina libre, y un caudal mayor podía dar **menos** carga que uno menor. Ahora compite con el perfil de la lámina igual que en lámina libre —bajo 1.2 D la mayor de la aproximación y del remanso, bajo 0.75 D el remanso— y V8 no juzga con una carga menor que la de diseño: la acota y lo avisa (`M4.hidraulica_a_presion`, `M5.v8_evento_extremo`; ficha T7V-01).

> **Corregido (`INF-5.1.6`, `INF-3.2.7`, `INF-3.2.6`, `INF-0.5`, T-2, 2026-11-11).** Cuatro cosas de esta tabla.
>
> **V10 es nueva y no mueve ningún diseño.** El Manual exige cuidar la pendiente y no da número (num. 4.1.1.3.3, pág. impresa 71 / PDF 74, cita `MC_HHD.4.1.1.3.3`: «La pendiente longitudinal de la alcantarilla debe ser tal que no altere desmesuradamente los procesos geomorfológicos, como la erosión y sedimentación…»). La banda es adopción: el piso, **0.0**, es el barril horizontal que el HDS-5 admite (num. 3.3.4), con ventana hasta 0.005; el techo, **0.10**, es el límite hasta el que el HDS-5 dice que no hacen falta anclajes («Most culverts are constructed on slopes that are less than 10% and the effects of slope are neglected in hydraulic equations. For these culverts, no special structural measures are used.», num. 5.4.4, pág. impresa 5.16 / PDF 152, cita `HDS5_3ED.5.4.4#PENDIENTE_10`), con ventana desde 0.02, la pendiente con que se trazaron las cartas (A.3). V10 no depende del diámetro: si no cumple, el remedio es otra pendiente (desde T-6 sólo puede incumplirla una pendiente **declarada**: a la del cauce que se sale de la banda la sustituye el extremo antes del diseño, con aviso; nota de §7.B). Vive en `M5.v10_pendiente_conducto`, corre en los dos alcances y **no cambia V2b**, que sigue comparando S_conducto con S_cauce. La tabla la lista al final, pero **se evalúa detrás de V4b y antes de V5**: detrás de V5 y de V8, que a nivel de expediente se detienen por un criterio pendiente, no llegaba a evaluarse. En el corredor del repositorio (0.004 a 0.010) cumple siempre.
>
> **V1 distingue quién le quita el borde libre al barril** (`borde_libre_bajo_tw_ahogante` **[A]**, `no_cumple` / `aviso`). «A sección llena no cumple» sigue valiendo sin matiz cuando es el **caudal de diseño** el que llena o deja al barril sin borde libre (num. 4.1.1.3.7 b), pág. impresa 79). Cuando es el **nivel del receptor** —el TW por encima del llenado admisible (TW/D > 0.75 con el umbral por defecto) y fijando el tirante máximo dentro del barril, llegue o no a la clave— el numeral no distingue el caso y la lectura se declara: `no_cumple`, el valor del archivo, es la literal; `aviso` acepta el diámetro si con su propio caudal el barril conserva el borde libre, y lo imprime como indicador con el TW y su vía. La lectura es **una sola a lo largo del TW**: no cambia al cruzar TW = D (la primera redacción de T-2 sólo actuaba con el barril lleno, y bajo `aviso` más ahogamiento resultaba más permisivo; se corrigió antes de integrar). Con el barril horizontal no hay tirante normal con que separar los dos casos y V1 no cumple bajo las dos lecturas. **El valor del archivo es `no_cumple` por decisión del dueño del proyecto (2026-11-11)**: `aviso` cambia qué puntos se dimensionan en la corrida estrecha de la línea base (A-02 pasa a dimensionar con Ø 0.90 m, ahogado por un TW de 1.196 m que sale de la vía 4 con la sección adoptada) y queda como alternativa barrible (`--barrido borde_libre_bajo_tw_ahogante=no_cumple,aviso`; ficha `T2-02`).
>
> **V2b: el valor de archivo de `regimen_v2b` pasa a `indicador_con_aviso`**, que es aplicar la fuente como está escrita (ver la nota de §5.2). Un indicador que no detiene se dice fuera de su fila: sube a los avisos del punto (`InformePunto.avisos()`) y el RESUMEN de la corrida cuenta aparte las «Verificaciones con aviso», para que «Verificaciones incumplidas: 0» no lo calle. La etiqueta sigue siendo [A]: el HDS-5 define el indicador y no prescribe qué hacer con él.
>
> **V3 y V2 con barril horizontal** se juzgan con la velocidad del régimen del barril (perfil H2 y velocidad de salida), porque no hay tirante normal.

### 5.1 Resguardo de V4 — valor y advertencia

**Manual de Suelos, num. 4.5.4 y 9.1(3)** (págs. 42, 89-90):

| CBR | Calidad | Resguardo sobre la napa |
|---|---|---|
| ≥ 20 % | Excelente – muy buena | **0.60 m** |
| 6 – 20 % | Buena – regular | **0.80 m** |
| 3 – 6 % | Insuficiente | **1.00 m** |
| < 3 % | Inadecuada | **1.20 m** |

> **NOTA DE DATUM — los dos términos de V4 son NIVELES** (`MAT-O5`, `MAT-O6`). Esta hoja escribía V4 como «HW ≤ cota de subrasante − resguardo» y la segunda condición de 7.A como «HW + resguardo + e_paq», poniendo a **HW** —que es una **carga en metros sobre el fondo de la entrada** (§4.2/§4.3)— del mismo lado de la desigualdad que una **cota en msnm**. Leído literal no es conservador ni no conservador: es **dimensionalmente incoherente**, y se cumple siempre (0.5 ≤ 43.25). El código nunca lo escribió así —`M5.v4_carga_entrada` y `M7.tamizado_rasante` suman la cota de entrada de `M5.cota_entrada_supuesta`—, de modo que **el defecto era solo documental y está corregido en esta hoja**: V4 y la segunda condición de 7.A llevan ahora el sumando `cota de entrada` explícito.
>
> La forma nivel-contra-nivel es además la del numeral, verificada contra el PDF (Manual de Suelos, **num. 4.5.4, pág. impresa 42**): *«El nivel superior de la sub rasante debe quedar encima del nivel de la napa freática como mínimo a 0.60 m cuando se trate de una sub rasante excelente - muy buena (CBR ≥ 20 %); a 0.80 m … buena - regular (6% ≤ CBR < 20%); a 1.00 m … Insuficiente (3% ≤ CBR < 6%); y, a 1.20 m … inadecuada (CBR < 3%). En caso necesario, se colocarán subdrenes o capas anticontaminantes y/o drenantes o se elevará la rasante hasta el nivel necesario.»* Los dos términos que el Manual compara —«el nivel superior de la sub rasante» y «el nivel de la napa freática»— son del mismo tipo. Lo que el Manual **no** escribe es una ecuación de cotas ni un datum: enuncia una separación relativa, y de ahí no se sigue una forma «cota_A ≤ cota_B − separación» más que por lectura del proyecto.
>
> **Qué cota de entrada.** No es columna de §1.2: sale de la regla declarada en `origen_cota_fondo_entrada` **[A]** (ver §0.7, «Gobierno de criterios adoptados»). Mientras esa regla no sea la cota de invert medida por punto, las dos desigualdades quedan amarradas a un supuesto, no a un levantamiento.

> **ADVERTENCIA DE APLICACIÓN.** El numeral regula la separación frente a la **napa freática** (nivel permanente), **no** frente a un nivel transitorio de avenida. Aplicarlo al HW es una **extensión por analogía** y se declara como **[N→]**. Verificado contra el PDF: el Manual **no menciona HW ni carga hidráulica en ningún numeral** —«carga hidráulica» no aparece, y todas las ocurrencias de «HW» son parte de la sigla «FHWA»—, de modo que la analogía es del proyecto entera y no admite lectura [N].
>
> Redacción: *"Ante la ausencia de un criterio normativo peruano que relacione la carga hidráulica de entrada con el nivel de subrasante, se adopta por analogía el resguardo que el Manual de Suelos (num. 4.5.4) exige frente al nivel freático, por ser el único parámetro normativo nacional que protege la subrasante de la saturación."*

Si no se cumple: subdrenes, capas drenantes/anticontaminantes o **elevar la rasante** — lo que alimenta 7.A.

### 5.2 Por qué V2 nunca gobierna

Para D = 0.90 m, y/D = 0.75 y n = 0.013, alcanzar 0.25 m/s requiere **S ≈ 0.00006 (0.006 %)**, muy por debajo de cualquier pendiente constructiva. **El piso normativo se cumple siempre y no restringe el diseño.**

La norma no protege del riesgo real, que es la **colmatación** en una llanura de riego con alta carga de finos. Por eso V2b existe y el acceso de mantenimiento va en los planos.

> **Dos correcciones a la fila V2b, y las dos son de esta hoja** (`SIS-A-13`,
> `MAT-O15`; implementada en S20 como `M5.v2b_sedimentacion`).
>
> **1. La mitad [N] no era «material sólido de arrastre».** Ese es el asunto de
> **V6**, dos filas más abajo, y ninguna de las dos filas puede ser la otra: V6
> exige sección única frente a palizada y V2b trata de finos que se depositan.
> Atribuir a V2b la mitad normativa de V6 dejaba a V2b, en la práctica, sin
> ninguna: la fila entera quedaba en el aire y por eso **no existió en ninguna
> línea de código** hasta S20.
>
> **2. «La norma no protege del riesgo real» es cierto del Manual peruano y
> falso del cuerpo normativo que este proyecto ya aplica.** El **HDS-5 3.ª ed.
> (FHWA-HIF-12-026)** —el mismo del que salen el control de salida y `h_o`, y
> que vive en `normas/`— dedica su **num. 5.3.3 «Sedimentation», pág. impresa
> 5.11**, exactamente a esto, y lo dice en términos de dos números que este
> cálculo ya tiene:
>
> > «Therefore, barrel slope less than the natural channel and roughness greater
> > than the channel are key indicators of potential problems at culvert sites.»
>
> y da la contracara en la misma página: «Culverts which are located on and
> aligned with the natural channel generally do not have a sedimentation
> problem.» Por eso la mitad evaluable de V2b es **[C]** y no [N]: es un vacío
> del Manual peruano cubierto con fuente técnica reconocida, que es la
> definición de esa etiqueta.
>
> **De los dos indicadores se evalúa uno, y hay que decir cuál.** El de
> pendiente —`S_conducto ≥ S_cauce`— se evalúa: las dos pendientes están. El de
> rugosidad exige el **n de Manning del cauce natural**, que no es columna de la
> Sec. 1.2 ni lo fija esta hoja; queda declarado como pendiente y la memoria lo
> imprime en la propia fila. Es el dato que cerraría la fila entera.
>
> **El carácter de la fuente se conserva.** El HDS-5 escribe «are key
> indicators of potential problems», no un umbral: el proyecto lo endurece a
> umbral duro por decisión propia, igual que hace con las recomendaciones de V1
> y de V2, y lo declara en el bloque de umbrales de la memoria.
>
> *Corregido (`PF-4`, 2026-09-21): la fila de la tabla ya decía «indicador» donde
> la fuente dice «indicator» y no hay nada que corregir en ella; lo que estaba
> mal era el párrafo anterior, que describía la «decisión propia» como si
> estuviera declarada y no lo estaba: vivía cableada en `M5.v2b_sedimentacion`
> como «umbral duro, por decisión conservadora del proyecto», sin ficha, sin
> ventana ni procedencia, que es lo que la constitución prohíbe a un [A]. Y su
> consecuencia se midió en la corrida de perfil de la revisión de E-B: con la
> pendiente de sonda de C-01 (0.004 frente a 0.006 del cauce) el umbral duro
> descartó los tres marcos de la progresión, cumpliendo todo lo demás, cuando
> en un cruce de canal la pendiente del conducto la fija el canal. Verificado
> contra el PDF (pág. impresa 5.11 = PDF 147): el 5.3.3 nombra DOS «key
> indicators of potential problems at culvert sites», no escribe cifra alguna y
> no contiene «shall» ni «should» (`caracter` DEFINICION de
> `HDS5_3ED.5.3.3#INDICADORES`). Desde PF-4 el régimen es el criterio [A] de
> perfil `regimen_v2b`, con dos opciones cerradas: `umbral_duro` (la conducta
> de S20, valor del archivo: el indicador disparado deja `cumple = False` y la
> sección se descarta) e `indicador_con_aviso` (V2b se evalúa igual, la memoria
> imprime el texto literal de la fuente con el veredicto INDICADOR —un valor
> nuevo de `TipoDeVeredicto`, no una cuarta capa del estado de verificación,
> PC-27— y el diámetro no se descarta). El paso F5.V2b imprime siempre la
> elección con su fundamento (`F5.V2b.REGIMEN`, verbo DEFINE, el único que el
> carácter de la cita sostiene). Ningún número de la línea base se movió. El
> segundo indicador —el n de Manning del cauce natural— sigue pendiente bajo
> los dos regímenes, como dice el párrafo de arriba.*
>
> *Corregido (`INF-0.5`, `INF-3.2.9`, T-2, 2026-11-11): el valor de archivo de
> `regimen_v2b` pasa de `umbral_duro` a **`indicador_con_aviso`**, y
> `umbral_duro` queda en la ventana. Medido antes y después sobre las diez
> corridas de la línea base: no cambia ningún diámetro ni qué puntos se
> dimensionan (C-01, el único punto con S_conducto < S_cauce, se detiene antes
> en los criterios del cajón). La etiqueta **no** pasa a [C], como pedía la
> cadena T: la fuente define el indicador y no dice qué hacer con él. Lo que
> sostiene la elección es el final del numeral, ya en la pág. impresa 5.12
> (PDF 148, cita `HDS5_3ED.5.3.3#DEPRESION`): «Culverts built with an upstream
> depression possess a barrel slope which is less than that of the natural
> channel. Sedimentation is the likely result, especially during times of low
> flow. However, self-cleaning usually occurs during periods of high
> discharge.» **El numeral entero, leído en T-2:** presenta DOS indicadores
> —pendiente y rugosidad del conducto frente a las del cauce— y nombra además,
> sin cifra, la magnitud del caudal y el material del cauce, los cauces en
> agradación, los cambios de pendiente a la entrada, las instalaciones
> multibarril y las entradas deprimidas. **La aplicación evalúa uno**, la
> pendiente. El segundo exige el n de Manning del cauce natural, que no es
> columna del CSV ni dato externo y **no se suple con un valor por defecto**:
> queda diferido con símbolo (`CRITERIOS["regimen_v2b"].verificacion_pendiente`,
> ficha `T2-06` de `docs/decisiones_diferidas.md`).*
>
> *Corregido (`INF-0.5`, T-2): la mitad [N] de la fila es el num. 4.1.1.3.7 d)
> «Mantenimiento y limpieza» del Manual (pág. impresa 80 / PDF 83, cita
> `MC_HHD.4.1.1.3.7d`), que el paso de V2b imprime; el criterio
> `acceso_mantenimiento_v2b` sigue siendo [A] porque lo que adopta es el
> DISPOSITIVO, que el numeral no prescribe. Y si el acceso está PREVISTO en
> los planos de cada punto entra, opcional y sin valor por defecto, por la
> clave booleana `acceso_mantenimiento_previsto` de `--datos-externos`: con
> `false` la memoria y la CLI imprimen el aviso
> `modelos.AVISO_SIN_ACCESO_DE_MANTENIMIENTO`; sin el dato no se afirma nada.*
>
> **La mitad [A] dejó de ser un párrafo.** El acceso de mantenimiento entra por
> el criterio `acceso_mantenimiento_v2b`, que **detiene** la corrida mientras
> siga vacío. Antes era una constancia que la memoria imprimía y que nadie
> tenía que contestar; ahora es una pregunta que el expediente responde.

---

## Fase 6 — Protección de entrada y salida [N]

**Laushey** — num. 4.1.1.3.7 c), pág. 80:

$$d_{50} = \frac{V^{2}}{3.1\,g}$$

d₅₀ en m, V en m/s. **La constante 3.1 asume sistema métrico.**

> **Corregido (`NOR-HID-01`, `MAT-O7`).** Esta hoja escribía «g = 9.8 m/s²» bajo el encabezado del num. 4.1.1.3.7 c), presentando el número como si ese numeral lo imprimiera. **No lo imprime**: verificado contra el PDF, su lista de variables dice sólo «g : Aceleración de la gravedad (m/s2)», sin valor. El **valor 9.8 sí es el del Manual** y sigue vigente, pero lo escriben otros dos numerales — **3.12.5 «Otras Metodologías», pág. impresa 63**, y **4.1.1.5.4 b.2.4) «Método de Laursen», pág. impresa 111** —; el 9.81 no aparece ni una vez en sus 225 páginas. Se corrige la atribución, no el número. Es el mismo género de defecto que el «19.62 = 2g» que este documento ya purgó: una cita que suena razonable, que nadie comprueba porque el número es correcto, y que manda al revisor a una página donde no está lo que promete.

| V salida (m/s) | d₅₀ (m) |
|---|---|
| 1.0 | 0.03 |
| 2.0 | 0.13 |
| 3.0 | 0.30 |
| 4.0 | 0.53 |

**d₅₀ no es un diseño de enrocado.** Completar con espesor (1.5–2.0 · d₅₀) **[A]**, longitud aguas abajo **[A]**, granulometría completa y **filtro**. Sin filtro el enrocado se socava por debajo y falla.

Con pendientes bajas los d₅₀ son pequeños (3–13 cm): lo probable es que gobierne el **emboquillado de piedra** por razones constructivas.

> **Ampliado (`INF-3.3.7`, `INF-5.1.13`, T-8, 2026-11-12).** Esta fase se titulaba «de entrada y salida» y sólo dimensionaba el d₅₀ de la salida. Desde T-8 hace lo que el título dice. T-8 dejó **rigiendo a Laushey**, con lo nuevo **al lado** como contraste; **desde el 2026-11-12 rige la envolvente de Laushey y de HEC-14** (ver «Enmendado» más abajo), y la regla anterior queda como `manual`, que da los números de antes. Todo verificado contra los PDF; cada fórmula tiene su cita en el registro y su paso de memoria (6.1 a 6.14 de `M6_proteccion`).
>
> **Salida.** (a) **Froude** de HEC-14 a la salida, `Fr_e = V/(g·y_e)^0.5` con el tirante equivalente de HEC-14 —`y_e = y_o` en un marco, `(A/2)^0.5` en un tubo, con `A = Q/V` por continuidad (HEC-14, num. 10.1.1, pág. impresa 10-2; Cap. 3, pág. 3-1)—: se publica, no decide nada. (b) **Velocidad admisible del cauce receptor [N]**: el num. 4.1.1.3.6 (pág. impresa 77) dice que la velocidad de salida «debe limitarse a fin de evitar procesos de socavación del cauce aguas abajo» y presenta la **Tabla N° 11** (velocidades máximas admisibles en canales no revestidos, transcrita entera: `MC_HHD.T11`). La fila y la columna son **datos del sitio**, por punto y sin valor por defecto (`tipo_terreno_receptor`, `regimen_flujo_descarga`): el contraste **informa y no decide** (enmendado el 2026-11-12): si la velocidad de salida supera la admisible, el terreno necesita la protección; si **no** la supera, el terreno la resistiría según la tabla, y **la protección se calcula y se mantiene igual** —suprimirla queda sujeto a inspección de campo (HDS-5 núm. 5.3.2)—; si falta el dato, se dimensiona como antes y se avisa. Que «alta», la palabra del núm. 4.1.1.3.7 c), sea «mayor que la Tabla N° 11» es **lectura del proyecto**, no texto del Manual. (c) **Apron de HEC-14 [C]**, al que el HDS-5 remite (num. 5.3.2, pág. impresa 5.11): Ec. (10.4) `D50 = 0.2·D·[Q/(g^0.5·D^2.5)]^(4/3)·(D/TW)` y Ec. (10.5) `D' = (D + y_n)/2` con flujo supercrítico (Sec. 10.2, pág. impresa 10-17), con su rango: sólo tubo circular, `TW` entre `0.4D` y `1.0D` (por debajo, `0.4D`, como el ejemplo resuelto; por encima, la Figura 10.3, que no se digitaliza: no evaluable), conductos de hasta «1500 mm (60 in)» (Tabla 1.1, nota 8: límite, no evaluable por encima; de las dos cifras, que no coinciden, rige **60 in = 1.524 m**, la que deja evaluar el ejemplo resuelto de la propia fuente, de D = 5.0 ft); y la **Tabla 10.1** (un *ejemplo* de estándar de proyecto) para la clase, la longitud (4D a 8D), la profundidad (3.5 a 2.0 veces el D₅₀ de la clase) y el ancho final `3D + (2/3)L`. La **Lámina N° 05** del Manual dibuja el enrocado de salida sin una sola dimensión («VARIABLE», «H:V»), de modo que el contraste numérico es con HEC-14. (d) **Filtro**: la Lámina N° 05 lo dibuja («FILTRO», «CAMA DE APOYO»), HEC-14 lo recomienda («A filter blanket should also be provided», pág. 10-18) y **EG-2013 num. 511.08** especifica el geotextil que va entre un enrocado y el suelo por la **Tabla 511-06**, según el pasante del tamiz N° 200 del suelo in situ (dato del EMS). EG-2013 **no obliga** a poner filtro: especifica el geotextil cuando el proyecto lo pone; por eso el filtro es un **requisito declarado** y no un [N]. La llamada (5) de la tabla aparece dos veces —en el rótulo de la fila y en la celda «0,22(5)» de la columna «>50»— y hay dos notas: **lectura del proyecto** (enmendada el 2026-11-12; `Interpretacion` de la cita `EG2013.511.08#T511_06`), el rótulo llama a la (5) a, que pide diseño específico en «limos no cohesivos» —el lecho no cohesivo con más de la mitad de finos, que la corrida avisa—, y la celda a la (5) b: con un lecho cohesivo de IP > 7 la abertura es 0.30 mm **sólo en la columna «>50»**; en las otras dos rige la celda. La sostiene la Tabla 511-02 de la misma Sección (pág. impresa 1011), que numera las dos notas por separado y pone la de los suelos cohesivos sólo en la celda. La lectura anterior («en cualquier columna») relajaba la columna «15-50» de 0.25 a 0.30 mm.
>
> **Cuatro precisiones de la auditoría adversarial de T-8.** (1) El **régimen** del flujo a la salida se lee del tirante contra el crítico (`M6.flujo_supercritico`), y es la misma regla que el apron usa para la Ec. 10.5: el Froude con el tirante equivalente `(A/2)^0.5` es el parámetro de diseño de HEC-14 («to permit use of the same design relationships for rectangular and circular culverts», pág. 10-2), no un indicador del régimen. (2) La nota 8 de la Tabla 1.1 de HEC-14 («Culvert rise less than or equal to 1500 mm (60 in)») es un **límite** del apron, como los otros: por encima de 60 in = 1.524 m no se evalúa. (3) Bajo control de salida con el TW bajo el crítico, M4 toma la velocidad al tirante crítico (HDS-5 3.1.6), y HEC-14 3.1.3 dice que el flujo pasa por el crítico aguas arriba de la salida: el tirante de borde es menor y V, el Froude y el d₅₀ de Laushey son una **cota inferior**; se avisa con la magnitud que la fuente deja leer (Figura 3.4, descarga libre: de 1.35 a 1.43 veces la velocidad crítica; ejemplo resuelto de la pág. 3-4: de 1.08 a 1.13), porque las Figuras 3.3 y 3.4 que dan el borde no están digitalizadas, y **el contraste con la Tabla N° 11 no concluye** con esa velocidad. **Corregido (`T8-08`, `T8-09`, dueño, 2026-11-18):** las Figuras 3.3 y 3.4 de HEC-14 (págs. impresas 3-5 y 3-6) están transcritas como tablas del registro, leídas por imagen con su tolerancia de lectura, y la velocidad de salida con el TW bajo el crítico se toma en el **tirante de borde** de la figura (`M4.tirante_de_borde`) para secciones circular y rectangular; fuera de las curvas o en otras formas sigue el crítico, marcado como cota inferior. En la banda en que la rama de n máximo da flujo subcrítico y la de n mínimo lo daría supercrítico, rige la mayor de la velocidad de borde (o crítica) y la de erosión. El contraste con la Tabla N° 11 vuelve a concluir donde hay número. (4) La salida **sin enrocado** cuando la velocidad no supera la de la Tabla N° 11 era **lectura del proyecto**, no texto del Manual, y **el proyecto ya no la adopta** (2026-11-12): el HDS-5 dice que el apron «is typically a standard practice unless field investigation at similar culverts in the vicinity indicates that such protection is not needed» (núm. 5.3.2, pág. 5.11), de modo que la protección se mantiene y la corrida avisa, con esa frase, que suprimirla queda sujeto a esa inspección.
>
> **Enmendado (segunda auditoría adversarial de T-8 y decisiones del dueño, 2026-11-12).** Un auditor independiente revisó T-8 ya integrado (0 bloqueantes, 2 altas, 4 medias, 8 bajas) y el dueño decidió las seis preguntas que dejó abiertas. Lo que cambia en esta fase, con su causa: **(1) Rige la envolvente** (`regla_espesor_longitud_proteccion_salida` = `envolvente_hec14`), y alcanza al **tamaño de la piedra**: `d50 = max(Laushey, Ec. 10.4)`. La razón está medida: a sección llena y con el tirante mínimo de la ecuación, `D50(HEC-14)/d50(Laushey) = 2.04·(D^2.5/Q)^(2/3)`, mayor que 1 siempre que `Q/D^2.5 < 2.9`; Laushey mira sólo la velocidad y pide más piedra en la descarga rápida, HEC-14 mira el caudal y el tirante del receptor y pide más en la lenta y caudalosa, y ninguna queda por debajo de la otra en todos los casos. Donde HEC-14 no es evaluable (marco, TW sobre la clave, más de 60 in, varios barriles) rige Laushey con lo adoptado, con aviso; si la piedra que rige no cabe en la Tabla 10.1, el espesor y la longitud son **cotas inferiores** —2.0 veces el d₅₀, el límite que la fuente escribe para las piedras mayores, y la longitud de su última clase, 8D: lectura del proyecto— y la corrida avisa que la salida pide un disipador. **En la línea base** el d₅₀ no se mueve (en A-01 y A-02 rige Laushey: 0.338 y 0.274 m) y sí el espesor (0.592 y 0.479 → 0.770 m) y la longitud (5.00 → 5.40 m), los de la clase 4 de la Tabla 10.1; ningún diámetro se mueve. **(2) «Sin enrocado» no es nunca una conclusión del programa**: la protección se calcula y se mantiene siempre, y la Tabla N° 11 informa. **(3)** Con la velocidad tomada al tirante crítico (control de salida, TW bajo el crítico) el contraste con la Tabla N° 11 **no concluye**; digitalizar las Figuras 3.3 y 3.4 de HEC-14 queda diferido con ficha. **(4)** La duración por criterio pasa a 360 min **[A]**. **(5)** La nota (5) b de la Tabla 511-06 se lee sólo para la columna «>50». **(6)** El límite del apron es 60 in = 1.524 m. Y cuatro cosas más de la auditoría que no eran decisión: el fundamento del Froude dejó de decir que clasifica el régimen (la Tabla 1.1 de HEC-14 da al apron Froude «na»); tres lecturas del proyecto que viajaban como procedencia son `Interpretacion` del registro (los límites del TW con el diámetro ajustado D′, «alta» = mayor que la Tabla N° 11, la nota (5)); la referencia de hs de la Figura 10.1 se apoya en su propia cita; y la Fase 6 avisa la banda en que el tirante normal de n máximo es subcrítico y el de n mínimo sería supercrítico, donde la velocidad de salida de M4 es la crítica y no la estimación alta de la regla de doble n (el número es de M4 y no se cambió: ficha en `docs/decisiones_diferidas.md`).
>
> **Por qué calcular los dos, dicho como lectura del proyecto y no de la fuente.** La ec. (49) dimensiona con la velocidad sola (`d50 = 0.0329·V²`), como las dos relaciones del Apéndice D de HEC-14 que esa fuente **no recomienda** «because they do not consider tailwater effects» (Berry, `0.0413·V²`; Searcy, `0.0214·V²` con S = 2.65; pág. impresa D-2). HEC-14 no nombra a Laushey; la que retiene es la de Fletcher y Grace, que es la Ec. (10.4).
>
> **Espesor y longitud [A], contrastados.** El espesor adoptado, 1.75 · d₅₀, queda **siempre por debajo** del piso de HEC-14 —«Apron depth ranges from 3.5D50 for the smallest riprap to a limit of 2.0D50» (Sec. 10.2, pág. impresa 10-18) y «at least 2D50 thick» (poza, Sec. 10.1, pág. 10-1)—, y la ventana «1.5–2.0 · d₅₀» de arriba sólo lo alcanza en su techo. **El valor no se cambia** —es una adopción declarada sobre otra práctica, y moverlo cambiaría lo que el proyecto ya declaró—: la Fase 6 **avisa en todo punto que dimensiona** que el múltiplo queda bajo 2.0, imprime el apron de HEC-14 al lado y, además, la clase de la Tabla 10.1 que corresponde a la **piedra que el proyecto pone** (paso 6.6b; en A-02 la Ec. 10.4 pide la clase 1 y el d₅₀ de 0.274 m es de la clase 4, que pide 5.40 m y 0.770 m), y avisa cuando lo adoptado queda corto (A-01: 0.592 m contra 0.770 m, y 5.00 m contra 5.40 m). **La decisión la tomó el dueño el 2026-11-12**: el criterio [A] `regla_espesor_longitud_proteccion_salida` vale `envolvente_hec14` —la piedra es el mayor del d₅₀ de Laushey y del D₅₀ de la Ec. (10.4), y el espesor y la longitud los mayores de lo adoptado y de la Tabla 10.1 para esa piedra (paso 6.6c)—, y `manual` (rige Laushey con lo adoptado) queda como alternativa barrible que reproduce los números anteriores. Lo de este párrafo sobre avisos describe la regla `manual`.
>
> **Entrada.** El num. 4.1.1.3.7 c) recomienda proteger el cauce cuando la velocidad «a la entrada y particularmente a la salida» es alta y enumera tres revestimientos sin dimensionarlos —emboquillados de piedra, enchapado de rocas acomodadas, otros—; las Láminas 02, 02-A y 03 dibujan la entrada con «revestimiento de piedra emboquillada» y uña, con las medidas como letras o «VARIABLE». El revestimiento es el criterio **[A]** `tipo_proteccion_entrada` (las tres clases del numeral; valor de archivo: el emboquillado, el único que las láminas dibujan). La velocidad en la boca es la que M4 ya resolvió —la crítica bajo control de entrada (HDS-5 num. 3.1.3), la del perfil de la lámina bajo control de salida—; se compara con la Tabla N° 11 si el punto declara el terreno del cauce de aproximación (`tipo_terreno_entrada`), lo que es **extensión del proyecto** sobre la recomendación del 4.1.1.3.7 c): el Manual presenta la tabla al tratar la salida. Lo que se protege según la embocadura sigue la enumeración del HDS-5 num. 5.3.1 (pág. impresa 5.9); hoy la embocadura es la adoptada para todo el proyecto, y el cabezal por punto (T-7a) pasará la suya. La medida que el Manual da para **reducir** la velocidad —el aliviadero escalonado de la Lámina N° 04, la única lámina con cotas— no se dimensiona.
>
> **Socavación local a la salida.** **Errata de la cadena T**: la socavación a la salida es el **Capítulo 5** de HEC-14, no el 3 (el 3 es la velocidad de salida; el 7, los disipadores internos), verificado sobre el ejemplar. Ec. (5.1) en suelo no cohesivo y (5.2) a (5.4) en cohesivo (pág. impresa 5-1 a 5-7), con las Tablas 5.1 a 5.4; es la hoya **máxima** de los ensayos y **no** incluye la degradación general del cauce. Necesita el suelo del lecho, que es dato del EMS (`material_lecho_salida`): **sin él no se estima** —no se supone un suelo— y se avisa. La duración del caudal pico es dato del estudio hidrológico (`duracion_caudal_pico_min`) y, si falta, el criterio **[A]** `duracion_caudal_pico_socavacion_min` = **360 min** (enmendado el 2026-11-12; era [C] = 30 min). La fuente recomienda 30 min «lacking this knowledge» (num. 5.1.2) y dice en la frase siguiente que en esos 30 minutos se alcanza «approximately 2/3 to 3/4 of the maximum scour depth»: es el extremo **no conservador** —la hoya crece con t— para una profundidad que fija el desplante de un cabezal, y por eso el proyecto elige el techo de la ventana 30–360 (el techo es adopción del proyecto: HEC-14 no da duración máxima). La corrida lo avisa y da al lado la profundidad con 30 min. Con un dato menor de 30 min los exponentes no aplican y la hoya se estima con 30 min como **cota superior**, con aviso. Con caída mayor de 4 alturas, un índice de plasticidad fuera de 5–16 (también el 0) o más de un barril, **no se evalúa** y se avisa; nunca bloquea la fase. Entre dos filas de las Tablas 5.2 y 5.3 la lectura es el criterio **[A]** `lectura_coeficientes_socavacion_hec14` (envolvente de las vecinas). La profundidad se entrega al **desplante del cabezal de salida** («the headwall should extend to a depth equal to the maximum depth of scour», num. 5.1.3), y la **declarada** por un estudio del cauce (`profundidad_socavacion_estimada_m`) **gana** si viene. **Desde qué cota se mide hs no lo dice HEC-14 Cap. 5** (no trae figura; la Figura 10.1 de la poza, otro método, la mide desde la solera de salida: «The riprap floor is constructed at the approximate depth of scour, hs», pág. impresa 10-1): lo fija el criterio **[A]** `referencia_profundidad_socavacion`, por defecto el **fondo del cauce receptor** al pie de la salida —la lectura conservadora para el desplante: con la salida elevada la diferencia es la caída, ~0.7 m en A-01—, vale igual para la profundidad declarada, y la Fase 6 entrega la **cota del fondo de la hoya**.
>
> **Lo que sigue fuera, con su ficha en `docs/decisiones_diferidas.md`:** la poza de enrocado (Sec. 10.1) y los disipadores (Caps. 7 a 9), el aliviadero escalonado de la Lámina N° 04, la Figura 10.3, el diseño del filtro granular (HEC 11 no está en `normas/`) y las dimensiones del revestimiento de entrada (ninguna fuente de `normas/` las da; son geometría del cabezal).
>
> **Corregido (N3 del plan 12, 2026-11-24; dictamen del consultor, 2026-11-24).** El filtro granular ya no está fuera: HEC-11 «Design of Riprap Revetment», en su versión métrica, está en el repositorio de normas (fuente `HEC11`, **[C]**), y HEC-14 le remite la manta de filtro del apron (Sec. 10.2, pág. impresa 10-18). Con el D85 y el D15 del lecho (`material_lecho_salida.D85_m` y `.D15_m`, dato del EMS) la Fase 6 dice, con la Ec. (14) de su Sec. 4.4.1 —que se imprime `D15 grueso / D85 fino < 5 < D15 grueso / D15 fino < 40`—, si la piedra puede ir directo sobre el suelo y qué ventana de tamaños tiene una manta de grava de una capa, con no más de 5 % pasando el tamiz N° 200 y de 150 a 380 mm de espesor; el proyecto admite el 5 de la relación de la izquierda porque el texto dice «a filter ratio of 5 or less» (**lectura del proyecto**, `Interpretacion` de la cita `HEC11.4.4.1#EC_14`). Sin esos datos el filtro granular se declara sin números, como el geotextil sin el pasante, y con un lecho cohesivo no se declara ventana: HEC-11 pide el filtro granular «on noncohesive material» y la vía es el geotextil. El D15 de la piedra es la banda de la Tabla 2 de HEC-11 alrededor del D₅₀ que rige: **lectura del proyecto** (`Interpretacion` de la cita `HEC11.4.2#T2`). El filtro sigue siendo un **requisito declarado**: el geotextil de EG-2013 o la grava de HEC-11, a elección del expediente. Y el espesor de la protección con el receptor alto (Figura 10.3) es `max(2·D₅₀, 0.30 m)`: el piso de 300 mm de la Sec. 4.3 de HEC-11 es **[C] aplicado por analogía** —HEC-14 remite a HEC 11 el tamaño de la piedra, no el espesor, y HEC-11 trata taludes— y no se extiende al apron, la poza ni la regla manual. Fichas N3-01 a N3-04; **esta nota la tiene que ratificar el dueño al integrar.**

---

## Fase 7 — Compatibilidad geométrica

### 7.A Tamizado previo — fija la rasante una sola vez

$$\text{cota rasante} \ \ge\ \max\begin{cases} \text{cota clave} + h_{rec} + e_{paq} \\ \text{cota entrada} + HW + \text{resguardo}(CBR) + e_{paq} \end{cases}$$

Correr el tamizado con el diámetro máximo supuesto **antes** de definir el perfil longitudinal.

> **El sumando `cota entrada` de la segunda condición es una corrección de esta hoja** (`MAT-O6`), no un cambio de criterio. La v8 escribía esa línea como «HW + resguardo + e_paq», mezclando la **carga** HW con las **cotas** de las otras dos —la misma incoherencia de V4, y por la misma razón: las dos condiciones son la misma desigualdad escrita al revés (ver la nota de datum de §5.1). Con el sumando explícito, la equivalencia con V4 es álgebra de una línea: `cota rasante ≥ cota entrada + HW + resguardo + e_paq` ⟺ `cota entrada + HW ≤ (cota rasante − e_paq) − resguardo` = `cota de subrasante − resguardo`, que es V4. El código ya la sumaba (`M7.tamizado_rasante`, término `entrada + HW + resguardo + e_paq`); lo que estaba mal era la hoja.
>
> La **primera** condición no necesitaba corrección: `cota clave`, `h_rec` y `e_paq` son una cota y dos espesores, y el resultado es una cota.

**Altura mínima de relleno sobre la clave:**

| Material | h_rec mínimo | Fuente |
|---|---|---|
| **HDPE/PAD** | **0.30 m** desde la clave hasta la subrasante | [N] EG-2013 508.07, pág. impresa 984 |
| Concreto y TMC | **Lo fija AASHTO LRFD**: Art. 12.6.6.3 «Minimum Cover» y su Tabla 12.6.6.3-1, que tabula la cobertura mínima por tipo de conducto («shall not be less than that specified in Table 12.6.6.3-1»). Transcrita íntegra en el registro; gobierna el criterio `'cobertura_minima_aashto'` | [C] AASHTO LRFD 12.6.6.3, pág. impresa 12-21 — AASHTO no es norma peruana: cubre el vacío que EG-2013 y el Manual dejan, y el criterio que gobierna es `[C]` |

Nota constructiva [N] (EG-2013 508.08, pág. impresa 985): el equipo pesado no circula sobre el conducto antes de que el relleno alcance 0.30 m — exigencia de ejecución, distinta de la cobertura de diseño.

> **Corregido (`DIS-HR-H-RELLENO-MIN`, I2).** La fila de concreto y TMC decía «**No fijado.** Remite al Proyecto, AASHTO M-170M (clases I–V) o ASTM A-807 | [C] norma de producto». Las dos remisiones eran falsas — M 170M es especificación de fabricación y compra (su Nota 1 lo dice) y no da alturas de relleno; A-807 no es la norma que se le atribuía — y «no fijado» no era cierto: lo fija el Art. 12.6.6.3 de AASHTO LRFD (cita `AASHTO_LRFD_9.12.6.6.3#COBERTURA`, verificada), que es el cuerpo normativo que §0.2 adopta de extremo a extremo. Declarar un vacío sobre la fuente que sí trae el dato es el defecto que §0.5 llama el más grave. La página del 0.30 m del HDPE también se corrige aquí: es la impresa 984, no la 982 (`DIS-CN-EG-508-07`, resuelta).

### 7.B Verificación final por punto

- **Longitud** = ancho de plataforma + proyección de taludes, afectada por esviaje
- **Esviaje** siguiendo el alineamiento natural del cauce [N]
- **Pendiente de la alcantarilla:** la del cauce (V2 nunca la restringe). La restricción real es constructiva y de cota del receptor
- **Cotas de entrada y salida** amarradas al perfil del cauce y a la cota de fondo del receptor
- El chequeo devuelve *"no factible → subir rasante X cm"*, nunca un resultado silencioso

> **7.B corre con LA MISMA pendiente que la Fase 4, no con una suya** (`MAT-D9`). «La del cauce» es la regla y sigue siéndolo: es el valor por defecto, `S_cauce` de §1.2. Pero no todos los puntos la usan —la Familia B se dimensiona con el caudal del drenaje longitudinal y la C con el del canal (§2.3), y esos cruces declaran su propia pendiente por la vía de datos externos (`S_conducto`)—, y hasta esta corrección 7.B **no se enteraba**: el HW, las velocidades y el tirante salían de la pendiente declarada, mientras la caída `S·L` y la cota de salida se recalculaban con la del cauce. Dos pendientes en el mismo punto, ninguna marcada como distinta de la otra en el informe. La pendiente viaja ahora dentro del resultado hidráulico (`ResultadoHidraulico.S`) y `M7.compatibilidad_geometrica` la lee de ahí: **ya no es argumento suyo**, de modo que no puede volver a elegirse dos veces.

> **Corregido (`INF-3.2.7`, `INF-5.1.6`, `INF-5.1.18`, T-0, 2026-11-11).** Dos renglones de la lista de arriba dejan de ser prosa y **pasan a criterios declarables**, que crean T-2 y T-6 de la cadena T; aquí no se adelanta ningún valor. **(a) Pendiente del conducto.** «La del cauce (V2 nunca la restringe). La restricción real es constructiva» describía un límite sin nombrarlo. Pasan a ser dos criterios `[A]` de perfil con ventana, **`pendiente_minima_conducto`** y **`pendiente_maxima_conducto`**, con la verificación que los aplica (T-2), y M7 imprime cuál de los tres orígenes de la pendiente adoptada gobernó —la del cauce, la declarada (`S_conducto`) o la mínima/máxima— (T-6). Con ellos la pendiente **nula** deja de ser un dato inválido: el HDS-5 aplica sus procedimientos a barriles horizontales (num. 3.3.4 «Culverts with Horizontal or Adverse Slopes», pág. impresa 3.25 / PDF 107: «they can be reasonably applied to culverts with no slope (horizontal) or an adverse slope»; leído en T-0, sin cita en el registro todavía: la transcribe T-2). **(b) Entrega al receptor.** «Amarradas … a la cota de fondo del receptor» se verifica hoy como `cota_salida ≥ cota_fondo_receptor` (`M7`, G2), sin margen. Pasa a exigir un **desnivel mínimo de entrega**, el criterio `[A]` **`desnivel_minimo_entrega_m`** (T-6): `cota_salida ≥ cota_fondo_receptor + desnivel`. **(c)** y la cota de fondo de ENTRADA, que cuando la columna `cota_fondo_entrada` viene vacía se adopta igual a la del terreno de la plataforma (`origen_cota_fondo_entrada`), pasa a imprimirse como adoptada y a marcar el delta de rasante de 7.A como provisional (T-6). **Hoy el código no tiene ninguno de los tres criterios**: no existe verificación de pendiente mínima ni máxima, `S = 0` se rechaza con `DatoInvalidoError` en M3 y M4, y G2 compara sin desnivel.

> **Corregido (`INF-5.1.6`, `INF-3.2.7`, T-2, 2026-11-11).** La última frase de la nota anterior ya no es cierta en su parte (a): **los dos criterios de pendiente existen** (`pendiente_minima_conducto` = 0.0, ventana 0.0–0.005; `pendiente_maxima_conducto` = 0.10, ventana 0.02–0.10), los aplica **V10** (`M5.v10_pendiente_conducto`; fila nueva de la Fase 5) y `S = 0` se admite en M3 y M4 (nota de §4.2). `M5.limites_de_pendiente()` devuelve el par y es lo que M7 (T-6) lee para decir cuál de los orígenes de la pendiente gobernó. Las partes (b) y (c) las cerró T-6 (nota siguiente).

> **Corregido (`INF-3.3.3`, `INF-5.1.18`, `INF-3.2.7`, T-6, 2026-11-12).** La lista de 7.B queda así, y el párrafo anterior deja de ser cierto en lo que toca a T-6. **(1) Longitud.** «Ancho de plataforma + proyección de taludes, afectada por esviaje» no decía con qué altura se proyecta cada talud, y el código usaba la del eje (rasante − terreno) para los dos. Es el criterio `[A]` **`metodo_longitud_conducto`**, con dos valores: **`por_extremo`** (el del archivo) y `terraplen_simetrico` (la fórmula anterior, conservada como caso particular). Por extremo, el conducto se superpone a la sección transversal **del cruce** —la esviada—, que es lo que el HDS-5 describe con el barril estimado (núm. 2.2.4 b. «Culvert Length» y Figura 2.4, pág. impresa 2.8 / PDF 70, cita `HDS5_3ED.2.2.4#LONGITUD`): un talud a cada lado y la salida más baja que la entrada. **Hasta qué nivel baja cada talud lo elige el proyecto, no la fuente:** la figura del HDS-5 dibuja los taludes muriendo en la cara superior del barril y la Lámina Nº 01 a) del Manual en la coronación de los cabezales; aquí el talud baja desde el borde de la plataforma hasta el **fondo** del conducto en ese extremo —un barril de altura cero—, y la salida queda `S·L` más baja que la entrada, de modo que `L = [ancho + talud·(H_entrada + H_salida0)] / [cos(esviaje) − talud·S]`, con `H` medida desde el borde de la plataforma (la rasante, corregida por `bombeo` o por `peralte` cuando la sección típica los da: DG-2018 núm. 304.05 y 304.06, datos externos opcionales) hasta el fondo de la **entrada**. El proyecto mide al fondo y no a la clave porque la longitud hace falta **antes** de conocer la sección: el HDS-5 dice que el diseño arranca con una longitud aproximada (núm. 3.1.4, pág. impresa 3.9) y manda encajar después la sección elegida (núm. 3.3.5, pág. impresa 3.25: «the length should be close to the approximate length»), que es lo que 7.B hace al imprimir la **longitud entre cabezales a la clave** de la sección adoptada, sin tolerancia —la fuente no la da— y sin sustituir a la del diseño. La longitud al fondo es la **cota superior** y **no es el lado seguro por construcción**: alargar el conducto suma fricción y resta caída, y en A-01 del corredor de referencia el HW de salida es 0.9925 m con la longitud al fondo contra 1.0002 m con la longitud a la clave (7.7 mm menos; sin consecuencia allí, porque gobierna la entrada con 1.042 m). Con el fondo de entrada **adoptado** igual al terreno —que es la cota del terreno en el eje— el método ancla ahí la entrada y carga toda la caída aguas abajo (para un lecho que pasara por esa cota en el eje, A-01 daría 18.638 m y no 18.869); con el fondo medido es exacto. `bombeo` y `peralte` son **excluyentes** en un mismo punto, y su ausencia se avisa. La longitud entre cabezales, que es la de construcción y metrado, la cierra el cabezal por punto (T-7a). **(2) Esviaje.** El factor es `1/cos(esviaje)`, con el ángulo medido desde la **normal** al eje de la vía (HDS-5 núm. 5.4.1, pág. impresa 5.12). El criterio `[A]` **`esviaje_max_grados`** pasa a tener valor, **45°** (ventana 45°–60°), por analogía con el máximo práctico del esviaje de **embocadura** del HDS-5 (núm. 5.4.2, pág. impresa 5.13), que coincide con el del barril cuando el cabezal va paralelo a la vía; superarlo es **aviso** (verificación G3) y no bloqueo, porque el esviaje es un dato de entrada y el Manual admite acondicionar el cauce (núm. 4.1.1.3.2, pág. impresa 71). **(3) Pendiente.** M7 resuelve una vez la pendiente adoptada (`M7.pendiente_adoptada`, antes de la Fase 4) y la memoria imprime su origen en el paso 7.B.1: la **declarada** (`S_conducto`), que no se recorta; el **extremo de la banda** de T-2 (`pendiente_minima_conducto` / `pendiente_maxima_conducto`, leída con `M5.limites_de_pendiente()`) cuando la pendiente del **cauce** lo traspasa; o la del cauce. **El reparto con V10:** M7 acota la pendiente del cauce y V10 juzga la que quedó, de modo que en la corrida V10 sólo se incumple con una pendiente declarada. Acotar no resuelve la obra y se **avisa**: con la máxima, el conducto queda más tendido que su cauce y el desnivel `(S_cauce − S)·L` —impreso en el paso 7.B.4— pide una estructura de caída o de disipación que este cálculo no dimensiona, y V2b lo juzga según `regimen_v2b`; con la mínima, la salida queda bajo el cauce natural y la juzga G2. Con los valores de archivo (0.0 y 0.10) ningún punto del corredor de referencia cambia de pendiente. **(4) Cotas.** La cota de salida es `cota_entrada − S·L` y G2 verifica `cota_salida ≥ cota_fondo_receptor + desnivel`, con el criterio `[A]` **`desnivel_minimo_entrega_m`** = **0.0 m** (ventana 0.0–0.30 m): la entrega a nivel del fondo del receptor. **Ninguna fuente da ese desnivel** —el núm. 4.1.1.3.3 del Manual exige que la pendiente no altere la erosión y la sedimentación, sin cifra y sin mencionar la entrega; su Lámina Nº 01 tipifica las ubicaciones sin acotarlas—, y no es conservador en un solo sentido: una salida elevada descarga en caída. El remanso del receptor no se cubre con él sino con el TW de §1.3. **(5) Cota de entrada.** Cuando la columna `cota_fondo_entrada` trae el fondo medido, gana; cuando falta, rige `origen_cota_fondo_entrada` y la memoria avisa —«fondo de entrada adoptado igual al terreno de plataforma: medir en el cauce»— y marca como **provisional** el delta de rasante de 7.A. Todo lo anterior se imprime como pasos con fórmula sustituida (7.B.1 a 7.B.5, G2 y G3).

**Acoplamiento circular declarado:** rasante → paquete estructural → subrasante → CBR → resguardo → V4 → rasante. Se corta fijando la rasante en 7.A y congelándola.

> **Corregido (`T11-03`, T-11, 2026-11-13; hallazgo H4 de su auditoría adversarial).** El renglón «El chequeo devuelve *"no factible → subir rasante X cm"*, nunca un resultado silencioso» se cumplía sólo en 7.B, sobre la sección **ya adoptada** (`M7.tamizado_rasante` → G1). Cuando el bucle de las Fases 4 y 5 no llega a adoptar ninguna porque el escalón siguiente del catálogo **no cabe bajo la subrasante** —su clave física queda a nivel de la subrasante o por encima, y V7 no tiene relleno que pesar—, que es como termina todo punto al que una verificación no le cierra en ningún diámetro, el punto salía «no factible» **sin X** y con un «dato inválido en `cota_subrasante`» por motivo, sobre una cota que nadie había tocado. Desde esta corrección sale **no factible por rasante** (`MD.disenar_material`, `MD._resumen_por_rasante`), con el motivo del escalón anterior y el del que no cabe (su cota de clave y la de subrasante), y **X es el del tamizado de 7.A para ese escalón**, con la rasante, el paquete y el CBR del CSV congelados —el acoplamiento sigue cortado donde este apartado lo corta: la rasante no se mueve ni se itera desde el bucle—. **Sólo se da cuando es geometría pura**: el escalón cumple todo lo que la Fase 5 le evaluó —V4 incluida, que es la segunda condición de 7.A escrita al revés— y gobierna la **primera** condición, `cota clave + h_rec + e_paq`, que no lleva el HW dentro. Es **cota inferior para ese escalón**, no el remedio verificado del punto, y el motivo lo dice: con la rasante nueva la corrida se repite, porque a ese escalón le faltan V7 y las verificaciones que la siguen en la tabla (V8, V9 y la Fase 8), la longitud y el HW cambian, y los escalones menores se reevalúan con más relleno. Si el escalón que no cabe además incumple algo —el alivio cuyo V2 no cierra en ningún diámetro—, **no hay X** y el motivo dice por qué: subir la rasante hasta darle cabida no lo haría cumplir. Con el fondo de entrada adoptado igual al terreno, X es además **provisional**, como el de 7.B (nota de T-6, punto 5). Y un dato **inválido** del punto que la Fase 5 detecta (el caudal del evento extremo menor que el de diseño) ya no sale como «no factible»: sale como dato inválido, con su campo, cuando detuvo un escalón que cumplía lo demás o a todos los candidatos (`MD._exigir_datos_validos`; no alcanza al dato inválido que M3 o M4 rechazan antes de la Fase 5, que sigue saliendo como material «no evaluable»).
>
> **Addendum VE-6 (decisión del consultor Fable por delegación del dueño, 2026-11-20).** X también se da cuando el escalón que no cabe incumple **sólo V4** y gobierna el **control de entrada**: es el delta de la segunda condición de 7.A (`cota entrada + HW + resguardo + e_paq`) con el HW de ese escalón, que bajo control de entrada no depende de la longitud, y es **cota inferior** para ese escalón (con la rasante nueva la longitud crece y el HW gobernante no baja del de entrada). Bajo **control de salida** no se da: su HW cambia con la longitud y el delta exigiría iterar 7.A con 7.B (`MD._delta_de_7A`, ficha VE6-34). El texto de arriba no se reescribe: describe el alcance de T11-03.

---

## Fase 8 — Verificación estructural del conducto

**Sin catálogo de proveedor.** La selección se hace contra las **normas de producto**, coherente con la decisión de neutralidad comercial de §3.2:

| Material | Norma que define clases / calibres por altura de relleno |
|---|---|
| Concreto reforzado | **AASHTO M-170M** — clases I a V |
| TMC | **ASTM A796/A796M** (práctica de diseño estructural: el calibre sale de su procedimiento, §7 a §10, y se elige de sus Tablas 2 a 35; cobertura mínima §11) — con **ASTM A760/A760M = AASHTO M 36** como norma de producto |
| HDPE | **AASHTO M294** + AASHTO LRFD Sec. 12 (M 294-11 num. 1.4 lo escribe así: excluye camas, relleno y carga de cubierta y remite el diseño estructural a LRFD Sec. 12 — verificado en N2 sobre la traducción no oficial de `normas/`, afirmación negativa `SIN_CLASE_POR_ALTURA_M294_TRAD`) |

> **Corregido (`DIS-HR-A807`, N1).** Esta fila decía «**ASTM A-807 / AASHTO M36** — calibre según altura», y desde I2 llevaba la remisión cuestionada al pie sin fuente contra la que corregirla. N1 incorporó ASTM A796/A796M-13 a `normas/` y la leyó entera (verificación por imagen renderizada: su capa de texto llega duplicada). Tres cosas, cada una con su cita: (1) **A-807 no es la norma del calibre**: es una práctica de **instalación** — el num. 22.1 de A796 manda que la construcción e instalación «shall conform to Practice A798/A798M or A807/A807M», y es la única mención de A807 en las 20 páginas con contenido del ejemplar —la impresa 1, con la lista de normas referenciadas del num. 2.1, falta— (`ASTM_A796.22.1`); es exactamente para lo que 507.05/.06/.08 del EG-2013 la invocan. (2) **El calibre lo fija A796, pero no en una tabla por altura**: el espesor es la *salida* de su procedimiento (presión de diseño, empuje, área de pared requerida con SF = 2, pandeo, costura, factor de flexibilidad) y se *selecciona* de las Tablas 2 a 35 de propiedades seccionales «equal to or greater than the required wall area (A)» (`ASTM_A796.8.1.1.2#SELECCION`); las «tablas de calibre por altura de cobertura» de la práctica norteamericana son derivadas por fabricantes y no están en la norma (afirmación negativa `SIN_TABLA_CALIBRE_POR_COBERTURA_A796`, con su ámbito barrido). El único cruce espesor/cobertura de A796 va al revés: cobertura mínima de 600 mm si el espesor es menor de 1.32 mm, y 300 mm en todo caso (`ASTM_A796.11.1#PISOS`). (3) La mitad «AASHTO M36» de la fila era correcta como **norma de producto** — A796 §17.1 remite los materiales a A760/A760M, que es M 36 en doble designación (`ASTM_A796.17.1`) — y falsa como fuente del calibre. Consecuencia para los ítems 1-2 de abajo: para el TMC no hay «tabla» que transcribir; hay un **procedimiento** que implementar, y `clases_producto_por_relleno` lo declara así. Las siete tablas SI de propiedades seccionales de las corrugaciones del catálogo (Tablas 3, 5, 7, 9, 11, 15 y 17) están transcritas enteras en el registro como insumo de ese procedimiento, con los límites del factor de flexibilidad de cada perfil (§10.2 a §10.6). La cabecera de la columna («Norma que define clases / calibres por altura de relleno») y los ítems 1-2 se conservan tal cual por la regla de edición quirúrgica, y se leen con esta nota: para el TMC la «norma que define el calibre» lo define por procedimiento, y «seleccionar el calibre según la altura real de relleno» es correrlo, no leer una fila.

1. Seleccionar clase o calibre según la altura real de relleno del punto.
2. Verificar que esa altura cae en el rango admisible de la clase.
3. **Flotación (V7)** — obligatoria con NF a 1.4 m. *Corregido (`VE2-01` (2), dueño, 2026-11-18): el nivel de agua de diseño con que se evalúa no es el NF de 1.4 m; lo especifica o aprueba el Propietario (Manual de Puentes núm. 2.4.3.8.1, pág. impresa 113) y es el criterio [A] `nivel_agua_diseno_v7` (ver la nota bajo la tabla de la Fase 5).*
4. **Cama de apoyo y relleno lateral según EG-2013** (8.1). En estructuras flexibles el relleno lateral **es parte de la estructura**.
5. **Diferir al expediente** la verificación detallada: rigidez de anillo, pandeo y resistencia de costura por AASHTO LRFD Sec. 12 (que el Manual de Puentes **no incorpora**), o clase D-load con factor de cama.

Para el **marco de concreto** del canal de 2.75 m no aplica la simplificación: diseño completo por AASHTO LRFD Sección 5.

> **Corregido (`INF-3.3.5`, T-5, 2026-11-12).** Los ítems 1, 2 y 5 de arriba ya no se difieren: el programa **los calcula** (`M8_estructural`), y el ítem 5 se lee con esta nota hasta que se reescriba. Lo que decide si la combinación material / diámetro / plancha / clase **existe** corre también a **nivel de perfil**, como verificaciones `F8.*` de la tabla de la Fase 5 —igual que la flotación del ítem 3 ya corría como V7—, detrás de V9 y solo si todo lo anterior cumple; lo que no decide la existencia —la cama de apoyo del ítem 4 y la demanda del marco— queda para el expediente. Por material: **(a) concreto reforzado**, la clase por el **método indirecto** de AASHTO LRFD 12.10.4.3 (estado límite de servicio, sin γ ni φ): D = [(W_E + W_F)/B_FE + W_L/B_FLL]/S_i contra la D-load de 0.3 mm de la clase, con la instalación estándar [A] `'instalacion_estandar_concreto'` (valor de archivo Tipo 3, la instalación que la compactación exigida por el EG-2013 506.07, 506.10, 502 y 205.12 corresponde, leída contra la Tabla 12.10.2.1-1 —lectura del proyecto, con la condición que la ficha declara—; el **Tipo 4**, que no exige compactar y es la cota conservadora, está **dentro de la ventana** y la Fase 8 imprime al lado la D-load, la clase y el relleno máximo que saldrían con él). **De las cinco D-load de M 170M el ejemplar de `normas/` deja leer solo la de la Clase II, 50.0 N/m/mm** (Tabla 2, pág. M 170M-5, por imagen): un tubo que pida más **bloquea el punto** con `DatoFaltanteError` nombrando las clases que la norma tabula para ese diámetro y hay que transcribir de un ejemplar legible (M 170M vigente o ASTM C76M), sin completarlas de memoria ni subir de diámetro para esquivarlas. **(b) TMC**, el calibre por **AASHTO LRFD 12.7.2** (factores de carga y resistencia): empuje T_L = P_FD·S/2 + P_FL·C_L·F_1/2, área de pared con pandeo (12.7.2.3/.4), costura longitudinal (12.7.2.5) y factor de flexibilidad (Tabla 12.5.6.1-1), con una **progresión de plancha** dentro de la corrugación adoptada desde el mayor de la plancha adoptada y del **espesor mínimo de la Tabla 507-01 del EG-2013** (pág. impresa 970: 2.00 mm en 0.90 m, 2.50 en 1.20, 3.00 en 1.50, 3.30 en 1.80 m), que esta hoja no nombraba; ASTM A796 —que es de **tensiones admisibles**— se imprime solo como **contraste** y nunca se mezcla con un γ de LRFD. La costura se verifica con la resistencia **remachada** de la Tabla 5 de A796 (valor de archivo de `'fabricacion_tmc'`: la simple, la más débil tabulada), y el resultado **avisa** que el EG-2013 507.02 a) describe tubería **empernada**, cuya costura no tiene resistencia tabulada: declararla detiene la Fase 8 pidiendo la del fabricante. **(c) HDPE**, por **AASHTO LRFD 12.12**: empuje, pandeo general (con el módulo de la vida de diseño, como manda 12.12.3.3), deflexión de servicio y factor de flexibilidad (12.12.3.6), con el **perfil que declare el fabricante** (`'perfil_hdpe_fabricante'` [A], opcional y sin valor por defecto) y el área efectiva que el ensayo de compresión de M 294 núm. 7.7 garantiza al producto. **Sin el perfil del fabricante el HDPE queda «no verificado con un producto real» y no se adopta**: el programa calcula con el perfil mínimo de la Tabla A12-11 solo como cota inferior —AASHTO C12.12.3.2 dice que esos mínimos «are not meaningful for design»— y se detiene pidiéndolo. El relleno es el **granular** que el EG-2013 508.02 d) exige para la cama y la sujeción lateral, leído como la columna `Si-95` de la Tabla 12.12.3.5-1. **(d) Marco**: la **demanda** de la losa superior en kN·m/m (12.11.2.2.1), y el diseño del pórtico sigue diferido al expediente como dice el párrafo de arriba. En los tres tubos la carga es la de tierra sobre la altura **real** de relleno (subrasante menos clave física) más el paquete estructural (rasante menos subrasante), y la **carga viva HL-93** del Manual de Puentes (2.4.3.2.2) distribuida por el relleno según AASHTO LRFD 3.6.1.2.6 [C] —que el Manual no trae—, con el IM de componentes enterrados (2.4.3.3.2); gobierna el vehículo (camión o tándem) de **mayor efecto** sobre el conducto, no el de mayor presión; pasados 8.0 ft de relleno que además superan la luz la fuente **permite** despreciarla y el proyecto la **conserva** (`'carga_viva_bajo_relleno_alto'` [A]); con menos de 2.0 ft de relleno sobre un tubo de concreto o un marco, o 1.0 ft sobre uno flexible, el método no vale y la Fase 8 se detiene como «método no evaluable» (diferido a nivel de perfil). Cada resultado imprime además el **relleno máximo** de lo elegido. Lo que sigue sin verificarse, con su razón, lo lista `M8.verificacion_diferida_estructural`. **El ítem 5 de arriba sigue diciendo «Diferir al expediente»:** quien lo lea sin esta nota diseñará como si la Fase 8 no verificara nada.

### 8.1 Cama de apoyo y relleno lateral — EG-2013 Sección 500

| Material | Cama de apoyo | Sujeción / relleno lateral | Numeral |
|---|---|---|---|
| **Concreto simple** | Concreto Clase F (f'c = 14 MPa), ≥ 15 cm | Clase F hasta ≥ **1/4** del diámetro exterior. Relleno Sec. 502 ≥ 95 % MDS | 505.03/.07/.10/.11, págs. 950-951 |
| **Concreto reforzado** | Subbase granular (Sec. 402) ≥ 15 cm, ≥ 95 % | Subbase hasta ≥ **1/6** del diámetro exterior. Relleno Sec. 502 | 506.03/.07/.10/.11, págs. 959-960 |
| **TMC** | Subbase granular ≥ 15 cm, ≥ 95 %, con arena suelta de 12 mm | Capas de 15–20 cm: ≥ **90 %** en base y cuerpo, ≥ **95 %** en corona | 507.06/.07/.08, pág. 970 |
| **HDPE/PAD** | **Arena gruesa**, capas de 15 cm, espesor 15–30 cm (30 en roca o suelo blando) | Capas alternadas y simétricas de 15 cm a > **95 %**; los 30 cm superiores a ≥ **100 %**. **Prohibida la anegación** | 508.05/.07, págs. 981-982 |

Partidas independientes: 505.A, 506.A, 507.A/B, 508.A.

---

## Fase 9 — Cabezal y aletas

> **Corregido (`INF-5.1.15`, `INF-3.4.1`, `INF-3.4.2`, T-0, 2026-11-11).** Esta fase está escrita para **un** cabezal, sin decir de qué punto, y el código la siguió al pie de la letra: la Fase 9 es «del proyecto» —una sola `GeometriaCabezal` para todo el corredor, también para el marco de la Familia C, mientras el nivel freático que entra en sus empujes sí es el de cada punto—, el predimensionamiento es un criterio vacío (`predimensionamiento_cabezal`) y **las aletas no existen**: no hay ni función ni tipo, solo el criterio `angulo_aletas`, también vacío. Desde T-0 esta hoja pide otra cosa, y la implementa T-7 de la cadena T en tres pasos: **el cabezal es POR PUNTO** —cada alcantarilla dimensionada tiene el suyo, con su D o B×H, su HW de diseño, su cota de fondo, su altura de terraplén y su NF— **y tiene aleros** con geometría propia (ángulo, longitud, alturas inicial y final), coherentes con la embocadura adoptada en §4.2: si la embocadura pasa a ser con aleros, k_e y la carta de control de entrada cambian con ella, que es la frase «ambas decisiones deben moverse juntas» de §9.1 llevada a su consecuencia (T-7a); la estabilidad se **ensambla** por punto en un solo marco de verificación —hoy M9 mezcla factores de carga LRFD con factores de seguridad globales de E.050 sin decir si las cargas son factoradas o de servicio (`INF-5.1.5`)—, y **qué marco rige lo decide el dueño del proyecto**, no esta hoja ni el prompt (T-7b); y el armado o la alternativa ciclópea (T-7c). **Hoy** nada de eso está: §9.2 a §9.4 siguen describiendo las piezas —cargas, cadena sísmica, factores, cuantías— que M9 implementa como biblioteca sin ensamblar, y siguen valiendo como tales.

> **Corregido (`INF-4.1`, `INF-4.2`, `INF-4.3`, `INF-5.1.15`, T-7a, 2026-11-12).** El primer paso de los tres está hecho: **el cabezal es POR PUNTO y tiene aleros.** Cada punto dimensionado tiene dos cabezales (entrada y salida) cuya geometría propone `M9.predimensionar_cabezal` con las reglas declaradas de `predimensionamiento_cabezal` [A] —que deja de ser un vacío y guarda las reglas, no una geometría única— sobre lo que las fases 4, 6 y 7.B ya resolvieron: coronación = max(clave exterior + recubrimiento + bordillo, nivel de agua + resguardo); desplante ≥ **0,80 m** (E.050 Art. 26.2, **[N→] por analogía** desde las correcciones de la auditoría: ver la nota de §0.1) y, a la salida, bajo el fondo de la hoya de socavación de la Fase 6 con **2.0 ft** de margen (AASHTO LRFD 12.6.5, [C]); tipo gravedad ciclópeo hasta 2,0 m y voladizo armado por encima; espesores, zapata (con el mínimo de **300 mm** de E.060 22.7.4 en el ciclópeo, [N]), longitud del muro, aleros y losa de entrega con dentellón (0,80 × 0,40 m de la Lámina Nº 04, por analogía, [N→]). Cada dimensión se imprime como «propuesta por regla», «declarada» (`--datos-externos`, `cabezal_declarado`) o «derivada de dimensiones declaradas», y la compatibilidad con el conducto y los mínimos con número son verificaciones (CB1 a CB7). La **embocadura** del punto es `embocadura_cabezal` [A] (con aleros) y `angulo_aletas` [A] (45°; 30° si el esviaje supera 30°), y se resuelve antes de la Fase 4: con **tubo** la Tabla C.2 agrupa «Headwall or headwall and wingwalls» y las Cartas 1 a 3 no separan aleros, de modo que nada hidráulico se mueve; con **marco**, la carta y la fila de k_e declaradas tienen que ser de la banda de ángulo del cabezal o el punto se detiene. Tres discrepancias con la especificación de la cadena, declaradas en el punto de uso: la longitud del alero lleva un **coseno**, no sen α —α se mide con la prolongación de la pared del barril (ΘW del HDS-5, List of Symbols, pág. xix), y con esviaje θ los dos aleros miden distinto, (h0 − H_f)·talud/cos(α ∓ θ), porque el talud baja perpendicular a la vía (corrección H1 de la auditoría)—; la rama «60° en caja receptora» no se adopta (la Lámina Nº 02-A dibuja la caja receptora sin aleros); y el espesor mínimo de 200 mm de E.060 14.5.3.2 no se aplica (es del método empírico de muros de carga). Lo que falta de esta fase es la estabilidad en un solo marco (T-7b) y el armado (T-7c); y a expediente la Fase 9 por punto solo corre donde el punto se dimensiona, cosa que hoy impiden tres capas —el criterio vacío `remanso_derecho_via`, el método de remanso que V5 no tiene y el TR y el caudal del evento extremo de V8— (ficha T7A-01).

> **Corregido (`INF-4.4`, `INF-4.5`, `INF-5.1.5`, T-7b, 2026-11-13). LA ESTABILIDAD SE ENSAMBLA, Y EN DOS MARCOS QUE NO SE CRUZAN.** Hasta T-7b esta fase daba los factores de carga del marco de estados límite (§9.2) junto a una tabla de factores de seguridad de E.050 (§9.3) sin decir qué cargas recibe cada verificación, y ninguna corrida las ensamblaba. **Decisión del dueño del proyecto** sobre el dictamen del verificador normativo: **rige el marco LRFD de AASHTO 11.6** —cargas factoradas contra resistencias minoradas, y la **excentricidad** de la resultante en lugar del volteo (C11.6.3.3)—, coherente con §0.2, y la verificación por **factores de seguridad de E.050 se calcula en paralelo sobre cargas de servicio y se imprime al lado**; cuál decide lo declara `marco_estabilidad_cabezal` [A] (`lrfd_rige_asd_informa` de archivo; `asd_rige_lrfd_informa` y `envolvente_de_los_dos` en la ventana), y lo que falle en el marco que no rige sale como **aviso**, no como incumplimiento. **Ningún factor de seguridad se compara nunca con una carga factorada ni una resistencia minorada con una carga de servicio.** Que el cabezal de una alcantarilla se calcule como muro de semigravedad en voladizo es **hipótesis de modelación del proyecto**: ni la Sección 12 de AASHTO ni norma peruana alguna prescriben el marco de estabilidad de un cabezal; y E.050, que es de edificaciones, entra **por analogía `[N→]`**. Lo que el ensamble hace, por cabezal (entrada y salida de cada punto dimensionado) y por condición (estática y sísmica), `M9.ensamble_estabilidad`:
>
> - **Cargas sin factorar con su brazo**: DC (pantalla y zapata), EV (relleno sobre el talón), EH (empuje activo de **Coulomb** sobre el plano vertical del extremo del talón, **descompuesto** en horizontal y vertical —cierra `EXT-7-04`—), LS (h_eq de §9.2, con su empuje y su peso sobre el talón), WA (empuje hidrostático y subpresión) y, bajo sismo, el incremento de Mononobe-Okabe y la inercia del muro y del relleno sobre el talón.
> - **Los cuatro ángulos dejan de detener el caso estático**: φ es del ensayo del relleno (`phi_relleno_trasdos`, sin valor: es lo único que detiene); δ = 0.67·φ (`fraccion_delta_sobre_phi_trasdos` [C], AASHTO C3.11.5.3) salvo que se declare; **i sale de la geometría de cada cabezal** —el relleno sube con el talud del terraplén y se quiebra en el borde de la plataforma, regla del talud quebrado de la Figura C3.11.5.8.1-1 de AASHTO por analogía (`regla_pendiente_relleno_trasdos` [A])—; β = 0. **Corregido (cierre de T-7b, H4):** la regla de archivo es ahora la **cuña de tanteo** de Coulomb por el método de Culmann con la superficie **real** del relleno, estática y pseudoestática (AASHTO 3.11.5.3, 3.11.5.8.1 y C11.6.5.3), que es lo que la fuente pide para un relleno que se aparta del talud uniforme; la pendiente equivalente 2H queda como contraste y alternativa barrible (en A-01 subestima el empuje estático del 7 al 11 %), y con la cuña la condición sísmica **da cifra** también con k_h = 0.50.
> - **El agua una sola vez** (la desviación que el código declaraba en `HIPOTESIS_EMPUJE_BAJO_NF` —peso total más hidrostática entera— queda cerrada): bajo su nivel el suelo empuja con su peso **sumergido** y el agua aparte (AASHTO 3.11.3). Hasta dónde sube lo declara `drenaje_trasdos` [A]: `drenado` de archivo —el freático natural de la columna `NF_profundidad_m`, que **se mide bajo el terreno natural del cruce** (`cota_terreno`) como en el resto del programa y no bajo el pie de cada cabezal (corregido en el cierre de T-7b, H1), y con aviso de que no contempla el desembalse rápido tras la avenida; adoptarlo **compromete** el filtro y los lloraderos en los planos y su mantenimiento— o `sin_drenaje`, que se **declara** cuando el drenaje no puede darse —agua hasta la superficie del relleno **retenido** contra el trasdós, nunca por encima del muro (corregido en el cierre de T-7b, H6)— (*corregido el 2026-11-20: decía `sin_drenaje` de archivo, ver la nota al final de este bloque*).
> - **Marco LRFD**: Resistencia I con γ máximos (portante) y con los mínimos de lo que estabiliza (excentricidad y deslizamiento); Evento Extremo I en los dos casos del núm. 2.8.1.1.14.1. Factores de resistencia de la Tabla 10.5.5.2.2-1 de AASHTO (0.45 / 0.80 en suelo friccionante) o de la Tabla 11.5.7-1 (0.55 / 1.0), según `fila_phi_estabilidad_cabezal` [A]; **bajo sismo, 0.8 en el portante y 1.0 en el deslizamiento** (Art. 11.5.8: no es «φ = 1.0» a secas). Capacidad portante nominal por AASHTO 10.6.3.1.2a sobre el ancho efectivo B − 2e, o la del EMS si la entrega.
> - **Marco ASD**: todas las cargas con factor 1 y los FS de la tabla de §9.3.
> - **Bajo sismo**, la excentricidad de la resultante —la «sexta fila» de §9.3— es la fila E2 del marco LRFD con `gamma_EQ` [A] = 0.5 (cierra `EXT-7-02`), y Mononobe-Okabe se usa solo dentro de su dominio (AASHTO 11.6.5.3: φ ≥ i + arctan[k_h/(1 − k_v)] y relleno no saturado); fuera de él el ensamble **no da cifra** (`MetodoNoEvaluableError`). Con k_h = 0.50 —el de archivo, sin la reducción por desplazamiento— el dominio exige φ ≥ i + 26.6°, que un relleno granular con talud detrás no alcanza: la condición sísmica queda entonces no evaluable hasta que el Propietario declare `factor_muro_eleccion` o se haga un análisis externo. *(Superado, 2026-11-20: desde la cuña de tanteo de archivo (cierre de T-7b, H4) y VE-3.14 la condición sísmica da cifra y, sin la reducción, no cumple; ver la nota `VE3-20` de la §9.2.)*
> - **E4 y E5** (estabilidad global y del talud) se **imprimen como diferidas al expediente con el EMS**; no son un cumplimiento.
> - **El régimen del cabezal** (cierre de T-7b, H7): se calcula como muro que **cede** (`regimen_cabezal` [A] = `cedente`, la hipótesis de los métodos de 11.6.5.3); `no_cedente` está en la ventana y detiene la estabilidad (las presiones de muro rígido de 11.6.5.4 no están implementadas), y las solicitaciones para T-7c llevan marcado su coeficiente y el K0 de referencia.
>
> El suelo de fundación entra por punto (`suelo_fundacion` en `--datos-externos`) o por el criterio de corredor `c_phi_fundacion`, que sigue sin valor. Las solicitaciones factoradas de la pantalla, la zapata y los aleros quedan en `EstabilidadDelCabezal.solicitaciones` para el armado (T-7c). **Y la Fase 9 ya es alcanzable a nivel de expediente**: con V5 y V8 declarados (ver la Fase 5) el punto se dimensiona y llega al cabezal.

> **Corregido (`VE3-21`, dueño, 2026-11-20).** La viñeta «El agua una sola vez» de este bloque decía que el valor de archivo de `drenaje_trasdos` era `sin_drenaje` y que la presión del agua «solo se reduce si el drenaje se declara». Es la excepción de la norma escrita como regla: AASHTO LRFD 9.ª ed., 11.6.6 «Drainage», pág. impresa 11-35 (PDF 1504), dice «Backfills behind abutments and retaining walls shall be drained or, if drainage cannot be provided, the abutment or wall shall be designed for loads due to earth pressure, plus full hydrostatic pressure due to water in the backfill». Desde VE-3.16 (decisión del dueño del 2026-11-18) el valor de archivo es **`drenado`**, y con él el agua del relleno bajo sismo es la del freático del punto, que el proyecto toma como el nivel medio que C11.6.5.3 recomienda (comentario, pág. impresa 11-31, PDF 1500: «The time-averaged mean groundwater elevation should be used when assessing groundwater effects»). `sin_drenaje` sigue en la ventana y se declara cuando el drenaje no puede darse; declarado, el sismo se evalúa con el relleno lleno hasta su superficie y no con el nivel medio (diferido en la ficha VE3-21). Adoptar `drenado` obliga a dibujar y mantener el filtro y los lloraderos: C11.6.6 advierte que los lloraderos solos no aseguran el drenaje, y uno tapado devuelve el caso `sin_drenaje`. Mientras esta hoja dijo `sin_drenaje` de archivo la discrepancia estuvo reportada en la ficha VE3-21 de `docs/decisiones_diferidas.md`; con esta corrección queda cerrada.


### 9.1 Condición normativa

EG-2013 Sección 503 (Concreto Estructural), num. 503.01, pág. 905, describe el suministro de concreto para *"estructuras de drenaje, muros de contención, cabezales de alcantarillas, cajas de captación, aletas, sumideros..."*.

**Precisión:** los cabezales **no tienen partida con numeral propio**; se pagan bajo el volumen de concreto estructural (Sec. 503) y el acero (Sec. 504). Que aparezcan nominados en 503.01 confirma que son elemento estándar de terminación, pero el argumento es más débil que "existe una partida específica".

**Geometría de embocadura:** tubo a ras del muro (*square edge*), coherente con las constantes HDS-5 adoptadas en §4.2. Ambas decisiones deben moverse juntas: cambiar el detalle obliga a cambiar las constantes.

> **Precisado (T-7a).** Desde T-7a el detalle es por punto y lleva aleros (`embocadura_cabezal`, `angulo_aletas`, [A]). Para el tubo eso no cambia las constantes: la fila de k_e es la misma («Headwall or headwall and wingwalls», 0,5) y la carta también. Para el marco, «moverse juntas» es una puerta: `M9.verificar_coherencia_embocadura_cajon` exige que `embocadura_cajon` y `ke_entrada_cajon` sean de la banda de ángulo del cabezal.

### 9.2 Cargas — AASHTO LRFD vía Manual de Puentes [N]

**Combinaciones:** AASHTO LRFD Sec. 3.4.1 — Resistencia I, Servicio I, Evento Extremo I (num. 2.4.5.3, págs. 140-143). Sus **factores** están transcritos en el propio Manual, Tablas 2.4.5.3.1-1 y 2.4.5.3.1-2, pág. impresa 143: son `[N]`, no un vacío (`NOR-PUE-04`).

**Carga viva:** **HL-93** (num. 2.4.3.2.2.1, págs. 103-104).

**Sobrecarga en el trasdós** (num. **2.4.2.2** «Cargas de Suelo: EH, ES, y DD», **pág. impresa 102**): con tráfico a distancia horizontal ≤ H/2 desde la parte superior de la estructura, se añade sobrecarga vertical **no menor que la equivalente a 0.60 m de relleno**. Presión horizontal = γ · h_eq · k_a. **En un cabezal bajo terraplén vial siempre aplica**, salvo que se diseñe una losa de aproximación, que el propio numeral exime; este expediente no proyecta ninguna.

> **Corregido dos veces (`NOR-PUE-01`, `NOR-PUE-02`, `MAT-D5`, `MAT-O1`, `MAT-X1`; conflicto #4 del plan de correcciones).**
>
> **El numeral.** Esta hoja citaba el num. 2.1.4.3.9, pág. 91. Ese numeral existe y se titula **«Aparatos de Apoyo»**: va de la conexión entre superestructura y subestructura, y no contiene la palabra «sobrecarga», ni «trasdós», ni el valor 0.60. El texto real está en el **2.4.2.2**, pág. impresa 102. El numeral falso estaba propagado a seis puntos del repositorio.
>
> **El valor.** El 0.60 m es un **piso** —el Manual escribe «no menor que»—, no un valor de diseño, y el Manual **no transcribe** las tablas de altura de suelo equivalente de AASHTO: su traducción de la Sec. 3.11 se corta en el empuje pasivo k_p. El valor lo tabula **AASHTO LRFD 3.11.6.4** (pág. impresa 3-151) por altura del muro, con interpolación lineal obligatoria, y para un cabezal de 2.0 m con tráfico perpendicular da **1.12 m** — 1.87 veces el 0.60 adoptado, con γ_LS = 1.75.
>
> **Cómo se resuelve.** Los dos rigen y gobierna el mayor (regla del mayor de §0.2): `h_eq = max(0.60 m, h_eq_AASHTO(altura, orientación, borde))`. **Cuál de las dos tablas de AASHTO aplica depende de la orientación del muro respecto del tráfico**, que es un dato de sitio de este expediente y **está declarado como pendiente**: mientras no se declare, el cálculo se detiene. Tres matices de la fuente que hay que conservar: AASHTO ofrece **dos binomios acoplados** (estribo+perpendicular, muro+paralelo) y no un eje libre de orientación —aplicar la Tabla ‑1 a un cabezal es analogía declarada—; **ninguna frase del articulado reparte las dos tablas**, lo hacen sus títulos y el comentario C3.11.6.4; y el umbral de distancia es **1.0 ft = 0.3048 m exactos**, no 0.30 m.

**Empuje de tierras:** activo, con el **Ka de Coulomb** del Manual de Puentes, num. **2.4.4.1.5.3** «Coeficiente de Empuje Lateral Activo, ka» (3.11.5.3 AASHTO), ecs. 2.4.4.1.5.3-1 y -2, págs. impresas **135-136** (PDF 136-137: el numeral y las dos ecuaciones arrancan en la 135; la figura de simbología y la Tabla 2.4.4.1.5.3-1 de δ están en la 136), que con talud del relleno β = 0, fricción muro-relleno δ = 0 y trasdós vertical (θ = 90°) **se reduce a tan²(45 − φ/2)**, la forma que esta hoja escribía. **Empuje hidrostático y subpresión:** con NF a 1.4 m no es opcional.

> **Corregido (`EXT-M-06`, EXT-0).** Esta hoja escribía «Ka = tan²(45 − φ/2)»
> sin decir de dónde sale, y el código la seguía: el empuje estático y la
> sobrecarga del trasdós iban con Rankine (`ka_rankine`) mientras el incremento
> sísmico iba con Mononobe-Okabe, que es Coulomb con aceleración — dos familias
> de coeficiente sobre el mismo muro, decisión declarada en los docstrings de
> `empujes_trasdos` y `ka_rankine` pero no autorizada por ninguna fuente. La
> fuente primaria del marco elegido en §9.1 es el Manual de Puentes y su
> coeficiente activo es el de Coulomb (verificado). Con ángulos nulos las dos
> expresiones coinciden (diferencia medida −5.6e-17), de modo que **para un
> cabezal con β = δ = 0 ningún número se mueve**; dentro de las ventanas
> declaradas la diferencia del coeficiente va de **−11.1 %** (φ = 30°, i = β =
> 0, δ = 22.7°) a **+44.4 %** (φ = 38°, i = β = 10°, δ = 0), y con el
> k_h = 0.5 de esta obra Mononobe-Okabe deja de tener solución para
> i ≥ φ − 26.6° (3.4° con φ = 30°, 8.4° con φ = 35°), que es un límite que la
> sensibilidad del criterio dice. Lo implementó EXT-7 (`k_a_coulomb`, cita
> `MP.2.4.4.1.5.3`, discrepancia `DIS-HR-KA-COULOMB`). Precedentes:
> `NOR-PUE-07`, `NOR-PUE-08`.
>
> **Corregido (`EXT-M-06`, EXT-7).** La enmienda de EXT-0 escribía aquí «la
> diferencia va de −6.25 % a +7.23 %» y «desde i ≥ 5° con φ = 30°»: los dos
> números eran falsos. Medidos con `M9.k_a_coulomb` sobre las cuatro ventanas
> de `criterios_adoptados.py` (φ 30–38, i 0–10, β 0–10, δ 0–22.7): el rango
> es el de arriba, y el bloque C de CP-9 (dentro de las cuatro) da +9.67 %.
> Además la resultante de Coulomb actúa a δ + β de la horizontal y el cálculo
> la toma **entera como horizontal** (declarado en `M9.empujes_trasdos`;
> descomposición diferida, `EXT-7-04`).
>
> **Corregido (T-7b, 2026-11-13).** El ensamble de estabilidad
> (`M9.cargas_del_cabezal`) **descompone** la resultante: P·cos(δ + β)
> empuja y vuelca, P·sen(δ + β) carga la base en el plano de empuje
> (`EXT-7-04`, cerrada). Y dos de las cuatro ventanas cambiaron con el origen
> de cada ángulo: i sale de la geometría de cada cabezal (declarable entre 0
> y 33.7°, el talud 1.5 H:V) y δ de 0.67·φ (declarable entre 0 y 25.5°).

#### Cadena sísmica — desagregada

| Paso | Símbolo | Valor | Origen | Etiqueta |
|---|---|---|---|---|
| Aceleración pico en roca Clase B, Tr = 1000 años | PGA | **0.50 g** | Manual de Puentes, Apéndice A3, mapa "PGA, T = 0.0 seg" | **[S]** (era [N]) |
| Factor de sitio | F_pga | **1.0** | Tabla 2.4.3.11.2.1.2-1, pág. impresa 123 (valores [N]); **elección de las FILAS** ante ausencia de caracterización de sitio | [A] |
| Aceleración ajustada por sitio | **A_s = F_pga · PGA** | **0.50 g** | Calculado | — |
| Coeficiente sísmico de base | **k_h0 = A_s** | **0.50** | Manual de Puentes, **2.8.1.1.14.2.1** | [N] |
| Factor de muro (sin reducción) | — | **1.0** | Manual de Puentes, **2.8.1.1.14.2.2** — el numeral fija **un** valor, 0.5, y de forma permisiva; el 1.0 es la ausencia de reducción | **[A]** (la declaración) |
| **Coeficiente sísmico horizontal de diseño** | **k_h** | **0.50** | Calculado | — |
| Coeficiente sísmico vertical | k_v | **0** | Manual de Puentes, **2.8.1.1.14.2.1** — «kv **se asumirá cero**… a no ser que…» | **[N] condicionado** (era [A]) |
| **Fuerza de inercia del muro** | **P_IR = k_h·(W_w + W_s)** | — | Manual de Puentes, **2.8.1.1.14.1**, ec. 2.8.1.1.14.1-1 | [N] |

*Si el muro admitiera desplazamiento de **1.0 a 2.0 in o más** (25.4–50.8 mm; el «o más» abre el rango por arriba y no debe recortarse), k_h = 0.5 · k_h0 = 0.25. **No se asume de archivo** (*corregido el 2026-11-20: decía «No asumirlo en un cabezal empotrado en terraplén», ver la nota siguiente*): se **declara por obra**, con el detalle que permite el movimiento y la aceptación escrita del Propietario. AASHTO condiciona además esa reducción a que el movimiento sea aceptable para el propietario, de modo que la decisión no es sólo técnica.*

> **Corregido (`VE3-20`, dueño, 2026-11-20).** La frase en cursiva de arriba prohibía la reducción en un cabezal empotrado en terraplén y presentaba «sin reducción» como el lado seguro, sin decir lo que eso cuesta. Tres cosas que callaba, verificadas contra AASHTO LRFD 9.ª ed.: **(1)** k_h0 es la aceleración **con desplazamiento nulo del muro** —11.6.5.2.1, pág. impresa 11-27 (PDF 1496): «kh0 is the seismic horizontal acceleration coefficient assuming zero wall displacement occurs»—, y la reducción la autoriza 11.6.5.2.2, pág. impresa 11-28 (PDF 1497), «if the wall is free to move laterally under the influence of seismic loading and if lateral wall movement during the design seismic event is acceptable to the Owner» (Manual de Puentes 2.8.1.1.14.2.2, pág. impresa 255); **(2)** la exención de 11.5.4.2, pág. impresa 11-9 (PDF 1478), **no puede invocarse**: vale para «walls located in Seismic Zones 1 through 3, or for walls at sites where the site adjusted peak ground acceleration, As, is less than or equal to 0.4g»; aquí A_s = 0.50 g, y la zona sísmica de AASHTO (por S_D1, Tabla 3.10.6-1) no es dato del proyecto: la revisión de VE-3.15 la estimó en Zona 4 (S_D1 ≈ 0.63 a 0.72) con una lectura propia de S1 que el EMS tiene que confirmar, y mientras no se confirme una Zona 1 a 3 la exención no se aplica; **(3)** con el PGA del sitio y sin reducción **ningún cabezal del juego de la validación integral cierra la estabilidad sísmica**: con el trasdós drenado de archivo fallan E3 los ocho y además E1 los de salida, y la zapata llega al tope de `dimensionamiento_zapata_cabezal` (1.5·H_c) sin cumplir (`docs/validacion_integral.md` §2, variante `decisiones_de_archivo`; la causa, sin error aritmético, medida sobre A-01 en VE-3.15: `proceso/planes_mejora/ve3_estado/verificaciones_del_dueno/sismo_cabezal_que_se_pasa.md`). Lo que el proyecto hace: el valor de archivo de `factor_muro_eleccion` sigue **`sin_reduccion`** —el programa no asume la aceptación del Propietario—, y la reducción a 0.5·k_h0 se **declara por obra**, sólo junto con `regimen_resistencia_elementos_cabezal` = `cedente` (un solo régimen para la estabilidad y el armado, decisión 12; C11.6.5.4, pág. impresa 11-32 (PDF 1501), pone entre los muros que pueden no ceder los «abutment walls with structural wing walls»), y declararla pide justificar el detalle que permite el movimiento —junta en los aleros y en la unión con el conducto—, la aceptación escrita del Propietario y que la pantalla supere la altura con que C3.11.5.2 da por movilizado el empuje activo de un muro en voladizo (lo mismo que pide la ficha del criterio). Antes de cerrar el expediente hace falta además el EMS real (φ de la fundación, clase de sitio, licuefacción). Con la reducción, el armado cedente y el relleno drenado (Fase 9, `VE3-21`), los cuatro puntos del juego cumplen. Mientras esta hoja dijo «No asumirlo» la discrepancia estuvo reportada en la ficha VE3-20 de `docs/decisiones_diferidas.md`; con esta corrección queda cerrada.

Para K_AE por **Mononobe-Okabe** se requieren además φ del relleno, pendiente del relleno (i), inclinación del muro (β) y fricción muro-suelo (δ).

**Todos estos valores se leen desde `criterios_adoptados.py`.**

#### Lo que esta sección omitía, y por qué la cadena no termina en k_h

Las cinco correcciones de abajo se levantaron contra la fuente primaria (los PDF de `normas/`) y **el defecto es de esta hoja de ruta**, no del código. Se dejan escritas aquí para que quien lea la hoja sin leer el código no diseñe con la versión incompleta.

1. **Faltaba `P_IR` y faltaba la combinación.** La cadena de arriba terminaba en k_h y K_AE. El num. **2.8.1.1.14.1** — la misma sección de la que esta hoja toma k_h0 y la reducción por desplazamiento, un nivel más arriba — exige combinar el empuje sísmico con la **inercia de la masa del muro**, `P_IR = k_h·(W_w + W_s)`, donde W_w es el peso de la pared y W_s el del suelo inmediatamente encima del muro **incluido el talón**. Y no como suma: los dos efectos **no son simultáneos**, de modo que se investigan dos casos y rige el más desfavorable —
   - **100 % P_AE + 50 % P_IR**, y
   - **50 % P_AE** (pero *«no sea menor que la presión estática activa del terreno»*) **+ 100 % P_IR**.

   Con k_h = 0.50, P_IR vale la mitad del peso movilizado — el mismo orden que el propio incremento sísmico del empuje —, así que la omisión iba del lado **inseguro** en volteo y en deslizamiento sísmicos (`MAT-D6`, `MAT-X7`).

2. **Faltaba la excentricidad de la resultante en la base**, que el mismo num. 2.8.1.1.14.1 acota bajo sismo, y el límite **depende de γ_EQ**: **dos tercios centrales (e ≤ B/3)** con γ_EQ = 0.0, ocho décimas centrales (e ≤ 0,4·B) con γ_EQ = 1.0, e **interpolación lineal** en medio. Y γ_EQ es un vacío que este expediente todavía no ha declarado (`MAT-O16`).

   **El «dos tercios» no sale del literal del Manual, que imprime «tercio central» — es su tercera errata en esta cadena, y la única que mueve un número.** AASHTO 11.6.5.1 escribe «middle **two-thirds**» (pág. impresa 11-25); el propio Manual traduce bien ese giro tres páginas antes, en su numeral estático de límites de excentricidad («dentro **los dos tercios centrales** del ancho de la base»), y en el mismo párrafo sísmico traduce bien «eight-tenths». Y la lectura literal es **normativamente imposible**: dejaría el límite bajo sismo (B/6) al doble de estricto que el límite estático del mismo Manual (B/3), invirtiendo la filosofía de estados límite. Con el texto de AASHTO el artículo es coherente: **ancla** en γ_EQ = 0.0 sobre el mismo B/3 del estático y **relaja** hasta 0,4·B. El código sigue a AASHTO.

3. **`k_h0 = A_s` no es incondicional.** El num. 2.8.1.1.14.2.1 añade que *«para muros cimentados sobre Sitio con suelos Clase A o B (roca dura o blanda), k_h0 estará basado en 1.2 veces el coeficiente de aceleración pico del suelo»*. Con cimentación en roca serían 0.60 y no 0.50 (`MAT-O4`, `NOR-PUE-12`). **El paréntesis que el Manual imprime a continuación —«(es decir, 1.2 kh0=FpgaPGA)»— es errata**: leído al pie de la letra da una *reducción* del 17 %. Gana la prosa, coincidente con AASHTO 11.6.5.2.1.

4. **El Manual imprime K_AE con «1 − √(…)» y eso es errata de imprenta** (Apéndice A11, num. A.11.3.1, pág. impresa 586). AASHTO — que el propio Manual declara transcribir — imprime «1 + √(…)». Con el menos, K_AE **diverge** cuando el radicando tiende a 1 y el caso límite k_h = k_v = 0 deja de devolver el Ka de Coulomb. **El código sigue a AASHTO y hace bien**; esta hoja no advertía de la discrepancia, de modo que un revisor que «corrigiera» el código contra la letra impresa rompía la fórmula (`MAT-O2`, `MAT-X2`).

5. **El agua bajo el NF.** Esta sección dice que «empuje hidrostático y subpresión no son opcionales» y no dice nada de cómo entra el freático en el **empuje de tierras**. El código usa γ total en toda la altura más la hidrostática completa, con lo que cuenta el agua de poros dos veces en la zona sumergida; AASHTO 3.11.3 *«Presence of Water»* exige γ **sumergido** bajo el nivel freático. La desviación es **conservadora** y su magnitud es un valor absoluto constante, no un porcentaje: el exceso de presión horizontal vale Ka·γ_w·h_agua — 1,96 kPa con Ka = 1/3 y 0,60 m de agua —, de modo que en relativo pesa +25 % sobre un muro de 0,60 m (que es como la ficha `MAT-O3` lo calculó), +11 % sobre uno de 2,00 m con el freático a 1,40 m, y menos cuanto más alto sea el muro. Se declara en el punto de uso; corregirla exige un peso específico sumergido del relleno que el expediente no tiene (`MAT-O3`, `MAT-X3`).

### 9.3 Estabilidad — E.050 [N→] (marco ASD, que informa; rige el LRFD de AASHTO 11.6)

> **Corregido (ficha T7A-08, T-7b, 2026-11-13).** El `[N]` del título y de la fila de E.050 en §0.1 **no se sostiene para el cabezal**: E.050 es norma de cimentación de edificaciones (Art. 1 y 3) y aquí se aplica **por analogía `[N→]`**. La tabla que sigue es la del **marco ASD**, que desde T-7b **informa**; el que rige es el LRFD de AASHTO 11.6 (ver la nota de cabecera de la Fase 9): capacidad portante σ_v = N/(B − 2e) ≤ φ_b·q_n, excentricidad e ≤ B/3 en suelo (0.45·B en roca) y deslizamiento H_u ≤ φ_τ·R_τ, sin empuje pasivo.

| Verificación | Estático | Sísmico | Numeral |
|---|---|---|---|
| Capacidad portante (falla por corte) | **3.0** | **2.5** | Art. 21.1/21.2, pág. 34 |
| Volteo — estabilidad interna | **1.50** | **1.25** | 39.13.6 a), pág. 72 |
| Deslizamiento — estabilidad interna | **1.50** | **1.25** | 39.13.6 a), pág. 72 |
| Estabilidad global del muro | **1.50** | **1.25** | 39.13.6 b), pág. 72 |
| Estabilidad del talud | **1.50** | **1.25** | Art. 30.3, pág. 39 |

**Y una sexta fila, que E.050 no escribe y el Manual de Puentes sí (`MAT-O16`):** la **ubicación de la resultante en la base bajo sismo**, num. 2.8.1.1.14.1 — dentro de los **dos tercios centrales** (e ≤ B/3) con γ_EQ = 0.0, dentro de las **ocho décimas centrales** (e ≤ 0,4·B) con γ_EQ = 1.0, e interpolación lineal entre ambos (ver la advertencia de errata en §9.2). No es un FS y por eso no cabe en la tabla de arriba.

**Y la `q_actuante` que la primera fila da por resuelta tiene su propio numeral, que no es el sísmico:** el num. **2.8.1.1.12.2 «Capacidad de Carga»** (pág. impresa 248) reparte la distribución de presión de contacto **por terreno de fundación** — presión **uniforme** sobre el ancho efectivo B − 2e si el muro se apoya en **suelo**; distribución **lineal** sobre B, con su forma triangular fuera del núcleo, si se apoya en **roca**. Este cabezal se funda en la llanura arenosa: le corresponde la primera. Y el mismo capítulo trae el límite **estático** de excentricidad (dos tercios centrales en suelo, nueve décimos en roca) que es el que ancla el extremo γ_EQ = 0.0 del límite sísmico.

**Parámetros de resistencia** (Art. 20, pág. 33): en cohesivos φ = 0; en friccionantes c = 0. No se combinan.

**Zapata próxima al talud** — doble verificación:
- **E.050 Art. 30.1-30.2:** capacidad de carga considerando inclinación de la superficie y de la base; análisis de estabilidad global del talud con la estructura cargándolo
- **Manual de Puentes 2.8.1.3.1.2c** (págs. 272-273): **N_q = 0.0**; N_c y N_γ se reemplazan por **N_cq** y **N_γq** (figuras 2.8.1.3.1.2c-1 y -2, Meyerhof 1957). N_s = 0 si B < H_s; N_s = γH_s/c si B ≥ H_s

La penalización es severa por pérdida de confinamiento. **El cabezal se apoya en el borde del terraplén, no en terreno horizontal.**

> **Corregido (T-7b, 2026-11-13) — la frase en negrita no describe el cabezal que T-7a predimensiona.** Ese cabezal se desplanta **bajo el terreno del pie del muro**, que es el fondo del cauce (0,80 m, y a la salida bajo la hoya de socavación), y el talud del terraplén **sube detrás** de él: delante de la zapata el terreno no desciende. La reducción por talud de la fuente (AASHTO LRFD 10.6.3.1.2c) se define con la altura del terreno inclinado **por debajo** de la base, que aquí es cero. El proyecto adopta por eso la capacidad portante de **terreno horizontal** (AASHTO 10.6.3.1.2a), contando como empotramiento solo lo que queda bajo la socavación, y lo declara: `terreno_delante_del_cabezal` [A] = `horizontal`. Quien tenga un cabezal en media ladera declara `talud_descendente`, y entonces la ecuación del Manual de Puentes pide los factores de `N_cq_N_gammaq_meyerhof`, que siguen siendo de figura. La estabilidad **global** del terraplén con el muro (E.050 Art. 30.3) no cambia: sigue diferida al expediente.


### 9.4 Refuerzo y durabilidad

> **Corregido (`INF-4.6`, `EXT-7-01`, T-7c, 2026-11-13).** Esta sección listaba las piezas —«flexión y corte por AASHTO LRFD Sección 5», las cuantías de E.060, el ciclópeo— y el código las tenía sin ensamblar: `M9.diseno_flexion_corte` se detenía con `NotImplementedError`. Desde T-7c **cada cabezal se arma** (`M9.armar_elemento`, `M9.ensamblar_armado`; `servicio._fase_9_armado`), detrás de su estabilidad y con la misma geometría, sin iterarla: (1) **la resistencia la rige AASHTO LRFD Sección 5** —flexión de 5.6.3.2 con el bloque rectangular de 5.6.2.2 y el límite de tracción de 5.6.2.1; cortante de 5.7.3.3 con el procedimiento **simplificado** de 5.7.3.4.1 (β = 2.0, θ = 45°), solo donde la fuente lo permite (zapata con vuelo menor que 3·d_v, o peralte menor que 16.0 in = 0.4064 m); factores de resistencia de 5.5.4.2 (0.90 y 0.90) y 1.0 en el Evento Extremo I (1.3.2.1)— sobre las solicitaciones factoradas del ensamble de §9.3; el procedimiento general de 5.7.3.4.2 no se implementa y fuera del simplificado la sección sale como «método no evaluable»; (2) **E.060 se calcula en paralelo como contraste [N→]**, con sus combinaciones (9.2.5: 1,4 CM + 1,7 CV + 1,7 CE y 0,9 CM + 1,7 CE) y sus factores (0,90 y 0,85): informa y no decide, y **los dos marcos no se cruzan**; (3) en los **mínimos** —acero mínimo de cada cara y espaciamiento máximo— rige **el más exigente** de AASHTO (5.6.3.3, 5.10.6, 5.10.3.2) y de E.060 (14.3.1, 14.3.3, 9.7.2, 10.5.4): `regla_minimos_constructivos_cabezal` [A]; (4) **el empuje con que se arma es el de reposo** (`regimen_resistencia_elementos_cabezal` [A] = `no_cedente_k0`; decisión del dueño del 2026-11-13): K0 de AASHTO 3.11.5.2 con el factor de carga de la fila «En reposo» (1.35), tomando en cada sección la mayor de esa solicitación y la del muro que cede, porque ese K0 es de terreno horizontal; la estabilidad externa de §9.3 **no cambia**; bajo sismo la fuente no da un coeficiente de reposo y se arma con el empuje del ensamble y la resultante a h/2 en la pantalla (C11.6.5.4); (5) **la zapata se arma con presión de contacto lineal** (AASHTO 10.6.5, «triangular or trapezoidal»), no con la uniforme sobre B − 2e de la capacidad portante, y **el talón con el peso entero** de lo que tiene encima (11.6.1.2) *—corregido el 2026-11-18: desde VE-3.15 el talón va por el método exacto, ver la nota «Corregido (`VE3-18`…)» de abajo—*; (6) la **ec. (11-32)** se evalúa (`M9.cuantia_vertical_ec_11_32`) y los tres criterios de cortante en el plano tienen valor: el régimen es «perpendicular al plano» [A] —el único cortante del ensamble es el del empuje— y los dos pisos de 0,0025 son [N→]; (7) el cabezal de **gravedad en ciclópeo** no se arma: se verifica sin tracciones en la base y en el cuerpo con cargas de servicio (`criterio_traccion_cabezal_ciclopeo` [A]; E.060 admite la tracción de 22.5.3, que se calcula al lado) y contra los dos mínimos del material. **Lo que sigue sin hacerse**, dicho en cada cabezal: el desarrollo y los empalmes, el refuerzo de borde del vano del conducto, la losa de entrega y el dentellón, la zapata y las secciones intermedias de los aleros, y la iteración de dimensiones. **Sin el análisis químico del EMS ni la categoría del acero el recubrimiento con que se arma es la cota más exigente de la regla del mayor (91.4 mm), no un valor por defecto.** **Cierre de T-7c (correcciones de la auditoría, mismo día):** (8) la pantalla y el alero integran cada diagrama de empuje **por encima del arranque** (`M9.empujes_sobre_el_arranque`): la resultante entera con su brazo desde el arranque no era del lado seguro para el momento; (9) con el muro que no cede, el Evento Extremo I del **armado** va con **k_h = 1.0·k_h0** (AASHTO 11.6.5.4, «shall be increased to 1.0kh0»), aunque la estabilidad lo reduzca *—corregido el 2026-11-18: desde VE-3.15 la estabilidad no lo reduce con este armado, un solo régimen, ver la nota «Corregido (`VE3-18`…)» de abajo—*; (10) el **control de fisuración de AASHTO 5.6.7** se evalúa (fila A6) en Servicio I, con la clase de exposición como [A] **sin valor** del Propietario (`clase_exposicion_fisuracion_cabezal`): sin declararla, la barra propuesta respeta la Clase 1 y A6 sale «no decidida» cuando no cumple la 2; (11) la altura de la zapata sobre su refuerzo inferior se contrasta con los 300 mm de E.060 15.7 con el recubrimiento con que se arma (fila A8; la zapata de 0.37 m de §9.1 **no cumple** con la cota de 91.4 mm) y el f'c con el mínimo por durabilidad cuando el EMS existe (A7); (12) d_v no pasa del peralte efectivo; (13) en el ciclópeo el arranque del cuerpo es una **junta de construcción** y E.060 22.4.7 prohíbe transmitir tracción por ella: la fila C2 decide siempre, salvo vaciado monolítico declarado; (14) el mínimo de 300 mm de la zapata de concreto simple (E.060 22.7.4) pasa a criterio [N→]. El modificador de carga η de AASHTO 1.3.2.1 **no** entra en el cabezal (ficha T7C-11). Fichas T7C-01 a T7C-13 de `docs/decisiones_diferidas.md`.

> **Corregido (verificación de las fórmulas de T-7b y T-7c, 2026-11-13).** Dos cosas de la nota de arriba y de §9.1 y §9.3 dejan de ser ciertas, y esta hoja no las decía: (a) **las combinaciones de Resistencia I del cabezal llevan el modificador de carga de AASHTO LRFD 1.3.2.1** (Σ η_i·γ_i·Q_i ≤ φ·R_n, pág. impresa 1-3; cita `AASHTO_LRFD_9.1.3.2.1#ETA`): η_i = η_D·η_R·η_I ≥ 0.95 en las cargas de γ máximo y 1/(η_D·η_R·η_I) ≤ 1.0 en las de γ mínimo, y 1.00 en el Evento Extremo I y en Servicio; rige en la estabilidad LRFD y en el armado, y no en el marco ASD de E.050 ni en el contraste de E.060. η_I es la importancia operativa del **cruce**, el mismo criterio del conducto (`eta_importancia_operativa_conducto` [A], 1.05); η_D y η_R del cabezal son `eta_ductilidad_cabezal` y `eta_redundancia_cabezal` [A], 1.00 convencional por 1.3.3 y 1.3.4. Hasta aquí el cabezal usaba 1.00 implícito (`M9.modificador_de_carga`; ficha T7V-02, que cierra la T7C-11). (b) **El piso del espesor de la zapata armada** ya no es 0.30 + 0.070 = 0.37 m, que no podía cumplir nunca E.060 15.7 tal como la fila A8 la mide (al eje de la capa inferior, con el recubrimiento con que se arma): es 300 mm + ese recubrimiento + medio diámetro de la mayor barra del catálogo de propuesta (0.4041 m con la cota de 91.44 mm; 0.3827 m con 70 mm). Con la zapata de regla A8 **cumple** por construcción; con una declarada más delgada puede fallar (`M9.peralte_minimo_zapata`; ficha T7V-03).

> **Corregido (`VE3-18`, decisiones 9 y 12 del dueño en VE-3.15; corregido aquí el 2026-11-18).** Dos puntos de la nota de T-7c dejaron de describir el programa. **Punto (5), el talón.** AASHTO LRFD 11.6.1.2, pág. impresa 11-20 (PDF 1489), manda el voladizo «loaded with the full weight of the superimposed material, unless a more exact method is used»; desde VE-3.15 el proyecto usa ese método más exacto: el criterio [A] de expediente `momento_talon_cabezal` vale `exacto`, y el talón descuenta la reacción del terreno con la presión de contacto lineal de 10.6.5 («a triangular or trapezoidal contact stress distribution based on factored loads», pág. impresa 10-86, PDF 1375) combinación por combinación —Resistencia I con los γ máximos y con los mínimos y los dos casos del Evento Extremo I—, sin tracción; si la resultante cae fuera de la base rige el peso entero, que además se imprime siempre como contraste (`peso_entero` sigue en la ventana del criterio). Los ensayos midieron el momento con el peso entero de 2.3 a 4.3 veces mayor en las geometrías que cumplen: quien armara el talón leyendo sólo el punto (5) pondría más acero del que el programa calcula. **Punto (9), un solo régimen.** Decía que el armado va con k_h = 1.0·k_h0 «aunque la estabilidad lo reduzca», y desde VE-3.15 esa combinación no existe: con `regimen_resistencia_elementos_cabezal` = `no_cedente_k0` (archivo) `factor_muro_eleccion` queda en `sin_reduccion`, y la reducción de k_h por desplazamiento (Manual de Puentes núm. 2.8.1.1.14.2.2) sólo se acepta declarada junto con el armado `cedente`: `M9.factor_muro` la rechaza con `DatoInvalidoError` en otro caso. La estabilidad y el armado van así con el mismo muro: el que no cede, con k_h = 1.0·k_h0 (AASHTO 11.6.5.4, pág. impresa 11-32, PDF 1501), o los dos con el que cede. Mientras esta hoja decía otra cosa la discrepancia estuvo declarada en la ficha del criterio `momento_talon_cabezal` y en la ficha VE3-18 de `docs/decisiones_diferidas.md`; con esta corrección se retira.

- Flexión y corte por **AASHTO LRFD Sección 5**
- **Durabilidad y recubrimientos por E.060** (excepción de 0.2). Rige el recubrimiento mayor entre AASHTO y E.060
- **Referencia de cuantías mínimas** (E.060 Art. 14.3.1, pág. 133): horizontal ≥ 0.002, vertical ≥ 0.0015; acero por temperatura en ambas caras si espesor ≥ 250 mm (Art. 14.8.3); espaciamiento ≤ 3h y ≤ 400 mm (Art. 14.3.3)
- **Cuantías mínimas por cortante en el plano** (E.060 **Arts. 11.10.10.2 y 11.10.10.3**, pág. 104; verificado): bajo el régimen del 11.10.10 —cortante **en el plano** del muro, que el Art. 14.2.4 aplica a muros— la cuantía horizontal no debe ser menor que **0.0025** (11.10.10.2) **y la vertical tampoco**: ρv = 0.0025 + 0.5·(2.5 − hm/ℓm)·(ρh − 0.0025) ≥ 0.0025, ec. **(11-32)**, «pero no necesita ser mayor que el valor de ρh requerido por 11.10.10.1», con hm la altura total y ℓm la longitud total del muro (11.10.10.3). El 0.0015 vertical del Art. 14.3.1 es el mínimo **general**; con cortante alto en el plano el vertical **también** sube, y esta hoja sólo decía lo del horizontal

  > **Corregido (`EXT-M-05`, `R95-031`, EXT-0).** Esta lista traía el 14.3.1 y
  > callaba el 11.10.10.3, y el código lo ejecuta: `M9.cuantia_de_diseno` en su
  > rama vertical afirma en su docstring que «cortante_alto=True no cambia el
  > mínimo del Art. 14.3.1» y devuelve 0.0015 —1.67 veces menos acero que el
  > piso del 11.10.10.3—. Sin consumidor de producción, pero el hallazgo estaba
  > verificado desde `R95-031` (auditoría normativa, ALTA) y nunca entró al
  > tracker. Y hay una **pregunta previa que decide si los dos artículos rigen**:
  > el **11.10.2** gobierna las «fuerzas cortantes horizontales **en el plano**
  > del muro» (11.10.3 a 11.10.10), y el **11.10.1** manda las cortantes
  > **perpendiculares** al plano a las disposiciones para losas del **11.12**
  > (pág. 103; verificado). Un cabezal en voladizo bajo empuje de tierras
  > trabaja **perpendicular** a su plano: si no hay cortante en el plano, ni el
  > 11.10.10.2 ni el .3 rigen y el mínimo es el del 14.3.1. Esa aplicabilidad es
  > una decisión del proyectista que **no está declarada**: entra como criterio
  > [A] de expediente en EXT-7, junto con hm, ℓm y el ρh requerido que la ec.
  > (11-32) necesita y que `GeometriaCabezal` no tiene. La ec. (11-32) no se
  > implementa hasta tenerlos; la rama vertical con cortante alto **se detiene**.
  > **Desde T-7c ya no se detiene**: la ecuación se evalúa con hm y ℓm del
  > cabezal del punto y el régimen está declarado (ver la nota que abre §9.4).
  > Precedente: `NOR-E060-03` (el 11.10.10.2 no define umbral; lo define el
  > 11.10.10.1).
- **Alternativa en concreto ciclópeo** — dos mínimos sobre el mismo material, y **gobierna el mayor** (regla del mayor de §0.2): E.060 Art. 22.10 (págs. 194-195) pide f'c de matriz ≥ 10 MPa y piedra desplazadora ≤ 30 % del volumen; la **Tabla 503-07 del EG-2013** (503.04, pág. impresa 912) clasifica el concreto ciclópeo como **Clase G** — «Se compone de concreto simple Clase F y agregado ciclópeo, en proporción de 30% del volumen total, como máximo» — con matriz de **14 MPa**. Para esta obra vial rigen los dos: **f'c de matriz ≥ 14 MPa**. Admitido para muros de gravedad. **Opción realista para cabezales pequeños**

  > **Corregido (`DIS-HR-CICLOPEO`, I2).** Esta línea pedía «f'c de matriz ≥ 10 MPa» citando solo el Art. 22.10 de E.060: miraba una de las dos normas que rigen sobre el mismo material. Quien la leyera sin leer el código habría dimensionado una matriz de 10 MPa que `M9.verificar_ciclopeo` (que contrasta contra `CICLOPEO_FC_MATRIZ_MIN_APLICABLE` = 14 MPa) rechaza. Cita ancla: `EG2013.503.04#T503_07`, verificada. Sigue vigente la deuda anotada en el código: el Art. 22.10.2.3 añade un techo de cálculo (φ = 0.5 y f'c de diseño ≤ 10 MPa) — se especifica con el mayor de los mínimos y se diseña con el techo.

---

## Fase 10 — Alcantarillas de alivio: espaciamiento

**Espaciamiento de diseño = mín(límite normativo, longitud por capacidad).**

**1. Límite normativo [N]** — num. 4.1.2.1 d), pág. impresa **179** (PDF 182):

> **Corregido (`PC-30`, `NOR-HID-02`, EXT-0).** Esta línea decía «pág. 178». La
> 178 es la Tabla Nº 34 (dimensiones mínimas de cuneta); el apartado d)
> «Desagüe de las cunetas», con los 250 m y los 200 m, está en la 179
> (verificado; es la página que el registro, `MC_HHD_CUNETA`, lleva desde S12).
> `NOR-HID-02` figuraba «Cerrado» mientras lo que la memoria imprime
> —`NUMERAL_FASE_10`, `Espaciamiento.numeral`, la ficha de `long_max_cuneta`—
> y esta hoja seguían en 178: cierre incompleto en cuatro sitios más el
> manifiesto. La hoja se corrige aquí, los textos del código en EXT-6, y el
> hallazgo se reabre.

| Región | Longitud máxima de cuneta |
|---|---|
| Seca o poco lluviosa | **250 m** |
| Muy lluviosa | **200 m** |

**Adoptado: 200 m [A].** El régimen normal de Piura es árido (250 m), pero el evento de diseño relevante es el FEN, durante el cual la zona se comporta como región muy lluviosa. Sensibilidad (200, 250).

**2. Límite hidráulico [N]:** diseñar la cuneta → capacidad admisible → caudal aportante por metro lineal (área tributaria, intensidad del periodo de retorno del punto) → longitud a la cual se agota la capacidad.

> **Corregido (decisión B del dueño, correcciones de T-9, 2026-11-13).** Esta línea decía «capacidad admisible **con borde libre**» sin dar la cifra, y se **retira** la frase: el Manual de Hidrología (núm. 4.1.2.1 a), pág. impresa 174) define la capacidad con la cuneta **llena** —«Se rige por dos límites: • Caudal que transita con la cuneta llena • Caudal que produce la velocidad máxima admisible»— y en sus 225 páginas no da borde libre para cunetas. El borde libre queda como campo [A] de `seccion_cuneta` con valor **0** y ventana 0–0.10 m; el techo de 0.10 m es adopción del proyecto, no de la fuente. Decía también «intensidad de TR = 35 años»: el periodo de retorno es el **del punto** (Fase 2), y la fila de la Tabla Nº 02 que lo da es una envolvente declarada (ver la nota de abajo, punto 4).

> **Corregido (`INF-5.1.12`, `INF-3.3.8`, T-9, 2026-11-12).** El punto 2 deja de ser una frase y el espaciamiento deja de «cumplir» por construcción. Lo que el código hace hoy, y lo que es de quién:
>
> 1. **`L_hidraulico_m` declarado sigue ganando.** Si no se declara, la Fase 10 lo **calcula** (M10): capacidad admisible de la cuneta triangular por el Manual de Hidrología, núm. 4.1.2.1 a) (pág. impresa 174, «Se rige por dos límites: Caudal que transita con la cuneta llena; Caudal que produce la velocidad máxima admisible»), con la ecuación de Manning (117), n = 1/K de la Tabla Nº 32 y la velocidad límite de la Tabla Nº 33; y **L_hidraulico = Q_adm / q'**, con el aporte por metro q' repartido de una de dos maneras (correcciones de T-9, H1): con el **tramo** del alivio conocido y el caudal declarado, q' = Q / s —el caudal de la cuneta del punto repartido en su tramo real, de modo que L ≥ s si y sólo si Q_adm ≥ Q—; si no, q' = q · b / 10⁶, con q la escorrentía específica del área tributaria y b el ancho tributario, y la corrida **avisa** cuando la longitud que ese par implica (A · 10⁶ / b) supera el recorrido máximo: el área declarada no es la faja del tramo.
> 2. **Lo que entra y de dónde.** La sección de la cuneta es el criterio `seccion_cuneta` [A], con valor de archivo desde la decisión A del dueño (correcciones de T-9): el **mínimo** de la Tabla Nº 34 (pág. impresa 178) para la región muy lluviosa —0.40 × 1.20 m, la región que el proyecto ya adopta con los 200 m por el FEN—, talud exterior 1:1 como **elección** declarada (la tabla no lo fija; el más empinado de los suelos finos o arenosos de la Tabla 304.10 del DG-2018, el lado seguro para la capacidad) y borde libre 0; la ventana empieza en ese mínimo. El revestimiento es `revestimiento_cuneta` [A] = concreto, el que el núm. 4.1.2.1 y su apartado e) recomiendan (para la longitud entre alivios, el extremo **menos** conservador); el extremo de la Tabla Nº 33 que rige es `lectura_velocidad_limite_cuneta` [A] = el inferior (conservador). La pendiente de la cuneta (`S_cuneta`) y el ancho tributario (`ancho_tributario_m`) son datos del **trazo** por `--datos-externos`: el CSV trae la rasante sólo en cada cruce y no sostiene la pendiente local del tramo.
> 3. **«Con borde libre».** Retirado de la línea del punto 2 por la decisión B del dueño (nota de arriba).
> 4. **El periodo de retorno.** Es el **del punto** (Fase 2; con el riesgo del Propietario si lo declaró), y la memoria lo imprime. La Tabla Nº 02 (pág. impresa 25) da **riesgo**, no periodo de retorno: la fila «Alcantarillas de paso quebradas menores y descarga de agua de cunetas» (R 35 %, n 15: T ≈ 35.3 años) es la del alivio, y la de la cuneta como drenaje longitudinal sería «Drenaje de la plataforma (a nivel longitudinal)» (R 40 %, n 15: T ≈ 29.9 años). Se usa la del alivio como **envolvente conservadora** de la de la cuneta, y es lectura del proyecto, declarada como `Interpretacion` de la cita `MC_HHD.4.1.2a`. Con el caudal **declarado** el programa no conoce el periodo de retorno con que el estudio lo calculó, y lo dice.
> 5. **VB2, la condición literal del Manual.** «Q manning > Q de aporte, Entonces el diseño está terminado» (pág. impresa 177): el caudal de aporte del alivio —por contrato, el caudal del punto— contra la capacidad de la cuneta. **Puede fallar** y no necesita el tramo. Sin la pendiente de la cuneta no se evalúa: con la longitud declarada sólo se avisa.
> 6. **VB1, por tramo.** El espaciamiento **adoptado** —la distancia entre la alcantarilla de alivio y el extremo de su tramo de cuneta del lado de progresivas **menores**: el inicio declarado (`inicio_tramo_cuneta_km`, que no puede ser posterior a la obra), o la obra anterior en progresiva que lo cierre, de Familia B, o de Familia A por el criterio `obras_familia_a_extremo_de_cuneta` (decisión C del dueño; lo sostiene el DG-2018 núm. 304.11 y no el Manual, y va declarado como `Interpretacion`)— se compara con el espaciamiento máximo; entre dos alivios, con el **menor** de sus dos máximos (el sentido del flujo no es dato). **Puede fallar.** Sin extremo no se evalúa y es un **bloqueo** del punto que espera ese dato; los tramos de cuneta que VB1 no mira (entre la obra anterior y un inicio declarado, y el del lado de progresivas mayores cuando la obra siguiente no es otro alivio) se avisan.
> 7. **El rótulo «[N]» del punto 2** se lee como «el procedimiento es del Manual»: los valores con que se aplica son [A] (sección, revestimiento, lectura) o datos del trazo.

**Condición de descarga [N]:** toda descarga hacia predio agrícola sin dren receptor genera afectación. Reconducir a un dren existente o mantener dentro del **derecho de vía** (DG-2018) sin afectación a terceros (Ley 29338).

---

## Fase 11 — Entregables

1. **Memoria de cálculo por punto crítico:** datos con fuente, iteraciones, cada verificación con "cumple / no cumple" **y su numeral**
2. **Bloque de declaración de criterios adoptados** generado por M11 desde `criterios_adoptados.py`, con verificaciones pendientes al final
3. **Tabla resumen:** progresiva, familia, TR, tipo, material y norma de producto, diámetro, V, y/D, HW, control gobernante, protección de salida, tipo de cabezal
4. **Declaración de vacíos normativos** (0.3) como capítulo de la metodología
5. **Análisis de sensibilidad** alimentado por los rangos de `criterios_adoptados.py`
6. **Validación externa:** correr 1–2 puntos en HY-8 (FHWA, gratuito) y adjuntar la comparación
7. **Planos:** planta y perfil por obra; cabezal y aletas con el detalle de embocadura a ras; cama de apoyo y relleno lateral por material; protección de salida con filtro; **acceso de mantenimiento**
8. **Especificaciones y metrados** referidos a EG-2013 Sec. 500 (conductos) y 503/504 (cabezales)
9. **Cuadro de compatibilidad rasante–alcantarilla** (salida de 7.A)

---

## Tableros de pendientes

Los pendientes no son homogéneos. Separarlos por naturaleza permite estimar esfuerzo y asignar responsable.

### Tablero 1 — Verificaciones documentales
*Abrir el documento y confirmar. Esfuerzo: minutos a una hora cada una.*

| # | Qué verificar | Documento | Bloquea |
|---|---|---|---|
| 1.1 | **VERIFICADO — la dispensa por periodo corto de la Clase F no existe.** No figura en el articulado 3.10.3.1, ni en el comentario C3.10.3.1, ni en ninguna tabla o nota a tabla. AASHTO exige estudio de respuesta de sitio específico para la Clase F, de forma incondicional. La cita se retira de la memoria y el uso de factores tabulados pasa a adopción `[A]` (§0.5) | AASHTO LRFD 9.ª ed. (2020), Art. 3.10.3.1 y C3.10.3.1 | **Cerrado.** Reabre §0.5 como decisión de proyecto, no como cita normativa |
| 1.2 | **VERIFICADO EN CONTRA — los topes no son de las normas de producto** (discrepancia del registro, resuelta en I2; manifiesto §7). A760 Tabla 1 tabula 100–3600 mm y M 170M Tablas 1–5 cubre 300–3600 mm (su Sec. 7.2 prevé diseños mayores): 2.70 y 2.10 m son topes de CATÁLOGO `[A]` (`'D_max_catalogo'`, con advertencia obligatoria). El del HDPE (~1.50 m) se contrastó en N2 sobre la traducción no oficial de M 294-11: la serie termina en 1500 mm (`AASHTO_M294_TRAD.7.2.1`, sin firma), coincide, y sigue siendo tope de catálogo `[A]` | ASTM A760 Tabla 1 · AASHTO M 170M Tablas 1–5 (leídas de los PDF) · M 294-11 num. 1.1.1 y 7.2.1 (traducción no oficial) | **Cerrado en contra** en concreto y TMC; **cerrado a favor** en HDPE, sobre traducción. V9 descarta por catálogo, nunca «por norma» |
| 1.3 | **VERIFICADO EN IMPLEMENTACIÓN — los valores están extraídos**: 4.572 m/s (15 ft/s) para TMC y HDPE, de la Tabla 8-4 «Pipe Abrasion Levels» del WSDOT Hydraulics Manual M 23-03.12 (`'v_max_tmc'`, `'v_max_hdpe'`, `[C]`). Lo que queda para gabinete es traer la Tabla 8-4 a `normas/`, porque hoy la cita no es auditable contra un documento del repositorio (`MAT-O14`). *Corregido desde* «PPI / FHWA — valores numéricos» (`R48-030`). *Actualizado (T-0 y T-4): el manual está en el repositorio de normas y T-4 transcribió con página el §8-3.3, la Tabla 8-4, el §3-3.5, el §8-5.1 y el §8-5.2; la cita ya es auditable. El del TMC quedó como `[A]`* | WSDOT M 23-03.12 | V3 para materiales flexibles |
| 1.4 | Registrar coordenadas o curva de isoaceleración de la lectura del PGA | Manual de Puentes, Apéndice A3 | Trazabilidad de §0.4 |

### Tablero 2 — Decisiones de proyecto
*No se resuelven leyendo una norma. Las tomas tú y las declaras.*

| # | Decisión | Estado | Bloquea |
|---|---|---|---|
| 2.1 | Tipo de HDPE: interior liso o corrugado | **Abierta.** Condiciona la validez de la analogía del n y de las constantes HDS-5 | §4.1.1 y §4.2.1 |
| 2.2 | Magnitud sísmica **M_w** para el factor de escala de la evaluación de licuefacción | **Abierta.** El PGA no la entrega | Fase 0-bis |
| 2.3 | Detalle de embocadura del cabezal | **Cerrada:** tubo a ras del muro (*square edge*) | §4.2 y §9.1 — deben moverse juntas |
| 2.4 | Demanda sísmica para licuefacción | **Cerrada:** Tr = 1000 años | Fase 0-bis |
| 2.5 | Longitud máxima de cuneta | **Cerrada:** 200 m por régimen FEN | Fase 10 |

### Tablero 3 — Datos externos por conseguir
*Dependen de terceros o de otros estudios. Son los de mayor plazo.*

| # | Dato | Fuente | Bloquea | Criticidad |
|---|---|---|---|---|
| 3.1 | **Caudal de diseño y geometría de los drenes y canales receptores** | ANA / Junta de Usuarios del Bajo Piura | **TW de todas las alcantarillas + la Familia C completa** | **Máxima** |
| 3.2 | ¿La serie SENAMHI contiene 1983, 1998 y 2017? | SENAMHI / tu propio análisis | Q de diseño de **todos** los puntos | **Máxima** |
| 3.3 | IMDA de diseño → clase de vía | Estudio de demanda | Número de calicatas exigido (§1.4) | Media |
| 3.4 | Ensayos de sulfatos, cloruros y sales solubles | Laboratorio | Clase de exposición E.060 → cemento, a/c, f'c, recubrimiento | Media |
| 3.5 | pH y resistividad (solo si TMC sigue en carrera) | Laboratorio | Defensibilidad del TMC. *Desde T-4 son entradas del programa (`pH`, `resistividad_ohm_cm` en `--datos-externos`) y la matriz de §3.4 las aplica; igual los sulfatos y cloruros del 3.4* | Baja |
| 3.6 | Dos ensayos de profundidades distintas, pedirlos juntos: SPT ≥ 15 m cada 1 m (licuefacción, E.050 Art. 38) y caracterización de los 100 ft = 30.48 m superiores, Vs30 o N̄ (clase de sitio, AASHTO 3.10.3.1) | Estudio geotécnico | Evaluación de licuefacción y clase de sitio definitiva | Diferida al expediente |

**Lectura del tablero:** los ítems 3.1 y 3.2 son los verdaderamente críticos. El 3.1 bloquea una familia entera de estructuras y el TW de todas las demás; el 3.2 condiciona el caudal de diseño de todo el estudio. Ambos estaban fuera de la lista original de siete y son los de mayor plazo, porque dependen de terceros.

---

## Anexo A — Índice de criterios no normativos

**Contenido completo en `criterios_adoptados.py`.**

| Criterio | Etiqueta | Estado |
|---|---|---|
| PGA en roca (0.50 g) | [N] | **Cerrado.** Falta registrar coordenadas de lectura |
| Clase de sitio | [S] | **Sin valor — dato de sitio pendiente de ensayo** (desde S14; `DIS-HR-CLASE-DE-SITIO-F`). Las fuentes prohíben suponerla E o F sin dato geotécnico. Lo cierra la caracterización de los 100 ft (30.48 m) superiores (Vs30 o N̄) y, solo si diera Clase F, el estudio de respuesta de sitio — §0.5. La elección de filas C/D/E es el criterio aparte `F_pga` [A] |
| F_pga = 1.0 | [A] | Tabla [N]; elección [A]. Sensibilidad (0.9, 1.0) |
| Factor de muro = 1.0 | [N] | Firme |
| k_v = 0 | [A] | Sensibilidad (0, 0.5·k_h) |
| M_w para licuefacción | [A] | **Sin valor.** Tablero 2.2 |
| Constantes HDS-5 para HDPE | [C] | Carta *Circular Concrete, square edge*. Condicionado a HDPE de interior liso |
| k_e (coeficiente de pérdida de entrada, §4.3) | [C] | HDS-5, embocadura square edge with headwall. **Cerrado en implementación** — sin numeral peruano |
| n de Manning para HDPE | [N→] | **Rango (0.010, 0.013)** por analogía. No valor puntual. El código lo **lee de** `constantes_normativas.MANNING["concreto_tubo_recto"]` (*corregido en T-0, `INF-5.1.11`: decía `["concreto_recto"]`, clave que no existe*), no lo copia: una analogía que duplica el literal de su origen deja de serlo en cuanto uno de los dos cambie. ***Corregido en T-4 (`INF-3.2.1`):** `[C]`, **(0.009, 0.015)**, derivado de la fila «Corrugated Polyethylene, Smooth» de la Table B.1 de HDS-5 en el registro normativo; ya no se lee de `MANNING["concreto_tubo_recto"]`* |
| Velocidad máxima en HDPE y TMC | [C] | **4.572 m/s** (15 ft/s), WSDOT Hydraulics Manual M 23-03.12, Tabla 8-4; fuente ausente de `normas/` (`MAT-O14`). *Corregido desde* «Sin valor. Fuente identificada (PPI/FHWA), valores por extraer» (`R48-030`). ***Corregido en T-4 (`INF-3.2.4`):** HDPE `[C]`; TMC `[A]` con ventana (3.048, 4.572) m/s. La fuente está en el repositorio de normas desde T-0* |
| Progresión de diámetros | [C] | 0.90 m + 0.15 m; los topes superiores son de catálogo `[A]` (`'D_max_catalogo'`) — §3.2, `DIS-HR-D-MAX`. ***Corregido en T-4 (`INF-3.3.1`):** el tope es el de la norma de producto (`'D_max_norma_producto'` `[C]`: 2.70 / 3.60 / 1.50 m; en concreto, el último diámetro con diseño estándar) y, en TMC, el de la corrugación adoptada (2.10 m); `'D_max_catalogo'` es opcional y sólo puede bajarlo* |
| Corrugación y espesor de plancha del TMC | [A] | `'corrugacion_y_espesor_tmc'` = 68 por 13 mm, 2.01 mm (T-4); se elige entre las diecisiete planchas de ASTM A796 Tablas 5, 7 y 9. Fija el espesor que separa el diámetro hidráulico del exterior y el tope del TMC |
| Umbrales de durabilidad del TMC | [C] | `'durabilidad_tmc_umbrales'`: pH 5.0–8.5, resistividad ≥ 1000 ohm-cm (WSDOT M 23-03.12 §8-5.1 y §8-5.2); sólo se pueden endurecer — §3.4 (T-4) |
| Suelo agresivo para acero galvanizado enterrado | [C] por analogía | `'suelo_agresivo_acero_lrfd'`: pH 5–10, resistividad ≥ 3000 ohm-cm, cloruros ≤ 100 ppm, sulfatos ≤ 200 ppm (AASHTO LRFD 11.10.6.4.2a y 11.12.8) — §3.4 (T-4) |
| Efecto del suelo agresivo (por analogía) sobre el TMC | [A] | `'suelo_agresivo_lrfd_sobre_tmc'` = `aviso`; alternativa `excluye` — §3.4 (T-4) |
| Suelos de fundación deficientes | [A] | `'sucs_fundacion_deficiente'` = OL, OH, PT, elegido en la Figura 3 de la E.050 — aviso de marco de §3.1 (T-4, `INF-5.1.9`) |
| HW/D máximo (1.5) | [A] | Sensibilidad (1.2, 1.5), **subrango** de la banda 1.0–1.5 que el HDS-5 describe (no prescribe). Corregido desde [C]. Ref. `NOR-HDS-02` |
| Resguardo HW–subrasante | [N→] | Analogía declarada desde el criterio de napa freática |
| TW en el receptor | [A] | **Sin valor.** Tablero 3.1 |
| Longitud máxima de cuneta (200 m) | [A] | Sensibilidad (200, 250) |
| φ del relleno del trasdós | [A] | **Sin valor.** Corte directo |
| c, φ del suelo de fundación | [A] | **Sin valor.** Corte directo o SPT |
| Capacidad portante admisible | [A] | **Sin valor.** EMS conforme a E.050 |
| Espesor de protección de salida (1.75 · d₅₀) | [A] | Sensibilidad (1.5, 2.0) |
| Ángulo de aletas | [A] | Según esviaje de cada punto |
| Método de la longitud del conducto (`metodo_longitud_conducto`) | [A] | `por_extremo` (T-6). Ventana: `terraplen_simetrico` / `por_extremo`. HDS-5 núm. 2.2.4 b., pág. impresa 2.8, para la superposición; medir al fondo es elección del proyecto |
| Desnivel mínimo de entrega al receptor (`desnivel_minimo_entrega_m`) | [A] | 0.0 m (T-6). Sensibilidad (0.0, 0.30). Ninguna fuente da el valor ni habla de la entrega: el núm. 4.1.1.3.3 del Manual exige cuidar la pendiente y su Lámina Nº 01 tipifica dónde puede quedar la salida; contrastarla con el fondo del receptor es lectura del proyecto |
| Esviaje máximo, como aviso (`esviaje_max_grados`) | [A] | 45° (T-6). Sensibilidad (45, 60). HDS-5 núm. 5.4.2, pág. impresa 5.13, por analogía |
| Origen de la cota de fondo de entrada (`origen_cota_fondo_entrada`) | [A] | **Sin valor.** HW es una carga *sobre el fondo de la entrada* (§4.2/4.3) y esa cota **no es columna de §1.2**: el CSV trae `cota_terreno`, `cota_rasante`, `cota_subrasante` y `cota_fondo_receptor` —la de la salida—, no la del invert de entrada. §7.B pide las cotas «amarradas al perfil del cauce y a la cota de fondo del receptor» sin fijar la regla. Gobierna **V4, V7 y las dos condiciones del tamizado 7.A**, o sea la rasante. Regla implementada: `"cota_terreno"` (adoptar el terreno natural del cruce). Lo cierra la **cota de invert medida por punto**, como columna propia del CSV. Ref. SIS-A-04 |
| Homogeneidad de la serie hidrológica (FEN) | [A] | Tablero 3.2 |

---

## Anexo B — Constantes normativas para el script

**Solo constantes [N] con numeral verificado.** Todo lo demás en `criterios_adoptados.py`.

```python
# ================= Manual de Hidrologia (RD 20-2011-MTC/14) =================
LUZ_MAX_ALCANTARILLA = 6.0          # m; >= 6.0 -> puente (4.1.1.3.1 / 4.1.1.5.1)
DIAMETRO_MIN = 0.90                 # m (4.1.1.3.4 a)
DIAMETRO_MIN_SELVA_ALTA = 1.22      # m = 48"; NO aplica en costa (4.1.1.3.7 a)
# (T-4, INF-5.1.16) En el codigo se llama DIAMETRO_MIN_TMC_SELVA_ALTA_RECOMENDADO
# y NO tiene consumidor: la rama de selva alta no esta programada.
Y_SOBRE_D_MAX = 0.75                # borde libre >= 25% (4.1.1.3.7 b)
V_MIN = 0.25                        # m/s (4.1.1.3.6)
LAUSHEY_K = 3.1                     # d50 = V^2/(3.1*g), metrico (4.1.1.3.7 c)
G_LAUSHEY = 9.8                     # m/s2; SOLO para Laushey (M6). Ver la nota.

RIESGO_ADMISIBLE = {                # Tabla N 02, num. 3.6
    "quebrada_importante": {"R": 0.30, "n": 25},   # -> TR = 71 anios
    "quebrada_menor":      {"R": 0.35, "n": 15},   # -> TR = 35 anios
}
# TR = 1 / (1 - (1-R)**(1/n))       # sin piso normativo

MANNING = {                         # Tabla N 09: (n_min, n_max)
    "metal_corrugado_dren_aguas_lluvias": (0.021, 0.030),
    "concreto_tubo_recto":                (0.010, 0.013),
    "madera_duelas":                      (0.010, 0.014),
    # HDPE no listado -> criterios_adoptados.valor("n_manning_hdpe")
}
# n_max -> capacidad y tirante ; n_min -> velocidad y socavacion

V_MAX = {         # Tabla N 10 "Velocidades maximas admisibles" (4.1.1.3.6, pag. 76)
    "concreto":            (3.0, 6.0),
    "ladrillo_c_concreto": (2.5, 3.5),
    "mamposteria_piedra":  (2.0, 2.0),
    # TMC y HDPE no listados -> criterios_adoptados
}
# Los DOS extremos son velocidades MAXIMAS (rango por calidad del
# revestimiento), no un piso y un techo. V3 verifica solo el superior; el
# minimo de autolimpieza es V2 = 0.25 m/s (misma pagina) y vale para todos.

LONG_MAX_CUNETA = {"seca": 250.0, "muy_lluviosa": 200.0}   # m (4.1.2.1 d)

# ================= constantes_fisicas.py (NO es [N]: ver la nota) ==========
G = 9.81                            # m/s2; gravedad generica: M4 y todo lo demas

# ================= HDS-5 (FHWA) 3a ed., abril 2012 =========================
# Apendice A, Tabla A.1, pag. A.8
KU_SI = 1.811                       # q* = KU*Q/(A*D**0.5). Imperial: 1.0 (MAT-O19)
Q_LIM_NO_SUMERGIDO = 3.5
Q_LIM_SUMERGIDO    = 4.0            # entre ambos: interpolacion lineal

HDS5_INLET = {   # cartas por forma/material; dentro de cada una, por borde
    "circular_concreto_square_edge_headwall": {"K": 0.0098, "M": 2.00,
                                               "c": 0.0398, "Y": 0.67, "Ks": -0.5},
    "circular_cmp_headwall":                  {"K": 0.0078, "M": 2.00,
                                               "c": 0.0379, "Y": 0.69, "Ks": -0.5},
    "circular_cmp_mitered":                   {"K": 0.0210, "M": 1.33,
                                               "c": 0.0463, "Y": 0.75, "Ks":  0.7},
}
# Ks NO figura en la Tabla A.1: proviene de la formulacion (-0.5 / +0.7). No omitir.
# HDPE -> criterios_adoptados.valor("hds5_embocadura_hdpe")

# ================= Control de salida (SI) ==================================
K_FRICCION_SI = 19.63               # H = (1 + ke + 19.63*n^2*L/R^(4/3)) * V^2/(2g)
                                    # OJO: 29 es el valor ingles.
                                    # TEST UNITARIO OBLIGATORIO.
# ho = max(TW, (yc + D)/2)

# ================= Diametros normalizados (ASTM / AASHTO) ==================
D_PASO = 0.15                       # m; reproduce las series de 6" y 150 mm
D_INICIO = 0.90                     # m; minimo normativo MTC
# D_MAX ya NO es una constante [N] de este anexo: los topes 2.70 / 2.10 /
# 1.50 son de CATALOGO, no de norma de producto. La marca "VERIFICAR" que
# llevaban se resolvio EN CONTRA de la atribucion (DIS-HR-D-MAX, corregida
# en I2): A760 Tabla 1 tabula 100-3600 mm, M 170M Tablas 1-5 cubre
# 300-3600 mm (y su Sec. 7.2 preve diseños mayores); M 294-11 esta en
# normas/ desde N2 como TRADUCCION NO OFICIAL y su serie (1.1.1, 7.2.1) SI
# termina en 1500 mm: el tope del HDPE coincide con ella, sin firma, y sigue
# siendo de catalogo por la misma razon que los otros dos. Viven como adopcion [A]
# en criterios_adoptados 'D_max_catalogo', con advertencia obligatoria.
# (T-4, INF-3.3.1) DESDE T-4 el tope es el de la SERIE de la norma de producto
# ('D_max_norma_producto' [C]: 2.70 / 3.60 / 1.50 m; en concreto, el ultimo
# diametro con diseño estandar de M 170M) y, en TMC, el mayor
# diametro estandar de la corrugacion adoptada (2.10 m con 68 x 13 mm);
# 'D_max_catalogo' queda opcional, sin valor, y solo puede BAJAR el tope.
# Sin tope, el solver puede converger a un diametro inexistente.
# Superado el tope: devolver "material descartado por diametro requerido"
# -- descarte ADOPTADO, no normativo.

# ================= Manual de Suelos (RD 10-2014-MTC/14) ====================
RESGUARDO_NAPA_SUBRASANTE = [       # (CBR_min, CBR_max, resguardo_m)  num. 4.5.4
    (20.0, None, 0.60), (6.0, 20.0, 0.80),
    (3.0, 6.0, 1.00),   (None, 3.0, 1.20),
]
# Su aplicacion al HW es POR ANALOGIA [N->] -> ver criterios_adoptados
CBR_MIN_SUBRASANTE = 6.0            # % (num. 3.3)
COMPACTACION_CORONA = 0.95          # 0.30 m superiores, capas de 0.15 m
COMPACTACION_CUERPO = 0.90          # capas de hasta 0.30 m

CALICATAS_POR_KM = {"autopista": 4, "dual": 4, "primera_clase": 4,
                    "segunda_clase": 3, "tercera_clase": 2, "bajo_volumen": 1}
ESPACIAMIENTO_PERFIL_KM = 4.0       # nivel perfil

# ================= EG-2013, Seccion 500 ====================================
H_RELLENO_MIN = {
    "hdpe":     0.30,               # m, clave a subrasante (508.07/508.08,
                                    # pag. impresa 984)
    "concreto": None,               # EG-2013 no lo fija para este material;
    "tmc":      None,               # la cobertura minima es de AASHTO LRFD
                                    # 12.6.6.3 / Tabla 12.6.6.3-1, via el
                                    # criterio 'cobertura_minima_aashto'
                                    # (DIS-HR-H-RELLENO-MIN, corregida en I2)
}
SUBSECCION = {"concreto_simple": "505", "concreto_reforzado": "506",
              "tmc": "507", "hdpe": "508"}
SECCION_CABEZALES = "503"           # concreto estructural (+504 acero)

# ================= Manual de Puentes (RD 041-2016-MTC/14) ==================
SOBRECARGA_TRASDOS_H_EQ = 0.60      # m; PISO del num. 2.4.2.2, pag. impresa
                                    # 102 ("no menor que la equivalente a
                                    # 0.60 m"), condicional a trafico a
                                    # distancia <= H/2. El h_eq de diseño es
                                    # max(piso, Tabla AASHTO 3.11.6.4-1/-2
                                    # por altura y orientacion) -- ver la
                                    # correccion de 9.2 (DIS-HR-H-EQ, I2;
                                    # esta linea citaba el numeral falso
                                    # 2.1.4.3.9)
CARGA_VIVA = "HL-93"                # (2.4.3.2.2.1)
NQ_ZAPATA_EN_TALUD = 0.0            # (2.8.1.3.1.2c)
F_PGA_TABLA = {                     # Tabla 2.4.3.11.2.1.2-1, PGA >= 0.50
    "C": 1.0, "D": 1.0, "E": 0.9,
}
# PGA, F_pga elegido, factor de muro y k_v -> criterios_adoptados

# ================= E.050 (RM 406-2018-VIVIENDA) ============================
FS = {
    "capacidad_portante": {"estatico": 3.00, "sismico": 2.50},   # Art. 21
    "volteo":             {"estatico": 1.50, "sismico": 1.25},   # 39.13.6 a
    "deslizamiento":      {"estatico": 1.50, "sismico": 1.25},   # 39.13.6 a
    "estabilidad_global": {"estatico": 1.50, "sismico": 1.25},   # 39.13.6 b
    "talud":              {"estatico": 1.50, "sismico": 1.25},   # Art. 30.3
}
SPT_PROF_MIN = 15.0                 # m (Art. 38)
SPT_ESPACIAMIENTO = 1.0             # m entre ensayos

# ================= E.060 (durabilidad, excepcion declarada) ================
SULFATOS = [                        # Tabla 4.4: (SO4_min%, SO4_max%, cemento, a/c, f'c_MPa)
    (0.00, 0.10, None,               None, None),
    (0.10, 0.20, "II/IP(MS)/IS(MS)", 0.50, 28),
    (0.20, 2.00, "V",                0.45, 31),
    (2.00, None, "V + puzolana",     0.45, 31),
]
CLORUROS_EXTERNOS = {"a_c_max": 0.40, "fc_min_MPa": 35}   # Art. 4.2 / 4.4
RECUBRIMIENTO = {"contra_suelo": 70, "suelo_intemperie_ge_3_4": 50,
                 "suelo_intemperie_le_5_8": 40}           # Art. 7.7.1

# ================= E.030 (RM 183-2026-VIVIENDA) - solo referencia ==========
ZONA_SISMICA_LA_UNION = 4
Z_E030 = 0.45                       # Tr = 475 anios - NO se usa para el cabezal
PERFIL_SUELO_PRESUNTO = "S5"        # suelos potencialmente licuables (Art. 14.6)
```

> **Corregido (`INF-5.1.11`, `INF-5.1.14`, T-0, 2026-11-11).** Tres cosas de este anexo no coincidían con el código que dice describir, y las tres se corrigen aquí porque quien lea la hoja sin leer el código programaría con ellas. **(1) Las claves de Manning.** El anexo escribía `"metal_corrugado"` y `"concreto_recto"`; ninguna de las dos existe. `constantes_normativas.MANNING` se deriva de la transcripción completa de la Tabla Nº 09 (`TABLA_09_FILAS`) y sus claves nombran la **fila**: `"metal_corrugado_dren_aguas_lluvias"` (0.021, 0.030) —la tabla tiene además `"metal_corrugado_subdren"` (0.017, 0.021), que no es la del TMC de cruce— y `"concreto_tubo_recto"` (0.010, 0.013) —además de `"concreto_afinado"` (0.011, 0.014)—. La clave larga no es adorno: con la corta no se sabía cuál de las dos filas de cada material se estaba leyendo. **(2) La gravedad son DOS constantes y este anexo traía una.** Decía `G = 9.8` a secas. En el código hay `constantes_fisicas.G = 9.81` m/s², la aceleración estándar, que usan M4 (tirante crítico, control de salida, perfil de lámina) y todo lo demás; y `constantes_normativas.G_LAUSHEY = 9.8` m/s², que usa **solo** M6 en la fórmula de d₅₀ de la Fase 6. **(3) Por qué son dos, dicho una sola vez** (era `INF-5.1.14`: «declaradas, pero sin unificar la explicación»): el 9.8 es el valor de g que el propio Manual escribe —en sus num. 3.12.5 y 4.1.1.5.4 b.2.4), ver la nota de la Fase 6—, y la fórmula de Laushey es del Manual: se evalúa con la g del Manual para que el d₅₀ sea el que el Manual daría. El 9.81 es una constante física universal y **no es `[N]`**: por eso vive en `constantes_fisicas.py` y no en este anexo de constantes normativas, donde aparece solo para que no se confunda con la otra. Se mantienen separadas **a propósito** —unificarlas en 9.81 movería el d₅₀ de Laushey un 0.1 % respecto del que la fuente produce; unificarlas en 9.8 metería en HDS-5 una gravedad que HDS-5 no usa— y con nombres distintos, para que una obra no tenga dos valores de «g» conviviendo sin declararlo. La diferencia entre ambas en cualquier resultado es del orden del 0.1 %.

---

## Anexo C — Arquitectura del script

```
criterios_adoptados.py     <- fuente unica de verdad para [N->], [C] y [A]
constantes_normativas.py   <- Anexo B: solo [N]
M0_carga.py ... M11_reporte.py
```

| Módulo | Fase | Estado |
|---|---|---|
| M0 · Carga y validación CSV | 1 | **Codificable** |
| M1 · Clasificación y TR | 2 | **Codificable** |
| M2 · Selección de material | 3 | **Codificable** — desbloqueado por §3.2 |
| M3 · Motor hidráulico (Manning + Brent) | 4.1 | **Codificable** |
| M4 · Control entrada/salida | 4.2-4.3 | **Codificable** — **dos solvers**: tirante normal y crítico |
| M5 · Verificaciones | 5 | **Codificable** — V3 incompleta para TMC/HDPE hasta Tablero 1.3 |
| M6 · Protección de entrada y salida | 6 | **Codificable** — de entrada y de salida, y la hoya de socavación, desde T-8 (nota «Ampliado (T-8)» de la Fase 6) |
| M7 · Compatibilidad geométrica | 7 | **Codificable** — desbloqueado por §3.2 y §8 |
| M8 · Estructural del conducto | 8 | **Codificable** — normas de producto en lugar de catálogo |
| M9 · Cabezal | 9 | **Codificable** con la cadena sísmica de 9.2 |
| M10 · Alivio | 10 | **Codificable** |
| M11 · Reporte | 11 | **Codificable** — debe invocar `reporte_criterios()` |

**Los doce módulos están desbloqueados.** Lo que falta son datos de entrada (Tablero 3), no arquitectura.

### Notas críticas de programación

- **Ningún módulo declara valores no normativos.** Todos se leen con `criterios_adoptados.valor(clave)`. Un literal fuera de esos dos archivos es un defecto de arquitectura.
- **Un criterio con valor `None` detiene el script con excepción.** Nunca se sustituye por defecto.
- **Tope superior de diámetro obligatorio por material** — de catálogo `[A]` (`'D_max_catalogo'`, §3.2), no de norma. Superado el tope, el material se descarta con mensaje explícito y rótulo de catálogo. El HDPE (~1.50 m) es el crítico. *Corregido en T-4 (`INF-3.3.1`): el tope es el de la serie de la norma de producto o el de la corrugación adoptada, y el mensaje de descarte nombra cuál; el rótulo de catálogo queda para la disponibilidad que el proyectista declare.*
- **Q(y/D) no es monótona** cerca de sección llena (máximo en y/D ≈ 0.938). Al topar en 0.75 se evita la zona, pero el solver debe manejar el caso "sin solución" → siguiente diámetro.
- **M4 necesita tirante crítico:** Q²T/(gA³) = 1, segundo Brent sobre θ.
- **Unidades del control de salida:** 19.63 en SI, no 29 (corregido desde 19.62; ver la nota de unidades de §4.3). Test unitario obligatorio.
- **El n de HDPE es un rango, no un valor.** Un valor puntual rompe la regla de doble n y subestima velocidad y socavación.
- Cada verificación devuelve el **booleano y el numeral que la sustenta**.
- M11 imprime los criterios usados y, al final, los pendientes que no deben citarse en la memoria.
