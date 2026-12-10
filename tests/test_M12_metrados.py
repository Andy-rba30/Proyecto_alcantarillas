"""
tests/test_M12_metrados.py
==========================
VE-5 (lote «met», item 8 del censo): Fase 11 de la v8, entregables 8 y 9.

    8. Metrados referidos a las partidas del EG-2013 (`M12_metrados`).
    9. Cuadro de compatibilidad rasante-alcantarilla (la salida de 7.A).

EL CASO PATRON ESTA CALCULADO A MANO EN EL TEST, no con las funciones del
modulo: cada numero esperado se escribe con la aritmetica de la regla de
medicion de su Seccion (EG-2013 501.09, 503.12, 504.10, 506.14, 506.06,
506.07, 511.13) sobre una geometria de cabezal de numeros redondos. La
geometria es un TANTEO de prueba (los objetos de la Fase 9 armados a mano),
no la de ningun proyecto.

Y una corrida de punta a punta (la de referencia `expediente_cabezal`) fija
que el servicio arma el metrado detras de la Fase 9, que lo que no se puede
medir es un `Bloqueo` con su criterio, y que declarar el criterio libera el
renglon.
"""

import json
import math
from types import SimpleNamespace

import pytest

from src import criterios_adoptados as ca
from src.constantes_fisicas import G
from src.constantes_normativas import PESO_BARRA_KG_M_EG2013
from src.modelos import (CriterioPendienteError, DatoFaltanteError,
                         DatoInvalidoError,
                         ESTADO_RASANTE_COMPATIBLE, ESTADO_RASANTE_SIN_TAMIZADO,
                         ESTADO_RASANTE_SUBIR, FormaSeccion,
                         MetodoNoEvaluableError, MetradoDelPunto,
                         RUBROS_DE_METRADO, SeccionCircular, TipoDeBloqueo,
                         TipoMaterial)
from src.modulos import M12_metrados as M12
from src.modulos.M9_cabezal import TIPO_GRAVEDAD, TIPO_VOLADIZO
from tests.apoyo.aproximacion import ABS_CERO, REL_TRANSPORTE
from tests.apoyo.criterios import declarados, sin_valor
from tests.fixtures.casos_patron import CP_M12_METRADOS as CP

TOL = 1e-6
TOL_CP = 1e-5          # las cifras del caso patron van a seis decimales
TOL_DOCSTRING = 1e-3   # las areas que la docstring escribe a cuatro decimales


# ===========================================================================
# El caso patron: la geometria de prueba
# ===========================================================================

D, T = 1.0, 0.10                      # tubo de concreto reforzado, pared
BC = D + 2 * T                        # 1.20 m, diametro exterior
A_EXT = math.pi * BC ** 2 / 4         # 1.130973 m2, el vano
L_MET, S = 12.0, 0.01                 # longitud de metrado, pendiente
SOLERA_E, SOLERA_S = 99.90, 99.78     # fondo del conducto en los extremos
NF, TERRENO = 0.10, 99.85              # freatico, a 99.75 msnm


def _losa(terreno, solera):
    """--- segunda auditoria Fable (M-07) --- la cara superior de la losa
    en la solera del extremo; el dentellon, 0.80 m bajo el terreno del pie."""
    return SimpleNamespace(longitud=1.5, espesor=0.30,
                           profundidad_dentellon=0.80, ancho_dentellon=0.40,
                           cota_terreno=terreno,
                           cota_base_dentellon=terreno - 0.80,
                           cota_cara_superior=solera)


def _aleros_45():
    return SimpleNamespace(angulo_grados=45.0, angulo_largo_grados=45.0,
                           longitud_corto=2.0, longitud_largo=2.0,
                           altura_inicial=2.0, altura_final=0.4,
                           espesor=0.30, ancho_zapata=3.0,
                           espesor_zapata=0.40)


def _geometria(extremo, *, desplante, aleros=None, tipo=TIPO_VOLADIZO):
    solera = SOLERA_E if extremo == "entrada" else SOLERA_S
    return SimpleNamespace(
        extremo=extremo, tipo=tipo, H=2.0, B=3.0, D_f=1.0,
        espesor_corona=0.30, espesor_base_muro=0.30, espesor_zapata=0.40,
        ancho_talon=1.5, longitud=1.8, cota_desplante=desplante,
        aleros=aleros, losa=_losa(desplante + 1.0, solera))


def _barra(designacion, s):
    return SimpleNamespace(designacion=designacion, espaciamiento=s,
                           texto=f"Ø {designacion}\" @ {s:.3f} m")


def _armado(extremo):
    fila = SimpleNamespace
    return SimpleNamespace(extremo=extremo, fc_mpa=21.0, fy_mpa=420.0,
                           tabla=(
        fila(elemento="pantalla",
             posicion="pantalla: trasdos (contra el relleno), armadura "
                      "vertical", barra=_barra("1/2", 0.20)),
        fila(elemento="pantalla",
             posicion="pantalla: armadura horizontal, cada cara",
             barra=_barra("3/8", 0.25)),
        fila(elemento="zapata",
             posicion="punta: inferior (contra el terreno), armadura "
                      "transversal", barra=_barra("1/2", 0.25))))


def _cabezal():
    """Entrada: cabezal recto (sin aleros), pie a 100.0 msnm. Salida: con
    dos aleros a 45 grados de 2.0 m, pie a 99.0 msnm. Los dos armados."""
    return SimpleNamespace(
        id_punto="P-1", longitud_metrado=L_MET, motivo_sin_longitud="",
        entrada=_geometria("entrada", desplante=99.0),
        salida=_geometria("salida", desplante=98.0, aleros=_aleros_45()),
        armado=(_armado("entrada"), _armado("salida")))


def _material(tipo=TipoMaterial.CONCRETO_REFORZADO,
              forma=FormaSeccion.CIRCULAR):
    return SimpleNamespace(tipo=tipo, forma=forma)


class _Punto(SimpleNamespace):
    def exigir(self, campo):
        valor = getattr(self, campo)
        if valor is None:
            raise DatoFaltanteError(campo, id_punto=self.id)
        return valor


def _punto(**kw):
    datos = dict(id="P-1", progresiva_display="0+100",
                 familia=SimpleNamespace(value="A"), cota_rasante=102.0,
                 sucs_fundacion="SP-SM", cota_terreno=TERRENO,
                 NF_profundidad_m=NF)
    datos.update(kw)
    return _Punto(**datos)


# ===========================================================================
# Conducto (EG-2013 506.14)
# ===========================================================================

def test_conducto_entre_caras_exteriores_siguiendo_la_pendiente():
    (r,) = M12.renglones_conducto(
        material=_material(), seccion=SeccionCircular(D=D), celdas=1,
        espesor=T, cabezal=_cabezal(), S=S)
    # 12.0 · sqrt(1 + 0.01^2) = 12.00059998
    assert r.cantidad == pytest.approx(12.0 * math.sqrt(1.0001), abs=TOL)
    assert r.cantidad == pytest.approx(CP["conducto_m"], abs=TOL_CP)
    assert (r.partida, r.unidad) == ("506.A", "m")
    assert "1000 mm" in r.descripcion
    assert r.paso.formula_cita_id == "EG2013.506.14#LONGITUD"


