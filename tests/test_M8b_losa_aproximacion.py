"""
--- losas de aproximacion (M8b) --- Las losas de aproximacion y las vigas de
borde que la losa portante exige (auditoria del 2026-12-06, decision 3).

  1. La carga movil sobre una viga de un tramo, contra las formulas
     cerradas (una carga, el tandem de Barre, la huella repartida).
  2. Las franjas: 4.6.2.3 (E1, E2) y 4.6.2.1.4b (borde), a mano en in y ft.
  3. El ORACULO A MANO de la losa de aproximacion (M_u, V_u, el acero de la
     flexion y el V_c de 5.7) y de la viga de borde (M_u+, M_u-, V_u).
  4. El cortante de la losa: 5.7 decide (la franja interior y la viga de
     borde con estribos, a mano; auditoria Fable 09/12, M-10) o el permiso
     de 5.12.2.1.
  5. El servicio: con la losa portante se diseñan y el aviso «el programa
     no las diseña» desaparece; sin ella nada cambia (sin fugas); y M12
     mide su concreto y su acero.
"""

import math
from dataclasses import replace
from types import SimpleNamespace

import pytest

from src import constantes_normativas as CN
from src import criterios_adoptados as ca
from src import servicio
from src.constantes_fisicas import KIP_EN_KN, PIE_EN_METROS
from src.modelos import (DatoInvalidoError, FormaSeccion, SeccionRectangular,
                         TipoDeVeredicto, TipoMaterial)
from src.modulos import M8_estructural as M8
from src.modulos import M8b_losa_aproximacion as M8b
from src.modulos import M9_cabezal as M9
from src.modulos import M12_metrados as M12
from src.modulos.M2_material import catalogo
from src.modulos.M9_cabezal._criterios import CRITERIO_GAMMA_CONCRETO
from src.tolerancias import DIVISIONES_HUELLA_DE_RUEDA
from tests.apoyo.criterios import declarados
from tests.fixtures.casos_patron import CP_FASE_8_ESTRUCTURAL as CP
from tests.test_ve5_portico_marco import DECLARACIONES_CAJON as _CAJON

# El marco de los tests del portico, con el incremento del despiece que M12
# pide para medir el acero.
DECLARACIONES_CAJON = dict(_CAJON, incremento_acero_por_despiece=0.10)

# Las formulas cerradas se comparan con la tolerancia de la aritmetica; la
# huella repartida, con la de su discretizacion (DIVISIONES_HUELLA_DE_RUEDA).
REL_CERRADA = 1e-9
REL_HUELLA = 2e-3
REL_ARMADO = 1e-6
# 4PL/27 sale de la grilla de posiciones (DIVISIONES_CARGA_MOVIL), no de la
# posicion exacta L/3.
REL_GRILLA = 1e-6
# El A_s de la cuadratica frente al de M9 (que la resuelve con sus propias
# constantes de bloque) y el V_c con 0.0316 √6.894757 frente al coeficiente
# SI del proyecto: coinciden en cuatro y tres cifras.
REL_AS_CUADRATICA = 1e-4
REL_VC_SI = 1e-3
PULG_EN_M = PIE_EN_METROS / 12
FUNDAMENTOS_M8B = {"F8.LOSA_APROXIMACION", "F8.LOSA_APROX_CORTANTE",
                   "F8.LOSA_APROX_QUIEBRE", "F8.VIGA_BORDE",
                   "F8.LOSA_APROX_BORDE"}
P_CAMION = 32.0 * KIP_EN_KN           # un eje del camion HL-93
P_TANDEM = 25.0 * KIP_EN_KN           # un eje del tandem
A_TANDEM = 4.0 * PIE_EN_METROS        # separacion de los ejes del tandem
A_CAMION = 14.0 * PIE_EN_METROS


# ===========================================================================
# 1. La carga movil
# ===========================================================================

@pytest.mark.parametrize("L", [1.8, 2.7, 4.0])
def test_una_carga_da_PL_4_4PL_27_y_P(L):
    P = 100.0
    assert M8b.momento_maximo_simple(((P, 0.0),), L) == pytest.approx(
        P * L / 4, rel=REL_CERRADA)
    assert M8b.momento_maximo_empotrado(((P, 0.0),), L) == pytest.approx(
        4 * P * L / 27, rel=REL_GRILLA)
    assert M8b.cortante_maximo_simple(((P, 0.0),), L) == pytest.approx(
        P, rel=REL_CERRADA)


@pytest.mark.parametrize("L", [2.7, 4.0])
def test_el_tandem_da_la_formula_de_barre(L):
    """Dos cargas P a 4 ft (a < 0.586 L): M = P (2L - a)^2 / (8L) y, en el
    apoyo, V = P [1 + (L - a)/L]."""
    ejes = M8b.ejes_tandem()
    assert M8b.momento_maximo_simple(ejes, L) == pytest.approx(
        P_TANDEM * (2 * L - A_TANDEM) ** 2 / (8 * L), rel=REL_CERRADA)
    assert M8b.cortante_maximo_simple(ejes, L) == pytest.approx(
        P_TANDEM * (1 + (L - A_TANDEM) / L), rel=REL_CERRADA)


