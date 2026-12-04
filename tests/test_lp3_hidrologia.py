"""
tests/test_lp3_hidrologia.py
============================
La Log Pearson tipo III en la Fase 1-bis (2026-12-03, ficha T1-01).

El Manual de Hidrologia (num. 3.7.1.6) imprime su densidad y no como se
estiman sus parametros; el estimador sale de Chow, Maidment y Mays,
«Hidrologia aplicada» [C] (`fuentes.CHOW_HA`): logaritmos en base 10, su
media, su desviacion n − 1 (ec. 11.3.4) y su coeficiente de asimetria Cs (ec.
11.3.7), y y_T = ȳ + K_T·s_y (ec. 12.3.4) con el factor de frecuencia K_T de
la Pearson tipo III (Tabla 12.3.1; Kite, ec. 12.3.10).

Lo que se fija aqui:

* el K_T exacto contra la Tabla 12.3.1 transcrita, celda por celda, con las
  tres celdas que no son el cuantil exacto dichas una por una;
* el Ejemplo 12.3.3 de Chow (asimetria negativa, Cs = −0.0696);
* la serie de Bernal 1964-2015 × 1.13 contra el informe de precipitaciones de
  la tesis (Hydrognomon 4, modulo Pythia: 75.9 / 93.8 / 142.3 mm para Tr 25
  / 35 / 71 y D = 0.0646), y POR QUE difieren en la tercera cifra: el
  archivo .hts que leyo Hydrognomon trae la serie × 1.13 REDONDEADA a dos
  decimales; con esa misma serie redondeada se reproduce a 1e-5;
* que 'mejor_ajuste_ks' elige ahora la Log Pearson III en Bernal;
* que el aviso de 1983 sigue, con la Log Pearson III, y explica el resultado;
* la asimetria negativa, el año de 0 mm y |Cs| fuera de la tabla.
"""

from __future__ import annotations

import math
from pathlib import Path

import pytest

from src import modelos
from src.constantes_normativas import (CHOW_TABLA_12_3_1_KT,
                                       CHOW_TABLA_12_3_1_PERIODOS,
                                       DISTRIBUCIONES_EVALUABLES,
                                       LP3_ASIMETRIA_MAX_TABULADA)
from src.modulos import MH_hidrologia as MH
from tests.apoyo.criterios import declarados

RAIZ = Path(__file__).resolve().parent.parent
FIXTURES = RAIZ / "tests" / "fixtures" / "hidrologia"
# Copia sin editar de `ENTRADAS/5 Lluvia/estacion_bernal.csv` de la tesis
# (sha1 845771992b0a...): Pmax 24 h de Bernal 1964-2015, completada, SIN el
# factor 1.13.
ESTACION_BERNAL = FIXTURES / "estacion_bernal_1964_2015.csv"
FEN = "homogeneidad_serie_fen"
DISTRIBUCION = "distribucion_precipitacion_maxima"
FACTOR = "factor_intervalo_fijo_p24"
LP3 = "log_pearson_3"