def test_sin_longitud_de_metrado_el_conducto_no_se_mide():
    c = _cabezal()
    c.longitud_metrado = None
    c.motivo_sin_longitud = "sin coronacion"
    with pytest.raises(DatoFaltanteError, match="longitud_metrado"):
        M12.renglones_conducto(material=_material(),
                               seccion=SeccionCircular(D=D), celdas=1,
                               espesor=T, cabezal=c, S=S)


# ===========================================================================
# Excavacion (EG-2013 501.09, 506.06, 506.07, 501.04, 501.01)
# ===========================================================================

def _excavacion(**kw):
    datos = dict(punto=_punto(), material=_material(),
                 seccion=SeccionCircular(D=D), celdas=1, espesor=T,
                 cabezal=_cabezal(), cota_solera_entrada=SOLERA_E,
                 cota_solera_salida=SOLERA_S)
    datos.update(kw)
    return M12.renglones_excavacion(**datos)


def _por_elemento(renglones):
    return {r.elemento: r for r in renglones}


def test_zanja_del_conducto_a_mano():
    """
    W = Bc + 0.60 = 1.80 m (506.06); fondo = solera - t - 0.15 (506.07).
    x medido desde la cara exterior del muro de entrada sobre L = 12 m:
        terreno(x) = 100.0 - x/12          (pies 100.0 y 99.0)
        fondo(x)   = 99.65 - 0.01·x        (99.90 - 0.25 ; 99.78 - 0.25)
        d(x)       = 0.35 - (1/12 - 0.01)·x
    La zanja corre entre los talones: x_a = 0.3 + 1.5 = 1.8 y x_b = 10.2.
    El freatico esta a 99.85 - 0.10 = 99.75 msnm y el terreno lo corta en
    x = 3.0: hasta ahi va en seco el triangulo de 0.10 m de alto, y de ahi en
    adelante va bajo agua todo lo que se excava.
    """
    pendiente = 1 / 12 - 0.01
    d_a = 0.35 - pendiente * 1.8
    d_b = 0.35 - pendiente * 10.2
    L = 10.2 - 1.8
    assert d_a > 0 > d_b
    # la parte positiva es un triangulo
    corte = L * d_a / (d_a - d_b)
    V = 1.80 * d_a * corte / 2
    V_agua = V - 1.80 * 0.10 * (3.0 - 1.8) / 2
    r = _por_elemento(_excavacion())
    seco = r["zanja del conducto, en seco"]
    agua = r["zanja del conducto, bajo agua (bajo el nivel freatico)"]
    assert seco.cantidad == pytest.approx(V - V_agua, abs=TOL)
    assert agua.cantidad == pytest.approx(V_agua, abs=TOL)
    assert (seco.partida, agua.partida) == ("501.C", "501.D")
    assert V == pytest.approx(CP["zanja_m3"], abs=TOL_CP)
    assert V_agua == pytest.approx(CP["zanja_agua_m3"], abs=TOL_CP)
    assert seco.unidad == "m3"


def test_cimientos_del_cabezal_recto_a_mano():
    """
    Zapata B·L_c·D_f = 3.0·1.8·1.0 = 5.40 m3. --- M-07 --- La losa, con la
    cara superior en la solera (99.90) y el terreno del pie a 100.00, entra
    d_c = 100.00 - 99.60 = 0.40 m: cajeo 1.8·1.5·0.40 = 1.08 m3; bajo el, la
    zanja del dentellon b·ancho·(h_d - d_c) = 0.4·1.8·0.40 = 0.288 m3 (sin
    aleros la losa tiene el ancho del cabezal). El freatico (99.75) queda
    0.25 m bajo el pie: 3.0·1.8·0.75 + 2.7·0.15 + 0.4·1.8·0.40 = 4.05 +
    0.405 + 0.288.
    """
    r = _por_elemento(_excavacion())
    total = 5.40 + 1.08 + 0.288
    agua = 4.05 + 0.405 + 0.288
    assert (total, agua) == pytest.approx(
        (CP["cimientos_entrada_m3"], CP["cimientos_entrada_agua_m3"]),
        abs=TOL_CP)
    assert r["cimientos del cabezal de entrada, bajo agua (bajo el nivel "
             "freatico)"].cantidad == pytest.approx(agua, abs=TOL)
    assert r["cimientos del cabezal de entrada, en seco"].cantidad == \
        pytest.approx(total - agua, abs=TOL)


def test_el_agua_se_cuenta_desde_la_cota_del_freatico_y_no_desde_el_pie():
    """
    Un dren: el terreno del cruce a 102.00 y el freatico a 1.50 m, 100.50
    msnm, sobre los pies (100.00 y 99.00). Todo lo que se excava va bajo
    agua, aunque el freatico este 1.50 m «bajo el terreno»: contado desde el
    pie salia entero en seco. Con el freatico a 99.20 (2.80 m), la entrada
    tiene 0.80 m en seco y 0.20 bajo agua; la salida, todo bajo agua.
    """
    r = _por_elemento(_excavacion(punto=_punto(cota_terreno=102.0,
                                               NF_profundidad_m=1.5)))
    assert r and not [e for e in r if "en seco" in e]
    assert r["zanja del conducto, bajo agua (bajo el nivel freatico)"
             ].cantidad == pytest.approx(CP["zanja_m3"], abs=TOL_CP)
    r = _por_elemento(_excavacion(punto=_punto(cota_terreno=102.0,
                                               NF_profundidad_m=2.8)))
    zapata = 3.0 * 1.8
    assert r["cimientos del cabezal de entrada, bajo agua (bajo el nivel "
             "freatico)"].cantidad == pytest.approx(zapata * 0.20, abs=TOL)
    assert "cimientos del cabezal de salida, en seco" not in r


def test_la_integral_bajo_agua_se_parte_donde_el_terreno_corta_el_freatico():
    """
    L = 10, profundidad 2.0 constante y el terreno de 1.0 sobre el freatico
    a 1.0 bajo el: en la primera mitad va bajo agua 1.0 -> 2.0 (7.5 m2) y en
    la segunda todo (10 m2). Con el terreno siempre sobre el freatico, la
    cuenta de siempre; siempre debajo, todo.
    """
    f = M12.integral_bajo_agua
    assert f(2.0, 2.0, 1.0, -1.0, 10.0) == pytest.approx(17.5, abs=TOL)
    assert f(2.0, 2.0, -1.0, 1.0, 10.0) == pytest.approx(17.5, abs=TOL)
    assert f(2.0, 2.0, 1.5, 1.5, 10.0) == pytest.approx(5.0, abs=TOL)
    assert f(2.0, 2.0, -3.0, -0.5, 10.0) == pytest.approx(20.0, abs=TOL)
    assert M12.cota_del_freatico(_punto()) == pytest.approx(99.75, abs=TOL)


