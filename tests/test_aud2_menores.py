# -*- coding: utf-8 -*-
"""
--- aud2 menores --- Los menores de la auditoria de la memoria (07/12) que
tocan la memoria definitiva: m-03, m-04, m-05, m-06, m-09, m-14 y m-16.

  m-03  VC3 usa el NIVEL del agua aguas abajo (`cota_TW_msnm`), no el fondo
        del canal mas el TW medido sobre la salida.
  m-04  CE2 del canal de entrada mide el borde libre sobre el nivel que la
        obra embalsa (cota de entrada + HW) si supera el tirante normal.
  m-05  el paso 4.2 imprime las constantes de su rama y la pendiente.
  m-06  la cita de una fuente sin folio con el texto comprobado no se
        rotula «NO verificada».
  m-09  el permiso de cortante de la losa es el cuerpo de 5.12.2.1, no su
        comentario, y el paso imprime el b_e.
  m-14  la huella de los criterios se rotula como huella del catalogo.
  m-16  la prueba del arnes de mutacion es `aislado`.
"""

from __future__ import annotations

import ast
from dataclasses import replace
from pathlib import Path

import pytest

from src.modulos import M5_verificaciones as M5
from src.modulos import MC_canales as MC
from src.normativa import registro
from src.normativa.esquema import rotulo_sin_firma
from tests.test_familia_c_rasante_hidraulica import (CANAL, ENTRADA, F,
                                                       FONDO_ABAJO, Q,
                                                       _magnitud, _punto)
from tests.test_MC_canales import _canal, _q_caso, _verif
from tests.test_cierre_expediente import informe  # noqa: F401  (fixture)
from tests.apoyo.aproximacion import REL_TRANSPORTE

RAIZ = Path(__file__).resolve().parents[1]
# Diferencia de dos niveles calculados por el mismo camino, m: solo la
# aritmetica de coma flotante los separa.
TOL_NIVEL_M = 1e-9
# El borde libre requerido de CE2 sube lo que sube el nivel, m (las cotas
# del canal se interpolan a lo largo de la traza).
TOL_BORDE_LIBRE_M = 1e-6


# --- m-03 -----------------------------------------------------------------

def test_m03_vc3_usa_el_nivel_aguas_abajo_y_no_el_fondo_mas_el_tw():
    """Salida 0.20 m sobre el fondo del canal: el TW de 0.30 m medido sobre
    la salida es un nivel de FONDO + 0.50 m. Sin la cota, VC3 lo ponia en
    FONDO + 0.30 m y la perdida salia 0.20 m mayor."""
    TW, sobre = 0.30, 0.20
    nivel = FONDO_ABAJO + sobre + TW
    kw = dict(punto=_punto(), cota_entrada_msnm=ENTRADA, HW=1.0, TW=TW,
              desnivel_perfil_m=F, hv_canal=0.0, origen_hv="test", Q=Q,
              seccion_canal=CANAL)
    sin = M5.vc3_rasante_canal(**kw)
    con = M5.vc3_rasante_canal(**kw, cota_TW_msnm=nivel)
    assert sin.valor_obtenido - con.valor_obtenido == pytest.approx(
        sobre, abs=TOL_NIVEL_M)
    assert _magnitud(con, "cota_TW") == pytest.approx(nivel, rel=REL_TRANSPORTE)
    assert _magnitud(sin, "cota_TW") == "sin cota"
    assert "cota_TW" in con.paso.formula
    assert "cota_fondo_receptor + TW" in sin.paso.formula


def test_m03_el_servicio_lleva_la_cota_del_tw_a_vc3():
    from src.modelos.remanso import DatosDeExpediente
    assert DatosDeExpediente().cota_TW_msnm is None
    punto = _punto()
    resultado = type("R", (), {"TW_m": 0.30, "Q": Q, "HW": 1.0})()
    exp = DatosDeExpediente(desnivel_perfil_canal_m=F, seccion_canal=CANAL,
                            cota_TW_msnm=FONDO_ABAJO + 0.50)
    v = M5.pieza_vc3(punto=punto, resultado=resultado, expediente=exp)
    assert _magnitud(v, "cota_TW") == pytest.approx(FONDO_ABAJO + 0.50,
                                                  rel=REL_TRANSPORTE)


# --- m-04 -----------------------------------------------------------------

def test_m04_ce2_mide_el_borde_libre_sobre_el_nivel_embalsado():
    sin = MC.disenar_canal(canal=_canal(), Q=_q_caso(), id_punto="T",
                           cota_obra_msnm=15.00)
    canal = _canal()
    boca = canal.cota_fondo_en_la_obra
    alto = boca + sin.y_n + 0.50
    con = MC.disenar_canal(canal=canal, Q=_q_caso(), id_punto="T",
                           cota_obra_msnm=15.00, hw_obra_msnm=alto,
                           origen_hw="cota de entrada + HW (test)")
    v_sin, v_con = _verif(sin, "CE2"), _verif(con, "CE2")
    assert v_con.valor_admisible == pytest.approx(
        v_sin.valor_admisible + 0.50, abs=TOL_BORDE_LIBRE_M)
    assert any(m.simbolo == "nivel_obra" for m in v_con.paso.sustitucion)
    assert "nivel_obra" in v_con.paso.formula
    # Un nivel bajo el tirante normal no cambia nada.
    bajo = MC.disenar_canal(canal=canal, Q=_q_caso(), id_punto="T",
                            cota_obra_msnm=15.00, hw_obra_msnm=boca)
    assert _verif(bajo, "CE2").valor_admisible == pytest.approx(
        v_sin.valor_admisible, rel=REL_TRANSPORTE)


