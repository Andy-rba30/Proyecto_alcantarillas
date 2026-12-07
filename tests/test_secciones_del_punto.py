"""
tests/test_secciones_del_punto.py
=================================
Cierre C1 (auditoria del 2026-12-06, bloqueante B2): la SERIE O SECCION DE
MARCO DECLARADA POR LA OBRA (`secciones_cajon_del_punto` en --datos-externos,
`puntos.<id>`), con su motivo obligatorio. Hasta aqui la serie del marco era
solo el criterio global 'secciones_cajon_normalizadas', y las obras que el
proyectista fija en otra seccion salian de corridas sueltas con el criterio
cambiado.

Lo que se fija:
  (a) una obra con una serie de un par se dimensiona con ese par;
  (b) las demas obras de la MISMA corrida siguen con la serie del proyecto, y
      el criterio no queda alterado al terminar (sin fugas entre puntos);
  (c) forma invalida, pares repetidos o motivo vacio -> `DatoInvalidoError`
      con el campo; y la serie en una obra de tubos, tambien;
  (d) la memoria, la tabla de diseño, el JSON y el resumen CSV dicen
      «declarada por la obra» con el motivo;
  (e) sin la clave nada cambia (la linea base lo vigila; aqui, que el
      material del catalogo sale igual);
  (f) una serie declarada que no cumple deja `DisenoNoFactibleError`: la obra
      NO cae en silencio a la serie del proyecto.
"""

from __future__ import annotations

import csv
import io
import json
import shutil
from dataclasses import replace
from pathlib import Path

import pytest

from src import criterios_adoptados as ca
from src import servicio
from src.modelos import (DatoInvalidoError, Familia, FormaSeccion,
                         OpcionesDeObra, TipoDeBloqueo, TipoMaterial)
from src.modulos import M2_material as M2
from tests.apoyo.aproximacion import REL_TRANSPORTE
from tests.test_M2_material import punto_a, puntos  # noqa: F401 (fixtures)


def _misma_serie(serie, *pares) -> bool:
    """La serie (B, H) es la de `pares`, par a par, con REL_TRANSPORTE."""
    serie = tuple(serie)
    return len(serie) == len(pares) and all(
        tuple(a) == pytest.approx(b, rel=REL_TRANSPORTE)
        for a, b in zip(serie, pares))

CLAVE = "secciones_cajon_del_punto"
# Las secciones de prueba, con nombre: se comparan con `_misma_serie`
# (pytest.approx con tolerancia nombrada), nunca con `==`.
B15_H09 = (1.5, 0.9)
B20_H08 = (2.0, 0.8)
B03_H02 = (0.3, 0.2)
MOTIVO = "margen de nivel (prueba): la menor de la serie queda justa"


def _externos(por_punto):
    return servicio.DatosExternos(
        {}, {pid: {k: servicio._dato_externo(k, v, "prueba")
                   for k, v in d.items()}
             for pid, d in por_punto.items()})


# --------------------------------------------------------------------------
# (c) La puerta
# --------------------------------------------------------------------------

def test_la_puerta_normaliza_la_serie_y_el_motivo():
    dato = servicio._dato_externo(
        CLAVE, {"serie": [[1.5, 0.9]], "motivo": f"  {MOTIVO} "}, "prueba")
    assert _misma_serie(dato.valor["serie"], B15_H09)
    assert dato.valor["motivo"] == MOTIVO
    assert CLAVE in servicio.CLAVES_EXTERNAS
    assert CLAVE in servicio.CLAVES_OBJETO
    assert set(servicio.familias_que_usan(CLAVE)) == set(Familia)


@pytest.mark.parametrize("malo", [
    [[1.5, 0.9]],                                   # sin objeto
    {"serie": [[1.5, 0.9]]},                        # sin motivo
    {"serie": [[1.5, 0.9]], "motivo": "   "},       # motivo vacio
    {"serie": [[1.5, 0.9]], "motivo": 3},           # motivo no texto
    {"motivo": MOTIVO},                             # sin serie
    {"serie": [1.5, 0.9], "motivo": MOTIVO},        # un par sin anidar
    {"serie": "1.5x0.9", "motivo": MOTIVO},         # texto
    {"serie": [], "motivo": MOTIVO},                # vacia
    {"serie": [[1.5, -0.9]], "motivo": MOTIVO},     # negativo
    {"serie": [[1.5, 0.9], [1.5, 0.9]], "motivo": MOTIVO},   # repetido
    {"serie": [[1.5, 0.9]], "motivo": MOTIVO, "otro": 1},    # campo de mas
])
def test_la_puerta_rechaza_la_serie_mal_declarada(malo):
    with pytest.raises(DatoInvalidoError) as exc:
        servicio._dato_externo(CLAVE, malo, "prueba")
    assert exc.value.campo == CLAVE


