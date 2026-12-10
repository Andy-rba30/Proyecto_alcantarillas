"""
M12_metrados.py
===============
Fase 11 de la hoja de ruta v8, entregables 8 y 9 (VE-5, lote «met», item 8
del censo de pendientes):

    8. Especificaciones y METRADOS referidos a EG-2013: los conductos (Sec.
       505 a 508), los cabezales (503 y 504), su excavacion (501), el
       enrocado de salida y el geotextil bajo el (511).
    9. CUADRO DE COMPATIBILIDAD RASANTE-ALCANTARILLA: la salida de 7.A.

LO QUE ESTE MODULO NO HACE, Y ES LA REGLA QUE LO SOSTIENE: no vuelve a
diseñar. Lee las geometrias FINALES que las fases anteriores ya entregaron
--la seccion adoptada (Fase 4), las cotas de 7.B, la longitud de metrado
del barril y la geometria de los dos cabezales con su armado (Fase 9), la
proteccion de salida (Fase 6)-- y las MIDE con la regla de medicion de la
Seccion del EG-2013 que les toca. Cada renglon sale con su `PasoDeMemoria`
(la regla, la sustitucion con la procedencia de cada dimension y el
resultado), y M11 y la CLI solo lo formatean.

Las reglas de medicion que se aplican, con su cita del registro:

    conducto     m, entre las caras exteriores de los cabezales, a lo largo
                 del eje y siguiendo la pendiente (506.14, 507.12, 508.11);
                 el marco vaciado en sitio, m3 de concreto (503.12)
    excavacion   m3 en su posicion original, dentro de las lineas del
                 proyecto y con caras verticales (501.09): la zanja de un
                 tubo con el ancho de su Seccion (506.06, 507.05, 508.04) y
                 el fondo bajo el solado o la cama minima (506.07, 508.05);
                 las zapatas con sus dimensiones mas el sobreancho de
                 encofrado, hasta 45 cm (501.04); clasificada por material y
                 nivel freatico (501.01)
    concreto     m3 de mezcla colocada, con el vano del conducto descontado
                 (503.12); la clase de la Tabla 503-07
    acero        kg, por las barras propuestas y los pesos de la Tabla
                 504-01 (504.10), mas lo que agreguen anclajes y empalmes
                 (criterio [A] 'incremento_acero_por_despiece')
    enrocado     m3, con el apron de HEC-14 (3D en la boca, abocinado 1:3);
                 sin partida en el EG-2013 (603.10 mide defensas riberenas
                 por metro lineal)
    geotextil    m2, el area en planta del enrocado, traslapes incluidos
                 (511.13)
    relleno      m3 compactado en su posicion final, sin las estructuras y
                 dentro de las lineas del proyecto (502.10, partida 502.A)
    cama         m3, la cama del marco (506.07 por analogia; 'cama_marco')
    reemplazo    m3, el afirmado bajo cada alcantarilla que manda el estudio
                 de suelos (dos [S]); su excavacion, en la de la zanja
    revestimiento  m3, el talud de la entrada en dos franjas hasta HW mas
                 un resguardo ('revestimiento_talud_entrada' [A]); el piso
                 es la losa de entrega, que ya se mide

Ningun factor de desperdicio ni de esponjamiento: el EG-2013 mide la
excavacion en su posicion original y el concreto colocado, y pone el
desperdicio en el precio (503.13, 504.11).

CONVENCIONES GEOMETRICAS DEL METRADO, dichas porque la Fase 9 no las fija y
el metrado las necesita (cada paso las repite en su nota):

    * el eje x corre a lo largo del conducto desde la cara exterior del muro
      de entrada; el terreno y el fondo del conducto varian linealmente
      entre los pies de los dos cabezales;
    * la zanja del conducto corre entre los bordes de los TALONES de las dos
      zapatas: bajo el talon la excavacion es la de la zapata;
    * los aleros se miden a lo largo de su longitud desde el extremo del
      cabezal, sin descontar el encuentro de las zapatas en la esquina;
    * la losa de entrega ocupa el espacio entre los aleros: su ancho es la
      longitud del cabezal mas lo que cada alero se abre (L·sen alfa, con
      alfa medido desde la pared del barril) hasta la longitud de la losa;
      el dentellon corre a lo ancho de su borde libre.
"""

from __future__ import annotations

import bisect
import math
from collections import OrderedDict
from typing import Dict, List, NamedTuple, Optional, Sequence, Tuple

from src import criterios_adoptados as ca
from src import datos_sitio as ds
from src.constantes_fisicas import G
from src.modulos.M2_material import separacion_entre_tubos
from src.constantes_normativas import (
    ANCHO_ZANJA_EG2013, CITA_LONGITUD_TUBERIA_EG2013, CITA_PESO_BARRA_EG2013,
    CITA_SEPARACION_TUBOS_EG2013,
    CLASE_CONCRETO_CICLOPEO_EG2013, CLASES_CONCRETO_EG2013_MPA,
    CITA_SEPARACION_SECCIONES_EG2013,
    CLASES_CONCRETO_REFORZADO_EG2013, ESPESOR_MIN_CAMA_EG2013_M,
    PARTIDA_CONCRETO_ESPECIAL_FC,
    HEC14_APRON_ABOCINADO_POR_LONGITUD, HEC14_APRON_ANCHO_EN_LA_BOCA_EN_D,
    HEC14_RAPIDA_BLOQUE_TALUD_EN_H, HEC14_RAPIDA_PIEDRA_M,
    GEOTEXTIL_EROSION_CLASE,
    PARTIDA_ACERO_EG2013, PARTIDA_CONCRETO_EG2013, PARTIDA_EXCAVACION_EG2013,
    PARTIDA_CUNETA_REVESTIDA_EG2013, PARTIDA_DME_EG2013,
    PARTIDA_ENCAUZAMIENTO_EG2013, PARTIDA_TERRAPLEN_EG2013,
    PARTIDA_GEOTEXTIL_EG2013, PARTIDA_RELLENO_EG2013, PARTIDA_TUBERIA_EG2013,
    PESO_BARRA_KG_M_EG2013,
    REGLA_ZANJA_EXTERIOR_MAS, SIMBOLOS_SUCS,
    SIN_PARTIDA_ENROCADO_SALIDA_EG2013, SULFATOS, UNIDAD_KG, UNIDAD_M,
    UNIDAD_M2,
    UNIDAD_M3)
from src.dominios import MILIMETROS_POR_METRO, PORCENTAJE_POR_UNIDAD
from src.modulos.M7_geometria import factor_esviaje
from src.modulos.M9_cabezal import (CAMPO_ESPESOR_CAPA,
                                    CAMPO_GEOMALLAS_CAPA,
                                    CAMPO_SOBREANCHO_CAPA,
                                    TIPO_GRAVEDAD,
                                    requisitos_durabilidad_concreto)
from src.modulos.MC_canales import MATERIALES_EN_ROCA
from src.modelos import SECCION_ALERO, SECCION_ALERO_MITAD  # --- VE-6 ---
from src.modelos import ELEMENTO_ZAPATA_ALEROS  # --- VE-7 ---
from src.modelos import (
    CIFRAS_MAGNITUD, ELEMENTO_ALEROS, ELEMENTO_PANTALLA, ELEMENTO_ZAPATA,
    ESTADO_RASANTE_COMPATIBLE, ESTADO_RASANTE_SIN_TAMIZADO,
    ESTADO_RASANTE_SUBIR, MOTIVO_METODO_NO_EVALUABLE_METRADO,
    PARTIDA_DEL_EG2013, PARTIDA_ESPECIAL, RUBRO_ACERO, RUBRO_CAMA,
    RUBRO_CONCRETO, RUBRO_CONDUCTO, RUBRO_ENROCADO, RUBRO_EXCAVACION,
    RUBRO_GEOTEXTIL, RUBRO_LOSA, RUBRO_REEMPLAZO, RUBRO_RELLENO, RUBRO_REVESTIMIENTO,
    CriterioPendienteError, DatoFaltanteError, DatoInvalidoError,
    FilaCompatibilidadRasante,
    REVESTIMIENTO_CANAL_CONCRETO, RUBRO_CANAL,
    FormaSeccion, Magnitud, MetodoNoEvaluableError, RenglonDeMetrado,
    SeccionRectangular, TipoDeVeredicto, TotalDePartida, Veredicto, paso)
from src.tolerancias import TOL_UMBRAL_NORMATIVO

# Los criterios que este modulo lee, por su clave.
CRITERIO_SOBREANCHO = "sobreancho_excavacion_estructuras_m"
CRITERIO_INCREMENTO_ACERO = "incremento_acero_por_despiece"
CRITERIO_CLASE_LOSA = "clase_concreto_losa_entrega"
# --- cierre C2 ---
CRITERIO_RELLENO_SOBRE_CLAVE = "relleno_estructuras_sobre_clave_m"
CRITERIO_CAMA_MARCO = "cama_marco"
CRITERIO_REVESTIMIENTO_ENTRADA = "revestimiento_talud_entrada"
CRITERIO_TALUD_TERRAPLEN = "talud_terraplen"
# --- relleno con la geometria real ---
CRITERIO_SEPARACION_SECCIONES = "separacion_secciones_relleno_m"
DATO_ESPESOR_REEMPLAZO = "espesor_reemplazo_bajo_alcantarilla_m"
DATO_SOBREANCHO_REEMPLAZO = "sobreancho_reemplazo_bajo_alcantarilla_m"
CITA_CAMA_MARCO = "EG2013.506.07#ESPESOR"

# Los codigos de paso de la Fase 11 (`PasoDeMemoria.codigo`).
CODIGO_CONDUCTO = "11.1"
CODIGO_ZANJA = "11.2"
CODIGO_CIMIENTOS = "11.3"
CODIGO_CONCRETO = "11.4"
CODIGO_ACERO = "11.5"
CODIGO_LOSA = "11.6"
CODIGO_ENROCADO = "11.7"
CODIGO_GEOTEXTIL = "11.8"
CODIGO_EXCAVACION_ENROCADO = "11.7.e"      # --- aud3 m-2 ---
CODIGO_ENRASE_ENROCADO = "11.7.r"          # --- aud3 (cierre) ---

# Lo que dice cada renglon de excavacion segun la clase (501.01).
_EN_SECO = "en seco"
_BAJO_AGUA = "bajo agua (bajo el nivel freatico)"

NOTA_SIN_DESPERDICIO = (
    "Sin factor de desperdicio ni de esponjamiento: el EG-2013 mide la "
    "cantidad colocada o en su posicion original y pone el desperdicio en "
    "el precio unitario (503.13, 504.11).")


def _m(simbolo: str, valor, unidad: str, procedencia: str) -> Magnitud:
    return Magnitud(simbolo, valor, unidad, procedencia, cifras=CIFRAS_MAGNITUD)


def _sin_veredicto(explicacion: str) -> Veredicto:
    return Veredicto(tipo=TipoDeVeredicto.SIN_VEREDICTO, explicacion=explicacion)


# ===========================================================================
# Entregable 9 - Cuadro de compatibilidad rasante-alcantarilla (7.A)
# ===========================================================================

def fila_compatibilidad(*, punto, tamizado=None, cota_salida: Optional[float]
                        = None, seccion: str = "",
                        delta_no_factible: Optional[float] = None,
                        motivo: str = "") -> FilaCompatibilidadRasante:
    """
    Una fila del cuadro de compatibilidad rasante-alcantarilla (Fase 11,
    entregable 9: «salida de 7.A»).

    Con el `TamizadoRasante` de la seccion ADOPTADA (el que 7.B recalcula)
    transcribe sus cotas y su condicion gobernante, y calcula la HOLGURA:

        holgura = cota de rasante actual - cota de rasante minima de 7.A

    positiva es el margen y negativa lo que falta. Sin tamizado --el punto no
    dimensiono-- la fila dice por que: el delta de rasante del «no factible»
    de MD, si lo hubo (`delta_no_factible`), o el motivo.
    """
    comunes = dict(id_punto=punto.id, progresiva=punto.progresiva_display,
                   familia=punto.familia.value, seccion=seccion)
    if tamizado is None:
        if delta_no_factible is not None:
            return FilaCompatibilidadRasante(
                **comunes, estado=ESTADO_RASANTE_SUBIR,
                cota_rasante_actual=punto.cota_rasante,
                delta_rasante_m=delta_no_factible,
                holgura_m=-delta_no_factible,
                motivo=motivo or "ningun escalon cabe bajo la subrasante: "
                                 "el delta es la cota inferior de 7.A")
        return FilaCompatibilidadRasante(
            **comunes, estado=ESTADO_RASANTE_SIN_TAMIZADO,
            cota_rasante_actual=punto.cota_rasante,
            motivo=motivo or "el punto no llego a 7.A con una seccion "
                             "adoptada")
    holgura = tamizado.cota_rasante_actual - tamizado.cota_rasante_min
    return FilaCompatibilidadRasante(
        **comunes,
        estado=(ESTADO_RASANTE_COMPATIBLE if tamizado.factible
                else ESTADO_RASANTE_SUBIR),
        cota_rasante_actual=tamizado.cota_rasante_actual,
        cota_rasante_min=tamizado.cota_rasante_min,
        cota_por_recubrimiento=tamizado.cota_por_recubrimiento,
        cota_por_resguardo=tamizado.cota_por_resguardo,
        gobierna=tamizado.condicion_gobernante.value,
        holgura_m=holgura,
        delta_rasante_m=(None if tamizado.factible
                         else tamizado.delta_rasante_m),
        cota_entrada=tamizado.cota_entrada, cota_clave=tamizado.cota_clave,
        cota_salida=cota_salida, provisional=tamizado.provisional,
        aviso=tamizado.aviso, motivo=motivo)


# ===========================================================================
# Utilidades de geometria del metrado
# ===========================================================================

def integral_positiva(d0: float, d1: float, longitud: float) -> float:
    """
    ∫_0^L max(0, d(x)) dx con d lineal de d0 a d1: el area de la parte
    POSITIVA de un trapecio que puede cruzar el cero (la profundidad de una
    zanja que sale del terreno, o el espesor bajo el freatico que se anula).
    Exacta: si d cambia de signo, el area positiva es un triangulo.
    """
    if not longitud > 0:
        return 0.0
    if d0 >= 0 and d1 >= 0:
        return (d0 + d1) / 2 * longitud
    if d0 <= 0 and d1 <= 0:
        return 0.0
    positiva, negativa = (d0, d1) if d0 > 0 else (d1, d0)
    corte = longitud * positiva / (positiva - negativa)
    return positiva * corte / 2


def cota_del_freatico(punto) -> float:
    """
    La cota del nivel freatico de la obra, msnm: `cota_terreno` menos
    `NF_profundidad_m`, que se mide bajo el terreno natural del cruce. Es la
    misma que usan la flotacion (M8) y los cabezales (M9). Contra ella se
    reparte la excavacion en seco y bajo agua: el pie de un cabezal en un
    dren esta muy por debajo del terreno, y contarla desde el dejaba en seco
    lo que va bajo agua.
    """
    return punto.cota_terreno - punto.exigir("NF_profundidad_m")


def _seco_bajo(cota: float, cota_nf: float) -> float:
    """Cuanto se excava en seco desde `cota` hasta el freatico, m: cero si
    la cota ya esta bajo el agua."""
    return max(0.0, cota - cota_nf)


def integral_bajo_agua(d0: float, d1: float, sobre_nf0: float,
                       sobre_nf1: float, longitud: float) -> float:
    """
    ∫_0^L max(0, d(x) - max(0, h(x))) dx, con d (la profundidad excavada) y h
    (lo que el terreno queda sobre el freatico) lineales: el area excavada
    bajo el agua. Donde el terreno esta bajo el freatico (h < 0) va bajo el
    agua todo lo excavado. Exacta: se parte donde h cambia de signo.
    """
    if (sobre_nf0 < 0) == (sobre_nf1 < 0):
        return integral_positiva(d0 - max(0.0, sobre_nf0),
                                 d1 - max(0.0, sobre_nf1), longitud)
    t = sobre_nf0 / (sobre_nf0 - sobre_nf1)
    d_c = d0 + (d1 - d0) * t
    return (integral_positiva(d0 - max(0.0, sobre_nf0), d_c, t * longitud)
            + integral_positiva(d_c, d1 - max(0.0, sobre_nf1),
                                (1 - t) * longitud))


def _pie(g) -> float:
    """El terreno al pie del muro, msnm: desplante + D_f (la referencia de
    `M9.predimensionar_cabezal`)."""
    return g.cota_desplante + g.D_f


def _aleros(g) -> Tuple[Tuple[str, float, float], ...]:
    """(nombre, longitud, alfa con la pared del barril en grados) de los
    dos aleros del cabezal, o () sin aleros."""
    a = g.aleros
    if a is None:
        return ()
    return (("alero corto", a.longitud_corto, a.angulo_grados),
            ("alero largo", a.longitud_largo, a.angulo_largo_grados))


def _altura_media_alero(g) -> float:
    """La altura media del FUSTE de un alero sobre su zapata: la visible
    media sobre el pie mas lo que queda bajo el pie hasta la cara superior
    de su zapata (D_f - e_zapata del alero)."""
    a = g.aleros
    return ((a.altura_inicial + a.altura_final) / 2
            + g.D_f - a.espesor_zapata)


def _volumen_fuste_alero(g, L_i: float) -> float:
    """El volumen del fuste de UN alero de longitud L_i (ver
    `volumen_cabezal`): trapecio en el de gravedad, rectangulo en el de
    voladizo."""
    a = g.aleros
    bajo_el_pie = g.D_f - a.espesor_zapata
    h1, h2 = a.altura_inicial + bajo_el_pie, a.altura_final + bajo_el_pie
    k = ((g.espesor_base_muro - g.espesor_corona) / g.H
         if g.tipo == TIPO_GRAVEDAD else 0.0)
    media_cuadrado = (h1 * h1 + h1 * h2 + h2 * h2) / 3  # literal-ok: media de h² con h lineal
    return L_i * (a.espesor * (h1 + h2) / 2 + k / 2 * media_cuadrado)


def ancho_losa(g, x: float) -> float:
    """
    El ancho de la losa de entrega a la distancia x del cabezal: la
    longitud del cabezal mas lo que cada alero se abre hasta x (x·tan alfa
    mientras el alero llega, L·sen alfa despues), con alfa medido desde la
    pared del barril (ΘW del HDS-5). Sin aleros, la longitud del cabezal.
    """
    ancho = g.longitud
    for _nombre, L, alfa in _aleros(g):
        rad = math.radians(alfa)
        alcance = L * math.cos(rad)
        ancho += (x * math.tan(rad) if x <= alcance else L * math.sin(rad))
    return ancho


def area_losa(g) -> float:
    """
    ∫_0^L_losa ancho_losa(x) dx, exacta: por cada alero, la parte en que
    todavia se abre (triangulo) y la parte en que ya termino (rectangulo).
    """
    L_losa = g.losa.longitud
    area = g.longitud * L_losa
    for _nombre, L, alfa in _aleros(g):
        rad = math.radians(alfa)
        alcance = L * math.cos(rad)
        if L_losa <= alcance:
            area += math.tan(rad) * L_losa ** 2 / 2
        else:
            area += (math.tan(rad) * alcance ** 2 / 2
                     + L * math.sin(rad) * (L_losa - alcance))
    return area


def cortes_de_la_losa(losa) -> Tuple[float, float, float]:
    """
    --- segunda auditoria Fable (M-07) --- La losa de entrega frente al
    terreno de su extremo, con la cara superior en la solera
    (`LosaDeEntrega.cota_cara_superior`) y el dentellon medido desde el
    terreno hasta `cota_base_dentellon` (Lamina Nº 04, «0.80 min.»):

        d_c   = max(0, terreno - (solera - e))          cajeo de la losa
        h_bajo = max(0, (solera - e) - base_dentellon)  dentellon bajo la losa
        h_exc  = max(0, h_d - d_c)                      zanja del dentellon

    d_c es lo que se excava bajo el terreno para alojar la losa (501); con
    el terreno a la cota de la solera, d_c = e. h_bajo es el alto del
    concreto PROPIO del dentellon, el que queda bajo la cara inferior de la
    losa: con el terreno en la solera, h_d - e. h_exc es la zanja del
    dentellon por debajo del fondo del cajeo. Devuelve (d_c, h_bajo, h_exc).
    """
    inferior = losa.cota_cara_superior - losa.espesor
    d_c = max(0.0, losa.cota_terreno - inferior)
    h_bajo = max(0.0, inferior - losa.cota_base_dentellon)
    h_exc = max(0.0, losa.profundidad_dentellon - d_c)
    return d_c, h_bajo, h_exc


def solape_losa_y_zapatas(g, s: float) -> float:
    """
    --- aud3 m-4 (2026-12-09) --- El area de la losa de entrega que cae sobre
    la excavacion de las zapatas, en planta, m2: la losa arranca en la cara
    del muro y la zapata del cabezal sale `punta` + s delante de ella; la de
    cada alero sale lo mismo hacia adentro, a lo largo del alero. Ahi el
    cajeo de la losa ya va dentro de la excavacion de la zapata, que baja
    mas.

        A = L_c·x_0 + Σ (punta + s)·max(0, min(L_losa, L_i·cos alfa) - x_0)
                                    / cos alfa,   x_0 = min(punta + s, L_losa)

    sin pasar de A_losa. La punta de los aleros es la del cabezal
    (`M9.predimensionar_cabezal` la usa para las dos). Sin `ancho_punta`
    (una geometria de tanteo) es 0.
    """
    ancho_punta = getattr(g, "ancho_punta", None)
    if g.losa is None or ancho_punta is None:
        return 0.0
    punta = ancho_punta + s
    x_0 = min(punta, g.losa.longitud)
    area = g.longitud * x_0
    for _nombre, L, alfa in _aleros(g):
        coseno = math.cos(math.radians(alfa))
        hasta = min(g.losa.longitud, L * coseno)
        if hasta > x_0 + TOL_UMBRAL_NORMATIVO:
            area += punta * (hasta - x_0) / coseno
    return min(area, area_losa(g))


def area_exterior_del_conducto(seccion, espesor: float,
                               celdas: int) -> float:
    """El area que encierra la superficie exterior del conducto, con todas
    sus celdas: el vano que descuenta el concreto de un cabezal."""
    if isinstance(seccion, SeccionRectangular):
        return (seccion.ancho_exterior_de_celdas(espesor, celdas)
                * seccion.canto_exterior(espesor))
    return celdas * seccion.area_exterior(espesor)


def _ancho_exterior(seccion, espesor: float, celdas: int) -> float:
    if isinstance(seccion, SeccionRectangular):
        return seccion.ancho_exterior_de_celdas(espesor, celdas)
    return seccion.ancho_exterior(espesor)


def _extremos(cabezal):
    """
    Los cabezales que se miden, con su nombre. --- paso 4 --- Con la caja de
    entrada (`CabezalDelPunto.caja_entrada`) el de entrada NO se mide: la
    caja lo reemplaza (`renglones_caja_entrada` y la excavacion de la caja
    en `renglones_excavacion`).
    """
    todos = ((cabezal.entrada.extremo or "entrada", cabezal.entrada),
             (cabezal.salida.extremo or "salida", cabezal.salida))
    if getattr(cabezal, "caja_entrada", None) is not None:
        return todos[1:]
    return todos


# ===========================================================================
# Entregable 8 - Metrados
# ===========================================================================

