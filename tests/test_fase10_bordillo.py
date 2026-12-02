"""
tests/test_fase10_bordillo.py
=============================
La Fase 10 con BORDILLO y con los DOS TRAMOS del alivio (2026-12-02).

Lo que la sesion abrio, y lo que este archivo fija:

  1. El tipo de drenaje longitudinal de la Familia B, criterio OPCIONAL
     'tipo_drenaje_longitudinal' (cuneta | bordillo). Sin declararlo la
     Fase 10 es EXACTAMENTE la de antes: ni un numero ni un texto cambian, y
     ninguno de los tres criterios nuevos se registra como usado.
  2. Con «bordillo», la capacidad es la de HEC-22 4a ed. (FHWA-HIF-24-006),
     num. 5.3.1, Ec. (5.2), pag. impresa 47 [C]:
         Q = (Ku/n)·Sx^1.67·SL^0.5·T^2.67, Ku = 0.376, T = min(T_adm, h/Sx)
     con los valores de control del dueño (65.92 y 180.84 L/s) y el Ejemplo
     5.1 de la propia fuente como contraste. VB2 y VB1 cumplen y no cumplen.
  3. El tramo del lado de progresivas MAYORES (`fin_tramo_cuneta_km`): VB1+
     lo mide, y con los dos tramos el caudal se reparte por longitud (VB2 y
     VB2+). Sin declararlo, el aviso de la cuneta que VB1 no mira sigue.
  4. El uso maximo de la capacidad, criterio opcional (0.85 en la obra del
     dueño).

Los dorados son la ARITMETICA ESCRITA de `CP_F10_BORDILLO`
(tests/fixtures/casos_patron.py); los CSV y JSON son DATOS DE PRUEBA, no del
proyecto.
"""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path

import pytest

import cli
from src import anticipo
from src import constantes_normativas as CN
from src import criterios_adoptados as ca
from src import servicio
from src.modelos import (CAPACIDAD_ALTURA_BORDILLO, CAPACIDAD_ANCHO_ADMISIBLE,
                         CODIGO_VB1, CODIGO_VB1_MAYOR, CODIGO_VB2,
                         CODIGO_VB2_MAYOR, LADO_MAYOR, LADO_MENOR,
                         METODO_APORTE_DOS_TRAMOS, METODO_APORTE_TRAMO,
                         CapacidadBordillo, CapacidadCuneta,
                         CriterioPendienteError, DatoInvalidoError)
from src.modulos import M10_espaciamiento as M10
from src.modulos import M11_reporte as M11
from src.normativa import registro as _registro
from tests.fixtures.casos_patron import CP_F10_BORDILLO as CP

RAIZ = Path(__file__).resolve().parents[1]
CSV = RAIZ / "tests" / "ejemplo_puntos.csv"

# La aritmetica de CP_F10_BORDILLO esta escrita con seis o siete cifras.
REL_ARITMETICA = 1e-5
# Una formula recomputada en el test.
REL_FORMULA = 1e-9

SECCION = {"altura_m": 0.15, "ancho_inundacion_admisible_m": 3.0, "n": 0.016}
CRITERIOS_QUE_SE_TOCAN = (M10.CRITERIO_TIPO_DRENAJE,
                          M10.CRITERIO_SECCION_BORDILLO,
                          M10.CRITERIO_USO_MAX_BORDILLO)
CLAVES_NUEVAS_DEL_PUNTO = ("tramo_alivio_mayor", "aporte_alivio_mayor")


@pytest.fixture(autouse=True)
def _limpio():
    yield
    for clave in CRITERIOS_QUE_SE_TOCAN:
        if ca.declarado_en_caliente(clave):
            ca.quitar_valor_dinamico(clave)


def _declarar_bordillo(uso=None, seccion=SECCION):
    ca.establecer_valor_dinamico(M10.CRITERIO_TIPO_DRENAJE, M10.TIPO_BORDILLO)
    ca.establecer_valor_dinamico(M10.CRITERIO_SECCION_BORDILLO, dict(seccion))
    if uso is not None:
        ca.establecer_valor_dinamico(M10.CRITERIO_USO_MAX_BORDILLO, uso)


