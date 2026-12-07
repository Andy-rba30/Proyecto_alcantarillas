"""
tests/test_ext3_regimen_barril.py
=================================
ACEPTACION DE EXT-3: regimen del barril y dominio del metodo (cluster C06;
EXT-M-01, EXT-M-02, PC-04, PC-27 mitad compuerta, SIS-B-18 mitad JSON).

Se escribieron primero EN ROJO (`xfail(strict=True)`) con la expectativa de la
FUENTE o del invariante, nunca con la salida del codigo como oraculo, y el
xfail se retiro al corregir. Los cuatro casos del prompt, con los numeros que
la v8 enmendada en EXT-0 y el dictamen del 2026-09-19 fijan:

  (a) ahogado: D = 0.90, Q = 0.05, S = 0.005, L = 20, TW = 1.2, concreto.
      El barril fluye LLENO (TW >= D). V2 compara Q/A_llena = 0.0786 m/s <
      0.25 y NO cumple; V1 a seccion llena NO cumple (MC-HHD pag. 79, «no
      deben ser diseñadas para trabajar a seccion llena»). El punto no sale
      «dimensionado» sin bloqueo.
  (b) Q = 0.3, S = 0.005, TW = 0: control de salida con HW/D = 0.589 < 0.75.
      El metodo aproximado de h_o NO esta definido ahi (HDS-5 pag. 3.24):
      «metodo no evaluable», por la via Bloqueo -- diferible en perfil, no en
      expediente --. Nunca DisenoNoFactibleError ni Verificacion(cumple=False):
      subir D solo baja HW/D.
  (c) subcritico con salida libre: Q = 0.3, S = 0.001. La velocidad que recibe
      M6 es la de SALIDA por HDS-5 3.1.6 (area a y_c: 1.508 m/s), no
      V_erosion (1.184 m/s, regimen uniforme, en el dictamen; 1.107 m/s desde
      VE-2, con la rama de n_min sobre su propio tirante).
  (d) el bloque h_o entero viaja al JSON y a `cli.volcar`.

Los numeros de contraste (0.0786, 0.589, 1.508, 1.184) son los del dictamen y
de la v8 §1.3; el dorado CERRADO es el del regimen lleno (CP-12: Q/A_llena es
aritmetica de la fuente), y para (c) no hay dorado a proposito: y_c sale de
Brent (conflicto #7 de la matriz de auditorias).

LO QUE E-A (2026-09-21) CAMBIO DE ESTE ARCHIVO, y por que no es una
regresion. El bloque (b) fijaba un estado que EXT-3 declaro provisional
--«hasta el perfil de la lamina»--: bajo control de salida con HW/D < 0.75
el punto viajaba con el bloqueo «metodo no evaluable» y V1/V2 quedaban
pendientes. Desde E-A el perfil existe (`M4.perfil_lamina`,
`ResultadoHidraulico.perfil`): el caso (b) es un barril SUPERCRITICO (y_n =
0.2965 < y_c = 0.3157) cuyo remanso no alcanza la entrada, gobierna la
ENTRADA y V1/V2 se evaluan; el bloqueo queda como guardia de un resultado
SIN perfil, que aqui se construye a mano con `replace(r, perfil=None)`. Los
tests del bloque (b) se reescribieron a esa verdad; los del regimen LLENO
(a) y los de la velocidad de salida (c) no cambian. La aceptacion de E-A
esta en `tests/test_ea_perfil_lamina.py`.
"""

import json
import math
from pathlib import Path

import pytest

import cli
from src import modelos
from src.modelos import (ControlGobernante, DisenoNoFactibleError, ErrorProyecto,
                     Magnitud, SeccionCircular, TipoDeVeredicto, TipoMaterial)
from src.modulos import M4_control as M4
from src.modulos import M5_verificaciones as M5
from src.modulos import M6_proteccion as M6
from src.modulos import MD
from src.modulos.M2_material import catalogo
from tests.apoyo.aproximacion import REL_TRANSPORTE
from tests.apoyo.criterios import declarados
from tests.fixtures.casos_patron import CP12_REGIMEN_LLENO
from tests.test_MD import _punto as _punto_md

