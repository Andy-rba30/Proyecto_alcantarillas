"""
tests/test_cortante_con_signo.py
================================
Ficha VE-EST-01 (validacion estructural contra SAP2000, PR #48): el cortante
de diseño V_u del portico del marco se suma CON SIGNO.

Antes, `M8._envolvente_de_la_combinacion` sumaba el |V| de cada caso de
carga por su factor, y el de la carga viva por su lado. En el mismo modelo,
SAP2000 suma con signo y la V_u de la app salia mas alta en las paredes,
hasta +84 % (D1, pared centro: 16.20 frente a 8.82 kN/m; la validacion lo
imprime como (SAP - app)/app = -46 %), y del 1 al 2 % en los bordes de las
losas, donde el cortante decide (D1, losa inferior: 258.23 frente a
252.43). Ahora cada combinacion suma Σ factor·V_caso con el V de cada caso
en los ejes locales del miembro, mas la carga viva en cada posicion de cada
vehiculo o ausente (patron nulo), y |V_u| es el mayor de esas sumas.

Tres oraculos:

  1. la ARITMETICA de la combinacion, con esfuerzos sinteticos: la suma con
     signo, el extremo de V min de la carga viva, la carga viva que no esta
     cuando empeora quitarla, y el empuje entero en el cortante (la
     reduccion de 3.11.7 es solo del momento positivo);
  2. el SIGNO del modelo: con una carga simetrica, los cortantes de los dos
     bordes de la losa son iguales y opuestos en los ejes locales (si el
     modelo devolviera |V| la suma con signo no seria posible);
  3. SAP2000 24.2.0 en el modelo igual a la app (corrida del 2026-12-05, PR
     #48, `tests/fixtures/validacion_estructural/corrida_sap2000.json` de la
     rama `validacion-estructural`): las 12 secciones de 1+100 y de D1,
     corridas en proceso con sus entradas de la iteracion 16
     (`tests/fixtures/validacion_estructural/obra_*`).

TOLERANCIAS, con nombre:
  REL_ARITMETICA  la combinacion sintetica: solo el redondeo de doble.
  REL_MODELO      el portico resuelto: la factorizacion LU deja ~1e-11
                  (la misma que REL_CERRADA de test_ve5_portico_marco.py).
  REL_SAP2000     el modelo igual a la app en SAP2000. El criterio de la
                  ficha es 0.5 % (`TOLERANCIA_MISMO_MODELO` del generador
                  del PR #48); medido, coincide hasta 2e-5, y 1e-4 deja el
                  margen de la exportacion del modelo (12 cifras) sin dejar
                  pasar una regresion del orden de los 0.5 %.

Antes de comparar con SAP2000 se comprueba que la obra sea la que corrio
SAP2000 (geometria, relleno, presion de tierra y casos de carga del modelo
exportado, `modelo_sap2000_*.json` de la misma rama): si cambian, el test
falla diciendo que la obra cambio, no que el cortante esta mal.
"""

import json
from pathlib import Path

import pytest

from src.modelos import GeometriaPortico
from src.modulos import M8_estructural as M8

RAIZ = Path(__file__).resolve().parents[1]
FIXTURES = RAIZ / "tests" / "fixtures" / "validacion_estructural"

REL_ARITMETICA = 1e-12
REL_MODELO = 1e-6
REL_SAP2000 = 1e-4

# Una seccion sintetica: (nombre, miembro, s, canto, descripcion, centro de
# la losa superior, cara exterior contra el suelo).
_SECCION = ("s", "m", 0.0, 0.30, "seccion de prueba", False, False)
_CENTRO_SUP = ("s", "m", 0.0, 0.30, "centro de la losa superior", True, False)


def _combo(factores, f_ll, reduce=False):
    return ("prueba", M8.ESTADO_RESISTENCIA, factores, f_ll, reduce)


def _cortante(combo, por_caso, ll, seccion=_SECCION):
    """(|V_u|, V_u con signo, donde esta la carga viva) de la seccion."""
    (fila,) = M8._envolvente_de_la_combinacion(
        combo, por_caso, ll, (seccion,)).values()
    return fila[2], fila[4], fila[5]


# ===========================================================================
# 1. La aritmetica de la combinacion
# ===========================================================================

