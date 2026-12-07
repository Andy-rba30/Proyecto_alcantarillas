"""
tests/test_censo_fundamentos_sin_puerta.py
==========================================
Segunda auditoria Fable, hallazgo M-10 (decision f)): la cara RAPIDA del
censo de fundamentos sin puerta.

El censo (`SIN_EJERCITAR` y su trinquete `MAX_SIN_EJERCITAR`, en
`tests/test_ve7_lote_c_cuarta_corrida.py`) corre las siete corridas de
referencia y por eso es `lento`. Las integraciones de #59, #60 y #61 se
sellaron con la suite rapida (`-m "not lento"`), y trece fundamentos (el
canal excavado, la losa portante y las cartelas) entraron sin censarse: lo
destapo la suite completa de la integracion final. Esta guardia NO corre la
app: lee el indice GENERADO (`docs/indice_formulas.md`, el que el integrador
regenera al sellar) y el registro (`src/normativa/registro.py::construir()`),
y falla si un fundamento del registro

  - no esta repartido en el indice (ni en el §2 con paso, ni en el §4.1
    por otra puerta, ni en el §4.2 sin ninguna): entro sin regenerar el
    indice, de modo que nadie midio si alguna corrida lo emite; o
  - esta en el §4.2 (sin ninguna puerta en las corridas) y no en el censo.

Y falla tambien si el censo nombra uno que el indice ya no tiene en el §4.2,
o si pasa del trinquete. El indice se lee por columnas y no con el patron de
`indice_formulas.PATRON_ID_DE_FUNDAMENTO`: la columna «Código» del §2 lleva
codigos de paso con la misma forma (`F8.AREA`), y el patron no reconoce los
ids con letra tras el numero de fase (`F7K.TIRANTES`).
"""

from __future__ import annotations

import re
from typing import Dict, List, Set

import pytest

from src import indice_formulas as ind
from src.normativa import registro as _registro
from tests.test_ve7_lote_c_cuarta_corrida import (MAX_SIN_EJERCITAR,
                                                  SIN_EJERCITAR)

# Los rotulos de las secciones del indice (`ind.indice_de_formulas`) y la
# columna del fundamento en cada cuadro.
SECCION_INDICE = "## 2. Índice"
SECCION_HUECOS = "## 3. "
SECCION_SIN_PASO_PROPIO = "### 4.1 "
SECCION_SIN_PUERTA = "### 4.2 "
COLUMNA_FUNDAMENTO_INDICE = 4
COLUMNA_FUNDAMENTO_CUARTA = 0
_RESUMEN = re.compile(
    r"de (?P<total>\d+) fundamentos: con paso \*\*(?P<paso>\d+)\*\*, por "
    r"elección \*\*(?P<eleccion>\d+)\*\*, por el bloque fijo de umbrales "
    r"\*\*(?P<bloque>\d+)\*\*, sin ninguna puerta \*\*(?P<sin>\d+)\*\*")
_REGENERAR = ("regenerar el indice (python -m src.indice_formulas --escribir "
              "--suite \"<par de la suite>\") y censar en SIN_EJERCITAR, con "
              "su razon medida, lo que quede sin puerta")


def _tramo(texto: str, desde: str, hasta: str) -> List[str]:
    """Las lineas del documento entre el rotulo `desde` y el `hasta`."""
    lineas = texto.split("\n")
    i = next(k for k, l in enumerate(lineas) if l.startswith(desde))
    j = next((k for k, l in enumerate(lineas[i + 1:], i + 1)
              if l.startswith(hasta)), len(lineas))
    return lineas[i + 1:j]


def _celdas(fila: str) -> List[str]:
    """
    Las celdas de una fila de cuadro Markdown, partiendo por los `|` que no
    van escapados: `indice_formulas._celda` escapa `\\` y `|` del texto con
    una barra invertida, y la barra escapa el caracter que la sigue.
    """
    celdas: List[str] = []
    actual: List[str] = []
    k = 0
    while k < len(fila):
        if fila[k] == "\\" and k + 1 < len(fila):
            actual.append(fila[k:k + 2])
            k += 2
            continue
        if fila[k] == "|":
            celdas.append("".join(actual))
            actual = []
        else:
            actual.append(fila[k])
        k += 1
    celdas.append("".join(actual))
    return [c.strip() for c in celdas[1:-1]]


def _ids_del_cuadro(lineas: List[str], columna: int) -> List[str]:
    """
    El fundamento de cada fila de datos del cuadro Markdown de `lineas`,
    sin la cabecera ni el separador.
    """
    filas = [l for l in lineas if l.startswith("|")][2:]
    salida = []
    for fila in filas:
        celdas = _celdas(fila)
        m = re.match(r"`([^`]+)`", celdas[columna])
        assert m, f"fila del indice sin fundamento en su columna: {fila[:120]}"
        salida.append(m.group(1))
    return salida


