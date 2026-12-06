"""
--- paso 4 --- La caja de entrada como tipo de embocadura de la obra
(`caja_entrada_del_punto`, `OpcionesDeObra.caja_entrada`).

  1. El modelo (`CajaEntrada`, `IngresoACaja`) y el dato externo.
  2. La hidraulica: vertedero u orificio sobre el borde (HEC-22 7.3), el
     conducto dentro y el nivel aguas arriba, el mayor (M4); V4, V5 y el
     tamizado con ese nivel o con el del conducto segun la alimentacion, y
     CAJA.INGRESO (M5); la caida dentro de la caja (M6, HEC-14 11.1.3).
  3. La estructura: la pared en voladizo y la losa de fondo (M9).
  4. El metrado de la caja en lugar del cabezal de entrada (M12).
  5. La longitud declarada es la de metrado del barril (M9, paso 9.0.5).
"""

import math
from dataclasses import replace
from types import SimpleNamespace

import pytest

from src.constantes_fisicas import G, GAMMA_AGUA_KN_M3
from src.constantes_normativas import (HEC22_CO_PUNTO_BAJO,
                                       HEC22_CW_PUNTO_BAJO)
from src.modelos import (ALIMENTACION_CANAL_REVESTIDO, ALIMENTACION_TERRENO,
                         CajaEntrada, DatoInvalidoError, INGRESO_POR_EL_CONDUCTO,
                         INGRESO_POR_ORIFICIO, INGRESO_POR_VERTEDERO,
                         IngresoACaja, MetodoLongitud, MetodoNoEvaluableError)
from src.modulos import M4_control as M4
from src.modulos import M5_verificaciones as M5
from src.modulos import M6_proteccion as M6
from src.modulos import M9_cabezal as M9
from src.modulos import M12_metrados as M12
from src.modulos.M7_geometria import longitud_declarada
from tests.apoyo.aproximacion import ABS_CERO, REL_TRANSPORTE
from tests.apoyo.criterios import declarados
from tests.test_M7_geometria import _punto, _resultado

FONDO = 42.10


def _caja(**cambios) -> CajaEntrada:
    base = dict(cota_borde=43.0, ancho_interior_m=1.5, largo_interior_m=1.5,
                alimentacion=ALIMENTACION_TERRENO, espesor_m=0.2)
    base.update(cambios)
    return CajaEntrada(**base)


def _con_caja(caja=None, **cambios_punto):
    p = _punto(cota_fondo_entrada=FONDO, **cambios_punto)
    return replace(p, opciones=replace(p.opciones,
                                       caja_entrada=caja or _caja()))


def _dw(Q, P):
    """HEC-22 Ec. 7.14 despejada, escrita aparte del codigo."""
    return (Q / (HEC22_CW_PUNTO_BAJO * math.sqrt(2 * G) * P)) ** (2 / 3)


def _do(Q, A):
    """HEC-22 Ec. 7.15 despejada."""
    return (Q / (HEC22_CO_PUNTO_BAJO * A)) ** 2 / (2 * G)


# ===========================================================================
# 1. El modelo y el dato externo
# ===========================================================================

def test_la_cresta_por_omision_son_tres_lados_y_se_puede_declarar():
    c = _caja(ancho_interior_m=2.0, largo_interior_m=1.5)
    assert c.perimetro == pytest.approx(2.0 + 2 * 1.5, abs=ABS_CERO)
    assert c.area_abierta == pytest.approx(3.0, abs=ABS_CERO)
    assert _caja(perimetro_vertedero_m=5.1).perimetro == pytest.approx(
        5.1, abs=ABS_CERO)


def test_el_ingreso_dice_su_tirante_y_si_la_caja_queda_ahogada():
    i = IngresoACaja(Q=1.0, d_vertedero_m=0.2, d_orificio_m=0.3,
                     cota_borde=43.0, cota_fondo=FONDO, HW_conducto=1.0,
                     nivel_caja=43.1, nivel_aguas_arriba=43.3,
                     gobierna=INGRESO_POR_ORIFICIO)
    assert i.d_ingreso_m == pytest.approx(0.3, abs=ABS_CERO)
    assert i.ahogada
    assert not replace(i, nivel_caja=42.9).ahogada


def test_la_caja_se_valida_y_vuelve_caja_entrada():
    from src.servicio import validar_caja_entrada
    c = validar_caja_entrada({
        "cota_borde_msnm": 14.5, "ancho_interior_m": 1.5,
        "largo_interior_m": 1.5, "alimentacion": "canal_revestido",
        "espesor_m": 0.2, "perimetro_vertedero_m": 5.1,
        "fuente": "propuesta §6.3"}, "prueba")
    assert isinstance(c, CajaEntrada)
    assert c.alimentacion == ALIMENTACION_CANAL_REVESTIDO
    assert c.perimetro == pytest.approx(5.1, abs=ABS_CERO)
    assert c.fuente == "propuesta §6.3"


_BUENA = {"cota_borde_msnm": 14.5, "ancho_interior_m": 1.5,
          "largo_interior_m": 1.5, "alimentacion": "terreno",
          "espesor_m": 0.2}


@pytest.mark.parametrize("cambio", [
    {"cota_borde_msnm": None}, {"ancho_interior_m": 0.0},
    {"largo_interior_m": -1.0}, {"espesor_m": float("nan")},
    {"alimentacion": "tuberia"}, {"perimetro_vertedero_m": 0.0},
    # la cresta no pasa el contorno libre, 2 (1.5 + 1.5) = 6.0 m
    {"perimetro_vertedero_m": 6.5},
    {"fuente": 3}, {"desconocido": 1.0}, {"ancho_interior_m": True},
    {"cota_borde_msnm": "14.5"}])
