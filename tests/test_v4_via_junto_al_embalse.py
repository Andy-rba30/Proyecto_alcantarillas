"""
--- arreglos de fallas (2026-12-06), punto 1 --- V4 contra la via JUNTO AL
EMBALSE: con el perfil de la via sobre el conducto declarado
(`perfil_via_sobre_conducto`, paso 3), V4 mide el agua a la entrada contra
la MAS BAJA entre la subrasante del cruce con el eje y la del borde de la
calzada del lado de la entrada (el primer punto del perfil desde la boca):
el perfil solo endurece. La unica relajacion es la que la obra declara
(`via_de_entrada_confina_embalse_del_punto`): la calzada del extremo de
entrada es otra via que confina el embalse; V4 se mide contra ella, con
tope en la subrasante del cruce. Criterio 'subrasante_referencia_v4' [A]
(`M5.subrasante_de_v4`, `M5.admisible_de_v4`).

Corregido tras la auditoria en frio: la primera version relajaba V4 en toda
obra cuyo borde de entrada quedara mas alto que el cruce (cinco obras de la
candidata, entre ellas 3+920 y 4+396, que son una sola calzada en
pendiente).

  1. La ficha del criterio y su lectura.
  2. V4: sin declaracion no se relaja; con ella, el ramal con tope en el
     cruce; el borde bajo por bombeo endurece.
  3. El tamizado de 7.A con el MISMO limite que V4.
  4. El dato de la obra entra por los datos externos, y un perfil mas largo
     que el conducto se avisa.
"""

import json
from dataclasses import replace
from types import SimpleNamespace

import pytest

from src import criterios_adoptados as ca
from src import servicio
from src.criterios._base import NIVEL_PERFIL
from src.modelos import (ControlGobernante, PerfilVia, ResultadoHidraulico,
                         SeccionCircular, TipoMaterial)
from src.modulos.M2_material import catalogo
from src.modulos.M5_verificaciones import (CRITERIO_SUBRASANTE_V4,
                                           REFERENCIA_V4_CRUCE,
                                           REFERENCIA_V4_VIA, REFERENCIAS_V4,
                                           admisible_de_v4,
                                           subrasante_de_v4,
                                           v4_carga_entrada)
from src.modulos.M7_geometria import tamizado_rasante
from tests.apoyo.aproximacion import ABS_CERO, REL_TRANSPORTE
from tests.apoyo.criterios import declarados
from tests.test_M7_geometria import _punto

# 4+205 de la iteracion 16 (CSV y perfil de `ENTRADAS/7 Perfil de la via
# sobre las obras/`): rasante 16.400 y subrasante 15.775 en el eje (paquete
# 0.625), CBR 21.99 (resguardo 0.60), fondo de entrada 15.20. El ramal Y
# ciudad pasa sobre el conducto a 3.25 m de la boca (rasante 17.096); el eje
# del evitamiento, desde 23.25 m.
PERFIL_4205 = ((3.25, 17.096), (5.25, 17.141), (23.25, 16.835),
               (31.25, 16.411), (39.25, 15.988))
SUBRASANTE_CRUCE = 15.775
RESGUARDO = 0.60
SUBRASANTE_RAMAL = 17.096 - 0.625            # 16.471
LIMITE_EJE = SUBRASANTE_CRUCE - RESGUARDO    # 15.175
# Con la declaracion: el ramal menos el resguardo (15.871), con tope en la
# subrasante del cruce (15.775): manda el tope.
LIMITE_DECLARADO = min(SUBRASANTE_RAMAL - RESGUARDO, SUBRASANTE_CRUCE)


def _punto_4205(perfil=PERFIL_4205, confina=None):
    base = _punto(id="4+205", cota_terreno=13.40, cota_rasante=16.400,
                  cota_subrasante=SUBRASANTE_CRUCE, cbr_subrasante=21.99,
                  cota_fondo_entrada=15.20)
    opciones = base.opciones
    if perfil is not None:
        opciones = replace(opciones,
                           perfil_via=PerfilVia(puntos=perfil, pendiente=0.041))
    return replace(base, opciones=replace(
        opciones, via_de_entrada_confina_embalse=confina))


def _resultado(HW):
    return ResultadoHidraulico(
        y_normal=0.29, y_critico=0.40, V_erosion=2.5, V_sedimentacion=2.5,
        Q=0.32, S=0.041, HW_entrada=HW, HW_salida=0.20,
        control_gobernante=ControlGobernante.ENTRADA)


