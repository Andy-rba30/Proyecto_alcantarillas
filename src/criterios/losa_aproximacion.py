"""
Fichas de criterios adoptados del dominio: losas de aproximacion de la losa
portante (M8b).

Lo que AASHTO LRFD y el Manual de Puentes NO fijan de la losa de
aproximacion, buscado en los PDF de `NORMAS_DIR` el 2026-12-06: AASHTO trata
la losa de aproximacion solo de paso (C3.11.6.5, la reduccion de la
sobrecarga; C10.5.2.2.1, el quiebre angular de 0.004 rad; C11.6.1.3, su
union al estribo integral) y el Manual de Puentes solo dice que la cortina
del estribo la soporta con su diente superior (2.1.4.3.5.3). Ninguno da su
longitud, su espesor ni como se apoya en el terraplen: los cuatro valores de
abajo son adopciones del proyectista [A], con su sensibilidad.
"""

from typing import Dict

from src.criterios._base import (
    Criterio,
    FORMA_CATEGORIA,
    FORMA_DICT_CON_CAMPOS,
    FORMA_FLOAT,
    NIVEL_EXPEDIENTE,
)
from src.modelos import Libre

_BUSQUEDA = ("AASHTO LRFD 9a ed. (C3.11.6.5, pag. 3-152; C10.5.2.2.1, pag. "
             "10-30; C11.6.1.3, pag. 11-13) y Manual de Puentes 2016 y 2018 "
             "(2.1.4.3.5.3, cortinas) nombran la losa de aproximacion y no "
             "fijan su longitud, su espesor ni su apoyo en el terraplen "
             "(busqueda de la sesion del 2026-12-06)")


