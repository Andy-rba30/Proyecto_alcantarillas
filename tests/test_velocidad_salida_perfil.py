"""
tests/test_velocidad_salida_perfil.py
=====================================
VELOCIDAD-SALIDA-PERFIL (2026-12-05): con el criterio 'metodo_control_salida'
= perfil_hy8, la velocidad a la salida bajo control de ENTRADA sale del
perfil de la lamina en el barril, como en la opcion de perfiles de HY-8
(HDS-5 3.a ed., num. 3.5.3, pag. impresa 3.39): la S2 arranca en el critico
justo aguas abajo de la boca (num. 3.1.3, pag. impresa 3.2) y baja por paso
directo hasta la salida; vale el normal si lo alcanza antes y el TW si el
resalto queda dentro del barril. Hasta esta rama era Q/A(y_n) con n minimo.

Lo que fijan estas pruebas, sin dorados del programa:

  1. EL PASO DIRECTO contra un ORACULO INDEPENDIENTE: la ecuacion del flujo
     gradualmente variado en forma diferencial, dx/dy = (1 - Fr^2)/(S - Sf),
     integrada por cuadratura (scipy.integrate.quad) con la geometria del
     circulo y del rectangulo escrita aqui, no la del programa. El tirante en
     x = L de las dos ramas de n coincide, y la x desde la que la S2 va en
     el normal tambien (ya no depende del numero de escalones).
  2. LAS FRONTERAS: barril largo -> el normal (y la velocidad es EXACTAMENTE
     la de antes, V_erosion); resalto dentro -> el TW, o la seccion llena si
     el TW pasa la clave; S1 hasta la cara de entrada con TW sobre la clave
     -> seccion llena; sin S2 -> la seccion de salida de control de salida.
  3. LA REGLA DE DOBLE N declarada: la velocidad que se publica es la de la
     rama de n minimo y el tirante, el de la de n maximo, AUN cuando las dos
     ramas terminan distinto (en una banda de TW el resalto entra al barril
     con n maximo y no con n minimo); entonces la Fase 6 lo avisa.
  4. LOS CONSUMIDORES: V3 juzga la mayor del barril de la rama de n minimo
     (la S2 justo antes del resalto si queda dentro), la Fase 6 recibe la
     velocidad del perfil, y la memoria (paso 4.3b) imprime las dos ramas.
  5. EL VALOR DE ARCHIVO no cambia nada: sin perfil, la velocidad sigue
     siendo la del tirante normal de n minimo.

La comparacion con HY-8 (la corrida del autor) vive en
`tests/test_t11_validacion_externa.py`, junto a las demas.
"""

import math

import pytest

from src import criterios_adoptados as ca
from src.constantes_fisicas import G
from src.constantes_normativas import K_FRICCION_SI
from src.modelos import (ControlGobernante, FormaSeccion, FRONTERA_NORMAL,
                         FRONTERA_RECEPTOR, FRONTERA_RESALTO, FRONTERA_S2,
                         FRONTERA_SIN_S2, METODO_SALIDA_PERFIL,
                         SeccionCircular, SeccionRectangular, TipoMaterial)
from src.modulos import M4_control as M4
from src.modulos.M2_material import catalogo
from src.tolerancias import TOL_TIRANTE_NORMAL_ALCANZADO_M
from src.modulos import M5_verificaciones as M5
from src.modulos import M6_proteccion as M6
from tests.test_ext3_regimen_barril import _concreto

D = 0.90
B_MARCO = 1.20      # el marco 1.20 x 0.90 de C-01 del juego
# El oraculo y el paso directo resuelven la MISMA ecuacion por dos vias:
# cuadratura adaptativa contra 2000 escalones con interpolacion lineal.
# Medido: difieren en menos de 1e-6 relativo; se exige 1e-4.
REL_ORACULO = 1e-4
# Identidades de la propia formula (la misma aritmetica por otro camino).
REL_IDENTIDAD = 1e-12
# La x desde la que la S2 va en el normal: la primera ESTACION de la
# escalera a menos de TOL_TIRANTE_NORMAL_ALCANZADO_M de su ultimo escalon,
# contra la x del oraculo a esa distancia de la asintota. Medido en ocho
# ramas (cuatro barriles, dos n): de 0.3 % a 1.9 % por debajo --la estacion
# cae entre dos escalones y el ultimo escalon queda una fraccion de escalon
# sobre la asintota--; se exige 3 %. Con la x del ULTIMO escalon (la de
# antes) la diferencia era de decenas de por ciento y crecia con los
# escalones.
REL_X_NORMAL = 0.03

