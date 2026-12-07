"""
tests/apoyo/sap2000_portico.py
==============================
EL CONDUCTOR DE SAP2000 de la validacion estructural. Lee los modelos que
la app exporta (`tests/fixtures/validacion_estructural/modelo_sap2000_*.json`,
`python -m tests.apoyo.validacion_estructural --modelos`), arma cada portico
en SAP2000 por su OAPI (comtypes), lo corre, diseña el acero y ESCRIBE las
lecturas en `tests/fixtures/validacion_estructural/corrida_sap2000.json`.
No toca la app: solo lee el modelo y escribe lecturas.

Correr (Python con comtypes; en esta PC, el 3.14)::

    py -3.14 -m tests.apoyo.sap2000_portico

Si SAP2000 ya esta abierto, se conecta a esa instancia (y crea modelos en
blanco en ella: no se trabaja en la ventana mientras corre); si no, lo
arranca oculto. Los modelos .sdb quedan en
`tests/fixtures/validacion_estructural/sap2000/`.

LOS MODELOS DE CADA OBRA
------------------------
* «app»: el MISMO modelo de la app (M8._ModeloPortico): portico plano de
  ejes, articulacion en el nudo inferior izquierdo y rodillo en el derecho,
  la reaccion lineal del suelo APLICADA como carga en la losa inferior (la
  arma la app en cada caso), sin deformacion por cortante (el area de
  cortante se multiplica por 1000) y sin zonas rigidas. Comprueba el
  analisis: tiene que dar lo mismo.
* «winkler_<ks>»: el portico SOBRE RESORTES (Winkler) con el modulo ks,
  resortes cada ~0.10 m bajo la losa inferior, con la deformacion por
  cortante que SAP2000 trae por defecto. Sin la reaccion aplicada: la losa
  inferior lleva su peso y el agua interior, y el suelo responde. Mide la
  hipotesis de la reaccion lineal de la app.

En cada uno: los casos sin factorar, cada posicion de la carga viva como un
patron, la envolvente de la carga viva (con un patron NULO, para que la
carga viva pueda no estar, como en la app) y las combinaciones de la app
(Resistencia I y Servicio I) como combinaciones lineales; las que reducen
el empuje al 50 % en el positivo de la losa superior (3.11.7) van duplicadas
con EH x 0.5, y esa variante se lee solo en el centro de la losa superior.
El acero lo diseña SAP2000 con «AASHTO Concrete 07» (vigas de 1 m de ancho,
recubrimiento al centro de las barras = h - d de la app).
"""

from __future__ import annotations

import datetime as _dt
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Tuple

RAIZ = Path(__file__).resolve().parents[2]
FIXTURES = RAIZ / "tests" / "fixtures" / "validacion_estructural"
CARPETA_SDB = FIXTURES / "sap2000"
SALIDA = FIXTURES / "corrida_sap2000.json"
OBRAS = (("1+100", "1100"), ("D1", "D1"))

KN_M_C = 6                       # eUnits.kN_m_C
CODIGO_DISENO = "AASHTO Concrete 07"
FACTOR_AREA_CORTANTE_APP = 1000.0
DIR_X, DIR_Z = 4, 6              # direcciones globales de SetLoadDistributed
TIPO_OTRO, TIPO_VIVA = 8, 3      # eLoadPatternType
TOL = 1e-6


def _ok(ret, que: str):
    """Los metodos de la OAPI devuelven 0 si todo fue bien (a veces como el
    ultimo elemento de una lista)."""
    codigo = ret[-1] if isinstance(ret, (list, tuple)) else ret
    if codigo != 0:
        raise RuntimeError(f"SAP2000 devolvio {codigo} en {que}")
    return ret


def conectar():
    import comtypes.client
    helper = comtypes.client.CreateObject("SAP2000v1.Helper")
    from comtypes.gen import SAP2000v1
    helper = helper.QueryInterface(SAP2000v1.cHelper)
    try:
        sap = helper.GetObject("CSI.SAP2000.API.SapObject")
        if sap is not None:
            print("conectado a la instancia abierta de SAP2000")
            return sap, False
    except Exception:            # no hay instancia abierta
        pass
    sap = helper.CreateObjectProgID("CSI.SAP2000.API.SapObject")
    _ok(sap.ApplicationStart(KN_M_C, False, ""), "ApplicationStart")
    print("SAP2000 arrancado")
    return sap, True