def test_los_ejes_son_los_del_hl93():
    def plano(ejes):
        return [x for eje in ejes for x in eje]
    assert plano(M8b.ejes_camion()) == pytest.approx(
        [P_CAMION, 0.0, P_CAMION, A_CAMION], rel=REL_CERRADA)
    assert plano(M8b.ejes_tandem()) == pytest.approx(
        [P_TANDEM, 0.0, P_TANDEM, A_TANDEM], rel=REL_CERRADA)
    assert M8b.ruedas(M8b.ejes_tandem())[0][0] == pytest.approx(
        P_TANDEM / 2, rel=REL_CERRADA)


def test_con_mas_de_28_ft_de_luz_el_programa_se_detiene():
    from src.modelos import MetodoNoEvaluableError
    with pytest.raises(MetodoNoEvaluableError):
        M8b.exigir_luz_del_hl93(2 * A_CAMION + 0.01, "X")


@pytest.mark.parametrize("c", [0.30, 0.82])
def test_la_huella_centrada_da_P_2L_menos_c_sobre_8(c):
    """Una carga P repartida uniforme en c: M = P (2L - c)/8 en el centro y,
    con la huella empezando en la seccion x_c, V = P (L - x_c - c/2)/L."""
    P, L, x_c = 71.0, 1.8, 0.15
    h = M8b.huella(((P, 0.0),), c)
    assert sum(p for p, _a in h) == pytest.approx(P, rel=REL_CERRADA)
    assert M8b.momento_maximo_simple(h, L) == pytest.approx(
        P * (2 * L - c) / 8, rel=REL_HUELLA)
    # La primera de las n cargas va EN la seccion: la huella discreta
    # empieza medio tramo antes, c/(2n) (lado seguro).
    medio = c / (2 * DIVISIONES_HUELLA_DE_RUEDA)
    V = M8b.cortante_maximo_simple(h, L, x_c)
    assert V == pytest.approx(P * (L - x_c + medio - c / 2) / L,
                              rel=REL_CERRADA)
    assert V >= P * (L - x_c - c / 2) / L


def test_la_huella_rechaza_un_largo_no_positivo():
    with pytest.raises(DatoInvalidoError):
        M8b.huella(((1.0, 0.0),), 0.0)


# ===========================================================================
# 2. Las franjas
# ===========================================================================

def test_la_franja_de_las_losas_a_mano():
    """L = 2.7 m, W = 13.2 m: L1 = 8.858 ft, W1 = 30 ft con un carril y
    43.31 ft con varios, N_L = 3. E1 = 10 + 5 √(L1 W1) = 91.51 in gobierna
    frente a E2 = 84 + 1.44 √(L1 W1) = 112.2 in <= 12 W/N_L."""
    L_ft, W_ft = 2.7 / PIE_EN_METROS, 13.2 / PIE_EN_METROS
    E1 = 10.0 + 5.0 * math.sqrt(L_ft * min(W_ft, 30.0))
    N_L = int(W_ft / 12.0)
    E2 = min(84.0 + 1.44 * math.sqrt(L_ft * min(W_ft, 60.0)),
             12.0 * W_ft / N_L)
    fr = M8b.franja_de_losas(luz_m=2.7, ancho_m=13.2)
    assert fr["N_L"] == N_L == 3
    assert fr["E1"] == pytest.approx(E1 * PULG_EN_M, rel=REL_CERRADA)
    assert fr["E2"] == pytest.approx(E2 * PULG_EN_M, rel=REL_CERRADA)
    assert fr["E"] == pytest.approx(min(E1, E2) * PULG_EN_M, rel=REL_CERRADA)
    # El borde, sin barrera: min(12 + E/4, E/2, 72) in.
    E = fr["E"] / PULG_EN_M
    assert M8b.franja_del_borde(fr["E"]) == pytest.approx(
        min(12.0 + E / 4, E / 2, 72.0) * PULG_EN_M, rel=REL_CERRADA)


def test_con_un_solo_carril_no_hay_E2():
    fr = M8b.franja_de_losas(luz_m=2.7, ancho_m=6.0)
    assert fr["N_L"] == 1 and fr["E2"] is None
    assert fr["E"] == pytest.approx(fr["E1"], rel=REL_CERRADA)


def test_la_franja_del_marco_es_la_de_4_6_2_10_2():
    S = 1.5
    assert M8b.franja_del_marco(S) == pytest.approx(
        (96.0 + 1.44 * S / PIE_EN_METROS) * PULG_EN_M, rel=REL_CERRADA)


# ===========================================================================
# 3. El oraculo a mano
# ===========================================================================

@pytest.fixture
def portante():
    a01 = CP["punto_A01"]()
    return replace(a01, opciones=replace(a01.opciones, losa_portante=True))


