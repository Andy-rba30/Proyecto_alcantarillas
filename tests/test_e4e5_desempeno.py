# -*- coding: utf-8 -*-
"""
--- E4/E5 por desempeño (2026-12-09) --- La estabilidad global sismica por
desplazamiento de Newmark y la de la configuracion licuada.

Lo que estas pruebas fijan:

  * el desplazamiento de la ec. A11.5.2-3 de AASHTO LRFD, a mano;
  * el admisible: con sustento, con fecha anterior al analisis, con la
    revision de consecuencias si pasa de 2 in, y con la firma de alguien
    distinto del autor;
  * el estatico NUNCA se acoge;
  * un FS sismico menor que 1/phi con el desplazamiento dentro del admisible:
    riesgo aceptado con la firma, y sin ella UNA condicion del cierre para
    todo el proyecto; un desplazamiento mayor es NO CUMPLE aunque el FS
    alcance;
  * el suelo licuado: NO CUMPLE salvo que la licuacion se trate por
    desempeño;
  * el titular cuenta los riesgos aceptados, nunca como cumplimiento.
"""

from __future__ import annotations

import copy
from types import SimpleNamespace

import pytest

from src import criterios_adoptados as ca
from src import indice_formulas as ind
from src import servicio
from src.modelos import CondicionAnalisis, DatoInvalidoError, \
    EstadoDeVerificacion
from src.modulos import M9_cabezal as M9
from src.modulos import ML_licuefaccion as ML
from tests.apoyo.aproximacion import REL_TRANSPORTE
from tests.apoyo.criterios import declarados

ABS_A_MANO_M = 2e-4     # la cuenta a mano del desplazamiento, en metros

FIRMA = {"quien": "el asesor", "rol": "asesor", "documento": "acta",
         "fecha": "2026-12-09"}
DESEMPENO = {"desplazamiento_admisible_m": 0.15,
             "fecha_admisible": "2026-12-08", "sustento": "de prueba",
             "k_max": 0.54, "PGV_m_s": 1.1727,
             "revision_consecuencias": "de prueba", "aceptado_por": [FIRMA]}
PAR = {"estatico": 1.6, "sismico": 1.05, "k_y": 0.27}


def _declarada(**cambios):
    d = {"documento": "doc", "fecha": "2026-12-09", "metodo": "LEM",
         "desempeno_sismico": copy.deepcopy(DESEMPENO),
         "entrada": {"E4": dict(PAR), "E5": dict(PAR)}}
    d.update(cambios)
    return d


# --- el desplazamiento ------------------------------------------------------

def test_newmark_a_mano():
    """k_y/k_max = 0.25/0.54 = 0.46296; PGV = 1.1727/0.0254 = 46.17 in/s:
    log d = -1.51 + 0.74·0.33446 + 3.27·log(0.53704) + 0.80·0.26761
            + 1.59·log(46.17) = -1.51 + 0.24750 - 0.88291 + 0.21409
            + 2.64626 = 0.71494; d = 5.187 in = 0.13176 m."""
    d = M9.desplazamiento_newmark(k_y=0.25, k_max=0.54, PGV=1.1727)
    assert d == pytest.approx(0.13176, abs=ABS_A_MANO_M)
    assert not M9.desplazamiento_newmark(k_y=0.54, k_max=0.54, PGV=1.0)
    # baja cuando k_y sube
    ds = [M9.desplazamiento_newmark(k_y=k, k_max=0.54, PGV=1.17)
          for k in (0.15, 0.2, 0.3, 0.4, 0.5)]
    assert ds == sorted(ds, reverse=True)
    with pytest.raises(DatoInvalidoError):
        M9.desplazamiento_newmark(k_y=0.0, k_max=0.54, PGV=1.0)


# --- la puerta --------------------------------------------------------------

