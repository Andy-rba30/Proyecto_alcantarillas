"""
tests/test_cierre_c2_metrados.py
================================
Cierre C2 (informe de la auditoria del cierre, seccion 4.A): lo que hasta el
cierre salia «no medido» en la Fase 11 SE MIDE --el relleno para estructuras
(502.A), la cama del marco, el reemplazo bajo el conducto que manda el
estudio de suelos y el revestimiento del talud de la entrada--, y el cierre
C3: la losa de entrega y su dentellon no se cruzan.

Los numeros esperados se escriben A MANO, con la regla de medicion de cada
renglon, sobre la geometria de prueba de `tests/test_M12_metrados.py` (un
tubo de 1.00 m de pared 0.10 m entre dos cabezales a 12 m) y un marco de
1.50 x 0.90 m de pared 0.20 m sobre los mismos cabezales.
"""

import math
from types import SimpleNamespace

import pytest

from src import criterios_adoptados as ca
from src import datos_sitio as ds
from src.modelos import (CriterioPendienteError, FormaSeccion,
                         MetodoNoEvaluableError, PARTIDA_ESPECIAL,
                         SeccionCircular, SeccionRectangular, TipoMaterial)
from src.modulos import M12_metrados as M12
from tests.test_M12_metrados import (D, L_MET, SOLERA_E, SOLERA_S, T,
                                     _cabezal, _material, _punto)

TOL = 1e-6

BC = D + 2 * T                     # 1.20 m
R = BC / 2
A_EXT = math.pi * BC ** 2 / 4
X_A, X_B = 0.3 + 1.5, L_MET - 0.3 - 1.5   # bordes de los talones
L_Z = X_B - X_A                    # 8.40 m
E_R, S_R = 0.60, 0.50              # el reemplazo del estudio de suelos
B_M, H_M, T_M = 1.5, 0.9, 0.20     # el marco de prueba
BC_M = B_M + 2 * T_M               # 1.90 m


def _cotas(**kw):
    datos = dict(material=_material(), seccion=SeccionCircular(D=D),
                 celdas=1, espesor=T, cabezal=_cabezal(),
                 cota_solera_entrada=SOLERA_E, cota_solera_salida=SOLERA_S)
    datos.update(kw)
    return datos


def _marco():
    return dict(material=_material(forma=FormaSeccion.RECTANGULAR),
                seccion=SeccionRectangular(B=B_M, H=H_M), espesor=T_M)


def _por_rubro(renglones):
    return {r.rubro: r for r in renglones}


def _positiva(d0, d1, L):
    """∫ max(0, d) con d lineal, escrita aparte de `M12.integral_positiva`."""
    if d0 >= 0 and d1 >= 0:
        return (d0 + d1) / 2 * L
    if d0 <= 0 and d1 <= 0:
        return 0.0
    p, n = (d0, d1) if d0 > 0 else (d1, d0)
    return p * (L * p / (p - n)) / 2


def _segmento(h):
    """Area de un segmento circular de altura h en el tubo exterior."""
    return (R * R * math.acos((R - h) / R)
            - (R - h) * math.sqrt(2 * R * h - h * h))


# ===========================================================================
# Los datos que el metrado lee: dos [S], el [N→] de la cama del marco
# ===========================================================================

def test_el_reemplazo_es_el_del_estudio_de_suelos():
    assert M12.reemplazo_bajo_el_conducto() == pytest.approx((E_R, S_R),
                                                             abs=TOL)
    assert ds.DATOS_SITIO[M12.DATO_ESPESOR_REEMPLAZO].etiqueta == "S"


def test_la_cama_del_marco_es_la_del_tubo_de_concreto_por_analogia():
    cama = M12.cama_del_marco()
    assert cama["espesor_m"] == pytest.approx(0.15, abs=TOL)
    assert cama["sobreancho_m"] == pytest.approx(0.60, abs=TOL)
    assert ca.CRITERIOS[M12.CRITERIO_CAMA_MARCO].etiqueta == "N->"


def test_solo_queda_no_medida_la_distribucion_del_marco():
    assert set(M12.RENGLONES_NO_MEDIDOS) == {M12.NO_MEDIDO_DISTRIBUCION}


# ===========================================================================
# La zanja que comparten la excavacion, la cama, el reemplazo y el relleno
# ===========================================================================

