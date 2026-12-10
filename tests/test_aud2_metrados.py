"""
--- segunda auditoria Fable (2026-12-07) --- M-08 y m-15: la partida del
concreto de cada elemento armado y una sola fila 504.A en los totales.

  M-08. El 89.6 % del concreto salia como «Clase sin determinar»: el marco
        tenia la clase fija en «sin determinar» y los cabezales con f'c de
        35 MPa no tienen clase de concreto REFORZADO en la Tabla 503-07 (el
        reforzado llega a la Clase C, 28 MPa; las A y B son de pre y
        postensado). Ahora el marco se clasifica con el f'c del portico, un
        f'c mayor que la Clase C sale como partida especial con su f'c, y los
        dos motivos (sin f'c / f'c fuera de la tabla) van en avisos distintos.
  m-15. El acero del portico decia «Acero de Refuerzo» y el de los cabezales
        «Acero de Refuerzo (fy = 420 MPa)»: dos filas 504.A en los totales.

(M-07 y m-11 estan en tests/test_cierre_c2_metrados.py, con sus cuentas a
mano.)
"""

from types import SimpleNamespace

import pytest

from src.constantes_normativas import (CLASES_CONCRETO_EG2013_MPA,
                                       PARTIDA_CONCRETO_ESPECIAL_FC)
from src.modelos import (FormaSeccion, MetradoDelPunto, PARTIDA_DEL_EG2013,
                         PARTIDA_ESPECIAL, SeccionRectangular, TipoMaterial)
from src.modulos import M12_metrados as M12
from src.modulos.M9_cabezal import TIPO_GRAVEDAD
from tests.apoyo.aproximacion import REL_TRANSPORTE
from tests.apoyo.criterios import declarados
from tests.test_M12_metrados import _cabezal

FC_SESION = 35.0           # el f'c del cabezal y del portico de la corrida
SIN_FC = "el armado no se evaluo"
# Sumar en otro orden los mismos kilos: el redondeo de la suma flotante.
REL_SUMA = 1e-12


# ===========================================================================
# M-08. La partida del concreto
# ===========================================================================

@pytest.mark.parametrize("fc, clase", ((28.0, "C"), (21.0, "D"),
                                       (17.5, "E"), (25.0, "C")))
def test_con_clase_es_503A_de_la_menor_clase_que_alcanza(fc, clase):
    pc = M12.partida_del_concreto(fc, None, "marco", SIN_FC)
    assert (pc.partida, pc.etiqueta) == ("503.A", PARTIDA_DEL_EG2013)
    assert pc.descripcion == f"Concreto Estructural (Clase {clase})"
    assert pc.aviso == ""


def test_el_cabezal_de_gravedad_es_clase_G():
    pc = M12.partida_del_concreto(None, TIPO_GRAVEDAD, "cabezal", SIN_FC)
    assert pc.descripcion == "Concreto Estructural (Clase G)"


def test_un_fc_mayor_que_la_clase_C_es_partida_especial_con_su_fc():
    pc = M12.partida_del_concreto(FC_SESION, None, "marco", SIN_FC)
    assert pc.partida == "" and pc.etiqueta == PARTIDA_ESPECIAL
    assert pc.descripcion == PARTIDA_CONCRETO_ESPECIAL_FC.format(fc=FC_SESION)
    assert "f'c = 35 MPa (partida especial)" in pc.descripcion
    assert "supera la Clase C" in pc.aviso
    assert f"{CLASES_CONCRETO_EG2013_MPA['C']:g} MPa" in pc.aviso
    assert SIN_FC not in pc.aviso


def test_sin_fc_es_clase_sin_determinar_con_su_motivo_y_no_el_otro():
    pc = M12.partida_del_concreto(None, None, "marco", SIN_FC)
    assert (pc.partida, pc.etiqueta) == ("503.A", PARTIDA_DEL_EG2013)
    assert pc.descripcion == "Concreto Estructural (Clase sin determinar)"
    assert SIN_FC in pc.aviso
    assert "supera" not in pc.aviso