# --- Tolerancias nombradas -------------------------------------------------
# La tabla imprime tres decimales: una celda que es el cuantil exacto difiere
# de el a lo sumo en media unidad del ultimo decimal, mas el ruido de la
# impresion de 1981. 0.0006 la separa de un error de lectura (0.001 o mas).
ABS_CELDA_TABLA = 0.0006
# Un valor del informe se imprime con una decimal: media decima.
ABS_UNA_DECIMAL_MM = 0.05
# Hydrognomon contra el programa sobre la MISMA serie (la del .hts): mismas
# formulas, otro codigo. Cinco cifras.
REL_MISMA_SERIE = 1e-5
# Lo que el redondeo del .hts mueve la lluvia de diseño (medido: 0.005 mm en
# 142.27) y el D (0.00014).
ABS_REDONDEO_HTS_MM = 0.01
ABS_REDONDEO_HTS_D = 0.0002
# El ejemplo de Chow interpola K_T en la tabla con tres decimales: 0.2 %.
REL_EJEMPLO_CHOW = 2e-3
REL = 1e-9
# Un valor transcrito con cuatro decimales (el D de la prueba K-S, Cs y Sy
# de la memoria): una unidad del cuarto decimal.
ABS_CUATRO_DECIMALES = 1e-4
# El D contra Hydrognomon sobre la misma serie: sus cuatro cifras impresas.
REL_D_HYDROGNOMON = 1e-3
# La razon P24(100)/P24(35): media unidad del tercer decimal (1.649 es como
# la declararon los datos externos).
ABS_RAZON = 5e-4
# La serie de asimetria negativa: Cs con dos decimales y la lluvia y su cota
# superior en mm con dos decimales.
ABS_DOS_DECIMALES = 5e-3
ABS_CENTESIMA_MM = 0.01
# Un caudal transcrito con tres decimales (m3/s).
ABS_Q_TRES_DECIMALES = 5e-4
# Una probabilidad que tiene que ser exactamente 0 o 1 salvo el redondeo de
# la coma flotante.
ABS_PROBABILIDAD = 1e-12

# --- Valores de control -----------------------------------------------------
# Hydrognomon 4 (Pythia), «3 Hydrognomon/Periodo 25|35|71 años.csv» y «Test
# Kolmogorov-Smirnov.csv» del informe de precipitaciones de la tesis: Log
# Pearson III sobre `Bernal_Pmax24h_completada_x113.hts`.
HYDROGNOMON_LP3_MM = {25: 75.9444, 35: 93.8177, 71: 142.270}
HYDROGNOMON_LP3_D = 0.06462
# Los del texto del informe (sección 1 y tabla de la sección 7).
INFORME_LP3_MM = {25: 75.9, 35: 93.8, 71: 142.3}
INFORME_LP3_D = 0.0646

# Las tres celdas de la Tabla 12.3.1 que no son el cuantil exacto (la nota de
# la cita CHOW_HA.T12.3.1#NEGATIVA): (Cs, T) -> (impreso, exacto).
CELDAS_QUE_NO_SON_EL_EXACTO = {
    (-1.9, 25): (0.996, 0.9967),     # redondeo
    (-2.9, 25): (0.683, 0.6884),     # errata de la impresion
    (-3.0, 10): (0.666, 0.6602),     # errata de la impresion
}

# Una serie con asimetria NEGATIVA de los logaritmos (Cs = −1.36) que pasa la
# prueba de Kolmogorov-Smirnov con la Log Pearson III (D = 0.041).
SERIE_ASIMETRIA_NEGATIVA = (120, 115, 110, 112, 108, 105, 100, 95, 90, 80,
                            70, 118, 117, 114, 111, 109, 106, 103, 98, 92,
                            119, 113, 107, 102, 85)
# --- Revision Fable de la LP3 (A1) --- Una serie con asimetria negativa
# (Cs = −1.909) cuya Log Pearson III queda acotada en 97.54 mm, por DEBAJO de
# los 98 mm que la serie registro. Con D = 0.055 la regla la habria elegido.
SERIE_COTA_BAJO_EL_MAXIMO = (92, 59, 98, 56, 68, 95, 95, 67, 76, 78, 85, 69,
                             78, 88, 80, 87, 92, 68, 93, 37, 82, 83, 90, 90,
                             78)


@pytest.fixture()
def bernal():
    return MH.cargar_estacion(ESTACION_BERNAL)["Bernal"]


def _serie(valores, *, nombre="LP3-PRUEBA"):
    return modelos.SerieDeEstacion(
        estacion=nombre, origen="prueba LP3",
        registros=tuple(modelos.RegistroDeLluvia(anio=2000 + i,
                                                 p24_mm=float(v), fen=False)
                        for i, v in enumerate(valores)))


# ===========================================================================
# 1. El factor de frecuencia contra la Tabla 12.3.1
# ===========================================================================

