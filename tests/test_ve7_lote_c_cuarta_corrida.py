"""
tests/test_ve7_lote_c_cuarta_corrida.py
=======================================
VE-7, lote C, item C6 (VE5GUI-47, «Abierto: los 32 fundamentos que ninguna
corrida de referencia ejercita»; decision del consultor Fable, triaje VE-7,
2026-11-20): una CUARTA corrida de referencia, `materiales_y_ramas`, con
entradas de PRUEBA rotuladas, que recorre el TMC y el HDPE hasta la Fase 8,
el cabezal ciclopeo, el filtro y la socavacion de HEC-14 y el metodo racional
modificado (`FH.RM_*`), entre otras ramas.

Medido al cerrar el item: con las tres corridas de VE-6 quedaban 39 de 154
fundamentos sin paso; con la cuarta quedan 17. El censo de abajo los nombra
con la razon por la que esta corrida no los alcanza. `docs/indice_formulas.md`
NO se regenera aqui: lo sella el integrador.

Segunda auditoria Fable (M-10, decision f)): una SEPTIMA corrida,
`canal_losa_cartelas`, da paso a los trece que la integracion final habia
censado (canal excavado, losa portante, cartelas) y el censo vuelve a DOS. El
censo es `lento`; su cara rapida, la que corre al sellar cada integracion con
`-m "not lento"`, es `tests/test_censo_fundamentos_sin_puerta.py`.
"""

from pathlib import Path

import pytest

pytestmark = pytest.mark.lento

from src import indice_formulas as ind
from src.normativa import registro as _registro

RAIZ = Path(__file__).resolve().parents[1]
NOMBRE = "materiales_y_ramas"

# Lo que la cuarta corrida ejercita y ninguna de las otras tres alcanzaba.
EJERCITA_LA_CUARTA = frozenset({
    "F8.TMC_AREA", "F8.TMC_COSTURA", "F8.TMC_FF", "F8.TMC_ASD",
    "F8.HDPE_EMPUJE", "F8.HDPE_PANDEO", "F8.HDPE_DEFLEXION", "F8.HDPE_FF",
    "F9.CICLOPEO", "F6.FILTRO", "F6.SOCAVACION",
    "FH.RM_INTENSIDAD", "FH.RM_C", "FH.RM_CAUDAL",
    "F0.LICUEFACCION", "F11.ACERO", "F3.DUR.SUELO_FUNDACION",
    "F4.HORIZONTAL", "F4.N_CAJON_IN_SITU", "F9.ARM_DURABILIDAD",
    "F9.DIMENSIONADO_PANTALLA", "F9.GLOBAL_DECLARADA",
})

# VE-7 fix-suite: desde que el juego de T-11 declara la licuefaccion del EMS
# y los dos criterios de los metrados (datos de prueba: sin ellos la
# validacion integral no cerraba), la TERCERA corrida (`hidrologia_calculada`,
# que es ese juego materializado) tambien emite estos dos. La cuarta los
# sigue ejercitando; ya no es la unica.
TAMBIEN_LA_TERCERA = frozenset({"F0.LICUEFACCION", "F11.ACERO"})

# Los que ninguna de las cuatro emite como PASO, con la razon.
# (a) Entran como `EleccionDeProyecto.fundamento_id` y no como paso: las
#     corridas los EMITEN, pero el indice solo cuenta pasos.
COMO_ELECCION = frozenset({"F3.D_EXTERIOR", "F5.V2b.REGIMEN", "F5.V7_FILA",
                           "F5.V7_NIVEL", "FH.FACTOR_P24"})