def test_la_serie_en_una_obra_de_tubos_es_dato_invalido(punto_a):
    declarada = {"serie": [[1.5, 0.9]], "motivo": MOTIVO}
    with pytest.raises(DatoInvalidoError) as exc:
        servicio.opciones_de_la_obra(
            punto_a, _externos({punto_a.id: {CLAVE: declarada}}))
    assert exc.value.campo == CLAVE
    # Con el marco declarado, se reparte a la obra.
    opciones = servicio.opciones_de_la_obra(punto_a, _externos({punto_a.id: {
        CLAVE: declarada, "conducto_marco_del_punto": True}}))
    assert _misma_serie(opciones.secciones_cajon, B15_H09)
    assert opciones.motivo_secciones_cajon == MOTIVO


def test_la_guardia_de_la_serie_es_la_del_criterio_con_el_campo_de_la_obra():
    assert _misma_serie(M2.pares_de_cajon([[1.5, 0.9]], CLAVE), B15_H09)
    with pytest.raises(DatoInvalidoError) as exc:
        M2.pares_de_cajon([[1.5, 0.9], [1.5, 0.9]], CLAVE)
    assert exc.value.campo == CLAVE
    with pytest.raises(DatoInvalidoError) as exc:
        M2.pares_de_cajon("1.5x0.9", "secciones_cajon_normalizadas")
    assert exc.value.campo == "secciones_cajon_normalizadas"


# --------------------------------------------------------------------------
# (e) El material del catalogo
# --------------------------------------------------------------------------

def test_sin_declarar_el_material_es_el_del_catalogo(punto_a):
    marco = replace(punto_a, opciones=OpcionesDeObra(conducto_marco=True))
    (m,) = M2.materiales_candidatos(marco)
    assert m == M2.catalogo(TipoMaterial.CONCRETO_REFORZADO,
                            forma=FormaSeccion.RECTANGULAR)
    assert m.secciones_cajon == () and M2.origen_de_la_seccion(m) == \
        M2.ORIGEN_SERIE_DEL_PROYECTO


def test_con_la_serie_el_material_la_lleva_y_no_lee_el_criterio(punto_a):
    marco = replace(punto_a, opciones=OpcionesDeObra(
        conducto_marco=True, secciones_cajon=((2.0, 0.8),),
        motivo_secciones_cajon=MOTIVO))
    (m,) = M2.materiales_candidatos(marco)
    assert m == M2.catalogo_de_la_obra(TipoMaterial.CONCRETO_REFORZADO,
                                       FormaSeccion.RECTANGULAR, marco)
    assert M2.clave_de_la_serie(m) == CLAVE
    assert M2.clave_de_la_serie(None) == "secciones_cajon_normalizadas"
    assert _misma_serie(M2.progresion_de_cajon(m), B20_H08)
    assert m.D_max == pytest.approx(B20_H08[1], rel=REL_TRANSPORTE)
    assert m.D_max_criterio == CLAVE
    assert M2.origen_de_la_seccion(m) == M2.ORIGEN_DECLARADA_POR_LA_OBRA
    primera = M2.siguiente_seccion(m)
    assert _misma_serie(((primera.B, primera.H),), B20_H08)
    assert M2.siguiente_seccion(m, primera) is None
    # El paso de la progresion dice que la seccion es de la obra.
    (prog,) = [p for p in m.pasos if p.fundamento_id == "F3.SECCION_CANAL"]
    assert "DECLARADA por la obra" in prog.nota_del_proyecto
    assert MOTIVO in prog.nota_del_proyecto
    # Y la serie del proyecto sigue intacta para cualquier otro.
    assert not _misma_serie(M2.progresion_de_cajon(), B20_H08)


# --------------------------------------------------------------------------
# (a), (b), (d), (f): una corrida con tres marcos
# --------------------------------------------------------------------------

