"""
tests/apoyo/sensibilidad.py
===========================
El BARRIDO DE SENSIBILIDAD de T-11 (punto 3 del prompt): cada criterio [A]
o [C] que gobierna el diametro o el cabezal se barre sobre SU ventana con
`src/barrido.py` (PF-3: una clave a la vez, la misma puerta que la pestaña 2,
ninguna corrida hereda de la anterior, la comparacion es la del comparador
de E-B) sobre el JUEGO DE DATOS DE PRUEBA de la validacion integral
(`tests/fixtures/juego_validacion_integral.py`), y GENERA
`docs/validacion_sensibilidad.md`. `tests/test_t11_sensibilidad.py` lo
regenera a memoria y lo compara, de modo que el anexo no se puede
desincronizar del programa.

Regenerar::

    python -m tests.apoyo.sensibilidad --escribir

LOS JUICIOS, ESCRITOS AQUI PARA QUE SE PUEDAN AUDITAR
-----------------------------------------------------
1. QUE SE BARRE. Desde las correcciones de T-11 (H3 de su auditoria) la
   lista SE DERIVA DEL CENSO: `BARRIDOS` = los escritos a mano
   (`BARRIDOS_A_MANO`: los de PRECISIONES_T-11 y los que necesitan valores
   propios --la seccion del receptor, un opcional sin valor, un valor
   intermedio, una ventana en prosa--) MAS todo criterio con valor efectivo
   en el juego y ventana legible por maquina (`barribles_del_censo`: una
   categoria cerrada o dos extremos numericos). Lo que queda fuera esta en
   `NO_BARRIBLES` con su razon, POR NOMBRE, y un test exige que la particion
   sea exacta: ningun criterio queda sin decir si se barrio o por que no.
2. CON QUE VALORES. El PRIMER valor es el EFECTIVO en el juego (el que el
   juego declara o, si no declara nada, el del archivo): la corrida del
   primer valor ES la corrida completa de la validacion integral, y cada
   otra se compara con ella. Los demas son los extremos de la ventana
   (`Criterio.sensibilidad`): para una ventana numerica, sus dos extremos;
   para una categoria, las demas opciones; para la seccion del receptor, la
   seccion mas estrecha y lenta y la mas ancha y rapida que la ventana
   admite. Un criterio OPCIONAL sin valor (`v_max_concreto_eleccion`) no
   tiene «efectivo»: se barren sus dos extremos y el primero es la
   referencia, y se dice.
3. QUE ES «MOVER». Por (valor, punto), contra el primer valor: «mueve el
   diseño» si cambia el material o la seccion, o si el punto deja de
   dimensionar o empieza a hacerlo; «mueve veredictos» si cambia el
   veredicto de alguna verificacion (conducto, cabezal y Fase 10: la
   columna del comparador, que cuenta tambien la que aparece o desaparece);
   «mueve el HW» si solo cambia la carga que gobierna en mas de
   `TOL_HW_SENSIBILIDAD_M` (antes con `!=` exacto: una longitud que movia
   el HW en 3e-6 m lo «movia»). «Leido, sin efecto medible» quiere decir
   eso y NADA MAS: no compara las otras magnitudes (la hoya de socavacion,
   el espesor de la proteccion, las longitudes, los margenes, el armado),
   que pueden cambiar. «No lo lee la corrida» si la clave no esta
   entre los criterios usados de NINGUNA de sus corridas: entonces barrerla
   no puede mover nada, y la razon de que no se lea esta escrita en
   `NO_LEIDO_PORQUE` --- un test exige que esa lista coincida con la medida,
   en los dos sentidos.

Lo que este modulo NO hace: no calcula (lee los volcados del barrido), no
escribe en `src/` y no deja nada declarado: cada barrido parte del estado
vacio de declaraciones y lo repone al salir.
"""

from __future__ import annotations

import contextlib
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import cli
from src import barrido
from src import criterios_adoptados as ca
from src import datos_sitio as ds
from src import servicio
from tests.apoyo import procesos
from tests.apoyo import validacion_integral as V
from tests.apoyo.criterios import sin_valor
from tests.fixtures import juego_validacion_integral as J

RAIZ = Path(__file__).resolve().parents[2]
DOCUMENTO = RAIZ / "docs" / "validacion_sensibilidad.md"

NOTA = ("barrido de sensibilidad de la validacion integral de T-11 sobre DATOS "
        "DE PRUEBA, NO DEL PROYECTO: el valor recorre la ventana del criterio")

GRUPO_CONDUCTO = "conducto"
GRUPO_CABEZAL = "cabezal"
GRUPO_PROTECCION = "protección"
GRUPO_CUNETA = "cuneta"
GRUPO_HIDROLOGIA = "hidrología"
GRUPO_SIN_CONSUMIDOR = "sin consumidor"

# La carga que gobierna «se mueve» si cambia en mas de esto: media unidad de
# la cuarta cifra decimal con que el anexo la imprime. Precision de lectura,
# no un valor de proyecto (correcciones de T-11, H3: con `!=` exacto,
# `metodo_longitud_conducto` «movia» el HW de C-01 en 3e-6 m).
TOL_HW_SENSIBILIDAD_M = 5e-5

# La seccion del receptor mas estrecha y lenta y la mas ancha y rapida que la
# ventana de `seccion_receptor` admite (cada campo en su extremo).
SECCION_ESTRECHA = {"b_m": 1.5, "z_HV": 1.0, "S": 0.0005, "n": 0.035,
                    "altura_total_m": 1.2}
SECCION_ANCHA = {"b_m": 3.0, "z_HV": 2.0, "S": 0.0015, "n": 0.025,
                 "altura_total_m": 2.5}

# Las bases sobre las que se barre: el juego completo, o el juego con un
# cambio (la forma de `J.VARIANTES`).
BASES: Dict[str, Tuple[str, Tuple[Tuple[Any, ...], ...]]] = {
    "juego": ("el juego completo", ()),
    "juego_sin_TW": ("el juego sin `TW_m` (el TW sale de la vía 4 de la Sec. "
                     "1.3, los escenarios acotados con la sección del receptor)",
                     (("externo", "globales", "TW_m", None),)),
    # Correcciones de T-11 (H6): el resultado de `v_max_concreto_eleccion`
    # con el TMC excluido por los sulfatos del juego.
    "juego_tmc_excluida": ("el juego con `suelo_agresivo_lrfd_sobre_tmc` = "
                           "'excluye' (dentro de su ventana): el TMC queda "
                           "fuera por los sulfatos del juego (500 ppm > 200)",
                           (("declarar", "suelo_agresivo_lrfd_sobre_tmc",
                             "excluye"),)),
    # VE-2 (d): la variante del juego con el caudal CALCULADO, la de la
    # corrida de referencia `hidrologia_calculada`. Con el juego completo el
    # caudal es el declarado y un criterio de la Fase 1-bis no se lee.
    "juego_caudal_calculado": ("el juego con `Q_m3s` vacío en A-01, A-02 y "
                               "B-01 (variante `caudal_calculado`): el "
                               "caudal lo calcula la Fase 1-bis",
                               J.VARIANTES["caudal_calculado"][1]),
    # VE-3.5: el juego SIN el paso y el tope del dimensionamiento de la
    # zapata. Con ellos la zapata crece hasta cumplir y E1 a E3 pasan con
    # cualquier valor de los dos [A] de §3.1; sin ellos el dimensionamiento
    # se detiene y la geometria verificada es la de la REGLA, que es la que
    # §3.1 mide.
    # Desde VE-3.9 el criterio tiene valor de archivo: «declarar None» ya
    # no lo vacia, y la base lo deja SIN VALOR (`sin_valor`, archivo
    # incluido) para que la geometria siga siendo la de la regla.
    "juego_cabezal_de_la_regla": ("el juego sin "
                                  "`dimensionamiento_zapata_cabezal`: la "
                                  "zapata es la de la regla de T-7a, sin "
                                  "dimensionar (VE-3.5, VE-3.9)",
                                  (("sin_valor",
                                    "dimensionamiento_zapata_cabezal"),)),
}


@dataclass(frozen=True)
class Barrido:
    clave: str
    grupo: str
    por_que: str                      # por que esta en la lista
    base: str = "juego"
    valores: Tuple[Any, ...] = ()     # vacio: se derivan de la ventana


