"""
tests/test_nivel_medido.py
==========================
`Criterio.nivel`, contrastado contra CORRIDAS REALES y en LAS DOS DIRECCIONES.

Por que existe, cuando ya habia un test de nivel
------------------------------------------------
`tests/test_cierre_perfil.py::test_todo_criterio_que_la_corrida_de_perfil_invoca_esta_clasificado`
comprueba UNA direccion: si la corrida de perfil lo invoca sin diferirlo,
tiene que ser de perfil. Esa mitad basta para lo que aquel test persigue --- el
criterio de salida del nivel de perfil --- y NO basta para lo que este campo
gobierna desde S21: el filtro de alcance de la pestana de criterios.

La razon es exacta. En una sola direccion, marcar un criterio como
`expediente` no lo comprueba NADIE: si la corrida de perfil no lo invoca, el
test calla, y da igual que la clasificacion sea cierta o que alguien la haya
escrito de mas para quitarse una fila de encima. Un filtro montado sobre eso
es otra vez una lista que alguien mantiene a mano --- solo que escrita campo a
campo en vez de en un archivo aparte, que es peor porque no se ve como lista.

Las dos direcciones, entonces:

    marcado PERFIL       ->  la corrida de perfil TIENE que invocarlo
    marcado EXPEDIENTE   ->  la corrida de perfil NO puede invocarlo

Y las tres corridas
-------------------
Son tres y no dos, y la tercera no es un lujo: un criterio `opcional=True` se
lee con `valor_si_declarado()`, que NO registra el uso mientras el criterio
siga vacio (ver su docstring). Los dos opcionales del archivo son por eso
invisibles a las dos corridas normales, y sin la tercera su nivel seria una
afirmacion sin medir. La tercera los declara en caliente con el valor que su
consumidor ya aplicaba por defecto --- no mueve ningun resultado --- y mide si
la corrida de perfil los invoca.

Lo que este test NO puede medir, dicho en vez de disimulado
-----------------------------------------------------------
Hay criterios que NINGUNA de las tres corridas invoca, y no por un descuido:
o no los consume ningun modulo (`sin_consumidor`), o su cadena se detiene
antes en un criterio pendiente --- la Fase 9 entera esta en ese caso ---. Para
esos, medir es imposible y decir "medido" seria mentir. Se comprueban por la
UNICA via que queda, que es el censo de `variables_entrada`: un criterio de
expediente no puede tener ningun consumidor que la corrida de perfil ejecute.
Es mas debil que una medicion, y por eso esta separado en su propio test y
dicho aqui.

Y queda un grupo al que NI SIQUIERA eso alcanza: los NUEVE sin ningun
consumidor (ocho hasta T1; T1 sumo 'edicion_que_rige_el_expediente', la
decision de marco normativo del expediente, que ningun modulo consume). De esos, el nivel es un argumento escrito junto al campo y no una
medida, y estan censados en `SIN_CONSUMIDOR_Y_SIN_MEDIDA` para que el grupo no
crezca en silencio. Ese limite no se dedujo leyendo el test: se midio POR
MUTACION --- cambiando el nivel de cinco de los trece de S21 y mirando cual
sobrevivia ---, y el superviviente fue justamente uno de esos ocho (los
que habia entonces).
"""

import re
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
import cli                                                        # noqa: E402
from src import criterios_adoptados as ca
from src import variables_entrada as ve

CSV_PERFIL = RAIZ / "tests" / "ejemplo_puntos_perfil.csv"

# Los mismos datos externos que `test_cierre_perfil`: es el corredor con todo
# lo que el nivel de perfil SI tiene, y el unico CSV con el que la corrida
# llega hasta la Fase 5. Se repiten aqui en vez de importarse porque aquel
# modulo los usa dentro de una fixture que ademas guarda la foto del registro;
# lo que se comparte es el archivo, que es el dato.
EXTERNOS_GLOBALES = dict(luz_m=3.0, L_hidraulico_m=120.0, TW_m=None,
                         longitud_m=None, categoria_tr=None)
