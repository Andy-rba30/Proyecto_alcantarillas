"""
MD.py
=====
Orquestador del bucle de diseño: la Fase 4 y la Fase 5 recorridas en el orden
que fija la guia de sesiones (Sec. 2), para un punto critico.

    para cada material candidato de M2 (Sec. 3.4)
        para cada diametro del catalogo, en orden ascendente (Sec. 3.2)
            M3  tirante normal por Manning          (Sec. 4.1)
            M4  control de entrada y de salida      (Sec. 4.2 / 4.3)
            M5  verificaciones                      (Fase 5)
            si TODAS cumplen -> ese es el diseño del punto
        si se agoto el catalogo -> "material descartado por diametro requerido"
    si ningun material llego a cumplir -> DisenoNoFactibleError

`disenar_lote(puntos, ...)` corre `disenar_punto` sobre cada fila del CSV,
captura los fallos por-punto como `ResultadoPunto(aceptado=False)` y devuelve
la lista completa en el orden de la entrada: M11 puede listar aceptados y
fallidos sin haber perdido ninguno.

Devuelve el primer `ResultadoPunto` aceptado: el diametro MAS CHICO del
material MAS ALTO en la lista de candidatos de M2 que pasa la Fase 5 entera.
No compara materiales entre si ni busca "el mejor" -- la eleccion final de
material combina defendibilidad, durabilidad (Sec. 3.3) y estructural
(Fase 8), y Sec. 3.4 no la reduce a un orden de preferencia. Este bucle
entrega el primero que cumple; quien quiera los tres para compararlos llama a
`disenar_material()` una vez por material.

Lo que MD NO hace
-----------------
- No verifica nada por su cuenta. Lee `Verificacion.cumple` y no reinterpreta
  ninguna: si una verificacion es incorrecta, se corrige en M5.
- No calcula L ni TW. La longitud del conducto (ancho de plataforma +
  proyeccion de taludes, afectada por el esviaje) es Fase 7 / 7.B, y el TW es
  el criterio pendiente 'TW_receptor' (Tablero 3.1) o su calculo por Manning
  en el receptor. MD los EXIGE como argumentos en vez de derivarlos: la hoja
  de ruta no da la regla de taludes ni el TW, y rellenar ese vacio en silencio
  aqui contaminaria todo el bucle. Ambos llegan en metros, SI.
- No calcula el delta de rasante, y NO MUEVE LA RASANTE. "No factible ->
  subir rasante X cm" es el tamizado de 7.A, que fija la rasante ANTES del
  bucle y no desde dentro (el acoplamiento circular rasante -> subrasante ->
  CBR -> resguardo -> V4 -> rasante se corta ahi, Sec. 7.A). El numero lo
  pone `modulos.M7_geometria.tamizado_rasante`; MD no tiene formula propia.
  ESTE PARRAFO DECIA, HASTA T11-03, QUE `DisenoNoFactibleError.delta_rasante_m`
  «sale vacio a proposito», y eso contradecia a CLAUDE.md («debe llevar el
  motivo y, si aplica, el delta de rasante requerido») y dejaba sin numero
  la salida que la Sec. 7.B pide («no factible -> subir rasante X cm, nunca
  un resultado silencioso») justo en el caso mas comun: el punto cuya
  progresion se detiene porque el escalon siguiente NO CABE bajo la
  subrasante. Las dos cosas valen a la vez y se resolvieron asi
  (`_delta_de_7A`, `_resumen_por_rasante`): MD le PIDE a M7 el tamizado del
  escalon que no cabe, con la rasante, el paquete y el CBR del CSV
  congelados --no itera, no rehace el acoplamiento--, y lo informa SOLO
  cuando es geometria pura: el escalon cumple todo lo que se le evaluo (V4
  incluida, que es la condicion de resguardo de 7.A escrita al reves) y
  gobierna el recubrimiento, clave + h_rec + e_paq, que no lleva el HW
  dentro. Se rotula como lo que es: COTA INFERIOR para ESE escalon, no el
  remedio verificado del punto. En cualquier otro caso el delta SIGUE
  vacio y el motivo dice por que: un «subir la rasante X» sobre un escalon
  que ademas incumple V2 mandaria al revisor a una obra que no resuelve el
  punto.
- No fabrica la Verificacion V9 (disponibilidad de diametro). El descarte por
  tope de CATALOGO y V9 son el MISMO hecho, y quien lo declare como
  `Verificacion` con su criterio es M5, que ya recibe D y `material.D_max`.
  MD lo reporta como texto en el motivo de descarte, no como verificacion.
  Hasta T-4 ese tope salia del criterio 'D_max_catalogo' [A] y las normas
  de producto a las que se le atribuia no lo sostenian (NOR-PRO-01,
  NOR-PRO-02). Desde T-4 sale de la serie de la norma de producto
  ('D_max_norma_producto' [C]), del mayor diametro estandar de la
  corrugacion adoptada en TMC, o de la disponibilidad declarada si el
  proyectista la baja; `Material.D_max_criterio` dice cual de los tres
  goberno y el motivo de descarte lo dice con esas palabras.
- No itera puntos. El bucle exterior "para cada punto" no esta aqui porque
  cada punto entra con su L y su TW propios (arriba) y porque la hoja de ruta
  no declara que hacer con el lote cuando UN punto sale no factible: si aborta
  el expediente o si continua y lo lista aparte es una decision de la GUI y de
  M11, no un default que este modulo pueda inventar.

Interfaz con M5 -- supuesto de arquitectura, no valor de proyecto
------------------------------------------------------------------
ESTE PARRAFO ABRIA CON "M5 todavia no existe en el repositorio" Y ESA PREMISA
CADUCO (SIS-A-08): `src/modulos/M5_verificaciones.py` existe desde hace varias
sesiones y esta cubierto por su propia suite. El Protocol y la importacion
perezosa de abajo SIGUEN siendo la forma correcta, pero por otra razon, y
decirla importa porque la razon vieja invitaba a borrarlos en cuanto M5
apareciera:

    MD no depende de M5 porque M5 falte, sino porque MD es el ORQUESTADOR y no
    debe conocer la implementacion de lo que orquesta. La inyeccion por
    argumento es lo que permite a un test pasarle un doble, a la GUI pasarle
    una version instrumentada y a una sesion futura sustituir M5 sin tocar
    este archivo.

Y LA IMPORTACION PEREZOSA NO ES POR UN CICLO. Este parrafo cerraba con «evita
ademas un ciclo de importacion en el arranque», y ESO TAMBIEN ES FALSO: M5
importa `criterios_adoptados`, `constantes_normativas`, `modelos`, M2, M8 y
`tolerancias`, y ninguno de los seis vuelve a MD. Sustituir una premisa falsa
por otra es no cerrar el hallazgo, solo cambiarle el hecho (SIS-A-08, segunda
pasada en S19). La razon que si se sostiene con el codigo de hoy es otra y es
mas modesta: `import_module` es el MECANISMO con que se resuelve el valor por
defecto del parametro `verificar` --- no hay defensa contra ciclo alguno ---, y
de paso hace que un M5 ausente o sin `verificar` falle EN LA LLAMADA, con el
mensaje de `_verificador_de_M5` que nombra la firma esperada, en vez de
reventar el import de MD y llevarse por delante lo que MD publica sin
necesitar M5 (`NUMERAL_BUCLE`, `MENSAJE_DIAMETRO_SUPERADO` y el Protocol
`Verificador`).

Lo que MD fija es la unica pieza que un orquestador esta obligado a fijar: la
FIRMA con la que llama a M5.

    verificar(punto=..., material=..., seccion=..., resultado=...) -> Sequence[Verificacion]

Se pasa siempre por palabra clave, para que M5 pueda ampliar la firma sin
romper este archivo. La funcion se toma del argumento `verificar`; si no se
pasa, MD la importa de `modulos.M5_verificaciones.verificar`, y si esa
importacion fallara la ausencia sale como ImportError -- un fallo de programa, no
del expediente, y por eso fuera de ErrorProyecto (misma regla que
FileNotFoundError). Que M5 devuelva CERO verificaciones no es un diseño
aceptado: es ValueError, porque un punto aceptado sin verificaciones no es
defendible en la memoria.

Ningun numero del bucle es un valor de proyecto escrito aqui: el 0.90 inicial,
el paso de 0.15 y los topes por material entran por M2 desde el criterio
'diametros_normalizados', y la progresion del MARCO desde
'secciones_cajon_normalizadas'. Desde C5 hasta EXT-2 MD leia un criterio
directamente y uno solo, 'n_celdas_cajon', en `_caudal_por_barril`. Desde
EXT-2 (EXT-M-03) el reparto Q/N vive en `M4.caudal_por_celda`, DENTRO de la
pieza que consume el caudal, y MD lo pide por esa misma funcion para poder
distinguir en el motivo el escalon que ni siquiera transporta Q/N. La frase
«MD no lee `criterios_adoptados` en ninguna linea» vuelve a ser cierta.

El mensaje de descarte
----------------------
`MENSAJE_DIAMETRO_SUPERADO` es textual y no se parafrasea: la hoja de ruta lo
fija en el Anexo B ("Superado el tope: devolver 'material descartado por
diametro requerido'") y M2 ya documenta que ese es el sentido de su
`siguiente_diametro() -> None`. MD es quien lo emite.

Excepciones
-----------
    DisenoNoFactibleError   ningun material candidato cumple, con el motivo
                            del ultimo fallo de CADA material; o M2 no ofrece
                            candidatos. Desde T11-03, cuando la progresion
                            de un material se detiene porque el escalon
                            siguiente no cabe bajo la subrasante, el motivo
                            lo encabeza «NO FACTIBLE POR RASANTE» y
                            `delta_rasante_m` lleva el de 7.A si es
                            geometria pura. El ejemplo que esta linea daba -- «la
                            Familia C» -- dejo de valer en C5, que le abrio
                            catalogo: hoy la rama de `_motivo_sin_candidatos`
                            no la alcanza ninguna familia y se conserva para
                            la que venga.
    DatoFaltanteError       el punto no trae Q ni S y no se pasaron como
                            argumento (llega desde `PuntoCritico.exigir`);
                            o a todos los candidatos les falto un dato
                            (PC-28); o el que falto detuvo un escalon que
                            cumplia todo lo evaluado, en la Fase 8 (T-5) o,
                            si es un dato del punto, en la Fase 5
                            (correcciones de VE-2, A1 y N1).
    DatoInvalidoError       llega desde M3 / M4 / M5: un dato que no puede
                            ser. Sale con su `campo` si lo levanto la Fase 5
                            en un material anterior al que cierra
                            (`_exigir_datos_validos_al_aceptar`, abierto 3
                            de T11-03) o, si ninguno cierra, cuando detuvo
                            en la Fase 5 un escalon que cumplia lo demas o
                            detuvo a todos los candidatos, tambien antes de
                            la Fase 5 (`_exigir_datos_validos`, T11-03 y su
                            abierto 4). Si no, el material que lo detecto
                            se descarta como «no evaluable».
    CriterioPendienteError  llega desde M2 o M4: un criterio [A] sin valor.

Uso
---
    from src.modulos.MD import disenar_punto

    resultado = disenar_punto(punto, L=24.0, TW=0.30)
    resultado.material.nombre, resultado.seccion.etiqueta(), resultado.verificaciones
"""

from __future__ import annotations

from importlib import import_module
from typing import (Callable, List, Optional, Protocol, Sequence, Tuple,
                    Iterable)

from src import criterios_adoptados as ca
import dataclasses

from src.modelos import (CondicionRasante, ControlGobernante,
                     CriterioPendienteError,
                     EleccionDeProyecto,
                     GobiernoPorReceptor,
                     TransitoPorEmbalse,
                     Magnitud,
                     paso,
                     DatoFaltanteError,
                     DatoInvalidoError,
                     DictamenDurabilidad,
                     DisenoNoFactibleError,
                     ErrorProyecto,
                     EscalonSinCabida,
                     Familia,
                     FormaSeccion,
                     Material,
                     MetodoNoEvaluableError,
                     PasoDiseno,
                     PuntoCritico,
                     ResultadoHidraulico,
                     ResultadoPunto,
                     Seccion,
                     TipoMaterial,
                     Verificacion)
from src.modelos import CIFRAS_MAGNITUD, TipoDeVeredicto, Veredicto
from src.modulos.M2_material import (CRITERIO_CALIBRE_TMC,
                                 CRITERIO_D_MAX_CATALOGO,
                                 CRITERIO_D_MAX_NORMA,
                                 CRITERIO_SECCIONES_CAJON, espesor_pared,
                                 alternativas_de_la_obra,
                                 materiales_candidatos,
                                 materiales_de_la_alternativa,
                                 siguiente_seccion)
from src.modulos.M2_material import material_con_plancha_tmc
from src.modulos.M2_material import clave_de_la_serie   # --- cierre C1 ---
from src.modulos.M3_hidraulica import resolver_manning
from src.modulos.M8_estructural import CODIGO_AREA as CODIGO_AREA_FASE_8
from src.modulos.M8_estructural import plancha_requerida_tmc
from src.modulos.M4_control import caudal_por_celda, resolver_control
from src.tolerancias import TOL_UMBRAL_NORMATIVO

NUMERAL_BUCLE = "Sec. 2 de la guia de sesiones (Fases 4 y 5)"

# El texto con que la traza marca un escalon que se detuvo en una excepcion
# de proyecto. Lo escribe `_motivo_escalon_fallido` y lo lee
# `_motivo_escalones_sin_evaluar`: una sola cadena, para que no diverjan.
MARCA_ESCALON_SIN_EVALUAR = "el escalon no se pudo evaluar"

MENSAJE_DIAMETRO_SUPERADO = "material descartado por diámetro requerido"
# --- T-5 (cierre) --- Las verificaciones de la Fase 8 del conducto entran a
# la tabla de la Fase 5 con este prefijo (`M8.CODIGOS_FASE_8`). Cuando el
# ULTIMO escalon de un material solo incumple verificaciones de este grupo,
# el catalogo no se agoto por la hidraulica sino por la estructura, y el
# motivo lo dice detras del texto del Anexo B, que no se parafrasea
# (auditoria de T-5: el motivo «descartado por diametro requerido» a secas
# era engañoso para un TMC cuya costura no desarrolla el empuje).
# El atributo con que `M5.verificar` y el verificador de perfil del servicio
# marcan la excepcion de un escalon que cumple TODA la tabla de la Fase 5 y
# al que solo detiene lo que la Fase 8 no pudo evaluar (ver `disenar_punto`).
ATRIBUTO_ESCALON_CUMPLE_LO_DEMAS = "escalon_cumple_lo_demas"
# El atributo en que `M5.verificar` y el verificador de perfil del servicio
# adjuntan a la excepcion de un escalon lo que la Fase 5 SI le evaluo antes
# de detenerse (`ErrorProyecto.verificaciones_completadas`; la clase lo trae
# vacio por defecto). Ver `_lo_levanto_la_fase_5`.
ATRIBUTO_COMPLETADAS = "verificaciones_completadas"
PREFIJO_CODIGO_FASE_8 = "F8."
ACLARACION_DESCARTE_POR_FASE_8 = (
    "El catalogo NO se agoto por la hidraulica: el ultimo escalon pasa la "
    "tabla de la Fase 5 e incumple la verificacion ESTRUCTURAL de la Fase 8 "
    "(codigos F8.*); lo que hace falta no es un tubo mayor sino otra clase, "
    "plancha, fabricacion o material")

MODULO_VERIFICACIONES = "src.modulos.M5_verificaciones"
FUNCION_VERIFICACIONES = "verificar"

# --- T11-03 --- EL ESCALON QUE NO CABE BAJO LA SUBRASANTE. Cuando la clave
# fisica de un escalon queda a nivel de la subrasante o por encima,
# `M5.altura_relleno_sobre_clave` (la llama V7) levanta `DatoInvalidoError`
# sobre este campo. Para V7 es correcto --no hay relleno que pesar-- y para
# el BUCLE no es un dato invalido: nadie toco la cota, lo que cambio fue la
# seccion que el bucle probaba. MD lo reconoce por GEOMETRIA (la clave contra
# la subrasante, con la misma tolerancia de M5), no por el texto del mensaje,
# y descarta el material POR RASANTE (ver `_escalon_sin_cabida`).
CAMPO_SUBRASANTE = "cota_subrasante"
MARCA_ESCALON_SIN_CABIDA = "no cabe bajo la subrasante"
MENSAJE_SIN_CABIDA = "material descartado por rasante"
ROTULO_NO_FACTIBLE_POR_RASANTE = "NO FACTIBLE POR RASANTE"
# --- VE-3.11 (H6 de los ensayos de diseño del conducto) --- LAS
# VERIFICACIONES QUE NO MEJORAN AL CRECER EL DIAMETRO: V2 (la velocidad minima:
# con el mismo Q y la misma S un barril mayor lleva el agua mas lenta), V2b
# (el regimen del barril frente al del cauce) y V10 (la pendiente del conducto,
# que no depende del diametro). Si una de ellas no cumple en NINGUN escalon que
# se evaluo, la progresion no se detuvo por la rasante aunque su escalon
# siguiente no quepa, y el titular del punto tiene que nombrarla: el alivio
# E12 del revisor salia «NO FACTIBLE POR RASANTE» con V2 incumplida en todo
# diametro, y el titular mandaba al revisor a subir la rasante.
VERIFICACIONES_QUE_NO_MEJORAN_AL_CRECER = ("V2", "V2b", "V10")
# --- VE-6 (item 34, H7 de los ensayos del conducto) --- LAS QUE DETIENEN LA
# PROGRESION: de las de arriba, solo la que NO DEPENDE DE LA SECCION. V10
# juzga la pendiente con que corrio el diseño (`ResultadoHidraulico.S`), que
# es la misma en todo escalon: si no cumple en uno, no cumple en ninguno, y
# recorrer el resto del catalogo solo alarga la memoria. V2 y V2b dependen de
# la seccion (la velocidad y el regimen del barril) y su monotonia no esta
# demostrada: siguen recorriendose.
VERIFICACIONES_INDEPENDIENTES_DE_LA_SECCION = ("V10",)
# La verificacion de resguardo (la segunda condicion de 7.A escrita al
# reves): la unica que, incumplida sola, admite un delta de rasante del
# escalon que no cabe, y solo bajo control de ENTRADA (VE-6, T11-03 (2)).
CODIGO_RESGUARDO = "V4"
MARCA_ESCALON_SIN_COBERTURA = "sin la cobertura minima bajo la rasante"
# El tamizado de Sec. 7.A es de M7, y M7 importa M5: se resuelve en el punto
# de uso, como el verificador, para que importar MD no arrastre la Fase 5.
MODULO_GEOMETRIA = "src.modulos.M7_geometria"
# --- VE-3.11 (H3 de los ensayos de diseño del conducto) --- El modulo que pesa
# el relleno de V7, para rotular el delta de 7.A de un escalon que no cabe
# (`_relleno_que_pide_v7`). Se resuelve como los otros dos, por nombre.
MODULO_ESTRUCTURAL = "src.modulos.M8_estructural"