def renglones_conducto(*, material, seccion, celdas: int, espesor: float,
                       cabezal, S: float, cartela_m: float = 0.0,
                       fc_mpa: Optional[float] = None
                       ) -> Tuple[RenglonDeMetrado, ...]:
    """
    El conducto (EG-2013 506.14, 507.12, 508.11; 503.12 para el marco).

        L_eje = L_metrado · sqrt(1 + S^2)

    L_metrado es la longitud del barril en planta que la Fase 9 cierra con
    el relleno retenido y los dos muros (`CabezalDelPunto.longitud_metrado`,
    ficha T7A-06): entre las caras exteriores de los cabezales. La
    especificacion manda medirla «a lo largo del eje longitudinal y siguiendo
    la pendiente», de ahi el factor. Un tubo se mide en m (partida 50x.A); un
    marco vaciado en sitio no es tuberia y se mide en m3 de concreto:

        V = (Bc · B'c - N · B · H + 4 · N · c^2/2) · L_eje

    --- arreglos de fallas (punto 2) --- `cartela_m` es la cartela a 45
    grados que el portico adopto (`DisenoPortico.geometria.cartela_m`): sus
    cuatro triangulos por celda se suman al concreto. Sin cartela, cero.

    --- segunda auditoria Fable (M-08) --- `fc_mpa` es el f'c con que se
    armo el portico (`DisenoPortico.fc_mpa`): la clase del marco sale de el
    (`partida_del_concreto`). None si el portico no se armo: entonces
    «Clase sin determinar», con ese motivo en el aviso.
    """
    L = cabezal.longitud_metrado
    if L is None:
        raise DatoFaltanteError(
            "longitud_metrado", id_punto=cabezal.id_punto,
            detalle="la Fase 9 no cerro la longitud entre cabezales ("
                    + (cabezal.motivo_sin_longitud or "sin motivo") + "): sin "
                    "ella no hay caras exteriores entre las que medir el "
                    "conducto (EG-2013 506.14)")
    factor = math.sqrt(1 + S ** 2)
    L_eje = L * factor
    sust = (_m("L_metrado", L, "m", "Fase 9, longitud entre cabezales mas "
               "los dos muros (paso 9.0.5)"),
            _m("S", S, "m/m", "pendiente del conducto con que corrio el "
               "diseño (Fase 7.B)"))
    if material.forma is FormaSeccion.RECTANGULAR:
        A_ext = area_exterior_del_conducto(seccion, espesor, celdas)
        A_int = celdas * seccion.B * seccion.H
        A_cart = 4 * celdas * cartela_m ** 2 / 2   # literal-ok: cuatro triangulos de c^2/2 por celda
        V = (A_ext - A_int + A_cart) * L_eje
        pc = partida_del_concreto(fc_mpa, None, "marco",
                                  "el portico del marco no se armo")
        p = paso(
            "F11.CONDUCTO", codigo=CODIGO_CONDUCTO,
            que="Metrado del marco vaciado en sitio: concreto estructural",
            formula=("V = (Bc·B'c - N·B·H"
                     + (" + 4·N·c^2/2" if cartela_m > 0 else "")
                     + ")·L_metrado·sqrt(1 + S^2)"),
            formula_cita_id="EG2013.503.12",
            sustitucion=sust + (
                _m("Bc·B'c", A_ext, "m2", f"area exterior de {celdas} "
                   "celda(s) con el espesor de pared adoptado"),
                _m("N·B·H", A_int, "m2", "area interior de las celdas"),
                _m("f'c", fc_mpa if fc_mpa is not None else "sin armado",
                   "MPa", "con el que se armo el portico (Fase 8)"))
            + ((_m("c", cartela_m, "m", "cartela a 45 grados del portico "
                   "(F8.PORTICO_CARTELA)"),
                _m("4·N·c^2/2", A_cart, "m2", "las cuatro cartelas de cada "
                   "celda")) if cartela_m > 0 else ()),
            resultado=_m("V", V, "m3", "concreto del marco, medido como "
                         f"estructura (503.12): {pc.rotulo}"),
            veredicto=_sin_veredicto("metrado: no se contrasta"),
            citas_textuales=("EG2013.503.12",),
            nota_del_proyecto=(
                "El marco no es una tuberia: el EG-2013 no tiene partida de "
                "cajon y se construye bajo la Seccion 503 (num. 503.10 h)). "
                "Su acero se metra aparte, con los armados del portico (VE-7, "
                "`renglones_acero_portico`), cuando el portico se arma. "
                + NOTA_SIN_DESPERDICIO))
        return (RenglonDeMetrado(
            rubro=RUBRO_CONDUCTO, elemento="marco vaciado en sitio",
            partida=pc.partida, descripcion=pc.descripcion,
            etiqueta_partida=pc.etiqueta,
            unidad=UNIDAD_M3, cantidad=V, paso=p,
            # --- aud2 M-02 --- se retiro el aviso «el armado de la seccion
            # del marco esta fuera del alcance declarado»: el portico se arma
            # y su acero se metra (`renglones_acero_portico`). --- M-08 --- la
            # clase sale del f'c del portico; solo hay aviso si no se armo o
            # si su f'c pasa a partida especial (`partida_del_concreto`).
            avisos=(pc.aviso,) if pc.aviso else (),
            desglose=(("seccion de concreto por metro (m2)",
                       A_ext - A_int + A_cart),
                      ("longitud a lo largo del eje (m)", L_eje))),)
    tipo = material.tipo.value
    codigo, plantilla = PARTIDA_TUBERIA_EG2013[tipo]
    cita = CITA_LONGITUD_TUBERIA_EG2013[tipo]
    D = seccion.D
    descripcion = plantilla.format(D_mm=f"{D * MILIMETROS_POR_METRO:.0f}",
                                   D_m=f"{D:.2f}")
    p = paso(
        "F11.CONDUCTO", codigo=CODIGO_CONDUCTO,
        que="Metrado del conducto: tuberia entre las caras exteriores de "
            "los cabezales, siguiendo la pendiente",
        formula="L_eje = N · L_metrado · sqrt(1 + S^2)",
        formula_cita_id=cita,
        sustitucion=sust + (_m("N", celdas, "", "barriles del conducto"),),
        resultado=_m("L_eje", celdas * L_eje, "m", f"partida {codigo}"),
        veredicto=_sin_veredicto("metrado: no se contrasta"),
        citas_textuales=(cita,),
        nota_del_proyecto=(
            "La partida incluye el solado o la cama y la sujecion; la "
            "excavacion y el relleno se pagan aparte (Secciones 501 y 502)."))
    return (RenglonDeMetrado(
        rubro=RUBRO_CONDUCTO, elemento="conducto", partida=codigo,
        descripcion=descripcion, unidad=UNIDAD_M, cantidad=celdas * L_eje,
        paso=p, desglose=(("longitud en planta (m)", L),
                          ("factor de pendiente", factor))),)


def _clasificacion_del_material(punto) -> bool:
    """
    True si la excavacion es en ROCA, False si en material comun (501.01).
    Material comun es «toda excavación de materiales no cubiertos» por la
    roca: el punto lo es si su calicata declara un suelo SUCS (E.050, Figura
    3; un simbolo doble como «SP-SM» se lee simbolo por simbolo). Un
    `sucs_fundacion` que no es un simbolo de suelo no se interpreta: puede
    ser roca, y la partida 501.A/B no se supone.
    """
    simbolos = [s.strip().upper()
                for s in str(punto.sucs_fundacion or "").split("-")]
    if simbolos and all(s in SIMBOLOS_SUCS for s in simbolos):
        return False
    raise DatoFaltanteError(
        "sucs_fundacion", id_punto=punto.id,
        detalle=f"«{punto.sucs_fundacion}» no es un simbolo de suelo de la "
                "E.050 (Figura 3): la excavacion puede ser en roca (501.A o "
                "501.B, la que exige explosivos) y el metrado no la "
                "clasifica. Declarar el suelo de la calicata, o metrar la "
                "roca con el estudio de suelos")


def renglones_excavacion(*, punto, material, seccion, celdas: int,
                         espesor: float, cabezal, cota_solera_entrada: float,
                         cota_solera_salida: float,
                         espesor_manto: float = 0.0
                         ) -> Tuple[RenglonDeMetrado, ...]:
    """
    La excavacion para estructuras (EG-2013 501.09): la zanja del conducto y
    la de los cimientos de los dos cabezales (zapata, aleros y dentellon),
    cada una partida en «en seco» y «bajo agua» por la COTA del nivel
    freatico de la obra (501.01; `cota_del_freatico`). Volumen en su posicion
    original, caras verticales.

    ZANJA. Ancho W de la Seccion del tubo (506.06: Bc + 0.60 m; 507.05:
    1.5·D; 508.04: 2·D) o, en un marco, su ancho exterior mas el sobreancho
    de 501.04 o, si es mayor, el de su cama; y no menos que el manto
    drenante, con `espesor_manto` a cada lado (cero sin el). Fondo bajo el fondo exterior
    del conducto con el solado o la cama minima (15 cm; el marco, su cama,
    'cama_marco'). Debajo, el reemplazo del estudio de suelos, con su ancho
    (paso 11.2.r). Corre entre los bordes de los
    talones, y su profundidad d(x) = terreno(x) - fondo(x) es lineal:

        V = W · ∫ max(0, d(x)) dx
        V_agua = W · ∫ max(0, d(x) - max(0, terreno(x) - freatico)) dx

    CIMIENTOS. Por cabezal, con s el sobreancho ('sobreancho_excavacion_
    estructuras_m', cero sin declarar):

        zapata      (B + 2s)(L_c + 2s) · D_f
        aleros      (B_al + 2s)(L_i + 2s) · D_f, cada uno
        cajeo       (A_losa - solape con las zapatas) · d_c  (la losa, con
                    su cara superior en la solera; segunda auditoria Fable,
                    M-07; `solape_losa_y_zapatas`, aud3 m-4)
        dentellon   b_d · ancho de la losa en su borde · (h_d - d_c)

    (`cortes_de_la_losa`: d_c = max(0, terreno - (solera - e)).)
    """
    cota_nf = cota_del_freatico(punto)
    m_nf = _m("freatico", cota_nf, "msnm",
              "cota_terreno - NF_profundidad_m del punto")
    en_roca = _clasificacion_del_material(punto)
    s = ca.valor_si_declarado(CRITERIO_SOBREANCHO)
    s_origen = (f"'{CRITERIO_SOBREANCHO}' declarado" if s is not None else
                "sin declarar: caras verticales conforme a la estructura "
                "(501.04)")
    s = 0.0 if s is None else s
    renglones: List[RenglonDeMetrado] = []
    ent, sal = cabezal.entrada, cabezal.salida
    L_met = cabezal.longitud_metrado
    if L_met is None:
        raise DatoFaltanteError(
            "longitud_metrado", id_punto=punto.id,
            detalle="sin la longitud entre cabezales no se ubican los "
                    "talones entre los que corre la zanja")

    # --- zanja del conducto ------------------------------------------------
    # --- cierre C2 --- la geometria la comparte con la cama, el reemplazo y
    # el relleno (`zanja_del_conducto`).
    z = zanja_del_conducto(material=material, seccion=seccion, celdas=celdas,
                           espesor=espesor, cabezal=cabezal,
                           cota_solera_entrada=cota_solera_entrada,
                           cota_solera_salida=cota_solera_salida)
    W, regla_ancho, cama, L_zanja = z.W, z.regla_ancho, z.cama, z.L_zanja
    W_manto = z.ancho_exterior + 2 * espesor_manto
    if W_manto > W:
        W = W_manto
        regla_ancho = (f"Bc + 2·{espesor_manto:.3f} del manto drenante = "
                       f"{z.ancho_exterior:.3f} + {2 * espesor_manto:.3f}")
    es_marco = material.forma is FormaSeccion.RECTANGULAR
    pie_e, pie_s = _pie(ent), _pie(sal)
    d_a = z.terreno_a - (z.fondo_a - cama)
    d_b = z.terreno_b - (z.fondo_b - cama)
    # lo que el terreno queda sobre el freatico en cada borde (negativo: el
    # terreno esta bajo el agua)
    h_a, h_b = z.terreno_a - cota_nf, z.terreno_b - cota_nf
    V_zanja = W * integral_positiva(d_a, d_b, L_zanja)
    V_zanja_agua = W * integral_bajo_agua(d_a, d_b, h_a, h_b, L_zanja)
    citas_zanja = tuple(c for c in ("EG2013.501.09", z.cita_ancho,
                                    *z.citas_de_tubos, z.cita_cama,
                                    "EG2013.501.01#CLASES") if c)
    p = paso(
        "F11.EXCAVACION", codigo=CODIGO_ZANJA,
        que="Metrado de la excavacion de la zanja del conducto",
        formula="V = W·∫max(0, d(x))dx;  V_agua = W·∫max(0, d(x) - "
                "max(0, terreno(x) - freatico))dx;  "
                "d = terreno - (solera - t - cama)",
        formula_cita_id="EG2013.501.09",
        sustitucion=(
            _m("W", W, "m", regla_ancho),
            _m("t", espesor, "m", "espesor de pared adoptado (Fase 3)"),
            _m("cama", cama, "m", f"cama del marco ('{CRITERIO_CAMA_MARCO}' "
               "[N→])" if es_marco else "solado o cama minima de la Seccion "
               "del tubo"),
            _m("terreno_e / terreno_s", f"{pie_e:.3f} / {pie_s:.3f}", "msnm",
               "pie de cada cabezal (Fase 9)"),
            _m("solera_e / solera_s", f"{cota_solera_entrada:.3f} / "
               f"{cota_solera_salida:.3f}", "msnm", "fondo del conducto en "
               "cada extremo (7.B)"),
            _m("L_zanja", L_zanja, "m", "entre los bordes de los talones: "
               "L_metrado - (e_muro + talon) en cada extremo"),
            _m("d_a / d_b", f"{d_a:.3f} / {d_b:.3f}", "m", "profundidad en "
               "los bordes de los talones (negativa: el conducto va sobre el "
               "terreno, en relleno)"),
            m_nf),
        resultado=_m("V", V_zanja, "m3", f"de ellos {V_zanja_agua:.3f} m3 "
                     "bajo el nivel freatico"),
        veredicto=_sin_veredicto("metrado: no se contrasta"),
        citas_textuales=citas_zanja,
        nota_del_proyecto=(
            "El terreno y el fondo varian linealmente entre los pies de los "
            "dos cabezales; bajo los talones la excavacion es la de la zapata "
            "(paso 11.3). En su posicion original: sin esponjamiento."))
    renglones.extend(_renglones_por_agua(
        punto=punto, en_roca=en_roca, elemento="zanja del conducto",
        V=V_zanja, V_agua=V_zanja_agua, paso_=p))

    # --- cierre C2 --- la excavacion del REEMPLAZO bajo la zanja: la capa de
    # espesor e_r, con su ancho W_r, bajo el fondo de la zanja.
    e_r, s_r = reemplazo_bajo_el_conducto()
    W_r = z.ancho_exterior + 2 * s_r
    V_r = W_r * (integral_positiva(d_a + e_r, d_b + e_r, L_zanja)
                 - integral_positiva(d_a, d_b, L_zanja))
    V_r_agua = W_r * (integral_bajo_agua(d_a + e_r, d_b + e_r, h_a, h_b,
                                         L_zanja)
                      - integral_bajo_agua(d_a, d_b, h_a, h_b, L_zanja))
    p = paso(
        "F11.EXCAVACION", codigo=f"{CODIGO_ZANJA}.r",
        que="Metrado de la excavacion del reemplazo bajo el conducto",
        formula="V = W_r·[∫max(0, d + e_r)dx - ∫max(0, d)dx];  "
                "W_r = Bc + 2·s_r",
        formula_cita_id="EG2013.501.09",
        sustitucion=(
            _m("Bc", z.ancho_exterior, "m", "ancho exterior del conducto"),
            _m("e_r", e_r, "m", f"'{DATO_ESPESOR_REEMPLAZO}' [S]"),
            _m("s_r", s_r, "m", f"'{DATO_SOBREANCHO_REEMPLAZO}' [S]"),
            _m("W_r", W_r, "m", "ancho del reemplazo"),
            _m("d_a / d_b", f"{d_a:.3f} / {d_b:.3f}", "m", "profundidad del "
               "fondo de la zanja en los bordes de los talones"),
            m_nf),
        resultado=_m("V", V_r, "m3", f"de ellos {V_r_agua:.3f} m3 bajo el "
                     "nivel freatico"),
        veredicto=_sin_veredicto("metrado: no se contrasta"),
        citas_textuales=("EG2013.501.09", "EG2013.501.01#CLASES"),
        nota_del_proyecto=(
            "El estudio de suelos manda reemplazar el suelo bajo cada "
            "alcantarilla: la capa va bajo el fondo de la zanja, con su "
            "propio ancho. Solo se excava la parte que queda bajo el "
            "terreno; con el conducto en relleno, el reemplazo va sobre el "
            "terreno y no se excava. En su posicion original: sin "
            "esponjamiento."))
    renglones.extend(_renglones_por_agua(
        punto=punto, en_roca=en_roca, elemento="reemplazo bajo el conducto",
        V=V_r, V_agua=V_r_agua, paso_=p))

    # --- cimientos de los cabezales ---------------------------------------
    for extremo, g in _extremos(cabezal):
        partes: List[Tuple[str, float, float]] = []   # (parte, V, V_agua)
        seco = _seco_bajo(_pie(g), cota_nf)
        D_agua = max(0.0, g.D_f - seco)
        A_zap = (g.B + 2 * s) * (g.longitud + 2 * s)
        partes.append(("zapata del cabezal", A_zap * g.D_f, A_zap * D_agua))
        for nombre, L_i, _alfa in _aleros(g):
            A_al = (g.aleros.ancho_zapata + 2 * s) * (L_i + 2 * s) \
                if L_i > TOL_UMBRAL_NORMATIVO else 0.0
            partes.append((f"zapata del {nombre}", A_al * g.D_f,
                           A_al * D_agua))
        if g.losa is not None:
            lo = g.losa
            # --- M-07 --- el cajeo de la losa (su cara superior en la
            # solera) y, bajo el, la zanja del dentellon hasta su base.
            d_c, _h_bajo, h_exc = cortes_de_la_losa(lo)
            # --- aud3 m-4 --- sin lo que ya excava la zapata.
            A_cajeo = area_losa(g) - solape_losa_y_zapatas(g, s)
            if d_c > TOL_UMBRAL_NORMATIVO:
                partes.append(("cajeo de la losa de entrega", A_cajeo * d_c,
                               A_cajeo * max(0.0, d_c - seco)))
            A_dent = lo.ancho_dentellon * ancho_losa(g, lo.longitud)
            partes.append(("dentellon de la losa", A_dent * h_exc,
                           A_dent * max(0.0, lo.profundidad_dentellon
                                        - max(seco, d_c))))
        V = sum(v for _p, v, _a in partes)
        V_agua = sum(a for _p, _v, a in partes)
        p = paso(
            "F11.EXCAVACION", codigo=f"{CODIGO_CIMIENTOS}.{extremo[0]}",
            que=f"Metrado de la excavacion de los cimientos del cabezal de "
                f"{extremo}",
            formula="V = Σ A_i · h_i;  zapata (B + 2s)(L_c + 2s)·D_f; aleros "
                    "(B_al + 2s)(L_i + 2s)·D_f; cajeo de la losa, fuera de "
                    "las zapatas, (A_losa - A_solape)·d_c; "
                    "dentellon b_d·ancho·(h_d - d_c)",
            formula_cita_id="EG2013.501.09",
            sustitucion=(
                _m("s", s, "m", s_origen),
                _m("B / L_c / D_f", f"{g.B:.3f} / {g.longitud:.3f} / "
                   f"{g.D_f:.3f}", "m", "geometria final del cabezal (Fase "
                   "9)"),
                _m("pie", _pie(g), "msnm", "el terreno al pie del cabezal, "
                   "desde donde se excava"), m_nf) + tuple(
                _m(parte, v, "m3", f"{a:.3f} m3 bajo el nivel freatico")
                for parte, v, a in partes),
            resultado=_m("V", V, "m3", f"de ellos {V_agua:.3f} m3 bajo el "
                         "nivel freatico"),
            veredicto=_sin_veredicto("metrado: no se contrasta"),
            citas_textuales=("EG2013.501.09", "EG2013.501.04#CARAS",
                             "EG2013.501.04#ENCOFRADO",
                             "EG2013.501.01#CLASES"),
            nota_del_proyecto=(
                "Desde el terreno al pie del cabezal hasta el desplante, con "
                "caras verticales. Los aleros se miden desde el extremo del "
                "cabezal, sin descontar el encuentro de las zapatas en la "
                "esquina."))
        renglones.extend(_renglones_por_agua(
            punto=punto, en_roca=en_roca,
            elemento=f"cimientos del cabezal de {extremo}",
            V=V, V_agua=V_agua, paso_=p,
            desglose=tuple((parte, v) for parte, v, _a in partes)))
    # --- paso 4 --- la excavacion de la caja de entrada, que reemplaza a
    # los cimientos del cabezal de entrada (`_extremos`).
    caja = getattr(cabezal, "caja_entrada", None)
    if caja is not None:
        a, l, e = (caja.caja.ancho_interior_m, caja.caja.largo_interior_m,
                   caja.espesor_m)
        A = (a + 2 * e + 2 * s) * (l + 2 * e + 2 * s)
        D = caja.altura_libre_m + e
        cota_borde = caja.caja.cota_borde
        V = A * D
        V_agua = A * max(0.0, D - _seco_bajo(cota_borde, cota_nf))
        p = paso(
            "F11.EXCAVACION", codigo=f"{CODIGO_CIMIENTOS}.c",
            que="Metrado de la excavacion de la caja de entrada",
            formula="V = (a + 2e + 2s)(l + 2e + 2s)·(borde - fondo + e)",
            formula_cita_id="EG2013.501.09",
            sustitucion=(
                _m("a / l / e", f"{a:.3f} / {l:.3f} / {e:.3f}", "m",
                   "caja declarada (`caja_entrada_del_punto`)"),
                _m("borde - fondo", caja.altura_libre_m, "m",
                   "altura libre de la caja (Fase 9)"),
                _m("s", s, "m", s_origen),
                _m("borde", cota_borde, "msnm", "de donde se excava"),
                m_nf),
            resultado=_m("V", V, "m3", f"de ellos {V_agua:.3f} m3 bajo el "
                         "nivel freatico"),
            veredicto=_sin_veredicto("metrado: no se contrasta"),
            citas_textuales=("EG2013.501.09", "EG2013.501.04#CARAS",
                             "EG2013.501.04#ENCOFRADO",
                             "EG2013.501.01#CLASES"),
            nota_del_proyecto=(
                "Desde el borde de la caja, al nivel del terreno o de la "
                "cuneta que recibe, hasta el fondo de su losa, con caras "
                "verticales. En su posicion original: sin esponjamiento."))
        renglones.extend(_renglones_por_agua(
            punto=punto, en_roca=en_roca, elemento="caja de entrada",
            V=V, V_agua=V_agua, paso_=p))
    return tuple(renglones)


# --- VE-6 (dictamen Fable) --- EL REPARTO SECO / BAJO AGUA ES UNA LECTURA, NO
# LA PARTIDA DE OBRA. Lo lleva todo renglon bajo agua (501.B, 501.D); sin
# margen ni correccion numerica: la cantidad es la de la lectura.
AVISO_PARTIDA_BAJO_AGUA = (
    "excavacion bajo agua: el reparto entre seco y bajo agua sale de "
    "NF_profundidad_m, la lectura de campo del punto, y no del freatico mas "
    "alto previsto; la partida definitiva la fija el Supervisor en obra, "
    "por las lineas «aprobadas por el Supervisor» (EG-2013 501.09) y donde "
    "«la presencia permanente de agua dificulte los trabajos de excavacion» "
    "(501.01, pag. impresa 886)")


def _renglones_por_agua(*, punto, en_roca: bool, elemento: str, V: float,
                        V_agua: float, paso_, desglose=()
                        ) -> Tuple[RenglonDeMetrado, ...]:
    """
    Parte un volumen de excavacion en sus dos partidas (501.01). El renglon
    bajo agua lleva `AVISO_PARTIDA_BAJO_AGUA`.
    """
    salida = []
    for bajo_agua, volumen in ((False, V - V_agua), (True, V_agua)):
        if not volumen > TOL_UMBRAL_NORMATIVO:
            continue
        codigo, texto = PARTIDA_EXCAVACION_EG2013[(en_roca, bajo_agua)]
        salida.append(RenglonDeMetrado(
            rubro=RUBRO_EXCAVACION,
            elemento=f"{elemento}, {_BAJO_AGUA if bajo_agua else _EN_SECO}",
            partida=codigo, descripcion=texto, unidad=UNIDAD_M3,
            cantidad=volumen, paso=paso_, desglose=desglose,
            avisos=(AVISO_PARTIDA_BAJO_AGUA,) if bajo_agua else ()))
    return tuple(salida)


def clase_de_concreto(fc_mpa: Optional[float], tipo: Optional[str]
                      ) -> Optional[str]:
    """
    La clase de la Tabla 503-07 del EG-2013 (cita EG2013.503.04#T503_07):
    la G para el cabezal de gravedad en ciclopeo; para el armado, la clase
    de concreto REFORZADO de menor resistencia que alcanza el f'c con que se
    armo. None si ninguna lo alcanza o si no hay f'c.
    """
    if tipo == TIPO_GRAVEDAD:
        return CLASE_CONCRETO_CICLOPEO_EG2013
    if fc_mpa is None:
        return None
    candidatas = sorted(
        (CLASES_CONCRETO_EG2013_MPA[c], c)
        for c in CLASES_CONCRETO_REFORZADO_EG2013
        if CLASES_CONCRETO_EG2013_MPA[c] >= fc_mpa - TOL_UMBRAL_NORMATIVO)
    return candidatas[0][1] if candidatas else None


class PartidaDeConcreto(NamedTuple):
    """--- segunda auditoria Fable (M-08) --- La partida del concreto de un
    elemento: la clase de la Tabla 503-07 (503.A), la partida especial con
    su f'c si el f'c supera la Clase C, o «Clase sin determinar» si no hay
    f'c; `aviso` dice cual de los dos motivos (vacio con clase)."""
    partida: str
    descripcion: str
    etiqueta: str
    rotulo: str
    aviso: str

    @property
    def rotulo_con_tabla(self) -> str:
        """--- aud3 m-13 --- El rotulo con su procedencia: la Tabla 503-07
        da las clases del EG-2013; una partida especial no es de la tabla."""
        return (f"{self.rotulo} (Tabla 503-07)"
                if self.etiqueta == PARTIDA_DEL_EG2013 else
                f"{self.rotulo} (su f'c no esta en la Tabla 503-07)")


def partida_del_concreto(fc_mpa: Optional[float], tipo: Optional[str],
                         elemento: str, sin_fc: str) -> PartidaDeConcreto:
    """
    --- segunda auditoria Fable (M-08) --- La partida del concreto de
    `elemento` con el f'c con que se armo (`clase_de_concreto`):

      con clase          503.A «Concreto Estructural (Clase X)»
      f'c > Clase C      partida especial «Concreto estructural de f'c = ..
                         MPa (partida especial)»: el reforzado de la Tabla
                         503-07 llega a 28 MPa (las A y B son de pre y
                         postensado)
      sin f'c            503.A «Clase sin determinar», con `sin_fc` (por que
                         no hay f'c) en el aviso

    Los dos motivos van en avisos distintos: antes uno solo decia «el armado
    no se evaluo o su f'c supera la Clase C».
    """
    codigo, plantilla = PARTIDA_CONCRETO_EG2013
    clase = clase_de_concreto(fc_mpa, tipo)
    if clase is not None:
        return PartidaDeConcreto(codigo, plantilla.format(clase=clase),
                                 PARTIDA_DEL_EG2013, f"Clase {clase}", "")
    if fc_mpa is None:
        return PartidaDeConcreto(
            codigo, plantilla.format(clase="sin determinar"),
            PARTIDA_DEL_EG2013, "Clase sin determinar",
            f"{elemento}: la clase de concreto no se determina porque "
            f"{sin_fc}; el volumen vale igual")
    tope = max(CLASES_CONCRETO_EG2013_MPA[c]
               for c in CLASES_CONCRETO_REFORZADO_EG2013)
    return PartidaDeConcreto(
        "", PARTIDA_CONCRETO_ESPECIAL_FC.format(fc=fc_mpa), PARTIDA_ESPECIAL,
        f"f'c = {fc_mpa:g} MPa, partida especial",
        f"{elemento}: el f'c del armado ({fc_mpa:g} MPa) supera la Clase C "
        f"({tope:g} MPa), la mayor de concreto reforzado de la Tabla 503-07 "
        "(las A y B son de concreto pre y postensado): va como partida "
        "especial con su f'c")


def volumen_cabezal(g, area_vano: float) -> Tuple[Tuple[str, float], ...]:
    """
    Las partes del concreto de UN cabezal, m3 (503.12):

        pantalla   (e_corona + e_base)/2 · H · L_c
        zapata     B · e_z · L_c
        aleros     e_al · h_media · L_i + B_al · e_z,al · L_i, cada uno
        vano       - A_ext · e_base (el conducto atraviesa el muro)

    --- VE-7 (ficha VE7-01, abierto (c)) --- El fuste del alero de un
    cabezal de GRAVEDAD es el trapecio de su franja (`M9.entorno_de_la_
    seccion_del_alero`): corona e_al y base e_al + k·h, k = (e_base -
    e_corona)/H del cabezal; con h lineal de h1 (arranque) a h2 (punta),

        V_fuste = L_i·[e_al·(h1 + h2)/2 + (k/2)·(h1² + h1·h2 + h2²)/3]

    que con k = 0 (voladizo) es e_al·h_media·L_i.
    """
    partes = [
        ("pantalla", (g.espesor_corona + g.espesor_base_muro) / 2 * g.H
         * g.longitud),
        ("zapata", g.B * g.espesor_zapata * g.longitud)]
    for nombre, L_i, _alfa in _aleros(g):
        a = g.aleros
        partes.append((f"fuste del {nombre}", _volumen_fuste_alero(g, L_i)))
        partes.append((f"zapata del {nombre}",
                       a.ancho_zapata * a.espesor_zapata * L_i))
    partes.append(("vano del conducto (se descuenta)",
                   -area_vano * g.espesor_base_muro))
    return tuple(partes)


