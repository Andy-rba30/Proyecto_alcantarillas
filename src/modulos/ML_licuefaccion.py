"""
ML_licuefaccion.py
==================
Fase 0-bis de la hoja de ruta: la evaluacion de licuefaccion, como RESULTADO
DECLARADO del estudio de mecanica de suelos (VE-5, lote catlic; decision del
dueño adoptada en el censo de pendientes del 2026-11-20, item 6).

Que hace
--------
Este modulo NO calcula el potencial de licuacion --la calculadora CSR/CRR de
Seed e Idriss / NCEER que E.050 38.5 nombra queda fuera del alcance--. Hace
tres cosas, por punto y a nivel de EXPEDIENTE (la corrida de perfil lo difiere
entero: la Fase 0-bis, punto 3, dice que a nivel de perfil se declara el
condicionante y se remite la solucion al expediente):

    1. Decide si AASHTO LRFD 10.5.4.2 (pag. impresa 10-34, PDF 1323) EXIGE la
       evaluacion: «A liquefaction assessment shall be conducted for Seismic
       Zones 3 and 4 if both of the following conditions are present»:
       el nivel freatico en los 50.0 ft superiores y suelo con las
       caracteristicas del numeral. La zona es el [S] 'zona_sismica_aashto'
       (sin leer, NO se supone 1 ni 2: hoja de ruta Sec. 9.2, nota VE3-20); el
       NF es la columna `NF_profundidad_m` del punto; la condicion de suelo
       solo la puede descartar el EMS ((N1)60, q_c1N o V_s1), y mientras no
       la descarte se PRESUME, con el perfil presunto de E.030
       ('PERFIL_SUELO_PRESUNTO') dicho al lado.

    2. Exige el RESULTADO del EMS donde la evaluacion es exigible: E.050
       38.3 (pag. 51) pone el analisis en el EMS, a cargo de su PR --«el PR
       debe incluir en su EMS un análisis determinístico y probabilístico del
       Potencial de Licuación de la zona»--. Sin el dato `licuefaccion_ems`
       del punto (o de `globales`), `DatoFaltanteError`: el expediente no
       cierra.

    3. Contrasta el resultado declarado con lo que el proyecto adopta: la
       demanda sismica ('demanda_sismica_licuefaccion', Tr = 1000 años, v8
       Sec. 0.6) y la magnitud ('Mw_licuefaccion', v8 Sec. 0.6: sin ella la
       evaluacion no es ejecutable); y un resultado «licua» sin medida de
       mitigacion es `DatoFaltanteError` sobre la mitigacion. Una mitigacion
       declarada se imprime y NO se verifica.

    4. --- desempeño de la licuacion (decision del autor, 2026-12-08) --- Si
       el dato declara el enfoque «desempeno» (se acepta que el suelo licue y
       se diseña para un nivel declarado), la fila no es un cumplimiento ni,
       con el estudio y la aceptacion del riesgo residual declarados, una
       condicion del cierre: es un RIESGO ACEPTADO POR DESEMPEÑO, evaluado
       fuera del programa, que el titular cuenta en su clase. De la
       configuracion licuada el programa verifica solo la flotacion con la
       sobrepresion de poros del suelo lateral (fila V7-L), donde la base
       exterior del conducto queda bajo el freatico medido.

Decisiones de VE-5 (decision pendiente de Fable, tomadas del lado seguro):
    * el dato es POR PUNTO, con `globales` admitido (el 38.3 habla del
      potencial «de la zona»; el NF y el suelo varian por cruce): el del punto
      gana;
    * la magnitud del EMS no puede ser MENOR que la adoptada: una M_w mayor
      baja el factor de escala de magnitud y es el lado seguro;
    * el periodo de retorno del EMS no puede ser menor que el adoptado.

Y la clase de sitio MEDIDA (item 4 de la Sec. 5 del censo, VE-5)
-----------------------------------------------------------------
La v8 (Sec. 0.5 y Fase 0-bis, punto 2) pone juntas las dos preguntas que
solo el EMS cierra: la licuefaccion y la clase de sitio de AASHTO. Mientras
'clase_sitio' [S] siga sin valor, nada cambia --la cadena sismica lee las
filas declaradas en 'F_pga' [A], y M9 no se toca--. Cuando el EMS la DECLARA,
`contrastar_clase_sitio` la contrasta con esas filas: la fila F exige el
procedimiento especifico de sitio (AASHTO 3.10.2, «shall»: metodo no
evaluable); una clase fuera de las filas declaradas deja a 'F_pga' sin
sostener (dato invalido); una clase dentro de varias filas se AVISA, con el
factor medido al lado de la envolvente.

Excepciones
-----------
    DatoFaltanteError         falta el resultado del EMS donde se exige, o la
                              mitigacion de un suelo que licua.
    DatoInvalidoError         el resultado declarado mal formado (al cargar),
                              una zona fuera de 1 a 4, un Tr o una M_w por
                              debajo de lo adoptado.
    CriterioPendienteError    'Mw_licuefaccion' sin declarar cuando el EMS
                              trae su resultado (no hay contra que
                              contrastarlo).
"""

from __future__ import annotations

import math
import numbers
from dataclasses import replace
from typing import Any, Optional, Tuple

from src import criterios_adoptados as ca
from src import datos_sitio as ds
from src.constantes_fisicas import GAMMA_AGUA_KN_M3
from src.dominios import RU_MAX_FISICO
from src.constantes_normativas import (PROF_NF_LICUEFACCION_PIE,
                                       PROF_NF_LICUEFACCION_SI,
                                       ZONA_SISMICA_LICUEFACCION_A_CONSIDERAR,
                                       ZONAS_SISMICAS_AASHTO,
                                       ZONAS_SISMICAS_EXIGEN_LICUEFACCION)
from src.constantes_normativas import F_PGA_EXIGE_ESTUDIO_DE_SITIO, F_PGA_TABLA
from src.modelos import (CIFRAS_FACTOR, CIFRAS_MAGNITUD, DatoFaltanteError,
                         DatoInvalidoError, EstadoDeVerificacion, Magnitud,
                         MetodoNoEvaluableError,
                         ReferenciaNormativa, TipoDeVeredicto, Umbral,
                         Verificacion, Veredicto, paso)
from src.modelos.aceptacion import (CAMPO_ACEPTADO_POR, hay_aceptacion,
                                    ROLES_QUE_ACEPTAN,
                                    texto_de_aceptaciones,
                                    validar_aceptaciones)
from src.modulos import M9_cabezal as M9
from src.modulos.M2_material import espesor_pared
from src.modulos.M5_verificaciones import (altura_relleno_sobre_clave,
                                           cota_clave)
from src.modulos.M8_estructural import (
    CRITERIO_PESO_RELLENO, CRITERIO_PESO_SATURADO,
    empuje_flotacion_bajo_el_nivel_kn_m, factores_carga_flotacion,
    peso_propio_conducto_kn_m, peso_relleno_bajo_el_nivel_kn_m)
from src.tolerancias import TOL_UMBRAL_NORMATIVO

CLAVE_LICUEFACCION_EMS = "licuefaccion_ems"
RESULTADO_NO_LICUA = "no_licua"
RESULTADO_LICUA = "licua"
RESULTADOS = (RESULTADO_NO_LICUA, RESULTADO_LICUA)
CAMPOS_DE_TRAZA = ("documento", "fecha", "metodo")
CAMPO_MITIGACION = "mitigacion"
CAMPO_MW = "Mw"
CAMPO_TR = "periodo_retorno_anios"
# --- desempeño de la licuacion (decision del autor, 2026-12-08) --- COMO SE
# RESPONDE A UN SUELO QUE LICUA. Dos enfoques, y el dato dice cual:
#   * «mitigacion»: el suelo se mejora o se reemplaza para que no licue o
#     licue sin daño. Es la forma que el dato tuvo desde VE-5, y la que se
#     lee cuando `enfoque` no viene: el programa no la verifica y la fila
#     0B.1 queda CONDICIONADA a ella (condicion del cierre).
#   * «desempeno»: se acepta que el suelo licue y se diseña para un nivel de
#     desempeño declarado (p. ej. sin colapso), con medidas que limitan y
#     localizan el daño. Lo evalua un ESTUDIO fuera del programa; el riesgo
#     residual lo acepta por escrito quien corresponde. Con el estudio y la
#     aceptacion declarados la fila no es un cumplimiento ni una condicion
#     abierta: es un RIESGO ACEPTADO POR DESEMPEÑO, y el titular lo cuenta
#     aparte. Sin la aceptacion, vuelve a ser una condicion del cierre.
# --- auditoria Fable del 09/12/2026 (B-1) --- LA ACEPTACION NO ES UN TEXTO
# LIBRE. Hasta aqui bastaba con que `aceptado_por` no fuera nulo, y el dato
# real decia «falta la conformidad del asesor» y salia como riesgo aceptado.
# Hoy es una LISTA de aceptaciones con quien, rol, documento y fecha ISO, y
# cuenta la de quien NO es el autor del diseño: un riesgo residual que solo
# acepta quien lo propone no esta aceptado por nadie mas.
CAMPO_ENFOQUE = "enfoque"
ENFOQUE_MITIGACION = "mitigacion"
ENFOQUE_DESEMPENO = "desempeno"
ENFOQUES = (ENFOQUE_MITIGACION, ENFOQUE_DESEMPENO)
CAMPO_NIVEL_DESEMPENO = "nivel_desempeno"
CAMPO_ESTUDIO_DESEMPENO = "estudio_desempeno"
CAMPO_RIESGO_RESIDUAL = "riesgo_residual"
# Los campos y los roles de la aceptacion, en `modelos.aceptacion`.
CAMPOS_DE_DESEMPENO = (CAMPO_NIVEL_DESEMPENO, CAMPO_ESTUDIO_DESEMPENO,
                       CAMPO_RIESGO_RESIDUAL, CAMPO_ACEPTADO_POR)
CAMPOS = (("resultado", CAMPO_MW, CAMPO_TR, CAMPO_MITIGACION, CAMPO_ENFOQUE)
          + CAMPOS_DE_DESEMPENO + CAMPOS_DE_TRAZA)

