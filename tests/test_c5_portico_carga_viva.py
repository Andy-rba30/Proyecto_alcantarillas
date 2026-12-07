"""
--- cierre C5 (auditoria del 2026-12-06, hallazgos I1 e I8) --- El portico
del marco: las posiciones de la carga viva y la reduccion de 3.11.7.

I1. `M8.analizar_portico` recorria el primer eje de cada vehiculo solo
    sobre [0, L]: faltaban las posiciones con el eje trasero solo sobre la
    losa y las huellas que entran y salen por los bordes. Ahora la grilla
    L·k/n (la misma) se extiende de -(s_max + l_w/2) a L + l_w/2
    (`M8.posiciones_de_la_carga_viva`).
I8. La reduccion del empuje de 3.11.7 se aplicaba al M y al N del centro de
    la losa superior, y de ese M salian el positivo y el negativo. Va solo
    al M positivo; el M negativo y el N llevan el EH entero.

Tres oraculos:

  1. LA SOLUCION CERRADA (pendiente-deflexion, sin desplazamiento lateral
     por simetria) de un portico de UNA celda con una huella centrada en la
     losa superior y la reaccion uniforme del suelo bajo la inferior: el
     momento en el centro de la losa superior es el isostatico menos el de
     la esquina. Es la posicion «eje solo en L/2» de un tandem cuyo otro
     eje queda fuera de la losa.
  2. LAS LINEAS DE INFLUENCIA del mismo portico, armadas con franjas
     unitarias resueltas una por una, y la huella de cada vehiculo barrida
     por ellas en una grilla fina sobre TODO el recorrido (de que el ultimo
     eje entra hasta que el primero sale): la envolvente de la app no queda
     por debajo de ese maximo mas que la discretizacion de su grilla
     (`TOL_GRILLA`), en cada seccion y cada extremo. Con la grilla vieja
     ([0, L]) la pared quedaba un 28 % por debajo junto al apoyo.
  3. LA ARITMETICA de la combinacion con la reduccion (I8), con esfuerzos
     sinteticos.

TOLERANCIAS, con nombre:
  REL_AXIL     la solucion cerrada contra el modelo. La cerrada desprecia
               el acortamiento axial de las losas, y aqui las dos llevan
               axiles distintos (la huella arriba, la reaccion repartida
               abajo): medido, el modelo da entre 0.03 y 0.2 % mas. Con la
               carga simetrica arriba y abajo (tests/test_ve5_portico_marco.
               py) el axil no cambia nada y la tolerancia es 1e-6.
  REL_ARITMETICA  la combinacion sintetica: solo el redondeo de doble.
  TOL_GRILLA   la envolvente de la app contra el barrido fino: la app
               mueve la huella con paso L/24 mas las posiciones con un borde
               en cada seccion de la losa superior, y el oraculo con paso
               L/480 (sus franjas no caen justo en las caras). Se admite el
               2 % del mayor valor de la seccion, y un piso absoluto de 0.02
               (kN·m/m o kN/m) para las secciones donde el efecto es casi
               nulo. Medido: la mayor diferencia es 0.35 % (E-10, cortante
               de la losa superior); sin las posiciones de borde el
               cortante junto a la cara quedaba hasta un 5 % bajo.
"""

import math

import pytest

from src import constantes_normativas as _CN
from src.modelos import GeometriaPortico
from src.modulos import M8_estructural as M8
from src.tolerancias import POSICIONES_CARGA_VIVA_POR_CELDA

REL_AXIL = 5e-3
REL_ARITMETICA = 1e-12
TOL_GRILLA = 0.02
ABS_GRILLA = 0.02
FRANJAS_POR_LUZ = 480


def _portico(B, H, t):
    return GeometriaPortico(n_celdas=1, luz_libre_m=B, altura_libre_m=H,
                            t_losa_superior_m=t, t_losa_inferior_m=t,
                            t_pared_m=t, t_tabique_m=t)


