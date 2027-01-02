// ===== 🤖 봇 따라가기 =====
// 실제 주문은 안 나가요. 내 '보유 종목' 목록을 봇 신호에 맞춰 자동으로 고치고, 푸시로 알려줘요.
//  · 종목별 켜기: 그 종목에 매도 신호가 뜨면 보유 목록에서 자동으로 정리(친구 알림 없이) + 알림
//  · 추천 자동 편입 켜기: 오늘 매수 신호가 뜬 추천 종목을 보유 목록에 자동으로 넣고(현재가=평단), 이후 매도 신호가 뜨면 같이 정리
//    매수: S&P500이 200일선 위일 때만 · 월봉 음봉 제외 · 6개월 많이 오른 순. 매도: +25%에 절반 알림, 주 마감 종가가 200일선 아래면 정리 (tools/rec_fix4.py 의 D안)
// 매일 추천 계산(아침 7시경)이 끝날 때 한 번 돌아요. 신호가 일봉 기준이라 하루 한 번이면 충분해요.
var BOTF_SHEET = "BotFollowMe";
var BOTF_REC = "*REC*";
var BOTF_MOM = "*MOM*";   // 모멘텀 방식 자동 매수 켜기
var BOTF_LONG = "*LONG*"; // 🐢 장기 매수 봇 켜기 (7SMMA가 200일선을 뚫을 때 사서 55일 저가를 깨면 정리)
var BOTF_MAX_LONG = 3;      // 장기 봇 편입 종목 상한
var BOTF_MAX_LONG_NEW = 1;  // 하루에 새로 넣는 장기 종목 수 상한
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

// 20선 기울기 방식: 20일선이 5일 전보다 1% 이상 올라서는 첫 날 = 매수(단, 200일선 위 + 200일선이 20일 전보다 우상향인 종목만), 20일선이 5일 전보다 내려가면 = 매도. 20선이 평평한 횡보는 기울기가 안 서서 매수가 안 떠요.
// 백테스트(tools/all_up_bt.py, 상승추세 종목만): 우량주 승률 44.6%·평균 +2.3%·보유 34일 / 무작위 상장 종목 37.4%·+0.8% (예전 1234+HA저점갱신: 42.8%·+1.2% / 무작위 35%·-0.6%)
function sma20Slope(c, i) {
  if (i < 25) return null;
  var a = 0, b = 0, q;
  for (q = i - 19; q <= i; q++) a += c[q];
  for (q = i - 24; q <= i - 5; q++) b += c[q];
  return (a / b - 1) * 100;
}
// 초이피니스 지수(CHOP, 30일): 높을수록 방향 없이 출렁이는 횡보. 백테스트(128종목): 50 이하만 사면 승률 41.9→43.9%, 평균 +1.85→+2.49%, 신호는 46%만 남음
function chop30(d, i) {
  if (!d || !d.highs || !d.lows || i < 31) return null;
  var tr = 0, hh = -Infinity, ll = Infinity, q;
  for (q = i - 29; q <= i; q++) { tr += Math.max(d.highs[q] - d.lows[q], Math.abs(d.highs[q] - d.closes[q - 1]), Math.abs(d.lows[q] - d.closes[q - 1])); hh = Math.max(hh, d.highs[q]); ll = Math.min(ll, d.lows[q]); }
  if (!(hh > ll) || !(tr > 0)) return null;
  return 100 * Math.log(tr / (hh - ll)) / Math.log(30);
}
// 지난 130거래일(약 6개월) 종가를 로그로 직선 맞춤 → 연 환산 기울기(%). 우상향 정도를 숫자로
function trend130(c, i) {
  var n = 130, sx = 0, sy = 0, sxy = 0, sxx = 0, k, y;
  if (i < n) return null;
  for (k = 0; k < n; k++) { y = Math.log(c[i - n + 1 + k]); sx += k; sy += y; sxy += k * y; sxx += k * k; }
  var b = (n * sxy - sx * sy) / (n * sxx - sx * sx);
  return b * 252 * 100;
}
function slopeBuyNow(c, i, d) {
  if (i < 225) return false;
  var tr = trend130(c, i); if (tr == null || tr < 10) return false;                         // 6개월 추세가 연 10% 이상 우상향이어야 함 (하락 종목은 안 삼)
  if (!d || !d.highs || !d.lows || i < 249) return false;                                   // 1년(250일) 박스폭 60% 이상: 1년 동안 가격이 거의 안 움직인 장기 횡보 종목은 안 삼
  var bh = -Infinity, bl = Infinity, bq;
  for (bq = i - 249; bq <= i; bq++) { if (d.highs[bq] > bh) bh = d.highs[bq]; if (d.lows[bq] < bl) bl = d.lows[bq]; }
  if (bl <= 0 || (bh / bl - 1) * 100 < 60) return false;
  if (d && !d._noChop) { var ch = chop30(d, i); if (ch != null && ch > 50) return false; }                 // 횡보(방향 없이 출렁임)면 매수 안 함
  var s1 = sma20Slope(c, i), s0 = sma20Slope(c, i - 1);
  if (s1 == null || s0 == null || s1 < 1 || s0 >= 1) return false;
  var m = 0, m0 = 0, q;
  for (q = i - 199; q <= i; q++) m += c[q];
  for (q = i - 219; q <= i - 20; q++) m0 += c[q];
  return c[i] > m / 200 && m / 200 > m0 / 200;
}