CRITERIOS: Dict[str, Criterio] = {

    # Lo consume `M8b.disenar_losa_aproximacion`, de expediente (Fase 8).
    "longitud_losa_aproximacion_m": Criterio(
        valor=3.0,
        nivel=NIVEL_EXPEDIENTE,
        etiqueta="A",
        forma=FORMA_FLOAT,
        positivo=True,
        sensibilidad=(3.0, 6.0),
        concepto="Longitud de la losa de aproximacion en la direccion del "
                 "trafico, desde la cara exterior de la pared del marco hasta "
                 "su extremo sobre el relleno (m), a cada lado de la obra",
        justificacion="La losa de aproximacion tiene que salvar la cuña de "
                      "relleno junto a la obra, que se compacta peor y se "
                      "asienta mas, y su longitud controla el quiebre "
                      "angular del pavimento en la junta (C10.5.2.2.1: 0.004 "
                      "rad, que el programa verifica con "
                      "'asentamiento_relleno_losa_aproximacion_m'). 3.0 m es "
                      "la longitud corta de la practica: cubre la cuña activa "
                      "del relleno de un marco de menos de 1.5 m de alto "
                      "(H tan(45 - phi/2) < 1 m) y, con un asentamiento de "
                      "1 cm, deja el quiebre bajo 0.004 rad. El extremo de "
                      "6.0 m es el de las losas de los estribos de puente",
        fuente="Adopcion del proyectista. " + _BUSQUEDA,
        reemplazado_por="La longitud del plano del expediente, con el "
                        "asentamiento del relleno que de el estudio de "
                        "suelos",
        resolucion=Libre(
            que_lo_fija="el proyectista, con el asentamiento esperado del "
                        "relleno y el quiebre angular admitido",
            dominio="m, mayor que el ancho de apoyo",
        ),
    ),

    "espesor_losa_aproximacion": Criterio(
        valor={"minimo_m": 0.20, "maximo_m": 0.40, "paso_m": 0.05},
        nivel=NIVEL_EXPEDIENTE,
        etiqueta="A",
        # Los tres campos son NUMEROS: `campos_obligatorios` es para campos
        # de texto (EXT-6); los valida el consumidor en segunda linea
        # (`M8b.espesores_a_probar`), como 'dimensionamiento_zapata_cabezal'.
        forma=FORMA_DICT_CON_CAMPOS,
        sensibilidad={"minimo_m": (0.20, 0.25), "maximo_m": (0.30, 0.50),
                      "paso_m": (0.025, 0.05)},
        concepto="Espesores que se prueban para la losa de aproximacion: el "
                 "minimo, el maximo y el paso (m). Se adopta el primero con "
                 "el que la losa cumple su armado (A1 a A6)",
        justificacion="La norma no fija espesor para la losa de "
                      "aproximacion. 0.20 m es el minimo de la practica para "
                      "una losa armada en dos capas bajo trafico y queda por "
                      "encima de las 7.0 in (0.178 m) que AASHTO 9.7.1.1 pide "
                      "a un tablero; 0.40 m es el tope en el que una losa de "
                      "aproximacion de hasta 6 m deja de ser la solucion "
                      "racional; el paso es el modulo constructivo de 0.05 m "
                      "y no el fino de 0.025 m: el EG-2013 admite en el "
                      "espesor de una placa de -10 a +20 mm, una banda de 30 "
                      "mm, y dos espesores separados 25 mm no se distinguen "
                      "en obra; ademas el modulo fino se queda en el primer "
                      "espesor que apenas cumple. Con el paquete del pavimento sobre la losa "
                      "superior del marco, el espesor ademas no puede pasar "
                      "el relleno hasta la rasante (lo comprueba el programa)",
        fuente="Adopcion del proyectista. " + _BUSQUEDA
               + ". La banda de ejecucion del paso: EG-2013 503.11 g), "
               "«Calidad del trabajo terminado», 2, «Espesores de placas: "
               "-10 mm a +20 mm» (pag. impresa 934, PDF 942)",
        reemplazado_por="El espesor del plano del expediente",
        resolucion=Libre(
            que_lo_fija="el proyectista: minimo, maximo y paso de los "
                        "espesores que se prueban",
            dominio="m, 0 < minimo <= maximo, paso > 0",
        ),
    ),

    "apoyo_losa_aproximacion_m": Criterio(
        valor=0.30,
        nivel=NIVEL_EXPEDIENTE,
        etiqueta="A",
        forma=FORMA_FLOAT,
        positivo=True,
        sensibilidad=(0.25, 0.40),
        concepto="Ancho de apoyo de la losa de aproximacion en cada extremo "
                 "(m): sobre la pared exterior del marco y sobre el relleno. "
                 "La luz de calculo es la longitud menos un ancho de apoyo "
                 "(de centro a centro de los apoyos, 4.6.2.1.6)",
        justificacion="C3.11.6.5 describe la losa de aproximacion apoyada en "
                      "un borde sobre la estructura, que recibe la carga; el "
                      "Manual de Puentes pone ese apoyo en el diente de la "
                      "cortina del estribo (2.1.4.3.5.3) y no le da medida. "
                      "En el marco, el apoyo es la cabeza de la pared "
                      "exterior: 0.30 m es el espesor de pared del catalogo "
                      "del proyecto, con el que la reaccion baja por la pared "
                      "sin flexar la losa superior. En el relleno el mismo "
                      "ancho es la franja del extremo que descansa sobre la "
                      "base compactada",
        fuente="Adopcion del proyectista. " + _BUSQUEDA,
        reemplazado_por="El detalle del apoyo del plano del expediente",
        resolucion=Libre(
            que_lo_fija="el proyectista, con el espesor de la pared del "
                        "marco y el detalle del apoyo",
            dominio="m, menor que la longitud de la losa",
        ),
    ),

    "asentamiento_relleno_losa_aproximacion_m": Criterio(
        valor=0.010,
        nivel=NIVEL_EXPEDIENTE,
        etiqueta="A",
        forma=FORMA_FLOAT,
        no_negativo=True,
        sensibilidad=(0.005, 0.020),
        concepto="Asentamiento diferencial del relleno bajo el extremo libre "
                 "de la losa de aproximacion respecto de la obra (m), con el "
                 "que se verifica el quiebre angular de C10.5.2.2.1",
        justificacion="El quiebre angular que C10.5.2.2.1 limita a 0.004 rad "
                      "depende del asentamiento del relleno, que el estudio "
                      "de suelos no da: la cimentacion de la obra y el "
                      "relleno de la plataforma son de material granular "
                      "compactado por capas (EG-2013, 205 y 210), cuyo "
                      "asentamiento diferido es pequeño. 1 cm es el valor de "
                      "practica para un relleno granular bien compactado de "
                      "poca altura; el extremo de 2 cm cubre un relleno "
                      "mal compactado junto a la pared",
        fuente="Adopcion del proyectista. " + _BUSQUEDA,
        reemplazado_por="El asentamiento calculado del relleno con el "
                        "estudio de suelos (consolidacion del terreno de "
                        "fundacion y compresion del relleno)",
        resolucion=Libre(
            que_lo_fija="el proyectista, con el asentamiento esperado del "
                        "relleno junto a la obra",
            dominio="m, no negativo",
        ),
    ),

    # Lo consume `M8b.disenar_losa_aproximacion`: decide si el cortante de
    # 5.7 (A2 del armado) decide el espesor o solo informa.
    "cortante_losa_aproximacion": Criterio(
        valor="verificar_5_7",
        nivel=NIVEL_EXPEDIENTE,
        etiqueta="A",
        forma=FORMA_CATEGORIA,
        # EL CONJUNTO CERRADO.
        #   verificar_5_7   el cortante de 5.7 decide: la franja interior,
        #       sin refuerzo transversal (A2), da el espesor; los dos bordes
        #       llevan su viga de 9.7.1.4 con estribos.
        #   satisfactorio_por_momento   se toma el permiso de 5.12.2.1: la
        #       losa calculada por momento con las franjas de 4.6.2.3 se da
        #       por satisfactoria a cortante; A2 se calcula e INFORMA.
        sensibilidad=("satisfactorio_por_momento", "verificar_5_7"),
        concepto="Si el cortante de 5.7 decide la losa de aproximacion (el "
                 "espesor y la viga de borde con estribos) o, con el permiso "
                 "de 5.12.2.1, solo informa",
        justificacion="El permiso de 5.12.2.1 es de las superestructuras de "
                      "losa y de los puentes losa; la losa de aproximacion "
                      "se calcula con sus franjas (4.6.2.3), pero no es uno, "
                      "y el mismo parrafo que da el permiso pide las vigas "
                      "de borde de 9.7.1.4. Tomarlo dejaba un cortante de "
                      "hasta 1.7 veces la resistencia sin nada que lo "
                      "resista en el borde libre (tercera auditoria "
                      "Fable, M-10). Con 5.7, en la cara del apoyo (5.7.3.2), la "
                      "franja interior cierra sin estribos con unos 0.05 m "
                      "mas de espesor y el borde con los estribos de una "
                      "viga de su mismo canto: una losa defendible sin "
                      "permiso ninguno. La otra lectura queda para el "
                      "proyecto que la quiera sostener",
        fuente="Adopcion del proyectista: AASHTO LRFD 9a ed. 5.7 y 9.7.1.4 "
               "en lugar del permiso de 5.12.2.1 (cuerpo del articulo, pag. "
               "5-205)",
        reemplazado_por="La decision del revisor estructural del expediente",
        resolucion=Libre(
            que_lo_fija="el proyectista o el revisor estructural",
            dominio="'satisfactorio_por_momento' o 'verificar_5_7'",
        ),
    ),
}
