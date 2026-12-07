"""
M9_cabezal.caja
===============
--- paso 4 --- La estructura de la CAJA DE ENTRADA (Fase 9), la boca de
entrada que la obra declara en lugar del cabezal con aleros
(`OpcionesDeObra.caja_entrada`, dato externo `caja_entrada_del_punto`).

Reutiliza lo del cabezal y no inventa un procedimiento: las cargas son las
del armado del cabezal en reposo -- el empuje en reposo k_o = 1 - sen phi del
relleno del trasdos ('phi_relleno_trasdos'), la sobrecarga viva de 3.11.6.4
con el piso del Manual de Puentes (`h_eq_sobrecarga_trasdos`) y el agua --,
con los factores de Resistencia I y el modificador de carga del armado del
cabezal en reposo (`_resistencia_i_con_eta` con la fila «En reposo» de la
Tabla 3.4.1-2), y cada seccion se arma con `diseno_flexion_corte`, la misma
funcion que arma la pantalla del cabezal y el portico del marco (A1 a A6).

LECTURAS DEL PROYECTO, declaradas en el paso 9.C.1:
  * cada pared es un voladizo empotrado en la losa de fondo, por metro, con
    su luz del borde al eje de la losa; las esquinas, que la rigidizan, no
    se cuentan (lado conservador del arranque);
  * caja VACIA: el suelo hasta el borde por fuera, en reposo, con la
    sobrecarga viva siempre (aunque la caja quede lejos de la calzada);
  * caja LLENA: el agua hasta el borde por dentro y sin relleno por fuera
    (antes de rellenar, o con el relleno erosionado);
  * la losa de fondo recibe en sus bordes el momento de empotramiento de las
    paredes, constante entre dos paredes iguales; el suelo la empuja hacia
    arriba con el peso de las paredes repartido en la planta
    (`reaccion_bajo_las_paredes`), como viga simplemente apoyada en los ejes
    de pared y en la luz mayor.

LIMITES DECLARADOS: no se suman la traccion axial de la losa, los momentos
de las esquinas de la placa, el agua exterior con el freatico sobre el fondo
de la caja, el sismo ni la flotacion de la caja vacia; y el cabezal de
entrada con aleros se sigue proponiendo y verificando en la Fase 9 (de el
salen la longitud entre cabezales y el refinamiento del control de salida),
aunque el metrado mide la caja en su lugar (M12).
"""

from __future__ import annotations

import math
from typing import List, Optional, Tuple

from src import criterios_adoptados as ca
from src.constantes_fisicas import GAMMA_AGUA_KN_M3
from src.constantes_normativas import TABLA_GAMMA_P_FILAS
from src.modelos import (
    CIFRAS_MAGNITUD,
    CondicionAnalisis,
    DatoInvalidoError,
    DisenoCajaEntrada,
    Magnitud,
    SeccionRectangular,
    SolicitacionDeArmado,
    paso,
)
from src.modulos.M2_material import espesor_pared
from src.modulos.M9_cabezal._criterios import (
    CRITERIO_GAMMA_CONCRETO,
    CRITERIO_PHI_RELLENO,
    FILA_EH_EN_REPOSO,
)
from src.modulos.M9_cabezal.armado_secciones import (
    _procedimiento,
    diseno_flexion_corte,
    materiales_del_armado,
)
from src.modulos.M9_cabezal.empujes import (
    h_eq_sobrecarga_trasdos,
    peso_especifico_relleno,
)
from src.modulos.M9_cabezal.estabilidad_base import factores_de_carga
from src.modulos.M9_cabezal.estabilidad_cargas import _resistencia_i_con_eta
from src.modulos.M9_cabezal.geometria import ancho_exterior_del_conducto
from src.tolerancias import TOL_UMBRAL_NORMATIVO

