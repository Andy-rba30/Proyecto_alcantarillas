"""
datos_sitio.py
==============
Datos de sitio `[S]`: hechos de ESTE emplazamiento, validos para TODO el
corredor, obtenidos con un procedimiento normativo real aplicado a las
coordenadas o condiciones de este proyecto.

Que es la etiqueta [S]
----------------------
    [S]  Dato de sitio. Obtenido mediante un procedimiento normativo real
         (mapa, ensayo, medicion de campo) aplicado a las coordenadas o
         condiciones de este proyecto. No es eleccion del proyectista ni
         analogia: es un hecho determinado, no portable a otro proyecto.
         En vez de sensibilidad declara TRAZABILIDAD obligatoria: el
         procedimiento exacto, la fuente, y si el dato aplica a todo el
         corredor o varia punto a punto.

Nacio porque las cuatro etiquetas anteriores no tenian casilla para esto:
`N` supone un valor que la norma fija igual para cualquier obra del pais,
`N->` supone una regla prestada de otro caso, `C` supone una fuente tecnica
ajena cubriendo un vacio, y `A` supone que alguien ELIGIO. Nadie eligio el
PGA del mapa ni la zona sismica: se leyeron.

Por que este archivo NO es tolerancias.py ni dominios.py
--------------------------------------------------------
`tolerancias.py` y `dominios.py` estan exentos de la regla "todo literal
numerico es un defecto" porque NO son valores de proyecto: una tolerancia es
el ultimo bit del float y un limite de dominio dice si una celda del CSV es
legible. Cambiarlos no mueve ninguna magnitud fisica.

Lo de aqui es exactamente lo contrario: SI son valores de proyecto, y de los
mas pesados -- el PGA gobierna toda la cadena sismica del cabezal. Este
archivo esta separado por la razon opuesta a la de aquellos dos: no porque
sus numeros no importen, sino porque importan y NO son constantes
universales. Copiar este archivo a otra obra sin releer los mapas sobre las
nuevas coordenadas es el error que la etiqueta [S] existe para impedir.

Por que este archivo NO es una columna del CSV
----------------------------------------------
Un dato de sitio y una columna del CSV son los dos datos de ESTE expediente;
la frontera es el AMBITO:

    varia punto a punto  ->  columna del CSV (`cbr_subrasante`,
                             `sucs_fundacion`, `NF_profundidad_m`): el dato
                             se mide en cada cruce y la fila lo trae.
    unico para el tramo  ->  este archivo: la lectura es una sola para los
                             ~5 km del corredor (Fase 0-bis) y repetirla en
                             cada fila fingiria cuatro mediciones donde hubo
                             una.

Si algun dia un dato de aqui deja de ser unico para el corredor -- porque el
corredor crece o porque aparece evidencia de que varia -- no se ajusta su
valor: se MUEVE a una columna del CSV. La `trazabilidad` de cada dato dice
sobre que ambito se leyo, justamente para que esa decision no dependa de la
memoria de nadie.

Por que este archivo NO es constantes_normativas.py ni criterios_adoptados.py
-----------------------------------------------------------------------------
`constantes_normativas.py` responde "que exige la norma" y solo admite [N]:
valores que serian el MISMO numero en cualquier obra del Peru. "La Union esta
en Zona 4" cita E.030 correctamente y aun asi no es eso -- es donde esta esta
via. `criterios_adoptados.py` responde "que decidio el proyectista donde la
norma calla", y aqui no hubo decision que declarar.

Regla practica: si el valor cambia al mover la obra de sitio pero NO al
cambiar de proyectista, es [S] y va aqui.

Regla de uso
------------
    from src import datos_sitio as ds

    PGA = ds.valor("PGA_roca_B")     # registra el uso automaticamente
    print(ds.reporte_datos_sitio())  # M11 lo imprime en la Seccion 3

Un dato con valor None lanza `CriterioPendienteError` (modelos.py) y detiene
el calculo, igual que un criterio pendiente: un dato de sitio que todavia no
se ha leido tampoco se sustituye por un default.
"""

import math
import numbers
from dataclasses import dataclass, replace
from typing import Any, Dict, Iterable, List, Optional, Set

from src.constantes_normativas import ORIENTACIONES_TABULADAS
from src.modelos import (NIVEL_EXPEDIENTE, NIVEL_PERFIL, NIVELES,
                     CriterioPendienteError, DeCatalogo, DeEnsayo, Derivada,
                     Libre, ModoDeResolucion, Resolucion, modo_de)


ETIQUETA_SITIO = "S"

# El corredor de ESTE expediente. Es un dato del proyecto -- cambia al mover
# la obra y no al cambiar de proyectista --, no una constante del programa, y
# por eso se declara aqui, en el archivo de los [S], y no incrustado en la
# frase que define la etiqueta. Escrito como literal dentro de
# `AMBITO_CORREDOR`, aplicar la app a otra carretera heredaba "~5 km" en
# silencio en la memoria de la obra nueva (NOR-F-01).
#
# Su entrada completa, con procedimiento y trazabilidad, es
# DATOS_SITIO["corredor_del_proyecto"]; aqui esta el texto porque el valor por
# defecto del campo `ambito` se necesita al DEFINIR la dataclass, antes de que
# el diccionario exista. Una sola escritura, dos usos.
CORREDOR_DEL_PROYECTO = ("terraplen de ~5 km de la Fase 0-bis de la hoja de "
                         "ruta, num. 150")

# Ambito del dato. Hoy solo existe uno: lo que varia punto a punto no vive
# aqui, vive en el CSV. Se declara igualmente en cada entrada porque es la
# mitad de la trazabilidad que la etiqueta [S] exige ("si el dato aplica a
# todo el corredor o varia punto a punto"), y porque el dia que una lectura
# deje de valer para todo el tramo, la fila tiene que decirlo antes de
# mudarse al CSV.
AMBITO_CORREDOR = f"todo el corredor ({CORREDOR_DEL_PROYECTO})"

# LA FORMA DEL VALOR DE UN DATO DE SITIO (EXT-10, auditoria adversarial).
# `_verificar_dato` era «la misma guardia que el archivo» y por eso no
# bastaba: el archivo es codigo revisado y un `sitio.json` es entrada de
# usuario, y sin forma la puerta aceptaba `"0.30"` (cadena), `True`, `-0.3` o
# `[0.3]` para el PGA, y la corrida moria despues en M9 con un `TypeError`
# fuera de `ErrorProyecto` --- la leccion de EXT-5 (PC-13, PC-14) repetida
# para los [S] ---. Cuatro formas bastan para un hecho de sitio; las cadenas
# son las MISMAS que `criterios_adoptados.FORMA_*` a proposito (un test lo
# fija), y este archivo no importa aquel porque el orden de dependencia va al
# reves.
FORMA_INT = "int"              # entero de Python; `bool` queda fuera
FORMA_FLOAT = "float"          # real (un `int` vale); `bool` queda fuera
FORMA_STR = "str"              # texto no vacio
FORMA_CATEGORIA = "categoria"  # texto de un conjunto cerrado: `opciones`
FORMAS_DE_SITIO = (FORMA_INT, FORMA_FLOAT, FORMA_STR, FORMA_CATEGORIA)

# Las dos respuestas de un hecho de gabinete que se responde con si o no.
SI = "si"
NO = "no"

# Las regiones naturales del territorio, para el dato 'region_natural' (VE-5,
# ficha T4-06). Solo SELVA ALTA tiene consecuencia en el calculo: es la que
# nombra el num. 4.1.1.3.7 a) del Manual de Hidrologia. Las otras tres son el
# conjunto cerrado que permite declarar cualquier obra del pais.
REGION_COSTA = "costa"
REGION_SIERRA = "sierra"
REGION_SELVA_ALTA = "selva_alta"
REGION_SELVA_BAJA = "selva_baja"
REGIONES_NATURALES = (REGION_COSTA, REGION_SIERRA, REGION_SELVA_ALTA,
                      REGION_SELVA_BAJA)


@dataclass(frozen=True)
class DatoSitio:
    """
    Un hecho del sitio con su procedimiento y su trazabilidad.

    `trazabilidad` ocupa el lugar que en un criterio [A] ocupa `sensibilidad`,
    y no por simetria estetica: un [A] se defiende mostrando cuanto cambiaria
    el resultado si se hubiera elegido el otro extremo del rango, y un [S] no
    se defiende asi -- no hay rango que elegir, hay una lectura que reproducir.
    Se defiende diciendo donde se leyo, para que el revisor la repita.
    """
    valor: Any
    concepto: str                              # que es
    procedimiento: str                         # como se obtuvo el valor
    fuente: str                                # de donde sale el procedimiento
    trazabilidad: str                          # como reproducir la lectura
    ambito: str = AMBITO_CORREDOR              # para que parte del proyecto vale
    etiqueta: str = ETIQUETA_SITIO
    reemplazado_por: Optional[str] = None      # ensayo/dato que lo sustituye
    verificacion_pendiente: Optional[str] = None   # lo que falta confirmar
    resolucion: Optional[Resolucion] = None    # COMO se resuelve (Sec. 4.3)
    nivel: str = ""                            # perfil | expediente (EXT-10)
    forma: str = ""                            # FORMAS_DE_SITIO (EXT-10)
    opciones: tuple = ()                       # el conjunto cerrado de una categoria
    positivo: bool = False                     # la magnitud tiene que ser > 0
    no_negativo: bool = False                  # la magnitud tiene que ser >= 0
    # --- VE-7 lote B, B11 --- valor=None NO bloquea: el consumidor lo lee
    # con `valor_si_declarado` y, sin el, avisa de lo que no pudo verificar.
    # No entra en `datos_sin_valor()` (no detiene el calculo).
    opcional: bool = False

    # `forma`, `opciones`, `positivo` y `no_negativo` son la ESTRUCTURA y el
    # signo del valor, no su dominio de proyecto: que un PGA sea un real
    # positivo, que un numero de carriles sea un entero positivo y que una
    # distancia no sea negativa son hechos de la magnitud, sin numero que
    # elegir, y por eso no piden ni constante normativa ni criterio. Lo que
    # SI seria un valor de proyecto --- un techo para el PGA --- no esta.

    # `nivel` dice a que ENTREGA pertenece el dato, con los mismos dos
    # valores que `Criterio.nivel` (S20/S21) y por la misma razon: un [S]
    # sin valor que no dice si frena el perfil o lo difiere el alcance no se
    # puede planificar. Es obligatorio para los nueve --- lo exige la guardia,
    # no el constructor, para no romper el orden posicional --- y se rellena
    # MIDIENDO: `tests/test_ext10_multiobra.py` corre el pipeline a los dos
    # alcances y lo contrasta en las dos direcciones. Lo que ninguna corrida
    # invoca lleva el nivel como argumento junto al campo, censado en ese
    # test para que el grupo no crezca en silencio.

    # `resolucion` dice COMO SE LLEGA al valor, y para un dato de sitio la
    # respuesta casi siempre es la misma -- se determino con un procedimiento
    # -- pero no siempre: `Z_E030` no se lee de ningun mapa, se DERIVA de la
    # zona sismica entrando en la tabla del Art. 11.1. Sin el campo, la
    # ventana pintaria las dos cosas iguales y ofreceria editar un valor que
    # no se elige. El modo es el TIPO del objeto (`modelos.modo_de`), no un
    # texto: declarar la resolucion y declarar el modo son el mismo acto.

    def __post_init__(self) -> None:
        """
        LA GUARDIA QUE FALTABA (SIS-D-09).

        `criterios_adoptados._verificar_criterio` rechaza al importar un [S]
        sin trazabilidad; aqui `DatoSitio(trazabilidad="", etiqueta="A")` se
        construia sin una queja, de modo que la MISMA regla -- escrita con
        las mismas palabras en el encabezado de este archivo y en CLAUDE.md
        -- se hacia cumplir en un archivo y no en el otro. La asimetria no
        estaba declarada en ninguna parte: no era una decision, era un olvido.

        Va en `__post_init__` y no solo en un barrido al importar, y ahi esta
        la diferencia con el homologo: `criterios_adoptados` puede permitirse
        el barrido porque sus otros dos caminos de escritura
        (`establecer_valor_dinamico`, `escribir_valor_en_archivo`) pasan por
        la guardia a mano. Este archivo no tiene API de escritura, asi que el
        unico camino es CONSTRUIR un `DatoSitio` -- que es exactamente lo que
        el hallazgo hace --, y validar en el constructor lo cierra entero:
        el diccionario del archivo, un test, la GUI o cualquier cosa futura.
        """
        _verificar_dato(self)


