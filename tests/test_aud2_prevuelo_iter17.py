# -*- coding: utf-8 -*-
"""
--- aud2 (pre-vuelo de iter17) --- Tres arreglos que salieron del pre-vuelo de
las entradas de iter17 (`iter17_entradas_preparadas/LEEME.md`, «Campos
pendientes de la app», puntos 3, 4 y 6):

  1. El pre-vuelo marcaba `Q_evento_extremo_m3s · DETIENE` en las 21 obras A,
     aunque la corrida lo calcula con la Fase 1-bis
     (`servicio._caudal_del_evento_extremo`) y la iter16 dio V8 [OK]. Ahora
     el pre-vuelo y la corrida leen el MISMO predicado
     (`servicio.caudal_extremo_calculable`): con la cuenca de la obra, su
     estacion y 'TR_evento_extremo' declarado, el dato espera a la
     hidrologia; si la Fase 1-bis se detendria antes, DETIENE con el motivo.
  2. La memoria imprimia «PENDIENTE» en el renglon «Fuente» de un criterio
     que la sesion declaro con procedencia y fecha. Ahora imprime el
     documento y la fecha de la procedencia, y lo que la ficha pide aparte.
  3. Toda `cota_fondo_entrada` del CSV salia rotulada MEDIDA. El punto
     declara ahora su origen (`origen_cota_fondo_entrada_del_punto`: medida
     o de proyecto, con su fuente) y el rotulo dice la verdad.

Datos de prueba: el CSV de ejemplo, las entradas ampliadas de la linea base
y las cuencas y la serie SINTETICAS de `tests/fixtures/hidrologia/`.
"""

from __future__ import annotations

import ast
import inspect
import json
import textwrap
from dataclasses import replace

import pytest

import cli
from src import anticipo as antc
from src import criterios_adoptados as ca
from src import declaracion as dec
from src import servicio
from src.modelos import (DatoInvalidoError, Familia, OpcionesDeObra,
                         OrigenDeCotaDeEntrada, ORIGEN_COTA_DE_PROYECTO,
                         ORIGEN_COTA_MEDIDA)
from src.modulos import M0_carga as m0
from src.modulos import M5_verificaciones as M5
from src.modulos import M11_reporte as M11
from tests.apoyo.aproximacion import REL_TRANSPORTE
from tests.apoyo.criterios import declarados
from tests.test_ve4b_prevuelo_hidrologia import (AMPLIADAS, CSV_EJEMPLO, FEN,
                                                 _externos, _hidro, _puntos)

Q_EXTREMO = servicio.CLAVE_Q_EVENTO_EXTREMO
TR_EXTREMO = M5.CRITERIO_EVENTO_EXTREMO
TR_DE_PRUEBA = 100.0          # años: un periodo de retorno cualquiera
OBRA = "A-01"


# ===========================================================================
# 1 - El caudal del evento extremo que la corrida calcula no DETIENE
# ===========================================================================

def _q_extremo(estimado, id_punto=OBRA):
    filas = [e for e in estimado if e.id_punto == id_punto
             and e.dato == Q_EXTREMO]
    assert len(filas) == 1, filas
    return filas[0]


def _estimar(ruta, hidrologia):
    return antc.datos_faltantes_por_punto(
        ruta, _externos(), cli.ALCANCE_EXPEDIENTE,
        ids_con_caudal_calculable=servicio.ids_con_caudal_calculable(hidrologia),
        hidrologia=hidrologia)


def test_1_con_la_hidrologia_el_caudal_extremo_espera_y_no_detiene(tmp_path):
    ruta = _puntos(tmp_path)
    h = _hidro()
    with declarados({TR_EXTREMO: TR_DE_PRUEBA, FEN: "serie_completa"}):
        assert servicio.caudal_extremo_calculable(h, OBRA, Familia.A)
        e = _q_extremo(_estimar(ruta, h))
        assert not e.detiene
        assert e.etapa == antc.ETAPA_DEPENDE_DE_LA_HIDROLOGIA
        assert antc.DETALLE_Q_EXTREMO_CALCULADO in e.de_donde
        # Sin la hidrologia, el dato falta de verdad y detiene, como antes.
        sin = antc.datos_faltantes_por_punto(ruta, _externos(),
                                            cli.ALCANCE_EXPEDIENTE)
        assert _q_extremo(sin).detiene
        assert not servicio.caudal_extremo_calculable(None, OBRA, Familia.A)


