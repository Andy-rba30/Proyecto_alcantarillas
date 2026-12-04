"""
tests/test_ext6_registro_normativo.py
=====================================
La aceptacion de EXT-6, el cluster «registro normativo» del dictamen de la
auditoria externa (EXT-N-01, EXT-N-02, EXT-N-03, EXT-N-04, PC-23, PC-26,
PC-30 y el resto de EXT-G-03). Se escribieron PRIMERO, en rojo con
`xfail(strict=True)`, con la expectativa de la fuente o del invariante como
oraculo -- nunca la salida que el codigo daba --, y se liberaron al corregir.

Lo que cada bloque acredita, y contra que:

  1. DG-2018 es una Fuente PRESENTE: sha1, 285 paginas y paginacion MEDIDAS
     (284 de las 285 paginas confirman el desfase +1; la PDF 1 es la
     caratula sin numero), con la RD que la aprueba verificada y sus tres
     citas del 304.07 --el requisito juridico [N] de V5-- mas la Tabla
     304.09 transcrita entera.
  2. La guardia que faltaba (PC-23): todo PDF de `normas/` es una Fuente
     presente o esta censado en `PRESENTES_SIN_REGISTRAR` con motivo y sha1.
     T17 solo vigilaba el sentido inverso.
  3. El RNGIV que el DG-2018 §304.07.01 remite, y las dos normas de cajon
     prefabricado que AASHTO LRFD nombra, entran al censo de AUSENTES. (El
     RNGIV salio de el en N2 del plan 12: es presente, y el test de este
     bloque lo dice con lo que el ejemplar imprime.)
  4. Las citas de alcance de las tres normas de producto (M 170M, M 36, A760)
     y las de E.060 11.10 que EXT-7 necesita.
  5. La norma de producto va por (material, forma): un marco vaciado in situ
     no lleva la norma de un tubo (EXT-N-03).
  6. La eleccion de edicion se parte en fuente legal y fuentes tecnicas
     (EXT-N-01, PC-26), y la vigencia deja de ser una marca en prosa.
  7. Los textos que la memoria imprime dicen lo que el registro acredita:
     179 y no 178 (PC-30), «una geometria con n_max y dos velocidades», la
     columna «TR de diseño» de la tabla de la v8 y no de la Tabla Nº 02, y
     las dos bases de la friccion (47.7 % sobre el termino, 9.6 % sobre H).
"""

from pathlib import Path

import pytest

from src import constantes_normativas as CN
from src import criterios_adoptados as ca
from src.modelos import FormaSeccion, TipoMaterial
from src.normativa import citas as ci
from src.normativa import discrepancias as di
from src.normativa import fuentes as fu
from src.normativa import fundamentos as F
from src.normativa import registro as _registro
from src.normativa.esquema import Caracter, Corrida, ErrorDeRegistro
from src.normativa.extraccion import sha1_de
from src.tolerancias import TOL_UMBRAL_NORMATIVO

RAIZ = Path(__file__).resolve().parents[1]

NORMAS = RAIZ / "normas"


@pytest.fixture(scope="module")
def reg():
    return _registro.construir()


# ===========================================================================
# 1. DG-2018 como Fuente presente (EXT-N-02, EXT-N-04)
# ===========================================================================

def test_dg2018_es_una_fuente_presente_medida():
    f = fu.FUENTES["DG2018"]
    assert "DG2018" not in fu.FUENTES_AUSENTES
    assert not f.ausente
    assert f.sha1 == "96ea04423a7e0e7fc44b5cd5d8824d6166a8e816"
    assert f.paginas_pdf == 285
    # MEDIDO, no supuesto: 284 de las 285 paginas imprimen «Página n-1»; la
    # PDF 1 es la caratula y no imprime numero. La PDF 199 imprime 198.
    assert f.paginacion == Corrida(desfase=1)
    assert f.paginacion.pagina_pdf("198") == 199
    assert f.texto_extraible
    assert f.resolucion == "RD 03-2018-MTC/14"
    assert f.vigencia.estado is fu.EstadoDeVigencia.CONFIRMADA
    assert f.vigencia.acto_aprobatorio == "RD 03-2018-MTC/14"


def test_las_tres_citas_del_304_07_estan_en_sus_paginas(reg):
    generalidades = reg.cita("DG2018.304.07.01")
    assert generalidades.pagina_impresa == "198" and generalidades.pagina_pdf == 199
    assert "034-2008-MTC" in generalidades.texto_literal.texto
    assert generalidades.caracter is Caracter.DEFINICION

    ancho = reg.cita("DG2018.304.07.02")
    assert ancho.pagina_impresa == "198" and ancho.pagina_pdf == 199
    assert "anchos mínimos" in ancho.texto_literal.texto
    assert ancho.caracter is Caracter.EXIGENCIA

    incremento = reg.cita("DG2018.304.07.02#INCREMENTO")
    assert incremento.pagina_impresa == "199" and incremento.pagina_pdf == 200
    assert "5.00 m" in incremento.texto_literal.texto
    assert incremento.caracter is Caracter.EXIGENCIA

    # La viñeta del drenaje es cita propia: la pagina separa los cuatro casos
    # con un glifo que la capa de texto conserva y una sola cadena no los une.
    drenaje = reg.cita("DG2018.304.07.02#INCREMENTO_DRENAJE")
    assert drenaje.pagina_pdf == 200
    assert drenaje.texto_literal.texto == "Del borde más alejado de las obras de drenaje"
    assert drenaje.caracter is Caracter.EXIGENCIA
    assert "obras de drenaje" in reg.textos_literales() or any(
        "obras de drenaje" in t for t in reg.textos_literales())


