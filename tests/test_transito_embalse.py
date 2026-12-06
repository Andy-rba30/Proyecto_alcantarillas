"""
tests/test_transito_embalse.py
==============================
ALMACENAMIENTO-TERRAPLEN (2026-12-06; ficha TPE-01): con el criterio
'almacenamiento_aguas_arriba' = «transito_por_embalse» [A], el pico del
racional se transita por el embalse que el terraplen forma al pie de la
entrada y la seccion se elige con el caudal que sale.

Lo que se prueba, pieza por pieza:

  1. el hietograma de bloques alternos (MC_HHD num. 3.10.1): la lluvia total
     es la de la curva en Td, el bloque mayor va al centro y los demas
     alternan a derecha e izquierda;
  2. el hidrograma unitario triangular del SCS (num. 3.12.3.2 a): volumen de
     1 mm sobre la cuenca, pico en Tp, recesion de 1.67·Tp;
  3. el hidrograma de entrada: volumen C·P(Td)·A, y el pico contra el de
     HEC-HMS (corrida C de la validacion) en las cuencas de la iteracion 16;
  4. la indicacion de almacenamiento (HEC-22 Ec. 10.45): sin almacenamiento
     el embalse deja pasar la entrada; con almacenamiento conserva la masa y
     baja el pico;
  5. el limite: un embalse que sube por encima de la cota de afectacion, o
     de la curva, no aprovecha la reduccion;
  6. MD: cada escalon se dimensiona con el caudal que sale CON ESA SECCION, y
     el resultado aceptado lleva su transito; sin transito, nada cambia;
  7. la curva cota-volumen se valida al cargar;
  8. el criterio: valor de archivo «sin_almacenamiento» y ventana cerrada.
"""

import math

import pytest

from src import criterios_adoptados as ca
from src.modelos import (ALMACENAMIENTO_SIN, ALMACENAMIENTO_TRANSITO,
                         METODOS_ALMACENAMIENTO, ORIGEN_CAUDAL_CALCULADO,
                         CaudalDeDiseno, CurvaCotaVolumen, DatoFaltanteError,
                         DatoInvalidoError,
                         HidrogramaDeEntrada, TipoMaterial, TransitoPorEmbalse)
from src.modulos import MH_hidrologia as MH
from src.modulos import MD
from tests.apoyo.aproximacion import ABS_CERO, REL_TRANSPORTE
from src.modulos.M2_material import catalogo, siguiente_seccion

# ---------------------------------------------------------------------------
# Datos de la iteracion 16 (DATOS DEL PROYECTO): la lluvia de diseño y las
# cuencas de `docs/validacion_hms.md` §3 (rama validacion-hms), con el pico
# de la corrida C de HEC-HMS 4.12 (§5.2).
# ---------------------------------------------------------------------------
P24_TR35_MM = 93.816
TR_ANIOS = 35
CUENCAS_ITER16 = {
    #         C     A (km2)    Tc (min)  Q app   Q HMS corrida C
    "0+200": (0.30, 0.011156, 8.52, 0.170, 0.180),
    "1+100": (0.30, 0.322969, 51.20, 1.357, 1.443),
    "E-10": (0.55, 0.372656, 88.34, 1.994, 2.038),
    "3+660": (0.50, 0.199375, 61.59, 1.231, 1.295),
    "4+080": (0.30, 0.021562, 3.52, 0.491, 0.607),
}
# El hidrograma triangular del Manual contra el adimensional curvilineo de
# HMS (PRF 484): mismo volumen, pico algo menor. Medido: −1.8 % a −2.7 %.
REL_PICO_CONTRA_HMS = 0.05
REL_VOLUMEN = 1e-9
# Dos caminos del mismo calculo en float (la formula y su despeje, el
# transito y lo que MD recibe): solo los separa el redondeo.
REL_CALCULO = 1e-9
# El 2.08 de la Ec. 3.38 es el redondeo de 1/(3.6·1.335): el factor del
# hidrograma triangular queda a milesimas de 1.
ABS_FACTOR_2_08 = 5e-3
# Casi sin embalse la salida sigue a la entrada: su pico queda a pocos
# por ciento del de entrada (el paso de 1 min recorta la punta).
REL_SALIDA_SIGUE_A_LA_ENTRADA = 0.05
# La carga con TW de 0+200 es el TW sobre el fondo de entrada a un
# centimetro: M4 con TW suma la perdida del conducto.
ABS_HW_CON_TW_M = 0.01

# 0+200: las primeras filas de su curva cota-volumen (rama validacion-hms,
# tests/fixtures/hms/curvas_cota_volumen.csv; SUPERFICIE_FINAL.tif), el
# conducto vigente (Ø 0.90 de concreto, L 31.92 m, S 0.29 %, fondo 11.990) y
# la cota de afectacion de los datos externos de la iteracion 16.
CURVA_0200 = CurvaCotaVolumen(
    cotas_msnm=(11.99, 12.04, 12.09, 12.14, 12.19, 12.24, 12.29, 12.34,
                12.39, 12.44, 12.49, 12.54),
    volumenes_m3=(471.2, 665.1, 889.3, 1122.5, 1376.0, 1652.7, 1940.4,
                  2241.6, 2555.6, 2885.9, 3226.2, 3578.3),
    trazabilidad="curvas_cota_volumen.py, rama validacion-hms (W0, lado de "
                 "entrada, SUPERFICIE_FINAL.tif)",
    fecha="2026-12-05")
COTA_ENTRADA_0200 = 11.990
COTA_AFECTACION_0200 = 12.336
L_0200, S_0200 = 31.92, 0.0029
TW_0200 = 0.283           # el TW de 0+200 en la iteracion 16 (Sec. 1.3)


def _caudal(id_cuenca: str) -> CaudalDeDiseno:
    C, A, tc, Q, _ = CUENCAS_ITER16[id_cuenca]
    return CaudalDeDiseno(Q_m3s=Q, origen=ORIGEN_CAUDAL_CALCULADO,
                          leyenda="calculado", TR_anios=TR_ANIOS,
                          area_km2=A, tc_min=tc, C=C, P24_TR_mm=P24_TR35_MM)


def _hidrograma_sintetico(caudales, paso_s=60.0) -> HidrogramaDeEntrada:
    pico = max(caudales)
    return HidrogramaDeEntrada(
        paso_s=paso_s, caudales_m3s=tuple(caudales), Q_pico_m3s=pico,
        t_pico_min=caudales.index(pico) * paso_s / 60,
        volumen_m3=sum(caudales) * paso_s, tc_min=10.0)