def _portico(punto):
    with declarados(DECLARACIONES_CAJON):
        marco = catalogo(TipoMaterial.CONCRETO_REFORZADO,
                         forma=FormaSeccion.RECTANGULAR)
        return M8.disenar_portico(punto=punto, material=marco,
                                  seccion=SeccionRectangular(B=2.0, H=1.5),
                                  altura_relleno=-0.05)


def _pesos():
    gamma_c = ca.valor(CRITERIO_GAMMA_CONCRETO)
    _g, gamma_p, _p = M8.pesos_especificos_de_carga(piso_tubo_concreto=False)
    return gamma_c, gamma_p


def _vc_simplificado(fc, d_v):
    """V_c = 0.0316 beta √f'c b d_v (ksi, in) con beta = 2.0, por metro,
    en kN/m: 0.0316 √(ksi en MPa) = 0.0830 en MPa."""
    coef = 0.0316 * math.sqrt(6.894757)
    return coef * 2.0 * math.sqrt(fc) * 1000.0 * d_v      # MPa·m·m -> kN/m


def test_oraculo_de_la_losa_de_aproximacion(portante):
    """La losa de 3.0 m con 0.30 m de apoyo (L = 2.7 m) bajo 0.70 m de
    relleno, en la plataforma de A-01 (W = 9.6 m). A mano:

      camion  M = P L/4 (un eje: 14 ft > L)       V = P
      tandem  M = P (2L - a)^2/(8L)               V = P [1 + (L - a)/L]
      carril  w L^2/8 y w L/2, w = 0.64 klf
      interior m = [1.33 M_veh + M_w]/E, borde m = 1.2 [1.33 M_veh/2 +
      (b_e/10 ft) M_w]/b_e; M_u = eta [1.25 M_DC + 1.50 M_DW + 1.75 m]

    La reaccion es la del eje del apoyo; el cortante, el de la franja
    interior en la cara, a x = 0.15 m (5.7.3.2):
      camion  V(x) = P (L - x)/L    tandem  V(x) = P [(L - x) + (L - x - a)]/L
      carril  V(x) = w (L - x)^2/(2L)
    """
    H, longitud, apoyo = 0.70, 3.0, 0.30
    L = longitud - apoyo
    W = portante.ancho_plataforma
    with declarados(DECLARACIONES_CAJON):
        losa, pasos, ver, _av = M8b.disenar_losa_aproximacion(
            punto=portante, relleno_m=H, t_pared_m=0.20)
        gamma_c, gamma_p = _pesos()
        eta, g_ll = M8._eta(), M8._gamma_ll()
        mat = M9.materiales_del_armado()
    M_veh = max(P_CAMION * L / 4,
                P_TANDEM * (2 * L - A_TANDEM) ** 2 / (8 * L))
    V_veh = max(P_CAMION, P_TANDEM * (1 + (L - A_TANDEM) / L))
    w = 0.64 * KIP_EN_KN / PIE_EN_METROS
    E = M8b.franja_de_losas(luz_m=L, ancho_m=W)["E"]
    b_e = min(M8b.franja_del_borde(E), W / 2)
    trib = min(b_e, 10.0 * PIE_EN_METROS) / (10.0 * PIE_EN_METROS)
    m_ll = max((1.33 * M_veh + w * L ** 2 / 8) / E,
               1.2 * (1.33 * M_veh / 2 + trib * w * L ** 2 / 8) / b_e)
    v_ll = max((1.33 * V_veh + w * L / 2) / E,
               1.2 * (1.33 * V_veh / 2 + trib * w * L / 2) / b_e)
    t = losa.espesor_m
    M_u = eta * (1.25 * gamma_c * t * L ** 2 / 8
                 + 1.50 * gamma_p * (H - t) * L ** 2 / 8 + g_ll * m_ll)
    w_u = 1.25 * gamma_c * t + 1.50 * gamma_p * (H - t)
    R_u = eta * (w_u * L / 2 + g_ll * v_ll)
    x = apoyo / 2
    V_x = max(P_CAMION * (L - x) / L,
              P_TANDEM * ((L - x) + (L - x - A_TANDEM)) / L)
    W_x = w * (L - x) ** 2 / (2 * L)
    v_int = (1.33 * V_x + W_x) / E
    v_bor = 1.2 * (1.33 * V_x / 2 + trib * W_x) / b_e
    V_u = eta * (w_u * (L / 2 - x) + g_ll * v_int)
    V_borde = eta * (w_u * (L / 2 - x) + g_ll * v_bor)
    assert losa.luz_m == pytest.approx(L, rel=REL_CERRADA)
    assert losa.M_u == pytest.approx(M_u, rel=REL_CERRADA)
    assert losa.V_u == pytest.approx(V_u, rel=REL_CERRADA)
    assert losa.reaccion_u_kn_m == pytest.approx(R_u, rel=REL_CERRADA)
    assert losa.borde.V_u == pytest.approx(V_borde, rel=REL_CERRADA)
    assert losa.borde.ancho_m == pytest.approx(b_e, rel=REL_CERRADA)
    # Flexion: el acero que pide M_u, de M_u/phi = A_s f_y (d - a/2) con
    # a = A_s f_y/(0.85 f'c b), por metro.
    a = losa.armado
    phi = a.rige_flexion.phi_flexion
    fc, fy, d = mat["fc"], mat["fy"], a.d
    k = 0.85 * fc * 1000.0                  # kN/m2 por m de ancho, x 1000
    Mn = M_u / phi                          # kN·m/m
    # A_s fy (d - A_s fy/(2 k)) = Mn  ->  A_s fy = k d - √((k d)^2 - 2 k Mn)
    T = k * d - math.sqrt((k * d) ** 2 - 2 * k * Mn)     # kN/m
    As_req = T / (fy * 1000.0) * 1e6                      # mm2/m
    assert a.As_resistencia == pytest.approx(As_req, rel=REL_AS_CUADRATICA)
    assert a.As_adoptado >= As_req * (1 - REL_ARMADO)
    # Cortante: el simplificado de 5.7.3.4.1 (t < 16 in), beta = 2.0.
    assert t < 16.0 * PULG_EN_M
    assert a.V_c == pytest.approx(_vc_simplificado(fc, a.d_v), rel=REL_VC_SI)
    assert a.V_r == pytest.approx(a.rige_cortante.phi_corte * a.V_c,
                                  rel=REL_ARMADO)
    # El quiebre angular y los apoyos.
    assert losa.quiebre_rad == pytest.approx(
        ca.valor(M8b.CRITERIO_ASENTAMIENTO) / L, rel=REL_CERRADA)
    assert losa.presion_relleno_kpa == pytest.approx(
        losa.reaccion_s_kn_m / apoyo, rel=REL_CERRADA)
    codigos = [p.codigo for p in pasos]
    assert codigos[0] == M8b.CODIGO_PASO_LOSA_CARGAS
    assert {M8b.CODIGO_PASO_LOSA_CORTANTE, M8b.CODIGO_PASO_LOSA_REPARTO,
            M8b.CODIGO_PASO_LOSA_APOYOS, M8b.CODIGO_QUIEBRE} <= set(codigos)
    assert any(v.codigo == M8b.CODIGO_QUIEBRE for v in ver)


