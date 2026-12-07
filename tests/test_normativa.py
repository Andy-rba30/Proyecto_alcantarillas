"""
tests/test_normativa.py
=======================
La guardia ESTRUCTURAL del registro normativo: T1, T4, T7 y T10-T22 de la §9.1
de `docs/diseno_registro_normativo.md`.

No abre ningun PDF y corre en milisegundos. Los que SI abren PDF -- T0, T2,
T3, T5 y T6, los que hacen verdadera la palabra «verificado» -- viven en
`tests/test_normativa_pdf.py` y se saltan si PyMuPDF no esta instalado.

QUE VIGILA ESTA GUARDIA, dicho de una vez. Que una cita no pueda pudrirse en
silencio. El hallazgo que abrio el cluster C11 -- el numeral 2.1.4.3.9, que
resulto titularse «Aparatos de Apoyo», propagado a seis puntos del repositorio
como seis cadenas independientes -- no fue un descuido: fue la consecuencia de
que una cita en prosa NO TIENE IDENTIDAD. Estos tests existen para que la
siguiente no pueda comportarse asi.
"""

import functools

import pytest

from src.normativa import registro as _registro
from src.normativa.discrepancias import DISCREPANCIAS
from src.normativa.esquema import (
    Acotada,
    AfirmacionNegativa,
    Caracter,
    Catalogo,
    Cita,
    ConjuntoDeMaximos,
    Efecto,
    ErrorDeRegistro,
    Fuente,
    Integra,
    Interpretacion,
    IntervaloAdmisible,
    NoUsada,
    OrdenDeAplicacion,
    PendienteDeCondicion,
    PisoUnico,
    POR_TRANSCRIBIR,
    ROTULOS_DE_RANGO,
    QuePasaFuera,
    SinDeterminar,
    TechoUnico,
    Usada,
    VERBO_COMPATIBLE_CON,
    Verbatim,
    esta_por_transcribir,
)


@pytest.fixture(scope="module")
def reg():
    return _registro.construir()


# ===========================================================================
# T1 - un Catalogo no puede ser la fuente de una cita
# ===========================================================================

def test_T1_toda_cita_resuelve_a_una_fuente_y_ninguna_a_un_catalogo(reg):
    """
    Es el cierre estructural de `NOR-PRO-01` / `NOR-PRO-02`: los topes de
    diametro se imprimian atribuidos a AASHTO M170 y ASTM A760 -- normas que
    tabulan hasta 3600 mm -- y descartaban material en silencio con una cita
    que ninguna norma sostiene. Un tope de catalogo no tiene numeral, y el
    sistema de tipos ya no le deja fingir que lo tiene.
    """
    ids_fuente = set(reg.ids_de_fuente())
    for c in reg.citas:
        assert c.fuente_id in ids_fuente, f"{c.id}: fuente inexistente"
    for cat in reg.catalogos:
        with pytest.raises(KeyError, match="Catalogo"):
            reg.fuente(cat.id)


def test_T1_un_catalogo_declara_que_norma_NO_lo_sostiene():
    with pytest.raises(ErrorDeRegistro):
        Catalogo(id="X", titulo="x", proveedor_o_ambito="x",
                 que_norma_NO_lo_sostiene="")


# ===========================================================================
# T4 - integridad referencial
# ===========================================================================

def test_T4_todo_id_referenciado_existe(reg):
    """El id que apunta a nada: la version moderna de la referencia rota."""
    problemas = reg.problemas_de_integridad()
    assert not problemas, "\n  ".join(("integridad referencial rota:", *problemas))


def test_T4_ninguna_cita_queda_huerfana(reg):
    """
    Una cita que nadie referencia es una cita que nadie puede haber
    comprobado: o sostiene algo o sobra. Se admiten dos excepciones, y las dos
    llevan su razon escrita en el propio objeto:

      - las citas que DECLARAN un defecto (el numeral retirado de
        `MP.2.1.4.3.9`), que existen para que el error tenga donde estar dicho;
      - las que sostienen un valor de `constantes_normativas.py` sin pasar por
        una tabla (las que el archivo consume por `_reg.cita(...)`).

    Ambas se reconocen porque `constantes_normativas` las nombra.
    """
    from src import constantes_normativas as CN

    def _textos(v):
        if isinstance(v, str):
            yield v
        elif isinstance(v, dict):
            for x in v.values():
                yield from _textos(x)
        elif isinstance(v, (list, tuple)):
            for x in v:
                yield from _textos(x)

    consumidas = {t for nombre in dir(CN) if not nombre.startswith("_")
                  for t in _textos(getattr(CN, nombre))}
    referenciadas = reg.citas_referenciadas()
    huerfanas = []
    for c in reg.citas:
        if c.id in referenciadas:
            continue
        if any(c.numeral in texto for texto in consumidas):
            continue
        huerfanas.append(c.id)
    assert not huerfanas, (
        "citas que no sostienen nada y que nadie referencia: "
        f"{huerfanas}. O tienen consumidor, o declaran un defecto y lo dicen "
        "en su `nota`, o sobran")


# ===========================================================================
# T7 - una Interpretacion no se serializa dentro de una cita
# ===========================================================================

def test_T7_ninguna_interpretacion_viaja_dentro_de_un_campo_de_cita(reg):
    """
    LA REINCIDENCIA QUE ESTE TEST IMPIDE. `NOR-HID-06` se cerro una vez y se
    reabrio: el bloque construido para cerrarlo rotulaba «Texto literal» dos
    composiciones que no lo eran. El defecto no fue de una constante suelta,
    fue DEL FORMATO -- y por eso la solucion tiene que ser del formato.
    """
    for c in reg.citas:
        if c.interpretacion is None:
            continue
        assert isinstance(c.interpretacion, Interpretacion)
        texto = c.texto_literal
        if isinstance(texto, Verbatim):
            assert c.interpretacion.texto not in texto.texto, (
                f"{c.id}: la interpretacion esta dentro del texto literal")


def test_T7_una_interpretacion_exige_hechos_en_contra():
    """
    Una lectura que no encuentra nada en contra no se ha buscado a si misma.
    Es lo que permite a un revisor discutir la interpretacion sin discutir la
    norma.
    """
    with pytest.raises(ErrorDeRegistro):
        Interpretacion(texto="x", en_contra=(), a_favor=("y",))


# ===========================================================================
# T11 - caracter obligatorio; verbo compatible
# ===========================================================================

def test_T11_toda_cita_declara_su_caracter(reg):
    for c in reg.citas:
        assert isinstance(c.caracter, Caracter), f"{c.id} sin caracter"


def test_T11_el_verbo_de_un_fundamento_es_compatible_con_sus_citas(reg):
    """
    Lo que impide escribir «la norma obliga a…» sobre el parrafo que dice
    «recomendandose que la velocidad minima sea igual a 0.25 m/s»
    (`NOR-MEM-01`, `MAT-O13`).
    """
    for f in reg.fundamentos:
        caracteres = {reg.cita(cid).caracter for cid in f.citas}
        admitidos = set(VERBO_COMPATIBLE_CON[f.verbo])
        assert caracteres & admitidos, (
            f"fundamento {f.id}: verbo {f.verbo.value} sobre citas "
            f"{[c.value for c in caracteres]}")


# ===========================================================================
# T12 - los tres ejes de «parcial» llevan su razon
# ===========================================================================

