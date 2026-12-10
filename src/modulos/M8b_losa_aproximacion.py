"""
M8b_losa_aproximacion
=====================
--- losas de aproximacion (auditoria del 2026-12-06, decision 3) --- Lo que
la losa portante exige y hasta aqui el programa solo avisaba: con
'losa_portante_del_punto' la obra declara que la losa superior del marco
soporta directamente el pavimento y que lleva losas de aproximacion
(condiciones (a) y (b) de la excepcion de V4, `M5.excepcion_losa_portante`).
Este modulo las DIMENSIONA (Fase 8, a expediente):

  1. la LOSA DE APROXIMACION de cada lado (la misma a los dos): una franja
     simplemente apoyada entre la cabeza de la pared exterior del marco y el
     relleno (C3.11.6.5; 4.6.2.1.6), con el HL-93 completo -- camion o
     tandem con su IM (3.6.2.1, Tabla 3.6.2.1-1) mas la carga de carril
     (3.6.1.2.4) -- repartido en la franja de las losas (4.6.2.3), y la
     franja del borde (4.6.2.1.4b), que lleva una linea de ruedas en su
     ancho; se arma con la mayor de las dos demandas por metro
     (`M9.diseno_flexion_corte`, A1 a A6) y se adopta el primer espesor de
     'espesor_losa_aproximacion' [A] con el que cumple; el cortante se toma
     en la cara del apoyo (5.7.3.2) y lo decide 'cortante_losa_aproximacion'
     [A]: con «verificar_5_7» (auditoria del 09/12, M-10) la franja interior
     cierra 5.7 sin estribos y los dos bordes llevan la VIGA DE BORDE de
     9.7.1.4, la franja de 4.6.2.1.4b con el canto de la losa y estribos
     cerrados; con «satisfactorio_por_momento» se toma el permiso de 5.12.2.1
     y A2 informa sin decidir; el fondo lleva la
     distribucion de 9.7.3.2 y la cara superior el minimo de 5.10.6; los dos
     apoyos se reportan (reaccion sobre la pared y presion en el relleno) y
     el quiebre angular del asentamiento del relleno se verifica contra los
     0.004 rad de C10.5.2.2.1;
  2. la VIGA DE BORDE de la losa superior del marco en los dos extremos del
     barril, que C12.11.2.1 pide solo con menos de 2.0 ft de relleno
     («edge beams shall be provided as specified in Article 4.6.2.1.4»): la
     franja del borde de 4.6.2.1.4b sobre la franja de 4.6.2.10, con el
     canto de la losa, que lleva una linea de ruedas con el IM y el m de la
     losa superior (los del portico bajo la losa portante), cada rueda
     repartida paralela al vano en E_span = L_T + LLDF H (4.6.2.10.2-2, como
     el portico); el cortante es el de 5.7 (5.12.7.3 bajo 2.0 ft); el momento
     positivo con apoyos simples y el negativo con apoyos empotrados, las
     dos cotas de la losa monolitica con las paredes (4.6.2.1.6), del lado
     seguro.

LECTURAS DEL PROYECTO, declaradas en los pasos:
  * la losa de aproximacion se apoya sobre la cabeza de la pared exterior
    del marco y queda bajo el paquete que sobra hasta la rasante (su peso es
    DW, con el gamma maximo de la superficie de rodadura);
  * sin bordillo ni barrera, la distancia del borde a la cara de la barrera
    de 4.6.2.1.4b es cero y el ancho de calzada de 3.6.1.1.1 es la
    plataforma;
  * el borde lleva el m de un carril (1.20) sobre su linea de ruedas; la
    franja interior de 4.6.2.3 no, porque ya lo incluye (C4.6.2.3);
  * la viga de borde es la franja de la losa superior con su canto (la
    «notional edge beam» de 4.6.2.1.4a): no engruesa la losa ni reduce el
    vano, y su acero reemplaza al del portico en esa franja.

LIMITES DECLARADOS: la accion en dos direcciones de 5.12.8.6 bajo la rueda
no se verifica (como en el portico); los estribos de la viga de borde DEL
MARCO no se diseñan (si A2 no cierra, un aviso pide engrosar o armarlos); la
carga de carril se suma aunque 3.6.1.3.3 deja solo los ejes con menos de 15
ft de luz (lado seguro); el esviaje de
la losa de aproximacion y del extremo del
barril no se cuenta; las juntas de dilatacion del barril (la segunda vineta
de C12.11.2.1) no se diseñan porque la obra no las declara; la reaccion de
la losa de aproximacion no se suma al portico (baja por la pared, en
compresion); el apoyo en el relleno se juzga por el quiebre angular, con el
asentamiento [A], y no por capacidad portante, que el estudio de suelos no
da para el relleno de la plataforma.
"""

from __future__ import annotations

import math
from dataclasses import replace
from typing import List, Optional, Sequence, Tuple

from src import constantes_normativas as _CN
from src import criterios_adoptados as ca
from src.modelos import (
    CIFRAS_MAGNITUD,
    CLASE_EXPOSICION_1,
    CondicionAnalisis,
    DatoInvalidoError,
    DisenoBordeDeLosa,
    DisenoLosaAproximacion,
    DisenoLosaPortante,
    DisenoVigaBorde,
    FilaDeArmado,
    Magnitud,
    MetodoNoEvaluableError,
    SolicitacionDeArmado,
    TipoDeVeredicto,
    Umbral,
    Veredicto,
    Verificacion,
    paso,
)
from src.constantes_fisicas import KPA_POR_MPA
from src.dominios import MILIMETROS_POR_METRO
from src.tolerancias import (DECIMALES_SERIE_DE_ESPESORES,
                             DIVISIONES_CARGA_MOVIL,
                             DIVISIONES_HUELLA_DE_RUEDA, TOL_UMBRAL_NORMATIVO)

CRITERIO_LONGITUD = "longitud_losa_aproximacion_m"
CRITERIO_ESPESOR = "espesor_losa_aproximacion"
CRITERIO_APOYO = "apoyo_losa_aproximacion_m"
CRITERIO_ASENTAMIENTO = "asentamiento_relleno_losa_aproximacion_m"
CRITERIO_CORTANTE = "cortante_losa_aproximacion"
CORTANTE_POR_MOMENTO = "satisfactorio_por_momento"
CORTANTE_5_7 = "verificar_5_7"
LECTURAS_DEL_CORTANTE = (CORTANTE_POR_MOMENTO, CORTANTE_5_7)
CRITERIOS_LOSA_APROXIMACION = (CRITERIO_LONGITUD, CRITERIO_ESPESOR,
                               CRITERIO_APOYO, CRITERIO_ASENTAMIENTO,
                               CRITERIO_CORTANTE)

ELEMENTO_LOSA_APROXIMACION = "losa de aproximacion"
ELEMENTO_VIGA_BORDE = "viga de borde"
SECCION_LOSA_APROXIMACION = "losa_aproximacion.centro"
SECCION_LOSA_APROXIMACION_BORDE = "losa_aproximacion.borde"
SECCION_VIGA_BORDE_CENTRO = "viga_borde.centro"
SECCION_VIGA_BORDE_APOYO = "viga_borde.apoyo"
CARA_INFERIOR = "inferior"
CARA_INTERIOR = "interior"
CARA_EXTERIOR = "exterior"
REGIMEN_LOSA = "losa de aproximacion (franja simplemente apoyada, 4.6.2.3)"
REGIMEN_VIGA = "viga de borde del marco (4.6.2.1.4b, C12.11.2.1)"

CODIGO_PASO_LOSA_CARGAS = "F8.LA_CARGAS"
CODIGO_PASO_LOSA_REPARTO = "F8.LA_REPARTO"
CODIGO_PASO_LOSA_APOYOS = "F8.LA_APOYOS"
CODIGO_PASO_LOSA_CORTANTE = "F8.LA_CORTANTE"
CODIGO_QUIEBRE = "F8.LA_QUIEBRE"
CODIGO_PASO_VIGA_BORDE = "F8.VB_CARGAS"

NUMERAL_BORDE_DE_LOSA = "AASHTO LRFD 9.7.1.4, 4.6.2.1.4b y 5.7"
NUMERAL_FLEXION_DEL_BORDE = "AASHTO LRFD 9.7.1.4, 4.6.2.1.4b y 5.6.3.2"
COMBINACION_LOSA = "Resistencia I: DC, DW y LL+IM con la carga de carril"
COMBINACION_VIGA = "Resistencia I: DC, DW y una linea de ruedas con IM y m"

ETAPA_LOSA_PORTANTE = ("losas de aproximacion y vigas de borde de la losa "
                       "portante (AASHTO LRFD 4.6.2.3, 4.6.2.1.4 y "
                       "C12.11.2.1)")


def _finito(x) -> bool:
    return (isinstance(x, (int, float)) and not isinstance(x, bool)
            and math.isfinite(x))


# ---------------------------------------------------------------------------
# La carga movil sobre una viga de un tramo (lineas de influencia)
# ---------------------------------------------------------------------------

def _posiciones(ejes: Sequence[Tuple[float, float]], L: float):
    """
    Las posiciones del grupo de cargas que se prueban: la primera carga
    recorre de -largo del grupo a L en `DIVISIONES_CARGA_MOVIL` pasos, mas
    las posiciones exactas en que una carga cae en cada extremo.
    """
    largo = max(a for _P, a in ejes)
    paso_x = (L + largo) / DIVISIONES_CARGA_MOVIL
    s = [-largo + k * paso_x for k in range(DIVISIONES_CARGA_MOVIL + 1)]
    s += [-a for _P, a in ejes] + [L - a for _P, a in ejes]
    return s


def _en_el_tramo(ejes, s: float, L: float):
    """(P, x) de las cargas del grupo en s que caen sobre [0, L]."""
    return [(P, s + a) for P, a in ejes
            if -TOL_UMBRAL_NORMATIVO <= s + a <= L + TOL_UMBRAL_NORMATIVO]


def momento_maximo_simple(ejes: Sequence[Tuple[float, float]],
                          L: float) -> float:
    """
    El mayor momento positivo de una viga simplemente apoyada de luz L bajo
    un grupo de cargas puntuales (P, a): P en kN y a la posicion relativa a
    la primera, m. El maximo se da bajo una carga, y se busca bajo cada una
    en cada posicion del grupo (`_posiciones`) y en la exacta del teorema de
    Barre (la seccion central biseca la distancia entre la carga y la
    resultante de las que estan sobre el tramo):

        M(x_k) = R_A x_k - Σ_{x_i < x_k} P_i (x_k - x_i),
        R_A = Σ P_i (L - x_i) / L
    """
    if not (_finito(L) and L > 0):
        raise DatoInvalidoError("luz", valor=L,
                                motivo="la luz de la viga es positiva")
    candidatas = list(_posiciones(ejes, L))
    P_tot = sum(P for P, _a in ejes)
    a_res = sum(P * a for P, a in ejes) / P_tot
    for _Pk, ak in ejes:
        # Barre con todas las cargas sobre el tramo y con la sola k.
        candidatas.append(L / 2 - (ak + a_res) / 2)
        candidatas.append(L / 2 - ak)
    mejor = 0.0
    for s in candidatas:
        cargas = _en_el_tramo(ejes, s, L)
        if not cargas:
            continue
        R_A = sum(P * (L - x) for P, x in cargas) / L
        for _Pk, xk in cargas:
            M = R_A * xk - sum(P * (xk - x) for P, x in cargas if x < xk)
            mejor = max(mejor, M)
    return mejor