def test_el_manto_drenante_ensancha_la_zanja():
    """El manto de 0.50 m a cada lado: W = 1.20 + 1.00 = 2.20 m, mas que los
    1.80 m de 506.06. Uno de 0.20 cabe en la zanja y no la cambia."""
    sin, angosto, ancho = (
        sum(x.cantidad for x in _excavacion(espesor_manto=m)
            if x.elemento.startswith("zanja")) for m in (0.0, 0.20, 0.50))
    assert angosto == pytest.approx(sin, abs=TOL)
    assert ancho == pytest.approx(sin * 2.20 / 1.80, abs=TOL)
    from src.modulos import ML_licuefaccion as ML
    assert ML.espesor_del_manto(None) == pytest.approx(0.0, abs=TOL)
    assert ML.espesor_del_manto({"drenaje": {"espesor_m": 0.4}}) == \
        pytest.approx(0.4, abs=TOL)


def test_cimientos_del_cabezal_con_aleros_y_sobreancho_declarado():
    """
    Con s = 0.45 m (el tope de 501.04) declarado:
        zapata  (3.0 + 0.9)(1.8 + 0.9)·1.0 = 10.53
        aleros  (3.0 + 0.9)(2.0 + 0.9)·1.0 = 11.31, cada uno
        dentellon 0.4·(1.8 + 2·2·sen45)·0.8 (la losa de 1.5 m pasa el
        alcance de los aleros, 2·cos45 = 1.414 m: se abre lo que el alero)
    --- M-07 --- La cara inferior de la losa (99.78 - 0.30 = 99.48) queda
    sobre el terreno del pie (99.00): sin cajeo, y la zanja del dentellon
    sigue siendo sus 0.80 m desde el terreno.
    """
    ca.establecer_valor_dinamico("sobreancho_excavacion_estructuras_m", 0.45)
    try:
        r = _por_elemento(_excavacion(punto=_punto(NF_profundidad_m=5.0)))
    finally:
        ca.quitar_valor_dinamico("sobreancho_excavacion_estructuras_m")
    ancho_borde = 1.8 + 2 * 2.0 * math.sin(math.radians(45))
    esperado = 10.53 + 2 * 11.31 + 0.4 * ancho_borde * 0.8
    salida = r["cimientos del cabezal de salida, en seco"]
    assert salida.cantidad == pytest.approx(esperado, abs=TOL)
    assert esperado == pytest.approx(CP["cimientos_salida_s045_m3"],
                                     abs=TOL_CP)
    assert "cimientos del cabezal de salida, bajo agua (bajo el nivel " \
           "freatico)" not in r


def test_sobreancho_fuera_de_la_ventana_de_501_04_no_entra():
    with pytest.raises(ValueError):
        ca.establecer_valor_dinamico("sobreancho_excavacion_estructuras_m",
                                     0.50)


def test_zanja_de_tmc_y_de_hdpe_por_veces_el_diametro():
    for tipo, factor in ((TipoMaterial.TMC, 1.5), (TipoMaterial.HDPE, 2.0)):
        r = _excavacion(material=_material(tipo=tipo),
                        punto=_punto(NF_profundidad_m=5.0))
        zanja = _por_elemento(r)["zanja del conducto, en seco"]
        assert f"{factor:g}·D" in zanja.paso.sustitucion[0].procedencia


def test_sin_nivel_freatico_la_excavacion_no_se_clasifica():
    with pytest.raises(DatoFaltanteError, match="NF_profundidad_m"):
        _excavacion(punto=_punto(NF_profundidad_m=None))


def test_un_sucs_que_no_es_suelo_no_se_toma_por_material_comun():
    with pytest.raises(DatoFaltanteError, match="sucs_fundacion"):
        _excavacion(punto=_punto(sucs_fundacion="roca andesitica"))


def test_integral_positiva_es_exacta_en_los_tres_casos():
    assert M12.integral_positiva(1.0, 3.0, 2.0) == pytest.approx(4.0, abs=TOL)
    assert M12.integral_positiva(-1.0, -3.0, 2.0) == pytest.approx(
        0.0, abs=ABS_CERO)
    # cruza el cero en x = 0.5: triangulo de base 0.5 y altura 1
    assert M12.integral_positiva(1.0, -1.0, 1.0) == pytest.approx(0.25, abs=TOL)


# ===========================================================================
# Concreto (EG-2013 503.12, Tabla 503-07)
# ===========================================================================

def test_concreto_de_los_cabezales_a_mano():
    """
    Entrada: pantalla 0.3·2.0·1.8 = 1.08; zapata 3.0·0.4·1.8 = 2.16;
             vano -A_ext·0.3.
    Salida:  lo mismo mas los aleros: fuste 0.3·h_media·2.0 con h_media =
             (2.0 + 0.4)/2 + 1.0 - 0.4 = 1.8, y zapata 3.0·0.4·2.0 = 2.4,
             cada uno.
    f'c = 21 MPa -> Clase D (la de concreto reforzado de menor resistencia
    que lo alcanza).
    """
    ent, sal = M12.renglones_concreto_cabezales(
        cabezal=_cabezal(), seccion=SeccionCircular(D=D), celdas=1,
        espesor=T)
    vano = A_EXT * 0.30
    assert ent.cantidad == pytest.approx(1.08 + 2.16 - vano, abs=TOL)
    assert sal.cantidad == pytest.approx(
        1.08 + 2.16 + 2 * (0.3 * 1.8 * 2.0) + 2 * 2.4 - vano, abs=TOL)
    assert ent.partida == "503.A" and "Clase D" in ent.descripcion
    assert ent.cantidad == pytest.approx(CP["concreto_entrada_m3"], abs=TOL_CP)
    assert sal.cantidad == pytest.approx(CP["concreto_salida_m3"], abs=TOL_CP)


def test_clase_de_concreto_de_la_tabla_503_07():
    assert M12.clase_de_concreto(21.0, TIPO_VOLADIZO) == "D"
    assert M12.clase_de_concreto(25.0, TIPO_VOLADIZO) == "C"
    assert M12.clase_de_concreto(17.5, TIPO_VOLADIZO) == "E"
    assert M12.clase_de_concreto(35.0, TIPO_VOLADIZO) is None
    assert M12.clase_de_concreto(None, TIPO_GRAVEDAD) == "G"


# ===========================================================================
# Acero (EG-2013 504.10, Tabla 504-01)
# ===========================================================================

def test_el_acero_se_detiene_sin_el_incremento_del_despiece():
    with pytest.raises(CriterioPendienteError,
                       match="incremento_acero_por_despiece"):
        M12.renglones_acero_cabezales(cabezal=_cabezal())


