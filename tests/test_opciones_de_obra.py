"""
tests/test_opciones_de_obra.py
==============================
Las OPCIONES DE LA OBRA (`PuntoCritico.opciones`, `OpcionesDeObra`): lo que el
proyectista declara de una obra en --datos-externos y que el calculo lee como
dato del punto, no como variable de contexto ni como declaracion en caliente.

- `borde_libre_canal_del_punto_m` (VC1, Familia C): el resguardo que el canal
  tiene hoy en el cruce, en lugar del criterio 'borde_libre_canal_m'.
- `carga_velocidad_canal_m` (VC3, Familia C): v^2/2g del canal declarado a
  mano; sin el, VC3 lo calcula con el caudal y la seccion medida del canal.
- `conducto_marco_del_punto` (Familias A y B): la obra prueba el marco de
  concreto en lugar de los tubos.
- `espesor_pared_cajon_del_punto_m`: el canto del marco de ESA obra, que pasa
  por la guardia del criterio 'espesor_pared_cajon' en la carga.
"""

from __future__ import annotations

import math
from dataclasses import replace

import pytest

from src import criterios_adoptados as ca
from src import servicio
from src.modelos import (DatoInvalidoError, Familia, FormaSeccion,
                         OpcionesDeObra, SeccionReceptor, TipoMaterial)
from src.modulos import M2_material as M2
from src.modulos import M5_verificaciones as M5
from src.modulos.M0_carga import COLUMNAS
from src.tolerancias import TOL_REL_CONTINUIDAD_MANNING
from tests.apoyo.aproximacion import ABS_CERO, REL_TRANSPORTE
from tests.test_M2_material import punto_a, puntos  # noqa: F401 (fixtures)
from tests.test_M5_verificaciones import _punto_de_canal, _resultado


def _con(punto, **opciones):
    return replace(punto, opciones=OpcionesDeObra(**opciones))


# --------------------------------------------------------------------------
# El campo del punto
# --------------------------------------------------------------------------

def test_las_opciones_son_un_campo_del_punto_y_no_una_columna_del_csv(
        punto_a):
    assert punto_a.opciones == OpcionesDeObra()
    assert punto_a.opciones.declaradas == ()
    assert "opciones" not in COLUMNAS


def test_no_quedan_variables_de_contexto_para_las_opciones():
    # Hasta esta rama, M2 y M5 las fijaban con `ContextVar` mientras corria
    # el punto; ahora viajan con el punto.
    for modulo, nombre in ((M2, "conducto_marco_del_punto"),
                           (M5, "borde_libre_canal_del_punto"),
                           (M5, "carga_velocidad_canal_del_punto")):
        assert not hasattr(modulo, nombre)


def _externos(por_punto=None, globales=None):
    def datos(d):
        return {k: servicio._dato_externo(k, v, "prueba")
                for k, v in (d or {}).items()}
    return servicio.DatosExternos(
        datos(globales),
        {pid: datos(d) for pid, d in (por_punto or {}).items()})


def test_opciones_de_la_obra_reparte_cada_dato_a_su_familia(punto_a):
    externos = _externos({
        punto_a.id: {"conducto_marco_del_punto": True,
                     "espesor_pared_cajon_del_punto_m": 0.35,
                     "borde_libre_canal_del_punto_m": 0.20,
                     "carga_velocidad_canal_m": 0.05},
        "C-01": {"conducto_marco_del_punto": True,
                 "borde_libre_canal_del_punto_m": 0.20,
                 "carga_velocidad_canal_m": 0.05}})
    de_a = servicio.opciones_de_la_obra(punto_a, externos)
    assert de_a == OpcionesDeObra(conducto_marco=True,
                                  espesor_pared_cajon_m=0.35)
    de_c = servicio.opciones_de_la_obra(_punto_de_canal(), externos)
    # El marco de la Familia C no se declara (siempre es marco), y el borde
    # libre y la carga de velocidad son del canal.
    assert de_c == OpcionesDeObra(borde_libre_canal_m=0.20,
                                  carga_velocidad_canal_m=0.05)


def test_sin_declarar_nada_las_opciones_quedan_vacias(punto_a):
    assert servicio.opciones_de_la_obra(punto_a, _externos()) == \
        OpcionesDeObra()


# --------------------------------------------------------------------------
# VC1 con el borde libre de la obra
# --------------------------------------------------------------------------

