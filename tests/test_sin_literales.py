"""
tests/test_sin_literales.py
===========================
Guardia automatica de la regla de arquitectura: ningun modulo declara valores.

Todo literal numerico bajo src/ -- incluido src/modulos/, donde aterrizan M0 a
M11 -- es un defecto, salvo en los seis archivos exentos:

    constantes_normativas.py   valores [N] con numeral verificado
    criterios_adoptados.py     valores [N->], [C], [A] y los [S] con ensayo
                               pendiente, declarados
    datos_sitio.py             valores [S] de corredor: la lectura de un mapa
                               o un ensayo sobre las coordenadas de esta obra
    tolerancias.py             precision numerica, no valores de proyecto
    dominios.py                limites de dominio del dato de entrada
    constantes_fisicas.py      constantes fisicas universales (hoy cinco
                               nombres: G, RHO_AGUA, N_POR_KN, GAMMA_AGUA,
                               GAMMA_AGUA_KN_M3), no valores de proyecto

y, desde D2, en el paquete de fichas `src/criterios/*.py` (SOLO su primer
nivel): son las fichas que vivian dentro de `criterios_adoptados.py`, movidas
sin reescribir, con la misma exencion y por la misma razon. El mecanismo
quedo en `criterios_adoptados.py` y sigue en la lista.

Los tres ultimos estan exentos porque sus numeros NO son valores de proyecto.
`datos_sitio.py` esta exento por la razon contraria: los suyos si lo son -- el
PGA gobierna la cadena sismica entera -- y estan aparte porque no son
constantes universales, que es una separacion de clasificacion, no de peso.

Excepciones dentro de un modulo vigilado:

    0, 1 y 2            (y sus equivalentes float; nunca un complejo)
    indices y rebanadas x[3], x[1:5] -- pero NO una clave de tabla, ver abajo
    pi                  no es literal: es math.pi, un nombre
    lineas marcadas     con el comentario `# literal-ok: <razon>`

La ultima merece explicacion. Las formulas de la hoja de ruta traen numeros
que NO son valores de proyecto sino parte de la expresion matematica: el 8 de
A = (D^2/8)(theta - sen theta), el exponente 2/3 de Manning, el 4/3 del radio
hidraulico en el control de salida. Moverlos a constantes_normativas.py como
`OCHO = 8` no defiende nada y empeora la lectura. La marca los permite dejando
constancia visible en la revision: un literal exento es un literal declarado,
nunca un literal silencioso. Si prefieres cero valvulas de escape, borra el
soporte de la marca y esos numeros tendran que salir de un archivo exento.

Las SEIS vias de evasion que este barrido tenia (S16, cluster C09)
------------------------------------------------------------------
La auditoria de Sistema documento seis formas de meter un valor de proyecto
bajo src/ sin que este archivo lo viera, y una septima omision de alcance.
Estan cerradas aqui, y cada una tiene su propio test de regresion en el
bloque "El detector probandose a si mismo": si alguien reabre la puerta, cae
un test con el ID del hallazgo en el nombre.

CINCO DE ELLAS SE CERRARON DOS VECES, y conviene decirlo porque explica la
forma de las reglas de abajo. La primera version de este archivo declaraba
estas mismas seis vias cerradas, y una revision adversarial abrio cinco otra
vez con un solo parche --- 4.572, 1.35, 0.013, 500 y 4.5 dentro de
`src/modulos/M3_hidraulica.py` y de `cli.py`, con la suite entera en verde.
El patron era siempre el mismo: la correccion cerraba el EJEMPLO de la ficha
en vez de la CLASE. Se arreglo el primer branch de exentos por ruta y se dejo
el segundo comparando por nombre; se movio la marca de "linea siguiente" a
"linea fisica" y quedo un `;`; se miro `args[0]` y quedaron el f-string, el
`.strip()`, el `keyword`, `fromhex` y `literal_eval`; se dejo de eximir la
clave de una tabla y se siguio eximiendo el subarbol entero del slice.
Cada regla de abajo esta escrita, por eso, contra la clase y no contra el
ejemplo, y el bloque de autopruebas incluye la variante que evadio.

    SIS-C-03  La marca se buscaba como SUBCADENA de la linea: valia dentro de
              un string o de un docstring. Ahora se busca con `tokenize`, como
              COMMENT token, y ademas se exige la razon (`# literal-ok: ...`
              con texto detras). Un `MARCA = "# literal-ok"` en el cuerpo de un
              modulo ya no exime nada.
    SIS-C-07  La marca en linea propia eximia todos los literales de la linea
              SIGUIENTE. Ahora vale SOLO en la linea fisica del literal. Una
              expresion partida repite la marca en cada linea que traiga un
              numero: cuesta una linea de comentario y elimina la unica via
              por la que un comentario suelto blanqueaba codigo que no leyo.
    SIS-C-04  `_nodos_de_indice` eximia TODO entero dentro de un `Subscript`,
              de modo que una clave numerica de tabla -- `CAUDAL_POR_TR[500]`,
              con el 500 en anios -- pasaba invisible. CLAUDE.md exime los
              INDICES, no las claves: un indice es una posicion en una
              secuencia, una clave de tabla es una magnitud. Se separan por el
              objeto subscrito: si es un nombre en MAYUSCULAS (una tabla
              declarada) el entero es clave y cae; en cualquier otro caso es
              indice y sigue exento.
              TAMBIEN EN EL SEGUNDO NIVEL: `TABLA[900][2500]`, el otro
              ejemplo de la ficha, se resuelve mirando la RAIZ de la cadena de
              subindices y no el nivel de arriba.
              LA HEURISTICA NO ES EXACTA, Y SE DECLARA: un indice POSICIONAL
              sobre una constante en mayusculas (`COLUMNAS[3]`) tambien cae, y
              se declara con `# literal-ok: indice posicional sobre COLUMNAS`;
              al reves, una tabla escrita en minusculas o en CamelCase se le
              escapa. Las tablas de este proyecto van en MAYUSCULAS y esa
              convencion es parte de la guardia, no un accidente.
    SIS-C-05  La lista de exentos se aplicaba por NOMBRE de archivo a
              cualquier profundidad: un `src/modulos/dominios.py` habria
              quedado exento sin que nadie lo declarara. Ahora se compara la
              RUTA RELATIVA a la raiz del barrido.
    SIS-C-08  `valor in NUMEROS_PERMITIDOS` dejaba pasar los complejos, porque
              `0j == 0` y `2+0j == 2`. Un complejo no tiene sitio en este
              calculo: cae siempre, tambien si vale 0j.
    SIS-C-09  El detector era puramente sintactico: `int("13")`, `float("4.6")`
              e `int("500")` eran invisibles. Ahora se miran las conversiones
              desde texto (`int`, `float`, `complex`, `Decimal`, `Fraction`)
              con argumento literal que parsea como numero.
    SIS-C-06  El barrido solo recorria `src/`: `cli.py` y `gui/app.py` quedaban
              sin vigilancia y ningun documento decia por que (lo mismo que
              reporta NOR-F-02). Ahora entran, con la regla estrechada de la
              capa de presentacion que se explica mas abajo.

La capa de presentacion: cli.py y gui/app.py
--------------------------------------------
Sus numeros no son valores de proyecto: son geometria de widget (padx, pady,
ancho de columna, tamaño de fuente) y formato de consola (ancho de caja,
sangria, decimales). Cambiar cualquiera de ellos no mueve ninguna magnitud
fisica -- que es exactamente el criterio con que CLAUDE.md exime a
`tolerancias.py`. Pero eximirlos EN BLOQUE haria de la GUI el mejor escondite
del repositorio, y esa es la razon por la que quedaban fuera sin declaracion.

La regla es la misma forma que ya tiene `src/normativa/`: exencion
ESTRECHADA, no exencion entera.

    * un literal ENTERO dentro de una llamada a un constructor o metodo de
      presentacion (la lista `CONSTRUCTORES_DE_PRESENTACION`) se admite;
    * un FLOAT o un COMPLEX cae SIEMPRE, este donde este. Un valor de proyecto
      -- 0.013, 4.5, 1.5, 0.75 -- es float practicamente por definicion, y un
      entero de proyecto que se colara igual tiene que estar dentro de una
      llamada a `.pack()` o a `ttk.Label()` para pasar;
    * cualquier otro literal cae salvo marca `# literal-ok: <razon>`;
    * y una CLAVE de tabla declarada no se blanquea por estar dentro de una
      llamada de presentacion -- `lbl.config(text=str(CAUDAL_POR_TR[500]))`
      seria la forma obvia de colar un entero de proyecto por este hueco.

El hueco que la regla acepta a sabiendas: un ENTERO de proyecto escrito a mano
dentro de una llamada de presentacion (`ttk.Label(text=f"D = {900} mm")`).
Se acepta porque practicamente toda magnitud de este proyecto es float, porque
la clave de tabla -- la otra forma entera de colarlo -- ya cae, y porque la
alternativa (marcar los 152 numeros de geometria de la GUI uno por uno) haria
ilegible el modulo sin defender nada mas.

Las plantillas HTML (SIS-C-11)
------------------------------
`src/plantillas/*.html` no son .py y quedaban fuera del barrido, tambien sin
declaracion. Hoy no traen ningun valor de calculo -- todas las magnitudes
entran por los marcadores `%%...%%` que rellena M11 -- y esa es la propiedad
que se vigila: fuera de los bloques `<style>`, los unicos numeros admitidos
son la NUMERACION DE SECCIONES de la memoria. Si alguien escribe un 0.75 en
una celda de la plantilla, cae `test_las_plantillas_no_traen_valores_de_calculo`.

Los asserts de subcadena (SIS-C-01, SIS-C-02)
---------------------------------------------
Veintidos asserts de la suite comprobaban el TEXTO FUENTE de un modulo en vez
de su estructura. Los de este archivo se reescribieron contra el AST, con
`tests/apoyo/estructura.py`. No es una mejora cosmetica: al portarlos se
descubrio que `test_la_tabla_del_factor_de_muro_es_normativa_y_la_eleccion_no`
llevaba tiempo VERDE SOBRE UN COMENTARIO -- `FACTOR_MURO_TABLA` se retiro de
`constantes_normativas.py` (NOR-PUE-07: el numeral no tabula dos filas) y la
cadena `FACTOR_MURO_TABLA = {` sobrevivio dentro del comentario que explica su
retirada, satisfaciendo el assert con el simbolo ya inexistente.

Lo que este barrido NO ve, dicho aqui para que no se sobreentienda
------------------------------------------------------------------
Las seis vias de evasion DOCUMENTADAS estan cerradas; el barrido no es por eso
hermetico, y conviene que quien lo lea sepa donde acaba. La lista se amplio
tras la revision adversarial: decia TRES limites y los reales son estos seis.
Declararlos de menos es peor que no declararlos, porque un revisor que lea
"cerrado" deja de mirar.

  * un valor compuesto solo con los numeros permitidos: `(1 + 2*2*2) / 2` es
    4.5 y ningun literal prohibido aparece;
  * una conversion desde texto cuyo argumento sea un NOMBRE y no un literal
    (`_TR = "500"` en una linea, `int(_TR)` en otra);
  * un valor que llegue por un archivo de datos o por una variable de entorno;
  * una funcion propia que se LLAME como una tabla en MAYUSCULAS, o un objeto
    con `__getitem__` cuya base sea un nombre en mayusculas: `_es_tabla_declarada`
    y `_base_es_un_nombre` responden a la convencion de nombres del repositorio,
    que es lo unico que hay sin ejecutar el modulo;
  * varios literales legitimos bajo una sola marca en una sentencia larga: la
    marca exime por linea porque un comentario no se cuelga de un nodo. Lo que
    lo hace visible no es una regla sintactica sino `CENSO_DE_MARCAS`, que
    obliga a que anadir uno mueva un numero en el diff;
  * el arbol de `tests/` y el de `legacy/`, exentos por directorio. La razon
    de `legacy` --- "sin importadores ni corrida" --- SI se comprueba, en
    `test_la_razon_por_la_que_legacy_esta_exento_sigue_siendo_cierta`; la de
    `tests/` se apoya en que su guardia es otra
    (`tests/test_guardias_de_la_suite.py`).

Las tres primeras exigen ofuscacion deliberada. Contra eso la guardia no es el
AST: es la revision humana, y por eso la marca `# literal-ok` existe -- para
que lo declarado se VEA -- en vez de intentar que el detector lo adivine.

El barrido esta parametrizado por directorio para poder probarse a si mismo
sobre un arbol sintetico: un test que solo recorre un directorio vacio no
prueba nada.
"""

import ast
import io
import re
import tokenize
from pathlib import Path

import pytest

from tests.apoyo import estructura

RAIZ = Path(__file__).resolve().parents[1]
SRC = RAIZ / "src"
MODULOS = SRC / "modulos"
PLANTILLAS = SRC / "plantillas"

# Rutas RELATIVAS a la raiz del barrido, no nombres sueltos (SIS-C-05).
EXENTOS = {"constantes_normativas.py", "criterios_adoptados.py",
           "datos_sitio.py", "tolerancias.py", "dominios.py",
           "constantes_fisicas.py"}

# El registro normativo entra en la lista CON UNA CONDICION QUE LAS OTRAS SEIS
# NO TIENEN: todo literal numerico suyo tiene que estar DENTRO de un objeto de
# transcripcion -- una `FilaDeTabla`, un `Verbatim`, una `Cita`, una `Fuente`,
# un `RangoNormativo`, un `TramoDeModificador`... --, nunca como constante de
# modulo suelta. Sin esa condicion, `src/normativa/` seria el mejor escondite
# del repositorio: un paquete grande, exento entero, donde cualquier valor de
# proyecto podria colarse sin etiqueta.
#
# La comprueba `test_el_registro_normativo_no_esconde_constantes_sueltas`, mas
# abajo. La marca de literal permitido sigue valiendo, para los pocos numeros
# que no son transcripcion (una escala de renderizado, un tamaño de muestra).
PAQUETE_REGISTRO = "normativa"

