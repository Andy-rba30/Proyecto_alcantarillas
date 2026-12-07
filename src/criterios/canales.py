"""
Fichas de criterios adoptados del dominio: canales excavados de entrada y de
salida de la obra (`MC_canales`).
"""

from typing import Dict

from src.constantes_fisicas import PIE_EN_METROS
from src.modelos import Libre
from src.criterios._base import (
    Criterio,
    FORMA_CATEGORIA,
    FORMA_FLOAT,
    NIVEL_PERFIL,
)


# 0.5 ft del num. 5-5 de WSDOT, en metros (factor exacto de la definicion
# del pie): 0.1524 m.
_BORDE_LIBRE_WSDOT_PIE = 0.5
_BORDE_LIBRE_WSDOT_M = _BORDE_LIBRE_WSDOT_PIE * PIE_EN_METROS
# El tope de la ventana de sensibilidad: el doble (1 ft = 0.3048 m). Es una
# ventana del PROYECTO para barrer la holgura, no una cifra de la fuente.
_BORDE_LIBRE_TOPE_M = 2 * _BORDE_LIBRE_WSDOT_M


CRITERIOS: Dict[str, Criterio] = {

    # =======================================================================
    # --- canales excavados --- el canal de entrada y el de salida que unen
    # la boca de la obra con el terreno (1+680, 4+205) o con el receptor
    # (2+055). Los consume `MC_canales`, que corre a perfil cuando el punto
    # declara un canal por datos externos ('canal_entrada_del_punto',
    # 'canal_salida_del_punto'); sin la clave no se invocan.
    # =======================================================================
    "borde_libre_canal_excavado_m": Criterio(
        valor=_BORDE_LIBRE_WSDOT_M,
        # DE PERFIL: lo lee `MC_canales` (CE2/CS2), que corre a perfil en
        # todo punto que declara un canal.
        nivel=NIVEL_PERFIL,
        etiqueta="C",
        forma=FORMA_FLOAT,
        positivo=True,
        sensibilidad=(_BORDE_LIBRE_WSDOT_M, _BORDE_LIBRE_TOPE_M),
        concepto="Borde libre del canal excavado de entrada o de salida de "
                 "la obra: altura del terreno que el canal deja sobre su "
                 "tirante normal, en m",
        justificacion="Decide la profundidad que el canal tiene que tener "
                      "para contener el agua: terreno - fondo >= y_n + BL "
                      "desde la boca hasta el empalme con el terreno (CE2/"
                      "CS2). El MC-HHD no fija borde libre de canal: sus "
                      "dos borde libre son el de la alcantarilla (4.1.1.3.5) "
                      "y el del baden (4.1.1.4.1 e)), y la zanja de drenaje "
                      "(4.1.2.3, cita MC_HHD.4.1.2.3) no trae ninguno. Se "
                      "toma el de la zanja al pie de la via de WSDOT, «0.5 "
                      "foot of freeboard» (cita WSDOT_HM.5-5#BORDE_LIBRE), "
                      "que es la fuente tecnica reconocida que lo escribe "
                      "para un canal de esta escala. La misma fuente admite "
                      "menos en terreno plano si la profundidad basta para "
                      "evacuar el agua: por eso la comprobacion AVISA y no "
                      "detiene. El periodo de retorno de WSDOT (10 años) no "
                      "se toma: el canal va con el caudal de diseño de la "
                      "obra",
        fuente="WSDOT Hydraulics Manual M 23-03.12 (abril 2026), num. 5-5 "
               "«Roadside Ditch Design Criteria», pag. 5-9 (PDF 109): 0.5 ft "
               "= 0.1524 m",
        resolucion=Libre(
            que_lo_fija="el proyectista, sobre la fuente tecnica: el MC-HHD "
                        "no lo fija para un canal",
            dominio="m, > 0",
        ),
    ),

    "lectura_talud_referencial_corte": Criterio(
        valor="extremo_tendido",
        nivel=NIVEL_PERFIL,          # lo lee `MC_canales` (CE3/CS3)
        etiqueta="A",
        forma=FORMA_CATEGORIA,
        sensibilidad=("extremo_tendido", "extremo_empinado"),
        concepto="Cual de los dos taludes de una celda de intervalo de la "
                 "Tabla 304.10 del DG-2018 rige como talud minimo del canal "
                 "excavado",
        justificacion="Decide el talud con que se contrasta el canal: la "
                      "Tabla 304.10 (cita DG2018.304.10#T304_10) da, para "
                      "algunas celdas, un INTERVALO («1:6- 1:4» y «1:4- 1:2» "
                      "en roca suelta, «1:1 - 1:3» en grava bajo 5 m) y no "
                      "dice cual de los dos rige: el mismo numeral subordina "
                      "la tabla, que llama «referencial», al estudio de "
                      "suelos (cita DG2018.304.10). Se adopta el extremo "
                      "tendido (el de mayor H:V), que es el conservador para "
                      "la estabilidad del corte; el empinado queda como "
                      "alternativa barrible. En las celdas de un solo valor "
                      "los dos extremos coinciden",
        fuente="Manual de Carreteras DG-2018, num. 304.10, Tabla 304.10, "
               "pag. impresa 204 (PDF 205)",
        reemplazado_por="El talud que fije el estudio de mecanica de suelos "
                        "o geologico del canal (DG-2018 304.10)",
        resolucion=Libre(
            que_lo_fija="el proyectista: la tabla da el intervalo y no la "
                        "regla para elegir dentro de el",
            dominio="extremo_tendido | extremo_empinado",
            tabla_pendiente="DG-2018 Tabla 304.10 (transcrita en "
                            "constantes_normativas; no esta en el registro "
                            "de tablas)",
        ),
    ),
}
