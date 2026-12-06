"""
tests/test_winkler_portico.py
=============================
Paso 5: el portico del marco sobre resortes de Winkler (`M8.ApoyoWinkler`).

Hasta el paso 4 la reaccion del suelo bajo la losa inferior era una carga
LINEAL que equilibraba fuerza y momento (`M8._reaccion_del_suelo`). Desde el
paso 5 el portico se puede apoyar en resortes, con el k de la Figura 14.1 del
Manual de Suelos, y el criterio 'reaccion_suelo_portico' [A] decide con que
apoyos se arma: «rigida», «envolvente» (el valor de archivo) o «winkler».

Oraculos:

  1. SAP2000 24.2.0, el portico de 1+100 y de D1 sobre resortes con k = 10,
     30 y 100 MN/m3 (validacion estructural externa, PR #48; extracto en
     `tests/fixtures/validacion_estructural/winkler_sap2000.json`): los
     esfuerzos sin factorar de cada caso y los de cada combinacion de
     Resistencia I y Servicio I con la envolvente de la carga viva.
     SAP2000 extrajo el cortante de UN lado de cada nudo con resorte, y el
     contraste lo lee igual (`resolver(un_lado=True)`).
  2. El limite k -> 0: sin deformacion por cortante, los resortes reparten
     la reaccion como un cuerpo rigido, que es la reaccion lineal.
  3. El cortante del nudo con resorte, promedio de los dos lados: converge
     con la separacion de los resortes y es simetrico donde la carga lo es.
  4. El equilibrio: los resortes devuelven las cargas verticales del caso,
     tambien con la subpresion.
  5. La lectura de la Figura 14.1, en sus marcas y entre ellas.
  6. El diseño: la envolvente no baja ningun armado de la reaccion lineal.

TOLERANCIAS, con nombre:
  ESCALA_SAP2000  la diferencia con SAP2000, como fraccion de la escala del
                  caso o de la combinacion (el mayor |M| o |V| de sus doce
                  secciones): el criterio de la ficha es 0.5 % (el del #52);
                  medido, 2.8e-5 en los casos y 1e-6 en las combinaciones.
                  Con escala y no relativa a cada valor porque hay secciones
                  con esfuerzo nulo por simetria (el V del centro de la losa
                  superior).
  ESCALA_K_NULO   el limite k -> 0 con resortes cada 0.01 m: los resortes
                  son puntuales y la reaccion lineal es repartida; la
                  diferencia baja con la separacion (medido 2.1e-3 de la
                  escala del caso del agua interior de 1+100, el mas chico).
  ESCALA_MONOTONIA  el escalon que se admite en contra del sentido de una
                  serie monotona: el redondeo de la LU (~1e-11 de la escala).
  ESCALA_PROMEDIO el cortante promediado con resortes cada 0.10 m contra el
                  de resortes cada 0.005 m (medido 1e-4 de la escala).
  ESCALA_GAS_INFINITO  la matriz de Timoshenko con GAs = 1e12 EA contra la
                  de Euler-Bernoulli (phi ~ 1e-12).
  ESCALA_EQUILIBRIO  la suma de las reacciones de los resortes contra la de
                  las cargas verticales: el redondeo de la LU.
  ABS_FIGURA      la lectura de la Figura 14.1: media decima de MN/m3.
"""

import json
import math
from pathlib import Path

import pytest

from src import constantes_normativas as CN
from src import criterios_adoptados as ca
from src import datos_sitio as ds
from src.constantes_fisicas import KPA_POR_MPA, KSI_EN_MPA
from src.modelos import (DatoInvalidoError, FormaSeccion,
                         GeometriaPortico, MetodoNoEvaluableError,
                         SeccionRectangular, TipoMaterial)
from src.modulos import M8_estructural as M8
from src.modulos.M2_material import catalogo
from tests.apoyo.aproximacion import ABS_CERO, REL_TRANSPORTE
from tests.apoyo.criterios import declarados
from tests.fixtures.casos_patron import CP_FASE_8_ESTRUCTURAL as CP

RAIZ = Path(__file__).resolve().parents[1]
SAP2000 = json.loads(
    (RAIZ / "tests" / "fixtures" / "validacion_estructural"
     / "winkler_sap2000.json").read_text(encoding="utf-8"))

ESCALA_SAP2000 = 1e-4
ESCALA_K_NULO = 5e-3
ESCALA_MONOTONIA = 1e-9
ESCALA_PROMEDIO = 1e-3
ESCALA_GAS_INFINITO = 1e-6
ESCALA_EQUILIBRIO = 1e-9
ABS_FIGURA = 0.05

