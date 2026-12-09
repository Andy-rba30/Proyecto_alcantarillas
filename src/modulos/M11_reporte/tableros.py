# -*- coding: utf-8 -*-
"""
M11_reporte.tableros
====================
Submodulo de Fase 11 (`M11_reporte`): bloque `tableros` (D3).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import (
    Any,
    Dict,
    List,
    Optional,
    Sequence,
    Tuple,
)
from src import (
    criterios_adoptados as ca,
    responsable as _responsable,
)
from src.modelos import TipoDeBloqueo

from src.modulos.M11_reporte._base import (
    COLUMNA_ESTADO,
    ITEM_EMBOCADURA,
    _md_texto,
)
from src.modulos.M11_reporte.trazabilidad import (
    ruta_hoja_de_ruta,
)

# ===========================================================================
# Tableros de pendientes, leidos de la hoja de ruta
# ===========================================================================

@dataclass(frozen=True)
class Tablero:
    """Un tablero de pendientes tal como lo publica la hoja de ruta."""

    numero: str                                  # "1", "2", "3"
    titulo: str
    glosa: str                                   # la linea en cursiva
    encabezados: Tuple[str, ...]
    filas: Tuple[Tuple[str, ...], ...]


_RE_TITULO_TABLERO = re.compile(r"^###\s+Tablero\s+(\S+)\s*[—–-]+\s*(.+?)\s*$")
_RE_GLOSA = re.compile(r"^\*(.+)\*$")
_RE_SEPARADOR = re.compile(r"^\|[\s:|-]+\|$")


def _celdas(linea: str) -> Tuple[str, ...]:
    """Parte una fila de tabla Markdown en sus celdas."""
    return tuple(c.strip() for c in linea.strip().strip("|").split("|"))


def tableros_pendientes(ruta: Optional[Path] = None) -> Tuple[Tablero, ...]:
    """
    Lee los Tableros 1, 2 y 3 de la hoja de ruta.

    No se transcriben en este modulo a proposito: una copia en Python seria una
    segunda fuente de verdad que envejece en silencio en cuanto la hoja pase a
    v8. Si la hoja cambia de forma y los tableros no se pueden leer, esto se
    detiene con ValueError: una memoria con el bloque de pendientes vacio diria
    que no queda nada pendiente, que es la mentira mas cara del expediente.

    EL FALLO RUIDOSO CUBRE TAMBIEN LA DEGRADACION PARCIAL (SIS-C-13). La
    version anterior solo se detenia cuando NINGUN tablero se podia leer. Un
    cambio de formato que rompiera la tabla de UNO de los tres --- el caso
    realista, porque el formato se toca tablero a tablero --- dejaba pasar los
    otros dos en silencio: la memoria imprimia 10 filas donde hay 15 y
    declaraba cerrado lo que no lo esta. Se comprueba, por lo tanto, que cada
    encabezado `Tablero N` encontrado en la hoja produjo su tablero. Un
    `Tablero N` que no produce tabla es inequivocamente un formato roto,
    porque el tablero solo nace cuando aparece su fila de encabezados.

    Lo que NO se comprueba, deliberadamente, es que cada tablero traiga
    filas: una tabla bien formada con cero filas de datos es lo que se ve
    cuando ese tablero ya no tiene pendientes, que es hacia donde el proyecto
    trabaja. Ver el razonamiento en el punto de uso, mas abajo.
    """
    hoja = ruta_hoja_de_ruta() if ruta is None else ruta
    tableros: List[Tablero] = []

    numero = titulo = glosa = ""
    encabezados: Tuple[str, ...] = ()
    filas: List[Tuple[str, ...]] = []
    dentro = False

    def cerrar() -> None:
        if dentro and encabezados:
            tableros.append(Tablero(numero=numero, titulo=titulo, glosa=glosa,
                                    encabezados=encabezados,
                                    filas=tuple(filas)))

    encabezados_hallados: List[str] = []
    for linea in hoja.read_text(encoding="utf-8").splitlines():
        cabecera = _RE_TITULO_TABLERO.match(linea)
        if cabecera:
            encabezados_hallados.append(cabecera.group(1))
            cerrar()
            numero, titulo = cabecera.group(1), cabecera.group(2)
            glosa, encabezados, filas, dentro = "", (), [], True
            continue

        if not dentro:
            continue

        if linea.startswith("#") or linea.startswith("---"):
            cerrar()
            dentro = False
            continue

        cursiva = _RE_GLOSA.match(linea.strip())
        if cursiva and not glosa:
            glosa = cursiva.group(1)
            continue

        if linea.startswith("|"):
            if _RE_SEPARADOR.match(linea.strip()):
                continue
            if not encabezados:
                encabezados = _celdas(linea)
            else:
                filas.append(_celdas(linea))
    cerrar()

    if not tableros:
        raise ValueError(
            f"No se pudo leer ningun 'Tablero N' en {hoja.name}. El bloque de "
            "pendientes de la memoria sale de ahi y no se inventa: revisa si "
            "la hoja de ruta cambio el formato de esos encabezados."
        )

    leidos = [t.numero for t in tableros]
    perdidos = [n for n in encabezados_hallados if n not in leidos]
    if perdidos:
        raise ValueError(
            f"En {hoja.name} hay encabezados de tablero que no produjeron "
            f"ninguna tabla: {perdidos}. Se leyeron {leidos}. El bloque de "
            "pendientes saldria incompleto y la memoria diria que queda menos "
            "pendiente de lo que queda: revisa el formato de esas tablas."
        )
    # UN TABLERO CON CERO FILAS NO SE RECHAZA, y conviene decir por que se
    # penso lo contrario. La primera version de este cierre añadia aqui un
    # tercer `raise` --- "un tablero vacio no es un tablero sin pendientes, es
    # un tablero que no se pudo leer" --- y esa frase es un supuesto sobre el
    # FUTURO del expediente, no una propiedad del formato: el proyecto trabaja
    # precisamente para vaciar los tableros, y el dia que uno cierre su ultima
    # fila legitimamente la memoria entera habria dejado de generarse con un
    # ValueError, sin forma de distinguirlo de un cambio de formato.
    #
    # La degradacion parcial que SIS-C-13 pide detectar la coge `perdidos`, y
    # la coge sin ambiguedad: `cerrar()` solo produce un `Tablero` cuando
    # encontro la FILA DE ENCABEZADOS, de modo que una tabla rota o retirada
    # deja su `Tablero N` sin producir nada y cae ahi. Una tabla bien formada
    # con cero filas de datos, en cambio, es exactamente lo que se ve cuando
    # ya no queda nada pendiente en ese tablero.
    return tuple(tableros)


def decision_embocadura(tableros: Sequence[Tablero]) -> Optional[str]:
    """
    Estado de la decision de embocadura del cabezal (item 2.3 del Tablero 2).

    Hasta T-11 era la columna "Tipo de cabezal" del cuadro resumen, la misma
    en todos los puntos. Desde T-11 (H8 de su auditoria) esa columna sale
    del PUNTO (`tipo_cabezal_del_punto`: la embocadura que T-7a resuelve por
    punto y el tipo de sus cabezales), porque la decision 2.3 es el borde de
    entrada del TUBO y no describe el marco de la Familia C (Carta 8). Esta
    lectura del tablero se conserva: dice que dice la v8. Devuelve None si el
    item no esta.
    """
    for tablero in tableros:
        encabezados = [_md_texto(c).lower() for c in tablero.encabezados]
        for fila in tablero.filas:
            if not fila or _md_texto(fila[0]) != ITEM_EMBOCADURA:
                continue
            if COLUMNA_ESTADO in encabezados:
                columna = encabezados.index(COLUMNA_ESTADO)
                if columna < len(fila):
                    return _md_texto(fila[columna])
            # Sin columna 'Estado' se devuelve la fila entera antes que una
            # celda elegida a dedo: de mas informacion no sale una lectura
            # equivocada, de la celda equivocada si.
            return " - ".join(_md_texto(c) for c in fila[1:] if c.strip())
    return None


# ===========================================================================
# --- aud2 M-09 --- Los tableros conciliados con la corrida
# ===========================================================================
# La seccion 4 de la memoria imprimia los Tableros 1 a 3 tal como los
# publica la hoja de ruta («2.1 ... Abierta», «3.1 ... Maxima») bajo la frase
# «Lo de aqui abajo no esta resuelto», en una memoria cerrada cuya corrida
# ya habia resuelto parte de esas filas (la M_w de la 2.2 declarada, el TW
# de todas las obras por `cota_TW`). La hoja no se toca: es la fuente
# normativa y sus tableros son su lista de trabajo. Lo que se añade es una
# columna por fila con lo que ESTA corrida dice de ella, leido del informe y
# de su contexto, y la regla del titular: una fila que sigue abierta con
# criticidad maxima es una condicion del cierre (B-01).
ESTADO_FILA_CERRADA = "cerrada en la hoja de ruta"
ESTADO_FILA_RESUELTA = "resuelta en esta corrida"
ESTADO_FILA_NO_GOBIERNA = "no gobierna ninguna obra de esta corrida"
ESTADO_FILA_ABIERTA = "abierta"
COLUMNA_CRITICIDAD = "criticidad"
COLUMNA_FUENTE = "fuente"
CRITICIDAD_MAXIMA = "maxima"
# Una celda que empieza asi dice que la hoja ya cerro la fila (Tablero 1:
# «VERIFICADO...»; Tablero 2: «Cerrada: ...»).
_PREFIJOS_DE_CERRADA = ("cerrad", "verificado")
_RE_ANIO = re.compile(r"\b(?:19|20)\d\d\b")


# Las vocales con tilde de las celdas de la hoja, sin `unicodedata` (M11 no
# lo importa: PC-21, `tests/test_ext10_multiobra.py`).
_SIN_TILDES = str.maketrans("áéíóúüÁÉÍÓÚÜ", "aeiouuAEIOUU")


def _normal(texto: str) -> str:
    """Minusculas y sin tildes, para comparar celdas de la hoja."""
    return _md_texto(texto).translate(_SIN_TILDES).lower().strip()


@dataclass(frozen=True)
class FilaConciliada:
    """Una fila de un tablero de la hoja, con lo que esta corrida dice de ella."""

    tablero: str
    item: str
    que: str
    estado: str                      # uno de los ESTADO_FILA_*
    como: str                        # la evidencia de la corrida, o "" si no hay
    criticidad_maxima: bool
    fuente: str = ""                 # la columna «Fuente» del tablero, si la hay

    @property
    def abierta(self) -> bool:
        return self.estado == ESTADO_FILA_ABIERTA


def _contexto(informe: Any) -> Any:
    from src.modelos import ContextoCorrida
    return ContextoCorrida.de(informe)


def _por_criterio(clave: str):
    """La fila la resuelve el criterio `clave` si la corrida lo uso con valor."""
    def conciliar(informe: Any, celdas: Tuple[str, ...]):
        contexto = _contexto(informe)
        if clave not in contexto.criterios_usados:
            return None
        valor = contexto.valores_efectivos.get(clave)
        if valor is None:
            return None
        origen = ("declarado para esta corrida"
                  if contexto.declarado_en_caliente(clave)
                  else "del archivo de criterios")
        return (ESTADO_FILA_RESUELTA,
                f"'{clave}' = {valor} ({origen}), usado por la corrida")
    return conciliar


def _sin_material(tipo_valor: str, nombre: str):
    """La fila solo importa si alguna obra ADOPTO el material."""
    def conciliar(informe: Any, celdas: Tuple[str, ...]):
        adoptados = [p for p in informe.puntos if p.dimensionado]
        if not adoptados or len(adoptados) != len(informe.puntos):
            return None
        if any(p.resultado.material.tipo.value == tipo_valor
               for p in adoptados):
            return None
        return (ESTADO_FILA_NO_GOBIERNA,
                f"ninguna de las {len(adoptados)} obras adopto {nombre}: la "
                "fila sigue abierta en la hoja, pero no decide ningun "
                "conducto de esta corrida")
    return conciliar


def _tw_y_familia_c(informe: Any, celdas: Tuple[str, ...]):
    """
    3.1: el TW de todas las obras y la Familia C completa.

    --- auditoria Fable 09/12 (M-5) --- La fila pide el caudal y la seccion
    de los canales a ANA o a la Junta de Usuarios, y se daba por resuelta con
    que las obras dimensionaran. Hoy, ademas, el caudal de CADA obra de la
    Familia C tiene que llevar la confirmacion de quien opera el canal
    (`procedencia_caudal_del_punto.confirmacion_operador`). Sin ella la fila
    sigue ABIERTA y dice de que obras: haberlo medido en campo da un diseño
    con datos, no la conformidad del operador.
    """
    from src.modelos import Familia, SECCION_RECEPTOR_MEDIDA, ViaDelTW
    from src.modulos.MH_hidrologia import confirmada_por_el_operador
    puntos = list(informe.puntos)
    if not puntos or not all(p.dimensionado for p in puntos):
        return None
    determinadas = (ViaDelTW.DECLARADO, ViaDelTW.COTA_TW)
    cuenta: Dict[str, int] = {}
    for p in puntos:
        tw = p.tw_sec13
        if tw is None:
            return None
        medido = (tw.via is ViaDelTW.MANNING_RECEPTOR
                  and tw.origen_seccion == SECCION_RECEPTOR_MEDIDA)
        if tw.via not in determinadas and not medido:
            return None
        cuenta[tw.via.value] = cuenta.get(tw.via.value, 0) + 1
    de_c = [p for p in puntos if p.punto.familia is Familia.C]
    vias = "; ".join(f"{n} por {via}" for via, n in cuenta.items())
    tw_resuelto = (f"el TW de las {len(puntos)} obras sale de datos del "
                   f"proyecto ({vias}), ninguno de escenarios acotados ni "
                   "del criterio 'TW_receptor'")
    sin_confirmar = [p.punto.id for p in de_c if not
                     confirmada_por_el_operador(p.procedencia_caudal)]
    if sin_confirmar:
        sin_procedencia = [p.punto.id for p in de_c
                           if p.procedencia_caudal is None]
        return (ESTADO_FILA_ABIERTA,
                f"{tw_resuelto}; pero el caudal y la seccion del canal de "
                f"{len(sin_confirmar)} de las {len(de_c)} obras de la Familia "
                "C son de levantamiento de campo o del proyecto, sin "
                "confirmacion de ANA ni de la Junta de Usuarios: "
                + ", ".join(sin_confirmar)
                + (f" (sin procedencia declarada: "
                   f"{', '.join(sin_procedencia)})" if sin_procedencia
                   else ""))
    familia_c = (f"las {len(de_c)} obras de la Familia C estan dimensionadas "
                 "con el caudal confirmado por el operador del canal"
                 if de_c else "la corrida no tiene obras de la Familia C")
    return (ESTADO_FILA_RESUELTA, f"{tw_resuelto}; {familia_c}")


def _serie_con_los_anios_fen(informe: Any, celdas: Tuple[str, ...]):
    """
    3.2: si la serie de la estacion contiene los años que la fila nombra.
    Los años se leen de la propia fila (no se transcriben aqui). Contestada
    por la corrida; queda RESUELTA solo si estan todos y si el caudal de
    TODAS las obras cuyo caudal depende de la lluvia (las familias de
    `M0.FAMILIAS_CON_CAUDAL_HIDROLOGICO`, A y B) lo calculo el programa con
    esa serie.

    --- banco de iter17 --- Antes pedia el caudal calculado en TODAS las
    obras, y una corrida con cruces de canal quedaba siempre abierta: el Q de
    la Familia C es el del canal (hoja de ruta, Sec. 2.3: «Q = caudal de
    diseño del canal (ANA / Junta)»), no sale de la serie de lluvia y la
    Fase 1-bis no lo calcula (`servicio._fase_hidrologia`). Esas obras se
    nombran «Q declarado, no depende de la serie». Una obra A o B con el Q
    declarado SI depende de la lluvia y el programa no sabe con que serie se
    hizo (`MH.AVISO_FEN_DEL_CAUDAL_DECLARADO`): con una sola, la fila sigue
    abierta y dice cual. Si ninguna obra depende de la lluvia, la fila no
    gobierna ninguna.

    --- cierre de condiciones (2026-12-08) --- Un cruce de canal cuyo Q
    declarado SUMA una parte calculada con la lluvia (la procedencia
    declarada del punto, `InformePunto.partes_de_la_lluvia`; C1-L2 en
    iter17, con la cuenca E-13) ya no se nombra «no depende de la serie»: se
    dice la parte, que se calculo fuera del programa y con que serie. Si la
    estacion y los años declarados son los de la serie de la corrida, la
    respuesta de la fila vale tambien para ella (segun lo declarado: el
    programa no rehace ese calculo); si no, la fila queda abierta por ella.
    """
    from src.modelos import ORIGEN_CAUDAL_CALCULADO
    from src.modulos.M0_carga import FAMILIAS_CON_CAUDAL_HIDROLOGICO
    anios = sorted({int(a) for a in _RE_ANIO.findall(" ".join(celdas))})
    hidrologia = getattr(informe, "hidrologia", None)
    if not anios or hidrologia is None or not hidrologia.estaciones:
        return None
    de_la_lluvia = [p for p in informe.puntos
                    if p.punto.familia in FAMILIAS_CON_CAUDAL_HIDROLOGICO]
    canales = [p for p in informe.puntos
               if p.punto.familia not in FAMILIAS_CON_CAUDAL_HIDROLOGICO]
    del_canal = [p.punto.id for p in canales
                 if not p.partes_de_la_lluvia()]
    declarado = (f". {', '.join(del_canal)}: Q declarado, no depende de la "
                 "serie (Familia C, el caudal del canal que cruza)"
                 if del_canal else "")
    otra_serie: List[str] = []
    for p in canales:
        for parte in p.partes_de_la_lluvia():
            serie = hidrologia.estaciones.get(parte["estacion"])
            presentes = (set() if serie is None
                         else {r.anio for r in serie.registros})
            misma = bool(presentes) and tuple(parte["anios"]) == (
                min(presentes), max(presentes))
            if not misma:
                otra_serie.append(p.punto.id)
            declarado += (
                f". {p.punto.id}: Q declarado; {parte['caudal_m3s']:.3f} m3/s "
                f"de el ({parte['que']}) dependen de la lluvia y se "
                "calcularon FUERA del programa con la estacion "
                f"{parte['estacion']} {parte['anios'][0]}-"
                f"{parte['anios'][1]} ({parte['fuente']}), "
                + ("la misma serie de la corrida, segun la procedencia "
                   "declarada; el programa no rehace ese calculo" if misma
                   else "que NO es la serie de la corrida: la fila no "
                        "contesta por esa parte"))
    if not de_la_lluvia and not otra_serie and not any(
            p.partes_de_la_lluvia() for p in canales):
        return (ESTADO_FILA_NO_GOBIERNA,
                "ninguna obra de esta corrida tiene un caudal que dependa de "
                "la lluvia" + declarado)
    calculados = [p for p in de_la_lluvia if p.caudal is not None
                  and p.caudal.origen == ORIGEN_CAUDAL_CALCULADO]
    sin_serie = [p.punto.id for p in de_la_lluvia
                 if p.caudal is None
                 or p.caudal.origen != ORIGEN_CAUDAL_CALCULADO]
    sin_serie += sorted(set(otra_serie))
    if sin_serie:
        return (ESTADO_FILA_ABIERTA,
                f"el caudal de {', '.join(sin_serie)} depende de la lluvia y "
                "no lo calculo el programa con la serie de la corrida (entro "
                "declarado o su calculo se detuvo): la corrida no contesta "
                "por el" + declarado)
    partes, faltan = [], []
    for nombre, serie in hidrologia.estaciones.items():
        presentes = {r.anio for r in serie.registros}
        fen = set(serie.anios_fen)
        estado = []
        for a in anios:
            if a in presentes:
                estado.append(f"{a} esta" + (" (FEN)" if a in fen else ""))
            else:
                estado.append(f"{a} NO esta")
                faltan.append(a)
        partes.append(f"estacion {nombre}, {len(presentes)} años "
                      f"({min(presentes)}-{max(presentes)}): "
                      + ", ".join(estado))
    tratamientos = sorted({str(p.caudal.tratamiento_fen)
                           for p in calculados})
    texto = ("contestada por la serie que declara la corrida: "
             + "; ".join(partes)
             + (f". El caudal de las {len(calculados)} obras que dependen "
                "de la lluvia se calculo con esa serie y "
                "'homogeneidad_serie_fen' = " + ", ".join(tratamientos)
                if calculados else "")
             + declarado)
    if faltan:
        return (ESTADO_FILA_ABIERTA,
                texto + ". Falta en la serie " + ", ".join(
                    str(a) for a in sorted(set(faltan)))
                + ": el caudal de diseño queda condicionado a ella")
    return ESTADO_FILA_RESUELTA, texto


# Que dato de la corrida concilia cada fila. Las que no estan aqui (y no
# cerro la hoja) quedan abiertas tal como la hoja las publica.
CONCILIADORES = {
    "2.1": _sin_material("hdpe", "HDPE"),
    "3.1": _tw_y_familia_c,
    "3.2": _serie_con_los_anios_fen,
    "3.5": _sin_material("tmc", "TMC"),
    # Las que resuelve un criterio: la lista es de `responsable` (ver alli
    # por que no se escriben las claves en M11).
    **{item: _por_criterio(clave) for item, clave
       in _responsable.CRITERIO_QUE_RESUELVE_LA_FILA.items()},
}


def conciliar_tableros(tableros: Sequence[Tablero],
                       informe: Any) -> Tuple[FilaConciliada, ...]:
    """
    --- aud2 M-09 --- Cada fila de los tableros con lo que esta corrida dice
    de ella: cerrada por la hoja, resuelta por la corrida, sin obra que la
    necesite, o abierta. La criticidad se lee de la columna «Criticidad»
    cuando el tablero la tiene.
    """
    salida: List[FilaConciliada] = []
    for tablero in tableros:
        encabezados = [_normal(c) for c in tablero.encabezados]
        col_crit = (encabezados.index(COLUMNA_CRITICIDAD)
                    if COLUMNA_CRITICIDAD in encabezados else None)
        col_fuente = (encabezados.index(COLUMNA_FUENTE)
                      if COLUMNA_FUENTE in encabezados else None)
        for fila in tablero.filas:
            if not fila:
                continue
            item = _md_texto(fila[0])
            que = _md_texto(fila[1]) if len(fila) > 1 else ""
            maxima = (col_crit is not None and col_crit < len(fila)
                      and _normal(fila[col_crit]) == CRITICIDAD_MAXIMA)
            if any(_normal(c).startswith(_PREFIJOS_DE_CERRADA)
                   for c in fila[1:]):
                estado, como = ESTADO_FILA_CERRADA, ""
            else:
                conciliador = CONCILIADORES.get(item)
                resultado = (None if conciliador is None
                             else conciliador(informe, tuple(fila)))
                estado, como = (resultado if resultado is not None
                                else (ESTADO_FILA_ABIERTA, ""))
            fuente = (_md_texto(fila[col_fuente])
                      if col_fuente is not None and col_fuente < len(fila)
                      else "")
            salida.append(FilaConciliada(tablero.numero, item, que, estado,
                                         como, maxima, fuente))
    return tuple(salida)


def filas_abiertas_de_criticidad_maxima(informe: Any,
                                        ruta: Optional[Path] = None
                                        ) -> Tuple[FilaConciliada, ...]:
    """
    --- aud2 M-09 --- Las filas de los tableros que siguen abiertas con
    criticidad maxima en esta corrida: las que el titular cuenta como
    condicion del cierre. Solo a expediente: a nivel de perfil los tableros
    no son la lista de trabajo (`bloque_pendientes`).
    """
    from src.modelos import ALCANCE_EXPEDIENTE
    if informe.alcance != ALCANCE_EXPEDIENTE:
        return ()
    return tuple(f for f in conciliar_tableros(tableros_pendientes(ruta),
                                               informe)
                 if f.abierta and f.criticidad_maxima)


# ===========================================================================
# Criterios pendientes que bloquearon una etapa
# ===========================================================================

@dataclass(frozen=True)
class CriterioBloqueante:
    """
    Un criterio sin valor, con todo lo que freno en esta corrida.

    Vive aqui y no en modelos.py por lo mismo que las estructuras del informe
    de cli.py: no fluye entre modulos de calculo, es una agregacion del
    reporte. La produce M11 y la consume tanto la memoria HTML como el volcado
    de texto de la CLI.
    """

    clave: str
    etiqueta: str
    concepto: str
    fuente: str
    reemplazado_por: Optional[str]
    fases: Tuple[str, ...]
    etapas: Tuple[str, ...]
    puntos: Tuple[str, ...]
    # True cuando TODO lo que este criterio detuvo estaba diferido por
    # alcance (EXT-G-02): el criterio sigue pendiente, pero no bloquea el
    # cierre de ESTA corrida. Antes el agregador mezclaba los dos casos y el
    # tablero de la GUI, el bloque de la memoria y el JSON los imprimian
    # iguales, de modo que «bloqueo esta corrida» era falso de la mitad de
    # las filas de una corrida de perfil.
    diferido: bool = False
    # QUIEN lo fija y CON QUE evidencia (E-B, E13 reducido), derivados de la
    # ficha por `src/responsable.py`: `resolucion` y `reemplazado_por`. La
    # pestaña 4, el JSON y el anticipo (antes de correr) leen la misma
    # derivacion.
    responsable: str = ""
    evidencia: str = ""
    # Donde se declara el criterio o dato de sitio pendiente en la interfaz o
    # en la linea de comandos (C4), derivado de `src/responsable.py`.
    donde_se_declara: str = ""


def criterios_bloqueantes(informe: Any) -> Tuple[CriterioBloqueante, ...]:
    """
    Agrupa los bloqueos de la corrida por criterio pendiente: la lista que el
    revisor necesita para saber que declarar primero (Sec. 0.7).
    """
    acumulado: Dict[str, Dict[str, list]] = {}
    reales: set = set()
    for id_punto, bloqueo in informe.bloqueos():
        if bloqueo.criterio is None:
            continue
        if not bloqueo.diferido_por_alcance:
            reales.add(bloqueo.criterio)
        entrada = acumulado.setdefault(bloqueo.criterio,
                                       {"fases": [], "etapas": [], "puntos": []})
        for campo, dato in (("fases", bloqueo.fase), ("etapas", bloqueo.etapa),
                            ("puntos", id_punto)):
            if dato is not None and dato not in entrada[campo]:
                entrada[campo].append(dato)

    salida = []
    for clave in sorted(acumulado):
        # Ver `ca.declaracion_de`: un [S] de corredor pendiente levanta la
        # misma CriterioPendienteError y no esta en CRITERIOS (SIS-A-05).
        declarado = ca.declaracion_de(clave)
        quien = _responsable.responsabilidad_de(declarado)
        donde = _responsable.donde_se_declara_criterio(clave)
        salida.append(CriterioBloqueante(
            clave=clave, etiqueta=declarado.etiqueta,
            concepto=declarado.concepto, fuente=declarado.fuente,
            reemplazado_por=declarado.reemplazado_por,
            fases=tuple(acumulado[clave]["fases"]),
            etapas=tuple(acumulado[clave]["etapas"]),
            puntos=tuple(acumulado[clave]["puntos"]),
            diferido=clave not in reales,
            responsable=quien.responsable, evidencia=quien.evidencia,
            donde_se_declara=donde))
    return tuple(salida)


# ===========================================================================
# Datos faltantes o invalidos que bloquearon una etapa (C4)
# ===========================================================================

@dataclass(frozen=True)
class DatoBloqueante:
    """
    Un dato de entrada faltante o invalido que detuvo una etapa en esta
    corrida, agregado para la pestaña 4 (C4).
    """

    dato: str
    tipo: str
    fases: Tuple[str, ...]
    etapas: Tuple[str, ...]
    puntos: Tuple[str, ...]
    donde_se_declara: str
    detalle: str
    diferido: bool = False


def datos_bloqueantes(informe: Any) -> Tuple[DatoBloqueante, ...]:
    """
    Agrupa los bloqueos de `informe.bloqueos()` debidos a datos faltantes o
    invalidos (`criterio is None` con `DATO_FALTANTE`, `DATO_INVALIDO` o
    `campo` informado), indicando donde se declara cada dato (C4).
    """
    acumulado: Dict[Tuple[str, str], Dict[str, Any]] = {}
    reales: set = set()
    for id_punto, bloqueo in informe.bloqueos():
        if bloqueo.criterio is not None:
            continue
        es_dato = (
            bloqueo.tipo in (TipoDeBloqueo.DATO_FALTANTE,
                             TipoDeBloqueo.DATO_INVALIDO)
            or bool(bloqueo.campo)
        )
        if not es_dato:
            continue
        clave_dato = str(bloqueo.campo or bloqueo.etapa or bloqueo.tipo.value)
        tipo_texto = str(bloqueo.tipo.value)
        llave = (clave_dato, tipo_texto)
        if not bloqueo.diferido_por_alcance:
            reales.add(llave)
        entrada = acumulado.setdefault(
            llave, {"fases": [], "etapas": [], "puntos": [], "detalle": ""}
        )
        for campo_lista, val in (("fases", bloqueo.fase),
                                 ("etapas", bloqueo.etapa),
                                 ("puntos", id_punto)):
            if val is not None and val not in entrada[campo_lista]:
                entrada[campo_lista].append(val)
        if not entrada["detalle"] and bloqueo.mensaje:
            entrada["detalle"] = bloqueo.mensaje

    salida = []
    for (clave_dato, tipo_texto) in sorted(acumulado):
        info = acumulado[(clave_dato, tipo_texto)]
        salida.append(DatoBloqueante(
            dato=clave_dato,
            tipo=tipo_texto,
            fases=tuple(info["fases"]),
            etapas=tuple(info["etapas"]),
            puntos=tuple(info["puntos"]),
            donde_se_declara=_responsable.donde_se_declara_dato(clave_dato),
            detalle=info["detalle"],
            diferido=(clave_dato, tipo_texto) not in reales,
        ))
    return tuple(salida)
