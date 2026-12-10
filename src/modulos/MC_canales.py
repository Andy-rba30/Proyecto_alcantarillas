"""
MC_canales.py
=============
Fase 7 (complemento): los CANALES EXCAVADOS de entrada y de salida de la obra.

POR QUE EXISTE. Hasta aqui la app tomaba el fondo del cauce en la boca como
dato y medía la proteccion y el cabezal, pero no el canal que une la boca con
el terreno. Cuando la entrada queda bajo el terreno (1+680, 4+205) o la
salida tiene que llegar a un receptor lejano (2+055), ese canal es parte de
la obra: sin el, la entrada no recibe el agua o la salida no la entrega. El
MC-HHD lo nombra al ubicar la alcantarilla («el acondicionamiento del cauce,
a la entrada y salida con la construcción de obras de encauzamiento u otras
obras complementarias», num. 4.1.1.3.2) y define el canal que lo hace (la
zanja de drenaje, num. 4.1.2.3); el EG-2013 lo mide (Seccion 208).

LO QUE HACE, por canal declarado (`validar_canal` en la puerta,
`disenar_canal` en el calculo):

    tirantes      y_n por Manning (ec. 117, num. 4.1.2.1 a) y y_c por
                  Q^2 T = g A^3, con el caudal de diseño de la obra; V, Fr y
                  regimen (paso 7K.1, sin veredicto)
    *1 velocidad  V frente a la admisible: sin revestir, la Tabla Nº 11
                  (canales no revestidos); revestido de concreto, la Tabla Nº
                  33. El revestimiento lo declara la obra o lo decide el
                  calculo: concreto si la velocidad en tierra supera la Tabla
                  Nº 11 (num. 4.1.2.1 e) o si la pendiente pasa del 2 % (num.
                  4.1.2.2), los dos por analogia de la cuneta y la zanja de
                  coronacion con el canal excavado
    *2 contencion  el terreno, o el bordo declarado, contiene el agua: con el
                  tirante normal, NO CUMPLE si no cabe (aud3 M-2: sin eso no
                  hay canal ni el TW con que se diseño la obra); con el borde
                  libre (criterio [C] 'borde_libre_canal_excavado_m', WSDOT
                  5-5) AVISO: el MC-HHD no fija borde libre de canal y la
                  fuente admite menos en terreno plano
    *3 talud      el talud declarado frente al referencial de corte de la
                  Tabla 304.10 del DG-2018 (por analogia), con la mayor
                  altura de corte del canal
    *4 empalme    el fondo del canal en la boca frente a la cota de la obra
                  (7.B), con la tolerancia 'desajuste_empalme_canal_m' [A]
    *5 borde      lo que el canal impone a la obra: en la salida, que el TW
                  de la obra no quede bajo el nivel del canal; en la entrada,
                  el regimen con que el agua llega a la boca (aviso)

    *6, *7 rapida  solo en la salida y si se declara: la rapida con bloques
                  (USBR Tipo IX, HEC-14 7.3) con que el canal baja a un
                  receptor mas hondo: sus limites (CS6) y la velocidad con que
                  llega al receptor (CS7)

Los codigos son CE1..CE5 en el canal de entrada y CS1..CS7 en el de salida.

LO QUE NO HACE. No traza el canal ni lee el MDT: la traza, el perfil del
terreno y las cotas son datos de la obra, con su fuente. No cambia la
obra: el TW y el fondo de entrada siguen saliendo de sus vias de siempre y
el canal se COMPRUEBA contra ellos (*4, *5), de modo que sin la clave nada
cambia. No calcula el remanso del canal (la lamina se toma uniforme) ni la
estabilidad del talud por equilibrio limite: el talud se contrasta con la
tabla referencial, que el propio DG-2018 subordina al estudio de suelos.
"""

from __future__ import annotations

import math
from typing import Any, List, Optional, Tuple

from src import criterios_adoptados as ca
from src.constantes_fisicas import G
from src.constantes_normativas import (
    CUNETA_STRICKLER_T32, CUNETA_T33_ROTULO, CUNETA_VELOCIDAD_LIMITE_T33,
    DEPRESION_ENTRADA_USUAL_HEC14_M, ESPESOR_REVESTIMIENTO_CUNETA_M,
    HEC11_ENROCADO_ESPESOR_MIN_M, HEC11_ENROCADO_FACTOR_BAJO_AGUA,
    HEC14_RAPIDA_BLOQUE_ANCHO_MAX_EN_H, HEC14_RAPIDA_BLOQUE_EN_YC,
    HEC14_RAPIDA_BLOQUE_PARCIAL_MIN_EN_H,
    HEC14_RAPIDA_BLOQUE_TOPE_EN_H, HEC14_RAPIDA_BLOQUE_TOPE_MIN_M,
    HEC14_RAPIDA_DESNIVEL_ENTRE_FILAS_EN_H, HEC14_RAPIDA_FILAS_MIN,
    HEC14_RAPIDA_MURO_EN_H, HEC14_RAPIDA_PENDIENTE_MAX,
    HEC14_RAPIDA_PENDIENTE_MIN, HEC14_RAPIDA_PIEDRA_M,
    HEC14_RAPIDA_Q_UNITARIO_MAX, HEC14_RAPIDA_V_PIE_EN_VC,
    PENDIENTE_MAX_ZANJA_SIN_RECUBRIMIENTO, REGIMENES_DE_FLUJO_T11,
    TALUD_CORTE_REFERENCIAL_DG2018, TERRENO_T11_ROTULO,
    USBR_RAPIDA_EMBOCADURA_EN_D1, USBR_RAPIDA_PERDIDA_ENTRADA,
    USBR_RAPIDA_PRIMERA_FILA_MAX_M, V_MAX_NO_REVESTIDOS)
from src.modelos import (
    CIFRAS_FINA, CIFRAS_MAGNITUD, DatoInvalidoError, LimiteNumericoError,
    Magnitud, MetodoNoEvaluableError, SeccionReceptor, TipoDeVeredicto,
    Umbral, Verificacion, Veredicto, paso)
from src.modelos.canal import (
    EXTREMO_CANAL_ENTRADA, EXTREMO_CANAL_SALIDA, EXTREMOS_CANAL,
    REVESTIMIENTO_CANAL_CONCRETO, REVESTIMIENTO_CANAL_NINGUNO,
    REVESTIMIENTOS_CANAL, TIPOS_ZONA_INUNDADA, BordosCanal, CanalExcavado,
    EnraseDelEnrocado, RapidaConBloques, ResultadoCanal, ResultadoRapida, ZonaInundada)
from src.modulos.M3_hidraulica import (area_trapecial,
                                       tirante_critico_trapecial,
                                       tirante_normal_trapecial)
from src.tolerancias import TOL_UMBRAL_NORMATIVO

# Los criterios que este modulo lee, por su clave.
CRITERIO_BORDE_LIBRE_CANAL = "borde_libre_canal_excavado_m"
CRITERIO_LECTURA_TALUD = "lectura_talud_referencial_corte"
CRITERIO_LECTURA_VELOCIDAD = "lectura_velocidad_limite_cuneta"
CRITERIO_DESAJUSTE_EMPALME = "desajuste_empalme_canal_m"

# Las dos lecturas del intervalo de la Tabla 304.10 (criterio [A]).
LECTURA_TALUD_TENDIDO = "extremo_tendido"
LECTURA_TALUD_EMPINADO = "extremo_empinado"
LECTURAS_TALUD = (LECTURA_TALUD_TENDIDO, LECTURA_TALUD_EMPINADO)
# Las dos lecturas de la Tabla Nº 33 (las del criterio que ya rige la
# cuneta, 'lectura_velocidad_limite_cuneta').
LECTURA_V_INFERIOR = "extremo_inferior"

# Las filas de la Tabla Nº 32 (K de Strickler) que usa el canal.
FILA_T32_TERRENO = "excavada_en_terreno"
FILA_T32_ROCA = "en_roca"
FILA_T32_CONCRETO = "de_concreto"
FILA_T33_CONCRETO = "concreto"
MATERIALES_EN_ROCA = ("roca_fija", "roca_suelta")

# --- la puerta --------------------------------------------------------------
CAMPOS_CANAL_OBLIGATORIOS: Tuple[str, ...] = (
    "longitud_m", "ancho_fondo_m", "talud_HV", "cota_fondo_inicio_msnm",
    "cota_fondo_fin_msnm", "perfil_terreno", "tipo_terreno",
    "regimen_flujo", "material_corte")
CAMPOS_CANAL_OPCIONALES: Tuple[str, ...] = (
    "revestimiento", "cota_agua_fin_msnm", "fuente", "bordos",
    "zona_inundada", "rapida")
# --- aud3 M-2 --- los dos objetos opcionales: entran completos o no entran.
CAMPOS_BORDOS: Tuple[str, ...] = (
    "altura_sobre_fondo_m", "ancho_corona_m", "talud_exterior_HV")
CAMPOS_ZONA_INUNDADA: Tuple[str, ...] = (
    "tipo", "cota_agua_msnm", "documento", "fecha", "metodo")
# --- aud3 (cierre) --- la rapida con bloques del fin del canal de salida.
CAMPOS_RAPIDA: Tuple[str, ...] = (
    "ancho_m", "talud_HV", "cota_entrega_msnm", "perfil_terreno",
    "espesor_concreto_m", "profundidad_dentellon_m", "receptor")

# --- aud3 (cierre) --- el enrase del enrocado de salida con el terreno.
CAMPOS_ENRASE: Tuple[str, ...] = ("cota_fin_msnm", "perfil_terreno", "fuente")

# Los textos de numeral de cada verificacion (presentacion).
NUMERAL_VELOCIDAD = "MC-HHD Tablas Nº 11 y Nº 33; num. 4.1.2.1 e) y 4.1.2.2"
NUMERAL_BORDE_LIBRE = ("Contencion del agua en el canal; borde libre de "
                       "zanja, WSDOT HM 5-5 [C]")