# Los mismos criterios del cajon que tests/test_ve5_portico_marco.py.
DECLARACIONES_CAJON = {
    "embocadura_cajon": "cajon_concreto_aletas_30_75",
    "n_manning_cajon": "concreto_afinado",
    "n_celdas_cajon": 1,
    "ke_entrada_cajon": "cajon_aletas_30_75_escuadra",
    "secciones_cajon_normalizadas": ((1.50, 1.20), (2.00, 1.50)),
    "espesor_pared_cajon": 0.20,
    "phi_relleno_trasdos": 32.0,
}

OBRAS = sorted(SAP2000["obras"])
CASOS_K = [(obra, ks) for obra in OBRAS
           for ks in sorted(SAP2000["obras"][obra]["sap2000"], key=float)]


# ===========================================================================
# Utilidades
# ===========================================================================

def _geometria(obra) -> GeometriaPortico:
    ge = SAP2000["obras"][obra]["geometria"]
    return GeometriaPortico(
        n_celdas=ge["n_celdas"], luz_libre_m=ge["luz_libre_m"],
        altura_libre_m=ge["altura_libre_m"],
        t_losa_superior_m=ge["t_losa_superior_m"],
        t_losa_inferior_m=ge["t_losa_inferior_m"],
        t_pared_m=ge["t_pared_m"], t_tabique_m=ge["t_pared_m"])


def _apoyo(obra, ks, **kw):
    o = SAP2000["obras"][obra]
    return M8.ApoyoWinkler(rotulo=f"k = {ks}", cbr_pct=float("nan"),
                           ks_kN_m3=float(ks),
                           E_kPa=o["Ec_mpa"] * KPA_POR_MPA, **kw)


def _sobre_resortes(obra, caso, cargas):
    """Las cargas del caso como las corrio SAP2000 sobre resortes: fuera las
    de la losa inferior (la reaccion aplicada), y dentro el peso de la losa
    inferior (DC) y el agua sobre ella (WA)."""
    o = SAP2000["obras"][obra]
    g = _geometria(obra)
    fuera = [tuple(c) for c in cargas
             if not c[0].startswith(M8.MIEMBRO_LOSA_INFERIOR)]
    if caso == M8.CASO_DC:
        q = -o["winkler"]["peso_losa_inferior_kPa"]
        fuera += M8._en_la_losa(g, M8.MIEMBRO_LOSA_INFERIOR, 0.0,
                                g.ejes_x_m[-1], q, q)
    if caso == M8.CASO_WA:
        fuera += [tuple(c) for c in o["winkler"]["agua_sobre_losa_inferior"]]
    return fuera


def _escala(valores):
    return max(abs(v) for v in valores) or 1.0


# ===========================================================================
# 1. SAP2000
# ===========================================================================

@pytest.mark.parametrize("obra,ks", CASOS_K)
def test_cada_caso_coincide_con_sap2000(obra, ks):
    """M y |V| sin factorar de cada caso en las doce secciones."""
    o = SAP2000["obras"][obra]
    g = _geometria(obra)
    secciones = M8.secciones_del_portico(g)
    modelo = M8._ModeloPortico(g, _apoyo(obra, ks))
    ref = o["sap2000"][ks]["casos"]
    assert set(ref) == set(o["casos"])
    for caso, cargas in o["casos"].items():
        app = M8._esfuerzos(modelo.resolver(_sobre_resortes(obra, caso,
                                                            cargas),
                                            un_lado=True),
                            secciones)
        esc_M = _escala(v[0] for v in ref[caso].values())
        esc_V = _escala(v[1] for v in ref[caso].values())
        assert set(app) == set(ref[caso])
        for sec, (M, V, _N) in app.items():
            M_sap, V_sap, _N_sap = ref[caso][sec]
            assert abs(M - M_sap) <= ESCALA_SAP2000 * esc_M, (caso, sec)
            assert abs(V - V_sap) <= ESCALA_SAP2000 * esc_V, (caso, sec)