# ---------------------------------------------------------------------------
# La guardia
# ---------------------------------------------------------------------------
# Vive AQUI ARRIBA, y no al final como su homologa de `criterios_adoptados`,
# porque `DatoSitio.__post_init__` la llama al construir cada entrada del
# diccionario: si se declarara despues, la primera entrada no la encontraria.

# Un dato de sitio se DETERMINA, no se elige y no se compra. `Libre` seria un
# dato de sitio que alguien decide -- y entonces es un criterio [A], no un [S]
# -- y `DeCatalogo` seria un hecho del terreno comprado a un proveedor.
_MODOS_DE_UN_DATO_DE_SITIO = (ModoDeResolucion.DE_ENSAYO,
                              ModoDeResolucion.DERIVADA,
                              ModoDeResolucion.DE_TABLA,
                              ModoDeResolucion.EN_RANGO)

_OBLIGATORIOS = ("concepto", "procedimiento", "fuente", "trazabilidad",
                 "ambito")


def _numeros_de(valor: Any):
    """
    Todos los numeros reales que hay DENTRO de un valor, sea escalar, tupla,
    lista o dict. Homologa de `criterios_adoptados._numeros_de`: la finitud no
    puede depender de la FORMA del valor. Ni del TIPO: un texto que se lee
    como numero no finito cuenta como numero, por la misma razon que alli ---
    el primer consumidor que haga `float()` sobre el lo devuelve al calculo
    convertido en el infinito o el NaN que se rechazo.
    """
    if isinstance(valor, dict):
        for v in valor.values():
            yield from _numeros_de(v)
    elif isinstance(valor, (tuple, list, set, frozenset)):
        for v in valor:
            yield from _numeros_de(v)
    elif isinstance(valor, str):
        try:
            leido = float(valor)
        except (TypeError, ValueError, OverflowError):
            return
        if not math.isfinite(leido):
            yield leido
    elif isinstance(valor, numbers.Real) and not isinstance(valor, bool):
        yield valor


def _verificar_finitud(nombre: str, d: "DatoSitio") -> None:
    """
    Ningun numero de un dato de sitio puede ser infinito ni NaN.

    Es la hermana que faltaba de `criterios_adoptados._verificar_finitud`, y
    la asimetria entre las dos guardias es lo que la delato: este archivo
    declara que `_verificar_dato` es "hermana de `_verificar_criterio`, y con
    el mismo caracter", y una de las dos comprobaba la finitud y la otra no.

    Aqui el argumento es ademas mas fuerte que en los criterios: un dato de
    sitio es una LECTURA -- un mapa, un ensayo, una medicion de campo -- y
    ninguna lectura devuelve un infinito. Un [S] no finito no es un valor
    extremo: es una transcripcion rota.
    """
    for x in _numeros_de(d.valor):
        try:
            finito = math.isfinite(float(x))
        except OverflowError:
            finito = False
        if not finito:
            raise ValueError(
                f"'{nombre}' declara {d.valor!r}, que contiene {x!r}. Un dato "
                "de sitio es una lectura: ningun mapa, ensayo ni medicion "
                "devuelve un infinito ni un NaN, y el calculo lo propagaria "
                "hasta la memoria sin detenerse en ningun sitio"
            )


def _verificar_dato(d: "DatoSitio") -> None:
    """
    Valida UN dato de sitio. Hermana de
    `criterios_adoptados._verificar_criterio`, y con el mismo caracter: es
    una guardia de ARQUITECTURA, no una validacion de dato de entrada. Si
    falla, el archivo esta mal escrito y ninguna corrida deberia empezar.
    """
    nombre = d.concepto.split(".")[0][:60] or "<dato sin concepto>"

    _verificar_finitud(nombre, d)

    if d.etiqueta != ETIQUETA_SITIO:
        raise ValueError(
            f"'{nombre}' esta en datos_sitio.py con la etiqueta "
            f"{d.etiqueta!r}. Este archivo es el de los [S] y solo el: un "
            "valor que el proyectista ELIGE es un criterio y va en su "
            "ficha de src/criterios/ (el catalogo de criterios_adoptados), "
            "con su sensibilidad"
        )
    for campo in _OBLIGATORIOS:
        if not str(getattr(d, campo) or "").strip():
            raise ValueError(
                f"'{nombre}' no declara `{campo}`. Un dato de sitio se "
                "defiende diciendo como reproducir la lectura: sin "
                "procedimiento, fuente, trazabilidad y ambito no hay nada "
                "que reproducir"
            )
    if d.resolucion is None:
        raise ValueError(
            f"'{nombre}' no declara `resolucion`. Toda variable de entrada "
            "dice COMO se resuelve (Sec. 4.3): sin eso la GUI no sabe que "
            "ventana abrir"
        )
    # `modo_de` levanta TypeError si la resolucion no es de la familia.
    modo = modo_de(d.resolucion)
    if modo not in _MODOS_DE_UN_DATO_DE_SITIO:
        raise ValueError(
            f"'{nombre}' se resuelve `{modo.value}`, que no es una manera de "
            "llegar a un dato de sitio. Un [S] se determina (`de_ensayo`), "
            "se deriva de otro dato ya determinado (`derivada`) o se lee de "
            "una tabla; no se elige libremente ni sale de un catalogo"
        )
    if isinstance(d.resolucion, DeEnsayo) and \
            not d.resolucion.trazabilidad_exigida:
        raise ValueError(
            f"'{nombre}' se resuelve `de_ensayo` y no dice que trazabilidad "
            "hay que exigirle a la lectura"
        )
    if isinstance(d.resolucion, Derivada) and not d.resolucion.de:
        raise ValueError(
            f"'{nombre}' se resuelve `derivada` y no dice de que se deriva"
        )
    # AL FINAL, y no es orden casual: las comprobaciones de arriba son las
    # que el archivo hacia cumplir desde SIS-D-09, y sus mensajes son los que
    # la suite espera primero. El nivel llego en EXT-10 y se comprueba
    # despues de que el dato sea un dato.
    if d.nivel not in NIVELES:
        raise ValueError(
            f"'{nombre}' declara nivel={d.nivel!r}, que no es ninguno de "
            f"{NIVELES}. Todo dato de sitio dice a que entrega pertenece: sin "
            "eso no se sabe si un [S] sin leer frena el nivel de perfil o si "
            f"`--alcance {NIVEL_PERFIL}` difiere su etapa al expediente"
        )
    _verificar_forma(nombre, d)


def _verificar_forma(nombre: str, d: "DatoSitio") -> None:
    """
    La forma y el signo del valor (EXT-10): la parte de la guardia que hace
    que un `sitio.json` mal escrito se rechace en la puerta con `ValueError`
    (SIS-E-05) y no en M9 con un `TypeError` que tumba la corrida.
    """
    if d.forma not in FORMAS_DE_SITIO:
        raise ValueError(
            f"'{nombre}' declara forma={d.forma!r}, que no es ninguna de "
            f"{FORMAS_DE_SITIO}. Todo dato de sitio dice que ESTRUCTURA tiene "
            "su valor: es lo que la puerta exige antes de que el consumidor "
            "lo reviente"
        )
    if d.forma == FORMA_CATEGORIA and not d.opciones:
        raise ValueError(
            f"'{nombre}' es una categoria y no declara `opciones`: el "
            "conjunto cerrado es parte de la ficha"
        )
    if d.forma != FORMA_CATEGORIA and d.opciones:
        raise ValueError(
            f"'{nombre}' declara opciones={d.opciones!r} con forma "
            f"{d.forma!r}: las opciones son de una categoria"
        )
    v = d.valor
    if v is None:
        return
    es_bool = isinstance(v, bool)
    if d.forma == FORMA_INT and (es_bool or not isinstance(v, int)):
        raise ValueError(
            f"'{nombre}' tiene que ser un entero y trae {v!r} "
            f"({type(v).__name__})")
    if d.forma == FORMA_FLOAT and (es_bool or not isinstance(v, numbers.Real)):
        raise ValueError(
            f"'{nombre}' tiene que ser un numero real y trae {v!r} "
            f"({type(v).__name__}); una cadena como '0.30' no es un numero")
    if d.forma == FORMA_STR and (not isinstance(v, str) or not v.strip()):
        raise ValueError(
            f"'{nombre}' tiene que ser un texto no vacio y trae {v!r}")
    if d.forma == FORMA_CATEGORIA and v not in d.opciones:
        raise ValueError(
            f"'{nombre}' tiene que ser una de {d.opciones} y trae {v!r}")
    # Signo, en positivo y negado (forma MAT-D13): un NaN ya no llega aqui,
    # pero la escritura es la misma que en el resto del proyecto.
    if d.positivo and not v > 0:
        raise ValueError(
            f"'{nombre}' tiene que ser estrictamente positivo y trae {v!r}: "
            "una lectura de esta magnitud no puede ser cero ni negativa")
    if d.no_negativo and not v >= 0:
        raise ValueError(
            f"'{nombre}' no puede ser negativo y trae {v!r}")


_USADOS: Set[str] = set()


# ---------------------------------------------------------------------------
# Los datos de sitio de este expediente
# ---------------------------------------------------------------------------

