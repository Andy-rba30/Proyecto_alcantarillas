"""
--- cierre C6 (auditoria del 2026-12-06, I2) --- Las cartelas del portico en
la hidraulica del marco.

`SeccionRectangular` acepta una cartela a 45 grados en las cuatro esquinas
(cateto c). El area, el perimetro mojado y el ancho superficial salen del
ancho de lamina w(z), que baja a B - 2c en el fondo y en la clave, y el
tirante critico se resuelve por Brent sobre (0, H). Cuando el portico adopta
cartelas, `MD.pasada_con_cartelas` repite una vez las Fases 4 y 5 de esa obra
con la seccion que las descuenta (paso 4.C, fundamento F4.CARTELAS).

Oraculos:

  1. LA GEOMETRIA, contra el poligono de la celda escrito vertice por
     vertice (area por la formula del cordon de zapato y perimetro por la
     suma de lados) y contra la integral numerica de w(z).
  2. EL CRITICO, contra su definicion: Q^2 T = g A^3 en el tirante que
     devuelve Brent.
  3. LA OBRA E-10 (marco 5.50 x 0.80 m de la corrida candidata, alcance de
     expediente): sin cartelas su carga es la del informe, 0.366002 m; con
     las cartelas de 0.15 m que su portico adopta la carga sube, y el margen
     de V5 baja de 0.022 a unos 0.017 m sin dejar de cumplir.

TOLERANCIAS, con nombre:
  REL_FORMULA   la forma cerrada contra el poligono: solo redondeo.
  REL_INTEGRAL  la integral por punto medio de w(z) con N_FRANJAS franjas:
                w es lineal a trozos y el punto medio la integra exacta en
                cada franja que no corta un quiebre; el error es el de las
                dos o tres franjas que si lo cortan.
  REL_CRITICO   el residuo de Brent (xtol de M4) llevado a Q^2 T contra
                g A^3.
  ABS_HW_INFORME  la carga sin cartelas contra la del informe de la corrida
                candidata, impresa con 16 cifras: redondeo.
  ABS_MARGEN    el margen de V5 con cartelas contra el que anticipa el
                informe de la auditoria (0.017 m, escrito con tres
                decimales).
"""
import math

import pytest

from src.constantes_fisicas import G
from src.modelos import (DatoInvalidoError, FormaSeccion, SeccionRectangular,
                         TipoMaterial)
from src.modulos import MD
from src.modulos import M4_control as M4
from src.modulos.M2_material import catalogo
from src.modulos.M4_control import resolver_control
from tests.apoyo.criterios import declarados
from tests.test_MD import _punto, _todo_cumple, _verificacion

REL_FORMULA = 1e-12
REL_INTEGRAL = 1e-6
REL_CRITICO = 1e-6
ABS_HW_INFORME = 1e-12
ABS_MARGEN = 1e-3
N_FRANJAS = 200_000

# La obra E-10 de la corrida candidata (iter17, A_sin_transito): datos del
# informe.json de esa corrida, con 16 cifras.
E10_B, E10_H = 5.50, 0.80
E10_Q = 1.9944682049694185          # m3/s
E10_S = 0.02353                     # m/m
E10_L = 22.0                        # m
E10_TW = 0.49386617152393697        # m
E10_HW_SIN_CARTELAS = 0.3660017957159765   # m, control de entrada
E10_COTA_ENTRADA = 12.0             # msnm: V5 obtenido 12.366002 - HW
E10_V5_ADMISIBLE = 12.388           # msnm
E10_CARTELA = 0.15                  # m, la que adopta su portico
E10_MARGEN_ESPERADO = 0.017         # m, informe de la auditoria (C6)
CRITERIOS_E10 = {
    "embocadura_cajon": "cajon_concreto_aletas_30_75",
    "n_manning_cajon": "concreto_afinado",
    "n_celdas_cajon": 1,
    "ke_entrada_cajon": "cajon_aletas_30_75_escuadra",
    "secciones_cajon_normalizadas": ((E10_B, E10_H),),
}