def test_la_combinacion_suma_el_cortante_con_signo():
    """DC empuja el cortante hacia un lado y EH hacia el otro: se restan.
    V = 1.25·10 - 1.35·4 = 7.1; con la carga viva en su posicion de V max
    (+2): 7.1 + 1.75·2 = 10.6; en la de V min (-3): 7.1 - 5.25 = 1.85. La
    suma de los |V| (la regla de antes) daba 12.5 + 5.4 + 1.75·3 = 23.15."""
    por_caso = {M8.CASO_DC: {"s": (0.0, 10.0, 0.0)},
                M8.CASO_EH: {"s": (0.0, -4.0, 0.0)}}
    ll = {"s": (0.0, 0.0, 2.0, -3.0)}
    combo = _combo({M8.CASO_DC: 1.25, M8.CASO_EH: 1.35}, 1.75)
    V_u, V_signo, lectura = _cortante(combo, por_caso, ll)
    assert V_u == pytest.approx(1.25 * 10.0 - 1.35 * 4.0 + 1.75 * 2.0,
                                rel=REL_ARITMETICA)
    assert V_signo == pytest.approx(V_u, rel=REL_ARITMETICA)
    assert lectura == M8.LL_DEL_CORTANTE_EN_V_MAX


def test_gobierna_el_extremo_de_v_min_de_la_carga_viva():
    """Las permanentes dan +2 y la carga viva va de +1 a -6: el mayor |V| es
    el de V min, |2 - 1.75·6| = 8.5 (con V max seria 3.75 y sin carga viva,
    2). Una regla que solo mirara V max o la carga viva ausente daria 3.75."""
    por_caso = {M8.CASO_DC: {"s": (0.0, 2.0, 0.0)}}
    ll = {"s": (0.0, 0.0, 1.0, -6.0)}
    V_u, V_signo, lectura = _cortante(_combo({M8.CASO_DC: 1.0}, 1.75),
                                      por_caso, ll)
    assert V_u == pytest.approx(1.75 * 6.0 - 2.0, rel=REL_ARITMETICA)
    assert V_signo == pytest.approx(2.0 - 1.75 * 6.0, rel=REL_ARITMETICA)
    assert lectura == M8.LL_DEL_CORTANTE_EN_V_MIN


def test_la_carga_viva_puede_no_estar():
    """Si la carga viva solo puede llevar el cortante hacia el lado que lo
    reduce, la V_u es la de las cargas permanentes solas (el patron nulo):
    V = -1.35·10 = -13.5; con la carga viva (+4) seria |-13.5 + 7| = 6.5."""
    por_caso = {M8.CASO_EH: {"s": (0.0, -10.0, 0.0)}}
    ll = {"s": (0.0, 0.0, 4.0, 0.0)}
    V_u, _V, lectura = _cortante(_combo({M8.CASO_EH: 1.35}, 1.75),
                                 por_caso, ll)
    assert V_u == pytest.approx(1.35 * 10.0, rel=REL_ARITMETICA)
    assert lectura == M8.LL_DEL_CORTANTE_AUSENTE


def test_la_reduccion_de_3_11_7_no_toca_el_cortante():
    """En la combinacion de horizontal minimo, el centro de la losa superior
    reduce el EH al 50 % en el MOMENTO positivo (3.11.7), no en el cortante:
    V = 0.90·(-8) + 1.25·3 = -3.45 con el EH entero (con el reducido seria
    -0.15); el momento si baja: 0.45·(-2) + 1.25·5 = 5.35."""
    por_caso = {M8.CASO_EH: {"s": (-2.0, -8.0, 0.0)},
                M8.CASO_DC: {"s": (5.0, 3.0, 0.0)}}
    ll = {"s": (0.0, 0.0, 0.0, 0.0)}
    combo = _combo({M8.CASO_EH: 0.90, M8.CASO_DC: 1.25}, 0.0, reduce=True)
    V_u, V_signo, _l = _cortante(combo, por_caso, ll, _CENTRO_SUP)
    assert V_signo == pytest.approx(-0.90 * 8.0 + 1.25 * 3.0,
                                    rel=REL_ARITMETICA)
    (fila,) = M8._envolvente_de_la_combinacion(combo, por_caso, ll,
                                               (_CENTRO_SUP,)).values()
    assert fila[0] == pytest.approx(
        0.90 * M8._CN.REDUCCION_EMPUJE_3_11_7 * -2.0 + 1.25 * 5.0,
        rel=REL_ARITMETICA)