def _patch_v(P, c, l, inicio):
    """Reaccion izquierda de una carga P repartida en c desde `inicio`,
    con la parte que cae fuera de [0, l] descontada."""
    fin = min(inicio + c, l)
    if fin <= inicio:
        return 0.0
    q = P / c
    largo = fin - inicio
    centro = inicio + largo / 2
    return q * largo * (l - centro) / l


def test_oraculo_de_la_viga_de_borde(portante):
    """El marco 2.00 x 1.50 de A-01 (canto 0.20 m, l = 2.20 m entre ejes)
    bajo 0.45 m hasta la rasante. A mano, con la rueda repartida en E_span =
    L_T + 1.15 H (4.6.2.10.2-2):

      M+ camion = P (2l - c)/8                         (huella centrada)
      V  camion = P (l - x_c - c/2)/l, x_c = t_p/2     (desde la cara)
      M_u+ = eta [1.25 w_DC l^2/8 + 1.50 w_DW l^2/8 + 1.75 (1.33)(1.2) M]/b_e
    """
    H = 0.45
    por = _portico(portante)
    g = por.geometria
    with declarados(DECLARACIONES_CAJON):
        viga, pasos, _v, _a = M8b.disenar_viga_de_borde(
            punto=portante, geometria=g, relleno_m=H)
        gamma_c, gamma_p = _pesos()
        eta, g_ll = M8._eta(), M8._gamma_ll()
    l = g.ejes_x_m[1] - g.ejes_x_m[0]
    t, t_p = g.t_losa_superior_m, g.t_pared_m
    c = CN.LARGO_NEUMATICO_M + 1.15 * H
    assert CN.LARGO_NEUMATICO_M == pytest.approx(10.0 * PULG_EN_M,
                                                 rel=REL_CERRADA)
    E = (96.0 + 1.44 * g.luz_libre_m / PIE_EN_METROS) * PULG_EN_M
    E_in = E / PULG_EN_M
    b_e = min(12.0 + E_in / 4, E_in / 2, 72.0) * PULG_EN_M
    x_c = t_p / 2
    # La huella discreta empieza medio tramo antes de la cara (lado seguro).
    x_h = x_c - c / (2 * DIVISIONES_HUELLA_DE_RUEDA)
    rueda_c, rueda_t = P_CAMION / 2, P_TANDEM / 2
    M_camion = rueda_c * (2 * l - c) / 8
    V_camion = _patch_v(rueda_c, c, l, x_h)
    V_tandem = (_patch_v(rueda_t, c, l, x_h)
                + _patch_v(rueda_t, c, l, x_h + A_TANDEM))
    V_rueda = max(V_camion, V_tandem)
    M_rueda = M8b.momento_maximo_simple(
        M8b.huella(M8b.ruedas(M8b.ejes_camion()), c), l)
    assert M_rueda == pytest.approx(M_camion, rel=REL_HUELLA)
    k = 1.33 * 1.2
    w_dc, w_dw = gamma_c * t * b_e, gamma_p * H * b_e
    M_pos = M8b.momento_maximo_simple(
        M8b.huella(M8b.ruedas(M8b.ejes_tandem()), c), l)
    M_ll = max(M_camion, M_pos)
    M_u = eta * (1.25 * w_dc * l ** 2 / 8 + 1.50 * w_dw * l ** 2 / 8
                 + g_ll * k * M_ll) / b_e
    V_u = eta * (1.25 * w_dc * (l / 2 - x_c) + 1.50 * w_dw * (l / 2 - x_c)
                 + g_ll * k * V_rueda) / b_e
    assert viga.ancho_m == pytest.approx(b_e, rel=REL_CERRADA)
    assert viga.luz_m == pytest.approx(l, rel=REL_CERRADA)
    assert viga.M_u_positivo == pytest.approx(M_u, rel=REL_HUELLA)
    assert viga.V_u == pytest.approx(V_u, rel=REL_HUELLA)
    assert viga.M_u_negativo < viga.M_u_positivo
    assert pasos[0].codigo == M8b.CODIGO_PASO_VIGA_BORDE
    assert {a.clave for a in (viga.armado_positivo, viga.armado_negativo)} \
        == {f"{M8b.SECCION_VIGA_BORDE_CENTRO}.{M8b.CARA_INTERIOR}",
            f"{M8b.SECCION_VIGA_BORDE_APOYO}.{M8b.CARA_EXTERIOR}"}