def _triangulo(pico=1.0, sube=10, baja=20):
    return ([pico * k / sube for k in range(sube)]
            + [pico * (baja - k) / baja for k in range(baja + 1)] + [0.0] * 5)


def _transitar(hidrograma, curva, *, carga, cota_af=100.0,
               Q_racional=None, carga_con_tw=None,
               TW=0.0) -> TransitoPorEmbalse:
    """Sin `carga_con_tw`, la carga con TW es la misma de descarga libre."""
    return MH.transitar_por_embalse(
        hidrograma, curva=curva, cota_entrada_msnm=curva.cotas_msnm[0],
        origen_cota_entrada="prueba", cota_afectacion_msnm=cota_af,
        origen_cota_afectacion="prueba",
        Q_racional_m3s=(hidrograma.Q_pico_m3s if Q_racional is None
                        else Q_racional),
        carga=carga, carga_con_tw=carga_con_tw or carga, TW_m=TW,
        seccion="Ø 0.90 de prueba", id_punto="T-01")


# ===========================================================================
# 1 - El hietograma de bloques alternos
# ===========================================================================

def test_el_bloque_mayor_va_al_centro_y_los_demas_alternan():
    assert MH._posiciones_alternas(6) == (3, 4, 2, 5, 1, 0)
    assert MH._posiciones_alternas(5) == (2, 3, 1, 4, 0)
    assert sorted(MH._posiciones_alternas(1440)) == list(range(1440))


def test_el_hietograma_suma_la_lluvia_de_la_curva_en_td():
    bloques, P_td = MH.hietograma_bloques_alternos(
        P24_mm=P24_TR35_MM, TR=TR_ANIOS, paso_min=1.0, n_bloques=1440,
        relacion=MH.RELACION_DICK_PESCHKE)
    assert P_td == pytest.approx(P24_TR35_MM, rel=REL_VOLUMEN)
    assert sum(bloques) == pytest.approx(P_td, rel=REL_VOLUMEN)
    centro = 720
    assert max(bloques) == bloques[centro]
    # Dick y Peschke: el primer bloque es P(1 min) y el segundo P(2) − P(1).
    assert bloques[centro] == pytest.approx(
        MH.precipitacion_dick_peschke_mm(P24_mm=P24_TR35_MM, d_min=1.0), rel=REL_CALCULO)
    assert bloques[centro + 1] > bloques[centro - 1] > bloques[centro + 2]


# ===========================================================================
# 2 - El hidrograma unitario triangular del SCS
# ===========================================================================

def test_el_hidrograma_unitario_suma_un_milimetro_y_sigue_la_37_y_la_38():
    A, tc, D = 0.322969, 51.20, 1.0
    u, tri = MH.hidrograma_unitario_triangular(area_km2=A, tc_min=tc, D_min=D)
    assert tri["tp_min"] == pytest.approx(0.6 * tc, rel=REL_CALCULO)
    assert tri["Tp_min"] == pytest.approx(D / 2 + 0.6 * tc, rel=REL_CALCULO)
    assert tri["tb_min"] == pytest.approx(2.67 * tri["Tp_min"], rel=REL_CALCULO)
    assert tri["qp_m3s_mm"] == pytest.approx(
        2.08 * A / (tri["Tp_min"] / 60) / 10, rel=REL_CALCULO)
    assert sum(u) * D * 60 == pytest.approx(A * 1000, rel=REL_VOLUMEN)
    # El 2.08 es el redondeo de 1/(3.6·1.335): el factor queda a milesimas.
    assert tri["factor"] == pytest.approx(1.0, abs=ABS_FACTOR_2_08)
    i_pico = max(range(len(u)), key=u.__getitem__)
    assert abs(i_pico * D - tri["Tp_min"]) <= D


# ===========================================================================
# 3 - El hidrograma de entrada, contra HEC-HMS
# ===========================================================================

@pytest.mark.parametrize("id_cuenca", sorted(CUENCAS_ITER16))
def test_el_hidrograma_de_entrada_tiene_el_volumen_del_racional_y_el_pico_de_hms(
        id_cuenca):
    C, A, _, Q_app, Q_hms = CUENCAS_ITER16[id_cuenca]
    h = MH.hidrograma_de_entrada(_caudal(id_cuenca), id_punto=id_cuenca)
    assert h.volumen_m3 == pytest.approx(C * P24_TR35_MM * A * 1000,
                                         rel=REL_VOLUMEN)
    assert h.Q_pico_m3s == pytest.approx(Q_hms, rel=REL_PICO_CONTRA_HMS)
    # El pico NO se escala al del racional: sale por encima.
    assert h.Q_pico_m3s > Q_app
    assert h.pasos[0].codigo == MH.CODIGO_HIDROGRAMA


def test_con_tc_menor_que_la_duracion_minima_el_hidrograma_lo_avisa():
    h = MH.hidrograma_de_entrada(_caudal("4+080"), id_punto="4+080")
    assert len(h.avisos) == 1 and "mal resuelto" in h.avisos[0]
    assert MH.hidrograma_de_entrada(_caudal("0+200")).avisos == ()


def test_un_caudal_declarado_no_tiene_hidrograma():
    declarado = CaudalDeDiseno(Q_m3s=0.5, origen="declarado", leyenda="x")
    with pytest.raises(DatoFaltanteError) as exc:
        MH.hidrograma_de_entrada(declarado, id_punto="X")
    assert "CALCULADO" in str(exc.value.detalle)


# ===========================================================================
# 4 - La indicacion de almacenamiento (HEC-22 Ec. 10.45)
# ===========================================================================

def test_sin_almacenamiento_el_embalse_deja_pasar_la_entrada():
    entrada = _triangulo()
    plana = CurvaCotaVolumen((10.0, 11.0, 12.0), (0.0, 0.0, 0.0), "plana")
    t = _transitar(_hidrograma_sintetico(entrada), plana,
                   carga=lambda q: 0.5 * q)
    assert t.Q_salida_pico_m3s == pytest.approx(max(entrada), rel=REL_TRANSPORTE)
    assert t.volumen_maximo_m3 == pytest.approx(0.0, abs=ABS_CERO)
    assert t.reduccion == pytest.approx(0.0, abs=ABS_CERO)


