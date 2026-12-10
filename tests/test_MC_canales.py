"""
tests/test_MC_canales.py
========================
El canal excavado de entrada y de salida de la obra (`MC_canales`), su
metrado (`M12.renglones_canal`) y su cableado en el servicio.

El oraculo es A MANO y vive en `tests/fixtures/casos_patron.py`
(`CP_MC_CANAL`): el tirante normal se fija primero y el caudal sale de
Manning escrito a mano (no de M3); el critico, de una biseccion propia sobre
Q^2·T = g·A^3; el volumen del corte, en forma cerrada (d lineal: ∫d = L·(d0 +
d1)/2 y ∫d² = (d1^3 - d0^3)/(3·d')).
"""

import math
from pathlib import Path

import pytest

import cli
from src import criterios_adoptados as ca
from src import servicio
from src.constantes_fisicas import G
from src.constantes_normativas import (CUNETA_STRICKLER_T32,
                                       ESPESOR_REVESTIMIENTO_CUNETA_M,
                                       V_MAX_NO_REVESTIDOS)
from src.modelos import (DatoFaltanteError, DatoInvalidoError,
                         MetodoNoEvaluableError,
                         TipoDeVeredicto)
from src.modulos import MC_canales as MC
from src.modulos import M12_metrados as M12
from src.modulos.M9_cabezal.armado import armado_minimo_de_losa
from tests.apoyo.aproximacion import REL_TRANSPORTE
from tests.fixtures.casos_patron import CP_MC_CANAL
from tests.test_ve4g_hec14_limites import ABS_DOS_DECIMALES

RAIZ = Path(__file__).resolve().parents[1]
CSV_PERFIL = RAIZ / "tests" / "ejemplo_puntos_perfil.csv"

CP = CP_MC_CANAL
B, Z = CP["b"], CP["z"]               # solera y talud del caso
Y_FIJADO = CP["y_n"]                  # el tirante normal que se impone
S_CASO = CP["S"]                      # 0.5 %: sin recubrimiento obligado
L_CASO = CP["volumen"]["L"]
TOL_TIRANTE = CP["tolerancia_tirante_m"]
TOL_REL = CP["tolerancia_relativa"]


def _q_de_manning(y, b, z, S, n):
    """Manning a mano: Q = (1/n)·A·R^(2/3)·S^(1/2)."""
    A = b * y + z * y ** 2
    P = b + 2 * y * math.sqrt(1 + z ** 2)
    return A * (A / P) ** (2 / 3) * math.sqrt(S) / n


def _y_critico(Q, b, z):
    """Biseccion propia sobre Q^2·T = g·A^3."""
    lo, hi = 1e-6, 10.0
    for _ in range(200):
        y = (lo + hi) / 2
        A, T = b * y + z * y ** 2, b + 2 * z * y
        if Q ** 2 * T > G * A ** 3:
            lo = y
        else:
            hi = y
    return (lo + hi) / 2


def _bruto(**cambios):
    """Un canal de entrada de 40 m, 1 m de solera y talud 2:1, con el fondo
    de 15.20 a 15.00 (S = 0.5 %) y el terreno subiendo hacia la boca."""
    base = dict(
        longitud_m=L_CASO, ancho_fondo_m=B, talud_HV=Z,
        cota_fondo_inicio_msnm=15.20, cota_fondo_fin_msnm=15.00,
        perfil_terreno=[[0.0, 15.50], [20.0, 15.80], [40.0, 16.10]],
        tipo_terreno="graduado_grava", regimen_flujo="intermitente",
        material_corte="arenas", revestimiento="ninguno",
        fuente="caso de prueba")
    base.update(cambios)
    return base


def _canal(extremo="entrada", **cambios):
    return MC.validar_canal(_bruto(**cambios), extremo=extremo,
                            clave=f"canal_{extremo}_del_punto")


def _q_caso():
    n = 1 / CUNETA_STRICKLER_T32["excavada_en_terreno"]
    return _q_de_manning(Y_FIJADO, B, Z, S_CASO, n)


def _verif(resultado, codigo):
    return next(v for v in resultado.verificaciones if v.codigo == codigo)


# ===========================================================================
# El oraculo hidraulico
# ===========================================================================

def test_el_tirante_normal_es_el_de_manning_escrito_a_mano():
    r = MC.disenar_canal(canal=_canal(), Q=_q_caso(), id_punto="T",
                         cota_obra_msnm=15.00)
    assert r.revestimiento == "ninguno" and not r.revestimiento_decidido
    assert CUNETA_STRICKLER_T32["excavada_en_terreno"] == CP["K_T32"]
    assert _q_caso() == pytest.approx(CP["Q"], rel=TOL_REL)
    assert r.n == pytest.approx(1 / CP["K_T32"], rel=TOL_REL)
    assert r.y_n == pytest.approx(Y_FIJADO, abs=TOL_TIRANTE)
    # V = Q/A con el tirante del corchete: dentro de su tolerancia.
    assert r.V == pytest.approx(CP["V"], abs=CP["tolerancia_derivada_del_tirante"])
    # Tabla Nº 11, grava graduada intermitente: 2.30 m/s.
    assert r.V_admisible == pytest.approx(
        V_MAX_NO_REVESTIDOS["graduado_grava"]["intermitente"],
        rel=REL_TRANSPORTE)
    assert _verif(r, "CE1").cumple