EXTERNOS_POR_PUNTO = {"C-01": {"Q_m3s": 0.65, "S_conducto": 0.004}}

# Los opcionales, con el valor que su consumidor YA aplica por defecto.
# No es una declaracion de proyecto: es el instrumento de medida, y esta
# elegido para no mover nada. `v_max_concreto_eleccion` = 6.0 es el maximo de
# la fila de concreto de la Tabla N 10, que es lo que rige sin declarar; el
# riesgo del Propietario repite los maximos recomendados de la Tabla N 02 para
# la fila que esta corrida usa.
# El esviaje maximo (C10, PC-32) estuvo aqui hasta T-6 de la cadena T, que
# le dio valor (45 grados) y lo saco de los opcionales: desde entonces lo
# invoca la corrida de perfil sin declararlo (G3 de 7.B) y lo mide la primera
# corrida, no esta.
OPCIONALES_PARA_MEDIR = {
    "v_max_concreto_eleccion": 6.0,
    "riesgo_admisible_propietario": {"quebrada_importante": {"R": 0.30, "n": 25}},
    # VE-5 (ficha T8-11): un techo cualquiera; esta corrida no declara datos
    # de la Fase 6, de modo que no sale ningun aviso y nada se mueve.
    "techos_de_transcripcion_fase_6": {"D84_m": 4.0},
    # Fase 10 con bordillo (2026-12-02): el tipo de drenaje que la Fase 10
    # aplica sin declararlo, la cuneta. Nada se mueve; B-01 lo lee.
    "tipo_drenaje_longitudinal": "cuneta",
}


def _correr(alcance, opcionales=None):
    """
    Una corrida limpia, con la foto del registro de usos acotada a ella.

    Desde EXT-4 la foto la toma `cli.correr`: vacia el registro al entrar y
    lo captura al salir en `Informe.contexto`, de modo que lo que aqui se
    lee es lo que ESTA corrida invoco y no la suma de la sesion de pruebas.
    Los opcionales se declaran antes y se retiran despues por el camino
    publico.
    """
    externos = cli.cargar_datos_externos(None, EXTERNOS_GLOBALES)
    for id_punto, datos in EXTERNOS_POR_PUNTO.items():
        externos.por_punto.setdefault(id_punto, {}).update(
            {clave: cli.DatoDeclarado(clave, valor, "datos del expediente")
             for clave, valor in datos.items()})
    try:
        for clave, valor in (opcionales or {}).items():
            ca.establecer_valor_dinamico(clave, valor)
        informe = cli.correr(CSV_PERFIL, externos, alcance=alcance)
        return {c for c in informe.contexto.criterios_usados
                if c in ca.CRITERIOS}
    finally:
        for clave in (opcionales or {}):
            ca.quitar_valor_dinamico(clave)


@pytest.fixture(scope="module")
def usados_perfil():
    return _correr(cli.ALCANCE_PERFIL)


@pytest.fixture(scope="module")
def usados_expediente():
    return _correr(cli.ALCANCE_EXPEDIENTE)


@pytest.fixture(scope="module")
def usados_perfil_con_opcionales():
    return _correr(cli.ALCANCE_PERFIL, OPCIONALES_PARA_MEDIR)


@pytest.fixture(scope="module")
def diferidos_perfil():
    """
    Los criterios cuya etapa la corrida de perfil DECLARO diferida.

    No se afirma cuales son: se leen de los bloqueos que la propia corrida
    marco `diferido_por_alcance`. Son V5 y V8, que a perfil se INTENTAN y cuyo
    fallo se difiere; sus criterios se invocan y no bloquean.
    """
    externos = cli.cargar_datos_externos(None, EXTERNOS_GLOBALES)
    for id_punto, datos in EXTERNOS_POR_PUNTO.items():
        externos.por_punto.setdefault(id_punto, {}).update(
            {clave: cli.DatoDeclarado(clave, valor, "datos del expediente")
             for clave, valor in datos.items()})
    informe = cli.correr(CSV_PERFIL, externos, alcance=cli.ALCANCE_PERFIL)
    return {b.criterio for _id, b in informe.diferidos() if b.criterio}