DATOS_SITIO: Dict[str, DatoSitio] = {

    "PGA_roca_B": DatoSitio(
        valor=0.50,
        concepto="Aceleracion pico del terreno en roca Clase B, Tr = 1000 "
                 "anios, en g",
        procedimiento="Lectura del mapa de isoaceleraciones espectrales sobre "
                      "la ubicacion del proyecto. El mapa es normativo; el "
                      "numero que se lee en el depende de la coordenada, y por "
                      "eso el valor es [S] y no [N]: en otra provincia el MISMO "
                      "mapa da otro numero",
        fuente="Manual de Puentes MTC, Apendice A3, mapa 'Isoaceleraciones "
               "Espectrales Suelo Tipo B, AASHTO 2014 (Roca). Periodo "
               "estructural 0.0 seg (PGA)' - descartados los mapas de Ss y S1",
        trazabilidad="Lectura declarada para el distrito de La Union, Piura "
                     "(Sec. 0.4 de la hoja de ruta, num. 83). LA COORDENADA "
                     "EXACTA Y LA CURVA DE ISOACELERACION SOBRE LA QUE SE HIZO "
                     "LA LECTURA NO ESTAN REGISTRADAS todavia: es el pendiente "
                     "1.4 del tablero de la hoja de ruta, abierto. Mientras "
                     "siga abierto, la reproducibilidad de este dato llega "
                     "hasta el nombre del distrito y no hasta el punto del "
                     "mapa. LECTURA DE N1 DEL PLAN DE NORMAS 2 (ficha "
                     "N1MP-04), SIN CAMBIAR EL VALOR: en el mapa de PGA del "
                     "Manual de Puentes 2018 (Fuente MP2018, PDF 568, pag. "
                     "impresa 564; el mismo raster que el de la edicion "
                     "2016, PDF 553), georreferenciado por su reticula, la "
                     "localidad de La Union (-5.402, -80.742) y la capital "
                     "distrital (5 19'20\" S, 80 51'49\" W) -- coordenadas "
                     "publicas, no del corredor -- caen ENTRE las isolineas "
                     "de 0.50 g y 0.52 g; con la interpolacion lineal entre "
                     "isolineas de AASHTO LRFD 3.10.2.1 (cita "
                     "AASHTO_LRFD_9.3.10.2.1#INTERPOLACION, aplicada como "
                     "[C]: el Manual no dice como leer entre isolineas) dan "
                     "0.511 y 0.515 g, +-0.003 g. 0.50 g es por tanto la "
                     "cota INFERIOR del sitio, no su lectura; que valor "
                     "adoptar es decision del dueño (DIS-HR-PGA-LECTURA)",
        ambito=AMBITO_CORREDOR,
        verificacion_pendiente="Registrar en la memoria las coordenadas o la "
                               "curva de isoaceleracion de la lectura "
                               "(pendiente 1.4) y leer en ese punto con "
                               "interpolacion lineal entre isolineas (ficha "
                               "N1MP-04: con coordenadas publicas sale entre "
                               "0.511 y 0.515 g, y el valor de archivo es la "
                               "isolinea inferior). Al registrarlas, comprobar "
                               "sobre el mapa si la curva cambia dentro de los "
                               "~5 km del corredor: si cambiara, este dato "
                               "deja de ser unico para el tramo y pasa a ser "
                               "columna del CSV, como NF_profundidad_m",
        # nivel: MEDIDO en tests/test_ext10_multiobra.py: lo invoca la corrida de
        #        expediente (M9, Fase 9) y no la de perfil, que difiere la Fase 9
        #        entera
        nivel=NIVEL_EXPEDIENTE,
        forma=FORMA_FLOAT,
        positivo=True,
        resolucion=DeEnsayo(
            ensayo="lectura del mapa de isoaceleraciones espectrales del "
                   "Apendice A3 del Manual de Puentes sobre la ubicacion del "
                   "proyecto (periodo estructural 0.0 s, suelo tipo B)",
            trazabilidad_exigida="la COORDENADA y la CURVA de isoaceleracion "
                                 "sobre las que se leyo. Hoy la lectura llega "
                                 "hasta el nombre del distrito y no hasta el "
                                 "punto del mapa: pendiente 1.4, abierto",
        ),
    ),

    # --------------------- E.030 - solo referencia -----------------------
    # Los dos datos que siguen NO gobiernan el diseno del cabezal, y el
    # argumento por el que no lo gobiernan CAMBIO. Se defendia solo por
    # periodo de retorno -- Sec. 0.4 de la hoja de ruta prefiere el PGA de
    # Tr = 1000 anios del Manual de Puentes al sismo de E.030 --, que es la
    # via discutible: invita a preguntar por que no aplicar las dos normas.
    # El argumento de AMBITO es anterior y cierra la pregunta, pero NO es el
    # que parecia. El Art. 4 acota E.030 a las edificaciones y un cabezal de
    # alcantarilla no lo es -- cierto --, solo que E.030 no guarda silencio
    # sobre lo que no es edificacion: su Art. 7.3 nombra puentes y
    # estructuras hidraulicas y se los ATRAE, "mientras no se cuente con
    # normas nacionales especificas". Lo que saca al cabezal de E.030, por
    # tanto, no es el silencio sino que esa condicion NO SE CUMPLE: el MTC si
    # tiene norma especifica, el Manual de Puentes. Es un fundamento positivo
    # y mas fuerte -- la propia E.030 cede el paso --, y el expediente no
    # invocaba ni uno ni otro (NOR-E030-03). Textos literales en
    # constantes_normativas.E030_AMBITO_TEXTO, E030_ART_7_3_TEXTO y
    # E030_AMBITO_LECTURA.
    #
    # Se conservan porque un revisor los va a buscar y porque su ausencia se
    # leeria como olvido, no como descarte deliberado. Vivian en
    # constantes_normativas.py como [N]; el cambio a [S] fue de
    # CLASIFICACION, no de uso: no los usaba ningun modulo antes y no los usa
    # ninguno ahora.

    "ZONA_SISMICA_LA_UNION": DatoSitio(
        valor=4,
        concepto="Zona sismica de E.030 que corresponde a la ubicacion del "
                 "proyecto",
        procedimiento="Consulta del mapa/anexo de zonificacion sismica sobre "
                      "el distrito del proyecto. E.030 define las cuatro zonas "
                      "y su reparto por distrito; que a ESTE distrito le toque "
                      "la 4 es la lectura, no la norma",
        fuente="E.030 (RM 183-2026-VIVIENDA), Anexo II - zonificacion sismica "
               "por distritos",
        trazabilidad="Anexo II de E.030, entrada del distrito de La Union "
                     "(Piura), que es la ubicacion con la que la hoja de ruta "
                     "identifica el proyecto. El expediente no registra "
                     "coordenadas: la lectura es reproducible hasta el "
                     "distrito, que es la unidad con la que el Anexo II "
                     "reparte las zonas, y no mas fino. La hoja de ruta NO "
                     "transcribe esta consulta -- solo cita el Z que de ella "
                     "resulta (num. 87) -- asi que el numeral es de E.030 y no "
                     "esta verificado contra la fuente normativa unica del "
                     "proyecto",
        ambito=AMBITO_CORREDOR,
        verificacion_pendiente="Contrastar la entrada del Anexo II de E.030 "
                               "vigente para el distrito antes de citar este "
                               "valor en la memoria. No gobierna ningun "
                               "calculo (Sec. 0.4), por lo que no bloquea",
        # nivel: ARGUMENTO, no medida: ningun modulo lo consume (solo referencia,
        #        Sec. 0.4). Es del marco sismico del cabezal, que es de expediente;
        #        censado en DATOS_SIN_CONSUMIDOR_Y_SIN_MEDIDA
        nivel=NIVEL_EXPEDIENTE,
        forma=FORMA_INT,
        positivo=True,
        resolucion=DeEnsayo(
            ensayo="consulta del Anexo II de E.030 -- zonificacion sismica "
                   "por distritos -- sobre el distrito del proyecto",
            trazabilidad_exigida="el distrito consultado y la edicion del "
                                 "Anexo II. El reparto es POR DISTRITO: la "
                                 "lectura no es reproducible mas fino, y "
                                 "declarar una coordenada fingiria precision",
        ),
    ),

    "Z_E030": DatoSitio(
        valor=0.45,
        concepto="Factor de zona Z de E.030, en g: la aceleracion maxima "
                 "horizontal en suelo rigido con una probabilidad de 10 % de "
                 "ser excedida en 50 anios, que es como la define el Art. "
                 "11.1. NO 'para Tr = 475 anios': eso es una derivacion",
        procedimiento="Entrada de la Tabla N 1 de factores de zona del Art. "
                      "11.1 de E.030 con la zona leida en "
                      "'ZONA_SISMICA_LA_UNION'. La tabla es normativa; la "
                      "fila que aplica la fija la ubicacion. EL PERIODO DE "
                      "RETORNO NO SE LEE, SE DERIVA: el Art. 11.1 escribe la "
                      "probabilidad y no la cifra, y Tr = -50/ln(0.90) = "
                      "474.6 ~ 475 anios es aritmetica del proyectista. Este "
                      "campo decia 'para Tr = 475 anios' como si fuera "
                      "concepto de la norma (NOR-E030-01). La cifra si "
                      "aparece literal en E.030, pero en otro sitio y con "
                      "otro proposito: el Anexo III, pag. impresa 67, sobre "
                      "el contenido minimo de los estudios de "
                      "microzonificacion sismica",
        fuente="E.030 (RM 183-2026-VIVIENDA), Art. 11.1 y Tabla N 1, pag. "
               "impresa 9 (PDF 9): 'Este factor representa la aceleracion "
               "maxima horizontal en suelo rigido con una probabilidad de 10% "
               "de ser excedida en 50 anios' (Zona 4 -> Z = 0.45). Texto "
               "literal en constantes_normativas.E030_Z_TEXTO; la derivacion "
               "del periodo de retorno, en E030_TR_DERIVACION",
        trazabilidad="Art. 11.1 de E.030 leido con la zona que el Anexo II da "
                     "al distrito de La Union (Piura), o sea el valor que "
                     "resulta de 'ZONA_SISMICA_LA_UNION' y hereda su misma "
                     "trazabilidad. Lo que si esta en la fuente normativa "
                     "unica del proyecto es el descarte: la hoja de ruta lo "
                     "nombra en num. 87 solo para decir que NO se usa en el "
                     "calculo. El descarte tiene DOS argumentos y el "
                     "expediente usaba solo el segundo: (1) AMBITO -- el "
                     "Art. 4 aplica la norma a edificaciones y este cabezal "
                     "no lo es, pero eso solo no basta, porque el Art. 7.3 "
                     "nombra los puentes y las estructuras hidraulicas y les "
                     "aplica Z y S 'mientras no se cuente con normas "
                     "nacionales especificas'; lo que cierra la pregunta es "
                     "que esa condicion no se cumple, porque el Manual de "
                     "Puentes existe y es la norma sectorial del MTC; "
                     "(2) periodo de retorno -- el de referencia de Z, "
                     "derivado en 475 anios, difiere del adoptado (Tr = 1000 "
                     "anios del Manual de Puentes, Sec. 0.4). El (1) es el "
                     "que cierra la pregunta (NOR-E030-03)",
        ambito=AMBITO_CORREDOR,
        # Hereda la trazabilidad de 'ZONA_SISMICA_LA_UNION' -- lo dice su
        # propio campo `trazabilidad` -- y con ella hereda lo que aquella
        # tiene ABIERTO. Sin este campo, `datos_con_verificacion_pendiente()`
        # devolvia la zona y no el factor que se lee CON la zona, de modo que
        # el JSON del expediente declaraba cerrada documentalmente una
        # lectura que depende de otra que no lo esta (SIS-D-06).
        verificacion_pendiente="Hereda la verificacion abierta de "
                               "'ZONA_SISMICA_LA_UNION': el valor sale de "
                               "entrar en la tabla del Art. 11.1 con la zona "
                               "que el Anexo II de E.030 da al distrito, y "
                               "esa entrada del Anexo II todavia no se "
                               "contrasto contra la norma vigente. No "
                               "gobierna ningun calculo (Sec. 0.4), por lo "
                               "que no bloquea",
        # nivel: ARGUMENTO, no medida: ningun modulo lo consume (solo referencia,
        #        Sec. 0.4); mismo marco que la zona. Censado en
        #        DATOS_SIN_CONSUMIDOR_Y_SIN_MEDIDA
        nivel=NIVEL_EXPEDIENTE,
        forma=FORMA_FLOAT,
        positivo=True,
        resolucion=Derivada(
            de=("ZONA_SISMICA_LA_UNION",),
            regla="entrada en la Tabla N 1 de factores de zona del Art. 11.1 "
                  "de E.030 con la zona leida. NO SE EDITA: cambiar el Z sin "
                  "cambiar la zona seria contradecir la tabla. Y el periodo "
                  "de retorno de referencia tampoco se lee: se DERIVA de la "
                  "probabilidad que el Art. 11.1 escribe, "
                  "Tr = -50/ln(0.90) = 474.6 ~ 475 años (NOR-E030-01)",
        ),
    ),

    "corredor_del_proyecto": DatoSitio(
        valor=CORREDOR_DEL_PROYECTO,
        concepto="Tramo de via al que se aplica este expediente, y por tanto "
                 "el ambito para el que valen los demas datos de sitio",
        procedimiento="Definicion del tramo en la Fase 0-bis de la hoja de "
                      "ruta (num. 150): el terraplen sobre el que se "
                      "distribuyen los puntos criticos del CSV",
        fuente="docs/hoja_de_ruta_alcantarillas_v8.md, Fase 0-bis, num. 150",
        trazabilidad="La longitud aproximada sale de la definicion del tramo "
                     "del expediente vial, no de una medicion propia de este "
                     "estudio. NO gobierna ningun calculo: se imprime como el "
                     "ambito de cada dato de sitio, que es lo que la etiqueta "
                     "[S] obliga a declarar ('si el dato aplica a todo el "
                     "corredor o varia punto a punto'). Al aplicar el "
                     "programa a otra via, esta entrada es la que cambia; "
                     "mientras estuvo escrita dentro de `AMBITO_CORREDOR` se "
                     "heredaba sin que nadie la revisara",
        reemplazado_por="Progresiva inicial y final del tramo, del expediente "
                        "vial, cuando el proyecto declare su cabecera de "
                        "obra en vez de una longitud aproximada",
        # nivel: ARGUMENTO, no medida: no gobierna ningun calculo --- ningun
        #        modulo lo invoca por `valor()`; lo lee la memoria (M11) del
        #        contexto para imprimirlo como ambito de los demas [S] y en
        #        la advertencia de corredor, a CUALQUIER nivel --- y es lo
        #        primero que una obra nueva declara. Censado en
        #        DATOS_SIN_CONSUMIDOR_Y_SIN_MEDIDA
        nivel=NIVEL_PERFIL,
        forma=FORMA_STR,
        resolucion=DeEnsayo(
            ensayo="definicion del tramo en la Fase 0-bis de la hoja de ruta "
                   "(num. 150): el terraplen sobre el que se distribuyen los "
                   "puntos criticos del CSV",
            trazabilidad_exigida="la progresiva inicial y final del tramo, "
                                 "del expediente vial. Hoy hay una longitud "
                                 "aproximada y no una cabecera de obra, y esa "
                                 "es la lectura que falta cerrar",
        ),
    ),

    # ----------------------------------------------------------------------
    # Geometria de la via y del cabezal respecto del trafico
    # ----------------------------------------------------------------------
    # LOS TRES QUE SIGUEN SON [S] Y NO [A], y la distincion decide donde
    # viven: ninguno se ELIGE. La orientacion del cabezal respecto del
    # trafico se LEE del plano de planta, los carriles por sentido salen del
    # diseño geometrico de la via y el borde de calzada se mide sobre la
    # seccion transversal. Cambian al mover la obra de sitio y NO cambian al
    # cambiar de proyectista, que es la regla de CLAUDE.md para separar [S] de
    # [A]. Los tres valen para todo el corredor mientras el trazo sea uno.
    #
    # Los tres valen None y por tanto DETIENEN el calculo. Es lo que el
    # conflicto vinculante #4 del plan de correcciones ordena: "no hay
    # contradiccion sino un dato faltante". No se sube h_eq a 1.12 m ni se
    # deja en 0.60: se declara lo que falta.

    "orientacion_muro_respecto_al_trafico": DatoSitio(
        valor=None,
        concepto="Orientacion del trasdos del cabezal respecto de la "
                 "direccion del trafico, que es lo que decide CUAL de las dos "
                 "tablas de altura de suelo equivalente de AASHTO 3.11.6.4 "
                 "aplica al empuje de sobrecarga viva (LS)",
        procedimiento="Lectura del plano de planta: angulo entre el eje del "
                      "conducto y el eje de la via. Un cabezal cuyo trasdos "
                      "corre paralelo al eje de la via es 'paralelo al "
                      "trafico'; uno enfrentado al trafico, "
                      "'perpendicular'. Valores admisibles: "
                      "'perpendicular_al_trafico' o 'paralelo_al_trafico'",
        fuente="AASHTO LRFD 9a ed., Art. 3.11.6.4 'Live Load Surcharge (LS)', "
               "pag. impresa 3-151 (PDF 205), Tablas 3.11.6.4-1 y 3.11.6.4-2",
        trazabilidad=(
            "LO QUE HAY QUE SABER ANTES DE DECLARARLO, y no es una "
            "formalidad. AASHTO NO ofrece un eje libre 'orientacion': ofrece "
            "dos BINOMIOS ACOPLADOS. La Tabla 3.11.6.4-1 es de ESTRIBOS "
            "perpendiculares al trafico -- su variable de entrada se llama "
            "literalmente 'Abutment Height (ft)' -- y la 3.11.6.4-2 de MUROS "
            "DE CONTENCION paralelos al trafico. NO HAY TABLA para 'muro "
            "perpendicular' ni para 'estribo paralelo'. "
            "De modo que declarar 'perpendicular_al_trafico' para un cabezal "
            "de alcantarilla obliga a leer la tabla de estribos, y eso es una "
            "ANALOGIA declarada [N->], no una lectura directa: el propio "
            "comentario C3.11.6.4 dice que h_eq es MAYOR para un estribo que "
            "para un muro, de modo que la analogia va del lado conservador y "
            "hay que decirlo. "
            "Y una segunda cosa que la fuente no resuelve: NO EXISTE en el "
            "articulado ninguna frase que reparta las dos tablas. El cuerpo "
            "normativo las cita juntas y sin condicionante; quien las reparte "
            "son los TITULOS de las tablas y el comentario, que no es "
            "articulado. Verificado barriendo las 1905 paginas del PDF. "
            "AMBITO: vale para todo el corredor mientras el trazo sea uno. Si "
            "algun cruce tuviera esviaje distinto del resto, este dato deja de "
            "ser unico para el tramo y pasa a columna del CSV"),
        ambito=AMBITO_CORREDOR,
        verificacion_pendiente=(
            "Declarar la orientacion sobre el plano de planta del expediente. "
            "Mientras siga en None, `M9.h_eq_sobrecarga_trasdos` se detiene y "
            "el empuje de sobrecarga viva del cabezal no se calcula"),
        # nivel: consumidor M9 (Fase 9), diferido a perfil; no medible por corrida
        #        mientras siga sin valor: la cadena de M9 se detiene antes en otros
        #        pendientes
        nivel=NIVEL_EXPEDIENTE,
        forma=FORMA_CATEGORIA,
        opciones=ORIENTACIONES_TABULADAS,
        resolucion=DeEnsayo(
            ensayo="lectura del plano de planta: angulo entre el eje del "
                   "conducto y el eje de la via",
            trazabilidad_exigida="la lamina y la progresiva de la lectura. Y "
                                 "el aviso de que la orientacion NO es un eje "
                                 "libre: elegir 'perpendicular' obliga a leer "
                                 "la tabla de ESTRIBOS, lo que es una "
                                 "analogia declarada [N->] y no una lectura "
                                 "directa (C3.11.6.4)",
        ),
    ),

    "distancia_borde_calzada_al_trasdos_m": DatoSitio(
        valor=None,
        concepto="Distancia horizontal del trasdos del muro al borde de la "
                 "calzada, en m. Solo la pide la Tabla 3.11.6.4-2, es decir "
                 "el caso de muro PARALELO al trafico",
        procedimiento="Medicion sobre la seccion transversal del expediente "
                      "vial, del paramento interior del cabezal al borde de "
                      "la calzada",
        fuente="AASHTO LRFD 9a ed., Tabla 3.11.6.4-2, encabezado de columna "
               "'heq (ft) Distance from wall backface to edge of traffic', "
               "pag. impresa 3-151 (PDF 205)",
        trazabilidad=(
            "EL UMBRAL DE LA FUENTE ES 1.0 ft = 0.3048 m EXACTOS, no 0.30 m. "
            "La tabla rotula su segunda columna 'ft or Further' sobre 1.0 ft, "
            "y 1 in = 25.4 mm es exacto. Redondear a 0.30 RELAJA el criterio: "
            "un trasdos con el borde de calzada a 0.30 m justos NO alcanza el "
            "umbral y le corresponde la columna de 0.0 ft, que da h_eq mayor. "
            "La banda 0.0 < d < 1.0 ft es una LAGUNA de la fuente: manda "
            "interpolar 'for intermediate wall HEIGHTS' -- entre filas -- y no "
            "autoriza interpolar entre estas dos columnas. El proyecto lee la "
            "columna de 0.0 ft para toda distancia menor, que es el lado "
            "conservador, y lo declara"),
        ambito=AMBITO_CORREDOR,
        verificacion_pendiente=(
            "Solo hace falta si la orientacion resulta 'paralelo_al_trafico'. "
            "Con 'perpendicular_al_trafico' la Tabla 3.11.6.4-1 no tiene "
            "columna de distancia y este dato no se invoca"),
        # nivel: consumidor M9 (Fase 9), diferido a perfil; solo se invoca con
        #        orientacion 'paralelo_al_trafico', que sigue sin declarar
        nivel=NIVEL_EXPEDIENTE,
        forma=FORMA_FLOAT,
        no_negativo=True,
        resolucion=DeEnsayo(
            ensayo="medicion sobre la seccion transversal del expediente "
                   "vial, del paramento interior del cabezal al borde de la "
                   "calzada",
            trazabilidad_exigida="la lamina y la progresiva de la seccion "
                                 "medida. El umbral de la fuente es 1.0 ft = "
                                 "0.3048 m EXACTOS, no 0.30 m: la medicion se "
                                 "compara contra ese numero",
        ),
    ),

    "carriles_por_sentido": DatoSitio(
        valor=None,
        concepto="Numero de carriles por sentido de la calzada, que es lo que "
                 "el Cuadro 4.1 del Manual de Suelos usa para fijar el numero "
                 "minimo de calicatas en autopistas y en carreteras duales o "
                 "multicarril",
        procedimiento="Lectura del diseño geometrico de la via (seccion "
                      "transversal tipo). Valores tabulados por el Cuadro "
                      "4.1: 2, 3 o 4 carriles por sentido",
        fuente="Manual de Carreteras: Suelos, Geologia, Geotecnia y "
               "Pavimentos, num. 4.2 'Caracterizacion de la sub rasante', "
               "Cuadro 4.1 'Numero de Calicatas para Exploracion de Suelos', "
               "pag. impresa 28 (PDF 29)",
        trazabilidad=(
            "EXISTE PORQUE EL REPOSITORIO AFIRMABA QUE LA NORMA NO LO PEDIA "
            "(NOR-SUE-01, MAT-D11). El comentario de `CALICATAS_POR_SENTIDO` "
            "decia que el Cuadro da el 6 'como alternativa sin decir cuando "
            "aplica cada una'. Verificado contra el PDF: el Cuadro lo "
            "condiciona por carriles por sentido, con tres viñetas explicitas "
            "-- 2 carriles/sentido: 4 calicatas x km x sentido; 3: 4; 4: 6 -- "
            "y la cadena '4 (o 6)' que el repositorio le atribuia no aparece "
            "en ninguna celda. De modo que el 6 SI es [N] y lo que faltaba no "
            "era un criterio del proyectista sino este dato. "
            "El dato lo fija el diseño geometrico, que a su vez depende del "
            "IMDA del estudio de demanda: mientras la clase de via no este "
            "cerrada, este dato tampoco. "
            "SOLO SE INVOCA en las dos filas multicarril del Cuadro; en las "
            "cuatro clases de una calzada el Cuadro da un escalar y no hace "
            "falta"),
        ambito=AMBITO_CORREDOR,
        verificacion_pendiente=(
            "Declararlo al cerrar la clase de via. El Cuadro tabula 2, 3 y 4 "
            "carriles por sentido y NO dice que hacer con 5 o mas: esa es una "
            "laguna de la fuente, declarada en el registro"),
        # nivel: ARGUMENTO, no medida: ningun modulo lo consume; lo cierra el
        #        programa de calicatas del Cuadro 4.1 del Manual de Suelos, que el
        #        num. 4.2 fija a nivel de perfil. Censado en
        #        DATOS_SIN_CONSUMIDOR_Y_SIN_MEDIDA
        nivel=NIVEL_PERFIL,
        forma=FORMA_INT,
        positivo=True,
        resolucion=DeEnsayo(
            ensayo="lectura del diseño geometrico de la via (seccion "
                   "transversal tipo)",
            trazabilidad_exigida="la lamina de la seccion tipo y la clase de "
                                 "via del estudio de demanda (IMDA) de la que "
                                 "esa seccion sale: mientras la clase de via "
                                 "no este cerrada, este dato tampoco",
        ),
    ),

    "clase_de_via": DatoSitio(
        valor=None,
        concepto="Clase de la via segun su diseño geometrico e IMDA "
                 "(autopista, dual o multicarril, primera clase...), que es "
                 "lo que elige la fila del Cuadro 4.1 del Manual de Suelos y "
                 "lo que decide si el piso de seccion de 0.90 m rige por "
                 "«carreteras de alto volumen de transito»",
        procedimiento="Lectura de la clase de via del estudio de demanda "
                      "(IMDA) y del diseño geometrico del expediente vial, "
                      "contra la clasificacion del DG-2018",
        fuente="Manual de Suelos, num. 4.2, Cuadro 4.1 (pag. impresa 28, PDF "
               "29): sus filas se rotulan por clase de via con su rango de "
               "IMDA. La clasificacion vigente es la del Manual de Diseño "
               "Geometrico DG-2018 (Capitulo I, Seccion 101 por demanda y "
               "Seccion 102 por orografia), en normas/ y en el registro "
               "desde EXT-6 (fuentes.DG2018). El documento da la "
               "clasificacion; el IMDA que elige la clase es del estudio "
               "de demanda, y ese es el dato que falta",
        trazabilidad=(
            "POR QUE SE DECLARA VACIO Y NO SE ELIGE: dos condiciones del "
            "registro resuelven a esta clave -- `COND-CLASE-DE-VIA`, que "
            "BLOQUEA las dos filas multicarril del Cuadro 4.1, y "
            "`COND-DMIN-ALTO-VOLUMEN`, que ADVIERTE sobre el piso de 0.90 m "
            "--, y hasta el triage de T2 la clave no estaba declarada en "
            "ningun archivo: el registro apuntaba a la nada, que es la misma "
            "forma del hallazgo T23 (una condicion que dice que la resuelve "
            "un dato inexistente no la resuelve nadie). "
            "El dato lo fija el estudio de demanda con el diseño geometrico "
            "-- cambia al mover la obra, no al cambiar de proyectista --, y "
            "este expediente todavia no lo tiene cerrado"),
        ambito=AMBITO_CORREDOR,
        verificacion_pendiente=(
            "Declararlo cuando el estudio de demanda cierre el IMDA del "
            "corredor. Mientras tanto las dos filas multicarril del Cuadro "
            "4.1 bloquean y el piso de 0.90 m se aplica como adopcion "
            "conservadora declarada (ver la justificacion de "
            "COND-DMIN-ALTO-VOLUMEN)"),
        # nivel: ARGUMENTO, no medida: ningun modulo lo consume; misma tabla de
        #        calicatas de perfil que carriles_por_sentido, y el piso de seccion
        #        del num. 4.1.1.3.4 a). Censado en DATOS_SIN_CONSUMIDOR_Y_SIN_MEDIDA
        nivel=NIVEL_PERFIL,
        forma=FORMA_STR,
        resolucion=DeEnsayo(
            ensayo="lectura de la clase de via del estudio de demanda (IMDA) "
                   "contra la clasificacion del DG-2018",
            trazabilidad_exigida="el IMDA del estudio de demanda, la clase "
                                 "DG-2018 que le corresponde y la lamina de "
                                 "la seccion tipo que la materializa",
        ),
    ),

    # --- VE-5 (lote catlic, ficha T4-06) --- LA ENTRADA QUE LA RAMA DE SELVA
    # ALTA NECESITABA PRIMERO. Hasta VE-5 la constante
    # `DIAMETRO_MIN_TMC_SELVA_ALTA_RECOMENDADO` no tenia consumidor porque
    # ningun dato decia en que region natural esta la obra (ficha T4-06):
    # activarla por defecto habria sido inventar el dato. Es un HECHO de la
    # ubicacion --- cambia al mover la obra y no al cambiar de proyectista ---,
    # y por eso [S] de corredor y no criterio.
    "region_natural": DatoSitio(
        valor=REGION_COSTA,
        concepto="Region natural del corredor, en el sentido con que el "
                 "Manual de Hidrologia nombra las «zonas de selva alta» del "
                 "num. 4.1.1.3.7 a): decide si la recomendacion de diametro "
                 "minimo de TMC de ese numeral alcanza a esta obra",
        procedimiento="Ubicacion del corredor sobre la region natural del "
                      "territorio (costa, sierra, selva alta, selva baja). El "
                      "Manual NOMBRA la selva alta y describe sus cauces "
                      "tipicos (cuatro caracteristicas fisicas y "
                      "geomorfologicas, pag. impresa 78) pero no la "
                      "delimita: la lectura es de gabinete, sobre la "
                      "ubicacion de la obra",
        fuente="Manual de Hidrologia, Hidraulica y Drenaje (MTC), num. "
               "4.1.1.3.7 a), pag. impresa 78-79 (PDF 81-82), cita "
               "MC_HHD.4.1.1.3.7a: «En zonas de selva alta en donde las "
               "características físicas y geomorfológicos (típicas) sean:» "
               "y «Se recomienda utilizar, en zonas de selva alta, ... como "
               "diámetro mínimo alcantarillas TMC Ф 48”». La hoja de ruta "
               "v8, Sec. 3.1, escribe para este corredor «no aplica en costa»",
        trazabilidad=(
            "Distrito de La Union (Piura), llanura del Bajo Piura: el corredor "
            "esta en la COSTA, que es la region que la hoja de ruta (Sec. 3.1, "
            "«no aplica en costa») y la nota de "
            "constantes_normativas.DIAMETRO_MIN_TMC_SELVA_ALTA_CONDICIONES "
            "le asignan. La lectura es reproducible hasta el distrito; el "
            "expediente no registra coordenadas. Con COSTA la rama de selva "
            "alta de `M2.siguiente_diametro` queda INACTIVA, que es lo que la "
            "hoja de ruta pide («programar la rama y declararla inactiva»)"),
        ambito=AMBITO_CORREDOR,
        # nivel: MEDIDO, no argumentado: lo invoca la corrida `--alcance
        #        perfil` cuando el TMC es candidato (`M2.siguiente_diametro`,
        #        primer escalon de la serie). tests/test_ext10_multiobra.py
        #        lo contrasta en las dos direcciones.
        nivel=NIVEL_PERFIL,
        forma=FORMA_CATEGORIA,
        opciones=REGIONES_NATURALES,
        resolucion=DeEnsayo(
            ensayo="ubicacion de gabinete del corredor sobre la region "
                   "natural del territorio",
            trazabilidad_exigida="el distrito o las coordenadas del "
                                 "corredor y la region natural leida; en "
                                 "SELVA ALTA, ademas, la descripcion de los "
                                 "cauces frente a las cuatro caracteristicas "
                                 "del num. 4.1.1.3.7 a)",
        ),
    ),

    # --- VE-5 (lote catlic, Fase 0-bis) --- LA ZONA SISMICA DE AASHTO, que
    # NO es la de E.030 ('ZONA_SISMICA_LA_UNION' es la 4 de E.030, por
    # distrito): AASHTO asigna la zona por S_D1 (3.10.6, Tabla 3.10.6-1). La
    # usa la Fase 0-bis para saber si 10.5.4.2 exige evaluar la licuefaccion.
    # Sin valor: la hoja de ruta (Sec. 9.2, nota VE3-20) dice que no es dato
    # del proyecto y que la revision de VE-3.15 la ESTIMO en Zona 4 con una
    # lectura propia de S1 que el EMS tiene que confirmar. Mientras no se
    # lea, la Fase 0-bis no supone una zona 1 o 2.
    "zona_sismica_aashto": DatoSitio(
        valor=None,
        concepto="Zona sismica de AASHTO LRFD (1 a 4), asignada por S_D1 con "
                 "la Tabla 3.10.6-1. No es la zona de E.030",
        procedimiento="S_D1 = F_v · S_1 (Ec. 3.10.4.2-6), con S_1 leido del "
                      "mapa de aceleraciones espectrales a 1.0 s sobre las "
                      "coordenadas de la obra y F_v de la clase de sitio; la "
                      "zona sale de la Tabla 3.10.6-1",
        fuente="AASHTO LRFD 9a ed., 3.10.6 «Seismic Performance Zones» y "
               "Tabla 3.10.6-1, pag. impresa 3-108 (PDF 162): «Each bridge "
               "shall be assigned to one of the four seismic zones in "
               "accordance with Table 3.10.6-1 using the value of SD1»",
        trazabilidad=(
            "NO SE HA HECHO LA LECTURA CONFIRMADA. La revision de VE-3.15 "
            "estimo S_D1 de 0.63 a 1.13 (Zona 4) con S_1 de 0.47 g leido por "
            "ella misma del mapa, y Zona 3 aun en roca B "
            "(proceso/planes_mejora/ve3_estado/verificaciones_del_dueno/"
            "sismo_cabezal_que_se_pasa.md); depende ademas de la clase de "
            "sitio, que esta sin medir ('clase_sitio'). Mientras falte, la "
            "Fase 0-bis no supone zona 1 ni 2 (hoja de ruta, Sec. 9.2, nota "
            "VE3-20, sobre la exencion de 11.5.4.2)"),
        ambito=AMBITO_CORREDOR,
        verificacion_pendiente=(
            "Leer S_1 del mapa con las coordenadas del corredor, cerrar la "
            "clase de sitio y declarar la zona"),
        # nivel: lo consume `ML_licuefaccion` (Fase 0-bis), que la corrida
        #        de perfil difiere entera (MODULOS_DIFERIDOS_POR_ALCANCE).
        nivel=NIVEL_EXPEDIENTE,
        forma=FORMA_INT,
        positivo=True,
        resolucion=DeEnsayo(
            ensayo="lectura de S_1 del mapa de aceleraciones espectrales y "
                   "clase de sitio medida (AASHTO 3.10.4.2 y 3.10.6)",
            trazabilidad_exigida="el mapa y la coordenada de la lectura de "
                                 "S_1, la clase de sitio y el F_v con que se "
                                 "obtuvo S_D1",
        ),
    ),

    # --- VE-7 lote B, B11 (ficha VE5-CAT-02; decision del consultor Fable,
    # triaje VE-7, 2026-11-20) --- LA REGION PLUVIAL DEL CORREDOR, que la
    # Tabla Nº 34 usa para fijar la seccion minima de la cuneta. Es un hecho
    # del sitio (cambia al mover la obra, no al cambiar de proyectista) que
    # entrega el estudio hidrologico, y OPCIONAL: sin el, la Fase 10 sigue
    # con la fila que 'seccion_cuneta' supone y avisa de que no la verifico.
    "precipitacion_anual_corredor_mm": DatoSitio(
        valor=None,
        concepto="Precipitacion anual del corredor, en mm/año, con la que se "
                 "lee la region pluvial de la Tabla Nº 34 (seca, lluviosa, "
                 "muy lluviosa de 1600 a 3000 o mas de 3000 mm/año) y con "
                 "ella la seccion minima de la cuneta",
        procedimiento="Precipitacion total anual del corredor del estudio "
                      "hidrologico (serie de las estaciones de la zona, con "
                      "el regimen que el proyecto adopte para la cuneta: el "
                      "del año del fenomeno El Niño si asi lo fija, como "
                      "hace 'long_max_cuneta')",
        fuente="Manual de Hidrologia, Hidraulica y Drenaje (MTC), num. "
               "4.1.2.1 c), Tabla Nº 34, pag. impresa 178 (PDF 181), cita "
               "MC_HHD.4.1.2.1c#T34: las cuatro filas por region pluvial en "
               "mm/año",
        trazabilidad=(
            "SIN LECTURA EN EL REPOSITORIO: el expediente no trae el estudio "
            "hidrologico que la daria. Se declara por sesion (sitio.json) con "
            "la estacion, el periodo de la serie y si es el año FEN o el "
            "promedio"),
        ambito=AMBITO_CORREDOR,
        verificacion_pendiente=(
            "Declarar la precipitacion anual del estudio hidrologico; sin "
            "ella la Fase 10 avisa «fila no verificada»"),
        # nivel: lo consume `M10.capacidad_cuneta`, de la Fase 10, que corre a
        #        perfil. Es OPCIONAL y sin valor de archivo: ninguna corrida
        #        lo invoca hasta que se declara (censo de
        #        tests/test_ext10_multiobra.py, DATOS_OPCIONALES_SIN_VALOR).
        nivel=NIVEL_PERFIL,
        forma=FORMA_FLOAT,
        positivo=True,
        opcional=True,
        resolucion=DeEnsayo(
            ensayo="precipitacion anual del corredor del estudio "
                   "hidrologico",
            trazabilidad_exigida="la estacion o estaciones, el periodo de la "
                                 "serie y si es la del año FEN o la "
                                 "promedio",
        ),
    ),

    "existe_informacion_secundaria_tramo": DatoSitio(
        valor=None,
        concepto="Si existe informacion secundaria (estudios geotecnicos "
                 "previos) en el tramo del proyecto, que es lo que el num. "
                 "4.2 del Manual de Suelos pone POR DELANTE de abrir "
                 "calicatas nuevas en estudios a nivel de perfil",
        procedimiento="Inventario de gabinete: estudios geotecnicos previos "
                      "del tramo (expedientes viales anteriores, estudios "
                      "municipales o regionales, EMS vecinos)",
        fuente="Manual de Suelos, num. 4.2, parrafo posterior al Cuadro 4.1 "
               "(pag. impresa 29, PDF 30), cita MS.4.2#PERFIL: «se utilizará "
               "información secundaria existente en el tramo del proyecto, "
               "de no existir información secundaria...»",
        trazabilidad=(
            "POR QUE SE DECLARA VACIO: `COND-PERFIL-SIN-INFO-SECUNDARIA` "
            "resuelve a esta clave y hasta el triage de T2 la clave no "
            "estaba declarada en ningun archivo. Es un HECHO del tramo -- "
            "hay o no hay estudios previos --, no una eleccion: se cierra "
            "con el inventario, no con un criterio. El orden de prelacion "
            "es de la fuente: primero la informacion secundaria y, solo de "
            "no existir, calicatas del Cuadro 4.1 cada 4.0 km a nivel de "
            "perfil"),
        ambito=AMBITO_CORREDOR,
        verificacion_pendiente=(
            "Cerrar el inventario de gabinete y declarar si/no con el "
            "listado de lo consultado y, si existe, que estudio se usa como "
            "informacion secundaria"),
        # nivel: ARGUMENTO, no medida: ningun modulo lo consume; el num. 4.2 del
        #        Manual de Suelos lo pide para el espaciamiento de calicatas a nivel
        #        de perfil. Censado en DATOS_SIN_CONSUMIDOR_Y_SIN_MEDIDA
        nivel=NIVEL_PERFIL,
        forma=FORMA_CATEGORIA,
        opciones=(SI, NO),
        resolucion=DeEnsayo(
            ensayo="inventario de gabinete de estudios geotecnicos previos "
                   "del tramo",
            trazabilidad_exigida="el listado de fuentes consultadas y, si "
                                 "existe informacion secundaria, cual y "
                                 "donde esta archivada",
        ),
    ),

    # --- paso 5 --- El suelo bajo la losa inferior del marco, para el
    # portico sobre resortes de Winkler: el CBR del terreno natural MAS
    # DEBIL del estudio y el del material de reemplazo sobre el que apoya la
    # obra. De cada uno sale un k por la Figura 14.1 del Manual de Suelos
    # (`M8.modulo_de_reaccion_del_cbr`); los dos son los extremos del rango
    # de la envolvente ('reaccion_suelo_portico' [A]). Ninguno es un k medido.
    "cbr_fundacion_natural_min_pct": DatoSitio(
        valor=7.19,
        concepto="CBR del terreno natural mas debil del corredor (95 % de "
                 "la maxima densidad seca, 0.1 in de penetracion), en %",
        procedimiento="Ensayo CBR de laboratorio sobre la muestra de la "
                      "calicata, compactada al 95 % del Proctor modificado; "
                      "el menor de las cinco calicatas del estudio",
        fuente="Manual de Suelos (MTC): el CBR es el ensayo con que el "
               "Manual entra en la Figura 14.1 (num. 14.1.1, cita "
               "MS.14.1.1#FIGURA_14_1) y en la categoria de la sub rasante "
               "(num. 4.4)",
        trazabilidad=(
            "Estudio de suelos del proyecto, calicata C-4 (progresiva 3+170; "
            "reubicada a 60 m del eje, frente al PK 3+234), estrato de 0.15 "
            "a 1.50 m, ML-CL (A-4), con el nivel freatico a 1.5 m: CBR 95 %, "
            "0.1 in = 7.19 % (MDS 1.935 g/cm3, w_opt 11.00 %). Las otras "
            "cuatro dan 14.96 (C-1), 15.36 (C-2), 8.72 (C-3) y 7.55 % (C-5). "
            "Transcrito en D:/Modelado via/ESTUDIOS BASE/ESTUDIO DE SUELOS/"
            "RESUMEN_RESULTADOS_ESTUDIO_DE_SUELOS.md, seccion 3, desde los "
            "ensayos en PDF de esa carpeta. La humedad natural de C-4 pasa su "
            "limite liquido (finos blandos y saturados): el suelo en sitio es "
            "mas blando que la probeta compactada"),
        ambito=AMBITO_CORREDOR,
        reemplazado_por="Un ensayo de placa (ASTM D 1196 / AASHTO T 222, los "
                        "que nombra el num. 14.1.1) en el fondo de excavacion "
                        "de cada obra",
        # nivel: lo consume el portico del marco (`M8.apoyos_del_portico`),
        #        que es de expediente; la corrida de perfil no lo invoca.
        nivel=NIVEL_EXPEDIENTE,
        forma=FORMA_FLOAT,
        positivo=True,
        resolucion=DeEnsayo(
            ensayo="CBR de laboratorio al 95 % de la MDS (Proctor "
                   "modificado), 0.1 in, de las calicatas del estudio",
            trazabilidad_exigida="la calicata, el estrato y el informe de "
                                 "laboratorio del CBR menor",
        ),
    ),

    "cbr_material_reemplazo_pct": DatoSitio(
        valor=21.99,
        concepto="CBR del material de reemplazo bajo cada alcantarilla (95 % "
                 "de la maxima densidad seca, 0.1 in de penetracion), en %",
        procedimiento="Ensayo CBR de laboratorio sobre el material de la "
                      "cantera, compactado al 95 % del Proctor modificado",
        fuente="Manual de Suelos (MTC): el CBR es el ensayo con que el "
               "Manual entra en la Figura 14.1 (num. 14.1.1, cita "
               "MS.14.1.1#FIGURA_14_1)",
        trazabilidad=(
            "Cantera Sojo-Sullana (GW, grava bien graduada; informe "
            "«024-2025», marzo de 2026): CBR 95 %, 0.1 in = 21.99 % (MDS "
            "2.106 g/cm3, w_opt 8.75 %). El estudio de suelos del proyecto "
            "manda reemplazar 0.60 m del suelo bajo cada alcantarilla con ese "
            "afirmado compactado al 95 % (mitigacion de la licuefaccion). "
            "Transcrito en D:/Modelado via/ESTUDIOS BASE/ESTUDIO DE SUELOS/"
            "RESUMEN_RESULTADOS_ESTUDIO_DE_SUELOS.md, secciones 3 y 5. Es "
            "tambien el `cbr_subrasante` del CSV (la corona del terraplen)"),
        ambito=AMBITO_CORREDOR,
        reemplazado_por="Un ensayo de placa (ASTM D 1196 / AASHTO T 222) "
                        "sobre el reemplazo compactado de cada obra",
        # nivel: lo consume el portico del marco (`M8.apoyos_del_portico`),
        #        que es de expediente; la corrida de perfil no lo invoca.
        nivel=NIVEL_EXPEDIENTE,
        forma=FORMA_FLOAT,
        positivo=True,
        resolucion=DeEnsayo(
            ensayo="CBR de laboratorio al 95 % de la MDS (Proctor "
                   "modificado), 0.1 in, del material de la cantera",
            trazabilidad_exigida="la cantera y el informe de laboratorio",
        ),
    ),

    # --- cierre C2 --- EL REEMPLAZO BAJO CADA ALCANTARILLA, en sus dos
    # dimensiones. Los consume el metrado (`M12.renglones_cama_y_reemplazo`
    # y la excavacion del paso 11.2).
    "espesor_reemplazo_bajo_alcantarilla_m": DatoSitio(
        valor=0.60,
        concepto="Espesor del material de reemplazo (afirmado compactado) "
                 "bajo cada alcantarilla, en m",
        procedimiento="Recomendacion del estudio de suelos del proyecto, "
                      "como mitigacion de la licuefaccion de la fundacion",
        fuente="Estudio de mecanica de suelos del proyecto (E.050 Art. 38: "
               "el analisis de licuacion y su mitigacion son del PR del EMS, "
               "cita E050.38.3)",
        trazabilidad=(
            "Estudio de suelos del proyecto, seccion 5 (recomendaciones): "
            "«Reemplazo del suelo bajo cada alcantarilla con 0,60 m de "
            "afirmado de la cantera Sojo (GW), compactado al 95 % del Proctor "
            "modificado. La capa sobresale 0,50 m a cada lado de la obra y "
            "va sobre geotextil no tejido». Es la mitigacion de la "
            "licuefaccion que declaran las globales (`licuefaccion_ems`). "
            "Transcrito en D:/Modelado via/ESTUDIOS BASE/ESTUDIO DE SUELOS/"
            "RESUMEN_RESULTADOS_ESTUDIO_DE_SUELOS.md, seccion 5"),
        ambito=AMBITO_CORREDOR,
        reemplazado_por="El espesor de reemplazo de los planos de cada obra",
        nivel=NIVEL_EXPEDIENTE,
        forma=FORMA_FLOAT,
        positivo=True,
        resolucion=DeEnsayo(
            ensayo="la recomendacion de reemplazo del estudio de suelos",
            trazabilidad_exigida="la seccion del estudio que la fija",
        ),
    ),

    "sobreancho_reemplazo_bajo_alcantarilla_m": DatoSitio(
        valor=0.50,
        concepto="Lo que el material de reemplazo sobresale a CADA lado del "
                 "ancho exterior de la obra, en m",
        procedimiento="Recomendacion del estudio de suelos del proyecto, "
                      "como mitigacion de la licuefaccion de la fundacion",
        fuente="Estudio de mecanica de suelos del proyecto (E.050 Art. 38, "
               "cita E050.38.3)",
        trazabilidad=(
            "Estudio de suelos del proyecto, seccion 5 (recomendaciones): "
            "«Reemplazo del suelo bajo cada alcantarilla con 0,60 m de "
            "afirmado de la cantera Sojo (GW), compactado al 95 % del Proctor "
            "modificado. La capa sobresale 0,50 m a cada lado de la obra y "
            "va sobre geotextil no tejido». Es la mitigacion de la "
            "licuefaccion que declaran las globales (`licuefaccion_ems`). "
            "Transcrito en D:/Modelado via/ESTUDIOS BASE/ESTUDIO DE SUELOS/"
            "RESUMEN_RESULTADOS_ESTUDIO_DE_SUELOS.md, seccion 5"),
        ambito=AMBITO_CORREDOR,
        reemplazado_por="El ancho de reemplazo de los planos de cada obra",
        nivel=NIVEL_EXPEDIENTE,
        forma=FORMA_FLOAT,
        no_negativo=True,
        resolucion=DeEnsayo(
            ensayo="la recomendacion de reemplazo del estudio de suelos",
            trazabilidad_exigida="la seccion del estudio que la fija",
        ),
    ),
}


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------