def test_vc1_usa_el_borde_libre_de_la_obra():
    resultado = _resultado(HW_entrada=0.90, HW_salida=0.20)
    con_criterio = M5.vc1_borde_libre_canal(punto=_punto_de_canal(),
                                            resultado=resultado)
    assert not con_criterio.cumple          # 37.18 contra 37.48 - 0.50
    assert con_criterio.valor_admisible == pytest.approx(
        36.98, rel=REL_TRANSPORTE)
    de_la_obra = M5.vc1_borde_libre_canal(
        punto=_con(_punto_de_canal(), borde_libre_canal_m=0.20),
        resultado=resultado)
    assert de_la_obra.cumple                # 37.18 contra 37.48 - 0.20
    assert de_la_obra.valor_admisible == pytest.approx(37.28,
                                                       rel=REL_TRANSPORTE)
    # Es un dato del cruce: no hay eleccion dentro de la banda del criterio.
    assert de_la_obra.paso.elecciones == ()
    assert any(m.procedencia == M5.ORIGEN_BORDE_LIBRE_DEL_PUNTO
               for m in de_la_obra.paso.sustitucion)


def test_el_borde_libre_de_la_obra_no_pasa_por_la_banda_del_baden():
    # 0.139 m esta fuera de la banda 0.30-0.50 del criterio y se acepta: es
    # un dato del cruce, no una eleccion dentro de la banda.
    v = M5.vc1_borde_libre_canal(
        punto=_con(_punto_de_canal(), borde_libre_canal_m=0.139),
        resultado=_resultado(HW_entrada=0.60))
    assert v.valor_admisible == pytest.approx(37.48 - 0.139,
                                              rel=REL_TRANSPORTE)


@pytest.mark.parametrize("clave", ["borde_libre_canal_del_punto_m",
                                   "carga_velocidad_canal_m"])
@pytest.mark.parametrize("malo", [-0.1, float("nan"), True, "x"])
def test_la_puerta_rechaza_alturas_sin_sentido(clave, malo):
    with pytest.raises(DatoInvalidoError):
        servicio._dato_externo(clave, malo, "prueba")


@pytest.mark.parametrize("clave", ["borde_libre_canal_del_punto_m",
                                   "carga_velocidad_canal_m"])
def test_la_puerta_admite_el_cero_del_canal(clave):
    assert servicio._dato_externo(clave, 0, "prueba").valor ==         pytest.approx(0.0, abs=ABS_CERO)


# --------------------------------------------------------------------------
# VC3 en energias: la carga de velocidad calculada o declarada
# --------------------------------------------------------------------------

def _punto_vc3(**opciones):
    from tests.test_t3_familia_c import _punto_c01
    punto = replace(_punto_c01(), cota_fondo_receptor=36.20)
    return _con(punto, **opciones)


def _vc3(punto, **kw):
    return M5.vc3_rasante_canal(punto=punto, cota_entrada_msnm=36.30,
                                HW=0.62, TW=0.41, desnivel_perfil_m=0.30, **kw)


def test_vc3_sin_carga_de_velocidad_compara_laminas():
    # perdida en laminas = (36.30 + 0.62) - (36.20 + 0.41) = 0.31 > 0.30
    v = _vc3(_punto_vc3())
    assert not v.cumple
    assert "hv_canal" not in v.paso.formula


def test_vc3_suma_la_carga_de_velocidad_del_canal_aguas_abajo():
    v = _vc3(_punto_vc3(), hv_canal=0.05,
             origen_hv=M5.ORIGEN_CARGA_VELOCIDAD_DECLARADA)
    # en energias: 0.31 - 0.05 = 0.26 <= 0.30
    assert v.cumple
    assert v.valor_obtenido == pytest.approx(0.26, rel=REL_TRANSPORTE)
    assert "hv_canal" in v.paso.formula


@pytest.mark.parametrize("malo", [-0.01, float("inf"), float("nan")])
def test_vc3_rechaza_una_carga_de_velocidad_sin_sentido(malo):
    with pytest.raises(DatoInvalidoError):
        _vc3(_punto_vc3(), hv_canal=malo)


_CANAL = SeccionReceptor(b_m=1.0, z_HV=1.0, S=0.002, n=0.015,
                         altura_total_m=1.0)


def _tirante_normal_a_mano(Q, b, z, S, n):
    """Manning por biseccion, independiente de M3."""
    def caudal(y):
        A = (b + z * y) * y
        P = b + 2 * y * math.sqrt(1 + z * z)
        return A * (A / P) ** (2 / 3) * math.sqrt(S) / n
    bajo, alto = 1e-9, 10.0
    for _ in range(200):
        medio = (bajo + alto) / 2
        bajo, alto = (medio, alto) if caudal(medio) < Q else (bajo, medio)
    return (bajo + alto) / 2