def renglones_concreto_cabezales(*, cabezal, seccion, celdas: int,
                                 espesor: float
                                 ) -> Tuple[RenglonDeMetrado, ...]:
    """El concreto estructural de los dos cabezales (503.12, 503.A)."""
    area_vano = area_exterior_del_conducto(seccion, espesor, celdas)
    armados = {a.extremo: a for a in cabezal.armado}
    renglones = []
    for extremo, g in _extremos(cabezal):
        partes = volumen_cabezal(g, area_vano)
        V = sum(v for _p, v in partes)
        armado = armados.get(g.extremo)
        pc = partida_del_concreto(
            armado.fc_mpa if armado else None, g.tipo,
            f"cabezal de {extremo}", "el armado del cabezal no se evaluo")
        avisos = (pc.aviso,) if pc.aviso else ()
        p = paso(
            "F11.CONCRETO", codigo=f"{CODIGO_CONCRETO}.{extremo[0]}",
            que=f"Metrado del concreto del cabezal de {extremo}",
            formula="V = (e_c + e_b)/2·H·L_c + B·e_z·L_c + Σ aleros - "
                    "A_ext·e_b",
            formula_cita_id="EG2013.503.12",
            sustitucion=(
                _m("H / L_c", f"{g.H:.3f} / {g.longitud:.3f}", "m",
                   "geometria final del cabezal (Fase 9)"),
                _m("e_c / e_b / e_z", f"{g.espesor_corona:.3f} / "
                   f"{g.espesor_base_muro:.3f} / {g.espesor_zapata:.3f}",
                   "m", "geometria final del cabezal (Fase 9)"),
                _m("B", g.B, "m", "ancho final de la zapata (Fase 9)"),
                _m("A_ext", area_vano, "m2", "area exterior del conducto "
                   "(vano)"),
                _m("f'c", armado.fc_mpa if armado else "sin armado", "MPa",
                   "con el que se armo el cabezal (Fase 9)")) + tuple(
                _m(parte, v, "m3", "parte del cabezal") for parte, v in partes),
            resultado=_m("V", V, "m3", pc.rotulo_con_tabla),
            veredicto=_sin_veredicto("metrado: no se contrasta"),
            citas_textuales=("EG2013.503.12", "EG2013.503.13#DESPERDICIOS",
                             "EG2013.503.04#T503_07"),
            nota_del_proyecto=(
                "La clase es la de concreto reforzado de menor resistencia "
                "que alcanza el f'c del armado; el cabezal de gravedad es "
                "Clase G (ciclopeo); con un f'c mayor que la Clase C, "
                "partida especial con su f'c. " + NOTA_SIN_DESPERDICIO))
        renglones.append(RenglonDeMetrado(
            rubro=RUBRO_CONCRETO, elemento=f"cabezal de {extremo}",
            partida=pc.partida, descripcion=pc.descripcion,
            etiqueta_partida=pc.etiqueta,
            unidad=UNIDAD_M3, cantidad=V, paso=p, desglose=partes,
            avisos=avisos))
    return tuple(renglones)


def _geometria_de_la_fila(fila, g) -> Tuple[float, float, int, str]:
    """
    (largo de cada barra, ancho en que se reparten, caras, regla) de una
    fila de la tabla de armado: la direccion la dice su posicion
    (vertical o transversal frente a horizontal o longitudinal) y el
    elemento las dimensiones.
    """
    pos = fila.posicion.lower()
    caras = 2 if "cada cara" in pos else 1
    a_lo_largo = "horizontal" in pos or "longitudinal" in pos
    if fila.elemento == ELEMENTO_PANTALLA:
        if a_lo_largo:
            return g.longitud, g.H, caras, "largo L_c, repartidas en H"
        return g.H, g.longitud, caras, "largo H, repartidas en L_c"
    if fila.elemento == ELEMENTO_ZAPATA:
        if a_lo_largo:
            return g.longitud, g.B, caras, "largo L_c, repartidas en B"
        return g.B, g.longitud, caras, "largo B, repartidas en L_c"
    if fila.elemento == ELEMENTO_ALEROS and g.aleros is not None:
        L_al = g.aleros.longitud_corto + g.aleros.longitud_largo
        h = _altura_media_alero(g)
        if a_lo_largo:
            return L_al, h, caras, ("largo de los dos aleros, repartidas en "
                                    "su altura media")
        # --- VE-6 (ficha VE6M9-03) --- el alero se arma por tramos: la
        # seccion del arranque arma de 0 a L/2 y la de la mitad de L/2 a L;
        # cada fila se reparte en la mitad de la longitud de los aleros.
        por_tramos = (pos.startswith(f"{SECCION_ALERO_MITAD}:")
                      or (pos.startswith(f"{SECCION_ALERO}:")
                          and g.aleros.altura_inicial
                          > g.aleros.altura_final + TOL_UMBRAL_NORMATIVO))
        if por_tramos:
            return h, L_al / 2, caras, ("altura media de los aleros, "
                                        "repartidas en la mitad de su "
                                        "longitud (su tramo)")
        return h, L_al, caras, ("altura media de los aleros, repartidas en "
                                "su longitud")
    if fila.elemento == ELEMENTO_ZAPATA_ALEROS and g.aleros is not None:
        # --- VE-7 (ficha VE7-01) --- la zapata de los aleros, como la del
        # cabezal: las transversales recorren su ancho y se reparten a lo
        # largo de los dos aleros; las de reparto, al reves.
        L_al = g.aleros.longitud_corto + g.aleros.longitud_largo
        B_al = g.aleros.ancho_zapata
        if a_lo_largo:
            return L_al, B_al, caras, ("largo de los dos aleros, repartidas "
                                       "en el ancho de su zapata")
        return B_al, L_al, caras, ("largo el ancho de la zapata de los "
                                   "aleros, repartidas en su longitud")
    raise DatoInvalidoError(
        "armado del cabezal", valor=(fila.elemento, fila.posicion),
        motivo="la fila no corresponde a ningun elemento del cabezal que el "
               "metrado sepa medir")


def renglones_acero_cabezales(*, cabezal) -> Tuple[RenglonDeMetrado, ...]:
    """
    El acero de refuerzo de los cabezales armados (504.10, 504.A):

        P = (1 + i) · Σ caras · (ancho / s) · largo · w

    con la barra y el espaciamiento que el armado PROPONE para cada cara
    (`ArmadoDelCabezal.tabla`), el peso w de la Tabla 504-01 y el incremento
    i de 'incremento_acero_por_despiece' [A] por anclajes y empalmes. Un
    cabezal de gravedad no lleva acero.
    """
    armados = [(e, g, next((a for a in cabezal.armado
                            if a.extremo == g.extremo), None))
               for e, g in _extremos(cabezal)]
    a_metrar = [(e, g, a) for e, g, a in armados if g.tipo != TIPO_GRAVEDAD]
    if not a_metrar:
        return ()
    faltan = [e for e, _g, a in a_metrar if a is None]
    if faltan:
        raise MetodoNoEvaluableError(
            "acero de refuerzo", id_punto=cabezal.id_punto,
            procedimiento="el armado del cabezal (Fase 9), que su propio "
                          "bloqueo detiene",
            motivo="el armado del cabezal de " + " y ".join(faltan)
                   + " no se evaluo", rotulo=MOTIVO_METODO_NO_EVALUABLE_METRADO)
    i = ca.valor(CRITERIO_INCREMENTO_ACERO)
    codigo, texto = PARTIDA_ACERO_EG2013
    renglones = []
    for extremo, g, armado in a_metrar:
        por_barra: Dict[str, float] = OrderedDict()
        filas_sust = []
        for fila in armado.tabla:
            if fila.barra is None:
                raise DatoFaltanteError(
                    "barra del armado", id_punto=cabezal.id_punto,
                    detalle=f"el armado del cabezal de {extremo} no propone "
                            f"barra para «{fila.posicion}»: sin barra no hay "
                            "peso que medir (504.10)")
            b = fila.barra
            if b.designacion not in PESO_BARRA_KG_M_EG2013:
                raise DatoInvalidoError(
                    "barra del armado", valor=b.designacion,
                    id_punto=cabezal.id_punto,
                    motivo="la Tabla 504-01 del EG-2013 no tiene esa barra")
            largo, ancho, caras, regla = _geometria_de_la_fila(fila, g)
            w = PESO_BARRA_KG_M_EG2013[b.designacion]
            peso = caras * (ancho / b.espaciamiento) * largo * w
            clave = f"Ø {b.designacion}\""
            por_barra[clave] = por_barra.get(clave, 0.0) + peso
            filas_sust.append(_m(
                fila.posicion, peso, "kg",
                f"{b.texto}, {regla}: {caras}·({ancho:.3f}/"
                f"{b.espaciamiento:.3f})·{largo:.3f}·{w:.2f} kg/m"))
        neto = sum(por_barra.values())
        P = (1 + i) * neto
        p = paso(
            "F11.ACERO", codigo=f"{CODIGO_ACERO}.{extremo[0]}",
            que=f"Metrado del acero de refuerzo del cabezal de {extremo}",
            formula="P = (1 + i)·Σ caras·(ancho/s)·largo·w",
            formula_cita_id="EG2013.504.10",
            sustitucion=tuple(filas_sust) + (
                _m("Σ", neto, "kg", "peso de las barras dentro de los "
                   "elementos"),
                _m("i", i, "", f"'{CRITERIO_INCREMENTO_ACERO}' [A]: "
                   "anclajes, ganchos y empalmes del despiece")),
            resultado=_m("P", P, "kg", f"partida {codigo}"),
            veredicto=_sin_veredicto("metrado: no se contrasta"),
            citas_textuales=("EG2013.504.10", CITA_PESO_BARRA_EG2013),
            nota_del_proyecto=(
                "Las barras transversales de la zapata recorren su ancho B y "
                "las de los aleros su altura media o su longitud. " +
                NOTA_SIN_DESPERDICIO))
        renglones.append(RenglonDeMetrado(
            rubro=RUBRO_ACERO, elemento=f"cabezal de {extremo}",
            partida=codigo,
            descripcion=f"{texto} (fy = {armado.fy_mpa:.0f} MPa)"
            if armado.fy_mpa else texto,
            unidad=UNIDAD_KG, cantidad=P, paso=p,
            desglose=tuple((k, (1 + i) * v) for k, v in por_barra.items())))
    return tuple(renglones)


# --- paso 4 --- la etapa del servicio para el concreto y el acero de la caja.
ETAPA_METRADO_CAJA = ("metrado del concreto y del acero de la caja de "
                      "entrada (EG-2013 503 y 504)")


def caras_de_la_caja(caja) -> dict:
    """
    El area de cada cara armada de la caja de entrada, m2, por clave de
    seccion y cara (`M9.disenar_caja_entrada`): la pared por fuera llega al
    fondo de la losa; por dentro, del borde a la losa; la losa, su planta
    exterior abajo y la interior arriba.
    """
    a, l, e = (caja.caja.ancho_interior_m, caja.caja.largo_interior_m,
               caja.espesor_m)
    H = caja.altura_libre_m
    return {
        "caja_entrada.pared.exterior": 2 * (a + l + 4 * e) * (H + e),  # literal-ok: cuatro paredes, perimetro exterior
        "caja_entrada.pared.interior": 2 * (a + l) * H,  # literal-ok: cuatro paredes, perimetro interior
        "caja_entrada.losa_fondo.exterior": (a + 2 * e) * (l + 2 * e),
        "caja_entrada.losa_fondo.interior": a * l,
    }


def volumen_caja_entrada(caja, area_vano: float
                         ) -> Tuple[Tuple[str, float], ...]:
    """
    Las partes del concreto de la caja de entrada, m3 (503.12):

        losa de fondo   (a + 2e)(l + 2e)·e
        paredes         [(a + 2e)(l + 2e) - a·l]·(borde - fondo)
        vano            - N·A_int·e (la abertura del conducto en la pared)

    El vano es el AREA INTERIOR del conducto, el paso del agua por la pared,
    y no la exterior que descuenta el cabezal: el barril de longitud
    declarada llega a la cara de la caja y no la atraviesa, y un marco puede
    ser mas ancho por fuera que la caja (sus paredes topan contra la de la
    caja). Se acota a la cara de la pared: no se descuenta mas concreto del
    que hay. Con las cartelas del portico (cierre C6) el area interior es la
    de la seccion con cartelas, B·H - 2c^2 por celda: las cuatro esquinas
    son concreto del marco y no abren la pared (`renglones_caja_entrada` la
    toma de `SeccionRectangular.area_llena`).
    """
    a, l, e = (caja.caja.ancho_interior_m, caja.caja.largo_interior_m,
               caja.espesor_m)
    planta = (a + 2 * e) * (l + 2 * e)
    area_vano = min(area_vano, (a + 2 * e) * caja.altura_libre_m)
    return (("losa de fondo", planta * e),
            ("paredes", (planta - a * l) * caja.altura_libre_m),
            ("vano del conducto (se descuenta)", -area_vano * e))


def renglones_caja_entrada(*, cabezal, seccion, celdas: int
                           ) -> Tuple[RenglonDeMetrado, ...]:
    """
    --- paso 4 --- El concreto (503.12) y el acero (504.10) de la caja de
    entrada, que reemplaza al cabezal de entrada en el metrado. El acero:

        P = (1 + i) · Σ caras · 2 · (A_cara / s) · w

    con la barra y el espaciamiento que el armado de la Fase 9 propone para
    cada seccion y cara, en las dos direcciones de cada cara (la horizontal
    de la pared y la segunda direccion de la losa llevan la misma barra que
    la principal: lado conservador, porque esa cubre el minimo de
    retraccion y temperatura), el peso w de la Tabla 504-01 y el incremento
    i de 'incremento_acero_por_despiece' [A].
    """
    caja = getattr(cabezal, "caja_entrada", None)
    if caja is None:
        return ()
    area_vano = celdas * seccion.area_llena
    partes = volumen_caja_entrada(caja, area_vano)
    V = sum(v for _p, v in partes)
    pc = partida_del_concreto(caja.fc_mpa, None, "caja de entrada",
                              "la caja no se armo")
    avisos = (pc.aviso,) if pc.aviso else ()
    p_c = paso(
        "F11.CONCRETO", codigo=f"{CODIGO_CONCRETO}.c",
        que="Metrado del concreto de la caja de entrada",
        formula="V = (a + 2e)(l + 2e)·e + [(a + 2e)(l + 2e) - a·l]·H - N·A_int·e",
        formula_cita_id="EG2013.503.12",
        sustitucion=(
            _m("a / l / e / H", f"{caja.caja.ancho_interior_m:.3f} / "
               f"{caja.caja.largo_interior_m:.3f} / {caja.espesor_m:.3f} / "
               f"{caja.altura_libre_m:.3f}", "m", "caja declarada y su "
               "altura libre (Fase 9)"),
            _m("N·A_int", area_vano, "m2", "area interior del conducto: la "
               "abertura en la pared de la caja (vano)"
               + (", descontadas las cartelas del portico"
                  if getattr(seccion, "cartela", 0.0) > 0 else "")),
            _m("f'c", caja.fc_mpa, "MPa", "con el que se armo la caja (Fase "
               "9)")) + tuple(_m(parte, v, "m3", "parte de la caja")
                             for parte, v in partes),
        resultado=_m("V", V, "m3", pc.rotulo_con_tabla),
        veredicto=_sin_veredicto("metrado: no se contrasta"),
        citas_textuales=("EG2013.503.12", "EG2013.503.13#DESPERDICIOS",
                         "EG2013.503.04#T503_07"),
        nota_del_proyecto=("La clase es la de concreto reforzado de menor "
                           "resistencia que alcanza el f'c del armado; con "
                           "un f'c mayor que la Clase C, partida especial "
                           "con su f'c. " + NOTA_SIN_DESPERDICIO))
    renglones = [RenglonDeMetrado(
        rubro=RUBRO_CONCRETO, elemento="caja de entrada", partida=pc.partida,
        descripcion=pc.descripcion, etiqueta_partida=pc.etiqueta,
        unidad=UNIDAD_M3, cantidad=V, paso=p_c, desglose=partes,
        avisos=avisos)]
    i = ca.valor(CRITERIO_INCREMENTO_ACERO)
    codigo_a, texto = PARTIDA_ACERO_EG2013
    caras = caras_de_la_caja(caja)
    por_barra: Dict[str, float] = OrderedDict()
    filas_sust = []
    for a in caja.armados:
        b = a.barra
        if b is None:
            raise DatoFaltanteError(
                "barra del armado", id_punto=cabezal.id_punto,
                detalle=f"el armado de la caja de entrada no propone barra "
                        f"para «{a.clave}»: sin barra no hay peso que medir "
                        "(504.10)")
        if b.designacion not in PESO_BARRA_KG_M_EG2013:
            raise DatoInvalidoError(
                "barra del armado", valor=b.designacion,
                id_punto=cabezal.id_punto,
                motivo="la Tabla 504-01 del EG-2013 no tiene esa barra")
        A_cara = caras[a.clave]
        w = PESO_BARRA_KG_M_EG2013[b.designacion]
        peso = 2 * (A_cara / b.espaciamiento) * w  # literal-ok: las dos direcciones de la cara
        clave = f"Ø {b.designacion}\""
        por_barra[clave] = por_barra.get(clave, 0.0) + peso
        filas_sust.append(_m(a.clave, peso, "kg",
                             f"{b.texto}: 2·({A_cara:.3f}/"
                             f"{b.espaciamiento:.3f})·{w:.2f} kg/m"))
    neto = sum(por_barra.values())
    P = (1 + i) * neto
    p_a = paso(
        "F11.ACERO", codigo=f"{CODIGO_ACERO}.c",
        que="Metrado del acero de refuerzo de la caja de entrada",
        formula="P = (1 + i)·Σ 2·(A_cara/s)·w",
        formula_cita_id="EG2013.504.10",
        sustitucion=tuple(filas_sust) + (
            _m("Σ", neto, "kg", "peso de las barras de las cuatro caras"),
            _m("i", i, "", f"'{CRITERIO_INCREMENTO_ACERO}' [A]: anclajes, "
               "ganchos y empalmes del despiece")),
        resultado=_m("P", P, "kg", f"partida {codigo_a}"),
        veredicto=_sin_veredicto("metrado: no se contrasta"),
        citas_textuales=("EG2013.504.10", CITA_PESO_BARRA_EG2013),
        nota_del_proyecto=(
            "Cada cara lleva la barra de su armado en las dos direcciones: "
            "la horizontal de la pared y la segunda direccion de la losa "
            "repiten la principal, que cubre el minimo de retraccion y "
            "temperatura (lado conservador). " + NOTA_SIN_DESPERDICIO))
    renglones.append(RenglonDeMetrado(
        rubro=RUBRO_ACERO, elemento="caja de entrada", partida=codigo_a,
        descripcion=(f"{texto} (fy = {caja.fy_mpa:.0f} MPa)"
                     if caja.fy_mpa else texto),
        unidad=UNIDAD_KG, cantidad=P, paso=p_a,
        desglose=tuple((k, (1 + i) * v) for k, v in por_barra.items())))
    return tuple(renglones)


# --- VE-7 lote B, B6 --- la etapa del servicio para el acero del portico.
ETAPA_ACERO_PORTICO = "metrado del acero del portico del marco (EG-2013 504)"


def renglones_acero_portico(*, portico, cabezal, S: float
                            ) -> Tuple[RenglonDeMetrado, ...]:
    """
    --- VE-7 lote B, B6 (VE5-MET-01; decision del consultor Fable, triaje
    VE-7, 2026-11-20) --- El acero de refuerzo del portico del marco (504.10,
    504.A), con los armados de `DisenoPortico` por la longitud de metrado:

        P = (1 + i) · Σ miembro, cara · (L_eje / s) · largo · w

    L_eje es la longitud del barril a lo largo del eje y siguiendo la
    pendiente (la del conducto, `renglones_conducto`); s y w, la barra que
    el armado PROPONE para la cara y su peso de la Tabla 504-01; i,
    'incremento_acero_por_despiece' [A] (anclajes, ganchos y empalmes), que
    es la puerta: sin el, `CriterioPendienteError` como en el cabezal.

    LECTURA DEL PROYECTO, en la nota del paso: cada cara de cada miembro
    (losa de una celda, pared o tabique) lleva en todo su largo entre ejes
    la barra de la seccion de ese miembro con MAS acero por metro (las
    caras traccionadas con su armado, las demas con el minimo de 5.10.6,
    `DisenoPortico.minimos`): la envolvente del miembro, del lado seguro. El
    acero LONGITUDINAL del marco tambien se metra (`DisenoPortico.
    longitudinales`): el minimo de 5.10.6 por miembro y cara y, con menos de
    2.0 ft, el refuerzo de distribucion de 9.7.3.2 que lo reemplaza en la
    cara interior de la losa superior (la misma barra, medida una vez; aud2
    M-02).
    """
    from src.modulos import M8_estructural as M8     # perezoso, como M9
    # --- dictamen Fable (defecto 4c) --- un armado que no cierra no se metra.
    if not portico.cumple:
        raise MetodoNoEvaluableError(
            "acero del portico del marco", id_punto=cabezal.id_punto,
            procedimiento="el armado del portico cerrado: declarar el canto "
                          "que lo cierra (ficha VE7B-11)",
            motivo="armado no cerrado: el portico incumple sus "
                   "verificaciones y sus barras no son las del plano",
            rotulo=MOTIVO_METODO_NO_EVALUABLE_METRADO)
    i = ca.valor(CRITERIO_INCREMENTO_ACERO)
    L = cabezal.longitud_metrado
    if L is None:
        raise DatoFaltanteError(
            "longitud_metrado", id_punto=cabezal.id_punto,
            detalle="la Fase 9 no cerro la longitud entre cabezales: sin ella "
                    "no hay barril en el que contar las barras del portico")
    L_eje = L * math.sqrt(1 + S ** 2)
    g = portico.geometria
    largos = M8.largos_de_los_miembros(g)
    espesores = M8.espesores_de_los_miembros(g)
    miembro_de = M8.miembros_de_las_secciones(g)
    # --- dictamen Fable (defecto 4b) --- la barra transversal mide el largo
    # entre ejes + el canto - 2 recubrimientos (de cara exterior a cara
    # exterior del miembro); el recubrimiento, el MENOR de los armados del
    # miembro (barra mas larga: lado seguro del metrado), o el menor del
    # portico si el miembro no tiene cara armada.
    rec_por_miembro: Dict[str, float] = {}
    for a in portico.armados:
        m_a = miembro_de[a.clave.rsplit(".", 1)[0]]
        r = a.recubrimiento_mm / MILIMETROS_POR_METRO
        rec_por_miembro[m_a] = min(r, rec_por_miembro.get(m_a, r))
    if not rec_por_miembro:
        raise MetodoNoEvaluableError(
            "acero del portico del marco", id_punto=cabezal.id_punto,
            procedimiento="una cara armada del portico",
            motivo="ninguna cara armada da el recubrimiento con que se mide "
                   "el largo de las barras",
            rotulo=MOTIVO_METODO_NO_EVALUABLE_METRADO)
    rec_min = min(rec_por_miembro.values())
    caras = [(a.clave, a.barra) for a in portico.armados] + [
        (f.posicion.split(":", 1)[0], f.barra) for f in portico.minimos]
    por_cara: Dict[Tuple[str, str], object] = OrderedDict()
    for clave, barra in caras:
        sec, cara = clave.rsplit(".", 1)
        if barra is None:
            raise DatoFaltanteError(
                "barra del armado", id_punto=cabezal.id_punto,
                detalle=f"el armado del portico no propone barra para "
                        f"«{clave}»: sin barra no hay peso que medir (504.10)")
        if barra.designacion not in PESO_BARRA_KG_M_EG2013:
            raise DatoInvalidoError(
                "barra del armado", valor=barra.designacion,
                id_punto=cabezal.id_punto,
                motivo="la Tabla 504-01 del EG-2013 no tiene esa barra")
        llave = (miembro_de[sec], cara)
        actual = por_cara.get(llave)
        if actual is None or barra.As_provisto > actual.As_provisto:
            por_cara[llave] = barra
    por_barra: Dict[str, float] = OrderedDict()
    filas_sust = []
    for (miembro, cara), b in por_cara.items():
        w = PESO_BARRA_KG_M_EG2013[b.designacion]
        rec = rec_por_miembro.get(miembro, rec_min)
        largo = largos[miembro] + espesores[miembro] - 2 * rec
        peso = (L_eje / b.espaciamiento) * largo * w
        clave = f"Ø {b.designacion}\""
        por_barra[clave] = por_barra.get(clave, 0.0) + peso
        filas_sust.append(_m(
            f"{miembro}.{cara}", peso, "kg",
            f"{b.texto}: ({L_eje:.3f}/{b.espaciamiento:.3f})·({largos[miembro]:.3f}"
            f" + {espesores[miembro]:.3f} - 2·{rec:.3f})·{w:.2f} kg/m"))
    # --- dictamen Fable (ii-b.2) --- el longitudinal minimo de 5.10.6: las
    # barras corren a lo largo del barril, (largo / s) por cara.
    for f in portico.longitudinales:
        miembro, cara = f.posicion.split(":", 1)[0].rsplit(".", 1)
        b = f.barra
        if b is None:
            raise DatoFaltanteError(
                "barra del armado", id_punto=cabezal.id_punto,
                detalle=f"el acero longitudinal del portico no propone barra "
                        f"para «{f.posicion}» (504.10)")
        w = PESO_BARRA_KG_M_EG2013[b.designacion]
        peso = (largos[miembro] / b.espaciamiento) * L_eje * w
        clave = f"Ø {b.designacion}\""
        por_barra[clave] = por_barra.get(clave, 0.0) + peso
        filas_sust.append(_m(
            f"{miembro}.{cara} (longitudinal)", peso, "kg",
            f"{b.texto}: ({largos[miembro]:.3f}/{b.espaciamiento:.3f})·"
            f"{L_eje:.3f}·{w:.2f} kg/m"))
    neto = sum(por_barra.values())
    P = (1 + i) * neto
    codigo, texto = PARTIDA_ACERO_EG2013
    p = paso(
        "F11.ACERO", codigo=f"{CODIGO_ACERO}.marco",
        que="Metrado del acero de refuerzo del portico del marco",
        formula=("P = (1 + i)·[Σ (L_eje/s)·(largo + t - 2 r)·w + "
                 "Σ (largo/s)·L_eje·w]"),
        formula_cita_id="EG2013.504.10",
        sustitucion=(_m("L_eje", L_eje, "m", "longitud del barril a lo largo "
                        "del eje y siguiendo la pendiente (11.1)"),)
        + tuple(filas_sust) + (
            _m("Σ", neto, "kg", "peso de las barras de las caras"),
            _m("i", i, "", f"'{CRITERIO_INCREMENTO_ACERO}' [A]: anclajes, "
               "ganchos y empalmes del despiece")),
        resultado=_m("P", P, "kg", f"partida {codigo}"),
        veredicto=_sin_veredicto("metrado: no se contrasta"),
        citas_textuales=("EG2013.504.10", CITA_PESO_BARRA_EG2013),
        nota_del_proyecto=(
            "Lectura del proyecto: cada cara de cada miembro lleva, de cara "
            "exterior a cara exterior (largo entre ejes + canto - 2 "
            "recubrimientos), la barra de su seccion con mas acero por metro "
            "(envolvente del miembro); las caras sin traccion, el minimo de "
            "5.10.6; y el longitudinal corre a lo largo del barril: el "
            "minimo de 5.10.6 o, en la cara interior de la losa superior con "
            "menos de 2.0 ft, el refuerzo de distribucion de 9.7.3.2 que lo "
            "reemplaza (la misma barra, medida una vez). "
            + NOTA_SIN_DESPERDICIO))
    # --- segunda auditoria Fable (m-15) --- con el fy, como el acero de los
    # cabezales, la caja y las losas: una sola fila 504.A en los totales.
    fy = getattr(portico, "fy_mpa", None)
    return (RenglonDeMetrado(
        rubro=RUBRO_ACERO, elemento="portico del marco", partida=codigo,
        descripcion=f"{texto} (fy = {fy:.0f} MPa)" if fy else texto,
        unidad=UNIDAD_KG, cantidad=P, paso=p,
        desglose=tuple((k, (1 + i) * v) for k, v in por_barra.items())),)


