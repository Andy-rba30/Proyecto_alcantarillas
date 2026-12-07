"""
tests/test_envolvente_control_salida.py
=======================================
HIDRAULICA-ENVOLVENTE (2026-12-07): el criterio 'metodo_control_salida' [A]
con el valor «envolvente». La carga de control de salida se calcula con los
DOS metodos que el HDS-5 describe para HY-8 (num. 3.5.3, pag. impresa 3.39)
--la aproximacion h_o con las reglas de E-A y el perfil de la lamina-- y se
adopta la MAYOR; la memoria lo dice en el paso 4.3e (F4.ENVOLVENTE).

Lo que fijan estas pruebas:

  1. El criterio: la ventana cerrada tiene el tercer valor y la puerta de
     declaracion lo admite.
  2. La regla, como IDENTIDAD de las piezas, en un barrido de tubos y marcos
     con y sin cartelas: con la envolvente `HW_efectivo_m` es la mayor de las
     dos cargas que dan carga, `rige_en_envolvente` nombra la mayor, y la
     salida no se forma solo si ninguna da carga.
  3. Dos oraculos externos:
       - un caso de LIBRO del HDS-5 (Design Guideline 1, la fila adoptada
         `rcp_54_groove`), donde la envolvente reproduce la cota de control
         de salida del formulario y rige la aproximacion;
       - un caso donde GOBIERNA EL PERFIL: A-02 de la corrida de HY-8 del
         autor (la aproximacion no da carga y el perfil da la de HY-8), y un
         marco con el remanso M2 sobre 1.2D contra un paso directo escrito
         aqui, independiente del de M4.
  4. La memoria lo dice: el paso 4.3e con las dos cifras, cual rige y la
     diferencia en %; con los otros dos metodos no aparece.
  5. El perfil NO evaluable con la envolvente: la carga queda en la
     aproximacion sola, con aviso y paso que lo dicen; con los otros
     metodos la falla sube como siempre; y si el perfil hace falta para
     situar el resalto, su falla sube tal cual con cualquier metodo.
"""

import math

import pytest

from src import criterios_adoptados as ca
from src.constantes_normativas import K_FRICCION_SI
from src.constantes_fisicas import G
from src.modelos import (ControlGobernante, FormaSeccion, LimiteNumericoError,
                         METODO_SALIDA_APROXIMACION, METODO_SALIDA_ENVOLVENTE,
                         METODO_SALIDA_PERFIL, METODOS_CONTROL_SALIDA,
                         SeccionCircular, SeccionRectangular, TipoMaterial)
from src.modulos import M4_control as M4
from src.modulos.M2_material import catalogo
from src.tolerancias import TOL_UMBRAL_NORMATIVO
from tests.fixtures.casos_patron import CP_HDS5_DG1
from tests.fixtures.corrida_hy8 import FILAS_DE_DISENO
from tests.test_ext3_regimen_barril import _concreto
from tests.fixtures.casos_patron import PIE_EN_METROS, PULGADA_EN_METROS

# Identidades de la propia formula.
REL_IDENTIDAD = 1e-12
# La tolerancia de lectura de los formularios del HDS-5 (caso patron
# CP_HDS5_DG1) y la banda «coincide» de la validacion con HY-8 (§5 de
# `docs/validacion_hy8.md`): las dos son el 3 %.
REL_LECTURA = 0.03
# El paso directo de este archivo contra el de M4: los dos integran la misma
# ecuacion con escaleras distintas. Medido: 2e-4; se exige 5e-3.
REL_PASO_DIRECTO = 5e-3

N_CONCRETO = 0.013
KE = 0.5


def _piezas(seccion, Q, S, L, TW, metodo, n=N_CONCRETO, ke=KE):
    """control_salida y perfil_lamina con el MISMO n, ke y critico, como en
    `M4.resolver_control`."""
    critico = M4.tirante_critico(Q, seccion)
    salida = M4.control_salida(Q=Q, seccion=seccion, S=S, L=L, TW=TW, n=n,
                               ke=ke, critico=critico)
    perfil = M4.perfil_lamina(Q_celda=Q, seccion=seccion, S=S, L=L, TW=TW,
                              n=n, ke=salida.ke, critico=critico,
                              HW_aproximado=salida.HW, metodo=metodo,
                              h_o_aproximado=salida.h_o)
    return critico, salida, perfil


@pytest.fixture
def envolvente():
    """Declara la envolvente; el autouse de conftest lo repone."""
    ca.establecer_valor_dinamico("metodo_control_salida",
                                 METODO_SALIDA_ENVOLVENTE)