def _con_bombeo(confina=None):
    """Un solo cruce con el eje y bombeo: el borde del lado de la entrada
    queda 0.08 m bajo el eje (rasante 44.20, subrasante 44.05, resguardo
    0.80 del punto de `test_M7_geometria`)."""
    base = _punto()
    perfil = ((2.0, 44.12), (6.0, 44.20), (10.0, 44.12))
    return replace(base, opciones=replace(
        base.opciones, perfil_via=PerfilVia(puntos=perfil, pendiente=0.006),
        via_de_entrada_confina_embalse=confina))


# ===========================================================================
# 1. La ficha y la lectura
# ===========================================================================

def test_la_ficha_es_un_A_de_perfil_con_las_dos_lecturas():
    c = ca.CRITERIOS[CRITERIO_SUBRASANTE_V4]
    assert c.etiqueta == "A" and c.nivel == NIVEL_PERFIL
    assert c.valor == REFERENCIA_V4_VIA
    assert tuple(c.sensibilidad) == REFERENCIAS_V4
    assert "confina el embalse" in c.justificacion
    assert "solo endurece" in c.justificacion
    assert "tope en la subrasante del cruce" in c.justificacion


def test_sin_perfil_la_subrasante_es_la_del_cruce():
    sub, procedencia, s, tope = subrasante_de_v4(
        _punto_4205(perfil=None, confina=True))
    assert sub == pytest.approx(SUBRASANTE_CRUCE, rel=REL_TRANSPORTE)
    assert s is None and tope is None and "cruce" in procedencia


def test_un_borde_de_entrada_mas_alto_no_relaja_sin_declaracion():
    """El ramal (16.471) esta mas alto que el cruce (15.775), pero sin la
    declaracion de la obra manda el cruce: el perfil no dice si es otra
    via o la misma calzada en pendiente."""
    sub, _p, s, tope = subrasante_de_v4(_punto_4205())
    assert sub == pytest.approx(SUBRASANTE_CRUCE, rel=REL_TRANSPORTE)
    assert s is None and tope is None


def test_con_la_declaracion_es_la_calzada_del_extremo_de_entrada():
    """El primer punto del perfil, no el del cruce ni el mas bajo: 17.096 -
    0.625 = 16.471 (el ramal), con tope en la subrasante del cruce."""
    sub, procedencia, s, tope = subrasante_de_v4(_punto_4205(confina=True))
    assert sub == pytest.approx(SUBRASANTE_RAMAL, rel=REL_TRANSPORTE)
    assert s == pytest.approx(3.25, rel=REL_TRANSPORTE)
    assert tope == pytest.approx(SUBRASANTE_CRUCE, rel=REL_TRANSPORTE)
    assert "3.25 m de la boca" in procedencia and "DECLARADA" in procedencia


def test_el_perfil_desordenado_se_lee_desde_la_boca():
    desordenado = tuple(reversed(PERFIL_4205))
    sub, _p, s, _t = subrasante_de_v4(_punto_4205(perfil=desordenado,
                                                  confina=True))
    assert s == pytest.approx(3.25, rel=REL_TRANSPORTE)
    assert sub == pytest.approx(SUBRASANTE_RAMAL, rel=REL_TRANSPORTE)


def test_con_cruce_con_el_eje_el_perfil_y_la_declaracion_no_cuentan():
    with declarados({CRITERIO_SUBRASANTE_V4: REFERENCIA_V4_CRUCE}):
        sub, _p, s, tope = subrasante_de_v4(_punto_4205(confina=True))
        bombeo = subrasante_de_v4(_con_bombeo())
    assert sub == pytest.approx(SUBRASANTE_CRUCE, rel=REL_TRANSPORTE)
    assert s is None and tope is None
    assert bombeo[0] == pytest.approx(44.05, rel=REL_TRANSPORTE)


# ===========================================================================
# 2. V4
# ===========================================================================

