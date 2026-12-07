"""
--- arreglos de fallas (2026-12-06), punto 3 --- LA REGLA DEL AUTOR PARA EL
TRANSITO POR EMBALSE (ficha TPE-01; `servicio._con_la_regla_del_transito`):
con el transito declarado, el bucle de MD corre con el pico del racional y
con el transito, y el transito se APLICA solo si cambia la obra a favor (el
racional no cierra y el transito si, o el transito cierra con una obra de
menor area llena). Si no, manda el racional y la memoria muestra el transito
como calculado y no aplicado.

`correr` es un doble del bucle de MD: devuelve el resultado que se le diga
y anota en la traza y en los bloqueos de la corrida, para ver cuales se
quedan.
"""

from types import SimpleNamespace

import pytest

from src import servicio


def _obra(etiqueta="Ø 0.90", area=0.636, material="Concreto reforzado",
          celdas=1, aceptado=True, transito="T", motivo=None):
    return SimpleNamespace(
        aceptado=aceptado, motivo_rechazo=motivo,
        material=SimpleNamespace(nombre=material),
        seccion=SimpleNamespace(etiqueta=lambda: etiqueta, area_llena=area),
        resultado_hidraulico=SimpleNamespace(numero_celdas=celdas),
        transito=transito)


def _informe():
    return SimpleNamespace(traza=[], bloqueos=[], avisos_de_almacenamiento=[],
                           transito_no_aplicado=None)


def _correr(racional, con_transito):
    """El doble de MD: sin transito devuelve `racional`; con el, el otro."""
    def correr(transitar, traza, bloqueos):
        rotulo = "racional" if transitar is None else "transito"
        traza.append(rotulo)
        bloqueos.append(rotulo)
        return racional if transitar is None else con_transito
    return correr


def _regla(racional, con_transito):
    informe = _informe()
    adoptado = servicio._con_la_regla_del_transito(
        informe, _correr(racional, con_transito), transitar=object())
    return informe, adoptado


def test_la_misma_obra_se_queda_con_el_racional():
    """0+200 y 0+320: el transito no cambia el Ø 0.90 (el minimo): manda el
    racional y su V2, y el transito se muestra como no aplicado."""
    racional, con_t = _obra(transito=None), _obra(transito="T0200")
    informe, adoptado = _regla(racional, con_t)
    assert adoptado is racional
    assert informe.transito_no_aplicado == "T0200"
    assert informe.traza == ["racional"] and informe.bloqueos == ["racional"]
    (aviso,) = informe.avisos_de_almacenamiento
    assert "NO aplicado" in aviso and "la misma obra" in aviso
    assert "TPE-01" in aviso


def test_una_obra_menor_aplica_el_transito():
    racional = _obra(etiqueta="1.50 x 1.00", area=1.50, transito=None)
    con_t = _obra(etiqueta="1.20 x 1.00", area=1.20, transito="T")
    informe, adoptado = _regla(racional, con_t)
    assert adoptado is con_t and informe.transito_no_aplicado is None
    assert informe.traza == ["transito"] and informe.bloqueos == ["transito"]
    (aviso,) = informe.avisos_de_almacenamiento
    assert "APLICADO" in aviso and "1.50 x 1.00" in aviso
    assert "1.20 x 1.00" in aviso


def test_una_obra_distinta_pero_mayor_no_aplica_el_transito():
    racional = _obra(etiqueta="Ø 0.90", area=0.636, transito=None)
    con_t = _obra(etiqueta="Ø 1.00", area=0.785, transito="T")
    informe, adoptado = _regla(racional, con_t)
    assert adoptado is racional and informe.transito_no_aplicado == "T"
    assert "que no es menor" in informe.avisos_de_almacenamiento[0]


def test_si_el_racional_no_cierra_y_el_transito_si_se_aplica():
    racional = _obra(aceptado=False, transito=None, motivo="V1")
    con_t = _obra(transito="T")
    informe, adoptado = _regla(racional, con_t)
    assert adoptado is con_t
    aviso = informe.avisos_de_almacenamiento[0]
    assert "no cierra ninguna obra" in aviso and "(V1)" in aviso


def test_si_el_transito_no_cierra_manda_el_racional():
    racional = _obra(transito=None)
    t = _obra(aceptado=False, transito=None, motivo="V2 no cumple")
    informe, adoptado = _regla(racional, t)
    assert adoptado is racional and informe.transito_no_aplicado is None
    aviso = informe.avisos_de_almacenamiento[0]
    assert "no cierra ninguna obra" in aviso and "V2 no cumple" in aviso


def test_si_el_transito_se_detiene_el_aviso_dice_por_que():
    """Auditoria en frio: si el bucle con el transito se detiene (un
    bloqueo, `correr` devuelve None), el aviso no dice «no cierra ninguna
    obra», que seria falso: dice que se detuvo y con que bloqueo, que la
    regla descarta con su corrida."""
    racional = _obra(transito=None)
    informe, adoptado = _regla(racional, None)
    assert adoptado is racional and informe.transito_no_aplicado is None
    aviso = informe.avisos_de_almacenamiento[0]
    assert "no cierra ninguna obra" not in aviso
    assert "se detuvo" in aviso and "(transito)" in aviso
    assert informe.bloqueos == ["racional"]


def test_si_el_racional_se_detiene_y_el_transito_cierra_se_aplica():
    informe = _informe()

    def correr(transitar, traza, bloqueos):
        if transitar is None:
            bloqueos.append("bloqueo del racional")
            return None
        return _obra(transito="T")
    adoptado = servicio._con_la_regla_del_transito(informe, correr,
                                                   transitar=object())
    assert adoptado.transito == "T"
    aviso = informe.avisos_de_almacenamiento[0]
    assert "APLICADO" in aviso and "bloqueo del racional" in aviso


def test_la_memoria_muestra_el_transito_no_aplicado():
    from src.modulos.M11_reporte.bloques_punto import _bloque_hidrologia
    from tests.test_transito_embalse import _caudal
    descartado = SimpleNamespace(seccion="Concreto reforzado Ø 0.90",
                                 Q_adoptado_m3s=0.120, Q_racional_m3s=0.170,
                                 pasos=())
    informe = SimpleNamespace(caudal=_caudal("0+200"),
                              resultado=SimpleNamespace(transito=None),
                              avisos_de_almacenamiento=["el aviso"],
                              transito_no_aplicado=descartado)
    html = _bloque_hidrologia(informe)
    assert "calculado y no" in html and "el aviso" in html
    assert "se dimensiona con el racional" in html
