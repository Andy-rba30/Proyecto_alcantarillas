# Proyecto de HEC-HMS de la validación hidrológica

Es la mitad externa de `docs/validacion_hms.md`, como los proyectos `.hy8` lo son de
`docs/validacion_hy8.md`. Aquí están el proyecto de HEC-HMS 4.12 (`validacion_hms/`),
cómo se armó y cómo se corre. Las lecturas que usa el documento están en
`tests/fixtures/corrida_hms.py`.

## Archivos

| Archivo | Qué es | Quién lo escribe |
|---|---|---|
| `cuencas_iter16.csv` | Copia sin editar de `CORRIDAS_CIERRE_FINAL/iter16/entradas/cuencas_unificado.csv` (sha1 `7f4496fb…`) | copia |
| `obras_iter16.csv` | Geometría vigente de las 21 obras A (sección, largo, fondos, rasante, cota de afectación, lado de entrada) | `construir_proyecto.py obras` (lee `D:\Modelado via`, solo lectura) |
| `curvas_cota_volumen.csv` | Curva cota-volumen aguas arriba de cada obra | `curvas_cota_volumen.py` (Python de QGIS; lee el MDT del dron, solo lectura) |
| `validacion_hms/` | El proyecto de HMS: `.hms`, `.basin`, `.met`, `.gage`, `.control`, `.run`, `.pdata`, las series en texto (`lluvia.csv`, `tablas_cota_volumen.csv`), los registros (`*.log`) y los resultados (`results/RUN_*.results`) | `construir_proyecto.py proyecto` y HMS (HMS reescribe los archivos de texto al correr) |
| `correr_hms.py` | Script de HMS (Jython): pasa las series a DSS y corre las cuatro corridas | — |
| `leer_resultados.py` | Lee los XML de resultados y escribe `tests/fixtures/corrida_hms.py` | — |

Los `.dss` no se versionan: los vuelve a escribir `correr_hms.py` desde los CSV.

## Cómo se corre

La biblioteca DSS de HMS no abre rutas con caracteres fuera de ASCII: el repositorio tiene
que estar en una ruta sin acentos (por ejemplo `D:\alc_validacion_hms`).

```
py -3.13 -m tests.fixtures.hms.construir_proyecto obras        # solo si cambia el diseño
"C:\Program Files\QGIS 3.40.3\bin\python-qgis.bat" tests\fixtures\hms\curvas_cota_volumen.py
py -3.13 -m tests.fixtures.hms.construir_proyecto proyecto
set VALIDACION_HMS=D:\alc_validacion_hms\tests\fixtures\hms
cd /d "C:\Program Files\HEC\HEC-HMS\4.12"
HEC-HMS.cmd -s %VALIDACION_HMS%\correr_hms.py
cd /d D:\alc_validacion_hms
py -3.13 -m tests.fixtures.hms.leer_resultados --escribir
py -3.13 -m tests.apoyo.validacion_hms --escribir
```

Las dos corridas con embalse tardan unos cuatro minutos cada una (HMS baja el paso del
embalse a 2–5 s).

## Cuándo hay que volver a correr HMS

`tests/test_validacion_hms.py` compara el área, el CN, el C y el retardo (0,6 Tc) del
proyecto guardado con los que la app calcula en el commit. Si la app cambia el Tc o el C
de una cuenca, ese test falla: hay que repetir los pasos de arriba, no ajustar el
documento.
