// ===== 📊 구글 URL 요청 횟수 세기 =====
// 하루 한도(약 2만)가 어디서 쓰이는지 보려고, 모든 외부 요청을 호출한 함수 이름별로 하루 단위로 셉니다.
// 보는 법: 웹앱 주소 뒤에 ?action=fetchStats
var _UF_ACT = "";                                                                   // 지금 처리 중인 앱 요청 이름 (사용량을 앱 동작별로 나눠 세려고)
function _ufHost(u) { var m = /^https?:\/\/([^\/?]+)/.exec(String(u || "")); var h = m ? m[1] : "?"; return /yahoo/.test(h) ? "야후" : /naver/.test(h) ? "네이버" : /finra/.test(h) ? "FINRA" : /upbit|binance|coingecko/.test(h) ? "코인" : h.replace(/^(www|query1|query2|api)\./, "").slice(0, 16); }
function _ufTick(n, host) {
  try {
    var st = (new Error().stack || "").split("\n"), f = "?";
    for (var i = 2; i < st.length; i++) { var m = /at ([A-Za-z0-9_$.]+)/.exec(st[i]); if (m && m[1] !== "_UF" && m[1] !== "_UFA") { f = m[1]; break; } }
    var key = "UF_" + _FD(new Date(), "Asia/Seoul", "yyyyMMdd"), p = PropertiesService.getScriptProperties(), o = {};
    try { o = JSON.parse(p.getProperty(key) || "{}"); } catch (e) {}
    o[f] = (o[f] || 0) + n;
    p.setProperty(key, JSON.stringify(o));
    try { var dk = "UD_" + _FD(new Date(), "Asia/Seoul", "yyyyMMdd"), dd = {}; try { dd = JSON.parse(p.getProperty(dk) || "{}"); } catch (e1) {}      // 앱 동작 · 함수 · 어디로(야후·네이버…) 별로 더 잘게 셈
      var kk = (_UF_ACT || "(자동)") + " · " + f + " · " + (host || "?"); dd[kk] = (dd[kk] || 0) + n;
      var ks = Object.keys(dd); if (ks.length > 70) { ks.sort(function (a, b) { return dd[a] - dd[b]; }); for (var z = 0; z < ks.length - 60; z++) delete dd[ks[z]]; }
      p.setProperty(dk, JSON.stringify(dd)); } catch (e2) {}
    var gk = _ufGuardKey(); p.setProperty(gk, String(_ufToday() + n));                  // 구글이 실제로 세는 하루(미국 서부 자정 = 한국 오후 5시 초기화) 기준 합계
  } catch (e) {}
}
function _ufGuardKey() { return "UG_" + _FD(new Date(), "America/Los_Angeles", "yyyyMMdd"); }
function _ufToday() {                                                             // 구글 하루(미국 서부 자정에 초기화) 기준 지금까지 센 요청 수. 새 하루의 처음이면: 한국 오후 5시 이후엔 0부터, 그 전이면 한국시간 오늘 합계로 시작
  try {
    var p = PropertiesService.getScriptProperties(), gk = _ufGuardKey(), v = p.getProperty(gk), fk = "UGS_" + gk.slice(3);
    if (v != null && p.getProperty(fk)) return Number(v) || 0;
    var seed = 0;
    if (Number(_FD(new Date(), "Asia/Seoul", "HH")) < 17) { var o = JSON.parse(p.getProperty("UF_" + _FD(new Date(), "Asia/Seoul", "yyyyMMdd")) || "{}"); Object.keys(o).forEach(function (k) { seed += o[k]; }); }
    p.setProperty(gk, String(seed)); p.setProperty(fk, "1");                    // (예전 코드가 잘못된 시작값으로 만든 오늘 값도 여기서 한 번 바로잡음)
    return seed;
  } catch (e) { return 0; }
}
var _UF_BYPASS = false, UF_GUARD = 18000;                                                              // 하루 한도(약 20,000)를 다 채우지 않도록: 이 수를 넘기면 새 요청을 막음
function _UF(url, opt) { if (!_UF_BYPASS && _ufToday() >= UF_GUARD) throw new Error("오늘 구글 사용량 보호 중"); _ufTick(1, _ufHost(url)); return UrlFetchApp.fetch(url, opt); }
function _UFA(reqs) { if (!_UF_BYPASS && _ufToday() + reqs.length > UF_GUARD) throw new Error("오늘 구글 사용량 보호 중"); _ufTick(reqs.length, _ufHost(reqs[0] && (reqs[0].url || reqs[0]))); return UrlFetchApp.fetchAll(reqs); }
function fetchStatsData() {
  var p = PropertiesService.getScriptProperties(), all = p.getProperties(), out = {};
  Object.keys(all).filter(function (k) { return /^UF_\d{8}$/.test(k); }).sort().slice(-3).forEach(function (k) {
    var o = {}; try { o = JSON.parse(all[k]); } catch (e) {}
    var tot = 0, rows = Object.keys(o).map(function (f) { tot += o[f]; return [f, o[f]]; }).sort(function (a, b) { return b[1] - a[1]; });
    var det = []; try { var dj = JSON.parse(all["UD_" + k.slice(3)] || "{}"); det = Object.keys(dj).map(function (q) { return [q, dj[q]]; }).sort(function (a, b) { return b[1] - a[1]; }).slice(0, 30); } catch (e3) {}
    out[k.slice(3)] = {total: tot, byFunction: rows.slice(0, 25), byDetail: det};
  });
  return {ok: true, g: _ufToday(), note: "한국시간 날짜별 · 요청 URL 개수 (하루 한도 약 20,000)", days: out};
}

