"""
tests/test_perfil_hy8_control_salida.py
=======================================
PERFIL-HY8 (fichas EA-03 y T11-04 de `docs/decisiones_diferidas.md`): la carga
de control de salida con el PERFIL DE LA LAMINA en el barril como metodo, que
es la opcion de perfiles de HY-8 (HDS-5 3.a ed., num. 3.5.3, pag. impresa
3.39), detras del criterio 'metodo_control_salida' [A].

Lo que fijan estas pruebas, sin ningun dorado del programa:

  1. El criterio: [A], ventana cerrada, y el valor de archivo. Fue la
     aproximacion (`aproximacion_hds5`) hasta hidraulica-envolvente; desde
     el 2026-12-07 es la envolvente de las dos cargas de salida
     (`tests/test_envolvente_control_salida.py`).
  2. Las reglas de `PerfilLamina.HW_efectivo_m` con el perfil, como
     IDENTIDADES de las piezas: con el remanso que alcanza la entrada, el HW
     es el remanso; sin el, H + y_salida - S·L con el H y la caida de
     `control_salida` y y_salida = max(TW, y_c); si eso no es positivo, el
     control de salida no impone carga.
  3. Que el metodo IMPORTA: en el barrido hay combinaciones con HW_aprox/D >=
     1.2 donde la aproximacion es la carga con su valor de archivo y el
     perfil da otra.

La comparacion con HY-8 (la corrida del autor, `tests/fixtures/corrida_hy8.py`)
vive en `tests/test_t11_validacion_externa.py`, junto a las demas, con el
juego corrido una vez por modulo.
"""

from dataclasses import replace

import pytest

from src import criterios_adoptados as ca
from src.modelos import (DatoInvalidoError, METODO_SALIDA_APROXIMACION,
                         METODO_SALIDA_ENVOLVENTE,
                         METODO_SALIDA_PERFIL, METODOS_CONTROL_SALIDA,
                         SeccionCircular, SeccionRectangular)
from src.modulos import M4_control as M4
from tests.test_ext3_regimen_barril import _concreto

# Identidades de la propia formula: la unica diferencia admisible es la
# asociacion de la aritmetica en punto flotante.
REL_IDENTIDAD = 1e-12

N_CONCRETO = 0.013      # n maximo del concreto (Tabla N 09), el de la carga
KE = 0.5                # ke explicito: la pieza aislada no lee el criterio


def _piezas(seccion, Q, S, L, TW, metodo):
    """control_salida y perfil_lamina con el MISMO n, ke y critico, como en
    `M4.resolver_control`."""
    critico = M4.tirante_critico(Q, seccion)
    salida = M4.control_salida(Q=Q, seccion=seccion, S=S, L=L, TW=TW,
                               n=N_CONCRETO, ke=KE, critico=critico)
    perfil = M4.perfil_lamina(Q_celda=Q, seccion=seccion, S=S, L=L, TW=TW,
                              n=N_CONCRETO, ke=salida.ke, critico=critico,
                              HW_aproximado=salida.HW, metodo=metodo,
                              h_o_aproximado=salida.h_o)
    return critico, salida, perfil


# ===========================================================================
# 1. El criterio
# ===========================================================================

def test_el_criterio_es_un_A_de_ventana_cerrada_y_su_valor_de_archivo_es_la_envolvente():
    c = ca.criterio("metodo_control_salida")
    assert c.etiqueta == "A"
    assert c.valor == METODO_SALIDA_ENVOLVENTE
    assert tuple(c.sensibilidad) == METODOS_CONTROL_SALIDA
    assert c.nivel == "perfil"
    assert "HDS5_3ED.3.5.3#OPCIONES" in c.fuente


def test_la_puerta_de_declaracion_rechaza_un_metodo_fuera_de_la_ventana():
    with pytest.raises(ValueError, match="conjunto cerrado"):
        ca.establecer_valor_dinamico("metodo_control_salida", "perfil")
    assert "metodo_control_salida" not in ca.valores_dinamicos()


def test_M4_valida_el_metodo_en_el_consumidor(monkeypatch):
    original = ca.valor
    monkeypatch.setattr(
        ca, "valor",
        lambda clave: "remanso" if clave == M4.CRITERIO_METODO_SALIDA
        else original(clave))
    with pytest.raises(DatoInvalidoError):
        M4.metodo_control_salida()