def test_el_tirante_critico_y_el_froude_salen_de_su_definicion():
    Q = _q_caso()
    r = MC.disenar_canal(canal=_canal(), Q=Q, id_punto="T",
                         cota_obra_msnm=15.00)
    yc = _y_critico(Q, B, Z)
    assert yc == pytest.approx(CP["y_c"], abs=TOL_TIRANTE)
    assert r.y_c == pytest.approx(CP["y_c"], abs=TOL_TIRANTE)
    A, T = B * r.y_n + Z * r.y_n ** 2, B + 2 * Z * r.y_n
    assert r.Fr == pytest.approx((Q / A) / math.sqrt(G * A / T), rel=TOL_REL)
    assert r.Fr == pytest.approx(CP["Fr"], abs=CP["tolerancia_derivada_del_tirante"])
    assert r.supercritico == (r.y_n < r.y_c)


def test_en_tierra_por_encima_de_la_tabla_11_el_calculo_reviste():
    """Arena fina (0.75 m/s en la Tabla Nº 11): sin declarar el
    revestimiento, el calculo lo pone de concreto y la velocidad se
    contrasta con la Tabla Nº 33."""
    bruto = _bruto(tipo_terreno="arena_fina_no_coloidal")
    del bruto["revestimiento"]
    canal = MC.validar_canal(bruto, extremo="entrada", clave="k")
    r = MC.disenar_canal(canal=canal, Q=_q_caso(), id_punto="T",
                         cota_obra_msnm=15.00)
    assert r.revestimiento == "concreto" and r.revestimiento_decidido
    assert r.n == pytest.approx(1 / CUNETA_STRICKLER_T32["de_concreto"],
                                rel=REL_TRANSPORTE)
    assert r.espesor_revestimiento_m == pytest.approx(
        ESPESOR_REVESTIMIENTO_CUNETA_M, rel=REL_TRANSPORTE)
    assert _verif(r, "CE1").cumple


def test_sobre_el_2_por_ciento_el_canal_sin_revestir_no_cumple():
    """MC-HHD 4.1.2.2 (por analogia): sobre el 2 % el canal se recubre. Sin
    declararlo lo decide el calculo; declarado «ninguno», CE1 no cumple."""
    empinado = dict(cota_fondo_inicio_msnm=16.20, cota_fondo_fin_msnm=15.00,
                    perfil_terreno=[[0.0, 17.5], [40.0, 16.5]])
    declarado = MC.disenar_canal(canal=_canal(**empinado), Q=_q_caso(),
                                 id_punto="T", cota_obra_msnm=15.00)
    assert not _verif(declarado, "CE1").cumple
    bruto = _bruto(**empinado)
    del bruto["revestimiento"]
    decidido = MC.disenar_canal(
        canal=MC.validar_canal(bruto, extremo="entrada", clave="k"),
        Q=_q_caso(), id_punto="T", cota_obra_msnm=15.00)
    assert decidido.revestimiento == "concreto"
    assert _verif(decidido, "CE1").cumple


# ===========================================================================
# Borde libre, talud, empalme y nivel aguas abajo
# ===========================================================================

def test_borde_libre_cumple_con_el_terreno_que_contiene_yn_mas_bl():
    r = MC.disenar_canal(canal=_canal(), Q=_q_caso(), id_punto="T",
                         cota_obra_msnm=15.00)
    bl = ca.valor("borde_libre_canal_excavado_m")
    assert bl == pytest.approx(0.1524, rel=TOL_REL)       # 0.5 ft (WSDOT 5-5)
    v = _verif(r, "CE2")
    assert v.cumple and v.paso.veredicto.tipo is TipoDeVeredicto.CUMPLE
    assert v.valor_admisible == pytest.approx(r.y_n + bl, rel=TOL_REL)


def test_borde_libre_que_no_alcanza_en_la_boca_avisa_y_no_detiene():
    """El agua cabe en la boca (y_n) y falta parte del borde libre."""
    justo = 15.00 + Y_FIJADO + 0.05
    bajo = _canal(perfil_terreno=[[0.0, 15.30], [40.0, justo]])
    r = MC.disenar_canal(canal=bajo, Q=_q_caso(), id_punto="T",
                         cota_obra_msnm=15.00)
    v = _verif(r, "CE2")
    assert v.cumple
    assert v.paso.veredicto.tipo is TipoDeVeredicto.INDICADOR


# --- aud3 M-2 (2026-12-09) --- que el agua no quepa no es un borde libre
# corto: NO CUMPLE.

def test_el_canal_que_no_contiene_el_tirante_normal_no_cumple():
    """En la boca hay 0.05 m menos que y_n: hasta el 09/12 era un aviso."""
    corto = 15.00 + Y_FIJADO - 0.05
    r = MC.disenar_canal(
        canal=_canal(perfil_terreno=[[0.0, 15.30], [40.0, corto]]),
        Q=_q_caso(), id_punto="T", cota_obra_msnm=15.00)
    v = _verif(r, "CE2")
    assert not v.cumple
    assert v.paso.veredicto.tipo is TipoDeVeredicto.NO_CUMPLE
    assert "el agua sale al terreno desde la obra" in \
        v.paso.veredicto.explicacion


