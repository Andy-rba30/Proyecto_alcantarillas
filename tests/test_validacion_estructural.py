"""
tests/test_validacion_estructural.py
====================================
La guardia de la validacion estructural externa (`docs/validacion_estructural.md`):
el marco contra SAP2000 y el cabezal contra GEO5, en 1+100 y D1.

Lo que se comprueba:
  1. el documento es el que el generador escribe hoy (no se edita a mano);
  2. el modelo que se le dio a SAP2000 SIGUE SIENDO el de la app: si la app
     cambia las cargas, la geometria o las combinaciones, la huella cambia y
     hay que volver a correr SAP2000 (las lecturas serian de otro modelo);
  3. el modelo igual a la app (con la reaccion lineal) coincide en todos los
     casos, en todos los M_u y, desde el #52 (cortante con signo, VE-EST-01),
     en todas las V_u (es el mismo sistema lineal: una diferencia es un
     defecto);
  4. donde manda la resistencia, el acero de SAP2000 coincide con el de la
     app; y toda fila fuera de la banda lleva su causa;
  5. la plantilla de GEO5 tiene las dos obras y los dos muros, y sin la
     corrida registrada el documento no juzga;
  6. con la corrida de GEO5 registrada: la tension en la base coincide, la B
     de la app cumple en GEO5, ningun FS de la app pasa al de GEO5 (VE-EST-03)
     y toda diferencia lleva su causa.

Las corridas de la app (dos obras, en proceso) tardan del orden de un
minuto: los tests que las piden son `lento`.
"""

from __future__ import annotations

import json

import pytest

from tests.apoyo import sap2000_portico as SAP
from tests.apoyo import validacion_estructural as VE

lento = pytest.mark.lento

# Una division de dos literales: solo el redondeo del double.
REL_ARITMETICA = 1e-12


@pytest.fixture(scope="module")
def sap():
    return VE.leer_sap2000()


# --- sin corrida de la app ---------------------------------------------------

def test_las_bandas_del_juicio_y_su_frontera():
    assert VE.juicio(0.03) == VE.JUICIO_COINCIDE
    assert VE.juicio(-0.0300000000001) == VE.JUICIO_COINCIDE
    assert VE.juicio(0.05) == VE.JUICIO_EXPLICAR
    assert VE.juicio(-0.10) == VE.JUICIO_EXPLICAR
    assert VE.juicio(0.11) == VE.JUICIO_DISCREPANCIA
    assert VE.juicio_mismo_modelo(0.004) == VE.JUICIO_COINCIDE
    assert VE.juicio_mismo_modelo(0.006) == VE.JUICIO_DEFECTO


def test_bajo_el_umbral_se_juzga_la_diferencia_absoluta():
    # 0.2 contra 0.4 kN·m/m es +100 % relativo y nada en absoluto.
    assert VE.diferencia(0.2, 0.4) == pytest.approx(
        0.2 / VE.UMBRAL_ESFUERZO_MINIMO, rel=REL_ARITMETICA)


def test_las_lecturas_de_sap2000_traen_version_fecha_y_las_dos_obras(sap):
    assert sap["programa"] == "SAP2000" and sap["version"].startswith("24.2")
    assert sap["fecha"] and sap["codigo_diseno"] == SAP.CODIGO_DISENO
    assert set(sap["obras"]) == set(VE.OBRAS)
    for obra in VE.OBRAS:
        modelos = sap["obras"][obra]["modelos"]
        assert set(modelos) == {"app"} | {f"winkler_{k / 1000:.0f}"
                                          for k in VE.KS_WINKLER_KN_M3}
        assert modelos["app"]["diseno"], "el acero se diseña en el modelo igual"


def test_el_modelo_escrito_tiene_la_huella_de_las_lecturas(sap):
    """Las lecturas son del modelo que esta en el repositorio."""
    for obra in VE.OBRAS:
        m = json.loads(VE.ruta_modelo(obra).read_text(encoding="utf-8"))
        assert VE.huella(m) == sap["obras"][obra]["modelo_sha1"], (
            f"{obra}: el modelo cambio despues de la corrida de SAP2000; "
            "volver a correr `py -3.14 -m tests.apoyo.sap2000_portico`")


