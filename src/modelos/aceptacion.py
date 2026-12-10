# -*- coding: utf-8 -*-
"""
src.modelos.aceptacion
======================
La aceptacion de un riesgo residual, con UNA estructura para todo el
programa: una lista con una entrada por firmante, cada una con `quien`, su
`rol`, el `documento` en que consta y la `fecha` ISO (auditoria Fable del
09/12/2026, B-1). La comparten la licuacion tratada por desempeño
(`ML_licuefaccion`) y la estabilidad global sismica por desplazamiento
(`M9_cabezal.newmark`).

La del propio autor del diseño se imprime y no basta: aceptan el asesor o la
entidad.
"""

from __future__ import annotations

from datetime import date
from typing import Any, Iterable, Optional, Tuple

from src.modelos.errores import DatoInvalidoError

CAMPO_ACEPTADO_POR = "aceptado_por"
CAMPO_ROL = "rol"
CAMPOS_ACEPTACION = ("quien", CAMPO_ROL, "documento", "fecha")
ROL_AUTOR = "autor"
ROL_ASESOR = "asesor"
ROL_ENTIDAD = "entidad"
ROLES_DE_ACEPTACION = (ROL_AUTOR, ROL_ASESOR, ROL_ENTIDAD)
# Las que valen: cualquiera menos la del propio autor.
ROLES_QUE_ACEPTAN = (ROL_ASESOR, ROL_ENTIDAD)


def validar_aceptaciones(bruto: Any, *, campo: str,
                         id_punto: Optional[str] = None) -> Tuple[dict, ...]:
    """
    La lista `aceptado_por` de `campo`, validada y normalizada. Sin ninguna
    aceptacion el campo no se declara: una lista vacia es un dato mal escrito.
    """
    donde = f"{campo}.{CAMPO_ACEPTADO_POR}"
    if not isinstance(bruto, (list, tuple)) or not bruto:
        raise DatoInvalidoError(
            donde, valor=bruto, id_punto=id_punto,
            motivo="es una lista con una aceptacion por firmante, cada una "
                   "con " + ", ".join(CAMPOS_ACEPTACION)
                   + " (sin ninguna, el campo no se declara)")
    normales = []
    for k, a in enumerate(bruto):
        if not isinstance(a, dict) or set(a) != set(CAMPOS_ACEPTACION):
            raise DatoInvalidoError(
                f"{donde}[{k}]", valor=a, id_punto=id_punto,
                motivo="es un objeto con " + ", ".join(CAMPOS_ACEPTACION)
                       + ": quien acepta el riesgo residual, en que calidad, "
                         "en que documento consta y cuando")
        for c in CAMPOS_ACEPTACION:
            if not isinstance(a[c], str) or not a[c].strip():
                raise DatoInvalidoError(
                    f"{donde}[{k}].{c}", valor=a[c], id_punto=id_punto,
                    motivo="tiene que ser un texto no vacio")
        normal = {c: a[c].strip() for c in CAMPOS_ACEPTACION}
        if normal[CAMPO_ROL] not in ROLES_DE_ACEPTACION:
            raise DatoInvalidoError(
                f"{donde}[{k}].{CAMPO_ROL}", valor=a[CAMPO_ROL],
                id_punto=id_punto,
                motivo="es " + ", ".join(ROLES_DE_ACEPTACION[:-1])
                       + f" o {ROLES_DE_ACEPTACION[-1]}")
        try:
            date.fromisoformat(normal["fecha"])
        except ValueError:
            raise DatoInvalidoError(
                f"{donde}[{k}].fecha", valor=a["fecha"], id_punto=id_punto,
                motivo="es una fecha ISO (AAAA-MM-DD) del documento en que "
                       "consta la aceptacion") from None
        normales.append(normal)
    return tuple(normales)


def hay_aceptacion(aceptaciones: Optional[Iterable[dict]]) -> bool:
    """True si acepta alguien distinto del autor (el asesor o la entidad)."""
    return any(a[CAMPO_ROL] in ROLES_QUE_ACEPTAN for a in aceptaciones or ())


def texto_de_aceptaciones(aceptaciones: Optional[Iterable[dict]]) -> str:
    """Quien acepta, con su rol, su documento y su fecha."""
    return "; ".join(
        f"{a['quien']} ({a[CAMPO_ROL]}; {a['documento']}, {a['fecha']})"
        for a in aceptaciones or ())