# ===========================================================================
# 2. El signo del modelo
# ===========================================================================

def _uniforme():
    return GeometriaPortico(n_celdas=1, luz_libre_m=2.0, altura_libre_m=1.5,
                            t_losa_superior_m=0.25, t_losa_inferior_m=0.25,
                            t_pared_m=0.20, t_tabique_m=0.20)


def test_el_modelo_devuelve_el_cortante_con_signo():
    """Carga uniforme en la losa superior, equilibrada por el suelo: los dos
    bordes de la losa tienen el mismo |V| y signo opuesto en los ejes
    locales; `_esfuerzos` (la lectura de un caso suelto) da el |V|."""
    g = _uniforme()
    L = g.ejes_x_m[-1]
    w = 30.0
    cargas = (M8._en_la_losa(g, M8.MIEMBRO_LOSA_SUPERIOR, 0.0, L, -w, -w)
              + M8._reaccion_del_suelo(g, [(0.0, L, -w, -w)]))
    secciones = M8.secciones_del_portico(g)
    res = M8._ModeloPortico(g).resolver(cargas)
    con_signo = M8._esfuerzos_con_signo(res, secciones)
    V_izq = con_signo["losa_superior_1_izquierda"][1]
    V_der = con_signo["losa_superior_1_derecha"][1]
    assert V_izq * V_der < 0
    assert abs(V_izq) == pytest.approx(abs(V_der), rel=REL_MODELO)
    sin_signo = M8._esfuerzos(res, secciones)
    assert sin_signo["losa_superior_1_izquierda"][1] == pytest.approx(
        abs(V_izq), rel=REL_ARITMETICA)


def test_la_envolvente_de_la_carga_viva_tiene_los_dos_signos():
    """`analizar_portico`: (M max, M min, V max, V min). La envolvente
    arranca en cero (la carga viva puede no estar): V max >= 0 >= V min. Con
    un vehiculo que recorre la losa, el centro ve cortantes de los dos
    signos (la regla de antes guardaba solo el mayor |V|), y los dos bordes,
    del mismo |V| y signo opuesto."""
    g = _uniforme()
    _, ll = M8.analizar_portico(g, {}, (("tandem", 30.0, 1.0, (0.0,)),))
    for (M_mas, M_menos, V_mas, V_menos) in ll.values():
        assert M_mas >= 0.0 >= M_menos
        assert V_mas >= 0.0 >= V_menos
    _Mm, _Mn, V_mas, V_menos = ll["losa_superior_1_centro"]
    assert V_mas > 0.0 > V_menos
    izq, der = ll["losa_superior_1_izquierda"], ll["losa_superior_1_derecha"]
    assert izq[2] > 0.0
    assert izq[2] == pytest.approx(-der[3], rel=REL_MODELO)


# ===========================================================================
# 3. SAP2000, modelo igual a la app: 1+100 y D1
# ===========================================================================