CRITERIO_MW = "Mw_licuefaccion"
CRITERIO_TR = "demanda_sismica_licuefaccion"
CRITERIO_PERFIL = "PERFIL_SUELO_PRESUNTO"
DATO_ZONA = "zona_sismica_aashto"
PERFIL_LICUABLE_E030 = "S5"

CODIGO_LICUEFACCION = "0B.1"
CITA_AASHTO = "AASHTO_LRFD_9.10.5.4.2"
CITA_E050 = "E050.38.3"
NUMERAL_LICUEFACCION = ReferenciaNormativa(
    seccion_hoja_ruta="Fase 0-bis",
    numeral_norma="AASHTO LRFD 9a ed., 10.5.4.2, pag. impresa 10-34; RNE "
                  "E.050, Art. 38.3, pag. 51",
)
ETAPA_LICUEFACCION = ("evaluacion de licuefaccion (Fase 0-bis; AASHTO "
                      "10.5.4.2, E.050 38.3)")


# ===========================================================================
# La puerta: el resultado declarado, al cargar
# ===========================================================================

def _texto(campo: str, valor: Any, *, vacio_admitido: bool = False) -> str:
    if not isinstance(valor, str) or (not vacio_admitido and not valor.strip()):
        raise DatoInvalidoError(
            f"{CLAVE_LICUEFACCION_EMS}.{campo}", valor=valor,
            motivo="tiene que ser un texto"
                   + ("" if vacio_admitido else " no vacio"))
    return valor.strip()


def validar_licuefaccion_declarada(bruto: Any) -> dict:
    """
    Forma y dominio del dato `licuefaccion_ems` (E.050 38.3: el resultado
    del analisis del EMS), al CARGAR `--datos-externos`:

        {"resultado": "no_licua" | "licua",
         "Mw": <real > 0>, "periodo_retorno_anios": <entero > 0>,
         "mitigacion": "<texto; obligatorio si licua>",
         "documento": "...", "fecha": "...", "metodo": "...",
         "enfoque": "mitigacion" | "desempeno",          (opcional)
         -- solo con "desempeno" (y "licua"):
         "nivel_desempeno": "...", "estudio_desempeno": "...",
         "riesgo_residual": "...",
         "aceptado_por": [{"quien": "...",               (opcional)
                           "rol": "autor" | "asesor" | "entidad",
                           "documento": "...",
                           "fecha": "AAAA-MM-DD"}, ...]}

    Con «desempeno», `mitigacion` lleva las medidas del diseño.

    La mitigacion de un suelo que licua puede faltar AQUI: su ausencia no es
    un dato mal escrito sino uno que falta, y la detiene la Fase 0-bis como
    bloqueo del expediente (`evaluar_licuefaccion`).
    """
    if not isinstance(bruto, dict):
        raise DatoInvalidoError(
            CLAVE_LICUEFACCION_EMS, valor=bruto,
            motivo="es un objeto con " + ", ".join(CAMPOS))
    sobran = sorted(set(bruto) - set(CAMPOS))
    if sobran:
        raise DatoInvalidoError(
            CLAVE_LICUEFACCION_EMS, valor=", ".join(sobran),
            motivo="campos no reconocidos; los admitidos son "
                   + ", ".join(CAMPOS))
    resultado = bruto.get("resultado")
    if resultado not in RESULTADOS:
        raise DatoInvalidoError(
            f"{CLAVE_LICUEFACCION_EMS}.resultado", valor=resultado,
            motivo="es " + " o ".join(RESULTADOS))
    Mw = bruto.get(CAMPO_MW)
    if isinstance(Mw, bool) or not isinstance(Mw, numbers.Real) \
            or not (math.isfinite(Mw) and Mw > 0):
        raise DatoInvalidoError(
            f"{CLAVE_LICUEFACCION_EMS}.{CAMPO_MW}", valor=Mw,
            motivo="la magnitud con que el EMS evaluo es un real finito "
                   "positivo")
    Tr = bruto.get(CAMPO_TR)
    if isinstance(Tr, bool) or not isinstance(Tr, int) or not Tr > 0:
        raise DatoInvalidoError(
            f"{CLAVE_LICUEFACCION_EMS}.{CAMPO_TR}", valor=Tr,
            motivo="el periodo de retorno del sismo con que el EMS evaluo es "
                   "un entero positivo, en años")
    normal = {"resultado": resultado, CAMPO_MW: float(Mw), CAMPO_TR: Tr,
              CAMPO_MITIGACION: _texto(CAMPO_MITIGACION,
                                       bruto.get(CAMPO_MITIGACION, ""),
                                       vacio_admitido=True)}
    for campo in CAMPOS_DE_TRAZA:
        normal[campo] = _texto(campo, bruto.get(campo))
    normal.update(_enfoque_declarado(bruto, resultado))
    return normal


def _enfoque_declarado(bruto: dict, resultado: str) -> dict:
    """
    --- desempeño de la licuacion --- El `enfoque` y, con «desempeno», los
    campos que lo definen: el nivel, el estudio que lo evalua y el riesgo
    residual (obligatorios: sin ellos no hay desempeño que declarar) y la
    aceptacion (opcional al cargar: sin ella la Fase 0-bis lo cuenta como
    condicion del cierre, no como riesgo aceptado). Sin `enfoque` el dato es
    la forma de mitigacion que tuvo desde VE-5, y los campos del desempeño
    no se admiten con ella.
    """
    enfoque = bruto.get(CAMPO_ENFOQUE, ENFOQUE_MITIGACION)
    if enfoque not in ENFOQUES:
        raise DatoInvalidoError(
            f"{CLAVE_LICUEFACCION_EMS}.{CAMPO_ENFOQUE}", valor=enfoque,
            motivo="es " + " o ".join(ENFOQUES))
    presentes = [c for c in CAMPOS_DE_DESEMPENO if c in bruto]
    if enfoque == ENFOQUE_MITIGACION:
        if presentes:
            raise DatoInvalidoError(
                CLAVE_LICUEFACCION_EMS, valor=", ".join(presentes),
                motivo=f"son campos del enfoque «{ENFOQUE_DESEMPENO}» y el "
                       f"dato declara «{ENFOQUE_MITIGACION}» (o no declara "
                       f"'{CAMPO_ENFOQUE}')")
        return {CAMPO_ENFOQUE: enfoque}
    if resultado != RESULTADO_LICUA:
        raise DatoInvalidoError(
            f"{CLAVE_LICUEFACCION_EMS}.{CAMPO_ENFOQUE}", valor=enfoque,
            motivo=f"el diseño por desempeño responde a un suelo que licua; "
                   f"con «{resultado}» no hay riesgo residual que aceptar")
    normal = {CAMPO_ENFOQUE: enfoque}
    for campo in (CAMPO_NIVEL_DESEMPENO, CAMPO_ESTUDIO_DESEMPENO,
                  CAMPO_RIESGO_RESIDUAL):
        normal[campo] = _texto(campo, bruto.get(campo))
    aceptacion = bruto.get(CAMPO_ACEPTADO_POR)
    if aceptacion is None:
        normal[CAMPO_ACEPTADO_POR] = None
        return normal
    normal[CAMPO_ACEPTADO_POR] = _aceptaciones(aceptacion)
    return normal


def _aceptaciones(bruto: Any) -> Tuple[dict, ...]:
    """
    --- auditoria Fable 09/12 (B-1) --- La lista `aceptado_por`: cada
    aceptacion con quien, su rol, el documento donde consta y la fecha ISO
    (`modelos.aceptacion`, la misma del desplazamiento sismico).
    """
    return validar_aceptaciones(bruto, campo=CLAVE_LICUEFACCION_EMS)


def es_desempeno(declarada: Optional[dict]) -> bool:
    """True si el dato validado declara el enfoque por desempeño."""
    return (declarada is not None
            and declarada.get(CAMPO_ENFOQUE) == ENFOQUE_DESEMPENO)


def desempeno_aceptado(declarada: Optional[dict]) -> bool:
    """
    True si el dato declara el diseño por desempeño CON el estudio y la
    aceptacion del riesgo residual: lo que lo hace riesgo aceptado y no
    condicion del cierre.

    --- auditoria Fable 09/12 (B-1) --- La aceptacion es la de alguien
    DISTINTO del autor (el asesor o la entidad, `ROLES_QUE_ACEPTAN`), con el
    documento en que consta. La del autor sola es su propuesta, no una
    aceptacion: queda como condicion del cierre.
    """
    return es_desempeno(declarada) and hay_aceptacion(
        declarada.get(CAMPO_ACEPTADO_POR))


def texto_de_las_aceptaciones(declarada: dict) -> str:
    """Quien acepta el riesgo, con su rol, su documento y su fecha."""
    return texto_de_aceptaciones(declarada.get(CAMPO_ACEPTADO_POR))


def _estado_de_la_aceptacion(declarada: dict) -> str:
    """Lo que hay y lo que falta, en una frase."""
    if desempeno_aceptado(declarada):
        return ("riesgo residual aceptado por "
                + texto_de_las_aceptaciones(declarada))
    if declarada.get(CAMPO_ACEPTADO_POR):
        return ("riesgo residual aceptado SOLO por "
                + texto_de_las_aceptaciones(declarada)
                + ": falta la aceptacion del asesor o de la entidad")
    return "SIN la aceptacion del riesgo residual declarada"


# ===========================================================================
# La Fase 0-bis de un punto
# ===========================================================================

def _zona_leida() -> Optional[int]:
    """
    La zona sismica de AASHTO si el [S] tiene lectura (la registra como
    usada), o None si sigue sin leer. NO es un valor por defecto: sin lectura
    la funcion que llama no supone zona 1 ni 2 y lo dice en su bloqueo.
    """
    if ds.dato_efectivo(DATO_ZONA).valor is None:
        return None
    zona = ds.valor(DATO_ZONA)
    if zona not in ZONAS_SISMICAS_AASHTO:
        raise DatoInvalidoError(
            DATO_ZONA, valor=zona,
            motivo="AASHTO 3.10.6 asigna una de las cuatro zonas sismicas "
                   "(1 a 4) de la Tabla 3.10.6-1")
    return zona