def test_la_tabla_transcrita_tiene_las_61_filas_y_los_7_periodos():
    assert CHOW_TABLA_12_3_1_PERIODOS == (2, 5, 10, 25, 50, 100, 200)
    assert len(CHOW_TABLA_12_3_1_KT) == 61
    assert all(len(fila) == len(CHOW_TABLA_12_3_1_PERIODOS)
               for _, fila in CHOW_TABLA_12_3_1_KT)
    assert LP3_ASIMETRIA_MAX_TABULADA == pytest.approx(3.0, rel=REL)


def test_el_K_T_exacto_reproduce_la_tabla_12_3_1_celda_por_celda():
    """
    424 de las 427 celdas son el cuantil exacto de la Pearson tipo III a
    0.0006. Las tres restantes se dicen una por una, con el valor que
    imprimen y el exacto: si una lectura de la tabla estuviera mal, caeria
    aqui y no se confundiria con ellas.
    """
    apartadas = {}
    for Cs, fila in CHOW_TABLA_12_3_1_KT:
        for T, impreso in zip(CHOW_TABLA_12_3_1_PERIODOS, fila):
            exacto = MH.factor_frecuencia_pearson3(Cs=Cs, TR=T)
            if abs(exacto - impreso) > ABS_CELDA_TABLA:
                apartadas[(round(Cs, 1), T)] = (impreso, exacto)
    assert set(apartadas) == set(CELDAS_QUE_NO_SON_EL_EXACTO)
    for celda, (impreso, exacto) in apartadas.items():
        esperado_impreso, esperado_exacto = CELDAS_QUE_NO_SON_EL_EXACTO[celda]
        assert impreso == pytest.approx(esperado_impreso, abs=ABS_CELDA_TABLA)
        assert exacto == pytest.approx(esperado_exacto, abs=ABS_CELDA_TABLA)


def test_con_Cs_cero_el_K_T_es_la_variable_normal_estandar():
    """«Cuando Cs = 0 el factor de frecuencia es igual a la variable normal
    estándar z» (pag. impresa 403)."""
    from statistics import NormalDist
    for T in (2, 35, 71, 100):
        z = NormalDist().inv_cdf(1 - 1 / T)
        assert MH.factor_frecuencia_pearson3(Cs=0.0, TR=T) == pytest.approx(
            z, rel=REL)
        assert MH.factor_frecuencia_kite(Cs=0.0, TR=T) == pytest.approx(
            z, rel=REL)


def test_la_aproximacion_de_Kite_se_aparta_del_exacto_con_la_asimetria():
    """
    La ec. (12.3.10) es una aproximacion: en la tabla se aparta del exacto
    menos de 0.02 con |Cs| <= 1 y hasta 0.08 en los extremos. Por eso el
    programa la imprime como contraste y no la usa para el cuantil.
    """
    desvio = {True: 0.0, False: 0.0}
    for Cs, _ in CHOW_TABLA_12_3_1_KT:
        for T in CHOW_TABLA_12_3_1_PERIODOS:
            d = abs(MH.factor_frecuencia_kite(Cs=Cs, TR=T)
                    - MH.factor_frecuencia_pearson3(Cs=Cs, TR=T))
            moderada = abs(Cs) <= 1.0
            desvio[moderada] = max(desvio[moderada], d)
    assert desvio[True] < 0.02
    assert 0.05 < desvio[False] < 0.09


def test_el_ejemplo_12_3_3_de_Chow_con_asimetria_negativa():
    """
    Rio Guadalupe: ȳ = 4.2743, s_y = 0.4027, Cs = −0.0696 (pags. impresas
    403 a 405). Chow interpola en la tabla K_5 = 0.845 y K_50 = 2.016 y
    obtiene 41,170 y 121,990 cfs. El K_T exacto da lo mismo a 0.2 %.
    """
    ybar, s, Cs = 4.2743, 0.4027, -0.0696
    for T, K_chow, x_chow in ((5, 0.845, 41170.0), (50, 2.016, 121990.0)):
        K = MH.factor_frecuencia_pearson3(Cs=Cs, TR=T)
        assert K == pytest.approx(K_chow, abs=ABS_CELDA_TABLA)
        assert 10 ** (ybar + K * s) == pytest.approx(x_chow,
                                                     rel=REL_EJEMPLO_CHOW)