# --- cierre C3, corregido por la segunda auditoria Fable (M-07) --- El
# cierre C3 tomo el terreno como cara inferior de la losa y sumo los dos
# solidos sin cruce; con el terreno a la cota de la solera eso dejaba la losa
# 0.30 m sobre la boca. La losa pone ahora su cara superior en la solera
# (`LosaDeEntrega.cota_cara_superior`) y el dentellon sigue midiendose desde
# el TERRENO hasta su base (convencion H3 de T-7a, la cota «0.80 min.» de la
# Lamina Nº 04, que no cambia): los dos solidos se cruzan en el espesor de la
# losa y el dentellon aporta solo lo que queda bajo ella (`cortes_de_la_losa`).
NOTA_LOSA_Y_DENTELLON_SIN_CRUCE = (
    "La cara superior de la losa queda en la solera del extremo (segunda "
    "auditoria Fable, M-07: el agua pasa de la boca a la losa sin escalon). "
    "El dentellon se sigue midiendo desde el terreno junto a el hasta su "
    "base (convencion H3 de la Fase 9, la cota «0.80 min.» de la Lamina Nº "
    "04): su concreto propio es el que queda bajo la cara inferior de la "
    "losa, y el espesor de la losa que el cruza no se cuenta dos veces. Con "
    "el terreno en la solera, V_dent = b_d·(h_d - e)·ancho. El cajeo de la "
    "losa en el terreno va a la excavacion (501).")


def concreto_de_la_losa(id_punto: Optional[str] = None
                        ) -> Tuple[PartidaDeConcreto, float, str]:
    """
    --- auditoria Fable 09/12 (M-4) --- El concreto de la losa de entrega y su
    dentellon: (la partida, su f'c en MPa, lo que el contraste con la
    exposicion dice). 'clase_concreto_losa_entrega' [A] es una clase de la
    Tabla 503-07 o un f'c en MPa.

    EL CONTRASTE: la losa esta en el mismo suelo y la misma agua que el
    cabezal, cuyo f'c la fila A7 ya juzga contra E.060. Con el analisis
    quimico del EMS declarado ('exposicion_quimica_ems'), un f'c por debajo
    del minimo de la Tabla 4.4 (sulfatos, que atacan a cualquier concreto) es
    `DatoInvalidoError`: hasta aqui la losa se metraba en Clase C (28 MPa)
    con una exposicion severa, que pide 31. Las filas de la Tabla 4.2 que el
    expediente declara (la de cloruros protege el refuerzo, y la losa no
    lleva acero calculado) no detienen: si piden mas, el renglon lo avisa.
    Sin el analisis no hay contraste y el renglon tambien lo dice.
    """
    declarado = ca.valor(CRITERIO_CLASE_LOSA)
    if isinstance(declarado, str):
        codigo, plantilla = PARTIDA_CONCRETO_EG2013
        fc = CLASES_CONCRETO_EG2013_MPA[declarado]
        pc = PartidaDeConcreto(codigo, plantilla.format(clase=declarado),
                               PARTIDA_DEL_EG2013, f"Clase {declarado}", "")
    else:
        fc = float(declarado)
        if not (math.isfinite(fc) and fc > 0):
            raise DatoInvalidoError(
                CRITERIO_CLASE_LOSA, valor=declarado, id_punto=id_punto,
                motivo="el f'c de la losa de entrega es un numero positivo, "
                       "en MPa")
        pc = partida_del_concreto(fc, None, "losa de entrega", "")
    try:
        requisitos = requisitos_durabilidad_concreto()
    except CriterioPendienteError:
        return pc, fc, ("el f'c no se contrasto con el minimo por durabilidad "
                        "de E.060 (Tablas 4.2 y 4.4): falta el analisis "
                        "quimico del EMS ('exposicion_quimica_ems')")
    minimo = next(fila["fc_min_MPa"] for fila in SULFATOS
                  if fila["exposicion"] == requisitos.clase_sulfatos)
    if minimo is not None and not fc >= minimo - TOL_UMBRAL_NORMATIVO:
        raise DatoInvalidoError(
            CRITERIO_CLASE_LOSA, valor=declarado, id_punto=id_punto,
            motivo=f"f'c = {fc:g} MPa, menor que el minimo de {minimo:g} MPa "
                   f"que E.060 (Tabla 4.4) exige por la exposicion a "
                   f"sulfatos «{requisitos.clase_sulfatos}»: la losa de "
                   "entrega y su dentellon estan en el mismo suelo y la "
                   "misma agua que el cabezal. Declarar el f'c (en MPa) o "
                   "una clase que lo alcance")
    if requisitos.fc_min_MPa is not None and \
            fc < requisitos.fc_min_MPa - TOL_UMBRAL_NORMATIVO:
        return pc, fc, (
            f"f'c = {fc:g} MPa cumple el minimo por sulfatos, pero "
            f"{requisitos.gobierna_fc} pide {requisitos.fc_min_MPa:g} MPa "
            "al concreto con refuerzo del cabezal: si la losa lleva acero, "
            "usar ese f'c")
    return pc, fc, ""


def renglones_losa_entrega(*, cabezal) -> Tuple[RenglonDeMetrado, ...]:
    """
    El concreto de la losa de entrega y su dentellon (503.12), con el
    concreto que declare 'clase_concreto_losa_entrega' [A]
    (`concreto_de_la_losa`):

        V = e_losa · A_losa + b_d · h_bajo · ancho(L_losa)

    A_losa es el area entre los aleros hasta la longitud de la losa
    (`area_losa`). --- segunda auditoria Fable (M-07) --- h_bajo es el alto
    del dentellon bajo la cara inferior de la losa, que esta en la solera
    (`cortes_de_la_losa`): h_d - e con el terreno a la cota de la solera.
    Hasta aqui se sumaba b_d·h_d·ancho, con el terreno como cara inferior
    de la losa: la losa quedaba sobre la boca y el dentellon contaba el
    espesor de la losa dos veces cuando se cruzan.
    """
    losas = [(e, g) for e, g in _extremos(cabezal) if g.losa is not None]
    if not losas:
        return ()
    pc, fc, sin_contraste = concreto_de_la_losa()
    renglones = []
    for extremo, g in losas:
        lo = g.losa
        avisos = tuple(f"losa de entrega del cabezal de {extremo}: {a}"
                       for a in (sin_contraste,) if a)
        A = area_losa(g)
        ancho_borde = ancho_losa(g, lo.longitud)
        V_losa = lo.espesor * A
        d_c, h_bajo, _h_exc = cortes_de_la_losa(lo)
        V_dent = lo.ancho_dentellon * h_bajo * ancho_borde
        sobre = (lo.cota_cara_superior - lo.espesor) - lo.cota_terreno
        p = paso(
            "F11.CONCRETO", codigo=f"{CODIGO_LOSA}.{extremo[0]}",
            que=f"Metrado del concreto de la losa de entrega y el dentellon "
                f"del cabezal de {extremo}",
            formula=("V = e_losa·A_losa + b_d·h_bajo·ancho(L_losa); "
                     "h_bajo = (solera - e_losa) - base del dentellon"),
            formula_cita_id="EG2013.503.12",
            sustitucion=(
                _m("L_losa / e_losa", f"{lo.longitud:.3f} / "
                   f"{lo.espesor:.3f}", "m", "losa de entrega (Fase 9)"),
                _m("A_losa", A, "m2", "entre los aleros hasta L_losa"),
                _m("ancho(L_losa)", ancho_borde, "m", "ancho en el borde "
                   "libre, donde corre el dentellon"),
                _m("b_d / h_d", f"{lo.ancho_dentellon:.3f} / "
                   f"{lo.profundidad_dentellon:.3f}", "m", "dentellon "
                   "(Fase 9), h_d desde el terreno"),
                _m("solera / terreno / base", f"{lo.cota_cara_superior:.3f} "
                   f"/ {lo.cota_terreno:.3f} / {lo.cota_base_dentellon:.3f}",
                   "msnm", "cara superior de la losa (la solera del "
                   "extremo), terreno del pie y base del dentellon"),
                _m("h_bajo", h_bajo, "m", "dentellon bajo la cara inferior "
                   "de la losa"),
                _m("f'c", fc, "MPa", f"'{CRITERIO_CLASE_LOSA}' [A]: "
                   f"{pc.rotulo}")),
            resultado=_m("V", V_losa + V_dent, "m3", pc.rotulo),
            veredicto=_sin_veredicto("metrado: no se contrasta"),
            citas_textuales=("EG2013.503.12", "EG2013.503.04#T503_07",
                             "E060.T4.4", "E060.T4.2"),
            nota_del_proyecto=(
                "La losa ocupa el espacio entre los aleros; cada alero se "
                "abre L·sen(alfa) desde el extremo del cabezal. "
                + NOTA_LOSA_Y_DENTELLON_SIN_CRUCE + " "
                + (f"La cara inferior de la losa queda {sobre:.3f} m sobre "
                   "el terreno del pie: el relleno bajo ella no se metra "
                   "aqui. " if sobre > TOL_UMBRAL_NORMATIVO else
                   f"La losa entra {d_c:.3f} m en el terreno (cajeo, 501). ")
                + NOTA_SIN_DESPERDICIO))
        renglones.append(RenglonDeMetrado(
            rubro=RUBRO_LOSA, elemento=f"losa de entrega y dentellon del "
            f"cabezal de {extremo}", partida=pc.partida,
            descripcion=pc.descripcion, etiqueta_partida=pc.etiqueta,
            unidad=UNIDAD_M3, cantidad=V_losa + V_dent, paso=p,
            desglose=(("losa", V_losa), ("dentellon", V_dent)),
            avisos=avisos))
    return tuple(renglones)


def _perimetro_del_canal(canal) -> Optional[float]:
    """
    --- aud3 M-1 y M-3 --- El perimetro mojado del canal de salida con su
    tirante normal, m: lo que se reviste con enrocado por metro de canal
    («the channel can be lined with the same size rock», HEC-14 pag. 10-8).
    None sin canal.
    """
    if canal is None:
        return None
    c = canal.canal
    return c.ancho_fondo_m + 2 * canal.y_n * math.sqrt(1 + c.talud_HV ** 2)


def _planta_del_enrocado(*, proteccion, seccion, celdas: int, canal):
    """
    La planta del enrocado de salida segun la pieza de HEC-14 que rige (ver
    `renglones_proteccion_salida`): (A, sustitucion, formula, citas, la poza
    si rige o None).
    """
    if celdas > 1:
        raise MetodoNoEvaluableError(
            "area del enrocado de salida", procedimiento="la planta del "
            "enrocado de varios barriles en los planos del expediente",
            motivo="el apron de HEC-14 (Figura 10.4) es el de un conducto",
            rotulo=MOTIVO_METODO_NO_EVALUABLE_METRADO)
    L = proteccion.longitud
    if L is None or proteccion.espesor is None:
        raise DatoFaltanteError(
            "proteccion de salida", detalle="la Fase 6 no fijo la longitud o "
            "el espesor del enrocado")
    poza = getattr(proteccion, "poza", None)
    perimetro = _perimetro_del_canal(canal)
    if poza is not None and getattr(proteccion, "rige_la_envolvente", False):
        return (*_planta_de_la_poza(poza, L, perimetro), poza)
    return (*_planta_del_apron(
        seccion, L, getattr(proteccion, "longitud_sin_extension", None),
        perimetro), None)


def renglones_proteccion_salida(*, proteccion, seccion, celdas: int,
                                canal=None
                                ) -> Tuple[RenglonDeMetrado, ...]:
    """
    El enrocado de salida y el geotextil bajo el. La planta depende de la
    pieza de HEC-14 que rige en la Fase 6:

    * El APRON (Sec. 10.2, cita HEC14.10.2#ANCHO): el ancho de la boca y
      abocinado 1:3 por lado hasta la longitud que rige,

        A = (W_0 + W_L)/2 · L,   W_0 = max(3D, B),   W_L = W_0 + (2/3)L

      D es la altura del conducto («D is the culvert rise», como en M6) y B
      su ancho (el del marco; en un tubo, D). --- enrocado-hec14 --- El 3D
      del apron de la Figura 10.4 es el de un tubo: un marco mas ancho que
      tres alturas no descarga en un apron mas angosto que su boca.

    * --- enrocado-hec14 (2026-12-08) --- LA POZA DE ENROCADO (Sec. 10.1),
      cuando rige (envolvente con la poza): su planta, de Wo en la boca a
      WB en su salida a lo largo de LB (abocinado 3:1 de la Figura 10.2), y
      la cola que sigue con el ancho WB hasta la longitud que rige (la
      Figura 10.3 con el receptor alto, o la adoptada):

        A = (Wo + WB)/2 · LB + WB · (L - LB)

      Es la planta del PISO: los taludes laterales 2:1 de la poza (Figura
      10.2) y el engrosamiento a 3·D50 en el talud de la salida del
      conducto (num. 10.1.4) dependen del terreno en la salida y se miden
      en los planos del expediente.

    --- aud3 (2026-12-09) --- CON EL CANAL DE SALIDA (`canal`, su
    `ResultadoCanal`) el enrocado se ajusta a el: el apron no se abre mas que
    el perimetro mojado del canal (HEC-14 num. 10.2: el ancho «should conform
    to the dimensions of the downstream channel»), y la cola pasada la poza
    lo reviste. La cola que agrega el paso 6.6v pasada la longitud propia del
    apron sigue recta, sin abrirse mas.

        V_enrocado = A · e        A_geotextil = A   (511.13, traslapes dentro)

    Su excavacion la mide `renglones_excavacion_enrocado` (aud3 m-2).
    """
    A, sust, formula_area, citas, poza = _planta_del_enrocado(
        proteccion=proteccion, seccion=seccion, celdas=celdas, canal=canal)
    e = proteccion.espesor
    V = A * e
    p_enr = paso(
        "F11.ENROCADO", codigo=CODIGO_ENROCADO,
        que="Metrado del enrocado de salida",
        formula="V = A·e;  " + formula_area,
        formula_cita_id=citas[0],
        sustitucion=sust + (_m("e", e, "m", "espesor de la proteccion que "
                               "rige (Fase 6)"),),
        resultado=_m("V", V, "m3", "partida especial del proyecto"),
        veredicto=_sin_veredicto("metrado: no se contrasta"),
        citas_textuales=citas + ("EG2013.603.10",),
        nota_del_proyecto=SIN_PARTIDA_ENROCADO_SALIDA_EG2013
        + (NOTA_PLANTA_DE_LA_POZA if poza is not None else ""))
    renglones = [RenglonDeMetrado(
        rubro=RUBRO_ENROCADO, elemento="enrocado de salida", partida="",
        descripcion=("Enrocado de proteccion de salida (partida especial"
                     + (f", d50 = {proteccion.d50:.3f} m"
                        if proteccion.d50 is not None else "") + ")"),
        unidad=UNIDAD_M3, cantidad=V, paso=p_enr,
        etiqueta_partida=PARTIDA_ESPECIAL,
        desglose=(("area en planta (m2)", A), ("espesor (m)", e)))]
    if proteccion.filtro is not None:
        codigo, texto = PARTIDA_GEOTEXTIL_EG2013
        p_geo = paso(
            "F11.ENROCADO", codigo=CODIGO_GEOTEXTIL,
            que="Metrado del geotextil de filtro bajo el enrocado de salida",
            formula=formula_area,
            formula_cita_id="EG2013.511.13",
            sustitucion=sust,
            resultado=_m("A", A, "m2", f"partida {codigo}, traslapes "
                         "incluidos en la medida"),
            veredicto=_sin_veredicto("metrado: no se contrasta"),
            citas_textuales=("EG2013.511.13",) + citas,
            nota_del_proyecto=(
                "El geotextil cubre la planta del enrocado; los traslapes y "
                "costuras estan en la medida y en el precio (511.13, "
                "511.14). Su clase la fija el requisito de la Fase 6 (Tabla "
                "511-06)."))
        renglones.append(RenglonDeMetrado(
            rubro=RUBRO_GEOTEXTIL, elemento="geotextil bajo el enrocado",
            partida=codigo,
            descripcion=f"{texto} ({proteccion.filtro.clase_geotextil})",
            unidad=UNIDAD_M2, cantidad=A, paso=p_geo))
    return tuple(renglones)


def renglones_excavacion_enrocado(*, punto, proteccion, seccion, celdas: int,
                                  cota_solera: float, canal=None
                                  ) -> Tuple[RenglonDeMetrado, ...]:
    """
    --- aud3 m-2 (2026-12-09) --- La excavacion (501.09) que aloja el
    enrocado de salida bajo la solera: el espesor en toda la planta y, con la
    poza de HEC-14, la profundidad hs en el piso del pozo (de la boca a Ls):

        V = A·e + A_pozo·hs

    Va bajo agua lo que queda bajo la cota del freatico (`cota_del_freatico`),
    contada desde `cota_solera`, la de salida. Lo que haya que cortar sobre
    la solera es del canal de salida (208).
    """
    A, sust, formula_area, _citas, poza = _planta_del_enrocado(
        proteccion=proteccion, seccion=seccion, celdas=celdas, canal=canal)
    e = proteccion.espesor
    cota_nf = cota_del_freatico(punto)
    seco = _seco_bajo(cota_solera, cota_nf)
    hs, A_pozo = 0.0, 0.0
    if poza is not None:
        hs = poza.hs
        W_pozo = poza.Wo + (poza.ancho_final - poza.Wo) \
            * poza.longitud_poza / poza.longitud_total
        A_pozo = (poza.Wo + W_pozo) / 2 * poza.longitud_poza
    V = A * e + A_pozo * hs
    V_agua = ((A - A_pozo) * max(0.0, e - seco)
              + A_pozo * max(0.0, hs + e - seco))
    p = paso(
        "F11.EXCAVACION", codigo=CODIGO_EXCAVACION_ENROCADO,
        que="Metrado de la excavacion del enrocado de salida",
        formula="V = A·e + A_pozo·hs;  " + formula_area,
        formula_cita_id="EG2013.501.09",
        sustitucion=sust + (
            _m("e", e, "m", "espesor del enrocado (Fase 6)"),
            _m("A_pozo", A_pozo, "m2", "piso del pozo de la poza de HEC-14, "
               "de la boca a Ls (cero sin poza)"),
            _m("hs", hs, "m", "profundidad de la poza bajo la solera, paso "
               "6.5p (cero sin poza)"),
            _m("solera", cota_solera, "msnm", "salida de la obra (7.B), "
               "desde donde se excava"),
            _m("freatico", cota_nf, "msnm", "cota_terreno - "
               "NF_profundidad_m del punto")),
        resultado=_m("V", V, "m3", f"de ellos {V_agua:.3f} m3 bajo el nivel "
                     "freatico"),
        veredicto=_sin_veredicto("metrado: no se contrasta"),
        citas_textuales=("EG2013.501.09", "EG2013.501.01#CLASES"),
        nota_del_proyecto=(
            "Bajo la solera de salida: lo que haya que cortar sobre ella es "
            "del canal de salida (208). La planta se mide desde la boca, como "
            "el enrocado, sin descontar la losa de entrega; el pozo, con "
            "paredes verticales. En su posicion original: sin "
            "esponjamiento."))
    return _renglones_por_agua(
        punto=punto, en_roca=_clasificacion_del_material(punto),
        elemento="enrocado de salida", V=V, V_agua=V_agua, paso_=p)


def renglones_enrase_enrocado(*, punto, proteccion, seccion, celdas: int,
                              cota_solera: float, Q: float, canal=None
                              ) -> Tuple[RenglonDeMetrado, ...]:
    """
    --- aud3 (cierre) --- El corte (501) que deja el final del enrocado de
    salida al ras del terreno (`ProteccionSalida.enrase`): su cara superior
    sube de la solera a la cota declarada y se corta lo que el terreno tenga
    encima, en el ancho medio de su planta,

        cara(s) = solera + (cota_fin - solera)·s/L
        V = (A/L)·∫ max(terreno - cara, 0) ds

    La caja de la piedra la mide `renglones_excavacion_enrocado`. El paso
    dice ademas el menor tirante que ese borde deja en la boca: el agua sale
    por el con su tirante critico.
    """
    enrase = proteccion.enrase
    if enrase is None:
        return ()
    A, sust, formula_area, _citas, _poza = _planta_del_enrocado(
        proteccion=proteccion, seccion=seccion, celdas=celdas, canal=canal)
    L = proteccion.longitud
    perfil = enrase.perfil_terreno
    s_fin = perfil[-1][0]
    if s_fin < L - TOL_UMBRAL_NORMATIVO:
        raise DatoInvalidoError(
            "perfil del enrase del enrocado", valor=s_fin,
            id_punto=punto.id,
            motivo=f"llega a {s_fin:.2f} m y el enrocado mide {L:.2f} m")
    z_fin = enrase.cota_fin_msnm

    def terreno(s: float) -> float:
        for (s0, t0), (s1, t1) in zip(perfil, perfil[1:]):
            if s <= s1:
                return t0 + (t1 - t0) * (s - s0) / (s1 - s0)
        return perfil[-1][1]

    estaciones = [s for s, _t in perfil if s < L - TOL_UMBRAL_NORMATIVO] + [L]
    sobre = [(s, terreno(s) - (cota_solera + (z_fin - cota_solera) * s / L))
             for s in estaciones]
    V = A / L * integral_por_tramos(sobre, lambda d: max(d, 0.0),
                                    cortes=(0.0,))
    ancho = A / L
    y_borde = z_fin - cota_solera + math.cbrt((Q / ancho) ** 2 / G)
    codigo, texto = PARTIDA_EXCAVACION_EG2013[
        (_clasificacion_del_material(punto), False)]
    p = paso(
        "F11.EXCAVACION", codigo=CODIGO_ENRASE_ENROCADO,
        que="Metrado del corte que enrasa el final del enrocado con el "
            "terreno",
        formula="V = (A/L)·∫ max(terreno - cara, 0) ds;  cara = solera + "
                "(cota_fin - solera)·s/L;  " + formula_area,
        formula_cita_id="EG2013.501.09",
        sustitucion=sust + (
            _m("A", A, "m2", "planta del enrocado"),
            _m("L", L, "m", "longitud del enrocado (Fase 6)"),
            _m("solera", cota_solera, "msnm", "salida de la obra (7.B)"),
            _m("cota_fin", z_fin, "msnm", "cara superior del enrocado en su "
               f"final, declarada ({enrase.fuente})"),
            _m("y_borde", y_borde, "m", "tirante en la boca con el receptor "
               "bajo: (cota_fin - solera) + (q²/g)^(1/3), con q = Q·L/A")),
        resultado=_m("V", V, "m3", f"partida {codigo}"),
        veredicto=_sin_veredicto("metrado: no se contrasta"),
        citas_textuales=("EG2013.501.09", "EG2013.501.01#CLASES"),
        nota_del_proyecto=(
            "El enrocado no termina en un hoyo: su cara sube hasta el "
            "terreno y el agua sale sobre el en lamina. En su posicion "
            "original: sin esponjamiento."))
    return (RenglonDeMetrado(
        rubro=RUBRO_EXCAVACION,
        elemento="enrase del enrocado de salida con el terreno",
        partida=codigo, descripcion=texto, unidad=UNIDAD_M3, cantidad=V,
        paso=p, desglose=(("cota de enrase (msnm)", z_fin),)),)


# --- enrocado-hec14 (2026-12-08) --- Lo que la planta de la poza NO mide.
NOTA_PLANTA_DE_LA_POZA = (
    " La planta es la del PISO de la poza de enrocado de HEC-14 (de Wo a WB "
    "a lo largo de LB, Figura 10.2) y de la cola que sigue con el ancho WB: "
    "los taludes laterales 2:1 de la poza y el engrosamiento a 3·D50 en el "
    "talud de la salida del conducto (num. 10.1.4) dependen del terreno en "
    "la salida y se miden en los planos del expediente.")


def _ancho_de_la_boca(seccion) -> float:
    """El ancho libre del conducto en la boca: B del marco, D del tubo."""
    return seccion.B if isinstance(seccion, SeccionRectangular) else seccion.D