def test_acero_de_los_cabezales_a_mano():
    """
    Cabezal de entrada (L_c = 1.8, H = 2.0, B = 3.0), pesos de la Tabla
    504-01 (1/2" = 1.00 kg/m, 3/8" = 0.56 kg/m):
        pantalla vertical      (1.8/0.20)·2.0·1.00         = 18.000
        pantalla horizontal  2·(2.0/0.25)·1.8·0.56         = 16.128
        punta transversal      (1.8/0.25)·3.0·1.00         = 21.600
    con i = 0.10:  1.10 · 55.728 = 61.3008 kg
    """
    assert PESO_BARRA_KG_M_EG2013["1/2"] == pytest.approx(
        1.00, rel=REL_TRANSPORTE)
    assert PESO_BARRA_KG_M_EG2013["3/8"] == pytest.approx(
        0.56, rel=REL_TRANSPORTE)
    ca.establecer_valor_dinamico("incremento_acero_por_despiece", 0.10)
    try:
        ent, sal = M12.renglones_acero_cabezales(cabezal=_cabezal())
    finally:
        ca.quitar_valor_dinamico("incremento_acero_por_despiece")
    assert ent.cantidad == pytest.approx(1.10 * (18.0 + 16.128 + 21.6),
                                         abs=TOL)
    assert (ent.partida, ent.unidad) == ("504.A", "kg")
    assert ent.cantidad == pytest.approx(CP["acero_cabezal_kg"], abs=TOL_CP)
    assert sal.cantidad == pytest.approx(ent.cantidad, abs=TOL)


def test_el_cabezal_de_gravedad_no_lleva_acero():
    c = _cabezal()
    c.entrada.tipo = c.salida.tipo = TIPO_GRAVEDAD
    assert M12.renglones_acero_cabezales(cabezal=c) == ()


def test_un_cabezal_armado_sin_armado_no_se_metra_en_silencio():
    c = _cabezal()
    c.armado = (_armado("entrada"),)
    with pytest.raises(MetodoNoEvaluableError, match="salida"):
        M12.renglones_acero_cabezales(cabezal=c)


# ===========================================================================
# Losa de entrega (EG-2013 503.12)
# ===========================================================================

def test_losa_de_entrega_entre_los_aleros_a_mano():
    """
    --- segunda auditoria Fable (M-07) --- La cara superior de la losa en la
    solera; el dentellon, de su cara inferior a la base, 0.80 m bajo el
    terreno del pie.
    Entrada (sin aleros): solera 99.90, terreno 100.00, base 99.20; bajo la
    losa (99.60) quedan 0.40 m: 0.3·1.8·1.5 + 0.4·0.40·1.8 = 0.81 + 0.288.
    Salida: cada alero de 2.0 m a 45 grados llega a 2·cos45 = 1.4142 m del
    cabezal y se abre 2·sen45 = 1.4142 m; la losa de 1.5 m lo pasa:
        area = 1.8·1.5 + 2·[tan45·1.4142^2/2 + 1.4142·(1.5 - 1.4142)]
    solera 99.78, terreno 99.00, base 98.20: bajo la losa (99.48) quedan
    1.28 m:
        dentellon = 0.4·1.28·(1.8 + 2·1.4142)
    """
    with pytest.raises(CriterioPendienteError,
                       match="clase_concreto_losa_entrega"):
        M12.renglones_losa_entrega(cabezal=_cabezal())
    ca.establecer_valor_dinamico("clase_concreto_losa_entrega", "E")
    try:
        ent, sal = M12.renglones_losa_entrega(cabezal=_cabezal())
    finally:
        ca.quitar_valor_dinamico("clase_concreto_losa_entrega")
    assert ent.cantidad == pytest.approx(0.81 + 0.288, abs=TOL)
    a = 2.0 * math.cos(math.radians(45))
    area = 1.8 * 1.5 + 2 * (a ** 2 / 2 + a * (1.5 - a))
    esperado = 0.3 * area + 0.4 * 1.28 * (1.8 + 2 * a)
    assert sal.cantidad == pytest.approx(esperado, abs=TOL)
    assert "Clase E" in sal.descripcion
    assert ent.cantidad == pytest.approx(CP["losa_entrada_m3"], abs=TOL_CP)
    assert sal.cantidad == pytest.approx(CP["losa_salida_m3"], abs=TOL_CP)


# ===========================================================================
# Enrocado y geotextil (HEC-14 10.2, EG-2013 511.13)
# ===========================================================================

# --- auditoria Fable del 09/12/2026 (M-4) --- el concreto de la losa de
# entrega contra los sulfatos del sitio. E.060 Tabla 4.4: con 0,25 % de SO4
# en el suelo la exposicion es severa y pide f'c >= 31 MPa; con 0,05 %,
# insignificante, no pide nada. La fila de cloruros de la Tabla 4.2 (35 MPa)
# es del concreto con refuerzo: avisa.
def _exposicion(so4_pct: float, cloruros: bool = False) -> dict:
    return {"so4_suelo_pct": so4_pct, "so4_agua_ppm": None,
            "tabla_4_2": {"baja_permeabilidad": False,
                          "congelamiento_deshielo": False,
                          "cloruros": cloruros}}


def _losa_con(concreto, exposicion=None):
    datos = {"clase_concreto_losa_entrega": concreto}
    if exposicion is not None:
        datos["exposicion_quimica_ems"] = exposicion
    with declarados(datos):
        return M12.renglones_losa_entrega(cabezal=_cabezal())


@pytest.mark.parametrize("concreto", ["C", 30.0])
def test_la_losa_de_entrega_no_puede_bajar_del_fc_por_sulfatos(concreto):
    with pytest.raises(DatoInvalidoError, match="31 MPa"):
        _losa_con(concreto, _exposicion(0.25))


@pytest.mark.parametrize("concreto, so4, cloruros, partida, texto, aviso", [
    (35.0, 0.25, True, "", "35", ""),          # partida especial, cumple todo
    (31.0, 0.25, False, "", "31", ""),         # el minimo por sulfatos
    (31.0, 0.25, True, "", "31", "35 MPa"),    # los cloruros avisan
    ("E", 0.05, False, "503.A", "Clase E", ""),
    (21.0, 0.05, False, "503.A", "Clase D", "")])
def test_el_concreto_de_la_losa_de_entrega(concreto, so4, cloruros, partida,
                                           texto, aviso):
    with declarados({"clase_concreto_losa_entrega": concreto,
                     "exposicion_quimica_ems": _exposicion(so4, cloruros)}):
        pc, _fc, dicho = M12.concreto_de_la_losa("P-1")
    assert pc.partida == partida and aviso in dicho
    for r in _losa_con(concreto, _exposicion(so4, cloruros)):
        assert r.partida == partida and texto in r.descripcion
        assert bool(r.avisos) is bool(aviso)
        assert all(aviso in a for a in r.avisos)


