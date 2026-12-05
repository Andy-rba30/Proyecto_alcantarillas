# -*- coding: utf-8 -*-
"""
tests/fixtures/hms/curvas_cota_volumen.py
=========================================
CURVA COTA-VOLUMEN AGUAS ARRIBA DE CADA OBRA A, para el embalse de HEC-HMS
(docs/validacion_hms.md, seccion del almacenamiento). SCRIPT DE PREPARACION,
NO DE LA SUITE: corre con el Python de QGIS (trae GDAL) y lee, SOLO
LECTURA, el terreno y la huella del terraplen de la tesis:

    "C:\\Program Files\\QGIS 3.40.3\\bin\\python-qgis.bat" curvas_cota_volumen.py

Reutiliza el modelo de `04 DRENAJE INTEGRAL/embalse_al_pie.py` (se carga por
su ruta; no se escribe nada en esa carpeta): franja de +-150 m del eje en
coordenadas (progresiva, desplazamiento), celda de 1 m, MDT del dron
`SUPERFICIE_FINAL.tif` y la huella del terraplen de Civil 3D.

Regla de la curva (declarada; es la que se propone en la ficha):

1. Base: la superficie natural RELLENADA SIN VIA (W0, priority-flood sin
   terraplen). Lo que ya embalsa el terreno sin la via no cuenta: el
   almacenamiento es solo el que CREA el terraplen (lado seguro: menos
   volumen, menos atenuacion).
2. Lado: el de entrada de la obra (`entra_por` de obras_iter16.csv), fuera
   de la huella.
3. Tramo: de la mitad de la distancia a la obra anterior a la mitad de la
   distancia a la siguiente, contando las 29 obras (A y C) de la iteracion
   16. Un embalse comun a dos obras se reparte asi entre ellas.
4. Conexion: a cota z, las celdas del tramo con W0 < z unidas (8 vecinos) a
   la banda del pie del terraplen de la obra (+-2 m de su progresiva).
5. V(z) = suma de (z - W0) en esas celdas, por 1 m2. Cotas cada 0.05 m del
   fondo de entrada a la rasante.

Escribe `curvas_cota_volumen.csv` (id, cota_m, area_m2, volumen_m3) junto a
este archivo.
"""
import csv
import importlib.util
import os

import numpy as np
from scipy import ndimage

AQUI = os.path.dirname(os.path.abspath(__file__))
DRENAJE = ("D:/Modelado via/ESTUDIOS BASE/HIDROLOGÍA/04 DRENAJE INTEGRAL/"
           "embalse_al_pie.py")
PUNTOS = ("D:/Modelado via/DISEÑO ALCANTARILLAS/CORRIDAS_CIERRE_FINAL/iter16/"
          "entradas/puntos_criticos_unificado.csv")
OBRAS = os.path.join(AQUI, "obras_iter16.csv")
SALIDA = os.path.join(AQUI, "curvas_cota_volumen.csv")
PASO_COTA_M = 0.05
BANDA_SEMILLA_M = 2


def cargar_modelo():
    spec = importlib.util.spec_from_file_location("embalse_al_pie", DRENAJE)
    modelo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modelo)
    return modelo


def leer_obras():
    with open(OBRAS, encoding="utf-8") as f:
        return [r for r in csv.DictReader(l for l in f
                                          if not l.startswith("#"))]


def main():
    m = cargar_modelo()
    W0, _ = m.rellenar(np.where(np.isnan(m.Z), np.nan, m.Z))
    pks = sorted(o["pk"] for o in m.obras_csv(PUNTOS))
    filas = []
    for o in leer_obras():
        if not o["entra_por"]:
            continue
        pk = float(o["pk_m"])
        signo = 1 if float(o["pie_entrada_o"]) > 0 else -1
        antes = [p for p in pks if p < pk - 0.5]
        despues = [p for p in pks if p > pk + 0.5]
        desde = (antes[-1] + pk) / 2 if antes else 0.0
        hasta = (despues[0] + pk) / 2 if despues else m.s_v[-1]
        filas_tramo = (m.s_v >= desde) & (m.s_v <= hasta)
        lado = (m.o_v * signo) > 0
        base = (filas_tramo[:, None] & lado[None, :] & ~m.HUELLA
                & ~np.isnan(W0))
        semilla = np.zeros_like(base)
        k0 = int(round(pk / m.DS))
        for k in range(k0 - BANDA_SEMILLA_M, k0 + BANDA_SEMILLA_M + 1):
            js = m.lado_pie(k, "der" if signo > 0 else "izq")
            semilla[k, js] = True
        z0 = float(o["fondo_entrada"])
        z1 = float(o["cota_rasante"])
        n = int(np.ceil((z1 - z0) / PASO_COTA_M))
        for i in range(n + 1):
            z = min(z0 + i * PASO_COTA_M, z1)
            mascara = base & (W0 < z)
            etiquetas, _ = ndimage.label(mascara, structure=np.ones((3, 3)))
            unidas = np.unique(etiquetas[semilla & mascara])
            celdas = np.isin(etiquetas, unidas[unidas > 0])
            v = float(np.sum(z - W0[celdas]))
            filas.append({"id": o["id"], "cota_m": round(z, 3),
                          "area_m2": int(celdas.sum()),
                          "volumen_m3": round(v, 1),
                          "tramo_desde_pk": round(desde, 1),
                          "tramo_hasta_pk": round(hasta, 1),
                          "lado": o["entra_por"]})
        print(o["id"], "tramo", round(desde), "-", round(hasta),
              "V(rasante) =", filas[-1]["volumen_m3"], "m3")
    with open(SALIDA, "w", newline="", encoding="utf-8") as f:
        f.write("# Curva cota-volumen aguas arriba de cada obra A "
                "(curvas_cota_volumen.py): volumen sobre la superficie "
                "natural rellenada sin via (W0), en el tramo de la obra y "
                "unido al pie de su entrada. MDT SUPERFICIE_FINAL.tif.\n")
        w = csv.DictWriter(f, fieldnames=list(filas[0]),
                           lineterminator="\n")
        w.writeheader()
        w.writerows(filas)
    print("escrito", SALIDA)


if __name__ == "__main__":
    main()