def test_la_caja_mal_formada_se_rechaza(cambio):
    from src.servicio import validar_caja_entrada
    bruto = dict(_BUENA)
    for k, v in cambio.items():
        if v is None:
            bruto.pop(k)
        else:
            bruto[k] = v
    with pytest.raises(DatoInvalidoError):
        validar_caja_entrada(bruto, "prueba")


def test_la_caja_que_no_es_un_objeto_se_rechaza():
    from src.servicio import validar_caja_entrada
    with pytest.raises(DatoInvalidoError):
        validar_caja_entrada([14.5, 1.5], "prueba")


def test_la_clave_es_un_objeto_opcional_con_via_alterna():
    from src import servicio
    assert servicio.CLAVE_CAJA_ENTRADA in servicio.CLAVES_EXTERNAS
    assert servicio.CLAVE_CAJA_ENTRADA in servicio.CLAVES_OBJETO
    assert servicio.CLAVE_CAJA_ENTRADA in servicio.EXTERNOS_CON_VIA_ALTERNA


# ===========================================================================
# 2. La hidraulica
# ===========================================================================

def test_con_poco_tirante_gobierna_el_vertedero():
    """Q = 1.0, P = 1.5 + 2(1.5) = 4.5 m: d_w = 0.2639 m; d_o = 0.0224 m."""
    i = M4.ingreso_a_la_caja(caja=_caja(), Q=1.0, cota_fondo=FONDO, HW=0.5)
    assert i.d_vertedero_m == pytest.approx(_dw(1.0, 4.5), rel=REL_TRANSPORTE)
    assert i.d_orificio_m == pytest.approx(_do(1.0, 2.25), rel=REL_TRANSPORTE)
    assert i.gobierna == INGRESO_POR_VERTEDERO
    assert i.nivel_aguas_arriba == pytest.approx(43.0 + i.d_vertedero_m,
                                                 rel=REL_TRANSPORTE)
    assert i.nivel_caja == pytest.approx(FONDO + 0.5, rel=REL_TRANSPORTE)


def test_con_boca_chica_gobierna_el_orificio():
    c = _caja(ancho_interior_m=0.3, largo_interior_m=0.3)
    i = M4.ingreso_a_la_caja(caja=c, Q=0.5, cota_fondo=FONDO, HW=0.5)
    assert i.d_orificio_m > i.d_vertedero_m
    assert i.gobierna == INGRESO_POR_ORIFICIO
    assert i.nivel_aguas_arriba == pytest.approx(
        43.0 + _do(0.5, 0.09), rel=REL_TRANSPORTE)


def test_con_la_caja_llena_gobierna_el_conducto():
    """La caja ahogada: el agua de afuera queda el tirante de ingreso sobre
    la de adentro (cota superior del vertedero sumergido)."""
    i = M4.ingreso_a_la_caja(caja=_caja(), Q=1.0, cota_fondo=FONDO, HW=1.5)
    assert i.gobierna == INGRESO_POR_EL_CONDUCTO
    assert i.ahogada
    assert i.nivel_aguas_arriba == pytest.approx(FONDO + 1.5 + _dw(1.0, 4.5),
                                                 rel=REL_TRANSPORTE)


def test_entre_el_borde_y_el_borde_mas_d_la_caja_ahogada_sube_el_nivel():
    """Con el agua de la caja 0.10 m sobre el borde (bajo borde + d =
    43.26), el nivel aguas arriba no se queda en borde + d: sube con ella."""
    caja = _caja()
    i = M4.ingreso_a_la_caja(caja=caja, Q=1.0, cota_fondo=FONDO,
                             HW=caja.cota_borde + 0.10 - FONDO)
    d = _dw(1.0, 4.5)
    assert i.ahogada and i.nivel_caja < caja.cota_borde + d
    assert i.nivel_aguas_arriba == pytest.approx(i.nivel_caja + d,
                                                 rel=REL_TRANSPORTE)
    assert i.nivel_aguas_arriba > caja.cota_borde + d


@pytest.mark.parametrize("kw", [
    dict(Q=0.0), dict(Q=-1.0), dict(HW=-0.1), dict(Q=float("nan")),
    dict(cota_fondo=43.0), dict(cota_fondo=float("inf"))])
def test_el_ingreso_rechaza_lo_que_no_es_una_caja_con_caudal(kw):
    base = dict(caja=_caja(), Q=1.0, cota_fondo=FONDO, HW=0.5)
    base.update(kw)
    with pytest.raises(DatoInvalidoError):
        M4.ingreso_a_la_caja(**base)


def test_sin_caja_la_carga_es_la_del_conducto():
    p, r = _punto(cota_fondo_entrada=FONDO), _resultado(HW_entrada=0.5)
    assert M5.ingreso_a_la_caja_del_punto(punto=p, resultado=r) is None
    assert M5.hw_aguas_arriba(punto=p, resultado=r) == pytest.approx(
        0.5, abs=ABS_CERO)
    assert M5.hw_del_resguardo(punto=p, resultado=r) == pytest.approx(
        0.5, abs=ABS_CERO)


def test_con_caja_por_el_terreno_v4_mide_el_embalse():
    """Q = 1.0 del resultado: el embalse queda en 43.0 + 0.2639 = 43.2639,
    sobre la subrasante menos el resguardo (44.05 - 0.80 = 43.25)."""
    p, r = _con_caja(), _resultado(HW_entrada=0.5)
    esperado = 43.0 + _dw(1.0, 4.5) - FONDO
    assert M5.hw_aguas_arriba(punto=p, resultado=r) == pytest.approx(
        esperado, rel=REL_TRANSPORTE)
    assert M5.hw_del_resguardo(punto=p, resultado=r) == pytest.approx(
        esperado, rel=REL_TRANSPORTE)
    v = M5.v4_carga_entrada(punto=p, resultado=r)
    assert v.valor_obtenido == pytest.approx(43.0 + _dw(1.0, 4.5),
                                             rel=REL_TRANSPORTE)
    assert not v.cumple


