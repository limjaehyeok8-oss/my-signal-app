// ===== SecLeaders.gs : 강한 업종(시장 흐름) 안에서 잘 가는 주도주 추천 =====
// 업종 ETF 중 1주·1개월·3개월이 모두 오른 상위 업종을 고르고, 그 안의 대표 종목 중
// 200일선 위 · 잡주 아님 · 장기 횡보/하락 아님 인 종목을 상승률 순으로 보여줘요.
function getSectorLeaders(token) {
  if (!isRegistered(token)) return {ok: false, msg: "먼저 '알림 받기'로 등록하세요"};
  var cache = CacheService.getScriptCache(), hit = cache.get("secldr_v17");
  if (hit) { try { return JSON.parse(hit); } catch (e) {} }
  var sec = getSectors(token);
  if (!sec || !sec.ok) return {ok: false, msg: "업종 데이터를 불러오지 못했어요"};
  var strong = sec.rows.filter(function (r) { return SECTOR_STOCKS[r.s] && r.s !== "SPY" && r.s !== "QQQ"; })
    .sort(function (a, b) { return b.m1 - a.m1; }).slice(0, 4);
  ["ARKW", "WCLD"].forEach(function (k) {                                 // AI 활용 업종은 업종 강도 순위와 상관없이 항상 포함 (우상향 종목만 걸러서 보여줌)
    if (strong.some(function (r) { return r.s === k; })) return;
    var row = sec.rows.filter(function (r) { return r.s === k; })[0]; if (row) strong.push(row);
  });
  if (!strong.length) return {ok: true, secs: [], at: sec.at};
  var jobs = [];
  strong.forEach(function (r) { SECTOR_STOCKS[r.s].split(" ").slice(0, 30).forEach(function (s) { jobs.push({sec: r.s, s: s}); }); });
  var resps;
  try {
    resps = _UFA(jobs.map(function (j) { return {url: "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(j.s) + "?range=2y&interval=1d", muteHttpExceptions: true}; }));
  } catch (e) { return {ok: false, msg: "종목 데이터를 불러오지 못했어요"}; }
  var bySec = {};
  jobs.forEach(function (j, i) {
    try {
      if (resps[i].getResponseCode() !== 200) return;
      var res = JSON.parse(resps[i].getContentText()).chart.result[0], q = res.indicators.quote[0], d = {closes: [], highs: [], lows: [], opens: [], volumes: [], ts: []}, tsa = res.timestamp || [];
      for (var k = 0; k < q.close.length; k++) if (q.close[k] != null && q.high[k] != null && q.low[k] != null && q.open[k] != null) { d.closes.push(q.close[k]); d.highs.push(q.high[k]); d.lows.push(q.low[k]); d.opens.push(q.open[k]); d.volumes.push(q.volume[k] || 0); d.ts.push(tsa[k] || 0); }
      var n = d.closes.length; if (n < 210) return;
      var px = d.closes[n - 1]; if (px < 3) return;
      var sum = 0; for (var a = n - 200; a < n; a++) sum += d.closes[a];
      if (_pickJunk(j.s, d)) return;                                       // 잡주(싼 주식·거래 적은 종목)만 제외
      var _bw = _boxW(d); if (_bw != null && _bw < 50) return;             // 1년 박스폭 50% 미만 장기 횡보 제외 (GEN·VRSN·MSI 같은 종목)
      // 차트가 우상향인 종목만 (떨어지다 막 튄 종목 제외): 20일선·50일선 위 + 20일선이 올라가는 중
      var sm20 = 0, sm50 = 0, sm20b = 0; for (var u = n - 20; u < n; u++) sm20 += d.closes[u]; for (var u2 = n - 50; u2 < n; u2++) sm50 += d.closes[u2]; for (var u3 = n - 25; u3 < n - 5; u3++) sm20b += d.closes[u3];
      var aiSec = j.sec === "ARKW" || j.sec === "WCLD";                    // AI 활용 업종은 종목을 많이 보여주려고 우상향 조건을 풀고(잡주만 제외) 상승률 순으로 정렬
      if (aiSec && px < sum / 200) return;                                  // AI 업종도 200일선 아래 종목은 제외 (업종보다 약한 종목)
      if (!aiSec && !(px > sm20 / 20 && px > sm50 / 50 && sm20 > sm20b)) return;
      var r = function (k2) { return Number(((px / d.closes[n - 1 - k2] - 1) * 100).toFixed(1)); }, hi = 0;
      for (var q2 = Math.max(0, n - 250); q2 < n; q2++) if (d.highs[q2] > hi) hi = d.highs[q2];
      var trp = trendParts(d);                                             // 중기·장기 상승 + 단기 하락 아님만 (횡보·하락 종목 제외)
      if (!aiSec && !(trp[1] === "상승" && trp[2] === "상승" && trp[0] !== "하락")) return;
      var tp = _secTiming(d);
      (bySec[j.sec] = bySec[j.sec] || []).push({s: j.s, n: String(res.meta.shortName || res.meta.longName || j.s).slice(0, 22), p: Number(px.toFixed(2)), ch: r(1), w1: r(5), m1: r(21), m3: r(63), hm: _haMonthBear(d), m6: n > 127 ? r(126) : null, y1: n > 253 ? r(252) : null, tr: trp.join("|"), tp: tp ? tp[0] : '', tpn: tp ? tp[1] : '', jk: _pickJunk(j.s, d), d52: hi > 0 ? Math.round((1 - px / hi) * 100) : 0});
    } catch (err) {}
  });
  var secs = strong.map(function (r) {
    // 업종 강도(1개월) 상위 업종 안에서 1개월 수익률 높은 순
    var st = (bySec[r.s] || []).sort(function (a, b) { return b.m1 - a.m1; }).slice(0, 40);
    return {s: r.s, n: r.n, w1: r.w1, m1: r.m1, m3: r.m3, stocks: st};
  }).filter(function (x) { return x.stocks.length; });
  var out = {ok: true, secs: secs, at: sec.at};
  try { cache.put("secldr_v17", JSON.stringify(out), _quietTtl(7200)); } catch (e) {}
  return out;
}

// 🎯 매수 타점 (주도주용 간단 규칙 · 백테스트로 검증한 건 아니에요)
//  - 눌림 반등: 최근 10일 고점에서 4~15% 조정받고, 20일선 근처까지 내려왔다가 오늘 양봉으로 20일선 위에 마감
//  - 돌파: 오늘 종가가 직전 20일 최고가를 넘고, 거래량이 평소의 1.5배 이상
function _secTiming(d) {
  try {
    var n = d.closes.length, px = d.closes[n - 1], prev = d.closes[n - 2];
    var ma = function (end) { var t = 0; for (var i = end - 19; i <= end; i++) t += d.closes[i]; return t / 20; };
    var ma20 = ma(n - 1), h10 = 0, i2, l3 = 1e12, h20 = 0, v20 = 0;
    for (i2 = n - 10; i2 < n; i2++) if (d.highs[i2] > h10) h10 = d.highs[i2];
    for (i2 = n - 3; i2 < n; i2++) if (d.lows[i2] < l3) l3 = d.lows[i2];
    for (i2 = n - 21; i2 < n - 1; i2++) { if (d.highs[i2] > h20) h20 = d.highs[i2]; v20 += d.volumes[i2]; }
    v20 /= 20;
    var pull = px / h10 - 1, green = px > d.opens[n - 1] && px > prev;
    if (green && pull <= -0.04 && pull >= -0.15 && px >= ma20 && l3 <= ma20 * 1.02) return ['pb', '눌림 반등'];
    if (px > h20 && v20 > 0 && d.volumes[n - 1] >= v20 * 1.5 && px > prev) return ['bo', '돌파'];
  } catch (e) {}
  return null;
}

// 하이킨아시 월봉이 음봉이면 1, 양봉이면 0 (일봉을 월로 묶어서 계산. 분석 화면의 월봉 표시와 같은 방식)
function _haMonthBear(d) {
  try {
    var mk = [], m = {};
    for (var i = 0; i < d.closes.length; i++) {
      var key = new Date(d.ts[i] * 1000).toISOString().slice(0, 7);
      if (!m[key]) { m[key] = {o: d.opens[i], h: d.highs[i], l: d.lows[i], c: d.closes[i]}; mk.push(key); }
      else { var b = m[key]; b.h = Math.max(b.h, d.highs[i]); b.l = Math.min(b.l, d.lows[i]); b.c = d.closes[i]; }
    }
    if (mk.length < 3) return null;
    var f = m[mk[0]], po = (f.o + f.c) / 2, pc = (f.o + f.h + f.l + f.c) / 4;
    for (var j = 1; j < mk.length; j++) { var x = m[mk[j]]; po = (po + pc) / 2; pc = (x.o + x.h + x.l + x.c) / 4; }
    return pc < po ? 1 : 0;
  } catch (e) { return null; }
}
