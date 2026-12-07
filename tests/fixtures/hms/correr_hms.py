# -*- coding: utf-8 -*-
"""
tests/fixtures/hms/correr_hms.py
================================
SCRIPT DE HEC-HMS (Jython 2.7), NO DE LA SUITE. Lo corre HMS 4.12:

    set VALIDACION_HMS=D:\\ruta\\al\\repo\\tests\\fixtures\\hms
    cd /d "C:\\Program Files\\HEC\\HEC-HMS\\4.12"
    HEC-HMS.cmd -s %VALIDACION_HMS%\\correr_hms.py

(la ruta del repositorio sin acentos: la biblioteca DSS de HMS no abre rutas
con caracteres fuera de ASCII).

1. Pasa a DSS lo que `construir_proyecto.py` escribio en texto: la lluvia
   (`lluvia.csv` -> `lluvia.dss`) y las tablas cota-volumen
   (`tablas_cota_volumen.csv` -> `validacion_hms.dss`).
2. Abre el proyecto y corre cada corrida de `corridas.txt`.

Los resultados quedan donde HMS los deja: `results/RUN_*.results` (XML) y
los DSS de cada corrida. `leer_resultados.py` lee los XML.
Escrito para Jython 2.7 y legible por Python 3 (la suite lo parsea).
"""
import os

from hec.heclib.dss import HecDss
from hec.heclib.util import HecTime
from hec.io import PairedDataContainer, TimeSeriesContainer
from hms import Hms
from hms.model import Project

# HMS no le da al script ni `__file__` ni `sys.argv`: la carpeta llega por la
# variable de entorno VALIDACION_HMS (la de este archivo; sin acentos).
AQUI = os.environ["VALIDACION_HMS"]
PROYECTO = os.path.join(AQUI, "validacion_hms")
NOMBRE = "validacion_hms"
RUTA_LLUVIA = "//DP_TR35/PRECIP-INC/01JAN2000/1MIN/APP/"


def leer_csv(nombre):
    with open(os.path.join(PROYECTO, nombre)) as f:
        filas = [l.strip().split(",") for l in f if l.strip()]
    return filas[1:]


def serie(ruta, hora, valores, unidades, tipo):
    """Una serie de 1 minuto que empieza a la `hora` del 1/1/2000."""
    inicio = HecTime("01JAN2000", hora)
    tsc = TimeSeriesContainer()
    tsc.fullName = ruta
    tsc.interval = 1
    tsc.times = [inicio.value() + i for i in range(len(valores))]
    tsc.startTime = tsc.times[0]
    tsc.endTime = tsc.times[-1]
    tsc.values = valores
    tsc.numberValues = len(valores)
    tsc.units = unidades
    tsc.type = tipo
    return tsc


def escribir_lluvia():
    valores = [float(f[1]) for f in leer_csv("lluvia.csv")]
    dss = HecDss.open(os.path.join(PROYECTO, "lluvia.dss"))
    dss.put(serie(RUTA_LLUVIA, "0001", valores, "MM", "PER-CUM"))
    dss.done()
    print("lluvia: %d valores, %.4f mm" % (len(valores), sum(valores)))


def escribir_tablas():
    ruta = os.path.join(PROYECTO, "tablas_cota_volumen.csv")
    if not os.path.exists(ruta):
        return
    tablas = {}
    for t, z, v in leer_csv("tablas_cota_volumen.csv"):
        tablas.setdefault(t, []).append((float(z), float(v)))
    dss = HecDss.open(os.path.join(PROYECTO, NOMBRE + ".dss"))
    for t, filas in sorted(tablas.items()):
        pdc = PairedDataContainer()
        pdc.fullName = "//%s/ELEVATION-STORAGE///TABLE/" % t
        pdc.xOrdinates = [z for z, v in filas]
        pdc.yOrdinates = [[v for z, v in filas]]
        pdc.numberCurves = 1
        pdc.numberOrdinates = len(filas)
        pdc.xunits = "M"
        pdc.yunits = "THOU M3"
        pdc.xtype = "UNT"
        pdc.ytype = "UNT"
        dss.put(pdc)
    dss.done()
    print("tablas cota-volumen: %d" % len(tablas))


def correr():
    with open(os.path.join(PROYECTO, "corridas.txt")) as f:
        corridas = [l.strip() for l in f if l.strip()]
    proyecto = Project.open(os.path.join(PROYECTO, NOMBRE + ".hms"))
    for c in corridas:
        print("corriendo %s" % c)
        proyecto.computeRun(c)
    proyecto.close()


escribir_lluvia()
escribir_tablas()
correr()
print("FIN")
Hms.shutdownEngine()
