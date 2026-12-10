# -*- coding: utf-8 -*-
"""
--- aud2 M-02 --- El alcance declarado dice lo que el programa hace y lo que no.

La segunda auditoria Fable (07/12, M-02) leyo en la salida que el portico del
marco «no se itera» y que la distribucion, las vigas de borde y el agua
exterior «quedan para quien lo arme», cuando el codigo buscaba el canto,
diseñaba la distribucion y metia el agua exterior; M12 avisaba que el armado
del marco estaba «fuera del alcance declarado» mientras metraba su acero. Y en
sentido contrario el alcance callaba lo que no se hace: los asentamientos y la
portante bajo el conducto (AASHTO LRFD 12.6.2.2 y 12.6.3.1).

La prueba de sincronia contrasta los PASOS que el portico emite con el texto:
  * cada codigo de paso del portico (`M8.CODIGO_PASO_PORTICO_*`) tiene su
    frase, y la frase esta en la parte «SE CALCULA» del alcance
    ('armado_seccion_marco') y de `M8.DIFERIDO_PORTICO`, nunca en «SIGUE
    FUERA»; un codigo nuevo sin frase pone la prueba en rojo;
  * en una corrida real con un marco, cada paso del portico es de un codigo
    conocido (o una fila A1 a A6), y su frase esta dicha;
  * lo que el alcance da por NO evaluado no tiene paso que lo cite
    (12.6.2.2 y 12.6.3.1, los asentamientos y la portante bajo el conducto;
    5.10.8, el desarrollo y los empalmes);
  * el aviso de M12 sobre el «alcance declarado» del marco ya no sale.
"""

from __future__ import annotations

import re

from src import servicio
from src.modelos import ALCANCE_DECLARADO
from src.modulos import M8_estructural as M8
from src.modulos.M11_reporte import pasos_del_informe
from tests.test_cierre_expediente import informe  # noqa: F401  (fixture)

SE_CALCULA = "SE CALCULA"
SIGUE_FUERA = "SIGUE FUERA"

# La frase con que el alcance dice cada paso del portico.
FRASE_DEL_PASO = {
    M8.CODIGO_PASO_PORTICO_CARGAS: "rigidez directa",
    M8.CODIGO_PASO_PORTICO_CARGAS_MAX: "rigidez directa",
    M8.CODIGO_PASO_PORTICO_COMBINACIONES: "rigidez directa",
    M8.CODIGO_PASO_PORTICO_ANALISIS: "rigidez directa",
    M8.CODIGO_PASO_PORTICO_SUELO: "rigidez directa",
    M8.CODIGO_PASO_PORTICO_MINIMOS: "minimo de 5.10.6",
    M8.CODIGO_PASO_PORTICO_LONGITUDINAL: "acero longitudinal",
    M8.CODIGO_PASO_PORTICO_DISTRIBUCION: "refuerzo de distribucion",
    M8.CODIGO_PASO_PORTICO_CANTO: "menor canto uniforme",
    M8.CODIGO_PASO_PORTICO_CARTELA: "cartela",
}
# Lo que el portico calcula sin paso propio: el agua exterior entra como caso
# de carga (`M8.CASO_WA_EXT`) y las filas A1 a A6 son verificaciones.
FRASE_DE_LAS_FILAS = "A1 a A6"
FRASE_DEL_AGUA_EXTERIOR = "agua exterior"
_RE_FILA = re.compile(r"^A[1-6]\.")
# --- integracion de aud2 (M-03 sobre M-02) --- Las filas de la reserva de la
# losa superior frente al 3D (`M8.FILA_RESERVA_FLEXION` y
# `M8.FILA_RESERVA_CORTANTE`) son verificaciones del portico con su propia
# frase en lo que SE CALCULA.
FRASE_DE_LA_RESERVA_3D = (f"{M8.FILA_RESERVA_FLEXION} y "
                          f"{M8.FILA_RESERVA_CORTANTE}")
_RE_FILA_3D = re.compile(
    rf"^(?:{re.escape(M8.FILA_RESERVA_FLEXION)}|"
    rf"{re.escape(M8.FILA_RESERVA_CORTANTE)})\.")

# Lo que el alcance da por NO evaluado, con las citas que un paso que lo
# evaluara tendria que llevar.
_RE_ASENTAMIENTO = re.compile(r"\.12\.6\.2\.2|\.12\.6\.3\.1")
_RE_DESARROLLO = re.compile(r"\.5\.10\.8")


def _alcance(clave: str) -> str:
    return next(a.texto for a in ALCANCE_DECLARADO if a.clave == clave)


def _partes(texto: str):
    assert texto.count(SE_CALCULA) == 1 and texto.count(SIGUE_FUERA) == 1
    calcula, fuera = texto.split(SIGUE_FUERA)
    assert SE_CALCULA in calcula
    return calcula, fuera


def _textos_del_portico():
    return (_partes(_alcance("armado_seccion_marco")),
            _partes(M8.DIFERIDO_PORTICO))