def test_T12_una_transcripcion_acotada_dice_por_que_y_donde_leer_el_resto(reg):
    for t in reg.tablas:
        if isinstance(t.alcance, Acotada):
            assert t.alcance.razon.strip()
            assert t.alcance.que_queda_fuera.strip()
            assert t.alcance.donde_leerlo.strip()


def test_T12_una_columna_o_fila_no_usada_dice_por_que(reg):
    """
    NO es un defecto que el calculo use una parte: es informacion, y
    `por_que_no` es lo que la ventana pinta en el sitio donde nace la duda.
    Una columna sin razon declarada no compila el registro.
    """
    for t in reg.tablas:
        for e in (*t.columnas, *t.filas):
            if isinstance(e.uso, NoUsada):
                assert e.uso.por_que_no.strip(), f"{t.id}: {e.id} sin razon"


def test_T12_acotada_sin_razon_no_se_puede_construir():
    with pytest.raises(ErrorDeRegistro):
        Acotada(razon="", que_queda_fuera="x", donde_leerlo="y")
    with pytest.raises(ErrorDeRegistro):
        NoUsada(por_que_no="   ")


def test_T12_pendiente_no_es_lo_mismo_que_no_usada(reg):
    """
    LA DISTINCION QUE HACE POSIBLE DECLARAR «completa de uso parcial» SIN QUE
    PAREZCA QUE SE ESCONDE ALGO. En `NoUsada` la decision esta tomada y
    razonada -- la columna NORMAL de la Tabla Nº 09 --; en
    `PendienteDeCondicion` FALTA UN DATO y el calculo se detiene -- las dos
    filas multicarril del Cuadro 4.1 --. Confundirlas es lo que hacia
    imposible declarar la primera.
    """
    pendientes = reg.elecciones_pendientes()
    assert pendientes, (
        "el registro no declara ninguna eleccion pendiente; el Cuadro 4.1 "
        "tiene dos filas que dependen de `carriles_por_sentido`")
    for donde, condicion_id in pendientes:
        assert reg.condicion(condicion_id) is not None, (
            f"{donde} apunta a la condicion «{condicion_id}», que no existe")


# ===========================================================================
# T13 / T14 - lo que el calculo consume esta transcrito, y coincide
# ===========================================================================

def test_T13_toda_vista_de_calculo_declarada_existe_de_verdad(reg):
    """
    Si una tabla declara que de ella se deriva `MANNING`, ese nombre tiene que
    existir. Es la mitad barata de T14.

    LOS DOS SITIOS DONDE PUEDE VIVIR UNA VISTA, y no es lo mismo: una tabla
    [N] deriva en `constantes_normativas` y una tabla que cubre un vacio
    peruano -- la 5.10.1-1 y la 12.6.6.3-1 de AASHTO -- deriva en una clave de
    `criterios_adoptados`, porque el valor es [C]. Aceptar los dos sitios NO
    es relajar el test: lo que se comprueba es que el nombre EXISTA, y una
    clave inexistente de criterios falla igual que un atributo inexistente de
    constantes.
    """
    from src import constantes_normativas as CN
    from src import criterios_adoptados as ca
    for t in reg.tablas:
        for vista in t.vistas_de_calculo:
            assert hasattr(CN, vista) or vista in ca.CRITERIOS, (
                f"{t.id} declara la vista `{vista}`, que no existe ni en "
                "constantes_normativas ni como clave de criterios_adoptados")


def test_T14_las_vistas_derivadas_coinciden_con_su_transcripcion(reg):
    """
    D2: la vista de calculo se DERIVA de la transcripcion, no se copia. Este
    test lo comprueba sobre las que el codigo ya deriva, para que si alguien
    vuelve a escribir el numero a mano, las dos copias diverjan y se vea.
    """
    from src import constantes_normativas as CN

    t09 = reg.tabla("MC_HHD.T09")
    assert CN.MANNING == {t09.clave_corta(f): (f.valores["minimo"],
                                               f.valores["maximo"])
                          for f in t09.filas}
    t10 = reg.tabla("MC_HHD.T10")
    assert CN.V_MAX == {t10.clave_corta(f): f.valores["velocidad"].valores
                        for f in t10.filas}
    c41 = reg.tabla("MS.C41")
    assert CN.CALICATAS_POR_SENTIDO == {c41.clave_corta(f): f.valores["por_sentido"]
                                        for f in c41.filas}
    # La Tabla A.1 de HDS-5, que C2 paso al patron: hasta entonces
    # `HDS5_INLET` estaba escrito a mano con los mismos numeros que la
    # transcripcion ya traia. `Ks` NO entra en esta comprobacion porque no es
    # columna de la tabla -- lo fija el num. A.2.1 sobre la configuracion de
    # borde --, y por eso se comprueba aparte en
    # `test_ks_esta_en_todas_las_cartas_de_la_tabla_a1`.
    ta1 = reg.tabla("HDS5_3ED.TA1")
    assert {k: {c: v for c, v in fila.items() if c != "Ks"}
            for k, fila in CN.HDS5_INLET.items()} == {
        ta1.clave_corta(f): {"K": f.valores["K"], "M": f.valores["M"],
                             "c": f.valores["c"], "Y": f.valores["Y"],
                             "forma": f.valores["equation_form"]}
        for f in ta1.filas}
    # La Tabla 5.10.1-1 de AASHTO: la vista NO vive en constantes_normativas
    # sino en una clave de criterios, porque el valor es [C]. Era el ultimo
    # dict de 63 numeros copiado a mano que quedaba en el expediente.
    from src import criterios_adoptados as ca
    t5101 = reg.tabla("AASHTO_LRFD_9.T5.10.1-1")
    assert ca.valor("tabla_recubrimiento_aashto_mm") == {
        t5101.clave_corta(f): {"A": f.valores["cat_a_mm"],
                               "B": f.valores["cat_b_mm"],
                               "C": f.valores["cat_c_mm"]}
        for f in t5101.filas}


def test_T14_la_conversion_a_mm_de_la_tabla_de_aashto_es_exacta(reg):
    """
    La pulgada es lo IMPRESO y el milimetro es la conversion del proyecto. Las
    dos viajan juntas en cada fila precisamente para que esto se pueda
    comprobar: de redondear mal esta conversion salio el «75 mm» que el
    expediente arrastro donde la fuente escribe 3.0 in = 76.2 mm.
    """
    from src.constantes_fisicas import PULGADA_EN_MM
    t5101 = reg.tabla("AASHTO_LRFD_9.T5.10.1-1")
    for f in t5101.filas:
        for cat in ("a", "b", "c"):
            assert f.valores[f"cat_{cat}_mm"] == pytest.approx(
                f.valores[f"cat_{cat}_in"] * PULGADA_EN_MM), (
                f"{f.id}, categoria {cat.upper()}: el mm no es la pulgada "
                "impresa por 25.4")


# ===========================================================================
# T15 - advertir no puede ser la salida comoda
# ===========================================================================

def test_T15_una_condicion_que_no_bloquea_lleva_su_justificacion(reg):
    """
    D4 invertida: lo indeterminado bloquea, y lo que NO bloquea es lo que hay
    que justificar. `NOR-HDS-05` es la prueba de que un esquema que solo
    bloquee es inservible -- la condicion «que el barril fluya lleno» no la
    puede evaluar este programa --, y tambien de que `ADVIERTE` no puede ser
    comodo.
    """
    for donde, cond in reg.condiciones():
        if cond.efecto_si_indeterminada is not Efecto.BLOQUEA:
            assert cond.justificacion_de_no_bloquear.strip(), (
                f"{donde}: la condicion {cond.id} no bloquea y no dice por que")