# Tolerancia con que se contrastan los numeros que el dictamen imprime con
# tres o cuatro cifras (0.0786, 0.589, 1.508, 1.184): no son dorados, son la
# lectura del dictamen y por eso se comparan a la cifra impresa.
REL_DICTAMEN = 1e-3

# Escritos en rojo con `xfail(strict=True)` y liberados al corregir (EXT-3):
# el marcador se retiro y esta linea queda como constancia.

CSV_BASE = Path(__file__).resolve().parent / "ejemplo_puntos_perfil.csv"

# Los criterios que la corrida necesita declarados para pasar de la Fase 5,
# los mismos de `CRITERIOS_CORRIDA_PERFIL` en tests/test_cli.py.
CRITERIOS_CORRIDA = dict(peso_especifico_relleno_kn_m3=18.0, v_max_tmc=4.5,
                         v_max_hdpe=4.5)

# Datos comunes de las corridas de aceptacion: la fila B-01 del CSV de perfil
# con Q y S sustituidos, y los externos que esa corrida ya usa.
D_CASO = 0.90
L_CASO = 20.0


def _concreto():
    return catalogo(TipoMaterial.CONCRETO_REFORZADO)


def _resuelto(Q, S, TW, L=L_CASO, D=D_CASO):
    return M4.resolver_control(seccion=SeccionCircular(D), Q=Q, S=S, L=L,
                               TW=TW, material=_concreto())


def _csv_b01(tmp_path, *, Q, S):
    """Un CSV con la fila B-01 del corredor de perfil, con Q y S propios."""
    lineas = CSV_BASE.read_text(encoding="utf-8").splitlines()
    cabecera = lineas[0].split(",")
    fila = next(l for l in lineas[1:] if l.startswith("B-01")).split(",")
    fila[cabecera.index("Q_m3s")] = repr(Q)
    fila[cabecera.index("S_cauce")] = repr(S)
    ruta = tmp_path / "caso.csv"
    ruta.write_text(lineas[0] + "\n" + ",".join(fila) + "\n", encoding="utf-8")
    return ruta


def _correr(tmp_path, *, Q, S, TW, alcance):
    externos = cli.cargar_datos_externos(
        None, dict(luz_m=2.0, TW_m=TW, longitud_m=L_CASO, L_hidraulico_m=180.0))
    with declarados(CRITERIOS_CORRIDA):
        return cli.correr(_csv_b01(tmp_path, Q=Q, S=S), externos,
                          alcance=alcance)


def _b01(informe):
    return next(p for p in informe.puntos if p.punto.id == "B-01")


def _no_evaluables(informe_punto):
    return [b for b in informe_punto.bloqueos
            if b.tipo == "MetodoNoEvaluableError"]


# ===========================================================================
# Lo que EXT-3 introduce como tipos, y donde viven
# ===========================================================================

def test_bloqueo_vive_en_modelos_con_tipo_enum():
    """PC-27 (mitad compuerta): el estado «bloqueado/diferido» fluye entre
    capas, asi que su tipo vive en modelos.py y `tipo` es un Enum, no un str
    libre. Los VALORES son los strings de hoy, para que la linea base no se
    mueva por esto y `b.tipo == "CriterioPendienteError"` siga valiendo."""
    Bloqueo = modelos.Bloqueo
    TipoDeBloqueo = modelos.TipoDeBloqueo
    assert cli.Bloqueo is Bloqueo
    assert TipoDeBloqueo.CRITERIO_PENDIENTE == "CriterioPendienteError"
    assert TipoDeBloqueo.DISENO_NO_FACTIBLE == "DisenoNoFactibleError"
    assert TipoDeBloqueo.DATO_FALTANTE == "DatoFaltanteError"
    assert TipoDeBloqueo.DATO_INVALIDO == "DatoInvalidoError"
    assert TipoDeBloqueo.LIMITE_NUMERICO == "LimiteNumericoError"
    assert TipoDeBloqueo.METODO_NO_EVALUABLE == "MetodoNoEvaluableError"
    assert TipoDeBloqueo.DIFERIDO_POR_ALCANCE == "DiferidoPorAlcance"
    b = Bloqueo(fase="f", etapa="e", tipo=TipoDeBloqueo.DIFERIDO_POR_ALCANCE,
                mensaje="m")
    assert b.tipo is TipoDeBloqueo.DIFERIDO_POR_ALCANCE
    with pytest.raises(TypeError):
        Bloqueo(fase="f", etapa="e", tipo="DiferidoPorAlcance", mensaje="m")