# ===========================================================================
# 1. El criterio
# ===========================================================================

def test_la_ventana_del_criterio_tiene_la_envolvente():
    c = ca.criterio("metodo_control_salida")
    assert c.etiqueta == "A"
    assert METODO_SALIDA_ENVOLVENTE in METODOS_CONTROL_SALIDA
    assert tuple(c.sensibilidad) == METODOS_CONTROL_SALIDA
    assert "HDS5_3ED.3.1.1#PRECISION" in c.fuente


def test_la_puerta_de_declaracion_admite_la_envolvente(envolvente):
    assert M4.metodo_control_salida() == METODO_SALIDA_ENVOLVENTE


# ===========================================================================
# 2. La regla, como identidad de las piezas
# ===========================================================================

SECCIONES = (SeccionCircular(0.90), SeccionCircular(1.20),
             SeccionRectangular(1.20, 0.90), SeccionRectangular(1.50, 0.80),
             SeccionRectangular(2.00, 0.90, cartela=0.15))


def _barrido():
    for sec in SECCIONES:
        for Q in (0.3, 0.9, 1.5, 2.4):
            for S in (0.001, 0.004, 0.012):
                for TW in (0.0, 0.4, 0.85, 1.1):
                    for L in (18.0, 45.0):
                        yield sec, Q, S, TW, L


def test_la_envolvente_es_la_mayor_de_las_dos_cargas_que_dan_carga():
    casos = rige_perfil = rige_aprox = ninguno = 0
    for sec, Q, S, TW, L in _barrido():
        _, _, aprox = _piezas(sec, Q, S, L, TW, METODO_SALIDA_APROXIMACION)
        _, _, por_perfil = _piezas(sec, Q, S, L, TW, METODO_SALIDA_PERFIL)
        _, _, env = _piezas(sec, Q, S, L, TW, METODO_SALIDA_ENVOLVENTE)
        casos += 1
        # Cada rama es la del metodo correspondiente, sea cual sea el
        # metodo con que se resolvio el perfil.
        assert env.HW_por_aproximacion_m == aprox.HW_efectivo_m
        assert env.HW_por_perfil_m == por_perfil.HW_efectivo_m
        cargas = [hw for hw in (aprox.HW_efectivo_m, por_perfil.HW_efectivo_m)
                  if hw is not None]
        if not cargas:
            ninguno += 1
            assert env.HW_efectivo_m is None and env.salida_no_se_forma
            assert env.rige_en_envolvente is None
            continue
        assert env.HW_efectivo_m == pytest.approx(max(cargas),
                                                  abs=TOL_UMBRAL_NORMATIVO)
        assert not env.salida_no_se_forma
        if env.rige_en_envolvente == METODO_SALIDA_PERFIL:
            rige_perfil += 1
            assert env.HW_efectivo_m == por_perfil.HW_efectivo_m
            assert (aprox.HW_efectivo_m is None
                    or por_perfil.HW_efectivo_m
                    > aprox.HW_efectivo_m + TOL_UMBRAL_NORMATIVO)
            assert env.rige_el_perfil and env.aproximacion_descartada
        else:
            rige_aprox += 1
            assert env.HW_efectivo_m == aprox.HW_efectivo_m
            assert not env.rige_el_perfil
        # Nunca por debajo de ninguno de los dos metodos.
        assert all(env.HW_efectivo_m >= hw - TOL_UMBRAL_NORMATIVO
                   for hw in cargas)
        # La envolvente no cambia la velocidad: no es `usa_perfil`.
        assert not env.usa_perfil
    assert casos == len(SECCIONES) * 4 * 3 * 4 * 2
    # El barrido recorre las tres salidas.
    assert rige_perfil > 0 and rige_aprox > 0 and ninguno > 0


def test_la_diferencia_es_mayor_entre_menor_menos_uno():
    _, _, env = _piezas(SeccionRectangular(1.50, 0.80), 2.4, 0.003, 20.0, 0.0,
                        METODO_SALIDA_ENVOLVENTE)
    a, p = env.HW_por_aproximacion_m, env.HW_por_perfil_m
    assert env.diferencia_envolvente == pytest.approx(
        max(a, p) / min(a, p) - 1, rel=REL_IDENTIDAD)


# ===========================================================================
# 3. Los oraculos externos
# ===========================================================================