@pytest.mark.parametrize("obra,ks", CASOS_K)
def test_cada_combinacion_coincide_con_sap2000(obra, ks):
    """M max, M min y |V_u| de cada combinacion de C12.11.2.1, con la
    envolvente de la carga viva sobre los resortes (las mismas posiciones
    que corrio SAP2000) y la suma con signo del cortante."""
    o = SAP2000["obras"][obra]
    g = _geometria(obra)
    secciones = M8.secciones_del_portico(g)
    modelo = M8._ModeloPortico(g, _apoyo(obra, ks))
    por_caso = {caso: M8._esfuerzos_con_signo(
        modelo.resolver(_sobre_resortes(obra, caso, cargas), un_lado=True),
        secciones)
        for caso, cargas in o["casos"].items()}
    ll = {s[0]: (0.0, 0.0, 0.0, 0.0) for s in secciones}
    for cargas in o["carga_viva"]:
        for sec, (M, V, _N) in M8._esfuerzos_con_signo(
                modelo.resolver(_sobre_resortes(obra, "LL", cargas),
                                un_lado=True),
                secciones).items():
            a, b, c, d = ll[sec]
            ll[sec] = (max(a, M), min(b, M), max(c, V), min(d, V))
    ref = o["sap2000"][ks]["combinaciones"]
    assert len(ref) == len(o["combinaciones"])
    for c in o["combinaciones"]:
        combo = (c["nombre"], c["estado"], c["factores"], c["f_ll"], False)
        env = M8._envolvente_de_la_combinacion(combo, por_caso, ll,
                                               secciones)
        sap = ref[c["nombre"]]
        esc_M = _escala(x for v in sap.values() for x in v[:2])
        esc_V = _escala(v[2] for v in sap.values())
        for sec, (M_max, M_min, V_max) in sap.items():
            M_mas, M_menos, V_u, *_r = env[sec]
            assert abs(M_mas - M_max) <= ESCALA_SAP2000 * esc_M, (c, sec)
            assert abs(M_menos - M_min) <= ESCALA_SAP2000 * esc_M, (c, sec)
            assert abs(V_u - V_max) <= ESCALA_SAP2000 * esc_V, (c, sec)


# ===========================================================================
# 2. El limite k -> 0 y la monotonia en k
# ===========================================================================

@pytest.mark.parametrize("obra", OBRAS)
def test_con_k_nulo_los_resortes_son_la_reaccion_lineal(obra):
    """Sin deformacion por cortante (la reaccion lineal no la lleva) y con
    k -> 0 el portico flota sobre los resortes como un cuerpo rigido: la
    presion es lineal y los momentos son los del modelo de siempre."""
    o = SAP2000["obras"][obra]
    g = _geometria(obra)
    secciones = M8.secciones_del_portico(g)
    rigido = M8._ModeloPortico(g)
    resortes = M8._ModeloPortico(g, _apoyo(obra, 1.0, poisson=None,
                                           paso_m=0.01))
    for caso, cargas in o["casos"].items():
        r = M8._esfuerzos(rigido.resolver([tuple(c) for c in cargas]),
                          secciones)
        w = M8._esfuerzos(resortes.resolver(_sobre_resortes(obra, caso,
                                                            cargas)),
                          secciones)
        esc = _escala(v[0] for v in r.values())
        for sec in r:
            assert abs(r[sec][0] - w[sec][0]) <= ESCALA_K_NULO * esc, (
                caso, sec)


@pytest.mark.parametrize("obra", OBRAS)
def test_los_momentos_son_monotonos_en_k(obra):
    """El momento de cada caso sin factorar es monotono en k (10 a 200
    MN/m3): el de un k entre el bajo y el alto queda entre los dos. Es lo
    que respalda tomar los dos extremos del rango declarado. No lo garantiza
    para una combinacion (una suma de casos con tendencias opuestas puede no
    ser monotona), ni para el limite k -> 0, que es el modelo lineal sin la
    deformacion por cortante (en 1+100 el M+ del centro de la losa inferior
    con k <= 5 MN/m3 pasa al lineal en 0.2 %)."""
    o = SAP2000["obras"][obra]
    g = _geometria(obra)
    secciones = M8.secciones_del_portico(g)
    series = {}
    for ks in (10e3, 20e3, 30e3, 47.7e3, 77e3, 100e3, 200e3):
        modelo = M8._ModeloPortico(g, _apoyo(obra, ks))
        for caso, cargas in o["casos"].items():
            for sec, (M, _V, _N) in M8._esfuerzos_con_signo(
                    modelo.resolver(_sobre_resortes(obra, caso, cargas)),
                    secciones).items():
                series.setdefault((caso, sec), []).append(M)
    for clave, serie in series.items():
        saltos = [b - a for a, b in zip(serie, serie[1:])]
        tol = ESCALA_MONOTONIA * _escala(serie)
        assert all(s >= -tol for s in saltos) or \
            all(s <= tol for s in saltos), (clave, serie)


