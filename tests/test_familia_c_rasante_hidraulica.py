"""
tests/test_familia_c_rasante_hidraulica.py
==========================================
La RASANTE HIDRAULICA de un paso de canal (Familia C, Sec. 2.3 de la hoja de
ruta: «No puede alterar la rasante hidraulica ni el borde libre del canal»).

LO QUE HABIA. VC1 mide el borde libre en el cruce; VC3 (VE-3.6) juzga la
rasante con el criterio del USBR, Design of Small Canal Structures (1978),
num. 2-6: las perdidas de la obra frente al desnivel F que el perfil del
canal provee. Pero la memoria seguia declarando la rasante «diferida por
alcance» (un `Bloqueo` por punto, etapa «VC1 - alcance del requisito de la
Sec. 2.3 (borde libre verificado; rasante hidraulica, no)»), y el remanso de
7.B.R leia el HW como una LAMINA: en la candidata de la iteracion 17 decia
que C1-L2, D1 y C6-L2 levantaban el canal 4 a 11 mm mientras VC3 decia que
no.

LA DEFINICION ADOPTADA. «No alterar la rasante hidraulica» = con el caudal de
diseño del canal, la obra no eleva el canal aguas arriba sobre el perfil que
tendria sin ella:

    E_sin = cota_fondo_receptor + TW + F (+ hv)     perfil sin obra
    E_con = cota_entrada + HW                       perfil con obra
    dE    = E_con - E_sin = perdida - F  <=  0      (USBR num. 2-6, [C])

con el HW como la profundidad hasta la linea de energia (HDS-5 num. 3.1.4,
pag. impresa 3.11) y la velocidad del canal contada como el HDS-5 dice
(ec. 3.6a con la perdida de salida 3.4c, pag. impresa 3.12). En la rama
subcritica la LAMINA sube si y solo si sube la energia; la lamina con obra
es el tirante subcritico del canal con esa energia.

EL ORACULO A MANO. Un marco 2.50 x 0.70 m (L = 20 m, n = 0.013, ke = 0.5) en
un canal trapecial b = 1.00 m, z = 1.0, n = 0.025, S = 0.002, con Q = 1.5
m3/s, la obra sobre la pendiente del canal (F = S L = 0.040 m):

    canal sin obra   y_n = 0.80186 m (Manning)   A_n = 1.44485 m2
                     v_n = 1.03817 m/s   hv_n = 0.05493 m   E_n = 0.85680 m
    marco lleno      A = 1.75 m2   V = 0.857143 m/s   hv_b = 0.037446 m
                     R = 0.273438 m   R^(4/3) = 0.177478
                     friccion = 19.63 x 0.013^2 x 20 / 0.177478 = 0.373846
                     H = (1 + 0.5 + 0.373846) x 0.037446 = 0.070168 m
    control salida   TW = y_n > D: h_o = TW;  HW = TW + H - S L = 0.832033 m
    sobreelevacion   dE = HW - E_n = -0.024765 m    (no sube: CUMPLE)
    lamina con obra  y + hv(y) = HW  ->  y_con = 0.770383 m
                     dh = y_con - y_n = -0.031482 m (la lamina baja)
    lectura 3.6b     HW - y_n = +0.030168 m: la que contaba como subida la
                     carga de velocidad del canal (la de 7.B.R hasta hoy)

Todo se recalcula aqui con aritmetica propia (biseccion), sin M3; el HW de
M4 y la lamina de M3 se contrastan contra esas cuentas.
"""

from __future__ import annotations

import math
from dataclasses import replace

import pytest

import cli
from src.constantes_fisicas import G
from src.modelos import SeccionReceptor, SeccionRectangular, TipoDeBloqueo
from src.modulos import M4_control as M4
from src.modulos import M5_verificaciones as M5
from src.modulos import M7_geometria as M7
from src.normativa import registro
from tests.apoyo import validacion_integral as V
from tests.test_t3_familia_c import _punto_c01

# El canal y el marco del oraculo (datos de prueba, no del proyecto).
B_CANAL, Z_CANAL, S_CANAL, N_CANAL, Q = 1.0, 1.0, 0.002, 0.025, 1.5
B_MARCO, H_MARCO, L_MARCO, N_MARCO, KE = 2.5, 0.7, 20.0, 0.013, 0.5
K_FRICCION_SI = 19.63          # HDS-5 ec. 3.4b en SI, escrito a mano
CANAL = SeccionReceptor(b_m=B_CANAL, z_HV=Z_CANAL, S=S_CANAL, n=N_CANAL,
                        altura_total_m=1.5)