# EL ARCHIVO DEL QUE SALE UN [S] QUE NADIE DECLARO POR SESION. Es el origen
# que la memoria imprime junto a cada dato del repositorio; cualquier otro
# origen es la ruta del `sitio.json` o el nombre de la sesion que lo trajo.
ORIGEN_ARCHIVO = "src/datos_sitio.py"


@dataclass(frozen=True)
class DatoDeclaradoDeSitio:
    """
    Un [S] declarado POR SESION, tal como gobierna esta corrida (EXT-10).

    `dato` es el `DatoSitio` del archivo con el valor y la trazabilidad de
    ESTA obra puestos por `dataclasses.replace` --- o sea, ya sometido a
    `_verificar_dato` por `__post_init__` ---; `fecha` es cuando se hizo la
    lectura o la declaracion, y `origen` de que archivo salio (la ruta del
    `sitio.json`, o «sesion <nombre>»). No es un segundo `DatoSitio` ni un
    objeto `Proyecto`: es la mitad de estado que un [S] no tenia hasta que el
    mismo despliegue tuvo que calcular otra obra (EXT-V-01).
    """
    dato: DatoSitio
    fecha: str
    origen: str


# LAS DECLARACIONES POR SESION, en memoria de proceso, con el mismo nombre y
# la misma regla que `criterios_adoptados._OVERRIDES`: se pierden al cerrar,
# nunca se confunden con el archivo, y `valor()` las consulta ANTES de mirar
# el archivo. Hasta EXT-10 este modulo no tenia API de escritura A PROPOSITO
# --- el unico camino era construir el `DatoSitio` en el archivo --- porque
# el repositorio era el expediente de UNA obra. La casa nueva (CLAUDE.md,
# taxonomia [S]; v8 §0.7) no cambia eso para la obra del repositorio: cambia
# que OTRA obra pueda traer sus [S] sin editar codigo, y por una sola puerta.
_OVERRIDES: Dict[str, DatoDeclaradoDeSitio] = {}


