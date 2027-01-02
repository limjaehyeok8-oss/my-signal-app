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
    var hit = cache.get("spk21_" + s);
    if (hit) { try { map[s] = JSON.parse(hit); return; } catch (e) {} }
    miss.push(s);
  });
  if (miss.length) {
    var resps = [];
    try { resps = _UFA(miss.map(function (s) { return {url: "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(s) + "?range=2y&interval=1d", muteHttpExceptions: true}; })); } catch (e) {}
    miss.forEach(function (s, i) {
      try {
        if (!resps[i] || resps[i].getResponseCode() !== 200) return;
        var rr = JSON.parse(resps[i].getContentText()).chart.result[0], qq = rr.indicators.quote[0], tsa = rr.timestamp || [], goff = (rr.meta && rr.meta.gmtoffset) || 0, dts = [], o = [], h = [], l = [], c = [], r2 = function (v) { return Number(v.toFixed(2)); };
        for (var k = 0; k < qq.close.length; k++) if (qq.close[k] != null && qq.open[k] != null && qq.high[k] != null && qq.low[k] != null && qq.low[k] > 0 && qq.close[k] > 0 && qq.open[k] > 0) { dts.push(new Date((tsa[k] + goff) * 1000).toISOString().slice(0, 10)); o.push(r2(qq.open[k])); h.push(r2(qq.high[k])); l.push(r2(qq.low[k])); c.push(r2(qq.close[k])); }
        if (c.length < 30) return;
        var all = {o: o, h: h, l: l, c: c, m: _sma(c, 20)}, K = 64, off = Math.max(0, c.length - K);
        var v = {o: o.slice(-K), h: h.slice(-K), l: l.slice(-K), c: c.slice(-K), m: all.m.slice(-K)};
        v.m2 = _sma(c, 200).slice(-K);
        try { var dvv = _sparkDiv(h, c, off); if (dvv) v.dv = dvv; } catch (e) {}                 // 하락 다이버 피크 번호 (화면 봉 기준)                                              // 200일선 (3개월 보기에서도 같이 그림)
        v.bs = /\.KS$/.test(s) ? _sparkSignals(all, off, true) : _sparkSignalsHA(o, h, l, c, off);
        try { v.hs = _sparkSignalsHA(o, h, l, c, off); } catch (e) {}
        try { var K3 = 90, off3 = Math.max(0, c.length - K3), m200b = _sma(c, 200); v.n90 = {o: o.slice(-K3), h: h.slice(-K3), l: l.slice(-K3), c: c.slice(-K3), m: all.m.slice(-K3), m2: m200b.slice(-K3), hs: _sparkSignalsHA(o, h, l, c, off3)}; } catch (e) {}   // 오늘 살 후보 페이지: 90일 차트 + 신호                // 종목 분석 차트와 같은 하이킨아시 신호 (오늘 살 후보 페이지용)
        try { v.tr = trendParts({closes: c}).join("|"); } catch (e) {}
        try { var tt = _sparkTops(dts, c, h, off); v.tp = tt.out; v.wr = tt.rsi; v.hot = tt.hot; } catch (e) { v.tp = []; }
        try {                                                                  // 1년6개월 보기용: 종목 분석 저점봇 차트와 같은 모양 — 일봉 약 390개 + 200일선
          var K2 = 390, m200 = _sma(c, 200);
          v.w = {o: o.slice(-K2), h: h.slice(-K2), l: l.slice(-K2), c: c.slice(-K2), m: m200.slice(-K2)};
        } catch (e) {}
        try { if (v.w) { var offW = Math.max(0, c.length - 390); v.w.bs = /\.KS$/.test(s) ? _sparkSignals(all, offW, true) : _sparkSignalsHA(o, h, l, c, offW, 520); } } catch (e) {}   // 1년6개월 보기에도 같은 규칙의 ▲▼
        if (isRateEtf(s)) { if (v.w) v.w.bs = []; v.bs = []; v.hs = []; v.tp = []; v.wr = null; v.hot = null; delete v.dv; if (v.n90) v.n90.hs = []; v.rate = 1; }      // 예금 대용 ETF는 매매 신호·다이버 표시 없음
        map[s] = v;
        try { cache.put("spk21_" + s, JSON.stringify(v), _symTtl(s, 1800)); } catch (e) {}
      } catch (e) {}
    });
  }
  return {ok: true, map: map};
}

function _sma(c, L) { var out = [], t = 0; for (var i = 0; i < c.length; i++) { t += c[i]; if (i >= L) t -= c[i - L]; out.push(i + 1 < L ? null : Number((t / L).toFixed(2))); } return out; }
// 차트에 찍는 과거 매수(▲)·매도(▼) 지점 (백테스트로 고른 규칙, 참고용 표시): 전체 시계열에서 매매 상태를 따라가며 계산하고 화면에 보이는 구간만 반환.
// 매수 = (눌림 반등 또는 20봉 고점 돌파) + 20일선·50일선 상승 중 + 종가가 50·200일선 위 / 매도 = 종가가 50일선 −3% 아래 또는 보유 중 고점 대비 ATR×4 하락.
// 결과: [[화면 봉 번호, 1 매수 / 2 매도], ...]  (200일선 계산에 200봉 필요 → 상장 1년 미만이면 표시 없음)
function _sparkSignals(v, off, loose) {
  var out = [], n = v.c.length, m50 = _sma(v.c, 50), m200 = _sma(v.c, 200), atr = [], hold = false, hi = 0, i, k;
  for (i = 0; i < n; i++) { if (i < 14) { atr.push(null); continue; } var t = 0; for (k = i - 13; k <= i; k++) t += Math.max(v.h[k] - v.l[k], Math.abs(v.h[k] - v.c[k - 1]), Math.abs(v.l[k] - v.c[k - 1])); atr.push(t / 14); }
  for (i = loose ? 30 : 200; i < n; i++) {                                   // loose(한국 ETF): 200일선·50일선 조건 없이 20일선 기준 — 하락 중에도 표시
    var h10 = 0, l3 = 1e12, h20 = 0;
    for (k = i - 9; k <= i; k++) if (v.h[k] > h10) h10 = v.h[k];
    for (k = i - 2; k <= i; k++) if (v.l[k] < l3) l3 = v.l[k];
    for (k = i - 20; k < i; k++) if (v.h[k] > h20) h20 = v.h[k];
    var pull = v.c[i] / h10 - 1, green = v.c[i] > v.o[i] && v.c[i] > v.c[i - 1];
    var buy = ((green && pull <= -0.04 && pull >= -0.15 && v.c[i] >= v.m[i] && l3 <= v.m[i] * 1.02) || (v.c[i] > h20 && v.c[i] > v.c[i - 1])) &&
              v.m[i] > v.m[i - 5] && (loose || (v.c[i] > m50[i] && m50[i] > m50[i - 10] && v.c[i] > m200[i]));
    var sell = loose ? (v.c[i] < v.m[i] * 0.97) : (v.c[i] < m50[i] * 0.97 || v.c[i] < hi - 4 * atr[i]);
    if (hold) hi = Math.max(hi, v.c[i]);
    if (!hold && buy) { hold = true; hi = v.c[i]; if (i >= off) out.push([i - off, 1]); }
    else if (hold && sell) { hold = false; if (i >= off) out.push([i - off, 2]); }
  }
  return out;
}

// 🔥 주봉 고점 표시: 주봉 RSI(14) ≥ 80 이고 주봉 고가가 볼린저 상단(20주, 2σ) 이상이면 초고점(2), RSI 70~80이면 약한 고점(1).
// 그 주의 마지막 거래일 봉에 표시 (진행 중인 이번 주 포함). 결과: [[화면 봉 번호, 2 초고점 / 1 약한 고점], ...]
function _sparkTops(dts, c, h, off) {
  var wk = [], wh = [], wi = [], last = "", i, j;
  for (i = 0; i < c.length; i++) {
    var k = botWeekKey(dts[i]);
    if (k === last) { wk[wk.length - 1] = c[i]; wh[wh.length - 1] = Math.max(wh[wh.length - 1], h[i]); wi[wi.length - 1] = i; }
    else { wk.push(c[i]); wh.push(h[i]); wi.push(i); last = k; }
  }
  var m = wk.length, out = [], strong = [];
  if (m < 36) return {out: out, rsi: null, hot: null};
  var g = 0, l = 0, rs = [];
  for (j = 1; j <= 14; j++) { var df = wk[j] - wk[j - 1]; if (df > 0) g += df; else l -= df; }
  g /= 14; l /= 14; rs[14] = l === 0 ? 100 : 100 - 100 / (1 + g / l);
  for (j = 15; j < m; j++) { var d2 = wk[j] - wk[j - 1]; g = (g * 13 + Math.max(d2, 0)) / 14; l = (l * 13 + Math.max(-d2, 0)) / 14; rs[j] = l === 0 ? 100 : 100 - 100 / (1 + g / l); }
  for (j = 20; j < m; j++) {
    if (rs[j] == null || rs[j] < 70) continue;
    var w = wk.slice(j - 19, j + 1), mu = 0, vv = 0; w.forEach(function (x) { mu += x; }); mu /= 20; w.forEach(function (x) { vv += (x - mu) * (x - mu); });
    if (wh[j] >= mu + 2 * Math.sqrt(vv / 19)) { if (rs[j] >= 80) strong.push(j); if (wi[j] >= off) out.push([wi[j] - off, rs[j] >= 80 ? 2 : 1]); }
  }
  // 🚨 보유 종목 경고용: 가장 최근 초고점이 연속 몇 번째인지(5주 안에 이어지면 한 번, 52주 넘게 조용했으면 새로 셈) · 직전 8주 25%↑ 급등이었는지 · 며칠 전인지
  var hot = null;
  if (strong.length) {
    var cnt = 0, prev = -99, ep = null, q;
    for (q = 0; q < strong.length; q++) {
      var jj = strong[q];
      if (jj - prev > 5) { if (jj - prev > 52) cnt = 0; cnt++; ep = {peak: jj, n: cnt}; }
      else if (wh[jj] >= wh[ep.peak]) ep.peak = jj;
      prev = jj; ep.last = jj;
    }
    var ageD = Math.round((new Date(dts[c.length - 1]).getTime() - new Date(dts[wi[ep.last]]).getTime()) / 86400000);
    hot = {n: ep.n, s: (ep.peak >= 8 && wk[ep.peak] / wk[ep.peak - 8] > 1.25) ? 1 : 0, age: ageD};
  }
  return {out: out, rsi: Math.round(rs[m - 1]), hot: hot};
}

// 카드 차트의 ▲▼ — "마지막 신호 매수 · N일 전" 글자와 같은 계산(하이킨아시 색 전환 + 20일선 + 보유 상태)이라 둘이 항상 맞아요
function _sparkSignalsHA(o, h, l, c, off, cap) {
  var n = c.length, N = Math.min(n, cap || 250), st = n - N, d = {opens: o.slice(st), highs: h.slice(st), lows: l.slice(st), closes: c.slice(st)};
  var fl = haSignalFlags(d, calculateHeikinAshi_GAS(d)), out = [];
  for (var i = 0; i < N; i++) {
    var gi = st + i; if (gi < off) continue;
    if (fl.buy[i]) out.push([gi - off, 1]); else if (fl.sell[i]) out.push([gi - off, 2]);
  }
  return out;
}

// 월봉 하이킨아시 미니 차트: 종목 분석의 월봉 하이킨아시와 같은 방식 (야후 월봉 10년 → 이번 달 봉 합치기 → 최근 60개월 → 하이킨아시). 종목별 6시간 저장
function getSparksHM(token, symbols, iv) {
  var wk = iv === "w";
  if (!isRegistered(token)) return {ok: false};
  var list = (symbols || []).map(function (x) { return String(x || "").trim().toUpperCase(); }).filter(function (x) { return /^[A-Z0-9.\-^=]{1,12}$/.test(x); });
  list = list.filter(function (x, i) { return list.indexOf(x) === i; }).slice(0, 24);
  if (!list.length) return {ok: true, map: {}};
  var cache = CacheService.getScriptCache(), map = {}, miss = [];
  list.forEach(function (s) { var hit = cache.get((wk ? "spkhw1_" : "spkhm3_") + s); if (hit) { try { map[s] = JSON.parse(hit); return; } catch (e) {} } miss.push(s); });
  if (miss.length) {
    var resps = [];
    try { resps = _UFA(miss.map(function (s) { return {url: "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(s) + (wk ? "?range=5y&interval=1wk" : "?range=10y&interval=1mo"), muteHttpExceptions: true}; })); } catch (e) {}
    miss.forEach(function (s, i) {
      try {
        if (!resps[i] || resps[i].getResponseCode() !== 200) return;
        var r = JSON.parse(resps[i].getContentText()).chart.result[0], q = r.indicators.quote[0], ts = r.timestamp || [], t = [], o = [], h = [], l = [], c = [];
        for (var k = 0; k < ts.length; k++) { if (q.close[k] == null || q.open[k] == null || q.high[k] == null || q.low[k] == null) continue; o.push(Number(q.open[k])); h.push(Number(q.high[k])); l.push(Number(q.low[k])); c.push(Number(q.close[k])); t.push(ts[k]); }
        _mergeLastPeriod(r.meta && r.meta.dataGranularity, t, o, h, l, c);
        if (c.length < 6) return;
        var NB = wk ? 104 : 120, m10 = _sma(c, wk ? 40 : 10).slice(Math.max(0, c.length - NB));                  // 200일선 ≈ 월봉 10개월 이동평균 (실제 종가 기준)
        var from = Math.max(0, c.length - NB), O = o.slice(from), Hh = h.slice(from), Ll = l.slice(from), C = c.slice(from);
        var ho = [], hh = [], hl = [], hc = [], rd = function (x) { return Number(x.toFixed(2)); };
        for (var z = 0; z < C.length; z++) {
          hc[z] = (O[z] + Hh[z] + Ll[z] + C[z]) / 4; ho[z] = z ? (ho[z - 1] + hc[z - 1]) / 2 : (O[z] + C[z]) / 2;
          hh[z] = Math.max(Hh[z], ho[z], hc[z]); hl[z] = Math.min(Ll[z], ho[z], hc[z]);
        }
        var v = {o: ho.map(rd), h: hh.map(rd), l: hl.map(rd), c: hc.map(rd), m: m10};
        map[s] = v;
        try { cache.put((wk ? "spkhw1_" : "spkhm3_") + s, JSON.stringify(v), 21600); } catch (e) {}
      } catch (e) {}
    });
  }
  return {ok: true, map: map};
}

// RSI(9, 와일더 방식)
function _rsiW(c, L) {
  var out = [], g = 0, l = 0, i;
  for (i = 0; i < c.length; i++) {
    if (i === 0) { out.push(null); continue; }
    var d = c[i] - c[i - 1], up = d > 0 ? d : 0, dn = d < 0 ? -d : 0;
    if (i <= L) { g += up; l += dn; if (i < L) { out.push(null); continue; } g /= L; l /= L; }
    else { g = (g * (L - 1) + up) / L; l = (l * (L - 1) + dn) / L; }
    out.push(l === 0 ? 100 : 100 - 100 / (1 + g / l));
  }
  return out;
}
// 하락 다이버: 가격은 고점을 높였는데 RSI(9) 고점은 3 이상 낮아진 두 피크 (앞 피크 RSI 60 이상, 간격 5~60봉, 마지막 피크는 최근 14봉 안). 세 번 이어지면 3개 반환. 반환은 화면(최근 봉) 기준 번호
function _sparkDiv(h, c, off) {
  var n = c.length, r = _rsiW(c, 9), pv = [], i, q;
  for (i = Math.max(3, off); i < n - 1; i++) {
    if (r[i] == null) continue; var ok = true;
    for (q = i - 3; q <= Math.min(n - 1, i + 3); q++) if (q !== i && h[q] > h[i]) { ok = false; break; }
    if (ok) pv.push(i);
  }
  var good = function (a, b) { return b - a >= 5 && b - a <= 60 && h[b] > h[a] && r[a] != null && r[a] >= 60 && r[b] < r[a] - 3; };
  if (pv.length < 2) return null;
  var b = pv[pv.length - 1]; if (n - 1 - b > 14) return null;
  for (var u = pv.length - 2; u >= 0; u--) {
    var a = pv[u]; if (b - a > 60) break;
    if (good(a, b)) { var pts = [a, b]; for (var w = u - 1; w >= 0; w--) { if (a - pv[w] > 60) break; if (good(pv[w], a)) { pts.unshift(pv[w]); break; } } return pts.map(function (x) { return x - off; }); }
  }
  return null;
}
