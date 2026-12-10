# -*- coding: utf-8 -*-
"""
--- aud3 hidraulica (2026-12-09) --- La proteccion de salida tras la auditoria
del 09/12: M-1, M-3, M-9 y m-1.

  M-1  con el receptor alto (TW/yo > 0.75) y la velocidad sobre la admisible,
       la longitud de la proteccion llega hasta donde la Figura 10.3 de HEC-14
       baja la velocidad a la admisible, haya poza o no; la hoya del Cap. 5
       solo la fija donde ninguna pieza de HEC-14 da una longitud.
  M-3  la poza se ajusta al ancho del canal de salida con el receptor alto o
       bajo (HEC-14 num. 10.1.5, pasos 3 y 4).
  M-9  con un tirante minimo del receptor, la poza se dimensiona con el.
  m-1  una Figura 10.3 que no llega a la velocidad admisible detiene la
       etapa.

De donde sale cada oraculo: los puntos que HEC-14 imprime en sus ejemplos de
la Figura 10.3 (L/De = 10 -> VL/Vo = 0.59) y la aritmetica de cada docstring.
"""

from __future__ import annotations

import json
import math
from types import SimpleNamespace

import pytest

from src import servicio
from src.modelos import (DatoInvalidoError, MetodoNoEvaluableError,
                         SeccionCircular, SeccionRectangular)
from src.modulos import M6_proteccion as M6
from tests.test_ve4g_hec14_limites import (  # noqa: F401  (fixture)
    ABS_DOS_DECIMALES, CSV, EXTERNOS_ANCHOS, REL_ARITMETICA, REL_FORMULA, _V,
    _e10, _resultado, _salida, corrida_base)

# La arena fina no coloidal de la Tabla Nº 11 con flujo intermitente.
ARENA = dict(tipo_terreno="arena_fina_no_coloidal",
             regimen_flujo="intermitente")
V_ARENA = 0.75
# La velocidad que la Figura 10.3 baja a la admisible justo en L/De = 10, uno
# de los puntos que la fuente imprime (VL/Vo = 0.59).
V_A_10_DE = V_ARENA / 0.59
MARCO = SeccionRectangular(B=2.0, H=0.9)


def _a_10_diametros(Q):
    """L = 10·De con De = (4·A/pi)^0.5 y A = Q/V."""
    return 10 * (4 * (Q / V_A_10_DE) / math.pi) ** 0.5


# --- M-1 ------------------------------------------------------------------

def test_el_marco_sin_poza_y_receptor_alto_llega_hasta_la_figura_10_3(
        corrida_base):
    """
    Marco de 2.00 x 0.90 con Q = 1.6 m3/s y V = 1.271 m/s: la Ec. (10.1) no
    da poza (hs/D50 < 2 con toda piedra), TW/yo = 0.75/0.60 = 1.25. La
    velocidad baja a 0.75 m/s a 10·De: A = 1.2587 m2, De = 1.266 m, L = 12.66
    m. Hasta el 09/12 quedaba en los 5 m adoptados.
    """
    r = _resultado(corrida_base, Q=1.6, Q_celda_m3s=1.6, TW_m=0.75,
                   y_salida_m=0.60, y_critico=0.40, V_salida=_V(V_A_10_DE))
    p = _salida(r, MARCO, **ARENA)
    assert p.requerida and p.poza is None and p.apron is None
    assert p.extension is not None
    assert p.longitud == pytest.approx(_a_10_diametros(1.6),
                                       rel=REL_ARITMETICA)
    paso = next(x for x in p.pasos if x.codigo == "6.6v")
    assert paso.fundamento_id == "F6.LONGITUD_TW_ALTO"
    assert "MC_HHD.4.1.1.3.7c" in paso.citas_textuales
    # La piedra sigue siendo la de Laushey: la Ec. (10.6) pide menos.
    assert p.extension.D50 < p.d50_laushey