# Los tres puntos de la corrida de HY-8 del autor (Q, S, L, TW), que son
# DATOS DE PRUEBA (`tests/fixtures/juego_validacion_integral.py`).
A01 = (1.167, 0.006, 18.467, 0.300)
A02 = (0.480, 0.008, 18.176, 0.300)
B01 = (0.095, 0.010, 18.384, 0.300)


@pytest.fixture
def perfil():
    """Declara el perfil como metodo; el autouse de conftest lo repone."""
    ca.establecer_valor_dinamico("metodo_control_salida", METODO_SALIDA_PERFIL)


def _resolver(Q, S, L, TW, d=D):
    return M4.resolver_control(seccion=SeccionCircular(d), Q=Q, S=S, L=L,
                               TW=TW, material=_concreto())


# ---------------------------------------------------------------------------
# El oraculo: el circulo y el flujo gradualmente variado, escritos aqui
# ---------------------------------------------------------------------------

def _circulo(y, d=D):
    """(A, P, T) de un circulo de diametro d al tirante y."""
    theta = 2 * math.acos(1 - 2 * y / d)
    return (d * d / 8 * (theta - math.sin(theta)), d * theta / 2,
            2 * math.sqrt(y * (d - y)))


def _rectangulo(y, b=B_MARCO):
    """(A, P, T) de un rectangulo de ancho b al tirante y (lamina libre)."""
    return b * y, b + 2 * y, b


def _sf(y, Q, n, geom=_circulo):
    """La Ec. 3.7 del HDS-5: Sf = Ku·n²·V²/(R^(4/3)·2g)."""
    A, P, _ = geom(y)
    return K_FRICCION_SI * n * n * (Q / A) ** 2 / ((A / P) ** (4 / 3) * 2 * G)


def _x_desde_la_entrada(y, Q, S, n, y_c, geom=_circulo):
    """x(y) de la S2 que arranca en y_c: x = integral de y_c a y de
    (1 - Fr²)/(S - Sf) dy, con Fr² = Q²T/(gA³)."""
    from scipy.integrate import quad

    def dx_dy(yy):
        A, _, T = geom(yy)
        return (1 - Q * Q * T / (G * A ** 3)) / (S - _sf(yy, Q, n, geom))
    return -quad(dx_dy, y, y_c, limit=200)[0]


def _criticos_del_oraculo(Q, S, n, geom=_circulo, altura=D):
    """(y_c, y_asintota): el de Fr = 1 y el de Sf = S de la Ec. 3.7."""
    from scipy.optimize import brentq
    y_c = brentq(lambda y: Q * Q * geom(y)[2] / (G * geom(y)[0] ** 3) - 1,
                 1e-4, altura - 1e-6)
    return y_c, brentq(lambda y: _sf(y, Q, n, geom) - S, 1e-4, y_c)


def _tirante_del_oraculo(Q, S, L, n, geom=_circulo, altura=D):
    """El tirante de la S2 en x = L, o el de Sf = S si no lo alcanza."""
    from scipy.optimize import brentq
    y_c, y_n = _criticos_del_oraculo(Q, S, n, geom, altura)
    return brentq(lambda y: _x_desde_la_entrada(y, Q, S, n, y_c, geom) - L,
                  y_n * (1 + 1e-9), y_c * (1 - 1e-9))


def _marco():
    return catalogo(TipoMaterial.CONCRETO_REFORZADO,
                    forma=FormaSeccion.RECTANGULAR)


@pytest.mark.parametrize("Q, S, L", [A01[:3], A02[:3], (0.30, 0.010, 10.0),
                                     (0.80, 0.020, 25.0)])