def momento_maximo_empotrado(ejes: Sequence[Tuple[float, float]],
                             L: float) -> float:
    """
    El mayor momento negativo (en valor absoluto) en el extremo de una viga
    biempotrada de luz L bajo el grupo de cargas (P, a), recorriendo sus
    posiciones (`_posiciones`):

        M_A = Σ P_i a_i b_i^2 / L^2,   a_i = x_i,  b_i = L - x_i

    Con una carga el maximo es 4 P L / 27, con la carga a L/3.
    """
    if not (_finito(L) and L > 0):
        raise DatoInvalidoError("luz", valor=L,
                                motivo="la luz de la viga es positiva")
    mejor = 0.0
    for s in _posiciones(ejes, L):
        M = sum(P * x * (L - x) ** 2 for P, x in _en_el_tramo(ejes, s, L))
        mejor = max(mejor, M / L ** 2)
    return mejor


def cortante_maximo_simple(ejes: Sequence[Tuple[float, float]], L: float,
                           x_c: float = 0.0) -> float:
    """
    El mayor cortante en la seccion x_c (m desde el apoyo izquierdo) de una
    viga simplemente apoyada de luz L bajo el grupo (P, a): una carga justo a
    la derecha de la seccion y las demas detras (en los dos sentidos del
    grupo):

        V(x_c) = R_A - Σ_{x_i < x_c} P_i
    """
    if not (_finito(L) and L > 0 and 0 <= x_c < L):
        raise DatoInvalidoError("luz", valor=L,
                                motivo="la luz es positiva y la seccion "
                                       "queda dentro del tramo")
    largo = max(a for _P, a in ejes)
    mejor = 0.0
    for grupo in (list(ejes), [(P, largo - a) for P, a in ejes]):
        for _Pk, ak in grupo:
            cargas = _en_el_tramo(grupo, x_c - ak, L)
            R_A = sum(P * (L - x) for P, x in cargas) / L
            V = R_A - sum(P for P, x in cargas
                          if x < x_c - TOL_UMBRAL_NORMATIVO)
            mejor = max(mejor, V)
    return mejor


# ---------------------------------------------------------------------------
# Los vehiculos del HL-93 y las franjas
# ---------------------------------------------------------------------------

def ejes_camion() -> Tuple[Tuple[float, float], ...]:
    """Los dos ejes de 32.0 kip del camion a 14.0 ft (MP 2.4.3.2.2.2), kN y m.
    El de 8.0 kip queda a 14.0 ft del siguiente y no entra con ellos en una
    losa de hasta 8.5 m (`exigir_luz_del_hl93`)."""
    return ((_CN.EJE_CAMION_HL93_KN, 0.0),
            (_CN.EJE_CAMION_HL93_KN, _CN.SEPARACION_EJES_CAMION_MIN_M))


def ejes_tandem() -> Tuple[Tuple[float, float], ...]:
    """Los dos ejes de 25.0 kip del tandem a 4.0 ft (MP 2.4.3.2.2.3)."""
    return ((_CN.EJE_TANDEM_HL93_KN, 0.0),
            (_CN.EJE_TANDEM_HL93_KN, _CN.SEPARACION_EJES_TANDEM_M))


def ruedas(ejes) -> Tuple[Tuple[float, float], ...]:
    """La linea de ruedas de un grupo de ejes: la mitad de cada eje."""
    return tuple((P / 2, a) for P, a in ejes)


def huella(ejes, largo_m: float,
           divisiones: int = DIVISIONES_HUELLA_DE_RUEDA
           ) -> Tuple[Tuple[float, float], ...]:
    """
    Cada carga (P, a) del grupo repartida uniforme en `largo_m` centrado en
    a, como `divisiones` cargas P/divisiones en el centro de cada tramo
    (`DIVISIONES_HUELLA_DE_RUEDA`); las posiciones se corren para que la
    primera quede en 0. Es la rueda de 4.6.2.10.2 repartida paralela al vano
    en E_span (Eq. 4.6.2.10.2-2).
    """
    if not (_finito(largo_m) and largo_m > 0):
        raise DatoInvalidoError("largo de la huella", valor=largo_m,
                                motivo="numero positivo, en m")
    paso_h = largo_m / divisiones
    cargas = [(P / divisiones, a - largo_m / 2 + (k + 0.5) * paso_h)  # literal-ok: centro del tramo k
              for P, a in ejes for k in range(divisiones)]
    a_min = min(a for _P, a in cargas)
    return tuple(sorted(((P, a - a_min) for P, a in cargas),
                        key=lambda c: c[1]))


def exigir_luz_del_hl93(L: float, id_punto: Optional[str] = None) -> None:
    """Con mas de dos veces 14.0 ft de luz entra el tercer eje del camion
    (8.0 kip), que `ejes_camion` no lleva: el programa se detiene."""
    if L > 2 * _CN.SEPARACION_EJES_CAMION_MIN_M:
        raise MetodoNoEvaluableError(
            "losa de aproximacion", id_punto=id_punto,
            procedimiento="el camion HL-93 con sus tres ejes",
            motivo=f"la luz {L:.2f} m deja entrar el eje delantero del "
                   "camion, que el modulo no lleva",
            rotulo="método no evaluable (AASHTO LRFD 3.6.1.2.2)")


def franja_de_losas(*, luz_m: float, ancho_m: float) -> dict:
    """
    El ancho equivalente de las losas de un tramo (AASHTO LRFD 4.6.2.3), m:

        un carril:   E1 = 10.0 + 5.0 √(L1 W1)             (in, ft)
        varios:      E2 = 84.0 + 1.44 √(L1 W1) <= 12.0 W/N_L

    con L1 = min(L, 60 ft), W1 = min(W, 30 ft) con un carril y min(W, 60 ft)
    con varios, y N_L la parte entera de W/12 ft (3.6.1.1.1). Gobierna la
    menor (mas carga por metro). En SI con L1 y W1 en m (constantes
    FRANJA_LOSA_*).
    """
    L1 = min(luz_m, _CN.FRANJA_LOSA_L1_MAX_M)
    W1_uno = min(ancho_m, _CN.FRANJA_LOSA_W1_MAX_UN_CARRIL_M)
    W1_varios = min(ancho_m, _CN.FRANJA_LOSA_W1_MAX_VARIOS_M)
    n_carriles = int(ancho_m / _CN.ANCHO_CARRIL_DISENO_M
                     + TOL_UMBRAL_NORMATIVO)
    E1 = (_CN.FRANJA_LOSA_UN_CARRIL_BASE_M
          + _CN.FRANJA_LOSA_UN_CARRIL_COEF_SI * math.sqrt(L1 * W1_uno))
    E2 = None
    if n_carriles > 1:
        E2 = min(_CN.FRANJA_LOSA_VARIOS_BASE_M
                 + _CN.FRANJA_LOSA_VARIOS_COEF_SI * math.sqrt(L1 * W1_varios),
                 _CN.FRANJA_LOSA_TOPE_SI * ancho_m / n_carriles)
    E = E1 if E2 is None else min(E1, E2)
    return {"E": E, "E1": E1, "E2": E2, "N_L": n_carriles, "L1": L1,
            "W1_uno": W1_uno, "W1_varios": W1_varios}


def franja_del_borde(E: float) -> float:
    """
    El ancho de la franja del borde longitudinal (AASHTO LRFD 4.6.2.1.4b),
    m, con la distancia del borde a la barrera nula (sin barrera):

        b_e = min(12.0 in + E/4, E/2, 72.0 in)
    """
    return min(_CN.FRANJA_BORDE_SUMANDO_M
               + _CN.FRANJA_BORDE_FRACCION_DE_LA_FRANJA * E,
               _CN.FRANJA_BORDE_TOPE_FRACCION_DE_LA_FRANJA * E,
               _CN.FRANJA_BORDE_TOPE_M)


def franja_del_marco(luz_libre_m: float) -> float:
    """La franja de la losa superior del marco con menos de 2.0 ft (Eq.
    4.6.2.10.2-1): E = 96 + 1.44 S (in, S en ft), en m."""
    return (_CN.FRANJA_CAJON_BASE_M
            + _CN.FRANJA_CAJON_PENDIENTE_SI * luz_libre_m)


# ---------------------------------------------------------------------------
# Criterios
# ---------------------------------------------------------------------------

def espesores_a_probar(tope_m: Optional[float] = None) -> Tuple[float, ...]:
    """
    Los espesores de 'espesor_losa_aproximacion' [A], del minimo al maximo
    con su paso (aritmetica en pasos enteros), y no mayores que `tope_m` (el
    relleno hasta la rasante). Campos ausentes, no positivos o un minimo
    mayor que el maximo: `DatoInvalidoError` con la clave del criterio.
    """
    regla = ca.valor(CRITERIO_ESPESOR)
    if not isinstance(regla, dict):
        raise DatoInvalidoError(CRITERIO_ESPESOR, valor=regla,
                                motivo="se espera el dict con 'minimo_m', "
                                       "'maximo_m' y 'paso_m'")
    campos = {}
    for k in ("minimo_m", "maximo_m", "paso_m"):
        v = regla.get(k)
        if not (_finito(v) and v > 0):
            raise DatoInvalidoError(CRITERIO_ESPESOR, valor=regla,
                                    motivo=f"'{k}' es un numero positivo")
        campos[k] = float(v)
    if campos["minimo_m"] > campos["maximo_m"] + TOL_UMBRAL_NORMATIVO:
        raise DatoInvalidoError(CRITERIO_ESPESOR, valor=regla,
                                motivo="el minimo no puede pasar el maximo")
    n = int((campos["maximo_m"] - campos["minimo_m"]) / campos["paso_m"]
            + TOL_UMBRAL_NORMATIVO)
    serie = tuple(round(campos["minimo_m"] + k * campos["paso_m"],
                        DECIMALES_SERIE_DE_ESPESORES)
                  for k in range(n + 1))
    if tope_m is not None:
        serie = tuple(t for t in serie if t <= tope_m + TOL_UMBRAL_NORMATIVO)
    return serie


def lectura_del_cortante(id_punto: Optional[str] = None) -> str:
    """'cortante_losa_aproximacion' [A]: si A2 decide el espesor
    (`CORTANTE_5_7`) o, con el permiso de 5.12.2.1, solo informa."""
    v = ca.valor(CRITERIO_CORTANTE)
    if v not in LECTURAS_DEL_CORTANTE:
        raise DatoInvalidoError(CRITERIO_CORTANTE, valor=v, id_punto=id_punto,
                                motivo=f"una de {LECTURAS_DEL_CORTANTE}")
    return v


def _es_a2(v) -> bool:
    return (v.codigo or "").startswith("A2.")


def _positivo(clave: str) -> float:
    v = ca.valor(clave)
    if not (_finito(v) and v > 0):
        raise DatoInvalidoError(clave, valor=v,
                                motivo="numero positivo, en m")
    return float(v)


# ---------------------------------------------------------------------------
# La losa de aproximacion
# ---------------------------------------------------------------------------

def _factores() -> dict:
    """Los gamma de Resistencia I y el eta, los del portico del marco (DC y
    LL), mas el DW de la superficie de rodadura (Tabla 2.4.5.3.1-2)."""
    from src.modulos import M8_estructural as M8
    eta = M8._eta()
    return {
        "DC": _CN.TABLA_GAMMA_P_FILAS["DC_componentes_y_auxiliares"]["max"],
        "DW": _CN.TABLA_GAMMA_P_FILAS[
            "DW_superficie_de_rodadura_y_accesorios"]["max"],
        "LL": M8._gamma_ll(), "eta": eta}


