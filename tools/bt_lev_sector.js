// 레버리지봇: 앱 코드(gs/Bot.gs _botDecideVidya)를 그대로 불러 종목 목록·보유 수만 바꿔 하루씩 돌림. 입력(파일): {cal:[날짜], d:{종목:{dates,o,h,l,c}}, runs:[{name,list,max,pri,start}]}
const fs = require("fs"), vm = require("vm"), path = require("path");
let src = fs.readFileSync(path.join(__dirname, "..", "gs", "Bot.gs"), "utf8").replace(/\r\n/g, "\n");
const A = "up.sort(function (a, b) { return info[b].mom - info[a].mom; });"; if (src.split(A).length !== 2) throw new Error("순위 줄을 못 찾음");
src = src.replace(A, "up.sort(function (a, b) { return (PRI[b] || 0) - (PRI[a] || 0) || info[b].mom - info[a].mom; });");
const X = vm.createContext({PRI: {}, console}); vm.runInContext(src, X);
const wk0 = X.botWeekKey, km = {}; X.botWeekKey = s => km[s] === undefined ? (km[s] = wk0(s)) : km[s];
const I = JSON.parse(fs.readFileSync(process.argv[2], "utf8")), cal = I.cal, FEE = X.BOT_FEE, W = 504;     // 봇처럼 최근 2년만 봄
const wd = {}, md = {}; cal.forEach((d, i) => { const n = cal[i + 1]; wd[d] = !!n && X.botWeekKey(n) !== X.botWeekKey(d); md[d] = !!n && n.slice(0, 7) !== d.slice(0, 7); });
const low0 = X._botWeeklyLow, mon0 = X._botMonthBear, M = {};
for (const s in I.d) {
  const d = I.d[s], m = M[s] = {ix: {}, low: [], mon: []}; d.dates.forEach((x, i) => m.ix[x] = i);
  for (let i = 204; i < d.c.length; i++) {
    const a = Math.max(0, i + 1 - W), z = {dates: d.dates.slice(a, i + 1), o: d.o.slice(a, i + 1), h: d.h.slice(a, i + 1), l: d.l.slice(a, i + 1), c: d.c.slice(a, i + 1)};
    m.low[i] = low0(z, wd[d.dates[i]]); m.mon[i] = mon0(z, md[d.dates[i]]);
  }
}
X._botWeeklyLow = d => M[d.s].low[d.i]; X._botMonthBear = d => M[d.s].mon[d.i];
for (const r of I.runs) {
  X.BOT_V_LIST = r.list; X.PRI = r.pri || {}; const st = {cash: 1, pos: [], pend: []}, eq = [], tr = []; let inv = 0; const by = {};
  for (let k = 0; k < cal.length; k++) {
    const day = cal[k]; if (day < r.start) continue; X.BOT_V_MAX = r.max;
    st.pend.sort((a, b) => (a.act === "sell" ? 0 : 1) - (b.act === "sell" ? 0 : 1));
    for (const o of st.pend) {
      const i = M[o.s].ix[day]; if (i === undefined) continue; const op = I.d[o.s].o[i];
      if (o.act === "sell") { const j = st.pos.findIndex(p => p.s === o.s); if (j < 0) continue; const p = st.pos[j], px = op * (1 - FEE); st.cash += p.qty * px; tr.push([o.s, px / p.avg - 1]); st.pos.splice(j, 1); }
      else { if (st.pos.length >= r.max || st.pos.some(p => p.s === o.s)) continue; const cost = op * (1 + FEE), b = Math.min(st.cash, X._botEquity(st, 1) / r.max); if (b < 1e-6) continue; st.cash -= b; st.pos.push({s: o.s, qty: b / cost, avg: cost, px: op, low: o.low || null}); }
    }
    let t = st.cash; const data = {};
    for (const p of st.pos) { const i = M[p.s].ix[day]; if (i !== undefined) p.px = I.d[p.s].c[i]; t += p.qty * p.px; by[p.s] = (by[p.s] || 0) + 1; }
    eq.push([day, t]); inv += 1 - st.cash / t;
    for (const s of r.list) { const m = M[s], i = m && m.ix[day]; if (i >= 204) data[s] = {s, i, c: I.d[s].c.slice(i - 204, i + 1), dates: [day]}; }
    st.pend = X._botDecideVidya(st, data, day, wd[day], md[day]);
  }
  process.stdout.write(JSON.stringify({name: r.name, eq, tr, inv: inv / eq.length, by}) + "\n");
}