def _no_aplica(id_punto: str, motivo: str, avisos: Tuple[str, ...],
               sustitucion: Tuple[Magnitud, ...]) -> Verificacion:
    p = paso(
        "F0.LICUEFACCION", codigo=CODIGO_LICUEFACCION,
        que="Evaluacion de licuefaccion del punto (AASHTO 10.5.4.2)",
        formula="exigible si zona sismica en {3, 4} y NF <= 50.0 ft y suelo "
                "con las caracteristicas del numeral",
        formula_cita_id=CITA_AASHTO,
        citas_textuales=(CITA_AASHTO, CITA_E050),
        sustitucion=sustitucion,
        resultado=Magnitud("evaluacion", "no exigida por 10.5.4.2", "",
                           motivo, cifras=None),
        veredicto=Veredicto(tipo=TipoDeVeredicto.SIN_VEREDICTO,
                            explicacion=motivo))
    return Verificacion(
        cumple=True, numeral=NUMERAL_LICUEFACCION, valor_obtenido=None,
        valor_admisible=None, criterio_aplicado=None,
        codigo=CODIGO_LICUEFACCION, paso=p,
        estado=EstadoDeVerificacion.NO_APLICA, motivo_no_aplica=motivo,
        avisos=avisos)


def evaluar_licuefaccion(*, id_punto: str,
                         NF_profundidad_m: Optional[float],
                         declarada: Optional[dict]) -> Verificacion:
    """
    La Fase 0-bis del punto. AASHTO LRFD 9a ed., 10.5.4.2 (pag. impresa
    10-34) decide si la evaluacion es exigible; RNE E.050 Art. 38.3 (pag. 51)
    la pone en el EMS. Ver el docstring del modulo.

    `declarada` es el `licuefaccion_ems` validado del punto (o de
    `globales`), o None. `NF_profundidad_m` es la columna del CSV (m bajo el
    terreno), o None si el punto no la trae.
    """
    if declarada is not None:
        return _contrastar_declarada(id_punto, declarada)

    zona = _zona_leida()
    sustitucion = [
        Magnitud("zona", "sin leer" if zona is None else zona, "",
                 f"dato de sitio [S] '{DATO_ZONA}' (AASHTO 3.10.6)",
                 cifras=None),
        Magnitud("NF", "sin dato" if NF_profundidad_m is None
                 else NF_profundidad_m, "" if NF_profundidad_m is None else "m",
                 "columna NF_profundidad_m del punto",
                 cifras=None if NF_profundidad_m is None else CIFRAS_MAGNITUD),
    ]
    if zona is not None and zona not in ZONAS_SISMICAS_EXIGEN_LICUEFACCION:
        avisos: Tuple[str, ...] = ()
        if zona == ZONA_SISMICA_LICUEFACCION_A_CONSIDERAR:
            avisos = (f"licuefaccion: en la Zona sismica "
                      f"{ZONA_SISMICA_LICUEFACCION_A_CONSIDERAR} AASHTO "
                      "10.5.4.2 pide considerarla («should also be "
                      "considered») si hay arenas sueltas a muy sueltas "
                      "saturadas que afecten la estabilidad de la obra; no la "
                      "exige y el expediente no se detiene",)
        return _no_aplica(
            id_punto, f"Zona sismica {zona}: AASHTO 10.5.4.2 exige la "
            "evaluacion solo en las zonas 3 y 4", avisos, tuple(sustitucion))
    if NF_profundidad_m is not None and \
            not NF_profundidad_m <= PROF_NF_LICUEFACCION_SI + TOL_UMBRAL_NORMATIVO:
        return _no_aplica(
            id_punto, f"nivel freatico a {NF_profundidad_m:.2f} m, bajo los "
            f"{PROF_NF_LICUEFACCION_PIE:g} ft ({PROF_NF_LICUEFACCION_SI:.2f} m) "
            "de AASHTO 10.5.4.2", (), tuple(sustitucion))

    perfil = ca.valor(CRITERIO_PERFIL)
    Tr = ca.valor(CRITERIO_TR)
    por_que_zona = ("la zona sismica de AASHTO no esta leida "
                    f"('{DATO_ZONA}' sin valor) y la hoja de ruta (Sec. 9.2, "
                    "nota VE3-20) no admite suponerla 1 ni 2"
                    if zona is None else f"Zona sismica {zona}")
    por_que_nf = ("el punto no trae NF_profundidad_m y no se puede descartar "
                  "que el nivel freatico quede en los 50 ft superiores"
                  if NF_profundidad_m is None else
                  f"NF a {NF_profundidad_m:.2f} m, dentro de los "
                  f"{PROF_NF_LICUEFACCION_PIE:g} ft "
                  f"({PROF_NF_LICUEFACCION_SI:.2f} m)")
    por_que_suelo = ("la condicion de suelo ((N1)60, q_c1N o V_s1) solo la "
                     "puede descartar el EMS y se presume"
                     + (f"; el perfil presunto de E.030 es "
                        f"{PERFIL_LICUABLE_E030} «suelos potencialmente "
                        "licuables»" if perfil == PERFIL_LICUABLE_E030 else
                        f"; el perfil presunto de E.030 es {perfil}"))
    raise DatoFaltanteError(
        CLAVE_LICUEFACCION_EMS,
        detalle=(f"AASHTO 10.5.4.2 exige evaluar la licuefaccion ({por_que_zona}; "
                 f"{por_que_nf}; {por_que_suelo}) y E.050 38.3 pone ese "
                 "analisis en el EMS. Declarar el resultado del EMS en "
                 f"--datos-externos, clave '{CLAVE_LICUEFACCION_EMS}' "
                 "(resultado no_licua o licua, Mw, periodo_retorno_anios, "
                 "mitigacion si licua, documento, fecha y metodo), evaluado "
                 f"con a_max de Tr >= {Tr} años ('{CRITERIO_TR}') y la M_w "
                 f"que el proyecto adopte ('{CRITERIO_MW}')"
                 + ("" if zona is not None else
                    f"; o leer y declarar '{DATO_ZONA}' por sesion si la "
                    "obra esta en las zonas 1 o 2")))


