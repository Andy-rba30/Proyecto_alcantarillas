# -*- coding: utf-8 -*-
"""
--- aud2 B-02 --- La procedencia de un criterio se lee de su ficha y de la
sesion, y nunca afirma un ensayo que no existe.

La segunda auditoria Fable (07/12, B-02) conto 348 «criterio
'phi_relleno_trasdos': ensayo del relleno» en la memoria de una corrida donde
phi valia 34° por sesion, sin procedencia, sobre una ficha [A] con fuente
PENDIENTE y justificacion «Estimado por correlacion». Estas pruebas fijan:

  * `declaracion.origen_del_criterio` dice de donde sale el valor (archivo o
    sesion, con o sin procedencia) y añade «sin ensayo» cuando la ficha
    espera un ensayo y la procedencia no es de modo `de_ensayo`;
  * ningun criterio con fuente PENDIENTE afirma un ensayo en su procedencia;
  * el paso del empuje (9.2.1) imprime esa procedencia y no la frase fija;
  * ningun modulo de calculo vuelve a escribir «ensayo del relleno».
"""

from __future__ import annotations

from pathlib import Path

import pytest

from src import criterios_adoptados as ca
from src import declaracion as dec
from src.modelos import ModoDeResolucion
from tests.test_t7b_cabezal_estabilidad import tanteo  # noqa: F401  (fixture)

RAIZ = Path(__file__).resolve().parents[1]
PHI = "phi_relleno_trasdos"


def _sin_afirmar_ensayo(texto: str) -> bool:
    """True si «ensayo» solo aparece negado («sin ensayo»)."""
    return "ensayo" not in texto.lower().replace("sin ensayo", "")


def test_la_ficha_de_phi_es_un_a_pendiente_que_espera_un_ensayo():
    """El supuesto de la prueba: si la ficha cambia, la prueba se revisa."""
    c = ca.criterio(PHI)
    assert c.etiqueta == "A" and c.valor is None
    assert c.fuente == dec.FUENTE_PENDIENTE
    assert "ensayo" in c.reemplazado_por.lower()


def test_declarado_en_sesion_sin_procedencia_lo_dice_y_no_afirma_ensayo():
    ca.establecer_valor_dinamico(PHI, 34.0)
    dec.olvidar_procedencia(PHI)
    texto = dec.origen_del_criterio(PHI)
    assert texto.startswith("[A] declarado para esta corrida")
    assert "sin procedencia registrada" in texto
    assert texto.endswith("; sin ensayo")
    assert _sin_afirmar_ensayo(texto)


def test_declarado_en_sesion_con_procedencia_la_imprime():
    proc = dec.declarar_valor(
        PHI, 34.0, nota="valor de practica para grava arenosa compactada")
    texto = dec.origen_del_criterio(PHI)
    assert proc.fecha in texto
    assert "valor de practica para grava arenosa compactada" in texto
    assert texto.endswith("; sin ensayo")


def test_una_procedencia_de_ensayo_no_lleva_sin_ensayo():
    """Por la puerta publica de la sesion, con `modo` = de_ensayo."""
    r = dec.restaurar_sesion(
        {"valores": {PHI: 34.0},
         "procedencias": {PHI: {"fecha": "2026-12-07",
                                "nota": "corte directo, informe LAB-01",
                                "modo": ModoDeResolucion.DE_ENSAYO.value}}},
        sustituir=False)
    assert PHI in r.restaurados and not r.rechazados
    texto = dec.origen_del_criterio(PHI)
    assert not texto.endswith("; sin ensayo")
    assert "corte directo, informe LAB-01" in texto


def test_ningun_criterio_con_fuente_pendiente_afirma_un_ensayo():
    """
    Barrido sobre el catalogo entero: un criterio con fuente PENDIENTE,
    declarado en la sesion sin procedencia o leido del archivo, no puede
    decir en su procedencia que sale de un ensayo.
    """
    pendientes = [k for k, c in ca.CRITERIOS.items()
                  if str(c.fuente).strip() == dec.FUENTE_PENDIENTE]
    assert PHI in pendientes
    for clave in pendientes:
        texto = dec.origen_del_criterio(clave)
        assert _sin_afirmar_ensayo(texto), (clave, texto)


def test_ningun_modulo_de_calculo_escribe_ensayo_del_relleno():
    """La frase fija de B-02 no vuelve: el origen sale de la ficha."""
    culpables = [str(p.relative_to(RAIZ))
                 for p in (RAIZ / "src").rglob("*.py")
                 if "ensayo del relleno" in p.read_text(encoding="utf-8")]
    assert culpables == []


@pytest.mark.parametrize("con_procedencia", [False, True])
def test_el_paso_del_empuje_imprime_la_procedencia_de_la_sesion(
        tanteo, con_procedencia):
    """
    El paso 9.2.1 (empuje activo, condicion estatica) lleva en la procedencia
    de phi lo que dice `origen_del_criterio`, no una frase fija. El muro de
    tanteo de T-7b declara phi en la sesion sin procedencia.
    """
    from src.modelos import CondicionAnalisis
    from src.modulos import M9_cabezal as M9

    if con_procedencia:
        dec.declarar_valor(PHI, ca.valor(PHI), nota="adoptado por el "
                           "proyectista para la prueba")
    e = M9.ensamble_estabilidad(tanteo, CondicionAnalisis.ESTATICO)
    empuje = next(p for p in e.pasos if p.codigo.startswith("9.2.1"))
    phi = next(m for m in empuje.sustitucion if m.simbolo == "phi")
    assert phi.procedencia == f"criterio '{PHI}' " + dec.origen_del_criterio(PHI)
    assert "declarado para esta corrida" in phi.procedencia
    assert ("adoptado por el proyectista" in phi.procedencia) is con_procedencia
    assert _sin_afirmar_ensayo(phi.procedencia)
