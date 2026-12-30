// 한국 상장 ETF의 구성종목 비중(w.json)을 깃허브가 계산: 전체 구성종목의 주식 수 × 주가 ÷ ETF 한 묶음(설정 단위) 금액. 네이버는 해외 종목 비중을 비워서 줌 (구글 호출 0)
//  금액이 앞뒤가 맞을 때만 저장(구한 종목 합계가 묶음 금액의 75~104%). 국내 종목만 담은 ETF는 네이버 비중이 있어서 안 만듦
const { vm, ctx, UA, fs } = require("./gas_harness"), { finder, SKIP_KR, EU } = require("./q_etf");
const OLDNM = process.argv[2], OLDW = process.argv[3], T0 = Date.now(), sleep = (ms) => new Promise((z) => setTimeout(z, ms));
const rd = (f) => { try { return JSON.parse(fs.readFileSync(f, "utf8")); } catch (e) { return {}; } };
async function get(u, h, txt) { for (let t = 0; t < 3; t++) { try { const r = await fetch(u, { headers: Object.assign({ "User-Agent": UA }, h || {}), signal: AbortSignal.timeout(20000) }); if (r.ok) return txt ? await r.text() : await r.json(); if (/^40[0134]$/.test(r.status)) return null; } catch (e) {} await sleep(1500 * (t + 1)); } return null; }
async function pool(A, k, f) { let i = 0; await Promise.all(Array.from({ length: k }, async () => { while (i < A.length) { const x = A[i++]; try { await f(x); } catch (e) {} } })); }
const NOT = /현금|예금|예수|선물|스왑|SWAP|TRS|FUT|옵션|KOFR|\bCASH\b|\b(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC) ?20\d\d\b|E-?MINI|\b[CP] ?\d{3,}/i;
const UNIT = [10000, 20000, 50000, 100000, 200000, 500000, 1000000];
(async () => {
  const seen = {}, E = vm.runInContext("KR_ETFS", ctx).filter((e) => !SKIP_KR.test(e[1]) && !seen[e[0]] && (seen[e[0]] = 1)), S = rd(OLDNM), nm = S.nm || {}, bad = S.v === 3 ? S.bad || {} : {}, day = Math.floor(T0 / 864e5), cu = {}, find = finder(get);
  Object.keys(nm).forEach((x) => { if (/\.(VI|MU|SG|DU)$/.test(nm[x])) delete nm[x]; });
  try { const K = JSON.parse(fs.readFileSync("data/krnames.json", "utf8")); (Array.isArray(K) ? K : Object.entries(K.n || K)).forEach((x) => { if (/^[0-9A-Z]{6}(\.K[SQ])?$/.test(x[0]) && typeof x[1] === "string") nm[x[1]] = nm[x[1]] || (x[0].length > 6 ? x[0] : x[0] + ".KS"); }); } catch (e) {}
  E.forEach((e) => { nm[e[1]] = nm[e[1]] || e[0] + ".KS"; });
  await pool(E, 4, async (e) => { const h = await get("https://navercomp.wisereport.co.kr/v2/ETF/index.aspx?cmp_cd=" + e[0], null, true), g = h && h.match(/CU_data = (\{.*?\});/s), L = g ? JSON.parse(g[1]).grid_data : [];
    if (!L.length || L.filter((x) => x.ETF_WEIGHT != null).length > L.length * 0.7) return;
    const j = await get("https://m.stock.naver.com/api/stock/" + e[0] + "/etfAnalysis"); if (!j || !(j.nav > 0)) return; (j.etfTop10MajorConstituentAssets || []).forEach((x) => { if (/^\d{6}$/.test(x.itemCode || "")) nm[x.itemName] = nm[x.itemName] || x.itemCode + ".KS"; });
    cu[e[0]] = { n: e[1], nav: Number(j.nav), L: L.filter((x) => x.AGMT_STK_CNT > 0 && x.STK_NM_KOR && !NOT.test(x.STK_NM_KOR)) }; });
  const N = [...new Set(Object.values(cu).flatMap((x) => x.L.map((y) => y.STK_NM_KOR)))], todo = N.filter((x) => !nm[x] && !(bad[x] > day - 7)); let late = 0;
  await pool(todo, 6, async (x) => { if (Date.now() - T0 > 9 * 60000) { late++; return; } const s = await find(x); if (s) { nm[x] = s; delete bad[x]; } else bad[x] = day; });
  N.forEach((x) => { if (/^ALPHABET/i.test(x)) { if (/(CL|CLASS) ?A$/i.test(x)) nm[x] = "GOOGL"; else if (/(CL|CLASS) ?C$/i.test(x)) nm[x] = "GOOG"; } });
  console.log("ETF", E.length, "계산 대상", Object.keys(cu).length, "종목 이름", N.length, "새로 찾음", todo.length, "시간 부족", late, "못 찾음", N.filter((x) => !nm[x]).length, Math.round((Date.now() - T0) / 1000) + "초");
  let a = null; try { a = vm.runInContext("_yhAuth(true)", ctx); } catch (e) {} if (!a) { console.log("야후 로그인 실패"); process.exit(1); }
  const px = {}, cur = {}, quote = async (A) => { const j = await get("https://query2.finance.yahoo.com/v7/finance/quote?fields=regularMarketPrice,currency&symbols=" + encodeURIComponent(A.join(",")) + "&crumb=" + encodeURIComponent(a.crumb), { "User-Agent": a.ua, Cookie: a.cookie }); ((j && j.quoteResponse && j.quoteResponse.result) || []).forEach((q) => { if (q.regularMarketPrice > 0) { px[q.symbol] = q.regularMarketPrice; cur[q.symbol] = q.currency; } }); };
  const chunk = (A) => { const o = []; for (let i = 0; i < A.length; i += 100) o.push(A.slice(i, i + 100)); return o; };
  await pool(chunk([...new Set(N.map((x) => nm[x]).filter(Boolean))]), 3, quote);
  const kq = N.filter((x) => /\.KS$/.test(nm[x] || "") && !px[nm[x]]); if (kq.length) { await quote(kq.map((x) => nm[x].replace(".KS", ".KQ"))); kq.forEach((x) => { const s = nm[x].replace(".KS", ".KQ"); if (px[s]) nm[x] = s; }); }
  const base = (c) => (c === "GBp" ? ["GBP", 100] : c === "ILA" ? ["ILS", 100] : c === "ZAc" ? ["ZAR", 100] : [c, 1]), C = [...new Set(Object.values(cur).map((c) => base(c)[0]))].filter((c) => c && c !== "KRW");
  await quote(C.map((c) => c + "KRW=X")); const won = (s) => { if (!px[s]) return null; const b = base(cur[s]), r = b[0] === "KRW" ? 1 : px[b[0] + "KRW=X"]; return r ? px[s] * r / b[1] : null; };
  const d = {}, no = [];
  for (const k in cu) { const x = cu[k], R = x.L.map((y) => ({ n: y.STK_NM_KOR, s: nm[y.STK_NM_KOR] || null, v: (won(nm[y.STK_NM_KOR]) || 0) * y.AGMT_STK_CNT })), sum = R.reduce((p, y) => p + y.v, 0), u = UNIT.find((z) => sum / (x.nav * z) >= 0.75 && sum / (x.nav * z) <= 1.04);
    if (!u) { no.push(x.n + " " + (sum / x.nav / 1e4).toFixed(2)); continue; } const tot = x.nav * u;
    d[k] = { c: Math.round(sum / tot * 100), t: R.filter((y) => y.v > 0).sort((p, q) => q.v - p.v).slice(0, 10).map((y) => [y.n, y.s, Math.round(y.v / tot * 1000) / 10]) };
    console.log("  " + k, x.n, "합계", (sum / tot * 100).toFixed(1) + "% 단위", u, "| 못 구함", R.filter((y) => !y.v).map((y) => y.n).slice(0, 6).join(", ") || "없음", "|", d[k].t.map((y) => y[1] + " " + y[2]).join(" · ")); }
  console.log("비중 저장", Object.keys(d).length, "· 앞뒤가 안 맞아 뺌", no.length, no.join(" / "));
  const old = rd(OLDW); if (Object.keys(d).length < 0.7 * Object.keys(old.d || {}).length || !Object.keys(d).length) { console.log("너무 적어서 지난 파일 유지"); process.exit(1); }
  const at = new Intl.DateTimeFormat("en-US", { timeZone: "Asia/Seoul", month: "2-digit", day: "2-digit" }).format(new Date()), keep = new Set(N), ok = (o) => Object.fromEntries(Object.entries(o).filter((x) => keep.has(x[0])));
  fs.mkdirSync("sd", { recursive: true }); fs.writeFileSync("sd/w.json", JSON.stringify({ at, d })); fs.writeFileSync("sd/nm.json", JSON.stringify({ v: 3, nm: ok(nm), bad: ok(bad), no }));
})();