def test_cada_codigo_de_paso_del_portico_tiene_su_frase():
    codigos = {v for k, v in vars(M8).items()
               if k.startswith("CODIGO_PASO_PORTICO") and isinstance(v, str)}
    assert codigos == set(FRASE_DEL_PASO), (
        "un codigo de paso del portico sin frase en el alcance (o una frase "
        "de un codigo que ya no existe): " + repr(codigos ^ set(FRASE_DEL_PASO)))


def test_lo_que_el_portico_calcula_esta_en_se_calcula_y_no_en_sigue_fuera():
    frases = set(FRASE_DEL_PASO.values()) | {FRASE_DEL_AGUA_EXTERIOR}
    calcula_alcance, fuera_alcance = _partes(_alcance("armado_seccion_marco"))
    assert FRASE_DE_LAS_FILAS in calcula_alcance
    for calcula, fuera in _textos_del_portico():
        assert FRASE_DE_LA_RESERVA_3D in calcula
        assert FRASE_DE_LA_RESERVA_3D not in fuera
        for frase in frases - {"rigidez directa", "menor canto uniforme",
                               "cartela"}:
            assert frase in calcula, frase
            assert frase not in fuera, frase
    for frase in ("rigidez directa", "menor canto uniforme", "cartela"):
        assert frase in calcula_alcance, frase
        assert frase not in fuera_alcance, frase
    # Lo que de verdad sigue fuera esta dicho en las dos.
    for _calcula, fuera in _textos_del_portico():
        for frase in ("cantos separados", "desarrollo y los empalmes",
                      "vigas de borde", "5.12.7.3-1"):
            assert frase in fuera, frase
    # Las frases viejas no vuelven.
    for texto in (_alcance("armado_seccion_marco"), M8.DIFERIDO_PORTICO):
        assert "no se itera" not in texto
        assert "quien lo arme" not in texto


def test_las_vigas_de_borde_disenadas_salen_de_sigue_fuera():
    """Con la losa portante, M8b las diseña y el servicio cambia la entrada
    (4) de lo que sigue fuera por una frase de lo que se hizo."""
    assert M8.DIFERIDO_VIGAS_DE_BORDE in M8.DIFERIDO_PORTICO
    con_m8b = M8.DIFERIDO_PORTICO.replace(
        M8.DIFERIDO_VIGAS_DE_BORDE, M8.DIFERIDO_VIGAS_DE_BORDE_DISENADAS)
    assert "(4)" not in con_m8b
    assert con_m8b.endswith(M8.DIFERIDO_VIGAS_DE_BORDE_DISENADAS)
    assert "las diseña M8b" in con_m8b


def test_los_pasos_del_portico_de_una_corrida_estan_dichos(informe):
    marcos = [p for p in informe.puntos
              if getattr(p.estructural, "portico", None) is not None]
    assert marcos, "la corrida de prueba no armo ningun portico"
    calcula, _fuera = _partes(_alcance("armado_seccion_marco"))
    for p in marcos:
        portico = p.estructural.portico
        for paso in portico.pasos:
            if _RE_FILA.match(paso.codigo):
                assert FRASE_DE_LAS_FILAS in calcula
                continue
            if _RE_FILA_3D.match(paso.codigo):
                assert FRASE_DE_LA_RESERVA_3D in calcula
                continue
            assert paso.codigo in FRASE_DEL_PASO, (
                f"{p.punto.id}: el portico emite «{paso.codigo}» y el "
                "alcance declarado no lo dice")
            assert FRASE_DEL_PASO[paso.codigo] in calcula
        if M8.CASO_WA_EXT in {c for c, _ in portico.casos}:
            assert FRASE_DEL_AGUA_EXTERIOR in calcula
        assert portico.diferido == (M8.DIFERIDO_PORTICO,)


def test_lo_que_no_se_evalua_no_tiene_paso_que_lo_cite(informe):
    pasos = list(pasos_del_informe(informe))
    for p in informe.puntos:
        portico = getattr(p.estructural, "portico", None)
        if portico is not None:
            pasos.extend(portico.pasos)
    assert pasos
    for paso in pasos:
        citas = " ".join(tuple(paso.citas_textuales)
                         + (paso.formula_cita_id or "",))
        assert not _RE_ASENTAMIENTO.search(citas), (
            f"«{paso.codigo}» cita 12.6.2.2 o 12.6.3.1: si el programa ya "
            "evalua asentamientos o portante bajo el conducto, el alcance "
            "'asentamientos_y_portante_bajo_el_conducto' miente")
        assert not _RE_DESARROLLO.search(citas), (
            f"«{paso.codigo}» cita 5.10.8: si el programa ya desarrolla y "
            "empalma barras, el alcance del portico miente")


def test_el_alcance_de_los_asentamientos_esta_y_dice_que_no_se_evaluan():
    texto = _alcance("asentamientos_y_portante_bajo_el_conducto")
    assert "12.6.2.2" in texto and "12.6.3.1" in texto
    assert "NO SE EVALUAN" in texto
    assert "estudio de mecanica de suelos" in texto


def test_m12_ya_no_dice_que_el_marco_esta_fuera_del_alcance(informe):
    for p in informe.puntos:
        if p.metrado is None:
            continue
        for aviso in p.metrado.avisos:
            assert "fuera del alcance declarado" not in aviso, aviso
    assert "fuera del alcance" not in servicio.AVISO_ACERO_DEL_MARCO