# EL PAQUETE DE FICHAS DE CRITERIOS (D2). Las 169 fichas que vivian dentro de
# `criterios_adoptados.py` --- exento entero --- se movieron sin reescribir a
# `src/criterios/<dominio>.py`, con `Criterio` y las tablas auxiliares en
# `src/criterios/_base.py`. La exencion las SIGUE, y no se ensancha: cubre
# los `.py` del PRIMER NIVEL de `src/criterios/` y nada mas --- ni un
# subdirectorio suyo ni un `criterios/` anidado en otra parte, que es el
# defecto de SIS-C-05 que los dos branches de arriba ya tuvieron ---. Cada
# literal de esos archivos estaba exento antes por la misma razon: era un
# valor declarado de una ficha o de una tabla de fichas del catalogo de
# criterios. Que los archivos del paquete sean los que el catalogo registra
# lo comprueba `test_el_paquete_de_fichas_es_el_que_el_catalogo_registra`.
PAQUETE_DE_FICHAS = "criterios"

# Los constructores del registro: un numero dentro de la llamada a uno de
# estos ES una transcripcion, y por eso se admite. Se listan por NOMBRE y no
# por importacion para que este test no dependa de que el paquete importe.
CONSTRUCTORES_DE_TRANSCRIPCION = {
    # el objeto documental
    "Fuente", "Cita", "Verbatim", "Verificado", "Ausencia", "Catalogo",
    "Vigencia", "PdfPresenteSinRegistrar",   # EXT-6: T1-01 y PC-23
    "NotaAlPie", "CondicionAplicacion", "Discrepancia", "Parte", "Laguna",
    "Interpretacion", "AfirmacionNegativa", "Transcripcion", "Fundamento",
    # la tabla y sus partes
    "TablaNormativa", "ColumnaDeTabla", "FilaDeTabla", "Modificador",
    "TramoDeModificador", "CorrespondenciaDeTablas", "Acotada", "Integra",
    "Usada", "NoUsada", "PendienteDeCondicion",
    # los rangos
    "IntervaloAdmisible", "TechoUnico", "PisoUnico", "ConjuntoDeMaximos",
    "BandaDeInterpolacion",
    # la paginacion
    "Corrida", "PorCapitulo", "Irregular", "SinDeterminar",
    # las fabricas internas de cada modulo del paquete
    "_cita", "_tabla", "_d", "_ausente", "_firmado", "_fundamento",
}

# La capa de presentacion (SIS-C-06 / NOR-F-02). Los archivos, y los
# constructores y metodos cuyo interior admite un entero de geometria.
# Los .py que NO estan bajo src/ y que hasta S16 no vigilaba nadie. Los tres
# son capa de presentacion o herramienta: ninguno calcula.
# `gui/componentes.py` y `gui/ventana_normativa.py` entran aqui el dia que
# nacen, y no despues: son capa de presentacion como `gui/app.py` --- el
# primero son los componentes de `legacy/Tc.py` movidos a un modulo comun, el
# segundo pinta la ventana emergente de las Sec. 4.2/4.3 --- y dejarlos fuera
# habria reabierto SIS-C-06 con dos archivos nuevos en vez de con dos viejos.
# Lo que la ventana AFIRMA sobre una norma no vive en ninguno de los dos: sale
# de `src/normativa/` via `src/ventana_normativa.py`, de modo que ni un
# numeral ni un valor de tabla pueden esconderse en su geometria de widget.
# `gui/editores.py` entra en E-B (E10) por lo mismo: pinta los editores
# tipados de la pestaña 2 y no calcula nada; su contenido lo deriva
# `src/editores.py`, que SI esta bajo el barrido estrecho de `src/`.
CAPA_DE_PRESENTACION = ("cli.py", "gui/app.py", "gui/ayuda_entrada.py",
                        "gui/componentes.py", "gui/editores.py",
                        "gui/exportacion_pdf.py", "gui/ventana_normativa.py",
                        # UI-3: la ventana del barrido de la pestaña 2 y su
                        # proceso hijo; pintan y lanzan, no calculan.
                        "gui/ventana_barrido.py", "gui/proceso_barrido.py")
# --- T-12 --- `verificar_sesion.py` salio de esta lista (y su entrada del
# censo de marcas de abajo, que era 2): T-12 lo movio a `proceso/` con el
# resto del material de proceso (INF-5.2.2). No es capa de presentacion del
# programa sino una herramienta del proceso de desarrollo, y la regla de
# literales vigila el software calculado.

# `conftest.py` queda fuera Y SE DECLARA POR QUE, que es la mitad que faltaba
# en los hallazgos de esta familia. Sus numeros -- los espesores de pared de
# la corrida de pruebas, la exposicion quimica -- SI son valores de proyecto,
# y por eso no podrian ir a ningun archivo exento; lo que los legitima es que
# entran al calculo por `establecer_valor_dinamico`, el mismo camino que usan
# la GUI y la CLI, de modo que M11 los imprime en el bloque "DECLARADOS SOLO
# PARA ESTA CORRIDA" y nadie los confunde con el expediente. Vigilarlos aqui
# obligaria a marcarlos uno por uno sin defender nada: ya estan declarados,
# que es lo que la marca consigue.
FUERA_DEL_BARRIDO_DECLARADO = {
    "conftest.py",
}

# Directorios enteros fuera del barrido, cada uno CON SU RAZON escrita. Un
# directorio se declara aqui, y no archivo por archivo, porque la razon es del
# directorio.
DIRECTORIOS_FUERA_DEL_BARRIDO = {
    # Codigo HEREDADO. `legacy/Tc.py` es la GUI de referencia que CLAUDE.md
    # manda leer antes de escribir interfaz ("Reutilizar el patron de
    # legacy/Tc.py"): no lo importa ningun modulo, no entra en ninguna corrida
    # y no calcula ninguna alcantarilla. Sus literales son de OTRO programa.
    # Lo que faltaba no era vigilarlo: era que su estatus estuviera ESCRITO en
    # vez de deducirse de que nadie lo mira (SIS-B-10).
    "legacy": "codigo heredado, sin importadores ni corrida (SIS-B-10)",
    # La SUITE. Los numeros de un test son datos de prueba por definicion: el
    # caso patron, el CSV sintetico, el mutante que se inyecta. Vigilarlos
    # convertiria cada test de valor en una falta. Del arbol de tests se
    # vigila OTRA cosa, en tests/test_guardias_de_la_suite.py: que ningun
    # assert compare floats con igualdad exacta.
    "tests": "datos de prueba; su guardia es test_guardias_de_la_suite.py",
    # --- T-12 --- El MATERIAL DE PROCESO (INF-5.2.2): `verificar_sesion.py`,
    # el lector del tracker y los tests de proceso, movidos fuera del
    # entregable. No calculan ninguna alcantarilla ni entran en ninguna
    # corrida; la regla de literales vigila el software calculado.
    "proceso": "material de proceso, fuera del entregable (T-12, INF-5.2.2)",
}
# --- T-12 (H1 de su auditoria) --- Los directorios exentos que una
# EXPORTACION del entregable (`git archive`, la descarga ZIP) no lleva: su
# ausencia no es una exencion caducada. Sin esto la suite exportada fallaba
# aqui (medido por el auditor de T-12).
AUSENTES_EN_UNA_EXPORTACION = frozenset({"proceso"})
CONSTRUCTORES_DE_PRESENTACION = {
    # widgets de tk / ttk / ttkbootstrap
    "Frame", "LabelFrame", "Label", "Button", "Entry", "Text", "Treeview",
    "Separator", "Notebook", "Canvas", "Scrollbar", "Toplevel", "Checkbutton",
    "Combobox", "Radiobutton", "Spinbox", "Progressbar", "Menu", "Style",
    "PanedWindow", "Listbox", "Scale",
    # los dos `tk.Text` con la cara del tema (`gui/componentes.texto_plano`,
    # rediseño visual bloque 1, y `texto_prosa`, bloque 4): reciben `height`
    # en lineas como el Text al que envuelven, y por lo mismo su interior
    # admite el entero de geometria.
    "texto_plano", "texto_prosa",
    # geometria, estilo y configuracion
    "pack", "grid", "place", "configure", "config",
    "columnconfigure", "rowconfigure",
    "grid_columnconfigure", "grid_rowconfigure",
    "minsize", "maxsize", "geometry", "wm_geometry", "resizable",
    # ronda 2 de Windows: `geometry` y `minsize` de una ventana pasan por
    # `comp.geometria_inicial`, que los escala con los ppp en Windows; sus
    # enteros son los mismos px de antes.
    "geometria_inicial",
    "column", "heading", "tag_configure", "create_window", "itemconfigure",
    "yview_scroll", "xview_scroll", "yview_moveto", "xview_moveto",
    "after", "bbox",
    # el reparto de un PanedWindow y de un Notebook (rediseño visual,
    # bloque 2): el peso de cada panel al añadirlo y la posicion del divisor
    # son geometria de widget, como `grid` y `pack`.
    "add", "sashpos",
    # VE-5 (ficha UI4-01): `FilaFluida.agregar` coloca un boton en una fila
    # que se parte sola; su `ipadx`/`ipady` es el relleno que antes iba en el
    # `pack` del mismo boton. Geometria de widget, como `pack`.
    "agregar",
}

NUMEROS_PERMITIDOS = {0, 1, 2}
MARCA = "# literal-ok"
# Las conversiones desde texto por las que un literal se escondia (SIS-C-09).
# Conversores de texto a numero. La lista incluye los constructores obvios y
# tambien los EVALUADORES (`literal_eval`, `eval`, `loads`, `fromhex`), que
# hacen exactamente lo mismo y que la primera version de este detector no
# miraba: `float.fromhex("0x1.2p+2")` es 4.5 escrito de otra forma.
CONVERSORES_DESDE_TEXTO = {"int", "float", "complex", "Decimal", "Fraction",
                           "fromhex", "literal_eval", "eval", "loads"}


def _como_numero(texto: str, base):
    """
    El numero que `texto` representa, o None si no representa ninguno.

    Prueba las tres lecturas que un conversor puede hacer: la decimal, la de
    base con prefijo (`0b111110100` es 500) y la hexadecimal de coma flotante
    (`0x1.2p+2` es 4.5). Con `base` explicita se usa esa.
    """
    limpio = texto.strip()
    if not limpio:
        return None
    if base is not None:
        try:
            return complex(int(limpio, base))
        except (ValueError, TypeError):
            return None
    for lectura in (lambda x: complex(x),
                    lambda x: complex(int(x, 0)),
                    lambda x: complex(float.fromhex(x))):
        try:
            return lectura(limpio)
        except (ValueError, TypeError, OverflowError):
            continue
    return None


def _textos_de_la_llamada(nodo: ast.Call):
    """
    Los `Constant` de texto que alimentan la llamada, en TODO el subarbol de
    sus argumentos y no solo en `args[0]`.

    Recorrer el subarbol es lo que cierra las formas que la primera version
    dejaba pasar: `f"4.572"` (un `JoinedStr`, no un `Constant`),
    `"0.013"[:]`, `"1.35".strip()` y el argumento pasado por nombre,
    `int(x="500")`.
    """
    textos = []
    for parte in list(nodo.args) + [k.value for k in nodo.keywords]:
        for hijo in ast.walk(parte):
            if isinstance(hijo, ast.Constant) and isinstance(hijo.value, str):
                textos.append(hijo)
    return textos


def _base_declarada(nodo: ast.Call):
    """La base literal de un `int(texto, base)`, si la lleva."""
    candidatos = [a for a in nodo.args[1:]]
    candidatos += [k.value for k in nodo.keywords if k.arg == "base"]
    for c in candidatos:
        if isinstance(c, ast.Constant) and isinstance(c.value, int):
            return c.value
    return None


# ---------------------------------------------------------------------------
# El detector
# ---------------------------------------------------------------------------

def _nombre_llamado(nodo: ast.Call):
    """El nombre de lo que se llama: `f(...)` -> 'f', `a.b(...)` -> 'b'."""
    f = nodo.func
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute):
        return f.attr
    return None


def lineas_marcadas(codigo: str) -> set:
    """
    Las lineas cuya MARCA es un comentario de verdad (SIS-C-03).

    Se exige ademas la razon: `# literal-ok:` con texto detras. CLAUDE.md
    escribe la marca con razon obligatoria, y una marca sin razon es
    justamente el literal silencioso que la marca existe para evitar.

    Y NO VALE EN UNA LINEA COMPUESTA (SIS-C-07). Un `;` deja dos sentencias
    bajo un solo comentario, y la marca -- que exime por linea, porque un
    comentario no se puede colgar de un nodo -- blanquearia la segunda con la
    razon de la primera:

        _OCHO = 8; ANCHO_CALZADA_M = 4.572  # literal-ok: el 8 de la formula

    Es el mismo dano que la ficha describe: un comentario que blanquea una
    declaracion que no leyo. La linea compuesta se rechaza entera; partirla
    en dos devuelve cada literal a su propia marca, que es donde el revisor
    lo ve.
    """
    marcadas = set()
    compuestas = _lineas_compuestas(codigo)
    try:
        tokens = tokenize.generate_tokens(io.StringIO(codigo).readline)
        for tok in tokens:
            if tok.type != tokenize.COMMENT:
                continue
            texto = tok.string.strip()
            if not texto.startswith(MARCA + ":"):
                continue
            if not texto[len(MARCA) + 1:].strip():
                continue                   # marca sin razon: no vale
            if tok.start[0] in compuestas:
                continue                   # linea compuesta: la marca no vale
            marcadas.add(tok.start[0])
    except (tokenize.TokenError, IndentationError, SyntaxError):
        pass
    return marcadas


def _lineas_compuestas(codigo: str) -> set:
    """Lineas con un `;` fuera de un string: dos sentencias, una sola marca."""
    lineas = set()
    try:
        for tok in tokenize.generate_tokens(io.StringIO(codigo).readline):
            if tok.type == tokenize.OP and tok.string == ";":
                lineas.add(tok.start[0])
    except (tokenize.TokenError, IndentationError, SyntaxError):
        pass
    return lineas


def _es_tabla_declarada(nodo) -> bool:
    """
    El objeto subscrito es una TABLA declarada, no una secuencia cualquiera.

    Se reconoce por la convencion del repositorio: las tablas y constantes van
    en MAYUSCULAS (`FS`, `CAUDAL_POR_TR`, `F_PGA_TABLA`, `cn.FS`). Un entero
    dentro de un subscript sobre una de ellas es una CLAVE -- una magnitud --
    y no un indice, que es lo unico que CLAUDE.md exime.
    """
    if isinstance(nodo, ast.Name):
        base = nodo.id
    elif isinstance(nodo, ast.Attribute):
        base = nodo.attr
    else:
        return False
    letras = [c for c in base if c.isalpha()]
    return bool(letras) and all(c.isupper() for c in letras)


