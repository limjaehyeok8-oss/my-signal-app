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
    var hit = cache.get("spk4_" + s);
    if (hit) { try { map[s] = JSON.parse(hit); return; } catch (e) {} }
    miss.push(s);
  });
  if (miss.length) {
    var resps = [];
    try { resps = UrlFetchApp.fetchAll(miss.map(function (s) { return {url: "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(s) + "?range=2y&interval=1d", muteHttpExceptions: true}; })); } catch (e) {}
    miss.forEach(function (s, i) {
      try {
        if (!resps[i] || resps[i].getResponseCode() !== 200) return;
        var qq = JSON.parse(resps[i].getContentText()).chart.result[0].indicators.quote[0], o = [], h = [], l = [], c = [], r2 = function (v) { return Number(v.toFixed(2)); };
        for (var k = 0; k < qq.close.length; k++) if (qq.close[k] != null && qq.open[k] != null && qq.high[k] != null && qq.low[k] != null) { o.push(r2(qq.open[k])); h.push(r2(qq.high[k])); l.push(r2(qq.low[k])); c.push(r2(qq.close[k])); }
        if (c.length < 30) return;
        var all = {o: o, h: h, l: l, c: c, m: _sma(c, 20)}, K = 64, off = Math.max(0, c.length - K);
        var v = {o: o.slice(-K), h: h.slice(-K), l: l.slice(-K), c: c.slice(-K), m: all.m.slice(-K)};
        v.bs = _sparkSignals(all, off);
        map[s] = v;
        try { cache.put("spk4_" + s, JSON.stringify(v), 1800); } catch (e) {}
      } catch (e) {}
    });
  }
  return {ok: true, map: map};
}

function _sma(c, L) { var out = [], t = 0; for (var i = 0; i < c.length; i++) { t += c[i]; if (i >= L) t -= c[i - L]; out.push(i + 1 < L ? null : Number((t / L).toFixed(2))); } return out; }
// 차트에 찍는 과거 매수(▲)·매도(▼) 지점 (백테스트로 고른 규칙, 참고용 표시): 전체 시계열에서 매매 상태를 따라가며 계산하고 화면에 보이는 구간만 반환.
// 매수 = (눌림 반등 또는 20봉 고점 돌파) + 20일선·50일선 상승 중 + 종가가 50·200일선 위 / 매도 = 종가가 50일선 −3% 아래 또는 보유 중 고점 대비 ATR×4 하락.
// 결과: [[화면 봉 번호, 1 매수 / 2 매도], ...]  (200일선 계산에 200봉 필요 → 상장 1년 미만이면 표시 없음)
function _sparkSignals(v, off) {
  var out = [], n = v.c.length, m50 = _sma(v.c, 50), m200 = _sma(v.c, 200), atr = [], hold = false, hi = 0, i, k;
  for (i = 0; i < n; i++) { if (i < 14) { atr.push(null); continue; } var t = 0; for (k = i - 13; k <= i; k++) t += Math.max(v.h[k] - v.l[k], Math.abs(v.h[k] - v.c[k - 1]), Math.abs(v.l[k] - v.c[k - 1])); atr.push(t / 14); }
  for (i = 200; i < n; i++) {
    var h10 = 0, l3 = 1e12, h20 = 0;
    for (k = i - 9; k <= i; k++) if (v.h[k] > h10) h10 = v.h[k];
    for (k = i - 2; k <= i; k++) if (v.l[k] < l3) l3 = v.l[k];
    for (k = i - 20; k < i; k++) if (v.h[k] > h20) h20 = v.h[k];
    var pull = v.c[i] / h10 - 1, green = v.c[i] > v.o[i] && v.c[i] > v.c[i - 1];
    var buy = ((green && pull <= -0.04 && pull >= -0.15 && v.c[i] >= v.m[i] && l3 <= v.m[i] * 1.02) || (v.c[i] > h20 && v.c[i] > v.c[i - 1])) &&
              v.m[i] > v.m[i - 5] && v.c[i] > m50[i] && m50[i] > m50[i - 10] && v.c[i] > m200[i];
    var sell = v.c[i] < m50[i] * 0.97 || v.c[i] < hi - 4 * atr[i];
    if (hold) hi = Math.max(hi, v.c[i]);
    if (!hold && buy) { hold = true; hi = v.c[i]; if (i >= off) out.push([i - off, 1]); }
    else if (hold && sell) { hold = false; if (i >= off) out.push([i - off, 2]); }
  }
  return out;
}