def _cs2(canal, tw=None):
    r = MC.disenar_canal(canal=canal, Q=_q_caso(), id_punto="T",
                         cota_obra_msnm=14.00,
                         tw_obra_msnm=14.00 + Y_FIJADO if tw is None else tw)
    return _verif(r, "CS2")


def test_el_canal_de_salida_contiene_el_agua_hasta_su_fin():
    """
    El de salida lleva el agua hasta donde entrega: no basta que quepa en la
    boca. Con el terreno a 0.10 m sobre el fondo en el fin, NO CUMPLE; con
    bordos de y_n + 0.20 m, cumple en todo el canal.
    """
    perfil = [[0.0, 15.0], [20.0, 14.6], [40.0, 13.90]]
    sin = _cs2(_salida(perfil_terreno=perfil))
    assert not sin.cumple
    assert sin.paso.veredicto.tipo is TipoDeVeredicto.NO_CUMPLE
    bordos = dict(altura_sobre_fondo_m=Y_FIJADO + 0.20, ancho_corona_m=0.60,
                  talud_exterior_HV=2.0)
    con = _cs2(_salida(perfil_terreno=perfil, bordos=bordos))
    assert con.cumple and con.paso.veredicto.tipo is TipoDeVeredicto.CUMPLE
    # Con la corona justo sobre el agua cabe y falta el borde libre: aviso.
    raso = _cs2(_salida(perfil_terreno=perfil,
                        bordos={**bordos, "altura_sobre_fondo_m":
                                Y_FIJADO + 0.05}))
    assert raso.cumple
    assert raso.paso.veredicto.tipo is TipoDeVeredicto.INDICADOR


ZONA = dict(tipo="embalse_de_obra", documento="informe de la obra X",
            fecha="2026-12-09", metodo="cota de entrada + HW de diseño")


def test_la_zona_inundada_declarada_solo_excusa_lo_que_ya_esta_bajo_el_agua():
    """
    Fondo de 14.00 a 13.80, y_n = Y_FIJADO, terreno a 0.10 m sobre el fondo:
    con el agua de la zona sobre todo el canal (14.00 + y_n + 0.01) es aviso;
    si solo alcanza la mitad de abajo, la boca sigue sin contener el agua: NO
    CUMPLE. Y CS5 no deja que el TW de la obra quede bajo esa agua.
    """
    perfil = [[0.0, 14.10], [40.0, 13.90]]
    ahogado = 14.00 + Y_FIJADO + 0.01
    v = _cs2(_salida(perfil_terreno=perfil,
                     zona_inundada={**ZONA, "cota_agua_msnm": ahogado}),
             tw=ahogado)
    assert v.cumple and v.paso.veredicto.tipo is TipoDeVeredicto.INDICADOR
    assert "informe de la obra X" in v.paso.veredicto.explicacion
    a_medias = 13.90 + Y_FIJADO
    canal = _salida(perfil_terreno=perfil,
                    zona_inundada={**ZONA, "cota_agua_msnm": a_medias})
    assert not _cs2(canal).cumple
    # El TW de la obra bajo el agua de la zona: CS5 no cumple.
    tol = ca.valor("desajuste_empalme_canal_m")
    alto = _salida(zona_inundada={**ZONA, "cota_agua_msnm": 14.80})
    bajo_el_agua = MC.disenar_canal(
        canal=alto, Q=_q_caso(), id_punto="T", cota_obra_msnm=14.00,
        tw_obra_msnm=14.80 - 2 * tol)
    assert not _verif(bajo_el_agua, "CS5").cumple


def test_talud_mas_empinado_que_la_tabla_304_10_no_cumple():
    # Arenas bajo 5 m: «2:1» (H:V).
    r = MC.disenar_canal(canal=_canal(talud_HV=1.5), Q=_q_caso(),
                         id_punto="T", cota_obra_msnm=15.00)
    assert not _verif(r, "CE3").cumple
    assert _verif(MC.disenar_canal(canal=_canal(), Q=_q_caso(), id_punto="T",
                                   cota_obra_msnm=15.00), "CE3").cumple


def test_la_celda_con_asterisco_es_metodo_no_evaluable():
    # Arenas de 5 a 10 m: «*», banquetas o estudio de estabilidad.
    hondo = _canal(perfil_terreno=[[0.0, 21.0], [40.0, 21.0]])
    with pytest.raises(MetodoNoEvaluableError):
        MC.disenar_canal(canal=hondo, Q=_q_caso(), id_punto="T",
                         cota_obra_msnm=15.00)


def test_el_canal_que_no_empalma_con_la_boca_no_cumple():
    tol = ca.valor("desajuste_empalme_canal_m")
    bien = MC.disenar_canal(canal=_canal(), Q=_q_caso(), id_punto="T",
                            cota_obra_msnm=15.00 + tol / 2)
    mal = MC.disenar_canal(canal=_canal(), Q=_q_caso(), id_punto="T",
                           cota_obra_msnm=15.00 + 2 * tol)
    assert _verif(bien, "CE4").cumple
    assert not _verif(mal, "CE4").cumple


