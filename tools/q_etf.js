// ETF 실적 점수 = 많이 담은 종목(최대 10개)의 실적 점수를 비중대로 평균. 깃허브 러너에서만 돎 (구글 호출 0)
//  미국 ETF: 야후 구성종목·비중 / 한국 ETF: 네이버 구성종목(해외 주식은 비중이 비어 있어 주식 수 × 주가로 계산)
//  구성종목을 못 구하면(합성 등) 같은 지수를 따라가는 미국 ETF 점수를 씀. 채권·금리·금·레버리지는 점수 없음
const SKIP_US = /^(TLT|IEF|HYG|BND|AGG|LQD|SHY|TIP|BKLN|EMB|MUB|IBND|PFF|GLD|SLV|USO|UNG|DBC|DBA|CPER|PPLT|PALL|UUP|FXE|FXY|BITO|IBIT|FBTC|ETHA)$/;
const SKIP_KR = /채권|국채|미국채|금리|머니마켓|통안|회사채|금융채|국고채|금현물|SOFR|레버리지|인버스|2X/;
const LIKE = [[/S&P500에너지/, "XLE"], [/S&P500산업재/, "XLI"], [/S&P500금융/, "XLF"], [/S&P500헬스케어/, "XLV"], [/S&P500테크놀로지/, "XLK"], [/S&P500동일가중/, "RSP"], [/S&P500배당귀족/, "NOBL"], [/배당다우존스/, "SCHD"], [/다우존스30/, "DIA"], [/필라델피아반도체/, "SOXX"], [/나스닥바이오/, "IBB"], [/나스닥100/, "QQQ"], [/미국S&P500(\(|$|데일리|타겟|변동성)|미국500(데일리|타겟)/, "SPY"]];
const US_EX = /^(NMS|NYQ|NGM|NCM|ASE|PCX|BTS|NAS|NYS)$/, CASH = /현금|예금|예수|CASH|KRW|USD|FUT|선물|스왑|SWAP/i;
const DROP = new Set("INC INCORPORATED SHARES SHR EQUITY NY CORP CORPORATION CO COMPANY LTD LIMITED PLC CLASS CL A B C ADR ADS SP SPON SPONSORED THE HOLDINGS HOLDING HLDGS HLDG GROUP COM NV SA AG SE ORD SHS REG NEW DE".split(" "));
const ALT = { INTL: "INTERNATIONAL", TECH: "TECHNOLOGY", TECHNOLOGIES: "TECHNOLOGY", SVCS: "SERVICES", SYS: "SYSTEMS", MFG: "MANUFACTURING", COS: "COMPANIES", LABS: "LABORATORIES", FINL: "FINANCIAL" };
const raw = (s) => String(s || "").toUpperCase().replace(/&AMP;/g, "&").replace(/_/g, " ").replace(/\([^)]*\)/g, " ").replace(/\.COM\b/g, "").replace(/['’.]/g, "").replace(/[^A-Z0-9&]+/g, " ").trim().split(" ").filter((w) => w && !DROP.has(w)).join(" ");      // 검색어용: 단어를 바꾸지 않음
// 운용사가 특이하게 적는 큰 종목 (검색으로 잘 안 나옴)
const ALIAS = [[/^VISA INC/, "V"], [/^P ?G ?& ?E CORP/, "PCG"], [/^SCHWAB ?\(CHARLES/, "SCHW"], [/^MERCK ?& ?CO/, "MRK"], [/^KKR ?& ?CO/, "KKR"], [/^RAYTHEON TECH/, "RTX"], [/^(GENERAL|GE) AEROSPACE|^GENERAL ELECTRIC/, "GE"], [/^AMAZON/, "AMZN"], [/^ASML HOLD.*(NY|ADR)/, "ASML"], [/^BERKSHIRE HATH?A?WAY.*B/, "BRK-B"], [/^PALANTIR/, "PLTR"], [/^UBER TECH/, "UBER"], [/^NASDAQ INC/, "NDAQ"], [/^DELL TECH/, "DELL"], [/^AT ?(&|AND) ?T/, "T"], [/^DEERE/, "DE"], [/^KLA[- ]TENCOR/, "KLAC"], [/^HCA HOLD/, "HCA"], [/^ALLEGHENY TECH/, "ATI"], [/^SMC CORP$/, "6273.T"], [/^FUJI CORP\/AICHI/, "6134.T"], [/^SEMICONDUCTOR MANUFACTURI.*H$/, "0981.HK"], [/^MCCORMICK/, "MKC"], [/^DOMINION (RES|ENE)/, "D"], [/^JOHNSON CONTROLS/, "JCI"], [/^ISHARES CORE S&P 500/, "IVV"], [/SPDR.*S&P 500 ETF/, "SPY"], [/^VANGUARD S&P 500 ETF/, "VOO"], [/^SCHWAB US DVD/, "SCHD"], [/^(BIDU|BAIDU.*ADR)/, "BIDU"], [/^WAL[-_ ]?MART/, "WMT"], [/^MASTERCARD/, "MA"], [/^TEXAS INSTR/, "TXN"], [/^UNITEDHEALTH/, "UNH"], [/^EXXON/, "XOM"], [/^QUALCOMM/, "QCOM"], [/^ALPHABET.*(CL|CLASS) ?A$/, "GOOGL"], [/^ALPHABET.*(CL|CLASS) ?C$/, "GOOG"]];
const EU = /\.(VI|MU|SG|DU|F|BE|HM|HA|XD|NE|MX|BA|SA|L)$/;                    // 미국 회사가 유럽·남미 거래소 티커로 잡히는 경우
const words = (s) => String(s || "").toUpperCase().replace(/&AMP;/g, "&").replace(/\.COM\b/g, "").replace(/['’.]/g, "").replace(/[^A-Z0-9]+/g, " ").trim().split(" ").map((w) => ALT[w] || w).filter((w) => w && !DROP.has(w));
function same(a, b) {                                              // 같은 회사 이름인지: 짧은 쪽 단어가 앞에서부터 모두 맞아야 함 (잘린 이름은 4글자 이상 앞부분 일치)
  const x = words(a), y = words(b), n = Math.min(x.length, y.length, 3); if (!n) return false;
  for (let i = 0; i < n; i++) { const p = x[i], q = y[i]; if (p !== q && !(Math.min(p.length, q.length) >= 4 && (p.startsWith(q) || q.startsWith(p)))) return false; }
  return x.length === y.length || n >= 2 || x[0].length >= 5;
}
function avg(L) {                                                  // L: [{s, w(비중·없으면 null), q}] → 점수 받은 종목이 3개 이상이고 비중(모르면 개수)의 절반 이상일 때만
  const ok = L.filter((x) => x.q != null && x.w > 0); if (ok.length < 3) return null;
  const known = L.filter((x) => x.w > 0), tw = known.reduce((a, x) => a + x.w, 0), sw = ok.reduce((a, x) => a + x.w, 0);
  if (sw < tw * 0.5 || ok.length < L.length * 0.5) return null;
  ok.sort((a, b) => b.w - a.w);
  return { q: Math.round(ok.reduce((a, x) => a + x.q * x.w, 0) / sw), n: "많이 담은 종목 " + ok.length + "개 평균 · " + ok.slice(0, 4).map((x) => x.s + " " + x.q).join(" · "), e: 1 };
}
function finder(get, nm) { nm = nm || {};                              // 회사 이름 → 야후 티커
  const find = (name) => { if (!(name in nm)) nm[name] = (async () => { const up = String(name).replace(/&amp;/gi, "&").toUpperCase().trim(), al = ALIAS.find((x) => x[0].test(up)); if (al) return al[1]; const w = words(name), rw = raw(name).split(" "); if (!w.length) return null;
    let sec = null; for (const q of [...new Set([rw.join(" "), rw.slice(0, 2).join(" "), rw[0].length >= 5 ? rw[0] : ""])].filter(Boolean)) { const j = await get("https://query1.finance.yahoo.com/v1/finance/search?quotesCount=8&newsCount=0&q=" + encodeURIComponent(q)), L = ((j && j.quotes) || []).filter((x) => /^(EQUITY|ETF)$/.test(x.quoteType) && (same(name, x.longname) || same(name, x.shortname))), ex = L.filter((x) => words(x.longname).join(" ") === w.join(" ") || words(x.shortname).join(" ") === w.join(" ")), B = ex.length ? ex : L, g = B.find((x) => US_EX.test(x.exchange)) || L.find((x) => US_EX.test(x.exchange)) || B[0]; if (g) { if (!EU.test(g.symbol)) return g.symbol; sec = sec || g.symbol; } } return sec; })().catch(() => null); return nm[name]; };
  return find; }
async function pool(A, k, f) { let i = 0; await Promise.all(Array.from({ length: k }, async () => { while (i < A.length) { const x = A[i++]; try { await f(x); } catch (e) {} } })); }
// h: {m, old, px(종목별 마지막 종가 USD), us(미국 ETF 목록), kr([코드, 이름]), get, a(야후 로그인), fin(심볼→점수|null)}
async function run(h) {
  const { m, old, px, get, a } = h, hd = a ? { "User-Agent": a.ua, Cookie: a.cookie } : null, qs = {}, fx = { USD: 1 }, nm = {}, pr = Object.assign({}, px), log = [];
  const qOf = (s) => { if (m[s] && m[s].q != null) return m[s].q; if (!(s in qs)) qs[s] = h.fin(s).catch(() => null); return qs[s]; };
  const rate = (c) => { if (!(c in fx)) fx[c] = get("https://query1.finance.yahoo.com/v8/finance/chart/" + c + "=X?range=5d&interval=1d").then((j) => 1 / j.chart.result[0].meta.regularMarketPrice).catch(() => null); return fx[c]; };
  const price = (s) => { if (!(s in pr)) pr[s] = (async () => { const j = await get("https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(s) + "?range=5d&interval=1d"), t = j && j.chart && j.chart.result && j.chart.result[0] && j.chart.result[0].meta; if (!t || !(t.regularMarketPrice > 0)) return null; const p = t.currency === "GBp", r = await rate(p ? "GBP" : t.currency); return r ? t.regularMarketPrice * r / (p ? 100 : 1) : null; })().catch(() => null); return pr[s]; };
  const find = finder(get, nm);
  let nu = 0, nk = 0, like = 0, keep = 0; const none = [];
  await pool(h.us.filter((s) => !SKIP_US.test(s) && !(m[s] && m[s].q != null)), 4, async (s) => {
    const j = a && await get("https://query2.finance.yahoo.com/v10/finance/quoteSummary/" + encodeURIComponent(s) + "?modules=topHoldings&crumb=" + encodeURIComponent(a.crumb), hd), r = j && j.quoteSummary && j.quoteSummary.result && j.quoteSummary.result[0], H = ((r && r.topHoldings && r.topHoldings.holdings) || []).filter((x) => x.symbol && x.holdingPercent && x.holdingPercent.raw > 0);
    const L = []; for (const x of H) L.push({ s: x.symbol, w: x.holdingPercent.raw, q: await qOf(x.symbol) });
    const v = avg(L); if (v) { h.out[s] = v; nu++; } else if (old[s] && old[s].e && !H.length) { h.out[s] = { q: old[s].q, n: old[s].n, e: 1 }; keep++; } else none.push(s); });
  const like2 = (n) => { const f = LIKE.find((x) => x[0].test(n)), u = f && h.out[f[1]]; return u ? { q: u.q, n: "같은 지수 미국 ETF " + f[1] + " 점수", e: 1 } : null; };
  await pool(h.kr.filter((e) => !SKIP_KR.test(e[1])), 4, async (e) => {
    const k = e[0] + ".KS", j = await get("https://m.stock.naver.com/api/stock/" + e[0] + "/etfAnalysis"), W = h.wt && h.wt[e[0]], T = W ? [] : ((j && j.etfTop10MajorConstituentAssets) || []).filter((x) => x.itemName && !CASH.test(x.itemName)), L = [];
    if (W) for (const x of W.t) { if (h.names) h.names[x[0]] = x[1]; L.push({ s: /\.K[SQ]$/.test(x[1]) ? x[0] : x[1], w: x[2], w0: x[2], q: h.out[x[1]] ? h.out[x[1]].q : await qOf(x[1]) }); }     // 비중 파일(tools/w_run.js)이 있으면 진짜 비중 상위 10개로
    for (const x of T) {
      const w0 = parseFloat(x.etfWeight), code = String(x.itemCode || ""); let s = null;
      if (/^[0-9A-Z]{6}$/.test(code)) { s = code + ".KS"; if (await price(s) == null) s = code + ".KQ"; } else s = await find(x.itemName);
      if (!s) { L.push({ s: x.itemName, w: w0 > 0 ? w0 : null, q: null }); log.push(x.itemName); continue; }
      if (h.names) h.names[x.itemName] = s;
      const p = await price(s), c = parseFloat(String(x.stockCount || "").replace(/,/g, ""));
      const u = h.out[s] ? h.out[s].q : await qOf(s);
      L.push({ s: /\.K[SQ]$/.test(s) ? x.itemName : s, w: p > 0 && c > 0 ? p * c : null, w0: w0 > 0 ? w0 : null, q: u });
    }
    if (L.length && L.every((x) => x.w0 || (x.w0 === undefined && x.w))) L.forEach((x) => { if (x.w0) x.w = x.w0; });      // 비중이 다 있으면 그 비중을 그대로 씀
    const v = avg(L) || like2(e[1]); if (v) { h.out[k] = v; if (/^같은/.test(v.n)) like++; else nk++; } else if (old[k] && old[k].e && !T.length && !W) { h.out[k] = { q: old[k].q, n: old[k].n, e: 1 }; keep++; } else none.push(e[1]); });
  console.log("ETF 점수: 미국", nu, "· 한국 구성종목 평균", nk, "· 같은 지수 미국 ETF 점수", like, "· 지난 값", keep, "· 점수 없음", none.length);
  console.log("  점수 없음:", none.join(" / ")); console.log("  이름을 못 찾은 종목:", [...new Set(log)].slice(0, 80).join(" / "));
  console.log("  이름→종목:", (await Promise.all(Object.keys(nm).map(async (x) => x + "=" + (await nm[x])))).filter((x) => !/=null$/.test(x)).slice(0, 400).join(" | "));
  Object.keys(h.out).forEach((s) => console.log("  " + s, h.out[s].q, h.out[s].n));
}
module.exports = { run, finder, EU, same, avg, words, LIKE, SKIP_KR };
