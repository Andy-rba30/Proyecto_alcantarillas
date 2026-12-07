# -*- coding: utf-8 -*-
"""
--- aud2 M-06 --- La fila A6 «no decidida» detiene el punto con el criterio.

La segunda auditoria Fable (07/12, M-06) conto en 3+480 y 4+396 filas A6 de
la losa de aproximacion con 0,15 m de espaciamiento frente a 0,097 y 0,099 m
de la Clase 2: sin 'clase_exposicion_fisuracion_cabezal' declarada salian como
INDICADOR, con un [A] sin valor. La regla «Vacios» del repositorio pide
`CriterioPendienteError`. Estas pruebas fijan:

  * la fila sigue construyendose como INDICADOR (corre dentro de las
    busquedas del peralte y del canto, que una excepcion cortaria);
  * `exigir_clase_de_exposicion` detiene con `CriterioPendienteError` sobre el
    criterio, nombrando las filas, si hay filas en desacuerdo y la clase no
    tiene valor; con la clase declarada, o sin desacuerdo, no hace nada;
  * el servicio lo registra como bloqueo de su etapa, que cuenta para el
    cierre.
"""

from __future__ import annotations

import pytest

from src import servicio
from src.modelos import CriterioPendienteError, TipoDeVeredicto
from src.modulos import M9_cabezal as M9
from src.modulos.M9_cabezal.armado_secciones import _fila_de_fisuracion
from tests.apoyo.criterios import declarados

CLAVE = M9.CRITERIO_CLASE_EXPOSICION


def _fis(s1: float, s2: float) -> dict:
    """Una seccion sujeta a 5.6.7 con los s_max de las dos clases dados."""
    return {"aplica": True, "f_t": 3.0, "umbral": 2.0, "f_r": 2.5,
            "E_c": 30000.0, "n": 6.7, "k": 0.3, "j": 0.9, "f_ss": 200.0,
            "f_ss_max": 252.0, "beta_s": 1.3, "d_c": 0.06,
            "s_max": {M9.CLASE_EXPOSICION_1: s1, M9.CLASE_EXPOSICION_2: s2}}


def _fila(s_prop: float, codigo: str = "A6.prueba.centro.inferior"):
    return _fila_de_fisuracion(fis=_fis(0.20, 0.10), s_prop=s_prop,
                               clase=None, codigo=codigo, donde="prueba",
                               M_s=50.0, As=800.0, rec=50.0, barra=None)


def test_la_fila_sin_clase_sigue_siendo_indicador_y_se_reconoce():
    dividida = _fila(0.15)
    assert dividida.paso.veredicto.tipo is TipoDeVeredicto.INDICADOR
    assert dividida.paso.umbral.aplicacion.startswith(
        M9.APLICACION_CLASE_NO_DECIDIDA)
    cumple_las_dos = _fila(0.05, "A6.b")
    no_cumple_ninguna = _fila(0.30, "A6.c")
    assert cumple_las_dos.paso.veredicto.tipo is TipoDeVeredicto.CUMPLE
    assert no_cumple_ninguna.paso.veredicto.tipo is TipoDeVeredicto.NO_CUMPLE
    assert M9.filas_de_fisuracion_no_decididas(
        (dividida, cumple_las_dos, no_cumple_ninguna)) == (dividida.codigo,)


def test_sin_clase_y_con_desacuerdo_detiene_con_el_criterio():
    filas = (_fila(0.15, "A6.losa_aproximacion.centro.inferior"),
             _fila(0.05, "A6.otra"))
    assert M9.clase_de_exposicion() is None    # sin valor de archivo
    with pytest.raises(CriterioPendienteError) as exc:
        M9.exigir_clase_de_exposicion(filas, "3+480")
    assert exc.value.clave == CLAVE
    assert "A6.losa_aproximacion.centro.inferior" in str(exc.value)
    assert "3+480" in str(exc.value) and "A6.otra" not in str(exc.value)


def test_con_la_clase_declarada_o_sin_desacuerdo_no_hace_nada():
    with declarados({CLAVE: M9.CLASE_EXPOSICION_2}):
        assert M9.exigir_clase_de_exposicion((_fila(0.15),), "T") is None
    assert M9.clase_de_exposicion() is None
    assert M9.exigir_clase_de_exposicion((_fila(0.05),), "T") is None


def test_el_servicio_lo_registra_como_bloqueo_que_cuenta():
    assert servicio.ETAPA_CLASE_DE_EXPOSICION.startswith(
        "clase de exposicion de la fisuracion")
    bloqueos = []
    servicio._etapa(bloqueos, servicio.FASE_ESTRUCTURAL,
                    servicio.ETAPA_CLASE_DE_EXPOSICION,
                    lambda: M9.exigir_clase_de_exposicion(
                        (_fila(0.15),), "T"))
    (b,) = bloqueos
    assert b.tipo.value == "CriterioPendienteError"
    assert not b.diferido_por_alcance
