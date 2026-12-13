// ===== 🤖 봇 따라가기 =====
// 실제 주문은 안 나가요. 내 '보유 종목' 목록을 봇 신호에 맞춰 자동으로 고치고, 푸시로 알려줘요.
//  · 종목별 켜기: 그 종목에 매도 신호가 뜨면 보유 목록에서 자동으로 정리(친구 알림 없이) + 알림
//  · 추천 자동 편입 켜기: 오늘 매수 신호가 뜬 추천 종목을 보유 목록에 자동으로 넣고(현재가=평단), 이후 매도 신호가 뜨면 같이 정리
// 매일 추천 계산(아침 7시경)이 끝날 때 한 번 돌아요. 신호가 일봉 기준이라 하루 한 번이면 충분해요.
var BOTF_SHEET = "BotFollowMe";
var BOTF_REC = "*REC*";
var BOTF_CAP = "*CAP*";    // 사용자가 정한 봇 편입 종목 수 상한 (src 칸에 숫자 저장)
var BOTF_MAX_NEW = 2;       // 하루에 새로 넣는 추천 종목 수 상한
var BOTF_MAX_BOT = 5;       // 봇이 넣어 둔 종목 총 상한


// 다우 이론식 매도: 산 뒤 새로 생긴 스윙 저점(앞뒤 k봉보다 낮은 저점, k봉 뒤에 확정)을 손절선으로 올려 가다가 종가가 그 선 아래로 내려가면 매도.
// 백테스트(tools/swing_exit_bt.py, k=8, 우량주 86개): 승률 41.7%·평균 +5.8%·평균 보유 64일 (예전 하이킨아시 음봉 2연속: 승률 38%·평균 +0.2%). 이길 때 크게 먹는 방식이라 3번 중 2번은 져요.
// i0 = 산 날의 인덱스. 반환 {hit: 처음 이탈한 인덱스 또는 -1, stop: 지금 손절선}
function swingExit(lows, closes, i0, k) {
  var n = closes.length, stop = Infinity, q;
  for (q = Math.max(0, i0 - 9); q <= i0; q++) if (lows[q] < stop) stop = lows[q];      // 처음 손절선 = 산 날까지 10봉 최저
  for (var j = i0 + 1; j < n; j++) {
    var p = j - k;
    if (p > i0 && p - k >= 0) { var mn = Infinity; for (q = p - k; q <= p + k; q++) if (lows[q] < mn) mn = lows[q]; if (lows[p] === mn && lows[p] > stop) stop = lows[p]; }
    if (closes[j] < stop) return {hit: j, stop: stop};
  }
  return {hit: -1, stop: stop};
}

// 1234 매수 + 하이킨아시 음봉 구간 저점 갱신 매도: 첫 손절선 = 1234의 첫 바닥(없으면 10봉 최저). 음봉 구간이 끝나 양봉이 뜨면 그 구간의 최저점이 손절선보다 높을 때 손절선을 올림. 종가가 손절선 아래면 매도.
// 백테스트(tools/ha_low_exit_bt.py, 우량주 86개): 승률 42.5%·평균 +1.7%·평균 보유 23일 / 무작위 종목 35%·+1.4% (손실 큰 종목 있음)
function haLowExit(o, h, l, c, i0) {
  var g = botHaGreen(o, h, l, c), n = c.length, w = botW1234(g, l, i0), stop = Infinity, q;
  if (w) stop = w.l1; else for (q = Math.max(0, i0 - 9); q <= i0; q++) if (l[q] < stop) stop = l[q];
  var runmin = null;
  for (var j = i0 + 1; j < n; j++) {
    if (!g[j]) runmin = runmin == null ? l[j] : Math.min(runmin, l[j]);
    else if (runmin != null) { if (runmin > stop) stop = runmin; runmin = null; }
    if (c[j] < stop) return {hit: j, stop: stop};
  }
  return {hit: -1, stop: stop};
}

