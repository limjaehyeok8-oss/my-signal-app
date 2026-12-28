// ===== 🔔 추천 박스별 알림 =====
// 추천 홈의 박스(추천 종목 / AI 점수 / 볼린저 이탈)마다 알림을 켜면, 추천이 새로 계산될 때 새로 들어온 종목이 있으면 목록을 푸시로 보내요.
var RECSUB_SHEET = "RecSubs";
var RECSUB_KEYS = {rec: "💡 추천 종목 · 오늘 신호", ai: "🤖 AI 점수 높은 종목 · 오늘 매수 신호", bb: "📉 볼린저 이탈", sec: "🏭 강한 업종 주도주", flip: "🔄 주봉 음봉→양봉 전환"};
function _recSubSheet() {
  var ss = getSheet().getParent(), sh = ss.getSheetByName(RECSUB_SHEET);
  if (!sh) { sh = ss.insertSheet(RECSUB_SHEET); sh.getRange(1, 1, 1, 3).setValues([["token", "key", "last"]]); }
  return sh;
}
function getRecSubs(token) {
  if (!isRegistered(token)) return {ok: false};
  var me = _dev(token), sh = _recSubSheet(), last = sh.getLastRow(), keys = [];
  if (last >= 2) sh.getRange(2, 1, last - 1, 2).getValues().forEach(function (r) { if (r[0] && _dev(r[0]) === me) keys.push(String(r[1])); });
  return {ok: true, keys: keys};
}
function setRecSub(token, key, on) {
  if (!isRegistered(token)) return {ok: false, msg: "먼저 '알림 받기'로 등록하세요"};
  key = String(key || ""); if (!RECSUB_KEYS[key]) return {ok: false, msg: "알 수 없는 박스예요"};
  var lock = LockService.getScriptLock(); lock.waitLock(10000);
  try {
    var me = _dev(token), sh = _recSubSheet(), last = sh.getLastRow(), at = -1;
    if (last >= 2) { var v = sh.getRange(2, 1, last - 1, 2).getValues(); for (var i = 0; i < v.length; i++) if (v[i][0] && _dev(v[i][0]) === me && String(v[i][1]) === key) { at = i + 2; break; } }
    if (on && at < 0) sh.appendRow([token, key, ""]);
    else if (!on && at > 0) sh.deleteRow(at);
  } finally { lock.releaseLock(); }
  return {ok: true, on: !!on};
}
function _recFmt(x) {                                          // 종목 $가격 · 메모 (등락률·"오늘 매수 신호"는 제목에 한 번만 나오니 뺌)
  var note = String(x.note || "").replace(/(?:🟢)?\s*오늘 매수 신호\s*·?\s*/g, "").replace(/^\s*·\s*|\s*·\s*$/g, "").trim();
  return x.s + " $" + x.p + (note ? " · " + note : "");
}
// 박스별 후보 8개 (앱 화면과 같은 기준: 주간 상승률 순)
// 중기·장기 상승(단기 횡보 OK, 단기 하락 제외) — 봇 편입·추천 목록과 같은 기준. 추세 정보 없는 예전 데이터는 통과
function _trendOk(x) { if (!x || !x.tr) return true; var t = String(x.tr).split("|"); return t[1] === "상승" && (t[2] === "상승" || !t[2]) && t[0] !== "하락"; }
function _recBoxLists(out, ais, bbs, held, secs) {
  var ok = function (x) { return !held[String(x.s).toUpperCase()]; };
  // 추천 종목 알림은 "오늘" 매수 신호(또는 저점매수)가 막 뜬 종목만 보냄 (며칠 전 신호는 제외)
  var todayTag = function (x) { return (x.tag || []).filter(function (t) { return t.indexOf("오늘") !== -1; })[0]; };
  var rec = (out.items || []).filter(function (x) { return !x.lt && (x.tag || []).some(function (t) { return t.indexOf("☘️") !== 0; }) && todayTag(x) && ok(x) && _trendOk(x); });
  rec.sort(function (a, b) { return (b.w1 == null ? -99 : b.w1) - (a.w1 == null ? -99 : a.w1); });
  rec = rec.slice(0, 8).map(function (x) { return {s: x.s, p: x.p, ch: x.ch, note: String(todayTag(x) || "").replace(/^\S+\s/, "")}; });
  var ai = (ais || []).filter(function (x) { return ok(x) && x.bt; }).slice(0, 30);   // AI 점수 높은 종목 중 오늘 매수 신호가 뜬 것만 알림
  ai.sort(function (a, b) { return (b.w1 == null ? -99 : b.w1) - (a.w1 == null ? -99 : a.w1); });
  ai = ai.slice(0, 8).map(function (x) { return {s: x.s, p: x.p, ch: x.ch, note: "AI " + (x.ai >= 0 ? "+" : "") + x.ai + "점"}; });
  var bb = [];
  (bbs || []).forEach(function (x) {
    if (!ok(x)) return;
    var best = null;
    [["gw", "sw", "주봉"], ["gd", "sd", "일봉"]].forEach(function (a) {
      if (x[a[0]] == null || x[a[0]] >= 0) return;
      var st = x[a[1]], sc = st && st.sc != null ? st.sc : -1e9;
      if (!best || sc > best.sc || (sc === best.sc && x[a[0]] < best.gap)) best = {x: x, nm: a[2], gap: x[a[0]], sc: sc};
    });
    if (best) bb.push({s: x.s, p: x.p, ch: x.ch == null ? 0 : x.ch, note: best.nm + " " + best.gap + "%", sc: best.sc, gap: best.gap});
  });
  bb.sort(function (a, b) { return b.sc - a.sc || a.gap - b.gap; });
  var sec = [];                                              // 강한 업종 주도주는 🎯 타점(눌림 반등·돌파)이 뜬 종목만
  ((secs && secs.secs) || []).forEach(function (g) { (g.stocks || []).forEach(function (x) { if (x.tp && ok(x)) sec.push({s: x.s, p: x.p, ch: x.ch, note: "🎯 " + (x.tpn || "타점") + " · " + g.n, m1: x.m1 || 0}); }); });
  sec.sort(function (a, b) { return b.m1 - a.m1; });
  var flip = ((out && out.flip) || []).filter(function (x) { return ok(x) && !x.jk && !x.bk; }).slice(0, 8).map(function (x) { return {s: x.s, p: x.p, ch: x.ch, note: "주봉 양봉 전환" + (x.nx ? " · 🌟 내년 유망 " + String(x.g).replace(/^\S+\s/, "") : "")}; });
  return {rec: rec, ai: ai, bb: bb.slice(0, 8), sec: sec.slice(0, 8), flip: flip};
}
// 추천 계산이 끝나면 호출: 구독한 기기마다, 지난번에 보낸 것과 다른 새 종목이 있을 때만 보냄
function notifyRecSubs(out, ais, bbs) {
  try { if (Number(_FD(new Date(), "Asia/Seoul", "H")) < 7) return 0; } catch (e) {}                // 한국시간 0~7시엔 추천 알림을 안 보냄 (자는 시간). 보낸 기록을 안 남기니 다음 계산 때 보내요
  var sh = _recSubSheet(), last = sh.getLastRow(); if (last < 2) return 0;
  var subs = sh.getRange(2, 1, last - 1, 3).getValues(), held = {};
  var hs = getHoldingsSheet(), hl = hs.getLastRow(), hold = {};
  if (hl >= 2) hs.getRange(2, 1, hl - 1, 2).getValues().forEach(function (r) { if (r[0] && r[1]) { var d = _dev(r[0]); (hold[d] = hold[d] || {})[String(r[1]).toUpperCase()] = 1; } });
  var cache = {}, cur = _watchCurTokens(), sent = 0, secs = null;
  for (var q = 0; q < subs.length; q++) {                       // 업종 주도주 구독자가 있으면 업종 강도 → 주도주를 한 번만 계산 (30분 저장값이 있으면 요청 없이 씀)
    if (String(subs[q][1]) === "sec" && subs[q][0]) { try { secs = getSectorLeaders(String(subs[q][0])); } catch (e) {} break; }
  }
  subs.forEach(function (r, i) {
    try {
      var tk = String(r[0]), key = String(r[1]); if (!tk || !RECSUB_KEYS[key]) return;
      var d = _dev(tk), L = cache[d] || (cache[d] = _recBoxLists(out, ais, bbs, hold[d] || {}, secs)), list = L[key] || [];
      if (!list.length) return;
      var today = _FD(new Date(), "Asia/Seoul", "yyyy-MM-dd"), prev = _recPrevSet(r[2], today);   // 최근 3일 안에 한 번이라도 보낸 종목은 다시 안 보냄 (목록에서 빠졌다 돌아와도 중복 X)
      var fresh = list.filter(function (x) { return !prev[x.s]; });
      if (!fresh.length) return;
      var c = cur[d] || {t: tk, paused: false};
      if (!c.paused) {
        sendToToken(c.t, RECSUB_KEYS[key] + " · 새로 " + fresh.length + "개", fresh.map(_recFmt).join("\n"));   // 새 종목만 (이미 알린 종목은 빼고)
        sent++;
      }
      var hist = _recHist(r[2], today); fresh.forEach(function (x) { hist[x.s] = today; });
      sh.getRange(i + 2, 3).setValue(JSON.stringify({d: today, l: fresh.map(function (x) { return {s: x.s, p: x.p}; }), h: hist}));
    } catch (e) {}
  });
  return sent;
}

