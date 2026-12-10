"""
tests/test_ve4g_hec14_limites.py
================================
VE-4g: la proteccion de salida de HEC-14 en los casos que el apron de la
Sec. 10.2 no cubre.

QUE DICE LA FUENTE, releido sobre el ejemplar (HEC-14 3a ed.,
FHWA-NHI-06-086), y que hace el programa con cada limite del rotulo
`MOTIVO_METODO_NO_EVALUABLE_HEC14`:

  * CONDUCTO DE MAS DE 60 in DE ALTO y MARCO (seccion rectangular). El apron
    de la Ec. (10.4) sigue sin evaluarse --la Tabla 1.1 lo limita a «Culvert
    rise less than or equal to 1500 mm (60 in)» (nota 8) y la Sec. 10.2 lo
    recomienda «for circular culverts»--, pero la MISMA tabla ofrece para
    esos casos la POZA DE ENROCADO de la Sec. 10.1 («Riprap basin», Froude
    «< 3», sin limite de altura), cuyo procedimiento (num. 10.1.5, pag.
    impresa 10-5) vale para marcos y para tubos: el tirante equivalente ye
    se define «to permit use of the same design relationships for
    rectangular and circular culverts» (pag. 10-2), y sus dos ejemplos
    resueltos son un marco de 2440 x 1830 mm y un tubo de 1830 mm, mayor que
    60 in. VE-4g la implementa: `M6.poza_de_enrocado_hec14`.
  * VARIOS BARRILES. Ninguna fuente del repositorio de normas da un
    procedimiento: los ensayos de la poza son de UN conducto (num. 10.1.1),
    los del apron y los del Cap. 5 tambien, y el HDS-5 solo reparte el
    caudal entre barriles para la hidraulica. El limite QUEDA, en el apron,
    en la poza y en la hoya.
  * TW SOBRE 1.0·D en un tubo de hasta 60 in: la fuente remite a la Figura
    10.3. Hasta VE-5 no estaba digitalizada y QUEDABA; desde VE-5 (lote m6)
    lo cubre `M6.proteccion_tw_alto_hec14` (tests/test_ve5_m6_figura_10_3.py).
  * IP fuera de 5-16 y caida de mas de 4 alturas (Tabla 5.2): la fuente
    limita sus ecuaciones y no da otra. QUEDAN.

DE DONDE SALE CADA ORACULO, porque ninguno es la salida del codigo: los
cuatro ejemplos resueltos de la poza (pags. impresas 10-6 a 10-16, PDF 207
a 217), en SI y en unidades inglesas, y la aritmetica escrita en el
docstring de cada test.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from src import criterios_adoptados as ca
from src import servicio
from src.constantes_normativas import (
    HEC14_POZA_CO, HEC14_POZA_D50_SOBRE_YE_MIN, HEC14_POZA_FROUDE_MAX,
    V_MAX_NO_REVESTIDOS)
from src.modelos import (
    ControlGobernante, Magnitud, MOTIVO_METODO_NO_EVALUABLE_HEC14,
    MetodoNoEvaluableError, SeccionCircular, SeccionRectangular,
    TipoDeVeredicto)
from src.modulos import M6_proteccion as M6
from src.normativa import registro as _registro

# Tolerancias de este archivo, nombradas (CLAUDE.md).
# Los ejemplos resueltos redondean ye, Fr y hs/ye a dos o tres cifras y
# arrastran el redondeo (hs = 1.55·1.22 = 1.89 m contra 1.879 m sin
# redondear): 1.5 % cubre ese arrastre y no mas.
REL_EJEMPLO_POZA = 1.5e-2
REL_FORMULA = 1e-9           # una formula recomputada a mano en el test
REL_ARITMETICA = 1e-3        # la aritmetica escrita con cuatro cifras

M_POR_FT = 0.3048            # exacto por definicion
CRITERIO_CO = "relacion_co_poza_enrocado_hec14"
CRITERIO_REGLA = "regla_espesor_longitud_proteccion_salida"


def _V(valor: float) -> Magnitud:
    return Magnitud("V_salida", valor, "m/s", "dato del ejemplo resuelto")


def _con_criterio(clave, valor, funcion):
    ca.establecer_valor_dinamico(clave, valor)
    try:
        return funcion()
    finally:
        ca.quitar_valor_dinamico(clave)


# ===========================================================================
# 1 · La poza contra los ejemplos resueltos de HEC-14 (Sec. 10.1)
# ===========================================================================

def test_ejemplo_si_del_marco_en_pendiente_fuerte():
    """
    «Design Example: Riprap Basin (Culvert on a Steep Slope) (SI)», pags.
    impresas 10-6 y 10-7 (PDF 207 y 208): marco de 2440 x 1830 mm, Q = 22.7
    m3/s, yo = ye = 1.22 m, Vo = 7.63 m/s, TW = 0.85 m. Con D50 = 0.55 m:
    Fr = 2.21; TW/ye = 0.7 < 0.75 -> Co = 1.4; hs/ye = 0.86·(0.45)^-0.55·2.21
    - 1.4 = 1.55; hs = 1.89 m; hs/D50 = 3.4 >= 2; LS = 10·hs = 18.9 m (3·Wo
    = 7.3 m); LB = 15·hs = 28.4 m (4·Wo = 9.8 m); WB = 2.44 + 2·28.4/3 =
    21.4 m. El tirante del ejemplo, yo = 1.22 m, es el que sale de Q/(Vo·B)
    = 22.7/(7.63·2.44) = 1.219 m: el programa lo toma por continuidad.
    """
    p = M6.poza_de_enrocado_hec14(
        V=_V(7.63), Q_celda=22.7, seccion=SeccionRectangular(B=2.44, H=1.83),
        TW=0.85, y_salida=1.22, d50_piedra=0.55, origen_piedra="ejemplo")
    assert p.y_equivalente == pytest.approx(1.22, rel=REL_EJEMPLO_POZA)
    assert p.Fr == pytest.approx(2.21, rel=REL_EJEMPLO_POZA)
    assert p.Co == pytest.approx(1.4, rel=REL_FORMULA)
    assert p.D50_dimensionamiento == pytest.approx(0.55, rel=REL_FORMULA)
    assert not p.dimensionada_con_menor and not p.piedra_subida
    assert p.hs == pytest.approx(1.89, rel=REL_EJEMPLO_POZA)
    assert p.longitud_poza == pytest.approx(18.9, rel=REL_EJEMPLO_POZA)
    assert p.longitud_total == pytest.approx(28.4, rel=REL_EJEMPLO_POZA)
    assert p.ancho_final == pytest.approx(21.4, rel=REL_EJEMPLO_POZA)
    assert p.Wo == pytest.approx(2.44, rel=REL_FORMULA)
    # «lined with riprap that is at least 2D50 thick» (pag. 10-1); 3·D50 en
    # el talud de la salida (Figura 10.1 y num. 10.1.4).
    assert p.espesor == pytest.approx(2 * 0.55, rel=REL_FORMULA)
    assert p.espesor_talud == pytest.approx(3 * 0.55, rel=REL_FORMULA)
    # TW/yo = 0.85/1.22 = 0.70 <= 0.75: «No additional riprap needed».
    assert p.proteccion_adicional is False
    # Sin la admisible del terreno el paso 4 no se contrasta: se dice.
    assert p.V_admisible is None and not p.extendida
    assert any("admisible" in a for a in p.avisos)


def test_paso_4_el_tirante_critico_en_la_salida_de_la_poza():
    """
    Paso 4 del mismo ejemplo, sobre el WB IMPRESO (21.4 m) y z = 2 (los
    taludes 2:1 de la Figura 10.2): Q2/g = 52.5 = [yc(21.4 + 2yc)]^3/(21.4 +
    4yc) -> «yc = 0.48 m, Tc = 23.3 m, Ac = 10.7 m2», Vc = 22.7/10.7 = 2.1
    m/s. Y el del tubo SI (pag. 10-12): WB = 9.0 m, Q = 3.82 -> yc = 0.26 m,
    Ac = 2.48 m2.
    """
    yc, A, V = M6.salida_critica_de_la_poza(Q=22.7, ancho_fondo=21.4)
    assert yc == pytest.approx(0.48, rel=REL_EJEMPLO_POZA)
    assert A == pytest.approx(10.7, rel=REL_EJEMPLO_POZA)
    assert V == pytest.approx(22.7 / 10.7, rel=REL_EJEMPLO_POZA)
    # La definicion, recomputada: A^3/T = Q^2/g con A = yc·(b + z·yc).
    T = 21.4 + 2 * 2 * yc
    assert A ** 3 / T == pytest.approx(22.7 ** 2 / 9.81, rel=REL_ARITMETICA)
    yc, A, _ = M6.salida_critica_de_la_poza(Q=3.82, ancho_fondo=9.0)
    assert yc == pytest.approx(0.26, rel=REL_EJEMPLO_POZA)
    assert A == pytest.approx(2.48, rel=REL_EJEMPLO_POZA)


def test_ejemplo_si_del_tubo_de_1830_mm_mayor_que_60_pulgadas():
    """
    «Design Example: Riprap Basin (Culvert on a Mild Slope) (SI)», pags.
    impresas 10-11 a 10-13 (PDF 212 a 214): CMP de 1.83 m --MAS de 60 in, el
    caso que el apron no cubre--, Q = 3.82 m3/s, yo = 0.823 m (Figura 3.4),
    A = 1.15 m2, Vo = 3.32 m/s, ye = (1.15/2)^0.5 = 0.76 m, Fr = 1.22, TW =
    0.61 m. TW/ye = 0.80 -> Co = 4.0·0.80 - 1.6 = 1.61. Con D50 = 0.15 m:
    hs/ye = 0.933, hs = 0.71 m, LS = 7.1 m, LB = 10.7 m, WB = 9.0 m, yc =
    0.26 m, Vc = 1.5 m/s <= 2.1 («acceptable»). TW/yo = 0.61/0.823 = 0.74:
    sin proteccion adicional.
    """
    p = M6.poza_de_enrocado_hec14(
        V=_V(3.32), Q_celda=3.82, seccion=SeccionCircular(1.83), TW=0.61,
        y_salida=0.823, d50_piedra=0.15, origen_piedra="ejemplo",
        V_admisible=2.1)
    assert p.y_equivalente == pytest.approx(0.76, rel=REL_EJEMPLO_POZA)
    assert p.Fr == pytest.approx(1.22, rel=REL_EJEMPLO_POZA)
    assert p.Co == pytest.approx(1.61, rel=REL_EJEMPLO_POZA)
    assert p.hs == pytest.approx(0.71, rel=REL_EJEMPLO_POZA)
    assert p.longitud_poza == pytest.approx(7.1, rel=REL_EJEMPLO_POZA)
    assert p.longitud_total == pytest.approx(10.7, rel=REL_EJEMPLO_POZA)
    assert p.ancho_final == pytest.approx(9.0, rel=REL_EJEMPLO_POZA)
    assert p.yc_salida == pytest.approx(0.26, rel=REL_EJEMPLO_POZA)
    assert p.V_salida_poza < 2.1 and not p.extendida
    assert p.Wo == pytest.approx(1.83, rel=REL_FORMULA)
    assert p.proteccion_adicional is False


def test_ejemplo_si_del_tubo_con_la_piedra_mayor_dimensiona_con_la_menor():
    """
    Mismo ejemplo, «Step 2 (2nd iteration)»: D50 = 0.25 m da hs/D50 = 0.96 <
    2; «try a riprap size that will yield hS/D50 close to, but greater than
    2. (A basin sized for smaller riprap may be lined with larger riprap.)»
    El ejemplo prueba 0.205 m: hs = 0.41 m, hs/D50 = 2.0; LS = 3·Wo = 5.5 m
    (10·hs = 4.1 m); LB = 4·Wo = 7.3 m (15·hs = 6.2 m); WB = 6.7 m; yc =
    0.31 m, Ac = 2.28 m2, Vc = 1.7 m/s. «since the trial D50 is not
    available, the next larger riprap size (D50 = 0.25 m) would be used to
    line a basin with the given dimensions». El programa resuelve el D50 de
    hs/D50 = 2 EXACTO (0.204 m) y reviste con la piedra que se le da.
    """
    p = M6.poza_de_enrocado_hec14(
        V=_V(3.32), Q_celda=3.82, seccion=SeccionCircular(1.83), TW=0.61,
        y_salida=0.823, d50_piedra=0.25, origen_piedra="ejemplo",
        V_admisible=2.1)
    assert p.dimensionada_con_menor
    assert p.D50_dimensionamiento == pytest.approx(0.205, rel=REL_EJEMPLO_POZA)
    assert p.hs == pytest.approx(2 * p.D50_dimensionamiento, rel=REL_ARITMETICA)
    assert p.hs == pytest.approx(0.41, rel=REL_EJEMPLO_POZA)
    assert p.longitud_poza == pytest.approx(3 * 1.83, rel=REL_FORMULA)
    assert p.longitud_total == pytest.approx(4 * 1.83, rel=REL_FORMULA)
    assert p.longitud_apron == pytest.approx(1.83, rel=REL_FORMULA)
    assert p.ancho_final == pytest.approx(6.7, rel=REL_EJEMPLO_POZA)
    assert p.yc_salida == pytest.approx(0.31, rel=REL_EJEMPLO_POZA)
    assert p.V_salida_poza == pytest.approx(1.7, rel=REL_EJEMPLO_POZA)
    # Revestida con la piedra de 0.25 m: el espesor es el de ESA piedra.
    assert p.D50_piedra == pytest.approx(0.25, rel=REL_FORMULA)
    assert p.espesor == pytest.approx(0.50, rel=REL_FORMULA)


def test_ejemplo_cu_del_tubo_en_unidades_inglesas():
    """
    «Design Example: Riprap Basin (Culvert on a Mild Slope) (CU)», pags.
    impresas 10-14 a 10-16 (PDF 215 a 217): CMP de 6 ft, Q = 135 ft3/s, A =
    12.35 ft2, Vo = 10.9 ft/s, yo = 2.7 ft, ye = 2.48 ft, Fr = 1.22, TW = 2.0
    ft, Co = 1.62. D50 = 0.5 ft: hs = 2.3 ft, LS = 23 ft, LB = 34.5 ft, WB =
    29 ft, yc = 0.86 ft, Ac = 26.4 ft2, Vc = 5.1 ft/s.
    """
    ft = M_POR_FT
    p = M6.poza_de_enrocado_hec14(
        V=_V(10.9 * ft), Q_celda=135 * ft ** 3, seccion=SeccionCircular(6 * ft),
        TW=2.0 * ft, y_salida=2.7 * ft, d50_piedra=0.5 * ft,
        origen_piedra="ejemplo", V_admisible=7.0 * ft)
    assert p.y_equivalente / ft == pytest.approx(2.48, rel=REL_EJEMPLO_POZA)
    assert p.Co == pytest.approx(1.62, rel=REL_EJEMPLO_POZA)
    assert p.hs / ft == pytest.approx(2.3, rel=REL_EJEMPLO_POZA)
    assert p.longitud_total / ft == pytest.approx(34.5, rel=REL_EJEMPLO_POZA)
    assert p.ancho_final / ft == pytest.approx(29.0, rel=REL_EJEMPLO_POZA)
    assert p.V_salida_poza / ft == pytest.approx(5.1, rel=REL_EJEMPLO_POZA)


def test_ejemplo_cu_del_marco_extiende_la_poza_hasta_la_admisible():
    """
    «Design Example: Riprap Basin (Culvert on a Steep Slope) (CU)», pags.
    impresas 10-8 a 10-10 (PDF 209 a 211): marco de 8 x 6 ft, Q = 800 ft3/s,
    yo = 4 ft, Vo = 25 ft/s, TW = 2.8 ft, Vallow = 7 ft/s. Con D50 = 2.5 ft
    hs/D50 = 1.7 < 2: el ejemplo dimensiona con 2.3 ft (hs = 4.6 ft, LB = 69
    ft, WB = 54 ft) y en el paso 4 «VB = Vc = 7.5 ft/s (not acceptable). If
    the apron were extended (with a continued flare) such that the total
    basin length was 90 ft, the velocity would be reduced to the allowable
    level». El programa extiende el abocinado hasta Vc = Vallow y llega a la
    longitud total de la fuente (91 ft sin los redondeos del ejemplo).
    """
    ft = M_POR_FT
    p = M6.poza_de_enrocado_hec14(
        V=_V(25 * ft), Q_celda=800 * ft ** 3,
        seccion=SeccionRectangular(B=8 * ft, H=6 * ft), TW=2.8 * ft,
        y_salida=4 * ft, d50_piedra=2.5 * ft, origen_piedra="ejemplo",
        V_admisible=7.0 * ft)
    assert p.dimensionada_con_menor
    assert p.D50_dimensionamiento / ft == pytest.approx(2.3, rel=REL_EJEMPLO_POZA)
    assert p.hs / ft == pytest.approx(4.6, rel=REL_EJEMPLO_POZA)
    assert p.longitud_sin_extender / ft == pytest.approx(69, rel=REL_EJEMPLO_POZA)
    assert p.extendida
    assert p.longitud_total / ft == pytest.approx(90, rel=REL_EJEMPLO_POZA)
    assert p.V_salida_poza == pytest.approx(7.0 * ft, rel=REL_ARITMETICA)
    # El ancho final sigue el abocinado: WB = Wo + (2/3)·LB.
    assert p.ancho_final == pytest.approx(8 * ft + 2 / 3 * p.longitud_total,
                                          rel=REL_FORMULA)
    assert any("extiende" in a for a in p.avisos)


def test_paso_5_el_tw_alto_pide_proteccion_aguas_abajo_que_no_se_dimensiona():
    """
    Paso 5 (pag. 10-5): «With high tailwater (TW/yo ≥ 0.75), estimate
    centerline velocity at a series of downstream cross sections using
    Figure 10.3». El ejemplo del marco CU con TW = 4.2 ft: TW/yo = 1.05. La
    Figura 10.3 no esta digitalizada: se marca y se avisa, y Co = 2.4 (Ec.
    10.2, TW/ye > 1.0).
    """
    ft = M_POR_FT
    p = M6.poza_de_enrocado_hec14(
        V=_V(25 * ft), Q_celda=800 * ft ** 3,
        seccion=SeccionRectangular(B=8 * ft, H=6 * ft), TW=4.2 * ft,
        y_salida=4 * ft, d50_piedra=1.83 * ft, origen_piedra="ejemplo")
    assert p.Co == pytest.approx(2.4, rel=REL_FORMULA)
    assert p.proteccion_adicional is True
    assert any("Figura 10.3" in a for a in p.avisos)


# ===========================================================================
# 2 · La relacion de Co es un criterio [A]: envolvente o mejor ajuste
# ===========================================================================

def test_el_criterio_de_co_es_a_de_perfil_con_las_dos_relaciones():
    c = ca.CRITERIOS[CRITERIO_CO]
    assert c.etiqueta == "A" and c.nivel == ca.NIVEL_PERFIL
    assert c.valor == "envolvente"
    assert tuple(c.sensibilidad) == ("envolvente", "mejor_ajuste")
    assert set(HEC14_POZA_CO) == set(c.sensibilidad)


@pytest.mark.parametrize("relacion, x, esperado", [
    # Ec. (10.2), envolvente: 1.4 | 4.0·x - 1.6 | 2.4
    ("envolvente", 0.5, 1.4), ("envolvente", 0.8, 4.0 * 0.8 - 1.6),
    ("envolvente", 1.2, 2.4),
    # Ec. (10.3), mejor ajuste: 2.0 | 4.0·x - 1.0 | 3.0
    ("mejor_ajuste", 0.5, 2.0), ("mejor_ajuste", 0.8, 4.0 * 0.8 - 1.0),
    ("mejor_ajuste", 1.2, 3.0),
])
def test_co_por_la_relacion_declarada(relacion, x, esperado):
    assert M6.parametro_co_poza(x, relacion) == pytest.approx(esperado,
                                                               rel=REL_FORMULA)


def test_las_dos_relaciones_son_continuas_en_sus_bordes():
    for relacion in HEC14_POZA_CO:
        for x in (0.75, 1.0):
            assert M6.parametro_co_poza(x - 1e-12, relacion) == pytest.approx(
                M6.parametro_co_poza(x + 1e-12, relacion), rel=REL_ARITMETICA)


def test_con_mejor_ajuste_la_poza_es_menos_profunda():
    """Co mayor resta mas: hs/ye baja 0.6 con TW/ye < 0.75 (2.0 contra 1.4)."""
    def poza():
        return M6.poza_de_enrocado_hec14(
            V=_V(7.63), Q_celda=22.7,
            seccion=SeccionRectangular(B=2.44, H=1.83), TW=0.85,
            y_salida=1.22, d50_piedra=0.55, origen_piedra="ejemplo")
    envolvente = poza()
    ajuste = _con_criterio(CRITERIO_CO, "mejor_ajuste", poza)
    assert ajuste.Co == pytest.approx(2.0, rel=REL_FORMULA)
    assert envolvente.hs - ajuste.hs == pytest.approx(
        0.6 * envolvente.y_equivalente, rel=REL_ARITMETICA)
    assert ajuste.relacion_co == "mejor_ajuste"


# ===========================================================================
# 3 · Los limites de la poza: los que la fuente pone y el que el proyecto no
#     extiende
# ===========================================================================

def test_la_poza_de_varios_barriles_no_se_evalua():
    """Ensayos de UN conducto (num. 10.1.1); la fuente no da el Wo de varios."""
    with pytest.raises(MetodoNoEvaluableError) as e:
        M6.poza_de_enrocado_hec14(
            V=_V(3.32), Q_celda=3.82, seccion=SeccionCircular(1.83), TW=0.61,
            y_salida=0.823, d50_piedra=0.15, origen_piedra="t",
            numero_celdas=2)
    assert e.value.rotulo == MOTIVO_METODO_NO_EVALUABLE_HEC14
    assert "barriles" in e.value.motivo


def test_la_poza_con_froude_de_3_o_mas_no_se_evalua():
    """Table 1.1, fila «Riprap basin»: Froude «< 3»."""
    # Marco de 1 m, Q = 2, V = 10 m/s: ye = 0.2 m, Fr = 10/(9.81·0.2)^0.5 = 7.1.
    with pytest.raises(MetodoNoEvaluableError) as e:
        M6.poza_de_enrocado_hec14(
            V=_V(10.0), Q_celda=2.0, seccion=SeccionRectangular(B=1.0, H=1.0),
            TW=0.1, y_salida=0.2, d50_piedra=0.3, origen_piedra="t")
    assert e.value.rotulo == MOTIVO_METODO_NO_EVALUABLE_HEC14
    assert f"{HEC14_POZA_FROUDE_MAX:g}" in e.value.motivo


def test_sin_piedra_admisible_en_el_rango_de_los_ensayos_no_se_evalua():
    """
    Con Fr bajo y TW alto la hoya de la Ec. (10.1) no llega a 2·D50 ni con
    la piedra MENOR del rango (D50/ye = 0.1): hs/ye = 0.86·0.1^-0.55·Fr - Co.
    Marco de 2 m, Q = 1, V = 1 m/s: ye = 0.5 m, Fr = 1/(9.81·0.5)^0.5 = 0.452;
    TW = 0.6 -> TW/ye = 1.2, Co = 2.4; hs/ye = 3.0499·0.452 - 2.4 = -1.02 < 0.2.
    La fuente descarto los ensayos de hs/D50 < 2 (pag. 10-3).
    """
    with pytest.raises(MetodoNoEvaluableError) as e:
        M6.poza_de_enrocado_hec14(
            V=_V(1.0), Q_celda=1.0, seccion=SeccionRectangular(B=2.0, H=1.0),
            TW=0.6, y_salida=0.5, d50_piedra=0.1, origen_piedra="t")
    assert "hs/D50" in e.value.motivo


def test_la_piedra_bajo_el_rango_de_los_ensayos_se_sube_a_0_1_ye():
    """
    «Check to see that ... D50/ye >= 0.1» (pag. 10-5): por debajo «did not
    exhibit relationships that appeared useful for design» (pag. 10-2). El
    ejemplo del marco SI con una piedra de 0.05 m (D50/ye = 0.04): la poza
    se reviste con 0.1·ye = 0.122 m y lo marca.
    """
    p = M6.poza_de_enrocado_hec14(
        V=_V(7.63), Q_celda=22.7, seccion=SeccionRectangular(B=2.44, H=1.83),
        TW=0.85, y_salida=1.22, d50_piedra=0.05, origen_piedra="t")
    assert p.piedra_subida
    assert p.D50_piedra == pytest.approx(
        HEC14_POZA_D50_SOBRE_YE_MIN * p.y_equivalente, rel=REL_FORMULA)
    assert p.D50_minimo == pytest.approx(p.D50_piedra, rel=REL_FORMULA)


def test_cada_paso_de_la_poza_cita_su_fuente():
    p = M6.poza_de_enrocado_hec14(
        V=_V(3.32), Q_celda=3.82, seccion=SeccionCircular(1.83), TW=0.61,
        y_salida=0.823, d50_piedra=0.25, origen_piedra="ejemplo",
        V_admisible=2.1)
    codigos = [x.codigo for x in p.pasos]
    assert codigos == ["6.5p", "6.6p"]
    reg = _registro.construir()
    for x in p.pasos:
        for cita_id in x.citas_textuales:
            reg.cita(cita_id)
    assert "HEC14.10.1#EC_10_1" in p.pasos[0].citas_textuales
    assert "HEC14.10.1#MAYOR_REVISTE" in p.pasos[0].citas_textuales
    assert p.pasos[1].veredicto.tipo is TipoDeVeredicto.CUMPLE


# ===========================================================================
# 4 · El apron sigue con sus limites, y dice donde esta la alternativa
# ===========================================================================

@pytest.mark.parametrize("seccion", [SeccionRectangular(B=1.5, H=1.0),
                                     SeccionCircular(1.83)])
def test_el_apron_sigue_sin_evaluarse_y_remite_a_la_poza(seccion):
    with pytest.raises(MetodoNoEvaluableError) as e:
        M6.apron_hec14(Q_celda=1.0, seccion=seccion, TW=0.5, y_salida=None,
                       y_critico=0.5)
    assert "10.1" in e.value.procedimiento
    assert "poza" in e.value.procedimiento
    assert "no implementa" not in e.value.procedimiento


# ===========================================================================
# 5 · La Fase 6: la poza entra donde el apron no llega, y en nada mas
# ===========================================================================

RAIZ = Path(__file__).resolve().parents[1]
CSV = RAIZ / "tests" / "ejemplo_puntos.csv"
EXTERNOS_ANCHOS = RAIZ / "tests" / "linea_base_familia_c" / "entradas_ampliadas.json"


@pytest.fixture(scope="module")
def corrida_base(tmp_path_factory):
    """La corrida ancha de la linea base (la de tests/test_t8_correcciones)."""
    ruta = tmp_path_factory.mktemp("ve4g") / "externos.json"
    ruta.write_text(EXTERNOS_ANCHOS.read_text(encoding="utf-8"),
                    encoding="utf-8")
    return servicio.correr(
        CSV, servicio.cargar_datos_externos(ruta, {"luz_m": 2.75}), "perfil")


def _punto(informe, id_punto):
    return next(p for p in informe.puntos if p.punto.id == id_punto)


def test_dentro_del_dominio_del_apron_nada_cambia(corrida_base):
    """A-01 y A-02 (tubos de 0.90 m, un barril, TW en rango): sin poza."""
    for id_punto in ("A-01", "A-02"):
        p = _punto(corrida_base, id_punto).proteccion
        assert p.apron is not None and p.poza is None
        assert not any("poza" in a.lower() for a in p.avisos)


def _resultado(corrida_base, **cambios):
    r = _punto(corrida_base, "A-01").resultado.resultado_hidraulico
    base = dict(control_gobernante=ControlGobernante.ENTRADA,
                V_salida_cota_inferior=False, numero_celdas=1)
    base.update(cambios)
    return replace(r, **base)


def _salida(resultado, seccion, **kw):
    return M6.proteccion_salida(V=resultado.V_salida, resultado=resultado,
                                seccion=seccion, **kw)


def test_un_tubo_de_mas_de_60_pulgadas_toma_la_poza_bajo_la_envolvente(
        corrida_base):
    """
    El ejemplo SI del tubo de 1.83 m llevado a la Fase 6. La piedra que el
    programa pone es la de Laushey con V = 3.32 m/s: d50 = 3.32^2/(3.1·9.8)
    = 0.3628 m. Con ella hs/D50 < 2: la poza se dimensiona con la menor
    (hs = 2·D50) y se reviste con la de Laushey. Rige la envolvente
    (archivo): espesor = max(1.75·d50, 2·d50) = 2·d50; longitud = max(5.0,
    LB). El apron no se evaluo y lo dice.
    """
    r = _resultado(corrida_base, Q=3.82, Q_celda_m3s=3.82, TW_m=0.61,
                   y_salida_m=0.823, y_critico=0.9,
                   V_salida=_V(3.32))
    p = _salida(r, SeccionCircular(1.83))
    assert p.apron is None and p.poza is not None
    d50 = 3.32 ** 2 / (3.1 * 9.8)
    assert p.d50_laushey == pytest.approx(d50, rel=REL_ARITMETICA)
    assert p.d50 == pytest.approx(d50, rel=REL_ARITMETICA)
    assert p.espesor == pytest.approx(2 * d50, rel=REL_ARITMETICA)
    assert p.longitud == pytest.approx(max(5.0, p.poza.longitud_total),
                                       rel=REL_FORMULA)
    assert p.rige_la_envolvente
    assert any("poza de enrocado" in a and "rige la envolvente" in a
               for a in p.avisos)
    assert any("Sec. 10.1" in x for x in p.advertencias)
    assert "6.6c" in [x.codigo for x in p.pasos]
    assert "6.5p" in [x.codigo for x in p.pasos]


def test_un_marco_de_una_celda_toma_la_poza(corrida_base):
    """Marco de 1.20 x 0.90 m, un barril: el caso de la linea base de la C."""
    r = _resultado(corrida_base, Q=1.0, Q_celda_m3s=1.0, TW_m=0.2,
                   y_salida_m=0.35, y_critico=0.44, V_salida=_V(2.4))
    p = _salida(r, SeccionRectangular(B=1.2, H=0.9))
    assert p.poza is not None and p.rige_la_envolvente
    assert p.espesor + 1e-12 >= 2 * p.d50
    assert p.longitud + 1e-12 >= p.poza.longitud_total


def test_varios_barriles_siguen_rigiendo_laushey_con_aviso(corrida_base):
    r = _resultado(corrida_base, Q=3.0, Q_celda_m3s=1.5, numero_celdas=2,
                   TW_m=0.3, y_salida_m=0.5, y_critico=0.6,
                   V_salida=_V(2.5))
    p = _salida(r, SeccionCircular(1.0))
    assert p.apron is None and p.poza is None and not p.rige_la_envolvente
    assert any("poza de enrocado" in a and "NO se evaluo" in a
               and "barriles" in a for a in p.avisos)


def test_con_la_regla_manual_la_poza_es_contraste_y_avisa(corrida_base):
    r = _resultado(corrida_base, Q=3.82, Q_celda_m3s=3.82, TW_m=0.61,
                   y_salida_m=0.823, y_critico=0.9, V_salida=_V(3.32))
    p = _con_criterio(CRITERIO_REGLA, "manual",
                      lambda: _salida(r, SeccionCircular(1.83)))
    d50 = 3.32 ** 2 / (3.1 * 9.8)
    assert p.poza is not None and not p.rige_la_envolvente
    assert p.espesor == pytest.approx(1.75 * d50, rel=REL_ARITMETICA)
    assert p.longitud == pytest.approx(5.0, rel=REL_FORMULA)
    assert any("poza" in a and "espesor" in a for a in p.avisos)


def test_la_admisible_del_terreno_entra_al_paso_4(corrida_base):
    """Con el terreno declarado, Vallow es la de la Tabla Nº 11."""
    r = _resultado(corrida_base, Q=3.82, Q_celda_m3s=3.82, TW_m=0.61,
                   y_salida_m=0.823, y_critico=0.9, V_salida=_V(3.32))
    terrenos = V_MAX_NO_REVESTIDOS
    clave = next(iter(terrenos))
    p = _salida(r, SeccionCircular(1.83), tipo_terreno=clave,
                regimen_flujo="permanente")
    assert p.poza.V_admisible == pytest.approx(
        terrenos[clave]["permanente"], rel=REL_FORMULA)
    assert not p.poza.V_salida_poza > p.poza.V_admisible + 1e-9


# ===========================================================================
# 6 · enrocado-hec14 (2026-12-08): la poza se alarga por velocidad SOLO con el
#     receptor bajo; con el receptor alto la longitud la da la Figura 10.3
# ===========================================================================
#
# QUE DICE LA FUENTE (HEC-14, pags. impresas 10-2 a 10-8):
#   * num. 10.1.1: «For high tailwater (TW/yo > 0.75), the high velocity core
#     of water passes through the basin and diffuses downstream.»
#   * paso 5: «With high tailwater (TW/yo ≥ 0.75), estimate centerline
#     velocity at a series of downstream cross sections using Figure 10.3».
#   * el ejemplo del marco SI alarga la poza («If the apron were extended
#     ... 28.4 m») con TW = 0.85 m, TW/yo = 0.70; con TW = 1.28 m (TW/yo =
#     1.05) NO la alarga: «Protection must extend at least 41.0 m downstream
#     from the culvert brink» por la Figura 10.3. El CU hace lo mismo (90 ft
#     con TW/yo = 0.70).

# Lo que el redondeo de Vc a dos cifras mueve la longitud alargada: el
# ejemplo SI imprime «VB = Vc = 22.7/10.7 = 2.1 m/s» con WB = 21.4 m, y ese
# cociente es 2.12; con Vc = 2.10 exacto hacen falta ~4 % mas de longitud.
REL_VC_REDONDEADA = 5e-2

# Las cifras del diagnostico de E-10, escritas a dos decimales (hasta =
# 24.02 m) y a uno (longitud = 24.0 m): media unidad de la ultima cifra, con
# holgura para la lectura de la Figura 10.3 entre sus nodos.
ABS_DOS_DECIMALES = 1e-2
ABS_UN_DECIMAL = 5e-2


# E-10 del banco de iter17 con la app dc6af03 (el diagnostico del 08/12):
# marco 5.50 x 0.80, un barril, Q = 2.3485 m3/s, V = 3.085 m/s, yo = 0.163 m,
# TW = 0.546 m, d50 de Laushey 0.313 m, Vallow = 0.75 m/s (arena fina no
# coloidal, Tabla Nº 11). Antes: poza alargada a LB = 73.3 m.
def _e10(**kw):
    datos = dict(V=_V(3.085), Q_celda=2.3485,
                 seccion=SeccionRectangular(B=5.5, H=0.8), TW=0.546,
                 y_salida=0.163, d50_piedra=0.313, origen_piedra="Laushey")
    datos.update(kw)
    return M6.poza_de_enrocado_hec14(**datos)


def _hasta_figura_10_3_a_mano(Q, V, V_adm):
    """
    La Figura 10.3 a mano, sin las funciones del modulo: De = (4·A/pi)^0.5
    con A = Q/V, y el L/De en que VL/Vo = Vallow/Vo, interpolado en log-log
    entre los dos puntos de la curva que lo encierran (21 -> 0.28, impreso
    en el ejemplo, y 30 -> 0.20, de la recta 6/(L/De)).
    """
    import math
    De = (4 * (Q / V) / math.pi) ** 0.5
    x0, f0, x1, f1 = 21.0, 0.28, 30.0, 0.20
    r = V_adm / V
    assert f1 < r < f0, "el caso tiene que caer entre esos dos puntos"
    t = math.log(r / f0) / math.log(f1 / f0)
    return De, De * x0 * (x1 / x0) ** t


def test_e10_con_el_receptor_alto_la_poza_no_se_alarga():
    """
    TW/yo = 0.546/0.163 = 3.35 > 0.75: receptor alto. La poza del paso 3:
    hs = 0.135 m, LB = max(15·hs, 4·Wo) = 4·5.50 = 22.0 m, WB = 5.50 + (2/3)
    ·22.0 = 20.17 m; la velocidad critica en su salida (1.04 m/s) supera la
    admisible (0.75), y aun asi NO se alarga (antes: 73.3 m). La proteccion
    llega hasta donde la Figura 10.3 baja la velocidad del eje a 0.75 m/s:
    A = 2.3485/3.085 = 0.7613 m2, De = 0.9845 m, Vallow/Vo = 0.2431, L/De =
    21·(30/21)^0.4199 = 24.39, L = 24.01 m (24.02 en el diagnostico, con la
    V del informe sin redondear).
    """
    p = _e10(V_admisible=0.75)
    assert p.proteccion_adicional is True
    assert not p.extendida and p.no_se_alarga_por_tw_alto
    assert p.longitud_sin_extender == pytest.approx(4 * 5.5, rel=REL_FORMULA)
    assert p.longitud_total == pytest.approx(22.0, rel=REL_FORMULA)
    assert p.ancho_final == pytest.approx(5.5 + 2 / 3 * 22.0, rel=REL_FORMULA)
    assert p.V_salida_poza > 0.75
    _, hasta = _hasta_figura_10_3_a_mano(2.3485, 3.085, 0.75)
    assert p.proteccion_adicional_hasta == pytest.approx(hasta,
                                                         rel=REL_ARITMETICA)
    assert p.proteccion_adicional_hasta == pytest.approx(
        24.02, abs=ABS_DOS_DECIMALES)
    # El paso que lo explica, y el 6.6p que ya no da «cumple» con Vc > Vallow.
    codigos = [x.codigo for x in p.pasos]
    assert codigos == ["6.5p", "6.6p", "6.6q"]
    paso_q = p.pasos[2]
    assert paso_q.fundamento_id == "F6.POZA_TW_ALTO"
    assert paso_q.resultado.valor == pytest.approx(p.proteccion_adicional_hasta,
                                                   rel=REL_FORMULA)
    assert "HEC14.10.1.1#TW_ALTO" in paso_q.citas_textuales
    assert p.pasos[1].veredicto.tipo is TipoDeVeredicto.INDICADOR
    assert "HEC14.10.1#EXTENDER" not in p.pasos[1].citas_textuales
    assert any("NO se alarga" in a for a in p.avisos)


def test_e10_marco_fuera_de_la_relacion_ancho_alto_de_los_ensayos():
    """
    num. 10.1.1: marcos de 6 in de alto y de 12 a 24 in de ancho, B/H de 2 a
    4. E-10: 5.50/0.80 = 6.875. Se marca y se avisa; no se bloquea.
    """
    p = _e10(V_admisible=0.75)
    assert p.relacion_ancho_alto == pytest.approx(5.5 / 0.8, rel=REL_FORMULA)
    assert p.fuera_del_rango_ensayado
    assert any("B/H = 6.88" in a for a in p.avisos)
    # Un marco dentro del rango (1.20 x 0.60, B/H = 2) no se marca.
    dentro = M6.poza_de_enrocado_hec14(
        V=_V(2.4), Q_celda=1.0, seccion=SeccionRectangular(B=1.2, H=0.6),
        TW=0.2, y_salida=0.35, d50_piedra=0.2, origen_piedra="t")
    assert dentro.relacion_ancho_alto == pytest.approx(2.0, rel=REL_FORMULA)
    assert not dentro.fuera_del_rango_ensayado
    # Un tubo no tiene relacion ancho/alto.
    tubo = M6.poza_de_enrocado_hec14(
        V=_V(3.32), Q_celda=3.82, seccion=SeccionCircular(1.83), TW=0.61,
        y_salida=0.823, d50_piedra=0.15, origen_piedra="ejemplo")
    assert tubo.relacion_ancho_alto is None
    assert not tubo.fuera_del_rango_ensayado


def test_ejemplo_si_con_el_tw_alto_no_alarga_y_llega_a_41_m():
    """
    Segunda condicion del ejemplo del marco SI (pag. impresa 10-8): TW = 1.28
    m, TW/yo = 1.28/1.22 = 1.05. «De = [3.00(4)/π]^1/2 = 1.95 m»; la tabla
    del ejemplo llega a L/De = 21 (L = 41.0 m, VL = 2.13 m/s) y «Protection
    must extend at least 41.0 m downstream from the culvert brink». La
    fuente se queda en la seccion tabulada (VL = 2.13 ≈ 2.1); el programa
    resuelve VL = Vallow sobre la curva, de modo que su L queda entre esa
    seccion (21·De) y la siguiente entera (22·De). Y la poza NO se alarga
    aunque su velocidad critica pase la admisible.
    """
    p = M6.poza_de_enrocado_hec14(
        V=_V(7.63), Q_celda=22.7, seccion=SeccionRectangular(B=2.44, H=1.83),
        TW=1.28, y_salida=1.22, d50_piedra=0.55, origen_piedra="ejemplo",
        V_admisible=2.1)
    assert p.proteccion_adicional is True
    assert p.V_salida_poza > 2.1 and p.no_se_alarga_por_tw_alto
    assert not p.extendida
    assert p.longitud_total == pytest.approx(p.longitud_sin_extender,
                                             rel=REL_FORMULA)
    De, hasta = _hasta_figura_10_3_a_mano(22.7, 7.63, 2.1)
    assert De == pytest.approx(1.95, rel=REL_EJEMPLO_POZA)
    assert p.proteccion_adicional_hasta == pytest.approx(hasta,
                                                         rel=REL_ARITMETICA)
    assert 41.0 <= p.proteccion_adicional_hasta <= 22 * De
    assert p.proteccion_adicional_hasta == pytest.approx(41.0,
                                                         rel=REL_VC_REDONDEADA)


def test_ejemplo_si_con_tw_bajo_sigue_alargando_hasta_28_4_m():
    """
    Primera condicion del mismo ejemplo, con la piedra de 0.75 m (pag. 10-7 y
    10-8): TW/yo = 0.70 <= 0.75, la poza de la 3a iteracion (LB = 21.3 m, WB
    = 16.6 m) da Vc = 2.3 > 2.1 y «If the apron were extended (with a
    continued flare) such that the total basin length was 28.4 m, the
    velocity would be reduced to the allowable level». A 28.4 m (WB = 21.4)
    la fuente imprime Vc = 2.1, que es 22.7/10.7 = 2.12 redondeado; el
    programa alarga hasta Vc = 2.10 exacto, un poco mas.
    """
    p = M6.poza_de_enrocado_hec14(
        V=_V(7.63), Q_celda=22.7, seccion=SeccionRectangular(B=2.44, H=1.83),
        TW=0.85, y_salida=1.22, d50_piedra=0.75, origen_piedra="ejemplo",
        V_admisible=2.1)
    assert p.proteccion_adicional is False
    assert p.extendida and not p.no_se_alarga_por_tw_alto
    assert p.longitud_sin_extender == pytest.approx(21.3, rel=REL_EJEMPLO_POZA)
    assert p.V_salida_poza == pytest.approx(2.1, rel=REL_ARITMETICA)
    vc_impresa = 22.7 / 10.7     # la fuente la imprime redondeada a 2.1
    assert round(vc_impresa, 1) == pytest.approx(2.1, rel=REL_FORMULA)
    assert p.longitud_total >= 28.4
    assert p.longitud_total == pytest.approx(28.4, rel=REL_VC_REDONDEADA)
    assert p.proteccion_adicional_hasta is None
    assert "HEC14.10.1#EXTENDER" in p.pasos[1].citas_textuales


def test_sin_el_tirante_de_borde_se_alarga_del_lado_seguro():
    """Sin yo no se sabe si el receptor es bajo: se alarga, y se avisa."""
    p = M6.poza_de_enrocado_hec14(
        V=_V(7.63), Q_celda=22.7, seccion=SeccionRectangular(B=2.44, H=1.83),
        TW=0.85, y_salida=None, d50_piedra=0.75, origen_piedra="ejemplo",
        V_admisible=2.1)
    assert p.proteccion_adicional is None
    assert p.extendida
    assert any("lado seguro" in a for a in p.avisos)


@pytest.mark.parametrize("b_canal, alarga", [(18.0, True), (10.0, False)])
def test_con_el_canal_de_salida_la_poza_no_se_abre_mas_que_su_solera(
        b_canal, alarga):
    """
    Paso 3: «the cross section of the basin at the exit conforms to the cross
    section of the natural channel». El ejemplo SI con TW = 0.85 y la piedra
    de 0.75 m alarga la poza hasta WB ≈ 22 m. Con un canal de 18 m de solera
    se queda en WB = 18 m (LB = (18 - 2.44)·3/2) y Vc sigue sobre 2.1: la
    proteccion sigue por el canal (paso 6.6r). Con uno de 10 m, mas angosto
    que la poza del paso 3 (WB = 16.6 m), la poza se abre solo hasta los 10 m
    (aud3 M-3: hasta el 09/12 quedaba en 16.6) y no se alarga.
    """
    p = M6.poza_de_enrocado_hec14(
        V=_V(7.63), Q_celda=22.7, seccion=SeccionRectangular(B=2.44, H=1.83),
        TW=0.85, y_salida=1.22, d50_piedra=0.75, origen_piedra="ejemplo",
        V_admisible=2.1, ancho_canal_salida=b_canal)
    assert p.limitada_por_el_canal and p.ancho_canal_salida == b_canal
    assert p.extendida is alarga
    assert p.V_salida_poza > 2.1
    assert p.pasos[1].veredicto.tipo is TipoDeVeredicto.INDICADOR
    assert "HEC14.10.1.5#PASO_3" in p.pasos[1].citas_textuales
    # --- aud3 M-3 --- la cola por el canal, con la Figura 10.3 desde la
    # salida de la poza y la piedra de la Ec. (10.6).
    cola = next(x for x in p.pasos if x.codigo == "6.6r")
    assert p.proteccion_adicional_hasta == pytest.approx(
        p.longitud_total + cola.resultado.valor, rel=REL_FORMULA)
    assert p.D50_proteccion_adicional == pytest.approx(
        0.692 / 1.65 * p.V_salida_poza ** 2 / (2 * 9.81), rel=REL_ARITMETICA)
    assert p.ancho_final == pytest.approx(b_canal, rel=REL_FORMULA)
    assert p.ajustada_al_canal is not alarga
    if alarga:
        assert p.ancho_final == pytest.approx(b_canal, rel=REL_FORMULA)
        assert p.longitud_total == pytest.approx((b_canal - 2.44) * 3 / 2,
                                                 rel=REL_FORMULA)
    else:
        assert p.longitud_total == pytest.approx(p.longitud_sin_extender,
                                                 rel=REL_FORMULA)


def test_un_canal_mas_ancho_que_lo_que_pide_la_velocidad_no_cambia_nada():
    sin = M6.poza_de_enrocado_hec14(
        V=_V(7.63), Q_celda=22.7, seccion=SeccionRectangular(B=2.44, H=1.83),
        TW=0.85, y_salida=1.22, d50_piedra=0.75, origen_piedra="ejemplo",
        V_admisible=2.1)
    con = M6.poza_de_enrocado_hec14(
        V=_V(7.63), Q_celda=22.7, seccion=SeccionRectangular(B=2.44, H=1.83),
        TW=0.85, y_salida=1.22, d50_piedra=0.75, origen_piedra="ejemplo",
        V_admisible=2.1, ancho_canal_salida=40.0)
    assert not con.limitada_por_el_canal
    assert con.longitud_total == pytest.approx(sin.longitud_total,
                                               rel=REL_FORMULA)


def test_e10_en_la_fase_6_la_longitud_es_la_de_la_figura_10_3(corrida_base):
    """
    E-10 por la Fase 6 entera con la regla «envolvente_hec14»: el apron no
    llega (marco), rige la poza, y la longitud es max(L adoptada 5.0, LB
    22.0, L de la Figura 10.3 24.01) = 24.01 m (antes 73.3 m). La piedra es
    la de Laushey (3.085^2/(3.1·9.8) = 0.313 m) y el espesor 2·D50. El
    alcance dice que el marco esta fuera de los ensayos.
    """
    r = _resultado(corrida_base, Q=2.3485, Q_celda_m3s=2.3485, TW_m=0.546,
                   y_salida_m=0.163, y_critico=0.265, V_salida=_V(3.085))
    p = _salida(r, SeccionRectangular(B=5.5, H=0.8),
                tipo_terreno="arena_fina_no_coloidal",
                regimen_flujo="intermitente")
    assert p.poza is not None and p.rige_la_envolvente
    assert p.poza.V_admisible == pytest.approx(0.75, rel=REL_FORMULA)
    assert not p.poza.extendida
    _, hasta = _hasta_figura_10_3_a_mano(2.3485, 3.085, 0.75)
    assert p.longitud == pytest.approx(max(5.0, 22.0, hasta), rel=REL_ARITMETICA)
    assert p.longitud == pytest.approx(24.0, abs=ABS_UN_DECIMAL)
    d50 = 3.085 ** 2 / (3.1 * 9.8)
    assert p.d50 == pytest.approx(d50, rel=REL_ARITMETICA)
    assert p.espesor == pytest.approx(2 * d50, rel=REL_ARITMETICA)
    regla = next(x for x in p.pasos if x.codigo == "6.6c")
    assert "L Figura 10.3" in regla.formula
    assert "6.6q" in [x.codigo for x in p.pasos]
    # --- aud3 M-9 --- la quinta: la poza con un solo tirante del receptor.
    assert len(p.advertencias) == 5
    assert "B/H = 6.88" in p.advertencias[3]
    assert p.advertencias[4] == M6.ADVERTENCIA_ALCANCE_POZA_UN_SOLO_TW