def test_metodo_no_evaluable_es_la_sexta_excepcion_del_expediente():
    exc = modelos.MetodoNoEvaluableError
    assert issubclass(exc, ErrorProyecto)
    for hermana in (modelos.CriterioPendienteError, DisenoNoFactibleError,
                    modelos.DatoFaltanteError, modelos.DatoInvalidoError,
                    modelos.LimiteNumericoError):
        assert not issubclass(exc, hermana)
        assert not issubclass(hermana, exc)
    e = exc(que="V1", procedimiento="perfil de la lamina de agua",
            motivo="control de salida con barril parcialmente lleno",
            id_punto="B-01")
    assert str(e).startswith(modelos.MOTIVO_METODO_NO_EVALUABLE)
    assert modelos.MOTIVO_METODO_NO_EVALUABLE == (
        "método no evaluable (HDS-5 3.24, Sección 3.5)")
    assert "B-01" in str(e) and "V1" in str(e)
    assert modelos.TipoDeBloqueo.de_excepcion(e) \
        is modelos.TipoDeBloqueo.METODO_NO_EVALUABLE


def test_regimen_barril_tiene_dos_estados_y_nada_mas():
    RegimenBarril = modelos.RegimenBarril
    assert {m.name for m in RegimenBarril} == {"LLENO", "PARCIALMENTE_LLENO"}


# ===========================================================================
# (a) Caso ahogado: TW = 1.2 m sobre D = 0.90 m
# ===========================================================================

def test_a_la_fuente_reproduce_el_caso_ahogado_tal_como_esta_hoy():
    """Lo que NO cambia y ancla el caso: control de salida, y_n/D = 0.135."""
    r = _resuelto(Q=0.05, S=0.005, TW=1.2)
    assert r.control_gobernante is ControlGobernante.SALIDA
    assert r.y_normal / D_CASO == pytest.approx(0.135, rel=REL_DICTAMEN)
    assert r.Q / SeccionCircular(D_CASO).area_llena == pytest.approx(
        CP12_REGIMEN_LLENO["V_llena_esperada"],
        rel=CP12_REGIMEN_LLENO["tolerancia"])


def test_a_el_regimen_es_lleno_y_M4_lo_emite_con_la_velocidad_llena():
    r = _resuelto(Q=0.05, S=0.005, TW=1.2)
    assert r.regimen_barril is modelos.RegimenBarril.LLENO
    assert r.V_llena_m_s == pytest.approx(CP12_REGIMEN_LLENO["V_llena_esperada"],
                                         rel=CP12_REGIMEN_LLENO["tolerancia"])
    # La velocidad de SALIDA por HDS-5 3.1.6: TW sobre la clave -> area total.
    assert isinstance(r.V_salida, Magnitud)
    assert r.V_salida.valor == pytest.approx(r.V_llena_m_s, rel=REL_TRANSPORTE)
    assert r.V_salida.procedencia
    assert r.y_salida_m == pytest.approx(D_CASO, rel=REL_TRANSPORTE)
    # El bloque h_o viaja entero en el resultado (SIS-B-18).
    assert r.h_o_m == pytest.approx(1.2, rel=REL_TRANSPORTE)
    assert r.TW_m == pytest.approx(1.2, rel=REL_TRANSPORTE)
    assert r.ahogado_por_TW is True


def test_a_V2_compara_la_velocidad_de_la_seccion_llena_y_no_cumple():
    r = _resuelto(Q=0.05, S=0.005, TW=1.2)
    v2 = M5.v2_velocidad_minima(resultado=r)
    assert not v2.cumple
    assert v2.valor_obtenido == pytest.approx(0.0786, rel=REL_DICTAMEN)
    # Y NO la velocidad uniforme de M3 (0.974 m/s), que es lo que pasaba.
    assert v2.valor_obtenido != pytest.approx(r.V_sedimentacion, rel=REL_DICTAMEN)
    assert v2.paso.veredicto.tipo is TipoDeVeredicto.NO_CUMPLE


