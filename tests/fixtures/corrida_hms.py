"""
tests/fixtures/corrida_hms.py
=============================
LA CORRIDA DE HEC-HMS, TAL COMO HMS LA IMPRIMIO. Es a `docs/validacion_hms.md`
lo que `corrida_hy8.py` es a `docs/validacion_hy8.md`: la mitad externa de la
comparacion. NO SE EDITA A MANO: lo escribe
`py -3.13 -m tests.fixtures.hms.leer_resultados --escribir` desde los XML que
HMS dejo en `tests/fixtures/hms/validacion_hms/results/`, y
`tests/test_validacion_hms.py` comprueba que dice lo mismo que esos XML.

QUE ES Y QUE NO ES. Son LECTURAS de la tabla de resultados de HMS («Outflow
Maximum» y su hora, «Precipitation Total», «Excess Total»; en los embalses,
«Inflow/Outflow Maximum», «Pool Elevation Maximum» y «Storage Maximum»).
Las entradas son las de la iteracion 16 del proyecto (DATOS DEL PROYECTO,
no de prueba): `tests/fixtures/hms/cuencas_iter16.csv`, la serie de Bernal y
la geometria de `tests/fixtures/hms/obras_iter16.csv`. No son un calculo de
este repositorio: el generador (`tests/apoyo/validacion_hms.py`) las compara
con las cifras de la app del commit que lo regenera.

COMO SE CORRIO (el proyecto esta en `tests/fixtures/hms/validacion_hms/`):
  - HEC-HMS 4.12 (C:\\Program Files\\HEC\\HEC-HMS\\4.12), en modo script
    (`HEC-HMS.cmd -s tests/fixtures/hms/correr_hms.py`).
  - Lluvia: Dick y Peschke con la P24 de la app (93.816 mm, TR 35), bloques
    alternos de 1 min, pico a las 12:00 del dia 1; intervalo de calculo 1
    min; 48 h simuladas.
  - CUENCAS_CN: perdida por numero de curva del SCS (CN del CSV, AMC III,
    Ia = 0.2 S) e hidrograma unitario del SCS con retardo 0.6 Tc de la app.
  - CUENCAS_C: la misma transformacion; perdida = (1 - C) de cada bloque,
    con el C de la Tabla N.º 08 que usa la app.
  - EMBALSES_*: cada subcuenca entra a un embalse con su curva cota-volumen
    (`tests/fixtures/hms/curvas_cota_volumen.csv`) y la alcantarilla vigente
    como conducto (cartas del HDS-5).

Horas: «DD HH:MM» del 1 de enero de 2000, el dia de la tormenta; el bloque
mayor de lluvia es el de 12:00 a 12:01 del dia 01.
"""

VERSION_HMS = "4.12"
FECHA_CORRIDA = "2026-12-05"