# V_u de Resistencia I (la envolvente de las cinco combinaciones; en el
# centro de la losa superior, la de horizontal minimo con EH x 0.5), kN/m,
# leida de `corrida_sap2000.json` (modelos «app», `V_max` de cada
# combinacion: el mayor |V| de los pasos Max y Min de la combinacion lineal
# con la envolvente de la carga viva y el patron NULO). Entre parentesis, lo
# que la app daba al sumar |V|.
V_U_SAP2000 = {
    "1+100": {
        "losa_superior_1_izquierda": 107.2411,     # (107.24)
        "losa_superior_1_centro": 15.1157,         # (15.12)
        "losa_superior_1_derecha": 107.2411,       # (107.24)
        "losa_inferior_1_derecha": 113.1176,       # (114.27)
        "losa_inferior_1_centro": 7.4880,          # (7.49)
        "losa_inferior_1_izquierda": 113.1176,     # (114.27)
        "pared_0_superior": 17.5612,               # (23.51)
        "pared_0_centro": 4.0309,                  # (7.06)
        "pared_0_inferior": 22.4059,               # (24.52)
        "pared_1_superior": 17.5612,               # (23.51)
        "pared_1_centro": 4.0309,                  # (7.06)
        "pared_1_inferior": 22.4059,               # (24.52)
    },
    "D1": {
        "losa_superior_1_izquierda": 212.7466,     # (212.75)
        "losa_superior_1_centro": 13.6149,         # (13.61)
        "losa_superior_1_derecha": 212.7466,       # (212.75)
        "losa_inferior_1_derecha": 252.4344,       # (258.23)
        "losa_inferior_1_centro": 6.4479,          # (6.45)
        "losa_inferior_1_izquierda": 252.4344,     # (258.23)
        "pared_0_superior": 84.1115,               # (97.44)
        "pared_0_centro": 8.8165,                  # (16.20)
        "pared_0_inferior": 117.8197,              # (118.17)
        "pared_1_superior": 84.1115,               # (97.44)
        "pared_1_centro": 8.8165,                  # (16.20)
        "pared_1_inferior": 117.8197,              # (118.17)
    },
}

# --- cierre C5 (auditoria del 2026-12-06, I1) --- LO QUE LA APP DA HOY Y
# POR QUE NO ES YA LO DE SAP2000. SAP2000 corrio la carga viva con los
# MISMOS patrones de la app de entonces: el primer eje solo sobre [0, L].
# Desde C5 la app mueve cada vehiculo por todo su recorrido (el eje trasero
# solo sobre la losa, las huellas entrando y saliendo por los bordes) y pone
# un borde de huella en cada seccion de la losa superior
# (`M8.posiciones_de_la_carga_viva`); la envolvente solo puede crecer, y
# crece: en 1+100 la pared un +2.6 % junto a la losa inferior y un +14.3 %
# en su centro (el auditor del PR #52 lo midio: +2.6 % y +14 %), el centro de
# la losa superior un +9.2 % y sus bordes un +0.1 %; en D1, que tiene 1.58 m
# de relleno, solo el centro de la losa superior (+1.5 %) y los bordes de la
# inferior (+0.1 %). Las demas secciones quedan iguales a SAP2000 dentro de
# REL_SAP2000. Repetir SAP2000 con los patrones nuevos queda pendiente (rama
# validacion-estructural, PR #48): mientras, el contraste se lee asi: la app
# NO queda por debajo de SAP2000 en ninguna seccion, y donde lo supera es por
# las posiciones nuevas; los valores de hoy quedan fijados aqui.
V_U_APP_C5 = {
    "1+100": {
        "losa_superior_1_izquierda": 107.3692,     # SAP2000 +0.12 %
        "losa_superior_1_centro": 16.5099,         # SAP2000 +9.22 %
        "losa_superior_1_derecha": 107.3692,       # SAP2000 +0.12 %
        "losa_inferior_1_derecha": 113.1176,
        "losa_inferior_1_centro": 7.4983,          # SAP2000 +0.14 %
        "losa_inferior_1_izquierda": 113.1176,
        "pared_0_superior": 17.5612,
        "pared_0_centro": 4.6074,                  # SAP2000 +14.30 %
        "pared_0_inferior": 22.9824,               # SAP2000 +2.57 %
        "pared_1_superior": 17.5612,
        "pared_1_centro": 4.6074,                  # SAP2000 +14.30 %
        "pared_1_inferior": 22.9824,               # SAP2000 +2.57 %
    },
    "D1": {
        "losa_superior_1_izquierda": 212.7490,
        "losa_superior_1_centro": 13.8159,         # SAP2000 +1.48 %
        "losa_superior_1_derecha": 212.7490,
        "losa_inferior_1_derecha": 252.7197,       # SAP2000 +0.11 %
        "losa_inferior_1_centro": 6.4482,
        "losa_inferior_1_izquierda": 252.7197,     # SAP2000 +0.11 %
        "pared_0_superior": 84.1114,
        "pared_0_centro": 8.8166,
        "pared_0_inferior": 117.8198,
        "pared_1_superior": 84.1114,
        "pared_1_centro": 8.8166,
        "pared_1_inferior": 117.8198,
    },
}

