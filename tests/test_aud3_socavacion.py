# -*- coding: utf-8 -*-
"""
--- aud3 (2026-12-09), ficha AUD3-05 --- La socavacion a la salida sin ensayo
del lecho: el contraste con la Tabla Nº 11 sin terreno declarado, la salida
que no socava, y la hoya contenida por el enrocado.

De donde sale cada oraculo: la Tabla Nº 11 impresa (la admisible mas baja es
0.75 m/s), la Ec. (5.4) de HEC-14 con Sv = 0 y la aritmetica de cada docstring.
"""

from __future__ import annotations

import json
import math

import pytest

from src import servicio
from src.modelos import (DatoFaltanteError, DatoInvalidoError, MaterialLecho,
                         MEDIDA_ENROCADO, ORIGEN_SOCAVACION_CONTENIDA,
                         ORIGEN_SOCAVACION_ESTIMADA,
                         ORIGEN_SOCAVACION_NO_SE_ESPERA, SeccionCircular,
                         SeccionReceptor)
from src.modulos import M6_proteccion as M6
from tests.test_ve4g_hec14_limites import (  # noqa: F401  (fixture)
    CSV, EXTERNOS_ANCHOS, REL_ARITMETICA, REL_FORMULA, _V, _resultado,
    corrida_base)

V_MENOR_T11 = 0.75
TUBO = SeccionCircular(0.90)
FALTA = "sin hidrometro: D16 es menor que 0.075 mm"


def _arena(**kw):
    datos = dict(tipo="no_cohesivo", D84_m=0.000201, D16_m=0.000075)
    datos.update(kw)
    return MaterialLecho(**datos)


def _soc(r, **kw):
    datos = dict(resultado=r, seccion=TUBO, altura_caida_m=0.2)
    datos.update(kw)
    return M6.socavacion_salida(**datos)


# --- la Tabla Nº 11 sin terreno -------------------------------------------

def test_la_fila_mas_erosionable_es_la_de_075():
    _, V = M6.terreno_mas_erosionable()
    assert V == pytest.approx(V_MENOR_T11, rel=REL_FORMULA)


def test_sin_terreno_y_lento_el_contraste_vale_para_toda_la_tabla(
        corrida_base):
    r = _resultado(corrida_base, V_salida=_V(0.51))
    p = M6.proteccion_salida(V=r.V_salida, resultado=r, seccion=TUBO)
    assert p.faltan_para_el_contraste == ()
    v = p.velocidad_admisible
    assert v.tipo_terreno is None and v.concluyente and not v.supera
    assert v.V_admisible == pytest.approx(V_MENOR_T11, rel=REL_FORMULA)
    assert "cualquiera de la Tabla" in str(v.paso.sustitucion)


def test_sin_terreno_y_rapido_sigue_faltando_el_dato(corrida_base):
    r = _resultado(corrida_base, V_salida=_V(0.76))
    p = M6.proteccion_salida(V=r.V_salida, resultado=r, seccion=TUBO)
    assert p.velocidad_admisible is None
    assert M6.DATO_TERRENO_RECEPTOR in p.faltan_para_el_contraste
    with pytest.raises(DatoFaltanteError):
        M6.velocidad_admisible_del_cauce(V=_V(0.76), tipo_terreno=None,
                                         regimen_flujo=None)


def test_sin_terreno_y_con_la_velocidad_al_critico_no_concluye(corrida_base):
    r = _resultado(corrida_base, V_salida=_V(0.51),
                   V_salida_cota_inferior=True, TW_m=0.10, y_salida_m=0.30,
                   y_critico=0.30, borde=None)
    p = M6.proteccion_salida(V=r.V_salida, resultado=r, seccion=TUBO)
    assert p.velocidad_admisible is None
    assert M6.DATO_TERRENO_RECEPTOR in p.faltan_para_el_contraste


# --- la salida que no socava ----------------------------------------------