def _csv(tmp_path, filas_extra=(), solo=("B-01",)):
    """Las filas del ejemplo que interesan, con copias de B-01."""
    lector = list(csv.DictReader(io.StringIO(CSV.read_text(encoding="utf-8"))))
    campos = list(lector[0].keys())
    b01 = next(f for f in lector if f["id"] == "B-01")
    filas = [dict(f) for f in lector if f["id"] in solo]
    filas += [dict(b01, id=i, progresiva_km=prog) for i, prog in filas_extra]
    salida = io.StringIO()
    escritor = csv.DictWriter(salida, fieldnames=campos, lineterminator="\n")
    escritor.writeheader()
    escritor.writerows(filas)
    ruta = tmp_path / "puntos.csv"
    ruta.write_text(salida.getvalue(), encoding="utf-8")
    return ruta


def _externos(tmp_path, puntos, globales=None):
    contenido = {"globales": {"luz_m": 2.75, "TW_m": 0.3, **(globales or {})},
                 "puntos": puntos}
    ruta = tmp_path / "externos.json"
    ruta.write_text(json.dumps(contenido), encoding="utf-8")
    return servicio.cargar_datos_externos(ruta, {})


def _correr(tmp_path, puntos, globales=None, filas_extra=(), solo=("B-01",)):
    return cli.correr(_csv(tmp_path, filas_extra, solo),
                      _externos(tmp_path, puntos, globales),
                      alcance=cli.ALCANCE_PERFIL)


def _punto(informe, id_punto="B-01"):
    return next(p for p in informe.puntos if p.punto.id == id_punto)


def _verif(punto, codigo):
    return next((v for _f, v in punto.verificaciones() if v.codigo == codigo),
                None)


def _bordillo_b01(Sx, **mas):
    return {"B-01": {"S_cuneta": 0.005, "Sx_bordillo": Sx,
                     "inicio_tramo_cuneta_km": 2.40, **mas}}


# ===========================================================================
# 1. La fuente [C]: HEC-22 4a ed., dada de alta con la Ec. (5.2) en su pagina
# ===========================================================================

def test_hec22_esta_dada_de_alta_con_la_ec_5_2_en_su_pagina():
    reg = _registro.construir()
    fuente = reg.fuente("HEC22")
    assert not fuente.ausente and fuente.archivo_pdf == "normas/hif24006.pdf"
    assert fuente.paginacion.pagina_pdf("47") == 79
    cita = reg.cita("HEC22.5.3.1#EC_5_2")
    assert (cita.pagina_impresa, cita.pagina_pdf) == ("47", 79)
    assert "modified Manning’s equation for gutter flow" in \
        cita.texto_literal.texto
    assert "0.376 in SI" in reg.cita("HEC22.5.3.1#KU").texto_literal.texto
    assert CN.HEC22_KU_SI == pytest.approx(0.376, rel=REL_FORMULA)
    assert (CN.HEC22_EXPONENTE_SX, CN.HEC22_EXPONENTE_SL,
            CN.HEC22_EXPONENTE_T) == pytest.approx((1.67, 0.5, 2.67),
                                                   rel=REL_FORMULA)
    fundamento = reg.fundamento("F10.CAPACIDAD_BORDILLO")
    assert "HEC22.5.3.1#EC_5_2" in fundamento.citas
    assert "MC_HHD.4.1.2c" in fundamento.citas


# ===========================================================================
# 2. La capacidad: valores de control del dueño y el Ejemplo 5.1 de HEC-22
# ===========================================================================