@pytest.mark.parametrize("HW", (0.50, 0.57, 0.60, 0.70))
def test_V4_en_4205_sin_y_con_la_declaracion(HW):
    """Agua = 15.20 + HW. Sin declaracion, el limite del cruce (15.175), que
    ninguno cumple. Con ella, el del ramal (15.871) con tope en la
    subrasante del cruce (15.775): cumplen 15.70 y 15.77, no 15.80 ni
    15.90."""
    agua = 15.20 + HW
    sin = v4_carga_entrada(punto=_punto_4205(), resultado=_resultado(HW))
    assert sin.valor_admisible == pytest.approx(LIMITE_EJE,
                                                rel=REL_TRANSPORTE)
    assert not sin.cumple
    con = v4_carga_entrada(punto=_punto_4205(confina=True),
                           resultado=_resultado(HW))
    assert con.valor_admisible == pytest.approx(LIMITE_DECLARADO,
                                                rel=REL_TRANSPORTE)
    assert con.cumple is (agua <= LIMITE_DECLARADO)


def test_la_memoria_declara_la_relajacion_el_tope_y_las_dos_subrasantes():
    v = v4_carga_entrada(punto=_punto_4205(confina=True),
                         resultado=_resultado(0.50))
    nombres = {m.simbolo: m for m in v.paso.sustitucion}
    assert nombres["cota_subrasante"].valor == pytest.approx(
        SUBRASANTE_RAMAL, rel=REL_TRANSPORTE)
    assert nombres["subrasante del cruce"].valor == pytest.approx(
        SUBRASANTE_CRUCE, rel=REL_TRANSPORTE)
    assert nombres["tope: subrasante del cruce"].valor == pytest.approx(
        SUBRASANTE_CRUCE, rel=REL_TRANSPORTE)
    assert "min(" in v.paso.formula
    nota = v.paso.nota_del_proyecto
    assert "MAS ALTA" in nota and "CONFINA" in nota and "TOPE" in nota
    assert "via_de_entrada_confina_embalse_del_punto" in nota
    eleccion = {e.clave_criterio: e for e in v.paso.elecciones}
    assert eleccion[CRITERIO_SUBRASANTE_V4].valor == REFERENCIA_V4_VIA


def test_sin_perfil_V4_es_la_de_siempre():
    v = v4_carga_entrada(punto=_punto_4205(perfil=None, confina=True),
                         resultado=_resultado(0.60))
    assert v.valor_admisible == pytest.approx(LIMITE_EJE, rel=REL_TRANSPORTE)
    simbolos = {m.simbolo for m in v.paso.sustitucion}
    assert "subrasante del cruce" not in simbolos
    assert "tope: subrasante del cruce" not in simbolos
    assert CRITERIO_SUBRASANTE_V4 not in {e.clave_criterio
                                          for e in v.paso.elecciones}
    assert "MAS ALTA" not in (v.paso.nota_del_proyecto or "")


@pytest.mark.parametrize("confina", (None, True))
def test_el_borde_bajo_por_bombeo_endurece_V4(confina):
    """El borde de entrada 0.08 m bajo el eje: el limite baja esos 0.08 m,
    con o sin la declaracion (que solo cambia algo si la calzada es mas
    alta), y la memoria no habla de relajacion ni de tope."""
    v = v4_carga_entrada(punto=_con_bombeo(confina),
                         resultado=_resultado(1.10))
    assert v.valor_admisible == pytest.approx(44.05 - 0.08 - 0.80,
                                              rel=REL_TRANSPORTE)
    assert "MAS ALTA" not in (v.paso.nota_del_proyecto or "")
    assert "tope: subrasante del cruce" not in {m.simbolo
                                                for m in v.paso.sustitucion}


def test_el_tope_solo_manda_si_es_menor():
    """Con un ramal apenas mas alto (0.20 m), su subrasante menos el
    resguardo queda bajo el cruce: manda ella y no el tope."""
    perfil = ((3.25, 16.600),) + PERFIL_4205[1:]
    admisible, sub, _p, _s, tope = admisible_de_v4(
        _punto_4205(perfil=perfil, confina=True), RESGUARDO)
    assert sub == pytest.approx(16.600 - 0.625, rel=REL_TRANSPORTE)
    assert tope == pytest.approx(SUBRASANTE_CRUCE, rel=REL_TRANSPORTE)
    assert admisible == pytest.approx(16.600 - 0.625 - RESGUARDO,
                                      rel=REL_TRANSPORTE)


# ===========================================================================
# 3. El tamizado de 7.A con el mismo limite
# ===========================================================================

