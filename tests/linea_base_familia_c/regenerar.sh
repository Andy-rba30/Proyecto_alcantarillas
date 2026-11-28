#!/bin/sh
# Regenera la LINEA BASE de la Familia C. La abrio C0 y la usan C1 en adelante
# como DIFF: un refactor o una bifurcacion no pueden mover ningun numero, y
# esto es contra que se comprueba.
#
# Se corre desde la raiz del repositorio:   sh tests/linea_base_familia_c/regenerar.sh
#
# ---------------------------------------------------------------------------
# POR QUE ENSANCHO C3, y no es celo
# ---------------------------------------------------------------------------
# La ventana de C0 miraba UNA corrida: alcance perfil, sin TW, tirando el JSON
# y sin el CSV de resumen, y de los cuatro puntos del fixture solo UNO llegaba
# a dimensionarse. Costo dos veces:
#
#   C1 metio una REGRESION DE SALIDA IMPRESA -- renombro el `motivo` de un
#   DatoInvalidoError -- y esta linea base no la vio, porque la rama de error
#   necesita un `--declarar` para alcanzarse.
#   C2 escribio mal la ecuacion Forma 2 en un docstring, y quien lo encontro
#   fue un auditor leyendo el codigo: la linea base no tenia como verlo.
#
# C3 la ensancha en cuatro ejes a la vez:
#   (a) el JSON deja de tirarse -- es la salida que un tablero externo lee;
#   (b) entra el CSV de resumen, entregable 3 de la Fase 11;
#   (c) entra la corrida a ALCANCE EXPEDIENTE, con su plantilla propia;
#   (d) entran los CUATRO puntos con datos suficientes para avanzar: con
#       TW declarado, TRES de los cuatro dimensionan en vez de uno, y C-01
#       -- el punto de Familia C -- deja de detenerse por falta de TW y llega
#       hasta su bloqueo REAL, el que dice que el catalogo de la Sec. 3.2 no
#       ofrece marco. Ese bloqueo es justo lo que C4 y C5 van a cambiar, de
#       modo que a partir de aqui el cambio se ve en el diff.
#
# LO QUE ENSANCHA C4, Y ES UN EJE QUE NO EXISTIA
# ---------------------------------------------------------------------------
# Las cuatro corridas de arriba son de la CLI, y por eso ninguna puede llevar
# una seccion que no sea circular: `MD.disenar_material` construye
# `SeccionCircular(D)` sobre la progresion de diametros de M2, y abrir ese
# catalogo al marco es C5. Consecuencia medida y declarada por C3.5 en
# `tests/test_linea_base.py`: de tres mutaciones ensayadas, cablear
# `forma = 1` NO se ve, porque las tres cartas circulares del catalogo son
# Forma 1 y suponerla no mueve un byte.
#
# La corrida 5 cierra esa ceguera por el unico camino que no invade C5: un
# driver que llama a M3 y a M4 con la `SeccionRectangular` que C4 trae y con
# una carta de cajon de la Tabla A.1 -- Forma 2 --, y publica los siete pasos
# de memoria por el mismo `M11.bloque_pasos` de produccion. NO es un diseño y
# el propio archivo lleva la advertencia: es un fixture, igual que
# `entradas_ampliadas.json`.
#
# LAS ENTRADAS AMPLIADAS SON UN FIXTURE, NO DATOS DE PROYECTO, y viven en
# `entradas_ampliadas.json` con esa advertencia escrita. El TW y el caudal de
# C-01 estan ahi para EJERCITAR CAMINOS DE CODIGO; no son una medicion de
# campo ni pretenden serlo.
#
# LO QUE AÑADE C6: `S_cauce` para C-01, DISTINTA de su `S_conducto`, y hay
# que decir por que, porque la primera version las puso iguales y eso dejaba
# CIEGO al artefacto.
#
# El razonamiento de aquella version era que la Sec. 7.B fija que la
# alcantarilla sigue la pendiente del cauce, de modo que `S_conducto =
# S_cauce` es el caso normal. Cierto, y aun asi equivocado como fixture: con
# los dos numeros iguales, sustituir `S_cauce` por `S_conducto` -- la
# tautologia que C6 declara prohibida en cuatro sitios -- NO MUEVE UN SOLO
# BYTE de esta linea base. Lo midio la auditoria adversarial. Un fixture cuyo
# valor hace indistinguible el defecto que su sesion existe para cerrar no es
# un caso normal: es un punto ciego.
#
# Con 0.006 contra 0.004 el artefacto distingue las dos: el conducto va mas
# TENDIDO que el cauce, que es exactamente el caso que el HDS-5 describe como
# «built with an upstream depression» y del que dice «Sedimentation is the
# likely result» -- o sea la rama en que V2b tiene algo que decir --. Sigue
# sin ser una medicion de campo, igual que el TW y el caudal: es un valor para
# EJERCITAR UN CAMINO, y el encabezado de este bloque ya lo declara.
#
# LA CORRIDA ESTRECHA DE C0 SE CONSERVA INTACTA -- misma linea de comando y
# mismos dos archivos -- para que el diff historico siga siendo comparable.
#
# ---------------------------------------------------------------------------
# POR QUE NORMALIZA, y no es cosmetica
# ---------------------------------------------------------------------------
# La corrida trae TRES campos volatiles, y sin retirarlos el diff da rojo por
# razones que no son el cambio:
#   1. `generado (UTC): <iso>` en la salida de la CLI y `generado_utc` en el JSON.
#   2. `corrida UTC: <iso>` y la misma fecha en formato local, en el HTML.
#   3. `Fecha de criterios_adoptados.py` en el HTML, que M11 saca de
#      `ruta.stat().st_mtime`. ESTE ES EL PELIGROSO: no cambia por corrida sino
#      por CLON -- en un checkout nuevo es la hora del clon --, de modo que el
#      diff daria rojo en otra maquina aunque el codigo fuera identico.
# Las rutas de salida tambien entran en la salida de la CLI, y por eso son fijas.
#
# ---------------------------------------------------------------------------
# ADMITE UN DESTINO, y es lo que permite que la suite lo consuma
# ---------------------------------------------------------------------------
#     sh tests/linea_base_familia_c/regenerar.sh            -> reescribe la linea base
#     sh tests/linea_base_familia_c/regenerar.sh /tmp/x     -> escribe en /tmp/x
#
# Sin el argumento, `tests/test_linea_base.py` tendria que REPETIR estos cuatro
# comandos para poder comparar sin pisar el arbol de trabajo, y entonces
# habria dos copias de la definicion de la linea base que pueden divergir --
# que es el defecto que este repositorio persigue en todas partes --. Con el,
# hay UNA definicion y el test la ejecuta.
set -e
# Los Python de este script escriben en UTF-8 aunque la salida sea un archivo:
# en Windows, sin esto, `punto_cajon.py` usa cp1252 y muere en el primer «⁰»
# (ronda 3 de Windows; la CLI ya lo hace sola, `cli.salida_en_utf8`).
export PYTHONIOENCODING=utf-8
# EL INTERPRETE, el que diga `PYTHON` y si no `python3` (uso a mano, CI de
# Linux). El test pasa el suyo (`sys.executable`): en Git Bash de Windows
# `python3` es el alias de la Microsoft Store, que sale con 49 sin escribir
# nada, y aunque hubiera otro Python la linea base se mediria con un
# interprete distinto del de la suite (auditoria de v2.0.0, ficha WIN-05).
PY="${PYTHON:-python3}"
DIR="${1:-tests/linea_base_familia_c}"
mkdir -p "$DIR"
EXT="tests/linea_base_familia_c/entradas_ampliadas.json"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
# EN WINDOWS (Git Bash, ronda 3; trabajo `windows` de la CI) la CLI no ve
# `$TMP` como `/tmp/tmp.X`: Git Bash le pasa `C:/Users/.../Temp/tmp.X`, y la
# CLI lo escribe con `/` (`as_posix`, en el JSON) o con `\` (`Path`, en el
# texto). `TMP_WIN` es esa ruta con cualquiera de las dos barras, y despues de
# `<SALIDA>` la barra se vuelve `/`. En Linux no hay `cygpath`: `TMP_WIN` es
# `$TMP`, que ya se reemplazo, y las dos expresiones no encuentran nada. Lo
# mismo con el CSV de entrada, que va RELATIVO: la CLI lo imprime con el
# separador nativo (`tests\ejemplo_puntos.csv` en Windows) en el texto y en la
# memoria, y la linea base lo guarda con `/` (el JSON ya usa `as_posix`).
TMP_WIN="$TMP"
if command -v cygpath >/dev/null 2>&1; then
  TMP_WIN="$(cygpath -m "$TMP" | sed 's#/#[/\\]\\{1,2\\}#g')"