def test_a_V1_a_seccion_llena_no_cumple_con_la_cita_de_la_pag_79():
    r = _resuelto(Q=0.05, S=0.005, TW=1.2)
    v1 = M5.v1_borde_libre(D=D_CASO, material=_concreto(),
                           punto=_punto_md(), resultado=r)
    assert not v1.cumple
    assert v1.valor_obtenido == pytest.approx(
        CP12_REGIMEN_LLENO["y_sobre_D_esperado"], rel=REL_TRANSPORTE)
    assert "MC_HHD.4.1.1.3.7b#LLENA" in v1.paso.citas_textuales
    assert v1.paso.veredicto.tipo is TipoDeVeredicto.NO_CUMPLE


def test_a_el_punto_no_sale_dimensionado_sin_bloqueo(tmp_path):
    """
    En expediente el punto no cierra: el escalon D = 0.90 va LLENO y V1 y V2
    NO cumplen en la traza --hasta EXT-3 salian [OK]--, y el bucle se detiene
    en el primer pendiente del expediente (V5, remanso) antes de subir de
    diametro. Nunca «dimensionado» limpio, nunca DisenoNoFactibleError.
    """
    informe = _correr(tmp_path, Q=0.05, S=0.005, TW=1.2,
                      alcance=cli.ALCANCE_EXPEDIENTE)
    b01 = _b01(informe)
    assert not b01.dimensionado
    assert b01.bloqueos and not informe.cerrado
    assert not [b for b in b01.bloqueos if b.tipo == "DisenoNoFactibleError"]
    escalon = next(p for p in b01.traza
                   if p.material.startswith("Concreto") and "0.90" in p.seccion.etiqueta())
    assert escalon.resultado_hidraulico.regimen_barril is modelos.RegimenBarril.LLENO
    veredictos = {v.codigo: v.cumple for v in escalon.verificaciones}
    assert veredictos["V1"] is False and veredictos["V2"] is False


def test_a_en_perfil_ningun_diametro_cumple_V2_y_el_punto_no_se_dimensiona(
        tmp_path):
    """
    A nivel de perfil ningun D <= TW cierra (van llenos: V1 y V2 no cumplen),
    y en los D > TW el barril va parcialmente lleno bajo control de salida.
    Hasta E-A ahi V1 y V2 quedaban DIFERIDAS por metodo no evaluable y el
    punto salia «dimensionado». Desde E-A el perfil de la lamina las evalua,
    y dice lo que la fisica dice: con 1.2 m de agua en el receptor y 0.05
    m3/s el barril es un remanso --la S1 arranca en el TW y la velocidad
    minima Q/A(TW) queda muy por debajo de 0.25 m/s en TODO diametro--, de
    modo que V2 no cumple en ningun escalon y el punto NO se dimensiona.
    Nunca «metodo no evaluable»: es un incumplimiento medido, no un metodo
    que falta.
    """
    informe = _correr(tmp_path, Q=0.05, S=0.005, TW=1.2,
                      alcance=cli.ALCANCE_PERFIL)
    b01 = _b01(informe)
    assert not b01.dimensionado
    assert not _no_evaluables(b01)
    llenos = [p for p in b01.traza
              if p.resultado_hidraulico is not None
              and p.resultado_hidraulico.regimen_barril is modelos.RegimenBarril.LLENO]
    assert llenos and all(not p.aceptado for p in llenos)
    parciales = [p for p in b01.traza
                 if p.resultado_hidraulico is not None
                 and p.resultado_hidraulico.regimen_barril
                 is modelos.RegimenBarril.PARCIALMENTE_LLENO]
    assert parciales
    for p in parciales:
        perfil = p.resultado_hidraulico.perfil
        # S1 en el concreto (pendiente pronunciada) y M1 en el TMC, cuyo n
        # mayor sube y_n por encima de y_c: las dos bajan desde el TW.
        assert perfil.tipo in (modelos.TipoDePerfil.S1, modelos.TipoDePerfil.M1)
        assert perfil.y_max_m == pytest.approx(1.2, rel=REL_TRANSPORTE)
        assert perfil.V_min_m_s < M5.V_MIN
        assert not p.aceptado
    assert any("V2" in (p.motivo or "") for p in parciales)


# ===========================================================================
# (b) HW/D = 0.589 bajo control de salida: desde E-A, el perfil decide
# ===========================================================================

