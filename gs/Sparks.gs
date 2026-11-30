// ==========================================================
// Sparks.gs — 추천 카드용 미니 차트 (최근 약 6개월 종가). 종목별로 30분 저장
// ==========================================================
function getSparks(token, symbols) {
  if (!isRegistered(token)) return {ok: false};
  var list = (symbols || []).map(function (x) { return String(x || "").trim().toUpperCase(); }).filter(function (x) { return /^[A-Z0-9.\-^=]{1,12}$/.test(x); });
  list = list.filter(function (x, i) { return list.indexOf(x) === i; }).slice(0, 24);
  if (!list.length) return {ok: true, map: {}};
  var cache = CacheService.getScriptCache(), map = {}, miss = [];
  list.forEach(function (s) {
    var hit = cache.get("spk1_" + s);
    if (hit) { try { map[s] = JSON.parse(hit); return; } catch (e) {} }
    miss.push(s);
  });
  if (miss.length) {
    var resps = [];
    try { resps = UrlFetchApp.fetchAll(miss.map(function (s) { return {url: "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(s) + "?range=6mo&interval=1d", muteHttpExceptions: true}; })); } catch (e) {}
    miss.forEach(function (s, i) {
      try {
        if (!resps[i] || resps[i].getResponseCode() !== 200) return;
        var q = JSON.parse(resps[i].getContentText()).chart.result[0].indicators.quote[0].close, c = [];
        for (var k = 0; k < q.length; k++) if (q[k] != null) c.push(Number(q[k].toFixed(2)));
        if (c.length < 20) return;
        c = c.slice(-110); map[s] = c;
        try { cache.put("spk1_" + s, JSON.stringify(c), 1800); } catch (e) {}
      } catch (e) {}
    });
  }
  return {ok: true, map: map};
}