def test_con_2_ft_o_mas_no_hay_viga_de_borde(portante):
    por = _portico(portante)
    with declarados(DECLARACIONES_CAJON):
        d = M8b.disenar_losa_portante(punto=portante, portico=por,
                                      relleno_m=0.70)
    assert d.viga_borde is None
    (p,) = [p for p in d.pasos if p.codigo == M8b.CODIGO_PASO_VIGA_BORDE]
    assert p.veredicto.tipo is TipoDeVeredicto.SIN_VEREDICTO
    assert "no se requiere" in p.que
    assert M8b.requiere_viga_de_borde(0.60)
    assert not M8b.requiere_viga_de_borde(0.61)


# ===========================================================================
# 4. El cortante de la losa: 5.12.2.1 o 5.7
# ===========================================================================

def _a2(losa):
    return next(v for v in losa.armado.verificaciones
                if v.codigo.startswith("A2."))


CON_EL_PERMISO = dict(DECLARACIONES_CAJON,
                      cortante_losa_aproximacion=M8b.CORTANTE_POR_MOMENTO)


def test_con_el_permiso_de_5_12_2_1_A2_informa(portante):
    with declarados(CON_EL_PERMISO):
        losa, pasos, ver, _a = M8b.disenar_losa_aproximacion(
            punto=portante, relleno_m=0.70, t_pared_m=0.20)
    a2 = _a2(losa)
    assert a2.cumple
    if a2.valor_obtenido > a2.valor_admisible:
        assert a2.paso.veredicto.tipo is TipoDeVeredicto.INDICADOR
        assert "5.12.2.1" in a2.paso.veredicto.explicacion
    assert losa.cumple_armado and all(v.cumple for v in ver)
    assert losa.borde is None       # el permiso no la diseña
    (p,) = [p for p in pasos if p.codigo == M8b.CODIGO_PASO_LOSA_CORTANTE]
    assert p.formula_cita_id == "AASHTO_LRFD_9.5.12.2.1#CORTANTE"


def test_con_verificar_5_7_el_cortante_decide(portante):
    """Sin el permiso, A2 decide el espesor: sale mas grueso o no cumple."""
    with declarados(CON_EL_PERMISO):
        con, *_ = M8b.disenar_losa_aproximacion(
            punto=portante, relleno_m=0.70, t_pared_m=0.20)
    with declarados(dict(DECLARACIONES_CAJON,
                         cortante_losa_aproximacion=M8b.CORTANTE_5_7)):
        sin, *_ = M8b.disenar_losa_aproximacion(
            punto=portante, relleno_m=0.70, t_pared_m=0.20)
    a2 = _a2(sin)
    assert a2.paso.veredicto.tipo is not TipoDeVeredicto.INDICADOR
    assert sin.espesor_m >= con.espesor_m
    assert a2.cumple or not sin.cumple_armado
    assert sin.borde is not None


# --- auditoria Fable 09/12 (M-10) --- la viga de borde con estribos
D_ESTRIBO, A_ESTRIBO = 0.0095, 71.0       # Ø 3/8": m y mm2