def test_la_tabla_304_09_esta_transcrita_entera_y_es_el_piso_del_derecho_de_via(reg):
    t = reg.tabla("DG2018.T304.09")
    assert t.titulo_literal == "Anchos mínimos de Derecho de Vía"
    filas = {t.clave_corta(f): f.valores["ancho_min"].minimo for f in t.filas}
    assert filas == pytest.approx({
        "autopista_primera_clase": 40.0,
        "autopista_segunda_clase": 30.0,
        "carretera_primera_clase": 25.0,
        "carretera_segunda_clase": 20.0,
        "carretera_tercera_clase": 16.0,
    }, abs=TOL_UMBRAL_NORMATIVO)
    # La vista de calculo se DERIVA de la tabla, no se copia.
    assert CN.ANCHO_MIN_DERECHO_VIA_M == pytest.approx(filas, abs=TOL_UMBRAL_NORMATIVO)
    assert CN.INCREMENTO_DERECHO_VIA_OBRAS_DRENAJE_M == pytest.approx(5.0, abs=TOL_UMBRAL_NORMATIVO)
    # Piso [N], SIN consumidor todavia: V5 se detiene antes, en el dato de
    # sitio `ancho_derecho_via_m`, y la clase de via del corredor esta vacia.
    # La tabla lo dice fila por fila en vez de fingir un consumidor.
    from src.normativa.esquema import NoUsada
    assert all(isinstance(f.uso, NoUsada) for f in t.filas)


def test_los_tres_textos_que_mentian_sobre_el_dg2018_ya_no_mienten():
    """
    EXT-N-02: «ninguna de las dos esta en normas/» (SIN_FUNDAMENTO F5.V5),
    «el DG-2018 no esta en normas/ y no se puede citar» (talud_terraplen) y
    «Sec. 4.2 y el DG-2018 exigen la condicion» (remanso_derecho_via): el
    304.07 no enuncia condicion hidraulica alguna.
    """
    # REESCRITO EN T-7b: F5.V5 dejo de ser un hueco de `SIN_FUNDAMENTO` y es
    # un `Fundamento` con citas (V5 tiene metodo declarable). Lo que EXT-N-02
    # fijaba sigue fijado, ahora sobre el fundamento y la ficha del criterio:
    # el DG-2018 se cita por su numeral, y ninguna fuente «exige» la
    # condicion hidraulica. La Ley 29338 sigue nombrada, en la fuente.
    assert "F5.V5" not in {id_ for id_, _p, _q in F.SIN_FUNDAMENTO}
    v5 = F.FUNDAMENTOS["F5.V5"]
    assert "ninguna de las dos esta" not in v5.por_que
    assert any(c.startswith("DG2018.304.07") for c in v5.citas)
    assert "Ninguna de las dos fuentes dice como se mide" in v5.por_que

    talud = ca.CRITERIOS["talud_terraplen"]
    assert "no esta en normas/" not in talud.justificacion
    assert "no esta en normas/" not in talud.resolucion.que_lo_fija
    assert "304.10" in talud.fuente and "Tabla 304.11" in talud.fuente
    assert talud.valor == pytest.approx(2.0, abs=TOL_UMBRAL_NORMATIVO)
    assert talud.sensibilidad == pytest.approx((1.5, 2.0), abs=TOL_UMBRAL_NORMATIVO)

    remanso = ca.CRITERIOS["remanso_derecho_via"]
    assert "exigen la condicion" not in remanso.justificacion
    assert "304.07" in remanso.justificacion
    assert "sin enunciar condicion hidraulica alguna" in remanso.justificacion
    # Hasta T-7b la fuente decia PENDIENTE; ahora cita el requisito juridico
    # y declara que el METODO es del proyecto. El criterio sigue SIN valor.
    assert "Ley 29338" in remanso.fuente and "304.07" in remanso.fuente
    assert "El metodo es del proyecto" in remanso.fuente
    assert remanso.valor is None

    clase = __import__("src.datos_sitio", fromlist=["DATOS_SITIO"]).DATOS_SITIO["clase_de_via"]
    assert "AUSENTE" not in clase.fuente
    assert "FUENTES_AUSENTES" not in clase.fuente


# ===========================================================================
# 2. La guardia «PDF presente sin Fuente» (PC-23)
# ===========================================================================

def _nombre_del_pdf(fuente) -> str:
    return Path(fuente.archivo_pdf).name


