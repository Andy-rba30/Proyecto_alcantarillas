"""
tests/apoyo/validacion_estructural.py
=====================================
LA VALIDACION ESTRUCTURAL EXTERNA: el portico del marco contra SAP2000 y el
cabezal con aleros contra GEO5, en dos obras del proyecto (1+100, marco de
2.00 x 0.90 m, y D1, marco de 4.00 x 3.25 m con paredes de 0.40 m). Sigue
la logica de la validacion con HY-8 (`tests/apoyo/validacion_externa.py`):
corrida externa documentada, lecturas guardadas en `tests/fixtures/`,
diferencia y juicio con tolerancia declarada, y un documento GENERADO
(`docs/validacion_estructural.md`) que `tests/test_validacion_estructural.py`
regenera y compara.

Regenerar::

    python -m tests.apoyo.validacion_estructural --modelos    # el modelo para SAP2000
    py -3.14 -m tests.apoyo.sap2000_portico                   # SAP2000 por la OAPI
    python -m tests.apoyo.validacion_estructural --escribir   # el documento

DE DONDE SALE CADA CIFRA
------------------------
* LA APP: la corrida en proceso (`servicio.correr`) de cada obra con sus
  entradas copiadas en `tests/fixtures/validacion_estructural/obra_*`
  (la fila del CSV, los datos externos del punto, la hidrologia y los
  criterios de la sesion). 1+100 es la corrida `banco/e20_200x090` de la
  iteracion 16 (seccion fijada 2.00 x 0.90); D1, la fila de la iteracion 16.
  La corrida reproduce el informe de la iteracion 16 (portico, cabezal y
  metrado iguales; comprobado al armar el fixture).
* EL MODELO PARA SAP2000 (`modelo_sap2000_<obra>.json`): la geometria del
  portico, los CASOS de carga sin factorar tal como la app los arma
  (`M8._casos_de_carga`), las posiciones de la carga viva
  (`M8._carga_viva_en`) y las combinaciones (`M8.combinaciones_del_portico`).
  El conductor de SAP2000 (`tests/apoyo/sap2000_portico.py`) lo lee y
  ESCRIBE las lecturas en `corrida_sap2000.json`; el modelo lleva su huella
  y el test exige que el modelo siga siendo el de la app (si la app cambia,
  hay que volver a correr SAP2000).
* GEO5: no tiene interfaz programable. La hoja de entrada paso a paso sale
  de las cifras de la app (seccion 5 del documento) y lo que el autor lea en
  GEO5 se registra en `corrida_geo5.json`; mientras no se registre, el
  documento lo dice y no juzga.

Lo que este modulo NO hace: no corrige el motor ni la tolerancia para que
un caso entre, y no escribe en `src/`.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import math
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

RAIZ = Path(__file__).resolve().parents[2]
DOCUMENTO = RAIZ / "docs" / "validacion_estructural.md"
FIXTURES = RAIZ / "tests" / "fixtures" / "validacion_estructural"
LECTURAS_SAP2000 = FIXTURES / "corrida_sap2000.json"
LECTURAS_GEO5 = FIXTURES / "corrida_geo5.json"

# Las dos obras: carpeta de entradas, id del punto y de donde sale.
OBRAS = {
    "1+100": {"carpeta": "obra_1100", "archivo": "1100",
              "origen": "banco/e20_200x090 de la iteracion 16 (seccion "
                        "fijada 2.00 x 0.90 m, la de tabla_final.md)"},
    "D1": {"carpeta": "obra_D1", "archivo": "D1",
           "origen": "iter16/entradas (fila D1 del CSV unificado)"},
}

# --- TOLERANCIAS DE LA COMPARACION: criterio del proyecto, no normativo ---
# El modelo «igual al de la app» (mismos apoyos, misma reaccion lineal, sin
# deformacion por cortante) resuelve el mismo sistema lineal: la diferencia
# solo puede ser de redondeo. 0.5 % ya es un defecto de modelo o de signo.
TOLERANCIA_MISMO_MODELO = 5e-3
# El juicio de una cifra de un modelo DISTINTO (Winkler, otro codigo de
# diseño, otro metodo de empuje) usa las bandas de la validacion con HY-8:
# hasta 3 % coincide; de 3 a 10 % se explica con su causa; mas de 10 % es
# una discrepancia que pide causa y, si revela un error o un exceso de
# conservadurismo de la app, ficha en `docs/decisiones_diferidas.md`.
TOLERANCIA_COINCIDE = 3e-2
TOLERANCIA_EXPLICAR = 1e-1
# Por debajo de este valor (kN·m/m o kN/m) una diferencia relativa no dice
# nada: se juzga la absoluta contra el mismo umbral.
UMBRAL_ESFUERZO_MINIMO = 1.0
TOL_FRONTERA_DE_BANDA = 1e-9

# El modulo de reaccion de la subrasante para el modelo de Winkler. La app
# NO usa resortes (reaccion lineal de equilibrio, MnDOT §12.5): el modelo de
# Winkler mide cuanto pesa esa hipotesis. Bowles (Foundation Analysis and
# Design, 5.a ed., Tabla 9-1): arena medianamente densa 9.6 a 80 MN/m3,
# densa 64 a 128. Se barren tres valores y se juzga con el central.
KS_WINKLER_KN_M3 = (10_000.0, 30_000.0, 100_000.0)
KS_CENTRAL_KN_M3 = 30_000.0
# El paso de los resortes bajo la losa inferior (m): ~1/40 de la luz.
PASO_RESORTES_M = 0.10


def dentro_de(diferencia: float, banda: float) -> bool:
    return abs(diferencia) <= banda + TOL_FRONTERA_DE_BANDA


# ---------------------------------------------------------------------------
# 1. La corrida de la app en proceso, con el estado aislado
# ---------------------------------------------------------------------------

@contextlib.contextmanager
def _estado_aislado():
    """Las declaraciones en caliente y los [S] por sesion, repuestos al
    salir (como `tests/apoyo/validacion_integral.correr`)."""
    from src import criterios_adoptados as ca
    from src import datos_sitio as ds
    previas = ca.valores_dinamicos()
    sitio_previo = ds.datos_dinamicos()
    try:
        yield
    finally:
        for clave in ca.valores_dinamicos():
            ca.quitar_valor_dinamico(clave)
        for clave, valor in previas.items():
            ca.establecer_valor_dinamico(clave, valor)
        ds.limpiar_datos_dinamicos()
        for clave, d in sitio_previo.items():
            ds.establecer_dato_dinamico(clave, d.dato.valor,
                                        d.dato.trazabilidad, d.fecha,
                                        origen=d.origen)


def _sesion_de(obra: str, destino: Path) -> Path:
    """La sesion de la obra con las rutas absolutas de su carpeta."""
    carpeta = FIXTURES / OBRAS[obra]["carpeta"]
    sesion = json.loads((carpeta / "sesion.json").read_text(encoding="utf-8"))
    sesion.update({
        "csv": str(carpeta / "puntos.csv"),
        "datos_externos": str(carpeta / "datos_externos.json"),
        "cuencas": str(carpeta / "cuencas.csv"),
        "estacion": str(carpeta / "estacion.csv")})
    ruta = destino / f"sesion_{OBRAS[obra]['archivo']}.json"
    ruta.write_text(json.dumps(sesion, ensure_ascii=False), encoding="utf-8")
    return ruta


@dataclass
class CorridaDeObra:
    obra: str
    punto: Any          # InformePunto
    modelo: dict        # el modelo para SAP2000
    cabezal: dict       # lo que la hoja de GEO5 y la comparacion leen


_CACHE: Dict[Tuple[str, bool], CorridaDeObra] = {}


def _rejilla_de_sap2000(L: float, n_pos: int, l_w: float, ejes,
                        abscisas=()) -> Tuple[float, ...]:
    """--- cierre definitivo (C5 x #48) --- Las posiciones del primer eje
    con que corrio SAP2000: la rejilla L·k/n, k = 0..n, la de la app antes
    del cierre C5 y la que escribe `modelo_sap2000` (patrones LL_*). Con
    ella la app resuelve EL MISMO MODELO que SAP2000; desde C5 la app arma
    con `M8.posiciones_de_la_carga_viva` (todo el recorrido del vehiculo y
    un borde de huella en cada seccion de la losa superior), que la
    contiene y por eso solo puede dar mas."""
    return tuple(L * k / n_pos for k in range(n_pos + 1))


@contextlib.contextmanager
def _con_los_patrones_de_sap2000():
    from src.modulos import M8_estructural as M8
    propia = M8.posiciones_de_la_carga_viva
    M8.posiciones_de_la_carga_viva = _rejilla_de_sap2000
    try:
        yield
    finally:
        M8.posiciones_de_la_carga_viva = propia


def correr_obra(obra: str, patrones_de_sap2000: bool = False
                ) -> CorridaDeObra:
    """La corrida de la app de UNA obra, en proceso (una vez por proceso),
    con el modelo de SAP2000 y los datos del cabezal ya extraidos mientras
    los criterios de la sesion siguen declarados. Con `patrones_de_sap2000`
    la carga viva recorre solo las posiciones que corrio SAP2000
    (`_rejilla_de_sap2000`): es la corrida del MODELO IGUAL, contra la que
    se juzga la diferencia; la de diseño es la otra."""
    clave = (obra, patrones_de_sap2000)
    if clave in _CACHE:
        return _CACHE[clave]
    import cli
    from src import servicio
    with tempfile.TemporaryDirectory(prefix="val_estr_") as tmp, \
            _estado_aislado(), \
            (_con_los_patrones_de_sap2000() if patrones_de_sap2000
             else contextlib.nullcontext()):
        ses = cli.cargar_sesion_serializada(_sesion_de(obra, Path(tmp)))
        cli.aplicar_sesion_serializada(ses)
        cli.aplicar_sitio_de_sesion(ses)
        # --- paso 5 (#56) --- el modelo de SAP2000 «igual a la app» es el
        # de la reaccion lineal del suelo, como en
        # tests/test_cortante_con_signo.py: la envolvente con los resortes
        # de Winkler (valor de archivo de 'reaccion_suelo_portico') se
        # contrasta aparte, en tests/test_winkler_portico.py.
        from src import criterios_adoptados as ca
        from src.modulos import M8_estructural as M8
        ca.establecer_valor_dinamico(M8.CRITERIO_REACCION_SUELO,
                                     M8.REACCION_RIGIDA)
        externos = servicio.cargar_datos_externos(ses.datos_externos,
                                                  ses.banderas)
        hidro = servicio.cargar_hidrologia(ses.cuencas, ses.estacion)
        informe = servicio.correr(ses.csv, externos, alcance=ses.alcance,
                                  hidrologia=hidro)
        punto = next(p for p in informe.puntos if p.punto.id == obra)
        corrida = CorridaDeObra(obra, punto, modelo_sap2000(punto),
                                datos_del_cabezal(punto))
    _CACHE[clave] = corrida
    return corrida


# ---------------------------------------------------------------------------
# 2. El modelo del portico para SAP2000
# ---------------------------------------------------------------------------

def _r(x: float) -> float:
    """Redondeo de escritura (12 cifras): el JSON es estable entre corridas."""
    return float(f"{x:.12g}")


def _carga(t) -> list:
    nombre, sa, sb, qxa, qxb, qya, qyb = t
    return [nombre, _r(sa), _r(sb), _r(qxa), _r(qxb), _r(qya), _r(qyb)]


def modulo_elasticidad_mpa(fc_mpa: float, gamma_c_kn_m3: float) -> float:
    """E_c de AASHTO LRFD 9.a ed. Eq. 5.4.2.4-1 (K1 = 1): 120 000 w_c^2
    f'c^0.33, ksi con w_c en kcf. Solo pesa en el modelo de Winkler (en el
    portico con reaccion lineal los esfuerzos dependen de las rigideces
    relativas)."""
    from src.constantes_fisicas import KSI_EN_MPA
    kcf = gamma_c_kn_m3 / 157.087463844                     # kN/m3 por kcf
    fc_ksi = fc_mpa / KSI_EN_MPA
    return 120_000 * kcf ** 2 * fc_ksi ** 0.33 * KSI_EN_MPA


def modelo_sap2000(ip) -> dict:
    """El portico de la app como datos para el conductor de SAP2000."""
    from src import criterios_adoptados as ca
    from src.modulos import M8_estructural as M8
    from src.modulos import M9_cabezal as M9
    e = ip.estructural
    d = e.portico
    g = d.geometria
    punto = ip.punto
    material, seccion = ip.resultado.material, ip.resultado.seccion
    H_rel = e.H_relleno_m
    casos, vehiculos, _mags, _cv, w_ev, _av = M8._casos_de_carga(
        punto=punto, material=material, seccion=seccion, g=g, H_rel=H_rel)
    f = M8._factores_del_portico(material)
    combos = M8.combinaciones_del_portico(f, sumergido=M8.CASO_EV_SUM in casos)
    L, h = g.ejes_x_m[-1], g.altura_ejes_m
    miembros = [{"nombre": m.nombre, "tipo": m.tipo, "xi": _r(m.xi),
                 "yi": _r(m.yi), "xj": _r(m.xj), "yj": _r(m.yj),
                 "espesor": _r(m.espesor), "L": _r(m.L)}
                for m in M8._miembros_del_portico(g)]
    secciones = [{"nombre": s[0], "miembro": s[1], "s": _r(s[2]),
                  "descripcion": s[4], "centro_sup": bool(s[5])}
                 for s in M8.secciones_del_portico(g)]
    viva = []
    n_pos = M8.POSICIONES_CARGA_VIVA_POR_CELDA * g.n_celdas
    for (nombre, P_L, l_w, ejes) in vehiculos:
        for k in range(n_pos + 1):
            x_c = L * k / n_pos
            cargas = M8._carga_viva_en(g, P_L, l_w, ejes, x_c)
            if cargas:
                viva.append({"patron": f"LL_{nombre[:1].upper()}{k:02d}",
                             "vehiculo": nombre, "x_c": _r(x_c),
                             "P_L": _r(P_L), "l_w": _r(l_w),
                             "ejes": [_r(x) for x in ejes],
                             "cargas": [_carga(c) for c in cargas]})
    mat = M9.materiales_del_armado()
    gamma_c = ca.valor(M8.CRITERIO_PESO_CONCRETO)
    armado = {a.clave: {"seccion": a.seccion, "cara": a.cara,
                        "d": _r(a.d), "recubrimiento_mm": _r(a.recubrimiento_mm)}
              for a in d.armados}
    # El agua interior sobre la losa inferior (la carga real de WA, sin su
    # reaccion), para el modelo de Winkler: las entradas de WA en la losa
    # inferior que NO cubren el miembro entero.
    wa_losa = [_carga(c) for c in casos[M8.CASO_WA]
               if c[0].startswith(M8.MIEMBRO_LOSA_INFERIOR)
               and not (c[1] <= 1e-9 and c[2] >= L - 1e-9)]
    return {
        "obra": punto.id,
        "seccion": f"{seccion.B:.2f} x {seccion.H:.2f} m, {g.n_celdas} celda(s)",
        "unidades": "kN, m; cargas por metro de marco y por metro de miembro, "
                    "componentes en ejes GLOBALES (x a la derecha, y arriba)",
        "geometria": {"n_celdas": g.n_celdas, "luz_libre_m": _r(g.luz_libre_m),
                      "altura_libre_m": _r(g.altura_libre_m),
                      "t_losa_superior_m": _r(g.t_losa_superior_m),
                      "t_losa_inferior_m": _r(g.t_losa_inferior_m),
                      "t_pared_m": _r(g.t_pared_m),
                      "ejes_x_m": [_r(x) for x in g.ejes_x_m],
                      "altura_ejes_m": _r(h)},
        "relleno": {"H_relleno_m": _r(H_rel), "e_paquete_m": _r(e.e_paquete_m),
                    "w_EV_kPa": _r(w_ev)},
        "material": {"fc_mpa": _r(mat["fc"]), "fy_mpa": _r(mat["fy"]),
                     "gamma_c_kn_m3": _r(gamma_c),
                     "Ec_mpa": _r(modulo_elasticidad_mpa(mat["fc"], gamma_c))},
        "miembros": miembros,
        "secciones": secciones,
        "casos": {caso: [_carga(c) for c in cargas]
                  for caso, cargas in casos.items()},
        "carga_viva": viva,
        "combinaciones": [{"nombre": c[0], "estado": c[1],
                           "factores": {k: _r(v) for k, v in c[2].items()},
                           "f_ll": _r(c[3]), "reduce_eh": bool(c[4])}
                          for c in combos],
        "reduccion_eh_centro_losa_superior": _r(
            M8._CN.REDUCCION_EMPUJE_3_11_7),
        "armado": armado,
        "winkler": {"ks_kN_m3": list(KS_WINKLER_KN_M3),
                    "ks_central_kN_m3": KS_CENTRAL_KN_M3,
                    "paso_resortes_m": PASO_RESORTES_M,
                    "peso_losa_inferior_kPa": _r(gamma_c * g.t_losa_inferior_m),
                    "agua_sobre_losa_inferior": wa_losa},
    }


def huella(modelo: dict) -> str:
    """SHA-1 del modelo serializado como se escribe."""
    return hashlib.sha1(_texto_modelo(modelo).encode("utf-8")).hexdigest()


def _texto_modelo(modelo: dict) -> str:
    return json.dumps(modelo, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


def ruta_modelo(obra: str) -> Path:
    return FIXTURES / f"modelo_sap2000_{OBRAS[obra]['archivo']}.json"


def escribir_modelos() -> None:
    for obra in OBRAS:
        m = correr_obra(obra).modelo
        ruta_modelo(obra).write_text(_texto_modelo(m), encoding="utf-8",
                                     newline="\n")
        print(f"{ruta_modelo(obra).relative_to(RAIZ)}  sha1 {huella(m)}")


# ---------------------------------------------------------------------------
# 3. Lo que la app dice del cabezal (para GEO5)
# ---------------------------------------------------------------------------

# El cabezal que se lleva a GEO5 es el de SALIDA en las dos obras: es el que
# fija el ancho B de la zapata (el ultimo intento rechazado de la grilla es
# de la salida), y su alero se lleva por la franja del ARRANQUE (0·L), la
# mas alta, como muro en voladizo, que es como la app lo verifica.
EXTREMO_GEO5 = "salida"
MUROS_GEO5 = ("cabezal", "alero")


def _r6(x):
    return None if x is None else float(f"{x:.6g}")


def _muro_para_geo5(*, entorno, est, verifs: dict, sufijo: str, reglas,
                    gamma_relleno: float, intentos, nombre: str) -> dict:
    """Lo que la hoja de GEO5 necesita de UN muro (geometria por metro,
    terreno detras, agua, sobrecarga) y lo que la app dio en la condicion
    estatica (cargas, combinaciones y E1 a E3)."""
    from src.modulos.M9_cabezal.estabilidad_cargas import geometria_del_relleno
    g = entorno.geometria
    rel = geometria_del_relleno(entorno)
    alto = g.H + g.espesor_zapata                 # base de la zapata a corona
    desde_corona = rel["z_rel"] - alto            # superficie del relleno
    h_w = (entorno.cota_freatico - g.cota_desplante
           if entorno.cota_freatico is not None else None)

    def v(cod):
        ver = verifs.get(f"{cod}.{sufijo}")
        return None if ver is None else [_r6(ver.valor_obtenido),
                                         _r6(ver.valor_admisible)]
    combos = {c.nombre: c for c in est.combinaciones}
    cargas = {c.codigo: {"V": _r6(c.V), "H": _r6(c.H), "x": _r6(c.x),
                         "z": _r6(c.z)} for c in est.cargas}
    rechazos = [it for it in intentos if it.extremo == entorno.extremo
                and it.incumplidas]
    return {
        "nombre": nombre, "extremo": entorno.extremo,
        "geometria": {
            "H_pantalla": _r6(g.H), "espesor_zapata": _r6(g.espesor_zapata),
            "alto_total": _r6(alto), "B": _r6(g.B),
            "punta": _r6(g.B - g.exigir_ancho_talon() - g.espesor_base_muro),
            "talon": _r6(g.exigir_ancho_talon()),
            "espesor_corona": _r6(g.espesor_corona),
            "espesor_base_muro": _r6(g.espesor_base_muro),
            "cota_desplante": _r6(g.cota_desplante),
            "cota_coronacion": _r6(g.cota_coronacion),
            "D_f": _r6(entorno.cota_pie - g.cota_desplante)},
        "relleno": {
            "z_rel": _r6(rel["z_rel"]), "subida": _r6(rel["subida"]),
            "h_plano": _r6(rel["h"]), "talud": _r6(rel["talud"]),
            "bajo_la_corona": _r6(-desde_corona),
            # Puntos del terreno detras del muro, desde la arista superior
            # del trasdos de la pantalla (x hacia el relleno, z hacia arriba).
            "puntos": [[0.0, _r6(desde_corona)],
                       [_r6(rel["subida"] * rel["talud"]),
                        _r6(desde_corona + rel["subida"])],
                       [_r6(rel["subida"] * rel["talud"] + 20.0),
                        _r6(desde_corona + rel["subida"])]]},
        "agua": {"sobre_la_base": _r6(h_w),
                 "bajo_la_corona": (_r6(alto - h_w) if h_w is not None
                                    else None)},
        "empuje": {"K_A": _r6(est.K_A), "K_A_contraste": _r6(est.K_A_contraste),
                   "delta": _r6(est.delta_grados), "h": _r6(est.altura_empuje),
                   "h_eq": _r6(est.h_eq), "q_LS": _r6(gamma_relleno * est.h_eq),
                   "metodo": est.metodo_empuje},
        "cargas": cargas,
        "combinaciones": {n: {"N": _r6(c.N), "H": _r6(c.H),
                              "M_est": _r6(c.M_estabilizante),
                              "M_volc": _r6(c.M_volcante),
                              "e": _r6(c.excentricidad)}
                          for n, c in combos.items()},
        "E1_ASD": v("E1-ASD"), "E2_ASD": v("E2-ASD"), "E3_ASD": v("E3-ASD"),
        "E1_LRFD": v("E1-LRFD"), "E2_LRFD": v("E2-LRFD"),
        "E3_LRFD": v("E3-LRFD"),
        "B_rechazado": (None if not rechazos else
                        {"B": _r6(rechazos[-1].B),
                         "incumplidas": list(rechazos[-1].incumplidas)}),
    }


def datos_del_cabezal(ip) -> dict:
    """El cabezal de salida y la franja del arranque de su alero, como los
    ve la app, para la hoja de GEO5 y la comparacion."""
    from src import criterios_adoptados as ca
    from src.modulos import M9_cabezal as M9
    from src.modulos.M9_cabezal.armado import franja_del_arranque_del_alero
    cab = ip.cabezal
    reglas = M9._reglas()
    gamma = M9.peso_especifico_relleno()
    entornos = M9.datos_del_cabezal_del_punto(
        punto=ip.punto_de_calculo, cabezal=cab, geometria=ip.geometria,
        socavacion=ip.socavacion, resultado=ip.resultado)
    ent = next(e for e in entornos if e.extremo == EXTREMO_GEO5)
    verifs = {v.codigo: v for v in cab.verificaciones}
    x = EXTREMO_GEO5[0]
    est_cab = next(e for e in cab.estabilidad
                   if e.extremo == EXTREMO_GEO5
                   and e.condicion.value == "estatico")
    est_alero = next(e for e in cab.estabilidad_aleros
                     if e.extremo == EXTREMO_GEO5
                     and e.condicion.value == "estatico")
    suelo = ent.suelo or {}
    return {
        "bordillo_m": reglas["bordillo_m"], "gamma_relleno": gamma,
        "gamma_saturado": ca.valor("peso_especifico_saturado_relleno_kn_m3"),
        "phi_relleno": ca.valor("phi_relleno_trasdos"),
        "gamma_concreto": ca.valor("peso_especifico_concreto_kn_m3"),
        "drenaje": ca.valor("drenaje_trasdos"),
        "suelo_fundacion": dict(suelo),
        "cota_freatico": _r6(ent.cota_freatico),
        "cabezal": _muro_para_geo5(
            entorno=ent, est=est_cab, verifs=verifs, sufijo=f"est.{x}",
            reglas=reglas, gamma_relleno=gamma,
            intentos=cab.intentos_de_zapata, nombre="cabezal de salida"),
        "alero": _muro_para_geo5(
            entorno=franja_del_arranque_del_alero(ent), est=est_alero,
            verifs=verifs, sufijo=f"est.{x}.alero", reglas=reglas,
            gamma_relleno=gamma, intentos=cab.intentos_de_zapata_aleros,
            nombre="alero del cabezal de salida, franja del arranque (0·L)"),
    }


# ---------------------------------------------------------------------------
# 4. Comparacion y documento
# ---------------------------------------------------------------------------

JUICIO_COINCIDE = "coincide"
JUICIO_EXPLICAR = "difiere, se explica"
JUICIO_DISCREPANCIA = "DISCREPANCIA"
JUICIO_DEFECTO = "DEFECTO DE MODELO"
JUICIO_PENDIENTE = "pendiente de la corrida"

CARAS = (("interior", 1.0), ("exterior", -1.0))


def diferencia(app: float, externo: float) -> float:
    """(externo - app)/|app|; con los dos bajo el umbral, la absoluta
    sobre el umbral (para no juzgar ruido en una cara casi sin carga)."""
    if abs(app) < UMBRAL_ESFUERZO_MINIMO and abs(externo) < UMBRAL_ESFUERZO_MINIMO:
        return (externo - app) / UMBRAL_ESFUERZO_MINIMO
    return (externo - app) / max(abs(app), UMBRAL_ESFUERZO_MINIMO)


def juicio(dif: float) -> str:
    if dentro_de(dif, TOLERANCIA_COINCIDE):
        return JUICIO_COINCIDE
    if dentro_de(dif, TOLERANCIA_EXPLICAR):
        return JUICIO_EXPLICAR
    return JUICIO_DISCREPANCIA


def juicio_mismo_modelo(dif: float) -> str:
    return (JUICIO_COINCIDE if dentro_de(dif, TOLERANCIA_MISMO_MODELO)
            else JUICIO_DEFECTO)


def leer_sap2000() -> dict:
    return json.loads(LECTURAS_SAP2000.read_text(encoding="utf-8"))


def leer_geo5() -> dict:
    return json.loads(LECTURAS_GEO5.read_text(encoding="utf-8"))


def _combos_resistencia(combos: dict, centro_sup: bool) -> List[str]:
    """Las combinaciones de Resistencia I de SAP2000 que valen en una
    seccion: la variante con EH x 0.5 solo en el centro de la losa
    superior, y en su lugar."""
    con_r = {k[:-1] for k, v in combos.items() if v["reducida"]}
    salida = []
    for k, v in combos.items():
        if not v["estado"].startswith("Resistencia"):
            continue
        if v["reducida"]:
            if centro_sup:
                salida.append(k)
        elif not (centro_sup and k in con_r):
            salida.append(k)
    return salida


def _mu_sap(combos: dict, seccion: dict, signo: float) -> float:
    lista = _combos_resistencia(combos, seccion["centro_sup"])
    clave = "M_max" if signo > 0 else "M_min"
    return max(max(0.0, signo * combos[k]["secciones"][seccion["nombre"]][clave])
               for k in lista)


def _vu_sap(combos: dict, seccion: dict) -> float:
    lista = _combos_resistencia(combos, seccion["centro_sup"])
    return max(combos[k]["secciones"][seccion["nombre"]]["V_max"]
               for k in lista)


def _armados(ip) -> dict:
    return {a.clave: a for a in ip.estructural.portico.armados}


def filas_casos(obra: str, sap: dict) -> List[dict]:
    """Modelo igual a la app: por caso, la mayor diferencia en las 12
    secciones (M, |V|, N)."""
    ip = correr_obra(obra).punto
    lect = sap["obras"][obra]["modelos"]["app"]["casos"]
    filas = []
    for caso, esfuerzos in ip.estructural.portico.casos:
        peor = {"M": (0.0, ""), "V": (0.0, ""), "N": (0.0, "")}
        escala = max(max(abs(e.M_kNm_m), abs(e.V_kN_m)) for e in esfuerzos)
        for e in esfuerzos:
            Ms, Vs, Ns = lect[caso][e.seccion]
            for k, a, s in (("M", e.M_kNm_m, Ms), ("V", e.V_kN_m, Vs),
                            ("N", e.N_kN_m, Ns)):
                if abs(s - a) >= peor[k][0]:
                    peor[k] = (abs(s - a), e.seccion)
        rel = max(p[0] for p in peor.values()) / max(escala, UMBRAL_ESFUERZO_MINIMO)
        filas.append({"caso": caso, "escala": escala, "peor": peor,
                      "relativa": rel, "juicio": juicio_mismo_modelo(rel)})
    return filas


def filas_diseno(obra: str, sap: dict) -> List[dict]:
    """Por seccion y cara: M_u de la app (la que arma), del modelo igual y
    de los de Winkler; y V_u. Las diferencias se juzgan con la app corrida
    con los MISMOS patrones de carga viva que SAP2000 (`igual`, el mismo
    modelo); `app` es la cifra con que la app arma, que desde el cierre C5
    recorre mas posiciones y no puede quedar por debajo de SAP2000."""
    co = correr_obra(obra)
    arm = _armados(co.punto)
    arm_igual = _armados(correr_obra(obra, patrones_de_sap2000=True).punto)
    modelos = sap["obras"][obra]["modelos"]
    ks_central = f"winkler_{KS_CENTRAL_KN_M3 / 1000:.0f}"
    filas = []
    for s in co.modelo["secciones"]:
        armados_sec = [arm[f"{s['nombre']}.{c}"] for c, _ in CARAS
                       if f"{s['nombre']}.{c}" in arm]
        V_app = max(sol.V_u for a in armados_sec for sol in a.solicitaciones)
        V_igual = max(sol.V_u for c, _ in CARAS
                      if f"{s['nombre']}.{c}" in arm_igual
                      for sol in arm_igual[f"{s['nombre']}.{c}"].solicitaciones)
        phi_Vc = min(a.V_r for a in armados_sec)
        for cara, signo in CARAS:
            a = arm.get(f"{s['nombre']}.{cara}")
            M_app = a.rige_flexion.M_u if a is not None else 0.0
            a_igual = arm_igual.get(f"{s['nombre']}.{cara}")
            M_igual = a_igual.rige_flexion.M_u if a_igual is not None else 0.0
            M_sap = {k: _mu_sap(v["combinaciones"], s, signo)
                     for k, v in modelos.items()}
            if not (M_app > UMBRAL_ESFUERZO_MINIMO
                    or M_sap["app"] > UMBRAL_ESFUERZO_MINIMO):
                continue
            filas.append({
                "seccion": s["nombre"], "descripcion": s["descripcion"],
                "cara": cara, "magnitud": "M_u", "app": M_app,
                "app_igual": M_igual, "sap_igual": M_sap["app"], "sap_winkler": M_sap[ks_central],
                "rango": (min(M_sap[k] for k in M_sap if k != "app"),
                          max(M_sap[k] for k in M_sap if k != "app"))})
        V_sap = {k: _vu_sap(v["combinaciones"], s) for k, v in modelos.items()}
        filas.append({
            "seccion": s["nombre"], "descripcion": s["descripcion"],
            "cara": "—", "magnitud": "V_u", "app": V_app, "app_igual": V_igual,
            "phi_Vc": phi_Vc,
            "sap_igual": V_sap["app"], "sap_winkler": V_sap[ks_central],
            "rango": (min(V_sap[k] for k in V_sap if k != "app"),
                      max(V_sap[k] for k in V_sap if k != "app"))})
    for f in filas:
        f["dif_igual"] = diferencia(f["app_igual"], f["sap_igual"])
        f["dif_winkler"] = diferencia(f["app_igual"], f["sap_winkler"])
        # La cifra con que la app ARMA frente a la de SAP2000: negativa es
        # la app por encima (del lado seguro).
        f["dif_diseno"] = diferencia(f["app"], f["sap_igual"])
        # Y cuanto la supera, sobre la de SAP2000 (como la cuenta
        # tests/test_cortante_con_signo.py, `V_U_APP_C5`).
        f["sobre_sap"] = ((f["app"] - f["sap_igual"])
                          / max(abs(f["sap_igual"]), UMBRAL_ESFUERZO_MINIMO))
        # Desde el #52 (ficha VE-EST-01, cerrada) la app suma el cortante
        # con signo, como SAP2000: en el modelo igual, M_u y V_u se juzgan
        # con la misma tolerancia de mismo modelo.
        f["juicio_igual"] = juicio_mismo_modelo(f["dif_igual"])
        f["juicio_winkler"] = juicio(f["dif_winkler"])
        f["causa"] = _causa_diseno(f)
    return filas


def _causa_diseno(f: dict) -> str:
    causas = []
    if f["magnitud"] == "V_u":
        causas.append(f"phi V_c = {f['phi_Vc']:.0f} kN/m: V_u es el "
                      f"{max(f['app'], f['sap_igual'], f['sap_winkler']) / f['phi_Vc']:.0%}"
                      " (el mayor de los tres)")
    if f["magnitud"] == "V_u" and not dentro_de(f["dif_igual"],
                                                TOLERANCIA_MISMO_MODELO):
        causas.append(
            "en el mismo modelo la V_u de la app se separa de la de SAP2000 "
            "(las dos suman con signo desde el #52, ficha VE-EST-01): "
            "DEFECTO DE MODELO, la app queda "
            + ("por encima" if f["dif_igual"] < 0 else "por debajo"))
    if not dentro_de(diferencia(f["app"], f["app_igual"]),
                     TOLERANCIA_MISMO_MODELO):
        causas.append(
            f"la app arma con {f['magnitud']} = {f['app']:.1f}, "
            f"{f['sobre_sap']:+.1%} sobre SAP2000: las posiciones de la "
            "carga viva del cierre C5 (todo el recorrido del vehiculo y un "
            "borde de huella en cada seccion de la losa superior), que el "
            "modelo de SAP2000 no lleva; "
            + ("del lado seguro" if f["dif_diseno"] < TOLERANCIA_MISMO_MODELO
               else "DEFECTO: la app queda por debajo de SAP2000"))
    if not dentro_de(f["dif_winkler"], TOLERANCIA_COINCIDE):
        lado = ("la reaccion lineal queda del lado seguro"
                if f["dif_winkler"] < 0 else
                "la reaccion lineal queda por debajo de Winkler")
        causas.append(
            "reaccion del suelo: el modelo igual la toma lineal (rigida) y "
            "Winkler la concentra bajo las paredes; " + lado + " (ficha "
            "VE-EST-02: desde el #56 la app arma con la envolvente)")
    return "; ".join(causas)


def filas_acero(obra: str, sap: dict) -> List[dict]:
    """Por seccion y cara armada: el acero de flexion de la app (por
    resistencia, minimo de flexion y adoptado) y el que diseña SAP2000 con
    AASHTO Concrete 07 en el modelo igual a la app."""
    co = correr_obra(obra)
    arm = _armados(co.punto)
    diseno = sap["obras"][obra]["modelos"]["app"]["diseno"]
    filas = []
    for s in co.modelo["secciones"]:
        for cara, _signo in CARAS:
            a = arm.get(f"{s['nombre']}.{cara}")
            if a is None:
                continue
            As_sap = diseno[s["nombre"]][cara]["As_mm2_m"]
            As_app = max(a.As_resistencia, a.As_minimo_flexion)
            gobierna_res = a.As_resistencia >= a.As_minimo_flexion
            dif = diferencia(As_app, As_sap)
            if gobierna_res or dentro_de(dif, TOLERANCIA_COINCIDE):
                causa = ("manda la resistencia: el mismo bloque de "
                         "compresiones y el mismo phi = 0.90"
                         if gobierna_res else "")
            else:
                causa = ("manda el MINIMO de flexion, que cambia de edicion: "
                         "AASHTO 2007 5.7.3.3.2 (el menor de 1.2 M_cr con "
                         "f_r = 0.37 raiz(f'c) ksi y 1.33 M_u) frente a la 9.a "
                         "ed. 5.6.3.3 (M_cr = gamma_3 gamma_1 f_r S_c con "
                         "f_r = 0.24 raiz(f'c), o 1.33 M_u); "
                         f"1.33 A_s por resistencia = {1.33 * a.As_resistencia:.0f}")
            filas.append({
                "seccion": s["nombre"], "descripcion": s["descripcion"],
                "cara": cara, "d": a.d, "As_res": a.As_resistencia,
                "As_min": a.As_minimo_flexion, "As_app": As_app,
                "As_adoptado": a.As_adoptado,
                "barra": (f"Ø {a.barra.designacion}\" @ "
                          f"{a.barra.espaciamiento:.3f}"
                          if a.barra is not None else "—"),
                "As_sap": As_sap, "combo_sap": diseno[s["nombre"]][cara]["combo"],
                "dif": dif, "juicio": juicio(dif), "causa": causa,
                "Av_s_sap": diseno[s["nombre"]]["Av_s_mm2_m_m"]})
    return filas


# --- GEO5 -------------------------------------------------------------------

CAMPOS_GEO5 = (
    ("FS_vuelco", "FS al vuelco", "E2_ASD", "—"),
    ("FS_deslizamiento", "FS al deslizamiento", "E3_ASD", "—"),
    ("tension_base_kPa", "Tension en la base (sigma = N/(B - 2e))", "E1_ASD", "kPa"),
    ("empuje_activo_horizontal_kN_m",
     "Empuje activo horizontal del suelo (sin la sobrecarga ni el agua; "
     "bajo el freatico, con el peso sumergido)", None,
     "kN/m"),
    ("B_minimo_m", "B minima que cumple en GEO5 (FS >= 1.5), en pasos de "
     "0.10 m de talon", None, "m"),
)


def plantilla_geo5() -> dict:
    """La forma de `corrida_geo5.json`: un bloque por obra y muro, en
    blanco hasta que el autor corra GEO5."""
    vacio = {c[0]: None for c in CAMPOS_GEO5}
    vacio.update({"archivo": None, "notas": ""})
    return {"programa": "GEO5 2026", "modulo": "Muro en voladizo",
            "version": None, "fecha": None, "configuracion": None,
            "obras": {obra: {m: dict(vacio) for m in MUROS_GEO5}
                      for obra in OBRAS}}


def _app_geo5(muro: dict, campo: str) -> Optional[float]:
    if campo == "FS_vuelco":
        return muro["E2_ASD"][0]
    if campo == "FS_deslizamiento":
        return muro["E3_ASD"][0]
    if campo == "tension_base_kPa":
        return muro["E1_ASD"][0]
    if campo == "empuje_activo_horizontal_kN_m":
        return muro["cargas"]["EH.h"]["H"]
    if campo == "B_minimo_m":
        return muro["geometria"]["B"]
    return None


def filas_geo5(obra: str, geo5: dict) -> List[dict]:
    datos = correr_obra(obra).cabezal
    filas = []
    for m in MUROS_GEO5:
        muro = datos[m]
        leido = geo5["obras"].get(obra, {}).get(m, {})
        for campo, rotulo, _cod, unidad in CAMPOS_GEO5:
            app = _app_geo5(muro, campo)
            ext = leido.get(campo)
            if ext is None:
                filas.append({"muro": m, "campo": rotulo, "unidad": unidad,
                              "app": app, "geo5": None, "dif": None,
                              "juicio": JUICIO_PENDIENTE, "causa": ""})
                continue
            dif = diferencia(app, ext)
            if campo == "B_minimo_m":
                j = (JUICIO_COINCIDE if ext <= app + TOL_FRONTERA_DE_BANDA
                     else JUICIO_DISCREPANCIA)
                causa = ("la B de la app cumple en GEO5; " +
                         _gobierna_b(muro) if ext <= app else
                         "GEO5 pide una zapata MAYOR que la de la app")
            else:
                j = juicio(dif)
                causa = ("" if j == JUICIO_COINCIDE
                         else _causa_geo5(campo, muro, leido))
                if leido.get("notas"):
                    causa = "; ".join(x for x in (causa, leido["notas"]) if x)
            filas.append({"muro": m, "campo": rotulo, "unidad": unidad,
                          "app": app, "geo5": ext, "dif": dif, "juicio": j,
                          "causa": causa})
    return filas


def _inclinacion_geo5(leido: dict) -> float:
    """Angulo (grados) con que GEO5 aplica el empuje activo sobre el plano
    virtual vertical por el extremo del talon (sus dos componentes)."""
    f = leido["fuerzas"]
    return math.degrees(math.atan2(f["empuje_activo_V"],
                                   f["empuje_activo_H"]))


def _empuje_total(muro: dict, leido: dict) -> Tuple[float, float]:
    """El empuje activo TOTAL (sin descomponer) de la app y de GEO5."""
    f = leido["fuerzas"]
    app = muro["cargas"]["EH.h"]["H"] / math.cos(
        math.radians(muro["empuje"]["delta"]))
    return app, math.hypot(f["empuje_activo_H"], f["empuje_activo_V"])


def _causa_geo5(campo: str, muro: dict, leido: dict) -> str:
    """Por que GEO5 y la app difieren en `campo`, con las cifras de los dos
    (las fuerzas que GEO5 lista en «Verif. de Equilibrio» y las cargas de la
    combinacion ASD de la app)."""
    if "fuerzas" not in leido:
        return ""
    f = leido["fuerzas"]
    cargas = muro["cargas"]
    delta = muro["empuje"]["delta"]
    ang = _inclinacion_geo5(leido)
    if campo == "empuje_activo_horizontal_kN_m":
        p_app, p_geo5 = _empuje_total(muro, leido)
        return (f"el empuje TOTAL coincide ({p_geo5:.2f} kN/m en GEO5 y "
                f"{p_app:.2f} en la app, {_pct(diferencia(p_app, p_geo5))}); "
                f"GEO5 lo inclina {ang:.1f}° sobre el plano virtual vertical "
                f"y la app delta = {delta:.2f}°, y eso cambia la componente "
                "horizontal")
    if campo in ("FS_vuelco", "FS_deslizamiento"):
        sin = leido["sin_sobrecarga_sobre_el_talon"][campo]
        partes = [
            f"GEO5 cuenta como estabilizante el peso de la sobrecarga sobre "
            f"el talon ({f['sobrecarga_sobre_el_talon_V']:.1f} kN/m) y la app "
            "no (LS_v = 0 en volteo y deslizamiento); sin el, GEO5 da "
            f"{sin:.2f}",
            f"el resto: GEO5 inclina el empuje {ang:.1f}° sobre el plano "
            f"virtual y la app {delta:.2f}° (mas componente vertical, que "
            "estabiliza, y menos horizontal), y la sobrecarga empuja "
            f"{f['sobrecarga_empuje_H']:.1f} kN/m en GEO5, inclinada, y "
            f"{cargas['LS.h']['H']:.1f} en la app, horizontal"]
        if "WA.h" in cargas and not f.get("presion_de_agua_H"):
            partes.append(
                f"la app suma el agua del trasdos ({cargas['WA.h']['H']:.1f} "
                "kN/m) sin el agua de delante, que GEO5 equilibra con el "
                "mismo nivel a los dos lados")
        return "; ".join(partes) + ". La app queda del lado seguro (ficha VE-EST-03)"
    if campo == "tension_base_kPa":
        p = leido.get("portante", {})
        if p.get("M_centro", 0.0) < 0 and p.get("e") == 0.0:
            return ("GEO5 toma e = 0 cuando la resultante cae hacia el talon "
                    f"(M = {p['M_centro']:.2f} kN·m/m) y reparte N/B")
    return ""


def _gobierna_b(muro: dict) -> str:
    r = muro["B_rechazado"]
    if r is None:
        return "la app no rechazo ninguna B de su grilla"
    return (f"en la app la B anterior de la grilla ({r['B']:.2f} m) no "
            f"cumplia {', '.join(r['incumplidas'])}: la B la fija el marco "
            "LRFD (o el sismo), que GEO5 en factores de seguridad no repite")


# --- Formato -------------------------------------------------------------------

def _n(x, cifras: int = 2) -> str:
    if x is None:
        return "—"
    if isinstance(x, str):
        return x
    return f"{x:,.{cifras}f}".replace(",", " ")


def _pct(x: Optional[float]) -> str:
    return "—" if x is None else f"{x * 100:+.1f} %"


def _sap_meta(sap: dict) -> str:
    return (f"SAP2000 {sap['version']} (OAPI, `tests/apoyo/sap2000_portico.py`), "
            f"corrida del {sap['fecha']}; diseño con «{sap['codigo_diseno']}»")


def generar() -> str:
    sap = leer_sap2000()
    geo5 = leer_geo5()
    L: List[str] = []
    A = L.append
    A("# Validación estructural externa: el marco contra SAP2000 y el "
      "cabezal contra GEO5")
    A("")
    A("> **DOCUMENTO GENERADO — no se edita a mano.** Lo escribe `python -m "
      "tests.apoyo.validacion_estructural --escribir` y "
      "`tests/test_validacion_estructural.py` lo regenera y lo compara. Las "
      "cifras de la app salen de la corrida en proceso de cada obra con sus "
      "entradas en `tests/fixtures/validacion_estructural/obra_*`; las de "
      "SAP2000, de `corrida_sap2000.json`, que escribe el conductor por la "
      "OAPI; las de GEO5, de `corrida_geo5.json`, que se llena a mano con lo "
      "que GEO5 imprime al correr la hoja de la sección 5 (GEO5 no tiene "
      "interfaz programable). La diferencia y el juicio los calcula este "
      "generador.")
    A("")
    A("## 1. Qué se valida y qué no")
    A("")
    A("La parte estructural del diseño de las alcantarillas, que es de donde "
      "salen el concreto y el acero del metrado, en dos obras de la "
      "iteración 16:")
    A("")
    A("- **El marco (pórtico cerrado, M8):** los esfuerzos de cada caso de "
      "carga sin factorar, los esfuerzos de diseño de Resistencia I (M_u por "
      "cara y V_u) en las esquinas y los centros de vano, y el acero de "
      "flexión. Contra **SAP2000**, con las mismas cargas y combinaciones "
      "que la app (exportadas de la app, no reescritas), en dos modelos: el "
      "**igual al de la app** (comprueba el análisis) y el **pórtico sobre "
      "resortes de Winkler** (mide la hipótesis de la reacción lineal del "
      "suelo, que la app adopta del ejemplo de MnDOT §12.5).")
    A("- **El cabezal con aleros y su zapata (M9):** factores de seguridad "
      "al vuelco y al deslizamiento, tensión en la base, empuje activo y la "
      "zapata B, contra **GEO5** (Muro en voladizo), en el cabezal de salida "
      "(el que fija B en las dos obras) y en la franja del arranque de su "
      "alero.")
    A("")
    A("No se valida: la hidráulica (ver `docs/validacion_hy8.md`), la carga "
      "viva enterrada (la app la exporta ya distribuida: SAP2000 la recibe, "
      "no la calcula), la condición sísmica del cabezal, la estabilidad "
      "global (E4 y E5, diferidas al expediente) ni la fisuración.")
    A("")
    A("**Tolerancias (criterio del proyecto, no normativo).** Mismo modelo: "
      f"{TOLERANCIA_MISMO_MODELO:.1%} (resuelve el mismo sistema lineal; más "
      "es un defecto de modelo o de signo). Modelo o método distinto: las "
      f"bandas de la validación con HY-8, hasta {TOLERANCIA_COINCIDE:.0%} "
      f"«coincide», de {TOLERANCIA_COINCIDE:.0%} a {TOLERANCIA_EXPLICAR:.0%} "
      "«difiere, se explica» y más de "
      f"{TOLERANCIA_EXPLICAR:.0%} «DISCREPANCIA», que pide su causa. Una "
      "diferencia que revela un error o un exceso de conservadurismo de la "
      "app va como ficha a `docs/decisiones_diferidas.md`, sin cambiar el "
      "cálculo. Bajo "
      f"{UMBRAL_ESFUERZO_MINIMO:g} kN·m/m o kN/m se juzga la diferencia "
      "absoluta.")
    A("")
    A("## 2. Las dos obras")
    A("")
    A("| Obra | Sección | Canto t | Relleno sobre la losa | Paquete | "
      "Origen de las entradas |")
    A("|---|---|---|---|---|---|")
    for obra, info in OBRAS.items():
        m = correr_obra(obra).modelo
        A(f"| {obra} | marco {m['seccion']} | "
          f"{m['geometria']['t_losa_superior_m']:.2f} m | "
          f"{m['relleno']['H_relleno_m']:.3f} m | "
          f"{m['relleno']['e_paquete_m']:.3f} m | {info['origen']} |")
    A("")
    A("La corrida de cada obra en proceso reproduce el informe de la "
      "iteración 16 (pórtico, cabezal y metrado idénticos). En D1 el nivel "
      "freático pasa el eje de la losa inferior: la app suma el agua "
      "exterior (caso WA_ext), y SAP2000 la recibe igual.")
    A("")
    # --- 3. SAP2000 ---------------------------------------------------------
    A("## 3. SAP2000: los modelos")
    A("")
    A(f"{_sap_meta(sap)}. Unidades kN y m; un metro de marco.")
    A("")
    A("- **Modelo igual a la app** («app»): pórtico plano de ejes, las mismas "
      "barras (de i a j como en la app), articulación en el nudo inferior "
      "izquierdo y rodillo en el derecho, la reacción lineal del suelo "
      "aplicada como carga en la losa inferior (la arma la app en cada caso), "
      "sin deformación por cortante (área de cortante × 1000) y sin zonas "
      "rígidas. Cada caso de la app es un patrón; cada posición de cada "
      "vehículo, otro (25 por vehículo), con su envolvente y un patrón NULO "
      "para que la carga viva pueda no estar, como en la app.")
    A("- **Modelos de Winkler** («winkler_ks»): el mismo pórtico sobre "
      "resortes verticales cada ~"
      f"{PASO_RESORTES_M:.2f} m bajo la losa inferior, con ks = "
      + ", ".join(f"{k / 1000:.0f}" for k in KS_WINKLER_KN_M3)
      + " MN/m³ (Bowles, Tabla 9-1: arena medianamente densa 9.6 a 80, densa "
      "64 a 128; se juzga con "
      f"{KS_CENTRAL_KN_M3 / 1000:.0f}), la deformación por cortante de SAP2000 "
      "y sin la reacción aplicada: la losa inferior lleva su peso y el agua "
      "interior, y el suelo responde. La app no usa ningún módulo de "
      "reacción: no lo hay en su catálogo.")
    A("- **Combinaciones:** las de la app (C12.11.2.1: Resistencia I y "
      "Servicio I) como combinaciones lineales de SAP2000; las que reducen el "
      "EH al 50 % en el positivo de la losa superior (3.11.7) van duplicadas "
      "con EH × 0.5, y esa variante solo se lee en el centro de la losa "
      "superior, como en la app.")
    A("- **Acero:** SAP2000 diseña cada barra como viga de 1 m de ancho con "
      "«AASHTO Concrete 07» (la edición de AASHTO LRFD que trae; la app usa "
      "la 9.a, 2020), con el recubrimiento al centro de las barras igual a "
      "h − d de la app en cada sección.")
    A("")
    for obra in OBRAS:
        A(f"Modelo de {obra}: `{ruta_modelo(obra).relative_to(RAIZ).as_posix()}`"
          f" (huella `{sap['obras'][obra]['modelo_sha1'][:12]}`); modelos de "
          f"SAP2000 en `tests/fixtures/validacion_estructural/sap2000/"
          f"{OBRAS[obra]['archivo']}_*.sdb`.")
        A("")
    A("## 4. SAP2000: resultados")
    A("")
    for k, obra in enumerate(OBRAS, start=1):
        A(f"### 4.{k} {obra}")
        A("")
        A("**Casos sin factorar, modelo igual a la app.** La mayor diferencia "
          "en las 12 secciones de diseño, contra el mayor esfuerzo del caso.")
        A("")
        A("| Caso | Mayor esfuerzo del caso | máx. ΔM (kN·m/m) | máx. Δ|V| "
          "(kN/m) | máx. ΔN (kN/m) | Relativa | Juicio |")
        A("|---|---|---|---|---|---|---|")
        for f in filas_casos(obra, sap):
            p = f["peor"]
            A(f"| {f['caso']} | {_n(f['escala'])} | {p['M'][0]:.1e} | "
              f"{p['V'][0]:.1e} | {p['N'][0]:.1e} | {f['relativa']:.1e} | "
              f"{f['juicio']} |")
        A("")
        A("**Esfuerzos de diseño, Resistencia I** (la envolvente de las cinco "
          "combinaciones; M_u en la cara que tracciona, V_u en la sección). "
          "«Winkler» es ks = "
          f"{KS_CENTRAL_KN_M3 / 1000:.0f} MN/m³, y el rango, el de ks = "
          f"{KS_WINKLER_KN_M3[0] / 1000:.0f} a {KS_WINKLER_KN_M3[-1] / 1000:.0f}. "
          "«App» es la app con los mismos patrones de carga viva que corrió "
          "SAP2000 (el modelo igual, contra el que se juzga); donde la cifra "
          "con que la app arma es otra, va entre paréntesis («arma con»): "
          "desde el cierre C5 la carga viva recorre más posiciones.")
        A("")
        A("| Sección | Cara | | App | SAP2000 igual | Dif. | Juicio | "
          "SAP2000 Winkler | Dif. | Juicio | Rango Winkler | Causa |")
        A("|---|---|---|---|---|---|---|---|---|---|---|---|")
        for f in filas_diseno(obra, sap):
            unidad = "kN·m/m" if f["magnitud"] == "M_u" else "kN/m"
            app = _n(f["app_igual"])
            if not dentro_de(diferencia(f["app"], f["app_igual"]),
                             TOLERANCIA_MISMO_MODELO):
                app += f" (arma con {_n(f['app'])})"
            A(f"| {f['descripcion']} | {f['cara']} | {f['magnitud']} "
              f"({unidad}) | {app} | {_n(f['sap_igual'])} | "
              f"{_pct(f['dif_igual'])} | {f['juicio_igual']} | "
              f"{_n(f['sap_winkler'])} | {_pct(f['dif_winkler'])} | "
              f"{f['juicio_winkler']} | {_n(f['rango'][0])} a "
              f"{_n(f['rango'][1])} | {f['causa']} |")
        A("")
        A("**Acero de flexión** (mm²/m). «App» es el que exige la flexión: "
          "el mayor del de resistencia y del mínimo de flexión (5.6.3.3); el "
          "adoptado sale además de los mínimos constructivos y de la barra. "
          "SAP2000: «AASHTO Concrete 07» sobre el modelo igual a la app.")
        A("")
        A("| Sección | Cara | d (m) | A_s resistencia | A_s mínimo flexión "
          "| App | SAP2000 | Combinación | Dif. | Juicio | Adoptado (barra) | "
          "Causa |")
        A("|---|---|---|---|---|---|---|---|---|---|---|---|")
        for f in filas_acero(obra, sap):
            A(f"| {f['descripcion']} | {f['cara']} | {f['d']:.4f} | "
              f"{_n(f['As_res'], 0)} | {_n(f['As_min'], 0)} | "
              f"{_n(f['As_app'], 0)} | {_n(f['As_sap'], 0)} | "
              f"{f['combo_sap']} | {_pct(f['dif'])} | {f['juicio']} | "
              f"{_n(f['As_adoptado'], 0)} ({f['barra']}) | {f['causa']} |")
        A("")
        av = sorted({round(f["Av_s_sap"]) for f in filas_acero(obra, sap)
                     if f["Av_s_sap"] > 0})
        if av:
            A(f"SAP2000 pide estribos (A_v/s = {', '.join(map(str, av))} "
              "mm²/m por metro) en las secciones de borde de las losas: es el "
              "**mínimo de estribos de una viga** (AASHTO 2007 5.8.2.4, 0.0316 "
              "raíz(f'c) b_v s/f_y), que la norma no exige en losas ni "
              "alcantarillas de cajón (la app verifica el cortante con V_c, "
              "sin estribos, 5.12.7.3 y 5.7). No es una diferencia de "
              "resultado sino de tipo de elemento.")
            A("")
    A("### 4.3 Juicio del pórtico")
    A("")
    todas = {o: (filas_casos(o, sap), filas_diseno(o, sap),
                 filas_acero(o, sap)) for o in OBRAS}
    defectos = [(o, f["caso"]) for o, (c, _d, _a) in todas.items() for f in c
                if f["juicio"] != JUICIO_COINCIDE]
    A("- **El análisis de la app es correcto.** "
      + ("En los dos marcos, cada caso sin factorar coincide con SAP2000 en "
         "el modelo igual (diferencia máxima "
         + f"{max(f['relativa'] for c, _d, _a in todas.values() for f in c):.1e}"
         " del mayor esfuerzo del caso), y los M_u de Resistencia I, también "
         "(0.0 %)." if not defectos else
         "DEFECTO: " + ", ".join(f"{o} {c}" for o, c in defectos)))
    vs = [f for _c, d, _a in todas.values() for f in d
          if f["magnitud"] == "V_u"
          and not dentro_de(f["dif_igual"], TOLERANCIA_MISMO_MODELO)]
    vu = [f for _c, d, _a in todas.values() for f in d
          if f["magnitud"] == "V_u"]
    if not vs:
        A("- **El cortante de la app coincide con SAP2000.** Desde el #52 la "
          "app suma el cortante de cada combinación con signo (AASHTO 1.3.2.1, "
          "`M8._esfuerzos_con_signo`), como SAP2000: en el modelo igual las "
          f"{len(vu)} V_u de diseño coinciden (diferencia máxima "
          f"{max(abs(f['dif_igual']) for f in vu):.1e}). Antes la app sumaba "
          "el |V| de cada caso y quedaba por encima, hasta 46 % en el centro "
          "de las paredes: ficha VE-EST-01, cerrada.")
    else:
        peor = max(vs, key=lambda f: abs(f["dif_igual"]))
        A("- **DEFECTO: el cortante de la app se separa del de SAP2000 en el "
          f"modelo igual** en {len(vs)} secciones, hasta "
          f"{abs(peor['dif_igual']):.1%} ({peor['descripcion']}). Las dos "
          "suman con signo desde el #52 (ficha VE-EST-01): la diferencia es "
          "un defecto de modelo y pide causa.")
    mas = [(o, f) for o, (_c, d, _a) in todas.items() for f in d
           if not dentro_de(diferencia(f["app"], f["app_igual"]),
                            TOLERANCIA_MISMO_MODELO)]
    bajo = [(o, f) for o, (_c, d, _a) in todas.items() for f in d
            if f["dif_diseno"] > TOLERANCIA_MISMO_MODELO]
    if bajo:
        A("- **DEFECTO: la app arma por debajo de SAP2000** en "
          + ", ".join(f"{o} {f['descripcion']} ({f['magnitud']}, "
                      f"{f['sobre_sap']:+.1%})" for o, f in bajo) + ".")
    elif mas:
        peor_o, peor = max(mas, key=lambda of: of[1]["sobre_sap"])
        A("- **Con la carga viva del cierre C5 la app arma por encima de "
          "SAP2000, nunca por debajo.** Desde C5 la app mueve cada vehículo "
          "por todo su recorrido (el eje trasero solo sobre la losa, las "
          "huellas entrando y saliendo por los bordes) y pone un borde de "
          "huella en cada sección de la losa superior "
          "(`M8.posiciones_de_la_carga_viva`); SAP2000 corrió la rejilla de "
          "antes (L·k/n, que la nueva contiene). En "
          f"{len(mas)} cifras la de diseño sube, hasta "
          f"{peor['sobre_sap']:+.1%} ({peor_o}, {peor['descripcion']}, "
          f"{peor['magnitud']}); con los mismos patrones la app coincide con "
          "SAP2000 (columna «App»). Repetir SAP2000 con las posiciones "
          "nuevas queda pendiente; el contraste sigue del lado seguro.")
    w = [f for _c, d, _a in todas.values() for f in d if f["magnitud"] == "M_u"]
    abajo = [f for f in w if f["dif_winkler"] < -TOLERANCIA_COINCIDE]
    arriba = [f for f in w if f["dif_winkler"] > TOLERANCIA_COINCIDE]
    A("- **La reacción lineal frente a Winkler (ks = "
      f"{KS_CENTRAL_KN_M3 / 1000:.0f} MN/m³).** "
      + (f"La reacción lineal queda del lado seguro en {len(abajo)} M_u (hasta "
         f"{-min(f['dif_winkler'] for f in abajo):.0%}, en la losa inferior "
         "y el pie de las paredes de D1, donde los resortes concentran la "
         "reacción bajo las paredes)" if abajo else "Sin diferencias del "
         "lado seguro fuera de la banda")
      + (f"; por debajo en {len(arriba)} (hasta "
         f"+{max(f['dif_winkler'] for f in arriba):.0%})" if arriba else
         "; ningún M_u de Winkler supera al de la reacción lineal en más de "
         f"{TOLERANCIA_COINCIDE:.0%}")
      + ". Con ks = "
      f"{KS_WINKLER_KN_M3[-1] / 1000:.0f} MN/m³ (suelo denso) el efecto crece "
      "(ver el rango). Donde Winkler da más que la reacción lineal, el acero "
      "de esa cara lo fija el mínimo, con holgura. Desde el #56 la app ya no "
      "arma solo con la reacción lineal: el valor de archivo de "
      "`reaccion_suelo_portico` es la envolvente de la reacción lineal y de "
      "los resortes con el k bajo y el k alto (`M8.ApoyoWinkler`, contrastado "
      "con estas mismas corridas de SAP2000 en "
      "`tests/test_winkler_portico.py`); la comparación de arriba fija la "
      "reacción lineal para tener el modelo igual: ficha VE-EST-02, cerrada.")
    malos = [f for _c, _d, a in todas.values() for f in a
             if f["juicio"] == JUICIO_DISCREPANCIA]
    A("- **El acero.** Donde manda la resistencia, SAP2000 da el mismo acero "
      "que la app (el bloque rectangular y phi = 0.90 son iguales en las dos "
      "ediciones). Donde manda el mínimo de flexión, difiere por la regla "
      "del mínimo de cada edición de AASHTO, no por el análisis"
      + (f"; {len(malos)} filas pasan del {TOLERANCIA_EXPLICAR:.0%} por esa "
         "causa." if malos else "."))
    A("")
    # --- 5. GEO5 -----------------------------------------------------------
    A("## 5. GEO5: hoja de entrada paso a paso")
    A("")
    A("GEO5 no tiene interfaz programable: la corrida se hace en pantalla con "
      "esta hoja, y lo que GEO5 imprime se registra en "
      "`tests/fixtures/validacion_estructural/corrida_geo5.json` (versión, "
      "fecha y, por obra y muro, los campos de la sección 6). Los archivos "
      "de GEO5 se guardan en `tests/fixtures/validacion_estructural/geo5/` "
      "con el nombre indicado. Todo es por metro de muro.")
    A("")
    A("**Lo común a las cuatro corridas** (programa «Muro en voladizo» de "
      "GEO5 2026):")
    A("")
    d0 = correr_obra(next(iter(OBRAS))).cabezal
    A("1. **Configuración** → «Estándar – Factores de seguridad». Presión "
      "activa: **Coulomb**. FS al vuelco 1.50, al deslizamiento 1.50. Sin "
      "reducción del empuje. Si pregunta por la cuña de tierra sobre el "
      "talón, **vertical** (la app pone el plano de empuje vertical por el "
      "extremo del talón, AASHTO C3.11.5.3).")
    A(f"2. **Material** → concreto con peso unitario **{d0['gamma_concreto']:.2f} "
      "kN/m³** (el de la app; f'c = 35 MPa).")
    A(f"3. **Suelos** → dos suelos. *Relleno*: φ = {d0['phi_relleno']:.0f}°, "
      f"c = 0, γ = {d0['gamma_relleno']:.1f} kN/m³, γ_sat = "
      f"{d0['gamma_saturado']:.1f} kN/m³, ángulo de fricción estructura–suelo "
      "δ = 22.78°. *Fundación*: φ = 34°, c = 0, γ = 21.0 kN/m³, γ_sat = 22.0 "
      "kN/m³ (el `suelo_fundacion` de los datos externos de cada obra), "
      "fricción base–suelo con tan φ = tan 34° (la app desliza con "
      "N tan φ_f y sin pasivo).")
    A("4. **Perfil y Asignar** → el relleno detrás del muro y la fundación "
      "bajo la zapata (interfaz en la base de la zapata).")
    A("5. **Resistencia frontal** → **no considerar** (la app no cuenta el "
      "pasivo delante de la punta).")
    A("6. **Sobrecarga** → franja **variable** sobre la superficie del "
      "terreno, desde x = 0 y de 30 m de largo (toda la superficie), con la "
      "q de cada corrida (q = γ h_eq, la sobrecarga viva de la app, "
      "3.11.6.4).")
    A("7. **Verificación** (vuelco y deslizamiento) y **Capacidad portante** "
      "(anotar la tensión en la base y la excentricidad). En «Fuerzas que "
      "actúan» anotar la componente **horizontal** del empuje activo del "
      "relleno.")
    A("8. **B mínima**: con todo lo demás igual, acortar el **talón** de 0.10 "
      "en 0.10 m y volver a verificar; anotar la menor B con la que GEO5 "
      "aún dice que cumple (FS ≥ 1.5 y tensión ≤ la admisible de la app).")
    A("")
    hoja = 0
    for obra in OBRAS:
        datos = correr_obra(obra).cabezal
        for m in MUROS_GEO5:
            hoja += 1
            muro = datos[m]
            g, r, ag, e = (muro["geometria"], muro["relleno"], muro["agua"],
                           muro["empuje"])
            archivo = f"{OBRAS[obra]['archivo']}_{m}"
            A(f"### 5.{hoja} {obra}: {muro['nombre']} (archivo `{archivo}`)")
            A("")
            A("| Dato | Valor | De dónde sale en la app |")
            A("|---|---|---|")
            A(f"| Altura de la pantalla sobre la zapata | {g['H_pantalla']:.3f} m | "
              "coronación − desplante − espesor de zapata |")
            A(f"| Espesor de la pantalla (corona = base, trasdós vertical) | "
              f"{g['espesor_corona']:.3f} m | regla `espesor_pantalla_voladizo_m` |")
            A(f"| Espesor de la zapata | {g['espesor_zapata']:.3f} m | "
              "H_c / 10 |")
            A(f"| Punta (delante de la pantalla) | {max(g['punta'], 0.0):.3f} m | "
              "B − talón − pantalla"
              + (" (muro en L: si GEO5 no admite punta nula, 0.01 m)"
                 if g["punta"] < 1e-6 else "") + " |")
            A(f"| Talón (detrás de la pantalla) | {g['talon']:.3f} m | |")
            A(f"| **B** | **{g['B']:.3f} m** | dimensionada por estabilidad |")
            A(f"| Profundidad de la base bajo el terreno delante | {g['D_f']:.3f} m "
              "| terreno del pie (losa de entrega) − desplante |")
            A(f"| Terreno detrás (puntos desde la arista superior del trasdós; "
              f"x hacia el relleno, z arriba) | "
              + "; ".join(f"({p[0]:.3f}, {p[1]:.3f})" for p in r["puntos"])
              + f" | el relleno queda {r['bajo_la_corona']:.2f} m bajo la "
              f"corona (bordillo), sube con el talud 1:{r['talud']:.1f} "
              f"{r['subida']:.3f} m hasta la plataforma |")
            if ag["sobre_la_base"] is not None and ag["sobre_la_base"] > 0:
                A(f"| Nivel freático, detrás y delante | {ag['sobre_la_base']:.3f} m "
                  f"sobre la base ({ag['bajo_la_corona']:.3f} m bajo la corona) "
                  "| cota_terreno − NF_profundidad_m; trasdós drenado: el "
                  "freático natural a los dos lados |")
            else:
                A(f"| Nivel freático | bajo la base ({-ag['sobre_la_base']:.3f} m) "
                  "→ sin agua | cota_terreno − NF_profundidad_m |")
            A(f"| Sobrecarga q | {e['q_LS']:.2f} kPa | γ h_eq = "
              f"{d0['gamma_relleno']:.1f} × {e['h_eq']:.3f} |")
            A("")
            A(f"La app, con el mismo muro: K_A = {e['K_A']:.4f} por la cuña de "
              f"Culmann sobre la superficie real (Coulomb con la pendiente "
              f"equivalente daría {e['K_A_contraste']:.4f}), plano de empuje "
              f"de {e['h']:.3f} m, δ = {e['delta']:.2f}°. FS al vuelco "
              f"{muro['E2_ASD'][0]:.3f}, al deslizamiento "
              f"{muro['E3_ASD'][0]:.3f}, tensión {muro['E1_ASD'][0]:.2f} kPa "
              f"(admisible {muro['E1_ASD'][1]:.2f}).")
            A("")
    # --- 6. Comparacion GEO5 ---------------------------------------------------
    A("## 6. GEO5: comparación")
    A("")
    registrada = geo5.get("fecha") is not None
    if registrada:
        A(f"Corrida de {geo5['programa']} ({geo5['modulo']}), versión "
          f"{geo5['version']}, del {geo5['fecha']}; configuración: "
          f"{geo5['configuracion']}.")
    else:
        A("**La corrida de GEO5 no está registrada todavía** "
          "(`corrida_geo5.json` en blanco). Las cifras de la app quedan "
          "abajo; la diferencia y el juicio salen solos al registrar la "
          "corrida y regenerar este documento.")
    A("")
    A("| Obra | Muro | Magnitud | App | GEO5 | Dif. | Juicio | Causa |")
    A("|---|---|---|---|---|---|---|---|")
    for obra in OBRAS:
        for f in filas_geo5(obra, geo5):
            cif = 3 if f["unidad"] in ("—", "m") else 2
            A(f"| {obra} | {f['muro']} | {f['campo']}"
              + (f" ({f['unidad']})" if f["unidad"] != "—" else "")
              + f" | {_n(f['app'], cif)} | {_n(f['geo5'], cif)} | "
              f"{_pct(f['dif'])} | {f['juicio']} | {f['causa']} |")
    A("")
    if registrada:
        A("**Los FS, desarmados.** GEO5 lista las fuerzas que entran en su "
          "verificación; con ellas se separa lo que cambia el FS. El análisis "
          "[2] de cada archivo es el mismo muro con la sobrecarga sobre el "
          "talón con coeficiente 0, que es lo que la app hace en volteo y "
          "deslizamiento (`LS_v = 0`).")
        A("")
        A("| Obra | Muro | FS vuelco app | GEO5 | GEO5 sin LS sobre el talón "
          "| FS desliz. app | GEO5 | GEO5 sin LS sobre el talón "
          "| Empuje total app / GEO5 (kN/m) | Inclinación app / GEO5 "
          "| Sobrecarga, empuje H app / GEO5 (kN/m) |")
        A("|---|---|---|---|---|---|---|---|---|---|---|")
        for obra in OBRAS:
            datos = correr_obra(obra).cabezal
            for m in MUROS_GEO5:
                muro, leido = datos[m], geo5["obras"][obra][m]
                sin = leido["sin_sobrecarga_sobre_el_talon"]
                p_app, p_geo5 = _empuje_total(muro, leido)
                A(f"| {obra} | {m} | {muro['E2_ASD'][0]:.2f} | "
                  f"{leido['FS_vuelco']:.2f} | {sin['FS_vuelco']:.2f} | "
                  f"{muro['E3_ASD'][0]:.2f} | {leido['FS_deslizamiento']:.2f} "
                  f"| {sin['FS_deslizamiento']:.2f} | {p_app:.2f} / "
                  f"{p_geo5:.2f} | {muro['empuje']['delta']:.2f}° / "
                  f"{_inclinacion_geo5(leido):.1f}° | "
                  f"{muro['cargas']['LS.h']['H']:.2f} / "
                  f"{leido['fuerzas']['sobrecarga_empuje_H']:.2f} |")
        A("")
        A("Lo que se lee en la tabla:")
        A("")
        A("- **La tensión en la base coincide** en los cuatro muros (±3 %) y "
          "el **empuje total también** (≤ 2 %): el suelo, la geometría y la "
          "cuña de la app son los de GEO5.")
        A("- **Los FS de GEO5 son mayores, y ninguno es menor que el de la "
          "app.** La mayor parte viene de tres decisiones de la app, todas "
          "del lado seguro: (1) no cuenta el peso de la sobrecarga sobre el "
          "talón en volteo y deslizamiento (AASHTO C11.5.6: la sobrecarga "
          "viva sobre el talón no estabiliza); (2) aplica el empuje sobre el "
          "plano virtual con delta = 22.78° (el de la cara del muro), donde "
          "GEO5 usa unos 32°, más componente vertical que estabiliza; y (3) "
          "lleva la sobrecarga como empuje horizontal uniforme K_A·q·h en "
          "toda la altura del plano, sin componente vertical. En D1 se suma "
          "(4): la app empuja con el agua del trasdós sin restar la de "
          "delante, que GEO5 anula con el mismo nivel a los dos lados.")
        A("- **La B mínima de GEO5 es menor que la de la app en los cuatro "
          "muros**: la B de la app cumple en GEO5. La diferencia es la "
          "esperada: GEO5 juzga el estado estático en ASD y la app fija B "
          "con LRFD y con sismo (lista de abajo). Ninguna corrida obliga a "
          "cambiar el cálculo; las decisiones (1) a (4) quedan en la ficha "
          "VE-EST-03.")
        A("")
    A("**Lo que fija la zapata B en la app** (la B anterior de su grilla, "
      "rechazada):")
    A("")
    for obra in OBRAS:
        for m in MUROS_GEO5:
            A(f"- {obra}, {m}: {_gobierna_b(correr_obra(obra).cabezal[m])}.")
    A("")
    A("GEO5 en factores de seguridad juzga el estado estático en ASD; la app "
      "decide con LRFD (y con sismo) y da los FS de ASD como información "
      "(`marco_estabilidad_cabezal` = «lrfd_rige_asd_informa»). Por eso la "
      "B mínima de GEO5 no tiene por qué igualar la de la app: lo que se "
      "juzga es que la B de la app **cumpla** en GEO5.")
    A("")
    A("## 7. Fichas en `docs/decisiones_diferidas.md`")
    A("")
    A("- **VE-EST-01** (cerrada, #52): el cortante del pórtico se suma con "
      "signo y coincide con SAP2000.")
    A("- **VE-EST-02** (cerrada, #56): la losa inferior sobre resortes de "
      "Winkler, y el armado con la envolvente de los dos apoyos.")
    A("- **VE-EST-03** (diferida): la estabilidad del cabezal en ASD queda por "
      "debajo de GEO5 (sobrecarga sobre el talón, inclinación del empuje, "
      "empuje de la sobrecarga y agua de delante). El análisis [3] de GEO5 "
      "con los supuestos de la app se hará después de la corrida definitiva.")
    A("")
    A("## 8. Cómo se regenera")
    A("")
    A("1. `python -m tests.apoyo.validacion_estructural --modelos` (si la app "
      "cambia: el test lo pide al ver otra huella).")
    A("2. `py -3.14 -m tests.apoyo.sap2000_portico` con SAP2000 24 instalado "
      "(se conecta a la instancia abierta o arranca una).")
    A("3. Llenar `corrida_geo5.json` con la corrida de GEO5 (sección 5).")
    A("4. `python -m tests.apoyo.validacion_estructural --escribir`.")
    return "\n".join(L) + "\n"


def escribir_plantilla_geo5() -> None:
    if LECTURAS_GEO5.exists():
        return
    LECTURAS_GEO5.write_text(json.dumps(plantilla_geo5(), ensure_ascii=False,
                                        indent=1) + "\n", encoding="utf-8",
                             newline="\n")


def main(argv: Optional[Sequence[str]] = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--modelos" in argv:
        escribir_modelos()
        escribir_plantilla_geo5()
        return 0
    if "--escribir" in argv:
        texto = generar()
        DOCUMENTO.write_text(texto, encoding="utf-8", newline="\n")
        print(f"escrito {DOCUMENTO.relative_to(RAIZ)}")
        return 0
    print(generar())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