@pytest.mark.parametrize("caso, gobierna", [
    ("control_Sx_0025", CAPACIDAD_ANCHO_ADMISIBLE),
    ("control_Sx_0058", CAPACIDAD_ALTURA_BORDILLO),
])
def test_valores_de_control_del_dueno(caso, gobierna):
    d = CP[caso]
    _declarar_bordillo(seccion={"altura_m": d["h"],
                                "ancho_inundacion_admisible_m": d["T_adm"],
                                "n": d["n"]})
    c = M10.capacidad_bordillo(S_cuneta=d["SL"], Sx=d["Sx"], id_punto="B-01")
    assert isinstance(c, CapacidadBordillo)
    assert c.ancho_inundacion_m == pytest.approx(d["T"], rel=REL_ARITMETICA)
    assert c.Q_bordillo_m3s == pytest.approx(d["Q"], rel=REL_ARITMETICA)
    # Lo que el dueño verifico fuera de la app, en L/s con dos decimales.
    assert round(c.Q_bordillo_m3s * 1000, 2) == pytest.approx(d["Q_dueno_Ls"],
                                                           rel=REL_FORMULA)
    # Sin 'uso_max_capacidad_bordillo' la capacidad admisible es la entera.
    assert c.uso_maximo == pytest.approx(1.0, rel=REL_FORMULA)
    assert c.Q_admisible_m3s == pytest.approx(c.Q_bordillo_m3s,
                                              rel=REL_FORMULA)
    assert c.gobierna == gobierna
    assert c.tirante_bordillo_m == pytest.approx(c.ancho_inundacion_m * d["Sx"],
                                                 rel=REL_FORMULA)
    assert c.pasos[0].fundamento_id == "F10.CAPACIDAD_BORDILLO"


def test_el_ejemplo_5_1_de_hec22_se_reproduce():
    """
    Contraste con la fuente: paso 2 del Ejemplo 5.1. HEC-22 lo resuelve en
    unidades inglesas e imprime «1.4 ft3/s (0.040 m3/s)»; el SI calculado
    tiene que caer dentro del redondeo de ese 1.4.
    """
    d = CP["hec22_ejemplo_5_1"]
    _declarar_bordillo(seccion={"altura_m": 0.30,           # h / Sx = 15 m
                                "ancho_inundacion_admisible_m": d["T"],
                                "n": d["n"]})
    c = M10.capacidad_bordillo(S_cuneta=d["SL"], Sx=d["Sx"])
    assert c.Q_bordillo_m3s == pytest.approx(d["Q"], rel=REL_ARITMETICA)
    pie3 = CN.PIE_EN_METROS ** 3
    medio = 0.05                       # media unidad de la cifra impresa
    assert (d["Q_impreso_ft3s"] - medio) * pie3 <= c.Q_bordillo_m3s         < (d["Q_impreso_ft3s"] + medio) * pie3


def test_el_tipo_de_drenaje_sin_declarar_es_la_cuneta_y_no_registra_uso():
    assert M10.tipo_de_drenaje() == M10.TIPO_CUNETA
    assert M10.tipo_de_drenaje_declarado() == M10.TIPO_CUNETA
    assert M10.CRITERIO_TIPO_DRENAJE not in ca.criterios_usados()
    ca.establecer_valor_dinamico(M10.CRITERIO_TIPO_DRENAJE, M10.TIPO_BORDILLO)
    ca.reiniciar_usos()
    # El pre-vuelo lo lee sin registrar uso; la Fase 10, registrandolo.
    assert M10.tipo_de_drenaje_declarado() == M10.TIPO_BORDILLO
    assert M10.CRITERIO_TIPO_DRENAJE not in ca.criterios_usados()
    assert M10.tipo_de_drenaje("B-01") == M10.TIPO_BORDILLO
    assert M10.CRITERIO_TIPO_DRENAJE in ca.criterios_usados()


def test_el_uso_maximo_reduce_la_capacidad_admisible():
    d = CP["control_Sx_0058"]
    _declarar_bordillo(uso=0.85)
    c = M10.capacidad_bordillo(S_cuneta=d["SL"], Sx=d["Sx"])
    assert c.Q_bordillo_m3s == pytest.approx(d["Q"], rel=REL_ARITMETICA)
    assert c.Q_admisible_m3s == pytest.approx(d["Q_adm_085"],
                                              rel=REL_ARITMETICA)
    assert "'uso_max_capacidad_bordillo' [A]" in c.pasos[0].nota_del_proyecto


