"""
declaracion.py
==============
DECLARAR desde la ventana, y dejar escrito de donde salio el valor.

La regla R1 del plan `docs/hoja_de_ruta_correcciones_v12.md`, entera
---------------------------------------------------------------------
    «La tabla es [N], la eleccion de fila es [A]. Elegir una fila NO convierte
    la eleccion en norma. La ventana escribe un criterio [A] cuyo valor
    PROVIENE DE la fila X de la tabla T.»

De ahi salen las dos mitades de este modulo, y por eso son dos y no una:

  1. EL VALOR entra al calculo por `criterios_adoptados.establecer_valor_dinamico`,
     que es el UNICO camino de declaracion en caliente y que somete lo
     declarado a `_verificar_criterio`, la misma guardia que corre al importar
     el archivo. Aqui no hay un segundo camino: este modulo no escribe en
     `_OVERRIDES`, no reasigna `CRITERIOS` y no toca el archivo fuente.
  2. LA PROCEDENCIA -- fila, valor, alternativas descartadas, cita y fecha --
     se registra APARTE, en este modulo, porque `Criterio` no tiene donde
     guardarla y porque no es parte del valor: es parte de como se llego a el.
     La memoria la imprime junto al valor; sin ella, «6.0 m/s» y «6.0 m/s
     porque es la fila Concreto de la Tabla N 10, descartando 3.0» son la
     misma linea en la pagina y no son la misma decision.

ESCRIBIR EL ARCHIVO DE CRITERIOS ES UNA ACCION APARTE Y EXPLICITA, y no esta
aqui: la hace `criterios_adoptados.escribir_valor_en_archivo`, que la GUI
llama detras de una confirmacion propia. Declarar para la corrida y fijar el
expediente son dos decisiones distintas y este modulo solo hace la primera.

Que NO se declara desde la ventana
----------------------------------
Solo los CRITERIOS. Una columna del CSV es un dato por punto y su sitio es el
CSV; un dato de sitio es un hecho determinado por un procedimiento y no se
elige en un formulario. En los dos casos la ventana muestra todo y no deja
declarar, diciendo de donde tiene que venir el valor: es la regla R4 aplicada
a la variable entera en vez de a una fila.

Desde EXT-10 (EXT-V-01) un [S] de OTRA OBRA si entra al proceso, pero por
SESION y no por la ventana: el bloque `sitio` de la sesion JSON (formato 3)
o `--datos-sitio sitio.json`, con valor, trazabilidad y fecha, por la unica
puerta `datos_sitio.establecer_dato_dinamico`. Este modulo pone la mitad que
le toca --- `restaurar_datos_de_sitio` y `estado_de_sitio_de_sesion`, gemelas
de `restaurar_sesion` y `estado_de_sesion` --- porque es quien ya sabe abrir
una sesion en seco, vaciar y volcar sin dejar nada a medias (EXT-A-02).
`datos_sitio.py`, el archivo, sigue sin escribirse nunca desde el programa.

R4, en el camino de declaracion
-------------------------------
    «Cuando una fila depende de un dato que el proyecto no tiene, la ventana
    PIDE o BLOQUEA. Nunca elige.»

Aqui eso es un rechazo: `declarar_desde_tabla` comprueba la disponibilidad de
CADA fila y de CADA columna elegida, y si alguna no es `Elegible` no declara
nada y explica que falta. No hay «elegir igual y avisar»: un valor declarado
sobre una fila cuyo dato no existe es exactamente la eleccion en silencio que
la regla prohibe.

Regla de uso
------------
    from src import declaracion as dec

    dec.declarar_desde_tabla("ke_entrada", 0.5,
                             filas=("concreto_headwall_square_edge",))
    dec.procedencia_de("ke_entrada").alternativas_descartadas
    dec.validar_en_rango("v_max_concreto_eleccion", 7.0).estado
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src import criterios_adoptados as _ca
from src import datos_sitio as _ds
from src import variables_entrada as _ve
from src import ventana_normativa as _vn
from src.modelos import DeCatalogo, DeTabla, EnRango, ModoDeResolucion, Poblacion
from src.normativa import registro as _registro
from src.tolerancias import TOL_UMBRAL_NORMATIVO
from src.normativa.esquema import (BandaDeInterpolacion, ConjuntoDeMaximos,
                               IntervaloAdmisible, PisoUnico, TechoUnico)


# ===========================================================================
# La procedencia
# ===========================================================================

@dataclass(frozen=True)
class AlternativaDescartada:
    """
    Una fila (o columna) que estaba sobre la mesa y no se eligio.

    `motivo` distingue tres cosas que no son iguales: la alternativa que se
    podia elegir y no se eligio, la que el calculo no usa (y la fuente si
    imprime), y la que ni siquiera era elegible porque le falta un dato. Sin
    la distincion, una memoria que liste «alternativas descartadas» sugiere
    que las tres se compararon, y dos de ellas no se podian comparar.
    """
    id: str
    etiqueta: str
    valor: str
    motivo: str


@dataclass(frozen=True)
class Procedencia:
    """
    De donde salio un valor declarado. Lo que la Sec. 4.3 pide que la memoria
    escriba: fila elegida, valor, alternativas, cita y fecha.

    Es un objeto y no una cadena porque la memoria, el JSON de la sesion y la
    ventana lo necesitan desmontado: componer la frase en el sitio equivocado
    es como nacen dos versiones de la misma procedencia.
    """
    clave: str
    modo: str
    valor: Any
    fecha: str
    cita: str = ""
    cita_id: str = ""
    tabla_id: str = ""
    titulo_de_la_tabla: str = ""
    filas: Tuple[str, ...] = ()
    columnas: Tuple[str, ...] = ()
    filas_legibles: Tuple[str, ...] = ()
    alternativas_descartadas: Tuple[AlternativaDescartada, ...] = ()
    catalogo_id: str = ""
    semantica: str = ""
    frase_del_rango: str = ""
    rotulo_del_rango: str = ""
    aviso: str = ""
    nota: str = ""
    # LA CELDA DE LA QUE SE DICE QUE PROVIENE EL VALOR (EXT-V-02). Se guarda
    # cuando la eleccion nombra una fila y una columna con celda escalar --
    # o una fila con una sola celda numerica --, y es lo que permite que la
    # memoria distinga «proviene de la fila» de «DIFIERE de la celda»: -50
    # se declaraba con la procedencia de la fila 'Square-edge 0.5' de la
    # Tabla C.2 y nada lo desmentia. None cuando la eleccion no tiene celda
    # escalar que citar (F_pga declara filas, n_manning_hdpe un par).
    valor_de_la_celda: Optional[float] = None

    def difiere_de_la_celda(self) -> bool:
        """
        El valor declarado NO es el numero que la celda imprime. Solo puede
        ser verdadero cuando hay celda citada, y `declarar_desde_tabla` la
        cita unicamente para valores numericos: un criterio que declara la
        CLAVE de la fila nunca «difiere».
        """
        return (self.valor_de_la_celda is not None
                and not (_ca._es_real(self.valor)
                         and abs(self.valor - self.valor_de_la_celda)
                         <= TOL_UMBRAL_NORMATIVO))

    def entregable(self) -> bool:
        """
        --- aud2 M-01 --- True si la declaracion trae FECHA y algo que diga
        de donde sale el numero: una nota del proyectista, una cita, una
        tabla o un catalogo. Es un metodo y no solo una funcion de este
        modulo porque la memoria (M11) lo pregunta a la procedencia que le
        llega en el contexto, sin importar `declaracion` (EXT-4).
        """
        if not str(self.fecha or "").strip():
            return False
        return any(str(x or "").strip() for x in (
            self.nota, self.cita, self.tabla_id, self.catalogo_id))

    def documento(self) -> str:
        """
        --- aud2 (pre-vuelo de iter17) --- De que documento sale el valor, en
        una linea, para el renglon «Fuente» de la ficha impresa: la cita, la
        tabla (con su titulo) o el catalogo; si no hay ninguno, la nota del
        proyectista. Cadena vacia si no trae nada.
        """
        if str(self.cita or "").strip():
            return self.cita.strip()
        if self.tabla_id:
            return (f"tabla {self.tabla_id}"
                    + (f" ({self.titulo_de_la_tabla})"
                       if self.titulo_de_la_tabla else ""))
        if self.catalogo_id:
            return f"catalogo {self.catalogo_id}, que NO es una norma"
        return str(self.nota or "").strip()

    def como_texto(self) -> str:
        """
        La procedencia en una linea, como la imprime una memoria. La compone
        esta funcion y no un campo, por lo mismo que `Cita.como_texto`: los
        separadores son del proyecto.
        """
        trozos = [f"declarado el {self.fecha}"]
        if self.filas and self.difiere_de_la_celda():
            trozos.append(f"DIFIERE de la celda ({self.valor_de_la_celda}) de "
                          f"la fila {', '.join(self.filas)} de la tabla "
                          f"{self.tabla_id}: el valor declarado es "
                          f"{self.valor!r} y NO proviene de ella")
        elif self.filas:
            trozos.append(f"proviene de la fila {', '.join(self.filas)} de la "
                          f"tabla {self.tabla_id}")
        elif self.columnas:
            trozos.append(f"proviene de la columna {', '.join(self.columnas)} "
                          f"de la tabla {self.tabla_id}")
        elif self.tabla_id:
            trozos.append(f"proviene de la tabla {self.tabla_id} entera")
        elif self.catalogo_id:
            trozos.append(f"proviene del catalogo {self.catalogo_id}, que NO "
                          "es una norma")
        if self.frase_del_rango:
            trozos.append(f"{self.semantica}: {self.frase_del_rango}")
        if self.cita:
            trozos.append(self.cita)
        if self.alternativas_descartadas:
            descartadas = "; ".join(
                f"{a.id} ({a.valor}){' -- ' + a.motivo if a.motivo else ''}"
                for a in self.alternativas_descartadas)
            trozos.append(f"alternativas descartadas: {descartadas}")
        if self.aviso:
            trozos.append(f"AVISO: {self.aviso}")
        if self.nota:
            trozos.append(self.nota)
        return " · ".join(trozos)


# El libro de procedencias de la corrida. Hermano de
# `criterios_adoptados._OVERRIDES` y con su misma vida: vale para ESTA corrida
# y no viaja al archivo. Se mantiene aparte del valor porque el valor tiene
# guardia propia y la procedencia no es un valor.
_PROCEDENCIAS: Dict[str, Procedencia] = {}


def procedencia_de(clave: str) -> Optional[Procedencia]:
    """La procedencia registrada de una clave, o None si no se declaro aqui."""
    return _PROCEDENCIAS.get(clave)


def procedencias() -> Dict[str, Procedencia]:
    """Todas las procedencias de la corrida, por clave."""
    return dict(_PROCEDENCIAS)


def olvidar(clave: str) -> None:
    """
    Retira la declaracion de la corrida: el valor Y su procedencia.

    Las dos juntas y en una sola funcion, porque separarlas dejaria una
    procedencia hablando de un valor que ya no gobierna nada, que es peor que
    no tener procedencia.
    """
    _ca.quitar_valor_dinamico(clave)
    _PROCEDENCIAS.pop(clave, None)


def limpiar() -> None:
    """Retira todas las procedencias. No toca los valores: eso es `olvidar`."""
    _PROCEDENCIAS.clear()


def olvidar_procedencia(clave: str) -> None:
    """
    Retira SOLO la procedencia de una clave, dejando el valor.

    Es lo que corresponde cuando un valor entra por un camino SIN
    procedencia sobre una clave que la tenia --- el campo de texto de la
    pestaña 2, o «Importar decisiones» con una clave que la sesion trae sin
    procedencia ---: la procedencia vieja hablaria de un numero que ya no
    gobierna, con su `valor` impreso al lado del nuevo. Encontrado por la
    auditoria adversarial de EXT-4 como el defecto EXT-A-02 por otra puerta.
    """
    _PROCEDENCIAS.pop(clave, None)


def origen_del_criterio(clave: str) -> str:
    """
    --- aud2 B-02 --- De donde sale el valor de un criterio, en una linea,
    para la procedencia de una `Magnitud` de la memoria.

    Se lee de la FICHA y de la SESION, nunca se escribe a mano en el paso:
    el paso del empuje imprimia fijo «ensayo» del relleno sobre
    'phi_relleno_trasdos', que es un [A] sin valor en su ficha (fuente
    PENDIENTE) y que en la corrida vale lo que la sesion declara. La memoria
    afirmaba un ensayo que no existe, 348 veces.

    Reglas:
      * declarado en la sesion, con procedencia: «[A] declarado para esta
        corrida (declarado el <fecha> · <nota o cita>)»;
      * declarado en la sesion, sin procedencia: «[A] declarado para esta
        corrida, sin procedencia registrada en la sesion»;
      * del archivo: «[A] del archivo de criterios (<fuente>)».
    Si la ficha espera un ENSAYO que lo reemplace (`reemplazado_por`) y la
    procedencia no es de modo `de_ensayo`, se añade «sin ensayo»: el valor
    no sale de el, y la memoria no puede sugerir lo contrario.
    """
    c = _ca.criterio(clave)
    etiqueta = f"[{c.etiqueta}]"
    procedencia = _PROCEDENCIAS.get(clave)
    if _ca.declarado_en_caliente(clave):
        if procedencia is not None:
            texto = (f"{etiqueta} declarado para esta corrida "
                     f"({procedencia.como_texto()})")
        else:
            texto = (f"{etiqueta} declarado para esta corrida, sin "
                     "procedencia registrada en la sesion")
    else:
        fuente = str(c.fuente or "").strip()
        texto = (f"{etiqueta} del archivo de criterios"
                 + (f" ({fuente})" if fuente and fuente != FUENTE_PENDIENTE
                    else ", sin fuente declarada en la ficha"))
    de_ensayo = (procedencia is not None
                 and procedencia.modo == ModoDeResolucion.DE_ENSAYO.value)
    if "ensayo" in str(c.reemplazado_por or "").lower() and not de_ensayo:
        texto += "; sin ensayo"
    return texto


# La fuente de una ficha cuyo valor todavia no tiene respaldo documental.
FUENTE_PENDIENTE = "PENDIENTE"


def procedencia_entregable(procedencia: Optional[Procedencia]) -> bool:
    """
    --- aud2 M-01 --- True si una declaracion de sesion trae una procedencia
    con FECHA y con algo que diga de donde sale el numero: una nota del
    proyectista, una cita, una tabla o un catalogo.

    Es la frontera entre una declaracion de sesion ENTREGABLE --- el valor
    gobierna solo esta corrida, pero la memoria imprime de donde salio y
    cuando, y la sesion lo guarda --- y un TANTEO, un numero puesto para ver
    que pasa sin nada que lo sostenga. La fecha sola no basta: «declarado el
    2026-12-07» no dice por que ese numero y no otro.

    El formato con que una sesion JSON trae la procedencia esta en
    `docs/manual_usuario.md` («Procedencias de los criterios de la sesion»).
    """
    return procedencia is not None and procedencia.entregable()


def _ahora() -> str:
    """La fecha de la declaracion, en ISO 8601 hasta el segundo."""
    return datetime.now().isoformat(timespec="seconds")


# ===========================================================================
# Validacion de un valor contra un rango del registro
# ===========================================================================

class Estado(str, Enum):
    """
    Las tres respuestas posibles, y son tres a proposito.

    `AVISO` no es un `INVALIDO` blando: separa «el valor incumple lo que la
    fuente escribe» de «el valor no incumple nada y la fuente tampoco lo
    escribe». El segundo es el 4.5 m/s dentro de la fila de la Tabla N 10,
    cuyos dos numeros son maximos: 4.5 no pasa de 6.0 -- no incumple -- y no
    es ninguno de los dos valores impresos. Rechazarlo seria inventar una
    prohibicion; callarlo seria dejar que se lea como si la tabla lo dijera.
    """
    VALIDO = "valido"
    AVISO = "aviso"
    INVALIDO = "invalido"


@dataclass(frozen=True)
class ResultadoValidacion:
    """El veredicto de validar al escribir, con el mensaje que se pinta."""
    estado: Estado
    mensaje: str
    frase_del_rango: str = ""
    semantica: str = ""

    @property
    def acepta(self) -> bool:
        """Un aviso NO impide declarar: solo un invalido lo hace."""
        return self.estado is not Estado.INVALIDO


def _como_numero(valor: Any) -> Optional[float]:
    """
    Un real FINITO como float; None para todo lo demas. `bool` queda fuera
    (True pasaria por 1.0); un texto tambien, aunque se lea como numero: el
    parser de la GUI ya entrego lo que habia que entregar, y 'nan' llega
    aqui como TEXTO a proposito (ver `gui.componentes`). Un NaN o un
    infinito numerico tampoco es un numero contra el que validar: es la
    otra mitad del mismo veredicto (PC-14).
    """
    if isinstance(valor, bool):
        return None
    if isinstance(valor, (int, float)) and math.isfinite(valor):
        return float(valor)
    return None


def validar_contra_rango(rango: Any, valor: Any) -> ResultadoValidacion:
    """
    Compara un valor con un rango del registro SEGUN SU TIPO.

    No hay una comparacion generica «minimo <= v <= maximo»: el tipo del rango
    es su semantica, y aplicar la comparacion de un intervalo a un
    `ConjuntoDeMaximos` convierte el primero de dos techos en un piso
    (NOR-HID-04). Cada rama de abajo es la lectura de UNA de las cinco formas
    que el registro declara, y la funcion falla en vez de adivinar si aparece
    una sexta.

    TODAS LAS COMPARACIONES VAN EN LA FORMA MAT-D13 (EXT-5): condicion en
    positivo y NEGADA (`not numero <= techo`), nunca en positivo. Un NaN es
    falso frente a `<=` igual que frente a `>`, y escrita en positivo la rama
    de `ConjuntoDeMaximos` lo dejaba caer en la lectura intermedia --- un
    AVISO ambar para lo que no es un numero ---. `_como_numero` lo atrapa
    antes; la forma negada es lo que impide que vuelva a pasar si algo lo
    esquiva.
    """
    frase = _vn.frase_del_rango(rango)
    semantica = type(rango).__name__
    numero = _como_numero(valor)
    if numero is None:
        return ResultadoValidacion(
            Estado.INVALIDO,
            f"'{valor}' no es un numero finito, y este valor se acota con un "
            f"rango que la fuente escribe: {frase}", frase, semantica)

    def veredicto(estado: Estado, mensaje: str) -> ResultadoValidacion:
        return ResultadoValidacion(estado, mensaje, frase, semantica)

    fuera = _vn._QUE_PASA_FUERA[rango.que_pasa_fuera]

    if isinstance(rango, IntervaloAdmisible):
        if not rango.minimo <= numero <= rango.maximo:
            return veredicto(Estado.INVALIDO,
                             f"fuera del rango. La fuente escribe: {frase}. Si se "
                             f"sale, {fuera}")
        return veredicto(Estado.VALIDO, f"dentro del rango: {frase}")
    if isinstance(rango, TechoUnico):
        if not numero <= rango.maximo:
            return veredicto(Estado.INVALIDO,
                             f"por encima del techo. La fuente escribe: {frase}. "
                             f"Si se pasa, {fuera}")
        return veredicto(Estado.VALIDO, f"por debajo del techo: {frase}")
    if isinstance(rango, PisoUnico):
        if not numero >= rango.minimo:
            return veredicto(Estado.INVALIDO,
                             f"por debajo del piso. La fuente escribe: {frase}. "
                             f"Si se baja, {fuera}")
        return veredicto(Estado.VALIDO, f"por encima del piso: {frase}")
    if isinstance(rango, ConjuntoDeMaximos):
        techo = max(rango.valores)
        if not numero <= techo:
            return veredicto(
                Estado.INVALIDO,
                f"pasa del mayor de los maximos que la fuente escribe. "
                f"{frase}. Si se pasa, {fuera}")
        if numero in rango.valores:
            return veredicto(
                Estado.VALIDO,
                f"es uno de los maximos que la fuente escribe. {frase}")
        return veredicto(
            Estado.AVISO,
            f"no pasa del mayor de los maximos, y NO es ninguno de los "
            f"valores que la fuente escribe: es una lectura intermedia del "
            f"proyectista sobre una tabla que no manda interpolar. {frase}")
    if isinstance(rango, BandaDeInterpolacion):
        ordenadas = tuple(b for _, b in rango.puntos)
        if not min(ordenadas) <= numero <= max(ordenadas):
            return veredicto(
                Estado.INVALIDO,
                f"fuera de la banda que la fuente define. {frase}. Fuera de ella, "
                f"{fuera}")
        return veredicto(
            Estado.AVISO,
            f"cae dentro de la banda, pero la fuente no acota este valor: "
            f"manda OBTENERLO por interpolacion desde su abscisa. {frase}")
    raise TypeError(
        f"{semantica} no es un rango del registro: validar un valor contra un "
        "rango se hace por su tipo, nunca comparando dos numeros sueltos")


def validar_en_rango(clave: str, valor: Any) -> ResultadoValidacion:
    """
    Valida AL ESCRIBIR el valor de una variable `en_rango`.

    Al escribir y no al calcular: es lo que pide la Sec. 4.3, y la diferencia
    es que el proyectista corrige el numero mientras lo esta pensando, en vez
    de descubrir tres pantallas mas tarde que la corrida se detuvo.
    """
    v = _ve.variable(clave)
    if not isinstance(v.resolucion, EnRango):
        raise ValueError(
            f"'{clave}' se resuelve `{v.modo.value}`, no `en_rango`: no hay "
            "rango contra el que validar")
    return validar_contra_rango(_ve.rango_de(clave), valor)


# ===========================================================================
# Declarar
# ===========================================================================

def _exigir_declarable(clave: str) -> None:
    v = _ve.variable(clave)
    if v.poblacion is not Poblacion.CRITERIO:
        raise ValueError(
            f"'{clave}' no se declara desde la ventana: "
            f"{_vn._POR_QUE_NO_DECLARABLE[v.poblacion]}")


# ===========================================================================
# Los datos de sitio de la sesion (EXT-10, EXT-V-01)
# ===========================================================================

def estado_de_sitio_de_sesion() -> Dict[str, Any]:
    """
    Los [S] declarados por sesion, listos para `json.dump`: el bloque `sitio`
    de la sesion formato 3. Gemela de `estado_de_sesion`. Cada entrada lleva
    el valor, la trazabilidad de ESA lectura y su fecha, que es exactamente
    lo que `datos_sitio.establecer_dato_dinamico` exige para reponerla.
    """
    return {"valores": {
        clave: {"valor": declarado.dato.valor,
                "trazabilidad": declarado.dato.trazabilidad,
                "fecha": declarado.fecha,
                # El archivo REAL del que salio (auditoria adversarial de
                # EXT-10): sin el, el hijo del PDF imprimia como origen su
                # sesion temporal de trabajo.
                "origen": declarado.origen}
        for clave, declarado in _ds.datos_dinamicos().items()}}


def restaurar_datos_de_sitio(bloque: Any, *, sustituir: bool = True,
                             origen: str,
                             en_seco: bool = False) -> ResultadoDeRestauracion:
    """
    Repone los datos de sitio [S] que una sesion (o un `sitio.json`) trae,
    por el MISMO camino que la GUI y la CLI: `establecer_dato_dinamico`, con
    su guardia. Gemela de `restaurar_sesion`, con las mismas tres fases y por
    las mismas razones (EXT-A-02): (1) EN SECO, cada entrada pasa por
    `verificar_declaracion_de_sitio` y la fecha se exige, de modo que lo
    aceptado y lo rechazado se conocen antes de tocar nada; (2) si
    `sustituir`, se vacia TODO lo declarado por sesion y `retirados` dice
    que se fue --- abrir la obra B no hereda ni el valor ni la fecha de la
    obra A ---; (3) se vuelca solo lo aceptado, con `origen` como archivo
    de procedencia de cada dato.

    `bloque` es `{"valores": {clave: {valor, trazabilidad, fecha[, origen]}}}`:
    si una entrada trae su `origen` (el archivo real del que salio), se
    conserva; si no, el `origen` del bloque entero es el que se escribe. Lo que
    la guardia rechaza sale en `rechazados` con su motivo; un bloque que no
    tiene esa forma es `ValueError` antes de vaciar nada. Con `en_seco=True`
    se hace SOLO la fase (1) y se devuelve la cuenta sin tocar el estado:
    es lo que `servicio.cargar_datos_sitio` usa para rechazar un archivo
    entero sin retirar lo que otra obra tenia declarado.
    """
    if not isinstance(bloque, dict):
        raise ValueError(
            "el bloque de datos de sitio de la sesion no es un objeto con "
            f"claves: trae {type(bloque).__name__}")
    valores = bloque.get("valores", {})
    if not isinstance(valores, dict):
        raise ValueError(
            "el bloque 'valores' de los datos de sitio no es un objeto con "
            f"claves: trae {type(valores).__name__}")

    aceptados: List[Tuple[str, Any, str, str]] = []
    rechazados: List[Tuple[str, str]] = []
    for clave, entrada in valores.items():
        if not isinstance(entrada, dict):
            rechazados.append((clave, "cada dato de sitio es un objeto con "
                                      "valor, trazabilidad y fecha, y este "
                                      f"trae {type(entrada).__name__}"))
            continue
        trazabilidad = entrada.get("trazabilidad", "")
        fecha = str(entrada.get("fecha", "") or "").strip()
        try:
            _ds.verificar_declaracion_de_sitio(clave, entrada.get("valor"),
                                               trazabilidad)
        except (ValueError, KeyError) as exc:
            rechazados.append((clave, str(exc)))
            continue
        if not fecha:
            rechazados.append((clave, "se declara sin fecha: la fecha de la "
                                      "lectura es parte de la trazabilidad "
                                      "de un [S] declarado por sesion"))
            continue
        aceptados.append((clave, entrada.get("valor"), str(trazabilidad), fecha,
                          str(entrada.get("origen") or "").strip() or origen))

    if en_seco:
        return ResultadoDeRestauracion(tuple(clave for clave, *_r in aceptados),
                                       tuple(rechazados), ())

    retirados: Tuple[str, ...] = ()
    if sustituir:
        previas = set(_ds.datos_dinamicos())
        _ds.limpiar_datos_dinamicos()
        retirados = tuple(sorted(previas - {clave for clave, *_r in aceptados}))

    for clave, valor, trazabilidad, fecha, origen_entrada in aceptados:
        _ds.establecer_dato_dinamico(clave, valor, trazabilidad, fecha,
                                     origen=origen_entrada)
    return ResultadoDeRestauracion(tuple(clave for clave, *_r in aceptados),
                                   tuple(rechazados), retirados)


def _tabla_unica(clave: str, tabla_id: Optional[str]) -> str:
    """
    Que tabla se esta usando. Explicita cuando la variable declara varias.

    `DeTabla.tablas` es una tupla porque hay elecciones que se hacen mirando
    dos (las de estribos y muros de AASHTO 3.11.6.4 se leen juntas). Con dos
    tablas, elegir una por el usuario seria adivinar cual miro.
    """
    v = _ve.variable(clave)
    tablas = v.resolucion.tablas
    if tabla_id is not None:
        if tabla_id not in tablas:
            raise ValueError(
                f"'{clave}' se resuelve con {tablas} y no con '{tabla_id}'")
        return tabla_id
    if len(tablas) > 1:
        raise ValueError(
            f"'{clave}' se lee sobre {len(tablas)} tablas ({', '.join(tablas)}): "
            "hay que decir sobre cual se hizo la eleccion")
    return tablas[0]


def _alternativas(contenido: _vn.ContenidoDeTabla, filas: Sequence[str],
                  columnas: Sequence[str]) -> Tuple[AlternativaDescartada, ...]:
    """
    Lo que quedo sobre la mesa. Se compone del contenido de la ventana, no de
    la tabla cruda: asi la alternativa se describe con el mismo texto que el
    usuario vio al elegir.
    """
    salida: List[AlternativaDescartada] = []
    if filas:
        elegidas = set(filas)
        for f in contenido.filas:
            if f.id in elegidas or f.clave_corta in elegidas:
                continue
            valor = " / ".join(f"{k}={v}" for k, v in f.celdas.items())
            if not f.elegible:
                motivo = f"NO era elegible: {_motivo_de(f.disponibilidad)}"
            elif f.atenuada:
                motivo = f"el calculo no la usa: {f.motivo}"
            else:
                motivo = "alternativa viva, no elegida"
            salida.append(AlternativaDescartada(
                id=f.clave_corta, etiqueta=f.etiqueta_legible, valor=valor,
                motivo=motivo))
    if columnas:
        elegidas = set(columnas)
        for c in contenido.columnas:
            if c.id in elegidas:
                continue
            if c.disponibilidad is not None and \
                    not isinstance(c.disponibilidad, _vn.Elegible):
                motivo = f"NO era elegible: {_motivo_de(c.disponibilidad)}"
            elif c.atenuada:
                motivo = f"el calculo no la usa: {c.motivo}"
            else:
                motivo = "alternativa viva, no elegida"
            salida.append(AlternativaDescartada(
                id=c.id, etiqueta=c.etiqueta_literal, valor=c.unidad,
                motivo=motivo))
    return tuple(salida)


def _motivo_de(disponibilidad: _vn.Disponibilidad) -> str:
    if isinstance(disponibilidad, _vn.PideDato):
        return (f"falta declarar '{disponibilidad.clave_que_falta}' "
                f"({disponibilidad.concepto_de_lo_que_falta})")
    if isinstance(disponibilidad, _vn.BloqueaLaEleccion):
        return (f"{disponibilidad.por_que}. Lo cerraria: "
                f"{disponibilidad.que_lo_cerraria}")
    return ""


def _exigir_elegibles(contenido: _vn.ContenidoDeTabla, filas: Sequence[str],
                      columnas: Sequence[str]) -> None:
    """
    R4 en el camino de declaracion: no se elige una fila cuya condicion no se
    puede resolver. No declara nada y dice que falta.
    """
    por_id = {}
    for f in contenido.filas:
        por_id[f.id] = f
        por_id[f.clave_corta] = f
    for fila in filas:
        if fila not in por_id:
            raise ValueError(
                f"la tabla {contenido.tabla_id} no tiene la fila '{fila}'")
        f = por_id[fila]
        if not f.elegible:
            raise ValueError(
                f"R4: la fila '{fila}' de {contenido.tabla_id} depende de un "
                f"dato que el proyecto no tiene y NO se puede elegir. "
                f"{_motivo_de(f.disponibilidad)}")
    columnas_por_id = {c.id: c for c in contenido.columnas}
    for columna in columnas:
        if columna not in columnas_por_id:
            raise ValueError(
                f"la tabla {contenido.tabla_id} no tiene la columna "
                f"'{columna}'")
        c = columnas_por_id[columna]
        if c.disponibilidad is not None and \
                not isinstance(c.disponibilidad, _vn.Elegible):
            raise ValueError(
                f"R4: la columna '{columna}' de {contenido.tabla_id} depende "
                f"de un dato que el proyecto no tiene y NO se puede elegir. "
                f"{_motivo_de(c.disponibilidad)}")


def valor_propuesto(tabla_id: str, fila_id: str,
                    columna_id: str) -> Any:
    """
    La celda que la tabla escribe en el cruce de una fila y una columna.

    Es lo que la ventana PROPONE, no lo que declara: el valor que entra al
    calculo lo confirma quien firma, porque la celda no siempre es el valor
    (`F_pga` declara las filas que se leen, no un numero; `n_manning_hdpe`
    declara el par entero de una fila). Proponer y declarar separados es lo
    que impide que la ventana elija.
    """
    tabla = _registro.construir().tabla(tabla_id)
    return tabla.fila(fila_id).valores[columna_id]


def declarar_desde_tabla(clave: str, valor: Any, *,
                         tabla_id: Optional[str] = None,
                         filas: Sequence[str] = (),
                         columnas: Sequence[str] = (),
                         nota: str = "") -> Procedencia:
    """
    Declara un criterio cuyo valor PROVIENE de una tabla del registro.

    Lo que la regla R1 exige, hecho en este orden y sin atajos:

      1. la variable tiene que resolverse `de_tabla` y ser declarable aqui;
      2. las filas y columnas elegidas tienen que ser ELEGIBLES (R4);
      3. el valor entra por `establecer_valor_dinamico`, que lo somete a la
         guardia del archivo -- si el criterio declara sensibilidad y el valor
         cae fuera, se rechaza AQUI y no mas tarde;
      4. y solo si todo lo anterior paso, se registra la procedencia.

    El orden importa: registrar la procedencia antes del paso 3 dejaria una
    procedencia de un valor que la guardia rechazo.
    """
    _exigir_declarable(clave)
    v = _ve.variable(clave)
    if not isinstance(v.resolucion, DeTabla):
        raise ValueError(
            f"'{clave}' se resuelve `{v.modo.value}`, no `de_tabla`")
    usada = _tabla_unica(clave, tabla_id)
    contenido = _vn.contenido_de_tabla(usada, clave)
    _exigir_elegibles(contenido, filas, columnas)
    # LA CELDA SOLO SE CITA CUANDO LO DECLARADO ES UN NUMERO. Hay criterios
    # que declaran la CLAVE DE LA FILA y no su coeficiente ('ke_entrada_cajon',
    # 'embocadura_cajon': «lo que se declara es la CLAVE de la fila»), y para
    # ellos el valor no es la celda ni pretende serlo: la procedencia dice
    # «fila» y basta. Lo encontro el auditor adversarial de EXT-1: la primera
    # version comparaba la clave con el 0.4 de la celda y rechazaba la
    # declaracion legitima que hace la ventana de la GUI. Un texto declarado
    # donde el criterio espera un numero lo rechaza la propia guardia del
    # criterio (`_verificar_sensibilidad`), no esta.
    # Y CUANDO LO DECLARADO ES UN TEXTO QUE NOMBRA UNA FILA, ESA ES LA FILA.
    # La revision de E-B lo midio despues del cierre: la parte 2 cerro el
    # DIFIERE para numeros, pares y dicts, y un TEXTO seguia entrando con
    # cualquier fila --- «cajon_aletas_paralelas_escuadra» (ke = 0.7) con
    # `filas=("cajon_aletas_30_75_escuadra",)` (ke = 0.4), y la memoria
    # imprimia «proviene de la fila cajon_aletas_30_75_escuadra». Aqui no hay
    # adopcion que una nota pueda explicar: hay dos filas que se contradicen,
    # y por eso se rechaza con o sin nota. Un texto que no nombra NINGUNA fila
    # sigue siendo asunto del consumidor (`M4._rotulos_ke` lo rechaza como
    # `DatoInvalidoError` contra el bloque de cajon), como hasta ahora.
    nombrada = _fila_que_nombra(usada, valor) if isinstance(valor, str) else None
    if nombrada is not None and filas and not all(
            _misma_fila(usada, f, nombrada) for f in filas):
        raise ValueError(
            f"'{clave}': el texto {valor!r} NOMBRA la fila «{nombrada}» de "
            f"{usada}, y la procedencia cita la fila {', '.join(filas)}. Una "
            "fila no proviene de otra: elija la fila que el texto nombra, o "
            "escriba la clave de la fila elegida")
    celda = _celda_escalar(usada, filas, columnas) if _ca._es_real(valor) else None
    if celda is not None and not nota.strip() and not (
            abs(valor - celda) <= TOL_UMBRAL_NORMATIVO):
        # PROCEDENCIA VERAZ (EXT-V-02): si el valor no es el de la celda que
        # se nombra, o se dice por que (nota) o no se declara. Sin esto -50
        # entraba con «proviene de la fila 'Square-edge 0.5'».
        raise ValueError(
            f"'{clave}': el valor declarado {valor!r} DIFIERE de la celda "
            f"{celda!r} de la fila {', '.join(filas)} de {usada}, y no trae "
            "`nota`. Un valor que no es el de la celda no PROVIENE de ella: "
            "o se declara la celda, o se escribe en la nota por que se "
            "adopta otro numero (la memoria lo imprimira como «DIFIERE de "
            "la celda»)")
    # --- T11-10 --- LO MISMO PARA UN PAR. Desde que 'n_manning_cajon' admite
    # el par del encofrado ademas de la clave de una fila, la ventana
    # emergente --- que declara con la fila elegida y sin nota --- registraba
    # «proviene de la fila concrete_boxes» para un par que esa fila no
    # escribe. Un par que no es el de las dos celdas de la fila no proviene
    # de ella: o trae nota, o no entra.
    par_de_la_fila = (_par_de_la_fila(usada, filas)
                      if _es_par_de_reales(valor) else None)
    if par_de_la_fila is not None and not nota.strip() and not all(
            abs(x - y) <= TOL_UMBRAL_NORMATIVO
            for x, y in zip(valor, par_de_la_fila)):
        raise ValueError(
            f"'{clave}': el par declarado {tuple(valor)!r} DIFIERE del par "
            f"{par_de_la_fila!r} de la fila {', '.join(filas)} de {usada}, y "
            "no trae `nota`. Un par que no es el de la fila no PROVIENE de "
            "ella: o se declara el de la fila, o se escribe en la nota de "
            "donde sale (la especificacion que lo fija)")

    _ca.establecer_valor_dinamico(clave, valor)

    legibles = tuple(f.etiqueta_legible for f in contenido.filas
                     if f.id in set(filas) or f.clave_corta in set(filas))
    procedencia = Procedencia(
        clave=clave, modo=v.modo.value, valor=valor, fecha=_ahora(),
        cita=contenido.linea_de_cita, cita_id=contenido.cita.id,
        tabla_id=usada, titulo_de_la_tabla=contenido.titulo_literal,
        filas=tuple(filas), columnas=tuple(columnas), filas_legibles=legibles,
        alternativas_descartadas=_alternativas(contenido, filas, columnas),
        nota=nota or v.resolucion.que_elige,
        valor_de_la_celda=celda)
    _PROCEDENCIAS[clave] = procedencia
    return procedencia


def _fila_que_nombra(tabla_id: str, texto: str) -> Optional[str]:
    """
    La clave corta de la fila de `tabla_id` que `texto` nombra --- por su id
    largo o por su clave corta ---, o None si no nombra ninguna.
    """
    tabla = _registro.construir().tabla(tabla_id)
    for f in tabla.filas:
        if texto == f.id or texto == tabla.clave_corta(f):
            return tabla.clave_corta(f)
    return None


def _misma_fila(tabla_id: str, a: str, b: str) -> bool:
    """`a` y `b` nombran la misma fila de `tabla_id`, por id largo o clave corta."""
    fa, fb = _fila_que_nombra(tabla_id, a), _fila_que_nombra(tabla_id, b)
    return fa is not None and fa == fb


def _celda_escalar(tabla_id: str, filas: Sequence[str],
                   columnas: Sequence[str]) -> Optional[float]:
    """
    El numero que la tabla imprime en la celda elegida, o None si la eleccion
    no señala UNA celda escalar.

    Hay celda cuando se nombra exactamente una fila y una columna, o una sola
    fila que tiene UNA sola celda numerica (la Tabla C.2 tiene una columna de
    coeficientes, y la ventana de la GUI deja elegir solo la fila). Con varias
    filas, varias columnas, una celda no numerica (un rango, un texto) o una
    fila con varias celdas numericas (los tres n de la Tabla N 09) no hay
    celda que citar y se devuelve None: la procedencia dice «fila» y nada
    mas, como hasta ahora.
    """
    if len(filas) != 1 or len(columnas) > 1:
        return None
    tabla = _registro.construir().tabla(tabla_id)
    fila_id = filas[0]
    fila = next((f for f in tabla.filas
                 if f.id == fila_id or tabla.clave_corta(f) == fila_id), None)
    if fila is None:
        return None
    if columnas:
        celda = fila.valores.get(columnas[0])
        return float(celda) if _ca._es_real(celda) else None
    numericas = [x for x in fila.valores.values() if _ca._es_real(x)]
    if len(numericas) != 1:
        return None
    return float(numericas[0])


def _es_par_de_reales(valor: Any) -> bool:
    return (isinstance(valor, (tuple, list)) and len(valor) == 2
            and all(_ca._es_real(x) for x in valor))


def _par_de_la_fila(tabla_id: str,
                    filas: Sequence[str]) -> Optional[Tuple[float, float]]:
    """
    --- T11-10 --- El par que la fila elegida escribe, o None si la eleccion
    no señala UNA fila con exactamente DOS celdas numericas (el par minimo,
    maximo de la Tabla B.1). Una fila con tres (los n de la Tabla N 09) no
    tiene par que citar: la procedencia dice «fila», como hasta ahora.
    """
    if len(filas) != 1:
        return None
    tabla = _registro.construir().tabla(tabla_id)
    fila = next((f for f in tabla.filas
                 if f.id == filas[0] or tabla.clave_corta(f) == filas[0]), None)
    if fila is None:
        return None
    numericas = [float(x) for x in fila.valores.values() if _ca._es_real(x)]
    if len(numericas) != 2:
        return None
    return (numericas[0], numericas[1])


def declarar_en_rango(clave: str, valor: Any, *,
                      nota: str = "") -> Procedencia:
    """
    Declara un criterio acotado por un rango que una fuente escribe.

    La validacion es la misma que la ventana corre al escribir, y por eso se
    llama a la misma funcion: dos validaciones distintas para el mismo campo
    -- una al teclear y otra al aceptar -- es la forma de que la ventana diga
    una cosa y el valor declarado sea otra.

    Un `AVISO` no impide declarar y VIAJA en la procedencia. Es el caso de la
    Tabla N 10: 4.5 m/s no incumple nada -- no pasa del mayor de los dos
    maximos -- y tampoco lo escribe la fuente, y la memoria tiene que decirlo
    en vez de imprimirlo como si la tabla lo trajera.
    """
    _exigir_declarable(clave)
    v = _ve.variable(clave)
    if not isinstance(v.resolucion, EnRango):
        raise ValueError(
            f"'{clave}' se resuelve `{v.modo.value}`, no `en_rango`")
    resultado = validar_en_rango(clave, valor)
    if not resultado.acepta:
        raise ValueError(
            f"'{clave}' no admite el valor {valor!r}: {resultado.mensaje}")

    _ca.establecer_valor_dinamico(clave, valor)

    contenido = _vn.contenido_de_rango(clave)
    procedencia = Procedencia(
        clave=clave, modo=v.modo.value, valor=valor, fecha=_ahora(),
        cita=contenido.rango_normativo.cita,
        cita_id=_registro.construir().tabla(contenido.tabla_id).cita_id,
        tabla_id=contenido.tabla_id,
        titulo_de_la_tabla=contenido.titulo_de_la_tabla,
        filas=(contenido.fila_id,), columnas=(contenido.columna_id,),
        filas_legibles=(contenido.fila_legible,),
        semantica=resultado.semantica,
        frase_del_rango=resultado.frase_del_rango,
        rotulo_del_rango=contenido.rango_normativo.rotulo,
        aviso=resultado.mensaje if resultado.estado is Estado.AVISO else "",
        nota=nota or contenido.que_acota)
    _PROCEDENCIAS[clave] = procedencia
    return procedencia


def declarar_valor(clave: str, valor: Any, *, nota: str = "") -> Procedencia:
    """
    Declara un criterio que no se lee de una tabla ni de un rango: `libre`,
    `de_ensayo`, `derivada` o `de_catalogo`.

    Sigue registrando procedencia, y con eso se cierra el criterio de salida
    de la sesion: TODO valor que entra por la ventana deja escrito de donde
    salio, tambien cuando la respuesta es «lo puso quien firma». Una
    procedencia que solo existiera para las tablas dejaria la mitad del
    tablero sin trazar y haria creer que la otra mitad no tiene origen.
    """
    _exigir_declarable(clave)
    v = _ve.variable(clave)
    catalogo_id = ""
    aviso = ""
    if isinstance(v.resolucion, DeCatalogo):
        catalogo = _vn.contenido_de_catalogo(clave)
        catalogo_id = catalogo.catalogo_id
        aviso = catalogo.advertencia

    _ca.establecer_valor_dinamico(clave, valor)

    procedencia = Procedencia(
        clave=clave, modo=v.modo.value, valor=valor, fecha=_ahora(),
        catalogo_id=catalogo_id, aviso=aviso,
        nota=nota or _nota_por_defecto(v))
    _PROCEDENCIAS[clave] = procedencia
    return procedencia


def _nota_por_defecto(v) -> str:
    campo = _vn.contenido_de_campo(v.clave) if v.modo in (
        ModoDeResolucion.LIBRE, ModoDeResolucion.DE_ENSAYO,
        ModoDeResolucion.DERIVADA) else None
    if campo is None:
        return _vn.ventana(v.clave).que_elige
    if campo.que_lo_fija:
        return campo.que_lo_fija
    if campo.ensayo:
        return f"{campo.ensayo} · {campo.trazabilidad_exigida}"
    return campo.regla_de_derivacion


# ===========================================================================
# La sesion: guardar y restaurar lo declarado (SIS-A-18)
# ===========================================================================
# La sesion JSON guardaba el CSV, el proyecto y las cinco banderas, y NO las
# declaraciones de la corrida. Quien declaraba cinco criterios, guardaba la
# sesion y la volvia a abrir al dia siguiente recuperaba el nombre del archivo
# y perdia las cinco decisiones, sin aviso: la corrida siguiente se detenia
# en el primer `CriterioPendienteError` y nada decia que la sesion las habia
# tenido.
#
# Se guardan las dos mitades -- valor y procedencia -- porque restaurar solo
# el valor devolveria un numero sin origen, y la memoria de la corrida
# restaurada diria menos que la de la corrida original.
#
# LO QUE SIS-A-18 NO PROBO, y EXT-4 cerro (EXT-A-02, SIS-B-22): la ida y
# vuelta de UNA sesion no dice que pasa con la anterior. `restaurar_sesion`
# era aditiva, de modo que abrir la sesion de la obra B tras declarar en la
# obra A dejaba las claves de A vivas, `estado_de_sesion()` de B las guardaba,
# y una clave de B sin procedencia heredaba la procedencia de A. Desde EXT-4
# abrir SUSTITUYE (`sustituir=True`, con el candidato validado en seco antes
# de vaciar) e importar SUMA (`sustituir=False`); el resultado dice ademas
# que se retiro.


def estado_de_sesion() -> Dict[str, Any]:
    """
    Lo declarado en la corrida, listo para `json.dump`.

    Los valores salen de `criterios_adoptados.valores_dinamicos()` y no del
    libro de procedencias: una declaracion hecha por la CLI (`--declarar`) o
    por `conftest` no tiene procedencia y aun asi gobierna el calculo, y una
    sesion que solo guardara lo declarado por la ventana perderia en silencio
    lo demas.
    """
    return {
        "valores": dict(_ca.valores_dinamicos()),
        "procedencias": {clave: asdict(p)
                         for clave, p in _PROCEDENCIAS.items()},
    }


@dataclass(frozen=True)
class ResultadoDeRestauracion:
    """
    Que se pudo reponer y que no. Las dos listas, siempre.

    Una restauracion que solo dijera «5 criterios restaurados» esconderia el
    caso que importa: el criterio que la sesion traia y que hoy la guardia
    rechaza -- porque el archivo cambio de sensibilidad, o porque la clave ya
    no existe --. Ese tiene que verse, y por eso `rechazados` lleva el motivo.
    """
    restaurados: Tuple[str, ...]
    rechazados: Tuple[Tuple[str, str], ...]
    # Lo que la corrida tenia declarado y la sesion abierta NO trae: con
    # `sustituir=True` se retira, y se dice, porque una declaracion que
    # desaparece en silencio es tan grave como una que aparece en silencio.
    retirados: Tuple[str, ...] = ()

    @property
    def hubo_rechazos(self) -> bool:
        return bool(self.rechazados)


def restaurar_sesion(estado: Any, *,
                     sustituir: bool = True) -> ResultadoDeRestauracion:
    """
    Repone las declaraciones de una sesion guardada.

    Por el MISMO camino que la ventana y que la CLI:
    `establecer_valor_dinamico`, con su guardia. Un JSON de sesion es un
    archivo que alguien pudo editar a mano, y meterlo en `_OVERRIDES` sin
    guardia convertiria el formato de sesion en la puerta de atras que este
    proyecto no tiene.

    Lo que la guardia rechaza no se descarta en silencio: sale en
    `rechazados`, con el motivo, para que la ventana lo muestre.

    ABRIR UNA SESION SUSTITUYE; IMPORTAR SUMA (EXT-A-02, SIS-B-22). Hasta
    EXT-4 esta funcion era ADITIVA: abrir la sesion de la obra B tras
    declarar en la obra A dejaba las claves de A vivas, `estado_de_sesion()`
    de B las persistia, y una clave de B sin procedencia HEREDABA la
    procedencia de A --- la memoria de B afirmaba de donde salio un valor
    que salio de otra obra ---. Con `sustituir=True` (el defecto, y lo que
    «Cargar sesion» hace) se vacia TODO lo declarado y el libro de
    procedencias, y se vuelca solo lo que la sesion trae y la guardia
    acepta; `retirados` dice que se fue. Con `sustituir=False` --- «Importar
    decisiones» --- se suma a lo declarado, que es otra accion y se pide
    por otro boton.

    EL CANDIDATO SE VALIDA ENTERO, EN SECO, ANTES DE VACIAR NADA
    (`criterios_adoptados.verificar_declaracion`): lo aceptado, lo rechazado
    y lo retirado se conocen ANTES de tocar el estado, y el vaciado solo
    ocurre con esa cuenta hecha. Cada clave aceptada entra igualmente por
    `establecer_valor_dinamico`, que es el unico camino al valor; como la
    guardia es determinista y no depende de otras claves, la segunda pasada
    no puede rechazar lo que la primera acepto.
    """
    if not isinstance(estado, dict):
        raise ValueError(
            "el bloque de criterios de la sesion no es un objeto con claves: "
            f"trae {type(estado).__name__}")
    valores = estado.get("valores", {})
    if not isinstance(valores, dict):
        raise ValueError(
            "el bloque 'valores' de la sesion no es un objeto con claves: "
            f"trae {type(valores).__name__}")
    guardadas = estado.get("procedencias", {})
    if not isinstance(guardadas, dict):
        guardadas = {}

    # 1. En seco: que acepta la guardia, y con que procedencia.
    aceptados: List[Tuple[str, Any, Optional[Procedencia]]] = []
    rechazados: List[Tuple[str, str]] = []
    for clave, valor in valores.items():
        # El valor con la forma de su ficha ANTES de la guardia: JSON lleva
        # las claves enteras como texto, y la guardia aceptaba el dict asi
        # mientras el consumidor ya no encontraba la fila (revision de UI-3).
        valor = valor_desde_json(clave, valor)
        try:
            _ca.verificar_declaracion(clave, valor)
        except (ValueError, KeyError) as exc:
            rechazados.append((clave, str(exc)))
            continue
        procedencia: Optional[Procedencia] = None
        cruda = guardadas.get(clave)
        if isinstance(cruda, dict):
            # --- aud2 M-01 --- la forma minima que una sesion escrita a mano
            # trae (`docs/manual_usuario.md`): fecha y nota (o cita). La
            # clave, el modo y el valor se completan con los de la
            # declaracion; si la procedencia los trae, tienen que coincidir.
            cruda = dict(cruda)
            cruda.setdefault("clave", clave)
            cruda.setdefault("valor", valores[clave])
            if "modo" not in cruda:
                try:
                    cruda["modo"] = _ve.variable(clave).modo.value
                except KeyError:
                    pass
            try:
                procedencia = _procedencia_desde_json(cruda, clave)
            except (TypeError, KeyError) as exc:
                rechazados.append(
                    (clave, f"el valor se restauro y su procedencia no: {exc}"))
            if procedencia is not None and (
                    procedencia.clave != clave
                    or not _ca.mismo_valor(procedencia.valor, valor)):
                rechazados.append(
                    (clave, "el valor se restauro y su procedencia no: la "
                            f"procedencia habla de {procedencia.clave!r} = "
                            f"{procedencia.valor!r} y la sesion declara "
                            f"{valor!r}"))
                procedencia = None
        aceptados.append((clave, valor, procedencia))

    # 2. Vaciar, si se abre una sesion y no se importa.
    retirados: Tuple[str, ...] = ()
    if sustituir:
        previas = set(_ca.valores_dinamicos()) | set(_PROCEDENCIAS)
        _ca.limpiar_valores_dinamicos()
        _PROCEDENCIAS.clear()
        retirados = tuple(sorted(previas - {clave for clave, _, _ in aceptados}))

    # 3. Volcar solo lo aceptado, por el unico camino. Una clave que la
    # sesion trae SIN procedencia entra sin procedencia: tambien al importar
    # (`sustituir=False`), donde la clave pudo tenerla de la obra anterior y
    # heredarla seria EXT-A-02 por otra puerta.
    for clave, valor, procedencia in aceptados:
        _ca.establecer_valor_dinamico(clave, valor)
        if procedencia is not None:
            _PROCEDENCIAS[clave] = procedencia
        else:
            _PROCEDENCIAS.pop(clave, None)
    return ResultadoDeRestauracion(tuple(clave for clave, _, _ in aceptados),
                                   tuple(rechazados), retirados)


def _con_las_claves_de(valor: Any, plantilla: Any) -> Any:
    """
    `valor` con las claves de `plantilla`, a cualquier profundidad: donde
    TODAS las claves de la plantilla son enteras, una clave de texto que es
    un entero escrito vuelve a ser entero. Lo demas no se toca. Una clave que
    la plantilla no tiene (un diametro o un material que el archivo no trae)
    toma como plantilla la de sus hermanas.
    """
    if not isinstance(valor, dict) or not isinstance(plantilla, dict) or not plantilla:
        return valor
    # La lectura del entero escrito y la de «claves enteras» son las de la
    # guardia del archivo (UI-5): una definicion, en `criterios_adoptados`.
    enteras = _ca._son_claves_enteras(plantilla)
    hermana = next(iter(plantilla.values()))
    salida = {}
    for k, v in valor.items():
        nueva = (int(k) if enteras and isinstance(k, str) and _ca._ENTERO_ESCRITO.match(k)
                 else k)
        salida[nueva] = _con_las_claves_de(v, plantilla.get(nueva, hermana))
    return salida


def valor_desde_json(clave: str, valor: Any) -> Any:
    """
    El valor de un criterio tal como lo transporta una sesion JSON, rearmado
    con la forma de su FICHA (revision de UI-3, H2): JSON solo tiene claves
    de texto, y `espesor_pared_conducto` --- un dict por material con el
    diametro designado en mm, ENTERO, como clave --- volvia de «Guardar
    sesion», del hijo del PDF (EXT-8) y del hijo del barrido (UI-3) con las
    claves `'900'`, `'1050'`...: la guardia lo aceptaba y `M2.espesor_pared`
    ya no encontraba la fila, de modo que los puntos salian «no
    dimensionado» sin aviso. La plantilla es el valor del ARCHIVO de la
    ficha (`_con_las_claves_de`); sin valor de archivo no hay forma que
    reponer y el valor pasa tal cual.

    ES LA FRONTERA DEL JSON, NO UNA PUERTA DE DECLARACION: en JSON `900` y
    `'900'` son la misma clave, y en Python no. Las puertas que declaran un
    valor de Python --- la pestaña 2 y sus editores, la ventana emergente,
    `--declarar`, el barrido --- RECHAZAN la clave de texto donde la ficha
    la tiene entera (la guardia del archivo desde UI-5:
    `criterios_adoptados._verificar_claves_de_la_ficha`), de modo que el estado
    vivo nunca la lleva y esta funcion es la identidad sobre el: el barrido
    lo fotografia y lo repone sin cambiarlo (revision de UI-3, N1; hasta
    entonces «Aplicar» aceptaba `'900'`, la corrida de la ventana no
    encontraba la fila, y el barrido --- que repone con esta funcion --- la
    encontraba y cambiaba el estado de la ventana).

    Las tuplas NO se rearman, y es deliberado: JSON las vuelve listas, la
    guardia y los consumidores aceptan las dos y el volcado es el mismo; y
    normalizarlas aqui cambiaria tambien el estado vivo que el barrido repone
    de una declaracion hecha con lista (`--declarar`), que tiene que quedar
    como estaba (PF-3). Ficha UI3-01.
    """
    try:
        plantilla = _ca.criterio(clave).valor
    except KeyError:
        return valor
    return _con_las_claves_de(valor, plantilla)


def _procedencia_desde_json(crudo: Dict[str, Any], clave: str = "") -> Procedencia:
    """
    Rearma una `Procedencia` del JSON, con sus tuplas.

    `asdict` convierte las tuplas en listas y las `AlternativaDescartada` en
    diccionarios; volver a montarlas aqui es lo que hace que la procedencia
    restaurada sea del mismo tipo que la original y no un dict parecido que
    la memoria tendria que tratar aparte. El valor que la procedencia cita
    vuelve con la forma de su ficha, como el declarado (`valor_desde_json`).
    """
    datos = dict(crudo)
    if clave and "valor" in datos:
        datos["valor"] = valor_desde_json(clave, datos["valor"])
    for campo in ("filas", "columnas", "filas_legibles"):
        if campo in datos:
            datos[campo] = tuple(datos[campo])
    alternativas = datos.get("alternativas_descartadas", ())
    datos["alternativas_descartadas"] = tuple(
        AlternativaDescartada(**a) if isinstance(a, dict) else a
        for a in alternativas)
    return Procedencia(**datos)