def _planta_del_apron(seccion, L: float,
                      L_abocinado: Optional[float] = None,
                      ancho_canal: Optional[float] = None):
    """
    --- enrocado-hec14 --- La planta del apron de HEC-14 Sec. 10.2: W_0 =
    max(3D, B) en la boca y abocinado 1:3 por lado. Devuelve (A,
    sustitucion, formula del area, citas).

    --- aud3 M-1 --- El abocinado llega hasta `L_abocinado` (la longitud
    propia del apron, sin la extension por la Figura 10.3) y no pasa del
    perimetro mojado del canal de salida (`ancho_canal`), que nunca lo deja
    mas angosto que W_0; de ahi en adelante sigue con ese ancho.
    """
    D = seccion.altura
    B = _ancho_de_la_boca(seccion)
    W0 = max(HEC14_APRON_ANCHO_EN_LA_BOCA_EN_D * D, B)
    x_1 = L if L_abocinado is None else min(L, L_abocinado)
    if ancho_canal is not None:
        x_1 = min(x_1, max(0.0, ancho_canal - W0)
                  / HEC14_APRON_ABOCINADO_POR_LONGITUD)
    recto = L > x_1 + TOL_UMBRAL_NORMATIVO
    if not recto:
        x_1 = L
    W1 = W0 + HEC14_APRON_ABOCINADO_POR_LONGITUD * x_1
    A = (W0 + W1) / 2 * x_1 + W1 * (L - x_1)
    sust = (_m("D", D, "m", "altura del conducto adoptado"),
            _m("B", B, "m", "ancho del conducto en la boca (el del marco; "
               "en un tubo, D)"),
            _m("L", L, "m", "longitud de la proteccion que rige (Fase 6)"),
            _m("W_0 / W_L", f"{W0:.3f} / {W1:.3f}", "m", "ancho en la boca "
               "(el mayor de 3D y B) y al final del apron (HEC-14, "
               "abocinado 1:3)"))
    if not recto:
        return (A, sust, "A = (W_0 + W_L)/2·L;  W_0 = max(3D, B);  "
                "W_L = W_0 + (2/3)L", ("HEC14.10.2#ANCHO",))
    sust += (_m("x_1", x_1, "m", "hasta donde se abre: la longitud propia "
                "del apron, sin la extension del paso 6.6v"
                + ("" if ancho_canal is None else
                   ", o donde llega al perimetro mojado del canal de salida "
                   f"({ancho_canal:.3f} m)")),)
    return (A, sust, "A = (W_0 + W_L)/2·x_1 + W_L·(L - x_1);  "
            "W_0 = max(3D, B);  W_L = W_0 + (2/3)x_1", ("HEC14.10.2#ANCHO",))


def _planta_de_la_poza(poza, L: float, ancho_canal: Optional[float] = None):
    """
    --- enrocado-hec14 (2026-12-08) --- La planta de la poza de enrocado de
    HEC-14 Sec. 10.1, cuando rige: de Wo a WB a lo largo de LB (Figura 10.2)
    y la cola hasta L, la longitud que rige (la Figura 10.3 con el receptor
    alto). Si L no llegara a LB --- la envolvente no lo deja ---, se mide la
    poza hasta L con su abocinado, y la formula lo dice (aud3 m-13). La cola
    lleva el ancho WB o, con el canal de salida, su perimetro mojado si es
    mayor (aud3 M-3). Devuelve (A, sustitucion, formula del area, citas).
    """
    Wo, WB, LB = poza.Wo, poza.ancho_final, poza.longitud_total
    tramo = min(L, LB)
    W_tramo = Wo + (WB - Wo) * tramo / LB
    cola = max(0.0, L - LB)
    W_cola = WB if ancho_canal is None else max(WB, ancho_canal)
    A = (Wo + W_tramo) / 2 * tramo + W_cola * cola
    sust = (_m("Wo", Wo, "m", "ancho del conducto en la boca, paso 6.6p"),
            _m("WB", WB, "m", "ancho de la poza en su salida, paso 6.6p "
               + ("(el del canal de salida)"
                  if getattr(poza, "ajustada_al_canal", False)
                  else "(abocinado 3:1)")),
            _m("LB", LB, "m", "longitud de la poza, paso 6.6p"),
            _m("L", L, "m", "longitud de la proteccion que rige (Fase 6, "
               "paso 6.6c)"))
    if L < LB - TOL_UMBRAL_NORMATIVO:
        sust += (_m("W(L)", W_tramo, "m", "ancho de la poza a la distancia "
                    "L, antes de su salida"),)
        formula = "A = (Wo + W(L))/2·L;  W(L) = Wo + (WB - Wo)·L/LB"
    else:
        sust += (_m("L - LB", cola, "m",
                    "cola pasada la poza, con el ancho WB (la Figura 10.3 "
                    "con el receptor alto, paso 6.6q)"
                    if ancho_canal is None else
                    f"cola pasada la poza, revistiendo el canal de salida "
                    f"({W_cola:.3f} m de perimetro; pasos 6.6q y 6.6r)"),)
        formula = ("A = (Wo + WB)/2·LB + WB·(L - LB)" if ancho_canal is None
                   else "A = (Wo + WB)/2·LB + W_cola·(L - LB)")
    return (A, sust, formula,
            ("HEC14.10.1.2#ABOCINADO", "HEC14.10.1#LONGITUDES",
             "HEC14.10.1#MAS_ALLA_DE_LA_POZA"))


# ===========================================================================
# Totales del expediente
# ===========================================================================

# ===========================================================================
# --- cierre C2 --- Lo que hasta aqui salia «no medido»: el relleno para
# estructuras (502.A), la cama del marco, el material de reemplazo bajo el
# conducto (estudio de suelos) y el revestimiento del talud de la entrada.
# ===========================================================================

CODIGO_RELLENO = "11.9"
CODIGO_CAMA = "11.10"
CODIGO_REEMPLAZO = "11.11"
CODIGO_REVESTIMIENTO = "11.12"
CODIGO_REEMPLAZO_CABEZAL = "11.14"          # --- cierre de E4/E5 ---
CODIGO_GEOMALLA = "11.15"


def _integral_lineal_a_trozos(f, extremos, longitud: float) -> float:
    """
    ∫_0^L f(x) dx, EXACTA, de una funcion lineal a trozos armada con min,
    max y recortes de funciones LINEALES cuyos valores en x = 0 y x = L da
    `extremos` ((v0, v1), ...). Sus quiebres solo caen donde dos de ellas se
    cruzan: se corta alli y cada tramo se integra con el trapecio, que en un
    tramo lineal es exacto.
    """
    if not longitud > 0:
        return 0.0
    cortes = {0.0, longitud}
    for i, (a0, a1) in enumerate(extremos):
        for b0, b1 in extremos[i + 1:]:
            d0, d1 = a0 - b0, a1 - b1
            if d0 * d1 < 0:
                cortes.add(longitud * d0 / (d0 - d1))
    xs = sorted(cortes)
    return sum((f(x0) + f(x1)) / 2 * (x1 - x0)
               for x0, x1 in zip(xs, xs[1:]))


def area_del_conducto_bajo(seccion, espesor: float, celdas: int,
                           altura: float) -> float:
    """
    El area de la seccion EXTERIOR del conducto (todas sus celdas o tubos)
    que queda por debajo de un plano horizontal a `altura` sobre su fondo
    exterior: el rectangulo del marco o los segmentos circulares de los
    tubos, R²·acos((R - h)/R) - (R - h)·sqrt(2Rh - h²).
    """
    if isinstance(seccion, SeccionRectangular):
        canto = seccion.canto_exterior(espesor)
        return (seccion.ancho_exterior_de_celdas(espesor, celdas)
                * min(max(altura, 0.0), canto))
    R = seccion.ancho_exterior(espesor) / 2
    h = min(max(altura, 0.0), 2 * R)
    segmento = (R * R * math.acos((R - h) / R)
                - (R - h) * math.sqrt(max(0.0, 2 * R * h - h * h)))
    return celdas * segmento


class _Zanja(NamedTuple):
    """La zanja del conducto (ver `zanja_del_conducto`)."""

    W: float                  # m - ancho de la zanja
    regla_ancho: str
    cama: float               # m - solado o cama bajo el fondo exterior
    cita_ancho: str
    cita_cama: str
    citas_de_tubos: Tuple[str, ...]
    x_a: float                # m - borde del talon de entrada
    L_zanja: float            # m - entre los bordes de los talones
    terreno_a: float          # msnm - en x_a
    terreno_b: float          # msnm - en x_b
    fondo_a: float            # msnm - fondo EXTERIOR del conducto en x_a
    fondo_b: float            # msnm - en x_b
    ancho_exterior: float     # m - de todas las celdas o tubos (y sus separaciones)
    canto_exterior: float     # m - del fondo exterior a la clave exterior
    area_exterior: float      # m2 - la seccion exterior del conducto


def zanja_del_conducto(*, material, seccion, celdas: int, espesor: float,
                       cabezal, cota_solera_entrada: float,
                       cota_solera_salida: float) -> _Zanja:
    """
    La geometria de la zanja del conducto que comparten la excavacion, la
    cama, el reemplazo y el relleno (paso 11.2): su ancho W (Bc + 0.60 m del
    506.06, 1.5·D del 507.05, 2·D del 508.04, con los tubos en paralelo; el
    marco, su ancho exterior mas el sobreancho de 501.04 o, si es mayor, el
    de su cama), la cama bajo el fondo exterior, y las cotas del terreno y
    del fondo exterior en los bordes de los dos talones, entre los que corre.
    """
    s = ca.valor_si_declarado(CRITERIO_SOBREANCHO)
    s = 0.0 if s is None else s
    ent, sal = cabezal.entrada, cabezal.salida
    L_met = cabezal.longitud_metrado
    # La misma guarda que la excavacion y el conducto: sin la longitud entre
    # cabezales (Fase 9 sin cerrar) la zanja no tiene bordes, y el relleno, la
    # cama y el reemplazo que la comparten se detienen con su motivo en vez
    # de romper la corrida entera (lo destapo el anexo de sensibilidad).
    if L_met is None:
        raise DatoFaltanteError(
            "longitud_metrado", id_punto=cabezal.id_punto,
            detalle="sin la longitud entre cabezales no se ubican los "
                    "talones entre los que corre la zanja (" +
                    (cabezal.motivo_sin_longitud or "sin motivo") + ")")
    tipo = material.tipo.value
    citas_de_tubos: Tuple[str, ...] = ()
    if material.forma is FormaSeccion.RECTANGULAR:
        cama_marco = cama_del_marco()
        Bc = _ancho_exterior(seccion, espesor, celdas)
        lado = max(2 * s, cama_marco["sobreancho_m"])
        W = Bc + lado
        regla_ancho = (f"Bc + max(2s, sobreancho de la cama) = {Bc:.3f} + "
                       f"max(2·{s:.3f}, {cama_marco['sobreancho_m']:.2f}) "
                       "(501.04, el marco como estructura; la zanja no es "
                       "mas angosta que su cama, 506.07 por analogia)")
        cama, cita_ancho = cama_marco["espesor_m"], "EG2013.501.04#CARAS"
        cita_cama = CITA_CAMA_MARCO
        ancho_ext = Bc
    else:
        regla, valor, cita_ancho = ANCHO_ZANJA_EG2013[tipo]
        Bc = seccion.ancho_exterior(espesor)
        if regla == REGLA_ZANJA_EXTERIOR_MAS:
            W = Bc + valor
            regla_ancho = f"Bc + {valor:.2f} = {Bc:.3f} + {valor:.2f}"
        else:
            W = valor * seccion.D
            regla_ancho = f"{valor:g}·D = {valor:g}·{seccion.D:.3f}"
        ancho_ext = Bc
        if celdas > 1:
            # --- generalizar-opciones-obra --- LA ZANJA DE n TUBOS EN
            # PARALELO: la de un tubo mas (n - 1) tubos y sus separaciones,
            # W_n = W_1 + (n - 1)·(Bc + s). En el concreto es la regla de
            # 506.06 leida con todos los tubos («el diametro exterior de los
            # tubos mas 60 cm»: n·Bc + (n - 1)·s + 0.60); en el TMC y el
            # HDPE, el ancho de un tubo de 507.05 / 508.04 ensanchado por
            # los demas. s es la separacion de 506.08 y del Manual
            # (`M2.separacion_entre_tubos`).
            s_tubos, procedencia_s = separacion_entre_tubos(material,
                                                            seccion.D)
            W = W + (celdas - 1) * (Bc + s_tubos)
            ancho_ext = Bc + (celdas - 1) * (Bc + s_tubos)
            regla_ancho = (f"{regla_ancho} + ({celdas} - 1)·(Bc + s) = "
                           f"{W:.3f}, con {celdas} tubos en paralelo y "
                           f"{procedencia_s}")
            citas_de_tubos = (CITA_SEPARACION_TUBOS_EG2013,)
        cama, cita_cama = ESPESOR_MIN_CAMA_EG2013_M[tipo]
    fondo_e = cota_solera_entrada - espesor
    fondo_s = cota_solera_salida - espesor
    pie_e, pie_s = _pie(ent), _pie(sal)
    x_a = ent.espesor_base_muro + (ent.ancho_talon or 0.0)
    x_b = L_met - sal.espesor_base_muro - (sal.ancho_talon or 0.0)

    def _en(x: float, a: float, b: float) -> float:
        return a + (b - a) * x / L_met

    canto = (seccion.canto_exterior(espesor)
             if isinstance(seccion, SeccionRectangular)
             else seccion.ancho_exterior(espesor))
    return _Zanja(
        W=W, regla_ancho=regla_ancho, cama=cama, cita_ancho=cita_ancho,
        cita_cama=cita_cama, citas_de_tubos=citas_de_tubos, x_a=x_a,
        L_zanja=x_b - x_a, terreno_a=_en(x_a, pie_e, pie_s),
        terreno_b=_en(x_b, pie_e, pie_s), fondo_a=_en(x_a, fondo_e, fondo_s),
        fondo_b=_en(x_b, fondo_e, fondo_s), ancho_exterior=ancho_ext,
        canto_exterior=canto,
        area_exterior=area_exterior_del_conducto(seccion, espesor, celdas))


def cama_del_marco() -> dict:
    """La cama del marco ('cama_marco' [N→]): espesor y sobreancho, m."""
    return ca.valor(CRITERIO_CAMA_MARCO)


def reemplazo_bajo_el_conducto() -> Tuple[float, float]:
    """
    El material de reemplazo bajo cada alcantarilla que manda el estudio de
    suelos: (espesor, sobreancho a cada lado), m, los dos [S] de corredor.
    """
    return (ds.valor(DATO_ESPESOR_REEMPLAZO),
            ds.valor(DATO_SOBREANCHO_REEMPLAZO))


# ===========================================================================
# --- relleno con la geometria real --- El relleno del conducto seccion por
# seccion: el fondo y la clave con la pendiente, la superficie del terraplen
# (subrasante bajo la plataforma, el talud hacia cada cabezal) y el terreno.
# ===========================================================================

# La parte del renglon 502.A que es la zanja y el relleno del conducto.
PARTE_RELLENO_CONDUCTO = "zanja y relleno del conducto"


class Polilinea(NamedTuple):
    """
    Una cota z(x) lineal a trozos a lo largo del eje del conducto, por sus
    vertices (x estrictamente creciente, m desde la cara exterior del muro
    de entrada). Fuera de ellos sigue con la cota del vertice extremo.
    """

    xs: Tuple[float, ...]
    zs: Tuple[float, ...]

    def en(self, x: float) -> float:
        xs, zs = self.xs, self.zs
        if x <= xs[0]:
            return zs[0]
        if x >= xs[-1]:
            return zs[-1]
        i = bisect.bisect_right(xs, x) - 1
        x0, x1 = xs[i], xs[i + 1]
        return zs[i] + (zs[i + 1] - zs[i]) * (x - x0) / (x1 - x0)


def _recta(x0: float, z0: float, pendiente: float,
           longitud: float) -> Polilinea:
    """La recta z = z0 + pendiente·(x - x0), por sus valores en 0 y L (una
    recta no tiene quiebres: dos vertices la dan entera en [0, L])."""
    return Polilinea(xs=(0.0, longitud),
                     zs=(z0 - pendiente * x0,
                         z0 + pendiente * (longitud - x0)))


def _coronacion(g) -> float:
    """La coronacion del cabezal, msnm: la de la Fase 9 o, si no la trae,
    desplante + zapata + pantalla."""
    return (g.cota_coronacion if g.cota_coronacion is not None
            else g.cota_desplante + g.espesor_zapata + g.H)


def _relleno_retenido(g, punto) -> float:
    """La superficie del relleno que el cabezal retiene contra su trasdos,
    msnm (`GeometriaCabezal.cota_relleno_retenido`: coronacion - bordillo)."""
    if g.cota_relleno_retenido is None:
        raise DatoFaltanteError(
            "cota_relleno_retenido", id_punto=punto.id,
            detalle=f"el cabezal de {g.extremo} no trae la superficie del "
                    "relleno que retiene (coronacion - bordillo): sin ella "
                    "no se sabe donde arranca el talud del terraplen")
    return g.cota_relleno_retenido


class SuperficieDelTerraplen(NamedTuple):
    """La superficie del terraplen de la via sobre el eje del conducto (ver
    `superficie_del_terraplen`)."""

    subrasante: Polilinea
    talud_entrada: Polilinea
    talud_salida: Polilinea
    procedencia_subrasante: str
    procedencia_subrasante_valor: str
    talud: float                  # H:V
    factor_esviaje: float         # 1/cos(esviaje)
    relleno_entrada: float        # msnm - coronacion - bordillo, entrada
    relleno_salida: float         # msnm - en la salida

    def en(self, x: float) -> float:
        """La cota de la superficie en x: la mas baja de las tres lineas."""
        return min(self.subrasante.en(x), self.talud_entrada.en(x),
                   self.talud_salida.en(x))


def superficie_del_terraplen(*, punto, cabezal) -> SuperficieDelTerraplen:
    """
    La superficie del terraplen de la via a lo largo del eje del conducto,
    msnm: la linea sobre la que el relleno para estructuras ya es terraplen.

      subrasante   bajo la plataforma. Con el perfil de la via declarado
                   (`perfil_via_sobre_conducto`, pares (s, rasante) con s
                   desde la boca de entrada), la rasante del perfil menos el
                   paquete del punto (rasante - subrasante del cruce), con s
                   = x; fuera de los puntos del perfil sigue con el extremo.
                   Sin perfil, la subrasante del cruce en todo el largo.
      taludes      desde el relleno que retiene cada cabezal (coronacion
                   menos el bordillo de la regla del cabezal, Fase 9),
                   contra su trasdos, sube el talud del terraplen: 1 m cada
                   talud·k m a lo largo del conducto, con k = 1/cos(esviaje)
                   (la misma convencion que da la longitud entre cabezales,
                   M9 paso 9.0.5).

    La superficie es la mas baja de las tres: bajo la plataforma manda la
    subrasante; hacia los extremos, el talud. Es la seccion transversal del
    cruce superpuesta al conducto, como la lee 7.B (HDS-5 3a ed., num. 2.2.4
    b.), con la linea del relleno que fija EG-2013 502.10.
    """
    L = cabezal.longitud_metrado
    # La guarda de `zanja_del_conducto`: sin la longitud entre cabezales
    # (Fase 9 sin cerrar) los taludes no tienen donde arrancar.
    if L is None:
        raise DatoFaltanteError(
            "longitud_metrado", id_punto=cabezal.id_punto,
            detalle="sin la longitud entre cabezales no se ubican los "
                    "trasdos desde los que sube el talud del terraplen (" +
                    (cabezal.motivo_sin_longitud or "sin motivo") + ")")
    subrasante = punto.exigir("cota_subrasante")
    perfil = punto.opciones.perfil_via
    if perfil is not None and perfil.puntos:
        e_paq = punto.cota_rasante - subrasante
        xs = tuple(s for s, _z in perfil.puntos)
        zs = tuple(z - e_paq for _s, z in perfil.puntos)
        linea = Polilinea(xs=xs, zs=zs)
        procedencia = (
            f"perfil de la via ('perfil_via_sobre_conducto', "
            f"{len(xs)} puntos de s = {xs[0]:.2f} a {xs[-1]:.2f} m desde la "
            f"boca de entrada) menos el paquete del punto ({e_paq:.3f} m); "
            "fuera del perfil, la cota de su extremo")
        valor = f"{min(zs):.3f} a {max(zs):.3f}"
    else:
        linea = Polilinea(xs=(0.0, L), zs=(subrasante, subrasante))
        procedencia = ("columna cota_subrasante del CSV, la del cruce, en "
                       "todo el largo: la obra no declara el perfil de la "
                       "via")
        valor = f"{subrasante:.3f}"
    talud = ca.valor(CRITERIO_TALUD_TERRAPLEN)
    k = factor_esviaje(punto)
    ent, sal = cabezal.entrada, cabezal.salida
    rel_e, rel_s = (_relleno_retenido(g, punto) for g in (ent, sal))
    pendiente = 1.0 / (talud * k)
    return SuperficieDelTerraplen(
        subrasante=linea,
        talud_entrada=_recta(ent.espesor_base_muro, rel_e, pendiente, L),
        talud_salida=_recta(L - sal.espesor_base_muro, rel_s, -pendiente, L),
        procedencia_subrasante=procedencia,
        procedencia_subrasante_valor=valor, talud=talud, factor_esviaje=k,
        relleno_entrada=rel_e, relleno_salida=rel_s)


def secciones_del_relleno(lineas: Sequence[Polilinea], x_a: float,
                          x_b: float, separacion: float
                          ) -> Tuple[float, ...]:
    """
    Las abscisas de las secciones del relleno entre los bordes de los
    talones, m: cada `separacion` desde x_a, los vertices de cada linea y,
    entre dos de esas abscisas (donde todas las lineas son rectas), el cruce
    de cada par de lineas. Con ellas todo min y max de las lineas es lineal
    entre dos secciones consecutivas y el trapecio integra sin error
    (EG-2013 102.03 d.: secciones adicionales en los quiebres).
    """
    base = {x_a, x_b}
    n = int(math.floor((x_b - x_a) / separacion))
    for i in range(1, n + 1):
        x = x_a + i * separacion
        if x < x_b - TOL_UMBRAL_NORMATIVO:
            base.add(x)
    for linea in lineas:
        base.update(x for x in linea.xs if x_a < x < x_b)
    xs = sorted(base)
    cruces = set()
    for x0, x1 in zip(xs, xs[1:]):
        v0 = [linea.en(x0) for linea in lineas]
        v1 = [linea.en(x1) for linea in lineas]
        for i in range(len(lineas)):
            for j in range(i + 1, len(lineas)):
                d0, d1 = v0[i] - v0[j], v1[i] - v1[j]
                if d0 * d1 < 0:
                    cruces.add(x0 + (x1 - x0) * d0 / (d0 - d1))
    todas = sorted(base | cruces)
    unicas = [todas[0]]
    for x in todas[1:]:
        if x - unicas[-1] > TOL_UMBRAL_NORMATIVO:
            unicas.append(x)
    return tuple(unicas)


class RellenoPorSecciones(NamedTuple):
    """El relleno del conducto por secciones (ver
    `relleno_del_conducto_por_secciones`)."""

    xs: Tuple[float, ...]             # m - abscisas de las secciones
    areas: Tuple[float, ...]          # m2 - area de relleno en cada una
    volumen: float                    # m3 - trapecio sobre todas
    volumen_sobre_terreno: float      # m3 - la parte sobre el terreno
    tabla: str                        # las secciones cada Δ, para la memoria


def relleno_del_conducto_por_secciones(*, zanja, superficie, h_s: float,
                                       separacion: float, seccion,
                                       espesor: float, celdas: int
                                       ) -> RellenoPorSecciones:
    """
    El relleno para estructuras de la zanja y del conducto, m3 (EG-2013
    502.10), integrado a lo largo del eje con la regla del trapecio (area
    media entre secciones) sobre las secciones de `secciones_del_relleno`
    (102.03 d., por analogia). En cada seccion x:

        A(x)  = W·(max(terreno, tope) - fondo) - A_ext
        tope  = max(min(clave + h_s, superficie), clave)

    con el fondo exterior y la clave siguiendo la pendiente del conducto, el
    terreno lineal entre los pies de los cabezales y la superficie del
    terraplen de `superficie_del_terraplen`. Debajo del tope, la zanja y el
    relleno sobre el terreno; encima, terraplen de la via. La parte sobre el
    terreno natural,

        A_sobre(x) = W·(max(terreno, tope) - max(terreno, fondo))
                     - (A_ext - area del conducto bajo el terreno),

    es la que el corredor de la via mide dentro de su terraplen. A(x) es
    lineal entre dos secciones (el trapecio es exacto); A_sobre no lo es en
    un tubo, y ahi la separacion gobierna.
    """
    z = zanja
    c, W, A_ext = z.canto_exterior, z.W, z.area_exterior
    x_a, x_b = z.x_a, z.x_a + z.L_zanja
    terreno = Polilinea(xs=(x_a, x_b), zs=(z.terreno_a, z.terreno_b))
    fondo = Polilinea(xs=(x_a, x_b), zs=(z.fondo_a, z.fondo_b))
    clave = Polilinea(xs=fondo.xs, zs=tuple(f + c for f in fondo.zs))
    sobre = Polilinea(xs=fondo.xs, zs=tuple(f + c + h_s for f in fondo.zs))
    lineas = (terreno, fondo, clave, sobre, superficie.subrasante,
              superficie.talud_entrada, superficie.talud_salida)
    xs = secciones_del_relleno(lineas, x_a, x_b, separacion)

    def _tope(x: float) -> float:
        k = clave.en(x)
        return max(min(k + h_s, superficie.en(x)), k)

    def _area(x: float) -> float:
        return W * (max(terreno.en(x), _tope(x)) - fondo.en(x)) - A_ext

    def _area_sobre(x: float) -> float:
        t, f = terreno.en(x), fondo.en(x)
        bajo = area_del_conducto_bajo(seccion, espesor, celdas, t - f)
        return (W * max(0.0, max(t, _tope(x)) - max(t, f))
                - (A_ext - bajo))

    def _trapecio(valores: Sequence[float]) -> float:
        return sum((a0 + a1) / 2 * (x1 - x0) for x0, x1, a0, a1
                   in zip(xs, xs[1:], valores, valores[1:]))

    areas = tuple(_area(x) for x in xs)
    sobre_terreno = _trapecio([_area_sobre(x) for x in xs])
    n = int(math.floor(z.L_zanja / separacion))
    cada = [x_a + i * separacion for i in range(n + 1)
            if x_a + i * separacion < x_b - TOL_UMBRAL_NORMATIVO] + [x_b]
    tabla = "; ".join(f"{x:.2f}: {_tope(x):.3f} / {_area(x):.3f}"
                      for x in cada)
    return RellenoPorSecciones(xs=xs, areas=areas, volumen=_trapecio(areas),
                               volumen_sobre_terreno=sobre_terreno,
                               tabla=tabla)


