"""
tests/test_losa_arriostrante.py
===============================
Cierre de E4/E5 (D1): la losa de entrega monolitica que arriostra un alero
contra el otro (`losa_arriostrante_del_punto`, `M9_cabezal.arriostre`) y el
metrado de la capa de reemplazo bajo los cabezales, su geomalla y el acero de
esa losa (`M12_metrados`).

Los numeros de LA1 y LA2 se calculan A MANO sobre un cabezal de prueba: el
mismo empuje en todas las franjas, para que la media del alero sea ese empuje.
"""

from __future__ import annotations

import math
from types import SimpleNamespace

import pytest

from src import indice_formulas as ind
from src import servicio
from src.modelos import (CARGA_EH, CombinacionDeEstabilidad,
                         CondicionAnalisis, DatoFaltanteError,
                         DatoInvalidoError, LosaArriostrante, MARCO_ASD,
                         MARCO_LRFD, MURO_ALERO, MURO_CABEZAL,
                         SeccionCircular)
from src.modulos import M12_metrados as M12
from src.modulos import M9_cabezal as M9
from src.tolerancias import FRACCIONES_DE_ESTABILIDAD_DEL_ALERO as FRANJAS
from tests.apoyo.aproximacion import ABS_CERO, REL_TRANSPORTE
from tests.apoyo.criterios import declarados
from tests.test_M12_metrados import _cabezal, _punto as _punto_m12
from tests.test_cierre_c2_metrados import _cotas

LOSA = {"unida_al_marco": True, "documento": "memoria de PRUEBA",
        "fecha": "2026-12-09", "metodo": "equilibrio de PRUEBA"}


def _declarada(**cambios):
    return servicio.validar_losa_arriostrante(dict(LOSA, **cambios))


def _aleros(corto=2.0, largo=3.0, alfa=45.0, alfa_largo=30.0):
    return SimpleNamespace(angulo_grados=alfa, angulo_largo_grados=alfa_largo,
                           longitud_corto=corto, longitud_largo=largo,
                           longitudes=(corto, largo))


def _arriostre(longitud_losa=3.0, **cambios):
    from src.modelos import ArriostreDelCabezal
    return ArriostreDelCabezal(
        declarada=_declarada(**cambios), aleros=_aleros(),
        losa=SimpleNamespace(longitud=longitud_losa, espesor=0.40),
        longitud_cabezal=5.0)


# --- el dato ----------------------------------------------------------------

def test_el_dato_entra_completo():
    losa = _declarada()
    assert losa == LosaArriostrante(True, LOSA["documento"], LOSA["fecha"],
                                    LOSA["metodo"])
    assert _declarada(extremos=["salida"]).extremos == ("salida",)
    clave = servicio.CLAVE_LOSA_ARRIOSTRANTE
    assert clave in servicio.CLAVES_EXTERNAS
    assert clave in servicio.CLAVES_OBJETO
    assert clave in servicio.EXTERNOS_CON_VIA_ALTERNA


@pytest.mark.parametrize("cambio", [
    {"unida_al_marco": "si"}, {"documento": " "}, {"fecha": "9/12/2026"},
    {"metodo": None}, {"extremos": []}, {"extremos": ["aguas abajo"]},
    {"extremos": ["salida", "salida"]}, {"espesor_m": 0.4},
    {"acero_transversal_mm2_m": 0}, {"acero_transversal_mm2_m": "5/8"}])
def test_el_dato_mal_declarado_no_entra(cambio):
    with pytest.raises(DatoInvalidoError):
        _declarada(**cambio)


@pytest.mark.parametrize("campo", sorted(LOSA))
def test_un_campo_que_falta_no_entra(campo):
    with pytest.raises(DatoInvalidoError):
        servicio.validar_losa_arriostrante(
            {k: v for k, v in LOSA.items() if k != campo})


def test_con_caja_de_entrada_no_hay_aleros_que_arriostrar():
    punto, caja = SimpleNamespace(id="T"), object()
    with pytest.raises(DatoInvalidoError):
        servicio._losa_de_la_obra(punto, _declarada(), caja)
    solo_salida = _declarada(extremos=["salida"])
    assert servicio._losa_de_la_obra(punto, solo_salida, caja) is solo_salida
    assert servicio._losa_de_la_obra(punto, None, caja) is None


