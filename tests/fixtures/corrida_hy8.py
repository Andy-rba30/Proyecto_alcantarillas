"""
tests/fixtures/corrida_hy8.py
=============================
LA CORRIDA DE HY-8 DEL DUEÑO, TAL COMO HY-8 LA IMPRIMIO. Cierra la mitad que
`docs/validacion_hy8.md` dejaba en blanco desde T-11 (ficha T11-04, fila
INF-3.2.2 del tracker): el procedimiento decia que cargar; esto es lo que
HY-8 devolvio.

QUE ES Y QUE NO ES. Son LECTURAS de la «Culvert Summary Table» de HY-8 en la
fila del caudal de diseño de cada punto, con las entradas de §3 del
documento, que son DATOS DE PRUEBA, NO DEL PROYECTO
(`tests/fixtures/juego_validacion_integral.py`). No son una medicion de
campo ni un calculo de este repositorio: el generador
(`tests/apoyo/validacion_externa.py::generar_hy8`) las convierte, las compara
con las cifras del programa con `juicio_hy8` y escribe la tabla de §6.

POR QUE EN PIES. HY-8 imprime dos decimales. En metros eso es ±5 mm, que en
B-01 es ±2 % de la carga: la banda entera de «coincide». Leida en unidades
US, la misma tabla da 0.01 ft = 3 mm. Se guarda lo que HY-8 imprimio, en sus
unidades, y la conversion la hace el generador con `M_POR_FT` (exacto). La
lectura en SI de la misma corrida coincide dentro de su redondeo.

COMO SE CORRIO (las capturas y los proyectos `.hy8` estan fuera del
repositorio, en la carpeta de la corrida del dueño):
  - HY-8 8.0.1.2, build del 18 de febrero de 2025 (Help > About).
  - Outlet Control: Profiles; Exit Loss: Standard Method.
  - Un cruce por punto, un barril, n maximo del material, embocadura de la
    Tabla A.1 que §3 nombra (HY-8 las ofrece exactas: Square Edge with
    Headwall, Ke 0.5; Concrete Box 30-75° flare Wingwall, Ke 0.4).
  - Tailwater de elevacion constante = cota del receptor de §3; Roadway de
    cota constante = rasante; caudales 0 / Q / 1.3·Q.
  - Desborde: Roadway Discharge = 0.00 en los cuatro puntos hasta 1.3·Q.
    Las cuatro corridas son comparables (§2 del documento).

`control` es el que HY-8 marca en negrita en esa fila (la carga que
gobierna): «entrada» si es Inlet Control Depth, «salida» si es Outlet
Control Depth.
"""

VERSION_HY8 = "8.0.1.2 (build del 18 de febrero de 2025)"
FECHA_CORRIDA = "2026-11-28"

# Por punto, la fila del caudal de diseño de la Culvert Summary Table, en las
# unidades en que HY-8 la imprimio (ft, ft/s, cfs).
FILAS_DE_DISENO = {
    "A-01": {"Q_cfs": 41.21, "cota_carga_ft": 141.55,
             "carga_control_entrada_ft": 3.43,
             "carga_control_salida_ft": 2.83, "control": "entrada",
             "tipo_de_flujo": "5-S2n", "tirante_normal_ft": 2.05,
             "tirante_critico_ft": 2.10, "velocidad_salida_ft_s": 8.11},
    "A-02": {"Q_cfs": 16.95, "cota_carga_ft": 132.65,
             "carga_control_entrada_ft": 1.90,
             "carga_control_salida_ft": 1.03, "control": "entrada",
             "tipo_de_flujo": "1-S2n", "tirante_normal_ft": 1.10,
             "tirante_critico_ft": 1.32, "velocidad_salida_ft_s": 7.11},
    "B-01": {"Q_cfs": 3.35, "cota_carga_ft": 126.76,
             "carga_control_entrada_ft": 0.78,
             "carga_control_salida_ft": 0.39, "control": "entrada",
             "tipo_de_flujo": "1-JS1t", "tirante_normal_ft": 0.46,
             "tirante_critico_ft": 0.57, "velocidad_salida_ft_s": 1.68},
    "C-01": {"Q_cfs": 30.02, "cota_carga_ft": 123.11,
             "carga_control_entrada_ft": 1.88,
             "carga_control_salida_ft": 2.04, "control": "salida",
             "tipo_de_flujo": "3-M2t", "tirante_normal_ft": 1.39,
             "tirante_critico_ft": 1.22, "velocidad_salida_ft_s": 5.67},
}