def test_la_carga_de_velocidad_del_canal_sale_de_su_seccion_y_su_caudal():
    Q = 0.80
    hv, y_n, A, v = M5.carga_velocidad_canal(Q=Q, seccion=_CANAL)
    y_mano = _tirante_normal_a_mano(Q, 1.0, 1.0, 0.002, 0.015)
    A_mano = (1.0 + y_mano) * y_mano
    rel = TOL_REL_CONTINUIDAD_MANNING
    assert y_n == pytest.approx(y_mano, rel=rel)
    assert A == pytest.approx(A_mano, rel=rel)
    assert v == pytest.approx(Q / A_mano, rel=rel)
    assert hv == pytest.approx((Q / A_mano) ** 2 / (2 * 9.81), rel=rel)


def test_la_carga_de_velocidad_con_caudal_nulo_es_cero():
    assert M5.carga_velocidad_canal(Q=0.0, seccion=_CANAL)[0] ==         pytest.approx(0.0, abs=ABS_CERO)


def test_vc3_calcula_la_carga_de_velocidad_si_la_obra_no_la_declara():
    hv, origen = M5.carga_velocidad_del_canal_del_punto(
        punto=_punto_vc3(), Q=0.80, seccion=_CANAL)
    assert hv == pytest.approx(M5.carga_velocidad_canal(
        Q=0.80, seccion=_CANAL)[0], rel=REL_TRANSPORTE)
    assert "seccion medida" in origen
    assert "carga_velocidad_canal_m" in origen   # dice como reemplazarla


def test_la_carga_de_velocidad_declarada_reemplaza_a_la_calculada():
    hv, origen = M5.carga_velocidad_del_canal_del_punto(
        punto=_punto_vc3(carga_velocidad_canal_m=0.043), Q=0.80,
        seccion=_CANAL)
    assert hv == pytest.approx(0.043, rel=REL_TRANSPORTE)
    assert origen == M5.ORIGEN_CARGA_VELOCIDAD_DECLARADA


def test_sin_seccion_medida_ni_valor_declarado_vc3_compara_laminas():
    assert M5.carga_velocidad_del_canal_del_punto(
        punto=_punto_vc3(), Q=0.80, seccion=None) == (None, "")


def test_pieza_vc3_lleva_la_carga_de_velocidad_calculada():
    from src.modelos import DatosDeExpediente
    expediente = DatosDeExpediente(desnivel_perfil_canal_m=0.30,
                                   seccion_canal=_CANAL)
    v = M5.pieza_vc3(punto=_punto_vc3(),
                     resultado=replace(_resultado(Q=0.80), TW_m=0.41),
                     expediente=expediente)
    (hv,) = [m for m in v.paso.sustitucion if m.simbolo == "hv_canal"]
    # con el MISMO tirante con que VC3 mide la lamina aguas abajo (el TW)
    assert hv.valor == pytest.approx(
        M5.carga_velocidad_canal(Q=0.80, seccion=_CANAL, tirante=0.41)[0],
        rel=REL_TRANSPORTE)
    assert "TW aguas abajo" in hv.procedencia
    assert "calculada" in v.paso.nota_del_proyecto


def test_la_carga_de_velocidad_usa_el_tirante_que_se_le_da():
    hv, y, A, v = M5.carga_velocidad_canal(Q=0.80, seccion=_CANAL,
                                           tirante=0.50)
    assert y == pytest.approx(0.50, rel=REL_TRANSPORTE)
    assert A == pytest.approx((1.0 + 0.50) * 0.50, rel=REL_TRANSPORTE)
    assert hv == pytest.approx((0.80 / A) ** 2 / (2 * 9.81),
                               rel=REL_TRANSPORTE)
    # sin tirante (salida libre), el normal
    normal = M5.carga_velocidad_canal(Q=0.80, seccion=_CANAL, tirante=0.0)
    assert normal == M5.carga_velocidad_canal(Q=0.80, seccion=_CANAL)


# --------------------------------------------------------------------------
# El marco en la Familia A
# --------------------------------------------------------------------------