def test_T15_por_defecto_una_condicion_bloquea():
    """El valor por defecto ES la regla; desviarse exige texto."""
    from src.normativa.esquema import CondicionAplicacion, PorDatoDeSitio
    c = CondicionAplicacion(
        id="X", texto=Verbatim(texto="x", pagina_pdf=1), cita_id="Y",
        resuelve=PorDatoDeSitio(clave="z"))
    assert c.efecto_si_indeterminada is Efecto.BLOQUEA


# ===========================================================================
# T16 - todo modificador declara su orden de aplicacion
# ===========================================================================

def test_T16_todo_modificador_declara_orden_y_tiene_tramos(reg):
    """
    `orden` es el campo que puede INVERTIR QUE NORMA GOBIERNA: aplicar el 0.8
    antes o despues de cruzar fuentes da 70.0 o 60.96 mm, y con ello E.060 o
    AASHTO en la memoria. Es obligatorio y no tiene valor por defecto.
    """
    for m in reg.modificadores():
        assert isinstance(m.orden, OrdenDeAplicacion), f"{m.id} sin orden"
        assert m.tramos, f"{m.id} sin tramos"


# ===========================================================================
# T17 - una fuente ausente no sostiene un [N]
# ===========================================================================

def test_T17_una_fuente_ausente_no_tiene_archivo_ni_sha1(reg):
    for f in reg.fuentes_ausentes:
        assert f.ausente and f.ausencia is not None
        assert f.archivo_pdf is None and f.sha1 is None, (
            f"{f.id}: no hay contra que verificar y el registro no finge "
            "que lo hay")


def test_T17_ninguna_cita_se_apoya_en_una_fuente_ausente(reg):
    """
    Es la definicion misma de `[N]` en CLAUDE.md: numeral VERIFICADO. Lo que
    impide, estructuralmente, una cita como «WSDOT Hydraulics Manual (M
    23-03.12, abril 2026)» con pagina y frase que nadie abrio.
    """
    ausentes = {f.id for f in reg.fuentes_ausentes}
    for c in reg.citas:
        assert c.fuente_id not in ausentes, (
            f"{c.id} cita la fuente ausente {c.fuente_id}: se cita EL "
            "DOCUMENTO, no una pagina suya")


def test_T17_toda_ausencia_dice_que_desbloquearia_y_cuanto_cuesta(reg):
    """`que_desbloquearia` convierte la deuda en trabajo con precio."""
    for f in reg.fuentes_ausentes:
        assert f.ausencia.que_desbloquearia.strip()
        assert f.ausencia.por_que_se_cita.strip()
        assert f.ausencia.esfuerzo is not None


# ===========================================================================
# T18 - los tres «rangos» no se pueden confundir
# ===========================================================================

def test_T18_los_tres_rotulos_de_rango_son_textualmente_distintos():
    """
    §4.2 del plan: dominio fisico, rango normativo y rango de sensibilidad son
    TRES cosas que el repositorio llamaba igual. Si compartieran rotulo
    compartirian renderizador, y la ventana los enseñaria con la misma cara.
    """
    valores = list(ROTULOS_DE_RANGO.values())
    assert len(set(valores)) == len(valores)
    assert "NO es normativo" in ROTULOS_DE_RANGO["dominio_fisico"]
    assert "proyectista" in ROTULOS_DE_RANGO["sensibilidad"]


def test_T18_un_conjunto_de_maximos_no_tiene_minimo():
    """
    `NOR-HID-04`, hecho imposible de representar. Los dos numeros de la fila
    del concreto de la Tabla Nº 10 son AMBOS maximos. En cuanto eso vaya a una
    ventana rotulada «rango», el usuario leera 3.0 como minimo -- salvo que el
    objeto NO TENGA a que enlazar la casilla «desde».
    """
    fila = ConjuntoDeMaximos(valores=(3.0, 6.0), unidad="m/s", cita_id="x",
                             que_pasa_fuera=QuePasaFuera.INCUMPLE_LA_NORMA)
    assert not hasattr(fila, "minimo")
    assert "MAXIMOS" in fila.rotulo_obligatorio
    # Y una tupla de UN elemento es la forma normal, no un caso especial
    # (`NOR-HID-07`): la mamposteria trae un solo valor y escribirla (2.0, 2.0)
    # inventaba un par que la fuente no escribe.
    assert ConjuntoDeMaximos(valores=(2.0,), unidad="m/s", cita_id="x",
                             que_pasa_fuera=QuePasaFuera.INCUMPLE_LA_NORMA)


def test_T18_que_pasa_fuera_distingue_incumplir_de_no_estar_cubierto():
    """
    Sin el cuarto valor, un valor fuera de la tabla se acaba leyendo como
    incumplimiento -- que es lo contrario de lo que la fuente hace: callar.
    """
    assert QuePasaFuera.LA_FUENTE_NO_SE_PRONUNCIA != QuePasaFuera.INCUMPLE_LA_NORMA
    assert len(set(QuePasaFuera)) == 4   # literal-ok: son cuatro y solo cuatro


def test_T18_la_familia_de_rangos_no_comparte_atributos(reg):
    """
    La semantica ES el tipo: `TechoUnico` no tiene minimo, `PisoUnico` no
    tiene maximo, y solo `IntervaloAdmisible` tiene los dos. Un renderizador
    generico de «rango» es justamente la pieza que no debe existir.
    """
    techo = TechoUnico(maximo=1.0, unidad="m", cita_id="x",
                       que_pasa_fuera=QuePasaFuera.INCUMPLE_LA_NORMA)
    piso = PisoUnico(minimo=1.0, unidad="m", cita_id="x",
                     que_pasa_fuera=QuePasaFuera.INCUMPLE_LA_NORMA)
    intervalo = IntervaloAdmisible(minimo=1.0, maximo=2.0, unidad="m",
                                   cita_id="x",
                                   que_pasa_fuera=QuePasaFuera.INCUMPLE_LA_NORMA)
    assert not hasattr(techo, "minimo") and not hasattr(piso, "maximo")
    assert hasattr(intervalo, "minimo") and hasattr(intervalo, "maximo")
    assert len({techo.rotulo_obligatorio, piso.rotulo_obligatorio,
                intervalo.rotulo_obligatorio}) == 3


# ===========================================================================
# T19 - una correspondencia de tablas no se salta filas en silencio
# ===========================================================================

def test_T19_toda_fila_de_la_tabla_a_tiene_par_declarado(reg):
    """
    El defecto real que este invariante impide: el cruce de las dos
    transcripciones del recubrimiento se hacia con `situacion in
    RECUBRIMIENTO_MP_MM`, daba False para las 8 filas de la familia de pilotes
    y SE SALTABA SIN AVISAR, mientras el comentario afirmaba que cubria todas.
    """
    for corr in reg.correspondencias:
        a = reg.tabla(corr.tabla_a)
        for fila in a.filas:
            clave = a.clave_corta(fila)
            assert clave in corr.pares or fila.id in corr.pares, (
                f"{corr.id}: la fila «{clave}» de {corr.tabla_a} no tiene "
                "correspondencia declarada. Una fila sin par es un ERROR, no "
                "un salto callado")


