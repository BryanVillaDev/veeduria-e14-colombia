# ⚖️ Veeduría E-14 — Descargador ciudadano de actas

Extensión de Chrome para **descargar a tu computador las actas E-14 públicas** del portal de
divulgación de la Registraduría, para veeduría ciudadana.

## ¿Qué hace y qué NO hace?

- ✅ Descarga las imágenes (PDF) de las actas que **ya son públicas** en el portal oficial, a una
  carpeta **que tú eliges en tu propio PC**.
- ✅ Es **reanudable**: si la cierras, al volver a pulsar el botón continúa donde quedó.
- ✅ Código **abierto y legible** (`downloader.js`). **No envía nada a ningún servidor**, no pide
  contraseñas, no tiene publicidad ni telemetría.
- ❌ No modifica nada en la Registraduría. No accede a datos privados. Solo lee lo público.

## Instalar (Chrome o Edge) — 1 sola vez

1. Descarga y **descomprime** esta carpeta (`extension-ciudadano`) en tu PC.
2. Abre Chrome y entra a: `chrome://extensions`
3. Arriba a la derecha, activa **"Modo de desarrollador"**.
4. Pulsa **"Cargar descomprimida"** (Load unpacked) y selecciona la carpeta `extension-ciudadano`.
5. Listo. Verás la extensión "Veeduría E-14" en la lista.

## Usar

1. Entra al portal oficial de actas E-14 (el de divulgación de la Registraduría;
   p. ej. `https://divulgacione14presidentet.registraduria.gov.co/home`).
2. Aparece un **recuadro naranja arriba a la derecha**: "⚖️ Veeduría E-14 — Descargar actas".
3. Pulsa **"ELEGIR CARPETA Y EMPEZAR"** y elige una **carpeta vacía** (ej. `Documentos\actas_e14`).
4. Acepta el permiso de Chrome para **guardar archivos** en esa carpeta.
5. Verás el contador en vivo (OK / ya estaban / fallos / progreso). **Deja la pestaña abierta.**

## Notas

- Son del orden de **120.000 actas (~12–15 GB)**. Puede tardar **1–3 horas** según tu internet.
- Si tienes poco disco, puedes pararla cuando quieras; lo descargado queda guardado.
- Quedan también: `allTransmissionCodes.json` (el índice) y `_fallos.json` (si algo falló;
  reanuda pulsando el botón otra vez).
- **Sé respetuoso con el servidor**: la extensión baja con concurrencia moderada (6 a la vez).
  No la modifiques para saturar el sitio.
- Requisitos: Chrome/Edge actualizado (la descarga a carpeta usa la *File System Access API*).

## ¿Por qué importa?

Las actas son la **prueba primaria** del conteo. Tenerlas guardadas por muchos ciudadanos,
en paralelo, garantiza que la evidencia **no se pierda ni se altere** sin que quede copia.
Entre más gente las espeje, más robusta es la veeduría.

---
*Herramienta de veeduría ciudadana. Descarga únicamente información pública. Úsala con responsabilidad.*