NUMERAL_TALUD = "DG-2018 304.10, Tabla 304.10 (talud de corte)"
NUMERAL_EMPALME = "MC-HHD 4.1.1.3.2; empalme del canal con la obra"
NUMERAL_TW_CANAL = "Nivel aguas abajo que impone el canal de salida"
NUMERAL_LLEGADA = "HEC-14 2.1.1 (velocidad de aproximacion)"
NUMERAL_RAPIDA = "HEC-14 7.3 (rapida con bloques, USBR Tipo IX)"
NUMERAL_RAPIDA_V = "MC-HHD Tabla Nº 11; HEC-14 7.3 (velocidad al pie)"
# El centimetro a que se redondea, hacia arriba, el alto del bloque.
REDONDEO_BLOQUE_M = 0.01   # literal-ok: redondeo constructivo, no una cifra de la fuente

# El regimen critico: Fr = 1 por definicion (Q^2 T = g A^3).
FROUDE_CRITICO = 1.0   # literal-ok: definicion del regimen critico, no un valor de proyecto

ETAPA_CANAL = {EXTREMO_CANAL_ENTRADA: "canal de entrada excavado (MC)",
               EXTREMO_CANAL_SALIDA: "canal de salida excavado (MC)"}
PREFIJO_CODIGO = {EXTREMO_CANAL_ENTRADA: "CE", EXTREMO_CANAL_SALIDA: "CS"}


def _es_numero(v: Any) -> bool:
    return (not isinstance(v, bool) and isinstance(v, (int, float))
            and math.isfinite(v))


def _perfil(perfil: Any, campo: str, invalido) -> List[Tuple[float, float]]:
    """Un perfil [[s, cota], ...] con s creciente; `invalido(motivo)` da la
    excepcion de la puerta que lo lee."""
    if not isinstance(perfil, list) or len(perfil) < 2:
        raise invalido(f"'{campo}' tiene que ser una lista de al menos "
                       "dos pares [s, cota]")
    salida: List[Tuple[float, float]] = []
    for k, par in enumerate(perfil):
        if not (isinstance(par, (list, tuple)) and len(par) == 2
                and _es_numero(par[0]) and _es_numero(par[1])):
            raise invalido(f"el elemento {k} de '{campo}' no es un par "
                           "[s, cota] de numeros finitos")
        s, cota = float(par[0]), float(par[1])
        if salida and not s > salida[-1][0]:
            raise invalido(f"las distancias del perfil tienen que crecer: el "
                           f"elemento {k} ({s:g}) no supera al anterior")
        salida.append((s, cota))
    return salida


def validar_enrase(bruto: Any, *, clave: str, origen: str = ""
                   ) -> EnraseDelEnrocado:
    """
    --- aud3 (cierre) --- La puerta del enrase del enrocado de salida: un
    objeto con `cota_fin_msnm` (la cara superior del enrocado en su final),
    `perfil_terreno` ([[s, cota], ...] desde la boca, s = 0) y `fuente`
    (texto no vacio). Entra completo o no entra.
    """
    def invalido(motivo: str) -> DatoInvalidoError:
        return DatoInvalidoError(clave, valor=bruto,
                                 motivo=f"{motivo}; origen: {origen}")

    if not isinstance(bruto, dict) or set(bruto) != set(CAMPOS_ENRASE):
        raise invalido("tiene que ser un objeto con "
                       + ", ".join(CAMPOS_ENRASE) + " y nada mas")
    if not _es_numero(bruto["cota_fin_msnm"]):
        raise invalido("'cota_fin_msnm' no es un numero finito")
    puntos = _perfil(bruto["perfil_terreno"], "perfil_terreno", invalido)
    if abs(puntos[0][0]) > TOL_UMBRAL_NORMATIVO:
        raise invalido("'perfil_terreno' empieza en s = 0, la boca de salida")
    fuente = bruto["fuente"]
    if not isinstance(fuente, str) or not fuente.strip():
        raise invalido("'fuente' tiene que ser texto y no puede ir vacia")
    return EnraseDelEnrocado(cota_fin_msnm=float(bruto["cota_fin_msnm"]),
                             perfil_terreno=tuple(puntos),
                             fuente=fuente.strip())


def validar_canal(bruto: Any, *, extremo: str, clave: str,
                  origen: str = "") -> CanalExcavado:
    """
    La puerta del canal excavado de un extremo de la obra: un objeto con

    - `longitud_m` (> 0), `ancho_fondo_m` (>= 0), `talud_HV` (>= 0; con
      b = 0 tiene que ser > 0: sin solera ni talud no hay seccion);
    - `cota_fondo_inicio_msnm` y `cota_fondo_fin_msnm`, el fondo en los dos
      extremos del canal en el sentido del agua; el de inicio tiene que ser
      MAYOR (un canal horizontal o en contrapendiente no tiene tirante
      normal);
    - `perfil_terreno`: [[s, cota], ...] con s creciente, de 0 a
      `longitud_m` (los dos extremos, exactos);
    - `tipo_terreno` (fila de la Tabla Nº 11), `regimen_flujo` (su columna)
      y `material_corte` (columna de la Tabla 304.10 del DG-2018);
    - opcionales `revestimiento` («ninguno» o «concreto»; sin el, lo decide
      el calculo), `cota_agua_fin_msnm` (solo el canal de salida: el nivel
      del receptor donde entrega), `fuente` (texto), `bordos` (los dos bordos
      de tierra: {altura_sobre_fondo_m, ancho_corona_m, talud_exterior_HV},
      positivos) y `zona_inundada` (solo el canal de salida: el agua en que
      desemboca, {tipo, cota_agua_msnm, documento, fecha, metodo}, con `tipo`
      «embalse_de_obra» o «bajo_inundable») y `rapida` (solo el canal de
      salida: la rapida con bloques con que baja a un receptor mas hondo,
      {ancho_m, talud_HV, cota_entrega_msnm, perfil_terreno,
      espesor_concreto_m, profundidad_dentellon_m, receptor}; su perfil
      arranca, s = 0, en el fin del canal).

    Entra completo o no entra: un campo que falta, uno que sobra o un valor
    fuera de su dominio es `DatoInvalidoError`.
    """
    def invalido(motivo: str) -> DatoInvalidoError:
        return DatoInvalidoError(clave, valor=bruto,
                                 motivo=f"{motivo}; origen: {origen}")

    if extremo not in EXTREMOS_CANAL:
        raise invalido(f"extremo '{extremo}' desconocido")
    if not isinstance(bruto, dict):
        raise invalido("tiene que ser un objeto con "
                       + ", ".join(CAMPOS_CANAL_OBLIGATORIOS))
    faltan = [c for c in CAMPOS_CANAL_OBLIGATORIOS if c not in bruto]
    if faltan:
        raise invalido(f"faltan los campos {faltan}")
    sobran = [c for c in bruto
              if c not in CAMPOS_CANAL_OBLIGATORIOS + CAMPOS_CANAL_OPCIONALES]
    if sobran:
        raise invalido(f"campos desconocidos {sobran}")

    es_numero = _es_numero

    def numero(campo: str) -> float:
        v = bruto[campo]
        if not es_numero(v):
            raise invalido(f"'{campo}' no es un numero finito")
        return float(v)

    L = numero("longitud_m")
    if not L > 0:
        raise invalido("'longitud_m' tiene que ser positiva")
    b = numero("ancho_fondo_m")
    z = numero("talud_HV")
    if not b >= 0 or not z >= 0:
        raise invalido("'ancho_fondo_m' y 'talud_HV' no pueden ser negativos")
    if not (b > 0 or z > 0):
        raise invalido("sin solera ni talud no hay seccion: 'ancho_fondo_m' "
                       "o 'talud_HV' tiene que ser positivo")
    z_ini = numero("cota_fondo_inicio_msnm")
    z_fin = numero("cota_fondo_fin_msnm")
    if not z_ini > z_fin:
        raise invalido(f"el fondo tiene que bajar en el sentido del agua: "
                       f"inicio {z_ini:g} y fin {z_fin:g} msnm (un canal "
                       "horizontal o en contrapendiente no tiene tirante "
                       "normal)")

    def pares(perfil: Any, campo: str) -> List[Tuple[float, float]]:
        return _perfil(perfil, campo, invalido)

    puntos = pares(bruto["perfil_terreno"], "perfil_terreno")
    if abs(puntos[0][0]) > TOL_UMBRAL_NORMATIVO or \
            abs(puntos[-1][0] - L) > TOL_UMBRAL_NORMATIVO:
        raise invalido(f"el perfil tiene que ir de s = 0 a s = longitud_m = "
                       f"{L:g} (va de {puntos[0][0]:g} a {puntos[-1][0]:g})")
    tipo = bruto["tipo_terreno"]
    if tipo not in V_MAX_NO_REVESTIDOS:
        raise invalido("'tipo_terreno' no es una fila de la Tabla Nº 11 del "
                       "MC-HHD: " + ", ".join(V_MAX_NO_REVESTIDOS))
    regimen = bruto["regimen_flujo"]
    if regimen not in REGIMENES_DE_FLUJO_T11:
        raise invalido("'regimen_flujo' no es una columna de la Tabla Nº 11: "
                       + " o ".join(REGIMENES_DE_FLUJO_T11))
    material = bruto["material_corte"]
    if material not in TALUD_CORTE_REFERENCIAL_DG2018:
        raise invalido("'material_corte' no es una columna de la Tabla "
                       "304.10 del DG-2018: "
                       + ", ".join(TALUD_CORTE_REFERENCIAL_DG2018))
    revestimiento = bruto.get("revestimiento")
    if revestimiento is not None and revestimiento not in REVESTIMIENTOS_CANAL:
        raise invalido("'revestimiento' tiene que ser uno de "
                       f"{REVESTIMIENTOS_CANAL} (o no declararse)")
    agua = bruto.get("cota_agua_fin_msnm")
    if agua is not None:
        if extremo != EXTREMO_CANAL_SALIDA:
            raise invalido("'cota_agua_fin_msnm' solo va en el canal de "
                           "salida: es el nivel del receptor donde entrega")
        agua = numero("cota_agua_fin_msnm")
        if not agua >= z_fin:
            raise invalido(f"'cota_agua_fin_msnm' ({agua:g}) queda bajo el "
                           f"fondo del fin del canal ({z_fin:g})")
    fuente = bruto.get("fuente", "")
    if not isinstance(fuente, str):
        raise invalido("'fuente' tiene que ser texto")

    def objeto(campo: str, campos: Tuple[str, ...]) -> Optional[dict]:
        """Un objeto opcional con exactamente esos campos."""
        v = bruto.get(campo)
        if v is None:
            return None
        if not isinstance(v, dict) or set(v) != set(campos):
            raise invalido(f"'{campo}' tiene que ser un objeto con "
                           + ", ".join(campos) + " y nada mas")
        return v

    bordos = None
    declarados = objeto("bordos", CAMPOS_BORDOS)
    if declarados is not None:
        for campo in CAMPOS_BORDOS:
            if not es_numero(declarados[campo]) or not declarados[campo] > 0:
                raise invalido(f"'bordos.{campo}' tiene que ser un numero "
                               "positivo")
        bordos = BordosCanal(**{c: float(declarados[c])
                                for c in CAMPOS_BORDOS})
    zona = None
    declarada = objeto("zona_inundada", CAMPOS_ZONA_INUNDADA)
    if declarada is not None:
        if extremo != EXTREMO_CANAL_SALIDA:
            raise invalido("'zona_inundada' solo va en el canal de salida: "
                           "es el agua en que desemboca")
        if declarada["tipo"] not in TIPOS_ZONA_INUNDADA:
            raise invalido("'zona_inundada.tipo' es uno de "
                           + ", ".join(TIPOS_ZONA_INUNDADA))
        if not es_numero(declarada["cota_agua_msnm"]) \
                or not declarada["cota_agua_msnm"] >= z_fin:
            raise invalido("'zona_inundada.cota_agua_msnm' tiene que ser un "
                           f"numero no menor que el fondo del fin del canal "
                           f"({z_fin:g})")
        for campo in ("documento", "fecha", "metodo"):
            v = declarada[campo]
            if not isinstance(v, str) or not v.strip():
                raise invalido(f"'zona_inundada.{campo}' tiene que ser texto "
                               "y no puede ir vacio: la inundacion que el "
                               "canal supone se sustenta")
        zona = ZonaInundada(
            tipo=declarada["tipo"],
            cota_agua_msnm=float(declarada["cota_agua_msnm"]),
            documento=declarada["documento"].strip(),
            fecha=declarada["fecha"].strip(),
            metodo=declarada["metodo"].strip())
    rapida = None
    declarada = objeto("rapida", CAMPOS_RAPIDA)
    if declarada is not None:
        if extremo != EXTREMO_CANAL_SALIDA:
            raise invalido("'rapida' solo va en el canal de salida: es como "
                           "entrega a su receptor")
        positivos = ("ancho_m", "talud_HV", "espesor_concreto_m",
                     "profundidad_dentellon_m")
        for campo in positivos:
            if not es_numero(declarada[campo]) or not declarada[campo] > 0:
                raise invalido(f"'rapida.{campo}' tiene que ser un numero "
                               "positivo")
        if not es_numero(declarada["cota_entrega_msnm"]) \
                or not declarada["cota_entrega_msnm"] < z_fin:
            raise invalido("'rapida.cota_entrega_msnm' tiene que ser un "
                           f"numero menor que el fondo del fin del canal "
                           f"({z_fin:g})")
        tramo = pares(declarada["perfil_terreno"], "rapida.perfil_terreno")
        if abs(tramo[0][0]) > TOL_UMBRAL_NORMATIVO:
            raise invalido("'rapida.perfil_terreno' empieza en s = 0, el fin "
                           "del canal")
        receptor = declarada["receptor"]
        if not isinstance(receptor, str) or not receptor.strip():
            raise invalido("'rapida.receptor' tiene que ser texto y no puede "
                           "ir vacio: que cauce recibe el agua y quien lo "
                           "opera")
        rapida = RapidaConBloques(
            cota_entrega_msnm=float(declarada["cota_entrega_msnm"]),
            perfil_terreno=tuple(tramo), receptor=receptor.strip(),
            **{c: float(declarada[c]) for c in positivos})
    return CanalExcavado(
        extremo=extremo, longitud_m=L, ancho_fondo_m=b, talud_HV=z,
        cota_fondo_inicio_msnm=z_ini, cota_fondo_fin_msnm=z_fin,
        perfil_terreno=tuple(puntos), tipo_terreno=tipo,
        regimen_flujo=regimen, material_corte=material,
        revestimiento=revestimiento, cota_agua_fin_msnm=agua,
        fuente=fuente.strip(), bordos=bordos, zona_inundada=zona,
        rapida=rapida)


