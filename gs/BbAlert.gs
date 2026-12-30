// ===== BbAlert.gs : 📉 볼린저 밴드 하단 터치·이탈 알림 (일봉 / 주봉) =====
// 관심·보유·분석 화면에서 종목별·봉 종류별로 켜고 끄는 알림. 10분마다 확인(checkWatchTargets에 같이 물려 있음).
// 볼린저 밴드 = 20개 봉 평균 ± 2 표준편차. 정규장 중에 이번 봉의 가격(저가 포함)이 하단에 닿거나 내려가면 알려줘요.
// 괴리율 = 현재가가 하단에서 얼마나 벗어났는지(%). 하단 아래면 마이너스.
// 단계 알림: 처음 닿을 때 한 번, 그 뒤 괴리율이 -1%, -2%, -3%… 더 깊어질 때마다 한 번씩. 다시 올라와도 같은 단계는 반복하지 않고,
// 밴드 위로 올라와야 처음부터 다시 시작해요.
// 시트 "bbAlert": [token, symbol, state, firedAt, kind]   state: 0 = 밴드 위, 1 = 터치 알림 보냄, 2 = -1% 알림 보냄, 3 = -2% … (깊이+1) / kind: "d" 일봉(빈칸 포함), "w" 주봉
var BB_SHEET = "bbAlert", BB_N = 20, BB_K = 2, BB_MAX = 40, BB_STEP = 1;
var BB_NAME = {d: "일봉", w: "주봉"};

function _bbSheet() {
  var ss = getSheet().getParent(), sh = ss.getSheetByName(BB_SHEET);
  if (!sh) { sh = ss.insertSheet(BB_SHEET); sh.getRange(1, 1, 1, 6).setValues([["token", "symbol", "state", "firedAt", "kind", "manual"]]); }
  return sh;
}
function _bbRows() {
  var sh = _bbSheet(), last = sh.getLastRow();
  return last < 2 ? [] : sh.getRange(2, 1, last - 1, 6).getValues();
}
function _bbKind(v) { return String(v) === "w" ? "w" : "d"; }

// 내가 켜 둔 종목 → {SYMBOL: {d: 1, w: 1}}
function getBbAlerts(token) {
  if (!isRegistered(token)) return {ok: false};
  var me = _dev(token), map = {};
  _bbRows().forEach(function (r) {
    if (!r[0] || !r[1] || _dev(r[0]) !== me) return;
    var s = String(r[1]).toUpperCase(); map[s] = map[s] || {}; map[s][_bbKind(r[4])] = 1;
  });
  return {ok: true, map: map};
}

