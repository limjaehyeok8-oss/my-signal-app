// ===== Market.gs : 🌡️ 시장 점수 + PPI(물가) + 🪙 코인 시세 =====
// 시장 점수 = 주식에 영향을 주는 8가지를 각각 0~100점으로 매겨 평균낸 값.
// 각 점수는 "지난 5년 중 지금이 몇 번째로 좋은가(백분위)"라서 50점이 평균적인 시장이에요.

function _mkParse(resp) {
  try {
    if (resp.getResponseCode() !== 200) return null;
    var r = JSON.parse(resp.getContentText()).chart.result[0], q = r.indicators.quote[0], ts = r.timestamp;
    var out = {c: [], o: [], h: [], l: [], t: [], price: (r.meta && r.meta.regularMarketPrice) || null, off: (r.meta && r.meta.gmtoffset) || 0};
    for (var i = 0; i < ts.length; i++) {
      if (q.close[i] == null) continue;
      out.c.push(q.close[i]); out.t.push(ts[i]);
      out.o.push(q.open[i] == null ? q.close[i] : q.open[i]);
      out.h.push(q.high[i] == null ? q.close[i] : q.high[i]);
      out.l.push(q.low[i] == null ? q.close[i] : q.low[i]);
    }
    return out.c.length ? out : null;
  } catch (e) { return null; }
}
// 값 v가 배열 안에서 몇 %보다 큰지 (0~100)
function _mkPct(arr, v) {
  var n = 0, k = 0;
  arr.forEach(function (x) { if (x == null || isNaN(x)) return; n++; if (x < v) k++; });
  return n ? k / n * 100 : 50;
}
function _mkSma(c, i, p) { if (i < p - 1) return null; var s = 0; for (var k = i - p + 1; k <= i; k++) s += c[k]; return s / p; }
// 두 시세를 날짜(일) 기준으로 맞춰 비율 배열을 만듦
function _mkRatio(a, b) {
  var m = {}, out = [];
  b.t.forEach(function (t, i) { m[Math.floor(t / 86400)] = b.c[i]; });
  a.t.forEach(function (t, i) { var v = m[Math.floor(t / 86400)]; if (v) out.push(a.c[i] / v); });
  return out;
}
function _mkFred(resp) {                                  // FRED CSV → [{d: "yyyy-MM-dd", v: 숫자}]
  try {
    if (resp.getResponseCode() !== 200) return null;
    var out = [];
    resp.getContentText().split("\n").slice(1).forEach(function (ln) {
      var p = ln.trim().split(","), v = Number(p[1]);
      if (p.length >= 2 && p[1] !== "." && String(p[1]).trim() !== "" && !isNaN(v) && v !== 0) out.push({d: p[0], v: v});
    });
    return out.length > 24 ? out : null;
  } catch (e) { return null; }
}
function _mkYoY(s) {                                      // 1년 전 같은 달과 비교 (빠진 달이 있어도 달이 밀리지 않게 날짜로 찾음)
  var by = {}, out = []; s.forEach(function (x) { by[x.d.slice(0, 7)] = x.v; });
  s.forEach(function (x) { var y = Number(x.d.slice(0, 4)) - 1, k = y + x.d.slice(4, 7), b = by[k]; if (b) out.push((x.v / b - 1) * 100); });
  return out;
}