def test_b_la_aproximacion_sigue_diciendo_lo_que_decia_y_el_perfil_la_corrige():
    """
    La APROXIMACION del paso 4.3 no cambia: HW_aprox/D = 0.589 < 0.75, fuera
    de su rango. Lo que cambia es que ya no decide: el remanso desde y_c en
    un barril supercritico no remonta nada y gobierna la ENTRADA.
    """
    r = _resuelto(Q=0.3, S=0.005, TW=0.0)
    assert r.perfil.HW_aproximado_m / D_CASO == pytest.approx(0.589, rel=REL_DICTAMEN)
    assert r.perfil.sustituye_aproximacion
    assert not r.perfil.alcanza_entrada
    assert r.control_gobernante is ControlGobernante.ENTRADA
    assert r.h_o_fuera_de_rango is False


def test_b_el_paso_de_h_o_ya_no_dice_DIFERIDO():
    """SIS-A-07: memoria y pipeline dicen lo mismo. El paso F4.HO no difiere
    nada: gobierna la entrada y lo dice, con la razon del perfil."""
    r = _resuelto(Q=0.3, S=0.005, TW=0.0)
    ho = next(p for p in r.pasos if p.fundamento_id == "F4.HO")
    assert ho.veredicto.tipo is TipoDeVeredicto.SIN_VEREDICTO
    assert modelos.MOTIVO_METODO_NO_EVALUABLE not in ho.veredicto.explicacion
    # --- hidraulica-envolvente --- con el valor de archivo (envolvente) el
    # remanso no alcanza la entrada, la aproximacion no da carga (h_o bajo
    # 0.75D) y rige el PERFIL con H + y_salida - S*L: la razon del perfil es
    # la del paso 4.3e, que el texto nombra.
    assert "rige el PERFIL" in ho.veredicto.explicacion
    assert "4.3e" in ho.veredicto.explicacion
    assert r.regimen_barril is modelos.RegimenBarril.PARCIALMENTE_LLENO


def test_b_sin_perfil_V1_y_V2_siguen_diciendo_metodo_no_evaluable():
    """El fallback de EXT-3, sobre un resultado que NO trae perfil."""
    from dataclasses import replace
    r = replace(_resuelto(Q=0.3, S=0.001, TW=0.0), perfil=None)
    assert r.control_gobernante is ControlGobernante.SALIDA
    with pytest.raises(modelos.MetodoNoEvaluableError) as e1:
        M5.v1_borde_libre(D=D_CASO, material=_concreto(), punto=_punto_md(),
                          resultado=r)
    with pytest.raises(modelos.MetodoNoEvaluableError) as e2:
        M5.v2_velocidad_minima(resultado=r)
    assert e1.value.que == "V1" and e2.value.que == "V2"


def test_b_MD_ya_no_relanza_metodo_no_evaluable():
    """
    Con el perfil, MD ni relanza «metodo no evaluable» ni recorre el
    catalogo hasta DisenoNoFactibleError. A nivel de expediente el bucle
    llega hasta V5 y se detiene en su criterio vacio, como antes de EXT-3:
    `CriterioPendienteError('remanso_derecho_via')`.
    """
    punto = _punto_md(id="B-01", Q_m3s=0.3, S_cauce=0.005)
    with declarados(CRITERIOS_CORRIDA):
        with pytest.raises(ErrorProyecto) as exc:
            MD.disenar_punto(punto, L=L_CASO, TW=0.0)
    assert isinstance(exc.value, modelos.CriterioPendienteError)
    assert exc.value.clave == "remanso_derecho_via"
    assert not isinstance(exc.value, (modelos.MetodoNoEvaluableError,
                                      DisenoNoFactibleError))


@pytest.mark.parametrize("alcance", [cli.ALCANCE_EXPEDIENTE, cli.ALCANCE_PERFIL])
def test_b_la_corrida_no_lleva_bloqueo_no_evaluable(tmp_path, alcance):
    informe = _correr(tmp_path, Q=0.3, S=0.005, TW=0.0, alcance=alcance)
    b01 = _b01(informe)
    assert not _no_evaluables(b01)
    assert not [b for b in b01.bloqueos if b.tipo == "DisenoNoFactibleError"]
    if alcance == cli.ALCANCE_PERFIL:
        assert b01.dimensionado
        codigos = {v.codigo for _fase, v in b01.verificaciones()}
        assert {"V1", "V2"} <= codigos


