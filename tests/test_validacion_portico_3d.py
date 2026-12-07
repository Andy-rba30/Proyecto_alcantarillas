"""
tests/test_validacion_portico_3d.py
===================================
La guardia de la validacion del portico 2D de la app contra el modelo 3D de
cascaras de SAP2000 (`docs/validacion_portico_3d.md`), en 1+100 y D1. No
necesita SAP2000: lee el modelo y las lecturas guardadas en
`tests/fixtures/validacion_portico_3d/`.

Lo que se comprueba:
  1. las huellas del 3D llevan la carga de la app: una rueda es medio eje
     con el IM y el m de la app, y con el eje entero sobre la losa el 3D
     pone la misma fuerza que la franja del 2D (P_L l_w w_w);
  2. el reparto de las cargas en las cascaras es exacto: la suma de los
     elementos es la carga del miembro (permanentes) o de la huella (viva);
  3. el modelo que se le dio a SAP2000 SIGUE SIENDO el de la app (huella) y
     las lecturas son de ese modelo, con las dos obras y los dos k;
  4. el modelo 3D reproduce el 2D de la app con las cargas permanentes
     (uniformes a lo largo: en el centro del conducto, deformacion plana),
     M y V con signo (lo que fija el signo de las lecturas) y descontado el
     sesgo de lectura del cortante;
  5. ningun esfuerzo de diseño del 3D pasa lo que la app diseña sin una
     causa declarada (`V3.CAUSAS_3D`, ficha VE-3D-01), y ninguno, con la
     cota de su sesgo, pasa la resistencia de la seccion;
  6. el documento es el que el generador escribe hoy (no se edita a mano).

Las corridas de la app (dos obras, en proceso) tardan del orden de un
minuto: los tests que las piden son `lento`.
"""

from __future__ import annotations

import json

import pytest

from tests.apoyo import sap2000_portico_3d as SAP3D
from tests.apoyo import validacion_portico_3d as V3

lento = pytest.mark.lento

# Una suma de areas recortadas contra el producto de dos lados: solo el
# redondeo del double.
REL_ARITMETICA = 1e-9
# Una suma de cargas que vale cero (un miembro que el caso no carga).
ABS_CERO = 1e-9


