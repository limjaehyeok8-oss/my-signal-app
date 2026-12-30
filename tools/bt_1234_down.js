// 1234봇: 앱 코드(gs/Bot.gs botW1234·botGrade·_botDecideDaily)를 그대로 불러 돌림. 입력(파일): {mode:"sig"|"run", cal, d:{종목:{dates,o,h,l,c}}, skip:{이름:{종목:[막을 날짜 번호]}}, runs:[{name,skip,max,start}]}
const fs = require("fs"), vm = require("vm"), path = require("path"), X = vm.createContext({console}); vm.runInContext(fs.readFileSync(path.join(__dirname, "..", "gs", "Bot.gs"), "utf8"), X);
const I = JSON.parse(fs.readFileSync(process.argv[2], "utf8")), FEE = X.BOT_FEE, W = 504, cut = (d, i) => { const a = Math.max(0, i + 1 - W), r = {}; for (const k of ["dates", "o", "h", "l", "c"]) r[k] = d[k].slice(a, i + 1); return r; };   // 봇처럼 최근 2년만
const SG = {};
for (const s in I.d) { const d = I.d[s], a = SG[s] = []; for (let i = 60; i < d.c.length; i++) { const z = cut(d, i), g = X.botHaGreen(z.o, z.h, z.l, z.c); if (X.botW1234(g, z.l, z.c.length - 1)) a.push(i); } }
if (I.mode === "sig") {
  const out = {}; for (const s in I.d) { const d = I.d[s], S = []; let t = 0; d.c.forEach((v, i) => { t += v; if (i >= 200) t -= d.c[i - 200]; S.push(i >= 199 ? t / 200 : null); });
    out[s] = SG[s].map(i => { const m = S[i], m6 = S[i - 120], m3 = S[i - 60], y = i >= 250 ? d.c[i] / d.c[i - 250] - 1 : null; return [i, m == null || m6 == null || y == null ? null : (d.c[i] < m && (m / m6 - 1) * 100 < 3 && y < .15 ? 1 : 0), m == null || m3 == null ? null : (d.c[i] < m && m / m3 - 1 < -.02 ? 1 : 0), m == null ? null : (d.c[i] < m ? 1 : 0)]; }); }   // [번호, 앱 봇 화면의 장기 하락·횡보, 200일선 아래 + 선이 내려감, 200일선 아래]
  process.stdout.write(JSON.stringify(out)); return;   // exit 를 부르면 긴 결과가 중간에 잘림
}
const IX = {}, set = {}; for (const s in I.d) { IX[s] = {}; I.d[s].dates.forEach((x, i) => IX[s][x] = i); set[s] = new Set(SG[s]); }
for (const r of I.runs) {
  const bad = {}, sk = I.skip[r.skip] || {}; for (const s in sk) bad[s] = new Set(sk[s]);
  const st = {cash: 1, pos: [], pend: []}, eq = [], tr = []; X.BOT_D_MAX = r.max; let used = 0;
  for (const day of I.cal) {
    if (day < r.start) continue;
    st.pend.sort((a, b) => (a.act === "sell" ? 0 : 1) - (b.act === "sell" ? 0 : 1));
    for (const o of st.pend) {
      const i = IX[o.s][day]; if (i === undefined) continue; const op = I.d[o.s].o[i];
      if (o.act === "sell") { const j = st.pos.findIndex(p => p.s === o.s); if (j < 0) continue; const p = st.pos[j], px = op * (1 - FEE); let pct = px / p.avg - 1;
        if (o.part && !p.half) { const q = p.qty * o.part; st.cash += q * px; p.qty -= q; p.half = true; p.hr = pct; continue; }
        st.cash += p.qty * px; st.pos.splice(j, 1); if (p.half && p.hr != null) pct = .5 * p.hr + .5 * pct; tr.push([o.s, p.sig, i, pct]); }
      else { if (st.pos.length >= r.max || st.pos.some(p => p.s === o.s)) continue; const cost = op * (1 + FEE), b = r.free ? 1 / r.max : Math.min(st.cash, 1 / r.max); if (b < 1e-6) continue; st.cash -= b; const t2 = op + 2 * Math.max(op - o.l1, op * .04); st.pos.push({s: o.s, qty: b / cost, avg: cost, px: op, l1: o.l1, t2, half: false, sig: i - 1}); }
    }
    let t = st.cash; for (const p of st.pos) { const i = IX[p.s][day]; if (i !== undefined) p.px = I.d[p.s].c[i]; t += p.qty * p.px; } eq.push([day, t]); used += st.pos.length;
    const list = [], data = {}; for (const s in I.d) { const i = IX[s][day]; if (i !== undefined && set[s].has(i) && !(bad[s] && bad[s].has(i))) { list.push(s); data[s] = cut(I.d[s], i); } }
    for (const p of st.pos) { const i = IX[p.s][day]; if (i !== undefined && !data[p.s]) data[p.s] = cut(I.d[p.s], i); }
    X.BOT_D_LIST = list; st.pend = X._botDecideDaily(st, data, day);
  }
  process.stdout.write(JSON.stringify({name: r.name, eq: r.free ? [] : eq, tr, used: used / eq.length}) + "\n");
}