def test_la_zanja_del_tubo_no_cambia():
    z = M12.zanja_del_conducto(**_cotas())
    assert z.W == pytest.approx(BC + 0.60, abs=TOL)
    assert z.cama == pytest.approx(0.15, abs=TOL)
    assert z.L_zanja == pytest.approx(L_Z, abs=TOL)
    # fondo EXTERIOR del tubo en el borde del talon de entrada
    assert z.fondo_a == pytest.approx(SOLERA_E - T - 0.01 * X_A, abs=TOL)
    assert z.area_exterior == pytest.approx(A_EXT, abs=TOL)


def test_la_zanja_del_marco_se_ensancha_a_su_cama_y_baja_por_ella():
    """Sin sobreancho declarado (s = 0): W = Bc + max(0, 0.60) y el fondo
    de la zanja 0.15 m bajo el fondo exterior del marco."""
    z = M12.zanja_del_conducto(**_cotas(**_marco()))
    assert z.W == pytest.approx(BC_M + 0.60, abs=TOL)
    assert z.cama == pytest.approx(0.15, abs=TOL)
    assert z.cita_cama == M12.CITA_CAMA_MARCO
    assert z.canto_exterior == pytest.approx(H_M + 2 * T_M, abs=TOL)


def test_el_area_del_conducto_bajo_un_plano():
    sec = SeccionCircular(D=D)
    assert M12.area_del_conducto_bajo(sec, T, 1, 0.3) == pytest.approx(
        _segmento(0.3), abs=TOL)
    assert M12.area_del_conducto_bajo(sec, T, 1, 5.0) == pytest.approx(
        A_EXT, abs=TOL)
    assert M12.area_del_conducto_bajo(sec, T, 1, -1.0) == pytest.approx(
        0.0, abs=TOL)
    marco = SeccionRectangular(B=B_M, H=H_M)
    assert M12.area_del_conducto_bajo(marco, T_M, 1, 0.5) == pytest.approx(
        BC_M * 0.5, abs=TOL)


# ===========================================================================
# Cama del marco y reemplazo (11.10, 11.11)
# ===========================================================================

def test_en_el_tubo_solo_el_reemplazo():
    """La cama del tubo la paga su partida (paso 11.1): solo el reemplazo,
    (Bc + 2·0.50)·0.60·L_zanja."""
    r = _por_rubro(M12.renglones_cama_y_reemplazo(**_cotas()))
    assert set(r) == {"reemplazo"}
    esperado = (BC + 2 * S_R) * E_R * L_Z
    assert r["reemplazo"].cantidad == pytest.approx(esperado, abs=TOL)
    assert r["reemplazo"].etiqueta_partida == PARTIDA_ESPECIAL
    assert r["reemplazo"].paso.fundamento_id == "F11.REEMPLAZO"


def test_en_el_marco_la_cama_y_el_reemplazo():
    r = _por_rubro(M12.renglones_cama_y_reemplazo(**_cotas(**_marco())))
    assert r["cama del marco"].cantidad == pytest.approx(
        (BC_M + 0.60) * 0.15 * L_Z, abs=TOL)
    assert r["reemplazo"].cantidad == pytest.approx(
        (BC_M + 2 * S_R) * E_R * L_Z, abs=TOL)
    assert r["cama del marco"].paso.fundamento_id == "F11.CAMA"