# (b) Entra por el BLOQUE FIJO de umbrales que M11 imprime siempre
#     (`constantes_normativas.UMBRALES_DE_VERIFICACION`, codigo `D_min`):
#     dictamen Fable (i-b), no se retira.
POR_BLOQUE_FIJO = frozenset({"F3.D_MIN"})
# (c) LA QUINTA (`regimenes_alternos`, dictamen Fable (i-c)): lo que ejercita
#     y ninguna de las cuatro primeras alcanzaba.
QUINTA = "regimenes_alternos"
EJERCITA_LA_QUINTA = frozenset({
    "F3.SELVA_ALTA_TMC", "F4.N_CAJON", "F4.PISO_HW", "F5.V1.RECEPTOR",
    "F5.V5_PERFIL", "F5.V8.DESBORDE", "F6.CAIDA", "F6.CAIDA_ESTANQUE",
    "F8.COBERTURA",
    # Fase 10 con bordillo (2026-12-02): el bordillo y los dos tramos de B-01.
    "F10.CAPACIDAD_BORDILLO", "F10.APORTE_CAPACIDAD_BORDILLO",
})
# (d) Sin ninguna puerta en las cinco: (razon MEDIDA, test que mide la
#     formula como archivo::test). Nada se forzo con datos invalidos.
SIN_EJERCITAR = {
    "F6.TW_ALTO": (
        "TW sobre la clave a la salida (Figura 10.3 de HEC-14): con "
        "'borde_libre_bajo_tw_ahogante' = no_cumple (archivo, y el regimen "
        "que F5.V1.RECEPTOR necesita) V1 descarta todo escalon con TW > "
        "(y/D)max*D; medido en A-03 de la quinta: TW = 1.0 m adopta Ø 1.35 m",
        "tests/test_ve5_m6_figura_10_3.py::"
        "test_la_fase_6_con_el_tw_alto_forma_la_envolvente"),
    "FH.C_SUBAREAS": (
        "C ponderado por subareas (VE-7 lote B, B10, ficha VE7B-06): solo "
        "sale con la columna opcional `subareas` del CSV de cuencas, y "
        "ningun `cuencas.csv` de las corridas de referencia la trae "
        "(medido); entro al censo al integrar el lote B",
        "tests/test_ve7_lote_b_subareas.py::"
        "test_cada_C_es_la_celda_de_la_tabla_08"),
    # --- segunda auditoria Fable (M-10, decision f)) --- SALIERON los trece
    # que la integracion final censo (los ocho del canal excavado de #59, los
    # cuatro de la losa portante de #61 y la pasada con cartelas de C6): la
    # SEPTIMA corrida (`canal_losa_cartelas`, `EJERCITA_LA_SEPTIMA`) los
    # emite como paso.
}
# `F9.DIMENSIONADO_PERALTE` SALIO DEL CENSO al integrar el lote A (ficha
# VE7C-06): lo emite la zapata de los ALEROS (`9.3.e.s.alero`, A-04 de la
# quinta y la cuarta). La de la zapata del cabezal (`9.3.p.*`) sigue sin
# puerta, y no por pytest ni por conftest: con 'momento_talon_cabezal' =
# «exacto» (archivo, decision 9 del dueño, VE-3.15; AASHTO 11.6.1.2 y
# 10.6.5) el talon de la salida de A-01 del juego de T-11 pide M_u = 76.8
# kN·m/m en vez de los 239.3 del peso entero, A1/A2 del talon cumplen con
# el peralte de la regla y el bucle no entra; `test_ve3_peralte_cabezal` lo
# ve crecer porque corre con los valores PREVIOS a VE-3.15
# (`valores_previos_ve3_15`, «peso_entero»). Lo fija
# `test_ic_el_peralte_sin_puerta_es_por_el_metodo_del_talon`.
# Trinquete: SOLO DECRECE. El dictamen fijo 5 como tope; medido, 2.
# almacenamiento-terraplen (ficha TPE-01): +2, los dos fundamentos del
# transito por embalse, de un [A] de perfil sin declarar (una corrida de
# referencia que lo declarara dejaria de medir el caudal del racional
# que mide hoy).
# --- paso 4 --- SUBE a 5 (el tope del dictamen) con los tres de la caja de
# entrada, un dato opcional por obra que ninguna corrida de referencia
# declara; cada uno con el test que lo mide. Darles puerta se intento y no
# cabe sin rehacer otra cosa (medido): en la quinta, el desborde admitido de
# V8 vale para toda la corrida y con caja V8 no es evaluable (el punto no
# llega a la Fase 9); la cuarta la leen cinco tests mas. Bajara cuando una
# corrida de referencia declare una caja. Al unir con el transito por el
# embalse (#54, dos mas) el censo pasa el tope del dictamen: lo decide el
# autor.
# INTEGRACION (claude/integracion-precision): los dos juntos dan 7, POR
# ENCIMA del tope 5 del dictamen, declarandolo; volver bajo el tope es
# decision del autor (una corrida de referencia con caja y otra con el
# transito declarado).
# --- arreglos de fallas (punto 5) --- BAJA a 2, lo medido: la sexta corrida
# (`caja_y_transito`) da puerta a los tres de la caja y a los dos del
# transito (`EJERCITA_LA_SEXTA`).
# (2 hasta aqui.)
# INTEGRACION FINAL (claude/cierre-definitivo, 2026-12-07) --- SUBE a 15,
# declarandolo: los trece de arriba (canales #59, losas #61, cartelas C6)
# entraron sin censarse porque esta prueba es `lento` y las integraciones de
# #59/#60/#61 se sellaron con la suite rapida. Los dos del cierre C2
# (F11.RELLENO, F11.REVESTIMIENTO) NO entran: el juego de T-11 declara desde
# esta integracion sus dos [A] y la tercera corrida los emite. Volver al
# tope es decision del autor: una corrida de referencia con un canal, una
# losa portante y un portico con cartelas (cada uno cabe en la sexta, como
# la caja).
# --- segunda auditoria Fable (M-10, decision f)) --- BAJA a 2, lo medido
# (bajo el tope 5 del dictamen): la septima corrida (`canal_losa_cartelas`)
# da puerta de paso a los trece; quedan F6.TW_ALTO y FH.C_SUBAREAS, con su
# razon. Para que no vuelva a entrar nada sin censarse por sellar con la
# suite rapida, la guardia RAPIDA (sin `lento`) de
# `tests/test_censo_fundamentos_sin_puerta.py` cruza el registro, el §4.2 del
# indice generado y este censo.
MAX_SIN_EJERCITAR = 2