ELEMENTO_CAJA_ENTRADA = "caja de entrada"
SECCION_PARED_CAJA = "caja_entrada.pared"
SECCION_LOSA_CAJA = "caja_entrada.losa_fondo"
CARA_EXTERIOR_CAJA = "exterior"
CARA_INTERIOR_CAJA = "interior"
CODIGO_PASO_CAJA_CARGAS = "9.C.1"
COMBINACION_CAJA_VACIA = ("Resistencia I, caja vacia: empuje en reposo y "
                          "sobrecarga por fuera")
COMBINACION_CAJA_LLENA = ("Resistencia I, caja llena: agua hasta el borde, "
                          "sin relleno por fuera")
REGIMEN_CAJA = "caja de entrada (voladizo empotrado en la losa de fondo)"


def _finito(x) -> bool:
    return (isinstance(x, (int, float)) and not isinstance(x, bool)
            and math.isfinite(x))


def ancho_del_conducto_en_la_caja(resultado) -> float:
    """
    El ancho que el conducto adoptado (`ResultadoPunto`) pide por dentro de
    la caja, m. El agua pasa de la caja al conducto por la pared de aguas
    abajo, que lo abraza:

    - TUBOS: su ancho exterior, con la separacion entre tubos en paralelo
      (`ancho_exterior_del_conducto`): atraviesan la pared dentro de su vano
      libre;
    - MARCO de n celdas: n·B + (n - 1)·t, las celdas con sus paredes
      interiores; las exteriores del marco pueden seguir las de la caja.
    """
    seccion = resultado.seccion
    if not isinstance(seccion, SeccionRectangular):
        return ancho_exterior_del_conducto(resultado)
    n = resultado.resultado_hidraulico.numero_celdas
    t = espesor_pared(resultado.material, seccion.altura)
    return n * seccion.B + (n - 1) * t


def reaccion_bajo_las_paredes(*, caja, W_pared: float
                              ) -> Tuple[float, float]:
    """
    (q_w, L): la presion del suelo bajo la losa de fondo por el peso de las
    paredes, kPa, SIN FACTORAR, y la luz de la losa entre ejes de pared, m.
    Las cuatro paredes, de peso `W_pared` por metro (kN/m), bajan por su eje,
    de largo 2 (a + l + 2e), y el suelo las sostiene repartidas en la planta
    exterior, (a + 2e)(l + 2e):

        q_w = W_pared · 2 (a + l + 2e) / ((a + 2e)(l + 2e))
        L   = max(a, l) + e

    con a y l el ancho y el largo libres y e el espesor. El peso propio de la
    losa y el agua que la cubre bajan directo al suelo y no la flexan.
    """
    a, l, e = caja.ancho_interior_m, caja.largo_interior_m, caja.espesor_m
    largo_de_paredes = 2 * (a + l + 2 * e)
    planta = (a + 2 * e) * (l + 2 * e)
    return W_pared * largo_de_paredes / planta, max(a, l) + e


def k_o_del_relleno(id_punto: Optional[str] = None) -> Tuple[float, float]:
    """
    (phi, k_o = 1 - sen phi) del relleno que rodea la caja (AASHTO LRFD
    3.11.5.2, el empuje en reposo de la pared que no se desplaza), con el
    angulo del criterio del relleno del trasdos ('phi_relleno_trasdos'): el
    mismo relleno que el del cabezal y el del portico del marco.
    """
    phi = ca.valor(CRITERIO_PHI_RELLENO)
    if not (_finito(phi) and 0 < phi < 90):  # literal-ok: el angulo de friccion esta entre 0 y 90 grados
        raise DatoInvalidoError(
            CRITERIO_PHI_RELLENO, valor=phi, id_punto=id_punto,
            motivo="el angulo de friccion del relleno es un numero entre 0 y "
                   "90 grados")
    return float(phi), 1.0 - math.sin(math.radians(phi))