# --- a que cabezal llega ----------------------------------------------------

def _geometria(**cambios):
    datos = dict(extremo="salida", aleros=_aleros(), longitud=5.0,
                 losa=SimpleNamespace(longitud=3.0, espesor=0.40))
    return SimpleNamespace(**dict(datos, **cambios))


def _punto(losa):
    return SimpleNamespace(id="T",
                           opciones=SimpleNamespace(losa_arriostrante=losa))


def test_solo_el_extremo_declarado_y_con_lo_que_se_une():
    def arriostre(declarada, **cambios):
        return M9.arriostre_del_cabezal(punto=_punto(declarada),
                                        geometria=_geometria(**cambios))
    assert arriostre(None) is None
    assert arriostre(_declarada(extremos=["entrada"])) is None
    assert arriostre(_declarada()).longitud_cabezal == pytest.approx(
        5.0, rel=REL_TRANSPORTE)
    for falta in ({"aleros": None}, {"losa": None}):
        with pytest.raises(DatoInvalidoError):
            arriostre(_declarada(), **falta)


def test_un_tubo_no_sujeta_los_extremos():
    tubo = SimpleNamespace(seccion=SeccionCircular(1.0))

    def con(unida):
        return M9.arriostre_del_cabezal(
            punto=_punto(_declarada(unida_al_marco=unida)),
            geometria=_geometria(), resultado=tubo)
    with pytest.raises(DatoInvalidoError):
        con(True)
    assert con(False) is not None


# --- cuanto empuje se queda en la base --------------------------------------

def test_la_parte_del_empuje_en_la_base():
    f = M9.fraccion_en_la_base
    assert f(None, MURO_ALERO, 0.0) is M9.TODA_EN_LA_BASE
    unida, suelta = _arriostre(), _arriostre(unida_al_marco=False)
    assert f(unida, MURO_CABEZAL, 0) is M9.NADA_EN_LA_BASE
    assert f(unida, MURO_ALERO, 1) is M9.NADA_EN_LA_BASE
    assert f(suelta, MURO_CABEZAL, 0) is M9.TODA_EN_LA_BASE
    assert f(suelta, MURO_ALERO, 1) == pytest.approx(
        math.sin(math.radians(45.0)), rel=REL_TRANSPORTE)


def test_la_franja_a_la_que_la_losa_no_llega_se_queda_con_su_empuje():
    # alero largo: 3.0·cos 30 = 2.598 m; corto: 2.0·cos 45 = 1.414 m
    corta = _arriostre(longitud_losa=1.5)
    assert corta.alcanza(0.5) and not corta.alcanza(0.75)
    assert M9.fraccion_en_la_base(corta, MURO_ALERO, 0.5) is M9.NADA_EN_LA_BASE
    assert M9.fraccion_en_la_base(corta, MURO_ALERO, 0.75) is M9.TODA_EN_LA_BASE


def _combo(nombre="C", marco=MARCO_LRFD, para=M9.PARA_DESLIZAMIENTO,
           condicion=CondicionAnalisis.ESTATICO, N=200.0, H=100.0,
           factores=(("EH.h", 1.5),)):
    return CombinacionDeEstabilidad(
        nombre=nombre, marco=marco, condicion=condicion, factores=factores,
        N=N, H=H, M_estabilizante=400.0, M_volcante=100.0, B=3.0, para=para)


def test_la_losa_solo_quita_horizontal():
    (c,) = M9.combinaciones_con_la_losa((_combo(),), 0.0)
    assert c.H == pytest.approx(0.0, abs=ABS_CERO)
    assert (c.N, c.excentricidad) == (_combo().N, _combo().excentricidad)
    assert M9.combinaciones_con_la_losa((_combo(),), 1.0) == (_combo(),)


# --- LA1 y LA2, a mano -------------------------------------------------------

H, H_EH, N, PHI_F = 150.0, 100.0, 400.0, 30.0
CARGAS = (SimpleNamespace(codigo="EH.h", tipo=CARGA_EH, H=H_EH),)
SUELO = {"cohesivo": False, "phi_grados": PHI_F}