def _poligono(B, H, c):
    """La celda con cartelas, vertice por vertice, en sentido antihorario."""
    return [(c, 0.0), (B - c, 0.0), (B, c), (B, H - c), (B - c, H),
            (c, H), (0.0, H - c), (0.0, c)]


def _area_poligono(v):
    return abs(sum(x0 * y1 - x1 * y0
                   for (x0, y0), (x1, y1) in zip(v, v[1:] + v[:1]))) / 2


def _perimetro_poligono(v):
    return sum(math.dist(a, b) for a, b in zip(v, v[1:] + v[:1]))


def _integral_de_w(seccion, y):
    """Area bajo y por punto medio sobre el ancho de lamina."""
    dz = y / N_FRANJAS
    return sum(seccion.ancho_superficial((k + 0.5) * dz)
               for k in range(N_FRANJAS)) * dz


# ===========================================================================
# 1. La geometria
# ===========================================================================

def test_la_seccion_llena_es_el_poligono_de_la_celda():
    s = SeccionRectangular(2.00, 1.50, cartela=0.20)
    v = _poligono(2.00, 1.50, 0.20)
    assert s.area_llena == pytest.approx(_area_poligono(v), rel=REL_FORMULA)
    assert s.radio_hidraulico_lleno == pytest.approx(
        _area_poligono(v) / _perimetro_poligono(v), rel=REL_FORMULA)
    # a tirante H la lamina libre moja todo menos el techo y sus cartelas
    techo = 2.00 - 2 * 0.20
    assert s.perimetro(1.50) == pytest.approx(
        _perimetro_poligono(v) - techo, rel=REL_FORMULA)
    assert s.area(1.50) == pytest.approx(s.area_llena, rel=REL_FORMULA)


@pytest.mark.parametrize("y", [0.05, 0.20, 0.90, 1.38, 1.50])
def test_el_area_es_la_integral_del_ancho_de_lamina(y):
    s = SeccionRectangular(2.00, 1.50, cartela=0.20)
    assert s.area(y) == pytest.approx(_integral_de_w(s, y), rel=REL_INTEGRAL)


def test_el_ancho_superficial_baja_dentro_de_las_cartelas():
    s = SeccionRectangular(2.00, 1.50, cartela=0.20)
    assert s.ancho_superficial(0.0) == pytest.approx(1.60, rel=REL_FORMULA)
    assert s.ancho_superficial(0.10) == pytest.approx(1.80, rel=REL_FORMULA)
    assert s.ancho_superficial(0.75) == pytest.approx(2.00, rel=REL_FORMULA)
    assert s.ancho_superficial(1.40) == pytest.approx(1.80, rel=REL_FORMULA)
    assert s.ancho_superficial_en_llenado(0.10) == pytest.approx(
        1.80, rel=REL_FORMULA)


def test_sin_cartela_la_seccion_es_la_de_siempre():
    s0, s = SeccionRectangular(2.00, 1.50), SeccionRectangular(
        2.00, 1.50, cartela=0.0)
    for y in (0.1, 0.75, 1.5):
        assert s.area(y) == pytest.approx(2.00 * y, rel=REL_FORMULA)
        assert s.perimetro(y) == pytest.approx(2.00 + 2 * y, rel=REL_FORMULA)
    assert s.area_llena == pytest.approx(s0.area_llena, rel=REL_FORMULA)
    assert s.etiqueta() == s0.etiqueta()
    assert "cartelas" in SeccionRectangular(2.00, 1.50,
                                            cartela=0.15).etiqueta()


@pytest.mark.parametrize("c", [-0.1, math.nan, math.inf, True, 1.0, 0.75])
def test_una_cartela_imposible_es_un_dato_invalido(c):
    with pytest.raises(DatoInvalidoError):
        SeccionRectangular(2.00, 1.50, cartela=c)


# ===========================================================================
# 2. El tirante critico
# ===========================================================================