def test_lo_declarado_se_normaliza_en_cada_extremo():
    n = M9.validar_estabilidad_global_declarada(_declarada())
    assert n["entrada"]["E4"]["k_y"] == pytest.approx(
        0.27, rel=REL_TRANSPORTE)
    d = n["entrada"]["desempeno_sismico"]
    assert d["desplazamiento_admisible_m"] == pytest.approx(
        0.15, rel=REL_TRANSPORTE)
    assert "asesor" in M9.texto_de_la_aceptacion(d)
    assert M9.aceptado(d)
    d = M9.validar_desempeno_sismico(
        {k: v for k, v in DESEMPENO.items() if k != "aceptado_por"},
        campo="x")
    assert not M9.aceptado(d)
    assert "SIN aceptacion" in M9.texto_de_la_aceptacion(d)
    # sin nada nuevo, la forma de siempre
    n = M9.validar_estabilidad_global_declarada(
        {"documento": "d", "fecha": "texto libre", "metodo": "m",
         "salida": {"E4": {"estatico": 1.6, "sismico": 1.2}}})
    assert set(n["salida"]) == {"E4", "documento", "fecha", "metodo"}


@pytest.mark.parametrize("cambio", [
    dict(desplazamiento_admisible_m=0.0), dict(k_max=-1), dict(PGV_m_s="1"),
    dict(fecha_admisible="08/12/2026"), dict(sustento=" "),
    dict(otro=1), dict(aceptado_por="el asesor"),
    dict(aceptado_por=[dict(FIRMA, rol="contratista")]),
    dict(aceptado_por=[{k: v for k, v in FIRMA.items() if k != "rol"}]),
])
def test_el_desempeno_mal_declarado_no_entra(cambio):
    with pytest.raises(DatoInvalidoError):
        M9.validar_estabilidad_global_declarada(_declarada(
            desempeno_sismico=dict(DESEMPENO, **cambio)))


def test_el_admisible_se_fija_antes_del_analisis():
    tarde = dict(DESEMPENO, fecha_admisible="2026-12-10")
    with pytest.raises(DatoInvalidoError) as exc:
        M9.validar_estabilidad_global_declarada(
            _declarada(desempeno_sismico=tarde))
    assert "antes del analisis" in str(exc.value)
    previo = M9.validar_desempeno_sismico(DESEMPENO, campo="x")
    M9.exigir_admisible_previo(previo, "2026-12-08", campo="x")
    with pytest.raises(DatoInvalidoError):     # y la del analisis es ISO
        M9.validar_estabilidad_global_declarada(_declarada(fecha="ayer"))


def test_mas_de_dos_pulgadas_pide_la_revision_de_consecuencias():
    sin = {k: v for k, v in DESEMPENO.items()
           if k != "revision_consecuencias"}
    with pytest.raises(DatoInvalidoError):
        M9.validar_estabilidad_global_declarada(
            _declarada(desempeno_sismico=sin))
    justo = dict(sin, desplazamiento_admisible_m=0.05)
    M9.validar_estabilidad_global_declarada(
        _declarada(desempeno_sismico=justo))


def test_k_y_sin_el_admisible_no_entra():
    d = _declarada()
    del d["desempeno_sismico"]
    with pytest.raises(DatoInvalidoError) as exc:
        M9.validar_estabilidad_global_declarada(d)
    assert "desempeno_sismico" in str(exc.value)


@pytest.mark.parametrize("malo", [0, -1.0, True, "0.3", float("nan")])
def test_los_campos_por_codigo_son_reales_positivos(malo):
    assert M9.validar_campos_por_codigo({"estatico": 1.6}, campo="x") == {}
    with pytest.raises(DatoInvalidoError):
        M9.validar_campos_por_codigo({"k_y": malo}, campo="x")