function marketData() {
  var cache = CacheService.getScriptCache(), hit = cache.get("mkt_v4");
  if (hit) { try { return JSON.parse(hit); } catch (e) {} }
  var syms = ["SPY", "^VIX", "^TNX", "^IRX", "HYG", "IEF", "DX-Y.NYB", "RSP"];
  var reqs = syms.map(function (s) { return {url: "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(s) + "?range=5y&interval=1d", muteHttpExceptions: true}; });
  ["PPIFIS", "CPIAUCSL", "PAYEMS", "UNRATE", "CPILFESL", "RSAFS", "UMCSENT", "ICSA", "INDPRO", "FEDTARMD", "FEDTARRH", "FEDTARRL", "FEDTARMDLR", "FEDFUNDS"].forEach(function (id) { reqs.push({url: "https://fred.stlouisfed.org/graph/fredgraph.csv?id=" + id + "&cosd=2010-01-01", muteHttpExceptions: true}); });
  var resps;
  try { resps = _UFA(reqs); } catch (e) { return {ok: false, msg: "시장 데이터를 불러오지 못했어요"}; }
  var D = {};
  syms.forEach(function (s, i) { D[s] = _mkParse(resps[i]); });
  var ppi = _mkFred(resps[syms.length]), cpi = _mkFred(resps[syms.length + 1]);
  var FR = {}; ["PAYEMS", "UNRATE", "CPILFESL", "RSAFS", "UMCSENT", "ICSA", "INDPRO", "FEDTARMD", "FEDTARRH", "FEDTARRL", "FEDTARMDLR", "FEDFUNDS"].forEach(function (id, k) { FR[id] = _mkFred(resps[syms.length + 2 + k]); });
  var items = [], L = function (a) { return a[a.length - 1]; };
  var add = function (name, score, val, good, tip) { items.push({name: name, score: Math.round(Math.max(0, Math.min(100, score))), val: val, good: good, tip: tip}); };
  var chg = function (c, back) { var out = []; for (var i = back; i < c.length; i++) out.push(c[i] - c[i - back]); return out; };
  var chgPct = function (c, back) { var out = []; for (var i = back; i < c.length; i++) out.push((c[i] / c[i - back] - 1) * 100); return out; };

  if (D.SPY) {
    var c = D.SPY.c, x = [];
    for (var i = 199; i < c.length; i++) x.push((c[i] / _mkSma(c, i, 200) - 1) * 100);
    add("📈 주가 추세", _mkPct(x, L(x)), "S&P500이 200일선보다 " + (L(x) >= 0 ? "+" : "") + L(x).toFixed(1) + "%", "높을수록 좋음", "지수가 장기 평균선(200일) 위에 있으면 상승 흐름이에요.");
  }
  if (D["^VIX"]) {
    var v = D["^VIX"].c;
    add("😨 변동성(VIX)", 100 - _mkPct(v, L(v)), "VIX " + L(v).toFixed(1), "낮을수록 좋음", "시장이 얼마나 불안해하는지예요. 보통 20 아래면 평온, 30 위면 공포예요.");
  }
  if (D["^TNX"]) {
    var t = D["^TNX"].c, tc = chg(t, 63);
    add("🏦 금리(미 10년 국채)", 100 - _mkPct(tc, L(tc)), L(t).toFixed(2) + "% (3달 전보다 " + (L(tc) >= 0 ? "+" : "") + L(tc).toFixed(2) + ")", "내려갈수록 좋음", "금리가 오르면 주식(특히 성장주) 값이 눌리고, 내리면 숨통이 트여요.");
  }
  if (D["^TNX"] && D["^IRX"]) {
    var a = D["^TNX"], b = D["^IRX"], m = {}, diff = [];
    b.t.forEach(function (tt, i) { m[Math.floor(tt / 86400)] = b.c[i]; });
    a.t.forEach(function (tt, i) { var bv = m[Math.floor(tt / 86400)]; if (bv != null) diff.push(a.c[i] - bv); });
    if (diff.length) add("📐 장단기 금리차", _mkPct(diff, L(diff)), "10년 − 3개월 = " + (L(diff) >= 0 ? "+" : "") + L(diff).toFixed(2) + "%p", "플러스일수록 좋음", "장기 금리가 단기보다 낮으면(마이너스) 경기 침체 걱정 신호로 봐요.");
  }
  if (D.HYG && D.IEF) {
    var r = _mkRatio(D.HYG, D.IEF), rx = [];
    for (var j = 199; j < r.length; j++) rx.push((r[j] / _mkSma(r, j, 200) - 1) * 100);
    if (rx.length) add("💳 신용(하이일드 채권)", _mkPct(rx, L(rx)), "위험 채권이 국채보다 " + (L(rx) >= 0 ? "강함" : "약함") + " (" + (L(rx) >= 0 ? "+" : "") + L(rx).toFixed(1) + "%)", "강할수록 좋음", "투자자들이 위험한 회사채를 사고 있으면 돈이 겁먹지 않았다는 뜻이에요.");
  }
  if (D["DX-Y.NYB"]) {
    var dx = D["DX-Y.NYB"].c, dc = chgPct(dx, 63);
    add("💵 달러", 100 - _mkPct(dc, L(dc)), "달러지수 " + L(dx).toFixed(1) + " (3달 " + (L(dc) >= 0 ? "+" : "") + L(dc).toFixed(1) + "%)", "약해질수록 좋음", "달러가 빠르게 강해지면 보통 위험자산(주식·코인)에서 돈이 빠져요.");
  }
  if (D.RSP && D.SPY) {
    var br = _mkRatio(D.RSP, D.SPY), bc = chgPct(br, 63);
    if (bc.length) add("🧺 시장 폭", _mkPct(bc, L(bc)), "평범한 종목들이 지수보다 3달 " + (L(bc) >= 0 ? "+" : "") + L(bc).toFixed(1) + "%", "넓을수록 좋음", "몇몇 대형주만 오르는지, 여러 종목이 같이 오르는지예요. 같이 오를수록 건강해요.");
  }
  var ppiOut = null;
  if (ppi) {
    var py = _mkYoY(ppi), n = ppi.length, mom = (ppi[n - 1].v / ppi[n - 2].v - 1) * 100;
    var cy = cpi ? _mkYoY(cpi) : null;
    add("🏭 물가(PPI)", 100 - _mkPct(py, L(py)), "생산자물가 1년 전보다 " + (L(py) >= 0 ? "+" : "") + L(py).toFixed(1) + "%", "낮을수록 좋음", "물가가 높으면 금리를 못 내려서 주식에 부담이에요.");
    ppiOut = {month: ppi[n - 1].d.slice(0, 7), yoy: Number(L(py).toFixed(1)), prevYoy: Number(py[py.length - 2].toFixed(1)), mom: Number(mom.toFixed(1)),
              cpiMonth: cpi ? L(cpi).d.slice(0, 7) : "", cpiYoy: cy ? Number(L(cy).toFixed(1)) : null,
              avg5: Number((py.slice(-60).reduce(function (a, b) { return a + b; }, 0) / Math.min(60, py.length)).toFixed(1)), pct5: Math.round(100 * py.slice(-60).filter(function (x) { return x <= L(py); }).length / Math.min(60, py.length)),
              hist: py.slice(-24).map(function (x) { return Number(x.toFixed(1)); })};
  }
  // ----- 📊 경제지표 (고용·물가·소비 등) — 같은 방식으로 최근 5년과 비교한 점수 -----
  var eadd = function (name, score, val, good, tip) { add(name, score, val, good, tip); items[items.length - 1].g = "econ"; };
  var last5 = function (a, n) { return a.slice(-n); }, sg = function (v, d) { return (v >= 0 ? "+" : "") + v.toFixed(d); };
  try {
    if (FR.PAYEMS) { var pv = FR.PAYEMS.map(function (o) { return o.v; }), pd = []; for (var q = 1; q < pv.length; q++) pd.push(pv[q] - pv[q - 1]); var pw = last5(pd, 60);
      eadd("👷 고용 (일자리 증가)", _mkPct(pw, L(pd)), "한 달 새 " + sg(L(pd), 0) + "천 명 (전달 " + sg(pd[pd.length - 2], 0) + "천)", "많이 늘수록 좋음", "비농업 일자리가 얼마나 늘었는지예요. 15만 이상이면 견조, 5만 미만이면 약해요."); }
    if (FR.UNRATE) { var uv = FR.UNRATE.map(function (o) { return o.v; });
      eadd("🧑‍💼 실업률", 100 - _mkPct(last5(uv, 60), L(uv)), L(uv).toFixed(1) + "% (전달 " + uv[uv.length - 2].toFixed(1) + "%)", "낮을수록 좋음", "일자리가 있는 사람이 많을수록 좋아요. 오르는 중이면 경기 둔화 신호예요."); }
    if (cpi) { var cyy = _mkYoY(cpi);
      eadd("🛍️ 물가 (CPI)", 100 - _mkPct(last5(cyy, 60), L(cyy)), "소비자물가 1년 전보다 " + sg(L(cyy), 1) + "%", "낮을수록 좋음", "물가가 잡혀야 금리를 내릴 수 있어요."); }
    if (FR.CPILFESL) { var ccy = _mkYoY(FR.CPILFESL);
      eadd("🔎 근원 물가 (식품·에너지 제외)", 100 - _mkPct(last5(ccy, 60), L(ccy)), "1년 전보다 " + sg(L(ccy), 1) + "%", "낮을수록 좋음", "들쭉날쭉한 항목을 뺀 물가라 금리 결정에 더 중요해요."); }
    if (FR.RSAFS) { var rv = FR.RSAFS.map(function (o) { return o.v; }), rm = []; for (var q2 = 1; q2 < rv.length; q2++) rm.push((rv[q2] / rv[q2 - 1] - 1) * 100);
      eadd("🛒 소비 (소매판매)", _mkPct(last5(rm, 60), L(rm)), "전월 대비 " + sg(L(rm), 1) + "%", "높을수록 좋음", "미국 경제의 약 70%가 소비라서 소매판매가 늘어야 경기가 버텨요."); }
    if (FR.UMCSENT) { var sv = FR.UMCSENT.map(function (o) { return o.v; });
      eadd("🧾 소비자 심리", _mkPct(last5(sv, 60), L(sv)), L(sv).toFixed(1) + " (전달 " + sv[sv.length - 2].toFixed(1) + ")", "높을수록 좋음", "미시간대 소비자심리지수예요. 사람들이 앞날을 낙관할수록 높아요."); }
    if (FR.ICSA) { var iv = FR.ICSA.map(function (o) { return o.v / 1000; }), im = []; for (var q3 = 3; q3 < iv.length; q3++) im.push((iv[q3] + iv[q3 - 1] + iv[q3 - 2] + iv[q3 - 3]) / 4);
      eadd("📉 실업수당 청구 (4주 평균)", 100 - _mkPct(last5(im, 260), L(im)), L(im).toFixed(0) + "천 건", "적을수록 좋음", "해고된 사람이 새로 신청한 수예요. 늘어나면 고용이 나빠지는 신호예요."); }
    if (FR.INDPRO) { var xv = FR.INDPRO.map(function (o) { return o.v; }), xm = []; for (var q4 = 1; q4 < xv.length; q4++) xm.push((xv[q4] / xv[q4 - 1] - 1) * 100);
      eadd("🏭 생산 (산업생산)", _mkPct(last5(xm, 60), L(xm)), "전월 대비 " + sg(L(xm), 1) + "%", "높을수록 좋음", "공장·광산·전력 등의 생산 활동이에요."); }
  } catch (e) {}
  if (!items.length) return {ok: false, msg: "시장 데이터를 불러오지 못했어요"};
  var total = Math.round(items.reduce(function (s, x) { return s + x.score; }, 0) / items.length);
  var label = total >= 65 ? "평균보다 좋은 시장" : total >= 55 ? "평균보다 조금 좋은 시장" : total >= 45 ? "평균 수준의 시장" : total >= 35 ? "평균보다 조금 나쁜 시장" : "평균보다 나쁜 시장";
  var dots = null;                                                   // 점도표(연준 금리 전망): 연말 금리 중앙값·범위 + 현재 금리 + 장기 중립금리
  try {
    var yr = function (a) { var m = {}; (a || []).forEach(function (o) { m[o.d.slice(0, 4)] = o.v; }); return m; };
    var fm = yr(FR.FEDTARMD), fh = yr(FR.FEDTARRH), fl = yr(FR.FEDTARRL), rows = [];
    Object.keys(fm).sort().forEach(function (y) { rows.push({y: y, med: fm[y], hi: fh[y], lo: fl[y]}); });
    if (rows.length) dots = {rows: rows, now: FR.FEDFUNDS ? L(FR.FEDFUNDS).v : null, nowMonth: FR.FEDFUNDS ? L(FR.FEDFUNDS).d.slice(0, 7) : "", lr: FR.FEDTARMDLR ? L(FR.FEDTARMDLR).v : null};
  } catch (e) {}
  var big = [];                                                      // 핵심 지표 카드 (이미 받은 FRED 값으로만 계산: 추가 호출 없음)
  try {
    var bg = function (name, dates, arr, unit, low, dg) {            // low: 낮을수록 좋음
      if (!arr || arr.length < 25) return;
      var h = arr.slice(-24).map(function (x) { return Number(x.toFixed(dg)); }), a5 = arr.slice(-60);
      big.push({name: name, month: dates[dates.length - 1].d.slice(0, 7), v: h[h.length - 1], prev: h[h.length - 2], unit: unit, low: low,
                avg5: Number((a5.reduce(function (p, q) { return p + q; }, 0) / a5.length).toFixed(dg)), hist: h});
    };
    var diffs = function (s, pct) { var o = []; for (var i = 1; i < s.length; i++) o.push(pct ? (s[i].v / s[i - 1].v - 1) * 100 : s[i].v - s[i - 1].v); return o; };
    if (FR.PAYEMS) bg("고용 (새 일자리)", FR.PAYEMS, diffs(FR.PAYEMS), "천 명", false, 0);
    if (FR.CPILFESL) bg("근원 물가", FR.CPILFESL, _mkYoY(FR.CPILFESL), "%", true, 1);
    if (cpi) bg("소비자물가 CPI", cpi, _mkYoY(cpi), "%", true, 1);
    if (FR.UNRATE) bg("실업률", FR.UNRATE, FR.UNRATE.map(function (o) { return o.v; }), "%", true, 1);
    if (FR.RSAFS) bg("소매판매", FR.RSAFS, diffs(FR.RSAFS, true), "%", false, 1);
    if (FR.UMCSENT) bg("소비자 심리", FR.UMCSENT, FR.UMCSENT.map(function (o) { return o.v; }), "", false, 1);
  } catch (e) {}
  var out = {ok: true, big: big, dots: dots, total: total, diff: total - 50, label: label, items: items, ppi: ppiOut,
             updated: _FD(new Date(), "Asia/Seoul", "MM/dd HH:mm")};
  try { cache.put("mkt_v4", JSON.stringify(out), 7200); } catch (e) {}
  return out;
}
function getMarket(token) {
  if (!isRegistered(token)) return {ok: false, msg: "먼저 '알림 받기'로 등록하세요"};
  return marketData();
}

// ---------- 🪙 코인 ----------
var COIN_LIST = [["BTC-USD", "비트코인", "BTC"], ["ETH-USD", "이더리움", "ETH"], ["SOL-USD", "솔라나", "SOL"], ["XRP-USD", "리플", "XRP"], ["DOGE-USD", "도지코인", "DOGE"]];
var COIN_MORE = [["", "에이다", "ADA"], ["", "트론", "TRX"], ["", "체인링크", "LINK"], ["", "아발란체", "AVAX"], ["", "수이", "SUI"], ["", "폴카닷", "DOT"], ["", "비트코인캐시", "BCH"], ["", "스텔라루멘", "XLM"], ["", "헤데라", "HBAR"], ["", "시바이누", "SHIB"], ["", "니어프로토콜", "NEAR"], ["", "앱토스", "APT"], ["", "유니스왑", "UNI"], ["", "이더리움클래식", "ETC"], ["", "코스모스", "ATOM"], ["", "온도파이낸스", "ONDO"], ["", "페페", "PEPE"], ["", "에이브", "AAVE"], ["", "폴리곤", "POL"]];   // 업비트·빗썸 원화 목록에만 추가 (야후 대체 방식은 위 5개)
// 코인 목록: 업비트(안 되면 빗썸) 원화 시세 기준. 둘 다 안 되면 예전 방식(야후 달러 × 환율)으로
function getCoins(token) {
  if (!isRegistered(token)) return {ok: false, msg: "먼저 '알림 받기'로 등록하세요"};
  var cache = CacheService.getScriptCache(), hit = cache.get("coin_v3");
  if (hit) { try { return JSON.parse(hit); } catch (e) {} }
  var out = null;
  try { out = _coinsKrw("upbit", "업비트"); } catch (e) { out = null; }
  if (!out) { try { out = _coinsKrw("bithumb", "빗썸"); } catch (e) { out = null; } }
  if (out) { try { cache.put("coin_v3", JSON.stringify(out), 20); } catch (e) {} return out; }
  return _getCoinsYahoo(token);
}
function _coinsKrw(host, label) {
  var H = {accept: "application/json"}, base = "https://api." + host + ".com/v1/", cache = CacheService.getScriptCache();
  // 상장 목록(6시간 캐시): 없는 코인이 하나라도 섞이면 시세 요청 전체가 실패해서 먼저 거름
  var has = null, hk = "coin_has_" + host;
  try { has = JSON.parse(cache.get(hk)); } catch (e) {}
  if (!has) {
    var ml = _jsonOr(_UFA([{url: base + "market/all", muteHttpExceptions: true, headers: H}])[0], null);
    if (!ml || !ml.length) return null;
    has = {}; ml.forEach(function (m) { if (String(m.market).indexOf("KRW-") === 0) has[String(m.market).slice(4)] = 1; });
    try { cache.put(hk, JSON.stringify(has), 21600); } catch (e) {}
  }
  var list = COIN_LIST.concat(COIN_MORE).filter(function (c) { return has[c[2]]; });
  if (!list.length) return null;
  var tk = _jsonOr(_UFA([{url: base + "ticker?markets=" + list.map(function (c) { return "KRW-" + c[2]; }).join(","), muteHttpExceptions: true, headers: H}])[0], null);
  if (!tk || !tk.length) return null;
  var byM = {}; tk.forEach(function (t) { byM[t.market] = t; });
  // 일봉은 코인마다 따로 6시간 캐시 (새로고침 때는 시세 1번만 요청)
  var day = new Date().toISOString().slice(0, 10), key = function (c) { return "cd_" + host + "_" + c[2] + "_" + day; };
  var got = cache.getAll(list.map(key)) || {}, miss = list.filter(function (c) { return !got[key(c)]; });
  for (var i = 0; i < miss.length; i += 8) {                                     // 거래소 초당 요청 제한 때문에 8개씩
    if (i) Utilities.sleep(1100);
    var part = miss.slice(i, i + 8), rs = _UFA(part.map(function (c) { return {url: base + "candles/days?market=KRW-" + c[2] + "&count=200", muteHttpExceptions: true, headers: H}; }));
    part.forEach(function (c, k) {
      var cd = _jsonOr(rs[k], null); if (!cd || cd.length < 40) return;
      var v = JSON.stringify(cd.map(function (x) { return [String(x.candle_date_time_utc || "").slice(0, 10), x.opening_price, x.high_price, x.low_price, x.trade_price]; }));
      got[key(c)] = v; try { cache.put(key(c), v, 21600); } catch (e) {}
    });
  }
  var coins = [];
  list.forEach(function (c) {
    var t = byM["KRW-" + c[2]], cd = null;
    try { cd = JSON.parse(got[key(c)]); } catch (e) {}
    if (!t || !t.trade_price || !cd || cd.length < 40) return;
    cd = cd.slice().reverse();
    var o = [], h = [], l = [], cl = [], dates = [];
    cd.forEach(function (x) { if (x[4] == null) return; dates.push(x[0]); o.push(Number(x[1])); h.push(Number(x[2])); l.push(Number(x[3])); cl.push(Number(x[4])); });
    var z = cl.length - 1;                                                          // 오늘 봉 고가·저가는 방금 받은 시세로 갱신
    if (t.high_price) h[z] = Math.max(h[z], Number(t.high_price));
    if (t.low_price) l[z] = Math.min(l[z], Number(t.low_price));
    var px = Number(t.trade_price), n = cl.length;
    cl[n - 1] = px;
    var back = function (days) { return n - 1 - days >= 0 ? (px / cl[n - 1 - days] - 1) * 100 : null; };
    var o2 = {sym: c[2], name: c[1], krw: px, usd: null, ex: label, d1: Number(t.signed_change_rate) * 100, d7: back(7), d30: back(30), fromHigh: (px / Math.max.apply(null, h) - 1) * 100, spark: cl.slice(-60), k: cl.slice(-60).map(function (v, i) { var j = cl.length - Math.min(60, cl.length) + i; return [o[j], h[j], l[j], v]; })};
    if (typeof botHaGreen === "function") {
      var g = botHaGreen(o, h, l, cl); o2.dayGreen = g[n - 1];
      var w = botWeeklyHa(dates, o, h, l, cl, true); o2.weekGreen = w.green[w.green.length - 1];
    }
    coins.push(o2);
  });
  if (!coins.length) return null;
  return {ok: true, coins: coins, fx: null, ex: label, updated: _FD(new Date(), "Asia/Seoul", "HH:mm:ss")};
}
function _getCoinsYahoo(token) {
  var cache = CacheService.getScriptCache(), hit = cache.get("coin_v1");
  if (hit) { try { return JSON.parse(hit); } catch (e) {} }
  var reqs = COIN_LIST.map(function (c) { return {url: "https://query1.finance.yahoo.com/v8/finance/chart/" + c[0] + "?range=1y&interval=1d", muteHttpExceptions: true}; });
  reqs.push({url: "https://query1.finance.yahoo.com/v8/finance/chart/KRW=X?range=5d&interval=1d", muteHttpExceptions: true});
  var resps;
  try { resps = _UFA(reqs); } catch (e) { return {ok: false, msg: "코인 시세를 불러오지 못했어요"}; }
  var fxD = _mkParse(resps[COIN_LIST.length]), fx = fxD ? (fxD.price || fxD.c[fxD.c.length - 1]) : null;
  var coins = [];
  COIN_LIST.forEach(function (c, k) {
    var d = _mkParse(resps[k]);
    if (!d || d.c.length < 40) return;
    var n = d.c.length, px = d.price || d.c[n - 1];
    var back = function (days) { return n - 1 - days >= 0 ? (px / d.c[n - 1 - days] - 1) * 100 : null; };
    var hi = Math.max.apply(null, d.h);
    var o = {sym: c[2], name: c[1], usd: px, krw: fx ? Math.round(px * fx) : null,
             d1: back(1), d7: back(7), d30: back(30), fromHigh: (px / hi - 1) * 100,
             spark: d.c.slice(-60).map(function (x) { return Number(x.toPrecision(6)); })};
    if (typeof botHaGreen === "function") {
      var g = botHaGreen(d.o, d.h, d.l, d.c);
      o.dayGreen = g[n - 1];
      var dates = d.t.map(function (t) { return new Date(t * 1000).toISOString().slice(0, 10); });
      var w = botWeeklyHa(dates, d.o, d.h, d.l, d.c, true);
      o.weekGreen = w.green[w.green.length - 1];
    }
    coins.push(o);
  });
  if (!coins.length) return {ok: false, msg: "코인 시세를 불러오지 못했어요"};
  var out = {ok: true, coins: coins, fx: fx, updated: _FD(new Date(), "Asia/Seoul", "HH:mm:ss")};
  try { cache.put("coin_v1", JSON.stringify(out), 45); } catch (e) {}
  return out;
}

// ---------- 🔎 알트코인 검색 (업비트·빗썸 원화 마켓) + 코인 가치 지표 ----------
function _jsonOr(resp, dflt) { try { return resp.getResponseCode() === 200 ? JSON.parse(resp.getContentText()) : dflt; } catch (e) { return dflt; } }

// 업비트·빗썸에 상장된 원화 마켓 목록 (앱에서 검색용) — 6시간 캐시
function getCoinMarkets(token) {
  if (!isRegistered(token)) return {ok: false, msg: "먼저 '알림 받기'로 등록하세요"};
  var cache = CacheService.getScriptCache(), hit = cache.get("coin_mk1");
  if (hit) { try { return JSON.parse(hit); } catch (e) {} }
  var resps;
  try {
    resps = _UFA([
      {url: "https://api.upbit.com/v1/market/all?isDetails=false", muteHttpExceptions: true, headers: {accept: "application/json"}},
      {url: "https://api.bithumb.com/v1/market/all?isDetails=false", muteHttpExceptions: true, headers: {accept: "application/json"}}
    ]);
  } catch (e) { return {ok: false, msg: "코인 목록을 불러오지 못했어요"}; }
  var map = {};
  [["U", _jsonOr(resps[0], [])], ["B", _jsonOr(resps[1], [])]].forEach(function (p) {
    (p[1] || []).forEach(function (m) {
      var code = String(m.market || "");
      if (code.indexOf("KRW-") !== 0) return;
      var s = code.slice(4);
      if (!map[s]) map[s] = [s, String(m.korean_name || s), String(m.english_name || ""), p[0]];
      else if (map[s][3].indexOf(p[0]) < 0) map[s][3] += p[0];
    });
  });
  var list = Object.keys(map).sort().map(function (k) { return map[k]; });   // [심볼, 한글이름, 영어이름, 거래소(U/B/UB)]
  if (!list.length) return {ok: false, msg: "코인 목록을 불러오지 못했어요 (거래소 응답 없음)"};
  var out = {ok: true, list: list};
  try { cache.put("coin_mk1", JSON.stringify(out), 21600); } catch (e) {}
  return out;
}

// 체인·프로토콜의 최근 30일 수수료 (DefiLlama) — "코인판 PER" 계산용. {이름소문자: 30일 수수료($)}
function _llamaFees() {
  var cache = CacheService.getScriptCache(), hit = cache.get("llama_f1");
  if (hit) { try { return JSON.parse(hit); } catch (e) {} }
  var m = {};
  try {
    var r = _UF("https://api.llama.fi/overview/fees?excludeTotalDataChart=true&excludeTotalDataChartBreakdown=true&dataType=dailyFees", {muteHttpExceptions: true});
    var j = _jsonOr(r, null);
    ((j && j.protocols) || []).forEach(function (p) {
      var v = Number(p.total30d);
      if (!p.name || !(v > 0)) return;
      var k = String(p.name).toLowerCase();
      if (p.category === "Chain" || m[k] == null) m[k] = Math.round(v);     // 같은 이름이면 체인 우선
    });
    var keys = Object.keys(m).sort(function (a, b) { return m[b] - m[a]; }).slice(0, 600), small = {};
    keys.forEach(function (k) { small[k] = m[k]; });
    m = small;
    cache.put("llama_f1", JSON.stringify(m), 21600);
  } catch (e) {}
  return m;
}
var COIN_FEE_ALIAS = {BNB: "bsc", TRX: "tron", AVAX: "avalanche", POL: "polygon", MATIC: "polygon", TON: "ton", HYPE: "hyperliquid", ARB: "arbitrum", OP: "op mainnet", SUI: "sui", APT: "aptos", NEAR: "near", ADA: "cardano", DOT: "polkadot", ATOM: "cosmos hub", BCH: "bitcoin cash", LTC: "litecoin", DOGE: "dogecoin"};

function getCoinDetail(token, sym) {
  if (!isRegistered(token)) return {ok: false, msg: "먼저 '알림 받기'로 등록하세요"};
  sym = String(sym || "").trim().toUpperCase().replace(/^KRW-/, "");
  if (!/^[A-Z0-9]{1,15}$/.test(sym)) return {ok: false, msg: "코인 심볼을 확인하세요"};
  var cache = CacheService.getScriptCache(), ck = "coin_d1_" + sym, hit = cache.get(ck);
  if (hit) { try { return JSON.parse(hit); } catch (e) {} }
  var mk = "KRW-" + sym, H = {accept: "application/json"}, resps;
  try {
    resps = _UFA([
      {url: "https://api.upbit.com/v1/ticker?markets=" + mk, muteHttpExceptions: true, headers: H},
      {url: "https://api.upbit.com/v1/candles/days?market=" + mk + "&count=200", muteHttpExceptions: true, headers: H},
      {url: "https://api.bithumb.com/v1/ticker?markets=" + mk, muteHttpExceptions: true, headers: H},
      {url: "https://api.bithumb.com/v1/candles/days?market=" + mk + "&count=200", muteHttpExceptions: true, headers: H},
      {url: "https://api.coingecko.com/api/v3/coins/markets?vs_currency=krw&symbols=" + sym.toLowerCase(), muteHttpExceptions: true, headers: H}
    ]);
  } catch (e) { return {ok: false, msg: "코인 시세를 불러오지 못했어요"}; }
  var ut = _jsonOr(resps[0], null), bt = _jsonOr(resps[2], null);
  ut = (ut && ut.length && ut[0].trade_price) ? ut[0] : null;
  bt = (bt && bt.length && bt[0].trade_price) ? bt[0] : null;
  var tk = ut || bt;
  if (!tk) return {ok: false, msg: sym + " 는 업비트·빗썸 원화 마켓에서 못 찾았어요"};
  var cd = _jsonOr(resps[ut ? 1 : 3], []);
  if (!cd || !cd.length) cd = [];
  cd = cd.slice().reverse();                                           // 오래된 → 최근
  var o = [], h = [], l = [], c = [], dates = [];
  cd.forEach(function (x) {
    if (x.trade_price == null) return;
    o.push(Number(x.opening_price)); h.push(Number(x.high_price)); l.push(Number(x.low_price)); c.push(Number(x.trade_price));
    dates.push(String(x.candle_date_time_utc || "").slice(0, 10));
  });
  var px = Number(tk.trade_price), n = c.length;
  var out = {ok: true, sym: sym, ex: ut ? "업비트" : "빗썸", krw: px,
             d1: Number(tk.signed_change_rate) * 100, vol24: Number(tk.acc_trade_price_24h) || null,
             hi52: Number(tk.highest_52_week_price) || null, lo52: Number(tk.lowest_52_week_price) || null,
             other: (ut && bt) ? {ex: "빗썸", krw: Number(bt.trade_price)} : null,
             spark: c.slice(-60), vals: [],
             updated: _FD(new Date(), "Asia/Seoul", "HH:mm:ss")};
  var back = function (d) { return n - 1 - d >= 0 ? (px / c[n - 1 - d] - 1) * 100 : null; };
  out.d7 = back(7); out.d30 = back(30);
  if (n >= 20 && typeof botHaGreen === "function") {
    var g = botHaGreen(o, h, l, c); out.dayGreen = g[n - 1];
    var w = botWeeklyHa(dates, o, h, l, c, true); if (w.green.length > 3) out.weekGreen = w.green[w.green.length - 1];
  }
  var tag = function (lv) { return lv > 0 ? "▲ 좋음" : lv < 0 ? "❗ 주의" : "● 중립"; };
  var V = function (name, val, lv, tip) { out.vals.push({name: name, val: val, tag: lv == null ? "" : tag(lv), tip: tip}); };

  // 1) 추세 배수: 현재가 ÷ 200일 평균 (주식의 '200일선 대비'와 같은 개념)
  if (n >= 200) {
    var s = 0; for (var i = n - 200; i < n; i++) s += c[i];
    var mm = px / (s / 200);
    V("추세 배수 (현재가 ÷ 200일 평균)", mm.toFixed(2) + "배", mm < 0.8 ? 1 : mm > 2.4 ? -1 : 0,
      "1배 = 최근 200일 평균 가격. 0.8배 아래면 역사적으로 싼 구간, 2.4배 위면 과열 구간으로 봐요 (비트코인 기준 경험칙).");
  }
  // 2~5) 시가총액·유통량 (CoinGecko)
  var cg = _jsonOr(resps[4], []), g0 = null;
  (cg || []).forEach(function (x) { if (x && x.market_cap > 0 && (!g0 || x.market_cap > g0.market_cap)) g0 = x; });
  if (g0) {
    out.name = g0.name; out.rank = g0.market_cap_rank || null; out.mcap = g0.market_cap;
    if (g0.current_price > 0) out.kimchi = (px / g0.current_price - 1) * 100;
    var full = Number(g0.max_supply) || Number(g0.total_supply) || 0, circ = Number(g0.circulating_supply) || 0;
    if (full > 0 && circ > 0) {
      var cr = Math.min(100, circ / full * 100);
      V("유통률 (풀린 물량 ÷ 전체 물량)", cr.toFixed(0) + "%", cr >= 80 ? 1 : cr < 50 ? -1 : 0,
        "아직 안 풀린 물량이 많으면(유통률 낮음) 앞으로 시장에 풀리면서 가격을 누를 수 있어요. 주식의 '증자·보호예수 해제'와 비슷해요.");
    }
    if (g0.total_volume > 0) {
      var tr = g0.total_volume / g0.market_cap * 100;
      V("회전율 (하루 거래대금 ÷ 시가총액)", tr.toFixed(1) + "%", tr > 50 ? -1 : tr < 0.5 ? -1 : 0,
        "너무 낮으면 팔고 싶을 때 못 파는 코인, 너무 높으면(50%↑) 단타가 몰린 과열 상태일 수 있어요.");
    }
    if (g0.ath_change_percentage != null) V("역대 최고가 대비", Number(g0.ath_change_percentage).toFixed(0) + "%", null,
      "최고가에서 얼마나 내려와 있는지예요. 많이 빠졌다고 싼 건 아니에요. 다시 못 올라가는 코인도 많아요.");
    // "코인판 PER": 시가총액 ÷ 1년 수수료(네트워크가 실제로 버는 돈)
    var fees = _llamaFees(), fk = COIN_FEE_ALIAS[sym] || String(g0.name || "").toLowerCase(), f30 = fees[fk];
    if (f30 > 0) {
      var fxUsd = null;
      try { var fr = _mkParse(_UF("https://query1.finance.yahoo.com/v8/finance/chart/KRW=X?range=5d&interval=1d", {muteHttpExceptions: true})); fxUsd = fr ? (fr.price || fr.c[fr.c.length - 1]) : null; } catch (e) {}
      if (fxUsd) {
        var pf = (g0.market_cap / fxUsd) / (f30 * 12);
        V("코인판 PER (시가총액 ÷ 1년 수수료)", pf >= 1000 ? "1000배 이상" : pf.toFixed(0) + "배", pf < 30 ? 1 : pf > 300 ? -1 : 0,
          "사람들이 이 네트워크를 쓰면서 내는 수수료가 '매출'이에요. 배수가 낮을수록 버는 돈에 비해 싸요. 주식 PER처럼 같은 종류끼리 비교하세요.");
      }
    }
  }
  try { cache.put(ck, JSON.stringify(out), 30); } catch (e) {}
  return out;
}
// ---------- 📉 나스닥·SPY 고점 대비 하락 (과거 큰 하락과 비교) ----------
var DD_LIST = [["^IXIC", "나스닥 종합"], ["SPY", "S&P500 (SPY)"]];
function _ddEpisodes(c, t, minDd) {                          // 고점→저점 에피소드 중 minDd(예: -0.15) 이상 빠진 것
  var peak = c[0], pi = 0, out = [], i, cur = null;
  for (i = 0; i < c.length; i++) {
    if (c[i] >= peak) {
      if (cur && cur.d <= minDd) out.push(cur);
      peak = c[i]; pi = i; cur = null;
    } else {
      var dd = c[i] / peak - 1;
      if (!cur) cur = {a: t[pi], ti: i, d: dd, t: t[i], open: true};
      else if (dd < cur.d) { cur.d = dd; cur.t = t[i]; }
    }
  }
  if (cur && cur.d <= minDd) out.push(cur);
  return out;
}
function getMarketDD(token) {
  if (!isRegistered(token)) return {ok: false, msg: "먼저 '알림 받기'로 등록하세요"};
  var cache = CacheService.getScriptCache(), hit = cache.get("mdd_v1");
  if (hit) { try { return JSON.parse(hit); } catch (e) {} }
  var reqs = DD_LIST.map(function (x) { return {url: "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(x[0]) + "?range=15y&interval=1d", muteHttpExceptions: true}; });
  var resps;
  try { resps = _UFA(reqs); } catch (e) { return {ok: false, msg: "시세를 불러오지 못했어요"}; }
  var ymd = function (ts) { return new Date(ts * 1000).toISOString().slice(0, 10); };
  var items = [];
  DD_LIST.forEach(function (x, k) {
    var d = _mkParse(resps[k]); if (!d || d.c.length < 300) return;
    var c = d.c.slice(), n = c.length;
    if (d.price) c[n - 1] = d.price;
    var hi = Math.max.apply(null, c), hiI = c.lastIndexOf(hi), low = Math.min.apply(null, c.slice(hiI)), lowI = c.indexOf(low, hiI);
    var eps = _ddEpisodes(c, d.t, -0.15), now = c[n - 1] / hi - 1;
    var past = eps.filter(function (e) { return e.a !== d.t[hiI]; }).map(function (e) { return {a: ymd(e.a), t: ymd(e.t), d: Number((e.d * 100).toFixed(1))}; });
    items.push({sym: x[0], name: x[1], price: Number(c[n - 1].toFixed(2)), hi: Number(hi.toFixed(2)), hiDate: ymd(d.t[hiI]),
                dd: Number((now * 100).toFixed(1)), low: Number(((low / hi - 1) * 100).toFixed(1)), lowDate: ymd(d.t[lowI]),
                days: n - 1 - hiI, past: past});
  });
  if (!items.length) return {ok: false, msg: "시세를 불러오지 못했어요"};
  var out = {ok: true, items: items, at: new Date().toISOString()};
  try { cache.put("mdd_v1", JSON.stringify(out), 1800); } catch (e) {}
  return out;
}