@pytest.fixture(scope="module")
def emitidos():
    por_corrida = {}
    for c in ind.CORRIDAS_DE_REFERENCIA:
        informe = ind.correr_referencia(c)
        pasos = ind.pasos_de_la_corrida(informe)
        por_corrida[c.nombre] = (
            {p.fundamento_id for p in pasos},
            {e.fundamento_id for p in pasos for e in p.elecciones},
            informe)
    return por_corrida


def test_C6_hay_ocho_corridas_y_la_cuarta_es_de_prueba_rotulada():
    # --- desempeño de la licuacion --- ocho desde la octava (`OCTAVA`).
    nombres = [c.nombre for c in ind.CORRIDAS_DE_REFERENCIA]
    assert nombres == ["perfil_guia", "expediente_cabezal",
                       "hidrologia_calculada", NOMBRE, QUINTA, SEXTA,
                       SEPTIMA, OCTAVA]
    cuarta = ind.CORRIDAS_DE_REFERENCIA[3]
    assert cuarta.alcance == "expediente"
    assert cuarta.rotulo.startswith("DATOS DE PRUEBA, NO DEL PROYECTO")
    leeme = cuarta.carpeta.joinpath("LEEME.md").read_text(encoding="utf-8")
    assert leeme.startswith("# DATOS DE PRUEBA, NO DEL PROYECTO")
    for f in EJERCITA_LA_CUARTA:
        if f.startswith("F8."):
            continue   # los ocho de la Fase 8 se nombran por familia
        assert f in leeme, f
    assert cuarta.cuencas is not None and cuarta.estacion is not None


def test_C6_la_cuarta_ejercita_lo_que_las_tres_primeras_no(emitidos):
    # Las TRES primeras: la quinta, la sexta y la septima (las dos ultimas
    # parten de la tercera) son posteriores.
    tres = {c.nombre for c in ind.CORRIDAS_DE_REFERENCIA[:3]}
    otras = set().union(*(e for n, (e, _el, _i) in emitidos.items()
                          if n in tres))
    propios, _el, _i = emitidos[NOMBRE]
    assert EJERCITA_LA_CUARTA <= propios
    assert EJERCITA_LA_CUARTA & otras == TAMBIEN_LA_TERCERA


# --- arreglos de fallas (punto 5) --- LA SEXTA (`caja_y_transito`): la caja
# de entrada y el transito por embalse, que ninguna de las cinco declara.
SEXTA = "caja_y_transito"
EJERCITA_LA_SEXTA = frozenset({
    "F5.CAJA_INGRESO", "F6.CAJA_CAIDA", "F9.CAJA_ENTRADA",
    "FH.HIDROGRAMA_DE_ENTRADA", "FH.TRANSITO_POR_EMBALSE"})


def test_la_sexta_es_de_prueba_y_ejercita_la_caja_y_el_transito(emitidos):
    sexta = ind.CORRIDAS_DE_REFERENCIA[5]
    assert sexta.nombre == SEXTA and sexta.alcance == "expediente"
    assert sexta.rotulo.startswith(
        "DATOS DE PRUEBA, NO DEL PROYECTO, NO ES UN DISEÑO VÁLIDO")
    leeme = sexta.carpeta.joinpath("LEEME.md").read_text(encoding="utf-8")
    assert leeme.startswith("# DATOS DE PRUEBA, NO DEL PROYECTO")
    for f in EJERCITA_LA_SEXTA:
        assert f in leeme, f
    propios, _el, informe = emitidos[SEXTA]
    assert EJERCITA_LA_SEXTA <= propios
    otras = set().union(*(e for n, (e, _el, _i) in emitidos.items()
                          if n != SEXTA))
    assert not (EJERCITA_LA_SEXTA & otras)
    por_id = {p.punto.id: p for p in informe.puntos}
    # A-08: el transito no cambia la obra; la regla TPE-01 lo deja como
    # calculado y no aplicado.
    a08 = por_id["A-08"]
    assert a08.dimensionado and a08.resultado.transito is None
    assert a08.transito_no_aplicado is not None
    assert any("NO aplicado" in a for a in a08.avisos_de_almacenamiento)
    assert por_id["A-09"].dimensionado
    assert por_id["A-09"].punto_de_calculo.opciones.caja_entrada is not None