def _base_del_subscript(nodo):
    """
    El objeto RAIZ de una cadena de subindices: en `TABLA[900][2500]` el
    subscript exterior tiene como valor otro Subscript, no el nombre, y
    preguntar solo por el nivel de arriba dejaba escapar el 2500 --- que es
    el segundo ejemplo que la propia ficha SIS-C-04 escribe.
    """
    while isinstance(nodo, ast.Subscript):
        nodo = nodo.value
    return nodo


def _indices_directos(slice_):
    """
    Los `Constant` que son el INDICE MISMO y no algo dentro de el.

    `x[3]` -> el 3. `x[1:5]` -> el 1 y el 5. `x[1, 2]` -> el 1 y el 2.
    `x[TABLA[900]]` -> NADA: el 900 es la clave de otra tabla, no el indice
    de x, y tiene que seguir su propio camino.
    """
    if isinstance(slice_, ast.Constant):
        return [slice_]
    if isinstance(slice_, ast.Slice):
        return [n for n in (slice_.lower, slice_.upper, slice_.step)
                if isinstance(n, ast.Constant)]
    if isinstance(slice_, ast.Tuple):
        return [n for n in slice_.elts if isinstance(n, ast.Constant)]
    return []


def _base_es_un_nombre(nodo) -> bool:
    """
    La base del subscript es un NOMBRE (o un atributo, o una cadena de
    subscripts sobre uno), y no una expresion cualquiera.

    Sin esta condicion, `_Clave()[4572]` -- una clase de tres lineas con
    `__getitem__` -- convierte cualquier entero en "indice", porque la base es
    un `Call` y `_es_tabla_declarada` responde False sobre el.
    """
    return isinstance(_base_del_subscript(nodo), (ast.Name, ast.Attribute))


def _nodos_de_indice(arbol: ast.AST) -> set:
    """
    Constantes enteras que son indice o limite de rebanada: x[3], x[1:5].

    NO exime la clave de una tabla declarada: `CAUDAL_POR_TR[500]` cae
    (SIS-C-04). Tampoco exime el SUBARBOL del slice, solo el indice directo:
    `lector[TABLA['dual'][4]]` deja caer el 4, que es clave de TABLA y no
    indice de `lector`. Ni acepta como base una expresion cualquiera.
    """
    exentos = set()
    for nodo in ast.walk(arbol):
        if not isinstance(nodo, ast.Subscript):
            continue
        if not _base_es_un_nombre(nodo.value):
            continue
        if _es_tabla_declarada(_base_del_subscript(nodo.value)):
            continue
        for hijo in _indices_directos(nodo.slice):
            if isinstance(hijo.value, int) and not isinstance(hijo.value, bool):
                exentos.add(id(hijo))
    return exentos


def _permitido(valor) -> bool:
    """
    0, 1 y 2, y sus equivalentes float. Un COMPLEJO nunca (SIS-C-08): `0j`
    y `2+0j` son iguales a 0 y a 2 y se colaban por la comparacion de valor.
    """
    if isinstance(valor, complex):
        return False
    return valor in NUMEROS_PERMITIDOS


def _literales_escondidos_en_texto(arbol: ast.AST):
    """
    `int("13")`, `float("4.6")`, `int("500")`: un valor de proyecto escrito
    como texto y convertido (SIS-C-09). Devuelve [(linea, texto), ...].

    LA BARRERA NO ES "el argumento es un Constant str en args[0]". Esa era la
    primera version y tenia una pulgada de ancho: `float(f"4.572")`,
    `float("0.013"[:])`, `float("1.35".strip())`, `int("0b111110100", 2)`,
    `float.fromhex("0x1.2p+2")`, `ast.literal_eval("4.572")` y `int(x="500")`
    la cruzaban todos. Hoy se mira TODO texto del subarbol de argumentos, con
    las tres lecturas de `_como_numero` y con la base declarada si la hay.

    Lo que sigue fuera, y se declara: si el texto llega por un NOMBRE
    (`float(TECHO)`), este detector no lo ve -- resolverlo exigiria ejecutar
    el modulo. Ese caso lo cubre el propio literal donde se declare el
    nombre, que si esta en el arbol.
    """
    hallazgos = []
    for nodo in ast.walk(arbol):
        if not isinstance(nodo, ast.Call):
            continue
        if _nombre_llamado(nodo) not in CONVERSORES_DESDE_TEXTO:
            continue
        base = _base_declarada(nodo)
        for arg in _textos_de_la_llamada(nodo):
            valor = _como_numero(arg.value, base)
            if valor is None:
                continue                   # no era un numero: no es un literal
            if valor.imag == 0 and _permitido(valor.real):
                continue
            hallazgos.append((arg.lineno, arg.value))
    return hallazgos


def literales_numericos(codigo: str, nombre: str = "<memoria>"):
    """
    Todos los literales numericos, sin aplicar ninguna exencion. Sirve para
    comprobar que un archivo exento declara valores de verdad: en dominios.py
    los numeros llevan la marca de literal permitido y `literales_prohibidos`
    los dejaria pasar, con lo que el archivo pareceria vacio de valores.
    """
    arbol = ast.parse(codigo, filename=nombre)
    hallazgos = []
    for nodo in ast.walk(arbol):
        if not isinstance(nodo, ast.Constant):
            continue
        valor = nodo.value
        if isinstance(valor, bool) or not isinstance(valor, (int, float, complex)):
            continue                      # los strings y None no son literales numericos
        hallazgos.append((nodo.lineno, valor))
    return sorted(hallazgos)


def literales_prohibidos(codigo: str, nombre: str = "<memoria>"):
    """Devuelve [(linea, valor), ...] de los literales numericos no permitidos."""
    arbol = ast.parse(codigo, filename=nombre)
    marcadas = lineas_marcadas(codigo)
    de_indice = _nodos_de_indice(arbol)
    hallazgos = []
    for nodo in ast.walk(arbol):
        if not isinstance(nodo, ast.Constant):
            continue
        valor = nodo.value
        if isinstance(valor, bool) or not isinstance(valor, (int, float, complex)):
            continue
        if id(nodo) in de_indice:
            continue
        if _permitido(valor):             # 2 y 2.0 entran por igual; 2+0j no
            continue
        if nodo.lineno in marcadas:       # la marca vale en SU linea, no en la siguiente
            continue
        hallazgos.append((nodo.lineno, valor))
    for linea, texto in _literales_escondidos_en_texto(arbol):
        if linea not in marcadas:
            hallazgos.append((linea, texto))
    return sorted(hallazgos, key=lambda par: (par[0], repr(par[1])))


def _nodos_dentro_de(arbol: ast.AST, constructores: set) -> set:
    """
    Los `id()` de los nodos que caen DENTRO de la llamada a uno de esos
    constructores. Se marca el subarbol entero, no solo los argumentos
    directos: una `FilaDeTabla` lleva su `valores={...}` con los numeros
    dentro de un dict, y un `ConjuntoDeMaximos` dentro de ese dict; un
    `ttk.Label(...)` lleva su `font=("Segoe UI", 9)` dentro de una tupla.
    """
    dentro = set()
    for nodo in ast.walk(arbol):
        if not isinstance(nodo, ast.Call):
            continue
        if _nombre_llamado(nodo) not in constructores:
            continue
        for hijo in ast.walk(nodo):
            dentro.add(id(hijo))
    return dentro


def literales_fuera_de_transcripcion(codigo: str, nombre: str = "<memoria>"):
    """Literales de `src/normativa/` que no son transcripcion ni estan marcados."""
    arbol = ast.parse(codigo, filename=nombre)
    marcadas = lineas_marcadas(codigo)
    dentro = _nodos_dentro_de(arbol, CONSTRUCTORES_DE_TRANSCRIPCION)
    sueltos = []
    for nodo in ast.walk(arbol):
        if not isinstance(nodo, ast.Constant):
            continue
        valor = nodo.value
        if isinstance(valor, bool) or not isinstance(valor, (int, float, complex)):
            continue
        if _permitido(valor) or id(nodo) in dentro or nodo.lineno in marcadas:
            continue
        sueltos.append((nodo.lineno, valor))
    return sorted(sueltos)


def _nodos_de_argumento_directo(arbol: ast.AST, constructores: set) -> set:
    """
    Los `id()` de los literales que son ARGUMENTO DIRECTO de una llamada de
    presentacion, o elemento de una tupla o lista literal que sea argumento
    (para que `font=("Segoe UI", 9)` y `padding=(10, 0)` sigan pasando).

    NO se marca el subarbol entero, como si se hace con la transcripcion del
    registro: dentro de `etiqueta.configure(text=f"D = {int(D_m * 1000)} mm")`
    el 1000 es una conversion de unidades --- un numero que SI entra en un
    calculo --- y no geometria de widget. La exencion tiene que llegar hasta
    donde llega la geometria y no mas.
    """
    directos = set()

    def marcar(nodo):
        if isinstance(nodo, ast.Constant):
            directos.add(id(nodo))
        elif isinstance(nodo, (ast.Tuple, ast.List)):
            for elemento in nodo.elts:
                marcar(elemento)
        elif (isinstance(nodo, ast.UnaryOp) and isinstance(nodo.op, ast.USub)
              and isinstance(nodo.operand, ast.Constant)):
            directos.add(id(nodo.operand))

    propios = _definidos_en_el_archivo(arbol)
    for nodo in ast.walk(arbol):
        if not isinstance(nodo, ast.Call):
            continue
        nombre = _nombre_llamado(nodo)
        if nombre not in constructores or nombre in propios:
            continue
        for argumento in list(nodo.args) + [kw.value for kw in nodo.keywords]:
            marcar(argumento)
    return directos


def _definidos_en_el_archivo(arbol: ast.AST) -> set:
    """
    Los nombres que el propio archivo define: funciones, clases y asignaciones.

    La lista de constructores de presentacion se compara por NOMBRE, que es lo
    unico que hay sin ejecutar el modulo. Sin esta condicion basta con LLAMAR
    a una funcion propia como se llama un widget --

        def Label(x): return x
        DIAMETRO_MM = Label(4572)

    -- para que sus enteros queden exentos. Un `Label` definido aqui no es el
    de tkinter, y su argumento no es geometria de nada.
    """
    propios = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            propios.add(nodo.name)
        elif isinstance(nodo, ast.Assign):
            for destino in nodo.targets:
                if isinstance(destino, ast.Name):
                    propios.add(destino.id)
        elif isinstance(nodo, ast.AnnAssign) and isinstance(nodo.target, ast.Name):
            propios.add(nodo.target.id)
    return propios


def literales_de_presentacion_prohibidos(codigo: str, nombre: str = "<memoria>"):
    """
    La regla estrechada de la capa de presentacion (SIS-C-06 / NOR-F-02):
    un ENTERO dentro de una llamada de presentacion pasa; un float o un
    complejo cae siempre; lo demas cae salvo marca.
    """
    arbol = ast.parse(codigo, filename=nombre)
    marcadas = lineas_marcadas(codigo)
    dentro = _nodos_de_argumento_directo(arbol, CONSTRUCTORES_DE_PRESENTACION)
    # Una clave de tabla NO se blanquea por estar dentro de una llamada de
    # presentacion: `lbl.config(text=str(CAUDAL_POR_TR[500]))` seria la forma
    # obvia de colar un entero de proyecto por este hueco (misma regla que
    # SIS-C-04, aplicada aqui tambien).
    claves_de_tabla = set()
    for nodo in ast.walk(arbol):
        if (isinstance(nodo, ast.Subscript)
                and _es_tabla_declarada(_base_del_subscript(nodo.value))):
            for hijo in ast.walk(nodo.slice):
                if isinstance(hijo, ast.Constant) and isinstance(hijo.value, int):
                    claves_de_tabla.add(id(hijo))
    hallazgos = []
    for nodo in ast.walk(arbol):
        if not isinstance(nodo, ast.Constant):
            continue
        valor = nodo.value
        if isinstance(valor, bool) or not isinstance(valor, (int, float, complex)):
            continue
        if _permitido(valor):
            continue
        if not isinstance(valor, int):
            # UN FLOAT O UN COMPLEJO CAE SIEMPRE, TAMBIEN CON MARCA. La marca
            # es justo la forma en que un valor de proyecto se camuflaria
            # aqui: gui/app.py lleva 27 marcas legitimas de "ancho de columna,
            # px", y una vigesimo octava que dijera lo mismo sobre un 4.5
            # pasaria inadvertida en revision. La geometria de widget es
            # entera por construccion, de modo que no se pierde nada.
            hallazgos.append((nodo.lineno, valor))
            continue
        if nodo.lineno in marcadas:
            continue
        if id(nodo) in dentro and id(nodo) not in claves_de_tabla:
            continue                      # geometria de widget: no es magnitud
        hallazgos.append((nodo.lineno, valor))
    for linea, texto in _literales_escondidos_en_texto(arbol):
        # AQUI LA MARCA TAMPOCO SALVA A UN NO-ENTERO, por la misma razon que
        # arriba. `float(f"4.572")` es un float escrito de otra forma, y si la
        # marca lo eximiera, el absoluto que este archivo declara --- "un
        # float cae siempre" --- seria falso justo por la via que SIS-C-09
        # describe.
        valor = _como_numero(texto, None)
        entero = valor is not None and valor.imag == 0 and valor.real.is_integer()
        if linea not in marcadas or not entero:
            hallazgos.append((linea, texto))
    return sorted(hallazgos, key=lambda par: (par[0], repr(par[1])))


