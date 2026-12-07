"""
tests/apoyo/validacion_portico_3d.py
====================================
EL PORTICO 2D DE LA APP CONTRA UN MODELO 3D DE CASCARAS (SAP2000), en las
dos obras de la validacion estructural (1+100, marco de 2.00 x 0.90 m, y D1,
marco de 4.00 x 3.25 m). Responde a la critica de que «el portico se analiza
en 2D»: el analisis por franja es el metodo de AASHTO LRFD para el cajon
(C4.6.2.10.2: «Box culverts are normally analyzed as two-dimensional frames.
Equivalent strip widths are used to simplify the analysis of the
three-dimensional response to live loads»), y aqui se mide cuanto se aparta
de la respuesta 3D y hacia que lado. Sigue la logica de la validacion
estructural (`tests/apoyo/validacion_estructural.py`): corrida externa
documentada, lecturas guardadas en `tests/fixtures/`, diferencia y juicio, y
un documento GENERADO (`docs/validacion_portico_3d.md`) que
`tests/test_validacion_portico_3d.py` regenera y compara.

Regenerar::

    python -m tests.apoyo.validacion_portico_3d --modelos    # los modelos 3D
    py -3.14 -m tests.apoyo.sap2000_portico_3d               # SAP2000 por la OAPI
    python -m tests.apoyo.validacion_portico_3d --escribir   # el documento

DE DONDE SALE CADA CIFRA
------------------------
* LA APP: la corrida en proceso (`servicio.correr`) de cada obra con las
  entradas de la validacion estructural (`tests/fixtures/
  validacion_estructural/obra_*`) y SUS criterios (el valor de archivo de
  'reaccion_suelo_portico' es la envolvente de la reaccion lineal y de los
  resortes del k bajo y del k alto). El «2D de la app» es el portico de la
  app tal como diseña (`M8.analizar_portico` y `M8.combinaciones_del_portico`
  del codigo que corre: si la app cambia las posiciones de la carga viva o
  las combinaciones, el documento cambia y el test lo pide regenerar).
* EL «2D CON EL MISMO BARRIDO»: el mismo portico de la app (`M8.
  _ModeloPortico`, `M8._carga_viva_en`) con las MISMAS posiciones de los
  vehiculos que el 3D (todo el recorrido y un borde de huella en cada
  seccion de la losa superior). Aisla el efecto 3D del de las posiciones.
* EL MODELO 3D (`modelo_3d_<obra>.json`): la geometria del portico de la app
  extruida a la longitud del conducto de la app, los casos permanentes de
  la app sobre resortes (`M8._casos_de_carga(winkler=True)`), los k de la
  app (`M8.apoyos_del_portico`) y la carga viva rueda por rueda: cada rueda
  del HL-93 como su huella (neumatico + LLDF H en cada sentido, AASHTO
  3.6.1.2.6a) con el IM y el m de la app. El conductor
  (`tests/apoyo/sap2000_portico_3d.py`) lo arma en SAP2000 y escribe las
  lecturas en `corrida_sap2000_3d.json`; el modelo lleva su huella y el test
  exige que siga siendo el de la app.

Lo que este modulo NO hace: no corrige el motor ni la tolerancia para que
un caso entre, y no escribe en `src/`.
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from tests.apoyo import sap2000_portico_3d as SAP3D
from tests.apoyo import validacion_estructural as VE

RAIZ = Path(__file__).resolve().parents[2]
DOCUMENTO = RAIZ / "docs" / "validacion_portico_3d.md"
FIXTURES = RAIZ / "tests" / "fixtures" / "validacion_portico_3d"
LECTURAS = SAP3D.SALIDA

OBRAS = VE.OBRAS

# --- La malla de cascaras: lado objetivo de los elementos, m, en el plano
# del portico y a lo largo del conducto (criterio de la validacion). La
# huella de una rueda mide 1.9 x 1.6 m en 1+100 y 3.0 x 2.8 m en D1: queda
# cubierta por 16 a 20 elementos en cada sentido.
MALLA_M = {"1+100": 0.10, "D1": 0.20}

# --- Los grupos de posiciones de la carga viva (a lo largo del conducto) ---
CENTRO = "centro"
ESCUADRA = "escuadra"
PLATAFORMA = "plataforma"
EXTREMO = "extremo"
DOS_CARRILES = "dos_carriles"
LETRA = {CENTRO: "C", ESCUADRA: "E", PLATAFORMA: "P", EXTREMO: "X",
         DOS_CARRILES: "D"}
# En D1 la rueda mas cercana al extremo que la plataforma permite queda a
# mas de 9 m de el: el grupo «plataforma» seria el del centro. En 1+100
# (sin esviaje) el grupo «escuadra» seria el del centro.
GRUPOS = {"1+100": (CENTRO, PLATAFORMA, EXTREMO, DOS_CARRILES),
          "D1": (CENTRO, ESCUADRA, EXTREMO, DOS_CARRILES)}
# Los que la realidad de la obra permite: el diseño 3D es su envolvente.
# «extremo» (la rueda junto al borde libre, que la plataforma no deja
# alcanzar) y «dos_carriles» (que la norma no pide con trafico paralelo al
# vano) se juzgan aparte; «escuadra» es el trafico sin esviaje del 2D.
GRUPOS_REALES = (CENTRO, PLATAFORMA)
DESCRIPCION_GRUPO = {
    CENTRO: "un vehiculo centrado en el conducto, con el esviaje real del "
            "cruce",
    ESCUADRA: "un vehiculo centrado, con el trafico paralelo al vano (sin "
              "esviaje, como el 2D)",
    PLATAFORMA: "un vehiculo con su rueda exterior a 2.0 ft del borde de la "
                "plataforma mas cercano a un extremo (3.6.1.3.1)",
    EXTREMO: "un vehiculo con su rueda mas cercana a 2.0 ft del extremo del "
             "conducto (hipotetico: fuera de la plataforma; C12.11.2.1 pide "
             "vigas de borde con menos de 2.0 ft de relleno cuando la rueda "
             "pasa a menos de 24 in del extremo)",
    DOS_CARRILES: "dos vehiculos en carriles contiguos, centrados, con m = "
                  "1.00 (Tabla 3.6.1.1.2-1)",
}

# AASHTO LRFD 3.6.1.3.1 (pag. 3-29): el centro de una rueda a no menos de
# «2.0 ft from the edge of the design lane».
RUEDA_AL_BORDE_DEL_CARRIL_PIE = 2.0
# Tabla 3.6.1.1.2-1 (pag. 3-23): m de dos carriles cargados.
M_DOS_CARRILES = 1.00

# --- El juicio (criterio de la validacion, no normativo) ---
# Bandas de la validacion estructural: hasta 3 % «coincide»; mas alla, el
# 3D por DEBAJO del 2D es «lado seguro» y por ENCIMA pide su causa.
TOLERANCIA_COINCIDE = VE.TOLERANCIA_COINCIDE
# La comprobacion del modelo 3D con las cargas permanentes (uniformes a lo
# largo): en el centro del conducto la cascara es un portico en
# deformacion plana, cuya rigidez a flexion es la del 2D por 1/(1 - nu^2)
# (+4 % con nu = 0.2); con resortes eso mueve los momentos unas decimas.
TOLERANCIA_PERMANENTES = 2e-2
UMBRAL_ESFUERZO_MINIMO = VE.UMBRAL_ESFUERZO_MINIMO
# La franja de promedio alrededor del pico, m.
FRANJA_M = 1.0

# El signo del cortante de SAP2000 frente al de la app, por componente: V13
# (losas) va al reves que el de la app y V23 (paredes) igual. Se comprueba
# CON SIGNO en la seccion 3 (las cargas permanentes).
SIGNO_V = {"M11": -1.0, "M22": 1.0}

# Lo que el 3D pasa al 2D y que esta validacion explica (ficha VE-3D-01 de
# docs/decisiones_diferidas.md), por (tipo de miembro, esfuerzo). Una fila
# «3D MAYOR» fuera de esta lista queda sin causa y el test la pide.
CAUSAS_3D = {
    ("losa_superior", "M_ext"):
        "reparto 3D: junto a la pared la losa lleva la rueda en un ancho "
        "menor que w_w (seccion 4)",
    ("losa_superior", "V"):
        "reparto 3D: junto a la pared la losa lleva la rueda en un ancho "
        "menor que w_w (seccion 4)",
    ("losa_superior", "M_int"):
        "reparto 3D: el centro de la luz lleva algo mas que la franja w_w "
        "(seccion 4)",
    ("losa_superior", "V_centro"):
        "cortante del centro de la luz, casi nulo: lo pone la rueda junto "
        "al centro, que el 3D reparte menos; V_u muy por debajo de V_r",
    ("pared", "V"):
        "cortante de la pared: la rueda entra a la pared concentrada bajo "
        "ella; en 2D, con la carga simetrica, casi no la corta. V_u bajo "
        "frente a V_r",
    ("pared", "M_int"):
        "momento interior de la pared, pequeño: la rueda concentrada flexiona "
        "la pared bajo ella",
}

JUICIO_COINCIDE = "coincide"
JUICIO_SEGURO = "2D del lado seguro"
JUICIO_INSEGURO = "3D MAYOR"


def _r(x: float) -> float:
    """Redondeo de escritura (12 cifras): el JSON es estable entre corridas."""
    return float(f"{x:.12g}")


# ---------------------------------------------------------------------------
# 1. La corrida de la app, con SUS criterios, y el 2D
# ---------------------------------------------------------------------------

@dataclass
class Corrida3D:
    obra: str
    punto: Any                      # InformePunto
    g: Any                          # GeometriaPortico
    secciones: tuple
    combos: tuple
    reaccion: str                   # 'reaccion_suelo_portico' de la corrida
    apoyos_app: tuple               # claves de los apoyos con que la app arma
    winkler: Dict[str, Any]         # {"k_bajo": ApoyoWinkler, "k_alto": ...}
    vehiculos: tuple                # los del 2D: (nombre, P_L, l_w, ejes)
    cv: Any                         # CargaVivaEnterrada del portico
    posiciones: Dict[str, Tuple[float, ...]]
    por_caso: Dict[str, dict]       # {apoyo: {caso: {sec: (M, V, N)}}}
    ll_app: Dict[str, dict]         # {apoyo: {sec: (Mmax, Mmin, Vmax, Vmin)}}
    ll_barrido: Dict[str, dict]     # idem con el barrido del 3D
    modelo: dict                    # el modelo 3D
    w_w: Dict[str, float] = field(default_factory=dict)


_CACHE: Dict[str, Corrida3D] = {}


def correr_obra(obra: str) -> Corrida3D:
    """La corrida de la app de UNA obra (una vez por proceso), con el modelo
    3D y el 2D ya calculados mientras los criterios siguen declarados."""
    if obra in _CACHE:
        return _CACHE[obra]
    import cli
    from src import criterios_adoptados as ca
    from src import servicio
    from src.modulos import M8_estructural as M8
    with tempfile.TemporaryDirectory(prefix="val_3d_") as tmp, \
            VE._estado_aislado():
        ses = cli.cargar_sesion_serializada(VE._sesion_de(obra, Path(tmp)))
        cli.aplicar_sesion_serializada(ses)
        cli.aplicar_sitio_de_sesion(ses)
        externos = servicio.cargar_datos_externos(ses.datos_externos,
                                                  ses.banderas)
        hidro = servicio.cargar_hidrologia(ses.cuencas, ses.estacion)
        informe = servicio.correr(ses.csv, externos, alcance=ses.alcance,
                                  hidrologia=hidro)
        ip = next(p for p in informe.puntos if p.punto.id == obra)
        reaccion = ca.valor(M8.CRITERIO_REACCION_SUELO)
        apoyos_app, _p = M8.apoyos_del_portico(id_punto=obra)
        # Los dos k, aunque la corrida no los use (el 3D va sobre resortes).
        ca.establecer_valor_dinamico(M8.CRITERIO_REACCION_SUELO,
                                     M8.REACCION_ENVOLVENTE)
        todos, _p = M8.apoyos_del_portico(id_punto=obra)
        winkler = {"k_bajo": todos[1], "k_alto": todos[-1]}
        claves_app = tuple("rigida" if a is None else
                           ("k_bajo" if a.ks_kN_m3 == winkler["k_bajo"].ks_kN_m3
                            else "k_alto") for a in apoyos_app)
        corrida = _analizar(obra, ip, reaccion, claves_app, winkler, M8)
    _CACHE[obra] = corrida
    return corrida


def _analizar(obra, ip, reaccion, claves_app, winkler, M8) -> Corrida3D:
    e = ip.estructural
    g = e.portico.geometria
    punto, material = ip.punto, ip.resultado.material
    seccion = ip.resultado.seccion
    H_rel = e.H_relleno_m
    casos_rig, vehiculos, _m, cv, _w, _a = M8._casos_de_carga(
        punto=punto, material=material, seccion=seccion, g=g, H_rel=H_rel)
    casos_wk, *_resto = M8._casos_de_carga(
        punto=punto, material=material, seccion=seccion, g=g, H_rel=H_rel,
        winkler=True)
    f = M8._factores_del_portico(material)
    combos = M8.combinaciones_del_portico(
        f, sumergido=M8.CASO_EV_SUM in casos_rig)
    secciones = M8.secciones_del_portico(g)
    corrida = Corrida3D(obra=obra, punto=ip, g=g, secciones=secciones,
                        combos=combos, reaccion=reaccion,
                        apoyos_app=claves_app, winkler=winkler,
                        vehiculos=tuple(vehiculos), cv=cv, posiciones={},
                        por_caso={}, ll_app={}, ll_barrido={}, modelo={})
    corrida.modelo = modelo_3d(corrida, casos_wk, M8)
    apoyos = (("rigida", None), ("k_bajo", winkler["k_bajo"]),
              ("k_alto", winkler["k_alto"]))
    for clave, apoyo in apoyos:
        casos = casos_rig if apoyo is None else casos_wk
        por_caso, ll = M8.analizar_portico(g, casos, vehiculos, apoyo=apoyo)
        corrida.por_caso[clave] = por_caso
        corrida.ll_app[clave] = ll
        corrida.ll_barrido[clave] = envolvente_2d(
            g, vehiculos, apoyo, corrida.posiciones, M8)
    return corrida


def envolvente_2d(g, vehiculos, apoyo, posiciones, M8) -> dict:
    """{seccion: (M max, M min, V max, V min)} de la carga viva en el
    portico de la app con las posiciones `posiciones` de cada vehiculo (y
    la carga viva ausente: la envolvente arranca en cero)."""
    modelo = M8._ModeloPortico(g, apoyo)
    secciones = M8.secciones_del_portico(g)
    cortante = M8.abscisas_de_cortante(g)
    env = {s[0]: [0.0, 0.0, 0.0, 0.0] for s in secciones}
    for (nombre, P_L, l_w, ejes) in vehiculos:
        for x_c in posiciones[nombre]:
            cargas = M8._carga_viva_en(g, P_L, l_w, ejes, x_c,
                                       winkler=apoyo is not None)
            if not cargas:
                continue
            for sec, (M, V, _N) in M8._esfuerzos_con_signo(
                    modelo.resolver(cargas), secciones, cortante).items():
                e = env[sec]
                e[0], e[1] = max(e[0], M), min(e[1], M)
                e[2], e[3] = max(e[2], V), min(e[3], V)
    return {k: tuple(v) for k, v in env.items()}


def esfuerzos_2d(g, vehiculo, x_c: float, apoyo, M8) -> dict:
    """{seccion: (M, V)} del portico de la app con UN vehiculo en x_c."""
    nombre, P_L, l_w, ejes = vehiculo
    modelo = M8._ModeloPortico(g, apoyo)
    cargas = M8._carga_viva_en(g, P_L, l_w, ejes, x_c,
                               winkler=apoyo is not None)
    if not cargas:
        return {}
    return {sec: (M, V) for sec, (M, V, _N) in M8._esfuerzos_con_signo(
        modelo.resolver(cargas), M8.secciones_del_portico(g),
        M8.abscisas_de_cortante(g)).items()}


# ---------------------------------------------------------------------------
# 2. El modelo 3D
# ---------------------------------------------------------------------------

def estaciones(cortes, objetivo: float) -> List[float]:
    """Las estaciones de una malla: cada tramo entre dos cortes, partido en
    partes iguales de no mas de `objetivo`."""
    cortes = sorted(set(round(c, 9) for c in cortes))
    salida = [cortes[0]]
    for a, b in zip(cortes, cortes[1:]):
        n = max(1, math.ceil((b - a) / objetivo - 1e-9))
        salida += [a + (b - a) * k / n for k in range(1, n + 1)]
    return [_r(x) for x in salida]


def _codigo(nombre: str) -> str:
    tipo, num = nombre.rsplit("_", 1)
    return {"losa_superior": "LS", "losa_inferior": "LI",
            "pared": "P"}[tipo] + num


def huellas_del_vehiculo(v: dict, x_c: float, y_c: float, angulo: float,
                         m: float, cl: dict) -> List[list]:
    """Las huellas [cx, cy, largo, ancho, angulo, q] de las ruedas de un
    vehiculo con su referencia en (x_c, y_c), transitando a `angulo` grados
    del eje X (el vano). q: la rueda (medio eje) con su IM y el m dado,
    repartida en su huella (3.6.1.2.6a: neumatico + LLDF H en cada
    sentido)."""
    a = math.radians(angulo)
    ux, uy = math.cos(a), math.sin(a)
    nx, ny = -uy, ux
    largo, ancho = cl["l_huella_m"], cl["w_huella_m"]
    q = (v["eje_kN"] / 2 * (1 + cl["IM_pct"] / 100) * m  # literal-ok: medio eje por rueda; el 100 de IM/100
         / (largo * ancho))
    salida = []
    for d in v["desfases_m"]:
        for lado in (-1, 1):
            h = lado * cl["s_w_m"] / 2
            salida.append([_r(x_c + d * ux + h * nx), _r(y_c + d * uy + h * ny),
                           _r(largo), _r(ancho), _r(angulo), _r(q)])
    return salida


def _y_de_referencia(grupo: str, v: dict, angulo: float, cl: dict,
                     conducto: dict) -> List[Tuple[float, float]]:
    """[(desplazamiento transversal del vehiculo, m)] -> la y de su
    referencia: uno o dos vehiculos por grupo."""
    a = math.radians(angulo)
    L_c = conducto["longitud_m"]
    medio = sum(v["desfases_m"]) / len(v["desfases_m"]) * math.sin(a)
    s_w = cl["s_w_m"]
    borde = RUEDA_AL_BORDE_DEL_CARRIL_PIE * cl["pie_m"]
    if grupo in (CENTRO, ESCUADRA):
        return [L_c / 2 - medio]
    if grupo == DOS_CARRILES:
        sep = (s_w + 2 * borde) / 2 / math.cos(a)
        return [L_c / 2 - medio - sep, L_c / 2 - medio + sep]
    ys_rel = [d * math.sin(a) + lado * s_w / 2 * math.cos(a)
              for d in v["desfases_m"] for lado in (-1, 1)]
    if grupo == EXTREMO:
        return [borde - min(ys_rel)]
    if grupo == PLATAFORMA:
        if abs(angulo) > 1e-9:
            raise ValueError("el grupo «plataforma» solo esta armado sin "
                             "esviaje")
        y_r, B = conducto["semilongitud_entrada_m"], conducto[
            "ancho_plataforma_m"]
        if y_r - B / 2 <= L_c - (y_r + B / 2):
            return [y_r - B / 2 + borde - min(ys_rel)]
        return [y_r + B / 2 - borde - max(ys_rel)]
    raise ValueError(grupo)


def posiciones_del_barrido(L: float, n_pos: int, extension: Tuple[float,
                                                                  float],
                           ejes, l_w: float, abscisas) -> Tuple[float, ...]:
    """Las posiciones x_c (de la referencia del vehiculo) del barrido: la
    grilla L k/n de la app EXTENDIDA a todo el recorrido (desde que la
    huella mas adelantada entra hasta que la mas atrasada sale; `extension`
    es el alcance en X de las huellas respecto de x_c) y, para cada abscisa
    de `abscisas` y cada eje del 2D, las dos posiciones con un borde de su
    huella en ella (el salto del cortante)."""
    paso = L / n_pos
    k_ini = math.floor((0.0 - extension[1]) / paso)
    k_fin = math.ceil((L - extension[0]) / paso)
    pos = [L * k / n_pos for k in range(k_ini, k_fin + 1)]
    for X in abscisas:
        for d in ejes:
            pos += [X - d - l_w / 2, X - d + l_w / 2]
    salida: List[float] = []
    for x in sorted(pos):
        if not salida or x > salida[-1] + 1e-9:
            salida.append(_r(x))
    return tuple(salida)


def modelo_3d(c: Corrida3D, casos_wk: dict, M8) -> dict:
    """El conducto entero como datos para el conductor de SAP2000."""
    from src import constantes_normativas as CN
    from src.constantes_fisicas import PIE_EN_METROS
    from src.tolerancias import POSICIONES_CARGA_VIVA_POR_CELDA
    ip, g = c.punto, c.g
    punto = ip.punto
    L, h = g.ejes_x_m[-1], g.altura_ejes_m
    objetivo = MALLA_M[c.obra]
    lc = ip.longitud_calculada
    L_c = ip.longitud.valor
    angulo = float(punto.esviaje_grados)
    conducto = {"longitud_m": _r(L_c),
                "semilongitud_entrada_m": _r(lc.semilongitud_entrada),
                "semilongitud_salida_m": _r(lc.semilongitud_salida),
                "esviaje_grados": _r(angulo),
                "ancho_plataforma_m": _r(punto.ancho_plataforma)}
    miembros_app = M8._miembros_del_portico(g)
    secs = []
    cortes_x, cortes_z = {0.0, L}, {0.0, h}
    for (nombre, miembro, s, _t, desc, centro_sup, _suelo) in c.secciones:
        mi = next(x for x in miembros_app if x.nombre == miembro)
        if mi.tipo == M8.MIEMBRO_PARED:
            coord, comp = mi.yi + mi.s * s, "M22"
            signo = -1.0 if mi.xi < 1e-9 else 1.0
            cortes_z.add(coord)
        else:
            coord, comp = mi.xi + mi.c * s, "M11"
            signo = 1.0 if mi.tipo == M8.MIEMBRO_LOSA_SUPERIOR else -1.0
            cortes_x.add(coord)
        secs.append({"nombre": nombre, "miembro": miembro, "s": _r(s),
                     "descripcion": desc, "centro_sup": bool(centro_sup),
                     "coord": _r(coord), "componente_M": comp,
                     "signo_M": signo})
    est_x, est_z = estaciones(cortes_x, objetivo), estaciones(cortes_z,
                                                              objetivo)
    est_y = estaciones((0.0, L_c), objetivo)
    miembros = []
    for mi in miembros_app:
        pared = mi.tipo == M8.MIEMBRO_PARED
        miembros.append({
            "nombre": mi.nombre, "tipo": mi.tipo, "codigo": _codigo(mi.nombre),
            "plano": "X" if pared else "Z",
            "valor": _r(mi.xi if pared else mi.yi),
            "estaciones": est_z if pared else est_x,
            "origen": _r(mi.yi if pared else mi.xi),
            "sentido": _r(mi.s if pared else mi.c),
            "espesor": _r(mi.espesor)})
    # --- la carga viva ---
    cv = c.cv
    w_h = CN.ANCHO_NEUMATICO_M + cv.LLDF * cv.H_m
    l_h = CN.LARGO_NEUMATICO_M + cv.LLDF * cv.H_m
    cl = {"H_m": _r(cv.H_m), "LLDF": _r(cv.LLDF), "IM_pct": _r(cv.IM_pct),
          "m": _r(cv.m), "w_huella_m": _r(w_h), "l_huella_m": _r(l_h),
          "s_w_m": _r(CN.SEPARACION_RUEDAS_M), "pie_m": PIE_EN_METROS,
          "vehiculos": []}
    eje_kn = {M8.VEHICULO_CAMION: CN.EJE_CAMION_HL93_KN,
              M8.VEHICULO_TANDEM: CN.EJE_TANDEM_HL93_KN}
    s_a = {M8.VEHICULO_CAMION: CN.SEPARACION_EJES_CAMION_MIN_M,
           M8.VEHICULO_TANDEM: CN.SEPARACION_EJES_TANDEM_M}
    w_ww = {nombre: w for (nombre, _P, _l, w, _PL, _e) in cv.candidatos}
    for (nombre, P_L, l_w, ejes) in c.vehiculos:
        desfases = ((-s_a[nombre] / 2, s_a[nombre] / 2) if len(ejes) == 1
                    else (0.0, s_a[nombre]))
        cl["vehiculos"].append({
            "nombre": nombre, "eje_kN": _r(eje_kn[nombre]),
            "s_a_m": _r(s_a[nombre]), "desfases_m": [_r(d) for d in desfases],
            "P_L_2D_kPa": _r(P_L), "l_w_2D_m": _r(l_w),
            "w_w_2D_m": _r(w_ww[nombre]), "ejes_2D_m": [_r(x) for x in ejes]})
        c.w_w[nombre] = w_ww[nombre]
    grupos = {}
    for grupo in GRUPOS[c.obra]:
        ang = 0.0 if grupo == ESCUADRA else angulo
        grupos[grupo] = {"descripcion": DESCRIPCION_GRUPO[grupo],
                         "angulo_grados": _r(ang),
                         "m": _r(M_DOS_CARRILES if grupo == DOS_CARRILES
                                 else cv.m)}
    # --- el barrido: las mismas x_c para todos los grupos y para el 2D ---
    n_pos = POSICIONES_CARGA_VIVA_POR_CELDA * g.n_celdas
    abscisas = sorted({0.0, L} | {s["coord"] for s in secs
                                  if s["miembro"].startswith(
                                      M8.MIEMBRO_LOSA_SUPERIOR)})
    modelo = {"malla": {"x": est_x, "z": est_z, "y": est_y}}
    patrones = []
    for v2d, v in zip(c.vehiculos, cl["vehiculos"]):
        nombre, _P_L, l_w, ejes = v2d
        lo = min(ejes) - l_w / 2
        hi = max(ejes) + l_w / 2
        for grupo, gr in grupos.items():
            for y_c in _y_de_referencia(grupo, v, gr["angulo_grados"], cl,
                                        conducto):
                for (cx, _cy, la, an, ang, _q) in huellas_del_vehiculo(
                        v, 0.0, y_c, gr["angulo_grados"], gr["m"], cl):
                    a = math.radians(ang)
                    ext = (la * abs(math.cos(a)) + an * abs(math.sin(a))) / 2
                    lo, hi = min(lo, cx - ext), max(hi, cx + ext)
        pos = posiciones_del_barrido(L, n_pos, (lo, hi), ejes, l_w, abscisas)
        c.posiciones[nombre] = pos
        for grupo, gr in grupos.items():
            vistos = set()
            k = 0
            for x_c in pos:
                huellas = []
                for y_c in _y_de_referencia(grupo, v, gr["angulo_grados"],
                                            cl, conducto):
                    huellas += huellas_del_vehiculo(
                        v, x_c, y_c, gr["angulo_grados"], gr["m"], cl)
                sobre = [hh for hh in huellas
                         if SAP3D.fuerza_sobre_la_losa(modelo, [hh]) > 1e-9]
                if not sobre:
                    continue
                clave = tuple(sorted((round(hh[0], 6), round(hh[1], 6))
                                     for hh in sobre))
                if clave in vistos:
                    continue
                vistos.add(clave)
                patrones.append({
                    "patron": f"{LETRA[grupo]}{nombre[:1].upper()}{k:03d}",
                    "grupo": grupo, "vehiculo": nombre, "x_c": _r(x_c),
                    "huellas": sobre})
                k += 1
    return {
        "obra": punto.id,
        "seccion": f"{g.luz_libre_m:.2f} x {g.altura_libre_m:.2f} m, "
                   f"{g.n_celdas} celda(s)",
        "unidades": "kN, m; X a lo largo del vano (de la pared izquierda), Y "
                    "a lo largo del conducto (desde la boca de entrada), Z "
                    "arriba (desde el eje de la losa inferior)",
        "geometria": {"ejes_x_m": [_r(x) for x in g.ejes_x_m],
                      "altura_ejes_m": _r(h),
                      "luz_libre_m": _r(g.luz_libre_m),
                      "altura_libre_m": _r(g.altura_libre_m),
                      "t_losa_superior_m": _r(g.t_losa_superior_m),
                      "t_losa_inferior_m": _r(g.t_losa_inferior_m),
                      "t_pared_m": _r(g.t_pared_m)},
        "conducto": conducto,
        "material": {"E_kPa": _r(c.winkler["k_bajo"].E_kPa),
                     "nu": _r(c.winkler["k_bajo"].poisson)},
        "winkler": [{"clave": clave, "rotulo": a.rotulo,
                     "ks_kN_m3": _r(a.ks_kN_m3), "cbr_pct": _r(a.cbr_pct)}
                    for clave, a in c.winkler.items()],
        "malla": modelo["malla"],
        "miembros": miembros,
        "secciones": secs,
        "casos": {caso: [VE._carga(t) for t in cargas]
                  for caso, cargas in casos_wk.items()},
        "carga_viva": cl,
        "grupos": grupos,
        "posiciones": {n: list(p) for n, p in c.posiciones.items()},
        "patrones": patrones,
    }


def huella(modelo: dict) -> str:
    """SHA-1 del modelo serializado como se escribe."""
    return hashlib.sha1(_texto_modelo(modelo).encode("utf-8")).hexdigest()


def _texto_modelo(modelo: dict) -> str:
    return json.dumps(modelo, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


def ruta_modelo(obra: str) -> Path:
    return FIXTURES / f"modelo_3d_{OBRAS[obra]['archivo']}.json"


def escribir_modelos() -> None:
    FIXTURES.mkdir(parents=True, exist_ok=True)
    for obra in OBRAS:
        m = correr_obra(obra).modelo
        ruta_modelo(obra).write_text(_texto_modelo(m), encoding="utf-8",
                                     newline="\n")
        print(f"{ruta_modelo(obra).relative_to(RAIZ)}  sha1 {huella(m)}  "
              f"({len(m['patrones'])} posiciones de la carga viva)")


# ---------------------------------------------------------------------------
# 3. Las lecturas de SAP2000 y los esfuerzos de diseño del 3D
# ---------------------------------------------------------------------------

def leer_sap3d() -> dict:
    """Las lecturas de SAP2000 con el cortante en el signo de la app
    (`SIGNO_V`)."""
    lect = json.loads(LECTURAS.read_text(encoding="utf-8"))
    for obra, o in lect["obras"].items():
        m = json.loads(ruta_modelo(obra).read_text(encoding="utf-8"))
        al_reves = {s["nombre"] for s in m["secciones"]
                    if SIGNO_V[s["componente_M"]] < 0}
        for mod in o["modelos"].values():
            for d in mod["casos"].values():
                for sec in al_reves:
                    d[sec]["V"] = [-v for v in d[sec]["V"]]
            for g in mod["vivas"].values():
                for sec in al_reves:
                    e = g[sec]
                    e["V_max"], e["V_min"] = ([-v for v in e["V_min"]],
                                              [-v for v in e["V_max"]])
            for g in mod["perfiles"].values():
                for sec in al_reves:
                    e = g[sec]["V"]
                    e["valor"] = -e["valor"]
                    e["perfil"] = [-v for v in e["perfil"]]
    return lect


def _lados(c: "Corrida3D", sec: str) -> Tuple[dict, float, float, float]:
    """(seccion del modelo, s de la linea, lado del elemento antes y despues
    de la linea en la abscisa s del miembro)."""
    s = next(x for x in c.modelo["secciones"] if x["nombre"] == sec)
    mi = next(x for x in c.modelo["miembros"] if x["nombre"] == s["miembro"])
    est = sorted((e - mi["origen"]) * mi["sentido"] for e in mi["estaciones"])
    i = min(range(len(est)), key=lambda k: abs(est[k] - s["s"]))
    antes = est[i] - est[i - 1] if i > 0 else 0.0
    despues = est[i + 1] - est[i] if i + 1 < len(est) else 0.0
    return s, est[i], antes, despues


def sesgo_del_cortante(c: "Corrida3D", caso: str, sec: str) -> float:
    """El error de LECTURA del cortante del 3D en la linea de `sec` con las
    cargas de miembro de `caso` (kN/m). La lectura promedia los dos
    elementos que tocan la linea, cada uno con su cortante en su centro (la
    cascara gruesa lo da constante en el elemento): el promedio de V en los
    dos centros, que se aparta de V en la linea en lo que la carga del
    miembro cambia el cortante entre ellos, |(F(c_a) + F(c_d))/2 - F(s)|
    con F(s) = la integral de la carga normal al miembro desde su origen.
    Donde la carga empieza o termina justo en la linea es |q|·Δ/4 (Δ, el
    lado del elemento cargado); con carga uniforme y elementos iguales, 0."""
    s, s_l, antes, despues = _lados(c, sec)
    pared = s["componente_M"] == "M22"
    cargas = []
    for (nombre, sa, sb, qxa, qxb, qya, qyb) in c.modelo["casos"][caso]:
        if nombre == s["miembro"] and sb > sa:
            # La componente normal al miembro: X en las paredes, Z en las
            # losas.
            cargas.append((sa, sb) + ((qxa, qxb) if pared else (qya, qyb)))

    def F(x: float) -> float:
        total = 0.0
        for (sa, sb, qa, qb) in cargas:
            hi = min(x, sb)
            if hi > sa:
                q_hi = qa + (qb - qa) * (hi - sa) / (sb - sa)
                total += (qa + q_hi) / 2 * (hi - sa)   # literal-ok: trapecio
        return total
    c_a, c_d = s_l - antes / 2, s_l + despues / 2   # literal-ok: centros
    return abs((F(c_a) + F(c_d)) / 2 - F(s_l))      # literal-ok: promedio


_PRESION_MAXIMA: Dict[str, float] = {}


def presion_maxima(c: "Corrida3D") -> float:
    """La mayor presion de la carga viva sobre un elemento de la losa
    superior en todas las posiciones (kPa, con IM y m): la cota del salto
    de la carga en una linea."""
    if c.obra not in _PRESION_MAXIMA:
        _PRESION_MAXIMA[c.obra] = max(
            max(SAP3D.presiones_de_la_losa(c.modelo, p["huellas"]).values(),
                default=0.0)
            for p in c.modelo["patrones"])
    return _PRESION_MAXIMA[c.obra]


def sesgo_factorado(c: "Corrida3D") -> Dict[str, float]:
    """{seccion: cota del error de lectura del V_u del 3D (kN/m)}: el sesgo
    de cada caso permanente y el de la carga viva, con los factores de
    Resistencia I que mas lo agrandan (la misma combinacion de la app)."""
    from src.modulos import M8_estructural as M8
    nombres = [s[0] for s in c.secciones]
    casos = c.por_caso[c.modelo["winkler"][0]["clave"]]
    por_caso = {caso: {s: (0.0, sesgo_del_cortante(c, caso, s), 0.0)
                       for s in nombres} for caso in casos}
    ll = {}
    for s in nombres:
        sv = sesgo_de_la_viva(c, s)
        ll[s] = (0.0, 0.0, sv, -sv)
    r = _mu(c.combos, por_caso, ll, c.secciones, M8)
    return {s: r[s]["V"] for s in nombres}


def sesgo_de_la_viva(c: "Corrida3D", sec: str) -> float:
    """La cota del error de lectura del cortante de la carga viva (sin
    factorar) en la linea de `sec`: solo en la losa superior, donde las
    huellas empiezan y terminan; |q_max|·Δ/4 con el elemento mayor."""
    s, _s_l, antes, despues = _lados(c, sec)
    tipo = next(x["tipo"] for x in c.modelo["miembros"]
                if x["nombre"] == s["miembro"])
    if tipo != "losa_superior":
        return 0.0
    return presion_maxima(c) * max(antes, despues) / 4


def _mu(combos, por_caso, ll, secciones, M8) -> Dict[str, Dict[str, float]]:
    """{seccion: {M_int, M_ext, V}}: la envolvente de Resistencia I con la
    funcion de combinacion de la app (AASHTO 1.3.2.1; C12.11.2.1)."""
    res = {s[0]: {"M_int": 0.0, "M_ext": 0.0, "V": 0.0} for s in secciones}
    for c in combos:
        if c[1] != M8.ESTADO_RESISTENCIA:
            continue
        env = M8._envolvente_de_la_combinacion(c, por_caso, ll, secciones)
        for sec, (M_int, M_ext, V_abs, *_x) in env.items():
            r = res[sec]
            r["M_int"] = max(r["M_int"], M_int)
            r["M_ext"] = min(r["M_ext"], M_ext)
            r["V"] = max(r["V"], V_abs)
    return res


def diseno_app(c: Corrida3D) -> Dict[str, Dict[str, float]]:
    """Lo que la app diseña: la envolvente de Resistencia I sobre sus
    apoyos ('reaccion_suelo_portico'), con sus posiciones de la carga viva."""
    from src.modulos import M8_estructural as M8
    salida = None
    for clave in c.apoyos_app:
        r = _mu(c.combos, c.por_caso[clave], c.ll_app[clave], c.secciones, M8)
        salida = r if salida is None else {
            s: {"M_int": max(salida[s]["M_int"], r[s]["M_int"]),
                "M_ext": min(salida[s]["M_ext"], r[s]["M_ext"]),
                "V": max(salida[s]["V"], r[s]["V"])} for s in r}
    return salida


def diseno_2d_barrido(c: Corrida3D, clave: str) -> Dict[str, Dict[str, float]]:
    """El 2D de la app sobre el apoyo `clave` con el barrido del 3D."""
    from src.modulos import M8_estructural as M8
    return _mu(c.combos, c.por_caso[clave], c.ll_barrido[clave], c.secciones,
               M8)


@dataclass
class Linea3D:
    """Un esfuerzo de diseño del 3D a lo largo de la linea de una seccion."""
    pico: float          # el mayor (M_int, V) o el menor (M_ext) de la linea
    y_pico: float
    franja: float        # el promedio en FRANJA_M alrededor del pico


def _promedio_en_franja(ys, valores, y0: float, ancho: float) -> float:
    a, b = max(ys[0], y0 - ancho / 2), min(ys[-1], y0 + ancho / 2)
    if not b > a:
        return valores[min(range(len(ys)), key=lambda j: abs(ys[j] - y0))]
    xs, vs = [a], [_interp(ys, valores, a)]
    for y, v in zip(ys, valores):
        if a < y < b:
            xs.append(y)
            vs.append(v)
    xs.append(b)
    vs.append(_interp(ys, valores, b))
    integral = sum((xs[k + 1] - xs[k]) * (vs[k] + vs[k + 1]) / 2
                   for k in range(len(xs) - 1))
    return integral / (b - a)


def _interp(xs, ys, x):
    for k in range(len(xs) - 1):
        if xs[k] <= x <= xs[k + 1]:
            t = (x - xs[k]) / (xs[k + 1] - xs[k])
            return ys[k] + t * (ys[k + 1] - ys[k])
    return ys[0] if x < xs[0] else ys[-1]


def diseno_3d(c: Corrida3D, lect: dict, clave: str, grupos: Sequence[str]
              ) -> Dict[str, Dict[str, Linea3D]]:
    """{seccion: {M_int, M_ext, V: Linea3D}} del 3D sobre el k `clave`, con
    la carga viva de la envolvente de `grupos`: la combinacion de la app
    nudo por nudo y el pico de la linea."""
    from src.modulos import M8_estructural as M8
    ys = lect["obras"][c.obra]["y"]
    mod = lect["obras"][c.obra]["modelos"][clave]
    nombres = [s[0] for s in c.secciones]
    ny = len(ys)
    vivas = {}
    for sec in nombres:
        por_g = [mod["vivas"][g][sec] for g in grupos]
        vivas[sec] = (
            [max(p["M_max"][j] for p in por_g) for j in range(ny)],
            [min(p["M_min"][j] for p in por_g) for j in range(ny)],
            [max(p["V_max"][j] for p in por_g) for j in range(ny)],
            [min(p["V_min"][j] for p in por_g) for j in range(ny)])
    lineas = {s: {"M_int": [0.0] * ny, "M_ext": [0.0] * ny, "V": [0.0] * ny}
              for s in nombres}
    for j in range(ny):
        por_caso = {caso: {s: (d[s]["M"][j], d[s]["V"][j], 0.0)
                           for s in nombres}
                    for caso, d in mod["casos"].items()}
        ll = {s: (vivas[s][0][j], vivas[s][1][j], vivas[s][2][j],
                  vivas[s][3][j]) for s in nombres}
        r = _mu(c.combos, por_caso, ll, c.secciones, M8)
        for s in nombres:
            for k in ("M_int", "M_ext", "V"):
                lineas[s][k][j] = r[s][k]
    salida = {}
    for s in nombres:
        salida[s] = {}
        for k in ("M_int", "M_ext", "V"):
            vals = lineas[s][k]
            j = (min(range(ny), key=lambda i: vals[i]) if k == "M_ext"
                 else max(range(ny), key=lambda i: vals[i]))
            salida[s][k] = Linea3D(vals[j], ys[j], _promedio_en_franja(
                ys, vals, ys[j], FRANJA_M))
    return salida


def viva_3d(c: Corrida3D, lect: dict, clave: str, grupo: str
            ) -> Dict[str, Dict[str, float]]:
    """{seccion: {M_max, M_min, V}} de la carga viva sola (sin factorar,
    con IM y m) del 3D: el pico en la linea."""
    mod = lect["obras"][c.obra]["modelos"][clave]["vivas"][grupo]
    return {s: {"M_max": max(d["M_max"]), "M_min": min(d["M_min"]),
                "V": max(max(d["V_max"]), -min(d["V_min"]))}
            for s, d in mod.items()}


def viva_2d(ll: dict) -> Dict[str, Dict[str, float]]:
    return {s: {"M_max": e[0], "M_min": e[1], "V": max(e[2], -e[3])}
            for s, e in ll.items()}


def ancho_efectivo(c: Corrida3D, lect: dict, clave: str, sec: str,
                   componente: str) -> Optional[Tuple[float, float, str]]:
    """(ancho efectivo, integral, patron) del pico de la carga viva del
    grupo «centro»: la integral a lo largo del conducto del esfuerzo del
    patron que da el pico, entre el pico (m)."""
    ys = lect["obras"][c.obra]["y"]
    p = lect["obras"][c.obra]["modelos"][clave]["perfiles"][CENTRO][sec][
        componente]
    if not abs(p["valor"]) > UMBRAL_ESFUERZO_MINIMO:
        return None
    perfil = p["perfil"]
    integral = sum((ys[k + 1] - ys[k]) * (perfil[k] + perfil[k + 1]) / 2
                   for k in range(len(ys) - 1))
    return integral / p["valor"], integral, p["patron"]


def permanentes(c: Corrida3D, lect: dict, clave: str
                ) -> List[Tuple[str, float, float, float, float]]:
    """[(caso, mayor esfuerzo del 2D, mayor |dif| en M o V, la misma sin el
    sesgo de lectura del cortante, relativa sin el sesgo)] de cada caso
    permanente: el 3D en el nudo central del conducto frente al portico de
    la app sobre el mismo k, M y V CON SIGNO."""
    ys = lect["obras"][c.obra]["y"]
    j = min(range(len(ys)), key=lambda i: abs(ys[i] - ys[-1] / 2))
    mod = lect["obras"][c.obra]["modelos"][clave]["casos"]
    salida = []
    for caso, d3 in mod.items():
        d2 = c.por_caso[clave][caso]
        escala = max(max(abs(M), abs(V)) for (M, V, _N) in d2.values())
        bruta = neta = 0.0
        for s in d2:
            dM = abs(d3[s]["M"][j] - d2[s][0])
            dV = abs(d3[s]["V"][j] - d2[s][1])
            bruta = max(bruta, dM, dV)
            neta = max(neta, dM, dV - sesgo_del_cortante(c, caso, s))
        salida.append((caso, escala, bruta, neta, neta / escala))
    return salida


def diferencia(app: float, externo: float) -> float:
    """(externo - app)/|app|; bajo el umbral, la diferencia absoluta entre el
    umbral (como la validacion estructural)."""
    return VE.diferencia(app, externo)


def juicio(app: float, tres_d: float) -> str:
    """Hacia que lado queda el 2D de la app frente al 3D."""
    d = diferencia(abs(app), abs(tres_d))
    if VE.dentro_de(d, TOLERANCIA_COINCIDE):
        return JUICIO_COINCIDE
    return JUICIO_SEGURO if d < 0 else JUICIO_INSEGURO


# ---------------------------------------------------------------------------
# 4. El documento
# ---------------------------------------------------------------------------

def tipo_de_miembro(c: Corrida3D, sec: str) -> str:
    """losa_superior, losa_inferior o pared: el tipo del miembro de `sec`."""
    miembro = next(s[1] for s in c.secciones if s[0] == sec)
    return next(m["tipo"] for m in c.modelo["miembros"]
                if m["nombre"] == miembro)


def grupos_reales(obra: str) -> Tuple[str, ...]:
    return tuple(g for g in GRUPOS_REALES if g in GRUPOS[obra])


def resistencias(c: Corrida3D) -> Dict[str, Tuple[float, float]]:
    """{'<seccion>.<cara>': (M_r, V_r)} del armado que la app adopta."""
    return {a.clave: (a.M_r, a.V_r) for a in c.punto.estructural.portico.armados}


def _n(x, cifras: int = 2) -> str:
    return VE._n(x, cifras)


def _pct(x: Optional[float]) -> str:
    return VE._pct(x)


def _cociente(a: float, b: float) -> str:
    if not abs(b) > 1e-9:
        return "—"
    return f"{a / b:.2f}"


CARAS = (("M_int", "interior"), ("M_ext", "exterior"))


@dataclass
class FilaDiseno:
    seccion: str
    descripcion: str
    cara: str            # interior / exterior / "" (cortante)
    magnitud: str        # "M_u (kN·m/m)" o "V_u (kN/m)"
    app: float
    barrido: float       # el 2D de la app con el barrido del 3D
    pico: float          # el 3D, por metro en el nudo mas cargado
    franja: float        # el 3D, promedio en 1 m
    y_pico: float
    resistencia: Optional[float]
    sesgo: float         # cota del error de lectura del V_u del 3D (0 en M)
    dif: float           # (|3D| + sesgo - |app|)/|app|
    juicio: str
    causa: str


def filas_diseno(c: Corrida3D, lect: dict, grupos: Sequence[str]
                 ) -> List[FilaDiseno]:
    """El 3D (envolvente del k bajo y el k alto, carga viva de `grupos`)
    frente a lo que la app diseña, seccion por seccion."""
    app = diseno_app(c)
    barrido = None
    for clave in c.apoyos_app:
        r = diseno_2d_barrido(c, clave)
        barrido = r if barrido is None else {
            s: {"M_int": max(barrido[s]["M_int"], r[s]["M_int"]),
                "M_ext": min(barrido[s]["M_ext"], r[s]["M_ext"]),
                "V": max(barrido[s]["V"], r[s]["V"])} for s in r}
    tres = [diseno_3d(c, lect, w["clave"], grupos)
            for w in c.modelo["winkler"]]
    res = resistencias(c)
    sesgos = sesgo_factorado(c)
    filas = []
    for (sec, _m, _s, _t, desc, *_x) in c.secciones:
        for k, cara in CARAS + (("V", ""),):
            lin = max((t[sec][k] for t in tres), key=lambda l: abs(l.pico))
            a, b = app[sec][k], barrido[sec][k]
            sesgo = sesgos[sec] if k == "V" else 0.0
            cota = abs(lin.pico) + sesgo
            if k != "V" and max(abs(a), abs(lin.pico)) < UMBRAL_ESFUERZO_MINIMO:
                continue
            r = res.get(f"{sec}.{cara}") if cara else max(
                (v[1] for kk, v in res.items() if kk.startswith(sec + ".")),
                default=None)
            r = r[0] if (cara and r is not None) else r
            d = diferencia(abs(a), cota)
            j = juicio(a, cota)
            causa = ""
            if j == JUICIO_INSEGURO:
                if cota <= abs(b) * (1 + TOLERANCIA_COINCIDE) + 1e-9:
                    causa = ("las POSICIONES, no el 3D: el 2D de la app con el "
                             f"barrido completo da {_n(abs(b))} (todo el "
                             "recorrido del vehiculo y un borde de huella en "
                             "cada seccion; la app de esta rama barre el eje "
                             "solo dentro de la losa)")
                else:
                    clave = ("V_centro" if k == "V" and next(
                        s for s in c.secciones if s[0] == sec)[5] else k)
                    causa = CAUSAS_3D.get((tipo_de_miembro(c, sec), clave), "")
            filas.append(FilaDiseno(
                seccion=sec, descripcion=desc, cara=cara,
                magnitud="V_u (kN/m)" if k == "V" else "M_u (kN·m/m)",
                app=abs(a), barrido=abs(b), pico=abs(lin.pico),
                franja=abs(lin.franja), y_pico=lin.y_pico, resistencia=r,
                sesgo=sesgo, dif=d, juicio=j, causa=causa))
    return filas


def filas_por_k(c: Corrida3D, lect: dict) -> List[dict]:
    """El efecto 3D con el MISMO apoyo y el mismo barrido: el 2D de la app
    sobre cada k contra el 3D sobre ese k (grupo «centro»)."""
    salida = []
    por_k = {}
    for w in c.modelo["winkler"]:
        clave = w["clave"]
        por_k[clave] = (diseno_2d_barrido(c, clave),
                        diseno_3d(c, lect, clave, (CENTRO,)))
    for (sec, _m, _s, _t, desc, *_x) in c.secciones:
        for k, cara in CARAS + (("V", ""),):
            vals = {}
            for clave, (d2, d3) in por_k.items():
                vals[clave] = (abs(d2[sec][k]), abs(d3[sec][k].pico))
            if k != "V" and max(max(v) for v in vals.values()) < \
                    UMBRAL_ESFUERZO_MINIMO:
                continue
            salida.append({"seccion": sec, "descripcion": desc, "cara": cara,
                           "magnitud": "V_u" if k == "V" else "M_u",
                           "valores": vals})
    return salida


def _rango(valores: Sequence[float], cifras: int = 1, pct: bool = False
           ) -> str:
    lo, hi = min(valores), max(valores)
    if pct:
        return f"{_pct(lo)} a {_pct(hi)}"
    return f"{_n(lo, cifras)} a {_n(hi, cifras)}"


def cifras_del_juicio(corridas: dict, lect: dict, hechas: Sequence[str],
                      resumen: dict) -> Dict[str, str]:
    """Las cifras del texto del juicio, de las mismas lecturas que las
    tablas (k bajo, grupo «centro»)."""
    anchos, ww, viva, diseno = [], [], [], []
    for obra in hechas:
        c = corridas[obra]
        ww.append(max(c.w_w.values()))
        v2 = viva_2d(c.ll_barrido["k_bajo"])
        v3 = viva_3d(c, lect, "k_bajo", CENTRO)
        for (sec, _m, _s, _t, _d, centro_sup, *_x) in c.secciones:
            tipo = tipo_de_miembro(c, sec)
            if tipo == "losa_inferior":
                for k in ("M_max", "V"):
                    ae = ancho_efectivo(c, lect, "k_bajo", sec, k)
                    if ae and ae[0] > 0 and abs(v2[sec][k]) >                             UMBRAL_ESFUERZO_MINIMO:
                        anchos.append(ae[0])
            if tipo == "losa_superior" and not centro_sup:
                for k in ("M_min", "V"):
                    if abs(v2[sec][k]) > UMBRAL_ESFUERZO_MINIMO:
                        viva.append(abs(v3[sec][k]) / abs(v2[sec][k]))
        for f in resumen[obra]:
            if (f.juicio != JUICIO_INSEGURO
                    or tipo_de_miembro(c, f.seccion) != "losa_superior"):
                continue
            centro = next(s for s in c.secciones if s[0] == f.seccion)[5]
            if f.cara == "" and centro:
                continue        # el V del centro de la luz, casi nulo
            diseno.append(f.dif)
    centro_mayor = [o for o in hechas for f in resumen[o]
                    if f.juicio == JUICIO_INSEGURO and f.cara == "interior"
                    and tipo_de_miembro(corridas[o], f.seccion)
                    == "losa_superior"]
    return {"ancho_inferior": _rango(anchos, 0), "w_w": _rango(ww, 1),
            "viva_apoyo": _rango(viva, 2),
            "diseno_superior": _rango(diseno, pct=True) if diseno else "—",
            "centro_mayor": ", ".join(centro_mayor)}


def efecto_de_borde(corridas: dict, lect: dict, hechas: Sequence[str],
                    resumen: dict) -> str:
    """Donde caen los picos del 3D de diseño a lo largo del conducto: las
    filas «3D MAYOR» con el pico a menos de FRANJA_M de un extremo (borde
    libre: el cabezal no se modela)."""
    partes, cerca = [], []
    for obra in hechas:
        largo = lect["obras"][obra]["y"][-1]
        partes.append(f"{_n(largo, 1)} m en {obra}")
        for f in resumen[obra]:
            if f.juicio != JUICIO_INSEGURO:
                continue
            borde = min(f.y_pico, largo - f.y_pico)
            if borde < FRANJA_M:
                cerca.append((obra, f, borde))
    texto = ("El conducto mide " + ", ".join(partes) + ". Los picos de la "
             "losa superior caen lejos de los extremos: con la rueda en la "
             "plataforma, el borde libre no gobierna la losa.")
    if cerca:
        texto += (" Sí caen junto a un extremo (a menos de "
                  f"{_n(FRANJA_M, 1)} m) los picos de " + "; ".join(
                      f"{o}, {f.descripcion}, {f.magnitud}"
                      f"{' (' + f.cara + ')' if f.cara else ''} a "
                      f"{_n(b, 2)} m, "
                      f"{_cociente(f.pico + f.sesgo, f.resistencia)} de la "
                      "resistencia" for (o, f, b) in cerca)
                  + ": es el borde LIBRE del modelo (sin el cabezal, que en "
                  "la obra rigidiza ese borde), y quedan muy por debajo de "
                  "la resistencia.")
    texto += (" La rueda llevada al extremo (grupo «extremo», sección 6) es "
              "lo que haría falta para que el borde gobernara la losa, y la "
              "plataforma no la deja llegar.")
    return texto


def _encabezado(L: List[str]) -> None:
    A = L.append
    A("# Validación del pórtico 2D de la app contra un modelo 3D de cáscaras "
      "(SAP2000)")
    A("")
    A("> **DOCUMENTO GENERADO — no se edita a mano.** Lo escribe `python -m "
      "tests.apoyo.validacion_portico_3d --escribir` y "
      "`tests/test_validacion_portico_3d.py` lo regenera y lo compara. Las "
      "cifras de la app salen de la corrida en proceso de cada obra con las "
      "entradas de la validación estructural "
      "(`tests/fixtures/validacion_estructural/obra_*`) y sus criterios; las "
      "del modelo 3D, de `tests/fixtures/validacion_portico_3d/"
      "corrida_sap2000_3d.json`, que escribe el conductor de SAP2000 por la "
      "OAPI (`tests/apoyo/sap2000_portico_3d.py`). La diferencia y el juicio "
      "los calcula este generador.")
    A("")


def generar() -> str:
    from src.modulos import M8_estructural as M8
    lect = leer_sap3d() if LECTURAS.exists() else {"obras": {}}
    corridas = {obra: correr_obra(obra) for obra in OBRAS}
    hechas = [o for o in OBRAS if o in lect["obras"]]
    L: List[str] = []
    A = L.append
    _encabezado(L)
    # --- 1 ---
    A("## 1. La pregunta")
    A("")
    A("La crítica: «el pórtico se analiza en 2D». Es el método de AASHTO "
      "LRFD para el cajón de concreto: el comentario C4.6.2.10.2 dice que los "
      "cajones «are normally analyzed as two-dimensional frames» y que los "
      "anchos de franja equivalentes simplifican la respuesta "
      "tridimensional a la carga viva; con 2.0 ft o más de relleno la rueda "
      "se reparte a través del relleno (3.6.1.2.6, al que remiten "
      "C4.6.2.10.1 y 12.11.2.1), y 3.6.1.2.6a admite métodos más precisos. "
      "La app analiza un metro de marco con la carga viva repartida en el "
      "ancho w_w de 3.6.1.2.6b (un carril, m = 1.20, 12.11.2.1). La pregunta "
      "es **cuánto se aparta ese 2D de la respuesta 3D, y hacia qué lado**.")
    A("")
    A("La respuesta se mide con un modelo de cáscaras del conducto entero en "
      "SAP2000, con la rueda repartida a través del relleno en las dos "
      "direcciones (cada rueda como su huella, 3.6.1.2.6a) en vez del ancho "
      "de franja, y se compara por sección de diseño: el M_u y el V_u del 3D "
      "por metro, en el nudo más cargado de la línea de la sección, frente "
      "a los del 2D de la app.")
    A("")
    # --- 2 ---
    A("## 2. Las dos obras y el modelo 3D")
    A("")
    A("| Obra | Sección | Canto | Relleno H hasta la rasante | Longitud "
      "del conducto | Esviaje | Plataforma | k bajo / k alto (MN/m³) | "
      "Cáscaras | Posiciones de la carga viva |")
    A("|---|---|---|---|---|---|---|---|---|---|")
    for obra in OBRAS:
        c = corridas[obra]
        m = c.modelo
        g = m["geometria"]
        ks = " / ".join(_n(w["ks_kN_m3"] / 1000, 1) for w in m["winkler"])
        o = lect["obras"].get(obra, {})
        A(f"| {obra} | {m['seccion']} | {_n(g['t_losa_superior_m'], 2)} m | "
          f"{_n(m['carga_viva']['H_m'], 3)} m | "
          f"{_n(m['conducto']['longitud_m'], 2)} m | "
          f"{_n(m['conducto']['esviaje_grados'], 1)}° | "
          f"{_n(m['conducto']['ancho_plataforma_m'], 2)} m | {ks} | "
          f"{o.get('cascaras', '—')} | {len(m['patrones'])} |")
    A("")
    if hechas:
        A(f"SAP2000 {lect['version']} (OAPI, `tests/apoyo/sap2000_portico_3d."
          f"py`), corrida del {lect['fecha']}; elemento {lect['elemento']}. "
          "Unidades kN y m.")
    else:
        A("**Pendiente de la corrida de SAP2000** (`py -3.14 -m "
          "tests.apoyo.sap2000_portico_3d`).")
    A("")
    A("- **Geometría.** Las cuatro caras del marco son cáscaras gruesas "
      "(Mindlin: con la deformación por cortante, como el pórtico de la app "
      "sobre resortes) sobre los ejes del pórtico de la app (las losas a la "
      "altura de sus ejes, las paredes en los ejes de las paredes), a lo "
      "largo de toda la longitud del conducto que calcula la app (7.B). "
      "Los extremos quedan libres: el cabezal no se modela, y sin él el "
      "borde es más flexible (lado seguro). Malla de 0.10 m en 1+100 y de "
      "0.20 m en D1, con una línea de nudos en cada sección de diseño de la "
      "app.")
    A("- **Material.** E_c = 2500 f'c^0.33 (ksi, C5.4.2.4-1) y ν = 0.2 "
      "(5.4.2.5), los del pórtico de la app sobre resortes.")
    A("- **Suelo.** Un resorte vertical por nudo de la losa inferior con su "
      "área tributaria, con el k bajo y el k alto de la app (Figura 14.1 del "
      "Manual de Suelos con el CBR del terreno natural y del reemplazo, "
      "`M8.apoyos_del_portico`); cada k es una corrida. El 3D no tiene "
      "reacción lineal: es la del k → 0, que en 3D repartiría la carga viva "
      "en todo el conducto y no es comparable con la del 2D.")
    A("- **Cargas permanentes.** Las de la app sobre resortes "
      "(`M8._casos_de_carga(winkler=True)`: DC con el peso de la losa "
      "inferior, EV, EH, LS, WA y, en D1, WA_ext con la subpresión), "
      "uniformes a lo largo del conducto (el relleno real baja hacia las "
      "bocas: lado seguro).")
    A("- **Carga viva.** Los ejes del camión (los dos de 32 kip a 14 ft, como "
      "la app; el de 8 kip no llega a la losa con el de 32 kip) y del "
      "tándem del HL-93, con el IM y el m de la app. Cada RUEDA es su huella, "
      "el neumático aumentado en LLDF·H en cada sentido (3.6.1.2.6a), con su "
      "presión; las huellas que se solapan se suman. La franja del 2D lleva "
      "además el término 0.06·D_i de la Eq. 3.6.1.2.6b-2: el 3D lo "
      "reemplaza por la rigidez de la losa, que reparte sola. La parte de "
      "una huella fuera de la losa no carga el conducto. El vehículo "
      "transita en el sentido de la vía (con el esviaje del cruce: en D1, "
      "28.4° respecto del vano).")
    A("- **Posiciones.** Cada vehículo recorre la losa en el sentido del "
      "vano con el paso de la app (L/24) y TODO su recorrido (desde que la "
      "huella entra por un borde hasta que sale por el otro), más las dos "
      "posiciones con un borde de huella en cada sección de la losa "
      "superior (el salto del cortante); el mismo barrido se aplica al 2D "
      "de la app para aislar el efecto 3D. A lo largo del conducto, por "
      "grupos:")
    for grupo, desc in DESCRIPCION_GRUPO.items():
        en = [o for o in OBRAS if grupo in GRUPOS[o]]
        A(f"  - «{grupo}» ({', '.join(en)}): {desc}.")
    A("- **Combinaciones.** Las de la app (C12.11.2.1, Resistencia I), con "
      "la misma función de combinación (`M8._envolvente_de_la_combinacion`) "
      "aplicada nudo por nudo a lo largo de cada línea: cada caso "
      "permanente en ese nudo más la envolvente de la carga viva en ese "
      "nudo.")
    A("")
    A("**La carga viva en las dos representaciones** (por vehículo; P es "
      "un eje):")
    A("")
    A("| Obra | Vehículo | P (kN) | IM | m | 2D: w_w × l_w (m) | 2D: P_L "
      "(kPa) | 3D: huella por rueda (m) | 3D: presión por rueda (kPa) |")
    A("|---|---|---|---|---|---|---|---|---|")
    for obra in OBRAS:
        cl = corridas[obra].modelo["carga_viva"]
        for v in cl["vehiculos"]:
            q = (v["eje_kN"] / 2 * (1 + cl["IM_pct"] / 100) * cl["m"]
                 / (cl["w_huella_m"] * cl["l_huella_m"]))
            A(f"| {obra} | {v['nombre']} | {_n(v['eje_kN'], 1)} | "
              f"{_n(cl['IM_pct'], 1)} % | {_n(cl['m'], 2)} | "
              f"{_n(v['w_w_2D_m'], 3)} × {_n(v['l_w_2D_m'], 3)} | "
              f"{_n(v['P_L_2D_kPa'], 2)} | {_n(cl['w_huella_m'], 3)} × "
              f"{_n(cl['l_huella_m'], 3)} | {_n(q, 2)} |")
    A("")
    if not hechas:
        return "\n".join(L) + "\n"
    # --- 3 ---
    A("## 3. Comprobación del modelo 3D: las cargas permanentes")
    A("")
    A("Las cargas permanentes son uniformes a lo largo del conducto: en su "
      "centro, lejos de los extremos, la cáscara trabaja como el pórtico en "
      "deformación plana y tiene que dar lo que el 2D de la app sobre el "
      "mismo k. La rigidez a flexión de la placa es la de la viga por "
      f"1/(1 − ν²) (+4 %), que sobre resortes mueve los esfuerzos unas "
      f"décimas: tolerancia {TOLERANCIA_PERMANENTES * 100:.0f} % del mayor "
      "esfuerzo del caso (M en kN·m/m y V en kN/m en las 12 secciones), "
      "M y V **con signo**: la comprobación fija también el signo de las "
      "lecturas (V13 de las losas va al revés que el cortante de la app y "
      "se le cambia el signo; V23 de las paredes va igual).")
    A("")
    A("**El sesgo de lectura del cortante.** La lectura promedia los dos "
      "elementos que tocan la línea de la sección, cada uno con su cortante "
      "(la cáscara gruesa lo da constante en el elemento, el de su centro). "
      "Donde la carga del miembro empieza o termina justo en la línea —el "
      "agua interior WA arranca en la cara interior de la pared y de la "
      "losa inferior, que son secciones de diseño— el diagrama de V se "
      "quiebra allí y el promedio se queda corto en |q|·Δ/4 (Δ, el lado del "
      "elemento cargado): con WA, " + ", ".join(
          f"{_n(max(sesgo_del_cortante(corridas[o], 'WA', s[0]) for s in corridas[o].secciones), 2)} kN/m en {o}"
          for o in hechas) + ". La cota exacta de ese sesgo con las cargas "
      "de cada miembro es `sesgo_del_cortante`; la columna «sin el sesgo» "
      "la descuenta del |ΔV| (nunca del ΔM, que no lo tiene).")
    A("")
    A("| Obra | k | Caso | Mayor esfuerzo del caso (2D) | Máx. diferencia "
      "3D − 2D | Sin el sesgo de lectura | Relativa | Juicio |")
    A("|---|---|---|---|---|---|---|---|")
    for obra in hechas:
        c = corridas[obra]
        for w in c.modelo["winkler"]:
            for (caso, esc, bruta, neta, rel) in permanentes(
                    c, lect, w["clave"]):
                ju = (JUICIO_COINCIDE if rel <= TOLERANCIA_PERMANENTES
                      else "DIFIERE")
                A(f"| {obra} | {w['clave'].replace('_', ' ')} | {caso} | "
                  f"{_n(esc)} | {_n(bruta, 3)} | {_n(neta, 3)} | "
                  f"{_pct(rel)} | {ju} |")
    A("")
    # --- 4 ---
    A("## 4. La carga viva sola: el ancho que el 3D reparte")
    A("")
    A("La carga viva sin factorar (con IM y m), un vehículo centrado en el "
      "conducto (grupo «centro»), k bajo. «2D» es el pórtico de la app con "
      "el mismo barrido; «3D», el pico en la línea de la sección. «Ancho "
      "efectivo» es la integral del esfuerzo a lo largo del conducto, en el "
      "patrón que da el pico, entre el pico: el ancho de una franja que con "
      "el pico uniforme llevaría lo mismo que el 3D. Si el 3D y el 2D llevan "
      "el mismo total, 3D/2D ≈ w_w / ancho efectivo: el 2D reparte en w_w "
      "y el 3D en el ancho efectivo.")
    A("")
    for obra in hechas:
        c = corridas[obra]
        ww = max(c.w_w.values())
        A(f"**{obra}** (w_w = {_n(ww, 3)} m; la huella de una rueda mide "
          f"{_n(c.modelo['carga_viva']['w_huella_m'], 3)} m a lo largo del "
          "conducto):")
        A("")
        A("| Sección | Esfuerzo | 2D | 3D | 3D/2D | Ancho efectivo 3D (m) "
          "| 3D/2D con k alto |")
        A("|---|---|---|---|---|---|---|")
        v2 = viva_2d(c.ll_barrido["k_bajo"])
        v3 = viva_3d(c, lect, "k_bajo", CENTRO)
        v2a = viva_2d(c.ll_barrido["k_alto"])
        v3a = viva_3d(c, lect, "k_alto", CENTRO)
        for (sec, _m, _s, _t, desc, *_x) in c.secciones:
            for k, etiqueta, comp in (("M_max", "M+ (kN·m/m)", "M_max"),
                                      ("M_min", "M− (kN·m/m)", "M_min"),
                                      ("V", r"\|V\| (kN/m)", "V")):
                a2, a3 = v2[sec][k], v3[sec][k]
                if max(abs(a2), abs(a3)) < UMBRAL_ESFUERZO_MINIMO:
                    continue
                ae = ancho_efectivo(c, lect, "k_bajo", sec, comp)
                # Sin 2D o con un perfil que cambia de signo, el ancho no
                # dice nada.
                ae = ae if (ae and ae[0] > 0
                            and abs(a2) > UMBRAL_ESFUERZO_MINIMO) else None
                A(f"| {desc} | {etiqueta} | {_n(a2)} | {_n(a3)} | "
                  f"{_cociente(abs(a3), abs(a2))} | "
                  f"{_n(ae[0], 2) if ae else '—'} | "
                  f"{_cociente(abs(v3a[sec][k]), abs(v2a[sec][k]))} |")
        A("")
    A("**Por grupo de posiciones** (k bajo; el pico de la carga viva de cada "
      "grupo entre el del grupo «centro»):")
    A("")
    A("| Obra | Sección | Esfuerzo | centro | " + " | ".join(
        g for g in DESCRIPCION_GRUPO if g != CENTRO) + " |")
    A("|---|---|---|---|" + "---|" * (len(DESCRIPCION_GRUPO) - 1))
    for obra in hechas:
        c = corridas[obra]
        base = viva_3d(c, lect, "k_bajo", CENTRO)
        otros = {g: viva_3d(c, lect, "k_bajo", g) for g in GRUPOS[obra]
                 if g != CENTRO}
        for (sec, _m, _s, _t, desc, *_x) in c.secciones:
            for k, etiqueta in (("M_max", "M+"), ("M_min", "M−"),
                                ("V", r"\|V\|")):
                b = base[sec][k]
                if abs(b) < UMBRAL_ESFUERZO_MINIMO:
                    continue
                celdas = [(_cociente(abs(otros[g][sec][k]), abs(b))
                           if g in otros else "—")
                          for g in DESCRIPCION_GRUPO if g != CENTRO]
                A(f"| {obra} | {desc} | {etiqueta} | {_n(abs(b))} | "
                  + " | ".join(celdas) + " |")
    A("")
    # --- 5 ---
    A("## 5. Esfuerzos de diseño (Resistencia I) por metro: el 3D frente a "
      "lo que la app diseña")
    A("")
    A("«App» es lo que la app diseña hoy: la envolvente de Resistencia I "
      "sobre sus apoyos ('reaccion_suelo_portico' = "
      f"{corridas[hechas[0]].reaccion}: la reacción lineal y los resortes del "
      "k bajo y del k alto) con sus posiciones de la carga viva. «2D "
      "barrido» es ese mismo 2D con el barrido del 3D. «3D» es la "
      "envolvente del k bajo y del k alto con la carga viva de los grupos "
      f"que la obra permite ({', '.join(GRUPOS_REALES)}): «pico», en el nudo "
      "más cargado de la línea; «franja», el promedio en 1 m alrededor del "
      "pico. «Resistencia»: M_r de la cara (φM_n del acero adoptado) o V_r "
      f"(φV_c). Juicio: hasta {TOLERANCIA_COINCIDE * 100:.0f} % «coincide»; "
      "más allá, el 3D por debajo deja el 2D «del lado seguro» y por encima "
      "(«3D MAYOR») pide su causa. En V_u el juicio y la diferencia toman "
      "el 3D MÁS la cota de su sesgo de lectura («Sesgo»: el de las cargas "
      "permanentes de la sección 3 y, en la losa superior, el de la carga "
      "viva, q_máx·Δ/4 con la mayor presión de una huella, todos con los "
      "factores de Resistencia I que más lo agrandan): el 3D real queda "
      "entre «3D pico» y «3D pico» + «Sesgo», y el juicio toma el extremo "
      "desfavorable para el 2D.")
    A("")
    resumen = {}
    for obra in hechas:
        c = corridas[obra]
        filas = filas_diseno(c, lect, grupos_reales(obra))
        resumen[obra] = filas
        A(f"### 5.{hechas.index(obra) + 1} {obra}")
        A("")
        A("| Sección | Cara | | App | 2D barrido | 3D pico | 3D franja | "
          "Sesgo | Dif. | Juicio | Resistencia | (3D + sesgo) / resistencia "
          "| Causa |")
        A("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for f in filas:
            A(f"| {f.descripcion} | {f.cara or '—'} | {f.magnitud} | "
              f"{_n(f.app)} | {_n(f.barrido)} | {_n(f.pico)} | "
              f"{_n(f.franja)} | {_n(f.sesgo) if f.cara == '' else '—'} | "
              f"{_pct(f.dif)} | {f.juicio} | {_n(f.resistencia)} | "
              + (_cociente(f.pico + f.sesgo, f.resistencia)
                 if f.resistencia else "—")
              + f" | {f.causa} |")
        A("")
        A("**Con el mismo apoyo** (el efecto 3D aislado: el 2D de la app y el "
          "3D sobre el mismo k, con el mismo barrido, grupo «centro»):")
        A("")
        claves = [w["clave"] for w in c.modelo["winkler"]]
        A("| Sección | Cara | | " + " | ".join(
            f"2D {k.replace('_', ' ')} | 3D {k.replace('_', ' ')} | Dif."
            for k in claves) + " |")
        A("|---|---|---|" + "---|---|---|" * len(claves))
        for f in filas_por_k(c, lect):
            celdas = []
            for k in claves:
                d2, d3 = f["valores"][k]
                celdas += [_n(d2), _n(d3), _pct(diferencia(d2, d3))]
            A(f"| {f['descripcion']} | {f['cara'] or '—'} | {f['magnitud']} | "
              + " | ".join(celdas) + " |")
        A("")
    # --- 6 ---
    A("## 6. Lo que la norma no pide: la rueda junto al extremo y dos "
      "carriles")
    A("")
    A("3.6.1.2.6a manda un solo carril cargado con su m para el tráfico "
      "paralelo al vano (cita `AASHTO_LRFD_9.3.6.1.2.6a#UN_CARRIL`), y la "
      "rueda no pasa más allá de la plataforma. Los grupos «extremo» (la "
      "rueda a 2.0 ft del extremo del conducto, fuera de la plataforma) y "
      "«dos carriles» (m = 1.00) no entran en el diseño; aquí, las "
      "secciones donde cualquiera de ellos sube el 3D de diseño en más de "
      f"{TOLERANCIA_COINCIDE * 100:.0f} %, frente a lo que la app diseña y "
      "a la resistencia.")
    A("")
    A("| Obra | Grupo | Sección | Cara | | App | 3D de diseño | 3D con el "
      "grupo | Con el grupo / de diseño | (3D con el grupo + sesgo) / "
      "resistencia |")
    A("|---|---|---|---|---|---|---|---|---|---|")
    hipoteticos = 0
    for obra in hechas:
        c = corridas[obra]
        base = {(f.seccion, f.cara, f.magnitud): f for f in resumen[obra]}
        for grupo in (EXTREMO, DOS_CARRILES):
            if grupo not in GRUPOS[obra]:
                continue
            for f in filas_diseno(c, lect, grupos_reales(obra) + (grupo,)):
                b = base[(f.seccion, f.cara, f.magnitud)]
                if not f.pico > b.pico * (1 + TOLERANCIA_COINCIDE):
                    continue
                hipoteticos += 1
                A(f"| {obra} | {grupo} | {f.descripcion} | {f.cara or '—'} | "
                  f"{f.magnitud} | {_n(f.app)} | {_n(b.pico)} | "
                  f"{_n(f.pico)} | {_cociente(f.pico, b.pico)} | "
                  + (_cociente(f.pico + f.sesgo, f.resistencia)
                     if f.resistencia else "—") + " |")
    if not hipoteticos:
        A("| — | — | ninguna | | | | | | | |")
    A("")
    # --- 7 ---
    A("## 7. Juicio")
    A("")
    peores = []
    for obra in hechas:
        filas = resumen[obra]
        n = len(filas)
        cuenta = {j: sum(1 for f in filas if f.juicio == j)
                  for j in (JUICIO_COINCIDE, JUICIO_SEGURO, JUICIO_INSEGURO)}
        dc = max((f for f in filas if f.resistencia),
                 key=lambda f: (f.pico + f.sesgo) / f.resistencia)
        peores.append((obra, dc))
        mayores = [f for f in filas if f.juicio == JUICIO_INSEGURO]
        A(f"- **{obra}:** de {n} esfuerzos de diseño, {cuenta[JUICIO_COINCIDE]}"
          f" coinciden, en {cuenta[JUICIO_SEGURO]} el 2D queda del lado "
          f"seguro y en {cuenta[JUICIO_INSEGURO]} el 3D es mayor.")
        for tipo, nombre in (("losa_superior", "losa superior"),
                             ("pared", "paredes"),
                             ("losa_inferior", "losa inferior")):
            fs = [f for f in filas
                  if tipo_de_miembro(corridas[obra], f.seccion) == tipo]
            if not fs:
                continue
            lo, hi = min(f.dif for f in fs), max(f.dif for f in fs)
            A(f"  - {nombre}: el 3D entre {_pct(lo)} y {_pct(hi)} de lo que "
              "la app diseña.")
        if mayores:
            # El exceso que mas pesa: en proporcion de la resistencia, no
            # del esfuerzo (un V pequeño puede doblarse sin importar).
            f = max(mayores, key=lambda f: (f.pico + f.sesgo - f.app)
                    / (f.resistencia or float("inf")))
            A(f"  - El exceso del 3D que más pesa (frente a la resistencia): "
              f"{f.descripcion}, {f.magnitud}"
              f"{' (' + f.cara + ')' if f.cara else ''}: {_n(f.pico)}"
              f"{' + ' + _n(f.sesgo) + ' de sesgo' if f.sesgo else ''} "
              f"frente a {_n(f.app)} ({_pct(f.dif)}).")
        A(f"  - La mayor demanda 3D frente a la resistencia adoptada: "
          f"{dc.descripcion}, {dc.magnitud}"
          f"{' (' + dc.cara + ')' if dc.cara else ''}: "
          f"{_cociente(dc.pico + dc.sesgo, dc.resistencia)}.")
    A("")
    hay_mayores = any(f.juicio == JUICIO_INSEGURO
                      for o in hechas for f in resumen[o])
    cifras = cifras_del_juicio(corridas, lect, hechas, resumen)
    A("**Hacia qué lado.** " + (
        "El 2D de la app NO queda del lado seguro en todas las secciones. "
        "Queda del lado seguro, y con holgura, en la losa inferior y en el "
        "momento exterior de las paredes (salvo su arranque superior, que "
        "coincide): "
        "el 3D reparte a lo largo del conducto lo que el 2D carga en un metro, "
        "porque la losa inferior sobre resortes y las paredes tienen rigidez "
        "longitudinal y llevan la carga de la rueda a todo el conducto "
        f"(anchos efectivos de {cifras['ancho_inferior']} m en la losa "
        f"inferior, sección 4, frente a un w_w de {cifras['w_w']} m). Queda "
        "del lado INSEGURO en la losa superior, la que recibe "
        "la rueda: en el apoyo (M− y V_u junto a la pared)"
        + (f" y, en {cifras['centro_mayor']}, en el M+ del centro"
           if cifras["centro_mayor"] else "")
        + ". Ahí la rueda repartida a través del relleno no se "
        "abre en todo w_w antes de llegar a la pared: el ancho efectivo del "
        "3D junto a la pared es menor que w_w (sección 4: el término "
        "0.06·D_i y el solape de las dos ruedas de un eje ensanchan la "
        "franja del 2D más de lo que la losa reparte en el apoyo), y la "
        f"carga viva sola llega a ser {cifras['viva_apoyo']} veces la del 2D "
        "en el apoyo. Diluida en las cargas permanentes, eso es "
        f"{cifras['diseno_superior']} en el M_u y el V_u de diseño de la "
        "losa superior. El cortante de las paredes también sube en 3D, mucho en "
        "términos relativos porque en 2D casi no existe (la carga es "
        "simétrica), pero queda muy por debajo de su V_r."
        if hay_mayores else
        "El 2D de la app queda del lado seguro o coincide en todas las "
        "secciones."))
    A("")
    A("**El efecto de borde.** " + efecto_de_borde(corridas, lect, hechas,
                                                   resumen))
    A("")
    A("**Contra la resistencia.** " + "; ".join(
        f"{o}: la mayor demanda 3D es el "
        f"{_n(100 * (f.pico + f.sesgo) / f.resistencia, 0)} % de la "
        f"resistencia adoptada ({f.descripcion}, {f.magnitud})"
        for (o, f) in peores) + ". El armado que la app adopta cubre el 3D "
      "en las dos obras; el exceso del 3D se come parte del margen, no lo "
      "agota.")
    A("")
    A("**Lo que se propone (no aplicado).** La app sigue el método de "
      "AASHTO (3.6.1.2.6 con un carril y m = 1.2) y no se cambia aquí. El "
      "3D muestra que ese método queda corto en la losa superior junto a la "
      "pared; la corrección propuesta, sus opciones y lo que falta para "
      "decidirla están en la ficha VE-3D-01 de "
      "`docs/decisiones_diferidas.md`.")
    A("")
    # --- 8 ---
    A("## 8. Cómo repetir el contraste")
    A("")
    A("```")
    A("python -m tests.apoyo.validacion_portico_3d --modelos    # modelos 3D "
      "desde la app")
    A("py -3.14 -m tests.apoyo.sap2000_portico_3d               # SAP2000 "
      "(Python con comtypes)")
    A("python -m tests.apoyo.validacion_portico_3d --escribir   # este "
      "documento")
    A("```")
    A("")
    A("El modelo 3D no depende de las posiciones de la carga viva ni de las "
      "combinaciones de la app (el barrido es el del 3D): si la app solo "
      "cambia eso (la rama del cierre C5 extiende el barrido a todo el "
      "recorrido y aplica la reducción de EH de 3.11.7 solo al M+), basta "
      "`--escribir`, y la columna «App» pasa a ser la nueva. Si cambian las "
      "cargas, la geometría, los k o la longitud, la huella del modelo cambia "
      "y el test pide volver a correr SAP2000 (unas dos horas por obra en "
      "esta PC; `--reusar` abre el `.sdb` ya resuelto del primer k si quedó "
      "en `tests/fixtures/validacion_portico_3d/sap2000/`).")
    A("")
    A("Contrastado el 2026-12-07 con la rama del cierre C4–C6 "
      "(`claude/cierre-c4c6`, 45a14bf, unida a `main` en una copia "
      "temporal): la huella de los dos modelos es la misma, la columna "
      "«App» pasa a ser la del «2D barrido», y el exceso del 3D en la losa "
      "superior no cambia (V_u junto a la pared +9.9 % en 1+100 y +10.6 % en "
      "D1; M_u exterior +10.0 % y +5.4 %): no lo causan las posiciones de "
      "la carga viva sino el reparto 3D.")
    A("")
    # --- 9 ---
    A("## 9. Lo que no se valida")
    A("")
    A("- El cabezal y su unión con el conducto (los extremos van libres) y "
      "las juntas de construcción (el conducto va continuo).")
    A("- La variación del relleno a lo largo del conducto (las cargas "
      "permanentes van uniformes, con el relleno del cruce).")
    A("- El suelo como medio continuo (resortes de Winkler, como la app) y "
      "la reacción lineal del 2D (su límite k → 0).")
    A("- El armado: se comparan esfuerzos; la resistencia es la del acero "
      "que la app adopta.")
    A("")
    return "\n".join(L) + "\n"


def main(argv: Optional[Sequence[str]] = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--modelos" in argv:
        escribir_modelos()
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
