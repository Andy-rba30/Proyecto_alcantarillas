"""
tests/apoyo/validacion_hms.py
=============================
LA HIDROLOGIA DE LA APP CONTRA HEC-HMS 4.12, generada en
`docs/validacion_hms.md`. Sigue la logica de la validacion con HY-8
(`tests/apoyo/validacion_externa.py::generar_hy8`): las cifras de HMS son
LECTURAS de una corrida externa con su archivo de entrada
(`tests/fixtures/corrida_hms.py`, del proyecto `tests/fixtures/hms/
validacion_hms/`); las de la app las calcula este modulo con el codigo del
commit que lo regenera (`MH_hidrologia.caudal_de_diseno` sobre las entradas
de la iteracion 16); la diferencia y el juicio, la regla de `juicio_hms`.

Regenerar::

    py -3.13 -m tests.apoyo.validacion_hms --escribir

`tests/test_validacion_hms.py` lo regenera a memoria y lo compara.

QUE SE COMPARA. Dos corridas de HMS con la misma lluvia (P24 de la app y su
relacion lluvia-duracion de Dick y Peschke) y el mismo Tc de la app:

* CUENCAS_CN, la que la tarea pide: perdida por numero de curva del SCS e
  hidrograma unitario del SCS. Es la comparacion de METODO completo.
* CUENCAS_C: la misma transformacion con la perdida (1 - C) de la app. Aisla
  la transformacion (el racional frente al hidrograma unitario); el cociente
  entre las dos corridas de HMS aisla la perdida (C de la Tabla N.º 08 frente
  al CN AMC III). Con las dos, cada discrepancia se parte en sus dos causas.

Y el almacenamiento aguas arriba del terraplen (EMBALSES_*): cuanto baja el
pico que pasa por la obra.

Lo que este modulo NO hace: no cambia la app ni el diseño vigente, y no
mueve la tolerancia para que una cuenca entre.
"""

from __future__ import annotations

import csv
import sys
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from tests.apoyo.validacion_externa import dentro_de
from tests.fixtures import corrida_hms as H
from tests.fixtures.hms import construir_proyecto as CP

RAIZ = Path(__file__).resolve().parents[2]
DOCUMENTO = RAIZ / "docs" / "validacion_hms.md"

# --- La tolerancia: criterio de esta validacion, NO normativo --------------
# Hasta el 10 %: coincide. Es el tamaño del coeficiente de uniformidad K de
# Temez que la propia app pone sobre el racional en estas cuencas (hasta
# 1.104 en E-10): la app ya admite que el «mismo» pico del racional se mueva
# ese orden segun la forma de la tormenta dentro de Tc. Del 10 % al 25 %:
# diferencia que se EXPLICA con su causa. Mas del 25 %: DISCREPANCIA, que se
# investiga y se reporta con su causa. Propuesta en esta validacion; la
# acepta o la cambia el dueño (como la de HY-8, §5 de validacion_hy8.md).
TOLERANCIA_HMS_COINCIDE = 0.10
TOLERANCIA_HMS_EXPLICAR = 0.25

JUICIO_COINCIDE = "coincide"
JUICIO_EXPLICAR = "explicar"
JUICIO_DISCREPANCIA = "discrepancia"
SIN_CAUSA = "SIN CAUSA DECLARADA (investigar)"

# Una reduccion del pico por almacenamiento cuenta como REAL si pasa la banda
# de «coincide»: lo que cabe en ella no se distingue de la diferencia entre
# metodos.
REDUCCION_REAL = TOLERANCIA_HMS_COINCIDE

# La hora del bloque mayor de lluvia (12:00 del dia 1) en minutos.
MINUTO_DEL_BLOQUE_MAYOR = int(CP.POSICION_PICO * CP.DURACION_TORMENTA_MIN)


def juicio_hms(app: float, hms: float) -> str:
    """El juicio de un caudal pico: hms / app - 1 contra las dos bandas."""
    d = hms / app - 1
    if dentro_de(d, TOLERANCIA_HMS_COINCIDE):
        return JUICIO_COINCIDE
    if dentro_de(d, TOLERANCIA_HMS_EXPLICAR):
        return JUICIO_EXPLICAR
    return JUICIO_DISCREPANCIA


def minutos_tras_el_bloque_mayor(hora: str) -> int:
    """«DD HH:MM» de HMS -> minutos desde el inicio del bloque mayor."""
    dia, hhmm = hora.split()
    h, m = hhmm.split(":")
    return ((int(dia) - 1) * 1440 + int(h) * 60 + int(m)
            - MINUTO_DEL_BLOQUE_MAYOR)


