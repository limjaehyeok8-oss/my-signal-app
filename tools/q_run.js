// 추천 카드용 점수 파일(q.json)을 깃허브가 미리 계산: 실적 점수(gs/Quality.gs _qScore) + 지금 매수 점수 0~4(gs/BbAlert.gs _safeZone) + 40주선 대비 위치. 서버 코드를 그대로 불러 씀 (구글 호출 0)
const { vm, ctx, UA, fs } = require("./gas_harness");
const sleep = (ms) => new Promise((z) => setTimeout(z, ms)), OLD = process.argv[2];
async function get(u, h) { for (let t = 0; t < 3; t++) { try { const r = await fetch(u, { headers: Object.assign({ "User-Agent": UA }, h || {}), signal: AbortSignal.timeout(25000) }); if (r.ok) return await r.json(); if (r.status === 404) return null; if (r.status === 401 || r.status === 403) return null; } catch (e) {} await sleep(1500 * (t + 1)); } return null; }
function w40(t, c) { const w = []; let k0 = null; t.forEach((x, i) => { const k = Math.floor((x / 86400 + 3) / 7); if (k !== k0) { w.push(c[i]); k0 = k; } else w[w.length - 1] = c[i]; }); if (w.length < 40) return null; return c[c.length - 1] / (w.slice(-40).reduce((a, b) => a + b, 0) / 40) - 1; }
function chartOf(j) { const r = j && j.chart && j.chart.result && j.chart.result[0]; if (!r || !r.timestamp) return null; const k = r.indicators.quote[0], q = k.close, t = [], c = [], h = [], l = []; r.timestamp.forEach((x, i) => { if (q[i] != null) { t.push(x); c.push(q[i]); h.push(k.high[i] == null ? q[i] : k.high[i]); l.push(k.low[i] == null ? q[i] : k.low[i]); } }); if (!c.length) return null;
  const g = r.meta && r.meta.currentTradingPeriod && r.meta.currentTradingPeriod.regular, now = Date.now() / 1000; return { t, c, h, l, live: !!(g && now < g.end && t[t.length - 1] >= g.start) }; }   // live = 마지막 봉이 아직 안 끝난 장중 봉
function scoreOf(sym, d) { ctx.__z = { out: {}, sym, t: d.t, c: d.c }; vm.runInContext("_safeZone(__z.out, __z.sym, __z.t, __z.c, Math.max(0, __z.c.length - 5))", ctx); const s = ctx.__z.out.zs; d.zs = s; return s && s.length ? s[s.length - 1] : null; }
// ↗ 눌렸다 다시 오르는 중 (tools/bt_n.py nfind 와 같은 규칙): 20일 최저가 → 30일 안에 7%↑ 오르며 20일선 위 → 오른 폭의 30%↑ 되돌림(바닥은 안 깨짐) → 전날 고가와 20일선 위로 마감
function nfind(h, l, c) {
  const n = c.length, out = []; let st = 0, q = null, L, p0, P, pp, up, PL;
  for (let i = 0; i < n; i++) {
    if (i < 20) continue; let m = 0; for (let k = i - 19; k <= i; k++) m += c[k]; m /= 20;
    if (st && l[i] < L) { st = 0; if (q) q.end = "x"; q = null; }
    if (st === 0) { let lo = Infinity; for (let k = i - 19; k <= i; k++) lo = Math.min(lo, l[k]); if (l[i] <= lo && c[i] < m) { st = 1; L = l[i]; p0 = i; P = h[i]; pp = i; up = false; PL = Infinity; } continue; }
    if (st === 1) {
      if (i - p0 > 30) { st = 0; continue; }
      up = up || c[i] > m; if (h[i] >= P) { P = h[i]; pp = i; PL = Infinity; continue; }
      PL = Math.min(PL, l[i]); if (!(up && P / L - 1 >= 0.07 && pp - p0 >= 3 && P - PL >= 0.3 * (P - L))) continue;
      st = 2; q = { p0, pp, s: i, a: -1, b: -1, end: "" }; out.push(q);
    }
    PL = Math.min(PL, l[i]);
    if (q.a < 0 && i - pp >= 2 && c[i] > h[i - 1] && c[i] > m) q.a = i;
    if (c[i] > P) { q.b = i; q.end = "b"; st = 0; q = null; } else if (i - pp > 25) { q.end = "t"; st = 0; q = null; }
  }
  return out;
}
function nNow(d) {                                                 // 다시 오르기 시작한 지 며칠 됐나(0~2). 그날 매수 점수가 4/4였고, 그 뒤 바닥이 안 깨지고 앞 고점도 아직 안 뚫은 것만
  const n = d.c.length - (d.live ? 1 : 0), cut = (x) => x.slice(0, n), F = nfind(cut(d.h), cut(d.l), cut(d.c)), q = F[F.length - 1]; if (!q || q.a < 0 || n - 1 - q.a > 2 || q.end === "x" || q.end === "t" || (q.b >= 0 && q.b !== q.a)) return null;
  const z = d.zs; return z && z[z.length - d.c.length + q.a] === 4 ? n - 1 - q.a : null; }