// 🐢 장기 매수 (주봉): 주봉 7SMMA(스무딩 이동평균)가 40주선(=200일선)을 아래에서 위로 처음 뚫은 주. 횡보지수 50 이하 · 1년 박스폭 50% 이상 · 그 주 주봉 하이킨아시가 음봉이 아님
// 마감된 주봉만 써요 (월~목에는 지난주까지, 금요일부터는 이번 주 포함). 백테스트(128종목 2015~, tools/gc_cases.py): 55일 저가 이탈로 청산하는 장기 보유
function longBuyNow(c, i, d) {
  if (!d || !d.highs || !d.lows || !d.opens || !d.timestamps || i < 249) return false;
  var wk = [], key = -1, q, dow;
  for (q = 0; q <= i; q++) {
    var k = Math.floor((d.timestamps[q] / 86400 + 3) / 7);
    if (k !== key) { wk.push({o: d.opens[q], h: d.highs[q], l: d.lows[q], c: c[q]}); key = k; }
    else { var w = wk[wk.length - 1]; if (d.highs[q] > w.h) w.h = d.highs[q]; if (d.lows[q] < w.l) w.l = d.lows[q]; w.c = c[q]; }
  }
  dow = new Date(d.timestamps[i] * 1000).getUTCDay();
  if (dow >= 1 && dow <= 4) wk.pop();                                                       // 이번 주가 아직 안 끝났으면 지난주까지만
  var n = wk.length; if (n < 45) return false;
  var sm = [], a = 0, m4 = [];
  for (q = 0; q < 7; q++) a += wk[q].c; a /= 7; sm[6] = a;
  for (q = 7; q < n; q++) { a = (a * 6 + wk[q].c) / 7; sm[q] = a; }
  var avg40 = function (e) { var x = 0; for (var y = e - 39; y <= e; y++) x += wk[y].c; return x / 40; };
  var L = n - 1;
  if (!(sm[L] > avg40(L) && sm[L - 1] <= avg40(L - 1))) return false;                       // 이번에 처음 7SMMA가 40주선 위로
  if (n >= 52 && avg40(L) / avg40(L - 10) - 1 < -0.03) return false;
  if (n >= 76 && avg40(L - 10) / avg40(L - 36) - 1 > 0.02 && avg40(L) / avg40(L - 10) - 1 < -0.01) return false;   // 40주선이 오르다가 꺾여 내려가는 중이면 제외 (백테스트: 큰 손실 35%)
  var bel = 0; for (q = L - 1; q >= 39 && sm[q] < avg40(q); q--) bel++;
  if (bel < 13) return false;                                                                  // 7SMMA가 40주선 아래에 13주 이상 있다가 올라온 것만 (짧으면 가짜 돌파)                       // 40주선이 10주간 3%↓ 계속 내려가는 종목은 제외 (백테스트: 승률 60% 대 52%, 큰 손실 10% 대 18%)
  var bh = -Infinity, bl = Infinity; for (q = i - 249; q <= i; q++) { if (d.highs[q] > bh) bh = d.highs[q]; if (d.lows[q] < bl) bl = d.lows[q]; }
  if (bl <= 0 || (bh / bl - 1) * 100 < 50) return false;                                    // 1년 박스폭 50% 이상
  var ch = chop30(d, i); if (ch != null && ch > 50) return false;                           // 횡보지수 50 이하
  var ho = (wk[0].o + wk[0].c) / 2, hc = (wk[0].o + wk[0].h + wk[0].l + wk[0].c) / 4;
  for (q = 1; q < n; q++) { var pho = ho, phc = (wk[q - 1].o + wk[q - 1].h + wk[q - 1].l + wk[q - 1].c) / 4; ho = (pho + phc) / 2; hc = (wk[q].o + wk[q].h + wk[q].l + wk[q].c) / 4; }
  return !(hc < ho);                                                                        // 주봉 하이킨아시 음봉이면 안 삼
}
// 산 날 이후 종가가 직전 55일 저가 아래로 처음 내려간 인덱스 (없으면 -1)
function longExit(c, lo, i0) {
  for (var j = Math.max(i0 + 1, 55); j < c.length; j++) { var mn = Infinity; for (var q = j - 55; q < j; q++) if (lo[q] < mn) mn = lo[q]; if (c[j] < mn) return {hit: j}; }
  return {hit: -1};
}
// ---- 추천 자동 편입 매수·매도 (2027-01) ----
var BOTF_HALF = 1.25;                                   // 평단 +25%면 절반 익절 알림 (한 번)
var BOTF_SELL_TXT = "+25%에 절반, 200일선 깨면 나머지";
function _smaAt(c, i, n) { if (i < n - 1) return null; var t = 0, q; for (q = i - n + 1; q <= i; q++) t += c[q]; return t / n; }
// 마감된 마지막 주의 마지막 봉 위치 (월~목 봉으로 끝나면 이번 주는 아직 → 지난주)
function _lastWeekEnd(ts) {
  var n = ts.length, i = n - 1; if (n < 2) return -1;
  var dow = new Date(ts[i] * 1000).getUTCDay(); if (dow < 1 || dow > 4) return i;
  var key = function (t) { return Math.floor((t / 86400 + 3) / 7); }, k = key(ts[i]);
  while (i >= 0 && key(ts[i]) === k) i--;
  return i;
}
// 산 날(t0) 뒤에 마감한 주의 종가가 200일선 아래면 true
function _weekUnder200(c, ts, t0) {
  var i = _lastWeekEnd(ts); if (i < 199 || ts[i] < t0 - 43200) return false;
  return c[i] < _smaAt(c, i, 200);
}
// 6개월(126거래일) 상승률 %
function _ret126(c) { var n = c.length; return n > 126 ? (c[n - 1] / c[n - 127] - 1) * 100 : null; }
// 시장: S&P500(SPY)이 200일선 위인가. 못 받으면 null (그날은 새로 안 삼)
function _mktUp() {
  var cache = CacheService.getScriptCache(), hit = cache.get("mkt200"); if (hit === "1" || hit === "0") return hit === "1";
  try {
    var r = _UFA([{url: "https://query1.finance.yahoo.com/v8/finance/chart/SPY?range=1y&interval=1d", muteHttpExceptions: true}])[0];
    if (r.getResponseCode() !== 200) return null;
    var c = processYahooData(JSON.parse(r.getContentText())).closes, m = _smaAt(c, c.length - 1, 200); if (m == null) return null;
    var up = c[c.length - 1] > m; cache.put("mkt200", up ? "1" : "0", 3600); return up;
  } catch (e) { return null; }
}
// i0 = 산 날 인덱스. 반환 {hit: 20선 기울기가 처음 마이너스가 된 인덱스 또는 -1}
function slopeExit(c, i0) {
  for (var j = i0 + 1; j < c.length; j++) { var sl = sma20Slope(c, j); if (sl != null && sl < 0) return {hit: j}; }
  return {hit: -1};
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
  var me = _dev(token), sh = _bfSheet(), last = sh.getLastRow(), syms = {}, whys = {}, rec = false, mom = false, lng = false, cap = BOTF_MAX_BOT;
  if (last >= 2) sh.getRange(2, 1, last - 1, 5).getValues().forEach(function (r) {
    if (!r[0] || _dev(r[0]) !== me) return;
    if (String(r[1]) === BOTF_REC) rec = true; else if (String(r[1]) === BOTF_MOM) mom = true; else if (String(r[1]) === BOTF_LONG) lng = true; else if (String(r[1]) === BOTF_CAP) cap = _bfCap(r[2]); else { syms[String(r[1])] = String(r[2] || "own") === "mom" ? "bot" : String(r[2] || "own"); if (r[4]) whys[String(r[1])] = {w: String(r[4]), d: String(r[3] || "")}; }
  });
  return {ok: true, rec: rec, mom: mom, long: lng, syms: syms, whys: whys, cap: cap, log: _bfLogOf(token)};
}
function setBotFollow(token, key, on, src, why) {
  if (!isRegistered(token)) return {ok: false, msg: "먼저 '알림 받기'로 등록하세요"};
  key = String(key || "").trim().toUpperCase();
  if (key !== BOTF_REC && key !== BOTF_MOM && key !== BOTF_LONG && !/^[A-Z0-9.\-]{1,10}$/.test(key)) return {ok: false, msg: "티커 형식이 올바르지 않아요"};
  var lock = LockService.getScriptLock(); lock.waitLock(10000);
  try {
    var me = _dev(token), sh = _bfSheet(), last = sh.getLastRow(), at = -1;
    if (last >= 2) { var v = sh.getRange(2, 1, last - 1, 2).getValues(); for (var i = 0; i < v.length; i++) if (v[i][0] && _dev(v[i][0]) === me && String(v[i][1]) === key) { at = i + 2; break; } }
    if (on && at < 0) sh.appendRow([token, key, src || "own", _FD(new Date(), "Asia/Seoul", "yyyy-MM-dd"), String(why || "").slice(0, 300)]);
    else if (!on && at > 0) sh.deleteRow(at);
  } finally { lock.releaseLock(); }
  return {ok: true, on: !!on};
}