def _muro(condicion, fraccion=None):
    factor = H / H_EH
    return SimpleNamespace(
        extremo="salida", condicion=condicion, fraccion_alero=fraccion,
        suelo_fundacion=SUELO, cargas=CARGAS, combinaciones=(
            _combo(condicion=condicion, N=N, H=0.0,
                   factores=(("EH.h", factor),)),
            _combo(marco=MARCO_ASD, condicion=condicion)))


def _cabezal_de_prueba(sin=()):
    condiciones = M9.CONDICIONES_DE_ESTABILIDAD
    return SimpleNamespace(
        estabilidad=tuple(_muro(c) for c in condiciones),
        estabilidad_aleros=tuple(_muro(c, f) for c in condiciones
                                 for f in FRANJAS if f not in sin))


@pytest.fixture
def filas(monkeypatch):
    from src.modulos.M9_cabezal import armado
    monkeypatch.setattr(armado, "fracciones_del_alero",
                        lambda e: (FRANJAS, ()))

    def _filas(cabezal=None, arriostre=None, **acero):
        entorno = SimpleNamespace(id_punto="T", extremo="salida",
                                  arriostre=arriostre or _arriostre())
        r = M9.filas_de_la_losa_arriostrante(
            entorno, cabezal or _cabezal_de_prueba(), **acero)
        return {v.codigo: v for v in r.verificaciones}, r.avisos
    return _filas


ACERO = dict(A_s_longitudinal_mm2=4000.0, fy_mpa=420.0)
PERP = (2.0 * math.cos(math.radians(45.0)), 3.0 * math.cos(math.radians(30.0)))
AXIAL = 2.0 * math.sin(math.radians(45.0)) + 3.0 * math.sin(math.radians(30.0))


def test_el_equilibrio_de_los_aleros_a_mano(filas):
    f, avisos = filas(**ACERO)
    fila = f["LA1-LRFD.sis.s"]
    # sismo: el opuesto, solo el empuje de tierra con factor 1 (100 kN/m)
    assert fila.valor_obtenido == pytest.approx(
        H * PERP[1] - H_EH * PERP[0], rel=REL_TRANSPORTE)
    # phi = 1 en el evento extremo; la friccion de los dos aleros (2 + 3 m)
    assert fila.valor_admisible == pytest.approx(
        N * math.tan(math.radians(PHI_F)) * 5.0, rel=REL_TRANSPORTE)
    assert fila.cumple
    # el estatico opone menos (0.90 y eta): desequilibra mas
    assert f["LA1-LRFD.est.s"].valor_obtenido > fila.valor_obtenido
    assert "flotacion" in avisos[0] and LOSA["documento"] in avisos[0]


def test_el_tirante_a_mano_y_puede_no_cumplir(filas):
    f, _ = filas(**ACERO)
    fila = f["LA2-LRFD.sis.s"]
    A = H * AXIAL + H * 5.0
    assert fila.valor_obtenido == pytest.approx(A, rel=REL_TRANSPORTE)
    assert fila.valor_admisible == pytest.approx(0.90 * 4000.0 * 420.0 / 1000,
                                                 rel=REL_TRANSPORTE)
    assert fila.cumple
    f, _ = filas(A_s_longitudinal_mm2=2000.0, fy_mpa=420.0)
    assert not f["LA2-LRFD.sis.s"].cumple


def test_sin_marco_todo_va_a_la_friccion_y_no_cumple(filas):
    f, _ = filas(arriostre=_arriostre(unida_al_marco=False))
    assert not any(c.startswith("LA2") for c in f)
    fila = f["LA1-LRFD.sis.s"]
    T = H * PERP[1] - H_EH * PERP[0]
    A = H * AXIAL + H * 5.0
    assert fila.valor_obtenido == pytest.approx(math.hypot(T, A),
                                                rel=REL_TRANSPORTE)
    assert fila.valor_admisible == pytest.approx(
        N * math.tan(math.radians(PHI_F)) * (5.0 + 5.0), rel=REL_TRANSPORTE)
    flojo = _cabezal_de_prueba()
    for e in flojo.estabilidad + flojo.estabilidad_aleros:
        e.suelo_fundacion = {"cohesivo": False, "phi_grados": 10.0}
    f, _ = filas(flojo, _arriostre(unida_al_marco=False))
    assert not f["LA1-LRFD.sis.s"].cumple