def _esfuerzos(g, cargas):
    modelo = M8._ModeloPortico(g, None)
    return M8._esfuerzos_con_signo(modelo.resolver(cargas),
                                   M8.secciones_del_portico(g),
                                   M8.abscisas_de_cortante(g))


# ===========================================================================
# 1. La solucion cerrada: una huella centrada, «eje solo en L/2»
# ===========================================================================

def _momento_centro_cerrado(g, p, a):
    """Pendiente-deflexion del portico de una celda, simetrico: huella de
    presion p y ancho a centrada en la losa superior y reaccion uniforme
    P/L bajo la inferior. Incognitas: el giro de la esquina superior
    izquierda (th1) y el de la inferior izquierda (th2); los de la derecha
    son los opuestos. Momentos de extremo en sentido horario positivo."""
    L, h = g.ejes_x_m[-1], g.altura_ejes_m
    I_t = g.t_losa_superior_m ** 3 / 12
    I_b = g.t_losa_inferior_m ** 3 / 12
    I_p = g.t_pared_m ** 3 / 12
    P = p * a
    fem_sup = -(p * a / (24 * L)) * (3 * L ** 2 - a ** 2)   # extremo izquierdo
    fem_inf = (P / L) * L ** 2 / 12                         # reaccion hacia arriba
    k_t, k_b, k_p = 2 * I_t / L, 2 * I_b / L, 2 * I_p / h
    # Nudo 1: k_t th1 + fem_sup + k_p (2 th1 + th2) = 0
    # Nudo 2: k_b th2 + fem_inf + k_p (2 th2 + th1) = 0
    a11, a12, b1 = k_t + 2 * k_p, k_p, -fem_sup
    a21, a22, b2 = k_p, k_b + 2 * k_p, -fem_inf
    det = a11 * a22 - a12 * a21
    th1 = (b1 * a22 - a12 * b2) / det
    M_esquina = k_t * th1 + fem_sup                 # extremo izquierdo de la losa
    M_isostatico = P * L / 4 - P * a / 8
    return M_isostatico + M_esquina                 # M_esquina < 0 (hogging)


@pytest.mark.parametrize("B, H, t, l_w", ((1.2, 0.9, 0.3, 0.25),
                                          (2.0, 0.9, 0.3, 0.60),
                                          (4.0, 3.25, 0.4, 1.00)))
def test_huella_centrada_contra_la_solucion_cerrada(B, H, t, l_w):
    g = _portico(B, H, t)
    L = g.ejes_x_m[-1]
    p = 30.0
    cargas = M8._carga_viva_en(g, p, l_w, (0.0,), L / 2)
    M = _esfuerzos(g, cargas)["losa_superior_1_centro"][0]
    assert M == pytest.approx(_momento_centro_cerrado(g, p, l_w),
                              rel=REL_AXIL)


def test_eje_solo_en_el_centro_lo_cubre_la_envolvente():
    """Tandem de 1.2 m sobre una luz de 1.5 m: con el eje trasero en L/2 el
    delantero queda fuera de la losa. La envolvente del M positivo del
    centro es la de la solucion cerrada con una sola huella centrada."""
    g = _portico(1.2, 0.9, 0.3)
    L = g.ejes_x_m[-1]
    p, l_w, s_a = 30.0, 0.25, 1.2
    assert L / 2 + s_a - l_w / 2 > L          # el otro eje, fuera
    _, ll = M8.analizar_portico(g, {}, (("tandem", p, l_w, (0.0, s_a)),))
    assert ll["losa_superior_1_centro"][0] == pytest.approx(
        _momento_centro_cerrado(g, p, l_w), rel=REL_AXIL)


# ===========================================================================
# 2. Las lineas de influencia, barridas sobre todo el recorrido
# ===========================================================================

