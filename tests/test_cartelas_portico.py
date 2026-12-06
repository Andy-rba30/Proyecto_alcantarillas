"""
--- arreglos de fallas (2026-12-06), punto 2 --- CARTELAS A 45 GRADOS EN LAS
ESQUINAS DEL PORTICO DEL MARCO, cuando el cortante (A2) no cierra junto a
los nudos ('cartelas_portico' [A], 'rango_cartelas_portico' [A];
`M8._con_la_cartela_que_cierra`).

  1. Las fichas y la grilla de cartelas.
  2. Donde se lee el cortante con cartela: a d_v = 0.72 h pasada la
     cartela (C5.12.8.6.1, por analogia), contra la SOLUCION CERRADA del
     marco simetrico (el cortante de la losa con carga simetrica es la
     carga entre la seccion y el centro, sea cual sea la rigidez de la
     cartela: oraculo independiente del modelo de rigidez).
  3. El peso de las cartelas en DC.
  4. La busqueda: un marco de 5.50 x 0.80 con t = 0.45 m cuyo cortante no
     cierra solo en los bordes cierra con 0.15 m; sin el criterio, todo como
     antes.
  5. El concreto de las cartelas en el metrado (M12).

La rigidez del portico con cartela (canto creciente junto a cada cara) ya
esta contrastada con el ejemplo resuelto de MnDOT §12.5, que lleva cartelas
de 12 in (tests/test_ve5_portico_marco.py).
"""

import math
from types import SimpleNamespace

import pytest

from src import criterios_adoptados as ca
from src.constantes_normativas import DV_PISO_SOBRE_H
from src.criterios._base import NIVEL_EXPEDIENTE
from src.modelos import (DatoInvalidoError, GeometriaPortico,
                         SeccionRectangular, TipoMaterial, FormaSeccion)
from src.modulos import M8_estructural as M8
from src.modulos import M12_metrados as M12
from tests.apoyo.aproximacion import ABS_CERO, REL_TRANSPORTE
from tests.apoyo.criterios import declarados
from tests.test_ve5_portico_marco import (DECLARACIONES_CAJON, REL_CERRADA,
                                          _disenar,
                                          a01)  # noqa: F401  (fixture)

# El cortante leido en el modelo frente a la estatica: la misma tolerancia
# que la solucion cerrada del marco (el modelo es exacto para cargas
# lineales por tramos, salvo el residuo de la solucion del sistema).
REL_ESTATICA = REL_CERRADA

# Un marco de 5.50 x 0.80 (la seccion de E-10) con t = 0.45 m y 1.50 m de
# relleno: sin cartela el cortante falla SOLO en las cuatro secciones de
# borde de las losas (A2 a 0.97-1.0 del limite con la cartela de 0.15 m).
B_E10, H_E10, T_E10, H_REL_E10 = 5.50, 0.80, 0.45, 1.50
DECLARACIONES_E10 = dict(DECLARACIONES_CAJON, espesor_pared_cajon=T_E10,
                         secciones_cajon_normalizadas=((B_E10, H_E10),))
CON_CARTELAS = dict(DECLARACIONES_E10,
                    cartelas_portico=M8.CARTELAS_SI_EL_CORTANTE_NO_CIERRA)


def _geometria(c=0.0, B=2.0, H=1.5, t=0.30):
    return GeometriaPortico(n_celdas=1, luz_libre_m=B, altura_libre_m=H,
                            t_losa_superior_m=t, t_losa_inferior_m=t,
                            t_pared_m=t, t_tabique_m=t, cartela_m=c)


# ===========================================================================
# 1. Las fichas y la grilla
# ===========================================================================

def test_las_fichas_son_A_de_expediente_y_por_defecto_sin_cartelas():
    c = ca.CRITERIOS[M8.CRITERIO_CARTELAS_PORTICO]
    assert (c.etiqueta, c.nivel) == ("A", NIVEL_EXPEDIENTE)
    assert c.valor == M8.CARTELAS_NO
    assert tuple(c.sensibilidad) == M8.CARTELAS_DEL_PORTICO
    r = ca.CRITERIOS[M8.CRITERIO_RANGO_CARTELAS]
    assert r.etiqueta == "A"
    assert r.valor == pytest.approx(
        {"minima_m": 0.15, "maxima_m": 0.30, "paso_m": 0.05},
        rel=REL_TRANSPORTE)


def test_la_grilla_va_de_la_minima_a_la_maxima_en_decimal():
    assert M8._rango_de_cartelas() == pytest.approx(
        (0.15, 0.20, 0.25, 0.30), rel=REL_TRANSPORTE)


@pytest.mark.parametrize("regla", (
    None, {"minima_m": 0.15, "maxima_m": 0.30},
    {"minima_m": 0.0, "maxima_m": 0.30, "paso_m": 0.05},
    {"minima_m": 0.30, "maxima_m": 0.15, "paso_m": 0.05},
    {"minima_m": 0.15, "maxima_m": 0.30, "paso_m": True}))