# ===========================================================================
# Las dos direcciones
# ===========================================================================

def test_todo_criterio_marcado_de_perfil_lo_invoca_la_corrida_de_perfil(
        usados_perfil, usados_expediente, usados_perfil_con_opcionales):
    """
    Primera direccion: si dice perfil, la corrida de perfil lo tiene que tocar.

    EL UNIVERSO ES LO QUE ALGUNA CORRIDA INVOCA, y esa acotacion es la unica
    honesta: de un criterio que ninguna corrida alcanza no se puede afirmar
    nada por esta via, y se comprueba en el test de mas abajo. Lo que este
    cierra es el hueco que dejaba la comprobacion en una sola direccion: un
    criterio invocado a expediente y marcado de perfil pasaria inadvertido,
    y con el la promesa del filtro --- "estos son los que este alcance puede
    necesitar" --- seria falsa por exceso.
    """
    alcanzados = usados_perfil | usados_expediente | usados_perfil_con_opcionales
    de_perfil = [c for c in alcanzados
                 if ca.CRITERIOS[c].nivel == ca.NIVEL_PERFIL]
    assert de_perfil, "sin criterios de perfil invocados no se mide nada"
    for clave in sorted(de_perfil):
        assert clave in usados_perfil or clave in usados_perfil_con_opcionales, (
            f"'{clave}' esta clasificado como de PERFIL y ninguna corrida de "
            "perfil lo invoca. O es de expediente, o su etapa dejo de correr "
            "al alcance de perfil")


def test_ningun_criterio_marcado_de_expediente_lo_invoca_la_corrida_de_perfil(
        usados_perfil, usados_perfil_con_opcionales, diferidos_perfil):
    """
    Segunda direccion, y es la que sostiene el filtro: si dice expediente, la
    corrida de perfil NO lo puede invocar.

    La excepcion no se afirma, se lee: V5 y V8 se intentan a perfil y su fallo
    se difiere, de modo que sus criterios SI se invocan sin ser de perfil. Los
    que la corrida marco `diferido_por_alcance` quedan fuera del reproche ---
    y esa marca la pone la corrida, no este test.
    """
    for clave in sorted(usados_perfil | usados_perfil_con_opcionales):
        if ca.CRITERIOS[clave].nivel != ca.NIVEL_EXPEDIENTE:
            continue
        assert clave in diferidos_perfil, (
            f"'{clave}' esta clasificado como de EXPEDIENTE y la corrida de "
            "perfil lo invoca sin que su etapa quede diferida. El filtro de "
            "alcance lo estaria escondiendo de quien tiene que declararlo")


# ===========================================================================
# Lo que ninguna corrida alcanza
# ===========================================================================