def relleno_del_conducto_en_prisma(*, zanja, h_s: float,
                                   subrasante: float) -> float:
    """
    La COMPROBACION del relleno del conducto, m3 (EG-2013 502.10): el prisma
    del cierre C2, con la subrasante del cruce en todo el largo y sin el
    talud,

        W·∫(max(terreno, tope) - fondo) dx - A_ext·L_zanja,
        tope = max(min(clave + h_s, subrasante), clave),

    integrado exacto entre los cruces de sus lineas.
    """
    z = zanja
    c, L = z.canto_exterior, z.L_zanja

    def _lineal(a: float, b: float):
        return lambda u: a + (b - a) * u / L if L > 0 else a

    terreno = _lineal(z.terreno_a, z.terreno_b)
    fondo = _lineal(z.fondo_a, z.fondo_b)

    def altura(u: float) -> float:
        clave = fondo(u) + c
        tope = max(min(clave + h_s, subrasante), clave)
        return max(terreno(u), tope) - fondo(u)

    extremos = ((z.terreno_a, z.terreno_b), (z.fondo_a, z.fondo_b),
                (z.fondo_a + c, z.fondo_b + c),
                (z.fondo_a + c + h_s, z.fondo_b + c + h_s),
                (subrasante, subrasante))
    return (z.W * _integral_lineal_a_trozos(altura, extremos, L)
            - z.area_exterior * L)


def renglones_relleno_estructuras(*, punto, material, seccion, celdas: int,
                                  espesor: float, cabezal,
                                  cota_solera_entrada: float,
                                  cota_solera_salida: float
                                  ) -> Tuple[RenglonDeMetrado, ...]:
    """
    El relleno para estructuras (EG-2013 502.A): metro cubico de material
    compactado en su posicion final, sin los volumenes de las estructuras y
    sin rellenos fuera de las lineas del proyecto (502.10). Las lineas son
    las de la excavacion (paso 11.2 y 11.3) y, sobre el terreno, el relleno
    del conducto y el trasdos de los cabezales:

        zanja    Σ (A_i + A_i+1)/2·(x_i+1 - x_i) sobre las secciones de
                 `secciones_del_relleno` (cada 'separacion_secciones_
                 relleno_m' [N→] y en cada quiebre), con
                 A(x) = W·(max(terreno, tope) - fondo) - A_ext,
                 tope = max(min(clave + h_s, superficie), clave) y la
                 superficie del terraplen de `superficie_del_terraplen`
                 (subrasante bajo la plataforma, talud hacia los cabezales).
                 El prisma del cierre C2 (subrasante del cruce en todo el
                 largo, sin talud) queda como comprobacion en la memoria
        cimientos   excavacion de zapatas y aleros - lo que la estructura
                    ocupa bajo el terreno (zapatas, fustes, conducto sobre
                    el talon, y la losa de entrega donde cae sobre ellas,
                    aud3 m-4); fuera de ellas la losa y el dentellon llenan
                    su propia excavacion (cajeo y zanja, M-07)
        trasdos  talon·L_c·(relleno retenido - terreno) - conducto sobre
                 el terreno, sobre el talon; el relleno retenido es la
                 coronacion menos el bordillo (m-11)
        caja     el anillo del sobreancho alrededor de la caja de entrada

    h_s es 'relleno_estructuras_sobre_clave_m' [A]: la linea del proyecto
    sobre la clave; lo que queda encima es terraplen de la via (Seccion 205,
    el corredor) y no se mide aqui. La parte de este relleno que queda sobre
    el terreno natural la mide tambien el corredor dentro de su terraplen:
    la memoria la da aparte para que el metrado de la via la descuente.
    """
    if cabezal.longitud_metrado is None:
        raise DatoFaltanteError(
            "longitud_metrado", id_punto=punto.id,
            detalle="sin la longitud entre cabezales no se ubican los "
                    "talones entre los que corre la zanja")
    h_s = ca.valor(CRITERIO_RELLENO_SOBRE_CLAVE)
    delta = ca.valor(CRITERIO_SEPARACION_SECCIONES)
    s = ca.valor_si_declarado(CRITERIO_SOBREANCHO)
    s = 0.0 if s is None else s
    z = zanja_del_conducto(material=material, seccion=seccion, celdas=celdas,
                           espesor=espesor, cabezal=cabezal,
                           cota_solera_entrada=cota_solera_entrada,
                           cota_solera_salida=cota_solera_salida)
    sup = superficie_del_terraplen(punto=punto, cabezal=cabezal)
    real = relleno_del_conducto_por_secciones(
        zanja=z, superficie=sup, h_s=h_s, separacion=delta, seccion=seccion,
        espesor=espesor, celdas=celdas)
    V_prisma = relleno_del_conducto_en_prisma(
        zanja=z, h_s=h_s, subrasante=punto.exigir("cota_subrasante"))
    V_zanja = real.volumen
    diferencia = (PORCENTAJE_POR_UNIDAD * (V_zanja - V_prisma) / V_prisma
                  if V_prisma > TOL_UMBRAL_NORMATIVO else 0.0)
    partes: List[Tuple[str, float]] = [(PARTE_RELLENO_CONDUCTO, V_zanja)]
    sust = [_m("W", z.W, "m", z.regla_ancho),
            _m("h_s", h_s, "m", f"'{CRITERIO_RELLENO_SOBRE_CLAVE}' [A]"),
            _m("Δ", delta, "m", f"'{CRITERIO_SEPARACION_SECCIONES}' [N→] "
               "(EG-2013 102.03 d., por analogia): separacion maxima de las "
               "secciones"),
            _m("terreno", f"{z.terreno_a:.3f} → {z.terreno_b:.3f}", "msnm",
               "lineal entre los pies de los dos cabezales (Fase 9): la app "
               "no tiene perfil del terreno a lo largo del conducto y lo "
               "INTERPOLA LINEALMENTE"),
            _m("subrasante", sup.procedencia_subrasante_valor, "msnm",
               sup.procedencia_subrasante),
            _m("talud / k", f"{sup.talud:g} / {sup.factor_esviaje:.4f}",
               "H:V / -", f"'{CRITERIO_TALUD_TERRAPLEN}' [A] y factor de "
               "esviaje (7.B.2): el talud baja 1 m cada talud·k m a lo largo "
               "del conducto"),
            _m("relleno retenido e / s",
               f"{sup.relleno_entrada:.3f} / {sup.relleno_salida:.3f}",
               "msnm", "coronacion de cada cabezal menos el bordillo, o lo "
               "que baje por el esviaje si es mas "
               "(Fase 9, `cota_relleno_retenido`), contra su trasdos: de "
               "ahi sube el talud del terraplen (la convencion de la "
               "longitud entre cabezales, 9.0.5)"),
            _m("A_ext", z.area_exterior, "m2", "seccion exterior del "
               "conducto (se descuenta)"),
            _m("L_zanja", z.L_zanja, "m", "entre los bordes de los talones"),
            _m("secciones", len(real.xs), "-",
               f"cada {delta:g} m desde el borde del talon de entrada y en "
               "cada quiebre (talud, perfil de la via, cruce de lineas)"),
            _m("x: tope / A", real.tabla, "m: msnm / m2",
               "las secciones cada Δ (x desde la cara exterior del muro de "
               "entrada)"),
            _m("V_zanja", V_zanja, "m3", "por secciones con la geometria "
               "real: Σ (A_i + A_i+1)/2·(x_i+1 - x_i)"),
            _m("V_sobre_terreno", real.volumen_sobre_terreno, "m3",
               "parte del V_zanja sobre el terreno natural: el corredor de "
               "la via la cuenta en su terraplen si no la descuenta"),
            _m("V_prisma", V_prisma, "m3", "comprobacion: el prisma con la "
               "subrasante del cruce en todo el largo y sin el talud"),
            _m("diferencia", diferencia, "%", "(V_zanja - V_prisma) / "
               "V_prisma")]
    V_tras_total = 0.0
    for extremo, g in _extremos(cabezal):
        fondo_g = (z.fondo_a if g is cabezal.entrada else z.fondo_b)
        pie = _pie(g)
        bajo = area_del_conducto_bajo(seccion, espesor, celdas, pie - fondo_g)
        talon = g.ancho_talon or 0.0
        excav = (g.B + 2 * s) * (g.longitud + 2 * s) * g.D_f
        estructura = g.B * g.espesor_zapata * g.longitud
        h0 = max(0.0, g.D_f - g.espesor_zapata)
        estructura += g.longitud * (g.espesor_base_muro * h0 - (
            g.espesor_base_muro - g.espesor_corona) * h0 * h0 / (2 * g.H))
        estructura += bajo * talon
        for _nombre, L_i, _alfa in _aleros(g):
            if not L_i > TOL_UMBRAL_NORMATIVO:
                continue
            a = g.aleros
            excav += (a.ancho_zapata + 2 * s) * (L_i + 2 * s) * g.D_f
            b = max(0.0, g.D_f - a.espesor_zapata)
            k = ((g.espesor_base_muro - g.espesor_corona) / g.H
                 if g.tipo == TIPO_GRAVEDAD else 0.0)
            h_media = _altura_media_alero(g)
            estructura += L_i * (a.ancho_zapata * a.espesor_zapata
                                 + a.espesor * b
                                 + k * (b * h_media - b * b / 2))
        # --- aud3 m-4 --- la losa de entrega sobre la punta de las zapatas
        # ocupa parte de su excavacion: no se rellena.
        if g.losa is not None:
            d_c, _h_bajo, _h_exc = cortes_de_la_losa(g.losa)
            estructura += solape_losa_y_zapatas(g, s) * min(d_c, h0)
        V_cim = max(0.0, excav - estructura)
        # --- segunda auditoria Fable (m-11) --- el trasdos se llena hasta
        # la superficie del relleno que el muro retiene (coronacion menos el
        # bordillo, `GeometriaCabezal.cota_relleno_retenido`), no hasta la
        # coronacion: el bordillo es muro, no relleno.
        cota_retenido = _relleno_retenido(g, punto)
        V_tras = max(0.0, talon * (g.longitud * max(0.0, cota_retenido - pie)
                                   - (z.area_exterior - bajo)))
        V_tras_total += V_tras
        partes.append((f"cimientos del cabezal de {extremo}", V_cim))
        partes.append((f"trasdos del cabezal de {extremo}", V_tras))
        sust.append(_m(f"cimientos / trasdos ({extremo})",
                       f"{V_cim:.3f} / {V_tras:.3f}", "m3",
                       f"excavacion {excav:.3f} - estructura bajo el terreno "
                       f"{estructura:.3f}; talon {talon:.3f} m de la zapata "
                       f"al relleno retenido {cota_retenido:.3f}"))
    caja = getattr(cabezal, "caja_entrada", None)
    if caja is not None:
        a_i, l_i, e = (caja.caja.ancho_interior_m, caja.caja.largo_interior_m,
                       caja.espesor_m)
        D = caja.altura_libre_m + e
        V_caja = ((a_i + 2 * e + 2 * s) * (l_i + 2 * e + 2 * s)
                  - (a_i + 2 * e) * (l_i + 2 * e)) * D
        partes.append(("alrededor de la caja de entrada", V_caja))
    V = sum(v for _p, v in partes)
    V_prisma_total = V - V_zanja + V_prisma
    V_sobre = real.volumen_sobre_terreno + V_tras_total
    codigo, texto = PARTIDA_RELLENO_EG2013
    p = paso(
        "F11.RELLENO", codigo=CODIGO_RELLENO,
        que="Metrado del relleno para estructuras: la zanja y el relleno del "
            "conducto por secciones con la geometria real, los cimientos y "
            "el trasdos de los cabezales",
        formula=("V = Σ (A_i + A_i+1)/2·(x_i+1 - x_i) "
                 "+ Σ(excavacion de cimientos - estructura bajo el terreno) "
                 "+ Σ talon·(L_c·(relleno retenido - terreno) - conducto "
                 "sobre el terreno);  A(x) = W·(max(terreno, tope) - fondo) - A_ext, "
                 "tope = max(min(clave + h_s, superficie), clave), "
                 "superficie = min(subrasante(x), talud de entrada(x), "
                 "talud de salida(x))"),
        formula_cita_id="EG2013.502.10",
        sustitucion=tuple(sust) + tuple(
            _m(parte, v, "m3", "parte del relleno") for parte, v in partes)
        + (_m("V con el prisma", V_prisma_total, "m3", "comprobacion: el "
              "mismo renglon con el prisma en lugar de las secciones"),
           _m("V sobre el terreno", V_sobre, "m3", "relleno del conducto "
              "sobre el terreno natural mas el trasdos de los cabezales: "
              "queda dentro del terraplen que mide el corredor de la via")),
        resultado=_m("V", V, "m3", f"partida {codigo}, compactado en su "
                     "posicion final"),
        veredicto=_sin_veredicto("metrado: no se contrasta"),
        citas_textuales=("EG2013.502.10", "EG2013.502.10#AREAS_PROMEDIOS",
                         "EG2013.502.01", CITA_SEPARACION_SECCIONES_EG2013),
        nota_del_proyecto=(
            "Las lineas del relleno son las de la excavacion (zanja de su "
            "Seccion, cimientos con su sobreancho) y, sobre el terreno, el "
            "relleno del conducto con el ancho de la zanja hasta h_s sobre la "
            "clave sin pasar la superficie del terraplen, y el trasdos de "
            "cada cabezal sobre su talon hasta la superficie del relleno que "
            "el muro retiene (la coronacion menos el bordillo). "
            "GEOMETRIA REAL, SECCION POR SECCION: el fondo y la clave siguen "
            "la pendiente del conducto; la superficie del terraplen es, bajo "
            "la plataforma, la subrasante ("
            + sup.procedencia_subrasante + ") y, hacia cada extremo, el "
            "talud que sube desde el relleno retenido por el cabezal; el "
            "terreno se INTERPOLA LINEALMENTE entre los pies de los dos "
            "cabezales porque la app no tiene perfil del terreno a lo largo "
            "del conducto (la cota del terreno en el eje no entra: es un solo "
            "punto, y su relacion con el fondo del cauce no se declara). "
            f"Secciones cada {delta:g} m y en cada quiebre: con ellas las "
            "lineas son rectas entre secciones y el trapecio es exacto. "
            f"Comprobacion: con el prisma (subrasante del cruce en todo el "
            f"largo, sin talud) la zanja daria {V_prisma:.3f} m3, "
            f"{diferencia:+.2f} % frente a las secciones. "
            "LIMITE CON EL TERRAPLEN DE LA VIA: lo que queda sobre el tope "
            "es terraplen del corredor (Seccion 205, el corredor de Civil "
            "3D) y no se mide aqui (502.10: no hay medida fuera de las "
            "lineas del proyecto). Pero el corredor mide su terraplen entre "
            "el terreno natural y la subrasante, y ahi dentro quedan "
            f"{V_sobre:.3f} m3 de este relleno (la parte sobre el terreno y "
            "el trasdos), ademas del concreto de la obra sobre el terreno: "
            "Metrados y presupuesto los descuenta del terraplen para no "
            "medirlos dos veces. Bajo el fondo "
            "exterior del conducto van la cama o el solado y el reemplazo, "
            "con su partida. El conducto bajo el muro va dentro del fuste, "
            "y el dentellon llena su propia excavacion. "
            + NOTA_SIN_DESPERDICIO))
    return (RenglonDeMetrado(
        rubro=RUBRO_RELLENO, elemento="relleno para estructuras",
        partida=codigo, descripcion=texto, unidad=UNIDAD_M3, cantidad=V,
        paso=p, desglose=tuple(partes)),)


def renglones_cama_y_reemplazo(*, material, seccion, celdas: int,
                               espesor: float, cabezal,
                               cota_solera_entrada: float,
                               cota_solera_salida: float
                               ) -> Tuple[RenglonDeMetrado, ...]:
    """
    La cama del marco y el material de reemplazo bajo el conducto, a lo
    largo de la zanja (entre los bordes de los talones):

        cama del marco   (Bc + sobreancho) · e_cama · L_zanja
                         ('cama_marco' [N→]: EG-2013 506.07 por analogia)
        reemplazo        (Bc + 2·s_r) · e_r · L_zanja
                         (los dos [S] del estudio de suelos)

    En un tubo la cama (el solado) la paga la partida del tubo (paso 11.1)
    y no se mide aqui; el reemplazo, si. Su excavacion es la del paso 11.2.
    """
    z = zanja_del_conducto(material=material, seccion=seccion, celdas=celdas,
                           espesor=espesor, cabezal=cabezal,
                           cota_solera_entrada=cota_solera_entrada,
                           cota_solera_salida=cota_solera_salida)
    renglones = []
    if material.forma is FormaSeccion.RECTANGULAR:
        cama = cama_del_marco()
        W_c = z.ancho_exterior + cama["sobreancho_m"]
        V = W_c * cama["espesor_m"] * z.L_zanja
        p = paso(
            "F11.CAMA", codigo=CODIGO_CAMA,
            que="Metrado de la cama de apoyo del marco",
            formula="V = (Bc + sobreancho)·e_cama·L_zanja",
            formula_cita_id=CITA_CAMA_MARCO,
            sustitucion=(
                _m("Bc", z.ancho_exterior, "m", "ancho exterior del marco"),
                _m("sobreancho / e_cama", f"{cama['sobreancho_m']:.2f} / "
                   f"{cama['espesor_m']:.2f}", "m",
                   f"'{CRITERIO_CAMA_MARCO}' [N→]"),
                _m("L_zanja", z.L_zanja, "m", "entre los bordes de los "
                   "talones")),
            resultado=_m("V", V, "m3", "partida especial del proyecto"),
            veredicto=_sin_veredicto("metrado: no se contrasta"),
            citas_textuales=(CITA_CAMA_MARCO,),
            nota_del_proyecto=(
                "El marco se apoya en la misma cama que el EG-2013 pide al "
                "tubo (506.07: subbase granular de 15 cm compactada, ancho "
                "exterior mas 60 cm), por analogia: es la que la Fase 8 ya "
                "declara para el marco. El EG-2013 no tiene partida de cama "
                "de un marco; se entrega en volumen para una partida "
                "especial. " + NOTA_SIN_DESPERDICIO))
        renglones.append(RenglonDeMetrado(
            rubro=RUBRO_CAMA, elemento="cama de apoyo del marco",
            partida="", descripcion=("Cama de subbase granular del marco "
                                     "(partida especial)"),
            unidad=UNIDAD_M3, cantidad=V, paso=p,
            etiqueta_partida=PARTIDA_ESPECIAL,
            desglose=(("ancho (m)", W_c), ("espesor (m)", cama["espesor_m"]),
                      ("longitud (m)", z.L_zanja))))
    e_r, s_r = reemplazo_bajo_el_conducto()
    W_r = z.ancho_exterior + 2 * s_r
    V_r = W_r * e_r * z.L_zanja
    p = paso(
        "F11.REEMPLAZO", codigo=CODIGO_REEMPLAZO,
        que="Metrado del material de reemplazo bajo el conducto (estudio "
            "de suelos)",
        formula="V = (Bc + 2·s_r)·e_r·L_zanja",
        formula_cita_id="EG2013.502.10",
        sustitucion=(
            _m("Bc", z.ancho_exterior, "m", "ancho exterior del conducto"),
            _m("e_r", e_r, "m", f"'{DATO_ESPESOR_REEMPLAZO}' [S]"),
            _m("s_r", s_r, "m", f"'{DATO_SOBREANCHO_REEMPLAZO}' [S]"),
            _m("L_zanja", z.L_zanja, "m", "entre los bordes de los talones")),
        resultado=_m("V", V_r, "m3", "partida especial del proyecto"),
        veredicto=_sin_veredicto("metrado: no se contrasta"),
        citas_textuales=("EG2013.502.10", "E050.38.3"),
        nota_del_proyecto=(
            "El estudio de suelos manda reemplazar el suelo bajo cada "
            "alcantarilla por afirmado compactado al 95 % del Proctor "
            "modificado, mas ancho que la obra a cada lado (mitigacion de "
            "la licuefaccion). Va bajo la cama o el solado, a lo largo de la "
            "zanja; bajo las zapatas de los cabezales se mide aparte (paso "
            "11.14, si el suelo de fundacion declara la capa). Su "
            "excavacion esta en el paso 11.2. " + NOTA_SIN_DESPERDICIO))
    renglones.append(RenglonDeMetrado(
        rubro=RUBRO_REEMPLAZO, elemento="reemplazo bajo el conducto",
        partida="", descripcion=("Material de reemplazo bajo la alcantarilla "
                                 "(afirmado; partida especial)"),
        unidad=UNIDAD_M3, cantidad=V_r, paso=p,
        etiqueta_partida=PARTIDA_ESPECIAL,
        avisos=(() if any(capa_bajo_el_cabezal(cabezal, e)
                          for e, _g in _extremos(cabezal)) else
                ("reemplazo: se mide bajo el conducto, a lo largo de la "
                 "zanja; bajo las zapatas de los cabezales lo fijan los "
                 "planos",)),
        desglose=(("ancho (m)", W_r), ("espesor (m)", e_r),
                  ("longitud (m)", z.L_zanja))))
    return tuple(renglones)


class CapaBajoElCabezal(NamedTuple):
    """--- cierre de E4/E5 --- La capa de reemplazo bajo las zapatas de UN
    cabezal: espesor, sobreancho a cada lado y numero de geomallas."""
    espesor: float
    sobreancho: float
    origen_sobreancho: str
    geomallas: int


def capa_bajo_el_cabezal(cabezal, extremo: str) -> Optional[CapaBajoElCabezal]:
    """
    La capa que el suelo de fundacion declara bajo el cabezal de `extremo`
    (`EstabilidadDelCabezal.suelo_fundacion`, con el que se verificaron E1 a
    E3), o None. Sin `sobreancho_capa_m`, el del estudio de suelos.
    """
    for e in getattr(cabezal, "estabilidad", ()):
        suelo = e.suelo_fundacion or {}
        if e.extremo != extremo or suelo.get(CAMPO_ESPESOR_CAPA) is None:
            continue
        s = suelo.get(CAMPO_SOBREANCHO_CAPA)
        return CapaBajoElCabezal(
            espesor=suelo[CAMPO_ESPESOR_CAPA],
            sobreancho=ds.valor(DATO_SOBREANCHO_REEMPLAZO) if s is None else s,
            origen_sobreancho=(f"'{DATO_SOBREANCHO_REEMPLAZO}' [S]"
                               if s is None else
                               f"`suelo_fundacion.{CAMPO_SOBREANCHO_CAPA}`"),
            geomallas=suelo.get(CAMPO_GEOMALLAS_CAPA, 0))
    return None


def area_de_la_capa(g, s: float) -> float:
    """
    La planta de la capa de reemplazo bajo las zapatas de UN cabezal, m2: la
    del cabezal con el sobreancho en los cuatro lados y la de cada alero con
    el suyo en los dos lados y en la punta (en el arranque ya esta la del
    cabezal).
    """
    A = (g.B + 2 * s) * (g.longitud + 2 * s)
    for _nombre, L, _alfa in _aleros(g):
        A += (g.aleros.ancho_zapata + 2 * s) * (L + s)
    return A


def renglones_reemplazo_cabezales(*, punto, cabezal
                                  ) -> Tuple[RenglonDeMetrado, ...]:
    """
    --- cierre de E4/E5 --- El afirmado bajo las zapatas de los dos cabezales
    y su excavacion, por cabezal, si el suelo de fundacion declara la capa
    (`espesor_capa_m`):

        V = e_capa · A_capa            (`area_de_la_capa`)
        excavacion = V, del desplante hacia abajo; bajo agua, lo que queda
        por debajo del nivel freatico

    Vacio si no hay capa.
    """
    renglones: List[RenglonDeMetrado] = []
    for extremo, g in _extremos(cabezal):
        capa = capa_bajo_el_cabezal(cabezal, extremo)
        if capa is None:
            continue
        e, s = capa.espesor, capa.sobreancho
        A = area_de_la_capa(g, s)
        V = e * A
        cota_nf = cota_del_freatico(punto)
        V_agua = A * min(e, max(0.0, cota_nf - (g.cota_desplante - e)))
        sustitucion = (
            _m("e_capa", e, "m", f"`suelo_fundacion.{CAMPO_ESPESOR_CAPA}`"),
            _m("s", s, "m", f"sobreancho a cada lado: "
               f"{capa.origen_sobreancho}"),
            _m("B / L_c", f"{g.B:.3f} / {g.longitud:.3f}", "m",
               "zapata del cabezal (Fase 9)"),
            _m("A_capa", A, "m2", "bajo la zapata del cabezal y las de sus "
               "aleros"))
        p = paso(
            "F11.REEMPLAZO", codigo=f"{CODIGO_REEMPLAZO_CABEZAL}.{extremo[0]}",
            que=f"Metrado del material de reemplazo bajo las zapatas del "
                f"cabezal de {extremo}",
            formula=("V = e_capa·A_capa;  A_capa = (B + 2s)(L_c + 2s) + "
                     "Σ (B_al + 2s)(L_i + s)"),
            formula_cita_id="EG2013.502.10",
            sustitucion=sustitucion,
            resultado=_m("V", V, "m3", "partida especial del proyecto"),
            veredicto=_sin_veredicto("metrado: no se contrasta"),
            citas_textuales=("EG2013.502.10", "E050.38.3"),
            nota_del_proyecto=(
                "Es la capa con la que se verificaron E1, E1b, E3 y E3b. Los "
                "aleros se miden desde el extremo del cabezal, sin descontar "
                "el encuentro de las capas en la esquina. "
                + NOTA_SIN_DESPERDICIO))
        renglones.append(RenglonDeMetrado(
            rubro=RUBRO_REEMPLAZO,
            elemento=f"reemplazo bajo el cabezal de {extremo}", partida="",
            descripcion=("Material de reemplazo bajo la alcantarilla "
                         "(afirmado; partida especial)"),
            unidad=UNIDAD_M3, cantidad=V, paso=p,
            etiqueta_partida=PARTIDA_ESPECIAL,
            desglose=(("planta (m2)", A), ("espesor (m)", e))))
        p_exc = paso(
            "F11.EXCAVACION",
            codigo=f"{CODIGO_REEMPLAZO_CABEZAL}.{extremo[0]}.x",
            que=f"Metrado de la excavacion del reemplazo bajo el cabezal de "
                f"{extremo}",
            formula=("V = e_capa·A_capa;  V_agua = A_capa·min[e_capa, "
                     "max(0, freatico - (desplante - e_capa))]"),
            formula_cita_id="EG2013.501.09",
            sustitucion=sustitucion + (
                _m("desplante", g.cota_desplante, "msnm", "la capa empieza "
                   "ahi"),
                _m("freatico", cota_nf, "msnm", "cota_terreno - "
                   "NF_profundidad_m")),
            resultado=_m("V", V, "m3", f"de ellos {V_agua:.3f} m3 bajo el "
                         "nivel freatico"),
            veredicto=_sin_veredicto("metrado: no se contrasta"),
            citas_textuales=("EG2013.501.09", "EG2013.501.01#CLASES"),
            nota_del_proyecto=(
                "Bajo el desplante, con caras verticales y en su posicion "
                "original: sin esponjamiento. La del desplante hacia arriba "
                "es la de los cimientos (paso 11.3)."))
        renglones.extend(_renglones_por_agua(
            punto=punto, en_roca=_clasificacion_del_material(punto),
            elemento=f"reemplazo bajo el cabezal de {extremo}",
            V=V, V_agua=V_agua, paso_=p_exc))
    return tuple(renglones)