# --- segunda auditoria Fable (M-10, decision f)) --- LA SEPTIMA
# (`canal_losa_cartelas`): el canal excavado de entrada y de salida (A-10),
# la losa portante sobre un marco somero (A-11) y el portico que cierra con
# cartelas (A-12), que ninguna de las seis declara.
SEPTIMA = "canal_losa_cartelas"
EJERCITA_LA_SEPTIMA = frozenset({
    "F7K.TIRANTES", "F7K.VELOCIDAD", "F7K.BORDE_LIBRE", "F7K.TALUD",
    "F7K.EMPALME", "F7K.NIVEL_SALIDA", "F7K.LLEGADA", "F7K.RAPIDA",
    "F11.CANAL",
    "F8.LOSA_APROXIMACION", "F8.LOSA_APROX_CORTANTE",
    "F8.LOSA_APROX_QUIEBRE", "F8.VIGA_BORDE", "F8.LOSA_APROX_BORDE",
    "F4.CARTELAS"})
# Medido: con sus datos las tres obras dimensionan y ninguna verificacion
# queda sin cumplir (A-11 lleva el canto de 0.40 m porque con 0.30 la viga
# de borde no cumplia A2; A-12 cierra A2 y A2-3D con las cartelas).
NO_CUMPLE_EN_LA_SEPTIMA: dict = {}


def test_la_septima_es_de_prueba_y_ejercita_el_canal_la_losa_y_las_cartelas(
        emitidos):
    from src import constantes_normativas as CN
    from src.modulos import M8_estructural as M8

    septima = ind.CORRIDAS_DE_REFERENCIA[6]
    assert septima.nombre == SEPTIMA and septima.alcance == "expediente"
    assert septima.rotulo.startswith(
        "DATOS DE PRUEBA, NO DEL PROYECTO, NO ES UN DISEÑO VÁLIDO:")
    assert septima.declaraciones[M8.CRITERIO_CARTELAS_PORTICO] == \
        M8.CARTELAS_SI_EL_CORTANTE_NO_CIERRA
    leeme = septima.carpeta.joinpath("LEEME.md").read_text(encoding="utf-8")
    assert leeme.startswith("# DATOS DE PRUEBA, NO DEL PROYECTO")
    for f in EJERCITA_LA_SEPTIMA:
        assert f in leeme, f
    propios, _el, informe = emitidos[SEPTIMA]
    assert EJERCITA_LA_SEPTIMA <= propios
    # En ninguna de las otras seis, por ninguna de las tres puertas.
    pasos_otras = tuple(p for n, (_e, _el, i) in emitidos.items()
                        if n != SEPTIMA for p in ind.pasos_de_la_corrida(i))
    otras = set().union(*ind.puertas_de_los_fundamentos(pasos_otras).values())
    assert not (EJERCITA_LA_SEPTIMA & otras)
    assert {pid: set(r) for pid, r in
            ind.raices_que_no_cumplen(informe).items()} == \
        NO_CUMPLE_EN_LA_SEPTIMA
    por_id = {p.punto.id: p for p in informe.puntos}
    assert all(p.dimensionado for p in por_id.values())
    # A-10: los dos canales, comprobados contra la obra.
    a10 = por_id["A-10"]
    assert [c.canal.extremo for c in a10.canales] == ["entrada", "salida"]
    # A-11: el marco somero (menos de 2.0 ft hasta la rasante) con sus losas
    # de aproximacion y sus vigas de borde diseñadas.
    e = por_id["A-11"].estructural
    assert e.H_total_m < CN.RELLENO_MIN_METODO_TUBO_CONCRETO_M
    assert e.losa_portante is not None
    assert e.losa_portante.viga_borde is not None
    # A-12: el portico adopta cartelas y la obra queda con la seccion que
    # las descuenta (la pasada 4.C la acepto).
    a12 = por_id["A-12"]
    assert a12.estructural.portico.geometria.cartela_m > 0
    assert a12.resultado.seccion.cartela == pytest.approx(
        a12.estructural.portico.geometria.cartela_m, abs=ABS_MM)
    assert "4.C" in {p.codigo for p in ind.pasos_de_la_corrida(a12)
                     if p.fundamento_id == "F4.CARTELAS"}