def _gammas_de_peso() -> Tuple[float, float]:
    """(gamma del concreto, gamma del paquete), kN/m3: el del concreto del
    cabezal y el del paquete del pavimento de la Fase 8."""
    from src.modulos import M8_estructural as M8
    from src.modulos.M9_cabezal._criterios import CRITERIO_GAMMA_CONCRETO
    gamma_c = ca.valor(CRITERIO_GAMMA_CONCRETO)
    _g_rel, gamma_paq, _proc = M8.pesos_especificos_de_carga(
        piso_tubo_concreto=False)
    return float(gamma_c), float(gamma_paq)


def _solicitacion(nombre: str, M: float, V: float) -> SolicitacionDeArmado:
    from src.modulos import M9_cabezal as M9
    proc = M9._procedimiento()
    return SolicitacionDeArmado(
        combinacion=nombre, condicion=CondicionAnalisis.ESTATICO, M_u=M,
        V_u=V, phi_flexion=proc["phi_flexion"], phi_corte=proc["phi_corte"],
        M_u_cedente=M, V_u_cedente=V)


def efectos_de_la_carga_viva_en_la_losa(*, luz_m: float, ancho_m: float,
                                        id_punto: Optional[str] = None,
                                        cara_m: float = 0.0) -> dict:
    """
    Los efectos SIN FACTORAR de la carga viva por metro de ancho de la losa
    de aproximacion de luz L (kN·m/m y kN/m en el apoyo):

        por carril  M = (1 + IM) max(M_camion, M_tandem) + w L^2/8
                    V = (1 + IM) max(V_camion, V_tandem) + w L/2
        interior    m = M / E                               (4.6.2.3, sin m)
        borde       m = m_1 [(1 + IM) M_veh/2 + w (b_e/10 ft) L^2/8] / b_e
                                                     (4.6.2.1.4b, b_e <= 10 ft)

    con IM de la Tabla 3.6.2.1-1 y w la carga de carril de 3.6.1.2.4; se
    arma con la mayor de las dos por metro. --- auditoria Fable 09/12 (M-10)
    --- `v_interior_cara` y `v_borde_cara` son los mismos cortantes en la
    cara del apoyo, a `cara_m` de su eje (5.7.3.2): alli se verifica 5.7, y
    la reaccion sigue siendo la del eje. El carril da w (L - x)^2/(2L), con
    la carga solo del lado de la seccion que la aumenta.
    """
    exigir_luz_del_hl93(luz_m, id_punto)
    L = luz_m
    IM = _CN.IM_OTROS_COMPONENTES_PCT / 100            # literal-ok: porcentaje a fraccion
    m = _CN.PRESENCIA_MULTIPLE_UN_CARRIL
    w = _CN.CARGA_CARRIL_HL93_KN_M
    M_c, M_t = (momento_maximo_simple(ejes_camion(), L),
                momento_maximo_simple(ejes_tandem(), L))
    V_c, V_t = (cortante_maximo_simple(ejes_camion(), L),
                cortante_maximo_simple(ejes_tandem(), L))
    M_veh, V_veh = max(M_c, M_t), max(V_c, V_t)
    M_carril = w * L ** 2 / 8                          # literal-ok: wL^2/8 de la viga simple
    V_carril = w * L / 2
    fr = franja_de_losas(luz_m=L, ancho_m=ancho_m)
    E = fr["E"]
    b_e = min(franja_del_borde(E), ancho_m / 2)
    trib = min(b_e, _CN.ANCHO_CARGA_CARRIL_M) / _CN.ANCHO_CARGA_CARRIL_M
    m_int = ((1 + IM) * M_veh + M_carril) / E
    v_int = ((1 + IM) * V_veh + V_carril) / E
    m_bor = m * ((1 + IM) * M_veh / 2 + trib * M_carril) / b_e
    v_bor = m * ((1 + IM) * V_veh / 2 + trib * V_carril) / b_e
    V_veh_x = max(cortante_maximo_simple(ejes_camion(), L, cara_m),
                  cortante_maximo_simple(ejes_tandem(), L, cara_m))
    V_carril_x = w * (L - cara_m) ** 2 / (2 * L)
    v_int_x = ((1 + IM) * V_veh_x + V_carril_x) / E
    v_bor_x = m * ((1 + IM) * V_veh_x / 2 + trib * V_carril_x) / b_e
    return {"IM": IM, "m": m, "w": w, "M_camion": M_c, "M_tandem": M_t,
            "V_camion": V_c, "V_tandem": V_t, "M_carril": M_carril,
            "V_carril": V_carril, "franja": fr, "E": E, "b_e": b_e,
            "fraccion_carril": trib, "m_interior": m_int,
            "v_interior": v_int, "m_borde": m_bor, "v_borde": v_bor,
            "m_LL": max(m_int, m_bor), "v_LL": max(v_int, v_bor),
            "x_cara": cara_m, "v_interior_cara": v_int_x,
            "v_borde_cara": v_bor_x,
            "gobierna": "borde" if m_bor > m_int else "interior"}


def disenar_losa_aproximacion(*, punto, relleno_m: float, t_pared_m: float
                              ) -> Tuple[DisenoLosaAproximacion, tuple,
                                         tuple, tuple]:
    """
    La losa de aproximacion de la obra (una, igual a cada lado): devuelve
    (diseño, pasos, verificaciones, avisos). `relleno_m` es la distancia de
    la cara superior de la losa del marco a la rasante (el H_total de la
    Fase 8, el minimo del perfil si lo hay): la losa de aproximacion se
    apoya en la cabeza de la pared y el paquete que sobra queda encima.

        L = longitud - apoyo                                  (4.6.2.1.6)
        M_u = eta [gamma_DC gamma_c t L^2/8 + gamma_DW gamma_p (H - t) L^2/8
                   + gamma_LL m_LL]
        R_u = eta [gamma_DC gamma_c t L/2 + gamma_DW gamma_p (H - t) L/2
                   + gamma_LL v_LL]                        (eje del apoyo)
        V_u = eta [(gamma_DC gamma_c t + gamma_DW gamma_p (H - t))
                   (L/2 - x_c) + gamma_LL v_LL(x_c)]       (cara: x_c =
                                                            apoyo/2)

    y se adopta el primer espesor de 'espesor_losa_aproximacion' (no mayor
    que H) con el que el armado de la cara inferior cumple A1 a A6 y --
    con «verificar_5_7» -- la viga de borde (`disenar_borde_de_la_losa`)
    tambien. Con «verificar_5_7» el V_u de A2 es el de la franja interior;
    con el permiso, el mayor de las dos franjas, que informa.
    """
    from src.modulos import M9_cabezal as M9
    if not (_finito(relleno_m) and relleno_m > 0):
        raise DatoInvalidoError(
            "relleno sobre la losa superior", valor=relleno_m,
            id_punto=punto.id,
            motivo="la losa de aproximacion queda bajo el paquete del "
                   "pavimento: hace falta relleno positivo hasta la rasante")
    longitud = _positivo(CRITERIO_LONGITUD)
    apoyo = _positivo(CRITERIO_APOYO)
    asentamiento = ca.valor(CRITERIO_ASENTAMIENTO)
    if not (_finito(asentamiento) and asentamiento >= 0):
        raise DatoInvalidoError(CRITERIO_ASENTAMIENTO, valor=asentamiento,
                                id_punto=punto.id,
                                motivo="numero no negativo, en m")
    if not longitud > apoyo + TOL_UMBRAL_NORMATIVO:
        raise DatoInvalidoError(
            CRITERIO_LONGITUD, valor=longitud, id_punto=punto.id,
            motivo=f"la losa tiene que ser mas larga que su apoyo "
                   f"({apoyo:.3f} m)")
    lectura_v = lectura_del_cortante(punto.id)
    W = punto.ancho_plataforma
    L = longitud - apoyo
    espesores = espesores_a_probar(relleno_m)
    if not espesores:
        raise MetodoNoEvaluableError(
            "losa de aproximacion", id_punto=punto.id,
            procedimiento="un espesor de 'espesor_losa_aproximacion' no "
                          "mayor que el relleno hasta la rasante",
            motivo=f"el relleno sobre la losa superior ({relleno_m:.3f} m) "
                   "no deja sitio a la losa de aproximacion mas delgada",
            rotulo="método no evaluable (losa de aproximacion)")
    x_c = apoyo / 2
    ll = efectos_de_la_carga_viva_en_la_losa(luz_m=L, ancho_m=W,
                                             id_punto=punto.id, cara_m=x_c)
    f = _factores()
    gamma_c, gamma_p = _gammas_de_peso()
    con_5_7 = lectura_v == CORTANTE_5_7
    probados: List[float] = []
    elegido = None
    for t in espesores:
        probados.append(t)
        h_pav = relleno_m - t
        w_dc, w_dw = gamma_c * t, gamma_p * h_pav
        M_dc, M_dw = (w_dc * L ** 2 / 8, w_dw * L ** 2 / 8)    # literal-ok: wL^2/8 de la viga simple
        V_dc, V_dw = w_dc * L / 2, w_dw * L / 2
        M_u = f["eta"] * (f["DC"] * M_dc + f["DW"] * M_dw
                          + f["LL"] * ll["m_LL"])
        R_u = f["eta"] * (f["DC"] * V_dc + f["DW"] * V_dw
                          + f["LL"] * ll["v_LL"])

        def en_la_cara(v_ll):
            """V_u en la cara del apoyo con el cortante de la carga viva."""
            return f["eta"] * ((f["DC"] * w_dc + f["DW"] * w_dw)
                               * (L / 2 - x_c) + f["LL"] * v_ll)

        V_int = en_la_cara(ll["v_interior_cara"])
        V_bor = en_la_cara(ll["v_borde_cara"])
        V_u = V_int if con_5_7 else max(V_int, V_bor)
        M_s = M_dc + M_dw + ll["m_LL"]
        armado = M9.diseno_flexion_corte(
            solicitaciones=(_solicitacion(COMBINACION_LOSA, M_u, V_u),),
            espesor=t, elemento=ELEMENTO_LOSA_APROXIMACION,
            clave=f"{SECCION_LOSA_APROXIMACION}.{CARA_INFERIOR}",
            seccion="centro de la luz de la losa de aproximacion",
            cara=CARA_INFERIOR, es_zapata=True, momento_servicio=M_s,
            ancho_seccion=longitud, contra_el_suelo=True,
            regimen=REGIMEN_LOSA, id_punto=punto.id)
        borde = None
        if con_5_7:
            # El mayor momento de las dos franjas es el que arma todo el
            # ancho: cubre tambien el borde si gobierna el interior.
            borde = disenar_borde_de_la_losa(
                armado=armado, M_u=M_u, M_s=M_s, V_u=V_bor, ancho_m=ll["b_e"],
                id_punto=punto.id)
        elegido = (t, h_pav, w_dc, w_dw, M_u, V_u, M_s, V_dc, V_dw, R_u,
                   armado, borde)
        if all(v.cumple for v in armado.verificaciones
               if con_5_7 or not _es_a2(v)) and (borde is None
                                                 or borde.cumple):
            break
    (t, h_pav, w_dc, w_dw, M_u, V_u, M_s, V_dc, V_dw, R_u, armado,
     borde) = elegido
    armado, p_cortante = _cortante_de_la_losa(armado, lectura_v,
                                              franja_borde_m=ll["b_e"],
                                              cara_m=x_c, borde=borde)
    cumple_armado = all(v.cumple for v in armado.verificaciones) and (
        borde is None or borde.cumple)
    distribucion, temperatura, p_reparto = _reparto_de_la_losa(
        M9, armado=armado, t=t, L=L, longitud=longitud, ancho=W)
    R_s = V_dc + V_dw + ll["v_LL"]
    q = R_s / apoyo
    theta = asentamiento / L
    losa = DisenoLosaAproximacion(
        longitud_m=longitud, luz_m=L, ancho_m=W, espesor_m=t, apoyo_m=apoyo,
        pavimento_m=h_pav, franja_interior_m=ll["E"],
        franja_borde_m=ll["b_e"], M_u=M_u, V_u=V_u, M_s=M_s,
        reaccion_u_kn_m=R_u, reaccion_s_kn_m=R_s, presion_relleno_kpa=q,
        quiebre_rad=theta, armado=armado, distribucion=distribucion,
        temperatura=temperatura, espesores_probados=tuple(probados),
        cumple_armado=cumple_armado, borde=borde)
    p_cargas = _paso_de_la_losa(losa=losa, ll=ll, f=f, gamma_c=gamma_c,
                                gamma_p=gamma_p, relleno=relleno_m,
                                w_dc=w_dc, w_dw=w_dw)
    p_apoyos = _paso_de_los_apoyos(losa=losa, t_pared=t_pared_m)
    v_quiebre = _verificacion_del_quiebre(losa=losa,
                                          asentamiento=asentamiento)
    avisos = []
    if not cumple_armado:
        avisos.append(
            f"Losa de aproximacion de {punto.id}: con el espesor maximo de "
            f"'{CRITERIO_ESPESOR}' ({t:.3f} m) el armado no cumple; "
            "declarar un espesor mayor o una losa mas corta")
    if apoyo > t_pared_m + TOL_UMBRAL_NORMATIVO:
        avisos.append(
            f"Losa de aproximacion de {punto.id}: el apoyo de {apoyo:.3f} m "
            f"pasa el espesor de la pared exterior ({t_pared_m:.3f} m): la "
            "reaccion flexa el borde de la losa superior del marco, que el "
            "portico no suma")
    esviaje = getattr(punto, "esviaje_grados", 0.0) or 0.0
    if esviaje > TOL_UMBRAL_NORMATIVO:
        avisos.append(
            f"Losa de aproximacion de {punto.id}: la obra tiene esviaje "
            f"({esviaje:g} grados) y la losa se calcula recta (sin la "
            "reduccion de 4.6.2.3-3 ni el borde oblicuo)")
    avisos.extend(a for a in armado.avisos if a not in avisos)
    v_borde = borde.verificaciones if borde is not None else ()
    pasos = ((p_cargas,) + tuple(armado.pasos)
             + (p_cortante,) + tuple(v.paso for v in v_borde)
             + (p_reparto, p_apoyos)
             + ((v_quiebre.paso,) if v_quiebre.paso is not None else ()))
    verificaciones = (tuple(armado.verificaciones) + tuple(v_borde)
                      + (v_quiebre,))
    return losa, pasos, verificaciones, tuple(avisos)


