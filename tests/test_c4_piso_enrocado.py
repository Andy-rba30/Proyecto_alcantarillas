"""
--- cierre C4 (auditoria del 2026-12-06, hallazgo I3) --- El piso
constructivo de la capa de enrocado de salida en TODAS las ramas de la Fase 6.

Criterios 'espesor_min_practico_enrocado_m' [C] (HEC-11 Sec. 4.3, 0.30 m) y
'clase_min_enrocado' [C] (Clase 1 de la Tabla 10.1 de HEC-14, D50 = 0.125
m), aplicados por `M6._piso_constructivo` (paso 6.6d) despues de la regla.
"""

from __future__ import annotations

import dataclasses
import math

import pytest

from src import criterios_adoptados as ca
from src.constantes_normativas import (
    G_LAUSHEY, HEC11_ENROCADO_ESPESOR_MIN_M, HEC14_TABLA_10_1, LAUSHEY_K)
from src.modelos import DatoInvalidoError, Magnitud
from src.modulos import M6_proteccion as M6
from tests.apoyo.aproximacion import REL_TRANSPORTE

# TOLERANCIAS, con nombre:
#   REL_FORMULA  un numero que sale de una formula de M6 con los datos del
#                test (Laushey invertido, k·d50): solo el redondeo de doble.
REL_FORMULA = 1e-9


def _V(valor: float) -> Magnitud:
    return Magnitud("V_salida", valor, "m/s", "dato del test")


def _V_para_d50(d50: float) -> float:
    """La velocidad que da ese d50 de Laushey (inversa de `laushey_d50`)."""
    V = 1.0
    escala = d50 / M6.laushey_d50(V=V)
    return V * math.sqrt(escala)


def _con(monkeypatch, clave, valor):
    original = ca.CRITERIOS[clave]
    monkeypatch.setitem(ca.CRITERIOS, clave,
                        dataclasses.replace(original, valor=valor))


def test_los_criterios_son_C_y_valen_lo_que_decidio_el_autor():
    e = ca.CRITERIOS[M6.CRITERIO_ESPESOR_MIN_PRACTICO]
    c = ca.CRITERIOS[M6.CRITERIO_CLASE_MIN]
    assert e.etiqueta == "C" and c.etiqueta == "C"
    assert e.valor == pytest.approx(HEC11_ENROCADO_ESPESOR_MIN_M, rel=REL_FORMULA)
    assert e.valor == pytest.approx(0.30, rel=REL_FORMULA)
    assert c.valor == 1
    assert HEC14_TABLA_10_1[0][0] == 1
    assert HEC14_TABLA_10_1[0][1] == pytest.approx(0.125, rel=REL_TRANSPORTE)


def test_piedra_de_4_mm_sale_con_clase_1_y_30_cm():
    """La prueba del plan: d50 = 0.004 m -> piedra de Clase 1 y 0.30 m o mas."""
    p = M6.proteccion_salida(V=_V(_V_para_d50(0.004)))
    assert p.d50_laushey == pytest.approx(0.004, rel=REL_FORMULA)
    assert p.d50 == pytest.approx(0.125, rel=REL_FORMULA)
    assert p.espesor == pytest.approx(0.30, rel=REL_FORMULA)
    assert p.rige_el_piso
    # el adoptado se sigue publicando, como antes
    assert p.espesor_adoptado == pytest.approx(
        ca.valor(M6.CRITERIO_ESPESOR) * 0.004, rel=REL_FORMULA)
    piso = [x for x in p.pasos if x.codigo == "6.6d"]
    assert len(piso) == 1
    assert piso[0].fundamento_id == "F6.PISO_ENROCADO"
    assert set(piso[0].citas_textuales) == {"HEC11.4.3#300_MM",
                                            "HEC14.10.2#T10_1"}
    assert "clase 1" in piso[0].resultado.procedencia
    assert "espesor" in piso[0].resultado.procedencia
    # el filtro mira la piedra que rige, no la de 4 mm
    assert p.filtro.granular.d50_enrocado == pytest.approx(0.125, rel=REL_FORMULA)


def test_con_piedra_grande_el_piso_no_gobierna():
    p = M6.proteccion_salida(V=_V(_V_para_d50(0.40)))
    assert p.d50 == pytest.approx(0.40, rel=REL_FORMULA)
    assert p.espesor == pytest.approx(ca.valor(M6.CRITERIO_ESPESOR) * 0.40, rel=REL_FORMULA)
    assert not p.rige_el_piso
    piso = [x for x in p.pasos if x.codigo == "6.6d"][0]
    assert "no gobierna" in piso.resultado.procedencia


def test_solo_el_espesor_cuando_la_piedra_pasa_la_clase_minima():
    """d50 = 0.15 m: pasa la Clase 1, pero 1.75 * 0.15 = 0.2625 < 0.30."""
    p = M6.proteccion_salida(V=_V(_V_para_d50(0.15)))
    assert p.d50 == pytest.approx(0.15, rel=REL_FORMULA)
    assert p.espesor == pytest.approx(0.30, rel=REL_FORMULA)
    assert p.rige_el_piso
    piso = [x for x in p.pasos if x.codigo == "6.6d"][0]
    assert "en el espesor" in piso.resultado.procedencia


def test_rige_tambien_con_la_regla_manual(monkeypatch):
    _con(monkeypatch, M6.CRITERIO_REGLA, M6.REGLA_MANUAL)
    p = M6.proteccion_salida(V=_V(_V_para_d50(0.004)))
    assert p.d50 == pytest.approx(0.125, rel=REL_FORMULA)
    assert p.espesor == pytest.approx(0.30, rel=REL_FORMULA)


def test_otra_clase_minima_sube_la_piedra_y_el_multiplo(monkeypatch):
    """Con la Clase 3 (D50 = 0.25 m) el k·d50 de la piedra que sube rige."""
    _con(monkeypatch, M6.CRITERIO_CLASE_MIN, 3)
    p = M6.proteccion_salida(V=_V(_V_para_d50(0.004)))
    assert p.d50 == pytest.approx(0.25, rel=REL_FORMULA)
    assert p.espesor == pytest.approx(
        max(ca.valor(M6.CRITERIO_ESPESOR) * 0.25, 0.30), rel=REL_FORMULA)


def test_una_clase_que_la_tabla_no_tiene_es_dato_invalido(monkeypatch):
    _con(monkeypatch, M6.CRITERIO_CLASE_MIN, 7)
    with pytest.raises(DatoInvalidoError) as exc:
        M6.proteccion_salida(V=_V(1.0))
    assert exc.value.campo == M6.CRITERIO_CLASE_MIN


def test_un_espesor_minimo_no_positivo_es_dato_invalido(monkeypatch):
    _con(monkeypatch, M6.CRITERIO_ESPESOR_MIN_PRACTICO, 0.0)
    with pytest.raises(DatoInvalidoError) as exc:
        M6.proteccion_salida(V=_V(1.0))
    assert exc.value.campo == M6.CRITERIO_ESPESOR_MIN_PRACTICO


def test_laushey_de_la_prueba_es_la_del_modulo():
    """La inversa del helper es coherente con la formula del Manual."""
    assert M6.laushey_d50(V=2.0) == pytest.approx(4.0 / (3.1 * 9.8), rel=REL_FORMULA)
    assert LAUSHEY_K > 0 and G_LAUSHEY > 0
