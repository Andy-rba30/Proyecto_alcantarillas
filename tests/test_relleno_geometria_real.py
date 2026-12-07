"""
tests/test_relleno_geometria_real.py
====================================
El relleno para estructuras (EG-2013 502.A, paso 11.9) medido con la
GEOMETRIA REAL de la obra a lo largo del conducto: secciones cada
'separacion_secciones_relleno_m' [N→] (EG-2013 102.03 d., por analogia) y en
cada quiebre, con el fondo y la clave en su pendiente, el terreno lineal
entre los pies de los cabezales y la superficie del terraplen (subrasante
del perfil de la via bajo la plataforma, el talud hacia cada cabezal). El
prisma del cierre C2 queda como comprobacion.

Los numeros esperados se escriben A MANO, sobre la geometria de prueba de
`tests/test_M12_metrados.py`: un tubo de 1.00 m de pared 0.10 m (Bc = 1.20,
zanja de 1.80 m) entre dos cabezales a 12 m, pendiente 0.01, fondo exterior
99.80 - 0.01·x, zanja entre x = 1.8 y x = 10.2. Con h_s = 0.30 la linea
clave + h_s es 101.30 - 0.01·x. El talud de archivo es 2.0 H:V y el
bordillo 0.15 m: el relleno retenido por un cabezal de coronacion C esta a
C - 0.15, contra su trasdos (x = 0.3 en la entrada, x = 11.7 en la salida).
"""

import math
from types import SimpleNamespace

import pytest

from src import criterios_adoptados as ca
from src.constantes_normativas import (CITA_SEPARACION_SECCIONES_EG2013,
                                       SEPARACION_SECCIONES_QUIEBRES_EG2013_M)
from src.modelos import FormaSeccion, SeccionRectangular
from src.modulos import M12_metrados as M12
from tests.test_cierre_c2_metrados import (A_EXT, BC, L_Z, X_A, X_B, _coronar,
                                           _cotas, _punto_relleno, _relleno)
from tests.test_M12_metrados import _cabezal, _material

TOL = 1e-6
W = BC + 0.60                     # 1.80 m, la zanja del tubo
ALTA = (101.4, 101.0)             # coronaciones con las que el talud no corta


def _zanja(renglones):
    (r,) = renglones
    return dict(r.desglose)[M12.PARTE_RELLENO_CONDUCTO]


def _magnitud(renglon, simbolo):
    return next(m for m in renglon.paso.sustitucion if m.simbolo == simbolo)


PRISMA = W * (BC + 0.30) * L_Z - A_EXT * L_Z


# ===========================================================================
# La ficha de la separacion
# ===========================================================================

def test_la_separacion_es_la_de_los_quiebres_del_eg2013_por_analogia():
    criterio = ca.CRITERIOS[M12.CRITERIO_SEPARACION_SECCIONES]
    assert criterio.etiqueta == "N->"
    assert ca.valor(M12.CRITERIO_SEPARACION_SECCIONES) == pytest.approx(
        SEPARACION_SECCIONES_QUIEBRES_EG2013_M, abs=TOL)
    assert CITA_SEPARACION_SECCIONES_EG2013 in criterio.justificacion


# ===========================================================================
# Oraculos a mano
# ===========================================================================

def test_terreno_bajo_el_tope_y_taludes_altos_dan_el_prisma_exacto():
    """Nada corta la linea clave + h_s: cada seccion tiene la misma area,
    W·(Bc + 0.30) - A_ext, y el volumen es el del prisma."""
    r = _relleno(coronacion=ALTA)
    assert _zanja(r) == pytest.approx(PRISMA, abs=TOL)
    assert _magnitud(r[0], "V_prisma").valor == pytest.approx(PRISMA,
                                                              abs=TOL)
    assert _magnitud(r[0], "diferencia").valor == pytest.approx(0.0,
                                                                abs=TOL)


