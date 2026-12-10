"""
src/modelos/estructural.py
==========================
Fase 8: lo que devuelve M8 (carga viva, marco y portico).

Parte del paquete `src.modelos` (D3, plan de mantenibilidad): los tipos se
mueven sin reescribir y `src.modelos` los reexporta con los mismos nombres.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Optional, Tuple


if TYPE_CHECKING:  # solo anotaciones (cadenas con `from __future__`)
    from src.modelos.memoria import PasoDeMemoria, Verificacion

# ===========================================================================
# --- T-5 --- (cadena T, 2026-11-12) Fase 8: estructural del conducto
# (INF-3.3.5). Lo que M8 devuelve. Viven aqui por la regla de la casa: son
# tipos que fluyen entre M8, la Fase 5 (M5 y el verificador de perfil del
# servicio), el servicio y M11.
# ===========================================================================

@dataclass(frozen=True)
class CargaVivaEnterrada:
    """
    La carga viva HL-93 a la profundidad del conducto (AASHTO LRFD
    3.6.1.2.6, con el HL-93 y el IM del Manual de Puentes). Todo en SI.

    `vehiculo` dice cual de los dos gobernó ("camion" o "tandem"), y
    GOBIERNA EL DE MAYOR EFECTO, no el de mayor presion (auditoria de T-5):
    lo que carga al conducto es la presion por el largo del area cargada que
    cae sobre el --W_L = P_L min(l_w, B_c) en el tubo de concreto, P_L C_L
    F_1 en los flexibles--, y con poco relleno y luz grande el tandem (ejes
    a 4 ft) da menos presion sobre un area mas larga y carga mas. `efecto`
    es el valor de esa medida para el que gobierna, `efecto_descripcion`
    dice cual es, y `candidatos` trae los DOS vehiculos como tuplas
    (vehiculo, P_kN, l_w_m, w_w_m, P_L_kPa, efecto). `P_kN` es la carga de
    las ruedas que interactuan sobre el area `l_w x w_w`. `despreciada` es
    True solo cuando el criterio 'carga_viva_bajo_relleno_alto' toma el
    PERMISO de 3.6.1.2.6a (relleno de mas de 8 ft que ademas supera la luz)
    y entonces `P_L_kPa` vale 0; `en_zona_de_permiso` dice si el relleno
    esta en esa zona, se tome o no el permiso. `paso` es el desarrollo.
    """
    H_m: float
    LLDF: float
    IM_pct: float
    m: float
    vehiculo: str
    P_kN: float
    l_w_m: float
    w_w_m: float
    P_L_kPa: float
    despreciada: bool
    paso: "PasoDeMemoria"
    efecto: float = 0.0
    efecto_descripcion: str = ""
    candidatos: Tuple[Tuple[str, float, float, float, float, float], ...] = ()
    en_zona_de_permiso: bool = False
    # --- VE-4f --- True cuando el relleno hasta la rasante es MENOR de 2.0 ft
    # sobre un tubo de concreto o un marco y la carga viva se reparte en la
    # franja equivalente de AASHTO LRFD 4.6.2.10.2 (3.6.1.2.6a): `w_w_m` es
    # entonces el ancho E de la franja (a lo largo del conducto), `l_w_m` el
    # largo del area cargada a traves de el, `P_kN` la carga de UN eje y
    # `efecto` la medida del consumidor sobre los ejes que caen en el.
    relleno_somero: bool = False


@dataclass(frozen=True)
class DemandaMarco:
    """
    La demanda sobre la losa superior del marco (AASHTO LRFD 12.11) que el
    diseño de la seccion --diferido al expediente-- tiene que cubrir. Es
    una DEMANDA, no una verificacion: no hay resistencia contra que
    compararla mientras la seccion no se diseñe.
    """
    F_e: float
    w_tierra_kPa: float
    w_viva_kPa: float
    w_u_kPa: float
    luz_m: float
    M_u_referencia_kNm_m: float
    pasos: Tuple["PasoDeMemoria", ...]


# ===========================================================================
# --- VE-5 (m8), item 1 del censo --- EL PORTICO DEL MARCO (ficha T5-07)
# ===========================================================================

@dataclass(frozen=True)
class GeometriaPortico:
    """
    El marco como portico cerrado de ejes, para su analisis (AASHTO LRFD
    12.11): `n_celdas` celdas de luz libre `luz_libre_m` y altura libre
    `altura_libre_m`, con los CANTOS SEPARADOS de la losa superior, la
    inferior, las paredes exteriores y los tabiques (decision del dueño,
    censo del 2026-11-20). `cartela_m` es la cartela a 45° de las esquinas
    interiores (0 en el catalogo del proyecto, que no las lleva; el ejemplo
    resuelto de MnDOT §12.5 las tiene de 12 in): el analisis la cuenta como
    canto creciente junto a cada cara.
    """
    n_celdas: int
    luz_libre_m: float
    altura_libre_m: float
    t_losa_superior_m: float
    t_losa_inferior_m: float
    t_pared_m: float
    t_tabique_m: float
    cartela_m: float = 0.0

    def espesor_de_pared(self, j: int) -> float:
        """El canto de la pared j (0 y n_celdas son las exteriores)."""
        return (self.t_pared_m if j in (0, self.n_celdas)
                else self.t_tabique_m)

    @property
    def ejes_x_m(self) -> Tuple[float, ...]:
        """Abscisas de los ejes de las paredes, desde el eje de la izquierda."""
        x = [0.0]
        for j in range(self.n_celdas):
            x.append(x[-1] + self.luz_libre_m
                     + (self.espesor_de_pared(j)
                        + self.espesor_de_pared(j + 1)) / 2)
        return tuple(x)

    @property
    def altura_ejes_m(self) -> float:
        """Distancia entre los ejes de las losas."""
        return (self.altura_libre_m
                + (self.t_losa_superior_m + self.t_losa_inferior_m) / 2)


@dataclass(frozen=True)
class EsfuerzoDeSeccion:
    """
    Los esfuerzos de UNA seccion del portico en un caso de carga o en una
    combinacion, por metro de marco: M positivo TRACCIONA LA CARA INTERIOR
    de la celda (en un tabique, la cara que mira a la celda de su derecha),
    N positivo comprime, V en valor absoluto.
    """
    seccion: str
    miembro: str
    M_kNm_m: float
    V_kN_m: float
    N_kN_m: float


@dataclass(frozen=True)
class DisenoPortico:
    """
    El analisis y el armado del portico del marco (AASHTO LRFD 12.11 y
    Seccion 5). `envolventes` son, por combinacion, los esfuerzos factorados
    de cada seccion con la carga viva en su posicion mas desfavorable para
    cada signo; `armados`, las secciones armadas con el armado del cabezal
    (`M9.diseno_flexion_corte`); `verificaciones`, las suyas (A1 a A6 por
    seccion y cara), que cuentan en el punto como las del cabezal.
    """
    geometria: GeometriaPortico
    casos: Tuple[Tuple[str, Tuple[EsfuerzoDeSeccion, ...]], ...]
    envolventes: Tuple[Tuple[str, str, Tuple[EsfuerzoDeSeccion, ...]], ...]
    armados: Tuple[Any, ...]
    verificaciones: Tuple["Verificacion", ...]
    pasos: Tuple["PasoDeMemoria", ...]
    avisos: Tuple[str, ...] = ()
    diferido: Tuple[str, ...] = ()
    # --- VE-7 lote B, B4 (T5-07 (3)) --- las caras que ninguna combinacion
    # tracciona, con el minimo de retraccion y temperatura de AASHTO 5.10.6
    # que 12.11.5.3.1 manda (`FilaDeArmado`, la fila de reparto del cabezal).
    minimos: Tuple[Any, ...] = ()
    # --- VE-7 lote B, B5 (T5-07 (1)) --- si el portico no cumple: el menor
    # canto UNIFORME de la grilla de 'dimensionamiento_zapata_cabezal' con
    # el que cerraria (la seccion interior fija, el relleno reducido), o
    # None si ninguno hasta el tope fisico; y hasta donde se busco. No se
    # adopta: 'espesor_pared_cajon' mueve la clave, V4, V7 y G1.
    canto_que_cierra_m: Optional[float] = None
    canto_buscado_hasta_m: Optional[float] = None
    # --- VE-7, dictamen Fable (ii-b) --- el acero LONGITUDINAL minimo de
    # 5.10.6 (12.11.5.3.1), una `FilaDeArmado` por miembro y cara; y si el
    # relleno hasta la rasante es menor de 2.0 ft, la distribucion de la losa
    # superior (9.7.3.2) es obligatoria y no esta implementada.
    longitudinales: Tuple[Any, ...] = ()
    distribucion_obligatoria: bool = False
    # --- paso 3 --- la distribucion de 9.7.3.2, una `FilaDeArmado` por celda
    # (la cara interior longitudinal de la losa superior: la misma fila que
    # reemplaza a la de `longitudinales`), vacia con 2.0 ft o mas; y el
    # relleno MAXIMO del perfil de la via con que tambien se combino, None
    # sin perfil.
    distribucion: Tuple[Any, ...] = ()
    relleno_max_m: Optional[float] = None
    # --- segunda auditoria Fable (M-08) --- el f'c con que se armo el
    # portico ('fc_cabezal_mpa', `M9.materiales_del_armado`): el metrado
    # clasifica con el el concreto del marco (Tabla 503-07). Y (m-15) el fy,
    # que la partida 504.A del portico escribe como la de los cabezales.
    fc_mpa: Optional[float] = None
    fy_mpa: Optional[float] = None

    @property
    def cumple(self) -> bool:
        return all(v.cumple for v in self.verificaciones)


@dataclass(frozen=True)
class ResultadoEstructural:
    """
    La Fase 8 de un conducto: las cargas, lo que se eligio (clase, plancha o
    perfil), las verificaciones que deciden si la combinacion EXISTE y el
    relleno maximo con que la eleccion sigue cumpliendo.

    `verificaciones` son las que la Fase 5 suma a su tabla (codigos F8.*):
    deciden, igual que V1 a V10, si el escalon se acepta. `pasos` son los de
    la carga y la seleccion, que no juzgan; `avisos` sube a
    `InformePunto.avisos()`; `diferido` lista lo que de verdad sigue fuera
    del alcance. `seleccion` es el texto de lo elegido ("Clase II",
    "68x13/2.77", ...) y vacio si nada cumple.

    `cota_inferior` es True SOLO en el resultado del HDPE calculado con el
    perfil MINIMO de la Tabla A12-11 de AASHTO LRFD por no haberse declarado
    el del fabricante: sus veredictos no son los de un producto real
    (C12.12.3.2) y por eso ese resultado no llega nunca a la tabla de la
    Fase 5 --`M8.verificar_hdpe` se detiene con `DatoFaltanteError` y lo
    lleva dentro--; se obtiene con `M8.cota_inferior_hdpe`.
    """
    material: str
    H_relleno_m: float
    e_paquete_m: float
    H_total_m: float
    seleccion: str
    relleno_maximo_m: Optional[float]
    verificaciones: Tuple["Verificacion", ...]
    pasos: Tuple["PasoDeMemoria", ...]
    avisos: Tuple[str, ...] = ()
    diferido: Tuple[str, ...] = ()
    demanda_marco: Optional[DemandaMarco] = None
    cota_inferior: bool = False
    # --- VE-5 (m8) --- El analisis y el armado del portico del marco (la
    # etapa `servicio.ETAPA_PORTICO_MARCO`, a expediente); None en los tubos.
    portico: Optional[DisenoPortico] = None
    # --- losas de aproximacion (M8b) --- con la losa portante declarada, las
    # losas de aproximacion y la viga de borde del extremo del barril
    # (`M8b.disenar_losa_portante`); None sin losa portante o en los tubos.
    # Sus verificaciones NO estan en `verificaciones` (no deciden la
    # seccion): las cuenta `InformePunto.verificaciones`, como las del
    # portico.
    losa_portante: Optional["DisenoLosaPortante"] = None

    @property
    def cumple(self) -> bool:
        return all(v.cumple for v in self.verificaciones)


# ===========================================================================
# --- losas de aproximacion y vigas de borde (M8b) --- Lo que exige la losa
# portante: la losa de aproximacion a cada lado (C3.11.6.5) y la viga de
# borde de la losa superior en los extremos del barril (C12.11.2.1 ->
# 4.6.2.1.4), solo con menos de 2.0 ft de relleno.
# ===========================================================================

@dataclass(frozen=True)
class DisenoLosaAproximacion:
    """
    Una losa de aproximacion (la misma a cada lado de la obra): franja
    simplemente apoyada de luz `luz_m` (la longitud menos un ancho de apoyo,
    4.6.2.1.6), de ancho `ancho_m` (la plataforma) y espesor `espesor_m`
    (el primero de 'espesor_losa_aproximacion' con el que cumple). `armado`
    es la cara inferior (`ArmadoDeSeccion`, A1 a A6); `distribucion` y
    `temperatura` son las `FilaDeArmado` del fondo en la otra direccion
    (9.7.3.2) y de la cara superior en las dos (5.10.6). Momentos en
    kN·m/m y cortantes en kN/m, por metro de ancho.
    """
    longitud_m: float
    luz_m: float
    ancho_m: float
    espesor_m: float
    apoyo_m: float
    pavimento_m: float
    franja_interior_m: float
    franja_borde_m: float
    M_u: float
    V_u: float
    M_s: float
    reaccion_u_kn_m: float
    reaccion_s_kn_m: float
    presion_relleno_kpa: float
    quiebre_rad: float
    armado: Any
    distribucion: Any
    temperatura: Any
    espesores_probados: Tuple[float, ...] = ()
    cumple_armado: bool = True
    # --- auditoria Fable 09/12 (M-10) --- la viga de los dos bordes libres
    # (None con el permiso de 5.12.2.1, que no la diseña).
    borde: Optional["DisenoBordeDeLosa"] = None


@dataclass(frozen=True)
class DisenoBordeDeLosa:
    """
    --- auditoria Fable 09/12 (M-10) --- La viga de borde de la losa de
    aproximacion (9.7.1.4): la franja de 4.6.2.1.4b (`ancho_m`) con el canto
    de la losa, sus estribos cerrados de `ramas` ramas de `barra` cada
    `espaciamiento_m` (None sin estribos: V_u no pasa de 0.5·φ·V_c) y sus
    resistencias con el peralte que deja el estribo. Por metro de ancho: kN/m
    y kN·m/m; `Av_s` en mm2 de rama por metro de viga y por metro de ancho.
    """
    ancho_m: float
    canto_m: float
    d_m: float
    d_v_m: float
    M_u: float
    V_u: float
    V_c: float
    V_s: float
    V_r: float
    M_r: float
    Av_s_requerido: float
    Av_s_minimo: float
    Av_s: float
    s_max_m: Optional[float]
    barra: str = ""
    ramas: int = 0
    separacion_ramas_m: Optional[float] = None
    espaciamiento_m: Optional[float] = None
    # La barra principal del borde: la de la losa o, si con el estribo por
    # fuera no cumple, la siguiente del catalogo (`BarraPropuesta`).
    barra_principal: Any = None
    verificaciones: Tuple["Verificacion", ...] = ()

    @property
    def cumple(self) -> bool:
        return all(v.cumple for v in self.verificaciones)

    @property
    def estribos(self) -> str:
        """«estribos Ø 3/8" de 5 ramas @ 0.175 m», o "" sin estribos."""
        if self.espaciamiento_m is None:
            return ""
        return (f"estribos Ø {self.barra}\" de {self.ramas} ramas @ "
                f"{self.espaciamiento_m:.3f} m")