def test_lo_que_ninguna_corrida_invoca_se_clasifica_por_su_consumidor(
        usados_perfil, usados_expediente, usados_perfil_con_opcionales):
    """
    La via debil, y esta separada para que se vea que lo es.

    Un criterio que ninguna corrida invoca no se puede medir. Lo unico que
    queda es el censo: si esta marcado de EXPEDIENTE, ninguno de sus
    consumidores puede ser un modulo que la corrida de perfil ejecute. La
    lista de modulos que el alcance no ejecuta sale de
    `cli.MODULOS_DIFERIDOS_POR_ALCANCE`, que es la MISMA que consultan los dos
    saltos de `correr_punto` y `correr`.
    """
    alcanzados = usados_perfil | usados_expediente | usados_perfil_con_opcionales
    diferidos = set(cli.MODULOS_DIFERIDOS_POR_ALCANCE[cli.ALCANCE_PERFIL])
    sin_medir = [c for c in sorted(ca.CRITERIOS) if c not in alcanzados]
    assert sin_medir, "si todo se mide, este test sobra y hay que retirarlo"
    for clave in sin_medir:
        consumidores = set(ve.variable(clave).consumido_por)
        corren_a_perfil = consumidores - diferidos
        if clave in DE_UNA_VERIFICACION_DIFERIDA:
            # El modulo corre a perfil; la VERIFICACION que lo lee, no.
            assert DE_UNA_VERIFICACION_DIFERIDA[clave] in \
                cli.VERIFICACIONES_DIFERIDAS_POR_ALCANCE[cli.ALCANCE_PERFIL]
            assert consumidores == {"M5_verificaciones"}, clave
            continue
        if clave in DETRAS_DEL_CABEZAL:
            # M12 corre a perfil (el cuadro de compatibilidad); sus metrados,
            # que son los que leen estos criterios, van detras de la Fase 9.
            assert DETRAS_DEL_CABEZAL[clave] in diferidos, clave
            assert corren_a_perfil == {"M12_metrados"}, clave
            continue
        if clave in DE_UNA_ALTERNATIVA_NO_DE_ARCHIVO:
            # V7 corre a perfil, y lo lee solo con una alternativa de otro
            # criterio que el archivo no trae.
            otro, alternativa = DE_UNA_ALTERNATIVA_NO_DE_ARCHIVO[clave]
            assert ca.CRITERIOS[otro].valor != alternativa, clave
            assert corren_a_perfil == {"M5_verificaciones"}, clave
            continue
        if ca.CRITERIOS[clave].nivel == ca.NIVEL_EXPEDIENTE:
            assert not corren_a_perfil, (
                f"'{clave}' esta clasificado como de EXPEDIENTE y el censo le "
                f"encuentra consumidores que la corrida de perfil SI ejecuta: "
                f"{sorted(corren_a_perfil)}")
        else:
            # SIN NINGUN CONSUMIDOR NO HAY CONTRADICCION QUE DENUNCIAR, y esta
            # rama lo tuvo que aprender de un caso vivo:
            # 'homogeneidad_serie_fen' es un vacio de perfil declarado --- la
            # serie de caudales por FEN no ha llegado --- cuya fase (1-bis,
            # hidrologia) todavia no esta ensamblada, de modo que no lo invoca
            # nadie y aun asi frena el perfil. `variables_sin_consumidor()`
            # existe justamente para distinguir "se olvido cablearlo" de "su
            # fase no existe todavia", y su `fase_declarada` dice cual es.
            # Lo que SI es una contradiccion --- y es lo que queda comprobado
            # --- es declararlo de perfil cuando TIENE consumidores y todos
            # son modulos que el alcance de perfil no ejecuta.
            assert corren_a_perfil or not consumidores, (
                f"'{clave}' esta clasificado como de PERFIL y todos sus "
                f"consumidores ({sorted(consumidores)}) son modulos que la "
                "corrida de perfil no ejecuta: la clasificacion contradice al "
                "censo")