def test_el_tamizado_usa_el_limite_de_V4():
    """La rasante minima por resguardo = agua + (rasante - limite de V4):
    sin declaracion, la de siempre; con ella, la de siempre + (limite del
    cruce - limite declarado) = - 0.60 m (manda el tope)."""
    tmc = catalogo(TipoMaterial.TMC)
    sec = SeccionCircular(D=0.90)
    sin = tamizado_rasante(punto=_punto_4205(perfil=None), material=tmc,
                           seccion=sec, HW=0.60)
    no_declarado = tamizado_rasante(punto=_punto_4205(), material=tmc,
                                    seccion=sec, HW=0.60)
    con = tamizado_rasante(punto=_punto_4205(confina=True), material=tmc,
                           seccion=sec, HW=0.60)
    ajuste = LIMITE_EJE - LIMITE_DECLARADO
    assert sin.ajuste_resguardo_m == pytest.approx(0.0, abs=ABS_CERO)
    assert sin.subrasante_v4 is None
    assert no_declarado.ajuste_resguardo_m == pytest.approx(0.0,
                                                            abs=ABS_CERO)
    assert no_declarado.cota_por_resguardo == pytest.approx(
        sin.cota_por_resguardo, rel=REL_TRANSPORTE)
    assert con.ajuste_resguardo_m == pytest.approx(ajuste, rel=REL_TRANSPORTE)
    assert con.subrasante_v4 == pytest.approx(SUBRASANTE_RAMAL,
                                              rel=REL_TRANSPORTE)
    assert con.cota_por_resguardo == pytest.approx(
        sin.cota_por_resguardo + ajuste, rel=REL_TRANSPORTE)


def test_el_tamizado_y_V4_cierran_en_el_mismo_punto():
    """Con la rasante minima del tamizado, el agua queda justo en el limite
    de V4: el tamizado no pide mas ni menos que V4."""
    tmc = catalogo(TipoMaterial.TMC)
    sec = SeccionCircular(D=0.90)
    HW = 0.80
    tam = tamizado_rasante(punto=_punto_4205(confina=True), material=tmc,
                           seccion=sec, HW=HW)
    subir = tam.cota_por_resguardo - 16.400
    alto = _punto_4205(confina=True)
    perfil = tuple((s, z + subir) for s, z in PERFIL_4205)
    alto = replace(alto, cota_rasante=16.400 + subir,
                   cota_subrasante=SUBRASANTE_CRUCE + subir,
                   opciones=replace(alto.opciones, perfil_via=PerfilVia(
                       puntos=perfil, pendiente=0.041)))
    v = v4_carga_entrada(punto=alto, resultado=_resultado(HW))
    assert v.valor_admisible == pytest.approx(15.20 + HW, rel=REL_TRANSPORTE)


# ===========================================================================
# 4. El dato de la obra
# ===========================================================================

def test_la_declaracion_entra_por_los_datos_externos(tmp_path):
    ruta = tmp_path / "externos.json"
    ruta.write_text(json.dumps({"puntos": {"4+205": {
        servicio.CLAVE_VIA_CONFINA_EMBALSE: True}}}), encoding="utf-8")
    externos = servicio.cargar_datos_externos(ruta, {})
    opciones = servicio.opciones_de_la_obra(_punto_4205(perfil=None),
                                            externos)
    assert opciones.via_de_entrada_confina_embalse is True
    assert servicio.CLAVE_VIA_CONFINA_EMBALSE in servicio.CLAVES_BOOLEANAS


@pytest.mark.parametrize("L, avisa", ((17.90, True), (44.0, False)))
def test_un_perfil_mas_largo_que_el_conducto_se_avisa(L, avisa):
    """Auditoria de la fase B: 4+205 corrio con 17.90 m (la longitud por la
    plataforma del eje) y su perfil llega a 39.25 m: la clave se extrapola
    mas alla de la salida. Con la longitud de la obra (44 m) no hay
    aviso."""
    informe = SimpleNamespace(geometria=SimpleNamespace(longitud_m=L),
                              avisos_de_expediente=[])
    servicio._avisar_opciones_de_la_obra(informe, _punto_4205())
    largos = [a for a in informe.avisos_de_expediente
              if "llega a 39.25 m" in a]
    assert bool(largos) is avisa
    if avisa:
        assert "'longitud_m'" in largos[0] and f"{L:.2f} m" in largos[0]