# ===========================================================================
# T20 - las discrepancias abiertas estan listadas
# ===========================================================================

def test_T20_las_discrepancias_abiertas_contra_la_hoja_de_ruta_se_enumeran(reg):
    """
    LA TERCERA OBLIGACION DE `CLAUDE.md`, que hasta ahora no tenia donde
    vivir: «dejar dicho que la hoja de ruta SIGUE MAL mientras no se corrija».
    En prosa dependia de que alguien se acordara; aqui es enumerable.
    """
    abiertas = reg.discrepancias_abiertas()
    assert abiertas, (
        "ninguna discrepancia abierta: o se corrigieron todas -- y entonces "
        "hay que decirlo en la hoja de ruta -- o alguien las borro")
    for d in abiertas:
        assert d.efecto_si_se_sigue_la_otra.strip(), (
            f"{d.id}: no dice que pasa si se sigue la otra parte")


def test_T20_toda_discrepancia_tiene_dos_partes_y_una_gana(reg):
    for d in reg.discrepancias:
        assert len(d.partes) >= 2
        assert d.gana in {p.quien for p in d.partes}


def test_T20_las_erratas_que_una_tabla_declara_son_discrepancias(reg):
    for t in reg.tablas:
        for e in t.erratas:
            assert e in DISCREPANCIAS, (
                f"{t.id} declara la errata «{e}», que no es una Discrepancia")


# ===========================================================================
# T21 - un Verbatim conserva tildes, mayusculas y erratas
# ===========================================================================

def test_T21_los_verbatim_del_registro_conservan_sus_diacriticos(reg):
    """
    UN LITERAL DE-ACENTUADO NO SE PUEDE ENCONTRAR EN EL PDF, y entonces no es
    verificable por nadie salvo por quien ya sabe donde esta. La normalizacion
    sin diacriticos existe para BUSCAR, nunca para GUARDAR.

    Se comprueba con una heuristica barata: los textos del corpus peruano son
    largos y en español, y un texto largo en español sin una sola tilde
    normalmente ha sido de-acentuado.

    LA HEURISTICA TIENE FALSOS POSITIVOS, y esta docstring afirmaba que no --
    «la unica forma barata que no da falsos positivos» --. C2 encontro el
    primero y lo verifico contra el PDF: hay frases largas del Manual que
    genuinamente no llevan ninguna tilde. Por eso hay una lista de EXENTAS, y
    por eso la exencion NO es una etiqueta suelta: cada una lleva escrito
    contra que pagina se comprobo que la fuente la imprime asi.

    La exencion es segura porque no afloja la guardia general: T2 comprueba
    aparte que el texto aparece en su pagina, y lo que T21 añade es que la
    comparacion de T2 normaliza sin diacriticos y por tanto aceptaria un
    verbatim de-acentuado. Una cita exenta aqui sigue teniendo que pasar T2.
    """
    # Citas cuyo texto NO lleva tildes EN LA FUENTE, verificado en el PDF.
    sin_tildes_en_el_original = {
        # MC_HHD, num. 4.1.1.3.7 d), pag. impresa 80 / PDF 83: «Las
        # dimensiones de las alcantarillas deben permitir efectuar trabajos de
        # mantenimiento y limpieza en su interior de manera factible.» Son 133
        # caracteres y ni una sola vocal acentuada. Comprobado sobre la pagina
        # por `verificador-normativo` en C2.
        "MC_HHD.4.1.1.3.7d",
        # E.050, Art. 24, pag. 37: «Estos materiales no permitidos tienen que
        # ser removidos en la totalidad del terreno, antes de ejecutar
        # cualquier tipo de obra en el terreno y ser reemplazados con
        # materiales que cumplan lo indicado en el numeral 25.4.» Leida sobre
        # la pagina en T-4: ninguna vocal acentuada en la frase.
        "E050.24#REMOVER",
        # E.060, num. 15.7, pag. 138: «La altura de las zapatas, medida sobre
        # el refuerzo inferior no debe ser menor de 300 mm para zapatas
        # apoyadas sobre el suelo». Leida sobre la pagina en las correcciones
        # de T-7a: ninguna vocal acentuada en la frase.
        "E060.15.7#PERALTE",
    }
    minimo_para_sospechar = 120   # literal-ok: longitud a partir de la cual un
                                  # texto en español sin tildes es sospechoso
    tildes = set("áéíóúÁÉÍÓÚñÑüÜ")
    sospechosos = []
    for c in reg.citas:
        # HEC entro en T-8, con las primeras citas de HEC-14: es de la FHWA,
        # como el HDS-5, y esta en ingles.
        # El USBR entra el 2026-12-06 (rasante hidraulica de la Familia C):
        # hasta entonces sus citas eran cortas y la heuristica no las veia.
        if reg.fuente(c.fuente_id).id.startswith(("AASHTO", "ASTM", "HDS",
                                                  "WSDOT", "HEC", "USBR")):
            continue        # el corpus en ingles no lleva tildes, y es correcto
        if c.id in sin_tildes_en_el_original:
            continue
        t = c.texto_literal
        if not isinstance(t, Verbatim):
            continue
        if len(t.texto) > minimo_para_sospechar and not (set(t.texto) & tildes):
            sospechosos.append(c.id)
    assert not sospechosos, (
        "textos literales largos del corpus peruano sin una sola tilde: "
        f"{sospechosos}. Un Verbatim de-acentuado no se puede volver a "
        "encontrar en el PDF")


def test_T21_la_normalizacion_es_para_buscar_y_no_altera_lo_guardado():
    from src.normativa.extraccion import normalizar
    original = "Velocidades máximas admisibles (m/s), 2,0 %"
    plano = normalizar(original)
    assert plano == "velocidades maximas admisibles (m/s), 2.0 %"
    # La coma decimal ENTRE DIGITOS es un punto; la de una enumeracion, no.
    assert normalizar("DC, DD, DW") == "dc, dd, dw"
    # Y lo guardado sigue siendo lo guardado.
    assert "máximas" in original


# ===========================================================================
# T22 - POR_TRANSCRIBIR: no se firma, y su total solo decrece
# ===========================================================================

# EL TRINQUETE. Este numero solo puede BAJAR. La migracion a medias es un
# estado legitimo; la migracion a medias INVISIBLE, no. Si sube, es que se
# añadieron campos sin leer el PDF -- y eso es lo que este cluster persigue.
MAX_POR_TRANSCRIBIR = 0


def test_T22_ninguna_cita_pendiente_lleva_firma_de_verificacion(reg):
    for c in reg.citas:
        if c.tiene_pendientes:
            assert c.verificado is None, (
                f"{c.id}: lleva {c.campos_pendientes} sin transcribir y una "
                "firma de verificacion. Lo pendiente de leer no se firma")


def test_T22_el_total_de_por_transcribir_solo_decrece(reg):
    total = reg.cuenta_por_transcribir()
    assert total <= MAX_POR_TRANSCRIBIR, (
        f"el registro tiene {total} campos POR_TRANSCRIBIR y el trinquete "
        f"esta en {MAX_POR_TRANSCRIBIR}. Si el aumento es deliberado, baja el "
        "trinquete en el MISMO commit y di por que")


