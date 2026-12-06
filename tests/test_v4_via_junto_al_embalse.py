"""
--- arreglos de fallas (2026-12-06), punto 1 --- V4 contra la via JUNTO AL
EMBALSE: con el perfil de la via sobre el conducto declarado
(`perfil_via_sobre_conducto`, paso 3), el agua a la entrada se mide contra
la subrasante de la calzada mas cercana al agua (el primer punto del perfil
desde la boca de entrada), y no contra la del cruce con el eje. Criterio
'subrasante_referencia_v4' [A] (`M5.subrasante_de_v4`).

  1. La ficha del criterio y su lectura (sin perfil, la de siempre).
  2. V4 contra la calzada junto al embalse: 4+205 (el ramal mas alto que el
     eje relaja, con la hipotesis en la memoria) y el borde bajo por bombeo
     (endurece).
  3. El tamizado de 7.A con la MISMA subrasante que V4.
"""

from dataclasses import replace

import pytest

from src import criterios_adoptados as ca
from src.criterios._base import NIVEL_PERFIL
from src.modelos import (ControlGobernante, PerfilVia, ResultadoHidraulico,
                         SeccionCircular, TipoMaterial)
from src.modulos.M2_material import catalogo
from src.modulos.M5_verificaciones import (CRITERIO_SUBRASANTE_V4,
                                           REFERENCIA_V4_CRUCE,
                                           REFERENCIA_V4_VIA, REFERENCIAS_V4,
                                           subrasante_de_v4,
                                           v4_carga_entrada)
from src.modulos.M7_geometria import tamizado_rasante
from tests.apoyo.aproximacion import ABS_CERO, REL_TRANSPORTE
from tests.apoyo.criterios import declarados
from tests.test_M7_geometria import _punto

# 4+205 de la iteracion 16 (CSV y perfil de `ENTRADAS/7 Perfil de la via
# sobre las obras/`): rasante 16.400 y subrasante 15.775 en el eje (paquete
# 0.625), CBR 21.99 (resguardo 0.60), fondo de entrada 15.20. El ramal Y
# ciudad pasa sobre el conducto a 3.25 m de la boca (rasante 17.096); el eje
# del evitamiento, desde 23.25 m.
PERFIL_4205 = ((3.25, 17.096), (5.25, 17.141), (23.25, 16.835),
               (31.25, 16.411), (39.25, 15.988))
SUBRASANTE_RAMAL = 17.096 - 0.625            # 16.471
LIMITE_RAMAL = SUBRASANTE_RAMAL - 0.60      # 15.871
LIMITE_EJE = 15.775 - 0.60                  # 15.175


def _punto_4205(perfil=PERFIL_4205):
    base = _punto(id="4+205", cota_terreno=13.40, cota_rasante=16.400,
                  cota_subrasante=15.775, cbr_subrasante=21.99,
                  cota_fondo_entrada=15.20)
    if perfil is None:
        return base
    return replace(base, opciones=replace(
        base.opciones, perfil_via=PerfilVia(puntos=perfil, pendiente=0.041)))


def _resultado(HW):
    return ResultadoHidraulico(
        y_normal=0.29, y_critico=0.40, V_erosion=2.5, V_sedimentacion=2.5,
        Q=0.32, S=0.041, HW_entrada=HW, HW_salida=0.20,
        control_gobernante=ControlGobernante.ENTRADA)


# ===========================================================================
# 1. La ficha y la lectura
# ===========================================================================

def test_la_ficha_es_un_A_de_perfil_con_las_dos_lecturas():
    c = ca.CRITERIOS[CRITERIO_SUBRASANTE_V4]
    assert c.etiqueta == "A" and c.nivel == NIVEL_PERFIL
    assert c.valor == REFERENCIA_V4_VIA
    assert tuple(c.sensibilidad) == REFERENCIAS_V4
    assert "confina el embalse" in c.justificacion   # la hipotesis


def test_sin_perfil_la_subrasante_es_la_del_cruce():
    sub, procedencia, s = subrasante_de_v4(_punto_4205(perfil=None))
    assert sub == pytest.approx(15.775, rel=REL_TRANSPORTE)
    assert s is None and "cruce" in procedencia


def test_con_perfil_es_la_calzada_del_extremo_de_entrada():
    """El primer punto del perfil, no el del cruce ni el mas bajo: 17.096 -
    0.625 = 16.471 (el ramal), aunque el eje (15.988 en 39.25 m) sea mas
    bajo."""
    sub, procedencia, s = subrasante_de_v4(_punto_4205())
    assert sub == pytest.approx(SUBRASANTE_RAMAL, rel=REL_TRANSPORTE)
    assert s == pytest.approx(3.25, rel=REL_TRANSPORTE)
    assert "3.25 m de la boca" in procedencia


def test_el_perfil_desordenado_se_lee_desde_la_boca():
    desordenado = tuple(reversed(PERFIL_4205))
    sub, _p, s = subrasante_de_v4(_punto_4205(perfil=desordenado))
    assert s == pytest.approx(3.25, rel=REL_TRANSPORTE)
    assert sub == pytest.approx(SUBRASANTE_RAMAL, rel=REL_TRANSPORTE)


