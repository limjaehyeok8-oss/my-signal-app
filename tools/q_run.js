// 추천 카드용 점수 파일(q.json)을 깃허브가 미리 계산: 실적 점수(gs/Quality.gs _qScore) + 지금 매수 점수 0~4(gs/BbAlert.gs _safeZone) + 40주선 대비 위치. 서버 코드를 그대로 불러 씀 (구글 호출 0)
const { vm, ctx, UA, fs } = require("./gas_harness");
const sleep = (ms) => new Promise((z) => setTimeout(z, ms)), OLD = process.argv[2];
async function get(u, h) { for (let t = 0; t < 3; t++) { try { const r = await fetch(u, { headers: Object.assign({ "User-Agent": UA }, h || {}), signal: AbortSignal.timeout(25000) }); if (r.ok) return await r.json(); if (r.status === 404) return null; if (r.status === 401 || r.status === 403) return null; } catch (e) {} await sleep(1500 * (t + 1)); } return null; }
function w40(t, c) { const w = []; let k0 = null; t.forEach((x, i) => { const k = Math.floor((x / 86400 + 3) / 7); if (k !== k0) { w.push(c[i]); k0 = k; } else w[w.length - 1] = c[i]; }); if (w.length < 40) return null; return c[c.length - 1] / (w.slice(-40).reduce((a, b) => a + b, 0) / 40) - 1; }
function chartOf(j) { const r = j && j.chart && j.chart.result && j.chart.result[0]; if (!r || !r.timestamp) return null; const q = r.indicators.quote[0].close, t = [], c = []; r.timestamp.forEach((x, i) => { if (q[i] != null) { t.push(x); c.push(q[i]); } }); return c.length ? { t, c } : null; }
function scoreOf(sym, d) { ctx.__z = { out: {}, sym, t: d.t, c: d.c }; vm.runInContext("_safeZone(__z.out, __z.sym, __z.t, __z.c, __z.c.length - 1)", ctx); const s = ctx.__z.out.zs; return s && s.length ? s[s.length - 1] : null; }
function finOf(j) { ctx.__f = j && j.timeseries && j.timeseries.result; if (!ctx.__f || !ctx.__f.length) return undefined; try { return vm.runInContext("_qScore(__f)", ctx); } catch (e) { return undefined; } }
module.exports = { w40, chartOf, scoreOf, finOf };
if (require.main === module) (async () => {
  const U = vm.runInContext("pickUniverse()", ctx).filter((s) => /^[A-Z][A-Z0-9.\-]*$/.test(s) && !/\.(KS|KQ)$|-USD$/.test(s));
  let old = {}; try { old = JSON.parse(fs.readFileSync(OLD, "utf8")).m || {}; } catch (e) {}
  let a = null; try { a = vm.runInContext("_yhAuth(true)", ctx); } catch (e) {}
  const now = Math.floor(Date.now() / 1000), types = vm.runInContext("Q_TYPES", ctx).map((t) => "quarterly" + t).join(","), m = {}; let i = 0, nf = 0, kept = 0, nq = 0, ns = 0;
  await Promise.all(Array.from({ length: 6 }, async () => { while (i < U.length) { const s = U[i++], e = encodeURIComponent(s);
    const [f, ch] = await Promise.all([get("https://query1.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/" + e + "?type=" + types + "&period1=" + (now - 800 * 86400) + "&period2=" + now + (a ? "&crumb=" + encodeURIComponent(a.crumb) : ""), a ? { "User-Agent": a.ua, Cookie: a.cookie } : null), get("https://query1.finance.yahoo.com/v8/finance/chart/" + e + "?range=2y&interval=1d")]);
    const q = finOf(f), d = chartOf(ch), o = old[s] || {}, r = {}; let sc = null, g = null;
    if (q) { r.q = q.q; r.n = q.qn; } else if (q === undefined) { nf++; if (o.q != null) { r.q = o.q; r.n = o.n; kept++; } }        // 못 받았으면 지난 점수를 그대로 둠 (재무는 분기에 한 번만 바뀜)
    if (d) { try { sc = scoreOf(s, d); } catch (x) {} g = w40(d.t, d.c); }
    if (sc != null) { r.z = sc; ns++; } if (g != null) r.g = Math.round(g * 100); if (r.q != null) nq++;
    if (Object.keys(r).length) m[s] = r; } }));
  console.log("종목", U.length, "실적 점수", nq, "(재무 못 받음", nf + ", 지난 값 사용", kept + ") 매수 점수", ns, "로그인", !!a);
  if (nq < U.length * 0.3 || ns < U.length * 0.6) { console.log("너무 적게 받아서 저장 안 함"); process.exit(1); }
  const at = new Intl.DateTimeFormat("sv-SE", { timeZone: "Asia/Seoul", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit" }).format(new Date());
  fs.mkdirSync("sd", { recursive: true }); fs.writeFileSync("sd/q.json", JSON.stringify({ at, ts: Date.now(), m }));
  const pick = Object.keys(m).filter((s) => m[s].q >= 70 && m[s].z === 4 && m[s].g < 60); console.log("테두리 기준(실적 70↑·매수 4/4·40주선 +60% 미만)", pick.length, pick.slice(0, 30).join(" "));
})();
