"""
tests/test_ve7_lote_b_metrados.py
=================================
VE-7, lote B, item B7 (VE5-MET-01; decision del consultor Fable, triaje
VE-7, 2026-11-20): lo que la Fase 11 no metra --el relleno para estructuras
(502.A), la cama y el emboquillado de la entrada-- sale como un renglon
EXPLICITO «no medido», con su motivo, en la fase de los metrados: un
`Bloqueo` de `servicio.FASE_METRADOS` como cualquier renglon que no se pudo
medir, para que el cuadro no lo omita en silencio. Los demas rubros siguen.

--- cierre C2 --- El relleno, la cama del marco y el revestimiento de la
entrada se miden desde el cierre (`M12.renglones_relleno_estructuras`,
`renglones_cama_y_reemplazo`, `renglones_revestimiento_entrada`); de la
lista de «no medidos» queda la distribucion del marco sin armar.

Sobre la corrida de referencia `expediente_cabezal` (la de
`tests/test_M12_metrados.py`), con A-01 metrado.
"""

import pytest

from src import servicio
from src.modelos import MOTIVO_METODO_NO_EVALUABLE_METRADO, TipoDeBloqueo
from src.modulos import M12_metrados as M12


@pytest.fixture(scope="module")
def corrida():
    from src import indice_formulas as idx
    ref = next(c for c in idx.CORRIDAS_DE_REFERENCIA
               if c.nombre == "expediente_cabezal")
    return idx.correr_referencia(ref)


def _a01(corrida):
    return next(p for p in corrida.puntos if p.punto.id == "A-01")


def test_los_no_medidos_son_bloqueos_de_la_fase_de_metrados(corrida):
    """
    --- cierre C2 --- El relleno (502.A), la cama del marco y el
    revestimiento de la entrada SE MIDEN: en el tubo de A-01 no queda ningun
    «no medido». Lo que el relleno y el revestimiento necesitan y la
    referencia no declara son sus dos [A], y eso es un `CRITERIO_PENDIENTE`
    de su etapa, no un «no medido».
    """
    a01 = _a01(corrida)
    assert a01.metrado is not None and a01.metrado.renglones
    assert a01.resultado.material.forma.value == "circular"
    assert not [b for b in a01.bloqueos
                if b.fase == servicio.FASE_METRADOS
                and b.etapa.endswith(": no medido")]
    pendientes = {b.etapa: b.criterio for b in a01.bloqueos
                  if b.fase == servicio.FASE_METRADOS
                  and b.tipo is TipoDeBloqueo.CRITERIO_PENDIENTE}
    assert pendientes[servicio.ETAPA_METRADO_RELLENO] ==         M12.CRITERIO_RELLENO_SOBRE_CLAVE
    assert pendientes[servicio.ETAPA_METRADO_REVESTIMIENTO] ==         M12.CRITERIO_REVESTIMIENTO_ENTRADA
    assert set(M12.RENGLONES_NO_MEDIDOS) == {M12.NO_MEDIDO_DISTRIBUCION}


def test_los_demas_rubros_siguen_medidos(corrida):
    rubros = {r.rubro for r in _a01(corrida).metrado.renglones}
    assert {"conducto", "excavacion", "concreto", "reemplazo"} <= rubros


def test_el_renglon_no_medido_lleva_su_motivo_y_lo_que_haria_falta():
    for elemento, (procedimiento, motivo) in M12.RENGLONES_NO_MEDIDOS.items():
        with pytest.raises(Exception) as exc:
            M12.renglon_no_medido(elemento, id_punto="X-01")
        assert exc.value.procedimiento == procedimiento
        assert exc.value.motivo == f"no medido: {motivo}"
        assert "X-01" in str(exc.value)
        assert MOTIVO_METODO_NO_EVALUABLE_METRADO in str(exc.value)
        assert M12.etapa_no_medido(elemento) ==             f"metrado de {elemento}: no medido"