def test_la_longitud_por_la_figura_es_la_del_diametro_equivalente():
    """De = (4·A/pi)^0.5 con A = Q/V, y L = 10·De donde la figura da VL/Vo =
    0.59; con la velocidad ya bajo la admisible, 0. La piedra, la de la Ec.
    (10.6): 0.692/1.65·V²/(2g)."""
    De, L = M6.longitud_por_figura_10_3(Q_celda=1.6, V=V_A_10_DE,
                                        V_admisible=V_ARENA)
    assert L == pytest.approx(_a_10_diametros(1.6), rel=REL_ARITMETICA)
    assert L == pytest.approx(10 * De, rel=REL_ARITMETICA)
    _, cero = M6.longitud_por_figura_10_3(Q_celda=1.6, V=0.70,
                                          V_admisible=V_ARENA)
    assert not cero > 0
    e = M6.extension_tw_alto_hec14(V=_V(V_A_10_DE), Q_celda=1.6, TW=0.75,
                                   y_salida=None, V_admisible=V_ARENA)
    assert e.longitud == pytest.approx(L, rel=REL_ARITMETICA)
    assert e.TW_sobre_yo is None
    assert e.D50 == pytest.approx(0.692 / 1.65 * V_A_10_DE ** 2 / (2 * 9.81),
                                  rel=REL_ARITMETICA)


def test_el_tubo_con_apron_y_receptor_alto_tambien(corrida_base):
    """
    Un tubo de 0.90 m con el TW bajo la clave lleva apron (Tabla 10.1, 4·D =
    3.6 m); con TW/yo = 0.60/0.40 = 1.5 y Q = 0.30 m3/s la figura pide 10·De
    = 5.48 m, mas que los 5 m adoptados. La auditoria del 09/12 solo miro los
    marcos.
    """
    r = _resultado(corrida_base, Q=0.30, Q_celda_m3s=0.30, TW_m=0.60,
                   y_salida_m=0.40, y_critico=0.35, V_salida=_V(V_A_10_DE))
    p = _salida(r, SeccionCircular(0.90), **ARENA)
    assert p.apron is not None and p.extension is not None
    assert p.longitud == pytest.approx(_a_10_diametros(0.30),
                                       rel=REL_ARITMETICA)
    codigos = [x.codigo for x in p.pasos]
    assert codigos.index("6.6c") < codigos.index("6.6v")


@pytest.mark.parametrize("cambios, terreno", [
    # receptor bajo: TW/yo = 0.40/0.60
    (dict(TW_m=0.40, V_salida=_V(V_A_10_DE)), ARENA),
    # la velocidad no supera la admisible
    (dict(TW_m=0.75, V_salida=_V(0.70)), ARENA),
    # sin terreno no hay admisible
    (dict(TW_m=0.75, V_salida=_V(V_A_10_DE)), {}),
])
def test_sin_receptor_alto_o_sin_velocidad_que_bajar_rige_lo_adoptado(
        corrida_base, cambios, terreno):
    r = _resultado(corrida_base, Q=1.6, Q_celda_m3s=1.6, y_salida_m=0.60,
                   y_critico=0.40, **cambios)
    p = _salida(r, MARCO, **terreno)
    assert p.extension is None and p.extension_no_evaluable is None
    assert p.longitud == pytest.approx(p.longitud_adoptada, rel=REL_FORMULA)
    assert "6.6v" not in [x.codigo for x in p.pasos]


def _dos_celdas_con_receptor_bajo(corrida_base):
    r = _resultado(corrida_base, Q=3.2, Q_celda_m3s=1.6, numero_celdas=2,
                   TW_m=0.30, y_salida_m=0.60, y_critico=0.50,
                   V_salida=_V(2.0))
    return _salida(r, MARCO, **ARENA)


def _con_hoya(longitud, contenida=False):
    return SimpleNamespace(estimada=SimpleNamespace(longitud=longitud),
                           contenida=contenida)