# ===========================================================================
# Hidraulica del canal
# ===========================================================================

def _seccion(canal: CanalExcavado, n: float) -> SeccionReceptor:
    """La seccion trapecial del canal con su n, para los solvers de M3."""
    profundidad = max(d for _s, d in canal.profundidades())
    return SeccionReceptor(b_m=canal.ancho_fondo_m, z_HV=canal.talud_HV,
                           S=canal.pendiente, n=n,
                           altura_total_m=max(profundidad, canal.ancho_fondo_m,
                                              1.0))  # literal-ok: semilla del corchete de M3, no un valor de proyecto


def _uniforme(canal: CanalExcavado, Q: float, n: float
              ) -> Tuple[float, float, float]:
    """(y_n, A, V) del flujo uniforme con ese n."""
    y = tirante_normal_trapecial(Q=Q, seccion=_seccion(canal, n))
    A = area_trapecial(b=canal.ancho_fondo_m, z=canal.talud_HV, y=y)
    if not A > 0:
        raise LimiteNumericoError(
            "tirante normal del canal", valor=y,
            motivo="el area mojada del tirante normal no es positiva")
    return y, A, Q / A


def _v_admisible_concreto() -> Tuple[float, str]:
    """La velocidad limite del concreto (Tabla Nº 33) con la lectura que
    ya rige la cuneta, y su texto."""
    lectura = ca.valor(CRITERIO_LECTURA_VELOCIDAD)
    v_min, v_max = (CUNETA_VELOCIDAD_LIMITE_T33[FILA_T33_CONCRETO][0],
                    CUNETA_VELOCIDAD_LIMITE_T33[FILA_T33_CONCRETO][-1])
    v = v_min if lectura == LECTURA_V_INFERIOR else v_max
    return v, (f"Tabla Nº 33, fila «{CUNETA_T33_ROTULO[FILA_T33_CONCRETO]}» "
               f"({v_min:.2f} a {v_max:.2f} m/s), extremo que fija "
               f"'{CRITERIO_LECTURA_VELOCIDAD}' [A] = {lectura}")


def disenar_canal(*, canal: CanalExcavado, Q: float, id_punto: str,
                  cota_obra_msnm: float, origen_cota_obra: str = "",
                  tw_obra_msnm: Optional[float] = None,
                  origen_tw: str = "",
                  hw_obra_msnm: Optional[float] = None,
                  origen_hw: str = "") -> ResultadoCanal:
    """
    El canal excavado de un extremo de la obra, calculado y verificado (ver
    el docstring del modulo). `cota_obra_msnm` es el fondo de la boca de la
    obra que el canal toca (cota de entrada de 7.B en el de entrada, cota de
    salida de 7.B en el de salida); `tw_obra_msnm`, solo en el de salida, la
    cota del agua aguas abajo con que la obra se diseño.

    --- aud2 m-04 (H-05 de la auditoria de la memoria, 07/12) ---
    `hw_obra_msnm`, solo en el de entrada, es el nivel que la obra EMBALSA
    en su boca (cota de entrada + HW de M4): el borde libre (*2) se mide
    sobre el mayor del tirante normal y de ese nivel, en cada punto del
    perfil. Hasta aqui solo con y_n.
    """
    if not (math.isfinite(Q) and Q > 0):
        raise DatoInvalidoError("Q", valor=Q, id_punto=id_punto,
                                motivo="el canal se calcula con el caudal de "
                                       "diseño de la obra, que tiene que ser "
                                       "positivo")
    S = canal.pendiente
    pre = PREFIJO_CODIGO[canal.extremo]
    donde = f"canal de {canal.extremo}"
    # --- revestimiento: el terreno primero --------------------------------
    fila_t32 = (FILA_T32_ROCA if canal.material_corte in MATERIALES_EN_ROCA
                else FILA_T32_TERRENO)
    n_t = 1 / CUNETA_STRICKLER_T32[fila_t32]
    y_t, _A_t, V_t = _uniforme(canal, Q, n_t)
    V_adm_t = V_MAX_NO_REVESTIDOS[canal.tipo_terreno][canal.regimen_flujo]
    pide_por_velocidad = V_t > V_adm_t + TOL_UMBRAL_NORMATIVO
    pide_por_pendiente = S > (PENDIENTE_MAX_ZANJA_SIN_RECUBRIMIENTO
                              + TOL_UMBRAL_NORMATIVO)
    if canal.revestimiento is None:
        decidido = True
        revestimiento = (REVESTIMIENTO_CANAL_CONCRETO
                         if pide_por_velocidad or pide_por_pendiente
                         else REVESTIMIENTO_CANAL_NINGUNO)
    else:
        decidido = False
        revestimiento = canal.revestimiento
    if revestimiento == REVESTIMIENTO_CANAL_CONCRETO:
        n = 1 / CUNETA_STRICKLER_T32[FILA_T32_CONCRETO]
        y_n, A, V = _uniforme(canal, Q, n)
        V_adm, texto_v_adm = _v_admisible_concreto()
        cita_v = "MC_HHD.4.1.2.1#T33"
        e = ESPESOR_REVESTIMIENTO_CUNETA_M
    else:
        n, y_n, V = n_t, y_t, V_t
        A = area_trapecial(b=canal.ancho_fondo_m, z=canal.talud_HV, y=y_n)
        V_adm = V_adm_t
        texto_v_adm = (f"Tabla Nº 11, terreno «"
                       f"{TERRENO_T11_ROTULO[canal.tipo_terreno]}», flujo "
                       f"{canal.regimen_flujo}")
        cita_v = "MC_HHD.4.1.1.3.6#T11"
        e = 0.0
    y_c = tirante_critico_trapecial(Q=Q, seccion=_seccion(canal, n))
    T = canal.ancho_fondo_m + 2 * canal.talud_HV * y_n
    Fr = V / math.sqrt(G * A / T)
    profundidades = canal.profundidades()
    h_corte = max(d for _s, d in profundidades) + e
    avisos: List[str] = []
    pasos = (_paso_tirantes(canal, Q=Q, n=n, revestimiento=revestimiento,
                            y_n=y_n, y_c=y_c, A=A, V=V, Fr=Fr,
                            id_punto=id_punto),)
    verificaciones: List[Verificacion] = [
        _verificar_velocidad(
            canal, pre=pre, donde=donde, V=V, V_adm=V_adm,
            texto_v_adm=texto_v_adm, cita_v=cita_v,
            revestimiento=revestimiento, decidido=decidido, V_t=V_t,
            V_adm_t=V_adm_t, pide_por_velocidad=pide_por_velocidad,
            pide_por_pendiente=pide_por_pendiente)]
    v_bl, encajonada = _verificar_borde_libre(canal, pre=pre, donde=donde,
                                              y_n=y_n,
                                              nivel_obra_msnm=hw_obra_msnm,
                                              origen_nivel=origen_hw)
    # El revestimiento sube hasta el borde libre (y_n + BL): es el canal que
    # el borde libre protege; sobre el, el talud queda en el terreno.
    h_rev = (y_n + ca.valor(CRITERIO_BORDE_LIBRE_CANAL)
             if revestimiento == REVESTIMIENTO_CANAL_CONCRETO else None)
    verificaciones.append(v_bl)
    verificaciones.append(_verificar_talud(canal, pre=pre, donde=donde,
                                           h_corte=h_corte,
                                           id_punto=id_punto))
    verificaciones.append(_verificar_empalme(
        canal, pre=pre, donde=donde, cota_obra=cota_obra_msnm,
        origen=origen_cota_obra, id_punto=id_punto))
    if canal.extremo == EXTREMO_CANAL_SALIDA:
        verificaciones.append(_verificar_tw(
            canal, pre=pre, y_n=y_n, y_c=y_c, tw_obra=tw_obra_msnm,
            origen=origen_tw, id_punto=id_punto))
    else:
        verificaciones.append(_verificar_llegada(canal, pre=pre, V=V, Fr=Fr,
                                                 y_n=y_n, y_c=y_c))
        depresion = _depresion_de_la_entrada(canal)
        if depresion > DEPRESION_ENTRADA_USUAL_HEC14_M + TOL_UMBRAL_NORMATIVO:
            avisos.append(
                f"{id_punto}: la entrada queda {depresion:.2f} m bajo el "
                f"terreno en la boca, mas que los "
                f"{DEPRESION_ENTRADA_USUAL_HEC14_M:.2f} m que HEC-14 (num. "
                "2.1.2) tiene por usuales en una entrada deprimida: el canal "
                "de entrada puede degradarse aguas arriba si no es de "
                "material resistente o no se protege")
    # --- aud3 (cierre) --- la rapida con bloques del fin del canal.
    rapida = None
    if canal.rapida is not None:
        rapida = disenar_rapida(canal=canal, Q=Q, y_n=y_n, V=V,
                                id_punto=id_punto)
        pasos += (_paso_rapida(canal, rapida, Q=Q, y_n=y_n, V=V),)
        verificaciones += _verificar_rapida(canal, rapida, pre=pre, Fr=Fr)
        avisos.append(
            f"{id_punto}: el canal entrega con una rapida a "
            f"{rapida.rapida.receptor}: la obra en el cauce la aprueba la "
            "autoridad del agua (Ley 29338, art. 104) antes de construirla")
    # Los avisos de las verificaciones (borde libre, nivel, llegada) los
    # imprime el informe como indicadores (`InformePunto.con_aviso`); aqui
    # solo va lo que no es una verificacion.
    return ResultadoCanal(
        canal=canal, Q=Q, revestimiento=revestimiento,
        revestimiento_decidido=decidido, n=n, y_n=y_n, y_c=y_c, V=V, Fr=Fr,
        V_admisible=V_adm, espesor_revestimiento_m=e,
        altura_corte_max_m=h_corte, longitud_encajonada_m=encajonada,
        altura_revestimiento_m=h_rev, rapida=rapida,
        pasos=pasos, verificaciones=tuple(verificaciones),
        avisos=tuple(avisos))