# ===========================================================================
# (c) Subcritico con salida libre: la velocidad que recibe M6
# ===========================================================================

def test_c_la_fuente_reproduce_el_caso_subcritico_tal_como_esta_hoy():
    r = _resuelto(Q=0.3, S=0.001, TW=0.0)
    assert r.control_gobernante is ControlGobernante.SALIDA
    assert r.y_normal > r.y_critico
    # CAMBIADO EN VE-2 DECLARANDO LA CAUSA: el dictamen imprime 1.184 m/s,
    # la velocidad de n_min sobre el tirante de n_max (la formula anterior a
    # la decision (b) de VE1-02). Con su propio tirante (y_n = 0.398 m con
    # n = 0.010) es 0.3 / 0.271021 = 1.107 m/s. La conclusion del caso no
    # cambia: la de salida a y_c (1.508) supera a la uniforme, y por mas.
    assert r.V_erosion == pytest.approx(1.107, rel=REL_DICTAMEN)
    assert r.V_erosion < 1.184
    y_sal = min(D_CASO, max(0.0, r.y_critico))
    assert r.Q / SeccionCircular(D_CASO).area(y_sal) == pytest.approx(
        1.508, rel=REL_DICTAMEN)


def test_c_M4_emite_la_velocidad_de_salida_a_y_c_bajo_control_de_salida():
    r = _resuelto(Q=0.3, S=0.001, TW=0.0)
    # CAMBIADO EN EL CIERRE DE T8-08 (2026-11-18), declarando la causa:
    # con el TW bajo el critico la velocidad se mide en el tirante de BORDE
    # de la Figura 3.4 de HEC-14 y no en y_c. A mano: KuQ/D^2.5 = 1.811·0.3/
    # 0.9^2.5 = 0.7070; TW/D = 0 -> yo/D = 0.224 + 0.414·(0.322 - 0.224) =
    # 0.2646; θ = 2·acos(1 - 2·0.2646) = 2.1610, A = (θ - sen θ)/8·0.81 =
    # 0.13469 m2, V = 0.3/0.13469 = 2.227 m/s. La del critico (1.508) queda
    # como cota inferior, y el tirante de registro sigue siendo y_c.
    assert r.V_salida.valor == pytest.approx(2.227, rel=REL_DICTAMEN)
    assert r.V_salida.valor > 1.508
    assert r.y_salida_m == pytest.approx(r.y_critico, rel=REL_TRANSPORTE)
    assert "3.1.6" in r.V_salida.procedencia
    regimen = next(p for p in r.pasos if p.fundamento_id == "F4.REGIMEN")
    assert regimen.resultado.valor == pytest.approx(2.227, rel=REL_DICTAMEN)


def test_c_bajo_control_de_entrada_la_velocidad_de_salida_es_la_normal():
    """La otra mitad de HDS-5 3.1.6 (pag. 3.24): bajo control de entrada la
    velocidad a la salida es la del tirante normal. Se conserva la rama n_min
    (techo conservador para d50), con su procedencia."""
    r = _resuelto(Q=1.167, S=0.006, TW=0.22)      # A-01 del corredor
    assert r.control_gobernante is ControlGobernante.ENTRADA
    assert r.V_salida.valor == pytest.approx(r.V_erosion, rel=REL_TRANSPORTE)


def test_c_M6_recibe_la_velocidad_de_salida_y_no_V_erosion(tmp_path):
    informe = _correr(tmp_path, Q=0.3, S=0.001, TW=0.0,
                      alcance=cli.ALCANCE_PERFIL)
    b01 = _b01(informe)
    assert b01.dimensionado and b01.proteccion is not None
    # CAMBIADO EN EL CIERRE DE T8-08 (2026-11-18), declarando la causa:
    # con el TW bajo el critico la velocidad se mide en el tirante de BORDE
    # de la Figura 3.4 de HEC-14 y no en y_c. A mano: KuQ/D^2.5 = 1.811·0.3/
    # 0.9^2.5 = 0.7070; TW/D = 0 -> yo/D = 0.224 + 0.414·(0.322 - 0.224) =
    # 0.2646; θ = 2·acos(1 - 2·0.2646) = 2.1610, A = (θ - sen θ)/8·0.81 =
    # 0.13469 m2, V = 0.3/0.13469 = 2.227 m/s. La del critico (1.508) queda
    # como cota inferior, y el tirante de registro sigue siendo y_c.
    assert b01.proteccion.V == pytest.approx(2.227, rel=REL_DICTAMEN)
    assert b01.proteccion.V != pytest.approx(1.184, rel=REL_DICTAMEN)
    # d50 crece con V^2: la piedra que sale es la de la velocidad real.
    assert b01.proteccion.d50 == pytest.approx(
        M6.laushey_d50(V=b01.proteccion.V), rel=REL_TRANSPORTE)