BARRIDOS_A_MANO: Tuple[Barrido, ...] = (
    # --- los que gobiernan el diametro (PRECISIONES_T-11) ---------------
    Barrido("HW_D_max", GRUPO_CONDUCTO, "tope de V4b (PRECISIONES)"),
    Barrido("borde_libre_bajo_tw_ahogante", GRUPO_CONDUCTO,
            "lectura de V1 cuando el receptor llena la sección (PRECISIONES)"),
    Barrido("seccion_receptor", GRUPO_CONDUCTO,
            "sección adoptada del receptor (PRECISIONES), con el TW del juego"),
    Barrido("seccion_receptor", GRUPO_CONDUCTO,
            "sección adoptada del receptor (PRECISIONES), con el TW por la "
            "vía 4", base="juego_sin_TW"),
    Barrido("v_max_tmc", GRUPO_CONDUCTO, "techo de V3 del TMC (PRECISIONES)"),
    Barrido("v_max_hdpe", GRUPO_CONDUCTO, "techo de V3 del HDPE (PRECISIONES)"),
    Barrido("v_max_concreto_eleccion", GRUPO_CONDUCTO,
            "techo de V3 del concreto, opcional (PRECISIONES)",
            valores=(3.0, 6.0)),
    Barrido("v_max_concreto_eleccion", GRUPO_CONDUCTO,
            "techo de V3 del concreto con el TMC excluido por los sulfatos "
            "(correcciones de T-11, H6: el resultado de 3.0 m/s depende de "
            "`suelo_agresivo_lrfd_sobre_tmc`)",
            base="juego_tmc_excluida", valores=(3.0, 6.0)),
    Barrido("regimen_v2b", GRUPO_CONDUCTO,
            "régimen del indicador de V2b (PRECISIONES)"),
    Barrido("hw_entrada_fuera_de_rango", GRUPO_CONDUCTO,
            "carga de entrada fuera del rango de la corrección (PRECISIONES)"),
    Barrido("n_manning_cajon", GRUPO_CONDUCTO,
            "doble n del marco (PRECISIONES). Se barre la alternativa de "
            "TABLA (n menor); el lado ALTO de la ventana, el num. B.3 del "
            "HDS-5 (0.012 a 0.022 en un cajón vaciado in situ), NO SE MIDIÓ: "
            "la ficha dice que se declara «como el par de la especificación "
            "del encofrado», y la puerta lo rechaza (la forma del criterio es "
            "`str`). C-01 lo gobierna la salida, que es donde n pesa"),
    # VE-7 fix-suite: el primer valor es el EFECTIVO del juego, que desde
    # entonces declara 0.30 m (el canto que la app pide para cerrar el
    # portico de C-01, ficha VE7B-11); hasta entonces era el de archivo.
    Barrido("espesor_pared_cajon", GRUPO_CONDUCTO,
            "espesor de pared del marco (correcciones de T-11, H3); la "
            "ventana está en prosa (0.20 a 0.30 m, ficha T3-08)",
            valores=(0.30, 0.25, 0.20)),
    # --- los que T-11 añadio por gobernar una fila de la Fase 5 ---------
    Barrido("borde_libre_y_sobre_d_max", GRUPO_CONDUCTO,
            "umbral de V1, sólo endurecible (T-11). Se barre además un valor "
            "intermedio (0.6): el extremo inferior de la ventana (0.0) no lo "
            "cumple ningún conducto con caudal",
            valores=(0.75, 0.6, 0.0)),
    Barrido("ke_entrada", GRUPO_CONDUCTO,
            "pérdida de entrada del tubo en el control de salida (T-11)"),
    Barrido("embocadura_cabezal", GRUPO_CONDUCTO,
            "tipo de embocadura del punto: carta, ke y cabezal (T-11)"),
    Barrido("fraccion_llena_mayor_parte", GRUPO_CONDUCTO,
            "regla del perfil de la lámina, «la mayor parte» lleno (T-11)"),
    Barrido("instalacion_estandar_concreto", GRUPO_CONDUCTO,
            "instalación del tubo de concreto en la Fase 8 (T-11)"),
    Barrido("carga_viva_bajo_relleno_alto", GRUPO_CONDUCTO,
            "carga viva pasados 8 ft de relleno en la Fase 8 (T-11)"),
    Barrido("eta_importancia_operativa_conducto", GRUPO_CONDUCTO,
            "el η del cruce: Fase 8 y combinaciones del cabezal "
            "(PRECISIONES)"),
    # --- los del cabezal (PRECISIONES_T-11) ----------------------------
    Barrido("factor_muro_eleccion", GRUPO_CABEZAL,
            "reducción de k_h por desplazamiento (PRECISIONES)"),
    Barrido("gamma_EQ", GRUPO_CABEZAL,
            "factor de la carga viva en el Evento Extremo I (PRECISIONES)"),
    Barrido("fraccion_delta_sobre_phi_trasdos", GRUPO_CABEZAL,
            "fricción del trasdós δ/φ (PRECISIONES)"),
    Barrido("fila_phi_estabilidad_cabezal", GRUPO_CABEZAL,
            "fila de φ de la estabilidad LRFD (PRECISIONES)",
            base="juego_cabezal_de_la_regla"),
    Barrido("factores_inclinacion_carga_portante", GRUPO_CABEZAL,
            "factores de inclinación de la capacidad portante (PRECISIONES)",
            base="juego_cabezal_de_la_regla"),
    Barrido("regla_pendiente_relleno_trasdos", GRUPO_CABEZAL,
            "superficie del relleno para el empuje (PRECISIONES)"),
    Barrido("regimen_resistencia_elementos_cabezal", GRUPO_CABEZAL,
            "empuje con que se arman los elementos (PRECISIONES)"),
    # --- los que T-11 añadio del cabezal ---------------------------------
    Barrido("eta_ductilidad_cabezal", GRUPO_CABEZAL, "η_D del cabezal (T-11)"),
    Barrido("eta_redundancia_cabezal", GRUPO_CABEZAL,
            "η_R del cabezal (T-11)"),
    Barrido("marco_estabilidad_cabezal", GRUPO_CABEZAL,
            "cuál marco de estabilidad rige (T-11)"),
    Barrido("regimen_cabezal", GRUPO_CABEZAL,
            "muro que cede o que no cede en la estabilidad (T-11)"),
    Barrido("drenaje_trasdos", GRUPO_CABEZAL,
            "trasdós drenado o no (T-11)"),
    Barrido("fc_cabezal_mpa", GRUPO_CABEZAL,
            "resistencia del concreto del cabezal (T-11)"),
    Barrido("duracion_caudal_pico_socavacion_min", GRUPO_CABEZAL,
            "duración del pico para la hoya de socavación, que baja el "
            "desplante del cabezal de salida (T-11)"),
    # --- VE-2 (d) --- el factor de intervalo fijo de la serie de 24 h,
    # sobre la variante con el caudal calculado (en el juego no se lee).
    Barrido("factor_intervalo_fijo_p24", GRUPO_HIDROLOGIA,
            "factor de intervalo fijo de la serie de 24 h (VE-2 (d)), sobre "
            "el caudal CALCULADO: con el juego completo el caudal es el "
            "declarado y el factor no se lee",
            base="juego_caudal_calculado"),
)

def _efectivo(clave: str) -> Any:
    return J.DECLARACIONES.get(clave, ca.criterio(clave).valor)


def ventana_legible(clave: str) -> Optional[Tuple[Any, ...]]:
    """
    Los OTROS valores de la ventana de un criterio, si es legible por
    maquina: una categoria cerrada (las demas opciones) o una ventana
    numerica de dos extremos (los dos). None si no lo es.
    """
    c = ca.criterio(clave)
    s = c.sensibilidad
    efectivo = _efectivo(clave)
    # Una forma mixta (una categoria o un numero: 'clase_concreto_losa_entrega',
    # auditoria Fable 09/12) se barre como la de su valor efectivo.
    formas = c.forma if isinstance(c.forma, tuple) else (c.forma,)
    if "categoria" in formas and isinstance(efectivo, str) and \
            isinstance(s, tuple) and s and all(isinstance(x, str) for x in s):
        return tuple(v for v in s if v != efectivo)
    if c.forma in ("float", "int") and isinstance(s, tuple) and len(s) == 2 \
            and all(isinstance(x, (int, float)) and not isinstance(x, bool)
                    for x in s):
        return tuple(type(efectivo)(v) for v in s)
    return None


