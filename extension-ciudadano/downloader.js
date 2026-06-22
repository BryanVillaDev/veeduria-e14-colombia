/* Veeduría E-14 — Descargador ciudadano de actas
 * Se ejecuta SOLO en el portal de divulgación E-14 de la Registraduría.
 * Descarga las actas públicas (PDF) a una carpeta que tú eliges, en tu propio computador.
 * No envía datos a ningún lado. Código abierto y legible a propósito.
 */
(function () {
  // Solo en el portal de divulgación E-14 (no en otras páginas de la Registraduría)
  if (!location.host.startsWith("divulgacione14")) return;
  if (window.__veeCiudadano) return;
  window.__veeCiudadano = true;

  const INDEX = "/assets/temis/divipol_json/allTransmissionCodes.json";
  const pad = (s, n) => String(s).padStart(n, "0");
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const urlFor = (n) =>
    `/assets/temis/pdf/${n.idDepartmentCode}/${pad(n.municipalityCode, 3)}/${pad(n.idZoneCode, 3)}/${pad(n.standCode, 2)}/${pad(n.numberStand, 3)}/PRE/${n.expectedName}`;

  const V = { running: false, done: 0, ok: 0, skip: 0, fail: 0, total: 0, fails: [], start: 0 };

  function mkPanel() {
    if (document.getElementById("__veeboxx")) return;
    const box = document.createElement("div");
    box.id = "__veeboxx";
    box.style.cssText =
      "position:fixed;top:12px;right:12px;z-index:2147483647;background:#0b0b0b;color:#19ff19;font:12px/1.45 monospace;padding:12px;border:2px solid #ff7a19;border-radius:8px;width:312px;box-shadow:0 4px 24px rgba(0,0,0,.6)";
    box.innerHTML =
      '<div style="font-weight:bold;margin-bottom:6px;color:#ff7a19">⚖️ Veeduría E-14 — Descargar actas</div>' +
      '<button id="vpick" style="width:100%;padding:9px;font:bold 13px monospace;cursor:pointer;background:#ff7a19;color:#000;border:0;border-radius:5px">ELEGIR CARPETA Y EMPEZAR</button>' +
      '<div id="vstat" style="margin-top:8px;white-space:pre-wrap">Pulsa el botón y elige una carpeta vacía.\nDescarga ~12-15 GB. Deja esta pestaña abierta.</div>' +
      '<div style="margin-top:6px;font-size:10px;color:#888">Solo descarga datos públicos a tu PC. Reanudable.</div>';
    (document.body || document.documentElement).appendChild(box);
    box.querySelector("#vpick").onclick = start;
    window.__veeRender = render;
  }

  const stat = () => document.getElementById("vstat");
  const fmt = (s) => {
    s = Math.round(s);
    const h = (s / 3600) | 0, m = ((s % 3600) / 60) | 0, x = s % 60;
    return (h ? h + "h " : "") + (m ? m + "m " : "") + x + "s";
  };
  function render() {
    const el = (Date.now() - V.start) / 1000, rate = V.done / Math.max(el, 1);
    const eta = rate > 0 ? (V.total - V.done) / rate : 0;
    const s = stat(); if (!s) return;
    s.textContent =
      `OK: ${V.ok}\nYa estaban: ${V.skip}\nFallos: ${V.fail}\n` +
      `Progreso: ${V.done}/${V.total} (${(100 * V.done / Math.max(V.total, 1)).toFixed(1)}%)\n` +
      `Vel: ${rate.toFixed(1)}/s | ${fmt(el)}\nETA: ${V.running ? fmt(eta) : "—"}`;
  }

  const dirCache = new Map();
  async function getDir(root, parts) {
    const key = parts.join("/");
    if (dirCache.has(key)) return dirCache.get(key);
    let h = root;
    for (const p of parts) h = await h.getDirectoryHandle(p, { create: true });
    dirCache.set(key, h);
    return h;
  }
  async function exists(dir, name) {
    try { await dir.getFileHandle(name); return true; } catch (e) { return false; }
  }
  async function fetchRetry(u) {
    for (let a = 1; a <= 3; a++) {
      try {
        const r = await fetch(u, { credentials: "include" });
        const ct = r.headers.get("content-type") || "";
        if (r.ok && ct.includes("pdf")) return await r.arrayBuffer();
        throw new Error("http " + r.status);
      } catch (e) { if (a === 3) throw e; await sleep(400 * a); }
    }
  }

  async function start() {
    if (V.running) return;
    let root;
    try { root = await window.showDirectoryPicker({ mode: "readwrite" }); }
    catch (e) { stat().textContent = "Selección cancelada. Vuelve a pulsar el botón."; return; }
    stat().textContent = "Cargando índice de actas…";
    let txt;
    try { txt = await (await fetch(INDEX, { credentials: "include" })).text(); }
    catch (e) { stat().textContent = "No se pudo cargar el índice. ¿Estás en el portal de actas E-14?"; return; }
    try {
      const ih = await root.getFileHandle("allTransmissionCodes.json", { create: true });
      const w = await ih.createWritable(); await w.write(txt); await w.close();
    } catch (e) {}
    const data = JSON.parse(txt).data;
    const nodes = [];
    for (const k of Object.keys(data)) for (const n of data[k].nodes || []) nodes.push(n);
    V.total = nodes.length; V.done = 0; V.ok = 0; V.skip = 0; V.fail = 0; V.fails = []; V.running = true; V.start = Date.now();
    render();
    const ui = setInterval(render, 1000);
    const CONC = 6; let idx = 0;
    async function worker() {
      while (idx < nodes.length && V.running) {
        const n = nodes[idx++];
        const parts = [n.idDepartmentCode, pad(n.municipalityCode, 3), pad(n.idZoneCode, 3), pad(n.standCode, 2), pad(n.numberStand, 3)];
        try {
          const dir = await getDir(root, parts);
          if (await exists(dir, n.expectedName)) { V.skip++; V.done++; continue; }
          const buf = await fetchRetry(urlFor(n));
          const fh = await dir.getFileHandle(n.expectedName, { create: true });
          const w = await fh.createWritable(); await w.write(buf); await w.close();
          V.ok++; V.done++;
        } catch (e) {
          V.fail++; V.done++;
          if (V.fails.length < 3000) V.fails.push({ id: n.idTransmissionCode, url: urlFor(n), e: String(e) });
        }
      }
    }
    await Promise.all(Array.from({ length: CONC }, worker));
    V.running = false; clearInterval(ui); render();
    try {
      const fh = await root.getFileHandle("_fallos.json", { create: true });
      const w = await fh.createWritable(); await w.write(JSON.stringify(V.fails, null, 2)); await w.close();
    } catch (e) {}
    stat().textContent += "\n✅ TERMINADO. Si hay fallos, vuelve a pulsar el botón (reanuda).";
  }

  if (document.body) mkPanel();
  else window.addEventListener("DOMContentLoaded", mkPanel);
  // El portal es una SPA; reasegura el panel
  setInterval(mkPanel, 3000);
})();
