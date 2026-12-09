# -*- coding: utf-8 -*-
"""
M9_cabezal.estratos
===================
Submodulo de Fase 9 (`M9_cabezal`): el suelo de fundacion en DOS ESTRATOS.

--- aud3 B-2 --- Cuando el suelo de fundacion declarado del cabezal es una
capa de reemplazo (`espesor_capa_m`) sobre el terreno natural
(`estrato_inferior`), E1 y E3 con los parametros de la capa solo valen dentro
de la capa. Aqui van las dos filas que faltaban, en los dos marcos:

  E1b  capacidad portante del sistema de dos estratos (AASHTO LRFD
       10.6.3.1.2d y 10.6.3.1.2f);
  E3b  deslizamiento en el contacto entre la capa y el estrato inferior
       (AASHTO LRFD 10.6.3.4, con el factor de suelo sobre suelo).

Con `espesor_capa_m` y sin `estrato_inferior`, las filas no se pueden calcular
y el servicio lo cuenta como condicion del cierre (`servicio.
CONDICION_ESTRATO_INFERIOR`).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import List, Optional, Tuple

from src.constantes_fisicas import GAMMA_AGUA_KN_M3
from src.constantes_normativas import (
    C_DESLIZAMIENTO_10_6_3_4,
    DOS_ESTRATOS_DRENADO_COEFICIENTE,
    DOS_ESTRATOS_HCRIT_COEFICIENTE,
    NUMERAL_DOS_ESTRATOS,
    NUMERAL_PHI_EVENTO_EXTREMO,
    NUMERAL_PHI_MUROS,
    NUMERAL_PHI_ZAPATAS,
    PHI_EVENTO_EXTREMO_11_5_8,
    PHI_MUROS_T11_5_7_1,
    PHI_ZAPATAS_T10_5_5_2_2_1,
)
from src.modelos import (
    CIFRAS_MAGNITUD,
    CombinacionDeEstabilidad,
    CondicionAnalisis,
    DatoInvalidoError,
    EntornoDelCabezal,
    MARCO_ASD,
    MARCO_LRFD,
    Magnitud,
    Verificacion,
)
from src.modulos.M9_cabezal.estabilidad_base import fs_requerido
from src.modulos.M9_cabezal.estabilidad_cargas import (
    CAMPO_CU_ESTRATO,
    CAMPO_ESPESOR_CAPA,
    CAMPO_ESTRATO_INFERIOR,
    CRITERIO_FILA_PHI,
    FILA_PHI_MUROS,
    MOTIVO_CAPA_COHESIVA,
    NUMERAL_9_3_ASD,
    NUMERAL_9_3_LRFD,
    _no_evaluable,
    traza_del_suelo,
)
from src.tolerancias import TOL_UMBRAL_NORMATIVO

CODIGO_PORTANTE_ESTRATOS = "E1b"
CODIGO_DESLIZAMIENTO_CONTACTO = "E3b"


def tiene_dos_estratos(suelo: dict) -> bool:
    """True si el suelo declara la capa Y el estrato que tiene debajo."""
    return (suelo.get(CAMPO_ESPESOR_CAPA) is not None
            and suelo.get(CAMPO_ESTRATO_INFERIOR) is not None)


def falta_el_estrato_inferior(suelo: Optional[dict]) -> bool:
    """
    --- aud3 B-2 --- True si el suelo de fundacion es una capa de espesor
    declarado y nadie declaro lo que hay debajo: E1 y E3 usan la capa como si
    fuera indefinida.
    """
    return (suelo is not None and suelo.get(CAMPO_ESPESOR_CAPA) is not None
            and suelo.get(CAMPO_ESTRATO_INFERIOR) is None)


def analisis_del_estrato_inferior(suelo: dict) -> Tuple[Tuple[str, dict], ...]:
    """
    Los parametros con que se analiza el estrato inferior: los declarados y,
    si trae `c_u_kpa`, tambien los no drenados (phi = 0, c = c_u). AASHTO LRFD
    10.6.3.1.2a pide para los suelos cohesivos el analisis en esfuerzos
    totales y, si pueden ablandarse, tambien en efectivos: rige el menor.
    """
    inferior = suelo[CAMPO_ESTRATO_INFERIOR]
    salida = [("no drenado" if inferior["cohesivo"] else "drenado", inferior)]
    c_u = inferior.get(CAMPO_CU_ESTRATO)
    if c_u is not None:
        salida.append(("no drenado", dict(inferior, cohesivo=True, c_kpa=c_u,
                                          phi_grados=0.0)))
    return tuple(salida)


@dataclass(frozen=True)
class PortanteEnDosEstratos:
    """Lo que entrega `portante_en_dos_estratos`, para la memoria."""

    q_n: float             # kPa, resistencia nominal del sistema
    q_1: float             # kPa, con la capa indefinida
    q_2: float             # kPa, sobre la superficie del estrato inferior
    K: float
    H_s2: float            # m, espesor de la capa bajo la zapata
    H_crit: float          # m, profundidad critica (10.6.3.1.2d-1)
    reparto: float         # exp{2[1 + B/L]·K·tan(phi_1)·H_s2/B}


def portante_en_dos_estratos(*, q_1: float, q_2: float, B: float,
                             H_s2: float, phi_1: float,
                             longitud: Optional[float] = None
                             ) -> PortanteEnDosEstratos:
    """
    q_n, kPa, de una zapata sobre una capa de suelo friccionante (phi_1) de
    espesor `H_s2` apoyada en un estrato distinto (AASHTO LRFD 9.ª ed.,
    10.6.3.1.2d y 10.6.3.1.2f, pags. impresas 10-79 y 10-81):

        H_crit = 3·B·ln(q_1/q_2) / {2·(1 + B/L)}            (10.6.3.1.2d-1)
        K      = (1 - sen²phi_1) / (1 + sen²phi_1)          (10.6.3.1.2f-2)
        q_n    = q_2·exp{2·(1 + B/L)·K·tan(phi_1)·H_s2/B}   (10.6.3.1.2f-1)

    La ec. -1 va con c_1 = 0: la capa es friccionante y E.050 Art. 20 no deja
    sumar cohesion y friccion. `B` y `longitud` son las de la zapata efectiva
    (10.6.3.1.1); sin longitud, zapata corrida (B/L = 0). Si el estrato
    inferior esta mas abajo que H_crit, o es mas resistente que la capa, no
    rige: q_n = q_1.
    """
    if not (B > 0 and H_s2 > 0 and q_1 >= 0 and q_2 >= 0):
        raise DatoInvalidoError(
            CAMPO_ESPESOR_CAPA, valor=(B, H_s2, q_1, q_2),
            motivo="la portante en dos estratos necesita ancho efectivo y "
                   "espesor de capa positivos y resistencias no negativas")
    rB = 0.0 if longitud is None or math.isinf(longitud) \
        else min(B / longitud, 1.0)
    sen2 = math.sin(math.radians(phi_1)) ** 2
    K = (1.0 - sen2) / (1.0 + sen2)
    reparto = math.exp(DOS_ESTRATOS_DRENADO_COEFICIENTE * (1.0 + rB) * K
                       * math.tan(math.radians(phi_1)) * H_s2 / B)
    if not q_2 < q_1:
        return PortanteEnDosEstratos(q_n=q_1, q_1=q_1, q_2=q_2, K=K,
                                     H_s2=H_s2, H_crit=0.0, reparto=reparto)
    H_crit = (math.inf if not q_2 > 0 else
              DOS_ESTRATOS_HCRIT_COEFICIENTE * B * math.log(q_1 / q_2)
              / (2 * (1.0 + rB)))
    q_n = q_1 if H_s2 >= H_crit else min(q_1, q_2 * reparto)
    return PortanteEnDosEstratos(q_n=q_n, q_1=q_1, q_2=q_2, K=K, H_s2=H_s2,
                                 H_crit=H_crit, reparto=reparto)


def _exigir_capa_friccionante(entorno: EntornoDelCabezal, suelo: dict) -> None:
    """La ec. 10.6.3.1.2f-1 es de una capa friccionante sobre otro suelo."""
    if suelo["cohesivo"]:
        raise _no_evaluable(
            f"capacidad portante en dos estratos del cabezal de "
            f"{entorno.extremo}",
            "capa cohesiva sobre otro estrato (AASHTO LRFD 10.6.3.1.2e)",
            MOTIVO_CAPA_COHESIVA, entorno.id_punto)


# ---------------------------------------------------------------------------
# El deslizamiento en el contacto capa-estrato inferior
# ---------------------------------------------------------------------------

def phi_suelo_sobre_suelo(condicion: CondicionAnalisis, fila: str
                          ) -> Tuple[float, str]:
    """
    (phi_tau, fuente) del deslizamiento por un plano de suelo contra suelo:
    Tabla 10.5.5.2.2-1 de AASHTO LRFD («Soil on soil»); con la fila de muros
    declarada, la Tabla 11.5.7-1; bajo sismo, 11.5.8.
    """
    if condicion is CondicionAnalisis.SISMICO:
        return (PHI_EVENTO_EXTREMO_11_5_8["general"],
                NUMERAL_PHI_EVENTO_EXTREMO)
    if fila == FILA_PHI_MUROS:
        return PHI_MUROS_T11_5_7_1["deslizamiento"], NUMERAL_PHI_MUROS
    return (PHI_ZAPATAS_T10_5_5_2_2_1["deslizamiento"]["suelo_sobre_suelo"],
            NUMERAL_PHI_ZAPATAS)


@dataclass(frozen=True)
class CargasEnElContacto:
    """Lo que llega al contacto capa-estrato inferior en UNA combinacion."""

    N: float               # kN/m, la de la zapata mas el peso de la capa
    H: float               # kN/m, la de la zapata mas la inercia de la capa
    peso_capa: float       # kN/m, peso efectivo de la capa bajo la zapata
    inercia: float         # kN/m, k_h por el peso total de la capa


def cargas_en_el_contacto(combo: CombinacionDeEstabilidad, datos: dict,
                          suelo: dict, cota_desplante: float
                          ) -> CargasEnElContacto:
    """
    Las resultantes de `combo` bajadas al contacto, H_s2 bajo el desplante.
    N suma el peso efectivo de la capa en el ancho de la zapata (el
    sobreancho no se cuenta); H, bajo sismo, la inercia k_h·W de la capa.

    LO QUE NO SE CUENTA, y por que. Ni el empuje del terreno de detras sobre
    el canto de la capa ni el pasivo del de delante: el bloque que arrastra
    consigo la cuña de detras es el mecanismo de la estabilidad global (E4),
    que lo analiza con todas las resistencias. Esta fila es la de 10.6.3.4:
    las cargas de la zapata contra la resistencia al corte del suelo que
    tiene debajo.
    """
    t = suelo[CAMPO_ESPESOR_CAPA]
    sumergida = min(max(datos["cota_freatico"] - (cota_desplante - t), 0.0), t)
    total = combo.B * suelo["gamma_kn_m3"] * t
    W = total - combo.B * GAMMA_AGUA_KN_M3 * sumergida
    inercia = ((datos.get("k_h") or 0.0) * total
               if combo.condicion is CondicionAnalisis.SISMICO else 0.0)
    return CargasEnElContacto(N=combo.N + W, H=combo.H + inercia,
                              peso_capa=W, inercia=inercia)


def resistencia_en_el_contacto(inferior: dict, contacto: CargasEnElContacto,
                               B_efectivo: float) -> Tuple[float, str]:
    """
    R_tau nominal en el contacto, kN/m (AASHTO LRFD 10.6.3.4): friccionante,
    N·tan(phi_f) --el plano es de suelo contra suelo--; cohesivo, la menor de
    la cohesion y la mitad del esfuerzo normal sobre el ancho efectivo, que es
    lo que la fuente da para la zapata sobre material granular compactado.
    """
    if not inferior["cohesivo"]:
        C = C_DESLIZAMIENTO_10_6_3_4["vaciado_contra_el_suelo"]
        return (C * contacto.N
                * math.tan(math.radians(inferior["phi_grados"])),
                f"N·tan(phi_f) = {contacto.N:.3f}·tan("
                f"{inferior['phi_grados']:g}°)")
    sigma = contacto.N / B_efectivo if B_efectivo > 0 else 0.0
    q_s = min(inferior["c_kpa"], sigma / 2)
    return (q_s * B_efectivo,
            f"min(c, sigma_v/2)·B' = min({inferior['c_kpa']:g}, "
            f"{sigma / 2:.3f})·{B_efectivo:.3f}")


# ---------------------------------------------------------------------------
# Las filas E1b y E3b
# ---------------------------------------------------------------------------

def filas_del_estrato_inferior(*, entorno: EntornoDelCabezal, datos: dict,
                               suelo: dict, combos: tuple,
                               condicion: CondicionAnalisis, marco: str,
                               decide: bool, sufijo: str, fila_phi: str,
                               herramientas) -> List[Verificacion]:
    """
    E1b y E3b de UN marco. `herramientas` son las funciones de
    `M9_cabezal.estabilidad` que arman las filas de E1 y E3 (la portante
    nominal, la presion de contacto, el armado de la `Verificacion`): se
    reciben para no importar en circulo.
    """
    _exigir_capa_friccionante(entorno, suelo)
    h = herramientas
    g = entorno.geometria
    t = suelo[CAMPO_ESPESOR_CAPA]
    inferior = suelo[CAMPO_ESTRATO_INFERIOR]
    ext = entorno.extremo
    lrfd = marco == MARCO_LRFD
    D_f, D_w, _texto = h.empotramiento(entorno, datos)
    # El EMS declara q_n o q_adm de la CAPA: no dicen nada del estrato.
    capa = {k: v for k, v in suelo.items() if k not in ("q_n_kpa",
                                                        "q_adm_kpa")}
    traza = traza_del_suelo(inferior)
    origen = (f"estrato inferior declarado (`{CAMPO_ESTRATO_INFERIOR}`): "
              f"{traza}")
    mag_inferior = Magnitud(
        "estrato inferior",
        f"phi_f = {inferior['phi_grados']:g} grados, c_f = "
        f"{inferior['c_kpa']:g} kPa, gamma_f = "
        f"{inferior['gamma_kn_m3']:g} kN/m3, "
        + ("cohesivo" if inferior["cohesivo"] else "friccionante"),
        "", origen)
    mag_capa = h.m("H_s2", t, "m", f"espesor de la capa (`{CAMPO_ESPESOR_CAPA}`"
                   f"), phi_1 = {suelo['phi_grados']:g} grados")
    numeral = (NUMERAL_9_3_LRFD if lrfd else NUMERAL_9_3_ASD)
    numeral = f"{numeral}; {NUMERAL_DOS_ESTRATOS}, cabezal de {ext}"
    salida = []

    # --- E1b: capacidad portante en dos estratos ----------------------------
    fs_q = None if lrfd else fs_requerido(verificacion="capacidad_portante",
                                          condicion=condicion)
    peor = None
    for c in combos:
        if c.marco != marco or (not lrfd and c.para != "portante"):
            continue
        presion = h.presion(c, entorno)
        if presion is None:
            return salida    # E1 ya dice que la resultante cae fuera
        servicio = h.servicio(combos, c) if lrfd else c
        q_1, _, det = h.q_nominal(entorno, datos, capa,
                                  presion.ancho_efectivo, servicio)
        for nombre, bajo in analisis_del_estrato_inferior(suelo):
            q_2, _, _ = h.q_nominal(entorno, datos, bajo,
                                    presion.ancho_efectivo, servicio,
                                    bajo_la_base=t)
            dos = portante_en_dos_estratos(
                q_1=q_1, q_2=q_2, B=presion.ancho_efectivo, H_s2=t,
                phi_1=suelo["phi_grados"], longitud=h.longitud(entorno))
            if lrfd:
                phis = h.factores(condicion, bajo["cohesivo"])
                q_adm = phis["portante"] * dos.q_n
            else:
                phis = None
                q_adm = dos.q_n / fs_q
            uso = presion.q_max / q_adm if q_adm > 0 else math.inf
            if peor is None or uso > peor[0]:
                peor = (uso, c, presion, dos, q_adm, nombre, phis)
    _, c1, presion, dos, q_adm, nombre, phis = peor
    minora = (h.m("phi_b", phis["portante"], "-", phis["fuente"]) if lrfd
              else h.m("FS", fs_q, "-", "E.050 Art. 21"))
    salida.append(h.fila(
        fundamento="F9.E1_DOS_ESTRATOS",
        codigo=f"{CODIGO_PORTANTE_ESTRATOS}-{marco}.{sufijo}",
        que=(f"E1b ({marco}), capacidad portante en dos estratos: cabezal de "
             f"{ext}, condicion {condicion.value}"),
        formula=("sigma_v = N / (B - 2e)  <=  "
                 + ("phi_b · q_n" if lrfd else "q_n / FS")
                 + ";  q_n = q_2·exp{2·(1 + B/L)·K·tan(phi_1)·H_s2/B}, sin "
                 "pasar de q_1;  K = (1 - sen²phi_1)/(1 + sen²phi_1)"),
        sustitucion=(
            h.m("N", c1.N, "kN/m", f"suma vertical, «{c1.nombre}»"),
            h.m("B'", presion.ancho_efectivo, "m", "ancho efectivo B - 2e"),
            mag_capa,
            h.m("q_1", dos.q_1, "kPa", "resistencia nominal con la capa "
                "indefinida"),
            h.m("q_2", dos.q_2, "kPa", "resistencia nominal de una zapata "
                "igual sobre la superficie del estrato inferior, a D_f + "
                f"H_s2 = {D_f + t:.3f} m bajo el terreno de delante "
                f"(analisis {nombre})"),
            h.m("K", dos.K, "-", "ec. 10.6.3.1.2f-2"),
            h.m("H_crit", dos.H_crit, "m", "ec. 10.6.3.1.2d-1: el estrato "
                "inferior cuenta si H_s2 < H_crit"),
            h.m("q_n", dos.q_n, "kPa", "ec. 10.6.3.1.2f-1 con c_1 = 0"),
            minora, mag_inferior),
        resultado=h.m("sigma_v", presion.q_max, "kPa", presion.distribucion),
        descripcion_umbral=("resistencia portante del sistema de dos "
                            "estratos, "
                            + ("phi_b·q_n" if lrfd else "q_n/FS")),
        admisible=q_adm, unidad="kPa",
        cita="AASHTO_LRFD_9.10.6.3.1.2d#ESTRATOS",
        aplicacion="EXIGENCIA de la fuente para zapatas, aplicada al cabezal "
                   "por la hipotesis de modelacion",
        criterio=CRITERIO_FILA_PHI if lrfd else None,
        cumple=presion.q_max <= q_adm + TOL_UMBRAL_NORMATIVO,
        margen=q_adm - presion.q_max, decide=decide, numeral=numeral,
        obtenido=presion.q_max,
        nota=("La capa de reemplazo no contiene la cuña de falla de la "
              "zapata: la resistencia la limita el estrato inferior. La "
              "fuente llama q_2 a la de una zapata apoyada en la superficie "
              "de ese estrato; aqui esa superficie esta a D_f + H_s2 bajo el "
              "terreno de delante, y esa es la sobrecarga que se cuenta "
              "(lectura del proyecto)."),
        explicacion_falla="la presion supera la resistencia del estrato "
                          "inferior; capa mas gruesa o zapata mas ancha",
        citas=("AASHTO_LRFD_9.10.6.3.1.2f#DRENADO",
               "AASHTO_LRFD_9.10.6.3.1.2a#QN",
               "AASHTO_LRFD_9.10.6.3.1.2a#COHESIVO")))

    # --- E3b: deslizamiento en el contacto ----------------------------------
    para = ("excentricidad y deslizamiento" if lrfd
            else "volteo y deslizamiento")
    phi_tau, fuente_phi = phi_suelo_sobre_suelo(condicion, fila_phi)
    fs_d = None if lrfd else fs_requerido(verificacion="deslizamiento",
                                          condicion=condicion)
    peor = None
    for c in combos:
        if c.marco != marco or c.para != para:
            continue
        contacto = cargas_en_el_contacto(c, datos, suelo, g.cota_desplante)
        B_ef = max(c.B - 2 * abs(c.excentricidad), 0.0)
        for nombre, bajo in analisis_del_estrato_inferior(suelo):
            R_tau, texto = resistencia_en_el_contacto(bajo, contacto, B_ef)
            capacidad = phi_tau * R_tau if lrfd else R_tau / fs_d
            uso = contacto.H / capacidad if capacidad > 0 else math.inf
            if peor is None or uso > peor[0]:
                peor = (uso, c, contacto, R_tau, texto, capacidad, nombre)
    _, c3, contacto, R_tau, texto, capacidad, nombre = peor
    minora = (h.m("phi_tau", phi_tau, "-", fuente_phi) if lrfd
              else h.m("FS", fs_d, "-", "minimo de E.050"))
    salida.append(h.fila(
        fundamento="F9.E3_CONTACTO",
        codigo=f"{CODIGO_DESLIZAMIENTO_CONTACTO}-{marco}.{sufijo}",
        que=(f"E3b ({marco}), deslizamiento en el contacto de la capa con el "
             f"estrato inferior: cabezal de {ext}, condicion "
             f"{condicion.value}"),
        formula=("H_u  <=  phi_tau·R_tau" if lrfd else "H  <=  R_tau / FS"),
        sustitucion=(
            h.m("N", contacto.N, "kN/m", f"«{c3.nombre}»: {c3.N:.3f} en la "
                f"zapata + {contacto.peso_capa:.3f} de la capa (peso "
                "efectivo)"),
            h.m("R_tau", R_tau, "kN/m", f"{texto} (analisis {nombre})"),
            minora, mag_capa, mag_inferior),
        resultado=h.m("H_u" if lrfd else "H", contacto.H, "kN/m",
                      f"{c3.H:.3f} en la zapata + {contacto.inercia:.3f} de "
                      "inercia de la capa"),
        descripcion_umbral=("resistencia al deslizamiento en el contacto, "
                            + ("phi_tau·R_tau" if lrfd else "R_tau/FS")),
        admisible=capacidad, unidad="kN/m",
        cita="AASHTO_LRFD_9.C10.6.3.4#SUELO",
        aplicacion="la fuente pide la resistencia mas critica entre la del "
                   "suelo y la del contacto con la zapata (E3); el proyecto "
                   "lee la del suelo en la cara de abajo de la capa",
        criterio=CRITERIO_FILA_PHI if lrfd else None,
        cumple=contacto.H <= capacidad + TOL_UMBRAL_NORMATIVO,
        margen=capacidad - contacto.H, decide=decide, numeral=numeral,
        obtenido=contacto.H,
        nota=("El bloque que desliza es el muro con la capa de reemplazo; el "
              "plano, el contacto con el terreno natural. Sin el pasivo de "
              "delante ni el empuje sobre el canto de la capa: el bloque que "
              "arrastra la cuña de detras es el de la estabilidad global "
              "(E4)."),
        explicacion_falla="el empuje supera la resistencia del contacto con "
                          "el estrato inferior; zapata mas ancha",
        citas=("AASHTO_LRFD_9.10.6.3.4#RESISTENCIA",
               "AASHTO_LRFD_9.10.5.5.2.2#T1")))
    return salida
