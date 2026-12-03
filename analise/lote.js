/*
 * Executor em lote do simulador de eventos discretos (mesmo motor do simulador_rede_alerta.html), geometria real de Joinville.
 * Uso: node lote.js [repeticoes]                 ->  todos os experimentos, grava resultados_lote.json
 *      node lote.js [repeticoes] E1,E10,E12      ->  só os listados, grava resultados_<exp>.json para cada um
 * Versão anterior (geometria ilustrativa): lote_v1_ilustrativa.js.bak / resultados_lote_v1_ilustrativa.json
 */
"use strict";
const vm = require("vm"), fs = require("fs"), path = require("path");
const REP = +(process.argv[2] || 20);

globalThis.any = new Proxy(function(){}, {
  get: (t, p) => p === "value" ? "ref" : p === Symbol.toPrimitive ? () => 0 : p === "dataset" ? {t: "est"} : any,
  apply: () => any, set: () => true });
globalThis.document = {querySelector: () => any, querySelectorAll: () => [], documentElement: any};
globalThis.window = {matchMedia: () => ({matches: true, addEventListener(){}}), addEventListener(){}, devicePixelRatio: 1};
globalThis.matchMedia = window.matchMedia;
globalThis.getComputedStyle = () => ({getPropertyValue: () => "#000"});
globalThis.requestAnimationFrame = () => 0;
globalThis.MutationObserver = class { observe(){} };
for (const f of ["jgeo.js", "jitm.js", "series.js"])   // dados do simulador, carregados via <script src> no navegador
  vm.runInThisContext(fs.readFileSync(path.join(__dirname, "..", "dados", f), "utf8"));
const html = fs.readFileSync(path.join(__dirname, "simulador_rede_alerta.html"), "utf8");
vm.runInThisContext(/<script>([\s\S]*)<\/script>/.exec(html)[1]);
const G = (expr) => vm.runInThisContext(expr);

const med = v => { const a = [...v].sort((x, y) => x - y); return a[Math.floor(a.length / 2)]; };
const pct = (v, p) => { const a = [...v].sort((x, y) => x - y); return a[Math.min(a.length - 1, Math.floor(p * a.length))]; };