fi
# Y el `sed` de Git for Windows lee en modo texto y se come el `\r`. En la
# salida de la CLI es lo que conviene (Python escribe `\r\n` en una salida
# redirigida en Windows y la linea base es LF), pero los dos resumenes CSV
# son CRLF de verdad (el modulo `csv`, ver `.gitattributes`): para ellos,
# `-b` (binario) donde exista. En Linux `-b` no cambia nada.
SED_BINARIO=""
if sed -b '' </dev/null >/dev/null 2>&1; then
  SED_BINARIO="-b"
fi

# --- 1 · la corrida ESTRECHA de C0, sin tocar -------------------------------
"$PY" cli.py tests/ejemplo_puntos.csv --luz 2.75 --alcance perfil \
        --json "$TMP/informe.json" \
        --html "$TMP/memoria.html" > "$TMP/cli.txt" 2>&1 || true

# --- 2 · la corrida ANCHA, a nivel de perfil --------------------------------
"$PY" cli.py tests/ejemplo_puntos.csv --luz 2.75 --alcance perfil \
        --datos-externos "$EXT" \
        --json "$TMP/informe_ancho.json" \
        --html "$TMP/memoria_ancha.html" \
        --csv-resumen "$TMP/resumen_ancho.csv" > "$TMP/cli_ancho.txt" 2>&1 || true

