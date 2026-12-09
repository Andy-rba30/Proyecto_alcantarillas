# -*- coding: utf-8 -*-
"""
--- aud3 B-2 --- El suelo de fundacion del cabezal en dos estratos.

La auditoria Fable del 09/12 (B-2) hallo que E1 y E3 de los cabezales salian
«cumple» con el phi de una capa de reemplazo de 0.60 m, sin verificar el
terreno natural que tiene debajo. Estas pruebas fijan:

  * la validacion de `espesor_capa_m` y `estrato_inferior` (con su traza);
  * E1b: la resistencia de dos estratos de AASHTO LRFD 10.6.3.1.2d y f, a mano;
  * E3b: el deslizamiento en el contacto, a mano;
  * que las dos filas salen en el cabezal y en el alero, deciden, y pueden dar
    NO CUMPLE;
  * las condiciones del cierre: la capa sin estrato declarado (por cabezal) y
    el suelo fino sin su resistencia no drenada (por punto);
  * que el JSON y la CLI imprimen el suelo de E1 y E3 y su traza.
"""

from __future__ import annotations

import math
from types import SimpleNamespace

import pytest

import cli
from src import indice_formulas as ind
from src import servicio
from src.modelos import CondicionAnalisis, DatoInvalidoError, \
    MetodoNoEvaluableError
from src.modulos import M9_cabezal as M9
from src.tolerancias import TOL_UMBRAL_NORMATIVO
from tests.apoyo.aproximacion import REL_TRANSPORTE

# Las cifras de control de la cuenta a mano llevan cinco decimales (o tres,
# en kPa); la segunda es la del exponente con cuatro cifras en la mano.
ABS_A_MANO = 1e-5
ABS_A_MANO_KPA = 1e-3
REL_A_MANO = 1e-4

CAPA = {"cohesivo": False, "c_kpa": 0.0, "phi_grados": 34.0,
        "gamma_kn_m3": 21.0}
TRAZA = {"documento": "EMS de prueba", "fecha": "2026-12-01",
         "metodo": "correlacion de prueba"}
NATURAL = dict({"cohesivo": False, "c_kpa": 0.0, "phi_grados": 26.0,
                "gamma_kn_m3": 15.7}, **TRAZA)


def _suelo(**cambios):
    return dict(CAPA, **TRAZA, espesor_capa_m=0.6,
                estrato_inferior=dict(NATURAL), **cambios)


# --- la validacion ----------------------------------------------------------

def test_la_capa_y_el_estrato_se_validan_con_su_traza():
    s = M9.validar_suelo_fundacion_del_punto(_suelo(), id_punto="T")
    assert s["espesor_capa_m"] == pytest.approx(0.6, rel=REL_TRANSPORTE)
    assert s["estrato_inferior"] == NATURAL
    assert M9.tiene_dos_estratos(s) and not M9.falta_el_estrato_inferior(s)
    solo = {k: v for k, v in _suelo().items() if k != "estrato_inferior"}
    s = M9.validar_suelo_fundacion_del_punto(solo)
    assert M9.falta_el_estrato_inferior(s) and not M9.tiene_dos_estratos(s)
    s = M9.validar_suelo_fundacion_del_punto(dict(CAPA, **TRAZA))
    assert not M9.falta_el_estrato_inferior(s)
    assert not M9.tiene_dos_estratos(s)


@pytest.mark.parametrize("cambio, campo", [
    (dict(espesor_capa_m=0.0), "suelo_fundacion.espesor_capa_m"),
    (dict(espesor_capa_m="0.6"), "suelo_fundacion.espesor_capa_m"),
    (dict(espesor_capa_m=True), "suelo_fundacion.espesor_capa_m"),
    (dict(estrato_inferior=7), "suelo_fundacion.estrato_inferior"),
    (dict(estrato_inferior={k: v for k, v in NATURAL.items()
                            if k != "metodo"}),
     "suelo_fundacion.estrato_inferior"),
    (dict(estrato_inferior=dict(NATURAL, espesor_capa_m=1.0)),
     "suelo_fundacion.estrato_inferior"),
    (dict(estrato_inferior=dict(NATURAL, c_u_kpa=-1.0)),
     "suelo_fundacion.estrato_inferior.c_u_kpa"),
    (dict(estrato_inferior=dict(NATURAL, phi_grados=50.0)),
     "suelo_fundacion.estrato_inferior.phi_grados"),
])
def test_lo_que_la_validacion_rechaza(cambio, campo):
    with pytest.raises(DatoInvalidoError) as exc:
        M9.validar_suelo_fundacion_del_punto(dict(_suelo(), **cambio),
                                             id_punto="T")
    assert exc.value.campo == campo