# ---------------------------------------------------------------------------
# Construccion del modelo
# ---------------------------------------------------------------------------

def _estaciones(miembro: dict, secciones: List[dict], winkler: bool,
                paso: float) -> List[float]:
    L = miembro["L"]
    est = {0.0, L}
    est |= {s["s"] for s in secciones if s["miembro"] == miembro["nombre"]}
    if winkler and miembro["tipo"] == "losa_inferior":
        n = max(1, math.ceil(L / paso))
        est |= {L * k / n for k in range(1, n)}
    limpias = []
    for e in sorted(est):
        if not limpias or e - limpias[-1] > 1e-6:
            limpias.append(e)
    limpias[-1] = L
    return limpias


def _cubre_todo(c, L: float) -> bool:
    return c[1] <= 1e-9 and c[2] >= L - 1e-9


class Modelo:
    """Un portico en SAP2000: sub-barras por miembro, de i a j como en la
    app, partidas en las estaciones de diseño."""

    def __init__(self, sap, m: dict, variante: str, ks: float = 0.0):
        self.sap, self.M, self.m = sap, sap.SapModel, m
        self.variante, self.ks = variante, ks
        self.winkler = variante != "app"
        self.barras: Dict[str, List[Tuple[str, float, float]]] = {}
        self.L = {mi["nombre"]: mi["L"] for mi in m["miembros"]}

    # --- geometria y materiales ------------------------------------------
    def armar(self):
        M, m = self.M, self.m
        _ok(M.InitializeNewModel(KN_M_C), "InitializeNewModel")
        _ok(M.File.NewBlank(), "NewBlank")
        mat = m["material"]
        _ok(M.PropMaterial.SetMaterial("CONCRETO", 2), "SetMaterial")
        _ok(M.PropMaterial.SetMPIsotropic("CONCRETO", mat["Ec_mpa"] * 1000.0,
                                          0.2, 9.9e-6), "SetMPIsotropic")
        _ok(M.PropMaterial.SetWeightAndMass("CONCRETO", 1, 0.0), "peso 0")
        _ok(M.PropMaterial.SetOConcrete("CONCRETO", mat["fc_mpa"] * 1000.0,
                                        False, 1.0, 1, 2, 0.002219, 0.005,
                                        0.0, 0.0), "SetOConcrete")
        _ok(M.PropMaterial.SetMaterial("A615G60", 6), "SetMaterial acero")
        fy = mat["fy_mpa"] * 1000.0
        _ok(M.PropMaterial.SetMPUniaxial("A615G60", 2.0e8, 1.17e-5),
            "SetMPUniaxial")
        _ok(M.PropMaterial.SetORebar("A615G60", fy, 1.5 * fy, 1.1 * fy,
                                     1.65 * fy, 1, 1, 0.01, 0.09, False),
            "SetORebar")
        _ok(M.Analyze.SetActiveDOF([True, False, True, False, True, False]),
            "SetActiveDOF")
        self._secciones = {}
        for mi in m["miembros"]:
            ests = _estaciones(mi, m["secciones"], self.winkler,
                               m["winkler"]["paso_resortes_m"])
            barras = []
            for k in range(len(ests) - 1):
                s0, s1 = ests[k], ests[k + 1]
                prop = self._propiedad(mi, (s0 + s1) / 2)
                xi = mi["xi"] + (mi["xj"] - mi["xi"]) * s0 / mi["L"]
                yi = mi["yi"] + (mi["yj"] - mi["yi"]) * s0 / mi["L"]
                xj = mi["xi"] + (mi["xj"] - mi["xi"]) * s1 / mi["L"]
                yj = mi["yi"] + (mi["yj"] - mi["yi"]) * s1 / mi["L"]
                nombre = f"{mi['nombre']}__{k:03d}"
                r = M.FrameObj.AddByCoord(xi, 0.0, yi, xj, 0.0, yj, "", prop,
                                          nombre, "Global")
                _ok(r, "AddByCoord")
                barras.append((r[0], s0, s1))
            self.barras[mi["nombre"]] = barras
        self._apoyos()

    def _propiedad(self, mi: dict, s_medio: float) -> str:
        """La seccion de 1 m de ancho y canto t, con el recubrimiento al
        centro de las barras de la seccion de diseño mas cercana: arriba
        (cara +2 de SAP2000) y abajo."""
        m = self.m
        t = mi["espesor"]
        secs = [s for s in m["secciones"] if s["miembro"] == mi["nombre"]]
        sec = min(secs, key=lambda s: abs(s["s"] - s_medio))
        cara_mas2 = _cara_mas2(mi)
        cara_menos2 = "interior" if cara_mas2 == "exterior" else "exterior"

        def cub(cara):
            a = m["armado"].get(f"{sec['nombre']}.{cara}")
            if a is None:
                otra = m["armado"].get(f"{sec['nombre']}."
                                       + ("interior" if cara == "exterior"
                                          else "exterior"))
                a = otra
            if a is None:
                return 0.0673
            return round(t - a["d"], 5)
        ct, cb = cub(cara_mas2), cub(cara_menos2)
        nombre = f"T{t * 1000:.0f}_{ct * 1e4:.0f}_{cb * 1e4:.0f}"
        if nombre not in self._secciones:
            M = self.M
            _ok(M.PropFrame.SetRectangle(nombre, "CONCRETO", t, 1.0),
                "SetRectangle")
            if not self.winkler:
                mods = [1.0, FACTOR_AREA_CORTANTE_APP,
                        FACTOR_AREA_CORTANTE_APP, 1.0, 1.0, 1.0, 1.0, 1.0]
                _ok(M.PropFrame.SetModifiers(nombre, mods), "SetModifiers")
            _ok(M.PropFrame.SetRebarBeam(nombre, "A615G60", "A615G60", ct, cb,
                                         0.0, 0.0, 0.0, 0.0), "SetRebarBeam")
            self._secciones[nombre] = (t, ct, cb)
        return nombre

    def _punto(self, x: float, y: float) -> str:
        r = self.M.PointObj.AddCartesian(x, 0.0, y, "", "", "Global", False, 0)
        return _ok(r, "AddCartesian")[0]

    def _apoyos(self):
        m, M = self.m, self.M
        L = m["geometria"]["ejes_x_m"][-1]
        izq, der = self._punto(0.0, 0.0), self._punto(L, 0.0)
        if not self.winkler:
            _ok(M.PointObj.SetRestraint(izq, [True, False, True, False, False,
                                              False]), "apoyo izq")
            _ok(M.PointObj.SetRestraint(der, [False, False, True, False, False,
                                              False]), "apoyo der")
            return
        # Winkler: un resorte vertical por nudo de la losa inferior, con su
        # ancho tributario (por metro de marco); solo el desplazamiento
        # horizontal de un nudo se fija (las cargas horizontales son
        # simetricas y no lo cargan).
        _ok(M.PointObj.SetRestraint(izq, [True, False, False, False, False,
                                          False]), "apoyo x")
        xs = set()
        for nombre, barras in self.barras.items():
            if not nombre.startswith("losa_inferior"):
                continue
            mi = next(x for x in m["miembros"] if x["nombre"] == nombre)
            for (_b, s0, s1) in barras:
                for s in (s0, s1):
                    xs.add(round(mi["xi"] + (mi["xj"] - mi["xi"]) * s / mi["L"],
                                 9))
        xs = sorted(xs)
        for k, x in enumerate(xs):
            izq_t = (x - xs[k - 1]) / 2 if k > 0 else 0.0
            der_t = (xs[k + 1] - x) / 2 if k + 1 < len(xs) else 0.0
            p = self._punto(x, 0.0)
            _ok(M.PointObj.SetSpring(p, [0, 0, self.ks * (izq_t + der_t),
                                         0, 0, 0], 0, True, True), "SetSpring")

    # --- cargas ------------------------------------------------------------
    def _aplicar(self, patron: str, cargas):
        M = self.M
        for (nombre, sa, sb, qxa, qxb, qya, qyb) in cargas:
            for (barra, s0, s1) in self.barras[nombre]:
                lo, hi = max(sa, s0), min(sb, s1)
                if not hi > lo + 1e-9:
                    continue
                fa, fb = (lo - sa) / (sb - sa), (hi - sa) / (sb - sa)
                for d, (va, vb) in ((DIR_X, (qxa, qxb)), (DIR_Z, (qya, qyb))):
                    v0, v1 = va + (vb - va) * fa, va + (vb - va) * fb
                    if abs(v0) < 1e-12 and abs(v1) < 1e-12:
                        continue
                    _ok(M.FrameObj.SetLoadDistributed(
                        barra, patron, 1, d, lo - s0, hi - s0, v0, v1,
                        "Global", False, False, 0), "SetLoadDistributed")

    def _filtrar(self, caso: str, cargas):
        """En Winkler, fuera las cargas de la losa inferior (la reaccion
        aplicada y, en WA, el agua, que se repone sola); dentro el peso de la
        losa inferior (DC) y el agua sobre ella (WA)."""
        if not self.winkler:
            return cargas
        fuera = [c for c in cargas if not c[0].startswith("losa_inferior")]
        w = self.m["winkler"]
        if caso == "DC":
            for nombre, L in self.L.items():
                if nombre.startswith("losa_inferior"):
                    q = -w["peso_losa_inferior_kPa"]
                    fuera.append([nombre, 0.0, L, 0.0, 0.0, q, q])
        if caso == "WA":
            fuera += w["agua_sobre_losa_inferior"]
        return fuera

    def cargar(self):
        M, m = self.M, self.m
        _ok(M.LoadPatterns.SetSelfWTMultiplier("DEAD", 0.0), "DEAD")
        self.casos = list(m["casos"])
        for caso, cargas in m["casos"].items():
            _ok(M.LoadPatterns.Add(caso, TIPO_OTRO, 0.0, True), "patron")
            self._aplicar(caso, self._filtrar(caso, cargas))
        self.vivas = []
        for v in m["carga_viva"]:
            _ok(M.LoadPatterns.Add(v["patron"], TIPO_VIVA, 0.0, True), "LL")
            self._aplicar(v["patron"], self._filtrar("LL", v["cargas"]))
            self.vivas.append(v["patron"])
        _ok(M.LoadPatterns.Add("NULO", TIPO_OTRO, 0.0, True), "NULO")
        _ok(M.RespCombo.Add("LLENV", 1), "LLENV")
        for p in self.vivas + ["NULO"]:
            _ok(M.RespCombo.SetCaseList("LLENV", 0, p, 1.0), "LLENV lista")
        self.combos = []
        for k, c in enumerate(m["combinaciones"]):
            base = ("R" if c["estado"].startswith("Resistencia") else "S")
            nombre = f"{base}{k + 1}"
            variantes = [(nombre, 1.0)]
            if c["reduce_eh"]:
                variantes.append((nombre + "r",
                                  m["reduccion_eh_centro_losa_superior"]))
            for (nom, f_eh) in variantes:
                _ok(M.RespCombo.Add(nom, 0), "combo")
                for caso, factor in c["factores"].items():
                    if caso not in m["casos"] or abs(factor) < 1e-12:
                        continue
                    f = factor * (f_eh if caso == "EH" else 1.0)
                    _ok(M.RespCombo.SetCaseList(nom, 0, caso, f), "lista")
                if c["f_ll"] > 0:
                    _ok(M.RespCombo.SetCaseList(nom, 1, "LLENV", c["f_ll"]),
                        "lista LL")
                self.combos.append({"sap": nom, "app": c["nombre"],
                                    "estado": c["estado"],
                                    "reducida": nom.endswith("r")})

    def correr(self, ruta: Path):
        ruta.parent.mkdir(parents=True, exist_ok=True)
        _ok(self.M.File.Save(str(ruta)), "Save")
        _ok(self.M.Analyze.RunAnalysis(), "RunAnalysis")

    # --- resultados --------------------------------------------------------
    def _fuerzas(self, nombre: str, es_combo: bool) -> Dict:
        R = self.M.Results
        _ok(R.Setup.DeselectAllCasesAndCombosForOutput(), "Deselect")
        if es_combo:
            _ok(R.Setup.SetComboSelectedForOutput(nombre), "SelCombo")
        else:
            _ok(R.Setup.SetCaseSelectedForOutput(nombre), "SelCase")
        r = R.FrameForce("ALL", 2, 0, [], [], [], [], [], [], [], [], [], [],
                         [], [], [])
        _ok(r, f"FrameForce {nombre}")
        (n, obj, objsta, _e, _es, _lc, step, _sn, P, V2, _V3, _T, _M2,
         M3) = r[:14]
        out: Dict[Tuple[str, str], List[Tuple[float, float, float, float]]] = {}
        for k in range(n):
            paso = (step[k] or "").strip()
            paso = paso if paso in ("Max", "Min") else ""
            out.setdefault((obj[k], paso), []).append(
                (objsta[k], P[k], V2[k], M3[k]))
        return out

    def _en_seccion(self, fuerzas, seccion: dict, paso: str = ""):
        """(M con el signo de la app, |V|, N de compresion) en la seccion."""
        mi = next(x for x in self.m["miembros"]
                  if x["nombre"] == seccion["miembro"])
        s = seccion["s"]
        for (barra, s0, s1) in self.barras[seccion["miembro"]]:
            if abs(s - s0) < 1e-6 or abs(s - s1) < 1e-6:
                if (barra, paso) not in fuerzas and (barra, "") in fuerzas:
                    paso = ""          # combinacion sin envolvente
                if (barra, paso) not in fuerzas:
                    raise KeyError(f"{(barra, paso)}; hay "
                                   f"{sorted({k[1] for k in fuerzas})}")
                filas = fuerzas[(barra, paso)]
                sta = s - s0
                f = min(filas, key=lambda x: abs(x[0] - sta))
                return (signo_m(mi) * f[3], abs(f[2]), -f[1])
        raise KeyError(seccion["nombre"])

    def leer(self) -> dict:
        m = self.m
        lect = {"casos": {}, "combinaciones": {}, "diseno": {}}
        for caso in self.casos:
            f = self._fuerzas(caso, False)
            lect["casos"][caso] = {s["nombre"]: list(self._en_seccion(f, s))
                                   for s in m["secciones"]}
        # La envolvente de la carga viva: M max, M min, |V| max.
        f = self._fuerzas("LLENV", True)
        lect["envolvente_LL"] = {}
        for s in m["secciones"]:
            mx = self._en_seccion(f, s, "Max")
            mn = self._en_seccion(f, s, "Min")
            M1, M2 = mx[0], mn[0]
            lect["envolvente_LL"][s["nombre"]] = [max(M1, M2), min(M1, M2),
                                                  max(mx[1], mn[1])]
        for c in self.combos:
            f = self._fuerzas(c["sap"], True)
            por = {}
            for s in m["secciones"]:
                mx = self._en_seccion(f, s, "Max")
                mn = self._en_seccion(f, s, "Min")
                por[s["nombre"]] = {"M_max": max(mx[0], mn[0]),
                                    "M_min": min(mx[0], mn[0]),
                                    "V_max": max(mx[1], mn[1]),
                                    "N": (mx[2] + mn[2]) / 2}
            lect["combinaciones"][c["sap"]] = {"app": c["app"],
                                               "estado": c["estado"],
                                               "reducida": c["reducida"],
                                               "secciones": por}
        return lect

    # --- diseño ------------------------------------------------------------
    def disenar(self, lect: dict):
        """El acero de flexion (y de cortante) que diseña SAP2000 con AASHTO
        Concrete 07 en cada seccion, en mm2/m, por cara de la app. Dos
        pasadas: sin y con la variante del EH reducido (que solo se lee en
        el centro de la losa superior)."""
        M = self.M
        D = M.DesignConcrete
        _ok(D.SetCode(CODIGO_DISENO), "SetCode")
        resist = [c for c in self.combos if c["estado"].startswith("Resist")]
        con_r = {c["sap"][:-1] for c in resist if c["reducida"]}
        pasadas = [("normal", [c["sap"] for c in resist if not c["reducida"]])]
        if con_r:
            pasadas.append(("reducida", [
                c["sap"] for c in resist
                if c["reducida"] or c["sap"] not in con_r]))
        resultado = {}
        try:
            D.SetComboAutoGenerate(False)
        except Exception:        # la version no lo trae: se apagan abajo
            pass
        todas = list(M.RespCombo.GetNameList(0, [])[1])
        for pasada, usadas in pasadas:
            for nombre in todas:
                D.SetComboStrength(nombre, False)
            for nombre in todas:
                if nombre.startswith("DCON"):
                    M.RespCombo.Delete(nombre)
            todas = list(M.RespCombo.GetNameList(0, [])[1])
            for nombre in usadas:
                _ok(D.SetComboStrength(nombre, True), "SetComboStrength")
            _ok(D.StartDesign(), "StartDesign")
            for s in self.m["secciones"]:
                if con_r and (pasada == "reducida") != bool(s["centro_sup"]):
                    continue
                resultado[s["nombre"]] = self._acero_en(s)
        lect["diseno"] = resultado

    def _acero_en(self, s: dict) -> dict:
        D = self.M.DesignConcrete
        mi = next(x for x in self.m["miembros"] if x["nombre"] == s["miembro"])
        for (barra, s0, s1) in self.barras[s["miembro"]]:
            if abs(s["s"] - s0) < 1e-6 or abs(s["s"] - s1) < 1e-6:
                r = D.GetSummaryResultsBeam(barra, 0, [], [], [], [], [], [],
                                            [], [], [], [], [], [], [], [], 0)
                _ok(r, f"GetSummaryResultsBeam {barra}")
                n, _fr, loc, tc, ta, bc, ba, vc, va = r[:9]
                errores, avisos = r[13], r[14]
                sta = s["s"] - s0
                k = min(range(n), key=lambda i: abs(loc[i] - sta))
                cara_top = _cara_mas2(mi)
                cara_bot = "interior" if cara_top == "exterior" else "exterior"
                return {cara_top: {"As_mm2_m": ta[k] * 1e6, "combo": tc[k]},
                        cara_bot: {"As_mm2_m": ba[k] * 1e6, "combo": bc[k]},
                        "Av_s_mm2_m_m": va[k] * 1e6, "combo_V": vc[k],
                        "error": errores[k], "aviso": avisos[k],
                        "estacion_m": loc[k]}
        raise KeyError(s["nombre"])