# --- 3 · la RAMA DE ERROR, que es la que motivo todo esto ------------------
# EL EJE QUE FALTABA, y lo señalo la auditoria de C3: el README y el commit de
# C3a invocan como motivo del ensanche que «la rama de error necesita un
# --declarar para alcanzarse» -- la regresion de C1 --, y despues las tres
# corridas usaban `--datos-externos` y NINGUNA usaba `--declarar`. El unico
# eje que justificaba el ensanche era el unico que no se ensancho.
#
# Esta corrida fuerza un diametro de arranque NEGATIVO. Es exactamente el
# comando con que se reprodujo la regresion de C1, y produce el
# DatoInvalidoError cuyo `campo` y cuyo `motivo` se imprimen en el JSON y en
# el HTML. Sin ella, un renombre de esos dos textos vuelve a ser invisible.
"$PY" cli.py tests/ejemplo_puntos.csv --luz 2.75 --alcance perfil \
        --declarar 'diametros_normalizados={"inicio": -0.90, "paso": 0.15}' \
        --json "$TMP/informe_err.json" > "$TMP/cli_err.txt" 2>&1 || true

# --- 4 · la corrida ANCHA, a nivel de EXPEDIENTE ----------------------------
# Otra plantilla (memoria_alcantarillas.html) y otras fases: las 8 y 9 se
# ejecutan en vez de diferirse.
# T-12: la misma invocacion escribe tambien la memoria RESUMIDA, la vista
# para imprimir de ESTA corrida (`--html-resumida`), y la linea base la fija.
"$PY" cli.py tests/ejemplo_puntos.csv --luz 2.75 --alcance expediente \
        --datos-externos "$EXT" \
        --json "$TMP/informe_exp.json" \
        --html "$TMP/memoria_exp.html" \
        --html-resumida "$TMP/memoria_resumida_exp.html" \
        --csv-resumen "$TMP/resumen_exp.csv" > "$TMP/cli_exp.txt" 2>&1 || true

# --- 6 · T-3: la FAMILIA C DIMENSIONADA, con los valores de archivo ---------
# Desde T-3 los siete criterios del cajon tienen valor de archivo, y C-01 ya
# no se detiene en ellos: en las corridas 2 y 4 se detiene en VC1, porque la
# fila C-01 del fixture deja vacia la coronacion del canal (la debe el
# levantamiento del cruce). Esta corrida le pone en una COPIA del CSV la
# coronacion que usa la guia de perfil (38.30: geometria del ejemplo, no un
# dato de proyecto) y, con las mismas entradas ampliadas, C-01 sale
# dimensionado SIN DECLARAR NADA: marco, control, VC1, G1, G2, VC2 y la
# geometria del marco. Es el eje que la linea base no tenia: hasta T-3
# ninguna corrida de la CLI llegaba a dimensionar un marco con lo que dice
# el archivo.
sed 's/^C-01,\(.*\),$/C-01,\1,38.30/' tests/ejemplo_puntos.csv > "$TMP/puntos_c.csv"
"$PY" cli.py "$TMP/puntos_c.csv" --luz 2.75 --alcance perfil \
        --datos-externos "$EXT" \
        --json "$TMP/informe_c.json" > "$TMP/cli_c.txt" 2>&1 || true