def test_la_app_no_versiona_ningun_PDF_de_normas():
    """
    PC-23 DESDE T-12, la mitad que mira ESTE repositorio. Hasta T-12 la
    guardia listaba `normas/` de la app y exigia que cada PDF fuera Fuente
    presente o estuviera censado, con dos excepciones que no podian estar
    alli (HEC-14 y el WSDOT, el censo `SOLO_EN_EL_REPO_NORMAS`). T-12 retiro
    los dieciocho PDF (INF-5.2.3, ficha T12-01: sha1 comprobado uno a uno
    contra el repositorio de normas antes del `git rm`) y el censo con ellos:
    lo que se protege ahora es que NINGUN PDF vuelva a versionarse aqui
    --copyright de AASHTO y ASTM--, y que no reaparezca una carpeta
    `normas/` con PDF que ninguna puerta consulta (`fuentes.ruta_pdf` solo
    mira `NORMAS_DIR`). La primera mitad se mide con `git ls-files`, que es
    lo que se versiona; sin git (un archivo exportado) esa mitad se salta.
    """
    assert not hasattr(fu, "SOLO_EN_EL_REPO_NORMAS"), (
        "el censo transitorio de T-0 se retiro con los PDF (T-12)")
    assert not hasattr(fu, "DIRECTORIO_NORMAS_DEL_REPOSITORIO"), (
        "la caida a normas/ de la app se retiro con los PDF (T-12)")
    en_la_carpeta = sorted(p.name for p in NORMAS.glob("*.pdf"))
    assert not en_la_carpeta, (
        f"normas/ de la app tiene PDF que ninguna puerta consulta: "
        f"{en_la_carpeta}. Los PDF viven en el repositorio de normas, "
        "enlazado por NORMAS_DIR (CLAUDE.md, «Donde estan los PDF de normas»)")
    import shutil
    import subprocess
    git = shutil.which("git")
    if git is None or not (RAIZ / ".git").exists():
        pytest.skip("sin git o fuera de un checkout: no se puede leer lo versionado")
    versionados = subprocess.run(
        [git, "ls-files", "--", "*.pdf", "*.PDF"], cwd=RAIZ,
        capture_output=True, text=True, encoding="utf-8", check=True).stdout.split()
    assert not versionados, (
        f"PDF versionados en el repositorio de la app: {versionados}. Los "
        "PDF de normas no se versionan aqui (copyright; INF-5.2.3)")


def test_el_repositorio_de_normas_enlazado_trae_todo_lo_que_el_registro_declara(
        monkeypatch):
    """
    La mitad de PC-23 que mira el repositorio de normas, que desde T-12 es
    la UNICA carpeta de PDF: con el enlazado por `NORMAS_DIR`, TODA fuente
    presente y todo censado tiene su PDF alli, y todo PDF de alli es Fuente
    presente o esta censado. Sin `NORMAS_DIR` no hay repositorio que mirar y
    el test se salta diciendolo: no es PyMuPDF lo que falta (esto solo lista
    archivos), es el enlace.
    """
    import os
    if not os.environ.get(fu.VARIABLE_NORMAS_DIR, "").strip():
        pytest.skip(f"{fu.VARIABLE_NORMAS_DIR} sin definir: el repositorio de "
                    "normas no esta enlazado (ver CLAUDE.md)")
    (enlazado,) = fu.directorios_de_normas()
    registrados = {_nombre_del_pdf(f) for f in fu.FUENTES.values()}
    censados = {Path(p.archivo_pdf).name for p in fu.PRESENTES_SIN_REGISTRAR.values()}
    assert not (registrados & censados), "un PDF no puede estar en los dos censos"
    del_enlazado = {p.name for p in enlazado.glob("*.pdf")}
    huerfanos = del_enlazado - registrados - censados
    assert not huerfanos, (
        f"PDF del repositorio de normas que el registro no conoce: "
        f"{sorted(huerfanos)}. O entra como Fuente presente (sha1, paginas y "
        "paginacion medidos, como N1 y N2), o se censa en "
        "PRESENTES_SIN_REGISTRAR con el motivo")
    fantasmas = (registrados | censados) - set(fu.pdf_en_disco())
    assert not fantasmas, (
        f"el registro declara PDF que no estan en el repositorio de normas: "
        f"{sorted(fantasmas)}")


def test_el_censo_de_presentes_sin_registrar_tiene_motivo_y_sha1_medido():
    assert set(fu.PRESENTES_SIN_REGISTRAR) == {
        "MSV_2017", "MDCTA_2016", "AASHTO_GREEN_BOOK_2011"}
    for p in fu.PRESENTES_SIN_REGISTRAR.values():
        assert p.por_que_no_se_registra.strip()
        assert p.que_lo_registraria.strip()
    # El sha1 se mide sobre el PDF, que desde T-12 solo esta en el repositorio
    # de normas: sin el enlace, esa mitad se salta (los textos ya se miraron).
    if not fu.directorios_de_normas():
        pytest.skip("sin NORMAS_DIR: el sha1 de los PDF censados no se "
                    "puede medir (ver CLAUDE.md)")
    for p in fu.PRESENTES_SIN_REGISTRAR.values():
        assert p.sha1 == sha1_de(fu.ruta_pdf(p)), p.id
    assert fu.PRESENTES_SIN_REGISTRAR["MSV_2017"].paginas_pdf == 461
    assert fu.PRESENTES_SIN_REGISTRAR["MDCTA_2016"].paginas_pdf == 532
    assert fu.PRESENTES_SIN_REGISTRAR["AASHTO_GREEN_BOOK_2011"].paginas_pdf == 906
    assert "016-2016-MTC/14" in fu.PRESENTES_SIN_REGISTRAR["MDCTA_2016"].resolucion


# ===========================================================================
# 3. Los ausentes nuevos: RNGIV, M 259, M 273
# ===========================================================================