@pytest.fixture(scope="module")
def corrida(tmp_path_factory):
    """La corrida de referencia `hidrologia_calculada` reducida a su marco
    C-01, repetido tres veces: C-01 declara una seccion mayor, C-02 no
    declara nada y C-03 declara una que no cumple."""
    from src import indice_formulas as idx
    ref = next(c for c in idx.CORRIDAS_DE_REFERENCIA
               if c.nombre == "hidrologia_calculada")
    carpeta = tmp_path_factory.mktemp("secciones_del_punto")
    for nombre in ("sitio.json", "declaraciones.json"):
        if ref.carpeta.joinpath(nombre).exists():
            shutil.copy(ref.carpeta / nombre, carpeta / nombre)
    filas = list(csv.reader(io.StringIO(
        ref.csv.read_text(encoding="utf-8"))))
    cabecera, c01 = filas[0], next(f for f in filas if f[0] == "C-01")
    salida = io.StringIO()
    escritor = csv.writer(salida, lineterminator="\n")
    escritor.writerow(cabecera)
    for i, pid in enumerate(("C-01", "C-02", "C-03")):
        fila = list(c01)
        fila[0] = pid
        fila[1] = f"3+{100 + 10 * i:03d}"
        escritor.writerow(fila)
    carpeta.joinpath("puntos.csv").write_text(salida.getvalue(),
                                              encoding="utf-8")
    externos = json.loads(ref.externos.read_text(encoding="utf-8"))
    base = externos["puntos"]["C-01"]
    externos["puntos"] = {
        "C-01": dict(base, **{CLAVE: {"serie": [[1.5, 0.9]],
                                      "motivo": MOTIVO}}),
        "C-02": dict(base),
        "C-03": dict(base, **{CLAVE: {"serie": [[0.3, 0.2]],
                                      "motivo": "una que no cumple"}}),
    }
    carpeta.joinpath("externos.json").write_text(json.dumps(externos),
                                                 encoding="utf-8")

    class _Aqui(type(ref)):
        @property
        def carpeta(self):
            return carpeta

        @property
        def cuencas(self):
            return None

        @property
        def estacion(self):
            return None

    serie_antes = ca.valor_si_declarado("secciones_cajon_normalizadas")
    informe = idx.correr_referencia(_Aqui(ref.nombre, ref.alcance,
                                          ref.rotulo))
    return informe, serie_antes


def _punto(informe, pid):
    return next(p for p in informe.puntos if p.punto.id == pid)


def test_a_la_obra_se_dimensiona_con_su_seccion(corrida):
    informe, _ = corrida
    c01 = _punto(informe, "C-01")
    assert c01.dimensionado
    assert _misma_serie(((c01.resultado.seccion.B, c01.resultado.seccion.H),), B15_H09)
    assert _misma_serie(c01.resultado.material.secciones_cajon, B15_H09)
    assert any(CLAVE in a and MOTIVO in a for a in c01.avisos_de_expediente)


def test_b_las_demas_obras_siguen_con_la_serie_del_proyecto(corrida):
    informe, serie_antes = corrida
    c02 = _punto(informe, "C-02")
    assert c02.dimensionado
    assert c02.resultado.material.secciones_cajon == ()
    primera = M2.progresion_de_cajon()[0]
    assert _misma_serie(((c02.resultado.seccion.B, c02.resultado.seccion.H),),
                        primera)
    assert ca.valor_si_declarado("secciones_cajon_normalizadas") == \
        serie_antes


def test_f_la_serie_que_no_cumple_no_cae_a_la_del_proyecto(corrida):
    informe, _ = corrida
    c03 = _punto(informe, "C-03")
    assert not c03.dimensionado
    (b,) = [b for b in c03.bloqueos if b.fase == servicio.FASE_DISENO]
    assert b.tipo is TipoDeBloqueo.DISENO_NO_FACTIBLE
    # Ningun escalon de la serie del proyecto se probo en esa obra.
    secciones = {(p.seccion.B, p.seccion.H) for p in c03.traza}
    assert len(secciones) == 1
    assert _misma_serie(secciones, B03_H02)


def test_d_la_memoria_el_json_y_el_resumen_lo_dicen(corrida):
    import cli
    from src.modulos import M11_reporte as M11
    informe, _ = corrida
    texto = M2.texto_de_la_serie_declarada(((1.5, 0.9),), MOTIVO)
    assert "declarada por la obra".lower() in texto.lower()
    c01 = _punto(informe, "C-01")
    import html as _html
    memoria = M11.memoria_html(informe)
    # Dos veces: en la tabla de diseño y en el paso de la progresion.
    assert memoria.count(_html.escape(texto)) >= 2
    datos = json.loads(json.dumps(cli.informe_json(informe)))
    d01 = next(p for p in datos["puntos"] if p["id"] == "C-01")
    declarada = d01["diseno"]["seccion_declarada"]
    assert declarada["origen"] == "declarada por la obra"
    assert declarada["motivo"] == MOTIVO and declarada["texto"] == texto
    assert _misma_serie(declarada["serie"], B15_H09)
    d02 = next(p for p in datos["puntos"] if p["id"] == "C-02")
    assert "seccion_declarada" not in d02["diseno"]
    filas = {f[0]: f for f in (M11._fila_resumen_csv(p)
                               for p in informe.puntos)}
    i = M11.COLUMNAS_RESUMEN_CSV.index("origen_seccion")
    assert filas["C-01"][i] == "declarada por la obra"
    assert filas["C-02"][i] == "serie del proyecto"
    assert filas["C-03"][i] == ""
    assert c01.resultado.material.D_max_criterio == CLAVE