CUENCAS_CN = {
    '0+200': {'Q_pico_m3s': 0.3772445, 'hora_pico': '01 12:06', 'lluvia_mm': 93.8161854, 'exceso_mm': 50.1632512},
    '0+320': {'Q_pico_m3s': 0.3995054, 'hora_pico': '01 12:14', 'lluvia_mm': 93.8161854, 'exceso_mm': 50.1632512},
    'E-03': {'Q_pico_m3s': 0.4196984, 'hora_pico': '01 12:12', 'lluvia_mm': 93.8161854, 'exceso_mm': 50.1632512},
    '0+776': {'Q_pico_m3s': 0.3833321, 'hora_pico': '01 12:13', 'lluvia_mm': 93.8161854, 'exceso_mm': 50.1632512},
    '1+100': {'Q_pico_m3s': 3.5612487, 'hora_pico': '01 12:33', 'lluvia_mm': 93.8161854, 'exceso_mm': 60.0944771},
    '1+490': {'Q_pico_m3s': 1.3797002, 'hora_pico': '01 12:10', 'lluvia_mm': 93.8161854, 'exceso_mm': 64.6645778},
    '1+552': {'Q_pico_m3s': 0.6253049, 'hora_pico': '01 12:12', 'lluvia_mm': 93.8161854, 'exceso_mm': 64.6645778},
    '1+680': {'Q_pico_m3s': 1.8613705, 'hora_pico': '01 12:04', 'lluvia_mm': 93.8161854, 'exceso_mm': 64.6645778},
    '1+822': {'Q_pico_m3s': 0.3869888, 'hora_pico': '01 12:11', 'lluvia_mm': 93.8161854, 'exceso_mm': 64.6645778},
    '1+979': {'Q_pico_m3s': 0.4051076, 'hora_pico': '01 12:26', 'lluvia_mm': 93.8161854, 'exceso_mm': 64.6645778},
    '2+055': {'Q_pico_m3s': 0.5398584, 'hora_pico': '01 12:26', 'lluvia_mm': 93.8161854, 'exceso_mm': 79.2150045},
    'E-10': {'Q_pico_m3s': 3.3964338, 'hora_pico': '01 12:56', 'lluvia_mm': 93.8161854, 'exceso_mm': 77.349563},
    '2+576': {'Q_pico_m3s': 0.4270539, 'hora_pico': '01 12:24', 'lluvia_mm': 93.8161854, 'exceso_mm': 79.2150045},
    '2+820': {'Q_pico_m3s': 0.4435457, 'hora_pico': '01 12:38', 'lluvia_mm': 93.8161854, 'exceso_mm': 64.6645778},
    'E-15': {'Q_pico_m3s': 1.9826889, 'hora_pico': '01 12:25', 'lluvia_mm': 93.8161854, 'exceso_mm': 73.9677338},
    '3+480': {'Q_pico_m3s': 0.8985126, 'hora_pico': '01 12:26', 'lluvia_mm': 93.8161854, 'exceso_mm': 64.6645778},
    '3+660': {'Q_pico_m3s': 1.6453655, 'hora_pico': '01 12:40', 'lluvia_mm': 93.8161854, 'exceso_mm': 51.7773782},
    '3+920': {'Q_pico_m3s': 1.2693782, 'hora_pico': '01 12:21', 'lluvia_mm': 93.8161854, 'exceso_mm': 50.1632512},
    '4+080': {'Q_pico_m3s': 1.2777709, 'hora_pico': '01 12:03', 'lluvia_mm': 93.8161854, 'exceso_mm': 50.1632512},
    '4+205': {'Q_pico_m3s': 0.623182, 'hora_pico': '01 12:02', 'lluvia_mm': 93.8161854, 'exceso_mm': 79.2150045},
    '4+396': {'Q_pico_m3s': 1.050455, 'hora_pico': '01 12:03', 'lluvia_mm': 93.8161854, 'exceso_mm': 79.2150045},
}

