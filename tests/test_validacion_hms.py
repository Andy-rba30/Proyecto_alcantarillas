"""
tests/test_validacion_hms.py
============================
La validacion de la hidrologia de la app contra HEC-HMS 4.12
(`docs/validacion_hms.md`, generado por `tests/apoyo/validacion_hms.py`).

Lo que se fija aqui:

* que el documento esta sincronizado con el codigo del commit;
* que las LECTURAS de `tests/fixtures/corrida_hms.py` son las que HMS
  escribio en sus XML de resultados (no se editan a mano);
* que el proyecto de HMS guardado se armo con las cifras de la app de ESTE
  commit (area, CN, C y retardo = 0.6 Tc): si la app cambia el Tc o el C de
  una cuenca, este test pide correr HMS otra vez en vez de comparar contra
  una corrida de otra app;
* que HMS hizo lo que se le pidio: la lluvia es la P24 de la app, el exceso
  de la corrida CN es la ecuacion del SCS y el de la corrida C es C x P;
* la regla de juicio y que toda fila que no coincide lleva su causa.

NO SE ESCRIBIO EN ROJO PRIMERO, y se dice: es un documento de validacion
nuevo sobre cifras que ya existian; ningun numero del motor se toca.
"""

from __future__ import annotations

import re

import pytest

from tests.apoyo import validacion_hms as VH
from tests.fixtures import corrida_hms as H
from tests.fixtures.hms import construir_proyecto as CP
from tests.fixtures.hms import leer_resultados as LR

# El XML de HMS imprime siete decimales; el retardo del .basin, cuatro.
ABS_RETARDO_MIN = 1e-4
# El area del .basin va con seis decimales, como la del CSV.
ABS_AREA_KM2 = 1e-6
# El CN del .basin va con un decimal, como el del CSV.
ABS_CN = 0.05
# El C del .basin es el porcentaje impermeable con cuatro decimales.
ABS_C = 1e-6
# HMS imprime la lluvia y el exceso con siete decimales y acumula en
# precision simple: medio milesimo de mm.
ABS_LAMINA_MM = 5e-4
# La misma cuenta hecha dos veces en doble precision.
REL_MISMA_CUENTA = 1e-12
# Dos picos que HMS imprime con siete decimales.
REL_SIETE_DECIMALES = 1e-6
# La lluvia: la P24 que HMS aplico frente a la de la app.
ABS_P24_MM = 1e-3


@pytest.fixture(scope="module")
def filas():
    return VH.filas_cuencas()


def test_el_documento_esta_sincronizado():
    assert VH.DOCUMENTO.read_text(encoding="utf-8") == VH.generar(), (
        "docs/validacion_hms.md no esta sincronizado: "
        "py -3.13 -m tests.apoyo.validacion_hms --escribir")


def test_las_lecturas_son_las_de_los_xml_de_hms():
    assert LR.texto_del_fixture() == \
        (LR.FIXTURE.read_text(encoding="utf-8")), (
        "tests/fixtures/corrida_hms.py no dice lo que dicen los XML de HMS: "
        "py -3.13 -m tests.fixtures.hms.leer_resultados --escribir")
    assert set(H.CUENCAS_CN) == set(H.CUENCAS_C) == set(VH.app())
    assert len(H.CUENCAS_CN) == 21


def _bloques_basin(nombre: str) -> dict:
    texto = (CP.PROYECTO / f"{nombre}.basin").read_text(encoding="utf-8")
    bloques = {}
    for m in re.finditer(r"^Subbasin: (.+?)\n(.*?)^End:", texto,
                         re.S | re.M):
        bloques[m.group(1).strip()] = dict(
            re.findall(r"^\s+([^:\n]+): (.*)$", m.group(2), re.M))
    return bloques


@pytest.mark.parametrize("basin", ["Cuencas_CN", "Cuencas_C",
                                   "Embalses_CN", "Embalses_C"])
def test_el_proyecto_de_hms_es_el_de_la_app_de_este_commit(basin):
    app = VH.app()
    bloques = _bloques_basin(basin)
    assert bloques, basin
    for id_, b in bloques.items():
        a = app[id_]
        assert float(b["Area"]) == pytest.approx(a["area_km2"],
                                                 abs=ABS_AREA_KM2)
        assert float(b["Lag"]) == pytest.approx(
            CP.RETARDO_SOBRE_TC * a["tc_min"], abs=ABS_RETARDO_MIN), (
            f"{id_}: el retardo de HMS no es 0.6 Tc de la app; corre HMS "
            "otra vez (tests/fixtures/hms/LEEME.md)")
        if basin.endswith("_CN"):
            assert b["LossRate"] == "SCS"
            assert float(b["Curve Number"]) == pytest.approx(
                a["CN"], abs=ABS_CN)
        else:
            assert b["LossRate"] == "Initial+Constant"
            assert float(b["Percent Impervious Area"]) / 100 == \
                pytest.approx(a["C"], abs=ABS_C)