function _bfSheet() {
  var ss = getSheet().getParent(), sh = ss.getSheetByName(BOTF_SHEET);
  if (!sh) { sh = ss.insertSheet(BOTF_SHEET); sh.getRange(1, 1, 1, 4).setValues([["token", "key", "src", "since"]]); }
  _bfMigrate(ss);
  return sh;
}
// 한 번만: 예전에 이름이 겹쳤을 때 "BotFollow" 시트에 잘못 저장된 기존 봇 시뮬레이션 기록을 원래 시트("bot")로 돌려놓고 비움
function _bfMigrate(ss) {
  try {
    var props = PropertiesService.getScriptProperties();
    if (props.getProperty("BF_MIGRATED")) return;
    props.setProperty("BF_MIGRATED", "1");
    var old = ss.getSheetByName("BotFollow"); if (!old) return;
    var last = old.getLastRow(); if (last < 2) return;
    var rows = old.getRange(2, 1, last - 1, 2).getValues(), mine = _botLoadAll(), moved = 0;
    rows.forEach(function (r) {
      try { if (/^(w|d|m|v)_(state|eq|log|closed)$/.test(String(r[0])) && !(r[0] in mine)) { mine[r[0]] = JSON.parse(String(r[1])); moved++; } } catch (e) {}
    });
    if (moved) _botSaveAll(mine);
    old.getRange(2, 1, last - 1, Math.max(2, old.getLastColumn())).clearContent();
  } catch (e) { try { runLog("err", "봇 시트 정리 실패: " + e.message); } catch (e2) {} }
}
function _bfCap(v) { v = Number(v); return v === 3 || v === 5 || v === 10 ? v : BOTF_MAX_BOT; }
function setBotCap(token, n) {
  if (!isRegistered(token)) return {ok: false, msg: "먼저 '알림 받기'로 등록하세요"};
  n = _bfCap(n);
  var lock = LockService.getScriptLock(); lock.waitLock(10000);
  try {
    var me = _dev(token), sh = _bfSheet(), last = sh.getLastRow(), at = -1;
    if (last >= 2) { var v = sh.getRange(2, 1, last - 1, 2).getValues(); for (var i = 0; i < v.length; i++) if (v[i][0] && _dev(v[i][0]) === me && String(v[i][1]) === BOTF_CAP) { at = i + 2; break; } }
    if (at > 0) sh.getRange(at, 3).setValue(n); else sh.appendRow([token, BOTF_CAP, n, _FD(new Date(), "Asia/Seoul", "yyyy-MM-dd")]);
  } finally { lock.releaseLock(); }
  return {ok: true, cap: n};
}
// 봇이 한 일(정리·편입) 기록: 앱을 켜면 "오늘 봇이 정리했어요" 카드로 보여줘요
function _bfLog(token, kind, sym, px) {
  try {
    var ss = getSheet().getParent(), sh = ss.getSheetByName("BotFollowLog");
    if (!sh) { sh = ss.insertSheet("BotFollowLog"); sh.getRange(1, 1, 1, 5).setValues([["token", "ts", "kind", "sym", "px"]]); }
    sh.appendRow([token, Date.now(), kind, sym, Number(px) || 0]);
  } catch (e) {}
}
function _bfLogOf(token) {
  var out = [];
  try {
    var sh = getSheet().getParent().getSheetByName("BotFollowLog"); if (!sh) return out;
    var last = sh.getLastRow(); if (last < 2) return out;
    var me = _dev(token), cut = Date.now() - 3 * 86400000;
    sh.getRange(Math.max(2, last - 200), 1, last - Math.max(2, last - 200) + 1, 5).getValues().forEach(function (r) {
      if (r[0] && _dev(r[0]) === me && Number(r[1]) >= cut) out.push({id: String(r[1]) + r[3] + r[2], k: String(r[2]), s: String(r[3]), p: Number(r[4]), d: _FD(new Date(Number(r[1])), "Asia/Seoul", "M/d")});
    });
  } catch (e) {}
  return out.slice(-8);
}
function getBotFollow(token) {
  if (!isRegistered(token)) return {ok: false};
  var me = _dev(token), sh = _bfSheet(), last = sh.getLastRow(), syms = {}, rec = false, cap = BOTF_MAX_BOT;
  if (last >= 2) sh.getRange(2, 1, last - 1, 3).getValues().forEach(function (r) {
    if (!r[0] || _dev(r[0]) !== me) return;
    if (String(r[1]) === BOTF_REC) rec = true; else if (String(r[1]) === BOTF_CAP) cap = _bfCap(r[2]); else syms[String(r[1])] = String(r[2] || "own");
  });
  return {ok: true, rec: rec, syms: syms, cap: cap, log: _bfLogOf(token)};
}
function setBotFollow(token, key, on, src) {
  if (!isRegistered(token)) return {ok: false, msg: "먼저 '알림 받기'로 등록하세요"};
  key = String(key || "").trim().toUpperCase();
  if (key !== BOTF_REC && !/^[A-Z0-9.\-]{1,10}$/.test(key)) return {ok: false, msg: "티커 형식이 올바르지 않아요"};
  var lock = LockService.getScriptLock(); lock.waitLock(10000);
  try {
    var me = _dev(token), sh = _bfSheet(), last = sh.getLastRow(), at = -1;
    if (last >= 2) { var v = sh.getRange(2, 1, last - 1, 2).getValues(); for (var i = 0; i < v.length; i++) if (v[i][0] && _dev(v[i][0]) === me && String(v[i][1]) === key) { at = i + 2; break; } }
    if (on && at < 0) sh.appendRow([token, key, src || "own", _FD(new Date(), "Asia/Seoul", "yyyy-MM-dd")]);
    else if (!on && at > 0) sh.deleteRow(at);
  } finally { lock.releaseLock(); }
  return {ok: true, on: !!on};
}

