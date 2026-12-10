# -*- coding: utf-8 -*-
"""
tests/test_desempeno_licuacion.py
=================================
La licuacion tratada POR DESEMPEÑO (decision del autor, 2026-12-08) y el
cierre de las condiciones que tenian dato.

Lo que fija:

  * `licuefaccion_ems` admite el enfoque «desempeno» con su nivel, su
    estudio, su riesgo residual y la aceptacion; sin `enfoque` es la forma de
    mitigacion de siempre, y los campos del desempeño no se admiten con ella;
  * con el estudio y la aceptacion declarados la fila 0B.1 NO es un
    cumplimiento ni una condicion del cierre: es un RIESGO ACEPTADO POR
    DESEMPEÑO, y el titular, la CLI, el JSON y la memoria lo nombran en su
    clase; sin la aceptacion es una condicion del cierre, con el dato que la
    levanta; las filas sismicas E1 a E3 dicen que son la configuracion NO
    licuada de AASHTO 10.5.4.2;
  * la fila V7-L (flotacion con la sobrepresion de poros del suelo lateral
    licuado): solo con la base exterior bajo el freatico medido; con el
    suelo natural licuado (ru = 1, criterio [C]) y con un relleno declarado;
    la aritmetica de Ud = ru·sigma'_v0·Bc;
  * la Tabla Nº 11 sin el regimen, solo en las filas que dan lo mismo en las
    dos columnas;
  * la socavacion con la salida a menos de medio milimetro bajo el receptor;
  * la procedencia declarada de un caudal por partes, y la fila 3.2.

DATOS DE PRUEBA: el punto A-01 del fixture del repositorio y el expediente
de dos obras de `tests/fixtures/cierre_expediente/`.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import cli
from src import criterios_adoptados as ca
from src import indice_formulas as idx
from src import servicio
from src.constantes_fisicas import GAMMA_AGUA_KN_M3
from src.modelos import (DatoFaltanteError, DatoInvalidoError,
                         EstadoDeVerificacion, Familia, Magnitud,
                         MaterialLecho, PuntoCritico, SeccionCircular,
                         TipoDeVeredicto, TipoMaterial, Verificacion)
from src.modulos import M11_reporte as M11
from src.modulos import M6_proteccion as M6
from src.modulos import MH_hidrologia as MH
from src.modulos import ML_licuefaccion as ML
from src.modulos.M2_material import catalogo
from src.normativa import fuentes as _fuentes
from src.normativa.extraccion.pdf import aparece_en_pagina
from src.normativa.registro import construir
from tests.apoyo.aproximacion import REL_TRANSPORTE
from tests.apoyo.criterios import declarados
from tests.test_cierre_expediente import CARPETA as CARPETA_CIERRE
from tests.test_t8_correcciones import corrida_base, resultado_a01  # noqa: F401

REL = 1e-9
ESTUDIO = "estudio de desempeño de PRUEBA, secciones 4 y 7"
# --- auditoria Fable 09/12 (B-1) --- la aceptacion es una lista, y la que
# cuenta es la de quien no es el autor del diseño.
DEL_AUTOR = {"quien": "el autor de PRUEBA", "rol": "autor",
             "documento": "decision de PRUEBA", "fecha": "2026-12-08"}
DEL_ASESOR = {"quien": "el asesor de PRUEBA", "rol": "asesor",
              "documento": "carta de PRUEBA", "fecha": "2026-12-09"}
ACEPTACION = [DEL_AUTOR, DEL_ASESOR]
EMS_DESEMPENO = {
    "resultado": "licua", "Mw": 8.0, "periodo_retorno_anios": 1000,
    "mitigacion": "juntas positivas y pasadores de PRUEBA",
    "documento": "EMS de PRUEBA", "fecha": "2026-12-02",
    "metodo": "presuncion de PRUEBA",
    "enfoque": "desempeno", "nivel_desempeno": "nivel 3 de PRUEBA",
    "estudio_desempeno": ESTUDIO, "riesgo_residual": "extremos reparables",
    "aceptado_por": ACEPTACION}


# ===========================================================================
# 1 · El dato
# ===========================================================================

def test_el_enfoque_por_desempeno_se_valida_con_sus_campos():
    d = ML.validar_licuefaccion_declarada(EMS_DESEMPENO)
    assert ML.es_desempeno(d) and ML.desempeno_aceptado(d)
    assert list(d[ML.CAMPO_ACEPTADO_POR]) == ACEPTACION
    sin_aceptar = {k: v for k, v in EMS_DESEMPENO.items()
                   if k != ML.CAMPO_ACEPTADO_POR}
    d = ML.validar_licuefaccion_declarada(sin_aceptar)
    assert ML.es_desempeno(d) and not ML.desempeno_aceptado(d)


@pytest.mark.parametrize("cambio", [
    {"enfoque": "otro"},
    {"resultado": "no_licua"},                       # desempeño sin licua
    {"nivel_desempeno": ""},
    {"aceptado_por": {"quien": "x"}},                # no es una lista
    {"aceptado_por": "el autor"},
    {"aceptado_por": []},
    {"aceptado_por": [{k: v for k, v in DEL_ASESOR.items()
                       if k != "documento"}]},
    {"aceptado_por": [{**DEL_ASESOR, "documento": "  "}]},
    {"aceptado_por": [{**DEL_ASESOR, "rol": "jurado"}]},
    {"aceptado_por": [{**DEL_ASESOR, "fecha": "09/12/2026"}]},
])
def test_el_desempeno_mal_declarado_es_dato_invalido(cambio):
    with pytest.raises(DatoInvalidoError):
        ML.validar_licuefaccion_declarada({**EMS_DESEMPENO, **cambio})


def test_sin_enfoque_es_mitigacion_y_no_admite_los_campos_del_desempeno():
    base = {k: v for k, v in EMS_DESEMPENO.items()
            if k not in ML.CAMPOS_DE_DESEMPENO and k != ML.CAMPO_ENFOQUE}
    d = ML.validar_licuefaccion_declarada(base)
    assert d[ML.CAMPO_ENFOQUE] == ML.ENFOQUE_MITIGACION
    assert not ML.es_desempeno(d)
    with pytest.raises(DatoInvalidoError):
        ML.validar_licuefaccion_declarada(
            {**base, "nivel_desempeno": "nivel 3"})


# ===========================================================================
# 2 · Riesgo aceptado, no cumplimiento ni condicion
# ===========================================================================

def _indicador_licua() -> Verificacion:
    return Verificacion(cumple=True, numeral=ML.NUMERAL_LICUEFACCION,
                        valor_obtenido=ML.RESULTADO_LICUA,
                        valor_admisible=None, criterio_aplicado=None,
                        codigo=ML.CODIGO_LICUEFACCION,
                        estado=EstadoDeVerificacion.INDICADOR)


def test_con_aceptacion_es_riesgo_aceptado_y_no_condicion():
    v = _indicador_licua()
    d = ML.validar_licuefaccion_declarada(EMS_DESEMPENO)
    assert ML.condicion_de_licuefaccion(v, d) is None
    riesgo = ML.riesgo_aceptado_de_licuefaccion(v, d)
    assert ESTUDIO in riesgo and "el asesor de PRUEBA" in riesgo
    assert "carta de PRUEBA" in riesgo


@pytest.mark.parametrize("rol, acepta", [("autor", False), ("asesor", True),
                                         ("entidad", True)])
def test_solo_cuenta_la_aceptacion_de_quien_no_es_el_autor(rol, acepta):
    """
    --- auditoria Fable 09/12 (B-1) --- Con solo la aceptacion del autor el
    riesgo NO esta aceptado: es una condicion del cierre que nombra lo que
    falta.
    """
    v = _indicador_licua()
    d = ML.validar_licuefaccion_declarada(
        {**EMS_DESEMPENO, "aceptado_por": [{**DEL_ASESOR, "rol": rol}]})
    assert ML.desempeno_aceptado(d) is acepta
    assert (ML.riesgo_aceptado_de_licuefaccion(v, d) is not None) is acepta
    assert (ML.condicion_de_licuefaccion(v, d) is None) is acepta
    texto, no_licuada = ML.marca_de_las_filas_sismicas(v, d)
    assert no_licuada and texto.startswith(ML.MARCA_CONFIGURACION_NO_LICUADA)
    assert ML.texto_de_las_aceptaciones(d) == (
        f"el asesor de PRUEBA ({rol}; carta de PRUEBA, 2026-12-09)")
    if not acepta:
        assert "asesor o entidad" in ML.dato_de_la_condicion(d)
        assert "falta la aceptacion" in ML.condicion_de_licuefaccion(v, d)


def test_sin_aceptacion_es_condicion_con_el_dato_de_la_aceptacion():
    v = _indicador_licua()
    d = ML.validar_licuefaccion_declarada(
        {k: x for k, x in EMS_DESEMPENO.items()
         if k != ML.CAMPO_ACEPTADO_POR})
    assert ML.riesgo_aceptado_de_licuefaccion(v, d) is None
    assert "aceptacion" in ML.condicion_de_licuefaccion(v, d)
    assert ML.CAMPO_ACEPTADO_POR in ML.dato_de_la_condicion(d)


def test_la_mitigacion_sigue_siendo_condicion():
    v = _indicador_licua()
    assert ML.condicion_de_licuefaccion(v) is not None
    assert ML.riesgo_aceptado_de_licuefaccion(v, None) is None


class _CierreDesempeno(idx.CorridaDeReferencia):
    """El expediente de dos obras con la licuacion tratada por desempeño."""

    def __init__(self, carpeta_externos: Path, ems: dict = EMS_DESEMPENO):
        super().__init__("cierre_desempeno", "expediente",
                         "DATOS DE PRUEBA: el expediente de dos obras con "
                         "el desempeño declarado")
        self._externos = carpeta_externos / "externos.json"
        base = json.loads(CARPETA_CIERRE.joinpath("externos.json")
                          .read_text(encoding="utf-8"))
        base["globales"]["licuefaccion_ems"] = ems
        self._externos.write_text(json.dumps(base, ensure_ascii=False),
                                  encoding="utf-8")

    @property
    def carpeta(self) -> Path:
        return CARPETA_CIERRE

    @property
    def externos(self) -> Path:
        return self._externos


@pytest.fixture(scope="module")
def con_desempeno(tmp_path_factory):
    return idx.correr_referencia(
        _CierreDesempeno(tmp_path_factory.mktemp("desempeno")))


@pytest.fixture(scope="module")
def solo_el_autor(tmp_path_factory):
    return idx.correr_referencia(_CierreDesempeno(
        tmp_path_factory.mktemp("solo_el_autor"),
        {**EMS_DESEMPENO, "aceptado_por": [DEL_AUTOR]}))


def test_solo_con_el_autor_es_una_condicion_del_proyecto(solo_el_autor):
    """
    --- auditoria Fable 09/12 (B-1) --- El dato es de `globales` y las dos
    obras licuan: UNA condicion, no dos, con las obras que alcanza; y ningun
    riesgo aceptado en el titular.
    """
    informe = solo_el_autor
    c, = [c for c in informe.condiciones_del_cierre()
          if c.clase == servicio.CONDICION_LICUEFACCION_SIN_ACEPTACION]
    assert c.punto is None and "2 obras: 0+200, 1+100" in c.que
    assert informe.riesgos_aceptados() == ()
    assert "riesgos aceptados" not in informe.titular_del_cierre()
    assert "1 licuefaccion por desempeño sin el riesgo residual aceptado" \
        in informe.titular_del_cierre()
    for p in informe.puntos:
        assert "CONDICIONADO" in p.licuefaccion.paso.veredicto.explicacion


def test_declarada_por_obra_es_una_condicion_por_obra(solo_el_autor):
    """El mismo dato declarado en el punto deja su condicion en el punto."""
    from dataclasses import replace
    p = solo_el_autor.puntos[0]
    del_punto = replace(p, licuefaccion_del_proyecto=False)
    clase = servicio.CONDICION_LICUEFACCION_SIN_ACEPTACION
    assert [c for c in del_punto.condiciones_del_cierre() if c.clase == clase]
    assert not [c for c in p.condiciones_del_cierre() if c.clase == clase]


def test_la_marca_llega_a_los_aleros_al_json_y_a_la_cli(con_desempeno):
    """--- auditoria Fable 09/12 (M-7) ---"""
    con_aleros = 0
    for p in con_desempeno.puntos:
        bloque = "\n".join(cli._lineas_verificaciones(p))
        sismicas = 0
        for fase, v in p.verificaciones():
            codigo = v.codigo or ""
            if codigo[:2] not in ("E1", "E2", "E3"):
                continue
            fila = cli._verificacion_json(fase, v)
            sismica = ".sis." in codigo
            con_aleros += sismica and codigo.endswith(".alero")
            sismicas += sismica
            assert (fila.get("configuracion")
                    == ML.MARCA_CONFIGURACION_NO_LICUADA) is sismica, codigo
            assert ("suelo_de_fundacion" in fila) is (codigo[:2] != "E2") \
                or codigo[:2] == "E2"
        assert sismicas == bloque.count(
            f"{ML.MARCA_CONFIGURACION_NO_LICUADA} (AASHTO")
        assert "Suelo de fundacion de E1, E3" in bloque \
            or "Suelo de fundacion de" in bloque
    assert con_aleros > 0


def test_la_fila_0B1_publica_su_veredicto_junto_a_cumple(con_desempeno):
    for p in con_desempeno.puntos:
        js = cli._licuefaccion_json(p.licuefaccion)
        assert js["cumple"] is True and js["veredicto"] == "indicador"


def test_el_titular_nombra_los_riesgos_aceptados_en_su_clase(con_desempeno):
    informe = con_desempeno
    assert informe.cerrado is True
    assert not any(c.clase in (servicio.CONDICION_LICUEFACCION,
                               servicio.CONDICION_LICUEFACCION_SIN_ACEPTACION)
                   for c in informe.condiciones_del_cierre())
    riesgos = informe.riesgos_aceptados()
    assert [r.punto for r in riesgos] == ["0+200", "1+100"]
    assert informe.resumen().riesgos_aceptados == 2
    titular = informe.titular_del_cierre()
    assert "2 riesgos aceptados por desempeño, evaluados fuera de la app" \
        in titular
    assert ESTUDIO in titular and "el asesor de PRUEBA" in titular


def test_la_fila_0B1_no_dice_cumple(con_desempeno):
    for p in con_desempeno.puntos:
        v = p.licuefaccion
        assert v.estado is EstadoDeVerificacion.INDICADOR
        assert "RIESGO ACEPTADO" in v.paso.veredicto.explicacion
        assert ML.CITA_DOS_CONFIGURACIONES in v.paso.citas_textuales
        # --- auditoria Fable 09/12 (M-6) --- lo que la E.050 dice.
        assert {ML.CITA_E050_CIMENTAR, ML.CITA_E050_MUROS} <= set(
            v.paso.citas_textuales)
        assert "38.6.1" in v.paso.nota_del_proyecto
        assert "EMS declara" not in v.paso.veredicto.explicacion


def test_las_filas_sismicas_son_la_configuracion_no_licuada(con_desempeno):
    con_cabezal = [p for p in con_desempeno.puntos
                   if p.cabezal is not None and p.cabezal.estabilidad]
    assert con_cabezal
    for p in con_cabezal:
        for e in p.cabezal.estabilidad:
            for v in e.verificaciones:
                texto = v.paso.veredicto.explicacion
                assert "CONDICIONADO" not in texto
                sismica = e.condicion.value == "sismico"
                assert ("configuracion NO licuada" in texto) is sismica
    # el rotulo es el de ML, con el estudio y quien acepta el riesgo
    rotulo = ML.texto_configuracion_no_licuada(
        ML.validar_licuefaccion_declarada(EMS_DESEMPENO))
    assert ESTUDIO in rotulo and DEL_ASESOR["quien"] in rotulo
    assert any(rotulo in v.paso.veredicto.explicacion
               for p in con_cabezal for e in p.cabezal.estabilidad
               if e.condicion.value == "sismico" for v in e.verificaciones)


def test_la_cli_el_json_y_la_memoria_lo_dicen(con_desempeno):
    informe = con_desempeno
    lineas = cli._lineas_riesgos_aceptados(informe)
    assert any("RIESGOS ACEPTADOS POR DESEMPEÑO" in x for x in lineas)
    titular = f"Expediente cerrado      : {informe.titular_del_cierre()}"
    assert titular in cli._lineas_resumen(informe)
    riesgos = cli.informe_json(informe)["expediente"]["riesgos_aceptados"]
    assert [r["punto"] for r in riesgos] == ["0+200", "1+100"]
    assert all(r["estudio"] == ESTUDIO for r in riesgos)
    from src.modulos.M11_reporte.memoria import bloque_riesgos_aceptados
    bloque = bloque_riesgos_aceptados(informe)
    assert "evaluados fuera de la app" in bloque and ESTUDIO in bloque


# ===========================================================================
# 3 · V7-L
# ===========================================================================

def _punto(**cambios) -> PuntoCritico:
    """A-01 del fixture: fondo EXTERIOR del tubo de 0.90 en 42.00, clave en
    43.10, 0.95 m de relleno hasta la subrasante (44.05). DATOS DE PRUEBA."""
    base = dict(
        id="A-01", progresiva_km=0.380, progresiva_display="0+380",
        familia=Familia.A, Q_m3s=1.1673, area_ha=850.0, S_cauce=0.006,
        cota_terreno=42.10, cota_rasante=44.20, cota_subrasante=44.05,
        cbr_subrasante=8.5, esviaje_grados=15.0, ancho_plataforma=9.60,
        cota_fondo_receptor=41.30, Q_receptor_m3s=None, cota_TW=None,
        sucs_fundacion="SM", NF_profundidad_m=None)
    base.update(cambios)
    return PuntoCritico(**base)


GAMMA_SAT = 20.0
SUELO_DENSO = {"descripcion": "relleno granular de PRUEBA", "ru": 0.0,
               "documento": "estudio de PRUEBA", "fecha": "2026-12-08",
               "metodo": "adopcion de PRUEBA"}


def _v7l(nf, suelo=None):
    with declarados({"peso_especifico_saturado_relleno_kn_m3": GAMMA_SAT}):
        return ML.flotacion_con_suelo_lateral_licuado(
            punto=_punto(NF_profundidad_m=nf),
            material=catalogo(TipoMaterial.CONCRETO_REFORZADO),
            seccion=SeccionCircular(D=0.90),
            suelo_lateral=(None if suelo is None
                           else ML.validar_suelo_lateral(suelo)))


def _mag(v, nombre):
    return next(m for m in v.paso.sustitucion if m.simbolo == nombre).valor


def test_v7l_no_aplica_con_la_base_sobre_el_freatico():
    """--- auditoria Fable 09/12 (m-6) --- la fila sale, con los metros."""
    v = _v7l(0.50)                            # freatico en 41.60 < 42.00
    assert v.estado is EstadoDeVerificacion.NO_APLICA
    assert "0.40 m sobre el nivel freatico medido" in v.motivo_no_aplica
    assert "estacional" in v.motivo_no_aplica


def test_v7l_dice_que_no_se_combina_con_la_crecida():
    """--- auditoria Fable 09/12 (B-1) ---"""
    v = _v7l(0.05, SUELO_DENSO)
    assert {ML.CITA_EVENTOS_SEPARADOS, ML.CITA_FREATICO_SISMICO} <= set(
        v.paso.citas_textuales)
    assert "NO SE COMBINA CON LA CRECIDA" in v.paso.nota_del_proyecto


def test_el_ru_adoptado_se_dice_y_es_condicion():
    """
    --- auditoria Fable 09/12 (m-5) --- Con ru = 0 adoptado la fila cumple y
    el ru limite, a mano, es (estabilizante/gamma_WA - U)/(sigma'_v0·Bc).
    """
    v = _v7l(0.05, SUELO_DENSO)
    lateral = ML.validar_suelo_lateral(SUELO_DENSO)
    assert lateral[ML.CAMPO_ORIGEN_RU] == ML.ORIGEN_RU_ADOPTADO
    limite = ((v.valor_obtenido / _mag(v, "gamma_WA") - _mag(v, "U"))
              / (_mag(v, "sigma'_v0") * _mag(v, "Bc")))
    assert 0 < limite < 1
    assert _mag(v, "ru_limite") == pytest.approx(limite, rel=REL)
    que, dato = ML.condicion_del_ru_adoptado(v, lateral)
    assert f"ru > {limite:.2f}" in que and f"ru <= {limite:.2f}" in dato
    assert "ru = 0.00, cumple" in v.paso.nota_del_proyecto
    assert "ru = 1.00, NO cumple" in v.paso.nota_del_proyecto
    # de un ensayo no es condicion, ni lo es el suelo natural licuado entero
    ensayado = ML.validar_suelo_lateral({**SUELO_DENSO,
                                         "origen_ru": "ensayo"})
    assert ML.condicion_del_ru_adoptado(v, ensayado) is None
    assert ML.condicion_del_ru_adoptado(v, None) is None
    with pytest.raises(DatoInvalidoError):
        ML.validar_suelo_lateral({**SUELO_DENSO, "origen_ru": "x"})


DRENADO = {"descripcion": "manto de grava de PRUEBA en geotextil",
           "drenaje": {"k_dren_m_s": 1e-2, "k_natural_m_s": 1e-4,
                       "gamma_sat_natural_kn_m3": 17.6, "semiancho_m": 1.0,
                       "recorrido_m": 2.0, "espesor_m": 0.4},
           "documento": "estudio de PRUEBA", "fecha": "2026-12-09",
           "metodo": "Darcy de PRUEBA"}


def _con_k(k_natural):
    return {**DRENADO, "drenaje": {**DRENADO["drenaje"],
                                   "k_natural_m_s": k_natural}}


def test_v7l_con_el_manto_drenante_a_mano():
    """
    --- cierre de E4/E5 (D1) --- El natural licua entero y el ru sale del
    drenaje: dh = k_n·i_c·b·L/(k_d·e), ru = gamma_w·dh/sigma'_v0.
    """
    v = _v7l(0.05, DRENADO)
    i_c = (17.6 - ML.GAMMA_AGUA_KN_M3) / ML.GAMMA_AGUA_KN_M3
    dh = 1e-4 * i_c * 1.0 * 2.0 / (1e-2 * 0.4)
    assert _mag(v, "dh") == pytest.approx(dh, rel=REL)
    drenaje = ML.validar_suelo_lateral(DRENADO)["drenaje"]
    assert ML.carga_en_el_dren_m(drenaje) == pytest.approx(dh, rel=REL)
    # un esfuerzo efectivo menor que la carga del dren: licuado entero
    assert ML.ru_con_drenaje(
        drenaje, 0.5 * ML.GAMMA_AGUA_KN_M3 * dh) == pytest.approx(1.0, rel=REL)
    assert _mag(v, "ru") == pytest.approx(
        ML.GAMMA_AGUA_KN_M3 * dh / _mag(v, "sigma'_v0"), rel=REL)
    assert v.cumple and ML.CITA_DRENAJE in v.paso.citas_textuales


def test_v7l_con_un_manto_que_no_drena_no_cumple():
    v = _v7l(0.05, _con_k(1e-1))
    assert _mag(v, "ru") == pytest.approx(1.0, rel=REL)
    assert not v.cumple
    assert ML.condicion_del_ru_adoptado(
        v, ML.validar_suelo_lateral(_con_k(1e-1))) is None


def test_el_manto_drenante_con_poco_margen_sigue_siendo_condicion():
    holgado = ML.validar_suelo_lateral(DRENADO)
    v = _v7l(0.05, DRENADO)
    margen = _mag(v, "margen_k")
    # en el margen exacto la fila cambia de veredicto
    assert _v7l(0.05, _con_k(1e-4 * margen * 0.99)).cumple
    assert not _v7l(0.05, _con_k(1e-4 * margen * 1.01)).cumple
    k = 1e-4 * margen / ML.MARGEN_DE_PERMEABILIDAD
    sobra, falta = _con_k(k * 0.9), _con_k(k * 1.1)
    assert ML.condicion_del_ru_adoptado(
        _v7l(0.05, sobra), ML.validar_suelo_lateral(sobra)) is None
    que, dato = ML.condicion_del_ru_adoptado(
        _v7l(0.05, falta), ML.validar_suelo_lateral(falta))
    assert "permeabilidad" in que and "permeabilidad" in dato
    assert holgado[ML.CAMPO_ORIGEN_RU] == ML.ORIGEN_RU_DRENAJE


@pytest.mark.parametrize("cambio", [
    {"ru": 0.0}, {"origen_ru": "ensayo"}, {"drenaje": {}},
    {"drenaje": {**DRENADO["drenaje"], "espesor_m": 0.0}},
    {"drenaje": {**DRENADO["drenaje"], "gamma_sat_natural_kn_m3": 9.0}}])
def test_el_manto_drenante_mal_declarado_no_entra(cambio):
    with pytest.raises(DatoInvalidoError):
        ML.validar_suelo_lateral({**DRENADO, **cambio})


def test_v7l_sin_nf_es_dato_faltante():
    with pytest.raises(DatoFaltanteError):
        _v7l(None)


def test_v7l_con_el_suelo_natural_licuado_flota():
    v = _v7l(0.05)                            # freatico en 42.05
    assert v.codigo == ML.CODIGO_FLOTACION_LICUADA
    assert v.criterio_aplicado == ML.CRITERIO_RU_LICUADO
    assert _mag(v, "ru") == pytest.approx(ca.valor(ML.CRITERIO_RU_LICUADO),
                                       rel=REL_TRANSPORTE)
    assert ca.valor(ML.CRITERIO_RU_LICUADO) == pytest.approx(
        1.0, rel=REL_TRANSPORTE)
    assert v.cumple is False
    assert v.paso.veredicto.tipo is TipoDeVeredicto.NO_CUMPLE
    assert "deja de cumplir con ru >" in v.paso.veredicto.explicacion


def test_v7l_la_aritmetica_de_la_sobrepresion():
    v = _v7l(0.05)
    gamma_h = ca.valor("peso_especifico_relleno_kn_m3")
    columna = 1.10 + 0.95                     # canto exterior + relleno
    h_w = 42.05 - 42.00
    sigma = gamma_h * (columna - h_w) + (GAMMA_SAT - GAMMA_AGUA_KN_M3) * h_w
    assert _mag(v, "sigma'_v0") == pytest.approx(sigma, rel=REL)
    assert _mag(v, "Ud") == pytest.approx(1.0 * sigma * 1.10, rel=REL)
    g_wa = _mag(v, "gamma_WA")
    assert v.valor_admisible == pytest.approx(
        g_wa * (_mag(v, "U") + _mag(v, "Ud")), rel=REL)


def test_v7l_con_el_relleno_declarado_no_flota():
    v = _v7l(0.05, SUELO_DENSO)
    assert v.cumple is True and v.criterio_aplicado is None
    assert "relleno granular de PRUEBA" in next(
        m for m in v.paso.sustitucion if m.simbolo == "ru").procedencia


@pytest.mark.parametrize("ru", [-0.1, 1.5, True, "0"])
def test_el_ru_del_suelo_lateral_esta_acotado(ru):
    with pytest.raises(DatoInvalidoError):
        ML.validar_suelo_lateral({**SUELO_DENSO, "ru": ru})


def test_el_fundamento_y_las_citas_de_v7l():
    reg = construir()
    f = reg.fundamento("F0.FLOTACION_LICUADA")
    for cita in (ML.CITA_FLOTACION, ML.CITA_PRESION_DE_POROS,
                 ML.CITA_E050_PRESION_DE_POROS, ML.CITA_EVENTOS_SEPARADOS,
                 ML.CITA_FREATICO_SISMICO):
        assert cita in f.citas


@pytest.mark.pdf
@pytest.mark.parametrize("cita_id", [
    "AASHTO_LRFD_9.10.5.4.2#DOS_CONFIGURACIONES",
    "AASHTO_LRFD_9.C10.5.4.2#PRESION_DE_POROS",
    "E050.38.1#PRESION_DE_POROS",
    # --- auditoria Fable 09/12 ---
    "E050.38.6.1",
    "E050.6.2.1g",
    "AASHTO_LRFD_9.C3.4.1#EVENTOS_SEPARADOS",
    "AASHTO_LRFD_9.C11.5.6#FREATICO_SISMICO",
])
def test_las_citas_nuevas_estan_en_su_pagina(cita_id):
    reg = construir()
    cita = reg.cita(cita_id)
    fuente = reg.fuente(cita.fuente_id)
    t = cita.texto_literal
    assert aparece_en_pagina(_fuentes.ruta_pdf(fuente), t.pagina_pdf, t.texto)


def test_el_ru_licuado_es_C_y_no_se_barre():
    c = ca.CRITERIOS[ML.CRITERIO_RU_LICUADO]
    assert c.etiqueta == "C"
    assert c.valor == pytest.approx(1.0, rel=REL_TRANSPORTE)
    from tests.apoyo.sensibilidad import NO_BARRIBLES
    assert ML.CRITERIO_RU_LICUADO in NO_BARRIBLES


# ===========================================================================
# 4 · La Tabla Nº 11 sin regimen, donde la fila no lo distingue
# ===========================================================================

def _V(valor):
    return Magnitud("V_salida", valor, "m/s", "dato del test")


def test_sin_regimen_se_compara_si_la_fila_da_lo_mismo():
    assert M6.regimen_indiferente("arcilla_arenosa_no_coloidal")
    v = M6.velocidad_admisible_del_cauce(
        V=_V(0.5), tipo_terreno="arcilla_arenosa_no_coloidal",
        regimen_flujo=None)
    assert v.V_admisible == pytest.approx(0.75, rel=REL_TRANSPORTE)
    assert v.regimen_flujo is None
    assert "las dos columnas" in v.paso.veredicto.explicacion
    assert M6._faltan_para_el_contraste(
        M6.DONDE_SALIDA, "arcilla_arenosa_no_coloidal", None) == ()


def test_sin_regimen_no_se_compara_si_la_fila_lo_distingue():
    assert not M6.regimen_indiferente("grava_fina")
    with pytest.raises(DatoFaltanteError):
        M6.velocidad_admisible_del_cauce(
            V=_V(0.5), tipo_terreno="grava_fina", regimen_flujo=None)
    assert M6.DATO_REGIMEN_FLUJO in M6._faltan_para_el_contraste(
        M6.DONDE_SALIDA, "grava_fina", None)
    # sin terreno no se sabe si el regimen hace falta: faltan los dos
    assert len(M6._faltan_para_el_contraste(M6.DONDE_SALIDA, None,
                                            None)) == 2


# ===========================================================================
# 5 · La salida a ras del receptor
# ===========================================================================

def test_una_caida_negativa_de_micras_es_a_ras_del_lecho(resultado_a01):
    material = MaterialLecho(tipo="no_cohesivo", D84_m=0.02, D16_m=0.002)
    s = M6.socavacion_salida(resultado=resultado_a01,
                             seccion=SeccionCircular(0.9),
                             altura_caida_m=-4e-6, material=material)
    assert s.profundidad_para_desplante is not None
    assert any("a ras del lecho" in a for a in s.avisos)
    lejos = M6.socavacion_salida(resultado=resultado_a01,
                                 seccion=SeccionCircular(0.9),
                                 altura_caida_m=-0.01, material=material)
    assert lejos.profundidad_para_desplante is None
    assert "POR DEBAJO" in lejos.motivo_no_estimada


# ===========================================================================
# 6 · La procedencia de un caudal declarado
# ===========================================================================

PROCEDENCIA = {
    "componentes": [
        {"que": "canal de PRUEBA", "caudal_m3s": 0.15,
         "depende_de_la_lluvia": False, "fuente": "cuadro de PRUEBA"},
        {"que": "cuenca de PRUEBA", "caudal_m3s": 0.826,
         "depende_de_la_lluvia": True, "fuente": "calculo de PRUEBA",
         "estacion": "Bernal", "anios": [1964, 2023]}],
    "documento": "LEEME de PRUEBA", "fecha": "2026-12-08"}


def test_la_procedencia_suma_el_caudal_del_punto():
    p = MH.validar_procedencia_caudal(PROCEDENCIA)
    aviso = MH.exigir_procedencia_coherente(p, 0.976, "C1-L2")
    assert "calculado con la lluvia FUERA del programa" in aviso
    assert "Bernal 1964-2023" in aviso
    assert len(_Punto("C1-L2", Familia.C, p).partes_de_la_lluvia()) == 1
    assert _Punto("C7-L2", Familia.C).partes_de_la_lluvia() == ()
    with pytest.raises(DatoInvalidoError):
        MH.exigir_procedencia_coherente(p, 0.900, "C1-L2")


@pytest.mark.parametrize("parte", [
    {"que": "x", "caudal_m3s": 0.1, "depende_de_la_lluvia": True, "fuente": "y"},
    {"que": "x", "caudal_m3s": 0.1, "depende_de_la_lluvia": False, "fuente": "y",
     "estacion": "Bernal", "anios": [1964, 2023]},
    {"que": "x", "caudal_m3s": -0.1, "depende_de_la_lluvia": False, "fuente": "y"},
    {"que": "x", "caudal_m3s": 0.1, "depende_de_la_lluvia": True, "fuente": "y",
     "estacion": "Bernal", "anios": [2023, 1964]},
])
def test_una_parte_mal_declarada_es_dato_invalido(parte):
    with pytest.raises(DatoInvalidoError):
        MH.validar_procedencia_caudal({**PROCEDENCIA, "componentes": [parte]})


CONFIRMACION = {"entidad": "Junta de Usuarios de PRUEBA",
                "documento": "oficio de PRUEBA", "fecha": "2026-12-09"}


@pytest.mark.parametrize("mala", [
    "oficio", {"entidad": "x"}, {**CONFIRMACION, "documento": ""},
    {**CONFIRMACION, "fecha": "diciembre"}])
def test_la_confirmacion_del_operador_se_valida(mala):
    """--- auditoria Fable 09/12 (M-5) ---"""
    with pytest.raises(DatoInvalidoError):
        MH.validar_procedencia_caudal(
            {**PROCEDENCIA, "confirmacion_operador": mala})


def test_la_fila_3_1_pide_la_confirmacion_del_operador():
    """
    --- auditoria Fable 09/12 (M-5) --- Con la Familia C dimensionada y el
    caudal medido en campo, la fila 3.1 (ANA / Junta, criticidad maxima)
    sigue abierta hasta que cada obra traiga la confirmacion del operador; y
    sin obras de la Familia C se resuelve como antes.
    """
    from src.modelos import ViaDelTW
    from src.modulos.M11_reporte.tableros import (ESTADO_FILA_ABIERTA,
                                                  ESTADO_FILA_RESUELTA,
                                                  _tw_y_familia_c)

    def obra(id_, familia, procedencia=None):
        p = _Punto(id_, familia, procedencia)
        p.dimensionado = True
        p.tw_sec13 = type("TW", (), {"via": ViaDelTW.COTA_TW,
                                     "origen_seccion": None})()
        return p

    def fila(*obras):
        informe = type("I", (), {"puntos": list(obras)})()
        return _tw_y_familia_c(informe, ("3.1",))

    sin = MH.validar_procedencia_caudal(PROCEDENCIA)
    con = MH.validar_procedencia_caudal(
        {**PROCEDENCIA, "confirmacion_operador": CONFIRMACION})
    assert not MH.confirmada_por_el_operador(None)
    assert not MH.confirmada_por_el_operador(sin)
    assert MH.confirmada_por_el_operador(con)

    estado, texto = fila(obra("A-1", Familia.A), obra("C-1", Familia.C, con),
                         obra("C-2", Familia.C, sin), obra("C-3", Familia.C))
    assert estado == ESTADO_FILA_ABIERTA
    assert "2 de las 3 obras" in texto and "C-2, C-3" in texto
    assert "sin procedencia declarada: C-3" in texto
    estado, texto = fila(obra("A-1", Familia.A), obra("C-1", Familia.C, con))
    assert estado == ESTADO_FILA_RESUELTA and "confirmado" in texto
    estado, _texto = fila(obra("A-1", Familia.A))
    assert estado == ESTADO_FILA_RESUELTA


class _Serie:
    def __init__(self, anios):
        self.registros = [type("R", (), {"anio": a})() for a in anios]
        self.anios_fen = (1983, 1998, 2017)


class _Hidrologia:
    def __init__(self, anios):
        self.estaciones = {"Bernal": _Serie(anios)}


class _Punto:
    # los metodos reales del informe del punto: solo leen
    # `procedencia_caudal`
    partes_de_la_lluvia = servicio.InformePunto.partes_de_la_lluvia
    caudal_confirmado_por_el_operador = (
        servicio.InformePunto.caudal_confirmado_por_el_operador)

    def __init__(self, id_, familia, procedencia=None):
        self.punto = type("P", (), {"id": id_, "familia": familia})()
        self.procedencia_caudal = procedencia
        self.caudal = None


def test_la_fila_3_2_dice_la_parte_de_la_lluvia_de_un_canal():
    from src.modulos.M11_reporte.tableros import (ESTADO_FILA_ABIERTA,
                                                  _serie_con_los_anios_fen)
    proc = MH.validar_procedencia_caudal(PROCEDENCIA)
    informe = type("I", (), {})()
    informe.puntos = [_Punto("C1-L2", Familia.C, proc),
                      _Punto("C7-L2", Familia.C)]
    informe.hidrologia = _Hidrologia(range(1964, 2024))
    celdas = ("3.2", "¿La serie SENAMHI contiene 1983, 1998 y 2017?")
    estado, texto = _serie_con_los_anios_fen(informe, celdas)
    assert "C7-L2: Q declarado, no depende de la serie" in texto
    assert "C1-L2: Q declarado; 0.826 m3/s" in texto
    assert "la misma serie de la corrida" in texto
    assert "C1-L2: Q declarado, no depende" not in texto
    # con otra serie la fila no contesta por esa parte
    informe.hidrologia = _Hidrologia(range(1964, 2016))
    estado, texto = _serie_con_los_anios_fen(informe, celdas)
    assert estado == ESTADO_FILA_ABIERTA
    assert "NO es la serie de la corrida" in texto