def _marco(fc_mpa):
    cabezal = SimpleNamespace(id_punto="P-1", longitud_metrado=12.0,
                              motivo_sin_longitud="")
    material = SimpleNamespace(tipo=TipoMaterial.CONCRETO_REFORZADO,
                               forma=FormaSeccion.RECTANGULAR)
    (r,) = M12.renglones_conducto(
        material=material, seccion=SeccionRectangular(B=2.0, H=1.5),
        celdas=1, espesor=0.25, cabezal=cabezal, S=0.01, fc_mpa=fc_mpa)
    return r


def test_el_marco_se_clasifica_con_el_fc_del_portico():
    especial = _marco(FC_SESION)
    assert especial.etiqueta_partida == PARTIDA_ESPECIAL
    assert "f'c = 35 MPa" in especial.descripcion
    assert any("supera la Clase C" in a for a in especial.avisos)
    assert "f'c = 35 MPa, partida especial" in especial.paso.resultado.procedencia
    clase_c = _marco(28.0)
    assert clase_c.descripcion == "Concreto Estructural (Clase C)"
    assert clase_c.avisos == ()
    assert clase_c.cantidad == pytest.approx(especial.cantidad,
                                             rel=REL_TRANSPORTE)


def test_el_marco_sin_portico_armado_dice_ese_motivo():
    r = _marco(None)
    assert r.descripcion == "Concreto Estructural (Clase sin determinar)"
    (aviso,) = r.avisos
    assert "el portico del marco no se armo" in aviso
    # el motivo de antes (el armado fuera del alcance) ya no se escribe
    assert "armado_seccion_marco" not in aviso


def test_los_cabezales_con_fc_de_35_son_partida_especial():
    cab = _cabezal()
    for a in cab.armado:
        a.fc_mpa = FC_SESION
    renglones = M12.renglones_concreto_cabezales(
        cabezal=cab, seccion=SeccionRectangular(B=1.0, H=1.0), celdas=1,
        espesor=0.20)
    assert {r.etiqueta_partida for r in renglones} == {PARTIDA_ESPECIAL}
    assert all("supera la Clase C" in r.avisos[0] for r in renglones)


def test_los_cabezales_sin_armado_dicen_que_no_se_evaluo():
    cab = _cabezal()
    cab.armado = ()
    renglones = M12.renglones_concreto_cabezales(
        cabezal=cab, seccion=SeccionRectangular(B=1.0, H=1.0), celdas=1,
        espesor=0.20)
    for r in renglones:
        assert "Clase sin determinar" in r.descripcion
        (aviso,) = r.avisos
        assert "no se evaluo" in aviso and "supera" not in aviso


# ===========================================================================
# m-15. Una sola fila 504.A
# ===========================================================================

def test_el_acero_del_portico_y_el_de_los_cabezales_suman_en_una_fila():
    from tests.test_ve7_lote_b_portico import _portico_cerrado
    d, declarado = _portico_cerrado()
    assert d.fy_mpa == pytest.approx(420.0, rel=REL_TRANSPORTE)
    with declarados(dict(declarado, incremento_acero_por_despiece=0.10)):
        (portico,) = M12.renglones_acero_portico(
            portico=d, cabezal=SimpleNamespace(longitud_metrado=10.0,
                                               id_punto="P-1"), S=0.01)
        cabezales = M12.renglones_acero_cabezales(cabezal=_cabezal())
    assert portico.descripcion == "Acero de Refuerzo (fy = 420 MPa)"
    totales = [t for t in M12.totales_por_partida(
        (MetradoDelPunto("P-1", (portico,) + cabezales),))
        if t.partida == "504.A"]
    (fila,) = totales
    assert fila.cantidad == pytest.approx(
        portico.cantidad + sum(r.cantidad for r in cabezales),
        rel=REL_SUMA)
