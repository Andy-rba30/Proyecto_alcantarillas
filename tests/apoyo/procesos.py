"""
tests/apoyo/procesos.py
=======================
Reparte en PROCESOS las corridas independientes de los dos anexos mas
lentos de la suite (ficha SUITE-01 de `docs/decisiones_diferidas.md`):
los barridos de `tests/apoyo/sensibilidad.py::medir_todos` y, en
`tests/apoyo/validacion_integral.py`, las corridas de «quitar una entrada a
la vez», las variantes y el caudal extremo de A-01.

Cada corrida parte del estado vacio de declaraciones, usa su propio
directorio temporal y repone el estado al salir, de modo que correrla en otro
proceso no cambia lo que mide. Lo que vuelve al proceso que llama viaja por
pickle con sus TIPOS EXACTOS: dos tipos del informe no se dejan serializar
solos y el trabajador les registra un reductor (`_registrar_reductores`):
`ReferenciaNormativa` (subclase de `str` cuyo `__new__` solo acepta sus dos
mitades por nombre) y `mappingproxy` (los diccionarios de solo lectura).
El registro vive solo en los procesos trabajadores: el proceso de pytest no
cambia como copia ni serializa nada.

Solo la biblioteca estandar (`concurrent.futures`, `copyreg`), sin
dependencias nuevas.
"""

from __future__ import annotations

import copyreg
import os
import types
from concurrent.futures import ProcessPoolExecutor
from typing import Any, Callable, Dict, Optional, Sequence, Tuple

from src.modelos.base import ReferenciaNormativa

# CUANTOS PROCESOS USA CADA REPARTO. En la suite completa (`-n auto --dist
# loadfile`) los dos anexos corren A LA VEZ, cada uno en su worker de xdist,
# y cada uno abre su reparto: con la mitad de los nucleos por reparto los
# dos juntos llenan la maquina sin pasarse (cada proceso carga la app
# entera y sus informes). La variable de entorno lo fija a mano: 1 corre en
# serie, en el mismo proceso, como antes de SUITE-01.
VARIABLE_TRABAJADORES = "ALCANTARILLAS_TRABAJADORES_ANEXOS"
DIVISOR_NUCLEOS_POR_REPARTO = 2
TRABAJADORES_POR_DEFECTO = max(1, (os.cpu_count() or 1)
                               // DIVISOR_NUCLEOS_POR_REPARTO)


def trabajadores(tareas: int) -> int:
    """
    Los procesos de un reparto de `tareas` corridas: la variable de entorno
    `VARIABLE_TRABAJADORES` o `TRABAJADORES_POR_DEFECTO`, nunca mas que las
    tareas ni menos de uno.
    """
    texto = os.environ.get(VARIABLE_TRABAJADORES, "").strip()
    pedidos = int(texto) if texto else TRABAJADORES_POR_DEFECTO
    return max(1, min(pedidos, tareas))


def _rehacer_referencia(seccion_hoja_ruta: str,
                        numeral_norma: str) -> ReferenciaNormativa:
    return ReferenciaNormativa(seccion_hoja_ruta=seccion_hoja_ruta,
                               numeral_norma=numeral_norma)


def _reducir_referencia(r: ReferenciaNormativa) -> Tuple[Any, Tuple[str, str]]:
    return _rehacer_referencia, (r.seccion_hoja_ruta, r.numeral_norma)


def _rehacer_proxy(d: Dict[Any, Any]) -> types.MappingProxyType:
    return types.MappingProxyType(d)


def _reducir_proxy(m: types.MappingProxyType) -> Tuple[Any, Tuple[Dict[Any, Any]]]:
    return _rehacer_proxy, (dict(m),)


def _registrar_reductores() -> None:
    """Enseña a pickle los dos tipos del informe que no sabe serializar."""
    copyreg.pickle(ReferenciaNormativa, _reducir_referencia)
    copyreg.pickle(types.MappingProxyType, _reducir_proxy)


def _inicializar_trabajador(inicializador: Optional[Callable[..., None]],
                            argumentos: Tuple[Any, ...]) -> None:
    _registrar_reductores()
    if inicializador is not None:
        inicializador(*argumentos)


def repartir(funcion: Callable[[Any], Any], argumentos: Sequence[Any], *,
             inicializador: Optional[Callable[..., None]] = None,
             argumentos_inicializador: Tuple[Any, ...] = ()) -> Tuple[Any, ...]:
    """
    `funcion(a)` para cada `a` de `argumentos`, EN SU ORDEN. Con un solo
    trabajador corre en serie en este proceso (con el inicializador antes);
    con mas, en un `ProcessPoolExecutor`. `funcion` e `inicializador` tienen
    que ser de nivel de modulo (Windows arranca los procesos con «spawn»).
    """
    argumentos = tuple(argumentos)
    n = trabajadores(len(argumentos))
    if n == 1:
        if inicializador is not None:
            inicializador(*argumentos_inicializador)
        return tuple(funcion(a) for a in argumentos)
    with ProcessPoolExecutor(
            max_workers=n, initializer=_inicializar_trabajador,
            initargs=(inicializador, argumentos_inicializador)) as pool:
        return tuple(pool.map(funcion, argumentos))