def test_con_caja_por_canal_revestido_v4_mide_el_conducto():
    p = _con_caja(_caja(alimentacion=ALIMENTACION_CANAL_REVESTIDO))
    r = _resultado(HW_entrada=0.5)
    assert M5.hw_del_resguardo(punto=p, resultado=r) == pytest.approx(
        0.5, abs=ABS_CERO)
    assert M5.hw_aguas_arriba(punto=p, resultado=r) > 0.5
    v = M5.v4_carga_entrada(punto=p, resultado=r)
    assert v.valor_obtenido == pytest.approx(FONDO + 0.5, rel=REL_TRANSPORTE)
    assert v.cumple


def test_caja_ingreso_por_canal_cumple_con_la_caja_bajo_el_borde():
    p = _con_caja(_caja(alimentacion=ALIMENTACION_CANAL_REVESTIDO))
    v = M5.verificar_ingreso_a_la_caja(punto=p,
                                       resultado=_resultado(HW_entrada=0.5))
    assert v.codigo == M5.CODIGO_CAJA_INGRESO
    assert v.paso.fundamento_id == "F5.CAJA_INGRESO"
    assert v.cumple
    assert v.valor_admisible == pytest.approx(43.0, abs=ABS_CERO)
    no = M5.verificar_ingreso_a_la_caja(punto=p,
                                        resultado=_resultado(HW_entrada=1.5))
    assert not no.cumple


def test_caja_ingreso_por_el_terreno_informa_sin_umbral():
    v = M5.verificar_ingreso_a_la_caja(punto=_con_caja(),
                                       resultado=_resultado(HW_entrada=0.5))
    assert v.cumple and v.valor_admisible is None


def test_la_caida_cae_dentro_de_la_caja_con_la_ec_11_12():
    """q = 1/4.5; yc = (q^2/g)^(1/3); ho = -0.90; Lf = (-0.406 + (3.195 -
    4.368 ho/yc)^0.5) yc."""
    c = _caja()
    i = M4.ingreso_a_la_caja(caja=c, Q=1.0, cota_fondo=FONDO, HW=0.5)
    v = M6.verificar_caida_en_la_caja(caja=c, ingreso=i, id_punto="A-01")
    yc = ((1.0 / 4.5) ** 2 / G) ** (1 / 3)
    Lf = (-0.406 + math.sqrt(3.195 - 4.368 * (-0.90) / yc)) * yc
    assert v.codigo == M6.CODIGO_CAJA_CAIDA
    assert v.paso.fundamento_id == "F6.CAJA_CAIDA"
    assert v.valor_obtenido == pytest.approx(Lf, rel=REL_TRANSPORTE)
    assert v.cumple
    corta = _caja(largo_interior_m=0.5)
    assert not M6.verificar_caida_en_la_caja(
        caja=corta, ingreso=M4.ingreso_a_la_caja(
            caja=corta, Q=1.0, cota_fondo=FONDO, HW=0.5)).cumple


def test_la_caja_ahogada_no_tiene_caida():
    c = _caja()
    i = M4.ingreso_a_la_caja(caja=c, Q=1.0, cota_fondo=FONDO, HW=1.5)
    assert M6.verificar_caida_en_la_caja(caja=c, ingreso=i).cumple


def test_la_caida_fuera_de_los_limites_de_hec14_no_se_evalua():
    alta = _caja(cota_borde=FONDO + 5.0)
    with pytest.raises(MetodoNoEvaluableError):
        M6.verificar_caida_en_la_caja(caja=alta, ingreso=M4.ingreso_a_la_caja(
            caja=alta, Q=1.0, cota_fondo=FONDO, HW=0.5))


def test_la_caida_del_punto_usa_la_caja_del_punto():
    v = M5.verificar_caida_de_la_caja(punto=_con_caja(),
                                      resultado=_resultado(HW_entrada=0.5))
    assert v.codigo == M6.CODIGO_CAJA_CAIDA and v.cumple


def test_la_caida_con_la_cresta_corta_no_se_evalua():
    """HEC-14 11.1.3, condicion 3: la cresta tiene que pasar 1.5 yc. Con
    0.50 m de cresta y Q = 1.0, yc = 0.741 m y 1.5 yc = 1.11 m: no la pasa
    (la caida de 2.0 m, 2.7 yc, cumple las otras dos)."""
    c = _caja(cota_borde=FONDO + 2.0, perimetro_vertedero_m=0.5)
    i = M4.ingreso_a_la_caja(caja=c, Q=1.0, cota_fondo=FONDO, HW=0.5)
    with pytest.raises(MetodoNoEvaluableError) as e:
        M6.verificar_caida_en_la_caja(caja=c, ingreso=i)
    assert "condicion 3" in str(e.value)


def test_el_tirante_de_v5_se_mide_desde_el_borde_de_la_caja():
    p, r = _con_caja(), _resultado(HW_entrada=0.5)
    assert M5.tirante_aguas_arriba(punto=p, resultado=r) == pytest.approx(
        _dw(1.0, 4.5), rel=REL_TRANSPORTE)
    sin = _punto(cota_fondo_entrada=FONDO)
    assert M5.tirante_aguas_arriba(punto=sin, resultado=r) == pytest.approx(
        0.5, abs=ABS_CERO)