def test_el_transito_conserva_la_masa():
    entrada = _triangulo(pico=2.0)
    tabla_Q = [0.0, 0.5, 1.0, 1.5, 2.0, 2.5]
    tabla_S = [0.0, 300.0, 700.0, 1200.0, 1800.0, 2500.0]
    O_max, S_max, _ = MH._puls(entrada, 60.0, tabla_Q, tabla_S)
    # Recorriendo el transito entero, entrada − salida = almacenado al final.
    indicacion = [2 * s / 60 + o for s, o in zip(tabla_S, tabla_Q)]
    S1 = O1 = 0.0
    salida = [0.0]
    for n in range(len(entrada) - 1):
        derecha = entrada[n] + entrada[n + 1] + 2 * S1 / 60 - O1
        O1 = MH._interpolar(derecha, indicacion, tabla_Q)
        S1 = (derecha - O1) * 60 / 2
        salida.append(O1)
    entra = sum((a + b) / 2 * 60 for a, b in zip(entrada, entrada[1:]))
    sale = sum((a + b) / 2 * 60 for a, b in zip(salida, salida[1:]))
    assert entra - sale == pytest.approx(S1, rel=REL_VOLUMEN)
    assert 0 < O_max < max(entrada)
    assert S_max > 0


def test_mas_volumen_atenua_mas():
    entrada = _triangulo(pico=1.0)
    hidrograma = _hidrograma_sintetico(entrada)
    picos = []
    for ancho in (100.0, 1000.0, 10000.0):
        curva = CurvaCotaVolumen((10.0, 12.0), (0.0, 2 * ancho), "prisma")
        picos.append(_transitar(hidrograma, curva,
                                carga=lambda q: 1.0 * q).Q_salida_pico_m3s)
    assert picos[0] > picos[1] > picos[2]


# ===========================================================================
# 5 - El limite: la cota de afectacion y el techo de la curva
# ===========================================================================

def test_una_reduccion_que_inunda_sobre_la_cota_de_afectacion_no_se_aprovecha():
    hidrograma = _hidrograma_sintetico(_triangulo(pico=1.0))
    curva = CurvaCotaVolumen((10.0, 12.0), (0.0, 2000.0), "prisma")
    libre = _transitar(hidrograma, curva, carga=lambda q: q, cota_af=100.0)
    assert libre.se_aprovecha and libre.reduccion > 0
    cota_max = libre.cota_maxima_msnm
    corto = _transitar(hidrograma, curva, carga=lambda q: q,
                       cota_af=cota_max - 0.01)
    assert not corto.se_aprovecha
    assert corto.Q_adoptado_m3s == corto.Q_racional_m3s
    assert "cota de afectacion" in corto.motivo
    assert any("cota de afectacion" in a for a in corto.avisos)


def test_si_el_agua_pasa_del_techo_de_la_curva_no_hay_reduccion():
    hidrograma = _hidrograma_sintetico(_triangulo(pico=1.0))
    baja = CurvaCotaVolumen((10.0, 10.2), (0.0, 50.0), "bajita")
    t = _transitar(hidrograma, baja, carga=lambda q: q)
    assert not t.se_aprovecha and t.Q_salida_pico_m3s is None
    assert t.Q_adoptado_m3s == t.Q_racional_m3s
    assert "techo de la curva" in t.motivo


def test_el_adoptado_nunca_pasa_del_racional():
    """El pico del hidrograma sale sobre el racional: sin almacenamiento,
    manda el racional (el transito solo puede bajar el caudal)."""
    entrada = _triangulo(pico=1.1)
    plana = CurvaCotaVolumen((10.0, 12.0), (0.0, 0.0), "plana")
    t = _transitar(_hidrograma_sintetico(entrada), plana, carga=lambda q: q,
                   Q_racional=1.0)
    assert t.Q_salida_pico_m3s == pytest.approx(1.1, rel=REL_CALCULO)
    assert t.Q_adoptado_m3s == pytest.approx(1.0, rel=REL_TRANSPORTE)
    assert t.se_aprovecha
    assert "manda el racional" in t.motivo


def test_casi_sin_almacenamiento_el_transito_no_se_sale_de_la_tabla():
    """
    Iteracion 16, E-03 y 1+680 (sin almacenamiento en HEC-HMS): con la
    curva de descarga hasta el pico de entrada, la salida que sigue a la
    entrada pedia un segundo miembro de casi 2·I_max y el transito «pasaba
    del techo» sin que el agua pasara de ninguno. Con la tabla hasta el
    doble del pico eso no ocurre, y manda el racional.
    """
    entrada = _triangulo(pico=1.0, sube=3, baja=6)
    poca = CurvaCotaVolumen((10.0, 13.0), (0.0, 3.0), "casi nada")
    t = _transitar(_hidrograma_sintetico(entrada), poca, carga=lambda q: q,
                   Q_racional=0.9)
    assert t.Q_salida_pico_m3s is not None
    assert t.Q_salida_pico_m3s == pytest.approx(
        1.0, rel=REL_SALIDA_SIGUE_A_LA_ENTRADA)
    assert t.se_aprovecha
    assert t.Q_adoptado_m3s == pytest.approx(0.9, rel=REL_TRANSPORTE)
    assert "manda el racional" in t.motivo


def test_la_curva_de_descarga_llega_al_doble_del_pico_o_al_techo():
    curva = CurvaCotaVolumen((10.0, 11.0), (0.0, 1000.0), "x")
    alta = MH._curva_de_descarga(carga=lambda q: 0.1 * q, Q_pico=1.0,
                                 cota_entrada_msnm=10.0, curva=curva,
                                 V_fondo=0.0, seccion="x")
    assert alta.Q[-1] == pytest.approx(2.0, rel=REL_CALCULO) and alta.techo == ""
    assert len(alta.Q) == MH.PUNTOS_CURVA_DESCARGA_TRANSITO + 1
    # HW = q: el techo (1 m sobre el fondo) se alcanza con 1 m3/s, y el
    # ultimo punto es ese, interpolado.
    corta = MH._curva_de_descarga(carga=lambda q: q, Q_pico=1.0,
                                  cota_entrada_msnm=10.0, curva=curva,
                                  V_fondo=0.0, seccion="x")
    assert corta.Q[-1] == pytest.approx(1.0, rel=REL_CALCULO)
    assert corta.HW_m4[-1] == pytest.approx(1.0, rel=REL_CALCULO)
    assert corta.S[-1] == pytest.approx(1000.0, rel=REL_CALCULO)
    assert "techo de la curva" in corta.techo


def _carga_con_piso(q):
    """La forma de M4 con el piso de 'hw_entrada_fuera_de_rango': H_c (que
    crece con q^(2/3)) hasta q = 0.3 y la ecuacion de entrada, menor, desde
    ahi."""
    return 0.6 * q ** (2 / 3) if q < 0.3 else 0.5 * q