def exceso_scs_mm(P_mm: float, CN: float) -> float:
    """La ecuacion del SCS con Ia = 0.2 S (S en mm)."""
    S = 25400.0 / CN - 254.0
    Ia = 0.2 * S
    return 0.0 if P_mm <= Ia else (P_mm - Ia) ** 2 / (P_mm - Ia + S)


def coeficiente_incremental_scs(P_mm: float, CN: float) -> float:
    """dQ/dP de la ecuacion del SCS: la fraccion que escurre del ultimo mm."""
    S = 25400.0 / CN - 254.0
    Ia = 0.2 * S
    return 0.0 if P_mm <= Ia else 1.0 - (S / (P_mm - Ia + S)) ** 2


@lru_cache(maxsize=1)
def app() -> Dict[str, Dict[str, float]]:
    return CP.cuencas_de_la_app()


@lru_cache(maxsize=1)
def lluvia_hasta_el_pico_mm() -> float:
    """La lluvia acumulada al final del bloque mayor (12:01)."""
    P24 = next(iter(app().values()))["P24_mm"]
    bloques = CP.yetograma_bloques_alternos(P24)
    return sum(bloques[:MINUTO_DEL_BLOQUE_MAYOR + 1])


def avisos_de_hms() -> Dict[str, object]:
    """Errores y avisos de los registros de las corridas de HMS."""
    import re
    errores, retardo, otros = 0, set(), []
    for log in sorted(CP.PROYECTO.glob("Run_*.log")):
        for linea in log.read_text(encoding="utf-8",
                                   errors="replace").splitlines():
            if linea.startswith("ERROR"):
                errores += 1
            elif linea.startswith("WARNING 41784"):
                retardo.add(re.search(r'subbasin "([^"]+)"', linea).group(1))
            elif linea.startswith("WARNING"):
                otros.append(linea)
    orden = list(app())
    return {"errores": errores, "otros": otros,
            "41784": sorted(retardo, key=orden.index)}


def _filas_csv(ruta: Path) -> List[Dict[str, str]]:
    with open(ruta, encoding="utf-8") as f:
        return list(csv.DictReader(l for l in f if not l.startswith("#")))


@lru_cache(maxsize=1)
def obras() -> Dict[str, Dict[str, str]]:
    return {o["id"]: o for o in _filas_csv(CP.OBRAS)}


@lru_cache(maxsize=1)
def curvas() -> Dict[str, List[tuple]]:
    return CP.leer_curvas()


def volumen_a_cota(id_: str, z: float) -> float:
    """V(z) de la curva cota-volumen, interpolada linealmente."""
    c = curvas()[id_]
    if z <= c[0][0]:
        return c[0][1]
    for (z0, v0), (z1, v1) in zip(c, c[1:]):
        if z <= z1:
            return v0 + (v1 - v0) * (z - z0) / (z1 - z0)
    return c[-1][1]


# ===========================================================================
# Las 21 cuencas
# ===========================================================================

def filas_cuencas() -> List[Dict[str, object]]:
    """Por cuenca: la app, las dos corridas de HMS y los factores."""
    filas = []
    for id_, a in app().items():
        cn, c = H.CUENCAS_CN[id_], H.CUENCAS_C[id_]
        K = a["K"] or 1.0
        filas.append({
            "id": id_, **a, "K_o_1": K, "Q_app_sin_K": a["Q_m3s"] / K,
            "retardo_min": CP.RETARDO_SOBRE_TC * a["tc_min"],
            "Q_cn": cn["Q_pico_m3s"], "Q_c": c["Q_pico_m3s"],
            "t_cn": minutos_tras_el_bloque_mayor(cn["hora_pico"]),
            "t_c": minutos_tras_el_bloque_mayor(c["hora_pico"]),
            "exceso_cn": cn["exceso_mm"], "exceso_c": c["exceso_mm"],
            "lluvia": cn["lluvia_mm"],
            "juicio_cn": juicio_hms(a["Q_m3s"], cn["Q_pico_m3s"]),
            "juicio_c": juicio_hms(a["Q_m3s"], c["Q_pico_m3s"]),
            "f_perdida": cn["Q_pico_m3s"] / c["Q_pico_m3s"],
            "f_transformacion": c["Q_pico_m3s"] / a["Q_m3s"],
            "C_equivalente": a["C"] * cn["Q_pico_m3s"] / c["Q_pico_m3s"],
            "C_incremental": coeficiente_incremental_scs(
                lluvia_hasta_el_pico_mm(), a["CN"])})
    return filas


