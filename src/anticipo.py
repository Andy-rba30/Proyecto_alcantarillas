# -*- coding: utf-8 -*-
"""
anticipo.py
===========
EL CONTENIDO del panel «Anticipo antes de correr» de la pestana 1 (G3): lo
que se puede saber ANTES de ejecutar el pipeline, en tres bloques, todos
DERIVADOS.

Que es esto, y por que no esta en gui/
--------------------------------------
El mismo reparto que `ayuda_entrada.py` y `traza_punto.py`, y por las mismas
razones: `gui/` importa `tkinter`, que no esta en toda imagen donde corre la
suite, y lo que el panel AFIRMA tiene que poder compararse sin escritorio.
Aqui el contenido es un DATO; `gui/app.py` lo pinta y no sabe nada mas.

ES UNA ESTIMACION, Y ESA PALABRA NO ES OPCIONAL
-----------------------------------------------
El proyecto distingue estimaciones de medidas, y este panel esta del lado de
las estimaciones: la invocacion real de un criterio depende de la ruta que
tome cada punto, y la verdad post-corrida es el tablero de la pestana 4
(`M11.criterios_bloqueantes`, que se puebla DESPUES de ejecutar --- ese
diseño se conserva porque es la verdad medida). Por eso:

  * el aviso `AVISO_DEL_ANTICIPO` viaja con el panel y dice «estimacion»;
  * NADA de este modulo gobierna un filtro ni un boton: el boton de EJECUTAR
    no se entera de que el anticipo existe, porque correr siempre se puede
    --- el pipeline convierte cada falta en un `Bloqueo` declarado ---.

NINGUNA LISTA DE ESTE MODULO ESTA ESCRITA A MANO
------------------------------------------------
Todo sale de donde ya vive, que es la regla que S21/S22 dejaron asentada:

    criterios vacios alcanzables   ca.criterios_del_alcance (Criterio.nivel,
                                   contrastado por tests/test_nivel_medido.py)
                                   x ca.criterios_sin_valor (que ya excluye
                                   opcionales y declarados en caliente)
    columnas del CSV               M0_carga.COLUMNAS, M0_carga.VACIOS_ADMITIDOS
                                   y M0_carga.leer_cabecera --- SOLO cabecera y
                                   conteo de celdas vacias, sin ejecutar la
                                   carga completa ---
    lo que el alcance difiere      servicio.VERIFICACIONES_DIFERIDAS_POR_ALCANCE
                                   y servicio.MODULOS_DIFERIDOS_POR_ALCANCE,
                                   los dos consultados por la propia corrida
                                   (en `cli` hasta EXT-9)

Este modulo no hace aritmetica sobre magnitudes --- cuenta filas y celdas,
que es lo unico que un contraste de cabecera necesita --- y no toma ninguna
decision de diseño: elige textos y orden, igual que M11.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import csv
from typing import Any, Dict, List, Optional, Tuple

from src import criterios_adoptados as ca
from src import responsable as _responsable
from src import servicio
from src import variables_entrada as _ve
from src.modelos import ErrorProyecto, Familia, VacioAdmitido
# Por el modulo y no por el valor, por la razon escrita en `ayuda_entrada.py`:
# un `from ... import COLUMNAS` copia la tupla y la deja leyendo una foto.
from src.modulos import M0_carga as m0
from src.modulos import M8_estructural as M8

# La linea fija del panel (regla dura de G3). La palabra «estimacion» no es
# opcional: el proyecto distingue estimaciones de medidas y esta es una
# estimacion. Vive aqui --- y la GUI la lee --- para que el texto que la
# ventana muestra y el que los tests comprueban sean EL MISMO.
AVISO_DEL_ANTICIPO = ("Estimación derivada del alcance; la lista definitiva "
                      "la da la corrida (pestaña 4).")

# Lo que el bloque de columnas dice mientras no hay CSV legible. `None` es
# «no se sabe», no «esta mal»: el anticipo se refresca al teclear la ruta y
# la mitad de las veces el archivo aun no existe (misma decision, escrita,
# que `gui/app.py::_releer_familias`).
SIN_CSV = ("Sin CSV legible todavía: el contraste de columnas se hace al "
           "cargar uno.")


# ===========================================================================
# Bloque 1 - criterios vacios que el alcance elegido puede invocar
# ===========================================================================

@dataclass(frozen=True)
class CriterioVacio:
    """
    Una fila del bloque 1: clave y concepto, para pintar y navegar, y desde
    E-B (E13 reducido) QUIEN lo fija y CON QUE evidencia, derivados de la
    ficha por `src/responsable.py`: la misma pareja que `M11.CriterioBloqueante`
    lleva despues de correr. Con defecto vacio para que el tipo siga siendo
    construible por su par (clave, concepto).
    """

    clave: str
    concepto: str
    responsable: str = ""
    evidencia: str = ""


def criterios_vacios_alcanzables(alcance: str) -> Tuple[CriterioVacio, ...]:
    """
    Los criterios SIN VALOR, no opcionales y sin declaracion en caliente que
    una corrida de ese alcance PUEDE invocar.

    Es la INTERSECCION de dos respuestas que ya existen, no una tercera:
    `ca.criterios_del_alcance` dice que criterios puede necesitar el alcance
    (lee `Criterio.nivel`), y `ca.criterios_sin_valor` dice cuales siguen
    vacios (y ya deja fuera los opcionales --- que no bloquean nada --- y los
    declarados en caliente). Una regla propia aqui seria una segunda
    clasificacion capaz de contradecir a las dos.

    Sigue siendo una ESTIMACION: que un criterio alcanzable este vacio no
    garantiza que esta corrida lo invoque --- eso depende de la ruta de cada
    punto --- y la lista definitiva la da `M11.criterios_bloqueantes` despues
    de correr.
    """
    alcanzables = set(ca.criterios_del_alcance(alcance))
    salida = []
    for clave in ca.criterios_sin_valor():
        if clave not in alcanzables:
            continue
        criterio = ca.criterio(clave)
        quien = _responsable.responsabilidad_de(criterio)
        salida.append(CriterioVacio(clave=clave, concepto=criterio.concepto,
                                    responsable=quien.responsable,
                                    evidencia=quien.evidencia))
    return tuple(salida)


# ===========================================================================
# Bloque 2 - contraste de la cabecera del CSV, sin ejecutar el pipeline
# ===========================================================================

@dataclass(frozen=True)
class ColumnaConVacios:
    """
    Una columna del CSV cargado que trae celdas vacias.

    `grupos` son los `VacioAdmitido` de M0 que la cubren: vacio significa que
    NINGUN grupo la admite y la carga completa se detendria en esa fila con
    `DatoFaltanteError`.
    """

    columna: str
    vacias: int
    grupos: Tuple[VacioAdmitido, ...]

    @property
    def admite_vacio(self) -> bool:
        return bool(self.grupos)

    @property
    def familias_del_vacio(self) -> Tuple[Familia, ...]:
        """
        Las familias en las que el vacio se admite; las tres cuando algun
        grupo no declara familias (el significado de `VacioAdmitido.familias`
        vacio, igual que en `ayuda_entrada.FichaDeColumna`).
        """
        familias = [familia
                    for vacio in self.grupos
                    for familia in (vacio.familias or tuple(Familia))]
        return tuple(f for f in Familia if f in familias)


@dataclass(frozen=True)
class ContrasteDelCSV:
    """El bloque 2 entero: cabecera contra Sec. 1.2 y celdas vacias."""

    filas: int
    faltan: Tuple[str, ...]
    sobran: Tuple[str, ...]
    con_vacios: Tuple[ColumnaConVacios, ...]

    @property
    def cabecera_completa(self) -> bool:
        return not self.faltan and not self.sobran


def contraste_de_cabecera(ruta: Any) -> ContrasteDelCSV:
    """
    La cabecera del CSV contra `M0_carga.COLUMNAS`, y sus celdas vacias
    contra `M0_carga.VACIOS_ADMITIDOS` --- SIN ejecutar el pipeline: la
    lectura es `M0_carga.leer_cabecera`, que no valida ni lanza por el
    contenido ---.

    Los grupos de cada columna se piden a `VACIOS_ADMITIDOS`, que es el dato
    publico que `_punto_desde_fila` consulta al cargar de verdad: una regla
    propia aqui podria admitir un vacio que la carga rechaza. La lectura por
    UNION de familias (sin fijar una) es la misma que usa la ayuda de la
    pestana 1, y es parte de por que esto es una estimacion: cual familia
    trae cada fila solo lo dice la carga completa.
    """
    cabecera = m0.leer_cabecera(ruta)
    faltan = tuple(c for c in m0.COLUMNAS if c not in cabecera.columnas)
    sobran = tuple(c for c in cabecera.columnas if c not in m0.COLUMNAS)
    con_vacios = tuple(
        ColumnaConVacios(
            columna=columna, vacias=vacias,
            grupos=tuple(vacio for vacio in m0.VACIOS_ADMITIDOS
                         if columna in vacio.columnas))
        for columna, vacias in cabecera.vacias_por_columna.items() if vacias)
    return ContrasteDelCSV(filas=cabecera.filas, faltan=faltan, sobran=sobran,
                           con_vacios=con_vacios)


def _celdas(cuantas: int) -> str:
    return f"{cuantas} celda" + ("" if cuantas == 1 else "s")


def _en_que_familias(columna: ColumnaConVacios) -> str:
    familias = columna.familias_del_vacio
    if len(familias) == len(tuple(Familia)):
        return "en las tres familias"
    return "solo en " + ", ".join(f"Familia {f.value}" for f in familias)


def lineas_del_contraste(contraste: ContrasteDelCSV) -> Tuple[str, ...]:
    """
    Las lineas del bloque 2, elegidas aqui para que gui/ solo pinte (el
    reparto de `traza_punto`). El orden es el del riesgo: primero lo que
    detendria la carga, despues lo que espera a un tablero.
    """
    lineas = []
    if contraste.faltan:
        lineas.append(
            "Faltan columnas de Sec. 1.2 (la carga del CSV se detendrá): "
            + ", ".join(contraste.faltan) + ".")
    if contraste.sobran:
        lineas.append("Columnas no reconocidas: "
                      + ", ".join(contraste.sobran)
                      + " — revisa si alguna está mal escrita.")
    if contraste.cabecera_completa:
        lineas.append(
            f"Cabecera completa: las {len(m0.COLUMNAS)} columnas de "
            f"Sec. 1.2, con {contraste.filas} fila"
            + ("" if contraste.filas == 1 else "s") + " de datos.")
    for columna in contraste.con_vacios:
        if not columna.admite_vacio:
            lineas.append(
                f"{columna.columna}: {_celdas(columna.vacias)} sin dato — la "
                "columna no admite vacío y la carga del CSV se detendrá ahí.")
            continue
        quien = "; ".join(vacio.quien_lo_debe for vacio in columna.grupos)
        lineas.append(
            f"{columna.columna}: {_celdas(columna.vacias)} sin dato — vacío "
            f"admitido {_en_que_familias(columna)} (lo debe: {quien}).")
    return tuple(lineas)


# ===========================================================================
# Bloque 3 - lo que el alcance elegido difiere
# ===========================================================================

@dataclass(frozen=True)
class DiferimientosDelAlcance:
    """Lo que una corrida de ese alcance difiere, leido del servicio."""

    alcance: str
    verificaciones: Tuple[str, ...]
    modulos: Tuple[str, ...]

    @property
    def difiere_algo(self) -> bool:
        return bool(self.verificaciones or self.modulos)


def diferimientos_del_alcance(alcance: str) -> DiferimientosDelAlcance:
    """
    La lista REAL de lo que ese alcance difiere, leida del servicio de
    calculo y no escrita a mano: `VERIFICACIONES_DIFERIDAS_POR_ALCANCE` (las
    que se intentan y cuyo fallo se difiere, hoy V5 y V8 a perfil) y
    `MODULOS_DIFERIDOS_POR_ALCANCE` (los que la corrida no ejecuta). Los dos
    diccionarios los consulta la propia corrida, de modo que esta lista no
    puede divergir de lo que la corrida hace.

    Hasta EXT-9 los dos se leian de `cli`, importado DENTRO de la funcion
    para no arrastrar la capa de arriba al cargar este modulo; desde EXT-9
    viven en `src/servicio.py`, que es un modulo de esta misma capa y se
    importa arriba, como cualquier otro.
    """
    return DiferimientosDelAlcance(
        alcance=alcance,
        verificaciones=tuple(servicio.VERIFICACIONES_DIFERIDAS_POR_ALCANCE[alcance]),
        modulos=tuple(servicio.MODULOS_DIFERIDOS_POR_ALCANCE[alcance]))


def lineas_de_diferimientos(diferido: DiferimientosDelAlcance) -> Tuple[str, ...]:
    """Las lineas del bloque 3. Nada diferido tambien se dice, en positivo."""
    if not diferido.difiere_algo:
        return (f"El alcance «{diferido.alcance}» no difiere nada: corre el "
                "pipeline completo.",)
    lineas = []
    if diferido.verificaciones:
        lineas.append(
            "Verificaciones que se intentan y cuyo fallo se difiere al "
            "expediente: " + ", ".join(diferido.verificaciones) + ".")
    if diferido.modulos:
        lineas.append(
            "Módulos de cálculo que esta corrida no ejecuta: "
            + ", ".join(diferido.modulos) + ".")
    return tuple(lineas)


# ===========================================================================
# Bloque 4 - los datos que faltan, punto a punto, sin ejecutar el pipeline (PF-2)
# ===========================================================================
#
# LA EVIDENCIA QUE LO ABRIO: la corrida de perfil de la revision de E-B
# necesito CUATRO corridas para dimensionar el punto de Familia C, porque cada
# bloqueo aparecio despues del anterior --- `luz_m`, los siete criterios del
# cajon, `cota_coronacion_canal`, `S_conducto` ---: `servicio._etapa` registra
# UN bloqueo por etapa y el revisor ve el siguiente solo al corregir el
# primero. Este bloque lee de una vez lo que la corrida iria diciendo capa a
# capa, y lo lee de donde la corrida lo decide:
#
#   columnas obligatorias vacias     m0.columnas_que_admiten_vacio(familia),
#                                    que es lo que `_punto_desde_fila` consulta
#   columnas admitidas vacias        m0.VACIOS_ADMITIDOS (quien las debe y si
#                                    esperan a alguien) y el censo de
#                                    consumidores de `variables_entrada`, menos
#                                    los modulos que el alcance difiere
#                                    (servicio.MODULOS_DIFERIDOS_POR_ALCANCE)
#   la columna que exige UNA familia servicio.FAMILIAS_QUE_EXIGEN_COLUMNA
#   claves externas                  servicio.CLAVES_EXTERNAS,
#                                    servicio.familias_que_usan, y los textos
#                                    con que `_fase_2` y `_fase_10` registran la
#                                    falta (ETAPA_FALTA_*, DETALLE_FALTA_*)
#   el TW sin ninguna via            servicio.tw_sin_via_de_sec_1_3, el MISMO
#                                    predicado que `_resolver_tw`
#   lo que detendria la Fase 1-bis   servicio.anticipar_fase_hidrologia (VE-4b,
#                                    ficha T1-04): la precedencia de
#                                    `_fase_hidrologia` y, por dentro,
#                                    `MH_hidrologia.anticipar_caudal`, con el
#                                    mensaje de la MISMA excepcion
#
# SIGUE SIENDO UNA ESTIMACION, por dos razones medidas y no supuestas
# (tests/test_pf2_prevuelo.py, la union contra la corrida real): estima de MAS
# cuando la corrida se detiene en una falta anterior del mismo punto y no llega
# a producir las siguientes, y no ve lo que solo se sabe corriendo (un
# criterio dict al que le falta una entrada, una cota que M7 exige tras
# tender el conducto). Lo que garantiza el test es la direccion que importa:
# ningun DatoFaltanteError real sobre una columna o una clave externa escapa a
# lo que aqui se estimo para ese punto.

DETIENE = "detiene"
ESPERA = "espera"
ETAPA_CARGA = "carga del CSV (M0, Sec. 1.2)"
# T-1 (auditoria): el caudal de una fila de Familia A o B que va vacio y
# tiene cuenca y estacion en la corrida NO detiene la carga -- M0 la admite--,
# y que el caudal salga depende de un calculo que el pre-vuelo no hace.
# Desde VE-4b (ficha T1-04) el pre-vuelo ANTICIPA lo que detendria ese
# calculo, en filas aparte de poblacion `POBLACION_HIDROLOGIA`; la fila del
# caudal sigue diciendo que espera a la Fase 1-bis.
ETAPA_DEPENDE_DE_LA_HIDROLOGIA = "depende de la hidrologia (Fase 1-bis)"
# --- VE-4b --- La poblacion de las faltas que la Fase 1-bis registraria
# como `Bloqueo` (`servicio.anticipar_fase_hidrologia`): criterios sin
# declarar, datos de la cuenca, metodos no evaluables. Su `etapa` es la del
# Bloqueo y su `de_donde` es el MENSAJE del Bloqueo, letra por letra.
POBLACION_HIDROLOGIA = "Fase 1-bis (hidrologia)"
# Lo que encabeza una falta que solo el periodo de retorno de la Fase 2
# decide: el pre-vuelo no lo calcula y la anuncia como DETIENE, de mas.
PUEDE_DETENER_SEGUN_TR = ("Puede detener (depende del periodo de retorno de "
                          "la Fase 2, que el pre-vuelo no calcula): ")
# El aviso que acompaña al pre-vuelo cuando la corrida trae los dos CSV de
# la hidrologia: lo imprime `cli._prevuelo` y lo pinta el anticipo de la
# ventana, de aqui (revision de UI-1: hasta entonces vivia en cli.py y la
# ventana no lo decia). Reescrito en VE-4b, que anticipa las compuertas.
AVISO_HIDROLOGIA_NO_CALCULADA = (
    "Aviso: --cuencas y --estacion se cargaron y se validaron. El pre-vuelo "
    "NO calcula la hidrologia: anticipa lo que detendria la Fase 1-bis sin "
    "el periodo de retorno (criterios sin declarar, area escrita dos veces, "
    "area y tiempo de concentracion fuera de su metodo, datos de la cuenca, "
    "serie corta y prueba de Kolmogorov-Smirnov), en filas «"
    + POBLACION_HIDROLOGIA + "»; lo que depende del periodo de retorno se "
    "anuncia como «puede detener», y la lista definitiva la da la corrida.")
# --- aud2 (pre-vuelo de iter17) --- El caudal del evento extremo de V8 que
# la corrida CALCULA con la Fase 1-bis (`servicio.caudal_extremo_calculable`,
# el mismo predicado que `servicio._caudal_del_evento_extremo`): sin
# compuertas de la Fase 1-bis que lo detengan, espera a la hidrologia como el
# `Q_m3s` vacio; con alguna, la corrida no llegaria a calcularlo y V8 lo
# pediria declarado.
DETALLE_Q_EXTREMO_CALCULADO = (
    "No se declara y no hace falta: la corrida trae la cuenca de la obra y "
    "la serie de su estacion, y con 'TR_evento_extremo' declarado la Fase "
    "1-bis calcula este caudal en ese periodo de retorno, por la misma "
    "puerta que el caudal de diseño. Si ese calculo se detuviera, V8 lo "
    "pediria declarado")
DETALLE_Q_EXTREMO_FASE_1_BIS_DETENIDA = (
    "La corrida lo calcularia con la Fase 1-bis ('TR_evento_extremo' "
    "declarado y la cuenca de la obra con su estacion), pero la Fase 1-bis "
    "se detendria antes, y entonces V8 lo pide declarado y sin el se detiene "
    "con DatoFaltanteError. Lo que la detiene: ")
COLUMNA = "columna del CSV"
EXTERNO = "dato externo"
# Los modulos del censo que LEEN la columna sin consumirla en un calculo: la
# carga y el reporte. Que una columna admitida vacia solo los tenga a ellos
# como consumidores es lo que la vuelve «espera» y no «detiene».
_LECTORES_SIN_CALCULO = ("M0_carga", "M11_reporte")


@dataclass(frozen=True)
class DatoFaltanteEstimado:
    """
    Una falta estimada para UN punto: que dato, de que poblacion, de donde
    tendria que venir, en que etapa se sentiria, y si DETIENE esa etapa o
    solo ESPERA a un tablero (M0 la admite vacia y ningun modulo de calculo
    de este alcance la consume).
    """

    id_punto: str
    familia: Optional[Familia]
    dato: str
    poblacion: str
    de_donde: str
    etapa: str
    detiene: bool


def _filas_crudas(ruta: Any) -> List[Dict[str, str]]:
    """
    Las filas del CSV tal como estan, SIN validar: la misma lectura de
    solo-contenido que `M0_carga.leer_cabecera`, fila a fila. Una fila sin
    ningun contenido no cuenta; una celda que no alcanza a traer, vacia.
    """
    with Path(ruta).open(encoding="utf-8-sig", newline="") as archivo:
        lector = csv.DictReader(archivo, restval="")
        return [{(k or "").strip(): (v or "").strip() for k, v in fila.items() if k}
                for fila in lector
                if any((v or "").strip() for v in fila.values())]


def _obras_de(filas: List[Dict[str, str]]) -> List[Tuple[str, Familia, float]]:
    """
    --- T-9 (correcciones) --- (id, familia, progresiva_km) de las filas cuya
    familia y progresiva se pueden leer, en el orden del CSV. Las que no, se
    saltan: su falta ya la dice el bloque de la carga.
    """
    obras = []
    for fila in filas:
        familia = _familia_de(fila)
        id_punto = fila.get("id", "")
        if familia is None or not id_punto:
            continue
        try:
            km = m0.km_de_progresiva(fila.get("progresiva_km", ""), id_punto)
        except (ErrorProyecto, ValueError):
            continue
        obras.append((id_punto, familia, km))
    return obras


def _familia_de(fila: Dict[str, str]) -> Optional[Familia]:
    try:
        return Familia(fila.get("familia", ""))
    except ValueError:
        return None


def _grupos_que_admiten(columna: str, familia: Optional[Familia]) -> Tuple[VacioAdmitido, ...]:
    return tuple(v for v in m0.VACIOS_ADMITIDOS
                 if columna in v.columnas and v.alcanza_a(familia))


# --- VE-2 (c2) --- EL CONSUMO CONDICIONAL DE UNA COLUMNA. El censo de
# `variables_entrada` es estatico: le encuentra a 'NF_profundidad_m' a V7
# (M5, por `M8.cota_nivel_agua_v7_del_nf`), y V7 solo la lee si
# 'nivel_agua_diseno_v7' declara «nf_del_punto». Con el valor de archivo
# («en_la_clave») esos dos modulos no cuentan como consumidores, y la columna
# vacia sigue ESPERANDO al EMS a nivel de perfil; con la alternativa, la
# EXIGE V7 en los dos alcances. La pregunta la contesta M8 sin registrar el
# uso del criterio (`M8.v7_lee_el_nivel_freatico`): el pre-vuelo no corre el
# calculo.
_CONSUMO_CONDICIONAL = {
    "NF_profundidad_m": (("M5_verificaciones", "M8_estructural"),
                         M8.v7_lee_el_nivel_freatico),
}


def _consumidores_de_calculo(clave: str, alcance: str) -> Tuple[str, ...]:
    # --- VE-6 --- `servicio.consumo_diferido` y no solo los modulos
    # diferidos: M12 corre a perfil (el cuadro de compatibilidad) y lo que
    # lee de la entrada lo leen sus metrados, que van detras de M9. Es el
    # MISMO dato que decide el salto en `correr_punto`.
    inactivos: Tuple[str, ...] = ()
    if clave in _CONSUMO_CONDICIONAL:
        modulos, lo_lee = _CONSUMO_CONDICIONAL[clave]
        if not lo_lee():
            inactivos = modulos
    return tuple(m for m in _ve.variable(clave).consumido_por
                 if m not in _LECTORES_SIN_CALCULO
                 and not servicio.consumo_diferido(alcance, m)
                 and m not in inactivos)


def _aplica(clave: str, familia: Optional[Familia]) -> bool:
    return familia is None or familia in servicio.familias_que_usan(clave)


def _numero_o_none(celda: str) -> Optional[float]:
    try:
        return float(celda) if celda else None
    except ValueError:
        return None


def datos_faltantes_por_punto(ruta_csv: Any, externos: Any,
                              alcance: str, *,
                              ids_con_caudal_calculable: frozenset = frozenset(),
                              hidrologia: Any = None,
                              ) -> Tuple[DatoFaltanteEstimado, ...]:
    """
    El bloque 4: lo que le falta a cada fila del CSV para que la corrida de
    ese alcance no se detenga por un dato, sin ejecutar el pipeline.

    `ids_con_caudal_calculable` son las obras cuya cuenca y estacion trae la
    corrida (`EntradaHidrologica.ids_calculables`, el mismo conjunto que M0
    recibe): en ellas un `Q_m3s` vacio de Familia A o B no detiene la carga.
    El pre-vuelo NO calcula la hidrologia y lo dice: esa fila «depende de la
    hidrologia», que puede detenerse por un criterio sin declarar o por un
    metodo no evaluable.

    `hidrologia` (VE-4b, ficha T1-04) es la `EntradaHidrologica` que la
    corrida recibiria (`servicio.cargar_hidrologia`), o None. Con ella el
    pre-vuelo anticipa, punto a punto, lo que detendria la Fase 1-bis
    (`servicio.anticipar_fase_hidrologia`): filas de poblacion
    `POBLACION_HIDROLOGIA` con la etapa y el mensaje del `Bloqueo`, todas
    DETIENE. Un caudal declarado gana: de el solo se contrasta el area
    escrita dos veces, que la corrida contrasta tambien. Sus obras
    calculables se suman a `ids_con_caudal_calculable`.

    `externos` es el `DatosExternos` que la corrida recibiria (el JSON de
    `--datos-externos` mas las banderas): una clave declarada ahi, global o
    por punto, cuenta como presente. Lee el CSV con `_filas_crudas`, que no
    valida ni lanza por el contenido, y los fallos de E/S salen como tales.
    """
    salida: List[DatoFaltanteEstimado] = []
    externas_no_columna = tuple(c for c in servicio.CLAVES_EXTERNAS
                                if c not in m0.COLUMNAS)
    filas = _filas_crudas(ruta_csv)
    if hidrologia is not None:
        ids_con_caudal_calculable = (frozenset(ids_con_caudal_calculable)
                                     | servicio.ids_con_caudal_calculable(hidrologia))
    # --- T-9 (correcciones, H2) --- El extremo del tramo de cuneta de cada
    # alivio, con la MISMA funcion que la corrida (`servicio.extremos_de_los_
    # tramos`): sin extremo, VB1 queda sin evaluar y la corrida lo registra
    # como bloqueo que espera `inicio_tramo_cuneta_km`; y con el tramo
    # conocido la longitud por capacidad no pide el ancho tributario.
    extremos = servicio.extremos_de_los_tramos(
        _obras_de(filas),
        lambda id_punto: externos.valor(id_punto, "inicio_tramo_cuneta_km"),
        fin_de=lambda id_punto: externos.valor(id_punto,
                                               "fin_tramo_cuneta_km"))
    # --- Fase 10 con bordillo --- el tipo de drenaje longitudinal, sin
    # registrar uso (el pre-vuelo anticipa, no calcula): con el bordillo, la
    # longitud por capacidad pide ademas `Sx_bordillo`.
    tipo_drenaje = servicio.M10.tipo_de_drenaje_declarado()
    for fila in filas:
        id_punto = fila.get("id", "") or "(fila sin id)"
        familia = _familia_de(fila)
        admiten = m0.columnas_que_admiten_vacio(familia)

        def anadir(dato, poblacion, de_donde, etapa, detiene):
            salida.append(DatoFaltanteEstimado(
                id_punto=id_punto, familia=familia, dato=dato,
                poblacion=poblacion, de_donde=de_donde, etapa=etapa,
                detiene=detiene))

        # --- columnas presentes en la cabecera con la celda vacia ---------
        if familia is None and fila.get("familia", "") != "":
            # M0 rechaza la fila entera (`_familia`, DatoInvalidoError): se
            # dice aqui y NO se le atribuyen las faltas de las tres familias.
            anadir("familia", COLUMNA,
                   f"{_ve.variable('familia').concepto}. El valor "
                   f"{fila['familia']!r} no es A, B ni C", ETAPA_CARGA, True)
            continue
        for columna in m0.COLUMNAS:
            if columna not in fila:
                continue                      # cabecera incompleta: bloque 2
            concepto = _ve.variable(columna).concepto
            if fila[columna]:
                # Una celda que M0 va a convertir a numero y no lo es: la
                # carga se detiene ahi (DatoInvalidoError), con o sin JSON.
                if columna in m0.columnas_numericas() and _numero_o_none(fila[columna]) is None:
                    anadir(columna, COLUMNA,
                           f"{concepto}. La celda {fila[columna]!r} no es un numero",
                           ETAPA_CARGA, True)
                continue
            if (columna == m0.COLUMNA_CAUDAL
                    and familia in m0.FAMILIAS_CON_CAUDAL_HIDROLOGICO
                    and id_punto in ids_con_caudal_calculable):
                anadir(columna, COLUMNA,
                       f"{concepto}. La celda va vacia y la corrida trae la "
                       "cuenca de la obra y la serie de su estacion: el "
                       "caudal lo calcula el programa, si sus criterios "
                       "estan declarados y el metodo es evaluable"
                       + ("" if hidrologia is None else
                          ". Lo que lo detendria va en las filas «"
                          + POBLACION_HIDROLOGIA + "» de este punto"),
                       ETAPA_DEPENDE_DE_LA_HIDROLOGIA, False)
                continue
            if columna not in admiten:
                # LA CARGA VA PRIMERO (auditor adversarial de PF-2): en una
                # familia que no admite la celda vacia, M0 la rechaza antes
                # de que el JSON o una bandera lleguen a actuar.
                de_donde = concepto
                if columna in servicio.CLAVES_EXTERNAS and externos.dato(id_punto, columna) is not None:
                    de_donde += (". El JSON o la bandera la traen, pero M0 no "
                                 "admite la celda vacia en esta familia y la "
                                 "carga se detiene antes de leerlos")
                anadir(columna, COLUMNA, de_donde, ETAPA_CARGA, True)
                continue
            if columna in servicio.CLAVES_EXTERNAS and externos.dato(id_punto, columna) is not None:
                continue                      # la trae el JSON o una bandera
            if columna in servicio.COLUMNAS_DEL_TW:
                continue                      # es una via del TW: ver abajo
            grupos = _grupos_que_admiten(columna, familia)
            if not any(g.marca_pendiente for g in grupos):
                continue                      # regla declarada: no espera a nadie
            quien = "; ".join(g.quien_lo_debe for g in grupos)
            de_donde = f"{concepto}. Lo debe: {quien}"
            if columna == "S_cauce" and externos.dato(id_punto, "S_conducto") is None:
                de_donde += (". La via alterna del conducto (S_conducto, por "
                             "--datos-externos) tampoco esta declarada")
            exigida_por = servicio.FAMILIAS_QUE_EXIGEN_COLUMNA.get(columna)
            consumidores = _consumidores_de_calculo(columna, alcance)
            if exigida_por is not None:
                detiene = familia is None or familia in exigida_por
            else:
                detiene = bool(consumidores)
            etapa = (("la exige " + ", ".join(consumidores)) if detiene
                     else "ningun modulo de calculo de este alcance la consume")
            anadir(columna, COLUMNA, de_donde, etapa, detiene)

        # --- claves externas que no son columna -------------------------
        for clave in externas_no_columna:
            if not _aplica(clave, familia) or externos.dato(id_punto, clave) is not None:
                continue
            concepto = _ve.variable(clave).concepto
            if clave == "luz_m":
                anadir(clave, EXTERNO, f"{concepto}. {servicio.DETALLE_FALTA_LUZ}",
                       servicio.ETAPA_FALTA_LUZ, True)
            elif clave == "L_hidraulico_m":
                # --- T-9 --- La longitud por capacidad ya no se declara por
                # fuerza: sin ella, la Fase 10 la calcula con el ancho
                # tributario y la pendiente de la cuneta. Detiene solo si
                # falta alguno de los dos, y el texto los nombra: es el MISMO
                # detalle que el `Bloqueo` de `servicio._fase_10` llevara.
                extremo = extremos.get(id_punto)
                tramo_conocido = bool(getattr(extremo, "longitud_m", None))
                caudal_calculado = (not fila.get(m0.COLUMNA_CAUDAL, "")
                                    and externos.dato(id_punto,
                                                      m0.COLUMNA_CAUDAL) is None
                                    and id_punto in ids_con_caudal_calculable)
                faltan = tuple(c for c in servicio.claves_de_la_cuneta_necesarias(
                                   tramo_conocido, caudal_calculado,
                                   tipo_drenaje)
                               if externos.dato(id_punto, c) is None)
                if faltan:
                    anadir(clave, EXTERNO,
                           f"{concepto}. "
                           f"{servicio.detalle_falta_l_hidraulico(faltan)}",
                           servicio.ETAPA_FALTA_L_HIDRAULICO, True)
            elif clave == "inicio_tramo_cuneta_km":
                # --- T-9 (correcciones, H2) --- Sin extremo del tramo, VB1 no
                # se evalua y la corrida registra un bloqueo que espera este
                # dato; con un extremo, la obra anterior lo es y no falta.
                extremo = extremos.get(id_punto)
                if extremo is not None and not isinstance(
                        extremo, servicio.ExtremoDeTramo):
                    continue                  # el extremo levanto: no es falta
                if extremo is not None and extremo.extremo is None:
                    anadir(clave, EXTERNO,
                           f"{concepto}. {servicio.DETALLE_FALTA_EXTREMO_TRAMO}",
                           servicio.ETAPA_TRAMO_ALIVIO, True)
            elif clave == "TW_m":
                sin_via = servicio.tw_sin_via_de_sec_1_3(
                    None, _numero_o_none(fila.get("cota_TW", "")),
                    _numero_o_none(fila.get("Q_receptor_m3s", "")))
                if sin_via:
                    anadir(clave, EXTERNO,
                           f"{concepto}. Sin TW declarado, sin cota_TW y sin "
                           "Q_receptor_m3s (o sin 'seccion_receptor' declarado), "
                           "el TW cae en la ultima puerta de Sec. 1.3, el "
                           "criterio 'TW_receptor' (bloque 1)",
                           "tirante en el receptor (TW, Sec. 1.3)", False)
            elif clave in servicio.CLAVES_DE_V5_Y_V8:
                # --- almacenamiento-terraplen --- la cota de afectacion la
                # pide tambien el transito por embalse, antes del bucle y a
                # los dos alcances (V5 se difiere a perfil; el transito no).
                caudal_calculado = (not fila.get(m0.COLUMNA_CAUDAL, "")
                                    and externos.dato(id_punto,
                                                      m0.COLUMNA_CAUDAL) is None
                                    and id_punto in ids_con_caudal_calculable)
                if (clave == servicio.CLAVE_COTA_AFECTACION
                        and servicio.transito_exige_cota_de_afectacion(
                            id_punto, familia, externos, caudal_calculado)):
                    anadir(clave, EXTERNO,
                           f"{concepto}. {servicio.DETALLE_TRANSITO_SIN_COTA}",
                           servicio.ETAPA_TRANSITO, True)
                    continue
                # --- T-7b --- (PUNTO 0) El ancho del derecho de via (V5) y
                # el caudal y el tirante del evento extremo (V8) DETIENEN
                # solo cuando su verificacion no esta diferida por el alcance
                # Y el criterio que la habilita esta declarado: mientras ese
                # criterio siga vacio, la verificacion se detiene antes, en
                # el criterio (bloque 1), y el dato todavia no falta. La
                # etapa es la del `Bloqueo` que la corrida llevara.
                verificacion = servicio.VERIFICACION_QUE_EXIGE_LA_CLAVE[clave]
                if verificacion in servicio.VERIFICACIONES_DIFERIDAS_POR_ALCANCE.get(alcance, ()):
                    continue
                criterio = servicio.CRITERIO_QUE_EXIGE_LA_CLAVE[clave]
                declarado = ca.criterio_efectivo(criterio).valor
                if declarado is None:
                    continue
                # --- VE-5 fixve4 --- y los que la verificacion lee antes.
                if any(ca.criterio_efectivo(previo).valor is None
                       for previo in servicio.CRITERIOS_PREVIOS_DE_LA_CLAVE
                       .get(clave, ())):
                    continue
                # Las de V5 las piden SUS metodos (H2; VE-4c: el ancho, el
                # embalse a nivel y el perfil de remanso).
                metodos = servicio.METODO_QUE_EXIGE_LA_CLAVE.get(clave)
                if metodos is not None and declarado not in metodos:
                    continue
                # --- aud2 (pre-vuelo de iter17) --- el caudal del evento
                # extremo que la corrida calcula no es una falta que detenga.
                if (clave == servicio.CLAVE_Q_EVENTO_EXTREMO
                        and servicio.caudal_extremo_calculable(
                            hidrologia, id_punto, familia)):
                    obstaculos = tuple(
                        o for _etapa, o in servicio.anticipar_fase_hidrologia(
                            hidrologia, id_punto, familia,
                            area_ha=_numero_o_none(fila.get("area_ha", "")),
                            caudal_declarado=False))
                    if not obstaculos:
                        anadir(clave, EXTERNO,
                               f"{concepto}. {DETALLE_Q_EXTREMO_CALCULADO}",
                               ETAPA_DEPENDE_DE_LA_HIDROLOGIA, False)
                    else:
                        anadir(clave, EXTERNO,
                               f"{concepto}. "
                               f"{DETALLE_Q_EXTREMO_FASE_1_BIS_DETENIDA}"
                               + "; ".join(o.mensaje for o in obstaculos),
                               servicio.ETAPA_BUCLE_DE_MD, True)
                    continue
                anadir(clave, EXTERNO,
                       f"{concepto}. El criterio '{criterio}' esta declarado "
                       f"y {verificacion} lo necesita: sin el dato se "
                       "detiene con DatoFaltanteError",
                       servicio.ETAPA_BUCLE_DE_MD, True)
            elif clave == servicio.CLAVE_DESNIVEL_PERFIL_CANAL:
                # --- VE-3.10 --- El desnivel del perfil del canal (VC3): en
                # un paso de canal DETIENE el bucle de MD a los dos alcances,
                # como VC1 sin la coronacion (`_aplica` ya lo limita a la
                # Familia C). Mismo detalle que el `Bloqueo`.
                anadir(clave, EXTERNO,
                       f"{concepto}. {servicio.DETALLE_FALTA_DESNIVEL_CANAL}",
                       servicio.ETAPA_BUCLE_DE_MD, True)
            elif clave in servicio.EXTERNOS_CON_VIA_ALTERNA:
                # 7.B, la fila fija o el criterio de la Tabla N 02, y S_cauce:
                # no son faltas. S_conducto se nombra en la entrada de S_cauce
                # cuando las dos faltan.
                continue
            else:
                # Una clave nueva sin regla aqui ni via alterna declarada: se
                # DICE, con la particion que el test de PF-2 fija, en vez de
                # caerse del bucle en silencio.
                anadir(clave, EXTERNO,
                       f"{concepto}. Clave de CLAVES_EXTERNAS sin regla de "
                       "pre-vuelo ni via alterna declarada (EXTERNOS_CON_VIA_"
                       "ALTERNA): el pre-vuelo no sabe si detiene",
                       "sin regla de pre-vuelo", False)

        # --- VE-5 (catlic) --- la Fase 0-bis: el resultado de licuefaccion
        # del EMS, a expediente. Estima de MAS: la zona leida y el NF del
        # punto pueden hacer que AASHTO 10.5.4.2 no la exija.
        if familia is not None and not servicio._difiere(alcance, "ML_licuefaccion"):
            ems = externos.dato(id_punto, servicio.CLAVE_LICUEFACCION_EMS)
            if ems is None:
                anadir(servicio.CLAVE_LICUEFACCION_EMS, EXTERNO,
                       servicio.DETALLE_FALTA_LICUEFACCION,
                       servicio.ETAPA_LICUEFACCION, True)
            elif ems.valor.get("resultado") == servicio.ML.RESULTADO_LICUA and \
                    not ems.valor.get("mitigacion"):
                anadir(servicio.CLAVE_LICUEFACCION_EMS + ".mitigacion",
                       EXTERNO, servicio.DETALLE_FALTA_MITIGACION,
                       servicio.ETAPA_LICUEFACCION, True)

        # --- VE-4b --- lo que detendria la Fase 1-bis (ficha T1-04) ------
        # El servicio lo anticipa con la misma precedencia que la corrida:
        # el caudal declarado (celda o JSON) gana y solo se contrasta el
        # area escrita dos veces. Etapa y mensaje son los del Bloqueo.
        caudal_declarado = bool(fila.get(m0.COLUMNA_CAUDAL, "")) or (
            externos.dato(id_punto, m0.COLUMNA_CAUDAL) is not None)
        for etapa, obstaculo in servicio.anticipar_fase_hidrologia(
                hidrologia, id_punto, familia,
                area_ha=_numero_o_none(fila.get("area_ha", "")),
                caudal_declarado=caudal_declarado):
            anadir(obstaculo.dato, POBLACION_HIDROLOGIA,
                   (PUEDE_DETENER_SEGUN_TR if obstaculo.depende_del_tr else "")
                   + obstaculo.mensaje, etapa, True)
    return tuple(salida)


def lineas_del_prevuelo(estimado: Tuple[DatoFaltanteEstimado, ...]) -> Tuple[str, ...]:
    """Las lineas del bloque 4, una por falta, con el recuento delante."""
    detienen = [e for e in estimado if e.detiene]
    esperan = [e for e in estimado if not e.detiene]
    if not estimado:
        return ("Nada falta por punto: ninguna columna obligatoria vacía, ninguna "
                "clave externa sin declarar y ningún vacío que espere a un tablero.",)
    lineas = [f"Datos que faltan: {len(detienen)} que detienen una etapa y "
              f"{len(esperan)} que esperan a un tablero (estimación por punto)."]
    for e in detienen + esperan:
        familia = "" if e.familia is None else f" (Familia {e.familia.value})"
        estado = "DETIENE" if e.detiene else "espera"
        lineas.append(f"{e.id_punto}{familia} · {e.dato} · {estado} · {e.etapa} "
                      f"· {e.poblacion}: {e.de_donde}")
    return tuple(lineas)