def barribles_del_censo() -> Tuple[str, ...]:
    """
    Todo criterio [A] o [C] con valor efectivo en el juego (el que el juego
    declara o el de archivo) y ventana legible por maquina, en el orden del
    archivo. Un [N→] con ventana no se barre: su valor lo fija la analogia
    con la norma, no una eleccion del proyectista (relleno con la geometria
    real, 'separacion_secciones_relleno_m').
    """
    return tuple(k for k in ca.CRITERIOS
                 if ca.CRITERIOS[k].etiqueta in ("A", "C")
                 and _efectivo(k) is not None and ventana_legible(k))


def _grupo(clave: str) -> str:
    from src import variables_entrada as ve
    modulos = set(ve.variable(clave).consumido_por)
    if modulos & {"M2_material", "M3_hidraulica", "M4_control",
                  "M5_verificaciones", "M7_geometria", "M8_estructural",
                  "M8b_losa_aproximacion", "MC_canales", "MD"}:
        return GRUPO_CONDUCTO
    if "M9_cabezal" in modulos:
        return GRUPO_CABEZAL
    if "M6_proteccion" in modulos:
        return GRUPO_PROTECCION
    if "M10_espaciamiento" in modulos:
        return GRUPO_CUNETA
    if "MH_hidrologia" in modulos:
        return GRUPO_HIDROLOGIA
    return GRUPO_SIN_CONSUMIDOR


POR_QUE_DERIVADO = ("derivado del censo (valor efectivo y ventana legible "
                    "por máquina; correcciones de T-11, H3)")

BARRIDOS: Tuple[Barrido, ...] = BARRIDOS_A_MANO + tuple(
    Barrido(k, _grupo(k), POR_QUE_DERIVADO) for k in barribles_del_censo()
    if k not in {b.clave for b in BARRIDOS_A_MANO})

# LOS QUE NO SE BARREN, POR NOMBRE Y CON SU RAZON (correcciones de T-11,
# H3). El test exige que `BARRIDOS` y esta tabla partan el censo entero.
_R_SIN_VALOR = ("sin valor de archivo y el juego no lo declara: no hay "
                "valor efectivo desde el que barrer")
_R_OPCIONAL = ("[A] OPCIONAL sin valor: sin declararlo rige la regla escrita "
               "en su ficha; el juego no lo declara")
_R_ENSAYO = ("dato de ensayo o de sitio, sin ventana: se declara con su "
             "trazabilidad, no se elige")
_R_TABLA = ("su valor es una fila o un conjunto de filas de una tabla "
            "(forma estructurada) y la ventana, si la hay, va por fila o en "
            "prosa: no es legible por máquina")
_R_POR_CAMPO = ("ventana POR CAMPO de un dict: barrerlo exige elegir una "
                "esquina por campo, y no se hizo (NO SE MIDIÓ)")
_R_DERIVADA = "Derivada de otros criterios o del registro: no se declara"
_R_ANALOGIA = ("valor de una fuente ([N→] o [C]) sin ventana: no hay rango "
               "que barrer")
_R_PROSA = ("ventana en prosa (un piso o una regla, sin dos extremos): no "
            "es legible por máquina y no se barrió (NO SE MIDIÓ)")
_R_SIN_CONSUMIDOR = ("sin consumidor "
                     "(`tests/test_nivel_medido.py::SIN_CONSUMIDOR_Y_SIN_MEDIDA`)")

