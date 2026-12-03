"""
tests/test_alternativas_de_obra.py
==================================
Las ALTERNATIVAS de una obra (rama `generalizar-opciones-obra`): el marco
multicelda, las embocaduras mejoradas y los tubos en paralelo, declarables
por obra (`n_barriles_del_punto`, `embocadura_conducto_del_punto`) o
probados en orden por la busqueda ('busqueda_alternativas_obra' = activa):
un barril con escuadra, la embocadura mejorada, mas barriles o tubos y al
final el marco. Gana la primera que cumple la Fase 5, y la memoria dice por
que se descartaron las anteriores.
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from src import criterios_adoptados as ca
from src import servicio
from src.constantes_normativas import HDS5_INLET, KE_HDS5_C2
from src.modelos import (DatoInvalidoError, DatosDeExpediente,
                         EMBOCADURA_ALETAS, EMBOCADURA_BISEL,
                         EMBOCADURA_ESCUADRA, EMBOCADURA_MITERED, Familia,
                         FormaSeccion, OpcionesDeObra, SeccionCircular,
                         TipoMaterial)
from src.modulos import M2_material as M2
from src.modulos import M4_control as M4
from src.modulos import M5_verificaciones as M5
from src.modulos import M6_proteccion as M6
from src.modulos import M9_cabezal as M9
from src.modulos.MD import disenar_punto
from tests.apoyo.aproximacion import REL_TRANSPORTE
from tests.test_MD import L_CONDUCTO, TW_LIBRE, _punto, _verificacion

CIRC, RECT = FormaSeccion.CIRCULAR, FormaSeccion.RECTANGULAR


@pytest.fixture
def busqueda():
    ca.establecer_valor_dinamico(M2.CRITERIO_BUSQUEDA_ALTERNATIVAS,
                                 M2.BUSQUEDA_ACTIVA)
    yield
    ca.quitar_valor_dinamico(M2.CRITERIO_BUSQUEDA_ALTERNATIVAS)


def _con(punto, **opciones):
    return replace(punto, opciones=OpcionesDeObra(**opciones))


def _claves(alternativas):
    return [(a.forma, a.n_barriles, a.embocadura) for a in alternativas]


# --------------------------------------------------------------------------
# El orden de las alternativas
# --------------------------------------------------------------------------

def test_sin_busqueda_ni_nada_declarado_hay_una_sola_la_del_catalogo():
    (unica,) = M2.alternativas_de_la_obra(_punto())
    assert unica.es_la_del_catalogo and unica.forma is CIRC
    (marco,) = M2.alternativas_de_la_obra(_punto(familia=Familia.C))
    assert marco.es_la_del_catalogo and marco.forma is RECT


def test_la_alternativa_del_catalogo_son_los_materiales_de_siempre():
    punto = _punto()
    (unica,) = M2.alternativas_de_la_obra(punto)
    assert M2.materiales_de_la_alternativa(punto, unica) == \
        M2.materiales_candidatos(punto)


def test_con_la_busqueda_el_orden_va_de_lo_simple_a_lo_complejo(busqueda):
    claves = _claves(M2.alternativas_de_la_obra(_punto()))
    tope = ca.valor(M2.CRITERIO_N_BARRILES_MAX)
    esperado = (
        [(CIRC, n, e) for n in range(1, tope + 1)
         for e in (EMBOCADURA_ESCUADRA, EMBOCADURA_BISEL,
                   EMBOCADURA_MITERED)]
        + [(RECT, n, e) for n in range(1, tope + 1)
           for e in (EMBOCADURA_ESCUADRA, EMBOCADURA_ALETAS,
                     EMBOCADURA_BISEL)])
    assert claves == esperado
    # un barril con escuadra primero, el marco al final
    assert claves[0] == (CIRC, 1, EMBOCADURA_ESCUADRA)
    assert all(f is RECT for f, _, _ in claves[-3 * tope:])


def test_la_familia_c_y_el_marco_declarado_solo_prueban_el_marco(busqueda):
    for punto in (_punto(familia=Familia.C),
                  _con(_punto(), conducto_marco=True)):
        assert {f for f, _, _ in _claves(
            M2.alternativas_de_la_obra(punto))} == {RECT}


def test_conducto_false_solo_prueba_tubos(busqueda):
    punto = _con(_punto(), conducto_marco=False)
    assert {f for f, _, _ in _claves(M2.alternativas_de_la_obra(punto))} == {
        CIRC}


def test_lo_que_la_obra_declara_fija_esa_dimension_de_la_busqueda(busqueda):
    punto = _con(_punto(), n_barriles=2)
    assert {n for _, n, _ in _claves(M2.alternativas_de_la_obra(punto))} == {2}
    punto = _con(_punto(), embocadura=EMBOCADURA_BISEL)
    assert {e for _, _, e in _claves(M2.alternativas_de_la_obra(punto))} == {
        EMBOCADURA_BISEL}


def test_la_carta_de_cajon_declarada_gana_en_el_marco(busqueda):
    punto = _con(_punto(familia=Familia.C), carta_cajon_declarada=True,
                 embocadura=EMBOCADURA_BISEL)
    assert {e for _, _, e in _claves(M2.alternativas_de_la_obra(punto))} == {
        None}


def test_sin_busqueda_lo_declarado_es_la_unica_alternativa():
    punto = _con(_punto(), n_barriles=2, embocadura=EMBOCADURA_BISEL)
    assert _claves(M2.alternativas_de_la_obra(punto)) == [
        (CIRC, 2, EMBOCADURA_BISEL)]


def test_el_criterio_de_la_busqueda_se_desactiva_por_archivo():
    assert ca.valor(M2.CRITERIO_BUSQUEDA_ALTERNATIVAS) == \
        M2.BUSQUEDA_DESACTIVADA
    assert not M2.busqueda_activa()


# --------------------------------------------------------------------------
# Las variantes: filas HDS-5 de cada embocadura
# --------------------------------------------------------------------------

def _concreto(forma=CIRC):
    return M2.catalogo(TipoMaterial.CONCRETO_REFORZADO, forma=forma)


def test_el_tubo_biselado_lleva_su_carta_y_su_ke():
    tubo, por_que = M2.variante(_concreto(), n_barriles=2,
                                embocadura=EMBOCADURA_BISEL)
    assert por_que == ""
    assert tubo.carta_hds5 == "circular_anillo_biselado_45"
    assert tubo.ke_fila_c2 == "concreto_beveled"
    assert tubo.hds5.K == pytest.approx(
        HDS5_INLET["circular_anillo_biselado_45"]["K"], rel=REL_TRANSPORTE)
    assert tubo.n_barriles == 2
    assert "2 tubos" in tubo.nombre and "biselado" in tubo.nombre


def test_el_concreto_no_tiene_carta_de_extremo_cortado_al_talud():
    material, por_que = M2.variante(_concreto(),
                                    embocadura=EMBOCADURA_MITERED)
    assert material is None and "Tabla A.1" in por_que
    tmc, _ = M2.variante(M2.catalogo(TipoMaterial.TMC),
                         embocadura=EMBOCADURA_MITERED)
    assert tmc.carta_hds5 == "circular_cmp_mitered"
    assert tmc.ke_fila_c2 == "cm_mitered"


def test_el_hdpe_solo_se_prueba_con_su_carta_de_criterio():
    hdpe = M2.catalogo(TipoMaterial.HDPE)
    assert M2.variante(hdpe, embocadura=EMBOCADURA_BISEL)[0] is None
    con_escuadra, _ = M2.variante(hdpe, embocadura=EMBOCADURA_ESCUADRA)
    assert con_escuadra.hds5 == hdpe.hds5 and not con_escuadra.carta_hds5


def test_las_embocaduras_del_marco_son_de_las_filas_de_su_cabezal():
    for embocadura, (carta, ke) in M2.EMBOCADURAS_DEL_MARCO.items():
        assert carta in HDS5_INLET and ke in KE_HDS5_C2
        marco, _ = M2.variante(_concreto(RECT), embocadura=embocadura)
        cabezal = M2.cabezal_de_la_embocadura(marco)
        de_cabezal = M9.embocadura_del_punto(
            esviaje_grados=0.0, familia=Familia.C, id_punto="X",
            tipo=cabezal, criterio_tipo=M2.CRITERIO_BUSQUEDA_ALTERNATIVAS,
            origen_tipo=marco.alternativa)
        a1, c2 = M9.filas_hds5_del_cajon(de_cabezal)
        assert carta in a1 and ke in c2, embocadura


def test_los_cabezales_de_las_embocaduras_son_los_de_M6_y_M9():
    conocidos = set(M6.EMBOCADURAS)
    for (forma, embocadura), tipo in M2.CABEZAL_DE_LA_EMBOCADURA.items():
        assert tipo is None or tipo in conocidos, (forma, embocadura)
    assert M9.EMBOCADURA_CORTADA_AL_TALUD == M6.EMBOCADURA_A_BISEL


def test_las_filas_de_las_embocaduras_existen_en_las_tablas():
    for por_tipo in M2.EMBOCADURAS_DEL_TUBO.values():
        for carta, ke in por_tipo.values():
            assert carta is None or carta in HDS5_INLET
            assert ke in KE_HDS5_C2


def test_el_marco_multicelda_lleva_sus_celdas_en_la_memoria_de_fase_3():
    marco, _ = M2.variante(_concreto(RECT), n_barriles=2)
    assert M2.numero_de_celdas(marco) == 2
    (celdas,) = [p for p in marco.pasos if p.fundamento_id == "F3.CELDAS"]
    assert celdas.sustitucion[0].valor == 2
    assert "alternativa de la obra" in celdas.sustitucion[0].procedencia
    assert celdas.elecciones == ()


@pytest.mark.parametrize("malo", [0, 4, 2.5, True])
def test_los_barriles_son_un_entero_de_uno_al_tope(malo):
    with pytest.raises(DatoInvalidoError):
        M2.variante(_concreto(), n_barriles=malo)


# --------------------------------------------------------------------------
# Q/N, ke de la embocadura y V6
# --------------------------------------------------------------------------

def test_los_tubos_en_paralelo_reparten_el_caudal():
    tubo, _ = M2.variante(_concreto(), n_barriles=3)
    Q_celda, n = M4.caudal_por_celda(3.0, tubo)
    assert n == 3 and Q_celda == pytest.approx(1.0, rel=REL_TRANSPORTE)
    assert M2.numero_de_barriles(tubo) == 3
    Q_uno, uno = M4.caudal_por_celda(3.0, _concreto())
    assert uno == 1 and M2.numero_de_barriles(_concreto()) == 1
    assert Q_uno == pytest.approx(3.0, rel=REL_TRANSPORTE)


def test_ke_de_fila_lee_la_tabla_c2_y_rechaza_lo_que_no_esta():
    fila, agrupacion, bloque, ke = M4.ke_de_fila("cm_mitered")
    assert ke == pytest.approx(KE_HDS5_C2["cm_mitered"]["ke"],
                               rel=REL_TRANSPORTE)
    assert bloque == KE_HDS5_C2["cm_mitered"]["bloque"]
    with pytest.raises(DatoInvalidoError):
        M4.ke_de_fila("no_es_una_fila")


def test_el_rotulo_de_la_alternativa_dice_barriles_y_embocadura():
    assert M2.rotulo_de_alternativa(CIRC, 2, EMBOCADURA_BISEL) ==         "2 tubos, borde biselado a 45 grados"
    assert M2.rotulo_de_alternativa(RECT, 1, None) == "1 celda"
    assert M2.rotulo_de_alternativa(RECT, None, EMBOCADURA_ALETAS) ==         "aleros de 30 a 75 grados"


def test_el_ke_sale_de_la_fila_de_la_embocadura_de_la_alternativa():
    tubo, _ = M2.variante(_concreto(), embocadura=EMBOCADURA_BISEL)
    salida = M4.control_salida(
        Q=1.0, seccion=SeccionCircular(D=0.90), S=0.005, L=20.0, TW=0.30,
        n=tubo.n_para_capacidad, ke_fila_c2=tubo.ke_fila_c2,
        embocadura=tubo.alternativa)
    assert salida.ke == pytest.approx(KE_HDS5_C2["concreto_beveled"]["ke"],
                                      rel=REL_TRANSPORTE)
    assert salida.ke_embocadura == tubo.alternativa
    assert "alternativa de la obra" in M4._procedencia_ke(salida)


def _v6(material, arrastre):
    return M5.v6_material_solido_arrastre(
        material=material, seccion=SeccionCircular(D=0.90), Q=1.2,
        expediente=DatosDeExpediente(arrastre_de_solidos=arrastre,
                                     origen_arrastre="prueba"))


def test_v6_decide_tambien_con_varios_tubos():
    dos, _ = M2.variante(_concreto(), n_barriles=2)
    assert not _v6(dos, None).cumple          # sin declarar el arrastre
    assert not _v6(dos, True).cumple          # el cauce arrastra
    sin_arrastre = _v6(dos, False)
    assert sin_arrastre.cumple
    assert "separacion" in sin_arrastre.valor_obtenido
    assert _v6(_concreto(), None).cumple      # un tubo: no se consulta


# --------------------------------------------------------------------------
# La separacion entre tubos
# --------------------------------------------------------------------------

@pytest.mark.parametrize("tipo, D, s", [
    (TipoMaterial.CONCRETO_REFORZADO, 0.90, 0.60),   # D/2 = 0.45 < 0.60
    (TipoMaterial.CONCRETO_REFORZADO, 1.50, 0.75),   # D/2
    (TipoMaterial.CONCRETO_REFORZADO, 2.40, 1.20),   # EG-2013: sin tope
    (TipoMaterial.TMC, 2.40, 1.00),                  # Manual: tope 1.0 m
    (TipoMaterial.TMC, 0.60, 0.40),                  # D/2 = 0.30 < 0.40
    (TipoMaterial.TMC, 1.20, 0.60),
])
def test_la_separacion_es_media_D_entre_el_minimo_y_el_maximo(tipo, D, s):
    obtenida, procedencia = M2.separacion_entre_tubos(M2.catalogo(tipo), D)
    assert obtenida == pytest.approx(s, rel=REL_TRANSPORTE)
    assert "compactar" in procedencia


def test_el_ancho_de_n_tubos_suma_sus_separaciones():
    assert M2.ancho_exterior_de_tubos(3, 1.10, 0.60) == pytest.approx(
        3 * 1.10 + 2 * 0.60, rel=REL_TRANSPORTE)


def test_la_geometria_de_los_tubos_en_paralelo_va_a_la_memoria():
    from src.modulos import M7_geometria as M7
    tubos, _ = M2.variante(_concreto(), n_barriles=2)
    p = M7.geometria_tubos_en_paralelo(material=tubos,
                                       seccion=SeccionCircular(D=0.90))
    assert p.fundamento_id == "F7.TUBOS_PARALELOS"
    assert "EG2013.506.08#MULTIPLES" in p.citas_textuales
    Bc = SeccionCircular(D=0.90).ancho_exterior(M2.espesor_pared(tubos, 0.90))
    assert p.resultado.valor == pytest.approx(2 * Bc + 0.60,
                                              rel=REL_TRANSPORTE)


# --------------------------------------------------------------------------
# MD: gana la primera alternativa que cumple, y dice por que no las demas
# --------------------------------------------------------------------------

def _solo_sin_escuadra(*, punto, material, seccion, resultado):
    return (_verificacion(material.embocadura != EMBOCADURA_ESCUADRA),)


def test_md_adopta_la_primera_alternativa_que_cumple(busqueda):
    r = disenar_punto(_punto(), L=L_CONDUCTO, TW=TW_LIBRE,
                      verificar=_solo_sin_escuadra)
    assert r.material.embocadura == EMBOCADURA_BISEL
    assert r.material.n_barriles == 1
    assert r.material.tipo is TipoMaterial.CONCRETO_REFORZADO
    # las de escuadra de los tres materiales, en orden, con su porque
    assert len(r.alternativas_descartadas) >= 1
    assert all("escuadra" in d for d in r.alternativas_descartadas)
    assert r.alternativas_descartadas[0].startswith("Concreto reforzado")


def test_una_alternativa_que_no_se_construye_no_es_no_factible(
        busqueda, monkeypatch):
    """
    El marco que no se puede ni construir (un criterio pendiente) no hace
    «no factible» al punto: se sigue el criterio que falta, como con un
    material que se detuvo.
    """
    from src.modelos import CriterioPendienteError
    from src.modulos import MD
    original = MD.materiales_de_la_alternativa

    def sin_marco(punto, alternativa, durabilidad=None):
        if alternativa.forma is RECT:
            raise CriterioPendienteError("secciones_cajon_normalizadas")
        return original(punto, alternativa, durabilidad)

    monkeypatch.setattr(MD, "materiales_de_la_alternativa", sin_marco)
    with pytest.raises(CriterioPendienteError) as exc:
        disenar_punto(_punto(), L=L_CONDUCTO, TW=TW_LIBRE,
                      verificar=lambda **kw: (_verificacion(False),))
    assert exc.value.clave == "secciones_cajon_normalizadas"


def test_una_alternativa_anterior_sin_evaluar_no_impide_adoptar_otra(
        busqueda):
    """
    Un dato que falta en una alternativa ANTERIOR (la pared del HDPE de un
    tubo) no bloquea la que cumple despues: queda descartada con su porque.
    Dentro de una misma alternativa la regla de siempre sigue valiendo.
    """
    from src.modelos import DatoFaltanteError

    def verificar(*, punto, material, seccion, resultado):
        if material.tipo is TipoMaterial.HDPE and material.n_barriles == 1:
            raise DatoFaltanteError("espesor_pared_conducto[hdpe][1350]")
        return (_verificacion((material.n_barriles or 1) >= 2),)

    r = disenar_punto(_punto(), L=L_CONDUCTO, TW=TW_LIBRE,
                      verificar=verificar)
    assert r.material.n_barriles == 2
    assert any("DatoFaltanteError" in d and "HDPE" in d
               for d in r.alternativas_descartadas)


def test_dentro_de_una_alternativa_el_material_sin_evaluar_bloquea(busqueda):
    from src.modelos import CriterioPendienteError

    def verificar(*, punto, material, seccion, resultado):
        if material.tipo is TipoMaterial.CONCRETO_REFORZADO:
            raise CriterioPendienteError("columna_n_manning_concreto")
        return (_verificacion(True),)

    # el concreto (mas preferente) no se evaluo y el TMC de la MISMA
    # alternativa cumple: no se elige el TMC por descarte del concreto
    with pytest.raises(CriterioPendienteError):
        disenar_punto(_punto(), L=L_CONDUCTO, TW=TW_LIBRE,
                      verificar=verificar)


def test_una_embocadura_que_no_aplica_es_un_dato_invalido_no_un_no_factible():
    punto = _con(_punto(familia=Familia.C), embocadura=EMBOCADURA_MITERED)
    with pytest.raises(DatoInvalidoError) as exc:
        disenar_punto(punto, L=L_CONDUCTO, TW=TW_LIBRE,
                      verificar=lambda **kw: (_verificacion(True),))
    assert exc.value.campo == "embocadura_conducto_del_punto"
    assert "no es de un marco" in str(exc.value)


def test_la_coherencia_del_marco_se_juzga_con_la_carta_de_la_alternativa():
    """
    Con el criterio del proyecto en una carta sin aletas cuyo ke es otro (a
    escuadra), el marco con bisel de la obra es coherente con SU carta.
    """
    marco, _ = M2.variante(_concreto(RECT), embocadura=EMBOCADURA_BISEL)
    embocadura = M9.embocadura_del_punto(
        esviaje_grados=0.0, familia=Familia.C, id_punto="X",
        tipo="cabezal_recto", criterio_tipo="embocadura_conducto_del_punto",
        origen_tipo=marco.alternativa)
    ca.establecer_valor_dinamico("embocadura_cajon",
                                 "cajon_concreto_aletas_90_15")
    try:
        nota = servicio._coherencia_de_la_alternativa(embocadura, marco, "X")
    finally:
        ca.quitar_valor_dinamico("embocadura_cajon")
    assert marco.carta_hds5 in nota and marco.ke_fila_c2 in nota


def test_md_sin_busqueda_no_registra_descartes():
    r = disenar_punto(_punto(), L=L_CONDUCTO, TW=TW_LIBRE,
                      verificar=lambda **kw: (_verificacion(True),))
    assert r.alternativas_descartadas == ()
    assert not r.material.alternativa


# --------------------------------------------------------------------------
# La puerta de los datos de la obra
# --------------------------------------------------------------------------

@pytest.mark.parametrize("bueno", [1, 2, 3])
def test_la_puerta_admite_los_barriles_del_tope(bueno):
    assert servicio._dato_externo("n_barriles_del_punto", bueno,
                                  "prueba").valor == bueno


@pytest.mark.parametrize("malo", [0, 4, 2.5, True, "2"])
def test_la_puerta_rechaza_barriles_sin_sentido(malo):
    with pytest.raises(DatoInvalidoError):
        servicio._dato_externo("n_barriles_del_punto", malo, "prueba")


def test_la_puerta_de_la_embocadura():
    assert servicio._dato_externo("embocadura_conducto_del_punto", "bisel",
                                  "prueba").valor == "bisel"
    for malo in ("biselada", "", 3):
        with pytest.raises(DatoInvalidoError):
            servicio._dato_externo("embocadura_conducto_del_punto", malo,
                                   "prueba")


def test_las_claves_nuevas_son_externas_y_opcionales():
    for clave in ("n_barriles_del_punto", "embocadura_conducto_del_punto"):
        assert clave in servicio.CLAVES_EXTERNAS
        assert clave in servicio.EXTERNOS_CON_VIA_ALTERNA


# --------------------------------------------------------------------------
# De punta a punta: dos tubos biselados en el juego de validacion
# --------------------------------------------------------------------------

@pytest.fixture(scope="module")
def dos_tubos_biselados():
    from tests.apoyo import validacion_integral as V
    informe = V.correr_juego(V.aplicar(V.juego_completo(), [
        ("externo", "A-01", "n_barriles_del_punto", 2),
        ("externo", "A-01", "embocadura_conducto_del_punto", "bisel"),
        ("externo", "A-01", "arrastre_de_solidos", False)]))
    return next(p for p in informe.puntos if p.punto.id == "A-01")


def test_dos_tubos_biselados_de_punta_a_punta(dos_tubos_biselados):
    a01 = dos_tubos_biselados
    assert a01.dimensionado
    m = a01.resultado.material
    assert (m.n_barriles, m.embocadura) == (2, EMBOCADURA_BISEL)
    rh = a01.resultado.resultado_hidraulico
    assert rh.numero_celdas == 2
    assert rh.Q_celda_m3s == pytest.approx(rh.Q / 2, rel=REL_TRANSPORTE)
    assert {v.codigo: v.cumple for v in a01.resultado.verificaciones}["V6"]
    assert "F7.TUBOS_PARALELOS" in {p.fundamento_id
                                    for p in a01.geometria.pasos}
    assert any("declara sus barriles" in a
               for a in a01.avisos_de_expediente)
    # el tubo biselado lleva el cabezal del criterio (la Tabla C.2 agrupa
    # «Headwall or headwall and wingwalls»)
    assert a01.embocadura.criterio_tipo == "embocadura_cabezal"


def test_la_zanja_de_dos_tubos_cita_la_separacion(dos_tubos_biselados):
    from src.modulos.M12_metrados import CODIGO_ZANJA
    pasos = [p for p in a_metrado_pasos(dos_tubos_biselados)
             if p.codigo == CODIGO_ZANJA]
    assert pasos, "sin paso de la zanja"
    assert "EG2013.506.08#MULTIPLES" in pasos[0].citas_textuales


def a_metrado_pasos(informe_punto):
    metrado = informe_punto.metrado
    return () if metrado is None else metrado.pasos


# --------------------------------------------------------------------------
# De punta a punta: la busqueda activa en el juego de validacion
# --------------------------------------------------------------------------

@pytest.fixture(scope="module")
def juego_con_busqueda():
    from tests.apoyo import validacion_integral as V
    return V.correr_juego(V.aplicar(V.juego_completo(), [
        ("declarar", "busqueda_alternativas_obra", "activa")]))


def test_la_busqueda_activa_de_punta_a_punta(juego_con_busqueda):
    puntos = {p.punto.id: p for p in juego_con_busqueda.puntos}
    a01, c01 = puntos["A-01"], puntos["C-01"]
    assert a01.dimensionado
    assert a01.resultado.material.alternativa       # adopto una alternativa
    # el marco de C-01 lleva la embocadura de su alternativa y el cabezal la
    # sigue; su coherencia es la de su propia carta
    if c01.dimensionado:
        m = c01.resultado.material
        assert m.embocadura and m.carta_hds5
        assert c01.embocadura.tipo == M2.cabezal_de_la_embocadura(m)
        assert m.carta_hds5 in (c01.coherencia_embocadura or "")