def test_hms_aplico_la_lluvia_de_la_app(filas):
    for f in filas:
        assert f["lluvia"] == pytest.approx(f["P24_mm"], abs=ABS_P24_MM)
    bloques = CP.yetograma_bloques_alternos(filas[0]["P24_mm"])
    assert sum(bloques) == pytest.approx(filas[0]["P24_mm"], rel=REL_MISMA_CUENTA)
    # el bloque mayor es la lluvia del primer minuto de Dick y Peschke
    assert max(bloques) == pytest.approx(
        CP.lluvia_dick_peschke_mm(filas[0]["P24_mm"], CP.DT_MIN), rel=REL_MISMA_CUENTA)
    assert bloques.index(max(bloques)) == VH.MINUTO_DEL_BLOQUE_MAYOR


def test_el_exceso_de_hms_es_el_de_cada_perdida(filas):
    for f in filas:
        assert f["exceso_cn"] == pytest.approx(
            VH.exceso_scs_mm(f["lluvia"], f["CN"]), abs=ABS_LAMINA_MM), \
            f["id"]
        assert f["exceso_c"] == pytest.approx(
            f["C"] * f["lluvia"], abs=ABS_LAMINA_MM), f["id"]


def test_regla_de_juicio():
    assert VH.juicio_hms(1.0, 1.10) == VH.JUICIO_COINCIDE
    assert VH.juicio_hms(1.0, 0.90) == VH.JUICIO_COINCIDE
    assert VH.juicio_hms(1.0, 1.11) == VH.JUICIO_EXPLICAR
    assert VH.juicio_hms(1.0, 0.75) == VH.JUICIO_EXPLICAR
    assert VH.juicio_hms(1.0, 1.26) == VH.JUICIO_DISCREPANCIA
    assert VH.TOLERANCIA_HMS_COINCIDE < VH.TOLERANCIA_HMS_EXPLICAR


def test_toda_fila_que_no_coincide_lleva_su_causa(filas):
    for f in filas:
        if f["juicio_c"] != VH.JUICIO_COINCIDE:
            causa = VH.causa_transformacion(f)
            assert causa and causa != VH.SIN_CAUSA, f["id"]
        if f["juicio_cn"] != VH.JUICIO_COINCIDE:
            assert VH.SIN_CAUSA not in VH.causa_perdida(f), f["id"]
    assert VH.SIN_CAUSA not in VH.generar()


def test_los_dos_factores_explican_la_diferencia_entera(filas):
    for f in filas:
        assert f["f_perdida"] * f["f_transformacion"] == pytest.approx(
            f["Q_cn"] / f["Q_m3s"], rel=REL_MISMA_CUENTA)


def test_la_transformacion_coincide_donde_el_tc_pasa_de_la_duracion_minima(
        filas):
    """
    Con la misma perdida, el racional y el hidrograma unitario del SCS dan
    el mismo pico (dentro del 10 %) en toda cuenca cuyo Tc no es menor que
    la duracion minima de la lluvia de la app.
    """
    for f in filas:
        if f["tc_min"] >= f["duracion_min"] - 1e-9:
            assert f["juicio_c"] == VH.JUICIO_COINCIDE, f["id"]


def test_el_embalse_recibe_el_pico_de_su_subcuenca():
    for corrida, cuencas in ((H.EMBALSES_CN, H.CUENCAS_CN),
                             (H.EMBALSES_C, H.CUENCAS_C)):
        embalses = {k: v for k, v in corrida.items()
                    if k.startswith("Embalse ")}
        assert len(embalses) == len(CP.obras_con_embalse()) == 18
        for nombre, e in embalses.items():
            id_ = nombre[len("Embalse "):]
            assert e["Q_entrada_m3s"] == pytest.approx(
                cuencas[id_]["Q_pico_m3s"], rel=REL_SIETE_DECIMALES), id_
            assert 0 <= e["Q_salida_m3s"] <= e["Q_entrada_m3s"], id_


def test_la_curva_cota_volumen_es_monotona_y_la_de_hms_creciente():
    for id_, curva in CP.leer_curvas().items():
        cotas = [z for z, _ in curva]
        volumenes = [v for _, v in curva]
        assert cotas == sorted(cotas), id_
        assert all(b >= a for a, b in zip(volumenes, volumenes[1:])), id_
        tabla = CP.tabla_hms(curva)
        assert all(b[1] > a[1] for a, b in zip(tabla, tabla[1:])), id_
        assert tabla[0][0] < curva[0][0], id_


def test_la_reduccion_por_almacenamiento_es_la_del_documento():
    red = VH.reduccion_por_almacenamiento()
    texto = VH.generar()
    for id_, r in red.items():
        assert 0 <= r["CN"] <= 1 and 0 <= r["C"] <= 1, id_
        assert f"| {id_} |" in texto


def test_hms_corrio_sin_errores_y_sin_otros_avisos():
    avisos = VH.avisos_de_hms()
    assert avisos["errores"] == 0
    assert avisos["otros"] == []
    # El 41784 es exactamente el de las cuencas cuyo retardo es menor que
    # el intervalo de 1 min entre 0.29 (lo que HMS pide).
    cortas = {f["id"] for f in VH.filas_cuencas()
              if 0.29 * f["retardo_min"] < CP.DT_MIN}
    assert set(avisos["41784"]) == cortas