def test_el_uso_maximo_no_admite_mas_que_la_capacidad():
    with pytest.raises(ValueError):
        ca.establecer_valor_dinamico(M10.CRITERIO_USO_MAX_BORDILLO, 1.2)


def test_sin_la_seccion_del_bordillo_se_detiene_con_criterio_pendiente():
    ca.establecer_valor_dinamico(M10.CRITERIO_TIPO_DRENAJE, M10.TIPO_BORDILLO)
    with pytest.raises(CriterioPendienteError):
        M10.capacidad_bordillo(S_cuneta=0.005, Sx=0.025)


def test_una_seccion_fuera_de_su_ventana_no_entra_por_la_puerta():
    with pytest.raises(ValueError):
        ca.establecer_valor_dinamico(
            M10.CRITERIO_SECCION_BORDILLO,
            dict(SECCION, n=0.030))          # fuera de la Tabla 5.3


@pytest.mark.parametrize("SL, esperado", [
    (0.010, ""),                                     # dentro de todo
    (0.005, "dentro de lo que pide"),                # borde estricto del Manual
    (0.004, "por debajo de la deseable"),
    (0.002, "por debajo de su minimo absoluto"),
])
def test_la_pendiente_se_avisa_con_el_manual_y_con_hec22(SL, esperado):
    aviso = M10.aviso_de_pendiente_bordillo(SL)
    if not esperado:
        assert aviso == ""
    else:
        assert esperado in aviso and "num. 5.2.2" in aviso
        assert "drenaje longitudinal entero" in aviso


# ===========================================================================
# 3. VB2 y VB1 con bordillo, en la corrida
# ===========================================================================

def test_vb2_y_vb1_no_cumplen_con_Sx_0025(tmp_path):
    _declarar_bordillo()
    b01 = _punto(_correr(tmp_path, _bordillo_b01(0.025)))
    assert isinstance(b01.aporte_alivio.capacidad, CapacidadBordillo)
    vb2, vb1 = _verif(b01, CODIGO_VB2), _verif(b01, CODIGO_VB1)
    assert not vb2.cumple and not vb1.cumple
    assert vb2.valor_admisible == pytest.approx(CP["control_Sx_0025"]["Q"],
                                                rel=REL_ARITMETICA)
    assert vb2.valor_obtenido == pytest.approx(CP["tramo_50m"]["Q"],
                                               rel=REL_FORMULA)
    assert vb2.paso.fundamento_id == "F10.APORTE_CAPACIDAD_BORDILLO"
    assert vb1.valor_obtenido == pytest.approx(CP["tramo_50m"]["s"],
                                               rel=REL_FORMULA)
    assert vb1.valor_admisible == pytest.approx(
        CP["tramo_50m"]["L_Sx_0025"], rel=REL_ARITMETICA)
    assert vb1.criterio_aplicado == M10.CRITERIO_SECCION_BORDILLO
    assert b01.espaciamiento.longitud_hidraulica.metodo_aporte == \
        METODO_APORTE_TRAMO


def test_vb2_y_vb1_cumplen_con_Sx_0058(tmp_path):
    _declarar_bordillo()
    b01 = _punto(_correr(tmp_path, _bordillo_b01(0.058)))
    vb2, vb1 = _verif(b01, CODIGO_VB2), _verif(b01, CODIGO_VB1)
    assert vb2.cumple and vb1.cumple
    assert b01.espaciamiento.L_hidraulico == pytest.approx(
        CP["tramo_50m"]["L_Sx_0058"], rel=REL_ARITMETICA)
    assert any("gobernada por su ALTURA" in a for a in b01.avisos())


def test_la_longitud_declarada_sigue_ganando_con_bordillo(tmp_path):
    _declarar_bordillo()
    b01 = _punto(_correr(tmp_path, _bordillo_b01(0.058, L_hidraulico_m=120.0)))
    assert b01.espaciamiento.longitud_hidraulica is None
    assert b01.espaciamiento.L_hidraulico == pytest.approx(120.0, rel=REL_FORMULA)
    assert isinstance(b01.aporte_alivio.capacidad, CapacidadBordillo)


