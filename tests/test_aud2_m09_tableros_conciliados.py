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


# --- banco de iter17 --- La 3.2 juzga solo las obras cuyo caudal depende de
# la lluvia. Se arma sobre el mismo expediente: la serie con un año 2017 FEN
# añadido (la de Bernal 1964-2023 lo trae) y, segun la prueba, una de las
# dos obras pasada a cruce de canal (Familia C: la Fase 1-bis no la toca y
# su caudal queda en None) o con el caudal declarado.

def _con_2017(informe):
    from src.modelos import RegistroDeLluvia
    h = informe.hidrologia
    estaciones = {
        nombre: replace(serie, registros=serie.registros + (
            RegistroDeLluvia(anio=2017, p24_mm=serie.registros[-1].p24_mm,
                             fen=True),))
        for nombre, serie in h.estaciones.items()}
    return replace(informe, hidrologia=replace(h, estaciones=estaciones))


def _con_el_segundo(informe, **cambios):
    tubo, marco = informe.puntos
    return replace(informe, puntos=(tubo, replace(marco, **cambios)))


def test_con_2017_y_todo_calculado_la_3_2_queda_resuelta(informe):
    f = _por_item(_con_2017(informe))["3.2"]
    assert f.estado == M11.ESTADO_FILA_RESUELTA
    assert "2017 esta (FEN)" in f.como
    assert "El caudal de las 2 obras que dependen de la lluvia" in f.como
    assert "Q declarado" not in f.como


def test_un_cruce_de_canal_no_deja_la_3_2_abierta_y_se_nombra(informe):
    from src.modelos import Familia
    marco = informe.puntos[1]
    cruce = _con_el_segundo(
        _con_2017(informe), caudal=None,
        punto=replace(marco.punto, familia=Familia.C))
    f = _por_item(cruce)["3.2"]
    assert f.estado == M11.ESTADO_FILA_RESUELTA
    assert "El caudal de las 1 obras que dependen de la lluvia" in f.como
    assert f"{marco.punto.id}: Q declarado, no depende de la serie" in f.como
    # --- auditoria Fable 09/12 (M-5) --- lo que el cruce si abre es la 3.1:
    # su caudal no lo confirma el operador del canal.
    assert [x.item for x in M11.filas_abiertas_de_criticidad_maxima(cruce)]         == ["3.1"]


def test_una_obra_A_con_Q_declarado_si_deja_la_3_2_abierta(informe):
    from src.modelos import ORIGEN_CAUDAL_DECLARADO
    marco = informe.puntos[1]
    declarada = _con_el_segundo(
        _con_2017(informe),
        caudal=replace(marco.caudal, origen=ORIGEN_CAUDAL_DECLARADO))
    f = _por_item(declarada)["3.2"]
    assert f.abierta and f.criticidad_maxima
    assert f"el caudal de {marco.punto.id} depende de la lluvia" in f.como
    assert "Q declarado, no depende" not in f.como


def test_sin_obras_que_dependan_de_la_lluvia_la_3_2_no_gobierna(informe):
    from src.modelos import Familia
    solo_cruces = replace(_con_2017(informe), puntos=tuple(
        replace(p, caudal=None, punto=replace(p.punto, familia=Familia.C))
        for p in informe.puntos))
    f = _por_item(solo_cruces)["3.2"]
    assert f.estado == M11.ESTADO_FILA_NO_GOBIERNA
    assert "Q declarado, no depende de la serie" in f.como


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
