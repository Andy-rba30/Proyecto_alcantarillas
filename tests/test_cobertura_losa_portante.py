"""
--- paso 3 (precision de diseño en las validaciones) --- La cobertura a lo
largo del conducto con el perfil de la via, la losa portante con la
excepcion CONDICIONADA de V4, la carga de rueda sin relleno en el portico y
el refuerzo de distribucion de 9.7.3.2.

  1. El dato externo 'perfil_via_sobre_conducto' y su validacion.
  2. La rasante equivalente R = min(z(s) + S s): la G1 y el relleno minimo
     y maximo sobre la clave.
  3. La losa portante: la excepcion de V4 solo con las tres condiciones.
  4. El portico con el relleno minimo y el maximo del perfil, con la losa
     portante (relleno negativo) y con la distribucion de 9.7.3.2.
  5. El IM de 3.6.2.2 con la cubierta de tierra cero.
"""

import math
from dataclasses import replace

import pytest

from src import constantes_normativas as _CN
from src.constantes_fisicas import PIE_EN_METROS
from src.modelos import (DatoInvalidoError, FormaSeccion, PerfilVia,
                         SeccionCircular, SeccionRectangular, TipoMaterial)
from src.modulos import M8_estructural as M8
from src.modulos.M2_material import catalogo
from src.modulos.M5_verificaciones import (altura_relleno_sobre_clave,
                                           alturas_relleno_del_perfil,
                                           excepcion_losa_portante,
                                           losa_portante_declarada,
                                           perfil_de_cobertura,
                                           v4_carga_entrada)
from src.modulos.M7_geometria import tamizado_rasante
from tests.apoyo.aproximacion import ABS_CERO, REL_TRANSPORTE
from tests.apoyo.criterios import declarados
from tests.test_M7_geometria import _punto, _resultado
from tests.test_ve5_portico_marco import DECLARACIONES_CAJON, a01  # noqa: F401  (fixture)

S_PERFIL = 0.006
# z + S s = 45.00, 44.46, 45.12: R = 44.46 en s = 10, el maximo 45.12 en s = 20.
PUNTOS = ((0.0, 45.00), (10.0, 44.40), (20.0, 45.00))


def _con_perfil(punto, puntos=PUNTOS, S=S_PERFIL, **opciones):
    return replace(punto, opciones=replace(
        punto.opciones, perfil_via=PerfilVia(puntos=puntos, pendiente=S),
        **opciones))


@pytest.fixture
def hdpe():
    return catalogo(TipoMaterial.HDPE)


def _marco():
    with declarados(DECLARACIONES_CAJON):
        return catalogo(TipoMaterial.CONCRETO_REFORZADO,
                        forma=FormaSeccion.RECTANGULAR)


# ===========================================================================
# 1. El dato externo
# ===========================================================================

def test_el_perfil_se_valida_y_vuelve_perfil_via():
    from src.servicio import validar_perfil_via
    p = validar_perfil_via([[0, 45.0], [10.5, 44.4]], "prueba")
    assert isinstance(p, PerfilVia)
    assert [c for par in p.puntos for c in par] == pytest.approx(
        [0.0, 45.0, 10.5, 44.4], abs=ABS_CERO)
    assert p.pendiente is None


@pytest.mark.parametrize("bruto", [
    [], "0,45", [[0, 45.0, 1.0]], [[True, 45.0]], [[0, float("nan")]],
    [[-1.0, 45.0]], [[0, 45.0], [0, 45.1]], [[5, 45.0], [2, 45.1]],
    [[0, "45"]]])
def test_el_perfil_mal_formado_se_rechaza(bruto):
    from src.servicio import validar_perfil_via
    with pytest.raises(DatoInvalidoError):
        validar_perfil_via(bruto, "prueba")