def causa_transformacion(f: Dict[str, object]) -> str:
    """Por que el pico de HMS con el C de la app no es el de la app."""
    d = 100 * (f["f_transformacion"] - 1)
    minimo = f["duracion_min"]
    if abs(d) <= 100 * TOLERANCIA_HMS_COINCIDE:
        return ""
    if f["tc_min"] < minimo - 1e-9:
        return (
            f"Tc corto. La app evalúa la intensidad a la duración mínima de "
            f"{minimo:.0f} min (criterio `duracion_minima_lluvia_min`), no a "
            f"su Tc de {f['tc_min']:.2f} min: el racional toma una intensidad "
            f"menor que la que el Tc pediría. HMS transita con el retardo "
            f"0.6 Tc = {f['retardo_min']:.2f} min, y el intervalo de 1 min "
            f"(el mínimo de HMS) pasa de 0.29 veces ese retardo (aviso 41784 "
            f"del registro de la corrida): el hidrograma unitario queda mal "
            f"resuelto con ese intervalo y su pico es poco fiable. "
            f"Diferencia: {d:+.1f} %.")
    return SIN_CAUSA


def causa_perdida(f: Dict[str, object]) -> str:
    """Por que el pico con el CN no es el de la app."""
    P = f["lluvia"]
    partes = [
        f"Pérdida (×{f['f_perdida']:.2f} entre las dos corridas de HMS). El "
        f"CN {f['CN']:.1f} (AMC III) deja escurrir {f['exceso_cn']:.1f} de "
        f"{P:.1f} mm en la tormenta ({f['exceso_cn'] / P:.2f}) y, en el bloque "
        f"mayor, con {lluvia_hasta_el_pico_mm():.1f} mm ya caídos, el "
        f"{100 * f['C_incremental']:.0f} % de lo que llueve; el C "
        f"{f['C']:.2f} de la Tabla N.º 08 deja escurrir siempre el "
        f"{100 * f['C']:.0f} %. Para dar el pico de HMS el racional "
        f"necesitaría C = {f['C_equivalente']:.2f}."]
    ct = causa_transformacion(f)
    if ct:
        partes.append(f"Transformación (×{f['f_transformacion']:.2f}): {ct}")
    else:
        partes.append(
            f"La transformación coincide (×{f['f_transformacion']:.2f}, "
            f"dentro del {100 * TOLERANCIA_HMS_COINCIDE:.0f} %).")
    return " ".join(partes)


# ===========================================================================
# El almacenamiento
# ===========================================================================

def filas_embalses(corrida: Dict[str, Dict[str, object]],
                   cuencas: Dict[str, Dict[str, object]]
                   ) -> List[Dict[str, object]]:
    """Por obra con embalse: entrada, salida, reduccion, cotas y margenes."""
    filas = []
    for nombre, e in corrida.items():
        if not nombre.startswith("Embalse "):
            continue
        id_ = nombre[len("Embalse "):]
        o = obras()[id_]
        q_in, q_out = e["Q_entrada_m3s"], e["Q_salida_m3s"]
        z_dis = float(o["fondo_entrada"]) + float(o["HW_app_m"] or 0.0)
        filas.append({
            "id": id_, "seccion": o["seccion"],
            "V_diseno_m3": volumen_a_cota(id_, z_dis),
            "Q_entrada": q_in, "Q_cuenca": cuencas[id_]["Q_pico_m3s"],
            "Q_salida": q_out, "reduccion": 1 - q_out / q_in,
            "retraso_min": (minutos_tras_el_bloque_mayor(e["hora_salida"])
                            - minutos_tras_el_bloque_mayor(
                                e["hora_entrada"])),
            "cota_max": e["cota_max_m"],
            "HW_hms": e["cota_max_m"] - float(o["fondo_entrada"]),
            "HW_app": float(o["HW_app_m"] or 0.0),
            "margen_afectacion": float(o["cota_afectacion"])
            - e["cota_max_m"],
            "margen_rasante": float(o["cota_rasante"]) - e["cota_max_m"],
            "V_max_m3": e["volumen_max_m3"],
            "Q_app": app()[id_]["Q_m3s"]})
    return filas


def reduccion_por_almacenamiento() -> Dict[str, Dict[str, float]]:
    """
    La reduccion del pico que pasa por cada obra, con las dos perdidas
    (`CN` y `C`): 1 - Q salida / Q entrada del embalse de HMS. Es la cifra
    que la ficha HMS-01 de `docs/decisiones_diferidas.md` proponia convertir
    en un criterio declarable de la app; el #54 lo implemento (criterio
    `almacenamiento_aguas_arriba`, ficha TPE-01) y esta cifra queda como su
    contraste externo.
    """
    salida: Dict[str, Dict[str, float]] = {}
    for clave, corrida, cuencas in (("CN", H.EMBALSES_CN, H.CUENCAS_CN),
                                    ("C", H.EMBALSES_C, H.CUENCAS_C)):
        for f in filas_embalses(corrida, cuencas):
            salida.setdefault(f["id"], {})[clave] = f["reduccion"]
    return salida


# ===========================================================================
# El documento
# ===========================================================================

