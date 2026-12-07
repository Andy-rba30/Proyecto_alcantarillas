"""
tests/apoyo/sap2000_portico_3d.py
=================================
EL CONDUCTOR DE SAP2000 DEL PORTICO EN 3D (validacion del analisis 2D de la
app contra un modelo de cascaras). Lee los modelos que la app exporta
(`tests/fixtures/validacion_portico_3d/modelo_3d_*.json`,
`python -m tests.apoyo.validacion_portico_3d --modelos`), arma cada conducto
en SAP2000 por su OAPI (comtypes), lo corre con cada modulo de reaccion del
suelo y ESCRIBE las lecturas en
`tests/fixtures/validacion_portico_3d/corrida_sap2000_3d.json`. No toca la
app: solo lee el modelo y escribe lecturas.

Correr (Python con comtypes; en esta PC, el 3.14)::

    py -3.14 -m tests.apoyo.sap2000_portico_3d            # arranca SAP2000 oculto
    py -3.14 -m tests.apoyo.sap2000_portico_3d --pid 5392 # usa esa instancia

Sin `--pid` arranca una instancia NUEVA y oculta (nunca se engancha a una
ventana abierta por el usuario, para no borrarle el modelo) y la cierra al
terminar. Con `--pid` usa la instancia de ese proceso (una que este mismo
conductor dejo abierta) y no la cierra. `--obras 1+100` corre solo esa.
`--reusar` abre el `.sdb` ya resuelto del primer k (en
`tests/fixtures/validacion_portico_3d/sap2000/`, no versionado) en vez de
armarlo y resolverlo de nuevo: rehace solo los nombres (los da este
conductor), comprueba que el modelo abierto es el mismo y sigue con los
demas k.

EL MODELO (uno por obra; se corre una vez por cada k)
-----------------------------------------------------
* Las cuatro caras del marco como CASCARAS GRUESAS (Mindlin, con la
  deformacion por cortante, como el portico de la app sobre resortes),
  sobre los EJES del portico de la app (losas en Z = 0 y Z = h, paredes en
  X = 0 y X = L) y a lo largo de TODO el conducto (Y de 0 a la longitud de
  la app; Y = 0 es la boca de entrada). Extremos libres: el cabezal no se
  modela (sin el, el borde es mas flexible: lado seguro).
* El suelo bajo la losa inferior: un resorte vertical por nudo con su area
  tributaria (k_s por area), como el portico de la app con
  `ApoyoWinkler`, con el k bajo y el k alto de la app. Solo se fijan los
  movimientos horizontales de cuerpo rigido (dos nudos de la losa
  inferior); las cargas horizontales son simetricas.
* Las cargas permanentes, las MISMAS de la app sobre resortes
  (`M8._casos_de_carga(winkler=True)`), uniformes a lo largo del conducto:
  cada carga de miembro (kN/m por metro de marco) es una presion sobre las
  cascaras de ese miembro, con su componente X y Z.
* La carga viva: cada RUEDA como una huella rectangular (el neumatico
  aumentado en LLDF H en cada sentido, 3.6.1.2.6a) con su presion, sobre la
  losa superior; la parte de una huella fuera de la losa no carga el
  conducto. Cada posicion de cada vehiculo es un patron.

LAS LECTURAS
------------
En cada seccion de diseño de la app hay una LINEA de nudos a lo largo del
conducto. En cada nudo: M (M11 en las losas, M22 en las paredes, con el
signo de la app: positivo tracciona la cara interior) y V (V13 en las
losas, V23 en las paredes: el cortante del portico, con el signo de
SAP2000; el generador lo lleva al de la app), promediando los elementos que
llegan al nudo. Por caso permanente, la linea entera; por
grupo de posiciones de la carga viva, la envolvente en cada nudo (M max, M
min, V max, V min, con cero: la carga viva puede no estar) y, en el grupo
«centro», la linea entera del patron que da el pico (para el ancho
efectivo).
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import time
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

RAIZ = Path(__file__).resolve().parents[2]
FIXTURES = RAIZ / "tests" / "fixtures" / "validacion_portico_3d"
CARPETA_SDB = FIXTURES / "sap2000"
SALIDA = FIXTURES / "corrida_sap2000_3d.json"
ARCHIVOS = {"1+100": "1100", "D1": "D1"}

KN_M_C = 6                       # eUnits.kN_m_C
TIPO_OTRO, TIPO_VIVA = 8, 3      # eLoadPatternType
SHELL_GRUESA = 2                 # eShellType.ShellThick (Mindlin)
DIR_X, DIR_Z = 4, 6              # direcciones globales de SetLoadUniform
GRUPO_LINEAS = "LINEAS"
GRUPO_CON_PERFILES = "centro"
DECIMALES = 3                    # de las lecturas escritas (kN·m/m, kN/m)
TOL = 1e-9


def _ok(ret, que: str):
    """Los metodos de la OAPI devuelven 0 si todo fue bien (a veces como el
    ultimo elemento de una lista)."""
    codigo = ret[-1] if isinstance(ret, (list, tuple)) else ret
    if codigo != 0:
        raise RuntimeError(f"SAP2000 devolvio {codigo} en {que}")
    return ret


# ---------------------------------------------------------------------------
# Geometria de las huellas (sin SAP2000: la usan el generador y los tests)
# ---------------------------------------------------------------------------

def rectangulo(cx: float, cy: float, largo: float, ancho: float,
               angulo_grados: float) -> List[Tuple[float, float]]:
    """Los cuatro vertices (antihorario) de la huella centrada en (cx, cy),
    con `largo` en el sentido del transito (a `angulo_grados` del eje X, el
    vano) y `ancho` en el transversal."""
    a = math.radians(angulo_grados)
    ux, uy = math.cos(a), math.sin(a)          # sentido del transito
    nx, ny = -uy, ux                           # transversal
    hl, hw = largo / 2, ancho / 2
    return [(cx - hl * ux - hw * nx, cy - hl * uy - hw * ny),
            (cx + hl * ux - hw * nx, cy + hl * uy - hw * ny),
            (cx + hl * ux + hw * nx, cy + hl * uy + hw * ny),
            (cx - hl * ux + hw * nx, cy - hl * uy + hw * ny)]


def _recortar_semiplano(pol, dentro, corte):
    salida = []
    for k, p in enumerate(pol):
        q = pol[k - 1]
        if dentro(p):
            if not dentro(q):
                salida.append(corte(q, p))
            salida.append(p)
        elif dentro(q):
            salida.append(corte(q, p))
    return salida


def recortar(pol, x0: float, x1: float, y0: float, y1: float):
    """El poligono convexo `pol` recortado al rectangulo [x0,x1]x[y0,y1]
    (Sutherland-Hodgman)."""
    def en_x(v):
        def corte(p, q):
            t = (v - p[0]) / (q[0] - p[0])
            return (v, p[1] + t * (q[1] - p[1]))
        return corte

    def en_y(v):
        def corte(p, q):
            t = (v - p[1]) / (q[1] - p[1])
            return (p[0] + t * (q[0] - p[0]), v)
        return corte
    for dentro, corte in ((lambda p: p[0] >= x0, en_x(x0)),
                          (lambda p: p[0] <= x1, en_x(x1)),
                          (lambda p: p[1] >= y0, en_y(y0)),
                          (lambda p: p[1] <= y1, en_y(y1))):
        pol = _recortar_semiplano(pol, dentro, corte)
        if not pol:
            return []
    return pol


def area(pol) -> float:
    """Area de un poligono (formula del cordon de zapato)."""
    s = 0.0
    for k, p in enumerate(pol):
        q = pol[k - 1]
        s += q[0] * p[1] - p[0] * q[1]
    return abs(s) / 2


def poligonos(huellas) -> List[Tuple[list, float, Tuple[float, float, float,
                                                       float]]]:
    """(vertices, presion, caja) de cada huella [cx, cy, largo, ancho,
    angulo, q]."""
    salida = []
    for (cx, cy, largo, ancho, ang, q) in huellas:
        pol = rectangulo(cx, cy, largo, ancho, ang)
        xs, ys = [p[0] for p in pol], [p[1] for p in pol]
        salida.append((pol, q, (min(xs), max(xs), min(ys), max(ys))))
    return salida


def presiones_de_la_losa(modelo: dict, huellas) -> Dict[Tuple[int, int], float]:
    """{(i, j): presion uniforme equivalente, kPa hacia abajo} de cada
    elemento de la losa superior (i en las estaciones X, j en las Y) bajo
    las huellas: la fuerza de cada huella que cae dentro del elemento,
    repartida en su area. Exacta (recorte de poligonos)."""
    xs = modelo["malla"]["x"]
    ys = modelo["malla"]["y"]
    salida: Dict[Tuple[int, int], float] = {}
    for (pol, q, (bx0, bx1, by0, by1)) in poligonos(huellas):
        for i in range(len(xs) - 1):
            x0, x1 = xs[i], xs[i + 1]
            if x1 <= bx0 or x0 >= bx1:
                continue
            for j in range(len(ys) - 1):
                y0, y1 = ys[j], ys[j + 1]
                if y1 <= by0 or y0 >= by1:
                    continue
                a = area(recortar(pol, x0, x1, y0, y1))
                if a > TOL:
                    salida[(i, j)] = (salida.get((i, j), 0.0)
                                      + q * a / ((x1 - x0) * (y1 - y0)))
    return salida


def fuerza_sobre_la_losa(modelo: dict, huellas) -> float:
    """La fuerza vertical total (kN) que las huellas ponen sobre la losa
    superior, [0, L] x [0, longitud]."""
    xs, ys = modelo["malla"]["x"], modelo["malla"]["y"]
    return sum(q * area(recortar(pol, xs[0], xs[-1], ys[0], ys[-1]))
               for (pol, q, _c) in poligonos(huellas))


def cargas_de_miembro(modelo: dict, miembro: dict, cargas
                      ) -> Dict[int, Tuple[float, float]]:
    """{i: (q_x, q_z)} de cada franja de elementos de `miembro` (i en sus
    estaciones globales) bajo las cargas de la app sobre ese miembro
    ((nombre, s_a, s_b, qx_a, qx_b, qy_a, qy_b), kN/m por metro de marco en
    ejes globales; la y de la app es la Z de SAP2000): la media de la carga
    en la parte del elemento que cubre, por la fraccion cubierta."""
    est = miembro["estaciones"]
    origen, sentido = miembro["origen"], miembro["sentido"]
    salida: Dict[int, Tuple[float, float]] = {}
    for (nombre, sa, sb, qxa, qxb, qya, qyb) in cargas:
        if nombre != miembro["nombre"]:
            continue
        for i in range(len(est) - 1):
            # De la coordenada global del elemento a la abscisa local s.
            s0 = (est[i] - origen) * sentido
            s1 = (est[i + 1] - origen) * sentido
            s0, s1 = min(s0, s1), max(s0, s1)
            lo, hi = max(sa, s0), min(sb, s1)
            if not hi > lo + TOL:
                continue
            f = ((lo + hi) / 2 - sa) / (sb - sa)
            frac = (hi - lo) / (s1 - s0)
            qx = (qxa + (qxb - qxa) * f) * frac
            qz = (qya + (qyb - qya) * f) * frac
            px, pz = salida.get(i, (0.0, 0.0))
            salida[i] = (px + qx, pz + qz)
    return salida


# ---------------------------------------------------------------------------
# SAP2000
# ---------------------------------------------------------------------------

def conectar(pid: Optional[int] = None):
    """(SapObject, arrancado aqui). Sin pid, una instancia nueva y oculta."""
    import comtypes.client
    helper = comtypes.client.CreateObject("SAP2000v1.Helper")
    from comtypes.gen import SAP2000v1
    helper = helper.QueryInterface(SAP2000v1.cHelper)
    if pid is not None:
        sap = helper.GetObjectProcess("CSI.SAP2000.API.SapObject", pid)
        print(f"conectado a SAP2000 (proceso {pid})", flush=True)
        return sap, False
    sap = helper.CreateObjectProgID("CSI.SAP2000.API.SapObject")
    _ok(sap.ApplicationStart(KN_M_C, False, ""), "ApplicationStart")
    print("SAP2000 arrancado (oculto)", flush=True)
    return sap, True


class Modelo3D:
    """El conducto entero en SAP2000: cascaras por miembro, resortes bajo
    la losa inferior y un patron por caso y por posicion de la carga viva."""

    def __init__(self, sap, m: dict, seco: bool = False):
        """`seco`: solo los nombres (de nudos, cascaras y patrones), sin
        tocar SAP2000; para leer un `.sdb` que este conductor ya armo."""
        self.sap, self.M, self.m, self.seco = sap, sap.SapModel, m, seco
        self.ys = m["malla"]["y"]
        self._puntos: Dict[Tuple[float, float, float], str] = {}
        self.areas: Dict[str, Dict[Tuple[int, int], str]] = {}
        self.miembro_de_area: Dict[str, str] = {}
        self.resortes: List[Tuple[str, float]] = []

    # --- geometria ---------------------------------------------------------
    def _punto(self, x: float, y: float, z: float) -> str:
        clave = (round(x, 7), round(y, 7), round(z, 7))
        if clave not in self._puntos:
            nombre = f"J{len(self._puntos) + 1}"
            if self.seco:
                self._puntos[clave] = nombre
                return nombre
            # MergeOff = True: el diccionario ya evita los duplicados, y la
            # busqueda de SAP2000 crece con el modelo (minutos con 17 000).
            r = self.M.PointObj.AddCartesian(x, y, z, "", nombre, "Global",
                                             True, 0)
            self._puntos[clave] = _ok(r, "AddCartesian")[0]
        return self._puntos[clave]

    def _xyz(self, miembro: dict, c: float, y: float):
        """Las coordenadas de un nudo del plano del miembro: `c` es la
        estacion global (X en las losas, Z en las paredes)."""
        if miembro["plano"] == "Z":                    # losa horizontal
            return c, y, miembro["valor"]
        return miembro["valor"], y, c                  # pared vertical

    def armar(self):
        M, m = self.M, self.m
        if self.seco:
            return self._nombres()
        _ok(M.InitializeNewModel(KN_M_C), "InitializeNewModel")
        _ok(M.File.NewBlank(), "NewBlank")
        mat = m["material"]
        _ok(M.PropMaterial.SetMaterial("CONCRETO", 2), "SetMaterial")
        _ok(M.PropMaterial.SetMPIsotropic("CONCRETO", mat["E_kPa"],
                                          mat["nu"], 9.9e-6), "SetMPIsotropic")
        _ok(M.PropMaterial.SetWeightAndMass("CONCRETO", 1, 0.0), "peso 0")
        _ok(M.Analyze.SetActiveDOF([True] * 6), "SetActiveDOF")
        props = {}
        for mi in m["miembros"]:
            t = mi["espesor"]
            nombre = f"CASCARA_{t * 1000:.0f}"
            if nombre not in props:
                _ok(M.PropArea.SetShell_1(nombre, SHELL_GRUESA, True,
                                          "CONCRETO", 0.0, t, t), "SetShell_1")
                props[nombre] = t
            est = mi["estaciones"]
            por = {}
            for i in range(len(est) - 1):
                for j in range(len(self.ys) - 1):
                    a, b = est[i], est[i + 1]
                    y0, y1 = self.ys[j], self.ys[j + 1]
                    # Orden de los nudos: en las losas antihorario visto
                    # desde +Z (eje local 3 = +Z, 1 = +X, 2 = +Y); en las
                    # paredes, +Y y luego +Z (eje 3 = +X, 2 = +Z, 1 = +Y).
                    pts = [self._punto(*self._xyz(mi, a, y0)),
                           self._punto(*self._xyz(mi, b, y0)),
                           self._punto(*self._xyz(mi, b, y1)),
                           self._punto(*self._xyz(mi, a, y1))]
                    if mi["plano"] == "X":
                        pts = [self._punto(*self._xyz(mi, a, y0)),
                               self._punto(*self._xyz(mi, a, y1)),
                               self._punto(*self._xyz(mi, b, y1)),
                               self._punto(*self._xyz(mi, b, y0))]
                    nombre_a = f"{mi['codigo']}_{i:03d}_{j:03d}"
                    r = M.AreaObj.AddByPoint(4, pts, "", nombre, nombre_a)
                    _ok(r, "AddByPoint")
                    por[(i, j)] = r[-2]
                    self.miembro_de_area[r[-2]] = mi["nombre"]
            self.areas[mi["nombre"]] = por
        self._apoyos()
        self._lineas()

    def _nombres(self):
        """Los nombres que `armar` dio a nudos y cascaras, en el mismo
        orden y sin SAP2000 (modo seco)."""
        for mi in self.m["miembros"]:
            est = mi["estaciones"]
            por = {}
            for i in range(len(est) - 1):
                for j in range(len(self.ys) - 1):
                    a, b = est[i], est[i + 1]
                    y0, y1 = self.ys[j], self.ys[j + 1]
                    for c, y in ((a, y0), (b, y0), (b, y1), (a, y1)):
                        self._punto(*self._xyz(mi, c, y))
                    nombre_a = f"{mi['codigo']}_{i:03d}_{j:03d}"
                    por[(i, j)] = nombre_a
                    self.miembro_de_area[nombre_a] = mi["nombre"]
            self.areas[mi["nombre"]] = por
        self._apoyos()
        self._lineas()

    def comprobar_abierto(self):
        """El `.sdb` abierto es el modelo de estos nombres: mismos conteos
        de nudos, cascaras y patrones, y cada nudo en sus coordenadas."""
        M = self.M
        cuentas = {"nudos": (M.PointObj.Count(), len(self._puntos)),
                   "cascaras": (M.AreaObj.Count(),
                                sum(len(a) for a in self.areas.values())),
                   "patrones": (M.LoadPatterns.Count(),
                                len(self.casos) + len(self.vivas) + 1)}
        for que, (sap, aqui) in cuentas.items():
            if sap != aqui:
                raise RuntimeError(f"el .sdb abierto tiene {sap} {que} y el "
                                   f"modelo {aqui}")
        for (x, y, z), nombre in self._puntos.items():
            r = _ok(M.PointObj.GetCoordCartesian(nombre, 0, 0, 0, "Global"),
                    "GetCoordCartesian")
            if max(abs(r[0] - x), abs(r[1] - y), abs(r[2] - z)) > 1e-6:
                raise RuntimeError(f"el nudo {nombre} del .sdb no esta en "
                                   f"({x}, {y}, {z})")

    def _apoyos(self):
        """Un resorte vertical por nudo de la losa inferior, con su area
        tributaria; y los movimientos horizontales de cuerpo rigido."""
        M, m = self.M, self.m
        inf = next(mi for mi in m["miembros"] if mi["tipo"] == "losa_inferior")
        xs, ys = inf["estaciones"], self.ys

        def trib(v, k):
            return (((v[k] - v[k - 1]) / 2 if k > 0 else 0.0)
                    + ((v[k + 1] - v[k]) / 2 if k + 1 < len(v) else 0.0))
        self.resortes = []
        for i, x in enumerate(xs):
            for j, y in enumerate(ys):
                p = self._punto(x, y, inf["valor"])
                self.resortes.append((p, trib(xs, i) * trib(ys, j)))
        x0 = min(xs)
        if self.seco:
            return
        _ok(M.PointObj.SetRestraint(self._punto(x0, ys[0], inf["valor"]),
                                    [True, True, False, False, False, False]),
            "apoyo X Y")
        _ok(M.PointObj.SetRestraint(self._punto(x0, ys[-1], inf["valor"]),
                                    [True, False, False, False, False, False]),
            "apoyo X")

    def poner_resortes(self, ks: float):
        for (p, a) in self.resortes:
            _ok(self.M.PointObj.SetSpring(p, [0, 0, ks * a, 0, 0, 0], 0,
                                          True, True), "SetSpring")

    def _lineas(self):
        """El grupo de los elementos que tocan las lineas de las secciones y
        el mapa nudo -> (seccion, j)."""
        M, m = self.M, self.m
        if not self.seco:
            _ok(M.GroupDef.SetGroup(GRUPO_LINEAS), "SetGroup")
        self.nudo_de_linea: Dict[str, Tuple[int, int]] = {}
        miembros = {mi["nombre"]: mi for mi in m["miembros"]}
        for k, s in enumerate(m["secciones"]):
            mi = miembros[s["miembro"]]
            est = mi["estaciones"]
            i_l = min(range(len(est)), key=lambda i: abs(est[i] - s["coord"]))
            if abs(est[i_l] - s["coord"]) > 1e-6:
                raise RuntimeError(f"la seccion {s['nombre']} no cae en una "
                                   "linea de la malla")
            for j, y in enumerate(self.ys):
                p = self._punto(*self._xyz(mi, est[i_l], y))
                self.nudo_de_linea[p] = (k, j)
            for i in (i_l - 1, i_l):
                if 0 <= i < len(est) - 1 and not self.seco:
                    for j in range(len(self.ys) - 1):
                        _ok(M.AreaObj.SetGroupAssign(
                            self.areas[mi["nombre"]][(i, j)], GRUPO_LINEAS,
                            False, 0), "SetGroupAssign")

    # --- cargas ------------------------------------------------------------
    def cargar(self):
        M, m = self.M, self.m
        self.casos = list(m["casos"])
        if self.seco:
            self.vivas = list(m["patrones"])
            return
        _ok(M.LoadPatterns.SetSelfWTMultiplier("DEAD", 0.0), "DEAD")
        for caso, cargas in m["casos"].items():
            _ok(M.LoadPatterns.Add(caso, TIPO_OTRO, 0.0, True), "patron")
            for mi in m["miembros"]:
                for i, (qx, qz) in cargas_de_miembro(m, mi, cargas).items():
                    for j in range(len(self.ys) - 1):
                        a = self.areas[mi["nombre"]][(i, j)]
                        for d, v in ((DIR_X, qx), (DIR_Z, qz)):
                            if abs(v) > 1e-12:
                                _ok(M.AreaObj.SetLoadUniform(
                                    a, caso, v, d, False, "Global", 0),
                                    "SetLoadUniform")
        sup = next(mi for mi in m["miembros"] if mi["tipo"] == "losa_superior")
        self.vivas = []
        for p in m["patrones"]:
            _ok(M.LoadPatterns.Add(p["patron"], TIPO_VIVA, 0.0, True), "LL")
            for (i, j), q in presiones_de_la_losa(m, p["huellas"]).items():
                _ok(M.AreaObj.SetLoadUniform(self.areas[sup["nombre"]][(i, j)],
                                             p["patron"], -q, DIR_Z, False,
                                             "Global", 0), "SetLoadUniform LL")
            self.vivas.append(p)

    def correr(self, ruta: Path):
        M = self.M
        for caso in ("DEAD", "MODAL"):
            try:
                M.Analyze.SetRunCaseFlag(caso, False)
            except Exception:        # el caso no existe en esta version
                pass
        ruta.parent.mkdir(parents=True, exist_ok=True)
        _ok(M.File.Save(str(ruta)), "Save")
        _ok(M.Analyze.RunAnalysis(), "RunAnalysis")

    # --- lecturas ----------------------------------------------------------
    def _linea(self, caso: str):
        """(M, V) de cada seccion en cada nudo de su linea: listas
        [seccion][j]."""
        R = self.M.Results
        _ok(R.Setup.DeselectAllCasesAndCombosForOutput(), "Deselect")
        _ok(R.Setup.SetCaseSelectedForOutput(caso), "SelCase")
        r = R.AreaForceShell(GRUPO_LINEAS, 2, 0, [], [], [], [], [], [], [],
                             [], [], [], [], [], [], [], [], [], [], [], [],
                             [], [], [], [])
        _ok(r, f"AreaForceShell {caso}")
        n, obj, pel = r[0], r[1], r[3]
        M11, M22, V13, V23 = r[14], r[15], r[20], r[21]
        secs = self.m["secciones"]
        ny = len(self.ys)
        sm = [[0.0] * ny for _ in secs]
        sv = [[0.0] * ny for _ in secs]
        cn = [[0] * ny for _ in secs]
        for k in range(n):
            hit = self.nudo_de_linea.get(pel[k])
            if hit is None:
                continue
            ks, j = hit
            s = secs[ks]
            if self.miembro_de_area.get(obj[k]) != s["miembro"]:
                continue
            if s["componente_M"] == "M11":
                sm[ks][j] += M11[k]
                sv[ks][j] += V13[k]
            else:
                sm[ks][j] += M22[k]
                sv[ks][j] += V23[k]
            cn[ks][j] += 1
        Ms, Vs = [], []
        for ks, s in enumerate(secs):
            if min(cn[ks]) == 0:
                raise RuntimeError(f"linea {s['nombre']} sin lecturas")
            Ms.append([s["signo_M"] * sm[ks][j] / cn[ks][j] for j in range(ny)])
            Vs.append([sv[ks][j] / cn[ks][j] for j in range(ny)])
        return Ms, Vs

    def leer(self) -> dict:
        secs = [s["nombre"] for s in self.m["secciones"]]
        lect = {"casos": {}, "vivas": {}, "perfiles": {}}
        for caso in self.casos:
            Ms, Vs = self._linea(caso)
            lect["casos"][caso] = {n: {"M": _red(Ms[k]), "V": _red(Vs[k])}
                                   for k, n in enumerate(secs)}
        ny = len(self.ys)
        env: Dict[str, list] = {}
        pico: Dict[str, list] = {}
        for p in self.vivas:
            Ms, Vs = self._linea(p["patron"])
            g = p["grupo"]
            if g not in env:
                env[g] = [[[0.0] * ny for _ in range(4)] for _ in secs]
            if g == GRUPO_CON_PERFILES and g not in pico:
                pico[g] = [[None, None, None] for _ in secs]
            for k in range(len(secs)):
                e = env[g][k]
                for j in range(ny):
                    e[0][j] = max(e[0][j], Ms[k][j])
                    e[1][j] = min(e[1][j], Ms[k][j])
                    e[2][j] = max(e[2][j], Vs[k][j])
                    e[3][j] = min(e[3][j], Vs[k][j])
                if g != GRUPO_CON_PERFILES:
                    continue
                for c, (valor, perfil) in enumerate(
                        ((max(Ms[k]), Ms[k]), (min(Ms[k]), Ms[k]),
                         (max(Vs[k], key=abs), Vs[k]))):
                    actual = pico[g][k][c]
                    if actual is None or abs(valor) > abs(actual["valor"]):
                        pico[g][k][c] = {"patron": p["patron"],
                                         "valor": valor, "perfil": perfil}
        for g, por in env.items():
            lect["vivas"][g] = {
                n: {"M_max": _red(por[k][0]), "M_min": _red(por[k][1]),
                    "V_max": _red(por[k][2]), "V_min": _red(por[k][3])}
                for k, n in enumerate(secs)}
        for g, por in pico.items():
            lect["perfiles"][g] = {
                n: {c: {"patron": d["patron"], "valor": round(d["valor"],
                                                              DECIMALES),
                        "perfil": _red(d["perfil"])}
                    for c, d in zip(("M_max", "M_min", "V"), por[k])}
                for k, n in enumerate(secs)}
        return lect


def _red(valores: Iterable[float]) -> List[float]:
    return [round(v, DECIMALES) for v in valores]


def huella_modelo(modelo: dict) -> str:
    """La huella del modelo, la misma que calcula el generador."""
    import hashlib
    texto = json.dumps(modelo, ensure_ascii=False, indent=1,
                       sort_keys=True) + "\n"
    return hashlib.sha1(texto.encode("utf-8")).hexdigest()


def correr_obra(sap, obra: str, archivo: str, reusar: bool = False) -> dict:
    """Arma la obra y la corre con cada k; con `reusar`, abre el `.sdb` ya
    resuelto del primer k y solo corre los demas."""
    ruta = FIXTURES / f"modelo_3d_{archivo}.json"
    m = json.loads(ruta.read_text(encoding="utf-8"))
    t0 = time.time()
    mod = Modelo3D(sap, m, seco=reusar)
    mod.armar()
    t_armar = time.time() - t0
    mod.cargar()
    t_cargar = time.time() - t0 - t_armar
    if reusar:
        sdb = CARPETA_SDB / f"{archivo}_{m['winkler'][0]['clave']}.sdb"
        _ok(mod.M.File.OpenFile(str(sdb)), f"OpenFile {sdb}")
        mod.comprobar_abierto()
        print(f"{obra}: abierto {sdb.name}", flush=True)
    print(f"{obra}: {sum(len(a) for a in mod.areas.values())} cascaras, "
          f"{len(mod._puntos)} nudos, {len(mod.vivas)} posiciones de la carga "
          f"viva; armado {t_armar:.0f} s, cargas {t_cargar:.0f} s", flush=True)
    obra_l = {"modelo_sha1": huella_modelo(m), "y": m["malla"]["y"],
              "cascaras": sum(len(a) for a in mod.areas.values()),
              "nudos": len(mod._puntos), "patrones_vivos": len(mod.vivas),
              "modelos": {}}
    for n_k, w in enumerate(m["winkler"]):
        t1 = time.time()
        if not (reusar and n_k == 0):
            _ok(mod.M.SetModelIsLocked(False), "unlock")
            mod.poner_resortes(w["ks_kN_m3"])
            mod.correr(CARPETA_SDB / f"{archivo}_{w['clave']}.sdb")
        t_correr = time.time() - t1
        lect = mod.leer()
        lect["ks_kN_m3"] = w["ks_kN_m3"]
        # Los tiempos van al registro, no a las lecturas: dependen del equipo.
        print(f"{obra} [{w['clave']}]: analisis {t_correr:.0f} s, lectura "
              f"{time.time() - t1 - t_correr:.0f} s", flush=True)
        obra_l["modelos"][w["clave"]] = lect
    return obra_l


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--pid", type=int, default=None,
                    help="usar la instancia de SAP2000 de ese proceso")
    ap.add_argument("--obras", nargs="*", default=list(ARCHIVOS),
                    help="obras a correr (por omision, las dos)")
    ap.add_argument("--reusar", action="store_true",
                    help="abrir el .sdb ya resuelto del primer k")
    ap.add_argument("--salida", type=Path, default=SALIDA,
                    help="donde escribir las lecturas (por omision, la del "
                         "repositorio); las obras que ya tenga se conservan")
    args = ap.parse_args(argv)
    sap, arrancado = conectar(args.pid)
    version = sap.SapModel.GetVersion()
    try:
        for obra in args.obras:
            lect = correr_obra(sap, obra, ARCHIVOS[obra], args.reusar)
            escribir(args.salida, {obra: lect}, str(version[0]))
            print(f"escrito {args.salida} ({obra})", flush=True)
    finally:
        if arrancado:
            sap.ApplicationExit(False)
    return 0


def escribir(ruta: Path, obras: dict, version: str) -> None:
    """Las lecturas de `obras` en `ruta`, conservando las demas obras que
    ya tenga (se relee al escribir: dos conductores pueden correr a la
    vez, uno por obra)."""
    previo = (json.loads(ruta.read_text(encoding="utf-8"))
              if ruta.exists() else {"obras": {}})
    corrida = {"programa": "SAP2000", "version": version,
               "fecha": _dt.date.today().isoformat(),
               "elemento": "Shell-Thick (Mindlin)",
               "obras": dict(previo.get("obras", {}), **obras)}
    ruta.write_text(json.dumps(corrida, ensure_ascii=False, sort_keys=True,
                               separators=(",", ":")) + "\n",
                    encoding="utf-8", newline="\n")


if __name__ == "__main__":
    raise SystemExit(main())