def test_el_contacto_mas_debil_manda(filas):
    cabezal = _cabezal_de_prueba()
    for e in cabezal.estabilidad + cabezal.estabilidad_aleros:
        e.suelo_fundacion = dict(SUELO, espesor_capa_m=0.6, gamma_kn_m3=18.0,
                                 estrato_inferior={"cohesivo": False,
                                                   "phi_grados": 20.0})
    f, _ = filas(cabezal, **ACERO)
    assert f["LA1-LRFD.sis.s"].valor_admisible == pytest.approx(
        N * math.tan(math.radians(20.0)) * 5.0, rel=REL_TRANSPORTE)


def test_sin_lo_que_hace_falta_no_se_calla(filas):
    with pytest.raises(DatoFaltanteError):
        filas()                        # unida al marco y sin su acero
    with pytest.raises(DatoFaltanteError):
        filas(_cabezal_de_prueba(sin=(1,)), **ACERO)


def test_la_losa_corta_se_avisa(filas):
    _, avisos = filas(arriostre=_arriostre(longitud_losa=1.5), **ACERO)
    assert any("no llega a los aleros desde el 75%" in a for a in avisos)


def test_el_acero_del_marco_es_el_de_todos_sus_miembros():
    from src.modulos import M8_estructural as M8
    informe = ind.correr_referencia(ind.CORRIDAS_DE_REFERENCIA[6])
    portico = next(p.estructural.portico for p in informe.puntos
                   if p.estructural is not None
                   and p.estructural.portico is not None)
    A_s = M8.acero_longitudinal_del_marco(portico)
    largos = M8.largos_de_los_miembros(portico.geometria)
    menor = min(f.As_adoptado for f in portico.longitudinales)
    # cada miembro lleva dos caras: no menos que el menor acero por ese largo
    assert A_s >= 2 * menor * sum(largos.values()) * 0.99
    assert M8.acero_longitudinal_del_marco(None) is None


def test_el_paso_de_la_losa_da_la_parte_de_la_base():
    p = M9.paso_de_la_losa((_combo(),), M9.NADA_EN_LA_BASE, "LRFD.est.s",
                           "cabezal")
    assert p.codigo == "LA0.LRFD.est.s"
    assert p.fundamento_id == "F9.LOSA_ARRIOSTRANTE"


# --- de punta a punta -------------------------------------------------------

def test_en_la_corrida_de_referencia():
    """A-14 de la octava: un tubo con la losa en la salida, sin marco que
    sujete los extremos."""
    informe = ind.correr_referencia(ind.CORRIDAS_DE_REFERENCIA[7])
    punto = next(p for p in informe.puntos if p.punto.id == "A-14")
    codigos = [v.codigo for v in punto.cabezal.verificaciones]
    assert [c for c in codigos if c.startswith("LA")] == [
        "LA1-LRFD.est.s", "LA1-LRFD.sis.s"]
    pasos = [p.codigo for p in punto.cabezal.pasos
             if p.fundamento_id == "F9.LOSA_ARRIOSTRANTE"]
    assert all(".s" in c for c in pasos) and len(pasos) > 2

    def H_de(extremo):
        e = next(x for x in punto.cabezal.estabilidad_aleros
                 if x.extremo == extremo and x.fraccion_alero == 0
                 and x.condicion is CondicionAnalisis.ESTATICO)
        c = e.combinaciones[0]
        cargas = {x.codigo: x.H for x in e.cargas}
        return c.H / sum(f * cargas[k] for k, f in c.factores)
    assert H_de("entrada") == pytest.approx(1.0, rel=REL_TRANSPORTE)
    assert H_de("salida") == pytest.approx(math.sin(math.radians(45.0)),
                                           rel=REL_TRANSPORTE)


# --- el metrado -------------------------------------------------------------

def _con_capa(**cambios):
    cab = _cabezal()
    capa = dict({"espesor_capa_m": 0.60, "sobreancho_capa_m": 1.0}, **cambios)
    cab.estabilidad = tuple(SimpleNamespace(extremo=e, suelo_fundacion=capa)
                            for e in ("entrada", "salida"))
    return cab


PUNTO = _punto_m12(NF_profundidad_m=1.2, cota_terreno=100.0)