# --- T-7b --- UN CRITERIO DE EXPEDIENTE CUYO MODULO CORRE A PERFIL. El censo
# de `variables_entrada` es por MODULO, y M5 corre en los dos alcances; pero
# a perfil se difieren dos de sus VERIFICACIONES, V5 y V8
# (`VERIFICACIONES_DIFERIDAS_POR_ALCANCE`), y este criterio solo lo lee V8, y
# solo despues de 'TR_evento_extremo' y de los dos datos del evento. Ninguna
# corrida de este archivo llega a el (V8 se detiene antes, en el TR), de modo
# que no se mide; lo mide `tests/test_t7b_cabezal_estabilidad.py`, que corre
# V8 de punta a punta. Que solo lo lee V8 se comprueba abajo, por AST.
#
# --- VE-4c --- Y un SEGUNDO, de V5: 'sobreelevacion_admisible_remanso_m', el
# fin del perfil de remanso, que solo lee V5 con 'remanso_derecho_via' =
# «perfil_de_remanso_paso_a_paso» (`M5._v5_perfil_de_remanso`). V5 se detiene
# antes, en el metodo vacio, y lo mide `tests/test_ve4c_v5_remanso.py`. El
# test de abajo pasa a decir, por clave, QUE FUNCION de M5 es la unica que lo
# lee.
DE_UNA_VERIFICACION_DIFERIDA = {
    "umbral_no_colapso_evento_extremo": "V8",
    "sobreelevacion_admisible_remanso_m": "V5",
    # --- VE-4d --- los dos del desborde admitido, que V8 lee solo con ese
    # umbral declarado; los mide tests/test_ve4d_v8_desborde.py.
    "caudal_unitario_admisible_desborde_m2s": "V8",
    "coeficientes_desborde_plataforma": "V8",
}
FUNCION_QUE_LO_LEE = {
    "umbral_no_colapso_evento_extremo": "v8_evento_extremo",
    "sobreelevacion_admisible_remanso_m": "_v5_perfil_de_remanso",
    "caudal_unitario_admisible_desborde_m2s": "v8_evento_extremo",
    "coeficientes_desborde_plataforma": "v8_evento_extremo",
}

# --- VE-2 (c2) --- UN CRITERIO QUE SOLO UNA ALTERNATIVA DE PERFIL LEE. El
# peso saturado del relleno es del cabezal (Fase 9, expediente), y desde
# VE-2 lo lee tambien V7 (Fase 5), pero solo con 'nivel_agua_diseno_v7' =
# 'nf_del_punto' y el nivel sobre la clave (`M8.peso_relleno_bajo_el_
# nivel_kn_m`). Con el valor de archivo ninguna corrida de este archivo lo
# invoca, y el censo estatico le encuentra a M5 por la cadena de llamadas.
# VE-2 lo dejo de expediente por una tension entre dos guardias (un
# `de_ensayo` no admite ventana y un [A] de perfil la exigia), y con la
# alternativa declarada una corrida de perfil se detenia en un vacio que el
# filtro de perfil escondia. La revision de VE-2 (M3) lo RECLASIFICO a
# perfil --la regla 3 de `_verificar_nivel` exime al dato de ensayo de la
# ventana-- y lo MIDE con esa alternativa
# `tests/test_ve2_revision_m3_m4.py::test_m3_medido_la_corrida_de_perfil_lo_
# invoca_sin_diferir`. Que su unico consumidor de perfil sea V7 lo comprueba
# la rama de arriba.
# --- VE-5 met --- LOS CRITERIOS DE LOS METRADOS DE LA FASE 11. El censo de
# `variables_entrada` es por MODULO, y M12 corre en los dos alcances --- la
# fila del cuadro de compatibilidad rasante-alcantarilla es de todo punto ---;
# pero sus METRADOS, los unicos que leen estos tres criterios, los arma
# `servicio._fase_11_metrados` solo con el cabezal del punto, detras de
# `_fase_9`, y la Fase 9 la difiere el alcance de perfil. Ninguna corrida de
# este archivo llega a un cabezal a expediente; los mide
# `tests/test_M12_metrados.py` sobre la corrida de referencia
# `expediente_cabezal`.
DETRAS_DEL_CABEZAL = {
    "sobreancho_excavacion_estructuras_m": "M9_cabezal",
    "incremento_acero_por_despiece": "M9_cabezal",
    "clase_concreto_losa_entrega": "M9_cabezal",
    # --- cierre C2 --- el relleno, la cama del marco y el revestimiento.
    "relleno_estructuras_sobre_clave_m": "M9_cabezal",
    "cama_marco": "M9_cabezal",
    "revestimiento_talud_entrada": "M9_cabezal",
    # --- relleno con la geometria real --- las secciones del relleno.
    "separacion_secciones_relleno_m": "M9_cabezal",
    # --- cierre de E4/E5 --- el acero de la losa arriostrante.
    "acero_refuerzo_cabezal": "M9_cabezal",
    "catalogo_barras_refuerzo_cabezal": "M9_cabezal",
    "regla_minimos_constructivos_cabezal": "M9_cabezal",
    "regimen_cortante_muro_e060_art_11_10_2": "M9_cabezal",
    "fc_cabezal_mpa": "M9_cabezal",
    "cuantia_vertical_cortante_alto_e060_art_11_10_10_3": "M9_cabezal",
    "cortante_alto_muro_e060_art_11_10_10_2": "M9_cabezal",
}