def test_por_debajo_de_la_admisible_no_se_espera_hoya(corrida_base):
    r = _resultado(corrida_base, V_salida=_V(0.51))
    admisible = M6.velocidad_admisible_del_cauce(
        V=r.V_salida, tipo_terreno=None, regimen_flujo=None)
    s = _soc(r, velocidad_admisible=admisible)
    assert s.resuelta and s.origen == ORIGEN_SOCAVACION_NO_SE_ESPERA
    assert s.profundidad_para_desplante is None
    assert s.cota_fondo_de_la_hoya is None
    assert "0.75 m/s" in s.sin_socavacion
    assert s.pasos[-1].codigo == "6.14n"
    assert not any("NO se estimo" in a for a in s.avisos)
    # Sin el contraste no se concluye nada: sigue faltando el suelo.
    sin = _soc(r)
    assert not sin.resuelta
    assert any("NO se estimo" in a for a in sin.avisos)


@pytest.mark.parametrize("V, TW, no_socava", [
    (1.05, 0.50, True),     # 5 % sobre el cauce, con su mismo tirante
    (0.40, 0.50, True),     # mas lento que el cauce
    (1.15, 0.50, False),    # 15 %: ya no es «less than 10 percent»
    (1.05, 0.40, False),    # sale mas hondo que el cauce: no es su flujo
])
def test_como_el_cauce_ya_la_lleva(corrida_base, V, TW, no_socava):
    """HEC-14 num. 1.1, paso 2, con un cauce a 1.00 m/s."""
    r = _resultado(corrida_base, V_salida=_V(V), TW_m=TW, y_salida_m=0.50)
    s = _soc(r, V_cauce=_V(1.00))
    assert s.resuelta is no_socava
    if no_socava:
        assert "HEC14.1.1#PASO_2" in s.pasos[-1].citas_textuales


def test_la_hoya_ensayada_sigue_bajando_el_cabezal(corrida_base):
    """Con su ensayo y `medida` = cabezal nada cambia (decision 14)."""
    r = _resultado(corrida_base, V_salida=_V(0.51))
    admisible = M6.velocidad_admisible_del_cauce(
        V=r.V_salida, tipo_terreno=None, regimen_flujo=None)
    s = _soc(r, material=_arena(), velocidad_admisible=admisible)
    assert s.origen == ORIGEN_SOCAVACION_ESTIMADA
    assert s.profundidad_para_desplante > 0 and not s.sin_socavacion


def test_la_declarada_manda_sobre_la_que_no_socava(corrida_base):
    r = _resultado(corrida_base, V_salida=_V(0.51))
    s = _soc(r, declarada_m=0.40, V_cauce=_V(1.0))
    assert s.profundidad_para_desplante == pytest.approx(
        0.40, rel=REL_FORMULA)
    assert not s.sin_socavacion


def test_la_velocidad_del_cauce():
    """Q = 2.0 en b = 2.0, z = 1.5, y = 0.5: A = (2 + 0.75)·0.5 = 1.375 m2."""
    V = M6.velocidad_del_cauce(
        Q=2.0, y=0.5, seccion=SeccionReceptor(b_m=2.0, z_HV=1.5, n=0.03,
                                              S=0.001,
                                              altura_total_m=1.0))
    assert V.valor == pytest.approx(2.0 / 1.375, rel=REL_FORMULA)


# --- la hoya contenida por el enrocado ------------------------------------

def test_la_hoya_contenida_no_baja_el_cabezal(corrida_base):
    r = _resultado(corrida_base, V_salida=_V(2.0))
    libre = _soc(r, material=_arena(), longitud_proteccion_m=5.0)
    s = _soc(r, material=_arena(medida=MEDIDA_ENROCADO, cota_superior=FALTA),
             longitud_proteccion_m=5.0)
    assert s.contenida and s.resuelta
    assert s.origen == ORIGEN_SOCAVACION_CONTENIDA
    assert s.profundidad_para_desplante is None
    assert s.cota_fondo_de_la_hoya is None
    # La hoya es la misma, y la memoria dice de donde sale el suelo.
    assert s.estimada.longitud == pytest.approx(libre.estimada.longitud,
                                                rel=REL_FORMULA)
    assert any(FALTA in m.procedencia for p in s.estimada.pasos
               for m in p.sustitucion)
    assert s.pasos[-1].codigo == "6.14e"
    assert s.pasos[-1].resultado.valor == pytest.approx(
        max(5.0, s.estimada.longitud), rel=REL_FORMULA)