def barrido(raiz: Path) -> dict:
    """
    Recorre un arbol .py y devuelve {ruta relativa POSIX: [(linea, valor), ...]}.

    LA CLAVE ES POSIX Y NO `str(Path)`, y es una condicion del contrato y no un
    detalle: `EXENTOS` esta escrito con `/`, y los tests comparan las claves
    contra literales escritos con `/`. Con el separador del sistema, en Windows
    el barrido devolvia `modulos\\dominios.py` y esas comparaciones fallaban
    -- SIS-C-05 acusando un defecto de exencion donde solo habia un separador
    distinto --.
    La normalizacion vivia repartida: la comprobacion de exentos ya la hacia
    aqui, y un test se la hacia por su cuenta sobre las claves devueltas. Dos
    parches en los extremos de la misma cadena; se normaliza UNA vez, en el
    unico sitio que construye la clave.
    """
    faltas = {}
    for ruta in sorted(raiz.rglob("*.py")):
        relativa = ruta.relative_to(raiz)
        if relativa.as_posix() in EXENTOS:
            continue                       # por RUTA, no por nombre (SIS-C-05)
        if len(relativa.parts) == 2 and relativa.parts[0] == PAQUETE_DE_FICHAS:
            continue                       # D2: `criterios/*.py`, solo el primer nivel
        if relativa.parts[:1] == (PAQUETE_REGISTRO,):
            # Exento del barrido general y sujeto al suyo, mas estrecho.
            #
            # LA COMPROBACION ES POR RUTA Y SOLO EN LA RAIZ, no por nombre a
            # cualquier profundidad. Esta rama tenia el mismo defecto que
            # SIS-C-05 denuncia de la lista de exentos, una linea mas arriba:
            # con `PAQUETE_REGISTRO in relativa.parts`, un
            # `src/modulos/normativa/valores.py` quedaba fuera del barrido
            # general Y fuera del estrecho -- que solo mira
            # `(SRC / "normativa").rglob(...)` --, de modo que no lo miraba
            # NADIE. Arreglar el primer branch y dejar este era cerrar la
            # puerta y dejar la ventana.
            continue
        # utf-8-sig y no utf-8: un editor de Windows puede dejar BOM y el
        # interprete de Python lo acepta. El barrido tiene que leer lo mismo
        # que ejecuta el programa, o falla por sintaxis en vez de reportar.
        hallazgos = literales_prohibidos(ruta.read_text(encoding="utf-8-sig"), ruta.name)
        if hallazgos:
            faltas[relativa.as_posix()] = hallazgos
    return faltas


def _detalle(faltas: dict) -> str:
    return "\n".join(
        f"  {archivo}: " + ", ".join(f"linea {n} -> {v!r}" for n, v in hallazgos)
        for archivo, hallazgos in faltas.items()
    )


# ---------------------------------------------------------------------------
# El censo de marcas: la exencion se declara, no se reparte
# ---------------------------------------------------------------------------
#
# La marca exime POR LINEA, porque un comentario no se puede colgar de un nodo
# del AST. Eso deja un resto de SIS-C-07 que ninguna regla sintactica cierra:
# una sola sentencia con varios literales queda entera bajo una razon que solo
# explica uno de ellos --
#
#     return (D ** 2 / 8) * (theta - sen(theta)) * 1.35 + 4.572
#     # literal-ok: el 8 de A=(D^2/8)(theta - sen theta)
#
# -- y la linea es indistinguible en revision de la legitima.
#
# Se cierra con la herramienta que el proyecto ya usa para la deuda declarada
# (`MAX_REFERENCIAS_DE_PROSA` en src/normativa/manifiesto.py, y los dos cupos
# de tests/test_guardias_de_la_suite.py): un CENSO POR ARCHIVO, exacto. Cada
# literal que una marca exime esta contado aqui. Anadir uno obliga a tocar
# este numero en el mismo commit, que es exactamente la visibilidad en
# revision que CLAUDE.md le pide a la marca ("la marca lo declara y lo hace
# visible en revision"). Un literal colado bajo la razon de otro mueve el
# conteo y el test lo dice, con archivo y con la diferencia.
#
# El censo es EXACTO y no un techo: retirar una marca tambien tiene que
# declararse, o el numero se convierte en un colchon donde caben marcas
# nuevas sin que nadie las vea.
CENSO_DE_MARCAS = {
    # 4 -> 3 en EXT-9: `_fmt` (los decimales por defecto con que el informe
    # escribe una magnitud) se mudo con el servicio de calculo a
    # `src/servicio.py`, donde escribe los mensajes de dos bloqueos ademas del
    # volcado. Ningun literal nacio ni murio: el censo suma igual.
    # 3 -> 4 en VE-5 (ficha UI5-01 c): `CODIGO_ESCRITURA_FALLIDA = 3`, el
    # codigo de salida de una escritura que falla. Es un codigo del proceso,
    # no una magnitud.
    "cli.py": 4,
    "src/servicio.py": 1,
    # EXT-10: `FORMATO_SESION = 3`. El 2 estaba exento por ser 2; el 3 no lo
    # esta y lleva marca: es la version del formato, no una magnitud.
    # 1 -> 2 en UI-1: `FORMATO_SESION = 4` y el escalon anterior con nombre,
    # `FORMATO_V3 = 3`, que la migracion v2 -> v3 escribe y compara. Las dos
    # son versiones del formato, no magnitudes.
    "src/sesion.py": 2,
    # Revision de UI-5 (H3): los bits de permiso POSIX de un archivo nuevo
    # antes de la mascara del proceso (0o666), con que la escritura atomica
    # da a un archivo que no existia el modo de siempre y no el 0600 de su
    # temporal. Es un modo del sistema de archivos, no una magnitud.
    "src/escritura_atomica.py": 1,
    # VE-5 (ficha C8-02): cuantos caracteres de cada huella lleva el rotulo
    # de una corrida para comparar. Presentacion, no una magnitud.
    "src/estado_del_expediente.py": 1,
    # 28 -> 24 + 4: `Tooltip` y `MarcoScroll` se MOVIERON a
    # `gui/componentes.py` para que la ventana emergente los reutilice en vez
    # de copiarlos, y sus cuatro marcas viajaron con ellos (tres de offset de
    # tooltip, una del notch de la rueda). Ningun literal nacio ni murio: el
    # censo lo demuestra sumando igual.
    # 24 -> 41 en G4: la ventana de traza de procedencia (`_pintar_traza`)
    # trae 17 marcas nuevas, todas geometria de presentacion --- el tamano
    # inicial del Toplevel, margenes y espaciados del Text, y las sangrias de
    # los tags que separan los tres registros tipograficos ---. Ninguna es
    # una magnitud del expediente: el contenido lo produce
    # `src/traza_punto.py`, que no lleva ni un literal.
    # 41 -> 43 en EXT-8: la cadencia del sondeo del subproceso del PDF
    # (`CADENCIA_SONDEO_PDF_MS`, ms) y el ancho de ajuste del rotulo visible
    # del motivo de los exportadores. Ninguna es magnitud del expediente.
    # 43 -> 45 en E-B: los anchos de las dos columnas nuevas de la pestaña 4
    # (responsable, evidencia). Geometria de presentacion; el tamano de la
    # ventana de comparacion es una cadena de Tk («900x500») y no un literal
    # numerico, y por eso no lleva marca.
    # 50 -> 58 en el bloque 2 del rediseño visual: los anchos de las ocho
    # columnas de las dos tablas del detalle de la pestaña 3 (verificaciones
    # con su estado, bloqueos con su tipo). Geometria de presentacion; el
    # contenido lo da el `InformePunto`.
    # 58 -> 65 en C4: ancho de la columna `donde` en `tree_criterios` (+1) y
    # seis columnas del panel hermano `tree_datos_bloqueantes` en pestaña 4.
    "gui/app.py": 65,
    # La ayuda de entrada de S22, mas la pestana de conceptos de G5. Ninguno
    # es una magnitud del expediente: la mascara del bit de Control de Tk
    # (0x4), los dos altos en lineas de las dos cajas copiables --- la cabecera
    # del CSV y el esqueleto del JSON ---, los pesos de los DOS `PanedWindow`
    # (tabla/detalle del CSV, y prosa/glosario de conceptos) y los anchos de
    # las columnas del Treeview del glosario, que son tupla de modulo y no
    # argumento directo del widget.
    "gui/ayuda_entrada.py": 16,
    # 4 -> 6 en EXT-8 (PC-17): el notch de la rueda paso de la linea de
    # `_rueda` a `NOTCH_RUEDA` (misma marca) y entraron los dos numeros de
    # boton de X11 (`BOTON_RUEDA_ARRIBA`, `BOTON_RUEDA_ABAJO`), que son
    # aritmetica del evento y no geometria de widget.
    # 6 -> 9 en el bloque 1 del rediseño visual: los tres cuerpos de letra
    # del tema (`CUERPO_PT`, `PEQUENA_PT`, `TITULO_PT`), nombrados en el
    # unico sitio donde se decide la tipografia. Son los que sustituyen a
    # las tres marcas que `gui/ventana_normativa.py` llevaba por lo mismo
    # (y que por eso desaparecen de su fila): el censo sube 3 aqui y baja 3
    # alli, y ninguna magnitud del expediente entro ni salio.
    # 9 -> 10 en el bloque 1b: `CONTEXTO_DPI_POR_MONITOR_V2 = -4`, el
    # pseudo-handle de la API de Windows con que el proceso se declara
    # consciente de DPI por monitor. Es un identificador del sistema
    # operativo, no una magnitud.
    # 10 -> 12 en VE-5 (fichas UI3-01 y UI4-01): el margen interior de
    # `MarcoScroll` pasa a parametro (`relleno`, 14 px por defecto) y el
    # hueco entre botones de `FilaFluida` (8 px). Geometria de widget.
    # 12 -> 18 en la ronda 2 de Windows: `PPP_DE_DISENO` (los 96 ppp del
    # 100 % de Windows a los que se escribieron las geometrias), el indice
    # de `SystemParametersInfoW` y los cuatro de `GetSystemMetrics` de la
    # API de Windows con que `geometria_inicial` ajusta la ventana al area
    # de trabajo. Identificadores del sistema y escala de pantalla, no
    # magnitudes.
    "gui/componentes.py": 18,
    # EXT-8 (PC-11): el umbral de puntos a partir del que se ofrece la via
    # del navegador --- una MEDIDA del dictamen, no un valor de proyecto ---
    # y las lineas de la cola del diagnostico del hijo.
    "gui/exportacion_pdf.py": 3,
    # UI-3: la cadencia del sondeo del hijo del barrido (ms) y las lineas de
    # la cola de su diagnostico; las mismas dos naturalezas que las de
    # `gui/exportacion_pdf.py`. Ninguna es magnitud del expediente.
    "gui/ventana_barrido.py": 1,
    # 1 -> 2 en la revision de UI-3 (H3): `TOPE_AL_TERMINAR_S`, la espera
    # acotada, al cerrar, a que el hijo terminado salga (s).
    "gui/proceso_barrido.py": 2,
    # `gui/ventana_normativa.py` llevaba 3: los tres cuerpos de letra de la
    # ventana, nombrados porque un tamano dentro de un condicional no es
    # argumento DIRECTO de un widget. El bloque 1 del rediseño visual los
    # movio al tema (`gui/componentes.py`, ver arriba) y la ventana los pide
    # por nombre: 3 -> 0, y por eso desaparece del censo.
    # 4 -> 5 en S20: `MILIMETROS_POR_METRO`, la conversion al DIAMETRO
    # DESIGNADO de las normas de producto, que tabulan en milimetros enteros
    # mientras el calculo trabaja en metros. Misma naturaleza que
    # `METROS_POR_KM` y `CENTIMETROS_POR_METRO`, que ya estaban: es la
    # definicion de la unidad, no un valor de proyecto.
    # 5 -> 4 en PF-6 (R48-007): `CBR_MAX_FISICO = 100.0` se retiro contra la
    # fuente primaria y quedo `CBR_MIN_FISICO = 0.0`, cuyo literal es exento
    # (cero) y cuya marca por tanto no exime nada: se conserva como
    # justificacion escrita, igual que las demas del archivo, pero no cuenta.
    # 4 -> 5 en T-2: el techo de la profundidad del receptor medido.
    # 5 -> 7 en T-4: `PH_MAX_FISICO = 14.0` (el techo de la escala de pH con
    # que la puerta rechaza un ensayo mal tecleado) y `PPM_POR_PORCIENTO =
    # 10000` (la definicion de la unidad con que los sulfatos del suelo, en
    # ppm, entran a la Tabla 4.4 de E.060, que esta en % en peso).
    # 7 -> 8 en la auditoria de T-4 (H11): `PPM_MAX_FISICO = 1000000`, el
    # techo de una concentracion en ppm (el 100 % de la muestra).
    # 8 -> 10 en T-1: `MINUTOS_POR_HORA = 60` y `HECTAREAS_POR_KM2 = 100`, las
    # dos conversiones de unidad del capitulo III del Manual de Hidrologia.
    # 10 -> 11 en T-8: `PORCENTAJE_POR_UNIDAD`, la definicion del
    # porcentaje (el auditor de T-8 lo saco de constantes_normativas).
    # 11 -> 12 en T-7a: `DIMENSION_CABEZAL_MAX_M`, el techo fisico de una
    # dimension declarada del cabezal (rechaza una cota tecleada por altura).
    # 12 -> 13 en T-7b: `ANCHO_DERECHO_VIA_MAX_M`, el techo fisico del ancho
    # del derecho de via declarado (rechaza un ancho tecleado en otra unidad).
    # 13 -> 15 en almacenamiento-terraplen (TPE-01): `SEGUNDOS_POR_MINUTO` y
    # `MILIMETROS_POR_CM`, dos conversiones de unidad del hidrograma.
    "src/dominios.py": 15,
    # UNA sola: `CIFRAS_MAGNITUD = 3`, los decimales con que la traza de la
    # memoria imprime una magnitud (§4.4). Es de la misma naturaleza que los
    # `FMT_*` de M11 --- cuantos decimales se escriben, no cuanto vale nada ---
    # y por eso se nombra una vez aqui en vez de repetirse como un 3 suelto en
    # cada `Magnitud(...)` de cada modulo de calculo: asi el barrido tiene una
    # linea que mirar y no ochenta. `CIFRAS_FACTOR = 2` y
    # `CIFRAS_PORCENTAJE = 1` no cuentan porque la regla exime el 0, el 1 y
    # el 2. La segunda es `CIFRAS_FINA = 4`, los cuatro decimales de la
    # pendiente y de n: con tres, una S de 0.0006 se imprime 0.001 y la caida
    # S*L deja de poder recomputarse desde la memoria (MAT-D9).
    # 2 -> 5 en C1, con la abstraccion `Seccion`: los tres literales que
    # bajaron de M3 y M4 al mudarse ahi la geometria del barril -- el 8 de
    # A = (D^2/8)(theta - sen theta), el 4 del area llena pi*D^2/4 y el 4 del
    # radio hidraulico lleno D/4 --. NO son literales nuevos: son los mismos
    # que M3.area, M4.area_llena y M4.radio_hidraulico_lleno traian marcados,
    # y por eso el censo de esos dos archivos baja en la misma medida.
    # 5 -> 6 en C4, con `SeccionRectangular`: el exponente 1/3 de
    # y_c = (q^2/g)^(1/3), la solucion cerrada del tirante critico. Es UNO y
    # no dos aunque la sesion marcara dos lineas: el `2` del cuadrado lleva su
    # marca -- el prompt de C4 la pedia, y hace visible en revision que ese 2
    # es el de la formula -- pero no cuenta aqui, porque la regla ya exime el
    # 0, el 1 y el 2. Los otros dos numeros de la clase --- el 2 de
    # P = B + 2y y el 2 de R = B*H/(2(B+H)) --- son el mismo caso.
    # 6 -> 7 en C7: el `pi/4` de `SeccionCircular.area_exterior`, que NO es
    # un literal nuevo -- es el MISMO que estaba en
    # `M8.empuje_flotacion_kn_m`, y viajo aqui con la geometria --. El
    # censo lo demuestra sumando igual: M8 baja de 1 a 0 en el mismo
    # commit. Es el patron que las cuatro marcas de `gui/componentes.py`
    # ya dejaron escrito mas arriba.
    # --- D3 --- `src/modelos.py` pasó a ser el paquete `src/modelos/`; las 7
    # marcas son las MISMAS (5 + 2), repartidas por donde vive su tipo:
    # las cinco de la geometría de `SeccionRectangular`/`SeccionCircular` en
    # `conducto.py` y las dos de `CIFRAS_*` en `memoria.py`.
    "src/modelos/conducto.py": 7,   # C6: 2 c^2 y sqrt(2) de las cartelas
    "src/modelos/memoria.py": 2,
    # 3 -> 5 en S20, con la Sec. 1.3 ("TW se calcula, no se mide"): el 2 de
    # `perimetro_trapecial` (los DOS taludes de un trapecio), la semilla y la
    # duplicacion del corchete de Brent sobre el tirante del receptor, y el
    # tope de duplicaciones. Ninguno es un valor de proyecto: dos son
    # geometria de la seccion y los otros el alcance de una busqueda -- no
    # dicen cuan hondo puede ser un dren, dicen cuando dejar de buscar.
    # 5 -> 4 en C1: el 8 de A = (D^2/8)(theta - sen theta) se fue a
    # `modelos.SeccionCircular` con el resto de la geometria del barril. Los
    # cuatro que quedan son los exponentes de Manning (dos veces), el tope de
    # duplicaciones del corchete y el 2/3 de la rama de velocidades.
    "src/modulos/M3_hidraulica.py": 8,   # EXT-2 (PC-06): Q_lleno con los exponentes de Manning; VE-3.7: centroide del trapecio, Manning y Sf medio del paso directo
    # 5 -> 3 en C1, por la misma mudanza: el 4 del area llena pi*D^2/4 y el
    # 4 del radio hidraulico lleno D/4 se fueron a
    # `modelos.SeccionCircular`. `area_llena` y `radio_hidraulico_lleno`
    # siguen aqui, pero ya no escriben la formula: la piden a la seccion.
    # Los tres que quedan son los exponentes de A^3/T (dos) y el 4/3 de la
    # friccion de Sec. 4.3.
    # 3 -> 8 en E-A: el 4/3 de la Ec. 3.7 en las dos pendientes de friccion
    # del perfil (`_pendiente_friccion`, `_pendiente_friccion_llena`; dos
    # literales por linea, el 4 y el 3) y el 100 que lleva la fraccion llena
    # a porcentaje en el TEXTO del paso 4.3c. 8 -> 9 en VE-4d: el exponente
    # 1.5 de la Ec. 3.9 del HDS-5 (`caudal_sobre_la_plataforma`). 9 -> 10
    # en el paso 4 (caja de entrada): las Ecs. 7.14 y 7.15 de HEC-22
    # despejadas en `ingreso_a_la_caja` ((2g)^0.5, el 2/3 y el 2g). 10 -> 11
    # en hidraulica-envolvente: el 100 que lleva la diferencia entre los dos
    # metodos a porcentaje en el TEXTO del paso 4.3e.
    "src/modulos/M4_control.py": 11,
    # --- hidraulica-envolvente --- 0 -> 1: el mismo 100 de la diferencia
    # entre los dos metodos, en la celda «Perfil» de la tabla de diseño.
    "src/modulos/M11_reporte/tablas_diseno.py": 1,
    # 0 -> 9 con la Log Pearson III (2026-12-03): el 3 del tercer momento y
    # del s³ y el n < 3 del (n − 2) del coeficiente de asimetria, ec.
    # (11.3.7) de Chow (tres); y las potencias 3, 4 y 5 de k y las dos
    # fracciones 1/3 de la aproximacion de Kite, ec. (12.3.10) (seis). Son
    # la forma de las dos ecuaciones; el 6 de k = Cs/6 y la base 10 estan en
    # constantes_normativas (KITE_DIVISOR_ASIMETRIA, LP3_BASE_LOGARITMO).
    "src/modulos/MH_hidrologia.py": 9,
    # --- T-5 --- 0 -> 27 con la Fase 8 real (INF-3.3.5). Todos son
    # coeficientes de las ecuaciones TRANSCRITAS de AASHTO LRFD que M8
    # escribe en la forma de la fuente: el 0.06 D_i y el 100 de (1 + IM/100)
    # de 3.6.1.2.6b; el 24, el 48 y el 12 del pandeo de 12.7.2.4; el 0.75 de
    # F_1 (12.7.2.2-3 y 12.12.3.5-6, dos lineas); el 0.11 D_o del prisma
    # (12.12.3.7-3); los cuatro de VAF (12.12.3.5-3) y los dos de F_2
    # (12.12.3.5-8); el 1.2, el 3 de 1/3 y el 3 de 2/3 del pandeo general
    # (12.12.3.10.1e-2) y los dos de R_h (-3); el 0.061 y el cubo de R de
    # Spangler (12.12.2.2-2); el 0.20 de F_e del marco (12.11.2.2.1-2) y el 8 de
    # w L^2/8; el 4 del radio medio (D + D_o)/4 y el cubo del factor de
    # unidad mm4/mm -> m4/m; y dos de presentacion (los cinco decimales de
    # una deformacion y el 100 del porcentaje de la deflexion admisible).
    # NINGUNO es un valor de proyecto: los valores estan en
    # constantes_normativas (bloque T-5) y criterios_adoptados.
    # 29 -> 30 en VE-4f: el 100 de (1 + IM/100) de la franja de 4.6.2.10.2
    # (`_carga_viva_en_la_franja`).
    # 30 -> 58 en VE-5 (m8), el portico del marco: los 6 grados de libertad
    # del elemento, los puntos y pesos de Gauss de 3 puntos, los
    # coeficientes 12, 6, 4 de la viga de Euler-Bernoulli, las funciones de
    # forma de Hermite, el h^3/12 de la inercia, el centroide del trapecio y
    # el L^3/12 de la distribucion lineal, el 90 del angulo de friccion y el
    # 0.20 de F_e (12.11.2.2.1-2). Ninguno es un valor de proyecto.
    # 59 -> 62 en el paso 5 (Winkler): el 12 del phi de la viga de
    # Timoshenko (los coeficientes de la matriz siguen en una sola
    # sentencia), el 5/6 del area de cortante del rectangulo y el
    # G = 1/(2(1 + nu)) con E = 1.
    "src/modulos/M8_estructural.py": 62,           # paso 3: % a fraccion de 9.7.3.2
    # --- losas de aproximacion (M8b) --- 11 en 9 lineas: los tres % a
    # fraccion (IM de 3.6.2.1 y 3.6.2.2, distribucion de 9.7.3.2), los
    # w L^2/8 de la viga simple y w L^2/12 de la biempotrada, y el centro
    # (k + 0.5) de cada tramo de la huella repartida.
    "src/modulos/M8b_losa_aproximacion.py": 11,
    # --- auditoria Fable 09/12 (m-5) --- los tres escalones de ru
    # intermedios del barrido que imprime V7-L.
    "src/modulos/ML_licuefaccion.py": 4,
    # 1 -> 0 en C7, y por eso desaparece del censo: el `pi/4` de la
    # subpresion se fue a `SeccionCircular.area_exterior`. M8 dejo de
    # saber que forma tiene el conducto, que es justo lo que se buscaba.
    # 6 -> 13 en T-7b: SIETE marcas del ensamble de estabilidad, todas
    # geometria pura del centroide de una figura -- el tercio de la altura
    # de un triangulo de presion (suelo seco, suelo sumergido y agua), el
    # del triangulo de la pantalla trapecial (en x y en z), el de la cuña de
    # relleno sobre el talon, y el del trapecio de la subpresion --. Ninguna
    # es un valor de proyecto: los factores y las tablas estan en
    # constantes_normativas (bloque T-7b) y en criterios_adoptados.
    # 13 -> 18 en T-7c: CINCO marcas, todas geometria del centroide de una
    # figura -- el 3 del triangulo y del trapecio (`LADOS_DEL_TRIANGULO`,
    # que lo nombra una vez para la presion de contacto lineal), el del
    # centro de gravedad del cuerpo trapecial del muro de gravedad, y el
    # tercio de la altura de los tres triangulos de presion (suelo seco,
    # suelo sumergido y agua) sobre una seccion del cuerpo --. Ninguna es
    # un valor de proyecto: los factores de resistencia, los coeficientes
    # de AASHTO y de E.060 y sus conversiones estan en
    # constantes_normativas (bloque T-7c) y en criterios_adoptados.
    # 18 -> 16 en el cierre de T-7c: las dos marcas del tercio de los
    # triangulos de presion del suelo (seco y sumergido) sobre una seccion
    # del cuerpo se fueron con el diagrama a `diagrama_del_suelo_sobre`,
    # que lo nombra con `LADOS_DEL_TRIANGULO`, como lo nuevo de H1 y H3.
    "src/modulos/M9_cabezal/_criterios.py": 1,
    # --- cierre de E4/E5 --- la fuerza del tirante, de N a kN.
    "src/modulos/M9_cabezal/arriostre.py": 1,
    # --- paso 4 --- la caja de entrada: el angulo entre 0 y 90 grados, los
    # tercios y la mitad de los diagramas triangular y rectangular del
    # voladizo, la media losa hasta su eje y el qL^2/8 de la losa de fondo.
    "src/modulos/M9_cabezal/caja.py": 6,
    "src/modulos/M9_cabezal/ciclopeo.py": 2,
    "src/modulos/M9_cabezal/empujes.py": 3,
    "src/modulos/M9_cabezal/estabilidad_base.py": 3,
    "src/modulos/M9_cabezal/estabilidad_cargas.py": 7,
    # --- E4/E5 por desempeño --- 10**log d, el antilogaritmo de A11.5.2-3.
    "src/modulos/M9_cabezal/newmark.py": 1,
    # --- aleros --- el umbral del aviso del alero largo [A].
    "src/modulos/M9_cabezal/geometria.py": 1,
    # --- T-9 --- los exponentes de Manning (ecuacion (117)) y el 3/2 de las
    # ecuaciones (4.2) y (4.5) del num. 4.1.2.1 a).
    "src/modulos/M10_espaciamiento.py": 2,
    # --- VE-7 (dictamen Fable, abierto (c)) --- la media de h² con h lineal
    # a lo largo del alero de gravedad (el 3 de (h1² + h1·h2 + h2²)/3).
    # 1 -> 2 en el paso 4: las caras y las dos direcciones del acero de la
    # caja de entrada (`caras_de_la_caja`, `renglones_caja_entrada`).
    # +2 canales excavados: los pesos 4 y 6 de la regla de Simpson
    # (`_simpson`, integral exacta del corte por tramos).
    "src/modulos/M12_metrados.py": 5,   # +1 arreglos de fallas (cartelas)
    # aud3 (cierre): el centimetro a que se redondea el bloque de la rapida.
    "src/modulos/MC_canales.py": 1,
    "src/normativa/extraccion/__main__.py": 5,
    "src/normativa/extraccion/pdf.py": 6,
    "src/normativa/manifiesto.py": 3,
    "src/variables_entrada.py": 1,
}


