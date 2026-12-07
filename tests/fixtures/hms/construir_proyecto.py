"""
tests/fixtures/hms/construir_proyecto.py
========================================
ARMA EL PROYECTO DE HEC-HMS 4.12 DE LA VALIDACION HIDROLOGICA (docs/
validacion_hms.md). No calcula ningun caudal: escribe los archivos de texto
del proyecto (`validacion_hms/`) y las series que el script de HMS
(`correr_hms.py`) pasa a DSS antes de correrlo. Las cifras de HMS son las que
HMS calcula con estos archivos; se leen de sus `results/RUN_*.results` con
`leer_resultados.py` y quedan en `tests/fixtures/corrida_hms.py`.

    py -3.13 -m tests.fixtures.hms.construir_proyecto obras      # una vez
    py -3.13 -m tests.fixtures.hms.construir_proyecto proyecto

QUE TOMA DE LA APP. Lo que la tarea manda que sea igual en los dos lados,
calculado por la propia app (`MH_hidrologia.caudal_de_diseno`) con las
entradas de la iteracion 16 (`cuencas_iter16.csv`, copia sin editar de
`CORRIDAS_CIERRE_FINAL/iter16/entradas/cuencas_unificado.csv`, y la serie de
Bernal de `tests/fixtures/hidrologia/`):

* la lluvia: P24 de TR 35 con la Log Pearson III x 1.13 (93.816 mm), repartida
  con la MISMA relacion lluvia-duracion con que la app saca la intensidad,
  Dick y Peschke, Pd = P24 (d/1440)^0.25 (num. 3.8.1, ec. 16), en bloques
  alternos de 1 minuto con el bloque mayor a las 12:00 (posicion 50 %, la
  de la «Frequency Storm» de HMS);
* el Tc de la app de cada cuenca (Temez, Kirpich o retardo SCS, por
  `metodo_tc`): el retardo del hidrograma unitario del SCS es 0.6 Tc
  (NEH-630, cap. 15);
* en la corrida «C de la app», el coeficiente de escorrentia C de la Tabla
  N.º 08 que la app usa (perdida = (1 - C) de cada bloque).

QUE ES DE HMS. La perdida por numero de curva del SCS (CN de la columna CN
del CSV, AMC III, Ia = 0.2 S) y la transformacion por el hidrograma unitario
adimensional del SCS (PRF 484); el transito del embalse (`Controlled
Outflow` con la alcantarilla como conducto, cartas del HDS-5).

`obras` lee, SOLO LECTURA, la geometria vigente de las obras A en `D:\\Modelado
via` (`iter16/tabla_final.md`, `iter16/entradas/puntos_criticos_unificado.csv`
y `datos_externos_proyecto.json`, y el lado de entrada de
`04 DRENAJE INTEGRAL/resultados/entradas_salidas_obras.csv`) y la escribe en
`obras_iter16.csv`. `proyecto` no lee nada fuera del repositorio.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from typing import Dict, List

AQUI = Path(__file__).resolve().parent
PROYECTO = AQUI / "validacion_hms"
CUENCAS = AQUI / "cuencas_iter16.csv"
OBRAS = AQUI / "obras_iter16.csv"
CURVAS = AQUI / "curvas_cota_volumen.csv"
ESTACION = AQUI.parent / "hidrologia" / "estacion_bernal_1964_2015.csv"
NOMBRE = "validacion_hms"

# --- Lo que la sesion de la iteracion 16 declara y la hidrologia usa -------
TR_ANIOS = 35
DECLARADOS = {"homogeneidad_serie_fen": "serie_completa",
              "distribucion_precipitacion_maxima": "log_pearson_3",
              "factor_intervalo_fijo_p24": 1.13}

# --- Discretizacion de la corrida de HMS (adopciones de esta validacion) ---
DT_MIN = 1                   # intervalo de calculo y de la lluvia: el minimo de HMS
DURACION_TORMENTA_MIN = 1440  # la lluvia de 24 h de la app
POSICION_PICO = 0.5          # bloque mayor a la mitad de la tormenta
HORAS_SIMULADAS = 48         # 24 h de lluvia y 24 h de recesion
RETARDO_SOBRE_TC = 0.6       # NEH-630 cap. 15: lag = 0.6 Tc
# La corrida «C de la app»: la parte permeable (1 - C) lo pierde todo con una
# perdida inicial mayor que toda la lluvia; la impermeable (C) escurre entera.
PERDIDA_INICIAL_TOTAL_MM = 1000.0

GAGE = "DP_TR35"
DSS_LLUVIA = "lluvia.dss"
RUTA_LLUVIA = f"//{GAGE}/PRECIP-INC//1MIN/APP/"

# Cartas del HDS-5 (Tabla A.1) y ke (Tabla C.2) de las embocaduras de la
# iteracion 16: tubo de concreto con anillo biselado a 45 grados y marco con
# aleros a 45 grados (dentro de 30-75).
EMBOCADURA = {"circular": {"carta": 3, "escala": 1, "ke": 0.2},
              "cajon": {"carta": 8, "escala": 1, "ke": 0.4}}
# Una obra entra al transito del embalse si el terraplen le crea al menos
# este volumen hasta la rasante: por debajo no hay embalse que transitar
# (1+680 tiene 2.5 m3; 4+396, cero).
VOLUMEN_MINIMO_M3 = 10.0
DEBAJO_DEL_FONDO_M = 0.05
VOLUMEN_ESCALON_M3 = 0.1


# ===========================================================================
# La app
# ===========================================================================

def _filas_csv(ruta: Path) -> List[Dict[str, str]]:
    with open(ruta, encoding="utf-8-sig") as f:
        return list(csv.DictReader(l for l in f if not l.startswith("#")))


def cuencas_de_la_app() -> Dict[str, Dict[str, float]]:
    """
    Por cuenca, lo que la app calcula con las entradas de la iteracion 16:
    Q, Tc, I, C, K, P24 y el metodo de Tc, mas el CN y el area del CSV.
    """
    from src.modulos import MH_hidrologia as MH
    from tests.apoyo.criterios import declarados
    cuencas = MH.cargar_cuencas(CUENCAS)
    serie = MH.cargar_estacion(ESTACION)["Bernal"]
    cn = {f["id"]: float(f["CN"]) for f in _filas_csv(CUENCAS)}
    salida = {}
    with declarados(DECLARADOS):
        for id_, cuenca in cuencas.items():
            r = MH.caudal_de_diseno(cuenca, serie, TR_ANIOS)
            salida[id_] = {
                "area_km2": cuenca.area_km2, "CN": cn[id_],
                "metodo_tc": cuenca.metodo_tc, "Q_m3s": r.Q_m3s,
                "tc_min": r.tc_min, "duracion_min": r.duracion_min,
                "I_mm_h": r.I_mm_h, "C": r.C,
                "K": r.K_uniformidad, "P24_mm": r.P24_TR_mm}
    return salida


# ===========================================================================
# La lluvia
# ===========================================================================

def lluvia_dick_peschke_mm(P24_mm: float, d_min: float) -> float:
    """Dick y Peschke (num. 3.8.1, ec. 16): Pd = P24 (d/1440)^0.25."""
    return P24_mm * (d_min / DURACION_TORMENTA_MIN) ** 0.25


def yetograma_bloques_alternos(P24_mm: float) -> List[float]:
    """
    Bloques alternos de DT_MIN: los incrementos de la curva lluvia-duracion
    de Dick y Peschke, ordenados de mayor a menor, el mayor en la posicion
    POSICION_PICO y los siguientes uno despues y uno antes, alternando.
    """
    n = DURACION_TORMENTA_MIN // DT_MIN
    acum = [lluvia_dick_peschke_mm(P24_mm, k * DT_MIN) for k in range(n + 1)]
    incrementos = sorted((acum[k + 1] - acum[k] for k in range(n)),
                         reverse=True)
    centro = int(POSICION_PICO * n)
    orden, i = [centro], 1
    while len(orden) < n:
        if centro + i < n:
            orden.append(centro + i)
        if centro - i >= 0 and len(orden) < n:
            orden.append(centro - i)
        i += 1
    bloques = [0.0] * n
    for valor, posicion in zip(incrementos, orden):
        bloques[posicion] = valor
    return bloques


# ===========================================================================
# Las obras (solo con `obras`)
# ===========================================================================

MODELADO = Path("D:/Modelado via")
ITER16 = MODELADO / "DISEÑO ALCANTARILLAS" / "CORRIDAS_CIERRE_FINAL" / "iter16"
ENTRADAS_SALIDAS = (MODELADO / "ESTUDIOS BASE" / "HIDROLOGÍA" /
                    "04 DRENAJE INTEGRAL" / "resultados" /
                    "entradas_salidas_obras.csv")


def _num(texto: str) -> float:
    return float(texto.strip().replace(",", "."))


def _seccion(texto: str) -> Dict[str, object]:
    """«Ø 0,90», «marco 2,00 × 0,90», «cajón 1,50 × 0,60 (losa 0,20)»."""
    t = texto.split("(")[0].strip()
    if "caja de entrada" in texto:
        return {"forma": "otra", "ancho_m": "", "alto_m": ""}
    if "Ø" in t:
        d = _num(t.split("Ø")[1].split()[0])
        return {"forma": "circular", "ancho_m": d, "alto_m": d}
    a, h = t.split("×")
    return {"forma": "cajon", "ancho_m": _num(a.split()[-1]),
            "alto_m": _num(h.split()[0])}


def escribir_obras() -> None:
    """La geometria vigente de las 21 obras A, de la iteracion 16."""
    tabla = {}
    for linea in (ITER16 / "tabla_final.md").read_text(
            encoding="utf-8").splitlines():
        celdas = [c.strip() for c in linea.strip().strip("|").split("|")]
        if len(celdas) > 10 and celdas[1] == "A":
            tabla[celdas[0]] = celdas
    puntos = {f["id"]: f for f in _filas_csv(
        ITER16 / "entradas" / "puntos_criticos_unificado.csv")}
    externos = json.loads((ITER16 / "entradas" / "datos_externos_proyecto.json"
                           ).read_text(encoding="utf-8"))["puntos"]
    lados = {f["id"]: f for f in _filas_csv(ENTRADAS_SALIDAS)}
    filas = []
    for id_, c in tabla.items():
        a, b = puntos[id_]["progresiva_km"].split("+")
        sec = _seccion(c[3])
        lado = lados.get(id_)
        filas.append({
            "id": id_, "pk_m": int(a) * 1000 + float(b),
            "Q_app_m3s": _num(c[2]), "seccion": c[3], **sec,
            "material": c[4], "n_max": 0.013 if sec["forma"] == "circular"
            else 0.015,
            "L_m": _num(c[5]), "fondo_entrada": _num(c[7]),
            "fondo_salida": _num(c[8]),
            "HW_app_m": "" if c[9] in ("—", "") else _num(c[9]),
            "cota_TW": _num(puntos[id_]["cota_TW"]),
            "cota_rasante": _num(puntos[id_]["cota_rasante"]),
            "cota_afectacion": externos[id_][
                "cota_afectacion_aguas_arriba_msnm"],
            "entra_por": lado["entra_por"] if lado else "",
            "pie_entrada_o": _num(lado["pie_entrada_o"]) if lado else "",
            "como_queda": c[-1]})
    with open(OBRAS, "w", newline="\n", encoding="utf-8") as f:
        f.write("# Obras A de la iteracion 16 (diseño vigente), escritas por "
                "construir_proyecto.py obras desde tabla_final.md, "
                "puntos_criticos_unificado.csv, datos_externos_proyecto.json "
                "(iter16/entradas) y entradas_salidas_obras.csv (lado de "
                "entrada). n_max: el de la regla de doble n.\n")
        w = csv.DictWriter(f, fieldnames=list(filas[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(filas)
    print(f"escrito {OBRAS} ({len(filas)} obras)")


# ===========================================================================
# El proyecto de HMS
# ===========================================================================

FECHA = "5 December 2026"
HORA = "12:00:00"


def _bloque(cabecera: str, lineas: List[str]) -> str:
    cuerpo = "".join(f"     {l}\n" if l else "\n" for l in lineas)
    return f"{cabecera}\n{cuerpo}End:\n\n"


def _subcuenca(id_: str, c: Dict[str, float], perdida: str, i: int,
               abajo: str = "") -> str:
    lineas = [f"Last Modified Date: {FECHA}", f"Last Modified Time: {HORA}",
              f"Canvas X: {1000.0 * i:.1f}", "Canvas Y: 1000.0",
              f"Area: {c['area_km2']:.6f}"]
    if abajo:
        lineas.append(f"Downstream: {abajo}")
    lineas += ["", "Canopy: None", "Allow Simultaneous Precip Et: No",
               "Plant Uptake Method: None", "", "Surface: None", ""]
    if perdida == "CN":
        lineas += ["LossRate: SCS", "Percent Impervious Area: 0.0",
                   f"Curve Number: {c['CN']:.1f}"]
    else:
        lineas += ["LossRate: Initial+Constant",
                   f"Percent Impervious Area: {100.0 * c['C']:.4f}",
                   f"Initial Loss: {PERDIDA_INICIAL_TOTAL_MM:.1f}",
                   "Constant Loss Rate: 0.0"]
    lineas += ["", "Transform: SCS",
               f"Lag: {RETARDO_SOBRE_TC * c['tc_min']:.4f}",
               "Unitgraph Type: STANDARD", "", "Baseflow: None"]
    return _bloque(f"Subbasin: {id_}", lineas)


def _embalse(o: Dict[str, str], i: int) -> str:
    forma = o["forma"]
    emb = EMBOCADURA[forma]
    lineas = [f"Last Modified Date: {FECHA}", f"Last Modified Time: {HORA}",
              f"Canvas X: {1000.0 * i:.1f}", "Canvas Y: 500.0", "",
              "Route: Controlled Outflow",
              "Routing Curve: Elevation-Storage",
              f"Initial Elevation: {float(o['fondo_entrada']):.3f}",
              f"Elevation-Storage Table: Cota-volumen {o['id']}",
              "Adaptive Control: Off",
              # Descarga libre aguas abajo. El TW de la app es el del caudal
              # de diseño; puesto constante desde el minuto cero queda sobre
              # la lamina del embalse y la obra no desagua. Sin TW la
              # alcantarilla desagua mas y el embalse atenua MENOS: lado
              # seguro para medir la atenuacion.
              "Main Tailwater Condition: None",
              "Auxiliary Tailwater Condition: None", "",
              "Conduit: Culvert", "Conduit Outlet: Main",
              f"Culvert Shape: {'Circular' if forma == 'circular' else 'Box'}",
              f"Chart Number: {emb['carta']}",
              f"Scale Number: {emb['escala']}",
              "Solution Control: Automatic"]
    if forma == "circular":
        lineas.append(f"Diameter: {float(o['ancho_m']):.3f}")
    else:
        lineas += [f"Rise: {float(o['alto_m']):.3f}",
                   f"Span: {float(o['ancho_m']):.3f}"]
    lineas += ["Number Barrels: 1", f"Culvert Length: {float(o['L_m']):.3f}",
               f"Entrance Loss Coefficient: {emb['ke']}",
               "Exit Loss Coefficient: 1.0",
               f"Top Manning's n: {float(o['n_max']):.3f}",
               f"Inlet Invert Elevation: {float(o['fondo_entrada']):.3f}",
               f"Outlet Invert Elevation: {float(o['fondo_salida']):.3f}",
               "End Conduit:", "", "Evaporation Method: Zero Evaporation",
               "End Evaporation:"]
    return _bloque(f"Reservoir: Embalse {o['id']}", lineas)


def _cuenca_basin(nombre: str, cuerpo: str) -> str:
    cab = _bloque(f"Basin: {nombre}", [
        f"Last Modified Date: {FECHA}", f"Last Modified Time: {HORA}",
        "Version: 4.12", "Filepath Separator: \\", "Unit System: Metric",
        "Missing Flow To Zero: No", "Enable Flow Ratio: No",
        "Compute Local Flow At Junctions: No",
        "Unregulated Output Required: No", "", "Enable Sediment Routing: No"])
    return cab + cuerpo


def leer_curvas() -> Dict[str, List[tuple]]:
    """Cota (m) y volumen (m3) por obra, de `curvas_cota_volumen.py`."""
    curvas: Dict[str, List[tuple]] = {}
    if not CURVAS.exists():
        return curvas
    for f in _filas_csv(CURVAS):
        curvas.setdefault(f["id"], []).append(
            (float(f["cota_m"]), float(f["volumen_m3"])))
    return curvas


def tabla_hms(curva: List[tuple]) -> List[tuple]:
    """
    La curva tal como HMS la acepta: una fila DEBAJO_DEL_FONDO_M bajo el
    fondo de entrada con volumen cero (HMS exige que el fondo del embalse no
    quede sobre la boca del conducto) y volumen ESTRICTAMENTE creciente: los
    tramos planos de la curva (cero hasta que el agua toca el terreno) suben
    VOLUMEN_ESCALON_M3 por fila. Lo que eso agrega es menos de 0.1 m3 por
    cada 5 cm de cota: nada frente a los cientos de m3 de los embalses.
    """
    z0 = curva[0][0]
    filas = [(z0 - DEBAJO_DEL_FONDO_M, 0.0)]
    for z, v in curva:
        filas.append((z, max(v, filas[-1][1] + VOLUMEN_ESCALON_M3)))
    return filas


def obras_con_embalse() -> List[Dict[str, str]]:
    """
    Las obras A donde el terraplen crea almacenamiento (volumen a la cota de
    la rasante de al menos VOLUMEN_MINIMO_M3) y cuyo conducto HMS representa
    (tubo o marco; no la caja de entrada de 4+205).
    """
    curvas = leer_curvas()
    if not OBRAS.exists():
        return []
    return [o for o in _filas_csv(OBRAS)
            if o["id"] in curvas and o["forma"] in EMBOCADURA
            and curvas[o["id"]][-1][1] >= VOLUMEN_MINIMO_M3]


def escribir_proyecto() -> None:
    app = cuencas_de_la_app()
    ids = list(app)
    PROYECTO.mkdir(exist_ok=True)
    P24 = app[ids[0]]["P24_mm"]
    bloques = yetograma_bloques_alternos(P24)
    with open(PROYECTO / "lluvia.csv", "w", newline="\n",
              encoding="utf-8") as f:
        f.write("minuto_fin,lluvia_mm\n")
        # La lluvia de 24 h y ceros hasta el final de la corrida: sin ellos
        # HMS avisa de 1440 valores faltantes (los pone en cero igual).
        bloques_48h = bloques + [0.0] * (
            (HORAS_SIMULADAS * 60 - DURACION_TORMENTA_MIN) // DT_MIN)
        for k, v in enumerate(bloques_48h, start=1):
            f.write(f"{k * DT_MIN},{v:.6f}\n")

    basins = {
        "Cuencas_CN": "".join(_subcuenca(k, app[k], "CN", i)
                              for i, k in enumerate(ids)),
        "Cuencas_C": "".join(_subcuenca(k, app[k], "C", i)
                             for i, k in enumerate(ids))}
    embalses = obras_con_embalse()
    curvas = leer_curvas()
    if embalses:
        for perdida in ("CN", "C"):
            basins[f"Embalses_{perdida}"] = "".join(
                _subcuenca(o["id"], app[o["id"]], perdida, i,
                           abajo=f"Embalse {o['id']}") + _embalse(o, i)
                for i, o in enumerate(embalses))
    for nombre, cuerpo in basins.items():
        (PROYECTO / f"{nombre}.basin").write_text(
            _cuenca_basin(nombre, cuerpo), encoding="utf-8", newline="\r\n")

    met = _bloque("Meteorology: Lluvia_TR35", [
        f"Last Modified Date: {FECHA}", f"Last Modified Time: {HORA}",
        "Version: 4.12", "Unit System: Metric",
        "Set Missing Data to Default: Yes",
        "Precipitation Method: Specified Average",
        "Air Temperature Method: None", "Atmospheric Pressure Method: None",
        "Dew Point Method: None", "Wind Speed Method: None",
        "Shortwave Radiation Method: None", "Longwave Radiation Method: None",
        "Snowmelt Method: None",
        "Evapotranspiration Method: No Evapotranspiration",
        *[f"Use Basin Model: {b}" for b in basins]])
    met += _bloque("Precip Method Parameters: Specified Average", [
        f"Last Modified Date: {FECHA}", f"Last Modified Time: {HORA}",
        "Allow Depth Override: No"])
    for k in ids:
        met += _bloque(f"Subbasin: {k}", [
            f"Last Modified Date: {FECHA}", f"Last Modified Time: {HORA}",
            f"Gage: {GAGE}"])
    (PROYECTO / "Lluvia_TR35.met").write_text(met, encoding="utf-8",
                                              newline="\r\n")

    gage = _bloque(f"Gage Manager: {NOMBRE}", ["Version: 4.12",
                                               "Filepath Separator: \\"])
    gage += (f"Gage: {GAGE}\n"
             f"     Last Modified Date: {FECHA}\n"
             f"     Last Modified Time: {HORA}\n"
             "     Reference Height Units: Meters\n"
             "     Reference Height: 10.0\n"
             "     Gage Type: Precipitation\n"
             "     Precipitation Type: Incremental\n"
             "     Units: MM\n"
             "     Data Type: PER-CUM\n"
             "     Data Source Type: External DSS\n"
             "     Variant: Variant-1\n"
             f"       Last Variant Modified Date: {FECHA}\n"
             f"       Last Variant Modified Time: {HORA}\n"
             "       Default Variant: Yes\n"
             f"       DSS File Name: {DSS_LLUVIA}\n"
             f"       DSS Pathname: {RUTA_LLUVIA}\n"
             "       Start Time: 1 January 2000, 00:01\n"
             "       End Time: 3 January 2000, 00:00\n"
             "     End Variant: Variant-1\n"
             "End:\n\n")
    (PROYECTO / f"{NOMBRE}.gage").write_text(gage, encoding="utf-8",
                                             newline="\r\n")

    control = _bloque("Control: Control_48h", [
        f"Last Modified Date: {FECHA}", f"Last Modified Time: {HORA}",
        "Version: 4.12", "Start Date: 1 January 2000", "Start Time: 00:00",
        "End Date: 3 January 2000", "End Time: 00:00",
        f"Time Interval: {DT_MIN}"])
    (PROYECTO / "Control_48h.control").write_text(control, encoding="utf-8",
                                                 newline="\r\n")

    runs = {f"Run_{b}": b for b in basins}
    run = ""
    for r, b in runs.items():
        run += _bloque(f"Run: {r}", [
            "Default Description: Yes", f"Log File: {r}.log",
            f"DSS File: {r}.dss", "Is Save Spatial Results: No",
            f"Last Modified Date: {FECHA}", f"Last Modified Time: {HORA}",
            f"Basin: {b}", "Precip: Lluvia_TR35", "Control: Control_48h",
            "Save State Type: None", "Time-Series Output: Save All"])
    (PROYECTO / f"{NOMBRE}.run").write_text(run, encoding="utf-8",
                                            newline="\r\n")

    pdata = _bloque(f"Paired Data Manager: {NOMBRE}",
                    ["Version: 4.12", "Filepath Separator: \\"])
    with open(PROYECTO / "tablas_cota_volumen.csv", "w", newline="\n",
              encoding="utf-8") as f:
        f.write("tabla,cota_m,volumen_1000m3\n")
        for o in embalses:
            t = f"Cota-volumen {o['id']}"
            pdata += _bloque(f"Table: {t}", [
                "Table Type: Elevation-Storage",
                f"Last Modified Date: {FECHA}", f"Last Modified Time: {HORA}",
                "X-Units: M", "Y-Units: THOU M3",
                "Use External DSS File: NO", f"DSS File: {NOMBRE}.dss",
                f"Pathname: //{t}/ELEVATION-STORAGE///TABLE/",
                "Interpolation: Linear Interpolation"])
            for z, v in tabla_hms(curvas[o["id"]]):
                f.write(f"{t},{z:.3f},{v / 1000.0:.6f}\n")
    (PROYECTO / f"{NOMBRE}.pdata").write_text(pdata, encoding="utf-8",
                                              newline="\r\n")

    hms = _bloque(f"Project: {NOMBRE}", [
        "Description: Validacion de la hidrologia de la app de alcantarillas "
        "(iteracion 16, 21 cuencas A) contra HEC-HMS",
        "Version: 4.12", "Filepath Separator: \\",
        f"DSS File Name: {NOMBRE}.dss", "Time Zone ID: UTC"])
    hms += _bloque("Precipitation: Lluvia_TR35", [
        "Filename: Lluvia_TR35.met",
        "Description: Dick y Peschke, P24 TR 35 de la app, bloques alternos "
        "de 1 min"])
    for b in basins:
        hms += _bloque(f"Basin: {b}", [f"Filename: {b}.basin"])
    hms += _bloque("Control: Control_48h", ["FileName: Control_48h.control"])
    (PROYECTO / f"{NOMBRE}.hms").write_text(hms, encoding="utf-8",
                                            newline="\r\n")
    (PROYECTO / "corridas.txt").write_text(
        "\n".join(runs) + "\n", encoding="utf-8", newline="\n")
    print(f"escrito {PROYECTO} ({len(ids)} cuencas, {len(embalses)} "
          f"embalses, P24 = {P24:.3f} mm, suma de la lluvia = "
          f"{sum(bloques):.3f} mm)")


def main(argv: List[str]) -> int:
    if argv[:1] == ["obras"]:
        escribir_obras()
    elif argv[:1] == ["proyecto"]:
        escribir_proyecto()
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