def test_el_reemplazo_bajo_los_cabezales_a_mano():
    r = {x.elemento: x for x in M12.renglones_reemplazo_cabezales(
        punto=PUNTO, cabezal=_con_capa())}
    # entrada, sin aleros: (3 + 2)(1.8 + 2)·0.6
    A = 5.0 * 3.8
    assert r["reemplazo bajo el cabezal de entrada"].cantidad == \
        pytest.approx(A * 0.6, rel=REL_TRANSPORTE)
    # desplante a 99.00 y freatico a 98.80: 0.40 de los 0.60 m bajo agua
    agua = [x for x in r.values() if "entrada" in x.elemento
            and "bajo agua" in x.elemento]
    assert agua[0].cantidad == pytest.approx(A * 0.4, rel=REL_TRANSPORTE)


def test_sin_capa_no_hay_renglon():
    assert M12.renglones_geomalla(**_cotas(cabezal=_cabezal())) == ()
    assert M12.renglones_reemplazo_cabezales(punto=PUNTO,
                                             cabezal=_cabezal()) == ()


def test_el_sobreancho_de_la_capa_es_el_del_estudio_si_no_se_declara():
    cab = _con_capa()
    cab.estabilidad[0].suelo_fundacion.pop("sobreancho_capa_m")
    assert M12.capa_bajo_el_cabezal(cab, "entrada").sobreancho == \
        M12.reemplazo_bajo_el_conducto()[1]


def test_la_geomalla_cubre_el_conducto_y_los_cabezales():
    cab = _con_capa(geomallas_capa=2)
    (r,) = M12.renglones_geomalla(**_cotas(cabezal=cab))
    partes = dict(r.desglose)
    assert r.cantidad == pytest.approx(sum(partes.values()),
                                       rel=REL_TRANSPORTE)
    assert partes["bajo los cabezales"] == pytest.approx(
        2 * (M12.area_de_la_capa(cab.entrada, 1.0)
             + M12.area_de_la_capa(cab.salida, 1.0)), rel=REL_TRANSPORTE)
    assert r.unidad == "m2"
    assert M12.renglones_geomalla(**_cotas(cabezal=_con_capa())) == ()


def test_el_acero_de_la_losa_es_el_minimo_en_dos_caras_y_dos_direcciones():
    cab = _cabezal()
    assert M12.renglones_acero_losa_arriostrante(cabezal=cab, losa=None) == ()
    with declarados({"incremento_acero_por_despiece": 0.0}):
        (r,) = M12.renglones_acero_losa_arriostrante(
            cabezal=cab, losa=_declarada(extremos=["salida"]))
    assert "salida" in r.elemento and r.unidad == "kg"
    kg_m2 = r.cantidad / M12.area_losa(cab.salida)
    with declarados({"incremento_acero_por_despiece": 0.0}):
        (mas,) = M12.renglones_acero_losa_arriostrante(
            cabezal=cab, losa=_declarada(extremos=["salida"],
                                         acero_transversal_mm2_m=2000))
    assert mas.cantidad > r.cantidad
    # 4 capas de al menos 0.11 in2/ft (233 mm2/m) de acero de 7850 kg/m3
    assert kg_m2 >= 4 * 233e-6 * 7850


@pytest.mark.parametrize("cambio", [
    {"sobreancho_capa_m": -0.1}, {"sobreancho_capa_m": "0.5"},
    {"geomallas_capa": 1.5}, {"geomallas_capa": True},
    {"geomallas_capa": -1}])
def test_las_medidas_de_la_capa_se_validan(cambio):
    suelo = {"cohesivo": False, "c_kpa": 0.0, "phi_grados": 32.0,
             "gamma_kn_m3": 18.0, "documento": "EMS de PRUEBA",
             "fecha": "2026-12-09", "metodo": "PRUEBA"}
    with pytest.raises(DatoInvalidoError):
        M9.validar_suelo_fundacion_del_punto(
            dict(suelo, espesor_capa_m=0.6, **cambio))
    # sin la capa, tampoco
    with pytest.raises(DatoInvalidoError):
        M9.validar_suelo_fundacion_del_punto(dict(suelo, geomallas_capa=2))
    bien = M9.validar_suelo_fundacion_del_punto(
        dict(suelo, espesor_capa_m=0.6, sobreancho_capa_m=0.5,
             geomallas_capa=2))
    assert bien["sobreancho_capa_m"] == pytest.approx(0.5, rel=REL_TRANSPORTE)
    assert bien["geomallas_capa"] == 2