def _espaciamiento_maximo_de_estribos(v_u_kpa: float, d_v: float,
                                      fc_mpa: float) -> float:
    """El s_max de 5.7.2.6, m: 0.8 d_v <= 24.0 in con v_u < 0.125 f'c; si no,
    0.4 d_v <= 12.0 in."""
    limite = (_CN.TENSION_CORTANTE_ESTRIBOS_SOBRE_FC_AASHTO * fc_mpa
              * KPA_POR_MPA)
    if v_u_kpa < limite:
        return min(_CN.S_ESTRIBOS_SOBRE_DV_AASHTO * d_v,
                   _CN.S_ESTRIBOS_MAX_AASHTO_M)
    return min(_CN.S_ESTRIBOS_SOBRE_DV_TENSION_ALTA_AASHTO * d_v,
               _CN.S_ESTRIBOS_MAX_TENSION_ALTA_AASHTO_M)


def disenar_borde_de_la_losa(*, armado, M_u: float, M_s: float, V_u: float,
                             ancho_m: float, id_punto: Optional[str] = None
                             ) -> DisenoBordeDeLosa:
    """
    --- auditoria Fable 09/12 (M-10) --- La viga de borde de la losa de
    aproximacion (9.7.1.4): la franja de 4.6.2.1.4b, de ancho `ancho_m` y el
    canto de la losa, con estribos cerrados que encierran el acero principal:
    el de `armado`, el de todo el ancho, si con el peralte que le queda
    sigue cumpliendo la flexion y la fisuracion; si no, la siguiente barra
    del catalogo, solo en la franja del borde.

        d_b = t - recubrimiento - φ_estribo - φ/2  (el estribo, por fuera)
        V_c = 0.0830·β·√f'c·d_v (β = 2, 5.7.3.4.1), V_s = (A_v/s)·f_y·d_v
        A_v/s >= max[(V_u/φ - V_c)/(f_y·d_v), 0.0830·√f'c/f_y]
        s <= s_max de 5.7.2.6, tambien entre ramas

    Estribos si V_u > 0.5·φ·V_c (5.7.2.3: es una viga, no la losa que el
    articulo exceptua) o si el canto llega a 16.0 in (5.7.3.4.1 los pide para
    β = 2). Se propone la barra de reparto del catalogo, o la siguiente, con
    el mayor espaciamiento de la serie que alcanza. Verifica la flexion con
    d_b (A1), el cortante (A2) y la fisuracion con d_b (A6). Por metro de
    ancho de la franja.
    """
    from src.modulos import M9_cabezal as M9
    mat = M9.materiales_del_armado()
    fc, fy = mat["fc"], mat["fy"]
    proc = M9._procedimiento()
    catalogo = M9.catalogo_de_barras()
    t = armado.espesor
    phi_v, phi_m = proc["phi_corte"], proc["phi_flexion"]
    barra_losa = armado.barra
    rec_m = armado.recubrimiento_mm / MILIMETROS_POR_METRO
    clase = M9.clase_de_exposicion()

    def peralte(diametro_e, diametro):
        return t - (armado.recubrimiento_mm + diametro_e + diametro / 2
                    ) / MILIMETROS_POR_METRO

    def controlada(r):
        eps = r["epsilon_t"]
        return eps is None or eps >= (_CN.EPSILON_TL_AASHTO
                                      - TOL_UMBRAL_NORMATIVO)

    def fisuracion(d, As):
        return M9.fisuracion_aashto(M_s=M_s, As=As, d=d, espesor=t, d_c=t - d,
                                    fc=fc, fy=fy)

    def admite(diametro_e):
        """Si una barra principal cumple la flexion y la fisuracion (con la
        clase declarada o, sin ella, la 1, como en `diseno_flexion_corte`)
        dentro de un estribo de ese diametro."""
        def _admite(diametro, s, As):
            d = peralte(diametro_e, diametro)
            r = M9.resistencia_a_flexion(As=As, d=d, fc=fc, fy=fy)
            fis = fisuracion(d, As)
            return (controlada(r) and phi_m * r["M_n"] >= M_u
                    - TOL_UMBRAL_NORMATIVO and (not fis["aplica"] or (
                        fis["f_ss"] <= fis["f_ss_max"] + TOL_UMBRAL_NORMATIVO
                        and s <= fis["s_max"][clase or CLASE_EXPOSICION_1]
                        + TOL_UMBRAL_NORMATIVO)))
        return _admite

    def seccion(diametro_e):
        """(barra principal, A_s, d, resistencia a flexion, cortante del
        concreto) de la franja con un estribo de ese diametro."""
        b = barra_losa
        if b is None:
            As, d = armado.As_adoptado, (
                armado.d - diametro_e / MILIMETROS_POR_METRO)
        else:
            ok = admite(diametro_e)
            if not ok(b.diametro_mm, b.espaciamiento, b.As_provisto):
                b = M9.proponer_barra(
                    As=b.As_provisto, s_max=b.espaciamiento,
                    catalogo=catalogo, desde=b.designacion, admite=ok) or b
            As, d = b.As_provisto, peralte(diametro_e, b.diametro_mm)
        r = M9.resistencia_a_flexion(As=As, d=d, fc=fc, fy=fy)
        c = M9.cortante_del_concreto(d=d, a=r["a"], espesor=t, fc=fc,
                                     beta=proc["beta_simplificado"])
        return b, As, d, r, c

    barra_p, As_p, d, res, cort = seccion(0.0)
    sin_16_in, _por = M9.simplificado_permitido(
        es_zapata=False, espesor=t, vuelo=None, d_v=cort["d_v_letra"])
    lleva = (not sin_16_in or V_u > _CN.FRACCION_VC_QUE_PIDE_ESTRIBOS_AASHTO
             * phi_v * cort["V_c"] + TOL_UMBRAL_NORMATIVO)
    Av_min = (_CN.AV_MINIMO_COEFICIENTE_AASHTO_SI * math.sqrt(fc) / fy
              * MILIMETROS_POR_METRO ** 2)
    Av_req, Av, V_s, s_max, propuesta = 0.0, 0.0, 0.0, None, None
    if lleva:
        activo = False
        for diametro, area, nombre in catalogo["barras"]:
            activo = activo or nombre == catalogo["reparto"]
            if not activo:
                continue
            barra_p, As_p, d, res, cort = seccion(diametro)
            d_v = cort["d_v"]
            s_max = _espaciamiento_maximo_de_estribos(V_u / (phi_v * d_v),
                                                      d_v, fc)
            Av_req = (max(0.0, V_u / phi_v - cort["V_c"])
                      / (fy * KPA_POR_MPA * d_v
                         * _CN.COT_THETA_SIMPLIFICADO_AASHTO)
                      * MILIMETROS_POR_METRO ** 2)
            util = ancho_m - 2 * rec_m
            ramas = max(2, math.ceil(util / s_max - TOL_UMBRAL_NORMATIVO) + 1)
            for s in catalogo["espaciamientos"]:
                if s > s_max + TOL_UMBRAL_NORMATIVO:
                    continue
                Av = ramas * area / (s * ancho_m)
                if Av >= max(Av_req, Av_min) - TOL_UMBRAL_NORMATIVO:
                    propuesta = (nombre, diametro, ramas, util / (ramas - 1),
                                 s)
                    break
            if propuesta is not None:
                break
        V_s = (Av / MILIMETROS_POR_METRO ** 2 * fy * KPA_POR_MPA * cort["d_v"]
               * _CN.COT_THETA_SIMPLIFICADO_AASHTO
               if propuesta is not None else 0.0)
    V_n = min(cort["V_c"] + V_s, _CN.VN_TOPE_SOBRE_FC_AASHTO * fc
              * KPA_POR_MPA * cort["d_v"])
    V_r, M_r = phi_v * V_n, phi_m * res["M_n"]
    nombre, diametro, ramas, sep, s = propuesta or ("", 0.0, 0, None, None)
    borde = DisenoBordeDeLosa(
        ancho_m=ancho_m, canto_m=t, d_m=d, d_v_m=cort["d_v"], M_u=M_u,
        V_u=V_u, V_c=cort["V_c"], V_s=V_s, V_r=V_r, M_r=M_r,
        Av_s_requerido=Av_req, Av_s_minimo=Av_min if lleva else 0.0,
        Av_s=Av if propuesta is not None else 0.0, s_max_m=s_max,
        barra=nombre, ramas=ramas, separacion_ramas_m=sep, espaciamiento_m=s,
        barra_principal=barra_p)
    verificaciones = [
        _flexion_del_borde(borde, As_p=As_p, a=res["a"], phi=phi_m,
                           diametro_mm=diametro, controlada=controlada(res),
                           barra_losa=barra_losa),
        _cortante_del_borde(borde, phi=phi_v, fc=fc, fy=fy, lleva=lleva)]
    if barra_p is not None:
        verificaciones.append(M9._fila_de_fisuracion(
            fis=fisuracion(d, As_p), s_prop=barra_p.espaciamiento,
            clase=clase,
            codigo=f"A6.{SECCION_LOSA_APROXIMACION_BORDE}.{CARA_INFERIOR}",
            donde="borde de la losa de aproximacion, con el estribo por "
                  "fuera" + (f" ({id_punto})" if id_punto else ""),
            M_s=M_s, As=As_p, rec=armado.recubrimiento_mm + diametro,
            barra=barra_p))
    return replace(borde, verificaciones=tuple(verificaciones))