def test_el_signo_de_sap2000_es_el_de_la_app():
    """M3 de SAP2000 tracciona la cara -2; la app, la interior."""
    sup = {"tipo": "losa_superior", "xi": 0, "yi": 1, "xj": 2, "yj": 1}
    inf = {"tipo": "losa_inferior", "xi": 2, "yi": 0, "xj": 0, "yj": 0}
    izq = {"tipo": "pared", "xi": 0, "yi": 0, "xj": 0, "yj": 1}
    der = {"tipo": "pared", "xi": 2, "yi": 1, "xj": 2, "yj": 0}
    assert [SAP.signo_m(x) for x in (sup, inf, izq, der)] == [1, -1, -1, 1]
    assert [SAP._cara_mas2(x) for x in (sup, inf, izq, der)] == [
        "exterior", "interior", "interior", "exterior"]


def test_la_plantilla_de_geo5_tiene_las_obras_y_los_muros():
    plantilla = VE.plantilla_geo5()
    leida = VE.leer_geo5()
    assert set(leida["obras"]) == set(plantilla["obras"])
    for obra in VE.OBRAS:
        assert set(leida["obras"][obra]) == set(VE.MUROS_GEO5)
        for m in VE.MUROS_GEO5:
            faltan = set(plantilla["obras"][obra][m]) - set(leida["obras"][obra][m])
            assert not faltan, f"{obra} {m}: faltan {faltan}"


# --- con las corridas de la app ---------------------------------------------

@lento
def test_el_modelo_de_sap2000_sigue_siendo_el_de_la_app():
    for obra in VE.OBRAS:
        actual = VE._texto_modelo(VE.correr_obra(obra).modelo)
        escrito = VE.ruta_modelo(obra).read_text(encoding="utf-8")
        assert actual == escrito, (
            f"{obra}: el modelo del portico cambio en la app; regenerar con "
            "`python -m tests.apoyo.validacion_estructural --modelos` y volver "
            "a correr SAP2000")


@lento
def test_el_modelo_igual_coincide_en_cada_caso(sap):
    for obra in VE.OBRAS:
        for f in VE.filas_casos(obra, sap):
            assert f["juicio"] == VE.JUICIO_COINCIDE, (obra, f["caso"], f)


@lento
def test_el_modelo_igual_coincide_en_todos_los_momentos_de_diseno(sap):
    for obra in VE.OBRAS:
        for f in VE.filas_diseno(obra, sap):
            if f["magnitud"] == "M_u":
                assert f["juicio_igual"] == VE.JUICIO_COINCIDE, (obra, f)


@lento
def test_el_modelo_igual_coincide_en_todos_los_cortantes_de_diseno(sap):
    """VE-EST-01, cerrada por el #52: la app suma el cortante con signo, como
    SAP2000, y en el modelo igual la V_u coincide (antes la suma de |V| la
    dejaba hasta 46 % por encima en las paredes)."""
    for obra in VE.OBRAS:
        for f in VE.filas_diseno(obra, sap):
            if f["magnitud"] == "V_u":
                assert f["juicio_igual"] == VE.JUICIO_COINCIDE, (obra, f)


@lento
def test_la_app_no_arma_por_debajo_de_sap2000(sap):
    """Cierre definitivo (C5 x #48): la app se juzga contra SAP2000 con los
    mismos patrones de carga viva (los tests de arriba), y la cifra con que
    ARMA -- desde C5, con todo el recorrido del vehiculo -- no queda por
    debajo de la de SAP2000 en ninguna seccion; donde la supera es por esas
    posiciones (la causa lo dice)."""
    for obra in VE.OBRAS:
        for f in VE.filas_diseno(obra, sap):
            assert f["dif_diseno"] <= VE.TOLERANCIA_MISMO_MODELO, (obra, f)
            if not VE.dentro_de(VE.diferencia(f["app"], f["app_igual"]),
                                VE.TOLERANCIA_MISMO_MODELO):
                assert f["app"] > f["app_igual"], (obra, f)
                assert "cierre C5" in f["causa"], (obra, f)