def test_el_bucle_de_MD_recibe_el_perfil_con_la_pendiente(monkeypatch):
    """`_resolver_longitud` le da al perfil la pendiente del conducto en el
    punto completado; el bucle de MD (la cabida de 7.A y V4) tiene que
    recibir ESE punto y no el que habia antes, o mediria la cobertura en el
    cruce (defecto hallado en la corrida de la iteracion 16)."""
    from types import SimpleNamespace
    from src import servicio

    class _Alto(Exception):
        pass

    informe = servicio.InformePunto(punto=_con_perfil(_punto(), S=None))
    informe.durabilidad = object()

    def resolver_longitud(inf, _externos):
        p = inf.punto_de_calculo
        inf.punto_completado = replace(p, opciones=replace(
            p.opciones, perfil_via=p.opciones.perfil_via.con_pendiente(
                S_PERFIL)))
        return SimpleNamespace(valor=20.0)

    visto = {}

    def disenar(punto, **_kw):
        visto["punto"] = punto
        raise _Alto

    monkeypatch.setattr(servicio, "_resolver_longitud", resolver_longitud)
    monkeypatch.setattr(servicio, "_resolver_tw",
                        lambda *_a: SimpleNamespace(valor=0.0))
    monkeypatch.setattr(servicio, "_fase_embocadura", lambda _i: True)
    monkeypatch.setattr(servicio, "_S_del_diseno", lambda *_a: S_PERFIL)
    monkeypatch.setattr(servicio, "_datos_de_expediente", lambda *_a: None)
    monkeypatch.setattr(servicio, "disenar_punto", disenar)
    with pytest.raises(_Alto):
        servicio._fase_diseno(informe, SimpleNamespace(valor=lambda *_a: 1.0))
    assert visto["punto"].opciones.perfil_via.pendiente == pytest.approx(
        S_PERFIL, rel=REL_TRANSPORTE)


def test_MD_reconoce_la_falta_de_cabida_con_la_subrasante_del_perfil(hdpe):
    """El escalon que cabe en el cruce (subrasante 44.85, clave 43.65) pero
    no en el punto bajo del perfil (z + S s = 43.70 -> subrasante equivalente
    43.55) es un escalon SIN CABIDA para MD, no un dato invalido: MD compara
    con la misma subrasante con que V7 se detiene (defecto hallado en la
    corrida de la iteracion 16 con perfiles)."""
    from src.modulos import MD
    base = _punto(cota_rasante=45.00, cota_subrasante=44.85)
    punto = _con_perfil(base, puntos=((0.0, 45.00), (10.0, 43.64)))
    exc = DatoInvalidoError("cota_subrasante", valor=44.85, id_punto="A-01",
                            motivo="prueba")
    sec = SeccionCircular(D=1.50)
    sin = MD._escalon_sin_cabida(punto, hdpe, sec, exc, (), _resultado())
    assert sin is not None
    assert sin.cota_subrasante == pytest.approx(43.55, rel=REL_TRANSPORTE)
    assert MD._escalon_sin_cabida(base, hdpe, sec, exc, (),
                                  _resultado()) is None


def test_las_dos_claves_estan_en_el_censo_de_entradas():
    from src import servicio
    from src.variables_entrada import _EXTERNOS
    for clave in (servicio.CLAVE_PERFIL_VIA, servicio.CLAVE_LOSA_PORTANTE):
        assert clave in servicio.CLAVES_EXTERNAS and clave in _EXTERNOS
    assert servicio.CLAVE_LOSA_PORTANTE in servicio.CLAVES_BOOLEANAS


# ===========================================================================
# 2. La rasante equivalente
# ===========================================================================

def test_la_rasante_equivalente_es_el_minimo_de_z_mas_S_s():
    pc = perfil_de_cobertura(_con_perfil(_punto(cota_rasante=45.00,
                                                 cota_subrasante=44.85)))
    assert pc.rasante_equivalente == pytest.approx(44.46, rel=REL_TRANSPORTE)
    assert pc.s_gobierna == pytest.approx(10.0, rel=REL_TRANSPORTE)
    assert pc.rasante_equivalente_max == pytest.approx(45.12,
                                                       rel=REL_TRANSPORTE)
    assert pc.ajuste_m == pytest.approx(0.54, rel=REL_TRANSPORTE)


def test_la_subrasante_de_cobertura_es_la_equivalente_menos_el_paquete():
    """Sin perfil, la subrasante del cruce; con perfil, R - e_paq, la que
    usan V7, la Fase 8 y MD (44.46 - 0.15 = 44.31)."""
    from src.modulos.M5_verificaciones import subrasante_de_cobertura
    base = _punto(cota_rasante=45.00, cota_subrasante=44.85)
    assert subrasante_de_cobertura(base) == pytest.approx(
        44.85, rel=REL_TRANSPORTE)
    assert subrasante_de_cobertura(_con_perfil(base)) == pytest.approx(
        44.31, rel=REL_TRANSPORTE)