def _flexion_del_borde(borde: DisenoBordeDeLosa, *, As_p: float, a: float,
                       phi: float, diametro_mm: float, controlada: bool,
                       barra_losa) -> Verificacion:
    """A1 de la viga de borde: el momento de la franja con el peralte que
    deja el estribo."""
    from src.modulos.M9_cabezal._criterios import CRITERIO_FLEXION_CORTE
    barra_p = borde.barra_principal
    cumple = controlada and borde.M_u <= borde.M_r + TOL_UMBRAL_NORMATIVO
    cita = "AASHTO_LRFD_9.5.6.3.2.1#MR"
    codigo = f"A1.{SECCION_LOSA_APROXIMACION_BORDE}.{CARA_INFERIOR}"
    p = paso(
        "F8.LOSA_APROX_BORDE", codigo=codigo,
        que=("Losa de aproximacion, viga de borde: flexion con el peralte "
             "que deja el estribo"),
        formula=("M_u <= M_r = phi·A_s·f_y·(d_b - a/2);  d_b = t - "
                 "recubrimiento - Ø estribo - Ø/2"),
        formula_cita_id="AASHTO_LRFD_9.9.7.1.4#ANCHO",
        citas_textuales=(cita,),
        sustitucion=(
            Magnitud("M_u", borde.M_u, "kN·m/m", "el de la franja del borde "
                     "(4.6.2.1.4b) o el de la interior si es mayor: arma "
                     "todo el ancho", cifras=CIFRAS_MAGNITUD),
            Magnitud("Ø estribo", diametro_mm, "mm", "el estribo va por "
                     "fuera del acero principal"),
            Magnitud("d_b", borde.d_m, "m", "peralte en la viga de borde",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("A_s", As_p, "mm2/m",
                     "sin barra del catalogo" if barra_p is None else
                     f"{barra_p.texto}: "
                     + ("el acero principal de la losa"
                        if barra_p == barra_losa else
                        f"en la viga de borde, en lugar del {barra_losa.texto}"
                        " del resto de la losa"), cifras=CIFRAS_MAGNITUD),
            Magnitud("a", a, "m", "bloque de compresiones",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("phi", phi, "", "AASHTO 5.5.4.2")),
        resultado=Magnitud("M_r", borde.M_r, "kN·m/m", "resistencia de la "
                           "viga de borde", cifras=CIFRAS_MAGNITUD),
        umbral=Umbral(descripcion="M_u <= M_r, controlada por traccion",
                      valor=borde.M_r, unidad="kN·m/m", cita_id=cita,
                      caracter="exigencia",
                      aplicacion="exigencia de la fuente que rige la "
                                 "resistencia (AASHTO LRFD Seccion 5, [C])",
                      criterio_aplicado=CRITERIO_FLEXION_CORTE),
        veredicto=Veredicto(
            tipo=(TipoDeVeredicto.CUMPLE if cumple
                  else TipoDeVeredicto.NO_CUMPLE),
            margen=borde.M_r - borde.M_u, unidad="kN·m/m",
            explicacion=("cumple" if cumple else
                         "con el estribo por fuera el acero principal no "
                         "alcanza: aumentar el espesor de la losa")),
        nota_del_proyecto=(
            "El acero principal de la losa se arma con el mayor momento de "
            "las dos franjas. En la viga de borde pierde el diametro del "
            "estribo de peralte: si con el que le queda no cumple la flexion "
            "o la fisuracion, la viga lleva la siguiente barra del "
            "catalogo."))
    return Verificacion(cumple=cumple, numeral=NUMERAL_FLEXION_DEL_BORDE,
                        valor_obtenido=borde.M_u, valor_admisible=borde.M_r,
                        criterio_aplicado=CRITERIO_FLEXION_CORTE,
                        codigo=codigo, paso=p)


def _cortante_del_borde(borde: DisenoBordeDeLosa, *, phi: float, fc: float,
                        fy: float, lleva: bool) -> Verificacion:
    """A2 de la viga de borde: V_u <= phi (V_c + V_s), con sus estribos."""
    cumple = (borde.V_u <= borde.V_r + TOL_UMBRAL_NORMATIVO
              and (not lleva or borde.espaciamiento_m is not None))
    cita = "AASHTO_LRFD_9.5.7.3.3#VN"
    codigo = f"A2.{SECCION_LOSA_APROXIMACION_BORDE}.{CARA_INFERIOR}"
    estribos = borde.estribos or (
        "sin estribos: V_u <= 0.5·phi·V_c" if not lleva else
        "ninguna barra del catalogo da los estribos")
    p = paso(
        "F8.LOSA_APROX_BORDE", codigo=codigo,
        que=("Losa de aproximacion, viga de borde: cortante en la cara del "
             "apoyo y estribos"),
        formula=("V_u <= V_r = phi·min(V_c + V_s, 0.25·f'c·d_v);  V_s = "
                 "(A_v/s)·f_y·d_v (cot θ = 1);  A_v/s >= max[(V_u/phi - "
                 "V_c)/(f_y·d_v), 0.0830·√f'c/f_y];  s <= 0.8·d_v <= 24.0 "
                 "in (0.4·d_v <= 12.0 in si v_u >= 0.125·f'c)"),
        formula_cita_id="AASHTO_LRFD_9.C5.7.3.3#VS",
        citas_textuales=("AASHTO_LRFD_9.9.7.1.4#BORDE",
                         "AASHTO_LRFD_9.5.12.2.1#VIGAS_DE_BORDE", cita,
                         "AASHTO_LRFD_9.5.7.3.2#CARA",
                         "AASHTO_LRFD_9.5.7.2.3#TRANSVERSAL",
                         "AASHTO_LRFD_9.5.7.3.4.1#SIMPLIFICADO",
                         "AASHTO_LRFD_9.5.7.2.8#DV",
                         "AASHTO_LRFD_9.5.7.2.5#MINIMO",
                         "AASHTO_LRFD_9.5.7.2.6#ESPACIAMIENTO",
                         "AASHTO_LRFD_9.5.5.4.2#CORTE",
                         "AASHTO_LRFD_9.4.6.2.1.4b#UNA_LINEA",
                         "AASHTO_LRFD_9.4.6.2.1.4b#ANCHO"),
        sustitucion=(
            Magnitud("b_e", borde.ancho_m, "m", "ancho de la viga de borde: "
                     "la franja de 4.6.2.1.4b", cifras=CIFRAS_MAGNITUD),
            Magnitud("V_u", borde.V_u, "kN/m", "una linea de ruedas con m = "
                     "1.20, en la cara del apoyo, por metro de la franja",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("d_v", borde.d_v_m, "m", "con d_b, acotado a el (5.7.2.8)",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("V_c", borde.V_c, "kN/m", "β = 2.0 (5.7.3.4.1)",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("A_v/s requerido / minimo",
                     f"{borde.Av_s_requerido:.0f} / {borde.Av_s_minimo:.0f}",
                     "mm2/m2", f"f_y {fy:g} MPa, f'c {fc:g} MPa"),
            Magnitud("A_v/s", borde.Av_s, "mm2/m2", estribos,
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("s / s_max", "-" if borde.espaciamiento_m is None else
                     f"{borde.espaciamiento_m:.3f} / {borde.s_max_m:.3f}",
                     "m", "a lo largo de la viga (5.7.2.6)"),
            Magnitud("separacion entre ramas",
                     "-" if borde.separacion_ramas_m is None else
                     f"{borde.separacion_ramas_m:.3f}", "m",
                     "en el ancho, no mayor que s_max (lectura del "
                     "proyecto: la norma no la fija)"),
            Magnitud("V_s", borde.V_s, "kN/m", "(A_v/s)·f_y·d_v",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("phi", phi, "", "AASHTO 5.5.4.2")),
        resultado=Magnitud("V_r", borde.V_r, "kN/m", "phi·V_n",
                           cifras=CIFRAS_MAGNITUD),
        umbral=Umbral(descripcion="V_u <= V_r, con los estribos que 5.7 pide",
                      valor=borde.V_r, unidad="kN/m", cita_id=cita,
                      caracter="exigencia",
                      aplicacion="exigencia de la fuente que rige la "
                                 "resistencia (AASHTO LRFD Seccion 5, [C])",
                      criterio_aplicado=CRITERIO_CORTANTE),
        veredicto=Veredicto(
            tipo=(TipoDeVeredicto.CUMPLE if cumple
                  else TipoDeVeredicto.NO_CUMPLE),
            margen=borde.V_r - borde.V_u, unidad="kN/m",
            explicacion=("cumple, " + estribos if cumple else
                         estribos + ": aumentar el espesor de la losa")),
        nota_del_proyecto=(
            "Los dos bordes laterales de cada losa son una viga del canto de "
            "la losa y del ancho de la franja de 4.6.2.1.4b, que 9.7.1.4 pide "
            "reforzar y deja diseñar como viga: por eso se le pide el "
            "estribo desde 0.5·phi·V_c, aunque las losas esten exceptuadas. "
            "Los estribos, cerrados y anclados en el acero principal y en el "
            "de la cara superior, van en todo el largo de la losa."))
    return Verificacion(cumple=cumple, numeral=NUMERAL_BORDE_DE_LOSA,
                        valor_obtenido=borde.V_u, valor_admisible=borde.V_r,
                        criterio_aplicado=CRITERIO_CORTANTE, codigo=codigo,
                        paso=p)


def _cortante_de_la_losa(armado, lectura: str,
                         franja_borde_m: Optional[float] = None,
                         cara_m: Optional[float] = None,
                         borde: Optional[DisenoBordeDeLosa] = None):
    """
    --- aud2 m-09 --- `franja_borde_m` es el b_e de la franja del borde
    (4.6.2.1.4b) con que se calculo la losa: la nota dice que el cortante de
    esa franja concentra una linea de ruedas, y el paso imprime el ancho.

    El cortante de la losa de aproximacion con 'cortante_losa_aproximacion'
    [A]. Con el permiso de 5.12.2.1 un A2 que no cumple pasa a INDICADOR
    (informa y no decide); con `CORTANTE_5_7` queda como lo dio el armado y,
    desde la auditoria del 09/12 (M-10), el borde lo lleva su viga (`borde`).
    Devuelve (armado, paso F8.LA_CORTANTE).
    """
    a2 = next(v for v in armado.verificaciones if _es_a2(v))
    V_u, V_r = a2.valor_obtenido, a2.valor_admisible
    permiso = lectura == CORTANTE_POR_MOMENTO
    if permiso and not a2.cumple:
        ver = a2.paso.veredicto
        p_a2 = replace(a2.paso, veredicto=Veredicto(
            tipo=TipoDeVeredicto.INDICADOR, margen=ver.margen,
            unidad=ver.unidad,
            explicacion=(ver.explicacion + f". Con '{CRITERIO_CORTANTE}' = "
                         f"{CORTANTE_POR_MOMENTO} (5.12.2.1, paso "
                         f"{CODIGO_PASO_LOSA_CORTANTE}) esta fila NO decide: "
                         "informa y no detiene el punto")))
        nuevo = replace(a2, cumple=True, estado=None, paso=p_a2)
        armado = replace(
            armado,
            verificaciones=tuple(nuevo if v is a2 else v
                                 for v in armado.verificaciones),
            pasos=tuple(p_a2 if x.codigo == a2.paso.codigo else x
                        for x in armado.pasos))
    p = paso(
        "F8.LOSA_APROX_CORTANTE", codigo=CODIGO_PASO_LOSA_CORTANTE,
        que=("Losa de aproximacion: cortante de la losa calculada por "
             "momento con las franjas de 4.6.2.3"),
        formula=("5.12.2.1: losa calculada por momento con 4.6.2.3 => "
                 "satisfactoria a cortante" if permiso else
                 "sin el permiso de 5.12.2.1: V_u <= phi V_n (5.7) en la "
                 "franja interior y en cada viga de borde"),
        formula_cita_id="AASHTO_LRFD_9.5.12.2.1#CORTANTE",
        citas_textuales=("AASHTO_LRFD_9.5.12.2.1#VIGAS_DE_BORDE",
                         "AASHTO_LRFD_9.5.7.3.2#CARA"),
        sustitucion=(
            Magnitud("eleccion", lectura, "", f"'{CRITERIO_CORTANTE}' [A]"),
            Magnitud("V_u", V_u, "kN/m",
                     ("el mayor de las dos franjas" if permiso else
                      "el de la franja interior")
                     + (f", en la cara del apoyo (a {cara_m:.3f} m de su "
                        "eje, 5.7.3.2)" if cara_m is not None else ""),
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("V_r", V_r, "kN/m", "phi V_n de 5.7 sin refuerzo "
                     "transversal (A2)", cifras=CIFRAS_MAGNITUD))
        + (() if borde is None else (
            Magnitud("V_u / V_r del borde",
                     f"{borde.V_u:.1f} / {borde.V_r:.1f}", "kN/m",
                     "la viga de borde, " + (borde.estribos
                                             or "sin estribos")),))
        + ((Magnitud("b_e", franja_borde_m, "m", "franja del borde "
                     "(4.6.2.1.4b) con que se calculo la losa: lleva una "
                     "linea de ruedas", cifras=CIFRAS_MAGNITUD),)
           if franja_borde_m is not None else ()),
        resultado=Magnitud("V_u / V_r", V_u / V_r, "", "aprovechamiento a "
                           "cortante de 5.7", cifras=CIFRAS_MAGNITUD),
        veredicto=Veredicto(
            tipo=TipoDeVeredicto.SIN_VEREDICTO,
            explicacion=("se toma el permiso: A2 informa" if permiso else
                         "no se toma el permiso: A2 decide el interior y la "
                         "viga de borde, el borde")),
        nota_del_proyecto=(
            "La losa de aproximacion es una losa maciza vaciada en sitio, "
            "armada en la direccion del trafico y calculada por momento con "
            "las franjas de 4.6.2.3, pero no es un puente losa, que es a lo "
            "que 5.12.2.1 da el permiso (lectura por analogia), y el mismo "
            "parrafo pide las vigas de borde. "
            + ("El proyecto toma el permiso: sus bordes no llevan viga y el "
               "cortante que se imprime informa." if permiso else
               "El proyecto no lo toma: la franja interior da el espesor sin "
               "estribos y cada borde, que concentra una linea de ruedas en "
               "una franja angosta, lleva su viga con estribos.")))
    return armado, p


def _reparto_de_la_losa(M9, *, armado, t: float, L: float, longitud: float,
                        ancho: float):
    """
    El fondo de la losa de aproximacion en la direccion del ancho (la
    distribucion de 9.7.3.2 con el acero principal paralelo al trafico,
    min(100/√S, 50) % del provisto, o el minimo de 5.10.6 si es mayor) y la
    cara superior en las dos direcciones (el minimo de 5.10.6). Devuelve
    (fila de distribucion, fila de la cara superior, paso).
    """
    mat = M9.materiales_del_armado()
    catalogo = M9.catalogo_de_barras()
    regla = M9._regla_de_minimos()
    base = M9._fila_de_reparto(
        elemento=ELEMENTO_LOSA_APROXIMACION,
        posicion=(f"{SECCION_LOSA_APROXIMACION}.{CARA_INFERIOR}: fondo, "
                  "direccion del ancho (distribucion, 9.7.3.2)"),
        es_zapata=True, direccion="reparto", espesor=t, ancho=ancho,
        fy=mat["fy"], regla=regla, catalogo=catalogo, hm=None, lm=None)
    superior = M9._fila_de_reparto(
        elemento=ELEMENTO_LOSA_APROXIMACION,
        posicion=(f"{SECCION_LOSA_APROXIMACION}.superior: cara superior, "
                  "las dos direcciones (5.10.6)"),
        es_zapata=True, direccion="reparto", espesor=t, ancho=longitud,
        fy=mat["fy"], regla=regla, catalogo=catalogo, hm=None, lm=None)
    pct = min(_CN.DISTRIBUCION_COEF_PARALELO_SI / math.sqrt(L),
              _CN.DISTRIBUCION_TOPE_PARALELO_PCT)
    As_p = (armado.barra.As_provisto if armado.barra is not None
            else armado.As_adoptado)
    As_dist = pct / 100 * As_p                         # literal-ok: porcentaje a fraccion
    As_adopt = max(As_dist, base.As_minimo)
    barra = M9.proponer_barra(As=As_adopt, s_max=base.s_max,
                              catalogo=catalogo, desde=catalogo["reparto"])
    gobierna = ("distribucion (AASHTO 9.7.3.2)" if As_dist >= base.As_minimo
                else base.gobierna)
    dist = FilaDeArmado(
        elemento=ELEMENTO_LOSA_APROXIMACION, posicion=base.posicion,
        As_requerido=As_dist, As_minimo=base.As_minimo,
        origen_minimo=base.origen_minimo, As_adoptado=As_adopt,
        gobierna=gobierna, s_max=base.s_max, barra=barra)
    texto = (lambda b: f"{b.designacion}\" @ {b.espaciamiento:.3f} m"
             if b is not None else "sin barra del catalogo")
    p = paso(
        "F8.LOSA_APROXIMACION", codigo=CODIGO_PASO_LOSA_REPARTO,
        que=("Losa de aproximacion: acero de distribucion del fondo y "
             "minimo de la cara superior"),
        formula=("A_s,dist = min(100/√S_ft, 50) % A_s,principal = "
                 f"min({_CN.DISTRIBUCION_COEF_PARALELO_SI:.2f}/√L, 50) %, "
                 "con el minimo de 5.10.6; cara superior: el minimo de "
                 "5.10.6 en las dos direcciones"),
        formula_cita_id="AASHTO_LRFD_9.9.7.3.2#DISTRIBUCION",
        citas_textuales=("AASHTO_LRFD_9.5.10.6#TEMPERATURA",),
        sustitucion=(
            Magnitud("L", L, "m", "luz de la losa", cifras=CIFRAS_MAGNITUD),
            Magnitud("porcentaje", pct, "%", "acero principal paralelo al "
                     "trafico, con el tope de 50", cifras=CIFRAS_MAGNITUD),
            Magnitud("A_s,principal", As_p, "mm2/m", "provisto en la cara "
                     "inferior", cifras=CIFRAS_MAGNITUD),
            Magnitud("A_s distribucion", As_adopt, "mm2/m",
                     f"gobierna {gobierna}; {texto(barra)}",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("A_s cara superior", superior.As_adoptado, "mm2/m",
                     f"{superior.gobierna}; {texto(superior.barra)}",
                     cifras=CIFRAS_MAGNITUD)),
        resultado=Magnitud("A_s distribucion", As_adopt, "mm2/m",
                           "fondo, direccion del ancho",
                           cifras=CIFRAS_MAGNITUD),
        veredicto=Veredicto(
            tipo=TipoDeVeredicto.SIN_VEREDICTO,
            explicacion="acero exigido que se dimensiona, no verificacion"),
        nota_del_proyecto=(
            "El acero principal de la losa de aproximacion corre en la "
            "direccion del trafico, de apoyo a apoyo; la distribucion va en "
            "el fondo en la direccion del ancho, y la cara superior, que no "
            "se tracciona con la losa simplemente apoyada, lleva el minimo "
            "de retraccion y temperatura en las dos direcciones."))
    return dist, superior, p


def _paso_de_la_losa(*, losa: DisenoLosaAproximacion, ll: dict, f: dict,
                     gamma_c: float, gamma_p: float, relleno: float,
                     w_dc: float, w_dw: float):
    """El paso F8.LA_CARGAS: la luz, las franjas y los esfuerzos."""
    fr = ll["franja"]
    return paso(
        "F8.LOSA_APROXIMACION", codigo=CODIGO_PASO_LOSA_CARGAS,
        que=("Losa de aproximacion: luz, franjas equivalentes y esfuerzos "
             "factorados por metro de ancho"),
        formula=("L = longitud - apoyo; E = min[10.0 + 5.0 √(L1 W1), 84.0 + "
                 "1.44 √(L1 W1) <= 12.0 W/N_L] (in, ft); b_e = min(12.0 in "
                 "+ E/4, E/2, 72.0 in); interior m = [(1 + IM) M_veh + "
                 "w L^2/8]/E; borde m = 1.20 [(1 + IM) M_veh/2 + w (b_e/10 "
                 "ft) L^2/8]/b_e; M_u = eta [1.25 M_DC + 1.50 M_DW + 1.75 "
                 "max(m)]"),
        formula_cita_id="AASHTO_LRFD_9.4.6.2.3#UN_CARRIL",
        citas_textuales=("AASHTO_LRFD_9.4.6.2.1.6#FRANJAS",
                         "AASHTO_LRFD_9.C3.11.6.5#LOSA_APROXIMACION",
                         "AASHTO_LRFD_9.4.6.2.3#VARIOS_CARRILES",
                         "AASHTO_LRFD_9.C4.6.2.3#PRESENCIA",
                         "AASHTO_LRFD_9.3.6.1.1.1#CARRILES",
                         "AASHTO_LRFD_9.4.6.2.1.4b#UNA_LINEA",
                         "AASHTO_LRFD_9.4.6.2.1.4b#ANCHO",
                         "AASHTO_LRFD_9.3.6.1.2.4",
                         "AASHTO_LRFD_9.3.6.2.1#IM",
                         "AASHTO_LRFD_9.T3.6.2.1-1",
                         "MP.2.4.3.2.2.2", "MP.2.4.3.2.2.3",
                         "MP.2.4.3.2.2.6"),
        sustitucion=(
            Magnitud("longitud / apoyo",
                     f"{losa.longitud_m:.3f} / {losa.apoyo_m:.3f}", "m",
                     f"'{CRITERIO_LONGITUD}' [A] / '{CRITERIO_APOYO}' [A]"),
            Magnitud("L", losa.luz_m, "m", "luz de centro a centro de los "
                     "apoyos (4.6.2.1.6)", cifras=CIFRAS_MAGNITUD),
            Magnitud("W", losa.ancho_m, "m", "ancho de la losa: la columna "
                     "ancho_plataforma del CSV", cifras=CIFRAS_MAGNITUD),
            Magnitud("N_L", fr["N_L"], "", "parte entera de W/12 ft "
                     "(3.6.1.1.1)"),
            Magnitud("E1", fr["E1"], "m", "un carril (4.6.2.3-1)",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("E2", fr["E2"] if fr["E2"] is not None else "no aplica",
                     "m", "varios carriles (4.6.2.3-2)"),
            Magnitud("E", ll["E"], "m", "la menor: franja interior",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("b_e", ll["b_e"], "m", "franja del borde (4.6.2.1.4b), "
                     "sin barrera", cifras=CIFRAS_MAGNITUD),
            Magnitud("M camion / tandem",
                     f"{ll['M_camion']:.2f} / {ll['M_tandem']:.2f}", "kN·m",
                     "por carril, sin IM, viga simple (ejes a 14.0 y 4.0 ft)"),
            Magnitud("M carril", ll["M_carril"], "kN·m", "0.64 klf, w L^2/8, "
                     "sin IM (3.6.1.2.4)", cifras=CIFRAS_MAGNITUD),
            Magnitud("IM", ll["IM"], "", "Tabla 3.6.2.1-1, «All Other "
                     "Limit States»", cifras=CIFRAS_MAGNITUD),
            Magnitud("m interior / borde",
                     f"{ll['m_interior']:.2f} / {ll['m_borde']:.2f}",
                     "kN·m/m", f"LL+IM por metro; gobierna el "
                     f"{ll['gobierna']}"),
            Magnitud("t", losa.espesor_m, "m", "espesor adoptado: el primero "
                     f"de '{CRITERIO_ESPESOR}' [A] que cumple el armado "
                     f"(probados: {', '.join(f'{x:.3f}' for x in losa.espesores_probados)})",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("H - t", losa.pavimento_m, "m", f"paquete sobre la losa: "
                     f"relleno {relleno:.3f} m hasta la rasante menos t",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("w_DC / w_DW", f"{w_dc:.2f} / {w_dw:.2f}", "kPa",
                     f"gamma_c {gamma_c:g} kN/m3 · t / gamma_paquete "
                     f"{gamma_p:g} kN/m3 · (H - t)"),
            Magnitud("eta·gamma DC / DW / LL",
                     f"{f['eta'] * f['DC']:.3f} / {f['eta'] * f['DW']:.3f} / "
                     f"{f['eta'] * f['LL']:.3f}", "", "Resistencia I (Tablas "
                     "2.4.5.3.1-1 y -2; DW: superficie de rodadura)"),
            Magnitud("V_u", losa.V_u, "kN/m", f"en la cara del apoyo, a "
                     f"{ll['x_cara']:.3f} m de su eje: "
                     + ("la franja interior (el borde va en su viga)"
                        if losa.borde is not None else
                        "la mayor de las dos franjas"),
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("M_s", losa.M_s, "kN·m/m", "Servicio I",
                     cifras=CIFRAS_MAGNITUD)),
        resultado=Magnitud("M_u", losa.M_u, "kN·m/m", "centro de la luz",
                           cifras=CIFRAS_MAGNITUD),
        veredicto=Veredicto(
            tipo=TipoDeVeredicto.SIN_VEREDICTO,
            explicacion="solicitaciones; el armado las verifica (A1 a A6)"),
        nota_del_proyecto=(
            "Lecturas del proyecto: la losa de aproximacion se apoya en la "
            "cabeza de la pared exterior del marco y en el relleno, y se "
            "calcula como franja simplemente apoyada (el relleno no la "
            "sostiene entre apoyos: lado seguro si se asienta). Lleva el "
            "HL-93 completo, camion o tandem con IM mas la carga de carril, "
            "porque no es una estructura enterrada. La franja interior de "
            "4.6.2.3 ya incluye la presencia multiple (C4.6.2.3); el borde, "
            "sin barrera, lleva una linea de ruedas con m = 1.20 y la "
            "porcion de la carga de carril que cae en su ancho. La losa se "
            "arma en todo su ancho con la mayor demanda por metro. El "
            "paquete que sobra hasta la rasante pesa como superficie de "
            "rodadura (DW). Los dos lados de la obra llevan la misma losa."))


def _paso_de_los_apoyos(*, losa: DisenoLosaAproximacion, t_pared: float):
    """El paso F8.LA_APOYOS: la reaccion sobre la obra y la presion sobre
    el relleno (C3.11.6.5)."""
    return paso(
        "F8.LOSA_APROXIMACION", codigo=CODIGO_PASO_LOSA_APOYOS,
        que=("Losa de aproximacion: apoyo sobre la pared del marco y sobre "
             "el relleno"),
        formula=("R_u = eta [1.25 V_DC + 1.50 V_DW + 1.75 v_LL] en el eje "
                 "del apoyo; R_s = V_DC + V_DW + v_LL (Servicio I); q_s = "
                 "R_s / apoyo"),
        formula_cita_id="AASHTO_LRFD_9.C3.11.6.5#LOSA_APROXIMACION",
        sustitucion=(
            Magnitud("apoyo", losa.apoyo_m, "m", f"'{CRITERIO_APOYO}' [A], "
                     "en cada extremo", cifras=CIFRAS_MAGNITUD),
            Magnitud("t_pared", t_pared, "m", "pared exterior del marco, "
                     "que recibe la reaccion", cifras=CIFRAS_MAGNITUD),
            Magnitud("R_u", losa.reaccion_u_kn_m, "kN/m", "factorada, por "
                     "metro de junta", cifras=CIFRAS_MAGNITUD),
            Magnitud("R_s", losa.reaccion_s_kn_m, "kN/m", "de servicio",
                     cifras=CIFRAS_MAGNITUD)),
        resultado=Magnitud("q_s", losa.presion_relleno_kpa, "kPa",
                           "presion de servicio sobre el relleno en el "
                           "extremo libre", cifras=CIFRAS_MAGNITUD),
        veredicto=Veredicto(
            tipo=TipoDeVeredicto.SIN_VEREDICTO,
            explicacion=("reacciones que se entregan al detalle del apoyo; "
                         "el relleno se juzga por el quiebre angular")),
        nota_del_proyecto=(
            "Sobre la obra la losa descansa en la cabeza de la pared "
            "exterior, como en el diente de la cortina del estribo (Manual "
            "de Puentes 2.1.4.3.5.3), y la reaccion baja por la pared en "
            "compresion: el portico no la suma. En el relleno la presion de "
            "servicio se reporta y el apoyo se juzga por el asentamiento "
            "(quiebre angular, paso F8.LA_QUIEBRE): el estudio de suelos no "
            "da capacidad portante para el relleno de la plataforma."))


def _verificacion_del_quiebre(*, losa: DisenoLosaAproximacion,
                              asentamiento: float) -> Verificacion:
    """El quiebre angular del asentamiento del relleno (C10.5.2.2.1):
    theta = delta / L <= 0.004 rad."""
    lim = _CN.QUIEBRE_ANGULAR_MAX_RAD
    cumple = losa.quiebre_rad <= lim + TOL_UMBRAL_NORMATIVO
    cita = "AASHTO_LRFD_9.C10.5.2.2.1#LOSA_APROXIMACION"
    p = paso(
        "F8.LOSA_APROX_QUIEBRE", codigo=CODIGO_QUIEBRE,
        que=("Losa de aproximacion: quiebre angular por el asentamiento del "
             "relleno"),
        formula="theta = delta / L <= 0.004 rad",
        formula_cita_id=cita,
        sustitucion=(
            Magnitud("delta", asentamiento, "m",
                     f"'{CRITERIO_ASENTAMIENTO}' [A]",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("L", losa.luz_m, "m", "luz de la losa",
                     cifras=CIFRAS_MAGNITUD)),
        resultado=Magnitud("theta", losa.quiebre_rad, "rad",
                           "giro de la losa respecto de la obra",
                           cifras=CIFRAS_MAGNITUD),
        umbral=Umbral(descripcion="quiebre angular entre el tramo y la losa "
                                  "de aproximacion", valor=lim, unidad="rad",
                      cita_id=cita, caracter="recomendacion",
                      aplicacion=("recomendacion aplicada como umbral duro: "
                                  "controla la longitud de la losa"),
                      criterio_aplicado=CRITERIO_ASENTAMIENTO),
        veredicto=Veredicto(
            tipo=(TipoDeVeredicto.CUMPLE if cumple
                  else TipoDeVeredicto.NO_CUMPLE),
            margen=lim - losa.quiebre_rad, unidad="rad",
            explicacion=("el quiebre queda bajo el limite" if cumple else
                         "la losa es corta para el asentamiento declarado: "
                         "alargarla")),
        nota_del_proyecto=(
            "Analogia [N->] del comentario de cimentaciones: el tramo es la "
            "losa superior del marco, que no se asienta respecto del "
            "relleno, y la losa de aproximacion gira con el asentamiento "
            "de su extremo libre."))
    return Verificacion(
        cumple=cumple, numeral="AASHTO LRFD C10.5.2.2.1",
        valor_obtenido=losa.quiebre_rad, valor_admisible=lim,
        criterio_aplicado=CRITERIO_ASENTAMIENTO, codigo=CODIGO_QUIEBRE,
        paso=p)


# ---------------------------------------------------------------------------
# La viga de borde de la losa superior del marco
# ---------------------------------------------------------------------------

def requiere_viga_de_borde(relleno_m: float) -> bool:
    """C12.11.2.1: las vigas de borde solo con menos de 2.0 ft de relleno."""
    return relleno_m < (_CN.RELLENO_MIN_METODO_TUBO_CONCRETO_M
                        - TOL_UMBRAL_NORMATIVO)


def disenar_viga_de_borde(*, punto, geometria, relleno_m: float
                          ) -> Tuple[DisenoVigaBorde, tuple, tuple, tuple]:
    """
    La viga de borde de la losa superior del marco en cada extremo del
    barril (C12.11.2.1 -> 4.6.2.1.4b), con el canto de la losa (la «notional
    edge beam» de 4.6.2.1.4a): devuelve (diseño, pasos, verificaciones,
    avisos). Por cada celda, de luz l entre ejes de pared:

        E   = 96 + 1.44 S (in, ft)                       (4.6.2.10.2-1)
        b_e = min(12.0 in + E/4, E/2, 72.0 in)           (4.6.2.1.4b)
        E_span = L_T + LLDF H                            (4.6.2.10.2-2)
        M+  = [w l^2/8 + (1 + IM) m M_rueda,simple] / b_e
        M-  = [w l^2/12 + (1 + IM) m M_rueda,empotrado] / b_e
        V   = [w (l/2 - t_p/2) + (1 + IM) m V_rueda(cara)] / b_e

    con la linea de ruedas del camion y del tandem, el IM de la losa
    superior bajo la losa portante (3.6.2.2 con D_E = 0) y m = 1.20, y w el
    peso de la franja y del paquete sobre ella; se factora con eta y los
    gamma de Resistencia I y se arma por metro de la franja.
    """
    from src.modulos import M9_cabezal as M9
    g = geometria
    S = g.luz_libre_m
    ejes = g.ejes_x_m
    l = max(b - a for a, b in zip(ejes, ejes[1:]))
    t = g.t_losa_superior_m
    t_p = g.t_pared_m
    E = franja_del_marco(S)
    b_e = franja_del_borde(E)
    IM = _CN.IM_ENTERRADO_MAXIMO_PCT / 100             # literal-ok: porcentaje a fraccion (3.6.2.2 con D_E = 0)
    m = _CN.PRESENCIA_MULTIPLE_UN_CARRIL
    f = _factores()
    gamma_c, gamma_p = _gammas_de_peso()
    w_dc, w_dw = gamma_c * t * b_e, gamma_p * relleno_m * b_e
    x_cara = t_p / 2
    LLDF = _CN.LLDF_OTRAS_ALCANTARILLAS
    E_span = _CN.LARGO_NEUMATICO_M + LLDF * relleno_m
    vehiculos = (huella(ruedas(ejes_camion()), E_span),
                 huella(ruedas(ejes_tandem()), E_span))
    M_pos_ll = max(momento_maximo_simple(r, l) for r in vehiculos)
    M_neg_ll = max(momento_maximo_empotrado(r, l) for r in vehiculos)
    V_ll = max(cortante_maximo_simple(r, l, x_cara) for r in vehiculos)
    k_ll = (1 + IM) * m
    M_pos_dc, M_pos_dw = w_dc * l ** 2 / 8, w_dw * l ** 2 / 8   # literal-ok: viga simple
    M_neg_dc = w_dc * l ** 2 / 12                      # literal-ok: viga biempotrada, wL^2/12
    M_neg_dw = w_dw * l ** 2 / 12                      # literal-ok: viga biempotrada, wL^2/12
    V_dc, V_dw = w_dc * (l / 2 - x_cara), w_dw * (l / 2 - x_cara)

    def factorado(dc, dw, ll):
        return f["eta"] * (f["DC"] * dc + f["DW"] * dw + f["LL"] * k_ll * ll)

    M_pos = factorado(M_pos_dc, M_pos_dw, M_pos_ll) / b_e
    M_neg = factorado(M_neg_dc, M_neg_dw, M_neg_ll) / b_e
    V_u = factorado(V_dc, V_dw, V_ll) / b_e
    Ms_pos = (M_pos_dc + M_pos_dw + k_ll * M_pos_ll) / b_e
    Ms_neg = (M_neg_dc + M_neg_dw + k_ll * M_neg_ll) / b_e
    armados = []
    for clave, cara, desc, M_u, M_s in (
            (SECCION_VIGA_BORDE_CENTRO, CARA_INTERIOR,
             "viga de borde: centro de la luz (apoyos simples)", M_pos,
             Ms_pos),
            (SECCION_VIGA_BORDE_APOYO, CARA_EXTERIOR,
             "viga de borde: cara del apoyo (apoyos empotrados)", M_neg,
             Ms_neg)):
        armados.append(M9.diseno_flexion_corte(
            solicitaciones=(_solicitacion(COMBINACION_VIGA, M_u, V_u),),
            espesor=t, elemento=ELEMENTO_VIGA_BORDE, clave=f"{clave}.{cara}",
            seccion=desc, cara=cara, es_zapata=True, momento_servicio=M_s,
            ancho_seccion=b_e, regimen=REGIMEN_VIGA, id_punto=punto.id))
    largo = ejes[-1] + t_p
    viga = DisenoVigaBorde(
        ancho_m=b_e, canto_m=t, luz_m=l, franja_interior_m=E, largo_m=largo,
        M_u_positivo=M_pos, M_u_negativo=M_neg, V_u=V_u,
        armado_positivo=armados[0], armado_negativo=armados[1])
    p = paso(
        "F8.VIGA_BORDE", codigo=CODIGO_PASO_VIGA_BORDE,
        que=("Viga de borde de la losa superior del marco en los extremos "
             "del barril: franja, cargas y esfuerzos por metro"),
        formula=("E = 96 + 1.44 S (in, ft); b_e = min(12.0 in + E/4, E/2, "
                 "72.0 in); M+ = eta[1.25 w_DC l^2/8 + 1.50 w_DW l^2/8 + "
                 "1.75 (1 + IM) m M_rueda,simple]/b_e; M- con l^2/12 y el "
                 "extremo empotrado; V en la cara de la pared"),
        formula_cita_id="AASHTO_LRFD_9.4.6.2.1.4b#ANCHO",
        citas_textuales=("AASHTO_LRFD_9.C12.11.2.1#VIGAS_DE_BORDE",
                         "AASHTO_LRFD_9.C12.11.2.1#EXTREMOS",
                         "AASHTO_LRFD_9.C12.11.2.1#SOLO_SOMERO",
                         "AASHTO_LRFD_9.4.6.2.1.4b#UNA_LINEA",
                         "MP2018.2.6.4.2.1.4b",
                         "AASHTO_LRFD_9.4.6.2.1.6#FRANJAS",
                         "AASHTO_LRFD_9.4.6.2.10.2#FRANJA",
                         "AASHTO_LRFD_9.4.6.2.10.2#UN_CARRIL",
                         "AASHTO_LRFD_9.T3.6.1.2.6a-1",
                         "AASHTO_LRFD_9.5.12.7.3#SOMERO",
                         "MP.2.4.3.2.2.2", "MP.2.4.3.2.2.3",
                         "MP.2.4.3.3.2", "MP.2.4.3.2.2.6"),
        sustitucion=(
            Magnitud("H_total", relleno_m, "m", "relleno hasta la rasante, "
                     f"menor que 2.0 ft = "
                     f"{_CN.RELLENO_MIN_METODO_TUBO_CONCRETO_M:.4f} m: "
                     "C12.11.2.1 pide la viga", cifras=CIFRAS_MAGNITUD),
            Magnitud("S / l", f"{S:.3f} / {l:.3f}", "m", "luz libre de la "
                     "celda / luz entre ejes de pared (4.6.2.1.6)"),
            Magnitud("E", E, "m", "franja de la losa superior (4.6.2.10.2-1)",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("b_e", b_e, "m", "franja del borde, sin barrera "
                     "(4.6.2.1.4b)", cifras=CIFRAS_MAGNITUD),
            Magnitud("t", t, "m", "canto de la losa superior: la viga no "
                     "engruesa la losa", cifras=CIFRAS_MAGNITUD),
            Magnitud("E_span", E_span, "m", "L_T + LLDF H (Eq. "
                     "4.6.2.10.2-2; LLDF de la Tabla 3.6.1.2.6a-1, «All other "
                     "culverts»): la rueda se reparte paralela al vano, como "
                     "en el portico", cifras=CIFRAS_MAGNITUD),
            Magnitud("(1 + IM) m", k_ll, "", f"IM {IM:.2f} (3.6.2.2 con D_E "
                     "= 0, como el portico bajo la losa portante), m 1.20",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("M rueda simple / empotrado",
                     f"{M_pos_ll:.2f} / {M_neg_ll:.2f}", "kN·m",
                     "linea de ruedas del camion o del tandem repartida en "
                     "E_span, sin IM"),
            Magnitud("V rueda", V_ll, "kN", "en la cara de la pared",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("w_DC / w_DW", f"{w_dc:.2f} / {w_dw:.2f}", "kN/m",
                     "franja de losa / paquete sobre ella, en b_e"),
            Magnitud("M_u+ / M_u-", f"{M_pos:.2f} / {M_neg:.2f}", "kN·m/m",
                     "por metro de la franja"),
            Magnitud("V_u", V_u, "kN/m", "por metro de la franja",
                     cifras=CIFRAS_MAGNITUD)),
        resultado=Magnitud("M_u", max(M_pos, M_neg), "kN·m/m",
                           "el mayor de la viga de borde",
                           cifras=CIFRAS_MAGNITUD),
        veredicto=Veredicto(
            tipo=TipoDeVeredicto.SIN_VEREDICTO,
            explicacion="solicitaciones; el armado las verifica (A1 a A6)"),
        nota_del_proyecto=(
            "Lecturas del proyecto: el barril es vaciado en sitio y la "
            "rueda pasa por sus extremos (la losa superior es la del "
            "pavimento), de modo que la vineta de los extremos de "
            "C12.11.2.1 rige; la viga es la franja del borde con el canto "
            "de la losa (4.6.2.1.4a) y su acero reemplaza al del portico en "
            "esa franja. El portico es monolitico: el momento positivo se "
            "toma con apoyos simples y el negativo con apoyos empotrados, "
            "las dos cotas del lado seguro (4.6.2.1.6). El paquete sobre la "
            "franja pesa como superficie de rodadura (DW). No se diseñan "
            "las juntas de dilatacion del barril (la segunda vineta): la "
            "obra no las declara."))
    verificaciones = tuple(v for a in armados for v in a.verificaciones)
    pasos = (p,) + tuple(x for a in armados for x in a.pasos)
    avisos = []
    for a in armados:
        avisos.extend(x for x in a.avisos if x not in avisos)
    if not all(v.cumple for v in verificaciones):
        avisos.append(
            f"Viga de borde de {punto.id}: con el canto de la losa superior "
            f"({t:.3f} m) la franja del borde no cumple su armado; engrosar "
            "el extremo del barril o armar estribos (no se diseñan)")
    return viga, pasos, verificaciones, tuple(avisos)


def _paso_sin_viga(relleno_m: float):
    """El paso que dice por que la viga de borde no se diseña."""
    return paso(
        "F8.VIGA_BORDE", codigo=CODIGO_PASO_VIGA_BORDE,
        que="Viga de borde de la losa superior del marco: no se requiere",
        formula="H_total < 2.0 ft  (C12.11.2.1)",
        formula_cita_id="AASHTO_LRFD_9.C12.11.2.1#SOLO_SOMERO",
        sustitucion=(Magnitud("H_total", relleno_m, "m",
                              "relleno hasta la rasante (el minimo del "
                              "perfil, si lo hay)", cifras=CIFRAS_MAGNITUD),),
        resultado=Magnitud("2.0 ft", _CN.RELLENO_MIN_METODO_TUBO_CONCRETO_M,
                           "m", "el relleno lo alcanza: la rueda llega "
                           "repartida", cifras=CIFRAS_MAGNITUD),
        veredicto=Veredicto(
            tipo=TipoDeVeredicto.SIN_VEREDICTO,
            explicacion="las vigas de borde solo rigen con menos de 2.0 ft"),
        nota_del_proyecto=(
            "C12.11.2.1: «The edge beam provisions are only applicable for "
            "culverts with less than 2.0 ft of fill». Con la losa portante y "
            "2.0 ft o mas de paquete hasta la rasante, la losa superior se "
            "arma con la carga repartida de 3.6.1.2.6 y no lleva viga."))


# ---------------------------------------------------------------------------
# La losa portante entera
# ---------------------------------------------------------------------------

def disenar_losa_portante(*, punto, portico, relleno_m: float
                          ) -> DisenoLosaPortante:
    """
    Lo que la losa portante exige (Fase 8, a expediente): las dos losas de
    aproximacion (`disenar_losa_aproximacion`) y, con menos de 2.0 ft de
    relleno, las vigas de borde de los dos extremos del barril
    (`disenar_viga_de_borde`). `portico` es el `DisenoPortico` del marco (su
    geometria); `relleno_m`, el H_total de la Fase 8.
    """
    from src.modulos import M9_cabezal as M9
    g = portico.geometria
    losa, p_losa, v_losa, a_losa = disenar_losa_aproximacion(
        punto=punto, relleno_m=relleno_m, t_pared_m=g.t_pared_m)
    viga, p_viga, v_viga, a_viga = None, (_paso_sin_viga(relleno_m),), (), ()
    if requiere_viga_de_borde(relleno_m):
        viga, p_viga, v_viga, a_viga = disenar_viga_de_borde(
            punto=punto, geometria=g, relleno_m=relleno_m)
    mat = M9.materiales_del_armado()
    avisos = list(a_losa)
    avisos.extend(a for a in a_viga if a not in avisos)
    return DisenoLosaPortante(
        id_punto=punto.id, losa=losa, viga_borde=viga, relleno_m=relleno_m,
        fc_mpa=mat["fc"], fy_mpa=mat["fy"],
        verificaciones=tuple(v_losa) + tuple(v_viga),
        pasos=tuple(p_losa) + tuple(p_viga), avisos=tuple(avisos))
