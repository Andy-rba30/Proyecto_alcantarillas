"""
Tipos de los CANALES EXCAVADOS de entrada y de salida de la obra (Fase 7,
complemento; `MC_canales`).

Un canal excavado es parte de la obra: el que lleva el agua desde el terreno
natural hasta la boca de entrada cuando la entrada queda bajo el terreno
(entrada deprimida), o el que la lleva desde la boca de salida hasta el
receptor. El proyectista lo declara por obra en --datos-externos
(`canal_entrada_del_punto`, `canal_salida_del_punto`) y la app lo calcula
(tirantes, velocidad frente a la admisible, borde libre, talud y empalme con
la obra) y lo mide (Fase 11).

Este archivo declara TIPOS, nunca valores: ningun literal numerico de
proyecto. SI estricto.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

from src.modelos.memoria import PasoDeMemoria, Verificacion

# Los dos extremos de la obra que pueden llevar canal excavado.
EXTREMO_CANAL_ENTRADA = "entrada"
EXTREMO_CANAL_SALIDA = "salida"
EXTREMOS_CANAL = (EXTREMO_CANAL_ENTRADA, EXTREMO_CANAL_SALIDA)

# El revestimiento del canal. «ninguno»: el canal queda en el terreno
# excavado; «concreto»: revestido de concreto (MC-HHD 4.1.2.1 e), por
# analogia). Sin declararlo, lo decide el calculo (`MC_canales`).
REVESTIMIENTO_CANAL_NINGUNO = "ninguno"
REVESTIMIENTO_CANAL_CONCRETO = "concreto"
REVESTIMIENTOS_CANAL = (REVESTIMIENTO_CANAL_NINGUNO,
                        REVESTIMIENTO_CANAL_CONCRETO)


# --- aud3 M-2 (2026-12-09) --- De que es la zona inundada donde desemboca el
# canal de salida: el embalse de otra obra o un bajo que la crecida llena.
ZONA_EMBALSE_DE_OBRA = "embalse_de_obra"
ZONA_BAJO_INUNDABLE = "bajo_inundable"
TIPOS_ZONA_INUNDADA = (ZONA_EMBALSE_DE_OBRA, ZONA_BAJO_INUNDABLE)


@dataclass(frozen=True)
class BordosCanal:
    """
    --- aud3 M-2 (2026-12-09) --- Los dos bordos de tierra que hacen que el
    canal contenga el agua donde el terreno no alcanza: un relleno a cada
    lado, con la coronacion paralela al fondo del canal y la cara interior en
    el talud del canal. Donde el terreno ya esta sobre la coronacion no hay
    bordo.

    - `altura_sobre_fondo_m`: coronacion del bordo sobre el fondo, m (> 0).
    - `ancho_corona_m`: ancho de la coronacion, m (> 0).
    - `talud_exterior_HV`: talud de la cara exterior, H:V (> 0).
    """

    altura_sobre_fondo_m: float
    ancho_corona_m: float
    talud_exterior_HV: float


@dataclass(frozen=True)
class ZonaInundada:
    """
    --- aud3 M-2 (2026-12-09) --- El agua en la que desemboca el canal de
    salida, declarada con su documento: el embalse de otra obra o un bajo que
    la crecida de diseño llena. Donde su nivel queda sobre el que el canal
    llevaria solo, el canal esta AHOGADO: el terreno ya esta bajo el agua y
    no hay nada que contener. No excusa ningun otro punto.

    - `tipo`: uno de `TIPOS_ZONA_INUNDADA`.
    - `cota_agua_msnm`: el nivel de esa agua durante la crecida de diseño.
    - `documento`, `fecha`, `metodo`: de donde sale.
    """

    tipo: str
    cota_agua_msnm: float
    documento: str
    fecha: str
    metodo: str


@dataclass(frozen=True)
class RapidaConBloques:
    """
    --- aud3 (cierre, 2026-12-09) --- La rapida con bloques (USBR Tipo IX,
    HEC-14 num. 7.3) en que termina el canal de salida cuando su receptor
    queda mas abajo: el talud de un dren, de un cauce. Lo que el proyectista
    declara; lo demas lo dimensiona `MC_canales.disenar_rapida`.

    - `ancho_m`: ancho B de la rapida y de su embocadura, m (> 0).
    - `talud_HV`: pendiente de la losa, H:V (> 0; HEC-14 admite de 2 a 4).
    - `cota_entrega_msnm`: el nivel al que entrega: el lecho del receptor o,
      si lleva agua y el lecho no se ve, su espejo. La ultima fila de bloques
      queda bajo esa cota.
    - `perfil_terreno`: ((s, cota), ...) sobre el eje de la rapida, con s = 0
      en el fin del canal.
    - `espesor_concreto_m`: de la losa, los muros y los dentellones, m.
    - `profundidad_dentellon_m`: de los dos dentellones, m.
    - `receptor`: que es y quien lo opera (texto).
    """

    ancho_m: float
    talud_HV: float
    cota_entrega_msnm: float
    perfil_terreno: Tuple[Tuple[float, float], ...]
    espesor_concreto_m: float
    profundidad_dentellon_m: float
    receptor: str


@dataclass(frozen=True)
class EnraseDelEnrocado:
    """
    --- aud3 (cierre) --- Donde no hay canal de salida y el terreno queda sobre
    la solera, el enrocado sube desde ella y termina al ras del terreno: el
    agua sale sobre el. Lo declara el proyectista.

    - `cota_fin_msnm`: la cara superior del enrocado en su final.
    - `perfil_terreno`: ((s, cota), ...) desde la boca (s = 0) hasta el final
      del enrocado o mas alla.
    - `fuente`: de donde salen (texto).
    """

    cota_fin_msnm: float
    perfil_terreno: Tuple[Tuple[float, float], ...]
    fuente: str


@dataclass(frozen=True)
class CanalExcavado:
    """
    El canal excavado de un extremo de la obra, como lo declara el
    proyectista (validado en la puerta: `MC_canales.validar_canal`).

    Las distancias corren a lo largo del eje del canal EN EL SENTIDO DEL
    AGUA: `s` = 0 es el INICIO (extremo de aguas arriba) y `s` =
    `longitud_m` el FIN. En el canal de entrada el fin es la boca de entrada
    de la obra; en el de salida el inicio es la boca de salida.

    - `extremo`: uno de `EXTREMOS_CANAL`.
    - `longitud_m`: largo del canal a lo largo de su eje, m.
    - `ancho_fondo_m`: ancho de solera b, m (>= 0).
    - `talud_HV`: talud z de las dos paredes, H:V (>= 0).
    - `cota_fondo_inicio_msnm`, `cota_fondo_fin_msnm`: fondo del canal en
      sus dos extremos; el fondo es lineal entre ellos y baja en el sentido
      del agua.
    - `perfil_terreno`: ((s, cota del terreno), ...), de s = 0 a s =
      `longitud_m`, sobre el eje del canal; el terreno se toma horizontal en
      el ancho de la seccion. Es dato de SITIO: su fuente va en `fuente`.
    - `tipo_terreno`: fila de la Tabla Nº 11 del MC-HHD (velocidad maxima
      admisible sin revestir).
    - `regimen_flujo`: columna de esa tabla («intermitente», «permanente»).
    - `material_corte`: columna de la Tabla 304.10 del DG-2018 (talud de
      corte referencial).
    - `revestimiento`: uno de `REVESTIMIENTOS_CANAL`, o None (lo decide el
      calculo por la velocidad y la pendiente).
    - `cota_agua_fin_msnm`: solo canal de salida y opcional: el nivel del
      agua del receptor donde el canal entrega (un dren con nivel propio).
    - `bordos`: los dos bordos de tierra (`BordosCanal`), o None (solo el
      terreno contiene el agua).
    - `zona_inundada`: solo canal de salida y opcional: el agua en que
      desemboca (`ZonaInundada`).
    - `rapida`: solo canal de salida y opcional: la rapida con bloques con que
      baja a un receptor mas hondo (`RapidaConBloques`).
    - `fuente`: de donde salen la traza, el perfil y las cotas.
    """

    extremo: str
    longitud_m: float
    ancho_fondo_m: float
    talud_HV: float
    cota_fondo_inicio_msnm: float
    cota_fondo_fin_msnm: float
    perfil_terreno: Tuple[Tuple[float, float], ...]
    tipo_terreno: str
    regimen_flujo: str
    material_corte: str
    revestimiento: Optional[str] = None
    cota_agua_fin_msnm: Optional[float] = None
    fuente: str = ""
    bordos: Optional[BordosCanal] = None
    zona_inundada: Optional[ZonaInundada] = None
    rapida: Optional[RapidaConBloques] = None

    @property
    def nivel_del_receptor_msnm(self) -> Optional[float]:
        """El nivel del agua donde entrega el canal de salida: el mayor del
        receptor y de la zona inundada que se hayan declarado."""
        niveles = [z for z in (
            self.cota_agua_fin_msnm,
            None if self.zona_inundada is None
            else self.zona_inundada.cota_agua_msnm) if z is not None]
        return max(niveles) if niveles else None

    @property
    def pendiente(self) -> float:
        """S = (fondo de inicio - fondo de fin) / L, m/m."""
        return ((self.cota_fondo_inicio_msnm - self.cota_fondo_fin_msnm)
                / self.longitud_m)

    def cota_fondo_en(self, s: float) -> float:
        """El fondo del canal a la distancia s del inicio (lineal), msnm."""
        return self.cota_fondo_inicio_msnm - self.pendiente * s

    @property
    def cota_fondo_en_la_obra(self) -> float:
        """El fondo del canal en la boca de la obra: el fin del canal de
        entrada, el inicio del de salida."""
        return (self.cota_fondo_fin_msnm
                if self.extremo == EXTREMO_CANAL_ENTRADA
                else self.cota_fondo_inicio_msnm)

    def profundidades(self) -> Tuple[Tuple[float, float], ...]:
        """((s, terreno - fondo), ...) en los puntos del perfil, m."""
        return tuple((s, z - self.cota_fondo_en(s))
                     for s, z in self.perfil_terreno)

    def contencion(self) -> Tuple[Tuple[float, float], ...]:
        """((s, altura que contiene el agua sobre el fondo), ...) en los
        puntos del perfil, m: el terreno, o el bordo donde queda mas alto."""
        if self.bordos is None:
            return self.profundidades()
        H = self.bordos.altura_sobre_fondo_m
        return tuple((s, max(d, H)) for s, d in self.profundidades())

    def distancia_a_la_obra(self, s: float) -> float:
        """Cuanto dista el punto s de la boca de la obra, a lo largo del
        canal, m."""
        return (self.longitud_m - s if self.extremo == EXTREMO_CANAL_ENTRADA
                else s)


@dataclass(frozen=True)
class ResultadoRapida:
    """
    --- aud3 (cierre) --- La rapida con bloques, dimensionada:

    - `rapida`: la declaracion.
    - `q`, `y_c`, `V_c`: caudal unitario (m2/s), tirante y velocidad criticos.
    - `V_pie`: velocidad al pie, V_c/3 (HEC-14 7.3).
    - `cota_cresta_msnm`: la cresta, que fija la lamina del canal en su
      tirante normal (sobre el fondo del canal, umbral; bajo el, embocadura
      rehundida).
    - `altura_bloque_m` (H), `ancho_bloque_m` (bloque y hueco),
      `tope_bloque_m`, `n_filas`, `separacion_filas_m` (sobre la losa).
    - `cota_pie_msnm`: el fondo de la losa en su extremo, bajo la entrega.
    - `longitud_embocadura_m`, `longitud_losa_m` (sobre el talud),
      `longitud_planta_m` (en horizontal).
    - `altura_muro_m` (3H, normal a la losa), `altura_muro_embocadura_m`.
    - `espesor_enrocado_m`, `area_enrocado_m2`: las dos franjas de piedra junto
      a los muros y su remate al pie.
    """

    rapida: RapidaConBloques
    q: float
    y_c: float
    V_c: float
    V_pie: float
    cota_cresta_msnm: float
    altura_bloque_m: float
    ancho_bloque_m: float
    tope_bloque_m: float
    n_filas: int
    separacion_filas_m: float
    cota_pie_msnm: float
    longitud_embocadura_m: float
    longitud_losa_m: float
    longitud_planta_m: float
    altura_muro_m: float
    altura_muro_embocadura_m: float
    espesor_enrocado_m: float
    area_enrocado_m2: float


@dataclass(frozen=True)
class ResultadoCanal:
    """
    El canal excavado de un extremo de la obra, calculado (`MC_canales`):

    - `canal`: la declaracion.
    - `Q`: caudal de diseño con que se calcula, m3/s.
    - `revestimiento`: el que rige («ninguno» o «concreto»).
    - `revestimiento_decidido`: True si lo decidio el calculo (sin
      declararlo); False si lo declaro el proyectista.
    - `n`: Manning con que se calcula (1/K de la Tabla Nº 32).
    - `y_n`, `y_c`: tirante normal y critico, m.
    - `V`, `Fr`: velocidad media y numero de Froude con el tirante normal.
    - `V_admisible`: la que rige para el revestimiento adoptado, m/s.
    - `espesor_revestimiento_m`: el del revestimiento (0 sin revestir).
    - `altura_corte_max_m`: la mayor profundidad del canal bajo el terreno.
    - `longitud_encajonada_m`: tramo, contado desde la obra, en que el
      terreno contiene el tirante normal mas el borde libre.
    - `altura_revestimiento_m`: hasta donde sube el revestimiento sobre el
      fondo (y_n + borde libre, sin pasar del terreno al medirlo); None sin
      revestir.
    - `rapida`: la rapida con bloques del fin del canal, o None.
    - `pasos`: los pasos sin veredicto (tirantes y regimen).
    - `verificaciones`: las del canal (codigos CE* en la entrada, CS* en la
      salida).
    - `avisos`: lo que el canal tiene que decir sin cambiar ningun veredicto.
    """

    canal: CanalExcavado
    Q: float
    revestimiento: str
    revestimiento_decidido: bool
    n: float
    y_n: float
    y_c: float
    V: float
    Fr: float
    V_admisible: float
    espesor_revestimiento_m: float
    altura_corte_max_m: float
    longitud_encajonada_m: float
    altura_revestimiento_m: Optional[float] = None
    rapida: Optional[ResultadoRapida] = None
    pasos: Tuple[PasoDeMemoria, ...] = ()
    verificaciones: Tuple[Verificacion, ...] = ()
    avisos: Tuple[str, ...] = ()

    @property
    def supercritico(self) -> bool:
        return self.y_n < self.y_c