NO_BARRIBLES: Dict[str, str] = {
    "PERFIL_SUELO_PRESUNTO": _R_ENSAYO + "; " + _R_SIN_CONSUMIDOR,
    "clase_sitio": _R_SIN_VALOR + "; " + _R_ENSAYO + "; " + _R_SIN_CONSUMIDOR,
    "F_pga": _R_TABLA,
    "k_v": ("forma compuesta (categoria o numero) con la ventana en prosa: "
            + _R_PROSA),
    "pendiente_relleno_trasdos_i": _R_OPCIONAL,
    # --- VE-3.7 --- solo cambia la longitud publicada del remanso del canal
    # en un AVISO (canal suave, Familia C): ningun diseño ni veredicto.
    "fraccion_fin_remanso_canal": _R_OPCIONAL,
    "friccion_muro_suelo_delta": _R_OPCIONAL,
    "riesgo_admisible_propietario": _R_OPCIONAL,
    "coeficiente_escorrentia_superficie_vial": _R_DERIVADA,
    "hds5_embocadura_hdpe": _R_TABLA,
    "metodo_transicion_hds5": _R_ANALOGIA,
    "n_manning_hdpe": _R_TABLA,
    "geometria_control_salida": _R_ANALOGIA,
    "velocidad_minima_autolimpieza_m_s": (
        "sólo endurecible por encima de 0.25 m/s, sin techo: " + _R_PROSA),
    "resguardo_HW_subrasante": _R_ANALOGIA,
    "TW_receptor": (_R_SIN_VALOR + "; dato del receptor (ANA / Junta), y con "
                    "la sección de archivo de `seccion_receptor` nunca se lee"),
    "seccion_cuneta": _R_POR_CAMPO,
    "dimensionamiento_zapata_cabezal": (
        "valor de archivo del dueño (paso 0.10 m, tope 1.5·H_c, VE-3.9); "
        + _R_POR_CAMPO),
    # --- arreglos de fallas (punto 2) --- la grilla de las cartelas del
    # portico: un dict con ventana por campo.
    "rango_cartelas_portico": (
        "valor de archivo del autor (0.15 a 0.30 m en pasos de 0.05 m, "
        "2026-12-06); " + _R_POR_CAMPO),
    "TR_evento_extremo": ("el juego lo declara (500 años) pero la ficha no "
                          "tiene ventana: el TR del evento extremo lo fija el "
                          "Propietario con el estudio hidrológico"),
    "c_phi_fundacion": _R_ENSAYO,
    # --- VE-4d --- el desborde admitido de V8, que el juego no declara (su
    # umbral es «sin_desborde_de_la_plataforma»).
    "caudal_unitario_admisible_desborde_m2s": _R_SIN_VALOR,
    # --- cierres C2 y C4 (entraron sin clasificar; se clasifican al integrar
    # #59/#60/#61): el revestimiento de la entrada y la cama del marco con
    # ventana por campo y los dos pisos [C] del enrocado, sin ventana. Desde
    # la integracion del relleno con la geometria real el juego declara los
    # dos [A] del metrado de C2 (datos de prueba): el revestimiento sigue sin
    # barrerse (ventana por campo) y la linea del relleno sobre la clave
    # (0.30 m, ventana 0 a 1 m) pasa a los barridos derivados del censo.
    "revestimiento_talud_entrada": (
        "el juego lo declara (franjas de 1.00 m, 0.20 m y 0.30 m de "
        "resguardo, datos de prueba); " + _R_POR_CAMPO + "; y solo mueve "
        "el metrado del revestimiento, que el anexo no compara"),
    "cama_marco": _R_POR_CAMPO,
    "espesor_min_practico_enrocado_m": _R_ANALOGIA,
    "clase_min_enrocado": _R_ANALOGIA,
    # --- relleno con la geometria real --- [N→] (EG-2013 102.03 d., por
    # analogia) con ventana 5 a 20 m: no es una eleccion que barrer, y solo
    # lo lee el relleno 502.A (M12, paso 11.9).
    "separacion_secciones_relleno_m": (
        "[N→] por analogia con EG-2013 102.03 d.: su valor lo fija la norma "
        "y no se barre; y solo mueve el metrado del relleno 502.A (M12, "
        "paso 11.9), que el anexo no compara"),
    # --- VE-4c --- la sobreelevacion admisible del perfil de remanso de V5
    # (0 a 0.30 m), que solo se lee con el metodo
    # «perfil_de_remanso_paso_a_paso», que el juego no declara.
    "sobreelevacion_admisible_remanso_m": (
        _R_SIN_VALOR + "; y el juego no lo lee (metodo de V5 sin perfil de "
        "remanso)"),
    # --- VE-4a --- la fila de phi de 11.6.3.7 para el FS DECLARADO de E4 y
    # E5, que el juego no declara.
    "fila_phi_estabilidad_global": (
        _R_SIN_VALOR + "; y el juego no lo lee (sin FS de E4/E5 declarado)"),
    "coeficientes_desborde_plataforma": (
        "la Figura 3.11 del HDS-5 digitalizada (curvas por superficie); "
        + _R_ANALOGIA + "; y el juego no lo lee (umbral sin desborde)"),
    "capacidad_portante_adm": (_R_SIN_VALOR + "; " + _R_ENSAYO),
    # VE-7 fix-suite: el juego lo declara (8.0, dato de prueba, para
    # contrastar `licuefaccion_ems`) y desde VE-5 lo lee la Fase 0-bis.
    "Mw_licuefaccion": ("el juego lo declara (8.0, dato de prueba) pero no "
                        "tiene ventana: " + _R_ENSAYO),
    # --- desempeño de la licuacion --- el ru del suelo lateral licuado de
    # la fila V7-L: su valor es el extremo fisico (ru = 1), no una eleccion.
    "ru_suelo_lateral_licuado": (
        _R_ANALOGIA + " (es el extremo fisico de la definicion de "
        "licuacion, ru = 1); y solo lo lee la fila V7-L, en un punto que "
        "licua con la base del conducto bajo el freatico medido"),
    # --- VE-5 (mh, ficha T1-05) --- los K, m y n de la IDF regional.
    "factores_idf_regional": (
        _R_SIN_VALOR + "; " + _R_ENSAYO + "; y sólo los lee el caudal "
        "calculado con 'relacion_intensidad_duracion' = 'idf_regional_ec17'"),
    # --- VE-5 met / VE-7 --- los de los metrados de la Fase 11.
    "incremento_acero_por_despiece": (
        "el juego lo declara (0.10, dato de prueba) pero la ficha no tiene "
        "ventana (lo fija el despiece de los planos); y sólo mueve el "
        "metrado del acero, que el anexo no compara"),
    "sobreancho_excavacion_estructuras_m": (
        _R_OPCIONAL + "; y sólo mueve el metrado de la excavación, que el "
        "anexo no compara"),
    "techos_de_transcripcion_fase_6": (
        _R_OPCIONAL + "; sin declarar no emite ningún aviso de "
        "transcripción"),
    "diametros_normalizados": _R_TABLA,
    "secciones_cajon_normalizadas": _R_TABLA,
    "embocadura_cajon": _R_TABLA,
    "n_celdas_cajon": _R_PROSA,
    # --- generalizar-opciones-obra --- el tope de barriles solo actua con
    # la busqueda activa o con barriles declarados por obra, y su ventana
    # (1 a 3) esta en prosa, como la de 'n_celdas_cajon'.
    "n_barriles_max_obra": _R_PROSA,
    "ke_entrada_cajon": _R_TABLA,
    "D_max_catalogo": _R_OPCIONAL,
    "cobertura_minima_aashto": _R_TABLA,
    "cobertura_minima_cajon": _R_PROSA,
    # --- arreglos de fallas (punto 4) --- con valor de archivo
    # ('extrapolar_lineal', decision del autor); su ventana es prosa.
    "h_eq_bajo_altura_tabulada": (_R_PROSA + "; condicional que el juego "
                                  "no dispara (muro de menos de 1.524 m)"),
    "h_eq_banda_intermedia_borde": (_R_SIN_VALOR + "; condicional que el juego "
                                    "no dispara (trasdós a menos de 0.3048 m "
                                    "del borde)"),
    "espesor_pared_conducto": _R_TABLA,
    "D_max_norma_producto": _R_TABLA,
    "durabilidad_tmc_umbrales": _R_POR_CAMPO,
    "sucs_fundacion_deficiente": _R_TABLA,
    "suelo_agresivo_acero_lrfd": _R_TABLA,
    "clases_producto_por_relleno": _R_TABLA,
    "parametros_diseno_hdpe": _R_POR_CAMPO,
    # --- almacenamiento-terraplen (TPE-01) --- el paso y la duracion del
    # hietograma del transito por embalse: ventana por campo, y el juego no
    # declara el transito (su caudal es declarado: no hay tormenta).
    "hietograma_de_transito": _R_POR_CAMPO,
    "perfil_hdpe_fabricante": _R_OPCIONAL,
    # --- Fase 10 con bordillo (2026-12-02) --- el juego es de cuneta: el
    # tipo de drenaje y el uso maximo son opcionales sin valor, y la seccion
    # del bordillo solo la lee la Fase 10 con «bordillo».
    "tipo_drenaje_longitudinal": _R_OPCIONAL,
    "uso_max_capacidad_bordillo": _R_OPCIONAL,
    "seccion_bordillo": (
        _R_SIN_VALOR + "; y sólo la lee la Fase 10 con "
        "'tipo_drenaje_longitudinal' = «bordillo», que el juego no declara"),
    "angulo_aletas": _R_POR_CAMPO,
    "factores_carga_aashto": _R_TABLA,
    "peso_especifico_concreto_kn_m3": _R_ANALOGIA,
    "predimensionamiento_cabezal": (
        _R_POR_CAMPO + ". El campo que la lectura del cabezal de la regla "
        "pide, `fraccion_ancho_zapata` = 0.7, YA ES EL TECHO de su ventana "
        "(0.4–0.7): dentro de la ventana la zapata sólo puede achicarse, y "
        "una zapata más ancha se declara por punto (`cabezal_declarado`, "
        "variante `zapata_declarada_3m`)"),
    "talud_delante_del_cabezal": (_R_SIN_VALOR + "; " + _R_ENSAYO + "; "
                                  "condicional que el juego no dispara "
                                  "(terreno en talud delante del cabezal)"),
    "metodo_estabilidad_global": (_R_SIN_VALOR + "; E4 y E5 no se evalúan "
                                  "(ficha T7B-07)"),
    "categoria_refuerzo_aashto": (
        "el juego lo declara ('A'), pero su ventana es la lista de filas de "
        "la tabla con su descripción y la forma es `str`: " + _R_TABLA),
    "factor_recubrimiento_banda_intermedia_ac": _R_PROSA,
    "exposicion_quimica_ems": _R_ENSAYO,
    "situacion_recubrimiento_aashto": _R_TABLA,
    "tabla_recubrimiento_aashto_mm": _R_DERIVADA,
    "cortante_alto_muro_e060_art_11_10_10_2": _R_ANALOGIA,
    "cuantia_vertical_cortante_alto_e060_art_11_10_10_3": _R_ANALOGIA,
    "procedimiento_flexion_corte_aashto_sec5": _R_TABLA,
    "dentellon_losa_entrega": _R_ANALOGIA,
    "profundidad_cimentacion_min_cabezal_m": _R_ANALOGIA,
    "peralte_min_zapata_armada_m": _R_ANALOGIA,
    "peso_especifico_saturado_relleno_kn_m3": _R_ENSAYO,
    "catalogo_barras_refuerzo_cabezal": _R_TABLA,
    "concreto_ciclopeo_cabezal": (_R_POR_CAMPO + "; ningún cabezal del juego "
                                  "es de gravedad"),
    "espesor_min_zapata_concreto_simple_m": _R_ANALOGIA,
    # --- VE-6 (ficha T7C-10) --- la constante CUANTIA_MIN_MURO, criterio
    # [N→] desde VE-6: el valor es el del 14.3.1 aplicado por analogia.
    "cuantia_minima_muro_e060": _R_ANALOGIA,
    "edicion_que_rige_el_expediente": _R_SIN_VALOR + "; " + _R_SIN_CONSUMIDOR,
    "edicion_legal_que_rige_el_expediente": (_R_SIN_VALOR + "; "
                                             + _R_SIN_CONSUMIDOR),
    # --- VE-2 (c2) --- solo lo lee V7 con 'nivel_agua_diseno_v7' =
    # 'nf_del_punto'; su barrido es el de ese criterio, que si se barre.
    "margen_estacional_nf_v7_m": _R_SIN_VALOR + "; " + _R_PROSA,
    # --- VE-4e --- solo lo lee el sismo del cabezal con 'drenaje_trasdos' =
    # 'sin_drenaje', que el juego no declara (lo miden las dos variantes
    # sin drenaje de `docs/validacion_integral.md`).
    "nivel_agua_relleno_sin_drenaje_bajo_sismo": (
        _R_SIN_VALOR + "; condicional que el juego no dispara (trasdós sin "
        "drenaje declarado)"),
    # --- losas de aproximacion (M8b) --- la serie de espesores de la losa
    # (minimo, maximo y paso, cada uno con su ventana).
    "espesor_losa_aproximacion": (_R_POR_CAMPO + "; condicional que el juego "
                                  "no dispara (ninguna obra declara losa "
                                  "portante)"),
}