def test_el_paso_directo_coincide_con_la_cuadratura_en_las_dos_ramas(
        perfil, Q, S, L):
    r = _resolver(Q, S, L, 0.0)
    assert r.control_gobernante is ControlGobernante.ENTRADA
    p = r.salida_por_el_perfil
    for rama in (p.diseno, p.registro):
        assert rama.frontera == FRONTERA_S2
        assert rama.y_salida_m == pytest.approx(
            _tirante_del_oraculo(Q, S, L, rama.n), rel=REL_ORACULO)
        A, _, _ = _circulo(rama.y_salida_m)
        assert rama.V_salida_m_s == pytest.approx(Q / A, rel=REL_ORACULO)


@pytest.mark.parametrize("Q, S, L", [(0.85, 0.010, 20.0), (0.85, 0.020, 15.0),
                                     (1.20, 0.015, 10.0)])
def test_en_un_marco_el_paso_directo_coincide_con_la_cuadratura(
        perfil, Q, S, L):
    """La misma S2 en el marco 1.20 x 0.90 (la otra rama de `geometria_en`):
    el oraculo lleva su propio rectangulo."""
    r = M4.resolver_control(seccion=SeccionRectangular(B_MARCO, D), Q=Q, S=S,
                            L=L, TW=0.0, material=_marco())
    assert r.control_gobernante is ControlGobernante.ENTRADA
    p = r.salida_por_el_perfil
    for rama in (p.diseno, p.registro):
        assert rama.frontera == FRONTERA_S2
        assert rama.y_salida_m == pytest.approx(
            _tirante_del_oraculo(Q, S, L, rama.n, _rectangulo),
            rel=REL_ORACULO)
        assert rama.V_salida_m_s == pytest.approx(
            Q / (B_MARCO * rama.y_salida_m), rel=REL_ORACULO)
    assert r.V_salida.valor == p.diseno.V_salida_m_s


# ---------------------------------------------------------------------------
# La regla de doble n y lo que se publica
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("caso", [A01, A02])
def test_se_publica_la_velocidad_de_n_min_y_el_tirante_de_n_max(perfil, caso):
    r = _resolver(*caso)
    p = r.salida_por_el_perfil
    material = _concreto()
    assert (p.diseno.n, p.registro.n) == (material.n_min, material.n_max)
    assert r.V_salida.valor == p.diseno.V_salida_m_s
    assert r.y_salida_m == p.registro.y_salida_m
    # La S2 baja desde el critico hacia el normal de su n y no lo cruza.
    for rama in (p.diseno, p.registro):
        assert rama.y_normal_m < rama.y_salida_m < r.y_critico
    # n minimo: mas velocidad que n maximo, y nunca mas que el normal de n
    # minimo, que la S2 alcanza solo en el limite.
    assert p.registro.V_salida_m_s < p.diseno.V_salida_m_s < r.V_erosion
    assert "perfil_hy8" in r.V_salida.procedencia
    assert "HDS-5 3.a ed. num. 3.5.3" in r.V_salida.procedencia


def test_con_el_valor_de_archivo_la_velocidad_sigue_siendo_la_del_normal():
    r = _resolver(*A01)
    assert r.salida_por_el_perfil is None
    assert r.V_salida.valor == r.V_erosion
    assert r.y_salida_m == r.y_normal


def test_bajo_control_de_salida_no_hay_perfil_de_entrada(perfil):
    """C-01 del juego (control de salida) y un barril subcritico: la pieza
    no se arma y la velocidad es la de la seccion de salida de siempre."""
    r = _resolver(0.30, 0.001, 20.0, 0.30)
    assert r.control_gobernante is ControlGobernante.SALIDA
    assert r.salida_por_el_perfil is None


# ---------------------------------------------------------------------------
# Las fronteras
# ---------------------------------------------------------------------------