def _lineas_de_influencia(g, n):
    """La respuesta de cada seccion a una franja de presion unitaria de
    ancho L/n en cada posicion de la losa superior, con su reaccion."""
    L = g.ejes_x_m[-1]
    dx = L / n
    lineas = []
    for i in range(n):
        x_a, x_b = i * dx, (i + 1) * dx
        cargas = (M8._en_la_losa(g, M8.MIEMBRO_LOSA_SUPERIOR, x_a, x_b,
                                 -1.0, -1.0)
                  + M8._reaccion_del_suelo(g, [(x_a, x_b, -1.0, -1.0)]))
        lineas.append(_esfuerzos(g, cargas))
    return lineas, dx


def _barrido_fino(g, vehiculo, n=FRANJAS_POR_LUZ):
    """La envolvente (M max, M min, V max, V min) de cada seccion moviendo
    las huellas del vehiculo con el paso de las franjas, desde que la ultima
    entra hasta que la primera sale. La huella se discretiza en franjas
    enteras (su ancho es multiplo del paso por construccion del test)."""
    _nombre, P_L, l_w, ejes = vehiculo
    lineas, dx = _lineas_de_influencia(g, n)
    ancho = round(l_w / dx)
    assert ancho * dx == pytest.approx(l_w, rel=REL_ARITMETICA)
    desfases = [round(e / dx) for e in ejes]
    env = {s: [0.0, 0.0, 0.0, 0.0] for s in lineas[0]}
    for i0 in range(-max(desfases) - ancho, n + 1):
        cargadas = set()
        for d in desfases:
            for j in range(i0 + d, i0 + d + ancho):
                if 0 <= j < n:
                    cargadas.add(j)
        if not cargadas:
            continue
        for s in env:
            M = sum(lineas[j][s][0] for j in cargadas) * P_L
            V = sum(lineas[j][s][1] for j in cargadas) * P_L
            e = env[s]
            env[s] = [max(e[0], M), min(e[1], M), max(e[2], V), min(e[3], V)]
    return env


CASOS_DE_BARRIDO = (
    # (B, H, t, vehiculo): el de 1+100 con la huella ancha de un eje, el de
    # 1+100 con tandem y camion de huellas separadas, y E-10.
    (2.0, 0.9, 0.3, ("tandem", 40.0, 1.6, (0.0,))),
    (2.0, 0.9, 0.3, ("tandem", 40.0, 0.6, (0.0, 1.2))),
    (5.5, 0.8, 0.4, ("camion", 60.0, 0.5, (0.0, 4.3))),
)


def _ajustar(B, t, vehiculo):
    """Huella de un numero PAR de franjas del oraculo y separacion multiplo
    de la franja: asi cada posicion de la app (L·k/24, con 480/24 = 20
    franjas por paso) es tambien una posicion del barrido fino, con los
    bordes de la huella en bordes de franja."""
    L = B + t
    dx = L / FRANJAS_POR_LUZ
    nombre, P, l_w, ejes = vehiculo
    return (nombre, P, 2 * round(l_w / (2 * dx)) * dx,
            tuple(round(e / dx) * dx for e in ejes))


@pytest.mark.parametrize("B, H, t, vehiculo", CASOS_DE_BARRIDO)
def test_la_envolvente_cubre_el_barrido_de_las_lineas_de_influencia(
        B, H, t, vehiculo):
    g = _portico(B, H, t)
    vehiculo = _ajustar(B, t, vehiculo)
    _, ll = M8.analizar_portico(g, {}, (vehiculo,))
    oraculo = _barrido_fino(g, vehiculo)
    for s, extremos in oraculo.items():
        mayor = max(abs(x) for x in extremos)
        for k, (app, exacto) in enumerate(zip(ll[s], extremos)):
            # ni por encima ni por debajo mas que las dos discretizaciones
            assert abs(app - exacto) <= TOL_GRILLA * mayor + ABS_GRILLA, (
                s, k, app, exacto)


