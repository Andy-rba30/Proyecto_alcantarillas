# -*- coding: utf-8 -*-
"""
M9_cabezal.newmark
==================
Submodulo de Fase 9 (`M9_cabezal`): E4 y E5 bajo sismo POR DESPLAZAMIENTO.

--- E4/E5 por desempeño (2026-12-09) --- AASHTO LRFD 11.6.5.2.2 deja reducir
k_h si el propietario admite que el muro se mueva, y manda estimar ese
movimiento con un bloque deslizante de Newmark. El analisis de taludes es
externo (GEO5 u otro), como el FS de E4 y E5: de el sale la aceleracion de
fluencia k_y de cada extremo (la k_h con que FS = 1). Aqui se calcula el
desplazamiento con la ec. A11.5.2-3 y se contrasta con el admisible.

LAS REGLAS, iguales para cualquier proyecto:

  * el estatico NUNCA se acoge: solo la condicion sismica;
  * el admisible lo fija el propietario, con su sustento y su fecha, ANTES
    del analisis: una fecha posterior a la del analisis no entra;
  * por encima de 2 in (el alcance del 0.5·k_h0 de 11.6.5.2.2) hace falta
    ademas la revision de las consecuencias del movimiento;
  * lo acepta alguien distinto del autor (el asesor o la entidad); sin esa
    aceptacion, un FS menor que 1/phi sigue en NO CUMPLE;
  * con la aceptacion, un FS menor que 1/phi y un desplazamiento dentro del
    admisible es un RIESGO ACEPTADO, nunca un cumplimiento; un desplazamiento
    mayor que el admisible es NO CUMPLE, tambien si el FS alcanza 1/phi.
"""

from __future__ import annotations

import math
from datetime import date
from typing import Any, Dict, Optional, Tuple

from src.constantes_fisicas import PULGADA_EN_MM
from src.constantes_normativas import (
    COEFICIENTES_NEWMARK_A11_5_2_3,
    DESPLAZAMIENTO_REFERENCIA_SUPERIOR_M,
)
from src.dominios import MILIMETROS_POR_METRO
from src.modelos import DatoInvalidoError
from src.tolerancias import TOL_FS_DECLARADO

CAMPO_DESEMPENO_SISMICO = "desempeno_sismico"
CAMPO_K_Y = "k_y"
CAMPO_POST_LICUACION = "post_licuacion"
CAMPOS_POR_CODIGO_OPCIONALES = (CAMPO_K_Y, CAMPO_POST_LICUACION)

CAMPO_D_ADM = "desplazamiento_admisible_m"
CAMPO_FECHA_ADM = "fecha_admisible"
CAMPO_SUSTENTO = "sustento"
CAMPO_K_MAX = "k_max"
CAMPO_PGV = "PGV_m_s"
CAMPO_CONSECUENCIAS = "revision_consecuencias"
CAMPO_ACEPTACION = "aceptado_por"
CAMPOS_NUMERICOS = (CAMPO_D_ADM, CAMPO_K_MAX, CAMPO_PGV)
CAMPOS_OBLIGATORIOS = (CAMPO_D_ADM, CAMPO_FECHA_ADM, CAMPO_SUSTENTO,
                       CAMPO_K_MAX, CAMPO_PGV)
CAMPOS_DE_DESEMPENO = CAMPOS_OBLIGATORIOS + (CAMPO_CONSECUENCIAS,
                                             CAMPO_ACEPTACION)
# Quien acepta, con la misma regla que la licuacion por desempeño: la
# firma del propio autor se imprime y no basta.
CAMPOS_DE_ACEPTACION = ("quien", "rol", "documento", "fecha")
ROLES = ("autor", "asesor", "entidad")
ROLES_QUE_ACEPTAN = ("asesor", "entidad")

# 2 in: hasta ahi llega el «1.0 to 2.0 in.» con que 11.6.5.2.2 da
# k_h = 0.5·k_h0 sin mas analisis.
D_SIN_REVISION_M = DESPLAZAMIENTO_REFERENCIA_SUPERIOR_M

CODIGO_NEWMARK = {"E4": "E4N", "E5": "E5N"}
CODIGO_LICUADA = {"E4": "E4L", "E5": "E5L"}

# Lo que el servicio añade al dato de cada cabezal (no es una clave que el
# proyecto declare): si la licuacion del punto es un riesgo aceptado por
# desempeño (`ML.riesgo_aceptado_de_licuefaccion`).
CAMPO_LICUACION_ACEPTADA = "licuacion_aceptada"


def _fecha(campo: str, valor: Any, id_punto: Optional[str]) -> date:
    try:
        return date.fromisoformat(str(valor).strip())
    except ValueError:
        raise DatoInvalidoError(
            campo, valor=valor, id_punto=id_punto,
            motivo="se espera una fecha ISO (AAAA-MM-DD)") from None


def _texto(campo: str, valor: Any, id_punto: Optional[str]) -> str:
    if not isinstance(valor, str) or not valor.strip():
        raise DatoInvalidoError(campo, valor=valor, id_punto=id_punto,
                                motivo="se espera un texto no vacio")
    return valor.strip()


