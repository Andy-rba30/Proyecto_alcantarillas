"""
Fichas de criterios adoptados del dominio: metrados.
"""

from typing import Dict
from src.constantes_normativas import (
    ANCHO_ZANJA_EG2013, ESPESOR_MIN_CAMA_EG2013_M,
    SEPARACION_SECCIONES_QUIEBRES_EG2013_M,
    SEPARACION_SECCIONES_TANGENTE_EG2013_M,
    SOBREANCHO_MAX_ENCOFRADO_EG2013_M)
from src.modelos import Libre
from src.criterios._base import (
    Criterio,
    FORMA_CATEGORIA,
    FORMA_DICT_CON_CAMPOS,
    FORMA_FLOAT,
    NIVEL_EXPEDIENTE,
)

# El marco es de concreto reforzado: su cama, por analogia, la del tubo de
# concreto reforzado (506.07; la Fase 8 imprime esa fila para el marco).
_CAMA_506 = ESPESOR_MIN_CAMA_EG2013_M["concreto_reforzado"][0]
_SOBREANCHO_506 = ANCHO_ZANJA_EG2013["concreto_reforzado"][1]


CRITERIOS: Dict[str, Criterio] = {

    # =======================================================================
    # --- VE-5 (lote «met», item 8 del censo) --- Fase 11, entregable 8: los
    # metrados referidos al EG-2013. Los consume `M12_metrados` a nivel de
    # EXPEDIENTE (el metrado lee el cabezal, que la corrida de perfil
    # difiere). Ningun factor de desperdicio ni de esponjamiento: el EG-2013
    # los pone en el precio, no en la cantidad (503.12, 503.13, 501.09).
    # =======================================================================
    "sobreancho_excavacion_estructuras_m": Criterio(
        # OPCIONAL: la norma fija el defecto (cero) y el permiso (hasta
        # 45 cm), y el proyecto solo decide si hace falta encofrar.
        valor=None,
        opcional=True,
        nivel=NIVEL_EXPEDIENTE,
        etiqueta="A",
        forma=FORMA_FLOAT,
        no_negativo=True,
        concepto="Sobreancho de la excavacion de las zapatas de los "
                 "cabezales y aleros (y de la zanja de un marco) fuera de "
                 "sus caras, en m, cuando el cimiento se vacia con encofrado",
        justificacion="Decide, solo si se declara, el volumen de excavacion "
                      "de los cimientos: cada zapata se excava con el "
                      "sobreancho a cada lado. Sin declararlo rige la regla "
                      "general del EG-2013 501.04, caras verticales conforme "
                      "a las dimensiones de la estructura (cita "
                      "EG2013.501.04#CARAS): sobreancho cero. Si el cimiento "
                      "necesita encofrado, la misma subseccion permite "
                      "extender la excavacion hasta 45 cm fuera de las caras "
                      "verticales del pie de la zapata (cita "
                      "EG2013.501.04#ENCOFRADO), que es el techo de la "
                      "ventana. No se aplica a la zanja de un tubo, cuyo "
                      "ancho total fija su Seccion (506.06, 507.05, 508.04)",
        fuente="EG-2013 501.04, pag. impresa 886 (PDF 894): «caras "
               "verticales conforme a las dimensiones de la estructura» "
               "(defecto, cero) y «se podrá extender hasta 45 cm» con "
               "encofrado (citas EG2013.501.04#CARAS y "
               "EG2013.501.04#ENCOFRADO)",
        sensibilidad=(0.0, SOBREANCHO_MAX_ENCOFRADO_EG2013_M),
        reemplazado_por="Las lineas de excavacion de los planos del "
                        "expediente",
        resolucion=Libre(
            que_lo_fija="el proyectista, si el cimiento se vacia con "
                        "encofrado; sin declararlo, cero",
            dominio="m, 0 a 0.45",
        ),
    ),

    "incremento_acero_por_despiece": Criterio(
        valor=None,                 # VACIO: lo fija el despiece de los planos
        nivel=NIVEL_EXPEDIENTE,
        etiqueta="A",
        forma=FORMA_FLOAT,
        no_negativo=True,
        concepto="Fraccion que se suma al peso de las barras del cabezal "
                 "medidas dentro de cada elemento por los anclajes, ganchos, "
                 "dobleces y empalmes que el despiece de los planos indique "
                 "(0.10 = 10 %)",
        justificacion="Decide el metrado del acero de refuerzo de los "
                      "cabezales (partida 504.A). El EG-2013 mide el acero "
                      "por el peso de las barras con sus tamaños y longitudes "
                      "reales (504.10, cita "
                      "EG2013.504.10), y esas longitudes son las del "
                      "despiece de los planos (504.03), con los empalmes "
                      "que el Proyecto indique y sin los adicionales. El "
                      "programa entrega la barra y el espaciamiento de cada "
                      "cara, no el despiece: el peso de las barras dentro de "
                      "cada elemento es exacto, y lo que agregan los "
                      "anclajes y empalmes depende del detalle que ningun "
                      "numeral del repositorio fija. No es un desperdicio "
                      "--que el EG-2013 pone en el precio, 504.11--: es "
                      "acero colocado. Sin declararlo, el renglon del acero "
                      "se detiene",
        fuente="PENDIENTE - EG-2013 504.10 (pag. impresa 946) mide las "
               "longitudes del despiece; ninguna fuente del repositorio fija "
               "cuanto agregan los anclajes y empalmes de un cabezal",
        reemplazado_por="El peso del despiece de los planos de los cabezales",
        resolucion=Libre(
            que_lo_fija="el proyectista, con el despiece de los planos o una "
                        "estimacion declarada de anclajes y empalmes",
            dominio="fraccion >= 0",
        ),
    ),

    "clase_concreto_losa_entrega": Criterio(
        valor=None,                 # VACIO: la losa no tiene diseño estructural
        nivel=NIVEL_EXPEDIENTE,
        etiqueta="A",
        # --- auditoria Fable 09/12 (M-4) --- la clase, o el f'c en MPa.
        forma=(FORMA_CATEGORIA, FORMA_FLOAT),
        sensibilidad=("C", "D", "E", "F", "G"),
        concepto="Concreto de la losa de entrega (zampeado) y su dentellon: "
                 "una clase de la Tabla 503-07 del EG-2013, o su f'c en MPa "
                 "(un numero) cuando ninguna clase de la ventana lo alcanza",
        justificacion="Decide la partida de la losa de entrega y del "
                      "dentellon de cada cabezal: la 503.A con la clase, o la "
                      "especial con su f'c si pasa de la Clase C. La losa "
                      "esta en contacto con el mismo suelo y la misma agua "
                      "que el cabezal: con el analisis quimico del EMS "
                      "declarado ('exposicion_quimica_ems'), un concreto con "
                      "menos f'c que el minimo por sulfatos (E.060 Tabla 4.4) "
                      "se rechaza al metrarlo. Su geometria la propone la "
                      "Fase 9 (T-7a), pero ninguna fase la diseña "
                      "estructuralmente ni le fija un material: la Lamina "
                      "Nº 04 del Manual la dibuja sin especificarlo y la "
                      "ficha T8-03 lo deja abierto. La ventana son las "
                      "clases de concreto reforzado, simple y ciclopeo de la "
                      "tabla (cita EG2013.503.04#T503_07); el pre y "
                      "postensado (A y B) no aplica a un zampeado. Sin "
                      "declararla, el renglon de la losa se detiene",
        fuente="PENDIENTE - EG-2013 503.04, Tabla 503-07, pag. impresa 912 "
               "(PDF 920): las clases; cual es la de la losa es del "
               "proyecto, con el minimo de E.060 Tabla 4.4 (pag. impresa 38) "
               "si el suelo o el agua llevan sulfatos",
        reemplazado_por="La especificacion de la losa de entrega en los "
                        "planos del expediente",
        resolucion=Libre(
            que_lo_fija="el proyectista, con la especificacion del zampeado",
            dominio="una de las clases de la ventana, o el f'c en MPa",
        ),
    ),
    # =======================================================================
    # --- cierre C2 --- Lo que hasta el cierre salia «no medido» (VE-7 lote
    # B, B7): el relleno para estructuras (502.A), la cama del marco y el
    # revestimiento del talud de la entrada. El reemplazo bajo el conducto
    # no esta aqui: lo manda el estudio de suelos y vive en `datos_sitio`.
    # =======================================================================
    "relleno_estructuras_sobre_clave_m": Criterio(
        valor=None,                 # VACIO: es una linea del proyecto
        nivel=NIVEL_EXPEDIENTE,
        etiqueta="A",
        forma=FORMA_FLOAT,
        no_negativo=True,
        sensibilidad=(0.0, 1.0),
        concepto="Altura sobre la clave exterior del conducto hasta la que "
                 "llega el relleno para estructuras (EG-2013 502.A) sobre el "
                 "terreno, con el ancho de la zanja, sin pasar la superficie "
                 "del terraplen (la subrasante bajo la plataforma, el talud "
                 "fuera de ella), en m",
        justificacion="Decide la linea superior del relleno para "
                      "estructuras que el metrado mide sobre el terreno: el "
                      "relleno del conducto, con el ancho de su zanja, hasta "
                      "esta altura sobre la clave, seccion por seccion a lo "
                      "largo del conducto ('separacion_secciones_relleno_m'). "
                      "Lo que queda encima es "
                      "terraplen de la via (Seccion 205) y lo mide el "
                      "movimiento de tierras de la via (el corredor de Civil "
                      "3D), no la alcantarilla; la memoria del paso 11.9 da "
                      "la parte del relleno que queda sobre el terreno "
                      "natural, que el corredor tiene que descontar de su "
                      "terraplen para no medirla dos veces. "
                      "El EG-2013 mide el relleno compactado en su posicion "
                      "final y no mide nada fuera de las lineas del proyecto "
                      "(502.10, citas EG2013.502.10 y EG2013.502.10#LINEAS), "
                      "y esas lineas las fija el proyecto: ningun numeral "
                      "del repositorio da la altura. La ventana va de cero "
                      "(el relleno estructural solo hasta la clave) a un "
                      "metro. Sin declararla, el renglon del relleno se "
                      "detiene",
        fuente="PENDIENTE - EG-2013 502.10, pag. impresa 901 (PDF 909): se "
               "mide dentro de las lineas del proyecto; cuales son, sobre "
               "el terreno, es del proyecto",
        reemplazado_por="Las lineas del relleno de la seccion tipica de los "
                        "planos del expediente",
        resolucion=Libre(
            que_lo_fija="el proyectista, con la seccion tipica del relleno",
            dominio="m, 0 a 1",
        ),
    ),

    # --- relleno con la geometria real --- La separacion de las secciones
    # con que el relleno se integra a lo largo del conducto.
    "separacion_secciones_relleno_m": Criterio(
        valor=SEPARACION_SECCIONES_QUIEBRES_EG2013_M,
        nivel=NIVEL_EXPEDIENTE,
        etiqueta="N->",
        forma=FORMA_FLOAT,
        positivo=True,
        # VENTANA: de la de los quiebres (5 m) a la de la tangente (20 m),
        # las dos de 102.03 d.
        sensibilidad=(SEPARACION_SECCIONES_QUIEBRES_EG2013_M,
                      SEPARACION_SECCIONES_TANGENTE_EG2013_M),
        concepto="Separacion maxima entre las secciones transversales con "
                 "que el metrado integra el relleno para estructuras (502.A) "
                 "a lo largo del eje del conducto, en m",
        justificacion="Decide donde se toman las secciones del relleno del "
                      "conducto (paso 11.9): cada esta distancia desde el "
                      "borde del talon de entrada, mas una seccion en cada "
                      "quiebre de la geometria (el talud de cada extremo, "
                      "los puntos del perfil de la via, el cruce de dos "
                      "lineas), y el volumen sale por la regla del trapecio "
                      "(area media entre secciones). El EG-2013 fija la "
                      "separacion de las secciones del terreno a lo largo "
                      "del eje de la via: no mayor de 20 m en tangente y, "
                      "donde la topografia quiebra, secciones adicionales "
                      "por lo menos cada 5 m (102.03 d., cita "
                      "EG2013.102.03d#SECCIONES). Se aplica por analogia al "
                      "eje del conducto, con la de los quiebres porque el "
                      "relleno los tiene (los taludes y el borde de la "
                      "plataforma). Con una seccion en cada quiebre las "
                      "lineas son rectas entre secciones y el area del "
                      "relleno, lineal: el trapecio es exacto y la "
                      "separacion no cambia el volumen; si gobierna la parte "
                      "del relleno sobre el terreno de un tubo, cuya seccion "
                      "circular no es lineal, y la tabla de la memoria",
        fuente="EG-2013 102.03 d., pag. impresa 103 (PDF 111), por analogia "
               "(cita EG2013.102.03d#SECCIONES)",
        reemplazado_por="Las secciones transversales del relleno en los "
                        "planos del expediente",
        resolucion=Libre(
            que_lo_fija="EG-2013 102.03 d., aplicado por analogia al eje "
                        "del conducto",
            dominio="m, 5 a 20",
        ),
    ),

    "cama_marco": Criterio(
        valor={"espesor_m": _CAMA_506, "sobreancho_m": _SOBREANCHO_506},
        nivel=NIVEL_EXPEDIENTE,
        etiqueta="N->",
        forma=FORMA_DICT_CON_CAMPOS,
        # VENTANA POR CAMPO: el minimo es el de 506.07 («por lo menos»); el
        # techo, el doble, es del proyecto.
        sensibilidad={"espesor_m": (_CAMA_506, 2 * _CAMA_506),
                      "sobreancho_m": (_SOBREANCHO_506, 2 * _SOBREANCHO_506)},
        concepto="Cama granular de apoyo del marco vaciado en sitio: su "
                 "espesor compactado y su sobreancho total sobre el ancho "
                 "exterior del marco, en m",
        justificacion="Decide el renglon de la cama del marco y el fondo y "
                      "el ancho de su zanja. El EG-2013 no tiene Seccion "
                      "para el marco vaciado en sitio; el marco es de "
                      "concreto reforzado y se apoya, por analogia, en la "
                      "cama que la especificacion pide al tubo de concreto "
                      "reforzado: un espesor compactado minimo y un ancho "
                      "igual al exterior mas un sobreancho minimo (506.07, "
                      "cita EG2013.506.07#ESPESOR). Es la fila de la tabla "
                      "8.1 "
                      "que la Fase 8 ya imprime para el marco. Los dos "
                      "valores salen de las constantes de esa Seccion "
                      "(ESPESOR_MIN_CAMA_EG2013_M y ANCHO_ZANJA_EG2013)",
        fuente="EG-2013 506.07, pag. impresa 960 (PDF 968), por analogia "
               "(cita EG2013.506.07#ESPESOR)",
        reemplazado_por="La cama de la seccion tipica del marco en los "
                        "planos del expediente",
        resolucion=Libre(
            que_lo_fija="EG-2013 506.07, aplicado por analogia al marco",
            dominio="espesor_m 0.15 a 0.30 y sobreancho_m 0.60 a 1.20, "
                    "en m",
        ),
    ),

    "revestimiento_talud_entrada": Criterio(
        valor=None,                 # VACIO: ninguna fuente da dimensiones
        nivel=NIVEL_EXPEDIENTE,
        etiqueta="A",
        forma=FORMA_DICT_CON_CAMPOS,
        # VENTANA POR CAMPO, del proyecto: ninguna fuente da dimensiones.
        sensibilidad={"ancho_franja_m": (0.5, 3.0),
                      "espesor_m": (0.15, 0.50),
                      "resguardo_sobre_hw_m": (0.0, 0.60)},
        concepto="Dimensiones del revestimiento (emboquillado) del talud "
                 "del terraplen a la entrada: el ancho de cada una de las "
                 "dos franjas, su espesor y el resguardo sobre el nivel del "
                 "agua de diseño (HW) hasta el que sube, en m",
        justificacion="Decide el renglon del revestimiento de la entrada. "
                      "El Manual pide proteger la entrada con "
                      "emboquillados de piedra cuando la velocidad lo "
                      "exige (4.1.1.3.7 c, citas MC_HHD.4.1.1.3.7c#"
                      "PROTECCION y #REVESTIMIENTOS) y HDS-5 enumera el "
                      "revestimiento del talud aguas arriba (cita "
                      "HDS5_3ED.5.3.1#ENTRADA), pero ninguna fuente del "
                      "repositorio le da dimensiones: la clase la declara "
                      "'tipo_proteccion_entrada' y la geometria es del "
                      "proyecto. El piso es la losa de entrega del cabezal, "
                      "que ya se mide. Sin declararlo, el renglon del "
                      "revestimiento se detiene",
        fuente="PENDIENTE - MC-HHD 4.1.1.3.7 c y HDS-5 5.3.1 piden la "
               "proteccion; sus dimensiones son del proyecto",
        reemplazado_por="El detalle del emboquillado de la entrada en los "
                        "planos del expediente",
        resolucion=Libre(
            que_lo_fija="el proyectista, con el detalle del emboquillado",
            dominio="ancho_franja_m 0.5 a 3, espesor_m 0.15 a 0.50, "
                    "resguardo_sobre_hw_m 0 a 0.60, en m",
        ),
    ),
}