def test_v5_embalse_a_nivel_con_caja_parte_del_borde():
    """x = d_w / S_cauce = 0.2639 / 0.006; d = 9.317 + x (sin esviaje)."""
    from src.modelos import DerechoDeViaDelPunto
    derecho = DerechoDeViaDelPunto(
        ancho_m=400.0, origen_ancho="dato de prueba",
        semilongitud_entrada_m=9.317, origen_semilongitud="7.B de prueba")
    with declarados({"remanso_derecho_via": "embalse_a_nivel"}):
        v = M5.v5_remanso(punto=_con_caja(esviaje_grados=0.0),
                          resultado=_resultado(HW_entrada=0.5),
                          derecho_de_via=derecho)
    assert v.valor_obtenido == pytest.approx(9.317 + _dw(1.0, 4.5) / 0.006,
                                             rel=REL_TRANSPORTE)
    hw = next(m for m in v.paso.sustitucion if m.simbolo == "HW")
    assert "borde" in hw.procedencia


def _evento_v8(HW_ext=1.147):
    from src.modelos import ControlGobernante, EventoExtremoDelPunto
    return EventoExtremoDelPunto(
        Q_m3s=1.3, TW_m=0.5, origen="dato externo de prueba",
        cota_desborde=44.2, origen_cota_desborde="rasante (de prueba)",
        resolver=lambda seccion, material: SimpleNamespace(
            HW=HW_ext, control_gobernante=ControlGobernante.ENTRADA))


def _v8_con_caja(evento):
    from src.modelos import ControlGobernante
    return M5.v8_evento_extremo(
        punto=_con_caja(),
        resultado=SimpleNamespace(Q=1.0, HW=0.5,
                                  control_gobernante=ControlGobernante.ENTRADA),
        material=SimpleNamespace(nombre="concreto"),
        seccion=SimpleNamespace(etiqueta=lambda: "Ø 0.90 m"), evento=evento)


def test_v8_con_caja_mide_el_nivel_de_la_caja_con_el_caudal_extremo():
    """HW_ext 1.147: la caja se ahoga (43.247 > 43.0) y el embalse queda
    d_w(1.3) sobre el agua de la caja; la memoria lo dice."""
    with declarados({"TR_evento_extremo": 500.0,
                     "umbral_no_colapso_evento_extremo":
                         "sin_desborde_de_la_plataforma"}):
        v = _v8_con_caja(_evento_v8())
    assert v.valor_obtenido == pytest.approx(FONDO + 1.147 + _dw(1.3, 4.5),
                                             rel=REL_TRANSPORTE)
    assert "caja" in v.paso.formula
    simbolos = {m.simbolo for m in v.paso.sustitucion}
    assert {"cota_borde", "d_vertedero_ext", "d_orificio_ext"} <= simbolos
    assert "caja" in v.paso.resultado.procedencia


def test_v8_con_desborde_y_caja_no_se_evalua():
    from tests.test_ve4d_v8_desborde import CRITERIO_Q_ADM, DESBORDE, UMBRAL
    from tests.test_ve4d_v8_desborde import _evento as _evento_desborde
    with declarados({"TR_evento_extremo": 500.0, UMBRAL: DESBORDE,
                     CRITERIO_Q_ADM: 0.20}):
        with pytest.raises(MetodoNoEvaluableError) as e:
            _v8_con_caja(_evento_desborde())
    assert "caja" in str(e.value)


# ===========================================================================
# 3. La estructura
# ===========================================================================

def test_los_esfuerzos_del_voladizo_con_la_aritmetica_escrita():
    """k_o 0.5, gamma_s 18, h_eq 0.6, gamma_w 9.81, H 2.0:
    EH M = 0.5·18·8/6 = 12.0, V = 0.5·18·4/2 = 18.0; LS M = 0.5·18·0.6·4/2 =
    10.8, V = 10.8; WA M = 9.81·8/6 = 13.08, V = 19.62."""
    es = M9.esfuerzos_de_la_pared(k_o=0.5, gamma_s=18.0, h_eq=0.6,
                                  gamma_w=9.81, H=2.0)
    assert es["EH"] == pytest.approx((12.0, 18.0), rel=REL_TRANSPORTE)
    assert es["LS"] == pytest.approx((10.8, 10.8), rel=REL_TRANSPORTE)
    assert es["WA"] == pytest.approx((13.08, 19.62), rel=REL_TRANSPORTE)
    with pytest.raises(DatoInvalidoError):
        M9.esfuerzos_de_la_pared(k_o=0.5, gamma_s=18.0, h_eq=0.6,
                                 gamma_w=9.81, H=-1.0)


def test_k_o_es_uno_menos_el_seno_de_phi():
    with declarados({"phi_relleno_trasdos": 30.0}):
        phi, k_o = M9.k_o_del_relleno()
    assert phi == pytest.approx(30.0, abs=ABS_CERO)
    assert k_o == pytest.approx(0.5, rel=REL_TRANSPORTE)


@pytest.fixture
def orientacion_perpendicular(monkeypatch):
    from src import constantes_normativas as CN
    from src import datos_sitio as ds
    monkeypatch.setitem(
        ds.DATOS_SITIO, "orientacion_muro_respecto_al_trafico",
        replace(ds.dato("orientacion_muro_respecto_al_trafico"),
                valor=CN.ORIENTACION_PERPENDICULAR_AL_TRAFICO))


DECLARACIONES_CAJA = {"phi_relleno_trasdos": 30.0}