def validar_desempeno_sismico(valor: Any, *, campo: str,
                              id_punto: Optional[str] = None) -> dict:
    """
    El desplazamiento admisible declarado y el sismo con que se calcula:
    `desplazamiento_admisible_m`, `fecha_admisible` (ISO), `sustento`,
    `k_max` y `PGV_m_s`; `revision_consecuencias` obligatoria si el admisible
    pasa de 2 in; y `aceptado_por`, lista de {quien, rol, documento, fecha}.
    """
    if not isinstance(valor, dict):
        raise DatoInvalidoError(campo, valor=valor, id_punto=id_punto,
                                motivo="se espera un objeto con "
                                       + ", ".join(CAMPOS_OBLIGATORIOS))
    faltan = [c for c in CAMPOS_OBLIGATORIOS if c not in valor]
    sobran = [c for c in valor if c not in CAMPOS_DE_DESEMPENO]
    if faltan or sobran:
        raise DatoInvalidoError(
            campo, valor=sorted(valor), id_punto=id_punto,
            motivo=(f"faltan {faltan}; " if faltan else "")
                   + (f"no se reconocen {sobran}; " if sobran else "")
                   + "se esperan " + ", ".join(CAMPOS_DE_DESEMPENO))
    limpio: Dict[str, Any] = {}
    for c in CAMPOS_NUMERICOS:
        x = valor[c]
        if (isinstance(x, bool) or not isinstance(x, (int, float))
                or not math.isfinite(x) or not x > 0):
            raise DatoInvalidoError(f"{campo}.{c}", valor=x,
                                    id_punto=id_punto,
                                    motivo="se espera un real positivo")
        limpio[c] = float(x)
    limpio[CAMPO_FECHA_ADM] = _fecha(f"{campo}.{CAMPO_FECHA_ADM}",
                                     valor[CAMPO_FECHA_ADM],
                                     id_punto).isoformat()
    limpio[CAMPO_SUSTENTO] = _texto(f"{campo}.{CAMPO_SUSTENTO}",
                                    valor[CAMPO_SUSTENTO], id_punto)
    if CAMPO_CONSECUENCIAS in valor:
        limpio[CAMPO_CONSECUENCIAS] = _texto(
            f"{campo}.{CAMPO_CONSECUENCIAS}", valor[CAMPO_CONSECUENCIAS],
            id_punto)
    elif limpio[CAMPO_D_ADM] > D_SIN_REVISION_M:
        raise DatoInvalidoError(
            f"{campo}.{CAMPO_CONSECUENCIAS}", valor=None, id_punto=id_punto,
            motivo=f"con un admisible de {limpio[CAMPO_D_ADM]:g} m (mas de 2 "
                   "in) falta la revision de las consecuencias del movimiento "
                   "sobre lo que el cabezal sostiene (AASHTO 11.6.5.2.2)")
    limpio[CAMPO_ACEPTACION] = _aceptaciones(valor.get(CAMPO_ACEPTACION),
                                             campo, id_punto)
    return limpio


def _aceptaciones(bruto: Any, campo: str,
                  id_punto: Optional[str]) -> Tuple[dict, ...]:
    """La lista `aceptado_por`, validada; vacia si no viene."""
    donde = f"{campo}.{CAMPO_ACEPTACION}"
    if bruto is None:
        return ()
    if not isinstance(bruto, (list, tuple)) or not bruto:
        raise DatoInvalidoError(
            donde, valor=bruto, id_punto=id_punto,
            motivo="es una lista con una aceptacion por firmante, cada una "
                   "con " + ", ".join(CAMPOS_DE_ACEPTACION))
    salida = []
    for a in bruto:
        if not isinstance(a, dict) or set(a) != set(CAMPOS_DE_ACEPTACION):
            raise DatoInvalidoError(
                donde, valor=a, id_punto=id_punto,
                motivo="cada aceptacion lleva "
                       + ", ".join(CAMPOS_DE_ACEPTACION))
        limpia = {c: _texto(f"{donde}.{c}", a[c], id_punto)
                  for c in CAMPOS_DE_ACEPTACION}
        _fecha(f"{donde}.fecha", limpia["fecha"], id_punto)
        if limpia["rol"] not in ROLES:
            raise DatoInvalidoError(f"{donde}.rol", valor=a["rol"],
                                    id_punto=id_punto,
                                    motivo="es uno de " + ", ".join(ROLES))
        salida.append(limpia)
    return tuple(salida)


