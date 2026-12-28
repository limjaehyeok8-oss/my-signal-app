// 앱 서버 코드(gs/*.gs)를 그대로 불러 과거 신호일마다 추천 점수·손익비·월봉·주봉·낙폭을 계산 (그날까지의 봉만 넣음)
// 입력: 한 줄에 한 종목 {t, ts, o, h, l, c, v, a(배당 뺀 종가), e:[신호일 번호]} → 출력: {t, f:[{sc, rr, mb, wk, d52, jk, tr, bw, hl, a200, side, nul}]}
const fs = require("fs"), path = require("path"), dir = path.join(__dirname, "..", "gs");
let NOW = Date.now(); const RD = Date;
class FD extends RD { constructor(...a) { if (a.length) super(...a); else super(NOW); } static now() { return NOW; } }
const none = new Proxy(function () {}, { get: (t, k) => k === Symbol.toPrimitive ? () => "" : none, apply: () => { throw new Error("서버 기능 막음"); } });
const Utilities = { formatDate: (d, tz, f) => { const p = {}; new Intl.DateTimeFormat("en-US", { timeZone: tz, hourCycle: "h23", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit" }).formatToParts(d).forEach((x) => { p[x.type] = x.value; }); return f.replace(/yyyy|MM|dd|HH|mm|ss|u/g, (k) => ({ yyyy: p.year, MM: p.month, dd: p.day, HH: p.hour, mm: p.minute, ss: p.second, u: String(new RD(Date.UTC(p.year, p.month - 1, p.day)).getUTCDay() || 7) })[k]); } };
const src = fs.readdirSync(dir).filter((f) => f.endsWith(".gs")).map((f) => fs.readFileSync(path.join(dir, f), "utf8")).join("\n");
const G = ["PropertiesService", "CacheService", "UrlFetchApp", "SpreadsheetApp", "LockService", "ScriptApp", "Logger", "ContentService", "Session", "DriveApp", "MailApp"];
const app = new Function("Date", "Utilities", ...G, src + "\nvar __gv = getAiVerdict2, __x = {}; getAiVerdict2 = function () { var a = [].slice.call(arguments), r = __gv.apply(null, a); __x = {bd: a[4] && a[4].indexOf('하락') !== -1 && (a[2] > 75 || a[3] > 75) ? 1 : 0, dv: a[4] && a[4].indexOf('하락') !== -1 ? 1 : 0, ai: r.score}; a[2] = Math.min(a[2], 75); a[3] = Math.min(a[3], 75); __x.ai0 = __gv.apply(null, a).score; return r; };\nreturn {aiX: function (d, w, hd, hw) { __x = {}; _aiScoreQuick(d, w, hd, hw); return __x; }, getSignalContext, calculateMA, pickOne, calculateHeikinAshi_GAS, _mbW, _trPW, _boxW, _pickFlat, longBuyNow, _botWeeklyLow, _botHeat};")(FD, Utilities, ...G.map(() => none));
const NAMES = ["opens", "highs", "lows", "closes", "volumes"], pack = (r) => { const o = { timestamps: r.map((x) => x[0]), dates: r.map((x) => new RD(x[0] * 1000).toISOString().slice(5, 10)) }; NAMES.forEach((k, i) => { o[k] = r.map((x) => x[i + 1]); }); return o; };
let err = 0, first = "";
function feat(q) {
  const n = q.c.length, row = (i) => [q.ts[i], q.o[i], q.h[i], q.l[i], q.c[i], q.v[i]], wk = [], at = []; let cur = null;
  for (let i = 0; i < n; i++) { const w = Math.floor((q.ts[i] / 86400 + 3) / 7); if (w !== cur) { cur = w; wk.push({ s: i }); } at[i] = wk.length - 1; }
  const agg = (s, e) => { const r = row(s); for (let i = s + 1; i <= e; i++) { r[2] = Math.max(r[2], q.h[i]); r[3] = Math.min(r[3], q.l[i]); r[4] = q.c[i]; r[5] += q.v[i]; } return r; };
  const full = wk.map((w, i) => agg(w.s, i + 1 < wk.length ? wk[i + 1].s - 1 : n - 1));
  return q.e.map((i) => {
    NOW = (q.ts[i] + 7.5 * 3600) * 1000;                           // 그날 장이 끝난 뒤 (ts = 장 시작 시각)
    const d = pack(Array.from({ length: Math.min(252, i + 1) }, (_, k) => row(i + 1 - Math.min(252, i + 1) + k))), k = at[i], w = pack(full.slice(Math.max(0, k - 260), k).concat([agg(wk[k].s, i)]));
    const sc = q.c[i] / q.a[i]; d.closes = d.closes.map((_, z) => q.a[i + 1 - d.closes.length + z] * sc);        // 앱 서버처럼 종가만 배당을 뺀 값 (그날 기준)
    { const s0 = Math.max(0, k - 260); w.closes = w.closes.map((_, z) => { const y = s0 + z, last = y === k ? i : wk[y + 1].s - 1; return q.a[last] * sc; }); }
    const o = {};
    if (q.lg) { const bw = app._boxW(d), t = app._trPW(d, w).split("|"); o.lg = app._mbW(w) === 1 || (bw != null && bw < 50) || (t[2] && t[2] !== "상승") || app._pickFlat(d, w) ? 0 : 1; o.lt = (t[2] && t[2] !== "상승") || app._pickFlat(d, w) ? 0 : 1; return o; }   // 앱 추천 공통 제외(lgOk + _pickFlat) / 그중 장기 하락·횡보만
    if (q.x) try {                                                  // #3·#4: 앱 횡보장 판정 그대로 + 20일선 기울기(판정에 쓰는 5일 변화) / AI 점수와 '과열권 + 하락 다이버전스 -1' 조건 (ai0 = 그 -1 이 없을 때 점수)
      const hd = app.calculateHeikinAshi_GAS(d), hx = app.calculateHeikinAshi_GAS(w), L = d.closes.length; o.side2 = app.getSignalContext(d, w, hd, hx, q.t).sideways ? 1 : 0; o.sl = (app.calculateMA(d.closes, 20) / app.calculateMA(d.closes.slice(0, L - 5), 20) - 1) * 100;
      Object.assign(o, app.aiX(d, w, hd, hx));
    } catch (e) { err++; if (!first) first = String(e.stack).slice(0, 300); }
    try {
      const hw = app.calculateHeikinAshi_GAS(w), m = hw.closes.length - 1, hi = Math.max(...d.highs.slice(-250)); o.wk = hw.closes[m] > hw.opens[m] ? 1 : 0; o.mb = app._mbW(w); o.d52 = (1 - q.c[i] / hi) * 100;
      const s200 = d.closes.slice(-200); o.a200 = s200.length === 200 ? (q.c[i] > s200.reduce((a, b) => a + b, 0) / 200 ? 1 : 0) : null;
      const r = app.pickOne(q.t, d, w); if (r) { o.sc = r.sc; o.rl = r.lt; o.rr = r.rr; o.jk = r.jk; o.trs = r.tr; o.bw = r.bw; o.hl = r.hl; o.side = r.why.some((x) => /횡보장/.test(x)) ? 1 : 0; o.today = r.tag.some((x) => x.indexOf("매수 신호 오늘") > -1) ? 1 : 0; } else o.nul = 1;
    } catch (e) { err++; if (!first) first = String(e.stack).slice(0, 300); o.err = 1; }
    return o; });
}
// 봇 신호: 장기 매수 봇(longBuyNow) · 저점봇(주봉 초저점, 장기 하락·횡보면 안 씀). 주가 끝난 날마다 봄
function bots(q) {
  const n = q.c.length, day = q.ts.map((t) => new RD(t * 1000).toISOString().slice(0, 10)), wk = q.ts.map((t) => Math.floor((t / 86400 + 3) / 7)), dow = q.ts.map((t) => new RD(t * 1000).getUTCDay()), R = { long: [], low: [], lowAll: [], long1y: [] };
  let w = 0, pl = -9, pa = -9;
  for (let i = 0; i < n - 1; i++) {
    if (wk[i + 1] === wk[i]) continue; w++;                                                  // i = 그 주의 마지막 거래일
    if (i < 252) continue;
    const cut = (e, m) => { const s = Math.max(0, e + 1 - m), k = q.c[e] / q.a[e]; return { o: q.o.slice(s, e + 1), h: q.h.slice(s, e + 1), l: q.l.slice(s, e + 1), c: q.a.slice(s, e + 1).map((x) => x * k), dates: day.slice(s, e + 1), ts: q.ts.slice(s, e + 1) }; };
    const e = dow[i] >= 5 ? i : i + 1, buy = (m) => { const d = cut(e, m); return app.longBuyNow(d.c, d.c.length - 1, { opens: d.o, highs: d.h, lows: d.l, closes: d.c, timestamps: d.ts }); };                                        // 금요일이 휴장이면 앱은 다음 거래일에 알아챔
    try { if (i >= 400 && buy(1300)) R.long.push(e); } catch (x) {}                               // 규칙이 1년보다 긴 자료(76주 이상)를 봐서 5년치를 줌. 상장 초기라 그래도 모자라면 건너뜀
    try { if (i >= 400 && buy(252)) R.long1y.push(e); } catch (x) {}                              // 지금 앱처럼 1년치만 주면 (오류가 나면 앱도 그 종목을 건너뜀)
    const b = cut(i, 1300);
    if (app._botWeeklyLow(b, true).sig) {
      if (w - pa > 2) R.lowAll.push(i); pa = w;                                                  // 붙어서 뜬 주는 한 번 (앱과 같은 묶음 기준)
      if (!app._botHeat(b, q.t).down) { if (w - pl > 2) R.low.push(i); pl = w; }
    }
  }
  return R;
}
const rl = require("readline").createInterface({ input: process.stdin });
rl.on("line", (s) => { if (s) { const q = JSON.parse(s); process.stdout.write(JSON.stringify({ t: q.t, f: q.bot ? bots(q) : feat(q) }) + "\n"); } });
rl.on("close", () => { if (err) process.stderr.write("계산 오류 " + err + "건 " + first + "\n"); });