@pytest.mark.parametrize("V_u", [150.0, 260.0, 300.0, 420.0])
def test_oraculo_de_los_estribos_de_la_viga_de_borde(portante, V_u):
    """A mano, con el armado de la losa y una franja de 0.90 m:

      d_b = d - 9.5 mm;  V_c = 0.0316·√6.895·2·√f'c·d_v
      s_max = 0.8 d_v (v_u < 0.125 f'c);  ramas = ceil((0.90 - 2 rec)/s_max)+1
      A_v/s = ramas·71/(s·0.90) >= max[(V_u/0.9 - V_c)/(f_y d_v),
                                       0.083 √f'c/f_y]
      V_r = 0.9 (V_c + A_v/s f_y d_v)
    """
    b = 0.90
    with declarados(DECLARACIONES_CAJON):
        losa, *_ = M8b.disenar_losa_aproximacion(
            punto=portante, relleno_m=0.70, t_pared_m=0.20)
        mat = M9.materiales_del_armado()
        borde = M8b.disenar_borde_de_la_losa(
            armado=losa.armado, M_u=100.0, M_s=60.0, V_u=V_u, ancho_m=b)
        catalogo = M9.catalogo_de_barras()
    fc, fy, rec = mat["fc"], mat["fy"], losa.armado.recubrimiento_mm / 1000
    As = losa.armado.barra.As_provisto
    d = losa.armado.d - D_ESTRIBO
    a = As * fy / (0.85 * fc * 1000.0) / 1000.0          # m
    d_v = min(max(d - a / 2, 0.9 * d, 0.72 * losa.espesor_m), d)
    V_c = _vc_simplificado(fc, d_v)
    assert borde.d_m == pytest.approx(d, rel=REL_CERRADA)
    assert borde.V_c == pytest.approx(V_c, rel=REL_VC_SI)
    assert V_u / (0.9 * d_v) < 0.125 * fc * 1000.0
    s_max = 0.8 * d_v
    ramas = math.ceil((b - 2 * rec) / s_max) + 1
    Av_min = 0.0316 * math.sqrt(6.894757) * math.sqrt(fc) / fy * 1e6
    Av_req = max(0.0, V_u / 0.9 - V_c) / (fy * 1000.0 * d_v) * 1e6
    s = max(x for x in catalogo["espaciamientos"] if x <= s_max
            and ramas * A_ESTRIBO / (x * b) >= max(Av_req, Av_min))
    assert (borde.barra, borde.ramas, borde.espaciamiento_m) == (
        "3/8", ramas, s)
    assert borde.separacion_ramas_m <= s_max
    Av = ramas * A_ESTRIBO / (s * b)
    assert borde.Av_s == pytest.approx(Av, rel=REL_CERRADA)
    assert borde.V_r == pytest.approx(
        0.9 * (V_c + Av / 1e6 * fy * 1000.0 * d_v), rel=REL_VC_SI)
    assert borde.M_r == pytest.approx(
        0.9 * As / 1e6 * fy * 1000.0 * (d - a / 2), rel=REL_ARMADO)
    assert borde.cumple and {v.codigo.split(".")[0]
                             for v in borde.verificaciones} == {"A1", "A2",
                                                                "A6"}


def test_el_borde_sin_demanda_no_lleva_estribos_y_el_exceso_no_cumple(
        portante):
    with declarados(DECLARACIONES_CAJON):
        losa, *_ = M8b.disenar_losa_aproximacion(
            punto=portante, relleno_m=0.70, t_pared_m=0.20)

        def borde(V_u, M_u=10.0):
            return M8b.disenar_borde_de_la_losa(
                armado=losa.armado, M_u=M_u, M_s=5.0, V_u=V_u, ancho_m=0.90)
        sin = borde(0.4 * 0.9 * losa.armado.V_c)
        assert sin.estribos == "" and sin.cumple and not sin.V_s
        # 0.25 f'c d_v es el techo de V_n: ningun estribo lo pasa.
        mucho = borde(0.3 * 1000.0 * 21.0)
        assert not mucho.cumple
        (a1,) = [v for v in borde(10.0, M_u=1e4).verificaciones
                 if v.codigo.startswith("A1.")]
        assert not a1.cumple


def test_si_el_estribo_deja_corta_la_barra_el_borde_lleva_la_siguiente(
        portante):
    """El momento que la barra de la losa resiste justo con su peralte no lo
    resiste con 9.5 mm menos: la viga de borde sube de barra, y M12 mide lo
    que pesa de mas."""
    with declarados(DECLARACIONES_CAJON):
        losa, *_ = M8b.disenar_losa_aproximacion(
            punto=portante, relleno_m=0.70, t_pared_m=0.20)
        a = losa.armado
        borde = M8b.disenar_borde_de_la_losa(
            armado=a, M_u=a.M_r, M_s=10.0, V_u=300.0, ancho_m=0.90)
    assert borde.barra_principal.As_provisto > a.barra.As_provisto
    assert borde.barra_principal.espaciamiento <= a.barra.espaciamiento
    assert borde.M_u <= borde.M_r and borde.cumple
    por = _portico(portante)
    with declarados(DECLARACIONES_CAJON):
        d = M8b.disenar_losa_portante(punto=portante, portico=por,
                                      relleno_m=0.70)

        def acero(b):
            (r,) = [r for r in M12.renglones_losa_portante(
                losa_portante=replace(d, losa=replace(d.losa, borde=b)),
                portico=por) if r.rubro == M12.RUBRO_ACERO]
            return r.cantidad
        lo = d.losa
        mas = replace(lo.borde, barra_principal=borde.barra_principal)
        igual = replace(lo.borde, barra_principal=lo.armado.barra)
        kg = CN.PESO_BARRA_KG_M_EG2013
        largo = lo.longitud_m - 2 * lo.armado.recubrimiento_mm / 1000
        extra = 2 * 2 * lo.borde.ancho_m * largo * (
            kg[borde.barra_principal.designacion]
            / borde.barra_principal.espaciamiento
            - kg[lo.armado.barra.designacion] / lo.armado.barra.espaciamiento)
        assert acero(mas) - acero(igual) == pytest.approx(
            extra * 1.10, rel=REL_ARMADO)