# --- auditoria Fable 09/12 (m-9) --- el CABLEADO de m-03 y m-04 por el
# servicio: los dos arreglos se probaban llamando al modulo, y quitar el
# argumento en `servicio` los dejaba en verde.

def test_m9_el_servicio_lleva_la_cota_del_tw_sec13_al_expediente():
    """`_datos_de_expediente` es quien arma lo que VC3 recibe: la cota del
    agua es la de Sec. 1.3 en un cruce de canal, y None en lo demas."""
    from types import SimpleNamespace as N
    from src import servicio
    from src.modelos import Familia
    nivel = FONDO_ABAJO + 0.50
    for familia, esperado in ((Familia.C, nivel), (Familia.A, None)):
        punto = replace(_punto(), familia=familia)
        ip = servicio.InformePunto(punto=punto)
        ip.longitud = N(valor=10.0)
        ip.tw_sec13 = N(cota_TW_msnm=nivel)
        externos = servicio.DatosExternos({}, {})
        exp = servicio._datos_de_expediente(ip, externos, 0.01)
        assert exp.cota_TW_msnm == esperado, familia


def test_m9_el_servicio_lleva_el_nivel_embalsado_al_canal_de_entrada(
        monkeypatch):
    """`_fase_7_canales` pasa a `disenar_canal` la cota de entrada + HW en el
    canal de entrada y nada en el de salida."""
    from types import SimpleNamespace as N
    from src import servicio
    recibido = {}
    monkeypatch.setattr(servicio.MC, "disenar_canal",
                        lambda **kw: recibido.setdefault(
                            kw["canal"].extremo, kw) and None)
    from src.modelos import Familia
    ip = servicio.InformePunto(punto=replace(_punto(), familia=Familia.A))
    ip.geometria = N(cota_entrada=N(valor=15.00, rotulo="DECLARADA"),
                     cota_salida=14.80)
    ip.resultado = N(resultado_hidraulico=N(HW=1.25))
    ip.caudal = N(Q_m3s=Q)
    externos = servicio.DatosExternos(globales={
        clave: servicio.DatoDeclarado(nombre=clave,
            valor=_canal(extremo=extremo), origen="test")
        for clave, extremo in servicio.EXTREMO_DE_LA_CLAVE_CANAL.items()},
        por_punto={})
    servicio._fase_7_canales(ip, externos)
    assert set(recibido) == {"entrada", "salida"}, ip.bloqueos
    assert recibido["entrada"]["hw_obra_msnm"] == pytest.approx(
        16.25, rel=REL_TRANSPORTE)
    assert "HW 1.250" in recibido["entrada"]["origen_hw"]
    assert recibido["salida"]["hw_obra_msnm"] is None


# --- m-05 -----------------------------------------------------------------

def test_m05_el_paso_4_2_imprime_las_constantes_y_la_pendiente(informe):
    vistos = 0
    for p in informe.puntos:
        if p.resultado is None or p.resultado.resultado_hidraulico is None:
            continue
        pasos = [x for x in p.resultado.resultado_hidraulico.pasos
                 if x.codigo == "4.2"]
        for x in pasos:
            simbolos = {m.simbolo for m in x.sustitucion}
            assert {"K", "M"} <= simbolos or {"c", "Y"} <= simbolos, simbolos
            if "Ks" in simbolos:
                assert "S" in simbolos
            vistos += 1
    assert vistos


# --- m-06 -----------------------------------------------------------------

def test_m06_hec11_sin_folio_no_se_rotula_no_verificada():
    reg = registro.construir()
    hec11 = reg.citas_de("HEC11")
    assert hec11
    for c in hec11:
        assert c.verificado is None and c.texto_comprobado_sin_folio
        texto = c.como_texto()
        assert "NO verificada" not in texto
        assert f"texto comprobado en el PDF {c.pagina_pdf}" in texto
    otra = next(c for c in reg.citas_sin_verificar()
                if not c.texto_comprobado_sin_folio)
    assert rotulo_sin_firma(otra) == "[cita NO verificada]"


# --- m-09 -----------------------------------------------------------------

def test_m09_el_permiso_de_cortante_es_el_cuerpo_de_5_12_2_1():
    reg = registro.construir()
    c = reg.cita("AASHTO_LRFD_9.5.12.2.1#CORTANTE")
    assert c.numeral == "5.12.2.1" and c.pagina_pdf == 564
    with pytest.raises(KeyError):
        reg.cita("AASHTO_LRFD_9.C5.12.2.1#CORTANTE")


# --- m-14 -----------------------------------------------------------------

@pytest.mark.parametrize("plantilla", ["memoria_alcantarillas.html",
                                       "memoria_perfil.html",
                                       "memoria_resumida.html"])
def test_m14_la_huella_se_rotula_como_del_catalogo(plantilla):
    texto = (RAIZ / "src" / "plantillas" / plantilla).read_text(
        encoding="utf-8")
    assert "SHA-1 de criterios_adoptados.py" not in texto
    assert "Huella del catálogo de criterios (SHA-1)" in texto


# --- m-16 -----------------------------------------------------------------

def test_m16_el_arnes_de_mutacion_es_aislado():
    arbol = ast.parse((RAIZ / "tests" / "test_ext11_mutacion.py").read_text(
        encoding="utf-8"))
    f = next(n for n in arbol.body if isinstance(n, ast.FunctionDef)
             and n.name == "test_el_arnes_mata_de_verdad_un_mutante_conocido")
    assert any(isinstance(d, ast.Attribute) and d.attr == "aislado"
               for d in f.decorator_list)