function rodar(over = {}, seed = 1, opts = {}){
  G(`P = Object.assign({}, DEF, ${JSON.stringify(over)}, {seed: ${seed}}); build(); S.falhas = ${JSON.stringify(opts.falhas || [])};`);
  const S = G("S"), passo = G("passo"), antecip = G("antecipacoes");
  const inj = (opts.inj || []).map(x => ({...x})), det = {}, maxA = new Array(S.nodes.length).fill(0);
  while (S.t < S.hor){
    passo();
    for (let i = 0; i < S.nodes.length; i++) if (S.nodes[i].A > maxA[i]) maxA[i] = S.nodes[i].A;
    for (const x of inj){
      if (!x.feito && S.t >= x.t){
        x.feito = true;
        if (x.tipo === "bateria"){ const n = S.nodes[x.no]; n.vivo = false; n.txAt = null; det["bat" + x.no] = {t0: S.t, A: n.A}; }
        if (x.tipo === "downlink"){ const n = S.nodes[x.no]; n.dl = [0.95, 1.25, 1.55]; det["dl" + x.no] = {t0: S.t, A: n.A}; }
      }
    }
    for (const k in det){
      const d = det[k];
      if (k.startsWith("bat") && d.t1 === undefined && S.srv[+k.slice(3)].silencio) d.t1 = S.t;
      if (k.startsWith("dl") && d.t1 === undefined && S.nodes[+k.slice(2)].dl === null) d.t1 = S.t;
    }
  }
  const ant = antecip(), st = S.stats, transic = S.logA.filter(l => l.h).length, pa = G("preAlertas()");
  const detG = S.gws.filter(g => g.tFalha !== null).map(g => ({gw: g.id, min: g.tDet !== null ? (g.tDet - g.tFalha) / 60 : null}));
  const costeiras = S.nodes.filter(n => n.fm > 0).map(n => n.i);
  const cob = S.nodes.filter(n => !n.foraCob), evC = cob.reduce((a, n) => a + n.txEvt, 0);
  return {
    der: st.txEvt ? st.entEvt / st.txEvt : NaN, derCob: evC ? (S.entEvtCob || 0) / evC : NaN, txEvt: st.txEvt, tx: st.tx, colis: st.colis, perd: st.perd,
    colisPor1000: 1000 * st.colis / Math.max(1, st.tx), semDemodPor1000: 1000 * (st.semDemod || 0) / Math.max(1, st.tx),
    antMin: ant.length ? Math.min(...ant) : NaN, antMed: ant.length ? med(ant) : NaN, ant20: ant.length ? ant.filter(a => a >= 20).length / ant.length : NaN, nPares: ant.length, ant,
    lat: S.lat.slice(), transPorEst: transic / S.nodes.length,
    cargaMed: S.nodes.reduce((a, n) => a + n.q, 0) / S.nodes.length,
    silenciosas: S.srv.filter(s => s.silencio).length, foraCob: S.nodes.filter(n => n.foraCob).length,
    gwLTE: S.gws.reduce((a, g) => a + g.encLTE, 0), det,
    costA1: costeiras.filter(i => maxA[i] >= 1).length, costA2: costeiras.filter(i => maxA[i] >= 2).length, nCost: costeiras.length,
    sf: S.nodes.map(n => n.sf), gws: S.gws.map(g => g.nome),
    paN: pa.n, paOk20: pa.ok20, paPerd: pa.perdidos, paLeads: pa.leads, detGw: detG,
    pmMax: S.pm.max, pmT: S.pm.tPrim.slice(), atencaoChuva: S.nodes.filter(n => n.P1h >= 60 || (n.Pac || 0) >= 100).length,
    maxA: maxA.slice()
  };
}
function agregar(rods){
  const campos = ["der", "derCob", "colisPor1000", "semDemodPor1000", "perd", "antMin", "antMed", "ant20", "transPorEst", "cargaMed", "silenciosas", "gwLTE", "foraCob", "nPares", "costA1", "costA2"];
  const out = {n: rods.length};
  for (const c of campos){
    const v = rods.map(r => r[c]).filter(Number.isFinite);
    if (!v.length){ out[c] = null; continue; }
    const m = v.reduce((a, b) => a + b, 0) / v.length;
    const sd = Math.sqrt(v.reduce((a, b) => a + (b - m) ** 2, 0) / Math.max(1, v.length - 1));
    out[c] = {m, ic: 1.96 * sd / Math.sqrt(v.length), min: Math.min(...v), max: Math.max(...v)};
  }
  const A = rods.flatMap(r => r.ant), L = rods.flatMap(r => r.lat);
  out.antPool = {n: A.length, p20: A.filter(a => a >= 20).length / Math.max(1, A.length), p5: A.length ? pct(A, 0.05) : null, med: A.length ? med(A) : null};
  out.latPool = {n: L.length, med: L.length ? med(L) : null, p95: L.length ? pct(L, 0.95) : null, max: L.length ? Math.max(...L) : null};
  out.antAll = A.map(x => Math.round(x * 10) / 10); out.latAll = L.map(x => Math.round(x * 10) / 10);
  out.gws = rods[0].gws; out.sf = rods[0].sf;
  const n = rods.reduce((a, r) => a + r.paN, 0);           // pré-alertas: perdidos contam como falha
  out.preAlerta = {n, ok20: n ? rods.reduce((a, r) => a + r.paOk20, 0) / n : null, perdidos: n ? rods.reduce((a, r) => a + r.paPerd, 0) / n : null};
  const dg = rods.flatMap(r => r.detGw).map(d => d.min).filter(x => x !== null);
  out.detGw = {n: dg.length, med: dg.length ? med(dg) : null, max: dg.length ? Math.max(...dg) : null};
  const pm = rods.map(r => r.pmMax); out.pmMax = {dist: [0, 1, 2, 3].map(a => pm.filter(x => x === a).length / pm.length)};
  out.maxA = [0, 1, 2, 3].map(a => rods.reduce((s, r) => s + r.maxA.filter(x => x >= a).length, 0) / rods.length);
  return out;
}
const serie = (over, opts = {}, rep = REP) => agregar(Array.from({length: rep}, (_, i) => rodar(over, 1000 + i, opts)));
const t0 = Date.now(); const log = s => console.log(`[${((Date.now() - t0) / 1000).toFixed(0)} s] ${s}`);
const BV = {central: "prefeitura"};         // base: fase 1 planejada, central no telhado da Prefeitura
const FUT = {central: "boavista"};          // possibilidade futura: central no Mirante do Morro do Boa Vista