def test_en_un_barril_largo_vale_el_normal_y_la_velocidad_de_siempre(perfil):
    Q, S, _, TW = A01
    r = _resolver(Q, S, 500.0, TW)
    p = r.salida_por_el_perfil
    assert p.diseno.frontera == FRONTERA_NORMAL
    assert p.registro.frontera == FRONTERA_NORMAL
    # Es EXACTAMENTE la regla de la pag. impresa 3.24 con n minimo.
    assert r.V_salida.valor == pytest.approx(r.V_erosion, rel=REL_IDENTIDAD)
    assert r.y_salida_m == pytest.approx(r.y_normal, rel=REL_IDENTIDAD)
    # La x desde la que va en el normal es la del oraculo a la tolerancia de
    # presentacion de la asintota, no la del ultimo escalon.
    for rama in (p.diseno, p.registro):
        y_c, y_a = _criticos_del_oraculo(Q, S, rama.n)
        x_oraculo = _x_desde_la_entrada(y_a + TOL_TIRANTE_NORMAL_ALCANZADO_M,
                                        Q, S, rama.n, y_c)
        assert rama.x_normal_m == pytest.approx(x_oraculo, rel=REL_X_NORMAL)


def test_con_el_resalto_dentro_la_salida_va_al_TW_y_V3_lee_la_S2(perfil):
    """B-01 del juego: HY-8 lo clasifica 1-JS1t (resalto en el barril, S1
    hasta el receptor) e imprime Q/A(TW)."""
    Q, S, L, TW = B01
    r = _resolver(Q, S, L, TW)
    assert r.control_gobernante is ControlGobernante.ENTRADA
    p = r.salida_por_el_perfil
    A_TW, _, _ = _circulo(TW)
    for rama in (p.diseno, p.registro):
        assert rama.frontera == FRONTERA_RESALTO
        assert rama.y_salida_m == TW
        assert rama.V_salida_m_s == pytest.approx(Q / A_TW, rel=REL_ORACULO)
        assert 0 < rama.x_resalto_desde_salida_m < L
        assert rama.V_max_m_s > rama.V_salida_m_s
    # La rama de n maximo es la del resalto que M4 ya situo para V1 y V2.
    assert p.registro.x_resalto_desde_salida_m == \
        r.resalto.x_desde_salida_m
    assert p.registro.V_max_m_s == r.resalto.V1_m_s
    # Con n minimo la S2 baja mas: el resalto queda mas cerca de la salida.
    assert p.diseno.x_resalto_desde_salida_m < \
        p.registro.x_resalto_desde_salida_m
    # V3 juzga la mayor del barril de n minimo: la S2 justo antes del
    # resalto, y no la de la salida ni la del normal.
    v3 = M5._velocidad_de_v3(r)
    assert v3.valor == p.diseno.V_max_m_s
    assert p.diseno.V_salida_m_s < v3.valor < r.V_erosion


def test_con_el_TW_sobre_la_clave_y_la_S1_en_la_entrada_la_salida_va_llena(
        perfil):
    r = _resolver(1.6, 0.010, 6.0, 0.95)
    assert r.control_gobernante is ControlGobernante.ENTRADA
    p = r.salida_por_el_perfil
    for rama in (p.diseno, p.registro):
        assert rama.frontera == FRONTERA_RECEPTOR
        assert rama.y_salida_m == D
        assert rama.V_salida_m_s == pytest.approx(1.6 / (math.pi * D * D / 4),
                                                  rel=REL_IDENTIDAD)


# ---------------------------------------------------------------------------
# Las dos ramas de n terminan DISTINTO (hallazgo 2 de la auditoria en frio)
# ---------------------------------------------------------------------------
# (Q, S, L, TW, frontera de n minimo, frontera de n maximo). Medidos con el
# Ø 0.90 m de concreto del juego, todos bajo control de ENTRADA.
MIXTOS = [
    (0.300, 0.010, 18.0, 0.40, FRONTERA_S2, FRONTERA_RESALTO),
    (1.200, 0.040, 30.0, 1.05, FRONTERA_S2, FRONTERA_RESALTO),
    (0.095, 0.050, 60.0, 0.30, FRONTERA_NORMAL, FRONTERA_RESALTO),
    (1.500, 0.0069, 0.5, 0.00, FRONTERA_S2, FRONTERA_SIN_S2),
]