def _archivos_censados():
    """Los .py vigilados: src/ entero mas la capa de presentacion."""
    rutas = sorted(SRC.rglob("*.py"))
    rutas += [RAIZ / nombre for nombre in CAPA_DE_PRESENTACION]
    return [r for r in rutas if r.exists()]


def _literales_eximidos_por_marca(codigo: str, nombre: str) -> int:
    """Cuantos literales prohibidos exime la marca en este archivo."""
    arbol = ast.parse(codigo, filename=nombre)
    marcadas = lineas_marcadas(codigo)
    if not marcadas:
        return 0
    de_indice = _nodos_de_indice(arbol)
    n = 0
    for nodo in ast.walk(arbol):
        if not isinstance(nodo, ast.Constant):
            continue
        valor = nodo.value
        if isinstance(valor, bool) or not isinstance(valor, (int, float, complex)):
            continue
        if id(nodo) in de_indice or _permitido(valor):
            continue
        if nodo.lineno in marcadas:
            n += 1
    for linea, _ in _literales_escondidos_en_texto(arbol):
        if linea in marcadas:
            n += 1
    return n


def test_el_censo_de_marcas_es_exacto():
    """
    Todo literal eximido por una marca esta contado en CENSO_DE_MARCAS.

    Es el resto de SIS-C-07 que la sintaxis no cierra: la marca vale por
    linea, y una sentencia larga puede llevar varios literales bajo una sola
    razon. Contarlos hace que anadir uno sea un cambio VISIBLE en el diff.
    """
    real = {}
    for ruta in _archivos_censados():
        n = _literales_eximidos_por_marca(
            ruta.read_text(encoding="utf-8-sig"), ruta.name)
        if n:
            real[str(ruta.relative_to(RAIZ)).replace("\\", "/")] = n
    assert real == CENSO_DE_MARCAS, (
        "el censo de marcas dejo de coincidir.\n"
        f"  declarado: {CENSO_DE_MARCAS}\n"
        f"  real:      {real}\n"
        "Si anadiste una marca legitima, sube el numero de su archivo en "
        "CENSO_DE_MARCAS en este mismo commit: la marca existe para hacer el "
        "literal visible en revision, y el censo es lo que la hace visible. "
        "Si NO anadiste ninguna, entonces un literal se colo bajo la razon de "
        "otro en una linea que ya estaba marcada."
    )