def test_sin_analisis_quimico_el_contraste_de_la_losa_no_se_hace_y_se_dice():
    with sin_valor("exposicion_quimica_ems"):
        for r in _losa_con("C"):
            assert "no se contrasto" in r.avisos[0]


def test_un_fc_imposible_de_la_losa_es_dato_invalido():
    with declarados({"clase_concreto_losa_entrega": -1.0}):
        with pytest.raises(DatoInvalidoError):
            M12.renglones_losa_entrega(cabezal=_cabezal())


def test_enrocado_y_geotextil_a_mano():
    """
    D = 1.0, L = 5.0, e = 0.6: W_0 = 3.0, W_L = 3.0 + (2/3)·5.0 = 6.3333;
    A = (3.0 + 6.3333)/2·5.0 = 23.3333 m2; V = 14.0 m3. El geotextil mide
    el area, traslapes incluidos (511.13).
    """
    prot = SimpleNamespace(longitud=5.0, espesor=0.6, d50=0.25,
                           filtro=SimpleNamespace(clase_geotextil="Clase 1"))
    enr, geo = M12.renglones_proteccion_salida(
        proteccion=prot, seccion=SeccionCircular(D=D), celdas=1)
    A = (3.0 + 3.0 + 2 / 3 * 5.0) / 2 * 5.0
    assert enr.cantidad == pytest.approx(A * 0.6, abs=TOL)
    assert enr.partida == "" and enr.etiqueta_partida == "A"
    assert (geo.partida, geo.unidad) == ("511.A", "m2")
    assert geo.cantidad == pytest.approx(A, abs=TOL)
    assert enr.cantidad == pytest.approx(CP["enrocado_m3"], abs=TOL_CP)
    assert geo.cantidad == pytest.approx(CP["geotextil_m2"], abs=TOL_CP)


def test_sin_filtro_no_hay_geotextil():
    prot = SimpleNamespace(longitud=5.0, espesor=0.6, d50=None, filtro=None)
    renglones = M12.renglones_proteccion_salida(
        proteccion=prot, seccion=SeccionCircular(D=D), celdas=1)
    assert [r.rubro for r in renglones] == ["enrocado"]


# --- enrocado-hec14 (2026-12-08) --- La planta de la poza cuando rige, y el
# apron que no es mas angosto que la boca de un marco.

def _poza_e10():
    """La poza de E-10 (marco 5.50 x 0.80): Wo = 5.50, LB = 4·Wo = 22.0 m,
    WB = 5.50 + (2/3)·22.0 = 20.1667 m."""
    return SimpleNamespace(Wo=5.5, longitud_total=22.0,
                           ancho_final=5.5 + 2 / 3 * 22.0)


def test_con_la_poza_la_planta_es_la_suya_mas_la_cola():
    """
    E-10 con la poza que rige y la proteccion hasta L = 24.0147 m (Figura
    10.3): A = (Wo + WB)/2·LB + WB·(L - LB) = (5.50 + 20.1667)/2·22.0 +
    20.1667·2.0147 = 282.3333 + 40.6298 = 322.9631 m2; con e = 0.626 m, V =
    202.18 m3. Antes, con la planta del apron (3D = 2.40 m en la boca y la
    poza alargada a 73.3 m), salian 1 233 m3.
    """
    from src.modelos import SeccionRectangular
    L, e = 24.0147, 0.626
    prot = SimpleNamespace(longitud=L, espesor=e, d50=0.313,
                           filtro=SimpleNamespace(clase_geotextil="Clase 1"),
                           poza=_poza_e10(), rige_la_envolvente=True)
    enr, geo = M12.renglones_proteccion_salida(
        proteccion=prot, seccion=SeccionRectangular(B=5.5, H=0.8), celdas=1)
    WB = 5.5 + 2 / 3 * 22.0
    A = (5.5 + WB) / 2 * 22.0 + WB * (L - 22.0)
    assert A == pytest.approx(322.9631, abs=TOL_DOCSTRING)
    assert enr.cantidad == pytest.approx(A * e, abs=TOL)
    assert dict(enr.desglose)["area en planta (m2)"] == pytest.approx(A,
                                                                      abs=TOL)
    assert geo.cantidad == pytest.approx(A, abs=TOL)
    assert "WB·(L - LB)" in enr.paso.formula
    assert "HEC14.10.1#MAS_ALLA_DE_LA_POZA" in enr.paso.citas_textuales
    # Sin cola (la proteccion acaba en la poza): el trapecio solo.
    prot_sin_cola = SimpleNamespace(longitud=22.0, espesor=e, d50=0.313,
                                    filtro=None, poza=_poza_e10(),
                                    rige_la_envolvente=True)
    (enr,) = M12.renglones_proteccion_salida(
        proteccion=prot_sin_cola, seccion=SeccionRectangular(B=5.5, H=0.8),
        celdas=1)
    assert enr.cantidad == pytest.approx((5.5 + WB) / 2 * 22.0 * e, abs=TOL)


def test_el_apron_de_un_marco_no_es_mas_angosto_que_su_boca():
    """
    Con la regla «manual» la poza es solo contraste y la planta es la del
    apron: W_0 = max(3D, B). E-10: 3·0.80 = 2.40 < B = 5.50 -> W_0 = 5.50;
    con L = 5.0, W_L = 5.50 + (2/3)·5.0 = 8.8333 y A = (5.50 + 8.8333)/2·5.0
    = 35.8333 m2 (con 3D salian 2.40 en la boca y 23.0 m2).
    """
    from src.modelos import SeccionRectangular
    prot = SimpleNamespace(longitud=5.0, espesor=0.6, d50=0.313, filtro=None,
                           poza=_poza_e10(), rige_la_envolvente=False)
    (enr,) = M12.renglones_proteccion_salida(
        proteccion=prot, seccion=SeccionRectangular(B=5.5, H=0.8), celdas=1)
    A = (5.5 + 5.5 + 2 / 3 * 5.0) / 2 * 5.0
    assert A == pytest.approx(35.8333, abs=TOL_DOCSTRING)
    assert enr.cantidad == pytest.approx(A * 0.6, abs=TOL)
    assert "max(3D, B)" in enr.paso.formula
    # En un marco angosto (B < 3D) sigue rigiendo 3D: 1.20 x 0.90 -> 2.70.
    (enr,) = M12.renglones_proteccion_salida(
        proteccion=SimpleNamespace(longitud=5.0, espesor=0.6, d50=None,
                                   filtro=None),
        seccion=SeccionRectangular(B=1.2, H=0.9), celdas=1)
    A = (2.7 + 2.7 + 2 / 3 * 5.0) / 2 * 5.0
    assert enr.cantidad == pytest.approx(A * 0.6, abs=TOL)


# --- aud3 (2026-12-09) --- El enrocado con el canal de salida, su cola y su
# excavacion (M-1, M-3, m-2, m-13); el solape losa-zapata (m-4).