CUENCAS_C = {
    '0+200': {'Q_pico_m3s': 0.1803768, 'hora_pico': '01 12:06', 'lluvia_mm': 93.8161854, 'exceso_mm': 28.1448556},
    '0+320': {'Q_pico_m3s': 0.1601925, 'hora_pico': '01 12:13', 'lluvia_mm': 93.8161854, 'exceso_mm': 23.4540464},
    'E-03': {'Q_pico_m3s': 0.1681619, 'hora_pico': '01 12:11', 'lluvia_mm': 93.8161854, 'exceso_mm': 23.4540464},
    '0+776': {'Q_pico_m3s': 0.1842493, 'hora_pico': '01 12:12', 'lluvia_mm': 93.8161854, 'exceso_mm': 28.1448556},
    '1+100': {'Q_pico_m3s': 1.4429533, 'hora_pico': '01 12:32', 'lluvia_mm': 93.8161854, 'exceso_mm': 28.1448556},
    '1+490': {'Q_pico_m3s': 0.7755468, 'hora_pico': '01 12:10', 'lluvia_mm': 93.8161854, 'exceso_mm': 42.2172834},
    '1+552': {'Q_pico_m3s': 0.3908398, 'hora_pico': '01 12:11', 'lluvia_mm': 93.8161854, 'exceso_mm': 46.9080927},
    '1+680': {'Q_pico_m3s': 1.1571867, 'hora_pico': '01 12:04', 'lluvia_mm': 93.8161854, 'exceso_mm': 46.9080927},
    '1+822': {'Q_pico_m3s': 0.2418867, 'hora_pico': '01 12:11', 'lluvia_mm': 93.8161854, 'exceso_mm': 46.9080927},
    '1+979': {'Q_pico_m3s': 0.2545058, 'hora_pico': '01 12:25', 'lluvia_mm': 93.8161854, 'exceso_mm': 46.9080927},
    '2+055': {'Q_pico_m3s': 0.3459089, 'hora_pico': '01 12:25', 'lluvia_mm': 93.8161854, 'exceso_mm': 56.2897113},
    'E-10': {'Q_pico_m3s': 2.0381352, 'hora_pico': '01 12:55', 'lluvia_mm': 93.8161854, 'exceso_mm': 51.598902},
    '2+576': {'Q_pico_m3s': 0.273524, 'hora_pico': '01 12:24', 'lluvia_mm': 93.8161854, 'exceso_mm': 56.2897113},
    '2+820': {'Q_pico_m3s': 0.2799703, 'hora_pico': '01 12:37', 'lluvia_mm': 93.8161854, 'exceso_mm': 46.9080927},
    'E-15': {'Q_pico_m3s': 1.0007951, 'hora_pico': '01 12:24', 'lluvia_mm': 93.8161854, 'exceso_mm': 42.2172834},
    '3+480': {'Q_pico_m3s': 0.5644872, 'hora_pico': '01 12:26', 'lluvia_mm': 93.8161854, 'exceso_mm': 46.9080927},
    '3+660': {'Q_pico_m3s': 1.2953208, 'hora_pico': '01 12:39', 'lluvia_mm': 93.8161854, 'exceso_mm': 46.9080927},
    '3+920': {'Q_pico_m3s': 0.5111903, 'hora_pico': '01 12:20', 'lluvia_mm': 93.8161854, 'exceso_mm': 23.4540464},
    '4+080': {'Q_pico_m3s': 0.6073972, 'hora_pico': '01 12:03', 'lluvia_mm': 93.8161854, 'exceso_mm': 28.1448556},
    '4+205': {'Q_pico_m3s': 0.4969047, 'hora_pico': '01 12:02', 'lluvia_mm': 93.8161854, 'exceso_mm': 70.3621391},
    '4+396': {'Q_pico_m3s': 0.8386673, 'hora_pico': '01 12:03', 'lluvia_mm': 93.8161854, 'exceso_mm': 70.3621391},
}