# --- 5 · el PUNTO DE CAJON, que no pasa por la CLI --------------------------
# Ver el bloque "LO QUE ENSANCHA C4" de arriba y el docstring del driver. No
# lleva `|| true`: si este falla, la linea base tiene que fallar con el, y no
# quedarse con el archivo de la corrida anterior.
# Se lanza con `-m` desde la raiz, como todo lo que importa del paquete
# `src` (EXT-9): como script, `sys.path[0]` seria su propio directorio.
"$PY" -m tests.linea_base_familia_c.punto_cajon > "$TMP/cajon.html"

# Los patrones son especificos a proposito: un barrido de fechas generico
# pisaria texto normativo. Medido en C0: en el HTML hay TRES fechas y las tres
# son volatiles; ninguna otra cadena coincide.
# El segundo argumento, opcional, son las opciones de `sed` (`$SED_BINARIO`).
norm () {
  sed ${2:-} \
      -e 's#[0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}T[0-9]\{2\}:[0-9]\{2\}:[0-9]\{2\}+00:00#<UTC>#g' \
      -e 's#[0-9]\{2\}/[0-9]\{2\}/[0-9]\{4\} [0-9]\{2\}:[0-9]\{2\}#<FECHA>#g' \
      -e "s#$TMP#<SALIDA>#g" \
      -e "s#$TMP_WIN#<SALIDA>#g" \
      -e 's#<SALIDA>[\]\{1,2\}#<SALIDA>/#g' \
      -e 's#tests\\ejemplo_puntos\.csv#tests/ejemplo_puntos.csv#g' "$1"
}
# LAS MEMORIAS HTML LLEVAN LA ADVERTENCIA DE FIXTURE (T-12, INF-5.2.4): la
# pone este generador, despues de normalizar y FUERA del programa, con un
# envoltorio declarado (`tests/apoyo/rotulo_fixture.py`, cuyo docstring dice
# por que no es una bandera de la CLI). Una memoria de un proyecto real no
# puede llevarla, y la suite la compara igual que el resto del archivo.
rotular () {
  norm "$1" | "$PY" -m tests.apoyo.rotulo_fixture
}
norm "$TMP/cli.txt"           > "$DIR/cli_perfil.txt"
rotular "$TMP/memoria.html"   > "$DIR/memoria_perfil.html"

norm "$TMP/cli_ancho.txt"     > "$DIR/cli_perfil_ancho.txt"
rotular "$TMP/memoria_ancha.html" > "$DIR/memoria_perfil_ancha.html"
norm "$TMP/informe_ancho.json" > "$DIR/informe_perfil_ancho.json"
norm "$TMP/resumen_ancho.csv" "$SED_BINARIO" > "$DIR/resumen_perfil_ancho.csv"

norm "$TMP/cli_err.txt"       > "$DIR/cli_rama_error.txt"
norm "$TMP/informe_err.json"  > "$DIR/informe_rama_error.json"

norm "$TMP/cli_exp.txt"       > "$DIR/cli_expediente.txt"
rotular "$TMP/memoria_exp.html" > "$DIR/memoria_expediente.html"
rotular "$TMP/memoria_resumida_exp.html" > "$DIR/memoria_resumida_expediente.html"
norm "$TMP/informe_exp.json"  > "$DIR/informe_expediente.json"
norm "$TMP/resumen_exp.csv" "$SED_BINARIO" > "$DIR/resumen_expediente.csv"

rotular "$TMP/cajon.html"     > "$DIR/memoria_punto_cajon.html"

norm "$TMP/cli_c.txt"         > "$DIR/cli_familia_c.txt"
norm "$TMP/informe_c.json"    > "$DIR/informe_familia_c.json"
echo "linea base regenerada en $DIR (16 archivos: 2 de la ventana estrecha de C0, 11 de la ancha --con la memoria resumida de T-12--, 1 del punto de cajon y 2 de la Familia C dimensionada)"
