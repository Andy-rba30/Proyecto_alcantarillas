"""
src/servicio.py
===============
El SERVICIO DE CALCULO del expediente: la orquestacion que hasta EXT-9 vivia
en `cli.py`, separada de sus adaptadores (JSON, texto y argparse, que siguen
en `cli.py`). Es la fase E01 del plan de evolucion, fundida con E02 y E03 y
apoyada en PC-08 (`src/` como paquete real) y en el contexto de corrida de
EXT-4.

    M0 -> M1 -> MD (M2/M3/M4/M5) -> M6 -> M7 -> M8 -> M9 -> M10

Que vive aqui y que no
----------------------
AQUI: el alcance de la corrida y lo que cada alcance difiere
(`MODULOS_DIFERIDOS_POR_ALCANCE`, `VERIFICACIONES_DIFERIDAS_POR_ALCANCE`), las
familias que usan cada dato externo (`FAMILIAS_QUE_USAN`), la carga de datos
externos (`cargar_datos_externos`, `DatosExternos`, `CLAVES_EXTERNAS`), las
estructuras del informe (`InformePunto`, `InformeCabezal`, `Informe`,
`ResumenDeCorrida`, `DatoDeclarado`), la ejecucion de una etapa (`_etapa`,
`_bloqueo`), las fases (`_fase_2` ... `_fase_10`), el pipeline de un punto y
del proyecto (`correr_punto`, `correr_cabezal`, `correr`) y la foto del estado
con que corrio (`capturar_contexto`).

EN `cli.py`: el volcado a JSON (`informe_json`), el volcado a texto
(`volcar`), la plantilla por alcance, la sesion serializada, `--declarar`, el
`argparse` y `main`. La CLI importa de aqui; este modulo NO importa `cli`,
`gui`, `argparse` ni Tk, y un test lo fija en un proceso limpio: importar y
ejecutar el servicio no inicia la CLI ni la GUI.

Por que se separo
-----------------
Tres consumidores de `src/` --- `anticipo.py` (2 atributos), `ayuda_entrada.py`
(5) e `indice_formulas.py` (2) --- importaban `cli` desde DENTRO de sus
funciones para leer datos de la corrida (que difiere cada alcance, las claves
externas, la corrida de referencia): un modulo de `src/` que importa la capa
de arriba, en diferido para no arrastrar el pipeline al cargar. Con el
servicio en `src/`, los tres importan hacia abajo y sin diferir. Y la
equivalencia por las dos puertas --- las mismas entradas por el servicio y por
`cli.main` dan el mismo informe y el mismo contexto --- esta MEDIDA en
`tests/test_ext9_paquete_servicio.py`, no afirmada.

Lo que `cli.py` conserva como REEXPORTACION son los nombres que `gui/app.py`
lee de `cli` y los privados que la suite lee de `cli` (`_verificador_perfil`,
`_etapa`, `_numero_externo`, `_fase_*`, `_bloqueo`, ...): son el MISMO objeto
que el de aqui, no una copia, y se retiran solo cuando los archivos de tests
que los leen migren al servicio (ficha EXT-9-01 de
`docs/decisiones_diferidas.md`).

Datos que NO estan en el CSV
----------------------------
Las dos clases de clave (magnitudes que no son columna, y columnas que una
familia deja vacias por tablero), con lo que cada una significa, estan en el
docstring de `cli.py`, que es donde el proyectista las lee al pedir `--help`;
la lista que no envejece es `CLAVES_EXTERNAS`, de aqui.

Que hace con un criterio pendiente
----------------------------------
Lo registra como bloqueo de la etapa donde salto --- con clave, concepto y
fuente ---, sigue con las etapas que no dependen de el, y el informe los
agrupa aparte (Sec. 0.7). Nunca sustituye por un defecto ni convierte el
vacio en un incumplimiento. Solo se atrapa `ErrorProyecto`: un fallo de
programa se propaga con su traza.
"""

from __future__ import annotations

import copy
import json
import math
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from src import criterios_adoptados as ca
from src import datos_sitio as ds
from src import declaracion as _declaracion
from src.constantes_normativas import (H_O_HW_SOBRE_D_MIN,
                                       NIVELES_DE_ABRASION, RECUBRIMIENTO)
# --- T-8 --- las filas y columnas de la Tabla Nº 11 y el techo de un
# porcentaje: con ellos se valida en la PUERTA lo que el punto declara.
from src.dominios import PORCENTAJE_POR_UNIDAD
from src.constantes_normativas import (REGIMENES_DE_FLUJO_T11,
                                       V_MAX_NO_REVESTIDOS)
from src.dominios import (ALTURA_RECEPTOR_MAX_FISICA_M, N_MANNING_MAX_FISICO,
                          PH_MAX_FISICO, PPM_MAX_FISICO, S_CAUCE_MAX)
from src.dominios import ANCHO_DERECHO_VIA_MAX_M                # --- T-7b ---
from src.modelos import ALCANCE_EXPEDIENTE as _ALCANCE_EXPEDIENTE
from src.modelos import ALCANCE_PERFIL as _ALCANCE_PERFIL
from src.modelos import (Bloqueo, CaudalDeDiseno, Clasificacion,
                         CompatibilidadGeometrica,
                         ContextoCorrida, CriterioPendienteError, DatoEfectivoDeSitio,
                         EntradaHidrologica,
                         DatoFaltanteError, DatoInvalidoError,
                         DictamenDurabilidad,
                         DisenoNoFactibleError, ENSAYOS_DE_DURABILIDAD,
                         EnsayosDurabilidad, ErrorProyecto, Espaciamiento,
                         EMBOCADURAS_DE_OBRA, EMBOCADURA_MITERED,
                         MOTIVO_METODO_NO_EVALUABLE_CABEZAL,
                         Familia, MetodoNoEvaluableError, OpcionesDeObra, PerfilVia,
                         CajaEntrada, ALIMENTACIONES_CAJA,
                         OrigenDeCotaDeEntrada, ORIGENES_COTA_DEL_CSV,
                         LosaArriostrante,
                         PasoDiseno,
                         ProteccionSalida, PuntoCritico, ResultadoPunto,
                         MaterialLecho, ProteccionEntrada, SocavacionSalida,
                         MEDIDAS_CONTRA_LA_HOYA,
                         TIPO_LECHO_COHESIVO, TIPO_LECHO_NO_COHESIVO,
                         TIPOS_DE_LECHO,
                         AVISO_SIN_ACCESO_DE_MANTENIMIENTO,
                         FormaSeccion, ResultadoEstructural, SeccionReceptor,
                         TipoDeBloqueo, TWDeterminado, Verificacion)
from src.modelos import EstadoDeVerificacion, TipoDeVeredicto
from src.modelos import (CotaDeEntrada, LongitudConducto,      # --- T-6 ---
                         OrigenPendiente, PendienteAdoptada)
from src.modelos import (ORIGEN_CAUDAL_CALCULADO,               # --- T-9 ---
                         TramoDeAlivio)
from src.modelos import (AporteDelAlivio,             # --- T-9 (correcciones) ---
                         ExtremoDeTramo)
from src.modelos import LADO_MAYOR, LADO_MENOR   # --- Fase 10 con bordillo ---
from src.modelos import (ALMACENAMIENTO_TRANSITO,     # --- almacenamiento ---
                         CLAVE_CURVA_COTA_VOLUMEN)
from src.modelos import CLAVE_PROCEDENCIA_CAUDAL  # --- cierre de condiciones ---
from src.dominios import METROS_POR_KM           # --- Fase 10 con bordillo ---
from src.modelos import ObstaculoAnticipado                    # --- VE-4b ---
from src.modelos import (FilaCompatibilidadRasante,   # --- VE-5 met ---
                         MetradoDelPunto, TipoDeBloqueo as _TipoDeBloqueo)
from src.modulos.M0_carga import (COLUMNA_CAUDAL,
                                  FAMILIAS_CON_CAUDAL_HIDROLOGICO,
                                  cargar_puntos, cargar_puntos_de_bytes,
                                  leer_bytes)
# --- T-1 --- La Fase 1-bis. Este es el UNICO modulo que importa
# `MH_hidrologia`: el caudal calculado entra al pipeline como `Q_m3s` del
# punto de calculo, igual que el declarado, y ningun modulo de M1 a M11 sabe
# de cual de los dos se trata salvo por `InformePunto.caudal`.
# --- EXT-8-07 --- `MH_hidrologia` y `M12_metrados` se cargan bajo demanda
# al primer acceso de atributo (`_ModuloPerezoso`), reduciendo el tiempo de
# `import cli` sin cambiar el contrato ni las guardias AST.
class _ModuloPerezoso:
    """Carga el modulo de calculo en el primer acceso a un atributo."""

    __slots__ = ("_cargador", "_modulo")

    def __init__(self, cargador: Callable[[], Any]) -> None:
        object.__setattr__(self, "_cargador", cargador)
        object.__setattr__(self, "_modulo", None)

    def _obtener(self) -> Any:
        mod = object.__getattribute__(self, "_modulo")
        if mod is None:
            mod = object.__getattribute__(self, "_cargador")()
            object.__setattr__(self, "_modulo", mod)
        return mod

    def __getattr__(self, nombre: str) -> Any:
        return getattr(self._obtener(), nombre)

    def __setattr__(self, nombre: str, valor: Any) -> None:
        setattr(self._obtener(), nombre, valor)

    def __delattr__(self, nombre: str) -> None:
        delattr(self._obtener(), nombre)

    def __dir__(self) -> List[str]:
        return dir(self._obtener())


def _cargar_mh() -> Any:
    from src.modulos import MH_hidrologia
    return MH_hidrologia


def _cargar_m12() -> Any:
    from src.modulos import M12_metrados
    return M12_metrados


MH: Any = _ModuloPerezoso(_cargar_mh)
M12: Any = _ModuloPerezoso(_cargar_m12)             # --- VE-5 met ---
# --- VE-5 (lote catlic) --- la Fase 0-bis: licuefaccion declarada del EMS.
from src.modulos import ML_licuefaccion as ML
from src.modulos.M1_clasificacion import clasificar, exigir_alcance
from src.modulos import M2_material as M2              # --- cierre C1 ---
from src.modulos.M2_material import (CRITERIO_BUSQUEDA_ALTERNATIVAS,
                                     CRITERIO_N_BARRILES_MAX,
                                     busqueda_activa,
                                     cabezal_de_la_embocadura,
                                     clave_del_canto, matriz_durabilidad,
                                     numero_de_barriles)
from src.modulos.M6_proteccion import (DATO_TW_MINIMO,
                                       avisos_de_transcripcion,
                                       exigir_proteccion_dentro_de_la_tabla,
                                       proteccion_entrada,
                                       proteccion_hasta_la_hoya,
                                       proteccion_salida, socavacion_salida,
                                       velocidad_del_cauce)
from src.modulos import M3_hidraulica as M3
from src.modulos import M4_control as M4                # --- T-7b --- (V8)
from src.tolerancias import TOL_UMBRAL_NORMATIVO        # --- T-7b ---
from src.modulos.M7_geometria import (aviso_de_pendiente,
                                      compatibilidad_geometrica,
                                      cota_salida,
                                      exigir_transversales_compatibles,
                                      longitud_conducto,
                                      longitud_del_conducto,
                                      pendiente_adoptada)
# `altura_relleno_sobre_clave` vive en M5 y no aqui: la comparten V7 -- que
# pesa ese relleno como EV -- y la Fase 8, que con el entra a la norma de
# producto. La resta estaba escrita en los dos sitios y la copia de la CLI
# iba SIN la guarda de cotas incoherentes (SIS-A-21). Es el mismo defecto de
# `cota_clave` (MAT-D4), que por eso tambien vive en M5. --- paso 3 --- La
# Fase 8 la pide por `alturas_relleno_del_perfil`, que con el perfil de la
# via da el minimo y el maximo a lo largo del conducto.
from src.modulos.M5_verificaciones import alturas_relleno_del_perfil
from src.modulos.M5_verificaciones import cota_de_entrada   # --- T-6 ---
from src.modulos.M5_verificaciones import CRITERIO_BORDE_LIBRE_CANAL
from src.modulos.M8_estructural import (CODIGOS_FASE_8,
                                        acero_longitudinal_del_marco,
                                        DIFERIDOS_QUE_EL_PORTICO_CIERRA,
                                        cama_apoyo_relleno_lateral,
                                        disenar_portico,
                                        exigir_canto_del_portico,
                                        exigir_distribucion_del_portico,
                                        seleccionar_clase_calibre,
                                        verificar_conducto_en_el_perfil)
from src.modulos import M8b_losa_aproximacion as M8b  # --- losas de aproximacion ---
from src.modulos.M9_cabezal import (ancho_del_conducto_en_la_caja,  # --- paso 4 ---
                                    disenar_caja_entrada)
from src.modulos.M9_cabezal import (aviso_ambiente_corrosivo,
                                    nota_excepcion_refuerzo_minimo,
                                    cadena_sismica,
                                    condicion_normativa_cabezal,
                                    cuantia_minima,
                                    recubrimiento_de_diseno)
# --- T-7a --- el cabezal POR PUNTO: la embocadura (perfil) y la geometria
# de la Fase 9 (expediente), con la puerta de su dato externo.
from src.modulos.M9_cabezal import (  # --- VE-6 ---
    CAMPO_DISTANCIA_BORDE_DEL_PUNTO, CAMPO_ORIENTACION_DEL_PUNTO,
    EXTREMOS as CAMPOS_EXTREMOS, validar_sobrecarga_del_punto)
from src.modulos.M9_cabezal import (  # --- VE-7 (lote A, A2) ---
    DATO_EMBOCADURA_CAJON_DEL_PUNTO, CRITERIO_DE_CAMPO_EMBOCADURA,
    NOTA_EMBOCADURA_DECLARADA_POR_PUNTO, validar_embocadura_cajon_del_punto,
    DATO_EMPUJE_SISMICO, validar_empuje_sismico_declarado,
    DATO_TALUD_DELANTE_DEL_PUNTO, validar_talud_delante_del_punto)
from src.modulos.M9_cabezal import (EMBOCADURA_CORTADA_AL_TALUD,
                                    cabezal_del_punto,
                                    embocadura_del_punto,
                                    filas_hds5_del_cajon,
                                    validar_cabezal_declarado,
                                    verificar_coherencia_embocadura_cajon)
# --- T-7b --- el ensamble de estabilidad del cabezal y la puerta del suelo.
from src.modulos.M9_cabezal import DIRECCIONES_CUANTIA_MURO  # --- VE-6 ---
from src.modulos.M9_cabezal.armado import armado_minimo_de_losa
from src.modulos.M9_cabezal import (ELEMENTOS_ARMADOS,  # --- T-7c ---
                                    TIPO_GRAVEDAD, armar_elemento,
                                    ensamblar_armado, integrar_armado,
                                    solicitaciones_de_resistencia,
                                    verificar_cabezal_ciclopeo)
from src.modulos.M9_cabezal import (CONDICIONES_DE_ESTABILIDAD,
                                    CRITERIO_DIMENSIONAMIENTO_ZAPATA,
                                    datos_del_cabezal_del_punto,
                                    dimensionar_peralte_por_armado,
                                    dimensionar_pantalla_por_armado,
                                    incorporar_pantalla,
                                    rotular_estabilidad_incompleta,
                                    dimensionar_zapata_por_estabilidad,
                                    ensamble_estabilidad,
                                    incorporar_dimensionado,
                                    incorporar_peralte,
                                    integrar_estabilidad,
                                    condicionar_por_licuefaccion,
                                    exigir_clase_de_exposicion,
                                    validar_estabilidad_global_declarada,
                                    validar_suelo_fundacion_del_punto)
# --- aud3 B-2 --- el suelo de fundacion en dos estratos.
from src.constantes_normativas import SIMBOLOS_SUCS_FINOS
from src.modulos.M9_cabezal import (CAMPO_CU_ESTRATO,
                                    CAMPO_ESPESOR_CAPA,
                                    CAMPO_ESTRATO_INFERIOR,
                                    falta_el_estrato_inferior)
# --- E4/E5 por desempeño ---
from src.modelos.aceptacion import CAMPO_ACEPTADO_POR
from src.modulos.M9_cabezal import (CAMPO_DESEMPENO_SISMICO,
                                    CAMPO_LICUACION_ACEPTADA,
                                    CAMPO_POST_LICUACION,
                                    CODIGOS_GLOBALES,
                                    LICUACION_ACEPTADA,
                                    LICUACION_SIN_FIRMA,
                                    texto_de_la_aceptacion)
from src.modulos.M9_cabezal import aceptado as _desplazamiento_aceptado
# --- VE-7 (ficha VE7-01) --- los aleros como muros en voladizo.
from src.modulos.M9_cabezal import (CAMPO_ANCHO_ZAPATA_ALEROS,
                                    CAMPO_ESPESOR_ZAPATA_ALEROS,
                                    entorno_con_zapata_de_alero,
                                    alero_verificable_como_muro,
                                    dimensionar_peralte_del_alero,
                                    dimensionar_zapata_del_alero,
                                    estabilidad_del_alero,
                                    fracciones_del_alero,
                                    integrar_estabilidad_de_aleros,
                                    DATO_LOSA_ARRIOSTRANTE,
                                    filas_de_la_losa_arriostrante,
                                    paso_de_las_franjas_del_alero,
                                    verificacion_ciclopea_del_alero)
from src.modelos import (DatosDeExpediente, DerechoDeViaDelPunto,
                         EventoExtremoDelPunto, HidraulicaDelEventoExtremo,
                         REGIMEN_EVENTO_LAMINA_LIBRE,
                         UMBRAL_V8_DESBORDE_ADMITIDO)          # --- VE-4d ---
from src.constantes_normativas import (ANCHO_MIN_DERECHO_VIA_M,
                                       INCREMENTO_DERECHO_VIA_OBRAS_DRENAJE_M)
from src.modulos.M10_espaciamiento import espaciamiento_alivio
# --- T-9 --- la longitud por capacidad de la cuneta y VB1, por tramo.
from src.modulos import M10_espaciamiento as M10
# De M11 solo se usa `sha1_de_bytes` en `cargar_hidrologia` y `correr`,
# importado localmente alli (EXT-8-07) para que `import cli` no arrastre
# los 19 submodulos de M11 al arranque. La agregacion de bloqueantes y la
# memoria son de la Fase 11 y las consumen los adaptadores, no el servicio.
from src.modulos import M5_verificaciones as M5
from src.modulos.MD import disenar_punto, pasada_con_cartelas
from src.modulos import MC_canales as MC   # --- canales excavados ---

# Alcance de la corrida. Es una bifurcacion declarada, no una poda: con
# "expediente" (el defecto) todo corre exactamente como siempre; con "perfil"
# V5 y V8 se INTENTAN pero su fallo se difiere al expediente en vez de frenar
# el dimensionamiento, y las Fases 8 y 9 no se ejecutan. Nada de lo diferido
# se pierde: queda registrado como Bloqueo con `diferido_por_alcance=True`,
# se imprime con su fundamento, y deja de contar solo para `Informe.cerrado`.
# Son rotulos de la corrida, no valores de proyecto.
#
# SE IMPORTAN DE `modelos.py` DESDE S18, donde se mudaron: M11 los necesita
# para decidir que va dentro del bloque de pendientes y no puede importar esta
# CLI. Los nombres siguen expuestos aqui para todo lo que ya los lee de
# `cli.ALCANCE_*` --- la GUI y los tests --- y son el MISMO objeto, no una
# copia.
ALCANCE_PERFIL = _ALCANCE_PERFIL
ALCANCE_EXPEDIENTE = _ALCANCE_EXPEDIENTE

# LOS MODULOS QUE CADA ALCANCE NO EJECUTA, como dato y no como prosa.
#
# Existe porque hay tres sitios que necesitan la MISMA respuesta y la
# necesitan por separado: `correr_punto` (que salta la Fase 8), `correr` (que
# salta la Fase 9) y `tests/test_nivel_medido.py`, que clasifica por esta via
# lo unico que ninguna corrida puede medir --- un criterio que ninguna de las
# dos llega a invocar porque su cadena se detiene antes en un pendiente ---.
# Tres `if` escritos aparte son tres sitios donde la respuesta puede divergir;
# este diccionario es uno solo, y es el que los dos `if` consultan, de modo
# que no puede quedarse describiendo un salto que el codigo ya no hace.
#
# LO QUE DIFIERE ES EL MODULO ENTERO, y por eso la clave es el nombre del
# modulo y no el de la fase: `variables_entrada` responde en modulos --- su
# `consumido_por` --- y traducir de fase a modulo en el punto de uso seria una
# segunda tabla. V5 y V8 NO estan aqui: no son modulos que se salten, son dos
# verificaciones que se INTENTAN igual y cuyo fallo se difiere
# (`_verificador_perfil`), de modo que sus criterios siguen siendo alcanzables
# a perfil. Esa pareja tiene su propio dato, justo debajo.
MODULOS_DIFERIDOS_POR_ALCANCE: Dict[str, Tuple[str, ...]] = {
    ALCANCE_EXPEDIENTE: (),
    # --- VE-5 (catlic) --- la Fase 0-bis (licuefaccion) es de expediente:
    # a nivel de perfil se declara el condicionante y la solucion se remite
    # al expediente (v8, Fase 0-bis, punto 3).
    # --- losas de aproximacion --- M8b corre dentro de la Fase 8
    # (`_fase_8_losa_portante`), que el perfil difiere con M8.
    ALCANCE_PERFIL: ("M8_estructural", "M8b_losa_aproximacion", "M9_cabezal",
                     "ML_licuefaccion"),
}

# LAS VERIFICACIONES QUE CADA ALCANCE DIFIERE, como dato y no como prosa.
#
# Es la otra mitad del diccionario de arriba, y la distincion ya estaba
# escrita alli: V5 y V8 no son modulos que se salten, son verificaciones que
# se INTENTAN igual y cuyo fallo se difiere al expediente. Hasta G3 la pareja
# solo existia como literales dentro de `_verificador_perfil`, y el anticipo
# de la pestana 1 --- que tiene que decir QUE difiere el alcance elegido sin
# escribir la lista a mano --- no tenia de donde leerla.
#
# Y NO ES UNA TABLA PARALELA, por la misma defensa que la de los modulos:
# `_verificador_perfil` CONSULTA esta tupla en sus dos puntos de
# diferimiento, de modo que no puede quedarse describiendo un diferimiento
# que el codigo ya no hace --- quitar "V8" de aqui haria que su fallo volviera
# a subir como en el alcance de expediente.
VERIFICACIONES_DIFERIDAS_POR_ALCANCE: Dict[str, Tuple[str, ...]] = {
    ALCANCE_EXPEDIENTE: (),
    ALCANCE_PERFIL: ("V5", "V8"),
}

# EN QUE ALCANCE UN «METODO NO EVALUABLE» SE DIFIERE (EXT-3; v8 §4.3
# enmendada en EXT-0). No es una tercera tabla de verificaciones: V1 y V2 no
# se difieren SIEMPRE --por eso no estan en la tupla de arriba, que el
# anticipo de la pestana 1 lee como «lo que el alcance aparta»--, sino solo
# cuando el barril va parcialmente lleno bajo control de salida, y la carga
# HW solo cuando el control de salida gobierna con HW/D < 0.75. Lo que este
# dato decide es que hace la corrida con ese `MetodoNoEvaluableError`: a nivel
# de perfil lo registra como bloqueo diferido y el punto sigue dimensionandose
# con HW no evaluable; a nivel de expediente es un bloqueo que impide cerrar,
# hasta que exista el calculo de remanso (Section 3.5) que la fuente manda.
# Lo consultan `_verificador_perfil` (V1/V2) y `_compuerta_metodo_h_o` (HW).
ALCANCES_QUE_DIFIEREN_METODO_NO_EVALUABLE: Tuple[str, ...] = (ALCANCE_PERFIL,)


def _difiere(alcance: str, modulo: str) -> bool:
    """Si esta corrida NO ejecuta ese modulo de calculo."""
    return modulo in MODULOS_DIFERIDOS_POR_ALCANCE[alcance]


# --- VE-6 (pre-vuelo) --- LO QUE UN MODULO LEE, DETRAS DE OTRO MODULO.
#
# M12 no se difiere entero: la fila del cuadro de compatibilidad rasante-
# alcantarilla (entregable 9, salida de 7.A) corre en los dos alcances, y por
# eso M12 no puede ir en `MODULOS_DIFERIDOS_POR_ALCANCE` sin que el anticipo
# diga una falsedad («modulos que esta corrida no ejecuta»). Pero todo lo que
# M12 LEE de la entrada --la columna `NF_profundidad_m` (partida 501.C/D de
# la excavacion, EG-2013 501.01) y sus tres criterios de metrado-- lo leen
# los METRADOS (entregable 8), que miden el cabezal de la Fase 9 y corren
# solo donde corre M9 (ficha VE5-MET-01: «los metrados, solo a
# expediente»). Hasta VE-6 ese salto estaba escrito solo como un `if` dentro
# del de la Fase 9, y el pre-vuelo, que lee `consumido_por` modulo a modulo,
# le atribuia a M12 la columna a nivel de perfil: anunciaba
# `NF_profundidad_m` como dato que DETIENE en todos los puntos y la corrida
# real no se detenia por el. Este dato lo consultan los dos --el salto de
# `correr_punto` y `anticipo._consumidores_de_calculo`--, de modo que no
# pueden volver a decir cosas distintas. `tests/test_nivel_medido.py`
# (`DETRAS_DEL_CABEZAL`) clasifica por la misma relacion los criterios de M12.
CONSUMO_DETRAS_DE: Dict[str, str] = {"M12_metrados": "M9_cabezal"}


def consumo_diferido(alcance: str, modulo: str) -> bool:
    """
    Si esta corrida NO llega a la parte de `modulo` que lee datos de entrada
    y criterios: porque difiere el modulo entero, o porque difiere el modulo
    detras del cual lee (`CONSUMO_DETRAS_DE`). Un alcance desconocido falla
    como en `_difiere` (KeyError): no se supone que no difiere nada.
    """
    diferidos = MODULOS_DIFERIDOS_POR_ALCANCE[alcance]
    return modulo in diferidos or CONSUMO_DETRAS_DE.get(modulo) in diferidos


# LAS FAMILIAS PARA LAS QUE CADA DATO DECLARADO CAMBIA ALGO.
#
# Los datos de `CLAVES_EXTERNAS` no son columna del CSV y la ventana los pide
# todos a la vez, sin decir que dos de ellos solo sirven para una familia. Esa
# distincion EXISTIA y estaba escrita como PROSA en el tooltip de la GUI
# ("Solo aplica a Familia B (Fase 10)"), que es la peor forma de tenerla: el
# programa no la puede leer, de modo que quien llena un expediente sin puntos
# de Familia B ve un campo que no le va a servir para nada y no tiene como
# saberlo. Aqui es dato, y con eso la pestana 1 lo puede ANOTAR.
#
# LO QUE NO ESTA AQUI SE USA EN LAS TRES. Solo se declara la excepcion, no la
# regla: `luz_m`, `TW_m` y `longitud_m` gobiernan el dimensionamiento de
# cualquier cruce.
#
# Y NO ES UNA TABLA PARALELA, que es lo que la haria inaceptable: la fila de
# `L_hidraulico_m` es la que `_fase_10` CONSULTA para decidir si esa fase
# corre, de modo que no puede quedarse describiendo una condicion que el
# codigo ya no aplica. La de `categoria_tr` no tiene esa suerte --- vive en
# `M1.periodo_retorno_de`, que esta CLI no gobierna ---, y por eso su unica
# defensa es la medida: `tests/test_familias_del_csv.py` corre el pipeline
# familia por familia y comprueba que declarar el dato no mueve nada en las
# que aqui no figuran.
#
# ANOTAR NO ES DESHABILITAR, y es deliberado: el proyectista puede estar
# preparando el dato de un punto que todavia no ha metido en el CSV.
FAMILIAS_QUE_USAN: Dict[str, Tuple[Familia, ...]] = {
    # La Fase 10 (espaciamiento de alivio, Sec. 10) es de la Familia B y de
    # ninguna otra: `_fase_10` lee esta fila.
    "L_hidraulico_m": (Familia.B,),
    # --- T-9 --- Las tres entradas con que la Fase 10 calcula la longitud
    # por capacidad y verifica el tramo (VB1): solo las lee `_fase_10` y
    # `_verificar_tramos_de_alivio`, que son de la Familia B.
    "ancho_tributario_m": (Familia.B,),
    "S_cuneta": (Familia.B,),
    "inicio_tramo_cuneta_km": (Familia.B,),
    # --- Fase 10 con bordillo (2026-12-02) --- La pendiente transversal
    # junto al bordillo y el fin del tramo del lado de progresivas mayores:
    # solo las leen `_fase_10` y `_verificar_tramos_de_alivio`.
    "Sx_bordillo": (Familia.B,),
    "fin_tramo_cuneta_km": (Familia.B,),
    # La fila de la Tabla N 02. AQUI HABIA UNA `(Familia.A,)` Y LA MEDIDA LA
    # CORRIGIO, que es justamente para lo que esta la medida:
    #
    #   Familia A   la elige, y sin declaracion cae en el criterio
    #               'umbral_area_quebrada_importante_ha'.
    #   Familia B   la tiene FIJA por Sec. 2.3 (descarga de cunetas ->
    #               quebrada menor), y aun asi NO es inerte: declararla
    #               cambia el FUNDAMENTO que la memoria imprime --- pasa de
    #               atribuir la fila a la Sec. 2.3 a atribuirsela al
    #               proyectista --- y declarar una fila distinta de la fija es
    #               `DatoInvalidoError`. El TR no se mueve; lo que la memoria
    #               dice, si. Eso es aplicar.
    #   Familia C   no tiene TR --- su caudal es el de diseño del canal ---, y
    #               la declaracion no se llega a mirar. Es la unica en la que
    #               este campo no aplica.
    #
    # La diferencia de la B no se dedujo leyendo M1: la encontro
    # `tests/test_familias_del_csv.py` comparando los dos volcados.
    "categoria_tr": (Familia.A, Familia.B),
}


# LO QUE EL PRE-VUELO DE DATOS LEE DE AQUI (PF-2), declarado UNA vez y en el
# sitio donde se aplica, para que `anticipo.datos_faltantes_por_punto` no lo
# escriba a mano:
#
#   * los textos con que `_fase_2` y `_fase_10` registran la falta de `luz_m`
#     y de `L_hidraulico_m` (etapa y detalle), que el pre-vuelo imprime tal
#     cual porque son los mismos que el Bloqueo llevara;
#   * las columnas admitidas vacias por M0 que una verificacion exige SOLO en
#     una familia: `cota_coronacion_canal` la exige VC1 (Familia C, Sec. 2.3)
#     y en las otras dos la celda vacia no detiene nada. Es un dato del
#     programa como FAMILIAS_QUE_USAN, y como aquel se contrasta por medida
#     (tests/test_pf2_prevuelo.py, la union contra la corrida real);
#   * las dos columnas que son VIAS del TW de Sec. 1.3 (`_resolver_tw`):
#     vacias no detienen nada por si solas, porque el TW tiene otras vias y
#     una ultima puerta (`TW_receptor`); `tw_sin_via_de_sec_1_3` es el
#     predicado que el resolvedor y el pre-vuelo comparten.
ETAPA_FALTA_LUZ = "umbral de luz (Sec. 2.1)"
DETALLE_FALTA_LUZ = ("no es columna de Sec. 1.2: declararla con --luz o en "
                     "--datos-externos. Sin ella no se puede separar "
                     "alcantarilla de puente y el punto no se dimensiona")
ETAPA_FALTA_L_HIDRAULICO = "espaciamiento maximo entre alivios"
# --- T-9 --- La longitud por capacidad ya no se declara por fuerza: la
# calcula M10 con la cuneta. Lo que falta, cuando falta, son las dos
# entradas del TRAZO con que se calcula; el detalle las nombra.
CLAVES_DE_LA_CUNETA: Tuple[str, ...] = ("ancho_tributario_m", "S_cuneta")
DETALLE_FALTA_L_HIDRAULICO = (
    "La longitud por capacidad de la cuneta no esta declarada "
    "(`L_hidraulico_m`) y no se puede calcular: faltan los datos del trazo "
    "con que la Fase 10 la calcula ({faltan}, por --datos-externos). Declarar "
    "esos datos, o la longitud")
ETAPA_L_HIDRAULICO_CALCULADA = ("longitud por capacidad de la cuneta y "
                                "espaciamiento maximo (Sec. 10)")
ETAPA_APORTE_CUNETA = "caudal de aporte de la cuneta (num. 4.1.2.1 b)"
ETAPA_TRAMO_ALIVIO = "VB1: espaciamiento adoptado por tramo (Sec. 10)"
# --- T-9 (correcciones, H1) ---
ETAPA_CAPACIDAD_CUNETA = "capacidad de la cuneta (num. 4.1.2.1 a)"
ETAPA_APORTE_CAPACIDAD = ("VB2: caudal de aporte frente a la capacidad de la "
                          "cuneta (num. 4.1.2.1 a)")
# --- Fase 10 con bordillo (2026-12-02) ---
ETAPA_TIPO_DRENAJE = "tipo de drenaje longitudinal (Sec. 10)"
ETAPA_CAPACIDAD_BORDILLO = ("capacidad de la cuneta junto al bordillo "
                            "(HEC-22, Ec. (5.2))")
ETAPA_APORTE_CAPACIDAD_BORDILLO = ("VB2: caudal de aporte frente a la "
                                   "capacidad del bordillo (HEC-22)")
ETAPA_TRAMO_ALIVIO_MAYOR = ("VB1+: espaciamiento adoptado del tramo del lado "
                            "de progresivas mayores (Sec. 10)")
DETALLE_FALTA_EXTREMO_TRAMO = (
    "el tramo de cuneta del lado de progresivas menores de esta alcantarilla "
    "de alivio no tiene extremo (ninguna obra anterior en progresiva que lo "
    "cierre) y VB1 no se puede evaluar: declarar `inicio_tramo_cuneta_km` "
    "por --datos-externos, con la progresiva donde empieza la cuneta que "
    "descarga en el alivio")


def claves_de_la_cuneta_necesarias(tramo_conocido: bool,
                                   caudal_calculado: bool,
                                   tipo: str = M10.TIPO_CUNETA
                                   ) -> Tuple[str, ...]:
    """
    --- T-9 (correcciones, H1) --- Los datos del trazo que la Fase 10 necesita
    para CALCULAR la longitud por capacidad: con el tramo del alivio conocido
    y el caudal declarado, solo la pendiente de la cuneta (q' = Q / s); si no,
    tambien el ancho tributario (q' = q · b). La misma regla la lee el
    pre-vuelo, para que su texto sea el del bloqueo.

    --- Fase 10 con bordillo (2026-12-02) --- Con el BORDILLO
    ('tipo_drenaje_longitudinal'), ademas la pendiente transversal junto a
    el (`Sx_bordillo`), sin la que la Ec. (5.2) de HEC-22 no se calcula.
    """
    if tramo_conocido and not caudal_calculado:
        claves: Tuple[str, ...] = ("S_cuneta",)
    else:
        claves = CLAVES_DE_LA_CUNETA
    if tipo == M10.TIPO_BORDILLO:
        return claves + (M10.DATO_SX_BORDILLO,)
    return claves


def detalle_falta_l_hidraulico(faltan: Tuple[str, ...]) -> str:
    """El detalle de la falta de la longitud por capacidad, con lo que falta."""
    return DETALLE_FALTA_L_HIDRAULICO.format(faltan=", ".join(faltan))
FAMILIAS_QUE_EXIGEN_COLUMNA: Dict[str, Tuple[Familia, ...]] = {
    "cota_coronacion_canal": (Familia.C,),
    # `area_ha` la EXIGE unicamente `M1._categoria_por_area`, alcanzable solo
    # en la Familia A sin `categoria_tr` declarada (Sec. 2.2): la B tiene la
    # fila fija de Sec. 2.3 y la C no tiene TR (lo midio el auditor
    # adversarial de PF-2 sobre `periodo_retorno_de`). M0 solo la admite vacia
    # en C, y ahi vacia no detiene nada; en A y B es obligatoria y el gate no
    # se consulta. Desde T-1 la LEE ademas `_fase_hidrologia`, en A y en B,
    # para el contraste de caudal especifico Q/A del caudal declarado; no la
    # exige: sin area ese paso no se emite y nada se detiene.
    # --- T-9 (correcciones, H9) --- Y desde T-9 la EXIGE la Fase 10 en la B
    # (`_aporte_del_punto`) cuando el tramo de cuneta del alivio no se conoce
    # y la longitud por capacidad reparte el caudal con q = Q / A. La fila lo
    # dice aunque el gate no se consulte para la B: M0 la exige al cargar.
    "area_ha": (Familia.A, Familia.B),
}
COLUMNAS_DEL_TW: Tuple[str, ...] = ("cota_TW", "Q_receptor_m3s")
# Las claves externas que NO son columna y que el codigo resuelve por otra
# via cuando faltan --- y por eso el pre-vuelo no las lista como faltas ---:
# `longitud_m` la calcula 7.B (`_resolver_longitud`), `categoria_tr` cae en
# el criterio de la Tabla N 02 o en la fila fija de Sec. 2.3 (M1), y
# `S_conducto` cae en `S_cauce` (`disenar_punto`, `_resolver_tw`). Lo que
# queda de `CLAVES_EXTERNAS` sin columna --- luz_m, TW_m, L_hidraulico_m ---
# tiene su regla explicita en el pre-vuelo, y el test de PF-2 fija que la
# particion sea exacta: una clave nueva sin regla ni via alterna no pasa.
EXTERNOS_CON_VIA_ALTERNA: Tuple[str, ...] = (
    "longitud_m", "categoria_tr", "S_conducto",
    # --- T-2 --- Las dos claves que T-2 abre son OPCIONALES y ninguna falta
    # detiene nada: sin la seccion medida del receptor rige la adoptada del
    # criterio 'seccion_receptor' (y la memoria lo avisa), y sin la
    # declaracion del acceso de mantenimiento el punto se calcula igual.
    "seccion_receptor_medida", "acceso_mantenimiento_previsto",
    # --- T-8 --- Las seis claves de la Fase 6 son OPCIONALES y ninguna falta
    # detiene nada: sin el terreno del cauce el enrocado se dimensiona como
    # antes de T-8 (y la corrida lo avisa); sin el suelo del lecho la hoya de
    # socavacion no se estima (y lo avisa); la duracion del caudal pico cae
    # en el criterio 'duracion_caudal_pico_socavacion_min'; y la profundidad
    # declarada, si falta, deja la estimada.
    "tipo_terreno_receptor", "tipo_terreno_entrada", "regimen_flujo_descarga",
    "material_lecho_salida", "duracion_caudal_pico_min",
    "profundidad_socavacion_estimada_m")
# --- T-6 --- `bombeo` y `peralte` (pendiente transversal de la plataforma,
# DG-2018 num. 304.05 y 304.06) tampoco son faltas: sin declarar, la longitud
# de 7.B toma la plataforma horizontal a la cota de rasante, que es el caso
# particular que `M7.longitud_del_conducto` declara en su paso.
EXTERNOS_CON_VIA_ALTERNA += ("bombeo", "peralte")
# --- T-9 --- El ancho tributario y la pendiente de la cuneta no son faltas
# por si solos: tienen via alterna -- la longitud por capacidad DECLARADA
# (`L_hidraulico_m`), que gana --, y el pre-vuelo las nombra dentro de la
# entrada de `L_hidraulico_m` cuando faltan las dos vias.
EXTERNOS_CON_VIA_ALTERNA += ("ancho_tributario_m", "S_cuneta")
# --- Fase 10 con bordillo (2026-12-02) --- La pendiente transversal junto
# al bordillo, por lo mismo que `S_cuneta`: la longitud por capacidad
# DECLARADA es su via alterna, y el pre-vuelo la nombra dentro de la
# entrada de `L_hidraulico_m` (solo con el bordillo declarado). Y el fin del
# tramo del lado de progresivas mayores no es falta nunca: sin el, el tramo
# de ese lado se avisa como hoy y nada se detiene.
EXTERNOS_CON_VIA_ALTERNA += ("Sx_bordillo", "fin_tramo_cuneta_km")
# --- generalizar-opciones-obra --- Las opciones de la obra
# (`OpcionesDeObra`) son OPCIONALES y ninguna falta detiene nada: sin el borde
# libre del canal VC1 toma el del criterio 'borde_libre_canal_m'; sin la carga
# de velocidad VC3 la calcula con la seccion medida del canal (o compara
# laminas si tampoco la hay); sin la bandera de marco rige el tipo de conducto
# de la familia; y sin el canto de la obra rige 'espesor_pared_cajon'.
EXTERNOS_CON_VIA_ALTERNA += ("borde_libre_canal_del_punto_m", "carga_velocidad_canal_m",
                             "conducto_marco_del_punto", "espesor_pared_cajon_del_punto_m")
# --- T-9 (correcciones, H2) --- `inicio_tramo_cuneta_km` SALE de esta lista:
# un alivio sin extremo deja VB1 sin evaluar y eso es un `Bloqueo` que espera
# ese dato, de modo que el pre-vuelo tiene regla propia para el
# (`anticipo.datos_faltantes_por_punto`, con `extremos_de_los_tramos`).


def tw_sin_via_de_sec_1_3(tw_declarado: Optional[float], cota_TW: Optional[float],
                          Q_receptor: Optional[float],
                          hay_seccion_medida: bool = False) -> bool:
    """
    True cuando ninguna de las vias de Sec. 1.3 es recorrible con lo que hay
    --- ni TW declarado, ni `cota_TW`, ni Manning en el receptor (que exige
    `Q_receptor_m3s` y el criterio `seccion_receptor` declarado) --- y el TW
    cae en la ultima puerta, el criterio 'TW_receptor'. Lo lee `_resolver_tw`
    para decidir si consulta ese criterio, y el pre-vuelo (PF-2) para decir
    que el punto caera ahi sin correr nada.
    """
    # --- T-2 --- Con la seccion MEDIDA del receptor (`seccion_receptor_
    # medida` de --datos-externos) la via 4 se recorre aunque el criterio
    # 'seccion_receptor' este vacio: la medida gana y el criterio no se lee.
    return (tw_declarado is None and cota_TW is None and Q_receptor is None
            and not hay_seccion_medida
            and ca.valor_si_declarado(CRITERIO_SECCION_RECEPTOR) is None)


def familias_que_usan(clave: str) -> Tuple[Familia, ...]:
    """
    Las familias para las que declarar ese dato cambia algo. Sin fila
    declarada, las tres: la excepcion se declara, la regla no.
    """
    return FAMILIAS_QUE_USAN.get(clave, tuple(Familia))


def familias_del_csv(ruta_csv: Path) -> Tuple[Familia, ...]:
    """
    Las familias que el CSV trae, en el orden de Sec. 2.3.

    Es lo que la pestana 1 necesita para anotar los campos que no aplican y lo
    que la pestana 2 necesitaria para un filtro por familia. Sale de
    `cargar_puntos` --- la MISMA carga que corre el pipeline --- y no de una
    lectura propia del archivo: dos lectores del mismo CSV son dos
    validaciones que pueden discrepar, y la ventana acabaria anotando sobre
    una familia que M0 rechaza.
    """
    familias = {punto.familia for punto in cargar_puntos(ruta_csv)}
    return tuple(f for f in Familia if f in familias)


def puntos_por_familia(ruta_csv: Path) -> Dict[Familia, int]:
    """
    Cuantos puntos de cada familia trae el CSV, las tres familias siempre
    (con 0 para la que el archivo no trae).

    Es lo que la pestana 1 necesita para encabezar cada seccion de familia
    con su conteo. No es una poblacion nueva: es el tamano de la que
    `familias_del_csv` ya recorre, y sale de la MISMA carga
    (`cargar_puntos`) por la misma razon escrita alli --- dos lectores del
    mismo CSV son dos validaciones que pueden discrepar.
    """
    puntos = cargar_puntos(ruta_csv)
    return {familia: sum(1 for punto in puntos if punto.familia is familia)
            for familia in Familia}

# Etiquetas de fase. Son rotulos del informe, no valores de proyecto: cada uno
# nombra el modulo y la seccion de la hoja de ruta que ejecuta esa etapa.
FASE_CARGA = "Fase 1 - Carga y validacion (M0)"
FASE_CLASIFICACION = "Fase 2 - Clasificacion y TR (M1)"
FASE_HIDROLOGIA = "Fase 1-bis - Hidrologia: caudal de diseno (MH)"
ETAPA_CAUDAL_CALCULADO = "caudal de diseno por el metodo racional"
ETAPA_AREA_DE_LA_CUENCA = "area de la cuenca (area_ha frente a area_km2)"
ETAPA_PROCEDENCIA_CAUDAL = ("procedencia del caudal declarado (suma de sus "
                            "partes)")
ORIGEN_Q_DE_COLUMNA = "CSV Sec. 1.2, columna Q_m3s"
FASE_DISENO = "Fases 3-5 - Diseno hidraulico (MD: M2/M3/M4/M5)"
FASE_PROTECCION = "Fase 6 - Proteccion de entrada y salida (M6)"
FASE_GEOMETRIA = "Fase 7 - Compatibilidad geometrica (M7)"
# --- T-6 --- La etapa en que se detiene un punto cuya pendiente no se puede
# adoptar por algo que no es la falta del dato (`_resolver_longitud`).
ETAPA_PENDIENTE = "pendiente adoptada del conducto (7.B.1)"
FASE_ESTRUCTURAL = "Fase 8 - Estructural del conducto (M8)"
FASE_CABEZAL = "Fase 9 - Cabezal y aletas (M9)"
FASE_ALIVIO = "Fase 10 - Espaciamiento de alivio (M10)"
# --- VE-5 met --- Fase 11, entregables 8 y 9: los metrados referidos al
# EG-2013 (solo a expediente: leen el cabezal) y el cuadro de compatibilidad
# rasante-alcantarilla (los dos alcances: es la salida de 7.A).
FASE_METRADOS = "Fase 11 - Metrados y compatibilidad rasante (M12)"
ETAPA_METRADO_CONDUCTO = "metrado del conducto (EG-2013 503, 506 a 508)"
ETAPA_METRADO_EXCAVACION = "metrado de la excavacion (EG-2013 501)"
ETAPA_METRADO_EXCAVACION_ENROCADO = ("metrado de la excavacion del enrocado de "
                                     "salida (EG-2013 501)")
ETAPA_METRADO_ENRASE = "metrado del enrase del enrocado (EG-2013 501)"
ETAPA_METRADO_CONCRETO = "metrado del concreto de los cabezales (EG-2013 503)"
ETAPA_METRADO_ACERO = "metrado del acero de los cabezales (EG-2013 504)"
ETAPA_METRADO_LOSA = "metrado de la losa de entrega (EG-2013 503)"
ETAPA_METRADO_PROTECCION = ("metrado del enrocado de salida y el geotextil "
                            "(EG-2013 511)")
# --- cierre C2 ---
ETAPA_METRADO_RELLENO = "metrado del relleno para estructuras (EG-2013 502)"
ETAPA_METRADO_REEMPLAZO_CABEZALES = (
    "metrado del reemplazo bajo los cabezales y su geomalla")
ETAPA_METRADO_LOSA_ARRIOSTRANTE = "metrado del acero de la losa arriostrante"
ETAPA_METRADO_CAMA = ("metrado de la cama del marco y del reemplazo bajo el "
                      "conducto")
ETAPA_METRADO_REVESTIMIENTO = "metrado del revestimiento de la entrada"
# --- VE-6 (dictamen Fable) --- el punto dimensionado que llega sin cabezal.
ETAPA_METRADOS_SIN_CABEZAL = "metrados del punto (sin cabezal de la Fase 9)"
# --- aud2 M-06 --- la etapa del bloqueo de la fila A6 «no decidida».
ETAPA_CLASE_DE_EXPOSICION = ("clase de exposicion de la fisuracion (A6, "
                             "AASHTO 5.6.7)")
MENSAJE_METRADOS_SIN_CABEZAL = (
    "metrados no medidos: sin cabezal no hay longitud entre caras "
    "exteriores ni cimientos que medir")
# --- aud2 M-02 --- Decia que el armado del marco estaba «fuera del alcance
# declarado»; sale solo cuando el portico NO se armo en la corrida (su etapa
# se bloqueo o no llego), y eso es lo que dice ahora.
AVISO_ACERO_DEL_MARCO = (
    "el acero del marco no se metra: el portico del marco no se armo en esta "
    "corrida (ver los bloqueos de su etapa)")

CRITERIO_TW = "TW_receptor"
# La seccion del receptor, que el paso 2 de Sec. 1.3 necesita.
CRITERIO_SECCION_RECEPTOR = "seccion_receptor"

# Claves admitidas en --datos-externos: los datos de entrada que una corrida
# puede declarar sin tocar el CSV. NO son «las que Sec. 1.2 no trae como
# columna» -- esa frase estuvo aqui hasta que la auditoria de C6 la encontro
# sobreviviendo al docstring que la retiro --: `Q_m3s` y `S_cauce` SI son
# columnas, y entran por aqui porque una familia las deja vacias por tablero.
# Las dos clases estan en el docstring del modulo. Las de texto van aparte
# porque no se validan como numero.
CLAVES_TEXTO: Tuple[str, ...] = ("categoria_tr",)
# --- T-2 --- (cadena T, 2026-11-11). DOS CLAVES NUEVAS, y ninguna es un
# numero suelto, de modo que cada una va en su clase y se valida por ella:
#
#   seccion_receptor_medida        (INF-3.2.8) la seccion LEVANTADA del
#       receptor, como objeto con los MISMOS cinco campos del criterio
#       'seccion_receptor' -- b_m, z_HV, S, n, altura_total_m --. Es entrada
#       del proyecto (topografia / ANA / Junta; el script de QGIS del
#       proyecto la puede exportar): opcional, sin valor por defecto, y
#       cuando viene GANA sobre el criterio adoptado en las vias 3 y 4 del
#       TW. Un objeto y no cinco claves porque media seccion no es una
#       seccion: los cinco campos entran juntos o no entra ninguno.
#   acceso_mantenimiento_previsto  (INF-0.5) booleano por punto: si los
#       planos preven el acceso de limpieza que el num. 4.1.1.3.7 d) del
#       Manual exige. Opcional; no decide ningun calculo: se imprime, y
#       `false` dispara un aviso.
CLAVE_SECCION_RECEPTOR_MEDIDA = "seccion_receptor_medida"
CLAVE_ACCESO_MANTENIMIENTO = "acceso_mantenimiento_previsto"
CLAVES_OBJETO: Tuple[str, ...] = (CLAVE_SECCION_RECEPTOR_MEDIDA,)
CLAVES_BOOLEANAS: Tuple[str, ...] = (CLAVE_ACCESO_MANTENIMIENTO,)
CAMPOS_SECCION_RECEPTOR: Tuple[str, ...] = ("b_m", "z_HV", "S", "n",
                                            "altura_total_m")
# Las claves numericas que admiten el CERO como dato, cada una con su
# significado: TW = 0 es salida libre y, desde T-2, S_conducto = 0 es un
# barril horizontal (INF-5.1.6; HDS-5 num. 3.3.4).
# --- T-8 --- (cadena T). SEIS CLAVES NUEVAS, las de la Fase 6. Todas son
# entradas del PROYECTO (EMS, estudio hidrologico, reconocimiento del cauce):
# opcionales, por punto o globales, y NINGUNA tiene valor por defecto.
#
#   tipo_terreno_receptor     fila de la Tabla Nº 11 del Manual que describe
#       el material del cauce RECEPTOR, sobre el que descarga la salida.
#   tipo_terreno_entrada      la misma fila, para el cauce de APROXIMACION.
#   regimen_flujo_descarga    columna de la Tabla Nº 11: si el flujo que pasa
#       por la obra es «intermitente» o «permanente».
#   material_lecho_salida     objeto con el suelo del lecho a la salida, del
#       EMS: `tipo` ("no_cohesivo" con `D84_m` y `D16_m`, o "cohesivo" con
#       `IP` y `Sv_Pa`) para la hoya de socavacion de HEC-14 Cap. 5, y
#       `pasa_200_pct` para el geotextil de filtro (EG-2013, Tabla 511-06).
#       Desde N3, `D85_m` y `D15_m` (juntos) para el filtro granular de
#       HEC-11 Sec. 4.4.1. --- aud3 --- `cota_superior` (texto: el ensayo que
#       falta) si el suelo se declara por el lado que da la hoya mayor, y
#       entonces `Sv_Pa` puede ser 0; y `medida` contra la hoya: "cabezal"
#       (por defecto: baja hasta su fondo) o "enrocado" (llega hasta su final).
#   duracion_caudal_pico_min  duracion del caudal pico, en minutos (estudio
#       hidrologico): el tiempo t de la hoya de socavacion.
#   profundidad_socavacion_estimada_m   la socavacion a la salida que da un
#       estudio del cauce; GANA sobre la estimada por el programa. Un numero
#       positivo, o el objeto {valor, documento, fecha, metodo}; el 0 (lecho
#       de roca: el estudio dice que no hay socavacion) solo entra con el
#       objeto, que es quien lo dice (auditoria Fable 09/12, m-3).
#
# Las tres primeras se validan AQUI contra la tabla y no en M6, a diferencia
# de `categoria_tr`: un terreno mal escrito tiene que detener la CARGA, no
# convertirse en un bloqueo de la Fase 6 que deje al punto sin su d50.
CLAVE_TERRENO_RECEPTOR = "tipo_terreno_receptor"
CLAVE_TERRENO_ENTRADA = "tipo_terreno_entrada"
CLAVE_REGIMEN_FLUJO = "regimen_flujo_descarga"
CLAVE_MATERIAL_LECHO = "material_lecho_salida"
CLAVE_DURACION_PICO = "duracion_caudal_pico_min"
CLAVE_SOCAVACION_DECLARADA = "profundidad_socavacion_estimada_m"
CAMPOS_SOCAVACION_DECLARADA: Tuple[str, ...] = ("valor", "documento", "fecha",
                                                "metodo")
CLAVES_DE_CATALOGO: Dict[str, Tuple[str, ...]] = {
    CLAVE_TERRENO_RECEPTOR: tuple(V_MAX_NO_REVESTIDOS),
    CLAVE_TERRENO_ENTRADA: tuple(V_MAX_NO_REVESTIDOS),
    CLAVE_REGIMEN_FLUJO: tuple(REGIMENES_DE_FLUJO_T11),
}
CAMPOS_MATERIAL_LECHO: Tuple[str, ...] = ("tipo", "D84_m", "D16_m", "IP",
                                          "Sv_Pa", "pasa_200_pct",
                                          "D85_m", "D15_m",
                                          "cota_superior", "medida")
# --- aud3 --- Los dos que dicen COMO se usa la hoya, y no como es el suelo.
CAMPOS_DE_LA_HOYA: Tuple[str, ...] = ("cota_superior", "medida")
# --- N3 --- Los campos del FILTRO (no de la hoya): entran con o sin `tipo`.
# El pasante elige la columna del geotextil (EG-2013); D85 y D15, que van
# juntos, la ventana del filtro granular (HEC-11 Ec. 14).
CAMPOS_DEL_LECHO_PARA_EL_FILTRO: Tuple[str, ...] = ("pasa_200_pct", "D85_m",
                                                    "D15_m")
CAMPOS_DEL_LECHO_POR_TIPO: Dict[str, Tuple[str, ...]] = {
    TIPO_LECHO_NO_COHESIVO: ("D84_m", "D16_m"),
    TIPO_LECHO_COHESIVO: ("IP", "Sv_Pa"),
}
CLAVES_T8: Tuple[str, ...] = (tuple(CLAVES_DE_CATALOGO)
                              + (CLAVE_MATERIAL_LECHO, CLAVE_DURACION_PICO,
                                 CLAVE_SOCAVACION_DECLARADA))
CLAVES_QUE_ADMITEN_CERO: Tuple[str, ...] = ("TW_m", "S_conducto",
                                            CLAVE_SOCAVACION_DECLARADA)
CLAVES_EXTERNAS: Tuple[str, ...] = (("luz_m", "TW_m", "longitud_m", "Q_m3s",
                                     "S_conducto", "S_cauce",
                                     "L_hidraulico_m") + CLAVES_TEXTO
                                    + CLAVES_OBJETO + CLAVES_BOOLEANAS
                                    + CLAVES_T8)

# --- T-4 --- LOS ENSAYOS DE DURABILIDAD (Sec. 3.3; INF-3.3.1).
#
# Entran por el MISMO archivo de `--datos-externos`, en las mismas dos
# secciones --`globales` para el sitio entero, `puntos` para una calicata--,
# y NO son claves de `CLAVES_EXTERNAS`. La separacion es deliberada y tiene
# consecuencia: toda clave de `CLAVES_EXTERNAS` es un dato que ALGUNA ETAPA
# EXIGE --su ausencia detiene o espera, y con esa lectura la consumen el
# pre-vuelo (`anticipo.datos_faltantes_por_punto`), la ayuda de entrada y la
# pestana 1--; un ensayo de durabilidad es OPCIONAL, sin valor por defecto, y
# su ausencia no detiene nada: la matriz no actua y la memoria lo dice
# (`modelos.DURABILIDAD_SIN_ENSAYOS`). Metidos en la tupla de arriba, el
# pre-vuelo los habria anunciado como seis faltas por punto.
#
# Son datos [S] del EMS y del estudio de campo (docs/contrato_entradas.md):
# el programa no los supone, no los interpola entre puntos y no los deduce
# --el nivel de abrasion, en particular, NO se deduce de la velocidad--.
# Los nombres son los de `modelos.ENSAYOS_DE_DURABILIDAD`, la misma tupla
# que arma `EnsayosDurabilidad`: no hay segunda lista.
CLAVES_DE_DURABILIDAD: Tuple[str, ...] = ENSAYOS_DE_DURABILIDAD
CLAVES_DE_DURABILIDAD_TEXTO: Tuple[str, ...] = ("abrasion",)
# Las que admiten el cero exacto: «no se detecto» es un resultado de ensayo
# legitimo en una concentracion. El pH y la resistividad no lo admiten.
CLAVES_DE_DURABILIDAD_CON_CERO: Tuple[str, ...] = (
    "sulfatos_suelo_ppm", "sulfatos_agua_ppm", "cloruros_ppm")

# --- T-7a --- LAS DIMENSIONES DECLARADAS DEL CABEZAL (INF-4.2), por el mismo
# archivo y por la misma razon que los ensayos de durabilidad: FUERA de
# `CLAVES_EXTERNAS`. Ninguna etapa las exige -- sin ellas rige la regla de
# 'predimensionamiento_cabezal' y la memoria dice «propuesta por regla» --,
# de modo que el pre-vuelo no las tiene que anunciar como faltas. Un objeto
# y no catorce claves: {"altura_total_m": 2.4, "salida": {...}}; la forma y
# el dominio los valida `M9.validar_cabezal_declarado` al CARGAR, y lo que
# viaja es su forma normalizada {"entrada": {...}, "salida": {...}}.
CLAVE_CABEZAL_DECLARADO = "cabezal_declarado"
CLAVES_DE_CABEZAL: Tuple[str, ...] = (CLAVE_CABEZAL_DECLARADO,)
ETAPA_DURABILIDAD = "matriz de durabilidad (Sec. 3.3)"
# --- T-5 --- Las dos etapas de la Fase 8 que la corrida registra aparte de
# las verificaciones F8.* de la Fase 5 (ver `_fase_8_conducto`).
ETAPA_ESTRUCTURAL_CONDUCTO = ("clase, calibre o perfil del conducto y relleno "
                              "maximo (items 1-2 y 5)")
ETAPA_DEMANDA_MARCO = "demanda de la losa superior del marco (12.11.2)"
# --- VE-5 (m8) --- El analisis y el armado del portico del marco (12.11),
# aparte de la demanda: sin el angulo de friccion del relleno se detiene el
# portico, y la demanda sigue.
ETAPA_PORTICO_MARCO = ("analisis y armado del portico del marco (AASHTO LRFD "
                       "12.11 y Seccion 5)")
# --- C6 --- La pasada con cartelas de la obra aceptada (`MD.pasada_con_
# cartelas`), cuando el portico las adopta.
ETAPA_PASADA_CON_CARTELAS = ("hidraulica con las cartelas del portico "
                             "(pasada con cartelas, paso 4.C)")

# --- T-6 --- La pendiente transversal de la plataforma en el cruce, cuando
# la seccion tipica la da (m/m: 0.02 = 2 %). Son datos del TRAZO, opcionales
# y sin valor por defecto; entran por --datos-externos, como `S_conducto`.
#   bombeo   >= 0: baja los DOS bordes de la plataforma respecto del eje.
#   peralte  con signo: positivo sube el borde del lado de la ENTRADA y baja
#            el de la salida (giro alrededor del eje); negativo, al reves.
# SON EXCLUYENTES EN UN MISMO PUNTO (auditor de T-6): una seccion tiene bombeo
# -- tangente o contraperalte, DG-2018 num. 304.05 -- o peralte -- curva, num.
# 304.06 --, nunca los dos. `cargar_datos_externos` lo comprueba sobre el par
# EFECTIVO de cada punto (el valor por punto pisa al global), con
# `M7.exigir_transversales_compatibles`, que es tambien la segunda linea
# dentro de M7. Un valor declarado en cero no cuenta: es como un punto en
# curva anula el bombeo declarado para todos.
CLAVES_TRANSVERSALES: Tuple[str, ...] = ("bombeo", "peralte")
CLAVES_EXTERNAS += CLAVES_TRANSVERSALES
# `bombeo` admite el cero como dato (plataforma sin bombeo, declarada
# como tal: es lo que declara un punto en curva) y `peralte` admite el cero
# y el signo. La tupla del cero es la de T-2, ampliada; la del signo es
# nueva, porque hasta T-6 ninguna clave externa numerica lo llevaba.
CLAVES_QUE_ADMITEN_CERO += CLAVES_TRANSVERSALES
# --- T-9 --- Las tres entradas de la Fase 10 que el CSV no trae (Familia B,
# trazo): el ancho de la faja que drena a la cuneta (m), la pendiente
# longitudinal de la cuneta (m/m) y la progresiva donde empieza el tramo de
# cuneta que descarga en el alivio (km). Opcionales y sin valor por defecto.
# La pendiente de la cuneta NO se deriva del CSV: la columna `cota_rasante`
# da la rasante solo en cada cruce, y la pendiente de la cuneta es la local
# del tramo (con sus curvas verticales), que el CSV no sostiene. La
# progresiva admite 0 (el 0+000 del eje).
CLAVES_CUNETA: Tuple[str, ...] = CLAVES_DE_LA_CUNETA + ("inicio_tramo_cuneta_km",)
CLAVES_EXTERNAS += CLAVES_CUNETA
CLAVES_QUE_ADMITEN_CERO += ("inicio_tramo_cuneta_km",)
# --- Fase 10 con bordillo (2026-12-02) --- Dos entradas mas de la Fase 10,
# opcionales y sin valor por defecto: la pendiente transversal junto al
# bordillo (m/m; la lee solo la Fase 10 con 'tipo_drenaje_longitudinal' =
# «bordillo») y la progresiva donde TERMINA el tramo del lado de
# progresivas mayores que descarga en el alivio (km; con ella VB1+ y VB2+
# miden ese tramo). La longitudinal junto al bordillo es `S_cuneta`.
CLAVES_BORDILLO: Tuple[str, ...] = ("Sx_bordillo", "fin_tramo_cuneta_km")
CLAVES_EXTERNAS += CLAVES_BORDILLO
CLAVES_CON_SIGNO: Tuple[str, ...] = ("peralte",)

# --- T-7b --- (cadena T; PUNTO 0, decision del dueño del 2026-11-13). LAS
# TRES ENTRADAS DE EXPEDIENTE DE V5 Y V8, por punto o globales, opcionales y
# SIN valor por defecto:
#
#   ancho_derecho_via_m    el ancho TOTAL de la faja del derecho de via en el
#       cruce (lo fija la resolucion que aprueba el derecho de via del tramo).
#       La lee V5 cuando el metodo de 'remanso_derecho_via' esta declarado.
#       Familias A y B: en la C V5 no aplica (la sustituye VC1).
#   Q_evento_extremo_m3s   el caudal del periodo de retorno de
#       'TR_evento_extremo' (estudio hidrologico). La lee V8.
#   TW_evento_extremo_m    el tirante del receptor en ese evento; admite 0
#       (salida libre). La lee V8.
#
# Las tres SON de `CLAVES_EXTERNAS` -- a diferencia de los ensayos de
# durabilidad y de las dimensiones del cabezal --: declarado el criterio de
# su verificacion, su ausencia DETIENE a nivel de expediente, y el pre-vuelo
# lo dice (`anticipo.datos_faltantes_por_punto`).
#
# Y desde las correcciones de T-7b (H2) una CUARTA, la del metodo de cota de
# V5 que la fuente sostiene (HDS-5 num. 2.2.5):
#
#   cota_afectacion_aguas_arriba_msnm   la cota del terreno o del bien a
#       proteger en el limite del derecho de via aguas arriba, de la
#       topografia del cruce. La lee V5 con el metodo «cota_de_afectacion».
#       Admite cero y signo: es una cota en msnm, no una longitud.
#
# Y desde VE-4d (ficha T7B-02) una QUINTA, la del desborde admitido de V8:
#
#   longitud_cresta_desborde_m   la longitud de la cresta por la que la
#       plataforma desborda, medida a lo largo de la via (la L de la Ec. 3.9
#       del HDS-5, con la curva en columpio como un solo tramo horizontal).
#       La lee V8 con 'umbral_no_colapso_evento_extremo' =
#       «desborde_admitido_con_terraplen_protegido». Sin techo: no hay
#       ninguno que derivar.
CLAVE_ANCHO_DERECHO_VIA = "ancho_derecho_via_m"
CLAVE_COTA_AFECTACION = "cota_afectacion_aguas_arriba_msnm"
CLAVE_Q_EVENTO_EXTREMO = "Q_evento_extremo_m3s"
CLAVE_TW_EVENTO_EXTREMO = "TW_evento_extremo_m"
# --- aud3 M-9 --- El tirante MINIMO del receptor que puede coincidir con el
# caudal de diseño (`M6.poza_de_enrocado_hec14`): HEC-14 dimensiona la poza
# con el TW mas bajo del rango. Opcional; admite 0 (salida libre).
CLAVE_TW_MINIMO = DATO_TW_MINIMO
# --- aud3 (cierre) --- El enrase del final del enrocado de salida con el
# terreno (objeto {cota_fin_msnm, perfil_terreno, fuente},
# `MC.validar_enrase`), donde no hay canal y el terreno queda sobre la
# solera. Opcional: mide su corte (`M12.renglones_enrase_enrocado`).
CLAVE_ENRASE_ENROCADO = "enrase_enrocado_salida"
# --- VE-4c --- (ficha T7B-01) Y una QUINTA, la del metodo del perfil de
# remanso de V5:
#
#   seccion_cauce_aproximacion   la seccion del cauce de APROXIMACION aguas
#       arriba del cruce, como objeto con los cinco campos de
#       `seccion_receptor_medida` (b_m, z_HV, S, n, altura_total_m), del
#       levantamiento del cauce. La lee V5 con el metodo
#       «perfil_de_remanso_paso_a_paso»: el paso directo corre sobre ella.
#       Familias A y B; opcional y sin valor por defecto.
CLAVE_SECCION_CAUCE_APROXIMACION = "seccion_cauce_aproximacion"
CLAVE_LONGITUD_CRESTA_DESBORDE = M5.CLAVE_LONGITUD_CRESTA_V8
CLAVES_DE_V5_Y_V8: Tuple[str, ...] = (CLAVE_ANCHO_DERECHO_VIA,
                                      CLAVE_Q_EVENTO_EXTREMO,
                                      CLAVE_TW_EVENTO_EXTREMO,
                                      CLAVE_COTA_AFECTACION,
                                      CLAVE_SECCION_CAUCE_APROXIMACION,
                                      CLAVE_LONGITUD_CRESTA_DESBORDE)
CLAVES_EXTERNAS += CLAVES_DE_V5_Y_V8
CLAVES_OBJETO += (CLAVE_SECCION_CAUCE_APROXIMACION,)
CLAVES_QUE_ADMITEN_CERO += (CLAVE_TW_EVENTO_EXTREMO, CLAVE_COTA_AFECTACION)
CLAVES_CON_SIGNO += (CLAVE_COTA_AFECTACION,)
CLAVES_EXTERNAS += (CLAVE_TW_MINIMO,)
EXTERNOS_CON_VIA_ALTERNA += (CLAVE_TW_MINIMO,)
CLAVES_QUE_ADMITEN_CERO += (CLAVE_TW_MINIMO,)
CLAVES_EXTERNAS += (CLAVE_ENRASE_ENROCADO,)
EXTERNOS_CON_VIA_ALTERNA += (CLAVE_ENRASE_ENROCADO,)
CLAVES_OBJETO += (CLAVE_ENRASE_ENROCADO,)
FAMILIAS_QUE_USAN[CLAVE_ANCHO_DERECHO_VIA] = (Familia.A, Familia.B)
FAMILIAS_QUE_USAN[CLAVE_COTA_AFECTACION] = (Familia.A, Familia.B)
FAMILIAS_QUE_USAN[CLAVE_SECCION_CAUCE_APROXIMACION] = (Familia.A, Familia.B)
# El criterio que hace EXIGIBLE cada una: mientras siga sin declarar, la
# verificacion se detiene antes, en el criterio, y el dato todavia no falta.
CRITERIO_QUE_EXIGE_LA_CLAVE: Dict[str, str] = {
    CLAVE_ANCHO_DERECHO_VIA: "remanso_derecho_via",
    CLAVE_COTA_AFECTACION: "remanso_derecho_via",
    CLAVE_SECCION_CAUCE_APROXIMACION: "remanso_derecho_via",
    CLAVE_Q_EVENTO_EXTREMO: "TR_evento_extremo",
    CLAVE_TW_EVENTO_EXTREMO: "TR_evento_extremo",
    CLAVE_LONGITUD_CRESTA_DESBORDE: "umbral_no_colapso_evento_extremo",
}
# Y, para las de V5, los METODOS declarados que la piden: cada metodo lee
# sus datos y no los del otro (correcciones de T-7b, H2). Desde VE-4c son
# tuplas: el ancho lo piden el embalse a nivel y el perfil de remanso, que
# ademas pide la seccion del cauce.
METODO_QUE_EXIGE_LA_CLAVE: Dict[str, Tuple[str, ...]] = {
    CLAVE_ANCHO_DERECHO_VIA: ("embalse_a_nivel",
                              "perfil_de_remanso_paso_a_paso"),
    CLAVE_COTA_AFECTACION: ("cota_de_afectacion",),
    CLAVE_SECCION_CAUCE_APROXIMACION: ("perfil_de_remanso_paso_a_paso",),
    # --- VE-4d --- y la de V8, la OPCION del umbral que la pide.
    CLAVE_LONGITUD_CRESTA_DESBORDE: (UMBRAL_V8_DESBORDE_ADMITIDO,),
}
# --- VE-5 fixve4 --- Y los criterios que la verificacion lee ANTES del que
# la hace exigible: con cualquiera de ellos vacio, la verificacion se detiene
# en el (bloque 1) y el dato todavia no falta. La cresta del desborde la pide
# el umbral de V8, pero V8 se detiene antes en 'TR_evento_extremo' (revision
# de la fusion de VE-4, hallazgo 7: el pre-vuelo la anunciaba como falta que
# detiene con solo el umbral declarado).
CRITERIOS_PREVIOS_DE_LA_CLAVE: Dict[str, Tuple[str, ...]] = {
    CLAVE_LONGITUD_CRESTA_DESBORDE: ("TR_evento_extremo",),
}
VERIFICACION_QUE_EXIGE_LA_CLAVE: Dict[str, str] = {
    CLAVE_ANCHO_DERECHO_VIA: "V5",
    CLAVE_COTA_AFECTACION: "V5",
    CLAVE_SECCION_CAUCE_APROXIMACION: "V5",
    CLAVE_Q_EVENTO_EXTREMO: "V8",
    CLAVE_TW_EVENTO_EXTREMO: "V8",
    CLAVE_LONGITUD_CRESTA_DESBORDE: "V8",
}
# --- VE-3.6 --- VC3 (Familia C): el desnivel F que el perfil del canal
# provee en el cruce (USBR, Design of Small Canal Structures, num. 2-6). Es
# dato del proyecto del CANAL, por punto, opcional y sin valor por defecto;
# admite el cero (el perfil no provee ninguno: VC3 exige no perder nada).
# --- VE-3.10 (decision del dueño, 2026-11-17) --- Sin el, el punto se
# DETIENE en el bucle de MD (`DatoFaltanteError` de VC3, en la posicion de
# VC1 y obligatorio a los dos alcances): hasta VE-3.10 VC3 no se evaluaba y
# 7.B lo avisaba, y la clave era una entrada con via alterna para el
# pre-vuelo. Hoy el pre-vuelo la anuncia como falta que DETIENE, con la
# etapa y el detalle del bloqueo (`DETALLE_FALTA_DESNIVEL_CANAL`, el texto de
# M5: uno solo).
CLAVE_DESNIVEL_PERFIL_CANAL = "desnivel_perfil_canal_m"
CLAVES_EXTERNAS += (CLAVE_DESNIVEL_PERFIL_CANAL,)
CLAVES_QUE_ADMITEN_CERO += (CLAVE_DESNIVEL_PERFIL_CANAL,)
FAMILIAS_QUE_USAN[CLAVE_DESNIVEL_PERFIL_CANAL] = (Familia.C,)
# --- generalizar-opciones-obra --- LAS OPCIONES DE LA OBRA: datos que el
# proyectista declara de UNA obra en --datos-externos y que viajan como campo
# del punto (`PuntoCritico.opciones`, `OpcionesDeObra`), llenado por
# `opciones_de_la_obra` al entrar a `correr_punto`. Ninguno es un criterio del
# proyecto ni se fija con una declaracion en caliente.
#
# VC1 (Familia C): el borde libre del canal de la obra. VC1 lo usa en lugar
# del criterio 'borde_libre_canal_m' [A]: el resguardo que el canal tiene hoy
# en el cruce, medido sobre su propia seccion (`seccion_receptor_medida`), en
# vez del 0.30-0.50 m del baden, que en canales de 0.30 a 0.60 m de alto no
# deja ninguna carga. No pasa por la banda del criterio: es un dato del
# cruce, no una eleccion dentro de ella. Opcional; admite el cero.
CLAVE_BORDE_LIBRE_CANAL_DEL_PUNTO = "borde_libre_canal_del_punto_m"
CLAVES_EXTERNAS += (CLAVE_BORDE_LIBRE_CANAL_DEL_PUNTO,)
CLAVES_QUE_ADMITEN_CERO += (CLAVE_BORDE_LIBRE_CANAL_DEL_PUNTO,)
FAMILIAS_QUE_USAN[CLAVE_BORDE_LIBRE_CANAL_DEL_PUNTO] = (Familia.C,)
# VC3 (Familia C): la carga de velocidad del canal en el cruce DECLARADA a
# mano. VC3 la calcula con el caudal y la seccion medida del canal
# (`M5.carga_velocidad_canal`); el valor declarado solo la reemplaza.
# Opcional; admite el cero.
CLAVE_CARGA_VELOCIDAD_CANAL = "carga_velocidad_canal_m"
CLAVES_EXTERNAS += (CLAVE_CARGA_VELOCIDAD_CANAL,)
CLAVES_QUE_ADMITEN_CERO += (CLAVE_CARGA_VELOCIDAD_CANAL,)
FAMILIAS_QUE_USAN[CLAVE_CARGA_VELOCIDAD_CANAL] = (Familia.C,)
# Familias A y B: la obra prueba el MARCO de concreto (grilla
# 'secciones_cajon_normalizadas') en lugar de los tubos (M2, `_prueba_marco`).
# true, el marco; false, solo tubos; sin declarar, lo que diga la familia.
CLAVE_CONDUCTO_MARCO = "conducto_marco_del_punto"
CLAVES_EXTERNAS += (CLAVE_CONDUCTO_MARCO,)
FAMILIAS_QUE_USAN[CLAVE_CONDUCTO_MARCO] = (Familia.A, Familia.B)
CLAVES_BOOLEANAS += (CLAVE_CONDUCTO_MARCO,)
# --- cobertura a lo largo del conducto --- El perfil de la via sobre el eje
# del conducto: [[distancia_m, cota_rasante_m], ...], con la distancia en
# planta desde la boca de entrada y solo bajo la calzada. Con el, G1 revisa
# la cobertura en todos sus puntos con la clave a su pendiente y el relleno
# de V7 y de la Fase 8 sale del perfil (`M5.perfil_de_cobertura`). Opcional:
# sin el, la cobertura se mide en el cruce, como siempre.
CLAVE_PERFIL_VIA = "perfil_via_sobre_conducto"
CLAVES_EXTERNAS += (CLAVE_PERFIL_VIA,)
EXTERNOS_CON_VIA_ALTERNA += (CLAVE_PERFIL_VIA,)
# --- losa portante --- La losa superior del marco soporta directamente el
# pavimento y la obra lleva losas de aproximacion: la condicion de la
# excepcion de V4 (`M5.excepcion_losa_portante`). Opcional, booleano; solo
# rige en un marco.
CLAVE_LOSA_PORTANTE = "losa_portante_del_punto"
CLAVES_EXTERNAS += (CLAVE_LOSA_PORTANTE,)
CLAVES_BOOLEANAS += (CLAVE_LOSA_PORTANTE,)
EXTERNOS_CON_VIA_ALTERNA += (CLAVE_LOSA_PORTANTE,)
# --- arreglos de fallas, punto 1 --- La calzada del extremo de entrada del
# perfil de la via es OTRA via (un ramal, una glorieta) que confina el
# embalse, con el eje detras de su terraplen: V4 se mide contra su
# subrasante aunque sea mas alta que la del cruce, con tope en la del cruce
# (`M5.subrasante_de_v4`). Opcional, booleano; solo con el perfil.
CLAVE_VIA_CONFINA_EMBALSE = "via_de_entrada_confina_embalse_del_punto"
CLAVES_EXTERNAS += (CLAVE_VIA_CONFINA_EMBALSE,)
CLAVES_BOOLEANAS += (CLAVE_VIA_CONFINA_EMBALSE,)
EXTERNOS_CON_VIA_ALTERNA += (CLAVE_VIA_CONFINA_EMBALSE,)
# --- caja de entrada (paso 4) --- La caja de entrada de la obra, que
# reemplaza al cabezal de entrada: un objeto con la cota de su borde, su
# ancho y su largo libres, por donde le llega el agua, el espesor de sus
# paredes y losa y, opcionales, el largo de cresta y la fuente de las medidas
# (`validar_caja_entrada`). Sin ella, cabezal con aleros, como siempre.
CLAVE_CAJA_ENTRADA = "caja_entrada_del_punto"
CLAVES_EXTERNAS += (CLAVE_CAJA_ENTRADA,)
EXTERNOS_CON_VIA_ALTERNA += (CLAVE_CAJA_ENTRADA,)
CLAVES_OBJETO += (CLAVE_CAJA_ENTRADA,)
CAMPOS_CAJA_ENTRADA_OBLIGATORIOS: Tuple[str, ...] = (
    "cota_borde_msnm", "ancho_interior_m", "largo_interior_m", "alimentacion",
    "espesor_m")
CAMPOS_CAJA_ENTRADA_OPCIONALES: Tuple[str, ...] = ("perimetro_vertedero_m",
                                                   "fuente")
# La caja es la boca de una alcantarilla de tubo o de marco de las Familias A
# y B; el paso de canal de la Familia C no tiene embocadura que reemplazar
# (el pre-vuelo avisa de un dato que la familia no usa).
FAMILIAS_QUE_USAN[CLAVE_CAJA_ENTRADA] = (Familia.A, Familia.B)
# --- aud2 (pre-vuelo de iter17) --- De donde sale la `cota_fondo_entrada`
# que la fila del CSV trae: un objeto con `tipo` («medida» o «de_proyecto»,
# `ORIGENES_COTA_DEL_CSV`) y `fuente` (el documento, con su seccion). Sin el,
# la columna es lo que su contrato dice: una nivelacion. Las tres familias.
CLAVE_ORIGEN_COTA_ENTRADA_DEL_PUNTO = "origen_cota_fondo_entrada_del_punto"
CLAVES_EXTERNAS += (CLAVE_ORIGEN_COTA_ENTRADA_DEL_PUNTO,)
EXTERNOS_CON_VIA_ALTERNA += (CLAVE_ORIGEN_COTA_ENTRADA_DEL_PUNTO,)
CLAVES_OBJETO += (CLAVE_ORIGEN_COTA_ENTRADA_DEL_PUNTO,)
# --- cierre de E4/E5 (D1) --- La losa de entrega de la obra, monolitica con
# las zapatas de los aleros y, si la obra es un marco, con el: arriostra un
# alero contra el otro (`M9_cabezal.arriostre`). Sin ella, cada muro resiste
# solo su empuje, como siempre.
CLAVE_LOSA_ARRIOSTRANTE = DATO_LOSA_ARRIOSTRANTE
CLAVES_EXTERNAS += (CLAVE_LOSA_ARRIOSTRANTE,)
EXTERNOS_CON_VIA_ALTERNA += (CLAVE_LOSA_ARRIOSTRANTE,)
CLAVES_OBJETO += (CLAVE_LOSA_ARRIOSTRANTE,)
CAMPOS_LOSA_ARRIOSTRANTE: Tuple[str, ...] = ("unida_al_marco", "documento",
                                             "fecha", "metodo")
CAMPOS_LOSA_ARRIOSTRANTE_OPCIONALES: Tuple[str, ...] = (
    "extremos", "acero_transversal_mm2_m")
CAMPOS_ORIGEN_COTA_ENTRADA: Tuple[str, ...] = ("tipo", "fuente")
# --- canales excavados --- El canal excavado de entrada y el de salida de la
# obra: un objeto con su longitud, su seccion trapecial (solera y talud), las
# cotas de fondo en sus dos extremos en el sentido del agua, el perfil del
# terreno a lo largo de su traza, la fila y la columna de la Tabla Nº 11, el
# material de corte de la Tabla 304.10 del DG-2018 y, opcionales, el
# revestimiento, el nivel del receptor (solo el de salida) y la fuente
# (`MC.validar_canal`). Sin ellos la obra no tiene canal y nada cambia: el
# canal se COMPRUEBA contra la obra (`_fase_7_canales`), no la cambia. Solo
# Familias A y B: el paso de canal de la Familia C cruza el canal mismo.
CLAVE_CANAL_ENTRADA = "canal_entrada_del_punto"
CLAVE_CANAL_SALIDA = "canal_salida_del_punto"
EXTREMO_DE_LA_CLAVE_CANAL: Dict[str, str] = {
    CLAVE_CANAL_ENTRADA: MC.EXTREMO_CANAL_ENTRADA,
    CLAVE_CANAL_SALIDA: MC.EXTREMO_CANAL_SALIDA,
}
CLAVES_CANAL: Tuple[str, ...] = tuple(EXTREMO_DE_LA_CLAVE_CANAL)
CLAVES_EXTERNAS += CLAVES_CANAL
EXTERNOS_CON_VIA_ALTERNA += CLAVES_CANAL
CLAVES_OBJETO += CLAVES_CANAL
for _clave_canal in CLAVES_CANAL:
    FAMILIAS_QUE_USAN[_clave_canal] = (Familia.A, Familia.B)
del _clave_canal
FASE_CANALES = "Fase 7 - Canales excavados de entrada y salida (MC)"
ETAPA_CANAL = MC.ETAPA_CANAL
ETAPA_METRADO_CANAL = {
    MC.EXTREMO_CANAL_ENTRADA: "metrado del canal de entrada (EG-2013 208, "
                              "209 y 510)",
    MC.EXTREMO_CANAL_SALIDA: "metrado del canal de salida (EG-2013 208, 209 "
                             "y 510)",
}
# El canto del marco de la obra: gana sobre 'espesor_pared_cajon' [A] en esa
# obra (M2, `con_canto_de_la_obra`), de modo que el marco grande que pide mas
# canto (A2) no engrosa los chicos. Pasa por la banda del criterio EN LA
# PUERTA (`_dato_externo`, con `ca.verificar_declaracion`).
CLAVE_ESPESOR_PARED_DEL_PUNTO = "espesor_pared_cajon_del_punto_m"
CRITERIO_ESPESOR_PARED_CAJON = "espesor_pared_cajon"
CLAVES_EXTERNAS += (CLAVE_ESPESOR_PARED_DEL_PUNTO,)
# Los barriles de la obra: tubos en paralelo o celdas del marco, de 1 al tope
# 'n_barriles_max_obra' [A], cada uno con Q/N (HDS-5 num. 5.4.3). Gana sobre
# 'n_celdas_cajon' en el marco y fija los tubos en paralelo en las Familias A
# y B; con la busqueda activa, la obra que no lo declara prueba de 1 al tope.
CLAVE_N_BARRILES_DEL_PUNTO = "n_barriles_del_punto"
CLAVES_EXTERNAS += (CLAVE_N_BARRILES_DEL_PUNTO,)
# La embocadura de la obra: escuadra, bisel, aletas o mitered, que M2 traduce
# a su fila de la Tabla A.1 y de la Tabla C.2 del HDS-5 segun el conducto
# (`M2.EMBOCADURAS_DEL_TUBO`, `M2.EMBOCADURAS_DEL_MARCO`); el cabezal (M9) y
# la proteccion de entrada (M6) la siguen. Con la busqueda activa, la obra
# que no la declara las prueba en orden.
CLAVE_EMBOCADURA_DEL_PUNTO = "embocadura_conducto_del_punto"
CLAVES_EXTERNAS += (CLAVE_EMBOCADURA_DEL_PUNTO,)
CLAVES_TEXTO += (CLAVE_EMBOCADURA_DEL_PUNTO,)
EXTERNOS_CON_VIA_ALTERNA += (CLAVE_N_BARRILES_DEL_PUNTO,
                             CLAVE_EMBOCADURA_DEL_PUNTO)
# --- cierre C1 --- La serie de marcos de la obra: un objeto
# {"serie": [[B, H], ...], "motivo": "..."}, con el motivo obligatorio; un
# solo par es una seccion declarada. Gana sobre
# 'secciones_cajon_normalizadas' SOLO en esa obra (M2, `catalogo_de_la_obra`)
# y la memoria dice que la seccion es «declarada por la obra», con el
# motivo. Las tres familias: en la A y la B exige el marco declarado
# (`conducto_marco_del_punto` = true), porque una serie de marcos en una obra
# de tubos no se aplicaria. Opcional: sin ella rige la serie del proyecto.
CLAVE_SECCIONES_DEL_PUNTO = M2.DATO_SECCIONES_CAJON_DE_LA_OBRA
CAMPOS_SECCIONES_DEL_PUNTO: Tuple[str, ...] = ("serie", "motivo")
CLAVES_EXTERNAS += (CLAVE_SECCIONES_DEL_PUNTO,)
CLAVES_OBJETO += (CLAVE_SECCIONES_DEL_PUNTO,)
EXTERNOS_CON_VIA_ALTERNA += (CLAVE_SECCIONES_DEL_PUNTO,)
FAMILIAS_QUE_USAN[CLAVE_SECCIONES_DEL_PUNTO] = (Familia.A, Familia.B,
                                                Familia.C)
# --- VE-5 (lote m45, item 18; fichas EXT-2-01 y T3-05) --- V6: SI EL CAUCE
# DEL PUNTO ARRASTRA palizada, troncos o material de cauce. El Manual (num.
# 4.1.1.3.4 a), pag. impresa 72, PDF 75; cita MC_HHD.4.1.1.3.4a#MULTIPLES)
# pide que el diseño de alcantarillas multiples «tenga en cuenta la
# capacidad de arrastre del curso natural», recomendando seccion libre sin
# subdivisiones. Es un [S] POR PUNTO (inspeccion del cauce), booleano, por
# punto o global, opcional y sin valor por defecto. Lo lee V6 solo cuando
# el punto tiene mas de una celda: con `false` la multicelda se acepta; con
# `true` o sin declarar, no. No hay fila en FAMILIAS_QUE_USAN: V6 corre en
# las tres familias. Y no es una falta para el pre-vuelo: sin el dato V6 no
# se detiene, rechaza la multicelda (el lado de la recomendacion), de modo
# que va con las de via alterna.
CLAVE_ARRASTRE_DE_SOLIDOS = M5.CLAVE_ARRASTRE_DE_SOLIDOS
CLAVES_BOOLEANAS += (CLAVE_ARRASTRE_DE_SOLIDOS,)
CLAVES_EXTERNAS += (CLAVE_ARRASTRE_DE_SOLIDOS,)
EXTERNOS_CON_VIA_ALTERNA += (CLAVE_ARRASTRE_DE_SOLIDOS,)
ETAPA_BUCLE_DE_MD = "material y diametro (bucle de MD)"
DETALLE_FALTA_DESNIVEL_CANAL = M5.DETALLE_FALTA_DESNIVEL_CANAL
# --- T-7b --- EL SUELO DE FUNDACION DEL CABEZAL, POR PUNTO: los mismos
# campos del criterio de corredor 'c_phi_fundacion' (cohesivo, c_kpa,
# phi_grados, gamma_kn_m3, y los opcionales q_n_kpa y q_adm_kpa), para la
# calicata de ESE cruce; gana sobre el
# criterio. Va con `cabezal_declarado`, FUERA de `CLAVES_EXTERNAS`: sin el
# rige el criterio de corredor, y si tampoco esta, la estabilidad se detiene
# en el criterio. Lo valida `M9.validar_suelo_fundacion_del_punto` al CARGAR,
# con la traza de su documento (aud2 M-05).
CLAVE_SUELO_FUNDACION = "suelo_fundacion"
CLAVES_DE_CABEZAL += (CLAVE_SUELO_FUNDACION,)
# --- VE-4a --- EL RESULTADO DECLARADO DE E4 Y E5 (estabilidad global del
# muro y del talud), POR PUNTO Y POR CABEZAL, con la traza del documento del
# EMS o del analisis externo (ficha T7B-07): el programa no lo calcula, lo
# contrasta. Va con `suelo_fundacion`, FUERA de `CLAVES_EXTERNAS`: sin el,
# E4 y E5 siguen diferidas y nada se detiene. Lo valida
# `M9.validar_estabilidad_global_declarada` al CARGAR. Y es la unica clave
# del cabezal que NO admite `globales`: un factor de seguridad es de la
# seccion analizada de un cabezal concreto, no de todos los puntos.
CLAVE_ESTABILIDAD_GLOBAL_DECLARADA = "estabilidad_global_declarada"
CLAVES_DE_CABEZAL += (CLAVE_ESTABILIDAD_GLOBAL_DECLARADA,)
CLAVES_SOLO_POR_PUNTO: Tuple[str, ...] = (CLAVE_ESTABILIDAD_GLOBAL_DECLARADA,)
# --- VE-6 (lote M9, item 28; fichas T7B-11 y VE6M9-04) --- LA ORIENTACION DEL
# MURO FRENTE AL TRAFICO Y LA DISTANCIA DEL BORDE DE CALZADA AL TRASDOS, POR
# PUNTO (o en `globales`) y por extremo si hace falta: ganan sobre los dos [S]
# de corredor de `datos_sitio`. Van con `cabezal_declarado`, FUERA de
# `CLAVES_EXTERNAS`: sin ellas rige el corredor. Las valida
# `M9.validar_sobrecarga_del_punto` al CARGAR, y `fundir_sobrecarga_del_punto`
# las pasa a M9 dentro de lo declarado del cabezal de cada extremo.
CLAVE_ORIENTACION_DEL_PUNTO = CAMPO_ORIENTACION_DEL_PUNTO
CLAVE_DISTANCIA_BORDE_DEL_PUNTO = CAMPO_DISTANCIA_BORDE_DEL_PUNTO
CLAVES_DE_CABEZAL += (CLAVE_ORIENTACION_DEL_PUNTO,
                      CLAVE_DISTANCIA_BORDE_DEL_PUNTO)
# --- VE-7 (lote A, A2; triaje VE-7 de Fable) --- LA EMBOCADURA DEL MARCO
# DECLARADA POR PUNTO, {"carta": ..., "ke": ...}: SOLO por punto (es del
# esviaje de ese cruce) y FUERA de `CLAVES_EXTERNAS` (sin ella rigen las de
# proyecto). La valida `M9.validar_embocadura_cajon_del_punto` al CARGAR y
# `correr_punto` la aplica en caliente mientras corre ESE punto.
CLAVE_EMBOCADURA_CAJON_DEL_PUNTO = DATO_EMBOCADURA_CAJON_DEL_PUNTO
CLAVES_DE_CABEZAL += (CLAVE_EMBOCADURA_CAJON_DEL_PUNTO,)
CLAVES_SOLO_POR_PUNTO += (CLAVE_EMBOCADURA_CAJON_DEL_PUNTO,)
# --- VE-7 (lote A, A5; fichas VE5M9-02 y VE3-15) --- EL EMPUJE SISMICO
# DECLARADO por un analisis externo (GLE de A11.3.3, o con la presion
# hidrodinamica del relleno muy abierto), por punto y por cabezal, con su
# traza: el patron de `estabilidad_global_declarada`. SOLO se consume donde
# el ensamble no puede calcular el empuje. La valida
# `M9.validar_empuje_sismico_declarado` al CARGAR.
CLAVE_EMPUJE_SISMICO_DECLARADO = DATO_EMPUJE_SISMICO
CLAVES_DE_CABEZAL += (CLAVE_EMPUJE_SISMICO_DECLARADO,)
CLAVES_SOLO_POR_PUNTO += (CLAVE_EMPUJE_SISMICO_DECLARADO,)
# --- VE-7 (lote A, A6; ficha VE5M9-03) --- LA GEOMETRIA DEL TALUD DE
# DELANTE DEL CABEZAL, POR PUNTO (o en `globales`) y por extremo si hace
# falta: gana al [S] de corredor 'talud_delante_del_cabezal'. La valida
# `M9.validar_talud_delante_del_punto` (el validador del [S]) al CARGAR.
CLAVE_TALUD_DELANTE_DEL_PUNTO = DATO_TALUD_DELANTE_DEL_PUNTO
CLAVES_DE_CABEZAL += (CLAVE_TALUD_DELANTE_DEL_PUNTO,)


def fundir_sobrecarga_del_punto(declarados: Optional[dict], *,
                                orientacion: Optional[dict],
                                distancia: Optional[dict]) -> Optional[dict]:
    """
    --- VE-6 --- Lo declarado del cabezal de cada extremo (la forma
    normalizada de `cabezal_declarado`, o nada) con la orientacion y la
    distancia del punto para ESE extremo, si las hay. Sin ninguna de las
    tres cosas, None (la regla y el corredor rigen).
    """
    if declarados is None and orientacion is None and distancia is None:
        return None
    fundido = {e: dict((declarados or {}).get(e, {}))
               for e in CAMPOS_EXTREMOS}
    for campo, valores in ((CLAVE_ORIENTACION_DEL_PUNTO, orientacion),
                           (CLAVE_DISTANCIA_BORDE_DEL_PUNTO, distancia)):
        for e in CAMPOS_EXTREMOS:
            if valores is not None and valores.get(e) is not None:
                fundido[e][campo] = valores[e]
    return fundido
# --- VE-5 (lote catlic) --- EL RESULTADO DE LA EVALUACION DE LICUEFACCION
# DEL EMS (E.050 38.3), por punto o en `globales` (el del punto gana): FUERA
# de `CLAVES_EXTERNAS` porque solo lo pide la Fase 0-bis, a expediente y
# donde AASHTO 10.5.4.2 exige la evaluacion. Lo valida
# `ML.validar_licuefaccion_declarada` al CARGAR.
CLAVE_LICUEFACCION_EMS = ML.CLAVE_LICUEFACCION_EMS
CLAVES_DE_LICUEFACCION: Tuple[str, ...] = (CLAVE_LICUEFACCION_EMS,)
# --- desempeño de la licuacion (2026-12-08) --- EL SUELO LATERAL DEL CONDUCTO
# BAJO EL FREATICO, cuando el proyecto lo reemplaza por uno que no es el
# natural licuable (fila V7-L). SOLO por punto: es el relleno de UNA obra.
# Lo valida `ML.validar_suelo_lateral` al CARGAR.
CLAVE_SUELO_LATERAL_BAJO_NF = ML.CLAVE_SUELO_LATERAL
CLAVES_DE_LICUEFACCION += (CLAVE_SUELO_LATERAL_BAJO_NF,)
# --- almacenamiento-terraplen (2026-12-06; ficha TPE-01) --- LA CURVA
# COTA-VOLUMEN DEL EMBALSE AL PIE DEL TERRAPLEN, por punto: dato de sitio [S]
# con su trazabilidad (`MH.validar_curva_cota_volumen` la valida al CARGAR).
# FUERA de `CLAVES_EXTERNAS` por la misma razon que los datos del cabezal:
# ninguna etapa la exige. Solo la lee el transito por embalse
# ('almacenamiento_aguas_arriba' = «transito_por_embalse»), y una obra sin
# curva no se transita: el pico del racional entra entero y el punto lo
# avisa.
CLAVES_DE_TRANSITO: Tuple[str, ...] = (CLAVE_CURVA_COTA_VOLUMEN,)
# Sin fila en `FAMILIAS_QUE_USAN`: esa tabla anota los campos de
# `CLAVES_EXTERNAS` en la ventana, y esta clave no es uno de ellos. Que solo
# la Familia A se transita lo decide `_transito_del_punto`.
# SOLO por punto: la curva es del embalse de UNA obra (su tramo, su fondo de
# entrada). Una curva en `globales` le daria a cada obra el almacenamiento de
# otra, y en terreno plano, con fondos parecidos, pasaria la comprobacion del
# fondo de entrada sin que nada lo dijera.
CLAVES_SOLO_POR_PUNTO += (CLAVE_CURVA_COTA_VOLUMEN,)
CLAVES_SOLO_POR_PUNTO += (CLAVE_SUELO_LATERAL_BAJO_NF,)
# --- cierre de condiciones (2026-12-08) --- LA PROCEDENCIA DE UN CAUDAL
# DECLARADO, por partes (`MH.validar_procedencia_caudal`): FUERA de
# `CLAVES_EXTERNAS` porque ninguna etapa la exige; la imprime el punto y la
# lee la fila 3.2 del Tablero 3. SOLO por punto: es el caudal de una obra.
CLAVES_DE_PROCEDENCIA: Tuple[str, ...] = (CLAVE_PROCEDENCIA_CAUDAL,)
CLAVES_SOLO_POR_PUNTO += (CLAVE_PROCEDENCIA_CAUDAL,)
ETAPA_TRANSITO = ("hidrograma de entrada y transito por embalse al pie del "
                  "terraplen")
DETALLE_TRANSITO_SIN_COTA = (
    "el transito por embalse ('almacenamiento_aguas_arriba') esta declarado "
    "y la obra trae su curva cota-volumen: no aprovecha una reduccion que "
    "inunde por encima de la cota de afectacion aguas arriba, y sin ella el "
    "punto se detiene antes del bucle de MD")


def transito_exige_cota_de_afectacion(id_punto: str,
                                      familia: Optional[Familia],
                                      externos: "DatosExternos",
                                      caudal_calculado: bool) -> bool:
    """
    --- almacenamiento-terraplen (auditoria en frio) --- Si el transito por
    embalse va a pedir la cota de afectacion de este punto: obra de la
    Familia A con caudal de la Fase 1-bis, curva cota-volumen declarada y el
    criterio en «transito_por_embalse». Es la regla del anticipo (Pestaña 1)
    para el `DatoFaltanteError` de `_transito_del_punto`; lee el criterio
    sin registrar uso.
    """
    if familia is not Familia.A or not caudal_calculado:
        return False
    if externos.dato(id_punto, CLAVE_CURVA_COTA_VOLUMEN) is None:
        return False
    return (ca.criterio_efectivo(MH.CRITERIO_ALMACENAMIENTO).valor
            == ALMACENAMIENTO_TRANSITO)
FASE_LICUEFACCION = "Fase 0-bis - Licuefaccion (ML)"
ETAPA_LICUEFACCION = ML.ETAPA_LICUEFACCION
# --- VE-6 (dictamen Fable) --- LAS FASES CUYO BLOQUEO PUEDE DEJAR A UN
# PUNTO SIN 7.A, por SELECCION POSITIVA. La fila del cuadro de
# compatibilidad (`_fase_11_compatibilidad`) dice por que un punto no tiene
# tamizado, y el motivo solo puede venir de las fases que lo producen: la
# carga, la clasificacion, la hidrologia, el bucle de MD (que incluye la
# durabilidad, que lo detiene) y 7.B. Hasta el dictamen la regla era la
# contraria --«todo menos la Fase 0-bis»-- y un bloqueo lateral cualquiera
# (los techos de transcripcion de la Fase 6, que se anotan antes que nada,
# o la proteccion, que va antes de 7.B) pasaba por motivo. Una fase nueva
# no entra en el motivo hasta que alguien la ponga aqui.
FASES_QUE_LLEVAN_A_7A: Tuple[str, ...] = (
    FASE_CARGA, FASE_CLASIFICACION, FASE_HIDROLOGIA, FASE_DISENO,
    FASE_GEOMETRIA)
# El complemento, para quien lee los bloqueos del bucle de MD (los tests de
# VE-2 y VE-3): las fases que se registran AL LADO del dimensionado sin
# detenerlo ni anteponerse a sus faltas. La Fase 0-bis es la que lo motivo:
# el riesgo de licuefaccion es del terreno de fundacion y del terraplen
# (AASHTO LRFD 10.5.4.2, PDF 1323; E.050 38.3) y su falta impide cerrar el
# EXPEDIENTE, pero la corrida sigue y dice tambien las faltas de las Fases 2
# a 11 (fichas VE5-CAT-03 y VE6-02).
FASES_AL_MARGEN_DEL_DIMENSIONADO: Tuple[str, ...] = (
    FASE_LICUEFACCION, FASE_PROTECCION, FASE_ESTRUCTURAL, FASE_CABEZAL,
    FASE_ALIVIO, FASE_METRADOS, FASE_CANALES)
# --- VE-6 (dictamen Fable) --- Lo que el punto dice de su cabezal mientras
# la Fase 0-bis siga abierta. Solo un aviso: no cambia ningun resultado.
AVISO_CIMENTACION_PROVISIONAL = (
    "la verificacion de la cimentacion del cabezal (Fase 9: capacidad "
    "portante y deslizamiento) es PROVISIONAL mientras la Fase "
    "0-bis siga abierta: AASHTO LRFD 10.5.4.2 exige evaluar la licuefaccion "
    "y el EMS no ha declarado su resultado (o declara que licua sin "
    "mitigacion); un suelo que licua invalida esa verificacion")
# A nivel de perfil la Fase 0-bis declara el condicionante y remite la
# solucion al expediente (v8, Fase 0-bis, punto 3).
MENSAJE_LICUEFACCION_DIFERIDA = (
    "la evaluacion de licuefaccion (AASHTO 10.5.4.2) es el condicionante "
    "mayor del proyecto y su resultado lo declara el EMS (E.050 38.3): a "
    "nivel de perfil se declara el condicionante y se remite al expediente, "
    "donde la Fase 0-bis lo exige. Ensayo: SPT de al menos 15 m con ensayo "
    "cada 1 m (E.050 38.4.3). Disponible con --alcance expediente")
# Lo que el pre-vuelo dice de la falta (PF-2): estima DE MAS, porque la
# zona leida y el NF del punto pueden hacer que 10.5.4.2 no la exija.
DETALLE_FALTA_LICUEFACCION = (
    "Resultado de la evaluacion de licuefaccion del EMS (E.050 38.3). A "
    "nivel de expediente la Fase 0-bis lo exige donde AASHTO 10.5.4.2 exige "
    "la evaluacion: zona sismica 3 o 4 (sin leer no se supone 1 ni 2), NF "
    "en los 50 ft superiores y suelo que solo el EMS puede descartar. No "
    "detiene si la zona leida es 1 o 2 o el NF del punto esta mas hondo")
DETALLE_FALTA_MITIGACION = (
    "El EMS declara que el suelo licua y no declara la medida de mitigacion: "
    "la Fase 0-bis no deja cerrar el expediente sin ella")

# La geometria del cabezal es del proyecto entero, no de un punto: Sec. 9 no
# dimensiona un cabezal por punto y el criterio que la declara es uno solo.
NOTA_ESTABILIDAD_CABEZAL = (
    "La estabilidad del cabezal (E1 a E3) se ensambla POR PUNTO y por "
    "cabezal, en la Fase 9 de cada punto dimensionado (T-7b, "
    "M9.ensamble_estabilidad), y en DOS MARCOS que no se cruzan: el de "
    "estados limite de AASHTO LRFD 11.6 -- cargas factoradas contra "
    "resistencias minoradas, y la excentricidad de la resultante en lugar "
    "del volteo -- y el de factores de seguridad de E.050, por analogia, "
    "sobre cargas de servicio. Cual rige lo declara "
    "'marco_estabilidad_cabezal' [A]; las verificaciones del otro informan. "
    "La excentricidad bajo sismo, que antes era la fila suelta E6, es la "
    "fila E2 del marco LRFD en condicion sismica. E4 y E5 -- estabilidad "
    "global del muro y del talud -- NO las calcula este programa: quedan "
    "diferidas al estudio de suelos (fuera del alcance del programa), y "
    "cada punto lo dice, "
    "salvo que el punto declare el factor de seguridad del analisis externo "
    "(`estabilidad_global_declarada`, con su documento), que se contrasta "
    "en los dos marcos (VE-4a). Detras de "
    "la estabilidad, y con la misma geometria, cada cabezal se ARMA (T-7c, "
    "M9.armar_elemento): la resistencia de la pantalla, de la zapata y de "
    "los aleros se verifica con AASHTO LRFD Seccion 5 y E.060 se calcula al "
    "lado como contraste, por analogia; el cabezal de gravedad se verifica "
    "como concreto ciclopeo. Aqui, del "
    "proyecto, van las piezas que no dependen del punto: la cadena sismica "
    "(9.2), los recubrimientos (9.4) y las cuantias minimas de referencia. "
    "Que funciones de M9 quedan sin llamador de produccion, y por que cada "
    "una, se declara en UN SOLO SITIO -- M9.FUNCIONES_SIN_CONSUMIDOR -- y "
    "esta CLI lo lee de alli en vez de repetirlo."
)



# ===========================================================================
# Como el informe ESCRIBE una magnitud
# ===========================================================================
# `_fmt` y `DECIMALES_FACTOR` vivian en la CLI como formato del volcado a
# consola. Se mudaron con el servicio (EXT-9) porque no solo formatean el
# volcado: escriben los MENSAJES de dos bloqueos que forman parte del informe
# --- el «metodo no evaluable» de la carga HW (`_compuerta_metodo_h_o`) y el
# valor rechazado que `_valor_descartado` devuelve al remitente --- y esos
# textos viajan al JSON y a la memoria por cualquiera de las dos puertas. El
# volcado de texto de `cli.py` los sigue usando, importados de aqui.
DECIMALES_FACTOR = 2            # decimales con que se escribe un cociente HW/D


def _fmt(valor: Any, decimales: int = 3) -> str:   # literal-ok: decimales con que el informe escribe una magnitud
    """Un numero con decimales fijos; cualquier otra cosa, tal como viene."""
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        return str(valor)
    if isinstance(valor, float) and not math.isfinite(valor):
        return repr(valor)
    return f"{float(valor):.{decimales}f}"



# ===========================================================================
# Datos declarados que no vienen del CSV
# ===========================================================================

@dataclass(frozen=True)
class DatoDeclarado:
    """
    Un dato de entrada que no es columna de Sec. 1.2, con su procedencia.

    `origen` viaja siempre: la memoria tiene que poder decir si la luz de un
    punto salio del JSON del expediente, de una bandera de la corrida o -- en
    el caso de TW -- de un criterio adoptado.
    """

    nombre: str
    valor: Any
    origen: str


class DatosExternos:
    """
    Los datos de `--datos-externos` y de las banderas, resueltos por punto.

    Un valor por punto pisa al global, y el global pisa a nada: si no hay
    ninguno, `dato()` devuelve None y la etapa que lo necesitaba se bloquea
    con el motivo escrito. No hay defaults.
    """

    def __init__(self, globales: Dict[str, DatoDeclarado],
                 por_punto: Dict[str, Dict[str, DatoDeclarado]]) -> None:
        self.globales = globales
        self.por_punto = por_punto

    def dato(self, id_punto: str, clave: str) -> Optional[DatoDeclarado]:
        propio = self.por_punto.get(id_punto, {}).get(clave)
        return propio if propio is not None else self.globales.get(clave)

    def valor(self, id_punto: str, clave: str) -> Optional[Any]:
        dato = self.dato(id_punto, clave)
        return None if dato is None else dato.valor

    def ids_declarados(self) -> Tuple[str, ...]:
        return tuple(sorted(self.por_punto))


def _dato_externo(clave: str, bruto: Any, origen: str) -> DatoDeclarado:
    """
    Valida un dato declarado segun su clave. Los de texto se comprueban solo
    como texto no vacio: el juego de valores admitidos lo conoce el modulo que
    los consume (M1 valida `categoria_tr` contra la Tabla N 02) y repetirlo
    aqui seria una segunda fuente de verdad.
    """
    if clave in CLAVES_DE_DURABILIDAD:
        return _dato_de_durabilidad(clave, bruto, origen)
    if clave == CLAVE_CABEZAL_DECLARADO:
        # --- T-7a --- forma y dominio en la puerta; viaja normalizado.
        return DatoDeclarado(nombre=clave,
                             valor=validar_cabezal_declarado(bruto),
                             origen=origen)
    if clave in (CLAVE_ORIENTACION_DEL_PUNTO,
                 CLAVE_DISTANCIA_BORDE_DEL_PUNTO):
        # --- VE-6 --- la sobrecarga viva del punto, validada en la puerta.
        return DatoDeclarado(nombre=clave,
                             valor=validar_sobrecarga_del_punto(clave, bruto),
                             origen=origen)
    if clave == CLAVE_SUELO_FUNDACION:
        # --- T-7b --- el suelo de fundacion del punto, validado en la puerta.
        # --- aud2 M-05 --- con la traza de su documento, obligatoria.
        return DatoDeclarado(nombre=clave,
                             valor=validar_suelo_fundacion_del_punto(bruto),
                             origen=origen)
    if clave == CLAVE_CURVA_COTA_VOLUMEN:
        # --- almacenamiento-terraplen --- la curva del embalse, en la puerta.
        return DatoDeclarado(
            nombre=clave, valor=MH.validar_curva_cota_volumen(bruto, origen),
            origen=origen)
    if clave == CLAVE_LICUEFACCION_EMS:
        # --- VE-5 (catlic) --- el resultado del EMS, validado en la puerta.
        return DatoDeclarado(
            nombre=clave, valor=ML.validar_licuefaccion_declarada(bruto),
            origen=origen)
    if clave == CLAVE_PROCEDENCIA_CAUDAL:
        # --- cierre de condiciones --- la procedencia del caudal declarado.
        return DatoDeclarado(
            nombre=clave, valor=MH.validar_procedencia_caudal(bruto),
            origen=origen)
    if clave == CLAVE_SUELO_LATERAL_BAJO_NF:
        # --- desempeño de la licuacion --- el suelo lateral de V7-L.
        return DatoDeclarado(
            nombre=clave, valor=ML.validar_suelo_lateral(bruto),
            origen=origen)
    if clave == CLAVE_TALUD_DELANTE_DEL_PUNTO:
        # --- VE-7 (lote A, A6) --- el talud de delante del punto.
        return DatoDeclarado(
            nombre=clave, valor=validar_talud_delante_del_punto(bruto),
            origen=origen)
    if clave == CLAVE_EMPUJE_SISMICO_DECLARADO:
        # --- VE-7 (lote A, A5) --- el P_AE del analisis externo.
        return DatoDeclarado(
            nombre=clave, valor=validar_empuje_sismico_declarado(bruto),
            origen=origen)
    if clave == CLAVE_EMBOCADURA_CAJON_DEL_PUNTO:
        # --- VE-7 (lote A, A2) --- la carta y el ke del marco del punto.
        return DatoDeclarado(
            nombre=clave, valor=validar_embocadura_cajon_del_punto(bruto),
            origen=origen)
    if clave == CLAVE_ESPESOR_PARED_DEL_PUNTO:
        # --- generalizar-opciones-obra --- el canto de la obra pasa por la
        # banda del criterio que reemplaza, en la puerta.
        return _canto_de_la_obra_externo(bruto, origen)
    if clave == CLAVE_N_BARRILES_DEL_PUNTO:
        return _barriles_de_la_obra_externo(bruto, origen)
    if clave == CLAVE_SECCIONES_DEL_PUNTO:
        return _secciones_de_la_obra_externo(bruto, origen)
    if clave == CLAVE_EMBOCADURA_DEL_PUNTO:
        return _embocadura_de_la_obra_externo(bruto, origen)
    if clave == CLAVE_ESTABILIDAD_GLOBAL_DECLARADA:
        # --- VE-4a --- el FS declarado de E4 y E5, validado en la puerta.
        return DatoDeclarado(
            nombre=clave, valor=validar_estabilidad_global_declarada(bruto),
            origen=origen)
    if clave == CLAVE_PERFIL_VIA:
        return DatoDeclarado(nombre=clave,
                             valor=validar_perfil_via(bruto, origen),
                             origen=origen)
    if clave == CLAVE_CAJA_ENTRADA:
        return DatoDeclarado(nombre=clave,
                             valor=validar_caja_entrada(bruto, origen),
                             origen=origen)
    if clave == CLAVE_ORIGEN_COTA_ENTRADA_DEL_PUNTO:
        return DatoDeclarado(
            nombre=clave,
            valor=validar_origen_cota_fondo_entrada(bruto, origen),
            origen=origen)
    if clave == CLAVE_LOSA_ARRIOSTRANTE:
        return DatoDeclarado(nombre=clave,
                             valor=validar_losa_arriostrante(bruto, origen),
                             origen=origen)
    if clave == CLAVE_ENRASE_ENROCADO:
        return DatoDeclarado(
            nombre=clave,
            valor=MC.validar_enrase(bruto, clave=clave, origen=origen),
            origen=origen)
    if clave in EXTREMO_DE_LA_CLAVE_CANAL:
        # --- canales excavados --- el canal entra completo o no entra.
        return DatoDeclarado(
            nombre=clave,
            valor=MC.validar_canal(bruto,
                                   extremo=EXTREMO_DE_LA_CLAVE_CANAL[clave],
                                   clave=clave, origen=origen),
            origen=origen)
    if clave in CLAVES_TEXTO:
        if not isinstance(bruto, str) or not bruto.strip():
            raise DatoInvalidoError(
                clave, valor=bruto,
                motivo=f"tiene que ser texto no vacio; origen: {origen}")
        return DatoDeclarado(nombre=clave, valor=bruto.strip(), origen=origen)
    if clave in CLAVES_BOOLEANAS:
        return _booleano_externo(clave, bruto, origen)
    if clave in (CLAVE_SECCION_RECEPTOR_MEDIDA,
                 CLAVE_SECCION_CAUCE_APROXIMACION):
        return _seccion_receptor_externa(bruto, origen, clave=clave)
    if clave in CLAVES_DE_CATALOGO:
        return _de_catalogo_externo(clave, bruto, origen)
    if clave == CLAVE_MATERIAL_LECHO:
        return _material_lecho_externo(bruto, origen)
    if clave == CLAVE_SOCAVACION_DECLARADA:
        return _socavacion_declarada_externa(bruto, origen)
    return _numero_externo(clave, bruto, origen)


def _socavacion_declarada_externa(bruto: Any, origen: str) -> DatoDeclarado:
    """
    --- auditoria Fable 09/12 (m-3) --- La socavacion a la salida de un
    estudio del cauce: un numero positivo, o el objeto con la traza del
    estudio. EL CERO SOLO ENTRA CON EL OBJETO: un 0 suelto apagaba la
    condicion del cierre («socavacion sin estimar») y dejaba el desplante
    sin hoya, sin que nadie dijera de que estudio salia. Un numero positivo
    suelto se admite: baja el cabezal, que es el lado seguro.
    """
    if isinstance(bruto, dict):
        faltan = [c for c in CAMPOS_SOCAVACION_DECLARADA if c not in bruto]
        sobran = sorted(set(bruto) - set(CAMPOS_SOCAVACION_DECLARADA))
        vacios = [c for c in CAMPOS_SOCAVACION_DECLARADA[1:]
                  if c in bruto and (not isinstance(bruto[c], str)
                                     or not bruto[c].strip())]
        if faltan or sobran or vacios:
            raise DatoInvalidoError(
                CLAVE_SOCAVACION_DECLARADA, valor=bruto,
                motivo="el objeto lleva "
                       + ", ".join(CAMPOS_SOCAVACION_DECLARADA)
                       + ", los tres ultimos como texto no vacio"
                       + (f"; faltan {faltan}" if faltan else "")
                       + (f"; sobran {sobran}" if sobran else "")
                       + (f"; vacios {vacios}" if vacios else "")
                       + f"; origen: {origen}")
        dato = _numero_externo(CLAVE_SOCAVACION_DECLARADA, bruto["valor"],
                               origen)
        traza = (f"{bruto['documento'].strip()}, {bruto['fecha'].strip()}; "
                 f"{bruto['metodo'].strip()}")
        return replace(dato, origen=f"{origen} ({traza})")
    dato = _numero_externo(CLAVE_SOCAVACION_DECLARADA, bruto, origen)
    if not dato.valor > 0:
        raise DatoInvalidoError(
            CLAVE_SOCAVACION_DECLARADA, valor=bruto,
            motivo="el 0 dice que NO hay socavacion y apaga la condicion del "
                   "cierre: solo entra con el estudio que lo sostiene, como "
                   "objeto con " + ", ".join(CAMPOS_SOCAVACION_DECLARADA)
                   + f"; origen: {origen}")
    return dato


def _canto_de_la_obra_externo(bruto: Any, origen: str) -> DatoDeclarado:
    """
    --- generalizar-opciones-obra --- El canto del marco de la obra
    (`espesor_pared_cajon_del_punto_m`): un numero en metros que ademas cae
    en la banda que el criterio 'espesor_pared_cajon' declara. Es el mismo
    juicio que hacia la declaracion en caliente que lo aplicaba hasta esta
    rama (`ca.verificar_declaracion`, en seco), ahora en la carga: un canto
    fuera de la banda detiene la carga con `DatoInvalidoError`, no la corrida
    a mitad del punto.
    """
    dato = _numero_externo(CLAVE_ESPESOR_PARED_DEL_PUNTO, bruto, origen)
    try:
        ca.verificar_declaracion(CRITERIO_ESPESOR_PARED_CAJON,
                                 float(dato.valor))
    except (KeyError, ValueError) as exc:
        raise DatoInvalidoError(
            CLAVE_ESPESOR_PARED_DEL_PUNTO, valor=bruto,
            motivo=f"el canto del marco de la obra tiene que caber en la "
                   f"banda del criterio '{CRITERIO_ESPESOR_PARED_CAJON}': "
                   f"{exc}; origen: {origen}") from exc
    return dato


def _secciones_de_la_obra_externo(bruto: Any,
                                  origen: str) -> DatoDeclarado:
    """
    --- cierre C1 --- La serie de marcos de la obra
    (`secciones_cajon_del_punto`): un objeto con `serie` --pares (B, H) en
    metros, positivos y sin repetidos, con la MISMA guardia que el criterio
    del proyecto (`M2.pares_de_cajon`)-- y `motivo`, texto no vacio: una
    seccion que no es la menor de la serie del proyecto se adopta por una
    razon, y la memoria la tiene que poder decir. Viaja normalizada:
    {"serie": ((B, H), ...), "motivo": "..."}.
    """
    clave = CLAVE_SECCIONES_DEL_PUNTO
    if not isinstance(bruto, dict) or set(bruto) - set(
            CAMPOS_SECCIONES_DEL_PUNTO):
        raise DatoInvalidoError(
            clave, valor=bruto,
            motivo='se espera un objeto {"serie": [[B, H], ...], "motivo": '
                   '"..."} sin otros campos; origen: ' + origen)
    if "serie" not in bruto:
        raise DatoInvalidoError(
            clave, valor=bruto,
            motivo=f"falta el campo 'serie' (pares [B, H] del marco de la "
                   f"obra); origen: {origen}")
    motivo = bruto.get("motivo")
    if not isinstance(motivo, str) or not motivo.strip():
        raise DatoInvalidoError(
            clave, valor=bruto,
            motivo=f"falta el campo 'motivo', o esta vacio: la obra que no "
                   f"usa la serie del proyecto tiene que decir por que, y la "
                   f"memoria lo imprime; origen: {origen}")
    if isinstance(bruto["serie"], (str, bytes)):
        raise DatoInvalidoError(
            clave, valor=bruto["serie"],
            motivo=f"'serie' tiene que ser una lista de pares [B, H]; "
                   f"origen: {origen}")
    try:
        serie = M2.pares_de_cajon(bruto["serie"], clave)
    except DatoInvalidoError as exc:
        raise DatoInvalidoError(
            clave, valor=bruto["serie"],
            motivo=f"{exc.motivo}; origen: {origen}") from exc
    return DatoDeclarado(nombre=clave,
                         valor={"serie": serie, "motivo": motivo.strip()},
                         origen=origen)


def _barriles_de_la_obra_externo(bruto: Any, origen: str) -> DatoDeclarado:
    """
    --- generalizar-opciones-obra --- Los barriles de la obra: un ENTERO del
    JSON entre 1 y el tope 'n_barriles_max_obra' [A]. Ni un booleano ni un
    fraccionario: un barril y medio no se construye.
    """
    tope = ca.valor(CRITERIO_N_BARRILES_MAX)
    entero = isinstance(bruto, int) and not isinstance(bruto, bool)
    if not (entero and 1 <= bruto <= tope):
        raise DatoInvalidoError(
            CLAVE_N_BARRILES_DEL_PUNTO, valor=bruto,
            motivo=f"tiene que ser un entero de 1 a {tope} "
                   f"('{CRITERIO_N_BARRILES_MAX}'): tubos en paralelo o "
                   f"celdas del marco; origen: {origen}")
    return DatoDeclarado(nombre=CLAVE_N_BARRILES_DEL_PUNTO, valor=bruto,
                         origen=origen)


def _embocadura_de_la_obra_externo(bruto: Any,
                                   origen: str) -> DatoDeclarado:
    """
    --- generalizar-opciones-obra --- La embocadura de la obra: una de
    `EMBOCADURAS_DE_OBRA` (escuadra, bisel, aletas, mitered).
    """
    if not isinstance(bruto, str) or bruto.strip() not in EMBOCADURAS_DE_OBRA:
        raise DatoInvalidoError(
            CLAVE_EMBOCADURA_DEL_PUNTO, valor=bruto,
            motivo="tiene que ser una de " + ", ".join(EMBOCADURAS_DE_OBRA)
                   + f"; origen: {origen}")
    return DatoDeclarado(nombre=CLAVE_EMBOCADURA_DEL_PUNTO,
                         valor=bruto.strip(), origen=origen)


def _de_catalogo_externo(clave: str, bruto: Any, origen: str) -> DatoDeclarado:
    """
    --- T-8 --- Un dato externo que nombra una fila o una columna de una
    tabla normativa: texto, y uno de los valores de `CLAVES_DE_CATALOGO`.
    """
    admitidos = CLAVES_DE_CATALOGO[clave]
    if not isinstance(bruto, str) or bruto.strip() not in admitidos:
        raise DatoInvalidoError(
            clave, valor=bruto,
            motivo="tiene que ser una de las claves de la Tabla Nº 11 del "
                   "Manual de Hidrologia (num. 4.1.1.3.6): "
                   + ", ".join(admitidos) + f"; origen: {origen}")
    return DatoDeclarado(nombre=clave, valor=bruto.strip(), origen=origen)


def _material_lecho_externo(bruto: Any, origen: str) -> DatoDeclarado:
    """
    --- T-8 --- El suelo del lecho a la salida, del EMS, validado campo a
    campo y devuelto como `modelos.MaterialLecho`.

    TRES FORMAS VALIDAS, y solo tres:
        {"pasa_200_pct": 35}                                    solo el filtro
        {"tipo": "no_cohesivo", "D84_m": ..., "D16_m": ...}     Ec. (5.1)
        {"tipo": "cohesivo", "IP": ..., "Sv_Pa": ...}           Ec. (5.2)-(5.4)
    (las dos ultimas admiten ademas `pasa_200_pct`). --- N3 --- Las tres
    admiten ademas `D85_m` y `D15_m`, JUNTOS, para el filtro granular de
    HEC-11 (Ec. 14): son del filtro y no de la hoya, de modo que no piden
    `tipo`; y si vienen con `D84_m` y `D16_m`, los cuatro son percentiles de
    la misma curva y tienen que ir en orden. Un `tipo` sin sus dos
    campos, o un campo del otro tipo, detienen la carga: medio ensayo no es
    un ensayo, y un campo que no entra en la ecuacion del tipo declarado es
    un dato que el proyectista cree estar usando. El dominio es el fisico; el
    rango de VALIDEZ de las ecuaciones (indice de plasticidad de 5 a 16) no
    se juzga aqui: es del metodo, y M6 lo declara no evaluable.

    --- aud3 --- Con `tipo` caben ademas `cota_superior` (el motivo por el
    que el suelo se declara por el lado de la hoya mayor; solo con el vale
    `Sv_Pa` = 0) y `medida` contra la hoya (`MEDIDAS_CONTRA_LA_HOYA`).
    """
    clave = CLAVE_MATERIAL_LECHO
    if not isinstance(bruto, dict) or not bruto:
        raise DatoInvalidoError(
            clave, valor=bruto,
            motivo="tiene que ser un objeto con alguno de los campos "
                   f"{', '.join(CAMPOS_MATERIAL_LECHO)}; origen: {origen}")
    sobran = [c for c in bruto if c not in CAMPOS_MATERIAL_LECHO]
    if sobran:
        raise DatoInvalidoError(
            clave, valor=sorted(bruto),
            motivo=f"campos no reconocidos: {sobran}. Los admitidos son "
                   f"{', '.join(CAMPOS_MATERIAL_LECHO)}; origen: {origen}")
    valores: Dict[str, Any] = {}
    for campo, crudo in bruto.items():
        if campo == "tipo":
            if crudo not in TIPOS_DE_LECHO:
                raise DatoInvalidoError(
                    f"{clave}.tipo", valor=crudo,
                    motivo="es '" + "' o '".join(TIPOS_DE_LECHO)
                           + f"'; origen: {origen}")
            valores[campo] = crudo
            continue
        if campo == "cota_superior":
            if not isinstance(crudo, str) or not crudo.strip():
                raise DatoInvalidoError(
                    f"{clave}.{campo}", valor=crudo,
                    motivo="es el texto que dice que ensayo falta y por que "
                           f"lo declarado da la hoya mayor; origen: {origen}")
            valores[campo] = crudo.strip()
            continue
        if campo == "medida":
            if crudo not in MEDIDAS_CONTRA_LA_HOYA:
                raise DatoInvalidoError(
                    f"{clave}.{campo}", valor=crudo,
                    motivo="es '" + "' o '".join(MEDIDAS_CONTRA_LA_HOYA)
                           + f"'; origen: {origen}")
            valores[campo] = crudo
            continue
        if isinstance(crudo, bool) or not isinstance(crudo, (int, float)) \
                or not math.isfinite(crudo):
            raise DatoInvalidoError(
                f"{clave}.{campo}", valor=crudo,
                motivo=f"no es un numero finito (SI); origen: {origen}")
        valores[campo] = float(crudo)
    tipo = valores.get("tipo")
    sueltos = [c for c in CAMPOS_DE_LA_HOYA if c in valores]
    if tipo is None and sueltos:
        raise DatoInvalidoError(
            clave, valor=sorted(bruto),
            motivo=f"los campos {sueltos} son de la hoya de socavacion y sin "
                   f"`tipo` no hay hoya; origen: {origen}")
    de_ecuacion = [c for c in valores
                   if c not in ("tipo",) + CAMPOS_DEL_LECHO_PARA_EL_FILTRO
                   + CAMPOS_DE_LA_HOYA]
    if tipo is None and de_ecuacion:
        raise DatoInvalidoError(
            clave, valor=sorted(bruto),
            motivo=f"los campos {de_ecuacion} son de la hoya de socavacion y "
                   "hace falta `tipo` para saber que ecuacion de HEC-14 los "
                   f"usa; origen: {origen}")
    if tipo is not None:
        propios = CAMPOS_DEL_LECHO_POR_TIPO[tipo]
        faltan = [c for c in propios if c not in valores]
        ajenos = [c for c in de_ecuacion if c not in propios]
        if faltan or ajenos:
            raise DatoInvalidoError(
                clave, valor=sorted(bruto),
                motivo=f"un lecho '{tipo}' lleva exactamente "
                       f"{' y '.join(propios)}: "
                       + (f"faltan {faltan}" if faltan else "")
                       + ("; " if faltan and ajenos else "")
                       + (f"sobran {ajenos}, que son del otro tipo"
                          if ajenos else "")
                       + f"; origen: {origen}")
    for campo in ("D84_m", "D16_m", "Sv_Pa", "D85_m", "D15_m"):
        # --- aud3 --- Sv = 0 es la cota inferior, y solo como tal.
        es_cota = (campo == "Sv_Pa" and valores.get(campo) == 0
                   and "cota_superior" in valores)
        if campo in valores and not valores[campo] > 0 and not es_cota:
            raise DatoInvalidoError(
                f"{clave}.{campo}", valor=valores[campo],
                motivo="tiene que ser positivo"
                       + (" (0 solo con `cota_superior`, que dice que falta "
                          "el ensayo)" if campo == "Sv_Pa" else "")
                       + f"; origen: {origen}")
    if "IP" in valores and not valores["IP"] >= 0:
        raise DatoInvalidoError(
            f"{clave}.IP", valor=valores["IP"],
            motivo=f"un indice de plasticidad no es negativo; origen: {origen}")
    if "D84_m" in valores and not valores["D84_m"] >= valores["D16_m"]:
        raise DatoInvalidoError(
            clave, valor=(valores["D84_m"], valores["D16_m"]),
            motivo="D84 no puede ser menor que D16: son percentiles de la "
                   f"misma curva granulometrica; origen: {origen}")
    # --- N3 --- D85 y D15 del filtro granular: juntos (la Ec. 14 de HEC-11
    # usa los dos), en orden, y en orden tambien con D84 y D16 si vienen.
    # Si viene uno solo, lo que hay que hacer es AÑADIR el otro: es
    # `DatoFaltanteError` con el campo que falta (dictamen del consultor del
    # 2026-11-24; la regla de CLAUDE.md, «si el revisor tiene que añadir»).
    de_filtro = [c for c in ("D85_m", "D15_m") if c in valores]
    if len(de_filtro) == 1:
        falta = "D15_m" if de_filtro[0] == "D85_m" else "D85_m"
        raise DatoFaltanteError(
            f"{clave}.{falta}",
            detalle=f"`D85_m` y `D15_m` van juntos (la Ec. 14 de HEC-11 usa "
                    f"los dos) y vino solo `{de_filtro[0]}`; origen: {origen}")
    percentiles = [(c, valores[c]) for c in ("D15_m", "D16_m", "D84_m",
                                             "D85_m") if c in valores]
    for (c_bajo, v_bajo), (c_alto, v_alto) in zip(percentiles,
                                                  percentiles[1:]):
        if not v_alto >= v_bajo:
            raise DatoInvalidoError(
                clave, valor=dict(percentiles),
                motivo=f"{c_alto} no puede ser menor que {c_bajo}: son "
                       "percentiles de la misma curva granulometrica; "
                       f"origen: {origen}")
    if "pasa_200_pct" in valores and \
            not 0 <= valores["pasa_200_pct"] <= PORCENTAJE_POR_UNIDAD:
        raise DatoInvalidoError(
            f"{clave}.pasa_200_pct", valor=valores["pasa_200_pct"],
            motivo=f"es un porcentaje en peso, entre 0 y 100; origen: {origen}")
    return DatoDeclarado(nombre=clave, valor=MaterialLecho(**valores),
                         origen=origen)


def _booleano_externo(clave: str, bruto: Any, origen: str) -> DatoDeclarado:
    """
    --- T-2 --- Un dato externo booleano es `true` o `false` del JSON, y nada
    mas: ni 0/1, ni "si"/"no". Es la contracara de PC-33 (un booleano no es
    un numero): un numero tampoco es un booleano, y `"acceso_mantenimiento_
    previsto": 0` no dice si el acceso esta previsto o si alguien dejo un
    cero de relleno.
    """
    if not isinstance(bruto, bool):
        raise DatoInvalidoError(
            clave, valor=bruto,
            motivo=f"tiene que ser un booleano del JSON (true o false), no "
                   f"{type(bruto).__name__}; origen: {origen}")
    return DatoDeclarado(nombre=clave, valor=bruto, origen=origen)


def validar_perfil_via(bruto: Any, origen: str = "") -> PerfilVia:
    """
    --- cobertura a lo largo del conducto --- El perfil de la via sobre el
    eje del conducto, validado en la puerta: una lista no vacia de pares
    [distancia_m, cota_rasante_m] de numeros finitos (un booleano no es un
    numero), con la distancia en planta desde la boca de entrada, no
    negativa y ESTRICTAMENTE creciente (cada punto, una vez y en orden).
    Viaja como `PerfilVia` sin pendiente: la fija el servicio cuando adopta
    la del conducto.
    """
    def invalido(motivo: str) -> DatoInvalidoError:
        return DatoInvalidoError(CLAVE_PERFIL_VIA, valor=bruto,
                                 motivo=f"{motivo}; origen: {origen}")

    if not isinstance(bruto, (list, tuple)) or not bruto:
        raise invalido("tiene que ser una lista no vacia de pares "
                       "[distancia_m, cota_rasante_m]")
    puntos = []
    for k, par in enumerate(bruto):
        if (not isinstance(par, (list, tuple)) or len(par) != 2
                or any(isinstance(v, bool) or not isinstance(v, (int, float))
                       for v in par)):
            raise invalido(f"el elemento {k} no es un par de numeros "
                           "[distancia_m, cota_rasante_m]")
        s, z = float(par[0]), float(par[1])
        if not (math.isfinite(s) and math.isfinite(z)):
            raise invalido(f"el elemento {k} no es finito")
        if s < 0.0:
            raise invalido(f"la distancia del elemento {k} ({s}) es negativa: "
                           "se mide desde la boca de entrada")
        if puntos and not s > puntos[-1][0]:
            raise invalido(f"las distancias tienen que crecer: el elemento "
                           f"{k} ({s}) no supera al anterior "
                           f"({puntos[-1][0]})")
        puntos.append((s, z))
    return PerfilVia(puntos=tuple(puntos))


def validar_origen_cota_fondo_entrada(bruto: Any,
                                      origen: str = "") -> OrigenDeCotaDeEntrada:
    """
    --- aud2 (pre-vuelo de iter17) --- El origen de la `cota_fondo_entrada`
    del punto, validado en la puerta: un objeto con `tipo` («medida» o
    «de_proyecto») y `fuente` (texto no vacio: la libreta o el levantamiento
    de la nivelacion, o el informe o el plano de la cota de proyecto, con su
    seccion). Entra completo o no entra: un campo que falta, uno que sobra,
    un tipo fuera de los dos o una fuente vacia es `DatoInvalidoError`. Que
    la fila traiga la cota lo comprueba `opciones_de_la_obra`, que la conoce.
    """
    def invalido(motivo: str) -> DatoInvalidoError:
        return DatoInvalidoError(CLAVE_ORIGEN_COTA_ENTRADA_DEL_PUNTO,
                                 valor=bruto,
                                 motivo=f"{motivo}; origen: {origen}")

    if not isinstance(bruto, dict):
        raise invalido("tiene que ser un objeto con "
                       + ", ".join(CAMPOS_ORIGEN_COTA_ENTRADA))
    faltan = [c for c in CAMPOS_ORIGEN_COTA_ENTRADA if c not in bruto]
    if faltan:
        raise invalido(f"faltan los campos {faltan}")
    sobran = [c for c in bruto if c not in CAMPOS_ORIGEN_COTA_ENTRADA]
    if sobran:
        raise invalido(f"campos desconocidos {sobran}")
    if bruto["tipo"] not in ORIGENES_COTA_DEL_CSV:
        raise invalido("'tipo' tiene que ser uno de "
                       + ", ".join(ORIGENES_COTA_DEL_CSV))
    if not isinstance(bruto["fuente"], str) or not bruto["fuente"].strip():
        raise invalido("'fuente' tiene que ser texto no vacio: el documento "
                       "de donde sale la cota")
    return OrigenDeCotaDeEntrada(tipo=bruto["tipo"],
                                 fuente=bruto["fuente"].strip())


def validar_losa_arriostrante(bruto: Any,
                              origen: str = "") -> LosaArriostrante:
    """
    --- cierre de E4/E5 (D1) --- La losa que arriostra los aleros de la obra,
    validada en la puerta: un objeto con

    - `unida_al_marco`: true si la losa y el cabezal van monoliticos con un
      marco vaciado en sitio de acero longitudinal continuo; false si la losa
      solo une los dos aleros;
    - `documento`, `fecha` (AAAA-MM-DD) y `metodo`: donde se verifica lo que
      el programa no calcula de ella (flexion, flotacion, uniones);
    - opcionales `extremos`: lista con «entrada», «salida» o las dos (sin
      ella, las dos); y `acero_transversal_mm2_m`, positivo: el acero de
      alero a alero en cada cara que pide el documento (sin el, el minimo).

    Entra completo o no entra (`DatoInvalidoError`).
    """
    def invalido(motivo: str) -> DatoInvalidoError:
        return DatoInvalidoError(CLAVE_LOSA_ARRIOSTRANTE, valor=bruto,
                                 motivo=f"{motivo}; origen: {origen}")

    if not isinstance(bruto, dict):
        raise invalido("tiene que ser un objeto con "
                       + ", ".join(CAMPOS_LOSA_ARRIOSTRANTE))
    faltan = [c for c in CAMPOS_LOSA_ARRIOSTRANTE if c not in bruto]
    if faltan:
        raise invalido(f"faltan los campos {faltan}")
    sobran = [c for c in bruto
              if c not in CAMPOS_LOSA_ARRIOSTRANTE
              + CAMPOS_LOSA_ARRIOSTRANTE_OPCIONALES]
    if sobran:
        raise invalido(f"campos desconocidos {sobran}")
    if not isinstance(bruto["unida_al_marco"], bool):
        raise invalido("'unida_al_marco' tiene que ser true o false")
    for campo in ("documento", "fecha", "metodo"):
        if not isinstance(bruto[campo], str) or not bruto[campo].strip():
            raise invalido(f"'{campo}' tiene que ser texto no vacio")
    try:
        date.fromisoformat(bruto["fecha"].strip())
    except ValueError:
        raise invalido("'fecha' tiene que ser AAAA-MM-DD") from None
    extremos = bruto.get("extremos", list(CAMPOS_EXTREMOS))
    if (not isinstance(extremos, list) or not extremos
            or any(e not in CAMPOS_EXTREMOS for e in extremos)
            or len(set(extremos)) != len(extremos)):
        raise invalido("'extremos' tiene que ser una lista sin repetir con "
                       + " o ".join(f"«{e}»" for e in CAMPOS_EXTREMOS))
    acero = bruto.get("acero_transversal_mm2_m")
    if acero is not None and (
            isinstance(acero, bool) or not isinstance(acero, (int, float))
            or not math.isfinite(acero) or acero <= 0):
        raise invalido("'acero_transversal_mm2_m' tiene que ser un numero "
                       "positivo")
    return LosaArriostrante(
        acero_transversal_mm2_m=None if acero is None else float(acero),
        unida_al_marco=bruto["unida_al_marco"],
        documento=bruto["documento"].strip(), fecha=bruto["fecha"].strip(),
        metodo=bruto["metodo"].strip(), extremos=tuple(extremos))


def validar_caja_entrada(bruto: Any, origen: str = "") -> CajaEntrada:
    """
    --- caja de entrada (paso 4) --- La caja de entrada de la obra, validada
    en la puerta: un objeto con

    - `cota_borde_msnm`: cota de la cresta por donde entra el agua;
    - `ancho_interior_m`, `largo_interior_m`: medidas libres de la caja
      (ancho perpendicular al flujo, largo en su sentido), positivas;
    - `alimentacion`: «terreno» o «canal_revestido» (`ALIMENTACIONES_CAJA`);
    - `espesor_m`: espesor de las paredes y de la losa de fondo, positivo;
    - opcionales `perimetro_vertedero_m` (positivo; sin el, ancho + 2 largo)
      y `fuente` (texto: de donde salen las medidas).

    Entra completa o no entra: un campo que falta, uno que sobra, un numero
    no finito o no positivo (un booleano no es un numero) es
    `DatoInvalidoError`. Que el borde quede sobre el fondo lo comprueba el
    calculo (`M4.ingreso_a_la_caja`), que conoce el fondo.
    """
    def invalido(motivo: str) -> DatoInvalidoError:
        return DatoInvalidoError(CLAVE_CAJA_ENTRADA, valor=bruto,
                                 motivo=f"{motivo}; origen: {origen}")

    if not isinstance(bruto, dict):
        raise invalido("tiene que ser un objeto con "
                       f"{', '.join(CAMPOS_CAJA_ENTRADA_OBLIGATORIOS)}")
    faltan = [c for c in CAMPOS_CAJA_ENTRADA_OBLIGATORIOS if c not in bruto]
    if faltan:
        raise invalido(f"faltan los campos {faltan}")
    sobran = [c for c in bruto if c not in CAMPOS_CAJA_ENTRADA_OBLIGATORIOS
              + CAMPOS_CAJA_ENTRADA_OPCIONALES]
    if sobran:
        raise invalido(f"campos desconocidos {sobran}")

    def numero(campo: str, positivo: bool) -> float:
        v = bruto[campo]
        if isinstance(v, bool) or not isinstance(v, (int, float)) \
                or not math.isfinite(v):
            raise invalido(f"'{campo}' no es un numero finito")
        if positivo and not v > 0:
            raise invalido(f"'{campo}' tiene que ser positivo")
        return float(v)

    alimentacion = bruto["alimentacion"]
    if alimentacion not in ALIMENTACIONES_CAJA:
        raise invalido(f"'alimentacion' tiene que ser una de "
                       f"{ALIMENTACIONES_CAJA}")
    fuente = bruto.get("fuente", "")
    if not isinstance(fuente, str):
        raise invalido("'fuente' tiene que ser texto")
    perimetro = (None if bruto.get("perimetro_vertedero_m") is None
                 else numero("perimetro_vertedero_m", True))
    ancho = numero("ancho_interior_m", True)
    largo = numero("largo_interior_m", True)
    # La cresta es parte del borde de la caja: no puede pasar su contorno
    # libre, 2 (ancho + largo).
    if perimetro is not None and not perimetro <= 2 * (ancho + largo):
        raise invalido(f"'perimetro_vertedero_m' ({perimetro:g} m) pasa el "
                       f"contorno libre de la caja, 2 (ancho + largo) = "
                       f"{2 * (ancho + largo):g} m")
    return CajaEntrada(
        cota_borde=numero("cota_borde_msnm", False),
        ancho_interior_m=ancho, largo_interior_m=largo,
        alimentacion=alimentacion, perimetro_vertedero_m=perimetro,
        espesor_m=numero("espesor_m", True), fuente=fuente.strip())


def _seccion_receptor_externa(bruto: Any, origen: str,
                              clave: str = CLAVE_SECCION_RECEPTOR_MEDIDA
                              ) -> DatoDeclarado:
    """
    --- T-2 --- (INF-3.2.8) La seccion MEDIDA del receptor, validada campo a
    campo: es entrada del proyecto y entra completa o no entra.

    Los cinco campos son los del criterio 'seccion_receptor' y de
    `modelos.SeccionReceptor`, con los mismos nombres y unidades, para que
    quien pase de la seccion adoptada a la levantada no tenga que traducir
    nada: `b_m` (ancho de fondo, m), `z_HV` (talud, H:V), `altura_total_m`
    (profundidad del fondo a la corona, m), `n` (Manning del receptor) y `S`
    (pendiente del receptor, m/m). El dominio es el FISICO, no una banda de
    practica: una medicion no se acota con la ventana de una adopcion.

    --- VE-4c --- La misma puerta valida la seccion del cauce de
    APROXIMACION (`seccion_cauce_aproximacion`, `clave`), con los mismos
    cinco campos y el mismo dominio: son dos levantamientos del mismo tipo
    de seccion, uno a cada lado del cruce.
    """
    if not isinstance(bruto, dict):
        raise DatoInvalidoError(
            clave, valor=bruto,
            motivo=f"tiene que ser un objeto con los cinco campos de la "
                   f"seccion ({', '.join(CAMPOS_SECCION_RECEPTOR)}); "
                   f"origen: {origen}")
    faltan = [c for c in CAMPOS_SECCION_RECEPTOR if c not in bruto]
    sobran = [c for c in bruto if c not in CAMPOS_SECCION_RECEPTOR]
    if faltan or sobran:
        raise DatoInvalidoError(
            clave, valor=sorted(bruto),
            motivo=f"la seccion medida lleva exactamente los campos "
                   f"{', '.join(CAMPOS_SECCION_RECEPTOR)}: "
                   + (f"faltan {faltan}" if faltan else "")
                   + ("; " if faltan and sobran else "")
                   + (f"sobran {sobran}" if sobran else "")
                   + f". Media seccion no es una seccion; origen: {origen}")
    valores: Dict[str, float] = {}
    for campo in CAMPOS_SECCION_RECEPTOR:
        crudo = bruto[campo]
        if isinstance(crudo, bool) or not isinstance(crudo, (int, float)) \
                or not math.isfinite(crudo):
            raise DatoInvalidoError(
                f"{clave}.{campo}", valor=crudo,
                motivo=f"no es un numero finito (SI); origen: {origen}")
        valores[campo] = float(crudo)
    # b_m y z_HV admiten el cero por separado (cuneta triangular, canal
    # rectangular) y no los dos a la vez: eso no es una seccion, es una linea.
    for campo in ("b_m", "z_HV"):
        if not valores[campo] >= 0:
            raise DatoInvalidoError(
                f"{clave}.{campo}", valor=valores[campo],
                motivo=f"no puede ser negativo; origen: {origen}")
    if not valores["b_m"] + valores["z_HV"] > 0:
        raise DatoInvalidoError(
            clave, valor=(valores["b_m"], valores["z_HV"]),
            motivo=f"con ancho de fondo 0 y talud 0 a la vez no hay seccion: "
                   f"es una linea; origen: {origen}")
    for campo in ("S", "n", "altura_total_m"):
        if not valores[campo] > 0:
            raise DatoInvalidoError(
                f"{clave}.{campo}", valor=valores[campo],
                motivo=f"tiene que ser positivo; origen: {origen}")
    if not valores["S"] < S_CAUCE_MAX:
        raise DatoInvalidoError(
            f"{clave}.S", valor=valores["S"],
            motivo=f"fuera del rango fisico posible ({S_CAUCE_MAX}): una "
                   f"pendiente en m/m; un valor >= 1 delata una celda en "
                   f"PORCENTAJE; origen: {origen}")
    # Los otros dos techos de dominio (`dominios.py`): lo que el dato puede
    # ser, no lo que conviene que sea.
    if not valores["n"] < N_MANNING_MAX_FISICO:
        raise DatoInvalidoError(
            f"{clave}.n", valor=valores["n"],
            motivo=f"fuera del rango fisico posible ({N_MANNING_MAX_FISICO}): "
                   f"un n de Manning >= 1 delata otra magnitud en la celda "
                   f"(el coeficiente de Strickler, K = 1/n); origen: {origen}")
    if not valores["altura_total_m"] < ALTURA_RECEPTOR_MAX_FISICA_M:
        raise DatoInvalidoError(
            f"{clave}.altura_total_m", valor=valores["altura_total_m"],
            motivo=f"fuera del rango fisico posible "
                   f"({ALTURA_RECEPTOR_MAX_FISICA_M} m): una profundidad asi "
                   f"delata una celda en CENTIMETROS; origen: {origen}")
    return DatoDeclarado(nombre=clave, valor=valores, origen=origen)


def _dato_de_durabilidad(clave: str, bruto: Any, origen: str) -> DatoDeclarado:
    """
    Valida un ensayo de durabilidad declarado (T-4). Es entrada de usuario y
    se rechaza en la puerta, con la misma forma que `_numero_externo`:

      * `abrasion` es TEXTO y tiene que ser uno de los cuatro niveles de la
        Table 8-4 de WSDOT (`constantes_normativas.NIVELES_DE_ABRASION`). M2
        lo vuelve a comprobar: esta es la primera linea, no la unica;
      * los demas son numeros finitos, nunca booleanos, y no negativos. Las
        tres concentraciones admiten el cero exacto; el pH y la resistividad
        no, y el pH tiene ademas el techo fisico de `dominios.PH_MAX_FISICO`.

    LAS CONCENTRACIONES TIENEN EL TECHO DE SU UNIDAD (`PPM_MAX_FISICO`, un
    millon de ppm: el 100 % de la muestra). La resistividad no tiene techo:
    `dominios.py` no lo declara y ponerlo aqui seria inventar un valor.
    """
    if clave in CLAVES_DE_DURABILIDAD_TEXTO:
        if not isinstance(bruto, str) or bruto.strip() not in NIVELES_DE_ABRASION:
            raise DatoInvalidoError(
                clave, valor=bruto,
                motivo="tiene que ser uno de los cuatro niveles de abrasion "
                       "de la Table 8-4 del WSDOT Hydraulics Manual: "
                       + ", ".join(NIVELES_DE_ABRASION)
                       + f"; origen: {origen}")
        return DatoDeclarado(nombre=clave, valor=bruto.strip(), origen=origen)
    if isinstance(bruto, bool):
        raise DatoInvalidoError(
            clave, valor=bruto,
            motivo=f"es un booleano ({bruto!r}), no el resultado de un "
                   f"ensayo; origen: {origen}")
    try:
        valor = float(bruto)
    except (TypeError, ValueError):
        raise DatoInvalidoError(
            clave, valor=bruto,
            motivo=f"no es un numero; origen: {origen}") from None
    if not math.isfinite(valor):
        raise DatoInvalidoError(
            clave, valor=bruto, motivo=f"no es finito; origen: {origen}")
    admite_cero = clave in CLAVES_DE_DURABILIDAD_CON_CERO
    if valor < 0 or (not admite_cero and not valor > 0):
        raise DatoInvalidoError(
            clave, valor=bruto,
            motivo=("no puede ser negativo" if admite_cero
                    else "tiene que ser positivo") + f"; origen: {origen}")
    if clave in CLAVES_DE_DURABILIDAD_CON_CERO and valor > PPM_MAX_FISICO:
        raise DatoInvalidoError(
            clave, valor=bruto,
            motivo=f"una concentracion en ppm no puede pasar de "
                   f"{PPM_MAX_FISICO} (el 100 % de la muestra); origen: "
                   f"{origen}")
    if clave == "pH" and valor > PH_MAX_FISICO:
        raise DatoInvalidoError(
            clave, valor=bruto,
            motivo=f"fuera de la escala de pH (0 a {PH_MAX_FISICO:g}); "
                   f"origen: {origen}")
    return DatoDeclarado(nombre=clave, valor=valor, origen=origen)


def ensayos_de_durabilidad(externos: "DatosExternos",
                           id_punto: str) -> EnsayosDurabilidad:
    """
    Los ensayos de durabilidad que valen para ese punto, cada uno con su
    origen: el del punto pisa al del sitio (`DatosExternos.dato`), y lo que
    nadie declaro queda en None. NUNCA rellena: sin ningun ensayo devuelve un
    `EnsayosDurabilidad` vacio, con el que la matriz no actua.
    """
    valores: Dict[str, Any] = {}
    origenes: List[Tuple[str, str]] = []
    for clave in CLAVES_DE_DURABILIDAD:
        dato = externos.dato(id_punto, clave)
        if dato is not None:
            valores[clave] = dato.valor
            origenes.append((clave, dato.origen))
    return EnsayosDurabilidad(origenes=tuple(origenes), **valores)


# EL DOMINIO FISICO DE UNA CLAVE QUE TAMBIEN ES COLUMNA. Cuando el mismo dato
# puede entrar por dos puertas -- la columna del CSV y la clave de
# `--datos-externos` --, las dos tienen que acotarlo igual: si no, el mismo
# numero es invalido escrito en el CSV y admisible escrito en el JSON, y la
# puerta laxa es justamente la que usan los puntos de Familia C, que traen la
# columna vacia. Lo destapo C6 al abrir `S_cauce`, y estaba MEDIDO:
# `_numero_externo("S_cauce", 6.0)` devolvia el dato tan campante, mientras
# `M0` rechaza ese mismo 6.0 en la columna contra `S_CAUCE_MAX` -- que existe
# precisamente para atrapar «una celda cargada en porcentaje», el error de
# transcripcion mas frecuente de esa columna.
#
# EL MAPA NO SE CUBRE ENTERO, Y AQUI NO SE ESCRIBE CUANTAS ENTRADAS TIENE.
# Este parrafo decia «tiene UNA entrada» y «las otras seis claves no son
# columnas de Sec. 1.2», y las dos mitades caducaron: la primera en el commit
# que anadio `S_conducto` veinte lineas mas abajo, y la segunda contra el
# docstring del modulo, que dice que `Q_m3s` SI es columna. Un conteo escrito
# a mano al lado de la coleccion que cuenta es la forma de comentario que este
# modulo ya vio envejecer tres veces.
#
# Lo que sigue siendo cierto sin numero: hay claves FUERA del mapa, y estan
# fuera porque `dominios.py` no les declara techo. El de `Q_m3s` esta ausente
# A PROPOSITO (ver `modelos.py`: «'Q_m3s' solo exige ser positivo, y ponerle un
# techo...»). La forma de mapa es lo que hace que la proxima clave con dominio
# lo herede en vez de que haya que acordarse.
#
# EL DIAGNOSTICO DE LAS CLAVES QUE QUEDAN FUERA: ANOTADO, NO ABIERTO.
# Se deja escrito para que quien lo retome no tenga que rehacer la derivacion.
# El conjunto SE CALCULA --- `set(CLAVES_EXTERNAS) - set(_DOMINIO_DE_CLAVE)`,
# como en `test_cli` --- y no se escribe aqui: un conteo a mano al lado de la
# coleccion que cuenta es lo que este bloque ya vio envejecer tres veces.
#
#   - `categoria_tr` esta fuera POR CONSTRUCCION: es de `CLAVES_TEXTO` y no
#     pasa por `_numero_externo`. Su juego de valores lo valida M1 contra la
#     Tabla N 02, y repetirlo aqui seria una segunda fuente de verdad (ver el
#     docstring de `_dato_externo`). No es deuda.
#   - `Q_m3s` esta fuera A PROPOSITO y su decision ya esta tomada y escrita:
#     techo ausente --- ponerselo «seria inventar un valor de proyecto»,
#     `modelos.py` --- y guardia en la SALIDA de la aritmetica, con
#     `LimiteNumericoError`. Es el PRECEDENTE con el que se comparan las
#     demas, no un hueco.
#   - `luz_m` SI tiene un umbral normativo --- `LUZ_MAX_ALCANTARILLA`, num.
#     4.1.1.3.1 --- y aun asi NO se copia a este mapa. Conviene decir por que,
#     porque copiarlo parece lo obvio: ese 6.0 CLASIFICA (`>= 6 m` es puente,
#     `M1.denominacion_por_luz`), no invalida. Metido aqui lo atraparia el
#     `valor >= techo` de abajo --- con el MISMO borde --- y un cruce de
#     puente saldria como `DatoInvalidoError` en lugar de salir con su
#     veredicto de fuera de alcance (Sec. 3.1), que es justo el diagnostico
#     que el proyectista necesita. El umbral se queda donde clasifica.
#   - `TW_m` y `L_hidraulico_m`: sin techo en `dominios.py` y sin ninguno que
#     derivar. Inventar uno esta prohibido, de modo que hoy no hay nada que
#     decidir sobre ellas.
#
# Y `longitud_m` ES UN PUNTO DE DECISION, NO UNA DEUDA. Es la unica de las que
# quedan fuera cuya cota EXISTE y NO es una constante: `M7.longitud_conducto`
# la calcula por Sec. 7.B desde la geometria del propio punto, y es la puerta
# que se usa cuando la clave no se declara (`_resolver_longitud`). La regla de
# este bloque --- la misma magnitud por dos puertas se acota igual --- aqui
# APLICA ENTERA, y su remedio habitual no sirve: no hay simbolo de
# `dominios.py` que heredar y el unico limite verdadero es una FORMULA.
#
# MEDIDO, para que no haya que volver a medirlo: sobre A-01 de
# `tests/ejemplo_puntos.csv` (`ancho_plataforma` = 9.60 m), declarar
# `longitud_m` = 0.5 pasa entero --- Sec. 7.B imprime `longitud_m: 0.5` y
# `factible: true` --- sobre un conducto mas corto que la via que cruza.
# NINGUNA GUARDIA FALTA POR DESCUIDO, y por eso esto no es un defecto suelto:
# `_numero_externo` ya comprueba finitud y signo, y `M7._exigir_finito` hace
# lo propio en la otra puerta. Lo que no hay es la validacion CRUZADA de
# Sec. 1.5 --- un dato contra otro de su misma fila ---, y ponerla significa
# correr M7 para validar el dato que se declaro PRECISAMENTE PARA NO CORRER
# M7. Esa es la eleccion que hay que hacer, y es lo que la convierte en punto
# de decision y no en algo que se arregle de paso. Ficha, con lo que haria
# falta para cerrarla, en `docs/decisiones_diferidas.md`.
_DOMINIO_DE_CLAVE: Dict[str, Tuple[float, str]] = {
    # --- T-7b --- el ancho del derecho de via (V5): techo fisico del dato.
    "ancho_derecho_via_m": (ANCHO_DERECHO_VIA_MAX_M,
                            "un ancho de derecho de via en m: la mayor fila "
                            "de la Tabla 304.09 del DG-2018 es de 40 m, y un "
                            "valor de un kilometro o mas delata una "
                            "progresiva o una unidad equivocada"),
    "S_cauce": (S_CAUCE_MAX,
                "una pendiente de cauce en m/m: un valor >= 1 (100 %) delata "
                "una celda cargada en PORCENTAJE, que es el error de "
                "transcripcion mas frecuente de esta columna"),
    # `S_conducto` ENTRO AQUI POR LA AUDITORIA ADVERSARIAL DE C6, y su
    # argumento es mas fuerte que el de la clave de arriba: es LA MISMA
    # MAGNITUD FISICA -- una pendiente en m/m, con el mismo error de
    # transcripcion -- y ademas es la que va DIRECTA a Manning
    # (`MD.disenar_punto` -> `M3.resolver_manning`), cuya unica guardia es
    # `S <= 0`. `S_cauce`, en cambio, solo alimenta una comparacion en V2b.
    # C6 la habia dejado fuera con un argumento cierto -- «no es columna y no
    # tiene dominio declarado» -- que no cubre el principio que ella misma
    # enuncia: la misma magnitud por dos puertas tiene que acotarse igual.
    #
    # SE REUSA `S_CAUCE_MAX` Y NO SE INVENTA UN TECHO NUEVO. El nombre dice
    # «cauce» y el limite es de PENDIENTES: el 1.0 no acota un cauce en
    # particular, acota la ESCRITURA de cualquier pendiente en m/m. Ningun
    # numeral fija un maximo de pendiente -- `verificador-normativo` barrio el
    # Manual entero en C6 --, de modo que separarlos exigiria inventar el
    # segundo techo. El dia que haga falta uno distinto, se separan.
    "S_conducto": (S_CAUCE_MAX,
                   "una pendiente de conducto en m/m: es la MISMA magnitud "
                   "que `S_cauce` y el mismo error de transcripcion, y ademas "
                   "esta es la que entra en Manning"),
    # --- T-6 --- Las dos pendientes TRANSVERSALES se acotan con el mismo
    # techo de escritura: el DG-2018 las tabula en porcentaje (2.0, 2.5; 4.0
    # a 12.0) y un `"bombeo": 2.0` es exactamente la celda cargada en
    # porcentaje que este techo existe para atrapar. Para `peralte`, que
    # lleva signo, se compara el valor absoluto.
    "bombeo": (S_CAUCE_MAX,
               "una pendiente transversal en m/m (0.02 = 2 %): un valor >= 1 "
               "delata un bombeo escrito en PORCENTAJE"),
    "peralte": (S_CAUCE_MAX,
                "una pendiente transversal en m/m (0.04 = 4 %): un valor "
                "absoluto >= 1 delata un peralte escrito en PORCENTAJE"),
    # --- T-9 --- La pendiente longitudinal de la cuneta: la misma magnitud
    # (m/m) y el mismo error de transcripcion, y entra directa a Manning.
    "S_cuneta": (S_CAUCE_MAX,
                 "una pendiente de cuneta en m/m (0.01 = 1 %): un valor >= 1 "
                 "delata una pendiente escrita en PORCENTAJE"),
    # --- Fase 10 con bordillo --- La transversal junto al bordillo: la
    # misma magnitud que `bombeo` y el mismo error de transcripcion.
    "Sx_bordillo": (S_CAUCE_MAX,
                    "una pendiente transversal en m/m (0.025 = 2.5 %): un "
                    "valor >= 1 delata una pendiente escrita en PORCENTAJE"),
}


# LA UNIDAD QUE EL MENSAJE DE `_numero_externo` NOMBRA, cuando no es una
# longitud ni un caudal (H10-c de la segunda auditoria de T-8): a la duracion
# del caudal pico se le decia «no es un numero (SI, metros o m3/s)».
_UNIDAD_POR_OMISION = "SI, metros o m3/s"
_UNIDAD_DE_CLAVE: Dict[str, str] = {
    CLAVE_DURACION_PICO: "minutos",
    CLAVE_COTA_AFECTACION: "msnm",
}


def _numero_externo(clave: str, bruto: Any, origen: str) -> DatoDeclarado:
    """Un dato externo numerico tiene que ser finito y positivo, en SI."""
    unidad = _UNIDAD_DE_CLAVE.get(clave, _UNIDAD_POR_OMISION)
    if isinstance(bruto, bool):
        # `float(True)` es 1.0 y `"luz_m": true` entraba como 1.0 m (PC-33).
        # Un booleano no es una longitud ni un caudal, y el JSON los
        # distingue: quien escribio `true` no escribio un numero.
        raise DatoInvalidoError(
            clave, valor=bruto,
            motivo=f"es un booleano ({bruto!r}), no un numero ({unidad}); "
                   f"origen: {origen}",
        )
    try:
        valor = float(bruto)
    except (TypeError, ValueError):
        raise DatoInvalidoError(
            clave, valor=bruto,
            motivo=f"no es un numero ({unidad}); origen: {origen}",
        ) from None
    if not math.isfinite(valor):
        raise DatoInvalidoError(
            clave, valor=bruto,
            motivo=f"no es finito; origen: {origen}",
        )
    # TW = 0 es salida libre y es un valor legitimo (ver MD.disenar_punto);
    # el resto de las claves son longitudes o caudales estrictamente positivos.
    #
    # `valor == 0` es la UNICA comparacion de float con igualdad que queda en
    # produccion, y esta declarada a proposito: no compara dos resultados de
    # calculo -- lo que la regla de CLAUDE.md prohibe, porque ahi la igualdad
    # exacta es un accidente del ultimo bit -- sino un dato de entrada contra
    # un CENTINELA. El cero de "salida libre" es el cero exacto que el
    # proyectista escribe en el JSON o en la bandera; un TW de 1e-15 m no es
    # salida libre, es un tirante absurdo, y taparlo con una tolerancia lo
    # convertiria en salida libre en silencio.
    #
    # --- T-2 --- (INF-5.1.6) `S_conducto` ADMITE EL MISMO CERO, por la misma
    # razon: es el centinela con que el proyectista declara un barril
    # HORIZONTAL, que el HDS-5 admite (num. 3.3.4) y que M3 y M4 resuelven
    # desde T-2. `S_cauce` NO lo admite por esta puerta ni por la columna: la
    # pendiente del cauce natural es una medicion de M0 que T-2 no toca
    # (ficha T2-01).
    #
    # --- T-6 --- `bombeo` admite 0 (plataforma sin bombeo, declarada como
    # tal) y `peralte` admite 0 y signo: positivo sube el borde del lado de
    # la entrada, negativo el de la salida (`CLAVES_CON_SIGNO`).
    negativo_indebido = valor < 0 and clave not in CLAVES_CON_SIGNO
    if negativo_indebido or (valor == 0
                             and clave not in CLAVES_QUE_ADMITEN_CERO):
        raise DatoInvalidoError(
            clave, valor=bruto,
            motivo=f"tiene que ser positivo (TW admite 0 = salida libre, "
                   f"S_conducto admite 0 = barril horizontal y la "
                   f"profundidad de socavacion declarada admite 0 = sin "
                   f"socavacion); origen: {origen}",
        )
    techo = _DOMINIO_DE_CLAVE.get(clave)
    if techo is not None and abs(valor) >= techo[0]:
        raise DatoInvalidoError(
            clave, valor=bruto,
            motivo=f"fuera del rango fisico posible ({techo[0]}): {techo[1]}; "
                   f"origen: {origen}",
        )
    return DatoDeclarado(nombre=clave, valor=valor, origen=origen)


# --- T-12 --- La unica clave de nivel superior del JSON de datos externos
# que el programa admite y NO lee: la advertencia de un archivo de prueba
# (ver `cargar_datos_externos`).
CLAVE_ADVERTENCIA_EXTERNOS = "_advertencia"


def cargar_datos_externos(ruta: Optional[Path],
                          banderas: Dict[str, Any]) -> DatosExternos:
    """
    Lee el JSON de datos externos y le superpone las banderas de la corrida.

    Forma del archivo -- las dos secciones son opcionales:

        {
          "globales": {"luz_m": 2.0, "TW_m": 0.0},
          "puntos": {"A-01": {"luz_m": 3.5, "longitud_m": 12.4}}
        }

    Una clave desconocida es `DatoInvalidoError` y no un aviso: un 'luz'
    escrito 'luz_m2' pasaria inadvertido y el punto quedaria sin luz por un
    error de tipeo, no por un dato que falta de verdad.

    --- T-12 --- Una tercera clave de nivel superior, `_advertencia`
    (`CLAVE_ADVERTENCIA_EXTERNOS`), admite un TEXTO que el programa no lee:
    es la cabecera de un archivo de datos que no es del proyecto --la de
    `tests/linea_base_familia_c/entradas_ampliadas.json`, «FIXTURE DE
    PRUEBA, NO ES UN RESULTADO DEL PROYECTO» (INF-5.2.4)--, que un JSON no
    puede llevar como comentario. Tiene que ser una cadena; cualquier otra
    cosa es `DatoInvalidoError`, como una seccion desconocida.
    """
    globales: Dict[str, DatoDeclarado] = {}
    por_punto: Dict[str, Dict[str, DatoDeclarado]] = {}

    if ruta is not None:
        crudo = json.loads(ruta.read_text(encoding="utf-8-sig"))
        if not isinstance(crudo, dict):
            raise DatoInvalidoError(
                "datos_externos", valor=type(crudo).__name__,
                motivo=f"'{ruta.name}' tiene que ser un objeto JSON con las "
                       "secciones 'globales' y/o 'puntos'",
            )
        advertencia = crudo.get(CLAVE_ADVERTENCIA_EXTERNOS, "")
        if not isinstance(advertencia, str):
            raise DatoInvalidoError(
                "datos_externos", valor=type(advertencia).__name__,
                motivo=f"'{CLAVE_ADVERTENCIA_EXTERNOS}' de '{ruta.name}' es "
                       "un texto que el programa no lee (la advertencia de un "
                       "archivo de prueba)",
            )
        sobran = [k for k in crudo
                  if k not in ("globales", "puntos", CLAVE_ADVERTENCIA_EXTERNOS)]
        if sobran:
            raise DatoInvalidoError(
                "datos_externos", valor=", ".join(sobran),
                motivo=f"seccion no reconocida en '{ruta.name}': solo existen "
                       "'globales' y 'puntos'",
            )
        for clave, bruto in (crudo.get("globales") or {}).items():
            _exige_clave(clave, f"globales de '{ruta.name}'")
            if clave in CLAVES_SOLO_POR_PUNTO:
                raise DatoInvalidoError(
                    "datos_externos", valor=clave,
                    motivo=f"'{clave}' va solo por punto, en 'puntos' de "
                           f"'{ruta.name}': es un dato de una obra concreta "
                           "(el analisis de su cabezal, su embalse o su "
                           "relleno), no de todos los puntos")
            globales[clave] = _dato_externo(clave, bruto,
                                            "datos externos (globales)")
        for id_punto, campos in (crudo.get("puntos") or {}).items():
            if not isinstance(campos, dict):
                raise DatoInvalidoError(
                    "datos_externos", valor=id_punto,
                    motivo="cada punto lleva un objeto con sus datos declarados",
                )
            for clave, bruto in campos.items():
                _exige_clave(clave, f"punto '{id_punto}' de '{ruta.name}'")
                por_punto.setdefault(id_punto, {})[clave] = _dato_externo(
                    clave, bruto, f"datos externos (punto {id_punto})")

    # Las banderas se aplican al final: una bandera de la corrida pisa al
    # global del archivo, que es lo que espera quien tantea un valor.
    for clave, bruto in banderas.items():
        if bruto is None:
            continue
        globales[clave] = _dato_externo(clave, bruto,
                                        f"linea de comandos (--{clave})")
    externos = DatosExternos(globales, por_punto)
    # --- T-6 --- bombeo y peralte, excluyentes sobre el par EFECTIVO: el de
    # `globales` (vale para todo punto sin valor propio) y el de cada punto
    # que declara alguno de los dos.
    exigir_transversales_compatibles(*(
        None if clave not in globales else globales[clave].valor
        for clave in CLAVES_TRANSVERSALES))
    for id_punto in por_punto:
        exigir_transversales_compatibles(
            *(externos.valor(id_punto, clave) for clave in CLAVES_TRANSVERSALES),
            id_punto)
    return externos


def _exige_clave(clave: str, donde: str) -> None:
    if (clave not in CLAVES_EXTERNAS and clave not in CLAVES_DE_DURABILIDAD
            and clave not in CLAVES_DE_CABEZAL
            and clave not in CLAVES_DE_LICUEFACCION
            and clave not in CLAVES_DE_TRANSITO
            and clave not in CLAVES_DE_PROCEDENCIA):
        raise DatoInvalidoError(
            "datos_externos", valor=clave,
            motivo=f"clave no reconocida en {donde}. Las admitidas son: "
                   + ", ".join(CLAVES_EXTERNAS)
                   + "; y los ensayos de durabilidad, opcionales: "
                   + ", ".join(CLAVES_DE_DURABILIDAD)
                   + "; y los datos del cabezal (dimensiones, suelo de "
                     "fundacion y FS declarado de E4/E5), opcionales: "
                   + ", ".join(CLAVES_DE_CABEZAL)
                   + "; y el resultado de licuefaccion del EMS y el suelo "
                     "lateral del conducto bajo el freatico: "
                   + ", ".join(CLAVES_DE_LICUEFACCION)
                   + "; y la curva cota-volumen del transito por embalse: "
                   + ", ".join(CLAVES_DE_TRANSITO)
                   + "; y la procedencia de un caudal declarado: "
                   + ", ".join(CLAVES_DE_PROCEDENCIA),
        )


# ===========================================================================
# Datos de sitio de OTRA obra (EXT-10, EXT-V-01): --datos-sitio sitio.json
# ===========================================================================

def cargar_datos_sitio(ruta: Path, *, origen: Optional[str] = None):
    """
    Lee el JSON de datos de sitio de la obra que se va a calcular y los
    declara POR SESION, sustituyendo lo que otra obra hubiera declarado
    (`declaracion.restaurar_datos_de_sitio(sustituir=True)`). Hermano de
    `cargar_datos_externos`, y con la forma de la sesion escrita una vez:

        {
          "PGA_roca_B": {"valor": 0.30, "trazabilidad": "...", "fecha": "2026-09-21"},
          "corredor_del_proyecto": {"valor": "...", "trazabilidad": "...", "fecha": "..."}
        }

    Se admite tambien la envoltura `{"valores": {...}}`, que es el bloque
    `sitio` de la sesion: un solo parseo para las dos formas.

    UN DEFECTO RECHAZA EL ARCHIVO ENTERO, con `ValueError` y no con
    `DatoInvalidoError`: lo que se rechaza no es un dato del expediente sino
    una DECLARACION que alguien escribio, y el rechazo en la puerta de
    declaracion es `ValueError` (contrato SIS-E-05, el mismo de `--declarar`).
    La clave desconocida tambien sale como `ValueError` --- un [S] no se
    inventa por sesion: su ficha vive en `datos_sitio.py` --- para que las
    dos puertas atrapen UNA excepcion. Y NADA SE TOCA si algo se rechaza: la
    restauracion corre primero EN SECO, y solo con la cuenta limpia se vacia
    lo de la obra anterior y se vuelca lo nuevo. Una obra con la mitad de
    sus [S] seria la obra equivocada con mas silencio, y una obra que pierde
    los suyos porque el archivo de la siguiente venia mal, tambien.
    """
    ruta = Path(ruta)
    crudo = json.loads(ruta.read_text(encoding="utf-8-sig"))
    if not isinstance(crudo, dict):
        raise ValueError(
            f"'{ruta.name}' tiene que ser un objeto JSON con un dato de sitio "
            f"por clave, y trae {type(crudo).__name__}")
    valores = crudo.get("valores", crudo) if set(crudo) == {"valores"} else crudo
    if not isinstance(valores, dict):
        raise ValueError(
            f"'{ruta.name}': 'valores' tiene que ser un objeto con claves y "
            f"trae {type(valores).__name__}")
    for clave, entrada in valores.items():
        if not isinstance(entrada, dict):
            raise ValueError(
                f"'{ruta.name}': '{clave}' tiene que ser un objeto con valor, "
                f"trazabilidad y fecha, y trae {type(entrada).__name__}")
    origen_ = origen if origen is not None else str(ruta)
    en_seco = _declaracion.restaurar_datos_de_sitio(
        {"valores": valores}, sustituir=True, origen=origen_, en_seco=True)
    if en_seco.hubo_rechazos:
        detalle = "; ".join(f"{clave}: {motivo}" for clave, motivo in en_seco.rechazados)
        raise ValueError(
            f"'{ruta.name}' no se puede aplicar entero, y no se aplica a "
            f"medias: {detalle}")
    return _declaracion.restaurar_datos_de_sitio(
        {"valores": valores}, sustituir=True, origen=origen_)


def advertencia_de_corredor_de(proyecto: str, contexto: ContextoCorrida) -> Optional[str]:
    """
    La advertencia de corredor de UNA corrida: el corredor efectivo y su
    origen se leen de la foto, y el texto lo pone `datos_sitio`. La CLI lo
    imprime en consola y M11 en la memoria; ninguno la calcula por su cuenta.
    """
    corredor = contexto.dato_efectivo("corredor_del_proyecto")
    return ds.advertencia_de_corredor(proyecto, str(corredor.valor), corredor.origen)


# ===========================================================================
# Estructuras del informe
# ===========================================================================
# InformePunto, InformeCabezal e Informe no van en modelos.py a proposito: no
# fluyen entre modulos de calculo, son la forma del reporte de esta capa. Lo
# que fluye entre modulos (ResultadoPunto, Verificacion,
# CompatibilidadGeometrica...) se transporta tal cual, sin copiarlo a dicts
# paralelos.
#
# `Bloqueo` ESTABA AQUI Y YA NO (EXT-3, PC-27): su `tipo` pasa a ser el Enum
# `modelos.TipoDeBloqueo` y la clase vive en `modelos.py`, porque el estado
# «pendiente / diferido / no evaluable» dejo de ser de la capa de reporte -- lo
# produce la Fase 5 (`MetodoNoEvaluableError`), lo leen la CLI, la GUI y M11
# --. Se reexporta desde aqui para quien lo importaba como `cli.Bloqueo`.


# ===========================================================================
# --- aud2 B-01 --- Condiciones del cierre
# ===========================================================================
# «Expediente cerrado: si» significaba «todos dimensionados, 0 incumplidas,
# 0 bloqueos», y convivia con verificaciones que la corrida NO evaluo por
# falta de un dato: E4/E5 sin el FS del analisis de equilibrio limite, la
# socavacion a la salida sin el material del lecho, la velocidad sin el
# terreno de la Tabla Nº 11. Ninguna es un bloqueo --el diseño no depende
# de ellas para cerrar--, ni un incumplimiento, ni algo diferido por
# alcance; y la memoria remataba «se lee sin reservas de alcance». La
# semantica de `Informe.cerrado` NO cambia: lo que cambia es que el titular
# las cuenta y las nombra, cada una con el dato que la levanta.
CONDICION_ESTABILIDAD_GLOBAL = "estabilidad_global"
CONDICION_LICUEFACCION = "licuefaccion"
CONDICION_TABLERO = "tablero"
CONDICION_SOCAVACION = "socavacion_salida"
CONDICION_VELOCIDAD_SALIDA = "velocidad_salida"
CONDICION_VELOCIDAD_ENTRADA = "velocidad_entrada"
# --- desempeño de la licuacion --- el diseño por desempeño declarado SIN la
# aceptacion del riesgo residual: lo que falta es quien lo acepta.
CONDICION_LICUEFACCION_SIN_ACEPTACION = "licuefaccion_sin_aceptacion"
# --- E4/E5 por desempeño (2026-12-09) --- y el diseño por desplazamiento de
# la estabilidad global sismica sin la firma: tambien UNA para el proyecto.
CONDICION_DESPLAZAMIENTO_SIN_ACEPTACION = "desplazamiento_sin_aceptacion"
# --- auditoria Fable del 09/12/2026 --- lo que la corrida no evalua por un
# dato que falta y el titular callaba:
#   * m-5: V7-L que cumple gracias a un ru adoptado sin ensayo;
#   * M-8 (1): la matriz de durabilidad sin ensayos (una por proyecto: el
#     ensayo es del corredor);
#   * M-8 (4): el portico con el agua en la lectura del freatico, sin su
#     ascenso estacional (una por proyecto: el margen es un criterio).
CONDICION_RU_ADOPTADO = "ru_adoptado"
CONDICION_DURABILIDAD = "durabilidad"
CONDICION_NF_ESTACIONAL = "nf_estacional"

# --- aud3 B-2 --- el suelo de fundacion del cabezal es una capa de reemplazo
# de espesor declarado y nadie declaro el estrato de debajo; o lo declaro y
# es de un suelo fino (SUCS del punto) sin su resistencia no drenada.
CONDICION_ESTRATO_INFERIOR = "estrato_inferior"
CONDICION_NO_DRENADO = "estrato_no_drenado"
# --- E4/E5 por desempeño --- el suelo licua y lo declarado de E4/E5 no trae
# el FS de la configuracion licuada (AASHTO 10.5.4.2 pide las dos).
CONDICION_GLOBAL_LICUADA = "global_licuada"

# El rotulo de cada clase en la lista agrupada del titular.
ROTULOS_DE_CONDICION: Dict[str, str] = {
    CONDICION_ESTABILIDAD_GLOBAL: "E4/E5 sin evaluar",
    CONDICION_ESTRATO_INFERIOR: "terreno natural bajo la capa de reemplazo "
                                "sin verificar",
    CONDICION_NO_DRENADO: "terreno fino sin su resistencia no drenada",
    CONDICION_GLOBAL_LICUADA: "E4/E5 sin el FS de la configuracion licuada",
    CONDICION_LICUEFACCION: "licuefaccion con mitigacion no verificada",
    CONDICION_LICUEFACCION_SIN_ACEPTACION: "licuefaccion por desempeño sin "
                                           "el riesgo residual aceptado",
    CONDICION_DESPLAZAMIENTO_SIN_ACEPTACION: "estabilidad global sismica "
                                             "por desplazamiento sin aceptar",
    CONDICION_TABLERO: "fila de criticidad maxima abierta en los tableros "
                       "de la hoja de ruta",
    CONDICION_SOCAVACION: "socavacion a la salida sin estimar",
    CONDICION_VELOCIDAD_SALIDA: "velocidad de salida sin comparar con la "
                                "Tabla Nº 11",
    CONDICION_VELOCIDAD_ENTRADA: "velocidad de entrada sin comparar con la "
                                 "Tabla Nº 11",
    CONDICION_RU_ADOPTADO: "flotacion con licuacion (V7-L) que cumple con un "
                           "ru adoptado",
    CONDICION_DURABILIDAD: "durabilidad sin ensayos",
    CONDICION_NF_ESTACIONAL: "portico del marco con el freatico sin su "
                             "ascenso estacional",
}


@dataclass(frozen=True)
class CondicionDelCierre:
    """
    --- aud2 B-01 --- Una verificacion que esta corrida NO evaluo porque
    falta un dato que el programa no puede deducir. No es un bloqueo (el
    punto cierra sin ella), ni un incumplimiento, ni una etapa diferida por
    alcance: es una CONDICION del cierre, y el titular la cuenta.

    `dato` nombra lo que la levanta, tal como se declara (la clave del dato
    externo del punto, o la decision que falta).
    """

    clase: str                     # una de ROTULOS_DE_CONDICION
    punto: Optional[str]           # None = de proyecto
    que: str
    dato: str

    def como_texto(self) -> str:
        donde = self.punto if self.punto is not None else "proyecto"
        return f"[{donde}] {self.que} (falta {self.dato})"


def _desplazamiento_sismico_sin_aceptar(informe: "InformePunto") -> bool:
    """
    --- E4/E5 por desempeño (2026-12-09) --- True si alguna fila E4N o E5N
    del punto esta en INDICADOR sin la firma de alguien distinto del autor.
    """
    return informe.cabezal is not None and any(
        v.estado is EstadoDeVerificacion.INDICADOR
        and v.codigo.startswith(tuple(f"{c}N-" for c in CODIGOS_GLOBALES))
        for e in informe.cabezal.estabilidad
        if not _desplazamiento_aceptado((e.global_declarada or {}).get(
            CAMPO_DESEMPENO_SISMICO))
        for v in e.globales)


def _portico_sin_ascenso_estacional(informe: "InformePunto") -> bool:
    """
    --- auditoria Fable 09/12 (M-8) --- True si el portico del marco lleva
    agua exterior en la lectura cruda del freatico: el aviso de
    `M8.disenar_portico` que empieza por `M8.AVISO_NIVEL_SIN_ASCENSO`.
    """
    from src.modulos.M8_estructural import AVISO_NIVEL_SIN_ASCENSO
    e = informe.estructural
    portico = None if e is None else e.portico
    return portico is not None and any(
        a.startswith(AVISO_NIVEL_SIN_ASCENSO) for a in portico.avisos)


# ===========================================================================
# --- desempeño de la licuacion (decision del autor, 2026-12-08) --- Riesgos
# aceptados por desempeño
# ===========================================================================
# UNA CLASE PROPIA, NI CUMPLIMIENTO NI CONDICION. El suelo del punto licua
# (el EMS lo declara) y el proyecto lo trata por desempeño: acepta que licue
# y diseña para un nivel declarado, con medidas que limitan el daño. El
# programa no evalua ese desempeño --lo evalua un estudio, fuera de la app--,
# asi que la fila no puede decir «cumple»; y no falta ningun dato --el
# estudio y la aceptacion del riesgo residual estan declarados--, asi que
# tampoco es una condicion del cierre. Es un RIESGO ACEPTADO, y el titular lo
# nombra con el estudio que lo evalua y quien lo acepta: un «si» que lo
# callara diria mas de lo que el expediente sostiene.
RIESGO_LICUEFACCION_DESEMPENO = "licuefaccion_desempeno"
# --- E4/E5 por desempeño (2026-12-09) --- la estabilidad global sismica de
# un cabezal con FS < 1/phi y desplazamiento dentro del admisible (E4N), y la
# de la configuracion licuada (E4L).
RIESGO_GLOBAL_SISMICO = "global_sismico"
RIESGO_GLOBAL_LICUADA = "global_licuada"
ROTULOS_DE_RIESGO: Dict[str, str] = {
    RIESGO_LICUEFACCION_DESEMPENO: "licuefaccion tratada por desempeño",
    RIESGO_GLOBAL_SISMICO: "estabilidad global sismica admitida por "
                           "desplazamiento (Newmark)",
    RIESGO_GLOBAL_LICUADA: "estabilidad global con el suelo licuado",
}
ROTULO_CLASE_RIESGO = ("riesgo aceptado por desempeño, evaluado fuera de la "
                       "app")


@dataclass(frozen=True)
class RiesgoAceptado:
    """
    --- desempeño de la licuacion --- Una fila que el programa no da por
    cumplida ni por pendiente: el riesgo residual de un diseño por
    desempeño, evaluado fuera de la app (`estudio`) y aceptado por quien
    declara `aceptado_por`.
    """

    clase: str                     # una de ROTULOS_DE_RIESGO
    punto: Optional[str]
    que: str
    estudio: str
    aceptado_por: str

    def como_texto(self) -> str:
        donde = self.punto if self.punto is not None else "proyecto"
        return (f"[{donde}] {self.que} ({ROTULO_CLASE_RIESGO}: "
                f"{self.estudio}; aceptado por {self.aceptado_por})")


def _dato_de_la_socavacion(motivo: str) -> str:
    """
    --- cierre de condiciones (2026-12-08) --- Lo que levanta la condicion
    de la socavacion a la salida, segun por que no se estimo: el suelo del
    lecho si es lo que falta (o le falta un campo), y si no, la profundidad
    declarada de un estudio del cauce, que siempre la levanta.
    """
    declarada = f"'{CLAVE_SOCAVACION_DECLARADA}'"
    if CLAVE_MATERIAL_LECHO in motivo:
        return f"'{CLAVE_MATERIAL_LECHO}' o {declarada}"
    return declarada


def _sucs_de_suelo_fino(sucs: Any) -> bool:
    """
    --- aud3 B-2 --- True si el SUCS del punto trae algun simbolo de suelo
    fino (E.050, Figura 3), tambien en los dobles («ML-CL»).
    """
    return any(s.strip().upper() in SIMBOLOS_SUCS_FINOS
               for s in str(sucs or "").split("-"))


@dataclass
class InformePunto:
    """Lo que la corrida pudo establecer de un punto, y lo que la freno."""

    punto: PuntoCritico
    clasificacion: Optional[Clasificacion] = None
    resultado: Optional[ResultadoPunto] = None
    luz: Optional[DatoDeclarado] = None
    # EL CAUDAL DE DISEÑO CON SU ORIGEN (T-1): declarado por el estudio
    # hidrologico (columna `Q_m3s` o dato externo) o calculado por la Fase
    # 1-bis. Solo Familias A y B; None en la C y cuando el calculo se detuvo.
    caudal: Optional[CaudalDeDiseno] = None
    categoria_tr: Optional[DatoDeclarado] = None
    longitud: Optional[DatoDeclarado] = None
    tw: Optional[DatoDeclarado] = None
    # --- T-6 --- La longitud CALCULADA con lo que la produjo (metodo, altura
    # de terraplen por extremo, pasos de memoria) y la pendiente adoptada con
    # su origen. `longitud` sigue siendo el float que MD consume; esto es lo
    # que la memoria imprime, el mismo par que `tw` / `tw_sec13`. Las dos se
    # resuelven ANTES de la Fase 4 y por eso existen aunque el punto no
    # dimensione. `longitud_calculada` es None cuando la longitud se declaro.
    longitud_calculada: Optional[LongitudConducto] = None
    pendiente: Optional[PendienteAdoptada] = None
    # (bombeo, peralte) declarados para el punto, o (None, None). Viajan a
    # 7.B para que una pendiente transversal declarada junto a una longitud
    # DECLARADA no se descarte en silencio: 7.B lo avisa.
    transversales: Tuple[Optional[float], Optional[float]] = (None, None)
    # La cota del fondo de la ENTRADA con su procedencia (medida, o adoptada
    # por la regla de 'origen_cota_fondo_entrada'), resuelta antes de la Fase
    # 4 como la pendiente. La usan V4 y 7.A dentro de MD, el TW por cota y
    # 7.B; se guarda para que el aviso de fondo adoptado llegue a `avisos()`
    # tambien en el punto que NO dimensiona, con cualquier metodo de longitud
    # o con la longitud declarada (cierre de T-6). None si el punto no llego
    # a tener longitud, o si la cota no se pudo resolver: entonces se
    # detiene, con su nombre, quien la necesita.
    cota_entrada: Optional[CotaDeEntrada] = None
    # El TW con su PROCEDENCIA: por cual de las cuatro vias de Sec. 1.3 salio,
    # con que cota de agua y -- si fue por escenarios acotados -- con los dos
    # numeros del paso 3. `tw` sigue siendo el float que MD consume; esto es
    # lo que la memoria imprime, y son dos cosas distintas a proposito.
    tw_sec13: Optional[TWDeterminado] = None
    # --- T-2 --- Lo que el punto declaro sobre el acceso de mantenimiento
    # (`acceso_mantenimiento_previsto`, booleano opcional de --datos-
    # externos), o None si no declaro nada. No entra en ningun calculo.
    acceso_mantenimiento: Optional[DatoDeclarado] = None
    # La pendiente del CAUCE cuando la columna va vacia y la aporta el
    # Tablero 3.1. Se guarda como `DatoDeclarado` -- no se mete de tapadillo
    # en `punto` -- porque la memoria tiene que decir de donde salio: la fila
    # del CSV sigue mostrando la columna vacia, y esta fila muestra el valor
    # con su origen. Es el mismo par que ya forman `longitud` y `tw`.
    s_cauce: Optional[DatoDeclarado] = None
    # El punto CON los datos de tablero completados. `punto` sigue siendo la
    # fila del CSV tal como M0 la cargo, y esa distincion es la que permite
    # que la memoria imprima «columna vacia -- dato de un tablero externo» en
    # la fila de la columna Y el valor con su origen en la suya.
    punto_completado: Optional[PuntoCritico] = None
    # --- T-4 --- El dictamen de la matriz de durabilidad (Sec. 3.3). Se
    # calcula para todo punto que pasa la Fase 2, antes del bucle de MD.
    # None si el punto no llego a la Fase 3, o si la etapa se bloqueo (hay
    # entonces un bloqueo `ETAPA_DURABILIDAD` y el bucle de MD no corre).
    durabilidad: Optional[DictamenDurabilidad] = None
    proteccion: Optional[ProteccionSalida] = None
    # --- T-8 --- Las otras dos piezas de la Fase 6: la proteccion de la
    # ENTRADA y la profundidad de socavacion a la salida que se entrega al
    # desplante del cabezal (la hoya de HEC-14 Cap. 5, o la declarada).
    proteccion_entrada: Optional[ProteccionEntrada] = None
    socavacion: Optional[SocavacionSalida] = None
    # --- caja de entrada (paso 4) --- CAJA.CAIDA (la lamina cae dentro de
    # la caja), evaluada en la Fase 6 sobre el diseño adoptado. None sin
    # caja, o si su etapa se detuvo (hay entonces un `Bloqueo`).
    caida_caja: Optional[Verificacion] = None
    # --- T-7a --- La EMBOCADURA del punto (cabezal con aleros o recto, y el
    # angulo de los aleros), resuelta antes de la Fase 4 en los dos alcances
    # -- entra a la coherencia de la embocadura del marco y a la proteccion
    # de entrada --, y el CABEZAL del punto (Fase 9, solo a expediente y solo
    # si el punto se dimensiono y paso por 7.B). `coherencia_embocadura` es
    # la nota de la comprobacion del marco, o None si no habia que comprobar.
    embocadura: Optional[Any] = None
    coherencia_embocadura: Optional[str] = None
    cabezal: Optional[Any] = None
    # --- T-7b --- Lo que el servicio tiene que decir en voz alta al armar
    # los datos de expediente de V5 y V8 (el ancho declarado por debajo del
    # piso del DG-2018, la semilongitud tomada como L/2). Sale por `avisos()`.
    avisos_de_expediente: List[str] = field(default_factory=list)
    # --- almacenamiento-terraplen (ficha TPE-01) --- Lo que el transito por
    # embalse tiene que decir del punto ANTES del bucle de MD (la obra sin
    # curva cota-volumen, o con un caudal que no se puede transitar): el
    # pico del racional entra entero. Los del transito de la seccion
    # adoptada viajan en `resultado.transito.avisos`.
    avisos_de_almacenamiento: List[str] = field(default_factory=list)
    # --- arreglos de fallas (punto 3, regla TPE-01 del autor) --- el
    # transito que se calculo y NO se aplico porque no cambia la seccion (o
    # el bucle con el no cierra): su `ResultadoTransito`, para que la memoria
    # lo muestre como calculado y descartado. None si se aplico o no hubo.
    transito_no_aplicado: Optional[Any] = None
    # --- VE-5 (catlic) --- la Fase 0-bis del punto (`ML.evaluar_licuefaccion`):
    # no aplica, o el resultado del EMS contrastado. Lo que falta es Bloqueo.
    licuefaccion: Optional[Verificacion] = None
    # --- desempeño de la licuacion --- el `licuefaccion_ems` validado con
    # que corrio la Fase 0-bis (del punto o de `globales`), o None: dice si
    # el suelo que licua se trata por mitigacion o por desempeño.
    licuefaccion_declarada: Optional[dict] = None
    # --- auditoria Fable 09/12 (B-1) --- True si ese dato es el de
    # `globales`: lo que le falte es UNA condicion del proyecto, no una por
    # obra (`Informe._condiciones_del_proyecto`).
    licuefaccion_del_proyecto: bool = False
    # --- desempeño de la licuacion --- la fila V7-L (flotacion con la
    # sobrepresion de poros del suelo lateral licuado), o None si el punto
    # no licua; con la base sobre el freatico medido sale «no aplica». Y el
    # suelo lateral que el punto declara, del que sale su ru (m-5).
    flotacion_licuada: Optional[Verificacion] = None
    suelo_lateral_declarado: Optional[dict] = None
    # --- cierre de condiciones (2026-12-08) --- la procedencia declarada
    # del caudal del punto, por partes (`MH.validar_procedencia_caudal`),
    # comprobada contra su Q; None si el punto no la declara.
    procedencia_caudal: Optional[dict] = None
    # --- VE-5 (ficha T8-11) --- los datos de la Fase 6 por encima de su
    # techo de transcripcion declarado (`M6.avisos_de_transcripcion`).
    avisos_de_transcripcion: List[str] = field(default_factory=list)
    geometria: Optional[CompatibilidadGeometrica] = None
    cama_apoyo: Optional[Any] = None
    # --- T-5 --- La Fase 8 del conducto de la seccion aceptada: la clase, la
    # plancha o el perfil elegidos, el relleno maximo, los pasos de carga y
    # los avisos (INF-3.3.5). Sus verificaciones F8.* son las MISMAS que la
    # Fase 5 ya puso en `resultado.verificaciones`; aqui viaja lo demas. None
    # si el punto no se dimensiono, si la Fase 5 difirio la Fase 8 (relleno
    # fuera del dominio del metodo de la carga viva, a nivel de perfil) o si
    # es un marco a nivel de perfil (su demanda es de expediente).
    estructural: Optional[ResultadoEstructural] = None
    espaciamiento: Optional[Espaciamiento] = None
    # --- T-9 --- El tramo de cuneta que descarga en este alivio (Familia B)
    # y su verificacion VB1. Lo llena `correr` DESPUES de todos los puntos,
    # porque el tramo necesita la obra B anterior: None fuera de la Familia
    # B y en `correr_punto` suelto.
    tramo_alivio: Optional[TramoDeAlivio] = None
    # --- T-9 (correcciones, H1) --- VB2: el caudal de aporte del alivio
    # contra la capacidad de la cuneta, con la capacidad y sus pasos. None
    # fuera de la Familia B o sin caudal del punto.
    aporte_alivio: Optional[AporteDelAlivio] = None
    # --- Fase 10 con bordillo (2026-12-02) --- El tramo del lado de
    # progresivas MAYORES, cuando el punto lo declara (`fin_tramo_cuneta_km`):
    # su VB1+ y, con los dos tramos conocidos, la VB2+ de su parte del
    # caudal. None sin declararlo.
    tramo_alivio_mayor: Optional[TramoDeAlivio] = None
    aporte_alivio_mayor: Optional[AporteDelAlivio] = None
    # --- T-9 (correcciones) --- si la Fase 2 clasifico el punto como
    # alcantarilla: VB1 solo se evalua para las que si (`correr_punto`).
    fase_2_cerrada: bool = False
    # Escalones que MD probo, en orden. Es el entregable 1 de la Fase 11
    # ("iteraciones"): la memoria tiene que poder decir por que se descarto el
    # diametro anterior al adoptado. Se llena tambien cuando el punto no cierra.
    traza: List[PasoDiseno] = field(default_factory=list)
    bloqueos: List[Bloqueo] = field(default_factory=list)
    # --- VE-5 met --- Fase 11: la fila del cuadro de compatibilidad
    # rasante-alcantarilla (entregable 9, la salida de 7.A; en los dos
    # alcances y en todo punto, con el motivo cuando no hay tamizado) y el
    # metrado del punto (entregable 8; solo a expediente y solo con el
    # cabezal: un renglon que no se pudo medir es un `Bloqueo` de
    # FASE_METRADOS en `bloqueos`).
    compatibilidad_rasante: Optional[FilaCompatibilidadRasante] = None
    metrado: Optional[MetradoDelPunto] = None
    # --- VE-6 (item 22 del censo; fichas T6-01 y T7A-06) --- La pasada de
    # refinamiento del control de salida con la longitud entre cabezales
    # (`M4.RefinamientoLongitud`), o None si no corrio (sin cabezal, longitud
    # declarada o terraplen simetrico). Su paso (9.0.6) y su aviso viajan
    # tambien en `cabezal`, que es por donde la memoria y `avisos()` los leen.
    refinamiento_longitud: Optional[Any] = None
    # --- VE-7 (lote A, A2) --- la embocadura del marco declarada por punto
    # (`embocadura_cajon_del_punto`, {"carta", "ke"}) con que corrio, o None.
    embocadura_cajon_del_punto: Optional[dict] = None
    # --- canales excavados --- los canales de entrada y de salida que la
    # obra declara (`canal_entrada_del_punto`, `canal_salida_del_punto`),
    # calculados y verificados (`MC.disenar_canal`); vacio sin la clave.
    canales: Tuple[Any, ...] = ()

    @property
    def punto_de_calculo(self) -> PuntoCritico:
        """
        El punto que va al pipeline: la fila del CSV completada con los datos
        que un tablero externo aporto.

        Existe para que `punto` NO cambie. Todo lo que imprime procedencia
        --`M11._tabla_datos`-- lee `punto` y sigue diciendo la verdad sobre el
        CSV; todo lo que CALCULA lee este.
        """
        return self.punto_completado or self.punto

    @property
    def dimensionado(self) -> bool:
        return self.resultado is not None and self.resultado.aceptado

    def verificaciones(self) -> Tuple[Tuple[str, Verificacion], ...]:
        """Las verificaciones de todas las fases, cada una con su fase."""
        filas: List[Tuple[str, Verificacion]] = []
        if self.clasificacion is not None:
            filas.append((FASE_CLASIFICACION,
                          self.clasificacion.verificacion_luz))
        if self.resultado is not None:
            filas.extend((FASE_DISENO, v) for v in self.resultado.verificaciones)
        if self.caida_caja is not None:
            filas.append((FASE_PROTECCION, self.caida_caja))
        if self.geometria is not None:
            filas.extend((FASE_GEOMETRIA, v) for v in self.geometria.verificaciones)
        # --- canales excavados --- CE1..CE5 y CS1..CS5.
        filas.extend((FASE_CANALES, v) for canal in self.canales
                     for v in canal.verificaciones)
        # --- T-7a --- la compatibilidad del cabezal con el conducto (CB1 a
        # CB7, por extremo): con dimensiones propuestas por regla cumplen
        # por construccion; con declaradas, una incumplida cuenta.
        if self.cabezal is not None:
            filas.extend((FASE_CABEZAL, v) for v in self.cabezal.verificaciones)
        # --- VE-5 (m8) --- el armado del portico del marco (A1 a A6 por
        # seccion y cara), a expediente.
        if self.estructural is not None and \
                self.estructural.portico is not None:
            filas.extend((FASE_ESTRUCTURAL, v)
                         for v in self.estructural.portico.verificaciones)
        # --- losas de aproximacion (M8b) --- las de la losa portante.
        if self.estructural is not None and                 self.estructural.losa_portante is not None:
            filas.extend((FASE_ESTRUCTURAL, v) for v in
                         self.estructural.losa_portante.verificaciones)
        # --- T-9 --- Las dos de la Fase 10, y las dos pueden fallar: VB2, el
        # caudal de aporte contra la capacidad de la cuneta (la condicion
        # literal del Manual, H1 de la auditoria), y VB1, el espaciamiento
        # adoptado por tramo (INF-5.1.12).
        if self.aporte_alivio is not None and \
                self.aporte_alivio.verificacion is not None:
            filas.append((FASE_ALIVIO, self.aporte_alivio.verificacion))
        if self.tramo_alivio is not None and \
                self.tramo_alivio.verificacion is not None:
            filas.append((FASE_ALIVIO, self.tramo_alivio.verificacion))
        # --- Fase 10 con bordillo --- VB2+ y VB1+, las del tramo del lado de
        # progresivas mayores, cuando el punto lo declara.
        if self.aporte_alivio_mayor is not None and \
                self.aporte_alivio_mayor.verificacion is not None:
            filas.append((FASE_ALIVIO, self.aporte_alivio_mayor.verificacion))
        if self.tramo_alivio_mayor is not None and \
                self.tramo_alivio_mayor.verificacion is not None:
            filas.append((FASE_ALIVIO, self.tramo_alivio_mayor.verificacion))
        # --- desempeño de la licuacion --- V7-L, la flotacion con la
        # sobrepresion de poros del suelo lateral licuado: puede fallar.
        if self.flotacion_licuada is not None:
            filas.append((FASE_LICUEFACCION, self.flotacion_licuada))
        return tuple(filas)

    def incumplidas(self) -> Tuple[Verificacion, ...]:
        return tuple(v for _, v in self.verificaciones() if not v.cumple)

    def con_aviso(self) -> Tuple[Verificacion, ...]:
        """
        --- T-2 --- Las verificaciones de la seccion aceptada cuyo estado es
        INDICADOR: se dispararon y el diseño NO se detuvo (V2b bajo
        'regimen_v2b' = indicador_con_aviso; V1 bajo
        'borde_libre_bajo_tw_ahogante' = aviso). No son incumplidas --el
        punto dimensiona-- y por eso mismo hay que contarlas aparte: un
        RESUMEN que dijera «incumplidas: 0» y nada mas las callaria.
        """
        return tuple(v for _, v in self.verificaciones()
                     if v.estado is EstadoDeVerificacion.INDICADOR)

    def indicadores_de_hidrologia(self) -> Tuple[Any, ...]:
        """
        --- T-1 --- Los pasos de la Fase 1-bis que salieron como INDICADOR:
        el caudal se calculo y el punto no se detiene, pero un contraste de
        la memoria hidrologica se disparo (la lluvia de diseño por debajo de
        un año ya registrado, la serie mas corta que lo recomendado, la
        cuenca fuera de la poblacion de su formula, el tiempo de
        concentracion por debajo de la duracion minima). Cuentan en el
        RESUMEN junto a las verificaciones con aviso (`Informe.resumen`);
        su texto esta en `avisos()`.
        """
        if self.caudal is None:
            return ()
        return tuple(p for p in self.caudal.pasos
                     if p.veredicto is not None
                     and p.veredicto.tipo is TipoDeVeredicto.INDICADOR)

    def indicadores_de_proteccion(self) -> Tuple[Any, ...]:
        """
        --- T-8 --- Los pasos de la Fase 6 que salieron como INDICADOR: la
        velocidad de salida o de entrada supera la admisible del terreno
        (Tabla Nº 11) y el diseño no se detiene. Cuentan en el RESUMEN junto
        a las verificaciones con aviso, como los de la Fase 1-bis; su texto
        esta en `avisos()`.
        """
        pasos = []
        for pieza in (self.proteccion, self.proteccion_entrada):
            if pieza is not None:
                pasos.extend(p for p in pieza.pasos
                             if p.veredicto is not None
                             and p.veredicto.tipo is TipoDeVeredicto.INDICADOR)
        return tuple(pasos)

    def avisos_de_geometria(self) -> Tuple[str, ...]:
        """
        --- T-6 --- Los avisos de la Sec. 7.B, en el orden del calculo: el
        fondo de entrada adoptado igual al terreno («medir en el cauce»), la
        pendiente que gobierna un extremo de la banda adoptada, la plataforma
        tomada horizontal y la pendiente transversal declarada que no se
        aplico. Si el punto llego a 7.B son los de
        `CompatibilidadGeometrica.avisos`; si no llego, los de la cota de
        entrada, la pendiente y la longitud que se resolvieron ANTES de la
        Fase 4 y entraron al diseño de cada escalon: un punto que no
        dimensiona los lleva igual, y en el MISMO orden.

        EL DEL FONDO ADOPTADO SALE DE LA COTA DE ENTRADA, NO DE LA LONGITUD
        (cierre de T-6): el metodo simetrico y la longitud declarada no lo
        llevan, y V4, 7.A y el TW por cota usaron esa cota igual. Leerlo solo
        de la longitud lo callaba en esos dos casos.

        EL DE ESVIAJE NO ESTA AQUI: G3 es una verificacion con veredicto
        INDICADOR y sale por `con_aviso`, como V2b. Asi cada aviso se imprime
        una vez y el RESUMEN cuenta a G3 con las demas.
        """
        if self.geometria is not None:
            return tuple(self.geometria.avisos)
        candidatos: List[str] = []
        if self.cota_entrada is not None:
            candidatos.append(self.cota_entrada.aviso)
        if self.pendiente is not None:
            candidatos.append(aviso_de_pendiente(
                self.pendiente,
                None if self.longitud is None else self.longitud.valor))
        if self.longitud_calculada is not None:
            candidatos.extend(self.longitud_calculada.avisos)
        avisos: List[str] = []
        for aviso in candidatos:
            if aviso and aviso not in avisos:
                avisos.append(aviso)
        return tuple(avisos)

    def avisos(self) -> Tuple[str, ...]:
        """
        --- T-2 --- Los AVISOS del punto: lo que la corrida tiene que decir
        en voz alta sin detenerse. Son tres clases: el TW obtenido con la
        seccion ADOPTADA del receptor (INF-3.2.8, `TWDeterminado.avisos`),
        el acceso de mantenimiento declarado como NO previsto, y cada
        verificacion que salio como INDICADOR (`con_aviso`), con su codigo y
        la explicacion de su veredicto. Los imprimen la CLI y el JSON con el
        MISMO texto, que sale de aqui.
        """
        avisos: List[str] = []
        # --- T-1 --- Primero los de la Fase 1-bis, en el orden del calculo:
        # el aviso permanente del caudal declarado (el criterio FEN no lo
        # alcanza), y los del caudal calculado (lluvia de diseño por debajo
        # de lo observado, serie corta o con huecos, tiempo de concentracion
        # extrapolado, duracion minima adoptada).
        if self.caudal is not None:
            avisos.extend(self.caudal.avisos)
        # --- almacenamiento-terraplen --- y los del transito por embalse.
        avisos.extend(self.avisos_de_almacenamiento)
        transito = (None if self.resultado is None
                    else self.resultado.transito)
        if transito is not None:
            avisos.extend(a for a in transito.avisos if a not in avisos)
        if self.tw_sec13 is not None:
            avisos.extend(self.tw_sec13.avisos)
        acceso = self.acceso_mantenimiento
        if acceso is not None and acceso.valor is False:
            avisos.append(AVISO_SIN_ACCESO_DE_MANTENIMIENTO)
        # --- T-6 --- Los de la geometria de 7.B, detras de los datos del
        # punto y delante de los indicadores (G3, el de esviaje, es uno de
        # ellos y sale en el bucle de abajo).
        avisos.extend(self.avisos_de_geometria())
        # --- canales excavados --- lo que el canal dice sin ser una
        # verificacion (la entrada mas deprimida que lo usual).
        for canal in self.canales:
            avisos.extend(a for a in canal.avisos if a not in avisos)
        # --- hidraulica-envolvente --- los de la hidraulica de la combinacion
        # adoptada (el perfil no evaluable con la envolvente como metodo).
        hidraulica = (None if self.resultado is None
                      else self.resultado.resultado_hidraulico)
        if hidraulica is not None:
            avisos.extend(a for a in hidraulica.avisos if a not in avisos)
        for v in self.con_aviso():
            explicacion = (v.paso.veredicto.explicacion
                           if v.paso is not None and v.paso.veredicto is not None
                           else "")
            avisos.append(
                f"{v.codigo}: indicador disparado; el diseño no se detiene"
                + (f" -- {explicacion}" if explicacion else ""))
        # --- VE-5 (ficha T8-11) --- los datos de la Fase 6 que parecen mal
        # transcritos, delante de lo que la fase calculo con ellos.
        avisos.extend(self.avisos_de_transcripcion)
        # --- T-8 --- Los de la Fase 6: lo que no se pudo comparar o estimar
        # por falta de un dato del sitio, lo que la fuente no cubre, y donde
        # lo adoptado queda por debajo de lo que HEC-14 daria.
        for pieza in (self.proteccion, self.proteccion_entrada,
                      self.socavacion):
            if pieza is not None:
                avisos.extend(pieza.avisos)
        # --- T-5 --- Y los de la Fase 8: la plancha del TMC que la Fase 8
        # exige mas gruesa que la adoptada para la geometria, la costura
        # verificada con la resistencia de otra fabricacion, y la carga viva
        # despreciada por el permiso de 3.6.1.2.6a cuando el proyecto lo toma.
        if self.estructural is not None:
            avisos.extend(self.estructural.avisos)
        # --- T-7a --- los de la embocadura (la caja receptora que un punto
        # de la Familia B no puede declarar) y los del cabezal del punto (el
        # desplante de salida sin socavacion entregada, con su motivo; el
        # desnivel del talud a lo largo de un muro normal al eje con
        # esviaje; la regla del tipo por altura total). Las CB incumplidas
        # no van aqui: son verificaciones y salen por `incumplidas`.
        if self.embocadura is not None:
            avisos.extend(self.embocadura.avisos)
        if self.cabezal is not None:
            avisos.extend(self.cabezal.avisos)
        # --- T-7b --- los de los datos de expediente de V5 y V8.
        avisos.extend(a for a in self.avisos_de_expediente if a not in avisos)
        # --- VE-5 (catlic) --- los de la Fase 0-bis (zona 2; suelo que
        # licua con mitigacion declarada).
        if self.licuefaccion is not None:
            avisos.extend(a for a in self.licuefaccion.avisos if a not in avisos)
        # --- verificacion de T-7 --- y los que una verificacion de la
        # seccion aceptada lleva consigo sin cambiar su veredicto
        # (`Verificacion.avisos`): la carga del evento extremo de V8 en la
        # banda de cautela de la aproximacion de barril lleno, o acotada a
        # la de diseño.
        for _, v in self.verificaciones():
            avisos.extend(a for a in v.avisos if a not in avisos)
        # --- VE-3.13 (decision 8 del dueño) --- el diametro que goberno el
        # nivel del receptor: lo que bastaria por la hidraulica sola y la
        # alternativa de cota, con el texto que MD emitio.
        gobierno = (self.resultado.gobierno_por_receptor
                    if self.resultado is not None else None)
        if gobierno is not None and gobierno.aviso not in avisos:
            avisos.append(gobierno.aviso)
        # --- T-9 --- Los de la Fase 10: los de la longitud por capacidad
        # (pendiente de la cuneta fuera de la banda del Manual, capacidad
        # gobernada por la velocidad limite, los del caudal de aporte) y el
        # del tramo que no se pudo verificar.
        if self.aporte_alivio is not None:
            avisos.extend(a for a in (self.aporte_alivio.capacidad.avisos
                                      if self.aporte_alivio.capacidad
                                      is not None else ())
                          if a not in avisos)
            if self.aporte_alivio.aviso:
                avisos.append(self.aporte_alivio.aviso)
        if self.espaciamiento is not None:
            avisos.extend(a for a in self.espaciamiento.avisos
                          if a not in avisos)
        # --- T-9 (correcciones, H2 y H3) --- Los huecos de cuneta que VB1 no
        # mira. El tramo SIN evaluar ya no es un aviso: es un `Bloqueo` del
        # punto que espera el dato que lo destraba (`TramoDeAlivio.falta`),
        # y cuenta para el cierre.
        if self.tramo_alivio is not None:
            avisos.extend(a for a in self.tramo_alivio.avisos
                          if a not in avisos)
        # --- Fase 10 con bordillo --- los del lado de progresivas mayores.
        if self.aporte_alivio_mayor is not None and \
                self.aporte_alivio_mayor.aviso and \
                self.aporte_alivio_mayor.aviso not in avisos:
            avisos.append(self.aporte_alivio_mayor.aviso)
        if self.tramo_alivio_mayor is not None:
            avisos.extend(a for a in self.tramo_alivio_mayor.avisos
                          if a not in avisos)
        return tuple(avisos)

    def bloqueos_reales(self) -> Tuple[Bloqueo, ...]:
        """
        Los bloqueos que SI cuentan: los que no son una decision de alcance.
        Es la cuenta que la tabla de puntos de la GUI y el volcado tienen que
        compartir (EXT-G-02): sumar `len(bloqueos)` mezcla lo diferido.
        """
        return tuple(b for b in self.bloqueos if not b.diferido_por_alcance)

    def condiciones_del_cierre(self) -> Tuple[CondicionDelCierre, ...]:
        """
        --- aud2 B-01 --- Las verificaciones del punto que la corrida no
        evaluo por falta de un dato, en el orden de la memoria: la velocidad
        contra el terreno (Fase 6, salida y entrada), la socavacion a la
        salida (Fase 6) y la estabilidad global de cada cabezal (Fase 9).
        Lo que ya es un bloqueo (E4 pendiente de la fila de phi, una etapa
        detenida) no se repite aqui: ese cuenta como bloqueo.
        """
        condiciones: List[CondicionDelCierre] = []
        id_punto = self.punto.id
        # --- aud2 M-04 --- el suelo que licua con una mitigacion declarada
        # y no verificada: la Fase 0-bis y las filas sismicas E1 a E3.
        # --- desempeño de la licuacion --- o con el diseño por desempeño
        # declarado sin la aceptacion del riesgo residual. Con la aceptacion
        # no hay condicion: es un riesgo aceptado (`riesgos_aceptados`).
        declarada = self.licuefaccion_declarada
        licua = ML.condicion_de_licuefaccion(self.licuefaccion, declarada)
        desempeno = ML.es_desempeno(declarada)
        # --- auditoria Fable 09/12 (B-1) --- la aceptacion de un desempeño
        # declarado para todo el proyecto se cuenta una vez, en el `Informe`.
        if licua is not None and not (desempeno
                                      and self.licuefaccion_del_proyecto):
            condiciones.append(CondicionDelCierre(
                (CONDICION_LICUEFACCION_SIN_ACEPTACION if desempeno
                 else CONDICION_LICUEFACCION), id_punto,
                f"licuefaccion (Fase 0-bis, 0B.1): {licua}; las filas "
                "sismicas E1 a E3 de los cabezales quedan condicionadas a "
                + ("esa aceptacion" if desempeno else "la mitigacion"),
                ML.dato_de_la_condicion(declarada)))
        # --- auditoria Fable 09/12 (m-5) --- V7-L con un ru adoptado.
        ru = ML.condicion_del_ru_adoptado(self.flotacion_licuada,
                                          self.suelo_lateral_declarado)
        if ru is not None:
            condiciones.append(CondicionDelCierre(
                CONDICION_RU_ADOPTADO, id_punto, *ru))
        condiciones.extend(self._condiciones_de_la_velocidad())
        if self.socavacion is not None and not self.socavacion.resuelta:
            # --- cierre de condiciones (2026-12-08) --- con el motivo REAL
            # (`motivo_no_estimada`): no siempre falta el suelo del lecho.
            motivo = self.socavacion.motivo_no_estimada
            condiciones.append(CondicionDelCierre(
                CONDICION_SOCAVACION, id_punto,
                "socavacion a la salida sin estimar (HEC-14 Cap. 5): "
                + (f"{motivo}; " if motivo else "")
                + "el desplante del cabezal de salida queda sin profundidad "
                "de socavacion",
                _dato_de_la_socavacion(motivo)))
        condiciones.extend(self._condiciones_del_suelo_del_cabezal())
        condiciones.extend(self._condiciones_de_la_licuada())
        if self.cabezal is not None:
            por_extremo: Dict[str, set] = {}
            for e in self.cabezal.estabilidad:
                por_criterio = {c for c, _ in e.pendientes_por_criterio}
                codigos = {c for c, _ in e.pendientes} - por_criterio
                if codigos:
                    por_extremo.setdefault(e.extremo, set()).update(codigos)
            for extremo, codigos in por_extremo.items():
                condiciones.append(CondicionDelCierre(
                    CONDICION_ESTABILIDAD_GLOBAL, id_punto,
                    f"{' y '.join(sorted(codigos))} del cabezal de {extremo} "
                    "(estabilidad global del muro y del talud, AASHTO LRFD "
                    "11.6.3.7; E.050 39.13.6 b y Art. 30.3) sin evaluar: "
                    "diferidas al estudio de suelos, fuera del alcance del "
                    "programa; se levantan con el FS del analisis de "
                    "equilibrio limite con el EMS",
                    f"'{CLAVE_ESTABILIDAD_GLOBAL_DECLARADA}'"))
        return tuple(condiciones)

    def _condiciones_del_suelo_del_cabezal(
            self) -> Tuple[CondicionDelCierre, ...]:
        """
        --- aud3 B-2 --- Lo que E1 y E3 de los cabezales dejan sin verificar
        del suelo de fundacion:

          * una por cabezal, si el suelo declarado es una capa
            (`espesor_capa_m`) y no se declaro el estrato que tiene debajo:
            AASHTO LRFD 10.6.3.1.2d manda contarlo;
          * una por punto, si el estrato inferior se declaro drenado, el SUCS
            del punto es de un suelo fino (E.050, Figura 3) y no se declaro su
            resistencia no drenada: AASHTO 10.6.3.1.2a manda evaluar los
            suelos cohesivos en esfuerzos totales. El programa no deduce el
            parametro del SUCS: avisa de que falta el analisis.
        """
        if self.cabezal is None:
            return ()
        condiciones, sin_cu = [], False
        vistos = set()
        for e in self.cabezal.estabilidad:
            suelo = e.suelo_fundacion
            if suelo is None or e.extremo in vistos:
                continue
            vistos.add(e.extremo)
            if falta_el_estrato_inferior(suelo):
                condiciones.append(CondicionDelCierre(
                    CONDICION_ESTRATO_INFERIOR, self.punto.id,
                    f"E1 y E3 del cabezal de {e.extremo}: el suelo de "
                    "fundacion declarado es una capa de "
                    f"{suelo[CAMPO_ESPESOR_CAPA]:g} m y el terreno que queda "
                    "debajo no se verifica (AASHTO LRFD 10.6.3.1.2d a f)",
                    f"'{CLAVE_SUELO_FUNDACION}.{CAMPO_ESTRATO_INFERIOR}'"))
            inferior = suelo.get(CAMPO_ESTRATO_INFERIOR)
            sin_cu = sin_cu or (
                inferior is not None and not inferior["cohesivo"]
                and CAMPO_CU_ESTRATO not in inferior
                and _sucs_de_suelo_fino(self.punto.sucs_fundacion))
        if sin_cu:
            condiciones.append(CondicionDelCierre(
                CONDICION_NO_DRENADO, self.punto.id,
                "portante y deslizamiento de los cabezales sobre un suelo "
                f"fino (SUCS {self.punto.sucs_fundacion}) verificados solo en "
                "esfuerzos efectivos: falta el analisis en esfuerzos totales "
                "(AASHTO LRFD 10.6.3.1.2a)",
                f"'{CLAVE_SUELO_FUNDACION}.{CAMPO_ESTRATO_INFERIOR}."
                f"{CAMPO_CU_ESTRATO}', de veleta de campo o ensayo UU"))
        return tuple(condiciones)

    def _condiciones_de_la_licuada(self) -> Tuple[CondicionDelCierre, ...]:
        """
        --- E4/E5 por desempeño --- Una por cabezal, si el suelo del punto
        licua y los codigos declarados de E4/E5 no traen `post_licuacion`.
        Sin nada declarado, la condicion es la de siempre (E4/E5 sin
        evaluar). Si la licuacion se trata por desempeño, no: la
        configuracion licuada la evalua el estudio declarado y ya la cuenta
        la 0B.1, como riesgo aceptado o como la condicion de su firma; el FS
        del cabezal saldria como indicador de ese mismo riesgo.
        """
        if (self.cabezal is None
                or ML.es_desempeno(self.licuefaccion_declarada)
                or not ML.condicion_de_licuefaccion(
                    self.licuefaccion, self.licuefaccion_declarada)):
            return ()
        faltan: Dict[str, Tuple[str, ...]] = {}
        for e in self.cabezal.estabilidad:
            declarada = e.global_declarada or {}
            faltan[e.extremo] = tuple(
                c for c in CODIGOS_GLOBALES if c in declarada
                and CAMPO_POST_LICUACION not in declarada[c])
        return tuple(CondicionDelCierre(
            CONDICION_GLOBAL_LICUADA, self.punto.id,
            f"{' y '.join(codigos)} del cabezal de {extremo} con el suelo "
            "licuado sin declarar (AASHTO LRFD 10.5.4.2 pide analizar las "
            "dos configuraciones)",
            f"'{CLAVE_ESTABILIDAD_GLOBAL_DECLARADA}...{CAMPO_POST_LICUACION}'")
            for extremo, codigos in faltan.items() if codigos)

    def _condiciones_de_la_velocidad(self) -> Tuple[CondicionDelCierre, ...]:
        """
        La velocidad de salida y la de entrada contra la maxima admisible
        del terreno (Tabla Nº 11), cuando esa comparacion no esta hecha:

          * falta el terreno o el regimen declarados (aud2 B-01);
          * --- auditoria Fable 09/12 (m-11) --- no hay velocidad de entrada
            que comparar, porque M4 no la publica en ese control;
          * --- m-11 --- la comparacion se hizo y NO CONCLUYE: la velocidad
            no supera la admisible pero es una cota inferior de la real.

        Que la velocidad SUPERE la admisible no es una condicion: es un
        contraste hecho, y el cauce se protege.
        """
        condiciones: List[CondicionDelCierre] = []
        for pieza, donde, clase in (
                (self.proteccion, "salida", CONDICION_VELOCIDAD_SALIDA),
                (self.proteccion_entrada, "entrada",
                 CONDICION_VELOCIDAD_ENTRADA)):
            if pieza is None:
                continue
            texto = (f"velocidad de {donde} sin comparar con la maxima "
                     "admisible del terreno (Tabla Nº 11 del Manual)")
            faltan = tuple(pieza.faltan_para_el_contraste)
            admisible = pieza.velocidad_admisible
            dato = ""
            if faltan:
                dato = " y ".join(f"'{d}'" for d in faltan)
            elif admisible is None:
                texto += ": el programa no publica la velocidad de esa boca"
                dato = f"la velocidad de {donde} en el regimen de la boca"
            elif not admisible.concluyente:
                texto += (": el contraste no concluye, la velocidad calculada "
                          "es una cota inferior de la real")
                dato = f"la velocidad de {donde} al tirante de borde"
            if dato:
                condiciones.append(CondicionDelCierre(
                    clase, self.punto.id, texto, dato))
        return tuple(condiciones)

    def partes_de_la_lluvia(self) -> Tuple[dict, ...]:
        """
        --- cierre de condiciones (2026-12-08) --- Las partes del caudal
        declarado que dependen de la lluvia, segun su procedencia
        (`procedencia_caudal`); vacio si el punto no la declara. La lee la
        fila 3.2 del Tablero 3 (`tableros._serie_con_los_anios_fen`).
        """
        if self.procedencia_caudal is None:
            return ()
        return tuple(c for c in self.procedencia_caudal["componentes"]
                     if c["depende_de_la_lluvia"])

    def caudal_confirmado_por_el_operador(self) -> bool:
        """
        --- auditoria Fable 09/12 (M-5) --- Si la procedencia declarada del
        caudal trae la confirmacion de quien opera el canal. La lee la fila
        3.1 del Tablero 3 (`tableros._tw_y_familia_c`).
        """
        return MH.confirmada_por_el_operador(self.procedencia_caudal)

    def riesgos_aceptados(self) -> Tuple[RiesgoAceptado, ...]:
        """
        --- desempeño de la licuacion --- Los riesgos del punto aceptados
        por desempeño: hoy, el suelo que licua tratado por desempeño con su
        estudio y la aceptacion del riesgo residual declarados.
        """
        declarada = self.licuefaccion_declarada
        que = ML.riesgo_aceptado_de_licuefaccion(self.licuefaccion, declarada)
        if que is None:
            return ()
        return (RiesgoAceptado(
            RIESGO_LICUEFACCION_DESEMPENO, self.punto.id,
            f"licuefaccion (Fase 0-bis, 0B.1): {que}; las filas sismicas E1 "
            "a E3 de los cabezales valen para la configuracion no licuada",
            declarada[ML.CAMPO_ESTUDIO_DESEMPENO],
            ML.texto_de_las_aceptaciones(declarada)),)


    def riesgos_de_la_global(self) -> Tuple[RiesgoAceptado, ...]:
        """
        --- E4/E5 por desempeño (2026-12-09) --- Uno por cabezal y por clase:
        las filas E4N/E5N y E4L/E5L en INDICADOR cuyo riesgo esta aceptado.
        El de la configuracion licuada lo acepta quien acepta la licuacion
        del punto. Sin la firma no hay riesgo aceptado: es una condicion del
        cierre del proyecto (`Informe._condiciones_del_proyecto`).
        """
        if self.cabezal is None:
            return ()
        riesgos = []
        for e in self.cabezal.estabilidad:
            declarada = e.global_declarada or {}
            for letra, clase in (("N", RIESGO_GLOBAL_SISMICO),
                                 ("L", RIESGO_GLOBAL_LICUADA)):
                filas = [v for v in e.globales
                         if v.codigo.startswith(tuple(
                             f"{c}{letra}-" for c in CODIGOS_GLOBALES))
                         and v.estado is EstadoDeVerificacion.INDICADOR]
                firmado = (_desplazamiento_aceptado(declarada.get(CAMPO_DESEMPENO_SISMICO))
                           if clase == RIESGO_GLOBAL_SISMICO else
                           declarada.get(CAMPO_LICUACION_ACEPTADA)
                           == LICUACION_ACEPTADA)
                if not filas or not firmado:
                    continue
                cifras = "; ".join(
                    f"{v.codigo.split('-')[0]} {v.valor_obtenido:.3f} contra "
                    f"{v.valor_admisible:.3f}" for v in filas)
                quien = (texto_de_la_aceptacion(
                    declarada[CAMPO_DESEMPENO_SISMICO])
                    if clase == RIESGO_GLOBAL_SISMICO else
                    next((r.aceptado_por for r in self.riesgos_aceptados()),
                         "quien acepta la licuacion del punto"))
                riesgos.append(RiesgoAceptado(
                    clase, self.punto.id,
                    f"cabezal de {e.extremo}, {ROTULOS_DE_RIESGO[clase]}: "
                    f"{cifras}",
                    f"«{declarada['documento']}» ({declarada['fecha']})",
                    quien))
        return tuple(riesgos)


@dataclass
class InformeCabezal:
    """
    Fase 9, lo que es del PROYECTO: la cadena sismica, K_AE, recubrimientos,
    cuantias y notas. --- T-7a --- La geometria ya NO esta aqui: es de cada
    punto (`InformePunto.cabezal`, INF-5.1.15), y el proyecto conserva solo
    la SUMA para el reporte (`por_punto`, los cabezales de los puntos que
    los tienen, en el orden del CSV).
    """

    cadena: Optional[Any] = None
    mononobe_okabe: Optional[Any] = None
    por_punto: List[Any] = field(default_factory=list)
    recubrimientos: List[Any] = field(default_factory=list)
    cuantias: Dict[str, float] = field(default_factory=dict)
    notas: Tuple[str, ...] = ()
    bloqueos: List[Bloqueo] = field(default_factory=list)


@dataclass(frozen=True)
class ResumenDeCorrida:
    """
    Las cifras del RESUMEN, calculadas UNA vez en `Informe.resumen` y
    leidas por las tres capas que las imprimen: el volcado de la CLI, la
    pestaña 4 de la GUI y el encabezado de la memoria HTML. Eran seis hasta
    T-2, que sumo `con_aviso`: las verificaciones que salieron como
    INDICADOR en la seccion aceptada. La imprimen la CLI y la memoria; la
    pestaña 4 la muestra fila a fila y todavia no la cuenta.

    Existe por EXT-G-02: la GUI decia «Etapas bloqueadas: 12» y la CLI, sobre
    el mismo `Informe`, 1, porque una contaba `len(bloqueos())` --- con lo
    diferido por alcance dentro --- y la otra lo restaba. Contar en cada capa
    reproduce la asimetria CLI/GUI (SIS-E-01); la cuenta va en el informe.
    """

    puntos: int
    dimensionados: int
    incumplidas: int
    bloqueadas: int          # reales: NO cuentan las diferidas por alcance
    diferidas: int
    cerrado: bool
    con_aviso: int = 0       # T-2: verificaciones con veredicto INDICADOR;
                             # T-1: y los pasos de la Fase 1-bis que lo llevan
    # --- aud2 B-01 --- las verificaciones no evaluadas por falta de un
    # dato (`Informe.condiciones_del_cierre`); no cambian `cerrado`.
    condiciones: int = 0
    # --- desempeño de la licuacion --- los riesgos aceptados por desempeño
    # (`Informe.riesgos_aceptados`): ni cumplen ni son condiciones, y no
    # cambian `cerrado`.
    riesgos_aceptados: int = 0


@dataclass
class Informe:
    """El expediente completo de una corrida."""

    csv: Path
    generado: str
    alcance: str = ALCANCE_EXPEDIENTE
    # Las dos entradas de la Fase 1-bis con que corrio (T-1), o None.
    hidrologia: Optional[EntradaHidrologica] = None
    puntos: List[InformePunto] = field(default_factory=list)
    cabezal: InformeCabezal = field(default_factory=InformeCabezal)
    # LA FOTO DEL ESTADO CON QUE CORRIO (EXT-4, EXT-A-01). La pone `correr`
    # al salir y de ella leen los cuatro exportadores; un `Informe` armado a
    # mano no la tiene y `ContextoCorrida.de` lo dice en vez de leer el
    # estado vivo del proceso.
    contexto: Optional[ContextoCorrida] = None
    # --- VE-5 met --- la suma de cada partida del EG-2013 en el expediente
    # (`M12.totales_por_partida` sobre los metrados de los puntos).
    totales_metrado: Tuple[Any, ...] = ()

    @property
    def dimensionados(self) -> int:
        return sum(1 for i in self.puntos if i.dimensionado)

    def bloqueos(self) -> Tuple[Tuple[Optional[str], Bloqueo], ...]:
        """Todos los bloqueos con el id del punto (None = de proyecto)."""
        filas: List[Tuple[Optional[str], Bloqueo]] = []
        for informe in self.puntos:
            filas.extend((informe.punto.id, b) for b in informe.bloqueos)
        filas.extend((None, b) for b in self.cabezal.bloqueos)
        return tuple(filas)

    def diferidos(self) -> Tuple[Tuple[Optional[str], Bloqueo], ...]:
        """Solo lo diferido por alcance, con el id del punto (None = proyecto)."""
        return tuple((id_punto, b) for id_punto, b in self.bloqueos()
                     if b.diferido_por_alcance)

    def bloqueos_reales(self) -> Tuple[Tuple[Optional[str], Bloqueo], ...]:
        """
        Los bloqueos que cuentan para el cierre: todos menos los diferidos
        por alcance. Es la UNICA definicion de «etapa bloqueada» del
        proyecto (EXT-G-02): `cerrado`, `resumen`, el volcado, la GUI y la
        memoria la leen de aqui.
        """
        return tuple((id_punto, b) for id_punto, b in self.bloqueos()
                     if not b.diferido_por_alcance)

    def resumen(self) -> ResumenDeCorrida:
        """Las cifras del resumen, una vez, para las tres capas."""
        return ResumenDeCorrida(
            puntos=len(self.puntos),
            dimensionados=self.dimensionados,
            incumplidas=sum(len(i.incumplidas()) for i in self.puntos),
            bloqueadas=len(self.bloqueos_reales()),
            diferidas=len(self.diferidos()),
            cerrado=self.cerrado,
            # T-1: y los pasos de la Fase 1-bis con veredicto INDICADOR,
            # que son lo mismo un escalon antes: un contraste que se disparo
            # sin detener el punto.
            con_aviso=sum(len(i.con_aviso()) + len(i.indicadores_de_hidrologia())
                          + len(i.indicadores_de_proteccion())
                          for i in self.puntos),
            condiciones=len(self.condiciones_del_cierre()),
            riesgos_aceptados=len(self.riesgos_aceptados()))

    def riesgos_aceptados(self) -> Tuple[RiesgoAceptado, ...]:
        """
        --- desempeño de la licuacion --- Todos los riesgos aceptados por
        desempeño de la corrida, en el orden del CSV.
        """
        return tuple(r for i in self.puntos
                     for r in i.riesgos_aceptados()
                     + i.riesgos_de_la_global())

    def riesgos_agrupados(self) -> Tuple[Tuple[str, str, str, int], ...]:
        """
        --- desempeño de la licuacion --- (rotulo, estudio, aceptado_por,
        cuantos) por clase, estudio y aceptacion, en el orden en que
        aparecen: la lista del titular.
        """
        cuenta: Dict[Tuple[str, str, str], int] = {}
        for r in self.riesgos_aceptados():
            llave = (ROTULOS_DE_RIESGO.get(r.clase, r.clase), r.estudio,
                     r.aceptado_por)
            cuenta[llave] = cuenta.get(llave, 0) + 1
        return tuple((rotulo, estudio, quien, n)
                     for (rotulo, estudio, quien), n in cuenta.items())

    def condiciones_del_cierre(self) -> Tuple[CondicionDelCierre, ...]:
        """
        --- aud2 B-01 --- Todas las condiciones del cierre de la corrida, en
        el orden del CSV (`InformePunto.condiciones_del_cierre`).
        """
        de_los_puntos = tuple(c for i in self.puntos
                              for c in i.condiciones_del_cierre())
        return (de_los_puntos + self._condiciones_del_proyecto()
                + self._condiciones_de_los_tableros())

    def _condiciones_del_proyecto(self) -> Tuple[CondicionDelCierre, ...]:
        """
        --- auditoria Fable 09/12 (B-1 y M-8) --- Las condiciones cuyo dato
        es UNO para todo el expediente: se cuentan una vez, con las obras que
        alcanzan. Contarlas por obra inflaria el titular con la misma falta.
        """
        condiciones: List[CondicionDelCierre] = []

        def obras(prueba) -> Tuple[str, ...]:
            return tuple(i.punto.id for i in self.puntos if prueba(i))

        def alcance(ids) -> str:
            n = len(ids)
            return f"{n} obra{'s' if n != 1 else ''}: {', '.join(ids)}"

        sin_aceptar = [i for i in self.puntos if i.licuefaccion_del_proyecto
                       and ML.es_desempeno(i.licuefaccion_declarada)
                       and ML.condicion_de_licuefaccion(
                           i.licuefaccion, i.licuefaccion_declarada)]
        if sin_aceptar:
            declarada = sin_aceptar[0].licuefaccion_declarada
            que = ML.condicion_de_licuefaccion(sin_aceptar[0].licuefaccion,
                                               declarada)
            condiciones.append(CondicionDelCierre(
                CONDICION_LICUEFACCION_SIN_ACEPTACION, None,
                f"licuefaccion (Fase 0-bis, 0B.1): {que}; las filas sismicas "
                "E1 a E3 de los muros valen para la configuracion no "
                f"licuada ({alcance([i.punto.id for i in sin_aceptar])})",
                ML.dato_de_la_condicion(declarada)))
        ids = obras(_desplazamiento_sismico_sin_aceptar)
        if ids:
            condiciones.append(CondicionDelCierre(
                CONDICION_DESPLAZAMIENTO_SIN_ACEPTACION, None,
                "estabilidad global sismica diseñada por desplazamiento "
                "(AASHTO LRFD 11.6.5.2.2): el FS no alcanza 1/phi, el "
                "desplazamiento de Newmark cabe en el admisible y nadie "
                f"distinto del autor lo acepta ({alcance(ids)})",
                f"'{CLAVE_ESTABILIDAD_GLOBAL_DECLARADA}..."
                f"{CAMPO_DESEMPENO_SISMICO}.{CAMPO_ACEPTADO_POR}' del asesor "
                "o de la entidad"))
        ids = obras(lambda i: i.durabilidad is not None
                    and not i.durabilidad.aplicada)
        if ids:
            condiciones.append(CondicionDelCierre(
                CONDICION_DURABILIDAD, None,
                "durabilidad de los materiales (Sec. 3.3) sin ningun ensayo "
                "declarado: la matriz no filtro los materiales ni la mezcla "
                f"({alcance(ids)})",
                f"'{CLAVES_DE_DURABILIDAD[0]}' y los demas ensayos de "
                "durabilidad del EMS"))
        ids = obras(_portico_sin_ascenso_estacional)
        if ids:
            from src.modulos.M8_estructural import CRITERIO_MARGEN_NF_V7
            condiciones.append(CondicionDelCierre(
                CONDICION_NF_ESTACIONAL, None,
                "agua exterior del portico del marco en la lectura del "
                "freatico, sin su ascenso estacional "
                f"({alcance(ids)})",
                f"'{CRITERIO_MARGEN_NF_V7}', de una lectura del freatico en "
                "temporada de lluvias"))
        return tuple(condiciones)

    def _condiciones_de_los_tableros(self) -> Tuple[CondicionDelCierre, ...]:
        """
        --- aud2 M-09 --- Las filas de los Tableros 1 a 3 de la hoja de ruta
        que, conciliadas con esta corrida, siguen abiertas con criticidad
        maxima. La conciliacion es de la Fase 11 (`M11.conciliar_tableros`)
        y se importa aqui, perezosa, por lo mismo que `sha1_de_bytes`: el
        servicio no carga M11 al arrancar. Sin contexto de corrida (un
        `Informe` armado a mano) no hay corrida que conciliar.
        """
        if self.contexto is None or not self.puntos:
            return ()
        from src.modulos.M11_reporte.tableros import (
            filas_abiertas_de_criticidad_maxima)
        return tuple(
            CondicionDelCierre(
                CONDICION_TABLERO, None,
                f"fila {f.item} del Tablero {f.tablero} de la hoja de ruta "
                f"({f.que}), abierta y de criticidad maxima"
                + (f": {f.como}" if f.como else ""),
                f"lo que pide la fila {f.item} del Tablero {f.tablero}"
                + (f": {f.fuente}" if f.fuente else ""))
            for f in filas_abiertas_de_criticidad_maxima(self))

    def condiciones_agrupadas(self) -> Tuple[Tuple[str, str, int], ...]:
        """
        --- aud2 B-01 --- (rotulo, dato, cuantas) por clase y dato, en el
        orden en que aparecen: la lista del titular.
        """
        cuenta: Dict[Tuple[str, str], int] = {}
        for c in self.condiciones_del_cierre():
            llave = (ROTULOS_DE_CONDICION.get(c.clase, c.clase), c.dato)
            cuenta[llave] = cuenta.get(llave, 0) + 1
        return tuple((rotulo, dato, n) for (rotulo, dato), n in cuenta.items())

    def titular_del_cierre(self) -> str:
        """
        --- aud2 B-01 --- El titular del cierre, UNA redaccion para la CLI,
        el JSON, la memoria y la GUI:

            no                                     (no cierra)
            si                                     (cierra sin condiciones)
            si, con N condiciones (lista)          (cierra con condiciones)
            si, con [N condiciones (lista) y] M riesgos aceptados por
                desempeño, evaluados fuera de la app (lista)

        La lista agrupa por clase y dato faltante: «58 E4/E5 sin evaluar
        (falta 'estabilidad_global_declarada' ...)». `cerrado` no cambia de
        semantica; lo que se añade es lo que el «si» no dice.
        """
        if not self.cerrado:
            return "no"
        grupos = self.condiciones_agrupadas()
        riesgos = self.riesgos_agrupados()
        partes: List[str] = []
        if grupos:
            n = sum(k for _, _, k in grupos)
            lista = "; ".join(f"{k} {rotulo} (falta {dato})"
                              for rotulo, dato, k in grupos)
            partes.append(f"{n} condicion{'es' if n != 1 else ''} ({lista})")
        # --- desempeño de la licuacion --- y los riesgos aceptados por
        # desempeño, en su clase: el «si» no los calla.
        if riesgos:
            m = sum(k for *_, k in riesgos)
            lista = "; ".join(f"{k} {rotulo}: {estudio}; aceptado por {quien}"
                              for rotulo, estudio, quien, k in riesgos)
            partes.append(
                f"{m} riesgo{'s' if m != 1 else ''} "
                f"aceptado{'s' if m != 1 else ''} por desempeño, "
                f"evaluado{'s' if m != 1 else ''} fuera de la app ({lista})")
        if not partes:
            return "si"
        return "si, con " + " y ".join(partes)

    @property
    def cerrado(self) -> bool:
        """
        True solo si no falta nada AL ALCANCE DECLARADO de la corrida: todos
        los puntos dimensionados, ninguna etapa bloqueada y ninguna
        verificacion incumplida.

        Lo diferido por alcance (`diferido_por_alcance=True`) no cuenta como
        bloqueo: no es un defecto del expediente sino una etapa que ESTA
        corrida declaro fuera de su alcance. Sigue impreso, con fundamento,
        en el informe -- cerrado a nivel de perfil no significa que el
        expediente este completo, y el bloque de alcance lo dice.
        """
        if not self.puntos:
            return False
        if self.bloqueos_reales():
            return False
        return all(i.dimensionado and not i.incumplidas() for i in self.puntos)


# ===========================================================================
# Ejecucion de una etapa
# ===========================================================================

def _bloqueo(fase: str, etapa: str, exc: ErrorProyecto) -> Bloqueo:
    """
    Traduce la excepcion del expediente a una fila del informe, conservando lo
    que cada tipo lleva: la clave del criterio, el campo que falta o el delta
    de rasante. Sin eso el informe diria solo "no se pudo".
    """
    datos: Dict[str, Any] = {}
    if isinstance(exc, CriterioPendienteError):
        # `ca.declaracion_de` y no `ca.criterio`: la misma excepcion la
        # levanta `datos_sitio.valor` para un [S] de corredor sin leer, y
        # resolverla solo contra CRITERIOS salia por KeyError -- un fallo de
        # programa dentro de la funcion que existe para evitarlo (SIS-A-05).
        declarado = ca.declaracion_de(exc.clave)
        datos = {"criterio": exc.clave, "etiqueta": declarado.etiqueta,
                 "concepto": declarado.concepto, "fuente": declarado.fuente}
    elif isinstance(exc, (DatoFaltanteError, DatoInvalidoError)):
        datos = {"campo": exc.campo}
    elif isinstance(exc, DisenoNoFactibleError):
        datos = {"delta_rasante_m": exc.delta_rasante_m}
    return Bloqueo(fase=fase, etapa=etapa, tipo=TipoDeBloqueo.de_excepcion(exc),
                   mensaje=str(exc), **datos)


def _etapa(bloqueos: List[Bloqueo], fase: str, etapa: str, fn) -> Optional[Any]:
    """
    Corre una etapa. Si el expediente la impide, registra el bloqueo y
    devuelve None para que el pipeline siga con lo que no depende de ella.

    Solo `ErrorProyecto`: un fallo de programa se propaga (ver el docstring
    del modulo).
    """
    try:
        return fn()
    except ErrorProyecto as exc:
        bloqueos.append(_bloqueo(fase, etapa, exc))
        return None


def _falta_dato(bloqueos: List[Bloqueo], fase: str, etapa: str,
                campo: str, detalle: str) -> None:
    """Registra la ausencia de un dato externo que nadie puede deducir."""
    bloqueos.append(_bloqueo(fase, etapa,
                             DatoFaltanteError(campo, detalle=detalle)))


# ===========================================================================
# Pipeline de un punto
# ===========================================================================

def _resolver_longitud(informe: InformePunto,
                       externos: DatosExternos) -> Optional[DatoDeclarado]:
    """
    L del conducto: la declarada, o la de M7 (7.B), que exige 'talud_terraplen'.

    Se resuelve ANTES de la Fase 4 porque MD la necesita para el control de
    salida, y es la MISMA que se le pasa despues a 7.B: dos longitudes
    distintas en el mismo punto darian dos cotas de salida distintas.
    """
    punto = informe.punto_de_calculo
    # --- T-6 --- LA PENDIENTE SE RESUELVE AQUI, una vez, con su origen
    # (`M7.pendiente_adoptada`): la necesita la longitud por extremo -- la
    # salida queda S*L mas baja -- y es la misma que despues usan el TW, MD y
    # 7.B. Si no se puede resolver (ni `S_conducto` ni `S_cauce`), aqui NO se
    # bloquea: se deja en None y se detiene quien de verdad la necesite, con
    # el nombre del dato -- el metodo por extremo en esta misma etapa, o el
    # TW y MD donde ya se detenian.
    #
    # CUALQUIER OTRO ErrorProyecto SI BLOQUEA, AQUI (cierre de T-6): la banda
    # vacia o un extremo sin valor (`M5.limites_de_pendiente`), o una
    # pendiente que no es un numero finito. Esta llamada esta FUERA de
    # `_etapa`, y sin este `except` la excepcion salia de `correr_punto` y
    # tumbaba la corrida entera, donde antes de T-6 la misma banda vacia la
    # levantaba V10 dentro del bucle de MD y quedaba como bloqueo del punto.
    informe.transversales = (externos.valor(punto.id, "bombeo"),
                             externos.valor(punto.id, "peralte"))
    try:
        informe.pendiente = pendiente_adoptada(
            punto, externos.valor(punto.id, "S_conducto"))
    except DatoFaltanteError:
        informe.pendiente = None
    except ErrorProyecto as exc:
        informe.pendiente = None
        informe.bloqueos.append(_bloqueo(FASE_GEOMETRIA, ETAPA_PENDIENTE, exc))
        return None
    # --- cobertura a lo largo del conducto --- el perfil de la via se
    # refiere a la clave con ESTA pendiente, la del conducto, que es la misma
    # que despues usan MD y 7.B (`_S_del_diseno` devuelve este valor o el del
    # cauce, que tambien es este). Sin pendiente el perfil queda sin usar y
    # la cobertura se mide en el cruce (`M5.perfil_de_cobertura`).
    perfil = punto.opciones.perfil_via
    if perfil is not None and informe.pendiente is not None:
        punto = replace(punto, opciones=replace(
            punto.opciones,
            perfil_via=perfil.con_pendiente(informe.pendiente.valor)))
        informe.punto_completado = punto
    declarada = externos.dato(punto.id, "longitud_m")
    if declarada is None:
        bombeo, peralte = informe.transversales
        calculada = _etapa(
            informe.bloqueos, FASE_GEOMETRIA, "longitud del conducto (7.B)",
            lambda: longitud_del_conducto(
                punto, pendiente=informe.pendiente,
                bombeo=bombeo, peralte=peralte))
        if calculada is None:
            return None
        informe.longitud_calculada = calculada
        longitud = DatoDeclarado(
            "longitud_m", calculada.longitud,
            f"M7.longitud_conducto (Sec. 7.B, metodo {calculada.metodo.value})")
    else:
        longitud = declarada
    # La cota de entrada se guarda aqui SOLO para el aviso de fondo adoptado
    # (`avisos_de_geometria`), y solo cuando hay longitud: es entonces cuando
    # el punto sigue al TW por cota y a MD, que la usan (V4, 7.A). Si no se
    # puede resolver, aqui NO se bloquea: la vuelven a pedir V4 y 7.A dentro
    # de MD, y ahi se detienen con el nombre del dato o del criterio.
    try:
        informe.cota_entrada = cota_de_entrada(punto)
    except ErrorProyecto:
        informe.cota_entrada = None
    return longitud


def _S_del_diseno(informe: InformePunto,
                  externos: DatosExternos) -> Optional[float]:
    """
    La pendiente que se entrega al TW y a MD (T-6): la declarada, el limite
    adoptado cuando gobierna, o None -- «la del cauce», que es lo que esas
    dos piezas resuelven por su cuenta con `punto.exigir("S_cauce")` y lo que
    recibian antes de T-6 cuando nadie declaraba `S_conducto`.
    """
    pendiente = informe.pendiente
    if pendiente is not None and pendiente.origen is not OrigenPendiente.CAUCE:
        return pendiente.valor
    return externos.valor(informe.punto_de_calculo.id, "S_conducto")


def _resolver_tw(informe: InformePunto, externos: DatosExternos,
                 longitud: DatoDeclarado) -> Optional[DatoDeclarado]:
    """
    TW por el procedimiento de Sec. 1.3 (`M3.tw_seccion_1_3`), con el criterio
    'TW_receptor' como ultima puerta.

    LA CLI NO DECIDE NADA AQUI, y ese es el punto. Las cuatro vias de Sec. 1.3
    -- declarado, `cota_TW`, Manning en el receptor, escenarios acotados --
    las recorre M3, que es quien emite el `PasoDeMemoria` con la via por la
    que salio el numero. Esta funcion aporta lo unico que M3 no puede saber:
    la cota de fondo de la SALIDA, que sale de 7.B y necesita la longitud y la
    pendiente del diseño.

    LA PENDIENTE QUE SE USA ES LA MISMA DEL DISEÑO, no otra: `S_conducto` si
    el punto lo declara y la del cauce si no, que es lo que `disenar_punto`
    hara despues con el TW que esta funcion devuelve. Dos pendientes distintas
    darian dos cotas de salida distintas para el mismo punto, que es el
    defecto que MAT-D9 cerro en 7.B.

    'TW_receptor' ES LA ULTIMA PUERTA, Y SOLO ESO: se lee cuando NINGUNA via de
    la Sec. 1.3 es recorrible (`tw_sin_via_de_sec_1_3`: sin TW declarado, sin
    `cota_TW`, sin `Q_receptor_m3s`, sin seccion medida y con el criterio
    'seccion_receptor' vacio), y entonces entra como un TW declarado. Con la
    seccion de archivo de 'seccion_receptor' la via 4 siempre se recorre y el
    criterio no se lee aunque tenga valor. (Corregido en las correcciones de
    T-11, H11 de su auditoria: este docstring decia que el criterio, con
    valor, MANDABA sobre las vias 3 y 4, y el codigo no lo hace.) Lo que si
    manda sobre el es un dato del expediente: una `cota_TW` en el CSV es una
    medicion o un calculo con procedencia, y no se pisa con una adopcion.
    """
    punto = informe.punto_de_calculo
    declarado = externos.dato(punto.id, "TW_m")
    resuelto = _etapa(informe.bloqueos, FASE_DISENO,
                      "tirante en el receptor (TW, Sec. 1.3)",
                      lambda: _tw_de_la_seccion_1_3(informe, externos,
                                                    longitud.valor))
    if resuelto is None:
        return None
    informe.tw_sec13 = resuelto
    origen = (declarado.origen if declarado is not None
              else f"Sec. 1.3 -- {resuelto.via.value}")
    return DatoDeclarado("TW_m", resuelto.valor, origen)


def _tw_de_la_seccion_1_3(informe: InformePunto, externos: DatosExternos,
                          longitud: float,
                          S: Optional[float] = None) -> TWDeterminado:
    """
    El TW de la Sec. 1.3 con la cota de fondo de la salida de `longitud`
    (cota de entrada - S·longitud). Es el cuerpo de `_resolver_tw`, aparte
    desde VE-6 para que la pasada de refinamiento de la Fase 9
    (`_fase_9_refinamiento`) lo pida con la longitud entre cabezales por la
    MISMA via -- declarado, `cota_TW`, Manning en el receptor, escenarios
    acotados o el criterio 'TW_receptor' -- y no por una resta propia.
    `S` es la del diseño; sin ella, la de `_S_del_diseno`.
    """
    punto = informe.punto_de_calculo
    declarado = externos.dato(punto.id, "TW_m")
    if S is None:
        S = _S_del_diseno(informe, externos)  # T-6: la pendiente ADOPTADA
    # --- T-2 --- (INF-3.2.8) La seccion MEDIDA del receptor, si el
    # expediente la trae: gana sobre el criterio 'seccion_receptor' en las
    # vias 3 y 4, y M3 dice en el paso con cual corrio.
    medida = externos.valor(punto.id, CLAVE_SECCION_RECEPTOR_MEDIDA)
    seccion_medida = (None if medida is None else SeccionReceptor(**medida))

    def resolver():
        declarado_a_mano = (declarado.valor if declarado is not None else None)
        if tw_sin_via_de_sec_1_3(declarado_a_mano, punto.cota_TW,
                                 punto.Q_receptor_m3s,
                                 hay_seccion_medida=seccion_medida is not None):
            # Ninguna de las cuatro vias de Sec. 1.3 es recorrible: se cae al
            # criterio, que es la ultima puerta y la que detiene con su ficha
            # entera. Se consulta con `valor`, no con `valor_si_declarado`,
            # justamente para que detenga.
            declarado_a_mano = ca.valor(CRITERIO_TW)
        # LA COTA DE FONDO DE LA SALIDA SOLO SE CALCULA SI HACE FALTA. Con el
        # TW declarado a mano no hay ninguna cota que restar, y exigir la
        # pendiente del cauce para un dato que ya esta seria pedir un dato
        # para no usarlo: un punto de Familia C, cuya `S_cauce` va vacia
        # porque su pendiente es la del canal (Sec. 2.3), quedaria bloqueado
        # en el TW en vez de llegar al bloqueo que de verdad tiene.
        fondo_salida = None
        if declarado_a_mano is None:
            pendiente = S if S is not None else punto.exigir("S_cauce")
            fondo_salida = cota_salida(punto=punto, longitud=longitud,
                                       S=pendiente)
        return M3.tw_seccion_1_3(punto=punto, cota_fondo_salida=fondo_salida,
                                 tw_declarado=declarado_a_mano,
                                 seccion_medida=seccion_medida)

    return resolver()


def _piso_del_derecho_de_via() -> Tuple[Optional[float], str]:
    """
    --- T-7b --- El ancho minimo del derecho de via de la Tabla 304.09 del
    DG-2018 para la clase de via declarada ([S] 'clase_de_via'), o None con
    el motivo. Es un CONTRASTE del ancho declarado: no lo sustituye.
    """
    clase = ds.dato_efectivo("clase_de_via").valor
    if clase is None:
        return None, ("la clase de la via ([S] 'clase_de_via') esta sin "
                      "declarar y no se elige fila de la Tabla 304.09")
    if clase not in ANCHO_MIN_DERECHO_VIA_M:
        return None, (f"la clase de via declarada ('{clase}') no es una de "
                      "las filas de la Tabla 304.09: "
                      + ", ".join(ANCHO_MIN_DERECHO_VIA_M))
    ds.valor("clase_de_via")                 # se uso: queda registrado
    return (ANCHO_MIN_DERECHO_VIA_M[clase],
            f"Tabla 304.09 del DG-2018, fila '{clase}', ancho minimo")


def _caudal_del_evento_extremo(informe: InformePunto,
                               hidrologia: Optional[EntradaHidrologica],
                               ) -> Optional[DatoDeclarado]:
    """
    --- VE-5 (ficha T1-03) --- El caudal del evento extremo de V8 pedido a la
    Fase 1-bis, cuando NO se declaro `Q_evento_extremo_m3s` (el declarado
    gana y no se recalcula): la MISMA puerta que el caudal de diseño del
    punto (`MH.caudal_de_diseno`, o la de la cuneta en la Familia B), con la
    cuenca y la serie de la corrida y el periodo de retorno del criterio
    'TR_evento_extremo'.

    None, sin calcular nada, si `caudal_extremo_calculable` dice que no: la
    familia no tiene caudal hidrologico, la corrida no trae la cuenca de la
    obra con la serie de su estacion, o el TR no esta declarado. El TR se lee
    SIN registrar el uso (`ca.criterio_efectivo`): quien lo registra es V8
    cuando corre, y a perfil V8 se difiere. Si el calculo se detiene, None y
    un aviso de expediente con el motivo: V8 pedira entonces el caudal
    declarado, con su nombre.
    """
    punto = informe.punto_de_calculo
    if not caudal_extremo_calculable(hidrologia, punto.id, punto.familia):
        return None
    cuenca = hidrologia.cuenca_de(punto.id)
    TR = ca.criterio_efectivo(M5.CRITERIO_EVENTO_EXTREMO).valor
    calcular = (MH.caudal_de_aporte_cuneta if punto.familia is Familia.B
                else MH.caudal_de_diseno)
    try:
        if punto.area_ha is not None:
            MH.exigir_areas_coherentes(area_ha=punto.area_ha,
                                       area_km2=cuenca.area_km2,
                                       id_punto=punto.id,
                                       origen_cuenca=cuenca.origen)
        caudal = calcular(cuenca, hidrologia.estaciones[cuenca.estacion], TR)
    except ErrorProyecto as exc:
        informe.avisos_de_expediente.append(
            f"V8 de {punto.id}: la Fase 1-bis no pudo calcular el caudal del "
            f"evento extremo (TR = {TR:g} años) con la cuenca y la estacion "
            f"de la corrida: {exc}")
        return None
    return DatoDeclarado(
        nombre=CLAVE_Q_EVENTO_EXTREMO, valor=caudal.Q_m3s,
        origen=(f"calculado por la Fase 1-bis con TR = {TR:g} años "
                f"('{M5.CRITERIO_EVENTO_EXTREMO}'): {caudal.de_donde}; tc = "
                f"{caudal.tc_min:.2f} min, I = {caudal.I_mm_h:.2f} mm/h, "
                f"C = {caudal.C:.3f}, P24(TR) = {caudal.P24_TR_mm:.1f} mm"))


def _datos_de_expediente(informe: InformePunto, externos: DatosExternos,
                         S: Optional[float],
                         hidrologia: Optional[EntradaHidrologica] = None,
                         ) -> DatosDeExpediente:
    """
    --- T-7b --- Lo que V5 y V8 necesitan del punto ademas del resultado
    hidraulico, armado UNA vez antes del bucle de MD (PUNTO 0):

      * V5: el ancho declarado del derecho de via (`ancho_derecho_via_m`,
        None si no se declaro) y la distancia del eje de la via a la boca de
        entrada sobre el eje del conducto -- la semilongitud de entrada de
        7.B, o la mitad de la longitud cuando esta se DECLARO, y entonces se
        avisa --; y el piso de la Tabla 304.09 como contraste;
      * V8: el caudal y el tirante del receptor del evento extremo (None si
        no se declararon), la cota a la que la plataforma desborda (el borde
        del lado de la entrada de 7.B, o la rasante) y la funcion que corre
        ese caudal por la seccion que MD este probando, con la MISMA
        pendiente y longitud del diseño (M3 y M4, que M5 no importa).

    No decide nada: si falta el dato, quien se detiene -- con su nombre -- es
    la verificacion, y solo cuando su criterio esta declarado.
    """
    punto = informe.punto_de_calculo
    calculada = informe.longitud_calculada
    L = informe.longitud.valor
    if calculada is not None and calculada.semilongitud_entrada is not None:
        semilongitud = calculada.semilongitud_entrada
        origen_semi = ("semilongitud de entrada de 7.B: del eje de la via a "
                       "la boca, sobre el eje del conducto")
        aviso_semi = ""
    else:
        semilongitud = L / 2
        origen_semi = ("mitad de la longitud DECLARADA del conducto "
                       "(`longitud_m`): 7.B no calculo la semilongitud de "
                       "entrada")
        aviso_semi = (f"V5 de {punto.id}: la longitud del conducto se "
                      "declaro y 7.B no situa la boca de entrada; la "
                      "distancia del eje de la via a la boca se toma como "
                      "la mitad de la longitud")
    ancho = externos.dato(punto.id, CLAVE_ANCHO_DERECHO_VIA)
    piso, origen_piso = (None, "")
    if ancho is not None and punto.familia in familias_que_usan(
            CLAVE_ANCHO_DERECHO_VIA):
        piso, origen_piso = _piso_del_derecho_de_via()
        if aviso_semi:
            informe.avisos_de_expediente.append(aviso_semi)
        if piso is not None and ancho.valor < piso - TOL_UMBRAL_NORMATIVO:
            informe.avisos_de_expediente.append(
                f"Derecho de via de {punto.id}: el ancho declarado "
                f"({ancho.valor:.2f} m, {ancho.origen}) queda por debajo "
                f"del minimo de la {origen_piso} ({piso:.2f} m; DG-2018 "
                "num. 304.07.02). El dato no se sustituye: se avisa")
        # El caso del 304.07.02: el limite de la faja, a 5.00 m del borde mas
        # alejado de la obra de drenaje (lectura registrada en la cita).
        borde_obra = semilongitud * math.cos(math.radians(punto.esviaje_grados))
        holgura = ancho.valor / 2 - borde_obra
        if holgura < INCREMENTO_DERECHO_VIA_OBRAS_DRENAJE_M - TOL_UMBRAL_NORMATIVO:
            informe.avisos_de_expediente.append(
                f"Derecho de via de {punto.id}: con la faja simetrica, su "
                f"limite queda a {holgura:.2f} m de la boca de entrada "
                f"(mitad del ancho {ancho.valor / 2:.2f} m - {borde_obra:.2f} "
                "m del eje a la boca), menos que los "
                f"{INCREMENTO_DERECHO_VIA_OBRAS_DRENAJE_M:.2f} m que el "
                "DG-2018 num. 304.07.02 pide del borde mas alejado de las "
                "obras de drenaje (lectura del proyecto, registrada en la "
                "cita)")
    cota_af = externos.dato(punto.id, CLAVE_COTA_AFECTACION)
    cauce = externos.dato(punto.id, CLAVE_SECCION_CAUCE_APROXIMACION)
    derecho = DerechoDeViaDelPunto(
        ancho_m=None if ancho is None else ancho.valor,
        origen_ancho=("" if ancho is None else
                      f"`{CLAVE_ANCHO_DERECHO_VIA}`, dato externo: "
                      f"{ancho.origen}"),
        semilongitud_entrada_m=semilongitud,
        origen_semilongitud=origen_semi,
        piso_dg2018_m=piso, origen_piso=origen_piso,
        cota_afectacion_msnm=None if cota_af is None else cota_af.valor,
        origen_cota_afectacion=(
            "" if cota_af is None else
            f"`{CLAVE_COTA_AFECTACION}`, dato externo: {cota_af.origen}"),
        # --- VE-4c --- la seccion del cauce de aproximacion y el remanso de
        # M3 sobre ella (metodo «perfil_de_remanso_paso_a_paso» de V5).
        seccion_cauce=(None if cauce is None
                       else SeccionReceptor(**cauce.valor)),
        origen_seccion_cauce=(
            "" if cauce is None else
            f"seccion del cauce de aproximacion "
            f"(`{CLAVE_SECCION_CAUCE_APROXIMACION}`, dato externo: "
            f"{cauce.origen})"),
        remanso_aguas_arriba=M3.remanso_aguas_arriba)

    Q_ext = externos.dato(punto.id, CLAVE_Q_EVENTO_EXTREMO)
    # --- VE-5 (ficha T1-03) --- Sin el declarado, el de la Fase 1-bis.
    Q_calculado = (_caudal_del_evento_extremo(informe, hidrologia)
                   if Q_ext is None else None)
    if Q_calculado is not None:
        Q_ext = Q_calculado
    TW_ext = externos.dato(punto.id, CLAVE_TW_EVENTO_EXTREMO)
    if calculada is not None and calculada.cota_borde_entrada is not None:
        cota_desborde = calculada.cota_borde_entrada
        origen_cota = ("borde de la plataforma del lado de la entrada, de "
                       "7.B")
    else:
        cota_desborde = punto.cota_rasante
        origen_cota = ("rasante en el eje (columna cota_rasante): 7.B no "
                       "calculo el borde de la plataforma")

    def resolver(*, seccion, material, Q=None):
        # (Correcciones de T-7b, H3.) En lamina libre, la hidraulica entera
        # de M4; si M3 no le encuentra tirante normal --el caudal del evento
        # no cabe en lamina libre--, el barril A PRESION con las mismas
        # piezas de M4 que no necesitan ese tirante. Antes devolvia None y
        # V8 quedaba «no evaluable» desde 1.29·Q en A-01.
        # --- VE-4d --- `Q` es el caudal por el CONDUCTO cuando el reparto
        # del desborde lo tantea; sin el, el del evento.
        caudal = Q_ext.valor if Q is None else Q
        pendiente = S if S is not None else punto.exigir("S_cauce")
        Q_celda, _ = M4.caudal_por_celda(caudal, material)
        normal = M3.resolver_manning(seccion=seccion, Q=Q_celda, S=pendiente,
                                     material=material)
        if normal is not None:
            r = M4.resolver_control(seccion=seccion, Q=caudal,
                                    S=pendiente, L=L, TW=TW_ext.valor,
                                    material=material, normal=normal)
            if r is not None:
                return HidraulicaDelEventoExtremo(
                    HW=r.HW, control_gobernante=r.control_gobernante,
                    regimen=REGIMEN_EVENTO_LAMINA_LIBRE,
                    HW_entrada=r.HW_entrada, HW_salida=r.HW_salida,
                    nota="lamina libre: hidraulica completa de M4")
        return M4.hidraulica_a_presion(seccion=seccion, Q=caudal,
                                       S=pendiente, L=L, TW=TW_ext.valor,
                                       material=material)

    longitud_cresta = externos.dato(punto.id, CLAVE_LONGITUD_CRESTA_DESBORDE)

    def repartir(*, seccion, material, superficie, coeficientes, Q_minimo,
                 HW_minimo):
        # --- VE-4d --- (ficha T7B-02) el reparto del caudal del evento
        # entre el conducto y la plataforma (HDS-5 num. 3.1.5): la carga del
        # conducto es la de `resolver` con el caudal que el tanteo prueba, la
        # cresta es la cota de desborde de V8 con la longitud declarada y el
        # ancho de la plataforma del CSV, y el agua de aguas abajo es la del
        # receptor en el evento sobre la solera de salida.
        pendiente = S if S is not None else punto.exigir("S_cauce")
        cota_entrada = M5.cota_de_entrada(punto).valor
        return M4.repartir_caudal_con_desborde(
            Q_total=Q_ext.valor,
            hidraulica_de=lambda Q_c: resolver(seccion=seccion,
                                               material=material, Q=Q_c),
            cota_entrada=cota_entrada, cota_cresta=cota_desborde,
            longitud_cresta=longitud_cresta.valor,
            ancho_cresta=punto.ancho_plataforma,
            cota_agua_abajo=(cota_entrada - pendiente * L + TW_ext.valor),
            superficie=superficie, coeficientes=coeficientes,
            Q_minimo=Q_minimo, HW_minimo=HW_minimo)

    con_evento = Q_ext is not None and TW_ext is not None
    evento = EventoExtremoDelPunto(
        Q_m3s=None if Q_ext is None else Q_ext.valor,
        TW_m=None if TW_ext is None else TW_ext.valor,
        origen=("" if Q_ext is None else
                f"`{CLAVE_Q_EVENTO_EXTREMO}`, {Q_ext.origen}"
                if Q_calculado is not None else
                f"`{CLAVE_Q_EVENTO_EXTREMO}`, dato externo: {Q_ext.origen}"),
        cota_desborde=cota_desborde, origen_cota_desborde=origen_cota,
        resolver=resolver if con_evento else None,
        longitud_cresta_m=(None if longitud_cresta is None
                           else longitud_cresta.valor),
        origen_longitud_cresta=(
            "" if longitud_cresta is None else
            f"`{CLAVE_LONGITUD_CRESTA_DESBORDE}`, dato externo: "
            f"{longitud_cresta.origen}"),
        repartir=(repartir if con_evento and longitud_cresta is not None
                  else None))
    # --- VE-3.6 --- VC3 (Familia C): el desnivel del perfil del canal.
    desnivel = (externos.valor(punto.id, CLAVE_DESNIVEL_PERFIL_CANAL)
                if punto.familia is Familia.C else None)
    # --- VE-5 (item 18) --- V6: el arrastre de solidos del cauce del punto.
    arrastre = externos.dato(punto.id, CLAVE_ARRASTRE_DE_SOLIDOS)
    # --- generalizar-opciones-obra --- VC3 (Familia C): la seccion medida
    # del canal, con la que M5 calcula la carga de velocidad del canal.
    seccion_canal = None
    if punto.familia is Familia.C:
        medida = externos.valor(punto.id, CLAVE_SECCION_RECEPTOR_MEDIDA)
        seccion_canal = None if medida is None else SeccionReceptor(**medida)
    return DatosDeExpediente(derecho_de_via=derecho, evento_extremo=evento,
                             desnivel_perfil_canal_m=desnivel,
                             arrastre_de_solidos=(None if arrastre is None
                                                  else arrastre.valor),
                             origen_arrastre=("" if arrastre is None
                                              else arrastre.origen),
                             seccion_canal=seccion_canal,
                             # --- aud2 m-03 --- el nivel aguas abajo de VC3.
                             cota_TW_msnm=(
                                 None if informe.tw_sec13 is None
                                 or punto.familia is not Familia.C
                                 else informe.tw_sec13.cota_TW_msnm))


def _diferir_verificacion(informe: InformePunto, codigo: str,
                          exc: ErrorProyecto, ya_registrados: set) -> None:
    """
    Anota una verificacion diferida al expediente por alcance, UNA vez por
    causa: MD llama al verificador en cada escalon (material x D) y la misma
    V5 fallaria identica en todos; repetir la fila no anade informacion.
    """
    etapa = (f"verificacion {codigo} diferida al expediente "
             f"(alcance {ALCANCE_PERFIL})")
    bloqueo = replace(_bloqueo(FASE_DISENO, etapa, exc),
                      diferido_por_alcance=True)
    clave = (codigo, bloqueo.tipo, bloqueo.criterio, bloqueo.campo)
    if clave in ya_registrados:
        return
    ya_registrados.add(clave)
    informe.bloqueos.append(bloqueo)


def _verificador_perfil(informe: InformePunto,
                        expediente: Optional[DatosDeExpediente] = None):
    """
    --- T-7b --- `expediente` son los datos que V5 y V8 necesitan del punto
    (`_datos_de_expediente`): con el metodo y los datos declarados, V5 y V8
    devuelven una `Verificacion` tambien a nivel de perfil y entran a la
    tabla en su posicion; sin ellos se difieren como siempre.


    La Fase 5 al alcance de perfil: las ONCE verificaciones de M5, en el
    orden de la tabla, con V5 y V8 DIFERIDAS al expediente.

    - Obligatorias (deciden si el diametro se acepta): V1, V2, V2b, V3, V4,
      V4b, V6, V7 y V9. Corren exactamente como en M5.verificar y sus
      excepciones suben igual: un criterio vacio en una obligatoria sigue
      bloqueando el material (y, por la regla de MD, el punto).
    - Y VC1 en la Familia C, que tambien es OBLIGATORIA: ocupa el hueco de V5
      y no se difiere. Ver el comentario del hueco, abajo.
    - Diferidas: V5 (remanso / derecho de via) y V8 (evento extremo). Se
      INTENTAN igual en cada escalon -- si algun dia su logica existe y
      devuelven una Verificacion, entra a la tabla en su posicion y vuelve a
      decidir --; mientras lancen ErrorProyecto, el fallo se registra como
      bloqueo diferido con su clave/concepto/fuente y el punto sigue
      dimensionandose. Sus motivos son datos del EXPEDIENTE (perfil de
      remanso, derecho de via, TR de evento extremo), que es exactamente lo
      que el alcance de perfil difiere.

    Vive aqui y no en M5 a proposito: M5 declara QUE exige la Fase 5 completa
    y no sabe de alcances; la decision de diferir es de la corrida, y entra
    por el parametro `verificar` que MD ya expone.

    LA MINA DE V8 SE DESACTIVO EN S20, y hay que decir como. `v8_evento_extremo`
    terminaba en `raise AssertionError` en cuanto 'TR_evento_extremo' tuviera
    valor: aqui solo se captura `ErrorProyecto`, de modo que declarar ese
    criterio tumbaba la corrida ENTERA -- todos sus puntos -- con una traza de
    fallo de programa. La mina cumplia su proposito (avisar de que la logica
    de V8 no esta escrita) por el medio equivocado: un `AssertionError` no
    desciende de `ErrorProyecto` y la GUI no lo puede distinguir de un bug.
    Hoy V8 lanza `DatoFaltanteError` sobre el dato que de verdad falta -- el Q
    del evento extremo --, que es la MISMA solucion que ya se le habia dado a
    V5 y que CLAUDE.md contempla expresamente para el dato que un tablero
    externo tendria que aportar. El aviso sigue siendo ruidoso y ahora es del
    expediente, no del programa. (La mina hermana,
    `M8.seleccionar_clase_calibre` con 'clases_producto_por_relleno', la
    retiro T-5 escribiendo su cuerpo; y la de `M2.espesor_pared` se cerro en
    la misma sesion que la de V8 y por la misma razon.)

    --- T-5 --- Y detras de V9, las verificaciones F8.* de la Fase 8 del
    conducto (`M5.fase_8_estructural`), OBLIGATORIAS salvo el «metodo no
    evaluable» de la carga viva con relleno somero, que se difiere.
    """
    ya_registrados: set = set()

    def verificar(*, punto: PuntoCritico, material, seccion, resultado):
        # La altura para las tres que solo necesitan la altura. V7 pide la
        # SECCION entera, porque la subpresion actua sobre la superficie
        # exterior y ahi un prisma y un cilindro dejan de parecerse.
        D = seccion.altura
        # LO QUE YA SE VERIFICO NO SE TIRA, y hasta C5 aqui SI se tiraba.
        # `M5.verificar` lo resolvio en su dia --su docstring lo cuenta-- y
        # este verificador, que es el del alcance de perfil, se quedo con la
        # lista literal: cualquier `ErrorProyecto` de una obligatoria subia
        # sin `verificaciones_completadas` y el desarrollo de V1 a V4b, que si
        # se habia calculado entero, no llegaba nunca a la memoria. Dejo de
        # ser teorico en C5: un marco se detiene en V7 --su espesor de pared
        # no existe todavia-- y con la lista literal la advertencia de alcance
        # de §15.6.3, que viaja en los pasos de V1 y de V4, se perdia con
        # ellos. Es la trampa de NOR-MEM-01 otra vez: cierto sobre el codigo y
        # falso sobre el producto.
        filas: List[Verificacion] = []
        # V1 Y V2 SIGUEN SIENDO OBLIGATORIAS, con una salvedad que no es de
        # alcance sino de METODO (EXT-3, v8 §4.1): cuando el barril va
        # parcialmente lleno bajo control de SALIDA, M5 no puede evaluarlas
        # sin el perfil de la lamina de agua y lo dice con
        # `MetodoNoEvaluableError`. A nivel de perfil ese fallo se registra
        # como diferido --con la misma deduplicacion que V5 y V8-- y el
        # punto sigue dimensionandose; a nivel de expediente sube y bloquea
        # (`M5.verificar`). Cualquier OTRO ErrorProyecto de V1/V2 sube igual
        # que antes: no es el metodo, es el expediente.
        for codigo, pieza in (
            ("V1", lambda: M5.v1_borde_libre(D=D, material=material,
                                             punto=punto, resultado=resultado)),
            ("V2", lambda: M5.v2_velocidad_minima(resultado=resultado)),
        ):
            try:
                filas.append(pieza())
            except MetodoNoEvaluableError as exc:
                # Misma consulta que el hueco de V5 y que V8: este verificador
                # solo corre a nivel de perfil, asi que la condicion es hoy
                # siempre cierta, y esta escrita igual para que quitar el
                # perfil de la tupla vuelva a subir el fallo como en el
                # expediente, en vez de dejar el dato describiendo un
                # diferimiento que el codigo ya no hace.
                if ALCANCE_PERFIL in ALCANCES_QUE_DIFIEREN_METODO_NO_EVALUABLE:
                    _diferir_verificacion(informe, codigo, exc, ya_registrados)
                else:
                    exc.verificaciones_completadas = tuple(filas)
                    raise
            except ErrorProyecto as exc:
                exc.verificaciones_completadas = tuple(filas)
                raise
        obligatorias_previas = (
            # V2b entra como OBLIGATORIA, y no diferida: su indicador se
            # calcula con dos numeros que la corrida de perfil ya tiene (la
            # pendiente del diseño y la del cauce) y su criterio no depende
            # de ningun dato de expediente. Lo que difiere el alcance de
            # perfil son las verificaciones que necesitan el expediente, no
            # las que solo necesitan una declaracion del proyectista.
            lambda: M5.v2b_sedimentacion(punto=punto, resultado=resultado,
                                         material=material,
                                         expediente=expediente),
            lambda: M5.v3_velocidad_maxima(material=material,
                                           resultado=resultado),
            lambda: M5.v4_carga_entrada(punto=punto, resultado=resultado,
                                        material=material, seccion=seccion),
            # V4b se cableo en S14 y entra aqui como OBLIGATORIA, igual que
            # en `M5.verificar`: su umbral es un criterio con valor y no
            # depende de ningun dato de expediente que el alcance de perfil
            # difiera. Si alguien le quitara el valor a 'HW_D_max', la
            # `CriterioPendienteError` subiria y bloquearia el material, que
            # es lo que corresponde a un umbral sin declarar.
            lambda: M5.v4b_relacion_hw_d(D=D, resultado=resultado,
                                         punto=punto),
        ) + ((
            # --- caja de entrada (paso 4) --- CAJA.INGRESO, OBLIGATORIA y
            # en el mismo sitio que en `M5.verificar`: detras de V4b. Solo
            # necesita la caja declarada y el HW del candidato.
            lambda: M5.verificar_ingreso_a_la_caja(punto=punto,
                                                   resultado=resultado),
        ) if punto.opciones.caja_entrada is not None else ()) + (
            # --- T-2 --- V10 (pendiente del conducto dentro de la banda
            # adoptada) entra como OBLIGATORIA y EN EL MISMO SITIO que en
            # `M5.verificar`: detras de V4b y antes del hueco de V5. Sus dos
            # criterios tienen valor y no depende del diametro ni de ningun
            # dato de expediente.
            lambda: M5.v10_pendiente_conducto(resultado=resultado),
        )
        for pieza in obligatorias_previas:
            try:
                filas.append(pieza())
            except ErrorProyecto as exc:
                exc.verificaciones_completadas = tuple(filas)
                raise
        # EL HUECO DE V5, QUE EN FAMILIA C LO OCUPA VC1, y las dos no se
        # tratan igual. Quien decide cual toca es `M5.pieza_del_hueco_de_V5`,
        # que es donde vive la regla de familia; lo que se decide AQUI --- y
        # es de la corrida, no de M5 --- es que hacer si la pieza falla:
        #
        #   V5   se DIFIERE. Lo que le falta (perfil de remanso, ancho de
        #        derecho de via) son datos de EXPEDIENTE, que es justo lo que
        #        el alcance de perfil aparta.
        #   VC1  es OBLIGATORIA. Lo que necesita ya esta al alcance de una
        #        corrida de perfil: una columna del CSV y un criterio
        #        declarado. Diferirla dejaria pasar el punto acreditado como
        #        alcantarilla de paso sin que nadie hubiera mirado el canal,
        #        que es exactamente el estado que esta sesion cierra.
        # La condicion consulta VERIFICACIONES_DIFERIDAS_POR_ALCANCE --- y no
        # el literal "V5" que habia --- para que ese dato no pueda quedarse
        # describiendo un diferimiento que este codigo ya no hace: VC1 no
        # esta en la tupla y por eso sube.
        codigo_hueco, pieza_hueco = M5.pieza_del_hueco_de_V5(
            punto=punto, resultado=resultado,
            derecho_de_via=(None if expediente is None
                            else expediente.derecho_de_via))
        try:
            filas.append(pieza_hueco())
            if codigo_hueco != "V5":
                # La fila sustituida, como «no aplica» y con su motivo
                # (PC-27): la tabla de la Fase 5 conserva sus once filas.
                filas.append(M5.v5_no_aplica_en_canal(punto=punto))
                # --- VE-3.6 --- VC3 detras de VC1, como en `M5.verificar`.
                vc3 = M5.pieza_vc3(punto=punto, resultado=resultado,
                                   expediente=expediente)
                if vc3 is not None:
                    filas.append(vc3)
        except ErrorProyecto as exc:
            if codigo_hueco in VERIFICACIONES_DIFERIDAS_POR_ALCANCE[ALCANCE_PERFIL]:
                _diferir_verificacion(informe, codigo_hueco, exc,
                                      ya_registrados)
            else:
                exc.verificaciones_completadas = tuple(filas)
                raise
        for pieza in (
            lambda: M5.v6_material_solido_arrastre(material=material,
                                                   seccion=seccion,
                                                   Q=resultado.Q,
                                                   expediente=expediente),
            lambda: M5.v7_flotacion(punto=punto, material=material,
                                    seccion=seccion, resultado=resultado),
        ):
            try:
                filas.append(pieza())
            except ErrorProyecto as exc:
                exc.verificaciones_completadas = tuple(filas)
                raise
        try:
            filas.append(M5.v8_evento_extremo(
                punto=punto, resultado=resultado, material=material,
                seccion=seccion,
                evento=(None if expediente is None
                        else expediente.evento_extremo)))
        except ErrorProyecto as exc:
            # Misma consulta que el hueco de V5: si "V8" saliera de la tupla,
            # su fallo volveria a subir como una obligatoria, y el dato que el
            # anticipo lee no podria divergir de lo que esta corrida hace.
            if "V8" in VERIFICACIONES_DIFERIDAS_POR_ALCANCE[ALCANCE_PERFIL]:
                _diferir_verificacion(informe, "V8", exc, ya_registrados)
            else:
                exc.verificaciones_completadas = tuple(filas)
                raise
        try:
            filas.append(M5.v9_disponibilidad_diametro(D=D, material=material))
        except ErrorProyecto as exc:
            exc.verificaciones_completadas = tuple(filas)
            raise
        # --- T-5 --- LA FASE 8 DEL CONDUCTO, en el mismo sitio que en
        # `M5.verificar` y con la misma condicion (todo lo anterior cumple).
        # Es OBLIGATORIA: decide si el escalon existe. La unica salvedad es
        # la del METODO, como en V1/V2: con el relleno fuera del dominio de
        # la carga viva de 3.6.1.2.6 sale `MetodoNoEvaluableError`, que a
        # nivel de perfil se difiere y el punto sigue dimensionandose.
        if all(v.cumple for v in filas):
            try:
                filas.extend(M5.fase_8_estructural(
                    punto=punto, material=material, seccion=seccion))
            except MetodoNoEvaluableError as exc:
                if ALCANCE_PERFIL in ALCANCES_QUE_DIFIEREN_METODO_NO_EVALUABLE:
                    _diferir_verificacion(informe, "F8", exc, ya_registrados)
                else:
                    exc.verificaciones_completadas = tuple(filas)
                    raise
            except ErrorProyecto as exc:
                exc.verificaciones_completadas = tuple(filas)
                # Mismo aviso a MD que en `M5.verificar`: el escalon cumple
                # toda la tabla y solo lo detiene la Fase 8.
                exc.escalon_cumple_lo_demas = True
                raise
        return tuple(filas)

    return verificar


def _fase_2(informe: InformePunto, externos: DatosExternos) -> bool:
    """
    Clasificacion y TR. Devuelve False si el punto no sigue: sin luz no se
    sabe si es alcantarilla o puente, y un puente no se disena aqui (Sec. 3.1).
    """
    punto = informe.punto
    informe.luz = externos.dato(punto.id, "luz_m")
    informe.categoria_tr = externos.dato(punto.id, "categoria_tr")
    luz = None if informe.luz is None else informe.luz.valor
    if luz is None:
        _falta_dato(informe.bloqueos, FASE_CLASIFICACION, ETAPA_FALTA_LUZ,
                    "luz_m", DETALLE_FALTA_LUZ)
        return False

    categoria = externos.valor(punto.id, "categoria_tr")
    informe.clasificacion = _etapa(informe.bloqueos, FASE_CLASIFICACION,
                                   "clasificacion y periodo de retorno",
                                   lambda: clasificar(punto, luz, categoria))
    if informe.clasificacion is None:
        return False
    # El TR puede no proceder (Familia C) sin que eso frene el dimensionamiento;
    # la luz que hace puente si lo frena, y sale como no factible.
    return _etapa(informe.bloqueos, FASE_CLASIFICACION,
                  "alcance por luz (Sec. 2.1 / 3.1)",
                  lambda: exigir_alcance(informe.clasificacion)) is not None


def cargar_hidrologia(ruta_cuencas: Optional[Path],
                      ruta_estacion: Optional[Path],
                      ) -> Optional[EntradaHidrologica]:
    """
    Las dos entradas de la Fase 1-bis (--cuencas y --estacion), o None si la
    corrida no trae ninguna. Van JUNTAS: una cuenca sin serie de lluvia, o
    una serie sin cuencas, no calculan nada, y traer una sola es
    `DatoFaltanteError` con el nombre de la que falta. No hay valores por
    defecto: sin las dos, el caudal entra declarado por `Q_m3s` como siempre.

    CADA ARCHIVO SE LEE UNA VEZ, Y LA HUELLA ES DE ESOS BYTES (UI-1, ficha
    T1-04). Es la regla de `csv_sha1` (PC-09): `leer_bytes` --la misma puerta
    de M0-- trae el contenido, el cargador de `MH_hidrologia` parsea esos
    bytes y no vuelve al disco, y `cuencas_sha1` / `estacion_sha1` son su
    SHA-1. Editar un archivo despues de cargarlo ya no puede poner en la
    memoria la huella de un contenido que no se calculo. Y EN EL ORDEN DE
    SIEMPRE (revision de UI-1): se lee y se parsea el de cuencas, despues el
    de la estacion, y al final se cruzan, de modo que el primer error que
    sale es el mismo que antes de UI-1.
    """
    if ruta_cuencas is None and ruta_estacion is None:
        return None
    if ruta_cuencas is None:
        raise DatoFaltanteError(
            "cuencas",
            detalle="se declaro la serie de la estacion (--estacion) y no el "
                    "CSV de cuencas (--cuencas): el calculo hidrologico "
                    "necesita los dos")
    if ruta_estacion is None:
        raise DatoFaltanteError(
            "estacion",
            detalle="se declaro el CSV de cuencas (--cuencas) y no la serie "
                    "de la estacion (--estacion): el calculo hidrologico "
                    "necesita los dos")
    ruta_cuencas, ruta_estacion = Path(ruta_cuencas), Path(ruta_estacion)
    datos_cuencas = leer_bytes(ruta_cuencas)
    cuencas = MH.cargar_cuencas(ruta_cuencas, datos=datos_cuencas)
    datos_estacion = leer_bytes(ruta_estacion)
    estaciones = MH.cargar_estacion(ruta_estacion, datos=datos_estacion)
    entrada = MH.cruzar_entradas(cuencas, estaciones, ruta_cuencas, ruta_estacion)
    from src.modulos.M11_reporte import sha1_de_bytes
    return replace(entrada, cuencas_sha1=sha1_de_bytes(datos_cuencas),
                   estacion_sha1=sha1_de_bytes(datos_estacion))


# --- UI-1 --- LO QUE LA AYUDA DE LA VENTANA TIENE QUE SABER DE LOS DOS CSV
# DE LA HIDROLOGIA. Lo sabe el cargador (`MH_hidrologia`), y este es el unico
# modulo que lo importa (T-1, fijado por AST): `src/ayuda_entrada.py` lo
# pregunta aqui. Funciones y no copias de las tuplas, por la regla de aquel
# archivo («por el modulo y no por el valor»): la ayuda lee la declaracion
# del cargador en el momento de pintarse.
ARCHIVO_CUENCAS = "cuencas"
ARCHIVO_ESTACION = "estacion"


def columnas_de_la_hidrologia() -> Dict[str, Tuple[Tuple[str, ...], Tuple[str, ...]]]:
    """(obligatorias, opcionales) de cada uno de los dos CSV, en su orden."""
    return {ARCHIVO_CUENCAS: (tuple(MH.COLUMNAS_CUENCAS),
                              tuple(MH.COLUMNAS_CUENCAS_OPCIONALES)),
            ARCHIVO_ESTACION: (tuple(MH.COLUMNAS_ESTACION), ())}


def claves_admitidas_de_la_hidrologia() -> Dict[str, Tuple[str, ...]]:
    """
    Las claves que admite cada columna de CLAVE de los dos CSV: las tablas
    contra las que el cargador las valida (`MH.cargar_cuencas`,
    `MH.cargar_estacion`). La correspondencia columna -> tabla esta escrita
    aqui una vez, y `tests/test_ui1_hidrologia_ventana.py` la ata al cargador
    escribiendo un CSV con cada clave y con una que no existe.
    """
    tabla_08 = tuple(MH.TABLA_08_COEFICIENTE_DE_ESCORRENTIA)
    return {
        "cobertura": tuple(dict.fromkeys(c for c, _s in tabla_08))
                     + tuple(MH.SUPERFICIES_VIALES),
        "suelo": tuple(dict.fromkeys(s for _c, s in tabla_08)),
        "metodo_tc": tuple(MH.METODOS_TC),
        "ajuste_kirpich": tuple(MH.TC_KIRPICH_AJUSTES),
        "fen": tuple(MH.FEN_SI) + tuple(MH.FEN_NO),
    }


def marca_de_comentario_de_la_hidrologia() -> str:
    """Con que empieza una linea de comentario en los dos CSV."""
    return MH.MARCA_COMENTARIO


# LOS DOS ROTULOS CON QUE UNA PUERTA DICE QUE UNA ENTRADA NO SE PUDO CARGAR
# (revision de UI-1). Los imprime `cli.main` --- para la corrida, el
# pre-vuelo y el barrido, que comparten su `try` --- y los pinta la ventana,
# al ejecutar y en el anticipo: escritos una vez, la misma falta se dice con
# las mismas palabras por las dos puertas. La ventana pone un salto de linea
# donde la consola pone «: ».
ROTULO_ENTRADA_ILEGIBLE = "No se pudo leer la entrada"
ROTULO_EXPEDIENTE_NO_CARGABLE = "El expediente no se puede cargar"


def mensaje_de_carga_fallida(exc: BaseException, separador: str = ": ") -> str:
    """
    La frase de una entrada que no se pudo cargar: la de un expediente que
    no se puede cargar si la falta es del expediente (`ErrorProyecto`), la
    de una entrada ilegible si no (E/S, codificacion, JSON mal formado).
    """
    rotulo = (ROTULO_EXPEDIENTE_NO_CARGABLE if isinstance(exc, ErrorProyecto)
              else ROTULO_ENTRADA_ILEGIBLE)
    return f"{rotulo}{separador}{exc}"


def ids_con_caudal_calculable(hidrologia: Optional[EntradaHidrologica]) -> frozenset:
    """
    Las obras cuyo caudal la corrida PUEDE calcular: las que tienen cuenca y
    cuya estacion esta en el archivo (`EntradaHidrologica.ids_calculables`),
    o ninguna sin hidrologia. Es UN conjunto y lo piden TRES puertas: M0 en
    `correr` (para admitir `Q_m3s` vacio), el pre-vuelo de la CLI
    (`cli._prevuelo`) y el anticipo de la pestaña 1 (UI-1). Escrito una vez,
    las tres no pueden discrepar sobre que celda vacia «detiene».
    """
    return frozenset() if hidrologia is None else hidrologia.ids_calculables()


def caudal_extremo_calculable(hidrologia: Optional[EntradaHidrologica],
                              id_punto: str,
                              familia: Optional[Familia]) -> bool:
    """
    --- aud2 (pre-vuelo de iter17) --- True si la corrida CALCULA el caudal
    del evento extremo de V8 de este punto con la Fase 1-bis cuando no se
    declara (`_caudal_del_evento_extremo`): la familia tiene caudal
    hidrologico, la corrida trae la cuenca de la obra con la serie de su
    estacion (`ids_con_caudal_calculable`) y 'TR_evento_extremo' esta
    declarado.

    Es UN predicado para las dos puertas: la corrida lo consulta antes de
    calcular y el pre-vuelo (`anticipo.datos_faltantes_por_punto`) antes de
    anunciar `Q_evento_extremo_m3s` como falta que DETIENE. El pre-vuelo lo
    anunciaba asi en las 21 obras A de iter17, que la iter16 cerro con V8
    [OK] calculando ese caudal. No calcula nada ni registra el uso del
    criterio.
    """
    return (familia in FAMILIAS_CON_CAUDAL_HIDROLOGICO
            and id_punto in ids_con_caudal_calculable(hidrologia)
            and ca.criterio_efectivo(M5.CRITERIO_EVENTO_EXTREMO).valor
            is not None)


def anticipar_fase_hidrologia(hidrologia: Optional[EntradaHidrologica],
                              id_punto: str, familia: Optional[Familia], *,
                              area_ha: Optional[float],
                              caudal_declarado: bool,
                              ) -> Tuple[Tuple[str, ObstaculoAnticipado], ...]:
    """
    Lo que DETENDRIA la Fase 1-bis de este punto, sin correrla: pares
    (etapa, obstaculo) con la MISMA etapa con que `_fase_hidrologia` registra
    el `Bloqueo` (VE-4b, ficha T1-04). Lo pide el pre-vuelo
    (`anticipo.datos_faltantes_por_punto`), que no puede importar
    `MH_hidrologia`: este es el unico modulo que lo importa (T-1).

    LA PRECEDENCIA DE `_fase_hidrologia`, sin el calculo:

      * sin hidrologia, fuera de las Familias A y B o sin cuenca de la obra,
        nada: la Fase 1-bis no tiene compuertas que anticipar;
      * el AREA ESCRITA DOS VECES (`area_ha` del CSV de puntos frente a
        `area_km2` del de cuencas) se contrasta SIEMPRE que las dos esten,
        tambien con el caudal declarado: la corrida la bloquea igual
        (`ETAPA_AREA_DE_LA_CUENCA`), aunque el punto se dimensione con el
        caudal declarado;
      * con `caudal_declarado` (la columna `Q_m3s` llena o el JSON), nada mas:
        un caudal declarado GANA y no se recalcula;
      * si no, las compuertas del calculo que no dependen del periodo de
        retorno (`MH.anticipar_caudal`, en `ETAPA_CAUDAL_CALCULADO`), por la
        puerta de la cuneta en la Familia B, como la corrida.

    No corre la Fase 2 ni calcula el caudal, y no registra el uso de ningun
    criterio.
    """
    if hidrologia is None or familia not in FAMILIAS_CON_CAUDAL_HIDROLOGICO:
        return ()
    cuenca = hidrologia.cuenca_de(id_punto)
    if cuenca is None:
        return ()
    salida: List[Tuple[str, ObstaculoAnticipado]] = []
    if area_ha is not None:
        try:
            MH.exigir_areas_coherentes(area_ha=area_ha, area_km2=cuenca.area_km2,
                                       id_punto=id_punto,
                                       origen_cuenca=cuenca.origen)
        except ErrorProyecto as exc:
            salida.append((ETAPA_AREA_DE_LA_CUENCA,
                           ObstaculoAnticipado.de_excepcion(exc, exc.campo)))
    serie = hidrologia.estaciones.get(cuenca.estacion)
    if caudal_declarado or serie is None:
        return tuple(salida)
    salida.extend((ETAPA_CAUDAL_CALCULADO, obstaculo)
                  for obstaculo in MH.anticipar_caudal(
                      cuenca, serie, de_cuneta=familia is Familia.B))
    return tuple(salida)


def _fase_procedencia_caudal(informe: InformePunto,
                             externos: DatosExternos) -> None:
    """
    --- cierre de condiciones (2026-12-08) --- La procedencia declarada del
    caudal del punto (`procedencia_caudal_del_punto`), si la trae: sus
    partes tienen que sumar el Q con que se diseña (el declarado en
    --datos-externos o el de la columna `Q_m3s`; `MH.exigir_procedencia_
    coherente`), y el punto lo avisa con cada parte y su fuente. Si no
    suman, es un `Bloqueo` de la Fase 1-bis: el programa no elige.
    """
    procedencia = externos.valor(informe.punto.id, CLAVE_PROCEDENCIA_CAUDAL)
    if procedencia is None:
        return
    externo = externos.dato(informe.punto.id, COLUMNA_CAUDAL)
    Q = informe.punto.Q_m3s if externo is None else externo.valor
    aviso = _etapa(
        informe.bloqueos, FASE_HIDROLOGIA, ETAPA_PROCEDENCIA_CAUDAL,
        lambda: MH.exigir_procedencia_coherente(procedencia, Q,
                                                informe.punto.id))
    if aviso is None:
        return
    informe.procedencia_caudal = procedencia
    if aviso not in informe.avisos_de_expediente:
        informe.avisos_de_expediente.append(aviso)


def _fase_hidrologia(informe: InformePunto, externos: DatosExternos,
                     hidrologia: Optional[EntradaHidrologica]) -> bool:
    """
    Fase 1-bis: de donde sale el caudal de diseño de un punto de Familia A o
    B (T-1). Devuelve False solo cuando el caudal habia que CALCULARLO y el
    calculo se detuvo: entonces el diseño no se intenta, porque repetiria el
    mismo bloqueo como «falta Q_m3s».

    LA PRECEDENCIA, que es la de siempre con un escalon nuevo al final:

      1. `Q_m3s` declarado en --datos-externos: gana, como ya ganaba
         (`disenar_punto` lo recibe explicito).
      2. La columna `Q_m3s` del CSV, llena: se usa tal cual. La memoria
         imprime «Q declarado por el estudio hidrológico».
      3. La columna vacia y la corrida trae la cuenca de la obra y la serie
         de su estacion: lo calcula `MH.caudal_de_diseno` con el TR de la
         Fase 2, y el punto de calculo lo lleva en `Q_m3s`.

    Sin ninguna de las tres no se llega aqui: M0 no carga el punto
    (`DatoFaltanteError('Q_m3s')`). En los escalones 1 y 2 NO se recalcula
    nada aunque haya cuenca: un dato del expediente no se corrige. La
    Familia C no pasa por esta fase: su caudal es el del canal.
    """
    punto = informe.punto
    if punto.familia not in FAMILIAS_CON_CAUDAL_HIDROLOGICO:
        return True
    cuenca = None if hidrologia is None else hidrologia.cuenca_de(punto.id)
    externo = externos.dato(punto.id, COLUMNA_CAUDAL)
    # EL AREA ESCRITA DOS VECES (auditoria de T-1). Con --cuencas la cuenca
    # de la obra esta en `area_ha` del CSV de puntos, que fijo su periodo de
    # retorno en la Fase 2, y en `area_km2` del CSV de cuencas, que entra al
    # caudal. Si no dicen lo mismo el programa no elige: la etapa se bloquea
    # con `DatoInvalidoError`. Un caudal DECLARADO no depende de ninguna de
    # las dos y el punto se dimensiona igual, sin el contraste Q/A; uno por
    # CALCULAR no se calcula.
    areas_coherentes = True
    if cuenca is not None and punto.area_ha is not None:
        areas_coherentes = _etapa(
            informe.bloqueos, FASE_HIDROLOGIA, ETAPA_AREA_DE_LA_CUENCA,
            lambda: MH.exigir_areas_coherentes(
                area_ha=punto.area_ha, area_km2=cuenca.area_km2,
                id_punto=punto.id, origen_cuenca=cuenca.origen) or True
        ) is not None
    if externo is not None or punto.Q_m3s is not None:
        if not areas_coherentes:
            area, origen_area = None, ""
        elif cuenca is not None:
            area, origen_area = cuenca.area_km2, f"columna area_km2 de {cuenca.origen}"
        elif punto.area_ha is not None:
            area = MH.area_de_columna_km2(punto.area_ha)
            origen_area = "CSV Sec. 1.2, columna area_ha, de ha a km2"
        else:
            area, origen_area = None, ""
        informe.caudal = MH.caudal_declarado(
            Q_m3s=punto.Q_m3s if externo is None else externo.valor,
            de_donde=ORIGEN_Q_DE_COLUMNA if externo is None else externo.origen,
            area_km2=area, origen_area=origen_area,
            cuenca_disponible=cuenca is not None)
        return True
    if not areas_coherentes:
        return False
    if cuenca is None:
        # M0 solo admite la celda vacia con cuenca; llegar aqui es un punto
        # armado a mano. Se dice como dato faltante, no se inventa.
        _falta_dato(informe.bloqueos, FASE_HIDROLOGIA, ETAPA_CAUDAL_CALCULADO,
                    COLUMNA_CAUDAL,
                    "la columna va vacia y la corrida no trae la cuenca de "
                    "esta obra (--cuencas) ni la serie de su estacion "
                    "(--estacion)")
        return False
    clasificacion = informe.clasificacion
    if clasificacion is None or clasificacion.periodo_retorno.anios is None:
        # Sin TR no hay lluvia de diseño que calcular; la Fase 2 ya dejo su
        # bloqueo y repetirlo aqui no añade nada.
        return False
    serie = hidrologia.estaciones[cuenca.estacion]
    # --- T-9 (correcciones, H11) --- En la Familia B el caudal del punto ES,
    # por contrato, el de la cuneta que descarga en el alivio: lo calcula la
    # puerta de la cuneta (`MH.caudal_de_aporte_cuneta`, num. 4.1.2.1 b), la
    # misma aritmetica con su rotulo y su cita), UNA vez. La Fase 10 lo
    # reutiliza y no lo vuelve a calcular ni repite sus pasos.
    calcular = (MH.caudal_de_aporte_cuneta if punto.familia is Familia.B
                else MH.caudal_de_diseno)
    informe.caudal = _etapa(
        informe.bloqueos, FASE_HIDROLOGIA, ETAPA_CAUDAL_CALCULADO,
        lambda: calcular(cuenca, serie, clasificacion.periodo_retorno.anios))
    if informe.caudal is None:
        return False
    informe.punto_completado = replace(informe.punto_de_calculo,
                                       Q_m3s=informe.caudal.Q_m3s)
    return True


def _fase_licuefaccion(informe: InformePunto, externos: DatosExternos) -> None:
    """
    --- VE-5 (lote catlic) --- La Fase 0-bis del punto: AASHTO LRFD 10.5.4.2
    decide si la evaluacion de licuefaccion es exigible y E.050 38.3 la pone
    en el EMS (`ML.evaluar_licuefaccion`). Lo que falta --el resultado del
    EMS, o la mitigacion de un suelo que licua-- es un `Bloqueo` del punto que
    no deja cerrar el expediente.
    """
    punto = informe.punto
    declarada = externos.valor(punto.id, CLAVE_LICUEFACCION_EMS)
    informe.licuefaccion_declarada = declarada
    # --- auditoria Fable 09/12 (B-1) --- de `globales`: uno para todos.
    informe.licuefaccion_del_proyecto = (
        declarada is not None and CLAVE_LICUEFACCION_EMS
        not in externos.por_punto.get(punto.id, {}))
    informe.licuefaccion = _etapa(
        informe.bloqueos, FASE_LICUEFACCION, ML.ETAPA_LICUEFACCION,
        lambda: ML.evaluar_licuefaccion(
            id_punto=punto.id, NF_profundidad_m=punto.NF_profundidad_m,
            declarada=declarada))
    # --- VE-6 (dictamen Fable) --- con la Fase 0-bis abierta (sin el
    # resultado del EMS, o «licua» sin mitigacion) la cimentacion del
    # cabezal de la Fase 9 se verifico sin saber si el suelo licua: aviso.
    if informe.licuefaccion is None and \
            AVISO_CIMENTACION_PROVISIONAL not in informe.avisos_de_expediente:
        informe.avisos_de_expediente.append(AVISO_CIMENTACION_PROVISIONAL)
    # --- VE-5 (catlic, censo Sec. 5) --- la clase de sitio MEDIDA, si el EMS
    # la declara, contra las filas de 'F_pga' (`ML.contrastar_clase_sitio`).
    avisos_sitio = _etapa(informe.bloqueos, FASE_LICUEFACCION,
                          ML.ETAPA_CLASE_SITIO, ML.contrastar_clase_sitio)
    for aviso in avisos_sitio or ():
        if aviso not in informe.avisos_de_expediente:
            informe.avisos_de_expediente.append(aviso)


def _fase_durabilidad(informe: InformePunto,
                      externos: DatosExternos) -> None:
    """
    Sec. 3.3: la matriz de durabilidad del punto (T-4; INF-3.3.1, INF-5.1.9).

    Corre para todo punto que PASA LA FASE 2, antes del bucle de materiales
    --es Fase 3--: no necesita el caudal ni la longitud, solo los ensayos
    declarados --si los hay-- y la columna `sucs_fundacion`. Sin ensayos deja
    un dictamen «no aplicado», que es lo que la memoria y el volcado imprimen
    con `DURABILIDAD_SIN_ENSAYOS`. Un punto que se detiene en la Fase 2 (sin
    luz, o con luz de puente) no llega aqui y no invoca ningun criterio: no
    hay materiales que filtrar en una obra que no se va a dimensionar.

    SI LA ETAPA SE BLOQUEA --un criterio de la matriz vaciado, un nivel de
    abrasion que burlo la puerta-- `informe.durabilidad` queda en None y
    `_fase_diseno` NO corre el bucle de MD: dimensionar con los tres
    candidatos cuando el filtro no se pudo aplicar seria el relleno en
    silencio que este proyecto prohibe.
    """
    punto = informe.punto_de_calculo
    informe.durabilidad = _etapa(
        informe.bloqueos, FASE_DISENO, ETAPA_DURABILIDAD,
        lambda: matriz_durabilidad(
            punto, ensayos_de_durabilidad(externos, punto.id)))


def _fase_diseno(informe: InformePunto, externos: DatosExternos,
                 alcance: str = ALCANCE_EXPEDIENTE,
                 hidrologia: Optional[EntradaHidrologica] = None) -> None:
    """
    Fases 3-5: MD recorre materiales y diametros hasta que uno pase la Fase 5.

    Con alcance de expediente la Fase 5 es la de M5 completa (V1-V9). Con
    alcance de perfil se inyecta `_verificador_perfil`, que difiere V5 y V8
    al expediente y deja las otras siete como obligatorias.
    """
    informe.longitud = _resolver_longitud(informe, externos)
    # --- paso 3 --- el punto se lee DESPUES de la longitud: `_resolver_longitud`
    # le da al perfil de la via la pendiente del conducto, y sin ella el bucle
    # de MD (la cabida de 7.A, V4) mediria la cobertura en el cruce.
    punto = informe.punto_de_calculo
    # El TW se resuelve DESPUES de la longitud y con ella: la cota de fondo de
    # la salida que Sec. 1.3 necesita para convertir una cota de agua en un
    # tirante sale de 7.B, y 7.B necesita la longitud.
    informe.tw = (None if informe.longitud is None
                  else _resolver_tw(informe, externos, informe.longitud))
    if informe.longitud is None or informe.tw is None:
        return
    if informe.durabilidad is None:
        # La matriz de durabilidad se bloqueo (ver `_fase_durabilidad`): su
        # bloqueo ya esta registrado y el bucle no corre sin filtro.
        return

    # --- T-7a --- LA EMBOCADURA DEL PUNTO, antes del bucle: es una entrada
    # de la hidraulica (en un marco elige la banda de filas del HDS-5) y de
    # la proteccion de entrada. Si la del marco declarada no es la del
    # cabezal, el bucle NO corre: M4 calcularia con una embocadura que el
    # cabezal no dibuja. Se resuelve en los dos alcances.
    if not _fase_embocadura(informe):
        return

    Q = externos.valor(punto.id, "Q_m3s")
    S = _S_del_diseno(informe, externos)      # T-6: la pendiente ADOPTADA
    # --- T-7b --- Los datos de expediente de V5 y V8 (derecho de via y
    # evento extremo), armados una vez. A nivel de expediente la Fase 5 es
    # la de M5 completa, con ellos; a nivel de perfil, la del verificador
    # que difiere V5 y V8 mientras sigan sin poder evaluarse.
    expediente = _datos_de_expediente(informe, externos, S, hidrologia)
    if alcance == ALCANCE_PERFIL:
        verificar = _verificador_perfil(informe, expediente)
    else:
        def verificar(*, punto, material, seccion, resultado):
            return M5.verificar(punto=punto, material=material,
                                seccion=seccion, resultado=resultado,
                                expediente=expediente)
    # --- almacenamiento-terraplen (ficha TPE-01) --- el transito por el
    # embalse al pie del terraplen, si el criterio lo declara: MD lo repite
    # con cada escalon. Si no se puede armar (un dato que falta), el punto
    # se bloquea aqui y el bucle no corre: el metodo declarado no se
    # sustituye en silencio por el pico entero.
    transitar = _transito_del_punto(informe, externos, Q)
    if transitar is _SIN_DISENO:
        return

    # `traza.append` es el observador de MD: los escalones quedan anotados
    # aunque la etapa termine en DisenoNoFactibleError, que es cuando la
    # memoria mas necesita ver que se probo.
    def correr(con_transito, traza, bloqueos):
        return _etapa(
            bloqueos, FASE_DISENO, "material y diametro (bucle de MD)",
            lambda: disenar_punto(punto, L=informe.longitud.valor,
                                  TW=informe.tw.valor, Q=Q, S=S,
                                  verificar=verificar,
                                  registrar=traza.append,
                                  durabilidad=informe.durabilidad,
                                  transitar=con_transito))

    if transitar is None:
        informe.resultado = correr(None, informe.traza, informe.bloqueos)
    else:
        informe.resultado = _con_la_regla_del_transito(informe, correr,
                                                       transitar)

    informe.resultado = _con_las_cartelas_del_portico(informe, alcance,
                                                      verificar)
    if informe.resultado is not None and not informe.resultado.aceptado:
        informe.bloqueos.append(Bloqueo(
            fase=FASE_DISENO, etapa="material y diametro (bucle de MD)",
            tipo=TipoDeBloqueo.DISENO_NO_FACTIBLE,
            mensaje=informe.resultado.motivo_rechazo or "sin motivo declarado"))
    _seguir_la_alternativa(informe)


def _con_las_cartelas_del_portico(informe: InformePunto, alcance: str,
                                  verificar) -> Any:
    """
    --- C6 --- Si el portico del marco aceptado adopta cartelas
    ('cartelas_portico'), la hidraulica de la obra se repite una vez con la
    seccion que las descuenta (`MD.pasada_con_cartelas`, paso 4.C) y el
    resultado de esa pasada reemplaza al del bucle: aceptado con la seccion
    con cartelas, o NO aceptado con su motivo (la obra se bloquea; no se
    vuelve a la seccion sin cartelas). Solo donde el portico corre (alcance
    de expediente). El portico se diseña aqui con las mismas entradas que en
    `_fase_8`, que lo vuelve a correr y registra sus pasos; si aqui no se
    puede diseñar, la pasada no corre y `_fase_8` registra el bloqueo.
    """
    r = informe.resultado
    if (r is None or not r.aceptado
            or r.material.forma is not FormaSeccion.RECTANGULAR
            or _difiere(alcance, "M8_estructural")):
        return r
    punto = informe.punto_de_calculo
    try:
        altura, altura_max = alturas_relleno_del_perfil(
            punto=punto, material=r.material, seccion=r.seccion)
        portico = disenar_portico(
            punto=punto, material=r.material, seccion=r.seccion,
            altura_relleno=altura,
            altura_relleno_max=(None if punto.opciones.perfil_via is None
                                else altura_max))
    except ErrorProyecto:
        return r
    cartela = portico.geometria.cartela_m
    if not cartela > 0:
        return r
    return _etapa(
        informe.bloqueos, FASE_DISENO, ETAPA_PASADA_CON_CARTELAS,
        lambda: pasada_con_cartelas(
            punto, r, cartela=cartela, L=informe.longitud.valor,
            TW=informe.tw.valor, verificar=verificar,
            registrar=informe.traza.append))


def _por_que_no_cierra(resultado: Any, bloqueos: List[Any]) -> str:
    """--- arreglos de fallas (punto 3, auditoria en frio) --- Por que una de
    las dos corridas de la regla del transito no da obra: el bucle de MD
    corrio y ninguna cierra (su motivo), o se DETUVO antes (el bloqueo que
    dejo en su corrida, que la regla descarta y por eso se copia aqui)."""
    if resultado is not None:
        return ("el bucle de MD no cierra ninguna obra"
                + (f" ({resultado.motivo_rechazo})"
                   if resultado.motivo_rechazo else ""))
    if bloqueos:
        b = bloqueos[0]
        return ("el bucle de MD se detuvo antes de elegir obra ("
                + str(getattr(b, "mensaje", b)) + ")")
    return "el bucle de MD no devolvio obra"


def _misma_obra(a: Any, b: Any) -> bool:
    """--- arreglos de fallas (punto 3) --- Dos resultados aceptados de MD
    con el mismo material, la misma seccion (su etiqueta) y las mismas
    celdas."""
    return (a.material.nombre == b.material.nombre
            and a.seccion.etiqueta() == b.seccion.etiqueta()
            and a.resultado_hidraulico.numero_celdas
            == b.resultado_hidraulico.numero_celdas)


def _area_de_la_obra(r: Any) -> float:
    """El area llena de la obra: la de la seccion por sus celdas."""
    return r.seccion.area_llena * r.resultado_hidraulico.numero_celdas


def _descripcion_de_la_obra(r: Any) -> str:
    celdas = r.resultado_hidraulico.numero_celdas
    return (f"{r.material.nombre} {r.seccion.etiqueta()}"
            + (f" x {celdas} celdas" if celdas > 1 else ""))


def _con_la_regla_del_transito(informe: "InformePunto", correr,
                               transitar) -> Any:
    """
    --- arreglos de fallas (2026-12-06), punto 3: REGLA TPE-01 DEL AUTOR ---
    Con el transito por embalse declarado y armado, el bucle de MD corre DOS
    veces: con el pico del racional y con el transito. El transito se APLICA
    solo si cambia la obra a favor: el racional no cierra y el transito si,
    o el transito cierra con otra obra de MENOR area llena. Si no (la misma
    obra, una mayor, o el bucle con el transito no cierra), manda el pico
    del racional, del lado seguro, y la memoria lo declara: el transito se
    muestra como calculado y no aplicado (`transito_no_aplicado`). La traza
    y los bloqueos son los de la corrida que se adopta. El criterio
    'almacenamiento_aguas_arriba' sigue sin declarar por defecto.
    """
    traza_r, bloqueos_r = [], []
    racional = correr(None, traza_r, bloqueos_r)
    traza_t, bloqueos_t = [], []
    con_t = correr(transitar, traza_t, bloqueos_t)
    cierra_r = racional is not None and racional.aceptado
    cierra_t = con_t is not None and con_t.aceptado
    aplica = cierra_t and (
        not cierra_r
        or (not _misma_obra(racional, con_t)
            and _area_de_la_obra(con_t) < _area_de_la_obra(racional)
            - TOL_UMBRAL_NORMATIVO))
    regla = ("regla del autor para el transito (ficha TPE-01): se aplica "
             "solo si cambia la obra a favor")
    if aplica:
        informe.traza.extend(traza_t)
        informe.bloqueos.extend(bloqueos_t)
        antes = (_descripcion_de_la_obra(racional) if cierra_r
                 else _por_que_no_cierra(racional, bloqueos_r))
        informe.avisos_de_almacenamiento.append(
            f"Transito por embalse APLICADO ({regla}): con el pico del "
            f"racional, {antes}; con el transito, "
            f"{_descripcion_de_la_obra(con_t)}.")
        return con_t
    informe.traza.extend(traza_r)
    informe.bloqueos.extend(bloqueos_r)
    if cierra_t:
        informe.transito_no_aplicado = con_t.transito
        motivo = ("la misma obra" if cierra_r and _misma_obra(racional, con_t)
                  else f"{_descripcion_de_la_obra(con_t)}, que no es menor")
    else:
        motivo = _por_que_no_cierra(con_t, bloqueos_t)
    informe.avisos_de_almacenamiento.append(
        f"Transito por embalse calculado y NO aplicado ({regla}): con el "
        f"transito, {motivo}. Se dimensiona con el pico del racional, del "
        "lado seguro.")
    return racional


# --- almacenamiento-terraplen --- El centinela de `_transito_del_punto`
# cuando el transito declarado no se pudo armar y el bloqueo ya esta anotado.
_SIN_DISENO = object()


def _transito_del_punto(informe: InformePunto, externos: DatosExternos,
                        Q_declarado: Optional[float]) -> Any:
    """
    --- almacenamiento-terraplen (2026-12-06; ficha TPE-01) --- El transito
    por el embalse al pie del terraplen de este punto, cerrado sobre su
    hidrograma de entrada, su curva cota-volumen y sus dos cotas, listo para
    que MD lo llame con cada escalon (`MD.Transitador`). Devuelve:

      * None, sin transito: el criterio 'almacenamiento_aguas_arriba' dice
        «sin_almacenamiento» (el de siempre), o el punto no tiene de donde
        sacar la tormenta --no es de la Familia A, o su caudal no lo calculo
        la Fase 1-bis--, o no trae `curva_cota_volumen`. En los dos ultimos
        casos el punto lo AVISA: el pico del racional entra entero.
      * `_SIN_DISENO`, con el bloqueo anotado: el transito esta declarado y
        no se puede armar (falta la cota de afectacion, la cota de entrada
        o el hidrograma no se puede calcular).
    """
    punto = informe.punto_de_calculo
    caudal = informe.caudal
    # El criterio se lee solo donde el transito puede caber: una obra de la
    # Familia A con caudal de la Fase 1-bis. La B y la C no tienen embalse
    # al pie de un terraplen que cruce su cauce (su caudal es el de una
    # cuneta o el de un canal).
    if punto.familia is not Familia.A or caudal is None:
        return None
    if MH.metodo_de_almacenamiento() != ALMACENAMIENTO_TRANSITO:
        return None
    if not caudal.calculado or Q_declarado is not None:
        informe.avisos_de_almacenamiento.append(
            f"Transito por embalse declarado ('{MH.CRITERIO_ALMACENAMIENTO}') "
            "y no aplicado: el caudal de esta obra es DECLARADO, no lo "
            "calculo la Fase 1-bis, y sin la tormenta no hay hidrograma que "
            "transitar. Dimensiona con el caudal declarado.")
        return None
    if (caudal.area_km2 is not None
            and MH.metodo_de_caudal(caudal.area_km2) != MH.METODO_RACIONAL):
        # El hidrograma de entrada es el de la lluvia de diseño SIN reducir
        # por area (C·P·A): el del racional. El racional modificado (num.
        # 3.12.2.1) reduce la lluvia con KA y tiene su propia intensidad;
        # transitar su caudal con la lluvia sin reducir no seria el mismo
        # metodo, y la decision del autor es la del racional.
        informe.avisos_de_almacenamiento.append(
            f"Transito por embalse declarado ('{MH.CRITERIO_ALMACENAMIENTO}') "
            "y no aplicado: el caudal de esta obra sale del racional "
            "modificado (cuenca de 10 km2 o mas), y el hidrograma de entrada "
            "es el del racional. Dimensiona con el caudal calculado.")
        return None
    curva = externos.valor(punto.id, CLAVE_CURVA_COTA_VOLUMEN)
    if curva is None:
        informe.avisos_de_almacenamiento.append(
            f"Transito por embalse declarado ('{MH.CRITERIO_ALMACENAMIENTO}') "
            f"y no aplicado: el punto no trae `{CLAVE_CURVA_COTA_VOLUMEN}` "
            "(dato de sitio [S]). Sin volumen declarado no se supone ninguno: "
            "el pico del racional entra entero al conducto.")
        return None
    if punto.opciones.caja_entrada is not None:
        # --- integracion (paso 4 con la ficha TPE-01) --- Con caja de
        # entrada el agua del embalse no sale por el conducto hasta llegar al
        # borde de la caja, y entra por su cresta (vertedero u orificio,
        # HEC-22 7.3): la curva de descarga es el nivel de `M4.ingreso_a_la_
        # caja`, no la carga de M4 sobre la solera, y bajo el borde el
        # volumen se llena sin salida. Ese transito no esta programado; sin
        # el no se supone ninguno y manda el racional, del lado seguro.
        informe.avisos_de_almacenamiento.append(
            f"Transito por embalse declarado ('{MH.CRITERIO_ALMACENAMIENTO}') "
            "y no aplicado: la obra lleva caja de entrada "
            f"(`{CLAVE_CAJA_ENTRADA}`), y con ella el agua del embalse solo "
            "sale al pasar el borde de la caja; esa curva de descarga no "
            "esta programada. El pico del racional entra entero al conducto.")
        return None

    def armar():
        cota_af = externos.valor(punto.id, CLAVE_COTA_AFECTACION)
        if cota_af is None:
            raise DatoFaltanteError(
                CLAVE_COTA_AFECTACION, id_punto=punto.id,
                detalle=(f"{DETALLE_TRANSITO_SIN_COTA}: declarar "
                         f"`{CLAVE_COTA_AFECTACION}` (msnm) por --datos-externos"))
        entrada = (informe.cota_entrada if informe.cota_entrada is not None
                   else M5.cota_de_entrada(punto))
        MH.exigir_curva_sobre_el_fondo(
            curva, cota_entrada_msnm=entrada.valor,
            origen_cota_entrada=entrada.procedencia, id_punto=punto.id)
        hidrograma = MH.hidrograma_de_entrada(caudal, id_punto=punto.id)
        origen_af = externos.dato(punto.id, CLAVE_COTA_AFECTACION).origen
        return entrada, cota_af, origen_af, hidrograma

    armado = _etapa(informe.bloqueos, FASE_HIDROLOGIA, ETAPA_TRANSITO, armar)
    if armado is None:
        return _SIN_DISENO
    entrada, cota_af, origen_af, hidrograma = armado

    def transitar(seccion, material, carga, carga_con_tw, Q_racional):
        return MH.transitar_por_embalse(
            hidrograma, curva=curva, cota_entrada_msnm=entrada.valor,
            origen_cota_entrada=entrada.procedencia,
            cota_afectacion_msnm=cota_af,
            origen_cota_afectacion=origen_af,
            Q_racional_m3s=Q_racional, carga=carga,
            carga_con_tw=carga_con_tw, TW_m=informe.tw.valor,
            seccion=f"{material.nombre} {seccion.etiqueta()}",
            id_punto=punto.id)
    return transitar


ETAPA_EMBOCADURA_DE_LA_ALTERNATIVA = (
    "embocadura del cabezal de la alternativa adoptada")


def _seguir_la_alternativa(informe: InformePunto) -> None:
    """
    --- generalizar-opciones-obra --- Lo que sigue a la ALTERNATIVA que MD
    adopto (`M2.alternativas_de_la_obra`), cuando no es la del catalogo:

    - El cabezal (M9) y la proteccion de entrada (M6) siguen a su embocadura:
      `informe.embocadura` pasa a ser la que la embocadura pide
      (`M2.cabezal_de_la_embocadura`: cabezal recto, con aleros o el extremo
      cortado al talud), con el angulo de 'angulo_aletas' si lleva aleros.
    - En el marco, su carta (Tabla A.1) y su ke (Tabla C.2) tienen que ser de
      las filas de ese cabezal (`M9.filas_hds5_del_cajon`); la nota de
      coherencia lo dice.
    - Con mas de un barril y esviaje, el aviso del HDS-5 (num. 5.4.2: evitar
      el esviaje de la embocadura en los barriles multiples).
    - Con la busqueda, el aviso de la alternativa adoptada y de cuantas se
      descartaron antes (el porque de cada una va en
      `ResultadoPunto.alternativas_descartadas` y en la traza de MD).
    """
    resultado = informe.resultado
    if resultado is None or not resultado.aceptado:
        return
    material = resultado.material
    punto = informe.punto_de_calculo
    tipo = cabezal_de_la_embocadura(material)
    if (tipo is not None and informe.embocadura is not None
            and tipo != informe.embocadura.tipo):
        criterio_tipo = (CLAVE_EMBOCADURA_DEL_PUNTO
                         if punto.opciones.embocadura is not None
                         else CRITERIO_BUSQUEDA_ALTERNATIVAS)
        nueva = _etapa(
            informe.bloqueos, FASE_DISENO,
            ETAPA_EMBOCADURA_DE_LA_ALTERNATIVA,
            lambda: embocadura_del_punto(
                esviaje_grados=punto.esviaje_grados, familia=punto.familia,
                id_punto=punto.id, tipo=tipo, criterio_tipo=criterio_tipo,
                origen_tipo=material.alternativa))
        if nueva is not None:
            informe.embocadura = nueva
    if (material.carta_hds5 and material.forma is FormaSeccion.RECTANGULAR
            and informe.embocadura is not None):
        nota = _etapa(
            informe.bloqueos, FASE_DISENO,
            ETAPA_EMBOCADURA_DE_LA_ALTERNATIVA,
            lambda: _coherencia_de_la_alternativa(informe.embocadura,
                                                  material, punto.id))
        if nota is not None:
            informe.coherencia_embocadura = nota
    if numero_de_barriles(material) > 1 and punto.esviaje_grados > 0:
        informe.avisos_de_expediente.append(
            f"{punto.id}: {numero_de_barriles(material)} barriles con "
            f"esviaje de {punto.esviaje_grados:g} grados: el HDS-5 recomienda "
            "evitar el esviaje de la embocadura en los barriles multiples "
            "(num. 5.4.2, pag. impresa 5.14: «Inlet skew should be avoided "
            "... for multiple barrel culverts»); con el terraplen alabeado "
            "la embocadura queda normal al barril")
    if material.alternativa and resultado.alternativas_descartadas:
        informe.avisos_de_expediente.append(
            f"{punto.id}: alternativas de la obra"
            + (" (busqueda activa)" if busqueda_activa() else "")
            + f": adoptada «{material.nombre}» tras descartar "
            f"{len(resultado.alternativas_descartadas)} anterior(es), en el "
            "orden de la busqueda: "
            + " | ".join(resultado.alternativas_descartadas))


def _coherencia_de_la_alternativa(embocadura, material, id_punto) -> str:
    """
    La carta y el ke de la embocadura del marco de la alternativa son de las
    filas del cabezal que pide (`M9.filas_hds5_del_cajon`), o
    `DatoInvalidoError`.
    """
    a1_ok, c2_ok = filas_hds5_del_cajon(embocadura, carta=material.carta_hds5)
    if material.carta_hds5 not in a1_ok or material.ke_fila_c2 not in c2_ok:
        raise DatoInvalidoError(
            "embocadura de la alternativa",
            valor=(material.carta_hds5, material.ke_fila_c2),
            id_punto=id_punto,
            motivo=("la carta o el ke de la embocadura de la alternativa "
                    f"({material.alternativa}) no son de las filas del "
                    f"cabezal que pide ({embocadura.tipo}): Tabla A.1 "
                    + ", ".join(sorted(a1_ok)) + "; Tabla C.2 "
                    + ", ".join(sorted(c2_ok))))
    return (f"carta «{material.carta_hds5}» (Tabla A.1) y ke "
            f"«{material.ke_fila_c2}» (Tabla C.2) de la embocadura de la "
            f"alternativa ({material.alternativa}): son de las filas de su "
            f"cabezal ({embocadura.tipo})")


def _fase_embocadura(informe: InformePunto) -> bool:
    """
    --- T-7a --- La embocadura del punto (`M9.embocadura_del_punto`) y, en
    un marco, la coherencia de su embocadura declarada con la del cabezal
    (`M9.verificar_coherencia_embocadura_cajon`). Devuelve False si alguna
    de las dos se bloqueo: el bucle de MD no corre sin embocadura.
    """
    punto = informe.punto_de_calculo
    informe.embocadura = _etapa(
        informe.bloqueos, FASE_DISENO, "embocadura del cabezal (T-7a)",
        lambda: embocadura_del_punto(esviaje_grados=punto.esviaje_grados,
                                     familia=punto.familia,
                                     id_punto=punto.id))
    if informe.embocadura is None:
        return False
    if punto.familia is not Familia.C:
        return True
    # --- generalizar-opciones-obra --- Si el marco de la obra no va a usar
    # la carta y el ke de los criterios del proyecto -- la obra declara su
    # embocadura o la busqueda le asigna una a cada alternativa --, no se
    # juzga aqui su coherencia: la de la carta de la alternativa adoptada la
    # comprueba `_seguir_la_alternativa` despues de MD. La carta de cajon
    # declarada por punto (VE-7) si usa los criterios, y se sigue juzgando.
    opciones = punto.opciones
    if not opciones.carta_cajon_declarada and (
            opciones.embocadura is not None or busqueda_activa()):
        return True
    antes = len(informe.bloqueos)
    informe.coherencia_embocadura = _etapa(
        informe.bloqueos, FASE_DISENO,
        "coherencia de la embocadura del marco con el cabezal (T-7a)",
        lambda: verificar_coherencia_embocadura_cajon(
            informe.embocadura, id_punto=punto.id))
    # --- VE-7 (lote A, A2) --- el paso 9.0.0 dice que la embocadura del
    # marco es la DECLARADA POR PUNTO, y cual.
    if (informe.coherencia_embocadura is not None
            and informe.embocadura_cajon_del_punto is not None):
        informe.coherencia_embocadura += (
            "; " + NOTA_EMBOCADURA_DECLARADA_POR_PUNTO)
    # `_etapa` devuelve None TAMBIEN cuando no habia nada que comprobar; lo
    # que separa el bloqueo es que haya dejado uno.
    return len(informe.bloqueos) == antes


def etapa_de_estabilidad(extremo: str, condicion: str) -> str:
    """--- T-7b --- El rotulo de la etapa de estabilidad de un cabezal."""
    return (f"estabilidad E1-E3 del cabezal de {extremo}, condicion "
            f"{condicion} (T-7b)")


# --- VE-3.5 --- El rotulo de la etapa del dimensionamiento de la zapata: un
# `Bloqueo` con esta etapa dice que el dimensionamiento no corrio (su
# criterio sin valor) y que la geometria verificada es la de la regla. No
# dice «estabilidad»: no es una etapa de estabilidad, y los consumidores que
# buscan las etapas de estabilidad bloqueadas por ese texto no la cuentan.
ETAPA_DIMENSIONAMIENTO_CABEZAL = ("dimensionamiento de la zapata de los "
                                  "cabezales (VE-3.5)")
ETAPA_DIMENSIONAMIENTO_PERALTE = ("dimensionamiento del peralte de la zapata "
                                  "de los cabezales por su armado (VE-3.9)")
ETAPA_DIMENSIONAMIENTO_PANTALLA = ("dimensionamiento de la pantalla de los "
                                   "cabezales por su armado (VE-3.14)")
# --- VE-7 (ficha VE7-01) --- el de la zapata de los aleros: tampoco dice
# «estabilidad», por la misma razon.
ETAPA_DIMENSIONAMIENTO_ZAPATA_ALEROS = ("dimensionamiento de la zapata de "
                                        "los aleros (VE-7)")
ETAPA_DIMENSIONAMIENTO_PERALTE_ALEROS = ("dimensionamiento del peralte de la "
                                         "zapata de los aleros por su armado "
                                         "(VE-7)")


def etapa_de_estabilidad_del_alero(extremo: str, condicion: str,
                                   fraccion: float = 0) -> str:
    """--- VE-7 --- El rotulo de la etapa de estabilidad de los aleros de
    un cabezal, como muro, en la franja a la `fraccion` de su longitud."""
    return (f"estabilidad E1-E3 de los aleros del cabezal de {extremo} como "
            f"muro, franja a {fraccion:g}·L, condicion {condicion} (VE-7)")


def _estabilidades(informe: InformePunto, entornos, bloqueos) -> list:
    """
    La estabilidad de cada cabezal en cada condicion, una etapa por cabezal
    y por condicion, con lo que no se pueda evaluar en `bloqueos`.
    """
    estabilidades = []
    for entorno in entornos:
        for condicion in CONDICIONES_DE_ESTABILIDAD:
            resultado = _etapa(
                bloqueos, FASE_CABEZAL,
                etapa_de_estabilidad(entorno.extremo, condicion.value),
                lambda e=entorno, c=condicion: ensamble_estabilidad(e, c))
            if resultado is not None:
                estabilidades.append(resultado)
                # --- VE-5 fixve4 --- una fila E4/E5 declarada que su
                # criterio sin valor no deja decidir es un `Bloqueo` del
                # punto (CriterioPendienteError), sin tumbar E1 a E3.
                for codigo, clave in resultado.pendientes_por_criterio:
                    _etapa(bloqueos, FASE_CABEZAL,
                           etapa_de_global_declarada(entorno.extremo, codigo,
                                                     condicion.value),
                           lambda k=clave: ca.valor(k))
    return estabilidades


def etapa_de_global_declarada(extremo: str, codigo: str,
                              condicion: str) -> str:
    """--- VE-5 fixve4 --- El rotulo del contraste del FS declarado de E4 o
    E5 que espera un criterio (sin la palabra de las etapas E1-E3)."""
    return (f"contraste del FS declarado de {codigo} del cabezal de "
            f"{extremo}, condicion {condicion} (VE-4a)")


def _sin_cabezal_cortado_al_talud(id_punto: str) -> None:
    """--- generalizar-opciones-obra --- Ver `_fase_9`."""
    raise MetodoNoEvaluableError(
        "cabezal del extremo cortado al talud", id_punto=id_punto,
        procedimiento="el revestimiento del talud alrededor de la boca "
                      "biselada (HDS-5, Figura 5.20, «Slope paving around a "
                      "mitered inlet»), en los planos del expediente",
        motivo="la embocadura de la alternativa es el extremo cortado al "
               "talud (mitered): no lleva muro de cabecera, que es lo que la "
               "Fase 9 dimensiona",
        rotulo=MOTIVO_METODO_NO_EVALUABLE_CABEZAL)


def _fase_9(informe: InformePunto,
            externos: Optional[DatosExternos] = None) -> None:
    """
    La Fase 9 del PUNTO: los dos cabezales (`_fase_9_cabezales`) y, desde
    el paso 4, la caja de entrada si la obra la declara (`_fase_9_caja`),
    que corre con el cabezal que haya quedado, sea cual sea la etapa en que
    se detuvo la estabilidad o el armado.
    """
    _fase_9_cabezales(informe, externos)
    _fase_9_caja(informe)


ETAPA_CAJA_ENTRADA = "estructura de la caja de entrada (paso 4)"


def _fase_9_caja(informe: InformePunto) -> None:
    """
    --- paso 4 --- La estructura de la caja de entrada
    (`M9.disenar_caja_entrada`), con el fondo en la cota de entrada de 7.B.
    Viaja dentro del cabezal (`CabezalDelPunto.caja_entrada`): sus
    verificaciones, pasos y avisos se suman a los suyos, que es por donde la
    memoria, el JSON y los conteos ya los leen. Sin caja, nada; con caja y
    sin cabezal (la Fase 9 se detuvo antes: su bloqueo dice por que), la
    caja no se diseña y lo dice su propio bloqueo.
    """
    caja = informe.punto_de_calculo.opciones.caja_entrada
    if caja is None:
        return
    c, g = informe.cabezal, informe.geometria
    if c is None or g is None:
        _etapa(informe.bloqueos, FASE_CABEZAL, ETAPA_CAJA_ENTRADA,
               lambda: _caja_sin_cabezal(informe.punto.id))
        return
    seccion = informe.resultado.seccion
    diseno = _etapa(
        informe.bloqueos, FASE_CABEZAL, ETAPA_CAJA_ENTRADA,
        lambda: disenar_caja_entrada(
            punto=informe.punto_de_calculo, caja=caja,
            cota_fondo=g.cota_entrada.valor,
            ancho_conducto_m=ancho_del_conducto_en_la_caja(informe.resultado),
            alto_conducto_m=seccion.altura))
    if diseno is None:
        return
    informe.cabezal = replace(
        c, caja_entrada=diseno,
        verificaciones=c.verificaciones + diseno.verificaciones,
        pasos=c.pasos + diseno.pasos,
        avisos=c.avisos + tuple(a for a in diseno.avisos
                                if a not in c.avisos))


def _caja_sin_cabezal(id_punto: str) -> None:
    """--- paso 4 --- Ver `_fase_9_caja`."""
    raise MetodoNoEvaluableError(
        "estructura de la caja de entrada", id_punto=id_punto,
        procedimiento="cerrar antes la Fase 9 del punto (su bloqueo dice que "
                      "falta)",
        motivo="la caja viaja con el cabezal del punto (sus verificaciones, "
               "su memoria y su metrado), y la Fase 9 no dejo cabezal",
        rotulo=MOTIVO_METODO_NO_EVALUABLE_CABEZAL)


def _fase_9_cabezales(informe: InformePunto,
                      externos: Optional[DatosExternos] = None) -> None:
    """
    --- T-7a --- La Fase 9 del PUNTO: los dos cabezales con sus aleros y su
    losa, las verificaciones de compatibilidad CB1-CB5 y la longitud entre
    cabezales (`M9.cabezal_del_punto`). Corre solo a expediente, solo si el
    punto se dimensiono y solo si 7.B dio sus cotas: sin seccion ni cotas no
    hay cabezal que proponer.

    --- T-7b --- Y LA ESTABILIDAD SI ESTA AQUI: detras de la geometria, una
    etapa por cabezal y por condicion (`M9.ensamble_estabilidad`, abajo).

    --- T-7c --- Y EL ARMADO TAMBIEN, detras de la estabilidad
    (`_fase_9_armado`): las secciones criticas de cada cabezal armadas con
    AASHTO LRFD Seccion 5 sobre las solicitaciones factoradas del ensamble,
    o la verificacion de la alternativa ciclopea si el cabezal es de
    gravedad.
    """
    if informe.geometria is None or informe.embocadura is None:
        return
    if informe.embocadura.tipo == EMBOCADURA_CORTADA_AL_TALUD:
        # --- generalizar-opciones-obra --- el extremo del tubo cortado al
        # talud (mitered) no lleva muro de cabecera: no hay cabezal que
        # dimensionar, y el revestimiento del talud alrededor de la boca no
        # lo dimensiona este programa.
        _etapa(informe.bloqueos, FASE_CABEZAL,
               "cabezal del extremo cortado al talud",
               lambda: _sin_cabezal_cortado_al_talud(informe.punto.id))
        return
    declarados = (None if externos is None else
                  externos.valor(informe.punto.id, CLAVE_CABEZAL_DECLARADO))
    # --- VE-6 (ficha T7B-11) --- la orientacion y la distancia del punto,
    # dentro de lo declarado de cada cabezal (M9 las lleva a su geometria).
    if externos is not None:
        declarados = fundir_sobrecarga_del_punto(
            declarados,
            orientacion=externos.valor(informe.punto.id,
                                       CLAVE_ORIENTACION_DEL_PUNTO),
            distancia=externos.valor(informe.punto.id,
                                     CLAVE_DISTANCIA_BORDE_DEL_PUNTO))
    # Si la Fase 6 no entrego la socavacion porque su etapa se BLOQUEO, el
    # aviso del desplante de salida lo dice con ese motivo y no con el de un
    # lecho que falta (correcciones de T-7a, H9).
    motivo = ""
    if informe.socavacion is None:
        bloqueo = next((b for b in informe.bloqueos
                        if b.etapa == ETAPA_SOCAVACION_SALIDA), None)
        motivo = ("la etapa de socavacion de la Fase 6 se detuvo: "
                  + bloqueo.mensaje if bloqueo is not None else "")
    informe.cabezal = _etapa(
        informe.bloqueos, FASE_CABEZAL,
        "geometria del cabezal por punto y aleros (T-7a)",
        lambda: cabezal_del_punto(
            punto=informe.punto_de_calculo, resultado=informe.resultado,
            geometria=informe.geometria, embocadura=informe.embocadura,
            socavacion=informe.socavacion, declarados=declarados,
            coherencia_embocadura=informe.coherencia_embocadura,
            motivo_sin_socavacion=motivo))
    if informe.cabezal is None:
        return
    # --- T-7b --- LA ESTABILIDAD DE CADA CABEZAL, en los dos marcos. Una
    # etapa por cabezal y por condicion (hasta cuatro): lo que una no puede
    # evaluar -- un criterio del EMS sin declarar, el freatico sin medir,
    # Mononobe-Okabe fuera de su dominio -- queda como `Bloqueo` del punto
    # con su motivo y las demas siguen. Ningun punto sale de la Fase 9 con
    # E1 a E3 calladas: o estan evaluadas, o hay un bloqueo que lo dice.
    suelo = (None if externos is None else
             externos.valor(informe.punto.id, CLAVE_SUELO_FUNDACION))
    # --- VE-4a --- el FS declarado de E4 y E5 del punto, si lo hay.
    global_declarada = (None if externos is None else externos.valor(
        informe.punto.id, CLAVE_ESTABILIDAD_GLOBAL_DECLARADA))
    # --- E4/E5 por desempeño (2026-12-09) --- y si la licuacion del punto
    # se trata por desempeño, con o sin su firma: lo leen E4L y E5L.
    if global_declarada is not None:
        aceptada = (
            LICUACION_ACEPTADA if ML.riesgo_aceptado_de_licuefaccion(
                informe.licuefaccion, informe.licuefaccion_declarada)
            else LICUACION_SIN_FIRMA if (
                ML.es_desempeno(informe.licuefaccion_declarada)
                and ML.condicion_de_licuefaccion(
                    informe.licuefaccion, informe.licuefaccion_declarada))
            else None)
        global_declarada = {
            extremo: (dict(d, **{CAMPO_LICUACION_ACEPTADA: aceptada})
                      if d else d)
            for extremo, d in global_declarada.items()}
    # --- VE-7 (lote A, A5) --- el empuje sismico declarado, si lo hay.
    empuje = (None if externos is None else externos.valor(
        informe.punto.id, CLAVE_EMPUJE_SISMICO_DECLARADO))
    # --- VE-7 (lote A, A6) --- el talud de delante del punto, si lo hay.
    talud = (None if externos is None else externos.valor(
        informe.punto.id, CLAVE_TALUD_DELANTE_DEL_PUNTO))
    entornos = _etapa(
        informe.bloqueos, FASE_CABEZAL,
        "datos de la estabilidad del cabezal (T-7b)",
        lambda: datos_del_cabezal_del_punto(
            punto=informe.punto_de_calculo, cabezal=informe.cabezal,
            geometria=informe.geometria, socavacion=informe.socavacion,
            suelo_del_punto=suelo, resultado=informe.resultado,
            estabilidad_global=global_declarada, empuje_sismico=empuje,
            talud_delante=talud))
    if entornos is None:
        return
    # --- VE-3.5 --- LA GEOMETRIA DE LA REGLA SE EVALUA PRIMERO, y lo que no
    # pueda evaluar se guarda aparte: si el dimensionamiento cambia la
    # zapata, la geometria FINAL se vuelve a evaluar por esta misma via y
    # sus bloqueos son los que cuentan, no los de la partida.
    de_la_regla, del_dimensionado = [], []
    estabilidades = _estabilidades(informe, entornos, de_la_regla)
    dimensionado = _etapa(
        del_dimensionado, FASE_CABEZAL, ETAPA_DIMENSIONAMIENTO_CABEZAL,
        lambda: dimensionar_zapata_por_estabilidad(
            punto=informe.punto_de_calculo, resultado=informe.resultado,
            geometria=informe.geometria, embocadura=informe.embocadura,
            cabezal=informe.cabezal, estabilidades=estabilidades,
            socavacion=informe.socavacion, declarados=declarados,
            coherencia_embocadura=informe.coherencia_embocadura,
            motivo_sin_socavacion=motivo, suelo_del_punto=suelo,
            empuje_sismico=empuje, talud_delante=talud))
    # Los bloqueos de la estabilidad que CUENTAN son los de la geometria
    # final: si el dimensionamiento la cambia, la final se evalua de nuevo y
    # los de la partida se descartan.
    de_la_final = de_la_regla
    if dimensionado is not None and dimensionado.anchos:
        informe.cabezal = dimensionado.cabezal
        entornos = _etapa(
            informe.bloqueos, FASE_CABEZAL,
            "datos de la estabilidad del cabezal (T-7b)",
            lambda: datos_del_cabezal_del_punto(
                punto=informe.punto_de_calculo, cabezal=informe.cabezal,
                geometria=informe.geometria, socavacion=informe.socavacion,
                suelo_del_punto=suelo, resultado=informe.resultado,
            estabilidad_global=global_declarada, empuje_sismico=empuje,
            talud_delante=talud))
        if entornos is None:
            informe.bloqueos.extend(del_dimensionado)
            return
        de_la_final = []
        estabilidades = _estabilidades(informe, entornos, de_la_final)
    # --- VE-3.9 --- EL PERALTE DE LA ZAPATA, POR SU ARMADO, detras del
    # ancho: si la punta o el talon no se pueden armar con el peralte de la
    # regla, crece con el mismo paso y la estabilidad se re-verifica con
    # cada peralte (el ancho puede volver a crecer). No corre si el ancho se
    # detuvo por el criterio sin valor: el mismo vacio ya esta bloqueado.
    del_peralte = []
    vacio = any(b.tipo is TipoDeBloqueo.CRITERIO_PENDIENTE
                and b.criterio == CRITERIO_DIMENSIONAMIENTO_ZAPATA
                for b in del_dimensionado)
    peralte = None if vacio else _etapa(
        del_peralte, FASE_CABEZAL, ETAPA_DIMENSIONAMIENTO_PERALTE,
        lambda: dimensionar_peralte_por_armado(
            punto=informe.punto_de_calculo, resultado=informe.resultado,
            geometria=informe.geometria, embocadura=informe.embocadura,
            cabezal=informe.cabezal, socavacion=informe.socavacion,
            declarados=declarados,
            coherencia_embocadura=informe.coherencia_embocadura,
            motivo_sin_socavacion=motivo, suelo_del_punto=suelo,
            empuje_sismico=empuje, talud_delante=talud,
            anchos=None if dimensionado is None else dimensionado.anchos,
            puntas=None if dimensionado is None else dimensionado.puntas,
            no_factibles=(() if dimensionado is None
                          else dimensionado.no_factibles)))
    if peralte is not None and peralte.espesores:
        informe.cabezal = peralte.cabezal
        entornos = _etapa(
            informe.bloqueos, FASE_CABEZAL,
            "datos de la estabilidad del cabezal (T-7b)",
            lambda: datos_del_cabezal_del_punto(
                punto=informe.punto_de_calculo, cabezal=informe.cabezal,
                geometria=informe.geometria, socavacion=informe.socavacion,
                suelo_del_punto=suelo, resultado=informe.resultado,
            estabilidad_global=global_declarada, empuje_sismico=empuje,
            talud_delante=talud))
        if entornos is None:
            informe.bloqueos.extend(del_dimensionado + del_peralte)
            return
        de_la_final = []
        estabilidades = _estabilidades(informe, entornos, de_la_final)
    # --- VE-3.14 --- LA PANTALLA (Y LOS ALEROS), POR SU ARMADO, detras del
    # peralte: si su armado no cumple con el espesor de la regla, el espesor
    # crece con el mismo paso; la zapata crece lo mismo y la estabilidad y el
    # armado de la zapata se re-verifican con cada espesor.
    del_pantalla = []
    anchos_finales = (peralte.anchos if peralte is not None
                      and peralte.anchos else
                      None if dimensionado is None else dimensionado.anchos)
    pantalla = None if vacio else _etapa(
        del_pantalla, FASE_CABEZAL, ETAPA_DIMENSIONAMIENTO_PANTALLA,
        lambda: dimensionar_pantalla_por_armado(
            punto=informe.punto_de_calculo, resultado=informe.resultado,
            geometria=informe.geometria, embocadura=informe.embocadura,
            cabezal=informe.cabezal, socavacion=informe.socavacion,
            declarados=declarados,
            coherencia_embocadura=informe.coherencia_embocadura,
            motivo_sin_socavacion=motivo, suelo_del_punto=suelo,
            empuje_sismico=empuje, talud_delante=talud,
            anchos=anchos_finales,
            puntas=(peralte.puntas if peralte is not None
                    else None if dimensionado is None
                    else dimensionado.puntas),
            espesores_zapata=None if peralte is None else peralte.espesores))
    if pantalla is not None and (pantalla.espesores
                                 or pantalla.espesores_aleros):
        informe.cabezal = pantalla.cabezal
        entornos = _etapa(
            informe.bloqueos, FASE_CABEZAL,
            "datos de la estabilidad del cabezal (T-7b)",
            lambda: datos_del_cabezal_del_punto(
                punto=informe.punto_de_calculo, cabezal=informe.cabezal,
                geometria=informe.geometria, socavacion=informe.socavacion,
                suelo_del_punto=suelo, resultado=informe.resultado,
            estabilidad_global=global_declarada, empuje_sismico=empuje,
            talud_delante=talud))
        if entornos is None:
            informe.bloqueos.extend(del_dimensionado + del_peralte
                                    + del_pantalla)
            return
        de_la_final = []
        estabilidades = _estabilidades(informe, entornos, de_la_final)
    informe.bloqueos.extend(de_la_final + del_dimensionado + del_peralte
                            + del_pantalla)
    # La traza de los tres dimensionamientos, sobre la geometria FINAL (que
    # `cabezal_del_punto` construye de nuevo y sin ella): primero el ancho,
    # despues el peralte, que reemplaza los pasos del ancho que la
    # re-verificacion de la estabilidad volvio a dimensionar, y la pantalla.
    if dimensionado is not None:
        informe.cabezal = incorporar_dimensionado(informe.cabezal,
                                                  dimensionado)
    if peralte is not None:
        informe.cabezal = incorporar_peralte(informe.cabezal, peralte)
    if pantalla is not None:
        informe.cabezal = incorporar_pantalla(informe.cabezal, pantalla)
    # --- VE-3.14 (H-3) --- un ancho dimensionado sin una condicion de
    # estabilidad no se rotula «dimensionada por estabilidad».
    informe.cabezal = rotular_estabilidad_incompleta(informe.cabezal,
                                                     estabilidades)
    # --- aud2 M-04 --- con suelo que licua y una mitigacion que nadie
    # verifica, las filas sismicas E1 a E3 quedan condicionadas a ella; por
    # desempeño, rotuladas como la configuracion NO licuada de 10.5.4.2.
    estabilidades = tuple(_marcar_por_licuefaccion(informe, e)
                          for e in estabilidades)
    informe.cabezal = integrar_estabilidad(informe.cabezal, estabilidades)
    entornos, verificados = _fase_9_aleros(informe, entornos, declarados,
                                           vacio)
    _fase_9_losa_arriostrante(informe, entornos)
    _fase_9_armado(informe, entornos, verificados)


def _fase_9_losa_arriostrante(informe: InformePunto, entornos) -> None:
    """
    --- cierre de E4/E5 (D1) --- Las filas LA1 y LA2 de los cabezales cuya
    losa arriostra los aleros (`M9.filas_de_la_losa_arriostrante`), con las
    franjas de los aleros ya evaluadas. Se suman al cabezal, que es por donde
    la memoria, el JSON y los conteos las leen. Lo que no se pueda evaluar
    queda como `Bloqueo` del punto.
    """
    if not any(e.arriostre is not None for e in entornos):
        return
    portico = getattr(informe.estructural, "portico", None)
    A_s = acero_longitudinal_del_marco(portico)
    for entorno in entornos:
        if entorno.arriostre is None:
            continue
        filas = _etapa(
            informe.bloqueos, FASE_CABEZAL,
            f"losa arriostrante del cabezal de {entorno.extremo}",
            lambda e=entorno: filas_de_la_losa_arriostrante(
                e, informe.cabezal, A_s_longitudinal_mm2=A_s,
                fy_mpa=None if portico is None else portico.fy_mpa))
        if filas is None:
            continue
        c = informe.cabezal
        informe.cabezal = replace(
            c, verificaciones=c.verificaciones + filas.verificaciones,
            pasos=c.pasos + filas.pasos,
            avisos=c.avisos + tuple(a for a in filas.avisos
                                    if a not in c.avisos))


def _marcar_por_licuefaccion(informe: InformePunto, estabilidad):
    """
    --- auditoria Fable 09/12 (M-7) --- La estabilidad de un muro del punto
    (el cabezal o una franja de sus aleros) con la marca que le toca si su
    suelo licua (`ML.marca_de_las_filas_sismicas`). Los aleros usan el mismo
    suelo sin degradar que el cabezal, y hasta aqui salian sin marcar.
    """
    marca = ML.marca_de_las_filas_sismicas(informe.licuefaccion,
                                           informe.licuefaccion_declarada)
    if marca is None:
        return estabilidad
    texto, no_licuada = marca
    return condicionar_por_licuefaccion(
        estabilidad, texto, configuracion_no_licuada=no_licuada)


def _fase_9_aleros(informe: InformePunto, entornos, declarados,
                   vacio: bool):
    """
    --- VE-7 (ficha VE7-01, cierre de T7C-04; dictamen Fable) --- LOS
    ALEROS COMO MUROS, con la geometria FINAL del cabezal (los aleros no
    entran en su estabilidad ni en su armado, de modo que van despues de
    los tres dimensionamientos). Por cada cabezal con aleros:

      1. la zapata de los aleros se dimensiona por estabilidad si alguna de
         sus franjas no cumple (`M9.dimensionar_zapata_del_alero`) y, en el
         de voladizo, su peralte por el armado del talon
         (`M9.dimensionar_peralte_del_alero`). Lo declarado PROPIO
         (`ancho_zapata_aleros_m`, `espesor_zapata_aleros_m`) gana y no se
         itera; lo declarado del cabezal es solo el punto de partida, y si
         el alero lo supera se avisa. Con el criterio del paso sin valor no
         corre: el mismo vacio ya esta bloqueado;
      2. cada franja con fuste se verifica en las dos condiciones, una etapa
         por cabezal, condicion y franja (`M9.estabilidad_del_alero`); en el
         de gravedad, ademas su cuerpo ciclopeo, una etapa por franja
         (`M9.verificacion_ciclopea_del_alero`). Lo que no se pueda evaluar
         queda como `Bloqueo` del punto.

    Devuelve los entornos con la zapata de los aleros final (los que el
    armado recibe) y, por extremo, si los aleros quedaron verificados en
    todas sus franjas y las dos condiciones (el armado avisa si no).
    """
    declarados = declarados or {}
    nuevos, dimensionados, peraltes, estabilidades = [], [], [], []
    ciclopeos, pasos_franjas, avisos = [], [], []
    verificados = {}
    for entorno in entornos:
        if not alero_verificable_como_muro(entorno):
            nuevos.append(entorno)
            continue
        ext = entorno.extremo
        propias = declarados.get(ext) or {}
        dim = None if vacio else _etapa(
            informe.bloqueos, FASE_CABEZAL,
            ETAPA_DIMENSIONAMIENTO_ZAPATA_ALEROS,
            lambda e=entorno, d=CAMPO_ANCHO_ZAPATA_ALEROS in propias:
            dimensionar_zapata_del_alero(e, declarado=d))
        if dim is not None:
            if ("ancho_zapata_m" in propias and dim.ancho
                    > propias["ancho_zapata_m"] + TOL_UMBRAL_NORMATIVO):
                avisos.append(
                    f"Aleros del cabezal de {ext} de {informe.punto.id}: la "
                    f"zapata de los aleros (B = {dim.ancho:.3f} m) es mayor "
                    "que la declarada del cabezal; para fijarla, "
                    f"`{CAMPO_ANCHO_ZAPATA_ALEROS}`")
            dimensionados.append(dim)
            entorno = entorno_con_zapata_de_alero(
                entorno, ancho_zapata=dim.ancho)
        peralte = None if vacio else _etapa(
            informe.bloqueos, FASE_CABEZAL,
            ETAPA_DIMENSIONAMIENTO_PERALTE_ALEROS,
            lambda e=entorno, d=CAMPO_ESPESOR_ZAPATA_ALEROS in propias:
            dimensionar_peralte_del_alero(e, declarado=d))
        if peralte is not None:
            if ("espesor_zapata_m" in propias and peralte.espesor
                    > propias["espesor_zapata_m"] + TOL_UMBRAL_NORMATIVO):
                avisos.append(
                    f"Aleros del cabezal de {ext} de {informe.punto.id}: la "
                    f"zapata de los aleros (e = {peralte.espesor:.3f} m) es "
                    "mas gruesa que la declarada del cabezal; para fijarla, "
                    f"`{CAMPO_ESPESOR_ZAPATA_ALEROS}`")
            peraltes.append(peralte)
            entorno = entorno_con_zapata_de_alero(
                entorno, espesor_zapata=peralte.espesor)
        pasos_franjas.append(paso_de_las_franjas_del_alero(entorno))
        fracciones = fracciones_del_alero(entorno)[0]
        evaluadas = 0
        for fraccion in fracciones:
            for condicion in CONDICIONES_DE_ESTABILIDAD:
                resultado = _etapa(
                    informe.bloqueos, FASE_CABEZAL,
                    etapa_de_estabilidad_del_alero(ext, condicion.value,
                                                   fraccion),
                    lambda e=entorno, c=condicion, f=fraccion:
                    estabilidad_del_alero(e, c, f))
                if resultado is not None:
                    # --- auditoria Fable 09/12 (M-7) --- tambien el alero.
                    estabilidades.append(
                        _marcar_por_licuefaccion(informe, resultado))
                    evaluadas += 1
            if entorno.geometria.tipo == TIPO_GRAVEDAD:
                cuerpo = _etapa(
                    informe.bloqueos, FASE_CABEZAL,
                    etapa_de_armado(ext, f"cuerpo ciclopeo de los aleros, "
                                         f"franja a {fraccion:g}·L"),
                    lambda e=entorno, f=fraccion:
                    verificacion_ciclopea_del_alero(e, f))
                if cuerpo is not None:
                    ciclopeos.append(cuerpo)
        verificados[ext] = evaluadas == (len(fracciones)
                                         * len(CONDICIONES_DE_ESTABILIDAD))
        nuevos.append(entorno)
    if estabilidades or dimensionados or peraltes or pasos_franjas:
        informe.cabezal = integrar_estabilidad_de_aleros(
            informe.cabezal, estabilidades, dimensionados, peraltes,
            ciclopeos=ciclopeos, pasos_de_franjas=pasos_franjas,
            avisos=avisos)
        geometrias = {g.extremo: g for g in informe.cabezal.geometrias}
        nuevos = [replace(e, geometria=geometrias[e.extremo])
                  for e in nuevos]
    return tuple(nuevos), verificados


ETAPA_REFINAMIENTO_LONGITUD = ("control de salida con la longitud entre "
                               "cabezales (VE-6)")
# --- VE-7 (lote A, A9) --- la clave que el remedio del bloqueo nombra.
CLAVE_LONGITUD_FINAL = "longitud_m"


def _fase_9_refinamiento(informe: InformePunto,
                         externos: Optional[DatosExternos] = None) -> None:
    """
    --- VE-6 (item 22 del censo; fichas T6-01 y T7A-06) --- LA PASADA DE
    REFINAMIENTO: con la longitud entre cabezales que la Fase 9 cerro
    (`CabezalDelPunto.longitud_entre_cabezales`), el control de la seccion
    adoptada se rehace una vez (`M4.refinar_con_longitud_entre_cabezales`)
    con el TW que la Sec. 1.3 da con la cota de salida de esa longitud
    (`_tw_de_la_seccion_1_3`, la MISMA via del diseño). El paso 9.0.6 y, si
    la carga sube o el control cambia, el aviso, se agregan al cabezal del
    punto: la memoria y `avisos()` ya los leen de ahi.

    No corre sin cabezal, sin longitud entre cabezales (longitud declarada o
    terraplen simetrico: el paso 9.0.5 dice por que) o sin diseño aceptado.
    Si el TW o el control no se pueden rehacer, NO bloquea el punto -- el
    diseño ya esta verificado con la longitud aproximada --: lo avisa con el
    motivo.
    """
    cabezal = informe.cabezal
    if (externos is None or cabezal is None
            or cabezal.longitud_entre_cabezales is None
            or not informe.dimensionado or informe.longitud is None):
        return
    resultado = informe.resultado
    diseno = resultado.resultado_hidraulico
    L_cab = cabezal.longitud_entre_cabezales
    try:
        tw = _tw_de_la_seccion_1_3(informe, externos,
                                   L_cab, S=diseno.S)
        refinado = M4.refinar_con_longitud_entre_cabezales(
            seccion=resultado.seccion, material=resultado.material,
            diseno=diseno, L_diseno=informe.longitud.valor,
            L_cabezales=L_cab, TW_cabezales=tw.valor,
            id_punto=informe.punto.id)
    except ErrorProyecto as exc:
        informe.cabezal = replace(cabezal, avisos=cabezal.avisos + (
            f"Longitud entre cabezales de {informe.punto.id}: el control de "
            f"salida no se pudo rehacer con L_cab = {L_cab:.3f} m "
            f"({type(exc).__name__}: {exc}); el diseño queda con la "
            "longitud aproximada de 7.B (fichas T6-01 y T7A-06)",))
        return
    no_se_cumplirian = _lo_que_no_se_cumpliria(informe, refinado)
    if no_se_cumplirian:
        refinado = refinado._replace(aviso=(
            (refinado.aviso or (
                f"Longitud entre cabezales de {informe.punto.id}: con L_cab "
                f"= {L_cab:.3f} m la hidraulica de la seccion adoptada "
                "cambia (el diseño corrio con la longitud aproximada de 7.B "
                "y NO se sustituye)"))
            + ". " + "; ".join(no_se_cumplirian)
            + f": el expediente queda bloqueado hasta declarar "
              f"`{CLAVE_LONGITUD_FINAL}` (VE7A-09)"))
    informe.refinamiento_longitud = refinado
    if no_se_cumplirian:
        # --- VE-7 (lote A, A9; triaje VE-7 de Fable, ficha VE6-22) --- lo
        # que dejaria de cumplirse con la longitud entre cabezales no se
        # queda en un aviso: el expediente no cierra hasta que el punto
        # declare la longitud final (HDS-5 3.3.5, «should be close»), y el
        # remedio es el mismo que el aviso nombra.
        informe.bloqueos.append(Bloqueo(
            fase=FASE_CABEZAL, etapa=ETAPA_REFINAMIENTO_LONGITUD,
            tipo=TipoDeBloqueo.DATO_FALTANTE, campo=CLAVE_LONGITUD_FINAL,
            mensaje=(f"{informe.punto.id}: con la longitud entre cabezales "
                     f"L_cab = {L_cab:.3f} m " + "; ".join(no_se_cumplirian)
                     + f". Remedio: declarar `{CLAVE_LONGITUD_FINAL}` = "
                       f"{L_cab:.3f} m en el punto (--datos-externos): gana "
                       "y el punto se verifica entero con ella (ficha "
                       "VE7A-09)")))
    informe.cabezal = replace(
        cabezal, pasos=cabezal.pasos + (refinado.paso,),
        avisos=cabezal.avisos + ((refinado.aviso,) if refinado.aviso
                                 else ()))


def _lo_que_no_se_cumpliria(informe: InformePunto,
                            refinado: Any) -> List[str]:
    """
    --- dictamen Fable (2026-11-20, cambio 1 A) --- Que verificaciones del
    diseño dejarian de cumplirse con la longitud entre cabezales, dicho en
    frases para el aviso:

      * V4 juzga una COTA (entrada + HW) contra la subrasante menos el
        resguardo: su margen, admisible - obtenido, esta en metros, y la
        carga refinada lo consume entero con Δ = HW(L_cab) - HW(L). Se
        compara Δ con ese margen, ya calculado por la Fase 5.
      * V1 juzga el TIRANTE en el barril (y/D), no el HW: comparar Δ con su
        margen mezclaria dimensiones. Se re-evalua V1 (`M5.v1_borde_libre`)
        con la hidraulica refinada (`RefinamientoLongitud.
        resultado_cabezales`), que trae el TW de la longitud entre cabezales.

    Solo cuenta lo que el diseño CUMPLIA. Ninguna de las dos sustituye a la
    verificacion del diseño: alimentan el aviso y, desde VE-7 (ficha
    VE7A-09, dictamen Fable), el `Bloqueo` de la Fase 9 que
    `_fase_9_refinamiento` levanta con ellas.
    """
    resultado = informe.resultado
    diseno = {v.codigo: v for v in resultado.verificaciones}
    frases: List[str] = []
    v4 = diseno.get("V4")
    hidraulica = getattr(refinado, "resultado_cabezales", None)
    if v4 is not None and v4.cumple:
        margen = v4.valor_admisible - v4.valor_obtenido
        delta = refinado.HW_cabezales_m - refinado.HW_diseno_m
        if hidraulica is not None and \
                informe.punto_de_calculo.opciones.caja_entrada is not None:
            # --- caja de entrada (paso 4) --- V4 mide la carga del
            # resguardo (`M5.hw_del_resguardo`): con la caja libre la carga
            # del conducto no la mueve, y con la ahogada la sube lo mismo.
            punto = informe.punto_de_calculo
            delta = (M5.hw_del_resguardo(punto=punto, resultado=hidraulica)
                     - M5.hw_del_resguardo(
                         punto=punto, resultado=resultado.resultado_hidraulico))
        if delta > margen + TOL_UMBRAL_NORMATIVO:
            frases.append(
                f"V4 NO se cumpliria con la longitud entre cabezales: la "
                f"carga sube {delta:.3f} m y el margen del diseño frente a "
                f"la subrasante menos el resguardo es {margen:.3f} m")
    v1 = diseno.get("V1")
    if v1 is not None and v1.cumple and hidraulica is not None:
        try:
            v1_cab = M5.v1_borde_libre(
                D=resultado.seccion.altura, material=resultado.material,
                punto=informe.punto_de_calculo, resultado=hidraulica)
        except ErrorProyecto:
            v1_cab = None
        if v1_cab is not None and not v1_cab.cumple:
            frases.append(
                f"V1 NO se cumpliria con la longitud entre cabezales: y/D = "
                f"{v1_cab.valor_obtenido:.3f} frente a "
                f"{v1_cab.valor_admisible:.3f} admisible")
    return frases


def etapa_de_armado(extremo: str, que: str) -> str:
    """--- T-7c --- El rotulo de una etapa del armado de un cabezal."""
    return f"armado del cabezal de {extremo}: {que} (T-7c)"


def _fase_9_armado(informe: InformePunto, entornos,
                   aleros_verificados: Optional[dict] = None) -> None:
    """
    --- T-7c --- EL ARMADO DE CADA CABEZAL (o la verificacion de su
    alternativa ciclopea), detras de la estabilidad y con la geometria FINAL
    que dejaron los tres dimensionamientos de `_fase_9` (VE-3.14, H-11 de
    los ensayos de diseño del cabezal: este texto decia «no se itera
    ninguna dimension», y desde VE-3.5 el ancho se itera por la
    estabilidad, desde VE-3.9 el peralte por el armado de la zapata y desde
    VE-3.14 la pantalla por el armado de la pantalla y de los aleros). AQUI
    no se itera nada mas: se arma esa geometria, pase o no el cabezal sus
    filas E1 a E3 (el aviso del armado lo dice). Por cabezal:

      voladizo armado   una etapa por las solicitaciones de resistencia,
                        una por elemento (pantalla, zapata, aleros) y una
                        por la tabla: lo que un elemento no pueda evaluar
                        -- el recubrimiento sin fila, un criterio sin valor
                        (el cortante fuera del simplificado ya no: desde
                        VE-3.14 lo verifica el procedimiento general de
                        5.7.3.4.2) -- queda como `Bloqueo` del punto y los
                        demas siguen.
      gravedad ciclopeo una etapa: tracciones y material.

    Ningun punto sale de la Fase 9 con el armado callado: o esta, o hay un
    bloqueo que dice por que no.
    """
    armados = []
    for entorno in entornos:
        ext = entorno.extremo
        if entorno.geometria.tipo == TIPO_GRAVEDAD:
            ciclopeo = _etapa(
                informe.bloqueos, FASE_CABEZAL,
                etapa_de_armado(ext, "alternativa en concreto ciclopeo"),
                lambda e=entorno: verificar_cabezal_ciclopeo(e))
            if ciclopeo is not None:
                armados.append(ciclopeo)
            continue
        solicitaciones = _etapa(
            informe.bloqueos, FASE_CABEZAL,
            etapa_de_armado(ext, "solicitaciones de resistencia"),
            lambda e=entorno: solicitaciones_de_resistencia(e))
        if solicitaciones is None:
            continue
        piezas = []
        for elemento in ELEMENTOS_ARMADOS:
            seccion = _etapa(
                informe.bloqueos, FASE_CABEZAL,
                etapa_de_armado(ext, elemento),
                lambda e=entorno, x=elemento, s=solicitaciones:
                armar_elemento(e, x, s))
            piezas.extend(seccion or ())
        if not piezas:
            continue
        armado = _etapa(
            informe.bloqueos, FASE_CABEZAL,
            etapa_de_armado(ext, "tabla de armado"),
            lambda e=entorno, p=tuple(piezas), s=solicitaciones,
            v=(aleros_verificados or {}).get(ext, False):
            ensamblar_armado(e, p, s, alero_verificado=v))
        if armado is not None:
            armados.append(armado)
    informe.cabezal = integrar_armado(informe.cabezal, armados)


def _fase_6(informe: InformePunto,
            externos: Optional[DatosExternos] = None) -> None:
    """
    Proteccion de SALIDA y de ENTRADA (T-8). La de salida conserva Laushey,
    con la velocidad de SALIDA de HDS-5 3.1.6 que M4 emite (EXT-3; PC-04,
    EXT-M-01), y le añade el Froude, la velocidad admisible del terreno, el
    apron de HEC-14 y el filtro; la de entrada es nueva (INF-5.1.13). Los
    datos de SITIO que cada una pide --terreno del cauce, regimen del flujo,
    pasante del tamiz N.º 200-- salen de `externos` por punto; los que
    falten no detienen nada: M6 lo avisa. La socavacion va aparte, en
    `_fase_6_socavacion`, porque necesita la cota de salida de la Fase 7.

    Hasta EXT-3 entraba `V_erosion` -- la rama de n minimo del flujo uniforme,
    la estimacion ALTA -- por ser el lado conservador de una proteccion cuyo
    d50 crece con V^2. Y lo sigue siendo bajo control de ENTRADA, donde la
    velocidad de salida es la del tirante normal; pero bajo control de SALIDA
    la velocidad a la salida es Q entre el area al tirante min(D, max(TW,
    y_c)), y en pendiente suave con salida libre es MAYOR que la uniforme
    (1.508 vs 1.184 m/s en el caso del dictamen): la piedra salia chica. Quien
    decide cual de las dos es M4, que tiene el control gobernante delante, y
    la decision viaja en la procedencia de la `Magnitud`; esta fase la pasa
    tal cual.
    """
    resultado = informe.resultado.resultado_hidraulico
    if resultado.V_salida is None:
        # Fallo de PROGRAMA, no del expediente: M4 llena V_salida siempre. Un
        # ResultadoHidraulico sin ella no salio de `resolver_control`, y
        # rellenarla aqui con V_erosion seria el default silencioso que este
        # proyecto prohibe.
        raise ValueError(
            f"el resultado hidraulico de {informe.punto.id} no trae la "
            "velocidad de salida (ResultadoHidraulico.V_salida): la Fase 6 "
            "no elige una velocidad por su cuenta")
    id_punto = informe.punto.id
    dato = (lambda clave: None) if externos is None else \
        (lambda clave: externos.valor(id_punto, clave))
    lecho = dato(CLAVE_MATERIAL_LECHO)
    regimen = dato(CLAVE_REGIMEN_FLUJO)
    seccion = informe.resultado.seccion
    # --- enrocado-hec14 (2026-12-08) --- la solera del canal de salida
    # declarado: la poza de enrocado no se abre mas que ella (HEC-14 num.
    # 10.1.5, paso 3).
    canal_salida = dato(CLAVE_CANAL_SALIDA)
    # --- aud2 B-01 --- una piedra fuera de la Tabla 10.1 de HEC-14 ya no
    # es un aviso («la salida pide un disipador»): detiene la etapa como
    # metodo no evaluable, que cuenta para el cierre.
    informe.proteccion = _etapa(
        informe.bloqueos, FASE_PROTECCION, "d50, espesor y longitud",
        lambda: exigir_proteccion_dentro_de_la_tabla(proteccion_salida(
            V=resultado.V_salida, resultado=resultado, seccion=seccion,
            tipo_terreno=dato(CLAVE_TERRENO_RECEPTOR), regimen_flujo=regimen,
            pasa_200_pct=None if lecho is None else lecho.pasa_200_pct,
            # El indice de plasticidad solo cuenta para el filtro si el lecho
            # es COHESIVO (nota (5) b de la Tabla 511-06 de EG-2013).
            indice_plasticidad_lecho=(
                lecho.IP if lecho is not None
                and lecho.tipo == TIPO_LECHO_COHESIVO else None),
            tipo_lecho=None if lecho is None else lecho.tipo,
            # --- N3 --- la granulometria del lecho para el filtro granular.
            D85_lecho=None if lecho is None else lecho.D85_m,
            D15_lecho=None if lecho is None else lecho.D15_m,
            ancho_canal_salida=(None if canal_salida is None
                                else canal_salida.ancho_fondo_m),
            # --- aud3 M-9 ---
            TW_min=dato(CLAVE_TW_MINIMO)), id_punto))
    enrase = dato(CLAVE_ENRASE_ENROCADO)
    if enrase is not None and informe.proteccion is not None:
        informe.proteccion = replace(informe.proteccion, enrase=enrase)
    # --- T-7a --- LA EMBOCADURA DEL PUNTO, ya no la adoptada para todo el
    # proyecto (ficha T8-03): la resolvio `_fase_embocadura` antes del bucle
    # de MD, y un punto dimensionado la tiene siempre.
    informe.proteccion_entrada = _etapa(
        informe.bloqueos, FASE_PROTECCION, "proteccion de la entrada",
        lambda: proteccion_entrada(
            resultado=resultado, tipo_embocadura=informe.embocadura.tipo,
            tipo_terreno=dato(CLAVE_TERRENO_ENTRADA), regimen_flujo=regimen))
    # --- caja de entrada (paso 4) --- CAJA.CAIDA, una vez y sobre el diseño
    # adoptado, en los dos alcances: no acepta ni rechaza diametros (alargar
    # la caja la resuelve sin cambiar el conducto), y fuera de los limites de
    # HEC-14 detiene solo esta etapa.
    if informe.punto_de_calculo.opciones.caja_entrada is not None:
        informe.caida_caja = _etapa(
            informe.bloqueos, FASE_PROTECCION, ETAPA_CAIDA_CAJA,
            lambda: M5.verificar_caida_de_la_caja(
                punto=informe.punto_de_calculo, resultado=resultado))


# --- caja de entrada (paso 4) --- La etapa de CAJA.CAIDA (`_fase_6`).
ETAPA_CAIDA_CAJA = "caida de la lamina dentro de la caja de entrada (paso 4)"


# El nombre de la etapa de la socavacion a la salida: lo lee tambien
# `_fase_9` para decir por que el cabezal de salida quedo sin hoya.
ETAPA_SOCAVACION_SALIDA = "socavacion local a la salida"


def _fase_6_socavacion(informe: InformePunto,
                       externos: Optional[DatosExternos] = None) -> None:
    """
    --- T-8 --- La profundidad de socavacion a la salida para el desplante
    del cabezal: la declarada si el punto la trae, y la hoya de HEC-14 Cap. 5
    si declara el suelo del lecho. Corre DESPUES de la Fase 7, porque la
    altura del fondo de la salida sobre el lecho es la cota de salida de 7.B
    menos `cota_fondo_receptor`; si 7.B no la dio, M6 dice que falta.
    """
    resultado = informe.resultado.resultado_hidraulico
    id_punto = informe.punto.id
    dato = (lambda clave: None) if externos is None else \
        (lambda clave: externos.valor(id_punto, clave))
    geometria = informe.geometria
    caida = (None if geometria is None else
             geometria.cota_salida - informe.punto_de_calculo.cota_fondo_receptor)
    proteccion = informe.proteccion
    # --- aud3 --- en un paso de canal el receptor es el mismo canal: su
    # velocidad, con la seccion medida, contra la de salida (HEC-14 1.1).
    V_cauce = None
    if informe.punto.familia is Familia.C and resultado.TW_m:
        medida = dato(CLAVE_SECCION_RECEPTOR_MEDIDA)
        if medida is not None:
            V_cauce = velocidad_del_cauce(
                Q=resultado.Q, seccion=SeccionReceptor(**medida),
                y=resultado.TW_m)
    informe.socavacion = _etapa(
        informe.bloqueos, FASE_PROTECCION, ETAPA_SOCAVACION_SALIDA,
        lambda: socavacion_salida(
            resultado=resultado, seccion=informe.resultado.seccion,
            altura_caida_m=caida, material=dato(CLAVE_MATERIAL_LECHO),
            duracion_pico_min=dato(CLAVE_DURACION_PICO),
            declarada_m=dato(CLAVE_SOCAVACION_DECLARADA),
            longitud_proteccion_m=(None if proteccion is None
                                   else proteccion.longitud),
            proteccion_requerida=(None if proteccion is None
                                  else proteccion.requerida),
            cota_fondo_receptor=informe.punto_de_calculo.cota_fondo_receptor,
            cota_solera_salida=(None if geometria is None
                                else geometria.cota_salida),
            # --- VE-5 (lote m6) --- con la pendiente MAXIMA el desnivel del
            # cauce queda en la salida (ficha T6-02): la Fase 6 lo cierra con
            # la caida recta de HEC-14 Cap. 11.
            pendiente_maxima_gobierna=(
                informe.pendiente is not None
                and informe.pendiente.origen is OrigenPendiente.MAXIMA),
            velocidad_admisible=(None if proteccion is None
                                 else proteccion.velocidad_admisible),
            V_cauce=V_cauce))
    # --- aud3 M-1 --- la proteccion no mas corta que la hoya donde ninguna
    # pieza de HEC-14 dio su longitud.
    if informe.proteccion is not None:
        informe.proteccion = proteccion_hasta_la_hoya(informe.proteccion,
                                                      informe.socavacion)


def _fase_7(informe: InformePunto,
            externos: Optional[DatosExternos] = None) -> None:
    """
    7.B con la SECCION adoptada y la MISMA longitud que uso la Fase 4.

    --- T-3 --- En un paso de canal (Familia C) 7.B mide ademas el remanso
    aguas arriba del canal, y para eso necesita la seccion MEDIDA del canal:
    la de `seccion_receptor_medida`, que en un paso de canal es la del mismo
    canal. Sin ella el remanso sale «no evaluado» con su aviso; NO se cae a
    la seccion adoptada del criterio 'seccion_receptor', que describe un
    dren receptor y no el canal que se cruza.
    """
    resultado = informe.resultado
    seccion_canal = None
    if externos is not None and informe.punto.familia is Familia.C:
        medida = externos.valor(informe.punto.id,
                                CLAVE_SECCION_RECEPTOR_MEDIDA)
        seccion_canal = None if medida is None else SeccionReceptor(**medida)
    # --- T-6 --- Si la longitud se CALCULO, viaja el objeto entero (metodo,
    # alturas por extremo, pasos); si se DECLARO, el escalar, y 7.B lo rotula
    # como declarado. En los dos casos es la misma L que uso la Fase 4.
    calculada = informe.longitud_calculada
    informe.geometria = _etapa(
        informe.bloqueos, FASE_GEOMETRIA, "compatibilidad geometrica (7.B)",
        lambda: compatibilidad_geometrica(
            punto=informe.punto_de_calculo, material=resultado.material,
            seccion=resultado.seccion,
            resultado=resultado.resultado_hidraulico,
            longitud=None if calculada is not None else informe.longitud.valor,
            longitud_calculada=calculada,
            pendiente=informe.pendiente,
            # Solo cuentan con la longitud DECLARADA (7.B avisa que no se
            # aplican); con la calculada ya van dentro de `calculada`.
            bombeo=informe.transversales[0],
            peralte=informe.transversales[1],
            seccion_canal=seccion_canal))


def _fase_7_canales(informe: InformePunto,
                    externos: Optional[DatosExternos] = None) -> None:
    """
    --- canales excavados --- El canal de entrada y el de salida que la obra
    declara, calculados con el caudal de diseño y COMPROBADOS contra 7.B: el
    fondo del canal en la boca contra la cota de entrada o de salida, y el
    nivel que el canal de salida impone contra el TW con que se diseño la
    obra (`MC.disenar_canal`). No cambia la obra: sin la clave no corre, y
    con ella solo añade verificaciones (CE*, CS*), avisos y, a expediente,
    renglones de metrado. Solo Familias A y B; corre despues de 7.B porque
    necesita sus cotas. Un canal que no se puede calcular deja su `Bloqueo`
    de FASE_CANALES y el otro sigue.
    """
    if externos is None or informe.geometria is None or \
            informe.punto.familia not in (Familia.A, Familia.B):
        return
    punto = informe.punto
    g = informe.geometria
    canales: List[Any] = []
    for clave in CLAVES_CANAL:
        declarado = externos.dato(punto.id, clave)
        if declarado is None:
            continue
        canal = declarado.valor
        extremo = EXTREMO_DE_LA_CLAVE_CANAL[clave]
        if extremo == MC.EXTREMO_CANAL_ENTRADA:
            cota_obra = g.cota_entrada.valor
            origen_cota = ("cota de entrada de 7.B ("
                           f"{g.cota_entrada.rotulo.lower()})")
            tw_obra, origen_tw = None, ""
            # --- aud2 m-04 --- el nivel que la obra embalsa en su boca.
            hidraulico = (None if informe.resultado is None else
                          informe.resultado.resultado_hidraulico)
            hw_obra = (None if hidraulico is None
                       else g.cota_entrada.valor + hidraulico.HW)
            origen_hw = ("" if hidraulico is None else
                         f"cota de entrada de 7.B + HW {hidraulico.HW:.3f} m "
                         "(M4, el control que gobierna): el nivel que la obra "
                         "embalsa en su boca")
        else:
            hw_obra, origen_hw = None, ""
            cota_obra = g.cota_salida
            origen_cota = "cota de salida de 7.B (entrada - S·L)"
            tw = informe.tw_sec13
            tw_obra = None if tw is None else g.cota_salida + tw.valor
            origen_tw = ("" if tw is None else
                         f"cota de salida de 7.B + TW {tw.valor:.3f} m "
                         f"(Sec. 1.3, {tw.via.value})")

        def _calcular(canal=canal, cota_obra=cota_obra,
                      origen_cota=origen_cota, tw_obra=tw_obra,
                      origen_tw=origen_tw, hw_obra=hw_obra,
                      origen_hw=origen_hw):
            if informe.caudal is None:
                raise DatoFaltanteError(
                    "Q_m3s", id_punto=punto.id,
                    detalle="el canal se calcula con el caudal de diseño de "
                            "la obra, y el punto no lo tiene")
            return MC.disenar_canal(
                canal=canal, Q=informe.caudal.Q_m3s, id_punto=punto.id,
                cota_obra_msnm=cota_obra, origen_cota_obra=origen_cota,
                tw_obra_msnm=tw_obra, origen_tw=origen_tw,
                hw_obra_msnm=hw_obra, origen_hw=origen_hw)
        resultado = _etapa(informe.bloqueos, FASE_CANALES,
                           ETAPA_CANAL[extremo], _calcular)
        if resultado is not None:
            canales.append(resultado)
    informe.canales = tuple(canales)


def _fase_8_conducto(informe: InformePunto) -> None:
    """
    --- T-5 --- La Fase 8 del conducto circular de la seccion aceptada, en
    LOS DOS ALCANCES: la clase, la plancha o el perfil elegidos, el relleno
    maximo, los pasos de carga y los avisos, en `informe.estructural`.

    Sus verificaciones ya corrieron en la Fase 5 (`M5.fase_8_estructural`,
    codigos F8.*) y decidieron la aceptacion del escalon; esto vuelve a
    llamar a la MISMA funcion de M8 sobre la seccion aceptada para quedarse
    con lo que no es una verificacion. Es determinista: las verificaciones
    que devuelve son iguales a las de la tabla. No corre si la Fase 5 la
    difirio (relleno fuera del dominio del metodo de la carga viva, a nivel
    de perfil): no hay F8 en la tabla, y volver a intentarla repetiria el
    mismo bloqueo. El marco no pasa por aqui: su demanda es de expediente
    (`_fase_8`).
    """
    resultado = informe.resultado
    if resultado.material.forma is FormaSeccion.RECTANGULAR:
        return
    if not any(v.codigo in CODIGOS_FASE_8 for v in resultado.verificaciones):
        return
    punto = informe.punto_de_calculo

    def _con_el_perfil():
        # --- paso 3 --- lo elegido cumple entre el relleno minimo y el maximo
        # del perfil de la via (sin perfil, los dos son el del cruce).
        altura, altura_max = alturas_relleno_del_perfil(
            punto=punto, material=resultado.material,
            seccion=resultado.seccion)
        return verificar_conducto_en_el_perfil(
            punto=punto, material=resultado.material, seccion=resultado.seccion,
            altura_relleno=altura, altura_relleno_max=altura_max)
    informe.estructural = _etapa(
        informe.bloqueos, FASE_ESTRUCTURAL, ETAPA_ESTRUCTURAL_CONDUCTO,
        _con_el_perfil)


def _fase_flotacion_licuada(informe: InformePunto,
                            externos: DatosExternos) -> None:
    """
    --- desempeño de la licuacion (decision del autor, 2026-12-08) --- La
    fila V7-L del punto (`ML.flotacion_con_suelo_lateral_licuado`): la
    flotacion del conducto vacio con la sobrepresion de poros del suelo
    lateral licuado. Corre solo si la Fase 0-bis cerro con «licua» (por
    mitigacion o por desempeño) y la seccion esta aceptada; con la base
    exterior sobre el freatico medido la fila sale «no aplica». Lo que falta
    (el NF del punto) es un `Bloqueo` de la Fase 0-bis.
    """
    v = informe.licuefaccion
    if v is None or v.valor_obtenido != ML.RESULTADO_LICUA:
        return
    resultado = informe.resultado
    punto = informe.punto_de_calculo
    informe.suelo_lateral_declarado = externos.valor(
        informe.punto.id, CLAVE_SUELO_LATERAL_BAJO_NF)
    informe.flotacion_licuada = _etapa(
        informe.bloqueos, FASE_LICUEFACCION, ML.ETAPA_FLOTACION_LICUADA,
        lambda: ML.flotacion_con_suelo_lateral_licuado(
            punto=punto, material=resultado.material,
            seccion=resultado.seccion,
            suelo_lateral=informe.suelo_lateral_declarado))


def _fase_8(informe: InformePunto) -> None:
    """
    La etapa de la Fase 8 que el alcance de perfil difiere: la DEMANDA del
    marco (12.11.2; el diseño del portico se difiere al expediente) y la cama
    de apoyo (item 4). La flotacion (item 3) viaja como V7 y las
    verificaciones del conducto (items 1-2 y 5) como F8.* en la tabla de la
    Fase 5; lo demas del conducto circular, en `_fase_8_conducto`.

    HASTA T-5 AQUI ESTABA LA MINA: `seleccionar_clase_calibre` terminaba en
    `AssertionError` en cuanto 'clases_producto_por_relleno' tuviera valor.
    T-5 escribio su cuerpo (INF-3.3.5) y lo que no se puede calcular sale
    como `ErrorProyecto` del expediente, que `_etapa` registra.
    """
    resultado = informe.resultado
    material, seccion = resultado.material, resultado.seccion
    punto = informe.punto_de_calculo
    if material.forma is FormaSeccion.RECTANGULAR:
        # Altura real de relleno sobre la clave FISICA (con espesor de pared),
        # la misma definicion que usa V7: subrasante menos clave (SIS-A-21).
        # --- paso 3 --- con el perfil de la via sobre el conducto, el
        # relleno MINIMO (la demanda de referencia y la carga viva) y el
        # MAXIMO (que el portico combina tambien); sin perfil, los dos son el
        # del cruce.
        alturas = _etapa(informe.bloqueos, FASE_ESTRUCTURAL,
                         "altura de relleno sobre la clave",
                         lambda: alturas_relleno_del_perfil(
                             punto=punto, material=material, seccion=seccion))
        altura, altura_max = alturas if alturas is not None else (None, None)
        if altura is not None:
            informe.estructural = _etapa(
                informe.bloqueos, FASE_ESTRUCTURAL, ETAPA_DEMANDA_MARCO,
                lambda: seleccionar_clase_calibre(
                    punto=punto, material=material, seccion=seccion,
                    altura_relleno=altura))
        if altura is not None and informe.estructural is not None:
            # --- VE-5 (m8) --- El portico (ficha T5-07): sus pasos van con
            # los de la Fase 8 y sus verificaciones cuentan en el punto
            # (`InformePunto.verificaciones`).
            portico = _etapa(
                informe.bloqueos, FASE_ESTRUCTURAL, ETAPA_PORTICO_MARCO,
                lambda: disenar_portico(
                    punto=punto, material=material, seccion=seccion,
                    altura_relleno=altura,
                    altura_relleno_max=(
                        None if punto.opciones.perfil_via is None
                        else altura_max)))
            if portico is not None:
                e = informe.estructural
                informe.estructural = replace(
                    e, portico=portico, pasos=e.pasos + portico.pasos,
                    avisos=e.avisos + portico.avisos,
                    diferido=tuple(d for d in e.diferido
                                   if d not in DIFERIDOS_QUE_EL_PORTICO_CIERRA)
                    + portico.diferido)
                # --- VE-7 lote B, B5 --- el portico que no cumple dice que
                # canto declarar (ficha VE7B-11).
                _etapa(informe.bloqueos, FASE_ESTRUCTURAL, ETAPA_PORTICO_MARCO,
                       lambda: exigir_canto_del_portico(
                           portico, punto.id,
                           clave_del_canto(informe.resultado.material)))
                _etapa(informe.bloqueos, FASE_ESTRUCTURAL, ETAPA_PORTICO_MARCO,
                       lambda: exigir_distribucion_del_portico(portico,
                                                              punto.id))
                _fase_8_losa_portante(informe)
    informe.cama_apoyo = _etapa(informe.bloqueos, FASE_ESTRUCTURAL,
                                "cama de apoyo y relleno lateral (item 4)",
                                lambda: cama_apoyo_relleno_lateral(material))


def _fase_8_losa_portante(informe: InformePunto) -> None:
    """
    --- losas de aproximacion (M8b) --- Con la losa portante declarada
    ('losa_portante_del_punto', `M5.losa_portante_declarada`), las losas de
    aproximacion y, con menos de 2.0 ft de relleno, las vigas de borde de
    los extremos del barril (`M8b.disenar_losa_portante`), sobre el portico
    ya armado. Viajan en `ResultadoEstructural.losa_portante`: sus pasos y
    avisos se suman a los de la Fase 8 y sus verificaciones las cuenta
    `InformePunto.verificaciones`. Diseñadas, el aviso del portico que decia
    que el programa no diseña las vigas de borde (y las losas) se retira, y
    lo diferido lo dice. Sin losa portante, nada.
    """
    from src.modulos import M8_estructural as M8
    from src.modulos.M5_verificaciones import losa_portante_declarada
    e = informe.estructural
    punto = informe.punto_de_calculo
    if e is None or e.portico is None or not losa_portante_declarada(
            punto, informe.resultado.material):
        return
    diseno = _etapa(informe.bloqueos, FASE_ESTRUCTURAL, M8b.ETAPA_LOSA_PORTANTE,
                    lambda: M8b.disenar_losa_portante(
                        punto=punto, portico=e.portico,
                        relleno_m=e.H_total_m))
    if diseno is None:
        return
    sin_aviso = M8.AVISO_VIGAS_DE_BORDE_SIN_DISENO
    informe.estructural = replace(
        e, losa_portante=diseno, pasos=e.pasos + diseno.pasos,
        avisos=tuple(a for a in e.avisos if a != sin_aviso)
        + tuple(a for a in diseno.avisos if a not in e.avisos),
        diferido=tuple(d.replace(M8.DIFERIDO_VIGAS_DE_BORDE,
                                 M8.DIFERIDO_VIGAS_DE_BORDE_DISENADAS)
                       for d in e.diferido),
        portico=replace(e.portico, avisos=tuple(
            a for a in e.portico.avisos if a != sin_aviso)))


def _fase_10(informe: InformePunto, externos: DatosExternos,
             hidrologia: Optional[EntradaHidrologica] = None,
             tramo: Optional[Any] = None) -> None:
    """
    Espaciamiento de alivio: solo Familia B (Sec. 10).

    La condicion se lee de `FAMILIAS_QUE_USAN`, que es lo que hace de esa
    declaracion un dato del programa y no un comentario: la pestana 1 anota
    con la MISMA fila que decide aqui si la fase corre.

    --- T-9 y sus correcciones --- TRES PIEZAS, EN ESTE ORDEN:

      1. La CAPACIDAD de la cuneta (M10), si se conoce su pendiente
         (`S_cuneta`); y con ella VB2, el caudal de aporte del punto contra
         esa capacidad (la condicion literal del Manual; H1 de la auditoria).
         Sin la pendiente VB2 no se evalua: con la longitud declarada, solo
         se avisa; sin ella, la Fase 10 ya se detiene nombrando el dato.
      2. La LONGITUD por capacidad: `L_hidraulico_m` declarada GANA, como
         siempre. Si no, se calcula: con el TRAMO del alivio conocido
         (`tramo`, el `ExtremoDeTramo` que `correr` resolvio antes de los
         puntos) y el caudal declarado, q' = Q / s; si no, q' = q · b con la
         escorrentia especifica del caudal del punto. Sin los datos del
         trazo que hagan falta, la etapa se detiene nombrandolos.
      3. El espaciamiento maximo; VB1 la verifica `_verificar_tramos_de_
         alivio`, despues de todos los puntos.

    `tramo` es None en `correr_punto` suelto (no hay otras obras), o la
    excepcion que el extremo levanto (la registra VB1, no esta fase).

    --- Fase 10 con bordillo (2026-12-02) --- DOS AGREGADOS, y sin declarar
    ninguno la fase es EXACTAMENTE la de antes:

      * el tipo de drenaje longitudinal ('tipo_drenaje_longitudinal',
        opcional): con «bordillo», la capacidad es la de la cuneta de
        calzada junto al bordillo (HEC-22, Ec. (5.2) [C]) y pide ademas la
        pendiente transversal `Sx_bordillo`; la longitudinal es `S_cuneta`.
      * el tramo del lado de progresivas MAYORES (`fin_tramo_cuneta_km`, en
        `tramo.fin_tramo_km`): con los dos tramos conocidos, el caudal del
        punto se reparte en los dos por longitud --VB2 juzga la parte del
        lado menor y VB2+ la del mayor-- y la longitud por capacidad se
        calcula con q' = Q / (s_menor + s_mayor). VB1+ la verifica
        `_verificar_tramos_de_alivio`.
    """
    if informe.punto.familia not in familias_que_usan("L_hidraulico_m"):
        return
    id_punto = informe.punto.id
    L_hidraulico = externos.valor(id_punto, "L_hidraulico_m")
    S_cuneta = externos.valor(id_punto, "S_cuneta")
    aporte = _aporte_del_punto(informe)
    tramo_s = (tramo.longitud_m if isinstance(tramo, ExtremoDeTramo)
               else None)
    tramo_conocido = tramo_s is not None and tramo_s > 0
    # --- Fase 10 con bordillo --- el tipo (sin declarar: la cuneta, sin
    # registrar uso) y, con el bordillo, su pendiente transversal.
    tipo = _etapa(informe.bloqueos, FASE_ALIVIO, ETAPA_TIPO_DRENAJE,
                  lambda: M10.tipo_de_drenaje(id_punto))
    if tipo is None:
        return                       # el tipo ya dejo su bloqueo
    bordillo = tipo == M10.TIPO_BORDILLO
    Sx = (externos.valor(id_punto, M10.DATO_SX_BORDILLO) if bordillo
          else None)
    con_pendientes = S_cuneta is not None and (not bordillo or Sx is not None)
    s_mayor = (tramo.longitud_mayor_m if isinstance(tramo, ExtremoDeTramo)
               else None)

    capacidad = None
    if con_pendientes and bordillo:
        capacidad = _etapa(informe.bloqueos, FASE_ALIVIO,
                           ETAPA_CAPACIDAD_BORDILLO,
                           lambda: M10.capacidad_bordillo(S_cuneta=S_cuneta,
                                                          Sx=Sx,
                                                          id_punto=id_punto))
    elif con_pendientes:
        capacidad = _etapa(informe.bloqueos, FASE_ALIVIO,
                           ETAPA_CAPACIDAD_CUNETA,
                           lambda: M10.capacidad_cuneta(S_cuneta=S_cuneta,
                                                        id_punto=id_punto))
    if aporte is not None and (capacidad is not None or not con_pendientes):
        Q, origen, _caudal_calc, _area = aporte
        if bordillo:
            aviso_sin = (M10.AVISO_VB2_SIN_PENDIENTES_BORDILLO
                         if L_hidraulico is not None else
                         M10.AVISO_VB2_SIN_PENDIENTES_BORDILLO_NI_LONGITUD)
        else:
            aviso_sin = (M10.AVISO_VB2_SIN_PENDIENTE
                         if L_hidraulico is not None
                         else M10.AVISO_VB2_SIN_PENDIENTE_NI_LONGITUD)
        etapa_vb2 = (ETAPA_APORTE_CAPACIDAD_BORDILLO if bordillo
                     else ETAPA_APORTE_CAPACIDAD)
        if capacidad is not None and tramo_conocido and s_mayor is not None:
            # Los dos tramos: cada VB2 con su parte del caudal del punto.
            s_total = tramo_s + s_mayor
            for lado, s_lado, campo in (
                    (LADO_MENOR, tramo_s, "aporte_alivio"),
                    (LADO_MAYOR, s_mayor, "aporte_alivio_mayor")):
                origen_lado = (
                    f"{origen}; parte del tramo del lado de {lado}: Q · "
                    f"s / (s_menor + s_mayor) = {Q:g} · {s_lado:.1f} / "
                    f"{s_total:.1f}")
                Q_lado = Q * s_lado / s_total
                setattr(informe, campo, _etapa(
                    informe.bloqueos, FASE_ALIVIO, etapa_vb2,
                    lambda Q_lado=Q_lado, origen_lado=origen_lado, lado=lado:
                    M10.verificar_aporte(
                        capacidad=capacidad, Q_aporte_m3s=Q_lado,
                        origen_aporte=origen_lado, id_punto=id_punto,
                        aviso_sin_capacidad=aviso_sin, lado=lado)))
        else:
            informe.aporte_alivio = _etapa(
                informe.bloqueos, FASE_ALIVIO, etapa_vb2,
                lambda: M10.verificar_aporte(
                    capacidad=capacidad, Q_aporte_m3s=Q, origen_aporte=origen,
                    id_punto=id_punto, aviso_sin_capacidad=aviso_sin))

    if L_hidraulico is not None:
        informe.espaciamiento = _etapa(
            informe.bloqueos, FASE_ALIVIO, "min(L_normativo, L_hidraulico)",
            lambda: espaciamiento_alivio(L_hidraulico))
        return
    caudal_calculado = (aporte is not None and aporte[2] is not None)
    faltan = tuple(c for c in claves_de_la_cuneta_necesarias(
                       tramo_conocido, caudal_calculado, tipo)
                   if externos.valor(id_punto, c) is None)
    if faltan:
        _falta_dato(informe.bloqueos, FASE_ALIVIO, ETAPA_FALTA_L_HIDRAULICO,
                    "L_hidraulico_m", detalle_falta_l_hidraulico(faltan))
        return
    if aporte is None:
        _falta_dato(informe.bloqueos, FASE_ALIVIO, ETAPA_FALTA_L_HIDRAULICO,
                    "L_hidraulico_m",
                    "el caudal de aporte del punto no se pudo establecer (ver "
                    "la Fase 1-bis): sin el no hay aporte con que repartir "
                    "la capacidad de la cuneta. Declarar la longitud, o "
                    "resolver el caudal")
        return
    if capacidad is None:
        return                       # la capacidad ya dejo su bloqueo
    Q, origen, caudal_calc, area_km2 = aporte
    texto_tr = _texto_periodo_retorno(informe, caudal_calc is not None)

    if tramo_conocido and caudal_calc is None:
        def _calcular() -> Espaciamiento:
            longitud = M10.longitud_hidraulica_por_tramo(
                capacidad=capacidad, Q_aporte_m3s=Q, origen_aporte=origen,
                longitud_tramo_m=tramo_s, extremo=tramo.extremo,
                periodo_retorno=texto_tr, id_punto=id_punto,
                longitud_tramo_mayor_m=s_mayor)
            return espaciamiento_alivio(longitud.L_hidraulico,
                                        longitud_hidraulica=longitud)
    else:
        caudal = informe.caudal
        if caudal.q_especifico_m3s_km2 is None:
            _falta_dato(informe.bloqueos, FASE_ALIVIO,
                        ETAPA_FALTA_L_HIDRAULICO, "area_ha",
                        "el tramo de cuneta del alivio no se conoce y el "
                        "caudal del punto no tiene area con que repartirse "
                        "(columna area_ha): sin ella no hay escorrentia "
                        "especifica para la longitud por capacidad de la "
                        "cuneta")
            return
        ancho = externos.valor(id_punto, "ancho_tributario_m")

        def _calcular() -> Espaciamiento:
            longitud = M10.longitud_hidraulica(
                capacidad=capacidad,
                escorrentia_m3s_km2=caudal.q_especifico_m3s_km2,
                origen_escorrentia=f"{origen}, entre el area tributaria "
                                   f"({area_km2:g} km2): q = Q / A",
                ancho_tributario_m=ancho, caudal_de_aporte=caudal_calc,
                area_km2=area_km2, periodo_retorno=texto_tr,
                id_punto=id_punto)
            return espaciamiento_alivio(longitud.L_hidraulico,
                                        longitud_hidraulica=longitud)

    informe.espaciamiento = _etapa(informe.bloqueos, FASE_ALIVIO,
                                   ETAPA_L_HIDRAULICO_CALCULADA, _calcular)


def _aporte_del_punto(informe: InformePunto
                      ) -> Optional[Tuple[float, str, Optional[CaudalDeDiseno],
                                          Optional[float]]]:
    """
    --- T-9 (correcciones, H1 y H11) --- El caudal de aporte del alivio: en
    la Familia B es, por contrato, el caudal del punto --el de la cuneta que
    descarga en el--. Devuelve (Q, origen, el `CaudalDeDiseno` si lo
    CALCULO la Fase 1-bis o None si se declaro, area en km2 o None), o None
    sin caudal (la Fase 1-bis dejo su bloqueo).

    LA PRECEDENCIA ES LA DE LA FASE 1-bis (T-1), y no otra: un caudal
    DECLARADO gana y no se recalcula aunque haya cuenca. Un caudal CALCULADO
    no se vuelve a calcular aqui (H11: hasta las correcciones, la Fase 10
    pedia a `MH.caudal_de_aporte_cuneta` el mismo caudal con otro rotulo y
    la memoria repetia los pasos de la Fase 1-bis): la Fase 1-bis lo calcula
    para la Familia B con esa misma puerta, una vez.
    """
    caudal = informe.caudal
    if caudal is None:
        return None
    if caudal.origen == ORIGEN_CAUDAL_CALCULADO:
        origen = (f"caudal de aporte de la cuneta calculado por la Fase "
                  f"1-bis ({caudal.de_donde})")
        return caudal.Q_m3s, origen, caudal, caudal.area_km2
    return (caudal.Q_m3s, f"{caudal.leyenda} ({caudal.de_donde})", None,
            caudal.area_km2)


def _texto_periodo_retorno(informe: InformePunto, calculado: bool) -> str:
    """
    --- T-9 (correcciones, H4) --- De que periodo de retorno sale la lluvia
    del aporte de la cuneta, con el TR del PUNTO (el que la Fase 2 calculo,
    con el riesgo del Propietario si lo declaro) y no un «TR = 35» escrito
    a mano. Con el caudal DECLARADO el programa no conoce el TR del estudio
    hidrologico, y lo dice.
    """
    clasificacion = informe.clasificacion
    tr = (None if clasificacion is None else clasificacion.periodo_retorno)
    if tr is None or tr.exacto is None:
        del_punto = "la Fase 2 no asigno periodo de retorno a este punto"
    else:
        del_punto = (f"la Fase 2 asigna a este punto TR = {tr.exacto:.1f} "
                     f"años (R = {tr.R:.2f}, n = {tr.n} años, de la Tabla Nº "
                     f"02 o del riesgo que declaro el Propietario)")
    if calculado:
        return (f"Periodo de retorno del aporte: el del punto; {del_punto}.")
    return (f"Periodo de retorno del aporte: el caudal es DECLARADO y el "
            f"programa no conoce el periodo de retorno con que el estudio "
            f"hidrologico lo calculo; {del_punto}.")


def extremos_de_los_tramos(obras: Sequence[Tuple[str, Familia, float]],
                           inicio_de: Callable[[str], Optional[float]],
                           solo: Optional[Sequence[str]] = None,
                           fin_de: Optional[Callable[[str], Optional[float]]]
                           = None
                           ) -> Dict[str, Any]:
    """
    --- T-9 (correcciones, H2, H3 y decision C) --- El extremo del tramo de
    cuneta de cada alcantarilla de alivio (`M10.extremo_del_tramo`), por id:
    un `ExtremoDeTramo`, o la `ErrorProyecto` que levanto (un inicio
    posterior a la obra, el criterio de la decision C sin valor), que
    `_verificar_tramos_de_alivio` registra como bloqueo de VB1.

    `obras` son (id, familia, progresiva_km) en el orden del CSV;
    `inicio_de(id)` el `inicio_tramo_cuneta_km` declarado o None; `solo`,
    los ids que interesan (None: todos los alivios). Lo usan
    `correr` --ANTES de los puntos, porque la Fase 10 necesita la longitud
    del tramo-- y el pre-vuelo, para decir que alivio queda sin extremo.

    --- Fase 10 con bordillo (2026-12-02) --- `fin_de(id)` es el
    `fin_tramo_cuneta_km` declarado o None (None: ninguno). Con el, el
    extremo lleva el tramo del lado de progresivas mayores, y se AVISA
    cuando ese tramo se superpone con el tramo del lado de progresivas
    menores de otro alivio: un mismo tramo de cuneta no descarga en dos.
    """
    extremos: Dict[str, Any] = {}
    for id_punto, familia, progresiva in obras:
        if familia not in familias_que_usan("inicio_tramo_cuneta_km"):
            continue
        if solo is not None and id_punto not in solo:
            continue
        try:
            extremo = M10.extremo_del_tramo(
                id_punto=id_punto, progresiva_km=progresiva,
                inicio_declarado_km=inicio_de(id_punto), obras=obras,
                fin_declarado_km=(None if fin_de is None
                                  else fin_de(id_punto)))
        except ErrorProyecto as exc:
            extremos[id_punto] = exc
            continue
        if fin_de is not None:
            extremo = _con_superposiciones(extremo, obras, fin_de)
        extremos[id_punto] = extremo
    return extremos


def _con_superposiciones(extremo: ExtremoDeTramo,
                         obras: Sequence[Tuple[str, Familia, float]],
                         fin_de: Callable[[str], Optional[float]]
                         ) -> ExtremoDeTramo:
    """
    --- Fase 10 con bordillo --- El aviso de un tramo del lado de
    progresivas MENORES de este alivio que se superpone con el tramo del
    lado de progresivas MAYORES que otro alivio declara: la misma cuneta
    contada en dos alivios (por ejemplo, un alivio que declara su fin y el
    siguiente que no declara su inicio). No detiene nada: los dos tramos son
    datos, y cual esta mal lo sabe quien los declaro.
    """
    if extremo.progresiva_extremo_km is None:
        return extremo
    desde, hasta = sorted((extremo.progresiva_extremo_km,
                           extremo.progresiva_km))
    avisos = list(extremo.avisos)
    for otro, familia, progresiva in obras:
        if otro == extremo.id_punto or \
                familia not in familias_que_usan("fin_tramo_cuneta_km"):
            continue
        fin = fin_de(otro)
        if fin is None or not progresiva < hasta:
            continue
        solape = (min(fin, hasta) - max(progresiva, desde)) * METROS_POR_KM
        if solape > TOL_UMBRAL_NORMATIVO:
            avisos.append(
                f"tramos de cuneta superpuestos: el de {extremo.id_punto} "
                f"(lado de progresivas menores, km {desde:.3f} a {hasta:.3f}) "
                f"y el de {otro} (lado de progresivas mayores, declarado "
                f"hasta el km {fin:.3f}) comparten {solape:.1f} m; un mismo "
                f"tramo de cuneta no descarga en dos alivios: declarar "
                f"`inicio_tramo_cuneta_km` de {extremo.id_punto} o "
                f"`fin_tramo_cuneta_km` de {otro} donde cambia el sentido "
                f"del flujo")
    return replace(extremo, avisos=tuple(avisos))


def _verificar_tramos_de_alivio(informe: "Informe",
                                extremos: Dict[str, Any]) -> None:
    """
    --- T-9 --- VB1 por tramo, despues de todos los puntos: el tramo de
    cuneta de cada alcantarilla de alivio va del extremo de su lado de
    progresivas menores hasta ella (`M10.verificar_tramo`), con el extremo
    que `extremos_de_los_tramos` resolvio.

    Con la obra B anterior el sentido del flujo no es dato y el tramo se
    juzga contra el menor de los dos espaciamientos maximos; con el inicio
    declarado o una obra de Familia A, contra el del punto.

    --- Correcciones (H2) --- Un VB1 que NO se evaluo (sin extremo, o con el
    maximo de un extremo desconocido) se registra como `Bloqueo` del punto
    con el dato que lo destraba: una verificacion de la aceptacion de la
    Familia B sin evaluar no deja «Expediente cerrado: si». Un extremo que
    levanto una excepcion (un inicio posterior a la obra) es el bloqueo de
    la etapa, sin tumbar la corrida. Solo para los alivios que la Fase 2
    clasifico como alcantarilla (`InformePunto.fase_2_cerrada`): los demas
    ya tienen su bloqueo, y uno de luz >= 6 m es puente.
    """
    por_id = {i.punto.id: i for i in informe.puntos}
    for i in informe.puntos:
        if i.punto.familia not in familias_que_usan("inicio_tramo_cuneta_km"):
            continue
        if not i.fase_2_cerrada:
            continue            # su Fase 2 ya dejo el bloqueo (`correr_punto`)
        punto = i.punto
        ext = extremos.get(punto.id)
        if ext is None:
            continue
        if isinstance(ext, ErrorProyecto):
            def _relanzar(exc=ext):
                raise exc
            _etapa(i.bloqueos, FASE_ALIVIO, ETAPA_TRAMO_ALIVIO, _relanzar)
            continue
        maximos: Tuple[Tuple[str, Optional[Espaciamiento]], ...] = (
            (punto.id, i.espaciamiento),)
        if ext.familia_extremo is Familia.B and ext.extremo in por_id:
            maximos += ((ext.extremo, por_id[ext.extremo].espaciamiento),)
        i.tramo_alivio = _etapa(
            i.bloqueos, FASE_ALIVIO, ETAPA_TRAMO_ALIVIO,
            lambda: M10.verificar_tramo(
                id_punto=punto.id, progresiva_km=punto.progresiva_km,
                extremo=ext.extremo,
                progresiva_extremo_km=ext.progresiva_extremo_km,
                origen_extremo=ext.origen_extremo, maximos=maximos,
                obra_de_familia_a=ext.familia_extremo is Familia.A,
                avisos=ext.avisos))
        tramo = i.tramo_alivio
        if tramo is not None and tramo.verificacion is None and tramo.falta:
            _falta_dato(i.bloqueos, FASE_ALIVIO, ETAPA_TRAMO_ALIVIO,
                        tramo.falta,
                        DETALLE_FALTA_EXTREMO_TRAMO
                        if tramo.falta == M10.FALTA_EXTREMO else tramo.aviso)
        # --- Fase 10 con bordillo --- VB1+: el tramo del lado de
        # progresivas mayores, si el punto declara su fin. Contra el
        # espaciamiento maximo del punto (el fin declarado no es otro
        # alivio), como el inicio declarado del otro lado.
        if ext.fin_tramo_km is None:
            continue
        i.tramo_alivio_mayor = _etapa(
            i.bloqueos, FASE_ALIVIO, ETAPA_TRAMO_ALIVIO_MAYOR,
            lambda: M10.verificar_tramo(
                id_punto=punto.id, progresiva_km=punto.progresiva_km,
                extremo=M10.EXTREMO_FIN_DECLARADO,
                progresiva_extremo_km=ext.fin_tramo_km,
                origen_extremo=M10.ORIGEN_EXTREMO_FIN_DECLARADO,
                maximos=((punto.id, i.espaciamiento),), lado=LADO_MAYOR))
        mayor = i.tramo_alivio_mayor
        if mayor is not None and mayor.verificacion is None and mayor.falta:
            _falta_dato(i.bloqueos, FASE_ALIVIO, ETAPA_TRAMO_ALIVIO_MAYOR,
                        mayor.falta, mayor.aviso)


def _diferir_fase_8(informe: InformePunto) -> None:
    """
    Constancia del salto de la Fase 8 en alcance de perfil. La etapa completa
    queda disponible, sin cambios, con --alcance expediente.

    DESDE T-5 NO SE DIFIERE LA FASE 8 ENTERA, y el mensaje lo dice. Lo que
    decide si el escalon existe --la clase del tubo de concreto, el calibre
    del TMC, el perfil del HDPE (items 1-2 y 5)-- corre a nivel de perfil
    como verificaciones F8.* de la Fase 5 (ver `_verificador_perfil`), igual
    que la flotacion (item 3) como V7. Lo que se difiere es lo que no decide
    la existencia: la cama de apoyo para los planos (item 4) y la demanda
    del marco, cuyo diseño la hoja de ruta deja al expediente. La mina que
    este docstring describia (`seleccionar_clase_calibre` con
    `AssertionError`) la retiro T-5 escribiendo su cuerpo.
    """
    informe.bloqueos.append(Bloqueo(
        fase=FASE_ESTRUCTURAL,
        etapa=(f"Fase 8: cama de apoyo y demanda del marco diferidas al "
               f"expediente (alcance {ALCANCE_PERFIL})"),
        tipo=TipoDeBloqueo.DIFERIDO_POR_ALCANCE,
        mensaje=("la cama de apoyo y relleno lateral (item 4) y la demanda "
                 "de la losa del marco (12.11.2; el diseño del portico es de "
                 "expediente por la hoja de ruta) no se ejecutan en alcance "
                 "de perfil. La clase, el calibre o el perfil del conducto "
                 "(items 1-2 y 5) SI se verifican: son las filas F8.* de la "
                 "Fase 5. Disponibles sin cambios con --alcance expediente"),
        diferido_por_alcance=True))


# ---------------------------------------------------------------------------
# La declaracion de alcance de la Familia C (§15.6): RETIRADA
# ---------------------------------------------------------------------------
# HASTA LA SESION DE LA RASANTE HIDRAULICA (2026-12-06) aqui vivia
# `DECLARACION_ALCANCE_FAMILIA_C`, emitida una vez por punto de Familia C como
# `Bloqueo` DIFERIDO POR ALCANCE en `bloque_alcance` («VC1 - alcance del
# requisito de la Sec. 2.3 (borde libre verificado; rasante hidraulica,
# no)»). Decia que la mitad de la RASANTE HIDRAULICA no se evaluaba: era
# cierto cuando se escribio (T-3 y C5) y dejo de serlo en VE-3.6, cuando VC3
# empezo a comparar las perdidas de la obra con el desnivel F del perfil del
# canal (USBR 1978, num. 2-6) y a DIMENSIONAR con ese veredicto. La ficha
# VE3-06 de `docs/decisiones_diferidas.md` lo dejo anotado como texto por
# corregir, y la memoria siguio declarando diferido lo que ya se juzgaba.
#
# SE RETIRA EL BLOQUEO Y NO SOLO SE RETOCA EL TEXTO, por la regla que la
# propia declaracion invocaba (SIS-A-03): un parrafo de alcance que describe
# un estado del programa que ya no existe se lee con la autoridad de una
# declaracion. Las dos mitades de la Sec. 2.3 tienen fila con veredicto --
# VC1 el borde libre, VC3 la rasante hidraulica --, y lo que la declaracion
# decia que faltaba ya no falta: el tirante normal del canal sale de su
# seccion medida (`seccion_receptor_medida`), y la extension del remanso deja
# de ser una deuda porque VC3 exige que el canal aguas arriba no suba sobre su
# perfil sin obra (en un canal suave, sin sobreelevacion no hay remanso; el
# paso 7.B.R lo publica con la misma lectura de la energia). Lo que la
# declaracion decia de V5 (no aplica en esta familia; VC1 ocupa su sitio) y
# del borde libre adoptado por analogia con el baden sigue dicho donde surte
# efecto: en la nota de VC1 (`M5.NOTA_VC1_LO_QUE_NO_MIDE`). La huella del
# texto queda en el historial y en `docs/ruta_familia_c.md`.


def _valor_descartado(valor: float) -> str:
    """
    Un valor RECHAZADO, escrito para que quien lo declaro lo reconozca.

    NO ES EL FORMATO DE UNA MAGNITUD DEL PROYECTO y por eso no es exactamente
    `_fmt`: las magnitudes del expediente se redondean para leerse, pero un
    dato que se devuelve al remitente tiene que ser identificable. Con tres
    decimales a secas, un `1e-05` declarado se imprimiria «0.000» -- que no es
    lo que nadie escribio y no se puede buscar en el JSON --.

    De modo que se usa la precision del documento mientras alcanza, y por
    debajo de ella el numero entero. La auditoria adversarial de C6 lo encontro
    al ver un `1e-05` crudo -- del `repr` de Python -- conviviendo con un
    `0.006` de tres decimales en la misma celda, y hay que decir exactamente
    que cambio y que no: lo que se corrige son los valores QUE EL DOCUMENTO SI
    PUEDE ESCRIBIR, que antes salian con todos sus decimales (`1.23456` en vez
    de `1.235`). Un `1e-05` sigue imprimiendose asi, y a proposito: no hay
    forma de escribirlo con tres decimales sin borrarlo.
    """
    escrito = _fmt(valor)
    # El umbral NO se escribe: se le PREGUNTA a `_fmt`. Un `10.0 ** -3` aqui
    # seria una segunda copia de la precision del volcado, que ya vive en su
    # firma, y las segundas copias divergen. La condicion va en positivo y
    # negada, como la de MAT-D13, para que un NaN caiga del lado seguro.
    if not abs(float(escrito)) > 0 and abs(valor) > 0:
        return f"{valor:g}"
    return escrito


def _completar_s_cauce(informe: InformePunto,
                       externos: DatosExternos) -> None:
    """
    Completa la pendiente del CAUCE cuando la columna va vacia y el tablero
    la declara (Sec. 1.2 + Tablero 3.1).

    POR QUE HACE FALTA UN VEHICULO Y NO BASTA `S_conducto`. Son dos
    magnitudes distintas y V2b compara una contra otra: `resultado.S` es la
    pendiente CON QUE CORRIO EL DISENO -- que `S_conducto` puede fijar -- y
    `punto.S_cauce` la del cauce natural que alimenta el conducto. Igualarlas
    convertiria el indicador de sedimentacion del num. 5.3.3 del HDS-5 en una
    tautologia. Hasta C6 la Familia C no tenia por donde entregar la segunda:
    su columna va vacia por Tablero 3.1 y no habia clave. Medido en C5: un
    punto de Familia C con Q y S_conducto declarados llegaba hasta V2b y se
    detenia ahi con `DatoFaltanteError('S_cauce')`.

    SE SUSTITUYE EL PUNTO Y NO SE ANOTA APARTE, y hay que decir por que: el
    consumidor es `M5.v2b_sedimentacion`, que lee `punto.exigir("S_cauce")`.
    Pasarselo por parametro obligaria a cambiar la firma de una funcion de
    CALCULO para transportar un dato de ENTRADA, que es lo que este frente no
    hace. El punto efectivo va al pipeline; `informe.punto` NO se toca, de
    modo que la tabla de datos de partida sigue mostrando la columna vacia y
    la procedencia se imprime en su propia fila (`M11.DATOS_DECLARADOS`).

    Si la columna trae valor, el externo NO la pisa: una fila del CSV es un
    dato del expediente y un JSON de corrida no lo corrige en silencio --
    pero la memoria NOMBRA la declaracion descartada, porque «no la use» sin
    decirlo deja a quien la escribio mirando una V2b resuelta contra otro
    numero. Y si no hay externo, no pasa nada aqui: quien se detiene es el
    consumidor, con el nombre del dato que falta.
    """
    punto = informe.punto
    declarado = externos.dato(punto.id, "S_cauce")
    if punto.S_cauce is not None:
        # LA COLUMNA GANA, y aun asi se registra. El externo NO la pisa: una
        # fila del CSV es un dato del expediente y un JSON de corrida no lo
        # corrige en silencio. Se anota igual porque la fila de la memoria
        # dice cual es la pendiente EFECTIVA, la que V2b comparo, y «no
        # declarada» sobre un punto que la trae en su columna seria falso.
        #
        # Y SI ADEMAS SE DECLARO UNA, LA MEMORIA LO DICE. Descartar en
        # silencio la declaracion es lo que convierte una precedencia
        # correcta en un resultado inexplicable: quien escribio el JSON ve
        # V2b resuelta contra un numero que no es el suyo y no tiene donde
        # leer por que. No es un error del expediente -- no se detiene nada --
        # pero tampoco es callable.
        origen = "CSV Sec. 1.2, columna S_cauce"
        if declarado is not None:
            origen += (
                f"; se descarto la declaracion externa "
                f"({_valor_descartado(declarado.valor)} m/m, "
                f"{declarado.origen}) porque la columna tiene valor")
        informe.s_cauce = DatoDeclarado("S_cauce", punto.S_cauce, origen)
        return
    if declarado is None:
        return
    informe.s_cauce = declarado
    informe.punto_completado = replace(punto, S_cauce=declarado.valor)


def _compuerta_metodo_h_o(informe: InformePunto, alcance: str) -> None:
    """
    La compuerta de EXT-M-02 (EXT-3; v8 §4.3 enmendada en EXT-0): si el punto
    se dimensiono con el control de SALIDA gobernando y HW/D_salida < 0.75, el
    metodo aproximado de h_o NO esta definido para ese punto --HDS-5 pag.
    impresa 3.24, «should not be used»-- y el HW publicado no es un
    resultado. Se registra como `Bloqueo` «metodo no evaluable»: diferido a
    nivel de perfil (el punto sale dimensionado con HW no evaluable y el
    motivo impreso junto al HW) y NO diferido a nivel de expediente, donde el
    punto no cierra hasta que exista el calculo de remanso (Section 3.5).

    LEE EL MISMO CAMPO QUE EL PASO F4.HO JUZGA (SIS-A-07):
    `ResultadoHidraulico.h_o_fuera_de_rango`, ya filtrado por control
    gobernante en M4. No recalcula nada. Y va DESPUES del bucle de MD a
    proposito: no rechaza el diametro --subir D solo baja HW/D-- sino que
    marca el punto, sea cual sea el D que la Fase 5 acepto.

    DESDE E-A NO SE ALCANZA EN PRODUCCION, y conviene decirlo: M4 llena
    siempre `ResultadoHidraulico.perfil`, y con perfil la aproximacion fuera
    de rango NO se usa --el HW del punto es el del remanso (paso 4.3d) o
    gobierna la entrada--, de modo que la bandera `h_o_fuera_de_rango` queda
    en False y el bloqueo «metodo no evaluable» ya no se produce. La
    compuerta se conserva como GUARDIA del resultado sin perfil, que solo un
    `ResultadoHidraulico` armado a mano puede traer: su rama de expediente y
    su silencio con perfil los fijan `test_ext3_regimen_barril` y
    `test_ea_perfil_lamina` llamandola directamente, para que una mutacion
    que la difiriera siempre no sobreviva. (Hasta E-A tampoco se alcanzaba
    a nivel de expediente, por otra razon: V1/V2 lanzaban antes.)
    """
    if not informe.dimensionado:
        return
    hidraulica = informe.resultado.resultado_hidraulico
    if not hidraulica.h_o_fuera_de_rango:
        return
    exc = MetodoNoEvaluableError(
        que="HW",
        procedimiento=M5.PROCEDIMIENTO_PERFIL_LAMINA,
        motivo=(f"el control de SALIDA gobierna y HW/D_salida = "
                f"{_fmt(hidraulica.HW_sobre_D_salida)} queda por debajo de "
                f"{_fmt(H_O_HW_SOBRE_D_MIN, DECIMALES_FACTOR)}, donde HDS-5 "
                f"(pag. impresa 3.24) dice que la aproximacion "
                f"h_o = max(TW, (y_c + D)/2) no debe usarse; el HW publicado "
                f"no es un resultado del metodo. Subir de diametro solo baja "
                f"HW/D, y por eso no es un incumplimiento"),
        id_punto=informe.punto.id)
    informe.bloqueos.append(replace(
        _bloqueo(FASE_DISENO, "carga HW bajo control de salida (h_o, Sec. 4.3)",
                 exc),
        diferido_por_alcance=alcance in ALCANCES_QUE_DIFIEREN_METODO_NO_EVALUABLE))


def correr_punto(punto: PuntoCritico, externos: DatosExternos,
                 alcance: str = ALCANCE_EXPEDIENTE,
                 hidrologia: Optional[EntradaHidrologica] = None,
                 tramo: Optional[Any] = None) -> InformePunto:
    """
    El pipeline de un punto (`_correr_punto`), con las opciones de la obra y
    la embocadura del marco DECLARADA POR PUNTO si la hay.

    --- generalizar-opciones-obra --- Lo primero es llenar
    `PuntoCritico.opciones` con lo que la obra declara en --datos-externos
    (`opciones_de_la_obra`): el conducto, los barriles, la embocadura, el
    canto del marco, el borde libre y la carga de velocidad del canal. Viajan
    con el punto, de modo que M2, M5, M7, M8 y M9 los leen como dato del
    punto; ninguno se fija como variable de contexto ni como declaracion en
    caliente. Los avisos de expediente que dicen que la obra los declaro se
    anotan al final (`_avisar_opciones_de_la_obra`).

    --- VE-7 (lote A, A2; triaje VE-7 de Fable) --- `embocadura_cajon_del_
    punto` ({"carta", "ke"}) pisa en caliente 'embocadura_cajon' y
    'ke_entrada_cajon' mientras corre ESTE punto de la Familia C
    (`ca.establecer_valor_dinamico`, la misma guardia que `--declarar`), y
    al salir -- tambien con excepcion -- el proceso vuelve a lo que habia: la
    declaracion en caliente previa, o el archivo (`try/finally`). En otra
    familia no se aplica (el tubo no lee esas filas) y se avisa.
    """
    punto = replace(punto, opciones=opciones_de_la_obra(punto, externos))
    informe = _correr_punto_con_embocadura(punto, externos, alcance,
                                           hidrologia, tramo)
    _avisar_opciones_de_la_obra(informe, punto)
    return informe


def opciones_de_la_obra(punto: PuntoCritico,
                        externos: DatosExternos) -> OpcionesDeObra:
    """
    --- generalizar-opciones-obra --- Lo que la obra declara en
    --datos-externos, como `OpcionesDeObra`. Los datos ya pasaron la puerta
    (`_dato_externo`): aqui solo se reparten, y cada uno a las familias que
    lo usan (`FAMILIAS_QUE_USAN`): el borde libre y la carga de velocidad son
    del canal (Familia C) y la bandera del marco es de las Familias A y B (la
    C siempre es marco). En otra familia el dato no se aplica, igual que
    antes de esta rama; el pre-vuelo ya avisa de un dato que la familia no
    usa.
    """
    def de_la_familia(clave: str) -> Optional[Any]:
        familias = FAMILIAS_QUE_USAN.get(clave)
        if familias is not None and punto.familia not in familias:
            return None
        return externos.valor(punto.id, clave)

    marco = de_la_familia(CLAVE_CONDUCTO_MARCO)
    barriles = de_la_familia(CLAVE_N_BARRILES_DEL_PUNTO)
    embocadura = de_la_familia(CLAVE_EMBOCADURA_DEL_PUNTO)
    espesor = de_la_familia(CLAVE_ESPESOR_PARED_DEL_PUNTO)
    borde_libre = de_la_familia(CLAVE_BORDE_LIBRE_CANAL_DEL_PUNTO)
    hv_canal = de_la_familia(CLAVE_CARGA_VELOCIDAD_CANAL)
    return OpcionesDeObra(
        conducto_marco=None if marco is None else bool(marco),
        n_barriles=None if barriles is None else int(barriles),
        embocadura=None if embocadura is None else str(embocadura),
        espesor_pared_cajon_m=None if espesor is None else float(espesor),
        borde_libre_canal_m=(None if borde_libre is None
                             else float(borde_libre)),
        carga_velocidad_canal_m=None if hv_canal is None else float(hv_canal),
        carta_cajon_declarada=(
            externos.valor(punto.id, CLAVE_EMBOCADURA_CAJON_DEL_PUNTO)
            is not None),
        perfil_via=externos.valor(punto.id, CLAVE_PERFIL_VIA),
        losa_portante=externos.valor(punto.id, CLAVE_LOSA_PORTANTE),
        via_de_entrada_confina_embalse=externos.valor(
            punto.id, CLAVE_VIA_CONFINA_EMBALSE),
        caja_entrada=_caja_de_la_obra(punto, de_la_familia, embocadura),
        origen_cota_fondo_entrada=_origen_de_la_cota_de_entrada(
            punto, externos.valor(punto.id,
                                  CLAVE_ORIGEN_COTA_ENTRADA_DEL_PUNTO)),
        losa_arriostrante=_losa_de_la_obra(
            punto, externos.valor(punto.id, CLAVE_LOSA_ARRIOSTRANTE),
            de_la_familia(CLAVE_CAJA_ENTRADA)),
        **_serie_de_la_obra(punto, de_la_familia(CLAVE_SECCIONES_DEL_PUNTO),
                            marco),
    )


def _origen_de_la_cota_de_entrada(
        punto: PuntoCritico,
        declarado: Optional[OrigenDeCotaDeEntrada],
) -> Optional[OrigenDeCotaDeEntrada]:
    """
    --- aud2 (pre-vuelo de iter17) --- El origen de la cota de la columna,
    solo si la fila la trae: declarar de donde sale una cota que el CSV no
    tiene (la que pondria la regla de 'origen_cota_fondo_entrada') es
    `DatoInvalidoError` con el campo, porque esa cota no es de la columna.
    """
    if declarado is not None and punto.cota_fondo_entrada is None:
        raise DatoInvalidoError(
            CLAVE_ORIGEN_COTA_ENTRADA_DEL_PUNTO, valor=declarado.tipo,
            id_punto=punto.id,
            motivo="la fila no trae `cota_fondo_entrada`: el origen se "
                   "declara para la cota de la columna, y sin ella la cota "
                   "sale de la regla del criterio "
                   f"'{M5.CRITERIO_ORIGEN_COTA_ENTRADA}'")
    return declarado


def _serie_de_la_obra(punto: PuntoCritico, declarada: Optional[Any],
                      marco: Optional[Any]) -> dict:
    """
    --- cierre C1 --- La serie de marcos de la obra para `OpcionesDeObra`.
    En las Familias A y B exige el marco declarado
    (`conducto_marco_del_punto` = true): sin el, la obra prueba tubos y la
    serie no se aplicaria a nada, que es un dato que no se usa y que la
    memoria no podria explicar. `DatoInvalidoError` con el campo.
    """
    if declarada is None:
        return {}
    if punto.familia is not Familia.C and marco is not True:
        raise DatoInvalidoError(
            CLAVE_SECCIONES_DEL_PUNTO, valor=declarada, id_punto=punto.id,
            motivo=f"la obra declara una serie de MARCOS y es de la Familia "
                   f"{punto.familia.value} sin '{CLAVE_CONDUCTO_MARCO}' = "
                   "true: con tubos la serie no se aplica. Declarar el "
                   "marco o quitar la serie")
    return {"secciones_cajon": declarada["serie"],
            "motivo_secciones_cajon": declarada["motivo"]}


def _caja_de_la_obra(punto: PuntoCritico, de_la_familia,
                     embocadura: Optional[Any]) -> Optional[CajaEntrada]:
    """
    --- caja de entrada (paso 4) --- La caja de entrada de la obra, solo en
    las Familias A y B (`FAMILIAS_QUE_USAN`). El conducto entra a la caja por
    su pared, que hace de muro de cabecera: el extremo cortado al talud
    (mitered) no tiene donde apoyarse, y declararlo junto a la caja es
    `DatoInvalidoError` (la busqueda no lo prueba en una obra con caja:
    `M2.alternativas_de_la_obra`).
    """
    caja = de_la_familia(CLAVE_CAJA_ENTRADA)
    if caja is not None and str(embocadura) == EMBOCADURA_MITERED:
        raise DatoInvalidoError(
            CLAVE_EMBOCADURA_DEL_PUNTO, valor=embocadura, id_punto=punto.id,
            motivo=f"la obra declara caja de entrada ('{CLAVE_CAJA_ENTRADA}'):"
                   " el conducto entra por la pared de la caja, que hace de "
                   "cabezal, y no puede ir cortado al talud")
    return caja


def _losa_de_la_obra(punto: PuntoCritico, losa: Optional[LosaArriostrante],
                     caja: Optional[CajaEntrada]
                     ) -> Optional[LosaArriostrante]:
    """
    --- cierre de E4/E5 (D1) --- La losa que arriostra los aleros. La boca de
    entrada con caja no tiene aleros: declararla ahi es `DatoInvalidoError`.
    """
    if (losa is not None and caja is not None
            and "entrada" in losa.extremos):
        raise DatoInvalidoError(
            CLAVE_LOSA_ARRIOSTRANTE, valor=losa.extremos, id_punto=punto.id,
            motivo="la entrada es una caja: no hay aleros que arriostrar; "
                   "declarar 'extremos': [\"salida\"]")
    return losa


def _avisar_opciones_de_la_obra(informe: InformePunto,
                                punto: PuntoCritico) -> None:
    """
    Los avisos de expediente que dicen que la obra declaro sus opciones: que
    prueba el marco, el borde libre y la carga de velocidad del canal con que
    corrieron VC1 y VC3, y el canto del marco. Son datos de la obra y no
    eligen nada por su cuenta; el aviso dice de donde salio el numero.
    """
    opciones = punto.opciones
    avisos = informe.avisos_de_expediente
    if (opciones.origen_cota_fondo_entrada is not None
            and opciones.origen_cota_fondo_entrada.de_proyecto):
        avisos.append(
            f"{punto.id}: la cota de fondo de entrada del CSV es de PROYECTO, "
            f"no una nivelacion ('{CLAVE_ORIGEN_COTA_ENTRADA_DEL_PUNTO}': "
            f"{opciones.origen_cota_fondo_entrada.fuente})")
    if opciones.conducto_marco:
        avisos.append(
            f"{punto.id}: prueba el marco de concreto en lugar de los "
            f"tubos ('{CLAVE_CONDUCTO_MARCO}' = true)")
    if opciones.borde_libre_canal_m is not None:
        avisos.append(
            f"{punto.id}: VC1 con el borde libre del canal declarado por punto "
            f"('{CLAVE_BORDE_LIBRE_CANAL_DEL_PUNTO}' = "
            f"{opciones.borde_libre_canal_m:.3f} m), en lugar del criterio "
            f"'{CRITERIO_BORDE_LIBRE_CANAL}'")
    if opciones.carga_velocidad_canal_m is not None:
        avisos.append(
            f"{punto.id}: VC3 compara energias: suma aguas abajo la carga de "
            f"velocidad del canal ('{CLAVE_CARGA_VELOCIDAD_CANAL}' = "
            f"{opciones.carga_velocidad_canal_m:.3f} m)")
    if opciones.espesor_pared_cajon_m is not None:
        avisos.append(
            f"{punto.id}: espesor de pared del marco declarado por punto "
            f"('{CLAVE_ESPESOR_PARED_DEL_PUNTO}' = "
            f"{opciones.espesor_pared_cajon_m:.2f} m)")
    if opciones.secciones_cajon is not None:
        avisos.append(
            f"{punto.id}: la obra declara su serie de marcos "
            f"('{CLAVE_SECCIONES_DEL_PUNTO}' = "
            + " ; ".join(f"{B:.2f} x {H:.2f}"
                         for B, H in opciones.secciones_cajon)
            + f"), en lugar de la serie del proyecto: "
            f"{opciones.motivo_secciones_cajon}")
    if opciones.n_barriles is not None:
        avisos.append(
            f"{punto.id}: la obra declara sus barriles "
            f"('{CLAVE_N_BARRILES_DEL_PUNTO}' = {opciones.n_barriles}): tubos "
            "en paralelo o celdas del marco, cada uno con Q/N")
    if opciones.embocadura is not None:
        avisos.append(
            f"{punto.id}: la obra declara su embocadura "
            f"('{CLAVE_EMBOCADURA_DEL_PUNTO}' = {opciones.embocadura}); el "
            "cabezal y la proteccion de entrada la siguen")
    if opciones.perfil_via is not None:
        s = [p[0] for p in opciones.perfil_via.puntos]
        avisos.append(
            f"{punto.id}: la cobertura se revisa en los "
            f"{len(s)} puntos del perfil de la via sobre el conducto "
            f"('{CLAVE_PERFIL_VIA}', de {s[0]:.2f} a {s[-1]:.2f} m desde la "
            "boca de entrada), con la clave a la pendiente del conducto")
        # --- arreglos de fallas (auditoria de la fase B) --- un perfil mas
        # largo que el conducto quiere decir que la longitud no es la de la
        # obra (pasa bajo otra calzada, o la plataforma no es la del eje): la
        # clave se extrapola mas alla de la salida y el cabezal de salida
        # queda bajo la calzada.
        L = (getattr(informe.geometria, "longitud_m", None)
             if informe.geometria is not None else None)
        if L is not None and max(s) > L + TOL_UMBRAL_NORMATIVO:
            avisos.append(
                f"{punto.id}: el perfil de la via llega a {max(s):.2f} m de "
                f"la boca de entrada y el conducto mide {L:.2f} m: la "
                "cobertura se revisa con la clave extrapolada mas alla de la "
                "salida y el cabezal de salida quedaria bajo la calzada. "
                "Declarar la longitud de la obra ('longitud_m').")
    if opciones.losa_portante:
        avisos.append(
            f"{punto.id}: la losa superior del marco soporta el pavimento y "
            f"la obra lleva losas de aproximacion ('{CLAVE_LOSA_PORTANTE}' = "
            "true): V4 admite el agua bajo el techo interior en lugar del "
            "resguardo bajo la subrasante (excepcion condicionada)")
    if opciones.via_de_entrada_confina_embalse:
        avisos.append(
            f"{punto.id}: la obra declara que la calzada del extremo de "
            f"entrada confina el embalse ('{CLAVE_VIA_CONFINA_EMBALSE}' = "
            "true): con el perfil de la via, V4 mide el agua contra la "
            "subrasante de esa calzada, con tope en la del cruce con el eje"
            + ("" if opciones.perfil_via is not None else
               "; SIN perfil de la via la declaracion no tiene calzada que "
               "leer y V4 se mide en el cruce"))
    if opciones.caja_entrada is not None:
        c = opciones.caja_entrada
        avisos.append(
            f"{punto.id}: la entrada es una caja ('{CLAVE_CAJA_ENTRADA}': "
            f"{c.ancho_interior_m:.2f} x {c.largo_interior_m:.2f} m libres, "
            f"borde a {c.cota_borde:.3f} msnm, alimentada por "
            f"{c.alimentacion.replace('_', ' ')}"
            + (f"; {c.fuente}" if c.fuente else "") + "): reemplaza al "
            "cabezal de entrada, y V4 y V5 juzgan el nivel aguas arriba de "
            "la caja")


def _correr_punto_con_embocadura(punto: PuntoCritico, externos: DatosExternos,
                                 alcance: str = ALCANCE_EXPEDIENTE,
                                 hidrologia: Optional[EntradaHidrologica] = None,
                                 tramo: Optional[Any] = None) -> InformePunto:
    """La parte de `correr_punto` que aplica la embocadura del marco."""
    declarada = externos.valor(punto.id, CLAVE_EMBOCADURA_CAJON_DEL_PUNTO)
    if declarada is None:
        return _correr_punto(punto, externos, alcance, hidrologia, tramo)
    if punto.familia is not Familia.C:
        informe = _correr_punto(punto, externos, alcance, hidrologia, tramo)
        informe.avisos_de_expediente.append(
            f"{punto.id}: '{CLAVE_EMBOCADURA_CAJON_DEL_PUNTO}' es la "
            "embocadura de un MARCO (Tablas A.1 y C.2 del HDS-5) y el punto "
            f"es de la Familia {punto.familia.value}: no se aplica")
        return informe
    previos = ca.valores_dinamicos()
    try:
        for campo in CAMPOS_DE_LA_EMBOCADURA_DEL_PUNTO:
            ca.establecer_valor_dinamico(CRITERIO_DE_CAMPO_EMBOCADURA[campo],
                                         declarada[campo])
        return _correr_punto(punto, externos, alcance, hidrologia, tramo,
                             embocadura_del_punto=dict(declarada))
    finally:
        for criterio in CRITERIO_DE_CAMPO_EMBOCADURA.values():
            if criterio in previos:
                ca.establecer_valor_dinamico(criterio, previos[criterio])
            else:
                ca.quitar_valor_dinamico(criterio)


# El orden en que se aplican: la carta elige la fila del ke (R4).
CAMPOS_DE_LA_EMBOCADURA_DEL_PUNTO: Tuple[str, ...] = ("carta", "ke")


def _correr_punto(punto: PuntoCritico, externos: DatosExternos,
                  alcance: str = ALCANCE_EXPEDIENTE,
                  hidrologia: Optional[EntradaHidrologica] = None,
                  tramo: Optional[Any] = None, *,
                  embocadura_del_punto: Optional[dict] = None
                  ) -> InformePunto:
    """
    El pipeline de un punto, de la Fase 2 a la Fase 10. Cada etapa corre si su
    insumo existe; si no, queda registrada como bloqueo y las que no dependen
    de ella siguen (la Fase 10 no necesita el diametro, por ejemplo).

    Con alcance de perfil, la Fase 5 difiere V5 y V8 (ver
    `_verificador_perfil`) y de la Fase 8 se difiere SOLO lo que no decide si
    el escalon existe --la cama de apoyo y la demanda del marco, ver
    `_diferir_fase_8`--: desde T-5 la clase, la plancha o el perfil del
    conducto se verifican tambien a perfil (filas F8.* de la Fase 5 y
    `_fase_8_conducto`). Y en los dos alcances,
    tras el bucle de MD, la compuerta de h_o (`_compuerta_metodo_h_o`, EXT-3):
    un punto dimensionado bajo control de salida con HW/D < 0.75 y SIN perfil
    de la lamina lleva el bloqueo «metodo no evaluable», diferido solo a
    nivel de perfil; con el perfil que M4 emite desde E-A, no se alcanza.
    """
    informe = InformePunto(punto=punto,
                           embocadura_cajon_del_punto=embocadura_del_punto)
    # --- T-2 --- La declaracion del acceso de mantenimiento, si la hay: no
    # depende de ninguna fase y se anota antes que nada, para que viaje
    # tambien en el punto que no llega a dimensionarse.
    informe.acceso_mantenimiento = externos.dato(punto.id,
                                                 CLAVE_ACCESO_MANTENIMIENTO)
    # --- VE-5 (ficha T8-11) --- Los techos de transcripcion de los datos de
    # la Fase 6, por la misma razon: son datos del punto y no dependen de
    # ninguna fase, de modo que se avisan tambien en el punto que no llega a
    # dimensionarse. Por `_etapa`: un techo mal declarado es un `Bloqueo`.
    informe.avisos_de_transcripcion = _etapa(
        informe.bloqueos, FASE_PROTECCION, "techos de transcripcion",
        lambda: avisos_de_transcripcion(
            lambda clave: externos.valor(punto.id, clave))) or []

    _completar_s_cauce(informe, externos)

    # La Fase 1-bis va DESPUES de la 2 porque el caudal calculado necesita su
    # TR, y se llama aunque la 2 no cierre: el caudal declarado y su aviso se
    # anotan igual (T-1). La durabilidad (T-4) corre para todo punto que pasa
    # la Fase 2, tenga caudal o no: no lo necesita.
    clasificado = _fase_2(informe, externos)
    con_caudal = _fase_hidrologia(informe, externos, hidrologia)
    _fase_procedencia_caudal(informe, externos)
    if clasificado:
        _fase_durabilidad(informe, externos)
    # --- VE-5 (catlic) --- la Fase 0-bis, a expediente: no depende del
    # dimensionado (el riesgo es del terreno de fundacion y del terraplen).
    if clasificado and not _difiere(alcance, "ML_licuefaccion"):
        _fase_licuefaccion(informe, externos)
    elif clasificado:
        informe.bloqueos.append(Bloqueo(
            fase=FASE_LICUEFACCION,
            etapa=(f"Fase 0-bis diferida al expediente (alcance "
                   f"{ALCANCE_PERFIL})"),
            tipo=TipoDeBloqueo.DIFERIDO_POR_ALCANCE,
            mensaje=MENSAJE_LICUEFACCION_DIFERIDA,
            diferido_por_alcance=True))
    if clasificado and con_caudal:
        _fase_diseno(informe, externos, alcance, hidrologia)
        _compuerta_metodo_h_o(informe, alcance)
        if informe.dimensionado:
            _fase_6(informe, externos)
            _fase_7(informe, externos)
            _fase_7_canales(informe, externos)
            _fase_6_socavacion(informe, externos)
            _fase_8_conducto(informe)
            # --- desempeño de la licuacion --- V7-L, con la Fase 0-bis.
            if not _difiere(alcance, "ML_licuefaccion"):
                _fase_flotacion_licuada(informe, externos)
            if _difiere(alcance, "M8_estructural"):
                _diferir_fase_8(informe)
            else:
                _fase_8(informe)
            # --- T-7a --- la Fase 9 del punto, solo a expediente (a perfil
            # la difiere entera `_cabezal_diferido`, una vez por corrida).
            if not _difiere(alcance, "M9_cabezal"):
                _fase_9(informe, externos)
                # --- VE-6 --- la pasada de refinamiento del control de
                # salida con la longitud entre cabezales (item 22).
                _fase_9_refinamiento(informe, externos)
            # --- aud2 M-06 --- una fila A6 que la clase de exposicion
            # decidiria (portico, losas de aproximacion, cabezal, caja) y la
            # clase sin valor: bloqueo por criterio pendiente, con el diseño
            # final (las busquedas no se cortan a mitad).
            _etapa(informe.bloqueos, FASE_ESTRUCTURAL,
                   ETAPA_CLASE_DE_EXPOSICION,
                   lambda: exigir_clase_de_exposicion(
                       tuple(v for _f, v in informe.verificaciones()),
                       informe.punto.id))
            # --- VE-5 met --- los metrados leen el cabezal: van detras. Lo
            # decide el dato que consulta tambien el pre-vuelo (VE-6).
            if not consumo_diferido(alcance, "M12_metrados"):
                _fase_11_metrados(informe)
    # --- VE-5 met --- la fila del cuadro de compatibilidad, de todo punto.
    _fase_11_compatibilidad(informe)
    # --- T-9 (correcciones) --- El tramo de cuneta (y con el VB1) es de la
    # alcantarilla de alivio que la Fase 2 clasifico como alcantarilla: la
    # que no paso la Fase 2 ya tiene su bloqueo, y una de luz >= 6 m es
    # puente, fuera del alcance. `tramo` llega como funcion para que el
    # extremo --que lee el criterio de la decision C-- solo se resuelva
    # para esas.
    informe.fase_2_cerrada = clasificado
    es_alivio = punto.familia in familias_que_usan("inicio_tramo_cuneta_km")
    _fase_10(informe, externos, hidrologia,
             (tramo() if callable(tramo) else tramo)
             if clasificado and es_alivio else None)
    return informe


# ===========================================================================
# --- VE-5 met --- Fase 11, entregables 8 y 9
# ===========================================================================

def _fase_11_compatibilidad(informe: InformePunto) -> None:
    """
    La fila del CUADRO DE COMPATIBILIDAD RASANTE-ALCANTARILLA del punto (v8
    Fase 11, entregable 9: «salida de 7.A»), con el tamizado de la seccion
    adoptada; sin el, con el delta del «no factible» de MD o con el motivo
    por el que el punto no llego a 7.A. Corre en los dos alcances: 7.A es de
    perfil.
    """
    g = informe.geometria
    r = informe.resultado
    seccion = ("" if r is None or r.seccion is None or r.material is None
               else f"{r.material.tipo.value} {r.seccion.etiqueta()}")
    if g is not None:
        informe.compatibilidad_rasante = M12.fila_compatibilidad(
            punto=informe.punto, tamizado=g.tamizado,
            cota_salida=g.cota_salida, seccion=seccion)
        return
    delta = next((b.delta_rasante_m for b in informe.bloqueos
                  if b.tipo is _TipoDeBloqueo.DISENO_NO_FACTIBLE
                  and b.delta_rasante_m is not None), None)
    # --- VE-6 (dictamen Fable) --- el primer bloqueo NO diferido de una
    # fase que lleva a 7.A; si no hay ninguno, el texto por defecto de M12.
    motivo = next((f"detenido en {b.fase}, {b.etapa}"
                   for b in informe.bloqueos
                   if not b.diferido_por_alcance
                   and b.fase in FASES_QUE_LLEVAN_A_7A), "")
    informe.compatibilidad_rasante = M12.fila_compatibilidad(
        punto=informe.punto, delta_no_factible=delta, seccion=seccion,
        motivo=motivo)


def _armado_de_la_rapida(canal):
    """--- aud3 (cierre) --- El acero de la rapida con bloques del canal."""
    if canal.rapida is None:
        return None
    r = canal.rapida.rapida
    return armado_minimo_de_losa(
        elemento="rapida con bloques", posicion="rapida: losa y muros",
        espesor=r.espesor_concreto_m,
        ancho=r.ancho_m + 2 * r.espesor_concreto_m)


def _sin_cabezal_no_hay_metrado(informe: InformePunto) -> None:
    """
    --- VE-6 (dictamen Fable) --- Lanza la falta del cabezal para el metrado,
    con la remision al bloqueo que la explica: el primero no diferido de la
    Fase 9 o, si no lo hay, el primero de una fase que lleva a 7.A.
    """
    previo = next((b for b in informe.bloqueos
                   if b.fase == FASE_CABEZAL and not b.diferido_por_alcance),
                  None)
    if previo is None:
        previo = next((b for b in informe.bloqueos
                       if b.fase in FASES_QUE_LLEVAN_A_7A
                       and not b.diferido_por_alcance), None)
    remision = (f"vease el bloqueo de {previo.fase}, {previo.etapa}"
                if previo is not None else
                f"{FASE_CABEZAL} no propuso cabezal para el punto")
    raise DatoFaltanteError(
        "cabezal", id_punto=informe.punto.id,
        detalle=f"{MENSAJE_METRADOS_SIN_CABEZAL}: {remision}")


def _fase_11_metrados(informe: InformePunto) -> None:
    """
    Los METRADOS del punto referidos al EG-2013 (v8 Fase 11, entregable 8),
    renglon por renglon con `M12_metrados`, sobre la geometria FINAL: la
    seccion adoptada, las cotas de 7.B, el cabezal de la Fase 9 con su
    armado y la proteccion de la Fase 6. Cada rubro es una etapa: lo que no
    se puede medir (un criterio [A] sin declarar, el nivel freatico que
    falta) queda como `Bloqueo` de FASE_METRADOS y los demas rubros siguen.
    Sin cabezal no hay metrado: la longitud del barril entre caras
    exteriores es la de la Fase 9. Y desde el dictamen Fable de VE-6 eso no
    se calla: un punto dimensionado sin cabezal lleva su propio `Bloqueo` de
    FASE_METRADOS («metrados no medidos: sin cabezal»), que remite al de la
    Fase 9 o, si la 9 no llego a correr, al que dejo al punto sin 7.B.
    """
    c, r, g = informe.cabezal, informe.resultado, informe.geometria
    if r is None or not r.aceptado:
        return
    if c is None or g is None:
        _etapa(informe.bloqueos, FASE_METRADOS, ETAPA_METRADOS_SIN_CABEZAL,
               lambda: _sin_cabezal_no_hay_metrado(informe))
        return
    material, seccion = r.material, r.seccion
    celdas = r.resultado_hidraulico.numero_celdas
    t = g.tamizado.espesor_pared
    renglones: List[Any] = []

    def _rubro(etapa: str, fn) -> None:
        res = _etapa(informe.bloqueos, FASE_METRADOS, etapa, fn)
        if res:
            renglones.extend(res)

    # --- arreglos de fallas (punto 2) --- con la cartela que el portico
    # adopto, si la hay.
    portico_c = getattr(informe.estructural, "portico", None)
    cartela = (0.0 if portico_c is None
               else portico_c.geometria.cartela_m)
    # --- segunda auditoria Fable (M-08) --- y con el f'c con que se armo
    # el portico, la clase del concreto del marco.
    _rubro(ETAPA_METRADO_CONDUCTO, lambda: M12.renglones_conducto(
        material=material, seccion=seccion, celdas=celdas, espesor=t,
        cabezal=c, S=g.S_conducto, cartela_m=cartela,
        fc_mpa=None if portico_c is None else portico_c.fc_mpa))
    _rubro(ETAPA_METRADO_EXCAVACION, lambda: M12.renglones_excavacion(
        punto=informe.punto_de_calculo, material=material, seccion=seccion,
        celdas=celdas, espesor=t, cabezal=c,
        cota_solera_entrada=g.cota_entrada.valor,
        cota_solera_salida=g.cota_salida,
        espesor_manto=ML.espesor_del_manto(informe.suelo_lateral_declarado)))
    _rubro(ETAPA_METRADO_CONCRETO, lambda: M12.renglones_concreto_cabezales(
        cabezal=c, seccion=seccion, celdas=celdas, espesor=t))
    _rubro(ETAPA_METRADO_ACERO,
           lambda: M12.renglones_acero_cabezales(cabezal=c))
    # --- paso 4 --- la caja de entrada, en lugar del cabezal de entrada.
    if c.caja_entrada is not None:
        _rubro(M12.ETAPA_METRADO_CAJA, lambda: M12.renglones_caja_entrada(
            cabezal=c, seccion=seccion, celdas=celdas))
    _rubro(ETAPA_METRADO_LOSA, lambda: M12.renglones_losa_entrega(cabezal=c))
    # --- aud3 M-1 y M-3 --- el enrocado se ajusta al canal de salida.
    canal_salida = next((x for x in informe.canales
                         if x.canal.extremo == MC.EXTREMO_CANAL_SALIDA), None)
    if informe.proteccion is not None:
        _rubro(ETAPA_METRADO_PROTECCION,
               lambda: M12.renglones_proteccion_salida(
                   proteccion=informe.proteccion, seccion=seccion,
                   celdas=celdas, canal=canal_salida))
        # --- aud3 m-2 --- y la excavacion que lo aloja.
        _rubro(ETAPA_METRADO_EXCAVACION_ENROCADO,
               lambda: M12.renglones_excavacion_enrocado(
                   punto=informe.punto_de_calculo,
                   proteccion=informe.proteccion, seccion=seccion,
                   celdas=celdas, cota_solera=g.cota_salida,
                   canal=canal_salida))
        # --- aud3 (cierre) --- y el corte que enrasa su final.
        if informe.proteccion.enrase is not None:
            _rubro(ETAPA_METRADO_ENRASE, lambda: M12.renglones_enrase_enrocado(
                punto=informe.punto_de_calculo,
                proteccion=informe.proteccion, seccion=seccion,
                celdas=celdas, cota_solera=g.cota_salida,
                Q=informe.caudal.Q_m3s,
                canal=canal_salida))
    # --- canales excavados --- el corte, el DME y el revestimiento de cada
    # canal declarado.
    for canal in informe.canales:
        _rubro(ETAPA_METRADO_CANAL[canal.canal.extremo],
               lambda canal=canal: M12.renglones_canal(
                   canal, _armado_de_la_rapida(canal)))
    # --- VE-7 lote B, B6 --- el acero del portico del marco, si se armo.
    portico = getattr(informe.estructural, "portico", None)
    if portico is not None:
        _rubro(M12.ETAPA_ACERO_PORTICO, lambda: M12.renglones_acero_portico(
            portico=portico, cabezal=c, S=g.S_conducto))
    # --- cierre C2 --- lo que hasta el cierre salia «no medido»: el relleno
    # para estructuras (502.A), la cama del marco con el reemplazo del
    # estudio de suelos, y el revestimiento del talud de la entrada si la
    # Fase 6 lo pide.
    cotas = dict(material=material, seccion=seccion, celdas=celdas,
                 espesor=t, cabezal=c,
                 cota_solera_entrada=g.cota_entrada.valor,
                 cota_solera_salida=g.cota_salida)
    _rubro(ETAPA_METRADO_RELLENO, lambda: M12.renglones_relleno_estructuras(
        punto=informe.punto_de_calculo, **cotas))
    _rubro(ETAPA_METRADO_CAMA, lambda: M12.renglones_cama_y_reemplazo(
        **cotas))
    # --- cierre de E4/E5 --- el afirmado bajo los cabezales, la geomalla de
    # la capa y el acero de la losa que arriostra los aleros.
    _rubro(ETAPA_METRADO_REEMPLAZO_CABEZALES,
           lambda: M12.renglones_reemplazo_cabezales(
               punto=informe.punto_de_calculo, cabezal=c)
           + M12.renglones_geomalla(**cotas))
    _rubro(ETAPA_METRADO_LOSA_ARRIOSTRANTE,
           lambda: M12.renglones_acero_losa_arriostrante(
               cabezal=c,
               losa=informe.punto_de_calculo.opciones.losa_arriostrante))
    if informe.proteccion_entrada is not None:
        _rubro(ETAPA_METRADO_REVESTIMIENTO,
               lambda: M12.renglones_revestimiento_entrada(
                   proteccion_entrada=informe.proteccion_entrada, cabezal=c,
                   HW=r.resultado_hidraulico.HW))
    # --- losas de aproximacion (M8b) --- su concreto y su acero.
    losa_portante = getattr(informe.estructural, "losa_portante", None)
    if losa_portante is not None:
        _rubro(M12.ETAPA_METRADO_LOSA_PORTANTE,
               lambda: M12.renglones_losa_portante(
                   losa_portante=losa_portante, portico=portico))
    # --- VE-7 lote B, B7 --- lo que no se metra, renglon por renglon; desde
    # el cierre C2, solo la distribucion del marco sin armar.
    for elemento in M12.RENGLONES_NO_MEDIDOS:
        # paso 3: la distribucion se mide con el portico que la diseña.
        if elemento == M12.NO_MEDIDO_DISTRIBUCION and not (
                portico is not None and portico.distribucion_obligatoria
                and not portico.distribucion):
            continue
        _rubro(M12.etapa_no_medido(elemento),
               lambda e=elemento: M12.renglon_no_medido(
                   e, id_punto=informe.punto.id))
    avisos: List[str] = []
    if material.forma is FormaSeccion.RECTANGULAR and portico is None:
        avisos.append(AVISO_ACERO_DEL_MARCO)
    for renglon in renglones:
        avisos.extend(a for a in renglon.avisos if a not in avisos)
    informe.metrado = MetradoDelPunto(id_punto=informe.punto.id,
                                      renglones=tuple(renglones),
                                      avisos=tuple(avisos))


# ===========================================================================
# Fase 9 - Cabezal (del proyecto, no del punto)
# ===========================================================================

def correr_cabezal() -> InformeCabezal:
    """
    Las piezas de Fase 9 que se sostienen solas y son del PROYECTO: la
    cadena sismica de 9.2, el K_AE de Mononobe-Okabe, los recubrimientos de
    9.4 y las cuantias minimas de referencia de E.060. --- T-7a --- La
    geometria del cabezal ya no esta aqui: es de cada punto
    (`_fase_9`, `M9.cabezal_del_punto`), y `correr` deja en
    `InformeCabezal.por_punto` solo la suma.

    La tabla de estabilidad E1-E5 no se ensambla aqui: ver
    NOTA_ESTABILIDAD_CABEZAL.
    """
    informe = InformeCabezal()
    informe.cadena = _etapa(informe.bloqueos, FASE_CABEZAL,
                            "cadena sismica (9.2)", cadena_sismica)
    # --- T-7b --- EL K_AE YA NO ES «DEL PROYECTO». Depende de la pendiente
    # del relleno, que sale de la geometria de CADA cabezal, y de su angulo
    # de friccion sobre el plano de empuje: lo calcula el ensamble de cada
    # punto (`M9.cargas_del_cabezal`) y lo imprime con su paso 9.2.4. La
    # etapa «K_AE de Mononobe-Okabe (9.2)» que corria aqui con cuatro
    # criterios de corredor se retira; `InformeCabezal.mononobe_okabe` queda
    # en None y `M9.k_ae_del_proyecto` se conserva como formula con sus
    # tests, sin llamador.
    for condicion in RECUBRIMIENTO:
        recubrimiento = _etapa(
            informe.bloqueos, FASE_CABEZAL,
            f"recubrimiento de diseno '{condicion}' (9.4)",
            lambda c=condicion: recubrimiento_de_diseno(condicion=c))
        if recubrimiento is not None:
            informe.recubrimientos.append(recubrimiento)
    for direccion in DIRECCIONES_CUANTIA_MURO:
        cuantia = _etapa(informe.bloqueos, FASE_CABEZAL,
                         f"cuantia minima {direccion} (9.4, referencia)",
                         lambda d=direccion: cuantia_minima(direccion=d))
        if cuantia is not None:
            informe.cuantias[direccion] = cuantia

    notas = list(condicion_normativa_cabezal())
    notas.append(NOTA_ESTABILIDAD_CABEZAL)
    # Por que el minimo de cuantia se aplica entero: E.060 lo deja exceptuar
    # en muros de contencion y este expediente no ejerce la excepcion. Sin
    # esta linea la memoria presentaba el minimo como inexcusable, que es
    # afirmar de la norma algo que la norma no dice (NOR-E060-01).
    notas.append(nota_excepcion_refuerzo_minimo())
    aviso = _etapa(informe.bloqueos, FASE_CABEZAL,
                   "aviso de ambiente corrosivo (9.4)", aviso_ambiente_corrosivo)
    if aviso is not None:
        notas.append(aviso)
    informe.notas = tuple(notas)
    return informe


def _cabezal_diferido() -> InformeCabezal:
    """La Fase 9 entera como diferida por alcance, con su constancia."""
    informe = InformeCabezal()
    informe.bloqueos.append(Bloqueo(
        fase=FASE_CABEZAL,
        etapa=f"Fase 9 completa diferida al expediente (alcance {ALCANCE_PERFIL})",
        tipo=TipoDeBloqueo.DIFERIDO_POR_ALCANCE,
        mensaje=("cadena sismica, Mononobe-Okabe, predimensionamiento, "
                 "recubrimientos y cuantias del cabezal no se ejecutan en "
                 "alcance de perfil: dependen de datos del expediente "
                 "(ensayos de fundacion y relleno del Tablero 3 y criterios "
                 "C.3) y de la estabilidad E1-E5 que la propia Fase 9 remite "
                 "al expediente. Disponibles sin cambios con --alcance "
                 "expediente"),
        diferido_por_alcance=True))
    return informe


def correr(ruta_csv: Path, externos: DatosExternos,
           alcance: str = ALCANCE_EXPEDIENTE,
           hidrologia: Optional[EntradaHidrologica] = None) -> Informe:
    """
    Corre el expediente completo: M0 carga el CSV y cada punto recorre el
    pipeline; la Fase 9 corre una vez para el proyecto.

    `alcance` es la bifurcacion declarada de la corrida (--alcance):
    "expediente" (defecto) corre todo como siempre; "perfil" difiere V5, V8,
    la Fase 8 y la Fase 9 al expediente, dejando constancia de cada uno.

    M0 no se protege con `_etapa`: si el CSV no se puede cargar no hay
    expediente que informar, y la excepcion sale al `main`.

    `hidrologia` (T-1) son las dos entradas de la Fase 1-bis, ya cargadas
    por `cargar_hidrologia`, o None. Con ellas, un punto de Familia A o B
    que tenga cuenca puede traer `Q_m3s` vacio y el programa lo calcula; sin
    ellas todo corre exactamente como antes.

    EL REGISTRO DE USOS SE VACIA AL ENTRAR Y SE FOTOGRAFIA AL SALIR (EXT-4,
    EXT-A-01, PC-09). Es la correccion entera del cluster «estado»: los 79
    escritores de uso pasan por tres funciones, de modo que basta vaciar
    aqui y capturar en `Informe.contexto` un `ContextoCorrida` congelado con
    lo que ESTA corrida uso, los valores con que gobierno, sus procedencias y
    el SHA-1 de los MISMOS bytes que M0 leyo. Los cuatro exportadores leen
    de ahi: correr dos veces en el mismo proceso, declarar despues de correr
    o editar el CSV antes de exportar ya no mueven la memoria de una corrida
    que ya paso. No hace falta ningun objeto `Proyecto`.
    """
    ca.reiniciar_usos()
    ds.reiniciar_usos()
    ruta_csv = Path(ruta_csv)
    datos_csv = leer_bytes(ruta_csv)
    puntos = cargar_puntos_de_bytes(
        datos_csv, ruta_csv.name,
        ids_con_caudal_calculable=ids_con_caudal_calculable(hidrologia))
    informe = Informe(csv=ruta_csv,
                      generado=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                      alcance=alcance, hidrologia=hidrologia)
    # --- T-9 (correcciones) --- El extremo del tramo de cuneta de cada
    # alivio se resuelve CON TODAS LAS OBRAS a la vista y una sola vez: la
    # Fase 10 necesita la longitud del tramo para repartir el aporte (H1), y
    # VB1 la vuelve a leer despues. Perezoso: solo para los alivios que pasan
    # la Fase 2 (ver `correr_punto`).
    obras = [(p.id, p.familia, p.progresiva_km) for p in puntos]
    extremos: Dict[str, Any] = {}

    def _extremo_de(id_punto: str) -> Any:
        if id_punto not in extremos:
            extremos.update(extremos_de_los_tramos(
                obras, lambda i: externos.valor(i, "inicio_tramo_cuneta_km"),
                solo=(id_punto,),
                fin_de=lambda i: externos.valor(i, "fin_tramo_cuneta_km")))
        return extremos.get(id_punto)

    informe.puntos = [correr_punto(punto, externos, alcance, hidrologia,
                                   (lambda i=punto.id: _extremo_de(i)))
                      for punto in puntos]
    informe.cabezal = (_cabezal_diferido() if _difiere(alcance, "M9_cabezal")
                       else correr_cabezal())
    # --- T-9 --- VB1 necesita los maximos de los dos extremos: va despues de
    # los puntos.
    _verificar_tramos_de_alivio(informe, extremos)
    # --- T-7a --- la suma del proyecto: los cabezales de cada punto.
    informe.cabezal.por_punto = [p.cabezal for p in informe.puntos
                                 if p.cabezal is not None]
    # --- VE-5 met --- y la de los metrados, por partida del EG-2013.
    informe.totales_metrado = M12.totales_por_partida(
        [p.metrado for p in informe.puntos if p.metrado is not None])

    from src.modulos.M11_reporte import sha1_de_bytes
    _avisar_ids_desconocidos(informe, externos)
    _avisar_cuencas_sin_punto(informe)
    informe.contexto = capturar_contexto(
        csv_sha1=sha1_de_bytes(datos_csv),
        cuencas_sha1=None if hidrologia is None else hidrologia.cuencas_sha1,
        estacion_sha1=None if hidrologia is None else hidrologia.estacion_sha1,
        criterios_por_punto=criterios_por_punto(informe.puntos))
    return informe


def criterios_por_punto(puntos) -> Dict[str, Dict[str, Any]]:
    """
    --- dictamen Fable (VE-7 lote A, A2) --- {criterio: {id_punto: valor}}
    de los criterios que cada punto piso para si: hoy, la embocadura del
    marco declarada por punto, solo donde se APLICO (Familia C).
    """
    salida: Dict[str, Dict[str, Any]] = {}
    for p in puntos:
        declarada = getattr(p, "embocadura_cajon_del_punto", None)
        if declarada is None:
            continue
        for campo, criterio in CRITERIO_DE_CAMPO_EMBOCADURA.items():
            salida.setdefault(criterio, {})[p.punto.id] = declarada[campo]
    return salida


def capturar_contexto(*, csv_sha1: str, cuencas_sha1: Optional[str] = None,
                      estacion_sha1: Optional[str] = None,
                      criterios_por_punto: Optional[dict] = None
                      ) -> ContextoCorrida:
    """
    La foto del estado del proceso AHORA, como `ContextoCorrida`.

    Lo llama `correr` al salir; es publica para que la suite pueda armar un
    contexto con el estado que acaba de preparar y pasarselo a los bloques de
    M11, en vez de dejar que M11 lea el estado vivo (que es lo que la guardia
    de `tests/test_ext4_contexto_corrida.py` prohibe).

    Los valores efectivos se copian EN PROFUNDIDAD: un dict declarado en
    caliente --- el espesor de pared por material y diametro --- y mutado
    despues no puede mover la memoria de una corrida que ya paso.

    `cuencas_sha1` y `estacion_sha1` (UI-1) son las huellas de las dos
    entradas de la hidrologia que `cargar_hidrologia` saco de los bytes que
    se parsearon; None sin hidrologia.

    `criterios_sha1` es, desde D2, `ca.sha1_criterios()`: la huella del
    conjunto de archivos del catalogo (el mecanismo y las fichas de
    `src/criterios/`). Su VALOR cambio con D2 aunque no cambio ningun
    criterio: antes era el SHA-1 de un solo archivo.
    """
    return ContextoCorrida(
        criterios_usados=tuple(ca.criterios_usados()),
        datos_usados=tuple(ds.datos_usados()),
        valores_efectivos={clave: copy.deepcopy(ca.criterio_efectivo(clave).valor)
                           for clave in sorted(ca.CRITERIOS)},
        procedencias=dict(_declaracion.procedencias()),
        declarados_en_caliente=tuple(ca.criterios_declarados_en_caliente()),
        pisados_en_caliente=tuple(ca.criterios_pisados_en_caliente()),
        criterios_sin_valor=tuple(ca.criterios_sin_valor()),
        criterios_opcionales_sin_declarar=tuple(
            ca.criterios_opcionales_sin_declarar()),
        criterios_con_verificacion_pendiente=tuple(
            ca.criterios_con_verificacion_pendiente()),
        csv_sha1=csv_sha1,
        # D2: la huella del CONJUNTO --- el mecanismo `criterios_adoptados.py`
        # y las fichas de `src/criterios/` ---, no la del primer archivo solo,
        # que desde D2 no cambiaba al cambiar una ficha.
        criterios_sha1=ca.sha1_criterios(),
        # Los datos de sitio con que gobierno la corrida y de que archivo
        # salio cada uno (EXT-10): valor copiado en profundidad, como los
        # criterios; el resto de la ficha es lectura estatica de `ds.dato`.
        datos_efectivos={
            clave: DatoEfectivoDeSitio(
                valor=copy.deepcopy(ds.dato_efectivo(clave).valor),
                trazabilidad=ds.dato_efectivo(clave).trazabilidad,
                fecha=ds.fecha_de(clave),
                origen=ds.origen_de(clave),
                declarado_en_caliente=clave in ds.datos_dinamicos())
            for clave in sorted(ds.DATOS_SITIO)},
        datos_declarados_en_caliente=tuple(ds.datos_declarados_en_caliente()),
        datos_pisados_en_caliente=tuple(ds.datos_pisados_en_caliente()),
        datos_sin_valor=tuple(ds.datos_sin_valor()),
        cuencas_sha1=cuencas_sha1, estacion_sha1=estacion_sha1,
        criterios_por_punto=copy.deepcopy(criterios_por_punto or {}))


def _avisar_ids_desconocidos(informe: Informe, externos: DatosExternos) -> None:
    """
    Un id de --datos-externos que no esta en el CSV es un dato declarado que
    no se aplico a nada: casi siempre un id mal escrito, y silenciarlo deja al
    punto real sin su luz o sin su longitud.
    """
    del_csv = {i.punto.id for i in informe.puntos}
    for id_punto in externos.ids_declarados():
        if id_punto in del_csv:
            continue
        informe.cabezal.bloqueos.append(_bloqueo(
            FASE_CARGA, "datos externos declarados",
            DatoInvalidoError("datos_externos", valor=id_punto,
                              motivo="el id no esta en el CSV: sus datos "
                                     "declarados no se aplicaron a ningun punto")))


def _avisar_cuencas_sin_punto(informe: Informe) -> None:
    """
    Una fila del CSV de cuencas cuyo id no esta en el CSV de puntos es una
    cuenca que no se aplico a nada (T-1): mismo defecto y mismo aviso que un
    id desconocido de --datos-externos.
    """
    if informe.hidrologia is None:
        return
    del_csv = {i.punto.id for i in informe.puntos}
    for id_cuenca in sorted(informe.hidrologia.cuencas):
        if id_cuenca in del_csv:
            continue
        informe.cabezal.bloqueos.append(_bloqueo(
            FASE_CARGA, "cuencas declaradas",
            DatoInvalidoError("cuencas", valor=id_cuenca,
                              motivo="el id no esta en el CSV de puntos: su "
                                     "cuenca no se aplico a ninguna obra")))
