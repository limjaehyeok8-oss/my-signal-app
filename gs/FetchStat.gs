// ===== 📊 구글 URL 요청 횟수 세기 =====
// 하루 한도(약 2만)가 어디서 쓰이는지 보려고, 모든 외부 요청을 호출한 함수 이름별로 하루 단위로 셉니다.
// 보는 법: 웹앱 주소 뒤에 ?action=fetchStats
function _ufTick(n) {
  try {
    var st = (new Error().stack || "").split("\n"), f = "?";
    for (var i = 2; i < st.length; i++) { var m = /at ([A-Za-z0-9_$.]+)/.exec(st[i]); if (m && m[1] !== "_UF" && m[1] !== "_UFA") { f = m[1]; break; } }
    var key = "UF_" + Utilities.formatDate(new Date(), "Asia/Seoul", "yyyyMMdd"), p = PropertiesService.getScriptProperties(), o = {};
    try { o = JSON.parse(p.getProperty(key) || "{}"); } catch (e) {}
    o[f] = (o[f] || 0) + n;
    p.setProperty(key, JSON.stringify(o));
  } catch (e) {}
}
function _UF(url, opt) { _ufTick(1); return UrlFetchApp.fetch(url, opt); }
function _UFA(reqs) { _ufTick(reqs.length); return UrlFetchApp.fetchAll(reqs); }
function fetchStatsData() {
  var p = PropertiesService.getScriptProperties(), all = p.getProperties(), out = {};
  Object.keys(all).filter(function (k) { return /^UF_\d{8}$/.test(k); }).sort().slice(-3).forEach(function (k) {
    var o = {}; try { o = JSON.parse(all[k]); } catch (e) {}
    var tot = 0, rows = Object.keys(o).map(function (f) { tot += o[f]; return [f, o[f]]; }).sort(function (a, b) { return b[1] - a[1]; });
    out[k.slice(3)] = {total: tot, byFunction: rows.slice(0, 25)};
  });
  return {ok: true, note: "한국시간 날짜별 · 요청 URL 개수 (하루 한도 약 20,000)", days: out};
}
