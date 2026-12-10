# -*- coding: utf-8 -*-
"""
--- aud2 B-01 --- «Expediente cerrado: si» con verificaciones no evaluadas.

La segunda auditoria Fable (07/12, B-01) encontro que el titular decia «si»
y la memoria remataba «se lee sin reservas de alcance» en una corrida con 58
E4/E5 sin evaluar, 29 socavaciones sin estimar y 58 contrastes de velocidad
sin hacer, y con una proteccion fuera de la Tabla 10.1 de HEC-14 que salia
como aviso («la salida pide un disipador»). Estas pruebas fijan:

  * `Informe.cerrado` NO cambia de semantica;
  * las condiciones del cierre se cuentan y se nombran, cada una con el dato
    que la levanta, en la CLI, el JSON y la memoria;
  * «sin reservas de alcance» solo sale con cero condiciones;
  * E4/E5 se dicen «diferidas al estudio de suelos (fuera del alcance del
    programa)», no «al expediente»;
  * una piedra fuera de la Tabla 10.1 es un metodo no evaluable.

Usa el expediente de dos obras de `tests/test_cierre_expediente.py`.
"""

from __future__ import annotations

from dataclasses import replace

import pytest

import cli
from src import servicio
from src.modelos import MetodoNoEvaluableError, SeccionCircular
from src.modulos import M6_proteccion as M6
from src.modulos import M11_reporte as M11
from tests.test_cierre_expediente import informe  # noqa: F401  (fixture)
from tests.test_t8_correcciones import (  # noqa: F401  (fixtures)
    _tubo_lleno, corrida_base, resultado_a01)


def test_cerrado_no_cambia_de_semantica_y_las_condiciones_se_cuentan(informe):
    assert informe.cerrado is True
    condiciones = informe.condiciones_del_cierre()
    # Las dos obras: licuefaccion con mitigacion no verificada (M-04),
    # velocidad de salida y de entrada, socavacion y E4/E5 de los dos
    # cabezales, por obra; y, del proyecto, la durabilidad sin ensayos
    # (auditoria Fable 09/12, M-8) y la fila 3.2 de los tableros (M-09).
    assert len(condiciones) == 14
    clases = {c.clase for c in condiciones}
    assert clases == {servicio.CONDICION_LICUEFACCION,
                      servicio.CONDICION_TABLERO,
                      servicio.CONDICION_DURABILIDAD,
                      servicio.CONDICION_VELOCIDAD_SALIDA,
                      servicio.CONDICION_VELOCIDAD_ENTRADA,
                      servicio.CONDICION_SOCAVACION,
                      servicio.CONDICION_ESTABILIDAD_GLOBAL}
    assert informe.resumen().condiciones == 14
    for c in condiciones:
        if c.clase in (servicio.CONDICION_TABLERO,
                       servicio.CONDICION_DURABILIDAD):
            assert c.punto is None
            continue
        assert c.punto in {"0+200", "1+100"}
        assert c.dato.startswith("'"), c


# --- auditoria Fable 09/12 (M-8 y m-11) --- lo que el contador callaba.

def _velocidad(informe_punto, **pieza):
    from types import SimpleNamespace as N
    ip = replace(informe_punto, proteccion=None, proteccion_entrada=N(**pieza))
    return [c for c in ip.condiciones_del_cierre()
            if c.clase == servicio.CONDICION_VELOCIDAD_ENTRADA]


def test_la_velocidad_de_entrada_que_no_concluye_es_condicion(informe):
    """Con los dos datos declarados: sin velocidad publicada o con un
    contraste que no concluye hay condicion; con uno hecho, no."""
    from types import SimpleNamespace as N
    ip = informe.puntos[0]
    kw = dict(faltan_para_el_contraste=())
    (c,) = _velocidad(ip, velocidad_admisible=None, **kw)
    assert "no publica la velocidad" in c.que
    (c,) = _velocidad(ip, velocidad_admisible=N(concluyente=False), **kw)
    assert "no concluye" in c.que
    assert not _velocidad(ip, velocidad_admisible=N(concluyente=True), **kw)


def test_el_portico_sin_el_ascenso_del_freatico_es_una_condicion(informe):
    """Una del proyecto, con las obras que alcanza, y no una por obra."""
    from types import SimpleNamespace as N
    from src.modulos import M8_estructural as M8

    def con(avisos):
        return replace(informe, puntos=tuple(
            replace(p, estructural=N(portico=N(avisos=avisos)))
            for p in informe.puntos))

    def las(i):
        return [c for c in i._condiciones_del_proyecto()
                if c.clase == servicio.CONDICION_NF_ESTACIONAL]
    (c,) = las(con((f"{M8.AVISO_NIVEL_SIN_ASCENSO} -- el agua ...",)))
    assert c.punto is None and "2 obras: 0+200, 1+100" in c.que
    assert c.dato.startswith("'margen_estacional_nf_v7_m'")
    assert not las(con(("otro aviso",)))