def _contrastar_declarada(id_punto: str, declarada: dict) -> Verificacion:
    """El resultado del EMS contra lo que el proyecto adopta (v8 Sec. 0.6)."""
    Tr_adoptado = ca.valor(CRITERIO_TR)
    Tr = declarada[CAMPO_TR]
    if not Tr >= Tr_adoptado:
        raise DatoInvalidoError(
            f"{CLAVE_LICUEFACCION_EMS}.{CAMPO_TR}", valor=Tr,
            id_punto=id_punto,
            motivo=f"el EMS evaluo con un sismo de Tr = {Tr} años y el "
                   f"proyecto exige Tr = {Tr_adoptado} años al suelo "
                   f"('{CRITERIO_TR}', hoja de ruta Sec. 0.6): la evaluacion "
                   "no usa la demanda del expediente")
    Mw_adoptada = ca.valor(CRITERIO_MW)
    Mw = declarada[CAMPO_MW]
    if not Mw >= Mw_adoptada - TOL_UMBRAL_NORMATIVO:
        raise DatoInvalidoError(
            f"{CLAVE_LICUEFACCION_EMS}.{CAMPO_MW}", valor=Mw,
            id_punto=id_punto,
            motivo=f"el EMS evaluo con M_w = {Mw:g}, menor que la M_w = "
                   f"{Mw_adoptada:g} que el proyecto adopta ('{CRITERIO_MW}'): "
                   "una magnitud menor sube el factor de escala de magnitud "
                   "y no es el lado seguro")
    licua = declarada["resultado"] == RESULTADO_LICUA
    if licua and not declarada[CAMPO_MITIGACION]:
        raise DatoFaltanteError(
            f"{CLAVE_LICUEFACCION_EMS}.{CAMPO_MITIGACION}",
            detalle=(("el expediente declara que el suelo LICUA y el diseño "
                      "por desempeño no declara sus medidas (el campo "
                      f"'{CAMPO_MITIGACION}' las lleva): sin ellas no hay "
                      "desempeño que el estudio haya evaluado"
                      if es_desempeno(declarada) else
                      "el expediente declara que el suelo LICUA y no declara "
                      "la medida de mitigacion")
                     + "; AASHTO 10.5.4.2 manda evaluar la perdida de "
                     "resistencia, el asentamiento y el flujo o "
                     "desplazamiento lateral: el expediente no se cierra sin "
                     "ella"))
    traza = (f"{declarada['documento']} ({declarada['fecha']}; "
             f"{declarada['metodo']})")
    avisos: Tuple[str, ...] = ()
    desempeno = licua and es_desempeno(declarada)
    if desempeno:
        avisos = (_aviso_de_desempeno(declarada, traza),)
    elif licua:
        avisos = ("licuefaccion: el expediente declara que el suelo LICUA "
                  f"(documento: {traza}); "
                  f"mitigacion declarada: {declarada[CAMPO_MITIGACION]}. El "
                  "programa no la verifica: la Fase 0-bis queda CONDICIONADA "
                  "y las filas sismicas E1 a E3 de los cabezales, que usan "
                  "el suelo sin degradar, con ella",)
    # --- aud2 M-04 --- «licua» con una mitigacion declarada NO es un
    # cumplimiento: bastaba un texto de mitigacion para que la fila dijera
    # CUMPLE, y nadie la verifica. Sale como INDICADOR (condicionado), que no
    # detiene el punto y que el titular cuenta como condicion del cierre.
    # --- desempeño de la licuacion --- y con el enfoque por desempeño
    # tampoco: el suelo licua y el programa no evalua el desempeño. Sigue
    # siendo INDICADOR; lo que cambia es como lo cuenta el titular (riesgo
    # aceptado si el estudio y la aceptacion estan declarados).
    if desempeno:
        explicacion = (
            "resultado declarado por el expediente "
            f"({declarada['documento']}) y contrastado con la demanda y la "
            "magnitud adoptadas; licua, y el proyecto lo trata POR "
            f"DESEMPEÑO (nivel: {declarada[CAMPO_NIVEL_DESEMPENO]}), "
            "evaluado FUERA del programa en "
            f"{declarada[CAMPO_ESTUDIO_DESEMPENO]}: "
            + ("RIESGO ACEPTADO por "
               f"{texto_de_las_aceptaciones(declarada)}, no un cumplimiento"
               if desempeno_aceptado(declarada) else
               f"{_estado_de_la_aceptacion(declarada)}; CONDICIONADO a ella"))
    else:
        explicacion = ("resultado declarado por el expediente "
                       f"({declarada['documento']}) y contrastado con la "
                       "demanda y la magnitud adoptadas"
                       + ("; licua, con medida de mitigacion declarada y NO "
                          "verificada: CONDICIONADO a que la mitigacion "
                          "funcione" if licua else ""))
    p = paso(
        "F0.LICUEFACCION", codigo=CODIGO_LICUEFACCION,
        que="Evaluacion de licuefaccion del punto: resultado declarado",
        formula="Tr declarado >= Tr adoptado ; M_w declarada >= M_w adoptada ; "
                "si licua, "
                "medida de mitigacion declarada",
        formula_cita_id=CITA_E050,
        citas_textuales=(CITA_AASHTO, CITA_E050),
        sustitucion=(
            Magnitud("resultado", declarada["resultado"], "",
                     f"dato externo '{CLAVE_LICUEFACCION_EMS}': {traza}",
                     cifras=None),
            Magnitud("Tr_declarado", Tr, "años", "periodo de retorno del a_max "
                     "de la evaluacion declarada", cifras=None),
            Magnitud("Tr", Tr_adoptado, "años", f"criterio '{CRITERIO_TR}' [A]",
                     cifras=None),
            Magnitud("Mw_declarada", Mw, "", "magnitud de la evaluacion "
                     "declarada",
                     cifras=CIFRAS_FACTOR),
            Magnitud("Mw", Mw_adoptada, "", f"criterio '{CRITERIO_MW}' [A]",
                     cifras=CIFRAS_FACTOR)),
        resultado=Magnitud("licuefaccion", declarada["resultado"], "",
                           traza, cifras=None),
        umbral=Umbral(
            descripcion="demanda sismica que el proyecto exige al suelo "
                        "(Tr del a_max) y magnitud adoptada",
            valor=f"Tr >= {Tr_adoptado} años ; M_w >= {Mw_adoptada:g}",
            unidad="", cita_id=CITA_AASHTO,
            caracter="EXIGENCIA de la evaluacion («A liquefaction assessment "
                     "shall be conducted»); la fuente no fija ni el Tr ni la "
                     "M_w con que se evalua",
            aplicacion="Umbral del proyecto: Tr y M_w son adopciones [A] "
                       "(hoja de ruta Sec. 0.6) y el EMS no puede evaluar por "
                       "debajo de ellas",
            criterio_aplicado=CRITERIO_TR),
        veredicto=Veredicto(tipo=(TipoDeVeredicto.INDICADOR if licua
                                  else TipoDeVeredicto.CUMPLE),
                            explicacion=explicacion),
        nota_del_proyecto=(
            "El programa no calcula el potencial de licuacion (la calculadora "
            "CSR/CRR esta fuera del alcance): exige el resultado del EMS, que "
            "E.050 38.3 pone a cargo de su PR, y lo contrasta con lo que el "
            "expediente adopta. "
            + (NOTA_DESEMPENO if desempeno else
               "Una mitigacion declarada no se verifica: con «licua» la fila "
               "queda CONDICIONADA (indicador), y lo mismo las filas sismicas "
               "E1 a E3 de los cabezales del punto.")
            + (" " + NOTA_E050 if licua else "")))
    if licua:
        # --- auditoria Fable 09/12 (M-6) --- lo que la E.050 dice del suelo
        # que licua y de los muros, con la lectura que el proyecto declara.
        p = replace(p, citas_textuales=p.citas_textuales + (
            CITA_E050_CIMENTAR, CITA_E050_MUROS))
    if desempeno:
        p = replace(p, citas_textuales=p.citas_textuales + (
            CITA_DOS_CONFIGURACIONES,), sustitucion=p.sustitucion + (
            Magnitud("enfoque", ENFOQUE_DESEMPENO, "",
                     f"'{CLAVE_LICUEFACCION_EMS}.{CAMPO_ENFOQUE}'",
                     cifras=None),
            Magnitud("nivel", declarada[CAMPO_NIVEL_DESEMPENO], "",
                     f"'{CLAVE_LICUEFACCION_EMS}.{CAMPO_NIVEL_DESEMPENO}'",
                     cifras=None),
            Magnitud("estudio", declarada[CAMPO_ESTUDIO_DESEMPENO], "",
                     "evaluacion de la configuracion licuada, fuera del "
                     "programa", cifras=None),
            Magnitud("aceptado_por",
                     texto_de_las_aceptaciones(declarada) or "sin declarar",
                     "", "quien acepta el riesgo residual, en que calidad, en "
                     "que documento y cuando; solo cuenta la de quien no es "
                     "el autor del diseño", cifras=None)))
    return Verificacion(
        cumple=True, numeral=NUMERAL_LICUEFACCION,
        valor_obtenido=declarada["resultado"],
        valor_admisible=f"Tr >= {Tr_adoptado} años, M_w >= {Mw_adoptada:g}",
        criterio_aplicado=CRITERIO_MW, codigo=CODIGO_LICUEFACCION, paso=p,
        avisos=avisos)


# --- auditoria Fable del 09/12/2026 (M-6) --- Lo que la E.050 dice y la
# memoria callaba, con la lectura del proyecto DECLARADA como lectura.
CITA_E050_CIMENTAR = "E050.38.6.1"
CITA_E050_MUROS = "E050.6.2.1g"
NOTA_E050 = (
    "LO QUE LA E.050 DICE DE CIMENTAR SOBRE ESTE SUELO: el 38.6.1 no permite "
    "cimentar directamente sobre suelos licuables, y el 6.2.1 g) exige el "
    "EMS para los muros de contencion de mas de 2.00 m, que un cabezal alto "
    "puede ser. Lectura que el proyecto declara [N→], no un cumplimiento: "
    "para la obra vial rigen el Manual de Puentes (2.4.3.11.1, que diseña "
    "para baja probabilidad de colapso y admite daños) y AASHTO LRFD "
    "10.5.4.2, que no prohibe el apoyo sino que obliga a evaluar los efectos "
    "de la licuacion; la E.050 trata de edificaciones «y otras obras "
    "indicadas en esta Norma» (Art. 1), de modo que su 38.6.1 no se descarta "
    "para los muros: aplicarlo o no a los cabezales lo decide, por escrito, "
    "quien acepta el riesgo residual.")

# --- desempeño de la licuacion --- La cita de las dos configuraciones de
# AASHTO 10.5.4.2: la NO licuada es la que calculan E1 a E3.
CITA_DOS_CONFIGURACIONES = "AASHTO_LRFD_9.10.5.4.2#DOS_CONFIGURACIONES"
NOTA_DESEMPENO = (
    "Con el enfoque POR DESEMPEÑO el proyecto acepta que el suelo licue y "
    "diseña para el nivel que declara, con medidas que limitan y localizan "
    "el daño. AASHTO 10.5.4.2 pide analizar dos configuraciones: la NO "
    "licuada es la que el programa calcula (las filas sismicas E1 a E3 de "
    "los cabezales, con el suelo de fundacion sin degradar); la LICUADA "
    "--flujo, corrimiento y asentamiento de los extremos-- la evalua el "
    "estudio declarado, fuera del programa. Lo unico de la configuracion "
    "licuada que el programa SI verifica es la flotacion del conducto con la "
    "sobrepresion de poros del suelo lateral (fila V7-L), donde la base "
    "exterior queda bajo el freatico medido. La fila no es un cumplimiento: "
    "con la aceptacion del asesor o de la entidad declarada es un RIESGO "
    "ACEPTADO POR DESEMPEÑO, que el titular cuenta aparte; sin ella --o solo "
    "con la del autor del diseño-- es una condicion del cierre.")


def _aviso_de_desempeno(declarada: dict, traza: str) -> str:
    """El aviso del punto con el diseño por desempeño declarado."""
    aceptacion = _estado_de_la_aceptacion(declarada)
    return ("licuefaccion: el expediente declara que el suelo LICUA "
            f"(documento: {traza}); el proyecto la trata POR DESEMPEÑO "
            f"(nivel: {declarada[CAMPO_NIVEL_DESEMPENO]}), evaluado fuera del "
            f"programa en {declarada[CAMPO_ESTUDIO_DESEMPENO]}; medidas: "
            f"{declarada[CAMPO_MITIGACION]}; {aceptacion}. No es un "
            "cumplimiento: las filas sismicas E1 a E3 de los cabezales valen "
            "para la configuracion NO licuada (AASHTO 10.5.4.2)")


def _licua_y_condicionada(v: Optional[Verificacion]) -> bool:
    return (v is not None and v.estado is EstadoDeVerificacion.INDICADOR
            and v.valor_obtenido == RESULTADO_LICUA)


def condicion_de_licuefaccion(v: Optional[Verificacion],
                              declarada: Optional[dict] = None
                              ) -> Optional[str]:
    """
    --- aud2 M-04 --- El texto de la condicion cuando el expediente declara
    que el suelo del punto LICUA y la mitigacion declarada no se verifica (la fila
    0B.1 en estado INDICADOR); None en cualquier otro caso (no licua, no
    aplica, no evaluada).

    Es lo que el titular cuenta como condicion del cierre y lo que se lleva
    a las filas sismicas E1 a E3 de los cabezales del punto
    (`M9.condicionar_por_licuefaccion`): esas filas usan el suelo de
    fundacion sin degradar, y con suelo que licua solo valen si la
    mitigacion funciona (AASHTO LRFD 10.5.4.2).

    --- desempeño de la licuacion --- `declarada` es el dato validado del
    punto. Con el enfoque por desempeño Y la aceptacion declarada no hay
    condicion: es un riesgo aceptado (`riesgo_aceptado_de_licuefaccion`).
    Con el enfoque por desempeño sin la aceptacion --o solo con la del autor
    (auditoria Fable 09/12, B-1)--, la condicion es esa.
    """
    if not _licua_y_condicionada(v) or desempeno_aceptado(declarada):
        return None
    if es_desempeno(declarada):
        return ("el expediente declara que el suelo de fundacion LICUA y lo "
                "trata por desempeño, evaluado fuera del programa en "
                f"{declarada[CAMPO_ESTUDIO_DESEMPENO]}; "
                f"{_estado_de_la_aceptacion(declarada)}")
    return ("el expediente declara que el suelo de fundacion LICUA y la "
            "mitigacion declarada no se verifica (AASHTO LRFD 10.5.4.2: perdida de "
            "resistencia, asentamiento y desplazamiento lateral)")