DE_UNA_ALTERNATIVA_NO_DE_ARCHIVO = {
    "peso_especifico_saturado_relleno_kn_m3": ("nivel_agua_diseno_v7",
                                               "nf_del_punto"),
}


def test_el_criterio_de_la_verificacion_diferida_solo_lo_lee_esa_verificacion():
    import ast
    from src.modulos import M5_verificaciones as M5

    arbol = ast.parse(Path(M5.__file__).read_text(encoding="utf-8"))
    for clave, codigo in DE_UNA_VERIFICACION_DIFERIDA.items():
        constantes = [n.targets[0].id for n in arbol.body
                      if isinstance(n, ast.Assign)
                      and isinstance(n.value, ast.Constant)
                      and n.value.value == clave]
        assert len(constantes) == 1, clave
        lectoras = {f.name for f in arbol.body
                    if isinstance(f, ast.FunctionDef)
                    and any(isinstance(n, ast.Name) and n.id == constantes[0]
                            for n in ast.walk(f))}
        assert lectoras == {FUNCION_QUE_LO_LEE[clave]}, (clave, codigo,
                                                         lectoras)


# LOS OCHO QUE ESTE ARCHIVO NO PUEDE COMPROBAR, censados en vez de omitidos.
#
# Se llego a esta lista POR MUTACION, que es la unica forma de saber que
# comprueba de verdad un test: se le cambio el nivel a uno de los trece que S21
# midio y se miro si la suite moria. Murieron cuatro de cinco mutantes; el que
# sobrevivio fue 'demanda_sismica_licuefaccion' de expediente a perfil, y
# sobrevivio por una razon estructural y no por un descuido del test --- no lo
# consume NINGUN modulo, asi que ninguna corrida lo puede invocar y el censo no
# tiene consumidor que contradiga. De un criterio asi, el nivel es un argumento
# y no una medida.
#
# El censo se fija aqui por lo mismo que CLAUDE.md fija el de los dos `inf`
# deliberados: lo que no se puede comprobar se declara, para que no crezca en
# silencio. Si aparece un decimo, este test falla y obliga a decidir --- o se
# cablea su consumidor, o se admite que su nivel es una declaracion.
SIN_CONSUMIDOR_Y_SIN_MEDIDA = (
    # 'Mw_licuefaccion', 'PERFIL_SUELO_PRESUNTO' y
    # 'demanda_sismica_licuefaccion' SALIERON DE ESTE CENSO EN VE-5 (lote
    # catlic): los consume la Fase 0-bis (`ML_licuefaccion`), que la corrida
    # de perfil difiere entera; la demanda la mide la corrida de expediente
    # y los otros dos los mide tests/test_ve5_catlic.py.
    # 'angulo_aletas' SALIO DE ESTE CENSO EN T-7a: tiene consumidor
    # (`M9.embocadura_del_punto`, que corre antes de la Fase 4) y su nivel de
    # perfil lo mide la corrida de perfil de este mismo archivo.
    # 'c_phi_fundacion' SALIO DE ESTE CENSO EN T-7b: tiene consumidor (el
    # ensamble de estabilidad de M9, `suelo_de_fundacion`), que la Fase 9
    # ejecuta a nivel de expediente y el de perfil difiere.
    # 'capacidad_portante_adm' SALIO DE ESTE CENSO EN VE-5 (ficha T7B-04):
    # tiene consumidor (`M9.suelo_de_fundacion`, la presion admisible de
    # corredor cuando 'c_phi_fundacion' no la trae).
    # 'clase_sitio' SALIO EN VE-5 (catlic): la contrasta con 'F_pga'
    # `ML.contrastar_clase_sitio` cuando el EMS la declara.
    # T1: la eleccion de edicion para las fuentes con edicion posterior
    # detectada. No es una magnitud y ningun modulo la consume; su nivel
    # (expediente) es el argumento escrito junto al campo.
    "edicion_que_rige_el_expediente",
    # EXT-6: la mitad LEGAL de esa eleccion (el Manual de Puentes, derogado
    # por RD), partida del criterio tecnico por EXT-N-01/PC-26. Tampoco es
    # una magnitud y ningun modulo la consume.
    "edicion_legal_que_rige_el_expediente",
    # 'homogeneidad_serie_fen' SALIO DE ESTE CENSO EN T-1: tiene consumidor
    # (`MH_hidrologia.precipitacion_de_diseno`), y su nivel de perfil lo mide
    # una corrida de perfil con cuencas y estacion en
    # `tests/test_t1_hidrologia.py`, junto con los tres criterios nuevos de
    # la hidrologia. Las tres corridas de este archivo traen `Q_m3s` lleno y
    # no llegan a ellos.
)


