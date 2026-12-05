# Archivos de GEO5 de la validación estructural

Aquí van los archivos de GEO5 2026 (programa «Muro en voladizo») de las cuatro
corridas de la hoja de entrada de `docs/validacion_estructural.md`, sección 5:

- `1100_cabezal` y `1100_alero` (obra 1+100),
- `D1_cabezal` y `D1_alero` (obra D1),

con la extensión que GEO5 les ponga al guardar. Lo que GEO5 imprime se
registra en `../corrida_geo5.json` (versión, fecha, configuración y, por obra
y muro, los cinco campos), y después se regenera el documento con
`python -m tests.apoyo.validacion_estructural --escribir`.