class Verificador(Protocol):
    """
    Firma con la que MD llama a la Fase 5. Ver "Interfaz con M5" en el
    docstring del modulo: es un supuesto de arquitectura declarado, no un
    valor de proyecto.
    """

    def __call__(self, *, punto: PuntoCritico, material: Material,
                 seccion: Seccion,
                 resultado: ResultadoHidraulico) -> Sequence[Verificacion]:
        ...

    # LA FIRMA DECIA `D: float` HASTA QUE LA AUDITORIA ADVERSARIAL DE C7 LO
    # MIDIO. C7i cambio a `seccion=` los dos lados reales --
    # `disenar_material` que llama y `M5.verificar` que implementa -- y el
    # docstring de modulo de aqui arriba, y dejo el `Protocol` con la firma
    # vieja: o sea que el simbolo al que ese docstring remite decia lo
    # contrario que el docstring. No falla en ejecucion porque un `Protocol`
    # no se comprueba en runtime, y esa es exactamente la razon de que una
    # firma desactualizada aqui pueda vivir indefinidamente.


# Observador opcional del bucle: recibe un PasoDiseno por escalon probado.
# No participa del diseño -- no puede cambiar el resultado ni detenerlo -- y
# existe solo para que M11 publique las iteraciones (Fase 11, entregable 1).
# Sin observador, MD se comporta exactamente igual que antes.
Registrador = Callable[[PasoDiseno], None]

# --- almacenamiento-terraplen (2026-12-06; ficha TPE-01) --- El transito
# por el embalse al pie del terraplen, que el servicio arma para la obra
# (`MH.transitar_por_embalse` cerrado sobre su hidrograma, su curva
# cota-volumen y sus cotas) cuando 'almacenamiento_aguas_arriba' lo declara.
# MD lo llama en CADA escalon con la seccion que prueba y la curva de
# descarga de esa seccion (`_carga_en_descarga_libre`), y dimensiona el
# escalon con el caudal adoptado: con una obra mas chica el agua sube mas y
# la reduccion cambia, y asi la seccion se vuelve a elegir con el caudal ya
# reducido. Recibe dos curvas de carga de esa seccion --en descarga libre,
# con la que se transita, y con el TW del punto, con la que se juzga la cota
# de afectacion-- y el `Q` con que MD corre (el pico del racional): el
# caudal que el transito reduce es el mismo que MD dimensionaria sin el.
# Sin transito (`None`), MD se comporta exactamente igual que antes.
CargaDeDescarga = Callable[[float], Optional[float]]
Transitador = Callable[[Seccion, Material, CargaDeDescarga, CargaDeDescarga,
                        float], TransitoPorEmbalse]


def _carga_en_descarga_libre(seccion: Seccion, material: Material, *,
                             S: float, L: float) -> CargaDeDescarga:
    """
    La curva de descarga del conducto para el transito por embalse: la carga
    HW de M4 (`resolver_control`, la del control que gobierna) para un
    caudal, con descarga LIBRE (TW = 0, HDS-5: «TW = 0 es salida libre»).
    Sin tirante del receptor la obra desagua mas y el embalse atenua menos,
    que es el lado seguro para la reduccion; la verificacion del escalon
    con el caudal adoptado si lleva el TW del punto. None si el conducto no
    lleva ese caudal en lamina libre.
    """
    return _carga_con_tw(seccion, material, S=S, L=L, TW=0)


def _carga_con_tw(seccion: Seccion, material: Material, *, S: float,
                  L: float, TW: float) -> CargaDeDescarga:
    """
    La carga HW de M4 (`resolver_control`) de esa seccion para un caudal,
    con el tirante `TW` del receptor: con el TW del punto es la que juzga la
    cota de afectacion del transito por embalse (`MH.transitar_por_embalse`),
    porque la descarga libre da la cota mas baja. None si el conducto no
    lleva ese caudal en lamina libre.
    """
    def carga(Q: float) -> Optional[float]:
        resultado = resolver_control(seccion=seccion, Q=Q, S=S, L=L, TW=TW,
                                     material=material)
        return None if resultado is None else resultado.HW
    return carga


def _registrar(registrador: Optional[Registrador], material: Material,
               seccion: Seccion, *, aceptado: bool, motivo: str,
               verificaciones: Tuple[Verificacion, ...] = (),
               resultado: Optional[ResultadoHidraulico] = None,
               sin_cabida: Optional[EscalonSinCabida] = None) -> None:
    """Anota un escalon del bucle si hay observador; si no, no hace nada."""
    if registrador is None:
        return
    registrador(PasoDiseno(material=material.nombre, seccion=seccion,
                           aceptado=aceptado, motivo=motivo,
                           verificaciones=verificaciones,
                           resultado_hidraulico=resultado,
                           sin_cabida=sin_cabida))


# ---------------------------------------------------------------------------
# Resolucion de la funcion de verificacion
# ---------------------------------------------------------------------------

def _verificador_de_M5() -> Verificador:
    """
    Importa `modulos.M5_verificaciones.verificar`. Un M5 ausente o sin esa
    funcion es un fallo de PROGRAMA -- falta un modulo del script, no un dato
    del expediente -- y por eso sale como ImportError y no como ErrorProyecto:
    la GUI no debe mostrarlo como "falta declarar" ni como "no factible".
    """
    try:
        modulo = import_module(MODULO_VERIFICACIONES)
    except ImportError as exc:
        raise ImportError(
            f"'{MODULO_VERIFICACIONES}' no esta en el proyecto: MD no puede "
            "cerrar el bucle de diseño sin la Fase 5. Mientras M5 no exista, "
            "pasa la funcion de verificacion en el argumento 'verificar' de "
            f"disenar_punto() con la firma {FUNCION_VERIFICACIONES}"
            "(punto=, material=, seccion=, resultado=) -> Sequence[Verificacion]"
        ) from exc

    verificar = getattr(modulo, FUNCION_VERIFICACIONES, None)
    if verificar is None:
        raise ImportError(
            f"'{MODULO_VERIFICACIONES}' no expone '{FUNCION_VERIFICACIONES}': "
            "MD llama a la Fase 5 por ese nombre y con la firma "
            "(punto=, material=, seccion=, resultado=) -> Sequence[Verificacion]"
        )
    return verificar


# ---------------------------------------------------------------------------
# Redaccion de los motivos de fallo
# ---------------------------------------------------------------------------

def _motivo_sin_flujo_libre(seccion: Seccion, Q: float, S: float,
                            material: Material) -> str:
    """
    M3 devolvio None: no hay tirante normal en lamina libre para esa seccion
    -- el caudal alcanza o supera el de seccion llena (PC-06), o Brent no
    encuentra raiz --. No es un fallo -- es el resultado de diseño "esta
    seccion no alcanza" (Sec. 4.1). `Q` es el de la celda: con N celdas es
    Q/N, y desde EXT-2 la memoria lo dice en el paso del reparto. El texto
    del motivo no cambia: es una cadena que la linea base compara.
    """
    return (f"{seccion.etiqueta()}: el conducto no transporta Q = {Q:.4f} m3/s en "
            f"flujo libre con S = {S:.5f} y n = {material.n_para_capacidad} "
            "(Sec. 4.1)")


def _motivo_incumplimiento(seccion: Seccion,
                           verificaciones: Sequence[Verificacion]) -> str:
    """Las verificaciones que no cumplen, con su codigo y su numeral."""
    partes = [
        f"{v.codigo or 'sin codigo'} ({v.numeral}) obtenido {v.valor_obtenido!r} "
        f"frente a {v.valor_admisible!r}"
        for v in verificaciones if not v.cumple
    ]
    return f"{seccion.etiqueta()}: incumple " + "; ".join(partes)


def _motivo_escalon_fallido(seccion: Seccion, exc: ErrorProyecto) -> str:
    """
    Un escalon que termino en ErrorProyecto en vez de en una verificacion.

    El sujeto de la frase es EL ESCALON, no el expediente: es MD quien eligio
    esta seccion del catalogo, de modo que "con Ø 2.10 m no se pudo evaluar"
    es un
    hecho del bucle, y el mensaje de la excepcion queda detras como la causa
    que lo explica.

    MD no reinterpreta la excepcion ni la reclasifica: la cita entera, con su
    tipo. Corregir el tipo o el campo de la excepcion es de M5, no de aqui.

    EL EJEMPLO DE ESTE DOCSTRING YA NO PASA POR AQUI (T11-03). Decia que, sin
    el prefijo, un DatoInvalidoError sobre 'cota_subrasante' lanzado por V7
    se leia como «el dato del expediente esta mal» cuando lo que ocurrio es
    que la clave, EN ESTA SECCION, ya no cabe bajo la subrasante. El prefijo
    no bastaba --el material seguia saliendo «no evaluable» y el punto «no
    factible» con un dato invalido por motivo--, y ese caso tiene ahora su
    propio camino: `_escalon_sin_cabida` lo reconoce por geometria y
    `_motivo_escalon_sin_cabida` lo redacta sin citar la excepcion.
    """
    return (f"{seccion.etiqueta()}: {MARCA_ESCALON_SIN_EVALUAR} -- "
            f"{type(exc).__name__}: {exc}")


def _motivo_material_fallido(exc: ErrorProyecto) -> str:
    """
    El material completo se cae porque uno de sus escalones lanzo. No es
    "descartado por diametro requerido" (Anexo B) -- ese mensaje es para el
    catalogo agotado bajo el tope -- ni es un incumplimiento de la Fase 5: es
    un material que no se pudo terminar de evaluar, y se declara asi.
    """
    return f"material no evaluable: {type(exc).__name__}: {exc}"


def _motivo_descarte(material: Material, ultimo_motivo: str,
                     por_fase_8: bool = False) -> str:
    """
    El material se quedo sin catalogo: se agoto la progresion de Sec. 3.2 bajo
    el tope de CATALOGO del material. Lleva el mensaje textual del Anexo B y,
    detras, el ultimo fallo concreto -- el mensaje solo dice que no hay tubo
    mas grande; el motivo dice por que hacia falta uno.

    El tope se cita como lo que es: una adopcion del proyecto sobre la
    disponibilidad ('D_max_catalogo'), NO la norma de producto. Este mensaje
    decia "segun {norma_producto}" y esa atribucion es falsa -- A760 tabula
    hasta 3600 mm y M 170M tambien (NOR-PRO-01, NOR-PRO-02) --, de modo que
    un punto descartado aqui parecia rechazado por la norma cuando lo rechaza
    el catalogo adoptado.

    Y EL CRITERIO QUE SE CITA DEPENDE DE LA FORMA desde C5, por la misma
    razon exacta: el tope de un marco no sale de 'D_max_catalogo' -- cuyo
    valor es un diametro de tubo por material -- sino de la mayor altura de
    la progresion declarada en 'secciones_cajon_normalizadas'. Dejar la clave
    cableada habria repuesto la cita falsa que este mismo mensaje habia
    retirado, solo que un nivel mas abajo.

    Y LA NEGACION VA POR MATERIAL desde N2, porque para uno de los tres dejo
    de ser cierta: la serie de tamaños nominales de AASHTO M 294-11 -- leida
    de la traduccion no oficial que hay en normas/, cita
    AASHTO_M294_TRAD.7.2.1, sin firma -- TERMINA en 1500 mm, de modo que el
    tope del HDPE coincide con el techo de su norma de producto. Escribir
    «NO es un tope de AASHTO M 294-11» en el motivo de descarte del HDPE
    habria sido negar en la memoria lo que el registro acredita (lo
    encontro el auditor adversarial de N2). El descarte sigue siendo de
    catalogo tambien en HDPE: la eleccion es la misma para los tres
    materiales y este mensaje lo dice; lo que cambia es la atribucion.
    """
    # Y DESDE T-4 EL TOPE TIENE TRES ORIGENES POSIBLES EN UN TUBO, y el motivo
    # nombra el que goberno (INF-3.3.1). Los dos parrafos de arriba describen
    # el estado anterior, en que el unico origen era 'D_max_catalogo' [A]:
    #   * la serie de la norma de producto ('D_max_norma_producto' [C]);
    #   * el mayor diametro en que la corrugacion adoptada es estandar (solo
    #     TMC, 'corrugacion_y_espesor_tmc' [A]);
    #   * la disponibilidad que el proyectista declare por debajo
    #     ('D_max_catalogo' [A], opcional).
    # `Material.D_max_criterio` lo trae de M2; un Material construido a mano
    # sin ese campo se lee como tope de la norma, que es el caso sin elegir.
    # En CONCRETO «la norma» no es la ultima fila de la serie sino el ultimo
    # diametro con diseño estandar (2.70 m): ver la rama de abajo.
    if material.forma is FormaSeccion.RECTANGULAR:
        # LA ATRIBUCION DEL MARCO (EXT-6, EXT-N-03): no hay norma de producto
        # que negar. «NO es un tope de AASHTO M 170M-04» para un marco era
        # falso dos veces: el marco no es tuberia y M 170M no lo rige.
        origen = (f"tope de la serie declarada {material.D_max:.2f} m, "
                  f"'{clave_de_la_serie(material)}'; no hay norma de "
                  "producto que tope la altura de un marco vaciado in situ "
                  f"({material.norma_producto}): el tope es el de la serie "
                  "declarada")
    elif material.D_max_criterio == CRITERIO_D_MAX_CATALOGO:
        origen = (f"tope de disponibilidad declarado {material.D_max:.2f} m, "
                  f"criterio '{CRITERIO_D_MAX_CATALOGO}' [A]; NO es un tope "
                  f"de {material.norma_producto}, cuya serie sigue por "
                  "encima: es lo que el proyectista declaro que el mercado "
                  "ofrece")
    elif material.D_max_criterio == CRITERIO_CALIBRE_TMC:
        origen = (f"mayor diametro en que la corrugacion adoptada es "
                  f"estandar, {material.D_max:.2f} m, criterio "
                  f"'{CRITERIO_CALIBRE_TMC}' [A]; la serie de "
                  f"{material.norma_producto} sigue por encima con otra "
                  "corrugacion")
    elif material.tipo is TipoMaterial.CONCRETO_REFORZADO:
        # El concreto NO topa en la ultima fila de su serie: topa en el
        # ultimo diametro con diseño estandar (auditoria de T-4, H2).
        origen = (f"ultimo diametro con diseño estandar tabulado en "
                  f"{material.norma_producto}, {material.D_max:.2f} m, "
                  f"criterio '{CRITERIO_D_MAX_NORMA}' [C]; por encima la "
                  "norma remite a un diseño especial del fabricante "
                  "(Seccion 7.2), que este catalogo no recorre")
    else:
        origen = (f"ultimo tamaño de la serie de {material.norma_producto}, "
                  f"{material.D_max:.2f} m, criterio "
                  f"'{CRITERIO_D_MAX_NORMA}' [C]")
    return (f"{MENSAJE_DIAMETRO_SUPERADO} ({origen}). "
            f"Ultimo intento: {ultimo_motivo}"
            + (f". {ACLARACION_DESCARTE_POR_FASE_8}" if por_fase_8 else ""))


# ---------------------------------------------------------------------------
# El escalon que no cabe bajo la subrasante (T11-03)
# ---------------------------------------------------------------------------

def _codigos(verificaciones: Sequence[Verificacion]) -> str:
    """Los codigos de las verificaciones que no cumplen, en su orden."""
    return ", ".join(v.codigo or v.numeral
                     for v in verificaciones if not v.cumple)