EMBALSES_CN = {
    '0+200': {'Q_pico_m3s': 0.3772445, 'hora_pico': '01 12:06', 'lluvia_mm': 93.8161854, 'exceso_mm': 50.1632512},
    'Embalse 0+200': {'Q_entrada_m3s': 0.3772445, 'hora_entrada': '01 12:06', 'Q_salida_m3s': 0.0105448, 'hora_salida': '01 13:47', 'cota_max_m': 12.0714221, 'volumen_max_m3': 805.9963602},
    '0+320': {'Q_pico_m3s': 0.3995054, 'hora_pico': '01 12:14', 'lluvia_mm': 93.8161854, 'exceso_mm': 50.1632512},
    'Embalse 0+320': {'Q_entrada_m3s': 0.3995054, 'hora_entrada': '01 12:14', 'Q_salida_m3s': 0.0275517, 'hora_salida': '01 13:34', 'cota_max_m': 11.9601597, 'volumen_max_m3': 526.4243161},
    'E-03': {'Q_pico_m3s': 0.4196984, 'hora_pico': '01 12:12', 'lluvia_mm': 93.8161854, 'exceso_mm': 50.1632512},
    'Embalse E-03': {'Q_entrada_m3s': 0.4196984, 'hora_entrada': '01 12:12', 'Q_salida_m3s': 0.3162023, 'hora_salida': '01 12:17', 'cota_max_m': 12.8017403, 'volumen_max_m3': 46.7697135},
    '0+776': {'Q_pico_m3s': 0.3833321, 'hora_pico': '01 12:13', 'lluvia_mm': 93.8161854, 'exceso_mm': 50.1632512},
    'Embalse 0+776': {'Q_entrada_m3s': 0.3833321, 'hora_entrada': '01 12:13', 'Q_salida_m3s': 0.1126647, 'hora_salida': '01 12:30', 'cota_max_m': 12.1664483, 'volumen_max_m3': 364.408908},
    '1+100': {'Q_pico_m3s': 3.5612487, 'hora_pico': '01 12:33', 'lluvia_mm': 93.8161854, 'exceso_mm': 60.0944771},
    'Embalse 1+100': {'Q_entrada_m3s': 3.5612487, 'hora_entrada': '01 12:33', 'Q_salida_m3s': 1.8822811, 'hora_salida': '01 12:58', 'cota_max_m': 12.0526315, 'volumen_max_m3': 3575.4579058},
    '1+490': {'Q_pico_m3s': 1.3797002, 'hora_pico': '01 12:10', 'lluvia_mm': 93.8161854, 'exceso_mm': 64.6645778},
    'Embalse 1+490': {'Q_entrada_m3s': 1.3797002, 'hora_entrada': '01 12:10', 'Q_salida_m3s': 0.5513985, 'hora_salida': '01 12:21', 'cota_max_m': 11.9575257, 'volumen_max_m3': 599.2906612},
    '1+552': {'Q_pico_m3s': 0.6253049, 'hora_pico': '01 12:12', 'lluvia_mm': 93.8161854, 'exceso_mm': 64.6645778},
    'Embalse 1+552': {'Q_entrada_m3s': 0.6253049, 'hora_entrada': '01 12:12', 'Q_salida_m3s': 0.1860822, 'hora_salida': '01 12:27', 'cota_max_m': 12.0296122, 'volumen_max_m3': 416.7025067},
    '1+822': {'Q_pico_m3s': 0.3869888, 'hora_pico': '01 12:11', 'lluvia_mm': 93.8161854, 'exceso_mm': 64.6645778},
    'Embalse 1+822': {'Q_entrada_m3s': 0.3869888, 'hora_entrada': '01 12:11', 'Q_salida_m3s': 0.249576, 'hora_salida': '01 12:18', 'cota_max_m': 11.8646873, 'volumen_max_m3': 93.3593541},
    '1+979': {'Q_pico_m3s': 0.4051076, 'hora_pico': '01 12:26', 'lluvia_mm': 93.8161854, 'exceso_mm': 64.6645778},
    'Embalse 1+979': {'Q_entrada_m3s': 0.4051076, 'hora_entrada': '01 12:26', 'Q_salida_m3s': 0.2337917, 'hora_salida': '01 12:43', 'cota_max_m': 11.8477272, 'volumen_max_m3': 310.8892867},
    '2+055': {'Q_pico_m3s': 0.5398584, 'hora_pico': '01 12:26', 'lluvia_mm': 93.8161854, 'exceso_mm': 79.2150045},
    'Embalse 2+055': {'Q_entrada_m3s': 0.5398584, 'hora_entrada': '01 12:26', 'Q_salida_m3s': 0.2803036, 'hora_salida': '01 12:45', 'cota_max_m': 12.1828858, 'volumen_max_m3': 541.9426306},
    'E-10': {'Q_pico_m3s': 3.3964338, 'hora_pico': '01 12:56', 'lluvia_mm': 93.8161854, 'exceso_mm': 77.349563},
    'Embalse E-10': {'Q_entrada_m3s': 3.3964338, 'hora_entrada': '01 12:56', 'Q_salida_m3s': 2.8062055, 'hora_salida': '01 13:17', 'cota_max_m': 12.5071039, 'volumen_max_m3': 3697.6507961},
    '2+576': {'Q_pico_m3s': 0.4270539, 'hora_pico': '01 12:24', 'lluvia_mm': 93.8161854, 'exceso_mm': 79.2150045},
    'Embalse 2+576': {'Q_entrada_m3s': 0.4270539, 'hora_entrada': '01 12:24', 'Q_salida_m3s': 0.1668573, 'hora_salida': '01 12:48', 'cota_max_m': 12.5032516, 'volumen_max_m3': 486.3214601},
    '2+820': {'Q_pico_m3s': 0.4435457, 'hora_pico': '01 12:38', 'lluvia_mm': 93.8161854, 'exceso_mm': 64.6645778},
    'Embalse 2+820': {'Q_entrada_m3s': 0.4435457, 'hora_entrada': '01 12:38', 'Q_salida_m3s': 0.2318188, 'hora_salida': '01 13:06', 'cota_max_m': 13.0309908, 'volumen_max_m3': 664.1453657},
    'E-15': {'Q_pico_m3s': 1.9826889, 'hora_pico': '01 12:25', 'lluvia_mm': 93.8161854, 'exceso_mm': 73.9677338},
    'Embalse E-15': {'Q_entrada_m3s': 1.9826889, 'hora_entrada': '01 12:25', 'Q_salida_m3s': 1.0570327, 'hora_salida': '01 12:43', 'cota_max_m': 13.1728063, 'volumen_max_m3': 1484.6525171},
    '3+480': {'Q_pico_m3s': 0.8985126, 'hora_pico': '01 12:26', 'lluvia_mm': 93.8161854, 'exceso_mm': 64.6645778},
    'Embalse 3+480': {'Q_entrada_m3s': 0.8985126, 'hora_entrada': '01 12:26', 'Q_salida_m3s': 0.4464265, 'hora_salida': '01 12:47', 'cota_max_m': 13.5120623, 'volumen_max_m3': 775.8348796},
    '3+660': {'Q_pico_m3s': 1.6453655, 'hora_pico': '01 12:40', 'lluvia_mm': 93.8161854, 'exceso_mm': 51.7773782},
    'Embalse 3+660': {'Q_entrada_m3s': 1.6453655, 'hora_entrada': '01 12:40', 'Q_salida_m3s': 0.5798824, 'hora_salida': '01 13:28', 'cota_max_m': 13.7701342, 'volumen_max_m3': 4005.1151492},
    '3+920': {'Q_pico_m3s': 1.2693782, 'hora_pico': '01 12:21', 'lluvia_mm': 93.8161854, 'exceso_mm': 50.1632512},
    'Embalse 3+920': {'Q_entrada_m3s': 1.2693782, 'hora_entrada': '01 12:21', 'Q_salida_m3s': 0.209495, 'hora_salida': '01 13:07', 'cota_max_m': 13.7968268, 'volumen_max_m3': 1799.9828239},
    '4+080': {'Q_pico_m3s': 1.2777709, 'hora_pico': '01 12:03', 'lluvia_mm': 93.8161854, 'exceso_mm': 50.1632512},
    'Embalse 4+080': {'Q_entrada_m3s': 1.2777709, 'hora_entrada': '01 12:03', 'Q_salida_m3s': 0.2066288, 'hora_salida': '01 12:09', 'cota_max_m': 13.8694469, 'volumen_max_m3': 259.4834943},
}