def test_si_m4_baja_al_subir_el_caudal_se_toman_las_envolventes():
    curva = CurvaCotaVolumen((10.0, 12.0), (0.0, 2000.0), "x")
    d = MH._curva_de_descarga(carga=_carga_con_piso, Q_pico=1.0,
                              cota_entrada_msnm=10.0, curva=curva,
                              V_fondo=0.0, seccion="x")
    pares = list(zip(d.HW_inferior, d.HW_m4, d.HW_superior))
    assert all(i <= m <= s for i, m, s in pares)
    assert all(a <= b for a, b in zip(d.HW_inferior, d.HW_inferior[1:]))
    assert all(a <= b for a, b in zip(d.HW_superior, d.HW_superior[1:]))
    assert d.bajada_m == pytest.approx(
        max(hw for q, hw in zip(d.Q, d.HW_m4) if q < 0.3)
        - min(hw for q, hw in zip(d.Q, d.HW_m4) if q >= 0.3), rel=REL_CALCULO)
    # El transito sigue: con la inferior, y avisandolo.
    t = _transitar(_hidrograma_sintetico(_triangulo(pico=1.0)), curva,
                   carga=_carga_con_piso)
    assert t.Q_salida_pico_m3s is not None
    assert any("envolvente inferior" in a for a in t.avisos)


def test_la_cota_maxima_se_lee_en_la_envolvente_superior():
    """Con la salida en la zona del piso, la cota es la del piso (la mayor
    carga de M4 hasta ese caudal), no la de la ecuacion."""
    curva = CurvaCotaVolumen((10.0, 12.0), (0.0, 4000.0), "ancha")
    t = _transitar(_hidrograma_sintetico(_triangulo(pico=0.8)), curva,
                   carga=_carga_con_piso)
    O_max = t.Q_salida_pico_m3s
    assert 0.3 < O_max < 0.5            # en la zona donde M4 bajo
    d = MH._curva_de_descarga(carga=_carga_con_piso, Q_pico=0.8,
                              cota_entrada_msnm=10.0, curva=curva,
                              V_fondo=0.0, seccion="x")
    assert t.HW_maximo_m == pytest.approx(
        MH._interpolar(O_max, d.Q, d.HW_superior), rel=REL_CALCULO)
    assert t.HW_maximo_m > _carga_con_piso(O_max) + 0.02
    assert t.cota_maxima_msnm == pytest.approx(10.0 + t.HW_maximo_m, rel=REL_CALCULO)


def test_la_curva_tiene_que_cubrir_el_fondo_de_entrada():
    hidrograma = _hidrograma_sintetico(_triangulo())
    curva = CurvaCotaVolumen((10.0, 12.0), (0.0, 100.0), "x")
    with pytest.raises(DatoInvalidoError):
        MH.transitar_por_embalse(
            hidrograma, curva=curva, cota_entrada_msnm=9.5,
            origen_cota_entrada="x", cota_afectacion_msnm=20.0,
            origen_cota_afectacion="x", Q_racional_m3s=1.0,
            carga=lambda q: q, carga_con_tw=lambda q: q, TW_m=0.0,
            seccion="x")


def test_la_puerta_del_servicio_exige_la_curva_desde_el_fondo_hasta_encima():
    """`exigir_curva_sobre_el_fondo` es la que el servicio llama antes del
    bucle de MD: vale con el fondo dentro de la curva (o en su primera cota)
    y se detiene con el fondo debajo de ella o en su techo."""
    curva = CurvaCotaVolumen((10.0, 12.0), (0.0, 100.0), "x")
    for fondo in (10.0, 11.0):
        MH.exigir_curva_sobre_el_fondo(curva, cota_entrada_msnm=fondo,
                                       origen_cota_entrada="CSV")
    for fondo in (9.5, 12.0, 12.5):
        with pytest.raises(DatoInvalidoError, match="fondo de entrada"):
            MH.exigir_curva_sobre_el_fondo(curva, cota_entrada_msnm=fondo,
                                           origen_cota_entrada="CSV",
                                           id_punto="A-01")


# ===========================================================================
# 5b - 0+200 con su curva, su conducto (M4) y su cota: contra HEC-HMS
# ===========================================================================

def test_0200_con_su_conducto_reduce_como_en_hms():
    """
    HEC-HMS 4.12, corrida C (§6.2 de la validacion): 0.180 → 0.005 m3/s
    (97 %), HW maximo 0.06 m. Con el hidrograma triangular y la curva de
    descarga de M4 en descarga libre la app tiene que reducir del mismo
    orden y quedarse bajo la cota de afectacion.
    """
    material = catalogo(TipoMaterial.CONCRETO_REFORZADO)
    seccion = siguiente_seccion(material)
    assert seccion.altura == pytest.approx(0.90, rel=REL_CALCULO)
    carga = MD._carga_en_descarga_libre(seccion, material, S=S_0200,
                                        L=L_0200)
    con_tw = MD._carga_con_tw(seccion, material, S=S_0200, L=L_0200,
                              TW=TW_0200)
    t = MH.transitar_por_embalse(
        MH.hidrograma_de_entrada(_caudal("0+200")), curva=CURVA_0200,
        cota_entrada_msnm=COTA_ENTRADA_0200, origen_cota_entrada="CSV",
        cota_afectacion_msnm=COTA_AFECTACION_0200,
        origen_cota_afectacion="datos externos", Q_racional_m3s=0.170,
        carga=carga, carga_con_tw=con_tw, TW_m=TW_0200,
        seccion=seccion.etiqueta(), id_punto="0+200")
    assert t.se_aprovecha
    assert t.reduccion > 0.90
    # Con el TW del punto (0.283 m sobre el fondo de salida, 0.09 m mas
    # abajo que el de entrada) el embalse queda al menos al nivel del
    # receptor: esa carga manda sobre la de descarga libre, y aun asi la
    # cota no llega a la de afectacion.
    assert t.HW_con_tw_m == pytest.approx(TW_0200 - 0.091, abs=ABS_HW_CON_TW_M)
    assert t.HW_maximo_m == t.HW_con_tw_m
    assert t.cota_maxima_msnm < COTA_AFECTACION_0200
    assert [p.codigo for p in t.pasos] == [MH.CODIGO_HIDROGRAMA,
                                           MH.CODIGO_TRANSITO]


# ===========================================================================
# 6 - MD: cada escalon con su caudal transitado
# ===========================================================================

def _punto_0200():
    from tests.test_MD import _punto
    return _punto(id="0+200", Q_m3s=0.170, S_cauce=S_0200)