def verificar_declaracion_de_sitio(clave: str, valor: Any,
                                   trazabilidad: str) -> DatoSitio:
    """
    La guardia de `establecer_dato_dinamico`, EN SECO: comprueba y devuelve
    el `DatoSitio` que gobernaria, sin escribir nada. Hermana de
    `criterios_adoptados.verificar_declaracion`, y por la misma razon: abrir
    una sesion tiene que validar TODO el candidato antes de vaciar lo
    declarado (EXT-A-02), y un solo camino de comprobacion no puede divergir
    de si mismo.

    Rechaza con `KeyError` la clave que el archivo no declara --- un [S] se
    declara por sesion, no se INVENTA por sesion: la ficha (concepto,
    procedimiento, fuente, ambito) sigue viviendo aqui --- y con `ValueError`
    (contrato SIS-E-05, rechazo en la puerta de declaracion) el valor `None`
    (declarar aporta un valor, no lo retira), la trazabilidad vacia (un [S]
    se defiende diciendo donde se leyo; sin eso no hay lectura que repetir)
    y el dato de resolucion `Derivada` (`Z_E030` lo deriva el programa de la
    zona sismica: pisarlo pondria en la memoria un factor que la tabla no da,
    el mismo argumento que EXT-V-04 para los criterios). Todo lo demas ---
    finitud, campos, modo --- lo comprueba `_verificar_dato` al construir el
    candidato por `dataclasses.replace`, que es la MISMA guardia del archivo.
    """
    del_archivo = dato(clave)
    if valor is None:
        raise ValueError(
            f"No se puede declarar '{clave}' con valor None: una declaracion "
            "por sesion aporta un valor, no lo retira. Para retirarla, usa "
            "`quitar_dato_dinamico`; el dato vuelve a lo que dice el archivo"
        )
    if not str(trazabilidad or "").strip():
        raise ValueError(
            f"'{clave}' se declara sin trazabilidad. Un dato de sitio de OTRA "
            "obra se defiende igual que el del archivo: diciendo sobre que "
            "coordenada, mapa, ensayo o lamina se hizo la lectura, para que "
            "un revisor la repita. Sin trazabilidad no hay lectura, hay un "
            "numero"
        )
    if isinstance(del_archivo.resolucion, Derivada):
        raise ValueError(
            f"'{clave}' no se declara: se deriva de "
            f"{', '.join(del_archivo.resolucion.de)}; declare sus entradas. "
            "Un dato de resolucion `derivada` lo calcula el programa desde "
            "otro dato ya determinado, y pisarlo por sesion pondria en la "
            f"memoria un valor que ninguna tabla sostiene "
            f"({del_archivo.resolucion.regla})"
        )
    # `replace` construye un DatoSitio nuevo y `__post_init__` corre
    # `_verificar_dato`: finitud, campos obligatorios, modo y nivel, con los
    # mismos mensajes que al importar el archivo.
    return replace(del_archivo, valor=valor, trazabilidad=str(trazabilidad).strip())