def _depresion_de_la_entrada(canal: CanalExcavado) -> float:
    """Cuanto queda el fondo de la boca bajo el terreno en la boca, m."""
    s_obra, z_obra = canal.perfil_terreno[-1]
    return z_obra - canal.cota_fondo_en(s_obra)


def _m(simbolo: str, valor: Any, unidad: str, procedencia: str,
       cifras: int = CIFRAS_MAGNITUD) -> Magnitud:
    return Magnitud(simbolo, valor, unidad, procedencia, cifras=cifras)


def _sustitucion_seccion(canal: CanalExcavado) -> Tuple[Magnitud, ...]:
    return (
        _m("b", canal.ancho_fondo_m, "m", "ancho de solera declarado"),
        _m("z", canal.talud_HV, "H:V", "talud declarado"),
        _m("S", canal.pendiente, "m/m",
           f"(fondo de inicio {canal.cota_fondo_inicio_msnm:.3f} - fondo de "
           f"fin {canal.cota_fondo_fin_msnm:.3f}) / L "
           f"{canal.longitud_m:.2f} m", cifras=CIFRAS_FINA))


def _paso_tirantes(canal: CanalExcavado, *, Q: float, n: float,
                   revestimiento: str, y_n: float, y_c: float, A: float,
                   V: float, Fr: float, id_punto: str):
    """Paso 7K.1: tirante normal y critico, velocidad y regimen."""
    regimen = ("SUPERCRITICO (y_n < y_c): canal de pendiente fuerte"
               if y_n < y_c else "subcritico (y_n >= y_c)")
    fila = ("de_concreto" if revestimiento == REVESTIMIENTO_CANAL_CONCRETO
            else ("en_roca" if canal.material_corte in MATERIALES_EN_ROCA
                  else "excavada_en_terreno"))
    return paso(
        "F7K.TIRANTES",
        codigo="7K.1",
        que=f"Canal de {canal.extremo}: tirante normal y critico con el "
            "caudal de diseño de la obra",
        formula="Q = (1/n)·A·Rh^(2/3)·S^(1/2) -> y_n ;  Q^2·T = g·A^3 -> "
                "y_c ;  V = Q/A ;  Fr = V / (g·A/T)^0.5",
        formula_cita_id="MC_HHD.4.1.2.1a#MANNING",
        citas_textuales=("MC_HHD.4.1.2.1a#MANNING", "MC_HHD.4.1.2.1#T32",
                         "HDS5_3ED.A.3.1#CRITICO", "MC_HHD.4.1.1.3.2",
                         "MC_HHD.4.1.2.3"),
        sustitucion=(
            _m("Q", Q, "m3/s", f"caudal de diseño de la obra {id_punto}"),
            *_sustitucion_seccion(canal),
            _m("n", n, "-", f"1/K de la Tabla Nº 32, fila «{fila}» (la "
               "cuneta, por analogia con el canal excavado)",
               cifras=CIFRAS_FINA),
            _m("y_c", y_c, "m", "Q^2·T = g·A^3"),
            _m("A", A, "m2", "area mojada con y_n"),
            _m("V", V, "m/s", "Q / A"),
            _m("Fr", Fr, "-", f"regimen {regimen}")),
        resultado=_m("y_n", y_n, "m", "tirante normal por Manning"),
        veredicto=Veredicto(tipo=TipoDeVeredicto.SIN_VEREDICTO,
                            explicacion=f"calculo: {regimen}"),
        nota_del_proyecto=(
            "La lamina se toma UNIFORME en todo el canal: no se calcula el "
            "remanso. En el canal de entrada la boca embalsa el agua por "
            "encima del tirante normal (la velocidad real es menor que V); "
            "en el de salida el receptor puede levantarla. La fuente del "
            "perfil del terreno y de las cotas: "
            + (canal.fuente or "no declarada")))


def _verificar_velocidad(canal: CanalExcavado, *, pre: str, donde: str,
                         V: float, V_adm: float, texto_v_adm: str,
                         cita_v: str, revestimiento: str, decidido: bool,
                         V_t: float, V_adm_t: float,
                         pide_por_velocidad: bool,
                         pide_por_pendiente: bool) -> Verificacion:
    """*1: la velocidad frente a la admisible del revestimiento que rige, y
    el revestimiento que la pendiente exige (num. 4.1.2.2)."""
    S = canal.pendiente
    sin_recubrimiento_prohibido = (revestimiento == REVESTIMIENTO_CANAL_NINGUNO
                                   and pide_por_pendiente)
    cumple = V <= V_adm + TOL_UMBRAL_NORMATIVO and \
        not sin_recubrimiento_prohibido
    por_que_revestido = []
    if pide_por_velocidad:
        por_que_revestido.append(
            f"en tierra V = {V_t:.2f} m/s supera los {V_adm_t:.2f} m/s de la "
            "Tabla Nº 11 (num. 4.1.2.1 e)")
    if pide_por_pendiente:
        por_que_revestido.append(
            f"S = {S:.2%} supera el "
            f"{PENDIENTE_MAX_ZANJA_SIN_RECUBRIMIENTO:.0%} del num. "
            "4.1.2.2")
    if revestimiento == REVESTIMIENTO_CANAL_CONCRETO:
        origen = ("lo decide el calculo: " + "; ".join(por_que_revestido)
                  if decidido else "declarado por la obra")
    else:
        origen = ("lo decide el calculo: en tierra cumple la Tabla Nº 11 y "
                  "la pendiente no pasa del 2 %" if decidido
                  else "declarado por la obra")
    if sin_recubrimiento_prohibido:
        explicacion = (f"la obra declara el {donde} sin revestir con S = "
                       f"{S:.2%}: el num. 4.1.2.2 pide recubrimiento "
                       "de concreto simple o enrocado sobre el 2 % (por "
                       "analogia de la zanja de coronacion)")
    elif cumple:
        explicacion = (f"V = {V:.2f} m/s no supera la admisible "
                       f"({V_adm:.2f} m/s)")
    else:
        explicacion = (f"V = {V:.2f} m/s supera la admisible ({V_adm:.2f} "
                       "m/s): "
                       + ("revestir el canal de concreto"
                          if revestimiento == REVESTIMIENTO_CANAL_NINGUNO
                          else "ensanchar la solera o bajar la pendiente "
                               "(escalonar el canal)"))
    citas = (cita_v, "MC_HHD.4.1.2.1e", "MC_HHD.4.1.2.2#RECUBRIMIENTO",
             "MC_HHD.4.1.2.1#T32")
    return Verificacion(
        cumple=cumple, numeral=NUMERAL_VELOCIDAD, valor_obtenido=V,
        valor_admisible=V_adm, criterio_aplicado=(
            CRITERIO_LECTURA_VELOCIDAD
            if revestimiento == REVESTIMIENTO_CANAL_CONCRETO else None),
        codigo=f"{pre}1",
        paso=paso(
            "F7K.VELOCIDAD",
            codigo=f"{pre}1",
            que=f"Canal de {canal.extremo}: revestimiento y velocidad frente "
                "a la admisible",
            formula="V <= V_adm ; sin revestir: S <= 2 %",
            citas_textuales=citas,
            sustitucion=(
                _m("revestimiento", revestimiento, "-", origen),
                _m("V", V, "m/s", "paso 7K.1"),
                _m("S", S, "m/m", "pendiente del canal",
                   cifras=CIFRAS_FINA)),
            resultado=_m("V", V, "m/s", "velocidad media con el tirante "
                         "normal"),
            umbral=Umbral(
                descripcion="velocidad maxima admisible: " + texto_v_adm,
                valor=V_adm, unidad="m/s", cita_id=cita_v,
                caracter="EXIGENCIA",
                aplicacion=(
                    "POR ANALOGIA: la Tabla Nº 11 es la de los canales no "
                    "revestidos que el Manual presenta para la salida de la "
                    "alcantarilla, y la Nº 33 y el num. 4.1.2.1 e) los de la "
                    "cuneta revestida; el canal excavado de la obra es un "
                    "canal de esa clase (zanja de drenaje, num. 4.1.2.3)"),
                criterio_aplicado=(
                    CRITERIO_LECTURA_VELOCIDAD
                    if revestimiento == REVESTIMIENTO_CANAL_CONCRETO
                    else None)),
            veredicto=Veredicto(
                tipo=(TipoDeVeredicto.CUMPLE if cumple
                      else TipoDeVeredicto.NO_CUMPLE),
                margen=V_adm - V, unidad="m/s", explicacion=explicacion),
            nota_del_proyecto=(
                "El revestimiento de concreto es el que el num. 4.1.2.1 e) "
                "recomienda para la cuneta (f'c = 175 kg/cm2, 17.2 MPa, y "
                f"{ESPESOR_REVESTIMIENTO_CUNETA_M:.3f} m de espesor); el "
                "canal se calcula con el n del concreto (Tabla Nº 32) y su "
                "velocidad limite (Tabla Nº 33).")))


