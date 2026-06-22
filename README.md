# ⚖️ Veeduría E-14 — Herramientas ciudadanas de auditoría electoral

Herramientas abiertas para **descargar y auditar las actas E-14** de la elección presidencial de
Colombia (2026), a partir de **datos públicos** de la Registraduría Nacional. El objetivo es que
cualquier ciudadano pueda **conservar la evidencia** y **verificar el conteo** de forma independiente.

> ⚠️ **Aviso de uso responsable.** Este proyecto solo procesa **información pública**. No es una
> acusación ni una prueba de fraude por sí mismo. Cualquier diferencia detectada por OCR es **una
> señal para revisar**, no una conclusión: debe confirmarse contra la imagen del acta y, en última
> instancia, contra el escrutinio oficial. La credibilidad de una veeduría está en su rigor.

---

## 🧩 1. Para CUALQUIER ciudadano: extensión para descargar las actas

La pieza más importante. Una extensión de Chrome/Edge que, en el portal oficial de actas E-14,
descarga **todas las actas públicas (PDF) a tu computador**, a una carpeta que tú eliges.

- 📦 Carpeta: [`extension-ciudadano/`](extension-ciudadano/) · zip listo: `veeduria-e14-extension.zip`
- 📖 Instrucciones: [`extension-ciudadano/LEEME.md`](extension-ciudadano/LEEME.md)
- ✅ Solo lee datos públicos. **Sin telemetría, sin credenciales, código legible.** Reanudable.

**Por qué importa:** las actas son la prueba primaria del conteo. Si **muchos ciudadanos** las
espejan en paralelo, la evidencia no se puede perder ni alterar sin que quede copia.

---

## 🔬 2. Para perfiles técnicos: pipeline de auditoría

Scripts en Python para reproducir el análisis. No se incluyen datos pesados (ver `.gitignore`);
los scripts los regeneran desde las fuentes públicas.

### Componentes
| Script | Qué hace |
|---|---|
| `inspect_index.py` | Inspecciona el índice maestro de actas (`allTransmissionCodes.json`). |
| `boletin_scrape.py` / `boletin_load.py` | Descarga el **boletín oficial** (resultados por municipio) y lo carga a ClickHouse. |
| `crosswalk_build.py` | Cruza códigos E-14 ↔ boletín por **nombre** (los códigos difieren entre sistemas). |
| `poc_build.py` / `poc_audit.py` | Render de actas a imagen + verificación de **sumatorias** internas. |
| `dept_build.py` / `dept_aggregate.py` | OCR de un departamento completo y cruce por municipio. |
| `skew_select.py` / `skew_analyze.py` | Prueba de **sesgo direccional** (OCR vs boletín) con candidatos de control. |
| `pdet_analyze.py` | Desempeño por candidato en **zonas de conflicto** (municipios PDET, datos.gov.co). |
| `panel_server.py` + `panel.html` | Panel de auditoría (proxy **solo-lectura** a ClickHouse + dashboard). |
| `highlight_cell.py` / `montage_cepeda.py` | Recorte/zoom de celdas para verificación humana. |

### Requisitos
- Python 3.10+ con `pymupdf` y `pillow` (`pip install pymupdf pillow`).
- (Opcional, para el panel/cruce) un **ClickHouse**. La conexión se configura por variables de entorno:
  ```
  CH_HOST=http://tu-clickhouse:8123/   CH_USER=default   CH_KEY=tu_password
  ```
  Ningún secreto está embebido en el código.

### Metodología (resumen)
1. **Espejar** las actas E-14 (extensión) — la evidencia primaria.
2. **Boletín oficial** → ClickHouse (resultados por municipio; el boletín público no baja a mesa).
3. **Crosswalk** E-14 ↔ boletín por nombre de municipio.
4. **OCR** de las actas (lectura asistida por visión) → votos por mesa.
5. **Cruce**: OCR agregado por municipio **vs** boletín oficial.
6. **Sesgo**: ¿hay diferencia *direccional consistente* para algún candidato, usando a los demás como control?

### Hallazgos preliminares (honestos)
- **Cobertura**: a nivel nacional ~99% de las mesas tienen acta E-14 transmitida; algunas zonas
  remotas (p. ej. Vaupés ~62%) tienen baja transmisión — eso, por sí solo, no es fraude.
- **OCR de 1 pasada** confirma a los candidatos grandes al agregado, pero **subcuenta sistemáticamente
  a los candidatos pequeños** (números de 1–2 dígitos) — es un artefacto de la lectura, no del conteo.
- En la muestra analizada **no se encontró un sesgo sistemático** a favor o en contra de los
  candidatos grandes; las diferencias eran ruido de OCR (simétrico) y se cierran con doble lectura.
- Estos resultados son **preliminares y parciales**; el dato definitivo es el **escrutinio final**.

---

## 🔒 Privacidad y alcance
- Este repositorio **no contiene** las actas (PDF), capturas (HAR) ni credenciales — solo el código.
- Todo lo procesado es información de acceso público publicada por la Registraduría.
- Sé respetuoso con los servidores oficiales (concurrencia moderada).

## Licencia
MIT — ver [LICENSE](LICENSE). Úsalo, mejóralo y compártelo.
