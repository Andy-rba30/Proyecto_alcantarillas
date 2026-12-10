"""
tests/test_cierre_definitivo.py
===============================
Las dos interacciones entre los cierres C1-C3 y C4-C6 que la integracion
(`claude/cierre-definitivo`) tiene que fijar, porque ninguna de las dos ramas
las veia sola:

  (a) C2 x C6 -- el VANO DE LA CAJA DE ENTRADA (`M12.renglones_caja_entrada`)
      descuenta N·A_int·e. Con las cartelas del portico la abertura del
      conducto en la pared es la seccion con cartelas, B·H - 2c^2 por celda,
      no B·H: las cuatro esquinas son concreto del marco.
  (b) C1 x C6 -- la PASADA CON CARTELAS (`MD.pasada_con_cartelas`) respeta
      la serie declarada por la obra (`secciones_cajon_del_punto`): la
      seccion es la aceptada, con su cartela, y la pasada no vuelve a
      recorrer ninguna serie (ni la de la obra ni la del proyecto).

Tolerancias: REL_TRANSPORTE (`tests/apoyo/aproximacion.py`), los numeros
llegan transportados sin aritmetica que redondee.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.modelos import FormaSeccion, SeccionRectangular, TipoMaterial
from src.modulos import M2_material as M2
from src.modulos import M12_metrados as M12
from src.modulos import MD
from tests.apoyo.aproximacion import REL_TRANSPORTE
from tests.apoyo.criterios import declarados
from tests.test_c6_cartelas_hidraulica import (CRITERIOS_E10, E10_B,
                                               E10_CARTELA, E10_H, E10_L,
                                               E10_Q, E10_S, E10_TW)
from tests.test_caja_entrada import _diseno_de_prueba
from tests.test_MD import _punto, _todo_cumple

# El marco de la prueba (a): cabe en la cara de la pared de la caja de
# `_diseno_de_prueba` (1.9 m x 1.0 m), de modo que el tope del vano no actua.
B_A, H_A, C_A = 1.0, 0.8, 0.1


# ===========================================================================
# (a) El vano de la caja de entrada con cartelas
# ===========================================================================

def _concreto_de_la_caja(seccion, celdas=1):
    cabezal = SimpleNamespace(caja_entrada=_diseno_de_prueba(),
                              id_punto="E-10")
    with declarados({"incremento_acero_por_despiece": 0.10}):
        concreto, _acero = M12.renglones_caja_entrada(
            cabezal=cabezal, seccion=seccion, celdas=celdas)
    return concreto


def test_a_el_vano_de_la_caja_descuenta_el_area_con_cartelas():
    sin = _concreto_de_la_caja(SeccionRectangular(B_A, H_A))
    con = _concreto_de_la_caja(SeccionRectangular(B_A, H_A, cartela=C_A))
    e = _diseno_de_prueba().espesor_m
    vano = dict(con.desglose)["vano del conducto (se descuenta)"]
    assert vano == pytest.approx(-(B_A * H_A - 2 * C_A ** 2) * e,
                                 rel=REL_TRANSPORTE)
    # las cuatro cartelas no abren la pared: queda mas concreto en la caja
    assert con.cantidad - sin.cantidad == pytest.approx(
        2 * C_A ** 2 * e, rel=REL_TRANSPORTE)
    (fila,) = [m for m in con.paso.sustitucion if m.simbolo == "N·A_int"]
    assert "cartelas" in fila.procedencia


# ===========================================================================
# (b) La pasada con cartelas y la serie declarada por la obra
# ===========================================================================

# La serie del PROYECTO no contiene el marco de E-10: si la pasada volviera
# al catalogo, no podria acabar en 5.50 x 0.80.
SERIE_DEL_PROYECTO = ((1.0, 0.5), (2.0, 0.6))
MOTIVO = "margen de nivel (prueba de la integracion C1 x C6)"


def _marco_declarado_por_la_obra():
    return M2.catalogo(TipoMaterial.CONCRETO_REFORZADO,
                       forma=FormaSeccion.RECTANGULAR,
                       serie_de_la_obra=((E10_B, E10_H),),
                       motivo_de_la_serie=MOTIVO)


def test_b_la_pasada_con_cartelas_conserva_la_seccion_declarada(monkeypatch):
    criterios = dict(CRITERIOS_E10,
                     secciones_cajon_normalizadas=SERIE_DEL_PROYECTO)
    material = _marco_declarado_por_la_obra()
    with declarados(criterios):
        aceptado, motivo = MD.disenar_material(
            _punto(id="E-10"), material, Q=E10_Q, S=E10_S, L=E10_L,
            TW=E10_TW, verificar=_todo_cumple)
    assert aceptado is not None, motivo
    assert (aceptado.seccion.B, aceptado.seccion.H) == pytest.approx(
        (E10_B, E10_H), rel=REL_TRANSPORTE)

    def no_vuelvas_al_catalogo(*_a, **_k):
        raise AssertionError("la pasada con cartelas recorrio una serie")

    for nombre in ("siguiente_seccion", "progresion_de_cajon", "catalogo",
                   "catalogo_de_la_obra"):
        monkeypatch.setattr(M2, nombre, no_vuelvas_al_catalogo)
        if hasattr(MD, nombre):
            monkeypatch.setattr(MD, nombre, no_vuelvas_al_catalogo)

    with declarados(criterios):
        r = MD.pasada_con_cartelas(
            aceptado.punto, aceptado, cartela=E10_CARTELA, L=E10_L,
            TW=E10_TW, verificar=_todo_cumple)
    assert r.aceptado
    assert (r.seccion.B, r.seccion.H) == pytest.approx(
        (E10_B, E10_H), rel=REL_TRANSPORTE)
    assert r.seccion.cartela == pytest.approx(E10_CARTELA,
                                              rel=REL_TRANSPORTE)
    # el material sigue siendo el de la obra: la memoria dice «declarada por
    # la obra» con su motivo tambien despues de la pasada.
    assert r.material.secciones_cajon is aceptado.material.secciones_cajon
    assert r.material.motivo_secciones_cajon == MOTIVO
    assert M2.origen_de_la_seccion(r.material) == \
        M2.ORIGEN_DECLARADA_POR_LA_OBRA
