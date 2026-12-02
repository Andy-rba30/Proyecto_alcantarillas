"""
M10_espaciamiento.py
=====================
Fase 10 de la hoja de ruta: espaciamiento entre alcantarillas de alivio
(Familia B). Desde T-9 de la cadena T, y desde sus correcciones (auditoria
adversarial de T-9, 2026-11-13), cinco piezas:

    1. La CAPACIDAD admisible de la cuneta (Manual de Hidrologia num.
       4.1.2.1 a)): el menor del caudal con la cuneta llena y del que
       produce la velocidad limite de su revestimiento.

    2. VB2, la condicion LITERAL del Manual («Q manning > Q de aporte,
       Entonces el diseño está terminado», pag. impresa 177): el caudal de
       aporte del alivio contra esa capacidad. PUEDE FALLAR y no necesita el
       tramo (H1 de la auditoria: sin ella, VB1 cumplia con un aporte un
       82 % mayor que la capacidad).

    3. La longitud por capacidad de la cuneta (L_hidraulico), CALCULADA
       cuando no se declara (Sec. 10 punto 2):

           con el TRAMO conocido:   L_hidraulico = Q_adm · s / Q
           sin el tramo:            L_hidraulico = Q_adm / (q · b / 10^6)

       La primera es la condicion de VB2 escrita como longitud; la segunda
       conserva la escorrentia especifica del area tributaria por el ancho
       tributario, y AVISA cuando el area declarada no es la faja de un tramo
       (la longitud que el par implica supera el recorrido maximo).

    4. El espaciamiento MAXIMO (Sec. 10):

           espaciamiento_max = min(L_normativo, L_hidraulico)

    5. VB1, por TRAMO: el espaciamiento ADOPTADO -- la distancia entre el
       alivio y el extremo de su tramo de cuneta, de las progresivas del
       CSV -- contra el maximo. Hasta T-9 el paso 10.1 decia «cumple»
       comparando min(L_normativo, L_hidraulico) con L_normativo, que no
       podia fallar (INF-5.1.12). El extremo lo resuelve `extremo_del_tramo`:
       el inicio declarado, o la obra anterior en progresiva -- de Familia B,
       y de Familia A por el criterio 'obras_familia_a_extremo_de_cuneta'
       (decision C del dueño) --; los huecos que VB1 no mira se avisan.

L_normativo es el limite de num. 4.1.2.1 d), pag. 179: longitud maxima de
cuneta segun el regimen pluviometrico. La hoja de ruta lo ADOPTA en 200 m
-- el regimen normal de Piura es arido (250 m), pero el evento de diseno
relevante es el FEN, durante el cual la zona se comporta como region muy
lluviosa (Sec. 10, sensibilidad declarada (200, 250)) -- y ese valor vive en
`criterios_adoptados.valor('long_max_cuneta')`, nunca repetido aqui.

Lo que este modulo NO decide
----------------------------
* La SECCION de la cuneta: es el criterio 'seccion_cuneta' [A], con el minimo
  de la Tabla Nº 34 para la region muy lluviosa como valor de archivo
  (decision A del dueño) y el talud exterior como eleccion declarada.
* El CAUDAL de aporte: es el del punto (declarado, o calculado por la Fase
  1-bis) y llega de `servicio._fase_10`, que es el puente con la
  hidrologia: este modulo no importa `MH_hidrologia` (lo importa solo
  `servicio.py`, fijado por AST).
* La pendiente de la cuneta y el ancho tributario: datos del trazo
  (`S_cuneta`, `ancho_tributario_m`), que el CSV no trae.
* La seccion rectangular. La TRAPEZOIDAL (fila «>3000 mm/año» de la Tabla
  Nº 34, nota «*»: fondo minimo 0.30) se calcula desde VE-5 (lote catlic,
  ficha T9-01) cuando 'seccion_cuneta' declara `ancho_fondo_m` > 0, y se
  contrasta con el minimo de esa fila; con fondo 0 es la triangular que el
  num. 4.1.2.1 prefiere.
* El sentido del flujo en la cuneta: no es dato, y ningun texto lo supone.

Cual gobierna
-------------
El espaciamiento de diseno es el MENOR de los dos limites: cada uno es una
restriccion independiente y la que exige mas alivio es la que manda.
`Espaciamiento` lleva los dos por separado y la etiqueta de cual gobierna:
si es el normativo, el remedio es replantear alivios; si es el hidraulico,
esta en la cuneta (seccion, revestimiento, pendiente) o en el aporte.

Excepciones
-----------
    CriterioPendienteError   un criterio de la cuneta o 'long_max_cuneta'
                             dejado sin valor.
    DatoInvalidoError        una longitud, una pendiente, un ancho, un
                             caudal o una escorrentia que no es un numero
                             finito positivo; una seccion o un revestimiento
                             que burlan la puerta del criterio; un talud
                             interior mas empinado que el que admite la
                             Tabla 304.12; un inicio de tramo posterior a la
                             obra.
    LimiteNumericoError      la capacidad o el caudal por metro no son
                             positivos y finitos aunque cada dato lo sea.

Uso
---
    from src.modulos.M10_espaciamiento import espaciamiento_alivio

    espaciamiento = espaciamiento_alivio(L_hidraulico=180.0)
    espaciamiento.espaciamiento_max, espaciamiento.gobierna
"""

from __future__ import annotations

import math
from typing import Any, Optional, Sequence, Tuple

from src import criterios_adoptados as ca
from src import datos_sitio as ds
from src.constantes_normativas import (CUNETA_STRICKLER_T32,
                                       CUNETA_T32_ROTULO, CUNETA_T33_ROTULO,
                                       CUNETA_T33_MUY_CORTA_DURACION,
                                       CUNETA_VELOCIDAD_LIMITE_T33,
                                       CUNETA_Z1_MIN_T304_12,
                                       K_MANNING_SI,
                                       NUMERAL_PENDIENTE_DRENAJE_LONGITUDINAL,
                                       PENDIENTE_DRENAJE_LONGITUDINAL,
                                       PENDIENTE_MIN_CUNETA_DG2018)
# --- VE-5 (catlic, T9-01) --- el minimo de la seccion trapezoidal (Tabla Nº 34).
from src.constantes_normativas import (CUNETA_DIMENSIONES_MINIMAS_T34,
                                       CUNETA_FILA_TRAPEZOIDAL_T34,
                                       CUNETA_FONDO_MIN_TRAPEZOIDAL_T34,
                                       CUNETA_PRECIPITACION_MIN_FILA_T34)
from src.dominios import METROS_POR_KM
from src.modelos import (CAPACIDAD_CUNETA_LLENA, CAPACIDAD_VELOCIDAD_LIMITE,
                         CIFRAS_FACTOR, CIFRAS_FINA, CIFRAS_MAGNITUD,
                         CODIGO_VB1, ORIGEN_L_CALCULADO, ORIGEN_L_DECLARADO,
                         CapacidadCuneta, CaudalDeDiseno, DatoFaltanteError,
                         DatoInvalidoError,
                         EleccionDeProyecto, Espaciamiento,
                         LimiteNumericoError, LongitudHidraulica, Magnitud,
                         TipoDeVeredicto, TramoDeAlivio, Umbral, Verificacion,
                         Veredicto, paso,
                         GobiernaEspaciamiento, ReferenciaNormativa)
from src.modelos import (CODIGO_VB2, METODO_APORTE_AREA,   # --- T-9 (correcciones) ---
                         METODO_APORTE_TRAMO, AporteDelAlivio, ExtremoDeTramo,
                         Familia)
# --- Fase 10 con bordillo (2026-12-02) --- HEC-22 [C] y los dos lados.
from src.constantes_normativas import (
    HEC22_EXPONENTE_SL, HEC22_EXPONENTE_SX, HEC22_EXPONENTE_T, HEC22_KU_SI,
    HEC22_N_INCREMENTO_SEDIMENTO, HEC22_N_TABLA_5_3,
    HEC22_PENDIENTE_CUNETA_BORDILLO_DESEABLE,
    HEC22_PENDIENTE_CUNETA_BORDILLO_MINIMA)
from src.modelos import (CAPACIDAD_ALTURA_BORDILLO, CAPACIDAD_ANCHO_ADMISIBLE,
                         CODIGO_VB1_MAYOR, CODIGO_VB2_MAYOR, LADO_MAYOR,
                         LADO_MENOR, METODO_APORTE_DOS_TRAMOS,
                         CapacidadBordillo)
from src.normativa.citas import MC_HHD_CUNETA as _cita_cuneta
from src.tolerancias import TOL_BRENT, TOL_UMBRAL_NORMATIVO

# LA PAGINA SE LEE DEL REGISTRO, no se repite: NOR-HID-02 se cerro en S12
# corrigiendo la cita (MC_HHD_CUNETA, pag. impresa 179) y este texto -- el
# que la memoria IMPRIME -- siguio en 178 hasta EXT-6 (PC-30). Un test lo
# compara con `MC_HHD_CUNETA.pagina_impresa` para que no vuelva a pasar.
NUMERAL_FASE_10 = ReferenciaNormativa(
    seccion_hoja_ruta="Fase 10",
    numeral_norma="Manual de Hidrologia, Hidraulica y Drenaje (MTC), "
                  f"num. 4.1.2.1 d), pag. {_cita_cuneta.pagina_impresa}",
)

# --- T-9 (correcciones, H1) --- el de VB2: la condicion del apartado a).
NUMERAL_FASE_10_CAPACIDAD = ReferenciaNormativa(
    seccion_hoja_ruta="Fase 10",
    numeral_norma="Manual de Hidrologia, Hidraulica y Drenaje (MTC), "
                  "num. 4.1.2.1 a), pag. 177",
)

# --- Fase 10 con bordillo --- el de VB2 cuando el canal es el bordillo: la
# capacidad de HEC-22 [C] y el paso 3 de su espaciamiento de sumideros.
NUMERAL_FASE_10_BORDILLO = ReferenciaNormativa(
    seccion_hoja_ruta="Fase 10",
    numeral_norma="HEC-22 4a ed. (FHWA-HIF-24-006), num. 5.3.1, Ec. (5.2), "
                  "pag. 47 y num. 7.4.2, paso 3, pag. 116 [C]",
)

CRITERIO_LONG_MAX_CUNETA = "long_max_cuneta"
# --- T-9 --- Los tres criterios de la cuneta. Se escriben aqui con su clave
# literal: `variables_entrada` atribuye el consumo de un criterio al modulo
# que escribe su clave, y este es el que la invoca.
CRITERIO_SECCION_CUNETA = "seccion_cuneta"
CRITERIO_REVESTIMIENTO_CUNETA = "revestimiento_cuneta"
CRITERIO_LECTURA_VELOCIDAD = "lectura_velocidad_limite_cuneta"
LECTURA_EXTREMO_INFERIOR = "extremo_inferior"
LECTURA_EXTREMO_SUPERIOR = "extremo_superior"

# --- T-9 (correcciones; decision C del dueño) --- si una obra de Familia A
# cierra el tramo de cuneta del alivio siguiente.
CRITERIO_OBRA_A_EXTREMO = "obras_familia_a_extremo_de_cuneta"
OBRA_A_ES_EXTREMO = "si"
OBRA_A_NO_ES_EXTREMO = "no"

CODIGO_CAPACIDAD = "10.2"
CODIGO_APORTE = "10.3"
CODIGO_L_HIDRAULICO = "10.4"
CODIGO_ESPACIAMIENTO = "10.1"
CODIGO_TRAMO = "10.5"
CODIGO_APORTE_CAPACIDAD = "10.6"      # VB2 (correcciones de T-9, H1)

ORIGEN_EXTREMO_OBRA_B = "la obra de Familia B anterior en progresiva (CSV)"
ORIGEN_EXTREMO_OBRA_A = (
    "la obra de Familia A anterior en progresiva (CSV), que cierra el tramo "
    f"por el criterio '{CRITERIO_OBRA_A_EXTREMO}'")
ORIGEN_EXTREMO_DECLARADO = ("el inicio del tramo declarado para el punto "
                            "(dato externo `inicio_tramo_cuneta_km`)")
ORIGEN_EXTREMO_NINGUNO = "ninguno"
EXTREMO_DECLARADO = "inicio declarado"
# Los datos que destraban VB1 cuando no se evaluo (H2): el servicio los
# registra como `Bloqueo` del punto.
FALTA_EXTREMO = "inicio_tramo_cuneta_km"
FALTA_MAXIMO = "L_hidraulico_m"

# Sin presuponer el sentido del flujo (H3): VB1 mide, de cada alivio, el
# tramo del lado de PROGRESIVAS MENORES.
AVISO_TRAMO_SIN_EXTREMO = (
    "VB1 (espaciamiento entre alivios) NO SE EVALUO: el tramo de cuneta del "
    "lado de progresivas menores de esta alcantarilla de alivio no tiene "
    "extremo -- ninguna obra anterior en progresiva que lo cierre (de "
    "Familia B, o de Familia A con el criterio "
    f"'{CRITERIO_OBRA_A_EXTREMO}' = {OBRA_A_ES_EXTREMO}) ni "
    "`inicio_tramo_cuneta_km` declarado --, y la longitud del tramo no se "
    "supone. Declararlo en --datos-externos para verificarlo")
AVISO_VB2_SIN_PENDIENTE = (
    "VB2 (caudal de aporte frente a la capacidad de la cuneta) NO SE "
    "EVALUO: falta la pendiente de la cuneta (`S_cuneta`, por "
    "--datos-externos), sin la que la capacidad no se calcula. La longitud "
    "por capacidad se declaro (`L_hidraulico_m`) y no se exige el dato: "
    "quien la declara declara que la cuneta conduce su aporte hasta ella")
AVISO_VB2_SIN_PENDIENTE_NI_LONGITUD = (
    "VB2 (caudal de aporte frente a la capacidad de la cuneta) NO SE "
    "EVALUO: falta la pendiente de la cuneta (`S_cuneta`, por "
    "--datos-externos), sin la que la capacidad no se calcula; por la misma "
    "falta la Fase 10 del punto se detiene (ver su bloqueo)")

# ---------------------------------------------------------------------------
# --- Fase 10 con bordillo (2026-12-02) ---
# ---------------------------------------------------------------------------
# EL TIPO DE DRENAJE LONGITUDINAL. Criterio OPCIONAL: sin declararlo es la
# cuneta, y la Fase 10 es la de siempre (no se lee ninguno de los otros dos).
# Con «bordillo», la capacidad es la de la cuneta de calzada que forman el
# pavimento y el bordillo (HEC-22, Ec. (5.2) [C]); la longitud por capacidad,
# el espaciamiento maximo y VB1 no cambian.
CRITERIO_TIPO_DRENAJE = "tipo_drenaje_longitudinal"
CRITERIO_SECCION_BORDILLO = "seccion_bordillo"
CRITERIO_USO_MAX_BORDILLO = "uso_max_capacidad_bordillo"
TIPO_CUNETA = "cuneta"
TIPO_BORDILLO = "bordillo"
TIPOS_DE_DRENAJE = (TIPO_CUNETA, TIPO_BORDILLO)
CAMPOS_SECCION_BORDILLO = ("altura_m", "ancho_inundacion_admisible_m", "n")
# La pendiente transversal junto al bordillo, dato externo por punto (o
# global). La longitudinal es `S_cuneta`: en HEC-22 el triangulo pavimento-
# bordillo ES la cuneta («gutter»), y su pendiente es la misma magnitud.
DATO_SX_BORDILLO = "Sx_bordillo"
AVISO_VB2_SIN_PENDIENTES_BORDILLO = (
    "VB2 (caudal de aporte frente a la capacidad del bordillo) NO SE "
    "EVALUO: falta la pendiente longitudinal (`S_cuneta`) o la transversal "
    "junto al bordillo (`Sx_bordillo`), por --datos-externos, sin las que la "
    "capacidad de la Ec. (5.2) de HEC-22 no se calcula. La longitud por "
    "capacidad se declaro (`L_hidraulico_m`) y no se exigen los datos: "
    "quien la declara declara que el bordillo conduce su aporte hasta ella")