def test_la_grilla_vieja_no_cubria_la_pared_junto_al_apoyo():
    """El hallazgo I1, medido: con la grilla de antes ([0, L]) el momento de
    la pared bajo la huella ancha que entra por el borde quedaba un 28 %
    por debajo del barrido; la grilla nueva lo cubre."""
    g = _portico(2.0, 0.9, 0.3)
    vehiculo = _ajustar(2.0, 0.3, ("tandem", 40.0, 1.6, (0.0,)))
    oraculo = _barrido_fino(g, vehiculo)["pared_0_centro"][0]
    L = g.ejes_x_m[-1]
    n = POSICIONES_CARGA_VIVA_POR_CELDA
    vieja = max(_esfuerzos(g, M8._carga_viva_en(
        g, vehiculo[1], vehiculo[2], vehiculo[3], L * k / n))
        ["pared_0_centro"][0] for k in range(n + 1))
    _, ll = M8.analizar_portico(g, {}, (vehiculo,))
    assert vieja < (1 - 0.2) * oraculo
    assert ll["pared_0_centro"][0] == pytest.approx(oraculo,
                                                    rel=TOL_GRILLA)


def test_las_posiciones_cubren_la_entrada_y_la_salida_de_cada_eje():
    L, n = 2.3, 24
    pos = M8.posiciones_de_la_carga_viva(L, n, 0.6, (0.0, 1.2))
    # la grilla de siempre esta entera dentro
    for k in range(n + 1):
        assert any(math.isclose(x, L * k / n, abs_tol=1e-12) for x in pos)
    assert min(pos) <= -(1.2 + 0.3) + 1e-12      # el ultimo eje entra
    assert max(pos) >= L + 0.3 - 1e-12           # el primero sale
    paso = L / n
    assert min(pos) > -(1.2 + 0.3) - paso
    assert max(pos) < L + 0.3 + paso


def test_las_abscisas_criticas_son_los_ejes_y_las_secciones_de_la_losa():
    g = _portico(2.0, 1.5, 0.30)
    L = g.ejes_x_m[-1]
    a = M8.abscisas_de_la_losa_superior(g)
    assert list(a) == sorted(a)
    # los dos ejes de pared y el centro de la losa superior
    for x in (0.0, L / 2, L):
        assert any(math.isclose(x, y, abs_tol=REL_ARITMETICA) for y in a)
    assert all(-REL_ARITMETICA <= y <= L + REL_ARITMETICA for y in a)
    # con cartela gana las abscisas donde se lee el cortante
    gc = GeometriaPortico(n_celdas=1, luz_libre_m=2.0, altura_libre_m=1.5,
                          t_losa_superior_m=0.30, t_losa_inferior_m=0.30,
                          t_pared_m=0.30, t_tabique_m=0.30, cartela_m=0.15)
    assert len(M8.abscisas_de_la_losa_superior(gc)) >= len(a)


# ===========================================================================
# 3. La reduccion de 3.11.7 solo en el M positivo (I8)
# ===========================================================================

_CENTRO_SUP = ("s", "m", 0.0, 0.30, "centro de la losa superior", True,
               False)


def test_la_reduccion_de_3_11_7_solo_toca_el_m_positivo():
    m_ev, m_eh = 40.0, -10.0         # el EH tracciona la cara exterior
    n_eh = -25.0
    por_caso = {M8.CASO_EV: {"s": (m_ev, 0.0, 0.0)},
                M8.CASO_EH: {"s": (m_eh, 0.0, n_eh)}}
    ll = {"s": (5.0, -3.0, 0.0, 0.0)}
    factores = {M8.CASO_EV: 1.3, M8.CASO_EH: 1.35}
    combo = ("prueba", M8.ESTADO_RESISTENCIA, factores, 1.75, True)
    (fila,) = M8._envolvente_de_la_combinacion(
        combo, por_caso, ll, (_CENTRO_SUP,)).values()
    r = _CN.REDUCCION_EMPUJE_3_11_7
    assert fila[0] == pytest.approx(1.3 * m_ev + 1.35 * r * m_eh + 1.75 * 5.0,
        rel=REL_ARITMETICA)
    assert fila[1] == pytest.approx(1.3 * m_ev + 1.35 * m_eh - 1.75 * 3.0,
        rel=REL_ARITMETICA)
    assert fila[3] == pytest.approx(1.35 * n_eh,
        rel=REL_ARITMETICA)
