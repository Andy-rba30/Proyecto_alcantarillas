"""
--- segunda auditoria Fable (2026-12-07), M-03 y decision e) --- RESERVA DE
LA LOSA SUPERIOR DEL MARCO FRENTE AL 3D ('aprovechamiento_max_losa_superior_
marco' [A], ficha VE-3D-01; `M8._reserva_de_la_losa_superior`).

El 3D de cascaras del conducto entero (docs/validacion_portico_3d.md,
seccion 7) dio en la losa superior, junto a la pared, M_u +5.4 a +10.0 % y
V_u +9.9 a +10.6 % sobre el portico 2D con la franja de 3.6.1.2.6b. La franja
es el metodo de la norma y se mantiene; el proyecto ADOPTA que la losa
superior no use mas de f = 0.90 de su resistencia (1/0.90 = 1.11 cubre el
10.6 %). Se cierra como los demas limites:

  1. La ficha, el fundamento y la cita (el PERMISO de 3.6.1.2.6a).
  2. La flexion la cierra MAS ACERO: el acero adoptado es el de M_u/f, el
     de resistencia (A1, el normativo) no cambia.
  3. El cortante del procedimiento simplificado (beta = 2) no depende del
     acero: la fila A2-3D lo dice y la salida son cartelas o mas canto; el
     marco de E-10 que con el limite de la norma cerraba con cartela de
     0.15 m cierra con 0.20 m.
  4. Las filas son solo de la losa superior, y con f = 1 no hay ninguna.
  5. La segunda linea: el consumidor (M8) y el armado (M9) rechazan una
     fraccion fuera de (0, 1].
"""

import pytest

from src import criterios_adoptados as ca
from src.criterios._base import NIVEL_EXPEDIENTE
from src.modelos import DatoInvalidoError
from src.modulos import M8_estructural as M8
from src.modulos import M9_cabezal as M9
from src.modulos.M9_cabezal import armado_secciones as ARM
from src.normativa import citas as C
from src.normativa import fundamentos as F
from tests.apoyo.aproximacion import REL_TRANSPORTE
from tests.test_cartelas_portico import (B_E10, CON_CARTELAS,
                                         DECLARACIONES_E10, H_E10, H_REL_E10)
from tests.test_ve5_portico_marco import _disenar, a01  # noqa: F401

CLAVE = M8.CRITERIO_APROVECHAMIENTO_LOSA_SUPERIOR
F_ARCHIVO = 0.90
FILAS_3D = (M8.FILA_RESERVA_FLEXION, M8.FILA_RESERVA_CORTANTE)

# El marco de E-10 (5.50 x 0.80, t = 0.45 m, 1.50 m de relleno) con la
# reserva de archivo: con y sin cartelas.
E10_CON_RESERVA = dict(DECLARACIONES_E10, **{CLAVE: F_ARCHIVO})
E10_CARTELAS_CON_RESERVA = dict(CON_CARTELAS, **{CLAVE: F_ARCHIVO})

# Un marco de 2.00 x 1.50 con t = 0.25 m y 1.00 m de relleno, que cumple con
# y sin reserva: en el centro de la losa superior M_u / phi·M_n es 0.93 con
# el acero de resistencia.
B_F, H_F, T_F, H_REL_F = 2.00, 1.50, 0.25, 1.00
FLEXION = dict(DECLARACIONES_E10, espesor_pared_cajon=T_F,
               secciones_cajon_normalizadas=((B_F, H_F),))


def _filas(d, fila=None):
    return [v for v in d.verificaciones
            if v.codigo.split(".")[0] in ((fila,) if fila else FILAS_3D)]


def _armado(d, clave):
    return next(a for a in d.armados if a.clave == clave)


# ===========================================================================
# 1. La ficha, el fundamento y la cita
# ===========================================================================

def test_la_ficha_es_A_de_expediente_con_su_ventana_y_su_fuente():
    c = ca.CRITERIOS[CLAVE]
    assert (c.etiqueta, c.nivel) == ("A", NIVEL_EXPEDIENTE)
    assert c.valor == pytest.approx(F_ARCHIVO, rel=REL_TRANSPORTE)
    assert tuple(c.sensibilidad) == pytest.approx((0.85, 1.00),
                                                  rel=REL_TRANSPORTE)
    assert c.positivo
    assert "VE-3D-01" in c.fuente
    assert "docs/validacion_portico_3d.md" in c.fuente
    # el margen cubre el mayor exceso medido del 3D (+10.6 % en V_u)
    assert 1 / c.valor > 1.106


def test_el_fundamento_cita_el_permiso_del_metodo_mas_preciso():
    f = F.FUNDAMENTOS["F8.PORTICO_RESERVA_3D"]
    assert "AASHTO_LRFD_9.3.6.1.2.6a#MAS_PRECISO" in f.citas
    cita = C.CITAS["AASHTO_LRFD_9.3.6.1.2.6a#MAS_PRECISO"]
    assert cita.caracter == C.Caracter.PERMISO
    assert cita.pagina_pdf == 80
    assert "More precise methods of analysis may be used" in (
        cita.texto_literal.texto)


