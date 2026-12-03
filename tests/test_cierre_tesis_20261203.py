"""
tests/test_cierre_tesis_20261203.py
===================================
Rama `cierre-tesis-20261203`: los datos por punto que el cierre del diseno de
la Via de Evitamiento de La Union necesito y la app no tenia.

- `borde_libre_canal_del_punto_m` (VC1, Familia C): el resguardo que el canal
  tiene hoy en el cruce, en lugar del criterio 'borde_libre_canal_m'.
- `carga_velocidad_canal_m` (VC3, Familia C): v^2/2g del canal, que VC3 suma
  aguas abajo para comparar energias.
- `conducto_marco_del_punto` (Familias A y B): el punto prueba el marco de
  concreto en lugar de los tubos.
- `espesor_pared_cajon_del_punto_m`: el canto del marco de ESE punto.
- V1 con el resalto que no cabe en el barril: la procedencia no revienta.
"""

from __future__ import annotations

import pytest

from src import servicio
from src.modelos import DatoInvalidoError, Familia, FormaSeccion, TipoMaterial
from src.modulos import M2_material as M2
from src.modulos import M5_verificaciones as M5
from tests.apoyo.aproximacion import REL_TRANSPORTE
from tests.test_M2_material import punto_a, puntos  # noqa: F401 (fixtures)
from tests.test_M5_verificaciones import _punto_de_canal, _resultado


# --------------------------------------------------------------------------
# VC1 con el borde libre del punto
# --------------------------------------------------------------------------

def test_vc1_usa_el_borde_libre_del_punto_y_lo_suelta_al_salir():
    resultado = _resultado(HW_entrada=0.90, HW_salida=0.20)
    con_criterio = M5.vc1_borde_libre_canal(punto=_punto_de_canal(),
                                            resultado=resultado)
    assert not con_criterio.cumple          # 37.18 contra 37.48 - 0.50
    with M5.borde_libre_canal_del_punto(0.20):
        del_punto = M5.vc1_borde_libre_canal(punto=_punto_de_canal(),
                                             resultado=resultado)
    assert del_punto.cumple                 # 37.18 contra 37.48 - 0.20
    assert del_punto.valor_admisible == pytest.approx(37.28,
                                                      rel=REL_TRANSPORTE)
    assert del_punto.paso.elecciones == ()
    despues = M5.vc1_borde_libre_canal(punto=_punto_de_canal(),
                                       resultado=resultado)
    assert despues.valor_admisible == pytest.approx(36.98, rel=REL_TRANSPORTE)


def test_el_borde_libre_del_punto_no_pasa_por_la_banda_del_baden():
    # 0.139 m esta fuera de la banda 0.30-0.50 del criterio y se acepta:
    # es un dato del cruce, no una eleccion dentro de la banda.
    with M5.borde_libre_canal_del_punto(0.139):
        v = M5.vc1_borde_libre_canal(punto=_punto_de_canal(),
                                     resultado=_resultado(HW_entrada=0.60))
    assert v.valor_admisible == pytest.approx(37.48 - 0.139,
                                              rel=REL_TRANSPORTE)


@pytest.mark.parametrize("malo", [-0.1, float("nan"), True])
def test_el_borde_libre_del_punto_rechaza_valores_sin_sentido(malo):
    with pytest.raises(DatoInvalidoError):
        with M5.borde_libre_canal_del_punto(malo):
            pass


# --------------------------------------------------------------------------
# VC3 en energias
# --------------------------------------------------------------------------

def _vc3(**kw):
    from dataclasses import replace
    from tests.test_t3_familia_c import _punto_c01
    punto = replace(_punto_c01(), cota_fondo_receptor=36.20)
    return M5.vc3_rasante_canal(punto=punto, cota_entrada_msnm=36.30,
                                HW=0.62, TW=0.41, desnivel_perfil_m=0.30, **kw)


def test_vc3_suma_la_carga_de_velocidad_del_canal_aguas_abajo():
    # perdida en laminas = (36.30 + 0.62) - (36.20 + 0.41) = 0.31 > 0.30
    assert not _vc3().cumple
    with M5.carga_velocidad_canal_del_punto(0.05):
        v = _vc3()
    # en energias: 0.31 - 0.05 = 0.26 <= 0.30
    assert v.cumple
    assert v.valor_obtenido == pytest.approx(0.26, rel=REL_TRANSPORTE)
    assert "hv_canal" in v.paso.formula
    assert not _vc3().cumple                 # se suelta al salir


# --------------------------------------------------------------------------
# El marco en la Familia A
# --------------------------------------------------------------------------

def test_la_familia_a_prueba_el_marco_si_el_punto_lo_declara(punto_a):
    assert {m.forma for m in M2.materiales_candidatos(punto_a)} == {
        FormaSeccion.CIRCULAR}
    with M2.conducto_marco_del_punto(True):
        (marco,) = M2.materiales_candidatos(punto_a)
        assert M2.tipos_candidatos(punto_a) == (
            TipoMaterial.CONCRETO_REFORZADO,)
    assert marco.forma is FormaSeccion.RECTANGULAR
    assert len(M2.materiales_candidatos(punto_a)) == len(TipoMaterial)


def test_el_marco_del_punto_exige_un_booleano():
    with pytest.raises(DatoInvalidoError):
        with M2.conducto_marco_del_punto("si"):
            pass


# --------------------------------------------------------------------------
# Las claves nuevas existen y van a su familia
# --------------------------------------------------------------------------

def test_las_claves_del_cierre_son_externas_y_de_su_familia():
    for clave in ("borde_libre_canal_del_punto_m", "carga_velocidad_canal_m"):
        assert clave in servicio.CLAVES_EXTERNAS
        assert servicio.FAMILIAS_QUE_USAN[clave] == (Familia.C,)
    assert "conducto_marco_del_punto" in servicio.CLAVES_BOOLEANAS
    assert servicio.FAMILIAS_QUE_USAN["conducto_marco_del_punto"] == (
        Familia.A, Familia.B)
    assert "espesor_pared_cajon_del_punto_m" in servicio.CLAVES_EXTERNAS