def test_la_caja_se_arma_en_la_pared_y_en_la_losa(orientacion_perpendicular):
    """Caja de 1.80 m libres (la pared, con la losa, pasa la primera fila de
    la Tabla 3.11.6.4-1): cuatro secciones, cada una con su A1."""
    caja = _caja(cota_borde=FONDO + 1.8)
    with declarados(DECLARACIONES_CAJA):
        d = M9.disenar_caja_entrada(punto=_punto(), caja=caja,
                                    cota_fondo=FONDO, ancho_conducto_m=1.5,
                                    alto_conducto_m=1.2)
    assert d.altura_libre_m == pytest.approx(1.8, rel=REL_TRANSPORTE)
    assert d.altura_pared_m == pytest.approx(1.9, rel=REL_TRANSPORTE)
    assert d.k_o == pytest.approx(0.5, rel=REL_TRANSPORTE)
    claves = {a.clave for a in d.armados}
    assert claves == {f"{s}.{c}" for s in (M9.SECCION_PARED_CAJA,
                                           M9.SECCION_LOSA_CAJA)
                      for c in (M9.CARA_EXTERIOR_CAJA, M9.CARA_INTERIOR_CAJA)}
    codigos = {v.codigo for v in d.verificaciones}
    assert "A1.caja_entrada.pared.exterior" in codigos
    assert d.pasos[0].codigo == M9.CODIGO_PASO_CAJA_CARGAS
    assert d.pasos[0].fundamento_id == "F9.CAJA_ENTRADA"
    assert d.armado("caja_entrada.pared.exterior") is not None
    assert d.armado("no.existe") is None
    # El agua por dentro, sin factor de carga mayor que el del empuje: el
    # momento interior es gamma_WA·eta·gamma_w·H^3/6.
    interior = d.armado("caja_entrada.pared.interior").rige_flexion.M_u
    assert interior >= GAMMA_AGUA_KN_M3 * 1.9 ** 3 / 6 - ABS_CERO
    assert any("cabezal de entrada" in a for a in d.avisos)


def test_la_losa_lleva_la_reaccion_del_peso_de_las_paredes(
        orientacion_perpendicular):
    """q_w = W·2(a + l + 2e)/((a + 2e)(l + 2e)), L = max(a, l) + e; la cara
    interior de la losa suma eta·gamma_DC·q_w L^2/8 al momento de la pared
    llena y su cortante es eta·gamma_DC·q_w L/2: la diferencia de momentos
    entre el cortante es L/4, sin depender de los factores."""
    caja = _caja(cota_borde=FONDO + 1.8)
    W = 24.0 * 0.2 * 1.8
    q, L = M9.reaccion_bajo_las_paredes(caja=caja, W_pared=W)
    assert q == pytest.approx(W * 2 * (1.5 + 1.5 + 0.4) / (1.9 * 1.9),
                              rel=REL_TRANSPORTE)
    assert L == pytest.approx(1.7, rel=REL_TRANSPORTE)
    with declarados(DECLARACIONES_CAJA):
        d = M9.disenar_caja_entrada(punto=_punto(), caja=caja,
                                    cota_fondo=FONDO)
    losa = d.armado("caja_entrada.losa_fondo.interior").rige_flexion
    pared = d.armado("caja_entrada.pared.interior").rige_flexion
    assert (losa.M_u - pared.M_u) / losa.V_u == pytest.approx(
        L / 4, rel=REL_TRANSPORTE)


def test_el_momento_factorado_de_la_pared_con_los_factores_en_reposo(
        orientacion_perpendicular):
    """M_u vacia = f_EH·k_o gamma_s H^3/6 + f_LS·k_o gamma_s h_eq H^2/2 y
    M_u llena = f_WA·gamma_w H^3/6, con los factores del armado del cabezal
    en reposo (fila «En reposo», maximo)."""
    from src.constantes_normativas import TABLA_GAMMA_P_FILAS
    from src.modulos.M9_cabezal._criterios import FILA_EH_EN_REPOSO
    from src.modulos.M9_cabezal.estabilidad_cargas import \
        _resistencia_i_con_eta
    caja = _caja(cota_borde=FONDO + 1.8)
    with declarados(DECLARACIONES_CAJA):
        d = M9.disenar_caja_entrada(punto=_punto(), caja=caja,
                                    cota_fondo=FONDO)
        f, _ = _resistencia_i_con_eta(
            M9.factores_de_carga("Resistencia I"),
            TABLA_GAMMA_P_FILAS[FILA_EH_EN_REPOSO]["max"])
        gamma_s = M9.peso_especifico_relleno()
    H, k_o, h_eq = d.altura_pared_m, d.k_o, d.h_eq_m
    vacia = (f["EH"] * k_o * gamma_s * H ** 3 / 6
             + f["LS"] * k_o * gamma_s * h_eq * H ** 2 / 2)
    llena = f["WA"] * GAMMA_AGUA_KN_M3 * H ** 3 / 6
    assert d.armado("caja_entrada.pared.exterior").rige_flexion.M_u == \
        pytest.approx(vacia, rel=REL_TRANSPORTE)
    assert d.armado("caja_entrada.pared.interior").rige_flexion.M_u == \
        pytest.approx(llena, rel=REL_TRANSPORTE)


def test_el_ancho_del_conducto_en_la_caja():
    """Tubos: su ancho exterior con la separacion; marco: n·B + (n-1)·t."""
    from src.modelos import SeccionCircular, SeccionRectangular
    from src.modulos import M2_material as M2
    tubo = SimpleNamespace(nombre="concreto", tipo=None)
    marco = SimpleNamespace(nombre="marco", tipo=None)
    r_marco = SimpleNamespace(
        seccion=SeccionRectangular(B=1.2, H=1.0), material=marco,
        resultado_hidraulico=SimpleNamespace(numero_celdas=2))
    r_tubo = SimpleNamespace(
        seccion=SeccionCircular(D=0.9), material=tubo,
        resultado_hidraulico=SimpleNamespace(numero_celdas=2))
    espesores = {id(marco): 0.25, id(tubo): 0.1}
    separaciones = {id(tubo): 0.6}
    from src.modulos.M9_cabezal import caja as caja_mod
    from src.modulos.M9_cabezal import geometria as geo_mod
    with pytest.MonkeyPatch.context() as mp:
        for mod in (caja_mod, geo_mod):
            mp.setattr(mod, "espesor_pared",
                       lambda material, altura: espesores[id(material)])
        mp.setattr(geo_mod, "separacion_entre_tubos",
                   lambda material, altura: (separaciones[id(material)], ""))
        assert M9.ancho_del_conducto_en_la_caja(r_marco) == pytest.approx(
            2 * 1.2 + 0.25, rel=REL_TRANSPORTE)
        exterior = M2.ancho_exterior_de_tubos(2, 0.9 + 2 * 0.1, 0.6)
        assert M9.ancho_exterior_del_conducto(r_tubo) == pytest.approx(
            exterior, rel=REL_TRANSPORTE)
        assert M9.ancho_del_conducto_en_la_caja(r_tubo) == pytest.approx(
            exterior, rel=REL_TRANSPORTE)