def _verificar_borde_libre(canal: CanalExcavado, *, pre: str, donde: str,
                           y_n: float,
                           nivel_obra_msnm: Optional[float] = None,
                           origen_nivel: str = ""
                           ) -> Tuple[Verificacion, float]:
    """
    *2: el canal contiene el agua, desde la obra hasta donde nace o entrega.
    La altura que contiene es la del terreno sobre el fondo o, si el canal
    lleva `bordos`, la del bordo donde queda mas alto.

    DOS PREGUNTAS, y no pesan lo mismo (aud3 M-2, 2026-12-09):

      * EL AGUA CABE: la altura no baja del tirante. NO CUMPLE si no cabe. No
        es un borde libre corto: el tirante normal es el de un canal, y sin
        paredes que lo contengan el agua sale al terreno y el nivel aguas
        abajo con que se diseño la obra no existe. Hasta esa fecha salia
        como aviso.
      * EL BORDE LIBRE: la altura no baja del tirante mas el criterio [C]
        'borde_libre_canal_excavado_m'. Si falta, AVISO: el MC-HHD no fija
        borde libre de canal (verificado en sus 225 paginas) y la fuente del
        valor admite menos en terreno plano si la profundidad basta.

    DONDE SE MIRA. El canal de SALIDA lleva el agua hasta su fin: tiene que
    caber en todo el perfil. El de ENTRADA nace en el terreno natural, que es
    por donde el agua le entra: tiene que caber desde la boca hasta el primer
    punto en que el terreno ya no alcanza, y no volver a encajonarse mas alla
    (el agua no sale y vuelve a entrar).

    LA ZONA INUNDADA (solo salida). Donde la cota de agua declarada --el
    embalse de otra obra, un bajo que la crecida llena, con su documento--
    queda sobre el nivel que el canal llevaria solo, el terreno ya esta bajo
    el agua: ese punto esta AHOGADO y no tiene nada que contener. Sale como
    AVISO con el documento, no como cumplimiento, y CS5 exige que el TW de la
    obra no quede bajo esa cota. Un punto que el agua declarada no alcanza se
    juzga igual que sin ella.

    EL NIVEL QUE LA OBRA EMBALSA (aud2 m-04; solo entrada). Con
    `nivel_obra_msnm` (cota de entrada + HW) el tirante de cada punto, para
    el borde libre, es el mayor de y_n y de ese nivel menos el fondo. Que el
    embalse pase del terreno no es que el canal no contenga su caudal: es el
    remanso de la obra, que juzgan V4 y V5.
    """
    BL = ca.valor(CRITERIO_BORDE_LIBRE_CANAL)
    salida = canal.extremo == EXTREMO_CANAL_SALIDA
    orden = sorted(canal.contencion(),
                   key=lambda p: canal.distancia_a_la_obra(p[0]))
    terreno = dict(canal.profundidades())
    zona = canal.zona_inundada

    def _tirante(s: float) -> float:
        if nivel_obra_msnm is None:
            return y_n
        return max(y_n, nivel_obra_msnm - canal.cota_fondo_en(s))

    def _ahogado(s: float) -> bool:
        return zona is not None and zona.cota_agua_msnm >= \
            canal.cota_fondo_en(s) + y_n - TOL_UMBRAL_NORMATIVO

    ahogados = [_ahogado(s) for s, _d in orden]
    caben = [a or d >= y_n - TOL_UMBRAL_NORMATIVO
             for (_s, d), a in zip(orden, ahogados)]
    requeridos = [_tirante(s) + BL for s, _d in orden]
    requerido = requeridos[0]
    embalsada = nivel_obra_msnm is not None and _tirante(orden[0][0]) > y_n
    con_bl = [a or d >= r - TOL_UMBRAL_NORMATIVO
              for (_s, d), r, a in zip(orden, requeridos, ahogados)]

    def _tramo(marcas: List[bool]) -> Tuple[int, bool]:
        """(puntos seguidos desde la obra, si vuelve despues)."""
        n = 0
        while n < len(marcas) and marcas[n]:
            n += 1
        return n, any(marcas[n:])

    k, vuelve = _tramo(con_bl)
    k_cabe, vuelve_cabe = _tramo(caben)
    contiene = (all(caben) if salida else k_cabe > 0 and not vuelve_cabe)
    con_borde_libre = (all(con_bl) if salida else k > 0 and not vuelve)
    # Lo ahogado no lo contiene el terreno: es aviso, no cumplimiento.
    cubre_la_zona = any(
        a and not d >= y_n - TOL_UMBRAL_NORMATIVO
        for (_s, d), a in zip(orden, ahogados))
    encajonada = (canal.distancia_a_la_obra(orden[k - 1][0]) if k > 0
                  else 0.0)
    d_obra = orden[0][1]
    quien = ("el terreno y los bordos" if canal.bordos is not None
             else "el terreno")
    if not contiene:
        s_malo, d_malo = min(
            ((s, d) for (s, d), c in zip(orden, caben) if not c),
            key=lambda p: p[1])
        en_la_boca = k_cabe == 0
        texto = (
            (f"en la boca el canal tiene {d_obra:.3f} m de profundidad y el "
             f"tirante normal es {y_n:.3f} m: el agua sale al terreno desde "
             "la obra" if en_la_boca else
             f"el canal no contiene el tirante normal ({y_n:.3f} m): a "
             f"{canal.distancia_a_la_obra(s_malo):.1f} m de la obra {quien} "
             f"queda a {d_malo:.3f} m sobre el fondo")
            + (" y el TW con que se diseño la obra no se sostiene" if salida
               else "")
            + ". Profundizar o ensanchar el canal, o darle bordos "
            "(`bordos`)")
    elif cubre_la_zona:
        texto = (
            f"el terreno no contiene el tirante normal ({y_n:.3f} m) donde "
            f"el canal ya esta bajo el agua: {zona.tipo.replace('_', ' ')} "
            f"a {zona.cota_agua_msnm:.3f} msnm ({zona.documento}, "
            f"{zona.fecha}; {zona.metodo}). Ahi el canal no lleva flujo "
            "propio que contener")
    elif con_borde_libre:
        texto = (f"{quien} contiene el tirante normal mas el borde libre"
                 + (" en todo el canal" if salida else
                    f" en {encajonada:.2f} m desde la obra; los "
                    f"{canal.longitud_m - encajonada:.2f} m restantes son "
                    "donde el canal nace en el terreno natural"))
    elif k == 0:
        que_pide = ("el nivel que embalsa la obra mas el borde libre"
                    if embalsada else "el tirante normal mas el borde libre")
        texto = (f"el agua cabe en el canal, pero en la boca hay "
                 f"{d_obra:.3f} m de profundidad y {que_pide} pide "
                 f"{requerido:.3f} m")
    else:
        texto = (f"el agua cabe en el canal, y el borde libre se cumple solo "
                 f"en {encajonada:.2f} m desde la obra")
    if contiene and not con_borde_libre:
        texto += (". En terreno plano la fuente del borde libre admite menos "
                  "si la profundidad basta para evacuar el agua (WSDOT 5-5)")
    juzgados = orden if salida else orden[:max(k, 1)]
    margen = min(d - r for (_s, d), r in zip(juzgados, requeridos))
    if not contiene:
        tipo = TipoDeVeredicto.NO_CUMPLE
    elif con_borde_libre and not cubre_la_zona:
        tipo = TipoDeVeredicto.CUMPLE
    else:
        tipo = TipoDeVeredicto.INDICADOR
    sustitucion = [
        _m("y_n", y_n, "m", "paso 7K.1"),
        _m("BL", BL, "m", f"criterio '{CRITERIO_BORDE_LIBRE_CANAL}' [C]"),
        _m("profundidad en la boca", terreno[orden[0][0]], "m",
           "terreno - fondo en el extremo de la obra"),
        _m("altura minima que contiene", min(d for _s, d in orden), "m",
           f"la menor de {quien} sobre el fondo, en todo el canal"),
        _m("tramo con borde libre", encajonada, "m",
           "desde la boca de la obra")]
    if canal.bordos is not None:
        sustitucion.append(
            _m("bordo", canal.bordos.altura_sobre_fondo_m, "m",
               "coronacion de los bordos sobre el fondo, declarada"))
    if zona is not None:
        sustitucion.append(
            _m("agua de la zona", zona.cota_agua_msnm, "msnm",
               f"{zona.tipo.replace('_', ' ')}: {zona.documento}, "
               f"{zona.fecha}; {zona.metodo}"))
    if nivel_obra_msnm is not None:
        sustitucion.append(
            _m("nivel_obra", nivel_obra_msnm, "msnm",
               origen_nivel or "nivel que la obra embalsa en su boca: cota "
               "de entrada + HW"))
    return Verificacion(
        cumple=contiene, numeral=NUMERAL_BORDE_LIBRE, valor_obtenido=d_obra,
        valor_admisible=requerido,
        criterio_aplicado=CRITERIO_BORDE_LIBRE_CANAL, codigo=f"{pre}2",
        paso=paso(
            "F7K.BORDE_LIBRE",
            codigo=f"{pre}2",
            que=f"Canal de {canal.extremo}: el canal contiene el tirante "
                "normal y el borde libre",
            formula=("altura(s) >= y_n (exigencia) ;  altura(s) >= max(y_n, "
                     "nivel_obra - fondo(s)) + BL (aviso) ;  altura(s) = "
                     "max(terreno(s) - fondo(s), bordo)"
                     if nivel_obra_msnm is not None else
                     "altura(s) >= y_n (exigencia) ;  altura(s) >= y_n + BL "
                     "(aviso) ;  altura(s) = max(terreno(s) - fondo(s), "
                     "bordo)"),
            citas_textuales=("WSDOT_HM.5-5#BORDE_LIBRE",
                             "MC_HHD.4.1.1.4.1e#RANGO"),
            sustitucion=tuple(sustitucion),
            resultado=_m("max(y_n, nivel_obra - fondo) + BL"
                         if nivel_obra_msnm is not None else "y_n + BL",
                         requerido, "m", "altura que pide el canal en la "
                         "boca, con el borde libre"),
            umbral=Umbral(
                descripcion="borde libre de una zanja de drenaje (0.5 ft "
                            "sobre el nivel de diseño)",
                valor=BL, unidad="m", cita_id="WSDOT_HM.5-5#BORDE_LIBRE",
                caracter="EXIGENCIA",
                aplicacion=("[C]: el MC-HHD no fija borde libre de canal "
                            "(sus dos apartados son de la alcantarilla y "
                            "del baden); se toma el de la zanja al pie de "
                            "la via de WSDOT. El borde libre AVISA; que el "
                            "agua no quepa en el canal NO CUMPLE, porque es "
                            "la condicion del tirante normal y del TW con "
                            "que se diseño la obra"),
                criterio_aplicado=CRITERIO_BORDE_LIBRE_CANAL),
            veredicto=Veredicto(tipo=tipo, margen=margen, unidad="m",
                                explicacion=texto))), encajonada