# ---------------------------------------------------------------------------
# La guardia sobre el codigo real
# ---------------------------------------------------------------------------

def test_ningun_modulo_declara_literales_numericos():
    faltas = barrido(SRC)
    assert not faltas, (
        "Literales numericos fuera de los archivos exentos:\n" + _detalle(faltas) +
        "\n\nUn valor de proyecto va a constantes_normativas.py (si es [N] con "
        "numeral) o a su ficha en src/criterios/ (si es [N->], [C] o [A]). Una "
        "tolerancia va a tolerancias.py. Si es parte de una formula, marca la "
        f"linea con '{MARCA}: <razon>'."
    )


def test_el_registro_normativo_no_esconde_constantes_sueltas():
    """
    La exencion de `src/normativa/` se ESTRECHA, no se ensancha (§10.2 b del
    diseño): un numero suyo vale si es transcripcion o si esta marcado. Una
    constante de modulo suelta, no.
    """
    paquete = SRC / PAQUETE_REGISTRO
    assert paquete.is_dir(), "src/normativa/ no existe: la exencion caduco"
    faltas = {}
    for ruta in sorted(paquete.rglob("*.py")):
        sueltos = literales_fuera_de_transcripcion(
            ruta.read_text(encoding="utf-8-sig"), ruta.name)
        if sueltos:
            faltas[str(ruta.relative_to(SRC))] = sueltos
    assert not faltas, (
        "Literales numericos sueltos en src/normativa/:\n" + _detalle(faltas) +
        "\n\nEn el registro un numero vale si esta DENTRO de un objeto de "
        "transcripcion (Verbatim, Cita, Fuente, FilaDeTabla, un rango, un "
        "tramo de modificador...). Si no lo es, o va a un archivo exento o se "
        f"marca la linea con '{MARCA}: <razon>'."
    )


def test_la_capa_de_presentacion_no_declara_valores_de_proyecto():
    """
    SIS-C-06 / NOR-F-02: `cli.py` y `gui/app.py` estaban fuera del barrido sin
    que ningun documento dijera por que.

    Entran con la regla estrechada del encabezado: un entero dentro de una
    llamada de presentacion es geometria de widget y pasa; un float o un
    complejo -- la forma de casi todo valor de proyecto -- cae SIEMPRE, este
    donde este; y cualquier otro literal cae salvo marca.
    """
    faltas = {}
    for relativa in CAPA_DE_PRESENTACION:
        ruta = RAIZ / relativa
        assert ruta.is_file(), f"'{relativa}' no existe: la lista caduco"
        hallazgos = literales_de_presentacion_prohibidos(
            ruta.read_text(encoding="utf-8-sig"), ruta.name)
        if hallazgos:
            faltas[relativa] = hallazgos
    assert not faltas, (
        "Literales numericos en la capa de presentacion:\n" + _detalle(faltas) +
        "\n\nSi es geometria de widget, tiene que ir DENTRO de la llamada de "
        "presentacion (pack, grid, ttk.Label...). Si es formato de consola, "
        f"marca la linea con '{MARCA}: <razon>'. Si es un valor de proyecto, "
        "no va aqui: va a constantes_normativas.py o a criterios_adoptados.py "
        "y la capa de presentacion lo LEE."
    )


def test_ningun_py_fuera_de_src_se_queda_sin_declarar():
    """
    La forma del hallazgo SIS-C-06 -- y de NOR-F-02, y de SIS-C-11 -- no es
    "falta vigilar la GUI": es "hay archivos fuera del barrido y ningun
    documento dice por que". Este test cierra la FAMILIA entera: todo .py que
    no este bajo src/ tiene que estar, o en la lista vigilada, o en la de
    exentos CON su razon escrita al lado. Un archivo nuevo en la raiz cae aqui
    hasta que alguien decida cual de las dos cosas es.
    """
    candidatos = {
        str(ruta.relative_to(RAIZ)).replace("\\", "/")
        for ruta in RAIZ.rglob("*.py")
        if not ruta.is_relative_to(SRC)
        and not any(parte in {".git", "__pycache__", ".pytest_cache"}
                    for parte in ruta.parts)
    }
    declarados = set(CAPA_DE_PRESENTACION) | FUERA_DEL_BARRIDO_DECLARADO
    sin_declarar = {
        ruta for ruta in candidatos - declarados
        if ruta.split("/")[0] not in DIRECTORIOS_FUERA_DEL_BARRIDO
    }
    assert not sin_declarar, (
        f"archivos .py fuera de src/ que nadie vigila ni exime: "
        f"{sorted(sin_declarar)}\n\nAñadelos a CAPA_DE_PRESENTACION para "
        "vigilarlos, a FUERA_DEL_BARRIDO_DECLARADO con la razon escrita, o "
        "declara su directorio entero en DIRECTORIOS_FUERA_DEL_BARRIDO.")
    caducos = declarados - candidatos
    assert not caducos, (
        f"declarados pero inexistentes: {sorted(caducos)}: la lista caduco")
    for directorio, razon in DIRECTORIOS_FUERA_DEL_BARRIDO.items():
        if (directorio in AUSENTES_EN_UNA_EXPORTACION
                and not (RAIZ / directorio).exists()):
            # Una exportacion del entregable no lo lleva (`.gitattributes`:
            # `proceso export-ignore`): ahi la exencion no caduca, no aplica.
            continue
        assert (RAIZ / directorio).is_dir(), (
            f"'{directorio}' ya no existe: su exencion caduco")
        assert razon.strip(), f"'{directorio}' se exime sin razon escrita"


def test_ningun_py_se_esconde_en_un_directorio_de_cache():
    """
    `__pycache__` se salta porque es cache generada, no fuente. Un `.py`
    escrito ahi a mano quedaria fuera del barrido y fuera de esta familia sin
    que ningun documento lo dijera --- que es la forma exacta del hallazgo.
    La exclusion vale para el `.pyc`; el `.py` no tiene por que estar ahi.
    """
    escondidos = sorted(
        str(ruta.relative_to(RAIZ)).replace("\\", "/")
        for ruta in RAIZ.rglob("__pycache__/*.py"))
    assert not escondidos, (
        f"fuente .py dentro de un __pycache__: {escondidos}. Ese directorio "
        "es cache generada y el barrido lo salta; un modulo de verdad va "
        "fuera, donde alguien lo mire.")


def test_la_razon_por_la_que_legacy_esta_exento_sigue_siendo_cierta():
    """
    La razon escrita de `legacy/` es "sin importadores ni corrida". Este test
    la COMPRUEBA en vez de creerla.

    Una razon no verificada es peor que ninguna: `DIRECTORIOS_FUERA_DEL_BARRIDO`
    solo exigia que la cadena no estuviera vacia, de modo que bastaba con
    poner un archivo nuevo en `legacy/` e importarlo desde `cli.py` para meter
    un valor de proyecto en la corrida con la suite entera en verde. El
    directorio se exime PORQUE nadie lo importa; si alguien lo importa, la
    premisa cayo y el estatus hay que rehacerlo, no reescribir la frase.
    """
    fuera_de_legacy = [r for r in RAIZ.rglob("*.py")
                       if not r.is_relative_to(RAIZ / "legacy")
                       and "__pycache__" not in r.parts
                       and ".git" not in r.parts]
    modulos_legacy = {r.stem for r in (RAIZ / "legacy").rglob("*.py")}
    importadores = []
    for ruta in fuera_de_legacy:
        try:
            arbol = ast.parse(ruta.read_text(encoding="utf-8-sig"))
        except SyntaxError:
            continue
        for nodo in ast.walk(arbol):
            if isinstance(nodo, ast.ImportFrom) and nodo.module:
                raiz_mod = nodo.module.split(".")[0]
                if raiz_mod == "legacy" or raiz_mod in modulos_legacy:
                    importadores.append(f"{ruta.relative_to(RAIZ)}:{nodo.lineno}")
            elif isinstance(nodo, ast.Import):
                for alias in nodo.names:
                    raiz_mod = alias.name.split(".")[0]
                    if raiz_mod == "legacy" or raiz_mod in modulos_legacy:
                        importadores.append(
                            f"{ruta.relative_to(RAIZ)}:{nodo.lineno}")
    assert not importadores, (
        "'legacy' se exime del barrido con la razon 'sin importadores ni "
        f"corrida', y estos lo importan: {sorted(set(importadores))}. La "
        "premisa de la exencion cayo: o el import se retira, o legacy deja de "
        "estar exento y sus literales entran al barrido.")


# La numeracion de secciones de la memoria: `0.`, `0-bis`, `3.1`, y los
# numeros que van detras de una de estas palabras. Todo lo demas que parezca
# numero fuera de <style> es un valor, y cae.
_PALABRAS_DE_SECCION = r"(?:secci[oó]n|Secci[oó]n|Fase|fase|Tablero|Tableros|Entregable|entregable)"


def _numeros_de_cuerpo(html: str):
    """Numeros del cuerpo de una plantilla, quitando <style> y comentarios."""
    cuerpo = re.sub(r"(?s)<style.*?</style>", "", html)
    cuerpo = re.sub(r"(?s)<!--.*?-->", "", cuerpo)
    cuerpo = re.sub(r"(?s)<h[1-6][^>]*>.*?</h[1-6]>", "", cuerpo)   # titulos
    cuerpo = re.sub(_PALABRAS_DE_SECCION + r"\s+\d+(?:\.\d+)?(?:\s*,\s*\d+)*"
                    r"(?:\s+y\s+\d+)?", "", cuerpo)
    # EL MARCADOR ES `%%nombre` Y NO LLEVA CIERRE. El patron era
    # `%%[^%]*%%`, que exige DOS `%%` y por tanto emparejaba cada marcador con
    # el SIGUIENTE, borrando el cuerpo entero que hay entre los dos. La
    # plantilla de perfil tiene 14 marcadores, de modo que la mitad de su
    # cuerpo no se miraba nunca --- y ahi dentro estaba, por ejemplo, el
    # «13 647 caracteres» de la nota de SIS-B-06. Este barrido llevaba desde
    # SIS-C-11 en verde SOBRE UN HUECO, que es la misma forma del
    # `FACTOR_MURO_TABLA` de la constitucion: un test satisfecho por lo que no
    # llega a mirar. Lo destapo C8 al añadir un marcador, que cambio los
    # emparejamientos.
    cuerpo = re.sub(r"%%\w+", "", cuerpo)                            # marcadores
    # La UNICA cifra de prosa que el barrido ve, censada por su nombre y no
    # por un patron ancho: no es un valor de calculo --- es cuantos caracteres
    # descartaba en silencio la plantilla que omitia un marcador --- y quitarla
    # empeoraria la nota que la explica.
    cuerpo = cuerpo.replace("13&nbsp;647 caracteres", "esa cantidad de caracteres")
    # El signo menos entra en el patron -- un -0.75 escondido en una celda
    # es tan valor como el positivo -- pero el guion que separa palabras
    # (utf-8, 0-bis) no: por eso el lookbehind sigue excluyendo el guion
    # y el signo se admite solo cuando lo precede un espacio o el inicio.
    return re.findall(r"(?<![\w.#-])-?\d+(?:\.\d+)?", cuerpo)


def test_las_plantillas_no_traen_valores_de_calculo():
    """
    SIS-C-11: el barrido solo miraba .py y las plantillas quedaban fuera, sin
    declaracion. Toda magnitud de una memoria entra por un marcador `%%...%%`
    que rellena M11; la plantilla solo aporta rotulos y numeracion de
    secciones. Eso es lo que se vigila: un 0.75 escrito a mano en una celda
    cae aqui.
    """
    assert PLANTILLAS.is_dir(), "src/plantillas/ no existe: la regla caduco"
    plantillas = sorted(PLANTILLAS.glob("*.html"))
    assert plantillas, "no hay plantillas que vigilar: revisa la ruta"
    faltas = {}
    for ruta in plantillas:
        numeros = _numeros_de_cuerpo(ruta.read_text(encoding="utf-8"))
        if numeros:
            faltas[ruta.name] = sorted(set(numeros))
    assert not faltas, (
        f"Numeros fuera de <style> en las plantillas: {faltas}\n\n"
        "Una plantilla no declara valores: los recibe por marcador %%...%% "
        "desde M11. Si es numeracion de seccion, va en un titulo <hN> o "
        "detras de 'seccion'/'Fase'/'Tablero'/'Entregable'."
    )


def test_los_archivos_exentos_existen_y_de_verdad_llevan_literales():
    """Si alguno se renombra, la lista de exentos queda obsoleta sin avisar."""
    for nombre in EXENTOS:
        ruta = SRC / nombre
        assert ruta.is_file(), f"'{nombre}' no existe: la lista de exentos caduco"
        assert literales_numericos(ruta.read_text(encoding="utf-8-sig"), nombre), (
            f"'{nombre}' no contiene ningun literal: revisa si sigue siendo el "
            "archivo que declara valores"
        )


def test_el_paquete_de_fichas_es_el_que_el_catalogo_registra():
    """
    D2. La exencion de `src/criterios/*.py` vale porque esos archivos SON el
    catalogo de criterios: los que `src/criterios/__init__.py` registra en
    `ARCHIVOS_DE_FICHAS` y nada mas. Un archivo que entrara en el directorio
    sin registrarse quedaria exento sin ser una ficha --- el escondite que
    `PAQUETE_REGISTRO` tambien vigila ---, y un subdirectorio quedaria fuera
    de la exencion y de su razon a la vez. Y, como los exentos de arriba, el
    paquete tiene que existir y llevar de verdad los valores.
    """
    from src.criterios import ARCHIVOS_DE_FICHAS

    paquete = SRC / PAQUETE_DE_FICHAS
    assert paquete.is_dir(), "src/criterios/ no existe: la exencion caduco"
    en_disco = {r.resolve() for r in paquete.rglob("*.py")
                if "__pycache__" not in r.parts}
    assert {r.resolve() for r in paquete.glob("*.py")} == en_disco, (
        "src/criterios/ tiene subdirectorios con .py: la exencion es solo del "
        "primer nivel y esos archivos quedarian sin razon escrita")
    assert en_disco == {Path(r).resolve() for r in ARCHIVOS_DE_FICHAS}, (
        "los .py de src/criterios/ y los que el catalogo registra no coinciden: "
        f"{sorted(r.name for r in en_disco ^ {Path(x).resolve() for x in ARCHIVOS_DE_FICHAS})}")
    assert any(literales_numericos(r.read_text(encoding="utf-8-sig"), r.name)
               for r in en_disco), (
        "src/criterios/ no contiene ningun literal: revisa si sigue siendo el "
        "paquete que declara las fichas")