def test_la_caja_que_no_encaja_con_el_conducto_se_rechaza():
    caja = _caja(cota_borde=FONDO + 1.8)
    with pytest.raises(DatoInvalidoError):
        M9.disenar_caja_entrada(punto=_punto(), caja=caja, cota_fondo=FONDO,
                                ancho_conducto_m=2.0)
    with pytest.raises(DatoInvalidoError):
        M9.disenar_caja_entrada(punto=_punto(), caja=caja, cota_fondo=FONDO,
                                alto_conducto_m=2.0)
    with pytest.raises(DatoInvalidoError):
        M9.disenar_caja_entrada(punto=_punto(), caja=caja,
                                cota_fondo=FONDO + 2.0)


# ===========================================================================
# 4. El metrado
# ===========================================================================

def _diseno_de_prueba():
    caja = _caja(ancho_interior_m=1.5, largo_interior_m=2.0, espesor_m=0.2)
    barra = SimpleNamespace(designacion="1/2", espaciamiento=0.25,
                            texto="Ø 1/2\" @ 0.25")
    armados = tuple(SimpleNamespace(clave=f"{s}.{c}", barra=barra)
                    for s in (M9.SECCION_PARED_CAJA, M9.SECCION_LOSA_CAJA)
                    for c in (M9.CARA_EXTERIOR_CAJA, M9.CARA_INTERIOR_CAJA))
    return SimpleNamespace(caja=caja, espesor_m=0.2, altura_libre_m=1.0,
                           armados=armados, fc_mpa=21.0, fy_mpa=420.0)


def test_el_volumen_de_la_caja_con_la_aritmetica_escrita():
    """Planta exterior 1.9 x 2.4 = 4.56; losa 4.56·0.2 = 0.912; paredes
    (4.56 - 3.0)·1.0 = 1.56; vano 0.5·0.2 = 0.10."""
    partes = dict(M12.volumen_caja_entrada(_diseno_de_prueba(), 0.5))
    assert partes["losa de fondo"] == pytest.approx(0.912, rel=REL_TRANSPORTE)
    assert partes["paredes"] == pytest.approx(1.56, rel=REL_TRANSPORTE)
    assert partes["vano del conducto (se descuenta)"] == pytest.approx(
        -0.10, rel=REL_TRANSPORTE)


def test_el_vano_no_pasa_de_la_cara_de_la_pared():
    partes = dict(M12.volumen_caja_entrada(_diseno_de_prueba(), 50.0))
    assert partes["vano del conducto (se descuenta)"] == pytest.approx(
        -(1.9 * 1.0) * 0.2, rel=REL_TRANSPORTE)


def test_las_caras_de_la_caja():
    caras = M12.caras_de_la_caja(_diseno_de_prueba())
    assert caras["caja_entrada.pared.exterior"] == pytest.approx(
        2 * (1.9 + 2.4) * 1.2, rel=REL_TRANSPORTE)
    assert caras["caja_entrada.pared.interior"] == pytest.approx(
        2 * (1.5 + 2.0) * 1.0, rel=REL_TRANSPORTE)
    assert caras["caja_entrada.losa_fondo.exterior"] == pytest.approx(
        4.56, rel=REL_TRANSPORTE)
    assert caras["caja_entrada.losa_fondo.interior"] == pytest.approx(
        3.0, rel=REL_TRANSPORTE)


def test_el_metrado_mide_la_caja_y_no_el_cabezal_de_entrada():
    from src.modelos import SeccionCircular
    d = _diseno_de_prueba()
    entrada = SimpleNamespace(extremo="entrada")
    salida = SimpleNamespace(extremo="salida")
    cabezal = SimpleNamespace(caja_entrada=d, id_punto="A-01",
                              entrada=entrada, salida=salida)
    assert [e for e, _g in M12._extremos(cabezal)] == ["salida"]
    assert [e for e, _g in M12._extremos(replace_ns(cabezal,
                                                    caja_entrada=None))] \
        == ["entrada", "salida"]
    with declarados({"incremento_acero_por_despiece": 0.10}):
        renglones = M12.renglones_caja_entrada(
            cabezal=cabezal, seccion=SeccionCircular(D=0.9), celdas=1)
    concreto, acero = renglones
    A_vano = math.pi * 0.9 ** 2 / 4
    assert concreto.cantidad == pytest.approx(
        0.912 + 1.56 - A_vano * 0.2, rel=REL_TRANSPORTE)
    caras = sum(M12.caras_de_la_caja(d).values())
    w = M12.PESO_BARRA_KG_M_EG2013["1/2"]
    assert acero.cantidad == pytest.approx(1.10 * 2 * caras / 0.25 * w,
                                           rel=REL_TRANSPORTE)
    assert M12.renglones_caja_entrada(
        cabezal=replace_ns(cabezal, caja_entrada=None),
        seccion=SeccionCircular(D=0.9), celdas=1) == ()


def replace_ns(ns, **cambios):
    d = dict(vars(ns))
    d.update(cambios)
    return SimpleNamespace(**d)


# ===========================================================================
# 5. La longitud declarada
# ===========================================================================