@dataclass(frozen=True)
class DisenoVigaBorde:
    """
    La viga de borde de la losa superior del marco en cada extremo del
    barril (C12.11.2.1 -> 4.6.2.1.4b): la franja de ancho `ancho_m` y el
    canto de la losa, que lleva una linea de ruedas. `armado_positivo` es la
    cara interior (fondo, apoyos simples) y `armado_negativo` la exterior
    (arriba, apoyos empotrados), por metro de ancho de la franja.
    """
    ancho_m: float
    canto_m: float
    luz_m: float
    franja_interior_m: float
    largo_m: float
    M_u_positivo: float
    M_u_negativo: float
    V_u: float
    armado_positivo: Any
    armado_negativo: Any


@dataclass(frozen=True)
class DisenoLosaPortante:
    """
    --- losas de aproximacion (M8b) --- Lo que la losa portante exige: dos
    losas de aproximacion iguales (`losa`) y, con menos de 2.0 ft de
    relleno, la viga de borde en los dos extremos del barril (`viga_borde`,
    None si C12.11.2.1 no la pide). `verificaciones` son las del armado y
    la del quiebre angular; cuentan en el punto (FASE_ESTRUCTURAL).
    """
    id_punto: str
    losa: DisenoLosaAproximacion
    viga_borde: Optional[DisenoVigaBorde]
    relleno_m: float
    fc_mpa: float
    fy_mpa: float
    verificaciones: Tuple["Verificacion", ...]
    pasos: Tuple["PasoDeMemoria", ...]
    avisos: Tuple[str, ...] = ()
    n_losas: int = 2
    n_vigas_borde: int = 2

    @property
    def cumple(self) -> bool:
        return all(v.cumple for v in self.verificaciones)


# --- T-5 --- El mismo estado cuando lo que no alcanza es el metodo de la
# carga viva a traves del relleno de AASHTO LRFD 3.6.1.2.6a (relleno menor
# que el de su dominio). Mismo recurso que T-1: encabezarla con «HDS-5
# 3.24» seria una cita falsa (`MetodoNoEvaluableError.rotulo`).
MOTIVO_METODO_NO_EVALUABLE_ESTRUCTURAL = (
    "método no evaluable (AASHTO LRFD 3.6.1.2.6a)")