def test_una_grilla_mal_declarada_se_detiene(regla, monkeypatch):
    """La segunda linea (el consumidor), con el valor puesto por debajo de
    la puerta de declaracion."""
    monkeypatch.setattr(M8.ca, "valor", lambda clave: regla)
    with pytest.raises(DatoInvalidoError) as exc:
        M8._rango_de_cartelas()
    assert M8.CRITERIO_RANGO_CARTELAS in str(exc.value)


def test_una_eleccion_fuera_de_la_ventana_se_detiene(a01, monkeypatch):
    """La puerta de declaracion la rechaza (categoria cerrada), y el
    consumidor tambien si llega por debajo."""
    with pytest.raises(ValueError):
        with declarados({M8.CRITERIO_CARTELAS_PORTICO: "siempre"}):
            pass
    monkeypatch.setattr(M8.ca, "valor", lambda clave: "siempre")
    d = SimpleNamespace(verificaciones=())
    with pytest.raises(DatoInvalidoError):
        M8._con_la_cartela_que_cierra(d, punto=a01, material=None,
                                      seccion=None, H_rel=1.0)


# ===========================================================================
# 2. El cortante a d_v pasada la cartela, contra la estatica
# ===========================================================================

def test_sin_cartela_no_hay_abscisas_de_cortante():
    assert M8.abscisas_de_cortante(_geometria()) == {}


def test_con_cartela_el_cortante_se_lee_a_dv_pasada_la_cartela():
    c, t = 0.20, 0.30
    g = _geometria(c=c, t=t)
    abscisas = M8.abscisas_de_cortante(g)
    secciones = {s[0]: s for s in M8.secciones_del_portico(g)}
    assert not any(n.endswith("_centro") for n in abscisas)
    izq = secciones["losa_superior_1_izquierda"][2]
    der = secciones["losa_superior_1_derecha"][2]
    assert abscisas["losa_superior_1_izquierda"] == pytest.approx(
        izq + DV_PISO_SOBRE_H * t, rel=REL_ESTATICA)
    assert abscisas["losa_superior_1_derecha"] == pytest.approx(
        der - DV_PISO_SOBRE_H * t, rel=REL_ESTATICA)


def test_en_un_tramo_corto_la_seccion_de_cortante_no_pasa_del_centro():
    g = _geometria(c=0.30, B=0.80, H=1.5, t=0.30)
    m = next(x for x in M8._miembros_del_portico(g)
             if x.nombre == "losa_superior_1")
    centro = (m.cara_i + m.L - m.cara_j) / 2
    assert M8._cortante_pasada_la_cartela(m) == pytest.approx(
        (centro, centro), rel=REL_ESTATICA)


@pytest.mark.parametrize("c", (0.0, 0.15, 0.30))
def test_el_cortante_de_la_losa_es_la_carga_hasta_el_centro(c):
    """Marco de una celda simetrico con w uniforme sobre la losa superior y
    la reaccion lineal: por simetria V(s) = w (L/2 - s) en la losa
    superior, sea cual sea la rigidez de la cartela. El modelo lo lee en
    la abscisa de cortante (con cartela) o en la cara (sin ella)."""
    g = _geometria(c=c)
    L = g.ejes_x_m[-1]
    w = 30.0
    cargas = (M8._en_la_losa(g, M8.MIEMBRO_LOSA_SUPERIOR, 0.0, L, -w, -w)
              + M8._reaccion_del_suelo(g, [(0.0, L, -w, -w)]))
    por_caso, _ll = M8.analizar_portico(g, {"X": cargas})
    secciones = {s[0]: s for s in M8.secciones_del_portico(g)}
    s_v = M8.abscisas_de_cortante(g).get(
        "losa_superior_1_izquierda", secciones["losa_superior_1_izquierda"][2])
    _M, V, _N = por_caso["X"]["losa_superior_1_izquierda"]
    assert abs(V) == pytest.approx(w * (L / 2 - s_v), rel=REL_ESTATICA)
    if c > 0:
        cara = secciones["losa_superior_1_izquierda"][2] - c
        assert s_v == pytest.approx(cara + c + DV_PISO_SOBRE_H * 0.30,
                                    rel=REL_ESTATICA)


# ===========================================================================
# 3. El peso de las cartelas
# ===========================================================================

@pytest.mark.parametrize("winkler, losas", ((False, 1), (True, 2)))
def test_el_peso_de_las_cartelas_son_dos_triangulos_por_celda_y_losa(
        winkler, losas):
    """gamma_c c^2/2 por cartela: dos bajo la losa superior de cada celda (y
    dos sobre la inferior con los resortes)."""
    c, gamma_c = 0.20, 24.0
    g = _geometria(c=c)
    cargas, verticales = M8._peso_de_las_cartelas(g, gamma_c, winkler)
    total = sum((q_a + q_b) / 2 * (s_b - s_a)
                for (_m, s_a, s_b, _a, _b, q_a, q_b) in cargas)
    assert total == pytest.approx(-losas * 2 * gamma_c * c ** 2 / 2,
                                  rel=REL_ESTATICA)
    assert len(verticales) == 2 * g.n_celdas
    assert M8._peso_de_las_cartelas(_geometria(), gamma_c, winkler) == ([], [])