def _verificar_talud(canal: CanalExcavado, *, pre: str, donde: str,
                     h_corte: float, id_punto: str) -> Verificacion:
    """*3: el talud frente al referencial de corte (DG-2018, Tabla
    304.10), con la mayor altura de corte del canal."""
    filas = TALUD_CORTE_REFERENCIAL_DG2018[canal.material_corte]
    alturas = tuple(h for h, _z in filas)
    fila = next((z for h, z in filas if h is None or h_corte < h), None)
    rango = next((f"altura < {h:g} m" for h, _z in filas
                  if h is not None and h_corte < h), "la ultima fila")
    if fila is None:
        raise MetodoNoEvaluableError(
            f"talud del {donde}", id_punto=id_punto,
            procedimiento="el estudio de estabilidad del talud (o las "
                          "banquetas) que la Tabla 304.10 pide en esa fila",
            motivo=f"la Tabla 304.10 del DG-2018 marca con «*» "
                   f"('{canal.material_corte}', corte de {h_corte:.2f} m, "
                   f"filas hasta {alturas}): requerimiento de banquetas y/o "
                   "estudio de estabilidad")
    lectura = ca.valor(CRITERIO_LECTURA_TALUD)
    z_min = max(fila) if lectura == LECTURA_TALUD_TENDIDO else min(fila)
    cumple = canal.talud_HV >= z_min - TOL_UMBRAL_NORMATIVO
    return Verificacion(
        cumple=cumple, numeral=NUMERAL_TALUD, valor_obtenido=canal.talud_HV,
        valor_admisible=z_min, criterio_aplicado=CRITERIO_LECTURA_TALUD,
        codigo=f"{pre}3",
        paso=paso(
            "F7K.TALUD",
            codigo=f"{pre}3",
            que=f"Canal de {canal.extremo}: talud de corte frente al "
                "referencial",
            formula="z >= z_ref(material, altura de corte)",
            citas_textuales=("DG2018.304.10#T304_10", "DG2018.304.10"),
            sustitucion=(
                _m("z", canal.talud_HV, "H:V", "talud declarado"),
                _m("h", h_corte, "m", "mayor profundidad del corte (con el "
                   "revestimiento)"),
                _m("material", canal.material_corte, "-",
                   "columna de la Tabla 304.10 declarada por la obra"),
                _m("intervalo", f"{min(fila):.3f} a {max(fila):.3f}", "H:V",
                   f"fila {rango}")),
            resultado=_m("z", canal.talud_HV, "H:V", "talud del canal"),
            umbral=Umbral(
                descripcion=f"talud de corte referencial, {rango} (extremo "
                            f"'{lectura}')",
                valor=z_min, unidad="H:V", cita_id="DG2018.304.10#T304_10",
                caracter="DEFINICION",
                aplicacion=("POR ANALOGIA: la tabla es de los cortes de la "
                            "carretera; el canal excavado es un corte. El "
                            "DG-2018 subordina el talud al estudio de "
                            "suelos: esta comprobacion no reemplaza un "
                            "analisis de estabilidad"),
                criterio_aplicado=CRITERIO_LECTURA_TALUD),
            veredicto=Veredicto(
                tipo=(TipoDeVeredicto.CUMPLE if cumple
                      else TipoDeVeredicto.NO_CUMPLE),
                margen=canal.talud_HV - z_min, unidad="H:V",
                explicacion=(f"talud {canal.talud_HV:g} H:V "
                             + ("no mas empinado que" if cumple
                                else "mas empinado que")
                             + f" el referencial {z_min:.3f} H:V"))))


def _verificar_empalme(canal: CanalExcavado, *, pre: str, donde: str,
                       cota_obra: float, origen: str,
                       id_punto: str) -> Verificacion:
    """*4: el fondo del canal en la boca frente a la cota de la obra."""
    tol = ca.valor(CRITERIO_DESAJUSTE_EMPALME)
    if not (math.isfinite(tol) and tol > 0):
        raise DatoInvalidoError(CRITERIO_DESAJUSTE_EMPALME, valor=tol,
                                id_punto=id_punto,
                                motivo="la tolerancia del empalme tiene que "
                                       "ser positiva")
    z = canal.cota_fondo_en_la_obra
    desajuste = z - cota_obra
    cumple = abs(desajuste) <= tol + TOL_UMBRAL_NORMATIVO
    boca = ("fin del canal = boca de entrada"
            if canal.extremo == EXTREMO_CANAL_ENTRADA
            else "inicio del canal = boca de salida")
    return Verificacion(
        cumple=cumple, numeral=NUMERAL_EMPALME, valor_obtenido=desajuste,
        valor_admisible=tol, criterio_aplicado=CRITERIO_DESAJUSTE_EMPALME,
        codigo=f"{pre}4",
        paso=paso(
            "F7K.EMPALME",
            codigo=f"{pre}4",
            que=f"Canal de {canal.extremo}: su fondo en la boca frente a la "
                "cota de la obra",
            formula="| fondo del canal en la boca - cota de la obra | <= "
                    "desajuste",
            citas_textuales=("EG2013.503.11g#COTAS", "MC_HHD.4.1.1.3.2"),
            sustitucion=(
                _m("fondo del canal", z, "msnm", f"{boca}, declarado"),
                _m("cota de la obra", cota_obra, "msnm", origen or "7.B")),
            resultado=_m("desajuste", desajuste, "m",
                         "positivo: el canal queda sobre la boca"),
            umbral=Umbral(
                descripcion="desajuste admisible del empalme, en valor "
                            "absoluto",
                valor=tol, unidad="m", cita_id="EG2013.503.11g#COTAS",
                caracter="EXIGENCIA",
                aplicacion=(f"[A] '{CRITERIO_DESAJUSTE_EMPALME}', la misma "
                            "tolerancia del empalme de VC2: el canal y la "
                            "obra no pueden contradecirse en la boca"),
                criterio_aplicado=CRITERIO_DESAJUSTE_EMPALME),
            veredicto=Veredicto(
                tipo=(TipoDeVeredicto.CUMPLE if cumple
                      else TipoDeVeredicto.NO_CUMPLE),
                margen=tol - abs(desajuste), unidad="m",
                explicacion=(f"el {donde} empalma con la obra"
                             if cumple else
                             f"el {donde} no empalma con la obra: su fondo "
                             f"en la boca es {z:.3f} y la obra esta a "
                             f"{cota_obra:.3f} msnm ({origen or '7.B'}); "
                             "declarar el canal con la cota de la obra o "
                             "cambiar la obra"))))