def test_la_rigidez_de_timoshenko_escrita_y_su_limite():
    """Sin GAs, la de Euler-Bernoulli escrita a mano (12EI/l3, 6EI/l2, 4EI/l
    y 2EI/l); con GAs, la de Timoshenko con phi = 12EI/(GAs l2); y con GAs
    muy grande vuelve a la de Euler-Bernoulli."""
    EA, EI, l = 0.4, 0.4 ** 3 / 12, 0.2
    k = M8._rigidez_local(EA, EI, l)
    V1, G1, V2, G2 = M8._V1, M8._G1, M8._V2, M8._G2
    assert k[V1, V1] == pytest.approx(12 * EI / l ** 3, rel=REL_TRANSPORTE)
    assert k[V1, G1] == pytest.approx(6 * EI / l ** 2, rel=REL_TRANSPORTE)
    assert k[G1, G1] == pytest.approx(4 * EI / l, rel=REL_TRANSPORTE)
    assert k[G1, G2] == pytest.approx(2 * EI / l, rel=REL_TRANSPORTE)
    GAs = 0.5 * EA
    phi = 12 * EI / (GAs * l ** 2)
    kt = M8._rigidez_local(EA, EI, l, GAs)
    assert kt[V1, V1] == pytest.approx(12 * EI / l ** 3 / (1 + phi),
                                       rel=REL_TRANSPORTE)
    assert kt[G1, G1] == pytest.approx((4 + phi) * EI / l / (1 + phi),
                                       rel=REL_TRANSPORTE)
    assert kt[G1, G2] == pytest.approx((2 - phi) * EI / l / (1 + phi),
                                       rel=REL_TRANSPORTE)
    assert kt[V2, V2] == pytest.approx(kt[V1, V1], rel=REL_TRANSPORTE)
    casi_eb = M8._rigidez_local(EA, EI, l, 1e12 * EA)
    assert abs(casi_eb - k).max() <= ESCALA_GAS_INFINITO * abs(k).max()


def test_sin_resortes_el_modelo_es_el_de_siempre():
    g = _geometria("D1")
    modelo = M8._ModeloPortico(g)
    assert modelo.apoyo is None and modelo.resortes == {}
    assert modelo.reacciones_de_los_resortes([]) == {}


def test_los_resortes_cubren_la_losa_inferior_con_su_ancho_tributario():
    """Un resorte por nudo de la losa inferior, a no mas de 0.10 m, y la
    suma de sus anchos es la luz entre ejes."""
    g = _geometria("D1")
    ks, E = 30e3, SAP2000["obras"]["D1"]["Ec_mpa"] * KPA_POR_MPA
    modelo = M8._ModeloPortico(g, _apoyo("D1", ks))
    x = sorted(modelo.resortes)
    assert x[0] == pytest.approx(0.0, abs=ABS_CERO)
    assert x[-1] == pytest.approx(g.ejes_x_m[-1], rel=REL_TRANSPORTE)
    assert max(b - a for a, b in zip(x, x[1:])) <= \
        M8.PASO_RESORTES_WINKLER_M + ABS_CERO
    assert sum(modelo.resortes.values()) == pytest.approx(
        ks / E * g.ejes_x_m[-1], rel=REL_TRANSPORTE)


@pytest.mark.parametrize("obra", OBRAS)
def test_el_cortante_promediado_converge_y_es_simetrico(obra):
    """El V de un nudo con resorte, promedio de sus dos lados: con resortes
    cada 0.10 m es el de resortes cada 0.005 m, y en los casos simetricos el
    centro de la losa inferior es nulo y sus dos caras iguales y opuestas.
    El de un solo lado no lo es (lo que vio el auditor: 50.4 y 46.2 en las
    caras de D1 con el DC)."""
    o = SAP2000["obras"][obra]
    g = _geometria(obra)
    secciones = M8.secciones_del_portico(g)
    grueso = M8._ModeloPortico(g, _apoyo(obra, 47.7e3))
    fino = M8._ModeloPortico(g, _apoyo(obra, 47.7e3, paso_m=0.005))
    izq, cen, der = (f"{M8.MIEMBRO_LOSA_INFERIOR}_1_{p}"
                     for p in ("izquierda", "centro", "derecha"))
    for caso in (M8.CASO_DC, M8.CASO_EV, M8.CASO_EH):
        cargas = _sobre_resortes(obra, caso, o["casos"][caso])
        a = M8._esfuerzos_con_signo(grueso.resolver(cargas), secciones)
        b = M8._esfuerzos_con_signo(fino.resolver(cargas), secciones)
        esc = _escala(v[1] for v in b.values())
        for sec in a:
            assert abs(a[sec][1] - b[sec][1]) <= ESCALA_PROMEDIO * esc, (
                caso, sec)
        assert abs(a[cen][1]) <= ESCALA_PROMEDIO * esc, caso
        assert abs(a[izq][1] + a[der][1]) <= ESCALA_PROMEDIO * esc, caso
        uno = M8._esfuerzos_con_signo(grueso.resolver(cargas, un_lado=True),
                                      secciones)
        if caso == M8.CASO_DC:
            assert abs(uno[izq][1] + uno[der][1]) > ESCALA_PROMEDIO * esc