AVISO_VB2_SIN_PENDIENTES_BORDILLO_NI_LONGITUD = (
    "VB2 (caudal de aporte frente a la capacidad del bordillo) NO SE "
    "EVALUO: falta la pendiente longitudinal (`S_cuneta`) o la transversal "
    "junto al bordillo (`Sx_bordillo`), por --datos-externos, sin las que la "
    "capacidad no se calcula; por la misma falta la Fase 10 del punto se "
    "detiene (ver su bloqueo)")
# EL TRAMO DEL LADO DE PROGRESIVAS MAYORES (`fin_tramo_cuneta_km`).
DATO_FIN_TRAMO = "fin_tramo_cuneta_km"
EXTREMO_FIN_DECLARADO = "fin declarado"
ORIGEN_EXTREMO_FIN_DECLARADO = ("el fin del tramo declarado para el punto "
                                "(dato externo `fin_tramo_cuneta_km`)")


def _lectura(cita_id: str) -> str:
    """
    El texto de la `Interpretacion` que cuelga de una cita, LEIDO DEL
    REGISTRO (el patron de M6 y de MH): lo que el proyecto lee en la fuente
    se imprime en la cara del proyecto con las palabras con que el registro
    lo declara, y no se redacta por segunda vez aqui.
    """
    from src.normativa import registro as _registro    # perezoso: ciclo
    return ("LECTURA DEL PROYECTO, no texto de la fuente. "
            + _registro.construir().cita(cita_id).interpretacion.texto)


def _nota_al_pie_t33(marca: str) -> str:
    """La nota al pie de la Tabla Nº 33 con esa marca, leida del registro."""
    from src.normativa import registro as _registro    # perezoso: ciclo
    for nota in _registro.construir().tabla("MC_HHD.T33").notas_al_pie:
        if nota.marca == marca:
            return nota.texto.texto
    return ""


def _finito_positivo(campo: str, valor: float, que: str,
                     id_punto: Optional[str] = None) -> float:
    """Guardia de segunda linea con la forma de MAT-D13: en positivo y negada."""
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) \
            or not (math.isfinite(valor) and valor > 0):
        raise DatoInvalidoError(
            campo=campo, valor=valor, id_punto=id_punto,
            motivo=f"{que} tiene que ser un numero finito positivo (Fase 10)")
    return float(valor)


# ===========================================================================
# 1. Capacidad de la cuneta (num. 4.1.2.1 a))
# ===========================================================================

def geometria_triangular(*, y: float, Z1: float, Z2: float
                         ) -> Tuple[float, float, float]:
    """
    (A, P, Rh) de la seccion triangular de taludes 1:Z1 y 1:Z2 (V:H) con
    tirante y (Figura Nº 27 del num. 4.1.2.1):

        A  = (Z1 + Z2) · y² / 2
        P  = y · (√(1 + Z1²) + √(1 + Z2²))
        Rh = A / P

    No usa las ecuaciones (4.1), (4.3), (4.4) ni (4.6) del ejemplo del
    Manual, que no reproducen la geometria que nombran (ver la nota de la
    cita MC_HHD.4.1.2.1a#VELOCIDAD).
    """
    A = (Z1 + Z2) * y ** 2 / 2
    P = y * (math.sqrt(1 + Z1 ** 2) + math.sqrt(1 + Z2 ** 2))
    return A, P, A / P


def geometria_cuneta(*, y: float, Z1: float, Z2: float, b: float
                     ) -> Tuple[float, float, float]:
    """
    --- VE-5 (catlic, T9-01) --- (A, P, Rh) de la cuneta de taludes 1:Z1 y
    1:Z2 (V:H) con fondo `b` y tirante y: la triangular de la Figura Nº 27
    con b = 0, y la TRAPEZOIDAL de la nota «*» de la Tabla Nº 34 (num.
    4.1.2.1 c), pag. impresa 178) con b > 0:

        A  = b · y + (Z1 + Z2) · y² / 2
        P  = b + y · (√(1 + Z1²) + √(1 + Z2²))
        Rh = A / P
    """
    if not b > 0:
        return geometria_triangular(y=y, Z1=Z1, Z2=Z2)
    A = b * y + (Z1 + Z2) * y ** 2 / 2
    P = b + y * (math.sqrt(1 + Z1 ** 2) + math.sqrt(1 + Z2 ** 2))
    return A, P, A / P


def _fondo_declarado(seccion: dict, id_punto: Optional[str]) -> float:
    """
    El fondo de la cuneta (VE-5, T9-01): 0 es la triangular. Con fondo, la
    nota «*» de la Tabla Nº 34 pide al menos 0.30 m y la fila «>3000 mm/año»
    sus minimos de profundidad y ancho (`_exigir_minimo_trapezoidal`). El
    campo es obligatorio, como en la puerta del criterio: sin el, no se sabe
    que seccion se declaro y no se le supone una.
    """
    b = seccion.get("ancho_fondo_m")
    if isinstance(b, bool) or not isinstance(b, (int, float)) \
            or not (math.isfinite(b) and b >= 0
                    and b < seccion["ancho_m"]):
        raise DatoInvalidoError(
            f"{CRITERIO_SECCION_CUNETA}.ancho_fondo_m", valor=b,
            id_punto=id_punto,
            motivo="el fondo de la cuneta tiene que ser finito, no negativo "
                   "(0 = triangular) y menor que el ancho")
    return float(b)


def _exigir_minimo_trapezoidal(d: float, a: float, b: float,
                               id_punto: Optional[str]) -> None:
    """
    Una cuneta con fondo es la seccion TRAPEZOIDAL de la Tabla Nº 34 (num.
    4.1.2.1 c), pag. impresa 178, PDF 181), fila «Muy lluviosa (>3000
    mm/año)»: profundidad 0.30*, ancho 1.20, «* Sección Trapezoidal con un
    ancho mínimo de fondo de 0.30». La tabla lo EXIGE («las dimensiones
    mínimas serán»): por debajo es `DatoInvalidoError`, con el par culpable.
    Es la unica fila que la fuente da para una seccion con fondo.
    """
    d_min, a_min = CUNETA_DIMENSIONES_MINIMAS_T34[CUNETA_FILA_TRAPEZOIDAL_T34]
    b_min = CUNETA_FONDO_MIN_TRAPEZOIDAL_T34
    for campo, valor, minimo in (("ancho_fondo_m", b, b_min),
                                 ("profundidad_m", d, d_min),
                                 ("ancho_m", a, a_min)):
        if not valor >= minimo - TOL_UMBRAL_NORMATIVO:
            raise DatoInvalidoError(
                f"{CRITERIO_SECCION_CUNETA}.{campo}", valor=valor,
                id_punto=id_punto,
                motivo=f"la cuneta con fondo (ancho_fondo_m = {b:g} m) es la "
                       f"seccion trapezoidal de la Tabla Nº 34, fila «Muy "
                       f"lluviosa (>3000 mm/año)», cuyo minimo de {campo} es "
                       f"{minimo:g} m (nota «*»: fondo minimo 0.30)")


# --- VE-7 lote B, B11 (ficha VE5-CAT-02) --- la region pluvial del corredor.
DATO_PRECIPITACION_ANUAL = "precipitacion_anual_corredor_mm"
# La fila que 'seccion_cuneta' supone para la triangular mientras el dato no
# se declare: la region muy lluviosa que el proyecto adopta por el FEN (la
# misma de 'long_max_cuneta').
FILA_SUPUESTA_TRIANGULAR_T34 = "muy_lluviosa_1600_3000"


def fila_de_la_tabla_34(P_anual_mm: float) -> str:
    """
    --- VE-7 lote B, B11 --- La fila de la Tabla Nº 34 (num. 4.1.2.1 c), pag.
    impresa 178) de la region pluvial con precipitacion anual `P_anual_mm`:
    la del mayor limite inferior que P alcanza
    (`CUNETA_PRECIPITACION_MIN_FILA_T34`). La fuente deja fuera exactamente
    3000 mm/año («<3000» y «>3000»): cae en la fila trapezoidal por la
    convencion de limite inferior cerrado de los rotulos (dictamen Fable,
    2a), y la nota del paso dice que la fuente no cubre ese valor.
    """
    fila = CUNETA_PRECIPITACION_MIN_FILA_T34[0][0]
    for clave, minimo in CUNETA_PRECIPITACION_MIN_FILA_T34:
        if P_anual_mm >= minimo:
            fila = clave
    return fila


def _contrastar_con_la_tabla_34(d: float, a: float, b: float,
                                id_punto: Optional[str]
                                ) -> Tuple[str, Optional[float], str]:
    """
    --- VE-7 lote B, B11 (VE5-CAT-02; decision del consultor Fable, triaje
    VE-7, 2026-11-20) --- La seccion declarada contra SU fila de la Tabla Nº
    34. Devuelve (fila, P o None, aviso o "").

    Con [S] 'precipitacion_anual_corredor_mm' declarado, la fila sale de la
    precipitacion (`fila_de_la_tabla_34`) y la tabla EXIGE sus minimos («las
    dimensiones mínimas serán»): en la fila de mas de 3000 mm/año la seccion
    es TRAPEZOIDAL (una triangular es `DatoInvalidoError`) con 0.30 de
    profundidad, 1.20 de ancho y 0.30 de fondo; en las demas, la profundidad
    y el ancho de la fila. Sin el dato, lo de siempre y un aviso de que la
    fila no se verifico: la trapezoidal contra la fila de mas de 3000, y la
    triangular contra la ventana del criterio, que es la de la fila que
    supone (`FILA_SUPUESTA_TRIANGULAR_T34`; con fondo, la puerta baja el
    piso a 0.30, `criterios_adoptados._PISO_CONDICIONADO`).
    """
    P = ds.valor_si_declarado(DATO_PRECIPITACION_ANUAL)
    if P is None:
        # --- dictamen Fable (2b) --- la profundidad bajo 0.40 solo la
        # concede la fila de mas de 3000 mm/año, y sin la precipitacion esa
        # fila no esta verificada: se detiene en el dato que falta.
        d_tri = CUNETA_DIMENSIONES_MINIMAS_T34[FILA_SUPUESTA_TRIANGULAR_T34][0]
        if b > 0 and not d >= d_tri - TOL_UMBRAL_NORMATIVO:
            raise DatoFaltanteError(
                DATO_PRECIPITACION_ANUAL, id_punto=id_punto,
                detalle=f"la cuneta trapezoidal declarada tiene {d:g} m de "
                        f"profundidad, y la profundidad < {d_tri:g} m solo "
                        "la concede la fila >3000 mm/año de la Tabla Nº 34: "
                        "declarar la precipitacion anual del corredor "
                        "(estudio hidrologico)")
        fila = (CUNETA_FILA_TRAPEZOIDAL_T34 if b > 0
                else FILA_SUPUESTA_TRIANGULAR_T34)
        aviso = (f"fila de la Tabla Nº 34 no verificada: falta el dato de "
                 f"sitio '{DATO_PRECIPITACION_ANUAL}' [S] (estudio "
                 f"hidrologico); la seccion declarada supone la fila "
                 f"«{_rotulo_t34(fila)}», cuyo minimo exige la ventana del "
                 "criterio y no esta verificado contra la region pluvial")
        if b > 0:
            _exigir_minimo_trapezoidal(d, a, b, id_punto)
        return fila, None, aviso
    else:
        fila = fila_de_la_tabla_34(P)
        aviso = ""
        if fila == CUNETA_FILA_TRAPEZOIDAL_T34 and not b > 0:
            raise DatoInvalidoError(
                f"{CRITERIO_SECCION_CUNETA}.ancho_fondo_m", valor=b,
                id_punto=id_punto,
                motivo=f"con {P:g} mm/año ('{DATO_PRECIPITACION_ANUAL}') la "
                       f"fila de la Tabla Nº 34 es «{_rotulo_t34(fila)}», "
                       "cuyo minimo es la seccion TRAPEZOIDAL (nota «*»: "
                       f"fondo minimo {CUNETA_FONDO_MIN_TRAPEZOIDAL_T34:g}); "
                       "la cuneta declarada es triangular (ancho_fondo_m = 0)")
    if b > 0:
        _exigir_minimo_trapezoidal(d, a, b, id_punto)
    if fila != CUNETA_FILA_TRAPEZOIDAL_T34:
        d_min, a_min = CUNETA_DIMENSIONES_MINIMAS_T34[fila]
        for campo, valor, minimo in (("profundidad_m", d, d_min),
                                     ("ancho_m", a, a_min)):
            if not valor >= minimo - TOL_UMBRAL_NORMATIVO:
                raise DatoInvalidoError(
                    f"{CRITERIO_SECCION_CUNETA}.{campo}", valor=valor,
                    id_punto=id_punto,
                    motivo=f"la fila «{_rotulo_t34(fila)}» de la Tabla Nº 34 "
                           f"exige {campo} >= {minimo:g} m"
                           + (f" (precipitacion de {P:g} mm/año)"
                              if P is not None else
                              " (la que la seccion supone; sin el dato "
                              f"'{DATO_PRECIPITACION_ANUAL}')"))
    return fila, P, aviso


def _rotulo_t34(fila: str) -> str:
    """El rotulo literal de la fila de la Tabla Nº 34, leido del registro."""
    from src.normativa import registro as _registro    # perezoso: ciclo
    tabla = _registro.construir().tabla("MC_HHD.T34")
    return next(f.etiqueta_literal for f in tabla.filas
                if tabla.clave_corta(f) == fila)


def _seccion_declarada(id_punto: Optional[str]) -> dict:
    seccion = ca.valor(CRITERIO_SECCION_CUNETA)
    if not isinstance(seccion, dict):
        raise DatoInvalidoError(
            CRITERIO_SECCION_CUNETA, valor=seccion, id_punto=id_punto,
            motivo="la seccion de la cuneta es un dict con profundidad_m, "
                   "ancho_m, talud_exterior_HV y borde_libre_m")
    for campo in ("profundidad_m", "ancho_m", "talud_exterior_HV"):
        _finito_positivo(f"{CRITERIO_SECCION_CUNETA}.{campo}",
                         seccion.get(campo), campo, id_punto)
    borde = seccion.get("borde_libre_m")
    if isinstance(borde, bool) or not isinstance(borde, (int, float)) \
            or not (math.isfinite(borde) and borde >= 0
                    and borde < seccion["profundidad_m"]):
        raise DatoInvalidoError(
            f"{CRITERIO_SECCION_CUNETA}.borde_libre_m", valor=borde,
            id_punto=id_punto,
            motivo="el borde libre tiene que ser finito, no negativo y "
                   "menor que la profundidad de la cuneta")
    return seccion


def _revestimiento_declarado(id_punto: Optional[str]) -> Tuple[str, str, str]:
    clave = ca.valor(CRITERIO_REVESTIMIENTO_CUNETA)
    filas = ca.REVESTIMIENTOS_CUNETA.get(clave)
    if filas is None:
        raise DatoInvalidoError(
            CRITERIO_REVESTIMIENTO_CUNETA, valor=clave, id_punto=id_punto,
            motivo="los revestimientos admitidos son "
                   + ", ".join(ca.REVESTIMIENTOS_CUNETA))
    fila_32, fila_33 = filas
    return clave, fila_32, fila_33