def test_la_excavacion_del_reemplazo_a_mano():
    """
    El fondo de la zanja del tubo baja 0.15 bajo el fondo exterior; su
    profundidad d(x) = 0.35 - (1/12 - 0.01)·x (`test_zanja_del_conducto_a_
    mano`). El reemplazo se excava de d a d + 0.60 con su ancho, Bc + 1.00:
        V = W_r·[∫max(0, d + 0.60) - ∫max(0, d)]
    Con el freatico a 99.85 - 0.40 = 99.45 msnm, el terreno lo corta en x =
    6.6: hasta ahi va bajo agua d + 0.60 menos lo que hay sobre el (de 0.418
    a 0.466 m), y despues d + 0.60 entero (de 0.466 a 0.202).
    """
    p = 1 / 12 - 0.01
    d_a, d_b = 0.35 - p * X_A, 0.35 - p * X_B
    W_r = BC + 2 * S_R
    V = W_r * (_positiva(d_a + E_R, d_b + E_R, L_Z) - _positiva(d_a, d_b, L_Z))
    V_agua = W_r * ((0.418 + 0.466) / 2 * 4.8 + (0.466 + 0.202) / 2 * 3.6)
    r = {x.elemento: x for x in M12.renglones_excavacion(
        punto=_punto(NF_profundidad_m=0.40), **_cotas())}
    seco = r["reemplazo bajo el conducto, en seco"]
    agua = r["reemplazo bajo el conducto, bajo agua (bajo el nivel "
             "freatico)"]
    assert seco.cantidad == pytest.approx(V - V_agua, abs=TOL)
    assert agua.cantidad == pytest.approx(V_agua, abs=TOL)
    assert (seco.partida, agua.partida) == ("501.C", "501.D")


# ===========================================================================
# Relleno para estructuras (11.9, 502.A)
# ===========================================================================

def _punto_relleno(subrasante=103.0, perfil=None, esviaje=0.0):
    return _punto(cota_subrasante=subrasante, esviaje_grados=esviaje,
                  opciones=SimpleNamespace(perfil_via=perfil))


BORDILLO = 0.15                    # el de la regla de archivo del cabezal


def _coronar(cab, entrada, salida):
    """Coronacion de cada cabezal y el relleno que retiene, 0.15 m debajo
    (lo que la Fase 9 pone en `cota_relleno_retenido`)."""
    for g, c in ((cab.entrada, entrada), (cab.salida, salida)):
        g.cota_coronacion, g.cota_relleno_retenido = c, c - BORDILLO
    return cab


def _relleno(h_s=0.30, subrasante=103.0, perfil=None, esviaje=0.0,
             coronacion=(99.0 + 0.4 + 2.0, 98.0 + 0.4 + 2.0), **kw):
    cab = _coronar(_cabezal(), *coronacion)
    ca.establecer_valor_dinamico(M12.CRITERIO_RELLENO_SOBRE_CLAVE, h_s)
    try:
        return M12.renglones_relleno_estructuras(
            punto=_punto_relleno(subrasante, perfil, esviaje),
            **_cotas(cabezal=cab, **kw))
    finally:
        ca.quitar_valor_dinamico(M12.CRITERIO_RELLENO_SOBRE_CLAVE)


def test_sin_declarar_la_linea_sobre_la_clave_el_relleno_se_detiene():
    with pytest.raises(CriterioPendienteError):
        M12.renglones_relleno_estructuras(
            punto=_punto_relleno(),
            **_cotas(cabezal=_coronar(_cabezal(), 101.4, 101.0)))


def test_relleno_del_tubo_a_mano():
    """
    Con la subrasante alta y los cabezales altos (el talud de cada extremo
    no llega a cortar), el tope es la clave exterior + 0.30 en toda la
    zanja, y el relleno sube del fondo exterior una altura constante,
    Bc + 0.30 = 1.50 m (el terreno queda siempre debajo):
        zanja = W·1.50·L_zanja - A_ext·L_zanja
    Cabezal de entrada (sin aleros, pie 100.0, talon 1.5, sin sobreancho):
        excavacion  3.0·1.8·1.0 = 5.40
        estructura  zapata 3.0·0.4·1.8 + fuste 1.8·0.3·0.6
                    + segmento del tubo bajo el pie · talon
        trasdos     1.5·(1.8·(101.25 - 100.0) - (A_ext - segmento)), hasta
                    el relleno retenido (101.40 - bordillo de 0.15; segunda
                    auditoria Fable, m-11), no hasta la coronacion
    El fondo exterior en el borde del talon es 99.80 - 0.01·1.8.
    """
    r = _relleno(coronacion=(101.4, 101.0))
    (renglon,) = r
    partes = dict(renglon.desglose)
    zanja = (BC + 0.60) * (BC + 0.30) * L_Z - A_EXT * L_Z
    assert partes[M12.PARTE_RELLENO_CONDUCTO] == pytest.approx(zanja,
                                                                  abs=TOL)
    bajo = _segmento(100.0 - (SOLERA_E - T - 0.01 * X_A))
    cim = 5.40 - (3.0 * 0.4 * 1.8 + 1.8 * 0.3 * 0.6 + bajo * 1.5)
    assert partes["cimientos del cabezal de entrada"] == pytest.approx(
        cim, abs=TOL)
    tras = 1.5 * (1.8 * (101.4 - BORDILLO - 100.0) - (A_EXT - bajo))
    assert partes["trasdos del cabezal de entrada"] == pytest.approx(
        tras, abs=TOL)
    assert renglon.cantidad == pytest.approx(sum(partes.values()), abs=TOL)
    assert (renglon.partida, renglon.unidad) == ("502.A", "m3")
    assert renglon.paso.fundamento_id == "F11.RELLENO"