def test_el_barrido_exime_solo_el_primer_nivel_del_paquete_de_fichas(tmp_path):
    """
    La exencion de D2 no repite SIS-C-05: `criterios/x.py` queda fuera del
    barrido; `criterios/sub/x.py` y `modulos/criterios/x.py`, no.
    """
    (tmp_path / PAQUETE_DE_FICHAS / "sub").mkdir(parents=True)
    (tmp_path / "modulos" / PAQUETE_DE_FICHAS).mkdir(parents=True)
    (tmp_path / PAQUETE_DE_FICHAS / "hidraulica.py").write_text(
        "CRITERIOS = {'ke_entrada': 0.5}\n", encoding="utf-8")
    (tmp_path / PAQUETE_DE_FICHAS / "sub" / "escondite.py").write_text(
        "N_INVENTADO = 0.013\n", encoding="utf-8")
    (tmp_path / "modulos" / PAQUETE_DE_FICHAS / "escondite.py").write_text(
        "V_INVENTADA = 4.5\n", encoding="utf-8")

    faltas = barrido(tmp_path)

    assert sorted(faltas) == ["criterios/sub/escondite.py",
                              "modulos/criterios/escondite.py"]


def test_toda_marca_declara_su_razon():
    """
    La marca sin razon es el literal silencioso que la marca existe para
    evitar. `lineas_marcadas` ya no la acepta; este test lo dice donde el
    revisor lo lee, y nombra el archivo en vez de dejar caer el barrido con
    un numero sin contexto.
    """
    sin_razon = []
    for ruta in sorted(RAIZ.rglob("*.py")):
        if any(parte in {".git", "__pycache__", "legacy"} for parte in ruta.parts):
            continue
        codigo = ruta.read_text(encoding="utf-8-sig")
        try:
            tokens = list(tokenize.generate_tokens(io.StringIO(codigo).readline))
        except (tokenize.TokenError, IndentationError, SyntaxError):
            continue
        for tok in tokens:
            if tok.type != tokenize.COMMENT:
                continue
            texto = tok.string.strip()
            if not texto.startswith(MARCA):
                continue
            if texto.startswith(MARCA + ":") and texto[len(MARCA) + 1:].strip():
                continue
            sin_razon.append(f"{ruta.relative_to(RAIZ)}:{tok.start[0]}")
    assert not sin_razon, (
        "Marcas de literal sin razon escrita: " + ", ".join(sin_razon) +
        f"\n\nLa forma es '{MARCA}: <razon>'. Sin razon la marca no exime nada."
    )


def test_los_limites_de_dominio_salieron_de_M0():
    """
    M0 los usa pero ya no los declara: si vuelven al modulo, el barrido los
    caza igual, pero este test dice donde tienen que estar.

    Reescrito contra el AST (SIS-C-02): `f"{nombre} =" in fuente` lo satisface
    igual un comentario.
    """
    m0 = SRC / "modulos" / "M0_carga.py"
    dominios = SRC / "dominios.py"
    declarados_en_dominios = estructura.nombres_asignados(dominios)
    declarados_en_m0 = estructura.nombres_asignados(m0)
    usados_en_m0 = estructura.nombres_usados(m0)
    for nombre in ("CBR_MIN_FISICO", "ESVIAJE_MAX", "S_CAUCE_MAX", "METROS_POR_KM"):
        assert nombre in declarados_en_dominios, (
            f"'{nombre}' no se declara en dominios.py")
        assert nombre not in declarados_en_m0, (
            f"'{nombre}' volvio a declararse en M0")
        assert nombre in usados_en_m0, f"M0 dejo de usar '{nombre}'"


def _constructor_en_el_catalogo(clave: str):
    """
    Con que constructor se declara `clave` en el catalogo de criterios, o None.

    Desde D2 el dict `CRITERIOS` literal no esta en `criterios_adoptados.py`
    (que lo arma con `dict(CRITERIOS_DE_FICHAS)`) sino repartido en los
    archivos de `src/criterios/`, cada uno con el suyo. Se pregunta a TODOS
    --- el mecanismo incluido --- y no a uno: un «is None» sobre un solo
    archivo seria verde aunque la clave estuviera declarada en otro, que es
    justo lo que esos asserts existen para impedir. Y una clave en dos
    archivos es un defecto por si misma.
    """
    archivos = [SRC / "criterios_adoptados.py",
                *sorted((SRC / PAQUETE_DE_FICHAS).glob("*.py"))]
    hallados = {ruta.name: c for ruta in archivos
                if (c := estructura.constructor_de_clave(
                    ruta, "CRITERIOS", clave)) is not None}
    assert len(hallados) <= 1, (
        f"'{clave}' se declara en mas de un archivo del catalogo: {hallados}")
    return next(iter(hallados.values()), None)


def test_los_datos_de_sitio_salieron_de_constantes_y_criterios():
    """
    Los tres valores que se reclasificaron como [S] no pueden volver a estar
    declarados en los archivos de los que salieron: dos declaraciones del
    mismo dato es la inconsistencia Clase D/F que motivo la v5.

    Reescrito contra el AST (SIS-C-01 y SIS-C-02): la version de subcadena se
    evadia con comillas simples y la satisfacia un comentario.
    """
    constantes = SRC / "constantes_normativas.py"
    sitio = SRC / "datos_sitio.py"
    declarados = estructura.nombres_asignados(constantes)

    for nombre in ("ZONA_SISMICA_LA_UNION", "Z_E030"):
        assert nombre not in declarados, (
            f"'{nombre}' volvio a declararse como constante [N]: es la lectura "
            "de un mapa sobre las coordenadas de esta obra, no una constante "
            "universal")
        assert estructura.constructor_de_clave(
            sitio, "DATOS_SITIO", nombre) == "DatoSitio", (
            f"'{nombre}' no se declara en datos_sitio.py")

    assert "PERFIL_SUELO_PRESUNTO" not in declarados
    assert _constructor_en_el_catalogo("PERFIL_SUELO_PRESUNTO") == "Criterio"

    assert estructura.constructor_de_clave(
        sitio, "DATOS_SITIO", "PGA_roca_B") == "DatoSitio"
    assert _constructor_en_el_catalogo("PGA_roca_B") is None, (
        "el PGA no puede estar declarado a la vez como criterio y como dato "
        "de sitio")


def test_la_reduccion_del_factor_de_muro_es_normativa_y_la_eleccion_no():
    """
    El reparto valor normativo [N] / eleccion [A], el mismo que ya tenia
    F_pga: el unico factor del num. 2.8.1.1.14.2 vive en
    constantes_normativas.py y cual declaracion aplica a este cabezal es un
    criterio adoptado.

    ESTE TEST ESTABA VERDE SOBRE UN COMENTARIO. Comprobaba
    `"FACTOR_MURO_TABLA = {" in constantes`, y `FACTOR_MURO_TABLA` se habia
    retirado del modulo (NOR-PUE-07: el numeral no tabula dos filas, el 1.0 no
    es una fila sino la AUSENCIA de reduccion). La cadena sobrevivio dentro
    del comentario que explica la retirada, de modo que el assert seguia
    pasando sobre un simbolo inexistente -- el caso exacto de SIS-C-02.
    """
    constantes = SRC / "constantes_normativas.py"
    declarados = estructura.nombres_asignados(constantes)

    assert "REDUCCION_KH_POR_DESPLAZAMIENTO" in declarados, (
        "el unico factor normativo del numeral no esta declarado")
    assert "FACTOR_MURO_DECLARACIONES" in declarados, (
        "las dos declaraciones admisibles del criterio no estan enumeradas "
        "en constantes_normativas.py")
    assert "FACTOR_MURO_TABLA" not in declarados, (
        "'FACTOR_MURO_TABLA' volvio: el numeral no presenta tabla alguna "
        "(NOR-PUE-07)")
    assert _constructor_en_el_catalogo("factor_muro_eleccion") == "Criterio"
    assert _constructor_en_el_catalogo("factor_muro") is None, (
        "'factor_muro' volvio a mezclar el valor normativo con la eleccion")


def test_la_tabla_de_F_pga_es_normativa_y_la_eleccion_no():
    """El reparto tabla [N] / eleccion [A] del que sale el de arriba."""
    constantes = SRC / "constantes_normativas.py"
    assert "F_PGA_TABLA" in estructura.nombres_asignados(constantes)
    assert isinstance(estructura.valor_asignado(constantes, "F_PGA_TABLA"),
                      ast.Dict), "F_PGA_TABLA dejo de ser una tabla"
    assert _constructor_en_el_catalogo("F_pga") == "Criterio"


def test_el_directorio_de_modulos_esta_bajo_vigilancia():
    """M0 a M11 aterrizan en src/modulos/: debe estar dentro del barrido."""
    assert MODULOS.is_dir()
    assert MODULOS.is_relative_to(SRC)


# ---------------------------------------------------------------------------
# El detector probandose a si mismo
# ---------------------------------------------------------------------------

CODIGO_CON_VALOR_DE_PROYECTO = """
def caudal(A, R, S):
    n = 0.013
    return (1 / n) * A * R ** (2 / 3) * S ** 0.5
"""

CODIGO_PERMITIDO = """
from src.constantes_normativas import Y_SOBRE_D_MAX
from src.tolerancias import TOL_UMBRAL_NORMATIVO

def cumple_borde_libre(y, D, tabla):
    referencia = tabla[3]
    del referencia
    return (y / D) <= Y_SOBRE_D_MAX + TOL_UMBRAL_NORMATIVO
"""

CODIGO_CON_FORMULA_MARCADA = """
import math

def area(D, theta):
    return (D ** 2 / 8) * (theta - math.sin(theta))  # literal-ok: Sec. 4.1
"""


def test_el_detector_ve_un_valor_de_proyecto():
    hallazgos = literales_prohibidos(CODIGO_CON_VALOR_DE_PROYECTO)
    valores = [v for _, v in hallazgos]
    assert 0.013 in valores, "el n de Manning tiene que caer"


def test_el_detector_deja_pasar_lo_permitido():
    assert literales_prohibidos(CODIGO_PERMITIDO) == []


def test_la_marca_exime_la_linea_de_la_formula():
    assert literales_prohibidos(CODIGO_CON_FORMULA_MARCADA) == []


def test_sin_marca_la_misma_formula_cae():
    """La exencion es de la marca, no del numero: sin declararla, el 8 cae."""
    sin_marca = CODIGO_CON_FORMULA_MARCADA.split("#")[0].rstrip() + "\n"
    assert [v for _, v in literales_prohibidos(sin_marca)] == [8]  # float-exacto: la igualdad exacta ES lo que se prueba: el detector devuelve el mismo double que parseo del literal


@pytest.mark.parametrize("codigo, esperado", [
    ("x = 0\ny = 1\nz = 2.0\n", []),                  # 0, 1, 2
    ("x = tabla[3]\n", []),                            # indice
    ("x = tabla[1:5]\n", []),                          # rebanada
    ("import math\nx = math.pi\n", []),                # pi es un nombre
    ("x = True\ny = None\nz = 'Sec. 4.1.1.3.7'\n", []),  # no son numeros
    ("x = -3.5\n", [3.5]),                             # el signo no lo salva
    ("def f(tol=1e-9):\n    return tol\n", [1e-9]),    # tolerancia sin declarar
])
def test_casos_frontera_del_detector(codigo, esperado):
    assert [v for _, v in literales_prohibidos(codigo)] == esperado


# --- Las seis vias de evasion, una por hallazgo ----------------------------

def test_sis_c_03_la_marca_dentro_de_un_string_no_exime():
    """
    La marca se buscaba como subcadena de la linea: bastaba escribirla dentro
    de un string o de un docstring para blanquear el literal de esa linea.
    """
    codigo = 'MARCA = "# literal-ok: parece una marca"; V_MAX = 4.5\n'
    assert [v for _, v in literales_prohibidos(codigo)] == [4.5]  # float-exacto: la igualdad exacta ES lo que se prueba: el detector devuelve el mismo double que parseo del literal


def test_sis_c_03_la_marca_en_un_docstring_no_exime_su_linea():
    codigo = 'def f():\n    """# literal-ok: no es un comentario"""\n    return 4.5\n'
    assert [v for _, v in literales_prohibidos(codigo)] == [4.5]  # float-exacto: la igualdad exacta ES lo que se prueba: el detector devuelve el mismo double que parseo del literal


def test_sis_c_07_la_marca_en_linea_propia_no_exime_la_siguiente():
    """
    La marca valia en la linea anterior 'para expresiones partidas', y eso
    permitia un comentario suelto que blanqueaba una declaracion entera.
    """
    codigo = "# literal-ok: razon que no cubre lo de abajo\nV_MAX = 4.5\n"
    assert [v for _, v in literales_prohibidos(codigo)] == [4.5]  # float-exacto: la igualdad exacta ES lo que se prueba: el detector devuelve el mismo double que parseo del literal


def test_sis_c_07_la_marca_al_final_de_la_linea_si_exime():
    """El otro lado de la misma regla: en SU linea, la marca vale."""
    codigo = "V_MAX = 4.5  # literal-ok: razon declarada\n"
    assert literales_prohibidos(codigo) == []


def test_sis_c_04_una_clave_de_tabla_no_es_un_indice():
    """
    `_nodos_de_indice` eximia todo entero dentro de un Subscript: una clave
    numerica de tabla -- 500 anios de periodo de retorno -- pasaba invisible.
    """
    codigo = "from constantes_normativas import CAUDAL_POR_TR\nQ = CAUDAL_POR_TR[500]\n"
    assert [v for _, v in literales_prohibidos(codigo)] == [500]  # float-exacto: la igualdad exacta ES lo que se prueba: el detector devuelve el mismo double que parseo del literal


def test_sis_c_04_la_clave_del_segundo_nivel_tampoco_es_un_indice():
    """
    `TABLA[900][2500]` es el OTRO ejemplo que la ficha SIS-C-04 escribe, y la
    primera correccion solo cazaba el 900: el subscript exterior tiene como
    valor otro Subscript, no el nombre, de modo que preguntar por el nivel de
    arriba devolvia False y eximia toda la rebanada.
    """
    codigo = "from x import TABLA\nD = TABLA[900][2500]\n"
    assert sorted(v for _, v in literales_prohibidos(codigo)) == [900, 2500]