def _lectura_declarada(id_punto: Optional[str]) -> str:
    lectura = ca.valor(CRITERIO_LECTURA_VELOCIDAD)
    if lectura not in (LECTURA_EXTREMO_INFERIOR, LECTURA_EXTREMO_SUPERIOR):
        raise DatoInvalidoError(
            CRITERIO_LECTURA_VELOCIDAD, valor=lectura, id_punto=id_punto,
            motivo=f"las lecturas admitidas son {LECTURA_EXTREMO_INFERIOR} y "
                   f"{LECTURA_EXTREMO_SUPERIOR}")
    return lectura


def caudal_a_velocidad(*, v: float, n: float, S: float, Z1: float,
                       Z2: float, b: float = 0.0) -> Tuple[float, float]:
    """
    (tirante, caudal) con que la velocidad de Manning en la seccion
    triangular es `v`: ecuaciones (4.2) y (4.5) del num. 4.1.2.1 a),

        Rh_v = (n · v / (K_M · √S))^(3/2)

    y, como en el triangulo Rh = c · y con c = (Z1 + Z2) / (2 · (√(1 + Z1²) +
    √(1 + Z2²))), el tirante es Rh_v / c y el caudal A(y_v) · v.

    --- VE-5 (T9-01) --- Con fondo b > 0 (trapezoidal) Rh no es lineal en y:
    el tirante se resuelve con brentq sobre Rh(y) = Rh_v. Como Rh < y en el
    trapecio, la raiz esta por encima de Rh_v, y el techo se dobla hasta
    encerrarla (Rh crece sin cota con el tirante).
    """
    Rh_v = (n * v / (K_MANNING_SI * math.sqrt(S))) ** (3 / 2)  # literal-ok: exponente de las ecuaciones (4.2) y (4.5) del num. 4.1.2.1 a)
    if not b > 0:
        c = (Z1 + Z2) / (2 * (math.sqrt(1 + Z1 ** 2) + math.sqrt(1 + Z2 ** 2)))
        y_v = Rh_v / c
        A_v, _P, _R = geometria_triangular(y=y_v, Z1=Z1, Z2=Z2)
        return y_v, A_v * v

    def exceso(y: float) -> float:
        return geometria_cuneta(y=y, Z1=Z1, Z2=Z2, b=b)[2] - Rh_v

    y_lo = Rh_v
    y_hi = 2 * Rh_v
    while not exceso(y_hi) > 0:
        y_hi *= 2
    from scipy.optimize import brentq   # perezoso: `import cli` no carga scipy (PC-10)
    y_v = brentq(exceso, y_lo, y_hi, xtol=TOL_BRENT)
    A_v, _P, _R = geometria_cuneta(y=y_v, Z1=Z1, Z2=Z2, b=b)
    return y_v, A_v * v


def aviso_de_pendiente(S: float) -> str:
    """
    El aviso de una pendiente de cuneta fuera de la banda del num. 4.1.2 c)
    del Manual (0.5 % < i < 2 %), o "" si cae dentro. No detiene nada: la
    pendiente es un dato del trazo, y el DG-2018 (num. 304.11) da otro
    minimo para la cuneta revestida (0.2 %), que el aviso nombra.
    """
    minimo, maximo = PENDIENTE_DRENAJE_LONGITUDINAL
    if minimo < S < maximo:
        return ""
    lado = ("por debajo de la condicion de autolimpieza" if not S > minimo
            else "por encima de la que produciria velocidades erosivas")
    return (f"pendiente de la cuneta S = {S:.4f} m/m {lado}: el Manual de "
            f"Hidrologia ({NUMERAL_PENDIENTE_DRENAJE_LONGITUDINAL}) pide "
            f"{minimo:.3f} < i < {maximo:.3f}; el DG-2018 (num. 304.11) da "
            f"como minimas absolutas "
            f"{PENDIENTE_MIN_CUNETA_DG2018['revestida']:.3f} para cuneta "
            f"revestida y {PENDIENTE_MIN_CUNETA_DG2018['sin_revestir']:.3f} "
            f"sin revestir. La capacidad se calculo con la pendiente "
            f"declarada")


def aviso_de_talud_interior(Z1: float, id_punto: Optional[str] = None) -> str:
    """
    --- T-9 (correcciones, H5) --- El talud interior 1:Z1 contra la Tabla
    304.12 que el num. 4.1.2.1 reproduce (pag. impresa 173): la tabla da
    inclinaciones MAXIMAS por velocidad de diseño e IMDA, que el programa no
    conoce. Un talud mas empinado que 1:2 no lo admite ninguna fila y es
    `DatoInvalidoError`; entre 1:2 y 1:3, y entre 1:3 y 1:4, vale solo para
    algunas filas y se AVISA de cuales deja fuera. "" desde 1:4.
    """
    tope = CUNETA_Z1_MIN_T304_12
    if not Z1 >= tope["casos_muy_especiales"] - TOL_UMBRAL_NORMATIVO:
        raise DatoInvalidoError(
            f"{CRITERIO_SECCION_CUNETA}.ancho_m / profundidad_m", valor=Z1,
            id_punto=id_punto,
            motivo=f"el talud interior 1:{Z1:.2f} (V:H, Z1 = a/d) es mas "
                   f"empinado que el 1:{tope['casos_muy_especiales']:g} que "
                   "la Tabla 304.12 (num. 4.1.2.1 del Manual de Hidrologia) "
                   "admite solo en casos muy especiales: ninguna fila lo "
                   "admite")
    if not Z1 >= tope["general"] - TOL_UMBRAL_NORMATIVO:
        return (f"talud interior de la cuneta 1:{Z1:.2f} (V:H): la Tabla "
                f"304.12 lo admite solo con velocidad de diseño menor de 70 "
                f"km/h e IMDA menor de 750 veh/dia, y aun asi solo en casos "
                f"muy especiales (llamada (*) de la tabla); en las demas filas "
                f"pide 1:"
                f"{tope['general']:g} o 1:{tope['vd_mas_70_imda_mas_750']:g}")
    if not Z1 >= tope["vd_mas_70_imda_mas_750"] - TOL_UMBRAL_NORMATIVO:
        return (f"talud interior de la cuneta 1:{Z1:.2f} (V:H): vale con "
                f"velocidad de diseño menor de 70 km/h o IMDA menor de 750 "
                f"veh/dia; con las dos mayores la Tabla 304.12 pide 1:"
                f"{tope['vd_mas_70_imda_mas_750']:g}. La velocidad de diseño "
                f"y el IMDA no son datos del programa")
    return ""