@lento
def test_el_acero_coincide_donde_manda_la_resistencia(sap):
    for obra in VE.OBRAS:
        for f in VE.filas_acero(obra, sap):
            if f["As_res"] >= f["As_min"]:
                assert f["juicio"] == VE.JUICIO_COINCIDE, (obra, f)


@lento
def test_toda_fila_fuera_de_la_banda_lleva_su_causa(sap):
    for obra in VE.OBRAS:
        for f in VE.filas_diseno(obra, sap):
            if (f["juicio_igual"] != VE.JUICIO_COINCIDE
                    or f["juicio_winkler"] != VE.JUICIO_COINCIDE):
                assert f["causa"], (obra, f)
        for f in VE.filas_acero(obra, sap):
            if f["juicio"] != VE.JUICIO_COINCIDE:
                assert f["causa"], (obra, f)


@lento
def test_sin_la_corrida_de_geo5_no_hay_juicio():
    geo5 = VE.plantilla_geo5()
    for obra in VE.OBRAS:
        for f in VE.filas_geo5(obra, geo5):
            assert f["juicio"] == VE.JUICIO_PENDIENTE and f["geo5"] is None


def test_la_corrida_de_geo5_trae_version_fecha_y_sus_archivos():
    geo5 = VE.leer_geo5()
    assert geo5["version"] and geo5["fecha"] and geo5["configuracion"]
    for obra in VE.OBRAS:
        for m in VE.MUROS_GEO5:
            leido = geo5["obras"][obra][m]
            for campo, *_ in VE.CAMPOS_GEO5:
                assert leido[campo] is not None, (obra, m, campo)
            assert (VE.FIXTURES / leido["archivo"]).is_file(), leido["archivo"]


@lento
def test_geo5_y_la_app_dan_la_misma_tension_en_la_base():
    geo5 = VE.leer_geo5()
    for obra in VE.OBRAS:
        for f in VE.filas_geo5(obra, geo5):
            if f["campo"].startswith("Tension"):
                assert f["juicio"] == VE.JUICIO_COINCIDE, (obra, f)


@lento
def test_ningun_fs_de_la_app_es_mayor_que_el_de_geo5():
    """VE-EST-03: la app es mas conservadora; si un dia da MAS que GEO5,
    con o sin la sobrecarga sobre el talon, algo cambio y hay que mirarlo."""
    geo5 = VE.leer_geo5()
    for obra in VE.OBRAS:
        datos = VE.correr_obra(obra).cabezal
        for m in VE.MUROS_GEO5:
            leido = geo5["obras"][obra][m]
            sin = leido["sin_sobrecarga_sobre_el_talon"]
            for campo, cod in (("FS_vuelco", "E2_ASD"),
                               ("FS_deslizamiento", "E3_ASD")):
                app = datos[m][cod][0]
                assert app <= sin[campo] <= leido[campo], (obra, m, campo)


@lento
def test_la_b_de_la_app_cumple_en_geo5_y_toda_diferencia_lleva_causa():
    geo5 = VE.leer_geo5()
    for obra in VE.OBRAS:
        for f in VE.filas_geo5(obra, geo5):
            if f["campo"].startswith("B minima"):
                assert f["geo5"] <= f["app"], (obra, f)
            if f["juicio"] != VE.JUICIO_COINCIDE:
                assert f["causa"], (obra, f)


@lento
def test_el_documento_esta_sincronizado():
    actual = VE.DOCUMENTO.read_text(encoding="utf-8")
    assert actual == VE.generar(), (
        "docs/validacion_estructural.md esta desincronizado; regeneralo con "
        "`python -m tests.apoyo.validacion_estructural --escribir`")