def test_los_estribos_se_miden(portante):
    """Dos losas, dos bordes por losa; cada juego, sus ramas y los dos
    tramos horizontales."""
    por = _portico(portante)
    with declarados(DECLARACIONES_CAJON):
        d = M8b.disenar_losa_portante(punto=portante, portico=por,
                                      relleno_m=0.70)
        con = M12.renglones_losa_portante(losa_portante=d, portico=por)
        sin = M12.renglones_losa_portante(
            losa_portante=replace(d, losa=replace(d.losa, borde=replace(
                d.losa.borde, espaciamiento_m=None))), portico=por)
    lo, b = d.losa, d.losa.borde
    rec = lo.armado.recubrimiento_mm / 1000
    n = math.floor((lo.longitud_m - 2 * rec) / b.espaciamiento_m) + 1
    largo = b.ramas * (lo.espesor_m - 2 * rec) + 2 * (b.ancho_m - 2 * rec)
    kg = 2 * 2 * n * largo * CN.PESO_BARRA_KG_M_EG2013[b.barra]
    (a,), (s,) = ([r for r in x if r.rubro == M12.RUBRO_ACERO]
                  for x in (con, sin))
    assert a.cantidad - s.cantidad == pytest.approx(
        kg * (1 + DECLARACIONES_CAJON["incremento_acero_por_despiece"]),
        rel=REL_CERRADA)


def test_la_puerta_rechaza_una_lectura_del_cortante_fuera_del_conjunto():
    with pytest.raises(ValueError):
        with declarados({"cortante_losa_aproximacion": "otro"}):
            pass


@pytest.mark.parametrize("clave, valor", [
    ("cortante_losa_aproximacion", "otro"),
    ("espesor_losa_aproximacion", {"minimo_m": 0.30, "maximo_m": 0.20,
                                   "paso_m": 0.025}),
    ("espesor_losa_aproximacion", {"minimo_m": 0.20, "maximo_m": 0.40}),
    ("longitud_losa_aproximacion_m", 0.25),
])
def test_el_consumidor_rechaza_lo_que_pasara_la_puerta(monkeypatch, portante,
                                                        clave, valor):
    """Segunda linea: `M8b` valida lo que lee aunque la puerta lo dejara
    pasar (un valor de sesion escrito por fuera de la puerta)."""
    leer = M8b.ca.valor
    monkeypatch.setattr(M8b.ca, "valor",
                        lambda k: valor if k == clave else leer(k))
    with declarados(DECLARACIONES_CAJON):
        with pytest.raises(DatoInvalidoError):
            M8b.disenar_losa_aproximacion(punto=portante, relleno_m=0.70,
                                          t_pared_m=0.20)


def test_la_lectura_del_cortante_y_los_efectos_de_la_carga_viva():
    """`lectura_del_cortante` devuelve la del archivo; los efectos de la
    carga viva gobiernan por el borde con la luz de 2.7 m (la franja del
    borde es la mitad de angosta y lleva media linea de ejes con m)."""
    assert M8b.lectura_del_cortante() == M8b.CORTANTE_5_7
    ll = M8b.efectos_de_la_carga_viva_en_la_losa(luz_m=2.7, ancho_m=13.2)
    assert ll["gobierna"] == "borde"
    assert ll["m_LL"] == pytest.approx(ll["m_borde"], rel=REL_CERRADA)
    assert ll["v_LL"] >= ll["v_interior"]


def test_los_espesores_no_pasan_el_relleno():
    assert M8b.espesores_a_probar(0.26) == pytest.approx(
        (0.2, 0.25), rel=REL_CERRADA)
    # El modulo constructivo de 0.05 m (EG-2013 503.11 g): 0.325 no se prueba.
    assert M8b.espesores_a_probar() == pytest.approx(
        (0.20, 0.25, 0.30, 0.35, 0.40), rel=REL_CERRADA)


# ===========================================================================
# 5. El servicio y los metrados
# ===========================================================================