EMBALSES_C = {
    '0+200': {'Q_pico_m3s': 0.1803768, 'hora_pico': '01 12:06', 'lluvia_mm': 93.8161854, 'exceso_mm': 28.1448556},
    'Embalse 0+200': {'Q_entrada_m3s': 0.1803768, 'hora_entrada': '01 12:06', 'Q_salida_m3s': 0.0049022, 'hora_salida': '01 13:15', 'cota_max_m': 12.0456182, 'volumen_max_m3': 690.2922003},
    '0+320': {'Q_pico_m3s': 0.1601925, 'hora_pico': '01 12:13', 'lluvia_mm': 93.8161854, 'exceso_mm': 23.4540464},
    'Embalse 0+320': {'Q_entrada_m3s': 0.1601925, 'hora_entrada': '01 12:13', 'Q_salida_m3s': 0.0185012, 'hora_salida': '01 12:52', 'cota_max_m': 11.9357233, 'volumen_max_m3': 170.8766886},
    'E-03': {'Q_pico_m3s': 0.1681619, 'hora_pico': '01 12:11', 'lluvia_mm': 93.8161854, 'exceso_mm': 23.4540464},
    'Embalse E-03': {'Q_entrada_m3s': 0.1681619, 'hora_entrada': '01 12:11', 'Q_salida_m3s': 0.1681455, 'hora_salida': '01 12:11', 'cota_max_m': 12.6680901, 'volumen_max_m3': 0.7681802},
    '0+776': {'Q_pico_m3s': 0.1842493, 'hora_pico': '01 12:12', 'lluvia_mm': 93.8161854, 'exceso_mm': 28.1448556},
    'Embalse 0+776': {'Q_entrada_m3s': 0.1842493, 'hora_entrada': '01 12:12', 'Q_salida_m3s': 0.0583922, 'hora_salida': '01 12:28', 'cota_max_m': 12.0875601, 'volumen_max_m3': 205.7706408},
    '1+100': {'Q_pico_m3s': 1.4429533, 'hora_pico': '01 12:32', 'lluvia_mm': 93.8161854, 'exceso_mm': 28.1448556},
    'Embalse 1+100': {'Q_entrada_m3s': 1.4429533, 'hora_entrada': '01 12:32', 'Q_salida_m3s': 1.1259993, 'hora_salida': '01 12:46', 'cota_max_m': 11.8343699, 'volumen_max_m3': 407.4856829},
    '1+490': {'Q_pico_m3s': 0.7755468, 'hora_pico': '01 12:10', 'lluvia_mm': 93.8161854, 'exceso_mm': 42.2172834},
    'Embalse 1+490': {'Q_entrada_m3s': 0.7755468, 'hora_entrada': '01 12:10', 'Q_salida_m3s': 0.4308826, 'hora_salida': '01 12:17', 'cota_max_m': 11.8957535, 'volumen_max_m3': 233.5855223},
    '1+552': {'Q_pico_m3s': 0.3908398, 'hora_pico': '01 12:11', 'lluvia_mm': 93.8161854, 'exceso_mm': 46.9080927},
    'Embalse 1+552': {'Q_entrada_m3s': 0.3908398, 'hora_entrada': '01 12:11', 'Q_salida_m3s': 0.1373303, 'hora_salida': '01 12:24', 'cota_max_m': 11.9881985, 'volumen_max_m3': 227.5447633},
    '1+822': {'Q_pico_m3s': 0.2418867, 'hora_pico': '01 12:11', 'lluvia_mm': 93.8161854, 'exceso_mm': 46.9080927},
    'Embalse 1+822': {'Q_entrada_m3s': 0.2418867, 'hora_entrada': '01 12:11', 'Q_salida_m3s': 0.1948802, 'hora_salida': '01 12:16', 'cota_max_m': 11.8134074, 'volumen_max_m3': 29.5071708},
    '1+979': {'Q_pico_m3s': 0.2545058, 'hora_pico': '01 12:25', 'lluvia_mm': 93.8161854, 'exceso_mm': 46.9080927},
    'Embalse 1+979': {'Q_entrada_m3s': 0.2545058, 'hora_entrada': '01 12:25', 'Q_salida_m3s': 0.1822729, 'hora_salida': '01 12:38', 'cota_max_m': 11.7985673, 'volumen_max_m3': 140.8057805},
    '2+055': {'Q_pico_m3s': 0.3459089, 'hora_pico': '01 12:25', 'lluvia_mm': 93.8161854, 'exceso_mm': 56.2897113},
    'Embalse 2+055': {'Q_entrada_m3s': 0.3459089, 'hora_entrada': '01 12:25', 'Q_salida_m3s': 0.1954071, 'hora_salida': '01 12:43', 'cota_max_m': 12.1064163, 'volumen_max_m3': 299.7329853},
    'E-10': {'Q_pico_m3s': 2.0381352, 'hora_pico': '01 12:55', 'lluvia_mm': 93.8161854, 'exceso_mm': 51.598902},
    'Embalse E-10': {'Q_entrada_m3s': 2.0381352, 'hora_entrada': '01 12:55', 'Q_salida_m3s': 1.7649897, 'hora_salida': '01 13:13', 'cota_max_m': 12.3721937, 'volumen_max_m3': 2014.5882562},
    '2+576': {'Q_pico_m3s': 0.273524, 'hora_pico': '01 12:24', 'lluvia_mm': 93.8161854, 'exceso_mm': 56.2897113},
    'Embalse 2+576': {'Q_entrada_m3s': 0.273524, 'hora_entrada': '01 12:24', 'Q_salida_m3s': 0.1361629, 'hora_salida': '01 12:43', 'cota_max_m': 12.4690388, 'volumen_max_m3': 262.1993577},
    '2+820': {'Q_pico_m3s': 0.2799703, 'hora_pico': '01 12:37', 'lluvia_mm': 93.8161854, 'exceso_mm': 46.9080927},
    'Embalse 2+820': {'Q_entrada_m3s': 0.2799703, 'hora_entrada': '01 12:37', 'Q_salida_m3s': 0.1482924, 'hora_salida': '01 13:04', 'cota_max_m': 12.9625465, 'volumen_max_m3': 389.6313456},
    'E-15': {'Q_pico_m3s': 1.0007951, 'hora_pico': '01 12:24', 'lluvia_mm': 93.8161854, 'exceso_mm': 42.2172834},
    'Embalse E-15': {'Q_entrada_m3s': 1.0007951, 'hora_entrada': '01 12:24', 'Q_salida_m3s': 0.7586523, 'hora_salida': '01 12:35', 'cota_max_m': 13.1087186, 'volumen_max_m3': 416.0264443},
    '3+480': {'Q_pico_m3s': 0.5644872, 'hora_pico': '01 12:26', 'lluvia_mm': 93.8161854, 'exceso_mm': 46.9080927},
    'Embalse 3+480': {'Q_entrada_m3s': 0.5644872, 'hora_entrada': '01 12:26', 'Q_salida_m3s': 0.3433245, 'hora_salida': '01 12:42', 'cota_max_m': 13.4557422, 'volumen_max_m3': 335.5653804},
    '3+660': {'Q_pico_m3s': 1.2953208, 'hora_pico': '01 12:39', 'lluvia_mm': 93.8161854, 'exceso_mm': 46.9080927},
    'Embalse 3+660': {'Q_entrada_m3s': 1.2953208, 'hora_entrada': '01 12:39', 'Q_salida_m3s': 0.4386751, 'hora_salida': '01 13:25', 'cota_max_m': 13.7329387, 'volumen_max_m3': 3443.1739333},
    '3+920': {'Q_pico_m3s': 0.5111903, 'hora_pico': '01 12:20', 'lluvia_mm': 93.8161854, 'exceso_mm': 23.4540464},
    'Embalse 3+920': {'Q_entrada_m3s': 0.5111903, 'hora_entrada': '01 12:20', 'Q_salida_m3s': 0.1800342, 'hora_salida': '01 12:44', 'cota_max_m': 13.7762452, 'volumen_max_m3': 425.0650382},
    '4+080': {'Q_pico_m3s': 0.6073972, 'hora_pico': '01 12:03', 'lluvia_mm': 93.8161854, 'exceso_mm': 28.1448556},
    'Embalse 4+080': {'Q_entrada_m3s': 0.6073972, 'hora_entrada': '01 12:03', 'Q_salida_m3s': 0.1558765, 'hora_salida': '01 12:07', 'cota_max_m': 13.81801, 'volumen_max_m3': 91.4632512},
}