def test_sin_ninguna_pieza_de_hec14_la_hoya_fija_la_longitud(corrida_base):
    """Dos celdas con el receptor bajo: ni apron, ni poza, ni Figura 10.3."""
    p = _dos_celdas_con_receptor_bajo(corrida_base)
    assert p.sin_pieza_de_hec14
    larga = M6.proteccion_hasta_la_hoya(p, _con_hoya(9.0))
    assert larga.longitud == pytest.approx(9.0, rel=REL_FORMULA)
    assert larga.pasos[-1].codigo == "6.6h"
    # Una hoya mas corta que lo adoptado, o ninguna, no cambia nada.
    assert M6.proteccion_hasta_la_hoya(p, _con_hoya(2.0)) is p
    assert M6.proteccion_hasta_la_hoya(p, None) is p


def test_con_la_figura_10_3_la_hoya_no_alarga_nada(corrida_base):
    """
    La hoya del Cap. 5 es la maxima sin proteccion y con el receptor bajo, y
    la Tabla 1.1 de HEC-14 la da como alternativa al enrocado: con la Figura
    10.3 evaluada no entra en la longitud, aunque sea mas larga.
    """
    r = _resultado(corrida_base, Q=1.6, Q_celda_m3s=1.6, TW_m=0.75,
                   y_salida_m=0.60, y_critico=0.40, V_salida=_V(V_A_10_DE))
    p = _salida(r, MARCO, **ARENA)
    assert not p.sin_pieza_de_hec14
    assert M6.proteccion_hasta_la_hoya(p, _con_hoya(30.0)) is p
    # Salvo que la obra resuelva la hoya con el enrocado (AUD3-05): llega
    # hasta su final.
    larga = M6.proteccion_hasta_la_hoya(p, _con_hoya(30.0, contenida=True))
    assert larga.longitud == pytest.approx(30.0, rel=REL_FORMULA)
    assert larga.pasos[-1].codigo == "6.6h"
    assert M6.proteccion_hasta_la_hoya(
        p, _con_hoya(2.0, contenida=True)) is p


# --- m-1 ------------------------------------------------------------------

def test_la_figura_que_no_llega_detiene_la_etapa(corrida_base):
    """
    V = 8 m/s contra 0.75: la velocidad tendria que bajar a 0.094 veces, y la
    Figura 10.3 llega a 0.10. No hay longitud: la etapa se detiene.
    """
    r = _resultado(corrida_base, Q=3.0, Q_celda_m3s=3.0, TW_m=0.60,
                   y_salida_m=0.55, y_critico=0.80, V_salida=_V(8.0))
    p = _salida(r, SeccionCircular(0.90), **ARENA)
    assert p.extension is None and p.extension_no_evaluable
    with pytest.raises(MetodoNoEvaluableError, match="Figura 10.3"):
        M6.exigir_proteccion_dentro_de_la_tabla(p, "X")


def test_la_poza_con_la_figura_no_evaluable_no_remite_al_paso_que_no_emite():
    """El ejemplo SI con una admisible de 0.70 m/s: 0.70/7.63 < 0.10."""
    p = M6.poza_de_enrocado_hec14(
        V=_V(7.63), Q_celda=22.7, seccion=SeccionRectangular(B=2.44, H=1.83),
        TW=1.28, y_salida=1.22, d50_piedra=0.55, origen_piedra="ejemplo",
        V_admisible=0.70)
    assert p.extension_no_evaluable and p.proteccion_adicional_hasta is None
    assert "6.6q" not in [x.codigo for x in p.pasos]
    textos = list(p.avisos) + [x.veredicto.explicacion for x in p.pasos]
    assert not any("6.6q" in t for t in textos)


# --- M-8.5 ----------------------------------------------------------------