def _verificar_tw(canal: CanalExcavado, *, pre: str, y_n: float, y_c: float,
                  tw_obra: Optional[float], origen: str,
                  id_punto: str) -> Verificacion:
    """
    CS5: el nivel aguas abajo que el canal de salida impone a la obra. En
    la boca de salida el agua no puede quedar bajo z + max(y_n, y_c) del
    canal (con flujo uniforme, o critico si el canal es de pendiente
    fuerte), ni bajo el nivel del receptor donde entrega si el canal es
    subcritico (la lamina baja en el sentido del agua). Si el TW con que se
    diseño la obra queda por debajo, el control de salida se calculo con
    menos agua de la que habra: NO CUMPLE. Si queda por encima, es del lado
    seguro para la carga a la entrada y no para la velocidad de salida: AVISO.
    """
    if tw_obra is None:
        raise DatoInvalidoError(
            "TW de la obra", valor=None, id_punto=id_punto,
            motivo="el canal de salida se contrasta con la cota del agua "
                   "aguas abajo con que se diseño la obra, y la obra no la "
                   "tiene")
    z0 = canal.cota_fondo_inicio_msnm
    nivel = z0 + max(y_n, y_c)
    via = ("z + y_n (canal subcritico)" if y_n >= y_c
           else "z + y_c (canal de pendiente fuerte: critico en el inicio)")
    receptor = canal.nivel_del_receptor_msnm
    if receptor is not None and y_n >= y_c and receptor > nivel:
        nivel, via = receptor, ("nivel del receptor donde entrega el canal "
                                "(la lamina de un canal subcritico baja en "
                                "el sentido del agua)")
    tol = ca.valor(CRITERIO_DESAJUSTE_EMPALME)
    diferencia = tw_obra - nivel
    cumple = diferencia >= -tol - TOL_UMBRAL_NORMATIVO
    holgado = diferencia > tol + TOL_UMBRAL_NORMATIVO
    if not cumple:
        tipo, texto = TipoDeVeredicto.NO_CUMPLE, (
            f"el TW de la obra ({tw_obra:.3f}) queda {-diferencia:.3f} m "
            f"bajo el nivel que impone el canal ({nivel:.3f}): el control "
            "de salida se calculo con menos agua; declarar el TW con el "
            "canal")
    elif holgado:
        tipo, texto = TipoDeVeredicto.INDICADOR, (
            f"el TW de la obra ({tw_obra:.3f}) queda {diferencia:.3f} m "
            f"sobre el nivel del canal ({nivel:.3f}): del lado seguro para "
            "la carga a la entrada, no para la velocidad de salida ni la "
            "proteccion")
    else:
        tipo, texto = TipoDeVeredicto.CUMPLE, (
            f"el TW de la obra ({tw_obra:.3f}) coincide con el nivel del "
            f"canal ({nivel:.3f})")
    return Verificacion(
        cumple=cumple, numeral=NUMERAL_TW_CANAL, valor_obtenido=tw_obra,
        valor_admisible=nivel, criterio_aplicado=CRITERIO_DESAJUSTE_EMPALME,
        codigo=f"{pre}5",
        paso=paso(
            "F7K.NIVEL_SALIDA",
            codigo=f"{pre}5",
            que="Canal de salida: el nivel aguas abajo que impone a la obra",
            formula="TW de la obra >= max(z + max(y_n, y_c), nivel del "
                    "receptor) - desajuste",
            citas_textuales=("EG2013.503.11g#COTAS", "MC_HHD.4.1.1.3.2"),
            sustitucion=(
                _m("z", z0, "msnm", "fondo del canal en la boca de salida"),
                _m("y_n", y_n, "m", "paso 7K.1"),
                _m("y_c", y_c, "m", "paso 7K.1"),
                _m("TW de la obra", tw_obra, "msnm", origen or "TW de la "
                   "obra")),
            resultado=_m("nivel del canal", nivel, "msnm", via),
            umbral=Umbral(
                descripcion="el TW de la obra no queda bajo el nivel del "
                            "canal, con la tolerancia del empalme",
                valor=nivel, unidad="msnm", cita_id="EG2013.503.11g#COTAS",
                caracter="EXIGENCIA",
                aplicacion=("la tolerancia es la del empalme "
                            f"('{CRITERIO_DESAJUSTE_EMPALME}' [A]); el "
                            "nivel, el del flujo uniforme del canal"),
                criterio_aplicado=CRITERIO_DESAJUSTE_EMPALME),
            veredicto=Veredicto(tipo=tipo, margen=diferencia + tol,
                                unidad="m", explicacion=texto)))


def _verificar_llegada(canal: CanalExcavado, *, pre: str, V: float,
                       Fr: float, y_n: float, y_c: float) -> Verificacion:
    """
    CE5: el regimen con que el canal de entrada lleva el agua a la boca. Las
    cartas de control de entrada suponen el agua embalsada en la boca (HEC-14
    2.1.1: el agua «normally pond[s]» y la velocidad crece solo en una altura
    del conducto). Un canal de pendiente fuerte llega en regimen
    SUPERCRITICO: el embalse se forma con un resalto dentro del canal y el
    canal se protege hasta la boca. AVISO: no detiene nada.
    """
    supercritico = y_n < y_c
    texto = (f"el canal llega a la boca en regimen supercritico (Fr = "
             f"{Fr:.2f}, V = {V:.2f} m/s): el embalse de la entrada se "
             "forma con un resalto dentro del canal, que tiene que ir "
             "protegido hasta la boca" if supercritico else
             f"el canal llega a la boca en regimen subcritico (Fr = "
             f"{Fr:.2f}): el agua se embalsa sin resalto")
    return Verificacion(
        cumple=True, numeral=NUMERAL_LLEGADA, valor_obtenido=Fr,
        valor_admisible=FROUDE_CRITICO, criterio_aplicado=None,
        codigo=f"{pre}5",
        paso=paso(
            "F7K.LLEGADA",
            codigo=f"{pre}5",
            que="Canal de entrada: regimen con que el agua llega a la boca",
            formula="Fr = V / (g·A/T)^0.5 ; subcritico si y_n >= y_c",
            citas_textuales=("HEC14.2.1.1#APROXIMACION",
                             "HDS5_3ED.A.3.1#CRITICO"),
            sustitucion=(_m("y_n", y_n, "m", "paso 7K.1"),
                         _m("y_c", y_c, "m", "paso 7K.1"),
                         _m("V", V, "m/s", "paso 7K.1")),
            resultado=_m("Fr", Fr, "-", "con el tirante normal"),
            umbral=Umbral(
                descripcion="regimen critico (Fr = 1)",
                valor=FROUDE_CRITICO, unidad="-",
                cita_id="HDS5_3ED.A.3.1#CRITICO",
                caracter="DEFINICION",
                aplicacion=("define el regimen; el aviso es del proyecto, "
                            "sobre HEC-14 2.1.1")),
            veredicto=Veredicto(
                tipo=(TipoDeVeredicto.INDICADOR if supercritico
                      else TipoDeVeredicto.CUMPLE),
                margen=FROUDE_CRITICO - Fr, unidad="-",
                explicacion=texto)))


# ===========================================================================
# --- aud3 (cierre, 2026-12-09) --- La rapida con bloques del fin del canal
# ===========================================================================

def disenar_rapida(*, canal: CanalExcavado, Q: float, y_n: float, V: float,
                   id_punto: str) -> ResultadoRapida:
    """
    La rapida con bloques (USBR Tipo IX, HEC-14 num. 7.3) con que el canal de
    salida baja a su receptor. `y_n` y `V` son los del flujo uniforme del
    canal.

        q  = Q/B;   y_c = (q²/g)^(1/3);   V_c = (q·g)^(1/3)
        cresta = fondo + E_canal - 1.5·y_c - 0.5·(V_c² - V²)/2g
        H  = 0.8·y_c al centimetro superior, sin pasar de 0.9·y_c
        w  = B/n con el menor n que deja w <= 1.5·H, sin bajar de H
        filas cada 0.89·H de desnivel, hasta que la ultima quede bajo la
        entrega y no menos de cuatro; la losa sigue un espaciamiento mas
        V al pie = V_c/3

    La cresta sale del balance de energia con el flujo critico sobre ella
    (USBR 6-3 (c)(1)): es la que conserva el tirante normal en el canal. Si
    queda sobre el fondo es un umbral; si queda debajo, la embocadura va
    rehundida. Los limites de HEC-14 los juzga `_verificar_rapida`.
    """
    r = canal.rapida
    if r is None:
        raise DatoInvalidoError(
            "rapida", valor=None, id_punto=id_punto,
            motivo="el canal no declara la rapida con bloques")
    B, z = r.ancho_m, r.talud_HV
    q = Q / B
    y_c = math.cbrt(q * q / G)
    V_c = math.cbrt(q * G)
    hv, hv_c = V ** 2 / (2 * G), V_c ** 2 / (2 * G)
    perdida = USBR_RAPIDA_PERDIDA_ENTRADA * max(hv_c - hv, 0.0)
    cresta = canal.cota_fondo_fin_msnm + (y_n + hv) - (y_c + hv_c) - perdida
    if not cresta > r.cota_entrega_msnm:
        raise DatoInvalidoError(
            "rapida.ancho_m", valor=B, id_punto=id_punto,
            motivo=f"con ese ancho la cresta ({cresta:.3f}) queda bajo la "
                   f"entrega ({r.cota_entrega_msnm:.3f}): no hay desnivel "
                   "que bajar")
    minimo, maximo = HEC14_RAPIDA_BLOQUE_EN_YC
    H = min(math.ceil(minimo * y_c / REDONDEO_BLOQUE_M - TOL_UMBRAL_NORMATIVO)
            * REDONDEO_BLOQUE_M, maximo * y_c)
    w = max(H, B / math.ceil(B / (HEC14_RAPIDA_BLOQUE_ANCHO_MAX_EN_H * H)
                             - TOL_UMBRAL_NORMATIVO))
    sobre_la_losa = math.sqrt(1 + z ** 2)     # m de losa por m de desnivel
    h_fila = HEC14_RAPIDA_DESNIVEL_ENTRE_FILAS_EN_H * H
    primera = min(h_fila, USBR_RAPIDA_PRIMERA_FILA_MAX_M)
    desnivel = cresta - r.cota_entrega_msnm
    # El tope del bloque, normal a la losa, sube H·cos(θ) = H·z/√(1+z²).
    n_filas = max(HEC14_RAPIDA_FILAS_MIN, 1 + math.ceil(
        (desnivel + H * z / sobre_la_losa - primera) / h_fila
        - TOL_UMBRAL_NORMATIVO))
    caida = primera + n_filas * h_fila
    planta = caida * z
    s_fin = r.perfil_terreno[-1][0]
    if planta > s_fin + TOL_UMBRAL_NORMATIVO:
        raise DatoInvalidoError(
            "rapida.perfil_terreno", valor=s_fin, id_punto=id_punto,
            motivo=f"la rapida mide {planta:.2f} m en planta y el perfil "
                   f"del terreno llega a {s_fin:.2f} m: hace falta hasta el "
                   "pie")
    muro = HEC14_RAPIDA_MURO_EN_H * H
    d_min, d_max = HEC14_RAPIDA_PIEDRA_M
    return ResultadoRapida(
        rapida=r, q=q, y_c=y_c, V_c=V_c,
        V_pie=HEC14_RAPIDA_V_PIE_EN_VC * V_c,
        cota_cresta_msnm=cresta, altura_bloque_m=H, ancho_bloque_m=w,
        tope_bloque_m=max(HEC14_RAPIDA_BLOQUE_TOPE_EN_H * H,
                          HEC14_RAPIDA_BLOQUE_TOPE_MIN_M),
        n_filas=n_filas, separacion_filas_m=h_fila * sobre_la_losa,
        cota_pie_msnm=cresta - caida,
        longitud_embocadura_m=USBR_RAPIDA_EMBOCADURA_EN_D1 * y_n,
        longitud_losa_m=caida * sobre_la_losa, longitud_planta_m=planta,
        altura_muro_m=muro,
        altura_muro_embocadura_m=(y_n + max(
            0.0, canal.cota_fondo_fin_msnm - cresta)
            + ca.valor(CRITERIO_BORDE_LIBRE_CANAL)),
        espesor_enrocado_m=(max(d_max, HEC11_ENROCADO_ESPESOR_MIN_M)
                            * HEC11_ENROCADO_FACTOR_BAJO_AGUA),
        area_enrocado_m2=2 * muro * (caida * sobre_la_losa + muro))