# Por que la corrida no lee una clave. El test exige que estas sean
# EXACTAMENTE las claves (y bases) que la medida da como no leidas.
NO_LEIDO_PORQUE: Dict[Tuple[str, str], str] = {
    # --- arreglos de fallas, punto 2 --- la cartela solo se busca cuando el
    # portico falla y solo por cortante en los bordes de losa.
    ("cartelas_portico", "juego"): (
        "el marco de C-01 cierra A2 sin cartelas: la búsqueda de la cartela "
        "sólo se pide cuando el pórtico no cierra y lo único que falla es el "
        "cortante en los bordes de losa, y ninguna corrida del juego llega "
        "ahí"),
    ("agua_del_relleno_bajo_sismo", "juego"): (
        "el trasdós del juego es drenado (valor de archivo desde VE-3.16) y "
        "su freático queda bajo las zapatas: no hay agua en el plano de empuje bajo sismo, que es lo "
        "único que lee la elección (VE-3.14, C11.6.5.3)"),
    ("seccion_receptor", "juego"): (
        "el juego declara `TW_m` (vía 1 de la Sec. 1.3), que manda sobre las "
        "vías 3 y 4, las únicas que usan la sección del receptor"),
    ("borde_libre_bajo_tw_ahogante", "juego"): (
        "el TW del juego (0.30 m sobre el fondo de la salida; 0.41 m en C-01) "
        "no supera el llenado admisible de V1 (0.75 de la altura: 0.675 m en "
        "el Ø 0.90 y en el marco de 0.90 m): la lectura sólo se pide cuando "
        "el nivel del receptor toma el borde libre"),
    ("hw_entrada_fuera_de_rango", "juego"): (
        "ningún punto queda fuera del rango de la corrección por pendiente "
        "(la carta da carga positiva en todos los escalones evaluados)"),
    # --- los derivados del censo que la corrida no lee (correcciones de
    # T-11, H3) ---
    ("inclinacion_muro_beta", "juego"): (
        "sólo lo lee la vía de contraste de Coulomb / Mononobe-Okabe; el "
        "empuje que rige sale de la cuña de tanteo sobre el plano vertical "
        "del talón"),
    ("homogeneidad_serie_fen", "juego"): (
        "sólo lo lee el caudal CALCULADO; en el juego el caudal es el "
        "declarado del CSV (lo mide la variante `caudal_calculado_sin_fen` "
        "de `docs/validacion_integral.md`)"),
    ("distribucion_precipitacion_maxima", "juego"): (
        "hidrología: sólo la lee el caudal calculado, y en el juego el caudal "
        "es el declarado"),
    ("nivel_significancia_ks", "juego"): (
        "hidrología: sólo lo lee el caudal calculado"),
    ("intervalos_de_clase_chi_cuadrado", "juego"): (
        "hidrología: sólo lo lee la prueba chi-cuadrado del caudal calculado, "
        "y en el juego el caudal es el declarado"),
    ("relacion_intensidad_duracion", "juego"): (
        "hidrología: sólo la lee el caudal calculado"),
    ("duracion_minima_lluvia_min", "juego"): (
        "hidrología: sólo la lee el caudal calculado"),
    ("tc_fuera_de_la_poblacion_del_metodo", "juego"): (
        "hidrología: sólo la lee el caudal calculado"),
    ("coeficiente_uniformidad_temez", "juego"): (
        "hidrología: sólo la lee el caudal calculado con Témez"),
    ("fabricacion_tmc", "juego"): (
        "ningún punto adopta TMC: el concreto es el primer candidato"),
    ("relleno_estructural_hdpe", "juego"): (
        "ningún punto adopta HDPE: el concreto es el primer candidato"),
    ("carga_viva_tubo_concreto_somero", "juego"): (
        "sólo lo lee un tubo de concreto con cobertura menor a 2.0 ft "
        "(0.6096 m); los tubos del juego tienen relleno mayor"),
    ("criterio_traccion_cabezal_ciclopeo", "juego"): (
        "ningún cabezal del juego es de gravedad: con D >= 0.90 m todos son "
        "voladizo armado (T-7a)"),
    ("junta_arranque_cabezal_ciclopeo", "juego"): (
        "ningún cabezal del juego es de gravedad"),
    ("empuje_sismico_muro_que_no_cede", "juego"): (
        "sólo lo lee la estabilidad del cabezal con `regimen_cabezal` = "
        "'no_cedente'; en el juego los cabezales son cedentes (lo mide el "
        "barrido de `regimen_cabezal`)"),
    # --- losas de aproximacion (M8b) --- los cuatro barribles de la losa de
    # aproximacion: solo los lee M8b, y M8b solo corre con una obra que
    # declare `losa_portante_del_punto` sobre un marco somero.
    **{(clave, "juego"): (
        "sólo lo lee el diseño de las losas de aproximación (M8b), que sólo "
        "corre con `losa_portante_del_punto` sobre un marco somero; ninguna "
        "obra del juego declara losa portante (lo mide "
        "`tests/test_M8b_losa_aproximacion.py`)")
       for clave in ("longitud_losa_aproximacion_m",
                     "apoyo_losa_aproximacion_m",
                     "asentamiento_relleno_losa_aproximacion_m",
                     "cortante_losa_aproximacion")},
    # --- canales excavados (MC_canales) --- el borde libre y la lectura del
    # talud del canal: solo los lee MC_canales, y MC_canales solo corre con
    # una obra que declare `canal_entrada_del_punto` o `canal_salida_del_punto`.
    **{(clave, "juego"): (
        "sólo lo lee el canal excavado de entrada o de salida (MC_canales), "
        "que sólo corre con `canal_entrada_del_punto` o "
        "`canal_salida_del_punto`; ninguna obra del juego declara canal (lo "
        "mide `tests/test_MC_canales.py`)")
       for clave in ("borde_libre_canal_excavado_m",
                     "lectura_talud_referencial_corte")},
}


def valores_de(b: Barrido) -> Tuple[Any, ...]:
    """El efectivo en el juego primero, y despues los extremos de la ventana."""
    if b.valores:
        return b.valores
    efectivo = _efectivo(b.clave)
    if b.clave == "seccion_receptor":
        return (efectivo, SECCION_ESTRECHA, SECCION_ANCHA)
    if b.clave in ("n_manning_cajon",):
        otros: Tuple[Any, ...] = ("concreto_afinado",)
    else:
        otros = ventana_legible(b.clave) or ()
    salida: List[Any] = [efectivo]
    for v in otros:
        if v not in salida:
            salida.append(v)
    return tuple(salida)