@pytest.mark.parametrize("cambios, motivo", [
    # A = 0.5/3.5 = 0.143 m2, ye = A/B = 0.071 m: Fr = 3.5/(g·ye)^0.5 = 4.2
    (dict(Q=0.5, Q_celda_m3s=0.5, TW_m=0.05, y_salida_m=0.071,
          y_critico=0.185, V_salida=_V(3.5)), "Froude"),
    # Laushey con 4.5 m/s: d50 = V²/(3.1·g) = 0.67 m; ye = 0.89, Fr = 1.5
    (dict(Q=8.0, Q_celda_m3s=8.0, TW_m=0.30, y_salida_m=0.85,
          y_critico=0.90, V_salida=_V(4.5)), "piedra que rige"),
])
def test_el_marco_fuera_de_metodo_detiene_la_etapa(corrida_base, cambios,
                                                   motivo):
    """Hasta el 09/12 salian como aviso y el expediente cerraba igual."""
    p = _salida(_resultado(corrida_base, **cambios), MARCO, **ARENA)
    with pytest.raises(MetodoNoEvaluableError, match=motivo):
        M6.exigir_proteccion_dentro_de_la_tabla(p, "X")


def test_la_poza_limitada_que_no_baja_a_la_admisible_detiene_la_etapa():
    """
    E-10 con el receptor bajo y su canal de 6 m: la poza no puede abrirse
    mas y la Figura 10.3 no llega a 0.05 m/s. La Fase 6 se detiene con
    `extension_no_evaluable`.
    """
    p = _e10(V_admisible=0.05, ancho_canal_salida=6.0, TW_min=0.05)
    assert p.limitada_por_el_canal and p.extension_no_evaluable


# --- M-3 ------------------------------------------------------------------

def test_la_poza_con_el_receptor_alto_se_ajusta_al_canal():
    """
    E-10 (Wo = 5.50 m, LB = 22.0 m) con su canal de 6.00 m de solera: el
    abocinado la abria a 20.17 m; su salida se ajusta a 6.00 m, en los mismos
    22.0 m. La velocidad critica sube y no importa: el receptor es alto y la
    longitud la da la Figura 10.3, la misma de antes (24.02 m).
    """
    libre, p = _e10(V_admisible=V_ARENA), _e10(V_admisible=V_ARENA,
                                               ancho_canal_salida=6.0)
    assert p.ajustada_al_canal and not libre.ajustada_al_canal
    assert p.ancho_final == pytest.approx(6.0, rel=REL_FORMULA)
    assert p.longitud_total == pytest.approx(22.0, rel=REL_FORMULA)
    assert p.hs == pytest.approx(libre.hs, rel=REL_FORMULA)
    assert p.V_salida_poza > libre.V_salida_poza
    assert p.no_se_alarga_por_tw_alto and not p.limitada_por_el_canal
    assert p.proteccion_adicional_hasta == pytest.approx(
        24.02, abs=ABS_DOS_DECIMALES)
    assert "HEC14.10.1.5#PASO_3" in p.pasos[1].citas_textuales
    assert any("6.00 m de solera" in a for a in p.avisos)


def test_un_canal_mas_angosto_que_el_conducto_no_estrecha_la_poza():
    p = _e10(V_admisible=V_ARENA, ancho_canal_salida=4.0)
    assert p.ancho_final == pytest.approx(5.5, rel=REL_FORMULA)


def test_un_canal_mas_ancho_que_la_poza_no_dice_que_la_ajusta():
    """El texto «la poza no se abre mas que ella» solo si de verdad limita."""
    p = _e10(V_admisible=V_ARENA, ancho_canal_salida=30.0)
    assert not p.ajustada_al_canal and not p.limitada_por_el_canal
    texto = next(m.procedencia for m in p.pasos[1].sustitucion
                 if m.simbolo == "b canal")
    assert "no limita" in texto


# --- M-9 ------------------------------------------------------------------