def test_el_talud_de_salida_corta_un_triangulo():
    """
    Salida con coronacion 100.40: relleno retenido a 100.25 en x = 11.7 y
    talud 100.25 + (11.7 - x)/2. Corta a clave + h_s donde
    101.30 - 0.01 x = 100.25 + 5.85 - 0.5 x, x* = 4.80/0.49. Hasta el borde
    del talon (10.2) el tope baja con el talud y el relleno pierde un
    triangulo de base 10.2 - x* y altura 0.49·(10.2 - x*) (en 10.2 el talud,
    101.00, sigue sobre la clave, 100.898):
        V = prisma - W·0.49·(10.2 - x*)²/2
    """
    x_c = 4.80 / 0.49
    esperado = PRISMA - W * 0.49 * (X_B - x_c) ** 2 / 2
    r = _relleno(coronacion=(101.4, 100.4))
    assert _zanja(r) == pytest.approx(esperado, abs=TOL)
    assert _magnitud(r[0], "V_prisma").valor == pytest.approx(PRISMA,
                                                              abs=TOL)


def test_con_esviaje_el_talud_es_mas_tendido_sobre_el_eje():
    """
    Esviaje de 60 grados: k = 2 y el talud baja 1 m cada 2·2 = 4 m del
    conducto. Salida con coronacion 100.80: talud 100.65 + (11.7 - x)/4,
    que corta a 101.30 - 0.01 x en x* = 2.275/0.24; en 10.2 vale 101.025,
    sobre la clave (100.898):
        V = prisma - W·0.24·(10.2 - x*)²/2
    """
    x_c = 2.275 / 0.24
    esperado = PRISMA - W * 0.24 * (X_B - x_c) ** 2 / 2
    r = _relleno(coronacion=(101.4, 100.8), esviaje=60.0)
    assert _zanja(r) == pytest.approx(esperado, abs=TOL)


def test_el_terreno_inclinado_sobre_el_tope_sube_el_relleno():
    """
    Pie de entrada a 102.0 (desplante 101.0) y de salida a 99.0: terreno
    102.0 - 0.25·x. En el borde del talon (1.8) el terreno, 101.55, queda
    0.268 m sobre clave + h_s (101.282) y la corta en 102 - 0.25 x = 101.30
    - 0.01 x, x* = 0.70/0.24. Hasta ahi la zanja se rellena hasta el
    terreno: un triangulo mas,
        V = prisma + W·0.268·(x* - 1.8)/2,
    igual con el prisma, que tambien sube al terreno.
    """
    x_c = 0.70 / 0.24
    esperado = PRISMA + W * 0.268 * (x_c - X_A) / 2
    cab = _coronar(_cabezal(), 103.0, 101.0)
    cab.entrada.cota_desplante = 101.0
    ca.establecer_valor_dinamico(M12.CRITERIO_RELLENO_SOBRE_CLAVE, 0.30)
    try:
        (r,) = M12.renglones_relleno_estructuras(
            punto=_punto_relleno(), **_cotas(cabezal=cab))
    finally:
        ca.quitar_valor_dinamico(M12.CRITERIO_RELLENO_SOBRE_CLAVE)
    assert dict(r.desglose)[M12.PARTE_RELLENO_CONDUCTO] == pytest.approx(
        esperado, abs=TOL)
    assert _magnitud(r, "V_prisma").valor == pytest.approx(esperado,
                                                           abs=TOL)


def test_el_perfil_de_la_via_baja_la_subrasante_bajo_la_plataforma():
    """
    Rasante del cruce 102.0 y subrasante 101.5: paquete de 0.50 m. Perfil
    (4.0, 101.8) y (8.0, 101.6): subrasante 101.30 hasta x = 4, baja a
    101.10 en x = 8 y sigue a 101.10. Corta a clave + h_s (101.30 - 0.01 x)
    en x = 5; el deficit sube a 0.12 en x = 8 y baja a 0.098 en 10.2:
        V = prisma - W·[0.12·3/2 + (0.12 + 0.098)/2·2.2]
    La subrasante del cruce (101.5) no corta: el prisma no ve nada.
    """
    perfil = SimpleNamespace(puntos=((4.0, 101.8), (8.0, 101.6)),
                             pendiente=0.01)
    esperado = PRISMA - W * (0.12 * 3 / 2 + (0.12 + 0.098) / 2 * 2.2)
    r = _relleno(subrasante=101.5, perfil=perfil, coronacion=ALTA)
    assert _zanja(r) == pytest.approx(esperado, abs=TOL)
    assert _magnitud(r[0], "V_prisma").valor == pytest.approx(PRISMA,
                                                              abs=TOL)
    dif = _magnitud(r[0], "diferencia").valor
    assert dif == pytest.approx(100 * (esperado - PRISMA) / PRISMA, abs=TOL)


