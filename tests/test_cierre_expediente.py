"""
tests/test_cierre_expediente.py
===============================
Cierre C2 (informe de la auditoria del cierre, seccion 4.A): la GUARDIA DEL
CIERRE. Hasta el cierre, ningun expediente podia cerrar: el relleno para
estructuras (502.A), la cama del marco y el revestimiento de la entrada
salian siempre «no medido», y un «no medido» es un bloqueo real
(`Informe.bloqueos_reales`). Esta prueba corre un expediente de DOS obras
del proyecto --un tubo (0+200) y un marco (1+100)-- con las entradas de la
iteracion 17 candidata y la sesion A, y exige que cierre: las dos
dimensionadas, ninguna etapa bloqueada y «Expediente cerrado: si» en el
resumen de la consola.

Las entradas viven en `tests/fixtures/cierre_expediente/` (su
`externos.json` lo dice en `_advertencia`): el CSV de los dos puntos con la
celda del caudal vacia, sus dos cuencas y la serie de Bernal, para que la
Fase 1-bis calcule el caudal de diseño y el del evento extremo como en la
corrida del proyecto. Las declaraciones son las de la sesion A mas las dos
[A] que el cierre agrega ('relleno_estructuras_sobre_clave_m' y
'revestimiento_talud_entrada').
"""

from pathlib import Path

import pytest

import cli
from src import indice_formulas as idx
from src.modulos import M12_metrados as M12

CARPETA = Path(__file__).resolve().parent.joinpath("fixtures",
                                                  "cierre_expediente")


class _Cierre(idx.CorridaDeReferencia):
    @property
    def carpeta(self) -> Path:
        return CARPETA


@pytest.fixture(scope="module")
def informe():
    return idx.correr_referencia(_Cierre(
        "cierre_expediente", "expediente",
        "DATOS DEL PROYECTO (iteracion 17 candidata) reducidos a dos obras"))


def test_el_expediente_de_un_tubo_y_un_marco_cierra(informe):
    assert [p.punto.id for p in informe.puntos] == ["0+200", "1+100"]
    formas = [p.resultado.material.forma.value for p in informe.puntos]
    assert formas == ["circular", "rectangular"]
    assert informe.bloqueos_reales() == ()
    assert informe.cerrado is True


def test_la_consola_dice_que_cierra(informe):
    lineas = cli._lineas_resumen(informe)
    assert "Puntos dimensionados    : 2" in lineas
    assert "Etapas bloqueadas       : 0" in lineas
    # --- aud2 B-01 --- el «si» cuenta y nombra las condiciones del cierre.
    assert f"Expediente cerrado      : {informe.titular_del_cierre()}" in lineas
    assert informe.titular_del_cierre().startswith("si, con ")


def test_lo_que_era_no_medido_esta_medido(informe):
    tubo, marco = informe.puntos
    rubros_tubo = {r.rubro for r in tubo.metrado.renglones}
    rubros_marco = {r.rubro for r in marco.metrado.renglones}
    assert {"relleno", "reemplazo",
            "revestimiento de la entrada"} <= rubros_tubo
    assert "cama del marco" not in rubros_tubo
    assert {"relleno", "cama del marco", "reemplazo",
            "revestimiento de la entrada"} <= rubros_marco
    assert not [b for p in informe.puntos for b in p.bloqueos
                if b.etapa.startswith("metrado de ")
                and b.etapa.endswith(": no medido")]
    assert set(M12.RENGLONES_NO_MEDIDOS) == {M12.NO_MEDIDO_DISTRIBUCION}