def test_h_o_aproximacion_es_el_h_o_de_control_salida():
    """Una sola expresion para los dos que la usan: el h_o del paso 4.3 y el
    que el perfil resta para formar H + y_salida - S·L."""
    for sec in (SeccionCircular(0.90), SeccionRectangular(1.20, 0.90)):
        for TW in (0.0, 0.3, 0.8, 1.2):
            critico, salida, _ = _piezas(sec, 0.6, 0.004, 20.0, TW,
                                         METODO_SALIDA_APROXIMACION)
            assert M4.h_o_aproximacion(TW, critico.y_c, sec.altura) ==                 salida.h_o


def test_sin_metodo_explicito_el_perfil_lee_el_criterio():
    sec = SeccionCircular(0.90)
    critico = M4.tirante_critico(0.6, sec)
    perfil = M4.perfil_lamina(Q_celda=0.6, seccion=sec, S=0.002, L=20.0,
                              TW=0.0, n=N_CONCRETO, ke=KE, critico=critico,
                              HW_aproximado=0.8)
    assert perfil.metodo == METODO_SALIDA_ENVOLVENTE
    assert perfil.es_envolvente and not perfil.usa_perfil


def test_el_tipo_no_admite_un_metodo_desconocido_ni_el_perfil_sin_su_carga():
    _, _, perfil = _piezas(SeccionCircular(0.90), 1.167, 0.006, 18.467, 0.3,
                           METODO_SALIDA_APROXIMACION)
    with pytest.raises(ValueError, match="desconocido"):
        replace(perfil, metodo="remanso")
    with pytest.raises(ValueError, match="H \\+ y_salida - S·L"):
        replace(perfil, metodo=METODO_SALIDA_PERFIL, HW_tirante_salida_m=None)


# ===========================================================================
# 2. Las reglas con el perfil, como identidades de las piezas
# ===========================================================================

def test_barril_supercritico_con_TW_bajo_la_carga_es_H_mas_y_c_menos_SL():
    """
    Las entradas de A-01 del juego (§3 de `docs/validacion_hy8.md`): la S1
    desde y_c tiene longitud cero y el remanso no alcanza la entrada. Con la
    aproximacion la carga de salida es H + (y_c + D)/2 - S·L (HW/D en la
    banda de cautela, sin remanso que la compruebe); con el perfil, H + y_c -
    S·L, el mismo H y la misma caida.
    """
    sec = SeccionCircular(0.90)
    critico, salida, perfil = _piezas(sec, 1.167, 0.006, 18.467, 0.3,
                                      METODO_SALIDA_PERFIL)
    _, _, base = _piezas(sec, 1.167, 0.006, 18.467, 0.3,
                         METODO_SALIDA_APROXIMACION)
    assert not perfil.alcanza_entrada and perfil.HW_remanso_m is None
    esperado = salida.H + critico.y_c - salida.caida
    assert perfil.HW_efectivo_m == pytest.approx(esperado, rel=REL_IDENTIDAD)
    assert perfil.HW_tirante_salida_m == pytest.approx(esperado,
                                                       rel=REL_IDENTIDAD)
    assert base.HW_efectivo_m == salida.HW
    assert perfil.HW_efectivo_m < base.HW_efectivo_m
    # La diferencia es la de los dos tirantes de salida, (D - y_c)/2.
    assert base.HW_efectivo_m - perfil.HW_efectivo_m == pytest.approx(
        (sec.altura - critico.y_c) / 2, rel=REL_IDENTIDAD)
    assert perfil.usa_perfil and perfil.aproximacion_descartada
    assert not perfil.comprobacion_manda
    assert not perfil.salida_no_se_forma


def test_barril_supercritico_con_TW_sobre_el_critico_la_carga_usa_el_TW():
    """Las entradas de B-01 del juego: TW = 0.30 m > y_c, y la S1 no llega."""
    sec = SeccionCircular(0.90)
    critico, salida, perfil = _piezas(sec, 0.095, 0.010, 18.384, 0.3,
                                      METODO_SALIDA_PERFIL)
    assert 0.3 > critico.y_c
    assert not perfil.alcanza_entrada
    assert perfil.HW_efectivo_m == pytest.approx(
        salida.H + 0.3 - salida.caida, rel=REL_IDENTIDAD)