@pytest.mark.parametrize("Q, S, L, TW, f_min, f_max", MIXTOS)
def test_con_ramas_distintas_se_publica_la_velocidad_de_una_y_el_tirante_de_la_otra(
        perfil, Q, S, L, TW, f_min, f_max):
    """La convencion de VE2-B se mantiene: la velocidad de n minimo y el
    tirante de n maximo, aunque describan laminas distintas. Lo que cambia
    es que la Fase 6 lo dice en el punto, con el tirante de n minimo."""
    r = _resolver(Q, S, L, TW)
    assert r.control_gobernante is ControlGobernante.ENTRADA
    p = r.salida_por_el_perfil
    assert (p.diseno.frontera, p.registro.frontera) == (f_min, f_max)
    assert r.V_salida.valor == p.diseno.V_salida_m_s
    assert r.y_salida_m == p.registro.y_salida_m
    if f_max == FRONTERA_RESALTO:
        # La salida de n maximo va al TW, o llena si el TW pasa la clave.
        y = min(TW, D)
        A = math.pi * D * D / 4 if TW >= D else _circulo(TW)[0]
        assert p.registro.y_salida_m == y
        assert p.registro.V_salida_m_s == pytest.approx(Q / A,
                                                        rel=REL_ORACULO)
    if f_max == FRONTERA_SIN_S2:
        assert p.registro.y_salida_m == pytest.approx(r.y_critico,
                                                      rel=REL_IDENTIDAD)
    if f_min == FRONTERA_NORMAL:
        assert r.V_salida.valor == pytest.approx(r.V_erosion,
                                                 rel=REL_IDENTIDAD)
    aviso, = M6._aviso_ramas_de_salida_distintas(r)
    assert f"{p.diseno.y_salida_m:.3f}" in aviso
    assert f"{p.registro.y_salida_m:.3f}" in aviso
    assert "VE2-B" in aviso
    prot = M6.proteccion_salida(V=r.V_salida, resultado=r,
                                seccion=SeccionCircular(D))
    assert aviso in prot.avisos


def test_con_ramas_iguales_no_hay_aviso(perfil):
    r = _resolver(*A01)
    assert r.salida_por_el_perfil.diseno.frontera == \
        r.salida_por_el_perfil.registro.frontera
    assert M6._aviso_ramas_de_salida_distintas(r) == ()
    ca.quitar_valor_dinamico("metodo_control_salida")
    assert M6._aviso_ramas_de_salida_distintas(_resolver(*A01)) == ()


def test_sin_S2_la_salida_es_la_de_control_de_salida():
    """Con un barril de pendiente suave aun con n minimo no hay S2: la
    lamina es subcritica y la seccion de salida es min(D, max(TW, y_c)),
    la misma regla de control de salida (pieza aislada: con el concreto del
    juego no hay control de entrada en pendiente suave)."""
    Q, S, L, TW = 0.30, 0.001, 20.0, 0.0
    sec = SeccionCircular(D)
    material = _concreto()
    normal = M4.resolver_manning(seccion=sec, Q=Q, S=S, material=material)
    critico = M4.tirante_critico(Q, sec)
    assert normal.geometria_erosion.y > critico.y_c
    salida = M4.control_salida(Q=Q, seccion=sec, S=S, L=L, TW=TW,
                               n=material.n_max, ke=0.5, critico=critico)
    perfil = M4.perfil_lamina(Q_celda=Q, seccion=sec, S=S, L=L, TW=TW,
                              n=material.n_max, ke=salida.ke, critico=critico,
                              HW_aproximado=salida.HW,
                              metodo=METODO_SALIDA_PERFIL,
                              h_o_aproximado=salida.h_o)
    p = M4.salida_por_el_perfil(Q_celda=Q, seccion=sec, S=S, L=L, TW=TW,
                                material=material, critico=critico,
                                normal=normal, salida=salida, perfil=perfil,
                                resalto=None, resalto_dentro=False)
    for rama in (p.diseno, p.registro):
        assert rama.frontera == FRONTERA_SIN_S2
        assert rama.y_salida_m == pytest.approx(critico.y_c,
                                                rel=REL_IDENTIDAD)
    entrada = M4.velocidad_de_salida(
        Q_celda=Q, seccion=sec, TW=TW, critico=critico, normal=normal,
        control=ControlGobernante.ENTRADA, por_el_perfil=p)
    de_salida = M4.velocidad_de_salida(
        Q_celda=Q, seccion=sec, TW=TW, critico=critico, normal=normal,
        control=ControlGobernante.SALIDA)
    assert entrada.V_salida.valor == de_salida.V_salida.valor
    assert entrada.y_salida == de_salida.y_salida
    assert entrada.V_salida.procedencia.startswith("Bajo control de ENTRADA")
    # El dato de la rama sin S2 es la seccion de salida sin el borde, y la
    # memoria no lo rotula como «la que V3 juzga».
    magnitudes = {m.simbolo: m for m in M4._magnitudes_por_el_perfil(p, D)}
    assert "V3 juzga la mayor de las dos" in \
        magnitudes["V_max_n_min"].procedencia