def test_1_si_la_fase_1_bis_se_detendria_el_caudal_extremo_detiene(tmp_path):
    """Sin el criterio FEN la Fase 1-bis no llega al caudal: V8 lo pide."""
    ruta = _puntos(tmp_path)
    h = _hidro()
    with declarados({TR_EXTREMO: TR_DE_PRUEBA}):
        e = _q_extremo(_estimar(ruta, h))
        assert e.detiene and e.etapa == servicio.ETAPA_BUCLE_DE_MD
        assert antc.DETALLE_Q_EXTREMO_FASE_1_BIS_DETENIDA in e.de_donde
        assert FEN in e.de_donde


def test_1_sin_tr_ni_familia_con_caudal_el_predicado_dice_que_no():
    h = _hidro()
    assert ca.criterio_efectivo(TR_EXTREMO).valor is None
    assert not servicio.caudal_extremo_calculable(h, OBRA, Familia.A)
    with declarados({TR_EXTREMO: TR_DE_PRUEBA}):
        assert not servicio.caudal_extremo_calculable(h, OBRA, Familia.C)
        assert not servicio.caudal_extremo_calculable(h, "no-existe",
                                                      Familia.A)


def _llama_a(funcion, nombre: str) -> bool:
    """True si el cuerpo de `funcion` llama a `nombre` (por el AST)."""
    arbol = ast.parse(textwrap.dedent(inspect.getsource(funcion)))
    return any(isinstance(n, ast.Call)
               and ast.unparse(n.func).split(".")[-1] == nombre
               for n in ast.walk(arbol))


def test_1_la_corrida_y_el_prevuelo_leen_el_mismo_predicado():
    """Un solo predicado para las dos puertas (como `ids_con_caudal_calculable`)."""
    for funcion in (servicio._caudal_del_evento_extremo,
                    antc.datos_faltantes_por_punto):
        assert _llama_a(funcion, "caudal_extremo_calculable"), funcion


# ===========================================================================
# 2 - La procedencia de la sesion, en lugar de «PENDIENTE»
# ===========================================================================

PENDIENTE_DEL_ENSAYO = "peso_especifico_saturado_relleno_kn_m3"
VALOR_DE_SESION = 22.0        # kN/m3: el que la sesion de prueba declara
DOCUMENTO = ("INFORME_DECLARACIONES_DE_PRUEBA.md, seccion 8: peso especifico "
             "adoptado para el relleno compactado")
FECHA = "2026-12-03"


def _ficha(html: str, clave: str) -> str:
    """El bloque de la ficha de `clave` dentro de la seccion de criterios."""
    for trozo in html.split('<div class="criterio"')[1:]:
        if f"<code>{clave}</code>" in trozo:
            return trozo
    raise AssertionError(f"no hay ficha de {clave}")


def _declarar_en_sesion(procedencia):
    estado = {"valores": {PENDIENTE_DEL_ENSAYO: VALOR_DE_SESION},
              "procedencias": ({} if procedencia is None else
                               {PENDIENTE_DEL_ENSAYO: procedencia})}
    r = dec.restaurar_sesion(estado, sustituir=False)
    assert not r.rechazados, r.rechazados
    ca.valor(PENDIENTE_DEL_ENSAYO)            # la corrida lo usa
    return servicio.capturar_contexto(csv_sha1="0" * 40)