def _informe(monkeypatch, punto, H_rel):
    """La Fase 8 de un punto con el relleno H_rel sobre la clave (el perfil
    se sustituye por ese valor)."""
    monkeypatch.setattr(servicio, "alturas_relleno_del_perfil",
                        lambda **_kw: (H_rel, H_rel))
    with declarados(DECLARACIONES_CAJON):
        marco = catalogo(TipoMaterial.CONCRETO_REFORZADO,
                         forma=FormaSeccion.RECTANGULAR)
    informe = servicio.InformePunto(punto=punto)
    informe.resultado = SimpleNamespace(
        material=marco, seccion=SeccionRectangular(B=2.0, H=1.5),
        verificaciones=())
    with declarados(DECLARACIONES_CAJON):
        servicio._fase_8(informe)
    return informe


def test_con_la_losa_portante_se_diseñan_y_el_aviso_desaparece(
        monkeypatch, portante):
    informe = _informe(monkeypatch, portante, 0.30)
    e = informe.estructural
    assert e is not None and e.portico is not None, informe.bloqueos
    assert e.H_total_m < CN.RELLENO_MIN_METODO_TUBO_CONCRETO_M
    d = e.losa_portante
    assert d is not None and d.viga_borde is not None
    assert M8.AVISO_VIGAS_DE_BORDE_SIN_DISENO not in e.avisos
    assert M8.AVISO_VIGAS_DE_BORDE_SIN_DISENO not in e.portico.avisos
    assert not any(M8.DIFERIDO_VIGAS_DE_BORDE in x for x in e.diferido)
    assert any(M8.DIFERIDO_VIGAS_DE_BORDE_DISENADAS in x for x in e.diferido)
    codigos = {p.codigo for p in e.pasos}
    assert {M8b.CODIGO_PASO_LOSA_CARGAS, M8b.CODIGO_PASO_VIGA_BORDE} <= codigos
    # Los cuatro fundamentos de M8b salen en la memoria del punto (el juego
    # de `test_memoria_sustentada` no tiene losa portante y los declara
    # inalcanzables alli; este es el test que los mide).
    assert FUNDAMENTOS_M8B <= {p.fundamento_id for p in e.pasos}
    assert {v.codigo for _f, v in informe.verificaciones()} >= {
        v.codigo for v in d.verificaciones}
    # --- auditoria Fable 09/12 (m-9) --- el cableado de aud2 m-09 por el
    # servicio: el paso del cortante imprime el b_e con que se calculo.
    (p,) = [p for p in e.pasos
            if p.codigo == M8b.CODIGO_PASO_LOSA_CORTANTE]
    assert {m.simbolo: m.valor for m in p.sustitucion}["b_e"] ==         d.losa.franja_borde_m


def test_sin_sitio_para_la_losa_se_bloquea_y_el_aviso_sigue(monkeypatch,
                                                           portante):
    """Con 0.10 m hasta la rasante no cabe la losa mas delgada (0.20 m):
    la etapa se bloquea con MetodoNoEvaluableError y el aviso del portico
    somero, que nadie retiro, sigue."""
    informe = _informe(monkeypatch, portante, -0.05)
    e = informe.estructural
    assert e.losa_portante is None
    (b,) = [b for b in informe.bloqueos
            if b.etapa == M8b.ETAPA_LOSA_PORTANTE]
    assert b.tipo.value == "MetodoNoEvaluableError"
    assert M8.AVISO_VIGAS_DE_BORDE_SIN_DISENO in e.avisos


def test_sin_la_losa_portante_nada_cambia(monkeypatch):
    """Sin fugas: sin 'losa_portante_del_punto' M8b no corre, el aviso del
    portico somero sigue y ningun paso de M8b entra."""
    a01 = CP["punto_A01"]()
    informe = _informe(monkeypatch, a01, 0.05)
    e = informe.estructural
    assert e is not None and e.portico is not None, informe.bloqueos
    assert e.losa_portante is None
    assert e.H_total_m < CN.RELLENO_MIN_METODO_TUBO_CONCRETO_M
    assert M8.AVISO_VIGAS_DE_BORDE_SIN_DISENO in e.avisos
    assert not any(p.codigo.startswith(("F8.LA_", "F8.VB_")) for p in e.pasos)
    assert not any(b.etapa == M8b.ETAPA_LOSA_PORTANTE
                   for b in informe.bloqueos)


def test_M12_mide_el_concreto_y_el_acero(portante):
    por = _portico(portante)
    with declarados(DECLARACIONES_CAJON):
        d = M8b.disenar_losa_portante(punto=portante, portico=por,
                                      relleno_m=0.45)
        renglones = M12.renglones_losa_portante(losa_portante=d, portico=por)
    concreto = [r for r in renglones if r.rubro == M12.RUBRO_CONCRETO]
    acero = [r for r in renglones if r.rubro == M12.RUBRO_ACERO]
    assert len(concreto) == 1 and len(acero) == 1
    lo = d.losa
    assert concreto[0].cantidad == pytest.approx(
        d.n_losas * lo.longitud_m * lo.ancho_m * lo.espesor_m,
        rel=REL_CERRADA)
    assert acero[0].cantidad > 0