def test_el_estrato_sin_el_espesor_de_la_capa_no_entra():
    sin = {k: v for k, v in _suelo().items() if k != "espesor_capa_m"}
    with pytest.raises(DatoInvalidoError) as exc:
        M9.validar_suelo_fundacion_del_punto(sin)
    assert "espesor_capa_m" in str(exc.value)


# --- E1b, la resistencia de dos estratos ------------------------------------

def test_portante_de_dos_estratos_a_mano():
    """10.6.3.1.2f-1 y -2 con c_1 = 0, en la mano:
    sen²34 = 0.31270; K = 0.68730/1.31270 = 0.52358; tan 34 = 0.67451;
    exp(2·0.52358·0.67451·0.6/2.0) = exp(0.21190) = 1.23602."""
    d = M9.portante_en_dos_estratos(q_1=600.0, q_2=200.0, B=2.0, H_s2=0.6,
                                    phi_1=34.0)
    assert d.K == pytest.approx(0.52358, abs=ABS_A_MANO)
    assert d.reparto == pytest.approx(1.23602, abs=ABS_A_MANO)
    assert d.q_n == pytest.approx(247.204, abs=ABS_A_MANO_KPA)
    # 10.6.3.1.2d-1: 3·2·ln 3/(2·1) = 3.2958 m
    assert d.H_crit == pytest.approx(3.29584, abs=ABS_A_MANO)
    # con L = 4 m, B/L = 0.5: el exponente por 1.5 y H_crit entre 1.5
    d = M9.portante_en_dos_estratos(q_1=600.0, q_2=200.0, B=2.0, H_s2=0.6,
                                    phi_1=34.0, longitud=4.0)
    assert d.q_n == pytest.approx(200.0 * math.exp(1.5 * 0.211898), rel=REL_A_MANO)
    assert d.H_crit == pytest.approx(3.29584 / 1.5, abs=ABS_A_MANO)


def test_la_portante_de_dos_estratos_no_pasa_de_la_capa():
    # bajo H_crit, el estrato inferior no rige
    d = M9.portante_en_dos_estratos(q_1=600.0, q_2=200.0, B=2.0, H_s2=3.5,
                                    phi_1=34.0)
    assert d.q_n == pytest.approx(600.0, rel=REL_TRANSPORTE)
    assert d.H_s2 > d.H_crit
    # un estrato inferior mas resistente tampoco
    d = M9.portante_en_dos_estratos(q_1=200.0, q_2=600.0, B=2.0, H_s2=0.6,
                                    phi_1=34.0)
    assert d.q_n == pytest.approx(200.0, rel=REL_TRANSPORTE)
    assert not d.H_crit
    # y la formula no puede pasar de q_1 aunque H_s2 < H_crit
    d = M9.portante_en_dos_estratos(q_1=210.0, q_2=200.0, B=10.0, H_s2=0.7,
                                    phi_1=34.0)
    assert d.H_s2 < d.H_crit
    assert d.q_n == pytest.approx(210.0, rel=REL_TRANSPORTE)


def test_con_c_u_se_analiza_tambien_en_esfuerzos_totales():
    s = M9.validar_suelo_fundacion_del_punto(
        dict(_suelo(), estrato_inferior=dict(NATURAL, c_u_kpa=20.0)))
    analisis = dict(M9.analisis_del_estrato_inferior(s))
    assert set(analisis) == {"drenado", "no drenado"}
    nd = analisis["no drenado"]
    assert nd["cohesivo"] and not nd["phi_grados"]
    assert nd["c_kpa"] == pytest.approx(20.0, rel=REL_TRANSPORTE)
    s = M9.validar_suelo_fundacion_del_punto(_suelo())
    assert [n for n, _ in M9.analisis_del_estrato_inferior(s)] == ["drenado"]