def capacidad_cuneta(*, S_cuneta: float,
                     id_punto: Optional[str] = None) -> CapacidadCuneta:
    """
    Capacidad admisible de la cuneta triangular, num. 4.1.2.1 a) del Manual
    de Hidrologia (pag. impresa 174): «Se rige por dos límites: Caudal que
    transita con la cuneta llena; Caudal que produce la velocidad máxima
    admisible». Con la ecuacion de Manning (117):

        y_u    = d − borde_libre
        Q_llena = (K_M / n) · A(y_u) · Rh(y_u)^(2/3) · S^(1/2)
        Q_v    = A(y_v) · v_lim,   Rh(y_v) = (n · v_lim / √S)^(3/2)
        Q_adm  = min(Q_llena, Q_v)

    n = 1/K de la Tabla Nº 32 y v_lim un extremo de la Tabla Nº 33, por los
    criterios 'revestimiento_cuneta' y 'lectura_velocidad_limite_cuneta'; la
    seccion es 'seccion_cuneta'. Como la velocidad crece con el tirante en
    el triangulo, Q_v < Q_llena exactamente cuando la cuneta llena superaria
    la velocidad limite: entonces gobierna la velocidad, y se avisa.

    Desde las correcciones de la auditoria de T-9 el talud interior Z1 = a/d
    se contrasta con la Tabla 304.12 (`aviso_de_talud_interior`), el paso
    declara que el n sale de la Tabla Nº 32 y no de la Nº 09 (que el mismo
    apartado nombra), imprime la nota «*» de la Tabla Nº 33 desde el
    registro, y dice que la cuneta del modelo es la del tramo y no la del
    cruce (las tres lecturas, como `Interpretacion` del registro).
    """
    S = _finito_positivo("S_cuneta", S_cuneta,
                         "la pendiente longitudinal de la cuneta", id_punto)
    seccion = _seccion_declarada(id_punto)
    revestimiento, fila_32, fila_33 = _revestimiento_declarado(id_punto)
    lectura = _lectura_declarada(id_punto)

    d = float(seccion["profundidad_m"])
    a = float(seccion["ancho_m"])
    Z2 = float(seccion["talud_exterior_HV"])
    borde = float(seccion["borde_libre_m"])
    b = _fondo_declarado(seccion, id_punto)
    # --- VE-7 lote B, B11 --- la fila de la Tabla Nº 34 que rige.
    fila_t34, P_anual, aviso_t34 = _contrastar_con_la_tabla_34(d, a, b,
                                                               id_punto)
    # El ancho se mide del borde de la rasante a la vertical del vertice
    # (Figura Nº 27); con fondo, a la vertical del pie del talud exterior: el
    # talud interior cubre a − b. Lectura del proyecto (VE-5, T9-01), la
    # unica con la que las cuatro filas de la Tabla Nº 34 dan Z1 de 2.5 a 3.
    Z1 = (a - b) / d
    aviso_talud = aviso_de_talud_interior(Z1, id_punto)
    y_u = d - borde
    K = CUNETA_STRICKLER_T32[fila_32]
    n = 1 / K
    v_min, v_max = (CUNETA_VELOCIDAD_LIMITE_T33[fila_33][0],
                    CUNETA_VELOCIDAD_LIMITE_T33[fila_33][-1])
    v_lim = v_min if lectura == LECTURA_EXTREMO_INFERIOR else v_max
    v_otra = v_max if lectura == LECTURA_EXTREMO_INFERIOR else v_min

    A, _P, Rh = geometria_cuneta(y=y_u, Z1=Z1, Z2=Z2, b=b)
    Q_llena = (K_MANNING_SI / n) * A * Rh ** (2 / 3) * S ** (1 / 2)  # literal-ok: exponentes de Manning, ecuacion (117) del num. 4.1.2.1 a)
    V_llena = Q_llena / A
    y_v, Q_v = caudal_a_velocidad(v=v_lim, n=n, S=S, Z1=Z1, Z2=Z2, b=b)
    _y_otra, Q_v_otra = caudal_a_velocidad(v=v_otra, n=n, S=S, Z1=Z1, Z2=Z2,
                                           b=b)
    Q_adm = min(Q_llena, Q_v)
    Q_adm_otra = min(Q_llena, Q_v_otra)
    if not (math.isfinite(Q_adm) and Q_adm > 0):
        raise LimiteNumericoError(
            "capacidad de la cuneta", valor=Q_adm, id_punto=id_punto,
            motivo=f"la capacidad no es un caudal positivo con la seccion "
                   f"{seccion} y S = {S:g}")
    gobierna = (CAPACIDAD_VELOCIDAD_LIMITE if Q_v < Q_llena
                else CAPACIDAD_CUNETA_LLENA)

    avisos = []
    pendiente = aviso_de_pendiente(S)
    if pendiente:
        avisos.append(pendiente)
    if aviso_talud:
        avisos.append(aviso_talud)
    if aviso_t34:
        avisos.append(aviso_t34)
    notas = [
        (f"Talud interior Z1 = a / d = {a:g} / {d:g} = {Z1:.3f} (Figura Nº 27: "
         "el ancho se mide del borde de la rasante a la vertical del vertice)."
         if not b > 0 else
         f"Seccion TRAPEZOIDAL con fondo b = {b:g} m (Tabla Nº 34, fila «Muy "
         f"lluviosa (>3000 mm/año)», nota «*»: fondo minimo "
         f"{CUNETA_FONDO_MIN_TRAPEZOIDAL_T34:g}). Talud interior Z1 = (a − b) "
         f"/ d = ({a:g} − {b:g}) / {d:g} = {Z1:.3f}: LECTURA DEL PROYECTO, el "
         "ancho se mide del borde de la rasante a la vertical del pie del "
         "talud exterior (con ella la fila da Z1 = 3, como la triangular de "
         "1600 a <3000 mm/año); la fuente no dibuja la seccion trapezoidal."),
        (f"Tabla Nº 34: fila «{_rotulo_t34(fila_t34)}» con la precipitacion "
         f"anual de {P_anual:g} mm/año del dato de sitio "
         f"'{DATO_PRECIPITACION_ANUAL}' [S]; la seccion cumple su minimo."
         + (" La fuente no cubre exactamente 3000 mm/año («<3000» y "
            "«>3000»): se tomo la fila trapezoidal por la convencion de "
            "limite inferior cerrado de los rotulos."
            if math.isclose(P_anual, CUNETA_PRECIPITACION_MIN_FILA_T34[-1][1])
            else "")
         if P_anual is not None else aviso_t34[0].upper() + aviso_t34[1:]
         + "."),
        "A, P y Rh salen de la geometria declarada; las ecuaciones (4.1), "
        "(4.3), (4.4) y (4.6) del ejemplo del Manual no se usan porque no "
        "reproducen la seccion que nombran.",
        _lectura("MC_HHD.4.1.2.1#UBICACION"),
    ]
    if revestimiento == "concreto":
        notas.append(
            f"La fila «{CUNETA_T32_ROTULO[fila_32]}» de la Tabla Nº 32 y la "
            f"fila «{CUNETA_T33_ROTULO[fila_33]}» de la Tabla Nº 33 nombran el "
            "mismo material.")
    else:
        notas.append(_lectura("MC_HHD.4.1.2.1#T33"))
    if borde > 0:
        notas.append(
            f"Borde libre de {borde:g} m bajo la cuneta llena: es ADOPCION del "
            "proyecto (criterio 'seccion_cuneta'); el Manual define la "
            "capacidad con la cuneta llena y no da borde libre para cunetas.")
    if fila_33 in CUNETA_T33_MUY_CORTA_DURACION:
        notas.append(
            f"La fila de la Tabla Nº 33 lleva la llamada "
            f"«{_nota_al_pie_t33('*')}»: la fuente no da otro valor para un "
            "flujo prolongado (el evento de diseño es el FEN), y el extremo "
            "inferior de la fila es la lectura conservadora.")
    if aviso_talud:
        notas.append(aviso_talud + ".")
    if gobierna == CAPACIDAD_VELOCIDAD_LIMITE:
        aviso = (f"capacidad de la cuneta gobernada por la VELOCIDAD LIMITE: "
                 f"llena alcanzaria V = {V_llena:.2f} m/s, sobre los "
                 f"{v_lim:.2f} m/s de la Tabla Nº 33 para "
                 f"«{CUNETA_T33_ROTULO[fila_33]}»; la capacidad admisible es "
                 f"el caudal a esa velocidad (tirante {y_v:.3f} m). El "
                 "apartado e) del num. 4.1.2.1 pide revestir la cuneta cuando "
                 "la velocidad supera esos limites")
        avisos.append(aviso)
        notas.append(aviso + ".")

    paso_capacidad = paso(
        "F10.CAPACIDAD", codigo=CODIGO_CAPACIDAD,
        que="Capacidad admisible de la cuneta: el menor del caudal con la "
            "cuneta llena y del que produce la velocidad limite admisible",
        formula=("y_u = d − bl ; A = b·y + (Z1 + Z2)·y²/2 ; P = b + "
                 "y·(√(1+Z1²) + √(1+Z2²)) ; Q_llena = (K_M/n)·A·Rh^(2/3)·S^(1/2) ; "
                 "Rh_v = (n·v_lim/√S)^(3/2) ; Q_v = A(y_v)·v_lim ; "
                 "Q_adm = min(Q_llena, Q_v)"),
        formula_cita_id="MC_HHD.4.1.2.1a#MANNING",
        citas_textuales=("MC_HHD.4.1.2.1a", "MC_HHD.4.1.2.1a#MANNING",
                         "MC_HHD.4.1.2.1a#VELOCIDAD", "MC_HHD.4.1.2.1#T32",
                         "MC_HHD.4.1.2.1#T09", "MC_HHD.4.1.2.1#T33",
                         "MC_HHD.4.1.2.1#T304_12", "MC_HHD.4.1.2.1#UBICACION",
                         "MC_HHD.4.1.2.1e"),
        sustitucion=(
            Magnitud("d", d, "m", f"criterio adoptado '{CRITERIO_SECCION_CUNETA}' "
                     "[A], profundidad", cifras=CIFRAS_MAGNITUD),
            Magnitud("a", a, "m", f"criterio adoptado '{CRITERIO_SECCION_CUNETA}' "
                     "[A], ancho", cifras=CIFRAS_MAGNITUD),
            Magnitud("b", b, "m", f"criterio adoptado "
                     f"'{CRITERIO_SECCION_CUNETA}' [A], ancho de fondo "
                     "(0 = triangular)", cifras=CIFRAS_MAGNITUD),
            Magnitud("Z1", Z1, "H:V", "(a − b) / d", cifras=CIFRAS_MAGNITUD),
            Magnitud("Z2", Z2, "H:V", f"criterio adoptado "
                     f"'{CRITERIO_SECCION_CUNETA}' [A], talud exterior",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("bl", borde, "m", f"criterio adoptado "
                     f"'{CRITERIO_SECCION_CUNETA}' [A], borde libre",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("y_u", y_u, "m", "d − bl", cifras=CIFRAS_MAGNITUD),
            Magnitud("n", n, "", f"1/K, K = {K:g} de la Tabla Nº 32, fila "
                     f"«{CUNETA_T32_ROTULO[fila_32]}» (criterio "
                     f"'{CRITERIO_REVESTIMIENTO_CUNETA}' = {revestimiento})",
                     cifras=CIFRAS_FINA),
            Magnitud("S", S, "m/m", "dato externo `S_cuneta` (trazo)",
                     cifras=CIFRAS_FINA),
            Magnitud("v_lim", v_lim, "m/s", f"Tabla Nº 33, fila "
                     f"«{CUNETA_T33_ROTULO[fila_33]}», {lectura} (criterio "
                     f"'{CRITERIO_LECTURA_VELOCIDAD}')", cifras=CIFRAS_FACTOR),
            Magnitud("A", A, "m2", "seccion a y_u", cifras=CIFRAS_FINA),
            Magnitud("Rh", Rh, "m", "A / P a y_u", cifras=CIFRAS_FINA),
            Magnitud("Q_llena", Q_llena, "m3/s",
                     "ecuacion (117) con la cuneta llena hasta y_u",
                     cifras=CIFRAS_FINA),
            Magnitud("V_llena", V_llena, "m/s", "Q_llena / A",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("y_v", y_v, "m", "ecuacion (4.2) despejada en el "
                     "triangulo", cifras=CIFRAS_FINA),
            Magnitud("Q_v", Q_v, "m3/s", "A(y_v) · v_lim", cifras=CIFRAS_FINA)),
        resultado=Magnitud("Q_adm", Q_adm, "m3/s",
                           f"gobierna: {gobierna}", cifras=CIFRAS_FINA),
        veredicto=Veredicto(
            tipo=TipoDeVeredicto.SIN_VEREDICTO,
            explicacion="capacidad, no verificacion: la juzga VB2 contra el "
                        "caudal de aporte y entra a la longitud por capacidad "
                        "(paso 10.4)"),
        elecciones=(
            EleccionDeProyecto(
                que_se_adopto="revestimiento de la cuneta",
                valor=revestimiento,
                entre=tuple(ca.REVESTIMIENTOS_CUNETA),
                de_donde=f"el criterio adoptado "
                         f"'{CRITERIO_REVESTIMIENTO_CUNETA}' [A]",
                por_que="fija el n (Tabla Nº 32) y la velocidad limite (Tabla "
                        "Nº 33); el Manual recomienda el concreto (num. "
                        "4.1.2.1 e)), que para la longitud entre alivios es "
                        "la opcion menos conservadora de la ventana",
                cita_id="MC_HHD.4.1.2.1e",
                clave_criterio=CRITERIO_REVESTIMIENTO_CUNETA),
            # Dudoso 2 de la auditoria: el apartado ofrece dos tablas para el
            # n y no dice cual rige.
            EleccionDeProyecto(
                que_se_adopto="tabla de la que sale el n de la cuneta",
                valor=f"Tabla Nº 32 (K de Strickler): n = 1/{K:g}",
                entre=("Tabla Nº 32, el coeficiente de Strickler de cunetas",
                       "Tabla Nº 09, los n de Manning mas usados que el "
                       "mismo apartado nombra"),
                de_donde="el num. 4.1.2.1 a), pag. impresa 175",
                por_que="la Tabla Nº 32 es la que el numeral de cunetas "
                        "escribe para cunetas, por tipo de cuneta; la Tabla "
                        "Nº 09 es la general del Manual",
                cita_id="MC_HHD.4.1.2.1#T09"),
            EleccionDeProyecto(
                que_se_adopto="extremo de la fila de la Tabla Nº 33",
                valor=f"{lectura}: v_lim = {v_lim:.2f} m/s, Q_adm = "
                      f"{Q_adm:.4f} m3/s",
                entre=(f"{lectura}: Q_adm = {Q_adm:.4f} m3/s",
                       f"el otro extremo, {v_otra:.2f} m/s: Q_adm = "
                       f"{Q_adm_otra:.4f} m3/s"),
                de_donde=f"el criterio adoptado "
                         f"'{CRITERIO_LECTURA_VELOCIDAD}' [A]",
                por_que="la Tabla Nº 33 da un intervalo por superficie y no "
                        "dice cual de sus extremos rige; el inferior es el "
                        "conservador",
                cita_id="MC_HHD.4.1.2.1#T33",
                clave_criterio=CRITERIO_LECTURA_VELOCIDAD)),
        nota_del_proyecto=" ".join(notas))

    return CapacidadCuneta(
        profundidad_m=d, ancho_m=a, talud_interior_HV=Z1, talud_exterior_HV=Z2,
        borde_libre_m=borde, tirante_util_m=y_u, revestimiento=revestimiento,
        n=n, v_limite_m_s=v_lim, S=S, area_llena_m2=A, radio_llena_m=Rh,
        Q_llena_m3s=Q_llena, V_llena_m_s=V_llena, Q_velocidad_m3s=Q_v,
        Q_admisible_m3s=Q_adm, gobierna=gobierna, pasos=(paso_capacidad,),
        avisos=tuple(avisos), ancho_fondo_m=b)


# ===========================================================================
# 1-bis. Capacidad del bordillo (HEC-22 4a ed., num. 5.3.1, Ec. (5.2) [C])
# ===========================================================================

def tipo_de_drenaje(id_punto: Optional[str] = None) -> str:
    """
    --- Fase 10 con bordillo --- El tipo de drenaje longitudinal de la
    Familia B: el criterio OPCIONAL 'tipo_drenaje_longitudinal'. Sin
    declarar es la cuneta del Manual de Hidrologia (num. 4.1.2.1), que es la
    que la hoja de ruta (Sec. 10) supone, y la lectura no registra uso: la
    Fase 10 es entonces EXACTAMENTE la de antes. Un valor fuera de los dos
    es `DatoInvalidoError` (segunda linea: la puerta del criterio ya lo
    rechaza).
    """
    tipo = ca.valor_si_declarado(CRITERIO_TIPO_DRENAJE)
    if tipo is None:
        return TIPO_CUNETA
    if tipo not in TIPOS_DE_DRENAJE:
        raise DatoInvalidoError(
            CRITERIO_TIPO_DRENAJE, valor=tipo, id_punto=id_punto,
            motivo="los tipos de drenaje longitudinal admitidos son "
                   + ", ".join(TIPOS_DE_DRENAJE))
    return tipo


def tipo_de_drenaje_declarado() -> str:
    """
    El mismo tipo, SIN registrar uso: para quien anticipa (el pre-vuelo) y
    no calcula. Lee el criterio efectivo (archivo o declarado en caliente).
    """
    tipo = ca.criterio_efectivo(CRITERIO_TIPO_DRENAJE).valor
    return TIPO_CUNETA if tipo is None else tipo


def _seccion_bordillo_declarada(id_punto: Optional[str]) -> dict:
    """
    La seccion del bordillo (criterio 'seccion_bordillo' [A]): altura,
    ancho admisible de inundacion y n. Sin valor detiene con
    `CriterioPendienteError` (`ca.valor`); cada campo, finito y positivo.
    """
    seccion = ca.valor(CRITERIO_SECCION_BORDILLO)
    if not isinstance(seccion, dict):
        raise DatoInvalidoError(
            CRITERIO_SECCION_BORDILLO, valor=seccion, id_punto=id_punto,
            motivo="la seccion del bordillo es un dict con "
                   + ", ".join(CAMPOS_SECCION_BORDILLO))
    for campo in CAMPOS_SECCION_BORDILLO:
        _finito_positivo(f"{CRITERIO_SECCION_BORDILLO}.{campo}",
                         seccion.get(campo), campo, id_punto)
    return seccion


def _uso_maximo_declarado(id_punto: Optional[str]) -> Optional[float]:
    """
    El uso maximo de la capacidad del bordillo, o None sin declararlo
    (criterio OPCIONAL: sin el, la capacidad admisible es la entera).
    """
    uso = ca.valor_si_declarado(CRITERIO_USO_MAX_BORDILLO)
    if uso is None:
        return None
    uso = _finito_positivo(CRITERIO_USO_MAX_BORDILLO, uso,
                           "el uso maximo de la capacidad del bordillo",
                           id_punto)
    if uso > 1 + TOL_UMBRAL_NORMATIVO:
        raise DatoInvalidoError(
            CRITERIO_USO_MAX_BORDILLO, valor=uso, id_punto=id_punto,
            motivo="el uso maximo es una fraccion de la capacidad: no puede "
                   "pasar de 1")
    return uso


def aviso_de_pendiente_bordillo(S: float) -> str:
    """
    El aviso de la pendiente longitudinal de la cuneta junto al bordillo, o
    "" si no hay nada que avisar. Dos fuentes, y las dos se nombran:

      * la banda del num. 4.1.2 c) del Manual de Hidrologia (0.5 % < i <
        2 %, desigualdades estrictas), que es del DRENAJE LONGITUDINAL
        entero y no solo de la cuneta: sigue rigiendo con el bordillo;
      * HEC-22, num. 5.2.2: para pavimentos con bordillo, 0.5 % deseable y
        0.3 % minimo absoluto («greater than or equal»).

    No detiene nada: la pendiente es un dato del trazo. Las cifras del
    DG-2018 para cunetas revestidas y sin revestir, que nombra el aviso de
    la cuneta (`aviso_de_pendiente`), no se repiten: son de la cuneta.
    """
    minimo, maximo = PENDIENTE_DRENAJE_LONGITUDINAL
    fuera_de_la_banda = not (minimo < S < maximo)
    if S < HEC22_PENDIENTE_CUNETA_BORDILLO_MINIMA:
        hec22 = "por debajo de su minimo absoluto"
    elif S < HEC22_PENDIENTE_CUNETA_BORDILLO_DESEABLE:
        hec22 = "por debajo de la deseable y sobre el minimo absoluto"
    else:
        hec22 = "dentro de lo que pide"
    if not fuera_de_la_banda and \
            not S < HEC22_PENDIENTE_CUNETA_BORDILLO_DESEABLE:
        return ""
    banda = ("fuera de" if fuera_de_la_banda else "dentro de")
    return (f"pendiente longitudinal de la cuneta junto al bordillo SL = "
            f"{S:.4f} m/m {banda} la banda del Manual de Hidrologia "
            f"({NUMERAL_PENDIENTE_DRENAJE_LONGITUDINAL}), {minimo:.3f} < i < "
            f"{maximo:.3f}, que es del drenaje longitudinal entero; HEC-22 "
            f"(num. 5.2.2) da para pavimentos con bordillo "
            f"{HEC22_PENDIENTE_CUNETA_BORDILLO_DESEABLE:.3f} como deseable y "
            f"{HEC22_PENDIENTE_CUNETA_BORDILLO_MINIMA:.3f} como minimo "
            f"absoluto, y esta pendiente queda {hec22}. La capacidad se "
            f"calculo con la pendiente declarada")


def _filas_de_la_tabla_5_3(n: float) -> str:
    """Las filas de la Tabla 5.3 de HEC-22 cuyo n (o n + 0.002) es este."""
    exactas = [t for t, nr in HEC22_N_TABLA_5_3
               if abs(n - nr) <= TOL_UMBRAL_NORMATIVO]
    con_sedimento = [t for t, nr in HEC22_N_TABLA_5_3
                     if abs(n - nr - HEC22_N_INCREMENTO_SEDIMENTO)
                     <= TOL_UMBRAL_NORMATIVO]
    partes = []
    if exactas:
        partes.append("fila(s) " + "; ".join(f"«{t}»" for t in exactas))
    if con_sedimento:
        partes.append("fila(s) " + "; ".join(f"«{t}»" for t in con_sedimento)
                      + f" mas {HEC22_N_INCREMENTO_SEDIMENTO:g} de la nota «*»")
    if not partes:
        return ("ninguna fila de la Tabla 5.3 de HEC-22 da este n: valor "
                "dentro de la ventana, entre sus filas")
    return "Tabla 5.3 de HEC-22: " + " o ".join(partes)


def capacidad_bordillo(*, S_cuneta: float, Sx: float,
                       id_punto: Optional[str] = None) -> CapacidadBordillo:
    """
    --- Fase 10 con bordillo (2026-12-02) --- Capacidad admisible de la
    cuneta de calzada junto al bordillo, HEC-22 4a ed., num. 5.3.1, Ec.
    (5.2), pag. impresa 47 [C] (cita HEC22.5.3.1#EC_5_2):

        T_h    = h / Sx
        T      = min(T_adm, T_h)
        Q_bord = (Ku / n) · Sx^1.67 · SL^0.5 · T^2.67,   Ku = 0.376 (SI)
        Q_adm  = uso · Q_bord

    El ancho de inundacion tiene los dos limites que el paso 3 del num.
    7.4.2 de HEC-22 manda comparar (cita HEC22.7.4.2#PASO_3): el ancho
    admisible y el ancho con que el tirante junto al bordillo, d = T·Sx,
    llega a su altura h. Rige el menor, y `gobierna` lo dice. `uso` es el
    criterio opcional 'uso_max_capacidad_bordillo' (1 sin declararlo).

    h, T_adm y n son el criterio 'seccion_bordillo' [A]; Sx es el dato
    externo `Sx_bordillo` y SL el `S_cuneta` del punto. Lo que la cuneta
    del Manual mira y el bordillo no --la Tabla Nº 34, las Tablas Nº 32 y
    33, la Tabla 304.12, el borde libre-- no se aplica, y la nota del paso
    dice por que; la banda de pendiente del num. 4.1.2 c) si
    (`aviso_de_pendiente_bordillo`).
    """
    S = _finito_positivo("S_cuneta", S_cuneta,
                         "la pendiente longitudinal de la cuneta junto al "
                         "bordillo (SL)", id_punto)
    Sx = _finito_positivo(DATO_SX_BORDILLO, Sx,
                          "la pendiente transversal junto al bordillo (Sx)",
                          id_punto)
    seccion = _seccion_bordillo_declarada(id_punto)
    uso_declarado = _uso_maximo_declarado(id_punto)
    uso = 1.0 if uso_declarado is None else uso_declarado
    h = float(seccion["altura_m"])
    T_adm = float(seccion["ancho_inundacion_admisible_m"])
    n = float(seccion["n"])

    T_h = h / Sx
    if T_h < T_adm:
        T, gobierna = T_h, CAPACIDAD_ALTURA_BORDILLO
    else:
        T, gobierna = T_adm, CAPACIDAD_ANCHO_ADMISIBLE
    Q_bord = ((HEC22_KU_SI / n) * Sx ** HEC22_EXPONENTE_SX
              * S ** HEC22_EXPONENTE_SL * T ** HEC22_EXPONENTE_T)
    Q_adm = uso * Q_bord
    d = T * Sx
    A = Sx * T ** 2 / 2
    if not (math.isfinite(Q_adm) and Q_adm > 0 and A > 0):
        raise LimiteNumericoError(
            "capacidad del bordillo", valor=Q_adm, id_punto=id_punto,
            motivo=f"la capacidad no es un caudal positivo con la seccion "
                   f"{seccion}, Sx = {Sx:g} y SL = {S:g}")
    V = Q_bord / A

    avisos = []
    pendiente = aviso_de_pendiente_bordillo(S)
    if pendiente:
        avisos.append(pendiente)
    if gobierna == CAPACIDAD_ALTURA_BORDILLO:
        avisos.append(
            f"capacidad del bordillo gobernada por su ALTURA: con Sx = "
            f"{Sx:.4f} el tirante junto al bordillo llega a h = {h:.3f} m con "
            f"un ancho de inundacion T = h / Sx = {T_h:.3f} m, menor que el "
            f"admisible de {T_adm:.3f} m; con mas caudal el agua rebasa el "
            f"bordillo antes de ocupar el ancho admisible (HEC-22, num. "
            f"7.4.2, paso 3: comparar el tirante con la altura del bordillo)")
    filas = _filas_de_la_tabla_5_3(n)
    notas = [
        "Donde los pasos 10.3 a 10.5 dicen «cuneta», es esta: la cuneta de "
        "calzada que forman el pavimento y el bordillo («gutter» en HEC-22), "
        "que lleva el agua de la plataforma hasta la bajante que descarga "
        "en el alivio.",
        "La Ec. (5.2) desprecia la resistencia de la cara del bordillo "
        "(HEC-22, num. 5.3.1). Sus exponentes son los impresos (1.67 y "
        "2.67).",
        f"n = {n:g}: {filas} (criterio 'seccion_bordillo').",
        (f"Uso maximo de la capacidad: {uso:g} (criterio "
         f"'{CRITERIO_USO_MAX_BORDILLO}' [A]): Q_adm = uso · Q_bord."
         if uso_declarado is not None else
         f"Sin '{CRITERIO_USO_MAX_BORDILLO}' declarado, la capacidad "
         "admisible es la de la Ec. (5.2) entera (uso = 1, sin reserva)."),
        "NO SE APLICAN AL BORDILLO, y por que: la seccion minima de la "
        "Tabla Nº 34 del Manual de Hidrologia (es de la cuneta excavada; la "
        "seccion del bordillo es el triangulo pavimento-bordillo de altura "
        "declarada); el n de la Tabla Nº 32 y la velocidad limite de la "
        "Tabla Nº 33 (son del revestimiento de una cuneta: aqui el agua "
        "corre sobre el pavimento, su n sale de la Tabla 5.3 de HEC-22 y la "
        "capacidad la limitan el ancho de inundacion y la altura del "
        "bordillo, no una velocidad de erosion; V se imprime como "
        "informacion); el talud interior de la Tabla 304.12 (no hay talud "
        "interior: la pendiente transversal es la del pavimento, Sx); y el "
        "borde libre (lo sustituye el limite T <= h / Sx). La banda de "
        "pendiente del num. 4.1.2 c) SI se aplica: es del drenaje "
        "longitudinal entero.",
    ]
    for aviso in avisos:
        notas.append(aviso[0].upper() + aviso[1:] + ".")

    paso_capacidad = paso(
        "F10.CAPACIDAD_BORDILLO", codigo=CODIGO_CAPACIDAD,
        que="Capacidad admisible de la cuneta de calzada junto al bordillo: "
            "Ec. (5.2) de HEC-22 con el ancho de inundacion limitado por el "
            "admisible y por la altura del bordillo",
        formula=("T_h = h / Sx ; T = min(T_adm, T_h) ; Q_bord = (Ku/n)·"
                 "Sx^1.67·SL^0.5·T^2.67 ; d = T·Sx ; A = Sx·T²/2 ; "
                 "V = Q_bord / A ; Q_adm = uso · Q_bord"),
        formula_cita_id="HEC22.5.3.1#EC_5_2",
        citas_textuales=("HEC22.5.3.1#EC_5_2", "HEC22.5.3.1#KU",
                         "HEC22.5.3.1#T5_3", "HEC22.5.3.1#T5_3_SEDIMENTO",
                         "HEC22.7.4.2#PASO_3", "HEC22.5.1.1#T5_1",
                         "HEC22.5.2.2#PENDIENTE", "MC_HHD.4.1.2c"),
        sustitucion=(
            Magnitud("h", h, "m", f"criterio adoptado "
                     f"'{CRITERIO_SECCION_BORDILLO}' [A], altura del bordillo",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("T_adm", T_adm, "m", f"criterio adoptado "
                     f"'{CRITERIO_SECCION_BORDILLO}' [A], ancho admisible de "
                     "inundacion", cifras=CIFRAS_MAGNITUD),
            Magnitud("n", n, "", f"criterio adoptado "
                     f"'{CRITERIO_SECCION_BORDILLO}' [A]; {filas}",
                     cifras=CIFRAS_FINA),
            Magnitud("Sx", Sx, "m/m", "dato externo `Sx_bordillo` "
                     "(pendiente transversal junto al bordillo)",
                     cifras=CIFRAS_FINA),
            Magnitud("SL", S, "m/m", "dato externo `S_cuneta` (pendiente "
                     "longitudinal de la cuneta junto al bordillo)",
                     cifras=CIFRAS_FINA),
            Magnitud("Ku", HEC22_KU_SI, "", "HEC-22, Ec. (5.2), constante "
                     "en SI [C]", cifras=CIFRAS_FINA),
            Magnitud("T_h", T_h, "m", "h / Sx: ancho con el que el agua "
                     "llega a la corona del bordillo", cifras=CIFRAS_MAGNITUD),
            Magnitud("T", T, "m", f"min(T_adm, T_h); gobierna: {gobierna}",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("d", d, "m", "T · Sx: tirante junto al bordillo",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("A", A, "m2", "Sx · T² / 2", cifras=CIFRAS_FINA),
            Magnitud("Q_bord", Q_bord, "m3/s", "Ec. (5.2) con T",
                     cifras=CIFRAS_FINA),
            Magnitud("V", V, "m/s", "Q_bord / A (informativa: no se juzga)",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("uso", uso, "", (f"criterio adoptado "
                                      f"'{CRITERIO_USO_MAX_BORDILLO}' [A]"
                                      if uso_declarado is not None else
                                      "sin declarar: 1 (capacidad entera)"),
                     cifras=CIFRAS_FACTOR)),
        resultado=Magnitud("Q_adm", Q_adm, "m3/s",
                           f"gobierna: {gobierna}", cifras=CIFRAS_FINA),
        veredicto=Veredicto(
            tipo=TipoDeVeredicto.SIN_VEREDICTO,
            explicacion="capacidad, no verificacion: la juzga VB2 contra el "
                        "caudal de aporte y entra a la longitud por capacidad "
                        "(paso 10.4)"),
        elecciones=(
            EleccionDeProyecto(
                que_se_adopto="tipo de drenaje longitudinal",
                valor=TIPO_BORDILLO,
                entre=("cuneta: Manual de Hidrologia, num. 4.1.2.1 (sin "
                       "declarar)",
                       "bordillo: cuneta de calzada junto al bordillo, "
                       "HEC-22, num. 5.3.1"),
                de_donde=f"el criterio adoptado '{CRITERIO_TIPO_DRENAJE}' "
                         "[A]",
                por_que="la obra no tiene cuneta excavada: el agua de la "
                        "calzada la lleva el bordillo junto a la berma hasta "
                        "las bajantes que descargan en los alivios",
                cita_id="HEC22.5.3.1#EC_5_2",
                clave_criterio=CRITERIO_TIPO_DRENAJE),
            EleccionDeProyecto(
                que_se_adopto="ancho admisible de inundacion",
                valor=f"{T_adm:g} m",
                entre=("«Shoulder»", "«Shoulder + 3 ft»",
                       "«1/2 Driving Lane»"),
                de_donde=f"el criterio adoptado '{CRITERIO_SECCION_BORDILLO}' "
                         "[A]",
                por_que="la Tabla 5.1 de HEC-22 da solo EJEMPLOS de ancho "
                        "de diseño segun la clase de via y la velocidad; el "
                        "ancho que la obra admite inundar es decision del "
                        "proyectista",
                cita_id="HEC22.5.1.1#T5_1",
                clave_criterio=CRITERIO_SECCION_BORDILLO)),
        nota_del_proyecto=" ".join(notas))

    return CapacidadBordillo(
        altura_bordillo_m=h, ancho_admisible_m=T_adm, n=n, Sx=Sx, S=S,
        ancho_limite_bordillo_m=T_h, ancho_inundacion_m=T,
        tirante_bordillo_m=d, area_m2=A, Q_bordillo_m3s=Q_bord, V_m_s=V,
        uso_maximo=uso, Q_admisible_m3s=Q_adm, gobierna=gobierna,
        pasos=(paso_capacidad,), avisos=tuple(avisos))


def _verificar_aporte_bordillo(capacidad: CapacidadBordillo, Q: float,
                               origen_aporte: str, lado: str
                               ) -> AporteDelAlivio:
    """VB2 (o VB2+) con el bordillo: el aporte del tramo contra su capacidad."""
    Q_adm = capacidad.Q_admisible_m3s
    cumple = Q <= Q_adm + TOL_UMBRAL_NORMATIVO
    codigo = CODIGO_VB2_MAYOR if lado == LADO_MAYOR else CODIGO_VB2
    sufijo = f" (tramo del lado de {lado})" if lado else ""
    paso_vb2 = paso(
        "F10.APORTE_CAPACIDAD_BORDILLO", codigo=CODIGO_APORTE_CAPACIDAD,
        que=f"{codigo} - Caudal de aporte frente a la capacidad admisible de "
            f"la cuneta junto al bordillo{sufijo}",
        formula="Q_aporte <= Q_adm",
        formula_cita_id="HEC22.7.4.2#PASO_3",
        citas_textuales=("HEC22.7.4.2#PASO_3", "MC_HHD.4.1.2.1a#CONDICION"),
        sustitucion=(
            Magnitud("Q_aporte", Q, "m3/s", origen_aporte,
                     cifras=CIFRAS_FINA),
            Magnitud("Q_adm", Q_adm, "m3/s", f"paso {CODIGO_CAPACIDAD} "
                     f"(gobierna: {capacidad.gobierna})",
                     cifras=CIFRAS_FINA)),
        resultado=Magnitud("Q_aporte", Q, "m3/s",
                           "caudal que el bordillo entrega a la bajante del "
                           "alivio", cifras=CIFRAS_FINA),
        umbral=Umbral(
            descripcion="capacidad admisible de la cuneta junto al bordillo",
            valor=Q_adm, unidad="m3/s", cita_id="HEC22.7.4.2#PASO_3",
            caracter="RECOMENDACION de HEC-22 [C] en el procedimiento de "
                     "espaciamiento de sumideros: «Compare the spread with "
                     "the allowable spread. Compare the depth at the curb "
                     "with the actual curb height.» Con la capacidad "
                     "calculada con el menor de los dos anchos, las dos "
                     "comparaciones son esta",
            aplicacion="Umbral DURO POR ADOPCION del proyecto, el de la "
                       "cuneta del Manual (num. 4.1.2.1 a), «Q manning > Q "
                       "de aporte») llevado al bordillo. El remedio de un "
                       "incumplimiento es un tramo mas corto (otra bajante "
                       "o alivio), un bordillo mas alto o un ancho de "
                       "inundacion mayor, si la via lo admite",
            criterio_aplicado=CRITERIO_SECCION_BORDILLO),
        veredicto=Veredicto(
            tipo=(TipoDeVeredicto.CUMPLE if cumple
                  else TipoDeVeredicto.NO_CUMPLE),
            margen=Q_adm - Q, unidad="m3/s",
            explicacion=("el bordillo conduce el caudal de aporte" if cumple
                         else "el caudal de aporte supera la capacidad del "
                              "bordillo: inunda la calzada mas alla del "
                              "ancho admisible o vierte por el talud antes de "
                              "llegar a la bajante")),
        nota_del_proyecto=(
            "En la Familia B el caudal del punto es, por contrato, el del "
            "drenaje longitudinal que descarga en el alivio. "
            + ("Con los dos tramos del alivio declarados, cada uno se juzga "
               "con la parte del caudal del punto proporcional a su "
               "longitud (reparto uniforme)."
               if lado else
               "Si el alivio recibe bordillos de los dos lados, el caudal "
               "declarado es la suma y la comparacion queda del lado "
               "seguro; declarando `fin_tramo_cuneta_km` se juzga cada "
               "tramo con su parte.")))
    verificacion = Verificacion(
        cumple=cumple, numeral=NUMERAL_FASE_10_BORDILLO,
        valor_obtenido=Q, valor_admisible=Q_adm,
        criterio_aplicado=CRITERIO_SECCION_BORDILLO, codigo=codigo,
        paso=paso_vb2)
    return AporteDelAlivio(Q_aporte_m3s=Q, origen_aporte=origen_aporte,
                           capacidad=capacidad, verificacion=verificacion,
                           lado=lado)


def verificar_aporte(*, capacidad: Optional[CapacidadCuneta],
                     Q_aporte_m3s: float, origen_aporte: str,
                     id_punto: Optional[str] = None,
                     aviso_sin_capacidad: str = AVISO_VB2_SIN_PENDIENTE,
                     lado: str = ""
                     ) -> AporteDelAlivio:
    """
    --- T-9 (correcciones de la auditoria, H1) --- VB2, la condicion literal
    del Manual (num. 4.1.2.1 a), pag. impresa 177):

        «Q manning > Q de aporte, Entonces el diseño está terminado»
        VB2:   Q_aporte <= Q_adm

    En la Familia B el caudal del punto es, por contrato, el de la cuneta
    que descarga en el alivio (declarado, o el que calculo la Fase 1-bis).
    PUEDE FALLAR, y no necesita el tramo. Sin capacidad (falta la pendiente
    de la cuneta) no hay verificacion: el resultado lleva el aviso de que no
    se evaluo y el servicio decide si eso detiene (sin la longitud declarada,
    la Fase 10 ya se detiene nombrando el dato) o solo avisa.

    --- Fase 10 con bordillo (2026-12-02) --- Con una `CapacidadBordillo`
    la verificacion es la del bordillo (`_verificar_aporte_bordillo`). Y
    `lado` (LADO_MENOR o LADO_MAYOR) es la VB2 de UN tramo cuando el alivio
    declara los dos (`fin_tramo_cuneta_km`): el caudal es la parte del punto
    que le toca y el codigo del lado mayor es VB2+. Sin `lado` el paso es
    exactamente el de antes.
    """
    Q = _finito_positivo("Q_m3s", Q_aporte_m3s,
                         "el caudal de aporte del alivio", id_punto)
    if capacidad is None:
        return AporteDelAlivio(Q_aporte_m3s=Q, origen_aporte=origen_aporte,
                               capacidad=None, verificacion=None,
                               aviso=aviso_sin_capacidad, lado=lado)
    if isinstance(capacidad, CapacidadBordillo):
        return _verificar_aporte_bordillo(capacidad, Q, origen_aporte, lado)
    Q_adm = capacidad.Q_admisible_m3s
    cumple = Q <= Q_adm + TOL_UMBRAL_NORMATIVO
    codigo = CODIGO_VB2_MAYOR if lado == LADO_MAYOR else CODIGO_VB2
    paso_vb2 = paso(
        "F10.APORTE_CAPACIDAD", codigo=CODIGO_APORTE_CAPACIDAD,
        que=f"{codigo} - Caudal de aporte del alivio frente a la capacidad "
            "admisible de la cuneta"
            + (f" (tramo del lado de {lado})" if lado else ""),
        formula="Q_aporte <= Q_adm",
        formula_cita_id="MC_HHD.4.1.2.1a#CONDICION",
        citas_textuales=("MC_HHD.4.1.2.1a#CONDICION", "MC_HHD.4.1.2.1b"),
        sustitucion=(
            Magnitud("Q_aporte", Q, "m3/s", origen_aporte,
                     cifras=CIFRAS_FINA),
            Magnitud("Q_adm", Q_adm, "m3/s", f"paso {CODIGO_CAPACIDAD} "
                     f"(gobierna: {capacidad.gobierna})",
                     cifras=CIFRAS_FINA)),
        resultado=Magnitud("Q_aporte", Q, "m3/s",
                           "caudal que la cuneta entrega al alivio",
                           cifras=CIFRAS_FINA),
        umbral=Umbral(
            descripcion="capacidad admisible de la cuneta",
            valor=Q_adm, unidad="m3/s", cita_id="MC_HHD.4.1.2.1a#CONDICION",
            caracter="EXIGENCIA: «Q manning > Q de aporte, Entonces el "
                     "diseño está terminado. Si ocurre lo contrario, debemos "
                     "volver al paso 2 y elegir otra altura de cuneta (H).»",
            aplicacion="Umbral duro, la condicion literal de la fuente. El "
                       "remedio de un incumplimiento es una cuneta de mas "
                       "capacidad (seccion, revestimiento, pendiente) o un "
                       "tramo mas corto, que reduce el aporte",
            criterio_aplicado=CRITERIO_SECCION_CUNETA),
        veredicto=Veredicto(
            tipo=(TipoDeVeredicto.CUMPLE if cumple
                  else TipoDeVeredicto.NO_CUMPLE),
            margen=Q_adm - Q, unidad="m3/s",
            explicacion=("la cuneta conduce el caudal de aporte" if cumple
                         else "el caudal de aporte supera la capacidad de la "
                              "cuneta: desborda sobre la via antes de llegar "
                              "al alivio")),
        nota_del_proyecto=(
            "En la Familia B el caudal del punto es, por contrato, el de la "
            "cuneta que descarga en el alivio, y es el que se compara. "
            + ("Con los dos tramos del alivio declarados "
               "(`fin_tramo_cuneta_km`), cada uno se juzga con la parte del "
               "caudal del punto proporcional a su longitud (reparto "
               "uniforme)." if lado else
               "Si el alivio recibe cunetas de los dos lados, el caudal "
               "declarado es la suma y la comparacion queda del lado "
               "seguro.")))
    verificacion = Verificacion(
        cumple=cumple, numeral=NUMERAL_FASE_10_CAPACIDAD,
        valor_obtenido=Q, valor_admisible=Q_adm,
        criterio_aplicado=CRITERIO_SECCION_CUNETA, codigo=codigo,
        paso=paso_vb2)
    return AporteDelAlivio(Q_aporte_m3s=Q, origen_aporte=origen_aporte,
                           capacidad=capacidad, verificacion=verificacion,
                           lado=lado)


# ===========================================================================
# 2. Caudal por metro y longitud por capacidad (num. 4.1.2.1 b))
# ===========================================================================

def longitud_hidraulica(*, capacidad: CapacidadCuneta,
                        escorrentia_m3s_km2: float, origen_escorrentia: str,
                        ancho_tributario_m: float,
                        caudal_de_aporte: Optional[CaudalDeDiseno] = None,
                        area_km2: Optional[float] = None,
                        periodo_retorno: str = "",
                        id_punto: Optional[str] = None) -> LongitudHidraulica:
    """
    La longitud a partir de la cual el caudal aportante supera la capacidad
    de la cuneta (Sec. 10 punto 2 de la hoja de ruta), CUANDO EL TRAMO NO SE
    CONOCE (o el caudal lo calculo la Fase 1-bis):

        q'           = q · b / 10^6      [m3/s por m]
        L_hidraulico = Q_adm / q'

    `q` es la escorrentia especifica del area tributaria (m3/s por km2): por
    el metodo racional del num. 4.1.2.1 b), Q = C·I·A / 3.6 con A en km2, de
    modo que q = Q / A = C·I / 3.6 y el caudal de una faja de ancho b y
    longitud L es q · b · L / 10^6.

    ESE REPARTO SUPONE QUE EL AREA ES LA FAJA b x TRAMO (H1 de la auditoria
    de T-9): con `area_km2` se publica la longitud que el par implica,
    s_impl = A · 10^6 / b, y si supera el recorrido maximo normativo
    ('long_max_cuneta') se AVISA --el area declarada es la de una cuenca
    mayor y la longitud calculada no es fiable--. La comparacion es contra
    el limite normativo y no contra una tolerancia inventada. Con el tramo
    conocido y el caudal declarado, la longitud la da
    `longitud_hidraulica_por_tramo`, que no mezcla el area con el ancho.

    `periodo_retorno` es el texto con que el servicio dice de que TR sale la
    lluvia del aporte (el del punto, H4): este modulo no lo escribe.
    """
    q = _finito_positivo("escorrentia especifica", escorrentia_m3s_km2,
                         "la escorrentia especifica del area tributaria",
                         id_punto)
    b = _finito_positivo("ancho_tributario_m", ancho_tributario_m,
                         "el ancho tributario de la cuneta", id_punto)
    m2_por_km2 = METROS_POR_KM ** 2
    q_metro = q * b / m2_por_km2
    L = capacidad.Q_admisible_m3s / q_metro
    if not (math.isfinite(L) and L > 0 and q_metro > 0):
        raise LimiteNumericoError(
            "L_hidraulico", valor=L, id_punto=id_punto,
            motivo=f"la longitud por capacidad no es finita y positiva con "
                   f"Q_adm = {capacidad.Q_admisible_m3s:g} m3/s, q = {q:g} "
                   f"m3/s/km2 y b = {b:g} m")
    avisos = list(capacidad.avisos)
    s_impl: Optional[float] = None
    sustitucion_extra: Tuple[Magnitud, ...] = ()
    nota_area = ""
    if area_km2 is not None:
        A = _finito_positivo("area tributaria", area_km2,
                             "el area tributaria del alivio", id_punto)
        s_impl = A * m2_por_km2 / b
        sustitucion_extra = (
            Magnitud("A", A, "km2", "area tributaria del caudal del punto",
                     cifras=CIFRAS_FINA),
            Magnitud("s_impl", s_impl, "m", "A · 10^6 / b: la longitud de "
                     "cuneta que el area y el ancho implican",
                     cifras=CIFRAS_FACTOR))
        L_normativo = ca.valor(CRITERIO_LONG_MAX_CUNETA)
        if s_impl > L_normativo + TOL_UMBRAL_NORMATIVO:
            aviso = (f"la longitud por capacidad de la cuneta NO ES FIABLE: "
                     f"el area tributaria del punto ({A:g} km2) y el ancho "
                     f"tributario ({b:g} m) implican un tramo de "
                     f"s_impl = {s_impl:.0f} m, mas que el recorrido maximo "
                     f"de la cuneta ({L_normativo:g} m, criterio "
                     f"'{CRITERIO_LONG_MAX_CUNETA}'): el area no es la faja "
                     f"b x tramo que descarga en el alivio, y q' = q · b "
                     f"reparte el caudal de una cuenca mayor. Declarar el "
                     f"tramo (`inicio_tramo_cuneta_km` u otra obra que lo "
                     f"cierre), el area del tramo o `L_hidraulico_m`")
            avisos.append(aviso)
            nota_area = aviso + "."
    paso_aporte = paso(
        "F10.APORTE", codigo=CODIGO_APORTE,
        que="Caudal aportante por metro de cuneta",
        formula="q' = q · b / 10^6   [q en m3/s por km2, b en m, q' en m3/s "
                "por m] ; s_impl = A · 10^6 / b",
        formula_cita_id="MC_HHD.4.1.2.1b",
        citas_textuales=("MC_HHD.4.1.2.1b", "MC_HHD.4.1.2a"),
        sustitucion=(
            Magnitud("q", q, "m3/s por km2", origen_escorrentia,
                     cifras=CIFRAS_FINA),
            Magnitud("b", b, "m", "dato externo `ancho_tributario_m` "
                     "(seccion tipica de la via)", cifras=CIFRAS_MAGNITUD))
        + sustitucion_extra,
        resultado=Magnitud("q'", q_metro, "m3/s por m",
                           "caudal aportante por metro de cuneta",
                           cifras=CIFRAS_FINA + CIFRAS_FACTOR),
        veredicto=Veredicto(
            tipo=TipoDeVeredicto.SIN_VEREDICTO,
            explicacion="caudal por metro, no verificacion"),
        nota_del_proyecto=" ".join(t for t in (
            "El tramo de cuneta del alivio no se conoce (o el caudal lo "
            "calculo la Fase 1-bis): el aporte se reparte con la escorrentia "
            "especifica del area tributaria por el ancho de la faja.",
            periodo_retorno, _lectura("MC_HHD.4.1.2a"), nota_area) if t))
    paso_L = _paso_longitud(capacidad, q_metro, L)
    return LongitudHidraulica(
        capacidad=capacidad, escorrentia_m3s_km2=q,
        origen_escorrentia=origen_escorrentia, ancho_tributario_m=b,
        q_por_metro_m3s_m=q_metro, L_hidraulico=L,
        pasos=(*capacidad.pasos, paso_aporte, paso_L), avisos=tuple(avisos),
        caudal_de_aporte=caudal_de_aporte, metodo_aporte=METODO_APORTE_AREA,
        Q_aporte_m3s=(None if caudal_de_aporte is None
                      else caudal_de_aporte.Q_m3s),
        s_implicita_m=s_impl)


def longitud_hidraulica_por_tramo(*, capacidad: CapacidadCuneta,
                                  Q_aporte_m3s: float, origen_aporte: str,
                                  longitud_tramo_m: float, extremo: str,
                                  periodo_retorno: str = "",
                                  id_punto: Optional[str] = None,
                                  longitud_tramo_mayor_m: Optional[float] = None
                                  ) -> LongitudHidraulica:
    """
    --- T-9 (correcciones de la auditoria, H1) --- La longitud por capacidad
    con el TRAMO conocido: el caudal de aporte del alivio, que por contrato
    es el de la cuneta que descarga en el, repartido uniformemente en su
    tramo real de longitud s,

        q'           = Q / s
        L_hidraulico = Q_adm / q' = Q_adm · s / Q

    Es el equivalente EXACTO de la condicion literal del Manual (pag.
    impresa 177): L_hidraulico >= s si y solo si Q_adm >= Q. No usa el area
    tributaria ni el ancho tributario, de modo que no puede repartir el
    caudal de una cuenca mayor que la faja del tramo (el CUMPLE falso de H1).

    --- Fase 10 con bordillo (2026-12-02) --- Con el tramo del lado de
    progresivas MAYORES declarado (`longitud_tramo_mayor_m`, de
    `fin_tramo_cuneta_km`), el caudal del punto se reparte en los DOS:

        q'           = Q / (s_menor + s_mayor)
        L_hidraulico = Q_adm / q'

    y L_hidraulico >= s de un lado si y solo si la parte del caudal de ese
    lado (q' · s) no supera la capacidad. Sin el, todo es como antes.
    """
    Q = _finito_positivo("Q_m3s", Q_aporte_m3s,
                         "el caudal de aporte del alivio", id_punto)
    s = _finito_positivo("longitud del tramo", longitud_tramo_m,
                         "la longitud del tramo de cuneta", id_punto)
    if longitud_tramo_mayor_m is not None:
        return _longitud_hidraulica_dos_tramos(
            capacidad=capacidad, Q=Q, origen_aporte=origen_aporte, s=s,
            s_mayor=_finito_positivo(
                "longitud del tramo del lado de progresivas mayores",
                longitud_tramo_mayor_m,
                "la longitud del tramo de cuneta del lado de progresivas "
                "mayores", id_punto),
            extremo=extremo, periodo_retorno=periodo_retorno,
            id_punto=id_punto)
    q_metro = Q / s
    L = capacidad.Q_admisible_m3s / q_metro
    if not (math.isfinite(L) and L > 0 and q_metro > 0):
        raise LimiteNumericoError(
            "L_hidraulico", valor=L, id_punto=id_punto,
            motivo=f"la longitud por capacidad no es finita y positiva con "
                   f"Q_adm = {capacidad.Q_admisible_m3s:g} m3/s, Q = {Q:g} "
                   f"m3/s y s = {s:g} m")
    paso_aporte = paso(
        "F10.APORTE", codigo=CODIGO_APORTE,
        que="Caudal aportante por metro de cuneta",
        formula="q' = Q / s   [Q en m3/s, s en m, q' en m3/s por m]",
        formula_cita_id="MC_HHD.4.1.2.1b",
        citas_textuales=("MC_HHD.4.1.2.1b", "MC_HHD.4.1.2a"),
        sustitucion=(
            Magnitud("Q", Q, "m3/s", origen_aporte, cifras=CIFRAS_FINA),
            Magnitud("s", s, "m", f"tramo de cuneta desde {extremo} (paso "
                     f"{CODIGO_TRAMO})", cifras=CIFRAS_FACTOR)),
        resultado=Magnitud("q'", q_metro, "m3/s por m",
                           "caudal aportante por metro de cuneta",
                           cifras=CIFRAS_FINA + CIFRAS_FACTOR),
        veredicto=Veredicto(
            tipo=TipoDeVeredicto.SIN_VEREDICTO,
            explicacion="caudal por metro, no verificacion"),
        nota_del_proyecto=" ".join(t for t in (
            "El tramo de cuneta del alivio se conoce: su caudal de aporte "
            "(el del punto) se reparte uniformemente a lo largo de el, sin "
            "pasar por el area tributaria ni por el ancho de la faja. Con "
            "este reparto, la longitud por capacidad supera al tramo si y "
            "solo si la capacidad supera al aporte (VB2).",
            periodo_retorno, _lectura("MC_HHD.4.1.2a")) if t))
    paso_L = _paso_longitud(capacidad, q_metro, L)
    return LongitudHidraulica(
        capacidad=capacidad, escorrentia_m3s_km2=None,
        origen_escorrentia=origen_aporte, ancho_tributario_m=None,
        q_por_metro_m3s_m=q_metro, L_hidraulico=L,
        pasos=(*capacidad.pasos, paso_aporte, paso_L),
        avisos=tuple(capacidad.avisos), metodo_aporte=METODO_APORTE_TRAMO,
        Q_aporte_m3s=Q, longitud_tramo_m=s)


def _longitud_hidraulica_dos_tramos(*, capacidad: Any, Q: float,
                                    origen_aporte: str, s: float,
                                    s_mayor: float, extremo: str,
                                    periodo_retorno: str,
                                    id_punto: Optional[str]
                                    ) -> LongitudHidraulica:
    """
    --- Fase 10 con bordillo --- La longitud por capacidad con los DOS
    tramos del alivio: q' = Q / (s_menor + s_mayor). Ver
    `longitud_hidraulica_por_tramo`.
    """
    s_total = s + s_mayor
    q_metro = Q / s_total
    L = capacidad.Q_admisible_m3s / q_metro
    if not (math.isfinite(L) and L > 0 and q_metro > 0):
        raise LimiteNumericoError(
            "L_hidraulico", valor=L, id_punto=id_punto,
            motivo=f"la longitud por capacidad no es finita y positiva con "
                   f"Q_adm = {capacidad.Q_admisible_m3s:g} m3/s, Q = {Q:g} "
                   f"m3/s y s_menor + s_mayor = {s_total:g} m")
    paso_aporte = paso(
        "F10.APORTE", codigo=CODIGO_APORTE,
        que="Caudal aportante por metro de cuneta, con los dos tramos del "
            "alivio",
        formula="q' = Q / (s_menor + s_mayor)   [Q en m3/s, s en m, q' en "
                "m3/s por m]",
        formula_cita_id="MC_HHD.4.1.2.1b",
        citas_textuales=("MC_HHD.4.1.2.1b", "MC_HHD.4.1.2a"),
        sustitucion=(
            Magnitud("Q", Q, "m3/s", origen_aporte, cifras=CIFRAS_FINA),
            Magnitud("s_menor", s, "m", f"tramo del lado de {LADO_MENOR} "
                     f"desde {extremo} (paso {CODIGO_TRAMO})",
                     cifras=CIFRAS_FACTOR),
            Magnitud("s_mayor", s_mayor, "m", f"tramo del lado de "
                     f"{LADO_MAYOR} hasta el fin declarado "
                     f"(`{DATO_FIN_TRAMO}`)", cifras=CIFRAS_FACTOR)),
        resultado=Magnitud("q'", q_metro, "m3/s por m",
                           "caudal aportante por metro de cuneta",
                           cifras=CIFRAS_FINA + CIFRAS_FACTOR),
        veredicto=Veredicto(
            tipo=TipoDeVeredicto.SIN_VEREDICTO,
            explicacion="caudal por metro, no verificacion"),
        nota_del_proyecto=" ".join(t for t in (
            "A este alivio le llegan tramos de los dos sentidos: el de "
            "progresivas menores y el de mayores, declarado con "
            f"`{DATO_FIN_TRAMO}`. El caudal del punto es la suma de los dos "
            "y se reparte uniformemente en su longitud total; con este "
            "reparto, la longitud por capacidad supera a cada tramo si y "
            "solo si la parte del caudal de ese tramo no supera la capacidad "
            "(VB2 y VB2+).",
            periodo_retorno, _lectura("MC_HHD.4.1.2a")) if t))
    paso_L = _paso_longitud(capacidad, q_metro, L)
    return LongitudHidraulica(
        capacidad=capacidad, escorrentia_m3s_km2=None,
        origen_escorrentia=origen_aporte, ancho_tributario_m=None,
        q_por_metro_m3s_m=q_metro, L_hidraulico=L,
        pasos=(*capacidad.pasos, paso_aporte, paso_L),
        avisos=tuple(capacidad.avisos),
        metodo_aporte=METODO_APORTE_DOS_TRAMOS, Q_aporte_m3s=Q,
        longitud_tramo_m=s, longitud_tramo_mayor_m=s_mayor)


def _paso_longitud(capacidad: CapacidadCuneta, q_metro: float,
                   L: float) -> "PasoDeMemoria":
    """El paso 10.4, el mismo con los dos repartos del aporte."""
    return paso(
        "F10.L_HIDRAULICO", codigo=CODIGO_L_HIDRAULICO,
        que="Longitud por capacidad de la cuneta",
        formula="L_hidraulico = Q_adm / q'",
        formula_cita_id="MC_HHD.4.1.2.1a",
        citas_textuales=("MC_HHD.4.1.2.1a", "MC_HHD.4.1.2.1b",
                         "DG2018.304.11"),
        sustitucion=(
            Magnitud("Q_adm", capacidad.Q_admisible_m3s, "m3/s",
                     f"paso {CODIGO_CAPACIDAD} (gobierna: "
                     f"{capacidad.gobierna})", cifras=CIFRAS_FINA),
            Magnitud("q'", q_metro, "m3/s por m", f"paso {CODIGO_APORTE}",
                     cifras=CIFRAS_FINA + CIFRAS_FACTOR)),
        resultado=Magnitud("L_hidraulico", L, "m",
                           "longitud a la que el caudal aportante iguala la "
                           "capacidad admisible", cifras=CIFRAS_FACTOR),
        veredicto=Veredicto(
            tipo=TipoDeVeredicto.SIN_VEREDICTO,
            explicacion="limite, no verificacion: entra al espaciamiento "
                        "maximo (paso 10.1) y de ahi a VB1"))


# ===========================================================================
# 3. Espaciamiento maximo (num. 4.1.2.1 d))
# ===========================================================================

def espaciamiento_alivio(L_hidraulico: float, *,
                         longitud_hidraulica: Optional[LongitudHidraulica] = None
                         ) -> Espaciamiento:
    """
    Espaciamiento maximo entre alcantarillas de alivio, Sec. 10:

        espaciamiento_max = min(L_normativo, L_hidraulico)

    `L_hidraulico` es la longitud, en metros, a la que la cuneta agota su
    capacidad admisible frente al caudal aportante: declarada (dato externo
    `L_hidraulico_m`; el programa no sabe con que caudal ni con que periodo
    de retorno la calculo quien la declara), o calculada por
    `longitud_hidraulica` o `longitud_hidraulica_por_tramo` --que entonces
    viaja en el resultado con sus pasos--.

    `L_normativo` sale de `criterios_adoptados.valor('long_max_cuneta')`
    -- 200 m adoptado por el regimen FEN -- y lanza CriterioPendienteError
    si algun dia se deja sin valor.

    ES UN LIMITE Y NO UNA VERIFICACION (INF-5.1.12): su paso no lleva
    veredicto de cumplimiento. Lo que se verifica es el espaciamiento
    ADOPTADO, por tramo, con `verificar_tramo` (VB1).
    """
    if isinstance(L_hidraulico, bool) or not isinstance(L_hidraulico, (int, float)) \
            or not math.isfinite(L_hidraulico) or L_hidraulico <= 0.0:
        raise DatoInvalidoError(
            campo="L_hidraulico",
            valor=L_hidraulico,
            motivo="la longitud por capacidad hidraulica de la cuneta debe "
                   "ser un numero finito positivo (Sec. 10, punto 2)",
        )

    L_normativo = ca.valor(CRITERIO_LONG_MAX_CUNETA)

    if L_hidraulico < L_normativo:
        gobierna = GobiernaEspaciamiento.HIDRAULICO
        espaciamiento_max = L_hidraulico
    else:
        gobierna = GobiernaEspaciamiento.NORMATIVO
        espaciamiento_max = L_normativo

    origen = (ORIGEN_L_DECLARADO if longitud_hidraulica is None
              else ORIGEN_L_CALCULADO)
    procedencia_L = (
        "dato externo `L_hidraulico_m`: longitud a la que la cuneta agota su "
        "capacidad frente a su caudal aportante, declarada (el programa no "
        "conoce el caudal ni el periodo de retorno con que se calculo)"
        if longitud_hidraulica is None else
        f"paso {CODIGO_L_HIDRAULICO}: calculada con la seccion del bordillo, "
        "la pendiente transversal y la longitudinal y el aporte del punto "
        f"({longitud_hidraulica.metodo_aporte})"
        if isinstance(longitud_hidraulica.capacidad, CapacidadBordillo) else
        f"paso {CODIGO_L_HIDRAULICO}: calculada con la seccion, el "
        "revestimiento y la pendiente de la cuneta y el aporte del punto "
        f"({longitud_hidraulica.metodo_aporte})")

    return Espaciamiento(
        paso=paso(
            "F10.CUNETA",
            codigo=CODIGO_ESPACIAMIENTO,
            que="Espaciamiento maximo entre alcantarillas de alivio",
            formula="espaciamiento_max = min(L_normativo, L_hidraulico)",
            formula_cita_id="MC_HHD.4.1.2.1d",
            citas_textuales=("MC_HHD.4.1.2.1d",),
            sustitucion=(
                Magnitud("L_normativo", L_normativo, "m",
                         f"criterio adoptado '{CRITERIO_LONG_MAX_CUNETA}': el "
                         "numeral da DOS cifras con distinta fuerza y esta es "
                         "la elegida", cifras=CIFRAS_FACTOR),
                Magnitud("L_hidraulico", L_hidraulico, "m", procedencia_L,
                         cifras=CIFRAS_FACTOR)),
            resultado=Magnitud("espaciamiento_max", espaciamiento_max, "m",
                               f"gobierna el limite {gobierna.value}",
                               cifras=CIFRAS_FACTOR),
            umbral=Umbral(
                descripcion="longitud maxima de recorrido de la cuneta",
                valor=L_normativo, unidad="m",
                cita_id="MC_HHD.4.1.2.1d",
                caracter="EXIGENCIA para el maximo de region seca ('sera de "
                         "250 m como maximo') y RECOMENDACION para el de "
                         "region muy lluviosa ('se recomienda reducir esta "
                         "longitud maxima a 200 m'). No son dos lecturas de "
                         "lo mismo: son dos cifras con distinta fuerza en la "
                         "misma frase",
                aplicacion="El proyecto adopta los 200 m -- la cifra "
                           "RECOMENDADA, no la exigida -- por el regimen FEN "
                           "del corredor, que es la lectura conservadora. La "
                           "eleccion es del proyectista y esta declarada en "
                           f"'{CRITERIO_LONG_MAX_CUNETA}'. Es el techo del "
                           "espaciamiento maximo; el espaciamiento ADOPTADO se "
                           "verifica en VB1, por tramo",
                criterio_aplicado=CRITERIO_LONG_MAX_CUNETA),
            veredicto=Veredicto(
                tipo=TipoDeVeredicto.SIN_VEREDICTO,
                margen=L_normativo - espaciamiento_max, unidad="m",
                explicacion="limite, no verificacion: el espaciamiento "
                            "adoptado entre dos alivios se juzga contra el en "
                            "VB1 (INF-5.1.12: hasta T-9 este paso decia "
                            "«cumple» por construccion)"),
            elecciones=(EleccionDeProyecto(
                que_se_adopto="longitud maxima de recorrido de la cuneta",
                valor=f"{L_normativo} m",
                entre=("250 m (region seca o poco lluviosa; «sera ... como "
                       "maximo»)",
                       "200 m (region muy lluviosa; «se recomienda reducir»)"),
                de_donde="el num. 4.1.2.1 d) «Desague de las cunetas», pag. "
                         "impresa 179",
                por_que="el corredor esta en regimen FEN: la region no es "
                        "seca en el evento que dimensiona la obra. Se adopta "
                        "la cifra menor, que es la recomendada y la "
                        "conservadora",
                cita_id="MC_HHD.4.1.2.1d",
                clave_criterio=CRITERIO_LONG_MAX_CUNETA),),
        ),
        L_normativo=L_normativo,
        L_hidraulico=L_hidraulico,
        espaciamiento_max=espaciamiento_max,
        gobierna=gobierna,
        criterio_normativo=CRITERIO_LONG_MAX_CUNETA,
        numeral=NUMERAL_FASE_10,
        origen_L_hidraulico=origen,
        longitud_hidraulica=longitud_hidraulica,
    )


# ===========================================================================
# 4. VB1: el espaciamiento adoptado, por tramo
# ===========================================================================

def _obras_A_son_extremo(id_punto: Optional[str]) -> bool:
    """El criterio de la decision C, con su guardia de segunda linea."""
    eleccion = ca.valor(CRITERIO_OBRA_A_EXTREMO)
    if eleccion not in (OBRA_A_ES_EXTREMO, OBRA_A_NO_ES_EXTREMO):
        raise DatoInvalidoError(
            CRITERIO_OBRA_A_EXTREMO, valor=eleccion, id_punto=id_punto,
            motivo=f"los valores admitidos son {OBRA_A_ES_EXTREMO} y "
                   f"{OBRA_A_NO_ES_EXTREMO}")
    return eleccion == OBRA_A_ES_EXTREMO


def _progresiva_valida(campo: str, valor: float, id_punto: str) -> float:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) \
            or not (math.isfinite(valor) and valor >= 0):
        raise DatoInvalidoError(
            campo, valor=valor, id_punto=id_punto,
            motivo="una progresiva es un numero finito no negativo, en km")
    return float(valor)


def extremo_del_tramo(*, id_punto: str, progresiva_km: float,
                      inicio_declarado_km: Optional[float],
                      obras: Sequence[Tuple[str, Familia, float]],
                      fin_declarado_km: Optional[float] = None
                      ) -> ExtremoDeTramo:
    """
    --- T-9 (correcciones de la auditoria, H3 y decision C) --- El extremo del
    tramo de cuneta que VB1 mide para la alcantarilla de alivio `id_punto`:
    el de su lado de PROGRESIVAS MENORES (el sentido del flujo no es dato).

    `obras` son todas las obras del CSV, (id, familia, progresiva_km), en el
    orden del CSV (que desempata dos obras en la misma progresiva). Por orden:

      1. `inicio_declarado_km` (dato externo `inicio_tramo_cuneta_km`), que
         GANA; no puede ser POSTERIOR a la obra (DatoInvalidoError nombrando
         el par): el dato es el extremo del lado de progresivas menores.
      2. La obra anterior en progresiva que cierre el tramo: una de Familia B
         siempre; una de Familia A si el criterio
         'obras_familia_a_extremo_de_cuneta' vale «si» (DG-2018 num. 304.11,
         `Interpretacion` del registro). Una de Familia C no: es un cruce de
         canal, no un desague de la cuneta.
      3. Ninguna: el extremo es None y VB1 no se evalua (H2: el servicio lo
         registra como bloqueo que espera `inicio_tramo_cuneta_km`).

    Y los HUECOS que VB1 no mira, como avisos (H3): la cuneta entre la obra
    anterior y un inicio declarado posterior a ella, y la del lado de
    progresivas mayores del alivio cuando la obra siguiente no es otro
    alivio (que la mediria como su propio tramo) o no hay ninguna.

    --- Fase 10 con bordillo (2026-12-02) --- `fin_declarado_km` (dato
    externo `fin_tramo_cuneta_km`) es el extremo del tramo del lado de
    PROGRESIVAS MAYORES, que llega al alivio en el otro sentido: tiene que
    ser POSTERIOR a la obra (DatoInvalidoError nombrando el par), y con el
    VB1+ mide ese tramo. Declarado, el aviso de la cuneta del lado de
    progresivas mayores que VB1 no mira se sustituye por los suyos: el
    tramo que pasa por la obra siguiente, o el hueco entre el fin y una
    obra siguiente de Familia A. Sin declarar, todo es como antes.
    """
    prog = _progresiva_valida("progresiva_km", progresiva_km, id_punto)
    familias_extremo = ((Familia.B, Familia.A) if _obras_A_son_extremo(id_punto)
                        else (Familia.B,))
    nodos = [o for o in obras if o[0] == id_punto or o[1] in familias_extremo]
    ordenados = sorted(nodos, key=lambda o: o[2])          # estable: CSV
    pos = next(k for k, o in enumerate(ordenados) if o[0] == id_punto)
    anterior = ordenados[pos - 1] if pos > 0 else None
    siguiente = ordenados[pos + 1] if pos + 1 < len(ordenados) else None
    avisos = []

    familia_extremo: Optional[Familia] = None
    if inicio_declarado_km is not None:
        inicio = _progresiva_valida("inicio_tramo_cuneta_km",
                                    inicio_declarado_km, id_punto)
        if inicio > prog + TOL_UMBRAL_NORMATIVO:
            raise DatoInvalidoError(
                "inicio_tramo_cuneta_km / progresiva_km",
                valor=f"{inicio:g} km / {prog:g} km", id_punto=id_punto,
                motivo="el inicio declarado del tramo de cuneta es POSTERIOR "
                       "a la obra: `inicio_tramo_cuneta_km` es el extremo del "
                       "tramo del lado de progresivas menores del alivio, y "
                       "no se acepta en silencio un tramo que empieza "
                       "despues de su desague")
        extremo, prog_extremo, origen = (EXTREMO_DECLARADO, inicio,
                                         ORIGEN_EXTREMO_DECLARADO)
        if anterior is not None and \
                anterior[2] < inicio - TOL_UMBRAL_NORMATIVO:
            hueco = (inicio - anterior[2]) * METROS_POR_KM
            avisos.append(
                f"tramo de cuneta que VB1 no mira: entre {anterior[0]} (km "
                f"{anterior[2]:.3f}) y el inicio declarado del tramo de "
                f"{id_punto} (km {inicio:.3f}) quedan {hueco:.1f} m; si en "
                f"ellos hay cuneta, descarga en otra obra y ninguna "
                f"verificacion mide su longitud")
    elif anterior is not None:
        extremo, prog_extremo = anterior[0], anterior[2]
        familia_extremo = anterior[1]
        origen = (ORIGEN_EXTREMO_OBRA_B if anterior[1] is Familia.B
                  else ORIGEN_EXTREMO_OBRA_A)
    else:
        extremo, prog_extremo, origen = None, None, ORIGEN_EXTREMO_NINGUNO

    fin: Optional[float] = None
    if fin_declarado_km is not None:
        fin = _progresiva_valida(DATO_FIN_TRAMO, fin_declarado_km, id_punto)
        if not fin > prog + TOL_UMBRAL_NORMATIVO:
            raise DatoInvalidoError(
                f"{DATO_FIN_TRAMO} / progresiva_km",
                valor=f"{fin:g} km / {prog:g} km", id_punto=id_punto,
                motivo="el fin declarado del tramo de cuneta no es POSTERIOR "
                       "a la obra: `fin_tramo_cuneta_km` es el extremo del "
                       "tramo del lado de progresivas mayores del alivio, y "
                       "no se acepta en silencio un tramo que termina antes "
                       "de su desague")
        if siguiente is not None and \
                siguiente[2] < fin - TOL_UMBRAL_NORMATIVO:
            avisos.append(
                f"el tramo de cuneta del lado de progresivas mayores de "
                f"{id_punto}, declarado hasta el km {fin:.3f}, pasa por "
                f"{siguiente[0]} (km {siguiente[2]:.3f}, Familia "
                f"{siguiente[1].value}): si esa obra recoge la cuneta, el "
                f"tramo de {id_punto} termina en ella y VB1+ lo mide de mas")
        elif siguiente is not None and siguiente[1] is not Familia.B and \
                siguiente[2] > fin + TOL_UMBRAL_NORMATIVO:
            hueco = (siguiente[2] - fin) * METROS_POR_KM
            avisos.append(
                f"tramo de cuneta que VB1 no mira: entre el fin declarado del "
                f"tramo de {id_punto} (km {fin:.3f}) y {siguiente[0]} (km "
                f"{siguiente[2]:.3f}, Familia {siguiente[1].value}) quedan "
                f"{hueco:.1f} m; si en ellos hay cuneta, descarga en otra "
                f"obra y ninguna verificacion mide su longitud")
    elif siguiente is None:
        avisos.append(
            f"tramo de cuneta que VB1 no mira: del lado de progresivas "
            f"mayores de {id_punto} (km {prog:.3f}) no hay obra que cierre el "
            f"tramo; VB1 mide, de cada alivio, el tramo del lado de "
            f"progresivas menores, y la longitud de esa cuneta no se "
            f"verifica")
    elif siguiente[1] is not Familia.B:
        tramo_siguiente = (siguiente[2] - prog) * METROS_POR_KM
        avisos.append(
            f"tramo de cuneta que VB1 no mira: los {tramo_siguiente:.1f} m "
            f"entre {id_punto} (km {prog:.3f}) y {siguiente[0]} (km "
            f"{siguiente[2]:.3f}, Familia {siguiente[1].value}) desaguan en "
            f"una de las dos obras y ninguna verificacion mide su longitud "
            f"(VB1 mide, de cada alivio, el tramo del lado de progresivas "
            f"menores)")
    return ExtremoDeTramo(
        id_punto=id_punto, progresiva_km=prog, extremo=extremo,
        progresiva_extremo_km=prog_extremo, origen_extremo=origen,
        familia_extremo=familia_extremo, avisos=tuple(avisos),
        fin_tramo_km=fin)


def _criterio_que_gobierna(e: Espaciamiento) -> Optional[str]:
    """La clave del criterio que fija el maximo de ese extremo, o None."""
    if e.gobierna is GobiernaEspaciamiento.NORMATIVO:
        return e.criterio_normativo
    if e.longitud_hidraulica is not None:
        if isinstance(e.longitud_hidraulica.capacidad, CapacidadBordillo):
            return CRITERIO_SECCION_BORDILLO
        return CRITERIO_SECCION_CUNETA
    return None          # L_hidraulico declarado: es un dato, no un criterio


def verificar_tramo(*, id_punto: str, progresiva_km: float,
                    extremo: Optional[str],
                    progresiva_extremo_km: Optional[float],
                    origen_extremo: str,
                    maximos: Sequence[Tuple[str, Optional[Espaciamiento]]],
                    obra_de_familia_a: bool = False,
                    avisos: Sequence[str] = (),
                    lado: str = LADO_MENOR) -> TramoDeAlivio:
    """
    VB1: el tramo de cuneta que descarga en el alivio `id_punto`, del
    extremo de su lado de progresivas menores al punto, no puede exceder el
    espaciamiento maximo (num. 4.1.2.1 d), pag. impresa 179; hoja de ruta
    Fase 10):

        s = |progresiva − progresiva_extremo| · 1000   <=   min(maximos)

    `maximos` son los espaciamientos maximos de las alcantarillas de alivio
    que delimitan el tramo, con su id: los dos cuando el extremo es la obra
    B anterior -- el sentido del flujo entre dos alivios no es dato, y se
    toma el menor de los dos, que es el lado seguro --, o solo el del punto
    cuando el extremo es el inicio declarado o una obra de Familia A
    (`obra_de_familia_a`, que ademas pone en el paso la eleccion del
    criterio 'obras_familia_a_extremo_de_cuneta' y su lectura del DG-2018).
    Un `None` es un extremo cuya Fase 10 no cerro: entonces solo se puede
    verificar contra el limite normativo, y solo si el tramo ya lo excede
    (el maximo nunca lo supera).

    CUANDO VB1 NO SE EVALUA (H2 de la auditoria de T-9) el resultado lleva en
    `falta` el dato que la destraba --`inicio_tramo_cuneta_km` sin extremo,
    `L_hidraulico_m` con un maximo desconocido-- y el servicio lo registra
    como `Bloqueo` del punto: una verificacion de la aceptacion de la
    Familia B que no se evaluo no puede dejar el expediente cerrado.
    `avisos` son los huecos de cuneta que VB1 no mira (`extremo_del_tramo`).

    --- Fase 10 con bordillo (2026-12-02) --- Con `lado` = LADO_MAYOR es
    VB1+: el tramo del lado de progresivas MAYORES, del alivio al fin
    declarado (`fin_tramo_cuneta_km`), contra el espaciamiento maximo del
    punto. Mismo umbral y misma formula; cambian el codigo y los textos que
    nombran el dato. Con LADO_MENOR (por omision) el paso es el de antes.
    """
    avisos = tuple(avisos)
    mayor = lado == LADO_MAYOR
    codigo = CODIGO_VB1_MAYOR if mayor else CODIGO_VB1
    dato_extremo = DATO_FIN_TRAMO if mayor else FALTA_EXTREMO
    if extremo is None or progresiva_extremo_km is None:
        return TramoDeAlivio(
            id_punto=id_punto, progresiva_km=progresiva_km, extremo=None,
            progresiva_extremo_km=None, origen_extremo=ORIGEN_EXTREMO_NINGUNO,
            longitud_m=None, verificacion=None, aviso=AVISO_TRAMO_SIN_EXTREMO,
            falta=FALTA_EXTREMO, avisos=avisos)
    _progresiva_valida("progresiva_km", progresiva_km, id_punto)
    _progresiva_valida(dato_extremo, progresiva_extremo_km, id_punto)
    s = abs(progresiva_km - progresiva_extremo_km) * METROS_POR_KM
    conocidos = [(i, e) for i, e in maximos if e is not None]
    faltan = [i for i, e in maximos if e is None]
    L_normativo = ca.valor(CRITERIO_LONG_MAX_CUNETA)

    if faltan and not s > L_normativo + TOL_UMBRAL_NORMATIVO:
        return TramoDeAlivio(
            id_punto=id_punto, progresiva_km=progresiva_km, extremo=extremo,
            progresiva_extremo_km=progresiva_extremo_km,
            origen_extremo=origen_extremo, longitud_m=s, verificacion=None,
            aviso=(f"{codigo} (espaciamiento entre alivios) NO SE EVALUO: el "
                   f"tramo de {s:.1f} m entre {extremo} y {id_punto} no "
                   f"excede el "
                   f"limite normativo ({L_normativo:g} m), pero el "
                   f"espaciamiento maximo de {', '.join(faltan)} no se conoce "
                   f"(su Fase 10 no cerro: ver sus bloqueos) y la longitud "
                   f"por capacidad podria ser menor"),
            falta=FALTA_MAXIMO, avisos=avisos, lado=lado)

    if faltan:
        admisible, de_quien, criterio = (L_normativo, "limite normativo",
                                         CRITERIO_LONG_MAX_CUNETA)
        nota = (f"El espaciamiento maximo de {', '.join(faltan)} no se conoce "
                f"(su Fase 10 no cerro), pero ningun espaciamiento maximo "
                f"supera el limite normativo de {L_normativo:g} m y el tramo "
                f"ya lo excede: VB1 no cumple sea cual sea la longitud por "
                f"capacidad.")
    else:
        de_quien, e_min = min(conocidos, key=lambda par: par[1].espaciamiento_max)
        admisible = e_min.espaciamiento_max
        criterio = _criterio_que_gobierna(e_min)
        nota = ""
        if len(conocidos) > 1:
            nota = ("El tramo esta entre dos alcantarillas de alivio y el "
                    "sentido del flujo en la cuneta no es dato: se toma el "
                    "MENOR de sus dos espaciamientos maximos ("
                    + ", ".join(f"{i}: {e.espaciamiento_max:.1f} m"
                                for i, e in conocidos)
                    + "), que es el lado seguro.")
    citas = ["MC_HHD.4.1.2.1d"]
    elecciones: Tuple[EleccionDeProyecto, ...] = ()
    if obra_de_familia_a:
        citas += ["DG2018.304.11#DESAGUE", "MC_HHD.4.1.2.1d#ALIVIO"]
        nota = " ".join(t for t in (nota, _lectura("DG2018.304.11#DESAGUE"))
                        if t)
        elecciones = (EleccionDeProyecto(
            que_se_adopto="obra de Familia A como extremo del tramo de cuneta",
            valor=f"{OBRA_A_ES_EXTREMO}: {extremo}",
            entre=(f"{OBRA_A_ES_EXTREMO}: la obra de Familia A anterior "
                   "cierra el tramo",
                   f"{OBRA_A_NO_ES_EXTREMO}: solo una obra de Familia B o un "
                   "inicio declarado"),
            de_donde=f"el criterio adoptado '{CRITERIO_OBRA_A_EXTREMO}' [A]",
            por_que="una alcantarilla de paso de quebrada es una obra de "
                    "drenaje transversal, y el DG-2018 conduce las cunetas "
                    "hacia ellas; el Manual nombra solo las alcantarillas de "
                    "alivio",
            cita_id="DG2018.304.11#DESAGUE",
            clave_criterio=CRITERIO_OBRA_A_EXTREMO),)
    cumple = s <= admisible + TOL_UMBRAL_NORMATIVO
    paso_tramo = paso(
        "F10.TRAMO", codigo=CODIGO_TRAMO,
        que=("VB1+ - Espaciamiento adoptado entre la alcantarilla de alivio "
             "y el fin de su tramo de cuneta del lado de progresivas mayores"
             if mayor else
             "VB1 - Espaciamiento adoptado entre la alcantarilla de alivio y "
             "el extremo de su tramo de cuneta"),
        formula="s = |progresiva − progresiva_extremo| · 1000 <= "
                "espaciamiento_max",
        formula_cita_id="MC_HHD.4.1.2.1d",
        citas_textuales=tuple(citas),
        sustitucion=(
            Magnitud("progresiva", progresiva_km, "km",
                     f"columna progresiva_km de {id_punto}",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("progresiva_extremo", progresiva_extremo_km, "km",
                     f"{extremo}: {origen_extremo}", cifras=CIFRAS_MAGNITUD),
            Magnitud("s", s, "m", "longitud del tramo de cuneta",
                     cifras=CIFRAS_FACTOR),
            Magnitud("espaciamiento_max", admisible, "m",
                     f"de {de_quien} (Fase 10)", cifras=CIFRAS_FACTOR)),
        resultado=Magnitud("s", s, "m", "espaciamiento adoptado",
                           cifras=CIFRAS_FACTOR),
        umbral=Umbral(
            descripcion="espaciamiento maximo entre alcantarillas de alivio",
            valor=admisible, unidad="m", cita_id="MC_HHD.4.1.2.1d",
            caracter="EXIGENCIA de la fuente para el recorrido maximo de la "
                     "cuneta en region seca o poco lluviosa (250 m, con "
                     "justificacion tecnica para mas) y RECOMENDACION en "
                     "region muy lluviosa (200 m); la longitud por capacidad "
                     "es la condicion del num. 4.1.2.1 a) y b)",
            aplicacion="Umbral DURO POR ADOPCION del proyecto: el tramo de "
                       "cuneta no puede exceder el menor del recorrido maximo "
                       "adoptado ('long_max_cuneta') y la longitud por "
                       "capacidad. El remedio de un incumplimiento es otro "
                       "alivio, o una cuneta de mas capacidad si gobierna el "
                       "limite hidraulico",
            criterio_aplicado=criterio),
        veredicto=Veredicto(
            tipo=(TipoDeVeredicto.CUMPLE if cumple
                  else TipoDeVeredicto.NO_CUMPLE),
            margen=admisible - s, unidad="m",
            explicacion=("el tramo de cuneta no excede el espaciamiento "
                         "maximo" if cumple else
                         "el tramo de cuneta del lado de progresivas mayores "
                         "excede el espaciamiento maximo: hace falta otra "
                         f"alcantarilla de alivio entre {id_punto} y el fin "
                         "declarado, o declarar con su procedencia donde "
                         "termina de verdad la cuneta que descarga en el "
                         "alivio (`fin_tramo_cuneta_km`)" if mayor else
                         "el tramo de cuneta excede el espaciamiento maximo: "
                         "hace falta otra alcantarilla de alivio entre "
                         f"{extremo} y {id_punto}, o declarar con su "
                         "procedencia donde empieza de verdad la cuneta que "
                         "descarga en el alivio (`inicio_tramo_cuneta_km`)")),
        elecciones=elecciones,
        nota_del_proyecto=nota)
    verificacion = Verificacion(
        cumple=cumple, numeral=NUMERAL_FASE_10, valor_obtenido=s,
        valor_admisible=admisible, criterio_aplicado=criterio,
        codigo=codigo, paso=paso_tramo)
    return TramoDeAlivio(
        id_punto=id_punto, progresiva_km=progresiva_km, extremo=extremo,
        progresiva_extremo_km=progresiva_extremo_km,
        origen_extremo=origen_extremo, longitud_m=s,
        verificacion=verificacion, aviso="", avisos=avisos, lado=lado)