// E10: modelo de propagação (Hata do artigo × ITM com relevo, tabela de analise/relevo_itm.py)
function E10(){ const out = [];
  for (const central of ["prefeitura", "boavista"]) for (const prop of ["hata", "itm_mdt", "itm_mdt_p2108", "itm_mds"]){ out.push({central, prop, ...serie({central, prop})}); log("E10 " + central + " " + prop); }
  for (const prop of ["itm_mdt", "itm_mdt_p2108"]){ out.push({central: "prefeitura+mirante", prop, ...serie({central: "prefeitura", bordaMorro: true, prop})}); log("E10 prefeitura + borda no Mirante " + prop); }
  return out; }
// E11: antena interna nos gateways de borda (perda de entrada ITU-R P.2109, alvenaria: mediana 14,3 dB, P70 18,5 dB)
function E11(){ const out = [];
  for (const central of ["prefeitura", "boavista"]) for (const prop of ["hata", "itm_mdt", "itm_mdt_p2108"]) for (const penBorda of [0, 14.3, 18.5]){
    out.push({central, prop, penBorda, ...serie({central, prop, penBorda})}); log("E11 " + central + " " + prop + " " + penBorda); }
  return out; }

const EXP = {};
// E1: cenários
const quedas = [{t: 2.5 * 3600, gw: "B3", tipo: "acesso"}, {t: 2.5 * 3600, gw: "B4", tipo: "energia"}, {t: 3.0 * 3600, gw: "B4", tipo: "nobreak"}];
EXP.E1 = () => { const R = {}; R.E1 = {};
for (const [nome, over, opts] of [
  ["Planejada (Prefeitura)", BV, {}], ["Futuro: central no Mirante", FUT, {}],
  ["Chuva extrema", {...BV, ...G("PRESETS.extremo")}, {}], ["Quedas em 2 gateways", BV, {falhas: quedas}],
  ["Canal único (P2P)", {...BV, ...G("PRESETS.p2p")}, {}], ["Fixa 60 min", {...BV, ...G("PRESETS.fixa60")}, {}],
  ["MCU acordado", {...BV, ...G("PRESETS.acordado")}, {}]]){
  R.E1[nome] = serie(over, opts); log("E1 " + nome);
}
return R.E1; };
// E2: J × canais, chuva extrema, central no Boa Vista
EXP.E2 = () => { const R = {}; R.E2 = [];
for (const C of ["1", "8"]) for (const J of [1, 5, 10, 20, 30, 45, 60, 90])
  R.E2.push({C: +C, J, ...serie({...BV, ...G("PRESETS.extremo"), canais: C, Jmodo: "manual", Jman: J})});
log("E2"); return R.E2; };
// E3: local do central × número de gateways de borda
EXP.E3 = () => { const R = {}; R.E3 = [];
for (const central of ["prefeitura", "boavista"]) for (const nB of [0, 2, 4, 6, 8, 10])
  R.E3.push({central, nB, ...serie({central, nBorda: nB})});
log("E3"); return R.E3; };
// E4: sombreamento
EXP.E4 = () => { const R = {}; R.E4 = [];
for (const sombra of ["H3", "fixo"]) for (const sigma of [4, 6, 8, 10]) R.E4.push({sombra, sigma, ...serie({...BV, sombra, sigma})});
log("E4"); return R.E4; };
// E5: falhas de borda
EXP.E5 = () => { const R = {}; R.E5 = [];
const bordas = ["B1", "B2", "B3", "B4", "B5", "B6"];
for (const k of [0, 2, 4, 6]) for (const [modo, over, tipo] of [["Wi-Fi, sem LTE", {lte: false}, "acesso"], ["Wi-Fi, com LTE", {lte: true}, "acesso"], ["Energia, sem nobreak", {}, "energia"]])
  R.E5.push({k, modo, ...serie({...BV, ...over}, {falhas: bordas.slice(0, k).map(g => ({t: 2.0 * 3600, gw: g, tipo}))})});
log("E5"); return R.E5; };
// E6: alarme falso por ondulação (cheia que toca o 1º contato, sem chuva e sem maré)
EXP.E6 = () => { const R = {}; R.E6 = [];
const filtros = {"Sem filtro": {pers: 0, histReed: 0, Th: 0}, "Só persistência": {pers: 20, histReed: 0, Th: 0}, "Só histerese": {pers: 0, histReed: 0.05, Th: 0}, "Completo (artigo)": {pers: 20, histReed: 0.05, Th: 30}};
for (const onda of [0, 0.03, 0.06, 0.10]) for (const [nome, f] of Object.entries(filtros))
  R.E6.push({onda, filtro: nome, ...serie({...BV, ...f, onda, H: 1.0, limChuva: 9999, mare: 0, horizonte: 12}, {}, Math.max(5, Math.round(REP / 2)))});
log("E6"); return R.E6; };
// E7: tempos operacionais
EXP.E7 = () => { const E7 = {silencio: [], downlink: []};
for (let i = 0; i < REP; i++){
  const no = (i * 7) % 25;
  for (const [tf, rot] of [[0.5 * 3600, "regime"], [3.5 * 3600, "evento"]]){
    const r = rodar({...BV, horizonte: 18}, 2000 + i, {inj: [{t: tf, tipo: "bateria", no}, {t: tf, tipo: "downlink", no: (no + 3) % 25}]});
    const b = r.det["bat" + no], d = r.det["dl" + ((no + 3) % 25)];
    E7.silencio.push({fase: rot, A: b.A, min: b.t1 !== undefined ? (b.t1 - b.t0) / 60 : null});
    E7.downlink.push({fase: rot, A: d.A, min: d.t1 !== undefined ? (d.t1 - d.t0) / 60 : null});
  }
}
log("E7"); return E7; };
// E8: maré meteorológica sem cheia fluvial (H = 0,3 m)
EXP.E8 = () => { const R = {}; R.E8 = [];
for (const surto of [0, 0.2, 0.4, 0.6, 0.8]) R.E8.push({surto, ...serie({...BV, H: 0.3, limChuva: 9999, surto})});
log("E8"); return R.E8; };
// E9: tempo de retorno da chuva (IDF Lopes) com cheia de referência
EXP.E9 = () => { const R = {}; R.E9 = [];
for (const TR of [2, 5, 10, 25, 50, 100]) R.E9.push({TR, ...serie({...BV, TR})});
log("E9"); return R.E9; };