def _todo_cumple(*, punto, material, seccion, resultado):
    from tests.test_MD import _verificacion
    return (_verificacion(True),)


class _TransitoQueAnota:
    """Un transito de prueba: reduce a la mitad y anota con que seccion."""

    def __init__(self):
        self.secciones = []

    def __call__(self, seccion, material, carga, carga_con_tw, Q_racional):
        # el Q con que MD corre
        assert Q_racional == pytest.approx(0.170, rel=REL_TRANSPORTE)
        self.secciones.append(seccion.etiqueta())
        assert carga(0.05) is not None      # la curva de descarga es de M4
        # con TW la carga no baja de la de descarga libre
        assert carga_con_tw(0.05) >= carga(0.05)
        return TransitoPorEmbalse(
            Q_racional_m3s=0.170, Q_entrada_pico_m3s=0.18,
            Q_salida_pico_m3s=0.085, Q_adoptado_m3s=0.085, se_aprovecha=True,
            motivo="", cota_entrada_msnm=11.99, cota_afectacion_msnm=12.3,
            cota_maxima_msnm=12.1, HW_maximo_m=0.11, volumen_maximo_m3=200.0,
            volumen_entrada_m3=314.0, t_pico_entrada_min=726.0,
            t_pico_salida_min=740.0, seccion=seccion.etiqueta())


def test_md_dimensiona_cada_escalon_con_el_caudal_transitado():
    transito = _TransitoQueAnota()
    resultado, motivo = MD.disenar_material(
        _punto_0200(), catalogo(TipoMaterial.CONCRETO_REFORZADO), Q=0.170,
        S=S_0200, L=L_0200, TW=0.0, verificar=_todo_cumple,
        transitar=transito)
    assert motivo == ""
    assert transito.secciones == [resultado.seccion.etiqueta()]
    assert resultado.resultado_hidraulico.Q == pytest.approx(0.085, rel=REL_CALCULO)
    assert resultado.transito is not None
    assert resultado.transito.Q_adoptado_m3s == pytest.approx(0.085, rel=REL_CALCULO)


def test_sin_transito_md_es_el_de_siempre():
    resultado, _ = MD.disenar_material(
        _punto_0200(), catalogo(TipoMaterial.CONCRETO_REFORZADO), Q=0.170,
        S=S_0200, L=L_0200, TW=0.0, verificar=_todo_cumple)
    assert resultado.transito is None
    assert resultado.resultado_hidraulico.Q == pytest.approx(0.170, rel=REL_CALCULO)


# ===========================================================================
# 7 - La curva cota-volumen se valida al cargar
# ===========================================================================

BUENA = {"cotas_msnm": [10.0, 10.5, 11.0], "volumenes_m3": [0, 10, 40],
         "trazabilidad": "MDT SUPERFICIE_FINAL", "fecha": "2026-12-05"}


def test_la_curva_buena_se_carga_tal_cual():
    curva = MH.validar_curva_cota_volumen(BUENA, "prueba")
    assert curva.cotas_msnm == pytest.approx((10.0, 10.5, 11.0),
                                             rel=REL_TRANSPORTE)
    assert curva.volumenes_m3 == pytest.approx((0.0, 10.0, 40.0),
                                               rel=REL_TRANSPORTE)


@pytest.mark.parametrize("cambio", [
    {"cotas_msnm": [10.0, 10.0, 11.0]},            # no estrictamente creciente
    {"volumenes_m3": [0, 20, 10]},                 # volumen que baja
    {"volumenes_m3": [0, 10]},                     # largos distintos
    {"trazabilidad": "  "},                        # un [S] sin trazabilidad
    {"cotas_msnm": [10.0, "x", 11.0]},             # no numero
    {"cotas_msnm": [10.0, math.inf, 11.0]},        # no finito
    {"extra": 1},                                  # campo desconocido
])
def test_la_curva_mala_no_se_carga(cambio):
    with pytest.raises(DatoInvalidoError):
        MH.validar_curva_cota_volumen({**BUENA, **cambio}, "prueba")


def test_la_curva_sin_trazabilidad_no_se_carga():
    sin = {k: v for k, v in BUENA.items() if k != "trazabilidad"}
    with pytest.raises(DatoInvalidoError):
        MH.validar_curva_cota_volumen(sin)


# ===========================================================================
# 8 - Los criterios
# ===========================================================================

def test_el_valor_de_archivo_es_el_de_siempre_y_la_ventana_es_cerrada():
    c = ca.criterio(MH.CRITERIO_ALMACENAMIENTO)
    assert c.valor == ALMACENAMIENTO_SIN
    assert c.etiqueta == "A"
    assert tuple(c.sensibilidad) == METODOS_ALMACENAMIENTO
    assert MH.metodo_de_almacenamiento() == ALMACENAMIENTO_SIN
    ca.establecer_valor_dinamico(MH.CRITERIO_ALMACENAMIENTO,
                                 ALMACENAMIENTO_TRANSITO)
    try:
        assert MH.metodo_de_almacenamiento() == ALMACENAMIENTO_TRANSITO
    finally:
        ca.quitar_valor_dinamico(MH.CRITERIO_ALMACENAMIENTO)
    with pytest.raises(ValueError):
        ca.establecer_valor_dinamico(MH.CRITERIO_ALMACENAMIENTO, "otro")


def test_el_hietograma_de_archivo_es_el_de_la_validacion_con_hms():
    c = ca.criterio(MH.CRITERIO_HIETOGRAMA_TRANSITO)
    assert c.valor == pytest.approx({"paso_min": 1.0, "duracion_h": 24.0},
                                    rel=REL_TRANSPORTE)
    assert MH._parametros_del_hietograma() == pytest.approx(
        (1.0, 24.0, 1440), rel=REL_TRANSPORTE)


def test_la_forma_del_hidrograma_no_cuenta_como_reduccion_del_embalse():
    """
    1+680 de la iteracion 16: el pico del hidrograma (1.127 m3/s) sale bajo
    el racional (1.137) y no hay almacenamiento. min(O_max, Q_racional)
    habria dado 0.9 % de «reduccion» que no es del embalse: la salida se
    refiere al racional con O_max/I_max y manda el racional.
    """
    entrada = _triangulo(pico=1.0, sube=3, baja=6)
    plana = CurvaCotaVolumen((10.0, 12.0), (0.0, 0.0), "plana")
    t = _transitar(_hidrograma_sintetico(entrada), plana, carga=lambda q: q,
                   Q_racional=1.01)
    assert t.Q_salida_pico_m3s == pytest.approx(1.0, rel=REL_CALCULO)
    assert t.Q_adoptado_m3s == pytest.approx(1.01, rel=REL_TRANSPORTE)
    assert t.reduccion == pytest.approx(0.0, abs=ABS_CERO)
    assert "referido al racional" in t.motivo
    # Con almacenamiento, la proporcion se aplica al racional.
    con = CurvaCotaVolumen((10.0, 12.0), (0.0, 2000.0), "prisma")
    t = _transitar(_hidrograma_sintetico(entrada), con, carga=lambda q: q,
                   Q_racional=1.01)
    assert t.Q_adoptado_m3s == pytest.approx(
        t.Q_salida_pico_m3s * 1.01 / 1.0, rel=REL_CALCULO)