def test_el_censo_de_lo_que_no_se_puede_medir_no_crece_en_silencio():
    """
    El limite de este archivo, escrito como dato.

    Los SIETE (diez entre EXT-6 y T-1, que le dio consumidor a
    'homogeneidad_serie_fen'; nueve hasta T-7a y ocho hasta T-7b, que se lo
    dieron a 'angulo_aletas' y a 'c_phi_fundacion': contado de nuevo en las
    correcciones de T-11, H11, porque este docstring seguia diciendo
    «nueve» y CLAUDE.md «ocho») no tienen consumidor: ninguna corrida los
    invoca y el censo de `variables_entrada` no puede contradecir su nivel.
    Su clasificacion se defiende con el argumento que cada uno escribe junto
    a `nivel`, y esa es la unica defensa que tienen. Lo que se comprueba
    aqui es que sean estos siete y no ocho.
    """
    sin_consumidor = tuple(sorted(c for c in ca.CRITERIOS
                                  if not ve.variable(c).consumido_por))
    assert sin_consumidor == tuple(sorted(SIN_CONSUMIDOR_Y_SIN_MEDIDA))


def test_lo_que_no_se_puede_medir_dice_al_menos_por_que_no_lo_invoca_nadie():
    """
    Un criterio sin consumidor tiene dos lecturas opuestas --- se olvido
    cablearlo, o su fase no existe todavia --- y desde fuera no se distinguen.
    El que no llene `sin_consumidor` tiene que decirlo en su fase declarada,
    que es la otra via que el censo ofrece.
    """
    for clave in SIN_CONSUMIDOR_Y_SIN_MEDIDA:
        razon = ca.CRITERIOS[clave].sin_consumidor or ve.variable(clave).fase
        assert razon.strip(), (
            f"'{clave}' no lo invoca nadie y no dice por que: su nivel queda "
            "sin nada que lo sostenga")


def test_ningun_criterio_se_queda_sin_nivel():
    """
    Los trece que quedaban se midieron en S21. La guardia
    `_verificar_nivel` solo lo exige a los criterios SIN VALOR, de modo que
    uno nuevo con valor puede volver a nacer sin clasificar: aqui se ve.

    No es una regla nueva sobre el archivo --- el filtro MUESTRA lo que no
    sabe clasificar, que es la direccion segura ---, es la constancia de que
    hoy no queda ninguno.
    """
    sin_nivel = sorted(c for c in ca.CRITERIOS if not ca.CRITERIOS[c].nivel)
    assert not sin_nivel, (
        "criterios sin nivel declarado: " + ", ".join(sin_nivel))