EXP.E10 = E10; EXP.E11 = E11;
// E12: sensibilidade global (Morris, efeitos elementares), central na Prefeitura (fase 1), Hata
const FAT = [["sigma", 4, 10], ["hbB", 4, 15], ["hbC", 15, 40], ["cel", 0.6, 1.6], ["pers", 5, 40], ["penBorda", 0, 20], ["GgB", 2, 8], ["tp", 2, 4.5]];
function aplicaFat(x){ const o = {...BV}; FAT.forEach(([k, lo, hi], i) => { const v = lo + x[i] * (hi - lo); o[k] = v; }); return o; }
EXP.E12 = () => {
  const r = 10, pLev = 4, d = pLev / (2 * (pLev - 1)), k = FAT.length, rng = G("mulberry32")(4242), saidas = ["der", "pa20", "carga"];
  const ee = {}; saidas.forEach(s => ee[s] = FAT.map(() => []));
  const avalia = x => { const o = aplicaFat(x), rs = [0, 1, 2].map(s => rodar(o, 5000 + s));
    const n = rs.reduce((a, q) => a + q.paN, 0);
    return {der: rs.reduce((a, q) => a + q.der, 0) / 3, pa20: n ? rs.reduce((a, q) => a + q.paOk20, 0) / n : 1, carga: rs.reduce((a, q) => a + q.cargaMed, 0) / 3}; };
  for (let tr = 0; tr < r; tr++){
    let x = FAT.map(() => Math.floor(rng() * (pLev / 2)) / (pLev - 1)), y0 = avalia(x);
    const ordem = FAT.map((_, i) => i).sort(() => rng() - 0.5);
    for (const i of ordem){ const x2 = x.slice(); x2[i] = x[i] + d <= 1 ? x[i] + d : x[i] - d; const y1 = avalia(x2), sg = x2[i] > x[i] ? 1 : -1;
      saidas.forEach(s => ee[s][i].push(sg * (y1[s] - y0[s]) / d)); x = x2; y0 = y1; }
    log("E12 trajetória " + (tr + 1));
  }
  const res = {};
  saidas.forEach(s => res[s] = FAT.map(([nome, lo, hi], i) => { const v = ee[s][i], m = v.reduce((a, b) => a + b, 0) / v.length;
    return {fator: nome, faixa: [lo, hi], muEstrela: v.reduce((a, b) => a + Math.abs(b), 0) / v.length, mu: m, sigma: Math.sqrt(v.reduce((a, b) => a + (b - m) ** 2, 0) / Math.max(1, v.length - 1))}; }));
  return {r, niveis: pLev, delta: d, sementes: 3, res};
};
// E13: ganho da antena dos gateways (5 ou 8 dBi), com diagrama vertical, borda com antena interna (14,3 dB)
EXP.E13 = () => { const out = [];
  for (const central of ["prefeitura", "boavista"]) for (const prop of ["hata", "itm_mdt"]) for (const GgC of [5, 8]) for (const GgB of [5, 8]){
    out.push({central, prop, GgC, GgB, ...serie({central, prop, GgC, GgB, penBorda: 14.3, diagrama: true})}); log(`E13 ${central} ${prop} C${GgC} B${GgB}`); }
  return out; };