# La cota de fondo aguas abajo del cruce y la de entrada: la obra sobre la
# pendiente del canal, F = S L.
FONDO_ABAJO = 30.000
F = S_CANAL * L_MARCO
ENTRADA = FONDO_ABAJO + F
# La biseccion y su tolerancia: la del resultado es la mitad de una decima de
# milimetro, que es lo que el oraculo escribe arriba.
TOL_BISECCION = 1e-9
TOL_RESULTADO = 5e-5


def _biseccion(f, lo, hi):
    """Raiz de f en [lo, hi], con f(lo) < 0 < f(hi)."""
    for _ in range(200):
        m = (lo + hi) / 2
        if f(m) < 0:
            lo = m
        else:
            hi = m
    return (lo + hi) / 2


def _area(y):
    return (B_CANAL + Z_CANAL * y) * y


def _energia(y):
    return y + (Q / _area(y)) ** 2 / (2 * G)


def _y_normal():
    def f(y):
        A = _area(y)
        P = B_CANAL + 2 * y * math.sqrt(1 + Z_CANAL ** 2)
        return A * (A / P) ** (2 / 3) * math.sqrt(S_CANAL) / N_CANAL - Q
    return _biseccion(f, 1e-6, 10.0)


def _y_critico():
    def f(y):
        return G * _area(y) ** 3 - Q * Q * (B_CANAL + 2 * Z_CANAL * y)
    return _biseccion(f, 1e-6, 10.0)


def _HW_a_mano(TW):
    A = B_MARCO * H_MARCO
    V_b = Q / A
    R = A / (2 * B_MARCO + 2 * H_MARCO)
    friccion = K_FRICCION_SI * N_MARCO ** 2 * L_MARCO / R ** (4 / 3)
    H = (1 + KE + friccion) * V_b ** 2 / (2 * G)
    return TW + H - S_CANAL * L_MARCO, H


def _oraculo():
    y_n = _y_normal()
    hv_n = (Q / _area(y_n)) ** 2 / (2 * G)
    HW, H = _HW_a_mano(y_n)
    y_con = _biseccion(lambda y: _energia(y) - HW, _y_critico(), HW)
    return dict(y_n=y_n, hv_n=hv_n, E_n=y_n + hv_n, H=H, HW=HW,
                dE=HW - (y_n + hv_n), y_con=y_con, dh=y_con - y_n)


def _punto():
    return replace(_punto_c01(), cota_fondo_receptor=FONDO_ABAJO)


def _vc3(*, HW, hv=None, seccion=CANAL, F_=F, TW=None):
    o = _oraculo()
    return M5.vc3_rasante_canal(
        punto=_punto(), cota_entrada_msnm=ENTRADA, HW=HW,
        TW=o["y_n"] if TW is None else TW, desnivel_perfil_m=F_,
        hv_canal=o["hv_n"] if hv is None else hv,
        origen_hv="calculada (test)", Q=Q, seccion_canal=seccion)


def _magnitud(v, simbolo):
    return next(m for m in v.paso.sustitucion if m.simbolo == simbolo).valor


# ===========================================================================
# 1 · El oraculo: las cifras escritas en el docstring
# ===========================================================================

def test_el_oraculo_a_mano_da_las_cifras_del_docstring():
    o = _oraculo()
    assert o["y_n"] == pytest.approx(0.80186, abs=TOL_RESULTADO)
    assert o["hv_n"] == pytest.approx(0.05493, abs=TOL_RESULTADO)
    assert o["H"] == pytest.approx(0.070168, abs=TOL_RESULTADO)
    assert o["HW"] == pytest.approx(0.832033, abs=TOL_RESULTADO)
    assert o["dE"] == pytest.approx(-0.024765, abs=TOL_RESULTADO)
    assert o["y_con"] == pytest.approx(0.770383, abs=TOL_RESULTADO)
    assert o["dh"] == pytest.approx(-0.031482, abs=TOL_RESULTADO)
    # La lectura con las velocidades despreciadas (ec. 3.6b) diria que sube.
    assert o["HW"] - o["y_n"] == pytest.approx(0.030168, abs=TOL_RESULTADO)


def test_M4_da_el_HW_del_marco_lleno_del_oraculo():
    """HW = h_o + H - S L con h_o = TW > D (HDS-5 ecs. 3.5 y 3.6b)."""
    o = _oraculo()
    c = M4.control_salida(Q, SeccionRectangular(B=B_MARCO, H=H_MARCO),
                          S_CANAL, L_MARCO, o["y_n"], N_MARCO, ke=KE)
    assert c.h_o == pytest.approx(o["y_n"], abs=TOL_BISECCION)
    assert c.H == pytest.approx(o["H"], abs=TOL_BISECCION)
    assert c.HW == pytest.approx(o["HW"], abs=TOL_BISECCION)


