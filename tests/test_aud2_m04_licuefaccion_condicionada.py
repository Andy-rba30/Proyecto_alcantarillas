# -*- coding: utf-8 -*-
"""
--- aud2 M-04 --- «Licua» con una mitigacion declarada no es un cumplimiento.

La segunda auditoria Fable (07/12, M-04) leyo en `ML_licuefaccion` que
bastaba un texto de mitigacion para que la Fase 0-bis dijera CUMPLE, con la
nota «Una mitigacion declarada no se verifica», y que ningun modulo del
cabezal leia el resultado: las filas sismicas usaban el suelo sin degradar.
Estas pruebas fijan:

  * con «licua», la fila 0B.1 es INDICADOR (condicionada), no CUMPLE;
  * cuenta como condicion del cierre (B-01), con el dato que la levanta;
  * las filas sismicas E1 a E3 de los cabezales llevan la condicion en la
    explicacion de su paso y en sus avisos, sin cambiar su veredicto; las
    estaticas no se tocan.
"""

from __future__ import annotations

from src import servicio
from src.modelos import CondicionAnalisis, EstadoDeVerificacion
from src.modulos import M9_cabezal as M9
from src.modulos import ML_licuefaccion as ML
from tests.test_t7b_cabezal_estabilidad import tanteo  # noqa: F401  (fixture)
from tests.test_cierre_expediente import informe  # noqa: F401  (fixture)
from tests.test_ve7_lote_c_licuefaccion import declarada  # noqa: F401  (fixture)

CONDICION = "condicion de prueba: el suelo licua y nadie lo verifica"


def test_la_condicion_solo_existe_con_licua_e_indicador(declarada):
    informe = declarada[0]
    con = [p for p in informe.puntos if p.licuefaccion is not None]
    assert con
    for p in con:
        assert p.licuefaccion.estado is EstadoDeVerificacion.INDICADOR
        assert p.licuefaccion.paso.veredicto.explicacion.endswith(
            "CONDICIONADO a que la mitigacion funcione")
        assert ML.condicion_de_licuefaccion(p.licuefaccion)
    assert ML.condicion_de_licuefaccion(None) is None


def test_licua_cuenta_como_condicion_del_cierre(declarada):
    informe = declarada[0]
    for p in informe.puntos:
        clases = [c for c in p.condiciones_del_cierre()
                  if c.clase == servicio.CONDICION_LICUEFACCION]
        if p.licuefaccion is None:
            assert not clases
            continue
        assert len(clases) == 1
        assert ML.CLAVE_LICUEFACCION_EMS in clases[0].dato


def test_las_filas_sismicas_del_cabezal_llevan_la_condicion(informe):
    """El expediente de dos obras de la iteracion 17 declara «licua»."""
    con_cabezal = [p for p in informe.puntos
                   if p.licuefaccion is not None and p.cabezal is not None
                   and p.cabezal.estabilidad]
    assert con_cabezal, "la corrida de prueba no llego al cabezal"
    for p in con_cabezal:
        for e in p.cabezal.estabilidad:
            for v in e.verificaciones:
                condicionada = "CONDICIONADO" in v.paso.veredicto.explicacion
                assert condicionada is (
                    e.condicion is CondicionAnalisis.SISMICO), v.codigo
                assert any("CONDICIONADAS" in a for a in v.avisos) is \
                    (e.condicion is CondicionAnalisis.SISMICO)


def test_condicionar_no_cambia_veredictos_ni_toca_lo_estatico(tanteo):
    for condicion in (CondicionAnalisis.ESTATICO, CondicionAnalisis.SISMICO):
        e = M9.ensamble_estabilidad(tanteo, condicion)
        c = M9.condicionar_por_licuefaccion(e, CONDICION)
        if condicion is CondicionAnalisis.ESTATICO:
            assert c is e
            continue
        assert [v.estado for v in c.verificaciones] == \
            [v.estado for v in e.verificaciones]
        assert [v.paso.veredicto.tipo for v in c.verificaciones] == \
            [v.paso.veredicto.tipo for v in e.verificaciones]
        for v in c.verificaciones:
            assert v.paso.veredicto.explicacion.endswith(
                "CONDICIONADO: " + CONDICION)
        assert any(CONDICION in a for a in c.avisos)