def _salida(**cambios):
    base = dict(cota_fondo_inicio_msnm=14.00, cota_fondo_fin_msnm=13.80,
                perfil_terreno=[[0.0, 15.0], [40.0, 14.8]])
    base.update(cambios)
    return _canal(extremo="salida", **base)


def test_el_tw_de_la_obra_bajo_el_nivel_del_canal_no_cumple():
    canal = _salida()
    r = MC.disenar_canal(canal=canal, Q=_q_caso(), id_punto="T",
                         cota_obra_msnm=14.00, tw_obra_msnm=14.00 + 0.10)
    nivel = 14.00 + max(r.y_n, r.y_c)
    v = _verif(r, "CS5")
    assert v.valor_admisible == pytest.approx(nivel, rel=TOL_REL)
    assert not v.cumple
    alto = MC.disenar_canal(canal=canal, Q=_q_caso(), id_punto="T",
                            cota_obra_msnm=14.00, tw_obra_msnm=nivel + 0.3)
    assert _verif(alto, "CS5").paso.veredicto.tipo is \
        TipoDeVeredicto.INDICADOR
    igual = MC.disenar_canal(canal=canal, Q=_q_caso(), id_punto="T",
                             cota_obra_msnm=14.00, tw_obra_msnm=nivel)
    assert _verif(igual, "CS5").paso.veredicto.tipo is TipoDeVeredicto.CUMPLE


def test_el_receptor_alto_gobierna_el_nivel_de_un_canal_subcritico():
    canal = _salida(cota_agua_fin_msnm=14.80)
    r = MC.disenar_canal(canal=canal, Q=_q_caso(), id_punto="T",
                         cota_obra_msnm=14.00, tw_obra_msnm=14.80)
    assert r.y_n >= r.y_c
    assert _verif(r, "CS5").valor_admisible == pytest.approx(
        14.80, rel=REL_TRANSPORTE)


# ===========================================================================
# El metrado, en forma cerrada
# ===========================================================================

def test_el_volumen_del_corte_es_la_integral_a_mano():
    """d(s) de 0.30 a 1.10 m (terreno 15.50 -> 16.10, fondo 15.20 ->
    15.00): V = b·L·(d0 + d1)/2 + z·(d1^3 - d0^3)/(3·d')."""
    r = MC.disenar_canal(canal=_canal(), Q=_q_caso(), id_punto="T",
                         cota_obra_msnm=15.00)
    d0, d1 = CP["volumen"]["d0"], CP["volumen"]["d1"]
    pendiente_d = (d1 - d0) / L_CASO
    V = B * L_CASO * (d0 + d1) / 2 + Z * (d1 ** 3 - d0 ** 3) / (3 * pendiente_d)
    assert V == pytest.approx(CP["volumen"]["V"], rel=TOL_REL)
    renglones = M12.renglones_canal(r)
    por_partida = {x.partida: x for x in renglones}
    assert set(por_partida) == {"208.A", "209.A"}
    assert por_partida["208.A"].cantidad == pytest.approx(V, rel=TOL_REL)
    assert por_partida["209.A"].cantidad == pytest.approx(V, rel=TOL_REL)
    assert por_partida["208.A"].unidad == "m3"


def test_los_bordos_se_miden_y_se_hacen_con_el_corte():
    """
    Canal de salida de 40 m, d = 0.20 m constante (terreno a 0.20 m sobre el
    fondo), bordos de H = 0.50 m, c = 0.60 m y talud exterior 2: h = 0.30 m,
    V_bordos = 40·2·(0.60·0.30 + (Z + 2)/2·0.30²); el corte, 40·(B·0.20 +
    Z·0.20²), va entero a ellos: no queda excedente.
    """
    canal = _salida(perfil_terreno=[[0.0, 14.20], [40.0, 14.00]],
                    bordos=dict(altura_sobre_fondo_m=0.50, ancho_corona_m=0.60,
                                talud_exterior_HV=2.0))
    r = MC.disenar_canal(canal=canal, Q=_q_caso(), id_punto="T",
                         cota_obra_msnm=14.00, tw_obra_msnm=14.00 + Y_FIJADO)
    V = 40 * 2 * (0.60 * 0.30 + (Z + 2.0) / 2 * 0.30 ** 2)
    corte = 40 * (B * 0.20 + Z * 0.20 ** 2)
    assert corte < V
    por_partida = {x.partida: x for x in M12.renglones_canal(r)}
    assert por_partida["205.A"].cantidad == pytest.approx(V, rel=TOL_REL)
    assert por_partida["208.A"].cantidad == pytest.approx(corte, rel=TOL_REL)
    assert por_partida["209.A"].cantidad == pytest.approx(0.0, abs=TOL_REL)
    assert dict(por_partida["205.A"].desglose)["de prestamo lateral (m3)"] \
        == pytest.approx(V - corte, rel=TOL_REL)