def test_M3_resuelve_la_lamina_de_una_energia_como_el_oraculo():
    from src.modulos import M3_hidraulica as M3
    o = _oraculo()
    y = M3.tirante_subcritico_de_energia_trapecial(Q=Q, seccion=CANAL,
                                                   E=o["HW"])
    assert y == pytest.approx(o["y_con"], abs=TOL_BISECCION)
    # Bajo la energia critica no hay lamina subcritica: None, no un numero.
    E_c = _energia(_y_critico())
    assert M3.tirante_subcritico_de_energia_trapecial(
        Q=Q, seccion=CANAL, E=E_c * 0.99) is None
    # Sin caudal, la lamina es la energia.
    assert M3.tirante_subcritico_de_energia_trapecial(
        Q=0.0, seccion=CANAL, E=0.5) == pytest.approx(0.5, abs=TOL_BISECCION)


# ===========================================================================
# 2 · VC3: el perfil con y sin obra y la sobreelevacion, en el paso
# ===========================================================================

def test_VC3_publica_el_perfil_con_y_sin_obra_y_la_sobreelevacion():
    o = _oraculo()
    v = _vc3(HW=o["HW"])
    assert v.cumple and v.codigo == "VC3"
    # El veredicto sigue siendo el del USBR: perdida <= F.
    perdida = (ENTRADA + o["HW"]) - (FONDO_ABAJO + o["y_n"] + o["hv_n"])
    assert v.valor_obtenido == pytest.approx(perdida, abs=TOL_BISECCION)
    assert v.valor_admisible == pytest.approx(F, abs=TOL_BISECCION)
    # Y la misma desigualdad, escrita como sobreelevacion.
    assert _magnitud(v, "E_sin") == pytest.approx(
        FONDO_ABAJO + o["y_n"] + F + o["hv_n"], abs=TOL_BISECCION)
    assert _magnitud(v, "E_con") == pytest.approx(ENTRADA + o["HW"],
                                                  abs=TOL_BISECCION)
    assert _magnitud(v, "dE") == pytest.approx(o["dE"], abs=TOL_BISECCION)
    assert _magnitud(v, "dE") == pytest.approx(perdida - F, abs=TOL_BISECCION)
    # La lamina con obra, de la energia: baja 31 mm.
    assert _magnitud(v, "y_con") == pytest.approx(o["y_con"],
                                                  abs=TOL_BISECCION)
    assert _magnitud(v, "dh") == pytest.approx(o["dh"], abs=TOL_BISECCION)
    assert "no altera la rasante hidraulica" in v.paso.veredicto.explicacion
    assert "HDS5_3ED.3.1.4#HW_ENERGIA" in v.paso.citas_textuales
    assert "HDS5_3ED.3.1.4#VELOCIDADES" in v.paso.citas_textuales


def test_VC3_el_limite_es_cero_sin_tolerancia_propia():
    """Un milimetro de sobreelevacion ya no cumple."""
    o = _oraculo()
    borde = o["y_n"] + o["hv_n"]            # HW con dE = 0
    assert _vc3(HW=borde).cumple
    no = _vc3(HW=borde + 0.001)
    assert not no.cumple
    assert _magnitud(no, "dE") == pytest.approx(0.001, abs=TOL_BISECCION)
    assert _magnitud(no, "dh") > 0
    assert "altera la rasante" in no.paso.veredicto.explicacion


def test_VC3_sin_carga_de_velocidad_compara_laminas_y_es_mas_exigente():
    """
    Con hv = 0 (ec. 3.6b, velocidades despreciadas) el mismo marco NO
    cumple: es la lectura conservadora, la que el proyecto no adopta para un
    canal pero que sigue siendo la de VC3 cuando no hay velocidad del canal.
    """
    o = _oraculo()
    v = _vc3(HW=o["HW"], hv=0.0)
    assert not v.cumple
    assert _magnitud(v, "dE") == pytest.approx(o["HW"] - o["y_n"],
                                               abs=TOL_BISECCION)


def test_VC3_sin_seccion_medida_no_publica_lamina_pero_juzga_igual():
    o = _oraculo()
    v = _vc3(HW=o["HW"], seccion=None)
    assert v.cumple
    simbolos = {m.simbolo for m in v.paso.sustitucion}
    assert {"E_sin", "E_con", "dE"} <= simbolos
    assert "y_con" not in simbolos and "dh" not in simbolos


# ===========================================================================
# 3 · El remanso de 7.B.R dice lo mismo que VC3
# ===========================================================================

