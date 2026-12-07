# -*- coding: utf-8 -*-
"""
--- aud2 M-09 --- Los Tableros 1 a 3 conciliados con la corrida.

La segunda auditoria Fable (07/12, M-09) leyo en la seccion 4 de una
memoria cerrada «2.1 ... Abierta» y «3.1 ... Maxima» bajo «Lo de aqui abajo
no esta resuelto», aunque la corrida ya resolvia parte de esas filas. La
hoja de ruta no se toca; cada fila lleva lo que la corrida dice de ella, y
una fila abierta de criticidad maxima es una condicion del cierre (B-01).

Usa el expediente de dos obras de `tests/test_cierre_expediente.py`
(iteracion 17 candidata, serie de Bernal 1964-2015).
"""

from __future__ import annotations

from dataclasses import replace

from src import servicio
from src.modelos import ALCANCE_PERFIL
from src.modulos import M11_reporte as M11
from tests.test_cierre_expediente import informe  # noqa: F401  (fixture)


def _por_item(informe):
    return {f.item: f for f in M11.conciliar_tableros(
        M11.tableros_pendientes(), informe)}


def test_las_filas_que_la_hoja_cerro_siguen_cerradas(informe):
    filas = _por_item(informe)
    for item in ("1.1", "1.2", "1.3", "2.3", "2.4", "2.5"):
        assert filas[item].estado == M11.ESTADO_FILA_CERRADA, item


def test_la_corrida_resuelve_las_filas_que_tiene_con_que_resolver(informe):
    filas = _por_item(informe)
    assert filas["2.2"].estado == M11.ESTADO_FILA_RESUELTA
    assert "'Mw_licuefaccion' = 8.0" in filas["2.2"].como
    assert filas["3.4"].estado == M11.ESTADO_FILA_RESUELTA
    assert filas["3.1"].estado == M11.ESTADO_FILA_RESUELTA
    assert filas["3.1"].criticidad_maxima
    assert "cota_TW" in filas["3.1"].como
    for item in ("2.1", "3.5"):
        assert filas[item].estado == M11.ESTADO_FILA_NO_GOBIERNA, item


def test_la_serie_sin_2017_deja_la_3_2_abierta_y_lo_dice(informe):
    """
    Los años se leen de la fila, no del codigo; la serie de Bernal termina
    en 2015 y no tiene 2017: la fila queda abierta, contestada.
    """
    f = _por_item(informe)["3.2"]
    assert f.abierta and f.criticidad_maxima
    assert "1983 esta (FEN)" in f.como and "1998 esta (FEN)" in f.como
    assert "2017 NO esta" in f.como


def test_una_fila_abierta_de_criticidad_maxima_es_condicion_del_cierre(informe):
    abiertas = M11.filas_abiertas_de_criticidad_maxima(informe)
    assert [f.item for f in abiertas] == ["3.2"]
    del_tablero = [c for c in informe.condiciones_del_cierre()
                   if c.clase == servicio.CONDICION_TABLERO]
    assert len(del_tablero) == 1 and del_tablero[0].punto is None
    assert "fila 3.2 del Tablero 3" in del_tablero[0].que
    assert "1 fila de criticidad maxima abierta" in informe.titular_del_cierre()


def test_a_nivel_de_perfil_los_tableros_no_cuentan(informe):
    perfil = replace(informe, alcance=ALCANCE_PERFIL)
    assert M11.filas_abiertas_de_criticidad_maxima(perfil) == ()


def test_la_memoria_imprime_la_columna_de_la_corrida(informe):
    html = M11.bloque_pendientes(
        M11.tableros_pendientes(), (), informe.contexto,
        alcance=informe.alcance,
        conciliadas=M11.conciliar_tableros(M11.tableros_pendientes(),
                                           informe))
    assert "<th>En esta corrida</th>" in html
    assert M11.ESTADO_FILA_RESUELTA in html
    assert "Condicion del cierre:</b> abierta con criticidad maxima" in html