def test_el_coeficiente_de_asimetria_es_el_de_la_ec_11_3_7():
    """Cs = n·Σ(y − ȳ)³/((n − 1)(n − 2)·s³), a mano con cinco datos."""
    from statistics import fmean, stdev
    y = [1.0, 2.0, 4.0, 7.0, 11.0]
    n, m, s = len(y), fmean(y), stdev(y)
    a_mano = n * sum((v - m) ** 3 for v in y) / ((n - 1) * (n - 2) * s ** 3)
    assert MH.coeficiente_de_asimetria(y, media=m, desviacion=s) == \
        pytest.approx(a_mano, rel=REL)
    with pytest.raises(modelos.DatoInvalidoError):
        MH.coeficiente_de_asimetria([1.0, 2.0], media=1.5, desviacion=0.7)


# ===========================================================================
# 2. La serie de Bernal contra el informe de precipitaciones
# ===========================================================================

def test_bernal_por_1_13_da_lo_del_informe_de_precipitaciones(bernal):
    """
    Log Pearson III sobre la serie de Bernal × 1.13: 75.9 / 93.8 / 142.3 mm
    para Tr 25 / 35 / 71 y D = 0.0646, a una decimal del texto del informe;
    y a 0.01 mm y 0.0002 de lo que Hydrognomon imprime con cuatro cifras.
    """
    with declarados({FEN: "serie_completa", DISTRIBUCION: LP3, FACTOR: 1.13}):
        for T, informe in INFORME_LP3_MM.items():
            ajuste, *_ = MH.precipitacion_de_diseno(bernal, T)
            assert ajuste.distribucion == LP3 and ajuste.acepta
            assert ajuste.P_TR_mm == pytest.approx(informe,
                                                   abs=ABS_UNA_DECIMAL_MM)
            assert ajuste.P_TR_mm == pytest.approx(HYDROGNOMON_LP3_MM[T],
                                                   abs=ABS_REDONDEO_HTS_MM)
    assert ajuste.D == pytest.approx(INFORME_LP3_D, abs=ABS_REDONDEO_HTS_D)
    assert ajuste.D == pytest.approx(HYDROGNOMON_LP3_D, abs=ABS_REDONDEO_HTS_D)


def test_la_diferencia_con_Hydrognomon_es_el_redondeo_de_su_archivo(bernal):
    """
    POR QUE el programa no da EXACTAMENTE lo de Hydrognomon (93.816 contra
    93.818 mm; D = 0.06476 contra 0.06462): no es el metodo. Hydrognomon
    leyo `Bernal_Pmax24h_completada_x113.hts`, que trae cada dato × 1.13
    REDONDEADO a dos decimales; el programa multiplica la serie registrada
    sin redondear. Con la serie del .hts --la misma multiplicacion,
    redondeada como el archivo-- el programa reproduce a Hydrognomon a
    1e-5. Mismo estimador (momentos de log10 con n − 1 y el Cs corregido de
    la ec. 11.3.7), mismo cuantil exacto de la Pearson tipo III y la misma
    posicion de ploteo de Weibull m/(n + 1) en Kolmogorov-Smirnov (ec. 13
    del Manual). La base del logaritmo no interviene (Interpretacion de
    MC_HHD.3.7.1.6).
    """
    hts = _serie([round(r.p24_mm * 1.13, 2) for r in bernal.registros],
                 nombre="Bernal .hts")
    with declarados({FEN: "serie_completa", DISTRIBUCION: LP3}):
        for T, hydrognomon in HYDROGNOMON_LP3_MM.items():
            ajuste, *_ = MH.precipitacion_de_diseno(hts, T)
            assert ajuste.P_TR_mm == pytest.approx(hydrognomon,
                                                   rel=REL_MISMA_SERIE)
    assert ajuste.D == pytest.approx(HYDROGNOMON_LP3_D, rel=REL_D_HYDROGNOMON)