CARPETAS = {"1+100": "obra_1100", "D1": "obra_D1"}

# La obra que corrio SAP2000 (`modelo_sap2000_*.json` de la rama
# `validacion-estructural`, bloques «geometria», «relleno» y «casos»).
OBRA_DE_SAP2000 = {
    "1+100": {"n_celdas": 1, "luz_libre_m": 2.0, "altura_libre_m": 0.9,
              "canto_m": 0.3, "H_relleno_m": 0.575,
              "w_EV_kPa": 26.853497762,
              "casos": {"DC", "EH", "EV", "LS", "WA"}},
    "D1": {"n_celdas": 1, "luz_libre_m": 4.0, "altura_libre_m": 3.25,
           "canto_m": 0.4, "H_relleno_m": 1.575,
           "w_EV_kPa": 47.4161964309,
           "casos": {"DC", "EH", "EV", "LS", "WA", "WA_ext"}},
}

# El V impreso en la memoria lleva dos decimales: media unidad del ultimo.
ABS_IMPRESO = 0.005

_CORRIDAS = {}


def _corrida(obra, tmp_path):
    """La corrida de la app de UNA obra, en proceso, con la sesion de su
    carpeta (los criterios y los [S] de la sesion SUSTITUYEN a los de la
    prueba; la fixture `_estado_de_proceso_aislado` los repone al salir)."""
    if obra in _CORRIDAS:
        return _CORRIDAS[obra]
    import cli
    from src import servicio
    carpeta = FIXTURES / CARPETAS[obra]
    sesion = json.loads((carpeta / "sesion.json").read_text(encoding="utf-8"))
    sesion.update({"csv": str(carpeta / "puntos.csv"),
                   "datos_externos": str(carpeta / "datos_externos.json"),
                   "cuencas": str(carpeta / "cuencas.csv"),
                   "estacion": str(carpeta / "estacion.csv")})
    ruta = tmp_path / "sesion.json"
    ruta.write_text(json.dumps(sesion, ensure_ascii=False), encoding="utf-8")
    ses = cli.cargar_sesion_serializada(ruta)
    cli.aplicar_sesion_serializada(ses)
    cli.aplicar_sitio_de_sesion(ses)
    # --- paso 5 --- el modelo de SAP2000 «igual a la app» es el de la
    # reaccion lineal del suelo: la envolvente con los resortes de Winkler
    # (valor de archivo de 'reaccion_suelo_portico') se contrasta aparte, en
    # tests/test_winkler_portico.py.
    from src import criterios_adoptados as ca
    ca.establecer_valor_dinamico(M8.CRITERIO_REACCION_SUELO,
                                 M8.REACCION_RIGIDA)
    externos = servicio.cargar_datos_externos(ses.datos_externos, ses.banderas)
    hidro = servicio.cargar_hidrologia(ses.cuencas, ses.estacion)
    informe = servicio.correr(ses.csv, externos, alcance=ses.alcance,
                              hidrologia=hidro)
    punto = next(p for p in informe.puntos if p.punto.id == obra)
    _CORRIDAS[obra] = punto
    return punto


def _exigir_la_obra_de_sap2000(obra, punto):
    """Si la obra ya no es la que corrio SAP2000, el contraste no prueba el
    cortante: se dice eso, y no «V_u distinto de SAP2000»."""
    d = punto.estructural.portico
    assert d is not None, punto.bloqueos
    g, esperado = d.geometria, OBRA_DE_SAP2000[obra]
    p_cargas = next(p for p in d.pasos
                    if p.codigo == M8.CODIGO_PASO_PORTICO_CARGAS)
    leido = {"n_celdas": g.n_celdas, "luz_libre_m": g.luz_libre_m,
             "altura_libre_m": g.altura_libre_m,
             "canto_m": g.t_losa_superior_m,
             "H_relleno_m": punto.estructural.H_relleno_m,
             "w_EV_kPa": p_cargas.resultado.valor,
             "casos": {caso for caso, _e in d.casos}}
    for clave, valor in esperado.items():
        if clave in ("n_celdas", "casos"):
            assert leido[clave] == valor, (
                f"{obra}: la obra ya no es la que corrio SAP2000 ({clave})")
        else:
            assert leido[clave] == pytest.approx(valor, rel=REL_MODELO), (
                f"{obra}: la obra ya no es la que corrio SAP2000 ({clave})")
    for t in (g.t_losa_inferior_m, g.t_pared_m):
        assert t == pytest.approx(esperado["canto_m"], rel=REL_MODELO), obra
    return d


