# DATOS DE PRUEBA, NO DEL PROYECTO

Esta carpeta es la séptima corrida de referencia del índice de fórmulas
(`src/indice_formulas.py::CORRIDAS_DE_REFERENCIA`, segunda auditoría Fable,
hallazgo M-10, decisión f)). **Ningún valor es del proyecto y la corrida NO ES
UN DISEÑO VÁLIDO**: ejercita las ramas que ninguna de las otras seis alcanza (el
canal excavado y su rápida, la losa portante sobre un marco somero y la pasada hidráulica
con cartelas). Parte de la sexta (`caja_y_transito`: sus declaraciones sin el
tránsito, su sitio y sus globales) y de la tercera (los dos criterios de los
metrados) y deja tres obras. El CSV y los JSON no admiten esta cabecera; vale
para los cuatro archivos.

| Dato | Qué ejercita |
|---|---|
| A-10 (la fila de A-01 de la tercera con Q = 1.167 m³/s declarado; tubo de Ø 0.90 m) con `canal_entrada_del_punto` y `canal_salida_del_punto`: 40 m, solera de 1.0 m, talud 2:1, S = 0.5 %, grava graduada, flujo intermitente, corte en arenas, sin revestir; el de entrada termina en el borde de la losa de entrega (fondo 42.10 msnm, la cota de entrada de 7.B) y el de salida arranca al final del enrocado (fondo 41.99 msnm, la cota de salida); `TW_m` = 0.52 m, el tirante normal del canal de salida | los tirantes del canal (`F7K.TIRANTES`), la velocidad frente a la Tabla Nº 11 (`F7K.VELOCIDAD`), el borde libre (`F7K.BORDE_LIBRE`), el talud frente a la Tabla 304.10 (`F7K.TALUD`), el empalme con la boca (`F7K.EMPALME`), el nivel que el canal de salida impone al TW de la obra (`F7K.NIVEL_SALIDA`), la llegada a la boca de entrada (`F7K.LLEGADA`) y el metrado de los dos canales (`F11.CANAL`). El de salida entrega a un receptor 2.29 m más bajo con una `rapida` de 1.20 m a 2:1 (`F7K.RAPIDA`) |
| A-11 (marco declarado de 1.50 × 1.00 m, `conducto_marco_del_punto` y `secciones_cajon_del_punto`, canto de 0.40 m por `espesor_pared_cajon_del_punto_m`, entrada a 40.15 msnm) con `losa_portante_del_punto` = true: 0.45 m de relleno hasta la rasante, menos de 2.0 ft | las losas de aproximación (`F8.LOSA_APROXIMACION`), su cortante (`F8.LOSA_APROX_CORTANTE`), la viga de sus bordes con estribos (`F8.LOSA_APROX_BORDE`) y su quiebre angular (`F8.LOSA_APROX_QUIEBRE`), y las vigas de borde de los extremos del barril (`F8.VIGA_BORDE`). Con el canto de 0.30 m de las declaraciones la viga de borde no cumplía el cortante (A2, medido); por eso el canto de la obra |
| A-12 (marco declarado de 5.50 × 0.80 m con canto de 0.45 m y 1.50 m de relleno sobre la clave, el de `tests/test_cartelas_portico.py`) y `cartelas_portico` = `si_el_cortante_no_cierra` (declarado para toda la corrida) | la pasada hidráulica con cartelas (`F4.CARTELAS`, paso 4.C): sin cartelas el pórtico solo falla por el cortante de los bordes de las losas (A2 y A2-3D, medido); con la reserva de la losa superior de archivo (`aprovechamiento_max_losa_superior_marco` = 0.90) cierra con cartelas de 0.25 m y la hidráulica se repite con la sección que las descuenta |
| `relleno_estructuras_sobre_clave_m` y `revestimiento_talud_entrada` (los de la tercera) | quitar los bloqueos de los metrados, que no son el objeto de esta corrida |

Con estos datos las tres obras dimensionan y ninguna verificación queda sin
cumplir (medido). Los catorce fundamentos de la tabla los fija
`tests/test_ve7_lote_c_cuarta_corrida.py` (`EJERCITA_LA_SEPTIMA`): salen en
esta corrida y en ninguna de las otras seis.
