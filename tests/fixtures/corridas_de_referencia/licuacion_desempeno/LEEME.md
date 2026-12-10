# DATOS DE PRUEBA, NO DEL PROYECTO

Esta carpeta es la octava corrida de referencia del índice de fórmulas
(`src/indice_formulas.py::CORRIDAS_DE_REFERENCIA`; diseño por desempeño de la
licuación, decisión del autor del 2026-12-08, ficha LIC-01). **Ningún valor es
del proyecto y la corrida NO ES UN DISEÑO VÁLIDO**: ejercita la licuación
tratada por desempeño y la fila V7-L, que ninguna de las otras siete alcanza
(todas declaran «no_licua»). Parte de la séptima (`canal_losa_cartelas`: sus
globales, su sitio y sus declaraciones sin `cartelas_portico`) y deja dos
obras iguales. El CSV y los JSON no admiten esta cabecera; vale para los cuatro
archivos.

| Dato | Qué ejercita |
|---|---|
| `licuefaccion_ems` de PRUEBA con `resultado` = «licua», `enfoque` = «desempeno», su nivel, el estudio, el riesgo residual y `aceptado_por` (una aceptación con el rol «asesor») | el riesgo aceptado por desempeño en su clase propia (ni «cumple» ni condición del cierre) y las filas sísmicas E1 a E3 como configuración NO licuada (AASHTO LRFD 10.5.4.2) |
| A-13 y A-14: la fila de A-10 de la séptima sin sus canales (tubo de Ø 0.90 m, Q = 1.167 m³/s declarado), con el fondo de entrada a 41.50 msnm y el freático a 0.30 m bajo el terreno (41.80 msnm), sobre la base exterior del tubo | la fila V7-L, la flotación del conducto vacío con la sobrepresión de poros del suelo lateral licuado, U<sub>d</sub> = r<sub>u</sub>·σ'<sub>v0</sub>·B<sub>c</sub> (`F0.FLOTACION_LICUADA`) |
| A-13 sin `suelo_lateral_bajo_nf` | el r<sub>u</sub> del criterio `ru_suelo_lateral_licuado` [C] (= 1, el suelo natural licuado entero): V7-L no cumple, flota; la fila dice que deja de cumplir con r<sub>u</sub> > 0.64 |
| A-14 con `suelo_lateral_bajo_nf` (relleno granular de PRUEBA, r<sub>u</sub> = 0) | el r<sub>u</sub> declarado por punto: V7-L cumple |
| A-14 con `suelo_fundacion` en dos estratos de PRUEBA (capa de 0.60 m, φ 32°, sobre φ 28°) | las filas E1b y E3b de los cabezales: la capacidad portante en dos estratos (`F9.E1_DOS_ESTRATOS`) y el deslizamiento en el contacto (`F9.E3_CONTACTO`) |
| A-14 con `estabilidad_global_declarada` de PRUEBA y su `desempeno_sismico` | las filas E4N y E4L de los cabezales (`F9.NEWMARK`, `F9.GLOBAL_LICUADA`) y sus riesgos aceptados; la salida, sin `post_licuacion`, deja la condición «E4/E5 sin el FS de la configuración licuada» |
| A-14 con `losa_arriostrante_del_punto` en la salida, sin marco | la losa que arriostra un alero contra el otro (`F9.LOSA_ARRIOSTRANTE`): el empuje que se queda en la base (LA0) y el equilibrio del conjunto (LA1); el tirante (LA2) pide un marco y no sale aquí |
| A-14 con `sobreancho_capa_m` y `geomallas_capa` | el metrado del reemplazo bajo los cabezales, su excavación y la geomalla |
| A-13 con la capa y sin `estrato_inferior` | la condición del cierre «terreno natural bajo la capa de reemplazo sin verificar», una por cabezal |

Con estos datos las dos obras dimensionan. No cumplen (medido): V7-L en A-13,
y en las dos la estabilidad de los cabezales con el agua a 0.30 m (E1-LRFD y
E3-LRFD, y E1b y E3b en A-14), que no es el objeto de esta corrida. Los
fundamentos de la tabla los fija `tests/test_ve7_lote_c_cuarta_corrida.py`
(`EJERCITA_LA_OCTAVA`): salen en esta corrida y en ninguna de las otras siete.