def test_con_mejor_ajuste_ks_el_programa_elige_ahora_la_Log_Pearson_III(
        bernal):
    """
    Con las cuatro evaluables la de menor D en Bernal es la Log Pearson III
    (0.0648), por delante de la log normal (0.0797), que era la que la regla
    elegia entre tres. Con y sin el factor: el factor no mueve D.
    """
    assert DISTRIBUCIONES_EVALUABLES == ("normal", "lognormal_2p", "gumbel",
                                         LP3)
    for factor in (1.0, 1.13):
        with declarados({FEN: "serie_completa", FACTOR: factor}):
            adoptado, evaluados, *_ = MH.precipitacion_de_diseno(bernal, 35)
        D = {a.distribucion: a.D for a in evaluados}
        assert adoptado.distribucion == LP3
        assert D[LP3] == pytest.approx(0.0648, abs=ABS_CUATRO_DECIMALES)
        assert D["lognormal_2p"] == pytest.approx(0.0797, abs=ABS_CUATRO_DECIMALES)
        assert min(D, key=D.get) == LP3
    # Con 1.13 la lluvia de TR 35 pasa de 80.9 mm (log normal) a 93.8 mm.
    P = {a.distribucion: a.P_TR_mm for a in evaluados}
    assert P["lognormal_2p"] == pytest.approx(80.90, abs=ABS_UNA_DECIMAL_MM)
    assert P[LP3] == pytest.approx(93.82, abs=ABS_REDONDEO_HTS_MM)


def test_el_pre_vuelo_elige_la_misma_que_la_corrida(bernal):
    """VE-4b: una sola regla de eleccion; sin TR, la bondad basta."""
    valores = tuple(r.p24_mm for r in bernal.registros)
    adoptado, evaluados, excluidas = MH._elegir_con(
        valores, MH.MEJOR_AJUSTE_KS,
        lambda d: MH._bondad(valores, d, alfa=0.05)[0])
    assert adoptado.distribucion == LP3 and not excluidas
    assert [b.distribucion for b in evaluados] == list(DISTRIBUCIONES_EVALUABLES)


def test_la_razon_P100_P35_con_la_Log_Pearson_III(bernal):
    """
    El `TW_evento_extremo_m` de las obras A se declaro con Q100 = Q35 ×
    1.649, la razon P24(100)/P24(35) de la log normal de 2 parametros. Con
    la Log Pearson III es 1.835. No depende del factor 1.13.
    """
    razon = {}
    for distribucion in ("lognormal_2p", LP3):
        with declarados({FEN: "serie_completa", DISTRIBUCION: distribucion}):
            p35, *_ = MH.precipitacion_de_diseno(bernal, 35)
            p100, *_ = MH.precipitacion_de_diseno(bernal, 100)
        razon[distribucion] = p100.P_TR_mm / p35.P_TR_mm
    assert razon["lognormal_2p"] == pytest.approx(1.649, abs=ABS_RAZON)
    assert razon[LP3] == pytest.approx(1.8345, abs=ABS_RAZON)