@pytest.mark.parametrize("fs, k_y, k_h, k_max, vale", [
    (1.05, 0.27, 0.25, 0.54, True), (1.05, 0.22, 0.25, 0.54, False),
    (0.90, 0.22, 0.25, 0.54, True), (0.90, 0.27, 0.25, 0.54, False),
    (1.05, 0.27, 0.25, 0.45, False), (1.00, 0.25, 0.25, 0.50, True),
])
def test_el_fs_y_k_y_hablan_del_mismo_analisis(fs, k_y, k_h, k_max, vale):
    def prueba():
        M9.exigir_coherencia(fs, k_y, k_h, {"k_max": k_max}, 0.5, campo="x")
    if vale:
        prueba()
    else:
        with pytest.raises(DatoInvalidoError):
            prueba()


# --- las filas --------------------------------------------------------------

@pytest.fixture(scope="module")
def informe():
    """La octava de referencia: A-14 declara E4/E5 por desempeño."""
    return ind.correr_referencia(ind.CORRIDAS_DE_REFERENCIA[7])


@pytest.fixture
def entorno():
    """Lo que las filas de E4 y E5 leen de un cabezal."""
    return SimpleNamespace(id_punto="T", extremo="entrada")


def _filas(entorno, condicion=CondicionAnalisis.SISMICO, k_h=0.25,
           aceptada=None, par=None, **desempeno):
    declarada = M9.validar_estabilidad_global_declarada(_declarada(
        desempeno_sismico=dict(DESEMPENO, **desempeno),
        entrada={"E4": dict(PAR, **(par or {}))}))["entrada"]
    entorno.estabilidad_global = dict(declarada,
                                      licuacion_aceptada=aceptada)
    with declarados({"fila_phi_estabilidad_global":
                     "parametros_variables_o_limitados"}):
        filas, _ = M9._filas_globales_declaradas(
            entorno, condicion, ca.valor("marco_estabilidad_cabezal"),
            "sis.e" if condicion is CondicionAnalisis.SISMICO else "est.e",
            k_h=k_h)
    return {v.codigo: v for v in filas}


CUMPLE, NO_CUMPLE, INDICADOR = (EstadoDeVerificacion.CUMPLE,
                                EstadoDeVerificacion.NO_CUMPLE,
                                EstadoDeVerificacion.INDICADOR)


def test_dentro_del_admisible_y_aceptado_es_riesgo_y_no_cumplimiento(entorno):
    f = _filas(entorno)
    assert f["E4N-LRFD.sis.e"].estado is INDICADOR
    assert f["E4-LRFD.sis.e"].estado is INDICADOR
    assert "no es un cumplimiento" in \
        f["E4-LRFD.sis.e"].paso.veredicto.explicacion
    assert "0.5·k_h0" in str(f["E4N-LRFD.sis.e"].paso.sustitucion)
    assert all(v.cumple for v in f.values())      # no detiene el punto


@pytest.mark.parametrize("cambio", [
    dict(aceptado_por=None), dict(aceptado_por=[dict(FIRMA, rol="autor")])])
def test_sin_la_firma_de_otro_es_condicion_y_no_riesgo(entorno, cambio):
    f = _filas(entorno, **cambio)
    for codigo in ("E4N-LRFD.sis.e", "E4-LRFD.sis.e"):
        assert f[codigo].estado is INDICADOR
        texto = f[codigo].paso.veredicto.explicacion
        assert "condicion del cierre" in texto.lower()
        assert "riesgo aceptado" not in texto.lower()
        assert "no un cumplimiento" in texto or "no es un cumpl" in texto


def test_fuera_del_admisible_no_cumple_ni_con_el_fs(entorno):
    f = _filas(entorno, desplazamiento_admisible_m=0.05)
    assert f["E4N-LRFD.sis.e"].estado is NO_CUMPLE
    assert f["E4-LRFD.sis.e"].estado is NO_CUMPLE
    f = _filas(entorno, desplazamiento_admisible_m=0.05,
               par=dict(sismico=1.15, k_y=0.30))
    assert f["E4-LRFD.sis.e"].estado is CUMPLE
    assert f["E4N-LRFD.sis.e"].estado is NO_CUMPLE
    f = _filas(entorno, par=dict(sismico=1.15, k_y=0.30))
    assert f["E4N-LRFD.sis.e"].estado is CUMPLE