def _delta_de_7A(punto: PuntoCritico, material: Material, seccion: Seccion,
                 completadas: Sequence[Verificacion],
                 resultado: ResultadoHidraulico
                 ) -> Tuple[Optional[float], str]:
    """
    El delta de rasante de Sec. 7.A para el escalon que no cabe, y la nota
    que lo explica: el par (delta, nota). El numero lo calcula
    `M7.tamizado_rasante` --MD no tiene formula propia--, con la rasante, el
    paquete y el CBR del CSV congelados, que es como la Sec. 7.A corta el
    acoplamiento circular rasante -> subrasante -> CBR -> resguardo -> V4.

    SOLO SE DA CUANDO ES GEOMETRIA PURA, y son dos condiciones:

      * el escalon cumple TODO lo que la Fase 5 le evaluo antes de quedarse
        sin relleno. Si ya incumple algo, darle cabida no lo hace aceptable y
        un «subir la rasante X» mandaria al revisor a una obra que no
        resuelve el punto (el alivio cuyo V2 no cierra en ningun diametro);
      * gobierna la condicion de RECUBRIMIENTO: clave + h_rec + e_paq, una
        cota y dos espesores. La de resguardo lleva el HW dentro, y el HW
        cambia con la longitud en cuanto la rasante sube: ese es el eslabon
        del acoplamiento que 7.A corta y que aqui no se rehace. Con V4
        cumplida --que es la misma desigualdad escrita al reves-- el
        resguardo ya esta satisfecho, de modo que en la corrida real las dos
        condiciones van juntas.

    Y SE ROTULA: es lo MINIMO para que ESE escalon tenga su recubrimiento
    (cota inferior para el), no el remedio verificado del punto. Con la
    rasante nueva la corrida se repite: a ese escalon le faltan la
    verificacion que pesa el relleno (V7) y las que la siguen en la tabla
    (V8, V9 y la Fase 8), la longitud y el HW cambian, y los escalones
    menores se reevaluan con mas relleno encima.
    """
    # --- VE-6 (item 34; T11-03 (2), VE3-08 H3 a) --- SI SOLO INCUMPLE V4, el
    # resguardo es la segunda condicion de 7.A y se arregla subiendo la
    # rasante. Su delta lleva el HW dentro; BAJO CONTROL DE ENTRADA el HW no
    # depende de la longitud (el control de entrada lo fijan la seccion, la
    # embocadura y el caudal: Sec. 4.2), de modo que el delta con el HW del
    # escalon es COTA INFERIOR para el: con la rasante nueva la longitud
    # crece y el HW gobernante no puede bajar del de entrada. Bajo control
    # de SALIDA el HW cambia con la longitud y no se da.
    incumplidas = {v.codigo for v in completadas if not v.cumple}
    solo_resguardo = incumplidas == {CODIGO_RESGUARDO}
    if solo_resguardo and (resultado.control_gobernante
                           is not ControlGobernante.ENTRADA):
        return _delta_del_resguardo_bajo_salida(punto, material, seccion,
                                                resultado)
    if incumplidas and not solo_resguardo:
        return None, ("No se da delta de rasante para ese escalon: de lo que "
                      f"se le evaluo incumple {_codigos(completadas)}, y "
                      "darle cabida bajo la subrasante no basta para "
                      "aceptarlo")
    tamizado_rasante = import_module(MODULO_GEOMETRIA).tamizado_rasante
    try:
        t = tamizado_rasante(punto=punto, material=material, seccion=seccion,
                             HW=import_module(MODULO_VERIFICACIONES)
                             .hw_del_resguardo(punto=punto,
                                               resultado=resultado))
    except ErrorProyecto as exc:
        return None, ("No se da delta de rasante para ese escalon: el "
                      "tamizado de 7.A no se pudo calcular -- "
                      f"{type(exc).__name__}: {exc}")
    geometria_pura = (not t.factible
                      and t.condicion_gobernante is CondicionRasante.RECUBRIMIENTO)
    if solo_resguardo and not t.factible:
        return t.delta_rasante_m, _nota_delta_resguardo(t)
    if not geometria_pura:
        return None, ("No se da delta de rasante para ese escalon: el "
                      "tamizado de 7.A no lo deja como geometria pura -- "
                      f"{t.mensaje}")
    # Gobierna el recubrimiento: rasante minima = clave + exigible + paquete.
    # En un tubo el exigible es h_rec; en un marco, cero (T-3, H5: su
    # cobertura adoptada avisa y no bloquea).
    # --- paso 3 --- con el perfil de la via la rasante minima lleva ademas
    # el ajuste del punto bajo (rasante del cruce - equivalente).
    exigible = (t.cota_rasante_min - t.cota_clave - t.espesor_paquete
                - t.ajuste_perfil_m)
    provisional = f". PROVISIONAL: {t.aviso}" if t.provisional else ""
    # --- VE-3.11 (H3 b) --- EL DELTA DE 7.A NO CONTIENE V7, y ese escalon no
    # la tiene evaluada (no cabia: no habia relleno que pesar). Si con la
    # rasante que el delta propone V7 seguiria sin cumplir, se ROTULA, con el
    # relleno que V7 pide y el delta que eso daria: el revisor de los ensayos
    # de diseño midio un delta de 0.34 m para un TMC Ø 1.95 m que con esa
    # rasante seguia flotando. El numero del delta no cambia (es el de la
    # regla de T11-03); cambia lo que se dice de el.
    provisional += _rotulo_v7_del_delta(punto, material, seccion, t)
    return t.delta_rasante_m, (
        f"Delta de rasante de 7.A para ese escalon: {t.delta_rasante_m:.3f} m "
        f"(clave {t.cota_clave:.3f} msnm + recubrimiento exigible "
        f"{exigible:.4f} m + paquete "
        f"{t.espesor_paquete:.3f} m"
        + (f" + ajuste del perfil de la via {t.ajuste_perfil_m:+.3f} m"
           if t.perfil is not None else "")
        + f" = rasante minima {t.cota_rasante_min:.3f} "
        f"msnm; la actual es {t.cota_rasante_actual:.3f}). Es geometria -- no "
        "depende del HW -- y es COTA INFERIOR para ese escalon, no el remedio "
        "verificado del punto: con la rasante nueva la corrida se repite, "
        "porque a ese escalon le faltan las verificaciones que no llegaron a "
        "evaluarse, la longitud y el HW cambian y los escalones menores se "
        f"reevaluan con mas relleno{provisional}")


MENSAJE_SIN_DELTA_BAJO_SALIDA = (
    "No se da delta de rasante para ese escalon: de lo que se le evaluo solo "
    f"incumple {CODIGO_RESGUARDO} (el resguardo), pero gobierna el control "
    "de SALIDA y su HW cambia con la longitud, que crece con la rasante: el "
    "delta exigiria iterar 7.A con 7.B")


def _delta_del_resguardo_bajo_salida(punto: PuntoCritico, material: Material,
                                     seccion: Seccion,
                                     resultado: ResultadoHidraulico
                                     ) -> Tuple[Optional[float], str]:
    """
    --- VE-7 lote B, B2 (VE6-34 / VE3-08 H3a; decision del consultor Fable,
    triaje VE-7, 2026-11-20) --- El delta del resguardo de un escalon que no
    cabe y solo incumple V4 BAJO CONTROL DE SALIDA, como COTA INFERIOR
    rigurosa y sin iterar 7.A con 7.B.

    Por que el HW de ENTRADA: el HW gobernante es el mayor de los dos
    (HDS-5 num. 3.3.5, pag. impresa 3.25, `HDS5_3ED.3.3.5#GOBIERNA`: «The
    higher of the two is designated the controlling headwater elevation»),
    de modo que nunca baja del de entrada; y el de entrada lo fijan la
    seccion, la embocadura y el caudal, no la longitud (Sec. 4.2). Con la
    rasante nueva la longitud crece y el HW de salida cambia, pero el
    gobernante sigue siendo >= HW_entrada: el delta con HW_entrada es lo
    MINIMO que ese escalon necesita. Si con HW_entrada el resguardo ya cabe,
    no hay cota inferior util y se conserva el mensaje anterior.
    """
    tamizado_rasante = import_module(MODULO_GEOMETRIA).tamizado_rasante
    try:
        t = tamizado_rasante(punto=punto, material=material, seccion=seccion,
                             HW=import_module(MODULO_VERIFICACIONES)
                             .hw_del_resguardo(punto=punto,
                                               resultado=resultado,
                                               HW=resultado.HW_entrada))
    except ErrorProyecto as exc:
        return None, (f"{MENSAJE_SIN_DELTA_BAJO_SALIDA}; y el tamizado con el "
                      "HW de entrada no se pudo calcular -- "
                      f"{type(exc).__name__}: {exc}")
    if t.factible:
        return None, MENSAJE_SIN_DELTA_BAJO_SALIDA
    provisional = f". PROVISIONAL: {t.aviso}" if t.provisional else ""
    return t.delta_rasante_m, (
        f"Delta de rasante de 7.A para ese escalon: {t.delta_rasante_m:.3f} m, "
        "cota inferior con el HW de entrada (gobierna la condicion "
        f"{t.condicion_gobernante.value}: entrada {t.cota_entrada:.3f} msnm + "
        + ("HW_entrada" if getattr(getattr(punto, "opciones", None),
                                   "caja_entrada", None) is None
           else "carga del resguardo con caja de entrada (con el "
                "HW_entrada)")
        + f" {t.HW:.3f} m + resguardo {t.resguardo:.3f} m + paquete "
        f"{t.espesor_paquete:.3f} m = rasante minima {t.cota_rasante_min:.3f} "
        f"msnm; la actual es {t.cota_rasante_actual:.3f}). El escalon solo "
        "incumplia V4 y gobierna el control de SALIDA, cuyo HW cambia con la "
        f"longitud; el gobernante ({resultado.HW:.3f} m hoy) nunca baja del "
        "de entrada, que no depende de la longitud (HDS-5 num. 3.3.5). Es "
        "COTA INFERIOR para ese escalon, no el remedio verificado del punto: "
        "con la rasante nueva la corrida se repite (VE-7, ficha "
        f"VE7B-04){provisional}")


def _nota_delta_resguardo(t) -> str:
    """
    --- VE-6 (item 34; T11-03 (2)) --- La nota del delta de 7.A de un escalon
    que no cabe y solo incumple V4, bajo control de entrada.
    """
    provisional = f". PROVISIONAL: {t.aviso}" if t.provisional else ""
    return (
        f"Delta de rasante de 7.A para ese escalon: {t.delta_rasante_m:.3f} m "
        f"(gobierna la condicion {t.condicion_gobernante.value}: entrada "
        f"{t.cota_entrada:.3f} msnm + HW {t.HW:.3f} m + resguardo "
        f"{t.resguardo:.3f} m + paquete {t.espesor_paquete:.3f} m = rasante "
        f"minima {t.cota_rasante_min:.3f} msnm; la actual es "
        f"{t.cota_rasante_actual:.3f}). El escalon solo incumplia V4, el "
        "resguardo, y gobierna el control de ENTRADA: su HW no depende de la "
        "longitud, y con la rasante nueva el HW gobernante no baja de el. Es "
        "COTA INFERIOR para ese escalon, no el remedio verificado del punto: "
        "con la rasante nueva la corrida se repite (V7 y las que la siguen no "
        f"llegaron a evaluarse; VE-6, ficha T11-03){provisional}")


def _escalon_sin_cobertura(punto: PuntoCritico, material: Material,
                           seccion: Seccion,
                           resultado: ResultadoHidraulico
                           ) -> Optional[EscalonSinCabida]:
    """
    --- VE-6 (item 34, H8 de los ensayos del conducto) --- G1 DENTRO DEL
    BUCLE. El escalon que cumple TODA la Fase 5 se somete al tamizado de 7.A
    (`M7.tamizado_rasante`, el mismo de G1) antes de adoptarse. Si la rasante
    del CSV no lo alcanza, el escalon no se adopta: con V4 cumplida -- la
    segunda condicion escrita al reves -- lo que falta es la COBERTURA. Un
    escalon de igual o mayor altura no la mejora; uno MAS BAJO si (en el
    marco la serie no se ordena por altura), y por eso el bucle solo
    descarta el material si no queda ninguno mas bajo
    (`_escalon_restante_mas_bajo`). El `EscalonSinCabida` lleva el delta de
    G1 para ese escalon (`por_cobertura`).

    Si el tamizado no se puede calcular, None: el escalon se adopta como
    antes y la Fase 7 dira por que no hay G1 (ningun criterio que antes solo
    detenia la Fase 7 pasa a detener el diseño).
    """
    try:
        t = import_module(MODULO_GEOMETRIA).tamizado_rasante(
            punto=punto, material=material, seccion=seccion,
            HW=import_module(MODULO_VERIFICACIONES).hw_del_resguardo(
                punto=punto, resultado=resultado))
    except ErrorProyecto:
        return None
    # SOLO LA COBERTURA: el resguardo es V4, que ya es de la Fase 5. En un
    # marco la exigible es la clave bajo la subrasante (la adoptada avisa).
    exigible = (t.cota_por_cobertura_exigible if t.cobertura_como_aviso
                else t.cota_por_recubrimiento)
    if t.factible or not (exigible - t.cota_rasante_actual
                          > TOL_UMBRAL_NORMATIVO):
        return None
    provisional = f". PROVISIONAL: {t.aviso}" if t.provisional else ""
    nota = (f"Delta de rasante de G1 (7.A) para ese escalon: "
            f"{t.delta_rasante_m:.3f} m (gobierna la condicion "
            f"{t.condicion_gobernante.value}: rasante minima "
            f"{t.cota_rasante_min:.3f} msnm, con la clave a {t.cota_clave:.3f} "
            f"msnm, la cobertura {t.h_recubrimiento:.4f} m y el paquete "
            f"{t.espesor_paquete:.3f} m; la actual es "
            f"{t.cota_rasante_actual:.3f}). El escalon cumple toda la Fase 5 "
            "con la rasante actual, y mas relleno no empeora ninguna de ellas; "
            "con la rasante nueva la corrida se repite porque la longitud "
            f"cambia (VE-6){provisional}")
    return EscalonSinCabida(
        cota_clave=t.cota_clave,
        cota_subrasante=import_module(
            MODULO_VERIFICACIONES).subrasante_de_cobertura(punto),
        delta_rasante_m=t.delta_rasante_m, nota=nota, por_cobertura=True)


def _relleno_que_pide_v7(material: Material, seccion: Seccion
                         ) -> Tuple[Optional[float], str]:
    """
    --- VE-3.11 (H3 b) --- El relleno sobre la clave, m, que V7 pide para el
    escalon con el nivel de agua de archivo («en_la_clave»), y "" -- o None y
    el por que no se pudo pesar --. Despeja la fila V7 de la hoja de ruta,
    γ_DC·DC + γ_EV·γ_r·Bc·h >= γ_WA·U, con las MISMAS funciones de M8 que
    usa `M5.v7_flotacion` (U, DC, los γ y el peso del relleno): no hay una
    segunda formula.
    """
    m8 = import_module(MODULO_ESTRUCTURAL)
    try:
        if m8.regla_nivel_agua_v7() != m8.NIVEL_V7_EN_LA_CLAVE:
            return None, ("el nivel de agua de diseño de V7 no es el de "
                          "archivo y depende del freatico del punto")
        t = espesor_pared(material, seccion.altura)
        U = m8.empuje_flotacion_kn_m(seccion=seccion, espesor=t)
        DC, _ = m8.peso_propio_conducto_kn_m(material=material,
                                             seccion=seccion, espesor=t)
        g = m8.factores_carga_flotacion(material=material)
        gamma_r = ca.valor(m8.CRITERIO_PESO_RELLENO)
    except ErrorProyecto as exc:
        return None, f"{type(exc).__name__}: {exc}"
    h = (g.gamma_WA * U - g.gamma_DC * DC) / (
        g.gamma_EV * gamma_r * seccion.ancho_exterior(t))
    return max(h, 0.0), ""


def _rotulo_v7_del_delta(punto: PuntoCritico, material: Material,
                         seccion: Seccion, t) -> str:
    """
    --- VE-3.11 (H3 b) --- Lo que se agrega a la nota del delta de 7.A de un
    escalon que no cabe: si con esa rasante V7 seguiria sin cumplir, cuanto
    relleno pide y que delta daria; si no se pudo pesar, por que. Vacio si V7
    queda satisfecha con el delta de 7.A.
    """
    h_v7, por_que = _relleno_que_pide_v7(material, seccion)
    if h_v7 is None:
        return (f". V7 no se pudo pesar para ese escalon ({por_que}): el "
                "delta no la contiene")
    delta_v7 = (t.cota_clave + h_v7 + t.espesor_paquete + t.ajuste_perfil_m
                - t.cota_rasante_actual)
    if not delta_v7 > t.delta_rasante_m + TOL_UMBRAL_NORMATIVO:
        return ""
    return (f". CON ESA RASANTE ESE ESCALON SEGUIRIA SIN CUMPLIR V7: el "
            f"equilibrio de flotacion pide {h_v7:.3f} m de relleno sobre la "
            f"clave, un delta de {delta_v7:.3f} m (VE-3.11); el delta de 7.A "
            "no contiene V7")