def test_el_aviso_de_1983_sigue_y_explica_el_nuevo_resultado(bernal):
    """
    Con la Log Pearson III la lluvia de TR 35 sube (93.8 mm con 1.13) pero
    sigue por debajo de 1983 × 1.13 = 109.0 mm, el segundo mayor de la serie,
    con periodo de retorno empirico 53/2 = 26.5 años. El aviso NO desaparece:
    se explica. La distribucion adoptada le da a esa lluvia 44.9 años, mayor
    que los 35 de diseño. En TR 71 y 100 la lluvia de diseño cubre el mayor
    registro (1998 × 1.13 = 139.2 mm) y no hay aviso.
    """
    with declarados({FEN: "serie_completa", FACTOR: 1.13}):
        ajuste, _, _, pasos, avisos = MH.precipitacion_de_diseno(bernal, 35)
        aviso = next(a for a in avisos if "POR DEBAJO" in a)
        assert ajuste.distribucion == LP3
        assert "«log_pearson_3»" in aviso and "1983" in aviso
        assert "109.0 mm" in aviso and "26.5 años" in aviso
        assert "periodo de retorno de 44.9 años" in aviso
        assert pasos[1].veredicto.tipo is modelos.TipoDeVeredicto.INDICADOR
        assert pasos[1].veredicto.margen == pytest.approx(93.82 - 109.05,
                                                          abs=ABS_REDONDEO_HTS_MM)
        for T in (71, 100):
            _, _, _, pasos, avisos = MH.precipitacion_de_diseno(bernal, T)
            assert not any("POR DEBAJO" in a for a in avisos)
            assert pasos[1].veredicto.tipo is modelos.TipoDeVeredicto.CUMPLE


def test_el_paso_del_ajuste_cita_a_Chow_e_imprime_K_T_y_Kite(bernal):
    with declarados({FEN: "serie_completa", FACTOR: 1.13}):
        ajuste, _, _, pasos, _ = MH.precipitacion_de_diseno(bernal, 35)
    paso = pasos[1]
    assert paso.formula_cita_id == "CHOW_HA.12.3#LP3"
    for cita in ("MC_HHD.3.7.1.6", "CHOW_HA.12.3#YT", "CHOW_HA.12.3#KT",
                 "CHOW_HA.T12.3.1"):
        assert cita in paso.citas_textuales
    simbolos = {m.simbolo: m.valor for m in paso.sustitucion}
    assert simbolos["Cs"] == pytest.approx(0.2973, abs=ABS_CUATRO_DECIMALES)
    assert simbolos["Sy"] == pytest.approx(0.5123, abs=ABS_CUATRO_DECIMALES)
    assert simbolos["K_T"] == pytest.approx(
        MH.factor_frecuencia_pearson3(Cs=simbolos["Cs"], TR=35), rel=REL)
    assert "Kite" in paso.nota_del_proyecto
    assert "Water Resources Council" in paso.nota_del_proyecto
    # Las cuatro alternativas, con su lluvia y su D.
    entre = paso.elecciones[0].entre
    assert len(entre) == 4 and any(e.startswith(LP3) for e in entre)


# ===========================================================================
# 3. Asimetria negativa, años de 0 mm y |Cs| fuera de la tabla
# ===========================================================================

def test_con_asimetria_negativa_se_evalua_y_avisa_la_cota_superior():
    """
    Cs = −1.36: la Pearson tipo III de los logaritmos es la reflejada,
    acotada por arriba en 10^(ȳ − 2·s_y/Cs) = 125.4 mm. El cuantil queda
    bajo la cota, la funcion de distribucion vale 1 por encima, y el paso lo
    avisa con la lectura de MC_HHD.3.7.1.6.
    """
    serie = _serie(SERIE_ASIMETRIA_NEGATIVA)
    with declarados({FEN: "serie_completa", DISTRIBUCION: LP3}):
        ajuste, _, _, pasos, avisos = MH.precipitacion_de_diseno(serie, 50)
    p = dict(ajuste.parametros)
    assert p["Cs"] == pytest.approx(-1.36, abs=ABS_DOS_DECIMALES) and ajuste.acepta
    cota = 10 ** (p["ȳ"] - 2 * p["Sy"] / p["Cs"])
    assert cota == pytest.approx(125.44, abs=ABS_CENTESIMA_MM)
    assert ajuste.P_TR_mm < cota
    assert ajuste.P_TR_mm == pytest.approx(122.48, abs=ABS_CENTESIMA_MM)
    _, F, cuantil = MH._modelo(LP3, SERIE_ASIMETRIA_NEGATIVA)
    assert F(cota * 1.01) == pytest.approx(1.0, abs=ABS_PROBABILIDAD)
    assert cuantil(10_000) < cota
    aviso = next(a for a in avisos if "asimetria NEGATIVA" in a)
    assert "125.4 mm" in aviso and "0 < β" in aviso
    assert aviso in pasos[1].nota_del_proyecto