# --- E3b, el contacto -------------------------------------------------------

def _combo(N=120.0, H=40.0, B=2.0, condicion=CondicionAnalisis.ESTATICO):
    return SimpleNamespace(N=N, H=H, B=B, condicion=condicion)


def test_las_cargas_del_contacto_a_mano():
    """Capa de 0.60 m bajo una zapata de 2.00 m, freatico 0.20 m sobre el
    fondo de la capa: W = 2·(21·0.6 - 9.81·0.2) = 21.276; la inercia, con
    k_h = 0.25 y el peso total: 0.25·2·21·0.6 = 6.30."""
    datos = {"cota_freatico": 9.6, "k_h": 0.25}
    c = M9.cargas_en_el_contacto(_combo(), datos, _suelo(), 10.0)
    assert c.peso_capa == pytest.approx(21.276, rel=REL_TRANSPORTE)
    assert c.N == pytest.approx(141.276, rel=REL_TRANSPORTE) and c.H == pytest.approx(40.0, rel=REL_TRANSPORTE)
    s = M9.cargas_en_el_contacto(
        _combo(condicion=CondicionAnalisis.SISMICO), datos, _suelo(), 10.0)
    assert s.N == pytest.approx(141.276, rel=REL_TRANSPORTE) and s.H == pytest.approx(46.30, rel=REL_TRANSPORTE)
    # con el freatico bajo la capa, el peso entero; sobre la base, sumergida
    seco = M9.cargas_en_el_contacto(_combo(), dict(datos, cota_freatico=9.0),
                                    _suelo(), 10.0)
    assert seco.peso_capa == pytest.approx(25.2, rel=REL_TRANSPORTE)
    lleno = M9.cargas_en_el_contacto(_combo(), dict(datos, cota_freatico=12.0),
                                     _suelo(), 10.0)
    assert lleno.peso_capa == pytest.approx(2 * (21 - 9.81) * 0.6, rel=REL_TRANSPORTE)


def test_la_resistencia_del_contacto_a_mano():
    c = M9.CargasEnElContacto(N=140.0, H=0.0, peso_capa=0.0, inercia=0.0)
    R, _ = M9.resistencia_en_el_contacto(NATURAL, c, 1.8)
    assert R == pytest.approx(140.0 * math.tan(math.radians(26.0)), rel=REL_TRANSPORTE)
    # cohesivo: min(c, sigma_v/2)·B' (10.6.3.4)
    arcilla = dict(NATURAL, cohesivo=True, c_kpa=50.0, phi_grados=0.0)
    R, _ = M9.resistencia_en_el_contacto(arcilla, c, 2.0)
    assert R == pytest.approx(140.0 / 2, rel=REL_TRANSPORTE)
    R, _ = M9.resistencia_en_el_contacto(dict(arcilla, c_kpa=20.0), c, 2.0)
    assert R == pytest.approx(40.0, rel=REL_TRANSPORTE)


def test_los_factores_del_contacto_son_los_de_suelo_sobre_suelo():
    phi, _ = M9.phi_suelo_sobre_suelo(CondicionAnalisis.ESTATICO,
                                      M9.FILA_PHI_ZAPATAS)
    assert phi == pytest.approx(0.90, rel=REL_TRANSPORTE)
    phi, _ = M9.phi_suelo_sobre_suelo(CondicionAnalisis.SISMICO,
                                      M9.FILA_PHI_ZAPATAS)
    assert phi == pytest.approx(1.0, rel=REL_TRANSPORTE)


def test_una_capa_cohesiva_no_se_evalua_con_la_ecuacion_de_la_friccionante():
    suelo = dict(_suelo(), cohesivo=True, c_kpa=30.0, phi_grados=0.0)
    with pytest.raises(MetodoNoEvaluableError):
        M9.filas_del_estrato_inferior(
            entorno=SimpleNamespace(id_punto="T", extremo="entrada"),
            datos={}, suelo=suelo, combos=(),
            condicion=CondicionAnalisis.ESTATICO, marco=M9.MARCO_LRFD,
            decide=True, sufijo="est.e", fila_phi=M9.FILA_PHI_ZAPATAS,
            herramientas=None)