def test_sin_perfil_o_sin_pendiente_no_hay_perfil_de_cobertura():
    assert perfil_de_cobertura(_punto()) is None
    assert perfil_de_cobertura(_con_perfil(_punto(), S=None)) is None


def test_la_G1_con_perfil_pide_la_rasante_del_punto_bajo_de_la_via(hdpe):
    """Sin perfil la rasante 45.00 sobra (minima 44.55: clave 43.65 + 0.75 +
    0.15). Con el perfil el punto bajo esta en s = 10 con la clave 0.06 m
    mas baja: R = 44.46, y la minima sube en 45.00 - 44.46 = 0.54 m."""
    base = _punto(cota_rasante=45.00, cota_subrasante=44.85)
    sin = tamizado_rasante(punto=base, material=hdpe,
                           seccion=SeccionCircular(D=1.50), HW=0.50)
    con = tamizado_rasante(punto=_con_perfil(base), material=hdpe,
                           seccion=SeccionCircular(D=1.50), HW=0.50)
    assert sin.factible and sin.perfil is None
    assert con.perfil is not None
    assert con.ajuste_perfil_m == pytest.approx(0.54, rel=REL_TRANSPORTE)
    assert con.cota_rasante_min == pytest.approx(sin.cota_rasante_min + 0.54,
                                                 rel=REL_TRANSPORTE)
    assert not con.factible
    assert con.delta_rasante_m == pytest.approx(0.09, rel=REL_TRANSPORTE)


def test_el_relleno_sobre_la_clave_es_el_minimo_y_el_maximo_del_perfil(hdpe):
    """Clave 43.65, paquete 0.15: en el cruce 44.85 - 43.65 = 1.20; con el
    perfil, el minimo 44.46 - 0.15 - 43.65 = 0.66 y el maximo 0.66 + (45.12 -
    44.46) = 1.32."""
    base = _punto(cota_rasante=45.00, cota_subrasante=44.85)
    sec = SeccionCircular(D=1.50)
    assert altura_relleno_sobre_clave(punto=base, material=hdpe,
                                      seccion=sec) == pytest.approx(
                                          1.20, rel=REL_TRANSPORTE)
    assert alturas_relleno_del_perfil(punto=base, material=hdpe,
                                      seccion=sec) == pytest.approx(
                                          (1.20, 1.20), rel=REL_TRANSPORTE)
    mn, mx = alturas_relleno_del_perfil(punto=_con_perfil(base),
                                        material=hdpe, seccion=sec)
    assert mn == pytest.approx(0.66, rel=REL_TRANSPORTE)
    assert mx == pytest.approx(1.32, rel=REL_TRANSPORTE)


# ===========================================================================
# 3. La losa portante: la excepcion CONDICIONADA de V4
# ===========================================================================

def test_la_losa_portante_solo_vale_en_un_marco(hdpe):
    portante = replace(_punto(), opciones=replace(_punto().opciones,
                                                  losa_portante=True))
    assert losa_portante_declarada(portante, _marco())
    assert not losa_portante_declarada(portante, hdpe)
    assert not losa_portante_declarada(_punto(), _marco())


@pytest.mark.parametrize("HW, portante, cumple", [
    (1.40, True, True),      # las tres condiciones: rige la excepcion
    (1.60, True, False),     # el agua pasa el techo interior (1.50 m)
    (1.40, False, False),    # sin la losa portante declarada
    (1.00, False, True),     # el resguardo normal se cumple: sin excepcion
])
def test_V4_exceptua_solo_con_las_tres_condiciones(HW, portante, cumple):
    """Entrada 42.10, subrasante 44.05, CBR 8.5 -> resguardo 0.80: HW <=
    1.15 m. El marco 2.00 x 1.50 tiene 1.50 m de altura interior."""
    base = _punto()
    punto = replace(base, opciones=replace(base.opciones,
                                           losa_portante=portante))
    marco, sec = _marco(), SeccionRectangular(B=2.00, H=1.50)
    with declarados(DECLARACIONES_CAJON):
        v = v4_carga_entrada(punto=punto, resultado=_resultado(HW_entrada=HW),
                             material=marco, seccion=sec)
        rige = excepcion_losa_portante(punto=punto, material=marco,
                                       seccion=sec, HW=HW)
    assert v.cumple is cumple
    exceptuado = rige and not HW <= 1.15
    assert ("losa portante" in (v.paso.nota_del_proyecto or "")) is exceptuado
    if exceptuado:
        assert {"AASHTO_LRFD_9.12.6.6.3#SIN_COBERTURA",
                "MC_HHD.4.1.1.3.4a#NIVELES"} <= set(v.paso.citas_textuales)