def test_sin_Sx_y_sin_longitud_la_fase_10_se_detiene_nombrandola(tmp_path):
    _declarar_bordillo()
    puntos = {"B-01": {"S_cuneta": 0.005, "inicio_tramo_cuneta_km": 2.40}}
    b01 = _punto(_correr(tmp_path, puntos))
    assert b01.espaciamiento is None
    assert b01.aporte_alivio.verificacion is None
    assert b01.aporte_alivio.aviso == \
        M10.AVISO_VB2_SIN_PENDIENTES_BORDILLO_NI_LONGITUD
    bloqueo = next(b for b in b01.bloqueos
                   if b.etapa == servicio.ETAPA_FALTA_L_HIDRAULICO)
    assert "Sx_bordillo" in bloqueo.mensaje
    # Y el pre-vuelo lo dice con el mismo texto, sin correr nada.
    externos = _externos(tmp_path, puntos)
    estimado = anticipo.datos_faltantes_por_punto(_csv(tmp_path), externos,
                                                 "perfil")
    entrada = next(e for e in estimado if e.id_punto == "B-01"
                   and e.dato == "L_hidraulico_m")
    assert "Sx_bordillo" in entrada.de_donde and entrada.detiene


def test_las_alertas_de_la_cuneta_excavada_no_se_aplican_al_bordillo(tmp_path):
    _declarar_bordillo()
    b01 = _punto(_correr(tmp_path, _bordillo_b01(0.025)))
    nota = b01.aporte_alivio.capacidad.pasos[0].nota_del_proyecto
    assert "NO SE APLICAN AL BORDILLO" in nota
    for tabla in ("Tabla Nº 34", "Tabla Nº 32", "Tabla Nº 33",
                  "Tabla 304.12"):
        assert tabla in nota
    avisos = " ".join(b01.avisos())
    assert "talud interior" not in avisos
    assert "fila de la Tabla Nº 34 no verificada" not in avisos
    assert "VELOCIDAD LIMITE" not in avisos
    # La banda del num. 4.1.2 c) si: es del drenaje longitudinal entero.
    assert "cuneta junto al bordillo SL = 0.0050" in avisos


# ===========================================================================
# 4. Los dos tramos del alivio
# ===========================================================================

def test_dos_tramos_vb1_mas_y_vb2_mas(tmp_path):
    d = CP["dos_tramos"]
    _declarar_bordillo(uso=0.85)
    informe = _correr(tmp_path, _bordillo_b01(0.058, fin_tramo_cuneta_km=2.55))
    b01 = _punto(informe)
    vb2, vb2m = _verif(b01, CODIGO_VB2), _verif(b01, CODIGO_VB2_MAYOR)
    vb1, vb1m = _verif(b01, CODIGO_VB1), _verif(b01, CODIGO_VB1_MAYOR)
    assert vb2.valor_obtenido == pytest.approx(d["Q_menor"],
                                               rel=REL_ARITMETICA)
    assert vb2m.valor_obtenido == pytest.approx(d["Q_mayor"],
                                                rel=REL_ARITMETICA)
    q_adm = CP["control_Sx_0058"]["Q_adm_085"]
    assert vb2.valor_admisible == pytest.approx(q_adm, rel=REL_ARITMETICA)
    assert vb2.cumple and vb2m.cumple and vb1.cumple and vb1m.cumple
    assert vb1.valor_obtenido == pytest.approx(d["s_menor"], rel=REL_FORMULA)
    assert vb1m.valor_obtenido == pytest.approx(d["s_mayor"], rel=REL_FORMULA)
    assert b01.aporte_alivio.lado == LADO_MENOR
    assert b01.aporte_alivio_mayor.lado == LADO_MAYOR
    assert b01.tramo_alivio_mayor.lado == LADO_MAYOR
    lh = b01.espaciamiento.longitud_hidraulica
    assert lh.metodo_aporte == METODO_APORTE_DOS_TRAMOS
    assert lh.longitud_tramo_mayor_m == pytest.approx(d["s_mayor"],
                                                     rel=REL_FORMULA)
    assert lh.L_hidraulico == pytest.approx(d["L"], rel=REL_ARITMETICA)
    # El lado mayor ya no es «cuneta que VB1 no mira».
    assert not any("del lado de progresivas mayores de B-01" in a
                   for a in b01.avisos())
    # Y sale en el JSON, el texto y la memoria.
    volcado = cli.informe_json(informe)
    p = next(x for x in volcado["puntos"] if x["id"] == "B-01")
    assert p["tramo_alivio_mayor"]["lado"] == LADO_MAYOR
    assert p["aporte_alivio_mayor"]["capacidad"]["tipo_drenaje"] == "bordillo"
    assert p["espaciamiento_alivio"]["longitud_hidraulica"][
        "longitud_tramo_mayor_m"] == pytest.approx(d["s_mayor"],
                                                    rel=REL_FORMULA)
    texto = cli.volcar(informe)
    assert "(VB1+)" in texto and "Fase 10 bordillo" in texto
    html = M11.memoria_html(informe, proyecto="prueba bordillo")
    assert "VB1+" in html and "VB2+" in html
    assert "Capacidad admisible de la cuneta de calzada junto al bordillo" \
        in html