def test_c_M6_exige_una_magnitud_con_procedencia():
    v = Magnitud("V_salida", 2.0, "m/s", "prueba: velocidad explicita")
    with declarados(dict(longitud_proteccion_salida=3.0)):
        p = M6.proteccion_salida(V=v)
    assert p.V == pytest.approx(2.0, rel=REL_TRANSPORTE)
    sustitucion = {m.simbolo: m for m in p.paso.sustitucion}
    assert "prueba: velocidad explicita" in sustitucion["V"].procedencia


# ===========================================================================
# (d) El bloque h_o entero llega al JSON y a cli.volcar
# ===========================================================================

CLAVES_H_O = ("HW_sobre_D_salida", "h_o_m", "TW_m", "ahogado_por_TW",
              "h_o_fuera_de_rango", "h_o_requiere_cautela")
CLAVES_REGIMEN = ("regimen_barril", "V_salida_m_s", "V_salida_procedencia",
                  "y_salida_m", "V_llena_m_s", "Q_celda_m3s", "numero_celdas")


def test_d_el_bloque_h_o_llega_al_json(tmp_path):
    informe = _correr(tmp_path, Q=0.3, S=0.005, TW=0.0,
                      alcance=cli.ALCANCE_PERFIL)
    diseno = cli.informe_json(informe)["puntos"][0]["diseno"]
    for clave in CLAVES_H_O + CLAVES_REGIMEN:
        assert clave in diseno, clave
    # E-A: la aproximacion fuera de rango no se USA (el perfil decide), asi
    # que la bandera es False y el HW/D publicado es el efectivo.
    assert diseno["h_o_fuera_de_rango"] is False
    assert diseno["ahogado_por_TW"] is False
    assert diseno["perfil_HW_aproximado_m"] / D_CASO == pytest.approx(
        0.589, rel=REL_DICTAMEN)
    assert diseno["perfil_sustituye_aproximacion"] is True
    assert diseno["regimen_barril"] == "parcialmente lleno"
    assert diseno["numero_celdas"] == 1
    json.dumps(cli.informe_json(informe))      # serializable entero


def test_d_el_bloque_h_o_llega_a_volcar(tmp_path):
    # E-A: el caso ahogado (TW = 1.2) ya no se dimensiona --V2 no cumple en
    # ningun D--, y `volcar` solo imprime el bloque de la Fase 4 de un punto
    # dimensionado. Se mide sobre un TW que ahoga h_o sin ahogar el barril.
    informe = _correr(tmp_path, Q=0.3, S=0.001, TW=0.7,
                      alcance=cli.ALCANCE_PERFIL)
    assert _b01(informe).dimensionado
    texto = cli.volcar(informe)
    assert "h_o" in texto and "HW/D" in texto
    assert "manda TW" in texto or "ahogad" in texto
    assert "lleno" in texto


# ===========================================================================
# La compuerta, llamada directamente: los dos alcances (auditoria de EXT-3)
# ===========================================================================
# Con el perfil de E-A ningun resultado de M4 llega con `h_o_fuera_de_rango`
# en True, asi que la compuerta no se alcanza por el pipeline. Se fija aqui
# sobre un resultado SIN perfil armado a mano: una mutacion que la difiriera
# siempre pasaba 277 tests en EXT-3, y sigue sin pasar este.

def _informe_dimensionado_con(resultado_hidraulico):
    from src.modelos import ResultadoPunto
    punto = _punto_md(id="B-01")
    informe = cli.InformePunto(punto=punto)
    informe.resultado = ResultadoPunto(
        punto=punto, aceptado=True, material=_concreto(),
        seccion=SeccionCircular(D_CASO), resultado_hidraulico=resultado_hidraulico,
        verificaciones=())
    return informe