# LAS CITAS SIN FIRMA, CENSADAS. `verificado is None` tiene dos lecturas y
# solo una es un defecto: una cita que nadie leyo, o una cita LEIDA cuya
# fuente no tiene paginacion medida (`SinDeterminar`), de modo que el
# invariante T6 impide firmarla contra una pagina PDF. La segunda es legitima
# y se declara en la `nota` de la cita; pero sin censo las dos se ven igual, y
# `citas_sin_verificar()` llevaba una desde T2 sin que nadie lo vigilara
# (la encontro la revision del cierre de N1). El censo solo puede crecer con
# la razon escrita al lado, y solo con esa razon: si la fuente gana
# paginacion medida, la cita se firma y sale de aqui.
CITAS_SIN_FIRMA_A_PROPOSITO = (
    "HDS5_SI_1985.EC4B#K",   # T2: la copia SI del HDS-5 no imprime folios
    # N2: la TRADUCCION NO OFICIAL de AASHTO M 294-11 tampoco imprime folio
    # (ninguna de sus 17 hojas), y esa es LA razon, la unica: una firma
    # acredita el archivo exacto (sha1), no a AASHTO, y la traduccion de
    # ASTM A760 tiene su cita firmada por eso mismo. Si un dia esta fuente
    # ganara paginacion medida, las cuatro se firmarian contra su sha1 y
    # saldrian de aqui, sin dejar de ser citas a una traduccion: la reserva
    # viaja en la nota, no en la firma. Las cuatro se leyeron (texto e
    # imagen) y T2/T3 las comprueban en cada corrida: la fuente SI es
    # extraible.
    "AASHTO_M294_TRAD.1.1.1",
    "AASHTO_M294_TRAD.1.4",
    "AASHTO_M294_TRAD.7.2.1",
    "AASHTO_M294_TRAD.7.2.2",
    # --- T-5 --- la quinta, misma razon: el num. 7.7 (ensayo de compresion)
    # con que M8 obtiene el area efectiva del perfil del HDPE.
    "AASHTO_M294_TRAD.7.7",
    # --- N3 (plan 12) --- HEC-11 en su version metrica, por la PRIMERA
    # razon: es la captura web de la FHWA y no imprime folio en ninguna de
    # sus 193 hojas (`fuentes.HEC11`, `SinDeterminar`). Se leyeron en N3 por
    # texto y, las de ecuacion o tabla, por imagen; T2/T3 las comprueban en
    # cada corrida con `NORMAS_DIR`.
    "HEC11.4.4#FUNCION",
    "HEC11.4.4#CUANDO",
    "HEC11.4.4.1#RELACION_5",
    "HEC11.4.4.1#D15_D15",
    "HEC11.4.4.1#EC_14",
    "HEC11.4.4.1#INTERFACES",
    "HEC11.4.4.1#VARIAS_CAPAS",
    "HEC11.4.4.1#PASA_200",
    "HEC11.4.4.1#ESPESOR",
    "HEC11.4.4.1#ESPESOR_VARIAS_CAPAS",
    "HEC11.4.4.1#PARALELAS",
    "HEC11.4.4.2#CAMA_DE_GRAVA",
    "HEC11.4.2#T2",
    "HEC11.4.3#D100",
    "HEC11.4.3#300_MM",
    "HEC11.4.3#BAJO_AGUA",
    # --- N2 del plan 12 --- la misma razon y ninguna otra: la Ley 29338 de
    # normas/ es una compilacion del SPIJ sin folio en ninguna de sus 49
    # hojas (`fuentes.LEY_29338`, SinDeterminar). Se leyeron por texto y por
    # imagen, y T2/T3 las comprueban en cada corrida. Su Reglamento SI
    # imprime folio y sus citas van firmadas.
    "LEY_29338.6",
    "LEY_29338.7",
    "LEY_29338.74",
    # Dictamen de Fable sobre N2: el art. 104 («pública o privada»).
    "LEY_29338.104",
    # --- VE-7, lote C (C1) y A11 --- la SEGUNDA razon (la fuente SI tiene
    # paginacion medida, pero la sesion que dio de alta la cita no tenia
    # `NORMAS_DIR`) tuvo un solo caso, `E060.22.10.2.2#VOLADIZO`, y CADUCO:
    # la sesion de cierre de VE-7 (A11) enlazo el repositorio de normas, la
    # comparo con la pagina 195 y la firmo. El censo de abajo queda vacio.
)

# Las censadas por la segunda razon, con la cita firmada cuya nota llevaba
# ya su Verbatim. Son las unicas exentas de la condicion `SinDeterminar`.
SIN_FIRMA_POR_SESION_SIN_PDF: dict = {}
# Trinquete (dictamen Fable, C1.a): SOLO DECRECE. La exencion caduca: con el
# PDF enlazado no puede quedar ninguna (`test_normativa_pdf.py::test_con_el_
# pdf_enlazado_no_queda_cita_sin_firma_por_sesion`).
MAX_SIN_FIRMA_POR_SESION_SIN_PDF = 0   # VE-7 A11: la unica se firmo


def test_las_citas_sin_firma_son_exactamente_las_censadas(reg):
    from src.normativa.esquema import SinDeterminar
    sin_firma = {c.id for c in reg.citas_sin_verificar()}
    assert sin_firma == set(CITAS_SIN_FIRMA_A_PROPOSITO), (
        f"citas sin firma de verificacion: {sorted(sin_firma)}; censadas: "
        f"{sorted(CITAS_SIN_FIRMA_A_PROPOSITO)}. Una cita nueva sin firma es "
        "una cita sin leer, salvo que su fuente no tenga paginacion medida: "
        "en ese caso se censa AQUI con la razon, y su nota lo declara")
    for id_ in CITAS_SIN_FIRMA_A_PROPOSITO:
        cita = reg.cita(id_)
        fuente = reg.fuente(cita.fuente_id)
        if id_ in SIN_FIRMA_POR_SESION_SIN_PDF:
            origen = reg.cita(SIN_FIRMA_POR_SESION_SIN_PDF[id_])
            assert origen.verificado is not None, (
                f"{id_}: la cita de origen {origen.id} tampoco esta firmada")
            # --- dictamen Fable, C1.a --- la frase ENTRECOMILLADA en la nota
            # de origen, de la misma fuente y la misma pagina del Verbatim, y
            # una fuente con paginacion medida (si no, es la otra razon).
            assert f"«{cita.texto_literal.texto}»" in (origen.nota or ""), id_
            assert cita.fuente_id == origen.fuente_id, id_
            assert cita.texto_literal.pagina_pdf == \
                origen.texto_literal.pagina_pdf, id_
            assert not isinstance(fuente.paginacion, SinDeterminar), id_
            assert cita.texto_literal.texto in (origen.nota or ""), (
                f"{id_}: su Verbatim no es el que la nota de {origen.id} "
                "ya transcribia: seria una transcripcion nueva sin leer")
            assert cita.pagina_pdf == origen.pagina_pdf, id_
            assert "NORMAS_DIR" in (cita.nota or ""), id_
            assert "SIN FIRMA A PROPOSITO" in (cita.nota or ""), id_
            continue
        assert isinstance(fuente.paginacion, SinDeterminar), (
            f"{id_}: su fuente {fuente.id} ya tiene paginacion medida, de modo "
            "que la cita se puede firmar: firmala y sacala del censo")
        assert "SIN FIRMA A PROPOSITO" in (cita.nota or ""), (
            f"{id_}: esta censada como sin firma deliberada y su nota no lo "
            "declara")