# --- desempeño de la licuacion (decision del autor, 2026-12-08) --- LA
# OCTAVA (`licuacion_desempeno`): la licuacion tratada por desempeño y la fila
# V7-L, que ninguna de las siete alcanza (todas declaran «no_licua»).
OCTAVA = "licuacion_desempeno"
# --- aud3 B-2 --- y, en A-14, el suelo de fundacion en dos estratos.
EJERCITA_LA_OCTAVA = frozenset({"F0.FLOTACION_LICUADA",
                                "F9.E1_DOS_ESTRATOS", "F9.E3_CONTACTO",
                                "F9.LOSA_ARRIOSTRANTE",
                                "F9.NEWMARK", "F9.GLOBAL_LICUADA"})
# Medido: las dos obras dimensionan; A-13 (el ru del criterio, = 1) flota en
# V7-L, y en las dos los cabezales no cumplen la estabilidad con el agua a
# 0.30 m, que no es el objeto de la corrida (su LEEME lo dice).
NO_CUMPLE_EN_LA_OCTAVA = {"A-13": {"E1-LRFD", "E3-LRFD", "V7-L"},
                          "A-14": {"E1-LRFD", "E1b-LRFD", "E3-LRFD",
                                   "E3b-LRFD"}}


def test_la_octava_es_de_prueba_y_ejercita_la_flotacion_licuada(emitidos):
    from src.modulos import ML_licuefaccion as ML

    octava = ind.CORRIDAS_DE_REFERENCIA[7]
    assert octava.nombre == OCTAVA and octava.alcance == "expediente"
    assert octava.rotulo.startswith(
        "DATOS DE PRUEBA, NO DEL PROYECTO, NO ES UN DISEÑO VÁLIDO:")
    leeme = octava.carpeta.joinpath("LEEME.md").read_text(encoding="utf-8")
    assert leeme.startswith("# DATOS DE PRUEBA, NO DEL PROYECTO")
    for f in EJERCITA_LA_OCTAVA:
        assert f in leeme, f
    propios, _el, informe = emitidos[OCTAVA]
    assert EJERCITA_LA_OCTAVA <= propios
    pasos_otras = tuple(p for n, (_e, _el, i) in emitidos.items()
                        if n != OCTAVA for p in ind.pasos_de_la_corrida(i))
    otras = set().union(*ind.puertas_de_los_fundamentos(pasos_otras).values())
    assert not (EJERCITA_LA_OCTAVA & otras)
    assert {pid: set(r) for pid, r in
            ind.raices_que_no_cumplen(informe).items()} == \
        NO_CUMPLE_EN_LA_OCTAVA
    por_id = {p.punto.id: p for p in informe.puntos}
    assert all(p.dimensionado for p in por_id.values())
    a13, a14 = por_id["A-13"].flotacion_licuada, por_id["A-14"].flotacion_licuada
    assert a13.criterio_aplicado == ML.CRITERIO_RU_LICUADO and not a13.cumple
    assert a14.criterio_aplicado is None and a14.cumple
    # el riesgo aceptado por desempeño, en su clase y no como condicion
    # --- E4/E5 por desempeño --- y los dos de la estabilidad global de A-14
    assert [r.punto for r in informe.riesgos_aceptados()] == [
        "A-13", "A-14", "A-14", "A-14"]


def test_ic_la_quinta_es_de_prueba_y_ejercita_lo_que_las_cuatro_no(emitidos):
    quinta = ind.CORRIDAS_DE_REFERENCIA[4]
    assert quinta.alcance == "expediente"
    assert quinta.rotulo.startswith(
        "DATOS DE PRUEBA, NO DEL PROYECTO, NO ES UN DISEÑO VÁLIDO")
    leeme = quinta.carpeta.joinpath("LEEME.md").read_text(encoding="utf-8")
    assert leeme.startswith("# DATOS DE PRUEBA, NO DEL PROYECTO")
    for f in EJERCITA_LA_QUINTA:
        assert f in leeme, f
    def _puertas(nombres):
        pasos = tuple(p for n in nombres
                      for p in ind.pasos_de_la_corrida(emitidos[n][2]))
        return set().union(*ind.puertas_de_los_fundamentos(pasos).values())
    cuatro = _puertas([c.nombre for c in ind.CORRIDAS_DE_REFERENCIA[:4]])
    propia = _puertas([QUINTA])
    assert EJERCITA_LA_QUINTA <= propia
    assert not (EJERCITA_LA_QUINTA & cuatro)