def test_en_dos_celdas_los_centros_son_simetricos():
    """Dos celdas con carga simetrica: los centros de las dos losas
    inferiores dan el mismo V con signo contrario (el de un lado no)."""
    g = GeometriaPortico(n_celdas=2, luz_libre_m=2.0, altura_libre_m=1.5,
                         t_losa_superior_m=0.25, t_losa_inferior_m=0.25,
                         t_pared_m=0.25, t_tabique_m=0.25)
    L = g.ejes_x_m[-1]
    modelo = M8._ModeloPortico(g, M8.ApoyoWinkler(
        rotulo="k", cbr_pct=7.19, ks_kN_m3=47.7e3, E_kPa=25e6))
    cargas = M8._en_la_losa(g, M8.MIEMBRO_LOSA_SUPERIOR, 0.0, L, -50.0, -50.0)
    secciones = M8.secciones_del_portico(g)
    r = M8._esfuerzos_con_signo(modelo.resolver(cargas), secciones)
    c1 = r[f"{M8.MIEMBRO_LOSA_INFERIOR}_1_centro"][1]
    c2 = r[f"{M8.MIEMBRO_LOSA_INFERIOR}_2_centro"][1]
    esc = _escala(v[1] for v in r.values())
    assert abs(c1 + c2) <= ESCALA_PROMEDIO * esc
    u = M8._esfuerzos_con_signo(modelo.resolver(cargas, un_lado=True),
                                secciones)
    assert abs(u[f"{M8.MIEMBRO_LOSA_INFERIOR}_1_centro"][1]
               + u[f"{M8.MIEMBRO_LOSA_INFERIOR}_2_centro"][1])         > ESCALA_PROMEDIO * esc


# ===========================================================================
# 3. La Figura 14.1 y los apoyos del criterio
# ===========================================================================

def test_la_figura_14_1_en_sus_marcas_y_entre_ellas():
    tabla = CN.FIGURA_14_1_MS_CBR_K_MPA_M
    for cbr, k in tabla:
        assert M8.modulo_de_reaccion_del_cbr(cbr) == pytest.approx(
            k * KPA_POR_MPA, rel=REL_TRANSPORTE)
    # Las dos del proyecto: C-4 (7.19 %) entre 5 y 8; la cantera (21.99 %)
    # entre 20 y 22.9, lineal en log CBR.
    assert M8.modulo_de_reaccion_del_cbr(7.19) / KPA_POR_MPA == \
        pytest.approx(47.73, abs=ABS_FIGURA)
    assert M8.modulo_de_reaccion_del_cbr(21.99) / KPA_POR_MPA == \
        pytest.approx(77.01, abs=ABS_FIGURA)
    f = math.log(7.19 / 5.0) / math.log(8.0 / 5.0)
    assert M8.modulo_de_reaccion_del_cbr(7.19) == pytest.approx(
        (40.0 + 10.0 * f) * KPA_POR_MPA, rel=REL_TRANSPORTE)
    ks = [M8.modulo_de_reaccion_del_cbr(c) for c in (2.5, 4, 9, 15, 40, 90)]
    assert ks == sorted(ks)


@pytest.mark.parametrize("cbr", [2.0, 98.0])
def test_fuera_de_la_figura_no_hay_k(cbr):
    with pytest.raises(MetodoNoEvaluableError):
        M8.modulo_de_reaccion_del_cbr(cbr)