def test_el_censo_sin_firma_por_sesion_solo_decrece():
    assert len(SIN_FIRMA_POR_SESION_SIN_PDF) <= MAX_SIN_FIRMA_POR_SESION_SIN_PDF
    assert set(SIN_FIRMA_POR_SESION_SIN_PDF) <= set(CITAS_SIN_FIRMA_A_PROPOSITO)


def test_una_cita_sin_firma_por_sesion_no_sostiene_sola_nada(reg):
    """
    Dictamen Fable, C1.b: una cita que nadie leyo en el PDF no puede ser la
    UNICA que sostenga un verbo ni la cita de una formula o de un umbral.
    Todo `Fundamento` que la cite tiene otra cita FIRMADA cuyo caracter
    sostiene su verbo, y su id no aparece como literal en `src/modulos/`
    (ni `formula_cita_id`, ni `Umbral.cita_id`, ni una constante `CITA_*`).
    Por eso la cita principal de C7 en M9 se cambia DESPUES de firmar.
    """
    from pathlib import Path
    from src.normativa.esquema import VERBO_COMPATIBLE_CON
    modulos = Path(__file__).resolve().parents[1] / "src" / "modulos"
    textos = {str(r.relative_to(modulos)).replace("\\", "/"): r.read_text(encoding="utf-8")
              for r in sorted(modulos.rglob("*.py")) if "__pycache__" not in r.parts}
    for id_ in SIN_FIRMA_POR_SESION_SIN_PDF:
        for f in reg.fundamentos:
            if id_ not in f.citas:
                continue
            otras = [reg.cita(c) for c in f.citas if c != id_]
            assert any(c.verificado is not None
                       and c.caracter in VERBO_COMPATIBLE_CON[f.verbo]
                       for c in otras), (
                f"{f.id}: su verbo «{f.verbo.value}» solo lo sostiene {id_}, "
                "que no esta firmada")
        for nombre, texto in textos.items():
            assert f'"{id_}"' not in texto and f"'{id_}'" not in texto, (
                f"{id_} aparece como literal en src/modulos/{nombre}: una "
                "cita sin firmar no se usa en el calculo hasta firmarla")


# LA REGLA DURA DE N2: «traducción no oficial» acompaña a TODA cita de la
# fuente derivada. Vive en un test y no solo en el prompt de la sesion porque
# la fuente va a seguir en normas/ cuando el prompt ya no lo lea nadie, y una
# cita nueva escrita por alguien que no sepa que el ejemplar es una
# traduccion acreditaria a AASHTO lo que solo dice un traductor anonimo.
FUENTES_DERIVADAS_CON_MARCA = {
    "AASHTO_M294_TRAD": "traduccion no oficial",
}


def test_toda_cita_de_la_traduccion_de_M294_lo_dice(reg):
    from src.normativa.extraccion import normalizar
    for fuente_id, marca in FUENTES_DERIVADAS_CON_MARCA.items():
        fuente = reg.fuente(fuente_id)
        assert marca in normalizar(fuente.titulo), (
            f"{fuente_id}: el titulo de la Fuente no dice que es {marca}")
        assert marca in normalizar(fuente.nota), (
            f"{fuente_id}: la nota de la Fuente no declara que es {marca}")
        assert fuente.convive_con, (
            f"{fuente_id}: una fuente derivada declara con que original "
            "convive, aunque el original este ausente")
        citas = reg.citas_de(fuente_id)
        assert citas, f"{fuente_id}: sin citas; la guardia no tiene que vigilar"
        for c in citas:
            assert c.id.startswith(fuente_id + "."), c.id
            assert marca in normalizar(c.nota or ""), (
                f"{c.id}: su nota no dice que la fuente es una {marca}. Lo "
                "que acredita es lo que la traduccion imprime, y la cita "
                "tiene que decirlo donde se lea")
            # La firma NO esta prohibida por ser traduccion (precedente:
            # ASTM_A760 firma la suya): lo que la impide hoy es T6, sin
            # folio. Si algun dia la lleva, acredita ESTE archivo y no otro.
            if c.verificado is not None:
                assert c.verificado.sha1_pdf == fuente.sha1, (
                    f"{c.id}: la firma no es contra el sha1 de la traduccion")


def test_T22_el_centinela_es_unico_y_falsy():
    """
    UN solo valor admisible para lo aun no leido, y falsy para que
    `if cita.titulo_numeral:` se lea como «si ya se transcribio».
    """
    from src.normativa.esquema import _PorTranscribir
    assert POR_TRANSCRIBIR is _PorTranscribir()
    assert not POR_TRANSCRIBIR
    assert esta_por_transcribir(POR_TRANSCRIBIR)
    assert not esta_por_transcribir("")


def test_T22_una_cita_con_pendientes_y_firma_no_se_puede_construir():
    from src.normativa.esquema import MetodoDeVerificacion, Verificado
    with pytest.raises(ErrorDeRegistro):
        Cita(id="X", fuente_id="MC_HHD", numeral="1", titulo_numeral="t",
             pagina_impresa="1", pagina_pdf=POR_TRANSCRIBIR,
             texto_literal=Verbatim(texto="x", pagina_pdf=1),
             caracter=Caracter.DEFINICION,
             verificado=Verificado(fecha="2026-01-01", por="x", sha1_pdf="y",
                                   metodo=MetodoDeVerificacion.TEXTO))


# ===========================================================================
# Invariantes del esquema que no llevan numero pero sostienen a los que si
# ===========================================================================

def test_una_fuente_ausente_exige_su_Ausencia():
    with pytest.raises(ErrorDeRegistro):
        Fuente(id="X", titulo="x", emisor="y", edicion="z", anio=2020,
               ausente=True)


def test_una_fuente_presente_exige_archivo_y_sha1():
    with pytest.raises(ErrorDeRegistro):
        Fuente(id="X", titulo="x", emisor="y", edicion="z", anio=2020)


def test_una_afirmacion_negativa_exige_su_ambito_barrido():
    """
    Una afirmacion negativa es lo que AUTORIZA saltar a un `[C]` con fuente
    externa. Mal hecha, cubre con fuente ajena un vacio que no existe -- que
    es la forma exacta de `NOR-VAC-01`, donde el «vacio verificado» de la
    cobertura minima no era un vacio: AASHTO 12.6.6.3 lo tabulaba.
    """
    with pytest.raises(ErrorDeRegistro):
        AfirmacionNegativa(que_no_dice="la tabla no lista X", ambito_barrido="")


def test_una_tabla_no_admite_celdas_en_columnas_que_no_declara():
    from src.normativa.esquema import ColumnaDeTabla, FilaDeTabla, TablaNormativa
    with pytest.raises(ErrorDeRegistro):
        TablaNormativa(
            id="T", cita_id="C", titulo_literal="t",
            columnas=(ColumnaDeTabla(id="a", etiqueta_literal="A", unidad="",
                                     uso=Usada(por=("x",))),),
            filas=(FilaDeTabla(id="T#1", etiqueta_literal="f",
                               valores={"b": 1.0}, uso=Usada(por=("x",))),),
            alcance=Integra())