def exigir_admisible_previo(desempeno: dict, fecha_del_analisis: str, *,
                            campo: str,
                            id_punto: Optional[str] = None) -> None:
    """
    El admisible se fija ANTES de ver el resultado: su fecha no puede ser
    posterior a la del analisis que se contrasta con el.
    """
    analisis = _fecha(f"{campo}.fecha", fecha_del_analisis, id_punto)
    if date.fromisoformat(desempeno[CAMPO_FECHA_ADM]) > analisis:
        raise DatoInvalidoError(
            f"{campo}.{CAMPO_DESEMPENO_SISMICO}.{CAMPO_FECHA_ADM}",
            valor=desempeno[CAMPO_FECHA_ADM], id_punto=id_punto,
            motivo="el desplazamiento admisible se fija antes del analisis, "
                   f"y este es del {fecha_del_analisis}")


def aceptado(desempeno: Optional[dict]) -> bool:
    """True si lo acepta alguien distinto del autor (asesor o entidad)."""
    return any(a["rol"] in ROLES_QUE_ACEPTAN
               for a in (desempeno or {}).get(CAMPO_ACEPTACION, ()))


def texto_de_la_aceptacion(desempeno: dict) -> str:
    """Quien acepta el admisible, o que nadie lo acepta todavia."""
    firmas = "; ".join(f"{a['quien']} ({a['rol']}; {a['documento']}, "
                       f"{a['fecha']})"
                       for a in desempeno[CAMPO_ACEPTACION])
    if aceptado(desempeno):
        return "aceptado por " + firmas
    if firmas:
        return ("aceptado SOLO por " + firmas + ": falta el asesor o la "
                "entidad")
    return "SIN aceptacion declarada"


def desplazamiento_newmark(*, k_y: float, k_max: float, PGV: float) -> float:
    """
    El desplazamiento permanente MEDIO, en m, de un bloque deslizante
    (AASHTO LRFD 9.ª ed., ec. A11.5.2-3, pag. impresa 11-157; todos los sitios
    menos la roca del centro y este de EE. UU.):

        log d = -1.51 - 0.74·log(k_y/k_h0) + 3.27·log(1 - k_y/k_h0)
                - 0.80·log(k_h0) + 1.59·log(PGV)

    con d en pulgadas y PGV en pulg/s: aqui entran y salen en SI. Con
    k_y >= k_max el bloque no se mueve: d = 0.
    """
    if not (k_y > 0 and k_max > 0 and PGV > 0):
        raise DatoInvalidoError(CAMPO_K_Y, valor=(k_y, k_max, PGV),
                                motivo="k_y, k_max y PGV son reales "
                                       "positivos")
    r = k_y / k_max
    if r >= 1:
        return 0.0
    pulgada = PULGADA_EN_MM / MILIMETROS_POR_METRO
    c0, c1, c2, c3, c4 = COEFICIENTES_NEWMARK_A11_5_2_3
    log_d = (c0 + c1 * math.log10(r) + c2 * math.log10(1 - r)
             + c3 * math.log10(k_max) + c4 * math.log10(PGV / pulgada))
    return 10 ** log_d * pulgada    # literal-ok: antilogaritmo decimal


def validar_campos_por_codigo(par: dict, *, campo: str,
                              id_punto: Optional[str] = None
                              ) -> Dict[str, float]:
    """`k_y` y `post_licuacion` de E4 o E5: reales positivos, opcionales."""
    salida = {}
    for c in CAMPOS_POR_CODIGO_OPCIONALES:
        if c not in par:
            continue
        x = par[c]
        if (isinstance(x, bool) or not isinstance(x, (int, float))
                or not math.isfinite(x) or not x > 0):
            raise DatoInvalidoError(f"{campo}.{c}", valor=x,
                                    id_punto=id_punto,
                                    motivo="se espera un real positivo")
        salida[c] = float(x)
    return salida


def exigir_coherencia(fs_sismico: float, k_y: float, k_h: Optional[float],
                      desempeno: dict, k_h0: Optional[float], *, campo: str,
                      id_punto: Optional[str] = None) -> None:
    """
    Que el FS sismico, k_y y el sismo declarados hablen del mismo analisis:
    FS >= 1 con k_h si y solo si k_y >= k_h, y k_max no menor que el k_h0 del
    programa (11.6.5.2.1).
    """
    k_max = desempeno[CAMPO_K_MAX]
    if k_h0 is not None and k_max < k_h0 - TOL_FS_DECLARADO:
        raise DatoInvalidoError(
            f"{campo}.{CAMPO_DESEMPENO_SISMICO}.{CAMPO_K_MAX}", valor=k_max,
            id_punto=id_punto,
            motivo=f"es menor que el k_h0 = {k_h0:g} con que el programa "
                   "calcula el empuje sismico")
    if k_h is not None and (
            (fs_sismico >= 1 + TOL_FS_DECLARADO
             and k_y < k_h - TOL_FS_DECLARADO)
            or (fs_sismico < 1 - TOL_FS_DECLARADO
                and k_y > k_h + TOL_FS_DECLARADO)):
        raise DatoInvalidoError(
            f"{campo}.{CAMPO_K_Y}", valor=k_y, id_punto=id_punto,
            motivo=f"no es coherente con el FS sismico {fs_sismico:g} a k_h = "
                   f"{k_h:g}: FS >= 1 si y solo si k_y >= k_h")