def test_la_subrasante_corta_el_prisma_y_nunca_baja_de_la_clave():
    """Con la subrasante a 101.1 msnm el tope es min(clave + 0.30, 101.1),
    que corta el prisma; con h_s = 0 el tope es la clave misma."""
    alto = dict(_relleno()[0].desglose)[M12.PARTE_RELLENO_CONDUCTO]
    cortado = dict(_relleno(subrasante=101.1)[0].desglose)[
        M12.PARTE_RELLENO_CONDUCTO]
    assert cortado < alto
    a_ras = dict(_relleno(h_s=0.0)[0].desglose)[M12.PARTE_RELLENO_CONDUCTO]
    assert a_ras == pytest.approx(
        (BC + 0.60) * BC * L_Z - A_EXT * L_Z, abs=TOL)


def test_la_integral_lineal_a_trozos_es_exacta():
    """max(x, 1 - x) en [0, 1]: dos trapecios que se cortan en 0.5, 0.75."""
    f = lambda x: max(x, 1 - x)   # noqa: E731
    assert M12._integral_lineal_a_trozos(
        f, ((0.0, 1.0), (1.0, 0.0)), 1.0) == pytest.approx(0.75, abs=TOL)


# ===========================================================================
# Revestimiento del talud de la entrada (11.12)
# ===========================================================================

PROTECCION = SimpleNamespace(revestimiento="emboquillado de piedra",
                             elementos=("piso entre aleros",
                                        "talud del terraplen"))
REV = {"ancho_franja_m": 1.0, "espesor_m": 0.20,
       "resguardo_sobre_hw_m": 0.30}


def _revestimiento(cabezal=None, HW=1.2):
    ca.establecer_valor_dinamico(M12.CRITERIO_REVESTIMIENTO_ENTRADA, REV)
    try:
        return M12.renglones_revestimiento_entrada(
            proteccion_entrada=PROTECCION, cabezal=cabezal or _cabezal(),
            HW=HW)
    finally:
        ca.quitar_valor_dinamico(M12.CRITERIO_REVESTIMIENTO_ENTRADA)


def test_revestimiento_a_mano():
    """V = 2·a·(HW + r)·sqrt(1 + talud²)·e, el piso es la losa (11.6)."""
    talud = ca.valor(M12.CRITERIO_TALUD_TERRAPLEN)
    (r,) = _revestimiento()
    esperado = 2 * 1.0 * (1.2 + 0.30) * math.sqrt(1 + talud ** 2) * 0.20
    assert r.cantidad == pytest.approx(esperado, abs=TOL)
    assert r.etiqueta_partida == PARTIDA_ESPECIAL
    assert r.paso.fundamento_id == "F11.REVESTIMIENTO"


def test_con_caja_de_entrada_no_hay_revestimiento():
    cab = _cabezal()
    cab.caja_entrada = SimpleNamespace()
    assert _revestimiento(cabezal=cab) == ()


def test_sin_losa_de_entrega_el_piso_no_tiene_dimensiones():
    cab = _cabezal()
    cab.entrada.losa = None
    with pytest.raises(MetodoNoEvaluableError):
        _revestimiento(cabezal=cab)


def test_sin_declarar_el_revestimiento_se_detiene():
    with pytest.raises(CriterioPendienteError):
        M12.renglones_revestimiento_entrada(
            proteccion_entrada=PROTECCION, cabezal=_cabezal(), HW=1.2)


# ===========================================================================
# Cierre C3, corregido por la segunda auditoria Fable (M-07): la losa de
# entrega tiene la cara superior en la solera y el dentellon la cruza
# ===========================================================================