def test_2_la_ficha_imprime_la_procedencia_en_lugar_de_pendiente():
    c = ca.CRITERIOS[PENDIENTE_DEL_ENSAYO]
    assert ca.fuente_pendiente(c.fuente)
    pide = ca.lo_que_pide_la_fuente(c.fuente)
    assert pide and not ca.fuente_pendiente(pide)
    contexto = _declarar_en_sesion({"fecha": FECHA, "cita": DOCUMENTO})
    ficha = _ficha(M11.bloque_criterios(contexto), PENDIENTE_DEL_ENSAYO)
    assert f"<dt>Fuente</dt><dd>{DOCUMENTO}" in ficha
    assert f"declarado el {FECHA}" in ficha
    assert "<dt>Fuente</dt><dd>PENDIENTE" not in ficha
    assert "Lo que la ficha pide" in ficha and pide in ficha
    # El volcado de texto dice lo mismo.
    texto = ca.reporte_criterios(solo_usados=True, contexto=contexto)
    assert f"Fuente        : {DOCUMENTO}" in texto
    assert f"La ficha pide : {pide}" in texto


def test_2_sin_procedencia_la_ficha_sigue_diciendo_pendiente():
    contexto = _declarar_en_sesion(None)
    ficha = _ficha(M11.bloque_criterios(contexto), PENDIENTE_DEL_ENSAYO)
    assert "<dt>Fuente</dt><dd>PENDIENTE" in ficha
    assert "Lo que la ficha pide" not in ficha


def test_2_el_documento_de_la_procedencia_sale_de_la_cita_o_de_la_nota():
    con_cita = dec.Procedencia(clave="x", modo="libre", valor=1.0,
                               fecha=FECHA, cita=DOCUMENTO, nota="otra")
    solo_nota = replace(con_cita, cita="")
    sin_fecha = replace(con_cita, fecha="")
    assert con_cita.documento() == DOCUMENTO
    assert solo_nota.documento() == "otra"
    assert con_cita.entregable() and solo_nota.entregable()
    assert not sin_fecha.entregable()
    assert dec.procedencia_entregable(con_cita)
    assert not dec.procedencia_entregable(None)


# ===========================================================================
# 3 - El origen de la cota de fondo de entrada del CSV
# ===========================================================================

FUENTE_PROYECTO = ("INFORME_PROPUESTA_DRENAJE_INTEGRAL.md, seccion 6.1: "
                   "fondo de entrada del proyecto")
COTA_DEL_CSV = 41.80          # msnm: una cota cualquiera bajo el terreno


def _punto_con_cota(origen=None):
    punto = next(p for p in m0.cargar_puntos(CSV_EJEMPLO) if p.id == OBRA)
    return replace(punto, cota_fondo_entrada=COTA_DEL_CSV,
                   opciones=OpcionesDeObra(origen_cota_fondo_entrada=origen))


def test_3_la_puerta_valida_el_origen_entero():
    bueno = servicio.validar_origen_cota_fondo_entrada(
        {"tipo": ORIGEN_COTA_DE_PROYECTO, "fuente": f"  {FUENTE_PROYECTO} "})
    assert bueno == OrigenDeCotaDeEntrada(ORIGEN_COTA_DE_PROYECTO,
                                          FUENTE_PROYECTO)
    for malo in ({"tipo": ORIGEN_COTA_DE_PROYECTO},
                 {"tipo": "estimada", "fuente": "x"},
                 {"tipo": ORIGEN_COTA_MEDIDA, "fuente": "  "},
                 {"tipo": ORIGEN_COTA_MEDIDA, "fuente": "x", "otro": 1},
                 "de_proyecto"):
        with pytest.raises(DatoInvalidoError):
            servicio.validar_origen_cota_fondo_entrada(malo)


def test_3_la_cota_de_proyecto_se_rotula_de_proyecto_con_su_fuente():
    origen = OrigenDeCotaDeEntrada(ORIGEN_COTA_DE_PROYECTO, FUENTE_PROYECTO)
    cota = M5.cota_de_entrada(_punto_con_cota(origen))
    assert cota.valor == pytest.approx(COTA_DEL_CSV, rel=REL_TRANSPORTE)
    assert cota.medida and cota.de_proyecto and cota.rotulo == "DE PROYECTO"
    assert FUENTE_PROYECTO in cota.nota and FUENTE_PROYECTO in cota.procedencia
    assert "COTA DE PROYECTO" in cota.procedencia and cota.aviso == ""