def test_un_caudal_que_m4_no_resuelve_se_salta_y_se_avisa():
    """Cerca del cruce y_n = y_c el paso directo del perfil de M4 puede
    lanzar LimiteNumericoError en un caudal y no en sus vecinos: la curva lo
    salta, interpola y lo dice."""
    from src.modelos import LimiteNumericoError
    malos = set()

    def carga(q):
        if 0.40 < q < 0.45:
            malos.add(q)
            raise LimiteNumericoError("dx", valor=q, motivo="prueba")
        return q

    curva = CurvaCotaVolumen((10.0, 12.0), (0.0, 2000.0), "x")
    d = MH._curva_de_descarga(carga=carga, Q_pico=1.0,
                              cota_entrada_msnm=10.0, curva=curva,
                              V_fondo=0.0, seccion="x")
    assert malos and set(d.sin_resolver) == malos
    assert not malos & set(d.Q) and d.techo == ""
    t = _transitar(_hidrograma_sintetico(_triangulo(pico=1.0)), curva,
                   carga=carga)
    assert any("no resolvio" in a for a in t.avisos)


def test_si_m4_no_resuelve_los_de_arriba_la_curva_termina_y_lo_dice():
    from src.modelos import LimiteNumericoError

    def carga(q):
        if q > 1.5:
            raise LimiteNumericoError("dx", valor=q, motivo="prueba")
        return 0.5 * q

    curva = CurvaCotaVolumen((10.0, 12.0), (0.0, 2000.0), "x")
    d = MH._curva_de_descarga(carga=carga, Q_pico=1.0,
                              cota_entrada_msnm=10.0, curva=curva,
                              V_fondo=0.0, seccion="x")
    assert d.Q[-1] <= 1.5 and "no resolvio los caudales mas altos" in d.techo


def test_el_conjugado_de_un_tirante_casi_critico_es_el_critico():
    """M3: con y_n a 3e-5 m de y_c (Ø 0.90, S = 0.004, Q = 0.1134 m3/s) la
    tabla del primer momento da M(y_c) > M(y_n) por ruido, y el brentq se
    caia con ValueError. El conjugado es el propio critico."""
    from src.modulos.M3_hidraulica import resolver_manning, _MomentoDelBarril
    from src.modulos.M4_control import tirante_critico
    material = catalogo(TipoMaterial.CONCRETO_REFORZADO)
    seccion = siguiente_seccion(material)
    Q = 0.11341279413000718
    y_n = resolver_manning(seccion=seccion, Q=Q, S=0.004,
                           material=material).geometria.y
    y_c = tirante_critico(Q, seccion).y_c
    assert 0 < y_c - y_n < 1e-4
    assert _MomentoDelBarril(Q, seccion).conjugado(y_n, y_c) == y_c


# ===========================================================================
# 9 - Correcciones de la auditoria en frio
# ===========================================================================

def _transitador_real(curva, *, cota_af=13.0, caudal="0+200"):
    """El transito de verdad, como lo arma el servicio, para MD."""
    hidrograma = MH.hidrograma_de_entrada(_caudal(caudal))

    def transitar(seccion, material, carga, carga_con_tw, Q_racional):
        return MH.transitar_por_embalse(
            hidrograma, curva=curva, cota_entrada_msnm=curva.cotas_msnm[0],
            origen_cota_entrada="prueba", cota_afectacion_msnm=cota_af,
            origen_cota_afectacion="prueba", Q_racional_m3s=Q_racional,
            carga=carga, carga_con_tw=carga_con_tw, TW_m=0.0,
            seccion=seccion.etiqueta(), id_punto="0+200")
    return transitar


def test_un_embalse_casi_nulo_no_descarta_el_material():
    """
    Auditoria (1): con una zanja de 2 m3 el Puls oscila y la salida pasa
    de la entrada. Eso no es un material «no evaluable»: no hay reduccion,
    manda el racional y la obra se dimensiona como sin transito.
    """
    zanja = CurvaCotaVolumen((11.99, 13.99), (0.0, 2.0), "zanja")
    resultado, motivo = MD.disenar_material(
        _punto_0200(), catalogo(TipoMaterial.CONCRETO_REFORZADO), Q=0.170,
        S=S_0200, L=L_0200, TW=0.0, verificar=_todo_cumple,
        transitar=_transitador_real(zanja))
    assert motivo == "" and resultado.seccion.altura == pytest.approx(0.90, rel=REL_CALCULO)
    assert resultado.resultado_hidraulico.Q == pytest.approx(0.170, rel=REL_CALCULO)
    assert resultado.transito.Q_adoptado_m3s == pytest.approx(
        0.170, rel=REL_TRANSPORTE)


def test_la_cota_de_afectacion_se_juzga_tambien_con_el_tw():
    """
    Auditoria (3): la descarga libre da la cota MAS BAJA. Con el TW la
    carga sube; si con ella el embalse pasa la cota de afectacion, la
    reduccion no vale aunque en descarga libre quedara por debajo.
    """
    hidrograma = _hidrograma_sintetico(_triangulo(pico=1.0))
    curva = CurvaCotaVolumen((10.0, 12.0), (0.0, 2000.0), "prisma")
    libre = _transitar(hidrograma, curva, carga=lambda q: 0.5 * q)
    assert libre.se_aprovecha and libre.reduccion > 0
    cota_af = libre.cota_maxima_msnm + 0.05
    con_tw = _transitar(hidrograma, curva, carga=lambda q: 0.5 * q,
                        carga_con_tw=lambda q: 0.5 * q + 0.30, TW=0.40,
                        cota_af=cota_af)
    assert not con_tw.se_aprovecha
    assert con_tw.Q_adoptado_m3s == con_tw.Q_racional_m3s
    assert con_tw.HW_con_tw_m == pytest.approx(
        0.5 * libre.Q_adoptado_m3s + 0.30, rel=REL_CALCULO)
    assert "cota de afectacion" in con_tw.motivo