def renglones_geomalla(*, material, seccion, celdas: int, espesor: float,
                       cabezal, cota_solera_entrada: float,
                       cota_solera_salida: float
                       ) -> Tuple[RenglonDeMetrado, ...]:
    """
    --- cierre de E4/E5 --- La geomalla de la capa de reemplazo, m2: las
    capas que el suelo de fundacion declara (`geomallas_capa`) por la planta
    de la capa bajo los cabezales y bajo el conducto. Vacio sin ninguna.
    """
    capas = [(e, g, capa_bajo_el_cabezal(cabezal, e))
             for e, g in _extremos(cabezal)]
    n = max((c.geomallas for _e, _g, c in capas if c is not None), default=0)
    if n == 0:
        return ()
    z = zanja_del_conducto(material=material, seccion=seccion, celdas=celdas,
                           espesor=espesor, cabezal=cabezal,
                           cota_solera_entrada=cota_solera_entrada,
                           cota_solera_salida=cota_solera_salida)
    _e_r, s_r = reemplazo_bajo_el_conducto()
    W_r = z.ancho_exterior + 2 * s_r
    A_conducto = W_r * z.L_zanja
    A_cabezales = sum(area_de_la_capa(g, c.sobreancho)
                      for _e, g, c in capas if c is not None)
    A = n * (A_conducto + A_cabezales)
    p = paso(
        "F11.REEMPLAZO", codigo=CODIGO_GEOMALLA,
        que="Metrado de la geomalla de la capa de reemplazo",
        formula="A = n·[(Bc + 2·s_r)·L_zanja + Σ A_capa]",
        sustitucion=(
            _m("n", n, "", f"`suelo_fundacion.{CAMPO_GEOMALLAS_CAPA}`"),
            _m("(Bc + 2·s_r)·L_zanja", f"{W_r:.3f} · {z.L_zanja:.3f}", "m",
               "bajo el conducto (paso 11.11)"),
            _m("Σ A_capa", A_cabezales, "m2", "bajo los cabezales (paso "
               "11.14)")),
        resultado=_m("A", A, "m2", "partida especial del proyecto"),
        veredicto=_sin_veredicto("metrado: no se contrasta"),
        citas_textuales=("E050.38.3",),
        nota_del_proyecto=(
            "La geomalla reparte el asentamiento diferencial de la capa: es "
            "un detalle del proyecto, no una exigencia de norma, y el "
            "EG-2013 no tiene su partida. Se mide la superficie cubierta, "
            "sin traslapes. " + NOTA_SIN_DESPERDICIO))
    return (RenglonDeMetrado(
        rubro=RUBRO_REEMPLAZO, elemento="geomalla de la capa de reemplazo",
        partida="", descripcion=("Geomalla en la capa de reemplazo (partida "
                                 "especial)"),
        unidad=UNIDAD_M2, cantidad=A, paso=p,
        etiqueta_partida=PARTIDA_ESPECIAL,
        desglose=(("bajo el conducto", n * A_conducto),
                  ("bajo los cabezales", n * A_cabezales))),)


def renglones_acero_losa_arriostrante(*, cabezal, losa
                                      ) -> Tuple[RenglonDeMetrado, ...]:
    """
    --- cierre de E4/E5 (D1) --- El acero de la losa de entrega de los
    cabezales cuya losa arriostra los aleros (`modelos.LosaArriostrante`):
    el minimo de 5.10.6 en las dos direcciones y las dos caras, sobre el area
    de la losa (504.A); de alero a alero, el que el dato declare si es mayor.
    La losa de entrega que no arriostra no lleva acero.
    """
    from src.modulos import M9_cabezal as M9
    if losa is None:
        return ()
    i = ca.valor(CRITERIO_INCREMENTO_ACERO)
    mat = M9.materiales_del_armado()
    codigo, texto = PARTIDA_ACERO_EG2013
    renglones = []
    for extremo, g in _extremos(cabezal):
        if extremo not in losa.extremos or g.losa is None:
            continue
        fila = M9._fila_de_reparto(
            elemento=ELEMENTO_ZAPATA, posicion="losa arriostrante",
            es_zapata=True, direccion="reparto", espesor=g.losa.espesor,
            ancho=g.losa.longitud, fy=mat["fy"],
            regla=M9._regla_de_minimos(), catalogo=M9.catalogo_de_barras(),
            hm=None, lm=None)
        b = fila.barra
        if b is None:
            raise DatoFaltanteError(
                "barra del armado", id_punto=cabezal.id_punto,
                detalle="ninguna barra del catalogo da el acero minimo de la "
                        "losa arriostrante (504.10)")
        w = PESO_BARRA_KG_M_EG2013[b.designacion]
        A = area_losa(g)
        kg_por_mm2 = w / b.espaciamiento / b.As_provisto
        As_t = max(b.As_provisto, losa.acero_transversal_mm2_m or 0.0)
        caras = len(("superior", "inferior"))
        neto = caras * A * kg_por_mm2 * (b.As_provisto + As_t)
        P = (1 + i) * neto
        p = paso(
            "F11.ACERO", codigo=f"{CODIGO_ACERO}.losa.{extremo[0]}",
            que=f"Metrado del acero de la losa arriostrante del cabezal de "
                f"{extremo}",
            formula="P = (1 + i)·2·A_losa·(As_l + As_t)·w_s",
            formula_cita_id="EG2013.504.10",
            sustitucion=(
                _m("A_losa", A, "m2", "entre los aleros"),
                _m("As_l", b.As_provisto, "mm2/m", "a lo largo, cada cara: "
                   f"{b.texto}, {fila.origen_minimo}"),
                _m("As_t", As_t, "mm2/m", "de alero a alero, cada cara: "
                   + ("declarado en `losa_arriostrante_del_punto`"
                      if As_t > b.As_provisto else "el minimo")),
                _m("w_s", kg_por_mm2, "kg/m2 por mm2/m", f"{w:.2f} kg/m de "
                   f"Ø {b.designacion}\" (Tabla 504-01)"),
                _m("i", i, "", f"'{CRITERIO_INCREMENTO_ACERO}' [A]")),
            resultado=_m("P", P, "kg", f"partida {codigo}"),
            veredicto=_sin_veredicto("metrado: no se contrasta"),
            citas_textuales=("EG2013.504.10", CITA_PESO_BARRA_EG2013,
                             "AASHTO_LRFD_9.5.10.6#TEMPERATURA"),
            nota_del_proyecto=(
                "El acero de alero a alero es el del documento que el dato "
                "declara, que verifica la flexion de la losa. "
                + NOTA_SIN_DESPERDICIO))
        renglones.append(RenglonDeMetrado(
            rubro=RUBRO_ACERO,
            elemento=f"losa arriostrante del cabezal de {extremo}",
            partida=codigo, descripcion=f"{texto} (fy = {mat['fy']:.0f} MPa)",
            unidad=UNIDAD_KG, cantidad=P, paso=p,
            desglose=tuple((parte, (1 + i) * caras * A * kg_por_mm2 * As)
                           for parte, As in (
                               (f"a lo largo, Ø {b.designacion}\"",
                                b.As_provisto),
                               ("de alero a alero", As_t)))))
    return tuple(renglones)


def renglones_revestimiento_entrada(*, proteccion_entrada, cabezal,
                                    HW: float) -> Tuple[RenglonDeMetrado, ...]:
    """
    El revestimiento de la entrada que la Fase 6 enumera
    (`ProteccionEntrada.elementos`):

      * el piso (zampeado) con su uña es la LOSA DE ENTREGA del cabezal de
        entrada con su dentellon, ya medida en concreto (paso 11.6.e): no se
        duplica;
      * el talud del terraplen, en dos franjas, una a cada lado, desde el
        pie del cabezal hasta HW + resguardo, por la pendiente del talud:

            V = 2·a·(HW + r)·sqrt(1 + talud²)·e

    con a, e y r de 'revestimiento_talud_entrada' [A] y el talud de
    'talud_terraplen'. Con caja de entrada no aplica: la caja reemplaza al
    cabezal, sus aleros y su piso (`_extremos`).
    """
    if getattr(cabezal, "caja_entrada", None) is not None:
        return ()
    ent = cabezal.entrada
    if ent.losa is None:
        raise MetodoNoEvaluableError(
            "revestimiento del piso de la entrada", id_punto=cabezal.id_punto,
            procedimiento="la geometria del piso de la entrada en los planos",
            motivo="el cabezal de entrada no tiene losa de entrega: el piso "
                   "entre los aleros que la Fase 6 pide proteger no tiene "
                   "dimensiones en el programa",
            rotulo=MOTIVO_METODO_NO_EVALUABLE_METRADO)
    rev = ca.valor(CRITERIO_REVESTIMIENTO_ENTRADA)
    talud = ca.valor(CRITERIO_TALUD_TERRAPLEN)
    a, e, r = (rev["ancho_franja_m"], rev["espesor_m"],
               rev["resguardo_sobre_hw_m"])
    altura = HW + r
    L_incl = altura * math.sqrt(1 + talud * talud)
    A = 2 * a * L_incl
    V = A * e
    p = paso(
        "F11.REVESTIMIENTO", codigo=CODIGO_REVESTIMIENTO,
        que="Metrado del revestimiento del talud de la entrada",
        formula="V = 2·a·(HW + r)·sqrt(1 + talud^2)·e",
        formula_cita_id="MC_HHD.4.1.1.3.7c#REVESTIMIENTOS",
        sustitucion=(
            _m("HW", HW, "m", "carga a la entrada del diseño (Fase 4)"),
            _m("a / e / r", f"{a:.2f} / {e:.2f} / {r:.2f}", "m",
               f"'{CRITERIO_REVESTIMIENTO_ENTRADA}' [A]"),
            _m("talud", talud, "H:V", f"'{CRITERIO_TALUD_TERRAPLEN}'"),
            _m("L_incl", L_incl, "m", "por la pendiente del talud, del pie "
               "a HW + r")),
        resultado=_m("V", V, "m3", f"{A:.3f} m2 de revestimiento "
                     f"({proteccion_entrada.revestimiento}); partida especial"),
        veredicto=_sin_veredicto("metrado: no se contrasta"),
        citas_textuales=("MC_HHD.4.1.1.3.7c#PROTECCION",
                         "MC_HHD.4.1.1.3.7c#REVESTIMIENTOS",
                         "HDS5_3ED.5.3.1#ENTRADA"),
        nota_del_proyecto=(
            "La Fase 6 enumera lo que se protege en la entrada: "
            + "; ".join(proteccion_entrada.elementos) + ". El piso es la "
            "losa de entrega del cabezal de entrada con su dentellon, ya "
            "medida en concreto (paso 11.6.e): no se duplica. El talud se "
            "reviste en dos franjas, una a cada lado, desde el pie hasta el "
            "nivel del agua de diseño mas el resguardo. El EG-2013 no tiene "
            "partida de emboquillado; se entrega en volumen para una "
            "partida especial. " + NOTA_SIN_DESPERDICIO))
    return (RenglonDeMetrado(
        rubro=RUBRO_REVESTIMIENTO, elemento="revestimiento del talud de la "
        "entrada", partida="",
        descripcion=(f"Revestimiento de la entrada "
                     f"({proteccion_entrada.revestimiento}; partida "
                     "especial)"),
        unidad=UNIDAD_M3, cantidad=V, paso=p,
        etiqueta_partida=PARTIDA_ESPECIAL,
        desglose=(("area (m2)", A), ("espesor (m)", e))),)


# ---------------------------------------------------------------------------
# --- VE-7 lote B, B7 (VE5-MET-01; decision del consultor Fable, triaje VE-7,
# 2026-11-20) --- LO QUE NO SE METRA, DICHO RENGLON POR RENGLON. Lo que la
# obra no mide no se omite en silencio: sale como `Bloqueo` de la fase de los
# metrados («no medido») con su motivo, como cualquier renglon que no se pudo
# medir (`MetradoDelPunto`). Desde el cierre C2 el relleno (502.A), la cama
# del marco y el revestimiento de la entrada SE MIDEN (pasos 11.9 a 11.12) y
# salen de esta lista; queda la distribucion del marco sin armar.
# ---------------------------------------------------------------------------
NO_MEDIDO_DISTRIBUCION = ("acero de distribucion de la losa superior del "
                          "marco (9.7.3.2)")

# (que se omite, que haria falta para medirlo, por que no se mide hoy)
RENGLONES_NO_MEDIDOS: Dict[str, Tuple[str, str]] = OrderedDict((
    (NO_MEDIDO_DISTRIBUCION, (
        "el refuerzo de distribucion de AASHTO LRFD 9.7.3.2 con una barra "
        "del catalogo que lo cubra",
        "con menos de 2.0 ft de relleno es obligatorio (ficha VE7B-12); el "
        "portico lo diseña (paso 3) y se mide con su armado, y este renglon "
        "solo queda cuando el portico lo exige y no salio armado")),
))


def etapa_no_medido(elemento: str) -> str:
    """La etapa de `servicio.FASE_METRADOS` del renglon no medido."""
    return f"metrado de {elemento}: no medido"


def renglon_no_medido(elemento: str, *, id_punto: Optional[str] = None):
    """
    --- VE-7 lote B, B7 --- El renglon que NO se metra, como excepcion: el
    servicio lo convierte en el `Bloqueo` de la fase de los metrados con su
    motivo, para que el cuadro no lo omita en silencio. `MetodoNoEvaluable`
    con el rotulo de los metrados: el dato esta, y lo que falta es la
    medicion de esa parte de la obra, que el programa no implementa.
    """
    procedimiento, motivo = RENGLONES_NO_MEDIDOS[elemento]
    raise MetodoNoEvaluableError(
        f"{elemento} (no medido)", id_punto=id_punto,
        procedimiento=procedimiento, motivo=f"no medido: {motivo}",
        rotulo=MOTIVO_METODO_NO_EVALUABLE_METRADO)


def totales_por_partida(metrados: Sequence) -> Tuple[TotalDePartida, ...]:
    """
    La suma de cada partida en el expediente: los renglones con la misma
    partida, la misma descripcion (diametro, clase) y la misma unidad, en el
    orden en que aparecen. `metrados` son los `MetradoDelPunto` de la
    corrida.
    """
    suma: "OrderedDict[Tuple[str, str, str, str], List]" = OrderedDict()
    for m in metrados:
        for r in m.renglones:
            clave = (r.partida, r.descripcion, r.unidad, r.etiqueta_partida)
            fila = suma.setdefault(clave, [0.0, []])
            fila[0] += r.cantidad
            if m.id_punto not in fila[1]:
                fila[1].append(m.id_punto)
    return tuple(TotalDePartida(partida=p, descripcion=d, unidad=u,
                                cantidad=c, puntos=tuple(ids),
                                etiqueta_partida=et)
                 for (p, d, u, et), (c, ids) in suma.items())


# ===========================================================================
# --- canales excavados --- el canal de entrada y el de salida de la obra
# ===========================================================================
# El canal es una obra de encauzamiento (EG-2013 208.01: «profundizar los
# cauces ... para ... mejorar el funcionamiento de las obras de drenaje»): su
# corte se mide por m3, «geometricamente segun los perfiles del Proyecto»
# (208.09, partida 208.A); el excedente va al DME (208.05 -> Seccion 209,
# partida 209.A, m3 de material depositado y conformado, 209.04), y el canal
# revestido, por analogia con la cuneta revestida, por metro lineal (510.09,
# partida 510.A). Sin esponjamiento: el DME se toma igual al corte.
CODIGO_CANAL_CORTE = {"entrada": "11.KE1", "salida": "11.KS1"}
CODIGO_CANAL_DME = {"entrada": "11.KE2", "salida": "11.KS2"}
CODIGO_CANAL_REVESTIMIENTO = {"entrada": "11.KE3", "salida": "11.KS3"}
CODIGO_CANAL_BORDOS = {"entrada": "11.KE4", "salida": "11.KS4"}
# --- aud3 (cierre) --- la rapida con bloques del canal de salida: concreto,
# acero, excavacion y enrocado de sus muros.
CODIGO_RAPIDA_CONCRETO = "11.KS5"
CODIGO_RAPIDA_ACERO = "11.KS6"
CODIGO_RAPIDA_EXCAVACION = "11.KS7"
CODIGO_RAPIDA_ENROCADO = "11.KS8"


def _simpson(f, a: float, b: float) -> float:
    """Integral de f en [a, b] por Simpson: EXACTA para f cuadratica, que es
    lo que es el area de un trapecio con su profundidad lineal en s."""
    return (b - a) / 6 * (f(a) + 4 * f((a + b) / 2) + f(b))  # literal-ok: pesos de la regla de Simpson (1, 4, 1)/6


def integral_por_tramos(perfil: Sequence[Tuple[float, float]], f,
                        cortes: Sequence[float] = ()) -> float:
    """
    La integral de f(d(s)) a lo largo del canal, con d(s) la profundidad del
    canal bajo el terreno (lineal entre dos puntos del perfil: el fondo es
    recto y el terreno se interpola linealmente). Cada tramo se parte donde
    d cruza uno de los `cortes` (los quiebres de f: el cero, la altura del
    revestimiento), y cada pedazo se integra con Simpson, exacto para el
    area cuadratica y el perimetro lineal.
    """
    total = 0.0
    for (s0, d0), (s1, d1) in zip(perfil, perfil[1:]):
        puntos = [s0, s1]
        for c in cortes:
            if (d0 - c) * (d1 - c) < 0:
                puntos.append(s0 + (c - d0) / (d1 - d0) * (s1 - s0))
        puntos.sort()

        def d(s, s0=s0, s1=s1, d0=d0, d1=d1):
            return d0 + (d1 - d0) * (s - s0) / (s1 - s0)

        for a, b in zip(puntos, puntos[1:]):
            total += _simpson(lambda s: f(d(s)), a, b)
    return total


def renglones_canal(resultado, armado_rapida=None
                    ) -> Tuple[RenglonDeMetrado, ...]:
    """
    El metrado de un canal excavado (`ResultadoCanal`), por la integral
    exacta de su seccion a lo largo del perfil declarado:

        V_canal = ∫ (b·d + z·d²) ds,   d = max(terreno - fondo, 0)
        A_rev   = ∫ (b + 2·h·(1 + z²)^0.5) ds,  h = min(d, y_n + BL)
        V_corte = V_canal + e·A_rev           (208.A; e = 0 sin revestir)
        V_DME   = V_corte                     (209.A, sin esponjamiento)
        L_rev   = L                           (510.A, solo revestido)

    --- aud3 M-2 --- Con `bordos` (altura H sobre el fondo, corona c, talud
    exterior z_e) ademas su relleno, 205.A, hecho con el corte (208.05):

        h(s)     = max(H - d, 0)              (alto del bordo sobre el
                                              terreno, a los dos lados)
        V_bordos = ∫ [2·(c·h + (z + z_e)/2·h²) + lecho] ds
        lecho    = b·|d| - z·d², donde el fondo queda sobre el terreno
        V_DME    = max(V_corte - V_bordos, 0)

    El sobrecorte del revestimiento se mide como lamina (espesor por area
    revestida). Un tramo donde el fondo queda sobre el terreno (d < 0) no se
    excava: el relleno que pediria no se mide aqui y se avisa.
    """
    canal = resultado.canal
    extremo = canal.extremo
    b, z, L = canal.ancho_fondo_m, canal.talud_HV, canal.longitud_m
    perfil = canal.profundidades()
    revestido = resultado.revestimiento == REVESTIMIENTO_CANAL_CONCRETO
    e = resultado.espesor_revestimiento_m if revestido else 0.0
    h_rev = resultado.altura_revestimiento_m if revestido else 0.0
    if revestido and h_rev is None:
        raise DatoFaltanteError(
            "altura del revestimiento del canal",
            detalle="el canal va revestido y MC_canales no dio hasta donde")

    def area(d: float) -> float:
        d = max(d, 0.0)
        return b * d + z * d ** 2

    pendiente_lateral = math.sqrt(1 + z ** 2)

    def perimetro(d: float) -> float:
        h = min(max(d, 0.0), h_rev)
        return b + 2 * h * pendiente_lateral

    bordos = canal.bordos
    H_bordo = 0.0 if bordos is None else bordos.altura_sobre_fondo_m

    def seccion_de_los_bordos(d: float) -> float:
        h = max(H_bordo - d, 0.0)
        lecho = 0.0 if d >= 0 else max(0.0, -b * d - z * d ** 2)
        return (2 * (bordos.ancho_corona_m * h
                     + (z + bordos.talud_exterior_HV) / 2 * h ** 2) + lecho)

    V_canal = integral_por_tramos(perfil, area, cortes=(0.0,))
    V_bordos = (0.0 if bordos is None else integral_por_tramos(
        perfil, seccion_de_los_bordos, cortes=(0.0, H_bordo)))
    # El revestimiento sube por el bordo donde el terreno no llega.
    A_rev = (integral_por_tramos(
        [(s, max(d, H_bordo)) for s, d in perfil], perimetro,
        cortes=(0.0, h_rev)) if revestido else 0.0)
    V_rev = e * A_rev
    V = V_canal + V_rev
    en_relleno = [s for s, d in perfil if d < -TOL_UMBRAL_NORMATIVO]
    avisos = (() if not en_relleno or bordos is not None else (
        f"canal de {extremo}: el fondo queda sobre el terreno en s = "
        f"{min(en_relleno):.1f} a {max(en_relleno):.1f} m; ese tramo no se "
        "excava y el relleno que pediria no se mide",))
    sust = (_m("L", L, "m", "longitud del canal declarada"),
            _m("b", b, "m", "ancho de solera declarado"),
            _m("z", z, "H:V", "talud declarado"),
            _m("perfil", len(perfil), "puntos",
               "terreno - fondo en cada punto del perfil declarado"
               + (f" ({canal.fuente})" if canal.fuente else "")))
    codigo, texto = PARTIDA_ENCAUZAMIENTO_EG2013
    p_corte = paso(
        "F11.CANAL", codigo=CODIGO_CANAL_CORTE[extremo],
        que=f"Metrado del corte del canal de {extremo}",
        formula=("V = ∫ (b·d + z·d²) ds + e·∫ (b + 2·h·(1 + z²)^0.5) ds;  "
                 "d = terreno - fondo;  h = min(d, y_n + BL)"),
        formula_cita_id="EG2013.208.09",
        sustitucion=sust + (
            _m("e", e, "m", "espesor del revestimiento (num. 4.1.2.1 e)"
               if revestido else "sin revestir"),
            _m("V_canal", V_canal, "m3", "seccion del canal bajo el "
               "terreno"),
            _m("A_rev", A_rev, "m2", "area revestida hasta y_n + BL")),
        resultado=_m("V", V, "m3", f"partida {codigo}"),
        veredicto=_sin_veredicto("metrado: no se contrasta"),
        citas_textuales=("EG2013.208.09", "EG2013.208.01"),
        nota_del_proyecto=(
            "El canal se mide como obra de encauzamiento (208.01), en "
            "volumen geometrico entre el fondo y el terreno del perfil "
            "declarado (208.09). " + NOTA_SIN_DESPERDICIO))
    renglones = [RenglonDeMetrado(
        rubro=RUBRO_CANAL, elemento=f"corte del canal de {extremo}",
        partida=codigo, descripcion=texto, unidad=UNIDAD_M3, cantidad=V,
        paso=p_corte, avisos=avisos,
        desglose=(("seccion del canal (m3)", V_canal),
                  ("sobrecorte del revestimiento (m3)", V_rev)))]
    if bordos is not None:
        codigo, texto = PARTIDA_TERRAPLEN_EG2013
        p_bordo = paso(
            "F11.CANAL", codigo=CODIGO_CANAL_BORDOS[extremo],
            que=f"Metrado de los bordos del canal de {extremo}",
            formula="V = ∫ [2·(c·h + (z + z_e)/2·h²) + lecho] ds;  "
                    "h = max(H - d, 0)",
            formula_cita_id="EG2013.208.05",
            sustitucion=sust + (
                _m("H", H_bordo, "m", "coronacion sobre el fondo, "
                   "declarada"),
                _m("c", bordos.ancho_corona_m, "m", "corona declarada"),
                _m("z_e", bordos.talud_exterior_HV, "H:V", "talud exterior "
                   "declarado")),
            resultado=_m("V", V_bordos, "m3", f"partida {codigo}, "
                         "compactado en su posicion final"),
            veredicto=_sin_veredicto("metrado: no se contrasta"),
            citas_textuales=("EG2013.208.05", "EG2013.205.14"),
            nota_del_proyecto=(
                "Los dos bordos se conforman con el corte del canal (208.05 "
                "remite a la Seccion 205); lo que falte viene de prestamo "
                "lateral, que 205.14 paga en la misma partida. «Lecho» es el "
                "relleno bajo el fondo donde este queda sobre el terreno."))
        renglones.append(RenglonDeMetrado(
            rubro=RUBRO_CANAL, elemento=f"bordos del canal de {extremo}",
            partida=codigo, descripcion=texto, unidad=UNIDAD_M3,
            cantidad=V_bordos, paso=p_bordo,
            desglose=(("del corte del canal (m3)", min(V, V_bordos)),
                      ("de prestamo lateral (m3)",
                       max(0.0, V_bordos - V)))))
    codigo, texto = PARTIDA_DME_EG2013
    V_dme = max(0.0, V - V_bordos)
    p_dme = paso(
        "F11.CANAL", codigo=CODIGO_CANAL_DME[extremo],
        que=f"Metrado del deposito del material excedente del canal de "
            f"{extremo}",
        formula="V_DME = V_corte" if bordos is None else
                "V_DME = max(V_corte - V_bordos, 0)",
        formula_cita_id="EG2013.209.04",
        sustitucion=(_m("V_corte", V, "m3", f"paso "
                        f"{CODIGO_CANAL_CORTE[extremo]}"),)
        + (() if bordos is None else (
            _m("V_bordos", V_bordos, "m3",
               f"paso {CODIGO_CANAL_BORDOS[extremo]}"),)),
        resultado=_m("V_DME", V_dme, "m3", f"partida {codigo}"),
        veredicto=_sin_veredicto("metrado: no se contrasta"),
        citas_textuales=("EG2013.209.04", "EG2013.208.05"),
        nota_del_proyecto=(
            ("Todo el corte va al DME: el reuso en el lecho o en las riberas "
             "que 208.05 permite con autorizacion del Supervisor no se "
             "supone. " if bordos is None else
             "El corte conforma primero los bordos del canal y solo el "
             "sobrante va al DME (208.05, con autorizacion del Supervisor). ")
            + "Sin esponjamiento; el transporte es de la Seccion 700 "
            "(209.05) y no se mide aqui."))
    renglones.append(RenglonDeMetrado(
        rubro=RUBRO_CANAL, elemento=f"DME del canal de {extremo}",
        partida=codigo, descripcion=texto, unidad=UNIDAD_M3, cantidad=V_dme,
        paso=p_dme))
    if revestido:
        codigo, texto = PARTIDA_CUNETA_REVESTIDA_EG2013
        p_rev = paso(
            "F11.CANAL", codigo=CODIGO_CANAL_REVESTIMIENTO[extremo],
            que=f"Metrado del revestimiento del canal de {extremo}",
            formula="L_rev = L ;  A_rev = ∫ (b + 2·h·(1 + z²)^0.5) ds ;  "
                    "V_concreto = e·A_rev",
            formula_cita_id="EG2013.510.09",
            sustitucion=(_m("L", L, "m", "longitud del canal"),
                         _m("h", h_rev, "m", "y_n + BL (MC_canales)"),
                         _m("e", e, "m", "num. 4.1.2.1 e) del MC-HHD"),
                         _m("A_rev", A_rev, "m2", "area revestida")),
            resultado=_m("L_rev", L, "m", f"partida {codigo}"),
            veredicto=_sin_veredicto("metrado: no se contrasta"),
            citas_textuales=("EG2013.510.09", "MC_HHD.4.1.2.1e"),
            nota_del_proyecto=(
                "POR ANALOGIA: el canal revestido se mide como una cuneta "
                "revestida de concreto, en metros (510.09, al decimo de "
                "metro en obra). El area y el volumen del revestimiento van "
                "en el desglose para armar el precio unitario."))
        renglones.append(RenglonDeMetrado(
            rubro=RUBRO_CANAL, elemento=f"revestimiento del canal de "
                                        f"{extremo}",
            partida=codigo, descripcion=texto, unidad=UNIDAD_M, cantidad=L,
            paso=p_rev,
            desglose=(("area revestida (m2)", A_rev),
                      ("concreto del revestimiento (m3)", V_rev))))
    if resultado.rapida is not None:
        renglones.extend(renglones_rapida(resultado, armado_rapida))
    return tuple(renglones)