# ===========================================================================
# 4. El portico: relleno minimo y maximo, losa portante, distribucion
# ===========================================================================

def _portico(punto, H_rel, H_max=None, B=2.0, H=1.5):
    with declarados(DECLARACIONES_CAJON):
        return M8.disenar_portico(
            punto=punto, material=_marco(), seccion=SeccionRectangular(B=B, H=H),
            altura_relleno=H_rel, altura_relleno_max=H_max)


def test_el_portico_combina_el_relleno_minimo_y_el_maximo(a01):
    solo = _portico(a01, 1.0)
    dos = _portico(a01, 1.0, H_max=1.6)
    assert len(dos.envolventes) == 2 * len(solo.envolventes)
    assert all("relleno minimo" in e[0] or "relleno maximo" in e[0]
               for e in dos.envolventes)
    codigos = [p.codigo for p in dos.pasos]
    assert M8.CODIGO_PASO_PORTICO_CARGAS_MAX in codigos
    assert M8.CODIGO_PASO_PORTICO_CARGAS_MAX not in [p.codigo
                                                     for p in solo.pasos]
    assert dos.relleno_max_m == pytest.approx(1.6, rel=REL_TRANSPORTE)
    assert solo.relleno_max_m is None
    # El paso del maximo pesa mas tierra que el del minimo.
    w_ev = {p.codigo: p.resultado.valor for p in dos.pasos
            if p.codigo in (M8.CODIGO_PASO_PORTICO_CARGAS,
                            M8.CODIGO_PASO_PORTICO_CARGAS_MAX)}
    assert w_ev[M8.CODIGO_PASO_PORTICO_CARGAS_MAX] >         w_ev[M8.CODIGO_PASO_PORTICO_CARGAS]
    # La envolvente no puede ser menor que la del relleno minimo solo.
    sec = "losa_superior_1_centro"

    def m_max(d):
        return max(abs(e.M_kNm_m) for (_n, _s, es) in d.envolventes
                   for e in es if e.seccion == sec)
    assert m_max(dos) >= m_max(solo)


def test_el_relleno_maximo_igual_al_minimo_no_duplica(a01):
    assert len(_portico(a01, 1.0, H_max=1.0).envolventes) == \
        len(_portico(a01, 1.0).envolventes)


def test_el_maximo_menor_que_el_minimo_se_rechaza(a01):
    with pytest.raises(DatoInvalidoError):
        _portico(a01, 1.0, H_max=0.5)


def test_sin_losa_portante_el_relleno_negativo_se_rechaza(a01):
    with pytest.raises(DatoInvalidoError):
        _portico(a01, -0.05)


