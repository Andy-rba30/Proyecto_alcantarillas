"""
tests/fixtures/hms/leer_resultados.py
=====================================
Lee los resultados que HEC-HMS dejo en `validacion_hms/results/RUN_*.results`
(XML) y escribe las LECTURAS en `tests/fixtures/corrida_hms.py`. No calcula
nada: copia, con las cifras que HMS imprime, el pico, su hora, la lluvia y
el exceso de cada subcuenca, y en los embalses la entrada, la salida, la
cota y el volumen maximos.

    py -3.13 -m tests.fixtures.hms.leer_resultados --escribir

`tests/test_validacion_hms.py` vuelve a leer los XML y exige que el fixture
diga lo mismo: la lectura no se edita a mano.
"""

from __future__ import annotations

import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict

AQUI = Path(__file__).resolve().parent
RESULTADOS = AQUI / "validacion_hms" / "results"
FIXTURE = AQUI.parent / "corrida_hms.py"

# Corrida de HMS -> nombre del diccionario del fixture.
CORRIDAS = {"Run_Cuencas_CN": "CUENCAS_CN", "Run_Cuencas_C": "CUENCAS_C",
            "Run_Embalses_CN": "EMBALSES_CN", "Run_Embalses_C": "EMBALSES_C"}


def _medidas(elemento: ET.Element) -> Dict[str, str]:
    return {m.get("type"): m.get("value")
            for m in elemento.iter("StatisticMeasure")}


def _hora(texto: str) -> str:
    """«01Jan2000, 12:06» -> «01 12:06» (dia del mes y hora)."""
    fecha, hora = [t.strip() for t in texto.split(",")]
    return f"{fecha[:2]} {hora}"


def leer(corrida: str) -> Dict[str, Dict[str, object]]:
    """Las cifras de una corrida, por elemento, tal como HMS las imprime."""
    raiz = ET.parse(RESULTADOS / f"RUN_{corrida}.results").getroot()
    salida: Dict[str, Dict[str, object]] = {}
    for el in raiz.findall("BasinElement"):
        m = _medidas(el)
        if el.get("type") == "Subbasin":
            salida[el.get("name")] = {
                "Q_pico_m3s": float(m["Outflow Maximum"]),
                "hora_pico": _hora(m["Outflow Maximum Time"]),
                "lluvia_mm": float(m["Precipitation Total"]),
                "exceso_mm": float(m["Excess Total"])}
        elif el.get("type") == "Reservoir":
            salida[el.get("name")] = {
                "Q_entrada_m3s": float(m["Inflow Maximum"]),
                "hora_entrada": _hora(m["Inflow Maximum Time"]),
                "Q_salida_m3s": float(m["Outflow Maximum"]),
                "hora_salida": _hora(m["Outflow Maximum Time"]),
                "cota_max_m": float(m["Pool Elevation Maximum"]),
                "volumen_max_m3": float(m["Storage Maximum"])}
    return salida


def lecturas() -> Dict[str, Dict[str, Dict[str, object]]]:
    return {nombre: leer(corrida) for corrida, nombre in CORRIDAS.items()
            if (RESULTADOS / f"RUN_{corrida}.results").exists()}


CABECERA = '''"""
tests/fixtures/corrida_hms.py
=============================
LA CORRIDA DE HEC-HMS, TAL COMO HMS LA IMPRIMIO. Es a `docs/validacion_hms.md`
lo que `corrida_hy8.py` es a `docs/validacion_hy8.md`: la mitad externa de la
comparacion. NO SE EDITA A MANO: lo escribe
`py -3.13 -m tests.fixtures.hms.leer_resultados --escribir` desde los XML que
HMS dejo en `tests/fixtures/hms/validacion_hms/results/`, y
`tests/test_validacion_hms.py` comprueba que dice lo mismo que esos XML.

QUE ES Y QUE NO ES. Son LECTURAS de la tabla de resultados de HMS («Outflow
Maximum» y su hora, «Precipitation Total», «Excess Total»; en los embalses,
«Inflow/Outflow Maximum», «Pool Elevation Maximum» y «Storage Maximum»).
Las entradas son las de la iteracion 16 del proyecto (DATOS DEL PROYECTO,
no de prueba): `tests/fixtures/hms/cuencas_iter16.csv`, la serie de Bernal y
la geometria de `tests/fixtures/hms/obras_iter16.csv`. No son un calculo de
este repositorio: el generador (`tests/apoyo/validacion_hms.py`) las compara
con las cifras de la app del commit que lo regenera.

COMO SE CORRIO (el proyecto esta en `tests/fixtures/hms/validacion_hms/`):
  - HEC-HMS 4.12 (C:\\\\Program Files\\\\HEC\\\\HEC-HMS\\\\4.12), en modo script
    (`HEC-HMS.cmd -s tests/fixtures/hms/correr_hms.py`).
  - Lluvia: Dick y Peschke con la P24 de la app (93.816 mm, TR 35), bloques
    alternos de 1 min, pico a las 12:00 del dia 1; intervalo de calculo 1
    min; 48 h simuladas.
  - CUENCAS_CN: perdida por numero de curva del SCS (CN del CSV, AMC III,
    Ia = 0.2 S) e hidrograma unitario del SCS con retardo 0.6 Tc de la app.
  - CUENCAS_C: la misma transformacion; perdida = (1 - C) de cada bloque,
    con el C de la Tabla N.º 08 que usa la app.
  - EMBALSES_*: cada subcuenca entra a un embalse con su curva cota-volumen
    (`tests/fixtures/hms/curvas_cota_volumen.csv`) y la alcantarilla vigente
    como conducto (cartas del HDS-5).

Horas: «DD HH:MM» del 1 de enero de 2000, el dia de la tormenta; el bloque
mayor de lluvia es el de 12:00 a 12:01 del dia 01.
"""

VERSION_HMS = "4.12"
FECHA_CORRIDA = "2026-12-05"
'''


def texto_del_fixture() -> str:
    partes = [CABECERA]
    for nombre, filas in lecturas().items():
        partes.append(f"\n{nombre} = {{\n")
        for id_, cifras in filas.items():
            partes.append(f"    {id_!r}: {cifras!r},\n")
        partes.append("}\n")
    return "".join(partes)


def main(argv) -> int:
    texto = texto_del_fixture()
    if "--escribir" in argv:
        FIXTURE.write_text(texto, encoding="utf-8", newline="\n")
        print(f"escrito {FIXTURE}")
    else:
        sys.stdout.write(texto)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