def test_sis_c_04_el_indice_de_una_secuencia_sigue_exento():
    """CLAUDE.md exime los indices: la correccion no puede llevarselos."""
    codigo = "def f(fila):\n    return fila[3], fila[1:5]\n"
    assert literales_prohibidos(codigo) == []


def test_sis_c_05_el_exento_se_reconoce_por_ruta_y_no_por_nombre(tmp_path):
    """
    La lista se aplicaba por nombre a cualquier profundidad: un
    `src/modulos/dominios.py` habria quedado exento sin declaracion.
    """
    modulos = tmp_path / "modulos"
    modulos.mkdir()
    (modulos / "dominios.py").write_text("CBR_INVENTADO = 250\n", encoding="utf-8")
    (tmp_path / "dominios.py").write_text("CBR_MAX_FISICO = 250\n", encoding="utf-8")

    faltas = barrido(tmp_path)

    assert list(faltas) == ["modulos/dominios.py"], (
        "el exento de la raiz tiene que seguir exento y el homonimo profundo no")


def test_sis_c_08_un_complejo_nunca_esta_permitido():
    """`0j == 0` y `2+0j == 2`: la comparacion de valor los dejaba pasar."""
    valores = [v for _, v in literales_prohibidos("a = 0j\nb = 2 + 0j\n")]
    assert valores == [0j, 2j - 2j + 2] or all(isinstance(v, complex) for v in valores)
    assert len(valores) == 2, f"los dos complejos tienen que caer: {valores}"


def test_sis_c_09_un_literal_convertido_desde_texto_no_es_invisible():
    """`int("500")`, `float("4.6")`: el detector sintactico no los veia."""
    codigo = 'TR = int("500")\nV = float("4.6")\n'
    valores = [v for _, v in literales_prohibidos(codigo)]
    assert valores == ["500", "4.6"]


def test_sis_c_09_una_conversion_que_no_es_numero_no_molesta():
    """`int(texto)` y `float("no soy un numero")` no son literales."""
    codigo = 'def f(t):\n    return int(t), str(1)\n'
    assert literales_prohibidos(codigo) == []


def test_sis_c_09_la_conversion_de_un_numero_permitido_pasa():
    assert literales_prohibidos('x = int("2")\n') == []


def test_una_marca_sin_razon_no_exime():
    """CLAUDE.md escribe la marca CON razon; sin ella no declara nada."""
    assert [v for _, v in literales_prohibidos("V = 4.5  # literal-ok\n")] == [4.5]  # float-exacto: la igualdad exacta ES lo que se prueba: el detector devuelve el mismo double que parseo del literal


# --- La capa de presentacion, probandose sobre codigo sintetico ------------

def test_la_regla_de_presentacion_admite_la_geometria_del_widget():
    codigo = (
        'import tkinter.ttk as ttk\n'
        'def construir(p):\n'
        '    ttk.Label(p, text="x", wraplength=820).grid(row=0, padx=5, pady=4)\n'
    )
    assert literales_de_presentacion_prohibidos(codigo) == []


def test_la_regla_de_presentacion_rechaza_un_float_aunque_sea_geometria():
    """
    Un valor de proyecto es float practicamente por definicion: el float cae
    tambien dentro de la llamada de presentacion, que es donde se colaria.
    """
    codigo = (
        'import tkinter.ttk as ttk\n'
        'def construir(p):\n'
        '    ttk.Label(p, text="x", wraplength=0.75).pack()\n'
    )
    assert [v for _, v in literales_de_presentacion_prohibidos(codigo)] == [0.75]  # float-exacto: la igualdad exacta ES lo que se prueba: el detector devuelve el mismo double que parseo del literal


def test_la_regla_de_presentacion_rechaza_un_entero_fuera_de_la_llamada():
    codigo = "TR_INVENTADO = 500\n"
    assert [v for _, v in literales_de_presentacion_prohibidos(codigo)] == [500]  # float-exacto: la igualdad exacta ES lo que se prueba: el detector devuelve el mismo double que parseo del literal


def test_la_regla_de_presentacion_rechaza_una_clave_de_tabla():
    """El entero que SI podria ser magnitud: la clave de una tabla declarada."""
    codigo = (
        'from constantes_normativas import CAUDAL_POR_TR\n'
        'def pintar(lbl):\n'
        '    lbl.configure(text=str(CAUDAL_POR_TR[500]))\n'
    )
    assert [v for _, v in literales_de_presentacion_prohibidos(codigo)] == [500]  # float-exacto: la igualdad exacta ES lo que se prueba: el detector devuelve el mismo double que parseo del literal


def test_la_regla_de_presentacion_no_deja_que_la_marca_blanquee_un_float():
    """
    El agujero que la marca abria: `V_MAX = 4.5  # literal-ok: ancho de
    columna` pasaba, y gui/app.py acababa de recibir 27 marcas legitimas que
    dicen exactamente eso. La vigesimo octava, sobre un valor de proyecto, no
    se habria distinguido en revision. Un float cae SIEMPRE, tambien marcado.
    """
    flotante = literales_de_presentacion_prohibidos(
        "V_MAX = 4.5  # literal-ok: coartada\n")
    complejo = literales_de_presentacion_prohibidos(
        "Z = 4.5j  # literal-ok: coartada\n")
    assert [v for _, v in flotante] == [4.5]   # float-exacto: el detector devuelve el mismo double
    assert [v for _, v in complejo] == [4.5j]  # float-exacto: idem, el complejo


def test_la_regla_de_presentacion_no_exime_una_conversion_de_unidades():
    """
    La exencion llega a los argumentos DIRECTOS de la llamada, que es donde
    vive la geometria. Marcar el subarbol entero eximia tambien un numero que
    SI entra en un calculo: el 1000 de una conversion m -> mm escrita dentro
    del `configure`.
    """
    codigo = ('def pintar(etiqueta, D_m):\n'
              '    etiqueta.configure(text=f"D = {int(D_m * 1000)} mm")\n')
    assert [v for _, v in literales_de_presentacion_prohibidos(codigo)] == [1000]


def test_la_regla_de_presentacion_sigue_admitiendo_la_tupla_de_una_fuente():
    """El otro lado: `font=("Segoe UI", 9)` es argumento directo y pasa."""
    codigo = ('import tkinter.ttk as ttk\n'
              'def pintar(p):\n'
              '    ttk.Label(p, font=("Segoe UI", 9), wraplength=820).grid(\n'
              '        row=0, padx=5, pady=(10, 0))\n')
    assert literales_de_presentacion_prohibidos(codigo) == []


def test_las_plantillas_no_esconden_un_valor_detras_del_signo_menos():
    """El menos no puede ser un escondite; el guion de `utf-8` no es un menos."""
    assert _numeros_de_cuerpo("<table><td>-0.75</td></table>") == ["-0.75"]
    assert _numeros_de_cuerpo('<meta charset="utf-8">') == []


def test_la_regla_de_presentacion_admite_la_marca():
    codigo = "ANCHO = 78  # literal-ok: ancho de la caja de texto de consola\n"
    assert literales_de_presentacion_prohibidos(codigo) == []


# ---------------------------------------------------------------------------
# El barrido probandose sobre un arbol sintetico
# ---------------------------------------------------------------------------

def test_el_barrido_alcanza_los_subdirectorios(tmp_path):
    """
    Prueba de recursion: si el barrido dejara de recorrer subdirectorios, el
    barrido real seguiria en verde y M0-M11 quedarian sin vigilancia.
    """
    modulos = tmp_path / "modulos"
    modulos.mkdir()
    (modulos / "M3_hidraulica.py").write_text(
        "V_MAX_INVENTADA = 4.5\n", encoding="utf-8")

    faltas = barrido(tmp_path)

    assert len(faltas) == 1
    (archivo, hallazgos), = faltas.items()
    assert archivo.endswith("M3_hidraulica.py")
    assert [v for _, v in hallazgos] == [4.5]  # float-exacto: la igualdad exacta ES lo que se prueba: el detector devuelve el mismo double que parseo del literal


def test_el_barrido_respeta_la_lista_de_exentos(tmp_path):
    (tmp_path / "criterios_adoptados.py").write_text(
        "CRITERIOS = {'F_pga': 1.0, 'HW_D_max': 1.5}\n", encoding="utf-8")
    (tmp_path / "M2_material.py").write_text(
        "HW_D_max = 1.5\n", encoding="utf-8")

    faltas = barrido(tmp_path)

    assert list(faltas) == ["M2_material.py"]


# ---------------------------------------------------------------------------
# La SEGUNDA vuelta: las variantes que reabrieron cinco de las seis vias
# ---------------------------------------------------------------------------
#
# Una revision adversarial metio 4.572, 1.35, 0.013, 500 y 4.5 en dos modulos
# vigilados con la suite entera en verde, DESPUES de que este archivo
# declarara las seis vias cerradas. Cada test de aqui es una de esas variantes.
# No repiten el ejemplo de la ficha --- ese ya tiene su test mas arriba ---
# sino la forma con la que el ejemplo se esquiva, que es lo que hay que
# defender: la regla se escribio contra la clase, no contra el caso.

def test_sis_c_05_el_paquete_registro_tampoco_se_exime_por_nombre_anidado(tmp_path):
    """
    El segundo branch de `barrido` tenia el mismo defecto que el primero.

    `PAQUETE_REGISTRO in relativa.parts` eximia `modulos/normativa/` a
    cualquier profundidad, y el barrido estrecho del registro solo mira
    `SRC / "normativa"`: el directorio anidado no lo miraba NADIE.
    """
    (tmp_path / PAQUETE_REGISTRO).mkdir()
    (tmp_path / PAQUETE_REGISTRO / "tabla.py").write_text(
        "ANCHO = 4.572\n", encoding="utf-8")
    assert barrido(tmp_path) == {}, "el registro en la raiz si esta exento"

    anidado = tmp_path / "modulos" / PAQUETE_REGISTRO
    anidado.mkdir(parents=True)
    (anidado / "valores.py").write_text("ANCHO = 4.572\n", encoding="utf-8")
    faltas = barrido(tmp_path)
    # Sin `replace("\\", "/")`: `barrido` devuelve las claves ya en POSIX, y
    # normalizarlas otra vez aqui escondia que el resto del archivo NO lo
    # hacia. La normalizacion es del contrato de `barrido`, no de cada test.
    assert "modulos/normativa/valores.py" in faltas, (
        "un 'normativa' anidado no es el registro y tiene que caer")


def test_sis_c_07_la_marca_no_vale_en_una_linea_compuesta():
    """Un `;` no reparte la razon de la primera sentencia sobre la segunda."""
    codigo = "_OCHO = 8; ANCHO = 4.572  # literal-ok: el 8 de la formula\n"
    valores = [v for _, v in literales_prohibidos(codigo)]
    assert 4.572 in valores and 8 in valores, (
        "la linea compuesta tiene que caer entera: la marca explica una "
        "sentencia y blanquearia la otra")


def test_sis_c_09_la_conversion_desde_texto_cae_en_todas_sus_formas():
    """
    La barrera no es "`Constant` str en `args[0]`". Esa version dejaba pasar
    todas estas, que son el mismo numero escrito de otra manera.
    """
    formas = {
        'V = float(f"4.572")':                 "4.572",
        'V = float("0.013"[:])':               "0.013",
        'V = float("1.35".strip())':           "1.35",
        'V = int("0b111110100", 2)':           "0b111110100",
        'V = float.fromhex("0x1.2p+2")':       "0x1.2p+2",
        'import ast\nV = ast.literal_eval("4.572")': "4.572",
        'import json\nV = json.loads("4.572")': "4.572",
        'V = int(x="500")':                    "500",
    }
    for codigo, texto in formas.items():
        valores = [v for _, v in literales_prohibidos(codigo)]
        assert texto in valores, f"evade: {codigo!r}"


def test_sis_c_09_un_texto_que_no_es_numero_no_es_un_literal():
    """
    El contraste: la regla no puede convertir toda cadena en un hallazgo.

    La base se escribe `2` y no `16` a proposito: un `16` suelto en el fuente
    es un literal prohibido POR SI MISMO y caeria por la via ordinaria, que es
    correcto y no lo que este test mide.
    """
    assert literales_prohibidos('V = int("no soy un numero", 2)') == []
    assert literales_prohibidos('V = float("Sec. 4.1")') == []
    assert literales_prohibidos('V = int("")') == []


def test_sis_c_04_el_indice_exime_el_indice_y_no_el_subarbol():
    """
    `_nodos_de_indice` eximia `ast.walk(nodo.slice)` entero, de modo que la
    clave de una tabla ANIDADA dentro de otro slice quedaba blanqueada.
    """
    codigo = 'T = {"d": {4: 6}}\nlector = {}\nV = lector[T["d"][4]]\n'
    valores = [v for _, v in literales_prohibidos(codigo)]
    assert 4 in valores, "el 4 es clave de T, no indice de lector"


def test_sis_c_04_la_base_del_subscript_tiene_que_ser_un_nombre():
    """Una clase con `__getitem__` no convierte cualquier entero en indice."""
    codigo = ("class C:\n"
              "    def __getitem__(self, k):\n"
              "        return k\n"
              "V = C()[4572]\n")
    assert [v for _, v in literales_prohibidos(codigo)] == [4572]


def test_la_capa_de_presentacion_no_exime_a_una_funcion_propia():
    """
    Los constructores de presentacion se comparan por NOMBRE, que es lo unico
    que hay sin ejecutar el modulo. Definir una funcion propia llamada como un
    widget no puede bastar para blanquear sus enteros.
    """
    codigo = "def Label(x):\n    return x\n\nD_MM = Label(4572)\n"
    assert [v for _, v in literales_de_presentacion_prohibidos(codigo)] == [4572]


def test_en_la_capa_de_presentacion_un_no_entero_cae_tambien_escondido_en_texto():
    """
    El absoluto que declara esta capa --- "un float cae siempre, tambien con
    marca" --- tiene que valer tambien para el float escrito como texto, o es
    falso justo por la via de SIS-C-09.
    """
    for codigo in ('V = float(f"4.572")  # literal-ok: razon',
                   'V = float.fromhex("0x1.2p+2")  # literal-ok: razon'):
        assert literales_de_presentacion_prohibidos(codigo), f"evade: {codigo!r}"