def _modelo(obra: str) -> dict:
    return json.loads(V3.ruta_modelo(obra).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def lect():
    return V3.leer_sap3d()


# --- sin corrida de la app ---------------------------------------------------

@pytest.mark.parametrize("obra", list(V3.OBRAS))
def test_una_rueda_es_medio_eje_con_el_im_y_el_m_de_la_app(obra):
    m = _modelo(obra)
    cl = m["carga_viva"]
    for p in m["patrones"]:
        v = next(x for x in cl["vehiculos"] if x["nombre"] == p["vehiculo"])
        m_grupo = m["grupos"][p["grupo"]]["m"]
        esperado = v["eje_kN"] / 2 * (1 + cl["IM_pct"] / 100) * m_grupo
        for (_cx, _cy, largo, ancho, _ang, q) in p["huellas"]:
            assert largo == pytest.approx(cl["l_huella_m"],
                                          rel=REL_ARITMETICA)
            assert ancho == pytest.approx(cl["w_huella_m"],
                                          rel=REL_ARITMETICA)
            assert q * largo * ancho == pytest.approx(esperado,
                                                      rel=REL_ARITMETICA)


@pytest.mark.parametrize("obra", list(V3.OBRAS))
def test_las_ruedas_de_un_area_del_2d_son_la_fuerza_de_su_franja(obra):
    """Un area cargada del 2D (P_L sobre w_w x l_w) es un eje (dos ruedas)
    o, si los ejes interactuan (un solo area, el tandem), el vehiculo
    entero: el 3D pone la misma fuerza en sus huellas, y si el area del 2D
    cabe en la losa, alguna posicion del trafico paralelo al vano la pone
    entera sobre ella."""
    m = _modelo(obra)
    cl = m["carga_viva"]
    L = m["geometria"]["ejes_x_m"][-1]
    recto = V3.ESCUADRA if V3.ESCUADRA in m["grupos"] else V3.CENTRO
    for v in cl["vehiculos"]:
        franja = v["P_L_2D_kPa"] * v["l_w_2D_m"] * v["w_w_2D_m"]
        ruedas = 2 * len(v["desfases_m"]) // len(v["ejes_2D_m"])
        rueda = v["eje_kN"] / 2 * (1 + cl["IM_pct"] / 100) * cl["m"]
        assert ruedas * rueda == pytest.approx(franja, rel=REL_ARITMETICA)
        if v["l_w_2D_m"] > L:
            continue
        enteras = 0
        for p in m["patrones"]:
            if p["grupo"] != recto or p["vehiculo"] != v["nombre"]:
                continue
            total = sum(q * la * an for (_x, _y, la, an, _a, q)
                        in p["huellas"])
            sobre = SAP3D.fuerza_sobre_la_losa(m, p["huellas"])
            assert sobre <= total * (1 + REL_ARITMETICA)
            enteras += sobre == pytest.approx(total, rel=REL_ARITMETICA)
        assert enteras, f"{obra} {v['nombre']}: ninguna posicion entera"


@pytest.mark.parametrize("obra", list(V3.OBRAS))
def test_las_presiones_de_los_elementos_suman_la_fuerza_de_las_huellas(obra):
    m = _modelo(obra)
    xs, ys = m["malla"]["x"], m["malla"]["y"]
    for p in m["patrones"][:: max(1, len(m["patrones"]) // 25)]:
        pres = SAP3D.presiones_de_la_losa(m, p["huellas"])
        suma = sum(q * (xs[i + 1] - xs[i]) * (ys[j + 1] - ys[j])
                   for (i, j), q in pres.items())
        assert suma == pytest.approx(SAP3D.fuerza_sobre_la_losa(
            m, p["huellas"]), rel=REL_ARITMETICA)


@pytest.mark.parametrize("obra", list(V3.OBRAS))
def test_las_cargas_de_miembro_se_reparten_exactas(obra):
    m = _modelo(obra)
    for caso, cargas in m["casos"].items():
        for mi in m["miembros"]:
            est = mi["estaciones"]
            rep = SAP3D.cargas_de_miembro(m, mi, cargas)
            for comp, (ia, ib) in ((0, (3, 4)), (1, (5, 6))):
                suma = sum(q[comp] * (est[i + 1] - est[i])
                           for i, q in rep.items())
                esperado = sum((c[ia] + c[ib]) / 2 * (c[2] - c[1])
                               for c in cargas if c[0] == mi["nombre"])
                assert suma == pytest.approx(esperado, rel=REL_ARITMETICA,
                                             abs=ABS_CERO), (caso, mi["nombre"])


@pytest.mark.parametrize("obra", list(V3.OBRAS))
def test_cada_seccion_de_diseno_es_una_linea_de_la_malla(obra):
    m = _modelo(obra)
    miembros = {mi["nombre"]: mi for mi in m["miembros"]}
    for s in m["secciones"]:
        est = miembros[s["miembro"]]["estaciones"]
        assert min(abs(e - s["coord"]) for e in est) < 1e-9, s["nombre"]


def test_las_lecturas_traen_version_fecha_las_dos_obras_y_los_dos_k(lect):
    assert lect["programa"] == "SAP2000" and lect["version"].startswith("24.2")
    assert lect["fecha"] and lect["elemento"].startswith("Shell-Thick")
    assert set(lect["obras"]) == set(V3.OBRAS)
    for obra in V3.OBRAS:
        o = lect["obras"][obra]
        m = _modelo(obra)
        assert o["modelo_sha1"] == V3.huella(m)
        assert set(o["modelos"]) == {w["clave"] for w in m["winkler"]}
        assert len(o["y"]) == len(m["malla"]["y"])
        for clave, mod in o["modelos"].items():
            assert set(mod["vivas"]) == set(V3.GRUPOS[obra])
            assert set(mod["casos"]) == set(m["casos"])


# --- con la corrida de la app (lento) ---------------------------------------

@pytest.mark.parametrize("obra", list(V3.OBRAS))
def test_el_cortante_de_las_losas_se_lee_con_el_signo_de_la_app(obra, lect):
    crudo = json.loads(V3.LECTURAS.read_text(encoding="utf-8"))
    m = _modelo(obra)
    mod, mod_c = (x["obras"][obra]["modelos"]["k_bajo"] for x in (lect, crudo))
    caso = next(iter(mod["casos"]))
    for s in m["secciones"]:
        signo = V3.SIGNO_V[s["componente_M"]]
        leido, sap = (x["casos"][caso][s["nombre"]]["V"] for x in (mod, mod_c))
        assert all(abs(a - signo * b) < ABS_CERO for a, b in zip(leido, sap))
        e, e_c = (x["vivas"][V3.CENTRO][s["nombre"]] for x in (mod, mod_c))
        esperado = ([-v for v in e_c["V_min"]] if signo < 0
                    else e_c["V_max"])
        assert all(abs(a - b) < ABS_CERO
                   for a, b in zip(e["V_max"], esperado))


@lento
@pytest.mark.parametrize("obra", list(V3.OBRAS))
def test_el_modelo_3d_sigue_siendo_el_de_la_app(obra):
    m = V3.correr_obra(obra).modelo
    assert V3.huella(m) == V3.huella(_modelo(obra)), (
        "la app cambio el modelo 3D: `python -m tests.apoyo."
        "validacion_portico_3d --modelos` y volver a correr SAP2000")


@lento
@pytest.mark.parametrize("obra", list(V3.OBRAS))
def test_el_3d_reproduce_el_2d_con_las_cargas_permanentes(obra, lect):
    c = V3.correr_obra(obra)
    for w in c.modelo["winkler"]:
        for (caso, *_x, rel) in V3.permanentes(c, lect, w["clave"]):
            assert rel <= V3.TOLERANCIA_PERMANENTES, (obra, w["clave"], caso)


@lento
@pytest.mark.parametrize("obra", list(V3.OBRAS))
def test_el_sesgo_de_lectura_es_el_cuarto_de_q_por_delta_en_un_quiebre(obra):
    """El agua interior WA empieza en la cara interior de la pared: en esa
    seccion el sesgo es |q|·Δ/4 con q el arranque y Δ el elemento cargado,
    menos lo que la carga triangular baja hasta el centro del elemento
    (pendiente·Δ²/16)."""
    c = V3.correr_obra(obra)
    sec = next(s for s in c.modelo["secciones"]
               if s["miembro"] == "pared_0" and s["nombre"].endswith("inferior"))
    carga = next(x for x in c.modelo["casos"]["WA"] if x[0] == "pared_0")
    _s, s_l, _antes, despues = V3._lados(c, sec["nombre"])
    assert abs(carga[1] - s_l) < 1e-9
    q0, pendiente = abs(carga[3]), abs(carga[3]) / (carga[2] - carga[1])
    assert V3.sesgo_del_cortante(c, "WA", sec["nombre"]) == pytest.approx(
        q0 * despues / 4 - pendiente * despues ** 2 / 16, rel=REL_ARITMETICA)


@lento
@pytest.mark.parametrize("obra", list(V3.OBRAS))
def test_ningun_esfuerzo_del_3d_pasa_el_de_la_app_sin_su_causa(obra, lect):
    c = V3.correr_obra(obra)
    for f in V3.filas_diseno(c, lect, V3.grupos_reales(obra)):
        if f.juicio == V3.JUICIO_INSEGURO:
            assert f.causa, (obra, f.seccion, f.cara, f.magnitud)


@lento
@pytest.mark.parametrize("obra", list(V3.OBRAS))
def test_ningun_esfuerzo_del_3d_pasa_la_resistencia(obra, lect):
    c = V3.correr_obra(obra)
    for f in V3.filas_diseno(c, lect, V3.grupos_reales(obra)):
        if f.resistencia is not None:
            assert f.pico + f.sesgo <= f.resistencia, (obra, f.seccion,
                                                       f.cara, f.magnitud)


@lento
def test_el_documento_esta_sincronizado():
    actual = V3.DOCUMENTO.read_text(encoding="utf-8")
    assert actual == V3.generar(), (
        "docs/validacion_portico_3d.md no esta sincronizado: "
        "`python -m tests.apoyo.validacion_portico_3d --escribir`")