def establecer_dato_dinamico(clave: str, valor: Any, trazabilidad: str,
                             fecha: str, *, origen: str) -> None:
    """
    Declara, SOLO para este proceso, el valor de un dato de sitio de otra
    obra: la unica puerta por la que un [S] entra sin editar `datos_sitio.py`
    (EXT-10, EXT-V-01). Por ella pasan `--datos-sitio sitio.json`, el bloque
    `sitio` de la sesion (`declaracion.restaurar_datos_de_sitio`) y el campo
    de la pestaña 1 de la GUI; ninguno escribe en `_OVERRIDES` por su cuenta.

    `fecha` es obligatoria y es de la LECTURA o de la declaracion, no de la
    corrida: la memoria la imprime junto al valor para que «PGA = 0.30 g»
    lleve dicho cuando y sobre que se leyo. `origen` es el archivo del que
    salio la declaracion, y es lo que la memoria imprime como «Origen» para
    que un [S] de sesion no se lea nunca como uno del repositorio.

    No registra uso: declarar no es usar, igual que en los criterios. El uso
    lo registra `valor()` cuando un modulo de calculo invoca el dato, y por
    eso el registro de EXT-4 sigue diciendo solo lo que la corrida invoco.
    """
    candidato = verificar_declaracion_de_sitio(clave, valor, trazabilidad)
    if not str(fecha or "").strip():
        raise ValueError(
            f"'{clave}' se declara sin fecha. La fecha de la lectura es parte "
            "de la trazabilidad de un [S] declarado por sesion: sin ella la "
            "memoria no puede decir cuando se leyo el mapa o se hizo el ensayo"
        )
    _OVERRIDES[clave] = DatoDeclaradoDeSitio(dato=candidato,
                                             fecha=str(fecha).strip(),
                                             origen=str(origen))