def test_el_lecho_sobre_el_terreno_se_rellena_dentro_de_los_bordos():
    """
    El fondo a 0.10 m SOBRE el terreno: entre los dos bordos (h = 0.60 m)
    queda el lecho, B·0.10 - Z·0.10² por metro.
    """
    canal = _salida(perfil_terreno=[[0.0, 13.90], [40.0, 13.70]],
                    bordos=dict(altura_sobre_fondo_m=0.50, ancho_corona_m=0.60,
                                talud_exterior_HV=2.0))
    r = MC.disenar_canal(canal=canal, Q=_q_caso(), id_punto="T",
                         cota_obra_msnm=14.00, tw_obra_msnm=14.00 + Y_FIJADO)
    V = 40 * (2 * (0.60 * 0.60 + (Z + 2.0) / 2 * 0.60 ** 2)
              + B * 0.10 - Z * 0.10 ** 2)
    renglon = next(x for x in M12.renglones_canal(r) if x.partida == "205.A")
    assert renglon.cantidad == pytest.approx(V, rel=TOL_REL)


def test_la_integral_por_tramos_parte_en_los_cortes_y_es_exacta():
    """`M12.integral_por_tramos` integra f(d(s)) con d lineal por tramos;
    con un quiebre de f en d = 0 (max(d, 0)²) tiene que partir el tramo
    donde d cruza el cero, y en cada pedazo Simpson es exacto."""
    perfil = ((0.0, -1.0), (4.0, 3.0))        # d = s - 1
    def f(d):
        return max(d, 0.0) ** 2
    # ∫ de 1 a 4 de (s - 1)² ds = 27/3 = 9
    assert M12.integral_por_tramos(perfil, f, cortes=(0.0,)) ==         pytest.approx(9.0, rel=TOL_REL)
    sin_cortar = M12.integral_por_tramos(perfil, f)
    assert abs(sin_cortar - 9.0) > TOL_TIRANTE   # sin partir no es exacta


def test_el_revestimiento_se_mide_por_metro_con_su_area_y_sobrecorte():
    """Canal empinado (revestido) con el terreno siempre sobre y_n + BL: la
    altura revestida es y_n + BL en todo el canal."""
    bruto = _bruto(cota_fondo_inicio_msnm=16.20, cota_fondo_fin_msnm=15.00,
                   perfil_terreno=[[0.0, 17.50], [40.0, 16.30]])
    del bruto["revestimiento"]
    canal = MC.validar_canal(bruto, extremo="entrada", clave="k")
    r = MC.disenar_canal(canal=canal, Q=_q_caso(), id_punto="T",
                         cota_obra_msnm=15.00)
    assert r.revestimiento == "concreto"
    h = r.y_n + ca.valor("borde_libre_canal_excavado_m")
    assert r.altura_revestimiento_m == pytest.approx(h, rel=TOL_REL)
    e = ESPESOR_REVESTIMIENTO_CUNETA_M
    A_rev = L_CASO * (B + 2 * h * math.sqrt(1 + Z ** 2))
    d = 1.30                      # profundidad constante
    V = L_CASO * (B * d + Z * d ** 2) + e * A_rev
    por_partida = {x.partida: x for x in M12.renglones_canal(r)}
    assert por_partida["510.A"].cantidad == pytest.approx(
        L_CASO, rel=REL_TRANSPORTE)
    assert por_partida["510.A"].unidad == "m"
    assert dict(por_partida["510.A"].desglose)["area revestida (m2)"] == \
        pytest.approx(A_rev, rel=TOL_REL)
    assert por_partida["208.A"].cantidad == pytest.approx(V, rel=TOL_REL)


def test_cada_paso_lleva_su_fundamento():
    """Los ocho fundamentos del canal, leidos en los pasos que emite (los
    declara inalcanzables `tests/test_memoria_sustentada.py`: el fixture de
    la memoria no tiene canal)."""
    entrada = MC.disenar_canal(canal=_canal(), Q=_q_caso(), id_punto="T",
                               cota_obra_msnm=15.00)
    salida = MC.disenar_canal(canal=_salida(), Q=_q_caso(), id_punto="T",
                              cota_obra_msnm=14.00, tw_obra_msnm=14.60)
    revestido = MC.disenar_canal(
        canal=_canal(revestimiento="concreto"), Q=_q_caso(), id_punto="T",
        cota_obra_msnm=15.00)
    fundamentos = {p.fundamento_id for r in (entrada, salida)
                   for p in r.pasos}
    rapida = _con_rapida(_q_caso())
    fundamentos |= {v.paso.fundamento_id for r in (entrada, salida, rapida)
                    for v in r.verificaciones}
    fundamentos |= {x.paso.fundamento_id
                    for x in M12.renglones_canal(revestido)}
    assert fundamentos == {"F7K.TIRANTES", "F7K.VELOCIDAD",
                           "F7K.BORDE_LIBRE", "F7K.TALUD", "F7K.EMPALME",
                           "F7K.NIVEL_SALIDA", "F7K.LLEGADA", "F7K.RAPIDA",
                           "F11.CANAL"}
    assert {x.partida for x in M12.renglones_canal(revestido)} ==         {"208.A", "209.A", "510.A"}


# ===========================================================================
# --- aud3 (cierre) --- La rapida con bloques (HEC-14 num. 7.3)
# ===========================================================================

def _rapida(**cambios):
    """De la cresta del canal (fondo 13.80) a 11.00, a 2H:1V, en un talud
    paralelo a la losa."""
    base = dict(ancho_m=1.0, talud_HV=2.0, cota_entrega_msnm=11.00,
                perfil_terreno=[[0.0, 13.80], [8.0, 9.80]],
                espesor_concreto_m=0.20, profundidad_dentellon_m=0.60,
                receptor="dren de prueba")
    base.update(cambios)
    return base


