# DATOS DE PRUEBA, NO DEL PROYECTO

Esta carpeta es la sexta corrida de referencia del índice de fórmulas
(`src/indice_formulas.py::CORRIDAS_DE_REFERENCIA`, arreglos de fallas del
2026-12-06, punto 5). **Ningún valor es del proyecto y la corrida NO ES UN
DISEÑO VÁLIDO**: ejercita fórmulas que ninguna de las otras cinco alcanza. Parte
de la tercera (`hidrologia_calculada`: sus declaraciones, su sitio, sus
globales y su serie SINTÉTICA de T-1) y deja solo dos obras. El CSV y los JSON
no admiten esta cabecera; vale para los seis archivos.

| Dato | Qué ejercita |
|---|---|
| A-09 (la fila de A-01 con Q = 1.167 m³/s declarado y `Q_evento_extremo_m3s` = 2.0) con `caja_entrada_del_punto` (borde 43.20 msnm, 1.80 × 1.80 m, canal revestido; la caja de `tests/test_caja_entrada.py`, agrandada para el Ø 1.05 m) | el ingreso a la caja por HEC-22 7.3 (`F5.CAJA_INGRESO`), la caída dentro de la caja de HEC-14 11.1.3 (`F6.CAJA_CAIDA`) y su estructura (`F9.CAJA_ENTRADA`) |
| `almacenamiento_aguas_arriba` = `transito_por_embalse` (declarado para toda la corrida) y A-08, con la celda `Q_m3s` vacía, una cuenca SINTÉTICA de 25 ha (`cuencas.csv`), la rasante 1.60 m sobre la de A-02 para que el conducto quepa, `curva_cota_volumen` de un vaso prismático sintético y cota de afectación 41.75 msnm | el hidrograma de entrada (`FH.HIDROGRAMA_DE_ENTRADA`) y el tránsito por el embalse (`FH.TRANSITO_POR_EMBALSE`); con la regla del autor (ficha TPE-01) el tránsito no cambia la obra y se muestra como calculado y no aplicado |

A-09 trae su caudal declarado: el tránsito declarado no le aplica y la memoria
lo avisa.