def esfuerzos_de_la_pared(*, k_o: float, gamma_s: float, h_eq: float,
                          gamma_w: float, H: float) -> dict:
    """
    Momento (kN·m/m) y cortante (kN/m) SIN FACTORAR en el arranque de un
    voladizo de luz H (m), por caso de carga (AASHTO LRFD 3.11.5.2, 3.11.6.4
    y 3.11.3):

        EH  presion k_o·gamma_s·z, triangular:  M = k_o gamma_s H^3/6,
                                                V = k_o gamma_s H^2/2
        LS  presion k_o·gamma_s·h_eq, uniforme: M = k_o gamma_s h_eq H^2/2,
                                                V = k_o gamma_s h_eq H
        WA  presion gamma_w·z, triangular:      M = gamma_w H^3/6,
                                                V = gamma_w H^2/2
    """
    for nombre, x in (("k_o", k_o), ("gamma_s", gamma_s), ("h_eq", h_eq),
                      ("gamma_w", gamma_w), ("H", H)):
        if not (_finito(x) and x >= 0):
            raise DatoInvalidoError(
                nombre, valor=x,
                motivo="dato de la pared de la caja: numero finito y no "
                       "negativo")
    return {
        "EH": (k_o * gamma_s * H ** 3 / 6, k_o * gamma_s * H ** 2 / 2),  # literal-ok: triangulo, resultante a H/3
        "LS": (k_o * gamma_s * h_eq * H ** 2 / 2,  # literal-ok: rectangulo, resultante a H/2
               k_o * gamma_s * h_eq * H),
        "WA": (gamma_w * H ** 3 / 6, gamma_w * H ** 2 / 2),  # literal-ok: triangulo, resultante a H/3
    }