# ---------------------------------------------------------------------------
# Los consumidores: V3, la Fase 6 y la memoria
# ---------------------------------------------------------------------------

def test_v3_sin_resalto_juzga_la_velocidad_de_salida_del_perfil(perfil):
    r = _resolver(*A01)
    v3 = M5._velocidad_de_v3(r)
    assert v3.simbolo == "V_max_perfil"
    assert v3.valor == r.V_salida.valor < r.V_erosion


def test_v3_con_el_valor_de_archivo_sigue_en_V_erosion():
    r = _resolver(*A01)
    v3 = M5._velocidad_de_v3(r)
    assert (v3.simbolo, v3.valor) == ("V_erosion", r.V_erosion)


def test_la_fase_6_recibe_la_velocidad_del_perfil(perfil):
    r = _resolver(*A01)
    sec = SeccionCircular(D)
    prot = M6.proteccion_salida(V=r.V_salida, resultado=r, seccion=sec)
    assert prot.d50_laushey == pytest.approx(
        M6.laushey_d50(V=r.V_salida.valor), rel=REL_IDENTIDAD)
    ca.quitar_valor_dinamico("metodo_control_salida")
    base = _resolver(*A01)
    prot_base = M6.proteccion_salida(V=base.V_salida, resultado=base,
                                     seccion=sec)
    # d50 crece con V²: la velocidad del perfil es menor y la piedra tambien.
    assert prot.d50_laushey / prot_base.d50_laushey == pytest.approx(
        (r.V_salida.valor / base.V_salida.valor) ** 2, rel=REL_IDENTIDAD)
    # La Ec. (10.5) del apron lee el tirante de la rama de n maximo y lo
    # dice: no es el normal.
    texto = M6._origen_del_tirante_de_salida(r)
    assert f"{r.y_salida_m:.3f}" in texto and "perfil" in texto
    assert M6._origen_del_tirante_de_salida(base) is None


def _paso_43b(r):
    return next(x for x in r.pasos if x.codigo == "4.3b")


def test_la_memoria_imprime_las_dos_ramas_solo_con_el_perfil(perfil):
    r = _resolver(*B01)
    paso = _paso_43b(r)
    simbolos = {m.simbolo: m for m in paso.sustitucion}
    p = r.salida_por_el_perfil
    assert simbolos["y_salida_n_min"].valor == p.diseno.y_salida_m
    assert simbolos["y_salida_n_max"].valor == p.registro.y_salida_m
    assert simbolos["V_salida_n_max"].valor == p.registro.V_salida_m_s
    assert simbolos["V_max_n_min"].valor == p.diseno.V_max_m_s
    assert "resalto queda DENTRO" in simbolos["y_salida_n_min"].procedencia
    assert set(M4.CITAS_POR_EL_PERFIL) <= set(paso.citas_textuales)
    assert paso.resultado is r.V_salida
    ca.quitar_valor_dinamico("metodo_control_salida")
    base = _paso_43b(_resolver(*B01))
    assert "y_salida_n_min" not in {m.simbolo for m in base.sustitucion}
    assert not set(M4.CITAS_POR_EL_PERFIL) & set(base.citas_textuales)
    assert M4.FORMULA_POR_EL_PERFIL not in base.formula