@dataclass(frozen=True)
class Medida:
    barrido: Barrido
    valores: Tuple[Any, ...]
    resultado: Any                    # ResultadoDeBarrido
    leido: bool

    def bloqueo(self, valor: Any, id_punto: str) -> str:
        """El primer bloqueo del punto en la corrida de `valor`, abreviado."""
        corrida = next(c for c in self.resultado.corridas
                       if repr(c.valor) == repr(valor))
        p = next(x for x in corrida.informe_json["puntos"]
                 if x["id"] == id_punto)
        for b in p.get("bloqueos") or []:
            if b.get("tipo") == "DiferidoPorAlcance":
                continue
            que = b.get("criterio") or b.get("campo") or ""
            return (f"{b.get('tipo')}: {b.get('etapa')}"
                    + (f" ({que})" if que else ""))
        return ""

    @property
    def filas_por_valor(self) -> Dict[Any, Dict[str, Any]]:
        salida: Dict[Any, Dict[str, Any]] = {}
        for f in self.resultado.filas:
            salida.setdefault(repr(f.valor), {})[f.id_punto] = f
        return salida

    @property
    def primero_es_el_del_juego(self) -> bool:
        return self.valores[0] == _efectivo(self.barrido.clave)

    def movimientos(self) -> Dict[str, List[str]]:
        """
        «diseño», «veredictos» y «HW», con su detalle por (valor, punto),
        contra el primer valor. Si el primero NO es el del juego (un
        opcional sin valor), el diseño se compara ademas con la referencia
        --- el juego sin barrer --- para TODOS los valores.
        """
        filas = self.filas_por_valor
        primero = filas[repr(self.valores[0])]
        diseno, veredictos, hw = [], [], []
        if not self.primero_es_el_del_juego:
            ref = referencia(self.barrido.base)
            for v in self.valores:
                for id_punto, f in filas[repr(v)].items():
                    if _diseno(f) != ref[id_punto]:
                        diseno.append(f"{id_punto} con {_valor(v)}: "
                                      f"{ref[id_punto]} (juego) → {_diseno(f)}")
        for v in self.valores[1:]:
            for id_punto, f in filas[repr(v)].items():
                a = primero[id_punto]
                if self.primero_es_el_del_juego and \
                        (a.dimensionado, a.material, a.seccion) != \
                        (f.dimensionado, f.material, f.seccion):
                    diseno.append(f"{id_punto} con {_valor(v)}: "
                                  f"{_diseno(a)} → {_diseno(f)}")
                if f.verificaciones_que_cambian:
                    veredictos.append(f"{id_punto} con {_valor(v)}: "
                                      f"{len(f.verificaciones_que_cambian)}")
                if a.dimensionado and f.dimensionado and \
                        abs(a.HW_gobernante_m - f.HW_gobernante_m) > \
                        TOL_HW_SENSIBILIDAD_M:
                    hw.append(f"{id_punto} con {_valor(v)}: "
                              f"{a.HW_gobernante_m:.4f} → "
                              f"{f.HW_gobernante_m:.4f} m")
        return {"diseno": diseno, "veredictos": veredictos, "hw": hw}

    @property
    def efecto(self) -> str:
        if not self.leido:
            return "NO LO LEE LA CORRIDA"
        m = self.movimientos()
        if m["diseno"]:
            return "MUEVE EL DISEÑO"
        if m["veredictos"]:
            return "MUEVE VEREDICTOS"
        if m["hw"]:
            return "MUEVE EL HW"
        return "LEÍDO, SIN EFECTO MEDIBLE"


def _valor(v: Any) -> str:
    if isinstance(v, dict):
        return ("sección estrecha" if v == SECCION_ESTRECHA else
                "sección ancha" if v == SECCION_ANCHA else "sección de archivo")
    return repr(v)


def _diseno(f: Any) -> str:
    return f"{f.material}, {f.seccion}" if f.dimensionado else "no dimensiona"


def medir(b: Barrido) -> Medida:
    """El barrido `b` sobre su base, con el estado del proceso aislado."""
    texto_base, cambios = BASES[b.base]
    juego = V.aplicar(V.juego_completo(), cambios)
    valores = valores_de(b)
    previas = ca.valores_dinamicos()
    sitio_previo = ds.datos_dinamicos()
    for clave in previas:
        ca.quitar_valor_dinamico(clave)
    ds.limpiar_datos_dinamicos()
    vaciados = contextlib.ExitStack()
    try:
        with tempfile.TemporaryDirectory(prefix="t11_sens_") as tmp:
            e = V.materializar(juego, Path(tmp))
            # --- VE-3.9 --- Las claves que la base deja SIN VALOR (archivo
            # incluido): `V.correr` las vacia, y el barrido tiene que hacer
            # lo mismo o la base no es la que dice (la de
            # `juego_cabezal_de_la_regla` dimensionaba la zapata).
            for clave in e.sin_valor:
                vaciados.enter_context(sin_valor(clave))
            servicio.cargar_datos_sitio(e.sitio)
            externos = servicio.cargar_datos_externos(e.externos, {})
            hidro = servicio.cargar_hidrologia(e.cuencas, e.estacion)
            base = {k: v for k, v in e.declaraciones.items() if k != b.clave}
            resultado = barrido.barrer(
                e.csv, externos, V.ALCANCE, b.clave, valores, nota=NOTA,
                declaraciones_base=base, hidrologia=hidro,
                volcar=cli.informe_json)
    finally:
        vaciados.close()
        for clave in ca.valores_dinamicos():
            ca.quitar_valor_dinamico(clave)
        for clave, valor in previas.items():
            ca.establecer_valor_dinamico(clave, valor)
        ds.limpiar_datos_dinamicos()
        for clave, d in sitio_previo.items():
            ds.establecer_dato_dinamico(clave, d.dato.valor, d.dato.trazabilidad,
                                        d.fecha, origen=d.origen)
    leido = any(b.clave in {u["clave"] for u in
                            c.informe_json["criterios"]["usados"]}
                for c in resultado.corridas)
    return Medida(b, valores, resultado, leido)


# LOS BARRIDOS SE REPARTEN EN PROCESOS (ficha SUITE-01 de
# `docs/decisiones_diferidas.md`; el reparto y su numero de trabajadores
# viven en `tests/apoyo/procesos.py`). Cada barrido es independiente: parte
# del estado vacio de declaraciones, usa su propio directorio temporal y
# repone el estado al salir (`medir`), de modo que correrlos en procesos
# aparte no cambia ninguna medida y el anexo sale identico byte a byte. En
# serie, el fixture `medidas` de `tests/test_t11_sensibilidad.py` fijaba la
# pared de la suite completa (6180 s de 6879 s).


def _medir_por_indice(indice: int) -> Medida:
    """El barrido `BARRIDOS[indice]`, en el proceso trabajador que le toque."""
    return medir(BARRIDOS[indice])


def medir_todos() -> Tuple[Medida, ...]:
    """
    Todos los barridos, EN EL ORDEN DE `BARRIDOS`, repartidos en procesos
    (`procesos.repartir`); con un solo trabajador, en serie y en este
    proceso. El proceso que llama no cambia de estado.
    """
    return procesos.repartir(_medir_por_indice, range(len(BARRIDOS)))


_REFERENCIAS: Dict[str, Dict[str, str]] = {}


def referencia(base: str) -> Dict[str, str]:
    """El diseño de cada punto en la base SIN barrer nada (para opcionales)."""
    if base not in _REFERENCIAS:
        informe = V.correr_juego(V.aplicar(V.juego_completo(), BASES[base][1]))
        _REFERENCIAS[base] = {
            p.punto.id: (f"{p.resultado.material.nombre}, "
                         f"{p.resultado.seccion.etiqueta()}"
                         if p.dimensionado and p.resultado is not None
                         else "no dimensiona")
            for p in informe.puntos}
    return _REFERENCIAS[base]


# El resultado del cabezal de la regla que PRECISIONES_T-11 pide presentar
# «con la sensibilidad»: las filas E3 estatica y E1 sismica del marco LRFD,
# frente a los dos [A] de los que T-7b dijo que dependen.
FILAS_DEL_CABEZAL = ("E1-LRFD.sis.e", "E1-LRFD.sis.s", "E3-LRFD.est.e",
                     "E3-LRFD.est.s")
CLAVES_DEL_CABEZAL_DE_LA_REGLA = ("fila_phi_estabilidad_cabezal",
                                  "factores_inclinacion_carga_portante")


def estados_del_cabezal(m: Medida) -> Dict[Tuple[str, str], Tuple[str, ...]]:
    """(punto, fila) -> el estado de la fila con cada valor, en su orden."""
    salida: Dict[Tuple[str, str], List[str]] = {}
    for c in m.resultado.corridas:
        for p in c.informe_json["puntos"]:
            v = {x["codigo"]: x["estado"] for x in p.get("verificaciones") or []}
            for fila in FILAS_DEL_CABEZAL:
                salida.setdefault((p["id"], fila), []).append(v.get(fila, "—"))
    return {k: tuple(v) for k, v in salida.items()}