def dato_de_la_condicion(declarada: Optional[dict]) -> str:
    """Lo que levanta la condicion de `condicion_de_licuefaccion`."""
    if es_desempeno(declarada):
        return (f"'{CLAVE_LICUEFACCION_EMS}.{CAMPO_ACEPTADO_POR}' con el rol "
                f"{' o '.join(ROLES_QUE_ACEPTAN)}: la aceptacion escrita del "
                "riesgo residual por quien no es el autor del diseño")
    return (f"'{CLAVE_LICUEFACCION_EMS}' con el resultado del EMS sobre el "
            "terreno mitigado, o la verificacion de la mitigacion")


def riesgo_aceptado_de_licuefaccion(v: Optional[Verificacion],
                                    declarada: Optional[dict]
                                    ) -> Optional[str]:
    """
    --- desempeño de la licuacion --- El texto del RIESGO ACEPTADO POR
    DESEMPEÑO del punto: el expediente declara que el suelo licua (fila 0B.1 en
    INDICADOR) y el dato declara el diseño por desempeño con su estudio y la
    aceptacion del riesgo residual. None en cualquier otro caso.

    No es un cumplimiento (el programa no evalua el desempeño: lo evalua el
    estudio) ni una condicion del cierre (no falta ningun dato: el estudio y
    la aceptacion estan declarados). El titular lo cuenta en su clase.
    """
    if not _licua_y_condicionada(v) or not desempeno_aceptado(declarada):
        return None
    return ("el expediente declara que el suelo de fundacion LICUA; diseño "
            f"por desempeño (nivel: {declarada[CAMPO_NIVEL_DESEMPENO]}), "
            f"evaluado fuera del programa en "
            f"{declarada[CAMPO_ESTUDIO_DESEMPENO]}; "
            f"{_estado_de_la_aceptacion(declarada)}")


# La marca corta de una fila que solo vale para la configuracion no licuada:
# la que la CLI y el JSON ponen al lado del veredicto (auditoria Fable 09/12,
# M-7), y con la que empieza el rotulo largo de la explicacion.
MARCA_CONFIGURACION_NO_LICUADA = "configuracion NO licuada"


def texto_configuracion_no_licuada(declarada: dict) -> str:
    """
    --- desempeño de la licuacion --- Lo que las filas sismicas E1 a E3 de
    un muro (el cabezal y sus aleros) dicen con el diseño por desempeño:
    valen para la configuracion NO licuada de AASHTO 10.5.4.2; la licuada
    esta en el estudio. Dice tambien quien acepta el riesgo o lo que falta.
    """
    return (f"{MARCA_CONFIGURACION_NO_LICUADA} de AASHTO LRFD 10.5.4.2 (suelo "
            "de fundacion sin degradar); la licuada la evalua "
            f"{declarada[CAMPO_ESTUDIO_DESEMPENO]}, fuera del programa; "
            f"{_estado_de_la_aceptacion(declarada)}")


def marca_de_las_filas_sismicas(v: Optional[Verificacion],
                                declarada: Optional[dict]
                                ) -> Optional[Tuple[str, bool]]:
    """
    --- auditoria Fable 09/12 (M-7) --- Con que se marcan las filas sismicas
    E1 a E3 de los muros del punto (cabezales Y aleros) cuando su suelo
    licua: (texto, es_configuracion_no_licuada), los dos argumentos de
    `M9.condicionar_por_licuefaccion`. Por desempeño, la configuracion no
    licuada, este o no aceptado el riesgo; con una mitigacion que nadie
    verifica, la condicion. None si el suelo no licua.
    """
    if not _licua_y_condicionada(v):
        return None
    if es_desempeno(declarada):
        return texto_configuracion_no_licuada(declarada), True
    return condicion_de_licuefaccion(v, declarada), False


# ===========================================================================
# --- desempeño de la licuacion --- V7-L: flotacion con la sobrepresion de
# poros del suelo lateral licuado
# ===========================================================================
# La flotacion de V7 (Fase 5) es hidrostatica. Con suelo que licua junto al
# conducto aparece ademas la sobrepresion de poros del suelo lateral, que
# empuja la base hacia arriba (AASHTO C10.5.4.2: la aceleracion sostenida
# «develop[s] excess pore-water pressure, thereby reducing effective stress
# and soil strength»; E.050 38.1: la licuacion es la perdida de la
# resistencia al corte por el incremento de la presion de poros). Es el unico
# mecanismo de la configuracion licuada que el programa verifica, y solo
# donde puede darse: la base EXTERIOR del conducto bajo el freatico medido
# (AASHTO 12.6.1: «buried structures with inverts below the water table»).

CLAVE_SUELO_LATERAL = "suelo_lateral_bajo_nf"
CAMPO_RU = "ru"
CAMPOS_SUELO_LATERAL = ("descripcion", CAMPO_RU) + CAMPOS_DE_TRAZA
# --- auditoria Fable del 09/12/2026 (m-5) --- DE DONDE SALE EL ru. Un ru
# menor que 1 rebaja la sobrepresion que empuja el conducto; si no lo respalda
# un ensayo ciclico es una adopcion, y la fila que cumple gracias a ella lo
# dice y deja una condicion. Opcional: sin el campo se lee «adoptado», el lado
# que no calla.
CAMPO_ORIGEN_RU = "origen_ru"
ORIGEN_RU_ENSAYO = "ensayo"
ORIGEN_RU_ADOPTADO = "adoptado"
ORIGENES_RU = (ORIGEN_RU_ENSAYO, ORIGEN_RU_ADOPTADO)
# --- cierre de E4/E5 (D1) --- EL ru CALCULADO: el conducto descansa sobre un
# manto drenante (grava en geotextil) y el suelo natural de debajo licua
# ENTERO. Lo mas que sube por el manto es lo que deja pasar el natural con el
# gradiente critico, y la sobrepresion bajo la base es lo que cuesta sacarlo
# por la grava: Darcy, sin adoptar ningun ru.
CAMPO_DRENAJE = "drenaje"
ORIGEN_RU_DRENAJE = "drenaje"
CAMPO_K_DREN = "k_dren_m_s"
CAMPO_K_NATURAL = "k_natural_m_s"
CAMPO_GAMMA_NATURAL = "gamma_sat_natural_kn_m3"
CAMPO_SEMIANCHO = "semiancho_m"
CAMPO_RECORRIDO = "recorrido_m"
CAMPO_ESPESOR_DREN = "espesor_m"
CAMPOS_DRENAJE = (CAMPO_K_DREN, CAMPO_K_NATURAL, CAMPO_GAMMA_NATURAL,
                  CAMPO_SEMIANCHO, CAMPO_RECORRIDO, CAMPO_ESPESOR_DREN)
SIMBOLO_MARGEN_DREN = "margen_k"
# Las permeabilidades entran sin ensayo: con menos margen que este, V7-L
# cumple pero la condicion del cierre sigue.
MARGEN_DE_PERMEABILIDAD = 10.0   # literal-ok: un orden de magnitud, lo que yerra una permeabilidad sin ensayo
CITA_DRENAJE = "AASHTO_LRFD_9.C11.8.8#DRENAJE"
# Los ru con que el paso imprime la sensibilidad de la fila.
RU_DE_LA_SENSIBILIDAD = (0.0, 0.25, 0.5, 0.75, 1.0)   # literal-ok: escalones de un barrido impreso, no un umbral
SIMBOLO_RU_LIMITE = "ru_limite"
CRITERIO_RU_LICUADO = "ru_suelo_lateral_licuado"
CODIGO_FLOTACION_LICUADA = "V7-L"
CITA_FLOTACION = "AASHTO_LRFD_9.12.6.1#FLOTACION"
CITA_PRESION_DE_POROS = "AASHTO_LRFD_9.C10.5.4.2#PRESION_DE_POROS"
CITA_E050_PRESION_DE_POROS = "E050.38.1#PRESION_DE_POROS"
# --- auditoria Fable del 09/12/2026 (B-1, Codex 2) --- V7-L no se combina
# con la crecida.
CITA_EVENTOS_SEPARADOS = "AASHTO_LRFD_9.C3.4.1#EVENTOS_SEPARADOS"
CITA_FREATICO_SISMICO = "AASHTO_LRFD_9.C11.5.6#FREATICO_SISMICO"
NOTA_SIN_LA_CRECIDA = (
    "NO SE COMBINA CON LA CRECIDA: el sismo y la crecida son dos acciones "
    "extremas independientes, y AASHTO LRFD manda aplicarlas por separado "
    "porque su probabilidad conjunta es muy baja (C3.4.1); el freatico que "
    "acompaña al sismo es el medio o una estimacion razonable, no el maximo "
    "(C11.5.6, que lo dice del empuje sismico de los muros; aqui, por "
    "analogia [N→]). El nivel de la crecida lo verifica V7.")
NUMERAL_FLOTACION_LICUADA = ReferenciaNormativa(
    seccion_hoja_ruta="Fase 0-bis",
    numeral_norma="AASHTO LRFD 9a ed., 12.6.1, pag. impresa 12-14, y "
                  "C10.5.4.2, pag. impresa 10-34; RNE E.050, Art. 38.1, "
                  "pag. 51",
)
ETAPA_FLOTACION_LICUADA = ("flotacion con la sobrepresion de poros del suelo "
                           "lateral (V7-L, Fase 0-bis)")