@pytest.mark.parametrize("obra", sorted(V_U_SAP2000))
def test_el_v_u_coincide_con_sap2000(obra, tmp_path):
    """En cada una de las 12 secciones: la V_u con que se arma (la mayor de
    las solicitaciones de Resistencia I de sus caras armadas, como la lee la
    validacion) y la de las envolventes de Resistencia I del portico
    coinciden entre si y con los valores de hoy (`V_U_APP_C5`, REL_SAP2000),
    y NO quedan por debajo de SAP2000 en ninguna seccion: desde el cierre C5
    la carga viva recorre mas posiciones que las que corrio SAP2000 (ver
    `V_U_APP_C5`)."""
    d = _exigir_la_obra_de_sap2000(obra, _corrida(obra, tmp_path))
    armados = {}
    for a in d.armados:
        armados.setdefault(a.clave.rsplit(".", 1)[0], []).append(a)
    esperado = V_U_SAP2000[obra]
    assert set(armados) == set(esperado)
    for seccion, V_sap in esperado.items():
        V_arma = max(sol.V_u for a in armados[seccion]
                     for sol in a.solicitaciones)
        V_env = max(e.V_kN_m for (_n, estado, filas) in d.envolventes
                    if estado == M8.ESTADO_RESISTENCIA
                    for e in filas if e.seccion == seccion)
        V_hoy = V_U_APP_C5[obra][seccion]
        assert V_arma == pytest.approx(V_hoy, rel=REL_SAP2000), seccion
        assert V_env == pytest.approx(V_hoy, rel=REL_SAP2000), seccion
        assert V_arma >= V_sap * (1 - REL_SAP2000), seccion


@pytest.mark.parametrize("obra", sorted(V_U_SAP2000))
def test_la_memoria_imprime_el_v_u_con_signo(obra, tmp_path):
    """El paso F8.PORTICO_ANALISIS dice como se suma el cortante (formula,
    nota y la Ec. 1.3.2.1-1 citada) e imprime en cada seccion la V_u con
    que se arma (la de SAP2000 salvo donde las posiciones del cierre C5 la
    suben, `V_U_APP_C5`), con su signo, la combinacion que la da y donde
    esta la carga viva."""
    d = _exigir_la_obra_de_sap2000(obra, _corrida(obra, tmp_path))
    (p,) = [p for p in d.pasos if p.codigo == M8.CODIGO_PASO_PORTICO_ANALISIS]
    assert "V_u = max |Σ" in p.formula and "con signo" in p.formula
    assert "CON SIGNO" in p.nota_del_proyecto
    assert {"AASHTO_LRFD_9.1.3.2.1#ETA",
            "AASHTO_LRFD_9.12.11.5.1#CORTANTE"} <= set(p.citas_textuales)
    resistencia = [n for (n, estado, _f) in d.envolventes
                   if estado == M8.ESTADO_RESISTENCIA]
    lecturas = (M8.LL_DEL_CORTANTE_EN_V_MAX, M8.LL_DEL_CORTANTE_EN_V_MIN,
                M8.LL_DEL_CORTANTE_AUSENTE)
    procedencias = {m.simbolo: m.procedencia for m in p.sustitucion}
    for seccion, V_sap in V_U_APP_C5[obra].items():
        texto = procedencias[f"M {seccion}"]
        V_impreso = float(texto.rsplit("V = ", 1)[1].split(" ")[0])
        assert V_impreso == pytest.approx(V_sap, abs=ABS_IMPRESO), seccion
        signo = float(texto.rsplit("V = ", 1)[1].split("(", 1)[1].split(" ")[0])
        assert abs(signo) == pytest.approx(V_sap, abs=ABS_IMPRESO), seccion
        assert any(n in texto for n in resistencia), texto
        assert any(lec in texto for lec in lecturas), texto