# H3 de la auditoria del cierre de VE-7: las cifras de C-01 que la prosa de
# §3.1 cita (el ancho de la zapata de la regla y E3 estatica de ENTRADA con
# las dos filas de phi) se LEEN del volcado de la corrida, no se escriben a
# mano. Escritas como literal, `test_el_anexo_de_sensibilidad_esta_sincronizado`
# regeneraba desde el mismo literal y no veia que el calculo hubiera cambiado.
PUNTO_DE_LA_PROSA_DEL_CABEZAL = "C-01"
FILA_DE_LA_PROSA_DEL_CABEZAL = "E3-LRFD.est.e"


def cifras_de_la_prosa_del_cabezal(m: Medida) -> Dict[str, float]:
    """
    Del barrido de `fila_phi_estabilidad_cabezal` (base
    `juego_cabezal_de_la_regla`): el ancho B de la zapata de ENTRADA de C-01
    con el primer valor, y E3 estatica de entrada --la demanda y la
    resistencia con el primer valor (fila de muros), la resistencia con el
    segundo (fila de zapatas)--. Una cifra que falte detiene la generacion:
    la prosa no se imprime sin el numero que la sostiene.
    """
    corridas = m.resultado.corridas
    if len(corridas) < 2:
        raise ValueError("la prosa del cabezal pide dos corridas del barrido "
                         f"de {m.barrido.clave!r}; hay {len(corridas)}")

    def _punto(c):
        return next(x for x in c.informe_json["puntos"]
                    if x["id"] == PUNTO_DE_LA_PROSA_DEL_CABEZAL)

    def _fila(c):
        return next(v for v in _punto(c).get("verificaciones") or []
                    if v["codigo"] == FILA_DE_LA_PROSA_DEL_CABEZAL)

    entrada = next(g for g in _punto(corridas[0])["cabezal"]["cabezales"]
                   if g["extremo"] == "entrada")
    primera, segunda = _fila(corridas[0]), _fila(corridas[1])
    cifras = {"B_m": entrada["B_m"],
              "demanda_kn_m": primera["valor_obtenido"],
              "resistencia_primera_kn_m": primera["valor_admisible"],
              "resistencia_segunda_kn_m": segunda["valor_admisible"]}
    faltan = [k for k, v in cifras.items() if v is None]
    if faltan:
        raise ValueError(f"faltan cifras de {PUNTO_DE_LA_PROSA_DEL_CABEZAL} "
                         f"para la prosa de §3.1: {faltan}")
    return cifras


# ---------------------------------------------------------------------------
# El documento
# ---------------------------------------------------------------------------

def _celda(texto: Any) -> str:
    return " ".join(str(texto).split()).replace("|", "\\|")


def _ventana(clave: str) -> str:
    s = ca.criterio(clave).sensibilidad
    if isinstance(s, dict):
        return "; ".join(f"{k} {a}–{b}" for k, (a, b) in s.items())
    if isinstance(s, tuple) and len(s) == 2 and all(
            isinstance(x, (int, float)) for x in s):
        return f"{s[0]}–{s[1]}"
    return " / ".join(str(x).split(" -- ")[0] for x in s)