def reparto_del_indice(texto: str) -> Dict[str, Set[str]]:
    """
    {"con_paso", "sin_paso_propio", "sin_puerta"}: los fundamentos que el
    indice generado pone en el §2, el §4.1 y el §4.2.
    """
    return {
        "con_paso": set(_ids_del_cuadro(
            _tramo(texto, SECCION_INDICE, SECCION_HUECOS),
            COLUMNA_FUNDAMENTO_INDICE)),
        "sin_paso_propio": set(_ids_del_cuadro(
            _tramo(texto, SECCION_SIN_PASO_PROPIO, SECCION_SIN_PUERTA),
            COLUMNA_FUNDAMENTO_CUARTA)),
        "sin_puerta": set(_ids_del_cuadro(
            _tramo(texto, SECCION_SIN_PUERTA, "## "),
            COLUMNA_FUNDAMENTO_CUARTA)),
    }


def sin_repartir(texto: str, registro_ids: Set[str]) -> Set[str]:
    """Los fundamentos del registro que el indice no pone en ningun cuadro."""
    return registro_ids - set().union(*reparto_del_indice(texto).values())


def sin_censar(texto: str) -> Set[str]:
    """Los del §4.2 del indice que el censo `SIN_EJERCITAR` no nombra."""
    return reparto_del_indice(texto)["sin_puerta"] - set(SIN_EJERCITAR)


@pytest.fixture(scope="module")
def texto() -> str:
    assert ind.INDICE_FORMULAS.exists(), "falta docs/indice_formulas.md"
    return ind.INDICE_FORMULAS.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def registro_ids() -> Set[str]:
    return {f.id for f in _registro.construir().fundamentos}


def test_el_indice_reparte_todo_el_registro_y_nada_mas(texto, registro_ids):
    reparto = reparto_del_indice(texto)
    faltan = sin_repartir(texto, registro_ids)
    assert not faltan, (
        f"fundamentos del registro que docs/indice_formulas.md no reparte "
        f"(entraron sin regenerarlo, y nadie midio si alguna corrida de "
        f"referencia los emite): {sorted(faltan)}; {_REGENERAR}")
    sobran = set().union(*reparto.values()) - registro_ids
    assert not sobran, (f"el indice nombra fundamentos que el registro ya no "
                        f"tiene: {sorted(sobran)}; {_REGENERAR}")
    a, b, c = reparto["con_paso"], reparto["sin_paso_propio"], \
        reparto["sin_puerta"]
    assert not (a & b or a & c or b & c), "los cuadros del indice se solapan"
    # El resumen del §1 cuenta lo mismo que los cuadros.
    m = _RESUMEN.search(texto)
    assert m, "el indice no lleva la linea de resumen del §1"
    assert int(m["total"]) == len(registro_ids)
    assert int(m["paso"]) == len(a)
    assert int(m["eleccion"]) + int(m["bloque"]) == len(b)
    assert int(m["sin"]) == len(c)


def test_lo_que_el_indice_deja_sin_puerta_es_lo_censado(texto):
    nuevos = sin_censar(texto)
    assert not nuevos, (
        f"fundamentos SIN NINGUNA PUERTA en las corridas de referencia (§4.2 "
        f"del indice) que el censo SIN_EJERCITAR de "
        f"tests/test_ve7_lote_c_cuarta_corrida.py no nombra: {sorted(nuevos)}."
        f" Darles una corrida de referencia que los emita o censarlos con su "
        f"razon medida y el test que los mide")
    viejos = set(SIN_EJERCITAR) - reparto_del_indice(texto)["sin_puerta"]
    assert not viejos, (f"el censo nombra fundamentos que el indice ya no "
                        f"deja sin puerta: {sorted(viejos)}; sacarlos del "
                        f"censo y bajar MAX_SIN_EJERCITAR")
    assert len(SIN_EJERCITAR) <= MAX_SIN_EJERCITAR


def test_la_guardia_muerde(texto, registro_ids):
    """
    Los dos caminos por los que entraron los trece de la integracion final,
    sobre una copia del indice: un fundamento que el indice no reparte (el
    documento sin regenerar) y uno que el §4.2 deja sin puerta sin estar en
    el censo (el documento regenerado con la suite rapida).
    """
    reparto = reparto_del_indice(texto)
    assert reparto["con_paso"] and reparto["sin_paso_propio"]
    # 1. Sin regenerar: se quita una fila del §2 de un fundamento que solo
    #    esta en esa fila.
    victima = sorted(reparto["con_paso"])[0]
    lineas = texto.split("\n")
    i = lineas.index(SECCION_INDICE)
    sin_la_fila = "\n".join(
        l for k, l in enumerate(lineas)
        if not (k > i and l.startswith("|")
                and f"| `{victima}` (" in l))
    assert (sin_repartir(sin_la_fila, registro_ids)
            - sin_repartir(texto, registro_ids)) == {victima}
    # 2. Regenerado sin censar: una fila mas en el §4.2.
    j = next(k for k, l in enumerate(lineas)
             if l.startswith(SECCION_SIN_PUERTA))
    cabecera = next(k for k in range(j, len(lineas))
                    if lineas[k].startswith("|---"))
    con_uno_mas = "\n".join(
        lineas[:cabecera + 1]
        + [f"| `{victima}` | Fase | Paso | `modulo` |"]
        + lineas[cabecera + 1:])
    assert sin_censar(con_uno_mas) - sin_censar(texto) == {victima}