def _escalon_sin_cabida(punto: PuntoCritico, material: Material,
                        seccion: Seccion, exc: ErrorProyecto,
                        completadas: Sequence[Verificacion],
                        resultado: Optional[ResultadoHidraulico]
                        ) -> Optional[EscalonSinCabida]:
    """
    Si la excepcion que detuvo el escalon es la de la clave que NO CABE bajo
    la subrasante, el `EscalonSinCabida` que lo describe; si no, None y el
    escalon sigue el camino de cualquier otro `ErrorProyecto`.

    SE RECONOCE POR GEOMETRIA, y son dos condiciones estructuradas, ninguna
    sobre el texto del mensaje: la excepcion es un `DatoInvalidoError` sobre
    `CAMPO_SUBRASANTE` levantado con la hidraulica del escalon ya resuelta
    (`resultado`: es la Fase 5 la que pesa el relleno), y la cota de clave
    del escalon (`M5.cota_clave`, la misma que uso V7) no deja relleno bajo
    la subrasante. La comparacion va
    en positivo y negada (forma MAT-D13) y con el umbral de M5,
    `TOL_UMBRAL_NORMATIVO`: «cabe» es `relleno > tolerancia`, y todo lo
    demas --tambien un NaN-- no cabe. Un `DatoInvalidoError` sobre la misma
    cota en un escalon cuya clave SI cabe es otra queja y no se toca.
    """
    if not isinstance(exc, DatoInvalidoError) or exc.campo != CAMPO_SUBRASANTE:
        return None
    if resultado is None:
        return None
    m5 = import_module(MODULO_VERIFICACIONES)
    try:
        clave = m5.cota_clave(punto=punto, material=material, seccion=seccion)
    except ErrorProyecto:
        return None
    # --- paso 3 --- con el perfil de la via, la subrasante del punto bajo
    # (la equivalente con la clave en su pendiente), la misma con que V7 se
    # detuvo: comparar con la del cruce dejaba la queja como dato invalido.
    subrasante = m5.subrasante_de_cobertura(punto)
    cabe = subrasante - clave > TOL_UMBRAL_NORMATIVO
    if cabe:
        return None
    delta, nota = _delta_de_7A(punto, material, seccion, completadas,
                               resultado)
    return EscalonSinCabida(cota_clave=clave, cota_subrasante=subrasante,
                            delta_rasante_m=delta, nota=nota)


def _lugar_sin_cabida(seccion: Seccion, sin_cabida: EscalonSinCabida) -> str:
    """El escalon y el par culpable: la clave y la subrasante, con el exceso."""
    if sin_cabida.por_cobertura:
        return (f"{seccion.etiqueta()} {MARCA_ESCALON_SIN_COBERTURA} (G1 de "
                f"7.A: clave a {sin_cabida.cota_clave:.3f} msnm, subrasante a "
                f"{sin_cabida.cota_subrasante:.3f} msnm)")
    return (f"{seccion.etiqueta()} {MARCA_ESCALON_SIN_CABIDA} (clave a "
            f"{sin_cabida.cota_clave:.3f} msnm, subrasante a "
            f"{sin_cabida.cota_subrasante:.3f} msnm: "
            f"{sin_cabida.exceso_m:+.3f} m)")


def _escalon_restante_mas_bajo(material: Material,
                               seccion: Seccion) -> Optional[Seccion]:
    """
    --- VE-6 (item 34; dictamen Fable 2026-11-20) --- El primer escalon que
    queda en la progresion del material con MENOS ALTURA que `seccion`, o
    None. En el tubo la progresion es ascendente y nunca lo hay; en el marco
    `M2.progresion_de_cajon` no ordena los pares (B, H) -- el orden lo
    declara el proyectista --, y un par siguiente mas bajo baja la clave y
    puede dejar la cobertura que el actual no deja. Se recorre con la misma
    guardia de progreso que el bucle (`_mismo_escalon`).
    """
    vistas: List[Seccion] = [seccion]
    siguiente = siguiente_seccion(material, seccion)
    while siguiente is not None and not any(
            _mismo_escalon(siguiente, v) for v in vistas):
        if siguiente.altura < seccion.altura - TOL_UMBRAL_NORMATIVO:
            return siguiente
        vistas.append(siguiente)
        siguiente = siguiente_seccion(material, siguiente)
    return None


def _motivo_escalon_sin_cabida(seccion: Seccion, sin_cabida: EscalonSinCabida,
                               completadas: Sequence[Verificacion],
                               mas_bajo: Optional[Seccion] = None) -> str:
    """
    El motivo, en la traza, del escalon que no cabe. El sujeto es el escalon
    y el hecho es geometrico: no cita la excepcion de M5, que para el bucle
    no es un dato invalido.
    """
    if sin_cabida.por_cobertura:
        sigue = (f"queda un escalon mas bajo en la progresion "
                 f"({mas_bajo.etiqueta()}), que baja la clave: la progresion "
                 "sigue" if mas_bajo is not None else
                 "ningun escalon restante es mas bajo, y uno de igual o mayor "
                 "altura no baja la clave: la progresion se detiene")
        return (f"{_lugar_sin_cabida(seccion, sin_cabida)}: cumple toda la "
                f"Fase 5, pero la rasante no le deja la cobertura minima; "
                f"{sigue}")
    if not completadas:
        evaluado = "no se le evaluo nada antes"
    elif all(v.cumple for v in completadas):
        evaluado = "lo que se le evaluo antes cumple"
    else:
        evaluado = f"de lo que se le evaluo antes incumple {_codigos(completadas)}"
    # --- VE-7 lote B, B1 --- solo con un escalon mas bajo por delante; sin
    # el, el texto es el de T11-03 (la traza del tubo no cambia).
    sigue = ("" if mas_bajo is None else
             f"; queda un escalon mas bajo en la progresion "
             f"({mas_bajo.etiqueta()}), que baja la clave: la progresion "
             "sigue")
    return (f"{_lugar_sin_cabida(seccion, sin_cabida)}: no hay relleno sobre "
            "la clave, y la verificacion que lo pesa y las que la siguen en "
            f"la tabla no se evaluan; {evaluado}{sigue}")


def _mas_bajo_o_ninguno(material: Material,
                        seccion: Seccion) -> Optional[Seccion]:
    """
    --- VE-7 lote B, B1 --- `_escalon_restante_mas_bajo` para la rama «no
    cabe» del bucle. Si recorrer el resto de la progresion levanta un
    `ErrorProyecto` (un escalon no designado mas arriba, por ejemplo), se lee
    como «ninguno mas bajo»: es exactamente lo que el bucle hacia antes de
    VE-7 en esta rama --descartar por rasante--, y el escalon que reventaria
    lo dira el material cuando se llegue a el, no esta consulta.
    """
    try:
        return _escalon_restante_mas_bajo(material, seccion)
    except ErrorProyecto:
        return None


def _motivo_descarte_por_rasante(seccion: Seccion,
                                 sin_cabida: EscalonSinCabida,
                                 escalon_anterior: Optional[str]) -> str:
    """
    El material se quedo sin sitio antes que sin catalogo: su progresion se
    detiene en el primer escalon que no cabe bajo la subrasante. Lleva el
    escalon que no cabe con sus dos cotas, la nota del delta de 7.A y el
    motivo del escalon anterior --que es por lo que hacia falta uno mayor--.
    No es «descartado por diametro requerido» (Anexo B): el tope que lo
    detuvo no es el del catalogo sino la rasante.
    """
    previo = ("Es el primer escalon del catalogo" if escalon_anterior is None
              else f"Escalon anterior: {escalon_anterior}")
    return (f"{MENSAJE_SIN_CABIDA}: {_lugar_sin_cabida(seccion, sin_cabida)} "
            f"y la progresion se detiene ahi. {sin_cabida.nota}. {previo}")


# ---------------------------------------------------------------------------
# Bucle interior: un material, el catalogo ascendente
# ---------------------------------------------------------------------------

def disenar_material(punto: PuntoCritico, material: Material, *,
                     Q: float, S: float, L: float, TW: float,
                     verificar: Verificador,
                     registrar: Optional[Registrador] = None,
                     transitar: Optional[Transitador] = None
                     ) -> Tuple[Optional[ResultadoPunto], str]:
    """
    Recorre el catalogo de Sec. 3.2 para UN material, de menor a mayor, y
    devuelve el par (resultado, motivo):

        (ResultadoPunto aceptado, "")   el primer diametro que pasa la Fase 5
        (None, motivo de descarte)      se agoto el catalogo bajo el tope, o
                                        el escalon siguiente no cabe bajo la
                                        subrasante (T11-03: descarte POR
                                        RASANTE, `_motivo_descarte_por_rasante`)

    En cada escalon llama a M3 (tirante normal, Sec. 4.1), a M4 (controles de
    entrada y salida, Sec. 4.2 y 4.3) y a M5 (Fase 5), en ese orden. El
    tirante normal se resuelve aqui y se le inyecta a M4 para no repetir
    Brent, y para poder distinguir en el motivo el escalon que ni siquiera
    transporta Q de aquel que lo transporta pero incumple una verificacion.

    Queda publica porque el bucle exterior no es el unico consumidor: correr
    los tres materiales y comparar sus diseños -- para la memoria de Sec. 3.4,
    que exige defender la eleccion -- es llamar a esta funcion tres veces.

    `registrar` es un observador opcional: recibe un `PasoDiseno` por cada
    escalon probado, en orden. Es lo que M11 necesita para publicar las
    iteraciones (Fase 11, entregable 1). No altera el diseño ni el retorno.

    `transitar` (almacenamiento-terraplen, ficha TPE-01): con el transito por
    embalse declarado, cada escalon se dimensiona con el caudal que sale del
    embalse CON ESA SECCION (`TransitoPorEmbalse.Q_adoptado_m3s`), no con
    `Q`, y el `ResultadoPunto` aceptado lleva su transito. `Q` sigue siendo
    el pico del racional.
    """
    # EL BUCLE RECORRE SECCIONES, NO DIAMETROS (C5). Pedia
    # `siguiente_diametro(material.tipo)` y construia `SeccionCircular(D)` con
    # lo que recibiera; un material de MARCO tiene el mismo `TipoMaterial` que
    # un tubo de concreto, de modo que esa llamada le habria devuelto la
    # progresion CIRCULAR y el punto se habria dimensionado como un tubo con
    # las constantes de HDS-5 de un cajon. Ningun numero habria salido
    # negativo ni infinito: solo equivocado. La progresion la elige la forma, y
    # quien la sabe es el catalogo.
    #
    # EL CAUDAL QUE ENTRA AL BARRIL ES Q/N, y esa es la otra mitad. Los
    # coeficientes de HDS-5, el radio hidraulico y el control de entrada son
    # POR BARRIL (regla vinculante #3): con N celdas se dimensiona UNA con
    # Q/N. Para la circular N vale 1 -- el catalogo no ofrece multibarril -- y
    # `caudal_por_celda` lo devuelve tal cual, sin invocar ningun criterio y
    # por lo tanto sin cambiar nada de lo que ya se imprimia.
    #
    # QUIEN REPARTE ES M4, NO ESTE BUCLE (EXT-M-03). Hasta EXT-2 el reparto
    # vivia aqui, MD resolvia Manning con Q/N y despues le pasaba a
    # `resolver_control` el Q TOTAL: las tres piezas de M4 corrian con 9.0
    # sobre un tirante resuelto para 3.0 (+113.8 % de HW y cambio de control
    # en el marco de tres celdas), y la memoria imprimia un Q que el tirante
    # no transporta. Ahora M4 recibe el Q del punto y reparte por dentro;
    # aqui se pide el MISMO reparto solo para resolver el tirante normal por
    # adelantado y poder decir en el motivo que el escalon no transporta el
    # caudal de la celda. `test_ext2_multicelda_transicion` espia las tres
    # piezas: ninguna puede ver el Q total.
    Q_barril = _caudal_por_barril(Q, material)
    # --- VE-5 (m8), item 23 (ficha T5-03) --- el material del catalogo; un
    # escalon de TMC puede volver a verificarse con la plancha que pide la
    # Fase 8, y el siguiente parte otra vez de este.
    material_del_catalogo = material
    seccion = siguiente_seccion(material)    # primer escalon del catalogo
    ultimo_motivo = "el catalogo no ofrecio ninguna seccion"
    ultimo_por_fase_8 = False
    visitadas: List[Seccion] = []
    # --- dictamen Fable (iii) --- los escalones que no cupieron (o no
    # tuvieron cobertura) y dejaron seguir la progresion a uno mas bajo: si
    # el catalogo se agota sin cerrar, el material sale POR RASANTE.
    sin_cabida_vistos: List[Tuple[Seccion, EscalonSinCabida]] = []

    while seccion is not None:
        # GUARDIA DE PROGRESO (EXT-A-03): un escalon ya visitado no se vuelve
        # a probar, se detiene. Sin ella, una progresion que devolviera el
        # mismo escalon -- por una serie de cajon con un par repetido, que
        # `M2.progresion_de_cajon` ya rechaza, o por cualquier regresion
        # futura del catalogo -- dejaba este bucle SIN TERMINO y colgaba la
        # GUI sin `ErrorProyecto` (medido: 50 escalones en 0.00 s). Se
        # compara con tolerancia, como `M2._misma_seccion`, y contra TODAS las
        # visitadas y no solo la anterior: el ciclo de longitud 2 tambien es
        # un bucle.
        _exigir_progreso(material, seccion, visitadas)
        visitadas.append(seccion)
        # Fuera del `try` a proposito: si la Fase 5 revienta, el escalon que
        # revento tiene que quedar en la traza CON la hidraulica que M3 y M4
        # si alcanzaron a resolver. Es lo unico que llega a la memoria cuando
        # ningun punto cierra, que es el estado de este expediente mientras
        # V5 siga sin `ancho_derecho_via_m` (§4.4, y la leccion de
        # NOR-MEM-01: el codigo lo calcula y el producto no lo muestra).
        resultado = None
        transito = None
        Q_escalon, Q_barril_escalon = Q, Q_barril
        try:
            if transitar is not None:
                transito = transitar(
                    seccion, material,
                    _carga_en_descarga_libre(seccion, material, S=S, L=L),
                    _carga_con_tw(seccion, material, S=S, L=L, TW=TW), Q)
                Q_escalon = transito.Q_adoptado_m3s
                Q_barril_escalon = _caudal_por_barril(Q_escalon,
                                                      material_del_catalogo)
            normal = resolver_manning(seccion=seccion, Q=Q_barril_escalon,
                                      S=S, material=material)

            if normal is None:
                ultimo_motivo = _motivo_sin_flujo_libre(
                    seccion, Q_barril_escalon, S, material)
                ultimo_por_fase_8 = False
                _registrar(registrar, material, seccion, aceptado=False,
                           motivo=ultimo_motivo)
            else:
                # No puede salir None: se le pasa el tirante normal ya
                # resuelto, y ese es el unico caso en que M4 devuelve None.
                # `Q` es el del PUNTO: M4 reparte por dentro con el mismo
                # `caudal_por_celda`, y `normal` es el de Q/N (su contrato).
                resultado = resolver_control(seccion=seccion, Q=Q_escalon,
                                             S=S, L=L, TW=TW,
                                             material=material, normal=normal)
                verificaciones = tuple(verificar(punto=punto,
                                                 material=material,
                                                 seccion=seccion,
                                                 resultado=resultado))
                if not verificaciones:
                    raise ValueError(
                        f"la Fase 5 devolvio cero verificaciones para "
                        f"{punto.id} con {material.nombre} "
                        f"{seccion.etiqueta()}: un "
                        "punto aceptado sin verificaciones no es defendible "
                        "en la memoria"
                    )

                nueva_plancha = (
                    _plancha_que_pide_la_fase_8(punto, material, seccion,
                                                verificaciones)
                    if all(v.cumple for v in verificaciones) else None)
                if nueva_plancha is not None:
                    _registrar(registrar, material, seccion, aceptado=False,
                               motivo=_motivo_otra_plancha(seccion,
                                                           nueva_plancha),
                               verificaciones=verificaciones,
                               resultado=resultado)
                    material = material_con_plancha_tmc(material,
                                                        nueva_plancha)
                    visitadas.pop()
                    continue
                sin_cobertura = (
                    _escalon_sin_cobertura(punto, material, seccion,
                                           resultado)
                    if all(v.cumple for v in verificaciones) else None)
                if sin_cobertura is not None:
                    # --- VE-6 (item 34, H8) --- G1 dentro del bucle. El
                    # material se descarta por rasante SOLO si ningun
                    # escalon restante es mas bajo (dictamen Fable: en el
                    # marco la serie (B, H) no se ordena por altura).
                    mas_bajo = _escalon_restante_mas_bajo(
                        material_del_catalogo, seccion)
                    motivo_cob = _motivo_escalon_sin_cabida(
                        seccion, sin_cobertura, verificaciones,
                        mas_bajo=mas_bajo)
                    _registrar(registrar, material, seccion, aceptado=False,
                               motivo=motivo_cob,
                               verificaciones=verificaciones,
                               resultado=resultado, sin_cabida=sin_cobertura)
                    if mas_bajo is None:
                        es_el_primero = not visitadas[:-1]
                        return None, _motivo_descarte_por_rasante(
                            seccion, sin_cobertura,
                            None if es_el_primero else ultimo_motivo)
                    ultimo_motivo = motivo_cob
                    sin_cabida_vistos.append((seccion, sin_cobertura))
                    ultimo_por_fase_8 = False
                elif all(v.cumple for v in verificaciones):
                    _registrar(registrar, material, seccion, aceptado=True,
                               motivo="", verificaciones=verificaciones,
                               resultado=resultado)
                    return ResultadoPunto(
                        punto=punto,
                        material=material,
                        seccion=seccion,
                        resultado_hidraulico=resultado,
                        verificaciones=verificaciones,
                        aceptado=True,
                        transito=transito,
                    ), ""

                else:
                    ultimo_motivo = _motivo_incumplimiento(seccion,
                                                           verificaciones)
                    ultimo_por_fase_8 = all(
                        (v.codigo or "").startswith(PREFIJO_CODIGO_FASE_8)
                        for v in verificaciones if not v.cumple)
                    _registrar(registrar, material, seccion, aceptado=False,
                               motivo=ultimo_motivo,
                               verificaciones=verificaciones,
                               resultado=resultado)
                    # --- VE-6 (item 34, H7) --- una falla que no depende de la
                    # seccion detiene la progresion: ningun escalon mayor la
                    # cambia.
                    independientes = [
                        v.codigo for v in verificaciones if not v.cumple
                        and v.codigo
                        in VERIFICACIONES_INDEPENDIENTES_DE_LA_SECCION]
                    if independientes:
                        return None, (
                            _motivo_descarte(material, ultimo_motivo,
                                             por_fase_8=False)
                            + ". La progresion se detiene en "
                            f"{seccion.etiqueta()}: "
                            f"{', '.join(independientes)} no depende de la "
                            "seccion (juzga la pendiente con que corre el "
                            "diseño, la misma en todo escalon), y ningun "
                            "otro escalon la cumpliria (VE-6)")
        except ErrorProyecto as exc:
            # El escalon probado queda en la traza ANTES de que la excepcion
            # siga subiendo: un escalon que revento es parte de lo que se
            # intento, y la memoria de un punto que no cerro es justamente la
            # que hay que publicar entera. Solo ErrorProyecto: un ValueError o
            # un ImportError es un fallo de programa y sube sin anotarse.
            # Las verificaciones que la Fase 5 SI alcanzo a evaluar viajan
            # dentro de la excepcion. Sin ellas, un escalon que revento en V5
            # --- que en este expediente son todos --- llegaba a la memoria
            # como un motivo de una linea, tirando el desarrollo de V1 a V4b
            # que si se calculo. Ver el docstring de `M5.verificar`.
            completadas = getattr(exc, ATRIBUTO_COMPLETADAS, ())
            # --- T11-03 --- EL ESCALON QUE NO CABE NO ES UN DATO INVALIDO.
            # Si lo que detuvo al escalon es que su clave ya no cabe bajo la
            # subrasante, el material no «revento»: se quedo sin sitio. Se
            # anota con sus dos cotas y con lo que si se le evaluo, y el
            # material se DESCARTA por rasante, con el motivo del escalon
            # anterior. La progresion termina aqui, que es donde
            # terminaba: los escalones recorridos son los mismos.
            sin_cabida = _escalon_sin_cabida(punto, material, seccion, exc,
                                             completadas, resultado)
            if sin_cabida is not None:
                # --- VE-7 lote B, B1 (VE6-34 / T11-03 (5); decision del
                # consultor Fable, triaje VE-7, 2026-11-20) --- la regla del
                # escalon mas bajo de G1 vale tambien aqui: en el marco la
                # serie (B, H) no se ordena por altura y un par siguiente
                # mas bajo baja la clave y puede caber. Se registra y la
                # progresion SIGUE; el material se descarta por rasante solo
                # si no queda ninguno mas bajo. En el tubo nunca lo hay y la
                # traza es la de siempre.
                mas_bajo = _mas_bajo_o_ninguno(material_del_catalogo,
                                               seccion)
                _registrar(registrar, material, seccion, aceptado=False,
                           motivo=_motivo_escalon_sin_cabida(
                               seccion, sin_cabida, completadas,
                               mas_bajo=mas_bajo),
                           verificaciones=completadas, resultado=resultado,
                           sin_cabida=sin_cabida)
                if mas_bajo is None:
                    es_el_primero = not visitadas[:-1]
                    return None, _motivo_descarte_por_rasante(
                        seccion, sin_cabida,
                        None if es_el_primero else ultimo_motivo)
                sin_cabida_vistos.append((seccion, sin_cabida))
                ultimo_motivo = _motivo_escalon_sin_cabida(
                    seccion, sin_cabida, completadas, mas_bajo=mas_bajo)
                ultimo_por_fase_8 = False
                material = material_del_catalogo
                seccion = siguiente_seccion(material, seccion)
                continue
            _registrar(registrar, material, seccion, aceptado=False,
                       motivo=_motivo_escalon_fallido(seccion, exc),
                       verificaciones=completadas,
                       resultado=resultado)
            raise

        material = material_del_catalogo
        seccion = siguiente_seccion(material, seccion)

    if sin_cabida_vistos:
        sec_r, sc_r = _el_de_menor_delta(sin_cabida_vistos)
        return None, (_motivo_descarte_por_rasante(sec_r, sc_r, ultimo_motivo)
                      + "; los escalones mas bajos que quedaban no cierran")
    return None, _motivo_descarte(material, ultimo_motivo,
                                  por_fase_8=ultimo_por_fase_8)