function finOf(j) { ctx.__f = j && j.timeseries && j.timeseries.result; if (!ctx.__f || !ctx.__f.length) return undefined; try { return vm.runInContext("_qScore(__f)", ctx); } catch (e) { return undefined; } }
module.exports = { w40, chartOf, scoreOf, finOf, nfind, nNow };
if (require.main === module) (async () => {
  const U = vm.runInContext("pickUniverse()", ctx).filter((s) => /^[A-Z][A-Z0-9.\-]*$/.test(s) && !/\.(KS|KQ)$|-USD$/.test(s));
  const G = vm.runInContext("PICK_GROUPS", ctx), NO = new Set(); Object.keys(G).forEach((k) => { if (/ETF|레버리지|금·채권|크립토|보안/.test(k)) G[k].forEach((s) => NO.add(s)); });   // N자 표시 제외: 시험에 안 넣은 ETF 묶음, 효과 없던 보안
  let old = {}; try { old = JSON.parse(fs.readFileSync(OLD, "utf8")).m || {}; } catch (e) {}
  let a = null; try { a = vm.runInContext("_yhAuth(true)", ctx); } catch (e) {}
  const now = Math.floor(Date.now() / 1000), types = vm.runInContext("Q_TYPES", ctx).map((t) => "quarterly" + t).join(","), m = {}, px = {}, names = {}; let i = 0, nf = 0, kept = 0, nq = 0, ns = 0;
  await Promise.all(Array.from({ length: 6 }, async () => { while (i < U.length) { const s = U[i++], e = encodeURIComponent(s);
    const [f, ch] = await Promise.all([get("https://query1.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/" + e + "?type=" + types + "&period1=" + (now - 800 * 86400) + "&period2=" + now + (a ? "&crumb=" + encodeURIComponent(a.crumb) : ""), a ? { "User-Agent": a.ua, Cookie: a.cookie } : null), get("https://query1.finance.yahoo.com/v8/finance/chart/" + e + "?range=2y&interval=1d")]);
    const q = finOf(f), d = chartOf(ch), o = old[s] || {}, r = {}; let sc = null, g = null;
    if (q) { r.q = q.q; r.n = q.qn; } else if (q === undefined) { nf++; if (o.q != null) { r.q = o.q; r.n = o.n; kept++; } }        // 못 받았으면 지난 점수를 그대로 둠 (재무는 분기에 한 번만 바뀜)
    if (d) { px[s] = d.c[d.c.length - 1]; try { sc = scoreOf(s, d); } catch (x) {} g = w40(d.t, d.c); if (sc === 4 && !NO.has(s)) { const p = nNow(d); if (p != null) r.p = p; } }
    if (sc != null) { r.z = sc; ns++; } if (g != null) r.g = Math.round(g * 100); if (r.q != null) nq++;
    if (Object.keys(r).length) m[s] = r; } }));
  console.log("종목", U.length, "실적 점수", nq, "(재무 못 받음", nf + ", 지난 값 사용", kept + ") 매수 점수", ns, "로그인", !!a);
  if (nq < U.length * 0.3 || ns < U.length * 0.6) { console.log("너무 적게 받아서 저장 안 함"); process.exit(1); }
  try {                                                              // ETF 실적 점수 = 담은 종목 평균 (여기서 실패해도 종목 점수는 그대로 저장)
    let wt = null; try { wt = JSON.parse(fs.readFileSync("sd/w.json", "utf8")).d; } catch (e) {} const us = [], out = {}; Object.keys(G).forEach((k) => { if (/ETF|금·채권/.test(k)) us.push(...G[k]); });
    const fin = async (s) => { const e = encodeURIComponent(s), q = finOf(await get("https://query1.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/" + e + "?type=" + types + "&period1=" + (now - 800 * 86400) + "&period2=" + now + (a ? "&crumb=" + encodeURIComponent(a.crumb) : ""), a ? { "User-Agent": a.ua, Cookie: a.cookie } : null)); return q ? q.q : null; };
    await require("./q_etf").run({ m, old, px, us: [...new Set(us)], kr: vm.runInContext("KR_ETFS", ctx), get, a, fin, out, names, wt });
    Object.keys(out).forEach((s) => { m[s] = Object.assign(m[s] || {}, out[s]); });
  } catch (e) { console.log("ETF 점수 실패", e.message); Object.keys(old).forEach((s) => { if (old[s].e) m[s] = Object.assign(m[s] || {}, { q: old[s].q, n: old[s].n, e: 1 }); }); }
  if (!Object.keys(names).length) try { Object.assign(names, JSON.parse(fs.readFileSync(OLD, "utf8")).nm || {}); } catch (e) {}
  const at = new Intl.DateTimeFormat("sv-SE", { timeZone: "Asia/Seoul", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit" }).format(new Date());
  fs.mkdirSync("sd", { recursive: true }); fs.writeFileSync("sd/q.json", JSON.stringify({ at, ts: Date.now(), m, nm: names }));
  const pick = Object.keys(m).filter((s) => m[s].q >= 70 && m[s].z === 4 && m[s].g < 60); console.log("테두리 기준(실적 70↑·매수 4/4·40주선 +60% 미만)", pick.length, pick.slice(0, 30).join(" "));
  const np = Object.keys(m).filter((s) => m[s].p != null); console.log("눌렸다 다시 오르는 중(매수 4/4, 보안·ETF 뺌)", np.length, np.map((s) => s + ":" + m[s].p + "일").join(" "));
})();