// ===== 빠른 날짜 문자열 (Utilities.formatDate 는 구글 서버에서 호출당 ~1ms 라, 분석 한 번에 3천 번 부르면 2초가 넘음) =====
// 뉴욕(미국 서머타임 규칙, 2007년 이후)·서울만 직접 계산하고, 그 밖의 시간대·형식은 원래 함수로 돌려요.
function _nyOffMin(ms) {
  var y = new Date(ms).getUTCFullYear();
  var m1 = new Date(Date.UTC(y, 2, 1)).getUTCDay(), start = Date.UTC(y, 2, 1 + (7 - m1) % 7 + 7, 7, 0, 0);     // 3월 둘째 일요일 02:00 (UTC 07:00)
  var n1 = new Date(Date.UTC(y, 10, 1)).getUTCDay(), end = Date.UTC(y, 10, 1 + (7 - n1) % 7, 6, 0, 0);          // 11월 첫째 일요일 02:00 (UTC 06:00)
  return (ms >= start && ms < end) ? -240 : -300;
}
function _FD(date, tz, fmt) {
  var ms = date.getTime(), off = null;
  if (/^[yMdHmsu\-: \/.]+$/.test(fmt)) {
    if (tz === "Asia/Seoul") off = 540;
    else if (tz === "America/New_York" && ms >= 1167609600000) off = _nyOffMin(ms);            // 2007-01-01 이후
  }
  if (off === null || isNaN(ms)) return Utilities.formatDate(date, tz, fmt);
  var t = new Date(ms + off * 60000), p2 = function (n) { return (n < 10 ? "0" : "") + n; };
  return fmt.replace(/yyyy|MM|dd|HH|mm|ss|u/g, function (k) {
    return k === "yyyy" ? String(t.getUTCFullYear()) : k === "MM" ? p2(t.getUTCMonth() + 1) : k === "dd" ? p2(t.getUTCDate()) : k === "HH" ? p2(t.getUTCHours())
      : k === "mm" ? p2(t.getUTCMinutes()) : k === "ss" ? p2(t.getUTCSeconds()) : String(t.getUTCDay() || 7);
  });
}