# ===========================================================================
# 2. La flexion: mas acero
# ===========================================================================

def test_la_flexion_de_la_losa_superior_se_arma_para_M_u_entre_f(a01):
    """El centro de la losa superior: con f = 1 la demanda entre capacidad
    es 0.93; con f = 0.90 el acero sube hasta dejarla por debajo de 0.90 y
    el portico sigue cumpliendo. El acero de RESISTENCIA no cambia (es el de
    la norma: lo compara la validacion con SAP2000)."""
    clave = "losa_superior_1_centro.interior"
    d_sin = _disenar(a01, H_rel=H_REL_F, declaraciones=FLEXION, B=B_F, H=H_F)
    d_con = _disenar(a01, H_rel=H_REL_F,
                     declaraciones=dict(FLEXION, **{CLAVE: F_ARCHIVO}),
                     B=B_F, H=H_F)
    assert d_sin.cumple and d_con.cumple
    sin, con = _armado(d_sin, clave), _armado(d_con, clave)
    assert sin.aprovechamiento_flexion > F_ARCHIVO
    assert con.aprovechamiento_flexion <= F_ARCHIVO
    assert con.As_resistencia == pytest.approx(sin.As_resistencia,
                                               rel=REL_TRANSPORTE)
    assert con.As_reserva > con.As_resistencia
    assert con.As_adoptado == pytest.approx(con.As_reserva,
                                            rel=REL_TRANSPORTE)
    assert "reserva de la losa superior" in con.gobierna
    # sin reserva el armado es el de siempre
    assert sin.As_reserva is None and sin.aprovechamiento_maximo is None


def test_la_fila_A1_3D_cumple_y_dice_el_acero_que_pidio_la_reserva(a01):
    d = _disenar(a01, H_rel=H_REL_F,
                 declaraciones=dict(FLEXION, **{CLAVE: F_ARCHIVO}),
                 B=B_F, H=H_F)
    v = next(v for v in _filas(d, M8.FILA_RESERVA_FLEXION)
             if v.codigo.endswith("losa_superior_1_centro.interior"))
    assert v.cumple
    assert v.valor_admisible == pytest.approx(F_ARCHIVO, rel=REL_TRANSPORTE)
    p = v.paso
    assert p.fundamento_id == "F8.PORTICO_RESERVA_3D"
    assert M8.CITA_RESERVA_3D in p.citas_textuales
    assert p.umbral.criterio_aplicado == CLAVE
    assert "lo pide la reserva" in p.nota_del_proyecto
    assert "VE-3D-01" in p.nota_del_proyecto


# ===========================================================================
# 3. El cortante: cartelas o canto
# ===========================================================================

def test_el_cortante_simplificado_no_lo_cierra_el_acero(a01):
    """El marco de 2.00 x 1.50 con t = 0.20 m: junto a la pared el cortante
    del procedimiento simplificado pasa de f; la fila lo dice y nombra la
    salida."""
    d = _disenar(a01)
    v = next(v for v in _filas(d, M8.FILA_RESERVA_CORTANTE)
             if v.codigo.endswith("losa_superior_1_izquierda.exterior"))
    assert not v.cumple
    a = _armado(d, "losa_superior_1_izquierda.exterior")
    assert a.cortante_simplificado
    explicacion = v.paso.veredicto.explicacion
    assert "simplificado" in explicacion
    assert M8.CRITERIO_CARTELAS_PORTICO in explicacion
    assert "canto" in explicacion
    # y el portico no cierra: queda la busqueda del canto
    assert not d.cumple and d.canto_que_cierra_m is not None


def test_con_la_reserva_el_marco_de_E10_cierra_con_cartela_de_020(a01):
    """Con el limite de la norma (f = 1) cerraba con 0.15 m
    (tests/test_cartelas_portico.py); con f = 0.90 el cortante de los bordes
    de la losa superior pide 0.20 m."""
    d = _disenar(a01, H_rel=H_REL_E10, declaraciones=E10_CARTELAS_CON_RESERVA,
                 B=B_E10, H=H_E10)
    assert d.cumple
    assert d.geometria.cartela_m == pytest.approx(0.20, rel=REL_TRANSPORTE)
    assert d.canto_que_cierra_m is None
    assert all(v.cumple for v in _filas(d))
    assert max(v.valor_obtenido for v in _filas(d)) <= F_ARCHIVO
    p = next(p for p in d.pasos
             if p.codigo == M8.CODIGO_PASO_PORTICO_CARTELA)
    assert M8.FILA_RESERVA_CORTANTE in p.nota_del_proyecto