def _losa_en_la_solera(terreno, solera):
    """El cabezal de prueba con la losa de entrada sobre `terreno` y la
    cara superior en `solera`."""
    cab = _cabezal()
    lo = cab.entrada.losa
    lo.cota_terreno, lo.cota_cara_superior = terreno, solera
    lo.cota_base_dentellon = terreno - lo.profundidad_dentellon
    return cab


def test_con_el_terreno_en_la_solera_el_dentellon_es_b_d_por_h_d_menos_e():
    """
    Las entradas de la corrida: el terreno del pie a la cota de la solera.
    La losa, con la cara superior en la solera, entra en el terreno su
    espesor; el dentellon sigue bajando 0.80 m desde el terreno (la cota
    «0.80 min.» de la Lamina Nº 04, que no cambia), y su concreto propio es
    el que queda bajo la losa:

        V = e·A_losa + b_d·(h_d - e)·ancho      cajeo = A_losa·e  (501)

    Antes se sumaba b_d·h_d·ancho con la losa sobre el terreno: la losa
    quedaba 0.30 m sobre la boca.
    """
    cab = _losa_en_la_solera(100.0, 100.0)
    ca.establecer_valor_dinamico(M12.CRITERIO_CLASE_LOSA, "E")
    try:
        renglones = M12.renglones_losa_entrega(cabezal=cab)
    finally:
        ca.quitar_valor_dinamico(M12.CRITERIO_CLASE_LOSA)
    entrada = next(r for r in renglones if "entrada" in r.elemento)
    # entrada sin aleros: ancho 1.8 en toda la losa de 1.5 m
    esperado = 0.30 * 1.8 * 1.5 + 0.40 * (0.80 - 0.30) * 1.8
    assert entrada.cantidad == pytest.approx(esperado, abs=TOL)
    assert dict(entrada.desglose)["dentellon"] == pytest.approx(
        0.40 * 0.50 * 1.8, abs=TOL)
    assert M12.NOTA_LOSA_Y_DENTELLON_SIN_CRUCE in \
        entrada.paso.nota_del_proyecto
    assert M12.cortes_de_la_losa(cab.entrada.losa) == pytest.approx(
        (0.30, 0.50, 0.50), abs=TOL)


def test_el_cajeo_de_la_losa_va_a_la_excavacion_y_el_dentellon_debajo():
    """Con el terreno en la solera: cajeo 1.8·1.5·0.30 = 0.81 m3 y la zanja
    del dentellon bajo el, 0.4·1.8·0.50 = 0.36 m3; la zapata, 3.0·1.8·1.0.
    Es lo mismo que la zanja de 0.80 m del dentellon de antes mas el cajeo
    de la losa fuera del dentellon."""
    cab = _losa_en_la_solera(100.0, 100.0)
    r = {x.elemento: x for x in M12.renglones_excavacion(
        punto=_punto(NF_profundidad_m=5.0), material=_material(),
        seccion=SeccionCircular(D=D), celdas=1, espesor=T, cabezal=cab,
        cota_solera_entrada=SOLERA_E, cota_solera_salida=SOLERA_S)}
    seco = r["cimientos del cabezal de entrada, en seco"]
    assert seco.cantidad == pytest.approx(5.40 + 0.81 + 0.36, abs=TOL)
    assert seco.cantidad == pytest.approx(
        5.40 + 0.4 * 1.8 * 0.80 + (1.8 * 1.5 - 0.4 * 1.8) * 0.30, abs=TOL)


def test_sin_longitud_entre_cabezales_la_zanja_se_detiene_con_su_motivo():
    """Sin `longitud_metrado` (Fase 9 sin cerrar) la zanja que comparten el
    relleno, la cama y el reemplazo no tiene bordes: DatoFaltanteError, que
    el servicio convierte en el bloqueo del renglon, y no un TypeError que
    tumba la corrida (lo destapo el anexo de sensibilidad)."""
    from src.modelos import DatoFaltanteError
    cab = _cabezal()
    cab.longitud_metrado = None
    cab.motivo_sin_longitud = "la Fase 9 no cerro"
    with pytest.raises(DatoFaltanteError, match="longitud_metrado"):
        M12.zanja_del_conducto(**_cotas(cabezal=cab))