def test_con_losa_portante_la_clave_entra_en_el_paquete(a01):
    """La clave 0.05 m dentro del paquete: sin suelo encima, el EV es solo
    el paquete que queda (e_paq - 0.05), y la cubierta de tierra del IM es
    cero (IM = 33 %)."""
    from src.modulos.M7_geometria import espesor_paquete
    portante = replace(a01, opciones=replace(a01.opciones,
                                             losa_portante=True))
    e_paq = espesor_paquete(portante)
    assert e_paq > 0.05
    d = _portico(portante, -0.05)
    cargas = next(p for p in d.pasos
                  if p.codigo == M8.CODIGO_PASO_PORTICO_CARGAS)
    assert "losa portante" in " ".join(m.procedencia for m in cargas.sustitucion)
    assert d.distribucion_obligatoria and d.distribucion
    # El EV es el del paquete que queda sobre la clave: frente a la clave en
    # la subrasante, en la proporcion (e_paq - 0.05) / e_paq, con el F_e de
    # cada uno (12.11.2.2.1, que crece con H_total).
    en_la_subrasante = next(p for p in _portico(portante, 0.0).pasos
                            if p.codigo == M8.CODIGO_PASO_PORTICO_CARGAS)

    def F_e(p):
        return next(m.valor for m in p.sustitucion if m.simbolo == "F_e")
    assert cargas.resultado.valor / en_la_subrasante.resultado.valor == \
        pytest.approx(F_e(cargas) * (e_paq - 0.05)
                      / (F_e(en_la_subrasante) * e_paq), rel=REL_TRANSPORTE)
    # Sin suelo sobre la clave, la cubierta del IM es cero: el 33 % entero.
    with declarados(DECLARACIONES_CAJON):
        dem = M8.demanda_marco(punto=portante, material=_marco(),
                               seccion=SeccionRectangular(B=2.0, H=1.5),
                               altura_relleno=-0.05)
    (ll,) = [p for p in dem.pasos if p.codigo == "F8.LL"]
    (im,) = [m for m in ll.sustitucion if m.simbolo == "IM"]
    assert im.valor == pytest.approx(33.0, rel=REL_TRANSPORTE)
    # Con la clave sobre la rasante no hay portico.
    with pytest.raises(DatoInvalidoError):
        _portico(portante, -(e_paq + 0.01))


def test_la_distribucion_es_el_porcentaje_del_principal_provisto(a01):
    """9.7.3.2 con el principal paralelo al trafico: 100/√S <= 50 %, S la luz
    libre en ft (9.7.2.3). B = 2.0 m -> S = 6.562 ft -> 39.04 %."""
    d = _portico(a01, 0.30)
    S_ft = 2.0 / PIE_EN_METROS
    pct = min(100 / math.sqrt(S_ft), 50)
    assert f"{pct:.2f}" == "39.04"
    (fila,) = d.distribucion
    clave = f"losa_superior_1_{M8.SECCION_CENTRO}.{M8.CARA_INTERIOR}"
    principal = next(a for a in d.armados if a.clave == clave)
    As_p = (principal.barra.As_provisto if principal.barra is not None
            else principal.As_adoptado)
    assert fila.As_requerido == pytest.approx(pct / 100 * As_p,
                                              rel=REL_TRANSPORTE)
    assert fila.As_adoptado == pytest.approx(max(fila.As_requerido,
                                                 fila.As_minimo),
                                             rel=REL_TRANSPORTE)
    assert fila.posicion.startswith(f"losa_superior_1.{M8.CARA_INTERIOR}:")
    assert M8.CODIGO_PASO_PORTICO_DISTRIBUCION in [p.codigo for p in d.pasos]


def test_el_tope_de_50_rige_en_luces_cortas():
    assert _CN.DISTRIBUCION_COEF_PARALELO_SI / math.sqrt(
        1.0) > _CN.DISTRIBUCION_TOPE_PARALELO_PCT


def test_el_coeficiente_en_si_es_el_de_pies_de_la_norma():
    """100/√S con S en ft es 100·√0.3048/√S con S en m."""
    for S_m in (1.2, 2.0, 4.0):
        assert _CN.DISTRIBUCION_COEF_PARALELO_SI / math.sqrt(S_m) ==             pytest.approx(_CN.DISTRIBUCION_COEF_PARALELO_PCT_PIE
                          / math.sqrt(S_m / PIE_EN_METROS), rel=REL_TRANSPORTE)


# ===========================================================================
# 5. El IM con la cubierta de tierra cero
# ===========================================================================

def test_el_IM_con_cubierta_cero_es_el_33_por_ciento():
    """3.6.2.2: IM = 33 (1 - 0.125 D_E) >= 0 %, con D_E = 0 bajo la losa
    portante: el impacto entero."""
    cv = M8.carga_viva_enterrada(
        H=0.15, D_i=2.0, D_E=0.0, conducto=M8.CONDUCTO_CAJON, id_punto="X",
        efecto=lambda P_L, _l_w: P_L, efecto_descripcion="prueba")
    assert cv.IM_pct == pytest.approx(33.0, rel=REL_TRANSPORTE)
    with pytest.raises(DatoInvalidoError):
        M8.carga_viva_enterrada(
            H=0.15, D_i=2.0, D_E=-0.01, conducto=M8.CONDUCTO_CAJON,
            id_punto="X", efecto=lambda P_L, _l_w: P_L,
            efecto_descripcion="prueba")