// 켜기/끄기 (kind: "d" 일봉 / "w" 주봉). 켤 때는 지금 하단 가격을 같이 알려줘요.
function setBbAlert(token, symbol, on, kind) {
  if (kind === "b") {                                      // 분석·추천 화면의 단일 버튼: 일봉+주봉 같이 + 관심 종목에 자동 등록
    var sym = String(symbol || "").trim().toUpperCase(), on2 = on === true || on === "true" || on === 1 || on === "1";
    if (!on2) {
      var mine = _bbMineSymbols(token);
      if (mine[sym]) return {ok: true, on: true, msg: sym + " 은(는) " + (mine[sym] === "h" ? "보유" : "관심") + " 종목이라 알림이 자동으로 켜져 있어요. 끄려면 " + (mine[sym] === "h" ? "보유" : "관심") + " 종목에서 빼세요"};
    } else {
      var wr = null;
      try { wr = addWatch(token, sym, ""); } catch (e) {}
      if (wr && !wr.ok) return wr;                           // 등록 실패(종목 없음·개수 초과 등)면 알림도 켜지 않음
    }
    var a = _setBbOne(token, symbol, on, "d"), b = a.ok ? _setBbOne(token, symbol, on, "w") : a;
    if (!a.ok || !b.ok) return a.ok ? b : a;
    return {ok: true, on: on2, msg: sym + (on2 ? " 관심 종목에 담고 볼린저·거래량 알림을 켰어요 (일봉·주봉)" : " 볼린저·거래량 알림을 껐어요")};
  }
  return _setBbOne(token, symbol, on, kind);
}
// 내 보유(h)·관심(w) 종목 → {SYMBOL: "h"|"w"}
function _bbMineSymbols(token) {
  var me = _dev(token), m = {};
  var hs = getHoldingsSheet(), hl = hs.getLastRow();
  if (hl >= 2) hs.getRange(2, 1, hl - 1, 2).getValues().forEach(function (r) { if (r[0] && _dev(r[0]) === me) m[String(r[1]).toUpperCase()] = "h"; });
  _watchRows().forEach(function (r) { if (r[0] && _dev(r[0]) === me && !m[String(r[1]).toUpperCase()]) m[String(r[1]).toUpperCase()] = "w"; });
  return m;
}
function _setBbOne(token, symbol, on, kind) {
  if (!isRegistered(token)) return {ok: false, msg: "먼저 '알림 받기'로 등록하세요"};
  symbol = String(symbol || "").trim().toUpperCase();
  if (!/^[A-Z0-9.\-]{1,12}$/.test(symbol)) return {ok: false, msg: "티커를 확인하세요"};
  kind = _bbKind(kind);
  on = on === true || on === "true" || on === 1 || on === "1";
  var nm = BB_NAME[kind], info = null;
  if (on) {
    try { info = _bbFetch([symbol], kind)[symbol]; } catch (e) {}
    if (!info) return {ok: false, msg: symbol + " 시세를 가져오지 못했어요. 티커를 확인하거나 잠시 후 다시 해 주세요"};
  }
  var lock = LockService.getScriptLock(); lock.waitLock(10000);
  try {
    var sh = _bbSheet(), rows = _bbRows(), me = _dev(token), mine = 0, found = -1;
    for (var i = 0; i < rows.length; i++) {
      if (rows[i][0] && _dev(rows[i][0]) === me) {
        if (String(rows[i][5]) !== "a") mine++;
        if (String(rows[i][1]).toUpperCase() === symbol && _bbKind(rows[i][4]) === kind) found = i;
      }
    }
    if (!on) {
      if (found >= 0) sh.deleteRow(found + 2);
      return {ok: true, on: false, msg: symbol + " " + nm + " 볼린저 알림을 껐어요"};
    }
    if (found >= 0) return {ok: true, on: true, msg: symbol + " " + nm + " 볼린저 알림이 이미 켜져 있어요"};
    if (mine >= BB_MAX) return {ok: false, msg: "볼린저 알림은 " + BB_MAX + "개까지 켤 수 있어요"};
    var b = _bbBands(info, kind), below = _bbState(b);     // 이미 하단 아래면 지금 단계부터 기록 → 더 깊어질 때부터 알림
    sh.appendRow([token, symbol, below, "", kind, "m"]);
    var m = symbol + " " + nm + " 볼린저 하단 알림을 켰어요";
    if (b) m += " · 하단 $" + b.lower.toFixed(2) + " (괴리율 " + _bbGap(b) + ")";
    if (below) m += "\n지금 이미 하단 아래예요. 괴리율이 " + BB_STEP + "%씩 더 깊어질 때마다 알려드려요";
    return {ok: true, on: true, msg: m};
  } finally { lock.releaseLock(); }
}

// 괴리율 글자: 현재가가 하단보다 얼마나 위/아래인지
// 지금 깊이 단계: 0 = 터치(하단 위에서 저가만 닿음 포함), n = 괴리율이 -n×STEP% 이하. 상태값(state)은 깊이+1
function _bbState(b) { if (!b || !b.touch) return 0; var g = (b.px / b.lower - 1) * 100; return 1 + (g < 0 ? Math.floor(-g / BB_STEP) : 0); }
function _bbGap(b) { var g = (b.px / b.lower - 1) * 100; return (g >= 0 ? "+" : "") + g.toFixed(1) + "%"; }