def disenar_caja_entrada(*, punto, caja, cota_fondo: float,
                         ancho_conducto_m: Optional[float] = None,
                         alto_conducto_m: Optional[float] = None
                         ) -> DisenoCajaEntrada:
    """
    La estructura de la caja de entrada del punto (Fase 9; AASHTO LRFD
    3.11.5.2, 3.11.6.4, 3.11.3 y Tablas 3.4.1-1 y 3.4.1-2; armado por
    AASHTO LRFD Seccion 5 con `diseno_flexion_corte`): la pared y la losa de
    fondo, cada una en sus dos caras, por metro.

        caja vacia  M_u = eta (gamma_EH,reposo EH + gamma_LS LS)   cara exterior
        caja llena  M_u = eta gamma_WA WA                          cara interior
        losa        cara exterior: el M_u de la esquina vacia
                    cara interior: el de la esquina llena + eta gamma_DC q_w L^2/8
                    V_u = eta gamma_DC q_w L/2  (`reaccion_bajo_las_paredes`)

    con la luz H del borde al eje de la losa de fondo (H = borde - fondo +
    e/2). Las lecturas y los limites, en el docstring del modulo y en el
    paso 9.C.1.

    Se detiene con `DatoInvalidoError` si el borde no queda sobre el fondo o
    si la caja no tiene, por dentro, el ancho y el alto del conducto que
    entrega (`ancho_conducto_m`: `ancho_del_conducto_en_la_caja`;
    `alto_conducto_m`: su altura interior), y con `CriterioPendienteError`
    en los criterios del relleno y del armado del cabezal que falten.
    """
    if not _finito(cota_fondo):
        raise DatoInvalidoError("cota_fondo", valor=cota_fondo,
                                id_punto=punto.id,
                                motivo="cota del fondo de la caja: numero "
                                       "finito")
    H_libre = caja.cota_borde - cota_fondo
    if not H_libre > TOL_UMBRAL_NORMATIVO:
        raise DatoInvalidoError(
            "caja_entrada_del_punto.cota_borde_msnm", valor=caja.cota_borde,
            id_punto=punto.id,
            motivo=f"el borde de la caja tiene que quedar sobre su fondo "
                   f"({cota_fondo:.3f} msnm, la entrada del conducto)")
    for nombre, medida, del_conducto in (
            ("ancho_interior_m", caja.ancho_interior_m, ancho_conducto_m),
            ("altura libre (borde - fondo)", H_libre, alto_conducto_m)):
        if del_conducto is not None and \
                medida < del_conducto - TOL_UMBRAL_NORMATIVO:
            raise DatoInvalidoError(
                f"caja_entrada_del_punto.{nombre}", valor=medida,
                id_punto=punto.id,
                motivo=f"la caja no tiene por dentro la medida del conducto "
                       f"que entrega ({del_conducto:.3f} m): el agua no "
                       "pasa a el")
    e = caja.espesor_m
    H = H_libre + e / 2  # literal-ok: la luz del voladizo llega al eje de la losa de fondo
    phi, k_o = k_o_del_relleno(punto.id)
    gamma_s = peso_especifico_relleno()
    gamma_c = ca.valor(CRITERIO_GAMMA_CONCRETO)
    h_eq = h_eq_sobrecarga_trasdos(altura_muro_total=H_libre + e)
    g = factores_de_carga("Resistencia I")
    reposo = TABLA_GAMMA_P_FILAS[FILA_EH_EN_REPOSO]
    f, _minimos = _resistencia_i_con_eta(g, reposo["max"])
    es = esfuerzos_de_la_pared(k_o=k_o, gamma_s=gamma_s, h_eq=h_eq,
                               gamma_w=GAMMA_AGUA_KN_M3, H=H)
    M_ext = f["EH"] * es["EH"][0] + f["LS"] * es["LS"][0]
    V_ext = f["EH"] * es["EH"][1] + f["LS"] * es["LS"][1]
    M_int, V_int = f["WA"] * es["WA"][0], f["WA"] * es["WA"][1]
    Ms_ext, Ms_int = es["EH"][0] + es["LS"][0], es["WA"][0]
    W_pared = gamma_c * e * H_libre
    q_w, L_losa = reaccion_bajo_las_paredes(caja=caja, W_pared=W_pared)
    M_losa_q = q_w * L_losa ** 2 / 8  # literal-ok: viga simplemente apoyada, qL^2/8
    V_losa = f["DC"] * q_w * L_losa / 2
    M_losa_int = M_int + f["DC"] * M_losa_q
    proc = _procedimiento()

    def _sol(nombre: str, M: float, V: float) -> SolicitacionDeArmado:
        return SolicitacionDeArmado(
            combinacion=nombre, condicion=CondicionAnalisis.ESTATICO, M_u=M,
            V_u=V, phi_flexion=proc["phi_flexion"],
            phi_corte=proc["phi_corte"], M_u_cedente=M, V_u_cedente=V)

    secciones = (
        (SECCION_PARED_CAJA, CARA_EXTERIOR_CAJA,
         "arranque de la pared de la caja", False,
         _sol(COMBINACION_CAJA_VACIA, M_ext, V_ext), Ms_ext, False),
        (SECCION_PARED_CAJA, CARA_INTERIOR_CAJA,
         "arranque de la pared de la caja", False,
         _sol(COMBINACION_CAJA_LLENA, M_int, V_int), Ms_int, False),
        (SECCION_LOSA_CAJA, CARA_EXTERIOR_CAJA,
         "losa de fondo de la caja junto a la pared", True,
         _sol(COMBINACION_CAJA_VACIA, M_ext, V_losa), Ms_ext, True),
        (SECCION_LOSA_CAJA, CARA_INTERIOR_CAJA,
         "losa de fondo de la caja: esquina mas centro de la luz", True,
         _sol(COMBINACION_CAJA_LLENA, M_losa_int, V_losa),
         Ms_int + M_losa_q, False),
    )
    armados = []
    for clave, cara, desc, es_zapata, sol, M_s, contra in secciones:
        armados.append(diseno_flexion_corte(
            solicitaciones=(sol,), espesor=e, elemento=ELEMENTO_CAJA_ENTRADA,
            clave=f"{clave}.{cara}", seccion=desc, cara=cara,
            es_zapata=es_zapata, momento_servicio=M_s,
            contra_el_suelo=contra, regimen=REGIMEN_CAJA, id_punto=punto.id))
    p = _paso_de_cargas(caja=caja, cota_fondo=cota_fondo, H_libre=H_libre,
                        H=H, phi=phi, k_o=k_o, gamma_s=gamma_s, h_eq=h_eq,
                        gamma_c=gamma_c, f=f, es=es, M_ext=M_ext,
                        V_ext=V_ext, M_int=M_int, V_int=V_int,
                        q_w=q_w, L_losa=L_losa, M_losa_int=M_losa_int,
                        V_losa=V_losa)
    avisos: List[str] = [
        f"Caja de entrada de {punto.id}: la Fase 9 sigue proponiendo y "
        "verificando el cabezal de entrada con aleros (de el salen la "
        "longitud entre cabezales y el refinamiento del control de salida); "
        "el metrado mide la caja en su lugar. La caja no suma el agua "
        "exterior con el freatico sobre su fondo, el sismo ni su flotacion "
        "vacia (paso 9.C.1)"]
    for a in armados:
        avisos.extend(x for x in a.avisos if x not in avisos)
    mat = materiales_del_armado()
    return DisenoCajaEntrada(
        id_punto=punto.id, caja=caja, cota_fondo=cota_fondo,
        altura_libre_m=H_libre, altura_pared_m=H, k_o=k_o, h_eq_m=h_eq,
        armados=tuple(armados), fc_mpa=mat["fc"], fy_mpa=mat["fy"],
        verificaciones=tuple(v for a in armados for v in a.verificaciones),
        pasos=(p,) + tuple(x for a in armados for x in a.pasos),
        avisos=tuple(avisos))