@pytest.mark.parametrize("cbr", [0.0, -3.0, float("nan"), True, "7.19"])
def test_un_cbr_que_no_es_un_porcentaje_positivo_es_invalido(cbr):
    with pytest.raises(DatoInvalidoError):
        M8.modulo_de_reaccion_del_cbr(cbr)


def test_el_modulo_del_concreto_es_el_de_c5_4_2_4():
    with declarados({"fc_cabezal_mpa": 28.0}):
        fc, E = M8.modulo_elastico_del_portico()
    assert fc == pytest.approx(28.0, rel=REL_TRANSPORTE)
    E_ksi = 2500.0 * (28.0 / KSI_EN_MPA) ** 0.33
    assert E == pytest.approx(E_ksi * KSI_EN_MPA * KPA_POR_MPA,
                              rel=REL_TRANSPORTE)


def test_rigida_es_el_portico_de_siempre():
    with declarados({M8.CRITERIO_REACCION_SUELO: M8.REACCION_RIGIDA}):
        apoyos, p = M8.apoyos_del_portico()
    assert apoyos == (None,) and p is None


@pytest.mark.parametrize("eleccion,con_rigida", [
    (M8.REACCION_ENVOLVENTE, True), (M8.REACCION_WINKLER, False)])
def test_los_apoyos_salen_del_criterio_y_del_suelo(eleccion, con_rigida):
    with declarados({M8.CRITERIO_REACCION_SUELO: eleccion}):
        apoyos, p = M8.apoyos_del_portico()
    resortes = [a for a in apoyos if a is not None]
    assert (None in apoyos) is con_rigida
    assert [a.cbr_pct for a in resortes] == [
        ds.dato(M8.DATO_CBR_NATURAL_MIN).valor,
        ds.dato(M8.DATO_CBR_REEMPLAZO).valor]
    assert [a.ks_kN_m3 / KPA_POR_MPA for a in resortes] == pytest.approx(
        [47.73, 77.01], abs=ABS_FIGURA)
    assert resortes[0].rotulo == "Winkler, k bajo = 47.7 MN/m3"
    assert resortes[1].rotulo == "Winkler, k alto = 77.0 MN/m3"
    assert all(a.poisson == CN.POISSON_CONCRETO_AASHTO for a in resortes)
    assert p.codigo == M8.CODIGO_PASO_PORTICO_SUELO
    assert {"AASHTO_LRFD_9.C12.11.2.3#REFINADO",
            "AASHTO_LRFD_9.C12.11.2.3#IN_SITU",
            "AASHTO_LRFD_9.5.4.2.5"} <= set(p.citas_textuales)
    assert p.formula_cita_id == "MS.14.1.1#FIGURA_14_1"
    assert eleccion in p.nota_del_proyecto


def test_con_el_mismo_k_hay_un_solo_modelo_de_resortes():
    cbr = ds.dato(M8.DATO_CBR_NATURAL_MIN).valor
    ds.establecer_dato_dinamico(M8.DATO_CBR_REEMPLAZO, cbr,
                                "prueba: el mismo CBR", "2026-12-06",
                                origen="test")
    try:
        apoyos, _p = M8.apoyos_del_portico()
    finally:
        ds.quitar_dato_dinamico(M8.DATO_CBR_REEMPLAZO)
    assert apoyos[0] is None and len(apoyos) == 2


def test_un_reemplazo_mas_blando_que_el_natural_sigue_siendo_el_k_bajo():
    ds.establecer_dato_dinamico(M8.DATO_CBR_REEMPLAZO, 5.0,
                                "prueba: reemplazo blando", "2026-12-06",
                                origen="test")
    try:
        apoyos, _p = M8.apoyos_del_portico()
    finally:
        ds.quitar_dato_dinamico(M8.DATO_CBR_REEMPLAZO)
    bajo, alto = apoyos[1:]
    assert bajo.cbr_pct == pytest.approx(5.0, rel=REL_TRANSPORTE)
    assert bajo.ks_kN_m3 < alto.ks_kN_m3


def test_una_eleccion_desconocida_es_invalida(monkeypatch):
    """La puerta de la categoria ya la rechaza al declararla; esta es la
    guardia de segunda linea del consumidor."""
    monkeypatch.setattr(M8.ca, "valor", lambda clave: "elastica")
    with pytest.raises(DatoInvalidoError):
        M8.apoyos_del_portico()


# ===========================================================================
# 4. Los casos sobre resortes y el diseño
# ===========================================================================

@pytest.fixture
def a01():
    return CP["punto_A01"]()