def test_3_sin_origen_declarado_rige_el_contrato_de_la_columna():
    sin = M5.cota_de_entrada(_punto_con_cota())
    assert sin.rotulo == "MEDIDA" and not sin.de_proyecto and sin.fuente == ""
    # --- auditoria Fable 09/12 (m-10) --- una columna llena no prueba que
    # alguien nivelara: se dice que es el valor de la columna y que el origen
    # no esta declarado.
    assert "el punto no declara su origen" in sin.procedencia
    assert "MEDIDO" not in sin.procedencia
    medida = M5.cota_de_entrada(_punto_con_cota(
        OrigenDeCotaDeEntrada(ORIGEN_COTA_MEDIDA, "libreta de nivelacion 3")))
    assert medida.rotulo == "MEDIDA"
    assert "libreta de nivelacion 3" in medida.nota


def test_3_declarar_el_origen_sin_la_columna_detiene_con_el_campo(tmp_path):
    datos = json.loads(AMPLIADAS.read_text(encoding="utf-8"))
    datos.setdefault("puntos", {}).setdefault(OBRA, {})[
        servicio.CLAVE_ORIGEN_COTA_ENTRADA_DEL_PUNTO] = {
            "tipo": ORIGEN_COTA_DE_PROYECTO, "fuente": FUENTE_PROYECTO}
    ruta = tmp_path / "externos.json"
    ruta.write_text(json.dumps(datos), encoding="utf-8")
    externos = _externos(ruta)
    punto = next(p for p in m0.cargar_puntos(CSV_EJEMPLO) if p.id == OBRA)
    assert punto.cota_fondo_entrada is None
    with pytest.raises(DatoInvalidoError) as exc:
        servicio.opciones_de_la_obra(punto, externos)
    assert exc.value.campo == servicio.CLAVE_ORIGEN_COTA_ENTRADA_DEL_PUNTO
    con_cota = replace(punto, cota_fondo_entrada=COTA_DEL_CSV)
    opciones = servicio.opciones_de_la_obra(con_cota, externos)
    assert opciones.origen_cota_fondo_entrada.de_proyecto


def test_3_la_memoria_y_el_json_dicen_de_proyecto(tmp_path):
    """De punta a punta, en una corrida de perfil de una obra."""
    filas = CSV_EJEMPLO.read_text(encoding="utf-8").splitlines()
    cab = filas[0].split(",")
    fila = next(l for l in filas[1:] if l.startswith(OBRA + ",")).split(",")
    fila[cab.index("cota_fondo_entrada")] = f"{COTA_DEL_CSV:.2f}"
    csv_obra = tmp_path / "puntos.csv"
    csv_obra.write_text(filas[0] + "\n" + ",".join(fila) + "\n",
                        encoding="utf-8")
    datos = json.loads(AMPLIADAS.read_text(encoding="utf-8"))
    datos.setdefault("puntos", {}).setdefault(OBRA, {})[
        servicio.CLAVE_ORIGEN_COTA_ENTRADA_DEL_PUNTO] = {
            "tipo": ORIGEN_COTA_DE_PROYECTO, "fuente": FUENTE_PROYECTO}
    ruta = tmp_path / "externos.json"
    ruta.write_text(json.dumps(datos), encoding="utf-8")
    informe = cli.correr(csv_obra, _externos(ruta), alcance=cli.ALCANCE_PERFIL)
    p = informe.puntos[0]
    assert p.geometria is not None, p.bloqueos
    origen = cli._geometria_json(p.geometria)["cota_entrada_origen"]
    assert origen["rotulo"] == "DE PROYECTO" and origen["de_proyecto"]
    assert origen["fuente"] == FUENTE_PROYECTO and not origen["adoptada"]
    html = M11._bloques_fases_finales(p)
    assert "<b>de proyecto</b>" in html and "(DE PROYECTO)" in html
    assert any("de PROYECTO" in a for a in p.avisos_de_expediente)