def generar(medidas: Optional[Sequence[Medida]] = None) -> str:
    medidas = tuple(medidas) if medidas is not None else medir_todos()
    L: List[str] = []
    A = L.append
    A("# Sensibilidad de los criterios adoptados sobre el juego de prueba (T-11)")
    A("")
    A("> **DOCUMENTO GENERADO — no se edita a mano.** Lo escribe "
      "`python -m tests.apoyo.sensibilidad --escribir` y "
      "`tests/test_t11_sensibilidad.py` lo regenera y lo compara. Cada "
      "barrido es `src/barrido.py` (PF-3) sobre el juego de **DATOS DE "
      "PRUEBA, NO DEL PROYECTO** de la validación integral, a `--alcance "
      "expediente`. **Ningún valor de archivo cambia**: un barrido declara "
      "cada valor para su corrida y deja el proceso como estaba.")
    A("")
    A("## 1. Cómo leer este anexo")
    A("")
    A("- **La base de los barridos es el juego tal como está**, la variante "
      "que ejercita el empuje sísmico reducido "
      "(`docs/validacion_integral.md` §2.1), y **no la corrida titular** (§2, "
      "con la decisión de archivo del muro que no cede): con k_h = k_h0 la "
      "condición sísmica del cabezal no cumple en ningún cabezal del juego, "
      "y hace falta una base donde el cabezal cierre para medir los [A] del "
      "cabezal. Lo que la decisión de archivo hace se lee en su propio "
      "barrido (`factor_muro_eleccion`); el trasdós es drenado de archivo "
      "desde VE-3.16, y el otro lado se lee en el barrido de "
      "`drenaje_trasdos`.")
    A("- **Primer valor = el efectivo en el juego** (el que el juego declara "
      "o el de archivo): su corrida es la del juego, y cada otra se compara "
      "con ella por el comparador de E-B. Los demás valores son los extremos "
      "de la ventana del criterio (`Criterio.sensibilidad`), o sus otras "
      "opciones.")
    A("- **MUEVE EL DISEÑO**: algún punto cambia de material o de sección, o "
      "deja de dimensionar. **MUEVE VEREDICTOS**: cambia el veredicto de "
      "alguna verificación del conducto, del cabezal o de la Fase 10. **MUEVE "
      "EL HW**: sólo cambia la carga que gobierna, en más de "
      f"{TOL_HW_SENSIBILIDAD_M} m (media unidad de la cuarta cifra con que "
      "se imprime). **LEÍDO, SIN EFECTO MEDIBLE** quiere decir que la "
      "corrida lee el criterio y que no cambian ni el material, ni la "
      "sección, ni ningún veredicto, ni el HW que gobierna: **las demás "
      "magnitudes no se comparan** (la hoya de socavación, el espesor y la "
      "longitud de la protección, las longitudes, los márgenes, el armado), "
      "y pueden cambiar. **NO LO LEE LA CORRIDA**: la clave no está entre los "
      "criterios usados de ninguna corrida del barrido, y barrerla no mueve "
      "nada en ESTE juego (la razón, en la tabla).")
    A("- **La lista se deriva del censo**: se barre todo criterio con valor "
      "efectivo en el juego y ventana legible por máquina (una categoría "
      "cerrada o dos extremos numéricos), más los que necesitan valores "
      "propios. Los que no se barren están en §5, **por nombre y con su "
      "razón**. Un barrido mide UNA clave a la vez, sobre UN juego: no es el "
      "producto cartesiano ni dice nada de otro sitio.")
    A("")
    A("## 2. Resumen")
    A("")
    A("| Grupo | Criterio | Etiqueta | Ventana | Valores barridos | Base | "
      "Efecto | Detalle |")
    A("|---|---|---|---|---|---|---|---|")
    for m in medidas:
        c = ca.criterio(m.barrido.clave)
        mov = m.movimientos()
        if not m.leido:
            detalle = NO_LEIDO_PORQUE.get((m.barrido.clave, m.barrido.base),
                                          "SIN RAZÓN ESCRITA")
        else:
            partes = []
            if mov["diseno"]:
                partes.append("diseño: " + "; ".join(mov["diseno"]))
            if mov["veredictos"]:
                partes.append("veredictos que cambian: "
                              + "; ".join(mov["veredictos"]))
            if mov["hw"] and not mov["diseno"]:
                partes.append("HW: " + "; ".join(mov["hw"]))
            detalle = " · ".join(partes) or "—"
        A("| " + " | ".join(_celda(x) for x in (
            m.barrido.grupo, f"`{m.barrido.clave}`", f"[{c.etiqueta}]",
            _ventana(m.barrido.clave),
            ", ".join(_valor(v) for v in m.valores),
            m.barrido.base, m.efecto, detalle)) + " |")
    A("")
    A("## 3. Lo que el resumen dice, por clase")
    A("")
    for efecto in ("MUEVE EL DISEÑO", "MUEVE VEREDICTOS", "MUEVE EL HW",
                   "LEÍDO, SIN EFECTO MEDIBLE", "NO LO LEE LA CORRIDA"):
        claves = [f"`{m.barrido.clave}`" + ("" if m.barrido.base == "juego"
                                            else f" ({m.barrido.base})")
                  for m in medidas if m.efecto == efecto]
        A(f"- **{efecto}** ({len(claves)}): "
          + (", ".join(claves) if claves else "ninguno") + ".")
    A("")
    A("### 3.1 El cabezal de la regla: E3 estática y E1 sísmica del marco "
      "LRFD frente a sus dos [A]")
    A("")
    A("Con la zapata que propone la regla de T-7a, SIN dimensionar (base "
      "`juego_cabezal_de_la_regla`: desde VE-3.5 la zapata del juego crece "
      "hasta cumplir, y estas filas pasan con cualquier valor), estas cuatro "
      "filas no pasan en todos los puntos (desde VE-3.15, con la fila de phi "
      "de muros y el talon exacto, algunas pasan en algunos: la tabla lo "
      "dice punto a punto). Lo que cada uno de los dos [A] de los que "
      "dependen hace con ellas, medido (la primera fila de cada criterio es "
      "su valor de archivo):")
    A("")
    A("| Criterio | Valor | " + " | ".join(f"`{f}`" for f in FILAS_DEL_CABEZAL)
      + " |")
    A("|---|---|" + "---|" * len(FILAS_DEL_CABEZAL))
    for m in medidas:
        if m.barrido.clave not in CLAVES_DEL_CABEZAL_DE_LA_REGLA:
            continue
        estados = estados_del_cabezal(m)
        puntos = sorted({p for p, _f in estados})
        for i, valor in enumerate(m.valores):
            celdas = []
            for fila in FILAS_DEL_CABEZAL:
                pasan = [p for p in puntos if estados[(p, fila)][i] == "cumple"]
                celdas.append("pasa en " + ", ".join(pasan) if pasan
                              else "no pasa en ninguno")
            A("| " + " | ".join(_celda(x) for x in (
                f"`{m.barrido.clave}`", _valor(valor), *celdas)) + " |")
    A("")
    cif = cifras_de_la_prosa_del_cabezal(
        next(m for m in medidas
             if m.barrido.clave == "fila_phi_estabilidad_cabezal"))
    A("En los tubos circulares (A-01, A-02 y B-01) ninguno de los dos hace "
      "pasar E3 estática a la ENTRADA: ahí el deslizamiento lo resuelve la "
      "zapata más ancha —la que el dimensionamiento de VE-3.5 adopta, o la "
      "declarada de la variante `zapata_declarada_3m` de "
      "`docs/validacion_integral.md` §5—, no la lectura de un [A]. En C-01 "
      "(marco con pared de 0.30 m desde VE-7, ficha VE7B-11, que eleva 0.10 m "
      f"la coronación y ensancha la zapata de la regla a {cif['B_m']:.3f} m), "
      "E3 estática a la entrada sí pasa con la fila de φ de muros "
      f"({cif['demanda_kn_m']:.2f} ≤ {cif['resistencia_primera_kn_m']:.2f} "
      "kN/m) y vuelve a fallar al pasar a la fila de zapatas "
      f"({cif['resistencia_segunda_kn_m']:.2f} kN/m).")
    A("")
    vmax = [m for m in medidas if m.barrido.clave == "v_max_concreto_eleccion"]
    if vmax:
        A("### 3.2 `v_max_concreto_eleccion`: lo que el dueño decidió y de "
          "qué depende el resultado")
        A("")
        A("El criterio **se queda SIN valor por decisión del dueño "
          "(2026-11-13)**: es opcional y V3 aplica el máximo de 6.0 m/s de "
          "la Tabla Nº 10 del Manual para el concreto. Lo que el barrido "
          "mide con el extremo inferior de esa misma fila (3.0 m/s) es un "
          "**resultado de la tesis que no cambia el fixture**:")
        A("")
        for m in vmax:
            f = m.filas_por_valor[repr(3.0)]["A-01"]
            resultado = (_diseno(f) if f.dimensionado else
                         "no dimensiona (" + m.bloqueo(3.0, "A-01") + ")")
            A(f"- base `{m.barrido.base}` ({BASES[m.barrido.base][0]}): "
              f"A-01 con 3.0 m/s → {resultado}.")
        A("")
        A("Ese resultado depende de **otro [A]**: el TMC al que A-01 pasa "
          "está en un suelo que la misma corrida califica de agresivo para el "
          "acero galvanizado (sulfatos de 500 ppm frente a los 200 ppm de "
          "AASHTO LRFD 11.10.6.4.2a que `suelo_agresivo_acero_lrfd` aplica "
          "por analogía; para el concreto son «insignificantes» por la Tabla "
          "4.4 de E.060). Con `suelo_agresivo_lrfd_sobre_tmc` = 'aviso' (el "
          "de archivo) la TMC sigue candidata con aviso; con 'excluye', "
          "dentro de su ventana, sale, y A-01 se detiene en el siguiente "
          "candidato, el HDPE, por el dato del fabricante que falta.")
        A("")
    A("Lectura de ingeniería (no la escribe el programa): un criterio que "
      "MUEVE EL DISEÑO dentro de su ventana es una decisión que el "
      "proyectista tiene que poder defender con la cita de su ficha, porque "
      "otra lectura igual de admisible da otra obra; uno que NO LO LEE ESTA "
      "CORRIDA puede gobernar en otro punto u otro sitio (otro material "
      "candidato, otro TW): este anexo no lo absuelve.")
    A("")
    A("## 4. Detalle por criterio")
    A("")
    for m in medidas:
        A(f"### `{m.barrido.clave}`" + ("" if m.barrido.base == "juego"
                                       else f" — base `{m.barrido.base}`"))
        A("")
        A(f"{m.barrido.por_que}. Base: {BASES[m.barrido.base][0]}. "
          f"Efecto: **{m.efecto}**.")
        A("")
        if not m.primero_es_el_del_juego:
            ref = referencia(m.barrido.base)
            A("El primer valor NO es el del juego (el juego no lo declara: "
              "rige " + ("la regla de su ficha" if ca.criterio(
                  m.barrido.clave).valor is None else "el valor de archivo")
              + "). Referencia, el juego sin barrer: "
              + "; ".join(f"{i} {s}" for i, s in ref.items()) + ".")
            A("")
        A("| Valor | Punto | Material y sección | HW (m) | Control | "
          "Verificaciones que cambian frente al primer valor | Incumplidas o "
          "bloqueo si no dimensiona | Comparable |")
        A("|---|---|---|---|---|---|---|---|")
        for f in m.resultado.filas:
            if f.dimensionado:
                cambian = ", ".join(f.verificaciones_que_cambian) or "ninguna"
            else:
                cambian = (f"(el punto no dimensiona: "
                           f"{len(f.verificaciones_que_cambian)} cambian o "
                           "desaparecen)" if f.verificaciones_que_cambian
                           else "ninguna")
            incumplidas = ", ".join(f.incumplidas_en_la_progresion) or (
                m.bloqueo(f.valor, f.id_punto) if not f.dimensionado else "")
            A("| " + " | ".join(_celda(x) for x in (
                _valor(f.valor), f.id_punto,
                _diseno(f),
                "—" if f.HW_gobernante_m is None else f"{f.HW_gobernante_m:.3f}",
                f.control_gobernante or "—", cambian, incumplidas or "—",
                "sí" if f.comparable else f"NO: {f.motivo}")) + " |")
        A("")
    L += _seccion_no_barribles()
    return "\n".join(L) + "\n"


def _seccion_no_barribles() -> List[str]:
    L = ["## 5. Los criterios que no se barren, por nombre", "",
         f"{len(BARRIDOS)} barridos sobre {len({b.clave for b in BARRIDOS})} "
         f"criterios; estos {len(NO_BARRIBLES)} no se barren, y la razón:", "",
         "| Criterio | Etiqueta | Por qué no se barre |", "|---|---|---|"]
    for clave, razon in NO_BARRIBLES.items():
        L.append("| " + " | ".join(_celda(x) for x in (
            f"`{clave}`", f"[{ca.criterio(clave).etiqueta}]", razon)) + " |")
    L.append("")
    return L


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    texto = generar()
    if "--escribir" in args:
        DOCUMENTO.write_text(texto, encoding="utf-8")
        print(f"escrito {DOCUMENTO}")
    else:
        sys.stdout.write(texto)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