def test_el_rngiv_es_presente_y_no_es_el_binario_borrado(reg):
    """
    El DG-2018 §304.07.01 remite al Reglamento Nacional de Gestion de
    Infraestructura Vial (DS 034-2008-MTC). El archivo que el dueño borro en
    5196dd2 NO era ese decreto: era la publicacion de El Peruano del
    10-02-2006 (12 paginas, sha1 6f6b473c...), anterior al DS de 2008 y con
    otra numeracion de articulos. No se restauro, y EXT-6 censo lo que
    faltaba.

    --- N2 del plan 12 --- EL DECRETO LLEGO, Y ES OTRO ARCHIVO: el texto del
    SPIJ «Actualizado al: 28/05/13» (17 paginas, sha1 4e41d4a1...), con
    paginacion medida (desfase 0 en 17 de 17). La historia del binario
    borrado sigue en la nota, y las remisiones del DG-2018 llegan a sus
    articulos por `corresponde_en`.
    """
    assert "RNGIV" not in fu.FUENTES_AUSENTES
    r = fu.FUENTES["RNGIV"]
    assert "034-2008-MTC" in r.titulo and r.resolucion == "DS 034-2008-MTC"
    assert r.sha1 == "4e41d4a1a9143ab0611ef8010c9b9598dc6f2a10"
    assert r.sha1 != "6f6b473c9048212975914f8db46650218a371c50"
    assert r.paginas_pdf == 17 and r.paginacion == Corrida(desfase=0)
    assert "5196dd2" in r.nota and "2006" in r.nota
    assert "28/05/13" in r.edicion
    assert not (NORMAS / "Reglamento Nacional de Gestion de Infraestructura Vial.pdf").exists()
    # Las dos remisiones del DG-2018, seguidas hasta su articulo.
    assert reg.cita("DG2018.304.07.01").corresponde_en == ("RNGIV.35", "RNGIV.2")
    assert reg.cita("DG2018.304.07.02").corresponde_en == ("RNGIV.32", "RNGIV.4")
    # El RNGIV NO define el termino: remite a un glosario que no esta.
    assert "660-2008-MTC/02" in reg.cita("RNGIV.2").texto_literal.texto
    assert "inalienable e imprescriptible" in reg.cita("RNGIV.35").texto_literal.texto
    assert "resolución del titular" in reg.cita("RNGIV.32").texto_literal.texto
    for cita_id in ("RNGIV.2", "RNGIV.4", "RNGIV.32", "RNGIV.35"):
        c = reg.cita(cita_id)
        assert c.verificado is not None and c.verificado.sha1_pdf == r.sha1, cita_id
        assert c.pagina_pdf == int(c.pagina_impresa), cita_id


def test_la_ley_29338_y_su_reglamento_son_dos_fuentes_presentes(reg):
    """
    --- N2 del plan 12 --- La ausente `LEY_29338` decia «Ley 29338 ... y su
    reglamento»: son dos actos y dos documentos, y entran como DOS fuentes.
    La Ley no imprime folio (SinDeterminar, citas sin firma censadas); el
    Reglamento si (desfase 0 en 83 de 83).
    """
    from src.normativa.esquema import SinDeterminar
    assert "LEY_29338" not in fu.FUENTES_AUSENTES
    ley = fu.FUENTES["LEY_29338"]
    assert ley.sha1 == "ac47b59be519288b6aaa3d0eb32bc2b96dd80416"
    assert ley.paginas_pdf == 49 and isinstance(ley.paginacion, SinDeterminar)
    assert "reglamento" not in ley.titulo.lower()
    rlrh = fu.FUENTES["REG_LEY_29338"]
    assert rlrh.sha1 == "68fa38ad900a01e2d51384899374ea84fe0272c1"
    assert rlrh.paginas_pdf == 83 and rlrh.paginacion == Corrida(desfase=0)
    assert rlrh.resolucion == "DS 001-2010-AG"
    for cita_id in ("LEY_29338.6", "LEY_29338.7", "LEY_29338.74",
                    "LEY_29338.104"):
        c = reg.cita(cita_id)
        assert c.verificado is None and c.pagina_impresa == "s/n", cita_id
        assert "SIN FIRMA A PROPOSITO" in c.nota, cita_id
    # Dictamen de Fable: la exigencia de autorizar la obra se apoya en el
    # art. 104 («pública o privada») y en el 277 b, no solo en el art. 7.
    obra = reg.cita("LEY_29338.104")
    assert "pública o privada" in obra.texto_literal.texto
    assert obra.caracter is Caracter.EXIGENCIA and obra.pagina_pdf == 35
    assert "El Reglamento determina su extensión" in \
        reg.cita("LEY_29338.74").texto_literal.texto
    dimensiones = reg.cita("REG_LEY_29338.113.2")
    assert "Autoridad Administrativa del Agua" in dimensiones.texto_literal.texto
    assert dimensiones.pagina_pdf == 37 and dimensiones.verificado is not None
    obras = reg.cita("REG_LEY_29338.277.b")
    assert "obras de cualquier tipo" in obras.texto_literal.texto
    assert obras.caracter is Caracter.EXIGENCIA