def quitar_dato_dinamico(clave: str) -> None:
    """Retira la declaracion por sesion de un dato (vuelve a lo del archivo)."""
    _OVERRIDES.pop(clave, None)


def limpiar_datos_dinamicos() -> None:
    """
    Retira todas las declaraciones por sesion. Lo llama
    `declaracion.restaurar_datos_de_sitio(sustituir=True)` al abrir una
    sesion --- abrir la obra B no hereda los [S] de la obra A --- y la fixture
    autouse de `conftest.py`, que fotografia y repone el estado de cada test.
    """
    _OVERRIDES.clear()


def datos_dinamicos() -> Dict[str, DatoDeclaradoDeSitio]:
    """Las declaraciones por sesion vivas, por clave, sin registrar uso."""
    return dict(_OVERRIDES)


def datos_declarados_en_caliente() -> List[str]:
    """Claves con valor declarado por sesion, en orden alfabetico."""
    return sorted(_OVERRIDES)


def datos_pisados_en_caliente() -> List[str]:
    """
    Los declarados por sesion que PISAN un valor del archivo, no un vacio.
    Hermano de `criterios_adoptados.criterios_pisados_en_caliente`, y por la
    misma razon: rellenar un vacio deja el expediente donde estaba, pisar
    sustituye una lectura ya transcrita que sigue en el archivo diciendo
    otra cosa, y la memoria tiene que imprimir las dos.
    """
    return sorted(c for c in _OVERRIDES if DATOS_SITIO[c].valor is not None)