def _paso_de_cargas(*, caja, cota_fondo, H_libre, H, phi, k_o, gamma_s,
                    h_eq, gamma_c, f, es, M_ext, V_ext, M_int, V_int,
                    q_w, L_losa, M_losa_int, V_losa):
    """El paso 9.C.1: las cargas de la caja, factoradas, con sus lecturas."""
    return paso(
        "F9.CAJA_ENTRADA", codigo=CODIGO_PASO_CAJA_CARGAS,
        que="Caja de entrada: esfuerzos de la pared y de la losa de fondo",
        formula=("H = borde - fondo + e/2;  caja vacia: M_u = eta (gamma_EH "
                 "k_o gamma_s H^3/6 + gamma_LS k_o gamma_s h_eq H^2/2);  caja "
                 "llena: M_u = eta gamma_WA gamma_w H^3/6;  losa: q_w = "
                 "gamma_c e (borde - fondo) 2 (a + l + 2e) / ((a + 2e) "
                 "(l + 2e)), L = max(a, l) + e; cara exterior el M_u de la "
                 "esquina vacia, cara interior el de la esquina llena + eta "
                 "gamma_DC q_w L^2/8, V_u = eta gamma_DC q_w L/2"),
        formula_cita_id="AASHTO_LRFD_9.3.11.5.2#K0",
        citas_textuales=("AASHTO_LRFD_9.3.11.5.2#K0",
                         "AASHTO_LRFD_9.3.11.6.4", "MP.2.4.2.2#SOBRECARGA",
                         "AASHTO_LRFD_9.T3.11.6.4-1", "AASHTO_LRFD_9.3.11.3",
                         "AASHTO_LRFD_9.T3.4.1-1", "AASHTO_LRFD_9.T3.4.1-2"),
        sustitucion=(
            Magnitud("borde / fondo", f"{caja.cota_borde:.3f} / "
                     f"{cota_fondo:.3f}", "msnm", "caja declarada "
                     "(`caja_entrada_del_punto`) / entrada del conducto"),
            Magnitud("e", caja.espesor_m, "m", "espesor de pared y losa, "
                     "declarado", cifras=CIFRAS_MAGNITUD),
            Magnitud("H", H, "m", f"luz del voladizo: {H_libre:.3f} m libres "
                     "mas media losa", cifras=CIFRAS_MAGNITUD),
            Magnitud("phi / k_o", f"{phi:g} / {k_o:.3f}", "",
                     f"'{CRITERIO_PHI_RELLENO}' [A]; k_o = 1 - sen phi "
                     "(3.11.5.2)"),
            Magnitud("gamma_s", gamma_s, "kN/m3", "peso especifico del "
                     "relleno", cifras=CIFRAS_MAGNITUD),
            Magnitud("h_eq", h_eq, "m", "sobrecarga viva (3.11.6.4 y el piso "
                     "del Manual de Puentes 2.4.2.2)",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("gamma_c", gamma_c, "kN/m3", "peso especifico del "
                     "concreto", cifras=CIFRAS_MAGNITUD),
            Magnitud("eta·gamma EH / LS / WA / DC",
                     f"{f['EH']:.3f} / {f['LS']:.3f} / {f['WA']:.3f} / "
                     f"{f['DC']:.3f}", "", "Resistencia I con el empuje en "
                     "reposo (Tabla 3.4.1-2) y el modificador de carga, los "
                     "del armado del cabezal en reposo"),
            Magnitud("M EH / LS / WA", f"{es['EH'][0]:.2f} / "
                     f"{es['LS'][0]:.2f} / {es['WA'][0]:.2f}", "kN·m/m",
                     "sin factorar, en el arranque"),
            Magnitud("M_u vacia / llena", f"{M_ext:.2f} / {M_int:.2f}",
                     "kN·m/m", f"pared; V_u {V_ext:.2f} / {V_int:.2f} kN/m"),
            # --- arreglos de fallas --- una magnitud por unidad: el par
            # «kPa / m» se leia como un cociente en la guardia dimensional.
            Magnitud("q_w", q_w, "kPa", "reaccion del suelo bajo el peso de "
                     "las paredes, repartida en la planta exterior",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("L", L_losa, "m", "luz de la losa entre ejes de pared, "
                     "la mayor", cifras=CIFRAS_MAGNITUD),
            Magnitud("losa M_u interior", M_losa_int, "kN·m/m",
                     "esquina llena + centro de la luz",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("losa V_u", V_losa, "kN/m", "el cortante en el apoyo",
                     cifras=CIFRAS_MAGNITUD)),
        resultado=Magnitud("M_u", max(M_ext, M_int, M_losa_int), "kN·m/m",
                           "el mayor momento factorado de la pared y de la "
                           "losa", cifras=CIFRAS_MAGNITUD),
        nota_del_proyecto=(
            "Lecturas del proyecto: cada pared es un voladizo empotrado en "
            "la losa de fondo, por metro, con su luz hasta el eje de la "
            "losa; las esquinas, que la rigidizan, no se cuentan (lado "
            "conservador del arranque). Caja vacia: el suelo hasta el borde "
            "por fuera, en reposo, con la sobrecarga viva siempre, aunque la "
            "caja quede lejos de la calzada. Caja llena: el agua hasta el "
            "borde por dentro y sin relleno por fuera (antes de rellenar, o "
            "con el relleno erosionado). La losa de fondo recibe en sus "
            "bordes el momento de empotramiento de las paredes, constante "
            "entre dos paredes iguales; el suelo la empuja hacia arriba con "
            "el peso de las paredes repartido en la planta (su propio peso y "
            "el agua que la cubre bajan directo al suelo) y se la toma como "
            "viga simplemente apoyada en los ejes de pared, en la luz mayor "
            "(una losa en dos direcciones tiene menos momento). En la cara "
            "interior se suman el momento de la esquina llena y el del "
            "centro de la luz, del mismo signo; en la exterior el de la "
            "esquina vacia, del que el del centro resta y no se descuenta. "
            "No se cuentan la traccion axial de la losa (el empuje de las "
            "paredes), los momentos de las esquinas de la placa, el agua "
            "exterior con el freatico sobre el fondo, el sismo ni la "
            "flotacion de la caja vacia. Factor del empuje en reposo: "
            f"{_reposo_texto()}."))


def _reposo_texto() -> str:
    """El par (maximo / minimo) de la fila «En reposo» de la Tabla 3.4.1-2."""
    fila = TABLA_GAMMA_P_FILAS[FILA_EH_EN_REPOSO]
    return f"{fila['max']:g} / {fila['min']:g} (Tabla 3.4.1-2, «En reposo»)"
