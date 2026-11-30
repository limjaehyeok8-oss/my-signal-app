// ==========================================================
// Sparks.gs — 추천 카드용 미니 차트 (최근 약 3개월 캔들+20일선). 종목별로 30분 저장
// ==========================================================
function getSparks(token, symbols) {
  if (!isRegistered(token)) return {ok: false};
  var list = (symbols || []).map(function (x) { return String(x || "").trim().toUpperCase(); }).filter(function (x) { return /^[A-Z0-9.\-^=]{1,12}$/.test(x); });
  list = list.filter(function (x, i) { return list.indexOf(x) === i; }).slice(0, 24);
  if (!list.length) return {ok: true, map: {}};
  var cache = CacheService.getScriptCache(), map = {}, miss = [];
  list.forEach(function (s) {
    var hit = cache.get("spk3_" + s);
    if (hit) { try { map[s] = JSON.parse(hit); return; } catch (e) {} }
    miss.push(s);
  });
  if (miss.length) {
    var resps = [];
    try { resps = UrlFetchApp.fetchAll(miss.map(function (s) { return {url: "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(s) + "?range=6mo&interval=1d", muteHttpExceptions: true}; })); } catch (e) {}
    miss.forEach(function (s, i) {
      try {
        if (!resps[i] || resps[i].getResponseCode() !== 200) return;
        var qq = JSON.parse(resps[i].getContentText()).chart.result[0].indicators.quote[0], o = [], h = [], l = [], c = [], r2 = function (v) { return Number(v.toFixed(2)); };
        for (var k = 0; k < qq.close.length; k++) if (qq.close[k] != null && qq.open[k] != null && qq.high[k] != null && qq.low[k] != null) { o.push(r2(qq.open[k])); h.push(r2(qq.high[k])); l.push(r2(qq.low[k])); c.push(r2(qq.close[k])); }
        if (c.length < 30) return;
        var ma = c.map(function (_, n) { if (n < 19) return null; var t = 0; for (var q = n - 19; q <= n; q++) t += c[q]; return r2(t / 20); });
        var v = {o: o.slice(-64), h: h.slice(-64), l: l.slice(-64), c: c.slice(-64), m: ma.slice(-64)};
        v.bs = _sparkSignals(v);
        map[s] = v;
        try { cache.put("spk3_" + s, JSON.stringify(v), 1800); } catch (e) {}
      } catch (e) {}
    });
  }
  return {ok: true, map: map};
}

// 차트에 찍는 과거 매수(▲)·매도(▼) 지점: 매수 = 눌림 반등(10일 고점에서 4~15% 조정 → 20일선 근처 → 양봉으로 20일선 위 마감) 또는 직전 20봉 고점 돌파,
// 매도 = 종가가 20일선 아래로 내려감 (이전 봉은 위). 검증된 규칙이 아니라 참고용 표시예요. 결과: [[봉 번호, 1 매수 / 2 매도], ...]
function _sparkSignals(v) {
  var out = [], n = v.c.length, lastB = -9, lastS = -9;
  for (var i = 21; i < n; i++) {
    if (v.m[i] == null || v.m[i - 1] == null) continue;
    var h10 = 0, l3 = 1e12, h20 = 0, k;
    for (k = i - 9; k <= i; k++) if (v.h[k] > h10) h10 = v.h[k];
    for (k = i - 2; k <= i; k++) if (v.l[k] < l3) l3 = v.l[k];
    for (k = i - 20; k < i; k++) if (v.h[k] > h20) h20 = v.h[k];
    var pull = v.c[i] / h10 - 1, green = v.c[i] > v.o[i] && v.c[i] > v.c[i - 1];
    var buy = (green && pull <= -0.04 && pull >= -0.15 && v.c[i] >= v.m[i] && l3 <= v.m[i] * 1.02) || (v.c[i] > h20 && v.c[i] > v.c[i - 1]);
    var sell = v.c[i] < v.m[i] && v.c[i - 1] >= v.m[i - 1];
    if (buy && i - lastB >= 5) { out.push([i, 1]); lastB = i; }
    else if (sell && i - lastS >= 5) { out.push([i, 2]); lastS = i; }
  }
  return out;
}