def dato_efectivo(clave: str) -> DatoSitio:
    """
    El dato TAL COMO GOBIERNA el calculo: el declarado por sesion si lo hay,
    el del archivo si no. No registra uso. `dato()` sigue devolviendo lo que
    dice el ARCHIVO, para quien necesite contrastarlo con la declaracion.
    """
    if clave in _OVERRIDES:
        return _OVERRIDES[clave].dato
    return dato(clave)


def origen_de(clave: str) -> str:
    """De que archivo sale el valor que gobierna: el del repositorio, o el
    de la sesion / el `sitio.json` que lo declaro."""
    dato(clave)
    if clave in _OVERRIDES:
        return _OVERRIDES[clave].origen
    return ORIGEN_ARCHIVO


def fecha_de(clave: str) -> str:
    """La fecha de la declaracion por sesion, o vacia si gobierna el archivo."""
    dato(clave)
    if clave in _OVERRIDES:
        return _OVERRIDES[clave].fecha
    return ""


def valor(clave: str) -> Any:
    """
    Devuelve el dato de sitio y registra la invocacion.

    Consulta primero lo declarado por sesion (EXT-10) y despues el archivo,
    en el mismo orden que `criterios_adoptados.valor`. Un dato sin leer
    todavia (valor None) lanza `CriterioPendienteError`: la misma regla que
    en los criterios, porque el error que se evita es el mismo -- rellenar
    en silencio lo que nadie ha determinado.
    """
    dato_ = dato(clave)
    _USADOS.add(clave)
    if clave in _OVERRIDES:
        return _OVERRIDES[clave].dato.valor
    if dato_.valor is None:
        raise CriterioPendienteError(
            clave, concepto=dato_.concepto,
            fuente=f"dato de sitio [S] todavia sin leer - {dato_.fuente}",
        )
    return dato_.valor


def valor_si_declarado(clave: str) -> Any:
    """
    --- VE-7 lote B, B11 --- El valor de un [S] OPCIONAL si esta declarado
    (por sesion o en el archivo), registrando el uso; None si no, SIN
    registrarlo --- como `criterios_adoptados.valor_si_declarado` ---: un
    opcional vacio no se uso. Solo para los `opcional=True`: un [S]
    obligatorio se lee con `valor`, que detiene si falta.
    """
    dato_ = dato(clave)
    if not dato_.opcional:
        raise ValueError(
            f"'{clave}' no es un dato de sitio opcional: se lee con "
            "`valor`, que detiene el calculo si falta")
    if clave not in _OVERRIDES and dato_.valor is None:
        return None
    return valor(clave)


def dato(clave: str) -> DatoSitio:
    """El registro completo, sin registrar uso ni exigir valor."""
    if clave not in DATOS_SITIO:
        raise KeyError(
            f"'{clave}' no esta declarado en datos_sitio.py. Ningun dato de "
            "sitio puede usarse sin declararse aqui con su trazabilidad."
        )
    return DATOS_SITIO[clave]


def datos_usados() -> List[str]:
    """
    Las claves que el calculo invoco, ordenadas. Desde EXT-4 es el registro
    de la corrida EN CURSO: `servicio.correr` lo vacia al entrar y lo fotografia
    al salir en `Informe.contexto`.
    """
    return sorted(_USADOS)


def reiniciar_usos() -> None:
    """
    Vacia el registro de usos; hermano de
    `criterios_adoptados.reiniciar_usos` y por la misma razon (PC-09): el
    registro era de proceso y una segunda corrida heredaba los usos de la
    primera. Lo llama `servicio.correr` al entrar.
    """
    _USADOS.clear()


def datos_sin_valor() -> List[str]:
    """
    Los datos declarados pero todavia sin leer. Detienen el calculo. Mira el
    valor EFECTIVO (EXT-10): un [S] vacio del archivo que la sesion de otra
    obra rellena deja de bloquear en esa corrida, y `ContextoCorrida` lo
    fotografia al salir para que el JSON no lo lea del estado vivo.
    """
    return sorted(k for k in DATOS_SITIO if dato_efectivo(k).valor is None
                  and not DATOS_SITIO[k].opcional)


def datos_con_verificacion_pendiente() -> List[str]:
    """Los que tienen valor pero una verificacion documental abierta."""
    return sorted(k for k, d in DATOS_SITIO.items() if d.verificacion_pendiente)


def reporte_datos_sitio(solo_usados: bool = True, *,
                        usados: Optional[Iterable[str]] = None,
                        efectivos: Optional[Any] = None,
                        sin_valor: Optional[Iterable[str]] = None) -> str:
    """
    Bloque de declaracion de datos de sitio para el reporte final, hermano de
    `criterios_adoptados.reporte_criterios`.

    Con solo_usados=True lista unicamente los datos que el calculo invoco: la
    memoria declara lo que sostiene sus numeros, no el catalogo completo.
    `usados` es la foto de una corrida (`ContextoCorrida.datos_usados`) y
    sustituye al registro vivo: es lo que `cli.volcar` pasa desde EXT-4.
    `efectivos` es la otra mitad de la foto (`ContextoCorrida.datos_efectivos`,
    EXT-10): el valor, la trazabilidad, la fecha y el ORIGEN con que gobierno
    cada dato; sin ella se imprime lo que dice el archivo, que es lo que
    gobierna cuando nadie declaro nada por sesion.
    """
    if usados is None:
        usados = _USADOS
    claves = sorted(set(usados) if solo_usados else set(DATOS_SITIO))
    if not claves:
        return "No se invoco ningun dato de sitio."

    out = ["=" * 78,
           "DECLARACION DE DATOS DE SITIO [S]",
           "=" * 78, ""]

    for k in claves:
        d = DATOS_SITIO[k]
        foto = efectivos[k] if efectivos is not None else None
        valor_ = foto.valor if foto is not None else d.valor
        trazabilidad = foto.trazabilidad if foto is not None else d.trazabilidad
        origen = foto.origen if foto is not None else ORIGEN_ARCHIVO
        out.append(f"[{d.etiqueta}] {k} = {valor_!r}")
        out.append(f"     Concepto      : {d.concepto}")
        out.append(f"     Procedimiento : {d.procedimiento}")
        out.append(f"     Fuente        : {d.fuente}")
        out.append(f"     Trazabilidad  : {trazabilidad}")
        out.append(f"     Ambito        : {d.ambito}")
        out.append(f"     Origen        : {origen}")
        if foto is not None and foto.declarado_en_caliente:
            out.append(f"     Declarado (sesion) el {foto.fecha}; el archivo "
                       f"dice {d.valor!r}")
        if d.reemplazado_por:
            out.append(f"     Se sustituye por: {d.reemplazado_por}")
        if d.verificacion_pendiente:
            out.append(f"     >> VERIFICAR  : {d.verificacion_pendiente}")
        out.append("")

    pendientes = [k for k in claves if DATOS_SITIO[k].verificacion_pendiente]
    if pendientes:
        out.append("-" * 78)
        out.append("ADVERTENCIA: los siguientes datos de sitio tienen la")
        out.append("trazabilidad incompleta y no deben citarse como cerrados:")
        for k in pendientes:
            out.append(f"  - {k}")
        out.append("-" * 78)

    # La seccion «SIN LEER» tambien es foto desde EXT-10: una sesion puede
    # rellenar un vacio del archivo, y el volcado de una corrida no puede
    # cambiar con lo que se declare despues (regla EXT-4; auditoria
    # adversarial de EXT-10). Sin foto se lee el estado vivo, como antes.
    sin_leer = sorted(sin_valor) if sin_valor is not None else datos_sin_valor()
    if sin_leer:
        out.append("")
        out.append("-" * 78)
        out.append("SIN LEER: detienen el calculo en cuanto se invocan")
        for k in sin_leer:
            out.append(f"  - {k}: {DATOS_SITIO[k].procedimiento}")
        out.append("-" * 78)

    return "\n".join(out)


# ---------------------------------------------------------------------------
# La advertencia de corredor (EXT-10)
# ---------------------------------------------------------------------------

def advertencia_de_corredor(proyecto: str, corredor: str,
                            origen: str) -> Optional[str]:
    """
    El aviso de que los datos de sitio de esta corrida son los de la obra
    del REPOSITORIO, o `None` si otra obra los declaro por sesion.

    Es una funcion PURA de texto, sin estado: la llaman la CLI (consola) y
    M11 (memoria) con el corredor EFECTIVO de la corrida y su origen, ambos
    leidos del `ContextoCorrida`; M11 no compara nada por su cuenta.

    LA REGLA ES POR ORIGEN Y NO POR TEXTO, y eso lo decidio la auditoria
    adversarial de EXT-10. La primera version comparaba el nombre del
    proyecto con el corredor por contencion normalizada, y fallaba en las
    dos direcciones: el corredor del archivo es una descripcion («terraplen
    de ~5 km de la Fase 0-bis…») que ningun nombre de obra contiene, de
    modo que la propia obra del repositorio recibia el aviso siempre; y un
    proyecto con nombre corto («A», «km») o sin nombre no lo recibia nunca.
    Dos rotulos escritos por personas no se pueden comparar con provecho.
    Lo que SI se sabe con certeza es de donde salio el corredor: si gobierna
    desde `datos_sitio.py`, los [S] son los de la obra del repositorio, y
    el aviso lo dice --- con el nombre del proyecto si lo hay --- para que
    correr la obra B con los datos de A no pase en silencio (EXT-V-01). Si
    otra obra los declaro por sesion, con trazabilidad y fecha, la sesion
    ES el proyecto y no hay nada que advertir. No bloquea y no va al JSON.
    """
    if origen != ORIGEN_ARCHIVO:
        return None
    nombre = (f"el proyecto se llama «{proyecto}» y" if str(proyecto or "").strip()
              else "el proyecto no tiene nombre y")
    return (f"Advertencia de corredor: {nombre} los [S] de esta corrida "
            f"gobiernan desde {ORIGEN_ARCHIVO}, que es la obra del repositorio "
            f"(corredor «{corredor}»). Si esta memoria es de otra obra, declare "
            "sus [S] con --datos-sitio sitio.json (CLI) o en el campo de sitio "
            "de la pestaña 1 (GUI), con su trazabilidad y su fecha; "
            "datos_sitio.py no se edita")


def _coherencia_de_datos_sitio() -> None:
    """
    Somete TODO el archivo a la guardia al importar, igual que
    `criterios_adoptados._coherencia_de_etiquetas()`.

    Es redundante con `__post_init__` -- que ya valido cada entrada al
    construirla -- y se conserva por dos razones: deja la simetria a la vista
    de quien compare los dos archivos, y da el mensaje CON LA CLAVE del
    diccionario, que `__post_init__` no puede conocer porque a esa altura la
    entrada todavia no tiene nombre.
    """
    for clave, d in DATOS_SITIO.items():
        try:
            _verificar_dato(d)
        except ValueError as e:
            raise ValueError(f"datos_sitio['{clave}']: {e}") from None


_coherencia_de_datos_sitio()


if __name__ == "__main__":
    valor("PGA_roca_B")
    print(reporte_datos_sitio(solo_usados=False))