def _con_rapida(Q, canal=None, **cambios):
    return MC.disenar_canal(
        canal=_salida(rapida=_rapida(**cambios), **(canal or {})), Q=Q,
        id_punto="T", cota_obra_msnm=14.00, tw_obra_msnm=14.60)


def test_la_rapida_reproduce_el_ejemplo_de_hec_14():
    """
    HEC-14, ejemplo SI del num. 7.3 (pags. impresas 7-34 y 7-35): Q = 2.8
    m3/s, B = 1.2 m, losa a 3H:1V -> q = 2.33, Vc = 2.84, V = 0.95 m/s, yc =
    0.82, H = 0.66 m, desnivel entre filas 0.59, muro 1.98 m.
    """
    canal = _salida(rapida=_rapida(ancho_m=1.2, talud_HV=3.0,
                                   cota_entrega_msnm=8.0,
                                   perfil_terreno=[[0.0, 13.8], [30.0, 4.0]]))
    r = MC.disenar_rapida(canal=canal, Q=2.8, y_n=1.20, V=0.5, id_punto="T")
    impreso = dict(q=2.33, V_c=2.84, V_pie=0.95, y_c=0.82,
                   altura_bloque_m=0.66, altura_muro_m=1.98)
    for campo, valor in impreso.items():
        assert getattr(r, campo) == pytest.approx(
            valor, abs=ABS_DOS_DECIMALES), campo
    assert r.separacion_filas_m / math.sqrt(10) == pytest.approx(
        0.59, abs=ABS_DOS_DECIMALES)


def test_la_cresta_conserva_el_tirante_normal_y_el_pie_queda_enterrado():
    """
    Bernoulli con critico en la cresta y 0.5·Δhv de entrada (USBR 6-3 (c)):
    cresta = 13.80 + y_n + V²/2g - 1.5·yc - 0.5·(Vc² - V²)/2g. La ultima fila
    de bloques queda entera bajo la entrega y la anterior no.
    """
    Q = _q_caso()
    d = _con_rapida(Q)
    r, q = d.rapida, Q / 1.0
    yc = (q ** 2 / G) ** (1 / 3)
    vc = (q * G) ** (1 / 3)
    hv, hvc = d.V ** 2 / (2 * G), vc ** 2 / (2 * G)
    assert r.cota_cresta_msnm == pytest.approx(
        13.80 + d.y_n + hv - 1.5 * yc - 0.5 * (hvc - hv), rel=TOL_REL)
    assert 0.8 * yc <= r.altura_bloque_m <= 0.9 * yc
    h_fila = 0.89 * r.altura_bloque_m
    primera = min(h_fila, 12 * 0.0254)          # 12 in (USBR 6-3 (d)(3))
    alto = r.altura_bloque_m * 2 / math.sqrt(5)
    tope = [r.cota_cresta_msnm - primera - h_fila * k + alto
            for k in range(r.n_filas)]
    assert tope[-1] <= 11.00 < tope[-2]
    assert r.cota_pie_msnm == pytest.approx(
        r.cota_cresta_msnm - primera - h_fila * r.n_filas, rel=TOL_REL)
    assert _verif(d, "CS6").cumple and _verif(d, "CS7").cumple
    assert any("29338" in a for a in d.avisos)


@pytest.mark.parametrize("cambio", [
    {"talud_HV": 1.5}, {"talud_HV": 4.5, "perfil_terreno":
                        [[0.0, 13.8], [30.0, 9.8]]}, {"ancho_m": 0.20}])
def test_la_rapida_fuera_de_los_limites_de_hec_14_no_cumple(cambio):
    d = _con_rapida(_q_caso() / 4, **cambio)
    assert not _verif(d, "CS6").cumple


@pytest.mark.parametrize("q, cumple", [(1.10, True), (1.25, False)])
def test_la_rapida_angosta_entrega_mas_rapido_que_la_admisible(q, cumple):
    """V = (q·g)^(1/3)/3 con el terreno de arena fina: 0.75 m/s lo pasa q =
    (3·0.75)³/9.81 = 1.16 m2/s."""
    d = _con_rapida(_q_caso(),
                    canal=dict(tipo_terreno="arena_fina_no_coloidal"),
                    ancho_m=_q_caso() / q,
                    perfil_terreno=[[0.0, 13.8], [14.0, 6.8]])
    assert _verif(d, "CS7").cumple is cumple