def test_con_descartar_los_caudales_chicos_que_m4_rechaza_se_saltan():
    """Auditoria (2): con 'hw_entrada_fuera_de_rango' = «descartar» y
    pendiente fuerte, M4 rechaza los caudales muy chicos
    (DisenoNoFactibleError); la curva los salta y el transito sigue."""
    from src.modelos import DisenoNoFactibleError

    def carga(q):
        if q < 0.05:
            raise DisenoNoFactibleError(motivo="HWi/D negativo")
        return 0.5 * q

    curva = CurvaCotaVolumen((10.0, 12.0), (0.0, 2000.0), "x")
    d = MH._curva_de_descarga(carga=carga, Q_pico=1.0,
                              cota_entrada_msnm=10.0, curva=curva,
                              V_fondo=0.0, seccion="x")
    assert d.sin_resolver and all(q < 0.05 for q in d.sin_resolver)
    t = _transitar(_hidrograma_sintetico(_triangulo(pico=1.0)), curva,
                   carga=carga)
    assert t.Q_salida_pico_m3s is not None


def test_un_criterio_sin_declarar_no_se_salta():
    from src.modelos import CriterioPendienteError

    def carga(q):
        raise CriterioPendienteError("hw_entrada_fuera_de_rango")

    curva = CurvaCotaVolumen((10.0, 12.0), (0.0, 2000.0), "x")
    with pytest.raises(CriterioPendienteError):
        MH._curva_de_descarga(carga=carga, Q_pico=1.0,
                              cota_entrada_msnm=10.0, curva=curva,
                              V_fondo=0.0, seccion="x")


def test_una_curva_cota_volumen_en_globales_se_rechaza(tmp_path):
    """Auditoria (4): la curva es del embalse de UNA obra."""
    import json
    from src import servicio
    ruta = tmp_path / "externos.json"
    ruta.write_text(json.dumps({"globales": {"curva_cota_volumen": BUENA}}),
                    encoding="utf-8")
    with pytest.raises(DatoInvalidoError):
        servicio.cargar_datos_externos(ruta, {})
    ruta.write_text(json.dumps({"puntos": {"A-01": {
        "curva_cota_volumen": BUENA}}}), encoding="utf-8")
    externos = servicio.cargar_datos_externos(ruta, {})
    assert externos.valor("A-01", "curva_cota_volumen").cotas_msnm[0] \
        == pytest.approx(10.0, rel=REL_TRANSPORTE)


def test_md_no_arrastra_el_transito_de_un_escalon_al_siguiente():
    """Auditoria (12): el primer escalon no aprovecha la reduccion y no
    cumple con el racional; el segundo si. El resultado lleva el transito
    del segundo, y cada escalon se juzgo con su propio caudal."""
    from tests.test_MD import _verificacion
    vistos = []

    def transitar(seccion, material, carga, carga_con_tw, Q_racional):
        primero = not vistos
        Q = Q_racional if primero else 0.085
        vistos.append(seccion.etiqueta())
        return TransitoPorEmbalse(
            Q_racional_m3s=Q_racional, Q_entrada_pico_m3s=0.18,
            Q_salida_pico_m3s=0.085, Q_adoptado_m3s=Q,
            se_aprovecha=not primero, motivo="cota" if primero else "",
            cota_entrada_msnm=11.99, cota_afectacion_msnm=12.3,
            cota_maxima_msnm=12.1, HW_maximo_m=0.11, volumen_maximo_m3=200.0,
            volumen_entrada_m3=314.0, t_pico_entrada_min=726.0,
            t_pico_salida_min=740.0, seccion=seccion.etiqueta())

    def verificar(*, punto, material, seccion, resultado):
        return (_verificacion(resultado.Q < 0.1),)

    resultado, _ = MD.disenar_material(
        _punto_0200(), catalogo(TipoMaterial.CONCRETO_REFORZADO), Q=0.170,
        S=S_0200, L=L_0200, TW=0.0, verificar=verificar,
        transitar=transitar)
    assert len(vistos) == 2
    assert resultado.seccion.etiqueta() == vistos[1]
    assert resultado.transito.seccion == vistos[1]
    assert resultado.resultado_hidraulico.Q == pytest.approx(0.085, rel=REL_CALCULO)


def test_la_tormenta_no_pasa_de_24_horas():
    """Auditoria (8): la puerta de declaracion la rechaza por la ventana del
    criterio; `_parametros_del_hietograma` lo repite como segunda linea."""
    with pytest.raises(ValueError):
        ca.establecer_valor_dinamico(MH.CRITERIO_HIETOGRAMA_TRANSITO,
                                     {"paso_min": 1.0, "duracion_h": 48.0})
    assert MH.DURACION_MAXIMA_HIETOGRAMA_H == pytest.approx(24.0, rel=REL_CALCULO)


def test_el_conjugado_lejos_del_critico_no_se_disimula():
    """Auditoria (10): el atajo del conjugado casi critico vale solo a un
    pelo de y_c; con un y_c que no es el de y1, se lanza."""
    from src.modelos import LimiteNumericoError
    from src.modulos.M3_hidraulica import _MomentoDelBarril
    seccion = siguiente_seccion(catalogo(TipoMaterial.CONCRETO_REFORZADO))
    momento = _MomentoDelBarril(0.01, seccion)
    with pytest.raises(LimiteNumericoError):
        momento.conjugado(0.05, 0.85)


# --- la puerta del servicio (`_transito_del_punto`) ---------------------------

class _Externos:
    def __init__(self, **por_clave):
        self._d = por_clave

    def valor(self, id_punto, clave):
        return self._d.get(clave)

    def dato(self, id_punto, clave):
        from types import SimpleNamespace
        return (None if clave not in self._d
                else SimpleNamespace(valor=self._d[clave], origen="prueba"))


def _informe(familia=None, caudal=None, caja=None):
    from types import SimpleNamespace
    from src.modelos import Familia, OpcionesDeObra
    return SimpleNamespace(
        punto_de_calculo=SimpleNamespace(
            id="0+200", familia=familia or Familia.A,
            opciones=OpcionesDeObra(caja_entrada=caja)),
        caudal=caudal if caudal is not None else _caudal("0+200"),
        avisos_de_almacenamiento=[], bloqueos=[],
        cota_entrada=SimpleNamespace(valor=COTA_ENTRADA_0200,
                                     procedencia="CSV"),
        tw=SimpleNamespace(valor=TW_0200))