# ===========================================================================
# 4. La busqueda
# ===========================================================================

def test_sin_el_criterio_el_portico_es_el_de_siempre(a01):
    d = _disenar(a01, H_rel=H_REL_E10, declaraciones=DECLARACIONES_E10,
                 B=B_E10, H=H_E10)
    assert not d.cumple and M8._solo_cortante_en_los_bordes(d)
    assert d.geometria.cartela_m == pytest.approx(0.0, abs=ABS_CERO)
    assert M8.CODIGO_PASO_PORTICO_CARTELA not in [p.codigo for p in d.pasos]
    assert d.canto_que_cierra_m is not None        # la salida de siempre


def test_con_el_criterio_cierra_con_la_menor_cartela(a01):
    d = _disenar(a01, H_rel=H_REL_E10, declaraciones=CON_CARTELAS,
                 B=B_E10, H=H_E10)
    assert d.cumple
    assert d.geometria.cartela_m == pytest.approx(0.15, rel=REL_TRANSPORTE)
    assert d.canto_que_cierra_m is None
    # el canto no cambia: la cartela no mueve la clave ni el relleno
    assert d.geometria.t_losa_superior_m == pytest.approx(T_E10,
                                                          rel=REL_TRANSPORTE)
    p = next(p for p in d.pasos
             if p.codigo == M8.CODIGO_PASO_PORTICO_CARTELA)
    assert "AASHTO_LRFD_9.C5.12.8.6.1#CARTELA" in p.citas_textuales
    assert "AASHTO_LRFD_9.12.11.5.2" in p.citas_textuales
    assert p.resultado.valor == pytest.approx(0.15, rel=REL_TRANSPORTE)
    assert "[N->]" in p.nota_del_proyecto
    assert any("le quitan al flujo" in a for a in d.avisos)


def test_si_falla_algo_mas_que_el_cortante_de_los_bordes_no_se_prueba(a01):
    """Con t = 0.45 m y 0.60 m de relleno lo que falla es la flexion (A1):
    la cartela no se prueba y sigue la busqueda del canto."""
    d = _disenar(a01, H_rel=0.60, declaraciones=CON_CARTELAS, B=B_E10,
                 H=H_E10)
    assert not d.cumple and not M8._solo_cortante_en_los_bordes(d)
    assert d.geometria.cartela_m == pytest.approx(0.0, abs=ABS_CERO)
    assert M8.CODIGO_PASO_PORTICO_CARTELA not in [p.codigo for p in d.pasos]


def test_si_ninguna_cartela_cierra_sigue_el_canto(a01):
    """t = 0.35 m y 1.00 m de relleno: el cortante de los bordes pasa del
    limite un 44 % con la cartela de 0.30 m; el paso lo dice y queda la
    busqueda del canto."""
    decl = dict(CON_CARTELAS, espesor_pared_cajon=0.35)
    d = _disenar(a01, H_rel=1.00, declaraciones=decl, B=B_E10, H=H_E10)
    assert not d.cumple
    assert d.geometria.cartela_m == pytest.approx(0.0, abs=ABS_CERO)
    p = next(p for p in d.pasos
             if p.codigo == M8.CODIGO_PASO_PORTICO_CARTELA)
    assert p.resultado.valor == "—"
    assert "Ninguna cartela" in p.nota_del_proyecto
    assert d.canto_que_cierra_m is not None


# ===========================================================================
# 5. El metrado
# ===========================================================================

def test_el_metrado_del_marco_suma_las_cuatro_cartelas_de_cada_celda():
    cabezal = SimpleNamespace(id_punto="P-1", longitud_metrado=12.0,
                              motivo_sin_longitud="")
    material = SimpleNamespace(tipo=TipoMaterial.CONCRETO_REFORZADO,
                               forma=FormaSeccion.RECTANGULAR)
    sec = SeccionRectangular(B=B_E10, H=H_E10)
    kw = dict(material=material, seccion=sec, celdas=1, espesor=T_E10,
              cabezal=cabezal, S=0.01)
    (sin,) = M12.renglones_conducto(**kw)
    (con,) = M12.renglones_conducto(**kw, cartela_m=0.15)
    L_eje = 12.0 * math.sqrt(1 + 0.01 ** 2)
    assert con.cantidad - sin.cantidad == pytest.approx(
        4 * 0.15 ** 2 / 2 * L_eje, rel=REL_ESTATICA)
    assert "4·N·c^2/2" in con.paso.formula
    assert "4·N·c^2/2" not in sin.paso.formula