def test_la_faja_marginal_no_se_evalua_por_falta_del_dato_y_no_de_la_ley(reg):
    """
    --- N2 del plan 12 --- V5 decia «La faja marginal (Ley 29338) no se
    evalua: la ley no esta en normas/», y la ficha de 'remanso_derecho_via'
    «Ley 29338 (ausente de normas/)». Con la ley presente, la razon es otra:
    ni la ley ni su reglamento fijan un ancho (lo fija la autoridad del agua
    para cada cuerpo de agua), y el de este cauce no es entrada del
    programa. El fundamento de los dos pasos de V5 lo dice con las citas.
    """
    import ast
    from src.modulos import M5_verificaciones as M5
    # Por el AST: el parser une las cadenas adyacentes en una constante, de
    # modo que la frase partida en varias lineas se ve entera.
    cadenas = [n.value for n in ast.walk(ast.parse(
                   Path(M5.__file__).read_text(encoding="utf-8")))
               if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    assert not any("la ley no esta en normas/" in c for c in cadenas)
    sobre_la_faja = [c for c in cadenas if "La faja marginal no se evalua" in c]
    assert len(sobre_la_faja) == 2, sobre_la_faja
    for c in sobre_la_faja:
        assert "Autoridad Administrativa del Agua" in c and "113.2" in c
    remanso = ca.CRITERIOS["remanso_derecho_via"]
    assert "ausente de normas/" not in remanso.fuente
    assert "REG_LEY_29338.113.2" in remanso.fuente
    for fid in ("F5.V5", "F5.V5_PERFIL"):
        f = F.FUNDAMENTOS[fid]
        assert "faja marginal no se evalua" in f.por_que, fid
        for cita_id in ("LEY_29338.74", "LEY_29338.104", "REG_LEY_29338.113.2",
                        "REG_LEY_29338.114", "RNGIV.32", "RNGIV.35"):
            assert cita_id in f.citas, (fid, cita_id)
        assert "R.J. 332-2016-ANA" in f.por_que, fid
    # Las dos remisiones que terminan fuera de normas/, censadas como falta.
    for id_ in ("RJ_332_2016_ANA", "RM_660_2008_MTC"):
        assert id_ in fu.FUENTES_AUSENTES, id_
    assert "300-2011-ANA" in fu.FUENTES_AUSENTES["RJ_332_2016_ANA"].nota
    assert "RNGIV.2" in fu.FUENTES_AUSENTES["RM_660_2008_MTC"].ausencia.por_que_se_cita


def test_las_normas_de_cajon_prefabricado_estan_censadas_como_ausentes():
    for id_ in ("AASHTO_M259", "AASHTO_M273"):
        f = fu.FUENTES_AUSENTES[id_]
        assert "12.4.2.4" in f.ausencia.por_que_se_cita or "12.11.1" in f.ausencia.por_que_se_cita
        assert "in situ" in f.ausencia.que_desbloquearia or "prefabricado" in f.ausencia.que_desbloquearia


# ===========================================================================
# 4. Citas nuevas: E.060 11.10, alcance de M 170M / M 36 / A760, LRFD 12
# ===========================================================================

@pytest.mark.parametrize("cita_id, pagina_pdf, fragmento", [
    ("E060.11.10.1", 103, "perpendiculares al plano del muro"),
    ("E060.11.10.2", 103, "horizontales en el plano del muro"),
    ("E060.11.10.10.2", 104, "no debe ser menor que 0,0025"),
    ("E060.11.10.10.3", 104, "refuerzo vertical para cortante"),
])
def test_las_citas_de_e060_11_10_estan_en_las_pdf_103_y_104(reg, cita_id, pagina_pdf, fragmento):
    c = reg.cita(cita_id)
    assert c.pagina_pdf == pagina_pdf and c.pagina_impresa == str(pagina_pdf)
    assert fragmento in c.texto_literal.texto
    assert c.caracter is Caracter.EXIGENCIA


@pytest.mark.parametrize("cita_id, pagina_pdf, fragmento", [
    ("AASHTO_M170M.1.1", 1, "storm water, and for the construction of culverts"),
    ("AASHTO_M170M.1.1#NOTA1", 1, "manufacturing and purchase specification only"),
    ("AASHTO_M36.1.1", 2, "storm water drainage, underdrains, the construction of culverts"),
    ("ASTM_A760.1.1", 1, "drenaje de aguas pluviales"),
])
def test_las_citas_de_alcance_de_las_normas_de_producto_se_leyeron_por_imagen(
        reg, cita_id, pagina_pdf, fragmento):
    from src.normativa.esquema import MetodoDeVerificacion
    c = reg.cita(cita_id)
    assert c.pagina_pdf == pagina_pdf
    assert fragmento in c.texto_literal.texto
    assert c.caracter is Caracter.DEFINICION
    assert c.verificado is not None
    assert c.verificado.metodo is MetodoDeVerificacion.IMAGEN


def test_las_dos_citas_de_lrfd_que_anclan_el_marco_in_situ(reg):
    c = reg.cita("AASHTO_LRFD_9.12.4.2.4")
    assert c.pagina_impresa == "12-8" and c.pagina_pdf == 1646
    assert "M 259" in c.texto_literal.texto and "M 273" in c.texto_literal.texto
    g = reg.cita("AASHTO_LRFD_9.12.11.1")
    assert g.pagina_impresa == "12-68" and g.pagina_pdf == 1706
    assert "cast-in-place and precast" in g.texto_literal.texto
    assert g.caracter is Caracter.EXIGENCIA


def test_el_registro_sigue_integro_con_las_citas_nuevas(reg):
    assert reg.problemas_de_integridad() == ()


# ===========================================================================
# 5. norma_producto por (material, forma) — EXT-N-03
# ===========================================================================

def test_el_marco_no_lleva_la_norma_de_producto_de_un_tubo():
    from src.modulos.M2_material import catalogo, norma_producto_de
    tubo = catalogo(TipoMaterial.CONCRETO_REFORZADO)
    assert tubo.norma_producto == "AASHTO M 170M-04 / ASTM C 76M-02 (metrica)"
    marco = norma_producto_de(TipoMaterial.CONCRETO_REFORZADO, FormaSeccion.RECTANGULAR)
    assert marco.startswith("sin norma de producto")
    for pieza in ("in situ", "ruta_familia_c", "14.1", "LRFD", "Sec. 5",
                  "12.11", "EG-2013", "503", "504", "M 259", "M 273"):
        assert pieza in marco, pieza
    assert "M 170M" not in marco


def test_el_alcance_de_cada_norma_de_producto_esta_anclado_en_el_registro(reg):
    from src.modulos.M2_material import CITA_ALCANCE_NORMA_PRODUCTO
    claves = {(TipoMaterial.CONCRETO_REFORZADO, FormaSeccion.CIRCULAR),
              (TipoMaterial.TMC, FormaSeccion.CIRCULAR),
              (TipoMaterial.HDPE, FormaSeccion.CIRCULAR),
              (TipoMaterial.CONCRETO_REFORZADO, FormaSeccion.RECTANGULAR)}
    assert set(CITA_ALCANCE_NORMA_PRODUCTO) == claves
    for citas in CITA_ALCANCE_NORMA_PRODUCTO.values():
        assert citas
        for cita_id in citas:
            reg.cita(cita_id)          # KeyError si no existe
    assert CITA_ALCANCE_NORMA_PRODUCTO[(TipoMaterial.CONCRETO_REFORZADO,
                                        FormaSeccion.RECTANGULAR)] == (
        "AASHTO_LRFD_9.12.4.2.4", "AASHTO_LRFD_9.12.11.1")


def test_el_motivo_de_descarte_de_un_marco_no_niega_una_norma_que_no_existe():
    """
    `MD._motivo_descarte` escribia «NO es un tope de AASHTO M 170M-04» para
    un marco que agota su serie: la norma del tubo no topa al marco, y el
    marco no tiene norma de producto que negar.
    """
    from src.modulos.MD import _motivo_descarte
    from src.modulos.M2_material import catalogo
    from tests.apoyo.criterios import declarados
    from tests.test_M2_material import DECLARACIONES_CAJON
    with declarados(DECLARACIONES_CAJON):
        marco = catalogo(TipoMaterial.CONCRETO_REFORZADO,
                         forma=FormaSeccion.RECTANGULAR)
    motivo = _motivo_descarte(marco, "x")
    assert "NO es un tope de" not in motivo
    assert "M 170M" not in motivo
    assert "sin norma de producto" in motivo
    assert "secciones_cajon_normalizadas" in motivo


def test_los_tres_sitios_de_m11_y_el_json_distinguen_el_marco():
    from src.modulos import M11_reporte as M11
    from src.modulos.M2_material import catalogo
    from tests.apoyo.criterios import declarados
    from tests.test_M2_material import DECLARACIONES_CAJON
    with declarados(DECLARACIONES_CAJON):
        marco = catalogo(TipoMaterial.CONCRETO_REFORZADO,
                         forma=FormaSeccion.RECTANGULAR)
    tubo = catalogo(TipoMaterial.TMC)
    assert M11.rotulo_norma_producto(tubo).startswith("norma de producto ")
    assert M11.rotulo_norma_producto(marco).startswith("sin norma de producto")
    assert "norma de producto sin" not in M11.rotulo_norma_producto(marco)
    import cli
    assert "alcance_norma_producto" in cli.CLAVES_DISENO_JSON


def test_las_claves_del_bloque_diseno_del_json_son_las_declaradas():
    """
    El contrato del JSON con el tablero externo (`cli.CLAVES_DISENO_JSON`)
    coincide con lo que `_diseno_json` construye, leido del AST: una clave
    nueva en el codigo sin su fila en la tupla, o al reves, falla aqui y no
    en la ruta de exportacion.
    """
    import ast, inspect
    import cli
    arbol = ast.parse(inspect.getsource(cli._diseno_json))
    dicts = [n for n in ast.walk(arbol) if isinstance(n, ast.Dict)]
    claves = tuple(k.value for k in dicts[0].keys if isinstance(k, ast.Constant))
    assert claves == cli.CLAVES_DISENO_JSON


# ===========================================================================
# 6. La eleccion de edicion: legal y tecnica (EXT-N-01, PC-26) y Vigencia
# ===========================================================================

def test_toda_fuente_presente_lleva_vigencia_como_campo_y_no_como_marca():
    for f in fu.FUENTES.values():
        assert f.vigencia is not None, f.id
        # T1 verifico todas menos tres: DG-2018 (EXT-6) y las dos que T-0 dio
        # de alta desde el repositorio de normas.
        # Y VE-3.6 dio de alta el USBR «Design of Small Canal Structures»
        # (la fuente [C] de VC3, Familia C), con su propia fecha.
        fecha = {"DG2018": fu.VIGENCIA_VERIFICADA_EL_EXT6,
                 "HEC14": fu.VIGENCIA_VERIFICADA_EL_T0,
                 "WSDOT_HM": fu.VIGENCIA_VERIFICADA_EL_T0,
                 "USBR_DSCS": fu.VIGENCIA_VERIFICADA_EL_VE3,
                 # VE-3.12: la fuente secundaria de las Clases III a V.
                 "USACE_EM_1110_2_2902": fu.VIGENCIA_VERIFICADA_EL_VE3,
                 # N3 (plan 12): HEC-11 (SI), archivada por la FHWA.
                 "HEC11": fu.VIGENCIA_VERIFICADA_EL_N3,
                 # N2 del plan 12: el marco legal.
                 "LEY_29338": fu.VIGENCIA_VERIFICADA_EL_MARCO_LEGAL,
                 "REG_LEY_29338": fu.VIGENCIA_VERIFICADA_EL_MARCO_LEGAL,
                 "RNGIV": fu.VIGENCIA_VERIFICADA_EL_MARCO_LEGAL,
                 # N1 del plan de normas 2: el Manual de Puentes 2018.
                 "MP2018": fu.VIGENCIA_VERIFICADA_EL_N1MP,
                 # Fase 10 con bordillo (2026-12-02): HEC-22, 4a ed.
                 "HEC22": fu.VIGENCIA_VERIFICADA_EL_BORDILLO,
                 # Log Pearson III (2026-12-03): la «Hidrologia aplicada».
                 "CHOW_HA": fu.VIGENCIA_VERIFICADA_EL_LP3}.get(
                     f.id, fu.VIGENCIA_VERIFICADA_EL)
        assert f.vigencia.fecha == fecha, f.id
        assert "VIGENCIA CONFIRMADA" not in f.nota and "EDICION POSTERIOR DETECTADA" not in f.nota, f.id
        assert fu.estado_de_vigencia(f) is f.vigencia.estado


def test_una_vigencia_posterior_sin_edicion_posterior_no_se_construye():
    with pytest.raises(ErrorDeRegistro):
        fu.Vigencia(estado=fu.EstadoDeVigencia.POSTERIOR, fecha="2026-09-14",
                    como="x")


def test_el_manual_de_puentes_lleva_su_acto_aprobatorio_y_el_que_lo_derogo():
    v = fu.MP.vigencia
    assert v.estado is fu.EstadoDeVigencia.POSTERIOR
    assert v.acto_aprobatorio == "RD 041-2016-MTC/14"
    assert v.derogado_por == "RD 19-2018-MTC/14"
    assert v.edicion_posterior
    # Las tecnicas de EE.UU. no se derogan por acto: nadie las «deja sin efecto».
    for id_ in ("AASHTO_LRFD_9", "AASHTO_M170M", "AASHTO_M36", "ASTM_A760",
                "ASTM_A796", "AASHTO_M294_TRAD", "HEC11", "CHOW_HA"):
        assert fu.FUENTES[id_].vigencia.derogado_por == "", id_


def test_la_eleccion_pendiente_se_parte_en_legal_y_tecnica():
    assert fu.fuentes_con_eleccion_de_edicion_pendiente_legal() == ("MP",)
    # --- N3 (plan 12) --- HEC-11 suma la septima tecnica: la FHWA la
    # archiva y la da por sustituida por HEC-23 (`fuentes.HEC11.vigencia`).
    # --- Log Pearson III (2026-12-03) --- Chow suma la octava: el original
    # en ingles tiene 2a ed. (2013) (`fuentes.CHOW_HA.vigencia`).
    assert set(fu.fuentes_con_eleccion_de_edicion_pendiente_tecnica()) == {
        "AASHTO_LRFD_9", "AASHTO_M170M", "AASHTO_M36", "ASTM_A760",
        "ASTM_A796", "AASHTO_M294_TRAD", "HEC11", "CHOW_HA"}
    assert set(fu.fuentes_con_eleccion_de_edicion_pendiente()) == (
        set(fu.fuentes_con_eleccion_de_edicion_pendiente_legal())
        | set(fu.fuentes_con_eleccion_de_edicion_pendiente_tecnica()))


def test_el_criterio_legal_exige_fecha_de_inicio_y_acto_del_regimen_transitorio():
    """
    EXIGE, no dice: la opcion «citada» sin fecha de inicio del expediente ni
    acto del regimen transitorio se rechaza en la puerta (`ValueError`,
    contrato SIS-E-05). Medido en la auditoria adversarial de EXT-6: con
    forma `str` la guardia la aceptaba.
    """
    clave = "edicion_legal_que_rige_el_expediente"
    c = ca.CRITERIOS[clave]
    assert c.valor is None and c.etiqueta == "A" and c.nivel == ca.NIVEL_EXPEDIENTE
    assert c.forma == ca.FORMA_DICT_CON_CAMPOS
    assert c.campos_obligatorios == ("opcion", "fecha_inicio_expediente",
                                     "acto_regimen_transitorio")
    assert len(c.sensibilidad) == 2
    citada, vigente = c.sensibilidad
    assert "2016" in citada and "inicio del expediente" in citada and "acto" in citada
    assert "2018" in vigente
    assert "Manual de Puentes" in c.justificacion
    assert "AASHTO" not in c.concepto
    assert c.sin_consumidor.strip()
    # La puerta: sin los dos datos, la opcion citada no entra.
    with pytest.raises(ValueError):
        ca.establecer_valor_dinamico(clave, citada)
    with pytest.raises(ValueError):
        ca.establecer_valor_dinamico(clave, {"opcion": citada})
    with pytest.raises(ValueError):
        ca.establecer_valor_dinamico(clave, {"opcion": "otra edicion",
                                             "fecha_inicio_expediente": "2018-06-01",
                                             "acto_regimen_transitorio": "RD x"})
    try:
        ca.establecer_valor_dinamico(clave, {
            "opcion": citada, "fecha_inicio_expediente": "2018-06-01",
            "acto_regimen_transitorio": "RD 19-2018-MTC/14, disposicion "
                                        "transitoria (por leer)"})
        assert ca.valor(clave)["opcion"] == citada
    finally:
        ca.quitar_valor_dinamico(clave)


def test_el_criterio_tecnico_ya_no_dice_que_la_edicion_no_la_manda_nadie():
    c = ca.CRITERIOS["edicion_que_rige_el_expediente"]
    assert "no la manda nadie" not in c.justificacion
    assert "2014" in c.justificacion and "AASHTO LRFD" in c.justificacion
    assert "Manual de Puentes" not in c.concepto
    # Hasta N3 eran SEIS (siete con el Manual de Puentes, que EXT-6 saco a su
    # propio criterio legal). N3 (plan 12) sumo HEC-11, archivada por la FHWA
    # y sustituida por HEC-23: vuelven a ser siete, y el Manual de Puentes
    # sigue fuera (lo comprueba «Manual de Puentes» fuera del concepto, arriba,
    # y `test_vigencia_fuentes`). La Log Pearson III (2026-12-03) sumo la
    # «Hidrologia aplicada» de Chow: son ocho.
    assert "ocho" in c.justificacion and "HEC-11" in c.justificacion
    assert "Hidrologia aplicada" in c.justificacion
    for viejo in ("para las seis", "para las siete"):
        assert viejo not in c.justificacion and viejo not in c.reemplazado_por


def test_la_introduccion_del_manual_de_puentes_ancla_la_lrfd_de_2014(reg):
    c = reg.cita("MP.INTRODUCCION#LRFD_2014")
    assert c.pagina_impresa == "43" and c.pagina_pdf == 44
    assert "2014" in c.texto_literal.texto
    assert "Septima" in c.texto_literal.texto or "Séptima" in c.texto_literal.texto
    assert c.caracter is Caracter.PERMISO
    assert "actualizaciones" in c.texto_literal.texto


# ===========================================================================
# 7. Textos que llegan al entregable (PC-30, EXT-G-03)
# ===========================================================================

def test_la_pagina_de_la_cuneta_que_imprime_la_memoria_es_la_del_registro():
    """No se repite el numero: se compara con `MC_HHD_CUNETA.pagina_impresa`."""
    from src.modulos import M10_espaciamiento as M10
    from src.modelos import Espaciamiento, GobiernaEspaciamiento
    pagina = ci.MC_HHD_CUNETA.pagina_impresa
    assert pagina == "179"
    assert f"pag. {pagina}" in M10.NUMERAL_FASE_10 and "178" not in M10.NUMERAL_FASE_10
    assert f"pag. {pagina}" in M10.__doc__ and "178" not in M10.__doc__
    e = Espaciamiento(L_normativo=1.0, L_hidraulico=2.0, espaciamiento_max=1.0,
                      gobierna=GobiernaEspaciamiento.NORMATIVO)
    assert f"pag. {pagina}" in e.numeral and "178" not in e.numeral
    assert f"pag. {pagina}" in ca.CRITERIOS["long_max_cuneta"].fuente
    assert "178" not in ca.CRITERIOS["long_max_cuneta"].fuente


def test_manning_dice_dos_tirantes_y_cada_velocidad_con_el_suyo():
    """
    «Escenarios independientes» contradecia MAT-D1/CP-2, y este test fijaba
    entonces que el fundamento dijera «UNA geometria (tirante con n_max) y
    DOS velocidades», que era lo que M3 hacia.

    CAMBIADO EN VE-2 DECLARANDO LA CAUSA (decision (b) de VE1-02): M3 SI
    cambio. Cada extremo del rango resuelve su propio tirante normal y su
    velocidad es la de ese tirante (HDS-5 num. 3.3.2; HEC-14 num. 3.2.2), de
    modo que el fundamento dice DOS tirantes. Lo que EXT-6 corrigio sigue
    corregido: no son «escenarios independientes» --una seccion, un Q y dos
    rugosidades-- y el texto no lo dice.
    """
    que = F.MANNING.que_paso.lower()
    assert "dos tirantes" in que and "propio tirante" in que
    assert "una geometr" not in que
    assert "n_max" in F.MANNING.que_paso and "n_min" in F.MANNING.que_paso
    assert "escenarios independientes" not in F.MANNING.por_que.lower()
    assert "dos veces" not in F.MANNING.por_que


def test_la_columna_tr_de_diseno_es_de_la_tabla_de_la_v8_y_no_de_la_tabla_02():
    from src.modelos import CategoriaTR
    from src.modulos.M1_clasificacion import tr_de_categoria
    tr = tr_de_categoria(CategoriaTR.QUEBRADA_IMPORTANTE)
    texto = tr.paso.resultado.procedencia
    assert "TR de diseño" in texto
    assert "hoja de ruta" in texto and "2.2" in texto
    assert "Tabla Nº 02" in texto and "no trae" in texto


def test_las_dos_bases_de_la_friccion_van_juntas_en_citas_discrepancias_y_fuentes():
    """
    29/19.63 = 1.477: +47.7 % sobre el TERMINO de friccion, que en CP-8 sube
    H de 0.4977 a 0.5455 m (+9.6 %). Decir «sobrestima el termino un 9.6 %»
    mezcla las bases (EXT-G-03).
    """
    textos = {
        "cita": ci.CITAS["HDS5_SI_1985.EC4B#K"].nota,
        "discrepancia": di.DISCREPANCIAS["DIS-HDS5-EDICIONES"].efecto_si_se_sigue_la_otra,
        "fuente": fu.HDS5_SI_1985.nota,
    }
    for donde, texto in textos.items():
        assert "47.7 %" in texto, donde
        assert "9.6 %" in texto, donde
        assert "termino de friccion un +9.6" not in texto, donde