# --- el ensamble ------------------------------------------------------------

@pytest.fixture(scope="module")
def corridas():
    """La octava de referencia: A-13 declara la capa sola y A-14 los dos
    estratos."""
    return ind.correr_referencia(ind.CORRIDAS_DE_REFERENCIA[7])


def _cabezales(informe, punto):
    p = next(q for q in informe.puntos if q.punto.id == punto)
    return p, list(p.cabezal.estabilidad)


def test_la_octava_trae_las_filas_de_los_dos_estratos(corridas):
    p, estabilidades = _cabezales(corridas, "A-14")
    for e in estabilidades:
        codigos = {v.codigo for v in e.verificaciones}
        suf = f"{e.condicion.value[:3]}.{e.extremo[0]}"
        for fila in ("E1b-LRFD", "E1b-ASD", "E3b-LRFD", "E3b-ASD"):
            assert f"{fila}.{suf}" in codigos, (e.extremo, codigos)
        por = {v.codigo: v for v in e.verificaciones}
        e1, e1b = por[f"E1-LRFD.{suf}"], por[f"E1b-LRFD.{suf}"]
        assert e1b.valor_admisible <= e1.valor_admisible \
            + TOL_UMBRAL_NORMATIVO
        assert e1b.valor_obtenido == pytest.approx(e1.valor_obtenido, rel=REL_TRANSPORTE)
        # la fila del contacto lleva el empuje de la base, y con sismo la
        # inercia de la capa
        e3, e3b = por[f"E3-LRFD.{suf}"], por[f"E3b-LRFD.{suf}"]
        if e.condicion is CondicionAnalisis.SISMICO:
            assert e3b.valor_obtenido > e3.valor_obtenido
        else:
            assert e3b.valor_obtenido == pytest.approx(e3.valor_obtenido, rel=REL_TRANSPORTE)
    # y los aleros tambien
    assert any(v.codigo.startswith("E1b-LRFD") and "alero" in v.codigo
               for e in p.cabezal.estabilidad_aleros
               for v in e.verificaciones)


def test_sin_el_estrato_declarado_hay_una_condicion_por_cabezal(corridas):
    p, _e = _cabezales(corridas, "A-13")
    cond = [c for c in p.condiciones_del_cierre()
            if c.clase == servicio.CONDICION_ESTRATO_INFERIOR]
    assert len(cond) == 2
    assert {("entrada" in c.que, "salida" in c.que) for c in cond} == {
        (True, False), (False, True)}
    p, _e = _cabezales(corridas, "A-14")
    clases = [c.clase for c in p.condiciones_del_cierre()]
    assert servicio.CONDICION_ESTRATO_INFERIOR not in clases


def test_la_capa_sin_estrato_y_los_dos_estratos_se_distinguen(corridas):
    sin = {k: v for k, v in _suelo().items() if k != "estrato_inferior"}
    for suelo, dos, falta in ((_suelo(), True, False), (sin, False, True),
                              (dict(CAPA), False, False)):
        assert M9.tiene_dos_estratos(suelo) is dos
        assert M9.falta_el_estrato_inferior(suelo) is falta
    assert not M9.falta_el_estrato_inferior(None)


def test_un_suelo_fino_sin_resistencia_no_drenada_es_condicion():
    for sucs, fino in (("CL", True), ("ML-CL", True), ("SM", False),
                       ("sp-sm", False), (None, False), ("", False),
                       ("ch", True)):
        assert servicio._sucs_de_suelo_fino(sucs) is fino, sucs


def test_el_json_y_la_cli_imprimen_el_suelo_y_su_traza(corridas):
    _p, estabilidades = _cabezales(corridas, "A-14")
    for e in estabilidades:
        j = cli._estabilidad_json(e)
        assert j["suelo_fundacion"]["estrato_inferior"]["documento"]
        assert "suelo_fundacion" in j["origen_suelo"]
        lineas = "\n".join(cli._lineas_del_suelo(e))
        assert "suelo de E1 y E3" in lineas and "sobre: phi" in lineas
    _p, estabilidades = _cabezales(corridas, "A-13")
    assert any("NO se verifica" in l for e in estabilidades
               for l in cli._lineas_del_suelo(e))