def test_dos_tramos_con_la_cuneta_de_siempre(tmp_path):
    """El tramo del lado mayor no es del bordillo: vale con la cuneta."""
    puntos = {"B-01": {"S_cuneta": 0.008, "inicio_tramo_cuneta_km": 2.40,
                       "fin_tramo_cuneta_km": 2.55}}
    b01 = _punto(_correr(tmp_path, puntos))
    assert isinstance(b01.aporte_alivio.capacidad, CapacidadCuneta)
    vb2m, vb1m = _verif(b01, CODIGO_VB2_MAYOR), _verif(b01, CODIGO_VB1_MAYOR)
    assert vb2m is not None and vb1m is not None
    assert vb2m.paso.fundamento_id == "F10.APORTE_CAPACIDAD"
    assert vb2m.valor_obtenido == pytest.approx(0.095 * 100 / 150,
                                                rel=REL_FORMULA)
    assert vb1m.valor_obtenido == pytest.approx(100.0, rel=REL_FORMULA)


def test_un_fin_que_no_es_posterior_a_la_obra_se_detiene(tmp_path):
    with pytest.raises(DatoInvalidoError):
        M10.extremo_del_tramo(id_punto="B-01", progresiva_km=2.45,
                              inicio_declarado_km=2.40,
                              obras=[("B-01", servicio.Familia.B, 2.45)],
                              fin_declarado_km=2.45)
    b01 = _punto(_correr(tmp_path, {"B-01": {
        "S_cuneta": 0.008, "inicio_tramo_cuneta_km": 2.40,
        "fin_tramo_cuneta_km": 2.30}}))
    assert b01.tramo_alivio is None and b01.tramo_alivio_mayor is None
    assert any("fin_tramo_cuneta_km" in (b.campo or "") + b.mensaje
               for b in b01.bloqueos
               if b.etapa == servicio.ETAPA_TRAMO_ALIVIO)


def test_los_tramos_superpuestos_se_avisan(tmp_path):
    """
    B-01 declara su tramo de progresivas mayores hasta 2+600 y B-02 (2+550)
    no declara su inicio: el tramo de B-02 va de B-01 a B-02 y los dos
    comparten 100 m. Y el de B-01 pasa por B-02.
    """
    puntos = {"B-01": {"S_cuneta": 0.008, "inicio_tramo_cuneta_km": 2.40,
                       "fin_tramo_cuneta_km": 2.60},
              "B-02": {"S_cuneta": 0.008}}
    informe = _correr(tmp_path, puntos, filas_extra=[("B-02", "2+550")])
    b01, b02 = _punto(informe, "B-01"), _punto(informe, "B-02")
    assert any("tramos de cuneta superpuestos" in a and "100.0 m" in a
               for a in b02.avisos())
    assert any("pasa por B-02" in a for a in b01.avisos())