@pytest.fixture
def transito_declarado():
    ca.establecer_valor_dinamico(MH.CRITERIO_ALMACENAMIENTO,
                                 ALMACENAMIENTO_TRANSITO)
    yield
    ca.quitar_valor_dinamico(MH.CRITERIO_ALMACENAMIENTO)


def test_el_servicio_bloquea_sin_cota_de_afectacion(transito_declarado):
    from src import servicio
    informe = _informe()
    salida = servicio._transito_del_punto(
        informe, _Externos(curva_cota_volumen=CURVA_0200), None)
    assert salida is servicio._SIN_DISENO
    assert informe.bloqueos and informe.bloqueos[0].tipo == "DatoFaltanteError"


def test_el_servicio_arma_el_transito_con_todo(transito_declarado):
    from src import servicio
    informe = _informe()
    transitar = servicio._transito_del_punto(
        informe, _Externos(curva_cota_volumen=CURVA_0200,
                           cota_afectacion_aguas_arriba_msnm=12.336), None)
    assert callable(transitar) and not informe.bloqueos


@pytest.mark.parametrize("caso", ["sin_curva", "declarado", "modificado",
                                  "caja"])
def test_el_servicio_avisa_y_no_transita(transito_declarado, caso):
    """
    Los casos en que el transito esta declarado y no se aplica: el pico del
    racional entra entero y el punto lo avisa. «caja» viene de la
    integracion con el paso 4: con caja de entrada el agua del embalse solo
    sale al pasar el borde de la caja, y esa curva de descarga no esta
    programada.
    """
    from src import servicio
    from src.modelos import ALIMENTACION_TERRENO, CajaEntrada
    externos = _Externos(curva_cota_volumen=CURVA_0200,
                         cota_afectacion_aguas_arriba_msnm=12.336)
    caudal, Q = None, None
    if caso == "sin_curva":
        externos = _Externos(cota_afectacion_aguas_arriba_msnm=12.336)
    elif caso == "declarado":
        Q = 0.170
    elif caso == "modificado":
        C, _, tc, Qr, _ = CUENCAS_ITER16["0+200"]
        caudal = CaudalDeDiseno(Q_m3s=Qr, origen=ORIGEN_CAUDAL_CALCULADO,
                                leyenda="calculado", TR_anios=TR_ANIOS,
                                area_km2=15.0, tc_min=tc, C=C,
                                P24_TR_mm=P24_TR35_MM)
    caja = (CajaEntrada(cota_borde=COTA_ENTRADA_0200 + 1.0,
                        ancho_interior_m=1.5, largo_interior_m=1.5,
                        alimentacion=ALIMENTACION_TERRENO, espesor_m=0.2)
            if caso == "caja" else None)
    informe = _informe(caudal=caudal, caja=caja)
    assert servicio._transito_del_punto(informe, externos, Q) is None
    assert len(informe.avisos_de_almacenamiento) == 1
    assert "no aplicado" in informe.avisos_de_almacenamiento[0]
    if caso == "caja":
        assert "caja de entrada" in informe.avisos_de_almacenamiento[0]


def test_sin_el_criterio_ni_se_lee_en_la_familia_b():
    from src import servicio
    from src.modelos import Familia
    informe = _informe(familia=Familia.B)
    assert servicio._transito_del_punto(informe, _Externos(), None) is None
    assert informe.avisos_de_almacenamiento == []


def test_el_json_y_la_memoria_llevan_el_transito():
    import cli
    from types import SimpleNamespace
    from src.modulos.M11_reporte.bloques_punto import _bloque_hidrologia
    from src.modulos.M11_reporte.trazas import TITULO_TRAZA_TRANSITO
    t = _transitar(_hidrograma_sintetico(_triangulo(pico=1.0)),
                   CurvaCotaVolumen((10.0, 12.0), (0.0, 2000.0), "prisma"),
                   carga=lambda q: 0.5 * q, Q_racional=0.9)
    j = cli._transito_json(t)
    assert j["Q_adoptado_m3s"] == pytest.approx(t.Q_adoptado_m3s, rel=REL_CALCULO)
    assert j["HW_con_tw_m"] == pytest.approx(t.HW_con_tw_m, rel=REL_CALCULO)
    assert j["pasos"] == [MH.CODIGO_TRANSITO]
    informe = SimpleNamespace(caudal=_caudal("0+200"),
                              resultado=SimpleNamespace(transito=t),
                              avisos_de_almacenamiento=["un aviso"])
    html = _bloque_hidrologia(informe)
    assert TITULO_TRAZA_TRANSITO in html and "un aviso" in html
    assert "Caudal de diseño con el transito por embalse" in html


def test_el_anticipo_avisa_la_cota_que_el_transito_pide(tmp_path,
                                                         transito_declarado):
    """Auditoria (5): con el transito declarado y la curva de la obra, la
    falta de la cota de afectacion DETIENE, y la Pestaña 1 lo anticipa a
    los dos alcances (a perfil V5 esta diferida y no la pediria)."""
    import csv
    import json
    from pathlib import Path
    from src import anticipo, servicio
    raiz = Path(__file__).resolve().parents[1]
    with (raiz / "tests" / "ejemplo_puntos.csv").open(
            encoding="utf-8", newline="") as fh:
        filas = list(csv.DictReader(fh))
    for fila in filas:
        if fila["id"] == "A-01":
            fila["Q_m3s"] = ""
    ruta_csv = tmp_path / "puntos.csv"
    with ruta_csv.open("w", encoding="utf-8", newline="") as fh:
        escritor = csv.DictWriter(fh, fieldnames=list(filas[0]))
        escritor.writeheader()
        escritor.writerows(filas)
    ruta_ext = tmp_path / "externos.json"
    ruta_ext.write_text(json.dumps({"puntos": {"A-01": {
        "curva_cota_volumen": {**BUENA, "cotas_msnm": [41.0, 42.0, 43.0]}}}}),
        encoding="utf-8")
    externos = servicio.cargar_datos_externos(ruta_ext, {})

    def faltas(alcance, ids):
        return [f for f in anticipo.datos_faltantes_por_punto(
                    ruta_csv, externos, alcance, ids_con_caudal_calculable=ids)
                if f.id_punto == "A-01"
                and f.dato == servicio.CLAVE_COTA_AFECTACION
                and f.etapa == servicio.ETAPA_TRANSITO]

    for alcance in (servicio.ALCANCE_PERFIL, servicio.ALCANCE_EXPEDIENTE):
        assert [f.detiene for f in faltas(alcance, frozenset({"A-01"}))] \
            == [True]
    # Con el caudal declarado no hay transito, y no se pide.
    assert faltas(servicio.ALCANCE_PERFIL, frozenset()) == []
