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
    var hit = cache.get("spk2_" + s);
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
        map[s] = v;
        try { cache.put("spk2_" + s, JSON.stringify(v), 1800); } catch (e) {}
      } catch (e) {}
    });
  }
  return {ok: true, map: map};
}