// 그 종목 줄에 설명을 고쳐 쓰고, 절반 익절을 알렸으면 6번째 칸에 날짜를 남김
function _bfMark(token, key, why, half) {
  var lock = LockService.getScriptLock(); lock.waitLock(10000);
  try {
    var me = _dev(token), sh = _bfSheet(), last = sh.getLastRow(); if (last < 2) return;
    var v = sh.getRange(2, 1, last - 1, 2).getValues();
    for (var i = 0; i < v.length; i++) if (v[i][0] && _dev(v[i][0]) === me && String(v[i][1]) === key) {
      sh.getRange(i + 2, 5).setValue(String(why).slice(0, 300));
      if (half) sh.getRange(i + 2, 6).setValue(_FD(new Date(), "Asia/Seoul", "yyyy-MM-dd"));
      return;
    }
  } finally { lock.releaseLock(); }
}
// 추천 계산이 끝난 뒤 호출. out = refreshPicks 결과
function botFollowRun(out) {
  var sh = _bfSheet(), last = sh.getLastRow(); if (last < 2) return 0;
  var rows = sh.getRange(2, 1, last - 1, 6).getValues(), byTok = {}, whyOf = {}, halfOf = {};
  rows.forEach(function (r) { if (!r[0]) return; var d = _dev(r[0]); (byTok[d] = byTok[d] || {t: String(r[0]), rec: false, long: false, cap: BOTF_MAX_BOT, syms: {}, since: {}}); if (String(r[1]) === BOTF_REC) byTok[d].rec = true; else if (String(r[1]) === BOTF_MOM) { /* 모멘텀 자동 매수는 봇 실행 때 따로 처리 */ } else if (String(r[1]) === BOTF_LONG) byTok[d].long = true; else if (String(r[1]) === BOTF_CAP) byTok[d].cap = _bfCap(r[2]); else { byTok[d].syms[String(r[1])] = String(r[2] || "own"); byTok[d].since[String(r[1])] = r[3] instanceof Date ? _FD(r[3], "Asia/Seoul", "yyyy-MM-dd") : String(r[3] || ""); whyOf[d + "|" + r[1]] = String(r[4] || ""); halfOf[d + "|" + r[1]] = !!r[5]; } });
  var hs = getHoldingsSheet(), hl = hs.getLastRow(), hold = {};
  var avgOf = {};
  if (hl >= 2) hs.getRange(2, 1, hl - 1, 3).getValues().forEach(function (r) { if (r[0] && r[1]) { var d = _dev(r[0]), s = String(r[1]).toUpperCase(); (hold[d] = hold[d] || {})[s] = 1; avgOf[d + "|" + s] = Number(r[2]) || 0; } });
  var cur = _watchCurTokens(), acted = 0;
  // 1) 따라가는 종목들의 지금 신호 계산 (종목당 야후 1회)
  var need = {};
  Object.keys(byTok).forEach(function (d) { Object.keys(byTok[d].syms).forEach(function (s) { if (byTok[d].syms[s] !== "mom") need[s] = 1; }); });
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
        if (b.syms[s] === "long") {                                                              // 🐢 장기 봇 종목: 종가가 55일 저가를 깨면 정리
          if (!st[s]) return;
          var sd2 = b.since[s], t2 = sd2 ? Date.parse(sd2 + "T00:00:00+09:00") / 1000 : 0, k0 = st[s].ts.length - 1;
          for (var q2 = 0; q2 < st[s].ts.length; q2++) if (st[s].ts[q2] >= t2 - 43200) { k0 = q2; break; }
          var lx = longExit(st[s].cl, st[s].lo, k0); if (lx.hit < 0) return;
          var rm2 = removeHolding(b.t, s, true);
          if (rm2 && rm2.ok) { setBotFollow(b.t, s, false); delete b.syms[s]; if (hold[d]) delete hold[d][s]; acted++; _bfLog(b.t, "sell", s, st[s].p); say(d, "🔴 " + s + " 55일 저가 이탈 → 장기 보유 정리 ($" + st[s].p.toFixed(2) + ")"); }
          return;
        }
        if (b.syms[s] === "mom") return;                                                        // 모멘텀 방식으로 넣은 종목은 모멘텀 규칙으로만 정리
        if (!st[s]) return;
        var sd = b.since[s], t0 = sd ? Date.parse(sd + "T00:00:00+09:00") / 1000 : 0, i0 = st[s].ts.length - 1;
        if (b.syms[s] === "bot") {                                                             // 🤖 추천 자동 편입 종목: 주 마감 200일선 이탈이면 정리, +25%면 절반 익절 알림 한 번
          var w = whyOf[d + "|" + s] || "", w2 = w.replace("20일선 기울기가 마이너스로 바뀌면 정리", BOTF_SELL_TXT);
          if (_weekUnder200(st[s].cl, st[s].ts, t0)) {
            var rm3 = removeHolding(b.t, s, true);
            if (rm3 && rm3.ok) { setBotFollow(b.t, s, false); delete b.syms[s]; if (hold[d]) delete hold[d][s]; acted++; _bfLog(b.t, "sell", s, st[s].p); say(d, "🔴 " + s + " 200일선 이탈(주 마감) → 보유에서 정리 ($" + st[s].p.toFixed(2) + ")"); }
            return;
          }
          var av = avgOf[d + "|" + s], half = !halfOf[d + "|" + s] && av > 0 && st[s].p >= av * BOTF_HALF;
          if (half || w2 !== w) _bfMark(b.t, s, w2, half);
          if (half) { acted++; _bfLog(b.t, "half", s, st[s].p); say(d, "🟡 " + s + " +25% 도달 → 절반 익절 (직접 파세요 · $" + st[s].p.toFixed(2) + ")"); }
          return;
        }
        for (var q = 0; q < st[s].ts.length; q++) if (st[s].ts[q] >= t0 - 43200) { i0 = q; break; }
        var sw = slopeExit(st[s].cl, i0);                                                      // 20선 기울기가 마이너스가 되면 정리
        if (sw.hit < 0) return;
        var rm = removeHolding(b.t, s, true);
        if (rm && rm.ok) { setBotFollow(b.t, s, false); delete b.syms[s]; if (hold[d]) delete hold[d][s]; acted++; _bfLog(b.t, "sell", s, st[s].p); say(d, "🔴 " + s + " 20일선 꺾임 → 보유에서 정리 ($" + st[s].p.toFixed(2) + ")"); }
      } catch (e) {}
    });
  });
  // 3) 추천 자동 편입: 오늘 매수 신호가 뜬 종목
  // 편입 조건(눌림목): 장기 추세 상승 + 일봉 RSI14 35 미만 (백테스트: 우량주 트레일링 -15%에서 승률 55.6%·평균 +6.3%, 하이킨아시 신호 편입은 승률 35%·평균 +1.5%)
  // (예전 조건: 오늘 매수 신호 + 단기·중기·장기 추세가 모두 상승 (백테스트: 중기·장기 상승 안에서도 단기 횡보 진입은 평균 -0.1%, 단기 상승은 +0.6%라 횡보는 거름))
  // 편입 조건: 상승추세 종목에서 20선 기울기가 오늘 처음 +1%를 넘은 종목 (후보: 추천 목록 중 junk·52주 고점 40% 밖 제외, 상위 80개만 야후로 확인)
  var longBuys = [];
  var cand = (out && out.items || []).filter(function (x) { return !x.lt && !x.jk && (x.d52 || 0) <= 40; })
    .sort(function (a, b) { return (b.sc || 0) - (a.sc || 0); }).slice(0, 80), buys = [];
  // 내년 유망 섹터(소프트웨어·로봇·보안·게임) 중 상승추세 종목도 같은 규칙으로 후보에 추가 (점수 필터 없이, 3개월 상승률 큰 순 60개)
  var _nxSet = {}, _seen = {}; cand.forEach(function (x) { _seen[x.s] = 1; });
  (out && out.next || []).filter(function (x) { return x.up && !x.jk && !_seen[x.s]; })
    .sort(function (a, b) { return (b.m3 || 0) - (a.m3 || 0); }).slice(0, 60).forEach(function (x) { cand.push(x); _nxSet[x.s] = 1; });
  for (var ci = 0; ci < cand.length; ci += 40) {
    var cp = cand.slice(ci, ci + 40), cr;
    try { cr = _UFA(cp.map(function (x) { return {url: "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(x.s) + "?range=2y&interval=1d", muteHttpExceptions: true}; })); } catch (e) { continue; }
    cp.forEach(function (x, j) {
      try {
        if (cr[j].getResponseCode() !== 200) return;
        var dd = processYahooData(JSON.parse(cr[j].getContentText())), nn = dd.closes.length;
        if (longBuyNow(dd.closes, nn - 1, dd)) longBuys.push({s: x.s, p: x.p, m1: x.m1 || 0});
        if (slopeBuyNow(dd.closes, nn - 1, dd) && _haMonthBear({closes: dd.closes, opens: dd.opens, highs: dd.highs, lows: dd.lows, ts: dd.timestamps}) !== 1) buys.push({s: x.s, p: x.p, m6: _ret126(dd.closes)});
      } catch (e) {}
    });
  }
  var _bseen = {}; buys.forEach(function (x) { _bseen[x.s] = 1; });                         // 🔄 주봉 음봉→양봉 전환 종목도 후보: 200일선 위 · 월봉 음봉 아님 · 50일선 아래로 꺾인 것 제외
  var fls = ((out && out.flip) || []).filter(function (x) { return !x.jk && !x.bk && x.p >= 3 && !_bseen[x.s]; }).slice(0, 40);
  if (fls.length) {
    var fr = [];
    try { fr = _UFA(fls.map(function (x) { return {url: "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(x.s) + "?range=2y&interval=1d", muteHttpExceptions: true}; })); } catch (e) {}
    fls.forEach(function (x, j) {
      try {
        if (!fr[j] || fr[j].getResponseCode() !== 200) return;
        var fd = processYahooData(JSON.parse(fr[j].getContentText())), c = fd.closes, i = c.length - 1, m200 = _smaAt(c, i, 200), m50 = _smaAt(c, i, 50);
        if (m200 == null || !(c[i] > m200) || (c[i] < m50 && m50 < _smaAt(c, i - 20, 50))) return;
        if (_haMonthBear({closes: c, opens: fd.opens, highs: fd.highs, lows: fd.lows, ts: fd.timestamps}) === 1) return;
        buys.push({s: x.s, p: x.p, fl: 1, m6: _ret126(c)}); if (x.nx) _nxSet[x.s] = 1; _bseen[x.s] = 1;
      } catch (e) {}
    });
  }
  buys.sort(function (a, b) { return ((_nxSet[b.s] ? 1 : 0) - (_nxSet[a.s] ? 1 : 0)) || ((b.m6 == null ? -999 : b.m6) - (a.m6 == null ? -999 : a.m6)); });   // 내년 유망 섹터 먼저, 그 안에서는 6개월 많이 오른 종목부터
  if (_mktUp() !== true) buys = [];                                                           // 시장(S&P500)이 200일선 아래면 새로 안 담음
  Object.keys(byTok).forEach(function (d) {
    var b = byTok[d]; if (!b.rec) return;
    var nBot = Object.keys(b.syms).filter(function (s) { return b.syms[s] === "bot"; }).length, added = 0;
    for (var k = 0; k < buys.length && added < (b.cap >= 10 ? 4 : BOTF_MAX_NEW) && nBot < b.cap; k++) {
      var x = buys[k], s = String(x.s).toUpperCase();
      if (hold[d] && hold[d][s]) continue;
      try {
        var ad = addHolding(b.t, s, x.p);
        var why = (x.fl ? "주봉 하이킨아시가 음봉에서 양봉으로 바뀜 (직전 저점은 유지, 깊은 저점 이탈은 제외)" : "20일선 기울기가 오늘 처음 +1%를 넘음 (200일선 위 · 200일선 우상향인 상승추세 종목)") + (_nxSet[s] ? " · 🌟 내년 유망 섹터" : "") + (x.m6 != null ? " · 최근 6개월 " + (x.m6 >= 0 ? "+" : "") + Number(x.m6).toFixed(0) + "%" : "") + " · 매도: " + BOTF_SELL_TXT;
        if (ad && ad.ok) { setBotFollow(b.t, s, true, "bot", why); (hold[d] = hold[d] || {})[s] = 1; added++; nBot++; acted++; _bfLog(b.t, "buy", s, x.p); say(d, "🟢 " + s + (x.fl ? " 주봉 음봉→양봉 전환 매수" : " 20선 상승 전환 매수") + " → 보유에 추가 ($" + Number(x.p).toFixed(2) + ")"); }
      } catch (e) {}
    }
  });
  longBuys.sort(function (a, b) { return (b.m1 || 0) - (a.m1 || 0); });
  Object.keys(byTok).forEach(function (d) {                                                 // 🐢 장기 봇 편입 (하루 1개, 최대 3개)
    var b = byTok[d]; if (!b.long) return;
    var nL = Object.keys(b.syms).filter(function (s) { return b.syms[s] === "long"; }).length, addedL = 0;
    for (var k = 0; k < longBuys.length && addedL < BOTF_MAX_LONG_NEW && nL < BOTF_MAX_LONG; k++) {
      var x = longBuys[k], s = String(x.s).toUpperCase();
      if (hold[d] && hold[d][s]) continue;
      try {
        var ad = addHolding(b.t, s, x.p);
        if (ad && ad.ok) { setBotFollow(b.t, s, true, "long", "주봉 7SMMA가 40주선(=200일선)을 이번 주 처음 위로 뚫음 (횡보지수 50 이하 · 1년 박스폭 50% 이상 · 주봉 하이킨아시 음봉 아님). 55일 저가를 깨면 정리 · 약 4개월 보유"); (hold[d] = hold[d] || {})[s] = 1; addedL++; nL++; acted++; _bfLog(b.t, "buy", s, x.p); say(d, "🐢 " + s + " 장기 매수 편입 · 주봉 7SMMA가 40주선 돌파 ($" + x.p.toFixed(2) + ")"); }
      } catch (e) {}
    }
  });
  // 4) 알림
  Object.keys(msgs).forEach(function (d) {
    try {
      var c = cur[d] || {t: byTok[d].t, paused: false}; if (c.paused) return;
      var tk = [], tf = [], rest = [];                                         // 같은 말 반복 줄이기: 편입 종목은 이유별로 한 줄로 모음
      msgs[d].forEach(function (m) { var mm = /^🟢 (\S+) (20선 상승 전환|주봉 음봉→양봉 전환) 매수 → 보유에 추가 \(\$([\d.,]+)\)$/.exec(m); if (mm) (mm[2] === "20선 상승 전환" ? tk : tf).push([mm[1], mm[3]]); else rest.push(m); });
      var body = rest.slice(), fmtL = function (a) { return a.map(function (x) { return x[0] + " $" + x[1]; }).join(" · "); };
      if (tf.length) body.unshift("🟢 매수 " + tf.length + ": " + fmtL(tf), "↳ 주봉 음봉→양봉 전환");
      if (tk.length) body.unshift("🟢 매수 " + tk.length + ": " + fmtL(tk), "↳ 20선 상승 전환");
      var all = tk.concat(tf), ttl = "🤖 봇 따라가기 · " + msgs[d].length + "건" + (all.length && all.length <= 5 && !rest.length ? " (" + all.map(function (x) { return x[0]; }).join("·") + ")" : "");
      sendToToken(c.t, ttl, body.join("\n") + "\n(목록만 바뀜 · 주문은 직접)");
    } catch (e) {}
  });
  return acted;
}


// 🚀 모멘텀 방식 자동 매수: 모멘텀봇이 한 주에 한 번 매기는 순위(200일선 위 + 6개월 상승률)대로 내 보유 목록을 관리해요.
// 1~5위 중 내가 안 들고 있는 종목을 빈 칸만큼 넣고, 내가 넣어 둔 종목이 15위 밖으로 밀리거나 추세가 약해지면(200일선 이탈 등) 정리해요. 봇이 들고 있는 종목을 복사하는 게 아니라 같은 규칙으로 따로 고르는 거예요.
function botFollowMomentum(rank) {
  if (!rank || !rank.length) return 0;
  var sh = _bfSheet(), last = sh.getLastRow(); if (last < 2) return 0;
  var byTok = {};
  sh.getRange(2, 1, last - 1, 5).getValues().forEach(function (r, ri) {
    if (!r[0]) return; var d = _dev(r[0]), o = (byTok[d] = byTok[d] || {t: String(r[0]), mom: false, syms: {}, base: {}, row: 0}), k = String(r[1]);
    if (k === BOTF_MOM) { o.mom = true; o.row = ri + 2; String(r[4] || "").split(",").forEach(function (x) { if (x) o.base[x] = 1; }); } else if (k !== BOTF_REC && k !== BOTF_CAP) o.syms[k] = String(r[2] || "own");
  });
  var hs = getHoldingsSheet(), hl = hs.getLastRow(), hold = {};
  if (hl >= 2) hs.getRange(2, 1, hl - 1, 2).getValues().forEach(function (r) { if (r[0] && r[1]) { var d = _dev(r[0]); (hold[d] = hold[d] || {})[String(r[1]).toUpperCase()] = 1; } });
  var rankOf = {}; rank.forEach(function (x, i) { rankOf[x.s] = i + 1; });
  var cur = _watchCurTokens(), acted = 0;
  Object.keys(byTok).forEach(function (d) {
    var b = byTok[d]; if (!b.mom) return;
    var lines = [], nMom = 0;
    Object.keys(b.syms).forEach(function (s) {
      if (b.syms[s] !== "mom") return;
      try {
        if (!(hold[d] && hold[d][s])) { setBotFollow(b.t, s, false); return; }                    // 직접 정리한 종목
        if (rankOf[s] && rankOf[s] <= 15) { nMom++; return; }
        var rm = removeHolding(b.t, s, true);
        if (rm && rm.ok) { setBotFollow(b.t, s, false); delete hold[d][s]; acted++; _bfLog(b.t, "sell", s, null); lines.push("🔴 " + s + (rankOf[s] ? " 상승률 순위 " + rankOf[s] + "위로 밀림" : " 추세 약화(200일선 이탈 등)") + " → 보유에서 정리"); }
        else nMom++;
      } catch (e) { nMom++; }
    });
    // 켠 순간 이미 1~5위였던 종목은 넣지 않고(방식만 추가), 앞으로 새로 1~5위에 들어오는 종목만 넣어요. 5위 밖으로 나갔다 다시 들어오면 새로 들어온 걸로 봐요.
    var top5 = {}; rank.slice(0, 5).forEach(function (x) { top5[String(x.s).toUpperCase()] = 1; });
    var nb = Object.keys(b.base).filter(function (x) { return top5[x]; });
    if (b.row && nb.join(",") !== Object.keys(b.base).join(",")) { try { sh.getRange(b.row, 5).setValue(nb.join(",")); } catch (e) {} }
    for (var k = 0; k < rank.length && k < 5 && nMom < 5; k++) {
      var x = rank[k], s = String(x.s).toUpperCase();
      if (hold[d] && hold[d][s]) continue;
      if (b.base[s]) continue;
      try {
        var ad = addHolding(b.t, s, x.p);
        if (ad && ad.ok) { setBotFollow(b.t, s, true, "mom", "모멘텀 방식: 상승률 " + (k + 1) + "위 (6개월 +" + x.m + "%) · 200일선 위 · 매도: 200일선을 깨거나 16위 밖으로 밀리면 정리"); (hold[d] = hold[d] || {})[s] = 1; nMom++; acted++; _bfLog(b.t, "buy", s, x.p); lines.push("🟢 " + s + " 상승률 " + (k + 1) + "위 (6개월 +" + x.m + "%) → 보유에 추가 ($" + Number(x.p).toFixed(2) + ")"); }
      } catch (e) {}
    }
    if (lines.length) { try { var c = cur[d] || {t: b.t, paused: false}; if (!c.paused) sendToToken(c.t, "🚀 모멘텀 방식 · " + lines.length + "건", lines.join("\n") + "\n(목록만 바뀜 · 주문은 직접)"); } catch (e) {} }
  });
  return acted;
}

// 🔎 이 종목을 봇이 지금 사는지 판별: 추천 자동 편입(20선 기울기)과 장기 봇(주봉)의 실제 매수 규칙을 조건별로 확인해서 ✅/❌로 돌려줘요 (눌렀을 때만 야후 1번 호출, 10분 캐시)
function botFitCheck(token, symbol) {
  if (!isRegistered(token)) return {ok: false, msg: "먼저 '알림 받기'로 등록하세요"};
  symbol = String(symbol || "").trim().toUpperCase();
  if (!/^[A-Z0-9.\-]{1,12}$/.test(symbol)) return {ok: false, msg: "티커를 확인하세요"};
  var cache = CacheService.getScriptCache(), key = "botfit2_" + symbol, hit = cache.get(key);
  if (hit) { try { return JSON.parse(hit); } catch (e) {} }
  var r = _UFA([{url: "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(symbol) + "?range=2y&interval=1d", muteHttpExceptions: true}])[0];
  if (r.getResponseCode() !== 200) return {ok: false, msg: "시세를 못 받았어요"};
  var dd = processYahooData(JSON.parse(r.getContentText())); if (!dd || dd.closes.length < 260) return {ok: false, msg: "기록이 1년 남짓밖에 없어서 판별할 수 없어요"};
  var c = dd.closes, n = c.length, i = n - 1, ck = [], f1 = function (x) { return (Math.round(x * 10) / 10); };
  var down = _botDownT({c: c});
  ck.push({k: "장기 하락·횡보 아님", ok: !down, v: down ? "200일선 아래 + 200일선 6개월 +3% 미만 + 1년 수익 15% 미만" : ""});
  var tr = trend130(c, i); ck.push({k: "6개월 추세 연 +10%↑", ok: tr != null && tr >= 10, v: tr == null ? "" : "연 " + f1(tr) + "%"});
  var bh = -Infinity, bl = Infinity, q; for (q = i - 249; q <= i; q++) { if (dd.highs[q] > bh) bh = dd.highs[q]; if (dd.lows[q] < bl) bl = dd.lows[q]; }
  var bw = bl > 0 ? (bh / bl - 1) * 100 : 0; ck.push({k: "1년 박스폭 60%↑ (안 움직인 종목 제외)", ok: bw >= 60, v: "박스폭 " + Math.round(bw) + "%"});
  var chp = chop30(dd, i); ck.push({k: "횡보지수 50 이하", ok: chp == null ? null : chp <= 50, v: chp == null ? "" : "횡보지수 " + Math.round(chp)});
  var m = 0, m0 = 0; for (q = i - 199; q <= i; q++) m += c[q]; for (q = i - 219; q <= i - 20; q++) m0 += c[q];
  ck.push({k: "200일선 위 · 우상향", ok: c[i] > m / 200 && m / 200 > m0 / 200, v: "200일선 " + (c[i] > m / 200 ? "위 " : "아래 ") + f1((c[i] / (m / 200) - 1) * 100) + "% · " + (m > m0 ? "오르는 중" : "내리는 중")});
  var s1 = sma20Slope(c, i), s0 = sma20Slope(c, i - 1);
  ck.push({k: "20일선이 오늘 처음 +1% 넘게 오름", ok: s1 != null && s0 != null && s1 >= 1 && s0 < 1, v: s1 == null ? "" : "20선 기울기 " + f1(s1) + "%" + (s0 != null && s0 >= 1 && s1 >= 1 ? " (이미 넘은 지 오래)" : "")});
  var mb = _haMonthBear({closes: c, opens: dd.opens, highs: dd.highs, lows: dd.lows, ts: dd.timestamps});
  ck.push({k: "월봉 하이킨아시 음봉 아님", ok: mb == null ? null : mb !== 1, v: mb === 1 ? "음봉" : ""});
  var h52 = -Infinity; for (q = i - 249; q <= i; q++) if (dd.highs[q] > h52) h52 = dd.highs[q];
  var d52 = (h52 - c[i]) / h52 * 100; ck.push({k: "52주 고점에서 40% 안", ok: d52 <= 40, v: "고점 대비 -" + Math.round(d52) + "%"});
  var mk = _mktUp(); ck.push({k: "시장(S&P500)이 200일선 위", ok: mk, v: mk === false ? "200일선 아래라 지금은 새로 안 담아요" : ""});
  var pass = ck.every(function (x) { return x.ok !== false; }), lg = false; try { lg = !!longBuyNow(c, i, dd); } catch (e) {}
  var out = {ok: true, s: symbol, rec: {pass: pass, checks: ck}, lng: lg};
  cache.put(key, JSON.stringify(out), 600); return out;
}