def pasada_con_cartelas(punto: PuntoCritico, aceptado: ResultadoPunto, *,
                        cartela: float, L: float, TW: float,
                        verificar: Verificador,
                        registrar: Optional[Registrador] = None
                        ) -> ResultadoPunto:
    """
    --- cierre C6 (auditoria del 2026-12-06, I2) --- LA PASADA CON CARTELAS.
    Cuando la Fase 8 adopta cartelas en el portico del marco aceptado
    ('cartelas_portico', `M8._con_la_cartela_que_cierra`), el barril que el
    agua ve ya no es el rectangulo B x H: las cartelas a 45 grados le quitan
    las cuatro esquinas. Aqui se repiten UNA vez las Fases 4 y 5 de esa obra
    con la seccion con cartelas (`SeccionRectangular(B, H, cartela=c)`: area,
    perimetro mojado y ancho superficial con las cartelas, y el tirante
    critico por Brent):

        M3  tirante normal (Manning) con Q/N
        M4  controles de entrada y salida, con el mismo Q, S, L y TW
        M5  la tabla entera de verificaciones (V1 a V9 y lo demas)

    con el mismo material, el mismo caudal (el del resultado aceptado; con
    transito por embalse, el que ya se adopto: no se vuelve a transitar) y la
    misma pendiente. El paso 4.C (fundamento F4.CARTELAS) se antepone a los
    de M4 y dice cuanto cambian el area y la carga.

    Devuelve el `ResultadoPunto` de la pasada: ACEPTADO si la tabla entera
    sigue cumpliendo, con la seccion con cartelas; si algo deja de cumplir
    (V5, el margen de nivel, es lo que se espera ver), NO aceptado, con su
    motivo, y la obra queda bloqueada: no se relaja nada ni se vuelve a la
    seccion sin cartelas, que no es la que se construye. Un `ErrorProyecto`
    de la Fase 5 queda en la traza y sube (el servicio lo registra como
    bloqueo de la etapa).
    """
    material, seccion_0 = aceptado.material, aceptado.seccion
    hid_0 = aceptado.resultado_hidraulico
    seccion = dataclasses.replace(seccion_0, cartela=cartela)
    Q, S = hid_0.Q, hid_0.S
    Q_barril = _caudal_por_barril(Q, material)
    normal = resolver_manning(seccion=seccion, Q=Q_barril, S=S,
                              material=material)
    if normal is None:
        motivo = (_motivo_sin_flujo_libre(seccion, Q_barril, S, material)
                  + " (pasada con cartelas, paso 4.C)")
        _registrar(registrar, material, seccion, aceptado=False,
                   motivo=motivo)
        return ResultadoPunto(punto=punto, aceptado=False, material=material,
                              seccion=seccion, motivo_rechazo=motivo,
                              transito=aceptado.transito)
    resultado = resolver_control(seccion=seccion, Q=Q, S=S, L=L, TW=TW,
                                 material=material, normal=normal)
    HW_0 = max(hid_0.HW_entrada, hid_0.HW_salida)
    HW_1 = max(resultado.HW_entrada, resultado.HW_salida)
    celdas = resultado.numero_celdas
    p = paso(
        "F4.CARTELAS",
        codigo="4.C",
        que="Pasada con cartelas: las Fases 4 y 5 de la obra se repiten con "
            "la seccion que descuenta las cartelas del portico",
        formula="A_llena = B*H - 2 c^2;  A(y), P(y) y T(y) con las cartelas "
                "a 45 grados de cateto c;  y_c por Q^2 T = g A^3",
        citas_textuales=("MC_HHD.4.1.1.3.6", "HDS5_3ED.A.3.1#CRITICO"),
        sustitucion=(
            *seccion.magnitudes_de_forma(),
            Magnitud("c", cartela, "m", "cartela que adopta el portico "
                     "(Fase 8, criterio 'cartelas_portico' [A])",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("A_llena sin cartelas", seccion_0.area_llena, "m2",
                     "B*H de una celda", cifras=CIFRAS_MAGNITUD),
            Magnitud("A_llena con cartelas", seccion.area_llena, "m2",
                     "B*H - 2 c^2: las cuatro esquinas de la celda",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("HW sin cartelas", HW_0, "m",
                     f"control de {hid_0.control_gobernante.value}, la "
                     "pasada del bucle", cifras=CIFRAS_MAGNITUD)),
        resultado=Magnitud(
            "HW", HW_1, "m",
            f"con cartelas, control de {resultado.control_gobernante.value}"
            f" ({HW_1 - HW_0:+.3f} m frente a la seccion sin cartelas)",
            cifras=CIFRAS_MAGNITUD),
        veredicto=Veredicto(
            tipo=TipoDeVeredicto.SIN_VEREDICTO,
            explicacion="paso de calculo: lo juzga la tabla de la Fase 5 "
                        "que sigue, con esta seccion"),
        nota_del_proyecto=(
            f"El portico de esta obra lleva cartelas de {cartela:.2f} m en "
            f"las cuatro esquinas de {'cada celda' if celdas > 1 else 'la celda'}"
            ", y el agua no ocupa ese concreto: con el flujo lleno o la "
            "entrada sumergida faltan las cuatro (2 c^2 por celda), y con "
            "lamina libre las dos de abajo. La hidraulica de la tabla de "
            "diseño y las verificaciones de la Fase 5 que siguen son las de "
            "esta seccion. Una sola pasada: el portico no depende de la "
            "hidraulica, y la cartela que adopta es la misma."))
    resultado = dataclasses.replace(resultado, pasos=(p,) + resultado.pasos)
    try:
        verificaciones = tuple(verificar(punto=punto, material=material,
                                         seccion=seccion, resultado=resultado))
    except ErrorProyecto as exc:
        # Como en el bucle: la pasada que revento queda en la traza con la
        # hidraulica que si se resolvio y lo que la Fase 5 alcanzo a evaluar.
        _registrar(registrar, material, seccion, aceptado=False,
                   motivo=_motivo_escalon_fallido(seccion, exc)
                   + " (pasada con cartelas, paso 4.C)",
                   verificaciones=getattr(exc, ATRIBUTO_COMPLETADAS, ()),
                   resultado=resultado)
        raise
    if verificaciones and all(v.cumple for v in verificaciones):
        _registrar(registrar, material, seccion, aceptado=True, motivo="",
                   verificaciones=verificaciones, resultado=resultado)
        return dataclasses.replace(aceptado, seccion=seccion,
                                   resultado_hidraulico=resultado,
                                   verificaciones=verificaciones)
    motivo = (_motivo_incumplimiento(seccion, verificaciones)
              + ". La seccion sin cartelas cumplia; con las cartelas que el "
              "portico necesita, no (pasada con cartelas, paso 4.C). No se "
              "relaja nada: declarar otra seccion, otro canto o "
              "'cartelas_portico' = sin_cartelas con un canto que cierre el "
              "cortante")
    _registrar(registrar, material, seccion, aceptado=False, motivo=motivo,
               verificaciones=verificaciones, resultado=resultado)
    return ResultadoPunto(punto=punto, aceptado=False, material=material,
                          seccion=seccion, resultado_hidraulico=resultado,
                          verificaciones=verificaciones,
                          motivo_rechazo=motivo, transito=aceptado.transito)


def _plancha_que_pide_la_fase_8(punto: PuntoCritico, material: Material,
                                seccion: Seccion,
                                verificaciones: Sequence[Verificacion]
                                ) -> Optional[str]:
    """
    --- VE-5 (m8), item 23 (ficha T5-03) --- Si el escalon de TMC que cumple
    la Fase 5 lo cumple con una plancha MAS GRUESA que la del material, esa
    plancha (`M8.plancha_requerida_tmc`); si no, None. Solo cuando la Fase 8
    del TMC corrio (su F8.AREA esta en la tabla): a nivel de perfil con el
    metodo diferido no hay plancha elegida.
    """
    if material.tipo is not TipoMaterial.TMC or not any(
            v.codigo == CODIGO_AREA_FASE_8 for v in verificaciones):
        return None
    return plancha_requerida_tmc(punto=punto, material=material,
                                 seccion=seccion)


def _motivo_otra_plancha(seccion: Seccion, plancha: str) -> str:
    return (f"{seccion.etiqueta()}: cumple la Fase 5 con la plancha {plancha}"
            ", mas gruesa que la de la geometria; el escalon se vuelve a "
            "verificar con ella (la clave fisica, V7 y la Fase 8 la usan; "
            "ficha T5-03)")


def _mismo_escalon(a: Seccion, b: Seccion) -> bool:
    """Dos secciones son el mismo escalon del catalogo, con tolerancia."""
    if abs(a.altura - b.altura) > TOL_UMBRAL_NORMATIVO:
        return False
    ancho_a, ancho_b = getattr(a, "B", None), getattr(b, "B", None)
    if ancho_a is None or ancho_b is None:
        return ancho_a is ancho_b          # las dos circulares
    return abs(ancho_a - ancho_b) <= TOL_UMBRAL_NORMATIVO


def _exigir_progreso(material: Material, seccion: Seccion,
                     visitadas: Sequence[Seccion]) -> None:
    """
    La progresion tiene que AVANZAR: la seccion nueva no puede ser una ya
    visitada (EXT-A-03). Es `DatoInvalidoError` sobre el criterio del que
    sale la progresion -- y por tanto `ErrorProyecto`, que `servicio._etapa`
    captura y la GUI muestra --, nunca un bucle.
    """
    if not any(_mismo_escalon(seccion, v) for v in visitadas):
        return
    clave = (clave_de_la_serie(material)
             if material.forma is FormaSeccion.RECTANGULAR
             else "diametros_normalizados")
    raise DatoInvalidoError(
        clave, valor=seccion.etiqueta(),
        motivo=f"la progresion del catalogo de {material.nombre} no avanza: "
               f"el escalon {seccion.etiqueta()} ya se habia probado "
               f"({len(visitadas)} escalones recorridos). Un catalogo que "
               "vuelve a un escalon anterior no termina nunca; se detiene "
               "aqui en vez de colgar la corrida",
    )


@dataclasses.dataclass(frozen=True)
class _AlternativaOmitida:
    """Una alternativa que no se prueba en un material, con su porque."""

    texto: str


@dataclasses.dataclass(frozen=True)
class _AlternativaFallida:
    """
    Una alternativa cuyo catalogo no se pudo construir (un criterio del marco
    sin declarar, uno mal declarado): viaja como un candidato mas para que el
    bucle de `disenar_punto` la clasifique con las mismas reglas que a un
    material que se detuvo. `nombre` es su rotulo en la memoria.
    """

    nombre: str
    error: ErrorProyecto


def _candidatos_de_las_alternativas(punto, alternativas, durabilidad):
    """
    --- generalizar-opciones-obra --- Los candidatos de MD con la busqueda de
    alternativas: los materiales de cada alternativa en orden
    (`M2.materiales_de_la_alternativa`), las alternativas que no aplican a un
    material (`_AlternativaOmitida`) y las que no se pudieron construir
    (`_AlternativaFallida`).
    """
    for indice, alternativa in enumerate(alternativas):
        try:
            candidatos = materiales_de_la_alternativa(punto, alternativa,
                                                      durabilidad)
        except ErrorProyecto as exc:
            yield indice, _AlternativaFallida(
                nombre=(("Marco de concreto" if alternativa.forma is
                         FormaSeccion.RECTANGULAR else "Tubos")
                        + f" ({alternativa.rotulo})"),
                error=exc)
            continue
        for candidato in candidatos:
            yield indice, (_AlternativaOmitida(
                f"{candidato} ({alternativa.rotulo}: no se prueba)")
                if isinstance(candidato, str) else candidato)


def _caudal_por_barril(Q: float, material: Material) -> float:
    """
    El caudal que entra a UNA celda: Q/N (regla vinculante #3).

    DESDE EXT-2 ES UN ALIAS DE `M4.caudal_por_celda` (EXT-M-03): el reparto
    vive en la pieza que consume el caudal, y este bucle lo pide por la MISMA
    funcion para que no haya dos repartos que puedan divergir. Se conserva
    con su nombre porque la suite lo llama y porque nombra lo que MD hace
    con el resultado: resolver el tirante normal del barril por adelantado.

    Lo que sigue valiendo, y esta escrito en M4: la circular no invoca ningun
    criterio -- N vale 1 por construccion del catalogo --, y el marco lee
    'n_celdas_cajon' por `M2.numero_de_celdas`, la misma lectura con la misma
    guardia que V6. Con el criterio declarado, el numero de celdas es una
    DECISION escrita y V6 depende de ella.
    """
    Q_celda, _ = caudal_por_celda(Q, material)
    return Q_celda




# ---------------------------------------------------------------------------
# Bucle exterior: un punto, los materiales candidatos
# ---------------------------------------------------------------------------

def disenar_punto(punto: PuntoCritico, *, L: float, TW: float,
                  Q: Optional[float] = None, S: Optional[float] = None,
                  verificar: Optional[Verificador] = None,
                  registrar: Optional[Registrador] = None,
                  durabilidad: Optional[DictamenDurabilidad] = None,
                  transitar: Optional[Transitador] = None,
                  ) -> ResultadoPunto:
    """
    Diseño hidraulico completo de un punto critico: recorre los materiales
    candidatos de M2 (Sec. 3.4) y, dentro de cada uno, el catalogo ascendente
    de Sec. 3.2, hasta que un par (material, seccion) pase TODAS las
    verificaciones
    de la Fase 5. Devuelve ese `ResultadoPunto`.

    Argumentos
    ----------
    L   m   longitud del conducto. Es dato: la calcula la Fase 7 (7.B, ancho
            de plataforma + proyeccion de taludes, afectada por el esviaje).
    TW  m   tirante en el cuerpo receptor sobre el fondo de la SALIDA, no una
            cota. Criterio 'TW_receptor' (Tablero 3.1); quien lo pase declara
            con que escenario lo obtuvo. TW = 0 es salida libre.
    Q   m3/s  caudal de diseño. Por defecto `punto.exigir("Q_m3s")`, que lanza
            DatoFaltanteError si la fila lo trajo vacio. Se admite explicito
            porque el caudal de las Familias B y C no sale de esa columna
            (Sec. 2.3): B es el del drenaje longitudinal y C el del canal.
    S   m/m pendiente del conducto. Por defecto la del cauce,
            `punto.exigir("S_cauce")`: Sec. 7.B fija que la pendiente de la
            alcantarilla es la del cauce y que V2 nunca la restringe (Sec. 5.2).
    verificar   funcion de la Fase 5. Por defecto, la de M5 (ver el docstring
            del modulo).
    durabilidad dictamen de `M2.matriz_durabilidad` para este punto (Sec.
            3.3; T-4). Los materiales que excluye no entran en el bucle; sin
            dictamen, o con uno no aplicado por falta de ensayos, los
            candidatos son los de siempre.
    transitar   el transito por el embalse al pie del terraplen (ver
            `disenar_material`; almacenamiento-terraplen, ficha TPE-01):
            con el, cada escalon de cada material se dimensiona con el
            caudal que sale del embalse con esa seccion. None: el de siempre.
    registrar   observador opcional del bucle (ver `disenar_material`). Recibe
            los escalones de TODOS los materiales recorridos, en orden, tambien
            cuando la llamada termina en DisenoNoFactibleError: la traza de un
            punto que no cerro es justamente la que hay que publicar.

    Lanza DisenoNoFactibleError si todos los materiales candidatos SE
    EVALUARON y ninguno cumple, con el motivo del ultimo fallo de cada uno --
    nunca un resultado silencioso ni un diametro fuera de catalogo.
    `delta_rasante_m` sale vacio SALVO en el caso de T11-03: cuando la
    progresion de algun material se detiene porque su escalon siguiente no
    cabe bajo la subrasante, el motivo lo encabeza «NO FACTIBLE POR RASANTE»
    y el delta es el del tamizado de 7.A de ese escalon, si es geometria pura
    (`_resumen_por_rasante`; cota inferior para ese escalon, y lo dice).

    Un material que lanza ErrorProyecto a mitad del catalogo no mata el punto:
    se descarta como material, con su causa citada entera en el motivo, y el
    bucle sigue con el siguiente candidato. Los escalones que reventaron
    quedan igualmente en la traza de `registrar`. (El escalon que no cabe
    bajo la subrasante no es uno de esos: `disenar_material` lo devuelve
    como descarte por rasante, sin excepcion.)

    Y UN DATO INVALIDO DEL PUNTO NO ES «NO FACTIBLE» (T11-03, el «hermano»):
    si ningun candidato cierra y un `DatoInvalidoError` de un dato del punto,
    levantado por la Fase 5, detuvo un escalon que cumplia lo demas --o un
    dato invalido del punto, de la Fase 5 o de antes, detuvo a todos los
    candidatos--, sale esa excepcion, con su `campo`. Y si un candidato
    cierra, el de la Fase 5 en un material anterior lo bloquea igual. Ver
    `_exigir_datos_validos` y `_exigir_datos_validos_al_aceptar`, que dicen
    tambien lo que dejan fuera.

    Distincion entre BLOQUEADO y NO FACTIBLE
    ----------------------------------------
    Si algun candidato quedo bloqueado por un criterio vacio, sale
    `CriterioPendienteError` y no `DisenoNoFactibleError` -- incluido el caso
    mixto y el caso en que un candidato posterior si cerro. Ver
    `_exigir_criterios_declarados`, que es donde esta el fundamento.

    Y LO MISMO PARA «NO EVALUABLE» (EXT-3; EXT-M-02, PC-27). Si un candidato
    se detuvo en `MetodoNoEvaluableError` --V1 o V2 bajo control de salida
    con el barril parcialmente lleno-- el material NO se descarta ni el punto
    sale «no factible»: no se evaluo, y «no se evaluo» no es «no cumple». Se
    acumula como los criterios pendientes y se relanza el primero, tambien
    cuando un candidato posterior si cerro (se estaria eligiendo ese material
    por descarte de otro que nunca se llego a evaluar). Subir de diametro no
    lo resuelve --el control de salida sigue gobernando-- y recorrer el
    catalogo hasta `DisenoNoFactibleError` seria rechazar por una condicion
    que ningun diametro puede cumplir.

    PENDIENTE DELIBERADO (fuera del alcance de la tarea que introdujo esto):
    cuando cada material se detiene en un criterio vacio DISTINTO, solo la
    primera clave viaja como excepcion, porque `CriterioPendienteError` lleva
    una sola `clave`. Las demas quedan en la traza de `PasoDiseno` y en las
    'iteraciones' del informe, pero no como filas estructuradas del bloque de
    pendientes de M11 ni como avisos "falta declarar" de la GUI. Exponer las
    tres exige un campo nuevo en modelos.py -- una excepcion que admita varias
    claves -- y eso toca la taxonomia de excepciones, que se decide aparte.
    """
    if verificar is None:
        verificar = _verificador_de_M5()

    Q = punto.exigir("Q_m3s") if Q is None else Q
    S = punto.exigir("S_cauce") if S is None else S

    # --- generalizar-opciones-obra --- LAS ALTERNATIVAS DE LA OBRA
    # (`M2.alternativas_de_la_obra`). Sin busqueda ni nada declarado hay una
    # sola, la del catalogo, y el bucle es el de siempre: los materiales de
    # `materiales_candidatos`, construidos ANTES del bucle (un criterio del
    # marco sin declarar detiene el punto alli, como antes). Con varias, se
    # recorren EN ORDEN y cada una aporta sus materiales: la primera que
    # cierra gana, y la memoria dice por que se descartaron las anteriores
    # (`ResultadoPunto.alternativas_descartadas`). Una alternativa que no se
    # puede ni construir --un criterio del marco sin declarar-- se trata como
    # un material que se detuvo: «no se evaluo» no es «no cumple», y las
    # mismas reglas de abajo deciden.
    alternativas = alternativas_de_la_obra(punto)
    busca = not (len(alternativas) == 1
                 and alternativas[0].es_la_del_catalogo)
    if busca:
        con_indice = tuple(_candidatos_de_las_alternativas(
            punto, alternativas, durabilidad))
        indices = tuple(i for i, _ in con_indice)
        candidatos = tuple(c for _, c in con_indice)
        # Una alternativa que no se pudo construir cuenta como candidato: el
        # bucle la clasifica (un criterio pendiente sale como tal, no como
        # «no factible»). Solo sin ninguno de los dos no hay material.
        if not any(isinstance(c, (Material, _AlternativaFallida))
                   for c in candidatos):
            omitidas = [c.texto for c in candidatos
                        if isinstance(c, _AlternativaOmitida)]
            if omitidas:
                # Ninguna alternativa aplica a ningun material: es la
                # embocadura (o los barriles) que la obra declara, no el
                # catalogo. Se corrige el dato, no se declara «no factible».
                raise DatoInvalidoError(
                    "embocadura_conducto_del_punto",
                    valor=punto.opciones.embocadura, id_punto=punto.id,
                    motivo="ninguna alternativa de la obra aplica a ningun "
                           "material candidato: " + " | ".join(omitidas))
            raise DisenoNoFactibleError(
                motivo=_motivo_sin_candidatos(punto, durabilidad),
                id_punto=punto.id)
    else:
        candidatos = materiales_candidatos(punto, durabilidad)
        if not candidatos:
            raise DisenoNoFactibleError(
                motivo=_motivo_sin_candidatos(punto, durabilidad),
                id_punto=punto.id)
        indices = (0,) * len(candidatos)

    fallos: List[str] = []
    pendientes: List[CriterioPendienteError] = []
    faltantes: List[DatoFaltanteError] = []
    no_evaluables: List[MetodoNoEvaluableError] = []
    invalidos_de_criterio: List[DatoInvalidoError] = []
    invalidos_del_punto: List[DatoInvalidoError] = []      # T11-03 (C, 3, 4)
    # T11-03 (A, B): el escalon que no cupo de cada material descartado por
    # rasante, con su material -- de ahi salen el rotulo y el delta del punto.
    por_rasante: List[Tuple[Material, PasoDiseno, Tuple[PasoDiseno, ...]]] = []

    # Los escalones de CADA material, ademas de pasarlos al observador: es
    # lo que permite decir, cuando un material se detiene por un dato que
    # falta, cuales de sus escalones SI se evaluaron y desde cual no (H1 de
    # la auditoria de T-4).
    escalones: List[PasoDiseno] = []
    # --- VE-3.13 --- TODOS los escalones recorridos, de todos los
    # materiales y en orden, con su `Material`: los necesita
    # `_gobierno_por_receptor` para saber que diametro adoptaria «aviso».
    recorridos: List[Tuple[Material, PasoDiseno]] = []
    material_en_curso: List[Material] = []

    def _anota(paso_diseno: PasoDiseno) -> None:
        escalones.append(paso_diseno)
        recorridos.append((material_en_curso[-1], paso_diseno))
        if registrar is not None:
            registrar(paso_diseno)

    probados = 0
    # --- generalizar-opciones-obra --- DONDE EMPIEZA LA ALTERNATIVA EN CURSO
    # en cada lista de «no se evaluo». Las reglas de abajo (un material mas
    # preferente que no se evaluo bloquea al que cierra) valen DENTRO de una
    # alternativa, que es donde se compara un material con otro; una
    # alternativa ANTERIOR que no se pudo evaluar queda descartada con su
    # porque en `fallos` (y en `alternativas_descartadas`), pero no impide
    # adoptar la que cumple: el orden de la busqueda es de costo, no una
    # preferencia de catalogo. Con una sola alternativa (sin busqueda) las
    # listas se leen enteras, como siempre.
    inicio_de: dict = {}
    alternativa_en_curso = None
    for indice, candidato in zip(indices, candidatos):
        if indice != alternativa_en_curso:
            alternativa_en_curso = indice
            inicio_de = {id(lista): len(lista) for lista in (
                pendientes, faltantes, no_evaluables, invalidos_de_criterio,
                invalidos_del_punto)}
        if isinstance(candidato, _AlternativaOmitida):
            # Una alternativa que las tablas no traen para ese material: no
            # se prueba, y la memoria dice por que.
            fallos.append(candidato.texto)
            continue
        probados += 1
        del escalones[:]
        fallida = isinstance(candidato, _AlternativaFallida)
        material = None if fallida else candidato
        nombre = candidato.nombre
        material_en_curso.append(material)
        try:
            if fallida:
                raise candidato.error
            resultado, motivo = disenar_material(
                punto, material, Q=Q, S=S, L=L, TW=TW, verificar=verificar,
                registrar=_anota, transitar=transitar)
        except CriterioPendienteError as exc:
            # Bloqueo, no descarte: este material no se evaluo, y "no se
            # evaluo" no es "no cumple". Se anota aparte de `fallos` porque
            # decide que excepcion sale del punto (ver mas abajo).
            fallos.append(f"{nombre}: {_motivo_material_fallido(exc)}")
            pendientes.append(exc)
            continue
        except DatoFaltanteError as exc:
            # Tampoco es un descarte (PC-28): al material le FALTA un dato, y
            # "falta un dato" no es "no cumple". Se acumula: si a TODOS los
            # candidatos les falta uno, el punto no es «no factible», esta
            # incompleto, y lo que sale es el primer DatoFaltanteError con su
            # `campo`, que es la columna que el tablero tiene que mostrar.
            fallos.append(f"{nombre}: " + (
                _motivo_material_fallido(exc) if fallida else
                _motivo_escalones_sin_evaluar(material, escalones, exc)))
            faltantes.append(exc)
            continue
        except MetodoNoEvaluableError as exc:
            # Tampoco es un descarte (EXT-3): el metodo disponible no alcanza
            # a evaluar la verificacion en este material, y eso vale igual
            # para los que siguen. Se acumula y decide la excepcion que sale.
            fallos.append(f"{nombre}: {_motivo_material_fallido(exc)}")
            no_evaluables.append(exc)
            continue
        except DatoInvalidoError as exc:
            if exc.campo in ca.CRITERIOS:
                # Tampoco es un descarte (auditor de C05): el dato invalido
                # es el VALOR DE UN CRITERIO que un consumidor rechazo --el
                # y/D maximo o el piso de velocidad relajados por encima de
                # lo que la fuente concede--, y eso vale igual para todos
                # los materiales. Tragarlo aqui rotulaba «material no
                # evaluable» tres veces y sacaba el punto como NO FACTIBLE
                # con `criterio: None`; lo que corresponde es el bloqueo
                # DATO_INVALIDO con la clave del criterio, como en la Fase 2
                # con 'riesgo_admisible_propietario'.
                fallos.append(f"{nombre}: {_motivo_material_fallido(exc)}")
                invalidos_de_criterio.append(exc)
                continue
            # Un dato invalido DEL PUNTO no se traga (T11-03, el «hermano», y
            # sus abiertos 3 y 4): se acumula, lo levantara la Fase 5 --la
            # excepcion trae lo que se le evaluo antes,
            # `verificaciones_completadas`-- o M3 / M4 antes de ella. Si un
            # candidato posterior cierra, el de la Fase 5 lo bloquea
            # (`_exigir_datos_validos_al_aceptar`); si ninguno cierra, decide
            # `_exigir_datos_validos`: no se declara «no factible» un punto
            # al que hay que CORREGIRLE un dato. El escalon que no cabe bajo
            # la subrasante ya no llega aqui: `disenar_material` lo devuelve
            # como descarte por rasante.
            fallos.append(f"{nombre}: {_motivo_material_fallido(exc)}")
            invalidos_del_punto.append(exc)
            continue
        except ErrorProyecto as exc:
            # Un material que revienta se descarta COMO MATERIAL y el bucle
            # sigue con el siguiente candidato. Antes la excepcion subia hasta
            # el llamador y mataba el punto entero, de modo que un fallo del
            # PRIMER candidato dejaba a los otros dos sin intentarse siquiera:
            # el punto salia "no evaluable" cuando podia tener diseño con otro
            # material. El motivo queda citado entero, con su tipo.
            fallos.append(f"{nombre}: {_motivo_material_fallido(exc)}")
            continue

        if resultado is not None:
            # Un candidato cerro. Si ALGUNO de los anteriores -- todos ellos
            # mas preferentes en el orden de M2 -- quedo bloqueado por un
            # criterio vacio, el punto NO esta diseñado: estaria eligiendo
            # este material por descarte de otro que nunca se llego a evaluar,
            # y la memoria no podria defender la eleccion de Sec. 3.4.
            def de_esta(lista):
                return lista[inicio_de.get(id(lista), 0):]
            _exigir_criterios_declarados(de_esta(pendientes))
            _exigir_criterios_validos(de_esta(invalidos_de_criterio))
            _exigir_metodo_evaluable(de_esta(no_evaluables))
            _exigir_datos_validos_al_aceptar(de_esta(invalidos_del_punto))
            _exigir_datos_presentes(de_esta(faltantes))
            # --- VE-3.13 (decision 8 del dueño) --- si el diametro lo
            # goberno el NIVEL DEL RECEPTOR, se dice; el diametro no cambia.
            gobierno = _gobierno_por_receptor(punto, resultado, recorridos,
                                              verificar)
            if gobierno is not None:
                resultado = dataclasses.replace(
                    resultado, gobierno_por_receptor=gobierno)
            if busca:
                # --- generalizar-opciones-obra --- por que se descartaron
                # las alternativas anteriores, en el orden en que se probaron.
                resultado = dataclasses.replace(
                    resultado, alternativas_descartadas=tuple(fallos))
            return resultado

        fallos.append(f"{nombre}: {motivo}")
        # --- dictamen Fable (iii) --- ALGUN escalon sin cabida, no solo el
        # ultimo: el de menor delta.
        con_cabida = [(e.seccion, e) for e in escalones
                      if e.sin_cabida is not None]
        if con_cabida:
            por_rasante.append((material, _el_de_menor_delta(
                [(e, e.sin_cabida) for _s, e in con_cabida])[0],
                tuple(escalones)))

    # Ningun candidato cerro. Antes de declarar el punto NO FACTIBLE hay que
    # poder afirmar que todos se evaluaron de verdad: ver las tres funciones.
    _exigir_criterios_declarados(pendientes)
    _exigir_criterios_validos(invalidos_de_criterio)
    _exigir_metodo_evaluable(no_evaluables)
    _exigir_datos_validos(invalidos_del_punto, probados)

    # --- T-5 (cierre) --- UN PUNTO AL QUE SOLO LE FALTA UN DATO NO ES «NO
    # FACTIBLE». Desde T-5 la Fase 8 puede detener con `DatoFaltanteError` un
    # escalon que CUMPLE toda la tabla de la Fase 5: el tubo de concreto que
    # pide una clase de M 170M sin transcribir, el HDPE sin el perfil del
    # fabricante. Ese material no fallo: quedo sin verificar con un dato que
    # se puede conseguir, y declarar el punto «no factible» seria decir que
    # no cumple (decision del dueño del proyecto, 2026-11-12: «no verificado
    # con un producto real», no un «no cumple» a secas). Se relanza ese
    # `DatoFaltanteError`, con su campo. No cambia la otra mitad de la ficha
    # T4-10: el dato de catalogo que falta (la pared de un diametro, que V7
    # pide dentro de la Fase 5) en un material cuyos escalones evaluados
    # incumplen sigue saliendo «no factible» con el motivo, porque ahi nadie
    # sabe si ese escalon cumpliria.
    #
    # --- correcciones de VE-2 (A1 de la revision Fable) --- Y EL DATO DEL
    # PUNTO QUE FALTA EN LA PROPIA FASE 5, TAMBIEN. El dato que V8 pide una
    # vez declarado su TR (`Q_evento_extremo_m3s`) detiene un escalon que
    # cumple todo lo que la tabla le evaluo -- V8 solo corre sobre el
    # candidato que ya cumple lo anterior -- y no llevaba la marca de la
    # Fase 8, de modo que el punto salia «no factible» cuando otro material
    # incumplia (B-01 de la variante `caudal_calculado` del juego de T-11).
    # Es el mismo criterio que T11-03 aplica al dato invalido del punto
    # (`_exigir_datos_validos`): decide el que detuvo un escalon que cumplia
    # lo evaluado. SOLO EL DATO DEL PUNTO (N1 de la verificacion de esas
    # correcciones; decision del dueño, 2026-11-17): la fila de pared de un
    # diametro que V7 pide (`espesor_pared_conducto[...]`) es un dato de
    # CATALOGO, y volverla decisiva quitaba el «no factible por rasante» y su
    # delta a puntos que, declarada la fila, seguian sin diseño
    # (`_falta_un_dato_de_catalogo`). La otra mitad de T4-10 no cambia: el
    # dato de catalogo, el que falta sobre un escalon que YA incumplia y el
    # que falta antes de la Fase 5 no deciden.
    decisivos = [exc for exc in faltantes
                 if getattr(exc, ATRIBUTO_ESCALON_CUMPLE_LO_DEMAS, False)
                 or (_detuvo_un_escalon_que_cumplia(exc)
                     and not _falta_un_dato_de_catalogo(exc))]
    if decisivos:
        raise decisivos[0]

    if faltantes and len(faltantes) == probados:
        # A TODOS les falto un dato (PC-28): degradarlo a DisenoNoFactibleError
        # con `campo=None` hacia que el tablero perdiera la columna que falta y
        # que la GUI pintara «no factible» donde lo que hay es «incompleto».
        # Se relanza el PRIMERO, con su campo; los demas quedan citados en la
        # traza de `registrar` y en `fallos`.
        raise faltantes[0]

    delta, por_que = _resumen_por_rasante(por_rasante, probados)
    raise DisenoNoFactibleError(
        motivo=("ningun material candidato cumple la Fase 5. " + por_que
                + " | ".join(fallos)),
        delta_rasante_m=delta,
        id_punto=punto.id,
    )


def _fallas_persistentes(escalones: Sequence[PasoDiseno]) -> Tuple[str, ...]:
    """
    --- VE-3.11 (H6) --- Los codigos de `VERIFICACIONES_QUE_NO_MEJORAN_AL_CRECER`
    que no cumplen en TODOS los escalones evaluados del material (los que
    llevan verificaciones y no son el que no cabe), en su orden. Vacio si no
    hay escalon evaluado o si ninguna de esas falla en todos.
    """
    evaluados = [e for e in escalones
                 if e.sin_cabida is None and e.verificaciones]
    if not evaluados:
        return ()
    return tuple(c for c in VERIFICACIONES_QUE_NO_MEJORAN_AL_CRECER
                 if all(any(v.codigo == c and not v.cumple
                            for v in e.verificaciones) for e in evaluados))


def _el_de_menor_delta(vistos):
    """
    --- dictamen Fable (iii) --- De los pares (x, EscalonSinCabida), el de
    MENOR `delta_rasante_m` no nulo; si ninguno tiene delta, el primero.
    """
    con_delta = [v for v in vistos if v[1].delta_rasante_m is not None]
    if not con_delta:
        return vistos[0]
    return min(con_delta, key=lambda v: v[1].delta_rasante_m)


def _resumen_por_rasante(por_rasante: Sequence[Tuple[Material, PasoDiseno,
                                                     Tuple[PasoDiseno, ...]]],
                         n_candidatos: int) -> Tuple[Optional[float], str]:
    """
    --- T11-03 --- El delta de rasante del PUNTO y la frase que lo encabeza,
    cuando la progresion de algun candidato se detuvo porque su escalon
    siguiente no cabe bajo la subrasante: el par (delta, frase). Sin ninguno,
    (None, "") y el motivo queda como siempre.

    EL DELTA DEL PUNTO ES EL MENOR de los que `_delta_de_7A` dio para los
    escalones que no caben, y la frase dice de cual: es lo minimo para que
    ALGUNO de ellos tenga su recubrimiento. Hereda su rotulo --cota inferior
    para ESE escalon, no el remedio verificado del punto-- y va DELANTE de
    los motivos por material, que son largos: el revisor lee primero el
    diagnostico.

    Resuelve los dos textos que se contradecian para este caso. CLAUDE.md
    pide que `DisenoNoFactibleError` lleve «si aplica, el delta de rasante
    requerido», y la Sec. 7.B que el chequeo devuelva «no factible -> subir
    rasante X cm, nunca un resultado silencioso»; este modulo decia que el
    delta «sale vacio a proposito» porque la Sec. 7.A fija la rasante antes
    del bucle. Las dos cosas valen a la vez: la rasante NO se mueve ni se
    itera desde aqui (el acoplamiento sigue cortado en 7.A), y el numero que
    7.A da para un escalon nombrado se informa cuando es geometria pura.
    Cuando no lo es, el delta sigue vacio y el motivo dice por que.
    """
    if not por_rasante:
        return None, ""
    # --- VE-3.11 (H6) --- EL TITULAR NOMBRA LA CAUSA REAL: si en cada
    # material que llego a la subrasante una verificacion que no mejora al
    # crecer el diametro fallo en todos sus escalones, la rasante no es lo que
    # detuvo el punto.
    persistentes = [_fallas_persistentes(escalones)
                    for _, _, escalones in por_rasante]
    if all(persistentes):
        codigos = ", ".join(dict.fromkeys(c for ps in persistentes for c in ps))
        cabecera = (f"NO FACTIBLE POR {codigos}: no cumple en ningun escalon "
                    f"evaluado de los {len(por_rasante)} candidatos que llegaron "
                    "a la subrasante, y crecer el diametro no lo resuelve; la "
                    "progresion termina ademas porque el escalon siguiente "
                    f"{MARCA_ESCALON_SIN_CABIDA}. ")
    else:
        cabecera = (f"{ROTULO_NO_FACTIBLE_POR_RASANTE}: en {len(por_rasante)} "
                    f"de {n_candidatos} candidatos la progresion se detiene "
                    f"porque el escalon siguiente {MARCA_ESCALON_SIN_CABIDA}. ")
    con_delta = [(paso.sin_cabida.delta_rasante_m, material, paso)
                 for material, paso, _ in por_rasante
                 if paso.sin_cabida.delta_rasante_m is not None]
    if not con_delta:
        return None, (cabecera + "No se da delta de rasante: ningun escalon "
                      "que no cabe lo admite como geometria pura (la razon, "
                      "en el motivo de cada material). ")
    delta, material, paso = min(con_delta, key=lambda terna: terna[0])
    return delta, (
        cabecera + f"Delta de rasante de 7.A: {delta:.3f} m, el de "
        f"{material.nombre} {paso.seccion.etiqueta()}, el menor de los "
        "escalones que no caben; es COTA INFERIOR para ese escalon, no el "
        "remedio verificado del punto (su aritmetica y su alcance, en el "
        "motivo de ese material). ")


def _exigir_datos_presentes(faltantes: Sequence[DatoFaltanteError]) -> None:
    """
    Antes de ACEPTAR un candidato, ninguno de los anteriores --todos mas
    preferentes en el orden de M2-- puede haberse detenido por un dato que
    falta (H1 de la auditoria de T-4). Es la misma regla que ya valia para
    los criterios pendientes, los criterios invalidos y el metodo no
    evaluable, y faltaba aqui: un material cuyo catalogo no se pudo recorrer
    entero porque a un escalon le falta el espesor de pared NO se evaluo, y
    adoptar el siguiente seria elegirlo por descarte de uno que nadie
    termino de mirar. Medido por el auditor: un punto cuyo concreto
    incumplia V3 hasta el ultimo escalon con pared declarada salia
    DIMENSIONADO en TMC, sin bloqueo. Se relanza el primero, con su `campo`:
    es un bloqueo por dato, y dice que dato.

    NO VALE AL REVES, y es deliberado: cuando NINGUN candidato cierra, un
    material con escalones sin evaluar no convierte el punto en «incompleto»
    --los que si se evaluaron incumplen, y eso es lo que el punto es--; el
    motivo lista los escalones que no se evaluaron y por que dato
    (`_motivo_escalones_sin_evaluar`), y solo si a TODOS les falto un dato
    sale `DatoFaltanteError` (PC-28) -- o si el que falto detuvo un escalon
    que cumplia todo lo evaluado, en la Fase 8 (T-5) o, si es un dato DEL
    PUNTO, en la propia Fase 5 (correcciones de VE-2, A1 y N1:
    `_detuvo_un_escalon_que_cumplia`, `_falta_un_dato_de_catalogo`) --.
    """
    if faltantes:
        raise faltantes[0]


def _motivo_escalones_sin_evaluar(material: Material,
                                  escalones: Sequence[PasoDiseno],
                                  exc: DatoFaltanteError) -> str:
    """
    El motivo de un material que se detuvo a MITAD de su catalogo por un
    dato que falta: cuantos escalones se evaluaron --e incumplieron--, desde
    cual no se evaluo, hasta que tope, y por que dato. Sin esto el texto
    decia «material no evaluable» de un material con tres escalones
    evaluados, y callaba que los dos ultimos no se miraron.
    """
    # El escalon que se detuvo PUEDE traer verificaciones --las que se
    # evaluaron antes de que faltara el dato--: lo que lo distingue es la
    # marca de su motivo, no que venga vacio. Y un escalon sin
    # verificaciones puede estar evaluado: el conducto que no transporta el
    # caudal en flujo libre no llega a la Fase 5.
    sin_evaluar = [e for e in escalones
                   if MARCA_ESCALON_SIN_EVALUAR in e.motivo]
    evaluados = [e for e in escalones if e not in sin_evaluar]
    desde = (sin_evaluar[0].seccion.etiqueta() if sin_evaluar
             else "el primer escalon")
    partes = []
    if evaluados:
        partes.append(
            f"{len(evaluados)} escalon(es) evaluado(s), de "
            f"{evaluados[0].seccion.etiqueta()} a "
            f"{evaluados[-1].seccion.etiqueta()}, y ninguno cumple")
    partes.append(
        f"NO SE EVALUO desde {desde} hasta el tope del material "
        f"({material.D_max:.2f} m) por falta del dato '{exc.campo}'")
    return "; ".join(partes) + f". {type(exc).__name__}: {exc}"


def _exigir_metodo_evaluable(
        no_evaluables: List[MetodoNoEvaluableError]) -> None:
    """
    Si algun candidato se detuvo porque el metodo no lo puede evaluar, sale
    ESA excepcion y no DisenoNoFactibleError ni el resultado de otro material
    (EXT-3). Va despues de `_exigir_criterios_declarados` a proposito: un
    criterio vacio lo resuelve el proyectista declarando; un metodo que falta
    lo resuelve otra sesion, y el orden dice que hacer primero. Desde E-A el
    metodo que faltaba --el perfil de la lamina de agua-- existe y M4 lo
    emite siempre, de modo que en produccion no llega ninguna
    `MetodoNoEvaluableError` hasta aqui; la guardia se conserva para el
    resultado sin perfil.
    """
    if no_evaluables:
        raise no_evaluables[0]


def _lo_levanto_la_fase_5(exc: ErrorProyecto) -> bool:
    """
    True si a la excepcion le ADJUNTARON lo que la Fase 5 evaluo antes de
    detenerse --aunque sea la tupla vacia, que es lo que lleva la que levanta
    la primera fila--. Se mira la INSTANCIA y no `getattr`: la clase
    `ErrorProyecto` trae el atributo vacio por defecto, de modo que
    `getattr` no distingue la excepcion de la Fase 5 de la que M3 o M4
    levantan antes de llegar a ella.
    """
    return ATRIBUTO_COMPLETADAS in vars(exc)


def _detuvo_un_escalon_que_cumplia(exc: ErrorProyecto) -> bool:
    """
    True si la excepcion la levanto la Fase 5 (`_lo_levanto_la_fase_5`) y
    todo lo que la tabla alcanzo a evaluar en ese escalon CUMPLE: a ese
    material solo lo separa de un diseño lo que la excepcion dice. Es la
    condicion «decisivo» de T11-03 para el dato invalido y, desde las
    correcciones de VE-2 (A1), tambien para el dato que falta.
    """
    return (_lo_levanto_la_fase_5(exc)
            and all(v.cumple for v in getattr(exc, ATRIBUTO_COMPLETADAS)))


def _falta_un_dato_de_catalogo(exc: DatoFaltanteError) -> bool:
    """
    True si el dato que falta nombra un CRITERIO de `criterios_adoptados`
    --el catalogo o el producto, no el punto--: la fila de pared de un
    diametro que V7 pide llega como «espesor_pared_conducto[hdpe][1350]», y
    su raiz, antes del primer corchete, es la clave del criterio. Es la misma
    frontera que `disenar_punto` traza para el dato invalido (`exc.campo in
    ca.CRITERIOS`, auditor de C05). Correcciones de VE-2, N1 de su
    verificacion: un dato del punto que falta en la Fase 5 sobre un escalon
    que cumple lo evaluado decide; uno de catalogo, no (ficha T4-10).
    """
    return str(exc.campo).split("[", 1)[0] in ca.CRITERIOS


def _exigir_datos_validos(invalidos: Sequence[DatoInvalidoError],
                          n_candidatos: int) -> None:
    """
    --- T11-03 (el «hermano») --- Cuando NINGUN candidato cierra, un
    `DatoInvalidoError` de un DATO DEL PUNTO no se degrada a «no factible»
    (el caudal del evento extremo menor que el de diseño, que V8 rechaza):
    el revisor tiene que CORREGIR un dato y el informe le decia que no
    existe diseño, con `campo: None`. Sale el primero, con su campo -- el
    bloqueo DATO_INVALIDO --, por el MISMO patron que el dato que falta
    (PC-28 y T-5), con sus dos mitades:

      * DECISIVO: el dato invalido lo levanto la Fase 5 y detuvo un escalon
        que cumplia todo lo que la tabla le habia evaluado. Ese escalon no
        fallo: a ese material solo lo separa de un diseño un dato mal
        escrito;
      * COMUN A TODOS: a todos los candidatos los detuvo un dato invalido
        del punto, cumplieran o no lo anterior. DESDE EL ABIERTO 4 DE LA
        FICHA T11-03 cuenta tambien el que M3 o M4 levantan ANTES de la
        Fase 5 sobre un dato del punto, y ningun material se evaluo. (El
        diametro de arranque negativo de la rama de error de la linea base,
        que fue el caso que lo motivo, desde VE-7 (B12) lo rechaza M2 sobre
        el criterio 'diametros_normalizados' y va por
        `_exigir_criterios_validos`.) MD no reinterpreta la excepcion: sale
        con el `campo` que le pusieron.

    Fuera de esas dos, vale lo de la ficha T4-10 para el dato que falta: el
    material que se detuvo sobre un escalon que YA incumplia, o antes de la
    Fase 5, queda citado como «no evaluable» y el punto es lo que son los
    que si se evaluaron. El caso en que un candidato posterior cierra es de
    `_exigir_datos_validos_al_aceptar`; el valor invalido de un CRITERIO va
    por `_exigir_criterios_validos`. El escalon que no cabe bajo la
    subrasante ya no es un dato invalido.
    """
    decisivos = [exc for exc in invalidos
                 if _detuvo_un_escalon_que_cumplia(exc)]
    if decisivos:
        raise decisivos[0]
    if invalidos and len(invalidos) == n_candidatos:
        raise invalidos[0]


def _exigir_datos_validos_al_aceptar(
        invalidos: Sequence[DatoInvalidoError]) -> None:
    """
    --- T11-03, abierto 3 --- Antes de ACEPTAR un candidato, ninguno de los
    anteriores --todos mas preferentes en el orden de M2-- puede haberse
    detenido en la Fase 5 por un dato invalido DEL PUNTO. Es la regla de
    `_exigir_datos_presentes` (ficha T4-10) para el dato que falta y la de
    `_exigir_criterios_validos` para el criterio invalido: un material que no
    termino de recorrer su catalogo no se evaluo, y adoptar el siguiente seria
    elegirlo por descarte. Hasta esta correccion ese material se descartaba
    en silencio y el punto salia dimensionado con el siguiente. Se relanza el
    primero, con su `campo`, cumpliera o no el escalon en que se detuvo.

    EL ALCANCE ES EL DE T11-03 (C) Y EL DE VE-2 A1/N1: el que levanto la
    Fase 5 (`_lo_levanto_la_fase_5`) y nombra un dato del punto (el de un
    criterio no llega a `invalidos`). El que M3 o M4 levantan antes de la
    Fase 5 en UN material no bloquea al que cierra (`tests/test_MD.py::
    test_un_material_que_revienta_no_impide_que_otro_cierre`): decide solo
    cuando detiene a todos (`_exigir_datos_validos`).
    """
    de_la_fase_5 = [exc for exc in invalidos if _lo_levanto_la_fase_5(exc)]
    if de_la_fase_5:
        raise de_la_fase_5[0]


def _exigir_criterios_validos(
        invalidos: Sequence[DatoInvalidoError]) -> None:
    """
    El valor de un criterio que un consumidor rechazo (auditor de C05) sale
    del punto como DatoInvalidoError con la clave del criterio en `campo`,
    nunca como «no factible»: no se evaluo ningun material, se rechazo la
    adopcion. Se relanza el primero, como con los pendientes.
    """
    if invalidos:
        raise invalidos[0]


def _exigir_criterios_declarados(
        pendientes: Sequence[CriterioPendienteError]) -> None:
    """
    Si algun material quedo BLOQUEADO por un criterio vacio, el punto esta
    bloqueado y sale ese `CriterioPendienteError`, no `DisenoNoFactibleError`.

    Los dos son estados distintos del expediente y se corrigen de forma
    distinta: "no factible" pide mover la rasante o cambiar de estructura;
    "falta declarar <clave>" pide una decision de proyectista. Y son
    incompatibles: `DisenoNoFactibleError` afirma que NINGUNA combinacion
    material/diametro cumple, y esa afirmacion no se puede sostener sobre un
    material que nunca se llego a evaluar. Decirlo igual seria rellenar un
    vacio en silencio con la forma de un diagnostico.

    Vale tambien para el caso MIXTO -- un material evaluado y rechazado, otro
    bloqueado -- y para el caso en que un material posterior SI cerro: ese
    cierre elige por descarte de un candidato mas preferente que nadie
    verifico.

    Solo viaja la primera clave. `CriterioPendienteError` lleva UNA `clave`, de
    modo que cuando cada material se detiene en un vacio distinto las demas no
    llegan a la GUI ni al bloque de
    pendientes de M11 como filas propias. (El ejemplo que traia este parrafo
    -- "'v_max_tmc' el TMC y 'v_max_hdpe' el HDPE" -- describia un estado ya
    superado: esos dos criterios tienen valor desde hace tiempo y en el CSV de
    ejemplo los tres materiales se detienen hoy en el mismo sitio. Se retira
    el ejemplo en vez de actualizarlo: cual es el primer vacio de cada
    material depende del expediente, y un ejemplo concreto vuelve a envejecer
    en silencio.) NO se pierden: quedan en la traza de
    `PasoDiseno` que recibe `registrar`, y de ahi en las 'iteraciones' del
    informe. Publicarlas las tres como filas estructuradas exige un campo nuevo
    en modelos.py -- una excepcion que lleve varias claves -- y queda pendiente
    a proposito, fuera del alcance de esta tarea.
    """
    if pendientes:
        raise pendientes[0]


def _motivo_sin_candidatos(
        punto: PuntoCritico,
        durabilidad: Optional[DictamenDurabilidad] = None) -> str:
    """
    M2 devolvio la tupla vacia.

    DESDE T-4 HAY UNA VIA REAL: la matriz de durabilidad (Sec. 3.3) puede
    excluir a todos los candidatos de la familia --TMC por pH o resistividad
    y HDPE por abrasion severa no vacian la tupla, porque el concreto no se
    excluye por ningun ensayo; el caso queda cubierto para una familia o una
    regla futura--. El motivo cita entonces cada exclusion, que es lo que el
    proyectista necesita leer; sin dictamen o sin exclusiones, el mensaje
    generico de siempre.

    NO SE BORRA, SE ESTRECHA (regla vinculante #10 de la Familia C). Su rama
    de Familia C SALIO en C5 -- desde que M2 ofrece el marco, esa familia ya
    no llega aqui --, y la funcion se queda porque sigue siendo el camino
    correcto para una familia futura sin candidatos: el dia que la Sec. 2.3
    gane una Familia D, este es el mensaje que la va a recibir.

    Y NO ES CODIGO MUERTO ENTRE TANTO. `materiales_candidatos` puede devolver
    la tupla vacia por una via que no es la familia: `TipoMaterial` es
    iterable y una version futura que filtre por criterio -- por tope de
    diametro, por disponibilidad -- puede vaciarla. El mensaje generico lo
    cubre.
    """
    if durabilidad is not None and durabilidad.excluidos:
        exclusiones = "; ".join(
            f"{tipo.value}: {durabilidad.motivo_de_exclusion(tipo)}"
            for tipo in durabilidad.excluidos)
        return (f"la matriz de durabilidad (Sec. 3.3) excluye a todos los "
                f"materiales candidatos de la Familia {punto.familia.value}: "
                f"{exclusiones}")
    return (f"M2 (Sec. 3.4) no ofrece material candidato para la Familia "
            f"{punto.familia.value}")


# ---------------------------------------------------------------------------
# Lote de puntos: el bucle exterior del expediente
# ---------------------------------------------------------------------------

def _resultado_fallido(punto: PuntoCritico, exc: ErrorProyecto) -> ResultadoPunto:
    """
    Convierte una excepcion de proyecto en un ResultadoPunto no aceptado.

    El motivo lleva el tipo de excepcion y su mensaje: `DisenoNoFactibleError`
    y `DatoFaltanteError` son causas distintas del fallo y M11 debe poder
    distinguirlas en el reporte, sin tener que releer la excepcion original.
    """
    return ResultadoPunto(
        punto=punto,
        aceptado=False,
        motivo_rechazo=f"{type(exc).__name__}: {exc}",
    )


def disenar_lote(puntos: Iterable[PuntoCritico], *, L: float, TW: float,
                 Q: Optional[float] = None, S: Optional[float] = None,
                 verificar: Optional[Verificador] = None,
                 registrar: Optional[Registrador] = None,
                 ) -> List[ResultadoPunto]:
    """
    Diseño hidraulico del lote completo de un expediente: llama a
    `disenar_punto` por cada `PuntoCritico` y devuelve la lista de resultados
    en el MISMO ORDEN que la entrada, mezclando aceptados y fallidos.

    Los puntos que lanzan `ErrorProyecto` (no factible, dato faltante, dato
    invalido, criterio pendiente) se capturan y se convierten en un
    `ResultadoPunto(aceptado=False)` con el motivo explicito: el lote continua
    con el siguiente punto sin abortar. Un fallo de programa (ImportError,
    ValueError) SI se propaga, porque indica que el modulo esta incompleto.

    Cuando un criterio pendiente bloquea TODOS los puntos (p.ej. 'ke_entrada'
    retirado, que M4 consulta en cada punto), la lista resultante tendra todos
    los puntos fallidos con CriterioPendienteError. Eso es informacion
    correcta: el bloqueo lo declara el criterio, no el lote. Y cuando lo que
    falta es un DATO (p.ej. `Q_m3s` vacio en un punto de Familia A), ese punto
    sale fallido con DatoFaltanteError y los demas siguen.

    El ejemplo de este parrafo era, hasta T-0, «Q_m3s = None en toda la
    Familia A porque 'homogeneidad_serie_fen' esta vacio», y mezclaba las dos
    cosas (INF-5.1.1): un caudal vacio es un dato faltante, no un criterio
    pendiente. Ese criterio no lo lee este modulo: desde T-1 lo lee
    `MH_hidrologia`, ANTES de que el punto llegue aqui, y solo cuando el
    caudal lo calcula el programa (--cuencas y --estacion); con el caudal
    declarado en `Q_m3s` no bloquea nada.

    L, TW, Q, S y verificar se aplican a todos los puntos. Para puntos con
    geometria o caudal individualmente distintos -- lo habitual en la Fase 7 --
    llama a `disenar_punto` directamente, uno a uno, y ensambla la lista tu.

    `registrar` es el mismo observador de `disenar_punto` y aqui recibe los
    escalones de TODOS los puntos seguidos. Si necesitas la traza separada por
    punto -- que es lo que publica M11 -- recorre los puntos tu y dale a cada
    llamada su propio observador.

    Devuelve siempre una lista, vacia solo si `puntos` estaba vacio.
    """
    if verificar is None:
        verificar = _verificador_de_M5()

    resultados: List[ResultadoPunto] = []
    for punto in puntos:
        try:
            resultados.append(disenar_punto(punto, L=L, TW=TW, Q=Q, S=S,
                                            verificar=verificar,
                                            registrar=registrar))
        except ErrorProyecto as exc:
            resultados.append(_resultado_fallido(punto, exc))
    return resultados


# ===========================================================================
# VE-3.13 (decision 8 del dueño) -- el diametro gobernado por el receptor
# ===========================================================================

def _descartado_solo_por_el_receptor(escalon: PasoDiseno) -> bool:
    """
    True si el escalon se descarto UNICAMENTE por V1 y V1 dice que fue el
    nivel del receptor (`Verificacion.descarta_solo_el_receptor`: con su
    tirante propio el barril conserva el borde libre, y la lectura de
    'borde_libre_bajo_tw_ahogante' es «no_cumple»). Un escalon que ademas
    incumple otra verificacion no cuenta: no lo gobierna solo el receptor.
    """
    incumplidas = escalon.incumplidas
    return (len(incumplidas) == 1 and incumplidas[0].codigo == "V1"
            and incumplidas[0].descarta_solo_el_receptor)


def _gobierno_por_receptor(punto: PuntoCritico, adoptado: ResultadoPunto,
                           recorridos: Sequence[Tuple[Material, PasoDiseno]],
                           verificar: Verificador
                           ) -> Optional[GobiernoPorReceptor]:
    """
    --- VE-3.13 --- Si V1 descarto escalones SOLO por el nivel del receptor,
    el diametro adoptado lo goberno el receptor y no el caudal. Para decir
    que diametro bastaria por la hidraulica sola se vuelve a pasar la Fase 5
    --con el MISMO `verificar` de la corrida-- por esos escalones, en el
    orden en que se recorrieron y con la lectura «aviso» FORZADA
    (`M5.lectura_bajo_tw_forzada`, que no declara nada): el primero que
    cierra es el que «aviso» adoptaria. Nada de esa pasada se publica salvo
    cual cerro.

    None --nada que decir-- si ningun escalon se descarto solo por el
    receptor, si ninguno de ellos cerraria con «aviso» antes del adoptado
    (entonces el receptor no cambio el diametro), o si la pasada hipotetica
    se detiene en una excepcion (no se afirma lo que no se pudo evaluar).
    """
    if not any(_descartado_solo_por_el_receptor(e) for _, e in recorridos):
        return None
    m5 = import_module(MODULO_VERIFICACIONES)
    forzar = getattr(m5, "lectura_bajo_tw_forzada", None)
    if forzar is None:
        return None
    hidraulico: Optional[Tuple[Material, PasoDiseno]] = None
    for material, escalon in recorridos:
        if escalon.aceptado:
            break
        if not _descartado_solo_por_el_receptor(escalon) or \
                escalon.resultado_hidraulico is None:
            continue
        try:
            with forzar(m5.LECTURA_TW_AVISO):
                hipoteticas = tuple(verificar(
                    punto=punto, material=material, seccion=escalon.seccion,
                    resultado=escalon.resultado_hidraulico))
        except ErrorProyecto:
            return None
        if hipoteticas and all(v.cumple for v in hipoteticas):
            hidraulico = (material, escalon)
            break
    if hidraulico is None:
        return None

    material_h, escalon_h = hidraulico
    v1 = next(v for v in escalon_h.verificaciones if v.codigo == "V1")
    y_sobre_D_max = v1.valor_admisible
    tw = escalon_h.resultado_hidraulico.TW_m
    D_h = escalon_h.seccion.altura
    tw_admisible = y_sobre_D_max * D_h
    descenso = tw - tw_admisible

    adoptado_nombre = adoptado.material.nombre
    descartados = tuple(
        (e.seccion.etiqueta() if m.nombre == adoptado_nombre
         else f"{m.nombre} {e.seccion.etiqueta()}")
        for m, e in recorridos if _descartado_solo_por_el_receptor(e))
    etiqueta_h = (escalon_h.seccion.etiqueta() if material_h.nombre ==
                  adoptado_nombre else
                  f"{material_h.nombre} {escalon_h.seccion.etiqueta()}")
    etiqueta_adoptada = adoptado.seccion.etiqueta()
    criterio_tw = m5.CRITERIO_BORDE_LIBRE_BAJO_TW
    ficha = ca.criterio(criterio_tw)
    alternativa = (
        f"ALTERNATIVA que el proyectista evalua, no es un remedio verificado: "
        f"con el tirante del receptor {descenso:.3f} m mas bajo --o la "
        f"solera de salida {descenso:.3f} m mas alta-- el {etiqueta_h} "
        f"cumpliria V1 (TW <= {y_sobre_D_max:g} x {D_h:.2f} = "
        f"{tw_admisible:.3f} m sobre la solera). Las demas fases NO se "
        "recorrieron con esa cota: la pendiente, la longitud, V4 y el "
        "cabezal cambian con ella y hay que volver a correr el punto.")
    paso_gobierno = paso(
        "F5.V1.RECEPTOR",
        codigo="V1",
        que=("El diametro lo goberno el nivel del receptor, no el caudal de "
             "diseño"),
        formula="descenso = TW - (y/D)max x D_h",
        sustitucion=(
            Magnitud("TW", tw, "m",
                     "tirante del receptor sobre la solera de salida, el "
                     "que V1 juzgo (paso 1.3)"),
            Magnitud("(y/D)max", y_sobre_D_max, "",
                     "el umbral adoptado de V1"),
            Magnitud("D_h", D_h, "m",
                     f"altura del {material_h.nombre} {escalon_h.seccion.etiqueta()}, "
                     "el que la lectura «aviso» adopta: cumple toda la Fase "
                     "5 con el borde libre de su tirante propio (pasada "
                     "hipotetica con esa lectura, en el mismo orden de la "
                     "progresion)"),
        ),
        resultado=Magnitud(
            "descenso", descenso, "m",
            "lo que el tirante del receptor tendria que bajar -- o la "
            "solera de salida subir -- para que el diametro hidraulico "
            "cumpla V1"),
        elecciones=(EleccionDeProyecto(
            que_se_adopto="lectura del borde libre cuando lo toma el nivel "
                          "del receptor",
            valor=str(ca.valor(criterio_tw)),
            entre=tuple(str(v) for v in (ficha.sensibilidad or ())),
            de_donde=f"el criterio '{criterio_tw}' [A]",
            por_que=ficha.justificacion,
            cita_id="MC_HHD.4.1.1.3.7b#LLENA",
            clave_criterio=criterio_tw),),
        nota_del_proyecto=(
            f"Con «{ca.valor(criterio_tw)}», V1 descarto "
            f"{', '.join(descartados)} solo porque el TW les quita el borde "
            f"libre; el diametro adoptado ({adoptado_nombre} "
            f"{etiqueta_adoptada}) no cambia. " + alternativa),
    )
    aviso = (
        f"V1: el diametro {adoptado_nombre} {etiqueta_adoptada} lo goberno el "
        f"nivel del receptor, no el caudal de diseño: V1 descarto "
        f"{', '.join(descartados)} solo porque el TW ({tw:.3f} m sobre la "
        f"solera de salida) les quita el borde libre ('{criterio_tw}' = "
        f"«{ca.valor(criterio_tw)}»). Por la hidraulica sola bastaria "
        f"{material_h.nombre} {escalon_h.seccion.etiqueta()}, el que la "
        "lectura «aviso» adopta. " + alternativa)
    return GobiernoPorReceptor(
        material_adoptado=adoptado_nombre,
        seccion_adoptada=adoptado.seccion,
        material_hidraulico=material_h.nombre,
        seccion_hidraulica=escalon_h.seccion,
        escalones_descartados=descartados,
        tw_m=tw, y_sobre_D_max=y_sobre_D_max, tw_admisible_m=tw_admisible,
        descenso_tw_m=descenso, paso=paso_gobierno, aviso=aviso)