@pytest.mark.parametrize("Q", [0.3, 2.0, 6.0])
def test_el_critico_con_cartelas_cumple_su_definicion(Q):
    s = SeccionRectangular(2.00, 1.50, cartela=0.20)
    tc = M4.tirante_critico(Q, s)
    assert not tc.cerrado
    y = tc.y_c
    assert Q * Q * s.ancho_superficial(y) == pytest.approx(
        G * s.area(y) ** 3, rel=REL_CRITICO)
    assert y > M4.tirante_critico(Q, SeccionRectangular(2.00, 1.50)).y_c


def test_el_critico_que_pasaria_de_la_clave_queda_en_H():
    s = SeccionRectangular(2.00, 1.50, cartela=0.20)
    assert M4.tirante_critico(40.0, s).y_c == pytest.approx(
        1.50, rel=REL_FORMULA)


# ===========================================================================
# 3. La obra E-10
# ===========================================================================

def _marco():
    return catalogo(TipoMaterial.CONCRETO_REFORZADO,
                    forma=FormaSeccion.RECTANGULAR)


def _hw(cartela):
    with declarados(CRITERIOS_E10):
        r = resolver_control(
            seccion=SeccionRectangular(E10_B, E10_H, cartela=cartela),
            Q=E10_Q, S=E10_S, L=E10_L, TW=E10_TW, material=_marco())
    return r.HW


def test_E10_con_cartelas_da_mas_carga_y_V5_sigue_cumpliendo():
    hw_0, hw_c = _hw(0.0), _hw(E10_CARTELA)
    assert hw_0 == pytest.approx(E10_HW_SIN_CARTELAS, abs=ABS_HW_INFORME)
    assert hw_c > hw_0
    margen = E10_V5_ADMISIBLE - (E10_COTA_ENTRADA + hw_c)
    assert margen > 0
    assert margen == pytest.approx(E10_MARGEN_ESPERADO, abs=ABS_MARGEN)


def _aceptado_E10():
    with declarados(CRITERIOS_E10):
        r, motivo = MD.disenar_material(
            _punto(id="E-10"), _marco(), Q=E10_Q, S=E10_S, L=E10_L,
            TW=E10_TW, verificar=_todo_cumple)
    assert r is not None, motivo
    return r


def test_la_pasada_con_cartelas_acepta_con_la_seccion_que_se_construye():
    aceptado = _aceptado_E10()
    traza = []
    with declarados(CRITERIOS_E10):
        r = MD.pasada_con_cartelas(
            aceptado.punto, aceptado, cartela=E10_CARTELA, L=E10_L,
            TW=E10_TW, verificar=_todo_cumple, registrar=traza.append)
    assert r.aceptado
    assert r.seccion.cartela == pytest.approx(E10_CARTELA, rel=REL_FORMULA)
    assert r.resultado_hidraulico.HW > aceptado.resultado_hidraulico.HW
    p = r.resultado_hidraulico.pasos[0]
    assert (p.codigo, p.fundamento_id) == ("4.C", "F4.CARTELAS")
    assert [t.aceptado for t in traza] == [True]


def test_la_pasada_que_deja_de_cumplir_bloquea_la_obra_sin_relajar_nada():
    aceptado = _aceptado_E10()
    hw_0 = aceptado.resultado_hidraulico.HW

    def v5(*, punto, material, seccion, resultado):
        # V5 con el nivel justo encima de la carga sin cartelas
        return (_verificacion(resultado.HW <= hw_0, obtenido=resultado.HW,
                              admisible=hw_0),)

    traza = []
    with declarados(CRITERIOS_E10):
        r = MD.pasada_con_cartelas(
            aceptado.punto, aceptado, cartela=E10_CARTELA, L=E10_L,
            TW=E10_TW, verificar=v5, registrar=traza.append)
    assert not r.aceptado
    assert "No se relaja nada" in r.motivo_rechazo
    assert r.seccion.cartela == pytest.approx(E10_CARTELA, rel=REL_FORMULA)
    assert [t.aceptado for t in traza] == [False]
