# -*- coding: utf-8 -*-
"""
--- aud2 M-05 --- El suelo de fundacion entra con la traza de su documento.

La segunda auditoria Fable (07/12, M-05) leyo que el validador de
`suelo_fundacion` solo admitia los parametros, y que el origen se rotulaba
siempre «dato externo del punto (`suelo_fundacion`), del EMS»: las 29 obras
traian phi 34, c 0 y gamma 21 sin documento, y ese phi decide el ancho de las
zapatas. Estas pruebas fijan:

  * el dato de un PUNTO exige `documento`, `fecha` y `metodo` (como
    `estabilidad_global_declarada`); el criterio de corredor los admite y su
    procedencia la lleva la sesion;
  * el origen imprime la traza (o dice que no la hay) y ya no dice «del EMS»;
  * E1 y E3 del cabezal imprimen los parametros del suelo con su origen.
"""

from __future__ import annotations

import pytest

from src.modelos import DatoInvalidoError
from src.modulos import M9_cabezal as M9
from tests.test_cierre_expediente import informe  # noqa: F401  (fixture)
from tests.apoyo.criterios import declarados

PARAMETROS = {"cohesivo": False, "c_kpa": 0.0, "phi_grados": 34.0,
              "gamma_kn_m3": 21.0}
TRAZA = {"documento": "EMS de prueba, calicata C-3", "fecha": "2026-12-01",
         "metodo": "corte directo consolidado drenado"}


def test_el_punto_exige_la_traza_y_el_corredor_la_admite():
    con = M9.validar_suelo_fundacion_del_punto(dict(PARAMETROS, **TRAZA),
                                               id_punto="T")
    assert {k: con[k] for k in M9.CAMPOS_TRAZA_SUELO} == TRAZA
    for falta in M9.CAMPOS_TRAZA_SUELO:
        sin = {k: v for k, v in dict(PARAMETROS, **TRAZA).items()
               if k != falta}
        with pytest.raises(DatoInvalidoError) as exc:
            M9.validar_suelo_fundacion_del_punto(sin, id_punto="T")
        assert falta in str(exc.value)
    with pytest.raises(DatoInvalidoError):
        M9.validar_suelo_fundacion_del_punto(
            dict(PARAMETROS, **dict(TRAZA, documento="  ")))
    # El de corredor (y el validador de parametros) la admite sin exigirla.
    assert M9.validar_suelo_fundacion(dict(PARAMETROS)) == PARAMETROS
    assert M9.validar_suelo_fundacion(dict(PARAMETROS, **TRAZA))[
        "metodo"] == TRAZA["metodo"]


def test_el_origen_imprime_la_traza_y_no_dice_del_ems():
    _s, origen = M9.suelo_de_fundacion(dict(PARAMETROS, **TRAZA))
    assert M9.traza_del_suelo(TRAZA) in origen
    assert "del EMS" not in origen
    _s, origen = M9.suelo_de_fundacion(dict(PARAMETROS))
    assert "sin documento declarado" in origen and "del EMS" not in origen
    assert M9.traza_del_suelo(PARAMETROS) == ""
    with declarados({"c_phi_fundacion": dict(PARAMETROS)}):
        _s, origen = M9.suelo_de_fundacion()
    assert origen.startswith("criterio de corredor 'c_phi_fundacion' ")
    assert "del EMS" not in origen


def test_e1_y_e3_del_cabezal_imprimen_el_suelo_con_su_origen(informe):
    vistos = 0
    for p in informe.puntos:
        if p.cabezal is None:
            continue
        for e in p.cabezal.estabilidad:
            for v in e.verificaciones:
                if not v.codigo.startswith(("E1-", "E3-")):
                    continue
                suelo = [m for m in v.paso.sustitucion
                         if m.simbolo == "suelo de fundacion"]
                assert len(suelo) == 1, v.codigo
                assert "D-13" in suelo[0].procedencia
                assert "phi_f = 34 grados" in str(suelo[0].valor)
                vistos += 1
    assert vistos, "la corrida de prueba no llego a la estabilidad"


def test_la_magnitud_del_suelo_es_vacia_sin_origen():
    assert M9._magnitud_del_suelo(PARAMETROS, "") == ()
    (m,) = M9._magnitud_del_suelo(PARAMETROS, "de prueba")
    assert m.procedencia == "de prueba" and "friccionante" in m.valor