def test_un_anio_de_cero_excluye_a_la_Log_Pearson_III_diciendolo():
    """Como la log normal: sin logaritmo en 0, fuera de la comparacion."""
    valores = (0.0, 4.5, 12.0, 8.0, 21.0, 70.0, 15.0, 3.0, 9.0, 30.0)
    serie = _serie(valores)
    with declarados({FEN: "serie_completa"}):
        _, evaluados, _, pasos, avisos = MH.precipitacion_de_diseno(serie, 25)
        assert [a.distribucion for a in evaluados] == ["normal", "gumbel"]
        assert any("«log_pearson_3»" in a and "0 mm" in a for a in avisos)
        assert any(e.startswith(LP3) and "no evaluable" in e
                   for e in pasos[1].elecciones[0].entre)
        with declarados({DISTRIBUCION: LP3}):
            with pytest.raises(modelos.MetodoNoEvaluableError) as exc:
                MH.precipitacion_de_diseno(serie, 25)
    assert "0 mm" in str(exc.value)


def test_una_asimetria_fuera_de_la_tabla_excluye_a_la_Log_Pearson_III():
    """
    Diecinueve años casi iguales y uno de 10 000 mm: Cs = 4.46, fuera de la
    Tabla 12.3.1 (|Cs| <= 3.0). La fuente no da K_T ahi y el programa no
    extrapola.
    """
    valores = [10 + 0.1 * i for i in range(19)] + [10000.0]
    with pytest.raises(modelos.MetodoNoEvaluableError) as exc:
        MH._modelo(LP3, valores)
    assert "Tabla 12.3.1" in str(exc.value) and "4.464" in str(exc.value)
    adoptado, evaluados, excluidas = MH._elegir_con(
        valores, MH.MEJOR_AJUSTE_KS,
        lambda d: MH._bondad(valores, d, alfa=0.05)[0])
    assert LP3 in dict(excluidas)
    assert LP3 not in [b.distribucion for b in evaluados]


def test_la_distribucion_de_la_Log_Pearson_III_es_la_del_cuantil(bernal):
    """F(x_T) = 1 − 1/T: la funcion que entra a Kolmogorov-Smirnov es la
    inversa del cuantil que se adopta (con asimetria positiva y negativa)."""
    for valores in (tuple(r.p24_mm for r in bernal.registros),
                    SERIE_ASIMETRIA_NEGATIVA):
        _, F, cuantil = MH._modelo(LP3, valores)
        for T in (2, 10, 35, 71, 100):
            assert F(cuantil(T)) == pytest.approx(1 - 1 / T, rel=REL)
        assert F(0.0) == pytest.approx(0.0, abs=ABS_PROBABILIDAD)
        assert math.isfinite(cuantil(1000))


# ===========================================================================
# Revision Fable de la LP3 (2026-12-04)
# ===========================================================================