def validar_suelo_lateral(bruto: Any) -> dict:
    """
    Forma y dominio del dato `suelo_lateral_bajo_nf` del punto, al CARGAR
    `--datos-externos`: el suelo que queda a los lados del conducto bajo el
    freatico, cuando NO es el natural que el EMS declara licuable (p. ej. un
    relleno granular compactado que el proyecto especifica):

        {"descripcion": "...", "ru": <real en [0, 1]>,
         "documento": "...", "fecha": "...", "metodo": "...",
         "origen_ru": "ensayo" | "adoptado"}          (opcional)

    `ru` es la razon de sobrepresion de poros que el estudio le asigna con el
    sismo de evaluacion: 0 si no genera sobrepresion, 1 si licua entero. Es
    dato del estudio, con su traza; V7-L imprime al lado el ru con que
    dejaria de cumplir. `origen_ru` dice si lo da un ensayo ciclico o se
    adopta; sin el campo, adoptado.

    O, en vez de `ru` y `origen_ru`, `drenaje` (cierre de E4/E5): el manto
    drenante sobre el que descansa el conducto, con el natural licuado
    entero debajo. El ru lo calcula el programa (`ru_con_drenaje`):

        {"k_dren_m_s", "k_natural_m_s", "gamma_sat_natural_kn_m3",
         "semiancho_m", "recorrido_m", "espesor_m"}
    """
    if isinstance(bruto, dict) and CAMPO_DRENAJE in bruto:
        return _suelo_lateral_con_drenaje(bruto)
    if not isinstance(bruto, dict) or \
            set(bruto) - {CAMPO_ORIGEN_RU} != set(CAMPOS_SUELO_LATERAL):
        raise DatoInvalidoError(
            CLAVE_SUELO_LATERAL, valor=bruto,
            motivo="es un objeto con " + ", ".join(CAMPOS_SUELO_LATERAL)
                   + f" y, si se quiere, {CAMPO_ORIGEN_RU}")
    origen_ru = bruto.get(CAMPO_ORIGEN_RU, ORIGEN_RU_ADOPTADO)
    if origen_ru not in ORIGENES_RU:
        raise DatoInvalidoError(
            f"{CLAVE_SUELO_LATERAL}.{CAMPO_ORIGEN_RU}", valor=origen_ru,
            motivo="es " + " o ".join(ORIGENES_RU))
    ru = bruto[CAMPO_RU]
    if isinstance(ru, bool) or not isinstance(ru, numbers.Real) \
            or not math.isfinite(ru) or ru < 0 or ru > RU_MAX_FISICO:
        raise DatoInvalidoError(
            f"{CLAVE_SUELO_LATERAL}.{CAMPO_RU}", valor=ru,
            motivo="la razon de sobrepresion de poros es un real entre 0 y "
                   f"{RU_MAX_FISICO:g}")
    normal = {CAMPO_RU: float(ru), CAMPO_ORIGEN_RU: origen_ru}
    for campo in ("descripcion",) + CAMPOS_DE_TRAZA:
        normal[campo] = _texto(campo, bruto[campo])
    return normal


def _suelo_lateral_con_drenaje(bruto: dict) -> dict:
    """`suelo_lateral_bajo_nf` con el manto drenante (`CAMPO_DRENAJE`)."""
    exige = {"descripcion", CAMPO_DRENAJE} | set(CAMPOS_DE_TRAZA)
    drenaje = bruto[CAMPO_DRENAJE]
    if set(bruto) != exige or not isinstance(drenaje, dict) \
            or set(drenaje) != set(CAMPOS_DRENAJE):
        raise DatoInvalidoError(
            CLAVE_SUELO_LATERAL, valor=bruto,
            motivo=f"con '{CAMPO_DRENAJE}' el ru lo calcula el programa: van "
                   + ", ".join(sorted(exige)) + ", sin 'ru' ni "
                   f"'{CAMPO_ORIGEN_RU}', y dentro de '{CAMPO_DRENAJE}', "
                   + ", ".join(CAMPOS_DRENAJE))
    for campo in CAMPOS_DRENAJE:
        x = drenaje[campo]
        if isinstance(x, bool) or not isinstance(x, numbers.Real) \
                or not math.isfinite(x) or not x > 0:
            raise DatoInvalidoError(
                f"{CLAVE_SUELO_LATERAL}.{CAMPO_DRENAJE}.{campo}", valor=x,
                motivo="es un real positivo")
    if not drenaje[CAMPO_GAMMA_NATURAL] > GAMMA_AGUA_KN_M3:
        raise DatoInvalidoError(
            f"{CLAVE_SUELO_LATERAL}.{CAMPO_DRENAJE}.{CAMPO_GAMMA_NATURAL}",
            valor=drenaje[CAMPO_GAMMA_NATURAL],
            motivo="el peso especifico saturado tiene que superar al del agua")
    normal = {CAMPO_ORIGEN_RU: ORIGEN_RU_DRENAJE,
              CAMPO_DRENAJE: {c: float(drenaje[c]) for c in CAMPOS_DRENAJE}}
    for campo in ("descripcion",) + CAMPOS_DE_TRAZA:
        normal[campo] = _texto(campo, bruto[campo])
    return normal


def espesor_del_manto(suelo_lateral: Optional[dict]) -> float:
    """El manto drenante a cada lado del conducto, m: el de `drenaje` en
    `suelo_lateral_bajo_nf`, o 0 sin el (M12 lo excava con la zanja)."""
    drenaje = (suelo_lateral or {}).get(CAMPO_DRENAJE)
    return 0.0 if drenaje is None else drenaje[CAMPO_ESPESOR_DREN]


def carga_en_el_dren_m(drenaje: dict) -> float:
    """
    --- cierre de E4/E5 (D1) --- La carga, en m de agua, que hace falta para
    sacar por el manto drenante lo que el suelo natural licuado le entrega:

        i_c = (gamma_sat - gamma_w)/gamma_w ;  q = k_natural·i_c
        dh  = q·b·L/(k_dren·e)

    `i_c` es el gradiente critico, el mayor con que puede subir el agua de un
    suelo licuado entero: con el su esfuerzo efectivo ya es nulo. `b` es el
    semiancho que recibe, `L` lo que recorre hasta donde drena y `e` el
    espesor del manto. Todo el caudal recorre todo el camino: del lado
    seguro.
    """
    i_c = (drenaje[CAMPO_GAMMA_NATURAL] - GAMMA_AGUA_KN_M3) / GAMMA_AGUA_KN_M3
    q = drenaje[CAMPO_K_NATURAL] * i_c
    return (q * drenaje[CAMPO_SEMIANCHO] * drenaje[CAMPO_RECORRIDO]
            / (drenaje[CAMPO_K_DREN] * drenaje[CAMPO_ESPESOR_DREN]))


def ru_con_drenaje(drenaje: dict, sigma_v0: float) -> float:
    """La razon de sobrepresion bajo la base con el manto drenante, hasta 1."""
    return min(RU_MAX_FISICO,
               GAMMA_AGUA_KN_M3 * carga_en_el_dren_m(drenaje) / sigma_v0)