def test_el_metrado_de_la_rapida():
    """
    W = 1.00 + 2·0.20 = 1.40 m. Losa 0.20·1.40·(L_emb + L_losa); muros
    2·0.20·(h_emb·L_emb + h_m·L_losa); bloques N·0.50·H·(tope + H/4). El
    terreno, paralelo a la losa, esta (13.80 - cresta) sobre ella: el corte
    es 1.40·L·(13.80 - cresta + 0.20·sqrt(5)/2).
    """
    d = _con_rapida(_q_caso())
    r = d.rapida
    criterios = {"clase_concreto_losa_entrega": "C",
                 "incremento_acero_por_despiece": 0.10}
    for clave, valor in criterios.items():
        ca.establecer_valor_dinamico(clave, valor)
    try:
        renglones = M12.renglones_rapida(d, armado_minimo_de_losa(
            elemento="rapida", posicion="losa", espesor=0.20, ancho=1.40))
        with pytest.raises(DatoFaltanteError, match="armado minimo"):
            M12.renglones_rapida(d, None)
        losa = M12.concreto_de_la_losa()[0]
    finally:
        for clave in criterios:
            ca.quitar_valor_dinamico(clave)
    concreto = renglones[0]
    partes = dict(concreto.desglose)
    assert partes["losa"] == pytest.approx(
        0.20 * 1.40 * (r.longitud_embocadura_m + r.longitud_losa_m),
        rel=TOL_REL)
    assert partes["bloques"] == pytest.approx(
        r.n_filas * 0.50 * r.altura_bloque_m
        * (r.tope_bloque_m + r.altura_bloque_m / 4), rel=TOL_REL)
    assert concreto.cantidad == pytest.approx(sum(partes.values()),
                                              rel=TOL_REL)
    assert concreto.partida.startswith("503")
    # El concreto es el de la losa de entrega, con su contraste.
    assert concreto.descripcion == losa.descripcion
    por = {x.partida: x for x in renglones}
    assert set(por) >= {"504.A", "511.A", ""}
    assert por["511.A"].cantidad == pytest.approx(
        2 * r.altura_muro_m * (r.longitud_losa_m + r.altura_muro_m),
        rel=TOL_REL)
    corte = 1.40 * r.longitud_planta_m * (
        13.80 - r.cota_cresta_msnm + 0.20 * math.sqrt(5) / 2)
    valores = {m.simbolo: m.valor for x in renglones if x.partida in
               ("501.C", "501.D") for m in x.paso.sustitucion}
    assert valores["corte"] == pytest.approx(corte, rel=TOL_REL)


@pytest.mark.parametrize("extremo, rapida", [
    ("entrada", _rapida()),
    ("salida", {"ancho_m": 1.0}),
    ("salida", _rapida(ancho_m=0)),
    ("salida", _rapida(cota_entrega_msnm=15.10)),
    ("salida", _rapida(perfil_terreno=[[1.0, 13.8], [8.0, 9.8]])),
    ("salida", _rapida(receptor=" ")),
    ("salida", 3.0),
])
def test_la_puerta_rechaza_la_rapida_mal_declarada(extremo, rapida):
    with pytest.raises(DatoInvalidoError):
        MC.validar_canal(_bruto(rapida=rapida), extremo=extremo, clave="k")


def test_el_perfil_de_la_rapida_llega_hasta_el_pie():
    with pytest.raises(DatoInvalidoError, match="hasta el pie"):
        _con_rapida(_q_caso(), perfil_terreno=[[0.0, 13.8], [2.0, 12.8]])


# ===========================================================================
# --- aud3 (cierre) --- El enrase del enrocado de salida con el terreno
# ===========================================================================

def test_el_enrase_se_valida_en_la_puerta():
    bueno = {"cota_fin_msnm": 10.2, "fuente": "topografia",
             "perfil_terreno": [[0.0, 10.5], [6.0, 10.2]]}
    e = MC.validar_enrase(bueno, clave="enrase_enrocado_salida")
    assert e.perfil_terreno == pytest.approx(
        [(0.0, 10.5), (6.0, 10.2)], rel=REL_TRANSPORTE)
    for malo in ({**bueno, "fuente": " "}, {**bueno, "cota_fin_msnm": None},
                 {**bueno, "perfil_terreno": [[1.0, 10.5], [6.0, 10.2]]},
                 {**bueno, "otra": 1}, 10.2):
        with pytest.raises(DatoInvalidoError):
            MC.validar_enrase(malo, clave="enrase_enrocado_salida")


# ===========================================================================
# La puerta
# ===========================================================================

@pytest.mark.parametrize("cambio", [
    {"longitud_m": 0.0},
    {"ancho_fondo_m": 0.0, "talud_HV": 0.0},
    {"cota_fondo_inicio_msnm": 14.9},                 # contrapendiente
    {"perfil_terreno": [[0.0, 15.5], [30.0, 16.0]]},  # no llega a L
    {"perfil_terreno": [[0.0, 15.5], [0.0, 16.0], [40.0, 16.1]]},
    {"tipo_terreno": "arcilla"},
    {"regimen_flujo": "estacional"},
    {"material_corte": "suelo"},
    {"revestimiento": "piedra"},
    {"cota_agua_fin_msnm": 15.5},                     # solo en la salida
    {"sobra": 1},
    {"longitud_m": True},
])
def test_la_puerta_rechaza_el_canal_mal_declarado(cambio):
    with pytest.raises(DatoInvalidoError):
        MC.validar_canal(_bruto(**cambio), extremo="entrada", clave="k")