# --- dictamen Fable, C6.b, y VE-7 fix-suite (ficha VE7C-06) --- lo que NO
# cumple en la quinta, por la raiz del codigo, medido: la corrida ejercita
# formulas y no es un diseño. A-04 (receptor 3.8 m bajo la entrada) tiene un
# cabezal de salida de H_c = 6.03 m (B = 6.62 m dimensionado por
# estabilidad): la zapata de sus ALEROS crece por el talon hasta el tope
# 1.5·H_c (B = 9.02 m, `al_tope`) y la franja del extremo (1·L) sigue sin
# cumplir el deslizamiento sismico (E3-LRFD.sis.s.alero.100: 251.2 kN/m de
# demanda contra 224.1 de resistencia factorada). La app lo dice con su
# aviso («ZAPATA DE LOS ALEROS NO FACTIBLE con estos criterios»); el censo
# lo registra, no lo corrige.
# --- segunda auditoria Fable (M-03, medido en M-10) --- con la reserva de la
# losa superior frente al 3D ('aprovechamiento_max_losa_superior_marco' =
# 0.90, filas A1-3D/A2-3D) el marco de C-01 tampoco cumple
# `A2-3D.losa_superior_1_{derecha,izquierda}.exterior` (el cortante de los
# bordes de la losa superior frente a 0.90; sin cartelas declaradas), ademas
# del `A2.losa_inferior_*` de siempre. Igual en la cuarta.
NO_CUMPLE_EN_LA_QUINTA = {
    "C-01": {"A2", "A2-3D"},
    "A-04": {"E3-LRFD"},
}
CODIGOS_QUE_NO_CUMPLEN_EN_A04_DE_LA_QUINTA = {"E3-LRFD.sis.s.alero.100"}


def test_ic_la_quinta_no_cumple_solo_lo_medido(emitidos):
    *_, informe = emitidos[QUINTA]
    assert {pid: set(r) for pid, r in
            ind.raices_que_no_cumplen(informe).items()} == NO_CUMPLE_EN_LA_QUINTA
    por_id = {p.punto.id: p for p in informe.puntos}
    a04 = por_id["A-04"].cabezal
    assert {v.codigo for v in a04.verificaciones_incumplidas} == \
        CODIGOS_QUE_NO_CUMPLEN_EN_A04_DE_LA_QUINTA
    assert a04.intentos_de_zapata_aleros[-1].al_tope
    assert any("ZAPATA DE LOS ALEROS NO FACTIBLE" in a for a in a04.avisos)
    assert por_id["A-03"].resultado.seccion.etiqueta() == "Ø 1.35 m"
    assert not por_id["A-06"].dimensionado


def test_C6_la_cuarta_dimensiona_en_TMC_y_HDPE_con_cabezal_ciclopeo(emitidos):
    *_ , informe = emitidos[NOMBRE]
    por_id = {p.punto.id: p for p in informe.puntos}
    assert por_id["A-01"].resultado.material.tipo.value == "tmc"
    assert por_id["A-02"].resultado.material.tipo.value == "hdpe"
    assert por_id["A-02"].cabezal.entrada.tipo == "gravedad_ciclopeo"
    assert por_id["A-03"].caudal is not None and por_id["A-03"].caudal.calculado
    assert por_id["C-01"].dimensionado


def test_C6_los_que_quedan_sin_ejercitar_son_los_censados(emitidos):
    """
    La medida que pide el item: cuantos fundamentos ninguna corrida emite.
    Eran 39 de 154 sin paso con las tres de VE-6; 17 con la cuarta. Desde el
    dictamen Fable el indice cuenta las tres puertas (i-a) y hay una quinta
    corrida (i-c): cinco entran como eleccion, uno por el bloque fijo, y
    quedan DOS sin ninguna puerta, censados con su razon medida (cinco
    desde el paso 4: los tres de la caja de entrada). La integracion final
    los subio a quince (canal, losa portante y cartelas, sin censarse); la
    septima corrida (M-10) los devuelve a DOS.
    """
    reg = _registro.construir()
    pasos = set().union(*(e for e, _el, _i in emitidos.values()))
    elecciones = set().union(*(el for _e, el, _i in emitidos.values()))
    sin_paso = {f.id for f in reg.fundamentos} - pasos
    assert sin_paso == COMO_ELECCION | POR_BLOQUE_FIJO | set(SIN_EJERCITAR) \
        | {"F4.PISO_HW"}           # entra como eleccion, desde la quinta
    assert COMO_ELECCION | {"F4.PISO_HW"} <= elecciones
    puertas = ind.puertas_de_los_fundamentos(
        tuple(p for c in ind.CORRIDAS_DE_REFERENCIA
              for p in ind.pasos_de_la_corrida(emitidos[c.nombre][2])))
    assert POR_BLOQUE_FIJO <= puertas[ind.PUERTA_BLOQUE_FIJO]
    sin_puerta = ({f.id for f in reg.fundamentos}
                  - set().union(*puertas.values()))
    assert sin_puerta == set(SIN_EJERCITAR)
    assert len(sin_puerta) <= MAX_SIN_EJERCITAR