# ===========================================================================
# El filtro que se apoya en todo lo anterior
# ===========================================================================

def test_el_filtro_de_alcance_no_esconde_nada_que_la_corrida_invoque(
        usados_perfil, usados_perfil_con_opcionales, diferidos_perfil):
    """
    El contrato del filtro, dicho sobre el filtro y no sobre el campo.

    `criterios_del_alcance` lee `nivel`, de modo que este test es consecuencia
    de los dos de arriba --- y se escribe igual, porque lo que la GUI llama es
    esta funcion y es su promesa la que hay que poder citar.
    """
    visibles = set(ca.criterios_del_alcance(cli.ALCANCE_PERFIL))
    for clave in sorted(usados_perfil | usados_perfil_con_opcionales):
        if clave in diferidos_perfil:
            continue
        assert clave in visibles, (
            f"el filtro de alcance perfil esconde '{clave}', que la corrida de "
            "perfil invoca sin diferirlo")


def test_el_filtro_de_expediente_no_esconde_nada():
    """
    El alcance de expediente no difiere ninguna etapa, asi que no puede
    esconder ninguna fila. Es lo que hace del filtro una consecuencia del
    alcance y no una preferencia de quien mira.
    """
    assert set(ca.criterios_del_alcance(cli.ALCANCE_EXPEDIENTE)) == set(ca.CRITERIOS)
    assert cli.MODULOS_DIFERIDOS_POR_ALCANCE[cli.ALCANCE_EXPEDIENTE] == ()


def test_el_alcance_desconocido_no_devuelve_una_lista_vacia():
    """
    Un alcance mal escrito tiene que fallar, no filtrar a cero: una tabla
    vacia se lee como "no queda nada por declarar", que es la lectura mas
    peligrosa que esta pestana puede dar.
    """
    with pytest.raises(ValueError, match="alcance desconocido"):
        ca.criterios_del_alcance("perfíl")


# ===========================================================================
# La declaracion de modulos diferidos, contra lo que la corrida declara
# ===========================================================================

def test_los_modulos_diferidos_coinciden_con_lo_que_la_corrida_difiere():
    """
    `MODULOS_DIFERIDOS_POR_ALCANCE` no puede quedarse describiendo un salto que
    el codigo ya no hace. Los dos `if` de `correr_punto` y `correr` lo
    consultan, asi que lo que queda por comprobar es lo otro: que la corrida
    de perfil deje constancia de haber diferido las dos fases que ese
    diccionario nombra, y ninguna mas.
    """
    externos = cli.cargar_datos_externos(None, EXTERNOS_GLOBALES)
    for id_punto, datos in EXTERNOS_POR_PUNTO.items():
        externos.por_punto.setdefault(id_punto, {}).update(
            {clave: cli.DatoDeclarado(clave, valor, "datos del expediente")
             for clave, valor in datos.items()})
    informe = cli.correr(CSV_PERFIL, externos, alcance=cli.ALCANCE_PERFIL)
    fases = {b.fase for _id, b in informe.diferidos()
             if b.tipo == "DiferidoPorAlcance"}
    assert cli.FASE_ESTRUCTURAL in fases
    assert cli.FASE_CABEZAL in fases
    # El modulo que nombra cada fase diferida sale del rotulo, que es donde
    # `cli` lo escribe: "Fase 8 - Estructural del conducto (M8)".
    # Un submodulo de fase lleva la sigla de su fase con una letra
    # minuscula detras: M8b (losas de aproximacion) corre dentro de la Fase 8
    # y su rotulo es el de M8.
    for modulo in cli.MODULOS_DIFERIDOS_POR_ALCANCE[cli.ALCANCE_PERFIL]:
        sigla = re.match(r"M[0-9A-Z]+", modulo.split("_")[0]).group(0)
        assert any(f"({sigla})" in fase for fase in fases), (
            f"'{modulo}' figura como diferido a perfil y ninguna fase diferida "
            "de la corrida lo nombra")