def _sin_perfil_y_fuera_de_rango(r):
    from dataclasses import replace
    assert r.perfil.sustituye_aproximacion
    return replace(r, perfil=None, h_o_fuera_de_rango=True,
                   HW_salida=r.perfil.HW_aproximado_m,
                   HW_sobre_D_salida=r.perfil.HW_aproximado_m / D_CASO)


def test_la_compuerta_no_difiere_en_expediente_y_si_en_perfil():
    r = _sin_perfil_y_fuera_de_rango(_resuelto(Q=0.3, S=0.001, TW=0.0))
    assert r.h_o_fuera_de_rango
    exp = _informe_dimensionado_con(r)
    cli._compuerta_metodo_h_o(exp, cli.ALCANCE_EXPEDIENTE)
    [b] = _no_evaluables(exp)
    assert b.diferido_por_alcance is False
    assert "carga HW" in b.etapa and modelos.MOTIVO_METODO_NO_EVALUABLE in b.mensaje
    perfil = _informe_dimensionado_con(r)
    cli._compuerta_metodo_h_o(perfil, cli.ALCANCE_PERFIL)
    [b] = _no_evaluables(perfil)
    assert b.diferido_por_alcance is True


def test_la_compuerta_no_marca_un_punto_dentro_de_rango():
    r = _resuelto(Q=1.167, S=0.006, TW=0.22)       # A-01: control de entrada
    assert not r.h_o_fuera_de_rango
    for alcance in (cli.ALCANCE_EXPEDIENTE, cli.ALCANCE_PERFIL):
        informe = _informe_dimensionado_con(r)
        cli._compuerta_metodo_h_o(informe, alcance)
        assert not informe.bloqueos


# ===========================================================================
# La celda y/D del cuadro resumen sigue al regimen, como V1 (auditoria de EXT-3)
# ===========================================================================

def test_y_sobre_D_del_punto_sigue_al_regimen_del_barril():
    from src.modelos import ResultadoPunto

    def punto_con(r):
        return ResultadoPunto(punto=_punto_md(), aceptado=True,
                              material=_concreto(), seccion=SeccionCircular(D_CASO),
                              resultado_hidraulico=r, verificaciones=())
    lleno = punto_con(_resuelto(Q=0.05, S=0.005, TW=1.2))
    assert lleno.y_sobre_D == pytest.approx(1, rel=REL_TRANSPORTE)
    salida_parcial = punto_con(_resuelto(Q=0.3, S=0.001, TW=0.0))
    assert salida_parcial.resultado_hidraulico.control_gobernante \
        is ControlGobernante.SALIDA
    assert salida_parcial.y_sobre_D == pytest.approx(
        salida_parcial.resultado_hidraulico.perfil.y_max_m / D_CASO,
        rel=REL_TRANSPORTE), (
        "bajo control de salida parcialmente lleno V1 compara el tirante "
        "maximo del perfil (E-A): el resumen publica ese mismo y/D")
    from dataclasses import replace
    sin_perfil = punto_con(replace(salida_parcial.resultado_hidraulico, perfil=None))
    assert sin_perfil.y_sobre_D is None, (
        "sin perfil V1 queda pendiente: publicar y_normal/D en el resumen "
        "es la divergencia de SIS-A-07")
    entrada = punto_con(_resuelto(Q=1.167, S=0.006, TW=0.22))
    assert entrada.y_sobre_D == pytest.approx(
        entrada.resultado_hidraulico.y_normal / D_CASO, rel=REL_TRANSPORTE)


# ===========================================================================
# El dorado cerrado del regimen lleno (CP-12)
# ===========================================================================

def test_cp12_es_aritmetica_de_la_fuente():
    """Q/A_llena, con A_llena = pi*D^2/4: se rehace a mano en una linea."""
    c = CP12_REGIMEN_LLENO
    A = math.pi * c["D"] ** 2 / 4
    assert A == pytest.approx(c["A_llena_esperada"], rel=c["tolerancia"])
    assert c["Q"] / A == pytest.approx(c["V_llena_esperada"], rel=c["tolerancia"])
    assert c["TW"] >= c["D"]
    assert c["y_sobre_D_esperado"] == 1