def test_oraculo_de_libro_HDS5_DG1_la_envolvente_reproduce_el_formulario():
    """
    HDS-5 3a ed., Design Guideline 1, DG 1.3 (circular), formulario de la
    pag. impresa DG1.4 (PDF 275), fila del diseño adoptado `rcp_54_groove`:
    Ø 54 in, Q = 200 ft3/s, TW = 3.5 ft, So = 0.01, L = 200 ft, n = 0.012,
    ke = 0.2; EL_ho = 107.0 ft con EL_i = 100.0 ft, es decir HW de control
    de salida = 7.0 ft sobre el fondo de la entrada (HW/D = 1.56, sobre la
    banda de cautela: la aproximacion es el metodo). La envolvente da esa
    carga dentro de la tolerancia de lectura, y rige la aproximacion: con el
    barril supercritico el perfil da H + d_c - S·L, menor en (h_o - d_c).
    """
    grupo = CP_HDS5_DG1["circular"]
    fila = next(f for f in grupo["filas"] if f["id"] == "rcp_54_groove")
    pie = PIE_EN_METROS
    sec = SeccionCircular(fila["D_in"] * PULGADA_EN_METROS)
    Q, S = grupo["Q_ft3_s"] * pie ** 3, grupo["S"]
    L, TW = grupo["L_ft"] * pie, grupo["TW_ft"] * pie
    critico, salida, env = _piezas(sec, Q, S, L, TW, METODO_SALIDA_ENVOLVENTE,
                                   n=fila["n"], ke=fila["ke"])
    publicado_ft = fila["publicado"]["EL_ho_ft"] - grupo["EL_i_ft"]
    assert env.HW_efectivo_m / pie == pytest.approx(publicado_ft,
                                                    rel=REL_LECTURA)
    assert env.rige_en_envolvente == METODO_SALIDA_APROXIMACION
    assert env.HW_efectivo_m == salida.HW
    assert not env.alcanza_entrada
    assert env.HW_por_perfil_m == pytest.approx(
        salida.H + critico.y_c - salida.caida, rel=REL_IDENTIDAD)
    assert env.diferencia_envolvente == pytest.approx(
        (salida.h_o - critico.y_c) / env.HW_por_perfil_m, rel=REL_IDENTIDAD)


def test_oraculo_HY8_A02_gobierna_el_perfil_donde_la_aproximacion_no_da_carga():
    """
    A-02 de la corrida de HY-8 del autor (`tests/fixtures/corrida_hy8.py`;
    entradas de §3 de `docs/validacion_hy8.md`, DATOS DE PRUEBA): la
    aproximacion queda bajo 0.75D y el remanso no alcanza la entrada, de
    modo que con sus reglas el control de salida no se forma; el perfil da H
    + y_salida - S·L, que es la «Outlet Control Depth» que HY-8 imprime. La
    envolvente adopta esa.
    """
    hy8 = FILAS_DE_DISENO["A-02"]
    _, _, env = _piezas(SeccionCircular(0.90), 0.480, 0.008, 18.176, 0.300,
                        METODO_SALIDA_ENVOLVENTE)
    assert env.HW_por_aproximacion_m is None
    assert env.rige_en_envolvente == METODO_SALIDA_PERFIL
    assert env.HW_efectivo_m == env.HW_tirante_salida_m
    assert env.HW_efectivo_m == pytest.approx(
        hy8["carga_control_salida_ft"] * PIE_EN_METROS, rel=REL_LECTURA)
    assert env.diferencia_envolvente is None


def _remanso_rectangular(B, D, Q, S, L, n, ke, pasos=4000):
    """
    El ORACULO del remanso M2 de un marco con salida libre, escrito aqui y
    no importado: paso directo uniforme en y desde el critico de la salida
    hacia la clave (HDS-5 pag. impresa 3.12), con E = y + V^2/(2g) y la
    friccion de la Ec. 3.7 (Sf = Ku n^2 V^2 / (2g R^(4/3)), Ku = 19.63 en
    SI). Si la lamina llega a la entrada antes de tocar la clave, el tirante
    de la entrada se interpola en el escalon que la cruza; si toca la clave
    antes, sigue la linea de energia llena hasta la entrada. HW =
    h_entrada + (1 + ke) V_entrada^2/(2g).
    """
    def sf(y):
        A, P = B * y, B + 2 * y
        V = Q / A
        return K_FRICCION_SI * n ** 2 * V ** 2 / ((A / P) ** (4 / 3) * 2 * G)

    def energia(y):
        return y + (Q / (B * y)) ** 2 / (2 * G)

    y_c = (Q ** 2 / (G * B ** 2)) ** (1 / 3)
    x, y0 = 0.0, y_c
    for k in range(1, pasos + 1):
        y1 = y_c + (D - y_c) * k / pasos
        dx = (energia(y0) - energia(y1)) / (S - (sf(y0) + sf(y1)) / 2)
        if x + dx >= L:
            y_L = y0 + (y1 - y0) * (L - x) / dx
            return y_L + (1 + ke) * (Q / (B * y_L)) ** 2 / (2 * G)
        x, y0 = x + dx, y1
    V_llena = Q / (B * D)
    h_entrada = D + (sf(D) - S) * (L - x)
    return h_entrada + (1 + ke) * V_llena ** 2 / (2 * G)