def test_con_cruce_con_el_eje_el_perfil_no_cuenta():
    with declarados({CRITERIO_SUBRASANTE_V4: REFERENCIA_V4_CRUCE}):
        sub, _p, s = subrasante_de_v4(_punto_4205())
    assert sub == pytest.approx(15.775, rel=REL_TRANSPORTE) and s is None


# ===========================================================================
# 2. V4
# ===========================================================================

@pytest.mark.parametrize("HW, cumple_ramal", [
    (0.50, True),       # 15.70 <= 15.871
    (0.65, True),       # 15.85 <= 15.871
    (0.70, False),      # 15.90 > 15.871
])
def test_V4_mide_contra_el_ramal_en_4205(HW, cumple_ramal):
    """Agua = 15.20 + HW. Con el perfil el limite es el del ramal (15.871);
    con 'cruce_con_el_eje', el de siempre (15.175), que ninguno cumple."""
    agua = 15.20 + HW
    v = v4_carga_entrada(punto=_punto_4205(), resultado=_resultado(HW))
    assert v.cumple is cumple_ramal is (agua <= LIMITE_RAMAL)
    assert v.valor_admisible == pytest.approx(LIMITE_RAMAL, rel=REL_TRANSPORTE)
    with declarados({CRITERIO_SUBRASANTE_V4: REFERENCIA_V4_CRUCE}):
        w = v4_carga_entrada(punto=_punto_4205(), resultado=_resultado(HW))
    assert w.valor_admisible == pytest.approx(LIMITE_EJE, rel=REL_TRANSPORTE)
    assert not w.cumple


def test_la_memoria_declara_la_relajacion_y_las_dos_subrasantes():
    v = v4_carga_entrada(punto=_punto_4205(), resultado=_resultado(0.60))
    nombres = {m.simbolo: m for m in v.paso.sustitucion}
    assert nombres["cota_subrasante"].valor == pytest.approx(
        SUBRASANTE_RAMAL, rel=REL_TRANSPORTE)
    assert nombres["subrasante del cruce"].valor == pytest.approx(
        15.775, rel=REL_TRANSPORTE)
    nota = v.paso.nota_del_proyecto
    assert "MAS ALTA" in nota and "CONFINA" in nota
    assert REFERENCIA_V4_CRUCE in nota
    eleccion = {e.clave_criterio: e for e in v.paso.elecciones}
    assert eleccion[CRITERIO_SUBRASANTE_V4].valor == REFERENCIA_V4_VIA


def test_sin_perfil_V4_es_la_de_siempre():
    v = v4_carga_entrada(punto=_punto_4205(perfil=None),
                         resultado=_resultado(0.60))
    assert v.valor_admisible == pytest.approx(LIMITE_EJE, rel=REL_TRANSPORTE)
    assert "subrasante del cruce" not in {m.simbolo
                                          for m in v.paso.sustitucion}
    assert CRITERIO_SUBRASANTE_V4 not in {e.clave_criterio
                                          for e in v.paso.elecciones}
    assert "MAS ALTA" not in (v.paso.nota_del_proyecto or "")


def test_el_borde_bajo_por_bombeo_endurece_V4():
    """Un solo cruce con el eje y bombeo: el borde del lado de la entrada
    queda 0.08 m bajo el eje. El limite baja esos 0.08 m y la memoria no
    habla de relajacion."""
    base = _punto()             # rasante 44.20, subrasante 44.05, resguardo 0.80
    perfil = ((2.0, 44.12), (6.0, 44.20), (10.0, 44.12))
    punto = replace(base, opciones=replace(
        base.opciones, perfil_via=PerfilVia(puntos=perfil, pendiente=0.006)))
    v = v4_carga_entrada(punto=punto, resultado=_resultado(1.10))
    assert v.valor_admisible == pytest.approx(44.05 - 0.08 - 0.80,
                                              rel=REL_TRANSPORTE)
    assert "MAS ALTA" not in (v.paso.nota_del_proyecto or "")


# ===========================================================================
# 3. El tamizado de 7.A con la misma subrasante
# ===========================================================================

def test_el_tamizado_usa_la_subrasante_de_V4():
    """La rasante minima por resguardo con el perfil = la de siempre + (la
    subrasante del cruce - la del ramal) = - 0.696 m: la misma subrasante
    con que V4 juzga."""
    tmc = catalogo(TipoMaterial.TMC)
    sec = SeccionCircular(D=0.90)
    sin = tamizado_rasante(punto=_punto_4205(perfil=None), material=tmc,
                           seccion=sec, HW=0.60)
    con = tamizado_rasante(punto=_punto_4205(), material=tmc, seccion=sec,
                           HW=0.60)
    ajuste = 15.775 - SUBRASANTE_RAMAL
    assert sin.ajuste_resguardo_m == pytest.approx(0.0, abs=ABS_CERO)
    assert sin.subrasante_v4 is None
    assert con.ajuste_resguardo_m == pytest.approx(ajuste, rel=REL_TRANSPORTE)
    assert con.subrasante_v4 == pytest.approx(SUBRASANTE_RAMAL,
                                              rel=REL_TRANSPORTE)
    assert con.cota_por_resguardo == pytest.approx(
        sin.cota_por_resguardo + ajuste, rel=REL_TRANSPORTE)
