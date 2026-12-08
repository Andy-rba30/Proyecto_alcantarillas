# -*- coding: utf-8 -*-
"""
--- aud2 M-01 --- La memoria de un expediente cerrado se llamaba «TANTEO».

La segunda auditoria Fable (07/12, M-01) leyo en la seccion 4 de la memoria
«Es un TANTEO, valido para explorar y no para entregar» sobre la sesion de
entrega, y vio que `criterios_pisados_en_caliente` contaba como pisado un
override IGUAL al archivo ('acceso_mantenimiento_v2b'). Estas pruebas fijan:

  * un override igual al archivo no es pisado; se nombra aparte;
  * una declaracion de sesion con procedencia y fecha es entregable y la
    memoria la imprime con su procedencia, sin «TANTEO»;
  * sin procedencia sigue siendo tanteo;
  * la sesion JSON trae `procedencias` en la forma minima documentada en
    `docs/manual_usuario.md` (fecha y nota), y una procedencia que habla de
    otro valor se rechaza.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from src import criterios_adoptados as ca
from src import declaracion as dec
from src.modulos import M11_reporte as M11
from tests.apoyo.aproximacion import REL_TRANSPORTE
from tests.test_cierre_expediente import informe  # noqa: F401  (fixture)

RAIZ = Path(__file__).resolve().parents[1]
IGUAL = "acceso_mantenimiento_v2b"
PISADO = "talud_terraplen"
RELLENO = "phi_relleno_trasdos"


def test_un_override_igual_al_archivo_no_es_pisado():
    ca.establecer_valor_dinamico(IGUAL, ca.CRITERIOS[IGUAL].valor)
    assert IGUAL not in ca.criterios_pisados_en_caliente()
    assert IGUAL in ca.criterios_declarados_iguales_al_archivo()
    otro = next(v for v in ca.CRITERIOS[PISADO].sensibilidad
                if not ca.mismo_valor(v, ca.CRITERIOS[PISADO].valor))
    ca.establecer_valor_dinamico(PISADO, otro)
    assert PISADO in ca.criterios_pisados_en_caliente()
    assert PISADO not in ca.criterios_declarados_iguales_al_archivo()


def test_mismo_valor_tolera_flotantes_y_formas_de_json():
    assert ca.mismo_valor(1.0, 1.0 + 1e-12)
    assert ca.mismo_valor([[1.2, 0.9]], ((1.2, 0.9),))
    assert ca.mismo_valor({600: 0.1}, {"600": 0.1})
    assert not ca.mismo_valor(1.0, 1.1)
    assert not ca.mismo_valor({"a": 1}, {"a": 1, "b": 2})


def test_la_sesion_trae_procedencias_en_la_forma_minima_documentada():
    estado = {"valores": {RELLENO: 34.0},
              "procedencias": {RELLENO: {
                  "fecha": "2026-12-07",
                  "nota": "adoptado por el proyectista; sin ensayo"}}}
    r = dec.restaurar_sesion(estado, sustituir=False)
    assert RELLENO in r.restaurados and not r.rechazados
    p = dec.procedencia_de(RELLENO)
    assert p.clave == RELLENO and p.modo == "libre"
    assert p.valor == pytest.approx(34.0, rel=REL_TRANSPORTE)
    assert dec.procedencia_entregable(p)
    # El formato esta documentado donde dice el docstring.
    manual = (RAIZ / "docs" / "manual_usuario.md").read_text(encoding="utf-8")
    assert "Procedencias de los criterios de la sesión" in manual
    assert '"procedencias": {' in manual


def test_una_procedencia_de_otro_valor_se_rechaza_y_el_valor_queda():
    estado = {"valores": {RELLENO: 34.0},
              "procedencias": {RELLENO: {"fecha": "2026-12-07",
                                         "nota": "x", "valor": 30.0}}}
    r = dec.restaurar_sesion(estado, sustituir=False)
    assert RELLENO in r.restaurados
    assert [c for c, _ in r.rechazados] == [RELLENO]
    assert dec.procedencia_de(RELLENO) is None
    assert ca.valor(RELLENO) == pytest.approx(34.0, rel=REL_TRANSPORTE)


def test_sin_fecha_o_sin_nota_no_es_entregable():
    base = dec.Procedencia(clave=RELLENO, modo="libre", valor=34.0,
                           fecha="2026-12-07", nota="adoptado")
    assert dec.procedencia_entregable(base)
    assert not dec.procedencia_entregable(replace(base, fecha=""))
    assert not dec.procedencia_entregable(replace(base, nota=""))
    assert dec.procedencia_entregable(replace(base, nota="", cita="EG-2013"))
    assert not dec.procedencia_entregable(None)


def _bloque(informe, procedencias):
    contexto = replace(informe.contexto, procedencias=procedencias)
    return M11.bloque_pendientes((), (), contexto,
                                 alcance=informe.alcance)


def test_sin_procedencias_lo_pisado_es_tanteo_y_lo_igual_no(informe):
    contexto = informe.contexto
    assert IGUAL in contexto.declarados_en_caliente
    assert IGUAL not in contexto.pisados_en_caliente
    html = _bloque(informe, {})
    assert "TANTEO" in html
    assert "mismo valor" in html and f"<code>{IGUAL}</code>" in html
    # El igual no esta en la tabla de los pisados.
    pisados = html[html.index("PISADOS en esta corrida"):]
    assert f"<code>{IGUAL}</code>" not in pisados


def test_con_procedencia_y_fecha_la_declaracion_es_entregable(informe):
    contexto = informe.contexto
    procedencias = {
        c: dec.Procedencia(clave=c, modo="libre",
                           valor=contexto.valor_efectivo(c),
                           fecha="2026-12-07",
                           nota=f"procedencia de prueba de {c}")
        for c in contexto.declarados_en_caliente}
    html = _bloque(informe, procedencias)
    assert "TANTEO" not in html
    assert "con procedencia y fecha" in html
    assert "procedencia de prueba de talud_terraplen" in html