def test_ic_cada_razon_del_censo_nombra_un_test_que_existe():
    import ast
    for f, (razon, prueba) in SIN_EJERCITAR.items():
        assert razon.strip(), f
        archivo, funcion = prueba.split("::")
        arbol = ast.parse((RAIZ / archivo).read_text(encoding="utf-8"))
        assert funcion in {n.name for n in ast.walk(arbol)
                           if isinstance(n, ast.FunctionDef)}, (f, prueba)


# --- dictamen Fable, C6.b --- lo que NO cumple en la cuarta, por la raiz del
# codigo, medido: la corrida ejercita formulas y no es un diseño.
# (A2-3D en C-01 desde M-03: ver `NO_CUMPLE_EN_LA_QUINTA`.)
NO_CUMPLE_EN_LA_CUARTA = {
    "A-01": {"A7", "E1-LRFD", "E3-LRFD"},
    "A-02": {"C2", "C3", "C7", "C8", "E1-LRFD", "E3-LRFD"},
    "C-01": {"A2", "A2-3D", "A7", "E1-LRFD", "E3-LRFD"},
}


def test_C6_lo_que_no_cumple_es_exactamente_lo_censado(emitidos):
    *_, informe = emitidos[NOMBRE]
    medido = {pid: set(r) for pid, r in ind.raices_que_no_cumplen(informe).items()}
    assert medido == NO_CUMPLE_EN_LA_CUARTA
    a03 = next(p for p in informe.puntos if p.punto.id == "A-03")
    assert not a03.dimensionado
    assert any(b.tipo.value == "DisenoNoFactibleError" for b in a03.bloqueos)
    linea = ind.verificaciones_que_no_cumplen(informe)
    assert linea.startswith(ind.ROTULO_NO_CUMPLEN)
    assert "NO ES UN DISEÑO VÁLIDO" in ind.CORRIDAS_DE_REFERENCIA[3].rotulo


# --- VE-7, depuracion del peralte (ficha VE7C-06) --- La «divergencia» del
# censo NO era pytest contra fuera de pytest, ni conftest (cuyas
# declaraciones `correr_referencia` y `validacion_integral.correr` vacian al
# entrar: medido, la misma corrida con y sin `import conftest` da lo mismo).
# Era el criterio 'momento_talon_cabezal': `tests/test_ve3_peralte_cabezal.py`
# corre con los valores de archivo PREVIOS a VE-3.15 (fixture de modulo
# `valores_previos_ve3_15`), y de los cinco solo «peso_entero» hace crecer el
# peralte (medido clave a clave). Con el valor de archivo «exacto» el talon
# descuenta la reaccion del terreno y A1/A2 cumplen con el de la regla: el
# bucle de `M9.dimensionar_peralte_por_armado` no entra. Diferencia legitima
# de datos, no defecto. Este test la fija por las dos puertas: la de
# referencia (sin crecer) y el mismo juego con la otra opcion declarada por
# la guardia de `--declarar` (crece y emite el fundamento).
CLAVE_TALON = "momento_talon_cabezal"
PASO_DEL_PERALTE_M = 0.10             # 'dimensionamiento_zapata_cabezal'
ABS_MM = 5e-7


def _a01(informe):
    return next(p for p in informe.puntos if p.punto.id == "A-01")


def _veredictos(cab, codigos):
    return {v.codigo: v.cumple for a in cab.armado for v in a.verificaciones
            if v.codigo in codigos}