# ===========================================================================
# Las secciones y la parte sobre el terreno
# ===========================================================================

def _por_secciones(cab, h_s=0.30, separacion=5.0, perfil=None,
                   subrasante=103.0, **kw):
    datos = _cotas(cabezal=cab, **kw)
    z = M12.zanja_del_conducto(**datos)
    sup = M12.superficie_del_terraplen(
        punto=_punto_relleno(subrasante, perfil), cabezal=cab)
    return M12.relleno_del_conducto_por_secciones(
        zanja=z, superficie=sup, h_s=h_s, separacion=separacion,
        seccion=datos["seccion"], espesor=datos["espesor"], celdas=1)


def _cab(entrada=101.4, salida=100.4):
    return _coronar(_cabezal(), entrada, salida)


def test_las_secciones_toman_cada_quiebre_y_la_separacion_no_cambia_el_volumen():
    """Cada 5 m desde 1.8 (1.8, 6.8, 10.2) mas el cruce del talud de salida
    con clave + h_s (x* = 4.80/0.49); con 0.5 m, muchas mas secciones y el
    mismo volumen: el trapecio es exacto entre quiebres."""
    gruesa = _por_secciones(_cab())
    fina = _por_secciones(_cab(), separacion=0.5)
    assert any(abs(x - 4.80 / 0.49) < TOL for x in gruesa.xs)
    assert {1.8, 6.8, 10.2} <= {round(x, 9) for x in gruesa.xs}
    assert len(fina.xs) > len(gruesa.xs)
    assert fina.volumen == pytest.approx(gruesa.volumen, abs=TOL)


def test_el_relleno_sobre_el_terreno_es_todo_si_el_conducto_va_en_relleno():
    """Pies a 99.0 en los dos extremos: el terreno queda bajo el fondo
    exterior (99.70 a 99.78) en toda la zanja y todo el relleno del
    conducto esta sobre el terreno."""
    cab = _cab()
    cab.entrada.cota_desplante = 98.0
    r = _por_secciones(cab)
    assert r.volumen_sobre_terreno == pytest.approx(r.volumen, abs=TOL)


def test_el_relleno_sobre_el_terreno_es_nada_si_el_terreno_lo_tapa():
    """Pies a 103.0: el terreno queda sobre clave + h_s en toda la zanja,
    la zanja se rellena hasta el y nada del relleno esta sobre el."""
    cab = _cab(entrada=104.0, salida=104.0)
    cab.entrada.cota_desplante = 102.0
    cab.salida.cota_desplante = 102.0
    r = _por_secciones(cab)
    assert r.volumen_sobre_terreno == pytest.approx(0.0, abs=TOL)
    # el relleno sube del fondo (99.80 - 0.01 x) al terreno (103.0)
    x_m = (X_A + X_B) / 2
    assert r.volumen == pytest.approx(
        W * (3.2 + 0.01 * x_m) * L_Z - A_EXT * L_Z, abs=TOL)


def test_el_relleno_sobre_el_terreno_de_un_marco_a_mano():
    """
    Marco de 1.50 x 0.90 con pared 0.20 (Bc 1.90, canto 1.30, zanja 2.50
    con su cama). Pies a 100.3 en los dos extremos (desplantes 99.3): fondo
    exterior 99.7 - 0.01 x, terreno 100.3, clave + h_s = 101.3 - 0.01 x.
    La parte sobre el terreno, con el terreno entre el fondo y la clave:
        A_sobre = W·(tope - terreno) - Bc·(canto - (terreno - fondo))
                = 2.5·(1.0 - 0.01 x) - 1.9·(0.7 - 0.01 x)
    lineal: V_sobre = A_sobre en la media de x por L_zanja.
    """
    cab = _cab(entrada=102.0, salida=102.0)
    cab.entrada.cota_desplante = 99.3
    cab.salida.cota_desplante = 99.3
    marco = dict(material=_material(forma=FormaSeccion.RECTANGULAR),
                 seccion=SeccionRectangular(B=1.5, H=0.9), espesor=0.20)
    r = _por_secciones(cab, **marco)
    x_m = (X_A + X_B) / 2
    esperado = (2.5 * (1.0 - 0.01 * x_m) - 1.9 * (0.7 - 0.01 * x_m)) * L_Z
    assert r.volumen_sobre_terreno == pytest.approx(esperado, abs=TOL)