def signo_m(mi: dict) -> float:
    """Del M3 de SAP2000 (positivo traccionando la cara -2) al de la app
    (positivo traccionando la cara INTERIOR de la celda). El eje 2 local es
    +Z en las losas y +X en las paredes; la losa superior va de izquierda a
    derecha (cara -2 = abajo = interior), la inferior de derecha a izquierda
    (cara -2 = abajo = exterior), la pared izquierda sube (cara -2 = -X =
    exterior) y la derecha baja (cara -2 = -X = interior)."""
    if mi["tipo"] == "losa_superior":
        return 1.0
    if mi["tipo"] == "losa_inferior":
        return -1.0
    return -1.0 if mi["xi"] < 1e-9 and mi["yj"] > mi["yi"] else 1.0


def _cara_mas2(mi: dict) -> str:
    """La cara de la app que es la +2 de SAP2000 («Top» del diseño)."""
    return "exterior" if signo_m(mi) > 0 else "interior"


def main() -> int:
    from tests.apoyo import validacion_estructural as VE
    sap, arrancado = conectar()
    version = sap.SapModel.GetVersion()
    corrida = {"programa": "SAP2000", "version": str(version[0]),
               "fecha": _dt.date.today().isoformat(),
               "codigo_diseno": CODIGO_DISENO,
               "obras": {}}
    try:
        for obra, archivo in OBRAS:
            ruta = FIXTURES / f"modelo_sap2000_{archivo}.json"
            m = json.loads(ruta.read_text(encoding="utf-8"))
            obra_l = {"modelo_sha1": VE.huella(m), "modelos": {}}
            variantes = [("app", 0.0)] + [(f"winkler_{ks / 1000:.0f}", ks)
                                         for ks in m["winkler"]["ks_kN_m3"]]
            for (var, ks) in variantes:
                print(f"{obra}: modelo {var} ...", flush=True)
                mod = Modelo(sap, m, var, ks)
                mod.armar()
                mod.cargar()
                mod.correr(CARPETA_SDB / f"{archivo}_{var}.sdb")
                lect = mod.leer()
                if var == "app" or ks == m["winkler"]["ks_central_kN_m3"]:
                    mod.disenar(lect)
                lect["ks_kN_m3"] = ks
                obra_l["modelos"][var] = lect
                _ok(mod.M.File.Save(str(CARPETA_SDB / f"{archivo}_{var}.sdb")),
                    "Save")
            corrida["obras"][obra] = obra_l
    finally:
        if arrancado:
            sap.ApplicationExit(False)
    SALIDA.write_text(json.dumps(corrida, ensure_ascii=False, indent=1,
                                 sort_keys=True) + "\n", encoding="utf-8",
                      newline="\n")
    print(f"escrito {SALIDA.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
