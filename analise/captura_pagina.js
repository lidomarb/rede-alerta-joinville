// Captura a página inteira do simulador (Chrome headless via CDP), no instante t do evento.
// Uso: node captura_pagina.js <html> <saida.png> [horas=3.5] [largura=1440]
"use strict";
const {spawn} = require("child_process"), path = require("path"), fs = require("fs"), os = require("os");
const [html, out, horas = "3.5", larg = "1440"] = process.argv.slice(2);
const CHROME = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe", PORT = 9333;
const perfil = fs.mkdtempSync(path.join(os.tmpdir(), "cdp-"));
const ch = spawn(CHROME, ["--headless=new", `--remote-debugging-port=${PORT}`, `--user-data-dir=${perfil}`, "--hide-scrollbars", "about:blank"], {stdio: "ignore"});
const espera = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  let alvo;
  for (let i = 0; i < 50 && !alvo; i++){ try { alvo = (await (await fetch(`http://127.0.0.1:${PORT}/json`)).json()).find(t => t.type === "page"); } catch { await espera(200); } }
  const ws = new WebSocket(alvo.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
  let id = 0; const pend = {}, eventos = [];
  ws.onmessage = m => { const d = JSON.parse(m.data); if (d.id && pend[d.id]) { pend[d.id](d); delete pend[d.id]; } else eventos.push(d.method); };
  const cmd = (method, params = {}) => new Promise(r => { const k = ++id; pend[k] = r; ws.send(JSON.stringify({id: k, method, params})); });
  await cmd("Page.enable");
  await cmd("Emulation.setEmulatedMedia", {features: [{name: "prefers-color-scheme", value: "light"}, {name: "prefers-reduced-motion", value: "reduce"}]});
  await cmd("Emulation.setDeviceMetricsOverride", {width: +larg, height: 1000, deviceScaleFactor: 2, mobile: false});
  await cmd("Page.navigate", {url: "file:///" + path.resolve(html).replace(/\\/g, "/")});
  await espera(2500);
  const r = await cmd("Runtime.evaluate", {expression: `reiniciar(); avancar(${+horas} * 3600); render(true); document.documentElement.scrollHeight`, returnByValue: true});
  if (r.result.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails));
  const alt = r.result.result.value;
  await cmd("Emulation.setDeviceMetricsOverride", {width: +larg, height: alt, deviceScaleFactor: 2, mobile: false});
  await espera(800);
  await cmd("Runtime.evaluate", {expression: "render(true)"}); await espera(800);
  const rel = await cmd("Runtime.evaluate", {expression: "document.querySelector(\"#clk\").textContent", returnByValue: true}); console.log("relógio:", rel.result.result.value);
  const shot = await cmd("Page.captureScreenshot", {format: "png", captureBeyondViewport: true});
  fs.writeFileSync(out, Buffer.from(shot.result.data, "base64"));
  console.log("altura da página:", alt, "px; gravado:", out);
  ws.close(); ch.kill();
})().catch(e => { console.error(e); ch.kill(); process.exit(1); });