// 저장해 둔 "이미 보낸 종목" 읽기: 예전 형식(종목 배열) / {d, l:[{s,p}]} / {d, l, h:{종목: 날짜}} — 최근 3일 이내 기록만 유효
function _recHist(raw, today) {
  var h = {};
  try {
    var v = JSON.parse(String(raw || "[]")), t0 = new Date(today + "T00:00:00+09:00").getTime();
    var keep = function (sym, day) { if (!sym) return; var t = day ? new Date(day + "T00:00:00+09:00").getTime() : t0; if (t0 - t <= 3 * 86400000) h[sym] = day || today; };
    if (Array.isArray(v)) v.forEach(function (x) { keep(typeof x === "string" ? x : x.s, today); });
    else { (v.l || []).forEach(function (x) { keep(typeof x === "string" ? x : x.s, v.d); }); var hh = v.h || {}; for (var k in hh) keep(k, hh[k]); }
  } catch (e) {}
  return h;
}
function _recPrevSet(raw, today) { var h = _recHist(raw, today), set = {}; for (var k in h) set[k] = 1; return set; }
// 개장 직전(프리마켓) 한 번 더: 오늘 아침 추천 알림으로 보낸 종목이 프리마켓에서 어제 종가 대비 얼마나 움직였는지 알려줌
function recPreGapAlert() {
  var sh = _recSubSheet(), last = sh.getLastRow(); if (last < 2) return 0;
  var today = _FD(new Date(), "Asia/Seoul", "yyyy-MM-dd"), jobs = [], need = {};
  sh.getRange(2, 1, last - 1, 3).getValues().forEach(function (r) {
    if (String(r[1]) !== "rec" || !r[0]) return;
    try {
      var v = JSON.parse(String(r[2] || "")); if (!v || v.d !== today || !v.l || !v.l.length) return;
      jobs.push({t: String(r[0]), l: v.l}); v.l.forEach(function (x) { need[x.s] = 1; });
    } catch (e) {}
  });
  if (!jobs.length) return 0;
  var pre = fetchPreMarket(Object.keys(need)), cur = _watchCurTokens(), sent = 0;
  jobs.forEach(function (j) {
    try {
      var c = cur[_dev(j.t)] || {t: j.t, paused: false}; if (c.paused) return;
      var lines = j.l.map(function (x) {
        var q = pre[x.s]; if (!q || !(q.price > 0) || !(x.p > 0)) return x.s + " 프리마켓 거래 없음";
        var g = (q.price / x.p - 1) * 100;
        return x.s + " $" + q.price.toFixed(2) + " (종가 대비 " + (g >= 0 ? "+" : "") + g.toFixed(1) + "%)" + (g >= 3 ? " ⚠️ 갭 상승, 추격 주의" : g <= -3 ? " ⚠️ 갭 하락" : "");
      });
      sendToToken(c.t, "💡 개장 직전 · 오늘 신호 종목 프리마켓", lines.join("\n") + "\n(아침에 알린 종목이에요. 갭이 크면 한 번 더 보고 판단하세요)");
      sent++;
    } catch (e) {}
  });
  return sent;
}