def test_con_la_cota_bajo_el_maximo_observado_la_LP3_no_se_evalua():
    """
    A1: con Cs < 0 la LP3 esta acotada por arriba; si la cota no supera el
    maximo de la serie, el modelo le da probabilidad nula a una lluvia ya
    registrada y ningun TR la alcanza. No se evalua, y `mejor_ajuste_ks` la
    excluye diciendolo (antes la elegia: D = 0.055).
    """
    serie = _serie(SERIE_COTA_BAJO_EL_MAXIMO)
    with declarados({FEN: "serie_completa"}):
        adoptado, evaluados, _, pasos, avisos = MH.precipitacion_de_diseno(
            serie, 100)
        assert adoptado.distribucion != LP3
        assert LP3 not in [a.distribucion for a in evaluados]
        assert any("«log_pearson_3»" in a and "97.5 mm" in a
                   and "98.0 mm" in a for a in avisos)
        assert any(e.startswith(LP3) and "no evaluable" in e
                   for e in pasos[1].elecciones[0].entre)
        with declarados({DISTRIBUCION: LP3}):
            with pytest.raises(modelos.MetodoNoEvaluableError) as exc:
                MH.precipitacion_de_diseno(serie, 100)
    assert "acotada por arriba" in str(exc.value)
    assert "CHOW_HA" in str(exc.value) or "384" in str(exc.value)
    # La serie de asimetria negativa cuya cota SI supera el maximo (125.44
    # contra 120) sigue evaluandose.
    parametros, _, _ = MH._modelo(LP3, SERIE_ASIMETRIA_NEGATIVA)
    assert dict(parametros)["Cs"] < 0


def test_el_periodo_del_modelo_va_con_una_decimal_y_dice_cuando_no_lo_hay():
    """
    B1 y B2: con cero decimales un T del modelo de 35.3 años se leia «35
    años» frente a 35 de diseño; y F(x) = 1 en la precision de la maquina no
    es «por encima de la cota superior» en una distribucion sin cota.
    """
    assert MH.periodo_de_retorno_del_modelo(1 - 1 / 35.3) == "35.3 años"
    assert MH.periodo_de_retorno_del_modelo(0.5) == "2.0 años"
    sin_periodo = MH.periodo_de_retorno_del_modelo(1.0)
    assert sin_periodo.startswith("infinito")
    assert "cota superior" not in sin_periodo


@pytest.mark.parametrize("distribucion,dice", [
    ("gamma_2p", "Tabla 11.5.1"), ("gamma_3p", "Tabla 11.5.1"),
    ("lognormal_3p", "no tiene ninguna fuente"),
    ("log_gumbel", "no tiene ninguna fuente")])
def test_el_mensaje_de_las_no_evaluables_dice_si_Chow_imprime_el_estimador(
        distribucion, dice):
    """
    M1: con Chow en el registro, «ninguna fuente da el estimador» es falso
    para la Gamma de 2 y de 3 parametros: su Tabla 11.5.1 lo imprime, y el
    programa no lo implementa todavia. Para las otras dos sigue siendo cierto.
    """
    with pytest.raises(modelos.MetodoNoEvaluableError) as exc:
        MH._modelo(distribucion, (10.0, 20.0, 30.0, 40.0))
    assert dice in str(exc.value)
    assert "ninguna fuente del repositorio de normas da" not in str(exc.value)


def test_por_el_servicio_la_regla_por_defecto_adopta_la_LP3():
    """
    M3: de punta a punta, sin declarar la distribucion. El juego de la
    validacion integral con el caudal CALCULADO (la variante
    `caudal_calculado`, quitandole la `lognormal_2p` que el juego declara
    para no mover sus mediciones): la regla elige la Log Pearson III en la
    serie sintetica, B-01 pasa de 1.791 a 2.513 m3/s, y el paso del ajuste
    que llega a la memoria imprime K_T y cita a Chow.
    """
    from src.modulos.M11_reporte.pasos import bloque_pasos
    from tests.apoyo import validacion_integral as V
    from tests.fixtures import juego_validacion_integral as J
    assert J.DECLARACIONES[DISTRIBUCION] == "lognormal_2p"
    cambios = [*J.VARIANTES["caudal_calculado"][1], ("declarar", DISTRIBUCION, None)]
    informe = V.correr_juego(V.aplicar(V.juego_completo(), cambios))
    b01 = next(p for p in informe.puntos if p.punto.id == "B-01")
    assert b01.caudal.distribucion == LP3
    assert b01.caudal.Q_m3s == pytest.approx(2.513, abs=ABS_Q_TRES_DECIMALES)
    html = bloque_pasos(b01.caudal.pasos, "Hidrologia")
    assert "K_T" in html and "Chow" in html and "LOG PEARSON TIPO III" in html