// 추천 계산이 끝난 뒤 호출. out = refreshPicks 결과
function botFollowRun(out) {
  var sh = _bfSheet(), last = sh.getLastRow(); if (last < 2) return 0;
  var rows = sh.getRange(2, 1, last - 1, 4).getValues(), byTok = {};
  rows.forEach(function (r) { if (!r[0]) return; var d = _dev(r[0]); (byTok[d] = byTok[d] || {t: String(r[0]), rec: false, cap: BOTF_MAX_BOT, syms: {}, since: {}}); if (String(r[1]) === BOTF_REC) byTok[d].rec = true; else if (String(r[1]) === BOTF_CAP) byTok[d].cap = _bfCap(r[2]); else { byTok[d].syms[String(r[1])] = String(r[2] || "own"); byTok[d].since[String(r[1])] = r[3] instanceof Date ? _FD(r[3], "Asia/Seoul", "yyyy-MM-dd") : String(r[3] || ""); } });
  var hs = getHoldingsSheet(), hl = hs.getLastRow(), hold = {};
  if (hl >= 2) hs.getRange(2, 1, hl - 1, 2).getValues().forEach(function (r) { if (r[0] && r[1]) { var d = _dev(r[0]); (hold[d] = hold[d] || {})[String(r[1]).toUpperCase()] = 1; } });
  var cur = _watchCurTokens(), acted = 0;
  // 1) 따라가는 종목들의 지금 신호 계산 (종목당 야후 1회)
  var need = {};
  Object.keys(byTok).forEach(function (d) { Object.keys(byTok[d].syms).forEach(function (s) { need[s] = 1; }); });
  var list = Object.keys(need), st = {};
  for (var i = 0; i < list.length; i += 40) {
    var part = list.slice(i, i + 40), resps;
    try { resps = _UFA(part.map(function (s) { return {url: "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(s) + "?range=1y&interval=1d", muteHttpExceptions: true}; })); } catch (e) { continue; }
    part.forEach(function (s, j) {
      try {
        if (resps[j].getResponseCode() !== 200) return;
        var d = processYahooData(JSON.parse(resps[j].getContentText())), n = d.closes.length;
        var g = getSignalState(d, calculateHeikinAshi_GAS(d));
        st[s] = {type: g ? g.type : null, p: d.closes[n - 1], op: d.opens, hi: d.highs, lo: d.lows, cl: d.closes, ts: d.timestamps};
      } catch (e) {}
    });
  }
  var msgs = {};   // d → 줄 목록
  var say = function (d, line) { (msgs[d] = msgs[d] || []).push(line); };
  // 2) 매도 신호 → 보유에서 정리
  Object.keys(byTok).forEach(function (d) {
    var b = byTok[d];
    Object.keys(b.syms).forEach(function (s) {
      try {
        if (!(hold[d] && hold[d][s])) { setBotFollow(b.t, s, false); delete b.syms[s]; return; }     // 이미 직접 정리한 종목
        if (!st[s]) return;
        var sd = b.since[s], t0 = sd ? Date.parse(sd + "T00:00:00+09:00") / 1000 : 0, i0 = st[s].ts.length - 1;
        for (var q = 0; q < st[s].ts.length; q++) if (st[s].ts[q] >= t0 - 43200) { i0 = q; break; }
        var sw = haLowExit(st[s].op, st[s].hi, st[s].lo, st[s].cl, i0);                      // 하이킨아시 음봉 저점을 올려 가다 종가가 깨면 정리
        if (sw.hit < 0) return;
        var rm = removeHolding(b.t, s, true);
        if (rm && rm.ok) { setBotFollow(b.t, s, false); delete b.syms[s]; if (hold[d]) delete hold[d][s]; acted++; _bfLog(b.t, "sell", s, st[s].p); say(d, "🔴 " + s + " 새 저점 이탈 → 보유에서 정리 ($" + st[s].p.toFixed(2) + ")"); }
      } catch (e) {}
    });
  });
  // 3) 추천 자동 편입: 오늘 매수 신호가 뜬 종목
  // 편입 조건(눌림목): 장기 추세 상승 + 일봉 RSI14 35 미만 (백테스트: 우량주 트레일링 -15%에서 승률 55.6%·평균 +6.3%, 하이킨아시 신호 편입은 승률 35%·평균 +1.5%)
  // (예전 조건: 오늘 매수 신호 + 단기·중기·장기 추세가 모두 상승 (백테스트: 중기·장기 상승 안에서도 단기 횡보 진입은 평균 -0.1%, 단기 상승은 +0.6%라 횡보는 거름))
  // 편입 조건: 1234(W자) 4번 봉이 오늘 뜬 종목 (후보: 추천 목록 중 junk·52주 고점 40% 밖 제외, 상위 80개만 야후로 확인)
  var cand = (out && out.items || []).filter(function (x) { return !x.lt && !x.jk && (x.d52 || 0) <= 40; })
    .sort(function (a, b) { return (b.sc || 0) - (a.sc || 0); }).slice(0, 80), buys = [];
  for (var ci = 0; ci < cand.length; ci += 40) {
    var cp = cand.slice(ci, ci + 40), cr;
    try { cr = _UFA(cp.map(function (x) { return {url: "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(x.s) + "?range=1y&interval=1d", muteHttpExceptions: true}; })); } catch (e) { continue; }
    cp.forEach(function (x, j) {
      try {
        if (cr[j].getResponseCode() !== 200) return;
        var dd = processYahooData(JSON.parse(cr[j].getContentText())), nn = dd.closes.length;
        var w = botW1234(botHaGreen(dd.opens, dd.highs, dd.lows, dd.closes), dd.lows, nn - 1);
        if (w) buys.push({s: x.s, p: x.p, risk: (dd.closes[nn - 1] / w.l1 - 1) * 100});
      } catch (e) {}
    });
  }
  buys.sort(function (a, b) { return a.risk - b.risk; });
  Object.keys(byTok).forEach(function (d) {
    var b = byTok[d]; if (!b.rec) return;
    var nBot = Object.keys(b.syms).filter(function (s) { return b.syms[s] === "bot"; }).length, added = 0;
    for (var k = 0; k < buys.length && added < (b.cap >= 10 ? 4 : BOTF_MAX_NEW) && nBot < b.cap; k++) {
      var x = buys[k], s = String(x.s).toUpperCase();
      if (hold[d] && hold[d][s]) continue;
      try {
        var ad = addHolding(b.t, s, x.p);
        if (ad && ad.ok) { setBotFollow(b.t, s, true, "bot"); (hold[d] = hold[d] || {})[s] = 1; added++; nBot++; acted++; _bfLog(b.t, "buy", s, x.p); say(d, "🟢 " + s + " 1234(W자) 매수 → 보유에 추가 ($" + Number(x.p).toFixed(2) + ")"); }
      } catch (e) {}
    }
  });
  // 4) 알림
  Object.keys(msgs).forEach(function (d) {
    try {
      var c = cur[d] || {t: byTok[d].t, paused: false}; if (c.paused) return;
      sendToToken(c.t, "🤖 봇 따라가기 · " + msgs[d].length + "건", msgs[d].join("\n") + "\n(보유 목록만 바뀌었어요. 실제 주문은 직접 하세요)");
    } catch (e) {}
  });
  return acted;
}