def test_sin_enrocado_calculado_no_hay_con_que_contenerla(corrida_base):
    r = _resultado(corrida_base, V_salida=_V(2.0))
    s = _soc(r, material=_arena(medida=MEDIDA_ENROCADO))
    assert not s.contenida
    assert s.origen == ORIGEN_SOCAVACION_ESTIMADA


# --- Sv = 0, la cota superior en suelo cohesivo ---------------------------

@pytest.mark.parametrize("IP", [7, 14])
def test_sin_resistencia_la_hoya_es_la_mayor(corrida_base, IP):
    """τc = 0.001·8630·tan(30 + 1.73·IP): 7.80 Pa (IP 7) y 11.97 Pa (IP 14)."""
    esperada = 8.63 * math.tan(math.radians(30 + 1.73 * IP))
    assert M6.tension_tractiva_critica(Sv_Pa=0.0, IP=IP) == pytest.approx(
        esperada, rel=REL_ARITMETICA)
    r = _resultado(corrida_base, V_salida=_V(2.0))

    def hoya(Sv):
        return _soc(r, material=MaterialLecho(
            tipo="cohesivo", IP=float(IP), Sv_Pa=Sv)).estimada
    assert hoya(0.0).profundidad > hoya(5000.0).profundidad > \
        hoya(50000.0).profundidad
    assert hoya(0.0).longitud > hoya(5000.0).longitud


# --- la puerta de carga ---------------------------------------------------

def _lecho(**kw):
    return servicio._material_lecho_externo(kw, "prueba").valor


def test_la_carga_admite_la_cota_superior_y_la_medida():
    m = _lecho(tipo="cohesivo", IP=14, Sv_Pa=0, cota_superior=f" {FALTA} ",
               medida="enrocado")
    assert m.cota_superior == FALTA and m.medida == MEDIDA_ENROCADO
    assert _lecho(tipo="cohesivo", IP=14, Sv_Pa=900).medida == "cabezal"


@pytest.mark.parametrize("mala", [
    dict(tipo="cohesivo", IP=14, Sv_Pa=0),              # 0 sin decir por que
    dict(tipo="cohesivo", IP=14, Sv_Pa=-1, cota_superior=FALTA),
    dict(tipo="cohesivo", IP=14, Sv_Pa=0, cota_superior="  "),
    dict(tipo="cohesivo", IP=14, Sv_Pa=0, cota_superior=True),
    dict(tipo="cohesivo", IP=14, Sv_Pa=900, medida="poza"),
    dict(tipo="cohesivo", IP=14, Sv_Pa=900, medida=["enrocado"]),
    dict(pasa_200_pct=57.0, medida="enrocado"),         # sin `tipo` no hay hoya
])
def test_la_carga_rechaza(mala):
    with pytest.raises(DatoInvalidoError):
        _lecho(**mala)


# --- por el servicio: del dato a la condicion del cierre ------------------

def _corrida(tmp_path, lecho):
    externos = json.loads(EXTERNOS_ANCHOS.read_text(encoding="utf-8"))
    externos["puntos"].setdefault("A-01", {})["material_lecho_salida"] = lecho
    ruta = tmp_path / "externos.json"
    ruta.write_text(json.dumps(externos), encoding="utf-8")
    informe = servicio.correr(
        CSV, servicio.cargar_datos_externos(ruta, {"luz_m": 2.75}), "perfil")
    return informe, next(p for p in informe.puntos if p.punto.id == "A-01")


def test_de_la_carga_al_cierre(tmp_path):
    lecho = dict(tipo="no_cohesivo", D84_m=0.02, D16_m=0.002)
    _, libre = _corrida(tmp_path, lecho)
    _, p = _corrida(tmp_path, dict(lecho, medida="enrocado",
                                   cota_superior=FALTA))
    assert p.socavacion.contenida and not libre.socavacion.contenida
    assert p.proteccion.longitud == pytest.approx(
        max(libre.proteccion.longitud, p.socavacion.estimada.longitud),
        rel=REL_FORMULA)
    assert p.proteccion.longitud > libre.proteccion.longitud
    assert not any(c.clase == servicio.CONDICION_SOCAVACION
                   for c in p.condiciones_del_cierre())
    assert not any("sin socavacion" in a for a in p.avisos())
