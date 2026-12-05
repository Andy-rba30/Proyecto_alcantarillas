# Archivos de GEO5 de la validación estructural

Corrida del 2026-12-05 con GEO5 2026.77 (programa «Muro en voladizo», licencia
Educational), según la hoja de entrada de `docs/validacion_estructural.md`,
sección 5:

- `1100_cabezal.guz` y `1100_alero.guz` (obra 1+100),
- `D1_cabezal.guz` y `D1_alero.guz` (obra D1).

Cada archivo trae el muro con la B de la app y dos análisis de equilibrio:
el [1] es GEO5 tal cual; el [2] es el mismo muro con la sobrecarga sobre el
talón con coeficiente 0, como la app en volteo y deslizamiento.

Lo que GEO5 imprime está registrado en `../corrida_geo5.json`: FS, fuerzas,
portante y los pasos de la B mínima. Si se vuelve a correr GEO5, se actualiza
ese JSON y se regenera el documento con
`python -m tests.apoyo.validacion_estructural --escribir`.