// E14: chuva observada (Itapoá, 2023) e limiares oficiais; maré meteorológica com limiares oficiais
EXP.E14 = () => { const out = [];
  for (const [ev, over] of [["projeto TR 10", {}], ["18/01/2023", {hidro: "chuva", chuvaCen: "real", serieReal: "itapoa_2023_01_18"}], ["15/06/2023", {hidro: "chuva", chuvaCen: "real", serieReal: "itapoa_2023_06_15"}]])
    for (const limiares of ["genericos", "oficiais"]) for (const prop of ["hata", "itm_mdt"]){
      out.push({evento: ev, limiares, prop, ...serie({...BV, ...over, limiares, prop})}); log(`E14 ${ev} ${limiares} ${prop}`); }
  for (const surto of [0.4, 0.8, 1.2]) for (const comChuva of [false, true]){
    out.push({evento: "maré " + surto + (comChuva ? " + chuva" : ""), limiares: "oficiais", prop: "hata", surto, ...serie({...BV, H: 0.3, surto, limiares: "oficiais", ...(comChuva ? {} : {limChuva: 9999, TR: 1.0001})})}); }
  log("E14 maré"); return out; };
// E15: modelo de colisão (ALOHA do artigo, captura de 6 dB, SIR por SF de Goursaud e Gorce como no ns-3) e limite de demoduladores do gateway
EXP.E15 = () => { const out = [];
  const cen = [["Planejada", BV], ["Chuva extrema", {...BV, ...G("PRESETS.extremo")}], ["Extrema, J = 5 s", {...BV, ...G("PRESETS.extremo"), Jmodo: "manual", Jman: 5}],
               ["Extrema, canal único", {...BV, ...G("PRESETS.extremo"), ...G("PRESETS.p2p")}]];
  const mod = [["aloha", 0], ["captura", 0], ["goursaud", 0], ["goursaud", 16], ["goursaud", 8]];
  for (const [cenario, over] of cen) for (const [colisao, demod] of mod){
    out.push({cenario, colisao, demod, ...serie({...over, colisao, demod})}); log(`E15 ${cenario} ${colisao} ${demod}`); }
  return out; };

const sel = (process.argv[3] || Object.keys(EXP).join(",")).split(",");
const R = {rep: REP};
for (const e of sel){ R[e] = EXP[e](); fs.writeFileSync(path.join(__dirname, `resultados_${e.toLowerCase()}.json`), JSON.stringify({rep: REP, [e]: R[e]}, null, 1)); }
if (!process.argv[3]) fs.writeFileSync(path.join(__dirname, "resultados_lote.json"), JSON.stringify(R, null, 1));
log("gravado: " + sel.join(", "));
