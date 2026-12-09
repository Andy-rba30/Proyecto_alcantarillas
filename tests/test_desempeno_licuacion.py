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
ACEPTACION = {"quien": "el autor de PRUEBA", "fecha": "2026-12-08"}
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
    assert d[ML.CAMPO_ACEPTADO_POR] == ACEPTACION
    sin_aceptar = {k: v for k, v in EMS_DESEMPENO.items()
                   if k != ML.CAMPO_ACEPTADO_POR}
    d = ML.validar_licuefaccion_declarada(sin_aceptar)
    assert ML.es_desempeno(d) and not ML.desempeno_aceptado(d)


@pytest.mark.parametrize("cambio", [
    {"enfoque": "otro"},
    {"resultado": "no_licua"},                       # desempeño sin licua
    {"nivel_desempeno": ""},
    {"aceptado_por": {"quien": "x"}},                # falta la fecha
    {"aceptado_por": "el autor"},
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
    assert ESTUDIO in riesgo and "el autor de PRUEBA" in riesgo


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

    def __init__(self, carpeta_externos: Path):
        super().__init__("cierre_desempeno", "expediente",
                         "DATOS DE PRUEBA: el expediente de dos obras con "
                         "el desempeño declarado")
        self._externos = carpeta_externos / "externos.json"
        base = json.loads(CARPETA_CIERRE.joinpath("externos.json")
                          .read_text(encoding="utf-8"))
        base["globales"]["licuefaccion_ems"] = EMS_DESEMPENO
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
    assert ESTUDIO in titular and "el autor de PRUEBA" in titular


def test_la_fila_0B1_no_dice_cumple(con_desempeno):
    for p in con_desempeno.puntos:
        v = p.licuefaccion
        assert v.estado is EstadoDeVerificacion.INDICADOR
        assert "RIESGO ACEPTADO" in v.paso.veredicto.explicacion
        assert ML.CITA_DOS_CONFIGURACIONES in v.paso.citas_textuales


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
    assert ESTUDIO in rotulo and ACEPTACION["quien"] in rotulo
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


def test_v7l_no_se_emite_con_la_base_sobre_el_freatico():
    assert _v7l(0.50) is None                 # freatico en 41.60 < 42.00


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
                 ML.CITA_E050_PRESION_DE_POROS):
        assert cita in f.citas


@pytest.mark.parametrize("cita_id", [
    "AASHTO_LRFD_9.10.5.4.2#DOS_CONFIGURACIONES",
    "AASHTO_LRFD_9.C10.5.4.2#PRESION_DE_POROS",
    "E050.38.1#PRESION_DE_POROS",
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


class _Serie:
    def __init__(self, anios):
        self.registros = [type("R", (), {"anio": a})() for a in anios]
        self.anios_fen = (1983, 1998, 2017)


class _Hidrologia:
    def __init__(self, anios):
        self.estaciones = {"Bernal": _Serie(anios)}


class _Punto:
    # el metodo real del informe del punto: solo lee `procedencia_caudal`
    partes_de_la_lluvia = servicio.InformePunto.partes_de_la_lluvia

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