# ===========================================================================
# 6. El tubo a lo largo del perfil: lo elegido cumple del minimo al maximo
# ===========================================================================

def _tubo_de_A01():
    from tests.fixtures.casos_patron import CP_FASE_8_ESTRUCTURAL as CP
    punto = CP["punto_A01"]()
    mat = catalogo(TipoMaterial.CONCRETO_REFORZADO)
    sec = SeccionCircular(CP["D"])
    H = altura_relleno_sobre_clave(punto=punto, material=mat, seccion=sec)
    return punto, mat, sec, H


def test_el_tubo_sin_maximo_es_la_verificacion_de_siempre():
    punto, mat, sec, H = _tubo_de_A01()
    r = M8.verificar_conducto(punto=punto, material=mat, seccion=sec,
                              altura_relleno=H)
    for H_max in (None, H):
        p = M8.verificar_conducto_en_el_perfil(
            punto=punto, material=mat, seccion=sec, altura_relleno=H,
            altura_relleno_max=H_max)
        assert p == r


def test_el_tubo_que_llega_al_maximo_del_perfil_no_cambia():
    punto, mat, sec, H = _tubo_de_A01()
    r = M8.verificar_conducto(punto=punto, material=mat, seccion=sec,
                              altura_relleno=H)
    H_max = (H + r.relleno_maximo_m) / 2
    p = M8.verificar_conducto_en_el_perfil(
        punto=punto, material=mat, seccion=sec, altura_relleno=H,
        altura_relleno_max=H_max)
    assert p.seleccion == r.seleccion and p.verificaciones == r.verificaciones
    assert p.avisos[-1].endswith("vale en todo el tramo.")


def test_el_tubo_que_se_agota_antes_del_maximo_sube_de_clase():
    """La Clase del minimo se agota en su relleno maximo: con el perfil
    pasado ese cruce gobierna una clase mas fuerte, verificada justo
    despues del cruce, que llega hasta el maximo del perfil."""
    punto, mat, sec, H = _tubo_de_A01()
    r = M8.verificar_conducto(punto=punto, material=mat, seccion=sec,
                              altura_relleno=H)
    H_max = r.relleno_maximo_m + 0.5
    p = M8.verificar_conducto_en_el_perfil(
        punto=punto, material=mat, seccion=sec, altura_relleno=H,
        altura_relleno_max=H_max)
    assert p.cumple and p.seleccion != r.seleccion
    assert p.H_relleno_m > r.relleno_maximo_m
    assert p.relleno_maximo_m >= H_max
    assert f"«{r.seleccion}» se agota" in p.avisos[-1]
    assert f"gobierna «{p.seleccion}»" in p.avisos[-1]
    # Lo que gobierna tambien cumple con el relleno minimo.
    assert M8.verificar_conducto(punto=punto, material=mat, seccion=sec,
                                 altura_relleno=H).cumple


def test_el_maximo_del_tubo_menor_que_el_minimo_se_rechaza():
    punto, mat, sec, H = _tubo_de_A01()
    with pytest.raises(DatoInvalidoError):
        M8.verificar_conducto_en_el_perfil(
            punto=punto, material=mat, seccion=sec, altura_relleno=H,
            altura_relleno_max=H / 2)


def test_la_fase_5_del_tubo_pasa_el_maximo_del_perfil():
    """`verificaciones_estructurales` (la Fase 5) usa el mismo recorrido."""
    punto, mat, sec, H = _tubo_de_A01()
    r = M8.verificar_conducto(punto=punto, material=mat, seccion=sec,
                              altura_relleno=H)
    H_max = r.relleno_maximo_m + 0.5
    assert M8.verificaciones_estructurales(
        punto=punto, material=mat, seccion=sec, altura_relleno=H,
        altura_relleno_max=H_max) == M8.verificar_conducto_en_el_perfil(
            punto=punto, material=mat, seccion=sec, altura_relleno=H,
            altura_relleno_max=H_max).verificaciones