def _disenar(a01, eleccion, B=2.0, H=1.5):
    declaraciones = dict(DECLARACIONES_CAJON,
                         **{M8.CRITERIO_REACCION_SUELO: eleccion})
    with declarados(declaraciones):
        marco = catalogo(TipoMaterial.CONCRETO_REFORZADO,
                         forma=FormaSeccion.RECTANGULAR)
        return M8.disenar_portico(punto=a01, material=marco,
                                  seccion=SeccionRectangular(B=B, H=H),
                                  altura_relleno=1.0)


def test_sobre_resortes_la_losa_inferior_lleva_su_peso_y_no_la_reaccion(a01):
    with declarados(DECLARACIONES_CAJON):
        marco = catalogo(TipoMaterial.CONCRETO_REFORZADO,
                         forma=FormaSeccion.RECTANGULAR)
        seccion = SeccionRectangular(B=2.0, H=1.5)
        g = M8.geometria_del_portico(material=marco, seccion=seccion)
        kw = dict(punto=a01, material=marco, seccion=seccion, g=g, H_rel=1.0)
        rigidos = M8._casos_de_carga(**kw)[0]
        resortes = M8._casos_de_carga(**kw, winkler=True)[0]
        gamma_c = ca.valor(M8.CRITERIO_PESO_CONCRETO)
    inferior = M8.MIEMBRO_LOSA_INFERIOR + "_1"
    # DC: la unica carga de la losa inferior es su peso, hacia abajo.
    (peso,) = [c for c in resortes[M8.CASO_DC] if c[0] == inferior]
    assert peso[5] == pytest.approx(-gamma_c * g.t_losa_inferior_m,
                                    rel=REL_TRANSPORTE)
    assert peso[6] == pytest.approx(-gamma_c * g.t_losa_inferior_m,
                                    rel=REL_TRANSPORTE)
    # Ningun otro caso carga la losa inferior, salvo el agua interior.
    for caso in (M8.CASO_EV, M8.CASO_EH, M8.CASO_LS):
        assert not [c for c in resortes[caso] if c[0] == inferior], caso
    assert [c for c in rigidos[M8.CASO_EV] if c[0] == inferior]
    agua_r = [c for c in rigidos[M8.CASO_WA] if c[0] == inferior]
    agua_w = [c for c in resortes[M8.CASO_WA] if c[0] == inferior]
    assert len(agua_w) == len(agua_r) - 1           # sin la reaccion
    # Lo demas, igual.
    for caso in rigidos:
        assert [c for c in rigidos[caso] if c[0] != inferior] == \
            [c for c in resortes[caso] if c[0] != inferior], caso


def _con_nf_arriba(a01):
    """A-01 con el nivel freatico sobre la losa inferior (el de
    tests/test_ve7_lote_b_portico.py) y el peso saturado declarado."""
    from dataclasses import replace
    return replace(a01, cota_terreno=a01.cota_rasante - 1.0,
                   NF_profundidad_m=0.25)


def test_los_resortes_equilibran_cada_caso_con_la_subpresion(a01):
    """Con el nivel freatico arriba, la subpresion entra en WA_ext sobre la
    losa inferior, en su cara inferior: gamma_w (z_inf + t_inf/2 - z_NF), la
    presion de la base de la pared mas medio canto de agua. Y en cada caso
    la suma de las reacciones de los resortes devuelve la de las cargas
    verticales (la subpresion las tira hacia abajo)."""
    punto = _con_nf_arriba(a01)
    with declarados(dict(DECLARACIONES_CAJON,
                         peso_especifico_saturado_relleno_kn_m3=20.0)):
        marco = catalogo(TipoMaterial.CONCRETO_REFORZADO,
                         forma=FormaSeccion.RECTANGULAR)
        seccion = SeccionRectangular(B=2.0, H=1.5)
        g = M8.geometria_del_portico(material=marco, seccion=seccion)
        kw = dict(punto=punto, material=marco, seccion=seccion, g=g,
                  H_rel=1.0)
        rigidos = M8._casos_de_carga(**kw)[0]
        casos = M8._casos_de_carga(**kw, winkler=True)[0]
    inferior = M8.MIEMBRO_LOSA_INFERIOR + "_1"
    assert not [c for c in rigidos[M8.CASO_WA_EXT] if c[0] == inferior]
    (sub,) = [c for c in casos[M8.CASO_WA_EXT] if c[0] == inferior]
    base_pared = next(c for c in casos[M8.CASO_WA_EXT]
                      if c[0] == f"{M8.MIEMBRO_PARED}_0")[3]
    assert sub[5] == pytest.approx(
        base_pared + M8.GAMMA_AGUA_KN_M3 * g.t_losa_inferior_m / 2,
        rel=REL_TRANSPORTE)
    assert sub[5] > 0 and sub[6] == pytest.approx(sub[5], rel=REL_TRANSPORTE)
    modelo = M8._ModeloPortico(g, _apoyo("D1", 47.7e3))
    for caso, cargas in casos.items():
        vertical = sum((c[5] + c[6]) / 2 * (c[2] - c[1]) for c in cargas)
        reacciones = sum(modelo.reacciones_de_los_resortes(cargas).values())
        esc = max(sum(abs(c[5] + c[6]) / 2 * (c[2] - c[1]) for c in cargas),
                  1.0)
        assert abs(reacciones + vertical) <= ESCALA_EQUILIBRIO * esc, caso