def test_el_rotulo_de_completitud_lo_deriva_la_tabla_de_sus_campos(reg):
    """
    La frase que ve el revisor no puede contradecir a los campos porque ES los
    campos. Nadie la escribe a mano.
    """
    t09 = reg.tabla("MC_HHD.T09")
    rotulo = t09.rotulo_de_completitud()
    assert rotulo.startswith("Transcripcion acotada")
    # Tres de sus cuatro columnas se consumen -- TIPO DE CANAL para elegir la
    # fila, MINIMO y MAXIMO para el doble n --; la que no es NORMAL, y su
    # razon esta escrita en el propio objeto. El ejemplo del diseño escribe
    # «2 de 4» porque no cuenta la columna de rotulo como consumida; aqui se
    # cuenta, porque M2 la lee de verdad para elegir la fila. Lo que importa
    # del invariante es que el numero salga de los campos y no de una frase.
    assert "3 de 4 columnas" in rotulo
    # 2 de 5 desde C2, que transcribio la fila «afinado» -- la que sostiene
    # que el vacio del cajon es DE FILA y no de grupo --. No la consume
    # ningun material: su criterio lo abre C5. El rotulo lo DERIVA la tabla;
    # este numero es el que hay que mover cuando la transcripcion crece, y
    # por eso el test lo pinea.
    assert "2 de 5 filas" in rotulo
    t10 = reg.tabla("MC_HHD.T10")
    assert t10.rotulo_de_completitud().startswith("Tabla completa")


def test_la_fila_legible_la_compone_una_funcion_y_no_el_dato(reg):
    """
    El separador que une los niveles es DEL PROYECTO: buscar la linea
    compuesta en el PDF no la encontraria, buscar cualquiera de sus trozos si.
    Por eso la composicion vive en un metodo y no dentro de la transcripcion.
    """
    fila = reg.tabla("MC_HHD.T09").fila("concreto_tubo_recto")
    assert fila.etiqueta_literal == "tubo recto y libre de basuras"
    assert len(fila.jerarquia) == 3
    assert " -- " in fila.legible()
    assert " -- " not in fila.etiqueta_literal


def test_la_paginacion_predice_la_pagina_pdf_desde_la_impresa(reg):
    """
    El desfase deja de ser documentacion y pasa a ser PREDICCION. Y una
    `SinDeterminar` no predice nada, que es exactamente lo que hay que poder
    decir de una fuente que no se ha medido.
    """
    assert reg.fuente("MC_HHD").paginacion.pagina_pdf("75") == 78
    assert reg.fuente("EG2013").paginacion.pagina_pdf("984") == 992
    assert reg.fuente("HDS5_3ED").paginacion.pagina_pdf("3.24") == 106
    assert reg.fuente("HDS5_3ED").paginacion.pagina_pdf("C.6") == 216
    assert reg.fuente("AASHTO_LRFD_9").paginacion.pagina_pdf("3-151") == 205
    assert reg.fuente("AASHTO_LRFD_9").paginacion.pagina_pdf("11-145") == 1614
    assert isinstance(reg.fuente("HDS5_SI_1985").paginacion, SinDeterminar)
    assert reg.fuente("HDS5_SI_1985").paginacion.pagina_pdf("1") is None


def test_las_fuentes_sin_texto_extraible_estan_declaradas(reg):
    """
    Es una propiedad DE LA FUENTE, no un percance de quien la lee: cuatro de
    las dieciseis no entregan texto utilizable y sus citas se verifican por
    imagen o no se verifican. La cuarta es ASTM A796/A796M-13 (N1): su capa
    de texto existe pero llega duplicada e intercalada a mitad de palabra,
    y una frase entera no se encuentra por texto. La quinta es la
    «Hidrologia aplicada» de Chow (Log Pearson III, 2026-12-03): un escaneo a
    doble pagina sin capa de texto.
    """
    sin_texto = {f.id for f in reg.fuentes if not f.texto_extraible}
    assert sin_texto == {"AASHTO_M36", "AASHTO_M170M", "ASTM_A760",
                         "ASTM_A796", "CHOW_HA"}


def test_la_cita_falsa_de_NOR_PUE_01_sigue_declarada(reg):
    """
    El numeral retirado NO se borra: se nombra. Un revisor que venga con la
    cita vieja en la mano tiene que encontrar aqui por que no vale, y este
    test tiene contra que fallar si alguien la reactiva.
    """
    falsa = reg.cita("MP.2.1.4.3.9")
    assert falsa.titulo_numeral == "Aparatos de Apoyo"
    assert "0.60" not in falsa.texto_literal.texto
    buena = reg.cita("MP.2.4.2.2#SOBRECARGA")
    assert buena.titulo_numeral == "Cargas de Suelo: EH, ES, y DD"
    assert "0.60 m de altura de relleno" in buena.texto_literal.texto


def test_el_numeral_de_laushey_no_escribe_ningun_valor_de_g(reg):
    """
    `NOR-HID-01` / `MAT-O7`: el numero es defendible y la cita no lo era.
    """
    laushey = reg.cita("MC_HHD.4.1.1.3.7c#G")
    assert "9.8" not in laushey.texto_literal.texto
    assert laushey.titulo_numeral.endswith("Socavación local a la salida de la "
                                           "alcantarilla")
    # Y los dos numerales que SI lo escriben estan en el registro.
    assert "9.8" in reg.cita("MC_HHD.3.12.5#G").texto_literal.texto
    assert "9.8" in reg.cita("MC_HHD.4.1.1.5.4b24#G").texto_literal.texto


# ===========================================================================
# T23 - una laguna que dice BLOQUEA tiene que poder bloquear
# ===========================================================================
# LO ENCONTRO LA AUDITORIA ADVERSARIAL DE ESTA MISMA SESION, y es el defecto
# que el proyecto llama el peor posible cometido DENTRO del cluster que existe
# para eliminarlo: las dos tablas de h_eq declaraban
# `Laguna(..., si_nadie_lo_cierra=BLOQUEA)` apuntando a dos claves de
# criterios que NO EXISTIAN, y el codigo resolvia las dos lagunas a mano -- un
# clamp y un `>=` -- sin etiqueta, sin sensibilidad y sin excepcion. La
# declaracion era decorativa: decia BLOQUEA y no bloqueaba nada.
#
# Con muro paralelo, borde 0.20 m y altura total 1.20 m las dos lagunas se
# apilaban y la funcion devolvia 1.524 m -- 2.54 veces el piso del Manual --
# sin decir de donde salia.

def test_T23_toda_laguna_nombra_un_cerrador_que_existe(reg):
    from src import criterios_adoptados as ca
    from src import datos_sitio as ds
    for t in reg.tablas:
        for laguna in _todas_las_lagunas(t):
            quien = laguna.quien_lo_cierra
            assert quien.strip(), f"{t.id}: una laguna sin cerrador declarado"
            clave = _clave_entre_corchetes(quien)
            if clave is None:
                continue            # lo cierra un modulo, no una clave
            assert clave in ca.CRITERIOS or clave in ds.DATOS_SITIO, (
                f"{t.id}: la laguna dice que la cierra «{quien}», y esa clave "
                "no existe. Una laguna que apunta a la nada es una laguna "
                "resuelta en duro dentro del codigo")