// 일봉(3개월) 또는 주봉(1년) + 현재가. 반환: {SYM: {closes, lows, ts: [초], px: 현재가}}
function _bbFetch(symbols, kind) {
  var out = {};
  if (!symbols.length) return out;
  var qs = _bbKind(kind) === "w" ? "?range=1y&interval=1wk" : "?range=3mo&interval=1d";
  var resps = _UFA(symbols.map(function (s) {
    return {url: "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(s) + qs, muteHttpExceptions: true};
  }));
  resps.forEach(function (resp, k) {
    try {
      if (resp.getResponseCode() !== 200) return;
      var r = JSON.parse(resp.getContentText()).chart.result[0], q = r.indicators.quote[0], ts = r.timestamp || [];
      var closes = [], lows = [], tss = [], vols = [];
      for (var i = 0; i < ts.length; i++) {
        if (q.close[i] == null) continue;
        vols.push(Number((q.volume && q.volume[i]) || 0)); closes.push(Number(q.close[i])); lows.push(q.low[i] == null ? Number(q.close[i]) : Number(q.low[i])); tss.push(ts[i]);
      }
      _mergeLastPeriod(r.meta && r.meta.dataGranularity, tss, null, null, lows, closes);
      if (closes.length < BB_N) return;
      var px = Number(r.meta && r.meta.regularMarketPrice);
      out[symbols[k]] = {closes: closes, lows: lows, ts: tss, vols: vols.slice(-20), px: px > 0 ? px : closes[closes.length - 1]};
    } catch (e) {}
  });
  return out;
}

// 밴드 계산. 마지막 봉이 이번 봉(일봉=오늘, 주봉=최근 7일 안)이면 그 종가를 현재가로 바꿔서 계산해요(차트와 같은 방식).
// 반환: {px, ma, lower, upper, low(이번 봉 저가), touch(이번 봉 가격·저가가 하단 이하인지)}
function _bbBands(info, kind) {
  if (!info || !info.closes || info.closes.length < BB_N) return null;
  var c = info.closes.slice(), n = c.length, lastTs = info.ts[n - 1], live;
  if (_bbKind(kind) === "w") live = (Date.now() / 1000 - lastTs) < 7 * 86400;
  else {
    var f = function (t) { return _FD(new Date(t * 1000), "America/New_York", "yyyyMMdd"); };
    live = f(lastTs) === f(Date.now() / 1000);
  }
  if (live && info.px > 0) c[n - 1] = info.px;
  var w = c.slice(n - BB_N), sum = 0, i;
  for (i = 0; i < w.length; i++) sum += w[i];
  var ma = sum / BB_N, v = 0;
  for (i = 0; i < w.length; i++) v += (w[i] - ma) * (w[i] - ma);
  var sd = Math.sqrt(v / BB_N), lower = ma - BB_K * sd, upper = ma + BB_K * sd;
  var px = live && info.px > 0 ? info.px : c[n - 1];
  var low = live ? Math.min(px, info.lows[n - 1]) : px;
  return {px: px, ma: ma, lower: lower, upper: upper, low: low, touch: sd > 0 && low <= lower};
}

// 잡주(동전주·거래 적은 종목)는 하단을 이탈해도 회복이 느려서 알림에서 뺌: 주가 $5 미만이거나, 최근 20봉 하루 평균 거래대금이 약 $15M 미만
function _bbJunk(sym, info, kd) {
  if (/\.(KS|KQ)$/i.test(sym)) return false;                 // 한국 종목은 원화라서 이 기준을 쓰지 않음
  if (!info || !info.vols || !info.vols.length) return false;
  var px = info.px > 0 ? info.px : info.closes[info.closes.length - 1];
  if (px < 5) return true;
  var sum = 0; info.vols.forEach(function (v) { sum += v; });
  var perDay = sum / info.vols.length / (_bbKind(kd) === "w" ? 5 : 1) * px;
  return sum > 0 && perDay < 15e6;
}

// 10분마다: 켜 둔 종목이 볼린저 하단에 닿거나 이탈하면 알림 (정규장에서만)
function checkBbAlerts(force) {
  try { _bbSync(); } catch (e) { try { runLog("err", "볼린저 동기화 실패: " + e.message); } catch (e2) {} }
  if (force !== true && _haSession() !== "정규장") return "정규장이 아님";
  var sh = _bbSheet(), rows = _bbRows(), set = {d: {}, w: {}}, any = false;
  rows.forEach(function (r) { if (r[0] && r[1]) { set[_bbKind(r[4])][String(r[1]).toUpperCase()] = 1; any = true; } });
  if (!any) return "볼린저 알림 없음";
  var data = {d: {}, w: {}};
  var wc = CacheService.getScriptCache();
  ["d", "w"].forEach(function (kd) {
    var syms = Object.keys(set[kd]);
    if (kd === "w") {                                                    // 주봉은 장중에 거의 안 바뀌니 종목별로 1시간 저장 (구글 하루 호출 한도 절약)
      var got = {}; try { got = wc.getAll(syms.map(function (x) { return "bbw1_" + x; })); } catch (e) {}
      syms = syms.filter(function (x) { var v = got["bbw1_" + x]; if (v) { try { data.w[x] = JSON.parse(v); return false; } catch (e) {} } return true; });
    }
    for (var k = 0; k < syms.length; k += 40) {
      var part = {};
      try { part = _bbFetch(syms.slice(k, k + 40), kd); } catch (e) {}
      for (var s0 in part) data[kd][s0] = part[s0];
      if (kd === "w") { var put = {}; for (var s1 in part) { try { put["bbw1_" + s1] = JSON.stringify(part[s1]); } catch (e) {} } try { wc.putAll(put, 3600); } catch (e) {} }
    }
  });
  try { var pxm = {}; for (var sd in data.d) pxm[sd] = data.d[sd].px; _pxCachePut(pxm); } catch (e) {}   // 방금 받은 현재가는 다른 알림도 같이 씀
  for (var sw in data.w) {                                               // 저장된 주봉의 현재가·이번 주 저가는 방금 받은 일봉 쪽 값으로 갱신
    var dd = data.d[sw], ww = data.w[sw];
    if (dd && ww && dd.px > 0) { ww.px = dd.px; var li = ww.lows.length - 1; if (li >= 0 && dd.px < ww.lows[li]) ww.lows[li] = dd.px; }
  }
  var cur = _watchCurTokens(), sent = 0, bands = {d: {}, w: {}};
  rows.forEach(function (r, i) {
    if (!r[0] || !r[1]) return;
    var s = String(r[1]).toUpperCase(), kd = _bbKind(r[4]);
    if (!(s in bands[kd])) bands[kd][s] = _bbBands(data[kd][s], kd);
    var b = bands[kd][s]; if (!b) return;
    if (isRateEtf(s)) return;                                         // 예금 대용 ETF는 알림 제외
    if (_bbJunk(s, data[kd][s], kd)) return;                          // 잡주는 알림 제외
    var state = Math.max(0, Math.floor(Number(r[2]) || 0)), now = _bbState(b);
    if (now > state) {
      sh.getRange(i + 2, 3).setValue(now); sh.getRange(i + 2, 4).setValue(new Date());
      var c = cur[_dev(r[0])] || {t: String(r[0]), paused: false};
      if (!c.paused) {
        var below = b.px < b.lower, lv = now - 1;
        sendToToken(c.t, "📉 " + BB_NAME[kd] + " 볼린저 하단 " + (lv >= 1 ? "괴리율 -" + (lv * BB_STEP) + "% 돌파: " : below ? "이탈: " : "터치: ") + s,
          s + " 현재 $" + b.px.toFixed(2) + " · " + BB_NAME[kd] + " 하단 $" + b.lower.toFixed(2) + " · 괴리율 " + _bbGap(b) + " (" + BB_NAME[kd] + " 20선 $" + b.ma.toFixed(2) + " 대비 " + ((b.px / b.ma - 1) * 100).toFixed(1) + "%)\n" +
          "많이 빠진 자리예요. 반등할 수도, 더 빠질 수도 있어서 추세 확인 후 판단하세요.", undefined, _alertChartUrl(s));
        sent++;
      }
    } else if (now === 0 && state > 0) {
      sh.getRange(i + 2, 3).setValue(0);                                  // 밴드 위로 올라옴 → 처음부터 다시
    }
  });
  return "볼린저 알림 " + sent + "건";
}

// 보유·관심 종목 전부에 일봉·주봉 볼린저 알림을 자동으로 맞춰요 (추가하면 생기고, 빼면 사라짐). 사람이 켜고 끌 필요 없음
function _bbSync() {
  var want = {}, tokOf = {};
  var add = function (tk, sym) {
    tk = String(tk || "").trim(); sym = String(sym || "").trim().toUpperCase();
    if (!tk || !/^[A-Z0-9.\-]{1,12}$/.test(sym)) return;
    var d = _dev(tk); ["d", "w"].forEach(function (k) { want[d + "|" + sym + "|" + k] = {t: tk, s: sym, k: k}; });
  };
  var hs = getHoldingsSheet(), hl = hs.getLastRow();
  if (hl >= 2) hs.getRange(2, 1, hl - 1, 2).getValues().forEach(function (r) { add(r[0], r[1]); });
  _watchRows().forEach(function (r) { add(r[0], r[1]); });
  // 직접 켜 둔 볼린저·거래량 알림 종목이 관심 목록에 없으면 관심 종목에 자동으로 넣어줌 (알림 = 관심 종목 규칙)
  try {
    var wsh = _watchSheet(), wcount = {};
    _watchRows().forEach(function (r) { if (r[0]) { var dv = _dev(r[0]); wcount[dv] = (wcount[dv] || 0) + 1; } });
    var addW = [];
    _bbRows().forEach(function (r) {
      if (!r[0] || !r[1] || String(r[5]) === "a") return;
      var dv = _dev(r[0]), sy = String(r[1]).toUpperCase(), kk = dv + "|" + sy + "|d";
      if (want[kk]) return;                                  // 이미 보유·관심에 있음
      if ((wcount[dv] || 0) >= WATCH_MAX) return;
      want[dv + "|" + sy + "|d"] = {t: String(r[0]), s: sy, k: "d"}; want[dv + "|" + sy + "|w"] = {t: String(r[0]), s: sy, k: "w"};
      wcount[dv] = (wcount[dv] || 0) + 1;
      addW.push([String(r[0]), sy, "", "", new Date(), ""]);
    });
    if (addW.length) wsh.getRange(wsh.getLastRow() + 1, 1, addW.length, 6).setValues(addW);
  } catch (e) {}
  var sh = _bbSheet(), rows = _bbRows(), have = {}, del = [];
  rows.forEach(function (r, i) {
    if (!r[0] || !r[1]) { del.push(i + 2); return; }
    var key = _dev(r[0]) + "|" + String(r[1]).toUpperCase() + "|" + _bbKind(r[4]);
    if (have[key] || (!want[key] && String(r[5]) === "a")) del.push(i + 2); else have[key] = 1;
  });
  var lock = LockService.getScriptLock(); lock.waitLock(10000);
  try {
    del.sort(function (a, b) { return b - a; }).forEach(function (rw) { sh.deleteRow(rw); });
    var out = [];
    for (var key in want) if (!have[key]) { var w = want[key]; out.push([w.t, w.s, 0, "", w.k, "a"]); }
    if (out.length) sh.getRange(sh.getLastRow() + 1, 1, out.length, 5).setValues(out);
  } finally { lock.releaseLock(); }
}

// 직접 확인용: 앱스스크립트에서 실행하면 로그에 하단 가격과 괴리율이 나와요
function testBbAlert() {
  ["AAPL", "XOM", "NVDA"].forEach(function (s) {
    ["d", "w"].forEach(function (kd) {
      var d = _bbFetch([s], kd)[s], b = _bbBands(d, kd);
      Logger.log(s + " " + BB_NAME[kd] + " " + (b ? "현재 " + b.px.toFixed(2) + " · 하단 " + b.lower.toFixed(2) + " · 20선 " + b.ma.toFixed(2) + " · 상단 " + b.upper.toFixed(2) + " · 괴리율 " + _bbGap(b) + " · 닿음 " + b.touch : "데이터 없음"));
    });
  });
}


// ===== 추천 탭 '볼린저 이탈' 목록용 =====
// 마지막 봉 기준 괴리율(%) = 현재가가 하단 밴드보다 얼마나 위(+)/아래(-)인지. 데이터가 모자라면 null
function _bbGapOf(closes) {
  var n = closes ? closes.length : 0; if (n < BB_N) return null;
  var w = closes.slice(n - BB_N), sum = 0, i;
  for (i = 0; i < BB_N; i++) sum += w[i];
  var ma = sum / BB_N, v = 0;
  for (i = 0; i < BB_N; i++) v += (w[i] - ma) * (w[i] - ma);
  var sd = Math.sqrt(v / BB_N); if (!(sd > 0)) return null;
  return Number(((closes[n - 1] / (ma - BB_K * sd) - 1) * 100).toFixed(1));
}

// 봉마다 밴드를 계산한 전체 줄. 앞쪽 19개는 null
function _bbSeries(closes) {
  var lo = [], ma = [], up = [], n = closes.length;
  for (var k = 0; k < n; k++) {
    if (k < BB_N - 1) { lo.push(null); ma.push(null); up.push(null); continue; }
    var sum = 0, i;
    for (i = k - BB_N + 1; i <= k; i++) sum += closes[i];
    var m = sum / BB_N, v = 0;
    for (i = k - BB_N + 1; i <= k; i++) v += (closes[i] - m) * (closes[i] - m);
    var sd = Math.sqrt(v / BB_N);
    lo.push(m - BB_K * sd); ma.push(m); up.push(m + BB_K * sd);
  }
  return {lo: lo, ma: ma, up: up};
}

// 종목 차트용: 캔들 + 볼린저 밴드. kind "d" 일봉(최근 90봉) / "w" 주봉(최근 80봉). 10분 캐시
function getBbChart(token, symbol, kind) {
  if (!isRegistered(token)) return {ok: false};
  symbol = String(symbol || "").trim().toUpperCase();
  if (!/^[A-Z0-9.\-]{1,12}$/.test(symbol)) return {ok: false, msg: "티커를 확인하세요"};
  kind = kind === "m" ? "m" : _bbKind(kind);                                   // 차트에서만 월봉(m)도 허용 (알림은 일봉·주봉만)
  var cache = CacheService.getScriptCache(), key = "bbc6_" + symbol + "_" + kind;
  try { var hit = cache.get(key); if (hit) return JSON.parse(hit); } catch (e) {}
  var url = "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(symbol) + (kind === "m" ? "?range=10y&interval=1mo" : kind === "w" ? "?range=10y&interval=1wk" : "?range=5y&interval=1d");
  var resp = _UF(url, {muteHttpExceptions: true});
  if (resp.getResponseCode() !== 200) return {ok: false, msg: symbol + " 차트를 가져오지 못했어요"};
  var r = JSON.parse(resp.getContentText()).chart.result[0], q = r.indicators.quote[0], ts = r.timestamp || [];
  var o = [], h = [], l = [], c = [], t = [], vv = [];
  for (var i = 0; i < ts.length; i++) {
    if (q.close[i] == null || q.open[i] == null || q.high[i] == null || q.low[i] == null) continue;
    o.push(Number(q.open[i])); h.push(Number(q.high[i])); l.push(Number(q.low[i])); c.push(Number(q.close[i])); t.push(ts[i]); vv.push(Number((q.volume && q.volume[i]) || 0));
  }
  _mergeLastPeriod(r.meta && r.meta.dataGranularity, t, o, h, l, c);                 // 야후가 따로 준 '오늘' 봉을 이번 주·달 봉에 합침
  if (c.length < BB_N) return {ok: false, msg: "차트를 그리기엔 데이터가 모자라요"};
  var b = _bbSeries(c), keep = kind === "m" ? 60 : kind === "w" ? 80 : 90, from = Math.max(0, c.length - keep);
  var rd = function (arr) { return arr.slice(from).map(function (x) { return x == null ? null : Number(x.toFixed(2)); }); };
  var out = {ok: true, s: symbol, kind: kind, t: t.slice(from), o: rd(o), h: rd(h), l: rd(l), c: rd(c), lo: rd(b.lo), ma: rd(b.ma), up: rd(b.up), gap: _bbGapOf(c)};
  {                                                                                // 일·주·월봉 모두: 거래량 배수 + 이 종목이 하단 이탈 뒤 하단보다 더 내려간 폭(과거 중앙값)
    var vr = [], k, s20;
    for (k = 0; k < c.length; k++) { if (k < 20) { vr.push(null); continue; } s20 = 0; for (var j = k - 20; j < k; j++) s20 += vv[j]; vr.push(s20 > 0 ? Math.round(vv[k] / (s20 / 20) * 10) / 10 : null); }
    out.vr = vr.slice(from); out.v = vv.slice(from).map(function (x) { return Math.round(x); });
    var drops = [], prev = false, lastEv = -99;
    var HZ = kind === "m" ? 6 : kind === "w" ? 13 : 60, GP = kind === "d" ? 10 : kind === "w" ? 4 : 3;
    for (k = 0; k < c.length - HZ; k++) {
      var bl = b.lo[k] != null && b.lo[k] > 0 && c[k] < b.lo[k];
      if (bl && !prev && k - lastEv >= GP) { lastEv = k; var mn = Infinity; for (var m2 = k + 1; m2 <= k + HZ; m2++) mn = Math.min(mn, l[m2]); drops.push(Math.min(0, mn / b.lo[k] - 1)); }
      prev = bl;
    }
    if (drops.length >= (kind === "m" ? 3 : 5)) { drops.sort(function (x, y) { return x - y; }); out.dn = drops.length; out.dm = Math.round(drops[Math.floor(drops.length / 2)] * 1000) / 1000; out.d75 = Math.round(drops[Math.floor(drops.length * 0.25)] * 1000) / 1000; }
  }
  if (kind === "d") { try { _safeZone(out, symbol, t, c, from); } catch (e) {} }
  try { cache.put(key, JSON.stringify(out), 600); } catch (e) {}
  return out;
}

// 🟢 안전 구간: 200일선 위 · 200일선 상승 · 1년 고점 -10% 이내 · 과열 아님(RSI<70, 20일선 +8% 이내) · 시장(미국 SPY / 한국 KODEX200)이 200일선 위
// 과거 시험에서 전부 충족한 자리는 60일 안에 -15% 이하로 빠진 비율이 약 5%(아닌 자리 10~20%). 오를 확률이 아니라 크게 빠질 확률이 낮은 자리를 가리킴.
function _mktRegime(sym, tz) {
  var cache = CacheService.getScriptCache(), key = "mkr1_" + sym;
  try { var hit = cache.get(key); if (hit) return JSON.parse(hit); } catch (e) {}
  var resp = _UF("https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(sym) + "?range=2y&interval=1d", {muteHttpExceptions: true});
  if (resp.getResponseCode() !== 200) return null;
  var d = processYahooData(JSON.parse(resp.getContentText())); if (!d || d.closes.length < 230) return null;
  var ds = [], fl = "", sum = 0;
  for (var i = 0; i < d.closes.length; i++) {
    sum += d.closes[i]; if (i >= 200) sum -= d.closes[i - 200];
    if (i >= 199) { ds.push(_FD(new Date(d.timestamps[i] * 1000), tz, "yyyy-MM-dd")); fl += d.closes[i] > sum / 200 ? "1" : "0"; }
  }
  var out = {d: ds, f: fl};
  try { cache.put(key, JSON.stringify(out), 21600); } catch (e) {}
  return out;
}
function _safeZone(out, symbol, t, c, from) {
  var n = c.length; if (n < 70) return;                                              // 신규 상장은 데이터가 짧아 200일선 조건을 빼고 판정
  var kr = /\.(KS|KQ)$/.test(symbol), tz = kr ? "Asia/Seoul" : "America/New_York";
  var mk = null; try { mk = _mktRegime(kr ? "069500.KS" : "SPY", tz); } catch (e) {}
  var m200 = [], m20 = [], s2 = 0, s20 = 0, i, j;
  for (i = 0; i < n; i++) {
    s2 += c[i]; if (i >= 200) s2 -= c[i - 200]; m200.push(i >= 199 ? s2 / 200 : null);
    s20 += c[i]; if (i >= 20) s20 -= c[i - 20]; m20.push(i >= 19 ? s20 / 20 : null);
  }
  var up = 0, dn = 0, rsi = [];
  for (i = 0; i < n; i++) {
    var df = i ? c[i] - c[i - 1] : 0, u = df > 0 ? df : 0, w = df < 0 ? -df : 0;
    up = up * 13 / 14 + u / 14; dn = dn * 13 / 14 + w / 14; rsi.push(100 - 100 / (1 + up / (dn + 1e-12)));
  }
  var zn = [], zs = [], last = null;                                                 // zs = 그날 점수(0~4), 조건 4개를 다 알 때만
  for (i = from; i < n; i++) {
    if (i < 60) { zn.push(0); zs.push(null); continue; }
    var hi = 0; for (j = Math.max(0, i - 249); j <= i; j++) if (c[j] > hi) hi = c[j];
    var a = m200[i] == null ? null : c[i] > m200[i], b = (m200[i] == null || i < 220 || m200[i - 20] == null) ? null : m200[i] > m200[i - 20];
    var d = c[i] / hi - 1 >= -0.10, m = null;
    if (mk) {
      var key = _FD(new Date(t[i] * 1000), tz, "yyyy-MM-dd"), lo = 0, hi2 = mk.d.length - 1, ix = -1;
      while (lo <= hi2) { var md = (lo + hi2) >> 1; if (mk.d[md] <= key) { ix = md; lo = md + 1; } else hi2 = md - 1; }
      if (ix >= 0) m = mk.f.charAt(ix) === "1";
    }
    var cs = [a, b, d, m], bad = 0, kn = 0, q;                                     // 조건 4개 (과열 조건은 뺌: 백테스트에서 과열일 때 오히려 평균이 높고 낙폭 차이도 작았음)
    for (q = 0; q < 4; q++) { if (cs[q] !== null) kn++; if (cs[q] === false) bad++; }
    zn.push(bad === 0 ? 1 : (bad <= 2 && kn - bad >= 2 ? 2 : 0)); last = {a: a, b: b, d: d, m: m}; zs.push(kn === 4 ? 4 - bad : null);     // 1=안전 2=주의 0=위험
  }
  out.zn = zn; out.zs = zs; if (last) out.zc = last;
}


// ===== 볼린저 하단 이탈 뒤 성적 (과거 통계) =====
// 이탈 첫 봉(밴드 위 → 아래로 내려온 봉)의 종가를 사서 h봉 뒤 종가로 팔았다면 얼마였는지. 이탈이 이어지는 동안은 한 번으로 셈.
// 반환: {n: 기준 기간 횟수, sc: 점수, p: 기준 기간, h: {기간: [횟수, 평균%, 승률%, 최악%]}}
// 점수 = 기준 기간 평균수익(%) × 횟수/(횟수+3) → 횟수가 적으면 깎아서 우연히 좋았던 종목이 위로 오지 않게 함
function _bbStats(closes, hs, primary) {
  var n = closes ? closes.length : 0; if (n < BB_N + 5) return null;
  var ser = _bbSeries(closes), ev = [], prev = false, k;
  for (k = 0; k < n; k++) {
    var below = ser.lo[k] != null && closes[k] < ser.lo[k];
    if (below && !prev) ev.push(k);
    prev = below;
  }
  var r1 = function (x) { return Math.round(x * 10) / 10; }, out = {h: {}, p: primary, n: 0, sc: null};
  hs.forEach(function (h) {
    var rs = [];
    ev.forEach(function (e) { if (e + h < n) rs.push((closes[e + h] / closes[e] - 1) * 100); });
    if (!rs.length) return;
    var sum = 0, win = 0, worst = Infinity;
    rs.forEach(function (x) { sum += x; if (x > 0) win++; if (x < worst) worst = x; });
    out.h[h] = [rs.length, r1(sum / rs.length), Math.round(win / rs.length * 100), r1(worst)];
  });
  var pr = out.h[primary];
  if (pr) { out.n = pr[0]; out.sc = r1(pr[1] * pr[0] / (pr[0] + 3)); }
  return out;
}

// 종목 '자기 자신'의 과거 이탈 깊이 기준 통계 (주봉 10년 권장).
// 반환: {n: 과거 이탈한 주 수, med: 중앙 깊이%, p75, p90, max, cur: 지금 깊이%, pct: 지금보다 얕았던 비율(%), rec: 역대 기록 갱신 여부}
// 깊이 = 하단 대비 얼마나 아래인지(양수). 하단이 0 이하면 괴리율이 의미 없어 건너뜀.
function _bbOwn(closes) {
  var n = closes ? closes.length : 0; if (n < BB_N + 20) return null;
  var ser = _bbSeries(closes), deps = [], k, cur = null;
  for (k = 0; k < n; k++) {
    var lo = ser.lo[k]; if (lo == null || !(lo > 0)) continue;
    if (closes[k] < lo) { var d = -(closes[k] / lo - 1) * 100; deps.push(d); if (k === n - 1) cur = d; }
  }
  if (cur == null || deps.length < 5) return null;
  var past = deps.slice(0, deps.length - 1), s = past.slice().sort(function (a, b) { return a - b; });
  var q = function (p) { return s.length ? s[Math.min(s.length - 1, Math.floor(p * s.length))] : 0; };
  var le = 0; past.forEach(function (x) { if (x <= cur) le++; });
  var r1 = function (x) { return Math.round(x * 10) / 10; };
  return {n: past.length, med: r1(q(0.5)), p75: r1(q(0.75)), p90: r1(q(0.9)), max: r1(s.length ? s[s.length - 1] : 0), cur: r1(cur),
          pct: past.length ? Math.round(le / past.length * 100) : 0, rec: !!(s.length && cur > s[s.length - 1])};
}