def test_sin_cartelas_el_cortante_de_la_reserva_sigue_al_canto(a01):
    """Sin cartelas, junto a la pared el cortante del procedimiento general
    con V_u/f pide mas acero longitudinal del que da el catalogo: el armado
    vuelve al de la norma (A2 no queda peor que sin reserva) y A2-3D lo
    dice, con el motivo."""
    clave = "losa_superior_1_izquierda.exterior"
    d = _disenar(a01, H_rel=H_REL_E10, declaraciones=E10_CON_RESERVA,
                 B=B_E10, H=H_E10)
    sin = _disenar(a01, H_rel=H_REL_E10, declaraciones=DECLARACIONES_E10,
                   B=B_E10, H=H_E10)
    assert not d.cumple
    malas = {v.codigo for v in _filas(d) if not v.cumple}
    assert malas == {
        f"{M8.FILA_RESERVA_CORTANTE}.losa_superior_1_izquierda.exterior",
        f"{M8.FILA_RESERVA_CORTANTE}.losa_superior_1_derecha.exterior"}
    a, a_sin = _armado(d, clave), _armado(sin, clave)
    assert not a.cortante_simplificado
    assert "cortante del procedimiento general" in a.reserva_no_adoptada
    assert a.As_adoptado == pytest.approx(a_sin.As_adoptado,
                                          rel=REL_TRANSPORTE)
    assert a.aprovechamiento_cortante == pytest.approx(
        a_sin.aprovechamiento_cortante, rel=REL_TRANSPORTE)
    v = next(v for v in _filas(d, M8.FILA_RESERVA_CORTANTE)
             if v.codigo.endswith(clave))
    assert a.reserva_no_adoptada in v.paso.veredicto.explicacion
    assert d.canto_que_cierra_m is not None


# ===========================================================================
# 4. Solo la losa superior, y nada con f = 1
# ===========================================================================

def test_las_filas_son_solo_de_la_losa_superior(a01):
    d = _disenar(a01, H_rel=H_REL_E10, declaraciones=E10_CON_RESERVA,
                 B=B_E10, H=H_E10)
    filas = _filas(d)
    assert filas
    assert all(v.codigo.split(".", 1)[1].startswith(M8.MIEMBRO_LOSA_SUPERIOR)
               for v in filas)
    # dos filas por cara armada de la losa superior
    superiores = [a for a in d.armados
                  if a.clave.startswith(M8.MIEMBRO_LOSA_SUPERIOR)]
    assert len(filas) == len(FILAS_3D) * len(superiores)
    assert all(a.As_reserva is None for a in d.armados
               if not a.clave.startswith(M8.MIEMBRO_LOSA_SUPERIOR))


def test_con_f_igual_a_uno_no_hay_reserva(a01):
    d = _disenar(a01, H_rel=H_REL_E10, declaraciones=DECLARACIONES_E10,
                 B=B_E10, H=H_E10)
    assert not _filas(d)
    assert all(a.As_reserva is None for a in d.armados)


# ===========================================================================
# 5. La segunda linea
# ===========================================================================

@pytest.mark.parametrize("valor", (0.0, -0.5, 1.2, True, None, "0.9",
                                   float("nan")))
def test_una_fraccion_fuera_de_0_1_se_detiene_en_el_consumidor(valor,
                                                             monkeypatch):
    monkeypatch.setattr(M8.ca, "valor", lambda clave: valor)
    with pytest.raises(DatoInvalidoError) as exc:
        M8.aprovechamiento_de_la_losa_superior(id_punto="X")
    assert CLAVE in str(exc.value)


@pytest.fixture(scope="module")
def argumentos_de_un_armado():
    """Los argumentos con que M8 arma una cara de la losa superior."""
    from tests.fixtures.casos_patron import CP_FASE_8_ESTRUCTURAL as CP
    vistos = []
    real = M9.diseno_flexion_corte

    def espia(**kw):
        vistos.append(kw)
        return real(**kw)

    M9.diseno_flexion_corte = espia
    try:
        _disenar(CP["punto_A01"](), H_rel=H_REL_E10,
                 declaraciones=E10_CON_RESERVA, B=B_E10, H=H_E10)
    finally:
        M9.diseno_flexion_corte = real
    return next(kw for kw in vistos
                if kw.get("aprovechamiento_maximo") is not None)


@pytest.mark.parametrize("valor", (0.0, -0.1, 1.5, True, float("inf"),
                                   float("nan")))
def test_el_armado_rechaza_una_fraccion_fuera_de_0_1(argumentos_de_un_armado,
                                                     valor):
    kw = dict(argumentos_de_un_armado, aprovechamiento_maximo=valor)
    with pytest.raises(DatoInvalidoError) as exc:
        ARM.diseno_flexion_corte(**kw)
    assert "aprovechamiento_maximo" in str(exc.value)


def test_el_armado_con_f_valido_es_el_de_M8(argumentos_de_un_armado):
    a = ARM.diseno_flexion_corte(**argumentos_de_un_armado)
    assert a.aprovechamiento_maximo == pytest.approx(F_ARCHIVO,
                                                     rel=REL_TRANSPORTE)
    assert a.aprovechamiento_flexion <= F_ARCHIVO
