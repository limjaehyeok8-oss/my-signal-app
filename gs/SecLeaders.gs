// ===== SecLeaders.gs : 강한 업종(시장 흐름) 안에서 잘 가는 주도주 추천 =====
// 업종 ETF 중 1주·1개월·3개월이 모두 오른 상위 업종을 고르고, 그 안의 대표 종목 중
// 200일선 위 · 잡주 아님 · 장기 횡보/하락 아님 인 종목을 상승률 순으로 보여줘요.
function getSectorLeaders(token) {
  if (!isRegistered(token)) return {ok: false, msg: "먼저 '알림 받기'로 등록하세요"};
  var cache = CacheService.getScriptCache(), hit = cache.get("secldr_v5");
  if (hit) { try { return JSON.parse(hit); } catch (e) {} }
  var sec = getSectors(token);
  if (!sec || !sec.ok) return {ok: false, msg: "업종 데이터를 불러오지 못했어요"};
  var strong = sec.rows.filter(function (r) { return SECTOR_STOCKS[r.s] && r.s !== "SPY" && r.s !== "QQQ" && r.w1 > 0 && r.m1 > 0 && r.m3 > 0; })
    .sort(function (a, b) { return b.m1 - a.m1; }).slice(0, 4);
  if (!strong.length) return {ok: true, secs: [], at: sec.at};
  var jobs = [];
  strong.forEach(function (r) { SECTOR_STOCKS[r.s].split(" ").slice(0, 14).forEach(function (s) { jobs.push({sec: r.s, s: s}); }); });
  var resps;
  try {
    resps = _UFA(jobs.map(function (j) { return {url: "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(j.s) + "?range=2y&interval=1d", muteHttpExceptions: true}; }));
  } catch (e) { return {ok: false, msg: "종목 데이터를 불러오지 못했어요"}; }
  var bySec = {};
  jobs.forEach(function (j, i) {
    try {
      if (resps[i].getResponseCode() !== 200) return;
      var res = JSON.parse(resps[i].getContentText()).chart.result[0], q = res.indicators.quote[0], d = {closes: [], highs: [], lows: [], opens: [], volumes: []};
      for (var k = 0; k < q.close.length; k++) if (q.close[k] != null && q.high[k] != null && q.low[k] != null && q.open[k] != null) { d.closes.push(q.close[k]); d.highs.push(q.high[k]); d.lows.push(q.low[k]); d.opens.push(q.open[k]); d.volumes.push(q.volume[k] || 0); }
      var n = d.closes.length; if (n < 210) return;
      var px = d.closes[n - 1]; if (px < 3) return;
      var sum = 0; for (var a = n - 200; a < n; a++) sum += d.closes[a];
      if (px < sum / 200) return;                                          // 200일선 아래는 제외
      if (_pickJunkFalling(j.s, d) || _pickFlat(d)) return;
      var r = function (k2) { return Number(((px / d.closes[n - 1 - k2] - 1) * 100).toFixed(1)); }, hi = 0;
      for (var q2 = Math.max(0, n - 250); q2 < n; q2++) if (d.highs[q2] > hi) hi = d.highs[q2];
      // 대장주 조건: 50일선이 200일선 위 · 200일선이 6개월 전보다 올라 있음 · 52주 고점에서 15% 안 · 1년 수익 플러스 (급반등만 한 종목은 제외)
      if (n < 330) return;
      var s50 = 0; for (var a2 = n - 50; a2 < n; a2++) s50 += d.closes[a2];
      var s200b = 0; for (var a3 = n - 320; a3 < n - 120; a3++) s200b += d.closes[a3];
      if (!(s50 / 50 > sum / 200 && sum / 200 > s200b / 200)) return;
      if (hi > 0 && px / hi < 0.85) return;
      if (px / d.closes[n - 252] - 1 <= 0) return;
      var tp = _secTiming(d);
      (bySec[j.sec] = bySec[j.sec] || []).push({s: j.s, n: String(res.meta.shortName || res.meta.longName || j.s).slice(0, 22), p: Number(px.toFixed(2)), ch: r(1), w1: r(5), m1: r(21), m3: r(63), tp: tp ? tp[0] : '', tpn: tp ? tp[1] : '', jk: _pickJunk(j.s, d), d52: hi > 0 ? Math.round((1 - px / hi) * 100) : 0});
    } catch (err) {}
  });
  var secs = strong.map(function (r) {
    // 업종보다 3개월 더 오른 대장만, 3개월 수익률 높은 순
    var st = (bySec[r.s] || []).filter(function (x) { return x.m1 > 0 && x.m3 >= r.m3; }).sort(function (a, b) { return b.m3 - a.m3; }).slice(0, 4);
    return {s: r.s, n: r.n, w1: r.w1, m1: r.m1, m3: r.m3, stocks: st};
  }).filter(function (x) { return x.stocks.length; });
  var out = {ok: true, secs: secs, at: sec.at};
  try { cache.put("secldr_v5", JSON.stringify(out), 1800); } catch (e) {}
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