def flotacion_con_suelo_lateral_licuado(*, punto: Any, material: Any,
                                        seccion: Any,
                                        suelo_lateral: Optional[dict]
                                        ) -> Verificacion:
    """
    Fila V7-L: el conducto VACIO no flota con la sobrepresion de poros del
    suelo lateral licuado. Mismo equilibrio de factores de carga que V7
    (`M5.v7_flotacion`, con los mismos gamma de 'factores_carga_aashto'), con
    el termino de la sobrepresion sumado a la subpresion:

        gamma_DC*DC + gamma_EV*EV  >=  gamma_WA*(U + Ud),
        Ud = ru * sigma'_v0 * Bc

    LA COMPROBACION SE HACE CON EL FREATICO MEDIDO (columna NF_profundidad_m)
    y no con el nivel de diseño de V7: la sobrepresion nace en el suelo
    saturado bajo el freatico, que es el que licua, y V7 ya verifica aparte
    el nivel de la crecida. U es la subpresion bajo ese nivel (Manual de
    Puentes 2.4.3.8.2); sigma'_v0 es el esfuerzo efectivo del suelo lateral
    a la cota de la base exterior, con la columna desde la base hasta la
    subrasante: humedo sobre el freatico ('peso_especifico_relleno_kn_m3') y
    sumergido bajo el ('peso_especifico_saturado_relleno_kn_m3' menos el
    agua). Bc es el ancho exterior, el mismo de V7.

    ru: el del suelo lateral que el punto declara (`suelo_lateral_bajo_nf`,
    del estudio), o, si no declara ninguno, el del suelo natural que el EMS
    declara licuable: 'ru_suelo_lateral_licuado' [C].

    NO SE COMBINA CON LA CRECIDA. El sismo y la crecida son dos acciones
    extremas que AASHTO manda aplicar por separado (C3.4.1), y el freatico
    que acompaña al sismo es el medio y no el maximo (C11.5.6, que lo dice
    del empuje sismico de los muros; aqui, por analogia).

    Con la base exterior SOBRE el freatico medido no hay suelo licuado a los
    lados que empuje la base: la fila sale NO APLICA, con los metros que la
    separan (auditoria Fable 09/12, m-6: antes no salia y la memoria callaba
    que se hubiera mirado). Se detiene con `DatoFaltanteError` si el punto no
    trae NF_profundidad_m.
    """
    nf = punto.NF_profundidad_m
    if nf is None:
        raise DatoFaltanteError(
            "NF_profundidad_m", id_punto=punto.id,
            detalle=("el expediente declara que el suelo licua y la fila V7-L "
                     "necesita el freatico medido del punto para saber si la "
                     "base del conducto queda bajo el (AASHTO 12.6.1)"))
    t = espesor_pared(material, seccion.altura)
    cota_nivel = punto.cota_terreno - nf
    clave_ext = cota_clave(punto=punto, material=material, seccion=seccion)
    canto = seccion.canto_exterior(t)
    fondo_ext = clave_ext - canto
    h_agua = cota_nivel - fondo_ext
    if not h_agua > TOL_UMBRAL_NORMATIVO:
        return _v7l_no_aplica(cota_nivel=cota_nivel, fondo_ext=fondo_ext,
                              nf=nf)
    altura_relleno = max(0.0, altura_relleno_sobre_clave(
        punto=punto, material=material, seccion=seccion))
    U = empuje_flotacion_bajo_el_nivel_kn_m(seccion=seccion, espesor=t,
                                            altura_agua=h_agua)
    EV, _gamma_sat_ev = peso_relleno_bajo_el_nivel_kn_m(
        seccion=seccion, espesor=t, altura_relleno=altura_relleno,
        altura_sumergida=max(cota_nivel - clave_ext, 0.0))
    DC, procedencia_dc = peso_propio_conducto_kn_m(
        material=material, seccion=seccion, espesor=t)
    g = factores_carga_flotacion(material=material)
    gamma_h = ca.valor(CRITERIO_PESO_RELLENO)
    gamma_sat = ca.valor(CRITERIO_PESO_SATURADO)
    columna = canto + altura_relleno
    h_w = min(h_agua, columna)
    sigma_v0 = gamma_h * (columna - h_w) + (gamma_sat - GAMMA_AGUA_KN_M3) * h_w
    Bc = seccion.ancho_exterior(t)
    if suelo_lateral is None:
        ru = ca.valor(CRITERIO_RU_LICUADO)
        procedencia_ru = (f"criterio '{CRITERIO_RU_LICUADO}' [C]: el suelo "
                          "lateral es el natural, que el expediente declara "
                          "licuable; licuado entero, la sobrepresion iguala al "
                          "esfuerzo efectivo inicial (E.050 38.1)")
    elif CAMPO_DRENAJE in suelo_lateral:
        drenaje = suelo_lateral[CAMPO_DRENAJE]
        ru = ru_con_drenaje(drenaje, sigma_v0)
        procedencia_ru = (
            "CALCULADO con el suelo natural licuado entero y el manto "
            f"drenante del punto: {suelo_lateral['descripcion']} "
            f"({suelo_lateral['documento']}, {suelo_lateral['fecha']}; "
            f"{suelo_lateral['metodo']}): gamma_w·dh/sigma'_v0")
    else:
        ru = suelo_lateral[CAMPO_RU]
        procedencia_ru = (f"dato '{CLAVE_SUELO_LATERAL}' del punto: "
                          f"{suelo_lateral['descripcion']} "
                          f"({suelo_lateral['documento']}, "
                          f"{suelo_lateral['fecha']}; "
                          f"{suelo_lateral['metodo']}), "
                          + ("de un ensayo ciclico"
                             if suelo_lateral[CAMPO_ORIGEN_RU]
                             == ORIGEN_RU_ENSAYO else
                             "ADOPTADO, sin ensayo ciclico"))
    Ud = ru * sigma_v0 * Bc
    estabilizante = g.gamma_DC * DC + g.gamma_EV * EV
    desestabilizante = g.gamma_WA * (U + Ud)
    cumple = estabilizante >= desestabilizante - TOL_UMBRAL_NORMATIVO
    empuje_por_ru = g.gamma_WA * sigma_v0 * Bc
    ru_limite = ((estabilizante - g.gamma_WA * U) / empuje_por_ru
                 if empuje_por_ru > 0 else None)
    texto_limite = ("" if ru_limite is None else
                    f"; con estas cargas deja de cumplir con ru > "
                    f"{ru_limite:.2f}")
    # --- cierre de E4/E5 (D1) --- cuanto mas permeable que lo necesario es
    # la grava frente al natural: el margen con que decide la fila.
    drenaje = (suelo_lateral or {}).get(CAMPO_DRENAJE)
    del_dren: Tuple[Magnitud, ...] = ()
    citas_del_dren: Tuple[str, ...] = ()
    if drenaje is not None:
        dh = carga_en_el_dren_m(drenaje)
        del_dren = (
            Magnitud("k_dren", drenaje[CAMPO_K_DREN], "m/s", "manto drenante",
                     cifras=CIFRAS_FACTOR),
            Magnitud("k_natural", drenaje[CAMPO_K_NATURAL], "m/s",
                     "suelo natural de debajo", cifras=CIFRAS_FACTOR),
            Magnitud("dh", dh, "m", "q·b·L/(k_dren·e), con q = "
                     "k_natural·(gamma_sat - gamma_w)/gamma_w: el gradiente "
                     f"critico; b = {drenaje[CAMPO_SEMIANCHO]:g} m, L = "
                     f"{drenaje[CAMPO_RECORRIDO]:g} m, e = "
                     f"{drenaje[CAMPO_ESPESOR_DREN]:g} m",
                     cifras=CIFRAS_FACTOR))
        if ru_limite is not None and ru_limite > 0:
            margen = ru_limite * sigma_v0 / (GAMMA_AGUA_KN_M3 * dh)
            del_dren += (Magnitud(
                SIMBOLO_MARGEN_DREN, margen, "",
                "veces que la razon k_natural/k_dren puede crecer antes de "
                "que la fila deje de cumplir", cifras=CIFRAS_FACTOR),)
        citas_del_dren = (CITA_DRENAJE,)
    # --- auditoria Fable 09/12 (m-5) --- la sensibilidad al ru, impresa.
    holguras = [(x, estabilizante - g.gamma_WA * U - x * empuje_por_ru)
                for x in RU_DE_LA_SENSIBILIDAD]
    sensibilidad = "; ".join(
        f"ru = {x:.2f}, "
        + ("cumple" if h >= -TOL_UMBRAL_NORMATIVO else "NO cumple")
        + f" ({h:+.1f} kN/m)" for x, h in holguras)
    p = paso(
        "F0.FLOTACION_LICUADA", codigo=CODIGO_FLOTACION_LICUADA,
        que=("Flotacion del conducto vacio con la sobrepresion de poros del "
             "suelo lateral licuado (configuracion licuada)"),
        formula=("gamma_DC*DC + gamma_EV*EV >= gamma_WA*(U + Ud) ; "
                 "Ud = ru*sigma'_v0*Bc"),
        formula_cita_id=CITA_FLOTACION,
        citas_textuales=(CITA_FLOTACION, CITA_PRESION_DE_POROS,
                         CITA_E050_PRESION_DE_POROS,
                         CITA_EVENTOS_SEPARADOS, CITA_FREATICO_SISMICO)
        + citas_del_dren,
        sustitucion=(
            Magnitud("cota_freatico", cota_nivel, "msnm",
                     "cota_terreno - NF_profundidad_m: el freatico MEDIDO del "
                     "punto, sin la crecida de V7", cifras=CIFRAS_MAGNITUD),
            Magnitud("h_agua", h_agua, "m", "freatico sobre la base EXTERIOR "
                     "del conducto", cifras=CIFRAS_MAGNITUD),
            Magnitud("Bc", Bc, "m", "ancho exterior, el mismo de V7",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("U", U, "kN/m", "subpresion bajo el freatico (Manual de "
                     "Puentes 2.4.3.8.2)", cifras=CIFRAS_MAGNITUD),
            Magnitud("EV", EV, "kN/m", "peso del relleno sobre la clave",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("DC", DC, "kN/m", procedencia_dc, cifras=CIFRAS_MAGNITUD),
            Magnitud("sigma'_v0", sigma_v0, "kPa",
                     "esfuerzo efectivo del suelo lateral a la cota de la "
                     f"base: {gamma_h:g} kN/m3 sobre el freatico y "
                     f"({gamma_sat:g} - agua) bajo el, en "
                     f"{columna:.2f} m de columna hasta la subrasante",
                     cifras=CIFRAS_MAGNITUD),
            *del_dren,
            Magnitud("ru", ru, "", procedencia_ru, cifras=CIFRAS_FACTOR),
            Magnitud("Ud", Ud, "kN/m", "sobrepresion de poros sobre la base",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("gamma_DC", g.gamma_DC, "", "el minimo de V7",
                     cifras=CIFRAS_FACTOR),
            Magnitud("gamma_EV", g.gamma_EV, "", "el minimo de V7",
                     cifras=CIFRAS_FACTOR),
            Magnitud("gamma_WA", g.gamma_WA, "", "el de V7, aplicado tambien "
                     "a Ud: la sobrepresion es presion de agua",
                     cifras=CIFRAS_FACTOR),
            *(() if ru_limite is None else (
                Magnitud(SIMBOLO_RU_LIMITE, ru_limite, "",
                         "el ru con que la fila deja de cumplir: "
                         "(gamma_DC*DC + gamma_EV*EV - gamma_WA*U)/"
                         "(gamma_WA*sigma'_v0*Bc)", cifras=CIFRAS_FACTOR),))),
        resultado=Magnitud("accion estabilizante", estabilizante, "kN/m",
                           "gamma_DC*DC + gamma_EV*EV", cifras=CIFRAS_MAGNITUD),
        umbral=Umbral(
            descripcion="subpresion y sobrepresion de poros mayoradas "
                        "(gamma_WA*(U + Ud))",
            valor=desestabilizante, unidad="kN/m", cita_id=CITA_FLOTACION,
            caracter="EXIGENCIA de evaluar la flotacion de las estructuras "
                     "enterradas con el invert bajo el freatico («shall be "
                     "evaluated»); la fuente no trata la sobrepresion de la "
                     "licuacion",
            aplicacion="Extension del proyecto: al equilibrio de V7 se le "
                       "suma la sobrepresion de poros del suelo lateral "
                       "licuado, por el mecanismo de C10.5.4.2 y E.050 38.1",
            criterio_aplicado=(CRITERIO_RU_LICUADO if suelo_lateral is None
                               else None)),
        veredicto=Veredicto(
            tipo=(TipoDeVeredicto.CUMPLE if cumple
                  else TipoDeVeredicto.NO_CUMPLE),
            margen=estabilizante - desestabilizante, unidad="kN/m",
            explicacion=("el conducto vacio no flota con el suelo lateral "
                         f"licuado (ru = {ru:.2f}){texto_limite}" if cumple
                         else "la subpresion y la sobrepresion de poros "
                              "superan lo que sujeta al conducto: flota con "
                              f"el suelo lateral licuado (ru = {ru:.2f})"
                              f"{texto_limite}")),
        nota_del_proyecto=(
            "La flotacion de V7 es hidrostatica y no ve la licuacion. Esta "
            "fila es la parte de la configuracion licuada que el programa "
            "verifica: se calcula solo donde la base exterior queda bajo el "
            "freatico medido; donde queda sobre el, el suelo que licua esta "
            "debajo y no a los lados, no hay sobrepresion que empuje la base "
            "y la fila sale «no aplica». " + NOTA_SIN_LA_CRECIDA
            + " Sensibilidad al ru, que es lo que decide la fila: "
            + sensibilidad + ". El esfuerzo efectivo se calcula con los pesos "
            "especificos del relleno, que son los del suelo lateral cuando "
            "el proyecto lo reemplaza y una aproximacion del natural cuando "
            "no."))
    return Verificacion(
        cumple=cumple, numeral=NUMERAL_FLOTACION_LICUADA,
        valor_obtenido=estabilizante, valor_admisible=desestabilizante,
        criterio_aplicado=(CRITERIO_RU_LICUADO if suelo_lateral is None
                           else None),
        codigo=CODIGO_FLOTACION_LICUADA, paso=p)


def _v7l_no_aplica(*, cota_nivel: float, fondo_ext: float,
                   nf: float) -> Verificacion:
    """
    --- auditoria Fable 09/12 (m-6) --- V7-L con la base exterior sobre el
    freatico medido: NO APLICA, con los metros que la separan y lo que ese
    margen no incluye.
    """
    sobre = fondo_ext - cota_nivel
    motivo = (f"base exterior {sobre:.2f} m sobre el nivel freatico medido "
              f"(NF a {nf:.2f} m del terreno, cota {cota_nivel:.2f} msnm): no "
              "hay suelo licuado a los lados que empuje la base. El ascenso "
              "estacional del freatico no esta medido y ese margen no lo "
              "incluye")
    p = paso(
        "F0.FLOTACION_LICUADA", codigo=CODIGO_FLOTACION_LICUADA,
        que=("Flotacion del conducto vacio con la sobrepresion de poros del "
             "suelo lateral licuado (configuracion licuada)"),
        formula="exigible si cota_base_exterior < cota_freatico",
        formula_cita_id=CITA_FLOTACION,
        citas_textuales=(CITA_FLOTACION, CITA_FREATICO_SISMICO),
        sustitucion=(
            Magnitud("cota_base_exterior", fondo_ext, "msnm",
                     "fondo exterior del conducto", cifras=CIFRAS_MAGNITUD),
            Magnitud("cota_freatico", cota_nivel, "msnm",
                     "cota_terreno - NF_profundidad_m: el freatico MEDIDO del "
                     "punto", cifras=CIFRAS_MAGNITUD)),
        resultado=Magnitud("base sobre el freatico", sobre, "m",
                           "cota_base_exterior - cota_freatico",
                           cifras=CIFRAS_MAGNITUD),
        veredicto=Veredicto(tipo=TipoDeVeredicto.SIN_VEREDICTO,
                            explicacion=motivo),
        nota_del_proyecto=NOTA_SIN_LA_CRECIDA)
    return Verificacion(
        cumple=True, numeral=NUMERAL_FLOTACION_LICUADA,
        valor_obtenido=None, valor_admisible=None, criterio_aplicado=None,
        codigo=CODIGO_FLOTACION_LICUADA, paso=p,
        estado=EstadoDeVerificacion.NO_APLICA, motivo_no_aplica=motivo)


def condicion_del_ru_adoptado(v: Optional[Verificacion],
                              suelo_lateral: Optional[dict]
                              ) -> Optional[Tuple[str, str]]:
    """
    --- auditoria Fable 09/12 (m-5) --- (que, dato) de la condicion del
    cierre cuando V7-L CUMPLE con el ru de un suelo lateral ADOPTADO, sin
    ensayo, y dejaria de cumplir con un ru fisicamente posible. None si no:
    V7-L no se calculo, no cumple (ya es un incumplimiento), el suelo es el
    natural licuado entero, el ru sale de un ensayo, o la fila cumple con
    cualquier ru hasta 1.

    --- cierre de E4/E5 (D1) --- Con el manto drenante el ru se calcula: la
    condicion sigue si las permeabilidades, que entran sin ensayo, no dejan
    un orden de magnitud de margen (`MARGEN_DE_PERMEABILIDAD`).
    """
    if (v is None or v.estado is not EstadoDeVerificacion.CUMPLE
            or suelo_lateral is None):
        return None
    if suelo_lateral[CAMPO_ORIGEN_RU] == ORIGEN_RU_DRENAJE:
        margen = next((m.valor for m in v.paso.sustitucion
                       if m.simbolo == SIMBOLO_MARGEN_DREN), None)
        if margen is None or margen >= MARGEN_DE_PERMEABILIDAD:
            return None
        return (f"flotacion con el suelo lateral licuado (V7-L): cumple con "
                f"el manto drenante declarado ({suelo_lateral['documento']}), "
                f"pero con solo {margen:.1f} veces de margen en las "
                "permeabilidades, que no tienen ensayo",
                "los ensayos de permeabilidad del suelo natural y del manto, "
                f"en '{CLAVE_SUELO_LATERAL}.{CAMPO_DRENAJE}'")
    if suelo_lateral[CAMPO_ORIGEN_RU] != ORIGEN_RU_ADOPTADO:
        return None
    limite = next((m.valor for m in v.paso.sustitucion
                   if m.simbolo == SIMBOLO_RU_LIMITE), None)
    if limite is None or limite >= RU_MAX_FISICO - TOL_UMBRAL_NORMATIVO:
        return None
    return (f"flotacion con el suelo lateral licuado (V7-L): cumple con el "
            f"ru = {suelo_lateral[CAMPO_RU]:.2f} ADOPTADO para el suelo "
            f"lateral declarado ({suelo_lateral['documento']}), y dejaria de "
            f"cumplir con ru > {limite:.2f}; ningun ensayo lo respalda",
            f"el ensayo ciclico que confirme ru <= {limite:.2f}, en "
            f"'{CLAVE_SUELO_LATERAL}' con '{CAMPO_ORIGEN_RU}' = "
            f"«{ORIGEN_RU_ENSAYO}»")


# ===========================================================================
# La clase de sitio medida frente a las filas de F_pga (VE-5, censo Sec. 5)
# ===========================================================================

CRITERIO_CLASE_SITIO = "clase_sitio"
DATO_PGA = "PGA_roca_B"
ETAPA_CLASE_SITIO = ("clase de sitio medida frente a las filas de 'F_pga' "
                     "(AASHTO 3.10.3.1 y 3.10.2)")
MOTIVO_METODO_NO_EVALUABLE_SITIO = (
    "método no evaluable (AASHTO 3.10.2, procedimiento específico de sitio)")


def contrastar_clase_sitio() -> Tuple[str, ...]:
    """
    La clase de sitio MEDIDA ('clase_sitio' [S]) contra las filas que
    'F_pga' [A] declara plausibles. AASHTO LRFD 9a ed., 3.10.3.1 (pag.
    impresa 3-101, cita AASHTO_LRFD_9.3.10.3.1): «Sites shall be classified
    by their stiffness...»; la fila es [A] SOLO mientras la clase falta (la
    ficha de 'F_pga' lo dice: la caracterizacion «deja una sola fila»).

    Sin clase declarada no hace nada y no la registra como usada (el [S]
    vacio se declara en el bloque de vacios, ver su `trazabilidad`). Con
    clase:
      * fila F: `MetodoNoEvaluableError` --la tabla no trae factor y el
        Art. 3.10.2 exige el procedimiento especifico de sitio («A
        Site-Specific Procedure shall be used»), que el programa no tiene--;
      * clase fuera de las filas de 'F_pga': `DatoInvalidoError` sobre
        'F_pga', que ya no describe al sitio medido;
      * clase dentro de varias filas: un AVISO con el factor medido y la
        envolvente que la cadena sismica sigue usando (del lado seguro);
      * 'F_pga' = la clase medida: nada que decir.
    Devuelve los avisos.
    """
    clase = ca.valor_si_declarado(CRITERIO_CLASE_SITIO)
    if clase is None:
        return ()
    if clase not in F_PGA_TABLA:
        raise DatoInvalidoError(
            CRITERIO_CLASE_SITIO, valor=clase,
            motivo="no es una clase de sitio de la Tabla 3.10.3.1-1 (A a F)")
    if F_PGA_EXIGE_ESTUDIO_DE_SITIO in F_PGA_TABLA[clase]:
        raise MetodoNoEvaluableError(
            que="factor de sitio de la cadena sismica",
            procedimiento="analisis de respuesta dinamica especifico del "
                          "sitio (AASHTO 3.10.2; Manual de Puentes "
                          "2.4.3.11.2)",
            motivo=f"la clase de sitio medida es {clase}: la Tabla "
                   "2.4.3.11.2.1.2-1 no trae factor para ella (Nota 2) y el "
                   "Art. 3.10.2 exige el procedimiento especifico de sitio "
                   "(«shall be used»), que este programa no implementa",
            rotulo=MOTIVO_METODO_NO_EVALUABLE_SITIO)
    filas = M9.clases_de_sitio_plausibles()
    if clase not in filas:
        raise DatoInvalidoError(
            M9.CRITERIO_F_PGA, valor=filas,
            motivo=f"la clase de sitio MEDIDA es {clase} ('{CRITERIO_CLASE_SITIO}') "
                   f"y no esta entre las filas que 'F_pga' declara "
                   f"plausibles ({', '.join(filas)}): con la clase medida la "
                   f"fila ya no es una eleccion. Declarar 'F_pga' = "
                   f"('{clase}',)")
    if len(filas) == 1:
        return ()
    PGA = ds.valor(DATO_PGA)
    lectura = ca.valor(M9.CRITERIO_F_PGA_LECTURA)
    medido = M9.factor_sitio_desde_tabla(clase=clase, PGA=PGA,
                                         lectura_extremos=lectura)
    envolvente = max(M9.factor_sitio_desde_tabla(clase=c, PGA=PGA,
                                                 lectura_extremos=lectura)
                     for c in filas)
    return (f"clase de sitio medida {clase}: F_pga = {medido:.2f} con su fila, "
            f"y la cadena sismica sigue con la envolvente de "
            f"{', '.join(filas)} ({envolvente:.2f}), del lado seguro. Con la "
            f"clase medida la fila deja de ser una eleccion: declarar 'F_pga' "
            f"= ('{clase}',)",)