# ===========================================================================
# La memoria: el prisma como comprobacion y el limite con el terraplen
# ===========================================================================

def test_la_memoria_dice_el_prisma_y_el_limite_con_el_terraplen():
    (r,) = _relleno(coronacion=(101.4, 100.4))
    simbolos = {m.simbolo for m in r.paso.sustitucion}
    assert {"V_zanja", "V_prisma", "diferencia", "V_sobre_terreno",
            "V sobre el terreno", "V con el prisma", "secciones"} <= simbolos
    nota = r.paso.nota_del_proyecto
    assert "LIMITE CON EL TERRAPLEN DE LA VIA" in nota
    assert "INTERPOLA LINEALMENTE" in nota
    assert "Metrados y presupuesto" in nota
    assert CITA_SEPARACION_SECCIONES_EG2013 in r.paso.citas_textuales
    assert math.isfinite(r.cantidad)


def test_sin_el_relleno_retenido_por_el_cabezal_no_hay_talud():
    """Una geometria sin `cota_relleno_retenido` no dice donde arranca el
    talud: el renglon se detiene con el dato que falta, sin suponerlo."""
    from src.modelos import DatoFaltanteError
    cab = _cab()
    cab.salida.cota_relleno_retenido = None
    ca.establecer_valor_dinamico(M12.CRITERIO_RELLENO_SOBRE_CLAVE, 0.30)
    try:
        with pytest.raises(DatoFaltanteError, match="cota_relleno_retenido"):
            M12.renglones_relleno_estructuras(punto=_punto_relleno(),
                                              **_cotas(cabezal=cab))
    finally:
        ca.quitar_valor_dinamico(M12.CRITERIO_RELLENO_SOBRE_CLAVE)


def test_secciones_del_relleno_a_mano():
    """Dos rectas que se cruzan en x = 3 (z = x y z = 6 - x) y un vertice en
    x = 7, entre 0 y 10 con separacion 4: 0, 4, 8, 10, el vertice y el
    cruce."""
    a = M12.Polilinea(xs=(0.0, 10.0), zs=(0.0, 10.0))
    b = M12.Polilinea(xs=(0.0, 7.0, 10.0), zs=(6.0, -1.0, -1.0))
    xs = M12.secciones_del_relleno((a, b), 0.0, 10.0, 4.0)
    assert xs == pytest.approx((0.0, 3.0, 4.0, 7.0, 8.0, 10.0), abs=TOL)


def test_el_prisma_de_comprobacion_a_mano():
    """El prisma del cierre C2 con la subrasante alta: W·(Bc + 0.30)·L -
    A_ext·L; con la subrasante a 101.1 corta la linea clave + h_s."""
    z = M12.zanja_del_conducto(**_cotas())
    alto = M12.relleno_del_conducto_en_prisma(zanja=z, h_s=0.30,
                                              subrasante=103.0)
    assert alto == pytest.approx(PRISMA, abs=TOL)
    assert M12.relleno_del_conducto_en_prisma(
        zanja=z, h_s=0.30, subrasante=101.1) < alto


@pytest.mark.parametrize("como", ["superficie", "renglon"])
def test_sin_longitud_entre_cabezales_las_secciones_se_detienen(como):
    """La guarda de `zanja_del_conducto` (2e7d817) cubre tambien la
    integracion por secciones: sin `longitud_metrado` (Fase 9 sin cerrar)
    la superficie del terraplen y el renglon del relleno se detienen con
    DatoFaltanteError, no con un TypeError que tumba la corrida."""
    from src.modelos import DatoFaltanteError
    cab = _cab()
    cab.longitud_metrado = None
    cab.motivo_sin_longitud = "la Fase 9 no cerro"
    with pytest.raises(DatoFaltanteError, match="longitud_metrado"):
        if como == "superficie":
            M12.superficie_del_terraplen(punto=_punto_relleno(), cabezal=cab)
        else:
            M12.renglones_relleno_estructuras(punto=_punto_relleno(),
                                              **_cotas(cabezal=cab))