def test_el_remanso_lee_el_HW_como_energia_y_coincide_con_VC3():
    o = _oraculo()
    rem = M7.remanso_canal(punto=_punto(), cota_entrada_msnm=ENTRADA,
                           HW=o["HW"], Q=Q, seccion_canal=CANAL)
    assert rem.evaluado and rem.concluye
    assert rem.energia_normal_canal_m == pytest.approx(o["E_n"],
                                                       abs=TOL_BISECCION)
    assert rem.sobreelevacion_energia_m == pytest.approx(o["dE"],
                                                         abs=TOL_BISECCION)
    assert rem.tirante_boca_m == pytest.approx(o["y_con"], abs=TOL_BISECCION)
    assert rem.sobreelevacion_m == pytest.approx(o["dh"], abs=TOL_BISECCION)
    assert rem.cota_lamina_entrada_msnm == pytest.approx(
        ENTRADA + o["y_con"], abs=TOL_BISECCION)
    assert rem.cota_energia_entrada_msnm == pytest.approx(
        ENTRADA + o["HW"], abs=TOL_BISECCION)
    assert rem.longitud_minima_m == pytest.approx(0.0, abs=TOL_BISECCION)
    assert "no levanta" in rem.aviso and "VC3" in rem.aviso


# C1-L2 de la candidata de la iteracion 17 (corrida A, 2026-12-06): el caso
# que el remanso daba como «levanta 0.011 m» y VC3 como «no». Los numeros son
# los de `informe.json` de la corrida: seccion medida del canal, Q, HW y TW.
C1L2_CANAL = SeccionReceptor(b_m=1.5, z_HV=0.711, S=0.00145, n=0.027,
                             altura_total_m=0.95)
C1L2_Q, C1L2_HW, C1L2_TW = 0.851, 0.6042074545054168, 0.5928569758954385


def test_C1L2_de_la_iteracion_17_ya_no_se_contradice():
    rem = M7.remanso_canal(punto=_punto(), cota_entrada_msnm=12.549,
                           HW=C1L2_HW, Q=C1L2_Q, seccion_canal=C1L2_CANAL)
    # Antes: sobreelevacion = HW - y_n = +0.0114 m y «AL MENOS 7.8 m».
    assert C1L2_HW - rem.y_normal_canal_m > 0.011
    # Ahora: ni la energia ni la lamina suben, y no hay remanso.
    assert rem.sobreelevacion_energia_m < -0.017
    assert rem.sobreelevacion_m < 0
    assert rem.longitud_minima_m == pytest.approx(0.0, abs=TOL_BISECCION)
    assert "AL MENOS" not in rem.aviso


# ===========================================================================
# 4 · La rasante deja de ser «diferida por alcance»
# ===========================================================================

def test_un_paso_de_canal_ya_no_lleva_la_rasante_diferida_por_alcance():
    informe = V.correr_juego(V.juego_completo())
    c01 = next(p for p in informe.puntos if p.punto.id == "C-01")
    diferidos = [b for b in c01.bloqueos
                 if b.tipo is TipoDeBloqueo.DIFERIDO_POR_ALCANCE]
    assert not diferidos, [b.etapa for b in diferidos]
    assert not any("rasante hidraulica, no" in b.etapa for b in c01.bloqueos)
    # Y la evalua VC3, con veredicto, en la tabla de la Fase 5.
    vc3 = next(v for _, v in c01.verificaciones() if v.codigo == "VC3")
    assert vc3.paso.veredicto is not None
    assert "sobreelevacion" in vc3.paso.que


def test_la_nota_de_VC1_remite_a_VC3_y_ya_no_dice_que_falta():
    assert "La primera la verifica VC3" in M5.NOTA_VC1_LO_QUE_NO_MIDE
    assert "NO verifica la primera" not in M5.NOTA_VC1_LO_QUE_NO_MIDE
    assert "VC1 y VC3" in M5.NOTA_ALCANCE_FAMILIA_C


def test_la_CLI_no_llama_criterio_a_un_dato_externo():
    """Ficha VE3-06: F es un dato de --datos-externos, no un criterio."""
    informe = V.correr_juego(V.juego_completo())
    texto = cli.volcar(informe)
    assert "umbral del dato externo 'desnivel_perfil_canal_m'" in texto
    assert "umbral del criterio 'desnivel_perfil_canal_m'" not in texto


# ===========================================================================
# 5 · El registro: las citas nuevas existen y sostienen sus fundamentos
# ===========================================================================

@pytest.mark.parametrize("cita_id", [
    "HDS5_3ED.3.1.4#HW_ENERGIA", "HDS5_3ED.3.1.4#VELOCIDAD_LLEGADA",
    "HDS5_3ED.3.1.4#VELOCIDADES", "HDS5_3ED.3.1.4#PERDIDA_SALIDA",
    "USBR_DSCS.2-5#PLANTILLA"])
def test_las_citas_de_la_rasante_estan_en_el_registro(cita_id):
    reg = registro.construir()
    c = reg.cita(cita_id)
    assert c.verificado is not None
    citada = {cid for f in (reg.fundamento("F7.VC3"),
                            reg.fundamento("F7.REMANSO_CANAL"))
              for cid in f.citas}
    assert cita_id in citada