def test_con_la_longitud_declarada_no_hay_longitud_entre_cabezales():
    declarada = longitud_declarada(_punto(), 25.0)
    assert declarada.metodo is MetodoLongitud.DECLARADA
    L, motivo = M9.longitud_entre_cabezales(
        longitud=declarada, ancho_plataforma=9.6, cota_relleno_entrada=1.0,
        cota_relleno_salida=1.0)
    assert L is None and "declaro" in motivo


# ===========================================================================
# 6. Por el servicio: la Fase 9 de A-01 con la caja y con la longitud
#    declarada (la misma via que `tests/test_t7a_cabezal_geometria.py`)
# ===========================================================================

@pytest.fixture(scope="module")
def a01_perfil():
    import cli
    from tests.test_t7a_cabezal_geometria import CSV_EJEMPLO, LUZ
    externos = cli.cargar_datos_externos(None, {"luz_m": LUZ, "TW_m": 0.3})
    informe = cli.correr(CSV_EJEMPLO, externos, alcance=cli.ALCANCE_PERFIL)
    a01 = next(p for p in informe.puntos if p.punto.id == "A-01")
    assert a01.dimensionado
    return a01, externos


def _copia(a01, **cambios):
    return replace(a01, bloqueos=list(a01.bloqueos), **cambios)


def _con_caja_a01(a01):
    fondo = a01.geometria.cota_entrada.valor
    caja = _caja(cota_borde=fondo + 1.6, ancho_interior_m=1.2,
                 largo_interior_m=1.5)
    p = a01.punto_de_calculo
    return _copia(a01, punto_completado=replace(
        p, opciones=replace(p.opciones, caja_entrada=caja))), fondo


def test_la_caja_se_detiene_en_su_propia_etapa_sin_el_relleno(a01_perfil):
    """Sin 'phi_relleno_trasdos' la caja no se arma, y lo dice su etapa: la
    caja corre aunque la estabilidad del cabezal se haya detenido antes."""
    from src import servicio
    a01, externos = a01_perfil
    inf, _fondo = _con_caja_a01(a01)
    servicio._fase_9(inf, externos)
    assert inf.cabezal is not None and inf.cabezal.caja_entrada is None
    assert any(b.etapa == servicio.ETAPA_CAJA_ENTRADA for b in inf.bloqueos)


def test_la_fase_9_disena_la_caja_y_el_metrado_la_mide(
        a01_perfil, orientacion_perpendicular):
    from src import servicio
    a01, externos = a01_perfil
    inf, fondo = _con_caja_a01(a01)
    with declarados(DECLARACIONES_CAJA):
        servicio._fase_9(inf, externos)
    assert inf.cabezal is not None, [b.mensaje for b in inf.bloqueos]
    d = inf.cabezal.caja_entrada
    assert d is not None, [b.mensaje for b in inf.bloqueos]
    assert d.cota_fondo == pytest.approx(fondo, abs=ABS_CERO)
    codigos = {v.codigo for v in inf.cabezal.verificaciones}
    assert {f"A1.{a.clave}" for a in d.armados} <= codigos
    assert any(x.codigo == M9.CODIGO_PASO_CAJA_CARGAS
               for x in inf.cabezal.pasos)
    assert [e for e, _g in M12._extremos(inf.cabezal)] == ["salida"]


def test_sin_caja_la_fase_9_no_cambia(a01_perfil):
    from src import servicio
    a01, externos = a01_perfil
    inf = _copia(a01)
    servicio._fase_9(inf, externos)
    assert inf.cabezal is not None and inf.cabezal.caja_entrada is None
    assert len(M12._extremos(inf.cabezal)) == 2  # literal-ok: entrada y salida


def test_la_caja_sin_cabezal_se_detiene_en_su_etapa(a01_perfil):
    from src import servicio
    from src.modelos import TipoDeBloqueo
    a01, _externos = a01_perfil
    inf, _fondo = _con_caja_a01(a01)
    inf = _copia(inf, cabezal=None)
    servicio._fase_9_caja(inf)
    b = next(b for b in inf.bloqueos if b.etapa == servicio.ETAPA_CAJA_ENTRADA)
    assert b.tipo is TipoDeBloqueo.METODO_NO_EVALUABLE
    assert "cabezal" in b.mensaje


def test_la_fase_6_verifica_la_caida_una_vez(a01_perfil):
    from src import servicio
    a01, externos = a01_perfil
    inf, _fondo = _con_caja_a01(a01)
    servicio._fase_6(inf, externos)
    assert inf.caida_caja is not None and inf.caida_caja.cumple
    assert inf.caida_caja.codigo == M6.CODIGO_CAJA_CAIDA
    assert (servicio.FASE_PROTECCION, inf.caida_caja) in inf.verificaciones()


def test_la_caida_fuera_de_hec14_es_un_bloqueo_de_su_etapa(a01_perfil):
    from src import servicio
    a01, externos = a01_perfil
    inf, fondo = _con_caja_a01(a01)
    p = inf.punto_de_calculo
    alta = _caja(cota_borde=fondo + 5.0, ancho_interior_m=1.2,
                 largo_interior_m=1.5)
    inf = _copia(inf, punto_completado=replace(
        p, opciones=replace(p.opciones, caja_entrada=alta)))
    servicio._fase_6(inf, externos)
    assert inf.caida_caja is None
    assert any(b.etapa == servicio.ETAPA_CAIDA_CAJA for b in inf.bloqueos)
    assert inf.dimensionado