def test_el_titular_dice_si_con_n_condiciones_y_las_lista(informe):
    titular = informe.titular_del_cierre()
    assert titular.startswith("si, con 14 condiciones (")
    assert "4 E4/E5 sin evaluar (falta 'estabilidad_global_declarada')" in titular
    assert "2 socavacion a la salida sin estimar" in titular
    assert "'tipo_terreno_receptor'" in titular
    lineas = cli._lineas_resumen(informe)
    assert f"Expediente cerrado      : {titular}" in lineas


def test_sin_condiciones_el_titular_es_si_a_secas(informe, monkeypatch):
    monkeypatch.setattr(servicio.InformePunto, "condiciones_del_cierre",
                        lambda self: ())
    monkeypatch.setattr(servicio.Informe, "_condiciones_de_los_tableros",
                        lambda self: ())
    monkeypatch.setattr(servicio.Informe, "_condiciones_del_proyecto",
                        lambda self: ())
    assert informe.titular_del_cierre() == "si"
    assert informe.resumen().condiciones == 0
    html = M11.bloque_alcance(informe)
    assert "sin reservas de alcance" in html


def test_con_condiciones_la_memoria_no_dice_sin_reservas(informe):
    html = M11.bloque_alcance(informe)
    assert M11.bloque_condiciones(informe) in html
    assert "sin reservas de alcance" not in html
    assert "con 14 condiciones" in html
    assert "estabilidad_global_declarada" in html
    estado = M11.estado_del_expediente(informe, "los bloques 1 y 4")
    assert "con 14 condiciones" in estado


def test_el_bloque_de_la_cli_lista_cada_condicion_con_su_dato(informe):
    lineas = cli._lineas_condiciones(informe)
    assert lineas[1] == "CONDICIONES DEL CIERRE"
    cuerpo = [ln for ln in lineas if ln.startswith(cli.SANGRIA + "[")]
    assert len(cuerpo) == 14
    assert all("(falta " in ln for ln in cuerpo)


def test_el_json_lleva_el_titular_y_las_condiciones(informe):
    datos = cli.informe_json(informe)
    exp = datos["expediente"]
    assert exp["cerrado"] is True
    assert exp["titular"] == informe.titular_del_cierre()
    assert len(exp["condiciones_del_cierre"]) == 14
    assert {"punto", "clase", "que", "dato"} == set(
        exp["condiciones_del_cierre"][0])
    por_punto = {p["id"]: p["verificaciones_no_evaluadas"]
                 for p in datos["puntos"]}
    assert len(por_punto["0+200"]) == 6 and len(por_punto["1+100"]) == 6


def test_e4_e5_se_difieren_al_estudio_de_suelos_y_no_al_expediente(informe):
    html = "".join(M11.memoria_de_punto(p) for p in informe.puntos)
    assert "diferidas al estudio de suelos (fuera del alcance del programa)" \
        in html
    assert "diferidas al expediente" not in html
    assert "diferida al expediente" not in html


def test_una_condicion_ya_bloqueada_no_se_cuenta_dos_veces(informe):
    """
    E4/E5 pendientes de la fila de phi ('fila_phi_estabilidad_global') son
    un BLOQUEO del punto, no una condicion: no se cuentan dos veces.
    """
    punto = informe.puntos[0]
    estabilidad = tuple(
        replace(e, pendientes_por_criterio=tuple(
            (c, "fila_phi_estabilidad_global") for c, _ in e.pendientes))
        for e in punto.cabezal.estabilidad)
    otro = replace(punto, cabezal=replace(punto.cabezal,
                                          estabilidad=estabilidad))
    assert not [c for c in otro.condiciones_del_cierre()
                if c.clase == servicio.CONDICION_ESTABILIDAD_GLOBAL]
    assert [c for c in punto.condiciones_del_cierre()
            if c.clase == servicio.CONDICION_ESTABILIDAD_GLOBAL]


# ---------------------------------------------------------------------------
# «La salida pide un disipador» es un metodo no evaluable
# ---------------------------------------------------------------------------

def test_fuera_de_la_tabla_10_1_la_proteccion_es_metodo_no_evaluable(
        resultado_a01):
    """
    El caso del auditor de T-8 (test_t8_correcciones): D50 de la Ec. (10.4)
    = 1.19 m, fuera de la Tabla 10.1. `proteccion_salida` lo calcula y la
    puerta de la corrida lo detiene.
    """
    r = _tubo_lleno(resultado_a01, D=1.0, Q=6.0, TW=0.4, V=2.0)
    p = M6.proteccion_salida(V=r.V_salida, resultado=r,
                             seccion=SeccionCircular(1.0))
    assert p.fuera_de_la_tabla_10_1
    with pytest.raises(MetodoNoEvaluableError) as exc:
        M6.exigir_proteccion_dentro_de_la_tabla(p, "X-01")
    texto = str(exc.value)
    assert "HEC-14" in texto and "X-01" in texto
    assert "disipador" in exc.value.procedimiento


def test_dentro_de_la_tabla_la_puerta_no_toca_la_proteccion(informe):
    for p in informe.puntos:
        if p.proteccion is not None:
            assert not p.proteccion.fuera_de_la_tabla_10_1
            assert M6.exigir_proteccion_dentro_de_la_tabla(p.proteccion) \
                is p.proteccion