def _paso_rapida(canal: CanalExcavado, rr: ResultadoRapida, *, Q: float,
                 y_n: float, V: float):
    """Paso 7K.2: la rapida con bloques, dimensionada."""
    r = rr.rapida
    umbral = rr.cota_cresta_msnm - canal.cota_fondo_fin_msnm
    return paso(
        "F7K.RAPIDA",
        codigo="7K.2",
        que="Canal de salida: la rapida con bloques con que entrega a "
            + r.receptor,
        formula="q = Q/B;  y_c = (q²/g)^(1/3);  cresta = fondo + (y_n + "
                "V²/2g) - 1.5·y_c - 0.5·Δhv;  H = 0.8·y_c;  filas cada "
                "0.89·H hasta bajo la entrega",
        formula_cita_id="HEC14.7.3#BLOQUES",
        citas_textuales=("HEC14.7.3#BLOQUES", "HEC14.7.3#FILAS",
                         "USBR_DSCS.6-3c#UMBRAL", "LEY_29338.104"),
        sustitucion=(
            _m("Q", Q, "m3/s", "caudal de diseño de la obra"),
            _m("B", r.ancho_m, "m", "ancho declarado"),
            _m("q", rr.q, "m2/s", "Q / B"),
            _m("y_c", rr.y_c, "m", "tirante critico en la cresta"),
            _m("y_n", y_n, "m", "tirante normal del canal, paso 7K.1"),
            _m("V", V, "m/s", "velocidad en el canal, paso 7K.1"),
            _m("cresta", rr.cota_cresta_msnm, "msnm",
               f"{abs(umbral):.3f} m "
               + ("sobre el fondo del canal: umbral" if umbral > 0 else
                  "bajo el fondo del canal: embocadura rehundida")
               + "; conserva el tirante normal aguas arriba"),
            _m("entrega", r.cota_entrega_msnm, "msnm", "declarada"),
            _m("H", rr.altura_bloque_m, "m", "alto del bloque"),
            _m("w", rr.ancho_bloque_m, "m", "ancho del bloque y del hueco, "
               "alternados entre filas"),
            _m("filas", rr.n_filas, "", f"cada {rr.separacion_filas_m:.3f} m "
               "sobre la losa; la ultima, bajo la entrega")),
        resultado=_m(
            "L_losa", rr.longitud_losa_m, "m",
            f"losa a {r.talud_HV:g}H:1V ({rr.longitud_planta_m:.2f} m en "
            f"planta), pie en {rr.cota_pie_msnm:.3f} msnm; muros de "
            f"{rr.altura_muro_m:.2f} m normales a la losa; embocadura de "
            f"{rr.longitud_embocadura_m:.2f} m con muros de "
            f"{rr.altura_muro_embocadura_m:.2f} m"),
        veredicto=Veredicto(
            tipo=TipoDeVeredicto.SIN_VEREDICTO,
            explicacion="dimensionamiento; lo juzgan CS6 y CS7"),
        nota_del_proyecto=(
            "La rapida es de HEC-14 y del USBR; el espesor del concreto y los "
            "dentellones los declara el proyecto. El pie se ajusta en el "
            "replanteo al lecho que se mida: la longitud crece con el "
            "desnivel y la velocidad de salida no cambia."))


def _verificar_rapida(canal: CanalExcavado, rr: ResultadoRapida, *, pre: str,
                      Fr: float) -> List[Verificacion]:
    """CS6, los limites de HEC-14 num. 7.3, y CS7, la velocidad al pie frente
    a la admisible del terreno del receptor (Tabla Nº 11)."""
    r = rr.rapida
    S = 1 / r.talud_HV
    motivos = []
    if not (HEC14_RAPIDA_PENDIENTE_MIN - TOL_UMBRAL_NORMATIVO <= S
            <= HEC14_RAPIDA_PENDIENTE_MAX + TOL_UMBRAL_NORMATIVO):
        motivos.append(
            f"pendiente de {S:.0%}, fuera de {HEC14_RAPIDA_PENDIENTE_MIN:.0%} "
            f"a {HEC14_RAPIDA_PENDIENTE_MAX:.0%}")
    if rr.q > HEC14_RAPIDA_Q_UNITARIO_MAX + TOL_UMBRAL_NORMATIVO:
        motivos.append(f"q = {rr.q:.2f} m2/s, mas de "
                       f"{HEC14_RAPIDA_Q_UNITARIO_MAX:g}")
    if not Fr < FROUDE_CRITICO - TOL_UMBRAL_NORMATIVO:
        motivos.append(f"el canal llega con Fr = {Fr:.2f}, no menor que 1")
    B_min = (1 + 2 * HEC14_RAPIDA_BLOQUE_PARCIAL_MIN_EN_H) * rr.altura_bloque_m
    if r.ancho_m < B_min - TOL_UMBRAL_NORMATIVO:
        motivos.append(
            f"en {r.ancho_m:.2f} m no cabe un bloque con sus dos huecos "
            f"({B_min:.2f} m): ensanchar la rapida")
    limites = Verificacion(
        cumple=not motivos, numeral=NUMERAL_RAPIDA, valor_obtenido=S,
        valor_admisible=HEC14_RAPIDA_PENDIENTE_MAX, criterio_aplicado=None,
        codigo=f"{pre}6",
        paso=paso(
            "F7K.RAPIDA",
            codigo=f"{pre}6",
            que="Rapida con bloques: los limites de HEC-14",
            formula="0.25 <= S <= 0.50;  q <= 5.6 m2/s;  Fr < 1 en el canal;"
                    "  B >= 5/3·H",
            citas_textuales=("HEC14.7.3#LIMITES", "HEC14.7.3#BLOQUES"),
            sustitucion=(
                _m("q", rr.q, "m2/s", "paso 7K.2"),
                _m("Fr", Fr, "-", "canal de llegada, paso 7K.1"),
                _m("B", r.ancho_m, "m", "declarado"),
                _m("H", rr.altura_bloque_m, "m", "paso 7K.2")),
            resultado=_m("S", S, "m/m", "pendiente de la losa"),
            umbral=Umbral(
                descripcion="pendiente maxima de la rapida (la minima, 0.25)",
                valor=HEC14_RAPIDA_PENDIENTE_MAX, unidad="m/m",
                cita_id="HEC14.7.3#LIMITES", caracter="APROXIMACION",
                aplicacion="el ambito en que se ensayo la pieza"),
            veredicto=Veredicto(
                tipo=(TipoDeVeredicto.NO_CUMPLE if motivos
                      else TipoDeVeredicto.CUMPLE),
                margen=min(HEC14_RAPIDA_PENDIENTE_MAX - S,
                           S - HEC14_RAPIDA_PENDIENTE_MIN),
                unidad="m/m",
                explicacion="; ".join(motivos) or (
                    f"pendiente de {S:.0%}, q = {rr.q:.2f} m2/s y canal "
                    f"subcritico (Fr = {Fr:.2f})"))))
    V_adm = V_MAX_NO_REVESTIDOS[canal.tipo_terreno][canal.regimen_flujo]
    cumple = rr.V_pie <= V_adm + TOL_UMBRAL_NORMATIVO
    velocidad = Verificacion(
        cumple=cumple, numeral=NUMERAL_RAPIDA_V, valor_obtenido=rr.V_pie,
        valor_admisible=V_adm, criterio_aplicado=None, codigo=f"{pre}7",
        paso=paso(
            "F7K.RAPIDA",
            codigo=f"{pre}7",
            que="Rapida con bloques: velocidad con que entrega al receptor",
            formula="V_pie = V_c/3 <= V_adm;  V_c = (q·g)^(1/3)",
            formula_cita_id="HEC14.7.3#VELOCIDAD",
            citas_textuales=("HEC14.7.3#VELOCIDAD",
                             "MC_HHD.4.1.1.3.6#T11"),
            sustitucion=(_m("q", rr.q, "m2/s", "paso 7K.2"),
                         _m("V_c", rr.V_c, "m/s", "velocidad critica")),
            resultado=_m("V_pie", rr.V_pie, "m/s", "al pie de la rapida, la "
                         "mayor que HEC-14 espera"),
            umbral=Umbral(
                descripcion="velocidad maxima admisible: Tabla Nº 11, "
                            f"terreno «"
                            f"{TERRENO_T11_ROTULO[canal.tipo_terreno]}», "
                            f"flujo {canal.regimen_flujo}",
                valor=V_adm, unidad="m/s", cita_id="MC_HHD.4.1.1.3.6#T11",
                caracter="EXIGENCIA",
                aplicacion=("el receptor se excava en el mismo terreno que "
                            "el canal (su calicata); con agua en el receptor "
                            "la velocidad baja")),
            veredicto=Veredicto(
                tipo=(TipoDeVeredicto.CUMPLE if cumple
                      else TipoDeVeredicto.NO_CUMPLE),
                margen=V_adm - rr.V_pie, unidad="m/s",
                explicacion=(
                    f"V = {rr.V_pie:.2f} m/s "
                    + ("no supera" if cumple else "supera")
                    + f" la admisible ({V_adm:.2f} m/s)"
                    + ("" if cumple else ": ensanchar la rapida")))))
    return [limites, velocidad]