def test_oraculo_paso_directo_gobierna_el_perfil_sobre_la_banda_de_cautela():
    """
    Marco 1.50 x 0.80 m, Q = 2.4 m3/s, S = 0.003, L = 20 m, salida libre: la
    aproximacion da HW/D = 1.31 (sobre 1.2: con sus reglas es la carga, y el
    remanso solo se imprime) y el remanso M2, que sube desde el critico de
    la salida y llega a la entrada en lamina libre, pide un 4.9 % MAS. La envolvente adopta el remanso; el oraculo
    lo rehace con un paso directo independiente.
    """
    B, D, Q, S, L = 1.50, 0.80, 2.4, 0.003, 20.0
    _, salida, env = _piezas(SeccionRectangular(B, D), Q, S, L, 0.0,
                             METODO_SALIDA_ENVOLVENTE)
    assert salida.HW_sobre_D > M4.H_O_HW_SOBRE_D_CAUTELA
    assert env.HW_por_aproximacion_m == salida.HW
    assert env.rige_en_envolvente == METODO_SALIDA_PERFIL
    assert env.HW_efectivo_m == env.HW_remanso_m
    assert env.HW_efectivo_m == pytest.approx(
        _remanso_rectangular(B, D, Q, S, L, N_CONCRETO, KE),
        rel=REL_PASO_DIRECTO)
    assert env.diferencia_envolvente > 0.04


# ===========================================================================
# 4. La memoria lo dice
# ===========================================================================

def _resolver(seccion, Q, S, L, TW, material=None):
    return M4.resolver_control(seccion=seccion, Q=Q, S=S, L=L, TW=TW,
                               material=material or _concreto())


def _paso(resultado, codigo):
    return [p for p in resultado.pasos if p.codigo == codigo]


def _magnitud(paso, simbolo):
    return next(m for m in paso.sustitucion if m.simbolo == simbolo)


# Ø 0.90 m de concreto, Q = 1.2 m3/s, S = 0.006, L = 20 m, TW = 0.85 m:
# gobierna la salida con HW_aprox/D = 1.21 (sobre la banda de cautela, la
# aproximacion es la carga con sus reglas) y el remanso S1 que alcanza la
# entrada pide un 1.2 % mas. DATOS DE PRUEBA.
CASO_RIGE_PERFIL = (SeccionCircular(0.90), 1.2, 0.006, 20.0, 0.85)


def test_la_memoria_imprime_las_dos_cargas_cual_rige_y_la_diferencia(envolvente):
    r = _resolver(*CASO_RIGE_PERFIL)
    assert r.control_gobernante is ControlGobernante.SALIDA
    pf = r.perfil
    assert pf.es_envolvente
    (p,) = _paso(r, "4.3e")
    assert p.fundamento_id == "F4.ENVOLVENTE"
    assert _magnitud(p, "HW_aprox").valor == pf.HW_por_aproximacion_m
    assert _magnitud(p, "HW_perfil").valor == pf.HW_por_perfil_m
    assert p.resultado.valor == pf.HW_efectivo_m == r.HW_salida
    explicacion = p.veredicto.explicacion
    assert f"rige {pf.rige_en_envolvente}" in explicacion
    assert f"{pf.diferencia_envolvente * 100:+.2f} %" in explicacion
    # El paso 4.4 lee la envolvente.
    (gob,) = _paso(r, "4.4")
    assert "4.3e" in _magnitud(gob, "HW_salida").procedencia
    # Y la cita de la fuente que no elige va en el paso.
    assert "HDS5_3ED.3.5.3#OPCIONES" in p.citas_textuales
    # El orden: 4.3e entre el remanso y la adopcion.
    codigos = [q.codigo for q in r.pasos]
    assert codigos.index("4.3d") < codigos.index("4.3e") < codigos.index("4.4")


def test_si_el_perfil_rige_la_memoria_no_juzga_la_aproximacion(envolvente):
    r = _resolver(*CASO_RIGE_PERFIL)
    assert r.control_gobernante is ControlGobernante.SALIDA
    assert r.perfil.diferencia_envolvente > 0.01
    assert r.perfil.rige_el_perfil
    assert r.HW_salida == r.perfil.HW_remanso_m
    assert not r.h_o_requiere_cautela and not r.h_o_fuera_de_rango
    (ho,) = _paso(r, "4.3")
    assert ho.veredicto.tipo.value == "sin veredicto"
    assert "rige el PERFIL" in ho.veredicto.explicacion