@pytest.mark.parametrize("extremo, cambio", [
    ("salida", {"bordos": {"altura_sobre_fondo_m": 0.5}}),
    ("salida", {"bordos": {"altura_sobre_fondo_m": 0.5, "ancho_corona_m": 0,
                           "talud_exterior_HV": 2}}),
    ("salida", {"bordos": 0.5}),
    ("salida", {"zona_inundada": {**ZONA, "cota_agua_msnm": 10.0}}),
    ("salida", {"zona_inundada": {**ZONA, "cota_agua_msnm": 16.0,
                                  "documento": " "}}),
    ("salida", {"zona_inundada": {**ZONA, "cota_agua_msnm": 16.0,
                                  "tipo": "laguna"}}),
    ("entrada", {"zona_inundada": {**ZONA, "cota_agua_msnm": 16.0}}),
])
def test_la_puerta_rechaza_los_bordos_y_la_zona_mal_declarados(extremo,
                                                              cambio):
    with pytest.raises(DatoInvalidoError):
        MC.validar_canal(_bruto(**cambio), extremo=extremo, clave="k")


def test_la_puerta_rechaza_el_canal_incompleto():
    bruto = _bruto()
    del bruto["perfil_terreno"]
    with pytest.raises(DatoInvalidoError):
        MC.validar_canal(bruto, extremo="entrada", clave="k")


def test_la_puerta_del_servicio_valida_el_canal():
    dato = servicio._dato_externo("canal_salida_del_punto",
                                  _bruto(cota_fondo_inicio_msnm=14.0,
                                         cota_fondo_fin_msnm=13.8),
                                  "prueba")
    assert dato.valor.extremo == "salida"
    with pytest.raises(DatoInvalidoError):
        servicio._dato_externo("canal_entrada_del_punto", {"x": 1}, "prueba")


# ===========================================================================
# El servicio: sin la clave nada cambia; con ella, el canal se comprueba
# ===========================================================================

EXTERNOS_BASE = dict(luz_m=3.0, L_hidraulico_m=120.0, TW_m=None,
                     longitud_m=None, categoria_tr=None)
EXTERNOS_POR_PUNTO = {"C-01": {"Q_m3s": 0.65, "S_conducto": 0.004}}
PUNTO = "A-01"


def _correr(canales_del_punto=None):
    externos = cli.cargar_datos_externos(None, dict(EXTERNOS_BASE))
    for id_punto, datos in EXTERNOS_POR_PUNTO.items():
        externos.por_punto.setdefault(id_punto, {}).update(
            {clave: cli.DatoDeclarado(clave, valor, "datos del expediente")
             for clave, valor in datos.items()})
    for clave, bruto in (canales_del_punto or {}).items():
        externos.por_punto.setdefault(PUNTO, {})[clave] = \
            servicio._dato_externo(clave, bruto, "prueba")
    informe = cli.correr(CSV_PERFIL, externos, alcance=cli.ALCANCE_PERFIL)
    return {p.punto.id: p for p in informe.puntos}


@pytest.fixture(scope="module")
def corridas():
    base = _correr()
    g = base[PUNTO].geometria
    assert g is not None, "el punto de prueba tiene que llegar a 7.B"
    ce, cs = g.cota_entrada.valor, g.cota_salida
    canales = {
        "canal_entrada_del_punto": _bruto(
            cota_fondo_inicio_msnm=ce + 0.20, cota_fondo_fin_msnm=ce,
            perfil_terreno=[[0.0, ce + 1.0], [40.0, ce + 1.2]]),
        "canal_salida_del_punto": _bruto(
            cota_fondo_inicio_msnm=cs, cota_fondo_fin_msnm=cs - 0.20,
            perfil_terreno=[[0.0, cs + 1.0], [40.0, cs + 0.6]]),
    }
    return base, _correr(canales)


def _fuera_del_canal(informe):
    return [(fase, v.codigo, v.estado) for fase, v in informe.verificaciones()
            if fase != servicio.FASE_CANALES]


def test_sin_la_clave_no_hay_canal(corridas):
    base, _ = corridas
    for informe in base.values():
        assert informe.canales == ()
        assert not any(f == servicio.FASE_CANALES
                       for f, _ in informe.verificaciones())


def test_con_la_clave_el_canal_se_comprueba_y_la_obra_no_cambia(corridas):
    base, con = corridas
    p = con[PUNTO]
    assert [c.canal.extremo for c in p.canales] == ["entrada", "salida"]
    codigos = {v.codigo for f, v in p.verificaciones()
               if f == servicio.FASE_CANALES}
    assert codigos == {"CE1", "CE2", "CE3", "CE4", "CE5",
                       "CS1", "CS2", "CS3", "CS4", "CS5"}
    assert next(v for f, v in p.verificaciones() if v.codigo == "CE4").cumple
    assert next(v for f, v in p.verificaciones() if v.codigo == "CS4").cumple
    # La obra es la misma: el canal no mueve ninguna otra verificacion.
    assert _fuera_del_canal(p) == _fuera_del_canal(base[PUNTO])
    assert p.resultado.seccion == base[PUNTO].resultado.seccion
    for id_punto, informe in base.items():
        if id_punto != PUNTO:
            assert _fuera_del_canal(con[id_punto]) == \
                _fuera_del_canal(informe)


def test_el_json_lleva_el_canal_solo_en_el_punto_que_lo_declara(corridas):
    base, con = corridas
    assert "canales" not in cli._punto_json(base[PUNTO])
    canales = cli._punto_json(con[PUNTO])["canales"]
    assert [c["extremo"] for c in canales] == ["entrada", "salida"]
    assert canales[0]["y_n_m"] > 0