def _canal_de_salida(b=4.0, z=2.0, y_n=0.5):
    """Lo que M12 lee del `ResultadoCanal` del canal de salida."""
    return SimpleNamespace(canal=SimpleNamespace(ancho_fondo_m=b, talud_HV=z),
                           y_n=y_n)


def test_la_cola_por_la_figura_10_3_no_sigue_abriendose():
    """
    Tubo de 1.0 m, L = 12.0 m de los que 5.0 son los propios del apron: se
    abre de 3.0 a 6.3333 m en ellos y sigue recto 7.0 m. A = 23.3333 +
    6.3333·7.0 = 67.6667 m2 (abriendose hasta el final serian 84.0).
    """
    prot = SimpleNamespace(longitud=12.0, longitud_sin_extension=5.0,
                           espesor=0.6, d50=0.25, filtro=None)
    (enr,) = M12.renglones_proteccion_salida(
        proteccion=prot, seccion=SeccionCircular(D=D), celdas=1)
    W1 = 3.0 + 2 / 3 * 5.0
    A = (3.0 + W1) / 2 * 5.0 + W1 * 7.0
    assert A == pytest.approx(67.6667, abs=TOL_DOCSTRING)
    assert enr.cantidad == pytest.approx(A * 0.6, abs=TOL)
    assert "x_1" in enr.paso.formula


def test_el_enrocado_no_se_abre_mas_que_el_canal_de_salida():
    """
    El mismo tubo con un canal de 1.0 m de solera, z = 2 y y_n = 0.5 m: su
    perimetro mojado es 1.0 + 2·0.5·5^0.5 = 3.2361 m. El apron se abre de
    3.0 a 3.2361 en 0.3541 m y sigue recto. Un canal mas angosto que la boca
    del apron (3D) no lo estrecha.
    """
    prot = SimpleNamespace(longitud=12.0, longitud_sin_extension=5.0,
                           espesor=0.6, d50=0.25, filtro=None)
    (enr,) = M12.renglones_proteccion_salida(
        proteccion=prot, seccion=SeccionCircular(D=D), celdas=1,
        canal=_canal_de_salida(b=1.0))
    P = 1.0 + 2 * 0.5 * math.sqrt(5.0)
    x_1 = (P - 3.0) * 3 / 2
    A = (3.0 + P) / 2 * x_1 + P * (12.0 - x_1)
    assert enr.cantidad == pytest.approx(A * 0.6, abs=TOL)
    (angosto,) = M12.renglones_proteccion_salida(
        proteccion=prot, seccion=SeccionCircular(D=D), celdas=1,
        canal=_canal_de_salida(b=0.2, y_n=0.1))
    assert angosto.cantidad == pytest.approx(3.0 * 12.0 * 0.6, abs=TOL)


def _poza_ajustada(L):
    """La poza de E-10 ajustada a un canal de 6.00 m (aud3 M-3)."""
    poza = SimpleNamespace(Wo=5.5, longitud_total=22.0, longitud_poza=16.5,
                           ancho_final=6.0, hs=0.135, ajustada_al_canal=True)
    return SimpleNamespace(longitud=L, espesor=0.626, d50=0.313, filtro=None,
                           poza=poza, rige_la_envolvente=True)


def test_la_cola_de_la_poza_reviste_el_canal_de_salida():
    """
    E-10 ajustada al canal: (5.5 + 6.0)/2·22.0 = 126.5 m2 de poza y 2.0 m de
    cola por el perimetro mojado del canal, 6.0 + 2·0.5·5^0.5 = 8.2361 m.
    Y, si L no llegara a LB, la formula es la de la poza cortada (m-13).
    """
    from src.modelos import SeccionRectangular
    seccion = SeccionRectangular(B=5.5, H=0.8)
    (enr,) = M12.renglones_proteccion_salida(
        proteccion=_poza_ajustada(24.0), seccion=seccion, celdas=1,
        canal=_canal_de_salida(b=6.0))
    A = 126.5 + 2.0 * (6.0 + math.sqrt(5.0))
    assert enr.cantidad == pytest.approx(A * 0.626, abs=TOL)
    (corta,) = M12.renglones_proteccion_salida(
        proteccion=_poza_ajustada(11.0), seccion=seccion, celdas=1)
    assert corta.cantidad == pytest.approx(
        (5.5 + 5.75) / 2 * 11.0 * 0.626, abs=TOL)
    assert "W(L)" in corta.paso.formula
    assert "WB·(L - LB)" not in corta.paso.formula


def test_la_excavacion_del_enrocado_y_del_pozo_de_la_poza():
    """
    V = A·e + A_pozo·hs: con L = LB = 22.0 m, A = 126.5 m2; el pozo llega a
    Ls = 16.5 m, donde el ancho es 5.5 + 0.5·16.5/22 = 5.875 m: A_pozo =
    (5.5 + 5.875)/2·16.5 = 93.84 m2. Sin poza, solo A·e. Con el agua a 0.50
    m de la solera, lo que queda por debajo va a la partida bajo agua; con
    la solera 2.0 m mas abajo, todo.
    """
    from src.modelos import SeccionRectangular
    seccion = SeccionRectangular(B=5.5, H=0.8)
    kw = dict(proteccion=_poza_ajustada(22.0), seccion=seccion, celdas=1,
              cota_solera=TERRENO)
    (seco,) = M12.renglones_excavacion_enrocado(
        punto=_punto(NF_profundidad_m=5.0), **kw)
    A, A_pozo, e, hs = 126.5, (5.5 + 5.875) / 2 * 16.5, 0.626, 0.135
    assert seco.cantidad == pytest.approx(A * e + A_pozo * hs, abs=TOL)
    assert seco.rubro == M12.RUBRO_EXCAVACION
    seco, agua = M12.renglones_excavacion_enrocado(
        punto=_punto(NF_profundidad_m=0.50), **kw)
    bajo = (A - A_pozo) * (e - 0.50) + A_pozo * (hs + e - 0.50)
    assert agua.cantidad == pytest.approx(bajo, abs=TOL)
    assert seco.cantidad + agua.cantidad == pytest.approx(
        A * e + A_pozo * hs, abs=TOL)
    kw["cota_solera"] = TERRENO - 2.0
    (agua,) = M12.renglones_excavacion_enrocado(
        punto=_punto(NF_profundidad_m=0.50), **kw)
    assert agua.partida == "501.D"
    prot = SimpleNamespace(longitud=5.0, espesor=0.6, d50=None, filtro=None)
    (sin_poza,) = M12.renglones_excavacion_enrocado(
        punto=_punto(NF_profundidad_m=5.0), proteccion=prot,
        seccion=SeccionCircular(D=D), celdas=1, cota_solera=TERRENO)
    assert sin_poza.cantidad == pytest.approx(CP["enrocado_m3"], abs=TOL_CP)