@pytest.mark.parametrize("metodo", [METODO_SALIDA_APROXIMACION,
                                    METODO_SALIDA_PERFIL])
def test_con_los_otros_metodos_no_hay_paso_de_envolvente(metodo):
    ca.establecer_valor_dinamico("metodo_control_salida", metodo)
    r = _resolver(*CASO_RIGE_PERFIL)
    assert not _paso(r, "4.3e")
    assert not r.perfil.es_envolvente


def test_la_envolvente_nunca_baja_la_carga_de_la_aproximacion(envolvente):
    """En la pieza integrada: el HW de salida con la envolvente es el de la
    aproximacion o mas, y el gobernante tambien."""
    for sec, Q, S, TW, L in _barrido():
        if isinstance(sec, SeccionRectangular):
            continue        # el material de catalogo es el del tubo
        ca.establecer_valor_dinamico("metodo_control_salida",
                                     METODO_SALIDA_ENVOLVENTE)
        env = _resolver(sec, Q, S, L, TW)
        ca.establecer_valor_dinamico("metodo_control_salida",
                                     METODO_SALIDA_APROXIMACION)
        base = _resolver(sec, Q, S, L, TW)
        if env is None:
            assert base is None
            continue
        assert env.HW >= base.HW - TOL_UMBRAL_NORMATIVO
        if base.perfil.HW_efectivo_m is not None:
            assert env.HW_salida >= base.HW_salida - TOL_UMBRAL_NORMATIVO


# ===========================================================================
# 5. El perfil no evaluable
# ===========================================================================

def _perfil_que_falla(monkeypatch):
    def falla(**_kw):
        raise LimiteNumericoError("dx", valor=-1.0,
                                  motivo="falla forzada por la prueba")
    monkeypatch.setattr(M4, "perfil_lamina", falla)


def test_sin_perfil_la_envolvente_queda_en_la_aproximacion_y_lo_avisa(
        envolvente, monkeypatch):
    """Marco bajo control de salida (TW sobre la clave): el resalto no hace
    falta y la combinacion se resuelve con la aproximacion sola."""
    sec = SeccionRectangular(1.50, 0.80)
    _perfil_que_falla(monkeypatch)
    r = _resolver(sec, 0.9, 0.003, 20.0, 1.0, material=_cajon())
    assert r.perfil is None
    (de_salida,) = _paso(r, "4.3")
    assert r.HW_salida == de_salida.resultado.valor
    assert r.control_gobernante is ControlGobernante.SALIDA
    assert len(r.avisos) == 1 and "NO es evaluable" in r.avisos[0]
    (p,) = _paso(r, "4.3e")
    assert _magnitud(p, "HW_perfil").valor == "no evaluable"
    assert "AVISO" in p.veredicto.explicacion
    assert not _paso(r, "4.3c") and not _paso(r, "4.3d")
    (gob,) = _paso(r, "4.4")
    assert "no es evaluable" in _magnitud(gob, "HW_salida").procedencia


@pytest.mark.parametrize("metodo", [METODO_SALIDA_APROXIMACION,
                                    METODO_SALIDA_PERFIL])
def test_con_los_otros_metodos_la_falla_del_perfil_sube(metodo, monkeypatch):
    ca.establecer_valor_dinamico("metodo_control_salida", metodo)
    _perfil_que_falla(monkeypatch)
    with pytest.raises(LimiteNumericoError):
        _resolver(SeccionRectangular(1.50, 0.80), 0.9, 0.003, 20.0, 1.0,
                  material=_cajon())


def test_sin_perfil_el_resalto_bajo_control_de_entrada_sube_la_falla(
        envolvente, monkeypatch):
    """A-01 del juego: control de entrada en pendiente pronunciada; el
    resalto se situa con la S1 del perfil, que no hay. La falla del perfil
    sube TAL CUAL, como con los otros metodos (V8 la convierte en su
    tanteo): no se sustituye por nada ni se inventa un resalto."""
    _perfil_que_falla(monkeypatch)
    with pytest.raises(LimiteNumericoError, match="falla forzada"):
        _resolver(SeccionCircular(0.90), 1.167, 0.006, 18.467, 0.300)


def _cajon():
    return catalogo(TipoMaterial.CONCRETO_REFORZADO,
                    forma=FormaSeccion.RECTANGULAR)