def test_T23_una_laguna_que_bloquea_apunta_a_un_vacio_de_verdad(reg):
    """
    `si_nadie_lo_cierra=BLOQUEA` solo es verdad si la clave que la cierra
    esta VACIA o el consumidor se detiene igual. Se comprueba el caso que el
    hallazgo destapo: las dos lagunas de h_eq.
    """
    from src import criterios_adoptados as ca
    for clave in ("h_eq_bajo_altura_tabulada", "h_eq_banda_intermedia_borde"):
        c = ca.CRITERIOS[clave]
        assert c.etiqueta == "A" and c.sensibilidad, (
            f"«{clave}»: un [A] se defiende con su rango de sensibilidad")
        assert not c.opcional
    # La banda sigue VACIA: su laguna bloquea de verdad.
    assert ca.CRITERIOS["h_eq_banda_intermedia_borde"].valor is None
    # --- arreglos de fallas (punto 4) --- la de la altura tiene valor de
    # archivo (decision del autor): su laguna lo dice, y BLOQUEA sigue
    # siendo verdad si la declaracion se retira (el consumidor se detiene,
    # `test_T23_las_dos_lagunas_de_h_eq_detienen_el_calculo`).
    assert ca.CRITERIOS["h_eq_bajo_altura_tabulada"].valor ==         "extrapolar_lineal"
    lagunas = [lg for t in reg.tablas for lg in t.lagunas
               if lg.quien_lo_cierra
               == "criterios_adoptados['h_eq_bajo_altura_tabulada']"]
    assert lagunas and all("extrapolar_lineal" in lg.con_que_regla
                           for lg in lagunas)


def test_T23_las_dos_lagunas_de_h_eq_detienen_el_calculo():
    """
    La comprobacion de verdad: el caso numerico del hallazgo se detiene.
    """
    from unittest import mock
    from src.modelos import CriterioPendienteError
    from src.modulos import M9_cabezal as M9

    sitio = {"orientacion_muro_respecto_al_trafico":
             M9.ORIENTACION_PARALELO_AL_TRAFICO,
             "distancia_borde_calzada_al_trasdos_m": 0.20}
    with mock.patch.object(M9.ds, "valor", lambda k: sitio[k]):
        with pytest.raises(CriterioPendienteError):
            M9.h_eq_sobrecarga_trasdos(altura_muro_total=1.20)


def test_T23_toda_condicion_resuelve_a_una_clave_que_existe(reg):
    """
    T23 aplicado a las `CondicionAplicacion`, y lo trajo el triage de T2: una
    condicion que dice `PorDatoDeSitio(clave='clase_de_via')` mientras esa
    clave no esta declarada en ningun archivo no la resuelve nadie -- es la
    misma laguna decorativa que T23 cierra para las `Laguna`, en el otro tipo
    que tambien apunta por clave. Dos condiciones del registro (y una tercera
    sobre `existe_informacion_secundaria_tramo`) apuntaban a la nada y el
    triage de sus 37 elecciones pendientes no tenia donde aterrizar.
    """
    from src.normativa.esquema import PorCriterio as _PC, PorDatoDeSitio as _PD
    from src import criterios_adoptados as ca
    from src import datos_sitio as ds
    for donde, cond in reg.condiciones():
        r = cond.resuelve
        if isinstance(r, _PC):
            assert r.clave in ca.CRITERIOS, (
                f"{donde}: la condicion {cond.id} dice resolverse con el "
                f"criterio «{r.clave}», que no existe en "
                "criterios_adoptados.CRITERIOS")
        elif isinstance(r, _PD):
            assert r.clave in ds.DATOS_SITIO, (
                f"{donde}: la condicion {cond.id} dice resolverse con el "
                f"dato de sitio «{r.clave}», que no existe en "
                "datos_sitio.DATOS_SITIO")


def _todas_las_lagunas(tabla):
    yield from tabla.lagunas
    for m in tabla.modificadores:
        yield from m.lagunas


def _clave_entre_corchetes(texto):
    import re
    m = re.search(r"\['([^']+)'\]", texto)
    return m.group(1) if m else None


# ===========================================================================
# T24 - un consumidor declarado tiene que existir
# ===========================================================================
# `Usada(por=(...))` es una afirmacion comprobable, y hasta esta sesion nadie
# la comprobaba: seis filas y dos columnas del Cuadro 4.1 decian que las usaba
# `MD.densidad_de_calicatas`, un simbolo que NO EXISTE en ningun modulo. Es la
# misma clase de defecto que el cluster persigue -- una cita que suena bien y
# no resuelve -- cometida al escribir el registro que lo persigue.

def test_T24_todo_consumidor_declarado_por_una_tabla_existe(reg):
    for t in reg.tablas:
        for donde, uso in _usos_de(t):
            for consumidor in getattr(uso, "por", ()):
                assert _resuelve(consumidor), (
                    f"{t.id}, {donde}: declara que la usa «{consumidor}», y "
                    "ese simbolo no existe. Un consumidor inventado hace "
                    "parecer cableado lo que no lo esta")


def _usos_de(tabla):
    for c in tabla.columnas:
        yield (f"columna {c.id}", c.uso)
    for f in tabla.filas:
        yield (f"fila {f.id}", f.uso)


def _resuelve(consumidor: str) -> bool:
    """
    Las formas en que una tabla puede nombrar a quien la consume:
    `criterios_adoptados['clave']`, `datos_sitio['clave']`, `Modulo.simbolo` y
    `Modulo.simbolo['clave']`.

    EL PREFIJO DE MODULO ES EL CORTO -- `M9`, no `M9_cabezal` --, que es como
    el proyecto los nombra en prosa desde la hoja de ruta. Se resuelve contra
    los ficheros de `src/modulos` que empiezan por ese prefijo, no exigiendo
    el nombre completo: exigirlo obligaria a reescribir el registro entero
    para ganar exactitud que el lector no necesita.
    """
    import importlib
    from src import criterios_adoptados as ca
    from src import datos_sitio as ds

    clave = _clave_entre_corchetes(consumidor)
    cabeza = consumidor.split("[")[0]
    if consumidor.startswith("criterios_adoptados["):
        return clave in ca.CRITERIOS
    if consumidor.startswith("datos_sitio["):
        return clave in ds.DATOS_SITIO
    if "." not in cabeza:
        return False
    modulo, _, simbolo = cabeza.rpartition(".")
    for m in _modulos_con_prefijo(modulo):
        if hasattr(m, simbolo):
            if clave is None:
                return True
            contenedor = getattr(m, simbolo)
            return clave in contenedor
    return False


@functools.lru_cache(maxsize=None)
def _modulos_con_prefijo(prefijo: str):
    import importlib
    import pathlib as _pl
    encontrados = []
    for ruta in (f"src.{prefijo}", f"src.modulos.{prefijo}"):
        try:
            encontrados.append(importlib.import_module(ruta))
        except ImportError:
            pass
    raiz = _pl.Path(__file__).resolve().parent.parent / "src" / "modulos"
    for fichero in sorted(raiz.glob(f"{prefijo}_*.py")):
        try:
            encontrados.append(
                importlib.import_module(f"src.modulos.{fichero.stem}"))
        except ImportError:
            pass
    # D1: `M9_cabezal` es un subpaquete; su `__init__` reexporta los mismos
    # nombres publicos que el archivo tenia, y contra el se resuelve.
    for carpeta in sorted(raiz.glob(f"{prefijo}_*")):
        if carpeta.is_dir() and (carpeta / "__init__.py").exists():
            try:
                encontrados.append(
                    importlib.import_module(f"src.modulos.{carpeta.name}"))
            except ImportError:
                pass
    return tuple(encontrados)