def test_el_estatico_nunca_se_acoge(entorno):
    f = _filas(entorno, condicion=CondicionAnalisis.ESTATICO,
               par=dict(estatico=1.45))
    assert f["E4-LRFD.est.e"].estado is NO_CUMPLE
    assert not any(c.startswith(("E4N", "E4L")) for c in f)


def test_el_suelo_licuado(entorno):
    f = _filas(entorno, par=dict(post_licuacion=0.3))
    assert f["E4L-LRFD.sis.e"].estado is NO_CUMPLE
    for aceptada, dice in ((M9.LICUACION_ACEPTADA, "RIESGO ACEPTADO"),
                           (M9.LICUACION_SIN_FIRMA, "CONDICION DEL CIERRE")):
        f = _filas(entorno, aceptada=aceptada, par=dict(post_licuacion=0.3))
        assert f["E4L-LRFD.sis.e"].estado is INDICADOR
        texto = f["E4L-LRFD.sis.e"].paso.veredicto.explicacion
        assert "fluye" in texto and dice in texto
    f = _filas(entorno, par=dict(post_licuacion=1.2))
    assert f["E4L-LRFD.sis.e"].estado is CUMPLE


# --- el titular -------------------------------------------------------------

def test_el_titular_los_cuenta_como_riesgos(informe, monkeypatch):
    p = next(q for q in informe.puntos if q.punto.id == "A-14")
    riesgos = p.riesgos_de_la_global()
    assert [(r.clase, r.que.split(",")[0]) for r in riesgos] == [
        (servicio.RIESGO_GLOBAL_SISMICO, "cabezal de entrada"),
        (servicio.RIESGO_GLOBAL_LICUADA, "cabezal de entrada")]
    assert "asesor de PRUEBA" in riesgos[0].aceptado_por
    assert set(r.clase for r in riesgos) <= set(
        r.clase for r in informe.riesgos_aceptados())
    # la salida declara E4/E5 sin la configuracion licuada: la evalua el
    # estudio de la licuacion por desempeño, y ya la cuenta la 0B.1...
    def condiciones():
        return [c for c in p.condiciones_del_cierre()
                if c.clase == servicio.CONDICION_GLOBAL_LICUADA]
    assert condiciones() == []
    # ... pero con una mitigacion declarada, que nadie verifica, es condicion
    monkeypatch.setattr(p, "licuefaccion_declarada", {
        k: v for k, v in p.licuefaccion_declarada.items()
        if k != ML.CAMPO_ENFOQUE})
    assert len(condiciones()) == 1 and "salida" in condiciones()[0].que


@pytest.mark.parametrize("firmas", [(), (dict(FIRMA, rol="autor"),)])
def test_sin_firma_el_titular_lo_cuenta_una_vez_como_condicion(
        informe, monkeypatch, firmas):
    """Una condicion para todo el proyecto, y ningun riesgo aceptado."""
    clase = servicio.CONDICION_DESPLAZAMIENTO_SIN_ACEPTACION
    assert clase not in [c.clase for c in informe.condiciones_del_cierre()]
    for p in informe.puntos:
        for e in p.cabezal.estabilidad if p.cabezal else ():
            d = (e.global_declarada or {}).get("desempeno_sismico")
            if d is not None:
                monkeypatch.setitem(d, "aceptado_por", firmas)
    cond = [c for c in informe.condiciones_del_cierre() if c.clase == clase]
    assert len(cond) == 1 and cond[0].punto is None
    assert "1 obra: A-14" in cond[0].que and "aceptado_por" in cond[0].dato
    assert "sin aceptar" in servicio.ROTULOS_DE_CONDICION[clase]
    p = next(q for q in informe.puntos if q.punto.id == "A-14")
    assert [r.clase for r in p.riesgos_de_la_global()] == [
        servicio.RIESGO_GLOBAL_LICUADA]