def test_con_un_tirante_minimo_la_poza_se_dimensiona_con_el():
    """
    E-10 con TW de 0.546 m y un minimo de 0.05 m. ye = 0.7613/5.5 = 0.138 m:
    TW/ye = 0.36 < 0.75 -> Co = 1.4 (antes 2.4, con TW/ye > 1): la hoya es
    mas honda. Y con TW/yo = 0.05/0.163 = 0.31 el paso 4 alarga la poza; con
    el canal de 6 m no puede, y la proteccion sigue por el (6.6r). La Figura
    10.3 con el TW de diseño (24.02 m, 6.6q) sigue valiendo.
    """
    antes = _e10(V_admisible=V_ARENA, ancho_canal_salida=6.0)
    p = _e10(V_admisible=V_ARENA, ancho_canal_salida=6.0, TW_min=0.05)
    assert antes.Co == pytest.approx(2.4, rel=REL_FORMULA)
    assert p.Co == pytest.approx(1.4, rel=REL_FORMULA)
    assert p.hs > antes.hs
    assert p.limitada_por_el_canal and not p.no_se_alarga_por_tw_alto
    codigos = [x.codigo for x in p.pasos]
    assert codigos == ["6.5p", "6.6p", "6.6q", "6.6r"]
    cola = p.pasos[3].resultado.valor
    assert p.proteccion_adicional_hasta == pytest.approx(
        max(24.02, p.longitud_total + cola), abs=ABS_DOS_DECIMALES)
    # Con el mismo tirante la poza es la misma.
    igual = _e10(V_admisible=V_ARENA, ancho_canal_salida=6.0, TW_min=0.546)
    assert igual.hs == pytest.approx(antes.hs, rel=REL_FORMULA)


def test_el_tirante_minimo_no_pasa_el_de_diseno():
    with pytest.raises(DatoInvalidoError, match="MINIMO"):
        _e10(V_admisible=V_ARENA, TW_min=0.60)


def test_el_alcance_dice_que_la_poza_va_con_un_solo_tirante(corrida_base):
    r = _resultado(corrida_base, Q=2.3485, Q_celda_m3s=2.3485, TW_m=0.546,
                   y_salida_m=0.163, y_critico=0.265, V_salida=_V(3.085))
    sec = SeccionRectangular(B=5.5, H=0.8)
    sin, con = _salida(r, sec, **ARENA), _salida(r, sec, TW_min=0.1, **ARENA)
    assert M6.ADVERTENCIA_ALCANCE_POZA_UN_SOLO_TW in sin.advertencias
    assert M6.ADVERTENCIA_ALCANCE_POZA_UN_SOLO_TW not in con.advertencias
    assert con.poza.TW_min == pytest.approx(0.1, rel=REL_FORMULA)


def test_el_servicio_lleva_el_tirante_minimo_a_la_fase_6(tmp_path,
                                                        monkeypatch):
    """El dato `TW_minimo_m` del punto llega a `proteccion_salida`."""
    externos = json.loads(EXTERNOS_ANCHOS.read_text(encoding="utf-8"))
    externos["puntos"].setdefault("A-01", {})["TW_minimo_m"] = 0.0
    ruta = tmp_path / "externos.json"
    ruta.write_text(json.dumps(externos), encoding="utf-8")
    visto = {}
    original = servicio.proteccion_salida

    def espia(**kw):
        visto.setdefault(kw["resultado"].Q, kw["TW_min"])
        return original(**kw)
    monkeypatch.setattr(servicio, "proteccion_salida", espia)
    informe = servicio.correr(
        CSV, servicio.cargar_datos_externos(ruta, {"luz_m": 2.75}), "perfil")
    por_punto = {p.punto.id: visto[p.resultado.resultado_hidraulico.Q]
                 for p in informe.puntos
                 if p.proteccion is not None}
    assert por_punto["A-01"] == pytest.approx(0.0, abs=REL_FORMULA)
    assert por_punto["A-02"] is None