def renglones_rapida(resultado, armado) -> Tuple[RenglonDeMetrado, ...]:
    """
    --- aud3 (cierre) --- El metrado de la rapida con bloques en que termina
    el canal de salida (`ResultadoCanal.rapida`), con W = B + 2·e:

        losa       e·W·(L_emb + L_losa)
        muros      2·e·(h_emb·L_emb + h_m·L_losa)
        pantalla   e·(A_canal(h_emb) - W·h_emb) + e·c·(b + 2·z·h_emb)
        pie        e·c·(W + 2·h_m)
        bloques    filas·(B/2)·H·(tope + H/4)

    La pantalla cierra el canal trapecial a los dos lados de la embocadura,
    con su dentellon; el dentellon del pie sigue bajo las dos franjas de
    enrocado. El acero, `armado`, es el minimo de retraccion y temperatura
    (`M9.armado_minimo_de_losa`) en las dos caras y las dos direcciones. La excavacion va de la cara inferior
    de la losa al terreno declarado, con caras verticales (501.04), mas los
    dentellones, la losa de la embocadura y la caja del enrocado.
    """
    rr, canal = resultado.rapida, resultado.canal
    r = rr.rapida
    e, B, c = r.espesor_concreto_m, r.ancho_m, r.profundidad_dentellon_m
    b, z = canal.ancho_fondo_m, canal.talud_HV
    W = B + 2 * e
    h_emb, h_m = rr.altura_muro_embocadura_m, rr.altura_muro_m
    L_emb, L_losa = rr.longitud_embocadura_m, rr.longitud_losa_m
    ancho_pantalla = max(b + 2 * z * h_emb, W)
    ancho_pie = W + 2 * h_m
    V_losa = e * W * (L_emb + L_losa)
    V_muros = 2 * e * (h_emb * L_emb + h_m * L_losa)
    V_pantalla = (e * max(0.0, b * h_emb + z * h_emb ** 2 - W * h_emb)
                  + e * c * ancho_pantalla)
    V_pie = e * c * ancho_pie
    H = rr.altura_bloque_m
    V_bloques = (rr.n_filas * B / 2 * H
                 * (rr.tope_bloque_m + HEC14_RAPIDA_BLOQUE_TALUD_EN_H * H / 2))
    V_c = V_losa + V_muros + V_pantalla + V_pie + V_bloques
    pc, fc, sin_contraste = concreto_de_la_losa()
    sust = (
        _m("B / W", f"{B:.3f} / {W:.3f}", "m", "ancho libre y con los muros"),
        _m("e / c", f"{e:.3f} / {c:.3f}", "m", "espesor y dentellones, "
           "declarados"),
        _m("L_emb / h_emb", f"{L_emb:.3f} / {h_emb:.3f}", "m", "embocadura, "
           "paso 7K.2"),
        _m("L_losa / h_m", f"{L_losa:.3f} / {h_m:.3f}", "m", "losa sobre el "
           "talud y sus muros, paso 7K.2"))
    p_c = paso(
        "F11.CONCRETO", codigo=CODIGO_RAPIDA_CONCRETO,
        que="Metrado del concreto de la rapida con bloques",
        formula="V = e·W·(L_emb + L_losa) + 2·e·(h_emb·L_emb + h_m·L_losa) + "
                "pantalla + pie + filas·(B/2)·H·(tope + H/4)",
        formula_cita_id="EG2013.503.12",
        sustitucion=sust + (
            _m("filas", rr.n_filas, "", f"de bloques de {H:.2f} m de alto y "
               f"{rr.tope_bloque_m:.3f} m de tope (Figura 7.9 de HEC-14): la "
               "mitad del ancho de cada fila"),
            _m("f'c", fc, "MPa", f"'{CRITERIO_CLASE_LOSA}' [A], el de la "
               f"losa de entrega: {pc.rotulo}")),
        resultado=_m("V", V_c, "m3", pc.rotulo),
        veredicto=_sin_veredicto("metrado: no se contrasta"),
        citas_textuales=("EG2013.503.12", "EG2013.503.04#T503_07",
                         "E060.T4.4", "E060.T4.2"),
        nota_del_proyecto=NOTA_SIN_DESPERDICIO)
    renglones = [RenglonDeMetrado(
        rubro=RUBRO_CANAL, elemento="rapida con bloques del canal de salida",
        partida=pc.partida, descripcion=pc.descripcion,
        etiqueta_partida=pc.etiqueta, unidad=UNIDAD_M3, cantidad=V_c,
        paso=p_c, avisos=tuple(f"rapida con bloques: {a}"
                               for a in (sin_contraste,) if a),
        desglose=(("losa", V_losa), ("muros", V_muros),
                  ("pantalla y dentellon de la embocadura", V_pantalla),
                  ("dentellon del pie", V_pie), ("bloques", V_bloques)))]

    if armado is None:
        raise DatoFaltanteError(
            "acero de la rapida con bloques", detalle="falta el armado "
            "minimo de su losa (`M9.armado_minimo_de_losa`)")
    w = _exigir_barra(armado.barra, "rapida con bloques", "")
    A_caras = 2 * (V_c - V_bloques) / e
    i = ca.valor(CRITERIO_INCREMENTO_ACERO)
    P = (1 + i) * A_caras * 2 / armado.barra.espaciamiento * w
    codigo, texto = PARTIDA_ACERO_EG2013
    p_a = paso(
        "F11.ACERO", codigo=CODIGO_RAPIDA_ACERO,
        que="Metrado del acero de la rapida con bloques",
        formula="P = (1 + i)·A_caras·2·w/s",
        formula_cita_id="EG2013.504.10",
        sustitucion=(
            _m("A_caras", A_caras, "m2", "las dos caras de losa, muros, "
               "pantalla y dentellones: 2·V/e"),
            _m("barra", armado.barra.texto, "", f"{armado.gobierna}; dos "
               "direcciones"),
            _m("w", w, "kg/m", "peso de la barra"),
            _m("i", i, "", f"'{CRITERIO_INCREMENTO_ACERO}' [A]: anclajes, "
               "ganchos y empalmes, y el anclaje de los bloques")),
        resultado=_m("P", P, "kg", f"partida {codigo}"),
        veredicto=_sin_veredicto("metrado: no se contrasta"),
        citas_textuales=("EG2013.504.10", CITA_PESO_BARRA_EG2013,
                         "AASHTO_LRFD_9.5.10.6#TEMPERATURA"),
        nota_del_proyecto=(
            f"Los muros retienen {h_m:.2f} m de tierra: los gobierna el "
            "minimo de retraccion y temperatura. " + NOTA_SIN_DESPERDICIO))
    renglones.append(RenglonDeMetrado(
        rubro=RUBRO_CANAL, elemento="acero de la rapida con bloques",
        partida=codigo, descripcion=texto, unidad=UNIDAD_KG, cantidad=P,
        paso=p_a))

    # La excavacion y la piedra junto a los muros.
    z_r = r.talud_HV
    bajo_la_losa = e * math.sqrt(1 + z_r ** 2) / z_r   # vertical

    def terreno(s: float) -> float:
        for (s0, t0), (s1, t1) in zip(r.perfil_terreno, r.perfil_terreno[1:]):
            if s <= s1:
                return t0 + (t1 - t0) * (s - s0) / (s1 - s0)
        return r.perfil_terreno[-1][1]

    L = rr.longitud_planta_m
    estaciones = [s for s, _t in r.perfil_terreno
                  if s < L - TOL_UMBRAL_NORMATIVO] + [L]
    fondo = [(s, rr.cota_cresta_msnm - s / z_r - bajo_la_losa)
             for s in estaciones]
    V_corte = integral_por_tramos(
        [(s, terreno(s) - f) for s, f in fondo], lambda d: W * max(d, 0.0),
        cortes=(0.0,))
    V_corte_agua = integral_por_tramos(
        [(s, min(terreno(s), r.cota_entrega_msnm) - f) for s, f in fondo],
        lambda d: W * max(d, 0.0), cortes=(0.0,))
    A_enr, e_enr = rr.area_enrocado_m2, rr.espesor_enrocado_m
    V_enr = A_enr * e_enr
    caida = rr.cota_cresta_msnm - rr.cota_pie_msnm
    f_agua = (r.cota_entrega_msnm - rr.cota_pie_msnm) / caida
    V_resto = e * c * ancho_pantalla + e * W * L_emb
    V = V_corte + V_resto + V_pie + V_enr
    V_agua = V_corte_agua + V_pie + f_agua * V_enr
    p_e = paso(
        "F11.EXCAVACION", codigo=CODIGO_RAPIDA_EXCAVACION,
        que="Metrado de la excavacion de la rapida con bloques",
        formula="V = ∫ W·max(terreno - cara inferior de la losa, 0) ds + "
                "dentellones + e·W·L_emb + A_enr·e_enr",
        formula_cita_id="EG2013.501.09",
        sustitucion=sust + (
            _m("corte", V_corte, "m3", f"en los {L:.2f} m de planta, contra "
               "el perfil declarado"),
            _m("dentellones", V_resto + V_pie, "m3", "los dos dentellones y "
               "la losa de la embocadura"),
            _m("caja", V_enr, "m3", "la del enrocado: A_enr·e_enr")),
        resultado=_m("V", V, "m3", f"de ellos {V_agua:.3f} m3 bajo la cota "
                     f"de entrega ({r.cota_entrega_msnm:.2f} msnm)"),
        veredicto=_sin_veredicto("metrado: no se contrasta"),
        citas_textuales=("EG2013.501.09", "EG2013.501.01#CLASES",
                         "EG2013.501.04#CARAS"),
        nota_del_proyecto=(
            "Bajo agua es lo que queda bajo el nivel del receptor; la "
            "ataguia y el bombeo van en el precio de la partida. En su "
            "posicion original: sin esponjamiento."))
    renglones.extend(_renglones_por_agua(
        punto=None, en_roca=canal.material_corte in MATERIALES_EN_ROCA,
        elemento="rapida con bloques", V=V, V_agua=V_agua, paso_=p_e))
    d_min, d_max = HEC14_RAPIDA_PIEDRA_M
    p_r = paso(
        "F11.ENROCADO", codigo=CODIGO_RAPIDA_ENROCADO,
        que="Metrado del enrocado junto a los muros de la rapida",
        formula="V = 2·h_m·(L_losa + h_m)·e_enr",
        formula_cita_id="HEC14.7.3#FILAS",
        sustitucion=sust + (
            _m("e_enr", e_enr, "m", "D100 de 12 in, mas 50 % por colocarse "
               "bajo agua (HEC-11 4.3)"),
            _m("A_enr", A_enr, "m2", "dos franjas del ancho del muro, de la "
               "cresta al pie, y su remate")),
        resultado=_m("V", V_enr, "m3", "partida especial del proyecto"),
        veredicto=_sin_veredicto("metrado: no se contrasta"),
        citas_textuales=("HEC14.7.3#FILAS", "HEC11.4.3#D100",
                         "HEC11.4.3#BAJO_AGUA", "EG2013.603.10"),
        nota_del_proyecto=SIN_PARTIDA_ENROCADO_SALIDA_EG2013)
    renglones.append(RenglonDeMetrado(
        rubro=RUBRO_CANAL, elemento="enrocado de los muros de la rapida",
        partida="", descripcion=(
            f"Enrocado de {d_min:.2f} a {d_max:.2f} m junto a la rapida "
            "(partida especial)"),
        unidad=UNIDAD_M3, cantidad=V_enr, paso=p_r,
        etiqueta_partida=PARTIDA_ESPECIAL,
        desglose=(("area (m2)", A_enr), ("espesor (m)", e_enr))))
    codigo, texto = PARTIDA_GEOTEXTIL_EG2013
    renglones.append(RenglonDeMetrado(
        rubro=RUBRO_CANAL, elemento="geotextil bajo el enrocado de la rapida",
        partida=codigo, descripcion=f"{texto} ({GEOTEXTIL_EROSION_CLASE})",
        unidad=UNIDAD_M2, cantidad=A_enr, paso=paso(
            "F11.ENROCADO", codigo=CODIGO_RAPIDA_ENROCADO,
            que="Metrado del geotextil bajo el enrocado de la rapida",
            formula="A = A_enr", formula_cita_id="EG2013.511.13",
            sustitucion=sust,
            resultado=_m("A", A_enr, "m2", f"partida {codigo}, traslapes "
                         "incluidos en la medida"),
            veredicto=_sin_veredicto("metrado: no se contrasta"),
            citas_textuales=("EG2013.511.13",))))
    return tuple(renglones)


# ===========================================================================
# --- losas de aproximacion (M8b) --- El concreto y el acero de las losas de
# aproximacion y el acero de las vigas de borde de la losa portante
# ===========================================================================
ETAPA_METRADO_LOSA_PORTANTE = ("metrado de las losas de aproximacion y de las "
                               "vigas de borde de la losa portante (EG-2013 "
                               "503 y 504)")
# 11.13 y no 11.9 (#61): 11.9 a 11.12 son del cierre C2 (relleno, cama,
# reemplazo y revestimiento de la entrada).
CODIGO_LOSA_APROXIMACION = "11.13"


def _barra_del_portico_en_la_losa_superior(portico, cara: str):
    """La barra con MAS acero por metro que el portico pone en la cara `cara`
    de la losa superior (sus armados y, si no se tracciona, su minimo)."""
    from src.modulos import M8_estructural as M8
    candidatas = [a.barra for a in portico.armados
                  if a.clave.startswith(M8.MIEMBRO_LOSA_SUPERIOR)
                  and a.clave.endswith("." + cara) and a.barra is not None]
    candidatas += [f.barra for f in portico.minimos
                   if f.posicion.startswith(M8.MIEMBRO_LOSA_SUPERIOR)
                   and f.posicion.split(":", 1)[0].endswith("." + cara)
                   and f.barra is not None]
    return max(candidatas, key=lambda b: b.As_provisto, default=None)


def _exigir_barra(barra, donde: str, id_punto: str):
    if barra is None:
        raise DatoFaltanteError(
            "barra del armado", id_punto=id_punto,
            detalle=f"{donde}: sin barra del catalogo no hay peso que medir "
                    "(504.10)")
    if barra.designacion not in PESO_BARRA_KG_M_EG2013:
        raise DatoInvalidoError(
            "barra del armado", valor=barra.designacion, id_punto=id_punto,
            motivo="la Tabla 504-01 del EG-2013 no tiene esa barra")
    return PESO_BARRA_KG_M_EG2013[barra.designacion]


def renglones_losa_portante(*, losa_portante, portico
                            ) -> Tuple[RenglonDeMetrado, ...]:
    """
    --- losas de aproximacion (M8b) --- El concreto (503.12) de las dos
    losas de aproximacion y su acero (504.10), y el acero de las dos vigas
    de borde, el que su armado pide DE MAS sobre el del portico en la franja
    (la viga es la franja de la losa superior con su canto: no lleva
    concreto propio):

        V = n_losas · longitud · W · t
        P_losa = (1 + i) · n_losas · Σ (ancho/s) · largo · w
        P_viga = (1 + i) · n_vigas · Σ_caras max(0, b_e/s_v · w_v
                                             - b_e/s_p · w_p) · largo

    con la barra que el armado propone en cada cara (la cara inferior en la
    direccion del trafico; la distribucion en el fondo y el minimo arriba en
    las dos direcciones), el largo de cada barra entre recubrimientos y el
    incremento i de 'incremento_acero_por_despiece' [A]. --- auditoria Fable
    09/12 (M-10) --- Los estribos de las dos vigas de borde de cada losa
    (`DisenoLosaAproximacion.borde`) suman su peso al acero de la losa, y
    tambien lo que su barra principal, si no es la de la losa, pesa de mas:

        P_estribos = (1 + i) · n_losas · 2 · (largo/s + 1) · w
                     · [ramas (t - 2 rec) + 2 (b_e - 2 rec)]
    """
    d = losa_portante
    lo = d.losa
    n = d.n_losas
    id_punto = d.id_punto
    V = n * lo.longitud_m * lo.ancho_m * lo.espesor_m
    pc = partida_del_concreto(d.fc_mpa, None, "losas de aproximacion",
                              "las losas no se armaron")
    p_c = paso(
        "F11.CONCRETO", codigo=f"{CODIGO_LOSA_APROXIMACION}.c",
        que="Metrado del concreto de las losas de aproximacion",
        formula="V = n_losas · longitud · W · t",
        formula_cita_id="EG2013.503.12",
        sustitucion=(
            _m("n_losas", n, "", "una a cada lado de la obra"),
            _m("longitud / W / t", f"{lo.longitud_m:.3f} / "
               f"{lo.ancho_m:.3f} / {lo.espesor_m:.3f}", "m",
               "losa de aproximacion (Fase 8)"),
            _m("f'c", d.fc_mpa, "MPa", "con el que se armo")),
        resultado=_m("V", V, "m3", pc.rotulo_con_tabla),
        veredicto=_sin_veredicto("metrado: no se contrasta"),
        citas_textuales=("EG2013.503.12", "EG2013.503.04#T503_07"),
        nota_del_proyecto=("La viga de borde es la franja de la losa "
                           "superior del marco con su canto y no suma "
                           "concreto. " + NOTA_SIN_DESPERDICIO))
    renglones = [RenglonDeMetrado(
        rubro=RUBRO_CONCRETO, elemento="losas de aproximacion",
        partida=pc.partida, descripcion=pc.descripcion,
        etiqueta_partida=pc.etiqueta, unidad=UNIDAD_M3, cantidad=V,
        paso=p_c, avisos=(pc.aviso,) if pc.aviso else (),
        desglose=(("losas de aproximacion", V),))]
    i = ca.valor(CRITERIO_INCREMENTO_ACERO)
    codigo_a, texto = PARTIDA_ACERO_EG2013
    rec = lo.armado.recubrimiento_mm / MILIMETROS_POR_METRO
    L_b, W_b = lo.longitud_m - 2 * rec, lo.ancho_m - 2 * rec
    filas = (
        ("cara inferior, direccion del trafico", lo.armado.barra,
         lo.ancho_m, L_b),
        ("fondo, direccion del ancho (distribucion)", lo.distribucion.barra,
         lo.longitud_m, W_b),
        ("cara superior, direccion del trafico", lo.temperatura.barra,
         lo.ancho_m, L_b),
        ("cara superior, direccion del ancho", lo.temperatura.barra,
         lo.longitud_m, W_b))
    por_barra: Dict[str, float] = OrderedDict()
    sust = []
    for donde, b, ancho, largo in filas:
        w = _exigir_barra(b, f"losa de aproximacion, {donde}", id_punto)
        peso = n * (ancho / b.espaciamiento) * largo * w
        clave = f"Ø {b.designacion}\""
        por_barra[clave] = por_barra.get(clave, 0.0) + peso
        sust.append(_m(donde, peso, "kg",
                       f"{b.texto}: {n}·({ancho:.3f}/{b.espaciamiento:.3f})"
                       f"·{largo:.3f}·{w:.2f} kg/m"))
    borde = lo.borde
    b_b = None if borde is None else borde.barra_principal
    if b_b is not None and b_b != lo.armado.barra:
        w_b = _exigir_barra(b_b, "viga de borde de la losa", id_punto)
        w_l = _exigir_barra(lo.armado.barra, "losa de aproximacion",
                            id_punto)
        peso = n * 2 * borde.ancho_m * L_b * max(
            0.0, w_b / b_b.espaciamiento
            - w_l / lo.armado.barra.espaciamiento)
        clave = f"Ø {b_b.designacion}\""
        por_barra[clave] = por_barra.get(clave, 0.0) + peso
        sust.append(_m("acero principal de las vigas de borde de las losas",
                       peso, "kg", f"{b_b.texto} en lugar de "
                       f"{lo.armado.barra.texto}: solo lo que pide de mas, "
                       f"{n} losas·2 bordes·{borde.ancho_m:.3f} m"))
    if borde is not None and borde.espaciamiento_m is not None:
        if borde.barra not in PESO_BARRA_KG_M_EG2013:
            raise DatoInvalidoError(
                "estribo de la viga de borde", valor=borde.barra,
                id_punto=id_punto,
                motivo="la Tabla 504-01 del EG-2013 no tiene esa barra")
        w_e = PESO_BARRA_KG_M_EG2013[borde.barra]
        n_e = math.floor(L_b / borde.espaciamiento_m
                         + TOL_UMBRAL_NORMATIVO) + 1
        largo_e = (borde.ramas * (lo.espesor_m - 2 * rec)
                   + 2 * (borde.ancho_m - 2 * rec))
        peso = n * 2 * n_e * largo_e * w_e
        clave = f"Ø {borde.barra}\""
        por_barra[clave] = por_barra.get(clave, 0.0) + peso
        sust.append(_m("estribos de las vigas de borde de las losas", peso,
                       "kg", f"{borde.estribos}: {n} losas·2 bordes·{n_e} "
                       f"estribos·{largo_e:.3f} m·{w_e:.2f} kg/m"))
    viga = d.viga_borde
    if viga is not None:
        rec_v = (viga.armado_positivo.recubrimiento_mm
                 / MILIMETROS_POR_METRO)
        largo_v = viga.largo_m - 2 * rec_v
        for donde, armado, cara in (
                ("viga de borde, cara inferior", viga.armado_positivo,
                 "interior"),
                ("viga de borde, cara superior", viga.armado_negativo,
                 "exterior")):
            b_v = armado.barra
            w_v = _exigir_barra(b_v, donde, id_punto)
            b_p = _barra_del_portico_en_la_losa_superior(portico, cara)
            w_p = (0.0 if b_p is None else
                   _exigir_barra(b_p, f"portico, losa superior {cara}",
                                 id_punto))
            kg_m_v = viga.ancho_m / b_v.espaciamiento * w_v
            kg_m_p = (0.0 if b_p is None
                      else viga.ancho_m / b_p.espaciamiento * w_p)
            peso = d.n_vigas_borde * max(0.0, kg_m_v - kg_m_p) * largo_v
            clave = f"Ø {b_v.designacion}\""
            por_barra[clave] = por_barra.get(clave, 0.0) + peso
            sust.append(_m(
                donde, peso, "kg",
                f"{b_v.texto} en lugar de "
                f"{b_p.texto if b_p is not None else 'nada'} del portico: "
                f"{d.n_vigas_borde}·max(0, {kg_m_v:.2f} - {kg_m_p:.2f})"
                f"·{largo_v:.3f}"))
    neto = sum(por_barra.values())
    P = (1 + i) * neto
    p_a = paso(
        "F11.ACERO", codigo=f"{CODIGO_LOSA_APROXIMACION}.a",
        que=("Metrado del acero de las losas de aproximacion y de las vigas "
             "de borde"),
        formula=("P = (1 + i)·[n_losas Σ (ancho/s)·largo·w + n_vigas Σ "
                 "max(0, b_e/s_v·w_v - b_e/s_p·w_p)·largo]"),
        formula_cita_id="EG2013.504.10",
        sustitucion=tuple(sust) + (
            _m("Σ", neto, "kg", "peso de las barras"),
            _m("i", i, "", f"'{CRITERIO_INCREMENTO_ACERO}' [A]: anclajes, "
               "ganchos y empalmes del despiece")),
        resultado=_m("P", P, "kg", f"partida {codigo_a}"),
        veredicto=_sin_veredicto("metrado: no se contrasta"),
        citas_textuales=("EG2013.504.10", CITA_PESO_BARRA_EG2013),
        nota_del_proyecto=(
            "Cada barra mide su largo entre recubrimientos. La viga de borde "
            "reemplaza en su franja la barra del portico de la misma cara de "
            "la losa superior, que el metrado del portico ya cuenta en todo "
            "el barril: aqui va solo lo que la viga pide de mas. "
            + NOTA_SIN_DESPERDICIO))
    renglones.append(RenglonDeMetrado(
        rubro=RUBRO_ACERO, elemento="losas de aproximacion y vigas de borde",
        partida=codigo_a,
        descripcion=(f"{texto} (fy = {d.fy_mpa:.0f} MPa)"
                     if d.fy_mpa else texto),
        unidad=UNIDAD_KG, cantidad=P, paso=p_a,
        desglose=tuple((k, (1 + i) * v) for k, v in por_barra.items())))
    return tuple(renglones)
