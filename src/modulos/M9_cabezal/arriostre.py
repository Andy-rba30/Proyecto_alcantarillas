# -*- coding: utf-8 -*-
"""
M9_cabezal.arriostre
====================
Submodulo de Fase 9 (`M9_cabezal`): la losa que arriostra los aleros.

--- cierre de E4/E5 (D1) --- Con la losa de entrega monolitica con las
zapatas de los aleros, la boca trabaja en U («U-wall», USACE EM 1110-2-2902
3-5.f): los dos aleros empujan uno contra otro a traves de la losa, y la base
de cada uno ya no tiene que resistir esa parte del empuje. Si ademas la losa y
el cabezal van unidos a un marco de concreto con acero longitudinal continuo,
los dos extremos --que empujan en sentidos opuestos-- se sujetan por el.

Que cambia, y que no:

  * la parte de H que se queda en la base de cada muro
    (`fraccion_en_la_base`), que es la que entra en E1 (inclinacion de la
    carga), E1b, E3 y E3b. N, los momentos y la excentricidad no cambian: la
    reaccion de la losa esta por encima de la base y estabiliza, y no se
    cuenta;
  * una franja del alero a la que la losa no llega sigue con su H entera.

Y lo que la losa toma tiene que ir a alguna parte, que es lo que verifican las
dos filas nuevas:

  LA1  equilibrio del conjunto: lo que un alero empuja de mas sobre el otro
       (y, sin marco que lo sujete, lo que sale en el sentido del eje) contra
       la friccion bajo las zapatas;
  LA2  el tirante: lo que cada extremo empuja hacia afuera contra el acero
       longitudinal del marco (AASHTO LRFD 5.6.6.1).

La flexion y la flotacion de la losa y sus uniones NO se calculan: el dato
exige el documento donde estan.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import List, Optional, Sequence, Tuple

from src import criterios_adoptados as ca
from src.constantes_normativas import PHI_FLEXION_AASHTO
from src.modelos import (
    ArriostreDelCabezal,
    CARGA_EH,
    CIFRAS_MAGNITUD,
    CabezalDelPunto,
    CombinacionDeEstabilidad,
    CondicionAnalisis,
    DatoFaltanteError,
    DatoInvalidoError,
    EntornoDelCabezal,
    EstabilidadDelCabezal,
    GeometriaCabezal,
    Magnitud,
    MARCO_LRFD,
    MURO_ALERO,
    PasoDeMemoria,
    SeccionRectangular,
    TipoDeVeredicto,
    Umbral,
    Verificacion,
    Veredicto,
    paso,
)
from src.modulos.M9_cabezal._criterios import (
    ABREVIATURA_DE_CONDICION,
    CONDICIONES_DE_ESTABILIDAD,
    _caracter_de,
)
from src.modulos.M9_cabezal.estabilidad_base import factores_de_carga
from src.modulos.M9_cabezal.estabilidad_cargas import (
    CRITERIO_FILA_PHI,
    FILA_PHI_MUROS,
    modificador_de_carga,
)
from src.modulos.M9_cabezal.estratos import (
    CargasEnElContacto,
    analisis_del_estrato_inferior,
    phi_suelo_sobre_suelo,
    resistencia_en_el_contacto,
    tiene_dos_estratos,
)
from src.tolerancias import (
    FRACCIONES_DE_ESTABILIDAD_DEL_ALERO,
    TOL_UMBRAL_NORMATIVO,
)

DATO_LOSA_ARRIOSTRANTE = "losa_arriostrante_del_punto"
CODIGO_LOSA = "LA0"
CODIGO_EQUILIBRIO = "LA1"
CODIGO_TIRANTE = "LA2"
NUMERAL_LOSA = ("equilibrio del conjunto; AASHTO LRFD 10.6.3.4 y 5.6.6.1; "
                "USACE EM 1110-2-2902 3-5.f")
# La combinacion de las filas de deslizamiento del marco LRFD.
PARA_DESLIZAMIENTO = "excentricidad y deslizamiento"
# Los dos valores de la parte del empuje que se queda en la base.
TODA_EN_LA_BASE = 1.0
NADA_EN_LA_BASE = 0.0


def arriostre_del_cabezal(*, punto, geometria: GeometriaCabezal,
                          resultado=None) -> Optional[ArriostreDelCabezal]:
    """
    El arriostre de UN cabezal, de lo que la obra declara
    (`OpcionesDeObra.losa_arriostrante`): None si no lo declara o no es de ese
    extremo. Sin aleros o sin losa de entrega no hay nada que arriostrar, y
    unirla a un marco pide un marco (`DatoInvalidoError`).
    """
    opciones = getattr(punto, "opciones", None)
    declarada = getattr(opciones, "losa_arriostrante", None)
    if declarada is None or geometria.extremo not in declarada.extremos:
        return None
    if geometria.aleros is None or geometria.losa is None:
        raise DatoInvalidoError(
            DATO_LOSA_ARRIOSTRANTE, valor=geometria.extremo,
            id_punto=punto.id,
            motivo=f"el cabezal de {geometria.extremo} no tiene aleros y losa "
                   "de entrega que unir")
    seccion = getattr(resultado, "seccion", None)
    if (declarada.unida_al_marco and seccion is not None
            and not isinstance(seccion, SeccionRectangular)):
        raise DatoInvalidoError(
            DATO_LOSA_ARRIOSTRANTE, valor=True, id_punto=punto.id,
            motivo="`unida_al_marco` pide un marco de concreto vaciado en "
                   "sitio, y el conducto es un tubo: sus juntas no toman "
                   "traccion")
    return ArriostreDelCabezal(declarada=declarada, aleros=geometria.aleros,
                               losa=geometria.losa,
                               longitud_cabezal=geometria.longitud)


def fraccion_en_la_base(arriostre: Optional[ArriostreDelCabezal], muro: str,
                        fraccion_alero: float) -> float:
    """
    La parte del empuje horizontal que resiste la base del muro:

      sin losa, o franja del alero a la que no llega: toda;
      unida al marco: nada (la losa y el marco la toman; LA1 y LA2);
      sin marco: el cabezal, toda; el alero, la componente en el sentido del
      eje, H·sen(alfa) --la perpendicular al eje se opone a la del otro
      alero--, con el mayor de los dos angulos.
    """
    if arriostre is None:
        return TODA_EN_LA_BASE
    if muro == MURO_ALERO and not arriostre.alcanza(fraccion_alero):
        return TODA_EN_LA_BASE
    if arriostre.declarada.unida_al_marco:
        return NADA_EN_LA_BASE
    if muro != MURO_ALERO:
        return TODA_EN_LA_BASE
    return max(math.sin(math.radians(a)) for a in arriostre.angulos)


def combinaciones_con_la_losa(combos: Tuple[CombinacionDeEstabilidad, ...],
                              parte: float
                              ) -> Tuple[CombinacionDeEstabilidad, ...]:
    """Las combinaciones con la H que se queda en la base (`parte`·H)."""
    if parte == TODA_EN_LA_BASE:
        return combos
    return tuple(replace(c, H=parte * c.H) for c in combos)


def _mg(simbolo: str, valor, unidad: str, procedencia: str) -> Magnitud:
    return Magnitud(simbolo, valor, unidad, procedencia,
                    cifras=CIFRAS_MAGNITUD)


def paso_de_la_losa(combos: Tuple[CombinacionDeEstabilidad, ...],
                    parte: float, sufijo: str, muro: str) -> PasoDeMemoria:
    """Cuanto empuje toma la losa y cuanto se queda en la base."""
    return paso(
        "F9.LOSA_ARRIOSTRANTE", codigo=f"{CODIGO_LOSA}.{sufijo}",
        que=(f"Empuje del {muro} que toma la losa arriostrante y el que se "
             "queda en su base"),
        formula=("H_base = k·H;  k = 0 unida al marco; sin marco, 1 en el "
                 "cabezal y sen(alfa) en el alero"),
        sustitucion=tuple(
            _mg(f"H «{c.nombre}»", c.H, "kN/m", "suma horizontal de la "
               "combinacion") for c in combos if c.marco == MARCO_LRFD),
        resultado=_mg("k", parte, "-", "parte del empuje en la base"),
        veredicto=Veredicto(
            tipo=TipoDeVeredicto.SIN_VEREDICTO,
            explicacion="reparto del empuje: no se contrasta"),
        nota_del_proyecto=(
            "La reaccion de la losa esta por encima de la base y estabiliza: "
            "no se cuenta en los momentos ni en la excentricidad."))


# ---------------------------------------------------------------------------
# Las filas LA1 y LA2
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class FilasDeLaLosa:
    """Lo que se suma al cabezal (`CabezalDelPunto`)."""

    verificaciones: Tuple[Verificacion, ...]
    avisos: Tuple[str, ...]

    @property
    def pasos(self) -> Tuple[PasoDeMemoria, ...]:
        return tuple(v.paso for v in self.verificaciones)


@dataclass(frozen=True)
class _PorMetro:
    """Empujes y resistencia por metro de muro en UNA combinacion, kN/m."""

    H: float               # el empuje entero, sin repartir
    H_opuesto: float       # el que se le opone: el menor empuje de tierra
    R: float               # friccion factorada bajo la zapata


def _friccion_factorada(e: EstabilidadDelCabezal,
                        c: CombinacionDeEstabilidad) -> float:
    """
    La menor de la resistencia de la base y la del contacto con el estrato de
    debajo, kN/m (las de E3 y E3b). En el contacto no se suma el peso de la
    capa: queda del lado seguro.
    """
    from src.modulos.M9_cabezal.estabilidad import (
        _resistencia_al_deslizamiento,
        factores_de_resistencia,
    )
    suelo = e.suelo_fundacion
    phis = factores_de_resistencia(e.condicion, suelo["cohesivo"])
    R = [phis["deslizamiento"] * _resistencia_al_deslizamiento(suelo, c)[0]]
    if tiene_dos_estratos(suelo):
        fila = (ca.valor(CRITERIO_FILA_PHI)
                if e.condicion is CondicionAnalisis.ESTATICO
                else FILA_PHI_MUROS)
        phi, _ = phi_suelo_sobre_suelo(e.condicion, fila)
        contacto = CargasEnElContacto(N=c.N, H=c.H, peso_capa=0.0,
                                      inercia=0.0)
        B_ef = max(c.B - 2 * abs(c.excentricidad), 0.0)
        R += [phi * resistencia_en_el_contacto(bajo, contacto, B_ef)[0]
              for _, bajo in analisis_del_estrato_inferior(suelo)]
    return min(R)


def _por_metro(e: EstabilidadDelCabezal, nombre: str) -> _PorMetro:
    """Lo del muro `e` en la combinacion de deslizamiento `nombre`."""
    c = next(x for x in e.combinaciones if x.marco == MARCO_LRFD
             and x.nombre == nombre and x.para == PARA_DESLIZAMIENTO)
    H_de = {x.codigo: x.H for x in e.cargas}
    H = sum(f * H_de[codigo] for codigo, f in c.factores)
    gamma = (factores_de_carga("Resistencia I")["EH"]["min"]
             * modificador_de_carga()["minimo"]
             if e.condicion is CondicionAnalisis.ESTATICO
             else factores_de_carga("Evento Extremo I")["EH"]["min"])
    H_opuesto = gamma * sum(x.H for x in e.cargas if x.tipo == CARGA_EH)
    return _PorMetro(H=H, H_opuesto=H_opuesto, R=_friccion_factorada(e, c))


def _media_en_el_alero(valores: dict) -> float:
    """La media a lo largo del alero, por trapecios entre las franjas; la que
    no tiene fuste vale 0."""
    f = FRACCIONES_DE_ESTABILIDAD_DEL_ALERO
    v = [valores.get(x, 0.0) for x in f]
    return sum((v[i] + v[i + 1]) / 2 * (f[i + 1] - f[i])
               for i in range(len(f) - 1))


@dataclass(frozen=True)
class _Conjunto:
    """El conjunto de UN extremo en UNA combinacion, kN."""

    nombre: str
    alero: _PorMetro       # media a lo largo del alero
    T: float               # desequilibrio perpendicular al eje
    A: float               # empuje del extremo en el sentido del eje
    R: float               # friccion de los dos aleros


def _conjunto(a: ArriostreDelCabezal, nombre: str,
              franjas: Sequence[EstabilidadDelCabezal],
              del_cabezal: EstabilidadDelCabezal) -> _Conjunto:
    partes = {e.fraccion_alero: _por_metro(e, nombre) for e in franjas}
    media = _PorMetro(*(
        _media_en_el_alero({f: getattr(p, campo) for f, p in partes.items()})
        for campo in ("H", "H_opuesto", "R")))
    perpendicular = [L * math.cos(math.radians(x))
                     for L, x in zip(a.aleros.longitudes, a.angulos)]
    axial = [L * math.sin(math.radians(x))
             for L, x in zip(a.aleros.longitudes, a.angulos)]
    corto, largo = perpendicular
    T = max(media.H * largo - media.H_opuesto * corto,
            media.H * corto - media.H_opuesto * largo, 0.0)
    cab = _por_metro(del_cabezal, nombre)
    A = media.H * sum(axial) + cab.H * a.longitud_cabezal
    R = media.R * sum(a.aleros.longitudes)
    if not a.declarada.unida_al_marco:
        R += cab.R * a.longitud_cabezal
    return _Conjunto(nombre=nombre, alero=media, T=T, A=A, R=R)


def _exigir_las_franjas(entorno, cabezal, condicion):
    from src.modulos.M9_cabezal.armado import fracciones_del_alero
    ext = entorno.extremo
    franjas = [e for e in cabezal.estabilidad_aleros
               if e.extremo == ext and e.condicion is condicion]
    muros = [e for e in cabezal.estabilidad
             if e.extremo == ext and e.condicion is condicion]
    faltan = [f for f in fracciones_del_alero(entorno)[0]
              if f not in [e.fraccion_alero for e in franjas]]
    if faltan or not muros:
        raise DatoFaltanteError(
            DATO_LOSA_ARRIOSTRANTE, id_punto=entorno.id_punto,
            detalle=f"la estabilidad del cabezal de {ext} y de sus aleros, "
                    f"condicion {condicion.value}, no se evaluo entera: sin "
                    "ella no hay empujes que repartir (ver sus bloqueos)")
    return franjas, muros[0]


def _verificacion(*, codigo, que, formula, sustitucion, resultado, umbral,
                  admisible, obtenido, cita, citas, nota, falla
                  ) -> Verificacion:
    cumple = obtenido <= admisible + TOL_UMBRAL_NORMATIVO
    p = paso(
        "F9.LOSA_ARRIOSTRANTE", codigo=codigo, que=que, formula=formula,
        sustitucion=sustitucion, resultado=resultado,
        citas_textuales=(cita,) + citas,
        umbral=Umbral(
            descripcion=umbral, valor=admisible, unidad="kN", cita_id=cita,
            caracter=_caracter_de(cita),
            aplicacion="EXIGENCIA de la fuente para zapatas y elementos a "
                       "traccion, aplicada al conjunto por la hipotesis de "
                       "modelacion"),
        veredicto=Veredicto(
            tipo=(TipoDeVeredicto.CUMPLE if cumple
                  else TipoDeVeredicto.NO_CUMPLE),
            margen=admisible - obtenido, unidad="kN",
            explicacion="cumple" if cumple else falla),
        nota_del_proyecto=nota)
    return Verificacion(
        cumple=cumple, numeral=NUMERAL_LOSA, valor_obtenido=obtenido,
        valor_admisible=admisible, criterio_aplicado=CRITERIO_FILA_PHI,
        codigo=codigo, paso=p)


def filas_de_la_losa_arriostrante(
        entorno: EntornoDelCabezal, cabezal: CabezalDelPunto, *,
        A_s_longitudinal_mm2: Optional[float] = None,
        fy_mpa: Optional[float] = None) -> FilasDeLaLosa:
    """
    LA1 y LA2 de UN extremo, en las dos condiciones. `A_s_longitudinal_mm2`
    es el acero longitudinal del marco en toda su seccion
    (`M8.acero_longitudinal_del_marco`): sin el, una losa unida al marco no
    se puede verificar (`DatoFaltanteError`).
    """
    a = entorno.arriostre
    ext, unida = entorno.extremo, a.declarada.unida_al_marco
    if unida and not (A_s_longitudinal_mm2 and fy_mpa):
        raise DatoFaltanteError(
            DATO_LOSA_ARRIOSTRANTE, id_punto=entorno.id_punto,
            detalle="`unida_al_marco` pide el acero longitudinal del marco "
                    "(el portico de la Fase 8), que no se calculo")
    filas: List[Verificacion] = []
    for condicion in CONDICIONES_DE_ESTABILIDAD:
        franjas, muro = _exigir_las_franjas(entorno, cabezal, condicion)
        nombres = [c.nombre for c in muro.combinaciones
                   if c.marco == MARCO_LRFD and c.para == PARA_DESLIZAMIENTO]
        todos = [_conjunto(a, n, franjas, muro) for n in nombres]
        sufijo = f"{ABREVIATURA_DE_CONDICION[condicion]}.{ext[0]}"
        demanda = ((lambda c: c.T) if unida
                   else (lambda c: math.hypot(c.T, c.A)))
        c = max(todos, key=lambda c: (demanda(c) / c.R if c.R > 0
                                      else math.inf))
        corto, largo = a.aleros.longitudes
        geometria = (
            _mg("H_alero", c.alero.H, "kN/m", f"empuje medio de un alero, "
               f"«{c.nombre}»"),
            _mg("H_opuesto", c.alero.H_opuesto, "kN/m", "el del otro alero, "
               "solo empuje de tierra con su factor minimo"),
            _mg("L_corto / L_largo", f"{corto:.3f} / {largo:.3f}", "m",
               "aleros"),
            _mg("alfa_corto / alfa_largo", "{:g} / {:g}".format(*a.angulos),
               "grados", "con el barril"))
        filas.append(_verificacion(
            codigo=f"{CODIGO_EQUILIBRIO}-{MARCO_LRFD}.{sufijo}",
            que=(f"LA1, equilibrio de los aleros que la losa arriostra: "
                 f"cabezal de {ext}, condicion {condicion.value}"),
            formula=("T = H·L_largo·cos(alfa_largo) - H_opuesto·L_corto·"
                     "cos(alfa_corto) (o al reves, la mayor)"
                     + ("  <=  phi·R" if unida else
                        ";  raiz(T² + A²)  <=  phi·R")),
            sustitucion=geometria + (
                _mg("A", c.A, "kN", "empuje del extremo en el sentido del eje"
                   + (": lo toma el marco (LA2)" if unida else "")),
                _mg("losa", f"{c.alero.H:.0f} kN/m sobre "
                   f"{a.losa.espesor:.2f} m", "",
                   "compresion de la losa por metro de alero")),
            resultado=_mg("demanda", demanda(c), "kN", f"«{c.nombre}»"),
            umbral="friccion factorada bajo las zapatas"
                   + ("" if unida else " de los aleros y del cabezal"),
            admisible=c.R, obtenido=demanda(c),
            cita="AASHTO_LRFD_9.10.6.3.4#RESISTENCIA",
            citas=("AASHTO_LRFD_9.C10.6.3.4#SUELO",
                   "USACE_EM_1110_2_2902.3-5.f#U",
                   "AASHTO_LRFD_9.11.6.1.4#MONOLITICO"),
            nota=("Los dos aleros empujan uno contra otro a traves de la "
                  "losa. Lo que no se compensa --un alero mas largo que el "
                  "otro y, en sismo, la inercia hacia un solo lado-- va a la "
                  "friccion. Sin el pasivo ni el costado del conducto."),
            falla="el desequilibrio entre los aleros supera la friccion; "
                  "igualar sus longitudes o ensanchar sus zapatas"))
        if not unida:
            continue
        c = max(todos, key=lambda c: c.A)
        R = PHI_FLEXION_AASHTO * A_s_longitudinal_mm2 * fy_mpa / 1000  # literal-ok: N a kN
        filas.append(_verificacion(
            codigo=f"{CODIGO_TIRANTE}-{MARCO_LRFD}.{sufijo}",
            que=(f"LA2, el marco como tirante entre los dos extremos: "
                 f"cabezal de {ext}, condicion {condicion.value}"),
            formula="A = Σ H·L·sen(alfa) + H_cabezal·L_c  <=  phi·A_s·f_y",
            sustitucion=geometria + (
                _mg("L_c", a.longitud_cabezal, "m", "cabezal"),
                _mg("A_s", A_s_longitudinal_mm2, "mm2", "acero longitudinal "
                   "del marco en toda su seccion (Fase 8)"),
                _mg("f_y", fy_mpa, "MPa", "acero"),
                _mg("phi", PHI_FLEXION_AASHTO, "-", "AASHTO LRFD 5.5.4.2")),
            resultado=_mg("A", c.A, "kN", f"«{c.nombre}»"),
            umbral="resistencia del acero longitudinal del marco",
            admisible=R, obtenido=c.A,
            cita="AASHTO_LRFD_9.5.6.6.1#TRACCION",
            citas=("AASHTO_LRFD_9.5.5.4.2#FLEXION",
                   "USACE_EM_1110_2_2902.3-5.f#U"),
            nota=("Cada extremo empuja hacia afuera y el otro lo sujeta por "
                  "el marco. No se descuenta la friccion bajo el marco y las "
                  "zapatas, que tambien lo sujeta: queda del lado seguro. El "
                  "acero longitudinal tiene que ser continuo de boca a boca, "
                  "con empalmes a traccion, sin juntas de movimiento."),
            falla="el acero longitudinal del marco no alcanza; mas acero o "
                  "aleros menos abiertos"))
    d = a.declarada
    fuera = [f for f in FRACCIONES_DE_ESTABILIDAD_DEL_ALERO
             if not a.alcanza(f)]
    avisos = [
        f"Cabezal de {ext} de {entorno.id_punto}: la losa de entrega "
        "arriostra los aleros y va monolitica con sus zapatas"
        + (" y con el marco, con su acero longitudinal continuo de boca a "
           "boca" if unida else "")
        + f" (`{DATO_LOSA_ARRIOSTRANTE}`). El programa no calcula su "
          f"flexion, su flotacion ni sus uniones: {d.documento}, {d.fecha}"]
    if fuera:
        avisos.append(
            f"Cabezal de {ext} de {entorno.id_punto}: la losa "
            f"({a.losa.longitud:.2f} m) no llega a los aleros desde el "
            f"{min(fuera):.0%} de su longitud: esas franjas no cuentan con "
            "ella")
    return FilasDeLaLosa(verificaciones=tuple(filas), avisos=tuple(avisos))