def test_la_envolvente_no_baja_ningun_armado(a01):
    """C12.11.2.3 pide el suelo in situ para el analisis refinado: con la
    envolvente los resortes solo pueden SUBIR lo que la reaccion lineal
    pide, nunca bajarlo, en cada seccion y cara armada."""
    rigida = _disenar(a01, M8.REACCION_RIGIDA)
    envolvente = _disenar(a01, M8.REACCION_ENVOLVENTE)

    def pedido(d):
        return {a.clave: (max(s.M_u for s in a.solicitaciones),
                          max(s.V_u for s in a.solicitaciones),
                          a.As_adoptado)
                for a in d.armados}
    r, e = pedido(rigida), pedido(envolvente)
    assert set(r) <= set(e)
    for clave, (M_r, V_r, As_r) in r.items():
        M_e, V_e, As_e = e[clave]
        # Las combinaciones de la reaccion lineal son las mismas, calculadas
        # igual: el maximo sobre mas combinaciones no puede ser menor (por
        # construccion), y el acero que se adopta con el tampoco.
        assert M_e >= M_r and V_e >= V_r, clave
        assert As_e >= As_r - ABS_CERO, clave
    # Y algo sube donde los resortes concentran la reaccion bajo las
    # paredes: el momento en el centro de las paredes y el cortante en su
    # cabeza (medido en A-01: 4.29 -> 4.48 kN.m/m y 29.3 -> 30.9 kN/m).
    assert e["pared_0_centro.interior"][0] > r["pared_0_centro.interior"][0]
    assert e["pared_0_superior.exterior"][1] >         r["pared_0_superior.exterior"][1]
    nombres = [n for (n, _e, _f) in envolvente.envolventes]
    assert len(nombres) == 3 * len(rigida.envolventes)
    assert any(n.endswith("[Winkler, k bajo = 47.7 MN/m3]") for n in nombres)
    assert any(n.endswith("[Winkler, k alto = 77.0 MN/m3]") for n in nombres)
    codigos = [p.codigo for p in envolvente.pasos]
    assert M8.CODIGO_PASO_PORTICO_SUELO in codigos
    assert M8.CODIGO_PASO_PORTICO_SUELO not in [p.codigo
                                                 for p in rigida.pasos]


def test_solo_winkler_no_corre_la_reaccion_lineal_y_lo_avisa(a01):
    """Sin la reaccion lineal el armado depende de un k de correlacion:
    C12.11.2.3 pide el suelo in situ, y el portico lo avisa. El paso de
    cargas imprime los casos sobre resortes y lo dice."""
    d = _disenar(a01, M8.REACCION_WINKLER)
    nombres = [n for (n, _e, _f) in d.envolventes]
    assert nombres and all("[Winkler, k " in n for n in nombres)
    assert any(M8.CRITERIO_REACCION_SUELO in a and "C12.11.2.3" in a
               for a in d.avisos)
    cargas = next(p for p in d.pasos
                  if p.codigo == M8.CODIGO_PASO_PORTICO_CARGAS)
    assert "se apoya en los resortes" in cargas.nota_del_proyecto
    assert "LINEAL" not in cargas.nota_del_proyecto
    e = _disenar(a01, M8.REACCION_ENVOLVENTE)
    assert not any(M8.CRITERIO_REACCION_SUELO in a for a in e.avisos)
    cargas_e = next(p for p in e.pasos
                    if p.codigo == M8.CODIGO_PASO_PORTICO_CARGAS)
    assert "LINEAL" in cargas_e.nota_del_proyecto