def test_el_enrase_del_enrocado_corta_hasta_el_terreno():
    """
    La poza de L = 22.0 m y A = 126.5 m2 sube de la solera, 10.00, a 10.22 en
    su final. El terreno va de 11.00 en la boca a 10.22 en s = 11 y sigue
    llano: sobre la cara hay 1.00 m en s = 0, 0.11 en s = 11 y 0 en s = 22:
    V = (126.5/22)·(11·(1.00 + 0.11)/2 + 11·0.11/2) = 38.58 m3. Con Q = 1.15
    y 5.75 m de ancho medio, q = 0.20: el borde 0.22 + (0.04/g)^(1/3) =
    0.38 m. Un terreno que no llega al final del enrocado no se extrapola.
    """
    from src.modelos import SeccionRectangular
    prot = _poza_ajustada(22.0)
    kw = dict(punto=_punto(NF_profundidad_m=5.0), proteccion=prot,
              seccion=SeccionRectangular(B=5.5, H=0.8), celdas=1,
              cota_solera=10.00, Q=1.15)
    prot.enrase = None
    assert M12.renglones_enrase_enrocado(**kw) == ()
    prot.enrase = SimpleNamespace(
        cota_fin_msnm=10.22, fuente="prueba",
        perfil_terreno=((0.0, 11.00), (11.0, 10.22), (30.0, 10.22)))
    (r,) = M12.renglones_enrase_enrocado(**kw)
    assert r.partida == "501.C"
    assert r.cantidad == pytest.approx(
        126.5 / 22 * (11 * (1.00 + 0.11) / 2 + 11 * 0.11 / 2), abs=TOL)
    borde = {m.simbolo: m.valor for m in r.paso.sustitucion}["y_borde"]
    assert borde == pytest.approx(
        0.22 + (0.20 ** 2 / G) ** (1 / 3), abs=TOL)
    prot.enrase.perfil_terreno = ((0.0, 11.00), (11.0, 10.22))
    from src.modelos import DatoInvalidoError
    with pytest.raises(DatoInvalidoError, match="enrocado mide"):
        M12.renglones_enrase_enrocado(**kw)


def test_el_cajeo_de_la_losa_no_repite_la_excavacion_de_la_zapata():
    """
    m-4. El cabezal de entrada (recto, L_c = 1.8 m, losa de 1.5 m, cajeo de
    0.40 m) con una punta de 0.5 m: los primeros 0.5 m del cajeo ya los
    excava la zapata, 1.8·0.5·0.40 = 0.36 m3 de los 1.08. El de salida, con
    dos aleros de 2.0 m a 45 grados (alcance 1.4142 m): 1.8·0.5 + 2·0.5·
    (1.4142 - 0.5)/cos 45 = 2.1929 m2.
    """
    cab = _cabezal()
    cab.entrada.ancho_punta = 0.5
    kw = dict(punto=_punto(NF_profundidad_m=5.0), material=_material(),
              seccion=SeccionCircular(D=D), celdas=1, espesor=T, cabezal=cab,
              cota_solera_entrada=100.00, cota_solera_salida=99.80)
    con = {x.elemento: x for x in M12.renglones_excavacion(**kw)}
    cab.entrada.ancho_punta = None
    sin = {x.elemento: x for x in M12.renglones_excavacion(**kw)}
    nombre = "cimientos del cabezal de entrada, en seco"
    assert sin[nombre].cantidad - con[nombre].cantidad == pytest.approx(
        1.8 * 0.5 * 0.40, abs=TOL)
    g = cab.salida
    g.ancho_punta = 0.5
    raiz = math.sqrt(2.0)
    alcances = [min(L / raiz, g.losa.longitud) for L in
                (g.aleros.longitud_corto, g.aleros.longitud_largo)]
    esperado = g.longitud * 0.5 + sum(
        0.5 * max(0.0, x - 0.5) * raiz for x in alcances)
    assert M12.solape_losa_y_zapatas(g, 0.0) == pytest.approx(
        min(esperado, M12.area_losa(g)), abs=TOL)


def test_una_partida_especial_no_dice_que_sale_de_la_tabla_503_07():
    """m-13: f'c de 35 MPa no esta en la tabla; el de 28 si."""
    especial = M12.partida_del_concreto(35.0, "voladizo_armado", "x", "y")
    de_tabla = M12.partida_del_concreto(28.0, "voladizo_armado", "x", "y")
    assert "no esta en la Tabla 503-07" in especial.rotulo_con_tabla
    assert de_tabla.rotulo_con_tabla.endswith("(Tabla 503-07)")


# ===========================================================================
# Totales y cuadro de compatibilidad
# ===========================================================================

def test_los_totales_suman_la_misma_partida_de_puntos_distintos():
    (r,) = M12.renglones_conducto(
        material=_material(), seccion=SeccionCircular(D=D), celdas=1,
        espesor=T, cabezal=_cabezal(), S=S)
    totales = M12.totales_por_partida(
        (MetradoDelPunto("P-1", (r,)), MetradoDelPunto("P-2", (r, r))))
    (t,) = totales
    assert t.cantidad == pytest.approx(3 * r.cantidad, abs=TOL)
    assert t.puntos == ("P-1", "P-2")


def _tamizado(*, factible, actual=102.0, minima=101.5):
    from src.modelos import CondicionRasante
    return SimpleNamespace(
        cota_rasante_actual=actual, cota_rasante_min=minima,
        cota_por_recubrimiento=minima - 0.2, cota_por_resguardo=minima,
        condicion_gobernante=CondicionRasante.RESGUARDO, factible=factible,
        delta_rasante_m=0.0 if factible else minima - actual,
        cota_entrada=99.9, cota_clave=101.0, provisional=False, aviso="")


def test_cuadro_de_compatibilidad_tres_estados():
    ok = M12.fila_compatibilidad(punto=_punto(),
                                 tamizado=_tamizado(factible=True),
                                 cota_salida=99.78)
    assert ok.estado == ESTADO_RASANTE_COMPATIBLE
    assert ok.holgura_m == pytest.approx(0.5, abs=TOL) and ok.delta_rasante_m is None
    mal = M12.fila_compatibilidad(punto=_punto(), tamizado=_tamizado(
        factible=False, actual=101.0, minima=101.3))
    assert mal.estado == ESTADO_RASANTE_SUBIR
    assert mal.delta_rasante_m == pytest.approx(0.3, abs=TOL)
    assert mal.holgura_m == pytest.approx(-0.3, abs=TOL)
    sin = M12.fila_compatibilidad(punto=_punto(), motivo="detenido")
    assert sin.estado == ESTADO_RASANTE_SIN_TAMIZADO and sin.motivo
    nf = M12.fila_compatibilidad(punto=_punto(), delta_no_factible=0.4)
    assert nf.estado == ESTADO_RASANTE_SUBIR
    assert nf.delta_rasante_m == pytest.approx(0.4, rel=REL_TRANSPORTE)


# ===========================================================================
# De punta a punta: la corrida de referencia `expediente_cabezal`
# ===========================================================================