# ===========================================================================
# 5. Sin el criterio, la Fase 10 es la de antes
# ===========================================================================

def _firma_fase_10(punto):
    """Lo que la Fase 10 publica del punto, texto incluido."""
    verifs = tuple((v.codigo, v.cumple, v.valor_obtenido, v.valor_admisible,
                    v.paso.que, v.paso.nota_del_proyecto)
                   for _f, v in punto.verificaciones()
                   if v.codigo in (CODIGO_VB1, CODIGO_VB2))
    pasos = tuple((p.fundamento_id, p.que, p.formula, p.nota_del_proyecto,
                   tuple((m.simbolo, m.valor, m.procedencia)
                         for m in p.sustitucion))
                  for p in punto.espaciamiento.pasos)
    return verifs, pasos, punto.avisos()


def test_sin_el_criterio_la_fase_10_es_la_de_la_cuneta(tmp_path):
    puntos = {"B-01": {"S_cuneta": 0.008, "inicio_tramo_cuneta_km": 2.30,
                       "ancho_tributario_m": 12.0}}
    sin = _correr(tmp_path, puntos)
    usados = set(sin.contexto.criterios_usados)
    assert not usados & set(CRITERIOS_QUE_SE_TOCAN)
    b01 = _punto(sin)
    assert isinstance(b01.aporte_alivio.capacidad, CapacidadCuneta)
    assert b01.tramo_alivio_mayor is None and b01.aporte_alivio_mayor is None
    # El JSON del punto no cambia de forma.
    p = next(x for x in cli.informe_json(sin)["puntos"] if x["id"] == "B-01")
    assert not set(CLAVES_NUEVAS_DEL_PUNTO) & set(p)
    assert "profundidad_m" in p["aporte_alivio"]["capacidad"]
    assert "lado" not in p["aporte_alivio"] and "lado" not in p["tramo_alivio"]
    # Declarar «cuneta» no mueve nada: solo registra el criterio.
    ca.establecer_valor_dinamico(M10.CRITERIO_TIPO_DRENAJE, M10.TIPO_CUNETA)
    con = _correr(tmp_path, puntos)
    assert _firma_fase_10(_punto(con)) == _firma_fase_10(b01)
    assert set(con.contexto.criterios_usados) - usados == {
        M10.CRITERIO_TIPO_DRENAJE}


def test_sin_fin_declarado_el_aviso_del_lado_mayor_sigue(tmp_path):
    puntos = {"B-01": {"S_cuneta": 0.008, "inicio_tramo_cuneta_km": 2.30}}
    b01 = _punto(_correr(tmp_path, puntos))
    assert any("del lado de progresivas mayores de B-01" in a
               and "no hay obra que cierre el tramo" in a
               for a in b01.avisos())
    assert _verif(b01, CODIGO_VB1_MAYOR) is None


def test_los_criterios_del_bordillo_son_de_perfil_y_la_corrida_los_invoca(
        tmp_path):
    """
    Lo que `tests/test_nivel_medido.py` no puede medir con sus corridas de
    archivo (el tipo de archivo es la cuneta): una corrida de PERFIL con el
    bordillo declarado invoca los tres, y los tres son de perfil.
    """
    _declarar_bordillo(uso=0.85)
    informe = _correr(tmp_path, _bordillo_b01(0.058))
    assert set(CRITERIOS_QUE_SE_TOCAN) <= set(informe.contexto.criterios_usados)
    for clave in CRITERIOS_QUE_SE_TOCAN:
        assert ca.CRITERIOS[clave].nivel == ca.NIVEL_PERFIL
    assert ca.CRITERIOS[M10.CRITERIO_TIPO_DRENAJE].opcional
    assert ca.CRITERIOS[M10.CRITERIO_USO_MAX_BORDILLO].opcional
    assert not ca.CRITERIOS[M10.CRITERIO_SECCION_BORDILLO].opcional