def test_la_excavacion_de_la_caja_reemplaza_a_la_del_cabezal(
        a01_perfil, orientacion_perpendicular):
    """V = (a + 2e)(l + 2e)(borde - fondo + e), sin sobreancho declarado,
    con el freatico a 1.0 m: la parte bajo agua es la de mas abajo."""
    from src import servicio
    a01, externos = a01_perfil
    inf, fondo = _con_caja_a01(a01)
    p = inf.punto_de_calculo
    inf = _copia(inf, punto_completado=replace(p, NF_profundidad_m=1.0))
    with declarados(DECLARACIONES_CAJA):
        servicio._fase_9(inf, externos)
    d = inf.cabezal.caja_entrada
    assert d is not None, [b.mensaje for b in inf.bloqueos]
    g = inf.geometria
    renglones = M12.renglones_excavacion(
        punto=inf.punto_de_calculo, material=inf.resultado.material,
        seccion=inf.resultado.seccion,
        celdas=inf.resultado.resultado_hidraulico.numero_celdas,
        espesor=0.1, cabezal=inf.cabezal,
        cota_solera_entrada=g.cota_entrada.valor,
        cota_solera_salida=g.cota_salida)
    de_la_caja = [r for r in renglones if "caja de entrada" in r.elemento]
    A = (1.2 + 0.4) * (1.5 + 0.4)
    D = 1.6 + 0.2
    assert sum(r.cantidad for r in de_la_caja) == pytest.approx(
        A * D, rel=REL_TRANSPORTE)
    assert not any("cabezal de entrada" in r.elemento for r in renglones)


@pytest.fixture(scope="module")
def a01_con_caja(tmp_path_factory):
    """La corrida entera de perfil con la caja de A-01 declarada por
    --datos-externos: alimentada por un canal revestido, borde a 43.20 msnm
    (el fondo de entrada se adopta en el terreno, 42.10)."""
    import json
    import cli
    from tests.test_t7a_cabezal_geometria import CSV_EJEMPLO, LUZ
    ruta = tmp_path_factory.mktemp("caja") / "externos.json"
    ruta.write_text(json.dumps({"puntos": {"A-01": {
        "caja_entrada_del_punto": {
            "cota_borde_msnm": 43.2, "ancho_interior_m": 1.2,
            "largo_interior_m": 1.5, "alimentacion": "canal_revestido",
            "espesor_m": 0.2, "fuente": "caja de prueba"}}}}),
        encoding="utf-8")
    externos = cli.cargar_datos_externos(ruta, {"luz_m": LUZ, "TW_m": 0.3})
    informe = cli.correr(CSV_EJEMPLO, externos, alcance=cli.ALCANCE_PERFIL)
    return next(p for p in informe.puntos if p.punto.id == "A-01")


def test_la_corrida_con_caja_verifica_el_ingreso_y_la_caida(a01_con_caja):
    a01 = a01_con_caja
    assert a01.dimensionado, [b.mensaje for b in a01.bloqueos]
    codigos = [v.codigo for v in a01.resultado.verificaciones]
    assert M5.CODIGO_CAJA_INGRESO in codigos
    assert M6.CODIGO_CAJA_CAIDA not in codigos
    assert a01.caida_caja is not None
    assert a01.caida_caja.codigo == M6.CODIGO_CAJA_CAIDA
    ingreso = next(v for v in a01.resultado.verificaciones
                   if v.codigo == M5.CODIGO_CAJA_INGRESO)
    assert ingreso.cumple
    # V4 con canal revestido juzga el agua de la caja: la del conducto.
    v4 = next(v for v in a01.resultado.verificaciones if v.codigo == "V4")
    h = a01.resultado.resultado_hidraulico
    assert v4.valor_obtenido == pytest.approx(
        a01.geometria.cota_entrada.valor + h.HW, rel=REL_TRANSPORTE)
    assert any("la entrada es una caja" in a
               for a in a01.avisos_de_expediente)


def test_la_caja_no_se_aplica_en_la_familia_c_ni_con_el_extremo_al_talud(
        tmp_path):
    import json
    import cli
    from src import servicio
    from src.modelos import Familia
    ruta = tmp_path / "externos.json"
    ruta.write_text(json.dumps({"puntos": {"A-01": {
        "caja_entrada_del_punto": dict(_BUENA),
        "embocadura_conducto_del_punto": "mitered"}}}), encoding="utf-8")
    externos = cli.cargar_datos_externos(ruta, {})
    assert servicio.opciones_de_la_obra(
        _punto(familia=Familia.C), externos).caja_entrada is None
    with pytest.raises(DatoInvalidoError) as e:
        servicio.opciones_de_la_obra(_punto(), externos)
    assert e.value.campo == "embocadura_conducto_del_punto"


def test_la_busqueda_no_prueba_el_extremo_al_talud_con_caja():
    from src.modulos import M2_material as M2
    from src.modelos import EMBOCADURA_MITERED
    with declarados({M2.CRITERIO_BUSQUEDA_ALTERNATIVAS: M2.BUSQUEDA_ACTIVA}):
        con = M2.alternativas_de_la_obra(_con_caja())
        sin = M2.alternativas_de_la_obra(_punto())
    assert not any(a.embocadura == EMBOCADURA_MITERED for a in con)
    assert any(a.embocadura == EMBOCADURA_MITERED for a in sin)


def test_la_longitud_declarada_es_la_de_metrado(a01_perfil):
    from src import servicio
    a01, externos = a01_perfil
    declarada = longitud_declarada(a01.punto_de_calculo, 25.0)
    inf = _copia(a01, geometria=replace(a01.geometria,
                                        longitud_calculada=declarada))
    servicio._fase_9(inf, externos)
    assert inf.cabezal is not None, [b.mensaje for b in inf.bloqueos]
    assert inf.cabezal.longitud_entre_cabezales is None
    assert inf.cabezal.longitud_metrado == pytest.approx(25.0, abs=ABS_CERO)
    assert any(x.codigo == "9.0.5" and "declarada" in x.que
               for x in inf.cabezal.pasos)
