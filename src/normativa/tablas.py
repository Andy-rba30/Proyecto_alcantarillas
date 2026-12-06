"""
Las tablas normativas, transcritas COMPLETAS.

QUE ES «COMPLETA» AQUI. Todas las columnas que la fuente imprime, todas sus
filas, todas sus notas al pie, todos sus modificadores y el texto que las
introduce. Que el calculo consuma una fila de tres no poda la transcripcion:
lo declara `uso`, y esa es la diferencia entre una tabla completa de uso
parcial y una tabla podada (§4 del diseño). Una tabla podada no deja ver de
que se eligio una fila.

LOS TRES EJES DE «PARCIAL», que aqui se ven en acto:

  A · `alcance`   que parte de la tabla IMPRESA esta en el registro.
                  `Acotada` exige razon y donde leer lo que falta. ES un
                  defecto si la razon falta.
  B · `uso`       que parte de lo transcrito CONSUME el calculo.
                  NUNCA es un defecto: es informacion. `NoUsada` exige
                  `por_que_no`; `PendienteDeCondicion` bloquea.
  C · `lagunas`   que parte del dominio deja sin cubrir LA FUENTE MISMA.
                  Tampoco es un defecto: es un hecho del documento.

LOS LITERALES VAN CON SUS TILDES Y CON SUS ERRATAS (T21). Es la unica zona
del repositorio donde esa regla manda sobre la costumbre de escribir sin
tildes: un `Verbatim` de-acentuado no se puede volver a encontrar en el PDF.
"""

from __future__ import annotations

from typing import Dict

from .esquema import (
    Acotada,
    AfirmacionNegativa,
    CeldaSinValor,
    ColumnaDeTabla,
    CondicionAplicacion,
    ConjuntoDeMaximos,
    CorrespondenciaDeTablas,
    Efecto,
    FilaDeTabla,
    Integra,
    Interpretacion,
    Laguna,
    Modificador,
    NoUsada,
    NotaAlPie,
    OrdenDeAplicacion,
    PendienteDeCondicion,
    PisoUnico,
    PorCriterio,
    PorDatoDeSitio,
    QuePasaFuera,
    TablaNormativa,
    TramoDeModificador,
    Usada,
    Verbatim,
)
from . import citas as _c

_TODAS = []


def _tabla(**kw) -> TablaNormativa:
    t = TablaNormativa(**kw)
    _TODAS.append(t)
    return t


# ===========================================================================
# Manual de Hidrologia — Tabla Nº 02, riesgo admisible
# ===========================================================================
# INTEGRA: seis filas, ni una mas. Confirmado sobre la pagina renderizada (el
# recuadro cierra tras «Defensas Ribereñas»).
#
# SOBRE LAS «CUATRO NOTAS». La pagina imprime DOS marcadores -- (*) y (**) --
# y ocho renglones bajo ellos; los dos ultimos («Se tendrá en cuenta…» y «El
# Propietario…») no llevan marcador propio y quedan sangrados bajo el bloque
# (**). Agruparlos en cuatro es del proyecto; el contenido es literal. Aqui se
# transcriben con la marca que la pagina les da, y los dos sin marca la llevan
# vacia -- que es exactamente lo que la fuente hace.
T02 = _tabla(
    id="MC_HHD.T02",
    cita_id="MC_HHD.3.6",
    titulo_literal=("TABLA Nº 02: VALORES  MAXIMOS RECOMENDADOS DE RIESGO "
                    "ADMISIBLE DE OBRAS DE DRENAJE"),
    texto_previo=Verbatim(
        texto=("De acuerdo a los valores presentados en la Tabla Nº 01 se "
               "recomienda utilizar como máximo, los siguientes valores de "
               "riesgo admisible de obras  de drenaje:"),
        pagina_pdf=28),
    columnas=(
        ColumnaDeTabla(id="obra", etiqueta_literal="TIPO DE OBRA", unidad="",
                       uso=Usada(por=("M1.Clasificacion",))),
        ColumnaDeTabla(id="riesgo",
                       etiqueta_literal="RIESGO ADMISIBLE (**) ( %)",
                       unidad="%", uso=Usada(por=("M1.periodo_retorno_de",))),
        # La vida util NO es una columna impresa: la fuente la pone en la nota
        # (**). Se transcribe como columna derivada de la nota y se dice que
        # lo es, porque el calculo la necesita fila a fila y buscar «n = 25»
        # como celda en el PDF no la encontraria.
        ColumnaDeTabla(id="vida_util_anios",
                       etiqueta_literal="(**) Vida Útil considerado (n)",
                       unidad="años",
                       uso=Usada(por=("M1.periodo_retorno_de",))),
    ),
    filas=(
        FilaDeTabla(id="MC_HHD.T02#puentes", etiqueta_literal="Puentes (*)",
                    valores={"obra": "Puentes (*)", "riesgo": 25,
                             "vida_util_anios": 40},
                    llamadas_a_nota=("(*)", "(**)"),
                    uso=NoUsada(por_que_no=("este proyecto dimensiona "
                                            "alcantarillas; una luz >= 6.0 m "
                                            "sale del alcance por el num. "
                                            "4.1.1.5.1"))),
        FilaDeTabla(id="MC_HHD.T02#quebrada_importante",
                    etiqueta_literal=("Alcantarillas de paso de quebradas "
                                      "importantes y badenes"),
                    valores={"obra": ("Alcantarillas de paso de quebradas "
                                      "importantes y badenes"),
                             "riesgo": 30, "vida_util_anios": 25},
                    llamadas_a_nota=("(**)",),
                    uso=Usada(por=("M1.periodo_retorno_de",))),
        FilaDeTabla(id="MC_HHD.T02#quebrada_menor",
                    etiqueta_literal=("Alcantarillas de paso quebradas "
                                      "menores y descarga de agua de cunetas"),
                    valores={"obra": ("Alcantarillas de paso quebradas "
                                      "menores y descarga de agua de cunetas"),
                             "riesgo": 35, "vida_util_anios": 15},
                    llamadas_a_nota=("(**)",),
                    uso=Usada(por=("M1.periodo_retorno_de",))),
        FilaDeTabla(id="MC_HHD.T02#drenaje_plataforma",
                    etiqueta_literal="Drenaje de la plataforma (a nivel longitudinal)",
                    valores={"obra": "Drenaje de la plataforma (a nivel longitudinal)",
                             "riesgo": 40, "vida_util_anios": 15},
                    llamadas_a_nota=("(**)",),
                    uso=NoUsada(por_que_no=("la Fase 2 dimensiona el conducto "
                                            "del cruce, no el drenaje "
                                            "longitudinal de la plataforma. "
                                            "Se transcribe porque es lo que "
                                            "deja ver que la alcantarilla de "
                                            "cuneta NO usa esta fila sino la "
                                            "de quebrada menor"))),
        FilaDeTabla(id="MC_HHD.T02#subdrenes", etiqueta_literal="Subdrenes",
                    valores={"obra": "Subdrenes", "riesgo": 40,
                             "vida_util_anios": 15},
                    llamadas_a_nota=("(**)",),
                    uso=NoUsada(por_que_no="ninguna fase dimensiona subdrenes")),
        FilaDeTabla(id="MC_HHD.T02#defensas_riberenas",
                    etiqueta_literal="Defensas Ribereñas",
                    valores={"obra": "Defensas Ribereñas", "riesgo": 25,
                             "vida_util_anios": 40},
                    llamadas_a_nota=("(**)",),
                    uso=NoUsada(por_que_no="ninguna fase dimensiona defensas ribereñas")),
    ),
    notas_al_pie=(
        NotaAlPie(marca="(*)", texto=Verbatim(
            texto=("(*)   - Para obtención de la luz y nivel de aguas máximas "
                   "extraordinarias. - Se recomienda un período de retorno T "
                   "de 500 años para el cálculo de socavación."),
            pagina_pdf=28)),
        NotaAlPie(marca="(**)", texto=Verbatim(
            texto=("(**) - Vida Útil considerado (n) • Puentes y Defensas "
                   "Ribereñas n= 40 años. •  Alcantarillas de quebradas "
                   "importantes n= 25 años. •  Alcantarillas de quebradas "
                   "menores n= 15 años. • Drenaje de plataforma y Sub-drenes "
                   "n= 15 años."),
            pagina_pdf=28)),
        NotaAlPie(marca="", texto=Verbatim(
            texto=("Se tendrá en cuenta,  la importancia y la vida útil de la "
                   "obra a diseñarse."),
            pagina_pdf=28)),
        NotaAlPie(marca="", texto=Verbatim(
            texto=("El Propietario de una Obra es el que define el riesgo "
                   "admisible de falla y la vida útil de las obras."),
            pagina_pdf=28)),
    ),
    fuente_declarada_por_la_tabla="",   # la Tabla Nº 02 NO declara fuente; el
                                        # «Fuente: MONSALVE, 1999.» de la
                                        # misma pagina es de la Tabla Nº 01
    alcance=Integra(),
    vistas_de_calculo=("TABLA_02_FILAS", "RIESGO_ADMISIBLE"),
)


# ===========================================================================
# Manual de Hidrologia — Tabla Nº 09, rugosidad de Manning
# ===========================================================================
# ACOTADA al grupo A, con su razon y con donde leer lo que falta.
#
# LA ERRATA DE COMPOSICION DEL BLOQUE A.2, hallada al verificar en S12 y que
# el repositorio venia corrigiendo EN SILENCIO. En la pagina impresa 75, la
# columna de valores del bloque A.2 esta desplazada UN RENGLON HACIA ARRIBA
# respecto de sus rotulos: `0.010 0.011 0.013` se imprime a la altura de
# «a. Concreto» -- que es un rotulo de categoria, sin valores propios, igual
# que «b. Acero» y «c. Metal corrugado» del bloque A.1, que SI quedan en
# blanco -- y `0.010 0.012 0.014` a la altura de «b. Madera».
#
# QUE LO DEMUESTRA, y no es preferencia de lectura:
#   1. Leida al pie de la letra, la pagina deja SIN VALOR a «Tubo con moldaje
#      madera en bruto» y a «c. Albañilería de piedra.», que son hojas de la
#      jerarquia y no rotulos: una tabla no deja sin numero a sus hojas.
#   2. Corriendo un renglon, las diez ternas encajan una a una con las diez
#      hojas, sin sobrar ni faltar.
#   3. Y coinciden fila por fila con la fuente que la propia tabla declara
#      -- «Hidráulica de Canales Abiertos, Ven Te Chow, 1983» --: culvert
#      straight and free of debris 0.010/0.011/0.013, with bends 0.011/0.013/
#      0.014, finished 0.011/0.012/0.014, sewer with manholes 0.013/0.015/
#      0.017, unfinished steel form 0.012/0.013/0.014, smooth wood form
#      0.012/0.014/0.016, rough plank form 0.015/0.017/0.020, wood stave
#      0.010/0.012/0.014, laminated treated 0.015/0.017/0.020.
#   4. El bloque A.1 de la MISMA tabla no tiene el desplazamiento, de modo
#      que es un descuido de composicion de A.2 y no la forma de la tabla.
#
# Se transcribe la lectura corregida Y se declara la errata: transcribir la
# alineacion impresa meteria en el calculo un n que la fuente de la tabla no
# asigna a esa fila, y corregirla sin decirlo es lo que este cluster
# persigue. La declaracion vive en `erratas` y en la nota de cada fila.
T09 = _tabla(
    id="MC_HHD.T09",
    cita_id="MC_HHD.4.1.1.3.6#T09",
    titulo_literal=("TABLA  Nº  09:  Valores del Coeficiente de Rugosidad de "
                    "Manning (n)"),
    texto_previo=Verbatim(
        texto="n : Coeficiente de Manning (Ver Tabla Nº 09)",
        pagina_pdf=77),
    columnas=(
        ColumnaDeTabla(id="tipo_de_canal", etiqueta_literal="TIPO DE CANAL",
                       unidad="", uso=Usada(por=("M2.materiales_candidatos",))),
        ColumnaDeTabla(id="minimo", etiqueta_literal="MÍNIMO", unidad="",
                       uso=Usada(por=("M3.resolver_manning",))),
        # LA COLUMNA DEL CENTRO. Transcrita, no consumida, con su razon.
        # NO es PendienteDeCondicion: no falta ningun dato, la decision esta
        # tomada y razonada.
        ColumnaDeTabla(id="normal", etiqueta_literal="NORMAL", unidad="",
                       uso=NoUsada(por_que_no=(
                           "la regla de doble n (Sec. 4.1 de la hoja de ruta) "
                           "no pide el valor corriente sino los dos EXTREMOS "
                           "-- n maximo para capacidad y tirante, n minimo "
                           "para velocidad maxima y socavacion --, de modo "
                           "que cada verificacion se resuelve con el extremo "
                           "que la deja del lado seguro. El valor NORMAL "
                           "entraria en un calculo de un solo n, que es justo "
                           "lo que la regla prohibe"))),
        ColumnaDeTabla(id="maximo", etiqueta_literal="MÁXIMO", unidad="",
                       uso=Usada(por=("M3.resolver_manning",))),
    ),
    filas=(
        FilaDeTabla(
            id="MC_HHD.T09#metal_corrugado_subdren",
            jerarquia=("A.CONDUCTO CERRADO CON ESCURRIMIENTO PARCIALMENTE LLENO",
                       "A.1. METÁLICOS", "c. Metal corrugado"),
            etiqueta_literal="sub - dren",
            valores={"minimo": 0.017, "normal": 0.019, "maximo": 0.021},
            uso=NoUsada(por_que_no=("una alcantarilla es dren para aguas "
                                    "lluvias, no sub-dren "
                                    "(M2._MANNING_CLAVE)"))),
        FilaDeTabla(
            id="MC_HHD.T09#metal_corrugado_dren_aguas_lluvias",
            jerarquia=("A.CONDUCTO CERRADO CON ESCURRIMIENTO PARCIALMENTE LLENO",
                       "A.1. METÁLICOS", "c. Metal corrugado"),
            etiqueta_literal="dren para aguas lluvias",
            valores={"minimo": 0.021, "normal": 0.024, "maximo": 0.030},
            uso=Usada(por=("M2._MANNING_CLAVE",))),
        FilaDeTabla(
            id="MC_HHD.T09#concreto_tubo_recto",
            jerarquia=("A.CONDUCTO CERRADO CON ESCURRIMIENTO PARCIALMENTE LLENO",
                       "A.2 NO METÁLICOS", "a. Concreto"),
            etiqueta_literal="tubo recto y libre de basuras",
            valores={"minimo": 0.010, "normal": 0.011, "maximo": 0.013},
            uso=Usada(por=("M2._MANNING_CLAVE",
                           "criterios_adoptados['n_manning_hdpe']"))),
        # LA FILA QUE SOSTIENE LA ANALOGIA DEL CAJON (sesion C2). Es la
        # SEPTIMA subfila de «a. Concreto» y la UNICA de las siete que no
        # dice «tubo»: las otras seis son «tubo recto y libre de basuras»,
        # «tubo con curvas, conexiones», «tubo de alcantarillado con camaras,
        # entradas.», «Tubo con moldaje de acero.», «Tubo de moldaje madera
        # cepillada» y «Tubo con moldaje madera en bruto» -- tres en
        # minuscula y tres con mayuscula inicial, y una comparacion sensible
        # a caja contaria tres, no seis --.
        #
        # ES LO QUE HACE QUE EL VACIO SEA DE FILA Y NO DE GRUPO (regla
        # vinculante #6): el grupo A ya cubre al cajon por su titulo -- un
        # cajon es un conducto cerrado con escurrimiento parcialmente lleno --
        # y «afinado» describe un ACABADO, no una forma. La analogia del cajon
        # sale de aqui y es mas estrecha que la del HDPE, que cruza material.
        # EL CRITERIO QUE LA DECLARE LO ABRE C5, no esta sesion.
        #
        # SUS VALORES SALEN DE LA LECTURA CORREGIDA, igual que los de sus
        # hermanas: la errata `DIS-MCHHD-T09-A2-DESPLAZADA` desplaza un
        # renglon hacia arriba las tres columnas del bloque A.2 entero.
        # Verificado por coordenadas de linea base sobre la pagina y por la
        # evidencia INTERNA de la misma pagina (el bloque A.1 esta alineado;
        # en el A.2 los rotulos de categoria llevan terna y las ultimas hojas
        # quedan en blanco). La correspondencia con Ven Te Chow 1983 que este
        # comentario invocaba NO es verificable en normas/ -- Chow no esta --
        # y desde la auditoria de T-3 la errata no se apoya en ella (H10).
        #
        # LA LECTURA LITERAL DE ESTA FILA ES 0.013/0.015/0.017, y conviene
        # decirlo bien porque la primera redaccion de este comentario la
        # escribio al reves -- decia 0.011/0.013/0.014 --, aplicando el
        # corrimiento en sentido contrario al que la errata declara. Medido
        # por coordenadas de linea base en la pag. impresa 75 (PDF 78): a la
        # altura del rotulo «afinado» (y = 273.8) la pagina imprime
        # 0.013/0.015/0.017; los 0.011/0.012/0.014 que van aqui son los del
        # renglon de ARRIBA (y = 264.1). Un revisor que use el comentario para
        # reproducir la lectura literal tiene que encontrar los mismos tres
        # numeros que la pagina, o la remision no sirve de nada -- que es
        # justo el defecto que R-4 se abrio a cerrar --.
        FilaDeTabla(
            id="MC_HHD.T09#concreto_afinado",
            jerarquia=("A.CONDUCTO CERRADO CON ESCURRIMIENTO PARCIALMENTE LLENO",
                       "A.2 NO METÁLICOS", "a. Concreto"),
            etiqueta_literal="afinado",
            valores={"minimo": 0.011, "normal": 0.012, "maximo": 0.014},
            # C5 ABRIO EL CRITERIO Y ESTA FILA DEJO DE ESTAR SIN USAR. Su
            # `NoUsada` decia «el catalogo de la Sec. 3.2 no ofrece cajon
            # todavia: ... el criterio que declara esta analogia lo abre C5»,
            # y C5 lo abrio: 'n_manning_cajon' la nombra en su ventana de
            # sensibilidad y `M2._fila_manning_de_cajon` la admite. Desde la
            # auditoria de T-3 (H1) es la ALTERNATIVA BARRIBLE de ese criterio,
            # que pasa a [C] con la fila del marco de la Tabla B.1 del HDS-5
            # («Concrete Boxes», 0.012-0.015). Sigue siendo la fila que
            # sostiene que el vacio de la Tabla Nº 09 es DE FILA y no de grupo
            # (regla vinculante #6).
            uso=PendienteDeCondicion(
                condicion_id="COND-N-MANNING-CAJON"),),
        FilaDeTabla(
            id="MC_HHD.T09#madera_duelas",
            jerarquia=("A.CONDUCTO CERRADO CON ESCURRIMIENTO PARCIALMENTE LLENO",
                       "A.2 NO METÁLICOS", "b. Madera"),
            etiqueta_literal="duelas",
            valores={"minimo": 0.010, "normal": 0.012, "maximo": 0.014},
            uso=NoUsada(por_que_no=("el catalogo de conductos de la Sec. 3.2 "
                                    "no ofrece madera"))),
    ),
    fuente_declarada_por_la_tabla=("Hidráulica de Canales Abiertos, Ven Te "
                                   "Chow, 1983."),
    erratas=("DIS-MCHHD-T09-A2-DESPLAZADA",),
    afirmaciones_negativas=(_c.SIN_HDPE_T09,),
    alcance=Acotada(
        razon=("el grupo A es el unico de la tabla que describe una "
               "alcantarilla; los grupos B (canales revestidos o "
               "desarmables), C (excavado o dragado) y D (corrientes "
               "naturales) describen el CAUCE, no el conducto, y ningun "
               "modulo dimensiona un cauce. Dentro del grupo A se transcriben "
               "las cuatro subfilas que el catalogo de la Sec. 3.2 puede "
               "alcanzar"),
        que_queda_fuera=("del grupo A: «a. Bronce Polido», «b. Acero» "
                         "(soldado, con remaches), las CINCO subfilas "
                         "restantes de «a. Concreto» -- «tubo con curvas, "
                         "conexiones», «tubo de alcantarillado con cámaras, "
                         "entradas.», «Tubo con moldaje de acero.», «Tubo de "
                         "moldaje madera cepillada» y «Tubo con moldaje "
                         "madera en bruto» --, la «laminada y tratada» de "
                         "«b. Madera» y «c. Albañilería de piedra.». Fuera "
                         "del grupo A: «B.CANALES REVESTIDOS», "
                         "«C. EXCAVADO» y «D. CORRIENTES NATURALES». "
                         "(Eran seis subfilas de «a. Concreto» hasta C2, que "
                         "transcribio «afinado».)"),
        donde_leerlo=("MC_HHD, num. 4.1.1.3.6, Tabla Nº 09: los grupos A, B y "
                      "C en la pag. impresa 75 (PDF 78) y el grupo D con la "
                      "linea de Fuente en la 76 (PDF 79)")),
    vistas_de_calculo=("TABLA_09_FILAS", "MANNING"),
)


# ===========================================================================
# Manual de Hidrologia — Tabla Nº 10, velocidades maximas admisibles
# ===========================================================================
# INTEGRA y de uso PARCIAL, y no hay en el objeto nada que se parezca a un
# defecto: la ventana imprime «Tabla completa · el calculo usa 1 de 3 filas»
# con la razon a mano.
T10 = _tabla(
    id="MC_HHD.T10",
    cita_id="MC_HHD.4.1.1.3.6#T10",
    titulo_literal=("TABLA  Nº  10:    Velocidades máximas  admisibles (m/s)  "
                    "en conductos revestidos"),
    texto_previo=Verbatim(
        texto=("Se debe tener en cuenta la velocidad, parámetro que es "
               "necesario verificar de tal manera que se encuentre dentro de "
               "un rango, cuyos límites se describen a continuación."),
        pagina_pdf=79),
    columnas=(
        ColumnaDeTabla(id="revestimiento",
                       etiqueta_literal="TIPO DE REVESTIMIENTO", unidad="",
                       uso=Usada(por=("M2.materiales_candidatos",))),
        ColumnaDeTabla(id="velocidad", etiqueta_literal="VELOCIDAD (M/S)",
                       unidad="m/s",
                       uso=Usada(por=("M5.v3_velocidad_maxima",))),
    ),
    filas=(
        FilaDeTabla(
            id="MC_HHD.T10#concreto", etiqueta_literal="Concreto",
            valores={"velocidad": ConjuntoDeMaximos(
                valores=(3.0, 6.0), unidad="m/s",
                cita_id="MC_HHD.4.1.1.3.6#T10",
                que_pasa_fuera=QuePasaFuera.INCUMPLE_LA_NORMA)},
            uso=Usada(por=("M5.v3_velocidad_maxima",))),
        FilaDeTabla(
            id="MC_HHD.T10#ladrillo_c_concreto",
            etiqueta_literal="Ladrillo con concreto",
            valores={"velocidad": ConjuntoDeMaximos(
                valores=(2.5, 3.5), unidad="m/s",
                cita_id="MC_HHD.4.1.1.3.6#T10",
                que_pasa_fuera=QuePasaFuera.INCUMPLE_LA_NORMA)},
            uso=NoUsada(por_que_no=("el catalogo de conductos de la Sec. 3.2 "
                                    "no ofrece ladrillo con concreto"))),
        FilaDeTabla(
            # UN solo valor. No es media fila ni un par al que le falte el
            # otro numero: es lo que la tabla imprime (NOR-HID-07). La tupla
            # de un elemento es la forma normal, no un caso especial.
            id="MC_HHD.T10#mamposteria_piedra",
            etiqueta_literal="Mampostería de piedra y concreto",
            valores={"velocidad": ConjuntoDeMaximos(
                valores=(2.0,), unidad="m/s",
                cita_id="MC_HHD.4.1.1.3.6#T10",
                que_pasa_fuera=QuePasaFuera.INCUMPLE_LA_NORMA)},
            uso=NoUsada(por_que_no=("el catalogo de conductos de la Sec. 3.2 "
                                    "no ofrece mamposteria de piedra"))),
    ),
    fuente_declarada_por_la_tabla="HCANALES, Máximo Villon B.",
    afirmaciones_negativas=(_c.SIN_TMC_NI_HDPE_T10,),
    interpretacion=_c.INTERPRETACION_T10,
    alcance=Integra(),
    vistas_de_calculo=("TABLA_10_FILAS", "V_MAX"),
)


# ===========================================================================
# Manual de Suelos — Cuadro 4.1, numero de calicatas
# ===========================================================================
# EL HALLAZGO DE C12, hecho estructura. El repositorio afirmaba que el Cuadro
# «da el 6 como alternativa SIN DECIR CUANDO APLICA CADA UNA» y que la fila
# dual dice «4 (o 6)». Verificado contra el PDF: las dos proposiciones son
# falsas. El Cuadro condiciona por CARRILES POR SENTIDO, con tres viñetas
# explicitas en cada una de las dos filas multicarril, y la cadena «4 (o 6)»
# no aparece en ninguna celda.
#
# Afirmar que la fuente calla donde habla es la forma INVERSA del defecto que
# este cluster persigue -- en vez de citar lo que no dice, negar lo que si
# dice --, y el resultado es igual de invisible: un vacio inventado que
# convierte en [A] lo que es [N].
#
# La celda no es un escalar: es una tabla de tres entradas dentro de la celda.
# Se modela como columna por numero de carriles por sentido, que es la
# variable que la propia celda nombra.
# La clase de via del corredor no esta cerrada: depende del IMDA del estudio
# de demanda, que este expediente todavia no tiene. La fila del Cuadro no se
# puede elegir sin ella, y elegirla a ojo seria decidir cuantas calicatas
# exige la norma.
# EL CONSUMIDOR QUE NO EXISTE, declarado como lo que es. Estas filas y estas
# dos columnas decian `Usada(por=("MD.densidad_de_calicatas",))`, y ese simbolo
# NO EXISTE en ningun modulo: es exactamente la misma clase de defecto que el
# cluster persigue -- una afirmacion comprobable que nadie comprobaba --,
# cometida al escribir el registro. `CALICATAS_POR_KM` y `CALICATAS_POR_SENTIDO`
# estan en `constantes_normativas.CONSTANTES_DE_REFERENCIA`, que es la lista de
# lo que el proyecto declara SIN consumidor de calculo, y ahi es donde la
# transcripcion tiene que apuntar. El test T24 impide que vuelva a pasar.
_REFERENCIA_C41 = NoUsada(por_que_no=(
    "gobierna la CAMPAÑA DE CAMPO -- cuantas calicatas hay que abrir --, no "
    "el dimensionamiento de la alcantarilla. Llega al expediente como "
    "`CALICATAS_POR_KM` y `CALICATAS_POR_SENTIDO`, las dos declaradas en "
    "`constantes_normativas.CONSTANTES_DE_REFERENCIA`: se transcriben para "
    "que la memoria pueda imprimirlas y para que la cita sea verificable, no "
    "porque entren en formula"))

_COND_CLASE_VIA = CondicionAplicacion(
    id="COND-CLASE-DE-VIA",
    texto=Verbatim(
        texto=("Autopistas: carreteras de IMDA mayor de 6000 veh/día, de "
               "calzadas separadas, cada una con dos o más carriles"),
        pagina_pdf=29),
    cita_id="MS.4.2#C41",
    resuelve=PorDatoDeSitio(clave="clase_de_via"),
)

_COND_CARRILES = CondicionAplicacion(
    id="COND-CARRILES-POR-SENTIDO",
    texto=Verbatim(
        texto=("Calzada 2 carriles por sentido: 4 calicatas x km x sentido / "
               "Calzada 3 carriles por sentido: 4 calicatas x km x sentido / "
               "Calzada 4 carriles por sentido: 6 calicatas x km x sentido"),
        pagina_pdf=29),
    cita_id="MS.4.2#C41",
    resuelve=PorDatoDeSitio(clave="carriles_por_sentido"),
    # D4: por defecto BLOQUEA, y aqui debe. El dato existe en el mundo -- lo
    # fija el diseño geometrico de la via --; lo que falta es traerlo.
)

C41 = _tabla(
    id="MS.C41",
    cita_id="MS.4.2#C41",
    titulo_literal="Cuadro 4.1 Número de Calicatas para Exploración de Suelos",
    texto_previo=Verbatim(
        texto=("el número mínimo de calicatas por kilómetro, estará de "
               "acuerdo al cuadro 4.1."),
        pagina_pdf=29),
    columnas=(
        ColumnaDeTabla(id="tipo_de_carretera",
                       etiqueta_literal="Tipo de Carretera", unidad="",
                       uso=PendienteDeCondicion(
                           condicion_id="COND-CLASE-DE-VIA")),
        ColumnaDeTabla(id="profundidad_m", etiqueta_literal="Profundidad (m)",
                       unidad="m",
                       uso=NoUsada(por_que_no=(
                           "gobierna la campaña de campo, no el "
                           "dimensionamiento de la alcantarilla. Se "
                           "transcribe porque NOR-SUE-04 la reclamaba: el "
                           "Cuadro SI fija la profundidad, en columna propia, "
                           "y el repositorio no la recogia"))),
        # La celda de «Número mínimo de Calicatas» es, en las dos filas
        # multicarril, una tabla de TRES entradas por carriles por sentido.
        # Se abre en tres columnas porque esa es la variable que la propia
        # celda nombra; aplastarlas en un escalar es lo que produjo el
        # hallazgo.
        ColumnaDeTabla(id="calicatas_2_carriles_por_sentido",
                       etiqueta_literal="Calzada 2 carriles por sentido",
                       unidad="calicatas x km x sentido",
                       uso=PendienteDeCondicion(
                           condicion_id="COND-CARRILES-POR-SENTIDO")),
        ColumnaDeTabla(id="calicatas_3_carriles_por_sentido",
                       etiqueta_literal="Calzada 3 carriles por sentido",
                       unidad="calicatas x km x sentido",
                       uso=PendienteDeCondicion(
                           condicion_id="COND-CARRILES-POR-SENTIDO")),
        ColumnaDeTabla(id="calicatas_4_carriles_por_sentido",
                       etiqueta_literal="Calzada 4 carriles por sentido",
                       unidad="calicatas x km x sentido",
                       uso=PendienteDeCondicion(
                           condicion_id="COND-CARRILES-POR-SENTIDO")),
        ColumnaDeTabla(id="calicatas_por_km",
                       etiqueta_literal="Número mínimo de Calicatas",
                       unidad="calicatas x km",
                       uso=_REFERENCIA_C41),
        ColumnaDeTabla(id="por_sentido",
                       etiqueta_literal="x sentido",
                       unidad="",
                       uso=_REFERENCIA_C41),
        ColumnaDeTabla(id="observacion", etiqueta_literal="Observación",
                       unidad="",
                       uso=NoUsada(por_que_no=("es la regla de UBICACION de "
                                               "las calicatas, no de "
                                               "densidad; ninguna fase la "
                                               "evalua"))),
    ),
    filas=(
        FilaDeTabla(
            id="MS.C41#autopista",
            etiqueta_literal=("Autopistas: carreteras de IMDA mayor de 6000 "
                              "veh/día, de calzadas separadas, cada una con "
                              "dos o más carriles"),
            valores={
                "profundidad_m": 1.50,
                "calicatas_2_carriles_por_sentido": 4,
                "calicatas_3_carriles_por_sentido": 4,
                "calicatas_4_carriles_por_sentido": 6,
                "calicatas_por_km": CeldaSinValor.REMITE_A_OTRA_TABLA,
                "por_sentido": True,
                "observacion": ("Las calicatas se  ubicarán longitudinalmente "
                                "y en forma alternada"),
            },
            condiciones=(_COND_CARRILES, _COND_CLASE_VIA),
            uso=PendienteDeCondicion(condicion_id="COND-CARRILES-POR-SENTIDO")),
        FilaDeTabla(
            id="MS.C41#dual",
            etiqueta_literal=("Carreteras Duales o Multicarril: carreteras de "
                              "IMDA entre 6000 y 4001  veh/dia, de calzadas "
                              "separadas, cada una con dos o más carriles"),
            valores={
                "profundidad_m": 1.50,
                "calicatas_2_carriles_por_sentido": 4,
                "calicatas_3_carriles_por_sentido": 4,
                "calicatas_4_carriles_por_sentido": 6,
                "calicatas_por_km": CeldaSinValor.REMITE_A_OTRA_TABLA,
                "por_sentido": True,
                "observacion": ("Las calicatas se  ubicarán longitudinalmente "
                                "y en forma alternada"),
            },
            condiciones=(_COND_CARRILES, _COND_CLASE_VIA),
            uso=PendienteDeCondicion(condicion_id="COND-CARRILES-POR-SENTIDO")),
        FilaDeTabla(
            id="MS.C41#primera_clase",
            etiqueta_literal=("Carreteras de Primera Clase: carreteras con un "
                              "IMDA entre 4000-2001 veh/día, de una calzada "
                              "de dos carriles."),
            valores={"profundidad_m": 1.50, "calicatas_por_km": 4,
                     "por_sentido": False,
                     "observacion": ("Las calicatas se  ubicarán "
                                     "longitudinalmente y en forma alternada")},
            uso=_REFERENCIA_C41),
        FilaDeTabla(
            id="MS.C41#segunda_clase",
            etiqueta_literal=("Carreteras de Segunda Clase: carreteras con un "
                              "IMDA entre 2000-401 veh/día, de una calzada de "
                              "dos carriles."),
            valores={"profundidad_m": 1.50, "calicatas_por_km": 3,
                     "por_sentido": False,
                     "observacion": ("Las calicatas se  ubicarán "
                                     "longitudinalmente y en forma alternada")},
            uso=_REFERENCIA_C41),
        FilaDeTabla(
            id="MS.C41#tercera_clase",
            etiqueta_literal=("Carreteras de Tercera Clase: carreteras con un "
                              "IMDA entre 400-201 veh/día, de una calzada de "
                              "dos carriles."),
            valores={"profundidad_m": 1.50, "calicatas_por_km": 2,
                     "por_sentido": False,
                     "observacion": ("Las calicatas se  ubicarán "
                                     "longitudinalmente y en forma alternada")},
            uso=_REFERENCIA_C41),
        FilaDeTabla(
            id="MS.C41#bajo_volumen",
            etiqueta_literal=("Carreteras de Bajo Volumen de Tránsito: "
                              "carreteras con un IMDA ≤ 200 veh/día, de una "
                              "calzada."),
            # «1 calicata», en singular, tal como lo imprime.
            valores={"profundidad_m": 1.50, "calicatas_por_km": 1,
                     "por_sentido": False,
                     "observacion": ("Las calicatas se  ubicarán "
                                     "longitudinalmente y en forma alternada")},
            uso=_REFERENCIA_C41),
    ),
    notas_al_pie=(
        NotaAlPie(marca="Fuente", texto=Verbatim(
            texto=("Fuente:  Elaboración Propia, teniendo en cuenta el Tipo de "
                   "Carretera establecido en la RD 037-2008-MTC/14 y el Manual "
                   "de Ensayo de Materiales del MTC"),
            pagina_pdf=29)),
    ),
    lagunas=(
        Laguna(
            que_no_cubre=("las calzadas de MAS de 4 carriles por sentido: el "
                          "Cuadro tabula 2, 3 y 4 y no dice que hacer con 5 "
                          "o mas"),
            con_que_regla=("ninguna. La fuente no extrapola ni dice que la "
                           "ultima fila se prolongue"),
            # NO LA CIERRA NADIE, Y ESO SE ESCRIBE. `quien_lo_cierra=None` era
            # la unica laguna del registro sin cerrador nombrado, y «None» no
            # distingue «nadie la cierra» de «se me olvido decirlo». Aqui el
            # que la cierra ES el dato de sitio: hasta que `carriles_por_sentido`
            # se declare, la lectura de la columna se detiene, y si el dato
            # llegase con 5 o mas la tabla no tiene fila y hay que ir a la
            # fuente, no extrapolar.
            quien_lo_cierra="datos_sitio['carriles_por_sentido']",
            si_nadie_lo_cierra=Efecto.BLOQUEA),
    ),
    alcance=Integra(),
    vistas_de_calculo=("CALICATAS_POR_KM", "CALICATAS_POR_SENTIDO",
                       "CALICATAS_PROFUNDIDAD_M"),
)


# ===========================================================================
# AASHTO LRFD 9a ed. — las dos tablas de h_eq
# ===========================================================================
# LAS DOS SON BINOMIOS ACOPLADOS, no dos filas de un eje «orientacion». La
# Tabla -1 es de ESTRIBOS perpendiculares al trafico (su variable se llama
# literalmente «Abutment Height») y la -2 de MUROS DE CONTENCION paralelos.
# No hay tabla para «muro perpendicular» ni para «estribo paralelo», y el
# articulado NO contiene ninguna frase que reparta las dos: las cita juntas y
# sin condicionante. Quien reparte son los TITULOS y el comentario C3.11.6.4.
#
# Consecuencia, y es la que matiza el conflicto #4: aplicar la Tabla -1 a un
# cabezal de alcantarilla es ANALOGIA declarada ([N->]), no lectura directa.
#
# LAS UNIDADES SON PIES, y asi se transcriben: es lo que la fuente imprime.
# La conversion a SI vive en la vista de calculo, que es donde CLAUDE.md la
# pone («la conversion a unidades de presentacion ocurre solo en la capa de
# reporte, nunca en el calculo» -- aqui es al reves y por la misma razon: el
# calculo opera en SI y la transcripcion conserva la unidad de la fuente).
T_HEQ_ESTRIBO = _tabla(
    id="AASHTO_LRFD_9.T3.11.6.4-1",
    cita_id="AASHTO_LRFD_9.T3.11.6.4-1",
    titulo_literal=("Table 3.11.6.4-1—Equivalent Height of Soil for Vehicular "
                    "Loading on Abutments Perpendicular to Traffic"),
    columnas=(
        ColumnaDeTabla(id="altura_ft", etiqueta_literal="Abutment Height (ft)",
                       unidad="ft",
                       uso=Usada(por=("M9.h_eq_sobrecarga_trasdos",))),
        ColumnaDeTabla(id="h_eq_ft", etiqueta_literal="heq (ft)", unidad="ft",
                       uso=Usada(por=("M9.h_eq_sobrecarga_trasdos",))),
    ),
    filas=(
        FilaDeTabla(id="AASHTO_LRFD_9.T3.11.6.4-1#5", etiqueta_literal="5.0",
                    valores={"altura_ft": 5.0, "h_eq_ft": 4.0},
                    uso=Usada(por=("M9.h_eq_sobrecarga_trasdos",))),
        FilaDeTabla(id="AASHTO_LRFD_9.T3.11.6.4-1#10", etiqueta_literal="10.0",
                    valores={"altura_ft": 10.0, "h_eq_ft": 3.0},
                    uso=Usada(por=("M9.h_eq_sobrecarga_trasdos",))),
        FilaDeTabla(id="AASHTO_LRFD_9.T3.11.6.4-1#20", etiqueta_literal="≥20.0",
                    valores={"altura_ft": 20.0, "h_eq_ft": 2.0},
                    uso=Usada(por=("M9.h_eq_sobrecarga_trasdos",))),
    ),
    notas_al_pie=(),      # la tabla NO imprime ninguna; verificado en imagen
    lagunas=(
        Laguna(
            que_no_cubre=("los muros de MENOS de 5.0 ft (1.524 m): la tabla "
                          "arranca en 5.0 y la interpolacion que la fuente "
                          "exige es «for intermediate wall heights», o sea "
                          "ENTRE filas. Por debajo de 5.0 no hay fila con que "
                          "interpolar y extrapolar no lo autoriza nadie"),
            con_que_regla=("el proyecto extrapola linealmente el primer "
                           "tramo ('extrapolar_lineal', decision del autor "
                           "del 2026-12-06): como h_eq DECRECE con la altura, "
                           "da un h_eq mayor que la primera fila (4.0 ft), "
                           "el lado conservador. Si la declaracion se "
                           "retira, el calculo se detiene"),
            quien_lo_cierra="criterios_adoptados['h_eq_bajo_altura_tabulada']",
            si_nadie_lo_cierra=Efecto.BLOQUEA),
    ),
    alcance=Integra(),
    vistas_de_calculo=("H_EQ_ESTRIBO_PERPENDICULAR_FT",),
)

T_HEQ_MURO = _tabla(
    id="AASHTO_LRFD_9.T3.11.6.4-2",
    cita_id="AASHTO_LRFD_9.T3.11.6.4-2",
    titulo_literal=("Table 3.11.6.4-2—Equivalent Height of Soil for Vehicular "
                    "Loading on Retaining Walls Parallel to Traffic"),
    encabezados_superiores=("heq (ft) Distance from wall backface to edge of "
                            "traffic",),
    columnas=(
        ColumnaDeTabla(id="altura_ft",
                       etiqueta_literal="Retaining Wall Height (ft)",
                       unidad="ft",
                       uso=Usada(por=("M9.h_eq_sobrecarga_trasdos",))),
        ColumnaDeTabla(id="borde_0_0_ft", etiqueta_literal="0.0 ft",
                       unidad="ft",
                       uso=Usada(por=("M9.h_eq_sobrecarga_trasdos",))),
        ColumnaDeTabla(id="borde_1_0_ft_o_mas",
                       etiqueta_literal="1.0 ft or Further", unidad="ft",
                       uso=Usada(por=("M9.h_eq_sobrecarga_trasdos",))),
    ),
    filas=(
        FilaDeTabla(id="AASHTO_LRFD_9.T3.11.6.4-2#5", etiqueta_literal="5.0",
                    valores={"altura_ft": 5.0, "borde_0_0_ft": 5.0,
                             "borde_1_0_ft_o_mas": 2.0},
                    uso=Usada(por=("M9.h_eq_sobrecarga_trasdos",))),
        FilaDeTabla(id="AASHTO_LRFD_9.T3.11.6.4-2#10", etiqueta_literal="10.0",
                    valores={"altura_ft": 10.0, "borde_0_0_ft": 3.5,
                             "borde_1_0_ft_o_mas": 2.0},
                    uso=Usada(por=("M9.h_eq_sobrecarga_trasdos",))),
        FilaDeTabla(id="AASHTO_LRFD_9.T3.11.6.4-2#20", etiqueta_literal="≥20.0",
                    valores={"altura_ft": 20.0, "borde_0_0_ft": 2.0,
                             "borde_1_0_ft_o_mas": 2.0},
                    uso=Usada(por=("M9.h_eq_sobrecarga_trasdos",))),
    ),
    notas_al_pie=(),      # ninguna; verificado en imagen
    lagunas=(
        Laguna(
            que_no_cubre=("la banda 0.0 ft < distancia < 1.0 ft. La fuente "
                          "manda interpolar «for intermediate wall HEIGHTS» "
                          "-- entre filas -- y NO autoriza interpolar entre "
                          "estas dos columnas"),
            con_que_regla=("el proyecto lee la columna «0.0 ft», que es el "
                           "lado conservador, para toda distancia menor de "
                           "1.0 ft"),
            quien_lo_cierra="criterios_adoptados['h_eq_banda_intermedia_borde']",
            si_nadie_lo_cierra=Efecto.BLOQUEA),
        Laguna(
            que_no_cubre="los muros de menos de 5.0 ft (1.524 m)",
            con_que_regla=("la extrapolacion lineal del primer tramo "
                           "('extrapolar_lineal', decision del autor del "
                           "2026-12-06): h_eq decrece con la altura y da un "
                           "valor mayor que la primera fila; si la "
                           "declaracion se retira, el calculo se detiene"),
            quien_lo_cierra="criterios_adoptados['h_eq_bajo_altura_tabulada']",
            si_nadie_lo_cierra=Efecto.BLOQUEA),
    ),
    alcance=Integra(),
    vistas_de_calculo=("H_EQ_MURO_PARALELO_FT",),
)


# ===========================================================================
# E.060 — Tabla 4.2, requisitos para condiciones especiales de exposicion
# ===========================================================================
# LAS DOS TABLAS DE DURABILIDAD SE LEEN JUNTAS, y esa es la primera cosa que
# faltaba (NOR-E060-05, NOR-E060-06). La 4.2 y la 4.4 llevan las dos, al pie,
# la MISMA nota marcada con asterisco desde sus columnas de a/c y de f'c. No
# es un adorno de imprenta: es la regla que decide que se especifica cuando el
# sitio tiene sulfatos Y cloruros a la vez, que es precisamente el caso de un
# corredor costero con freatico somero.
_NOTA_COMUN_4_2_4_4 = NotaAlPie(marca="*", texto=Verbatim(
    texto=("Cuando se utilicen las Tablas 4.2 y 4.4 simultáneamente, se debe "
           "utilizar la menor relación máxima agua-material cementante "
           "aplicable y el mayor f’c mínimo."),
    pagina_pdf=37))

T_E060_4_2 = _tabla(
    id="E060.T4.2",
    cita_id="E060.T4.2",
    titulo_literal="TABLA 4.2 REQUISITOS PARA CONDICIONES ESPECIALES DE EXPOSICIÓN",
    texto_previo=Verbatim(
        texto=("Los concretos expuestos a las condiciones especiales de "
               "exposición señaladas en la Tabla 4.2 deben cumplir con las "
               "relaciones máximas agua-material cementante y con la "
               "resistencia mínima f’c señaladas en ésta."),
        pagina_pdf=37),
    columnas=(
        ColumnaDeTabla(id="condicion",
                       etiqueta_literal="Condición de la exposición",
                       unidad="",
                       uso=PendienteDeCondicion(
                           condicion_id="COND-EXPOSICION-QUIMICA-EMS")),
        ColumnaDeTabla(id="a_c_max",
                       etiqueta_literal=("Relación máxima agua - material "
                                         "cementante (en peso) para concretos "
                                         "de peso normal *"),
                       unidad="",
                       uso=Usada(por=("M9.requisitos_durabilidad_concreto",))),
        ColumnaDeTabla(id="fc_min_MPa",
                       etiqueta_literal=("f’c mínimo (MPa) para concretos de "
                                         "peso normal o con agregados "
                                         "ligeros*"),
                       unidad="MPa",
                       uso=Usada(por=("M9.requisitos_durabilidad_concreto",))),
    ),
    filas=(
        FilaDeTabla(
            id="E060.T4.2#baja_permeabilidad",
            etiqueta_literal=("Concreto que se pretende tenga baja "
                              "permeabilidad en exposición al agua."),
            valores={"a_c_max": 0.50, "fc_min_MPa": 28},
            llamadas_a_nota=("*",),
            uso=Usada(por=("M9.requisitos_durabilidad_concreto",))),
        FilaDeTabla(
            id="E060.T4.2#congelamiento_deshielo",
            etiqueta_literal=("Concreto expuesto a ciclos de congelamiento y "
                              "deshielo en condición húmeda o a productos "
                              "químicos descongelantes."),
            valores={"a_c_max": 0.45, "fc_min_MPa": 31},
            llamadas_a_nota=("*",),
            uso=NoUsada(por_que_no=("La Union, Piura, esta a nivel del mar en "
                                    "costa desertica: no hay ciclos de "
                                    "congelamiento y deshielo ni se emplean "
                                    "productos descongelantes"))),
        FilaDeTabla(
            id="E060.T4.2#cloruros",
            etiqueta_literal=("Para proteger de la corrosión el refuerzo de "
                              "acero cuando el concreto está expuesto a "
                              "cloruros provenientes de productos "
                              "descongelantes, sal, agua salobre, agua de mar "
                              "o a salpicaduras del mismo origen."),
            valores={"a_c_max": 0.40, "fc_min_MPa": 35},
            llamadas_a_nota=("*",),
            uso=Usada(por=("M9.requisitos_durabilidad_concreto",))),
    ),
    notas_al_pie=(_NOTA_COMUN_4_2_4_4,),
    alcance=Integra(),
    vistas_de_calculo=("EXPOSICION_ESPECIAL",),
)


# ===========================================================================
# E.060 — Tabla 4.4, concreto expuesto a soluciones de sulfatos
# ===========================================================================
# DOS ESCALAS PARALELAS, no una: la tabla clasifica por sulfato soluble en el
# SUELO (porcentaje en peso) o por sulfato en el AGUA (ppm). La transcripcion
# anterior llevaba solo la del suelo, de modo que un expediente con analisis
# de agua -- lo esperable con ANA de por medio -- no podia clasificarse.
T_E060_4_4 = _tabla(
    id="E060.T4.4",
    cita_id="E060.T4.4",
    titulo_literal=("TABLA 4.4 REQUISITOS PARA CONCRETO EXPUESTO A SOLUCIONES "
                    "DE SULFATOS"),
    columnas=(
        ColumnaDeTabla(id="exposicion",
                       etiqueta_literal="Exposición a sulfatos", unidad="",
                       uso=PendienteDeCondicion(
                           condicion_id="COND-EXPOSICION-QUIMICA-EMS")),
        ColumnaDeTabla(id="so4_suelo_pct",
                       etiqueta_literal=("Sulfato soluble en agua (SO4) "
                                         "presente en el suelo, porcentaje en "
                                         "peso"),
                       unidad="% en peso",
                       uso=Usada(por=("M9.clase_exposicion_sulfatos",))),
        ColumnaDeTabla(id="so4_agua_ppm",
                       etiqueta_literal="Sulfato (SO4) en el agua, ppm",
                       unidad="ppm",
                       uso=Usada(por=("M9.clase_exposicion_sulfatos",))),
        ColumnaDeTabla(id="cementos", etiqueta_literal="Tipo de Cemento",
                       unidad="",
                       uso=Usada(por=("M9.requisitos_durabilidad_concreto",))),
        ColumnaDeTabla(id="a_c_max",
                       etiqueta_literal=("Relación máxima agua - material "
                                         "cementante (en peso) para concretos "
                                         "de peso normal*"),
                       unidad="",
                       uso=Usada(por=("M9.requisitos_durabilidad_concreto",))),
        ColumnaDeTabla(id="fc_min_MPa",
                       etiqueta_literal=("f’c mínimo (MPa) para concretos de "
                                         "peso normal y ligero*"),
                       unidad="MPa",
                       uso=Usada(por=("M9.requisitos_durabilidad_concreto",))),
    ),
    filas=(
        FilaDeTabla(
            id="E060.T4.4#insignificante", etiqueta_literal="Insignificante",
            valores={"so4_suelo_pct": "0,0 ≤ SO4 < 0,1",
                     "so4_agua_ppm": "0 ≤ SO4< 150",
                     "cementos": CeldaSinValor.NO_IMPRESO,
                     "a_c_max": CeldaSinValor.NO_IMPRESO,
                     "fc_min_MPa": CeldaSinValor.NO_IMPRESO},
            uso=Usada(por=("M9.clase_exposicion_sulfatos",))),
        FilaDeTabla(
            id="E060.T4.4#moderada", etiqueta_literal="Moderada**",
            valores={"so4_suelo_pct": "0,1 ≤ SO4 < 0,2",
                     "so4_agua_ppm": "150 ≤ SO4 < 1500",
                     "cementos": ("II, IP(MS), IS(MS), P(MS), I(PM)(MS), "
                                  "I(SM)(MS)"),
                     "a_c_max": 0.50, "fc_min_MPa": 28},
            llamadas_a_nota=("**", "*"),
            uso=Usada(por=("M9.requisitos_durabilidad_concreto",))),
        FilaDeTabla(
            id="E060.T4.4#severa", etiqueta_literal="Severa",
            valores={"so4_suelo_pct": "0,2 ≤ SO4 < 2,0",
                     "so4_agua_ppm": "1500 ≤ SO4 < 10000",
                     "cementos": "V", "a_c_max": 0.45, "fc_min_MPa": 31},
            llamadas_a_nota=("*",),
            uso=Usada(por=("M9.requisitos_durabilidad_concreto",))),
        FilaDeTabla(
            id="E060.T4.4#muy_severa", etiqueta_literal="Muy severa",
            valores={"so4_suelo_pct": "2,0 < SO4",
                     "so4_agua_ppm": "10000 < SO4",
                     "cementos": "Tipo V más puzolana***",
                     "a_c_max": 0.45, "fc_min_MPa": 31},
            llamadas_a_nota=("***", "*"),
            uso=Usada(por=("M9.requisitos_durabilidad_concreto",))),
    ),
    notas_al_pie=(
        _NOTA_COMUN_4_2_4_4,
        NotaAlPie(marca="**", texto=Verbatim(
            texto=("Se considera el caso del agua de mar como exposición "
                   "moderada."),
            pagina_pdf=38)),
        NotaAlPie(marca="***", texto=Verbatim(
            texto=("Puzolana que se ha comprobado por medio de ensayos, o por "
                   "experiencia, que mejora la resistencia a sulfatos cuando "
                   "se usa en concretos que contienen cemento tipo V."),
            pagina_pdf=38)),
    ),
    lagunas=(
        Laguna(
            que_no_cubre=("el punto SO4 = 2,0 % exacto en la escala del suelo "
                          "-- y 10 000 ppm exacto en la del agua --. "
                          "VERIFICADO SOBRE LA IMAGEN RENDERIZADA: la fila "
                          "severa se imprime «0,2 ≤ SO4 < 2,0», con cota "
                          "superior ESTRICTA, y la muy severa «2,0 < SO4», "
                          "con cota inferior ESTRICTA y sin «≤». El valor "
                          "exacto no cae en ninguna de las dos"),
            con_que_regla=("la hoja de ruta lo cierra: su Sec. 3.3 escribe la "
                           "fila severa como «0.20 - 2.00» y la muy severa "
                           "como «> 2.00», de modo que el punto exacto queda "
                           "en SEVERA. Se sigue esa lectura y no la mas "
                           "exigente porque la fuente primaria no la "
                           "contradice: calla. Y la unica diferencia practica "
                           "entre las dos filas es el cemento (V frente a V "
                           "mas puzolana): la a/c y el f'c son los mismos, de "
                           "modo que el recubrimiento no cambia por este "
                           "borde"),
            quien_lo_cierra="hoja_de_ruta §3.3",
            si_nadie_lo_cierra=Efecto.BLOQUEA),
    ),
    erratas=("DIS-E060-BORDE-2-0",),
    alcance=Integra(),
    vistas_de_calculo=("SULFATOS",),
)


# ===========================================================================
# E.060 Art. 7.7.1 — el lado peruano de la regla del recubrimiento mayor
# ===========================================================================
# NO ES UNA TABLA IMPRESA: el articulo lo escribe como lista con incisos. Se
# modela como tabla porque el calculo la consume como tal y porque asi la
# ventana puede pintarla junto a su homologa de AASHTO, que si es tabla; el
# `alcance` declara que solo se transcriben los tres incisos que este
# expediente puede alcanzar.
T_E060_7_7_1 = _tabla(
    id="E060.T7.7.1",
    cita_id="E060.7.7.1",
    titulo_literal="7.7.1 Concreto construido en sitio (no preesforzado)",
    texto_previo=Verbatim(
        texto=("Debe proporcionarse el siguiente recubrimiento mínimo de "
               "concreto al refuerzo, excepto cuando se requieran "
               "recubrimientos mayores según 7.7.5.1 ó se requiera protección "
               "especial contra el fuego"),
        pagina_pdf=54),
    columnas=(
        ColumnaDeTabla(id="situacion", etiqueta_literal="Situación",
                       unidad="", uso=Usada(por=("M9.recubrimiento_de_diseno",))),
        ColumnaDeTabla(id="recubrimiento_mm",
                       etiqueta_literal="Recubrimiento mínimo", unidad="mm",
                       uso=Usada(por=("M9.recubrimiento_de_diseno",))),
    ),
    filas=(
        FilaDeTabla(
            id="E060.T7.7.1#contra_suelo",
            jerarquia=("(a)",),
            etiqueta_literal=("Concreto colocado contra el suelo y expuesto "
                              "permanentemente a él"),
            valores={"recubrimiento_mm": 70},
            uso=Usada(por=("M9.recubrimiento_de_diseno",))),
        FilaDeTabla(
            id="E060.T7.7.1#suelo_intemperie_ge_3_4",
            jerarquia=("(b)", "Concreto en contacto permanente con el suelo o "
                              "la intemperie"),
            etiqueta_literal="Barras de 3/4” y mayores",
            valores={"recubrimiento_mm": 50},
            uso=Usada(por=("M9.recubrimiento_de_diseno",))),
        FilaDeTabla(
            id="E060.T7.7.1#suelo_intemperie_le_5_8",
            jerarquia=("(b)", "Concreto en contacto permanente con el suelo o "
                              "la intemperie"),
            etiqueta_literal=("Barras de 5/8” y menores, mallas "
                              "electrosoldadas"),
            valores={"recubrimiento_mm": 40},
            uso=Usada(por=("M9.recubrimiento_de_diseno",))),
    ),
    alcance=Acotada(
        razon=("el inciso (c) del articulo -- «Concreto no expuesto a la "
               "intemperie ni en contacto con el suelo» -- describe elementos "
               "interiores de edificacion (losas, muros, viguetas, vigas y "
               "columnas, cascaras y losas plegadas). Un cabezal de "
               "alcantarilla esta, por definicion, contra el suelo o a la "
               "intemperie: ninguna de sus siete filas puede aplicarle"),
        que_queda_fuera=("(c) Concreto no expuesto a la intemperie ni en "
                         "contacto con el suelo: losas, muros y viguetas "
                         "(40 y 20 mm), vigas y columnas (40 mm), y cascaras "
                         "y losas plegadas (20, 15 y 15 mm)"),
        donde_leerlo="E.060, Art. 7.7.1 (c), pag. impresa 54"),
    vistas_de_calculo=("RECUBRIMIENTO",),
)


# ===========================================================================
# EG-2013 — Tabla 503-07, clases de concreto estructural
# ===========================================================================
# DOS columnas, no tres: «Clase» y «Resistencia minima a la compresion a 28
# dias». El USO no es una columna -- es encabezado de grupo dentro de la
# primera --, y la tabla no lleva ninguna nota al pie.
T_EG_503_07 = _tabla(
    id="EG2013.T503-07",
    cita_id="EG2013.503.04#T503_07",
    titulo_literal="Tabla 503-07 Clases de concreto estructural",
    texto_previo=Verbatim(
        texto=("Para su empleo en las distintas clases de obra y de acuerdo "
               "con su resistencia mínima a la compresión, determinada según "
               "la norma MTC E 704, se establecen las siguientes clases de "
               "concreto, indicadas en la Tabla 503-07."),
        pagina_pdf=919),
    columnas=(
        ColumnaDeTabla(id="clase", etiqueta_literal="Clase", unidad="",
                       uso=Usada(por=("M9.verificar_ciclopeo",))),
        ColumnaDeTabla(id="fc_MPa",
                       etiqueta_literal=("Resistencia mínima a la compresión "
                                         "a 28 días"),
                       unidad="MPa",
                       uso=Usada(por=("M9.verificar_ciclopeo",))),
    ),
    filas=(
        FilaDeTabla(id="EG2013.T503-07#A", etiqueta_literal="A",
                    jerarquia=("Concreto pre y post tensado",),
                    valores={"fc_MPa": 35.0},
                    uso=NoUsada(por_que_no="ningun elemento de este proyecto se pre o postensa")),
        FilaDeTabla(id="EG2013.T503-07#B", etiqueta_literal="B",
                    jerarquia=("Concreto pre y post tensado",),
                    valores={"fc_MPa": 32.0},
                    uso=NoUsada(por_que_no="idem")),
        FilaDeTabla(id="EG2013.T503-07#C", etiqueta_literal="C",
                    jerarquia=("Concreto reforzado",),
                    valores={"fc_MPa": 28.0},
                    uso=NoUsada(por_que_no=("el f'c del cabezal lo fija la "
                                            "durabilidad, no esta escala de "
                                            "clases; se transcribe porque es "
                                            "la que hay que mirar si el "
                                            "expediente especifica por clase"))),
        FilaDeTabla(id="EG2013.T503-07#D", etiqueta_literal="D",
                    jerarquia=("Concreto reforzado",),
                    valores={"fc_MPa": 21.0},
                    uso=NoUsada(por_que_no="idem")),
        FilaDeTabla(id="EG2013.T503-07#E", etiqueta_literal="E",
                    jerarquia=("Concreto reforzado",),
                    valores={"fc_MPa": 17.5},
                    uso=NoUsada(por_que_no="idem")),
        FilaDeTabla(id="EG2013.T503-07#F", etiqueta_literal="F",
                    jerarquia=("Concreto simple",),
                    valores={"fc_MPa": 14.0},
                    uso=Usada(por=("M9.verificar_ciclopeo",))),
        FilaDeTabla(id="EG2013.T503-07#G", etiqueta_literal="G",
                    jerarquia=("Concreto ciclópeo",),
                    valores={"fc_MPa": 14.0},
                    llamadas_a_nota=(),
                    uso=Usada(por=("M9.verificar_ciclopeo",))),
    ),
    notas_al_pie=(),
    erratas=("DIS-HR-CICLOPEO",),
    alcance=Integra(),
    vistas_de_calculo=("CLASES_CONCRETO_EG2013_MPA",),
)


# ===========================================================================
# Manual de Puentes — Tabla 2.4.5.3.1-2, factores de carga permanente gamma_p
# ===========================================================================
# LAS DIECIOCHO FILAS CON VALOR, aunque el calculo use cinco. Es la regla dura
# del proyecto: la tabla se transcribe entera y la eleccion se declara aparte,
# porque una tabla podada no deja ver de que se eligio una fila.
#
# LAS DOS COLUMNAS SE ESCRIBEN COMO LAS IMPRIME EL MANUAL, y no son iguales:
# «Maximo» va SIN tilde en el original y «Mínimo» CON ella. Es errata de la
# fuente, no de esta transcripcion, y por eso la primera no se «arregla». Si
# aqui se quitaran las dos tildes, la nota de erratas estaria atribuyendo al
# Manual una falta que seria del codigo.
#
# LA CELDA «N/A» NO ES «no declarado» NI «falta el dato»: la fuente dice
# expresamente que esa fila no tiene ese extremo. Tiene nombre propio para que
# ningun consumidor la lea como un cero, un uno o una omision -- y para que
# pedirla sea un error del expediente y no un KeyError. Existe por MAT-D15 /
# NOR-AAS-04: el criterio afirmaba que la fuente no declara minimo para EH en
# reposo, y lo declara (0.90); el N/A pertenece a la fila SIGUIENTE, «AEP Para
# paredes ancladas». Un corrimiento de una fila entre dos que comparten el
# maximo 1.35.
_USO_GAMMA_P = {
    "EH_activa": Usada(por=("M9.empujes_trasdos",)),
    "EV_muros_y_estribos_de_retencion": Usada(por=("M9.verificar_estabilidad",)),
    "EV_estructura_rigida_enterrada": Usada(por=("M8.factores_carga_flotacion",)),
    "EV_flexibles_alcantarillas_termoplasticas": Usada(por=("M8.factores_carga_flotacion",)),
    "EV_flexibles_cajon_metalico_plancha_fibra_vidrio": Usada(por=("M8.factores_carga_flotacion",)),
    "ES_carga_superficial_en_el_terreno": Usada(por=("M9.empujes_trasdos",)),
}
_NO_USADA_GAMMA_P = NoUsada(por_que_no=(
    "la fila describe un tipo de carga o de fundacion que este expediente no "
    "tiene -- pilotes, downdrag, superficie de rodadura, muros MSE, suelo "
    "claveteado, esfuerzos residuales --. Se transcribe porque es lo que deja "
    "ver de que se eligio la fila que si se usa: sin las dieciocho, «EV: "
    "Estructura rigida enterrada» seria un numero sin alternativas visibles"))

_FILAS_GAMMA_P = (
    FilaDeTabla(
        id="MP.TGAMMA_P#DC_componentes_y_auxiliares",
        etiqueta_literal='DC: Componentes y Auxiliares.',
        valores={"maximo": 1.25, "minimo": 0.9},
        uso=_USO_GAMMA_P.get("DC_componentes_y_auxiliares", _NO_USADA_GAMMA_P)),
    FilaDeTabla(
        id="MP.TGAMMA_P#DC_resistencia_IV_solamente",
        etiqueta_literal='DC: Resistencia IV Solamente.',
        valores={"maximo": 1.5, "minimo": 0.9},
        uso=_USO_GAMMA_P.get("DC_resistencia_IV_solamente", _NO_USADA_GAMMA_P)),
    FilaDeTabla(
        id="MP.TGAMMA_P#DD_pilotes_metodo_tomlinson",
        jerarquia=('DD: Downdrag',),
        etiqueta_literal='Pilotes, α Método de Tomlinson.',
        valores={"maximo": 1.4, "minimo": 0.25},
        uso=_USO_GAMMA_P.get("DD_pilotes_metodo_tomlinson", _NO_USADA_GAMMA_P)),
    FilaDeTabla(
        id="MP.TGAMMA_P#DD_pilotes_metodo_lambda",
        jerarquia=('DD: Downdrag',),
        etiqueta_literal='Pilotes, λ Método.',
        valores={"maximo": 1.05, "minimo": 0.3},
        uso=_USO_GAMMA_P.get("DD_pilotes_metodo_lambda", _NO_USADA_GAMMA_P)),
    FilaDeTabla(
        id="MP.TGAMMA_P#DD_pilotes_perforados_oneill_reese",
        jerarquia=('DD: Downdrag',),
        etiqueta_literal='Pilotes Perforados, (Drilled Shaft) Método de O’Neill and Reese (1999).',
        valores={"maximo": 1.25, "minimo": 0.35},
        uso=_USO_GAMMA_P.get("DD_pilotes_perforados_oneill_reese", _NO_USADA_GAMMA_P)),
    FilaDeTabla(
        id="MP.TGAMMA_P#DW_superficie_de_rodadura_y_accesorios",
        etiqueta_literal='DW: Superficie de rodadura y accesorios.',
        valores={"maximo": 1.5, "minimo": 0.65},
        uso=_USO_GAMMA_P.get("DW_superficie_de_rodadura_y_accesorios", _NO_USADA_GAMMA_P)),
    FilaDeTabla(
        id="MP.TGAMMA_P#EH_activa",
        jerarquia=('EH: Presión Horizontal de la tierra.',),
        etiqueta_literal='Activa.',
        valores={"maximo": 1.5, "minimo": 0.9},
        uso=_USO_GAMMA_P.get("EH_activa", _NO_USADA_GAMMA_P)),
    FilaDeTabla(
        id="MP.TGAMMA_P#EH_en_reposo",
        jerarquia=('EH: Presión Horizontal de la tierra.',),
        etiqueta_literal='En reposo.',
        valores={"maximo": 1.35, "minimo": 0.9},
        uso=_USO_GAMMA_P.get("EH_en_reposo", _NO_USADA_GAMMA_P)),
    FilaDeTabla(
        id="MP.TGAMMA_P#EH_AEP_paredes_ancladas",
        jerarquia=('EH: Presión Horizontal de la tierra.',),
        etiqueta_literal='AEP Para paredes ancladas.',
        valores={"maximo": 1.35, "minimo": CeldaSinValor.NO_APLICA},
        uso=_USO_GAMMA_P.get("EH_AEP_paredes_ancladas", _NO_USADA_GAMMA_P)),
    FilaDeTabla(
        id="MP.TGAMMA_P#EL_esfuerzos_residuales",
        etiqueta_literal='EL: Esfuerzos residuales acumulados resultantes del proceso constructivo, (Locked-in construction Stresses.)',
        valores={"maximo": 1.0, "minimo": 1.0},
        uso=_USO_GAMMA_P.get("EL_esfuerzos_residuales", _NO_USADA_GAMMA_P)),
    FilaDeTabla(
        id="MP.TGAMMA_P#EV_estabilidad_global",
        jerarquia=('EV: Presion vertical de la tierra',),
        etiqueta_literal='Estabilidad global.',
        valores={"maximo": 1.0, "minimo": CeldaSinValor.NO_APLICA},
        uso=_USO_GAMMA_P.get("EV_estabilidad_global", _NO_USADA_GAMMA_P)),
    FilaDeTabla(
        id="MP.TGAMMA_P#EV_muros_y_estribos_de_retencion",
        jerarquia=('EV: Presion vertical de la tierra',),
        etiqueta_literal='Muros y estribos de retención.',
        valores={"maximo": 1.35, "minimo": 1.0},
        uso=_USO_GAMMA_P.get("EV_muros_y_estribos_de_retencion", _NO_USADA_GAMMA_P)),
    FilaDeTabla(
        id="MP.TGAMMA_P#EV_estructura_rigida_enterrada",
        jerarquia=('EV: Presion vertical de la tierra',),
        etiqueta_literal='Estructura rígida enterrada.',
        valores={"maximo": 1.3, "minimo": 0.9},
        uso=_USO_GAMMA_P.get("EV_estructura_rigida_enterrada", _NO_USADA_GAMMA_P)),
    FilaDeTabla(
        id="MP.TGAMMA_P#EV_porticos_rigidos",
        jerarquia=('EV: Presion vertical de la tierra',),
        etiqueta_literal='Pórticos rígidos.',
        valores={"maximo": 1.35, "minimo": 0.9},
        uso=_USO_GAMMA_P.get("EV_porticos_rigidos", _NO_USADA_GAMMA_P)),
    FilaDeTabla(
        id="MP.TGAMMA_P#EV_flexibles_cajon_metalico_plancha_fibra_vidrio",
        jerarquia=('EV: Presion vertical de la tierra', 'Estructuras flexible enterradas'),
        etiqueta_literal='o Alcantarillas cajón metálicas, plancas estructurales con corrugaciones y alcantarillas de fibra de vidrio.',
        valores={"maximo": 1.5, "minimo": 0.9},
        uso=_USO_GAMMA_P.get("EV_flexibles_cajon_metalico_plancha_fibra_vidrio", _NO_USADA_GAMMA_P)),
    FilaDeTabla(
        id="MP.TGAMMA_P#EV_flexibles_alcantarillas_termoplasticas",
        jerarquia=('EV: Presion vertical de la tierra', 'Estructuras flexible enterradas'),
        etiqueta_literal='o Alcantarillas termoplásticas.',
        valores={"maximo": 1.3, "minimo": 0.9},
        uso=_USO_GAMMA_P.get("EV_flexibles_alcantarillas_termoplasticas", _NO_USADA_GAMMA_P)),
    FilaDeTabla(
        id="MP.TGAMMA_P#EV_flexibles_entre_otros",
        jerarquia=('EV: Presion vertical de la tierra', 'Estructuras flexible enterradas'),
        etiqueta_literal='o Entre otros.',
        valores={"maximo": 1.95, "minimo": 0.9},
        uso=_USO_GAMMA_P.get("EV_flexibles_entre_otros", _NO_USADA_GAMMA_P)),
    FilaDeTabla(
        id="MP.TGAMMA_P#ES_carga_superficial_en_el_terreno",
        etiqueta_literal='ES: Carga superficial(Sobrecarga) en el terreno',
        valores={"maximo": 1.5, "minimo": 0.75},
        uso=_USO_GAMMA_P.get("ES_carga_superficial_en_el_terreno", _NO_USADA_GAMMA_P)),
)

T_MP_GAMMA_P = _tabla(
    id="MP.TGAMMA_P",
    cita_id="MP.T2.4.5.3.1-2",
    titulo_literal="Tabla 2.4.5.3.1-2 Factores de carga para cargas permanentes, γp",
    columnas=(
        ColumnaDeTabla(id="tipo_de_carga",
                       etiqueta_literal=("Tipo de Carga, Tipo de Fundaciones, "
                                         "y Métodos Usados para Fuerza de "
                                         "Arrastre Hacia Abajo (Downdrag)"),
                       unidad="",
                       uso=Usada(por=("M8.factores_carga_flotacion", "M9.verificar_estabilidad"))),
        # «Maximo» SIN tilde y «Mínimo» CON ella: asi lo imprime el Manual.
        ColumnaDeTabla(id="maximo", etiqueta_literal="Maximo", unidad="",
                       uso=Usada(por=("M9.verificar_estabilidad",))),
        ColumnaDeTabla(id="minimo", etiqueta_literal="Mínimo", unidad="",
                       uso=Usada(por=("M8.factores_carga_flotacion",))),
    ),
    filas=_FILAS_GAMMA_P,
    fuente_declarada_por_la_tabla="",
    erratas=("DIS-MP-ERRATAS-GAMMA-P",),
    alcance=Integra(),
    vistas_de_calculo=("TABLA_GAMMA_P_FILAS",),
)


# ===========================================================================
# Manual de Puentes — Tabla 2.4.5.3.1-1, combinaciones de carga
# ===========================================================================
# PARCIAL POR FILAS, COMPLETA POR COLUMNAS, y las dos mitades de esa frase
# salen de campos distintos: `alcance = Acotada` dice lo primero con su razon,
# y las catorce columnas transcritas dicen lo segundo. Las otras diez filas de
# la tabla -- Resistencia II a V, Evento Extremo II, Servicio II a IV y Fatiga
# I y II -- no estan porque ninguna fase del proyecto las evalua: no es una
# tabla podada, es que la Sec. 9.2 elige TRES combinaciones y estas son esas.
#
# LA CELDA «--» ES LA FUENTE DICIENDO QUE AHI NO HAY FACTOR, no un cero.
# Y donde la columna de cargas permanentes remite a la Tabla -2, la celda lo
# dice con un marcador propio en vez de con un numero inventado.
#
# EVENTO EXTREMO I LLEVA 1.00 EN LAS PERMANENTES, NO gamma_p, y no es un error
# de transcripcion: lo dicen las dos fuentes, y el comentario C3.4.1 de AASHTO
# explica por que ("Prior to 2015, these Specifications used a value for
# gamma_p greater than 1.0. This practice went against the intended philosophy
# behind the Extreme Event Limit State", pag. impresa 3-10).

_FILAS_COMBINACIONES = (
    FilaDeTabla(
        id="MP.TCOMB#Resistencia_I",
        etiqueta_literal='Resistencia I',
        valores={"permanentes": CeldaSinValor.REMITE_A_OTRA_TABLA, "LS": 1.75, "WA": '1.0 / 1.0', "WS": CeldaSinValor.NO_PARTICIPA, "WL": CeldaSinValor.NO_PARTICIPA, "FR": 1.0, "TU": '0.5 / 1.2', "TG": 'gamma_TG', "SE": 'gamma_SE', "EQ": CeldaSinValor.NO_PARTICIPA, "BL": CeldaSinValor.NO_PARTICIPA, "IC": CeldaSinValor.NO_PARTICIPA, "CT": CeldaSinValor.NO_PARTICIPA, "CV": CeldaSinValor.NO_PARTICIPA},
        uso=Usada(por=("M8.factores_carga_flotacion", "M9.combinaciones"))),
    FilaDeTabla(
        id="MP.TCOMB#Servicio_I",
        etiqueta_literal='Servicio I',
        valores={"permanentes": '1.0 / 1.0', "LS": 1.0, "WA": '1.0 / 1.0', "WS": 0.3, "WL": 1.0, "FR": 1.0, "TU": '1.0 / 1.2', "TG": 'gamma_TG', "SE": 'gamma_SE', "EQ": CeldaSinValor.NO_PARTICIPA, "BL": CeldaSinValor.NO_PARTICIPA, "IC": CeldaSinValor.NO_PARTICIPA, "CT": CeldaSinValor.NO_PARTICIPA, "CV": CeldaSinValor.NO_PARTICIPA},
        uso=Usada(por=("M8.factores_carga_flotacion", "M9.combinaciones"))),
    FilaDeTabla(
        id="MP.TCOMB#Evento_Extremo_I",
        etiqueta_literal='Evento Extremo I',
        valores={"permanentes": '1.0 / 1.0', "LS": 'gamma_EQ', "WA": '1.0 / 1.0', "WS": CeldaSinValor.NO_PARTICIPA, "WL": CeldaSinValor.NO_PARTICIPA, "FR": 1.0, "TU": CeldaSinValor.NO_PARTICIPA, "TG": CeldaSinValor.NO_PARTICIPA, "SE": CeldaSinValor.NO_PARTICIPA, "EQ": '1.0 / 1.0', "BL": CeldaSinValor.NO_PARTICIPA, "IC": CeldaSinValor.NO_PARTICIPA, "CT": CeldaSinValor.NO_PARTICIPA, "CV": CeldaSinValor.NO_PARTICIPA},
        uso=Usada(por=("M8.factores_carga_flotacion", "M9.combinaciones"))),
)


T_MP_COMBINACIONES = _tabla(
    id="MP.TCOMB",
    cita_id="MP.T2.4.5.3.1-1",
    titulo_literal="Tabla 2.4.5.3.1-1 Combinaciones de Carga y Factores de Carga",
    columnas=tuple(
        ColumnaDeTabla(id=cid, etiqueta_literal=etiqueta, unidad="",
                       uso=uso)
        for cid, etiqueta, uso in (
            ("permanentes", "DC DD DW EH EV ES EL PS CR SH",
             Usada(por=("M8.factores_carga_flotacion", "M9.combinaciones"))),
            ("LS", "LL IM CE BR PL LS", Usada(por=("M9.empujes_trasdos",))),
            ("WA", "WA", Usada(por=("M8.factores_carga_flotacion",))),
            ("WS", "WS", NoUsada(por_que_no="ninguna fase evalua viento sobre la estructura")),
            ("WL", "WL", NoUsada(por_que_no="ninguna fase evalua viento sobre la carga viva")),
            ("FR", "FR", NoUsada(por_que_no="ninguna fase evalua friccion")),
            ("TU", "TU", NoUsada(por_que_no="ninguna fase evalua temperatura uniforme")),
            ("TG", "TG", NoUsada(por_que_no="ninguna fase evalua gradiente termico")),
            ("SE", "SE", NoUsada(por_que_no="ninguna fase evalua asentamiento diferencial")),
            ("EQ", "EQ", Usada(por=("M9.demanda_sismica_cabezal",))),
            ("BL", "BL", NoUsada(por_que_no="ninguna fase evalua explosion")),
            ("IC", "IC", NoUsada(por_que_no="ninguna fase evalua carga de hielo")),
            ("CT", "CT", NoUsada(por_que_no="ninguna fase evalua colision de vehiculo")),
            ("CV", "CV", NoUsada(por_que_no="ninguna fase evalua colision de embarcacion")),
        )),
    filas=_FILAS_COMBINACIONES,
    notas_al_pie=(
        NotaAlPie(marca="", texto=Verbatim(
            texto=("Usar solamente uno de los indicados en estas columnas en "
                   "cada combinación"),
            pagina_pdf=144)),
    ),
    alcance=Acotada(
        razon=("la Sec. 9.2 de la hoja de ruta nombra TRES combinaciones "
               "-- Resistencia I, Servicio I y Evento Extremo I -- y ninguna "
               "fase del proyecto evalua las otras diez"),
        que_queda_fuera=("Resistencia II, III, IV y V; Evento Extremo II; "
                         "Servicio II, III y IV; Fatiga I y Fatiga II"),
        donde_leerlo=("Manual de Puentes, num. 2.4.5.3.1, Tabla 2.4.5.3.1-1, "
                      "pag. impresa 143 (PDF 144)")),
    vistas_de_calculo=("TABLA_COMBINACIONES_FILAS",),
)


# ===========================================================================
# Manual de Puentes — Tabla 2.9.1.5.5.3-1, recubrimiento de concreto
# ===========================================================================
# LO QUE EL TITULO DE LA TABLA DICE Y NADIE HABIA LEIDO -- y es la clave de
# todo el cluster C07 --: «Recubrimiento para las armaduras principales de
# aceros NO PROTEGIDAS». La tabla peruana tiene UNA sola columna porque cubre
# UNA sola categoria de acero: la no protegida, que la 9a ed. de AASHTO llama
# Categoria A. El acero epoxico o galvanizado el Manual lo trata en un numeral
# aparte, el 2.9.1.5.5.4 «Recubrimiento Protector». De modo que los 3.0 in de
# «ubicaciones costeras» NO son «el recubrimiento de AASHTO»: son el del acero
# SIN recubrir, y con acero protegido la tabla de la 9a ed. baja a 2.0 in.
#
# Los valores se transcriben en mm -- la unidad en que este proyecto
# especifica recubrimientos, porque E.060 Art. 7.7.1 esta escrito en mm -- con
# la pulgada de la fuente al lado. 1 in = 25.4 mm exacto: 3.0 in son 76.2 mm y
# no 75 (MAT-D16).
_USO_RECUB = {
    "vaciado_contra_suelo": Usada(por=("M9._recubrimiento_aashto_detallado",)),
    "costera": Usada(por=("M9._recubrimiento_aashto_detallado",)),
    "exterior_no_superior": Usada(por=("M9._recubrimiento_aashto_detallado",)),
}
_NO_USADA_RECUB = NoUsada(por_que_no=(
    "la fila describe un elemento que este expediente no tiene -- pilotes, "
    "pilares, tableros, paneles prefabricados, alcantarillas cajon "
    "prefabricadas -- o una exposicion que no le aplica. Se transcribe entera "
    "porque es lo que deja ver que las tres filas que si se usan son las que "
    "corresponden a un cabezal vaciado contra el suelo en ubicacion costera"))




_FILAS_RECUBRIMIENTO_MP = (
    FilaDeTabla(
        id="MP.TRECUB#agua_salada",
        etiqueta_literal='Exposición directa al agua salada',
        valores={"recubrimiento_mm": 101.6, "recubrimiento_in": 4.0},
        uso=_USO_RECUB.get("agua_salada", _NO_USADA_RECUB)),
    FilaDeTabla(
        id="MP.TRECUB#vaciado_contra_suelo",
        etiqueta_literal='Vaciado del concreto contra el suelo',
        valores={"recubrimiento_mm": 76.2, "recubrimiento_in": 3.0},
        uso=_USO_RECUB.get("vaciado_contra_suelo", _NO_USADA_RECUB)),
    FilaDeTabla(
        id="MP.TRECUB#costera",
        etiqueta_literal='Ubicaciones costeras',
        valores={"recubrimiento_mm": 76.2, "recubrimiento_in": 3.0},
        uso=_USO_RECUB.get("costera", _NO_USADA_RECUB)),
    FilaDeTabla(
        id="MP.TRECUB#sales_anticongelantes",
        etiqueta_literal='sales_anticongelantes',
        valores={"recubrimiento_mm": 63.5, "recubrimiento_in": 2.5},
        uso=_USO_RECUB.get("sales_anticongelantes", _NO_USADA_RECUB)),
    FilaDeTabla(
        id="MP.TRECUB#tableros_neumaticos_clavos",
        etiqueta_literal='tableros_neumaticos_clavos',
        valores={"recubrimiento_mm": 63.5, "recubrimiento_in": 2.5},
        uso=_USO_RECUB.get("tableros_neumaticos_clavos", _NO_USADA_RECUB)),
    FilaDeTabla(
        id="MP.TRECUB#exterior_no_superior",
        etiqueta_literal='exterior_no_superior',
        valores={"recubrimiento_mm": 50.8, "recubrimiento_in": 2.0},
        uso=_USO_RECUB.get("exterior_no_superior", _NO_USADA_RECUB)),
    FilaDeTabla(
        id="MP.TRECUB#interior_hasta_n11",
        etiqueta_literal='interior_hasta_n11',
        valores={"recubrimiento_mm": 38.1, "recubrimiento_in": 1.5},
        uso=_USO_RECUB.get("interior_hasta_n11", _NO_USADA_RECUB)),
    FilaDeTabla(
        id="MP.TRECUB#interior_n14_n18",
        etiqueta_literal='interior_n14_n18',
        valores={"recubrimiento_mm": 50.8, "recubrimiento_in": 2.0},
        uso=_USO_RECUB.get("interior_n14_n18", _NO_USADA_RECUB)),
    FilaDeTabla(
        id="MP.TRECUB#losa_in_situ_inferior_hasta_n11",
        etiqueta_literal='losa_in_situ_inferior_hasta_n11',
        valores={"recubrimiento_mm": 25.4, "recubrimiento_in": 1.0},
        uso=_USO_RECUB.get("losa_in_situ_inferior_hasta_n11", _NO_USADA_RECUB)),
    FilaDeTabla(
        id="MP.TRECUB#losa_in_situ_inferior_n14_n18",
        etiqueta_literal='losa_in_situ_inferior_n14_n18',
        valores={"recubrimiento_mm": 50.8, "recubrimiento_in": 2.0},
        uso=_USO_RECUB.get("losa_in_situ_inferior_n14_n18", _NO_USADA_RECUB)),
    FilaDeTabla(
        id="MP.TRECUB#paneles_prefabricados_encofrados",
        etiqueta_literal='paneles_prefabricados_encofrados',
        valores={"recubrimiento_mm": 20.32, "recubrimiento_in": 0.8},
        uso=_USO_RECUB.get("paneles_prefabricados_encofrados", _NO_USADA_RECUB)),
    FilaDeTabla(
        id="MP.TRECUB#pilar_prefabricado_no_corrosivo",
        etiqueta_literal='pilar_prefabricado_no_corrosivo',
        valores={"recubrimiento_mm": 50.8, "recubrimiento_in": 2.0},
        uso=_USO_RECUB.get("pilar_prefabricado_no_corrosivo", _NO_USADA_RECUB)),
    FilaDeTabla(
        id="MP.TRECUB#pilar_prefabricado_corrosivo",
        etiqueta_literal='pilar_prefabricado_corrosivo',
        valores={"recubrimiento_mm": 76.2, "recubrimiento_in": 3.0},
        uso=_USO_RECUB.get("pilar_prefabricado_corrosivo", _NO_USADA_RECUB)),
    FilaDeTabla(
        id="MP.TRECUB#pilote_prefabricado_pretensado",
        etiqueta_literal='pilote_prefabricado_pretensado',
        valores={"recubrimiento_mm": 50.8, "recubrimiento_in": 2.0},
        uso=_USO_RECUB.get("pilote_prefabricado_pretensado", _NO_USADA_RECUB)),
    FilaDeTabla(
        id="MP.TRECUB#pilar_in_situ_no_corrosivo",
        etiqueta_literal='pilar_in_situ_no_corrosivo',
        valores={"recubrimiento_mm": 50.8, "recubrimiento_in": 2.0},
        uso=_USO_RECUB.get("pilar_in_situ_no_corrosivo", _NO_USADA_RECUB)),
    FilaDeTabla(
        id="MP.TRECUB#pilar_in_situ_corrosivo_general",
        etiqueta_literal='pilar_in_situ_corrosivo_general',
        valores={"recubrimiento_mm": 76.2, "recubrimiento_in": 3.0},
        uso=_USO_RECUB.get("pilar_in_situ_corrosivo_general", _NO_USADA_RECUB)),
    FilaDeTabla(
        id="MP.TRECUB#pilar_in_situ_corrosivo_protegida",
        etiqueta_literal='pilar_in_situ_corrosivo_protegida',
        valores={"recubrimiento_mm": 76.2, "recubrimiento_in": 3.0},
        uso=_USO_RECUB.get("pilar_in_situ_corrosivo_protegida", _NO_USADA_RECUB)),
    FilaDeTabla(
        id="MP.TRECUB#pilar_in_situ_cascaras",
        etiqueta_literal='pilar_in_situ_cascaras',
        valores={"recubrimiento_mm": 50.8, "recubrimiento_in": 2.0},
        uso=_USO_RECUB.get("pilar_in_situ_cascaras", _NO_USADA_RECUB)),
    FilaDeTabla(
        id="MP.TRECUB#pilar_in_situ_tremie_o_lechada",
        etiqueta_literal='pilar_in_situ_tremie_o_lechada',
        valores={"recubrimiento_mm": 76.2, "recubrimiento_in": 3.0},
        uso=_USO_RECUB.get("pilar_in_situ_tremie_o_lechada", _NO_USADA_RECUB)),
    FilaDeTabla(
        id="MP.TRECUB#alcantarilla_cajon_prefab_losa_de_rodadura",
        etiqueta_literal='alcantarilla_cajon_prefab_losa_de_rodadura',
        valores={"recubrimiento_mm": 63.5, "recubrimiento_in": 2.5},
        uso=_USO_RECUB.get("alcantarilla_cajon_prefab_losa_de_rodadura", _NO_USADA_RECUB)),
    FilaDeTabla(
        id="MP.TRECUB#alcantarilla_cajon_prefab_losa_menos_2_pies",
        etiqueta_literal='Alcantarillas de cajón de concreto prefabricados: forjados con inferior a 2 pies de relleno que no se utilicen como una superficie de conducción',
        valores={"recubrimiento_mm": 50.8, "recubrimiento_in": 2.0},
        uso=_USO_RECUB.get("alcantarilla_cajon_prefab_losa_menos_2_pies", _NO_USADA_RECUB)),
    FilaDeTabla(
        id="MP.TRECUB#alcantarilla_cajon_prefab_otros_miembros",
        etiqueta_literal='alcantarilla_cajon_prefab_otros_miembros',
        valores={"recubrimiento_mm": 25.4, "recubrimiento_in": 1.0},
        uso=_USO_RECUB.get("alcantarilla_cajon_prefab_otros_miembros", _NO_USADA_RECUB)),
)

T_MP_RECUBRIMIENTO = _tabla(
    id="MP.TRECUB",
    cita_id="MP.T2.9.1.5.5.3-1",
    titulo_literal=("Tabla 2.9.1.5.5.3-1 Recubrimiento para las armaduras "
                    "principales de aceros no protegidas"),
    columnas=(
        ColumnaDeTabla(id="situacion", etiqueta_literal="Situación", unidad="",
                       uso=Usada(por=("M9._recubrimiento_aashto_detallado",))),
        ColumnaDeTabla(id="recubrimiento_in",
                       etiqueta_literal="Recubrimiento (in.)", unidad="in",
                       uso=NoUsada(por_que_no=(
                           "el calculo opera en SI y consume la columna en "
                           "mm; la pulgada se transcribe porque es la unidad "
                           "en que la fuente lo imprime y sin ella no se "
                           "puede comprobar la conversion"))),
        ColumnaDeTabla(id="recubrimiento_mm",
                       etiqueta_literal="Recubrimiento (mm)", unidad="mm",
                       uso=Usada(por=("M9._recubrimiento_aashto_detallado",))),
    ),
    filas=_FILAS_RECUBRIMIENTO_MP,
    modificadores=(
        Modificador(
            id="MOD-RECUB-AC",
            cita_id="MP.T2.9.1.5.5.3-1",
            concepto="factor por relación agua-cemento",
            texto=Verbatim(texto="Para W/C <= 0.40", pagina_pdf=378),
            sobre_que=("multiplica el recubrimiento de cualquier fila de esta "
                       "tabla"),
            orden=OrdenDeAplicacion.ANTES_DE_CRUZAR_FUENTES,
            tramos=(
                TramoDeModificador(
                    condicion=CondicionAplicacion(
                        id="COND-AC-BAJA",
                        texto=Verbatim(texto="Para W/C <= 0.40",
                                       pagina_pdf=378),
                        cita_id="MP.T2.9.1.5.5.3-1",
                        resuelve=PorCriterio(clave="exposicion_quimica_ems")),
                    factor=0.8, etiqueta_literal="Para W/C <= 0.40 ... 0.8"),
                TramoDeModificador(
                    condicion=CondicionAplicacion(
                        id="COND-AC-ALTA",
                        texto=Verbatim(texto="Para W/C >= 0.50",
                                       pagina_pdf=378),
                        cita_id="MP.T2.9.1.5.5.3-1",
                        resuelve=PorCriterio(clave="exposicion_quimica_ems")),
                    factor=1.2, etiqueta_literal="Para W/C >= 0.50 ... 1.2"),
            ),
            piso=(25.4, "MP.T2.9.1.5.5.3-1"),
            lagunas=(
                Laguna(
                    que_no_cubre=("la banda 0.40 < W/C < 0.50. El Manual "
                                  "imprime SOLO DOS viñetas y AASHTO tres: el "
                                  "tramo intermedio, con factor 1.0, esta en "
                                  "el Art. 5.10.1 de AASHTO (pag. impresa "
                                  "5-167) y el corpus peruano no lo trae"),
                    con_que_regla=("un criterio [C], no copiando el 1.0 de la "
                                   "otra fuente hacia adentro de la "
                                   "transcripcion peruana. LA BANDA ES "
                                   "ALCANZABLE en este expediente: con "
                                   "sulfatos severos y sin cloruros la a/c "
                                   "maxima resulta 0.45"),
                    quien_lo_cierra=("criterios_adoptados["
                                     "'factor_recubrimiento_banda_intermedia_ac']"),
                    si_nadie_lo_cierra=Efecto.BLOQUEA),
            ),
        ),
    ),
    alcance=Integra(),
    vistas_de_calculo=("RECUBRIMIENTO_MP_MM",),
)


# ===========================================================================
# Manual de Puentes — Tabla 2.4.3.11.2.1.2-1, factor de sitio F_pga
# ===========================================================================
# LA TABLA ENTERA -- sus seis filas y sus cinco columnas --, no las tres que
# el calculo consume. Y TRES DE SUS RASGOS SOLO SE VEN RENDERIZANDO, que es
# por lo que su cita lleva `metodo = IMAGEN`:
#
#   1. El «1» del encabezado superior es la llamada a la Nota 1, no un
#      exponente.
#   2. Los dos rotulos extremos son DESIGUALDADES ESTRICTAS -- «PGA < 0.10» y
#      «PGA > 0.50» --, y el `>` de la ultima no sobrevive a la extraccion de
#      texto plano.
#   3. El asterisco de la fila F remite a la Nota 2 y NO es un cero ni un
#      olvido: es la fuente diciendo que ahi no hay factor.
#
# QUE HACER CON UN PGA DE EXACTAMENTE 0.50 -- leer esa columna o interpolar
# contra la anterior -- LA TABLA NO LO RESUELVE, y el PGA de este proyecto cae
# justo sobre ese borde. Es laguna de la fuente, no del registro
# (NOR-PUE-11), y la cierra el criterio, no un `>=` del codigo.
_NO = NoUsada(por_que_no=(
    "la fila describe una clase de sitio que este expediente no se atribuye. "
    "Se transcribe entera porque es lo que deja ver que el salto de la "
    "clase D a la E dobla el factor a PGA bajo y lo invierte a PGA alto"))

_FILAS_F_PGA = (
    FilaDeTabla(
        id="MP.TFPGA#A",
        etiqueta_literal="A",
        valores={"pga_lt_0_10": 0.8, "pga_0_20": 0.8, "pga_0_30": 0.8, "pga_0_40": 0.8, "pga_gt_0_50": 0.8},
        uso=Usada(por=("M9.f_pga",))),
    FilaDeTabla(
        id="MP.TFPGA#B",
        etiqueta_literal="B",
        valores={"pga_lt_0_10": 1.0, "pga_0_20": 1.0, "pga_0_30": 1.0, "pga_0_40": 1.0, "pga_gt_0_50": 1.0},
        uso=Usada(por=("M9.f_pga",))),
    FilaDeTabla(
        id="MP.TFPGA#C",
        etiqueta_literal="C",
        valores={"pga_lt_0_10": 1.2, "pga_0_20": 1.2, "pga_0_30": 1.1, "pga_0_40": 1.0, "pga_gt_0_50": 1.0},
        uso=Usada(por=("M9.f_pga",))),
    FilaDeTabla(
        id="MP.TFPGA#D",
        etiqueta_literal="D",
        valores={"pga_lt_0_10": 1.6, "pga_0_20": 1.4, "pga_0_30": 1.2, "pga_0_40": 1.1, "pga_gt_0_50": 1.0},
        uso=Usada(por=("M9.f_pga",))),
    FilaDeTabla(
        id="MP.TFPGA#E",
        etiqueta_literal="E",
        valores={"pga_lt_0_10": 2.5, "pga_0_20": 1.7, "pga_0_30": 1.2, "pga_0_40": 0.9, "pga_gt_0_50": 0.9},
        uso=PendienteDeCondicion(condicion_id="COND-CLASE-DE-SITIO")),
    FilaDeTabla(
        id="MP.TFPGA#F",
        etiqueta_literal="F",
        valores={"pga_lt_0_10": CeldaSinValor.EXIGE_ESTUDIO, "pga_0_20": CeldaSinValor.EXIGE_ESTUDIO, "pga_0_30": CeldaSinValor.EXIGE_ESTUDIO, "pga_0_40": CeldaSinValor.EXIGE_ESTUDIO, "pga_gt_0_50": CeldaSinValor.EXIGE_ESTUDIO},
        llamadas_a_nota=("2",),
        uso=PendienteDeCondicion(condicion_id="COND-CLASE-DE-SITIO")),
)

T_MP_F_PGA = _tabla(
    id="MP.TFPGA",
    cita_id="MP.T2.4.3.11.2.1.2-1",
    titulo_literal=("Tabla 2.4.3.11.2.1.2-1 Valores de Factor de Sitio, F_pga "
                    "En Periodo-Cero en el Espectro de Aceleracion"),
    encabezados_superiores=("Coeficiente Aceleracion Pico del Terreno (PGA)1",),
    columnas=(
        ColumnaDeTabla(id="clase_de_sitio",
                       etiqueta_literal="Clase de Sitio", unidad="",
                       uso=PendienteDeCondicion(
                           condicion_id="COND-CLASE-DE-SITIO")),
        ColumnaDeTabla(id="pga_lt_0_10", etiqueta_literal="PGA < 0.10",
                       unidad="g", uso=Usada(por=("M9.f_pga",))),
        ColumnaDeTabla(id="pga_0_20", etiqueta_literal="PGA = 0.20",
                       unidad="g", uso=Usada(por=("M9.f_pga",))),
        ColumnaDeTabla(id="pga_0_30", etiqueta_literal="PGA = 0.30",
                       unidad="g", uso=Usada(por=("M9.f_pga",))),
        ColumnaDeTabla(id="pga_0_40", etiqueta_literal="PGA = 0.40",
                       unidad="g", uso=Usada(por=("M9.f_pga",))),
        ColumnaDeTabla(id="pga_gt_0_50", etiqueta_literal="PGA > 0.50",
                       unidad="g", uso=Usada(por=("M9.f_pga",))),
    ),
    filas=_FILAS_F_PGA,
    notas_al_pie=(
        # R3b: tildes verificadas contra la pagina renderizada (PDF 124).
        # «geotecnicas» y «especificas» van sin tilde porque ASI las imprime
        # la fuente: son erratas del PDF y T21 manda conservarlas.
        NotaAlPie(marca="1", texto=Verbatim(
            texto=("Usar línea recta de interpolación para valores "
                   "intermedios de PGA."),
            pagina_pdf=124)),
        NotaAlPie(marca="2", texto=Verbatim(
            texto=("Llevar a cabo investigaciones geotecnicas especificas del "
                   "sitio y análisis de respuesta dinámica de sitio, para "
                   "todos los sitios en sitio clase F"),
            pagina_pdf=124)),
    ),
    lagunas=(
        Laguna(
            que_no_cubre=("un PGA de EXACTAMENTE 0.50. La ultima columna se "
                          "rotula «PGA > 0.50», desigualdad estricta, y la "
                          "anterior es «PGA = 0.40»: la tabla no dice si el "
                          "borde se lee en la ultima columna o se interpola "
                          "contra la anterior. EL PGA DE ESTE PROYECTO CAE "
                          "JUSTO AHI, de modo que no es un caso teorico"),
            con_que_regla=("un criterio [A] declarado, no un `>=` del codigo: "
                           "la decision es del proyectista porque la fuente "
                           "no la toma"),
            quien_lo_cierra=("criterios_adoptados["
                             "'F_pga_lectura_columna_extrema']"),
            si_nadie_lo_cierra=Efecto.BLOQUEA),
    ),
    # El barrido que sostiene la laguna, verificado sobre la pagina
    # renderizada: nada en el numeral 2.4.3.11.2.1.2 ni en sus tablas trae
    # regla de borde, y la estrictez de los rotulos es deliberada -- la
    # tabla de zonas sismicas del mismo capitulo si imprime <= cuando quiere
    # decirlo --. El detalle, en la afirmacion.
    afirmaciones_negativas=(_c.SIN_REGLA_DE_BORDE_EN_TFPGA,),
    alcance=Integra(),
    vistas_de_calculo=("F_PGA_TABLA",),
)


# ===========================================================================
# HDS-5 — Tabla A.1, constantes de las ecuaciones de control de entrada
# ===========================================================================
# ACOTADA A LAS EMBOCADURAS DE BARRIL (hasta T-2, a las tres cartas del
# catalogo y las quince del cajon; ver `alcance`), y con la razon. De sus NUEVE
# columnas impresas, cuatro son constantes de la ecuacion (K, M, c, Y) y las
# otras cinco identifican la carta; de ahi que el repositorio afirmara que la
# tabla «contiene solo K, M, c e Y» -- cierto en cuanto a CONSTANTES DE
# ECUACION, que es lo que NOR-HDS-03 discutia: no hay columna K_u ni columna
# K_s, y esos dos viven en la lista de variables del num. A.2.1.
#
# ERRATA DE LA PROPIA FUENTE, hallada al verificar: el titulo dice «for Charts
# in Appendix G» y en esta 3a edicion NO EXISTE un Apendice G -- las cartas
# estan en el Apendice C --. Se transcribe como lo imprime, con la
# advertencia, para que quien lo busque lo encuentre.
T_HDS5_A1 = _tabla(
    id="HDS5_3ED.TA1",
    cita_id="HDS5_3ED.TA.1",
    titulo_literal=("Table A.1.  Constants for Inlet Control Equations for "
                    "Charts in Appendix G."),
    columnas=(
        ColumnaDeTabla(id="chart_no", etiqueta_literal="Chart No", unidad="",
                       uso=Usada(por=("M2.materiales_candidatos",))),
        ColumnaDeTabla(id="shape_and_material",
                       etiqueta_literal="Shape and Material", unidad="",
                       uso=Usada(por=("M2.materiales_candidatos",))),
        ColumnaDeTabla(id="nomograph_scale",
                       etiqueta_literal="Nomograph Scale", unidad="",
                       uso=NoUsada(por_que_no=(
                           "identifica la escala del nomograma impreso; este "
                           "programa resuelve las ecuaciones y no lee "
                           "nomogramas"))),
        ColumnaDeTabla(id="inlet_configuration",
                       etiqueta_literal="Inlet Configuration", unidad="",
                       uso=Usada(por=("criterios_adoptados['ke_entrada']",))),
        # USADA DESDE C3, y hasta D9 esta columna seguia rotulada `NoUsada`
        # con la razon de C0 («las tres filas del catalogo son Form 1 y M4
        # implementa esa forma»): `constantes_normativas.HDS5_INLET` la lee
        # a `ConstantesHDS5.forma` y `M4.control_entrada` bifurca por ella
        # (`_hw_sobre_D_no_sumergido`). Un rotulo de «no usada» sobre la
        # columna que decide la ecuacion era la ultima huella del defecto
        # que DIS-HR-FORMAS-HDS5 registro contra la v8, esta vez en el
        # propio registro; se corrige en la misma sesion que lo resuelve.
        ColumnaDeTabla(id="equation_form",
                       etiqueta_literal="Equation Form", unidad="",
                       uso=Usada(por=("M4.control_entrada",))),
        ColumnaDeTabla(id="K", etiqueta_literal="Unsubmerged K", unidad="",
                       uso=Usada(por=("M4.control_entrada",))),
        ColumnaDeTabla(id="M", etiqueta_literal="Unsubmerged M", unidad="",
                       uso=Usada(por=("M4.control_entrada",))),
        ColumnaDeTabla(id="c", etiqueta_literal="Submerged c", unidad="",
                       uso=Usada(por=("M4.control_entrada",))),
        ColumnaDeTabla(id="Y", etiqueta_literal="Submerged Y", unidad="",
                       uso=Usada(por=("M4.control_entrada",))),
        ColumnaDeTabla(id="references", etiqueta_literal="References",
                       unidad="",
                       uso=NoUsada(por_que_no=(
                           "son las referencias bibliograficas de cada carta "
                           "(Bossy 1963, FHWA 1974, NBS 5th, HEC 13); no "
                           "entran en ninguna formula"))),
    ),
    filas=(
        FilaDeTabla(
            id="HDS5_3ED.TA1#circular_concreto_square_edge_headwall",
            etiqueta_literal="Square edge w/headwall",
            jerarquia=("1", "Circular Concrete"),
            valores={"chart_no": 1, "shape_and_material": "Circular Concrete",
                     "nomograph_scale": 1,
                     "inlet_configuration": "Square edge w/headwall",
                     "equation_form": 1, "K": 0.0098, "M": 2.00,
                     "c": 0.0398, "Y": 0.67, "references": "1, 2"},
            uso=Usada(por=("M4.control_entrada",))),
        FilaDeTabla(
            id="HDS5_3ED.TA1#circular_cmp_headwall",
            etiqueta_literal="Headwall",
            jerarquia=("2", "Circular CM"),
            valores={"chart_no": 2, "shape_and_material": "Circular CM",
                     "nomograph_scale": 1, "inlet_configuration": "Headwall",
                     "equation_form": 1, "K": 0.0078, "M": 2.00,
                     "c": 0.0379, "Y": 0.69, "references": "1, 2"},
            uso=Usada(por=("M4.control_entrada",))),
        FilaDeTabla(
            id="HDS5_3ED.TA1#circular_cmp_mitered",
            etiqueta_literal="Mitered to slope",
            jerarquia=("2", "Circular CM"),
            valores={"chart_no": 2, "shape_and_material": "Circular CM",
                     "nomograph_scale": 2,
                     "inlet_configuration": "Mitered to slope",
                     "equation_form": 1, "K": 0.0210, "M": 1.33,
                     "c": 0.0463, "Y": 0.75, "references": "1, 2"},
            uso=NoUsada(por_que_no=(
                "este proyecto adopta la embocadura a ras del muro (square "
                "edge with headwall); la de inglete se transcribe porque es "
                "la alternativa que el criterio 'embocadura' podria elegir, y "
                "porque su Ks de +0.7 es el que se confunde con el ke de 0.7 "
                "de la Tabla C.2 -- dos coeficientes distintos con el mismo "
                "numero"))),

        # --- T-2 --- (cadena T, 2026-11-11; INF-3.2.2) ----------------------
        # LAS CINCO FILAS CIRCULARES QUE FALTABAN DE LAS CARTAS 1, 2 Y 3, leidas
        # de la PDF 197 por su capa de texto y contra la pagina renderizada.
        # Se transcriben para que la embocadura del tubo pueda NOMBRAR una fila
        # distinta de la adoptada (T-7a): campana («Groove end») con cabezal o
        # saliente, metal corrugado saliente, y los dos anillos biselados de la
        # Carta 3. NINGUNA cambia lo que el proyecto calcula hoy: las tres
        # filas que el catalogo usa siguen arriba, sin tocar.
        #
        # LA TABLA A.1 NO TIENE FILA DE «TUBO CON ALEROS», y hay que decirlo
        # porque el encargo la daba por existente: las Cartas 1 a 3 separan el
        # BORDE (a escuadra, campana, bisel) y si el tubo va en cabezal o
        # saliente, no el angulo de las aletas. Los aleros con angulo son
        # filas del CAJON (Cartas 8, 9, 12 y 13). Para el tubo con cabezal Y
        # aleros la fila de control de entrada es la misma del cabezal, y la
        # de ke lo dice con sus palabras: «Headwall or headwall and
        # wingwalls» (Tabla C.2, pag. impresa C.6).
        FilaDeTabla(
            id="HDS5_3ED.TA1#circular_concreto_groove_end_headwall",
            etiqueta_literal="Groove end w/headwall",
            jerarquia=("1", "Circular Concrete"),
            valores={"chart_no": 1, "shape_and_material": "Circular Concrete",
                     "nomograph_scale": 2,
                     "inlet_configuration": "Groove end w/headwall",
                     "equation_form": 1, "K": 0.0018, "M": 2.0,
                     "c": 0.0292, "Y": 0.74, "references": "1, 2"},
            uso=NoUsada(por_que_no=(
                "el catalogo del proyecto adopta el tubo a escuadra a ras del "
                "muro; la campana con cabezal se transcribe como alternativa "
                "que la embocadura puede nombrar (T-7a) y porque es la fila "
                "del ejemplo publicado con que se valida el motor (DG 1.3, "
                "tubo de concreto «groove end»: `casos_patron.CP_HDS5_DG1`)"))),
        FilaDeTabla(
            id="HDS5_3ED.TA1#circular_concreto_groove_end_projecting",
            etiqueta_literal="Groove end projecting",
            jerarquia=("1", "Circular Concrete"),
            valores={"chart_no": 1, "shape_and_material": "Circular Concrete",
                     "nomograph_scale": 3,
                     "inlet_configuration": "Groove end projecting",
                     "equation_form": 1, "K": 0.0045, "M": 2.0,
                     "c": 0.0317, "Y": 0.69, "references": "1, 2"},
            uso=NoUsada(por_que_no=(
                "este proyecto no proyecta tubo saliente del relleno; "
                "alternativa transcrita, no adoptada"))),
        FilaDeTabla(
            id="HDS5_3ED.TA1#circular_cmp_projecting",
            etiqueta_literal="Projecting",
            jerarquia=("2", "Circular CM"),
            valores={"chart_no": 2, "shape_and_material": "Circular CM",
                     "nomograph_scale": 3, "inlet_configuration": "Projecting",
                     "equation_form": 1, "K": 0.0340, "M": 1.50,
                     "c": 0.0553, "Y": 0.54, "references": "1, 2"},
            uso=NoUsada(por_que_no=(
                "este proyecto no proyecta tubo saliente del relleno; "
                "alternativa transcrita, no adoptada"))),
        FilaDeTabla(
            id="HDS5_3ED.TA1#circular_anillo_biselado_45",
            etiqueta_literal="Beveled ring, 45° bevels",
            jerarquia=("3", "Circular"),
            valores={"chart_no": 3, "shape_and_material": "Circular",
                     "nomograph_scale": "A",
                     "inlet_configuration": "Beveled ring, 45° bevels",
                     "equation_form": 1, "K": 0.0018, "M": 2.50,
                     "c": 0.0300, "Y": 0.74, "references": "2"},
            uso=NoUsada(por_que_no=(
                "el catalogo no ofrece anillo biselado; alternativa "
                "transcrita, no adoptada. La forma es «Circular» a secas: la "
                "Carta 3 no distingue concreto de metal corrugado"))),
        FilaDeTabla(
            id="HDS5_3ED.TA1#circular_anillo_biselado_337",
            # EL ASTERISCO ES DE LA PAGINA, y la pagina no imprime la nota a
            # la que llama: se transcribe como esta y no se le inventa una.
            etiqueta_literal="Beveled ring, 33.7° bevels*",
            jerarquia=("3", "Circular"),
            valores={"chart_no": 3, "shape_and_material": "Circular",
                     "nomograph_scale": "B",
                     "inlet_configuration": "Beveled ring, 33.7° bevels*",
                     "equation_form": 1, "K": 0.0018, "M": 2.50,
                     "c": 0.0243, "Y": 0.83, "references": "2"},
            uso=NoUsada(por_que_no=(
                "el catalogo no ofrece anillo biselado; alternativa "
                "transcrita, no adoptada"))),

        # =================================================================
        # CARTAS 8 A 12 - CAJON RECTANGULAR DE CONCRETO (sesion C2)
        # =================================================================
        # LAS CINCO CARTAS DEL CAJON, con su COLUMNA DE FORMA DE ECUACION,
        # que es lo que las hace utiles: la Carta 8 es Forma 1 y las Cartas
        # 9, 10, 11 y 12 son Forma 2. Sin esa columna, las constantes K y M
        # de una carta de Forma 2 entrarian en la ecuacion de Forma 1 -- que
        # lleva H_c/D y el termino Ks*S, y la Forma 2 NO lleva ninguno de los
        # dos --, y el HW saldria MAYOR que el real (+91 % medido en I3 sobre
        # el marco de la linea base: el H_c/D espurio domina por dos ordenes
        # al Ks*S que resta) sin que ninguna guardia de signo lo detecte.
        # Este comentario decia «menor que el real» hasta D9, la direccion
        # que la auditoria de I3 refuto en `DIS-HR-FORMAS-HDS5` y en
        # `F4.FORMA_HDS5`; la auditoria de D9 encontro otras dos copias, en
        # los docstrings de `M4._hw_sobre_D_no_sumergido` y de
        # `modelos.ConstantesHDS5`, corregidas en la misma sesion. La
        # direccion MENOR es cierta solo para OTRA mutacion: sumar Ks*S a la
        # (A.2), que es la de 30 mm de `CP5D_FORMA2_KS_ESPUREO`.
        #
        # EL 0.667 SE REPITE EN LAS DOCE FILAS DE FORMA 2 y no es un error de
        # transcripcion: la Forma 2 ajusta M a 2/3 en todas ellas. El 1.0 y
        # el 0.75 de la Carta 8, que si varian, son de Forma 1.
        #
        # LA CARTA 12 ES OTRO «Shape and Material»: la tabla lo escribe
        # «Rect. Box 3/4" chamf. Conc.», con el chaflan en el nombre de la
        # forma y no en la configuracion de borde. Se transcribe como lo
        # imprime; unificarlo con «Rect. Box Concrete» borraria una
        # distincion de la fuente.
        #
        # TODAS QUEDAN `PendienteDeCondicion` Y NO `Usada`: el borde del
        # cajon lo elige el criterio 'embocadura_cajon', que C5 abre y que
        # hoy NO EXISTE. Es la unica etiqueta honesta -- no es que el
        # proyecto haya decidido no usarlas (`NoUsada`), es que falta el dato
        # que elegiria fila --, y por D4 bloquea.
        FilaDeTabla(
            id="HDS5_3ED.TA1#cajon_concreto_aletas_30_75",
            etiqueta_literal="30° to 75° wingwall flares",
            jerarquia=("8", "Rect. Box Concrete"),
            valores={"chart_no": 8, "shape_and_material": "Rect. Box Concrete",
                     "nomograph_scale": 1,
                     "inlet_configuration": "30° to 75° wingwall flares",
                     "equation_form": 1, "K": 0.026, "M": 1.0,
                     "c": 0.0347, "Y": 0.81, "references": "1, 3"},
            uso=PendienteDeCondicion(condicion_id="COND-EMBOCADURA-CAJON")),
        FilaDeTabla(
            id="HDS5_3ED.TA1#cajon_concreto_aletas_90_15",
            etiqueta_literal="90° and 15° wingwall flares",
            jerarquia=("8", "Rect. Box Concrete"),
            valores={"chart_no": 8, "shape_and_material": "Rect. Box Concrete",
                     "nomograph_scale": 2,
                     "inlet_configuration": "90° and 15° wingwall flares",
                     "equation_form": 1, "K": 0.061, "M": 0.75,
                     "c": 0.04, "Y": 0.8, "references": "1, 3"},
            uso=PendienteDeCondicion(condicion_id="COND-EMBOCADURA-CAJON")),
        FilaDeTabla(
            id="HDS5_3ED.TA1#cajon_concreto_aletas_0",
            etiqueta_literal="0° wingwall flares",
            jerarquia=("8", "Rect. Box Concrete"),
            valores={"chart_no": 8, "shape_and_material": "Rect. Box Concrete",
                     "nomograph_scale": 3,
                     "inlet_configuration": "0° wingwall flares",
                     "equation_form": 1, "K": 0.061, "M": 0.75,
                     "c": 0.0423, "Y": 0.82, "references": "1, 3"},
            uso=PendienteDeCondicion(condicion_id="COND-EMBOCADURA-CAJON")),
        FilaDeTabla(
            id="HDS5_3ED.TA1#cajon_concreto_aleta_45_d043",
            etiqueta_literal="45° wingwall flare d = .043D",
            jerarquia=("9", "Rect. Box Concrete"),
            valores={"chart_no": 9, "shape_and_material": "Rect. Box Concrete",
                     "nomograph_scale": 1,
                     "inlet_configuration": "45° wingwall flare d = .043D",
                     "equation_form": 2, "K": 0.51, "M": 0.667,
                     "c": 0.0309, "Y": 0.8, "references": "3"},
            uso=PendienteDeCondicion(condicion_id="COND-EMBOCADURA-CAJON")),
        FilaDeTabla(
            id="HDS5_3ED.TA1#cajon_concreto_aleta_18_337_d083",
            etiqueta_literal="18° to 33.7° wingwall flare d = .083D",
            jerarquia=("9", "Rect. Box Concrete"),
            valores={"chart_no": 9, "shape_and_material": "Rect. Box Concrete",
                     "nomograph_scale": 2,
                     "inlet_configuration": "18° to 33.7° wingwall flare d = .083D",
                     "equation_form": 2, "K": 0.486, "M": 0.667,
                     "c": 0.0249, "Y": 0.83, "references": "3"},
            uso=PendienteDeCondicion(condicion_id="COND-EMBOCADURA-CAJON")),
        FilaDeTabla(
            id="HDS5_3ED.TA1#cajon_concreto_cabezal_90_chaflan",
            etiqueta_literal="90° headwall w/3/4\" chamfers",
            jerarquia=("10", "Rect. Box Concrete"),
            valores={"chart_no": 10, "shape_and_material": "Rect. Box Concrete",
                     "nomograph_scale": 1,
                     "inlet_configuration": "90° headwall w/3/4\" chamfers",
                     "equation_form": 2, "K": 0.515, "M": 0.667,
                     "c": 0.0375, "Y": 0.79, "references": "3"},
            uso=PendienteDeCondicion(condicion_id="COND-EMBOCADURA-CAJON")),
        FilaDeTabla(
            id="HDS5_3ED.TA1#cajon_concreto_cabezal_90_bisel_45",
            etiqueta_literal="90° headwall w/45° bevels",
            jerarquia=("10", "Rect. Box Concrete"),
            valores={"chart_no": 10, "shape_and_material": "Rect. Box Concrete",
                     "nomograph_scale": 2,
                     "inlet_configuration": "90° headwall w/45° bevels",
                     "equation_form": 2, "K": 0.495, "M": 0.667,
                     "c": 0.0314, "Y": 0.82, "references": "3"},
            uso=PendienteDeCondicion(condicion_id="COND-EMBOCADURA-CAJON")),
        FilaDeTabla(
            id="HDS5_3ED.TA1#cajon_concreto_cabezal_90_bisel_337",
            etiqueta_literal="90° headwall w/33.7° bevels",
            jerarquia=("10", "Rect. Box Concrete"),
            valores={"chart_no": 10, "shape_and_material": "Rect. Box Concrete",
                     "nomograph_scale": 3,
                     "inlet_configuration": "90° headwall w/33.7° bevels",
                     "equation_form": 2, "K": 0.486, "M": 0.667,
                     "c": 0.0252, "Y": 0.865, "references": "3"},
            uso=PendienteDeCondicion(condicion_id="COND-EMBOCADURA-CAJON")),
        FilaDeTabla(
            id="HDS5_3ED.TA1#cajon_concreto_chaflan_esviaje_45",
            etiqueta_literal="3/4\" chamfers; 45° skewed headwall",
            jerarquia=("11", "Rect. Box Concrete"),
            valores={"chart_no": 11, "shape_and_material": "Rect. Box Concrete",
                     "nomograph_scale": 1,
                     "inlet_configuration": "3/4\" chamfers; 45° skewed headwall",
                     "equation_form": 2, "K": 0.545, "M": 0.667,
                     "c": 0.04505, "Y": 0.73, "references": "3"},
            uso=PendienteDeCondicion(condicion_id="COND-EMBOCADURA-CAJON")),
        FilaDeTabla(
            id="HDS5_3ED.TA1#cajon_concreto_chaflan_esviaje_30",
            etiqueta_literal="3/4\" chamfers; 30° skewed headwall",
            jerarquia=("11", "Rect. Box Concrete"),
            valores={"chart_no": 11, "shape_and_material": "Rect. Box Concrete",
                     "nomograph_scale": 2,
                     "inlet_configuration": "3/4\" chamfers; 30° skewed headwall",
                     "equation_form": 2, "K": 0.533, "M": 0.667,
                     "c": 0.0425, "Y": 0.705, "references": "3"},
            uso=PendienteDeCondicion(condicion_id="COND-EMBOCADURA-CAJON")),
        FilaDeTabla(
            id="HDS5_3ED.TA1#cajon_concreto_chaflan_esviaje_15",
            etiqueta_literal="3/4\" chamfers; 15° skewed headwall",
            jerarquia=("11", "Rect. Box Concrete"),
            valores={"chart_no": 11, "shape_and_material": "Rect. Box Concrete",
                     "nomograph_scale": 3,
                     "inlet_configuration": "3/4\" chamfers; 15° skewed headwall",
                     "equation_form": 2, "K": 0.522, "M": 0.667,
                     "c": 0.0402, "Y": 0.68, "references": "3"},
            uso=PendienteDeCondicion(condicion_id="COND-EMBOCADURA-CAJON")),
        FilaDeTabla(
            id="HDS5_3ED.TA1#cajon_concreto_bisel_45_esviaje_10_45",
            etiqueta_literal="45° bevels; 10°-45° skewed headw.",
            jerarquia=("11", "Rect. Box Concrete"),
            valores={"chart_no": 11, "shape_and_material": "Rect. Box Concrete",
                     "nomograph_scale": 4,
                     "inlet_configuration": "45° bevels; 10°-45° skewed headw.",
                     "equation_form": 2, "K": 0.498, "M": 0.667,
                     "c": 0.0327, "Y": 0.75, "references": "3"},
            uso=PendienteDeCondicion(condicion_id="COND-EMBOCADURA-CAJON")),
        FilaDeTabla(
            id="HDS5_3ED.TA1#cajon_concreto_chaflan_aletas_45",
            etiqueta_literal="45° non-offset wingwall flares",
            jerarquia=("12", "Rect. Box 3/4\" chamf. Conc."),
            valores={"chart_no": 12, "shape_and_material": "Rect. Box 3/4\" chamf. Conc.",
                     "nomograph_scale": 1,
                     "inlet_configuration": "45° non-offset wingwall flares",
                     "equation_form": 2, "K": 0.497, "M": 0.667,
                     "c": 0.0339, "Y": 0.803, "references": "3"},
            uso=PendienteDeCondicion(condicion_id="COND-EMBOCADURA-CAJON")),
        FilaDeTabla(
            id="HDS5_3ED.TA1#cajon_concreto_chaflan_aletas_184",
            etiqueta_literal="18.4° non-offset wingwall flares",
            jerarquia=("12", "Rect. Box 3/4\" chamf. Conc."),
            valores={"chart_no": 12, "shape_and_material": "Rect. Box 3/4\" chamf. Conc.",
                     "nomograph_scale": 2,
                     "inlet_configuration": "18.4° non-offset wingwall flares",
                     "equation_form": 2, "K": 0.493, "M": 0.667,
                     "c": 0.0361, "Y": 0.806, "references": "3"},
            uso=PendienteDeCondicion(condicion_id="COND-EMBOCADURA-CAJON")),
        FilaDeTabla(
            id="HDS5_3ED.TA1#cajon_concreto_chaflan_aletas_184_esviaje_30",
            etiqueta_literal="18.4° non-offset wingwall flares 30° skewed barrel",
            jerarquia=("12", "Rect. Box 3/4\" chamf. Conc."),
            valores={"chart_no": 12, "shape_and_material": "Rect. Box 3/4\" chamf. Conc.",
                     "nomograph_scale": 3,
                     "inlet_configuration": "18.4° non-offset wingwall flares 30° skewed barrel",
                     "equation_form": 2, "K": 0.495, "M": 0.667,
                     "c": 0.0386, "Y": 0.71, "references": "3"},
            uso=PendienteDeCondicion(condicion_id="COND-EMBOCADURA-CAJON")),
        # --- T-2 --- LA CARTA 13, «Rect. Box Top Bev. Conc.» -----------------
        # Las tres filas de cajon con ALETAS DESPLAZADAS («offset») y bisel
        # superior, que hasta T-2 quedaban censadas como fuera de alcance. Con
        # ellas el cajon tiene transcritas TODAS sus filas de aletas de la
        # Tabla A.1 (Cartas 8, 9, 12 y 13). Son Forma 2, como las Cartas 9 a
        # 12, y otro «Shape and Material» mas: el bisel superior va en el
        # nombre de la forma, igual que el chaflan de la Carta 12.
        FilaDeTabla(
            id="HDS5_3ED.TA1#cajon_concreto_bisel_superior_aletas_45_desplazadas",
            etiqueta_literal="45° wingwall flares - offset",
            jerarquia=("13", "Rect. Box Top Bev. Conc."),
            valores={"chart_no": 13, "shape_and_material": "Rect. Box Top Bev. Conc.",
                     "nomograph_scale": 1,
                     "inlet_configuration": "45° wingwall flares - offset",
                     "equation_form": 2, "K": 0.497, "M": 0.667,
                     "c": 0.0302, "Y": 0.835, "references": "3"},
            uso=PendienteDeCondicion(condicion_id="COND-EMBOCADURA-CAJON")),
        FilaDeTabla(
            id="HDS5_3ED.TA1#cajon_concreto_bisel_superior_aletas_337_desplazadas",
            etiqueta_literal="33.7° wingwall flares - offset",
            jerarquia=("13", "Rect. Box Top Bev. Conc."),
            valores={"chart_no": 13, "shape_and_material": "Rect. Box Top Bev. Conc.",
                     "nomograph_scale": 2,
                     "inlet_configuration": "33.7° wingwall flares - offset",
                     "equation_form": 2, "K": 0.495, "M": 0.667,
                     "c": 0.0252, "Y": 0.881, "references": "3"},
            uso=PendienteDeCondicion(condicion_id="COND-EMBOCADURA-CAJON")),
        FilaDeTabla(
            id="HDS5_3ED.TA1#cajon_concreto_bisel_superior_aletas_184_desplazadas",
            etiqueta_literal="18.4° wingwall flares - offset",
            jerarquia=("13", "Rect. Box Top Bev. Conc."),
            valores={"chart_no": 13, "shape_and_material": "Rect. Box Top Bev. Conc.",
                     "nomograph_scale": 3,
                     "inlet_configuration": "18.4° wingwall flares - offset",
                     "equation_form": 2, "K": 0.493, "M": 0.667,
                     "c": 0.0227, "Y": 0.887, "references": "3"},
            uso=PendienteDeCondicion(condicion_id="COND-EMBOCADURA-CAJON")),
    ),
    notas_al_pie=(
        NotaAlPie(marca="¹²³⁴", texto=Verbatim(
            texto="Bossy 1963", pagina_pdf=197)),
    ),
    alcance=Acotada(
        # REESCRITO EN C2, y no solo porque el alcance se ensancho: LO QUE
        # DECIA ERA FALSO. Afirmaba que la Tabla A.1 trae cartas «eliptica,
        # arco, pipe-arch, long span» y que las de CAJON quedaban fuera. Las
        # dos mitades estaban al reves. Censadas las 36 filas de datos de la
        # tabla, sus `Shape and Material` son SOLO estos: Circular Concrete,
        # Circular CM, Circular, Rect. Box Concrete, Rect. Box 3/4" chamf.
        # Conc., Rect. Box Top Bev. Conc., Ellipital Face (sic, por
        # «Elliptical») y Rectangular Concrete. NO HAY NI UNA FILA de
        # pipe-arch, de arco ni de long span: el pipe-arch y el arco viven en
        # las Tablas A.2 y A.4 del mismo apendice, y el long span no aparece
        # en ninguna. Y de cajon rectangular de concreto hay VEINTITRES.
        #
        # El «Ellipital Face» de la carta 56 tampoco es un barril eliptico:
        # es la CARA de un tapered inlet, como sus vecinas 55 a 59.
        #
        # Origen plausible del error, que conviene conocer porque es de la
        # fuente y no del repositorio: el num. A.3.1 (pag. impresa A.2, PDF
        # 191) remite «From Table A.1, Chart 34, Scale 3», y la carta 34
        # -- Pipe Arch CM -- esta en la Tabla A.2 en esta 3a edicion, no en
        # la A.1. Es una remision no actualizada al reorganizar el apendice,
        # hermana de la errata `DIS-HDS5-APENDICE-G` que esta tabla ya
        # declara. Queda ANOTADA y sin ID propio: abrir una `Discrepancia`
        # nueva no es trabajo de C2.
        # REESCRITO EN T-2 (cadena T, INF-3.2.2). Decia que el proyecto
        # transcribia «las TRES CIRCULARES» y «las quince del cajon», y que
        # quedaban fuera cinco bordes circulares y las tres filas de la Carta
        # 13. T-2 las transcribe: son las embocaduras que una eleccion de
        # cabezal y aleros puede nombrar. Lo que sigue fuera son las diez
        # filas de TAPERED INLET, que no son embocaduras de barril.
        razon=("de las 36 filas de la tabla, este proyecto transcribe las 26 "
               "que describen una EMBOCADURA DE BARRIL: las ocho circulares "
               "de las Cartas 1, 2 y 3 -- de las que el catalogo USA tres: "
               "concreto a escuadra a ras del muro y las dos de metal "
               "corrugado, cabezal e inglete --, y las dieciocho del cajon "
               "rectangular de concreto de las Cartas 8 a 13. Las cinco "
               "circulares y las tres de la Carta 13 que anadio T-2 no "
               "cambian ningun calculo: quedan disponibles para que la "
               "embocadura del cabezal nombre su fila"),
        que_queda_fuera=(
            "las diez filas de TAPERED INLET, que son caras y gargantas de "
            "una entrada abocinada y no embocaduras de barril: las dos de "
            "«Circular» de la Carta 55 (garganta lisa y rugosa), las tres de "
            "«Ellipital Face» de la Carta 56 y las cinco de «Rectangular "
            "Concrete» de las Cartas 57, 58 y 59"),
        donde_leerlo=(
            "HDS-5 3a ed., Tabla A.1, PDF 197. La pagina NO LLEVA FOLIO "
            "IMPRESO, de modo que la «pag. impresa A.8» que el repositorio "
            "declara es una INFERENCIA por secuencia (PDF 196 lleva A.7) y "
            "no una lectura. En I3 el verificador-normativo la confirmo "
            "CORRECTO-INFERIDO por texto con coordenadas Y por render de la "
            "pagina entera, los cuatro bordes: ningun folio en 197; vecinos "
            "leidos A.5@194 a A.7@196 y B.1@203; entre A.7 y B.1 van seis "
            "paginas sin folio (las tres apaisadas de tablas 197-199, la "
            "vertical de las Tablas A.4-A.6 en 200, la en blanco 201 y la "
            "portadilla del Apendice B en 202 -- esta frase decia «cuatro "
            "apaisadas» hasta I3), y ninguna asignacion "
            "alternativa de folios es consistente con los impresos. "
            "`pagina_impresa` se queda en «A.8»: es el valor que la regla "
            "de paginacion de T6 predice, y la nota de `HDS5_3ED.TA.1` es "
            "la que declara que no es una lectura"),),
    erratas=("DIS-HDS5-APENDICE-G",),
    vistas_de_calculo=("HDS5_INLET",),
)


# ===========================================================================
# HDS-5 — Tabla C.2, coeficientes de perdida de entrada (ke)
# ===========================================================================
# ACOTADA a la familia que el catalogo puede alcanzar. Y con una precision que
# la verificacion destapo: EL VALOR 0.5 APARECE SIETE VECES EN LA TABLA, en
# siete filas distintas. Cualquier codigo que diga «ke = 0.5 = tubo de
# concreto con cabezal» tiene que precisar el BORDE: es «Square-edge» bajo
# «Headwall or headwall and wingwalls», no «Socket end of pipe», que da 0.2.
T_HDS5_C2 = _tabla(
    id="HDS5_3ED.TC2",
    cita_id="HDS5_3ED.TC.2",
    titulo_literal="Table C.2.  Entrance Loss Coefficients.",
    texto_previo=Verbatim(
        texto="Outlet Control, Full or Partly Full Entrance Head Loss",
        pagina_pdf=216),
    columnas=(
        ColumnaDeTabla(id="tipo_y_borde",
                       etiqueta_literal=("Type of Structure and Design of "
                                         "Entrance"),
                       unidad="",
                       uso=Usada(por=("criterios_adoptados['ke_entrada']",
                                      "criterios_adoptados['ke_entrada_cajon']"))),
        ColumnaDeTabla(id="ke", etiqueta_literal="Coefficient Ke", unidad="",
                       uso=Usada(por=("M4.control_salida",
                                      "constantes_normativas.KE_HDS5_C2"))),
    ),
    filas=(
        FilaDeTabla(
            id="HDS5_3ED.TC2#concreto_socket_projecting",
            jerarquia=("Pipe, Concrete",),
            etiqueta_literal="Projecting from fill, socket end (groove-end)",
            valores={"ke": 0.2},
            uso=NoUsada(por_que_no="este proyecto no proyecta tubo saliente del relleno")),
        FilaDeTabla(
            id="HDS5_3ED.TC2#concreto_sq_projecting",
            jerarquia=("Pipe, Concrete",),
            etiqueta_literal="Projecting from fill, sq. cut end",
            valores={"ke": 0.5},
            uso=NoUsada(por_que_no="idem")),
        FilaDeTabla(
            id="HDS5_3ED.TC2#concreto_headwall_socket",
            jerarquia=("Pipe, Concrete", "Headwall or headwall and wingwalls"),
            etiqueta_literal="Socket end of pipe (groove-end",
            valores={"ke": 0.2},
            uso=NoUsada(por_que_no=(
                "el catalogo no ofrece tubo de campana; se transcribe porque "
                "es la fila HERMANA de la que el proyecto usa y la que "
                "explica que el 0.5 no es «el de concreto con cabezal» sino "
                "el del borde a escuadra"))),
        FilaDeTabla(
            id="HDS5_3ED.TC2#concreto_headwall_square_edge",
            jerarquia=("Pipe, Concrete", "Headwall or headwall and wingwalls"),
            etiqueta_literal="Square-edge",
            valores={"ke": 0.5},
            uso=Usada(por=("criterios_adoptados['ke_entrada']",))),
        FilaDeTabla(
            id="HDS5_3ED.TC2#concreto_rounded",
            jerarquia=("Pipe, Concrete",),
            etiqueta_literal="Rounded (radius = D/12",
            valores={"ke": 0.2},
            uso=NoUsada(por_que_no="el catalogo no ofrece borde redondeado")),
        FilaDeTabla(
            id="HDS5_3ED.TC2#concreto_mitered",
            jerarquia=("Pipe, Concrete",),
            etiqueta_literal="Mitered to conform to fill slope",
            valores={"ke": 0.7},
            uso=NoUsada(por_que_no=(
                "alternativa no adoptada. Se transcribe porque su 0.7 es el "
                "que se confunde con el Ks de +0.7 del control de ENTRADA: "
                "dos coeficientes distintos, con el mismo numero y la misma "
                "condicion (inglete), y sin relacion entre si"))),
        FilaDeTabla(
            id="HDS5_3ED.TC2#concreto_end_section",
            jerarquia=("Pipe, Concrete",),
            etiqueta_literal="*End-Section conforming to fill slope",
            valores={"ke": 0.5},
            llamadas_a_nota=("*",),
            uso=NoUsada(por_que_no="alternativa no adoptada")),
        FilaDeTabla(
            id="HDS5_3ED.TC2#concreto_beveled",
            jerarquia=("Pipe, Concrete",),
            etiqueta_literal="Beveled edges, 33.7⁰ or 45⁰ bevels",
            valores={"ke": 0.2},
            uso=NoUsada(por_que_no="alternativa no adoptada")),
        FilaDeTabla(
            id="HDS5_3ED.TC2#concreto_tapered",
            jerarquia=("Pipe, Concrete",),
            etiqueta_literal="Side- or slope-tapered inlet",
            valores={"ke": 0.2},
            uso=NoUsada(por_que_no="alternativa no adoptada")),
        FilaDeTabla(
            id="HDS5_3ED.TC2#cm_projecting",
            jerarquia=("Pipe. or Pipe-Arch. Corrugated Metal",),
            etiqueta_literal="Projecting from fill (no headwall)",
            valores={"ke": 0.9},
            uso=NoUsada(por_que_no="este proyecto no proyecta tubo saliente")),
        FilaDeTabla(
            id="HDS5_3ED.TC2#cm_headwall_square_edge",
            jerarquia=("Pipe. or Pipe-Arch. Corrugated Metal",),
            etiqueta_literal="Headwall or headwall and wingwalls square-edge",
            valores={"ke": 0.5},
            uso=Usada(por=("criterios_adoptados['ke_entrada']",))),
        FilaDeTabla(
            id="HDS5_3ED.TC2#cm_mitered",
            jerarquia=("Pipe. or Pipe-Arch. Corrugated Metal",),
            etiqueta_literal=("Mitered to conform to fill slope, paved or "
                              "unpaved slope"),
            valores={"ke": 0.7},
            uso=NoUsada(por_que_no="alternativa no adoptada")),
        FilaDeTabla(
            id="HDS5_3ED.TC2#cm_end_section",
            jerarquia=("Pipe. or Pipe-Arch. Corrugated Metal",),
            etiqueta_literal="*End-Section conforming to fill slope",
            valores={"ke": 0.5},
            llamadas_a_nota=("*",),
            uso=NoUsada(por_que_no="alternativa no adoptada")),
        FilaDeTabla(
            id="HDS5_3ED.TC2#cm_beveled",
            jerarquia=("Pipe. or Pipe-Arch. Corrugated Metal",),
            etiqueta_literal="Beveled edges, 33.7⁰ or 45⁰ bevels",
            valores={"ke": 0.2},
            uso=NoUsada(por_que_no="alternativa no adoptada")),
        FilaDeTabla(
            id="HDS5_3ED.TC2#cm_tapered",
            jerarquia=("Pipe. or Pipe-Arch. Corrugated Metal",),
            etiqueta_literal="Side- or slope-tapered inlet",
            valores={"ke": 0.2},
            uso=NoUsada(por_que_no="alternativa no adoptada")),
        # =================================================================
        # BOX, REINFORCED CONCRETE (sesion C2)
        # =================================================================
        # SIETE FILAS CON VALOR, NO ONCE. El `Acotada` de abajo decia «sus
        # once filas de aletas y bordes» y once es el numero de LINEAS del
        # bloque: cuatro de ellas son ROTULOS DE AGRUPACION sin coeficiente.
        # La correccion no es aritmetica, es la misma que sostiene el ke del
        # tubo: en esta tabla el valor lo fija la fila MAS su rotulo, y
        # llamar «fila» a un encabezado destruye justo esa distincion.
        #
        # Y AQUI SE VE POR QUE IMPORTA: TRES de las siete filas se rotulan
        # IDENTICAMENTE «Square-edged at crown», con ke 0.4, 0.5 y 0.7. Sin
        # su rotulo de agrupacion son indistinguibles, y la diferencia entre
        # la primera y la ultima es de casi el doble.
        #
        # EL GRADO SE ESCRIBE CON CERO VOLADO (U+2070) Y NO CON EL SIGNO DE
        # GRADO. Lo que la pagina IMPRIME aqui es un cero volado -- span
        # aparte, 6.96 pt contra 11.04 del cuerpo, linea base elevada --, y la
        # capa de texto lo entrega como un «0» ASCII: el volcado dice «300 to
        # 750». Escribirlo con U+2070 es lo que hace que NFKD lo descomponga a
        # «0» y la busqueda case; con «°» no casaria. La pag. 197 de la Tabla
        # A.1 SI trae el signo de grado de verdad (28 apariciones de U+00B0,
        # cero en esta pagina), de modo que cada transcripcion lleva el de SU
        # pagina. No es una convencion nueva: las dos filas «Beveled edges,
        # 33.7⁰ or 45⁰ bevels» de esta misma tabla ya lo usaban.
        #
        # OJO AL SINGULAR DEL TERCER ROTULO: «Wingwall at 10 a 25», sin ese,
        # frente a «Wingwalls» en los otros tres. Esta asi impreso.
        FilaDeTabla(
            id="HDS5_3ED.TC2#cajon_sin_aletas_escuadra_3",
            jerarquia=("Box, Reinforced Concrete", "Headwall parallel to embankment (no wingwalls)"),
            etiqueta_literal="Square-edged on 3 edges",
            valores={"ke": 0.5},
            # LA FILA QUE COINCIDE EN VALOR CON LA DEL TUBO QUE EL PROYECTO
            # USA HOY, y por eso la mas peligrosa de la tabla: 'ke_entrada'
            # vale 0.5 tomado del bloque «Pipe, Concrete», y con un cajon el
            # numero seguiria saliendo igual mientras la CITA seria falsa.
            # Coinciden por casualidad; son coeficientes distintos.
            uso=PendienteDeCondicion(condicion_id="COND-EMBOCADURA-CAJON-KE")),
        FilaDeTabla(
            id="HDS5_3ED.TC2#cajon_sin_aletas_redondeado_3",
            jerarquia=("Box, Reinforced Concrete", "Headwall parallel to embankment (no wingwalls)"),
            etiqueta_literal=("Rounded on 3 edges to radius of D/12 or B/12 "
                              "or beveled edges on 3 sides"),
            valores={"ke": 0.2},
            uso=PendienteDeCondicion(condicion_id="COND-EMBOCADURA-CAJON-KE")),
        FilaDeTabla(
            id="HDS5_3ED.TC2#cajon_aletas_30_75_escuadra",
            jerarquia=("Box, Reinforced Concrete", "Wingwalls at 30⁰ to 75⁰ to barrel"),
            etiqueta_literal="Square-edged at crown",
            valores={"ke": 0.4},
            uso=PendienteDeCondicion(condicion_id="COND-EMBOCADURA-CAJON-KE")),
        FilaDeTabla(
            id="HDS5_3ED.TC2#cajon_aletas_30_75_redondeado",
            jerarquia=("Box, Reinforced Concrete", "Wingwalls at 30⁰ to 75⁰ to barrel"),
            etiqueta_literal=("Crown edge rounded to radius of D/12 or "
                              "beveled top edge"),
            valores={"ke": 0.2},
            uso=PendienteDeCondicion(condicion_id="COND-EMBOCADURA-CAJON-KE")),
        FilaDeTabla(
            id="HDS5_3ED.TC2#cajon_aletas_10_25_escuadra",
            jerarquia=("Box, Reinforced Concrete", "Wingwall at 10⁰ to 25⁰ to barrel"),
            etiqueta_literal="Square-edged at crown",
            valores={"ke": 0.5},
            uso=PendienteDeCondicion(condicion_id="COND-EMBOCADURA-CAJON-KE")),
        FilaDeTabla(
            id="HDS5_3ED.TC2#cajon_aletas_paralelas_escuadra",
            jerarquia=("Box, Reinforced Concrete", "Wingwalls parallel (extension of sides)"),
            etiqueta_literal="Square-edged at crown",
            valores={"ke": 0.7},
            uso=PendienteDeCondicion(condicion_id="COND-EMBOCADURA-CAJON-KE")),
        FilaDeTabla(
            id="HDS5_3ED.TC2#cajon_aletas_paralelas_tapered",
            jerarquia=("Box, Reinforced Concrete", "Wingwalls parallel (extension of sides)"),
            etiqueta_literal="Side- or slope-tapered inlet",
            valores={"ke": 0.2},
            uso=PendienteDeCondicion(condicion_id="COND-EMBOCADURA-CAJON-KE")),
    ),
    notas_al_pie=(
        NotaAlPie(marca="*", texto=Verbatim(
            texto=("Note: \"End Sections conforming to fill slope,\" made of "
                   "either metal or concrete, are the sections commonly "
                   "available from manufacturers.  From limited hydraulic "
                   "tests they are equivalent in operation to a headwall in "
                   "both inlet and outlet control."),
            pagina_pdf=216)),
    ),
    alcance=Acotada(
        # REESCRITO EN C2. La razon anterior -- «el catalogo de conductos de
        # la Sec. 3.2 no ofrece seccion cajon» -- era una premisa que la
        # Familia C destruye, y un `Acotada` que describe un alcance que ya no
        # es el suyo es el antipatron de §12. De paso se corrige el conteo:
        # decia «once filas» y son SIETE con coeficiente mas CUATRO rotulos.
        razon=("desde C2 la transcripcion cubre las tres familias que la "
               "tabla imprime: «Pipe, Concrete», «Pipe. or Pipe-Arch. "
               "Corrugated Metal» y «Box, Reinforced Concrete». Lo que queda "
               "fuera ya no es una familia entera sino la eleccion de borde "
               "dentro de cada una, y eso no lo decide el alcance de la "
               "transcripcion sino el criterio que elige la embocadura"),
        que_queda_fuera=("nada del cuerpo de la tabla: las tres familias "
                         "estan transcritas enteras -- nueve filas de tubo de "
                         "concreto, seis de metal corrugado y siete de cajon "
                         "de concreto bajo sus cuatro rotulos de agrupacion, "
                         "22 filas con coeficiente en total --. Fuera queda "
                         "la formula H_e = Ke(V^2/2g) del encabezado, que la "
                         "pagina imprime como imagen y que M4 implementa en "
                         "`perdida_carga`"),
        donde_leerlo="HDS-5 3a ed., Tabla C.2, pag. impresa C.6 (PDF 216)"),
    # ESTA TABLA TIENE HOY DOS CONSUMIDORES, uno por forma de seccion, y esa
    # separacion la hizo C5 (regla vinculante #11). `ke_entrada` vale 0.5
    # tomado del bloque «Pipe, Concrete», fila «Square-edge» bajo el rotulo
    # «Headwall or headwall and wingwalls». Con un cajon ese valor NO
    # CORRESPONDE, y lo que lo hacia peligroso es que el bloque de cajon tiene
    # una fila que coincide en valor -- «Square-edged on 3 edges», tambien
    # 0.5 --: el numero habria salido igual y la cita habria sido falsa.
    # `ke_entrada_cajon` cierra esa puerta y declara la CLAVE DE LA FILA en
    # vez del coeficiente, porque en este bloque el numero no identifica la
    # fila (el 0.2 esta en tres y el 0.5 en dos). La vista de calculo que
    # traduce clave -> coeficiente es `constantes_normativas.KE_HDS5_C2`,
    # DERIVADA de estas filas y no copiada de ellas, y por eso va declarada
    # abajo: `vistas_de_calculo` es el campo que las censa -- `T_HDS5_A1` ya
    # declaraba la suya -- y dejarlo vacio con una vista viva es exactamente
    # el hueco que el campo existe para cerrar.
    vistas_de_calculo=("KE_HDS5_C2",),
)


# ===========================================================================
# AASHTO LRFD 9a ed. — Tabla 12.6.6.3-1, cobertura minima
# ===========================================================================
# LA TABLA QUE EL EXPEDIENTE CREIA QUE ERA OTRA. La justificacion del criterio
# 'condicion_pavimento' la describe como si «separase» tres condiciones de
# pavimento, y no lo hace: sus columnas son «Type», «Condition» y «Minimum
# Cover*», y las condiciones de pavimento son VALORES de la segunda columna
# que solo aparecen en 2 de los 13 tipos. Los otros once llevan un em-dash
# IMPRESO -- no una celda vacia -- y su cobertura no depende del pavimento.
#
# Que el repositorio ya calculaba bien no vuelve inocua la descripcion: quien
# la lea sin abrir el PDF buscara tres columnas que no existen. Por eso la
# transcripcion completa entra aqui, con los trece tipos y las catorce filas,
# y no solo los tres materiales del catalogo.
#
# CUATRO CELDAS NO CONTIENEN UN NUMERO SINO UN REENVIO a otro articulo o a
# otra tabla. Se transcriben como el texto que son: convertirlas en numero
# seria una interpretacion, y es justo lo que este cluster existe para
# impedir. Se marcan con `CeldaSinValor.REMITE_A_OTRA_TABLA`.
#
# LA TABLA ES IMPERIAL DE PUNTA A PUNTA -- ni una columna SI, ni un valor
# entre parentesis -- y ADEMAS DIMENSIONALMENTE MIXTA POR DISEÑO DE LA NORMA:
# el propio Art. 12.6.6.3 define S e ID en PULGADAS y Bc y B'c en PIES, de
# modo que «S/8» sale en pulgadas y «Bc/8» en PIES, y las dos se comparan
# contra el mismo «>= 12.0 in.». No es una errata: es como esta escrita. Las
# formulas del proyecto son adimensionales en el divisor y homogeneas con el
# diametro de entrada, que es lo unico que las salva de esa mezcla.
# NI DOS NI TRES: DEPENDE DEL MATERIAL, y por eso el criterio no puede tener
# una sola forma. Para el CONCRETO la tabla mete «bajo area no pavimentada» y
# «sobre pavimento flexible» en la MISMA celda, de modo que las tres opciones
# de 'condicion_pavimento' son dos filas. Para el HDPE separa «unpaved» de
# «paved» -- sin distinguir flexible de rigido --, y las tres opciones vuelven
# a ser dos, pero AGRUPADAS AL REVES. Para el metal corrugado son una sola.
# Colapsar el criterio a las dos filas del concreto romperia el HDPE, y al
# reves. No es laguna de la fuente: la fuente cubre su dominio entero. Es una
# diferencia de granularidad, y esta escrita aqui porque leerla al reves es
# justo lo que hace falta para calcular de menos.
_TIPO_FUERA = NoUsada(por_que_no=(
    "el catalogo de conductos de la Sec. 3.2 no ofrece esta forma ni este "
    "material. Se transcribe porque sin las trece filas no se ve que la "
    "columna «Condition» esta vacia -- em-dash impreso -- en once de ellas, "
    "que es exactamente lo que el expediente leia al reves"))

_FILAS_COBERTURA = (
    FilaDeTabla(
        id="AASHTO_LRFD_9.T12.6.6.3-1#cmp",
        etiqueta_literal="Corrugated Metal Pipe",
        valores={"condicion": "—", "cobertura": "S/8 ≥ 12.0 in."},
        uso=Usada(por=("criterios_adoptados['cobertura_minima_aashto']",))),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T12.6.6.3-1#spiral_acero",
        jerarquia=("Spiral Rib Metal Pipe",),
        etiqueta_literal="Steel Conduit",
        valores={"condicion": "Steel Conduit", "cobertura": "S/4 ≥ 12.0 in."},
        uso=_TIPO_FUERA),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T12.6.6.3-1#spiral_alum_le48",
        jerarquia=("Spiral Rib Metal Pipe",),
        etiqueta_literal="Aluminum Conduit where S ≤ 48.0 in.",
        valores={"condicion": "Aluminum Conduit where S ≤ 48.0 in.",
                 "cobertura": "S/2 ≥ 12.0 in."},
        uso=_TIPO_FUERA),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T12.6.6.3-1#spiral_alum_gt48",
        jerarquia=("Spiral Rib Metal Pipe",),
        etiqueta_literal="Aluminum Conduit where S > 48.0 in.",
        valores={"condicion": "Aluminum Conduit where S > 48.0 in.",
                 "cobertura": "S/2.75 ≥ 24.0 in."},
        uso=_TIPO_FUERA),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T12.6.6.3-1#structural_plate",
        etiqueta_literal="Structural Plate Pipe Structures",
        valores={"condicion": "—", "cobertura": "S/8 ≥ 12.0 in."},
        uso=_TIPO_FUERA),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T12.6.6.3-1#long_span",
        etiqueta_literal="Long-Span Structural Plate Pipe Structures",
        valores={"condicion": "—",
                 "cobertura": CeldaSinValor.REMITE_A_OTRA_TABLA},
        uso=_TIPO_FUERA),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T12.6.6.3-1#box",
        etiqueta_literal="Structural Plate Box Structures",
        valores={"condicion": "—",
                 "cobertura": CeldaSinValor.REMITE_A_OTRA_TABLA},
        uso=_TIPO_FUERA),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T12.6.6.3-1#deep_corrugated",
        etiqueta_literal="Deep Corrugated Structural Plate Structures",
        valores={"condicion": "—",
                 "cobertura": CeldaSinValor.REMITE_A_OTRA_TABLA},
        uso=_TIPO_FUERA),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T12.6.6.3-1#fiberglass",
        etiqueta_literal="Fiberglass Pipe",
        valores={"condicion": "—", "cobertura": "12.0 in."},
        uso=_TIPO_FUERA),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T12.6.6.3-1#termo_no_pavimentado",
        jerarquia=("Thermoplastic Pipe",),
        etiqueta_literal="Under unpaved areas",
        valores={"condicion": "Under unpaved areas",
                 "cobertura": "ID/8 ≥ 12.0 in."},
        uso=Usada(por=("criterios_adoptados['cobertura_minima_aashto']",))),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T12.6.6.3-1#termo_pavimentado",
        jerarquia=("Thermoplastic Pipe",),
        etiqueta_literal="Under paved roads",
        valores={"condicion": "Under paved roads",
                 "cobertura": "ID/2 ≥ 24.0 in."},
        uso=Usada(por=("criterios_adoptados['cobertura_minima_aashto']",))),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T12.6.6.3-1#steel_reinforced_termo",
        etiqueta_literal="Steel-Reinforced Thermoplastic Culverts",
        valores={"condicion": "—", "cobertura": "S/5 ≥ 12.0 in."},
        uso=_TIPO_FUERA),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T12.6.6.3-1#rcp_no_rigido",
        jerarquia=("Reinforced Concrete Pipe",),
        etiqueta_literal=("Under unpaved areas or top of flexible pavement"),
        valores={"condicion": ("Under unpaved areas or top of flexible "
                               "pavement"),
                 "cobertura": ("Bc/8 or B'c/8, whichever is greater, "
                               "≥ 12.0 in.")},
        uso=Usada(por=("criterios_adoptados['cobertura_minima_aashto']",))),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T12.6.6.3-1#rcp_rigido",
        jerarquia=("Reinforced Concrete Pipe",),
        etiqueta_literal="Under bottom of rigid pavement",
        valores={"condicion": "Under bottom of rigid pavement",
                 "cobertura": "9.0 in."},
        uso=Usada(por=("criterios_adoptados['cobertura_minima_aashto']",))),
)

T_COBERTURA_MINIMA = _tabla(
    id="AASHTO_LRFD_9.T12.6.6.3-1",
    cita_id="AASHTO_LRFD_9.T12.6.6.3-1",
    titulo_literal="Table 12.6.6.3-1—Minimum Cover",
    texto_previo=Verbatim(
        texto=("The minimum cover, including a well-compacted granular "
               "subbase and base course, shall not be less than that "
               "specified in Table 12.6.6.3-1"),
        pagina_pdf=1659),
    columnas=(
        ColumnaDeTabla(id="tipo", etiqueta_literal="Type", unidad="",
                       uso=Usada(por=(
                           "criterios_adoptados['cobertura_minima_aashto']",))),
        # LA COLUMNA QUE EL EXPEDIENTE CREIA QUE ERAN TRES COLUMNAS.
        ColumnaDeTabla(id="condicion", etiqueta_literal="Condition", unidad="",
                       uso=Usada(por=("criterios_adoptados["
                                      "'condicion_pavimento']",))),
        ColumnaDeTabla(id="cobertura", etiqueta_literal="Minimum Cover*",
                       unidad="in / ft (ver la nota de unidades mixtas)",
                       uso=Usada(por=(
                           "criterios_adoptados['cobertura_minima_aashto']",))),
    ),
    filas=_FILAS_COBERTURA,
    notas_al_pie=(
        NotaAlPie(marca="*", texto=Verbatim(
            texto=("Minimum cover taken from top of rigid pavement or bottom "
                   "of flexible pavement"),
            pagina_pdf=1660)),
    ),
    # LO QUE ESTA TABLA NO DICE, y hace falta que lo diga el registro porque
    # esta tabla CASI encaja con el marco: tiene fila de concreto y tiene una
    # fila con la palabra «box», y ninguna de las dos sirve. Es lo que
    # autoriza a 'cobertura_minima_cajon' a ser un vacio [A] en vez de un [C]
    # cubierto con esta misma tabla, y es la leccion de NOR-VAC-01 al reves:
    # alli el «vacio verificado» no era un vacio porque la tabla SI lo
    # tabulaba; aqui el vacio si lo es, y por eso se registra con su barrido.
    afirmaciones_negativas=(_c.SIN_CAJON_DE_CONCRETO_T12663,),
    alcance=Integra(),
    vistas_de_calculo=("cobertura_minima_aashto",),
)


# ===========================================================================
# AASHTO LRFD 9a ed. — Tabla 5.10.1-1, recubrimiento minimo
# ===========================================================================
# LA OTRA MITAD DEL CRUCE. La Tabla 2.9.1.5.5.3-1 del Manual de Puentes es
# esta misma tabla traducida, con UNA sola columna -- la de acero no
# protegido, que aqui es la Categoria A --, y `M9._recubrimiento_aashto_
# detallado` las cruza con la regla del mayor de Sec. 0.2. Ese cruce se hacia
# con `situacion in RECUBRIMIENTO_MP_MM` y SE SALTABA SIN AVISAR en las ocho
# filas de la familia de pilotes; la correspondencia declarada de mas abajo,
# guardada por T19, es lo que lo impide.
#
# LA TABLA IMPRIME PULGADAS Y NADA MAS. La unidad se declara UNA VEZ, en el
# titulo -- «(in.)» --, y las celdas van sin simbolo; el unico numero del
# cuerpo que no es una pulgada es el «2.0 ft» del rotulo de relleno. Los mm
# son CONVERSION DEL PROYECTO (1 in = 25.4 mm exacto), no valor de la fuente,
# y por eso las dos columnas viven juntas en cada fila: sin la pulgada al lado
# no se puede comprobar la conversion, y ahi es donde nacio el «75 mm» que el
# expediente arrastro (3.0 in son 76.2, no 75).
#
# NO TIENE NI UNA LLAMADA: ni asterisco, ni superindice, ni cruz, ni en el
# titulo ni en ninguna celda. Lo que hay bajo la tabla son tres renglones
# corridos que DEFINEN las categorias, sin marca que los ate a nada, y por eso
# entran como notas de marca vacia -- que es lo que la pagina hace.
#
# LOS TRES TEXTOS QUE LA CONDICIONAN, Y SON TRES: la cadena «Table 5.10.1-1»
# aparece en TRES paginas de toda la especificacion -- 5-167, 5-168 y 5-169 --
# y en ninguna mas, de modo que esta lista esta CERRADA, no muestreada. En
# 5-167 la remision con su modificador por W/CM (`texto_previo`); en 5-168 el
# piso de 1.0 in sobre las barras principales y la regla de estribos y
# zunchos, los dos como citas propias (`AASHTO_LRFD_9.5.10.1#PISO` y
# `#ESTRIBOS`). La de estribos NO la consume este proyecto -- dimensiona
# barras PRINCIPALES -- y aun asi se registra: «tabla transcrita completa»
# incluye lo que la condiciona. Y NO entra como `Modificador` porque un
# modificador del registro es multiplicativo y esa regla RESTA 0.5 in con
# piso: inventarle un factor seria una lectura falsa del tipo.
#
# Ademas, y por si alguien lo busca: la Seccion 12 (estructuras enterradas) NO
# remite a esta tabla por ese literal. El recubrimiento de alcantarillas
# prefabricadas entra por la propia familia «Precast Culverts» de la tabla.
#
# QUE DECIDE ENTRE «Noncorrosive» Y «Corrosive», y donde vive: la definicion
# («greater than or equal to 500 ppm of chlorides»…) esta en el COMENTARIO
# C5.10.1, columna derecha de la pag. impresa 5-168, NO en el articulado. Es
# un dato de categoria, no de numero, y se declara porque tratar un comentario
# como exigencia es el mismo genero de defecto que este cluster persigue. No
# afecta a este expediente: sus dos filas usadas estan fuera de la familia de
# pilotes.
# LA CONDICION QUE NADIE HABIA DECLARADO (NOR-AAS-01). La tabla tiene tres
# columnas y el expediente leia una sola: los 3.0 in de «Coastal» son de la
# Categoria A, y con B o C la tabla baja a 2.0 in = 50.8 mm, con lo que la
# regla del mayor de Sec. 0.2 la pasaria a ganar E.060. Cual de las tres
# aplica no lo dice ninguna norma -- lo dice la especificacion del acero de
# este expediente --, y por eso el criterio esta VACIO y bloquea.
_COND_CATEGORIA_REFUERZO = CondicionAplicacion(
    id="COND-CATEGORIA-REFUERZO",
    texto=Verbatim(
        texto=("Category A—Uncoated reinforcing steel meeting AASHTO "
               "M 31M/M 31"),
        pagina_pdf=528),
    cita_id="AASHTO_LRFD_9.T5.10.1-1",
    resuelve=PorCriterio(clave="categoria_refuerzo_aashto"),
)

_NO_USADA_AASHTO = NoUsada(por_que_no=(
    "el emparejamiento 'situacion_recubrimiento_aashto' no lleva ninguna "
    "condicion de E.060 a esta fila. Se transcribe entera porque es lo que "
    "deja ver que hay TRES columnas y que la eleccion de categoria puede "
    "invertir quien gobierna el recubrimiento"))

_FILAS_RECUB_AASHTO = (
    FilaDeTabla(
        id="AASHTO_LRFD_9.T5.10.1-1#agua_salada",
        jerarquia=("Severe to Moderate Exposure",),
        etiqueta_literal="Direct exposure to salt water",
        valores={"cat_a_in": 4.0, "cat_b_in": 2.5, "cat_c_in": 2.5,
                 "cat_a_mm": 101.6, "cat_b_mm": 63.5,
                 "cat_c_mm": 63.5},
        uso=_NO_USADA_AASHTO),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T5.10.1-1#vaciado_contra_suelo",
        jerarquia=("Severe to Moderate Exposure",),
        etiqueta_literal="Cast against earth",
        valores={"cat_a_in": 3.0, "cat_b_in": 2.0, "cat_c_in": 2.0,
                 "cat_a_mm": 76.2, "cat_b_mm": 50.8,
                 "cat_c_mm": 50.8},
        condiciones=(_COND_CATEGORIA_REFUERZO,),
        uso=Usada(por=("M9._recubrimiento_aashto_detallado",))),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T5.10.1-1#costera",
        jerarquia=("Severe to Moderate Exposure",),
        etiqueta_literal="Coastal",
        valores={"cat_a_in": 3.0, "cat_b_in": 2.0, "cat_c_in": 2.0,
                 "cat_a_mm": 76.2, "cat_b_mm": 50.8,
                 "cat_c_mm": 50.8},
        condiciones=(_COND_CATEGORIA_REFUERZO,),
        uso=Usada(por=("M9._recubrimiento_aashto_detallado",))),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T5.10.1-1#sales_anticongelantes",
        jerarquia=("Severe to Moderate Exposure",),
        etiqueta_literal="Exposure to deicing salts",
        valores={"cat_a_in": 2.5, "cat_b_in": 2.0, "cat_c_in": 1.5,
                 "cat_a_mm": 63.5, "cat_b_mm": 50.8,
                 "cat_c_mm": 38.1},
        uso=_NO_USADA_AASHTO),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T5.10.1-1#tableros_neumaticos_clavos",
        jerarquia=("Severe to Moderate Exposure",),
        etiqueta_literal="Deck surfaces subject to tire stud or chain wear",
        valores={"cat_a_in": 2.5, "cat_b_in": 2.5, "cat_c_in": 2.0,
                 "cat_a_mm": 63.5, "cat_b_mm": 63.5,
                 "cat_c_mm": 50.8},
        uso=_NO_USADA_AASHTO),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T5.10.1-1#exterior_no_superior",
        jerarquia=("Severe to Moderate Exposure",),
        etiqueta_literal="Other than noted above",
        valores={"cat_a_in": 2.0, "cat_b_in": 2.0, "cat_c_in": 1.5,
                 "cat_a_mm": 50.8, "cat_b_mm": 50.8,
                 "cat_c_mm": 38.1},
        uso=_NO_USADA_AASHTO),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T5.10.1-1#interior_hasta_n11",
        jerarquia=("Limited Exposure", "Other than noted below"),
        etiqueta_literal="Up to No. 11 bar",
        valores={"cat_a_in": 1.5, "cat_b_in": 1.0, "cat_c_in": 1.0,
                 "cat_a_mm": 38.1, "cat_b_mm": 25.4,
                 "cat_c_mm": 25.4},
        uso=_NO_USADA_AASHTO),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T5.10.1-1#interior_n14_n18",
        jerarquia=("Limited Exposure", "Other than noted below"),
        etiqueta_literal="No. 14 and No. 18 bars",
        valores={"cat_a_in": 2.0, "cat_b_in": 2.0, "cat_c_in": 2.0,
                 "cat_a_mm": 50.8, "cat_b_mm": 50.8,
                 "cat_c_mm": 50.8},
        uso=_NO_USADA_AASHTO),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T5.10.1-1#losa_in_situ_inferior_hasta_n11",
        jerarquia=("Limited Exposure", "Bottom of cast-in-place slabs"),
        etiqueta_literal="Up to No. 11 bar",
        valores={"cat_a_in": 1.0, "cat_b_in": 1.0, "cat_c_in": 1.0,
                 "cat_a_mm": 25.4, "cat_b_mm": 25.4,
                 "cat_c_mm": 25.4},
        uso=_NO_USADA_AASHTO),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T5.10.1-1#losa_in_situ_inferior_n14_n18",
        jerarquia=("Limited Exposure", "Bottom of cast-in-place slabs"),
        etiqueta_literal="No. 14 and No. 18 bars",
        valores={"cat_a_in": 2.0, "cat_b_in": 2.0, "cat_c_in": 2.0,
                 "cat_a_mm": 50.8, "cat_b_mm": 50.8,
                 "cat_c_mm": 50.8},
        uso=_NO_USADA_AASHTO),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T5.10.1-1#paneles_prefabricados_encofrados",
        jerarquia=("Limited Exposure",),
        etiqueta_literal="Precast soffit form panels",
        valores={"cat_a_in": 0.8, "cat_b_in": 0.8, "cat_c_in": 0.8,
                 "cat_a_mm": 20.32, "cat_b_mm": 20.32,
                 "cat_c_mm": 20.32},
        uso=_NO_USADA_AASHTO),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T5.10.1-1#pilote_prefab_armado_no_corrosivo",
        jerarquia=("Piling", "Precast reinforced piles"),
        etiqueta_literal="Noncorrosive environments",
        valores={"cat_a_in": 2.0, "cat_b_in": 1.5, "cat_c_in": 1.0,
                 "cat_a_mm": 50.8, "cat_b_mm": 38.1,
                 "cat_c_mm": 25.4},
        uso=_NO_USADA_AASHTO),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T5.10.1-1#pilote_prefab_armado_corrosivo",
        jerarquia=("Piling", "Precast reinforced piles"),
        etiqueta_literal="Corrosive environments",
        valores={"cat_a_in": 3.0, "cat_b_in": 2.5, "cat_c_in": 2.0,
                 "cat_a_mm": 76.2, "cat_b_mm": 63.5,
                 "cat_c_mm": 50.8},
        uso=_NO_USADA_AASHTO),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T5.10.1-1#pilote_prefab_pretensado",
        jerarquia=("Piling",),
        etiqueta_literal="Precast prestressed piles",
        valores={"cat_a_in": 2.0, "cat_b_in": 1.0, "cat_c_in": 1.0,
                 "cat_a_mm": 50.8, "cat_b_mm": 25.4,
                 "cat_c_mm": 25.4},
        uso=_NO_USADA_AASHTO),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T5.10.1-1#pilote_in_situ_no_corrosivo",
        jerarquia=("Piling", "Cast-in-place piles"),
        etiqueta_literal="Noncorrosive environments",
        valores={"cat_a_in": 2.0, "cat_b_in": 1.5, "cat_c_in": 1.5,
                 "cat_a_mm": 50.8, "cat_b_mm": 38.1,
                 "cat_c_mm": 38.1},
        uso=_NO_USADA_AASHTO),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T5.10.1-1#pilote_in_situ_corrosivo",
        jerarquia=("Piling", "Cast-in-place piles"),
        etiqueta_literal="Corrosive environments",
        valores={"cat_a_in": 3.0, "cat_b_in": 2.5, "cat_c_in": 2.0,
                 "cat_a_mm": 76.2, "cat_b_mm": 63.5,
                 "cat_c_mm": 50.8},
        uso=_NO_USADA_AASHTO),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T5.10.1-1#pilote_in_situ_cascaras",
        jerarquia=("Piling", "Cast-in-place piles"),
        etiqueta_literal="Shells",
        valores={"cat_a_in": 2.0, "cat_b_in": 1.5, "cat_c_in": 1.0,
                 "cat_a_mm": 50.8, "cat_b_mm": 38.1,
                 "cat_c_mm": 25.4},
        uso=_NO_USADA_AASHTO),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T5.10.1-1#pilote_in_situ_tremie_o_lechada",
        jerarquia=("Piling", "Cast-in-place piles"),
        etiqueta_literal="Auger-cast, tremie concrete, or slurry construction",
        valores={"cat_a_in": 3.0, "cat_b_in": 2.5, "cat_c_in": 2.0,
                 "cat_a_mm": 76.2, "cat_b_mm": 63.5,
                 "cat_c_mm": 50.8},
        uso=_NO_USADA_AASHTO),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T5.10.1-1#alcantarilla_cajon_prefab_losa_de_rodadura",
        jerarquia=("Precast Culverts",),
        etiqueta_literal="Top slabs used as a driving surface",
        valores={"cat_a_in": 2.5, "cat_b_in": 2.0, "cat_c_in": 1.5,
                 "cat_a_mm": 63.5, "cat_b_mm": 50.8,
                 "cat_c_mm": 38.1},
        uso=_NO_USADA_AASHTO),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T5.10.1-1#alcantarilla_cajon_prefab_losa_menos_2_pies",
        jerarquia=("Precast Culverts",),
        etiqueta_literal="Top slabs with less than 2.0 ft of fill",
        valores={"cat_a_in": 2.0, "cat_b_in": 1.5, "cat_c_in": 1.0,
                 "cat_a_mm": 50.8, "cat_b_mm": 38.1,
                 "cat_c_mm": 25.4},
        uso=_NO_USADA_AASHTO),
    FilaDeTabla(
        id="AASHTO_LRFD_9.T5.10.1-1#alcantarilla_cajon_prefab_otros_miembros",
        jerarquia=("Precast Culverts",),
        etiqueta_literal="All other members",
        valores={"cat_a_in": 1.0, "cat_b_in": 1.0, "cat_c_in": 1.0,
                 "cat_a_mm": 25.4, "cat_b_mm": 25.4,
                 "cat_c_mm": 25.4},
        uso=_NO_USADA_AASHTO),
)

T_AASHTO_RECUBRIMIENTO = _tabla(
    id="AASHTO_LRFD_9.T5.10.1-1",
    cita_id="AASHTO_LRFD_9.T5.10.1-1",
    titulo_literal=("Table 5.10.1-1—Minimum Cover for Main Reinforcing Steel "
                    "(in.)"),
    encabezados_superiores=("Reinforcing Material Category",),
    texto_previo=Verbatim(
        texto=("Cover for prestressing and reinforcing steel shall not be "
               "less than that specified in Table 5.10.1-1 and modified for "
               "W/CM ratio."),
        pagina_pdf=526),
    columnas=(
        ColumnaDeTabla(id="situacion", etiqueta_literal="Situation", unidad="",
                       uso=Usada(por=(
                           "M9._recubrimiento_aashto_detallado",))),
        ColumnaDeTabla(id="cat_a_in", etiqueta_literal="A", unidad="in",
                       uso=NoUsada(por_que_no=(
                           "el calculo opera en SI y consume la columna en "
                           "mm; la pulgada es la unidad IMPRESA y sin ella la "
                           "conversion no se puede comprobar"))),
        ColumnaDeTabla(id="cat_b_in", etiqueta_literal="B", unidad="in",
                       uso=NoUsada(por_que_no="idem cat_a_in")),
        ColumnaDeTabla(id="cat_c_in", etiqueta_literal="C", unidad="in",
                       uso=NoUsada(por_que_no="idem cat_a_in")),
        # LAS TRES COLUMNAS EN mm NO ESTAN IMPRESAS: son la conversion del
        # proyecto, declarada como tal. Van en la tabla y no en el consumidor
        # para que la conversion ocurra UNA vez y se pueda auditar contra la
        # pulgada de al lado.
        ColumnaDeTabla(id="cat_a_mm",
                       etiqueta_literal="A (conversion del proyecto)",
                       unidad="mm",
                       uso=PendienteDeCondicion(
                           condicion_id="COND-CATEGORIA-REFUERZO")),
        ColumnaDeTabla(id="cat_b_mm",
                       etiqueta_literal="B (conversion del proyecto)",
                       unidad="mm",
                       uso=PendienteDeCondicion(
                           condicion_id="COND-CATEGORIA-REFUERZO")),
        ColumnaDeTabla(id="cat_c_mm",
                       etiqueta_literal="C (conversion del proyecto)",
                       unidad="mm",
                       uso=PendienteDeCondicion(
                           condicion_id="COND-CATEGORIA-REFUERZO")),
    ),
    filas=_FILAS_RECUB_AASHTO,
    notas_al_pie=(
        NotaAlPie(marca="", texto=Verbatim(
            texto=("Category A—Uncoated reinforcing steel meeting AASHTO "
                   "M 31M/M 31"),
            pagina_pdf=528)),
        NotaAlPie(marca="", texto=Verbatim(
            texto=("Category B—Epoxy coated or galvanized meeting ASTM "
                   "A775/A775M"),
            pagina_pdf=528)),
        NotaAlPie(marca="", texto=Verbatim(
            texto="Category C—Materials meeting AASHTO M 334M/M 334",
            pagina_pdf=528)),
    ),
    modificadores=(),
    alcance=Integra(),
    vistas_de_calculo=("tabla_recubrimiento_aashto_mm",),
)


# ===========================================================================
# AASHTO M 294-11, TRADUCCION NO OFICIAL, num. 7.2.2 -- espesor minimo de
# pared por diametro nominal (N2). Es la «tabla de dimensiones» de la norma
# de producto del HDPE, y lo que sostiene para el proyecto no es la columna
# de espesores sino la de DIAMETROS: los doce tamaños nominales, de 300 a
# 1500 mm, que son la serie que el num. 7.2.1 escribe en prosa y el 1.1.1
# como ambito. Las tres cosas dicen lo mismo y las tres se transcriben; el
# caso patron CP11 cruza esta columna con la cita del 7.2.1.
#
# COMO SE LEYO. La Fuente ES extraible: las doce filas salen de la capa de
# texto de la PDF 5 y se contrastaron sobre la hoja renderizada (a escala
# 1.5 al transcribir y a 2.0 por el verificador-normativo de N2, celda a
# celda). La pagina imprime DOS columnas con unidad doble en la cabecera
# («Diámetro, mm (in.)» y «Espesor de pared, mm (in.)») y cada celda como
# «300 (12)» y «0,9 (0,035)»; se transcriben como cuatro columnas -- mm e
# in. de cada una --, con la etiqueta literal repetida, igual que la tabla
# 6.2.2.1 de A796 con «ft [m]». La coma decimal es la de la fuente.
#
# LO QUE ESTA TABLA NO ES, porque el nombre de la columna invita al error:
# el «espesor de pared» de 7.2.2 es el MINIMO de la pared interior lisa
# (Tipo S) o de las dos paredes (Tipo D). No es la altura del perfil
# corrugado ni fija el diametro exterior -- la afirmacion negativa
# SIN_DIAMETRO_EXTERIOR_M294_TRAD lo dice con su ambito --, de modo que NO
# cierra 'espesor_pared_conducto' para el HDPE. Y la fuente entera es una
# TRADUCCION NO OFICIAL: lo que la tabla acredita es lo que la traduccion
# imprime; el original sigue ausente.
# ===========================================================================

_NO_USADA_M294_ESPESOR = NoUsada(por_que_no=(
    "ningun modulo consume el espesor minimo de la pared interior del HDPE: "
    "no es el t que separa D interior de D exterior que 'espesor_pared_"
    "conducto' necesita (la altura del perfil corrugado no esta en la "
    "fuente) y el proyecto no verifica hoy el producto contra su norma de "
    "fabricacion. Se transcribe integra porque una tabla podada no deja ver "
    "que se eligio una columna"))

_NO_USADA_M294_DIAMETRO = NoUsada(por_que_no=(
    "M2 recorre la progresion [C] 'diametros_normalizados' (0.90 m + "
    "0.15 m), no esta tabla: la serie de la norma de producto es el DORADO "
    "contra el que el caso patron CP11 (tests/fixtures/casos_patron.py) "
    "contrasta esa progresion para el HDPE, y el extremo que la "
    "sensibilidad de 'D_max_catalogo' declara para el HDPE. Consumida por "
    "un test y por una ficha, no por un modulo de calculo"))

T_M294_TRAD_7_2_2 = _tabla(
    id="AASHTO_M294_TRAD.T7.2.2",
    cita_id="AASHTO_M294_TRAD.7.2.2",
    # La tabulacion no lleva titulo ni numero de tabla impreso: cuelga del
    # parrafo del 7.2.2, que es su `texto_previo`.
    titulo_literal="Espesor de pared",
    texto_previo=Verbatim(
        texto=("La pared interior de la tubería Tipo S y las paredes "
               "interior y exterior de la tubería Tipo D, deberán tener lo "
               "siguientes espesores mínimos cuando se midan de acuerdo con "
               "la Sección 9.6.4."),
        pagina_pdf=5),
    columnas=(
        # --- T-4 --- Idem: el extremo de esta columna es el tope de la serie
        # del HDPE en 'D_max_norma_producto' [C].
        ColumnaDeTabla(id="dn_mm", etiqueta_literal="Diámetro, mm (in.)",
                       unidad="mm", uso=Usada(por=(
                           "M2.tope_de_diametro",
                           # --- VE-2 (g) --- la serie designada [N] del HDPE
                           "constantes_normativas.DIAMETROS_DESIGNADOS_MM"))),
        # --- T-5 --- la pulgada designada es la LLAVE con que la vista
        # PE_M294_PERFIL_MINIMO une esta serie con la Table A12-11 de AASHTO
        # LRFD, que tabula por tamaño nominal en pulgadas. No es una
        # conversion: es el nombre del tamaño en las dos fuentes.
        ColumnaDeTabla(id="dn_in", etiqueta_literal="Diámetro, mm (in.)",
                       unidad="in",
                       uso=Usada(por=(
                           "constantes_normativas.PE_M294_PERFIL_MINIMO",))),
        ColumnaDeTabla(id="t_mm", etiqueta_literal="Espesor de pared, mm (in.)",
                       unidad="mm", uso=_NO_USADA_M294_ESPESOR),
        ColumnaDeTabla(id="t_in", etiqueta_literal="Espesor de pared, mm (in.)",
                       unidad="in", uso=_NO_USADA_M294_ESPESOR),
    ),
    filas=tuple(
        FilaDeTabla(
            id=f"AASHTO_M294_TRAD.T7.2.2#d{dn_mm}",
            etiqueta_literal=f"{dn_mm} ({dn_in})",   # la pagina imprime «300 (12)»
            valores={"dn_mm": dn_mm, "dn_in": dn_in, "t_mm": t_mm, "t_in": t_in},
            uso=_NO_USADA_M294_DIAMETRO)
        # (mm, in, espesor mm, espesor in) leidos de la pag. PDF 5. La coma
        # decimal impresa («0,9», «0,035») es el punto del codigo.
        for dn_mm, dn_in, t_mm, t_in in (
            (300, 12, 0.9, 0.035),
            (375, 15, 1.0, 0.04),
            (450, 18, 1.3, 0.05),
            (525, 21, 1.5, 0.06),
            (600, 24, 1.5, 0.06),
            (675, 27, 1.5, 0.06),
            (750, 30, 1.5, 0.06),
            (900, 36, 1.7, 0.07),
            (1050, 42, 1.8, 0.07),
            (1200, 48, 1.8, 0.07),
            (1350, 54, 2.0, 0.08),
            (1500, 60, 2.0, 0.08),
        )
    ),
    # INTEGRA: doce filas, ni una mas. La tabulacion cierra con un filete
    # tras «1500 (60)» y el 7.2.3 sigue debajo; no hay fila «y superiores».
    alcance=Integra(),
    afirmaciones_negativas=(_c.SIN_CLASE_POR_ALTURA_M294_TRAD,
                            _c.SIN_DIAMETRO_EXTERIOR_M294_TRAD),
    interpretacion=Interpretacion(
        texto=("La columna de diametros es la serie cerrada de tamaños "
               "nominales de la norma de producto del HDPE, y su ultima fila "
               "(1500 mm) es el techo del ambito: por encima no hay producto "
               "M 294. Coincide con el tope de catalogo del HDPE (1.50 m) y "
               "con la progresion 0.90 + 0.15 m del proyecto de 900 a 1500"),
        en_contra=(
            "Es una TRADUCCION NO OFICIAL: acredita lo que la traduccion "
            "imprime, y el original en ingles no se ha leido. Sin firma "
            "posible (sin folio, T6).",
            "Que la serie termine en 1500 mm dice que M 294-11 no cubre "
            "tamaños mayores, no que no existan tuberias de PE mayores bajo "
            "otra especificacion: el tope sigue siendo de catalogo.",
            "Por debajo de 900 mm la serie tiene cinco tamaños (300 a 750) "
            "que el proyecto no recorre por el piso peruano del num. "
            "4.1.1.3.4 a) del Manual, no por esta tabla.",
        )),
)


# ===========================================================================
# La correspondencia entre el piso peruano y la tabla de AASHTO
# ===========================================================================
# ===========================================================================
# ASTM A760/A760M-10 Tabla 1 y AASHTO M 36 Table 6 -- tamaños de tuberia TMC
# (I1, NOR-PRO-04). Las dos son la MISMA tabla de la MISMA norma de doble
# designacion en dos ediciones distintas (las Fuentes lo declaran con
# `convive_con`), y por eso se transcriben LAS DOS y se cruzan con una
# CorrespondenciaDeTablas: donde difieren, la diferencia queda declarada en
# vez de elegida en silencio.
#
# COMO SE LEYERON. Ninguna de las dos fuentes entrega texto utilizable (la
# propiedad esta declarada en cada Fuente), asi que TODO lo de abajo se leyo
# sobre la pagina renderizada: A760 pag. PDF 3 a escala 4.0; M 36 pag. PDF 12
# a escalas 4.0 y 8.0 -- las filas 2550-3600 exigieron la segunda para
# separar sin ambiguedad las tres columnas de costilla --.
#
# QUE SIGNIFICA UNA CELDA "X": la nota (a) de cada tabla lo dice -- marca los
# tamaños de corrugacion ESTANDAR para cada diametro nominal --. La celda
# vacia se transcribe NO_IMPRESO, que es exactamente lo que la pagina hace.
#
# TRES CELDAS IMPRESAS SON ANOMALAS (100->264, 21 in->500, 750->2483) y la
# anomalia es de LA FUENTE, no de esta transcripcion: el detalle, con la
# aritmetica que la delata y el desempate por relectura de digitos en ambos
# PDF, esta declarado en T_A760_T1.interpretacion.en_contra. Vale igual para
# T_M36_T6, que imprime los mismos tres valores.
# ===========================================================================

_NO_USADA_TMC = NoUsada(por_que_no=(
    "ningun modulo de calculo consume hoy la relacion diametro/corrugacion: "
    "es el insumo de la mitad TRANSCRIBIBLE de la verificacion pendiente del "
    "TMC declarada en 'clases_producto_por_relleno' (NOR-PRO-04), y la "
    "consulta el proyectista al especificar el producto. La otra mitad -- el "
    "calibre por altura de cobertura -- dejo de estar bloqueada por una "
    "fuente ausente en N1 (ASTM A796/A796M-13 esta en normas/) y resulto no "
    "ser una tabla: A796 fija el calibre por PROCEDIMIENTO (num. 7 a 11), "
    "con sus Tablas 3 a 17 -- transcritas aqui, una por corrugacion -- como "
    "insumo. Se cierra implementando ese procedimiento, no transcribiendo"))

# Las marcas de cada fila, en el orden (38x6.5, 68x13, 75x25, 125x25,
# 19x19x190, 19x25x292, 19x25x216). Un solo dato por edicion y un
# constructor: escribir 31 filas x 7 celdas dos veces a mano es como se
# cuelan las erratas que estas tablas existen para atrapar. Los datos crudos
# viven DENTRO de cada llamada a `_tabla(...)`, que es donde la guardia de
# `test_sin_literales` reconoce una transcripcion.
_CORRUGACIONES_TMC = ("c38x6_5", "c68x13", "c75x25", "c125x25",
                      "r19x19x190", "r19x25x292", "r19x25x216")


def _celdas_de_marcas(marcas: str) -> dict:
    return {col: ("X" if marca == "X" else CeldaSinValor.NO_IMPRESO)
            for col, marca in zip(_CORRUGACIONES_TMC, marcas)}


T_A760_T1 = _tabla(
    id="ASTM_A760.T1",
    cita_id="ASTM_A760.T1",
    titulo_literal="TABLA 1 Tamaños de tubería",
    # Los cuatro grupos que la pagina imprime SOBRE las columnas. El primero
    # y el ultimo llegan rotos por la traduccion («Nominal / Dentro /
    # Diámetro» por Nominal Inside Diameter) y se transcriben como estan.
    encabezados_superiores=("Nominal Dentro Diámetro",
                            "Tamaños de corrugación UNA",
                            "Tubo acanalado",
                            "Mínimo Fuera de Circunferencia segundo"),
    columnas=(
        ColumnaDeTabla(id="dn_in", etiqueta_literal="en.", unidad="in",
                       uso=NoUsada(por_que_no=(
                           "el calculo opera en SI; la pulgada es la unidad "
                           "IMPRESA y sin ella la conversion no se puede "
                           "comprobar"))),
        ColumnaDeTabla(id="dn_mm", etiqueta_literal="mm", unidad="mm",
                       uso=_NO_USADA_TMC),
        ColumnaDeTabla(id="c38x6_5",
                       etiqueta_literal="1 1/2 por 1/4 en. [38 por 6,5 mm]",
                       unidad="", uso=_NO_USADA_TMC),
        ColumnaDeTabla(id="c68x13",
                       etiqueta_literal="2 2/3 por 1/2 en. [68 por 13 mm]",
                       unidad="", uso=_NO_USADA_TMC),
        ColumnaDeTabla(id="c75x25",
                       etiqueta_literal="3 por 1 pulg. [75 por 25 mm]",
                       unidad="", uso=_NO_USADA_TMC),
        ColumnaDeTabla(id="c125x25",
                       etiqueta_literal="5 por 1 pulg. [125 por 25 mm]",
                       unidad="", uso=_NO_USADA_TMC),
        ColumnaDeTabla(id="r19x19x190",
                       etiqueta_literal=("3/4 por 3/4 por 7 1/2 en. "
                                         "[19 por 19 por 190 mm]"),
                       unidad="", uso=_NO_USADA_TMC),
        ColumnaDeTabla(id="r19x25x292",
                       etiqueta_literal=("3/4 por 1 por 11 1/2 en. "
                                         "[19 por 25 por 292 mm]"),
                       unidad="", uso=_NO_USADA_TMC),
        ColumnaDeTabla(id="r19x25x216",
                       etiqueta_literal=("3/4 por 1 por 8 1/2 en. "
                                         "[19 por 25 por 216 mm]"),
                       unidad="", uso=_NO_USADA_TMC),
        ColumnaDeTabla(id="circ_min_in", etiqueta_literal="en.", unidad="in",
                       uso=NoUsada(por_que_no=(
                           "el calculo opera en SI; la pulgada es la unidad "
                           "IMPRESA y sin ella la conversion no se puede "
                           "comprobar"))),
        ColumnaDeTabla(id="circ_min_mm", etiqueta_literal="mm", unidad="mm",
                       uso=_NO_USADA_TMC),
    ),
    filas=tuple(
        FilaDeTabla(
            id=f"ASTM_A760.T1#d{dn_mm}",
            etiqueta_literal=str(dn_mm),
            valores={"dn_in": dn_in, "dn_mm": dn_mm,
                     **_celdas_de_marcas(marcas),
                     "circ_min_in": circ_in, "circ_min_mm": circ_mm},
            # La UNICA X con llamada de nota de toda la tabla: la costilla
            # 19x19x190 del diametro 375 se imprime «X c» -- tamaño adicional
            # para tuberia Tipo IS, que es de esta edicion --.
            llamadas_a_nota=(("c",) if dn_mm == 375 else ()),
            uso=_NO_USADA_TMC)
        # (dn_in, dn_mm, marcas, circ_in, circ_mm) leidos de la pag. PDF 3.
        for dn_in, dn_mm, marcas, circ_in, circ_mm in (
            (4, 100, "X......", 11.4, 264),
            (6, 150, "X......", 17.7, 441),
            (8, 200, "X......", 24.0, 598),
            (10, 250, "X......", 30.2, 755),
            (12, 300, "XX.....", 36.5, 912),
            (15, 375, "XX..X..", 46.0, 1148),   # la X de costilla, nota c
            (18, 450, "XX..XXX", 55.4, 1383),
            (21, 500, ".X..XXX", 64.8, 1620),
            (24, 600, ".X..XXX", 74.2, 1854),
            (27, 675, ".X..XXX", 83.6, 2091),
            (30, 750, ".X..XXX", 93.1, 2483),
            (33, 825, ".X..XXX", 102.5, 2561),
            (36, 900, ".XXXXXX", 111.9, 2797),
            (42, 1050, ".XXXXXX", 130.8, 3269),
            (48, 1200, ".XXXXXX", 149.6, 3739),
            (54, 1350, ".XXXXXX", 168.4, 4209),
            (60, 1500, ".XXXXXX", 187.0, 4675),
            (66, 1650, ".XXXXXX", 205.7, 5142),
            (72, 1800, ".XXXXXX", 224.3, 5609),
            (78, 1950, ".XXXXXX", 243.0, 6075),
            (84, 2100, ".XXXXXX", 261.7, 6542),
            (90, 2250, "..XXXXX", 280.3, 7008),
            (96, 2400, "..XXXXX", 299.0, 7475),
            (102, 2550, "..XXXXX", 317.6, 7941),
            (108, 2700, "..XXXXX", 336.3, 8408),
            (114, 2850, "..XXX.X", 355.0, 8874),
            (120, 3000, "..XXX.X", 373.6, 9341),
            (126, 3150, "..XX..X", 392.3, 9807),
            (132, 3300, "..XX..X", 410.9, 10274),
            (138, 3450, "..XX..X", 429.6, 10740),
            (144, 3600, "..XX..X", 448.3, 11207),
        )),
    alcance=Integra(),
    notas_al_pie=(
        # Los rotulos «UNA» y «segundo» son los marcadores A y B del original
        # pasados por la traduccion (A -> «una», B -> «segundo»); se
        # transcriben como la pagina los imprime, y la interpretacion de
        # abajo lo deja dicho.
        NotaAlPie(marca="UNA", texto=Verbatim(
            texto=("Una “X” indica tamaños de corrugación estándar "
                   "para cada diámetro nominal de tubería."),
            pagina_pdf=3)),
        NotaAlPie(marca="segundo", texto=Verbatim(
            texto=("Medido en valle de corrugaciones anulares. No aplicable "
                   "a tubería ondulada helicoidalmente."),
            pagina_pdf=3)),
        NotaAlPie(marca="c", texto=Verbatim(
            texto="Tamaño adicional para tubería Tipo IS.",
            pagina_pdf=3)),
    ),
    interpretacion=Interpretacion(
        texto=("Este PDF es la TRADUCCION AL ESPAÑOL de A760/A760M-10 (la "
               "Fuente lo declara). La traduccion degrada rotulos, no "
               "valores: «en.» es in., los marcadores de nota A y B llegan "
               "como «UNA» y «segundo», y dos circunferencias en pulgadas "
               "(187.0 y 243.0) se imprimen con punto decimal donde el resto "
               "usa coma. Los numeros se leyeron uno a uno sobre la imagen y "
               "coinciden celda a celda, en mm, con la Table 6 de AASHTO "
               "M 36, que es la misma norma en edicion anterior."),
        en_contra=(
            "el original en ingles de A760/A760M-10 no esta en normas/, de "
            "modo que el cotejo contra el ingles solo pudo hacerse via "
            "AASHTO M 36, que es otra EDICION: las dos celdas en que "
            "difieren (375 y 825) no se pueden atribuir con certeza a la "
            "edicion o a la traduccion",
            "TRES CELDAS SON ARITMETICAMENTE ANOMALAS DENTRO DE LA PROPIA "
            "TABLA, Y LA ANOMALIA ESTA IMPRESA EN LAS DOS EDICIONES "
            "(hallada por auditoria aritmetica en I1b y desempatada "
            "releyendo los digitos a 26-60x en ambos PDF): la circunferencia "
            "264 de la fila 100 da 23.16 mm por pulgada donde las demas "
            "filas dan 24.9-25.0 (la razon interna pediria 284); el "
            "diametro 500 de la fila de 21 in rompe el paso de 75 mm de la "
            "serie 450-600 (el paso pediria 525, fila que NO existe en "
            "ninguno de los dos ejemplares); y la circunferencia 2483 de la "
            "fila 750 da 26.67 mm por pulgada y rompe la progresion "
            "+237/+392/+78 donde la regular es ~236 (pediria 2326). NO SE "
            "CORRIGEN: los tres valores estan impresos identicos en las dos "
            "ediciones y reescribirlos seria inventar un valor normativo "
            "contra la fuente primaria. Si son erratas de imprenta "
            "arrastradas o la serie real, no es decidible con lo adjunto: "
            "exige el original ingles de A760/A760M-10 u otro ejemplar "
            "independiente, que no estan en normas/",),
        a_favor=(
            "los 31 diametros y las 31 circunferencias en mm coinciden "
            "celda a celda entre las dos ediciones, que es la comprobacion "
            "cruzada mas fuerte disponible sin el original -- y en I1b las "
            "seis celdas en disputa se releyeron digito a digito, con "
            "controles de forma sobre glifos vecinos, en los dos PDF",)),
)

T_M36_T6 = _tabla(
    id="AASHTO_M36.T6",
    cita_id="AASHTO_M36.T6",
    titulo_literal="Table 6—Pipe Sizes",
    # «Corrugation Sizes» lleva impresa, volada, la llamada a la nota a -- es
    # el UNICO sitio de la pagina donde esa nota se llama --; las llamadas b
    # (encabezado 19x19x190) y c (encabezado de circunferencia) tambien son
    # voladas. En el original son superindices, no texto, y por eso no viajan
    # dentro de las etiquetas -- a diferencia de la gemela de A760, donde la
    # traduccion los degrado a palabras («UNA», «segundo») que SI son texto
    # impreso.
    encabezados_superiores=("Corrugation Sizes", "Ribbed Pipe"),
    texto_previo=Verbatim(
        # El numeral 8.1.1 (pag. impresa M 36-10, PDF 11), que es el que hace
        # vinculante a la tabla: el diametro se ELIGE de ella.
        texto=("Pipe Dimensions—The nominal diameter of the pipe shall be "
               "as stated in the order, selected from the size listed in "
               "Table 6. The size of corrugations that are standard for "
               "each size of pipe are also shown in Table 6."),
        pagina_pdf=11),
    columnas=(
        # --- T-4 --- El diametro y las tres corrugaciones de PLANCHA se
        # consumen desde T-4: `constantes_normativas.DIAMETROS_ESTANDAR_TMC`
        # deriva de aqui para que diametros es estandar cada corrugacion, y
        # con eso M2 fija el tope de la serie del TMC para la corrugacion
        # adoptada ('corrugacion_y_espesor_tmc') y declara solo esas filas de
        # espesor. La de 38x6.5 y las tres de costilla siguen sin consumidor.
        ColumnaDeTabla(id="dn_mm",
                       etiqueta_literal="Nominal Inside Diameter, mm",
                       unidad="mm", uso=Usada(por=(
                           "M2.tope_de_diametro",
                           # --- VE-2 (g) --- la serie designada [N] del TMC
                           "constantes_normativas.DIAMETROS_DESIGNADOS_MM"))),
        ColumnaDeTabla(id="c38x6_5", etiqueta_literal="38 by 6.5 mm",
                       unidad="", uso=_NO_USADA_TMC),
        ColumnaDeTabla(id="c68x13", etiqueta_literal="68 by 13 mm",
                       unidad="", uso=Usada(por=("M2.tope_de_diametro",))),
        ColumnaDeTabla(id="c75x25", etiqueta_literal="75 by 25 mm",
                       unidad="", uso=Usada(por=("M2.tope_de_diametro",))),
        ColumnaDeTabla(id="c125x25", etiqueta_literal="125 by 25 mm",
                       unidad="", uso=Usada(por=("M2.tope_de_diametro",))),
        # El encabezado de esta columna lleva la llamada a la nota b.
        ColumnaDeTabla(id="r19x19x190", etiqueta_literal="19 by 19 by 190 mm",
                       unidad="", uso=_NO_USADA_TMC),
        ColumnaDeTabla(id="r19x25x292", etiqueta_literal="19 by 25 by 292 mm",
                       unidad="", uso=_NO_USADA_TMC),
        ColumnaDeTabla(id="r19x25x216", etiqueta_literal="19 by 25 by 216 mm",
                       unidad="", uso=_NO_USADA_TMC),
        # El encabezado lleva la llamada a la nota c.
        ColumnaDeTabla(id="circ_min_mm",
                       etiqueta_literal="Minimum Outside Circumference, mm",
                       unidad="mm", uso=_NO_USADA_TMC),
    ),
    filas=tuple(
        FilaDeTabla(
            id=f"AASHTO_M36.T6#d{dn_mm}",
            etiqueta_literal=str(dn_mm),
            valores={"dn_mm": dn_mm, **_celdas_de_marcas(marcas),
                     "circ_min_mm": circ_mm},
            uso=_NO_USADA_TMC)
        # (dn_mm, marcas, circ_mm) leidos de la pag. PDF 12. Los diametros y
        # las circunferencias COINCIDEN celda a celda con los de A760; las
        # marcas difieren en DOS filas (375 y 825), y eso esta declarado en
        # la correspondencia de abajo, no escondido aqui.
        for dn_mm, marcas, circ_mm in (
            (100, "X......", 264),
            (150, "X......", 441),
            (200, "X......", 598),
            (250, "X......", 755),
            (300, "XX.....", 912),
            (375, "XX.....", 1148),
            (450, "XX..XXX", 1383),
            (500, ".X..XXX", 1620),
            (600, ".X..XXX", 1854),
            (675, ".X..XXX", 2091),
            (750, ".X..XXX", 2483),
            (825, ".X.XXXX", 2561),
            (900, ".XXXXXX", 2797),
            (1050, ".XXXXXX", 3269),
            (1200, ".XXXXXX", 3739),
            (1350, ".XXXXXX", 4209),
            (1500, ".XXXXXX", 4675),
            (1650, ".XXXXXX", 5142),
            (1800, ".XXXXXX", 5609),
            (1950, ".XXXXXX", 6075),
            (2100, ".XXXXXX", 6542),
            (2250, "..XXXXX", 7008),
            (2400, "..XXXXX", 7475),
            (2550, "..XXXXX", 7941),
            (2700, "..XXXXX", 8408),
            (2850, "..XXX.X", 8874),
            (3000, "..XXX.X", 9341),
            (3150, "..XX..X", 9807),
            (3300, "..XX..X", 10274),
            (3450, "..XX..X", 10740),
            (3600, "..XX..X", 11207),
        )),
    alcance=Integra(),
    notas_al_pie=(
        NotaAlPie(marca="a", texto=Verbatim(
            texto=("An “X” indicates standard corrugation sizes "
                   "for each nominal diameter of pipe."),
            pagina_pdf=12)),
        NotaAlPie(marca="b", texto=Verbatim(
            texto="Rib sizes 19 by 19 by 190 mm and 19 by 25 by 292 mm.",
            pagina_pdf=12)),
        NotaAlPie(marca="c", texto=Verbatim(
            texto=("Measured in valley of annular corrugations. Not "
                   "applicable to helically corrugated pipe."),
            pagina_pdf=12)),
    ),
    vistas_de_calculo=("DIAMETROS_ESTANDAR_TMC",),
)

# ===========================================================================
# ASTM A796/A796M-13 -- lo que la practica de diseño estructural del TMC SI
# tabula (N1). TODO por IMAGEN: la Fuente declara `texto_extraible=False`.
#
# QUE SE TRANSCRIBE Y POR QUE ESTO Y NO OTRA COSA. NOR-PRO-04(2) y
# DIS-HR-A807 esperaban de esta fuente «la tabla de calibre por altura de
# cobertura». Leida entera, esa tabla NO EXISTE (afirmacion negativa
# SIN_TABLA_CALIBRE_POR_COBERTURA_A796 en citas.py): el espesor es la SALIDA
# del procedimiento de los num. 7 a 10 y la cobertura minima sale de las ecs.
# (13) a (16) del num. 11.1. Lo que la norma SI tabula, y aqui se transcribe
# ENTERO, es el insumo de ese procedimiento:
#
#   6.2.2.1  presion de carga viva H20 por altura de cobertura  (9 filas)
#   10.2     limite del factor de flexibilidad, zanja            (6 filas)
#   10.3     limite del factor de flexibilidad, terraplen        (8 filas)
#   10.4-6   limite de FF de costilla espiral (con o sin insertos): zanja
#            con envolvente de 18.2.3, zanja sin ella, terraplen (3 x 3 filas)
#   11.1     carga maxima por eje segun clase de carga           (4 filas)
#   Tablas 3, 5, 7, 9, 11, 15 y 17: propiedades seccionales por espesor
#            especificado, UNA POR CADA CORRUGACION de ASTM_A760.T1 (las
#            siete columnas de esa tabla), en unidades SI.
#
# LO QUE NO SE TRANSCRIBE, dicho para que no parezca podado: las gemelas
# imperiales (Tablas 2, 4, 6, 8, 10, 14 y 16) -- el registro opera en SI y
# cada tabla SI es una tabla impresa aparte, integra en si misma --; las
# tabulaciones de ferrocarril y aeropuerto (6.2.2.2, 6.2.2.4, 11.2, 11.3);
# el factor 1.05 de la costilla compuesta (10.7) y los limites de FF de la
# costilla cerrada (10.8) -- la primera version de este bloque dejaba fuera
# tambien 10.4 a 10.6 «por ser de otro producto», y la auditoria adversarial
# de N1 lo refuto: esos tres numerales tabulan EXACTAMENTE los tres perfiles
# de costilla espiral de las Tablas 11, 15 y 17 --; y las Tablas 12-13,
# 18-35 (costilla con insertos, compuestas,
# costilla cerrada, planchas estructurales), que son productos que
# ASTM_A760.T1 no lista para este catalogo.
#
# COMO SE LEYERON: pagina renderizada a escala 2.5 entera y recortes a
# escala 5.0 (8.0 para el subencabezado de remaches de la Table 5, que la
# capa de texto duplicada del ejemplar imprime solapado).
#
# LAS TABULACIONES SIN TITULO (6.2.2.1, 10.2, 10.3, 11.1) toman como
# `titulo_literal` el encabezado del numeral que las contiene, con el
# precedente de E060.7.7.1, y llevan como `texto_previo` la frase que las
# introduce. Sus columnas imprimen el par «ft [m]» / «lbf [N]» / «in. [mm]»
# EN UNA SOLA CELDA; aqui se parten en dos columnas con la MISMA etiqueta
# literal, una por unidad, porque un consumidor futuro necesita el numero y
# la pagina imprime los dos. La particion es del proyecto; los numeros, de
# la pagina.
#
# CELDAS «. . .»: las tablas de propiedades seccionales imprimen tres puntos
# en las combinaciones espesor/remache que no se fabrican. Se transcriben
# como CeldaSinValor.NO_APLICA -- no es un cero ni un dato faltante: la
# fuente dice que esa combinacion no existe --.
# ===========================================================================

_NO_USADA_A796 = NoUsada(por_que_no=(
    "ningun modulo de calculo consume esta tabla o columna. Desde T-5 la "
    "Fase 8 verifica el TMC por AASHTO LRFD 12.7.2 (LRFD), con la carga viva "
    "HL-93 del Manual de Puentes y no la H20, con los limites de flexibilidad "
    "de la Tabla 12.5.6.1-1 y con las propiedades seccionales y la costura de "
    "las Tablas 5, 7 y 9 de esta norma, que son las de las corrugaciones del "
    "catalogo; el procedimiento por tensiones admisibles de ASTM A796 (num. 6 "
    "a 11) se imprime solo como CONTRASTE, con sus propios parametros del num. "
    "4. Lo demas documenta que espesores existen para cada corrugacion y con "
    "que rigidez, para quien especifique el producto"))

T_A796_6_2_2_1 = _tabla(
    id="ASTM_A796.6.2.2.1",
    cita_id="ASTM_A796.6.2.2.1",
    titulo_literal="6.2.2.1 Live Loads Under Highway",
    texto_previo=Verbatim(
        texto=("Live load pressures for H20 highway loadings, including "
               "impact effects, are:"),
        pagina_pdf=3),
    columnas=(
        ColumnaDeTabla(id="h_ft", etiqueta_literal="Height of Cover, ft [m]",
                       unidad="ft", uso=_NO_USADA_A796),
        ColumnaDeTabla(id="h_m", etiqueta_literal="Height of Cover, ft [m]",
                       unidad="m", uso=_NO_USADA_A796),
        ColumnaDeTabla(id="ll_psf", etiqueta_literal="Live Load, lbf/ft² [kPa]",
                       unidad="lbf/ft²", uso=_NO_USADA_A796),
        ColumnaDeTabla(id="ll_kpa", etiqueta_literal="Live Load, lbf/ft² [kPa]",
                       unidad="kPa", uso=_NO_USADA_A796),
    ),
    filas=tuple(
        FilaDeTabla(
            id=f"ASTM_A796.6.2.2.1#h{h_ft}",
            etiqueta_literal=f"{h_ft} [{h_m:.2f}]",   # la pagina imprime «1 [0.30]»
            valores={"h_ft": h_ft, "h_m": h_m, "ll_psf": psf, "ll_kpa": kpa},
            uso=_NO_USADA_A796)
        # (ft, m, lbf/ft2, kPa) leidos de la pag. PDF 3, columna izquierda.
        for h_ft, h_m, psf, kpa in (
            (1, 0.30, 1800, 86.2),
            (2, 0.61, 800, 38.3),
            (3, 0.91, 600, 28.7),
            (4, 1.22, 400, 19.2),
            (5, 1.52, 250, 12.0),
            (6, 1.83, 200, 9.6),
            (7, 2.13, 175, 8.4),
            (8, 2.44, 100, 4.8),
        )
    ) + (
        # La ultima fila es texto: «over 8 [over 2.44]» -> «neglect [–]».
        # «neglect» es la instruccion de la fuente (la carga viva no
        # participa por encima de 2.44 m) y el «[–]» de la columna SI se
        # transcribe como NO_PARTICIPA, que es lo que la marca significa.
        FilaDeTabla(
            id="ASTM_A796.6.2.2.1#over8",
            etiqueta_literal="over 8 [over 2.44]",
            valores={"h_ft": "over 8", "h_m": "over 2.44",
                     "ll_psf": "neglect",
                     "ll_kpa": CeldaSinValor.NO_PARTICIPA},
            uso=_NO_USADA_A796),
    ),
    alcance=Integra(),
    # El num. 6.2.2.3 («Values for intermediate covers shall be
    # interpolated», cita ASTM_A796.6.2.2.3) convierte estas nueve filas en
    # una banda: no hay laguna entre escalones.
    interpretacion=Interpretacion(
        texto=("Los escalones no son tramos: el num. 6.2.2.3 manda "
               "interpolar entre coberturas intermedias, de modo que la "
               "tabla se lee como una banda de interpolacion de 0.30 a "
               "2.44 m y como cero por encima"),
        en_contra=(
            "La instruccion de interpolar esta en OTRO numeral (6.2.2.3) y "
            "no en la tabulacion: quien lea solo la tabla ve escalones.",
            "Por debajo de 0.30 m la tabla no dice nada, y ese caso lo "
            "cubre el piso del num. 11.1 (Hmin nunca menor de 300 mm), no "
            "una fila.",
        )),
)

T_A796_10_2 = _tabla(
    id="ASTM_A796.10.2",
    cita_id="ASTM_A796.10.2",
    titulo_literal="10.2",
    texto_previo=Verbatim(
        texto=("For curve and tangent corrugated pipe installed in a trench "
               "cut in undisturbed soil, the flexibility factor shall not "
               "exceed the following:"),
        pagina_pdf=4),
    columnas=(
        ColumnaDeTabla(id="d_in", etiqueta_literal="Depth of Corrugation, in. [mm]",
                       unidad="in", uso=_NO_USADA_A796),
        ColumnaDeTabla(id="d_mm", etiqueta_literal="Depth of Corrugation, in. [mm]",
                       unidad="mm", uso=_NO_USADA_A796),
        ColumnaDeTabla(id="ff_in_lbf", etiqueta_literal="FF, in./lbf [mm/N]",
                       unidad="in/lbf", uso=_NO_USADA_A796),
        ColumnaDeTabla(id="ff_mm_n", etiqueta_literal="FF, in./lbf [mm/N]",
                       unidad="mm/N", uso=_NO_USADA_A796),
    ),
    filas=tuple(
        FilaDeTabla(
            id=f"ASTM_A796.10.2#d{d_mm}",
            etiqueta_literal=f"{d_in} [{d_mm}]",
            # La profundidad en pulgadas se imprime como FRACCION (¼, ⅜,
            # ½, 5½) y se transcribe como cadena, tal cual.
            valores={"d_in": d_in, "d_mm": d_mm,
                     "ff_in_lbf": ff_in, "ff_mm_n": ff_mm},
            uso=_NO_USADA_A796)
        # leidos de la pag. PDF 4, columna derecha.
        for d_in, d_mm, ff_in, ff_mm in (
            ("¼", 6.5, 0.060, 0.342),
            ("⅜", 10, 0.060, 0.342),
            ("½", 13, 0.060, 0.342),
            ("1", 25, 0.060, 0.342),
            ("2", 51, 0.020, 0.114),
            ("5½", 140, 0.020, 0.114),
        )
    ),
    alcance=Integra(),
)

T_A796_10_3 = _tabla(
    id="ASTM_A796.10.3",
    cita_id="ASTM_A796.10.3",
    titulo_literal="10.3",
    texto_previo=Verbatim(
        texto=("For curve and tangent corrugated pipe installed in an "
               "embankment or fill section and for all multiple lines of "
               "pipe, the flexibility factor shall not exceed the following:"),
        pagina_pdf=4),
    columnas=(
        ColumnaDeTabla(id="d_in", etiqueta_literal="Depth of Corrugation, in. [mm]",
                       unidad="in", uso=_NO_USADA_A796),
        ColumnaDeTabla(id="d_mm", etiqueta_literal="Depth of Corrugation, in. [mm]",
                       unidad="mm", uso=_NO_USADA_A796),
        ColumnaDeTabla(id="ff_in_lbf", etiqueta_literal="FF, in./lbf [mm/N]",
                       unidad="in/lbf", uso=_NO_USADA_A796),
        ColumnaDeTabla(id="ff_mm_n", etiqueta_literal="FF, in./lbf [mm/N]",
                       unidad="mm/N", uso=_NO_USADA_A796),
    ),
    filas=tuple(
        FilaDeTabla(
            id=f"ASTM_A796.10.3#{clave}",
            etiqueta_literal=etiqueta,
            valores={"d_in": d_in, "d_mm": d_mm,
                     "ff_in_lbf": ff_in, "ff_mm_n": ff_mm},
            uso=_NO_USADA_A796)
        # (clave, etiqueta impresa, in, mm, FF in/lbf, FF mm/N), pag. PDF 4.
        # Las corrugaciones de 2 in y 5½ in se parten en DOS filas segun la
        # forma (tubo redondo / arco-tubo, arco, paso inferior), y esa
        # particion es de la fuente.
        for clave, etiqueta, d_in, d_mm, ff_in, ff_mm in (
            ("d6.5", "¼ [6.5]", "¼", 6.5, 0.043, 0.245),
            ("d10", "⅜ [10]", "⅜", 10, 0.043, 0.245),
            ("d13", "½ [13]", "½", 13, 0.043, 0.245),
            ("d25", "1 [25]", "1", 25, 0.033, 0.188),
            ("d51_redondo", "2 (round pipe) [51]",
             "2 (round pipe)", 51, 0.020, 0.114),
            ("d51_arco", "2 (pipe-arch, arch, underpass) [51]",
             "2 (pipe-arch, arch, underpass)", 51, 0.030, 0.171),
            ("d140_redondo", "5½ (round pipe) [140]",
             "5½ (round pipe)", 140, 0.020, 0.114),
            ("d140_arco", "5½ (pipe-arch, arch, underpass) [140]",
             "5½ (pipe-arch, arch, underpass)", 140, 0.030, 0.171),
        )
    ),
    alcance=Integra(),
)

T_A796_10_4 = _tabla(
    id="ASTM_A796.10.4",
    cita_id="ASTM_A796.10.4",
    titulo_literal="10.4",
    texto_previo=Verbatim(
        texto=("For ribbed pipes and ribbed pipes with metallic-coated "
               "inserts, installed in a trench cut in undisturbed soil and "
               "provided with a soil envelope meeting the requirements of "
               "18.2.3 to minimize compactive effort, the flexibility factor "
               "shall not exceed the following:"),
        pagina_pdf=4),
    columnas=(
        ColumnaDeTabla(id="perfil_in", etiqueta_literal="Profile, in. [mm]",
                       unidad="in", uso=_NO_USADA_A796),
        ColumnaDeTabla(id="perfil_mm", etiqueta_literal="Profile, in. [mm]",
                       unidad="mm", uso=_NO_USADA_A796),
        ColumnaDeTabla(id="ff_in_lbf", etiqueta_literal="FF, in./lbf [mm/N]",
                       unidad="in/lbf", uso=_NO_USADA_A796),
        ColumnaDeTabla(id="ff_mm_n", etiqueta_literal="FF, in./lbf [mm/N]",
                       unidad="mm/N", uso=_NO_USADA_A796),
    ),
    filas=tuple(
        FilaDeTabla(
            id=f"ASTM_A796.10.4#{clave}",
            etiqueta_literal=f"{p_in} [{p_mm}]",
            # La celda imperial se imprime como EXPRESION en I («0.367 I» con
            # el exponente 1/3 en superindice) y se transcribe como cadena;
            # la celda SI imprime solo el coeficiente entre corchetes.
            valores={"perfil_in": p_in, "perfil_mm": p_mm,
                     "ff_in_lbf": ff_in, "ff_mm_n": ff_mm},
            uso=_NO_USADA_A796)
        # leidos de la pag. PDF 4, columna derecha. Los tres perfiles son
        # los de las Tablas 11 (190), 17 (216) y 15 (292), en ese orden.
        for clave, p_in, p_mm, ff_in, ff_mm in (
            ("r19x19x190", "¾ by ¾ by 7½", "19 by 19 by 190", "0.367 I¹ᐟ³", 0.0825),
            ("r19x25x216", "¾ by 1 by 8½", "19 by 25 by 216", "0.262 I¹ᐟ³", 0.0589),
            ("r19x25x292", "¾ by 1 by 11½", "19 by 25 by 292", "0.220 I¹ᐟ³", 0.0495),
        )
    ),
    alcance=Integra(),
)

T_A796_10_5 = _tabla(
    id="ASTM_A796.10.5",
    cita_id="ASTM_A796.10.5",
    titulo_literal="10.5",
    texto_previo=Verbatim(
        texto=("For ribbed pipes and ribbed pipes with metallic-coated "
               "inserts, installed in a trench cut in undisturbed soil and "
               "where the soil envelope does not meet the requirements of "
               "18.2.3, the flexibility factor shall not exceed the "
               "following:"),
        pagina_pdf=4),
    columnas=(
        ColumnaDeTabla(id="perfil_in", etiqueta_literal="Profile, in. [mm]",
                       unidad="in", uso=_NO_USADA_A796),
        ColumnaDeTabla(id="perfil_mm", etiqueta_literal="Profile, in. [mm]",
                       unidad="mm", uso=_NO_USADA_A796),
        ColumnaDeTabla(id="ff_in_lbf", etiqueta_literal="FF, in./lbf [mm/N]",
                       unidad="in/lbf", uso=_NO_USADA_A796),
        ColumnaDeTabla(id="ff_mm_n", etiqueta_literal="FF, in./lbf [mm/N]",
                       unidad="mm/N", uso=_NO_USADA_A796),
    ),
    filas=tuple(
        FilaDeTabla(
            id=f"ASTM_A796.10.5#{clave}",
            etiqueta_literal=f"{p_in} [{p_mm}]",
            # La celda imperial se imprime como EXPRESION en I («0.367 I» con
            # el exponente 1/3 en superindice) y se transcribe como cadena;
            # la celda SI imprime solo el coeficiente entre corchetes.
            valores={"perfil_in": p_in, "perfil_mm": p_mm,
                     "ff_in_lbf": ff_in, "ff_mm_n": ff_mm},
            uso=_NO_USADA_A796)
        # leidos de la pag. PDF 4, columna derecha. Los tres perfiles son
        # los de las Tablas 11 (190), 17 (216) y 15 (292), en ese orden.
        for clave, p_in, p_mm, ff_in, ff_mm in (
            ("r19x19x190", "¾ by ¾ by 7½", "19 by 19 by 190", "0.263 I¹ᐟ³", 0.0591),
            ("r19x25x216", "¾ by 1 by 8½", "19 by 25 by 216", "0.163 I¹ᐟ³", 0.0366),
            ("r19x25x292", "¾ by 1 by 11½", "19 by 25 by 292", "0.163 I¹ᐟ³", 0.0366),
        )
    ),
    alcance=Integra(),
)

T_A796_10_6 = _tabla(
    id="ASTM_A796.10.6",
    cita_id="ASTM_A796.10.6",
    titulo_literal="10.6",
    texto_previo=Verbatim(
        texto=("For ribbed pipes and ribbed pipes with metallic-coated "
               "inserts, installed in an embankment or fill section, the "
               "flexibility factor shall not exceed the following:"),
        pagina_pdf=4),
    columnas=(
        ColumnaDeTabla(id="perfil_in", etiqueta_literal="Profile, in. [mm]",
                       unidad="in", uso=_NO_USADA_A796),
        ColumnaDeTabla(id="perfil_mm", etiqueta_literal="Profile, in. [mm]",
                       unidad="mm", uso=_NO_USADA_A796),
        ColumnaDeTabla(id="ff_in_lbf", etiqueta_literal="FF, in./lbf [mm/N]",
                       unidad="in/lbf", uso=_NO_USADA_A796),
        ColumnaDeTabla(id="ff_mm_n", etiqueta_literal="FF, in./lbf [mm/N]",
                       unidad="mm/N", uso=_NO_USADA_A796),
    ),
    filas=tuple(
        FilaDeTabla(
            id=f"ASTM_A796.10.6#{clave}",
            etiqueta_literal=f"{p_in} [{p_mm}]",
            # La celda imperial se imprime como EXPRESION en I («0.367 I» con
            # el exponente 1/3 en superindice) y se transcribe como cadena;
            # la celda SI imprime solo el coeficiente entre corchetes.
            valores={"perfil_in": p_in, "perfil_mm": p_mm,
                     "ff_in_lbf": ff_in, "ff_mm_n": ff_mm},
            uso=_NO_USADA_A796)
        # leidos de la pag. PDF 4, columna derecha. Los tres perfiles son
        # los de las Tablas 11 (190), 17 (216) y 15 (292), en ese orden.
        for clave, p_in, p_mm, ff_in, ff_mm in (
            ("r19x19x190", "¾ by ¾ by 7½", "19 by 19 by 190", "0.217 I¹ᐟ³", 0.0488),
            ("r19x25x216", "¾ by 1 by 8½", "19 by 25 by 216", "0.140 I¹ᐟ³", 0.0315),
            ("r19x25x292", "¾ by 1 by 11½", "19 by 25 by 292", "0.140 I¹ᐟ³", 0.0315),
        )
    ),
    alcance=Integra(),
)

T_A796_11_1 = _tabla(
    id="ASTM_A796.11.1",
    cita_id="ASTM_A796.11.1#DEF",
    titulo_literal="11.1 Minimum Cover Design",
    texto_previo=Verbatim(
        texto=("Maximum axle loads in accordance with AASHTO “Standard "
               "Specification for Highway Bridges” are as follows:"),
        pagina_pdf=5),
    columnas=(
        ColumnaDeTabla(id="clase", etiqueta_literal="Class of Loading",
                       unidad="", uso=_NO_USADA_A796),
        ColumnaDeTabla(id="al_lbf", etiqueta_literal="Maximum Axle Load, lbf [N]",
                       unidad="lbf", uso=_NO_USADA_A796),
        ColumnaDeTabla(id="al_n", etiqueta_literal="Maximum Axle Load, lbf [N]",
                       unidad="N", uso=_NO_USADA_A796),
    ),
    filas=tuple(
        FilaDeTabla(
            id=f"ASTM_A796.11.1#{clave}",
            etiqueta_literal=clase,
            valores={"clase": clase, "al_lbf": lbf, "al_n": n},
            uso=_NO_USADA_A796)
        # leidos de la pag. PDF 5, columna izquierda. La pagina imprime
        # «32 000 [142 300]» con espacio de millar.
        for clave, clase, lbf, n in (
            ("H20", "H20", 32000, 142300),
            ("HS20", "HS 20", 32000, 142300),
            ("H15", "H15", 24000, 106700),
            ("HS15", "HS 15", 24000, 106700),
        )
    ),
    alcance=Integra(),
    interpretacion=Interpretacion(
        texto=("Cuatro clases de carga en cuatro filas: H20 y HS 20 con "
               "32 000 lbf [142 300 N], H15 y HS 15 con 24 000 lbf "
               "[106 700 N]. Es el (AL) de las ecs. (13) a (16)"),
        en_contra=(
            "Los renglones H20 y HS 20 se imprimen SOLAPADOS en el ejemplar, "
            "y no por la capa de texto duplicada: es un defecto de "
            "composicion de la propia pagina -- la fila HS 20 esta compuesta "
            "5.8 pt por debajo de H20 cuando el paso entre las demas filas es "
            "de 11 pt (medido sobre las lineas base de los spans en N1) --, "
            "de modo que a simple vista parecen una fila repetida. Que son "
            "dos filas distintas con el mismo valor se apoya en las cuatro "
            "lineas base distintas de la capa de texto, que lista las "
            "cuatro etiquetas en orden (H20, HS 20, H15, HS 15) cada una "
            "con su carga, y en el patron de H15 / HS 15, que si se "
            "imprimen separados.",
            "La clase de carga que rige en la obra no la elige esta tabla: "
            "AASHTO LRFD (que Sec. 0.2 adopta) usa HL-93 y no H20/HS 20; "
            "cual fila aplica seria un [A] el dia que se implemente el "
            "num. 11.1.",
        )),
    # LO QUE ESTA FUENTE NO TIENE, colgado de la tabla de la cobertura
    # minima porque es donde un lector lo buscaria.
    afirmaciones_negativas=(_c.SIN_TABLA_CALIBRE_POR_COBERTURA_A796,),
)


# ---------------------------------------------------------------------------
# Las siete tablas SI de propiedades seccionales. Un constructor para las
# cuatro de plancha corrugada (Tablas 3, 5, 7 y 9: seis columnas, mas las
# de costura donde la fuente las imprime) y otro para las tres de costilla
# espiral (Tablas 11, 15 y 17: cuatro columnas bajo «Effective Properties»).
# Los datos crudos van DENTRO de cada llamada a `_tabla(...)`, que es donde
# la guardia de `test_sin_literales` reconoce una transcripcion.
# ---------------------------------------------------------------------------

_NOTA_A_ESPESOR_1_02 = (
    "This thickness should only be used for the inner liner of double-wall "
    "type IA pipe, or for temporary pipe. When used for other than temporary "
    "pipe, it should be polymer coated.")

_NOTA_A_EFECTIVAS = "Net effective properties at full yield stress."


# --- T-4 --- EL ESPESOR ESPECIFICADO DEJA DE SER «NO USADO» en las tres
# corrugaciones de plancha que el catalogo recorre (Tablas 5, 7 y 9: 68x13,
# 75x25 y 125x25 mm): `constantes_normativas.TMC_PLANCHA_CORRUGADA` lo deriva
# de aqui y `M2.espesor_pared_de_tmc` lo suma a la profundidad de la
# corrugacion para obtener el diametro exterior. Las demas columnas (A, I, r,
# costura) viajan en la MISMA vista para T-5 y siguen sin consumidor de
# calculo: son el insumo del procedimiento de A796 que la Fase 8 no
# implementa todavia.
_USADA_ESPESOR_TMC = Usada(por=("M2.espesor_pared_de_tmc",))
# --- T-5 --- Lo que la Fase 8 consume de las Tablas 5, 7 y 9 (las tres
# corrugaciones del catalogo): A, I y r de cada plancha, por la vista
# TMC_PLANCHA_CORRUGADA, y las columnas de costura, por la vista
# COSTURA_REMACHADA_TMC_KN_M. La Tabla 3 (38 x 6.5, helicoidal) no es del
# catalogo y sigue sin consumidor.
_USADA_TMC_FASE_8 = Usada(por=("M8.verificar_tmc",))


def _columnas_plancha(unidad_inercia: str,
                      rotulo_angulo: str = "Tangent Angle, Δ,°",
                      uso_espesor=_NO_USADA_A796,
                      uso_seccion=_NO_USADA_A796) -> tuple:
    # `rotulo_angulo`: las Tablas 3 y 9 imprimen «Δ,°» y las 5 y 7 «Δ, °»,
    # con espacio. Lo midio el verificador de N1 y se transcribe cada una
    # como se imprime.
    return (
        ColumnaDeTabla(id="t_mm", etiqueta_literal="Specified Thickness, mm",
                       unidad="mm", uso=uso_espesor),
        ColumnaDeTabla(id="A", etiqueta_literal="Area of Section, A, mm²/mm",
                       unidad="mm²/mm", uso=uso_seccion),
        ColumnaDeTabla(id="TL", etiqueta_literal="Tangent Length, TL, mm",
                       unidad="mm", uso=_NO_USADA_A796),
        ColumnaDeTabla(id="delta", etiqueta_literal=rotulo_angulo,
                       unidad="°", uso=_NO_USADA_A796),
        ColumnaDeTabla(id="I",
                       etiqueta_literal=f"Moment of Inertia, I, {unidad_inercia}",
                       unidad=unidad_inercia, uso=uso_seccion),
        ColumnaDeTabla(id="r", etiqueta_literal="Radius of Gyration, r, mm",
                       unidad="mm", uso=uso_seccion),
    )


def _fila_plancha(tabla: str, t_mm: float, A: float, TL: float, delta: float,
                  I: float, r: float, nota_a: bool = False,
                  **costura) -> FilaDeTabla:
    # --- T-5 --- las filas de las Tablas 5, 7 y 9 las consume la Fase 8;
    # la de 1.02 mm (nota A: forro o tuberia temporal) y las de la Tabla 3
    # (fuera del catalogo) siguen sin consumidor.
    consumida = tabla in _TABLAS_DE_PLANCHA_FASE_8 and not nota_a
    return FilaDeTabla(
        id=f"{tabla}#t{t_mm:.2f}",
        etiqueta_literal=f"{t_mm:.2f}",
        valores={"t_mm": t_mm, "A": A, "TL": TL, "delta": delta, "I": I,
                 "r": r, **costura},
        llamadas_a_nota=(("A",) if nota_a else ()),
        uso=_USADA_TMC_FASE_8 if consumida else _NO_USADA_A796)


_TABLAS_DE_PLANCHA_FASE_8 = ("ASTM_A796.T5", "ASTM_A796.T7", "ASTM_A796.T9")


_NA = CeldaSinValor.NO_APLICA     # la pagina imprime «. . .»

T_A796_T3 = _tabla(
    id="ASTM_A796.T3",
    cita_id="ASTM_A796.T3",
    titulo_literal=("TABLE 3 Sectional Properties of Corrugated Steel Sheets "
                    "for Corrugation: 38 by 6.5 mm (Helical) [SI Units]"),
    columnas=_columnas_plancha("mm⁴/mm"),
    filas=(
        # leidas de la pag. PDF 7 (mitad inferior).
        _fila_plancha("ASTM_A796.T3", 1.02, 0.965, 14.5, 21.44, 4.15, 2.07,
                      nota_a=True),
        _fila_plancha("ASTM_A796.T3", 1.32, 1.287, 14.4, 21.52, 5.62, 2.08),
        _fila_plancha("ASTM_A796.T3", 1.63, 1.611, 14.2, 21.61, 7.19, 2.11),
        _fila_plancha("ASTM_A796.T3", 2.01, 2.011, 14.1, 21.71, 9.28, 2.15),
    ),
    alcance=Integra(),
    notas_al_pie=(
        NotaAlPie(marca="A", texto=Verbatim(texto=_NOTA_A_ESPESOR_1_02,
                                            pagina_pdf=7)),
    ),
)

T_A796_T5 = _tabla(
    id="ASTM_A796.T5",
    cita_id="ASTM_A796.T5",
    titulo_literal=("TABLE 5 Sectional Properties of Corrugated Steel Sheets "
                    "for Corrugation: 68 by 13 mm (Annular or Helical) "
                    "[SI Units]"),
    encabezados_superiores=(
        "Ultimate Longitudinal Seam Strength of Riveted or Spot Welded "
        "Corrugated Steel Pipe in kN per m of Seam",
        "8-mm Rivets", "10-mm Rivets"),
    columnas=_columnas_plancha("mm⁴/mm", "Tangent Angle, Δ, °",
                               uso_espesor=_USADA_ESPESOR_TMC,
                               uso_seccion=_USADA_TMC_FASE_8) + (
        ColumnaDeTabla(id="s8_single", etiqueta_literal="Single",
                       unidad="kN/m", uso=_USADA_TMC_FASE_8),
        ColumnaDeTabla(id="s8_double", etiqueta_literal="Double",
                       unidad="kN/m", uso=_USADA_TMC_FASE_8),
        ColumnaDeTabla(id="s10_single", etiqueta_literal="Single",
                       unidad="kN/m", uso=_USADA_TMC_FASE_8),
        ColumnaDeTabla(id="s10_double", etiqueta_literal="Double",
                       unidad="kN/m", uso=_USADA_TMC_FASE_8),
    ),
    filas=(
        # leidas de la pag. PDF 8 (mitad inferior). Las cuatro columnas de
        # costura son (8 mm simple, 8 mm doble, 10 mm simple, 10 mm doble).
        _fila_plancha("ASTM_A796.T5", 1.02, 0.984, 19.9, 26.56, 18.39, 4.232,
                      nota_a=True, s8_single=_NA, s8_double=_NA,
                      s10_single=_NA, s10_double=_NA),
        _fila_plancha("ASTM_A796.T5", 1.32, 1.310, 19.8, 26.65, 24.58, 4.336,
                      s8_single=_NA, s8_double=_NA,
                      s10_single=_NA, s10_double=_NA),
        _fila_plancha("ASTM_A796.T5", 1.63, 1.640, 19.6, 26.74, 31.00, 4.348,
                      s8_single=244, s8_double=315,
                      s10_single=_NA, s10_double=_NA),
        _fila_plancha("ASTM_A796.T5", 2.01, 2.049, 19.3, 26.86, 39.20, 4.371,
                      s8_single=266, s8_double=435,
                      s10_single=_NA, s10_double=_NA),
        _fila_plancha("ASTM_A796.T5", 2.77, 2.870, 18.8, 27.11, 56.13, 4.422,
                      s8_single=_NA, s8_double=_NA,
                      s10_single=341, s10_double=683),
        _fila_plancha("ASTM_A796.T5", 3.51, 3.691, 18.3, 27.37, 74.28, 4.486,
                      s8_single=_NA, s8_double=_NA,
                      s10_single=357, s10_double=715),
        _fila_plancha("ASTM_A796.T5", 4.27, 4.515, 17.8, 27.65, 93.82, 4.559,
                      s8_single=_NA, s8_double=_NA,
                      s10_single=374, s10_double=748),
    ),
    alcance=Integra(),
    notas_al_pie=(
        NotaAlPie(marca="A", texto=Verbatim(texto=_NOTA_A_ESPESOR_1_02,
                                            pagina_pdf=8)),
    ),
    vistas_de_calculo=("TMC_PLANCHA_CORRUGADA", "COSTURA_REMACHADA_TMC_KN_M"),
)

T_A796_T7 = _tabla(
    id="ASTM_A796.T7",
    cita_id="ASTM_A796.T7",
    titulo_literal=("TABLE 7 Sectional Properties of Corrugated Steel Sheets "
                    "for Corrugation: 75 by 25 mm (Annular or Helical) "
                    "[SI Units]"),
    encabezados_superiores=(
        "Ultimate Longitudinal Seam Strength of Riveted or Spot Welded "
        "Corrugated Steel Pipe in kN per m of Seam",
        "10-mm Rivets", "11-mm Rivets"),
    # «I, mm⁴/m»: ERRATA DE LA FUENTE, transcrita como se imprime (ver la
    # Interpretacion y la nota de la cita ASTM_A796.T7).
    columnas=_columnas_plancha("mm⁴/m", "Tangent Angle, Δ, °",
                               uso_espesor=_USADA_ESPESOR_TMC,
                               uso_seccion=_USADA_TMC_FASE_8) + (
        ColumnaDeTabla(id="s10_double", etiqueta_literal="Double",
                       unidad="kN/m", uso=_USADA_TMC_FASE_8),
        ColumnaDeTabla(id="s11_double", etiqueta_literal="Double",
                       unidad="kN/m", uso=_USADA_TMC_FASE_8),
    ),
    filas=(
        # leidas de la pag. PDF 9 (mitad central). Sin fila de 1.02 mm y sin
        # nota A: esta corrugacion no se fabrica en ese espesor.
        _fila_plancha("ASTM_A796.T7", 1.32, 1.505, 24.2, 44.39, 112.94, 8.661,
                      s10_double=_NA, s11_double=_NA),
        _fila_plancha("ASTM_A796.T7", 1.63, 1.884, 23.8, 44.60, 141.88, 8.679,
                      s10_double=419, s11_double=_NA),
        _fila_plancha("ASTM_A796.T7", 2.01, 2.356, 23.4, 44.87, 178.34, 8.705,
                      s10_double=521, s11_double=_NA),
        _fila_plancha("ASTM_A796.T7", 2.77, 3.302, 22.6, 45.42, 253.31, 8.758,
                      s10_double=_NA, s11_double=773),
        _fila_plancha("ASTM_A796.T7", 3.51, 4.250, 21.7, 46.02, 330.61, 8.819,
                      s10_double=_NA, s11_double=929),
        _fila_plancha("ASTM_A796.T7", 4.27, 5.203, 20.8, 46.65, 411.04, 8.887,
                      s10_double=_NA, s11_double=1032),
    ),
    alcance=Integra(),
    interpretacion=Interpretacion(
        texto=("El momento de inercia de esta tabla se lee en mm⁴/mm, como en "
               "las otras seis, aunque el encabezado imprima «mm⁴/m»"),
        en_contra=(
            "La pagina imprime «I, mm⁴/m», y esta transcripcion respeta el "
            "rotulo en la etiqueta de la columna: la lectura en mm⁴/mm es "
            "del proyecto, apoyada en que los valores (112.94 a 411.04) son "
            "del mismo orden que los de la Table 9 (145.03 a 411.18), de "
            "profundidad de corrugacion vecina y rotulada «mm⁴/mm».",
        )),
    vistas_de_calculo=("TMC_PLANCHA_CORRUGADA", "COSTURA_REMACHADA_TMC_KN_M"),
)

T_A796_T9 = _tabla(
    id="ASTM_A796.T9",
    cita_id="ASTM_A796.T9",
    titulo_literal=("TABLE 9 Sectional Properties of Corrugated Steel Sheets "
                    "for Corrugation: 125 by 25 mm (Helical) [SI Units]"),
    texto_previo=Verbatim(
        texto=("NOTE 1—Dimensions shown in the figure are exact values used "
               "in calculating the section properties. Nominal values, for "
               "some of these dimensions, are used in other places in this "
               "practice."),
        pagina_pdf=10),
    columnas=_columnas_plancha("mm⁴/mm", uso_espesor=_USADA_ESPESOR_TMC,
                               uso_seccion=_USADA_TMC_FASE_8),
    filas=(
        # leidas de la pag. PDF 10 (mitad superior).
        _fila_plancha("ASTM_A796.T9", 1.63, 1.681, 18.5, 35.58, 145.03, 9.289),
        _fila_plancha("ASTM_A796.T9", 2.01, 2.100, 18.0, 35.80, 181.77, 9.304),
        _fila_plancha("ASTM_A796.T9", 2.77, 2.942, 16.9, 36.30, 256.46, 9.340),
        _fila_plancha("ASTM_A796.T9", 3.51, 3.785, 15.6, 36.81, 332.94, 9.380),
        _fila_plancha("ASTM_A796.T9", 4.27, 4.627, 14.3, 37.39, 411.18, 9.426),
    ),
    alcance=Integra(),
    vistas_de_calculo=("TMC_PLANCHA_CORRUGADA",),
)


def _columnas_costilla() -> tuple:
    return (
        ColumnaDeTabla(id="t_mm", etiqueta_literal="Specified Thickness, mm",
                       unidad="mm", uso=_NO_USADA_A796),
        ColumnaDeTabla(id="A", etiqueta_literal="Area of Section, A, mm²/mm",
                       unidad="mm²/mm", uso=_NO_USADA_A796),
        ColumnaDeTabla(id="I", etiqueta_literal="Moment of Inertia, I, mm⁴/mm",
                       unidad="mm⁴/mm", uso=_NO_USADA_A796),
        ColumnaDeTabla(id="r", etiqueta_literal="Radius of Gyration, r, mm",
                       unidad="mm", uso=_NO_USADA_A796),
    )


def _fila_costilla(tabla: str, t_mm: float, A: float, I: float,
                   r: float) -> FilaDeTabla:
    return FilaDeTabla(
        id=f"{tabla}#t{t_mm:.2f}",
        etiqueta_literal=f"{t_mm:.2f}",
        valores={"t_mm": t_mm, "A": A, "I": I, "r": r},
        uso=_NO_USADA_A796)


T_A796_T11 = _tabla(
    id="ASTM_A796.T11",
    cita_id="ASTM_A796.T11",
    titulo_literal=("TABLE 11 Sectional Properties of Spiral Rib Pipe for "
                    "19 mm Wide by 19 mm Deep Rib with a Spacing of 190 mm "
                    "Center to Center (Helical) [SI Units]"),
    encabezados_superiores=("Effective PropertiesA",),
    columnas=_columnas_costilla(),
    filas=(
        # leidas de la pag. PDF 11 (mitad superior).
        _fila_costilla("ASTM_A796.T11", 1.63, 1.077, 46.23, 6.55),
        _fila_costilla("ASTM_A796.T11", 2.01, 1.507, 60.65, 6.34),
        _fila_costilla("ASTM_A796.T11", 2.77, 2.506, 90.74, 6.02),
        _fila_costilla("ASTM_A796.T11", 3.51, 3.634, 121.81, 5.79),
    ),
    alcance=Integra(),
    notas_al_pie=(
        NotaAlPie(marca="A", texto=Verbatim(texto=_NOTA_A_EFECTIVAS,
                                            pagina_pdf=11)),
    ),
)

T_A796_T15 = _tabla(
    id="ASTM_A796.T15",
    cita_id="ASTM_A796.T15",
    titulo_literal=("TABLE 15 Sectional Properties of Spiral Rib Pipe for "
                    "19 mm Wide by 25 mm Deep Rib with a Spacing of 292 mm "
                    "Center to Center (Helical) [SI Units]"),
    encabezados_superiores=("Effective PropertiesA",),
    columnas=_columnas_costilla(),
    filas=(
        # leidas de la pag. PDF 12 (mitad inferior).
        _fila_costilla("ASTM_A796.T15", 1.63, 0.792, 75.05, 9.73),
        _fila_costilla("ASTM_A796.T15", 2.01, 1.109, 99.63, 9.47),
        _fila_costilla("ASTM_A796.T15", 2.77, 1.869, 151.74, 9.02),
    ),
    alcance=Integra(),
    notas_al_pie=(
        # La nota A de esta tabla se imprime al ABRIR la PDF 13, no en la
        # PDF 12 donde esta la tabla (ver la nota de la cita ASTM_A796.T15).
        NotaAlPie(marca="A", texto=Verbatim(texto=_NOTA_A_EFECTIVAS,
                                            pagina_pdf=13)),
    ),
)

T_A796_T17 = _tabla(
    id="ASTM_A796.T17",
    cita_id="ASTM_A796.T17",
    titulo_literal=("TABLE 17 Sectional Properties of Spiral Rib Pipe for "
                    "19 mm Wide by 25 mm Deep Rib with a Spacing of 216 mm "
                    "Center to Center (Helical) [SI Units]"),
    encabezados_superiores=("Effective PropertiesA",),
    columnas=_columnas_costilla(),
    filas=(
        # leidas de la pag. PDF 13 (mitad central).
        _fila_costilla("ASTM_A796.T17", 1.63, 1.057, 97.98, 9.63),
        _fila_costilla("ASTM_A796.T17", 2.01, 1.469, 129.67, 9.40),
        _fila_costilla("ASTM_A796.T17", 2.77, 2.433, 196.37, 8.99),
    ),
    alcance=Integra(),
    notas_al_pie=(
        NotaAlPie(marca="A", texto=Verbatim(texto=_NOTA_A_EFECTIVAS,
                                            pagina_pdf=13)),
    ),
)


CORR_TAMANOS_TMC = CorrespondenciaDeTablas(
    id="CORR-TAMANOS-TMC",
    tabla_a="ASTM_A760.T1",
    tabla_b="AASHTO_M36.T6",
    pares={f"d{fila.id.split('#d')[-1]}": (f"d{fila.id.split('#d')[-1]}",)
           for fila in T_A760_T1.filas},
    regla_al_cruzar=(
        "Son la MISMA norma de doble designacion en dos EDICIONES (las "
        "Fuentes lo declaran con `convive_con`): A760/A760M-10 es la de "
        "2010 y el PDF de M 36 es M 36-03 (2007) -- su portada rotula la "
        "equivalencia «ASTM Designation: A 760/A 760M-01a», de modo que el "
        "par real de la comparacion es A760M-10 frente a A760M-01a --. Los "
        "31 diametros nominales y las "
        "31 circunferencias minimas en mm coinciden celda a celda. Al "
        "consultar que corrugacion es estandar para un diametro rige la "
        "lectura MAS RESTRICTIVA: una corrugacion se toma como estandar "
        "solo si la marcan LAS DOS ediciones, y las dos celdas en que "
        "difieren estan declaradas abajo -- quien quiera apoyarse en una de "
        "esas dos tiene que citar la edicion que la trae y decir que la "
        "otra no la trae."),
    diferencias_declaradas=(
        "Diametro 375: A760-10 marca «X c» en la costilla 19x19x190 --"
        "tamaño adicional para tuberia Tipo IS, un tipo de esta edicion--; "
        "la Table 6 de M 36 no trae esa marca.",
        "Diametro 825: M 36 marca la corrugacion 125 by 25 mm; la Tabla 1 "
        "de A760-10 no la marca. Es la unica celda en que el ejemplar nuevo "
        "QUITA una marca -- atribuible a la edicion o a la traduccion, sin "
        "certeza (la Interpretacion de T1 lo declara) --, y por eso el "
        "cruce exige citar la edicion.",
        "La nota al pie b de M 36 (los dos rib sizes) no tiene equivalente "
        "impreso en la Tabla 1 de A760: A760 imprime solo las notas "
        "A/B/c (aqui «UNA»/«segundo»/«c»).",
        "A760 (traduccion) imprime ademas las columnas en pulgadas "
        "(diametro nominal y circunferencia minima); M 36 imprime solo mm.",
        "El PDF de A760 es una traduccion al español con rotulos degradados "
        "(«UNA»/«segundo» por los marcadores A/B); el de M 36 es el original "
        "en ingles, raster puro.",
    ),
)

CORR_RECUBRIMIENTO = CorrespondenciaDeTablas(
    id="CORR-RECUBRIMIENTO",
    tabla_a="AASHTO_LRFD_9.T5.10.1-1",
    tabla_b="MP.TRECUB",
    pares={
        "agua_salada": ("agua_salada",),
        "alcantarilla_cajon_prefab_losa_de_rodadura": ("alcantarilla_cajon_prefab_losa_de_rodadura",),
        "alcantarilla_cajon_prefab_losa_menos_2_pies": ("alcantarilla_cajon_prefab_losa_menos_2_pies",),
        "alcantarilla_cajon_prefab_otros_miembros": ("alcantarilla_cajon_prefab_otros_miembros",),
        "costera": ("costera",),
        "exterior_no_superior": ("exterior_no_superior",),
        "interior_hasta_n11": ("interior_hasta_n11",),
        "interior_n14_n18": ("interior_n14_n18",),
        "losa_in_situ_inferior_hasta_n11": ("losa_in_situ_inferior_hasta_n11",),
        "losa_in_situ_inferior_n14_n18": ("losa_in_situ_inferior_n14_n18",),
        "paneles_prefabricados_encofrados": ("paneles_prefabricados_encofrados",),
        "pilote_in_situ_cascaras": ("pilar_in_situ_cascaras",),
        "pilote_in_situ_corrosivo": ("pilar_in_situ_corrosivo_general", "pilar_in_situ_corrosivo_protegida"),
        "pilote_in_situ_no_corrosivo": ("pilar_in_situ_no_corrosivo",),
        "pilote_in_situ_tremie_o_lechada": ("pilar_in_situ_tremie_o_lechada",),
        "pilote_prefab_armado_corrosivo": ("pilar_prefabricado_corrosivo",),
        "pilote_prefab_armado_no_corrosivo": ("pilar_prefabricado_no_corrosivo",),
        "pilote_prefab_pretensado": ("pilote_prefabricado_pretensado",),
        "sales_anticongelantes": ("sales_anticongelantes",),
        "tableros_neumaticos_clavos": ("tableros_neumaticos_clavos",),
        "vaciado_contra_suelo": ("vaciado_contra_suelo",),
    },
    regla_al_cruzar=(
        "Sec. 0.2, regla del conflicto: RIGE EL MAYOR. Se compara la columna "
        "de la Categoria A de AASHTO -- la de acero NO protegido -- contra la "
        "columna unica del Manual, que es la misma. Con categoria B o C el "
        "corpus peruano no tabula y el valor sale de AASHTO como [C], sin "
        "cruce que hacer. Cuando el Manual parte en dos una fila de AASHTO se "
        "toma el MAYOR de las dos subfilas, que es lo que hace la misma regla "
        "cuando una fuente detalla mas que la otra."),
    diferencias_declaradas=(
        "El Manual traduce «shafts» por «Pilares» donde la transcripcion de "
        "AASHTO dice «pilote»: las ocho filas de la familia de pilotes NO se "
        "cruzan por nombre de clave, y ahi estaba el defecto -- `situacion in "
        "RECUBRIMIENTO_MP_MM` daba False y el cruce se saltaba SIN AVISAR.",
        "El Manual PARTE EN DOS la fila «Cast-in-place piles / Corrosive "
        "environments»: «En general» y «Armadura protegida». Del lado de "
        "AASHTO es una sola, y las dos subfilas traen el mismo 3.0 in.",
        "AASHTO imprime TRES columnas de categoria de material y el Manual "
        "UNA, la de aceros no protegidos, que corresponde a la Categoria A. "
        "No es una diferencia de valores: es que el Manual cubre una sola de "
        "las tres.",
        "AASHTO imprime PULGADAS y nada mas; los mm de las dos "
        "transcripciones son conversion, exacta (1 in = 25.4 mm) pero del "
        "proyecto. De redondearla mal salio el «75 mm» que el expediente "
        "arrastro por 3.0 in = 76.2 mm.",
    ),
)

CORRESPONDENCIAS: Dict[str, CorrespondenciaDeTablas] = {
    c.id: c for c in (CORR_RECUBRIMIENTO, CORR_TAMANOS_TMC)
}


# ===========================================================================
# DG-2018 — Tabla 304.09, anchos minimos de derecho de via (EXT-6)
# ===========================================================================
# INTEGRA: cinco filas y dos columnas, leidas sobre la PDF 200 (texto e
# imagen). Es el PISO [N] del ancho del derecho de via que el requisito
# juridico de V5 tiene desde EXT-0 en la v8 y no tenia en el registro
# (EXT-N-04). SIN CONSUMIDOR HOY, y la tabla lo dice fila por fila en vez de
# fingir uno: V5 se detiene antes, en el dato de sitio 'ancho_derecho_via_m'
# que no llega por ninguna via, y elegir fila exige 'clase_de_via', vacio
# hasta que el estudio de demanda cierre el IMDA. El dia que las dos cosas
# lleguen, el consumidor natural es V5: el ancho declarado del corredor no
# puede ser menor que el de su fila, y el incremento de 5.00 m del 304.07.02
# se compone con el como diga la interpretacion registrada en la cita
# DG2018.304.07.02#INCREMENTO (la norma escribe el incremento, no la
# composicion).
DG2018_T304_09 = _tabla(
    id="DG2018.T304.09",
    cita_id="DG2018.304.07.02#T304.09",
    titulo_literal="Anchos mínimos de Derecho de Vía",
    texto_previo=Verbatim(
        texto=("La Tabla 304.09 indica los anchos mínimos que debe tener el "
               "Derecho de Vía, en función a la clasificación de la "
               "carretera por demanda y orografía."),
        pagina_pdf=199),
    columnas=(
        ColumnaDeTabla(id="clasificacion", etiqueta_literal="Clasificación",
                       unidad="",
                       uso=NoUsada(por_que_no=(
                           "la clase de via del corredor es el dato de sitio "
                           "'clase_de_via', vacio hasta que el estudio de "
                           "demanda cierre el IMDA; sin el no se elige fila"))),
        ColumnaDeTabla(id="ancho_min", etiqueta_literal="Anchos mínimos (m)",
                       unidad="m",
                       uso=NoUsada(por_que_no=(
                           "V5 se detiene en el dato de sitio "
                           "'ancho_derecho_via_m', que hoy no llega por "
                           "ninguna via; cuando llegue, este piso --- con "
                           "el incremento del 304.07.02 compuesto como diga "
                           "su interpretacion --- es contra lo que se "
                           "comprueba"))),
    ),
    filas=tuple(
        FilaDeTabla(
            id=f"DG2018.T304.09#{clave}", etiqueta_literal=etiqueta,
            valores={"ancho_min": PisoUnico(
                minimo=ancho, unidad="m",
                cita_id="DG2018.304.07.02",
                que_pasa_fuera=QuePasaFuera.INCUMPLE_LA_NORMA)},
            uso=NoUsada(por_que_no=(
                "sin 'clase_de_via' declarada ninguna fila aplica; sin "
                "'ancho_derecho_via_m' no hay ancho que comparar")))
        for clave, etiqueta, ancho in (
            ("autopista_primera_clase", "Autopistas Primera Clase", 40.0),
            ("autopista_segunda_clase", "Autopistas Segunda Clase", 30.0),
            ("carretera_primera_clase", "Carretera Primera Clase", 25.0),
            ("carretera_segunda_clase", "Carretera Segunda Clase", 20.0),
            ("carretera_tercera_clase", "Carretera Tercera Clase", 16.0),
        )
    ),
    alcance=Integra(),
    vistas_de_calculo=("ANCHO_MIN_DERECHO_VIA_M",),
)


# ===========================================================================
# DG-2018 — Tabla 304.11, taludes referenciales en terraplenes (EXT-6)
# ===========================================================================
# INTEGRA: tres materiales por tres alturas, en V:H como la imprime la
# fuente («1:1.5» es 1 vertical por 1.5 horizontal). Se transcribe la H por
# unidad de V, que es la forma H:V de 'talud_terraplen'. REFERENCIAL, con
# la palabra de la fuente: acota la ventana del criterio y no lo sustituye;
# el valor lo cierra la seccion tipica del expediente vial. Sin consumidor de
# calculo: M7 lee 'talud_terraplen', no esta tabla, y la altura de terraplen
# por punto (cota_rasante - cota_terreno) no elige fila mientras el material
# del cuerpo del terraplen no sea un dato del expediente.
DG2018_T304_11 = _tabla(
    id="DG2018.T304.11",
    cita_id="DG2018.304.10#T304.11",
    titulo_literal="Taludes referenciales en zonas de relleno (terraplenes)",
    encabezados_superiores=("Materiales", "Talud (V:H)", "Altura (m)"),
    columnas=tuple(
        ColumnaDeTabla(id=cid, etiqueta_literal=etiqueta, unidad="H por 1 V",
                       uso=NoUsada(por_que_no=(
                           "la altura de terraplen por punto se conoce, pero "
                           "el material del cuerpo del terraplen no es dato "
                           "del expediente y la tabla es referencial: acota "
                           "la ventana de 'talud_terraplen', no lo fija")))
        for cid, etiqueta in (("h_menor_5", "<5"), ("h_5_a_10", "5-10"),
                              ("h_mayor_10", ">10"))
    ),
    filas=tuple(
        FilaDeTabla(
            id=f"DG2018.T304.11#{clave}", etiqueta_literal=etiqueta,
            valores={"h_menor_5": a, "h_5_a_10": b, "h_mayor_10": c},
            uso=NoUsada(por_que_no=(
                "referencial y sin material de terraplen declarado; ver la "
                "columna")))
        for clave, etiqueta, a, b, c in (
            ("gravas_limo_arenoso_arcilla", "Gravas, limo arenoso y arcilla",
             1.5, 1.75, 2.0),
            ("arena", "Arena", 2.0, 2.25, 2.5),
            ("enrocado", "Enrocado", 1.0, 1.25, 1.5),
        )
    ),
    alcance=Integra(),
)

# ---------------------------------------------------------------------------
# AASHTO M 170M-04, Tabla 5 (Clase V), por IMAGEN de la pag. PDF 10 (cierre
# C09, SIS-F-13). Solo las columnas que se leen sin duda: el diametro
# designado y los espesores de pared B y C. Las celdas que la pagina imprime
# como raya («—») no se transcriben: la fila no lleva esa clave.
# ---------------------------------------------------------------------------
_NO_USADA_CONCRETO = NoUsada(por_que_no=(
    "ningun modulo dimensiona hoy el tubo de concreto por clase D-load: la "
    "columna de diametros es el dorado de CP11 para `M2.siguiente_diametro` "
    "(contraste de la progresion contra la serie de la norma de producto, "
    "conflicto #7) y los espesores son el insumo de la verificacion "
    "pendiente de 'espesor_pared_conducto', que los leyo por imagen"))

T_M170M_T5 = _tabla(
    id="AASHTO_M170M.T5",
    cita_id="AASHTO_M170M.T5",
    titulo_literal="Table 5—Design Requirements for Class V Reinforced Concrete Pipe",
    encabezados_superiores=("Reinforcement, cm²/Linear m of Pipe Wall",
                            "Wall A", "Wall B", "Wall C"),
    columnas=(
        # --- T-4 --- La columna de diametros NO fija el tope del concreto:
        # la serie llega a 3600 mm, pero por encima de 2700 mm las tablas no
        # traen pared ni acero (diseño especial, Seccion 7.2). El tope sale
        # de `constantes_normativas.DIAMETRO_MAX_CON_DISENO_ESTANDAR_M170M_MM`.
        # --- VE-2 (g) --- la columna de diametros SI se consume desde VE-2:
        # es la serie designada [N] del concreto
        # (`constantes_normativas.DIAMETROS_DESIGNADOS_MM`), contra la que
        # `M2.siguiente_diametro` exige cada escalon del tubo.
        ColumnaDeTabla(id="dn_mm", etiqueta_literal="Internal Designed Diameter, mm",
                       unidad="mm",
                       uso=Usada(por=(
                           "constantes_normativas.DIAMETROS_DESIGNADOS_MM",
                           "M2.siguiente_diametro"))),
        ColumnaDeTabla(id="wall_b_mm", etiqueta_literal="Wall Thickness, mm",
                       unidad="mm", uso=_NO_USADA_CONCRETO),
        ColumnaDeTabla(id="wall_c_mm", etiqueta_literal="Wall Thickness, mm",
                       unidad="mm", uso=_NO_USADA_CONCRETO),
    ),
    filas=tuple(
        FilaDeTabla(
            id=f"AASHTO_M170M.T5#d{dn}",
            etiqueta_literal=str(dn),
            valores={"dn_mm": dn,
                     **({"wall_b_mm": wb} if wb is not None else {}),
                     **({"wall_c_mm": wc} if wc is not None else {})},
            uso=_NO_USADA_CONCRETO)
        # (diametro, pared B, pared C) leidos de la pag. PDF 10 rotada; None
        # donde la pagina imprime raya.
        for dn, wb, wc in (
            (300, 50, 69), (375, 57, 75), (450, 63, 82), (525, 69, 88),
            (600, 75, 94), (675, 82, 100), (750, 88, 107), (825, 94, 113),
            (900, 100, 119), (1050, 113, 132), (1200, 125, 144),
            (1350, None, 157), (1500, None, 169), (1650, None, 182),
            (1800, None, 194),
            (1950, None, None), (2100, None, None), (2250, None, None),
            (2400, None, None), (2550, None, None), (2700, None, None),
            (2850, None, None), (3000, None, None), (3150, None, None),
            (3300, None, None), (3450, None, None), (3600, None, None),
        )),
    alcance=Integra(),
    interpretacion=Interpretacion(
        texto=("El ejemplar de normas/ conserva esta tabla como ESCANEO REAL "
               "(PDF 10, girado 90 grados) y las Tablas 1 a 4 como "
               "recomposiciones OCR cuya imagen trae digitos equivocados "
               "(371 por 375, 1390 por 1350, «3tS0», «6tXI») y filas "
               "superpuestas. Por eso la serie de diametros del concreto se "
               "toma de la Clase V: la serie designada es la misma en las "
               "cinco clases --la norma tabula por diametro y clase--, y es "
               "lo unico que el registro afirma de esta transcripcion."),
        en_contra=(
            "las Tablas 1 a 4 (Clases I a IV) NO estan transcritas y no se "
            "puede comprobar contra ESTE ejemplar que sus filas de diametro "
            "coincidan con las de la Tabla 5; la coincidencia se apoya en "
            "que la norma tabula la misma serie designada por clase",
            "la pagina PDF 11 (continuacion de la Tabla 5, rotada 180 "
            "grados) vuelve a ser OCR y no se transcribe",
        ),
        a_favor=(
            "la Tabla 1 (Clase I, PDF 3), aun recompuesta, empieza en 1500 y "
            "termina en 3450/3600 con el mismo paso de 150 mm; la Tabla 3 "
            "(Clase III, PDF 6) empieza en 300 con el mismo paso de 75 mm",
            "las trece celdas de pared B que 'espesor_pared_conducto' leyo "
            "por imagen de las Tablas 2 y 3 coinciden, de 900 a 1200 mm, con "
            "la columna B de esta tabla (100, 113, 125)",
        ),
    ),
)


# ===========================================================================
# --- VE-2 (g) --- AASHTO M 170M-04, Table 6 «Permissible Variation in
# Internal Diameter», por IMAGEN de la pag. PDF 20 (rotulo de pie «M
# 17OM-20»), renderizada a 2.0x. Es la tabla a la que remite el num. 12.1
# («See Table 6. At the manufacturer's option the design diameter shall be
# the designated diameter or the converted English diameter», cita
# AASHTO_M170M.12.1): por cada diametro DESIGNADO da su equivalente ingles en
# pulgadas y en milimetros, que es el «converted English diameter».
#
# LA IMAGEN ES UNA RECOMPOSICION OCR, como la de las Tablas 1 a 4 (Fuente
# AASHTO_M170M), y NUEVE celdas de las filas transcritas salen con digitos o
# letras equivocadas. Se transcriben CORREGIDAS y cada correccion se sostiene
# en DOS comprobaciones independientes que no salen de esta pagina rota: la
# columna de designados es la serie de la Tabla 5 (escaneo REAL, PDF 10,
# `AASHTO_M170M.T5`), y la columna en mm es la pulgada por 25.4 redondeada al
# milimetro en las veintiuna filas. Las nueve, con lo que imprime la imagen,
# estan en DIS-M170M-T6-RECOMPOSICION; `tests/test_ve2_materiales.py` exige
# las dos comprobaciones fila a fila.
#
# ACOTADA a 300-2700 mm: las seis filas de 2850 a 3600 quedan fuera (ver el
# `Acotada`), y ningun diametro de ese tramo lo recorre el catalogo del
# concreto, cuyo tope es 2700 mm (DIAMETRO_MAX_CON_DISENO_ESTANDAR_M170M_MM).
# ===========================================================================
_USADA_M170M_T6 = Usada(por=("constantes_normativas.EQUIVALENTE_INGLES_M170M",
                             "M2.siguiente_diametro"))

T_M170M_T6 = _tabla(
    id="AASHTO_M170M.T6",
    cita_id="AASHTO_M170M.T6",
    titulo_literal="Permissible Variation in Internal Diameter",
    columnas=(
        ColumnaDeTabla(id="dn_mm",
                       etiqueta_literal="Designated Diameter of Pipe, mm",
                       unidad="mm", uso=_USADA_M170M_T6),
        ColumnaDeTabla(id="dn_in",
                       etiqueta_literal="Equivalent English Dia, in.",
                       unidad="in", uso=_USADA_M170M_T6),
        # La imagen imprime este rotulo como «pqq glish Dia, mm»; se
        # transcribe con la lectura de su gemelo de la columna anterior.
        ColumnaDeTabla(id="ingles_mm",
                       etiqueta_literal="Equivalent English Dia, mm",
                       unidad="mm", uso=_USADA_M170M_T6),
    ),
    filas=tuple(
        FilaDeTabla(
            id=f"AASHTO_M170M.T6#d{dn_mm}",
            etiqueta_literal=str(dn_mm),
            valores={"dn_mm": dn_mm, "dn_in": dn_in, "ingles_mm": ingles_mm},
            uso=_USADA_M170M_T6)
        # (designado mm, ingles in, ingles mm) leidos de la PDF 20, con las
        # nueve celdas corregidas de DIS-M170M-T6-RECOMPOSICION (la imagen
        # imprime: 300 -> «30S»; 375 -> «1$» y «3gl»; 525 -> «123»; 1350 ->
        # «S4»; 1650 -> «1659»; 1800 -> «lS00»; 1950 -> «i950»; 2400 ->
        # «9d»).
        for dn_mm, dn_in, ingles_mm in (
            (300, 12, 305), (375, 15, 381), (450, 18, 457), (525, 21, 533),
            (600, 24, 610), (675, 27, 686), (750, 30, 762), (825, 33, 838),
            (900, 36, 914), (1050, 42, 1067), (1200, 48, 1219),
            (1350, 54, 1372), (1500, 60, 1524), (1650, 66, 1676),
            (1800, 72, 1829), (1950, 78, 1981), (2100, 84, 2134),
            (2250, 90, 2286), (2400, 96, 2438), (2550, 102, 2591),
            (2700, 108, 2743),
        )),
    alcance=Acotada(
        razon=("el catalogo del concreto se topa en 2700 mm, el mayor "
               "diametro con diseño estandar de la norma "
               "(DIAMETRO_MAX_CON_DISENO_ESTANDAR_M170M_MM); y en el tramo "
               "de mas arriba la recomposicion OCR deja celdas que no se "
               "pueden leer ni corregir con la aritmetica de la tabla sola"),
        que_queda_fuera=("las seis filas de 2850 a 3600 mm. La imagen "
                         "imprime «2830 | 114 | 2896», «3000 | 120 | iM8», "
                         "«3150 | 126 | 3200», «3300 | 132 | 3333», «3450 | "
                         "U38 | 3S05» y una ultima fila ilegible entera, "
                         "«ice | i‹i | 3ass»"),
        donde_leerlo=("PDF 20 del ejemplar de normas/, mitad superior; la "
                      "serie de designados de 2850 a 3600 mm esta en la "
                      "Tabla 5 (AASHTO_M170M.T5, escaneo real)")),
    erratas=("DIS-M170M-T6-RECOMPOSICION",),
    interpretacion=Interpretacion(
        texto=("Por cada diametro designado del sistema metrico la tabla da "
               "el diametro ingles equivalente --la pulgada y su conversion "
               "a milimetros--, y el num. 12.1 deja al fabricante elegir "
               "cual de los dos es el de diseño. El proyecto lo usa para "
               "admitir, solo en el concreto y solo si el criterio [A] "
               "'diametro_de_diseno_concreto' lo declara, un escalon que sea "
               "el diametro ingles convertido de una fila (p. ej. 1.0668 m, "
               "42 in, de la fila de 1050 mm)"),
        en_contra=(
            "la imagen del ejemplar es una recomposicion OCR y no un "
            "escaneo: nueve de las 63 celdas transcritas se leen corregidas "
            "(DIS-M170M-T6-RECOMPOSICION), y la palabra «Table» se imprime "
            "sin su numero; «Table 6» sale del num. 12.1",
            "la columna en mm imprime la pulgada convertida REDONDEADA al "
            "milimetro (1067 por 1066.8): un escalon de 1.0668 m y uno de "
            "1.067 m son el mismo diametro ingles convertido, y el proyecto "
            "admite los dos",
        ),
        a_favor=(
            "las veintiuna filas transcritas cumplen las dos comprobaciones "
            "independientes: la columna de designados es fila a fila la "
            "serie de la Tabla 5 (escaneo real) de 300 a 2700 mm, y la "
            "columna en mm es round(pulgadas x 25.4) en las veintiuna",)),
    vistas_de_calculo=("EQUIVALENTE_INGLES_M170M",),
)


# ===========================================================================
# --- T-4 --- (cadena T, 2026-11-11) Seis tablas para materiales, espesores,
# topes y durabilidad. Cada una dice como se leyo.
# ===========================================================================

# ---------------------------------------------------------------------------
# AASHTO LRFD 9a ed., Apendice A12, Table A12-11 -- PE corrugado (M 294).
# Por TEXTO (pag. impresa 12-108, PDF 1746) y contrastada sobre la pagina
# renderizada a escala 1.3: ocho filas, seis columnas, una nota al pie.
#
# ES LA UNICA FUENTE DE normas/ QUE DA EL DIAMETRO EXTERIOR DEL HDPE. Su
# norma de producto, M 294-11, no lo fija (SIN_DIAMETRO_EXTERIOR_M294_TRAD);
# AASHTO LRFD lo tabula como «Max. OD», el techo del diametro exterior del
# producto de cada tamaño nominal. Con el, 'espesor_pared_conducto' declara
# para el HDPE el t que hace D + 2t = OD maximo, que es el lado conservador
# en los dos sitios donde entra (clave fisica mas alta en 7.A; volumen
# desplazado mayor en V7).
#
# UNIDADES INGLESAS, transcritas como se imprimen. La conversion vive en el
# criterio, no aqui.
# ---------------------------------------------------------------------------
_NO_USADA_TA12_11 = NoUsada(por_que_no=(
    "el diametro interior minimo es una tolerancia de producto que el "
    "catalogo no verifica"))
# --- T-5 --- A e I minimos de la pared los consume la Fase 8 del HDPE
# (empuje, pandeo y deflexion por AASHTO LRFD 12.12), por la vista
# PE_M294_PERFIL_MINIMO. La c minima no: solo entra en la deformacion
# combinada de flexion (12.12.3.10.2), que la Fase 8 difiere.
_USADA_PERFIL_HDPE = Usada(por=("M8.verificar_hdpe",))
_NO_USADA_C_TA12_11 = NoUsada(por_que_no=(
    "la distancia a la fibra extrema solo entra en la deformacion combinada "
    "de flexion y empuje (AASHTO LRFD 12.12.3.10.2), que la Fase 8 difiere "
    "al expediente: el minimo de la tabla no describe la geometria del "
    "perfil que esa comprobacion necesita"))

_USADA_OD_HDPE = Usada(por=("criterios_adoptados['espesor_pared_conducto']",))
_USADA_OD_Y_PERFIL_HDPE = Usada(
    por=("criterios_adoptados['espesor_pared_conducto']", "M8.verificar_hdpe"))

T_AASHTO_TA12_11 = _tabla(
    id="AASHTO_LRFD_9.TA12-11",
    cita_id="AASHTO_LRFD_9.TA12-11",
    titulo_literal="Table A12-11—PE Corrugated Pipes (AASHTO M 294)",
    columnas=(
        ColumnaDeTabla(id="nominal_in", etiqueta_literal="Nominal Size (in.)",
                       unidad="in", uso=_USADA_OD_HDPE),
        ColumnaDeTabla(id="id_min_in", etiqueta_literal="Min. ID (in.)",
                       unidad="in", uso=_NO_USADA_TA12_11),
        ColumnaDeTabla(id="od_max_in", etiqueta_literal="Max. OD (in.)",
                       unidad="in", uso=_USADA_OD_Y_PERFIL_HDPE),
        ColumnaDeTabla(id="A_min", etiqueta_literal="Min. A (in.2/ft)",
                       unidad="in²/ft", uso=_USADA_PERFIL_HDPE),
        ColumnaDeTabla(id="c_min", etiqueta_literal="Min. c (in.)",
                       unidad="in", uso=_NO_USADA_C_TA12_11),
        ColumnaDeTabla(id="I_min", etiqueta_literal="Min. I (in.4/in.)",
                       unidad="in⁴/in", uso=_USADA_PERFIL_HDPE),
    ),
    filas=tuple(
        FilaDeTabla(
            id=f"AASHTO_LRFD_9.TA12-11#n{nominal}",
            # La pagina imprime «42*» y «48*»: el asterisco es la llamada.
            etiqueta_literal=f"{nominal}*" if nota else str(nominal),
            valores={"nominal_in": nominal, "id_min_in": id_min,
                     "od_max_in": od_max, "A_min": a, "c_min": c, "I_min": i},
            llamadas_a_nota=(("*",) if nota else ()),
            # El catalogo recorre 900 + 150k mm: de las ocho filas solo las
            # de 36, 42 y 48 in (900, 1050 y 1200 mm) tienen escalon.
            uso=(_USADA_OD_Y_PERFIL_HDPE if nominal >= 36 else NoUsada(por_que_no=(
                "tamaño nominal por debajo del piso de 0.90 m de la "
                "progresion del catalogo (num. 4.1.1.3.4 a) del Manual de "
                "Hidrologia): ningun escalon lo recorre"))))
        # (nominal, Min. ID, Max. OD, Min. A, Min. c, Min. I, nota) de la
        # pag. PDF 1746.
        for nominal, id_min, od_max, a, c, i, nota in (
            (12, 11.8, 14.7, 1.5, 0.35, 0.024, False),
            (15, 14.8, 18.0, 1.9, 0.45, 0.053, False),
            (18, 17.7, 21.5, 2.3, 0.50, 0.062, False),
            (24, 23.6, 28.7, 3.1, 0.65, 0.116, False),
            (30, 29.5, 36.4, 3.9, 0.75, 0.163, False),
            (36, 35.5, 42.5, 4.5, 0.90, 0.222, False),
            (42, 41.5, 48.0, 4.69, 1.11, 0.543, True),
            (48, 47.5, 55.0, 5.15, 1.15, 0.543, True),
        )),
    notas_al_pie=(
        NotaAlPie(marca="*", texto=Verbatim(
            texto=("For the 42.0-in. and 48.0-in. pipe, the wall thickness "
                   "should be designed using the long-term tensile strength "
                   "provision, i.e., 900 psi, until new design criteria are "
                   "established in the AASHTO bridge and structures "
                   "specifications."),
            pagina_pdf=1746)),
    ),
    # INTEGRA: ocho filas, de 12 a 48 in; la tabla siguiente (A12-12) es de
    # otro producto (PE acostillado, ASTM F894).
    alcance=Integra(),
    lagunas=(
        Laguna(
            que_no_cubre=("los tamaños nominales de 54 y 60 in (1350 y "
                          "1500 mm), que la serie de AASHTO M 294-11 SI "
                          "incluye (num. 7.2.1, traduccion no oficial): la "
                          "tabla termina en 48 in"),
            con_que_regla=("ninguna: no se extrapola el diametro exterior. "
                           "'espesor_pared_conducto' no declara esas dos "
                           "filas para el HDPE y `M2.espesor_pared` detiene "
                           "el material en ese escalon con DatoFaltanteError, "
                           "nombrando la fila que falta"),
            quien_lo_cierra="criterios_adoptados['espesor_pared_conducto']",
            si_nadie_lo_cierra=Efecto.BLOQUEA),
    ),
    interpretacion=Interpretacion(
        texto=("«Max. OD» se lee como el techo del diametro exterior del "
               "producto: el t que 'espesor_pared_conducto' declara para el "
               "HDPE es el que hace D + 2t = Max. OD sobre el diametro "
               "DESIGNADO del catalogo (0.90, 1.05 y 1.20 m), no sobre el "
               "«Min. ID» de la fila"),
        en_contra=(
            "Es una tabla de PROPIEDADES para el diseño estructural (Apendice "
            "A12), no una especificacion de producto: el diametro exterior "
            "real lo fija el fabricante del perfil y puede ser menor.",
            "El catalogo designa 900, 1050 y 1200 mm donde la fila dice 36, "
            "42 y 48 in (914.4, 1066.8 y 1219.2 mm): el t declarado se mide "
            "desde el designado, de modo que es entre 7 y 10 mm mayor que "
            "(Max. OD - nominal)/2. Va del lado conservador en 7.A y en V7.",
            "La cobertura minima de la Tabla 12.6.6.3-1 para termoplastico "
            "se entra con el diametro INTERIOR, de modo que este t no la "
            "mueve.",
        )),
    vistas_de_calculo=("PE_M294_PERFIL_MINIMO",),
)


# ---------------------------------------------------------------------------
# AASHTO M 36-03 (2007), Table 1 -- requisitos de corrugacion. Por IMAGEN
# (raster puro): PDF 7, pagina entera a 100 dpi y recorte a 220 dpi.
#
# QUE APORTA: la definicion de PROFUNDIDAD (nota b) y los cuatro tamaños
# nominales. El rotulo «68 by 13» es paso por profundidad NOMINALES; la
# columna «Minimum Depth» es la tolerancia de fabricacion (12 mm). Para el
# diametro exterior se toma la nominal, que es la mayor de las dos.
# ---------------------------------------------------------------------------
_NO_USADA_M36_T1 = NoUsada(por_que_no=(
    "tolerancia de FABRICACION de la corrugacion (paso maximo, profundidad "
    "minima, radio interior): el calculo no verifica el producto contra su "
    "norma de fabricacion. Se transcribe integra porque una tabla podada no "
    "deja ver que se eligio una columna"))

_USADA_PROFUNDIDAD = Usada(por=("M2.espesor_pared_de_tmc",))

T_M36_T1 = _tabla(
    id="AASHTO_M36.T1",
    cita_id="AASHTO_M36.T1",
    titulo_literal=("Table 1—Corrugation Requirements for Type I, IA, II, "
                    "IIA, and III Pipe"),
    encabezados_superiores=("Inside Radius",),
    columnas=(
        # LA PAGINA IMPRIME UNA COLUMNA «Nominal Size, mm» con celdas «68 by
        # 13»: aqui se parte en dos con la MISMA etiqueta literal, una por
        # numero, por lo mismo que la tabulacion 6.2.2.1 de A796 con
        # «ft [m]». La particion es del proyecto; los numeros, de la pagina.
        ColumnaDeTabla(id="paso_nominal_mm",
                       etiqueta_literal="Nominal Size, mm", unidad="mm",
                       uso=_NO_USADA_M36_T1),
        ColumnaDeTabla(id="profundidad_nominal_mm",
                       etiqueta_literal="Nominal Size, mm", unidad="mm",
                       uso=_USADA_PROFUNDIDAD),
        ColumnaDeTabla(id="paso_max_mm", etiqueta_literal="Maximum Pitch, mm",
                       unidad="mm", uso=_NO_USADA_M36_T1),
        ColumnaDeTabla(id="profundidad_min_mm",
                       etiqueta_literal="Minimum Depth, mm", unidad="mm",
                       uso=_NO_USADA_M36_T1),
        ColumnaDeTabla(id="radio_nominal_mm", etiqueta_literal="Nominal, mm",
                       unidad="mm", uso=_NO_USADA_M36_T1),
        ColumnaDeTabla(id="radio_min_mm", etiqueta_literal="Minimum, mm",
                       unidad="mm", uso=_NO_USADA_M36_T1),
    ),
    filas=tuple(
        FilaDeTabla(
            id=f"AASHTO_M36.T1#c{clave}",
            etiqueta_literal=etiqueta,
            valores={"paso_nominal_mm": paso, "profundidad_nominal_mm": prof,
                     "paso_max_mm": paso_max, "profundidad_min_mm": prof_min,
                     "radio_nominal_mm": r_nom, "radio_min_mm": r_min},
            llamadas_a_nota=(("d",) if clave == "38x6_5" else ()),
            uso=(_USADA_PROFUNDIDAD if clave != "38x6_5" else NoUsada(
                por_que_no=("la corrugacion de 38 por 6.5 mm solo es estandar "
                            "hasta 450 mm de diametro (AASHTO_M36.T6), por "
                            "debajo del piso de 0.90 m del catalogo"))))
        # (clave, etiqueta impresa, paso y profundidad nominales del rotulo,
        #  Maximum Pitch, Minimum Depth, Inside Radius nominal y minimo).
        for clave, etiqueta, paso, prof, paso_max, prof_min, r_nom, r_min in (
            ("38x6_5", "38 by 6.5", 38, 6.5, 48, 6.0, 7, 6.5),
            ("68x13", "68 by 13", 68, 13, 73, 12, 17, 12),
            ("75x25", "75 by 25", 75, 25, 83, 24, 14, 12),
            ("125x25", "125 by 25", 125, 25, 135, 24, 40, 36),
        )),
    notas_al_pie=(
        NotaAlPie(marca="a", texto=Verbatim(
            texto=("Pitch is measured from crest to crest of corrugation, at "
                   "90 degrees to the direction of corrugation."),
            pagina_pdf=7)),
        NotaAlPie(marca="b", texto=Verbatim(
            texto=("Depth is measured as the vertical distance from a "
                   "straightedge resting on the corrugation crests parallel "
                   "to the axis of the pipe to the bottom of the intervening "
                   "valley. If the depth measurement of one or more "
                   "corrugations is less than the value indicated herein, "
                   "the depth of all corrugations between seams shall be "
                   "measured, and the requirements of Table 2 shall be "
                   "applied. (See Section 7.2.1.)"),
            pagina_pdf=7)),
        NotaAlPie(marca="c", texto=Verbatim(
            texto=("Minimum inside radius requirement does not apply to a "
                   "corrugation containing a helical lock seam."),
            pagina_pdf=7)),
        NotaAlPie(marca="d", texto=Verbatim(
            texto=("The corrugation size of 38 by 6.5 mm is available only "
                   "in helically corrugated pipe."),
            pagina_pdf=7)),
    ),
    alcance=Integra(),
    interpretacion=Interpretacion(
        texto=("La altura total del perfil corrugado --lo que separa el "
               "diametro interior del exterior en cada lado-- es la "
               "profundidad NOMINAL de la corrugacion mas el espesor de la "
               "plancha: D_ext = D + 2 x (profundidad + espesor)"),
        en_contra=(
            "La norma no escribe esa suma: es geometria del proyecto sobre "
            "dos definiciones suyas (la profundidad de cresta a valle sobre "
            "una misma cara, nota b; el diametro nominal medido en la cresta "
            "interior, num. 8.1.1).",
            "La profundidad real puede ser menor que la nominal: la tabla "
            "admite 12 mm de minimo donde el rotulo dice 13. Tomar la "
            "nominal da un diametro exterior mayor, que es el lado "
            "conservador en 7.A (clave mas alta) y en V7 (mas volumen "
            "desplazado).",
            "En tuberia de corrugacion HELICOIDAL la circunferencia exterior "
            "depende del angulo de la helice (Nota 7 del num. 8.1.1); el "
            "diametro exterior en un corte perpendicular al eje sigue siendo "
            "el de esta suma.",
        ),
        a_favor=(
            "ASTM A796 Table 5 se titula «... for Corrugation: 68 by 13 mm» "
            "y da r = 4.37 mm para 2.01 mm de espesor: un radio de giro de "
            "un tercio de la profundidad, que es lo que corresponde a un "
            "perfil de 13 mm de altura de onda.",
        )),
    vistas_de_calculo=("TMC_PLANCHA_CORRUGADA",),
)


# ---------------------------------------------------------------------------
# AASHTO M 36-03 (2007), Table 7 -- espesores de plancha con recubrimiento
# metalico. Por IMAGEN: PDF 13, pagina entera a 100 dpi y recorte a 220 dpi.
# Siete espesores por seis especificaciones de recubrimiento; «X» = el
# espesor esta incluido en esa especificacion (nota a). La celda vacia se
# transcribe NO_IMPRESO.
# ---------------------------------------------------------------------------
_RECUBRIMIENTOS_M36 = ("m218_zinc", "m274_alt2", "m289_al_zn",
                       "a885_aramida", "a929_zn5", "a929_alt1")

_NO_USADA_M36_T7 = NoUsada(por_que_no=(
    "el catalogo no distingue el tipo de recubrimiento metalico de la "
    "plancha: el material del proyecto es TMC GALVANIZADA (M 218, la primera "
    "columna) y elegir otro recubrimiento es una decision de durabilidad que "
    "la matriz de la Sec. 3.3 deja al proyectista"))

T_M36_T7 = _tabla(
    id="AASHTO_M36.T7",
    cita_id="AASHTO_M36.T7",
    titulo_literal="Table 7—Thicknesses of Metallic-Coated Steel Sheet",
    encabezados_superiores=("Specification Designation",),
    texto_previo=Verbatim(
        # El num. 8.1.2 (pag. impresa M 36-10, PDF 11), que hace vinculante
        # a la tabla: el espesor se ELIGE de ella, y lo elige el comprador.
        texto=("Sheet Thickness—Sheet thickness shall be specified by the "
               "purchaser from the specified sheet thicknesses listed in "
               "Table 7 (Notes 8 and 9)."),
        pagina_pdf=11),
    columnas=(
        ColumnaDeTabla(id="t_mm", etiqueta_literal="Specified Thickness, mm",
                       unidad="mm",
                       uso=Usada(por=(
                           "criterios_adoptados['corrugacion_y_espesor_tmc']",))),
        ColumnaDeTabla(id="m218_zinc", etiqueta_literal="M 218, Zinc Coated",
                       unidad="",
                       uso=Usada(por=(
                           "criterios_adoptados['corrugacion_y_espesor_tmc']",))),
        ColumnaDeTabla(id="m274_alt2",
                       etiqueta_literal="M 274 AlT2, Aluminum Coated",
                       unidad="", uso=_NO_USADA_M36_T7),
        ColumnaDeTabla(id="m289_al_zn",
                       etiqueta_literal=("M 289, 55 Percent Aluminum-Zinc "
                                         "Alloy Coated"),
                       unidad="", uso=_NO_USADA_M36_T7),
        ColumnaDeTabla(id="a885_aramida",
                       etiqueta_literal="A 885, Zinc and Aramid Fiber Coated",
                       unidad="", uso=_NO_USADA_M36_T7),
        ColumnaDeTabla(id="a929_zn5",
                       etiqueta_literal="A 929M Zn-5 Al-MM, Alloy Coated",
                       unidad="", uso=_NO_USADA_M36_T7),
        ColumnaDeTabla(id="a929_alt1",
                       etiqueta_literal="A 929M AlT1, Aluminum Coated",
                       unidad="", uso=_NO_USADA_M36_T7),
    ),
    filas=tuple(
        FilaDeTabla(
            id=f"AASHTO_M36.T7#t{t_mm:.2f}",
            etiqueta_literal=f"{t_mm:.2f}",
            valores={"t_mm": t_mm,
                     **{col: ("X" if marca == "X" else CeldaSinValor.NO_IMPRESO)
                        for col, marca in zip(_RECUBRIMIENTOS_M36, marcas)}},
            uso=Usada(por=(
                "criterios_adoptados['corrugacion_y_espesor_tmc']",)))
        # (espesor, marcas en el orden M 218, M 274, M 289, A 885, A 929M
        #  Zn-5, A 929M AlT1) leidos de la pag. PDF 13.
        for t_mm, marcas in (
            (1.02, "X.X.X."),
            (1.32, "XXX.XX"),
            (1.63, "XXXXXX"),
            (2.01, "XXXXXX"),
            (2.77, "XXXXXX"),
            (3.51, "XXXXXX"),
            (4.27, "X..XX."),
        )),
    notas_al_pie=(
        NotaAlPie(marca="a", texto=Verbatim(
            texto=("An “X” indicates sheet thickness included in the "
                   "applicable specification for coating types listed."),
            pagina_pdf=13)),
    ),
    alcance=Integra(),
)


# ---------------------------------------------------------------------------
# WSDOT Hydraulics Manual M 23-03.12, Table 8-4 «Pipe Abrasion Levels». Por
# TEXTO: pags. impresas 8-27 y 8-28 (PDF 242 y 243). Cuatro filas.
#
# TRES COLUMNAS IMPRESAS, y la del medio («General Site Characteristics») es
# una celda con TRES viñetas --carga de fondo, pendiente y velocidad--, que
# aqui van como tres columnas con la misma etiqueta literal: el calculo
# necesita distinguir la velocidad de las otras dos, y la pagina imprime las
# tres. La particion es del proyecto.
#
# LO QUE ESTA TABLA NO ES: no es una tabla de velocidades maximas. Las
# velocidades son UNA de tres caracteristicas con que la fuente describe un
# nivel de abrasion, y la nota que la introduce dice que no hace falta que
# concurran las tres.
# ---------------------------------------------------------------------------
_USADA_ABRASION = Usada(por=("M2.matriz_durabilidad",))

T_WSDOT_T8_4 = _tabla(
    id="WSDOT_HM.T8-4",
    cita_id="WSDOT_HM.T8-4",
    titulo_literal="Table 8-4 Pipe Abrasion Levels",
    texto_previo=Verbatim(
        texto=("Four abrasion levels have been developed to assist the PEO "
               "in quantifying the abrasion potential of a site. The "
               "abrasion levels are identified in Table 8-4."),
        pagina_pdf=242),
    columnas=(
        ColumnaDeTabla(id="nivel", etiqueta_literal="Abrasion Level",
                       unidad="", uso=_USADA_ABRASION),
        ColumnaDeTabla(id="carga_de_fondo",
                       etiqueta_literal="General Site Characteristics",
                       unidad="", uso=_USADA_ABRASION),
        ColumnaDeTabla(id="pendiente",
                       etiqueta_literal="General Site Characteristics",
                       unidad="", uso=_USADA_ABRASION),
        ColumnaDeTabla(id="velocidad",
                       etiqueta_literal="General Site Characteristics",
                       unidad="ft/s", uso=_USADA_ABRASION),
        ColumnaDeTabla(id="proteccion",
                       etiqueta_literal="Recommended Invert Protection",
                       unidad="", uso=_USADA_ABRASION),
    ),
    filas=(
        FilaDeTabla(
            id="WSDOT_HM.T8-4#no_abrasivo", etiqueta_literal="Non-abrasive",
            valores={
                "nivel": "Non-abrasive",
                "carga_de_fondo": "Little or no bed load",
                "pendiente": "Slope less than 1%",
                "velocidad": "Velocities less than 3 ft/s",
                "proteccion": (
                    "Generally, most pipes may be used under these "
                    "circumstances, if a protective treatment is deemed "
                    "necessary for metal pipes, any of the protective "
                    "treatments specified in Section 8-5.3.1 would be "
                    "adequate.")},
            uso=_USADA_ABRASION),
        FilaDeTabla(
            id="WSDOT_HM.T8-4#poco_abrasivo", etiqueta_literal="Low abrasive",
            valores={
                "nivel": "Low abrasive",
                "carga_de_fondo": "Minor bed loads of sands, silts, and clays",
                "pendiente": "Slopes 1%–2%",
                "velocidad": "Velocities less than 6 ft/s",
                "proteccion": (
                    "For metal pipes, an additional gage thickness may be "
                    "specified if existing pipes in the vicinity show "
                    "susceptibility to abrasion, or any of the protective "
                    "treatments specified in Section 8-5.3.1 would be "
                    "adequate.")},
            uso=_USADA_ABRASION),
        FilaDeTabla(
            id="WSDOT_HM.T8-4#moderadamente_abrasivo",
            etiqueta_literal="Moderately abrasive",
            valores={
                "nivel": "Moderately abrasive",
                "carga_de_fondo": ("Moderate bed loads of sands and gravels, "
                                   "with stone sizes up to about 3 inches"),
                "pendiente": "Slopes 2%–4%",
                "velocidad": "Velocities from 6 to 15 ft/s",
                "proteccion": (
                    "Metal pipe thickness shall be increased one or two "
                    "standard gages. The PEO may want to consider a "
                    "concrete-lined alternative. Concrete pipe and box "
                    "culverts shall be specified with an increased wall "
                    "thickness or an increased concrete compressive "
                    "strength. Thermoplastic pipe may be used without "
                    "additional treatments.")},
            uso=_USADA_ABRASION),
        FilaDeTabla(
            id="WSDOT_HM.T8-4#severamente_abrasivo",
            etiqueta_literal="Severely abrasive",
            valores={
                "nivel": "Severely abrasive",
                "carga_de_fondo": ("Heavy bed loads of sands, gravel, and "
                                   "rocks, with stone sizes up to 12 inches "
                                   "or larger"),
                "pendiente": "Slopes steeper than 4%",
                "velocidad": "Velocities greater than 15 ft/s",
                "proteccion": (
                    "Metal pipe thickness shall be increased at least two "
                    "standard gages, or the pipe invert shall be lined with "
                    "concrete. Box culverts shall be specified with an "
                    "increased wall thickness or an increased concrete "
                    "compressive strength. Sacrificial metal pipe exhibits "
                    "better abrasion characteristics than metal or concrete. "
                    "However, it generally cannot be reinforced to provide "
                    "additional invert protection and shall not be used in "
                    "this condition.")},
            uso=_USADA_ABRASION),
    ),
    alcance=Integra(),
    interpretacion=Interpretacion(
        texto=("El proyecto toma el corte de 15 ft/s (4.572 m/s) entre los "
               "niveles «moderately» y «severely abrasive» como techo de "
               "velocidad de V3 para TMC y HDPE, es decir: toma la velocidad "
               "POR SI SOLA como criterio suficiente para clasificar el "
               "sitio como severamente abrasivo"),
        en_contra=(
            "La tabla clasifica el SITIO por tres caracteristicas (carga de "
            "fondo, pendiente y velocidad), no fija una velocidad maxima "
            "para ningun material.",
            "Para el METAL la tabla no prohibe nada en ningun nivel: "
            "prescribe remedio (mas calibre o solera de concreto), y el "
            "«shall» de aumentar uno o dos calibres ya rige desde 6 ft/s en "
            "el nivel moderado. V3 no sustituye esa proteccion.",
            "La prohibicion del termoplastico en el nivel severo NO esta en "
            "esta tabla sino en el §8-3.3 (WSDOT_HM.8-3.3#SEVERA). La fila "
            "severa de esta edicion no nombra al termoplastico: su ultima "
            "frase habla de «Sacrificial metal pipe», y por su redaccion "
            "(«exhibits better abrasion characteristics than metal or "
            "concrete», la misma que el §3-3.5 aplica al termoplastico) "
            "parece una errata del ejemplar. Es inferencia, no texto: se "
            "transcribe como se imprime.",
            "Los cortes inferiores (3 y 6 ft/s) no entran en ninguna "
            "verificacion del proyecto; el de 6 ft/s (1.829 m/s) es desde "
            "donde la fuente pide mas calibre para el metal.",
        ),
        a_favor=(
            "La nota que introduce la tabla (WSDOT_HM.T8-4) dice que no hace "
            "falta que concurran todos los criterios de un nivel para "
            "asignarlo: clasificar por la velocidad sola es una lectura "
            "conservadora que la fuente admite.",
            "AASHTO LRFD C12.6.9 (AASHTO_LRFD_9.C12.6.9#NIVEL_4) pone el "
            "mismo corte de 15.0 ft/s para el nivel 4 de abrasion de la FHWA.",
        )),
    vistas_de_calculo=("NIVELES_DE_ABRASION",),
)


# ---------------------------------------------------------------------------
# HDS-5 3a ed. (FHWA-HIF-12-026), Apendice B, Table B.1 «Manning's n Values
# for Culverts». Por TEXTO (pag. impresa B.6, PDF 208) y contrastada fila a
# fila sobre la pagina renderizada a escala 1.3. Trece filas.
#
# LA COLUMNA «Manning's n» IMPRIME UN RANGO («0.010-0.011») y aqui va como
# dos columnas, minimo y maximo, con la misma etiqueta literal: la regla de
# doble n del proyecto (v8 §4.1) consume los dos extremos por separado.
# ---------------------------------------------------------------------------
_NO_USADA_TB1 = NoUsada(por_que_no=(
    "el n de este material sale de la Tabla N 09 del Manual de Hidrologia, "
    "que es norma peruana [N] y manda sobre una fuente [C]; la fila se "
    "transcribe porque una tabla podada no deja ver de que se eligieron la "
    "del polietileno y la del marco, y porque su rango sirve de contraste "
    "externo del n peruano"))

_USADA_N_HDPE = Usada(por=("criterios_adoptados['n_manning_hdpe']",))
# --- T-3 (auditoria, H1) --- La fila «Concrete Boxes / Smooth» es la del
# MARCO: la Tabla N 09 no tiene fila de seccion rectangular (vacio verificado,
# §15.3.2 de docs/ruta_familia_c.md), y esta es la fila especifica de la
# MISMA fuente de la que salen la carta (Tabla A.1) y el ke (Tabla C.2) del
# marco. Es el mismo trato que T-4 dio al HDPE.
_USADA_N_CAJON = Usada(por=("criterios_adoptados['n_manning_cajon']",))
_USADA_N_HDPE_Y_CAJON = Usada(por=("criterios_adoptados['n_manning_hdpe']",
                                   "criterios_adoptados['n_manning_cajon']"))

T_HDS5_B1 = _tabla(
    id="HDS5_3ED.TB.1",
    cita_id="HDS5_3ED.TB.1",
    titulo_literal="B.1.  Manning's n Values for Culverts.",
    columnas=(
        ColumnaDeTabla(id="tipo", etiqueta_literal="Type of Culvert",
                       unidad="", uso=_USADA_N_HDPE_Y_CAJON),
        ColumnaDeTabla(id="rugosidad",
                       etiqueta_literal="Roughness or Corrugation",
                       unidad="", uso=_USADA_N_HDPE_Y_CAJON),
        ColumnaDeTabla(id="n_min", etiqueta_literal="Manning's n", unidad="",
                       uso=_USADA_N_HDPE_Y_CAJON),
        ColumnaDeTabla(id="n_max", etiqueta_literal="Manning's n", unidad="",
                       uso=_USADA_N_HDPE_Y_CAJON),
        ColumnaDeTabla(id="referencia", etiqueta_literal="Reference",
                       unidad="",
                       uso=NoUsada(por_que_no=(
                           "bibliografia de la fuente: documenta de que "
                           "ensayo sale cada rango, no entra en el calculo"))),
    ),
    filas=tuple(
        FilaDeTabla(
            id=f"HDS5_3ED.TB.1#{clave}",
            etiqueta_literal=tipo,
            valores={"tipo": tipo, "rugosidad": rugosidad, "n_min": n_min,
                     "n_max": n_max, "referencia": referencia},
            llamadas_a_nota=(("2",) if nota_2 else ()),
            uso=(_USADA_N_HDPE if clave == "polietileno_corrugado_liso"
                 else _USADA_N_CAJON if clave == "concrete_boxes"
                 else _NO_USADA_TB1))
        for clave, tipo, rugosidad, n_min, n_max, referencia, nota_2 in (
            ("concrete_pipe", "Concrete Pipe", "Smooth", 0.010, 0.011,
             "Straub et al. 1960; May et al. 1986; Tullis 1986 & 1991a",
             False),
            ("concrete_boxes", "Concrete Boxes", "Smooth", 0.012, 0.015,
             "FHWA 1961", False),
            ("spiral_rib_metal_pipe", "Spiral Rib Metal Pipe", "Smooth",
             0.012, 0.013, "Tullis 1983 & 1991b", False),
            ("cmp_helicoidal_68x13",
             "Corrugated Metal Pipe (Helical Corrugations)",
             "2-2/3 by 1/2 in 68 by 13 mm", 0.011, 0.023,
             "FHWA 1980; Tullis 1991c", True),
            ("cmp_helicoidal_150x25",
             "Corrugated Metal Pipe (Helical Corrugations)",
             "6 by 1 in 150 by 25 mm", 0.022, 0.025, "FHWA 1980", True),
            ("cmp_anular_68x13",
             "Corrugated Metal Pipe, Pipe-Arch and Box (Annular Corrugations)",
             "2-2/3 by 1/2 in 68 by 13 mm", 0.022, 0.027, "FHWA 1980", True),
            ("cmp_anular_125x25",
             "Corrugated Metal Pipe, Pipe-Arch and Box (Annular Corrugations)",
             "5 by 1 in 125 by 25 mm", 0.025, 0.026, "FHWA 1980", True),
            ("cmp_anular_75x25",
             "Corrugated Metal Pipe, Pipe-Arch and Box (Annular Corrugations)",
             "3 by 1 in 75 by 25 mm", 0.027, 0.028, "FHWA 1980", True),
            ("plancha_estructural_150x50",
             "Corrugated Metal Structural Plate (Annular Corrugations)",
             "6 by 2 in 150 by 50 mm", 0.033, 0.035, "FHWA 1980", True),
            ("plancha_estructural_230x64",
             "Corrugated Metal Structural Plate (Annular Corrugations)",
             "9 by 2-1/2 in 230 by 64 mm", 0.033, 0.037, "FHWA 1980", True),
            ("polietileno_corrugado_liso", "Corrugated Polyethylene",
             "Smooth", 0.009, 0.015,
             "Barfuss & Tullis 1988; Tullis et al. 1990", False),
            ("polietileno_corrugado_corrugado", "Corrugated Polyethylene",
             "Corrugated", 0.018, 0.025, "Clyde 1980; USBR 1985", False),
            ("pvc", "Polyvinyl chloride (PVC)", "Smooth", 0.009, 0.011,
             "Neale and Price 1964; Bishop and Jeppson 1975", False),
        )),
    notas_al_pie=(
        NotaAlPie(marca="1", texto=Verbatim(
            texto=("The Manning's n values indicated in this table were "
                   "obtained in the laboratory and are supported by the "
                   "provided reference. Actual field values for culverts may "
                   "vary depending on the effect of abrasion, corrosion, "
                   "deflection, and joint conditions."),
            pagina_pdf=208)),
        NotaAlPie(marca="2", texto=Verbatim(
            texto="See Figure B.3, Manning's n varies with barrel size.",
            pagina_pdf=208)),
    ),
    alcance=Integra(),
    interpretacion=Interpretacion(
        texto=("El par (minimo, maximo) de la fila «Corrugated Polyethylene "
               "/ Smooth» se toma entero como la doble n del HDPE de "
               "interior liso: 0.015 para capacidad y tirante, 0.009 para "
               "velocidad maxima y socavacion"),
        en_contra=(
            "Son valores de LABORATORIO (nota 1): la fuente advierte que los "
            "de campo pueden variar por abrasion, corrosion, deflexion y "
            "juntas, y no dice hacia donde.",
            "La fila vale para el interior LISO (tuberia Tipo S o D de "
            "M 294). Con interior corrugado (Tipo C) rige la fila siguiente, "
            "0.018-0.025, y usar esta seria gruesamente inseguro en "
            "capacidad.",
            "El rango es mas ancho que el del concreto de la Tabla N 09 "
            "peruana (0.010-0.013), que es el que el proyecto aplicaba por "
            "analogia: baja el n minimo y sube el maximo.",
        )),
)


# ---------------------------------------------------------------------------
# E.050, Figura 3 «Simbologia de Suelos (Referencial)». Por TEXTO (pag. 31).
# Quince simbolos SUCS con su descripcion. NO ES UNA TABLA IMPRESA: es una
# figura con tres columnas (divisiones mayores, simbolo SUCS con su grafico,
# descripcion); se modela como tabla porque el criterio
# 'sucs_fundacion_deficiente' elige simbolos de ella. La columna del simbolo
# GRAFICO (la trama) no se transcribe: no es texto.
# ---------------------------------------------------------------------------
_USADA_SUCS = Usada(por=("criterios_adoptados['sucs_fundacion_deficiente']",))

T_E050_FIG3 = _tabla(
    id="E050.FIG3",
    cita_id="E050.FIG3",
    titulo_literal="Simbología de Suelos (Referencial)",
    columnas=(
        ColumnaDeTabla(id="division", etiqueta_literal="DIVISIONES MAYORES",
                       unidad="",
                       uso=NoUsada(por_que_no=(
                           "agrupa los simbolos; el criterio elige por "
                           "simbolo, no por division"))),
        ColumnaDeTabla(id="simbolo", etiqueta_literal="SUCS", unidad="",
                       uso=_USADA_SUCS),
        ColumnaDeTabla(id="descripcion", etiqueta_literal="DESCRIPCIÓN",
                       unidad="", uso=_USADA_SUCS),
    ),
    filas=tuple(
        FilaDeTabla(
            id=f"E050.FIG3#{simbolo.upper()}",
            etiqueta_literal=simbolo,
            valores={"division": division, "simbolo": simbolo,
                     "descripcion": descripcion},
            uso=_USADA_SUCS)
        for division, simbolo, descripcion in (
            ("SUELOS GRANULARES / GRAVA Y SUELOS GRAVOSOS", "GW",
             "GRAVA BIEN GRADUADA"),
            ("SUELOS GRANULARES / GRAVA Y SUELOS GRAVOSOS", "GP",
             "GRAVA MAL GRADUADA"),
            ("SUELOS GRANULARES / GRAVA Y SUELOS GRAVOSOS", "GM",
             "GRAVA LIMOSA"),
            ("SUELOS GRANULARES / GRAVA Y SUELOS GRAVOSOS", "GC",
             "GRAVA ARCILLOSA"),
            ("SUELOS GRANULARES / ARENA Y SUELOS ARENOSOS", "SW",
             "ARENA BIEN GRADUADA"),
            ("SUELOS GRANULARES / ARENA Y SUELOS ARENOSOS", "SP",
             "ARENA MAL GRADUADA"),
            ("SUELOS GRANULARES / ARENA Y SUELOS ARENOSOS", "SM",
             "ARENA LIMOSA"),
            ("SUELOS GRANULARES / ARENA Y SUELOS ARENOSOS", "SC",
             "ARENA ARCILLOSA"),
            ("SUELOS FINOS / LIMOS Y ARCILLAS (LL < 50)", "ML",
             "LIMO INORGÁNICO DE BAJA PLASTICIDAD"),
            ("SUELOS FINOS / LIMOS Y ARCILLAS (LL < 50)", "CL",
             "ARCILLA INORGÁNICA DE BAJA PLASTICIDAD"),
            ("SUELOS FINOS / LIMOS Y ARCILLAS (LL < 50)", "OL",
             "LIMO ORGÁNICO O ARCILLA ORGÁNICA DE BAJA PLASTICIDAD"),
            ("SUELOS FINOS / LIMOS Y ARCILLAS (LL > 50)", "MH",
             "LIMO INORGÁNICO DE ALTA PLASTICIDAD"),
            ("SUELOS FINOS / LIMOS Y ARCILLAS (LL > 50)", "CH",
             "ARCILLA INORGÁNICA DE ALTA PLASTICIDAD"),
            ("SUELOS FINOS / LIMOS Y ARCILLAS (LL > 50)", "OH",
             "LIMO ORGÁNICO O ARCILLA ORGÁNICA DE ALTA PLASTICIDAD"),
            ("SUELOS ALTAMENTE ORGÁNICOS", "Pt",
             "TURBA Y OTROS SUELOS ALTAMENTE ORGÁNICOS."),
        )),
    alcance=Integra(),
    vistas_de_calculo=("SIMBOLOS_SUCS",),
)



# ===========================================================================
# --- T-1 --- Manual de Hidrologia, cap. III: las cuatro tablas de la
# hidrologia que calcula `MH_hidrologia` (cadena T, 2026-11-11)
# ===========================================================================
# Transcritas por la sesion sobre la pagina renderizada y contrastadas con la
# extraccion de texto. Las cuatro son INTEGRAS.

# --- Tabla Nº 03: valores criticos de Kolmogorov-Smirnov --------------------
# OCHO filas (n = 5, 10, ..., 40) y tres niveles de significancia. La pagina
# no dice que hacer con un n que no este tabulado ni con n > 40: es una
# laguna de la fuente, y como la cierra el proyecto esta escrito en ella.
_USO_T03 = Usada(por=("MH.valor_critico_ks",))

T03 = _tabla(
    id="MC_HHD.T03",
    cita_id="MC_HHD.3.7.2b#T03",
    titulo_literal=("TABLA Nº 03: Valores críticos d para la prueba "
                    "Kolmogorov – Smirnov"),
    columnas=(
        ColumnaDeTabla(id="n", etiqueta_literal="TAMAÑO DE LA MUESTRA",
                       unidad="", uso=_USO_T03),
        ColumnaDeTabla(id="alfa_0_10", etiqueta_literal="α = 0.10",
                       unidad="", uso=_USO_T03),
        ColumnaDeTabla(id="alfa_0_05", etiqueta_literal="α = 0.05",
                       unidad="", uso=_USO_T03),
        ColumnaDeTabla(id="alfa_0_01", etiqueta_literal="α = 0.01",
                       unidad="", uso=_USO_T03),
    ),
    filas=tuple(
        FilaDeTabla(id=f"MC_HHD.T03#n{n}", etiqueta_literal=str(n),
                    valores={"n": n, "alfa_0_10": a10, "alfa_0_05": a05,
                             "alfa_0_01": a01},
                    uso=_USO_T03)
        for n, a10, a05, a01 in (
            (5, 0.51, 0.56, 0.67), (10, 0.37, 0.41, 0.49),
            (15, 0.30, 0.34, 0.40), (20, 0.26, 0.29, 0.35),
            (25, 0.24, 0.26, 0.32), (30, 0.22, 0.24, 0.29),
            (35, 0.20, 0.22, 0.27), (40, 0.19, 0.21, 0.25),
        )),
    fuente_declarada_por_la_tabla="Aparicio, 1999.",
    lagunas=(
        Laguna(
            que_no_cubre=("un tamaño de muestra que no sea uno de los ocho "
                          "tabulados (5, 10, ..., 40), y todo n mayor de 40. "
                          "La pagina no manda interpolar ni da la expresion "
                          "para muestras grandes, y una serie de maximas "
                          "anuales casi nunca tiene un n multiplo de cinco"),
            con_que_regla=("el proyecto NO interpola ni extrapola la tabla: "
                           "calcula el valor critico EXACTO del mismo "
                           "estadistico para el n de la serie (el cuantil "
                           "1 − α de la distribucion bilateral de "
                           "Kolmogorov-Smirnov para muestra finita, "
                           "`scipy.stats.kstwo`), que es una identidad "
                           "matematica y no un valor adoptado. Lo que lo "
                           "autoriza es que ese calculo REPRODUCE las "
                           "veinticuatro celdas impresas a sus dos "
                           "decimales, comprobado celda a celda en "
                           "tests/test_t1_hidrologia.py: la tabla es ese "
                           "cuantil redondeado. En un n tabulado se usa la "
                           "celda impresa"),
            quien_lo_cierra="MH_hidrologia.valor_critico_ks",
            si_nadie_lo_cierra=Efecto.BLOQUEA),
    ),
    alcance=Integra(),
    vistas_de_calculo=("TABLA_03_KS",),
)


# --- Tabla Nº 04: coeficientes de duracion ----------------------------------
# DIECISEIS filas, de 1 a 48 horas. No es de «coeficientes regionales».
_USO_T04 = Usada(por=("MH.coeficiente_de_duracion",))

T04 = _tabla(
    id="MC_HHD.T04",
    cita_id="MC_HHD.3.8.1#T04",
    titulo_literal=("TABLA Nº 04: Coeficientes de duración lluvias entre 48 "
                    "horas y una hora"),
    columnas=(
        ColumnaDeTabla(id="duracion_h",
                       etiqueta_literal="DURACIÓN DE LA PRECIPITACIÓN EN HORAS",
                       unidad="h", uso=_USO_T04),
        ColumnaDeTabla(id="coeficiente", etiqueta_literal="COEFICIENTE",
                       unidad="", uso=_USO_T04),
    ),
    filas=tuple(
        FilaDeTabla(id=f"MC_HHD.T04#h{h}", etiqueta_literal=str(h),
                    valores={"duracion_h": h, "coeficiente": k},
                    uso=_USO_T04)
        for h, k in (
            (1, 0.25), (2, 0.31), (3, 0.38), (4, 0.44), (5, 0.50), (6, 0.56),
            (8, 0.64), (10, 0.73), (12, 0.79), (14, 0.83), (16, 0.87),
            (18, 0.90), (20, 0.93), (22, 0.97), (24, 1.00), (48, 1.32),
        )),
    fuente_declarada_por_la_tabla=("Manual para el Diseño de Carreteras "
                                   "Pavimentadas de Bajo Volumen de Tránsito"),
    lagunas=(
        Laguna(
            que_no_cubre=("las duraciones que no son una de las dieciseis "
                          "tabuladas: la pagina no dice que se interpole "
                          "entre filas"),
            con_que_regla=("interpolacion LINEAL entre las dos filas "
                           "vecinas, que es lectura del proyecto y se "
                           "imprime como tal en el paso. Solo se alcanza si "
                           "el criterio 'relacion_intensidad_duracion' elige "
                           "esta tabla; el valor de archivo es la relacion "
                           "de Dick y Peschke, que no necesita interpolar"),
            quien_lo_cierra="criterios_adoptados['relacion_intensidad_duracion']",
            si_nadie_lo_cierra=Efecto.BLOQUEA),
        Laguna(
            que_no_cubre=("las duraciones MENORES de una hora, que son las "
                          "de casi toda cuenca pequeña y de toda cuneta: la "
                          "tabla empieza en 1 hora y su titulo lo dice"),
            con_que_regla=("ninguna: por debajo de una hora la tabla no se "
                           "extrapola y el calculo se detiene remitiendo a "
                           "la relacion de Dick y Peschke, que es la que el "
                           "mismo numeral nombra para ese caso"),
            # La cierra el MISMO criterio que elige la tabla: con el valor
            # de archivo (Dick y Peschke) esta laguna no se alcanza, y con
            # la tabla elegida y una duracion menor de una hora
            # `MH.coeficiente_de_duracion` se detiene.
            quien_lo_cierra="criterios_adoptados['relacion_intensidad_duracion']",
            si_nadie_lo_cierra=Efecto.BLOQUEA),
    ),
    alcance=Integra(),
    vistas_de_calculo=("TABLA_04_COEFICIENTES_DE_DURACION",),
)


# --- Tabla Nº 05: formulas del tiempo de concentracion ----------------------
# SEIS filas, ENTERA: metodo, formula con sus variables y observaciones. Las
# celdas de formula NO son texto de la pagina sino su lectura en imagen
# escrita en una linea (la extraccion de texto las desordena); las de
# observaciones son el texto de la pagina, recompuesto de sus renglones. La
# frase que cada paso entrecomilla sale de la CITA de su fila, no de aqui.
# --- VE-5 (mh, ficha T1-07) --- Las dos filas que piden iterar con la
# intensidad (Izzard y la onda cinematica) tienen funcion desde VE-5: el punto
# fijo tc <-> I vive en `MH.tiempo_de_concentracion`.

T05 = _tabla(
    id="MC_HHD.T05",
    cita_id="MC_HHD.3.9#T05",
    titulo_literal=("TABLA Nº 05: Fórmulas para el cálculo del tiempo de "
                    "concentración"),
    texto_previo=Verbatim(
        texto=("Las ecuaciones para calcular el tiempo de concentración se "
               "muestran en la Tabla Nº 05."),
        pagina_pdf=42),
    columnas=(
        ColumnaDeTabla(id="metodo", etiqueta_literal="MÉTODO Y FECHA",
                       unidad="", uso=Usada(por=("MH.tiempo_de_concentracion",))),
        ColumnaDeTabla(id="formula",
                       etiqueta_literal="FÓRMULA PARA tc (minutos)",
                       unidad="min",
                       uso=Usada(por=("MH.tc_kirpich_min",
                                      "MH.tc_california_min",
                                      "MH.tc_izzard_min", "MH.tc_faa_min",
                                      "MH.tc_onda_cinematica_min",
                                      "MH.tc_retardo_scs_min"))),
        ColumnaDeTabla(id="observaciones", etiqueta_literal="OBSERVACIONES",
                       unidad="",
                       uso=Usada(por=("MH.poblacion_del_metodo",))),
    ),
    filas=(
        FilaDeTabla(
            id="MC_HHD.T05#kirpich", etiqueta_literal="Kirpich (1940)",
            valores={"metodo": "Kirpich (1940)",
                     "formula": "tc = 0.01947 · L^0.77 · S^-0.385 ; L = "
                                "longitud del canal desde aguas arriba hasta "
                                "la salida, m ; S = pendiente promedio de la "
                                "cuenca, m/m",
                     "observaciones": (
                         "Desarrollada a partir de información del SCS en "
                         "siete cuencas rurales de Tennessee con canales "
                         "bien definidos y pendientes empinadas (3 a 10%); "
                         "para flujo superficial en superficies de concreto "
                         "o asfalto se debe multiplicar tc por 0.4; para "
                         "canales de concreto se debe multiplicar por 0.2; "
                         "no se debe hacer ningún ajuste para flujo "
                         "superficial en suelo descubierto o para flujo en "
                         "cunetas.")},
            uso=Usada(por=("MH.tc_kirpich_min",))),
        FilaDeTabla(
            id="MC_HHD.T05#california_culverts_practice",
            etiqueta_literal="California Culverts Practice (1942)",
            valores={"metodo": "California Culverts Practice (1942)",
                     "formula": "tc = 0.0195 · (L^3 / H)^0.385 ; L = longitud "
                                "del curso de agua más largo, m ; H = "
                                "diferencia de nivel entre la divisoria de "
                                "aguas y la salida, m",
                     "observaciones": (
                         "Esencialmente es la ecuación de Kirpich; "
                         "desarrollada para pequeñas cuencas montañosas en "
                         "California.")},
            uso=Usada(por=("MH.tc_california_min",))),
        FilaDeTabla(
            id="MC_HHD.T05#izzard", etiqueta_literal="Izzard (1946)",
            valores={"metodo": "Izzard (1946)",
                     "formula": "tc = 525 · (0.0000276·i + c) · L^0.33 / "
                                "(S^0.333 · i^0.667) ; i = intensidad de "
                                "lluvia, mm/h ; c = coeficiente de retardo ; "
                                "L = longitud de la trayectoria de flujo, m ; "
                                "S = pendiente de la trayectoria de flujo, m/m",
                     "observaciones": (
                         "Desarrollada experimentalmente en laboratorio por "
                         "el Bureau of Public Roads para flujo superficial "
                         "en caminos y Áreas de céspedes; los valores del "
                         "coeficiente de retardo varían desde 0.0070 para "
                         "pavimentos muy lisos hasta 0.012 para pavimentos "
                         "de concreto y 0.06 para superficies densamente "
                         "cubiertas de pasto; la solución requiere de "
                         "procesos iterativos; el producto de i por L debe "
                         "ser ≤ 3800.")},
            uso=Usada(por=("MH.tc_izzard_min",))),
        FilaDeTabla(
            id="MC_HHD.T05#federal_aviation_administration",
            etiqueta_literal="Federal Aviation Administration (1970)",
            valores={"metodo": "Federal Aviation Administration (1970)",
                     "formula": "tc = 0.7035 · (1.1 − C) · L^0.50 / S^0.333 ; "
                                "C = coeficiente de escorrentía del método "
                                "racional ; L = longitud del flujo "
                                "superficial, m ; S = pendiente de la "
                                "superficie, m/m",
                     "observaciones": (
                         "Desarrollada de información sobre el drenaje de "
                         "aeropuertos recopilada por el Corps of Engineers: "
                         "el método tiene como finalidad el ser usado en "
                         "problemas de drenaje de aeropuertos pero ha sido "
                         "frecuentemente usado para flujo superficial en "
                         "cuencas urbanas.")},
            uso=Usada(por=("MH.tc_faa_min",))),
        FilaDeTabla(
            id="MC_HHD.T05#onda_cinematica",
            etiqueta_literal=("Ecuaciones de onda cinemática Morgali y "
                              "Linsley (1965) Aron y Erborge (1973)"),
            valores={"metodo": "Ecuaciones de onda cinemática",
                     "formula": "tc = 7 · L^0.6 · n^0.6 / (I^0.4 · S^0.3) ; "
                                "L = longitud del flujo superficial, m ; n = "
                                "coeficiente de rugosidad de Manning ; I = "
                                "intensidad de lluvia, mm/h ; S = pendiente "
                                "promedio del terreno, m/m",
                     "observaciones": (
                         "Ecuación para flujo superficial desarrollada a "
                         "partir de análisis de onda cinemática de la "
                         "escorrentía superficial desde superficies "
                         "desarrolladas; el método requiere iteraciones "
                         "debido a que tanto I (Intensidad de lluvia) como "
                         "tc son desconocidos, la superposición de una "
                         "curva de intensidad – duración – frecuencia da "
                         "una solución gráfica directa para tc.")},
            uso=Usada(por=("MH.tc_onda_cinematica_min",))),
        FilaDeTabla(
            id="MC_HHD.T05#retardo_scs",
            etiqueta_literal="Ecuación de retardo SCS (1973)",
            valores={"metodo": "Ecuación de retardo SCS (1973)",
                     "formula": "tc = 0.0136 · L^0.8 · (1000/CN − 9)^0.7 / "
                                "S^0.5 ; L = longitud hidráulica de la "
                                "cuenca (mayor trayectoria de flujo), m ; "
                                "CN = Número de curva SCS ; S = pendiente "
                                "promedio de la cuenca, m/m",
                     "observaciones": (
                         "Ecuación desarrollada por el SCS a partir de "
                         "información de cuencas de uso agrícola; ha sido "
                         "adaptada a pequeñas cuencas urbanas con áreas "
                         "inferiores a 800 Ha; se ha encontrado que "
                         "generalmente es buena cuando el área se encuentra "
                         "completamente pavimentada; para áreas mixtas "
                         "tiene tendencia a la sobreestimación; se aplican "
                         "factores de ajuste para corregir efectos de "
                         "mejoras en canales e impermeabilización de "
                         "superficies; la ecuación supone que tc = 1.67 x "
                         "retardo de la cuenca.")},
            uso=Usada(por=("MH.tc_retardo_scs_min",))),
    ),
    afirmaciones_negativas=(
        AfirmacionNegativa(
            que_no_dice=("la Tabla Nº 05 no lista la formula de Temez. Sus "
                         "seis filas son Kirpich, California Culverts "
                         "Practice, Izzard, Federal Aviation Administration, "
                         "onda cinematica y retardo SCS"),
            ambito_barrido=("la tabla entera, pags. impresas 39 y 40 (PDF 42 "
                            "y 43), en texto y en imagen; y el Manual entero "
                            "por la cadena «mez»: Temez solo aparece en el "
                            "num. 3.12.2.1, pag. impresa 50 (PDF 53)"),
            cita_id="MC_HHD.3.12.2.1#TC"),
        AfirmacionNegativa(
            que_no_dice=("ni la Tabla Nº 05 ni el resto del Manual fijan una "
                         "duracion minima de la lluvia de diseño ni un "
                         "tiempo de concentracion minimo"),
            ambito_barrido=("el Manual entero, 225 paginas, por las cadenas "
                            "«mínim» y «minut» junto a «concentración» y "
                            "«duración»"),
            cita_id="MC_HHD.3.9#T05"),
    ),
    fuente_declarada_por_la_tabla="* SCS   Soil Conservation Service",
    alcance=Integra(),
    vistas_de_calculo=("TC_KIRPICH_SI", "TC_CALIFORNIA_SI", "TC_FAA_SI",
                       "TC_RETARDO_SCS_SI"),
)


# --- Tabla Nº 08: coeficientes de escorrentia del metodo racional -----------
# QUINCE filas (cinco coberturas por tres tipos de suelo) y cinco columnas de
# pendiente del terreno. NO tiene fila de pavimento ni de talud: la que
# describe una superficie pavimentada la elige quien llena el CSV de cuencas.
_USO_T08 = Usada(por=("MH.coeficiente_de_escorrentia",))
_PENDIENTES_T08 = (
    ("pronunciada", "PRONUNCIADA > 50%"),
    ("alta", "ALTA > 20%"),
    ("media", "MEDIA > 5%"),
    ("suave", "SUAVE > 1%"),
    ("despreciable", "DESPRECIABLE < 1%"),
)

T08 = _tabla(
    id="MC_HHD.T08",
    cita_id="MC_HHD.3.12.2#T08",
    titulo_literal="TABLA Nº 08:   Coeficientes de escorrentía método racional",
    encabezados_superiores=("COBERTURA VEGETAL", "TIPO DE SUELO",
                            "PENDIENTE DEL TERRENO"),
    columnas=tuple(
        ColumnaDeTabla(id=clave, etiqueta_literal=rotulo, unidad="",
                       uso=_USO_T08)
        for clave, rotulo in _PENDIENTES_T08),
    filas=tuple(
        FilaDeTabla(
            id=f"MC_HHD.T08#{cobertura}__{suelo}",
            etiqueta_literal=rotulo_suelo,
            jerarquia=(rotulo_cobertura,),
            valores=dict(zip((c for c, _ in _PENDIENTES_T08), celdas)),
            uso=_USO_T08)
        # (clave y rotulo de la cobertura, clave y rotulo del suelo, y las
        # cinco celdas en el orden de la pagina: pronunciada, alta, media,
        # suave, despreciable). Quince filas, leidas de la imagen.
        for cobertura, rotulo_cobertura, suelo, rotulo_suelo, celdas in (
            ("sin_vegetacion", "Sin vegetación", "impermeable", "Impermeable",
             (0.80, 0.75, 0.70, 0.65, 0.60)),
            ("sin_vegetacion", "Sin vegetación", "semipermeable", "Semipermeable",
             (0.70, 0.65, 0.60, 0.55, 0.50)),
            ("sin_vegetacion", "Sin vegetación", "permeable", "Permeable",
             (0.50, 0.45, 0.40, 0.35, 0.30)),
            ("cultivos", "Cultivos", "impermeable", "Impermeable",
             (0.70, 0.65, 0.60, 0.55, 0.50)),
            ("cultivos", "Cultivos", "semipermeable", "Semipermeable",
             (0.60, 0.55, 0.50, 0.45, 0.40)),
            ("cultivos", "Cultivos", "permeable", "Permeable",
             (0.40, 0.35, 0.30, 0.25, 0.20)),
            ("pastos_vegetacion_ligera", "Pastos, vegetación ligera",
             "impermeable", "Impermeable", (0.65, 0.60, 0.55, 0.50, 0.45)),
            ("pastos_vegetacion_ligera", "Pastos, vegetación ligera",
             "semipermeable", "Semipermeable", (0.55, 0.50, 0.45, 0.40, 0.35)),
            ("pastos_vegetacion_ligera", "Pastos, vegetación ligera",
             "permeable", "Permeable", (0.35, 0.30, 0.25, 0.20, 0.15)),
            ("hierba_grama", "Hierba, grama", "impermeable", "Impermeable",
             (0.60, 0.55, 0.50, 0.45, 0.40)),
            ("hierba_grama", "Hierba, grama", "semipermeable", "Semipermeable",
             (0.50, 0.45, 0.40, 0.35, 0.30)),
            ("hierba_grama", "Hierba, grama", "permeable", "Permeable",
             (0.30, 0.25, 0.20, 0.15, 0.10)),
            ("bosques_densa_vegetacion", "Bosques, densa vegetación",
             "impermeable", "Impermeable", (0.55, 0.50, 0.45, 0.40, 0.35)),
            ("bosques_densa_vegetacion", "Bosques, densa vegetación",
             "semipermeable", "Semipermeable", (0.45, 0.40, 0.35, 0.30, 0.25)),
            ("bosques_densa_vegetacion", "Bosques, densa vegetación",
             "permeable", "Permeable", (0.25, 0.20, 0.15, 0.10, 0.05)),
        )),
    lagunas=(
        Laguna(
            que_no_cubre=("una pendiente del terreno de EXACTAMENTE 1 %: la "
                          "columna «SUAVE» se rotula «> 1%» y la "
                          "«DESPRECIABLE» «< 1%», las dos con desigualdad "
                          "estricta. Las otras tres fronteras (5, 20 y 50 %) "
                          "si quedan cubiertas: «> 5%» deja el 5 % exacto en "
                          "la columna anterior"),
            con_que_regla=("el proyecto lee la columna «SUAVE», que es la de "
                           "mayor coeficiente y por tanto el lado "
                           "conservador (mas caudal), y el paso lo imprime"),
            quien_lo_cierra="MH_hidrologia.clase_de_pendiente",
            si_nadie_lo_cierra=Efecto.BLOQUEA),
    ),
    afirmaciones_negativas=(
        AfirmacionNegativa(
            que_no_dice=("la Tabla Nº 08 no tiene fila de pavimento, de "
                         "plataforma ni de talud de terraplen: sus cinco "
                         "coberturas son Sin vegetación, Cultivos, Pastos y "
                         "vegetación ligera, Hierba y grama, y Bosques y "
                         "densa vegetación"),
            ambito_barrido=("la tabla entera, pag. impresa 50 (PDF 53), en "
                            "texto y en imagen; y el num. 4.1.2.1 b) «Caudal "
                            "Q de aporte» (pag. impresa 177), que pide el "
                            "«Coeficiente de escurrimiento de la cuenca» sin "
                            "dar tabla propia para la plataforma"),
            cita_id="MC_HHD.3.12.2#T08"),
    ),
    interpretacion=Interpretacion(
        texto=("La columna se elige con la pendiente del TERRENO de la "
               "cuenca, que el CSV de cuencas trae en la columna obligatoria "
               "`S_terreno`. El programa NO entra a la tabla con la "
               "pendiente del cauce (`S_cauce_cuenca`): son dos magnitudes "
               "y la una no rellena a la otra."),
        en_contra=(
            "pide al estudio hidrologico un dato mas por cuenca: una cuenca "
            "sin pendiente media del terreno medida no se calcula, aunque "
            "su cauce si tenga pendiente",
        ),
        a_favor=(
            "la tabla dice «PENDIENTE DEL TERRENO» y no «del cauce»",
            "la pendiente del cauce principal es, en general, MENOR que la "
            "pendiente media del terreno de su cuenca: leer la tabla con "
            "ella puede caer una columna a la derecha y dar un coeficiente "
            "menor, que es el lado NO conservador. Hasta la auditoria de "
            "T-1 el programa hacia eso cuando la celda iba vacia",
        )),
    alcance=Integra(),
    vistas_de_calculo=("TABLA_08_COEFICIENTE_DE_ESCORRENTIA",
                       "TABLA_08_PENDIENTES"),
)


# --- WSDOT Hydraulics Manual, Table 2-2: coeficientes de escorrentia --------
# [C], no norma peruana: cubre el vacio de la Tabla N 08, que no tiene fila
# de pavimento ni de talud. VEINTISEIS filas por tres columnas, ENTERA. El
# calculo consume cuatro filas, las de la plataforma de una carretera, y las
# cuatro valen lo mismo en las tres columnas. Son coeficientes de 10 AÑOS de
# periodo de retorno: el incremento por frecuencia esta en su cita.
_NO_USADA_T2_2 = NoUsada(por_que_no=(
    "la cobertura de una cuenca natural la da la Tabla Nº 08 del Manual "
    "peruano, que es [N]; de esta tabla el proyecto toma SOLO las "
    "superficies de la plataforma vial que aquella no tiene"))
_USO_T2_2 = Usada(por=("MH.coeficiente_de_superficie_vial",))
_FILAS_VIALES_T2_2 = {"pavement_and_roofs": "pavimento",
                      "earth_shoulders": "berma_de_tierra",
                      "side_slopes_earth": "talud_de_tierra",
                      "side_slopes_turf": "talud_con_cesped"}

T_WSDOT_2_2 = _tabla(
    id="WSDOT_HM.T2-2",
    cita_id="WSDOT_HM.2-6.2#T2-2",
    titulo_literal=("Runoff Coefficients for the Rational Method: 10-Year "
                    "Return Frequency"),
    columnas=(
        ColumnaDeTabla(id="flat", etiqueta_literal="Flat", unidad="",
                       uso=_USO_T2_2),
        ColumnaDeTabla(id="rolling", etiqueta_literal="Rolling (2%–10%)",
                       unidad="", uso=_USO_T2_2),
        ColumnaDeTabla(id="hilly", etiqueta_literal="Hilly (Over 10%)",
                       unidad="", uso=_USO_T2_2),
    ),
    filas=tuple(
        FilaDeTabla(
            id=f"WSDOT_HM.T2-2#{_FILAS_VIALES_T2_2.get(clave, clave)}",
            etiqueta_literal=rotulo,
            valores={"flat": flat, "rolling": rolling, "hilly": hilly},
            uso=_USO_T2_2 if clave in _FILAS_VIALES_T2_2 else _NO_USADA_T2_2)
        for clave, rotulo, flat, rolling, hilly in (
            ("pavement_and_roofs", "Pavement and roofs", 0.90, 0.90, 0.90),
            ("earth_shoulders", "Earth shoulders", 0.50, 0.50, 0.50),
            ("drives_and_walks", "Drives and walks", 0.75, 0.80, 0.85),
            ("gravel_pavement", "Gravel pavement", 0.50, 0.55, 0.60),
            ("city_business_areas", "City business areas", 0.80, 0.85, 0.85),
            ("suburban_residential", "Suburban residential", 0.25, 0.35, 0.40),
            ("single_family_residential", "Single-family residential",
             0.30, 0.40, 0.50),
            ("multi_units_detached", "Multi units, detached", 0.40, 0.50, 0.60),
            ("multi_units_attached", "Multi units, attached", 0.60, 0.65, 0.70),
            ("lawns_very_sandy_soil", "Lawns, very sandy soil", 0.05, 0.07, 0.10),
            ("lawns_sandy_soil", "Lawns, sandy soil", 0.10, 0.15, 0.20),
            ("lawns_heavy_soil", "Lawns, heavy soil", 0.17, 0.22, 0.35),
            ("grass_shoulders", "Grass shoulders", 0.25, 0.25, 0.25),
            ("side_slopes_earth", "Side slopes, earth", 0.60, 0.60, 0.60),
            ("side_slopes_turf", "Side slopes, turf", 0.30, 0.30, 0.30),
            ("median_areas_turf", "Median areas, turf", 0.25, 0.30, 0.30),
            ("cultivated_land_clay_and_loam", "Cultivated land, clay, and loam",
             0.50, 0.55, 0.60),
            ("cultivated_land_sand_and_gravel",
             "Cultivated land, sand, and gravel", 0.25, 0.30, 0.35),
            ("industrial_areas_light", "Industrial areas, light", 0.50, 0.70, 0.80),
            ("industrial_areas_heavy", "Industrial areas, heavy", 0.60, 0.80, 0.90),
            ("parks_and_cemeteries", "Parks and cemeteries", 0.10, 0.15, 0.25),
            ("playgrounds", "Playgrounds", 0.20, 0.25, 0.30),
            ("woodland_and_forests", "Woodland and forests", 0.10, 0.15, 0.20),
            ("meadows_and_pasture_land", "Meadows and pasture land",
             0.25, 0.30, 0.35),
            ("pasture_with_frozen_ground", "Pasture with frozen ground",
             0.40, 0.45, 0.50),
            ("unimproved_areas", "Unimproved areas", 0.10, 0.20, 0.30),
        )),
    lagunas=(
        Laguna(
            que_no_cubre=("un periodo de retorno que no sea 10, 25, 50 o 100 "
                          "años: la fuente da el incremento del coeficiente "
                          "para esos tres (10, 20 y 25 %) y no dice que "
                          "hacer entre ellos ni por encima de 100"),
            con_que_regla=("el proyecto toma el incremento de la frecuencia "
                           "tabulada inmediatamente MAYOR o igual, que es el "
                           "lado conservador porque el incremento crece con "
                           "el periodo de retorno, y el paso lo imprime; por "
                           "encima de 100 años no hay frecuencia mayor que "
                           "tomar y el calculo se detiene como metodo no "
                           "evaluable"),
            quien_lo_cierra="criterios_adoptados['coeficiente_escorrentia_superficie_vial']",
            si_nadie_lo_cierra=Efecto.BLOQUEA),
    ),
    alcance=Integra(),
    vistas_de_calculo=("coeficiente_escorrentia_superficie_vial",),
)


# ===========================================================================
# --- T-8 --- Manual de Hidrologia — Tabla Nº 11, velocidades maximas
# admisibles en canales no revestidos (pag. impresa 77, PDF 80)
# ===========================================================================
# La tabla que el Manual pone inmediatamente despues de exigir que la
# velocidad de SALIDA de la alcantarilla se limite «a fin de evitar procesos
# de socavación del cauce aguas abajo» (cita MC_HHD.4.1.1.3.6#V_SALIDA). Es
# la hermana de la Tabla Nº 10 --aquella acota la velocidad DENTRO del
# conducto revestido, esta la del cauce sin revestir-- y hasta T-8 no estaba
# transcrita. Leida por texto y por imagen: trece filas de terreno y dos
# columnas de valores. Seis filas cuelgan del encabezado «Material graduado
# (no coloidal)», que no lleva valores; su clave lleva el prefijo
# `graduado_` porque «Grava» a secas, sin el grupo, se confunde con la fila
# «Grava fina» de arriba.
#
# CUAL FILA Y CUAL COLUMNA APLICAN A UN CRUCE no lo decide el proyecto: el
# tipo de terreno del cauce es un dato de sitio por punto
# (`tipo_terreno_receptor`, `tipo_terreno_entrada`) y el regimen del flujo
# tambien (`regimen_flujo_descarga`). Sin ellos la comparacion no se hace.
_USO_T11 = Usada(por=("M6.velocidad_admisible_del_cauce",))

T11 = _tabla(
    id="MC_HHD.T11",
    cita_id="MC_HHD.4.1.1.3.6#T11",
    titulo_literal=("TABLA  Nº  11:   Velocidades  máximas  admisibles (m/s) "
                    "en canales no revestidos"),
    texto_previo=Verbatim(
        texto=("A continuación, se presenta una tabla con valores máximos "
               "admisibles de velocidades de flujo según el tipo de material "
               "donde se desplaza."),
        pagina_pdf=80),
    columnas=(
        ColumnaDeTabla(id="terreno", etiqueta_literal="TIPO DE TERRENO",
                       unidad="", uso=_USO_T11),
        ColumnaDeTabla(id="intermitente",
                       etiqueta_literal="FLUJO  INTERMITENTE (M/S)",
                       unidad="m/s", uso=_USO_T11),
        ColumnaDeTabla(id="permanente",
                       etiqueta_literal="FLUJO  PERMANENTE (M/S)",
                       unidad="m/s", uso=_USO_T11),
    ),
    filas=(
        FilaDeTabla(
            id="MC_HHD.T11#arena_fina_no_coloidal",
            etiqueta_literal="Arena fina (no coloidal)",
            valores={"intermitente": 0.75, "permanente": 0.75},
            uso=_USO_T11),
        FilaDeTabla(
            id="MC_HHD.T11#arcilla_arenosa_no_coloidal",
            etiqueta_literal="Arcilla arenosa (no coloidal)",
            valores={"intermitente": 0.75, "permanente": 0.75},
            uso=_USO_T11),
        FilaDeTabla(
            id="MC_HHD.T11#arcilla_limosa_no_coloidal",
            etiqueta_literal="Arcilla limosa (no coloidal)",
            valores={"intermitente": 0.90, "permanente": 0.90},
            uso=_USO_T11),
        FilaDeTabla(
            id="MC_HHD.T11#arcilla_fina",
            etiqueta_literal="Arcilla fina",
            valores={"intermitente": 1.00, "permanente": 1.00},
            uso=_USO_T11),
        FilaDeTabla(
            id="MC_HHD.T11#ceniza_volcanica",
            etiqueta_literal="Ceniza volcánica",
            valores={"intermitente": 1.20, "permanente": 1.00},
            uso=_USO_T11),
        FilaDeTabla(
            id="MC_HHD.T11#grava_fina",
            etiqueta_literal="Grava fina",
            valores={"intermitente": 1.50, "permanente": 1.20},
            uso=_USO_T11),
        FilaDeTabla(
            id="MC_HHD.T11#arcilla_dura_coloidal",
            etiqueta_literal="Arcilla dura (coloidal)",
            valores={"intermitente": 1.80, "permanente": 1.40},
            uso=_USO_T11),
        FilaDeTabla(
            id="MC_HHD.T11#graduado_arcilla_a_grava",
            jerarquia=("Material graduado (no coloidal)",),
            etiqueta_literal="Desde arcilla a grava",
            valores={"intermitente": 2.00, "permanente": 1.50},
            uso=_USO_T11),
        FilaDeTabla(
            id="MC_HHD.T11#graduado_limo_a_grava",
            jerarquia=("Material graduado (no coloidal)",),
            etiqueta_literal="Desde limo a grava",
            valores={"intermitente": 2.10, "permanente": 1.70},
            uso=_USO_T11),
        FilaDeTabla(
            id="MC_HHD.T11#graduado_grava",
            jerarquia=("Material graduado (no coloidal)",),
            etiqueta_literal="Grava",
            valores={"intermitente": 2.30, "permanente": 1.80},
            uso=_USO_T11),
        FilaDeTabla(
            id="MC_HHD.T11#graduado_grava_gruesa",
            jerarquia=("Material graduado (no coloidal)",),
            etiqueta_literal="Grava gruesa",
            valores={"intermitente": 2.40, "permanente": 2.00},
            uso=_USO_T11),
        FilaDeTabla(
            id="MC_HHD.T11#graduado_grava_a_piedras_menor_15cm",
            jerarquia=("Material graduado (no coloidal)",),
            etiqueta_literal="Desde grava a piedras (< 15 cm)",
            valores={"intermitente": 2.70, "permanente": 2.10},
            uso=_USO_T11),
        FilaDeTabla(
            id="MC_HHD.T11#graduado_grava_a_piedras_mayor_20cm",
            jerarquia=("Material graduado (no coloidal)",),
            etiqueta_literal="Desde grava a piedras (> 20 cm)",
            valores={"intermitente": 3.00, "permanente": 2.40},
            uso=_USO_T11),
    ),
    fuente_declarada_por_la_tabla="Manual de Carreteras de California",
    alcance=Integra(),
    vistas_de_calculo=("V_MAX_NO_REVESTIDOS",),
)


# ===========================================================================
# --- T-9 --- Manual de Hidrologia — Tablas Nº 32, 33 y 34 de las cunetas
# (num. 4.1.2.1 a) y c), pags. impresas 175 y 178, PDF 178 y 181)
# ===========================================================================
# Las tres tablas con que la Fase 10 calcula la capacidad de la cuneta y la
# ventana de su seccion. Leidas por texto y por imagen. CUAL FILA aplica a una
# obra no lo decide la tabla: la de la 32 y la 33 la elige el criterio
# 'revestimiento_cuneta' [A], el extremo de la 33 'lectura_velocidad_limite_
# cuneta' [A], y la 34 da los MINIMOS dentro de los que el proyectista declara
# 'seccion_cuneta' [A] (ninguna fila se adopta: la region pluvial y la
# seccion son del trazo).
_USO_T32 = Usada(por=("M10.capacidad_cuneta",))
_USO_T33 = Usada(por=("M10.capacidad_cuneta",))

T32 = _tabla(
    id="MC_HHD.T32",
    cita_id="MC_HHD.4.1.2.1#T32",
    titulo_literal="TABLA  Nº  32:  Valores de K más usados",
    texto_previo=Verbatim(
        texto=("También se utiliza el Coeficiente de Strickler (K) cuya "
               "expresión es (1/n) (Ver Tabla Nº 32)"),
        pagina_pdf=178),
    columnas=(
        ColumnaDeTabla(id="cuneta", etiqueta_literal="Cunetas", unidad="",
                       uso=_USO_T32),
        ColumnaDeTabla(id="K", etiqueta_literal="K", unidad="m^(1/3)/s",
                       uso=_USO_T32),
    ),
    filas=(
        FilaDeTabla(id="MC_HHD.T32#excavada_en_terreno",
                    etiqueta_literal="Cunetas excavadas en el terreno",
                    valores={"K": 33}, uso=_USO_T32),
        FilaDeTabla(id="MC_HHD.T32#en_roca",
                    etiqueta_literal="Cunetas en roca",
                    valores={"K": 25}, uso=_USO_T32),
        FilaDeTabla(id="MC_HHD.T32#de_concreto",
                    etiqueta_literal="Cunetas de concreto",
                    valores={"K": 67}, uso=_USO_T32),
    ),
    fuente_declarada_por_la_tabla="Ingeniería Vial I de Hugo Morales Sosa",
    alcance=Integra(),
    vistas_de_calculo=("CUNETA_STRICKLER_T32",),
)

T33 = _tabla(
    id="MC_HHD.T33",
    cita_id="MC_HHD.4.1.2.1#T33",
    titulo_literal="TABLA Nº  33: Velocidades límites admisibles",
    columnas=(
        ColumnaDeTabla(id="superficie", etiqueta_literal="TIPO DE SUPERFICIE",
                       unidad="", uso=_USO_T33),
        ColumnaDeTabla(id="velocidad",
                       etiqueta_literal="VELOCIDAD LÍMITE ADMISIBLE (M/S)",
                       unidad="m/s", uso=_USO_T33),
    ),
    filas=tuple(
        FilaDeTabla(
            id=f"MC_HHD.T33#{clave}", etiqueta_literal=rotulo,
            valores={"velocidad": ConjuntoDeMaximos(
                valores=valores, unidad="m/s",
                cita_id="MC_HHD.4.1.2.1#T33",
                que_pasa_fuera=QuePasaFuera.INCUMPLE_LA_NORMA)},
            llamadas_a_nota=llamadas, uso=_USO_T33)
        for clave, rotulo, valores, llamadas in (
            ("arena_fina_o_limo",
             "Arena fina o limo (poca o ninguna arcilla)", (0.20, 0.60), ()),
            ("arena_arcillosa_dura_margas_duras",
             "Arena arcillosa dura, margas duras", (0.60, 0.90), ()),
            ("terreno_parcialmente_cubierto_de_vegetacion",
             "Terreno parcialmente cubierto de vegetación", (0.60, 1.20), ()),
            ("arcilla_grava_pizarras_blandas_con_cubierta_vegetal",
             "Arcilla grava, pizarras blandas con cubierta vegetal",
             (1.20, 1.50), ()),
            ("hierba", "Hierba", (1.20, 1.80), ()),
            ("conglomerado_pizarras_duras_rocas_blandas",
             "Conglomerado, pizarras duras, rocas blandas", (1.40, 2.40), ()),
            ("mamposteria_rocas_duras", "Mampostería, rocas duras",
             (3.00, 4.50), ("*",)),
            ("concreto", "Concreto", (4.50, 6.00), ("*",)),
        )),
    notas_al_pie=(
        NotaAlPie(marca="*", texto=Verbatim(
            texto="* Para flujos de muy corta duración", pagina_pdf=178)),
    ),
    fuente_declarada_por_la_tabla=("Manual de Diseño de Carreteras "
                                   "Pavimentadas de Bajo Volumen de "
                                   "Tránsito-MTC"),
    alcance=Integra(),
    vistas_de_calculo=("CUNETA_VELOCIDAD_LIMITE_T33",),
)

T34 = _tabla(
    id="MC_HHD.T34",
    cita_id="MC_HHD.4.1.2.1c#T34",
    titulo_literal="TABLA  Nº  34:  Dimensiones  mínimas",
    texto_previo=Verbatim(
        texto=("Las dimensiones serán fijadas de acuerdo a las condiciones "
               "pluviales. De elegir la sección triangular, las dimensiones "
               "mínimas serán las indicadas en la Tabla Nº 34."),
        pagina_pdf=180),
    columnas=(
        ColumnaDeTabla(id="region", etiqueta_literal="REGIÓN", unidad="",
                       uso=Usada(por=("criterios_adoptados['seccion_cuneta']",))),
        ColumnaDeTabla(id="profundidad_m",
                       etiqueta_literal="PROFUNDIDAD (D) (M)", unidad="m",
                       uso=Usada(por=("criterios_adoptados['seccion_cuneta']",))),
        ColumnaDeTabla(id="ancho_m", etiqueta_literal="ANCHO (A) (M)",
                       unidad="m",
                       uso=Usada(por=("criterios_adoptados['seccion_cuneta']",))),
    ),
    filas=(
        FilaDeTabla(id="MC_HHD.T34#seca", etiqueta_literal="Seca (<400 mm/año)",
                    valores={"profundidad_m": 0.20, "ancho_m": 0.50},
                    uso=Usada(por=("criterios_adoptados['seccion_cuneta']",))),
        FilaDeTabla(id="MC_HHD.T34#lluviosa",
                    etiqueta_literal="Lluviosa (De 400 a <1600 mm/año)",
                    valores={"profundidad_m": 0.30, "ancho_m": 0.75},
                    uso=Usada(por=("criterios_adoptados['seccion_cuneta']",))),
        FilaDeTabla(id="MC_HHD.T34#muy_lluviosa_1600_3000",
                    etiqueta_literal="Muy lluviosa (De 1600 a <3000 mm/año)",
                    valores={"profundidad_m": 0.40, "ancho_m": 1.20},
                    uso=Usada(por=("criterios_adoptados['seccion_cuneta']",))),
        FilaDeTabla(id="MC_HHD.T34#muy_lluviosa_mas_de_3000",
                    etiqueta_literal="Muy lluviosa (>3000 mm/año)",
                    valores={"profundidad_m": 0.30, "ancho_m": 1.20},
                    llamadas_a_nota=("*",),
                    # VE-5 (catlic, T9-01): minimo de la seccion TRAPEZOIDAL
                    # (nota *), contra el que M10 contrasta una cuneta
                    # declarada con fondo.
                    uso=Usada(por=("M10.capacidad_cuneta",))),
    ),
    notas_al_pie=(
        NotaAlPie(marca="*", texto=Verbatim(
            texto="* Sección Trapezoidal con un ancho mínimo de fondo de 0.30",
            pagina_pdf=181)),
    ),
    fuente_declarada_por_la_tabla=("Manual de Diseño de Carreteras "
                                   "Pavimentadas de Bajo Volumen de "
                                   "Tránsito-MTC"),
    alcance=Integra(),
    vistas_de_calculo=("CUNETA_DIMENSIONES_MINIMAS_T34",),
)


# ===========================================================================
# HEC-14 — Figuras 3.3 y 3.4, tirante de borde a la salida (T8-08)
# ===========================================================================
# SON FIGURAS, NO TABLAS, y se transcriben como tabla porque es la forma que
# el registro sabe llevar: una FILA por curva de la familia (su rotulo es el
# que la figura imprime junto a la curva) y una COLUMNA por linea vertical de
# la reticula (TW/D = 0, 0.1, ..., 1.0, el rotulo del eje). La celda es el
# yo/D en que la curva corta esa linea, LEIDO POR IMAGEN: como se leyo, con
# que tolerancia y que hacer con los trazos discontinuos lo dice la nota de
# la cita de cada figura (`HEC14.F3.3`, `HEC14.F3.4`). Lo que la figura da
# entre dos lineas de la reticula y entre dos curvas lo interpola M4
# (`M4.tirante_de_borde`, lineal en las dos direcciones): es la lectura del
# proyecto de una familia de curvas, declarada en el paso 4.3b.
#
# CELDA VACIA = la curva no esta dibujada en esa columna (`NO_IMPRESO`): sale
# por el techo yo/D = 1.0, o arranca a la derecha de TW/D = 0 (la 3.0 de la
# Figura 3.3 y la recta 0.0 de las dos). No es un cero.
_TW_SOBRE_D_RETICULA = ("0", "0.1", "0.2", "0.3", "0.4", "0.5", "0.6",
                        "0.7", "0.8", "0.9", "1.0")
_USO_BORDE = Usada(por=("M4.tirante_de_borde",))
_NI = CeldaSinValor.NO_IMPRESO


def _columnas_borde(rotulo_familia: str) -> tuple:
    return (ColumnaDeTabla(id="curva", etiqueta_literal=rotulo_familia,
                           unidad="-", uso=_USO_BORDE),
            *(ColumnaDeTabla(id="tw_" + x.replace(".", "_"),
                             etiqueta_literal=x, unidad="TW/D",
                             uso=_USO_BORDE)
              for x in _TW_SOBRE_D_RETICULA))


def _filas_borde(tabla: str, curvas: tuple) -> tuple:
    filas = []
    for rotulo, q, celdas in curvas:
        valores = {"curva": q}
        for x, celda in zip(_TW_SOBRE_D_RETICULA, celdas):
            valores["tw_" + x.replace(".", "_")] = celda
        filas.append(FilaDeTabla(
            id=f"{tabla}#q_{str(q).replace('.', '_')}",
            etiqueta_literal=rotulo, valores=valores, uso=_USO_BORDE))
    return tuple(filas)


T_HEC14_F3_3 = _tabla(
    id="HEC14.F3_3",
    cita_id="HEC14.F3.3",
    titulo_literal=("Figure 3.3. Dimensionless Rating Curves for the Outlets "
                    "of Rectangular Culverts on Horizontal and Mild Slopes "
                    "(Simons, 1970)"),
    columnas=_columnas_borde("KuQ/(BD3/2)"),
    # (rotulo impreso junto a la curva, valor de la curva, yo/D en TW/D = 0
    # ... 1.0). La recta de 45 grados (curva 0.0) y las curvas que ya se
    # confundieron con ella llevan el valor de la recta en la columna.
    filas=_filas_borde("HEC14.F3_3", (
        ("KuQ/(BD3/2)=0.0", 0.0, (_NI, 0.087, 0.189, 0.291, 0.392, 0.493, 0.595, 0.698, 0.800, 0.900, 1.000)),
        ("0.5", 0.5, (0.150, 0.158, 0.189, 0.291, 0.392, 0.493, 0.595, 0.698, 0.800, 0.900, 1.000)),
        ("1.0", 1.0, (0.239, 0.248, 0.251, 0.291, 0.392, 0.493, 0.595, 0.698, 0.800, 0.900, 1.000)),
        ("1.5", 1.5, (0.322, 0.330, 0.335, 0.343, 0.392, 0.493, 0.595, 0.698, 0.800, 0.900, 1.000)),
        ("2.0", 2.0, (0.382, 0.389, 0.396, 0.401, 0.420, 0.493, 0.595, 0.698, 0.800, 0.900, 1.000)),
        ("2.5", 2.5, (0.442, 0.447, 0.457, 0.461, 0.473, 0.499, 0.595, 0.698, 0.800, 0.900, 1.000)),
        ("3.0", 3.0, (_NI, 0.505, 0.514, 0.520, 0.527, 0.542, 0.595, 0.698, 0.800, 0.900, 1.000)),
        ("3.5", 3.5, (0.550, 0.562, 0.570, 0.577, 0.582, 0.592, 0.624, 0.698, 0.800, 0.900, 1.000)),
        ("4.0", 4.0, (0.607, 0.614, 0.622, 0.628, 0.634, 0.642, 0.655, 0.700, 0.800, 0.900, 1.000)),
        ("KuQ/(BD3/2)= 5.0", 5.0, (0.703, 0.712, 0.719, 0.726, 0.730, 0.737, 0.750, 0.789, 0.891, 0.990, _NI)),
        ("6.0", 6.0, (0.795, 0.804, 0.813, 0.820, 0.824, 0.828, 0.839, 0.887, 0.979, _NI, _NI)),
        ("7.0", 7.0, (0.882, 0.891, 0.898, 0.903, 0.910, 0.914, 0.933, _NI, _NI, _NI, _NI)),
        ("8.0", 8.0, (0.964, 0.971, 0.976, 0.989, _NI, _NI, _NI, _NI, _NI, _NI, _NI)),
    )),
    alcance=Integra(),
    vistas_de_calculo=("HEC14_BORDE_RECTANGULAR", "HEC14_BORDE_TW_SOBRE_D"),
)

T_HEC14_F3_4 = _tabla(
    id="HEC14.F3_4",
    cita_id="HEC14.F3.4",
    titulo_literal=("Figure 3.4. Dimensionless Rating Curves for the Outlets "
                    "of Circular Culverts on Horizontal and Mild Slopes "
                    "(Simons, 1970)"),
    columnas=_columnas_borde("KuQ/D2.5"),
    filas=_filas_borde("HEC14.F3_4", (
        ("0.0 =KuQ/D2.5", 0.0, (_NI, 0.087, 0.188, 0.289, 0.395, 0.492, 0.594, 0.690, 0.795, 0.894, 1.000)),
        ("0.5", 0.5, (0.224, 0.229, 0.248, 0.290, 0.395, 0.492, 0.594, 0.690, 0.795, 0.894, 1.000)),
        ("1.0", 1.0, (0.322, 0.327, 0.338, 0.361, 0.404, 0.492, 0.594, 0.690, 0.795, 0.894, 1.000)),
        ("1.5", 1.5, (0.400, 0.400, 0.408, 0.425, 0.455, 0.502, 0.594, 0.690, 0.795, 0.894, 1.000)),
        ("2.0", 2.0, (0.466, 0.472, 0.480, 0.491, 0.511, 0.545, 0.600, 0.690, 0.795, 0.894, 1.000)),
        ("2.5", 2.5, (0.520, 0.524, 0.531, 0.542, 0.559, 0.585, 0.628, 0.690, 0.795, 0.894, 1.000)),
        ("3.0", 3.0, (0.570, 0.574, 0.580, 0.589, 0.604, 0.627, 0.666, 0.711, 0.795, 0.894, 1.000)),
        ("3.5", 3.5, (0.612, 0.618, 0.624, 0.634, 0.646, 0.668, 0.698, 0.740, 0.797, 0.894, 1.000)),
        ("4.0", 4.0, (0.650, 0.656, 0.662, 0.672, 0.686, 0.707, 0.735, 0.776, 0.840, 0.935, _NI)),
        ("4.5", 4.5, (0.734, 0.738, 0.743, 0.752, 0.766, 0.786, 0.821, 0.873, 0.951, _NI, _NI)),
        ("5.0", 5.0, (0.814, 0.817, 0.824, 0.832, 0.845, 0.868, 0.906, 0.971, _NI, _NI, _NI)),
        ("KuQ/D2.5= 5.5", 5.5, (0.894, 0.896, 0.902, 0.912, 0.928, 0.947, 0.990, _NI, _NI, _NI, _NI)),
        ("6.0", 6.0, (0.973, 0.977, 0.985, 0.995, _NI, _NI, _NI, _NI, _NI, _NI, _NI)),
    )),
    alcance=Integra(),
    vistas_de_calculo=("HEC14_BORDE_CIRCULAR", "HEC14_BORDE_TW_SOBRE_D"),
)


TABLAS: Dict[str, TablaNormativa] = {t.id: t for t in _TODAS}
