"""
M4_control.py
=============
Fases 4.2 y 4.3 de la hoja de ruta: control de entrada (HDS-5) y control de
salida. Tres piezas independientes y una regla de comparacion:

    1. tirante_critico(Q, D)        Sec. 4.2.1 - segundo Brent, sobre
                                    Q^2*T/(g*A^3) = 1
    2. control_entrada(...)         Sec. 4.2 - HDS-5, Tabla A.1, tres ramas
    3. control_salida(...)          Sec. 4.3 - HW = H + h_o - S*L
    4. hw_gobernante(...)           el mayor de las dos, CON su etiqueta

Las tres primeras son independientes entre si salvo por una dependencia real
de la fisica: tanto la Forma 1 del control de entrada (que necesita H_c) como
el h_o del control de salida (que necesita y_c) se apoyan en el tirante
critico. Por eso las dos aceptan un `TiranteCritico` ya resuelto como
argumento opcional: la pieza 1 se prueba sola, y las piezas 2 y 3 se prueban
solas inyectandole el critico que uno quiera, sin tener que resolver Brent
dentro del test.

Lo que M4 NO hace
-----------------
M4 no resuelve el tirante normal (eso es M3, Sec. 4.1), no elige material ni
diametro (M2), y no verifica nada: que HW quede bajo la subrasante con su
resguardo (V4) es verificacion de la Fase 5 y la hace M5 con el HW que este
modulo entrega. M4 tampoco decide de donde sale el TW: lo recibe como dato.
El TW del cuerpo receptor es el criterio pendiente 'TW_receptor' (ANA / Junta
de Usuarios) y quien lo resuelva debe declararlo, no este modulo.

    V4b (la relacion HW/D) LA VERIFICA M5 DESDE S14, y conviene decir con
    que numero: `M5.v4b_relacion_hw_d` divide entre D el HW del control
    GOBERNANTE -- `ResultadoHidraulico.HW` --, no el HWi/D que este modulo
    calcula. Los dos son "HW/D" y no son el mismo: el de aqui es la salida
    adimensional de las ecuaciones de la Tabla A.1, valida solo si el control
    de entrada gobierna; lo que V4b acota es el embalse que la obra produce,
    que es el mayor de los dos controles.

    Este parrafo tuvo las dos afirmaciones falsas, en este orden. Primero
    decia que "HW/D <= 1.5 (V4b) ... son verificaciones de la Fase 5 y las
    hace M5" cuando M5 no la implementaba (SIS-A-02, MAT-D2). Corregido eso,
    decia que lo que M4 entregaba para el cableado futuro era
    `ControlEntrada.HW_sobre_D`, y tampoco: ese campo no es el argumento del
    chequeo, por la razon del parrafo anterior. El umbral es [A] y no [C]
    -- el rango 1.0-1.5 es una encuesta de practica de agencias
    estadounidenses que el HDS-5 describe, no un criterio que el manual fije
    (NOR-HDS-02) --, y esa reetiquetacion es lo que permitio cablearlo
    (conflicto #1 de la matriz de auditorias).

Los dos solvers de Brent (Sec. 4.2.1)
--------------------------------------
La hoja de ruta lo dice expresamente: "M4 requiere dos solvers, no uno". El
primero es el de M3 (tirante normal por Manning); el segundo es el de aqui:

    Q^2 * T / (g * A^3) = 1        con T = D*sen(theta/2)

Es otra ecuacion, no otra forma de la misma. El tirante normal depende de n y
de S; el critico NO depende de ninguno de los dos -- solo de Q y de la
geometria. De ahi que `TiranteCritico.V` si sea Q/A_c y no viole la regla de
doble n: no hay dos rugosidades entre las que elegir porque no hay rugosidad.

La ecuacion se resuelve en la forma equivalente A^3/T = Q^2/g (ver
`_residuo_critico`: la forma literal divide entre A^3 y ahi hay una division
por cero exacta en el borde vacio del intervalo). Asi escrita es monotona
creciente en theta sobre (0, 2*pi), de -Q^2/g en la seccion vacia a
+infinito en la llena: existe una unica raiz para todo Q > 0, de modo que --
a diferencia de `M3.tirante_normal` -- aqui no hay caso "sin solucion". Si Q
es enorme, el tirante critico simplemente se acerca a D, y quien decide que
eso es inadmisible es V1 (y/D <= 0.75), no este solver.

Control de entrada (Sec. 4.2)
------------------------------
    q* = Ku*Q / (A_llena * D^0.5)        Ku = 1.811 (SI)

    q* <= 3.5   HWi/D = H_c/D + K*(q*)^M + Ks*S      (Forma 1, ec. A.1)
                HWi/D = K*(q*)^M                     (Forma 2, ec. A.2)
    q* >= 4.0   HWi/D = c*(q*)^2 + Y + Ks*S          (sumergido, ec. A.3)
    entre ambos: interpolacion lineal

LA RAMA NO SUMERGIDA TIENE DOS FORMAS y las decide la carta, no el
proyectista: es la columna «Equation Form» de la Tabla A.1. La Forma 2 NO
lleva Ks*S ni H_c/D. La sumergida es UNA sola y comun a las dos.

CUIDADO CON LA PALABRA «FORMA» EN ESTE MODULO, porque nombra dos cosas y este
docstring las confundia: la FORMA DE ECUACION (1 o 2, del num. A.2.1) y las
RAMAS del regimen (no sumergida / sumergida). Se leia «las dos formas» donde
queria decir «las dos ramas», y esa colision -- que §15.8 denuncia contra la
hoja de ruta v8 como defecto D-9 -- estaba tambien aqui.

La interpolacion se hace entre el valor que da la RAMA NO SUMERGIDA evaluada
en q* = 3.5 y el que da la SUMERGIDA evaluada en q* = 4.0 -- no entre las dos
ramas evaluadas en el q* real. Las dos ecuaciones son ajustes validos solo
dentro de su rango; extrapolarlas al interior de la zona de transicion, que
es justamente donde ninguna de las dos vale, seria usarlas fuera de su
dominio. Asi la curva HWi/D(q*) queda continua en los dos extremos.

    Y «EVALUADA EN q* = 3.5» ES EVALUADA PARA EL CAUDAL DE q* = 3.5 (EXT-M-04,
    v8 §4.2 enmendada en EXT-0). La ec. (A.1) lleva H_c/D, y el H_c que
    entra en el extremo inferior es el del caudal que corresponde a ese
    q*, Q_lo = 3.5 * A_llena * sqrt(D) / Ku, no el del caudal real del
    punto. Hasta EXT-2 se usaba el H_c del caudal real: el extremo
    inferior se movia con q*, y lo que la memoria imprimia como «recta»
    era una curva (incrementos de 20.8 a 5.6 mm por paso de q* en CP-5;
    +1.9 % de HW, del lado conservador). Solo afecta a la Forma 1 -- la
    (A.2) no lleva H_c -- y solo al interior de la ventana: en q* = 3.5 el
    caudal real ES Q_lo y en q* = 4.0 el extremo superior no lleva H_c, de
    modo que la continuidad en los bordes no cambia. El caso patron CP-5T
    fija el punto medio, 1.107921425 m, calculado a mano.

    LA INTERPOLACION LINEAL NO ES EL METODO DEL HDS-5. Es una SIMPLIFICACION
    ADOPTADA, declarada como criterio [C] en 'metodo_transicion_hds5'. HDS-5
    no interpola: en la zona 3.5 < q* < 4.0 traza una curva TANGENTE a las
    dos ramas, un empalme empirico ajustado sobre sus datos de laboratorio
    del que no publica ecuacion cerrada. Quien prescribe la recta es Sec. 4.2
    de la hoja de ruta, no la fuente primaria. La distincion importa para la
    memoria: lo que se cita como HDS-5 son las DOS ECUACIONES y sus
    constantes de la Tabla A.1; el puente entre ellas es del proyecto y se
    defiende como tal. El error queda acotado -- la recta coincide con cada
    rama en su borde de validez, asi que solo se separa de la curva original
    en el interior de una ventana de q* de 0.5 de ancho -- y acotado no es lo
    mismo que normativo. `control_entrada()` invoca el criterio al entrar en
    esa rama, de modo que M11 lo imprime unicamente cuando algun punto del
    corredor cae realmente en la transicion.

La transicion bajo FORMA 2 puede decrecer con el caudal
-------------------------------------------------------
No es un fallo de implementacion: sale de combinar (A.2) + (A.3) + la recta
[C]. Con Forma 1 los DOS extremos de la recta llevan Ks*S y el termino SE
CANCELA en la diferencia, de modo que su pendiente no depende de S. Con Forma
2 el extremo inferior lo pierde, y la diferencia pasa a depender de S. Sobre
la Carta 9 escala 1 (K=0.510, M=0.667, c=0.0309, Y=0.80, Ks=-0.5) el umbral
exacto es

    S* = (c*4^2 + Y - K*3.5^M) / |Ks| = 0.236495 m/m

y por encima de esa pendiente la recta BAJA al subir q*: con D = 0.90 m y
S = 0.30, un q* de 3.50 da HW = 1.0585 m y uno de 4.00 da 1.0300 m -- 28.6 mm
MENOS de carga con 14 % MAS de caudal, y del lado no conservador --. No lo
atrapa nadie: `_resolver_hw_fuera_de_rango` solo mira el signo, y aqui el numero
es positivo.

Lo encontro la auditoria de C3 y queda DECLARADO, no corregido: corregirlo
seria sustituir el metodo de transicion adoptado, que es el criterio [C]
`metodo_transicion_hds5`, y eso no es de esta sesion. Una S de ese orden en
una alcantarilla es rarisima -- las del corredor van de 0.006 a 0.008 --, pero
rarisima no es imposible y `dominios.S_CAUCE_MAX` admite hasta 1.0. El caso
patron CP5D_FORMA2_TRANSICION_NO_MONOTONA lo fija.


El termino K_s*S tiene un limite, y el limite es fisico
-------------------------------------------------------
La correccion por pendiente K_s*S es una recta sin tope: con K_s = -0.5, basta
una S grande y un Q chico para que las dos RAMAS que lo llevan -- la no
sumergida de Forma 1 y la sumergida -- devuelvan HWi/D NEGATIVO --
una carga de agua bajo el fondo del conducto, que no existe (MAT-D10). El
umbral del signo, para la Forma 1, es S > 2*(H_c/D + K*(q*)^M): con
D = 0.90 m, Q = 0.05 m3/s y la carta de concreto vale S > 0.3770624, y hasta
esta correccion el diseño se ACEPTABA entero con HW = -0.010 m, o sea con V4
y el tamizado de 7.A evaluados 0.18 m del lado no conservador.

`control_entrada()` ya no devuelve ese numero. Hasta PF-1, cuando HWi/D salia
<= 0 lanzaba `DisenoNoFactibleError` con el motivo entero: un rechazo, no un
piso, porque un piso exige decidir QUE carga se adopta en su lugar -- la
lectura fisica seria HW ~ H_c, la energia especifica critica -- y ese valor no
lo fija ni la hoja de ruta ni el HDS-5, de modo que adoptarlo EN EL CODIGO
seria rellenar un vacio en silencio. Ese argumento sigue en pie y por eso el
codigo sigue sin adoptar nada por su cuenta. Lo que PC-03 midio es que el
rechazo era DEFINITIVO y MUDO, y que la constitucion tiene una regla para
este vacio que no es descartar: desde PF-1 el caso lo resuelve el criterio
[A] de perfil `hw_entrada_fuera_de_rango` (`_resolver_hw_fuera_de_rango`):
sin declarar, `CriterioPendienteError` con el par (Q, S) y S*, visible en la
pestaña 4; «energia_critica», HW = H_c con el `PisoDeCargaEntrada` que la
memoria imprime; «descartar», la conducta anterior. S* lo publica
`pendiente_limite_de_signo`.

CUANTO DE MAT-D10 CIERRA ESTE RECHAZO, dicho con numeros porque callarlo lo
haria parecer mas de lo que es. Cierra el SIGNO y poco mas. Justo por debajo
del umbral el diseño se sigue aceptando: con S = 0.37706 sale HW = +1e-6 m, y
V4 y el tamizado de 7.A quedan evaluados 0.1695 m del lado no conservador --
el 94 % de los 0.1798 m de error que la ficha denuncia. De esos 0.1798 m el
rechazo retira 0.0103, o sea el 5.7 %. Y en el corredor de este expediente
(S_cauce = 0.006-0.008) no se dispara nunca: en D = 0.90 hace falta S > 0.27,
y ademas con Q = 0.025 m3/s.

Es lo que se puede hacer sin fuente. Acotar el rango de validez ENTERO de la
correccion -- la recta deja de representar al HDS-5 bastante antes de cruzar
el cero -- exige una pendiente maxima que ni la hoja de ruta ni el manual
escriben, y ponerla aqui seria inventarla. Queda abierto y escrito: el
rechazo protege contra lo imposible, no contra lo extrapolado.

K_s: no esta en la Tabla A.1
-----------------------------
Las cinco constantes de la Tabla A.1 son K, M, c e Y... y cuatro no son cinco.
K_s (-0.5 sin inglete, +0.7 con inglete) NO figura en esa tabla: proviene de
la formulacion de las ecuaciones y hay que traerlo aparte. Omitirlo es un
error silencioso, del mismo genero que el 29 imperial del control de salida:
con S = 0.005 y Ks = -0.5 el termino vale -0.0025 en HWi/D, unos 2 mm en un
tubo de 0.90 m -- invisible en una revision a ojo y sistematicamente sesgado.
Por eso `modelos.ConstantesHDS5` lo declara como campo obligatorio: no se
puede construir la carta sin el, y `constantes_normativas.HDS5_INLET` y el
criterio 'hds5_embocadura_hdpe' lo traen los cuatro.

Control de salida (Sec. 4.3)
-----------------------------
    HW = H + h_o - S*L
    H  = (1 + ke + 19.63*n^2*L/R^(4/3)) * V^2/(2g)
    h_o = max(TW, (y_c + D)/2)

19.63 es el valor SI (`constantes_normativas.K_FRICCION_SI`). El 29 de la
literatura FHWA es del sistema ingles y no falla ruidosamente en metrico:
devuelve numeros plausibles y equivocados -- con los datos de CP-8, 0.5455 m
en vez de 0.4977 m, un 9.6 % de diferencia. La guardia es
`test_constante_friccion_es_SI_no_imperial` (tests/test_M4_control.py), que
contrasta contra CP-8 y contra el valor que saldria con 29.

    DE DONDE SALE EL 19.63, y por que se parece tanto a 2*g. Es la cifra que
    el HDS-5 escribe como conversion SI de su K = 29: fuente primaria
    transcrita. El parecido con 2*g NO es una coincidencia, y este docstring
    afirmaba que si lo era (MAT-D12, MAT-X5). La relacion es exacta y se
    comprueba con dos multiplicaciones:

        K = 2*g / phi^2      phi = factor de unidades de Manning
                             (1.486 en el sistema ingles, 1 en SI)

        ingles:  2 * 32.2 / 1.486^2   = 29.164  -> el 29 que imprime HDS-5
        SI:      2 * 9.81456          = 19.629  -> el 19.63 que imprime HDS-5

    o sea que en SI la constante ES 2*g, y lo unico que separa al 19.63 del
    19.62 es CUAL g: HDS-5 trabaja con g = 32.2 ft/s^2, que son 9.81456 m/s^2,
    y el proyecto usa `constantes_fisicas.G` = 9.81. Decir "coincidencia"
    ocultaba justamente eso -- que los dos numeros son el mismo concepto
    redondeado en dos sistemas --, y una razon falsa para un numero correcto
    es el mismo defecto que un numero inventado, en la otra direccion.

    Se conserva el 19.63 transcrito, no el 2*G derivado: el valor es de la
    fuente primaria y las tres auditorias coinciden en que el codigo tiene
    razon. Lo que la diferencia introduce esta acotado y se dice: el cociente
    19.63/19.62 vale 1.0005, de modo que afecta al termino de FRICCION en un
    +0.05 %: unas 950 veces menos que el +47.7 % que produce usar el 29
    imperial sobre ese mismo termino (el 9.6 % de arriba es sobre H, en
    CP-8), que es el error que esta constante existe para atrapar.

    Sigue en pie, y no dependia de aquella nota, que la gravedad de este
    modulo es `constantes_fisicas.G` = 9.81 y no
    `constantes_normativas.G_LAUSHEY` = 9.8, que la Sec. 4.1.1.3.7 c) fija
    SOLO para la formula de Laushey de M6. Son dos constantes con dos
    origenes y el proyecto las mantiene separadas a proposito.

h_o TIENE NUMERAL Y TIENE CONDICION DE USO, y hasta NOR-HDS-05 el modulo no
traia ninguna de las dos. Es el num. 3.3.3 "Outlet Control", pag. impresa
3.24 de la 3a ed., y alli mismo dice que la aproximacion "can only be used if
the barrel flows full for most of its length" y que "it should not be used if
the inlet is not submerged". `control_salida()` la CALCULA siempre -- es una
pieza y no decide nada --; lo que se hace con su numero lo decide
`hw_gobernante()` con el perfil de la lamina delante (ver abajo). El texto
literal y su condicion viven en `constantes_normativas.H_O_NUMERAL` /
`H_O_CONDICION_TEXTO` y entran en `UMBRALES_DE_VERIFICACION` -- uno de los
bloques que M11 imprime sin depender de ningun resultado, junto al de alcance
y al de acotaciones --.

LAS TRES CONDICIONES QUE HDS-5 LE PONE A h_o SE EVALUAN PUNTO POR PUNTO DESDE
E-A (2026-09-21). Los dos limites sobre HW/D -- < 0.75 ("should not be used")
y < 1.2 ("caution should be used") -- los evalua `control_salida()`. La
tercera, que el barril fluya lleno en la mayor parte de su longitud, la MIDE
`perfil_lamina()` por paso directo y la imprime el paso 4.3c contra el
criterio [A] 'fraccion_llena_mayor_parte'.

    ESTOS DOS PARRAFOS DECIAN LO CONTRARIO HASTA T-0 (INF-5.1.4): que el
    modulo aplicaba h_o «SIEMPRE, tambien cuando el barril no llena, porque
    comprobarlo exige un perfil de la lamina de agua que el script no
    calcula», y que la tercera condicion «no» se evaluaba. Fue cierto hasta
    E-A, que implemento el perfil, y el docstring no se entero.

BAJO 0.75 LA APROXIMACION NO SE USA, y el paso F4.HO lo juzga NO_CUMPLE --no
DIFERIDO--. Cuando la aproximacion daria control de salida con HW/D < 0.75,
el HW de salida que compite es el del REMANSO (paso 4.3d; HDS-5 pag. impresa
3.12: «For lower headwaters, backwater calculations are required»); si el
remanso no alcanza la entrada, el control de salida no impone carga y
gobierna la ENTRADA. En la banda 0.75-1.2 compite el mayor de aproximacion y
remanso, y por encima de 1.2 la aproximacion sola, con el remanso impreso
como comprobacion. Lo que NO se cumple es la condicion de USO de la
aproximacion, no el diseño: por eso es el veredicto de un paso de memoria y
nunca una `Verificacion(cumple=False)` -- subir de diametro solo baja HW/D
(0.589 -> 0.526 medido), y rechazar por ahi seria rechazar por una condicion
que ningun diametro puede cumplir --.

    ENTRE EXT-3 Y E-A FUE DE OTRA MANERA, y este parrafo lo seguia contando en
    presente (INF-5.1.4): sin remanso que poner en su lugar, el paso se
    juzgaba DIFERIDO con el motivo «metodo no evaluable» y la corrida
    (`servicio.correr_punto`) convertia la bandera `h_o_fuera_de_rango` en
    un `Bloqueo` diferible a perfil. Con perfil la bandera queda en False
    --donde la aproximacion esta fuera de rango, no se usa-- y esa compuerta
    se conserva como guardia sin alcance en produccion (ficha EA-04 de
    docs/decisiones_diferidas.md).

Regimen del barril y velocidad de salida (HDS-5 3.1.6; EXT-3)
--------------------------------------------------------------
`resolver_control()` emite ademas COMO fluye el barril y con que velocidad
sale el agua, porque las dos cosas deciden verificaciones que hasta EXT-3 se
hacian siempre con el flujo uniforme de M3 (EXT-M-01, PC-04):

    LLENO               TW >= D: el TW llena el barril hasta la clave. V1 y V2
                        se comparan con D y con Q_celda/A_llena.
    PARCIALMENTE LLENO  en otro caso. Bajo control de ENTRADA el tirante es
                        el normal (M3); bajo control de SALIDA es el del
                        perfil de la lamina (E-A): V1 compara su tirante
                        maximo y V2 su velocidad minima, Q_celda/A(y_max).
                        (Hasta E-A este renglon decia que no se conocia y
                        que V1 y V2 quedaban sin evaluar; INF-5.1.4.)

    V_salida            control de SALIDA: Q_celda / A(min(D, max(TW, y_c)))
                        -- tirante critico, TW o seccion entera, segun el TW
                        (pag. impresa 3.18) --, sin n. Con el TW bajo el
                        critico, el tirante de BORDE de HEC-14 (Figuras 3.3
                        y 3.4) en lugar del critico, y la mayor con V_erosion
                        si con n_min el flujo seria supercritico (T8-08,
                        T8-09; `tirante_de_borde`).
                        control de ENTRADA: la del tirante normal (pag. 3.24),
                        rama n_min: techo conservador para el d50 de M6.

Ver `regimen_del_barril`, `velocidad_de_salida` y el paso F4.REGIMEN.

De donde salen V y R en esa ecuacion: la hoja de ruta escribe la formula pero
no dice a que seccion pertenecen, y la eleccion mueve el resultado (R = D/4 =
0.225 m a seccion llena frente a R = 0.2715 m con y/D = 0.75, en un tubo de
0.90 m). No se rellena en silencio: esta declarado en el criterio
'geometria_control_salida' [C] = seccion llena, con su justificacion. Si se
cambia ese criterio, cambia el calculo sin tocar este archivo.

Cual gobierna
-------------
El HW de diseno es el MAYOR de los dos: cada control es una restriccion
independiente y la que exige mas carga es la que manda. `hw_gobernante()`
devuelve el par (HW, ControlGobernante) y `resolver_control()` lo deja
asentado en `ResultadoHidraulico.control_gobernante`, junto a los dos HW por
separado. Nunca se devuelve el maximo a secas: un HW sin la etiqueta de que
control lo produjo no le dice al revisor si el remedio es la embocadura o el
nivel del receptor.

Excepciones
-----------
    DatoInvalidoError        Q, D, S, L, n, ke o TW no son fisicamente validos
                             para plantear el problema; o un criterio trae
                             un valor que no es de su conjunto.
    CriterioPendienteError   (1) la correccion por pendiente deja HWi/D <= 0
                             y 'hw_entrada_fuera_de_rango' esta sin declarar
                             (PF-1): el mensaje lleva el par (Q, S) y S*;
                             (2) llega desde 'ke_entrada', 'ke_entrada_cajon',
                             'geometria_control_salida',
                             'metodo_transicion_hds5' o
                             'fraccion_llena_mayor_parte' si alguno se vacia.
    DisenoNoFactibleError    SOLO si 'hw_entrada_fuera_de_rango' esta
                             declarado «descartar» y HWi/D <= 0. NO ES FIJA:
                             hasta PF-1 este bloque la daba como la salida
                             unica de ese caso (INF-5.1.4), y desde PF-1 es
                             una de tres -- sin declarar, CriterioPendiente;
                             «energia_critica», HW = H_c con su piso impreso;
                             «descartar», esta --.
    LimiteNumericoError      cada dato pasa su validacion y la aritmetica no
                             cabe: el area critica se anula en el borde del
                             intervalo, o una carga sale no finita.

Uso
---
    from src.modulos.M4_control import (tirante_critico, control_entrada,
                                    control_salida, hw_gobernante,
                                    resolver_control)

    critico = tirante_critico(Q=1.0, D=0.90)
    entrada = control_entrada(Q=1.0, D=0.90, S=0.005, hds5=concreto.hds5)
    salida  = control_salida(Q=1.0, D=0.90, S=0.005, L=20.0, TW=0.30,
                             n=concreto.n_para_capacidad)
    HW, control = hw_gobernante(entrada, salida)
"""

from __future__ import annotations

import math
import numbers
from typing import List, NamedTuple, Optional, Tuple, Union

# EL RESOLUTOR SE IMPORTA EN EL PUNTO DE USO (EXT-8, PC-10): `scipy.optimize`
# costaba 230-310 ms en CADA `import cli`, tambien en una corrida que no
# llega a resolver nada (--criterios, la ayuda, la GUI al abrirse). Es el
# mismo `brentq` de siempre --- la referencia del docstring de modulo sigue
# valiendo --- traido la primera vez que hace falta; el segundo import es una
# busqueda en `sys.modules`.

from src import criterios_adoptados as ca
from src.constantes_fisicas import G
from src.constantes_normativas import (FORMA_1, FORMA_2, K_MANNING_SI,
                                   HEC14_BORDE_CIRCULAR,
                                   HEC14_BORDE_EXPONENTE_CIRCULAR,
                                   HEC14_BORDE_EXPONENTE_RECTANGULAR,
                                   HEC14_BORDE_RECTANGULAR,
                                   HEC14_BORDE_TW_SOBRE_D,
                                   HEC14_KU_BORDE_SI,
                                   H_O_HW_SOBRE_D_CAUTELA,
                                   H_O_HW_SOBRE_D_MIN, KE_CAJON_C2,
                                   KE_HDS5_C2, KU_SI,
                                   K_FRICCION_SI, Q_LIM_NO_SUMERGIDO,
                                   Q_LIM_SUMERGIDO, HEC22_CW_PUNTO_BAJO,
                                   HEC22_CO_PUNTO_BAJO)
from src.modelos import (CajaEntrada, INGRESO_POR_EL_CONDUCTO,
                         INGRESO_POR_ORIFICIO, INGRESO_POR_VERTEDERO,
                         IngresoACaja)
from src.modelos import (CriterioPendienteError, ErrorProyecto,
                         PisoDeCargaEntrada,
                         CIFRAS_FACTOR, CIFRAS_FINA, CIFRAS_MAGNITUD,
                         cifras_de_dimension,
                     FormaSeccion, Geometria, Seccion,
                     ConstantesHDS5,
                     ControlEntrada, ControlGobernante,
                     ControlSalida, DatoInvalidoError, DisenoNoFactibleError,
                     LimiteNumericoError, Magnitud, Material,
                     METODO_SALIDA_APROXIMACION, METODO_SALIDA_PERFIL,
                     METODO_SALIDA_ENVOLVENTE, METODOS_CONTROL_SALIDA,
                     MetodoNoEvaluableError,
                     MOTIVO_METODO_NO_EVALUABLE, PerfilLamina, RegimenBarril,
                     RegimenEntrada,
                     ResaltoHidraulico, ResultadoHidraulico, SeccionCircular,
                     RamaDeSalidaPorElPerfil, SalidaPorElPerfil,
                     FRONTERA_NORMAL, FRONTERA_RECEPTOR, FRONTERA_RESALTO,
                     FRONTERA_S2, FRONTERA_SIN_S2,
                     SeccionRectangular, SinTiranteNormal, TiranteCritico,
                     TiranteDeBorde, TipoDePerfil,
                     TipoDeVeredicto,
                     TiranteNormal, TransicionEntrada, Umbral, Veredicto,
                     eleccion, paso)
from src.modulos.M2_material import (CRITERIO_N_CELDAS_CAJON,
                                     numero_de_barriles, numero_de_celdas)
from src.modulos.M3_hidraulica import (_MomentoDelBarril,
                                       exigir_dominio_del_resalto, geometria,
                                       resalto_hidraulico, resolver_manning,
                                       tirante_conjugado_barril)
from src.tolerancias import (PASOS_PERFIL_LAMINA, TOL_ASINTOTA_PERFIL,
                             TOL_BRENT, TOL_UMBRAL_NORMATIVO,
                             TOL_TIRANTE_NORMAL_ALCANZADO_M)
from src.tolerancias import (TOL_ABS_TIRANTE_TANTEO_DESBORDE_M,   # --- VE-5 fixve4 ---
                             TOL_REL_BALANCE_REPARTO_DESBORDE)

NUMERAL_CRITICO = "4.2.1"
NUMERAL_ENTRADA = "4.2"
NUMERAL_SALIDA = "4.3"

CRITERIO_KE = "ke_entrada"
# EL ke DEL MARCO ES OTRO CRITERIO, no el mismo con otro valor (regla
# vinculante #11 de la Familia C). La Tabla C.2 tiene familia propia para el
# cajon -- «Box, Reinforced Concrete», siete filas bajo cuatro rotulos de
# agrupacion -- y la trampa es que para la embocadura a ras sin aletas el
# numero COINCIDE con el del tubo: 0.5 en las dos. El valor acertaria por
# casualidad y la cita seria falsa, que es el precedente NOR-HID-01.
CRITERIO_KE_CAJON = "ke_entrada_cajon"
CRITERIO_GEOMETRIA_SALIDA = "geometria_control_salida"
CRITERIO_TRANSICION = "metodo_transicion_hds5"
# EL VACIO DE PC-03 (PF-1): que se adopta cuando la correccion por pendiente
# deja la carga a la entrada en cero o bajo cero. Ver
# `_resolver_hw_fuera_de_rango` y `pendiente_limite_de_signo`.
CRITERIO_HW_FUERA_DE_RANGO = "hw_entrada_fuera_de_rango"
PISO_ENERGIA_CRITICA = "energia_critica"
PISO_DESCARTAR = "descartar"
CRITERIO_FRACCION_LLENA = "fraccion_llena_mayor_parte"   # E-A, paso 4.3c
# --- perfil-hy8 (fichas EA-03 y T11-04) --- que carga de control de salida
# compite: la aproximacion h_o con las reglas de E-A, el perfil de la lamina
# en todo el rango, o --hidraulica-envolvente-- la mayor de las dos
# (`PerfilLamina.HW_efectivo_m`).
CRITERIO_METODO_SALIDA = "metodo_control_salida"

# EL BRACKET DE THETA SE FUE A `SeccionCircular.bracket_llenado()` en C1,
# igual que en M3: es la seccion la que sabe sobre que parametro se la
# recorre. M4 lo pide y no lo construye.


# ---------------------------------------------------------------------------
# Validacion de entrada
# ---------------------------------------------------------------------------

def _validar_positivo(nombre: str, dato: float, motivo: str) -> None:
    # Forma MAT-D13 (PC-05): la condicion se escribe EN POSITIVO Y NEGADA.
    # `if dato <= 0` era permeable a NaN -- falso frente a `<=` igual que
    # frente a `>` -- y un NaN por la API interna salia como ValueError de
    # brentq, fuera de ErrorProyecto. Un `inf` pasa aqui a proposito: es
    # positivo, y quien lo detiene es la guardia de finitud a la SALIDA.
    if not dato > 0:
        raise DatoInvalidoError(nombre, valor=dato, motivo=motivo)


def _validar_pendiente(S: float) -> None:
    """
    --- T-2 --- (INF-5.1.6) La pendiente del conducto no puede ser NEGATIVA;
    S = 0, el barril horizontal, se admite.

    Hasta T-2 las tres piezas (`control_entrada`, `control_salida`,
    `perfil_lamina`) llamaban a `_validar_positivo("S", ...)` y rechazaban el
    barril horizontal como dato invalido. El HDS-5 lo admite (num. 3.3.4,
    pag. impresa 3.25, `HDS5_3ED.3.3.4#HORIZONTAL`): con S = 0 la correccion
    por pendiente del control de entrada vale cero, la perdida H del control
    de salida es la misma y la caida S·L desaparece. La pendiente ADVERSA
    sigue fuera: la fuente la describe como un asentamiento de la entrada,
    con su propia regla practica, y este proyecto no la diseña. Forma
    MAT-D13: condicion en positivo y negada, un NaN tampoco pasa.
    """
    if not S >= 0:
        raise DatoInvalidoError(
            "S", valor=S,
            motivo="la pendiente del conducto no puede ser negativa: S = 0 "
                   "es un barril horizontal, que se admite (HDS-5 num. "
                   "3.3.4); una pendiente adversa no")


def _validar_ke(ke: object, campo: str) -> float:
    """
    Un coeficiente de perdida de entrada: real, no bool, finito y `not ke >= 0`
    (EXT-V-02, PC-02). La Tabla C.2 del HDS-5 recorre 0.2 a 0.9; el cero es
    una embocadura sin perdida y se admite; un ke negativo RESTA carga --
    `--declarar ke_entrada=-50` daba HW_salida = -7.668 m con el punto
    dimensionado y cero incumplidas -- y no es un coeficiente. 'texto',
    True y [1, 2] salian como TypeError, fuera de ErrorProyecto.
    """
    if not isinstance(ke, numbers.Real) or isinstance(ke, bool):
        raise DatoInvalidoError(
            campo, valor=ke,
            motivo=f"el coeficiente de perdida de entrada ke tiene que ser un "
                   f"numero real; lo declarado ({ke!r}) no lo es. La Tabla "
                   "C.2 del HDS-5 lo tabula entre 0.2 y 0.9")
    if not math.isfinite(ke):
        raise DatoInvalidoError(
            campo, valor=ke,
            motivo="el coeficiente de perdida de entrada ke no es finito")
    if not ke >= 0:
        raise DatoInvalidoError(
            campo, valor=ke,
            motivo=f"el coeficiente de perdida de entrada ke no puede ser "
                   f"negativo ({ke!r}): restaria carga en vez de perderla y "
                   "bajaria el HW de salida. La Tabla C.2 del HDS-5 lo "
                   "tabula entre 0.2 y 0.9; el cero es una embocadura sin "
                   "perdida. La condicion se escribe negada (`not ke >= 0`) "
                   "para que un NaN caiga del lado seguro (MAT-D13)")
    return float(ke)


def _validar_Q_D(Q: float, seccion: Seccion) -> None:
    _validar_positivo("Q", Q, "el caudal debe ser positivo")
    # EL NOMBRE DEL DATO LO PONE LA SECCION (anotacion A-4 de §16.4, cerrada
    # en C4). Aqui estaba escrita la SEGUNDA copia de la pareja
    # ("D", "el diametro debe ser positivo") -- la primera vivia en
    # `M3._validar_parametros` -- y las dos se imprimen, en la memoria y en el
    # JSON. La circular sigue diciendo exactamente eso; un marco dice "B" y
    # "H", que es como se llaman sus datos. La razon completa esta en M3.
    seccion.exigir_dimensiones_positivas()


# ---------------------------------------------------------------------------
# Pieza 1 - Tirante critico (Sec. 4.2.1)
# ---------------------------------------------------------------------------

def area_llena(seccion: Seccion) -> float:
    """
    Area de la seccion LLENA. La usan q* (Sec. 4.2) y el control de salida
    (Sec. 4.3).

    La formula ya no vive aqui: la aporta la seccion, que es quien sabe su
    forma. En la circular sigue siendo pi*D^2/4, identica al ultimo bit.
    """
    return seccion.area_llena


def radio_hidraulico_lleno(seccion: Seccion) -> float:
    """
    Radio hidraulico de la seccion LLENA (Sec. 4.3). Igual que arriba: lo
    aporta la seccion. En la circular sigue siendo D/4.
    """
    return seccion.radio_hidraulico_lleno


def _residuo_critico(seccion: Seccion, theta: float, Q: float) -> float:
    """
    Residuo de la ecuacion del tirante critico (Sec. 4.2.1), escrito como

        A^3/T - Q^2/g = 0

    que es la MISMA ecuacion que Q^2*T/(g*A^3) = 1 multiplicada por A^3/T.

    La reescritura no es cosmetica, es numerica: la forma literal de la hoja
    de ruta divide entre A^3, y en el extremo inferior del intervalo de Brent
    (theta = 1e-9 rad) el area vale CERO en aritmetica de doble precision --
    no un numero muy chico: cero exacto, porque theta - sen(theta) ~ theta^3/6
    ~ 1.7e-28 queda por debajo del ultimo bit de theta y la resta se cancela
    entera. Evaluar el residuo literal ahi es una division por cero, no una
    tendencia a infinito. Multiplicando por A^3/T la singularidad desaparece
    (T no se anula en ese extremo) y el residuo queda monotono CRECIENTE, de
    -Q^2/g en la seccion vacia a +infinito en la llena. La raiz es la misma.
    """
    geom = geometria(seccion, theta)
    # Q^2 DESBORDA ANTES QUE NADA MAS DE ESTA LINEA (MAT-O18, mitad alcanzable).
    # `Q_m3s` no tiene techo en dominios.py -- y no se le puede inventar uno,
    # igual que a las cotas de 7.B --, de modo que un Q >= ~1.34e154 llega
    # entero desde un CSV que pasa las tres validaciones de M0 y `Q ** 2`
    # lanza OverflowError. Medido: Q = 1e154 todavia cae como
    # DatoInvalidoError por la guarda de bracket de `tirante_critico`, y
    # Q = 1e155 revienta AQUI, en crudo, fuera de ErrorProyecto.
    #
    # La ficha de MAT-O18 lo situaba en q*^2 y lo clasificaba "solo alcanzable
    # inyectando": las dos cosas son falsas. Esta en `Q ** 2` de este residuo,
    # y se alcanza desde el CSV. Es la TERCERA correccion a esa ficha; S16 ya
    # habia encontrado dos.
    #
    # `float.__pow__` lanza OverflowError donde `Q * Q` daria `inf`: se atrapa
    # y se traduce, en vez de reescribir la potencia, porque el numero no
    # existe de las dos formas y lo que hay que arreglar es el dato.
    try:
        q_al_cuadrado = Q ** 2  # literal-ok: exponente de Q^2 = g*A^3/T, Sec. 4.2.1
    except OverflowError:
        raise LimiteNumericoError(
            "Q", valor=Q,
            motivo=f"Q^2 no cabe en doble precision (Q = {Q!r} m3/s), y sin "
                   f"Q^2 no hay residuo de {NUMERAL_CRITICO} que resolver. No "
                   f"es un caudal fuera de rango -- 'Q_m3s' solo exige ser "
                   f"positivo, y ponerle un techo seria inventar un valor de "
                   f"proyecto --, es un caudal cuyo cuadrado no es "
                   f"representable. Revisa si la celda perdio el separador "
                   f"decimal o vino en otra unidad",
        ) from None
    return geom.A ** 3 / geom.T - q_al_cuadrado / G  # literal-ok: A^3/T = Q^2/g, Sec. 4.2.1


def _critico_por_brent(Q: float, seccion: Seccion) -> Geometria:
    """
    La via de siempre: Brent sobre el parametro propio de la seccion.

    Es el cuerpo que `tirante_critico` tenia entero hasta C4, letra por letra
    y con sus dos guardias. Se separo para que la seccion que SI despeja el
    critico no tenga que pasar por aqui, no para cambiarlo: la circular
    recorre exactamente el mismo codigo y converge al mismo bit.

    SUS DOS MENSAJES SIGUEN NOMBRANDO «theta», «(0, 2*pi)» y «D», y no es un
    descuido del renombre: la UNICA seccion que llega hasta aqui es la que NO
    despeja su critico, y hoy esa es la circular. Los dos textos se imprimen
    --`servicio._bloqueo` los publica-- y generalizarlos sin una segunda forma sin
    solucion cerrada seria cambiar salida por una hipotesis. Quien traiga una
    tercera forma sin despeje tiene que generalizarlos con ella delante; lo
    encontro la auditoria de C4 y queda dicho aqui, que es donde se lee.
    """

    def f(theta: float) -> float:
        return _residuo_critico(seccion, theta, Q)

    llenado_min, llenado_max = seccion.bracket_llenado()
    f_min, f_max = f(llenado_min), f(llenado_max)
    if not (f_min < 0 < f_max):
        # Inalcanzable con aritmetica finita para un Q y un D de proyecto: se
        # deja como guarda explicita en vez de dejar que brentq lance
        # ValueError, que la GUI no sabria clasificar (ErrorProyecto o crash).
        raise DatoInvalidoError(
            "Q", valor=Q,
            motivo=f"el residuo de {NUMERAL_CRITICO} no cambia de signo en "
                   f"(0, 2*pi) para D={seccion.altura}: no hay tirante critico que "
                   f"resolver",
        )

    from scipy.optimize import brentq   # perezoso: ver la nota junto a los imports
    theta_critico = brentq(f, llenado_min, llenado_max, xtol=TOL_BRENT)
    geom = geometria(seccion, theta_critico)
    # SIS-G-02. LA GUARDA DE ARRIBA PROTEGE EL BRACKET DE BRENT, NO ESTA
    # DIVISION. Son dos cosas distintas y hasta aqui solo estaba la primera:
    # el residuo cruza el cero limpiamente, brentq converge, y el theta al que
    # converge puede estar POR DEBAJO del umbral en que el area se cancela.
    #
    # El umbral esta MEDIDO, no supuesto: A = (D^2/8)(theta - sen theta) vale
    # exactamente 0.0 para theta <= 2.149e-08, porque theta - sen(theta) ~
    # theta^3/6 cae bajo el ultimo bit de theta y la resta se cancela entera.
    # Con D = 0.90 m eso lo produce un Q de 1e-33 (Q = 1e-32 todavia da
    # theta = 2.979e-08 y area positiva), y sin esta guarda la division
    # siguiente lanzaba ZeroDivisionError en crudo, fuera de ErrorProyecto.
    #
    # ES LA MISMA CANCELACION QUE `_residuo_critico` YA ESQUIVA, y ahi esta lo
    # llamativo: el modulo la conocia y se defendia de ella EN EL RESIDUO --
    # por eso lo escribe como A^3/T y no dividiendo entre A^3 --, pero no en
    # la division de despues del solver.
    #
    # La condicion va EN POSITIVO Y NEGADA (`not geom.A > 0`, no
    # `geom.A <= 0`) siguiendo la plantilla de MAT-D13: un NaN es falso frente
    # a `<=` igual que frente a `>`, y escrita del otro modo se colaria.
    if not geom.A > 0:
        raise LimiteNumericoError(
            "Q", valor=Q, motivo=(
                f"el par (Q = {Q!r} m3/s, D = {seccion.altura!r} m) degenera: "
                f"el tirante "
                f"critico existe -- Brent converge a theta = "
                f"{theta_critico!r} rad -- pero a ese theta el area de la "
                f"seccion se anula en doble precision, porque "
                f"theta - sen(theta) queda por debajo del ultimo bit de theta "
                f"y la resta se cancela entera (ocurre desde "
                f"theta <= 2.149e-08). Sin area no hay velocidad critica que "
                f"calcular. No es un caudal fuera de rango: 'Q_m3s' solo "
                f"exige ser positivo. Revisa si la celda perdio digitos o si "
                f"el caudal vino en otra unidad"
            ),
        )
    return geom


def _critico_cerrado(Q: float, seccion: Seccion, llenado: float) -> Geometria:
    """
    La via de la solucion cerrada, con la guardia que la cerrada NO retira.

    La seccion ya devolvio su parametro propio en estado critico y ya guardo
    su propia aritmetica (desborde de q^2, y_c no finito, y_c nulo). Lo que
    queda es lo que no puede guardar sola: que el AREA construida con ese
    tirante sea utilizable. Es alcanzable y esta medido -- con B = Q = 5e-324
    el tirante critico vale 0.4671363512679737 m y el area B*y_c se anula en
    doble precision --, y sin esta guardia la division de `tirante_critico`
    lanzaria ZeroDivisionError en crudo, fuera de `ErrorProyecto`.

    Condicion en positivo y negada (plantilla de MAT-D13) y mensaje que nombra
    al PAR, no a un solo dato: ninguno de los dos esta fuera de rango.
    """
    geom = geometria(seccion, llenado)
    if not geom.A > 0:
        raise LimiteNumericoError(
            "Q", valor=Q, motivo=(
                f"el par (Q = {Q!r} m3/s, seccion {seccion.etiqueta()}) "
                f"degenera: el tirante critico sale de la solucion cerrada "
                f"con un valor positivo -- {geom.y!r} m -- y aun asi el area "
                f"de la seccion a ese tirante se anula en doble precision. "
                f"Sin area no hay velocidad critica que calcular. Cada dato "
                f"cumple su rango por separado; lo que no cabe es la "
                f"operacion que los combina"),
        )
    return geom


def tirante_critico(Q: float, seccion: Seccion) -> TiranteCritico:
    """
    Tirante critico de la seccion (Sec. 4.2.1), por la via que la seccion
    tenga: cerrada si la despeja, y Brent si no.

        Q^2 * T / (g * A^3) = 1

    LA SECCION DECIDE, Y M4 NO PREGUNTA DE QUE FORMA ES. `llenado_critico_
    cerrado` devuelve `None` cuando la ecuacion es trascendente en el
    parametro propio --la circular, donde A = (D^2/8)(theta - sen theta) y
    T = D*sen(theta/2)-- y devuelve el valor cuando se despeja --el marco,
    donde T = B es constante y y_c = (q^2/g)^(1/3) con q = Q/B--. Un
    `isinstance` aqui seria la forma de la seccion cableada en el modulo de
    calculo, que es justo lo que C1 retiro.

    Devuelve `TiranteCritico` con la geometria critica, la velocidad critica
    V_c = Q/A_c y la energia especifica critica H_c = y_c + V_c^2/(2g), que es
    lo que consume la Forma 1 del control de entrada. `cerrado` dice por cual
    de las dos vias se resolvio: lo necesita la traza de la memoria, que tiene
    que imprimir la formula que de verdad se uso.

    Por la via de Brent siempre existe solucion para Q > 0 (el residuo cruza
    el cero una sola vez sobre el intervalo), de modo que esta funcion no
    tiene el caso "None" de `M3.tirante_normal`: un Q desmedido no deja al
    solver sin raiz, solo acerca y_c a D, y eso lo juzga V1 (y/D <= 0.75), no
    este solver.
    """
    _validar_Q_D(Q, seccion)
    llenado_cerrado = seccion.llenado_critico_cerrado(Q, G)
    if llenado_cerrado is None:
        geom = _critico_por_brent(Q, seccion)
    else:
        geom = _critico_cerrado(Q, seccion, llenado_cerrado)
    V_c = Q / geom.A
    return TiranteCritico(
        geometria=geom,
        V=V_c,
        H_c=geom.y + V_c ** 2 / (2 * G),
        cerrado=llenado_cerrado is not None,
    )


# ---------------------------------------------------------------------------
# Pieza 2 - Control de entrada, HDS-5 (Sec. 4.2)
# ---------------------------------------------------------------------------

def caudal_adimensional(Q: float, seccion: Seccion) -> float:
    """
    q* = Ku*Q / (A_llena * D^0.5), con Ku = 1.811 (SI), Sec. 4.2.

    El area es la de la seccion LLENA, no la del tirante: q* es un caudal
    adimensional de la abertura, no del flujo (asi lo fija el caso patron
    CP-5, que da A_llena = pi*D^2/4 = 0.63617 m2 para D = 0.90 m).
    """
    _validar_Q_D(Q, seccion)
    return KU_SI * Q / (seccion.area_llena * math.sqrt(seccion.altura))


def _hw_sobre_D_no_sumergido(q_estrella: float, H_c: float, seccion: Seccion,
                             S: float, hds5: ConstantesHDS5) -> float:
    """
    HWi/D no sumergido, num. A.2.1 de HDS-5 (q* <= 3.5). DOS FORMAS:

        Forma 1   HWi/D = H_c/D + K*(q*)^M + Ks*S          ec. (A.1)
        Forma 2   HWi/D = K*(q*)^M                         ec. (A.2)

    LA FORMA 2 NO LLEVA EL TERMINO Ks*S. Verificado en esta sesion contra
    `normas/hif12026.pdf`, pag. impresa A.2 (PDF 191): la ec. (A.2) se imprime
    como HWi/D = K[Ku*Q/(A*D^0.5)]^M y ahi termina. El contraste esta en la
    MISMA pagina y es lo que cierra la lectura: la ec. (A.3), sumergida, si
    escribe «+ Y + Ks*S», y la (A.1) de la pagina anterior tambien lleva su
    «+ Ks*S». No es que la (A.2) lo omita por brevedad: es que no lo tiene.

    Cual de las dos se usa NO LO ELIGE EL PROYECTISTA: lo fija la carta de la
    Tabla A.1 a la que pertenece la seccion, en su columna «Equation Form».
    El propio num. A.2.1 explica por que hay dos -- «Form (1) is based on the
    specific head at critical depth... Form (2) is an exponential equation
    similar to a weir equation... Form (2) is easier to apply and is the only
    documented form of equation for some of the inlet control equations» --.

    LO QUE EL NUM. A.3 **NO** DICE, y esta redaccion llego a decir que si:
    NO prohibe cruzar coeficientes entre FORMAS DE ECUACION. Lo que prohibe es
    cruzarlos entre FORMAS GEOMETRICAS -- «rectangular (box) shapes» frente a
    «nonrectangular» --, que es otra cosa. La Tabla A.1 lo demuestra sola:
    forma y geometria son ORTOGONALES en ella; «Rect. Box Concrete» aparece
    con Forma 1 y con Forma 2, y «Circular» tambien. Quien dice que constante
    va con que ecuacion es la COLUMNA «Equation Form», fila por fila, y nada
    mas.

    POR QUE IMPORTA, CON EL NUMERO -- y son DOS errores distintos, con
    direccion distinta, que este docstring confundia hasta D9:

    (1) Copiar la ec. (A.1) ENTERA y cambiarle las constantes por las de una
    carta de Forma 2 arrastra H_c/D y Ks*S, y el que domina es H_c/D: el HW
    sale MAYOR que el real (+91 % medido en I3 sobre el marco de la linea
    base, 2.00 x 1.50 m, Q = 6 m3/s, S = 0.004, Carta 10 escala 1: 3.047 m
    frente a 1.592 m), o sea sobrediseño y falsos no-factibles. Es el error
    que `DIS-HR-FORMAS-HDS5` registro contra la v8 y que F4.FORMA_HDS5
    describe.

    (2) Sumar SOLO el Ks*S a la ec. (A.2) -- la mutacion que la primera
    redaccion de `modelos.ConstantesHDS5` habia escrito --: con Ks = -0.5 ese
    termino RESTA y el HW sale MENOR que el real, del lado NO conservador.
    Medido sobre la Carta 9 escala 1 (K = 0.510, M = 0.667) con un cajon de
    2.00 x 2.00 m, Q = 8 m3/s y S = 0.03: 1.910 m contra 1.880 m, 30 mm, y la
    diferencia crece lineal con la pendiente. El caso patron
    CP5D_FORMA2_KS_ESPUREO fija este segundo para que un regreso rompa un
    test. Ninguna guardia de signo detecta a ninguno de los dos: el resultado
    sigue siendo positivo y plausible.
    """
    directo = hds5.K * q_estrella ** hds5.M
    if hds5.forma == FORMA_2:
        return directo
    if hds5.forma != FORMA_1:
        raise DatoInvalidoError(
            "forma", valor=hds5.forma,
            motivo=("la columna «Equation Form» de la Tabla A.1 solo toma los "
                    "valores 1 y 2, y HDS-5 no define ninguna tercera forma "
                    "de la ecuacion no sumergida. Una carta con otra forma no "
                    "es una carta de esta tabla"))
    return H_c / seccion.altura + directo + hds5.Ks * S


def _hw_sobre_D_sumergido(q_estrella: float, S: float,
                          hds5: ConstantesHDS5) -> float:
    """
    HWi/D = c*(q*)^2 + Y + Ks*S, regimen sumergido (q* >= 4.0), ec. (A.3).

    NO SE BIFURCA POR FORMA, y esa es una lectura de la fuente y no un olvido:
    la division en dos formas la hace el num. A.2.1, que es el de las
    ecuaciones NO SUMERGIDAS. La sumergida es el num. A.2.2 y tiene UNA sola
    ecuacion, la (A.3), cuyo encabezado remite a las variables de A.2.1 sin
    distinguir forma; y la Tabla A.1 da c e Y para TODAS sus cartas, sean de
    Forma 1 o de Forma 2. Verificado en la pag. impresa A.2 (PDF 191).

    Y esta si lleva Ks*S -- comprobado en la misma pagina, no deducido de que
    lo lleve la (A.1) --: es la confusion numeral/pagina que NOR-HDS-01 ya
    cerro una vez y que C2 volvio a encontrar al citar el num. A.3.
    """
    return hds5.c * q_estrella ** 2 + hds5.Y + hds5.Ks * S


def _regimen(q_estrella: float) -> RegimenEntrada:
    """Rama de Sec. 4.2 segun q*, con los limites [N] 3.5 y 4.0."""
    if q_estrella <= Q_LIM_NO_SUMERGIDO:
        return RegimenEntrada.NO_SUMERGIDO
    if q_estrella >= Q_LIM_SUMERGIDO:
        return RegimenEntrada.SUMERGIDO
    return RegimenEntrada.TRANSICION


def pendiente_limite_de_signo(Q: float, seccion: Seccion, hds5: ConstantesHDS5,
                              critico: Optional[TiranteCritico] = None
                              ) -> Optional[float]:
    """
    S*: la pendiente a partir de la cual la ecuacion de control de entrada
    deja de entregar carga para este Q y esta seccion (MAT-D10, PC-03).

    HWi/D es lineal en S en cada rama --- pendiente Ks en la (A.1) y la
    (A.3), 0 en la (A.2), y peso*Ks en la recta de transicion bajo Forma 2
    ---, de modo que S* = X/(-m), con X el HWi/D sin el termino de pendiente
    y m la pendiente de la rama. Para la Forma 1 no sumergida es el
    S* = 2*(H_c/D + K*(q*)^M) que el docstring del modulo escribe con
    Ks = -0.5. Devuelve None cuando la rama no decrece con S (Forma 2 no
    sumergida, o una carta con Ks >= 0): ahi no hay limite que citar, y no
    se devuelve `inf` porque el censo de los dos `inf` deliberados del
    repositorio no admite un tercero.

    S* NO CRECE CON D BAJO FORMA 1: bajan H_c/D y q* a la vez con Ks*S fijo,
    de modo que si la carta se cae en el diametro minimo del catalogo ninguno
    mayor la levanta, y por eso descartar el material entero bajo «descartar»
    es correcto para las tres cartas circulares del catalogo, que son Forma 1
    (`tests/test_pf1_hw_fuera_de_rango.py` y P9 lo fijan). BAJO FORMA 2 NO
    ES UNA PROPIEDAD GENERAL, y lo midio el auditor adversarial de PF-1: al
    crecer D el q* baja y la rama pasa a la no sumergida de la (A.2), que no
    lleva Ks*S, de modo que S* pasa a None --- la carta deja de poder caerse
    ---. Lo que acota el alcance de todo esto es el dominio del dato: con
    S <= `dominios.S_CAUCE_MAX` (1.0) solo la Forma 1 no sumergida puede
    dispararse, porque en la rama sumergida y en la transicion S* vale al
    menos (c*4^2 + Y)/|Ks| ~ 2.6 para toda carta transcrita.
    """
    _validar_Q_D(Q, seccion)
    if critico is None:
        critico = tirante_critico(Q, seccion)
    q_estrella = caudal_adimensional(Q, seccion)
    sin_pendiente, _, _, m = _hw_sobre_D_y_pendiente(
        q_estrella, critico, seccion, S=0, hds5=hds5)
    if not m < 0:
        return None
    return sin_pendiente / (-m)


def _hw_sobre_D_y_pendiente(q_estrella: float, critico: TiranteCritico,
                            seccion: Seccion, S: float, hds5: ConstantesHDS5
                            ) -> Tuple[float, RegimenEntrada,
                                       Optional[TransicionEntrada], float]:
    """
    (HWi/D, rama, recta de transicion o None, dHWi/D / dS) para un q* y una
    S. Es el cuerpo de las tres ramas de `control_entrada`, separado para que
    `pendiente_limite_de_signo` evalue las MISMAS ecuaciones --- con S = 0,
    que aqui se admite porque la positividad de S la exige `control_entrada`
    y no las ecuaciones ---. La cuarta salida es la pendiente de la rama en
    S, que es lo unico que S* necesita ademas del numero.
    """
    regimen = _regimen(q_estrella)
    transicion = None
    if regimen is RegimenEntrada.NO_SUMERGIDO:
        HW_sobre_D = _hw_sobre_D_no_sumergido(q_estrella, critico.H_c, seccion, S, hds5)
        m = hds5.Ks if hds5.forma == FORMA_1 else 0
    elif regimen is RegimenEntrada.SUMERGIDO:
        HW_sobre_D = _hw_sobre_D_sumergido(q_estrella, S, hds5)
        m = hds5.Ks
    else:
        # Interpolacion lineal entre los EXTREMOS del rango de validez de cada
        # forma, no entre las dos formas evaluadas en el q* real: dentro de la
        # transicion ninguna de las dos ecuaciones vale, y extrapolarlas seria
        # usarlas fuera de su dominio de ajuste. Asi la curva empalma continua
        # en q* = 3.5 y en q* = 4.0.
        #
        # El criterio se invoca AQUI y no al entrar en la funcion: asi M11
        # declara la simplificacion solo si algun punto cae de verdad en la
        # transicion, y no en las corridas donde todos los q* quedan fuera.
        metodo = ca.valor(CRITERIO_TRANSICION)
        if metodo != "interpolacion_lineal_entre_extremos":
            raise DatoInvalidoError(
                CRITERIO_TRANSICION, valor=metodo,
                motivo="M4 solo implementa la recta entre los extremos de "
                       "validez. Reproducir la curva tangente del HDS-5 exige "
                       "programar otro procedimiento, no cambiar este valor",
            )
        # EL EXTREMO INFERIOR ES EL DE Q_lo, EL CAUDAL DE q* = 3.5 (EXT-M-04),
        # y bajo Forma 1 se evalua con el H_c de ESE caudal: es lo que hace
        # que los dos extremos sean fijos para un D, una S y una carta, y
        # que la recta sea una recta. Bajo Forma 2 la (A.2) no lleva H_c y
        # no hay segundo critico que resolver.
        Q_lo = Q_LIM_NO_SUMERGIDO * seccion.area_llena * math.sqrt(seccion.altura) / KU_SI
        H_c_lo = (tirante_critico(Q_lo, seccion).H_c
                  if hds5.forma == FORMA_1 else None)
        extremo_inferior = _hw_sobre_D_no_sumergido(
            Q_LIM_NO_SUMERGIDO, H_c_lo, seccion, S, hds5)
        extremo_superior = _hw_sobre_D_sumergido(Q_LIM_SUMERGIDO, S, hds5)
        peso = ((q_estrella - Q_LIM_NO_SUMERGIDO)
                / (Q_LIM_SUMERGIDO - Q_LIM_NO_SUMERGIDO))
        HW_sobre_D = extremo_inferior + peso * (extremo_superior - extremo_inferior)
        transicion = TransicionEntrada(
            Q_lo=Q_lo, H_c_lo=H_c_lo,
            HW_lo=extremo_inferior * seccion.altura,
            HW_hi=extremo_superior * seccion.altura,
            peso=peso)
        # Bajo Forma 1 los dos extremos llevan Ks*S y la recta hereda la
        # pendiente entera; bajo Forma 2 solo el superior, y la hereda por
        # su peso.
        m = hds5.Ks if hds5.forma == FORMA_1 else peso * hds5.Ks
    return HW_sobre_D, regimen, transicion, m


def _resolver_hw_fuera_de_rango(HW_sobre_D: float, m: float, *, Q: float,
                                S: float, seccion: Seccion, q_estrella: float,
                                hds5: ConstantesHDS5, critico: TiranteCritico
                                ) -> Tuple[float, Optional[PisoDeCargaEntrada]]:
    """
    Resuelve el HWi/D que la correccion por pendiente Ks*S deja en cero o
    bajo cero (MAT-D10): una lamina de agua por debajo del fondo del
    conducto, que no existe. Sec. 4.2 no acota ese termino, la recta no
    tiene tope, y ni la hoja de ruta ni el HDS-5 dicen que hacer ahi.

    HASTA PF-1 ESTO ERA `_exigir_hw_no_negativo` Y LANZABA
    `DisenoNoFactibleError`, con un argumento que sigue siendo cierto en su
    mitad: el dato no esta mal (una pendiente medida en campo no se
    «corrige»: no es DatoInvalidoError) y adoptar un piso EN EL CODIGO seria
    rellenar un vacio en silencio. Lo que el argumento no decia es que la
    constitucion tiene una regla para ese vacio, y no es descartar: es la
    entrada con valor=None, etiqueta [A] y la excepcion que detiene el
    calculo hasta que el proyectista declare. PC-03 lo midio por el otro
    lado: el descarte era DEFINITIVO --- un cruce trivialmente factible salia
    como no factible --- y MUDO --- el Bloqueo viajaba con `criterio=None` y
    `M11.criterios_bloqueantes` lo saltaba ---. La clase elegida y por que no
    es `MetodoNoEvaluableError` estan en la ficha PF-1-01.

    LA HOJA DE RUTA DECIA OTRA COSA Y SE ENMENDO EN PF-1: la nota de MAT-D10
    de la v8 §4.2 escribia «`M4.control_entrada()` rechaza ese resultado con
    `DisenoNoFactibleError`. Es un rechazo, no un piso», que era la conducta
    hasta PF-1; la enmienda (nota «Corregido (PF-1, PC-03)» en esa seccion)
    describe la de ahora. No es una discrepancia normativa --- HDS-5 no dice
    nada del caso --- sino la descripcion del software en la hoja, y por
    eso se enmienda la hoja y no se abre una `DIS-*`.

    EL PISO ACOTA EL SIGNO, NO IMPONE H_c COMO MINIMO: por debajo de S* la
    ecuacion puede devolver una carga positiva menor que H_c (con D = 0.90 y
    Q = 0.05: HW = 0.035 m a S = 0.30 frente a H_c = 0.169 m) y se acepta tal
    cual, como antes de PF-1; el criterio solo gobierna el caso en que la
    ecuacion no entrega carga. Por eso la carga NO es continua en S*, y la
    ficha del criterio lo dice en su `justificacion`.

    Tres salidas, las tres con el par (Q, S) culpable y el S* de la carta:
      * sin declarar        -> CriterioPendienteError sobre
                               `hw_entrada_fuera_de_rango` (Bloqueo con criterio,
                               visible en la pestaña 4);
      * «energia_critica»   -> HW = H_c, la energia especifica critica del paso
                               4.2.1, y el `PisoDeCargaEntrada` que la memoria
                               imprime con el HWi/D que la ecuacion devolvio;
      * «descartar»         -> DisenoNoFactibleError, la conducta anterior, y
                               `MD.disenar_material` descarta el material entero
                               --- con razon: HWi/D decrece con D, ver
                               `pendiente_limite_de_signo` ---.

    La comparacion se escribe en positivo y negada (forma MAT-D13): un NaN
    tampoco pasa.
    """
    if HW_sobre_D > 0:
        return HW_sobre_D, None
    S_limite = S - HW_sobre_D / m if m < 0 else None
    caso = (f"D={seccion.altura} m (altura del barril), Q={Q} m3/s (por "
            f"barril), S={S} m/m, q*={q_estrella:.5f}: "
            f"la correccion por pendiente Ks*S (Ks={hds5.Ks}) devuelve "
            f"HWi/D={HW_sobre_D:.5f}, una carga a la entrada nula o negativa; "
            f"la ecuacion deja de entregar carga desde S*="
            + (f"{S_limite:.5f} m/m" if S_limite is not None else "(sin limite)"))
    try:
        adoptado = ca.valor(CRITERIO_HW_FUERA_DE_RANGO)
    except CriterioPendienteError as exc:
        raise CriterioPendienteError(
            exc.clave, concepto=exc.concepto,
            fuente=f"{exc.fuente}. Caso: {caso}") from None
    if adoptado == PISO_ENERGIA_CRITICA:
        return critico.H_c / seccion.altura, PisoDeCargaEntrada(
            criterio=CRITERIO_HW_FUERA_DE_RANGO, adoptado=adoptado,
            HW_sobre_D_formula=HW_sobre_D, S_limite=S_limite)
    if adoptado == PISO_DESCARTAR:
        raise DisenoNoFactibleError(
            motivo=f"control de entrada ({NUMERAL_ENTRADA}): {caso}. El HDS-5 "
                   f"formula esa correccion para pendientes de alcantarilla "
                   f"corrientes y aqui quedo extrapolada fuera de rango; "
                   f"'{CRITERIO_HW_FUERA_DE_RANGO}' esta declarado "
                   f"«{PISO_DESCARTAR}», de modo que no se adopta ningun piso "
                   f"y esta combinacion se descarta. Lo que la resolveria es "
                   f"un procedimiento valido para pendientes de ese orden, no "
                   f"otro diametro: HWi/D decrece al crecer D",
        )
    # Segunda linea (EXT-5): la puerta ya rechaza lo que no es del conjunto
    # cerrado, y esto defiende lo que llegue por otra via.
    raise DatoInvalidoError(
        CRITERIO_HW_FUERA_DE_RANGO, valor=adoptado,
        motivo=f"solo admite «{PISO_ENERGIA_CRITICA}» o «{PISO_DESCARTAR}»")


def control_entrada(Q: float, seccion: Seccion, S: float, hds5: ConstantesHDS5,
                    critico: Optional[TiranteCritico] = None) -> ControlEntrada:
    """
    Carga a la entrada bajo control de entrada (Sec. 4.2), HDS-5, Tabla A.1.

    Tres ramas segun el caudal adimensional q* = Ku*Q/(A_llena*D^0.5), y la
    primera tiene DOS FORMAS segun la carta (columna «Equation Form»):

        q* <= 3.5   HWi/D = H_c/D + K*(q*)^M + Ks*S    (Forma 1, ec. A.1)
                    HWi/D = K*(q*)^M                   (Forma 2, ec. A.2)
        q* >= 4.0   HWi/D = c*(q*)^2 + Y + Ks*S        (sumergido, ec. A.3;
                                                        comun a las dos formas)
        3.5 < q* < 4.0   interpolacion lineal entre el valor de la primera en
                    q* = 3.5 -- para el caudal Q_lo de ese q*, y bajo Forma 1
                    con H_c(Q_lo) -- y el de la segunda en q* = 4.0

    La tercera rama NO reproduce el HDS-5: la curva tangente del HDS-5 se
    sustituye por una recta, y esa sustitucion es el criterio [C]
    'metodo_transicion_hds5', que se invoca al entrar en la rama (ver el
    docstring del modulo). Las dos ramas extremas si son las ecuaciones
    literales de HDS-5 -- pero de su num. A.2, ecs. (A.1) a (A.3), pags.
    impresas A.1-A.2, NO de la Tabla A.1 (NOR-HDS-03): de esa tabla, que esta
    en la pag. A.8, salen unicamente las constantes K, M, c e Y de cada
    carta.

    El termino Ks*S no se omite DONDE LA ECUACION LO TIENE, que desde C3 no
    es en todas partes: la (A.1) y la (A.3) lo llevan, y la (A.2) NO. Este
    parrafo decia «no se omite» a secas, y era cierto hasta que existio la
    Forma 2 -- en cuya rama no sumergida se omite, y DEBE omitirse --. Ks
    sigue siendo campo obligatorio de `ConstantesHDS5`, porque una carta sin
    el no se puede armar y porque la rama sumergida lo usa siempre, sea cual
    sea la forma.

    `critico` es opcional: si no se pasa, se resuelve aqui con la pieza 1. Se
    admite inyectarlo para no repetir Brent cuando el orquestador ya lo tiene
    (y para poder probar esta pieza sin depender de la anterior).
    """
    _validar_Q_D(Q, seccion)
    _validar_pendiente(S)       # S = 0 se admite: Ks*S = 0 (T-2, HDS-5 3.3.4)

    if critico is None:
        critico = tirante_critico(Q, seccion)

    q_estrella = caudal_adimensional(Q, seccion)
    HW_sobre_D, regimen, transicion, m = _hw_sobre_D_y_pendiente(
        q_estrella, critico, seccion, S, hds5)

    # Una sola vez, despues de las tres ramas, porque la resolucion es la
    # misma. Bajo Forma 2 no sumergida no puede dispararse -- K*(q*)^M > 0
    # siempre para q* > 0 --; en las demas ramas el termino Ks*S entra, y de
    # ahi puede venir el numero negativo. Ver `_resolver_hw_fuera_de_rango`
    # y el docstring del modulo.
    HW_sobre_D, piso = _resolver_hw_fuera_de_rango(
        HW_sobre_D, m, Q=Q, S=S, seccion=seccion, q_estrella=q_estrella,
        hds5=hds5, critico=critico)

    return ControlEntrada(
        HW=HW_sobre_D * seccion.altura,
        HW_sobre_D=HW_sobre_D,
        q_estrella=q_estrella,
        regimen=regimen,
        critico=critico,
        constantes=hds5,
        transicion=transicion,
        piso=piso,
    )


# ---------------------------------------------------------------------------
# Pieza 3 - Control de salida (Sec. 4.3)
# ---------------------------------------------------------------------------

def _fila_del_ke_numerico(criterio_ke: str) -> Optional[str]:
    """
    La clave de fila de la Tabla C.2 de la que sale el ke NUMERICO, o None.

    Declarado en caliente: la fila que `declarar_desde_tabla` registro en
    la procedencia (una declaracion sin procedencia --- `--declarar`,
    `establecer_valor_dinamico` a secas --- no nombra fila y no se le
    inventa). Del archivo: `DeTabla.fila_id` de la resolucion del criterio.
    El import es perezoso porque `declaracion` importa la ventana normativa
    y el censo, que M4 no necesita para calcular.
    """
    if ca.declarado_en_caliente(criterio_ke):
        from src import declaracion as _dec
        procedencia = _dec.procedencia_de(criterio_ke)
        if procedencia is None or not procedencia.filas:
            return None
        return procedencia.filas[0]
    resolucion = ca.CRITERIOS[criterio_ke].resolucion
    return getattr(resolucion, "fila_id", None)


def ke_declarado(criterio_ke: str = CRITERIO_KE
                 ) -> Tuple[str, str, str, float]:
    """
    (fila, agrupacion, bloque, ke) del criterio de perdida de entrada.

    EL BLOQUE VIAJA CON LOS OTROS DOS y no se deduce despues: es lo que
    permite que la memoria diga de que familia de la Tabla C.2 salio el
    coeficiente sin que ningun modulo lo escriba a mano.

    DOS CRITERIOS, DOS FORMAS DE DECLARACION, y la asimetria es deliberada
    (esta razonada en `constantes_normativas.KE_HDS5_C2`):

      * 'ke_entrada' (tubo) declara UN NUMERO, y desde el cierre de C5-02
        los tres rotulos salen de la fila de la que ese numero sale
        (`_fila_del_ke_numerico`): vacios solo si el numero no es la celda
        de ninguna fila nombrada (un ke declarado a secas, o uno que
        «DIFIERE de la celda»).
      * 'ke_entrada_cajon' declara LA CLAVE DE UNA FILA de la Tabla C.2. Se
        declara asi porque en el bloque «Box, Reinforced Concrete» el numero
        NO identifica la fila -- el 0.2 esta en tres, el 0.5 en dos, y tres
        filas comparten el rotulo «Square-edged at crown» --, de modo que un
        numero suelto dejaria a la memoria sin poder decir de donde salio.

    Una clave que no este en la tabla es `DatoInvalidoError` y no un
    `KeyError`: quien la escribio fue el expediente, no el programa.

    SE VALIDA CONTRA EL BLOQUE, NO CONTRA LA TABLA, y la diferencia la
    encontro la auditoria adversarial de C5 midiendo esta misma funcion: con
    `KE_HDS5_C2` entera como dominio, declarar
    «concreto_headwall_square_edge» -- fila del bloque «Pipe, Concrete» --
    devolvia ke = 0.5 sin quejarse, y la memoria lo imprimia como fila de
    cajon. Es NOR-HID-01 exacto, cometido por la guardia escrita para
    cerrarlo, y con el numero que la regla vinculante #11 avisa que coincide.
    El dominio del criterio son las SIETE de `KE_CAJON_C2`.
    """
    valor = ca.valor(criterio_ke)
    if criterio_ke != CRITERIO_KE_CAJON:
        # El NUMERO declarado se valida aqui, en el consumidor: la ventana del
        # criterio defiende la puerta de declaracion y esta guardia defiende
        # lo que llegue por cualquier otra via (EXT-V-02).
        ke = _validar_ke(valor, criterio_ke)
        # Y LA FILA VIAJA CON EL NUMERO (C5-02, cierre del 2026-09-22). El
        # tubo sigue declarando un numero --- es el unico criterio `float`
        # resuelto `de_tabla`, y sobre el se sostienen el editor de E-B, el
        # barrido de PF-3 y `declarar_desde_tabla` ---, pero el numero SALE
        # de una fila: la del archivo esta en `DeTabla.fila_id` de su
        # resolucion, y la de una declaracion en caliente en la procedencia
        # que `declarar_desde_tabla` registro. Los tres rotulos se imprimen
        # SOLO si el numero es la celda de esa fila: un 0.7 declarado sobre
        # la fila del 0.5 «DIFIERE de la celda» (EXT-1) y no puede citarla.
        fila_id = _fila_del_ke_numerico(criterio_ke)
        if fila_id is None:
            return "", "", "", ke
        f = KE_HDS5_C2.get(fila_id)
        if f is None or f["bloque"].startswith("Box"):
            raise DatoInvalidoError(
                criterio_ke, valor=fila_id,
                motivo="la fila de la que se declara el ke del TUBO tiene "
                       "que ser de un bloque «Pipe» de la Tabla C.2 del "
                       f"HDS-5; «{fila_id}» es del bloque "
                       f"«{f['bloque'] if f else 'desconocido'}» (un cajon, "
                       "o una fila que la tabla no tiene). Es la simetrica "
                       "de NOR-HID-01: el numero puede coincidir y la cita "
                       "seria falsa",
            )
        if not abs(f["ke"] - ke) <= TOL_UMBRAL_NORMATIVO:
            return "", "", "", ke
        return f["fila"], f["agrupacion"], f["bloque"], ke
    if not isinstance(valor, str) or valor not in KE_CAJON_C2:
        raise DatoInvalidoError(
            criterio_ke, valor=valor,
            motivo="se espera la CLAVE de una fila del bloque «Box, "
                   "Reinforced Concrete» de la Tabla C.2 del HDS-5, no un "
                   "coeficiente ni una fila de otro bloque: en ese bloque el "
                   "numero no identifica la fila, y el num. A.3 prohibe "
                   "cruzar coeficientes entre geometrias. Claves admitidas: "
                   + ", ".join(sorted(KE_CAJON_C2)),
        )
    fila = KE_HDS5_C2[valor]
    return fila["fila"], fila["agrupacion"], fila["bloque"], fila["ke"]


def ke_de_fila(fila_id: str) -> Tuple[str, str, str, float]:
    """
    --- generalizar-opciones-obra --- (fila, agrupacion, bloque, ke) de una
    fila de la Tabla C.2 del HDS-5 (`KE_HDS5_C2`), la de la embocadura de una
    alternativa de la obra. Una clave que la tabla no tiene es
    `DatoInvalidoError`.
    """
    fila = KE_HDS5_C2.get(fila_id)
    if fila is None:
        raise DatoInvalidoError(
            "ke_fila_c2", valor=fila_id,
            motivo="no es una fila de la Tabla C.2 del HDS-5 transcrita al "
                   "registro (`KE_HDS5_C2`)")
    return fila["fila"], fila["agrupacion"], fila["bloque"], fila["ke"]


def perdida_carga(V: float, R: float, n: float, L: float,
                  ke: Optional[float] = None,
                  criterio_ke: str = CRITERIO_KE) -> float:
    """
    H = (1 + ke + K_friccion*n^2*L/R^(4/3)) * V^2/(2g), Sec. 4.3, en SI.

    K_friccion es `constantes_normativas.K_FRICCION_SI` = 19.63, la
    conversion SI que HDS-5 declara para su K = 29 del sistema ingles. Usar
    el 29 en metrico no falla ruidosamente: devuelve numeros plausibles y
    equivocados. Ver CP-8 y `test_constante_friccion_es_SI_no_imperial`.

    Los tres sumandos del parentesis son, en orden: carga de velocidad,
    perdida de entrada y perdida por friccion. `ke` sale del criterio
    'ke_entrada' [C] (0.5 para tubo a ras del muro) si no se pasa explicito.

    Toma V y R como argumentos sueltos, sin decidir de que seccion salen: esa
    decision es del criterio 'geometria_control_salida' y la aplica
    `control_salida()`. Asi esta funcion es exactamente la ecuacion de
    Sec. 4.3 y nada mas, que es lo que contrasta CP-8.
    """
    _validar_positivo("V", V, "la velocidad debe ser positiva")
    _validar_positivo("R", R, "el radio hidraulico debe ser positivo")
    _validar_positivo("n", n, "el coeficiente de Manning debe ser positivo")
    _validar_positivo("L", L, "la longitud del conducto debe ser positiva")

    if ke is None:
        # Se desempaqueta por posicion y no por indice: los tres rotulos no
        # los usa esta funcion -- son de la memoria, y los guarda
        # `control_salida` --, y un `[3]` suelto es un literal sin nombre.
        *_, ke = ke_declarado(criterio_ke)
    ke = _validar_ke(ke, "ke")

    friccion = K_FRICCION_SI * n ** 2 * L / R ** (4 / 3)  # literal-ok: exponente 4/3 de Sec. 4.3
    return (1 + ke + friccion) * V ** 2 / (2 * G)


def _geometria_de_referencia(Q: float, seccion: Seccion) -> Tuple[float, float]:
    """
    (V, R) de la seccion con la que se evalua Sec. 4.3, segun el criterio
    'geometria_control_salida' [C]. Hoy: seccion LLENA.

    NI A NI R SE ESCRIBEN AQUI, y desde C5 este docstring tampoco los escribe:
    decia "V = Q/(pi*D^2/4), R = D/4", que es la aritmetica de un tubo y de
    ningun marco (para el de 2.00 x 1.50 m el R lleno es B*H/(2*(B+H)) =
    0.4286 m, no H/4). Los dos salen de la seccion -- `area_llena` y
    `radio_hidraulico_lleno` --, que es exactamente lo que permite que el
    mismo criterio gobierne las dos formas. Ver la justificacion completa en
    criterios_adoptados.py.
    """
    seleccion = ca.valor(CRITERIO_GEOMETRIA_SALIDA)
    if seleccion != "seccion_llena":
        raise DatoInvalidoError(
            CRITERIO_GEOMETRIA_SALIDA, valor=seleccion,
            motivo="M4 solo implementa la seccion llena de Sec. 4.3. Una "
                   "seccion de referencia distinta exige programar el "
                   "procedimiento de barril parcialmente lleno de HDS-5",
        )
    A = seccion.area_llena
    return Q / A, seccion.radio_hidraulico_lleno


def h_o_aproximacion(TW: float, y_c: float, D: float) -> float:
    """
    h_o = max(TW, (y_c + D)/2): el tirante de salida de la aproximacion de la
    Sec. 4.3 (HDS-5 3.a ed., num. 3.3.3, pag. impresa 3.24; cita
    HDS5_3ED.3.3.3#HO_1_2D). Una sola expresion para los dos que la usan:
    `control_salida`, que forma con ella el HW, y `perfil_lamina`, que la
    resta del HW para formar H + y_salida - S·L con el MISMO H (perfil-hy8).
    """
    return max(TW, (y_c + D) / 2)


def metodo_control_salida() -> str:
    """
    --- perfil-hy8 (fichas EA-03 y T11-04) --- El valor del criterio
    'metodo_control_salida' [A]: `METODO_SALIDA_APROXIMACION` (la
    aproximacion h_o con las reglas de E-A), `METODO_SALIDA_PERFIL` (el
    perfil de la lamina en todo el rango; HDS-5 num. 3.5.3, pag. impresa
    3.39, cita HDS5_3ED.3.5.3#OPCIONES) o, desde hidraulica-envolvente,
    `METODO_SALIDA_ENVOLVENTE` (las dos y la mayor, paso 4.3e). Se valida
    aqui, en el consumidor, como el ke (EXT-V-02): la ventana defiende la
    puerta de declaracion y esta guardia lo que llegue por cualquier otra via.
    """
    valor = ca.valor(CRITERIO_METODO_SALIDA)
    if valor not in METODOS_CONTROL_SALIDA:
        raise DatoInvalidoError(
            CRITERIO_METODO_SALIDA, valor=valor,
            motivo="se espera uno de los metodos de control de salida --los "
                   "dos que HY-8 ofrece (HDS-5 num. 3.5.3) o su envolvente--: "
                   + ", ".join(METODOS_CONTROL_SALIDA))
    return valor


def control_salida(Q: float, seccion: Seccion, S: float, L: float, TW: float,
                   n: float, ke: Optional[float] = None,
                   critico: Optional[TiranteCritico] = None,
                   criterio_ke: str = CRITERIO_KE,
                   ke_fila_c2: str = "",
                   embocadura: str = "") -> ControlSalida:
    """
    Carga a la entrada bajo control de salida (Sec. 4.3):

        HW = H + h_o - S*L
        H  = (1 + ke + 19.63*n^2*L/R^(4/3)) * V^2/(2g)
        h_o = max(TW, (y_c + D)/2)

    `TW` es el tirante en el cuerpo receptor durante la avenida, en metros
    sobre el fondo de la SALIDA (no una cota): quien lo calcula es el modulo
    que resuelva Manning en el receptor, y mientras el criterio 'TW_receptor'
    siga vacio, quien lo pasa debe declarar con que escenario lo obtuvo. Se
    admite TW = 0 (salida libre); un TW negativo es DatoInvalidoError.

    `n` es el de la rama de CAPACIDAD (n_max, Sec. 4.1): HW es una carga, y la
    regla de doble n manda el n mayor -- mas friccion, mas H, mas remanso --
    del lado conservador de la inundacion. `resolver_control()` lo toma solo
    de `material.n_para_capacidad`; aqui se recibe explicito para poder
    probar la pieza aislada.

    El resultado puede salir negativo en un conducto largo y empinado, donde
    S*L supera a H + h_o. No es un error: significa que el control de salida
    no impone carga alguna a la entrada, y por eso siempre pierde frente al
    control de entrada en `hw_gobernante()`.

    --- generalizar-opciones-obra --- `ke_fila_c2` es la fila de la Tabla
    C.2 de la embocadura de una ALTERNATIVA de la obra (`Material.
    ke_fila_c2`), con su rotulo en `embocadura`: el ke sale de esa fila y no
    del criterio, porque la embocadura la eligio la obra o la busqueda. Vacia,
    el ke es el del criterio de siempre.
    """
    _validar_Q_D(Q, seccion)
    _validar_pendiente(S)       # S = 0 se admite: S*L = 0 (T-2, HDS-5 3.3.4)
    _validar_positivo("L", L, "la longitud del conducto debe ser positiva")
    # `not TW >= 0` y no `TW < 0` (PC-05, forma MAT-D13): un TW = NaN pasaba
    # y HW salia NaN.
    if not TW >= 0:
        raise DatoInvalidoError("TW", valor=TW,
                                motivo="el tirante en el receptor no puede ser "
                                       "negativo (TW = 0 es salida libre)")

    if critico is None:
        critico = tirante_critico(Q, seccion)

    V, R = _geometria_de_referencia(Q, seccion)
    # Se resuelve UNA vez y se guarda: el numero que entra en H y el que la
    # memoria imprime tienen que ser el mismo objeto, no dos lecturas.
    if ke_fila_c2:
        ke_fila, ke_agrupacion, ke_bloque, ke_valor = ke_de_fila(ke_fila_c2)
        criterio_ke = ""
    else:
        ke_fila, ke_agrupacion, ke_bloque, ke_valor = ke_declarado(
            criterio_ke)
    if ke is not None:
        # `ke` explicito es la via de los tests de la pieza aislada y de CP-8:
        # gana sobre el criterio y se declara como lo que es, sin procedencia
        # de tabla.
        ke_valor, ke_fila, ke_agrupacion, ke_bloque = ke, "", "", ""
    H = perdida_carga(V=V, R=R, n=n, L=L, ke=ke_valor)

    h_o_geometrico = (critico.y_c + seccion.altura) / 2
    h_o = h_o_aproximacion(TW, critico.y_c, seccion.altura)
    caida = S * L
    HW = H + h_o - caida
    if not math.isfinite(HW):
        # GUARDIA DE FINITUD A LA SALIDA (PC-05, patron SIS-G-01). Cada dato
        # paso su validacion -- un L o un TW infinitos son positivos -- y es
        # la aritmetica que los combina la que no cabe: H crece con L, h_o
        # con TW, y la resta H + h_o - S*L puede dar inf o nan. El mensaje
        # nombra el PAR, como MAT-D13: no hay umbral que reparta la culpa.
        raise LimiteNumericoError(
            "HW", valor=HW,
            motivo=f"el control de salida (Sec. 4.3) no da una carga finita "
                   f"con el par (L = {L!r} m, TW = {TW!r} m): H = {H!r}, "
                   f"h_o = {h_o!r}, S*L = {caida!r}. Cada dato cumple su "
                   "validacion por separado; lo que no cabe en un numero es "
                   "la operacion que los combina. Sin esta guardia el HW "
                   "seguiria hasta la memoria y el informe imprimiria un "
                   "diagnostico entero sobre un numero que no lo es",
        )

    # Las dos condiciones de uso que HDS-5 pone a h_o y que SI se pueden
    # evaluar (num. 3.3.3, pag. impresa 3.24; NOR-HDS-05). No lanzan AQUI: la
    # pieza calcula y marca; la de 0.75 la convierte en `Bloqueo` «metodo no
    # evaluable» la corrida, leyendo la bandera ya filtrada por control
    # gobernante que `resolver_control` deja en `ResultadoHidraulico` (EXT-3).
    # Ver `constantes_normativas.H_O_CONDICION_APLICACION`.
    HW_sobre_D = HW / seccion.altura

    return ControlSalida(
        HW=HW,
        H=H,
        h_o=h_o,
        TW=TW,
        caida=caida,
        V=V,
        R=R,
        ahogado_por_TW=TW > h_o_geometrico,
        critico=critico,
        ke=ke_valor,
        ke_criterio="" if ke is not None else criterio_ke,
        ke_embocadura="" if ke is not None or not ke_fila_c2 else embocadura,
        ke_fila=ke_fila,
        ke_agrupacion=ke_agrupacion,
        ke_bloque=ke_bloque,
        HW_sobre_D=HW_sobre_D,
        h_o_fuera_de_rango=HW_sobre_D < H_O_HW_SOBRE_D_MIN,
        h_o_requiere_cautela=HW_sobre_D < H_O_HW_SOBRE_D_CAUTELA,
    )


# ---------------------------------------------------------------------------
# Pieza 4 - Cual de los dos gobierna
# ---------------------------------------------------------------------------

def _procedencia_ke(salida: ControlSalida) -> str:
    """
    De donde salio el ke que entro en H, escrito para el revisor.

    TRES REDACCIONES Y NO DOS, porque hay tres situaciones reales: el ke que
    llega por una clave de fila de la Tabla C.2 (el marco), el que llega como
    numero declarado en un criterio (el tubo) y el que llega explicito por
    argumento (los casos patron y los tests de la pieza suelta). Confundir el
    tercero con el segundo pondria en la memoria una cita de criterio que la
    corrida no leyo.

    --- generalizar-opciones-obra --- Y UNA CUARTA: el ke de la fila de la
    Tabla C.2 que corresponde a la embocadura de la alternativa de la obra
    (`ke_embocadura`), que no es la de ningun criterio.
    """
    if salida.ke_embocadura:
        return (f"fila «{salida.ke_fila}» bajo el rotulo de agrupacion "
                f"«{salida.ke_agrupacion}» del bloque «{salida.ke_bloque}» de "
                f"la Tabla C.2 del HDS-5 (pag. impresa C.6): la de la "
                f"embocadura de la alternativa de la obra "
                f"({salida.ke_embocadura}), no la de un criterio")
    if not salida.ke_criterio:
        return ("coeficiente pasado explicito a `control_salida`: esta "
                "corrida NO lo leyo de ningun criterio")
    if not salida.ke_fila:
        # Dos casos reales y un solo texto que no miente en ninguno: el ke
        # se declaro nombrando una fila cuya celda NO es este numero (la
        # nota que `declarar_desde_tabla` exige va en el bloque 3), o se
        # declaro sin nombrar fila (`--declarar`, `establecer_valor_dinamico`)
        # y entonces no hay procedencia registrada que citar: se dice.
        return (f"criterio '{salida.ke_criterio}', declarado como NUMERO sin "
                "fila de la Tabla C.2 que lo respalde: o la fila nombrada al "
                "declararlo tiene otra celda (la nota que lo explica esta en "
                "el bloque 3 de esta memoria), o se declaro sin nombrar fila "
                "y esta memoria no tiene procedencia que citar")
    # EL BLOQUE SE LEE DE LA TABLA, NO SE CABLEA. Esta linea decia
    # «del bloque «Box, Reinforced Concrete»» como literal, de modo que
    # imprimia esa procedencia CUALQUIERA que fuese la fila declarada -- y
    # `ke_declarado` aceptaba entonces filas de tubo (ver su docstring) --.
    # Un texto de procedencia que no puede desmentirse no es una procedencia.
    return (f"criterio '{salida.ke_criterio}': fila «{salida.ke_fila}» bajo "
            f"el rotulo de agrupacion «{salida.ke_agrupacion}» del bloque "
            f"«{salida.ke_bloque}» de la Tabla C.2 del HDS-5 (pag. "
            f"impresa C.6). Los dos rotulos van juntos a proposito: tres "
            f"filas del bloque se imprimen con el mismo texto y distinto "
            f"coeficiente")


def criterio_ke_de(material: Material) -> str:
    """
    Cual de los dos criterios de ke le toca a este material (regla #11).

    NO ES GEOMETRIA, y por eso no rompe la ceguera de forma que C1 y C4
    dejaron: M4 no calcula nada distinto segun la respuesta -- la ecuacion de
    `perdida_carga` es la misma -- ni le pregunta a la seccion por sus
    dimensiones. Lo que elige es DE QUE FILA DE QUE TABLA sale un coeficiente
    declarado, y esa eleccion la manda la familia del catalogo: la Tabla C.2
    de HDS-5 tiene bloques separados para «Pipe, Concrete» y para «Box,
    Reinforced Concrete», y el num. A.3 prohibe cruzarlos.

    LA TRAMPA, POR SI ALGUIEN PIENSA EN SIMPLIFICARLO: para la embocadura que
    la Sec. 9.1 adopta -- cabezal a ras, sin aletas -- las dos filas valen
    0.5. Un `ke` unico daria el mismo numero y la cita seria falsa, y como
    acierta por casualidad no fallaria nunca de forma ruidosa. En cuanto la
    embocadura declare aletas deja de coincidir: 0.4, 0.5 o 0.7 segun el
    angulo.
    """
    return (CRITERIO_KE_CAJON if material.forma is FormaSeccion.RECTANGULAR
            else CRITERIO_KE)


def hw_gobernante(entrada: ControlEntrada, salida: ControlSalida,
                  perfil: Optional[PerfilLamina] = None
                  ) -> Tuple[float, ControlGobernante]:
    """
    HW de diseno y control que lo produce (Sec. 4.2 y 4.3): el MAYOR de los
    dos. Cada control es una restriccion independiente sobre la misma
    estructura y la que exige mas carga es la que manda.

    Devuelve el par, nunca el maximo a secas: los dos numeros pueden estar a
    centimetros y el remedio de cada caso es distinto -- si gobierna la
    entrada se trabaja la embocadura o el diametro; si gobierna la salida,
    el problema esta aguas abajo (TW del receptor) y agrandar el tubo puede
    no mover el HW.

    Empate: se devuelve ENTRADA cuando la diferencia cae dentro de
    TOL_UMBRAL_NORMATIVO. No es una decision de calculo -- el HW es el mismo
    numero por ambos caminos, hasta la millonesima de milimetro -- sino la
    etiqueta con la que se reporta ese numero.

    CON `perfil` (E-A) EL HW DE SALIDA QUE COMPITE ES EL EFECTIVO
    (`PerfilLamina.HW_efectivo_m`): la aproximacion de la Sec. 4.3 mientras
    HW_aprox/D >= 0.75 --la pag. 3.12 del HDS-5 la avala hasta ahi-- y el
    remanso por debajo, donde la fuente dice que la aproximacion «should not
    be used» y que «backwater calculations are required». Y cuando bajo 0.75
    el remanso NO alcanza la entrada --la S1 corta y_c antes, o tiene
    longitud cero en un barril supercritico con TW <= y_c-- el control de
    salida no impone carga alguna y gobierna la ENTRADA (Section 3.5.1: la S1
    se usa «if the S1 curve extends to the face of the culvert»). Es lo que
    deshace la circularidad de la aproximacion: hasta E-A el caso (b) del
    dictamen se clasificaba como control de salida con un h_o que la fuente
    prohibe usar ahi. Sin `perfil` --la pieza aislada y los tests de antes
    de E-A-- compara la aproximacion, como siempre.
    """
    HW_salida = salida.HW if perfil is None else perfil.HW_efectivo_m
    if HW_salida is not None and HW_salida > entrada.HW + TOL_UMBRAL_NORMATIVO:
        return HW_salida, ControlGobernante.SALIDA
    return entrada.HW, ControlGobernante.ENTRADA


# ---------------------------------------------------------------------------
# Pieza 5 - Regimen del barril y velocidad de salida (HDS-5 3.1.6; EXT-3)
# ---------------------------------------------------------------------------

class _RegimenYSalida(NamedTuple):
    """Lo que la pieza 5 entrega a `ResultadoHidraulico` y al paso F4.REGIMEN."""
    regimen: RegimenBarril
    V_llena: float          # m/s - Q_celda / A_llena
    y_salida: float         # m   - tirante de registro a la salida
    V_salida: Magnitud      # m/s - con su procedencia
    borde: Optional[TiranteDeBorde] = None   # T8-08: la lectura de HEC-14
    cota_inferior: bool = False              # V_salida quedo en la critica
    por_el_perfil: Optional[SalidaPorElPerfil] = None   # velocidad-salida-perfil


class VelocidadDeSalida(NamedTuple):
    """
    Lo que devuelve `velocidad_de_salida`. Hasta el cierre de T8-08 era el
    par (V_salida, y_salida); `borde` y `cota_inferior` son los dos datos que
    la primera viñeta de HDS-5 3.1.6 sumo al leer el tirante de borde.
    """
    V_salida: Magnitud      # m/s - con su procedencia
    y_salida: float         # m   - tirante de REGISTRO a la salida
    borde: Optional[TiranteDeBorde] = None
    cota_inferior: bool = False


# ---------------------------------------------------------------------------
# --- T8-08 --- El tirante de borde de HEC-14 (num. 3.1.3, Figuras 3.3 y 3.4)
# ---------------------------------------------------------------------------

def _en_la_columna(curvas: dict, columna: int, q: float) -> Optional[float]:
    """
    yo/D en UNA abscisa de la reticula para el valor `q` de la familia:
    lineal entre las dos curvas DIBUJADAS en esa abscisa que lo rodean, o la
    propia curva si `q` es una. Si una curva no esta dibujada en la columna
    (celda `None`) se interpola entre sus vecinas que si lo estan --lo que
    la figura dibuja, sin la curva que falta--; si no hay curva dibujada a
    los dos lados, no hay lectura (`None`): no se extrapola.
    """
    dibujadas = [(valor, celdas[columna]) for valor, celdas in curvas.items()
                 if celdas[columna] is not None]
    for valor, celda in dibujadas:
        if abs(valor - q) < TOL_UMBRAL_NORMATIVO:
            return celda
    debajo = [par for par in dibujadas if par[0] < q]
    encima = [par for par in dibujadas if par[0] > q]
    if not debajo or not encima:
        return None
    (q0, y0), (q1, y1) = debajo[-1], encima[0]
    return y0 + (y1 - y0) * (q - q0) / (q1 - q0)


def _leer_figura(curvas: dict, q: float, TW_sobre_D: float, figura: str,
                 grupo: str) -> Tuple[Optional[float], str]:
    """
    (yo/D, motivo) leido de la familia de curvas: lineal en `q` dentro de
    cada una de las dos abscisas de la reticula que rodean a TW/D, y lineal
    en TW/D entre ellas. Es la lectura del PROYECTO de una figura: la fuente
    no dice como se interpola entre curvas, y lo lineal entre dos lineas de
    0.1 en TW/D y 0.5 en el grupo es lo que un lector hace a ojo. Fuera de la
    figura no se extrapola: (None, por que).
    """
    abscisas = HEC14_BORDE_TW_SOBRE_D
    valores = tuple(curvas)
    if not (abscisas[0] - TOL_UMBRAL_NORMATIVO <= TW_sobre_D
            <= abscisas[-1] + TOL_UMBRAL_NORMATIVO):
        return None, (f"TW/D = {TW_sobre_D:.3f} cae fuera del eje de la "
                      f"Figura {figura} de HEC-14 ({abscisas[0]:g} a "
                      f"{abscisas[-1]:g})")
    if not (valores[0] - TOL_UMBRAL_NORMATIVO <= q
            <= valores[-1] + TOL_UMBRAL_NORMATIVO):
        return None, (f"{grupo} = {q:.3f} cae fuera de la familia de curvas "
                      f"de la Figura {figura} de HEC-14 ({valores[0]:g} a "
                      f"{valores[-1]:g}): la figura no lo cubre y no se "
                      "extrapola")
    j = max(i for i, x in enumerate(abscisas)
            if x <= TW_sobre_D + TOL_UMBRAL_NORMATIVO)
    if j == len(abscisas) - 1 \
            or abs(TW_sobre_D - abscisas[j]) < TOL_UMBRAL_NORMATIVO:
        columnas = ((j, 1.0),)
    else:
        t = (TW_sobre_D - abscisas[j]) / (abscisas[j + 1] - abscisas[j])
        columnas = ((j, 1 - t), (j + 1, t))
    total = 0.0
    for columna, peso in columnas:
        celda = _en_la_columna(curvas, columna, q)
        if celda is None:
            return None, (f"en TW/D = {abscisas[columna]:g} la Figura "
                          f"{figura} de HEC-14 no dibuja curva a los dos "
                          f"lados de {grupo} = {q:.3f}: no hay lectura y no "
                          "se extrapola")
        total += peso * celda
    return total, ""


def tirante_de_borde(*, Q_celda: float, seccion: Seccion, TW: float,
                     y_c: float) -> TiranteDeBorde:
    """
    El tirante de BORDE a la salida (brink depth), HEC-14 num. 3.1.3 (pag.
    impresa 3-3, PDF 34), Figura 3.3 (marco, pag. impresa 3-5, PDF 36) y
    Figura 3.4 (tubo, pag. impresa 3-6, PDF 37):

        yo/D = f(TW/D, KuQ/D^2.5)        tubo,   Ku = 1.811 (SI)
        yo/D = f(TW/D, KuQ/(B·D^1.5))    marco,  B y D de UNA celda

    «The flow goes through critical depth upstream of the outlet when the
    tailwater elevation is below the critical depth elevation in the
    culvert. Figures 3.3 and 3.4 may be used to determine outlet brink
    depths for rectangular and circular sections» (citas HEC14.3.1.3#BORDE y
    #FIGURAS). Las dos familias de curvas estan LEIDAS POR IMAGEN y
    transcritas en el registro (tablas HEC14.F3_3 y HEC14.F3_4, tolerancia
    de lectura `tolerancias.TOL_LECTURA_FIGURA_HEC14`); aqui se interpolan
    (`_leer_figura`).

    SIN LECTURA (`y_o` None, con `motivo`), y no se extrapola:
      * la forma no es circular ni rectangular: la fuente acepta entonces el
        critico («not conservative, but is acceptable», cita
        HEC14.3.1.3#OTRAS_FORMAS);
      * TW/D o el grupo de caudal fuera de la figura, o sin curva dibujada a
        los dos lados;
      * la lectura no queda bajo `y_c`: la fuente dice «critical depth is
        larger than brink depth», y las curvas de trazo discontinuo de la
        Figura 3.4 lo contradicen arriba (la de 6.0 da 0.973 D en descarga
        libre, sobre un critico de 0.955 D). Esa lectura no se usa.

    Quien llama decide cuando aplica (control de salida con el TW bajo el
    critico, pendiente suave u horizontal: `velocidad_de_salida`).
    """
    D = seccion.altura
    TW_sobre_D = TW / D
    if isinstance(seccion, SeccionCircular):
        figura, curvas, grupo = "3.4", HEC14_BORDE_CIRCULAR, "KuQ/D^2.5"
        q = HEC14_KU_BORDE_SI * Q_celda / D ** HEC14_BORDE_EXPONENTE_CIRCULAR
    elif isinstance(seccion, SeccionRectangular):
        figura, curvas, grupo = "3.3", HEC14_BORDE_RECTANGULAR, "KuQ/(B·D^1.5)"
        q = HEC14_KU_BORDE_SI * Q_celda / (
            seccion.B * D ** HEC14_BORDE_EXPONENTE_RECTANGULAR)
    else:
        return TiranteDeBorde(
            figura=None, caudal_adimensional=None, TW_sobre_D=TW_sobre_D,
            y_o=None,
            motivo="HEC-14 da el tirante de borde solo para las secciones "
                   "rectangular y circular (Figuras 3.3 y 3.4); para las "
                   "demas lo aproxima con el critico, «not conservative, but "
                   "is acceptable» (num. 3.1.3)")
    yo_sobre_D, motivo = _leer_figura(curvas, q, TW_sobre_D, figura, grupo)
    if yo_sobre_D is None:
        return TiranteDeBorde(figura=figura, caudal_adimensional=q,
                              TW_sobre_D=TW_sobre_D, y_o=None, motivo=motivo)
    y_o = yo_sobre_D * D
    if not y_o < y_c - TOL_UMBRAL_NORMATIVO:
        return TiranteDeBorde(
            figura=figura, caudal_adimensional=q, TW_sobre_D=TW_sobre_D,
            y_o=None,
            motivo=f"la Figura {figura} de HEC-14 da un borde de {y_o:.3f} m "
                   f"que no queda bajo el tirante critico ({y_c:.3f} m), "
                   "contra la frase de la fuente «critical depth is larger "
                   "than brink depth» (zona de curvas de trazo discontinuo): "
                   "esa lectura no se usa")
    return TiranteDeBorde(figura=figura, caudal_adimensional=q,
                          TW_sobre_D=TW_sobre_D, y_o=y_o)


def regimen_del_barril(TW: float, seccion: Seccion) -> RegimenBarril:
    """
    LLENO si la salida esta sumergida, TW >= D; PARCIALMENTE_LLENO si no
    (v8 §1.3 y §4.1, enmendadas en EXT-0; HDS-5 3.1.6, pag. impresa 3.18:
    «Total barrel area is used when the tailwater exceeds the top of the
    barrel»).

    La v8 escribe «TW >= D, o HW >= D con la salida sumergida»: la segunda
    clausula esta contenida en la primera (salida sumergida ES TW >= D), y por
    eso aqui hay una condicion y no dos. Lo que NO hace esta funcion es decir
    cuanto llena un barril con TW < D: eso exige el perfil de la lamina de agua
    (HDS-5 3.1.4, tipos 6 y 7) y se declara pendiente, no se estima. Forma
    MAT-D13: condicion en positivo y negada, con tolerancia nombrada.

    NO MIRA EL CONTROL, Y ESO ES UNA DISCREPANCIA DECLARADA CON LA FUENTE
    PRIMARIA (HDS-5 3.1.3, pag. impresa 3.2, `HDS5_3ED.3.1.3#SUMERGENCIA`):
    bajo control de ENTRADA la sumergencia de la salida «does not assure
    outlet control», el tramo de aguas arriba es supercritico y un resalto
    llena el barril hacia la salida. LLENO aqui significa lo que V1 y V2
    necesitan --la salida y el tramo aguas abajo del resalto van llenos, sin
    borde libre y a la velocidad Q/A_llena, la menor del barril--, no «flujo a
    presion en toda la longitud», que es lo que la v8 §1.3 dice a secas y por
    lo que el defecto queda reportado contra ella (`modelos.RegimenBarril`).
    """
    if not TW < seccion.altura - TOL_UMBRAL_NORMATIVO:
        return RegimenBarril.LLENO
    return RegimenBarril.PARCIALMENTE_LLENO


def velocidad_de_salida(*, Q_celda: float, seccion: Seccion, TW: float,
                        critico: TiranteCritico,
                        normal: Union[TiranteNormal, SinTiranteNormal],
                        control: ControlGobernante,
                        por_el_perfil: Optional[SalidaPorElPerfil] = None
                        ) -> VelocidadDeSalida:
    """
    (V_salida, y_salida, borde, cota_inferior) por HDS-5 3.1.6: la velocidad
    a la SALIDA del conducto, que es la que dimensiona la proteccion de la
    Fase 6 (PC-04).

    Control de SALIDA (pag. impresa 3.18): el area es la de la seccion al
    tirante que fija el TW -- el critico si TW < y_c, el TW si y_c <= TW < D,
    la seccion entera si TW >= D --, o sea min(D, max(TW, y_c)). No lleva n:
    es Q entre un area, y por eso no entra en la regla de doble n.

    Control de ENTRADA (pag. impresa 3.24, «The velocity at normal depth is
    assumed to be the outlet velocity»): la del tirante normal. De sus dos
    ramas se toma la de n MINIMO, `V_erosion`, la estimacion ALTA: d50 crece
    con V^2 y el techo es el lado conservador de una proteccion. Desde VE-2
    es la velocidad del tirante normal RESUELTO con n_min, Q_celda/A(y_n), y
    no la de n_min sobre el tirante de n_max (HEC-14 num. 3.2.2, pag.
    impresa 3-7, y su ejemplo de la 3-8, un tirante por cada n). El tirante
    que se devuelve es el de registro, el de n_max: ver `ResultadoHidraulico.
    y_salida_m`. Es lo que M6 recibia siempre hasta EXT-3, tambien bajo
    control de salida, donde en pendiente suave con salida libre la velocidad
    a y_c es MAYOR (1.508 vs 1.184 m/s en el caso del dictamen, medido con la
    formula anterior a VE-2) y la piedra salia chica.

    BARRIL HORIZONTAL (T-2, INF-5.1.6): con S = 0 no hay tirante normal
    (`normal` es un `SinTiranteNormal`), y la regla de la pag. 3.24 no se
    puede aplicar aunque el mayor HW sea el de la entrada. Se aplica la de la
    pag. 3.18 --el area al tirante min(D, max(TW, y_c))--, que es ademas la
    que describe el flujo: sobre un fondo horizontal la lamina es subcritica
    y baja hacia la salida, donde pasa por el tirante critico o por el TW.
    El paso lo dice en su procedencia.

    --- T8-08 --- PRIMERA VIÑETA: EL BORDE Y NO EL CRITICO. Con el TW bajo
    el critico, HEC-14 num. 3.1.3 dice que el flujo pasa por el critico
    AGUAS ARRIBA de la salida, y en el borde el tirante es menor y la
    velocidad mayor. El area es la del tirante de BORDE de las Figuras 3.3
    (marco) y 3.4 (tubo), «on Horizontal and Mild Slopes» (`tirante_de_borde`),
    y se lee si el barril es horizontal o si con n MAXIMO el tirante normal
    no queda bajo el critico (pendiente suave). Donde no hay lectura --otra
    forma, fuera de la figura, una lectura que no queda bajo el critico-- el
    area sigue siendo la critica, con el permiso de la fuente («not
    conservative, but is acceptable», pag. 3-3), y la velocidad es una COTA
    INFERIOR: `cota_inferior` True, que la Fase 6 lee para no concluir el
    contraste con la Tabla Nº 11. El tirante que se devuelve sigue siendo el
    critico, el de REGISTRO del barril (`ResultadoHidraulico.y_salida_m`).

    --- T8-09 --- Y LA MAYOR CON `V_erosion` (decision del dueño, la regla
    del maximo). El control se decide con las cargas de la rama de n MAXIMO;
    si con n MINIMO el tirante normal es supercritico, la estimacion ALTA de
    la velocidad de salida es la del tirante normal de n minimo, que es la
    que entra bajo control de entrada. En la primera viñeta, entonces,
    V_salida = max(V_borde o V_critica, V_erosion). Fuera de la banda
    --n minimo tambien subcritico-- V_erosion es menor que la critica y el
    maximo no cambia nada. El HDS-5 no lo trata porque no usa doble n.

    --- velocidad-salida-perfil (2026-12-05) --- CON EL PERFIL COMO METODO
    (`por_el_perfil`, que `resolver_control` arma solo con el criterio
    'metodo_control_salida' = `perfil_hy8`, control de ENTRADA y barril con
    pendiente) la velocidad bajo control de entrada sale del perfil de la
    lamina en el barril, como en la opcion de perfiles de HY-8: la de la
    rama de n MINIMO de `salida_por_el_perfil` (la S2 desde el critico de la
    entrada hasta la salida, el normal si lo alcanza antes, el TW si el
    resalto queda dentro), y el tirante que se devuelve es el de la rama de
    n MAXIMO, el de registro. Si con n minimo no hay S2 (el normal no queda
    bajo el critico) la lamina del barril es subcritica y la seccion de
    salida se resuelve con la regla de control de salida de abajo, que es la
    misma que el perfil subcritico de HY-8 usa en la salida.
    """
    horizontal = isinstance(normal, SinTiranteNormal)
    prefijo_entrada = ""
    if (control is ControlGobernante.ENTRADA and not horizontal
            and por_el_perfil is not None):
        if por_el_perfil.diseno.frontera != FRONTERA_SIN_S2:
            return VelocidadDeSalida(Magnitud(
                "V_salida", por_el_perfil.diseno.V_salida_m_s, "m/s",
                _procedencia_por_el_perfil(por_el_perfil, seccion.altura),
                cifras=CIFRAS_MAGNITUD), por_el_perfil.registro.y_salida_m)
        prefijo_entrada = (
            f"Bajo control de ENTRADA con el perfil como metodo (criterio "
            f"'{CRITERIO_METODO_SALIDA}' = {METODO_SALIDA_PERFIL}): con n "
            f"MINIMO {_como_termina(por_el_perfil.diseno, y_c=critico.y_c, D=seccion.altura)}; "
            "la lamina del barril es subcritica y la seccion de salida se "
            "resuelve como la de control de salida. ")
    elif control is ControlGobernante.ENTRADA and not horizontal:
        salida_llena = ("" if TW < seccion.altura - TOL_UMBRAL_NORMATIVO else
                        ". Con el TW sobre la clave la seccion de SALIDA va "
                        "llena tras el resalto (HDS-5 3.1.3, Fig. 3.1C/D) y la "
                        "velocidad real alli seria Q_celda/A_llena, menor: se "
                        "conserva la del tirante normal como techo declarado, "
                        "porque el 3.1.6 no da la regla para ese caso y d50 "
                        "crece con V^2")
        # --- VE-2 (decision (b)) --- LA VELOCIDAD ES LA DEL TIRANTE NORMAL
        # DE n_min, CON SU PROPIO TIRANTE: V_erosion = Q_celda / A(y_n con
        # n_min), y la procedencia lo nombra. El tirante que se devuelve como
        # `y_salida` sigue siendo el normal de REGISTRO, el de n_max: la
        # regla de doble n da el tirante con n maximo y la velocidad con n
        # minimo (ficha VE2-B, que dice quien lee ese tirante).
        return VelocidadDeSalida(Magnitud(
            "V_salida", normal.V_erosion, "m/s",
            "HDS-5 num. 3.3.2 (pag. impresa 3.24) y 3.1.6: bajo control de "
            "ENTRADA la velocidad a la salida es la del tirante normal; HEC-14 "
            "num. 3.2.2 (pag. impresa 3-7) la calcula con Manning a tirante "
            "normal. De las dos ramas de n (Sec. 4.1) se toma la de n MINIMO, "
            "V_erosion, la estimacion ALTA, resuelta con su propio tirante "
            f"normal (y_n = {normal.geometria_erosion.y:.3f} m con n_min, "
            "V = Q_celda / A(y_n)): es el techo conservador para un d50 que "
            "crece con el cuadrado de V" + salida_llena,
            cifras=CIFRAS_MAGNITUD), normal.geometria.y)
    D = seccion.altura
    y_salida = min(D, max(TW, critico.y_c))
    # LAS TRES AREAS, Y DE DONDE SALE CADA UNA (regla vinculante #12 de
    # ruta_familia_c.md §6): la seccion entera y la critica ya estan resueltas
    # por la via canonica --`area_llena` y `critico.geometria.A`, que es la
    # misma A con que M4 formo H_c-- y NO se recalculan desde el tirante. Solo
    # el TW es un tirante SIN `Geometria` --es un dato del receptor, no la
    # salida de un solver--, y ese es el unico caso en que se lee `area(TW)`
    # por la via por tirante. Esta censado en
    # `tests/test_seccion_rectangular.py::CENSO_VIA_POR_TIRANTE`.
    primera_vineta = False
    if not y_salida < D - TOL_UMBRAL_NORMATIVO:
        y_salida = D
        A = seccion.area_llena
        caso = ("el TW supera la clave del barril, de modo que el area es la "
                "SECCION ENTERA (tercera vineta de la pag. 3.18): V = "
                "Q_celda / A_llena")
    elif TW > critico.y_c:
        A = seccion.area(y_salida)
        caso = ("el TW esta entre el tirante critico y la clave, de modo que "
                "el tirante a la salida es el TW (segunda vineta de la pag. "
                "3.18): V = Q_celda / A(TW)")
    else:
        A = critico.geometria.A
        caso = ("el TW queda bajo el tirante critico, de modo que el agua pasa "
                "por y_c a la salida (primera vineta de la pag. 3.18): V = "
                "Q_celda / A(y_c), con el area critica que el paso 4.2 ya "
                "resolvio")
        primera_vineta = True
    if not A > 0:
        # Forma MAT-D13: umbral en positivo y negado; el par culpable.
        raise LimiteNumericoError(
            "A_salida", valor=A,
            motivo=f"el area de la seccion al tirante de salida "
                   f"(y_salida = {y_salida!r} m, con TW = {TW!r} m y "
                   f"y_c = {critico.y_c!r} m) no es positiva y la velocidad "
                   "de salida de HDS-5 3.1.6 no se puede formar")
    por_horizontal = (
        "" if not horizontal else
        " BARRIL HORIZONTAL (S = 0): no hay tirante normal, de modo que esta "
        "regla se aplica cualquiera que sea el control que da la mayor carga "
        "(HDS-5 num. 3.3.4, pag. impresa 3.25); sobre un fondo horizontal la "
        "lamina es subcritica y baja hacia la salida, que es donde la "
        "velocidad del barril es MAXIMA")
    texto = (f"{prefijo_entrada}HDS-5 num. 3.1.6 (pag. impresa 3.18): bajo control de SALIDA "
             f"el area de la velocidad de salida la fija el TW; aqui {caso}. "
             f"No lleva n de Manning: es un caudal entre un area, y por eso no "
             f"entra en la regla de doble n.{por_horizontal}")
    if not primera_vineta:
        return VelocidadDeSalida(Magnitud("V_salida", Q_celda / A, "m/s", texto,
                                          cifras=CIFRAS_MAGNITUD), y_salida)
    return _velocidad_en_la_primera_vineta(
        Q_celda=Q_celda, seccion=seccion, TW=TW, critico=critico,
        normal=normal, horizontal=horizontal, texto_critico=texto,
        por_horizontal=por_horizontal, y_salida=y_salida,
        prefijo=prefijo_entrada)


def _velocidad_en_la_primera_vineta(*, Q_celda: float, seccion: Seccion,
                                    TW: float, critico: TiranteCritico,
                                    normal: Union[TiranteNormal,
                                                  SinTiranteNormal],
                                    horizontal: bool, texto_critico: str,
                                    por_horizontal: str,
                                    y_salida: float,
                                    prefijo: str = "") -> VelocidadDeSalida:
    """
    La primera viñeta de HDS-5 3.1.6 (TW bajo el critico) con el tirante de
    BORDE de HEC-14 num. 3.1.3, Figuras 3.3 y 3.4 (T8-08), y la regla del
    maximo con `V_erosion` (T8-09). Ver `velocidad_de_salida`. `prefijo`
    (velocidad-salida-perfil) es la frase que dice por que una seccion bajo
    control de ENTRADA se resuelve aqui; vacio en los demas casos.
    """
    suave = horizontal or not normal.geometria.y < critico.y_c - TOL_UMBRAL_NORMATIVO
    if suave:
        borde = tirante_de_borde(Q_celda=Q_celda, seccion=seccion, TW=TW,
                                 y_c=critico.y_c)
    else:
        borde = TiranteDeBorde(
            figura=None, caudal_adimensional=None,
            TW_sobre_D=TW / seccion.altura, y_o=None,
            motivo=f"con n maximo el tirante normal ({normal.geometria.y:.3f} "
                   f"m) queda bajo el critico ({critico.y_c:.3f} m): la "
                   "pendiente no es suave, y las Figuras 3.3 y 3.4 de HEC-14 "
                   "son «for the Outlets of [...] Culverts on Horizontal and "
                   "Mild Slopes»")
    if borde.y_o is not None:
        A_o = seccion.geometria_en(_llenado_de_tirante(seccion, borde.y_o)).A
        V_base = Q_celda / A_o
        pagina = "3-6" if borde.figura == "3.4" else "3-5"
        grupo = "KuQ/D^2.5" if borde.figura == "3.4" else "KuQ/(B·D^1.5)"
        texto = (f"{prefijo}HEC-14 num. 3.1.3 (pag. impresa 3-3) y Figura "
                 f"{borde.figura} (pag. impresa {pagina}): con el TW bajo el "
                 f"tirante critico (primera vineta de HDS-5 3.1.6, pag. "
                 f"impresa 3.18) el flujo pasa por y_c AGUAS ARRIBA de la "
                 f"salida y en el borde el tirante es menor. Tirante de borde "
                 f"leido de la figura (lectura por imagen, interpolada entre "
                 f"curvas y entre lineas de la reticula): y_o = "
                 f"{borde.y_o:.3f} m con TW/D = {borde.TW_sobre_D:.3f} y "
                 f"{grupo} = {borde.caudal_adimensional:.3f}; V = Q_celda / "
                 f"A(y_o) = Q_celda / {A_o:.{CIFRAS_MAGNITUD}f} m2. No lleva "
                 f"n de Manning.{por_horizontal}")
        cota_inferior = False
    else:
        V_base = Q_celda / critico.geometria.A
        texto = (texto_critico + " SIN TIRANTE DE BORDE: " + borde.motivo
                 + ". Se toma el critico, que la fuente acepta para las "
                 "formas sin figura, «not conservative, but is acceptable» "
                 "(HEC-14 num. 3.1.3): la velocidad es una COTA INFERIOR de "
                 "la de borde")
        cota_inferior = True
    if horizontal or not normal.V_erosion > V_base + TOL_UMBRAL_NORMATIVO:
        return VelocidadDeSalida(
            Magnitud("V_salida", V_base, "m/s", texto, cifras=CIFRAS_MAGNITUD),
            y_salida, borde, cota_inferior)
    # T8-09: con n minimo el tirante normal es supercritico y su velocidad
    # supera a la de la salida; rige la MAYOR, que ya no es cota inferior.
    return VelocidadDeSalida(
        Magnitud(
            "V_salida", normal.V_erosion, "m/s",
            f"la MAYOR de dos (regla del maximo, decision del dueño, ficha "
            f"T8-09): (a) {texto}, que da {V_base:.3f} m/s; y (b) V_erosion "
            f"= {normal.V_erosion:.3f} m/s, la del tirante normal resuelto "
            f"con n MINIMO (y_n = {normal.geometria_erosion.y:.3f} m, bajo el "
            f"critico y_c = {critico.y_c:.3f} m: con n minimo el flujo seria "
            "supercritico). El control se decidio con las cargas de n "
            "maximo; con n minimo la velocidad a la salida seria la del "
            "tirante normal (HDS-5 num. 3.3.2, pag. impresa 3.24), y un d50 "
            "que crece con V^2 se dimensiona con la estimacion alta",
            cifras=CIFRAS_MAGNITUD),
        y_salida, borde, False)


def _citas_del_borde(borde: Optional[TiranteDeBorde]) -> Tuple[str, ...]:
    """Las citas de HEC-14 que el paso 4.3b suma cuando se busco el borde."""
    if borde is None:
        return ()
    figura = () if borde.figura is None else (f"HEC14.F{borde.figura}",)
    otras = () if borde.y_o is not None else ("HEC14.3.1.3#OTRAS_FORMAS",)
    return ("HEC14.3.1.3#BORDE", "HEC14.3.1.3#FIGURAS", *figura, *otras)


def _magnitudes_del_borde(borde: Optional[TiranteDeBorde],
                          normal: Union[TiranteNormal, SinTiranteNormal]
                          ) -> Tuple[Magnitud, ...]:
    """
    Lo que el paso 4.3b imprime de la primera viñeta (T8-08, T8-09): el
    grupo de caudal y el TW/D con que se leyo la figura, el tirante de borde
    (o por que no lo hubo) y, si el barril tiene tirante normal, V_erosion,
    que entra en el maximo.
    """
    if borde is None:
        return ()
    salida: List[Magnitud] = []
    if borde.figura is not None:
        grupo = "KuQ/D^2.5" if borde.figura == "3.4" else "KuQ/(B·D^1.5)"
        salida += [
            Magnitud(grupo, borde.caudal_adimensional, "",
                     f"grupo de caudal de la Figura {borde.figura} de HEC-14, "
                     "con Ku = 1.811 (SI, impreso en la figura) y el caudal "
                     "de UNA celda", cifras=CIFRAS_MAGNITUD),
            Magnitud("TW/D", borde.TW_sobre_D, "",
                     f"abscisa de la Figura {borde.figura}",
                     cifras=CIFRAS_MAGNITUD)]
    salida.append(
        Magnitud("y_o", borde.y_o, "m",
                 "tirante de BORDE leido de la figura (por imagen, "
                 "interpolado entre curvas y entre lineas de la reticula)",
                 cifras=CIFRAS_MAGNITUD)
        if borde.y_o is not None else
        Magnitud("y_o", "sin lectura", "", borde.motivo, cifras=None))
    if not isinstance(normal, SinTiranteNormal):
        salida.append(Magnitud(
            "V_erosion", normal.V_erosion, "m/s",
            "velocidad del tirante normal resuelto con n_min (paso 4.1): "
            "entra en el maximo de la primera vineta si con n_min el "
            "tirante normal es supercritico (regla del maximo, T8-09)",
            cifras=CIFRAS_MAGNITUD))
    return tuple(salida)


# --- velocidad-salida-perfil --- lo que el paso 4.3b suma cuando la salida
# sale del perfil bajo control de entrada: la formula, las citas y las
# magnitudes de las dos ramas de n.
FORMULA_POR_EL_PERFIL = (
    "CON EL PERFIL COMO METODO (criterio 'metodo_control_salida' = "
    "perfil_hy8): la S2 arranca en y_c en la entrada y baja por paso "
    "directo, dx = (E_aguas_abajo - E_aguas_arriba) / (S - Sf_medio) con Sf "
    "de la Ec. 3.7, hasta x = L; V_salida = Q_celda / A(y_S2(L)) con n_min, "
    "Q_celda / A(y_n_min) si la S2 alcanza el normal antes de la salida y "
    "Q_celda / A(TW) (A_llena si TW >= D) si el resalto queda dentro del "
    "barril o la S1 del receptor llega a la entrada; sin S2 con n_min, la "
    "regla de control de salida; y_salida, el de la misma regla con n_max")
CITAS_POR_EL_PERFIL = ("HDS5_3ED.3.5#PERFIL", "HDS5_3ED.3.5.3#OPCIONES",
                       "HDS5_3ED.3.1.3#CRITICO_EN_LA_ENTRADA")


def _magnitudes_por_el_perfil(p: Optional[SalidaPorElPerfil], D: float
                              ) -> Tuple[Magnitud, ...]:
    """
    --- velocidad-salida-perfil --- Lo que el paso 4.3b imprime de la salida
    sacada del perfil bajo control de entrada: la longitud integrada y, por
    cada rama de n, como termina la lamina, su tirante y su velocidad a la
    salida, y la mayor del barril de la rama de diseño (la de V3).
    """
    if p is None:
        return ()
    d, r = p.diseno, p.registro
    return (
        Magnitud("L", p.L_m, "m",
                 "longitud del barril sobre la que se integra la S2, la del "
                 "paso 4.3", cifras=CIFRAS_MAGNITUD),
        Magnitud("y_salida_n_min", d.y_salida_m, "m",
                 f"rama de DISEÑO, n = {d.n:g} (n_min, la estimacion ALTA): "
                 + _como_termina(d, y_c=p.y_critico_m, D=D),
                 cifras=CIFRAS_MAGNITUD),
        Magnitud("V_max_n_min", d.V_max_m_s, "m/s",
                 ("la de la seccion de salida sin tirante de borde, Q_celda / "
                  "A(min(D, max(TW, y_c))): sin S2 con n_min la velocidad de "
                  "salida sale de la regla de control de salida, y V3 juzga "
                  "la mayor de las dos"
                  if d.frontera == FRONTERA_SIN_S2 else
                  "la mayor velocidad del barril en la rama de n_min: la de "
                  "la salida, o la de la S2 justo antes del resalto si queda "
                  "dentro. Es la que V3 juzga contra su techo"),
                 cifras=CIFRAS_MAGNITUD),
        Magnitud("y_salida_n_max", r.y_salida_m, "m",
                 f"rama de REGISTRO, n = {r.n:g} (n_max, el tirante que se "
                 "publica a la salida): "
                 + _como_termina(r, y_c=p.y_critico_m, D=D),
                 cifras=CIFRAS_MAGNITUD),
        Magnitud("V_salida_n_max", r.V_salida_m_s, "m/s",
                 "Q_celda / A(y_salida_n_max): la velocidad a la salida con "
                 "n_max, la que se compara con HY-8 (corrido con n_max)",
                 cifras=CIFRAS_MAGNITUD),
    )


def _regimen_y_salida(*, Q_celda: float, seccion: Seccion, TW: float,
                      critico: TiranteCritico,
                      normal: Union[TiranteNormal, SinTiranteNormal],
                      control: ControlGobernante,
                      por_el_perfil: Optional[SalidaPorElPerfil] = None
                      ) -> _RegimenYSalida:
    """La pieza 5 entera, resuelta UNA vez: el resultado y el paso la comparten."""
    salida = velocidad_de_salida(
        Q_celda=Q_celda, seccion=seccion, TW=TW, critico=critico,
        normal=normal, control=control, por_el_perfil=por_el_perfil)
    return _RegimenYSalida(regimen=regimen_del_barril(TW, seccion),
                           V_llena=Q_celda / seccion.area_llena,
                           y_salida=salida.y_salida, V_salida=salida.V_salida,
                           borde=salida.borde,
                           cota_inferior=salida.cota_inferior,
                           por_el_perfil=por_el_perfil)


# ---------------------------------------------------------------------------
# Pieza 6 - El perfil de la lamina de agua por paso directo (E-A; NOR-HDS-05)
# ---------------------------------------------------------------------------
# El procedimiento de barril parcialmente lleno del Cap. III del HDS-5, tal
# como la pag. impresa 3.12 (PDF 94) lo escribe y la Section 3.5.1 (PDF
# 118-120) lo reparte por tipos: el calculo de remanso arranca en la lamina
# de la salida --«critical depth at the culvert outlet or … the tailwater
# depth, whichever is higher»-- y avanza hacia la entrada; donde la lamina
# esta sobre la clave rige «a straight, full flow hydraulic grade line» con la
# pendiente de friccion de la Ec. 3.7; y en la entrada «the inlet losses and
# the velocity head are added to the elevation of the hydraulic grade line»
# para formar el HW. El paquete de implementacion (piezas 1 a 5) esta en el
# bloque que precede a `constantes_normativas.H_O_CONDICION_APLICACION`.
#
# SE INTEGRA SOBRE EL PARAMETRO PROPIO DE LA SECCION, no sobre el tirante
# (regla vinculante #12 de ruta_familia_c.md §6). La escalera recorre
# `llenado` --theta en la circular, el tirante en el marco-- y cada escalon
# pide su `Geometria` entera a `geometria_en`: A, P, R e y mutuamente
# consistentes, sin pasar por `theta_desde_tirante`, que en la circular esta
# mal condicionada en los extremos. El unico tirante que llega SIN
# `Geometria` es el TW, y su llenado se resuelve con Brent sobre
# `bracket_llenado()`, por la misma via canonica; ninguna de las tres
# funciones de esta pieza llama a `area(y)`, `perimetro(y)` ni
# `ancho_superficial(y)`, y `tests/test_ea_perfil_lamina.py` lo fija por AST
# junto al censo de `test_seccion_rectangular`.
#
# EL PASO DIRECTO, en una linea: entre dos escalones consecutivos de la
# escalera, con E = y + V²/2g y Sf la Ec. 3.7 en cada uno,
#
#     dx = (E_aguas_abajo - E_aguas_arriba) / (S - Sf_medio),   Sf_medio = (Sf_0 + Sf_1)/2
#
# con x medido desde la salida hacia aguas arriba. La direccion de la
# escalera la fija la clasificacion del perfil (HDS-5 3.5.1): en pendiente
# suave la lamina tiende a y_n --M1 bajando desde un TW > y_n, M2 subiendo
# desde max(y_c, TW) < y_n-- y la asintota se excluye; en pendiente
# pronunciada (y_n <= y_c) la lamina baja hacia y_c (S1) y, si lo alcanza
# antes de la entrada, el remanso NO llega y el control es de entrada. El
# cruce con x = L se resuelve DENTRO del escalon con Brent, para que el paso
# de la escalera no imponga su resolucion al tirante de la entrada.
#
# LO QUE NO HACE, dicho para que no se lea de mas: no situa el resalto
# hidraulico (para el HW basta saber que la S1 no llega a la cara de
# entrada; desde VE-5, item 17, lo situa aparte `situar_resalto`, por
# momentum contra la S2 que baja desde la entrada, bajo control de ENTRADA)
# y no fabrica dorados: sus dos casos patron son limites de la propia
# formula (conflicto #7).

def _fmt_m(valor: Optional[float]) -> str:
    """Un numero del perfil en el texto de una procedencia, a las cifras de la memoria."""
    if valor is None:
        return "--"
    return f"{valor:.{CIFRAS_MAGNITUD}f}"


def _pendiente_friccion(g: Geometria, Q: float, n: float) -> float:
    """
    Sf de la Ec. 3.7 (HDS-5 pag. impresa 3.12): Sf = Ku·n²·V²/(R^(4/3)·2g),
    con Ku = `K_FRICCION_SI` = 19.63 y V = Q/A sobre la `Geometria` del
    escalon. Es el MISMO termino de friccion de `perdida_carga` (Sec. 4.3),
    escrito por unidad de longitud: asi el tramo lleno del perfil reproduce
    la formula cerrada del control de salida exactamente, y la fuente
    imprime R^1.33 donde la Sec. 4.3 y este modulo escriben R^(4/3).
    """
    V = Q / g.A
    return K_FRICCION_SI * n ** 2 * V ** 2 / (g.R ** (4 / 3) * 2 * G)  # literal-ok: exponente 4/3 de la Ec. 3.7 / Sec. 4.3


def _pendiente_friccion_llena(seccion: Seccion, Q: float, n: float) -> float:
    """
    La Ec. 3.7 a SECCION LLENA, con `area_llena` y `radio_hidraulico_lleno`:
    en el marco el R lleno lleva la losa superior en el perimetro
    (2B + 2H) y NO es el de `geometria_en(H)`, que es de lamina libre
    (B + 2H). Es la misma pareja con que `control_salida` forma H.
    """
    V = Q / seccion.area_llena
    return K_FRICCION_SI * n ** 2 * V ** 2 / (seccion.radio_hidraulico_lleno ** (4 / 3) * 2 * G)  # literal-ok: exponente 4/3 de la Ec. 3.7 / Sec. 4.3


def _energia_especifica(g: Geometria, Q: float) -> float:
    """E = y + V²/2g sobre la `Geometria` del escalon."""
    V = Q / g.A
    return g.y + V ** 2 / (2 * G)


def _llenado_de_tirante(seccion: Seccion, y: float) -> float:
    """
    El parametro propio de la seccion cuyo tirante es `y`, resuelto con
    Brent sobre `bracket_llenado()` y `geometria_en` (la via CANONICA de la
    regla #12), y no con la inversa cerrada de la forma. Lo necesita el TW,
    que es el unico tirante que entra al perfil sin `Geometria`: es un dato
    del receptor, no la salida de un solver. Quien llama garantiza
    0 < y < D, de modo que la raiz existe dentro del bracket: el perfil la
    pide con y_c <= y (el TW) y, desde velocidad-salida-perfil, con el
    tirante supercritico de la S2 en la salida (`_area_al_tirante`).
    """
    llenado_min, llenado_max = seccion.bracket_llenado()
    from scipy.optimize import brentq   # perezoso: ver la nota junto a los imports
    return brentq(lambda llenado: seccion.geometria_en(llenado).y - y,
                  llenado_min, llenado_max, xtol=TOL_BRENT)


def _llenado_donde_Sf_iguala_S(seccion: Seccion, Q: float, n: float, S: float,
                               llenado_a: float, llenado_b: float) -> Optional[float]:
    """
    El parametro propio en que la Ec. 3.7 da Sf = S dentro de [a, b] --la
    ASINTOTA del perfil con su propia ley de friccion--, o `None` si Sf - S
    no cambia de signo en el intervalo. Brent sobre `geometria_en` (via
    canonica). NO es el tirante normal de M3, y la diferencia esta medida
    (auditoria adversarial de E-A): Manning en M3 lleva `K_MANNING_SI` = 1 y
    la Ec. 3.7 lleva `K_FRICCION_SI`/(2g) = 19.63/19.62 = 1.00051, de modo que
    en y_n de Manning la pendiente de friccion del perfil vale 1.00051·S y la
    lamina que el paso directo integra tiende a un y_n' 0.05 % mas alto
    (0.07 mm en D = 0.90 con Q = 0.3 y S = 0.001). Clasificar el perfil
    contra y_n en vez de contra y_n' dejaba una banda de TW entre los dos en
    la que la escalera iba contra su propio perfil y lanzaba
    `LimiteNumericoError`; por eso la asintota se busca con la MISMA ley que
    integra, y y_n se imprime al lado, con su diferencia declarada.
    """
    def f(llenado: float) -> float:
        return _pendiente_friccion(seccion.geometria_en(llenado), Q, n) - S

    f_a, f_b = f(llenado_a), f(llenado_b)
    if not f_a * f_b < 0:
        return None
    from scipy.optimize import brentq   # perezoso: ver la nota junto a los imports
    return brentq(f, llenado_a, llenado_b, xtol=TOL_BRENT)


def perfil_lamina(*, Q_celda: float, seccion: Seccion, S: float, L: float,
                  TW: float, n: float, ke: float, critico: TiranteCritico,
                  HW_aproximado: float,
                  rungs: int = PASOS_PERFIL_LAMINA,
                  metodo: Optional[str] = None,
                  h_o_aproximado: Optional[float] = None) -> PerfilLamina:
    """
    El perfil de la lamina de agua desde la salida hacia la entrada, por paso
    directo (HDS-5 3.a ed., pag. impresa 3.12 / PDF 94; Section 3.5.1, PDF
    118-120; E-A). Ver el bloque de arriba para el metodo y sus limites.

    `n` es n_max --la regla de doble n manda el n mayor para una carga, y
    ademas da mas tirante y menos velocidad, el lado conservador de V1 y de
    V2-- y `ke` es el coeficiente con que `control_salida` formo H, para que
    el tramo lleno reproduzca HW = H + h_o - S·L exactamente. `HW_aproximado`
    es el HW de `control_salida`: decide `sustituye_aproximacion` (HW_aprox/D
    < 0.75, pag. 3.24 y 3.12) y `cautela_aproximacion` (< 1.2), y viaja en
    el resultado para que la memoria imprima los dos numeros juntos.

    LA CLASIFICACION NO LEE EL TIRANTE NORMAL DE M3: lee el SIGNO de
    Sf - S en la frontera de salida, con la misma Ec. 3.7 que integra
    (`_llenado_donde_Sf_iguala_S`). Con Sf(y_salida) < S la lamina baja
    aguas arriba hacia la raiz de Sf = S: si esa raiz esta por encima de y_c
    es una M1 (asintota, excluida); si no la hay por encima de y_c, es una
    S1 que termina en y_c (pendiente pronunciada). Con Sf(y_salida) > S la
    lamina sube hacia la raiz por encima (M2, asintota) o, si no la hay bajo
    la clave --Q por encima del caudal a seccion llena--, hasta la clave, y
    desde alli sigue la linea de energia llena (Fig. 3.7B). Asi el perfil no
    necesita `normal` y vale igual cuando M3 no tiene solucion.

    Y POR ESO VALE TAMBIEN PARA EL BARRIL HORIZONTAL (T-2, INF-5.1.6). Con
    S = 0 la pendiente de friccion es positiva en todo tirante, de modo que
    Sf - S > 0 siempre: la lamina sube aguas arriba desde max(y_c, TW) sin
    asintota --no hay y_n-- hasta cruzar la entrada o tocar la clave, y de
    ahi sigue la linea de energia llena. Es el perfil H2 (`TipoDePerfil.H2`,
    HDS-5 3.5.1), y sale de la misma escalera sin una rama propia: lo unico
    que cambia es el rotulo.

    Devuelve un `PerfilLamina`; nunca `None`. Cuando el remanso no alcanza
    la entrada lo dice `alcanza_entrada=False` con `x_fin_remanso_m`.

    --- perfil-hy8 (fichas EA-03 y T11-04) --- `metodo` es el del criterio
    'metodo_control_salida' (`metodo_control_salida()` lo lee si no llega) y
    viaja en el resultado: decide en `PerfilLamina.HW_efectivo_m` que carga
    de salida compite. Y el perfil lleva SIEMPRE `HW_tirante_salida_m` = H +
    y_salida - S·L, la ecuacion de la Sec. 4.3 con el tirante de la frontera
    del perfil en lugar de h_o: se forma como HW_aproximado - h_o +
    y_salida, con el h_o de la aproximacion (`h_o_aproximado`, el de
    `control_salida`; si no llega, `h_o_aproximacion`), para que el H y la
    caida sean exactamente los del paso 4.3.
    """
    _validar_Q_D(Q_celda, seccion)
    _validar_pendiente(S)       # S = 0 se admite: perfil H2 (T-2)
    _validar_positivo("L", L, "la longitud del conducto debe ser positiva")
    _validar_positivo("n", n, "el coeficiente de Manning debe ser positivo")
    if not TW >= 0:
        raise DatoInvalidoError("TW", valor=TW,
                                motivo="el tirante en el receptor no puede ser "
                                       "negativo (TW = 0 es salida libre)")
    if not rungs >= 2:
        raise ValueError(f"perfil_lamina: la escalera necesita al menos dos "
                         f"escalones, no {rungs!r}")

    D = seccion.altura
    llenado_min, llenado_max = seccion.bracket_llenado()
    llenado_c = critico.geometria.llenado
    V_llena = Q_celda / seccion.area_llena
    Sf_llena = _pendiente_friccion_llena(seccion, Q_celda, n)
    y_c = critico.y_c
    sustituye = HW_aproximado / D < H_O_HW_SOBRE_D_MIN
    cautela = HW_aproximado / D < H_O_HW_SOBRE_D_CAUTELA
    y_salida = min(D, max(y_c, TW))
    if metodo is None:
        metodo = metodo_control_salida()
    if h_o_aproximado is None:
        h_o_aproximado = h_o_aproximacion(TW, y_c, D)
    HW_tirante_salida = HW_aproximado - h_o_aproximado + y_salida

    def _hw(y_entrada: float, V_entrada: float) -> float:
        # HDS-5 pag. 3.12: las perdidas de entrada y la carga de velocidad se
        # suman a la linea de energia en la entrada.
        return y_entrada + (1 + ke) * V_entrada ** 2 / (2 * G)

    def _resultado(**kw) -> PerfilLamina:
        return PerfilLamina(y_salida_m=y_salida, n=n, ke=ke,
                            HW_aproximado_m=HW_aproximado,
                            sustituye_aproximacion=sustituye,
                            cautela_aproximacion=cautela, rungs=rungs,
                            metodo=metodo,
                            HW_tirante_salida_m=HW_tirante_salida, **kw)

    def _lleno_hasta_la_entrada(h_entrada: float, longitud_llena: float,
                                estaciones: Tuple[Tuple[float, float], ...],
                                y_max: float, V_min: float) -> PerfilLamina:
        if not math.isfinite(h_entrada):
            raise LimiteNumericoError(
                "h_entrada", valor=h_entrada,
                motivo=f"la linea de energia llena no da una carga finita en "
                       f"la entrada con el par (L = {L!r} m, TW = {TW!r} m): "
                       f"Sf_llena = {Sf_llena!r}, S = {S!r}")
        return _resultado(
            tipo=TipoDePerfil.LLENA, alcanza_entrada=True, x_fin_remanso_m=None,
            y_entrada_m=h_entrada, V_entrada_m_s=V_llena,
            HW_remanso_m=_hw(h_entrada, V_llena), y_asintota_m=None,
            longitud_llena_m=longitud_llena, fraccion_llena=longitud_llena / L,
            y_max_m=max(y_max, D), V_min_m_s=min(V_min, V_llena),
            estaciones=estaciones)

    # --- 1. Donde arranca la lamina libre --------------------------------
    x = 0.0
    longitud_llena = 0.0
    y_max = y_salida
    V_min = math.inf
    if not TW < D - TOL_UMBRAL_NORMATIVO:
        # Salida sumergida (el mismo umbral que `regimen_del_barril`): la
        # linea de energia llena arranca en el TW, sobre el fondo de la
        # salida, y cambia aguas arriba a razon de (Sf_llena - S). Un TW a
        # menos de TOL de la clave se toma como la clave: la banda de la
        # tolerancia no puede producir un tramo lleno negativo (auditoria
        # adversarial de E-A).
        h_salida = TW if TW > D else D
        pendiente_linea = Sf_llena - S
        if not pendiente_linea < 0:
            # La linea no baja de la clave: llena hasta la entrada.
            return _lleno_hasta_la_entrada(h_salida + pendiente_linea * L, L, (),
                                           D, V_llena)
        x_corte = (h_salida - D) / (S - Sf_llena)
        if not x_corte < L:
            return _lleno_hasta_la_entrada(h_salida + pendiente_linea * L, L, (),
                                           D, V_llena)
        longitud_llena = x_corte
        x = x_corte
        llenado_actual = llenado_max
        y_max = D
        V_min = V_llena
    elif TW > y_c:
        llenado_actual = _llenado_de_tirante(seccion, TW)
    else:
        llenado_actual = llenado_c

    g0 = seccion.geometria_en(llenado_actual)
    estaciones = [(x, g0.y)]
    y_max = max(y_max, g0.y)
    V_min = min(V_min, Q_celda / g0.A)

    # --- 2. Clasificacion por el signo de Sf - S en la frontera ------------
    f_salida = _pendiente_friccion(g0, Q_celda, n) - S
    y_asintota: Optional[float] = None
    if f_salida < 0:
        # La lamina BAJA aguas arriba, hacia la raiz de Sf = S si esta por
        # encima de y_c (M1) o hasta y_c si no (S1, pendiente pronunciada).
        raiz = _llenado_donde_Sf_iguala_S(seccion, Q_celda, n, S, llenado_c,
                                          llenado_actual)
        if raiz is None:
            if not g0.y > y_c + TOL_UMBRAL_NORMATIVO:
                # S1 de longitud cero: la frontera YA esta en y_c y el remanso
                # no remonta nada. Aguas arriba el flujo es supercritico
                # (control de entrada), aproximado por el uniforme como en
                # EXT-3; ese tramo no cambia y_max ni V_min, porque en
                # pendiente pronunciada y_n < y_c <= y_salida.
                return _resultado(
                    tipo=TipoDePerfil.S1, alcanza_entrada=False,
                    x_fin_remanso_m=x, y_entrada_m=None, V_entrada_m_s=None,
                    HW_remanso_m=None, y_asintota_m=None,
                    longitud_llena_m=longitud_llena,
                    fraccion_llena=longitud_llena / L, y_max_m=y_max,
                    V_min_m_s=V_min, estaciones=tuple(estaciones))
            objetivo, terminal, tipo = llenado_c, "critico", TipoDePerfil.S1
        else:
            objetivo, terminal, tipo = raiz, "", TipoDePerfil.M1
            y_asintota = seccion.geometria_en(raiz).y
    elif f_salida > 0:
        # La lamina SUBE aguas arriba: hacia la raiz de Sf = S bajo la clave
        # (M2) o, si no la hay, hasta la clave y desde alli llena (Fig. 3.7B).
        raiz = _llenado_donde_Sf_iguala_S(seccion, Q_celda, n, S, llenado_actual,
                                          llenado_max)
        if raiz is None:
            # --- T-2 --- Con S = 0 no hay raiz NUNCA (Sf > 0 para todo
            # tirante): la lamina sube sin asintota hasta la clave o hasta
            # la entrada, y el perfil es el H2 de un fondo horizontal
            # (HDS-5 3.5.1, pag. impresa 3.37). Con S > 0 es la M2 de
            # siempre, que no encuentra y_n bajo la clave.
            objetivo, terminal, tipo = (
                llenado_max, "clave",
                TipoDePerfil.M2 if S > 0 else TipoDePerfil.H2)
        else:
            objetivo, terminal, tipo = raiz, "", TipoDePerfil.M2
            y_asintota = seccion.geometria_en(raiz).y
    else:
        objetivo, terminal, tipo = llenado_actual, "", TipoDePerfil.UNIFORME
        y_asintota = g0.y
    if y_asintota is not None and abs(g0.y - y_asintota) <= TOL_UMBRAL_NORMATIVO:
        # UNIFORME a la tolerancia del proyecto: nada mueve la lamina.
        return _resultado(
            tipo=TipoDePerfil.UNIFORME, alcanza_entrada=True, x_fin_remanso_m=None,
            y_entrada_m=g0.y, V_entrada_m_s=Q_celda / g0.A,
            HW_remanso_m=_hw(g0.y, Q_celda / g0.A), y_asintota_m=y_asintota,
            longitud_llena_m=longitud_llena, fraccion_llena=longitud_llena / L,
            y_max_m=y_max, V_min_m_s=V_min,
            estaciones=tuple(estaciones) + ((L, g0.y),))

    # --- 3. La escalera, escalon a escalon, aguas arriba ------------------
    E0, Sf0 = _energia_especifica(g0, Q_celda), _pendiente_friccion(g0, Q_celda, n)
    llenado_previo = llenado_actual
    from scipy.optimize import brentq   # perezoso: ver la nota junto a los imports
    y_entrada: Optional[float] = None
    for k in range(1, rungs + 1):
        if not terminal and k == rungs:
            break                       # la asintota se excluye
        llenado_k = llenado_actual + (objetivo - llenado_actual) * k / rungs
        g1 = seccion.geometria_en(llenado_k)
        E1 = _energia_especifica(g1, Q_celda)
        Sf1 = _pendiente_friccion(g1, Q_celda, n)
        denominador = S - (Sf0 + Sf1) / 2
        if not abs(denominador) > TOL_ASINTOTA_PERFIL * S:
            break                       # asintota alcanzada: plano desde aqui
        dx = (E0 - E1) / denominador
        if not dx >= 0:
            # Forma MAT-D13: umbral en positivo y negado; el par culpable. Un
            # dx negativo es una escalera que va contra su propio perfil, y
            # con la clasificacion de arriba --el signo de Sf - S con la
            # MISMA ley que integra-- no ocurre; si ocurre, la aritmetica no
            # cierra y no se publica un perfil sobre ella.
            raise LimiteNumericoError(
                "dx", valor=dx,
                motivo=f"el paso directo devolvio un avance negativo entre "
                       f"y = {g0.y!r} m y y = {g1.y!r} m (E_0 = {E0!r}, "
                       f"E_1 = {E1!r}, S - Sf_medio = {denominador!r}): la "
                       "escalera va contra el perfil que clasifico")
        if not x + dx < L:
            # Cruce con la entrada DENTRO del escalon: el llenado exacto.
            def resto(llenado: float) -> float:
                g = seccion.geometria_en(llenado)
                return ((E0 - _energia_especifica(g, Q_celda))
                        / (S - (Sf0 + _pendiente_friccion(g, Q_celda, n)) / 2)
                        - (L - x))
            a, b = sorted((llenado_previo, llenado_k))
            llenado_L = brentq(resto, a, b, xtol=TOL_BRENT)
            gL = seccion.geometria_en(llenado_L)
            estaciones.append((L, gL.y))
            y_max = max(y_max, gL.y)
            V_min = min(V_min, Q_celda / gL.A)
            y_entrada = gL.y
            V_entrada = Q_celda / gL.A
            break
        x += dx
        estaciones.append((x, g1.y))
        y_max = max(y_max, g1.y)
        V_min = min(V_min, Q_celda / g1.A)
        E0, Sf0, g0, llenado_previo = E1, Sf1, g1, llenado_k

    # --- 4. Como termino ----------------------------------------------------
    if y_entrada is None:
        if terminal == "critico":
            # La S1 corto y_c en x < L: el remanso no alcanza la entrada. El
            # tramo supercritico aguas arriba (y <= y_c < y_salida) no cambia
            # y_max ni V_min: los dos estan en la salida.
            return _resultado(
                tipo=tipo, alcanza_entrada=False, x_fin_remanso_m=x,
                y_entrada_m=None, V_entrada_m_s=None, HW_remanso_m=None,
                y_asintota_m=None, longitud_llena_m=longitud_llena,
                fraccion_llena=longitud_llena / L, y_max_m=y_max,
                V_min_m_s=V_min, estaciones=tuple(estaciones))
        if terminal == "clave":
            # La M2 corto la clave en x < L: linea llena hasta la entrada.
            return _lleno_hasta_la_entrada(
                D + (Sf_llena - S) * (L - x), longitud_llena + (L - x),
                tuple(estaciones), y_max, V_min)
        # Asintota alcanzada (o escalera agotada junto a ella): la lamina
        # esta en y_asintota a todos los efectos y sigue plana hasta L.
        y_entrada = g0.y
        V_entrada = Q_celda / g0.A
        estaciones.append((L, y_entrada))
    return _resultado(
        tipo=tipo, alcanza_entrada=True, x_fin_remanso_m=None,
        y_entrada_m=y_entrada, V_entrada_m_s=V_entrada,
        HW_remanso_m=_hw(y_entrada, V_entrada), y_asintota_m=y_asintota,
        longitud_llena_m=longitud_llena, fraccion_llena=longitud_llena / L,
        y_max_m=y_max, V_min_m_s=V_min, estaciones=tuple(estaciones))


# ---------------------------------------------------------------------------
# La traza hidraulica de la memoria (§4.4)
# ---------------------------------------------------------------------------
# Los cuatro pasos que un revisor necesita leer de corrido para reconstruir el
# HW de un punto: el tirante normal, el tirante critico, cada control y la
# adopcion del que gobierna. Los emite ESTA funcion --- la que tiene los
# numeros delante --- y no M11, que solo los formatea.
#
# Ninguno de los cuatro lleva `umbral`: no verifican nada, calculan. Es para
# lo que existe `TipoDeVeredicto.SIN_VEREDICTO`; forzarles un "cumple"
# obligaria a inventarles un umbral, que es la cita falsa que este proyecto
# viene retirando. El unico que si juzga es el de h_o, y su umbral son las
# CONDICIONES DE USO que la propia fuente le pone (NOR-HDS-05).

def _paso_horizontal(*, Q: float, Q_celda: float, celdas: int, S: float,
                     material: Material):
    """
    --- T-2 --- El paso 4.1 de un barril HORIZONTAL (S = 0): por que no hay
    tirante normal y de donde salen entonces el tirante y la velocidad del
    conducto (INF-5.1.6; HDS-5 num. 3.3.4, pag. impresa 3.25). Ocupa el
    sitio del paso de Manning, que con S = 0 no tiene nada que resolver.
    """
    return paso(
        "F4.HORIZONTAL",
        codigo="4.1",
        que="Barril horizontal: no hay tirante normal",
        formula="Q = (k_n/n) * A * R^(2/3) * S^(1/2) con S = 0 da Q = 0 para "
                "todo tirante: ningun flujo uniforme transporta el caudal de "
                "diseño. El regimen del conducto lo fija el extremo de aguas "
                "abajo (pasos 4.3, 4.3b y 4.3c)",
        formula_cita_id="MC_HHD.4.1.1.3.6",
        citas_textuales=("HDS5_3ED.3.3.4#HORIZONTAL", "HDS5_3ED.3.3.4#KS",
                         "HDS5_3ED.3.3.4#H_SIN_AJUSTE", "HDS5_3ED.3.5.1#H2"),
        sustitucion=(
            Magnitud("Q", Q_celda, "m3/s",
                     (f"caudal de UNA celda, Q/N con N = {celdas} del paso "
                      f"del reparto (caudal del punto: "
                      f"{Q:.{CIFRAS_MAGNITUD}f} m3/s)")
                     if celdas != 1 else
                     "caudal de diseño CON QUE CORRIO el punto",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("S", S, "m/m",
                     "pendiente con que corrio el diseño: el punto declara "
                     "'S_conducto' = 0, un barril horizontal. Es la MISMA "
                     "que usa la Fase 7 (MAT-D9)", cifras=CIFRAS_FINA),
            Magnitud("n_max", material.n_para_capacidad, "",
                     f"extremo superior del rango de la Tabla Nº 09 para "
                     f"«{material.nombre}»: es el n de la friccion del "
                     f"control de salida y del perfil de la lamina",
                     cifras=CIFRAS_FINA)),
        resultado=Magnitud("y_normal", "no existe (S = 0)", "",
                           "sin pendiente no hay flujo uniforme: no se "
                           "resuelve ni se sustituye por otro numero",
                           cifras=None),
        veredicto=Veredicto(tipo=TipoDeVeredicto.SIN_VEREDICTO,
                            explicacion="paso de calculo: no contrasta contra "
                                        "ningun umbral"),
        nota_del_proyecto=(
            "LO QUE CAMBIA EN UN BARRIL HORIZONTAL, y lo que no. No cambia "
            "el procedimiento de la carga: el control de entrada se resuelve "
            "con la misma ecuacion, cuya correccion por pendiente Ks*S vale "
            "cero, y el de salida con la misma H y sin caida S*L (pasos 4.2 "
            "y 4.3). Cambia de donde salen el tirante y la velocidad DENTRO "
            "del conducto, porque el flujo uniforme no existe: V1 y V2 "
            "juzgan el tirante maximo y la velocidad minima del perfil de la "
            "lamina (paso 4.3c, un H2 que sube desde la salida), V3 juzga la "
            "velocidad de la seccion de salida, que es la MAXIMA del barril, "
            "y esa misma velocidad es la que recibe la proteccion de la Fase "
            "6 (paso 4.3b). No hay regla de doble n para las velocidades: "
            "ninguna sale de Manning. La pendiente adversa (S < 0) NO se "
            "admite."),
    )


def _pasos_hidraulicos(*, seccion, Q, S, L, TW, material, normal, critico, entrada,
                       salida, control, gobierna_salida,
                       Q_celda: Optional[float] = None, celdas: int = 1,
                       regimen: Optional[_RegimenYSalida] = None,
                       perfil: Optional[PerfilLamina] = None,
                       perfil_no_evaluable: Optional[ErrorProyecto] = None):
    """
    La traza de M3 + M4 para una combinacion, en orden de calculo.

    `Q` es el caudal del PUNTO y `Q_celda` el que M3 y M4 resolvieron de
    verdad (EXT-M-03); sin reparto valen lo mismo, y por eso `Q_celda` lleva
    default: los tests que llaman a esta funcion con una sola celda no
    tienen que saber que existe un reparto.

    `regimen` es la pieza 5 ya resuelta por `resolver_control` (EXT-3): el
    paso F4.REGIMEN imprime EL MISMO objeto que viaja en el resultado, no una
    segunda lectura. Si no llega --los tests de la traza suelta-- se resuelve
    aqui con la misma funcion, que es la unica que existe. `perfil` (E-A) es
    la pieza 6, con el mismo contrato.

    --- hidraulica-envolvente --- `perfil_no_evaluable` es la falla del
    perfil con la envolvente como metodo (`resolver_control`): `perfil` llega
    en None, no se rehace, los pasos 4.3c y 4.3d no se emiten y el 4.3e dice
    que la carga de salida es SOLO la de la aproximacion, y por que.
    """
    if Q_celda is None:
        Q_celda = Q
    if regimen is None:
        regimen = _regimen_y_salida(Q_celda=Q_celda, seccion=seccion, TW=TW,
                                    critico=critico, normal=normal,
                                    control=control)
    if perfil is None and perfil_no_evaluable is None:
        perfil = perfil_lamina(Q_celda=Q_celda, seccion=seccion, S=S, L=L, TW=TW,
                               n=material.n_para_capacidad, ke=salida.ke,
                               critico=critico, HW_aproximado=salida.HW,
                               h_o_aproximado=salida.h_o)
    sin_perfil = perfil is None
    HW_salida_efectivo = (salida.HW if sin_perfil or perfil.HW_efectivo_m is None
                          else perfil.HW_efectivo_m)
    # --- hidraulica-envolvente --- las dos lecturas del perfil que los pasos
    # 4.3 y 4.4 hacen, con el perfil no evaluable incluido: la carga es la
    # del PERFIL (con `perfil_hy8`, o con la envolvente cuando el perfil
    # pide mas) y la aproximacion esta bajo 0.75.
    rige_perfil = not sin_perfil and perfil.rige_el_perfil
    sustituye = not sin_perfil and perfil.sustituye_aproximacion
    # EL PASO DEL REPARTO, y va PRIMERO y solo en el marco: es lo primero que
    # un revisor necesita para rehacer el tirante normal de la celda, y en la
    # circular no hay reparto que contar -- un tubo es una celda por
    # construccion del catalogo, sin criterio invocado, y un paso que dijera
    # «Q/1» estaria imprimiendo una decision que nadie tomo --. Cuelga del
    # MISMO fundamento que el paso «Numero de celdas» de M2 (F3.CELDAS): aquel
    # adopta N, este dice con que caudal quedo cada barril. Hasta EXT-2 la
    # memoria adoptaba N y nunca lo decia: imprimia Q = 9.0 junto a un y_n que
    # solo transporta 3.0.
    # --- generalizar-opciones-obra --- Y TAMBIEN EN LOS TUBOS EN PARALELO de
    # una alternativa de la obra (`Material.n_barriles` > 1): ahi si hay
    # reparto que contar, y lo decidio la obra o la busqueda.
    de_reparto = ()
    tubos_en_paralelo = (material.forma is not FormaSeccion.RECTANGULAR
                         and material.n_barriles is not None
                         and material.n_barriles > 1)
    if material.forma is FormaSeccion.RECTANGULAR or tubos_en_paralelo:
        de_reparto = (paso(
            "F3.CELDAS",
            codigo="3.3",
            que=("Caudal que entra a cada tubo en paralelo"
                 if tubos_en_paralelo else
                 "Caudal que entra a cada celda del marco"),
            formula="Q_celda = Q / N, con N celdas hidraulicamente iguales: los "
                    "coeficientes de HDS-5, el radio hidraulico y los dos "
                    "controles se resuelven POR BARRIL",
            formula_cita_id="HDS5_3ED.5.4.3#REPARTO",
            citas_textuales=("HDS5_3ED.5.4.3#REPARTO",),
            sustitucion=(
                Magnitud("Q", Q, "m3/s",
                         "caudal de diseño del PUNTO: la columna Q_m3s del CSV "
                         "en la Familia A, y el caudal declarado del drenaje "
                         "longitudinal o del canal en las B y C",
                         cifras=CIFRAS_MAGNITUD),
                Magnitud("N", celdas,
                         "tubos" if tubos_en_paralelo else "celdas",
                         (f"de la alternativa de la obra "
                          f"({material.alternativa})"
                          if material.n_barriles is not None else
                          f"adoptado en el criterio "
                          f"'{CRITERIO_N_CELDAS_CAJON}'")
                         + "; es el mismo numero que V6 verifica",
                         cifras=None)),
            resultado=Magnitud("Q_celda", Q_celda, "m3/s",
                               "caudal de UNA celda: es el Q con que se "
                               "resuelven los pasos 4.1 a 4.4 de abajo",
                               cifras=CIFRAS_MAGNITUD),
            veredicto=Veredicto(tipo=TipoDeVeredicto.SIN_VEREDICTO,
                                explicacion="paso de calculo: no contrasta "
                                            "contra ningun umbral"),
            nota_del_proyecto=(
                "La fuente lo escribe como un SUPUESTO condicionado a barriles "
                "hidraulicamente identicos, que es lo que la seccion modela: "
                "una celda repetida N veces. Barriles distintos o con cotas "
                "distintas piden el procedimiento iterativo de HDS-5 Section "
                "3.5, que este proyecto no implementa."),
        ),)
    # EL PASO QUE DICE COMO SE CALCULAN A, P Y R, y va PRIMERO porque es el
    # que hace legible al siguiente: Manning define Q en funcion de A y de R,
    # y el num. 4.1.1.3.6 NO dice como se calcula ninguno de los dos. Ese
    # hueco lo llena la forma de la seccion, y hasta C4 la memoria lo daba por
    # sabido -- el paso de Manning afirmaba «A, P y R son los de la seccion
    # circular parcialmente llena» sin escribir ninguna de las tres formulas,
    # y con un marco esa frase habria sido ademas falsa --.
    #
    # LAS FORMULAS LAS PONE LA SECCION (`formula_geometria`), no este modulo:
    # es la misma razon por la que M4 no sabe de que forma es. Y los valores
    # que se sustituyen son los que el `Geometria` YA TRAE -- `g.A`, `g.P`,
    # `g.R`, `g.y` --: no se recalculan con `seccion.area(y)` ni con
    # `seccion.perimetro(y)`, que es exactamente lo que la regla vinculante
    # #12 existe para impedir.
    # --- T-2 --- EL BARRIL HORIZONTAL (S = 0) NO TIENE TIRANTE NORMAL, y los
    # dos pasos 4.1 lo dicen en vez de imprimir una geometria que no existe:
    # el de la seccion se resuelve en el tirante CRITICO --el unico tirante de
    # trabajo que el barril horizontal tiene antes del perfil--, y el de
    # Manning se sustituye por el paso F4.HORIZONTAL (mas abajo).
    horizontal = isinstance(normal, SinTiranteNormal)
    geometria_normal = critico.geometria if horizontal else normal.geometria
    Y_N_NO_EXISTE = "no existe (S = 0)"
    del_tirante = (
        "tirante CRITICO del paso 4.2: el barril es horizontal (S = 0) y no "
        "tiene tirante normal, de modo que la seccion se resuelve en el "
        "tirante con que el agua pasa por la salida libre"
        if horizontal else
        "tirante normal, que es el que resuelve el paso "
        "siguiente: Brent recorre ESTA misma seccion hasta que "
        "Manning iguala el caudal de diseño")
    # LA FILA DEL PASO 4.1 QUE ES LA ALTURA DEL BARRIL, para que los pasos 4.2
    # y 4.3 puedan apuntar a ella por su nombre: `magnitudes_de_forma()` la
    # pone la ULTIMA a proposito («D» en la circular, «H» en el marco), y el
    # auditor de PD midio que decir «el mismo D del paso 4.1» era falso para
    # el marco, cuyo paso 4.1 no imprime ninguna fila «D».
    fila_altura = seccion.magnitudes_de_forma()[-1].simbolo
    de_seccion = paso(
        "F4.SECCION",
        codigo="4.1",
        que="Area, perimetro mojado y radio hidraulico de la seccion, para el "
            "tirante de trabajo",
        formula=seccion.formula_geometria(),
        formula_cita_id="MC_HHD.4.1.1.3.6",
        sustitucion=seccion.magnitudes_de_forma() + (
            Magnitud("y", geometria_normal.y, "m", del_tirante,
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("A", geometria_normal.A, "m2",
                     "area hidraulica a ese tirante; sale de la formula de "
                     "arriba y no se vuelve a calcular en ningun otro sitio",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("P", geometria_normal.P, "m",
                     "perimetro mojado a ese tirante, por la misma via",
                     cifras=CIFRAS_MAGNITUD)),
        resultado=Magnitud("R", geometria_normal.R, "m",
                           "radio hidraulico A/P: es el unico de los tres que "
                           "entra en Manning, y con el la seccion queda "
                           "resuelta", cifras=CIFRAS_MAGNITUD),
        veredicto=Veredicto(tipo=TipoDeVeredicto.SIN_VEREDICTO,
                            explicacion="paso de calculo: no contrasta contra "
                                        "ningun umbral"),
        nota_del_proyecto=(
            f"La seccion es «{seccion.etiqueta()}», la que esta corrida "
            f"esta resolviendo. El numeral prescribe Manning y "
            f"define A, P y R, y no fija la forma del conducto: por eso las "
            f"formulas de arriba no son una eleccion del proyecto sino la "
            f"geometria de la seccion adoptada, y por eso mismo cambian con "
            f"ella sin que cambie el procedimiento."),
    )

    de_manning = _paso_horizontal(
        Q=Q, Q_celda=Q_celda, celdas=celdas, S=S, material=material,
        ) if horizontal else paso(
        "F4.MANNING",
        codigo="4.1",
        que="Tirante normal y velocidades en el conducto",
        formula="Q = (k_n/n) * A * R^(2/3) * S^(1/2), con k_n = K_MANNING_SI "
                "el coeficiente de unidades del SI, resuelta con Brent "
                "sobre el parametro de llenado de la seccion UNA VEZ POR "
                "CADA n del rango (n_max y n_min); A, P y R son los del paso "
                "anterior; en cada rama V = Q / A(y_n de ese n)",
        formula_cita_id="MC_HHD.4.1.1.3.6",
        # --- VE-2 (decision (b)) --- La «velocidad a tirante normal» de las
        # dos fuentes que la definen asi: cada rama con su propio tirante.
        citas_textuales=("HDS5_3ED.3.3.2#V_SALIDA_ENTRADA",
                         "HEC14.3.2.2#V_SALIDA_NORMAL"),
        sustitucion=(
            # EL COEFICIENTE DE UNIDADES VA EN LA SUSTITUCION, y hasta PD no
            # iba: la formula no es homogenea, y el 1.0 que la cierra en SI
            # estaba implicito en el (1/n). Es una constante empirica
            # dependiente de unidades como KU_SI, y la memoria la imprime
            # con su unidad y su procedencia por la misma razon que imprime
            # Ku en q*. Vale 1.0: no mueve ningun numero.
            Magnitud("k_n", K_MANNING_SI, "m^(1/3)/s",
                     "coeficiente de unidades de Manning en SI, "
                     "constantes_normativas.K_MANNING_SI: es el que hace "
                     "homogenea la formula (1.486 ft^(1/3)/s en el sistema "
                     "ingles, que NO se usa: todo el calculo opera en SI). El "
                     "Manual escribe la ec. (47) en forma SI, sin coeficiente",
                     cifras=CIFRAS_FACTOR),
            # EL Q CON QUE M3 RESOLVIO DE VERDAD (EXT-M-03): el de la celda.
            # Sin reparto es el del punto, y la procedencia lo dice.
            Magnitud("Q", Q_celda, "m3/s",
                     (f"caudal de UNA celda, Q/N con N = {celdas} del paso "
                      f"del reparto: es el que transporta el tirante de "
                      f"abajo, no el caudal del punto ({Q:.{CIFRAS_MAGNITUD}f} "
                      f"m3/s)")
                     if celdas != 1 else
                     "caudal de diseño CON QUE CORRIO el punto: la columna "
                     "Q_m3s del CSV en la Familia A, y el caudal declarado "
                     "del drenaje longitudinal o del canal en las B y C",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("S", S, "m/m",
                     "pendiente con que corrio el diseño: la del cauce salvo "
                     "que el punto declare 'S_conducto'. Es la MISMA que usa "
                     "la Fase 7 (MAT-D9)", cifras=CIFRAS_FINA),
            *seccion.magnitudes_de_forma(),
            Magnitud("n_max", material.n_para_capacidad, "",
                     f"extremo superior del rango de la Tabla Nº 09 para "
                     f"«{material.nombre}»: rama de CAPACIDAD", cifras=CIFRAS_FINA),
            Magnitud("n_min", material.n_para_velocidad_maxima, "",
                     f"extremo inferior del mismo rango: rama de EROSION",
                     cifras=CIFRAS_FINA)),
        resultado=Magnitud("y_normal", normal.geometria.y, "m",
                           "resuelto con n_max, que da mas tirante para el "
                           "mismo Q", cifras=CIFRAS_MAGNITUD),
        veredicto=Veredicto(tipo=TipoDeVeredicto.SIN_VEREDICTO,
                            explicacion="paso de calculo: no contrasta contra "
                                        "ningun umbral"),
        nota_del_proyecto=(
            # --- VE-2 (decision (b)) --- DOS RESOLUCIONES, DOS TIRANTES. La
            # nota decia «se resuelve DOS veces» sobre un codigo que resolvia
            # una y recalculaba la otra velocidad sobre la misma geometria;
            # hoy es literal, y la nota imprime el tirante de cada rama.
            f"La seccion se resuelve DOS veces, una por extremo del rango de "
            f"n, cada una con SU tirante normal. Con n_max: y_n = "
            f"{normal.geometria.y:.3f} m (el resultado de arriba: el tirante "
            f"de capacidad, que juzga V1) y V_sedimentacion = "
            f"{normal.V_sedimentacion:.3f} m/s (estimacion BAJA, para el piso "
            f"de V2). Con n_min: y_n = {normal.geometria_erosion.y:.3f} m y "
            f"V_erosion = Q / A(y_n) = {Q_celda:.{CIFRAS_MAGNITUD}f} / "
            f"{normal.geometria_erosion.A:.{CIFRAS_MAGNITUD}f} = "
            f"{normal.V_erosion:.3f} m/s (estimacion ALTA, para los techos: "
            f"V3 y el d50 de la Fase 6). Cada velocidad es la de su propio "
            f"tirante y cumple Q = V*A con su area: la velocidad a tirante "
            f"normal del HDS-5 (num. 3.3.2) y de HEC-14 (num. 3.2.2, cuyo "
            f"ejemplo resuelve un tirante por cada n). No hay una «la» "
            f"velocidad: un piso y un techo tienen extremos conservadores "
            f"opuestos. Usar los DOS extremos de la Tabla Nº 09, y cual para "
            f"que, es adopcion del proyecto: la tabla da minimo, normal y "
            f"maximo sin regla de columna (ficha VE2-A)."),
    )

    # SU FUNDAMENTO YA NO ES `F4.CONTROL`, Y NO ES UN CAMBIO COSMETICO. Ese
    # fundamento dice, literalmente, «Carga a la entrada HW por los dos
    # controles del HDS-5, entrada y salida, y adopcion del mayor»: describe
    # OTRO paso, y este lo tomaba prestado porque no habia uno propio. El
    # propio lo redacto CN en la §15.7 del plan de la Familia C -- `F4.YC_RECT`
    # --, y explica por que el critico se calcula: porque DOS pasos
    # posteriores lo consumen (la Forma 1 por H_c, y h_o del control de
    # salida). Vale para las dos formas, y por eso lo usan las dos.
    #
    # DESDE T-0 EL CODIGO DEL PASO ES `F4.YC` (INF-5.1.10): `F4.YC_RECT`
    # nombraba solo a la rectangular y el paso se emite tambien para la
    # circular. El nombre anterior sigue resolviendo como alias
    # (`normativa.fundamentos.ALIAS_DE_FUNDAMENTO`) para quien lea una traza
    # guardada. Y gana `formula_cita_id`, que no tenia (C4-1): la condicion
    # de flujo critico tal como la escribe el HDS-5 en su pag. A.3
    # (`HDS5_3ED.A.3.1#CRITICO`), que no depende de la forma de ecuacion --
    # las dos formulas de abajo son esa misma condicion, resuelta por Brent o
    # despejada --.
    #
    # LA FORMULA SI DEPENDE DE LA VIA, y `critico.cerrado` es quien lo sabe.
    # Imprimir «resuelta con Brent» sobre un numero que salio de una formula
    # cerrada dejaria al revisor sin poder rehacerlo, que es exactamente el
    # defecto que C3 tuvo que corregir en el paso de la Forma 2.
    magnitudes_criticas = [
        Magnitud("Q", Q_celda, "m3/s",
                 "el mismo caudal del paso de Manning"
                 + (": el de UNA celda" if celdas != 1 else ""),
                 cifras=CIFRAS_MAGNITUD),
        *seccion.magnitudes_de_forma()]
    if critico.cerrado:
        magnitudes_criticas.append(
            Magnitud("T", critico.geometria.T, "m",
                     "ancho superficial en el estado critico. Es el que la "
                     "solucion cerrada divide (q = Q/T), y la solucion es "
                     "cerrada precisamente porque en esta forma NO depende "
                     "del tirante", cifras=CIFRAS_FACTOR))

    de_critico = paso(
        "F4.YC",
        codigo="4.2.1",
        que="Tirante critico de la seccion",
        formula=("y_c = (q^2/g)^(1/3) con q = Q/T: la solucion CERRADA de "
                 "Q^2/g = A^3/T cuando T no depende del tirante -- sin Brent"
                 if critico.cerrado else
                 "Q^2 / g = A^3 / T, resuelta con Brent sobre el parametro de "
                 "llenado de la seccion"),
        formula_cita_id="HDS5_3ED.A.3.1#CRITICO",
        sustitucion=tuple(magnitudes_criticas),
        resultado=Magnitud("y_c", critico.y_c, "m",
                           "tirante critico; no depende de n",
                           cifras=CIFRAS_MAGNITUD),
        veredicto=Veredicto(tipo=TipoDeVeredicto.SIN_VEREDICTO,
                            explicacion="paso de calculo"),
        # SE CONDICIONA POR FORMA, y antes no: la nota afirmaba sin matiz que
        # el critico entra «en la Forma 1 del control de entrada», y bajo
        # Forma 2 la ec. (A.2) NO usa H_c. Se imprimia igual en las dos.
        nota_del_proyecto=(
            ("Entra en las dos piezas siguientes: en la Forma 1 del control "
             "de entrada (por H_c) y en h_o del control de salida. Se "
             "resuelve UNA vez."
             if material.hds5.forma == FORMA_1 else
             "Esta carta es de FORMA 2 y su ecuacion de control de entrada "
             "-- la (A.2) -- NO usa H_c. El tirante critico se resuelve igual "
             "porque lo necesita h_o del control de salida, y solo para eso. "
             "Se resuelve UNA vez.")
            + (" La seccion despeja el critico y la solucion es EXACTA: no "
               "hay convergencia que pueda fallar."
               if critico.cerrado else
               " En esta forma la ecuacion es trascendente en el parametro de "
               "llenado y hace falta un segundo Brent, distinto del de "
               "Manning: no interviene ni n ni S.")
            # EL TECHO, IMPRESO SOLO CUANDO MUERDE. La comparacion es ciega a
            # la forma --`seccion.altura` es el contrato del protocolo-- y en
            # la circular no se dispara nunca, porque alli el tirante critico
            # se acerca a D sin alcanzarlo. Sin esta linea, un punto con el
            # critico topado imprimiria el numero topado sin decir que lo
            # esta, que es la mitad silenciosa del defecto.
            + (f" El tirante critico ALCANZA la altura interior del barril "
               f"({seccion.altura:.{CIFRAS_MAGNITUD}f} m) y queda topado ahi: "
               f"el HDS-5 (num. 3.3.3, pag. impresa 3.24) establece que el "
               f"tirante critico no puede exceder la altura interior, y sus "
               f"cartas del Apendice C lo acotan igual. Sin ese techo el "
               f"calculo daria un area critica MAYOR que la del barril "
               f"entero."
               if critico.y_c >= seccion.altura else "")),
    )

    # EL PASO QUE DICE QUE ECUACION SE USO, y va ANTES del control de entrada
    # porque es lo primero que un revisor necesita saber para poder rehacer el
    # numero: ver K y M sin saber en que ecuacion entraron no permite
    # reconstruir nada. Su `por_que` es `F4.FORMA_HDS5` TAL CUAL lo dejo C2 en
    # el registro, con sus tres citas ya verificadas -- no se redacta otra vez
    # aqui, que seria la segunda copia que NOR-MEM-01 persigue --.
    forma = material.hds5.forma
    de_forma = paso(
        "F4.FORMA_HDS5",
        codigo="4.2",
        que="Forma de la ecuacion de control de entrada del HDS-5",
        formula=("Forma 1: HW/D = H_c/D + K*(q*)^M + Ks*S, ec. (A.1)  |  "
                 "Forma 2: HW/D = K*(q*)^M, ec. (A.2), SIN el termino Ks*S"),
        formula_cita_id="HDS5_3ED.A.2",
        sustitucion=(
            Magnitud("Equation Form", forma, "",
                     "columna de la Tabla A.1 para la carta de esta "
                     "embocadura; no la elige el proyectista",
                     cifras=CIFRAS_FACTOR),
            Magnitud("K", material.hds5.K, "",
                     f"constante de la carta, ajustada a la Forma {forma}",
                     cifras=CIFRAS_FINA),
            Magnitud("M", material.hds5.M, "",
                     f"exponente de la carta, ajustado a la Forma {forma}",
                     cifras=CIFRAS_FINA)),
        resultado=Magnitud("forma aplicada", forma, "",
                           f"se resuelve con la ecuacion "
                           f"({'A.1' if forma == FORMA_1 else 'A.2'}) del "
                           f"num. A.2.1", cifras=CIFRAS_FACTOR),
        veredicto=Veredicto(tipo=TipoDeVeredicto.SIN_VEREDICTO,
                            explicacion="paso de calculo"),
        citas_textuales=("HDS5_3ED.A.3#FORMAS",),
        # AQUI VIVIO LA VIA 2 DEL CANAL DE DISCREPANCIAS, de I3 a D9: este
        # paso declaraba `discrepancias=("DIS-HR-FORMAS-HDS5",)` porque D-9
        # hablaba del NUMERO que este paso sustituye -- la forma de la
        # ecuacion, que la v8 rotulaba «Forma 1» sin decir que existiera la
        # 2 --, no de un texto que el paso entrecomille: el caso exacto para
        # el que `PasoDeMemoria.discrepancias` existe. D9 corrigio la v8 (los
        # cinco puntos de la bitacora §16.19 de ruta_familia_c.md), paso la
        # discrepancia a RESUELTA y retiro la tupla EN EL MISMO COMMIT, porque
        # la guardia de `paso()` no admite resueltas: quien abra hoy la v8
        # encuentra la Forma 2 escrita y no hay nada que defender. La via
        # queda censada sin usuario de produccion (ficha D9-01 de
        # docs/decisiones_diferidas.md y
        # `test_la_via_del_paso_quedo_sin_usuario_al_resolver_FORMAS`); el
        # `Fundamento` de este paso sigue citando TA.1, A.2 y A.3#FORMAS, y
        # por esa puerta (via 1) le seguiria llegando cualquier discrepancia
        # viva sobre esos numerales.
        nota_del_proyecto=(
            f"Esta corrida usa la FORMA {forma}. "
            + ("La Forma 1 lleva el termino de correccion por pendiente "
               "Ks*S; la Forma 2 no lo lleva, y por eso no aparece en la "
               "sustitucion del paso siguiente cuando gobierna la Forma 2."
               if forma == FORMA_1 else
               "La Forma 2 NO lleva el termino Ks*S: no se omite aqui, es "
               "que la ec. (A.2) no lo tiene. Ks sigue entrando en la rama "
               "SUMERGIDA, que es la ec. (A.3) y es comun a las dos formas.")),
    )

    # LA FORMULA Y LA SUSTITUCION DEPENDEN DE LA FORMA, y hasta que un auditor
    # lo vio NO era asi: bajo Forma 2 este paso imprimia la ec. (A.1) entera
    # -- con su H_c/D y su Ks*S -- y metia `Ks` en la sustitucion, para
    # explicar un numero que sale de la (A.2), que no tiene ninguno de los
    # dos. Es el MISMO defecto que esta sesion existe para impedir, mudado del
    # docstring al reporte; y el paso `de_forma`, unas lineas mas arriba,
    # PROMETIA POR ESCRITO que no pasaba.
    #
    # `Ks` entra en la sustitucion solo si el numero impreso lo contiene: en
    # Forma 1 siempre, y en Forma 2 solo cuando la rama es sumergida o de
    # transicion -- la (A.3) si lo lleva, y la recta lo hereda por su extremo
    # superior --.
    ks_participa = (material.hds5.forma == FORMA_1
                    or entrada.regimen is not RegimenEntrada.NO_SUMERGIDO)
    if material.hds5.forma == FORMA_1:
        _no_sumergida = "HW/D = H_c/D + K*(q*)^M + Ks*S, ec. (A.1)"
    else:
        _no_sumergida = "HW/D = K*(q*)^M, ec. (A.2) -- sin H_c/D y sin Ks*S"
    magnitudes = [
        Magnitud("q*", entrada.q_estrella, "",
                 "caudal adimensional Ku*Q/(A_llena*D^0.5); decide la "
                 "rama", cifras=CIFRAS_MAGNITUD)]
    # --- aud2 m-05 (H-06 de la auditoria de la memoria, 07/12) --- Las
    # constantes de la rama y la pendiente: sin ellas el HW/D impreso no se
    # rehace con la sustitucion sola (K y M estaban solo en el paso de la
    # forma; H_c, c, Y y S no estaban).
    hds5 = material.hds5
    con_rama_libre = entrada.regimen is not RegimenEntrada.SUMERGIDO
    con_rama_sumergida = entrada.regimen is not RegimenEntrada.NO_SUMERGIDO
    if con_rama_libre:
        magnitudes.extend((
            Magnitud("K", hds5.K, "", "constante de la carta (Tabla A.1), "
                     f"Forma {hds5.forma}", cifras=CIFRAS_FINA),
            Magnitud("M", hds5.M, "", "exponente de la carta (Tabla A.1), "
                     f"Forma {hds5.forma}", cifras=CIFRAS_FINA)))
        if hds5.forma == FORMA_1 and entrada.piso is None:
            magnitudes.append(
                Magnitud("H_c", entrada.critico.H_c, "m",
                         "energia especifica critica del paso 4.2.1 (el H_c "
                         "de la ec. (A.1))", cifras=CIFRAS_MAGNITUD))
    if con_rama_sumergida:
        magnitudes.extend((
            Magnitud("c", hds5.c, "", "constante de la rama sumergida "
                     "(Tabla A.1, ec. (A.3))", cifras=CIFRAS_FINA),
            Magnitud("Y", hds5.Y, "", "constante de la rama sumergida "
                     "(Tabla A.1, ec. (A.3))", cifras=CIFRAS_FINA)))
    if ks_participa:
        magnitudes.append(
            Magnitud("Ks", material.hds5.Ks, "",
                     "correccion por pendiente de la formulacion del HDS-5; "
                     "NO figura en la Tabla A.1", cifras=CIFRAS_FACTOR))
        magnitudes.append(
            Magnitud("S", S, "m/m", "pendiente del conducto con que corre el "
                     "control (la del termino Ks*S)", cifras=CIFRAS_FINA))
    # EL D QUE CIERRA LA DIMENSION, y hasta PD no estaba: las ecuaciones de
    # arriba dan HW/D, adimensional, y el resultado del paso es HW_entrada en
    # metros. Sin el D en la sustitucion el paso no cerraba por si solo (lo
    # midio el piloto dimensional de I4). Es `seccion.altura`, el mismo
    # numero con que `control_entrada` multiplica HW/D: no se recalcula.
    magnitudes.append(
        Magnitud("D", seccion.altura, "m",
                 f"altura interior del barril, el «D» de HDS-5, con que HW/D "
                 f"pasa a HW_entrada: es la fila «{fila_altura}» del paso 4.1"
                 + ("" if fila_altura == "D" else
                    " (la altura del marco; el diametro en la circular)"),
                 cifras=cifras_de_dimension(seccion.altura)))
    # LOS DOS EXTREMOS DE LA RECTA, solo cuando la rama es la de transicion
    # (EXT-M-04): un HW «por la recta» sin los dos numeros entre los que se
    # interpolo no se puede rehacer. El inferior se evalua para Q_lo, el
    # caudal de q* = 3.5, y bajo Forma 1 con el H_c de ESE caudal.
    if entrada.transicion is not None:
        t = entrada.transicion
        magnitudes.append(
            Magnitud("Q_lo", t.Q_lo, "m3/s",
                     f"caudal que corresponde a q* = {Q_LIM_NO_SUMERGIDO}: "
                     f"{Q_LIM_NO_SUMERGIDO}*A_llena*D^0.5/Ku. El extremo "
                     "inferior de la recta es la rama no sumergida para ESTE "
                     "caudal, no para el del punto", cifras=CIFRAS_MAGNITUD))
        if t.H_c_lo is not None:
            magnitudes.append(
                Magnitud("H_c_lo", t.H_c_lo, "m",
                         "energia especifica critica de Q_lo, resuelta con el "
                         "mismo solver del paso 4.2.1: es el H_c que entra en "
                         "la ec. (A.1) del extremo inferior", cifras=CIFRAS_MAGNITUD))
        magnitudes.append(
            Magnitud("HW_lo", t.HW_lo, "m",
                     f"extremo inferior: la rama no sumergida en q* = "
                     f"{Q_LIM_NO_SUMERGIDO}, por D", cifras=CIFRAS_MAGNITUD))
        magnitudes.append(
            Magnitud("HW_hi", t.HW_hi, "m",
                     f"extremo superior: la ec. (A.3) en q* = "
                     f"{Q_LIM_SUMERGIDO}, por D", cifras=CIFRAS_MAGNITUD))

    # EL PISO ADOPTADO (PF-1, PC-03), solo cuando la ecuacion devolvio una
    # carga nula o negativa y el criterio `hw_entrada_fuera_de_rango` esta
    # declarado «energia_critica»: la memoria imprime lo que la ecuacion dio,
    # el S* de la carta y lo que se adopto en su lugar. Sin piso, nada de
    # esto aparece, que es el caso de todo el corredor del repositorio.
    piso = entrada.piso
    if piso is not None:
        magnitudes.append(
            Magnitud("HW/D_formula", piso.HW_sobre_D_formula, "",
                     "lo que la ecuacion de control de entrada devolvio con "
                     "la correccion por pendiente Ks*S: nulo o negativo, una "
                     "lamina bajo el fondo del conducto (MAT-D10)",
                     cifras=CIFRAS_MAGNITUD))
        if piso.S_limite is not None:
            magnitudes.append(
                Magnitud("S*", piso.S_limite, "m/m",
                         "pendiente desde la que la ecuacion deja de entregar "
                         "carga para este Q y este D: S* = X/(-Ks), con X el "
                         "HWi/D sin el termino de pendiente "
                         "(`pendiente_limite_de_signo`)", cifras=CIFRAS_MAGNITUD))
        magnitudes.append(
            Magnitud("H_c", entrada.critico.H_c, "m",
                     "energia especifica critica del paso 4.2.1, adoptada como "
                     f"piso de la carga por el criterio [A] '{piso.criterio}' "
                     f"= «{piso.adoptado}»", cifras=CIFRAS_MAGNITUD))
    nota_del_piso = ("" if piso is None else
                     f" LA CARGA IMPRESA ES UN PISO ADOPTADO, no la ecuacion: "
                     f"para este Q y este D la correccion por pendiente Ks*S "
                     f"dejo HW/D en {piso.HW_sobre_D_formula:.5f}, y el "
                     f"criterio [A] '{piso.criterio}' esta declarado "
                     f"«{piso.adoptado}», de modo que HW_entrada = H_c. Es una "
                     f"adopcion del proyectista sobre un vacio de HDS-5 (PC-03, "
                     f"PF-1): ni la hoja de ruta ni la fuente fijan que carga "
                     f"corresponde fuera del rango de la correccion.")

    de_entrada = paso(
        "F4.CONTROL",
        codigo="4.2",
        que="Carga a la entrada bajo CONTROL DE ENTRADA",
        formula=(f"no sumergido (q* <= {Q_LIM_NO_SUMERGIDO}): {_no_sumergida}"
                 f"  |  sumergido (q* >= {Q_LIM_SUMERGIDO}): "
                 f"HW/D = c*(q*)^2 + Y + Ks*S, ec. (A.3)  |  entre ambos, "
                 f"recta entre los extremos de validez"),
        formula_cita_id="HDS5_3ED.A.2",
        sustitucion=tuple(magnitudes),
        resultado=Magnitud("HW_entrada", entrada.HW, "m",
                           f"carga sobre el fondo de la entrada, regimen "
                           f"«{entrada.regimen.value}»"
                           + ("" if piso is None else
                              f"; PISO adoptado por '{piso.criterio}'"),
                           cifras=CIFRAS_MAGNITUD),
        veredicto=Veredicto(tipo=TipoDeVeredicto.SIN_VEREDICTO,
                            explicacion="paso de calculo"),
        # --- T-2 --- EL PISO, COMO ELECCION CON FUNDAMENTO. Hasta T-2 la
        # adopcion solo se contaba en la nota del paso, en prosa del modulo;
        # ahora viaja como `EleccionDeProyecto` cuyo `por_que` sale de
        # `F4.PISO_HW` (verbo DEFINE, sostenido por HDS5_3ED.A.2.1#FORMA_1).
        elecciones=(() if piso is None else (eleccion(
            "F4.PISO_HW",
            que_se_adopto="carga de control de entrada cuando la correccion "
                          "por pendiente Ks*S la deja nula o negativa",
            valor=str(piso.adoptado),
            entre=tuple(str(v) for v in
                        ca.criterio(CRITERIO_HW_FUERA_DE_RANGO).sensibilidad),
            de_donde=f"el criterio '{piso.criterio}' [A]: la fuente define "
                     "la Forma 1 como H_c ajustada con factores de "
                     "correccion y no dice que hacer cuando el de pendiente "
                     "anula la carga",
            cita_id="HDS5_3ED.A.2.1#FORMA_1",
            clave_criterio=piso.criterio),)),
        nota_del_proyecto=(
            "Las constantes K, M, c e Y salen de la Tabla A.1, carta y "
            "escala de la embocadura adoptada; las ECUACIONES salen del num. "
            "A.2, no de esa tabla (NOR-HDS-03). "
            + ("Ks aparece en la sustitucion porque el numero de arriba lo "
               "contiene." if ks_participa else
               "Esta carta es de Forma 2 y la rama aplicada es la NO "
               "sumergida: el numero de arriba no lleva Ks*S, y por eso Ks "
               "no aparece en la sustitucion.")
            + nota_del_piso),
    )

    de_salida = paso(
        "F4.HO",
        codigo="4.3",
        que="Carga a la entrada bajo CONTROL DE SALIDA, y las condiciones de "
            "uso que la fuente pone a h_o",
        formula="HW = H + h_o - S*L, con h_o = max(TW, (y_c + D)/2)",
        formula_cita_id="HDS5_3ED.3.3.3#HO",
        citas_textuales=("HDS5_3ED.3.3.3#HO", "HDS5_3ED.3.3.3#HO_SUMERGIDA"),
        sustitucion=(
            Magnitud("H", salida.H, "m",
                     "perdida de carga en el barril, con n_max y la longitud "
                     "del conducto", cifras=CIFRAS_MAGNITUD),
            # ke ENTRA EN LA SUSTITUCION AUNQUE NO ESTE EN LA FORMULA DE
            # ARRIBA, y hace falta: es el unico sumando de H que sale de una
            # DECLARACION y no de la geometria, de modo que sin el la memoria
            # publicaba un H sin decir de donde venia su termino de entrada.
            # Con el marco la procedencia lleva ademas la fila Y su rotulo de
            # agrupacion, porque en el bloque «Box, Reinforced Concrete» tres
            # filas se rotulan igual y el numero no identifica ninguna.
            Magnitud("ke", salida.ke, "",
                     _procedencia_ke(salida), cifras=CIFRAS_FACTOR),
            Magnitud("TW", TW, "m",
                     "tirante en el receptor durante la avenida, sobre el "
                     "fondo de la SALIDA. No es una cota",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("(y_c + D)/2", (critico.y_c + seccion.altura) / 2, "m",
                     "aproximacion de la linea de energia del HDS-5",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("h_o", salida.h_o, "m",
                     "el mayor de los dos anteriores"
                     + (" (manda TW: la salida esta ahogada)"
                        if salida.ahogado_por_TW else
                        " (manda la aproximacion geometrica)"),
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("S*L", salida.caida, "m",
                     "caida del conducto entre entrada y salida",
                     cifras=CIFRAS_MAGNITUD),
            # LA MAGNITUD QUE EL UMBRAL JUZGA SE IMPRIME, y hasta PD no se
            # imprimia: el resultado del paso es HW_salida en metros y el
            # umbral de la fuente es sobre HW/D, adimensional, de modo que el
            # veredicto y su margen se calculaban sobre un numero que la
            # memoria no mostraba (lo midio el piloto dimensional de I4). Se
            # traen el D y el cociente ya calculado (`salida.HW_sobre_D`, el
            # mismo objeto que decide `h_o_fuera_de_rango`): no se recalcula
            # nada y no cambia que se compara ni el veredicto.
            Magnitud("D", seccion.altura, "m",
                     f"altura interior del barril, el «D» de HDS-5, con que "
                     f"HW_salida se lleva a HW/D para el umbral de abajo: es "
                     f"la fila «{fila_altura}» del paso 4.1"
                     + ("" if fila_altura == "D" else
                        f" (la altura del marco, que NO es la «{fila_altura}» "
                        "de perdida de carga de esta misma sustitucion)"),
                     cifras=cifras_de_dimension(seccion.altura)),
            Magnitud("HW/D", salida.HW_sobre_D, "",
                     "HW_salida/D: la magnitud sobre la que se juzga el "
                     "umbral de abajo y sobre la que se calcula el margen del "
                     "veredicto; es el mismo cociente que decide si h_o esta "
                     "fuera de rango",
                     cifras=CIFRAS_MAGNITUD)),
        resultado=Magnitud("HW_salida", salida.HW, "m",
                           "carga sobre el fondo de la entrada",
                           cifras=CIFRAS_MAGNITUD),
        umbral=Umbral(
            descripcion="HW/D minimo (sobre el HW/D de la sustitucion) por "
                        "debajo del cual la fuente dice que la aproximacion "
                        "de h_o NO debe usarse",
            valor=H_O_HW_SOBRE_D_MIN, unidad="",
            cita_id="HDS5_3ED.3.3.3#HO_1_2D",
            caracter="EXIGENCIA sobre el USO de la aproximacion, no sobre el "
                     "diseño: la fuente no prohibe el conducto, dice que su "
                     "propio numero no es de fiar ahi",
            aplicacion="h_o se calcula SIEMPRE; los dos limites se evaluan "
                       "punto por punto y solo cuentan si el control de "
                       "SALIDA gobierna, que es como la fuente los escribe. "
                       "Bajo 0.75 la aproximacion NO se usa: el HW del punto "
                       "es el del remanso del paso 4.3d (pag. 3.12: «backwater "
                       "calculations are required»). La tercera condicion "
                       "--que el barril fluya lleno en la mayor parte de su "
                       "longitud-- se MIDE en el paso 4.3c con el perfil de "
                       "la lamina."),
        # NO_CUMPLE Y NO DIFERIDO bajo 0.75 desde E-A, y memoria y pipeline
        # dicen lo mismo (SIS-A-07): la condicion de uso de la aproximacion
        # NO se cumple y, en consecuencia, la aproximacion NO se usa --el HW
        # del punto es el del remanso (4.3d) o, si el remanso no alcanza la
        # entrada, gobierna la entrada--. Hasta E-A no habia remanso y el
        # paso decia DIFERIDO con el bloqueo «metodo no evaluable». La
        # bandera `ResultadoHidraulico.h_o_fuera_de_rango` que la compuerta
        # de `servicio` lee queda en False con perfil.
        # --- perfil-hy8 --- con el perfil como METODO (criterio
        # 'metodo_control_salida') la aproximacion se imprime y no es la carga
        # de salida en ningun rango: sus condiciones de uso no se juzgan.
        veredicto=Veredicto(
            tipo=(TipoDeVeredicto.SIN_VEREDICTO if rige_perfil
                  else TipoDeVeredicto.NO_CUMPLE
                  if (gobierna_salida and salida.h_o_fuera_de_rango)
                  else TipoDeVeredicto.CUMPLE if gobierna_salida
                  else TipoDeVeredicto.SIN_VEREDICTO),
            margen=salida.HW_sobre_D - H_O_HW_SOBRE_D_MIN,
            unidad="",
            explicacion=(
                (f"el criterio '{CRITERIO_METODO_SALIDA}' declara el perfil "
                 f"como metodo ({perfil.metodo}): la aproximacion de arriba "
                 "se imprime y NO es la carga de salida del punto en ningun "
                 "rango --la sustituye el perfil del paso 4.3d, como en la "
                 "opcion de perfiles de HY-8 (HDS-5 num. 3.5.3)--, y sus "
                 "condiciones de uso no se juzgan")
                if rige_perfil and perfil.usa_perfil else
                (f"con la envolvente (criterio '{CRITERIO_METODO_SALIDA}' = "
                 f"{perfil.metodo}) rige el PERFIL, que pide mas carga que la "
                 "aproximacion de arriba (paso 4.3e): la aproximacion se "
                 "imprime y NO es la carga de salida del punto, y sus "
                 "condiciones de uso no se juzgan")
                if rige_perfil else
                ("gobierna el control de ENTRADA: el HW de salida no es la "
                 "carga de este punto y las condiciones de h_o no aplican, "
                 "que es como la fuente las condiciona"
                 + (". Y gobierna porque el remanso del paso 4.3d no alcanza "
                    "la entrada: la aproximacion de arriba esta ademas fuera "
                    "de su rango (HW/D < 0.75) y no compite"
                    if sustituye else ""))
                if not gobierna_salida else
                "HW/D por debajo de 0.75 bajo control de salida, donde la "
                "fuente dice que la aproximacion de h_o no debe usarse, y el "
                "perfil de la lamina que la sustituiria no es evaluable en "
                "esta combinacion (paso 4.3e): el HW de arriba NO es un "
                "resultado del metodo y el punto queda como metodo no "
                "evaluable"
                if salida.h_o_fuera_de_rango and sin_perfil else
                "HW/D por debajo de 0.75 bajo control de salida, donde la "
                "fuente dice que la aproximacion de h_o no debe usarse: el "
                "HW de arriba NO es la carga del punto sino un numero fuera "
                "del dominio del metodo, y la carga es la del REMANSO del "
                "paso 4.3d (pag. 3.12: «For lower headwaters, backwater "
                "calculations are required»)"
                if salida.h_o_fuera_de_rango else
                "HW/D por debajo de 1.2: la fuente pide cautela, el barril "
                "puede fluir parcialmente lleno; el remanso del paso 4.3d es "
                "la comprobacion que la fuente pide"
                if salida.h_o_requiere_cautela else
                "HW/D dentro del rango de validez que la fuente declara")),
        nota_del_proyecto=(
            "HABIA UNA CIRCULARIDAD, y el paso 4.3c/4.3d la deshace: el HW "
            "con que se evaluan los dos limites es el que produce la propia "
            "aproximacion, de modo que un h_o sobreestimado puede hacer que "
            "el control de salida gobierne un punto donde no gobernaria. "
            "Desde E-A, bajo 0.75 el remanso decide: si no alcanza la "
            "entrada, el control de salida no impone carga y gobierna la "
            "entrada."),
    )

    # EL PASO DEL REGIMEN (EXT-3), despues del control de salida porque
    # necesita saber cual gobierna y antes de la adopcion porque V1, V2 y la
    # Fase 6 leen de aqui. El `resultado` es EL MISMO objeto `Magnitud` que
    # viaja en `ResultadoHidraulico.V_salida`: una lectura, no dos.
    de_regimen = paso(
        "F4.REGIMEN",
        codigo="4.3b",
        que="Regimen del barril y velocidad a la salida (HDS-5 3.1.6)",
        formula="regimen = LLENO si TW >= D, PARCIALMENTE LLENO si no; "
                "V_salida = Q_celda / A(y_salida), con y_salida = "
                "min(D, max(TW, y_c)) bajo control de salida, salvo con "
                "TW < y_c, donde V_salida = max(Q_celda / A(y_o), V_erosion) "
                "con y_o el tirante de borde de HEC-14 (Figuras 3.3 y 3.4; "
                "y_c donde la figura no da lectura) y V_erosion solo si con "
                "n_min el tirante normal es supercritico; bajo control "
                "de entrada "
                + ("V_salida = Q_celda / A(y_n_min), la velocidad del "
                   "tirante normal resuelto con n_min, y y_salida = y_n, el "
                   "tirante normal de registro (n_max)"
                   if regimen.por_el_perfil is None else FORMULA_POR_EL_PERFIL),
        formula_cita_id="HDS5_3ED.3.1.6#V_SALIDA",
        citas_textuales=("HDS5_3ED.3.1.6#V_SALIDA", "HDS5_3ED.3.1.6#V_SALIDA_TW",
                         "HDS5_3ED.3.3.2#V_SALIDA_ENTRADA",
                         "HDS5_3ED.3.1.3#SUMERGENCIA",
                         *_citas_del_borde(regimen.borde),
                         *(() if regimen.por_el_perfil is None
                           else CITAS_POR_EL_PERFIL)),
        sustitucion=(
            Magnitud("TW", TW, "m",
                     "tirante en el receptor sobre el fondo de la SALIDA, el "
                     "mismo del paso 4.3", cifras=CIFRAS_MAGNITUD),
            Magnitud("D", seccion.altura, "m",
                     f"altura interior del barril, la fila «{fila_altura}» "
                     f"del paso 4.1", cifras=cifras_de_dimension(seccion.altura)),
            Magnitud("y_c", critico.y_c, "m", "tirante critico del paso 4.2",
                     cifras=CIFRAS_MAGNITUD),
            (Magnitud("y_n", Y_N_NO_EXISTE, "",
                      "barril horizontal: no hay tirante normal (paso 4.1), "
                      "y la velocidad a la salida se mide en min(D, max(TW, "
                      "y_c)) cualquiera que sea el control", cifras=None)
             if horizontal else
             Magnitud("y_n", normal.geometria.y, "m",
                      "tirante normal del paso 4.1, con n_max",
                      cifras=CIFRAS_MAGNITUD)),
            # --- VE-2 (decision (b)) --- Bajo control de ENTRADA la
            # velocidad de salida es la del tirante normal de n_min, y ese
            # tirante se imprime: sin el, la formula de arriba no se puede
            # rehacer con los numeros del paso.
            *(() if horizontal or control is not ControlGobernante.ENTRADA
              else (Magnitud("y_n_min", normal.geometria_erosion.y, "m",
                             ("tirante normal del paso 4.1 resuelto con n_min: "
                              "el de la velocidad de salida bajo control de "
                              "entrada (HDS-5 3.3.2; HEC-14 3.2.2), con area "
                              if regimen.por_el_perfil is None else
                              "tirante normal del paso 4.1 resuelto con n_min: "
                              "la asintota de la S2 de diseño; con el perfil la "
                              "velocidad de salida es la de y_salida_n_min "
                              "(abajo), que vale esta solo si la S2 alcanza el "
                              "normal antes de la salida; area ")
                             + f"A = {normal.geometria_erosion.A:.{CIFRAS_MAGNITUD}f} "
                             "m2", cifras=CIFRAS_MAGNITUD),)),
            Magnitud("Q_celda", Q_celda, "m3/s",
                     "caudal de UNA celda, el mismo con que se resolvieron "
                     "los pasos 4.1 a 4.3", cifras=CIFRAS_MAGNITUD),
            Magnitud("regimen", regimen.regimen.value, "",
                     "LLENO cuando TW >= D: la salida esta sumergida y la "
                     "seccion de salida y el tramo aguas abajo van llenos, sin "
                     "borde libre y a Q_celda/A_llena; bajo control de ENTRADA "
                     "el tramo de aguas arriba sigue supercritico y un resalto "
                     "lo llena hacia la salida (HDS-5 3.1.3, pag. 3.2), de modo "
                     "que LLENO no significa presion en toda la longitud. "
                     "PARCIALMENTE LLENO en otro caso, y con TW < D esta "
                     "corrida NO estima cuanto llena: exige el perfil de la "
                     "lamina de agua",
                     cifras=None),
            Magnitud("V_llena", regimen.V_llena, "m/s",
                     "Q_celda / A_llena: la velocidad del regimen LLENO, sin n "
                     "porque a seccion llena no hay tirante que resolver. Es la "
                     "que V2 compara cuando el barril va lleno",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("y_salida", regimen.y_salida, "m",
                     "tirante a la salida: min(D, max(TW, y_c)) bajo control "
                     "de salida, el mismo con que se mide la velocidad salvo "
                     "con TW < y_c, donde la velocidad se mide en el BORDE "
                     "(y_o) y este es el tirante de registro del barril; bajo "
                     "control de entrada y_n, el tirante normal de registro "
                     "(n_max), y la velocidad se mide con y_n_min"
                     if regimen.por_el_perfil is None else
                     "tirante a la salida bajo control de ENTRADA con el perfil "
                     "como metodo: el de la rama de REGISTRO (n_max) del "
                     "perfil, abajo; la velocidad es la de la rama de n_min",
                     cifras=CIFRAS_MAGNITUD),
            *_magnitudes_del_borde(regimen.borde, normal),
            *_magnitudes_por_el_perfil(regimen.por_el_perfil, seccion.altura),
            Magnitud("control", control.value, "",
                     "el control que gobierna, del paso 4.4", cifras=None)),
        resultado=regimen.V_salida,
        veredicto=Veredicto(tipo=TipoDeVeredicto.SIN_VEREDICTO,
                            explicacion="paso de calculo: no contrasta contra "
                                        "ningun umbral. Lo que juzga V1 y V2 "
                                        "esta en la Fase 5, y lo que recibe "
                                        "la Fase 6 es V_salida"),
        nota_del_proyecto=(
            "Bajo control de SALIDA con el barril PARCIALMENTE LLENO el "
            "tirante y la velocidad DENTRO del conducto no son los del flujo "
            "uniforme: salen del perfil de la lamina de agua del paso 4.3c "
            "(HDS-5 Section 3.5), y V1 y V2 comparan su tirante maximo y su "
            "velocidad minima. No se inventa un criterio de llenado. La "
            "velocidad A LA SALIDA es la de arriba."),
    )

    # LOS DOS PASOS DEL PERFIL (E-A, pieza 6): 4.3c mide la longitud a
    # seccion llena --y con ella juzga la primera condicion de uso de h_o,
    # que hasta E-A solo se declaraba-- y 4.3d da la carga a la entrada por
    # remanso, que bajo 0.75D sustituye a la aproximacion del paso 4.3 y por
    # encima la comprueba. Van despues del regimen y antes de la adopcion,
    # porque la adopcion lee el HW efectivo que 4.3d decide.
    citas_perfil = ("HDS5_3ED.3.1.4#REMANSO", "HDS5_3ED.3.1.4#EMPALME",
                    "HDS5_3ED.3.1.4#HW_REMANSO", "HDS5_3ED.3.1.4#0_75D",
                    "HDS5_3ED.3.5#PERFIL", "HDS5_3ED.3.5.1#S1",
                    "HDS5_3ED.3.5.1#TIPO7")
    if sin_perfil:
        # --- hidraulica-envolvente --- el perfil no es evaluable: ni 4.3c ni
        # 4.3d, y el 4.3e dice que la carga es solo la de la aproximacion.
        return material.pasos + de_reparto + (
            de_seccion, de_manning, de_critico, de_forma, de_entrada,
            de_salida, de_regimen,
            _paso_envolvente(perfil=None, salida=salida,
                             gobierna_salida=gobierna_salida,
                             no_evaluable=perfil_no_evaluable),
            _paso_gobernante(entrada=entrada, control=control,
                             gobierna_salida=gobierna_salida,
                             HW_salida_efectivo=HW_salida_efectivo,
                             perfil=None))
    # --- perfil-hy8 --- la aproximacion no se usa si el metodo declarado es
    # el perfil o si esta bajo 0.75 (`PerfilLamina.aproximacion_descartada`).
    usa_aproximacion = gobierna_salida and not perfil.aproximacion_descartada
    mayor_parte = ca.valor(CRITERIO_FRACCION_LLENA)
    llena_la_mayor_parte = perfil.fraccion_llena > mayor_parte
    porcentaje_lleno = f"{perfil.fraccion_llena * 100:.{CIFRAS_FACTOR}f} %"  # literal-ok: 100 convierte la fraccion a porcentaje de presentacion
    de_lo_lleno = (
        f"el barril va a seccion llena en {_fmt_m(perfil.longitud_llena_m)} m "
        f"de {_fmt_m(L)} m ({porcentaje_lleno} de su longitud)")
    sustitucion_perfil = (
        Magnitud("y_salida", perfil.y_salida_m, "m",
                 "frontera aguas abajo del remanso: el mayor de y_c y TW, "
                 "acotado a D (pag. 3.12, «critical depth at the culvert "
                 "outlet or … the tailwater depth, whichever is higher»)",
                 cifras=CIFRAS_MAGNITUD),
        (Magnitud("y_n", Y_N_NO_EXISTE, "",
                  "barril horizontal: no hay tirante normal (paso 4.1) ni "
                  "asintota hacia la que el perfil tienda", cifras=None)
         if horizontal else
         Magnitud("y_n", normal.geometria.y, "m",
                  "tirante normal del paso 4.1, con n_max (Manning con "
                  "K_MANNING_SI = 1)", cifras=CIFRAS_MAGNITUD)),
        (Magnitud("y_n'", perfil.y_asintota_m, "m",
                  "la asintota del perfil: el tirante en que la Ec. 3.7 da "
                  "Sf = S con el mismo n. Queda un 0.05 % por encima de y_n "
                  "porque K_FRICCION_SI/(2g) = 19.63/19.62, y el perfil se "
                  "clasifica e integra contra el (M1 baja hacia el, M2 sube "
                  "hacia el)", cifras=CIFRAS_FINA)
         if perfil.y_asintota_m is not None else
         Magnitud("y_n'", "sin asintota bajo la clave", "",
                  "la Ec. 3.7 no da Sf = S entre la frontera y la clave: la "
                  "lamina termina en y_c (S1), en la clave (M2 que se "
                  "empalma con la linea llena; o H2, en un barril "
                  "horizontal, donde Sf > S = 0 en todo tirante) o va llena",
                  cifras=None)),
        Magnitud("y_c", critico.y_c, "m",
                 "tirante critico del paso 4.2: el limite de la curva S1 y "
                 "la frontera con salida libre", cifras=CIFRAS_MAGNITUD),
        Magnitud("D", seccion.altura, "m",
                 f"altura interior del barril, la fila «{fila_altura}» del "
                 f"paso 4.1: la clave donde la lamina libre se empalma con "
                 f"la linea de energia llena", cifras=cifras_de_dimension(seccion.altura)),
        Magnitud("n", perfil.n, "",
                 "n MAXIMO de la Tabla N 09 (paso 4.1), el mismo de la "
                 "friccion del paso 4.3: mas rugosidad da mas remanso, mas "
                 "tirante y menos velocidad, el lado conservador de la "
                 "carga, de V1 y de V2", cifras=CIFRAS_FINA),
        Magnitud("S", S, "m/m", "pendiente del conducto, la del paso 4.1",
                 cifras=CIFRAS_FINA),
        Magnitud("L", L, "m", "longitud del conducto, la del paso 4.3",
                 cifras=CIFRAS_MAGNITUD),
        Magnitud("ke", perfil.ke, "",
                 "el mismo coeficiente de perdida de entrada del paso 4.3",
                 cifras=CIFRAS_FACTOR),
        Magnitud("HW_aprox", perfil.HW_aproximado_m, "m",
                 "la carga del paso 4.3, por la aproximacion h_o = max(TW, "
                 "(y_c + D)/2)", cifras=CIFRAS_MAGNITUD),
        Magnitud("HW_aprox/D", salida.HW_sobre_D, "",
                 "el cociente que decide si la aproximacion se usa: por "
                 "debajo de 0.75 la sustituye el remanso",
                 cifras=CIFRAS_MAGNITUD),
        Magnitud("perfil", perfil.tipo.value, "",
                 "rotulo del perfil resuelto (HDS-5 Section 3.5.1): M1 baja "
                 "hacia y_n desde un TW alto, M2 sube hacia y_n, S1 baja "
                 "hacia y_c en pendiente pronunciada, H2 sube sin asintota "
                 "sobre un fondo horizontal (S = 0), uniforme si la "
                 "frontera es y_n, llena si la linea de energia llena "
                 "alcanza la entrada", cifras=None),
        Magnitud("escalones", perfil.rungs, "",
                 "escalones de la escalera del paso directo sobre el "
                 "parametro propio de la seccion (precision numerica, "
                 "tolerancias.PASOS_PERFIL_LAMINA)", cifras=None),
    )
    de_perfil = paso(
        "F4.PERFIL",
        codigo="4.3c",
        que="Perfil de la lamina de agua por paso directo: longitud a "
            "seccion llena, y la primera condicion de uso de h_o, MEDIDA",
        formula="desde y_salida = min(D, max(y_c, TW)) hacia la entrada, "
                "escalon a escalon: dx = (E_abajo - E_arriba) / (S - Sf_medio), "
                "con E = y + V^2/(2g) y Sf = Ku*n^2*V^2/(R^(4/3)*2g), Ec. 3.7; "
                "donde la lamina esta sobre la clave rige la linea de energia "
                "llena con Sf_llena. L_llena = longitud sobre la clave; "
                "fraccion_llena = L_llena / L",
        formula_cita_id="HDS5_3ED.3.1.4#REMANSO",
        citas_textuales=citas_perfil + ("HDS5_3ED.3.3.3#HO",),
        sustitucion=sustitucion_perfil,
        resultado=Magnitud("fraccion_llena", perfil.fraccion_llena, "",
                           f"longitud a seccion llena entre la longitud del "
                           f"conducto: {de_lo_lleno}. Es la primera de las "
                           "tres salidas del perfil que HDS-5 3.5.1 nombra "
                           "(«length of barrel flowing full»)",
                           cifras=CIFRAS_MAGNITUD),
        umbral=Umbral(
            descripcion="fraccion de la longitud a seccion llena por encima "
                        "de la cual el barril fluye lleno «for most of its "
                        "length» (lectura del proyecto: mas de la mitad, "
                        "citas.INTERPRETACION_MAYOR_PARTE; el numero es el "
                        f"criterio '{CRITERIO_FRACCION_LLENA}' [A])",
            valor=mayor_parte, unidad="",
            cita_id="HDS5_3ED.3.3.3#HO",
            criterio_aplicado=CRITERIO_FRACCION_LLENA,
            caracter="APROXIMACION con condicion de uso expresa («can only "
                     "be used if…»); la misma fuente la relaja en la pag. "
                     "3.12 hasta HW = 0.75D aun con el barril parcialmente "
                     "lleno en toda su longitud",
            aplicacion="Se MIDE siempre. Juzga solo cuando la aproximacion "
                       "del paso 4.3 es la carga del punto (control de "
                       "salida con HW/D >= 0.75); si no se cumple, el HW "
                       "sigue siendo el de la aproximacion --la pag. 3.12 la "
                       "avala hasta 0.75D-- y el remanso del paso 4.3d se "
                       "imprime como la comprobacion que la pag. 3.24 pide. "
                       "No rechaza el punto: es la condicion ideal de un "
                       "metodo, no una exigencia sobre el diseño (v8 §4.3)."),
        veredicto=Veredicto(
            tipo=(TipoDeVeredicto.SIN_VEREDICTO if not usa_aproximacion
                  else TipoDeVeredicto.CUMPLE if llena_la_mayor_parte
                  else TipoDeVeredicto.NO_CUMPLE),
            margen=perfil.fraccion_llena - mayor_parte,
            unidad="",
            explicacion=(
                (f"medido: {de_lo_lleno}. "
                 + ("gobierna el control de ENTRADA y las condiciones de uso "
                    "de h_o no aplican"
                    if not gobierna_salida else
                    "la aproximacion del paso 4.3 no se usa --el criterio "
                    f"'{CRITERIO_METODO_SALIDA}' declara el perfil como "
                    "metodo-- y su condicion de uso no aplica: la carga del "
                    "punto es la del paso 4.3d"
                    if perfil.usa_perfil else
                    "la aproximacion del paso 4.3 no es la carga --con la "
                    "envolvente rige el perfil, que pide mas (paso 4.3e)-- y "
                    "su condicion de uso no aplica"
                    if perfil.rige_el_perfil else
                    "la aproximacion del paso 4.3 no se usa --HW/D < 0.75-- "
                    "y su condicion de uso no aplica: la carga del punto es "
                    "la del remanso del paso 4.3d"))
                if not usa_aproximacion else
                f"{de_lo_lleno}: la aproximacion h_o = (d_c + D)/2 se usa "
                "dentro de su primera condicion (barril lleno en la mayor "
                "parte de su longitud)"
                if llena_la_mayor_parte else
                f"{de_lo_lleno}: la aproximacion h_o = (d_c + D)/2 se usa "
                "FUERA de su primera condicion (pag. 3.24). El HW del punto "
                "sigue siendo el suyo porque la pag. 3.12 de la misma fuente "
                "da «adequate results» hasta HW = 0.75D aun con el barril "
                "parcialmente lleno en toda su longitud, y el remanso del "
                "paso 4.3d es la comprobacion que la fuente pide. No es un "
                "incumplimiento del diseño: es la condicion ideal de un "
                "metodo cuya validez la propia fuente extiende (v8 §4.3)")),
        nota_del_proyecto=(
            "Es el procedimiento de barril parcialmente lleno del Cap. III "
            "que hasta E-A este software no calculaba. LA ECUACION DEL PASO "
            "--dx = (E_abajo - E_arriba)/(S - Sf_medio)-- NO la escribe el "
            "HDS-5: es el balance de energia entre dos secciones del flujo "
            "gradualmente variado, que la fuente delega en el software de la "
            "Section 3.5; lo que la fuente escribe es de donde arranca el "
            "remanso, hacia donde avanza, la Ec. 3.7 y el empalme. Se integra "
            "sobre el parametro propio de la seccion (regla vinculante #12 de "
            "la Familia C) y no situa el resalto hidraulico: le basta saber si "
            "la curva S1 alcanza la cara de entrada (HDS-5 3.5.1)."),
    )
    if perfil.alcanza_entrada:
        resultado_remanso = Magnitud(
            "HW_remanso", perfil.HW_remanso_m, "m",
            f"y_entrada + (1 + ke)*V_entrada^2/(2g), con y_entrada = "
            f"{_fmt_m(perfil.y_entrada_m)} m y V_entrada = "
            f"{_fmt_m(perfil.V_entrada_m_s)} m/s del perfil"
            + (" (carga de presion: la linea de energia llena alcanza la "
               "entrada)" if perfil.tipo is TipoDePerfil.LLENA else ""),
            cifras=CIFRAS_MAGNITUD)
        explicacion_remanso = (
            ("es la carga del metodo del PERFIL; con la envolvente (criterio "
             f"'{CRITERIO_METODO_SALIDA}' = {perfil.metodo}) compite con la "
             "de la aproximacion en el paso 4.3e y la carga de salida es la "
             "mayor de las dos"
             + ("" if gobierna_salida else
                "; gobierna el control de ENTRADA"))
            if perfil.es_envolvente else
            (f"es la carga del punto bajo control de SALIDA: el criterio "
             f"'{CRITERIO_METODO_SALIDA}' declara el perfil como metodo y el "
             "remanso sustituye a la aproximacion del paso 4.3 en todo el "
             "rango (HDS-5 num. 3.5.3, la opcion de perfiles de HY-8)"
             if gobierna_salida else
             "no es la carga del punto: gobierna el control de ENTRADA, cuyo "
             "HW supera al del remanso")
            if perfil.usa_perfil else
            "es la carga del punto bajo control de SALIDA: sustituye a la "
            "aproximacion del paso 4.3, fuera de su rango (HW/D < 0.75)"
            if gobierna_salida and perfil.sustituye_aproximacion else
            "es la carga del punto bajo control de SALIDA: la comprobacion "
            "que la pag. 3.24 pide en la banda de cautela da MAS carga que la "
            "aproximacion del paso 4.3, y del lado de la inundacion manda la "
            "mayor (v8 §4.3, nota de E-A)"
            if gobierna_salida and perfil.comprobacion_manda else
            "comprobacion del paso 4.3, que sigue siendo la carga del punto: "
            "la aproximacion esta dentro del rango que la pag. 3.12 avala y "
            "pide igual o mas carga que el remanso"
            if gobierna_salida else
            "no es la carga del punto: gobierna el control de ENTRADA"
            if not perfil.sustituye_aproximacion else
            "no es la carga del punto: gobierna el control de ENTRADA, cuyo "
            "HW supera al del remanso")
    else:
        resultado_remanso = Magnitud(
            "HW_remanso", "no alcanza la entrada", "",
            f"la curva S1 corta el tirante critico a x = "
            f"{_fmt_m(perfil.x_fin_remanso_m)} m de la salida, antes de la "
            f"entrada (L = {_fmt_m(L)} m): aguas arriba el flujo es "
            "supercritico y lo controla la entrada (HDS-5 3.5.1: la S1 se "
            "usa «if the S1 curve extends to the face of the culvert»)",
            cifras=None)
        explicacion_remanso = (
            ("con la envolvente (criterio "
             f"'{CRITERIO_METODO_SALIDA}' = {perfil.metodo}) y el barril "
             "supercritico, la carga del metodo del PERFIL es H + y_salida - "
             f"S*L = {_fmt_m(perfil.HW_tirante_salida_m)} m"
             + ("" if perfil.HW_por_perfil_m is not None else
                ", que no es positiva: el perfil no da carga de salida")
             + "; compite con la de la aproximacion en el paso 4.3e")
            if perfil.es_envolvente else
            (f"con el perfil como metodo (criterio "
             f"'{CRITERIO_METODO_SALIDA}') y el barril supercritico --la "
             "opcion de perfiles de HY-8 lo calcula en control de entrada, "
             "HDS-5 num. 3.5.3-- la carga de salida que compite es H + "
             "y_salida - S*L = "
             f"{_fmt_m(perfil.HW_tirante_salida_m)} m: la ecuacion del paso "
             "4.3 con el tirante de la frontera del perfil en lugar de h_o, "
             "que es la cifra que HY-8 imprime"
             + ((": gobierna la SALIDA" if gobierna_salida
                 else "; gobierna el control de ENTRADA")
                if perfil.HW_efectivo_m is not None else
                ". No es positiva: el control de salida no impone carga y "
                "gobierna el control de ENTRADA"))
            if perfil.usa_perfil else
            "el control de salida no impone carga alguna en la entrada: "
            "gobierna el control de ENTRADA"
            + (". La aproximacion del paso 4.3 --que lo clasificaba como "
               "control de salida-- esta fuera de su rango y no compite: es "
               "la circularidad deshecha"
               if perfil.sustituye_aproximacion else
               ". La aproximacion del paso 4.3 sigue siendo la carga de "
               "control de salida que compite, dentro del rango que la pag. "
               "3.12 avala"))
    de_remanso = paso(
        "F4.PERFIL",
        codigo="4.3d",
        que="Carga a la entrada por remanso, HW_remanso, y el tirante maximo "
            "y la velocidad minima del barril que V1 y V2 comparan",
        formula="HW_remanso = y_entrada + (1 + ke)*V_entrada^2/(2g), con "
                "y_entrada el tirante (o la carga de presion) del perfil en "
                "x = L; y_max = tirante maximo del perfil; V_min = Q_celda / "
                "A(y_max)",
        formula_cita_id="HDS5_3ED.3.1.4#HW_REMANSO",
        citas_textuales=citas_perfil + (("HDS5_3ED.3.5.3#OPCIONES",)
                                        if (perfil.usa_perfil
                                            or perfil.es_envolvente)
                                        else ()),
        sustitucion=(
            (Magnitud("y_entrada", perfil.y_entrada_m, "m",
                      "tirante (o carga de presion) del perfil en la entrada "
                      "(x = L)", cifras=CIFRAS_MAGNITUD)
             if perfil.alcanza_entrada else
             Magnitud("y_entrada", "no alcanza la entrada", "",
                      "el remanso termina antes de la entrada (ver el "
                      "resultado)", cifras=None)),
            Magnitud("ke", perfil.ke, "",
                     "el mismo coeficiente de perdida de entrada del paso 4.3",
                     cifras=CIFRAS_FACTOR),
            Magnitud("Q_celda", Q_celda, "m3/s",
                     "caudal de UNA celda, el mismo de los pasos 4.1 a 4.3",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("y_max", perfil.y_max_m, "m",
                     "tirante MAXIMO del perfil a lo largo del barril (D si "
                     "hay tramo lleno; incluye el tirante normal del tramo "
                     "supercritico aguas arriba de un resalto): el que V1 "
                     "compara bajo control de salida", cifras=CIFRAS_MAGNITUD),
            Magnitud("V_min", perfil.V_min_m_s, "m/s",
                     "Q_celda / A(y_max), la velocidad MINIMA del barril: la "
                     "que V2 compara bajo control de salida",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("alcanza_entrada", "si" if perfil.alcanza_entrada else "no",
                     "", "si el remanso llega a la cara de entrada (HDS-5 "
                     "3.5.1)", cifras=None))
        # --- perfil-hy8 --- con el perfil como metodo se imprime ademas la
        # carga del barril que el remanso no remonta: H + y_salida - S·L.
        + ((Magnitud("H + y_salida - S*L", perfil.HW_tirante_salida_m, "m",
                     "la ecuacion del paso 4.3 con y_salida (la frontera del "
                     "perfil, max(TW, y_c)) en lugar de h_o: la carga de "
                     "salida del metodo del perfil cuando el remanso no "
                     "alcanza la entrada",
                     cifras=CIFRAS_MAGNITUD),)
           if (perfil.usa_perfil or perfil.es_envolvente) else ()),
        resultado=resultado_remanso,
        veredicto=Veredicto(tipo=TipoDeVeredicto.SIN_VEREDICTO,
                            explicacion=explicacion_remanso),
        nota_del_proyecto=(
            "Las velocidades de aproximacion y de salida se toman nulas, como "
            "en el metodo manual (num. 3.3.3). Con la linea de energia llena "
            "de punta a punta este numero es exactamente el HW = H + h_o - "
            "S*L del paso 4.3 con h_o = TW."),
    )

    de_gobernante = _paso_gobernante(entrada=entrada, control=control,
                                     gobierna_salida=gobierna_salida,
                                     HW_salida_efectivo=HW_salida_efectivo,
                                     perfil=perfil)
    # --- hidraulica-envolvente --- el paso 4.3e, solo con la envolvente.
    de_envolvente = ((_paso_envolvente(perfil=perfil, salida=salida,
                                       gobierna_salida=gobierna_salida),)
                     if perfil.es_envolvente else ())

    # LA TRAZA DE FASE 3 VA DELANTE, y no la emite M4: la trae el material.
    # M2 decide en Fase 3 que tipo de estructura, que progresion de secciones,
    # cuantas celdas y que fila de rugosidad, y emite un `PasoDeMemoria` por
    # cada una. Llegan por aqui porque este es el canal que M11 imprime bajo
    # «Fases 3 y 4»; abrir uno nuevo en el reporte es de otra sesion. En la
    # circular la tupla viene VACIA y no se mueve nada: el tubo no elige en
    # Fase 3 -- su fila y su carta son lectura directa de una tabla --.
    return material.pasos + de_reparto + (de_seccion, de_manning, de_critico,
                                          de_forma, de_entrada, de_salida,
                                          de_regimen, de_perfil, de_remanso
                                          ) + de_envolvente + (de_gobernante,)


def _paso_gobernante(*, entrada: ControlEntrada, control: ControlGobernante,
                     gobierna_salida: bool, HW_salida_efectivo: float,
                     perfil: Optional[PerfilLamina]):
    """
    El paso 4.4 (F4.CONTROL): cual de los dos controles gobierna. Funcion
    aparte desde hidraulica-envolvente porque lo emiten dos caminos de
    `_pasos_hidraulicos` --con perfil y con el perfil no evaluable--; el
    texto es el de siempre mas las dos ramas de la envolvente.
    """
    return paso(
        "F4.CONTROL",
        codigo="4.4",
        que="Cual de los dos controles gobierna",
        formula=("HW = max(HW_entrada, HW_salida), con HW_salida la de la "
                 "aproximacion (4.3): el perfil de la lamina no es evaluable "
                 "en esta combinacion (4.3e)"
                 if perfil is None else
                 "HW = max(HW_entrada, HW_salida), con HW_salida la de la "
                 "envolvente (4.3e, criterio metodo_control_salida = "
                 "envolvente): la mayor de la aproximacion y del perfil; si "
                 "ninguno da carga, gobierna la entrada"
                 if perfil.es_envolvente else
                 "HW = max(HW_entrada, HW_salida), con HW_salida la del "
                 "perfil (criterio metodo_control_salida = perfil_hy8): el "
                 "remanso (4.3d) si alcanza la entrada y, si no, H + y_salida "
                 "- S*L; si no es positiva, gobierna la entrada"
                 if perfil.usa_perfil else
                 "HW = max(HW_entrada, HW_salida), con HW_salida el del remanso "
                 "(4.3d) si HW_aprox/D < 0.75, el mayor de aproximacion y remanso "
                 "si 0.75 <= HW_aprox/D < 1.2, y el de la aproximacion (4.3) si "
                 "no; sin remanso que alcance la entrada bajo 0.75, gobierna la "
                 "entrada"),
        # T-0 (INF-5.1.10): este paso citaba `HDS5_3ED.A.2`, que son las
        # ECUACIONES DE CONTROL DE ENTRADA y no dicen cual de los dos
        # controles manda. Lo dice el procedimiento de diseño del Capitulo 3:
        # num. 3.3.5 «Evaluation of Results», pag. impresa 3.25 / PDF 107.
        formula_cita_id="HDS5_3ED.3.3.5#GOBIERNA",
        citas_textuales=("HDS5_3ED.3.3.5#GOBIERNA", "HDS5_3ED.3.1.4#0_75D"),
        sustitucion=(
            Magnitud("HW_entrada", entrada.HW, "m", "pieza 4.2",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("HW_salida", HW_salida_efectivo, "m",
                     "pieza 4.3, la aproximacion: el perfil no es evaluable "
                     "y la envolvente no se puede formar (4.3e)"
                     if perfil is None else
                     (f"pieza 4.3e, la envolvente: rige "
                      f"{perfil.rige_en_envolvente}, la mayor de las dos "
                      "cargas de salida"
                      if perfil.HW_efectivo_m is not None else
                      "pieza 4.3, la aproximacion, y NINGUNO de los dos "
                      "metodos da carga de salida (4.3e): NO compite")
                     if perfil.es_envolvente else
                     ("pieza 4.3d, el remanso: el perfil es el metodo"
                      if perfil.alcanza_entrada else
                      "pieza 4.3d, H + y_salida - S*L: el perfil es el metodo "
                      "y el remanso no alcanza la entrada"
                      if perfil.HW_efectivo_m is not None else
                      "pieza 4.3, la aproximacion, que con el perfil como "
                      "metodo no compite, y el perfil no da carga de salida: "
                      "NO compite (4.3d)")
                     if perfil.usa_perfil
                     else "pieza 4.3d, el remanso: sustituye a la aproximacion, "
                     "fuera de su rango"
                     if perfil.sustituye_aproximacion and perfil.alcanza_entrada
                     else "pieza 4.3, la aproximacion, fuera de su rango y sin "
                     "remanso que alcance la entrada: NO compite (4.3d)"
                     if perfil.sustituye_aproximacion
                     else "pieza 4.3d, el remanso: en la banda de cautela la "
                     "comprobacion pide mas carga que la aproximacion y manda"
                     if perfil.comprobacion_manda
                     else "pieza 4.3, la aproximacion, dentro del rango que la "
                     "pag. 3.12 avala; el remanso de 4.3d la comprueba",
                     cifras=CIFRAS_MAGNITUD)),
        resultado=Magnitud(
            "HW", HW_salida_efectivo if gobierna_salida else entrada.HW, "m",
            f"carga de diseño del punto; gobierna el control de "
            f"{control.value}", cifras=CIFRAS_MAGNITUD),
        veredicto=Veredicto(tipo=TipoDeVeredicto.SIN_VEREDICTO,
                            explicacion="adopcion, no verificacion"),
        nota_del_proyecto=(
            "Cada control es una restriccion independiente sobre la misma "
            "estructura y manda la que exige MAS carga. El par se conserva "
            "entero y no solo el maximo: si gobierna la entrada se trabaja la "
            "embocadura o el diametro; si gobierna la salida, el problema "
            "esta aguas abajo (TW del receptor) y agrandar el tubo puede no "
            "mover el HW."),
    )


def _paso_envolvente(*, perfil: Optional[PerfilLamina], salida: ControlSalida,
                     gobierna_salida: bool,
                     no_evaluable: Optional[ErrorProyecto] = None):
    """
    --- hidraulica-envolvente (2026-12-07) --- El paso 4.3e (F4.ENVOLVENTE):
    la carga de control de salida por los DOS metodos que HDS-5 describe
    para HY-8 (num. 3.5.3, pag. impresa 3.39) --la aproximacion h_o con las
    reglas de E-A y el perfil de la lamina--, cual rige y la diferencia en
    %, con el criterio 'metodo_control_salida' = envolvente.

    Con `no_evaluable` el perfil fallo en esta combinacion (`resolver_control`):
    la carga es SOLO la de la aproximacion del paso 4.3 y el paso lo dice con
    el motivo, que ademas sube como aviso del punto
    (`ResultadoHidraulico.avisos`). No se oculta: si la aproximacion tampoco
    vale ahi (HW/D < 0.75 bajo control de salida) la compuerta de `servicio`
    lo bloquea como «metodo no evaluable».
    """
    if perfil is None:
        return paso(
            "F4.ENVOLVENTE",
            codigo="4.3e",
            que="Carga de control de salida por los dos metodos y la mayor "
                "(envolvente): el perfil NO es evaluable",
            formula="HW_salida = max(HW_aprox, HW_perfil); sin HW_perfil, "
                    "HW_salida = HW_aprox",
            formula_cita_id="HDS5_3ED.3.5.3#OPCIONES",
            citas_textuales=("HDS5_3ED.3.5.3#OPCIONES",
                             "HDS5_3ED.3.3.3#HO_1_2D"),
            sustitucion=(
                Magnitud("HW_aprox", salida.HW, "m",
                         "la carga del paso 4.3, h_o = max(TW, (y_c + D)/2), "
                         "sin el remanso que la comprueba",
                         cifras=CIFRAS_MAGNITUD),
                Magnitud("HW_perfil", "no evaluable", "",
                         f"el perfil de la lamina fallo: {no_evaluable}",
                         cifras=None)),
            resultado=Magnitud("HW_salida", salida.HW, "m",
                               "la de la aproximacion, SIN contraste",
                               cifras=CIFRAS_MAGNITUD),
            veredicto=Veredicto(
                tipo=TipoDeVeredicto.SIN_VEREDICTO,
                explicacion=(
                    "AVISO: la envolvente no se forma porque el perfil de la "
                    "lamina no es evaluable en esta combinacion; la carga de "
                    "salida es la de la aproximacion sola"
                    + (" (gobierna la SALIDA: si HW/D < 0.75 la aproximacion "
                       "tampoco vale y el punto queda bloqueado como metodo "
                       "no evaluable)" if gobierna_salida else
                       "; gobierna el control de ENTRADA"))),
            nota_del_proyecto=(
                "El perfil se resuelve por paso directo (4.3c) y solo falla "
                "si la aritmetica no cierra; la falla se imprime y se avisa, "
                "no se sustituye por un numero."),
        )
    aprox, por_perfil = perfil.HW_por_aproximacion_m, perfil.HW_por_perfil_m
    rige = perfil.rige_en_envolvente
    diferencia = perfil.diferencia_envolvente
    efectiva = perfil.HW_efectivo_m

    def _carga(nombre: str, hw: Optional[float], como: str) -> Magnitud:
        if hw is None:
            return Magnitud(nombre, "no da carga", "", como, cifras=None)
        return Magnitud(nombre, hw, "m", como, cifras=CIFRAS_MAGNITUD)

    como_aprox = (
        "el remanso (4.3d): con HW_aprox/D < 0.75 la aproximacion no se usa"
        if perfil.sustituye_aproximacion and aprox is not None else
        "ninguna: con HW_aprox/D < 0.75 la aproximacion no se usa y el "
        "remanso no alcanza la entrada"
        if perfil.sustituye_aproximacion else
        "el remanso (4.3d): en la banda de cautela la comprobacion pide mas "
        "que la aproximacion y manda"
        if perfil.comprobacion_manda else
        "la aproximacion del paso 4.3, H + h_o - S*L")
    como_perfil = (
        "el remanso del paso 4.3d, que alcanza la entrada"
        if perfil.alcanza_entrada else
        "H + y_salida - S*L (4.3d): el remanso no alcanza la entrada"
        if por_perfil is not None else
        "ninguna: el remanso no alcanza la entrada y H + y_salida - S*L "
        "no es positiva")
    if rige is None:
        explicacion = ("ninguno de los dos metodos da carga de salida: el "
                       "control de salida no impone carga y gobierna la "
                       "ENTRADA")
    else:
        otra = (por_perfil if rige == METODO_SALIDA_APROXIMACION else aprox)
        coinciden = (otra is not None
                     and abs(aprox - por_perfil) <= TOL_UMBRAL_NORMATIVO)
        explicacion = (
            ("los dos metodos dan la misma carga de salida "
             f"({_fmt_m(efectiva)} m)")
            if coinciden else
            (f"rige {rige}: {_fmt_m(efectiva)} m, "
             + (f"{diferencia * 100:+.{CIFRAS_FACTOR}f} % sobre los "  # literal-ok: 100 convierte la fraccion a porcentaje de presentacion
                f"{_fmt_m(otra)} m del otro metodo"
                if diferencia is not None else
                "y el otro metodo no da carga")))
        explicacion += (
            ". Es la carga de salida del punto, y gobierna la SALIDA"
            if gobierna_salida else
            ". Es la carga de salida que compite; gobierna el control de "
            "ENTRADA")
    return paso(
        "F4.ENVOLVENTE",
        codigo="4.3e",
        que="Carga de control de salida por los dos metodos de HY-8 "
            "(aproximacion y perfil) y adopcion de la mayor (envolvente)",
        formula="HW_salida = max(HW_aprox, HW_perfil); HW_aprox con las "
                "reglas de la aproximacion (4.3, y el remanso de 4.3d bajo "
                "0.75D y en la banda de cautela si pide mas); HW_perfil = el "
                "remanso de 4.3d si alcanza la entrada, si no H + y_salida - "
                "S*L si es positiva; el metodo que no da carga no compite; "
                "diferencia = (mayor - menor) / menor",
        formula_cita_id="HDS5_3ED.3.5.3#OPCIONES",
        citas_textuales=("HDS5_3ED.3.5.3#OPCIONES", "HDS5_3ED.3.3.3#HO_1_2D"),
        sustitucion=(
            _carga("HW_aprox", aprox, como_aprox),
            _carga("HW_perfil", por_perfil, como_perfil)),
        resultado=(Magnitud("HW_salida", efectiva, "m",
                            "la mayor de las dos: la carga de control de "
                            "salida del punto", cifras=CIFRAS_MAGNITUD)
                   if efectiva is not None else
                   Magnitud("HW_salida", "no se forma", "",
                            "ninguno de los dos metodos da carga de salida",
                            cifras=None)),
        veredicto=Veredicto(tipo=TipoDeVeredicto.SIN_VEREDICTO,
                            explicacion=explicacion),
        nota_del_proyecto=(
            "La fuente describe las dos opciones de HY-8 sin elegir entre "
            "ellas y pide comprobar la aproximacion con el remanso; la "
            "envolvente no elige: adopta la que pide mas carga, del lado de "
            "la inundacion, y deja impresa la otra. La velocidad de salida "
            "bajo control de entrada sigue siendo la de la aproximacion "
            "(tirante normal con n minimo)."),
    )

def caudal_por_celda(Q: float, material: Material) -> Tuple[float, int]:
    """
    (Q/N, N): el caudal que entra a UNA celda y cuantas hay (regla vinculante
    #3 de ruta_familia_c.md §6; HDS-5 num. 5.4.3, `HDS5_3ED.5.4.3#REPARTO`).

    VIVE EN M4 DESDE EXT-2, y antes era `MD._caudal_por_barril` (EXT-M-03).
    Con el reparto en el orquestador, M4 recibia el Q TOTAL y lo resolvia con
    un tirante normal que MD habia resuelto para Q/N: cinco cifras a nueve
    decimales, +113.8 % de HW y cambio de control en el marco de tres celdas.
    Y el camino `normal=None` de `resolver_control` -- Manning resuelto aqui
    -- ni siquiera repartia. Con el reparto DENTRO de la pieza que consume
    el caudal, los dos caminos reparten igual y MD solo lo pide para poder
    distinguir en el motivo el escalon que no transporta Q/N.

    LA CIRCULAR NO INVOCA NINGUN CRITERIO, y es deliberado: su catalogo no
    ofrece multibarril, N vale 1 por construccion del catalogo y no por una
    decision del proyectista. Invocar 'n_celdas_cajon' aqui la registraria
    como criterio USADO en toda corrida -- M11 imprime los usados -- y
    estaria diciendo que el tubo eligio tener una celda, que es falso.

    EL MARCO SI LO INVOCA, por `M2.numero_de_celdas`, que es la MISMA lectura
    con la MISMA guardia que usa V6: dos lecturas con dos guardias es como
    divergen los numeros.

    --- generalizar-opciones-obra --- Y LOS TUBOS EN PARALELO de una
    alternativa de la obra (`Material.n_barriles`) se reparten igual: HDS-5
    num. 5.4.3, «the total discharge is assumed to be divided equally among
    the barrels» (cita HDS5_3ED.5.4.3#REPARTO). La lectura es
    `M2.numero_de_barriles`, que en el tubo del catalogo sigue valiendo 1
    sin invocar ningun criterio.
    """
    if material.forma is not FormaSeccion.RECTANGULAR:
        barriles = numero_de_barriles(material)
        return Q / barriles, barriles
    celdas = numero_de_celdas(material)
    return Q / celdas, celdas


def hidraulica_a_presion(seccion: Seccion, Q: float, S: float, L: float,
                         TW: float, material: Material):
    """
    --- correcciones de T-7b (H3) --- La carga a la entrada con el barril
    trabajando A PRESION, para el caudal del evento extremo de V8 cuando no
    cabe en lamina libre (M3 no le encuentra tirante normal: `resolver_
    control` devuelve None). No escribe ninguna ecuacion: junta las piezas
    de M4 que NO necesitan el tirante normal --

      * el control de entrada (`control_entrada`): con el caudal que no cabe
        en lamina libre, q* cae de ordinario en la rama sumergida, la ec.
        (A.3) de HDS-5, que «applies above about Q/AD^0.5 = 4.0» (num.
        A.2.2) y no tiene tope escrito;
      * el control de salida a barril LLENO (`control_salida`: HW = H + h_o
        - S·L, con la friccion del barril lleno), que es la ecuacion del
        HDS-5 para el barril que fluye lleno;
      * y el perfil de la lamina (`perfil_lamina`), que tampoco necesita el
        tirante normal: clasifica por el signo de Sf - S y, con el caudal
        por encima del de seccion llena, sube hasta la clave y sigue la
        linea de energia llena (HDS-5 pag. 3.12);

    -- y gobierna la mayor (`hw_gobernante`, CON el perfil). Lo que el
    resultado lleva dice cual goberno. Si alguna de las piezas no puede
    evaluarse con ese caudal, `MetodoNoEvaluableError` con el rotulo del
    HDS-5.

    --- verificacion de T-7 (punto 3) --- HASTA AQUI SE COMPARABA SIN EL
    PERFIL («lleno no hay lamina que integrar»), y era el lado inseguro: la
    aproximacion h_o = (d_c + D)/2 competia sin las dos reglas que el HDS-5
    le pone en el num. 3.3.3 (pag. impresa 3.24) y que `resolver_control`
    aplica desde E-A. Medido en el tubo de Ø 0.90 m con S = 0.003, L = 60 m
    y TW = 0: 0.9654 m con 0.9866 m3/s en lamina libre (rige el remanso) y
    0.9570 m con 1.0213 m3/s «a presion» -- un caudal MAYOR con MENOS carga
    --. Que el caudal no quepa en flujo UNIFORME no quiere decir que el
    barril vaya lleno: con control de salida y HW < 1.2 D «it is possible
    that the barrel flows partly full though its entire length». Las dos
    reglas, las mismas de la lamina libre (`PerfilLamina.HW_efectivo_m`):

      * 0.75 <= HW_aprox/D < 1.2: «caution should be used» y el remanso se
        usa «to check the result from the approximate method»; la carga de
        salida es la MAYOR de las dos, y se avisa;
      * HW_aprox/D < 0.75: «the approximate method should not be used». No
        se levanta `MetodoNoEvaluableError`: la misma fuente dice que hacer
        (pag. 3.12, calculo de remanso desde la salida) y M4 lo tiene; la
        carga de salida es la del remanso, o ninguna si no alcanza la
        entrada, y se avisa.

    Con eso la carga es continua y no decrece al cruzar el caudal de seccion
    llena (mismo caso: 0.9677 m con 0.99, 0.9721 con 0.9965 y 0.9890 con
    1.0213 m3/s). Donde gobierna la entrada nada cambia.
    """
    from src.modelos import (HidraulicaDelEventoExtremo,
                             REGIMEN_EVENTO_A_PRESION)
    Q_celda, _ = caudal_por_celda(Q, material)
    try:
        critico = tirante_critico(Q_celda, seccion)
        entrada = control_entrada(Q=Q_celda, seccion=seccion, S=S,
                                  hds5=material.hds5, critico=critico)
        salida = control_salida(Q=Q_celda, seccion=seccion, S=S, L=L, TW=TW,
                                n=material.n_para_capacidad, critico=critico,
                                criterio_ke=criterio_ke_de(material),
                                ke_fila_c2=material.ke_fila_c2,
                                embocadura=material.alternativa)
        perfil = perfil_lamina(Q_celda=Q_celda, seccion=seccion, S=S, L=L,
                               TW=TW, n=material.n_para_capacidad,
                               ke=salida.ke, critico=critico,
                               HW_aproximado=salida.HW,
                               h_o_aproximado=salida.h_o)
    except (LimiteNumericoError, DatoInvalidoError) as exc:
        raise MetodoNoEvaluableError(
            "carga del evento extremo", "otro metodo hidraulico para el "
            "barril a presion", "con el barril a presion las ecuaciones de "
            f"HDS-5 no se pueden evaluar para Q = {Q!r} m3/s: {exc}") from exc
    HW, control = hw_gobernante(entrada, salida, perfil)
    HW_salida = (perfil.HW_efectivo_m if perfil.HW_efectivo_m is not None
                 else salida.HW)
    avisos = []
    remanso = ("no alcanza la entrada" if perfil.HW_remanso_m is None
               else f"HW = {perfil.HW_remanso_m:.3f} m")
    # El HDS-5 condiciona las dos advertencias a que el control de salida
    # GOBIERNE: se avisa cuando gobierna, o cuando la aproximacion retirada
    # habria gobernado sin la regla.
    aprox_gobernaria = salida.HW > entrada.HW + TOL_UMBRAL_NORMATIVO
    gobierna_salida = control is ControlGobernante.SALIDA
    if perfil.rige_el_perfil:
        # --- perfil-hy8 --- con el perfil como metodo la aproximacion no
        # compite en ningun rango: no hay condicion de uso de la que avisar,
        # y la nota de abajo da la carga de salida efectiva. Y con la
        # envolvente cuando rige el perfil (hidraulica-envolvente).
        pass
    elif perfil.sustituye_aproximacion and (aprox_gobernaria or gobierna_salida):
        avisos.append(
            "evento extremo: la aproximacion de barril lleno (h_o = (d_c + "
            f"D)/2) da HW/D = {salida.HW_sobre_D:.3f} < "
            f"{H_O_HW_SOBRE_D_MIN:g} y NO se usa («the approximate method "
            "should not be used», HDS-5 num. 3.3.3, pag. impresa 3.24): la "
            f"carga de salida es la del remanso ({remanso}), como en lamina "
            "libre. El barril no va lleno aunque el caudal no quepa en "
            "flujo uniforme")
    elif perfil.cautela_aproximacion and gobierna_salida:
        avisos.append(
            "evento extremo: gobierna la salida con HW/D = "
            f"{salida.HW_sobre_D:.3f} < {H_O_HW_SOBRE_D_CAUTELA:g} en la "
            "aproximacion de barril lleno: el barril puede fluir parcialmente "
            "lleno en toda su longitud («caution should be used», HDS-5 num. "
            "3.3.3, pag. impresa 3.24). La carga de salida es la MAYOR de la "
            f"aproximacion (HW = {salida.HW:.3f} m) y la del remanso "
            f"({remanso}): {HW_salida:.3f} m; no se entrega menos que la de "
            "lamina libre")
    return HidraulicaDelEventoExtremo(
        HW=HW, control_gobernante=control, regimen=REGIMEN_EVENTO_A_PRESION,
        HW_entrada=entrada.HW, HW_salida=HW_salida,
        nota=(f"barril a presion: control de entrada HW = {entrada.HW:.3f} m "
              f"(q* = {entrada.q_estrella:.3f}, rama "
              f"{entrada.regimen.value}); control de salida a barril lleno "
              f"HW = {salida.HW:.3f} m (HW/D = {salida.HW_sobre_D:.3f}); "
              f"remanso por el perfil de la lamina: {remanso}; carga de "
              f"salida efectiva {HW_salida:.3f} m; gobierna el de "
              f"{control.value}"),
        avisos=tuple(avisos))


def _perfil_s2_desde_la_entrada(*, Q_celda: float, seccion: Seccion,
                                S: float, L: float, n: float,
                                critico: TiranteCritico, llenado_normal: float,
                                rungs: int = PASOS_PERFIL_LAMINA
                                ) -> Optional[Tuple[Tuple[float, float], ...]]:
    """
    --- VE-5 (item 17, ficha EA-02) --- La lamina SUPERCRITICA que baja
    desde la entrada bajo control de entrada: arranca en el tirante critico
    justo aguas abajo de la boca (HDS-5 num. 3.1.3, pag. impresa 3.2: «the
    flow just downstream of the inlet is supercritical») y tiende hacia el
    tirante donde la Ec. 3.7 da Sf = S, la curva S2 de la Section 3.5.1. Paso
    directo con la MISMA ecuacion y la misma ley de friccion que
    `perfil_lamina` (dE/dx = S - Sf), pero aguas ABAJO: dx = (E_abajo -
    E_arriba) / (S - Sf_medio), con x medido desde la ENTRADA.

    Devuelve las estaciones (x desde la entrada, y), en orden aguas abajo,
    hasta x = L (la ultima estacion puede quedar antes de L cuando la
    escalera alcanza la asintota: la lamina sigue en ese tirante); `None` si
    no hay asintota bajo el critico (barril no pronunciado: no hay S2).
    La asintota se busca entre el llenado del tirante normal de Manning
    (`llenado_normal`, donde la Ec. 3.7 da Sf = 1.00051·S > S: ver
    `_llenado_donde_Sf_iguala_S`) y el del critico.
    """
    llenado_c = critico.geometria.llenado
    raiz = _llenado_donde_Sf_iguala_S(seccion, Q_celda, n, S, llenado_normal,
                                      llenado_c)
    if raiz is None:
        return None
    g0 = critico.geometria
    E0, Sf0 = _energia_especifica(g0, Q_celda), _pendiente_friccion(g0, Q_celda, n)
    x = 0.0
    estaciones = [(x, g0.y)]
    for k in range(1, rungs):           # la asintota se excluye
        g1 = seccion.geometria_en(llenado_c + (raiz - llenado_c) * k / rungs)
        E1 = _energia_especifica(g1, Q_celda)
        Sf1 = _pendiente_friccion(g1, Q_celda, n)
        denominador = S - (Sf0 + Sf1) / 2
        if not abs(denominador) > TOL_ASINTOTA_PERFIL * S:
            break                       # asintota alcanzada: plano desde aqui
        dx = (E1 - E0) / denominador
        if not x + dx < L:
            # La entrada a la salida queda dentro del escalon: se interpola
            # el tirante en x = L (la escalera es fina; lo que se busca es
            # el momentum de la seccion, no una carga).
            y_L = g0.y + (g1.y - g0.y) * (L - x) / dx
            estaciones.append((L, y_L))
            return tuple(estaciones)
        x += dx
        estaciones.append((x, g1.y))
        E0, Sf0, g0 = E1, Sf1, g1
    return tuple(estaciones)


def _tirante_en(estaciones: Tuple[Tuple[float, float], ...], x: float) -> float:
    """El tirante de una lamina tabulada en x (lineal; plano tras la ultima)."""
    import numpy as np
    xs = [e[0] for e in estaciones]
    ys = [e[1] for e in estaciones]
    return float(np.interp(x, xs, ys))


def situar_resalto(*, Q_celda: float, seccion: Seccion, S: float, L: float,
                   TW: float, n: float, critico: TiranteCritico,
                   llenado_normal: float, perfil: PerfilLamina
                   ) -> Tuple[Optional[ResaltoHidraulico], bool]:
    """
    --- VE-5 (lote m45, item 17; fichas EA-02 y VE3-08) --- Bajo control de
    ENTRADA en pendiente pronunciada, SITUA el resalto hidraulico por
    cantidad de movimiento (HEC-14 num. 6.2, Ec. 6.1, pag. impresa 6-3): es
    la estacion en que el momentum de la lamina subcritica que sube desde el
    receptor (la S1 de `perfil_lamina`, con su tramo lleno si lo hay, cuya
    «profundidad» es entonces la carga piezometrica, Ec. 6.5) iguala al de
    la supercritica que baja desde la entrada (`_perfil_s2_desde_la_entrada`).
    Es el procedimiento que HY-8 aplica (ficha EA-02) con la ecuacion de la
    fuente que el registro transcribe.

    Devuelve (resalto, en_el_barril):
      * la S1 alcanza la cara de entrada: (None, True). El resalto se ahoga
        en la boca y todo el barril va subcritico (Section 3.5.1);
      * la S1 tiene longitud cero (TW <= y_c) o el momentum del receptor en
        la salida no alcanza al de la S2 que llega a ella: (None, False). El
        resalto sale del conducto;
      * si no: (ResaltoHidraulico con `x_desde_salida_m`, True).

    El tirante supercritico se toma de la S2 con n_max, el mismo del perfil
    (mas tirante supercritico, menor conjugado: el resalto entra antes, que
    es el lado conservador de V1). El dominio de la Ec. 6.1 lo exige
    `M3.exigir_dominio_del_resalto` (HEC-14 num. 6.3: pendiente < 10 %).
    """
    if perfil.alcanza_entrada:
        return None, True
    D = seccion.altura
    s1 = list(perfil.estaciones)
    if perfil.longitud_llena_m > 0:
        h_salida = TW if TW > D else D
        s1 = [(0.0, h_salida), (perfil.longitud_llena_m, D)] + s1
    if len(s1) < 2:
        return None, False              # S1 de longitud cero: TW <= y_c
    exigir_dominio_del_resalto(S)
    s2 = _perfil_s2_desde_la_entrada(Q_celda=Q_celda, seccion=seccion, S=S,
                                     L=L, n=n, critico=critico,
                                     llenado_normal=llenado_normal)
    if s2 is None:
        return None, False
    momento = _MomentoDelBarril(Q_celda, seccion)

    def F(x_salida: float, h: float) -> float:
        return momento.tabulado(h) - momento.tabulado(
            _tirante_en(s2, L - x_salida))

    previo = None
    for x_salida, h in s1:
        f = F(x_salida, h)
        if previo is None and not f >= 0:
            return None, False          # el receptor no lo sostiene: sale
        if not f >= 0:
            x0, f0 = previo
            x_j = x0 + (x_salida - x0) * f0 / (f0 - f)
            break
        previo = (x_salida, f)
    else:
        x_j = previo[0]
    y1 = _tirante_en(s2, L - x_j)
    return (resalto_hidraulico(Q=Q_celda, seccion=seccion, y1=y1,
                               y_c=critico.y_c, S=S, x_desde_salida_m=x_j),
            True)


def _paso_resalto(*, resalto: ResaltoHidraulico, Q_celda: float, S: float,
                  TW: float, y_c: float, y_n: float):
    """
    --- VE-5 (item 17) --- El paso 4.4b de la memoria: donde queda el
    resalto bajo control de entrada y con que tirantes y velocidades (HEC-14
    num. 6.2, Ec. 6.1; la Ec. 6.5 cuando la seccion 2 va llena).
    """
    return paso(
        "F4.RESALTO",
        codigo="4.4b",
        que="Resalto hidraulico dentro del barril bajo control de entrada, "
            "situado por cantidad de movimiento",
        formula="Q^2/(g*A1) + A1*Y1 = Q^2/(g*A2) + A2*Y2 (Ec. 6.1), con y1 la "
                "lamina S2 que baja desde y_c en la entrada y y2 la que sube "
                "desde el receptor; Fr1 = V1/(g*y1)^0.5; V2 = Q_celda/A2"
                + ("; la seccion 2 va LLENA y y2 es la carga piezometrica "
                   "sobre la solera (Ec. 6.5)" if resalto.lleno else ""),
        formula_cita_id="HEC14.6.2#MOMENTUM",
        citas_textuales=("HEC14.6.2#MOMENTUM", "HEC14.6.2.2#FROUDE",
                         "HEC14.6#V_TRAS_RESALTO", "HEC14.6.3#PENDIENTE",
                         *(("HEC14.6.2.2#LLENO",) if resalto.lleno else ()),
                         "HDS5_3ED.3.1.3#SUMERGENCIA"),
        sustitucion=(
            Magnitud("Q_celda", Q_celda, "m3/s",
                     "caudal de UNA celda, el de los pasos 4.1 a 4.3",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("S", S, "m/m",
                     "pendiente del barril, menor que el 10 % en que HEC-14 "
                     "num. 6.3 deja analizar el resalto como en fondo "
                     "horizontal", cifras=CIFRAS_FACTOR),
            Magnitud("y_c", y_c, "m", "tirante critico del paso 4.2, donde "
                     "arranca la S2 en la entrada", cifras=CIFRAS_MAGNITUD),
            Magnitud("y_n", y_n, "m", "tirante normal del paso 4.1 (n_max), "
                     "la asintota de la S2", cifras=CIFRAS_MAGNITUD),
            Magnitud("TW", TW, "m", "tirante en el receptor, donde arranca la "
                     "S1 en la salida", cifras=CIFRAS_MAGNITUD),
            Magnitud("y1", resalto.y1_m, "m",
                     "tirante de la S2 en el resalto (paso directo desde la "
                     "entrada con la Ec. 3.7 y n_max)", cifras=CIFRAS_MAGNITUD),
            Magnitud("V1", resalto.V1_m_s, "m/s", "Q_celda / A1",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("Fr1", resalto.Fr1, "",
                     "V1 / (g*y1)^0.5, con el tirante maximo (HEC-14 pag. "
                     "impresa 6-9)", cifras=CIFRAS_FACTOR),
            Magnitud("y2", resalto.y2_m, "m",
                     "conjugado de y1 por la Ec. 6.1: el tirante de la S1 en "
                     "el resalto", cifras=CIFRAS_MAGNITUD)),
        resultado=Magnitud(
            "x_resalto", resalto.x_desde_salida_m, "m",
            f"distancia del resalto a la salida; tras el resalto V2 = "
            f"{resalto.V2_m_s:.3f} m/s (reduccion de "
            f"{resalto.reduccion_de_velocidad:.0%})",
            cifras=CIFRAS_MAGNITUD),
        veredicto=Veredicto(
            tipo=TipoDeVeredicto.SIN_VEREDICTO,
            explicacion=("situa el resalto; V1 y V2 juzgan el tramo aguas "
                         "abajo de el con el tirante maximo y la velocidad "
                         "minima del perfil (paso 4.3d)")),
        nota_del_proyecto=(
            "HEC-14 da el resalto en canal de fondo horizontal; donde queda "
            "dentro del barril lo decide el proyecto igualando el momentum de "
            "las dos laminas estacion a estacion (el procedimiento de HY-8, "
            "ficha EA-02). La S2 se integra con la misma ecuacion y la misma "
            "ley de friccion que el perfil del paso 4.3c, y se interpola "
            "linealmente entre estaciones."),
    )


def _receptor_en_el_barril(*, Q_celda: float, seccion: Seccion, TW: float,
                           S: float, L: float, n: float,
                           critico: TiranteCritico,
                           normal: Union[TiranteNormal, SinTiranteNormal],
                           control: ControlGobernante,
                           perfil: Optional[PerfilLamina],
                           perfil_no_evaluable: Optional[ErrorProyecto] = None
                           ) -> Tuple[Optional[float], bool, bool,
                                      Optional[ResaltoHidraulico]]:
    """
    --- VE-3.11 (H2) --- (y_conjugado, resalto_en_el_barril,
    receptor_en_el_barril, resalto) bajo control de ENTRADA: si el TW del
    receptor fija el tirante maximo DENTRO del barril.

    HDS-5 num. 3.1.3, pag. impresa 3.2 (`HDS5_3ED.3.1.3#SUMERGENCIA`): bajo
    control de entrada la sumergencia de la salida «does not assure outlet
    control»; el tramo de aguas arriba es supercritico y «a hydraulic jump
    forms in the culvert barrel». Desde VE-5 (item 17, ficha EA-02) el
    resalto se SITUA por cantidad de movimiento (`situar_resalto`, HEC-14
    Ec. 6.1) entre la S1 que sube desde el receptor y la S2 que baja desde
    la entrada; hasta VE-5 entraba al barril solo si el TW alcanzaba el
    conjugado del tirante NORMAL, que es la cota de la S2 lejos de la boca,
    y un TW entre el conjugado de la S2 real en la salida y el del normal
    dejaba el resalto afuera estando dentro. `y_conjugado` sigue siendo el
    conjugado del tirante normal (`M3.tirante_conjugado_barril`), para la
    memoria. Con el barril SUBCRITICO bajo control de entrada (y_n >= y_c)
    no hay resalto: el remanso M1 llega a la salida con el tirante del TW en
    cuanto TW > y_n. En los dos casos el receptor fija el tirante maximo del
    barril, y es lo que V1 y V2 necesitan para no juzgar con el tirante
    normal donde la lamina esta al nivel del TW (nota T-2 de la hoja de
    ruta: la lectura es una sola a lo largo del TW).

    Bajo control de SALIDA, con barril horizontal o sin TW no aplica: V1 y
    V2 ya leen el perfil de la lamina (`M5._regimen_de_v1_v2`).

    --- hidraulica-envolvente --- Sin perfil (no evaluable con la envolvente
    como metodo) el resalto no se puede situar: la S1 del receptor es el
    perfil. Aqui el perfil no es un metodo de la carga que la aproximacion
    pueda sustituir, es la curva con que se situa el resalto; su falla
    (`perfil_no_evaluable`) sube tal cual, como con los otros dos metodos,
    y no se inventa un resalto. Que suba la MISMA excepcion mantiene a los
    consumidores que ya la convierten (V8 y su tanteo, `M5`).
    """
    if (control is not ControlGobernante.ENTRADA
            or isinstance(normal, SinTiranteNormal) or TW is None):
        return None, False, False, None
    y_n = normal.geometria.y
    if (y_n < critico.y_c - TOL_UMBRAL_NORMATIVO and perfil is None
            and perfil_no_evaluable is not None):
        raise perfil_no_evaluable
    if y_n < critico.y_c - TOL_UMBRAL_NORMATIVO:
        y_conj = tirante_conjugado_barril(Q=Q_celda, seccion=seccion, y=y_n,
                                          y_c=critico.y_c)
        resalto, dentro = situar_resalto(
            Q_celda=Q_celda, seccion=seccion, S=S, L=L, TW=TW, n=n,
            critico=critico, llenado_normal=normal.geometria.llenado,
            perfil=perfil)
        return y_conj, dentro, dentro, resalto
    return None, False, TW > y_n + TOL_UMBRAL_NORMATIVO, None


# ---------------------------------------------------------------------------
# --- velocidad-salida-perfil (2026-12-05) --- La seccion de SALIDA bajo
# control de ENTRADA sacada del perfil de la lamina, como HY-8
# ---------------------------------------------------------------------------
# Con el criterio 'metodo_control_salida' en `perfil_hy8` el programa repite
# la opcion de perfiles de HY-8 tambien bajo control de ENTRADA: la fuente la
# describe como UNA opcion que compara el normal con el critico «to determine
# if supercritical (inlet control) or subcritical (outlet control) profiles
# should be computed» (HDS-5 num. 3.5.3, pag. impresa 3.39) y que «refine[s]
# the computation of flow depth, flow velocity, and length of barrel flowing
# full» (Section 3.5, pag. impresa 3.36). Bajo control de entrada la lamina
# arranca en el critico justo aguas abajo de la boca (num. 3.1.3, pag.
# impresa 3.2) y baja hacia el tirante normal: la S2 de
# `_perfil_s2_desde_la_entrada`, la MISMA escalera con que VE-5 situa el
# resalto. La velocidad a la salida es Q/A del tirante con que llega a la
# salida, y no la del tirante normal de la pag. impresa 3.24, que la propia
# fuente da como aproximacion («may be slightly higher than the actual
# velocity at the outlet», pag. impresa 3.18): en un barril corto el normal
# no se alcanza.

def _area_al_tirante(seccion: Seccion, y: float) -> float:
    """
    El area al tirante `y` por la via CANONICA (regla #12): el parametro
    propio con Brent (`_llenado_de_tirante`) y su `Geometria`; la seccion
    entera si `y` esta a la tolerancia de la clave o sobre ella.
    """
    if not y < seccion.altura - TOL_UMBRAL_NORMATIVO:
        return seccion.area_llena
    return seccion.geometria_en(_llenado_de_tirante(seccion, y)).A


def _rama_por_el_perfil(*, Q_celda: float, seccion: Seccion, S: float,
                        L: float, TW: float, n: float,
                        critico: TiranteCritico, geometria_normal: Geometria,
                        perfil: PerfilLamina,
                        resalto: Optional[ResaltoHidraulico],
                        dentro: bool) -> RamaDeSalidaPorElPerfil:
    """
    La seccion de SALIDA de UNA rama de n (ver `salida_por_el_perfil`).
    `geometria_normal` es la del tirante normal de Manning con ese n (M3);
    `perfil` y (`resalto`, `dentro`) son la S1 que sube desde el receptor y
    el resalto situado por momentum con ESE mismo n (`situar_resalto`).

    Como termina la lamina, en este orden:
      * con ese n el normal no queda bajo el critico (no hay asintota de la
        Ec. 3.7 bajo y_c): no hay S2 y la salida es la de la seccion de
        salida, min(D, max(TW, y_c)) (HDS-5 3.1.6) --`FRONTERA_SIN_S2`--;
      * el resalto queda dentro del barril o la S1 alcanza la cara de
        entrada: la salida va al TW, llena si TW >= D --`FRONTERA_RESALTO`,
        `FRONTERA_RECEPTOR`--, y la mayor del barril es la de la S2 justo
        antes del resalto (V1) o la de la cara de entrada;
      * la escalera de la S2 alcanza la asintota antes de x = L: vale el
        tirante normal de Manning con ese n --`FRONTERA_NORMAL`--, de modo
        que en un barril largo la velocidad es la de la pag. impresa 3.24;
      * si no, el tirante de la S2 en x = L --`FRONTERA_S2`--.
    """
    D = seccion.altura
    s2 = _perfil_s2_desde_la_entrada(Q_celda=Q_celda, seccion=seccion, S=S,
                                     L=L, n=n, critico=critico,
                                     llenado_normal=geometria_normal.llenado)
    if s2 is None:
        y = min(D, max(TW, critico.y_c))
        V = Q_celda / _area_al_tirante(seccion, y)
        return RamaDeSalidaPorElPerfil(
            n=n, frontera=FRONTERA_SIN_S2, y_normal_m=geometria_normal.y,
            y_salida_m=y, V_salida_m_s=V, V_max_m_s=V)
    if dentro:
        y = D if not TW < D - TOL_UMBRAL_NORMATIVO else TW
        V = Q_celda / _area_al_tirante(seccion, y)
        if resalto is not None:
            return RamaDeSalidaPorElPerfil(
                n=n, frontera=FRONTERA_RESALTO, y_normal_m=geometria_normal.y,
                y_salida_m=y, V_salida_m_s=V,
                V_max_m_s=max(V, resalto.V1_m_s),
                x_resalto_desde_salida_m=resalto.x_desde_salida_m)
        # La S1 alcanza la cara de entrada (`situar_resalto` -> (None, True)):
        # el barril entero es subcritico y su seccion mas rapida es la de la
        # entrada, donde la S1 queda mas baja.
        V_entrada = (perfil.V_entrada_m_s if perfil.V_entrada_m_s is not None
                     else V)
        return RamaDeSalidaPorElPerfil(
            n=n, frontera=FRONTERA_RECEPTOR, y_normal_m=geometria_normal.y,
            y_salida_m=y, V_salida_m_s=V, V_max_m_s=max(V, V_entrada))
    x_fin, y_fin = s2[-1]
    if x_fin < L:
        # La escalera alcanzo la asintota (o la agoto junto a ella) antes de
        # la salida: la lamina va en el tirante normal desde ahi. La x que se
        # imprime es la primera estacion a menos de la tolerancia de
        # presentacion del ultimo escalon, y no la del ultimo escalon, que
        # depende del numero de escalones (ver la tolerancia).
        x_normal = next(x for x, y in s2
                        if not abs(y - y_fin) > TOL_TIRANTE_NORMAL_ALCANZADO_M)
        V = Q_celda / geometria_normal.A
        return RamaDeSalidaPorElPerfil(
            n=n, frontera=FRONTERA_NORMAL, y_normal_m=geometria_normal.y,
            y_salida_m=geometria_normal.y, V_salida_m_s=V, V_max_m_s=V,
            x_normal_m=x_normal)
    V = Q_celda / _area_al_tirante(seccion, y_fin)
    return RamaDeSalidaPorElPerfil(
        n=n, frontera=FRONTERA_S2, y_normal_m=geometria_normal.y,
        y_salida_m=y_fin, V_salida_m_s=V, V_max_m_s=V)


def salida_por_el_perfil(*, Q_celda: float, seccion: Seccion, S: float,
                         L: float, TW: float, material: Material,
                         critico: TiranteCritico, normal: TiranteNormal,
                         salida: ControlSalida, perfil: PerfilLamina,
                         resalto: Optional[ResaltoHidraulico],
                         resalto_dentro: bool) -> SalidaPorElPerfil:
    """
    --- velocidad-salida-perfil (2026-12-05) --- La seccion de SALIDA bajo
    control de ENTRADA sacada del perfil de la lamina en el barril (HDS-5
    3.a ed., num. 3.5.3, pag. impresa 3.39; Section 3.5, pag. impresa 3.36;
    num. 3.1.3, pag. impresa 3.2), con las DOS ramas de la regla de doble n
    (hoja de ruta Sec. 4.1) declaradas en `SalidaPorElPerfil`:

      * REGISTRO, n MAXIMO: la S2 con n_max y el resalto que M4 ya situo
        para V1 y V2 (`perfil`, `resalto`, `resalto_dentro`, de
        `_receptor_en_el_barril`). Da el TIRANTE a la salida que se publica
        y la velocidad con el n con que HY-8 se corre.
      * DISEÑO, n MINIMO: la S2 con n_min y el resalto situado con las dos
        laminas de n_min (la S1 que sube desde el receptor, por
        `perfil_lamina` con n_min, contra la S2 de n_min). Con n minimo la
        S2 baja mas y la S1 remonta menos: el resalto queda mas cerca de la
        salida o fuera, y la velocidad es la estimacion ALTA, la que recibe
        la Fase 6 y juzga V3.

    El resalto con n_min solo se busca si con n_min el barril es pronunciado
    (y_n < y_c), como `_receptor_en_el_barril` hace con n_max: si no, no hay
    S2 que lo alimente y la rama termina en `FRONTERA_SIN_S2`.
    """
    registro = _rama_por_el_perfil(
        Q_celda=Q_celda, seccion=seccion, S=S, L=L, TW=TW,
        n=material.n_para_capacidad, critico=critico,
        geometria_normal=normal.geometria, perfil=perfil, resalto=resalto,
        dentro=resalto_dentro)
    n_min = material.n_para_velocidad_maxima
    g_min = normal.geometria_erosion
    perfil_min = perfil_lamina(Q_celda=Q_celda, seccion=seccion, S=S, L=L,
                               TW=TW, n=n_min, ke=salida.ke, critico=critico,
                               HW_aproximado=salida.HW,
                               metodo=METODO_SALIDA_PERFIL,
                               h_o_aproximado=salida.h_o)
    resalto_min, dentro_min = None, False
    if g_min.y < critico.y_c - TOL_UMBRAL_NORMATIVO:
        resalto_min, dentro_min = situar_resalto(
            Q_celda=Q_celda, seccion=seccion, S=S, L=L, TW=TW, n=n_min,
            critico=critico, llenado_normal=g_min.llenado, perfil=perfil_min)
    diseno = _rama_por_el_perfil(
        Q_celda=Q_celda, seccion=seccion, S=S, L=L, TW=TW, n=n_min,
        critico=critico, geometria_normal=g_min, perfil=perfil_min,
        resalto=resalto_min, dentro=dentro_min)
    return SalidaPorElPerfil(y_critico_m=critico.y_c, L_m=L, TW_m=TW,
                             diseno=diseno, registro=registro)


def _como_termina(rama: RamaDeSalidaPorElPerfil, *, y_c: float, D: float
                  ) -> str:
    """Una rama del perfil en una frase, para la procedencia y la memoria."""
    llena = not rama.y_salida_m < D - TOL_UMBRAL_NORMATIVO
    al_receptor = ("la salida va LLENA (TW sobre la clave)" if llena else
                   f"la salida va al tirante del receptor (y = "
                   f"{rama.y_salida_m:.3f} m)")
    if rama.frontera == FRONTERA_NORMAL:
        return (f"la S2 alcanza el tirante normal (y_n = {rama.y_normal_m:.3f} "
                f"m) antes de la salida --queda a menos de "
                f"{TOL_TIRANTE_NORMAL_ALCANZADO_M:.3f} m de el desde unos "
                f"{rama.x_normal_m:.1f} m de la entrada-- y vale el normal")
    if rama.frontera == FRONTERA_S2:
        return (f"la S2 llega a la salida en y = {rama.y_salida_m:.3f} m sin "
                f"alcanzar el normal (y_n = {rama.y_normal_m:.3f} m)")
    if rama.frontera == FRONTERA_RESALTO:
        return (f"el resalto queda DENTRO del barril, a "
                f"{rama.x_resalto_desde_salida_m:.2f} m de la salida (HEC-14 "
                f"Ec. 6.1): {al_receptor}; la mayor del barril es la de la S2 "
                f"justo antes del resalto, {rama.V_max_m_s:.3f} m/s")
    if rama.frontera == FRONTERA_RECEPTOR:
        return (f"la S1 que sube desde el receptor alcanza la cara de "
                f"entrada y el barril entero es subcritico: {al_receptor}")
    return (f"el tirante normal (y_n = {rama.y_normal_m:.3f} m) no queda bajo "
            f"el critico (y_c = {y_c:.3f} m): no hay S2 y la salida va a "
            f"min(D, max(TW, y_c)) = {rama.y_salida_m:.3f} m (HDS-5 3.1.6)")


def _procedencia_por_el_perfil(p: SalidaPorElPerfil, D: float) -> str:
    """La procedencia de `V_salida` cuando sale del perfil (control de entrada)."""
    d, r = p.diseno, p.registro
    return (
        "HDS-5 3.a ed. num. 3.5.3 (pag. impresa 3.39) y Section 3.5 (pag. "
        f"impresa 3.36): con el criterio '{CRITERIO_METODO_SALIDA}' = "
        f"{METODO_SALIDA_PERFIL} --la opcion de perfiles de HY-8-- la "
        "velocidad a la salida bajo control de ENTRADA sale del perfil de la "
        "lamina en el barril --la S2 supercritica y, si la corta, el resalto "
        "o la S1 del receptor-- y no del tirante normal de la pag. impresa "
        "3.24: la S2 arranca en el critico justo aguas abajo de la boca "
        f"(y_c = {p.y_critico_m:.3f} m, num. 3.1.3, pag. impresa 3.2) y baja "
        "por paso directo con la Ec. 3.7 hacia el tirante normal a lo largo "
        f"de L = {p.L_m:.3f} m. Rama de n MINIMO (n = {d.n:g}, la estimacion "
        "ALTA de la regla de doble n, Sec. 4.1): "
        f"{_como_termina(d, y_c=p.y_critico_m, D=D)}; V = Q_celda / "
        f"A({d.y_salida_m:.3f} m). Con n MAXIMO (n = {r.n:g}, la rama de "
        "registro y el n con que se corre HY-8): "
        f"{_como_termina(r, y_c=p.y_critico_m, D=D)}, V = "
        f"{r.V_salida_m_s:.3f} m/s; su tirante es el que se publica a la "
        "salida")


def resolver_control(seccion: Seccion, Q: float, S: float, L: float, TW: float,
                     material: Material,
                     normal: Union[TiranteNormal, SinTiranteNormal, None] = None
                     ) -> Optional[ResultadoHidraulico]:
    """
    Resultado hidraulico completo de una combinacion punto/material/diametro:
    junta el tirante normal de M3 (Sec. 4.1) con las tres piezas de M4
    (Sec. 4.2 y 4.3) en un `ResultadoHidraulico`.

    `Q` ES EL CAUDAL DEL PUNTO, y lo que M3 y M4 resuelven es el de UNA
    celda, `caudal_por_celda(Q, material)` (EXT-M-03): con N celdas iguales
    cada barril recibe Q/N. El `ResultadoHidraulico` lleva los dos --`Q`
    total y `Q_celda_m3s`-- y el `PasoDeMemoria` del reparto. Si el
    orquestador inyecta `normal`, tiene que ser el tirante normal resuelto
    para Q/N: es el contrato de MD, que lo resuelve con el mismo
    `caudal_por_celda` para poder distinguir en el motivo el escalon que no
    transporta el caudal de la celda.

    Devuelve None si M3 no encuentra tirante normal para esa seccion y ese
    material -- el conducto no transporta Q/N en lamina libre, o va a
    presion --, con la misma lectura que en M3: no es un fallo, es "este
    material y esta seccion no alcanzan" y el orquestador de la Fase 4 pasa
    al siguiente escalon de M2.

    Reparto de rugosidades (regla de doble n, Sec. 4.1):
      - el tirante normal y la friccion del control de salida usan n_max
        (`material.n_para_capacidad`): conservador del lado de la inundacion;
      - las DOS velocidades que salen en `ResultadoHidraulico` viajan tal
        como las deja M3: `V_erosion` (n_min, estimacion alta) para los techos
        -- V3 y el d50 de Laushey -- y `V_sedimentacion` (n_max, estimacion
        baja) para el piso de autolimpieza de V2. M4 no elige entre ellas ni
        recalcula ninguna: solo las traslada;
      - el tirante critico no usa ninguno: no depende de n.

    El tirante critico se resuelve UNA vez y se inyecta en las dos piezas que
    lo necesitan (Forma 1 del control de entrada y h_o del control de salida).

    Y DESDE EXT-3 EMITE LA PIEZA 5 (EXT-M-01, PC-04): el regimen del barril
    (`regimen_del_barril`), la velocidad del regimen lleno y la velocidad a
    la salida por HDS-5 3.1.6 (`velocidad_de_salida`), como `Magnitud` con
    procedencia, mas el bloque h_o entero (h_o, TW, `ahogado_por_TW`) que
    hasta entonces se quedaba en `ControlSalida` (SIS-B-18). `control_salida`
    no cambia: la pieza 5 lee lo que aquella ya calculo.

    Y DESDE T-2 RESUELVE EL BARRIL HORIZONTAL (INF-5.1.6). Con S = 0 M3
    devuelve `SinTiranteNormal` y no `None`: no es «esta seccion no
    alcanza», es que no hay flujo uniforme. Las tres piezas corren igual
    --el control de entrada con Ks·S = 0, el de salida con S·L = 0 y el
    perfil de la lamina, que es un H2-- y lo que cambia es lo que el
    resultado lleva: `y_normal`, `V_erosion` y `V_sedimentacion` van en
    `None` (no existen), y V1, V2, V3 y la Fase 6 leen el perfil y la
    velocidad de la seccion de salida (`ResultadoHidraulico.
    sin_tirante_normal`). HDS-5 num. 3.3.4, pag. impresa 3.25.
    """
    Q_celda, celdas = caudal_por_celda(Q, material)
    if normal is None:
        normal = resolver_manning(seccion=seccion, Q=Q_celda, S=S,
                                  material=material)
    if normal is None:
        return None

    critico = tirante_critico(Q_celda, seccion)
    entrada = control_entrada(Q=Q_celda, seccion=seccion, S=S,
                              hds5=material.hds5, critico=critico)
    salida = control_salida(Q=Q_celda, seccion=seccion, S=S, L=L, TW=TW,
                            n=material.n_para_capacidad, critico=critico,
                            criterio_ke=criterio_ke_de(material),
                            ke_fila_c2=material.ke_fila_c2,
                            embocadura=material.alternativa)
    # LA PIEZA 6 (E-A): el perfil de la lamina, con el mismo n_max y el mismo
    # ke con que `control_salida` formo H. Decide, con `hw_gobernante`, cual
    # es el HW efectivo del control de salida y si ese control impone carga.
    # --- hidraulica-envolvente --- con la envolvente como metodo, un perfil
    # que no se puede evaluar NO tumba la combinacion: la carga de salida
    # queda en la aproximacion sola, y el paso 4.3e y el aviso lo dicen
    # (`perfil_no_evaluable`). Con los otros dos metodos la falla sube como
    # siempre: con `perfil_hy8` el perfil es el metodo, y con la aproximacion
    # es su comprobacion (pag. impresa 3.24) y la carga bajo 0.75D.
    metodo = metodo_control_salida()
    perfil_no_evaluable: Optional[ErrorProyecto] = None
    try:
        perfil = perfil_lamina(Q_celda=Q_celda, seccion=seccion, S=S, L=L,
                               TW=TW, n=material.n_para_capacidad, ke=salida.ke,
                               critico=critico, HW_aproximado=salida.HW,
                               h_o_aproximado=salida.h_o, metodo=metodo)
    except (LimiteNumericoError, MetodoNoEvaluableError) as exc:
        if metodo != METODO_SALIDA_ENVOLVENTE:
            raise
        perfil, perfil_no_evaluable = None, exc
    _, control = hw_gobernante(entrada, salida, perfil)

    # HDS-5 escribe las dos condiciones de uso de h_o condicionadas a que el
    # control de salida GOBIERNE ("If outlet control governs and the headwater
    # depth ... is less than 1.2D"), y asi se propagan: si gobierna la entrada,
    # el HW de salida no es la carga del punto y no hay nada que advertir.
    gobierna_salida = control is ControlGobernante.SALIDA
    horizontal = isinstance(normal, SinTiranteNormal)
    # El resalto bajo control de entrada (VE-3.11, VE-5) se resuelve ANTES
    # de la pieza 5: con el perfil como metodo es la frontera de salida de la
    # rama de n maximo (velocidad-salida-perfil).
    y_conjugado, resalto, receptor, situado = _receptor_en_el_barril(
        Q_celda=Q_celda, seccion=seccion, TW=TW, S=S, L=L,
        n=material.n_para_capacidad, critico=critico, normal=normal,
        control=control, perfil=perfil, perfil_no_evaluable=perfil_no_evaluable)
    # --- velocidad-salida-perfil --- con el criterio 'metodo_control_salida'
    # en `perfil_hy8` (`perfil.usa_perfil`, la misma lectura del criterio que
    # decidio la carga de salida) la seccion de salida bajo control de
    # ENTRADA sale del perfil de la lamina, con sus dos ramas de n.
    por_el_perfil = (
        salida_por_el_perfil(
            Q_celda=Q_celda, seccion=seccion, S=S, L=L, TW=TW,
            material=material, critico=critico, normal=normal, salida=salida,
            perfil=perfil, resalto=situado, resalto_dentro=resalto)
        if (control is ControlGobernante.ENTRADA and not horizontal
            and perfil is not None and perfil.usa_perfil) else None)
    regimen = _regimen_y_salida(Q_celda=Q_celda, seccion=seccion, TW=TW,
                                critico=critico, normal=normal,
                                control=control, por_el_perfil=por_el_perfil)
    # EL HW DE SALIDA QUE SE PUBLICA es el efectivo (remanso bajo 0.75D,
    # aproximacion en el resto). Cuando el remanso no alcanza la entrada el
    # control de salida no impone carga y gobierna la entrada: se publica la
    # aproximacion, rotulada en el perfil como lo que es (fuera de rango y
    # sin remanso que la sustituya), para que el tipo siga llevando un
    # numero y la memoria pueda imprimir los dos.
    HW_salida_efectivo = (salida.HW if perfil is None
                          or perfil.HW_efectivo_m is None
                          else perfil.HW_efectivo_m)
    avisos = (() if perfil_no_evaluable is None else (
        "control de salida (criterio 'metodo_control_salida' = envolvente): "
        "el perfil de la lamina NO es evaluable en esta combinacion "
        f"({perfil_no_evaluable}); la carga de salida es SOLO la de la "
        "aproximacion h_o del paso 4.3, sin el contraste que la envolvente "
        "pide (paso 4.3e)",))

    return ResultadoHidraulico(
        # Sin tirante normal (barril horizontal) los tres van en None: no
        # existen, y no se les pone un sustituto (T-2).
        y_normal=None if horizontal else normal.geometria.y,
        y_critico=critico.y_c,
        V_erosion=None if horizontal else normal.V_erosion,
        V_sedimentacion=None if horizontal else normal.V_sedimentacion,
        Q=Q,
        # Q y S salen en el resultado porque son los datos CON QUE SE
        # RESOLVIO, no los de la columna: la Familia B y la C traen su propio
        # caudal (Sec. 2.3) y el punto que no sigue el cauce declara su
        # pendiente. La Fase 7 los lee de aqui en vez de volver a elegirlos
        # (MAT-D9).
        S=S,
        HW_entrada=entrada.HW,
        # El piso adoptado por `hw_entrada_fuera_de_rango`, si lo hubo (PF-1):
        # el JSON y el comparador tienen que poder distinguir un punto cuyo
        # HW_entrada es H_c por adopcion de uno en que lo dio la ecuacion.
        piso_hw_entrada=entrada.piso,
        HW_salida=HW_salida_efectivo,
        control_gobernante=control,
        # «Este punto USA la aproximacion fuera de rango»: con perfil no
        # puede pasar --donde esta fuera de rango, no se usa-- y la bandera
        # queda en False. La compuerta de `servicio` la sigue leyendo para
        # el resultado sin perfil que M4 no produce (E-A).
        # --- perfil-hy8 --- con el perfil como metodo la aproximacion no se
        # usa en ningun rango (`aproximacion_descartada`), y sus dos
        # condiciones de uso no se levantan: no hay de que advertir.
        # --- hidraulica-envolvente --- con la envolvente, tampoco cuando
        # rige el perfil (`rige_el_perfil`); y sin perfil (no evaluable) las
        # dos banderas son las de la aproximacion sola: la compuerta de
        # `servicio` bloquea el punto si la aproximacion tampoco vale.
        h_o_fuera_de_rango=(gobierna_salida and salida.h_o_fuera_de_rango
                            and (perfil is None
                                 or not perfil.aproximacion_descartada)),
        h_o_requiere_cautela=(gobierna_salida and salida.h_o_requiere_cautela
                              and (perfil is None
                                   or not perfil.rige_el_perfil)),
        # El HW/D que esas dos banderas acotan, para que la memoria lo
        # imprima sin volver a dividir (C8, punto 2). Es el de SALIDA porque
        # es el que el num. 3.3.3 acota, y viaja siempre --- no solo cuando
        # gobierna la salida ---: las banderas ya llevan esa condicion. Y
        # SIGUE SIENDO EL DE LA APROXIMACION desde E-A (auditoria
        # adversarial): es el cociente que las dos banderas y la sustitucion
        # juzgan, y cambiarle la definicion bajo el mismo nombre era mezclar
        # el numero que se juzga con el que se publica. El HW efectivo viaja
        # en `HW_salida` y el remanso en `perfil`.
        HW_sobre_D_salida=salida.HW_sobre_D,
        Q_celda_m3s=Q_celda,
        numero_celdas=celdas,
        # La pieza 5 y el bloque h_o (EXT-3). `V_salida` es el MISMO objeto
        # que el paso F4.REGIMEN imprime como resultado.
        regimen_barril=regimen.regimen,
        V_llena_m_s=regimen.V_llena,
        V_salida=regimen.V_salida,
        y_salida_m=regimen.y_salida,
        # --- T8-08 / T8-09 --- la lectura del borde y si la velocidad quedo
        # en la critica (cota inferior): los lee la Fase 6.
        borde=regimen.borde,
        V_salida_cota_inferior=regimen.cota_inferior,
        h_o_m=salida.h_o,
        TW_m=salida.TW,
        ahogado_por_TW=salida.ahogado_por_TW,
        perfil=perfil,
        # --- T-8 --- la velocidad critica del paso 4.2, para la proteccion
        # de la entrada (Fase 6): no se recalcula alli.
        V_critica_m_s=critico.V,
        y_conjugado_m=y_conjugado,
        resalto_en_el_barril=resalto,
        receptor_en_el_barril=receptor,
        resalto=situado,
        salida_por_el_perfil=por_el_perfil,
        avisos=avisos,
        pasos=_pasos_hidraulicos(
            seccion=seccion, Q=Q, S=S, L=L, TW=TW, material=material, normal=normal,
            critico=critico, entrada=entrada, salida=salida, control=control,
            gobierna_salida=gobierna_salida, Q_celda=Q_celda, celdas=celdas,
            regimen=regimen, perfil=perfil,
            perfil_no_evaluable=perfil_no_evaluable)
        + ((_paso_resalto(resalto=situado, Q_celda=Q_celda, S=S, TW=TW,
                          y_c=critico.y_c, y_n=normal.geometria.y),)
           if situado is not None else ()),
    )


# ===========================================================================
# --- VE-6 (integrador, item 22 del censo; fichas T6-01 y T7A-06) --- LA
# PASADA DE REFINAMIENTO DEL CONTROL DE SALIDA CON LA LONGITUD ENTRE CABEZALES
# ===========================================================================

class RefinamientoLongitud(NamedTuple):
    """
    El control de la seccion ADOPTADA rehecho con la longitud entre
    cabezales (`M9.longitud_entre_cabezales`), al lado del que corrio el
    diseño con la longitud aproximada de 7.B. No sustituye al diseño: el
    paso lo imprime y `aviso` (vacio si no hay nada que avisar) dice cuando
    la longitud entre cabezales da una carga MAYOR o cambia el control.
    """

    L_diseno_m: float
    L_cabezales_m: float
    TW_diseno_m: float
    TW_cabezales_m: float
    HW_salida_diseno_m: float
    HW_salida_cabezales_m: float
    HW_diseno_m: float
    HW_cabezales_m: float
    control_diseno: ControlGobernante
    control_cabezales: ControlGobernante
    paso: object
    aviso: str = ""
    # --- dictamen Fable (2026-11-20) --- la hidraulica refinada entera, para
    # que quien llama re-evalue V1 (que juzga el tirante, no el HW).
    resultado_cabezales: object = None

    @property
    def delta_HW_m(self) -> float:
        """HW gobernante con la longitud entre cabezales menos el del diseño."""
        return self.HW_cabezales_m - self.HW_diseno_m


def refinar_con_longitud_entre_cabezales(*, seccion: Seccion,
                                         material: Material,
                                         diseno: ResultadoHidraulico,
                                         L_diseno: float, L_cabezales: float,
                                         TW_cabezales: float,
                                         id_punto: str = ""
                                         ) -> RefinamientoLongitud:
    """
    La pasada de refinamiento: `resolver_control` de la MISMA seccion, el
    mismo material, el mismo caudal y la misma pendiente del diseño
    (`diseno.Q`, `diseno.S`), con la longitud entre cabezales y el TW que la
    Sec. 1.3 da con la cota de salida de esa longitud (lo resuelve quien
    llama: con el TW declarado es el mismo; con una cota de agua del
    receptor, ese nivel menos la solera de salida, que con la longitud menor
    queda S·ΔL mas alta).

    ES LO MISMO QUE DECLARAR `longitud_m` = L_cab PARA ESA SECCION: la
    entrada queda anclada en la cota de entrada del punto y la salida en
    cota_entrada - S·L_cab, como 7.B hace con una longitud declarada. Lo
    fija `tests/test_ve6_refinamiento_longitud.py` contra esa otra via.

    POR QUE NO SE ITERA NI SE SUSTITUYE (fichas T6-01 y T7A-06). El HDS-5
    manda arrancar con una longitud aproximada (num. 3.1.4) y, encajada la
    seccion, que la longitud «should be close to the approximate length»
    (num. 3.3.5) sin dar tolerancia. La longitud entre cabezales depende de
    la coronacion, que depende de la seccion: iterar el diseño hasta el punto
    fijo sobre un catalogo discreto puede no converger, y el efecto medido es
    de centimetros. Por eso es una PASADA: se calcula, se imprime con la del
    diseño y se AVISA si la carga gobernante sube o si el control cambia --
    V1, V4 y el tamizado de 7.A se juzgaron con la del diseño --, con el
    remedio: declarar `longitud_m` por punto, que gana y se verifica entera.
    Con una carga igual o menor el diseño quedo del lado de la carga mayor y
    no hay nada que avisar.
    """
    _validar_positivo("L_cabezales", L_cabezales,
                      "la longitud entre cabezales debe ser positiva")
    refinado = resolver_control(seccion=seccion, Q=diseno.Q, S=diseno.S,
                                L=L_cabezales, TW=TW_cabezales,
                                material=material)
    if refinado is None:
        # La misma seccion, el mismo Q y la misma S que el diseño resolvio:
        # M3 no puede dejar de encontrar el tirante normal que ya encontro.
        raise LimiteNumericoError(
            "L_cabezales", valor=L_cabezales, id_punto=id_punto or None,
            motivo="el control de la seccion adoptada no se pudo rehacer con "
                   "la longitud entre cabezales: M3 no encontro el tirante "
                   "normal que el diseño si encontro")
    sube = refinado.HW > diseno.HW + TOL_UMBRAL_NORMATIVO
    cambia = refinado.control_gobernante is not diseno.control_gobernante
    aviso = ""
    if sube or cambia:
        aviso = (
            f"Longitud entre cabezales de {id_punto}: con L_cab = "
            f"{L_cabezales:.3f} m (y TW = {TW_cabezales:.3f} m) la carga a la "
            f"entrada de la seccion adoptada es {refinado.HW:.3f} m bajo "
            f"control de {refinado.control_gobernante.value}, frente a "
            f"{diseno.HW:.3f} m bajo control de "
            f"{diseno.control_gobernante.value} con la longitud aproximada "
            f"del diseño ({L_diseno:.3f} m; Δ = "
            f"{refinado.HW - diseno.HW:+.3f} m). V1, V4 y el tamizado de 7.A "
            "se juzgaron con la carga del diseño, que NO se sustituye (HDS-5 "
            "num. 3.3.5: la longitud «should be close to the approximate "
            "length», sin tolerancia; fichas T6-01 y T7A-06). Para verificar "
            "el punto con esta longitud, declarar `longitud_m` = "
            f"{L_cabezales:.3f} m por punto")
    nota = (
        "Pasada de refinamiento: la MISMA seccion, material, caudal y "
        "pendiente del diseño, con la longitud entre cabezales del paso "
        "9.0.5 y el TW de la Sec. 1.3 con la cota de salida de esa longitud "
        "(cota de entrada - S·L_cab, como con una longitud declarada). NO "
        "sustituye al diseño: es una sola pasada y el punto no se vuelve a "
        "dimensionar con ella, porque la longitud entre cabezales depende de "
        "la coronacion y esta de la seccion, y ese ciclo sobre un catalogo "
        "discreto puede no converger. Para verificar el punto con esta "
        "longitud se declara `longitud_m`. "
        + ("AVISO: la carga sube o el control cambia; ver los avisos del "
           "punto." if aviso else
           "La carga del diseño es igual o mayor y el control no cambia: el "
           "diseño quedo del lado de la carga mayor."))
    p = paso(
        "F9.REFINAMIENTO_LONGITUD", codigo="9.0.6",
        que=("Control de salida de la seccion adoptada con la longitud "
             "entre cabezales"),
        # --- perfil-hy8 --- con el perfil como metodo la carga de salida
        # de la pasada es la del perfil, no la de la aproximacion.
        formula=(("HW_s = la mayor de las cargas de salida de la "
                  "aproximacion y del perfil (paso 4.3e) con L_cab, criterio "
                  "metodo_control_salida = envolvente;  "
                  if refinado.perfil is not None and refinado.perfil.es_envolvente
                  else "HW_s = la carga de salida del perfil (paso 4.3d) con "
                  "L_cab, criterio metodo_control_salida = perfil_hy8;  "
                  if refinado.perfil is not None and refinado.perfil.usa_perfil
                  else "HW_s = H(L_cab) + max(TW(L_cab), (y_c + D)/2) - "
                  "S·L_cab;  ")
                 + "TW(L_cab) por la Sec. 1.3 con la solera de salida a "
                 "cota_entrada - S·L_cab;  HW = el del control que gobierna"),
        sustitucion=(
            Magnitud("L_cab", L_cabezales, "m",
                     "longitud entre cabezales del paso 9.0.5",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("L", L_diseno, "m",
                     "longitud aproximada de 7.B con que corrio el diseño",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("TW(L_cab)", TW_cabezales, "m",
                     "Sec. 1.3 con la cota de salida de L_cab",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("TW(L)", diseno.TW_m, "m", "el del diseño",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("HW_s(L)", diseno.HW_salida, "m",
                     "control de salida del diseño (paso 4.3)",
                     cifras=CIFRAS_MAGNITUD),
            Magnitud("HW(L)", diseno.HW, "m",
                     f"gobernante del diseño, control de "
                     f"{diseno.control_gobernante.value}",
                     cifras=CIFRAS_MAGNITUD)),
        resultado=Magnitud(
            "HW_s(L_cab) / HW(L_cab)",
            f"{refinado.HW_salida:.3f} / {refinado.HW:.3f}", "m",
            f"control de salida rehecho / gobernante, control de "
            f"{refinado.control_gobernante.value}"),
        nota_del_proyecto=nota)
    return RefinamientoLongitud(
        L_diseno_m=L_diseno, L_cabezales_m=L_cabezales,
        TW_diseno_m=diseno.TW_m, TW_cabezales_m=TW_cabezales,
        HW_salida_diseno_m=diseno.HW_salida,
        HW_salida_cabezales_m=refinado.HW_salida,
        HW_diseno_m=diseno.HW, HW_cabezales_m=refinado.HW,
        control_diseno=diseno.control_gobernante,
        control_cabezales=refinado.control_gobernante,
        paso=p, aviso=aviso, resultado_cabezales=refinado)


# ===========================================================================
# --- VE-4d --- EL DESBORDE DE LA PLATAFORMA (HDS-5 num. 3.1.5): el caudal
# del evento extremo de V8 repartido entre el conducto y la via
# ===========================================================================

class CoeficienteDelVertedero(NamedTuple):
    """El coeficiente de la Ec. 3.9 y de donde salio (Figura 3.11)."""

    C_r_si: float               # m^0.5/s: la figura ya convertida (VE-5 fixve4)
    k_t: float
    panel: str                  # PANEL_DESBORDE_PROFUNDO / _SOMERO
    C_d_si: float               # k_t * C_r_si, m^0.5/s
    HW_r_sobre_L_r: float
    h_t_sobre_HW_r: float


# El campo de un `DatoInvalidoError` sobre las curvas: el criterio que las
# trae lo lee V8 (`M5.v8_evento_extremo`), no este modulo, y por eso aqui se
# nombran por lo que son y no por su clave.
_CAMPO_CURVAS_DESBORDE = ("curvas de la Figura 3.11 del HDS-5 (los "
                          "coeficientes del desborde que V8 entrega)")


def _no_evaluable_vertedero(motivo: str) -> MetodoNoEvaluableError:
    from src.modelos import MOTIVO_METODO_NO_EVALUABLE_EVENTO_EXTREMO
    return MetodoNoEvaluableError(
        "V8", "flujo sobre la plataforma con un coeficiente de la Figura "
        "3.11 del HDS-5", motivo,
        rotulo=MOTIVO_METODO_NO_EVALUABLE_EVENTO_EXTREMO)


def _curva(coeficientes, campo: str, superficie: str):
    """La serie (abscisa, ordenada) de `campo` para `superficie`, validada."""
    from src.modelos import SUPERFICIES_CRESTA
    if superficie not in SUPERFICIES_CRESTA:
        raise DatoInvalidoError(
            "superficie de la cresta", valor=superficie,
            motivo="la Figura 3.11 del HDS-5 solo distingue: "
                   + ", ".join(SUPERFICIES_CRESTA))
    try:
        serie = tuple((float(x), float(y))
                      for x, y in coeficientes[campo][superficie])
    except (KeyError, TypeError, ValueError) as exc:
        raise DatoInvalidoError(
            _CAMPO_CURVAS_DESBORDE, valor=campo,
            motivo=f"falta la curva '{campo}' de '{superficie}' o no es una "
                   f"serie de pares (abscisa, ordenada): {exc}") from exc
    if len(serie) < 2 or any(not b[0] > a[0] for a, b in zip(serie, serie[1:])):
        raise DatoInvalidoError(
            _CAMPO_CURVAS_DESBORDE, valor=campo,
            motivo=f"la curva '{campo}' de '{superficie}' necesita dos o mas "
                   "puntos con la abscisa estrictamente creciente")
    return serie


def _interpolar_en(serie, x: float, que: str) -> float:
    """Interpolacion lineal DENTRO de la serie; fuera, no hay lectura."""
    if not (serie[0][0] - TOL_UMBRAL_NORMATIVO <= x
            <= serie[-1][0] + TOL_UMBRAL_NORMATIVO):
        raise _no_evaluable_vertedero(
            f"{que} = {x:.4f} esta fuera de la curva de la Figura 3.11 "
            f"({serie[0][0]:g} a {serie[-1][0]:g}): la fuente no da "
            "coeficiente ahi y no se extrapola")
    for (x0, y0), (x1, y1) in zip(serie, serie[1:]):
        if x <= x1 + TOL_UMBRAL_NORMATIVO:
            return y0 + (min(max(x, x0), x1) - x0) * (y1 - y0) / (x1 - x0)
    return serie[-1][1]


def coeficiente_de_desborde(*, HW_r: float, ancho_cresta: float, h_t: float,
                            superficie: str,
                            coeficientes) -> CoeficienteDelVertedero:
    """
    C_d = k_t·C_r de la Figura 3.11 del HDS-5 3a ed. (num. 3.1.5, pag.
    impresa 3.16), en SI. Las curvas son el criterio
    'coeficientes_desborde_plataforma' [C] (la figura digitalizada), que
    llega como argumento: M4 no lo lee. --- VE-5 fixve4 --- Las curvas de
    C_r llegan YA EN SI (m^0.5/s): el criterio las guarda convertidas con
    la conversion que la fuente imprime, «[Cd (SI) = 0.552(Cd from Figure
    3.11)]» (pag. impresa 3.15; constantes_normativas.K_CD_DESBORDE_SI).
    Ningun valor en unidades inglesas entra ni sale de esta funcion.

      * C_r: panel A si HW_r/L_r > 0.15 (abscisa HW_r/L_r, curva
        'Cr_profundo_si'), panel B si no (abscisa HW_r en m, curva
        'Cr_somero_si');
      * k_t: panel C con h_t/HW_r; 1 si el agua de aguas abajo no alcanza la
        cresta o si la relacion queda a la izquierda del inicio de la curva
        (vertedero libre: «Submergence occurs as the tailwater begins to
        encroach on the free overfall from the weir»).

    Fuera de los ejes de la figura no hay coeficiente:
    `MetodoNoEvaluableError` con el rotulo del evento extremo.
    """
    from src.modelos import PANEL_DESBORDE_PROFUNDO, PANEL_DESBORDE_SOMERO
    if not (HW_r > 0 and ancho_cresta > 0 and math.isfinite(HW_r)
            and math.isfinite(ancho_cresta) and math.isfinite(h_t)):
        raise DatoInvalidoError(
            "vertedero de la plataforma", valor=(HW_r, ancho_cresta, h_t),
            motivo="HW_r y L_r tienen que ser finitos y positivos, y h_t "
                   "finito")
    relacion = HW_r / ancho_cresta
    try:
        limite = float(coeficientes["limite_HWr_sobre_Lr"])
    except (KeyError, TypeError, ValueError) as exc:
        raise DatoInvalidoError(
            _CAMPO_CURVAS_DESBORDE, valor=coeficientes,
            motivo="falta 'limite_HWr_sobre_Lr'") from exc
    if relacion > limite:
        panel = PANEL_DESBORDE_PROFUNDO
        C_r_si = _interpolar_en(
            _curva(coeficientes, "Cr_profundo_si", superficie),
            relacion, "HW_r/L_r")
    else:
        panel = PANEL_DESBORDE_SOMERO
        C_r_si = _interpolar_en(
            _curva(coeficientes, "Cr_somero_si", superficie),
            HW_r, "HW_r (m)")
    sumergencia = max(h_t, 0.0) / HW_r
    curva_kt = _curva(coeficientes, "kt", superficie)
    k_t = (1.0 if sumergencia < curva_kt[0][0]
           else _interpolar_en(curva_kt, sumergencia, "h_t/HW_r"))
    return CoeficienteDelVertedero(
        C_r_si=C_r_si, k_t=k_t, panel=panel, C_d_si=k_t * C_r_si,
        HW_r_sobre_L_r=relacion, h_t_sobre_HW_r=sumergencia)


def caudal_sobre_la_plataforma(*, HW_r: float, longitud_cresta: float,
                               ancho_cresta: float, h_t: float,
                               superficie: str, coeficientes
                               ) -> Tuple[float, CoeficienteDelVertedero]:
    """
    Ec. 3.9 del HDS-5 3a ed. (num. 3.1.5, pag. impresa 3.15):

        Q_o = C_d · L · HW_r^1.5

    con C_d de `coeficiente_de_desborde` (en SI), L la longitud de la cresta
    y HW_r el tirante aguas arriba sobre ella.
    """
    if not HW_r > 0:
        raise DatoInvalidoError("HW_r", valor=HW_r,
                                motivo="el tirante sobre la cresta tiene que "
                                       "ser positivo para que haya desborde")
    if not (longitud_cresta > 0 and math.isfinite(longitud_cresta)):
        raise DatoInvalidoError("longitud_cresta_desborde_m",
                                valor=longitud_cresta,
                                motivo="la longitud de la cresta tiene que "
                                       "ser finita y positiva")
    coef = coeficiente_de_desborde(HW_r=HW_r, ancho_cresta=ancho_cresta,
                                   h_t=h_t, superficie=superficie,
                                   coeficientes=coeficientes)
    Q_o = coef.C_d_si * longitud_cresta * HW_r ** 1.5  # literal-ok: exponente 1.5 de la Ec. 3.9 del HDS-5
    return Q_o, coef


def _dominio_de_HW_r(*, ancho_cresta: float, h_t: float, superficie: str,
                     coeficientes) -> Tuple[float, float]:
    """
    El intervalo de HW_r en que la Figura 3.11 da coeficiente: por arriba,
    el final del panel B si su tope (en m) no llega a la frontera
    HW_r/L_r = limite (queda un hueco entre los dos paneles que la figura no
    cubre), o el final del panel A; por abajo, con agua de aguas abajo sobre
    la cresta, el h_t/HW_r del final de la curva de k_t.
    """
    limite = float(coeficientes["limite_HWr_sobre_Lr"])
    somero = _curva(coeficientes, "Cr_somero_si", superficie)
    profundo = _curva(coeficientes, "Cr_profundo_si", superficie)
    if somero[-1][0] < limite * ancho_cresta:
        techo = somero[-1][0]
    else:
        techo = profundo[-1][0] * ancho_cresta
    piso = 0.0
    if h_t > 0:
        piso = h_t / _curva(coeficientes, "kt", superficie)[-1][0]
    return piso, techo


def repartir_caudal_con_desborde(*, Q_total: float, hidraulica_de,
                                 cota_entrada: float, cota_cresta: float,
                                 longitud_cresta: float, ancho_cresta: float,
                                 cota_agua_abajo: float, superficie: str,
                                 coeficientes, Q_minimo: float,
                                 HW_minimo: float):
    """
    El reparto del caudal del evento extremo entre el conducto y la
    plataforma, HDS-5 3a ed. num. 3.1.5 (pags. impresas 3.15-3.16): «the
    roadway overflow plus the culvert flow must equal the total design flow.
    A trial and error process is necessary to determine the amount of the
    total flow passing through the culvert and the amount flowing across the
    roadway».

    El tanteo es sobre el caudal del CONDUCTO, Q_c: con el, la carga de M4
    (`hidraulica_de(Q_c).HW`, acotada por abajo con `HW_minimo` --un caudal
    mayor que el de diseño no da menos carga, la guardia de V8--) fija la
    cota del agua, z = cota_entrada + HW; sobre la cresta, HW_r = z -
    cota_cresta, y la Ec. 3.9 da Q_o. Se busca Q_c con Q_c + Q_o(z) =
    Q_total (`brentq`), entre `Q_minimo` (el caudal de diseño) y Q_total.
    La cresta es UN tramo horizontal a la cota de desborde (Figura 3.12B:
    «Representing the sag vertical curve by a single horizontal line (one
    segment) is often adequate for culvert design»), de longitud L y ancho
    L_r; el agua de aguas abajo sobre la cresta, h_t = cota_agua_abajo -
    cota_cresta.

    Sin alcanzar la cresta con todo el caudal por el conducto, no hay
    reparto (`desborda` False). Se detiene con `MetodoNoEvaluableError`
    (rotulo del evento extremo) si con el caudal minimo ya hay desborde
    --el tanteo no se busca por debajo del caudal de diseño--, o si la
    solucion cae fuera de los ejes de la Figura 3.11.

    --- VE-5 fixve4 --- LA CARGA DE M4 NO ES CONTINUA EN EL CAUDAL: salta
    donde cambia el control que gobierna o el regimen del barril (medido:
    O 1.50 m, S = 0.004, L = 30 m, TW = 0.5 m, de 1.061 a 1.126 m entre Q =
    2.04 y 2.05 m3/s, y de 1.354 a 1.456 m entre 2.97 y 2.98). `brentq` la
    supone continua y, si el salto cruza el valor buscado, converge al salto
    y devuelve un Q_c que no cumple la ecuacion. Por eso cada raiz se
    COMPRUEBA: la del tirante sobre la cresta tiene que dar ese tirante, y
    la del reparto, un HW_r > 0 y Q_c + Q_o = Q_total
    (`TOL_ABS_TIRANTE_TANTEO_DESBORDE_M`, `TOL_REL_BALANCE_REPARTO_DESBORDE`).
    Si no, el balance cae en el salto: no hay caudal del conducto que lo
    cumpla con esta carga, y es `MetodoNoEvaluableError` («la carga del
    conducto es discontinua en Q_c ≈ ...»). Y un `LimiteNumericoError` de la
    carga con un caudal de tanteo (el perfil interno de M4 en el salto) se
    convierte en el mismo «metodo no evaluable»: no es un dato del
    expediente que corregir, es que el tanteo recorre una curva que M4 no
    da entera. Hasta aqui terminaban en `DatoInvalidoError('HW_r')` con un
    tirante negativo o en `LimiteNumericoError: 'dx'`.
    """
    from scipy.optimize import brentq   # perezoso: ver la nota junto a los imports
    from src.modelos import RepartoDelDesborde

    if not (Q_total > 0 and math.isfinite(Q_total)):
        raise DatoInvalidoError("Q_evento_extremo_m3s", valor=Q_total,
                                motivo="tiene que ser finito y positivo")
    h_t = cota_agua_abajo - cota_cresta
    calculadas = {}

    def hidraulica(Q_c: float):
        if Q_c not in calculadas:
            try:
                calculadas[Q_c] = hidraulica_de(Q_c)
            except LimiteNumericoError as exc:
                raise _no_evaluable_vertedero(
                    f"la carga del conducto no se pudo calcular con el "
                    f"caudal de tanteo Q_c = {Q_c:.4f} m3/s ({exc}): el "
                    "reparto recorre la curva HW(Q_c) de M4 y en ese caudal "
                    "M4 no la da") from exc
        return calculadas[Q_c]

    def discontinua(Q_c: float, que: str) -> MetodoNoEvaluableError:
        return _no_evaluable_vertedero(
            f"la carga del conducto es discontinua en Q_c ≈ {Q_c:.4f} m3/s "
            f"(salta donde cambia el control o el regimen del barril) y "
            f"{que}: el tanteo por continuidad no tiene raiz ahi")

    def carga(Q_c: float) -> float:
        return max(hidraulica(Q_c).HW, HW_minimo)

    def tirante_sobre_cresta(Q_c: float) -> float:
        return cota_entrada + carga(Q_c) - cota_cresta

    comun = dict(cota_cresta=cota_cresta, longitud_cresta=longitud_cresta,
                 ancho_cresta=ancho_cresta, Q_total=Q_total)
    if not tirante_sobre_cresta(Q_total) > TOL_UMBRAL_NORMATIVO:
        h = hidraulica(Q_total)
        return RepartoDelDesborde(
            Q_conducto=Q_total, Q_plataforma=0.0,
            cota_embalse=cota_entrada + carga(Q_total),
            HW_conducto=carga(Q_total), hidraulica=h, desborda=False,
            h_t=max(h_t, 0.0), avisos=tuple(getattr(h, "avisos", ())),
            **comun)
    if not Q_minimo < Q_total:
        raise _no_evaluable_vertedero(
            f"el caudal minimo del tanteo ({Q_minimo:.4f} m3/s) no es menor "
            f"que el del evento ({Q_total:.4f} m3/s) y con todo el caudal por "
            "el conducto la plataforma desborda")
    piso, techo = _dominio_de_HW_r(ancho_cresta=ancho_cresta, h_t=h_t,
                                   superficie=superficie,
                                   coeficientes=coeficientes)
    if tirante_sobre_cresta(Q_minimo) > max(piso, TOL_UMBRAL_NORMATIVO):
        raise _no_evaluable_vertedero(
            f"con el caudal de diseño ({Q_minimo:.4f} m3/s) el embalse ya "
            f"pasa {tirante_sobre_cresta(Q_minimo):.3f} m sobre la cresta: "
            "el reparto no se busca por debajo del caudal de diseño")

    def Q_con_tirante(h: float) -> float:
        """El Q_c con que el agua llega a HW_r = h sobre la cresta."""
        if tirante_sobre_cresta(Q_minimo) >= h:
            return Q_minimo
        if tirante_sobre_cresta(Q_total) <= h:
            return Q_total
        raiz = brentq(lambda Q_c: tirante_sobre_cresta(Q_c) - h,
                      Q_minimo, Q_total, xtol=TOL_BRENT)
        if not (abs(tirante_sobre_cresta(raiz) - h)
                <= TOL_ABS_TIRANTE_TANTEO_DESBORDE_M):
            raise discontinua(
                raiz, f"el agua salta por encima de {h:.3f} m sobre la "
                      "cresta sin pasar por ese tirante")
        return raiz

    def exceso(Q_c: float) -> float:
        Q_o, _ = caudal_sobre_la_plataforma(
            HW_r=tirante_sobre_cresta(Q_c), longitud_cresta=longitud_cresta,
            ancho_cresta=ancho_cresta, h_t=h_t, superficie=superficie,
            coeficientes=coeficientes)
        return Q_c + Q_o - Q_total

    inferior = Q_con_tirante(max(piso, TOL_UMBRAL_NORMATIVO))
    superior = Q_con_tirante(techo)
    if exceso(inferior) > 0:
        raise _no_evaluable_vertedero(
            "el agua de aguas abajo ahoga la cresta: con h_t/HW_r al final "
            "de la curva de sumergencia de la Figura 3.11 la plataforma ya "
            "conduce mas que el exceso del evento, y por encima la figura no "
            "da k_t")
    if exceso(superior) < 0:
        raise _no_evaluable_vertedero(
            f"el reparto necesita mas de {techo:.3f} m de agua sobre la "
            "cresta, donde la Figura 3.11 ya no da C_r")
    Q_c = brentq(exceso, inferior, superior, xtol=TOL_BRENT)
    HW_r = tirante_sobre_cresta(Q_c)
    if not HW_r > 0:
        raise discontinua(
            Q_c, f"el tanteo termina con el agua {HW_r:.3f} m sobre la "
                 "cresta, sin desborde")
    Q_o, coef = caudal_sobre_la_plataforma(
        HW_r=HW_r, longitud_cresta=longitud_cresta, ancho_cresta=ancho_cresta,
        h_t=h_t, superficie=superficie, coeficientes=coeficientes)
    if not (abs(Q_c + Q_o - Q_total)
            <= TOL_REL_BALANCE_REPARTO_DESBORDE * Q_total):
        raise discontinua(
            Q_c, f"ahi el conducto y la plataforma conducen "
                 f"{Q_c + Q_o:.4f} m3/s, no los {Q_total:.4f} m3/s del evento")
    h = hidraulica(Q_c)
    avisos = list(getattr(h, "avisos", ()))
    if h.HW < HW_minimo - TOL_UMBRAL_NORMATIVO:
        avisos.append(
            f"la carga del conducto con Q_c = {Q_c:.3f} m3/s ({h.HW:.3f} m) "
            f"es menor que la de diseño ({HW_minimo:.3f} m): el reparto se "
            "hizo con la de diseño como cota inferior")
    return RepartoDelDesborde(
        Q_conducto=Q_c, Q_plataforma=Q_o, cota_embalse=cota_cresta + HW_r,
        HW_conducto=carga(Q_c), hidraulica=h, desborda=True, HW_r=HW_r,
        h_t=max(h_t, 0.0), panel=coef.panel, C_r_si=coef.C_r_si, k_t=coef.k_t,
        C_d_si=coef.C_d_si, q_unitario=Q_o / longitud_cresta,
        avisos=tuple(avisos), **comun)


# ===========================================================================
# --- caja de entrada (paso 4) --- El ingreso a la caja: vertedero u orificio
# ===========================================================================

def ingreso_a_la_caja(*, caja: CajaEntrada, Q: float, cota_fondo: float,
                      HW: float, id_punto: Optional[str] = None
                      ) -> IngresoACaja:
    """
    --- caja de entrada (paso 4) --- El nivel del agua aguas arriba de una
    caja de entrada (HEC-22 4.a ed., num. 7.3 y 7.3.1; la caja es una boca en
    punto bajo: todo el caudal que llega tiene que entrar por ella):

        d_w = (Q / (Cw (2g)^0.5 P))^(2/3)        vertedero, Ec. (7.14)
        d_o = (Q / (Co A))^2 / (2g)              orificio,  Ec. (7.15)
        d   = max(d_w, d_o)                      «the more conservative»
        nivel_caja = cota_fondo + HW             el conducto, control de M4
        nivel aguas arriba = cota_borde + d               si nivel_caja <= borde
                           = nivel_caja + d               si nivel_caja >  borde

    con Cw = 0.37 y Co = 0.67 (adimensionales), P el largo de la cresta
    (`CajaEntrada.perimetro`) y A el area libre de la boca. `cota_fondo` es
    la solera de entrada del conducto (`M5.cota_de_entrada`) y `HW` la carga
    del conducto sobre ella (la del control que gobierna).

    Si la caja se llena sobre su borde (`IngresoACaja.ahogada`), el
    vertedero queda sumergido y gobierna el conducto: el agua de afuera
    tiene que quedar sobre la de adentro para entrar. HEC-22 no da la
    reduccion por sumergencia de la Ec. 7.14; el proyecto suma al nivel de
    la caja el mismo tirante de ingreso d, que es la carga de la Ec. 7.15
    con la caja como descarga sumergida, y es una cota superior de la del
    vertedero ahogado [N→] (lectura del proyecto: el resultado es continuo
    en nivel_caja = borde y nunca queda bajo el de la caja libre).

    Se detiene con `DatoInvalidoError` si Q o HW no son finitos y
    positivos (HW >= 0), o si el borde no queda sobre el fondo: una caja sin
    profundidad no es una caja.
    """
    for nombre, valor in (("Q", Q), ("HW", HW), ("cota_fondo", cota_fondo)):
        if isinstance(valor, bool) or not math.isfinite(valor):
            raise DatoInvalidoError(nombre, valor=valor, id_punto=id_punto,
                                    motivo="no es un numero finito")
    if not Q > 0:
        raise DatoInvalidoError("Q", valor=Q, id_punto=id_punto,
                                motivo="la caja no recibe caudal")
    if not HW >= 0:
        raise DatoInvalidoError("HW", valor=HW, id_punto=id_punto,
                                motivo="la carga del conducto es negativa")
    if not caja.cota_borde > cota_fondo + TOL_UMBRAL_NORMATIVO:
        raise DatoInvalidoError(
            "caja_entrada_del_punto", valor=caja.cota_borde, id_punto=id_punto,
            motivo=f"el borde de la caja ({caja.cota_borde:.3f} msnm) no "
                   f"queda sobre su fondo, la solera de entrada "
                   f"({cota_fondo:.3f} msnm)")
    d_w = (Q / (HEC22_CW_PUNTO_BAJO * math.sqrt(2 * G)                  # literal-ok: (2g)^0.5 de la Ec. 7.14
                * caja.perimetro)) ** (2 / 3)                           # literal-ok: exponente 2/3 de la Ec. 7.14 despejada
    d_o = (Q / (HEC22_CO_PUNTO_BAJO * caja.area_abierta)) ** 2 / (2 * G)  # literal-ok: Ec. 7.15 despejada
    d = max(d_w, d_o)
    nivel_caja = cota_fondo + HW
    if nivel_caja > caja.cota_borde:
        gobierna = INGRESO_POR_EL_CONDUCTO
        nivel_aguas_arriba = nivel_caja + d
    else:
        gobierna = (INGRESO_POR_VERTEDERO if d_w >= d_o
                    else INGRESO_POR_ORIFICIO)
        nivel_aguas_arriba = caja.cota_borde + d
    return IngresoACaja(
        Q=Q, d_vertedero_m=d_w, d_orificio_m=d_o, cota_borde=caja.cota_borde,
        cota_fondo=cota_fondo, HW_conducto=HW, nivel_caja=nivel_caja,
        nivel_aguas_arriba=nivel_aguas_arriba, gobierna=gobierna)