def test_si_H_mas_y_salida_menos_SL_no_es_positiva_la_salida_no_se_forma():
    """B-01 con salida libre: H + y_c < S·L, el control de salida no impone
    carga y gobierna la entrada."""
    sec = SeccionCircular(0.90)
    critico, salida, perfil = _piezas(sec, 0.095, 0.010, 18.384, 0.0,
                                      METODO_SALIDA_PERFIL)
    assert salida.H + critico.y_c - salida.caida < 0
    assert perfil.HW_efectivo_m is None
    assert perfil.salida_no_se_forma
    entrada = M4.control_entrada(Q=0.095, seccion=sec, S=0.010,
                                 hds5=_concreto().hds5, critico=critico)
    _, control = M4.hw_gobernante(entrada, salida, perfil)
    assert control is M4.ControlGobernante.ENTRADA


def test_barril_subcritico_la_carga_es_la_del_remanso():
    """Las entradas de C-01 del juego (marco 1.20 x 0.90, S = 0.004, TW =
    0.41 m > y_c): la M2 alcanza la entrada y su remanso es la carga."""
    sec = SeccionRectangular(1.20, 0.90)
    _, _, perfil = _piezas(sec, 0.850, 0.004, 20.997, 0.41,
                           METODO_SALIDA_PERFIL)
    assert perfil.alcanza_entrada
    assert perfil.HW_efectivo_m == perfil.HW_remanso_m


# ===========================================================================
# 3. El barrido: el perfil sustituye en todo el rango, y el metodo importa
# ===========================================================================

def _barrido():
    sec = SeccionCircular(0.90)
    for Q in (0.3, 0.6, 0.9, 1.2, 1.5, 1.8):
        for S in (0.001, 0.003, 0.010):
            for TW in (0.0, 0.3, 0.6, 0.85, 1.0):
                yield sec, Q, S, TW


def test_con_el_perfil_la_carga_de_salida_es_siempre_la_del_perfil():
    casos = 0
    for sec, Q, S, TW in _barrido():
        _, salida, perfil = _piezas(sec, Q, S, 20.0, TW, METODO_SALIDA_PERFIL)
        casos += 1
        assert not perfil.comprobacion_manda
        if perfil.alcanza_entrada:
            assert perfil.HW_efectivo_m == perfil.HW_remanso_m
        elif perfil.HW_tirante_salida_m > 0:
            assert perfil.HW_efectivo_m == perfil.HW_tirante_salida_m
        else:
            assert perfil.HW_efectivo_m is None and perfil.salida_no_se_forma
    assert casos == 90


def test_el_metodo_por_omision_conserva_las_reglas_de_EA():
    """Con la aproximacion, `HW_efectivo_m` es el de E-A: el remanso bajo
    0.75, el mayor en la banda de cautela, la aproximacion por encima."""
    for sec, Q, S, TW in _barrido():
        _, salida, p = _piezas(sec, Q, S, 20.0, TW, METODO_SALIDA_APROXIMACION)
        if p.sustituye_aproximacion:
            assert p.HW_efectivo_m == p.HW_remanso_m
        elif p.cautela_aproximacion and p.HW_remanso_m is not None:
            assert p.HW_efectivo_m == max(p.HW_remanso_m, salida.HW)
        else:
            assert p.HW_efectivo_m == salida.HW


def test_el_metodo_importa_sobre_la_banda_de_cautela():
    """
    Sobre HW_aprox/D = 1.2 la aproximacion es la carga con el valor de
    archivo y el remanso solo se imprime; con el perfil, el remanso manda. En
    el barrido hay combinaciones donde el remanso pide MENOS (lo que la
    aproximacion sobredimensiona) y donde el barril supercritico cambia de
    carga: se cuentan, no se fijan.
    """
    menos_sobre_1_2 = 0
    supercriticos = 0
    for sec, Q, S, TW in _barrido():
        _, salida, base = _piezas(sec, Q, S, 20.0, TW,
                                  METODO_SALIDA_APROXIMACION)
        _, _, perfil = _piezas(sec, Q, S, 20.0, TW, METODO_SALIDA_PERFIL)
        if (not base.cautela_aproximacion and perfil.alcanza_entrada
                and perfil.HW_efectivo_m < base.HW_efectivo_m):
            menos_sobre_1_2 += 1
        if (not base.sustituye_aproximacion and not perfil.alcanza_entrada
                and perfil.HW_efectivo_m is not None
                and perfil.HW_efectivo_m < base.HW_efectivo_m):
            supercriticos += 1
    assert menos_sobre_1_2 > 0
    assert supercriticos > 0
