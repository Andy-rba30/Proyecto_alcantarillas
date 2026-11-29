"""
tests/apoyo/procesos.py
=======================
Reparte en PROCESOS las corridas independientes de los dos anexos mas
lentos de la suite (ficha SUITE-01 de `docs/decisiones_diferidas.md`):
los barridos de `tests/apoyo/sensibilidad.py::medir_todos` y las corridas de
«quitar una entrada a la vez» de `tests/apoyo/validacion_integral.py::quitar_una`.

Cada corrida parte del estado vacio de declaraciones, usa su propio
directorio temporal y repone el estado al salir, de modo que correrla en otro
proceso no cambia lo que mide. Lo que vuelve al proceso que llama pasa por
`texto_plano`: el volcado de la corrida lleva `ReferenciaNormativa`, una
subclase de `str` que pickle no sabe reconstruir, y lo que los anexos y los
tests leen de ella es su texto.

Solo la biblioteca estandar (`concurrent.futures`), sin dependencias nuevas.
"""

from __future__ import annotations

import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import fields, is_dataclass, replace
from typing import Any, Callable, Optional, Sequence, Tuple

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


def texto_plano(x: Any) -> Any:
    """
    `x` con toda subclase de `str` cambiada por el `str` de su mismo texto,
    dentro de dict, list, tuple y dataclass (campo a campo). `str.__str__`
    copia el texto tal cual, sin pasar por un `__str__` o `__repr__`
    propio. Lo que no es ninguna de esas cosas vuelve igual: si no se puede
    serializar, el reparto falla en voz alta (`BrokenProcessPool`).
    """
    if isinstance(x, str):
        return x if type(x) is str else str.__str__(x)
    if isinstance(x, dict):
        return {texto_plano(k): texto_plano(v) for k, v in x.items()}
    if isinstance(x, list):
        return [texto_plano(v) for v in x]
    if type(x) is tuple:
        return tuple(texto_plano(v) for v in x)
    if is_dataclass(x) and not isinstance(x, type):
        return replace(x, **{f.name: texto_plano(getattr(x, f.name))
                             for f in fields(x) if f.init})
    return x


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
    with ProcessPoolExecutor(max_workers=n, initializer=inicializador,
                             initargs=argumentos_inicializador) as pool:
        return tuple(pool.map(funcion, argumentos))