def _c(x: float, n: int = 3) -> str:
    return f"{x:.{n}f}"


def _pct(x: float) -> str:
    return f"{100 * x:+.1f}"


def generar() -> str:
    filas = filas_cuencas()
    a0 = next(iter(app().values()))
    P24 = a0["P24_mm"]
    L: List[str] = []
    w = L.append
    w("# Validación de la hidrología de la app con HEC-HMS 4.12 "
      "(iteración 16)\n")
    w("> **DOCUMENTO GENERADO — no se edita a mano.** Lo escribe "
      "`py -3.13 -m tests.apoyo.validacion_hms --escribir` y "
      "`tests/test_validacion_hms.py` lo regenera y lo compara. Las cifras "
      "de HMS son LECTURAS de la corrida de HEC-HMS "
      f"{H.VERSION_HMS} del {H.FECHA_CORRIDA} "
      "(`tests/fixtures/corrida_hms.py`, escrito desde los XML de "
      "resultados de HMS por `tests/fixtures/hms/leer_resultados.py`); el "
      "proyecto de HMS está en `tests/fixtures/hms/validacion_hms/`. Las de "
      "la app las calcula este generador con el código del commit que lo "
      "regenera. Las entradas son las de la iteración 16 del proyecto "
      "(**DATOS DEL PROYECTO**): `tests/fixtures/hms/cuencas_iter16.csv` "
      "(copia sin editar de "
      "`CORRIDAS_CIERRE_FINAL/iter16/entradas/cuencas_unificado.csv`), la "
      "serie de Bernal (`tests/fixtures/hidrologia/`) y la geometría "
      "vigente de las obras (`tests/fixtures/hms/obras_iter16.csv`).\n")

    w("## 1. Qué se valida y qué no\n")
    w("Se valida el **caudal pico de diseño** de las 21 cuencas de la "
      "familia A contra un programa externo que calcula el hidrograma "
      "completo, y se mide cuánto baja ese pico si el agua se almacena "
      "aguas arriba del terraplén. La validación de las piezas (lluvia, "
      "K-S, Témez, Dick y Peschke) contra tesis publicadas, Hydrognomon y "
      "HidroEsta está en `docs/validacion_hidrologica.md`; la de la "
      "hidráulica contra HY-8, en `docs/validacion_hy8.md`.\n")
    w("No se valida aquí: la lluvia de diseño (la de la app entra igual en "
      "los dos lados), el Tc (también), las ocho obras de la familia C "
      "(su caudal es el del canal) ni la hidráulica de la alcantarilla, "
      "que en el embalse de HMS calculan las cartas del HDS-5 de HMS y no "
      "se compara con la app.\n")

    w("## 2. Cómo calcula la app y cómo se armó HMS\n")
    w("| Pieza | App (`MH_hidrologia`) | HMS, corrida CN | HMS, corrida C |")
    w("|---|---|---|---|")
    w(f"| Lluvia | P24 de TR {CP.TR_ANIOS} = Log Pearson III × 1.13 = "
      f"{P24:.3f} mm | la misma P24 | la misma |")
    w("| Reparto en el tiempo | intensidad media en la duración Tc (mínimo "
      "5 min), de Dick y Peschke: Pd = P24 (d/1440)^0.25 (núm. 3.8.1, "
      "ec. 16) | la misma curva lluvia-duración, en bloques alternos de "
      "1 min con el mayor a las 12:00 (posición 50 %), 24 h | la misma |")
    w("| Tc | por cuenca, `metodo_tc`: Témez, Kirpich o retardo SCS | el de "
      "la app: retardo = 0.6 Tc (NEH-630, cap. 15) | el mismo |")
    w("| Pérdida | C de la Tabla N.º 08 (cobertura, suelo, pendiente) | "
      "número de curva del SCS, CN del CSV (AMC III), Ia = 0.2 S | (1 − C) "
      "de cada bloque, con el C de la app |")
    w("| Transformación | racional, Q = 0.278 C I A, por K de Témez donde "
      "Tc es de Témez | hidrograma unitario del SCS (PRF 484), intervalo de "
      "1 min, 48 h | la misma que la corrida CN |")
    w("")
    w("La corrida C emula la pérdida del racional en HMS: la parte "
      "impermeable de la subcuenca es el C de la app y la permeable lo "
      f"pierde todo (pérdida inicial de {CP.PERDIDA_INICIAL_TOTAL_MM:.0f} "
      "mm, más que toda la lluvia). Su exceso es exactamente C × P (§7). Con "
      "la misma pérdida y el mismo Tc, lo que separa a HMS de la app en "
      "esa corrida es **solo la transformación**; y lo que separa la "
      "corrida CN de la C es **solo la pérdida**. El cociente del caudal "
      "de HMS con CN al de la app es el producto de los dos factores, y "
      "así se explica cada discrepancia (§5).\n")

    w("## 3. Entradas por cuenca (las calcula la app)\n")
    w("| Cuenca | Área (km²) | CN (AMC III) | C | Método de Tc | Tc (min) | "
      "Duración de la lluvia (min) | I (mm/h) | K de Témez | Retardo en "
      "HMS (min) | Q de la app (m³/s) |")
    w("|---|---|---|---|---|---|---|---|---|---|---|")
    for f in filas:
        w(f"| {f['id']} | {f['area_km2']:.6f} | {f['CN']:.1f} | "
          f"{f['C']:.2f} | {f['metodo_tc']} | {f['tc_min']:.2f} | "
          f"{f['duracion_min']:.2f} | {f['I_mm_h']:.2f} | "
          f"{'—' if f['K'] is None else _c(f['K'])} | "
          f"{f['retardo_min']:.3f} | {_c(f['Q_m3s'])} |")
    w("")

    w("## 4. Tolerancia: criterio de esta validación, NO normativo "
      "(aceptado por el autor el 2026-12-06)\n")
    w("Ninguna norma fija cuánto puede diferir un caudal de diseño entre "
      "dos métodos. La diferencia se mide contra la app (HMS / app − 1).\n")
    w(f"1. **Hasta {100 * TOLERANCIA_HMS_COINCIDE:.0f} %: coincide.** Es el "
      "tamaño del coeficiente de uniformidad K de Témez que la propia app "
      "pone sobre el racional en estas cuencas (hasta "
      f"{max((f['K'] or 1) for f in filas):.3f}): la app ya admite que el "
      "pico del racional se mueva ese orden según cómo se reparte la lluvia "
      "dentro de Tc.")
    w(f"2. **De {100 * TOLERANCIA_HMS_COINCIDE:.0f} % a "
      f"{100 * TOLERANCIA_HMS_EXPLICAR:.0f} %: explicar** con su causa "
      "antes de darla por buena.")
    w(f"3. **Más de {100 * TOLERANCIA_HMS_EXPLICAR:.0f} %: discrepancia**, "
      "que se investiga y se reporta con su causa.")
    w("4. La regla se aplica al **caudal pico**. El tiempo al pico va sin "
      "veredicto: el racional no tiene hidrograma (su pico «llega» a Tc) y "
      "HMS lo da al minuto.")
    w("5. Una fila que no coincide sin su causa escrita deja la suite en "
      "rojo.\n")

    w("## 5. El cuadro de las 21 cuencas\n")
    w(f"HEC-HMS {H.VERSION_HMS}, corrida del {H.FECHA_CORRIDA} "
      "(obligatorios). Tiempo al pico: minutos desde el inicio del bloque "
      "mayor de lluvia (12:00); el del hidrograma unitario del SCS es "
      "tp = Δt/2 + 0.6 Tc.\n")
    w("### 5.1 Corrida CN (pérdida del SCS e hidrograma unitario del SCS)\n")
    w("| Cuenca | Q app (m³/s) | Q HMS (m³/s) | Diferencia (%) | Tiempo al "
      "pico HMS (min) | Tc app (min) | tp SCS (min) | Juicio (§4) |")
    w("|---|---|---|---|---|---|---|---|")
    for f in filas:
        tp = 0.5 * CP.DT_MIN + f["retardo_min"]
        w(f"| {f['id']} | {_c(f['Q_m3s'])} | {_c(f['Q_cn'])} | "
          f"{_pct(f['Q_cn'] / f['Q_m3s'] - 1)} | {f['t_cn']} | "
          f"{f['tc_min']:.1f} | {tp:.1f} | {f['juicio_cn']} |")
    w("")
    w("### 5.2 Corrida C (la pérdida de la app; aísla la transformación)\n")
    w("| Cuenca | Q app (m³/s) | Q app sin K (m³/s) | Q HMS (m³/s) | "
      "Diferencia (%) | Tiempo al pico HMS (min) | Juicio (§4) |")
    w("|---|---|---|---|---|---|---|")
    for f in filas:
        w(f"| {f['id']} | {_c(f['Q_m3s'])} | {_c(f['Q_app_sin_K'])} | "
          f"{_c(f['Q_c'])} | {_pct(f['Q_c'] / f['Q_m3s'] - 1)} | "
          f"{f['t_c']} | {f['juicio_c']} |")
    w("")
    w("### 5.3 Las dos causas, cuenca por cuenca\n")
    w("| Cuenca | Factor pérdida (CN / C, en HMS) | Factor transformación "
      "(HMS C / app) | Producto = HMS CN / app | C que el racional "
      "necesitaría |")
    w("|---|---|---|---|---|")
    for f in filas:
        w(f"| {f['id']} | ×{f['f_perdida']:.2f} | "
          f"×{f['f_transformacion']:.2f} | "
          f"×{f['Q_cn'] / f['Q_m3s']:.2f} | {f['C_equivalente']:.2f} |")
    w("")
    w("**Causa de cada fila que no coincide.**\n")
    for f in filas:
        if f["juicio_cn"] != JUICIO_COINCIDE:
            w(f"- **{f['id']}, corrida CN ({f['juicio_cn']}).** "
              f"{causa_perdida(f)}")
    for f in filas:
        if f["juicio_c"] != JUICIO_COINCIDE:
            w(f"- **{f['id']}, corrida C ({f['juicio_c']}).** "
              f"{causa_transformacion(f) or SIN_CAUSA}")
    w("")
    n_c = sum(f["juicio_c"] == JUICIO_COINCIDE for f in filas)
    w("**Lectura.** Con la misma pérdida (corrida C), el hidrograma "
      f"unitario del SCS da el pico del racional en {n_c} de 21 cuencas "
      f"dentro del {100 * TOLERANCIA_HMS_COINCIDE:.0f} %: con el Tc de la app, la transformación de la app "
      "y la de HMS dicen lo mismo, y HMS queda unos puntos por encima "
      "porque la tormenta de bloques alternos sigue lloviendo antes y "
      "después de la ventana de Tc que el racional mira (el K de Témez "
      "recupera parte de esa diferencia). Las que no coinciden ("
      f"{', '.join(f['id'] for f in filas if f['juicio_c'] != JUICIO_COINCIDE)}"
      ") tienen Tc menor que la duración mínima de "
      f"{min(f['duracion_min'] for f in filas):.0f} min; de las otras cuencas con Tc corto ("
      f"{', '.join(f['id'] for f in filas if f['juicio_c'] == JUICIO_COINCIDE and f['tc_min'] < f['duracion_min'] - 1e-9) or 'ninguna'}"
      ") HMS da el mismo pico. La diferencia grande de "
      "la corrida CN es **la pérdida**: el CN del CSV es de condición de "
      "humedad III (suelo húmedo), y en el bloque mayor, con la mitad de "
      "la tormenta ya caída, deja escurrir entre el "
      f"{100 * min(f['C_incremental'] for f in filas):.0f} % y el "
      f"{100 * max(f['C_incremental'] for f in filas):.0f} % de lo que "
      "llueve, mientras el C de la Tabla N.º 08 es una fracción fija de "
      f"{min(f['C'] for f in filas):.2f} a {max(f['C'] for f in filas):.2f}. "
      "No es un defecto de la app: es la diferencia entre "
      "dos pérdidas declaradas. Qué hace el proyecto con ella es una "
      "decisión del dueño (§8).\n")

    w("## 6. Almacenamiento aguas arriba del terraplén\n")
    w("**Qué se modeló.** Cada subcuenca entra a un embalse de HMS "
      "(«Controlled Outflow») cuyo conducto es la alcantarilla vigente de "
      "la iteración 16 (sección, largo, fondos y n máximo de "
      "`obras_iter16.csv`; cartas del HDS-5: tubo con anillo biselado a "
      "45°, carta 3, ke 0.2; marco con aleros, carta 8, ke 0.4) y "
      "descarga libre aguas abajo (sin TW: la obra desagua más y el "
      "embalse atenúa menos, lado seguro). El embalse arranca lleno hasta "
      "el fondo de entrada.\n")
    w("**La curva cota-volumen** (`tests/fixtures/hms/curvas_cota_volumen.py`"
      ", sobre el MDT del dron `SUPERFICIE_FINAL.tif` y la huella del "
      "terraplén de `04 DRENAJE INTEGRAL/embalse_al_pie.py`, leídos sin "
      "escribir nada): volumen sobre la superficie natural RELLENADA SIN "
      "VÍA (lo que el terreno ya embalsa no cuenta: solo el que crea el "
      "terraplén), del lado de entrada, en el tramo de la obra (de la "
      "mitad a la obra anterior a la mitad a la siguiente, con las 29), "
      "unido al pie del terraplén en la obra; cotas cada 0.05 m del fondo "
      "de entrada a la rasante. Para HMS la curva lleva una fila 0.05 m "
      "bajo el fondo con volumen cero y sube al menos 0.1 m³ por fila "
      "(HMS exige volumen estrictamente creciente).\n")
    con_embalse = {o["id"] for o in CP.obras_con_embalse()}
    sin_embalse = []
    for id_, o in obras().items():
        if id_ in con_embalse:
            continue
        if o["forma"] not in CP.EMBOCADURA:
            sin_embalse.append(f"{id_} (su conducto, «{o['seccion']}», no "
                               "es un tubo ni un marco que HMS represente)")
        else:
            v = curvas()[id_][-1][1] if id_ in curvas() else 0.0
            sin_embalse.append(f"{id_} (el terraplén no le crea volumen: "
                               f"{v:.1f} m³ hasta la rasante, menos de "
                               f"{CP.VOLUMEN_MINIMO_M3:.0f})")
    w(f"**Obras sin embalse ({len(sin_embalse)}):** "
      f"{'; '.join(sin_embalse)}.\n")
    for clave, corrida, cuencas, titulo in (
            ("CN", H.EMBALSES_CN, H.CUENCAS_CN,
             "6.1 Con la pérdida del SCS (corrida CN)"),
            ("C", H.EMBALSES_C, H.CUENCAS_C,
             "6.2 Con la pérdida de la app (corrida C: el hidrograma "
             "equivalente al racional)")):
        w(f"### {titulo}\n")
        w("| Obra | Sección | V a la cota de diseño de la app (m³) | Q "
          "entrada (m³/s) | Q salida (m³/s) | Reducción (%) | Retraso del "
          "pico (min) | V máx. (m³) | HW máx. HMS (m) | HW app (m) | "
          "Margen a la cota de afectación (m) | Margen a la rasante (m) | "
          "Q salida / Q app |")
        w("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for f in filas_embalses(corrida, cuencas):
            w(f"| {f['id']} | {f['seccion']} | {f['V_diseno_m3']:.0f} | "
              f"{_c(f['Q_entrada'])} | {_c(f['Q_salida'])} | "
              f"{100 * f['reduccion']:.1f} | {f['retraso_min']} | "
              f"{f['V_max_m3']:.0f} | {f['HW_hms']:.2f} | "
              f"{f['HW_app']:.2f} | {f['margen_afectacion']:+.2f} | "
              f"{f['margen_rasante']:+.2f} | "
              f"{f['Q_salida'] / f['Q_app']:.2f} |")
        w("")
    red = reduccion_por_almacenamiento()
    emb_c = filas_embalses(H.EMBALSES_C, H.CUENCAS_C)
    reales_c = sorted(k for k, v in red.items()
                      if v["C"] > REDUCCION_REAL)
    reales_cn = sorted(k for k, v in red.items()
                       if v["CN"] > REDUCCION_REAL)
    w("**Lectura.** Una reducción cuenta como real si pasa el "
      f"{100 * REDUCCION_REAL:.0f} % (la banda de «coincide»: lo que cabe "
      "en ella no se distingue de la diferencia entre métodos). Con el "
      f"hidrograma equivalente al de la app (corrida C) la pasan "
      f"{len(reales_c)} de {len(red)} obras"
      f"{': ' + ', '.join(reales_c) if reales_c else ''}; con el del CN, "
      f"{len(reales_cn)}{': ' + ', '.join(reales_cn) if reales_cn else ''}. "
      "Con el hidrograma de la app el agua sube sobre el fondo de entrada "
      f"entre {min(f['HW_hms'] for f in emb_c):.2f} y "
      f"{max(f['HW_hms'] for f in emb_c):.2f} m (la app diseña con "
      f"{min(f['HW_app'] for f in emb_c):.2f} a "
      f"{max(f['HW_app'] for f in emb_c):.2f} m) y almacena de "
      f"{min(f['V_max_m3'] for f in emb_c):.0f} a "
      f"{max(f['V_max_m3'] for f in emb_c):.0f} m³: la reducción sale de "
      "una lámina baja sobre el terreno casi plano del pie del terraplén, "
      "no de un embalse profundo. Las columnas de margen dicen si, al almacenar, el agua sube por "
      "encima de la cota de afectación declarada aguas arriba "
      "(`cota_afectacion_aguas_arriba_msnm`): un margen negativo es "
      "almacenamiento que el diseño vigente no admite, y una reducción "
      "conseguida así no se puede aprovechar. El criterio que proponía la "
      "ficha HMS-01 lo implementó el #54: `almacenamiento_aguas_arriba` "
      "[A], con valor de archivo «sin_almacenamiento» (el diseño vigente "
      "no cambia) y, declarado «transito_por_embalse», el tránsito de la "
      "app con la cota de afectación como límite (ficha TPE-01 de "
      "`docs/decisiones_diferidas.md`).\n")
    w("**Límites de la medición** (los que tienen sentido conocido "
      "apuntan a una reducción menor que la medida):\n")
    w("- La curva da por disponible toda la zona baja del tramo de la obra "
      "(parcelas, bordos y acequias, tal como los trae el MDT). Si una "
      "parte se rellena, se cerca o se cultiva con bordo alto, el volumen "
      "baja.")
    w("- En terreno casi plano el volumen depende de centímetros del MDT: "
      "un error vertical de 5 cm sobre una lámina de 1 ha son 500 m³.")
    w("- Cada obra recibe solo su cuenca. Si el embalse del tramo recibe "
      "además agua de la plataforma o de la cuenca vecina por encima del "
      "reparto a mitad de distancia, se llena antes.")
    w("- El embalse arranca lleno solo hasta el fondo de entrada: una "
      "lluvia previa que lo deje con agua le quita capacidad. La tormenta "
      "es una sola, de 24 h; no se modeló el evento de 5 días (TR 71, CN "
      "92) del estudio de anegamiento (`anegamiento_por_obra.csv`), con el "
      "que el embalse llegaría al pico con parte de su volumen ocupado.")
    w("- La salida es la alcantarilla que la app dimensionó para el pico "
      "sin almacenamiento. Con la sección más chica que la reducción "
      "permitiría, el embalse sube más y la reducción cambia: el cálculo "
      "es iterativo (la app, desde el #54, transita con cada sección que "
      "prueba; ficha TPE-01).\n")

    w("## 7. Comprobaciones de la corrida\n")
    exc_ok = max(abs(f["exceso_cn"] - exceso_scs_mm(f["lluvia"], f["CN"]))
                 for f in filas)
    c_ok = max(abs(f["exceso_c"] - f["C"] * f["lluvia"]) for f in filas)
    w(f"- Lluvia total que HMS aplicó a cada subcuenca: "
      f"{a0['P24_mm']:.3f} mm de la app frente a "
      f"{filas[0]['lluvia']:.3f} mm de HMS en las 21.")
    w(f"- Exceso de la corrida CN frente a la ecuación del SCS con el CN "
      f"del CSV: diferencia máxima {exc_ok:.4f} mm.")
    w(f"- Exceso de la corrida C frente a C × P: diferencia máxima "
      f"{c_ok:.4f} mm.")
    w("- El caudal que entra a cada embalse es el pico de su subcuenca en "
      "la corrida sin embalse.")
    avisos = avisos_de_hms()
    w(f"- Registros de HMS (`validacion_hms/Run_*.log`): "
      f"{avisos['errores']} errores; avisos 41784 (intervalo de 1 min "
      "mayor que 0.29 veces el retardo) en "
      f"{', '.join(avisos['41784']) or 'ninguna'}; otros avisos: "
      f"{len(avisos['otros'])}.\n")

    w("## 8. Resumen\n")
    n = len(filas)
    cuenta = {j: sum(f["juicio_cn"] == j for f in filas)
              for j in (JUICIO_COINCIDE, JUICIO_EXPLICAR,
                        JUICIO_DISCREPANCIA)}
    cuenta_c = {j: sum(f["juicio_c"] == j for f in filas)
                for j in (JUICIO_COINCIDE, JUICIO_EXPLICAR,
                          JUICIO_DISCREPANCIA)}
    w(f"- **Corrida CN (método completo de HMS):** de {n} cuencas, "
      f"coinciden {cuenta[JUICIO_COINCIDE]}, para explicar "
      f"{cuenta[JUICIO_EXPLICAR]}, discrepancias "
      f"{cuenta[JUICIO_DISCREPANCIA]}. HMS da entre "
      f"×{min(f['Q_cn'] / f['Q_m3s'] for f in filas):.2f} y "
      f"×{max(f['Q_cn'] / f['Q_m3s'] for f in filas):.2f} el caudal de la "
      "app; la causa es la pérdida (C de la Tabla N.º 08 frente a CN AMC "
      "III), cuantificada en §5.3.")
    w(f"- **Corrida C (misma pérdida):** coinciden "
      f"{cuenta_c[JUICIO_COINCIDE]}, para explicar "
      f"{cuenta_c[JUICIO_EXPLICAR]}, discrepancias "
      f"{cuenta_c[JUICIO_DISCREPANCIA]}: la transformación de la app "
      "(racional con el Tc de la app) reproduce la del hidrograma unitario "
      "del SCS salvo en las cuencas de Tc menor de 5 min.")
    w(f"- **Almacenamiento:** {len(reales_c)} de {len(red)} obras con "
      f"embalse bajan el pico más del {100 * REDUCCION_REAL:.0f} % con el "
      "hidrograma de la app "
      "(§6.2). Ficha HMS-01, cerrada: el #54 implementó el tránsito "
      "(ficha TPE-01).")
    w("- **Ninguna cifra del diseño vigente cambia** con esta validación.")
    return "\n".join(L) + "\n"


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    texto = generar()
    if "--escribir" in args:
        DOCUMENTO.write_text(texto, encoding="utf-8", newline="\n")
        print(f"escrito {DOCUMENTO}")
    else:
        sys.stdout.write(texto)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