def test_la_familia_a_prueba_el_marco_si_la_obra_lo_declara(punto_a):
    assert {m.forma for m in M2.materiales_candidatos(punto_a)} == {
        FormaSeccion.CIRCULAR}
    con_marco = _con(punto_a, conducto_marco=True)
    (marco,) = M2.materiales_candidatos(con_marco)
    assert M2.tipos_candidatos(con_marco) == (TipoMaterial.CONCRETO_REFORZADO,)
    assert marco.forma is FormaSeccion.RECTANGULAR
    # `false` es «solo tubos»: lo mismo que sin declarar en la Familia A.
    sin_marco = _con(punto_a, conducto_marco=False)
    assert len(M2.materiales_candidatos(sin_marco)) == len(TipoMaterial)


def test_el_marco_de_la_obra_exige_un_booleano():
    with pytest.raises(DatoInvalidoError):
        servicio._dato_externo("conducto_marco_del_punto", "si", "prueba")


# --------------------------------------------------------------------------
# El canto del marco de la obra
# --------------------------------------------------------------------------

def test_el_canto_de_la_obra_viaja_en_el_marco_y_no_declara_el_criterio(
        punto_a):
    obra = _con(punto_a, conducto_marco=True, espesor_pared_cajon_m=0.35)
    (marco,) = M2.materiales_candidatos(obra)
    assert marco.espesor_marco_m == pytest.approx(0.35, rel=REL_TRANSPORTE)
    assert M2.espesor_pared(marco, 0.60) == pytest.approx(
        0.35, rel=REL_TRANSPORTE)
    assert M2.clave_del_canto(marco) == "espesor_pared_cajon_del_punto_m"
    texto, _, clave = M2.procedencia_del_espesor(marco)
    assert clave == "espesor_pared_cajon_del_punto_m"
    # El criterio del proyecto sigue siendo el suyo: nada se declaro en
    # caliente.
    assert not ca.declarado_en_caliente("espesor_pared_cajon")
    (sin_canto,) = M2.materiales_candidatos(_con(punto_a, conducto_marco=True))
    assert sin_canto.espesor_marco_m is None
    assert M2.clave_del_canto(sin_canto) == "espesor_pared_cajon"
    assert M2.espesor_pared(sin_canto, 0.60) == pytest.approx(
        ca.valor("espesor_pared_cajon"), rel=REL_TRANSPORTE)


def test_el_canto_de_la_obra_no_toca_a_los_tubos(punto_a):
    obra = _con(punto_a, espesor_pared_cajon_m=0.35)
    assert all(m.espesor_marco_m is None
               for m in M2.materiales_candidatos(obra))
    (tubo, *_) = M2.materiales_candidatos(punto_a)
    assert M2.con_canto_de_la_obra(tubo, obra) is tubo


@pytest.mark.parametrize("malo", [-0.3, 0.0, float("nan"), True, "x"])
def test_la_puerta_rechaza_un_canto_sin_sentido(malo):
    with pytest.raises(DatoInvalidoError):
        servicio._dato_externo("espesor_pared_cajon_del_punto_m", malo,
                               "prueba")


def test_la_puerta_somete_el_canto_a_la_guardia_del_criterio(monkeypatch):
    assert servicio._dato_externo("espesor_pared_cajon_del_punto_m", 0.35,
                                  "prueba").valor == pytest.approx(
        0.35, rel=REL_TRANSPORTE)
    vistos = []

    def guardia(clave, valor):
        vistos.append((clave, valor))
        raise ValueError("fuera de la banda")

    monkeypatch.setattr(ca, "verificar_declaracion", guardia)
    with pytest.raises(DatoInvalidoError) as exc:
        servicio._dato_externo("espesor_pared_cajon_del_punto_m", 0.35,
                               "prueba")
    ((clave, valor),) = vistos
    assert clave == "espesor_pared_cajon"
    assert valor == pytest.approx(0.35, rel=REL_TRANSPORTE)
    assert "fuera de la banda" in str(exc.value)


# --------------------------------------------------------------------------
# Las claves existen y van a su familia
# --------------------------------------------------------------------------

def test_las_claves_de_la_obra_son_externas_y_de_su_familia():
    for clave in ("borde_libre_canal_del_punto_m", "carga_velocidad_canal_m"):
        assert clave in servicio.CLAVES_EXTERNAS
        assert servicio.FAMILIAS_QUE_USAN[clave] == (Familia.C,)
    assert "conducto_marco_del_punto" in servicio.CLAVES_BOOLEANAS
    assert servicio.FAMILIAS_QUE_USAN["conducto_marco_del_punto"] == (
        Familia.A, Familia.B)
    assert "espesor_pared_cajon_del_punto_m" in servicio.CLAVES_EXTERNAS