def test_ic_el_peralte_sin_puerta_es_por_el_metodo_del_talon(emitidos):
    """
    VE-7 (ficha VE7C-06): LA DIVERGENCIA DEL PERALTE, explicada (depuracion VE-7, 2026-11-20; medido).

    no era pytest contra fuera de pytest ni `conftest.py` (sus
    declaraciones las vacían `correr_referencia` y
    `validacion_integral.correr`: la misma corrida con y sin `import
    conftest` da lo mismo). Es el criterio `momento_talon_cabezal`:
    `tests/test_ve3_peralte_cabezal.py` corre con los valores de archivo
    PREVIOS a VE-3.15 (fixture de módulo `valores_previos_ve3_15`, ficha
    VE3-18), y de sus cinco sólo «peso_entero» hace crecer el peralte
    (medido clave a clave). Con el valor de archivo «exacto» (decisión 9
    del dueño; AASHTO 11.6.1.2 «more exact method» y la presión lineal de
    10.6.5) el talón de la salida de A-01 del juego pide M_u = 64.8 a 76.8
    kN·m/m según la combinación, frente a 143.0 a 239.3 del peso entero
    (envolventes 76.8 y 239.3: 3.1 veces; combinación a combinación, 2.0 a
    3.7), A1 y A2 del talón cumplen con el peralte de la regla (0.404 m) y
    el bucle de `M9.dimensionar_peralte_por_armado` no entra (`if not
    estado: return None`). Ni con φ = 30° ni con `drenaje_trasdos` =
    'sin_drenaje' crece. **Diferencia legítima de datos, no defecto**: la
    corrida real dimensiona lo que hace falta, y el test mide el MÉTODO
    con la otra opción de la ventana. Dos hallazgos más: (1) por
    `correr_referencia`, el A-01 de `hidrologia_calculada` ni siquiera
    llega al cabezal (su caudal calculado detiene el bucle de MD); el A-01
    del juego con cabezal es el de la quinta; (2) desde la integración del
    lote A, el fundamento SÍ tiene puerta: lo emite la zapata de los
    ALEROS (`9.3.e.s.alero`, A-04 de la quinta y de la cuarta), y salió
    del censo; la zapata del cabezal (`9.3.p.*`) sigue sin ella. El
    docstring de `M9.solicitaciones_de_resistencia` decía «rige el mayor»
    del peso entero y el que descuenta la reacción, anterior a la opción
    9; se corrigió (el código ya hacía lo de la ficha del criterio). Lo
    fija `tests/test_ve7_lote_c_cuarta_corrida.py::test_ic_el_peralte_sin_
    puerta_es_por_el_metodo_del_talon` (referencia sin crecer; el mismo
    juego con «peso_entero» declarado crece un paso y emite `9.3.p.s`).
    """
    from src import criterios_adoptados as ca
    from src.modelos import ORIGEN_DIMENSION_ARMADO, ORIGEN_DIMENSION_REGLA
    from src.modulos import M9_cabezal as M9
    from tests.apoyo import validacion_integral as V

    # 1. La referencia: «exacto» de archivo, y ninguna corrida lo declara.
    assert ca.CRITERIOS[CLAVE_TALON].valor == "exacto"
    for c in ind.CORRIDAS_DE_REFERENCIA:
        assert CLAVE_TALON not in c.declaraciones, c.nombre
    # Ningun cabezal de ninguna corrida itera el peralte.
    for nombre, (_e, _el, informe) in emitidos.items():
        for p in informe.puntos:
            if p.cabezal is not None:
                assert p.cabezal.intentos_de_peralte == (), (nombre,
                                                             p.punto.id)
    # El A-01 del juego de T-11 con cabezal es el de la quinta (en
    # `hidrologia_calculada` su caudal calculado no deja dimensionarlo):
    # la salida conserva el peralte de la regla porque A1/A2 del talon
    # CUMPLEN con el.
    assert _a01(emitidos["hidrologia_calculada"][2]).cabezal is None
    cab = _a01(emitidos[QUINTA][2]).cabezal
    assert next(d for d in cab.salida.dimensiones
                if d.nombre == "espesor de la zapata").origen \
        == ORIGEN_DIMENSION_REGLA
    talon_s = ("A1.talon.s", "A2.talon.s")
    assert _veredictos(cab, talon_s) == {c: True for c in talon_s}
    # La puerta que el fundamento SI tiene en las corridas de referencia es
    # la zapata de los ALEROS (VE-7 lote A, codigo `9.3.e.<x>.alero`): la de
    # la zapata del cabezal (`9.3.p.<x>`) no la abre ninguna.
    del_peralte = {p.codigo for _e, _el, informe in emitidos.values()
                   for p in ind.pasos_de_la_corrida(informe)
                   if p.fundamento_id == "F9.DIMENSIONADO_PERALTE"}
    assert del_peralte
    assert all(c.endswith(M9.SUFIJO_ALERO) for c in del_peralte), del_peralte

    # 2. El MISMO juego con «peso_entero» declarado (la otra opcion de la
    # ventana, la que `valores_previos_ve3_15` pone en el archivo): A1/A2 del
    # talon no cumplen con la regla, el peralte crece un paso y el fundamento
    # se emite. Si esto deja de crecer, la explicacion del censo cae.
    informe = V.correr_juego(V.aplicar(
        V.juego_completo(), [("declarar", CLAVE_TALON, "peso_entero")]))
    cab = _a01(informe).cabezal
    intentos = [i for i in cab.intentos_de_peralte if i.extremo == "salida"]
    assert intentos[0].espesor_zapata == pytest.approx(
        cab.entrada.espesor_zapata, abs=ABS_MM)   # el de la regla
    assert set(talon_s) <= set(intentos[0].incumplidas)
    assert intentos[-1].cumple
    assert cab.salida.espesor_zapata == pytest.approx(
        intentos[0].espesor_zapata + PASO_DEL_PERALTE_M, abs=ABS_MM)
    assert next(d for d in cab.salida.dimensiones
                if d.nombre == "espesor de la zapata").origen \
        == ORIGEN_DIMENSION_ARMADO
    assert "9.3.p.s" in {p.codigo for p in cab.pasos
                         if p.fundamento_id == "F9.DIMENSIONADO_PERALTE"}