@pytest.fixture(scope="module")
def corrida():
    from src import indice_formulas as idx
    ref = next(c for c in idx.CORRIDAS_DE_REFERENCIA
               if c.nombre == "expediente_cabezal")
    return idx.correr_referencia(ref)


def test_el_servicio_metra_el_punto_con_cabezal(corrida):
    a01 = next(p for p in corrida.puntos if p.punto.id == "A-01")
    rubros = {r.rubro for r in a01.metrado.renglones}
    assert {"conducto", "excavacion", "concreto", "enrocado",
            "geotextil"} <= rubros
    assert rubros <= set(RUBROS_DE_METRADO)
    (conducto,) = [r for r in a01.metrado.renglones if r.rubro == "conducto"]
    assert conducto.cantidad == pytest.approx(
        a01.cabezal.longitud_metrado
        * math.sqrt(1 + a01.geometria.S_conducto ** 2), abs=TOL)
    # Lo que no se puede medir es un Bloqueo de la Fase 11 con su criterio.
    pendientes = {b.criterio for b in a01.bloqueos
                  if b.fase.startswith("Fase 11")
                  and b.tipo is TipoDeBloqueo.CRITERIO_PENDIENTE}
    assert pendientes == {"incremento_acero_por_despiece",
                          "clase_concreto_losa_entrega",
                          # cierre C2: el relleno y el revestimiento de la
                          # entrada se miden con sus dos [A] declarados.
                          "relleno_estructuras_sobre_clave_m",
                          "revestimiento_talud_entrada"}
    # Los puntos sin cabezal no se metran, y todos tienen fila del cuadro.
    for p in corrida.puntos:
        assert p.compatibilidad_rasante is not None
        if p.cabezal is None:
            assert p.metrado is None
    assert a01.compatibilidad_rasante.estado == ESTADO_RASANTE_COMPATIBLE


def test_los_totales_del_expediente_y_las_tres_vistas(corrida):
    import cli
    from src.modulos import M11_reporte as M11
    assert corrida.totales_metrado
    datos = json.loads(json.dumps(cli.informe_json(corrida)))
    partidas = {t["partida"] for t in datos["metrados"]}
    assert {"506.A", "501.C", "503.A", "511.A"} <= partidas
    a01 = next(p for p in datos["puntos"] if p["id"] == "A-01")
    assert a01["metrado"]["renglones"]
    assert a01["compatibilidad_rasante"]["estado"] == "compatible"
    texto = "\n".join(cli._lineas_metrados(corrida))
    assert "506.A" in texto and "COMPATIBILIDAD" in texto
    html = M11.bloque_metrados_proyecto(corrida)
    assert "Cuadro de compatibilidad" in html and "506.A" in html
    punto = next(p for p in corrida.puntos if p.punto.id == "A-01")
    assert "Metrados del punto" in M11._bloque_metrado(punto)
    # Los pasos del metrado entran a la memoria (anexo, discrepancias).
    assert any(p.fundamento_id.startswith("F11.")
               for p in M11.pasos_del_punto(punto))


def test_declarar_los_dos_criterios_libera_acero_y_losa():
    """La misma corrida de referencia con los criterios declarados: la
    referencia retira y repone las declaraciones de la suite, y estas
    entran como las de su carpeta. Desde el cierre C2 son cuatro: los dos
    del acero y la losa, y los del relleno y el revestimiento de la
    entrada."""
    from src import indice_formulas as idx
    ref = next(c for c in idx.CORRIDAS_DE_REFERENCIA
               if c.nombre == "expediente_cabezal")

    class _ConDeclaraciones(type(ref)):
        @property
        def declaraciones(self):
            return dict(super().declaraciones,
                        incremento_acero_por_despiece=0.10,
                        clase_concreto_losa_entrega="D",
                        relleno_estructuras_sobre_clave_m=0.30,
                        revestimiento_talud_entrada={
                            "ancho_franja_m": 1.0, "espesor_m": 0.20,
                            "resguardo_sobre_hw_m": 0.30})

    informe = idx.correr_referencia(
        _ConDeclaraciones(ref.nombre, ref.alcance, ref.rotulo))
    a01 = next(p for p in informe.puntos if p.punto.id == "A-01")
    rubros = {r.rubro for r in a01.metrado.renglones}
    assert {"acero", "losa de entrega", "relleno", "reemplazo",
            "revestimiento de la entrada"} <= rubros
    # Desde el cierre C2 el relleno, la cama y el revestimiento se miden: en
    # un tubo no queda ningun «no medido» y nada detiene la Fase 11.
    assert not [b for b in a01.bloqueos if b.fase.startswith("Fase 11")]
    acero = [r for r in a01.metrado.renglones if r.rubro == "acero"]
    assert all(r.cantidad > 0 and r.partida == "504.A" for r in acero)


def test_a_perfil_no_hay_metrado_y_si_cuadro():
    from src import indice_formulas as idx
    ref = next(c for c in idx.CORRIDAS_DE_REFERENCIA
               if c.nombre == "perfil_guia")
    informe = idx.correr_referencia(ref)
    assert all(p.metrado is None for p in informe.puntos)
    assert informe.totales_metrado == ()
    assert all(p.compatibilidad_rasante is not None for p in informe.puntos)
    assert not [b for p in informe.puntos for b in p.bloqueos
                if b.fase.startswith("Fase 11")]


def test_las_piezas_de_geometria_que_suman_los_renglones():
    """Las funciones de geometria del metrado, una por una, contra la mano:
    el vano del tubo, el ancho de la losa en el cabezal y en su borde, el
    area de la losa recta, y las partes del cabezal recto."""
    from src.modulos import M11_reporte as M11
    assert M12.area_exterior_del_conducto(SeccionCircular(D=D), T, 1) == \
        pytest.approx(A_EXT, abs=TOL)
    c = _cabezal()
    assert M12.ancho_losa(c.salida, 0.0) == pytest.approx(1.8, abs=TOL)
    assert M12.ancho_losa(c.salida, 1.5) == pytest.approx(
        1.8 + 2 * 2.0 * math.sin(math.radians(45)), abs=TOL)
    assert M12.area_losa(c.entrada) == pytest.approx(1.8 * 1.5, abs=TOL)
    partes = dict(M12.volumen_cabezal(c.entrada, A_EXT))
    assert partes["pantalla"] == pytest.approx(1.08, abs=TOL)
    assert partes["zapata"] == pytest.approx(2.16, abs=TOL)
    assert partes["vano del conducto (se descuenta)"] == pytest.approx(
        -A_EXT * 0.30, abs=TOL)
    # Y la memoria toma los pasos del metrado sin repetir el de una
    # excavacion partida en dos renglones.
    renglones = _excavacion()
    punto = SimpleNamespace(metrado=MetradoDelPunto("P-1", renglones))
    pasos = M11.traza_metrado(punto)
    assert len(pasos) == len({id(p) for p in pasos}) < len(renglones)
