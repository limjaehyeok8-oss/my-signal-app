// ==========================================================
// Quality.gs — 🌟 유망 섹터 종목의 '실적 체력' 점수 (0~100, 야후 분기 재무 5개 분기 이상)
//  성장(25) · 성장 가속·둔화(10) · 영업이익 성장(10) · 총이익률(15) · 영업이익률(15) · 현금흐름(15) · 금융부채 vs 현금(15) · 선수금 증가(10) · 주식보상 부담(5)
//  자료가 없는 항목은 빼고 나머지로 100점 환산. 부채는 '이자 붙는 금융부채'만 보고, 고객이 먼저 낸 돈(선수금)은 부채로 안 치고 오히려 가점
//  결과는 종목별로 10일 저장(재무는 분기마다만 바뀜)해서 야후 호출을 아껴요
// ==========================================================
var Q_TYPES = ["OperatingRevenue", "GrossProfit", "OperatingIncome", "FreeCashFlow", "TotalDebt", "CashCashEquivalentsAndShortTermInvestments", "CurrentDeferredRevenue", "NonCurrentDeferredRevenue", "StockBasedCompensation"];
function _qSeries(item) { var k = item.meta.type[0], v = item[k]; return {k: String(k).replace("quarterly", ""), v: v ? v.filter(function (x) { return x && x.reportedValue; }).map(function (x) { return x.reportedValue.raw; }) : []}; }
function _qScore(ts) {
  var d = {}; ts.forEach(function (it) { var s = _qSeries(it); d[s.k] = s.v; });
  var rev = d.OperatingRevenue || [], gp = d.GrossProfit || [], oi = d.OperatingIncome || [], fcf = d.FreeCashFlow || [], debt = d.TotalDebt || [], cash = d.CashCashEquivalentsAndShortTermInvestments || [],
      dc = d.CurrentDeferredRevenue || [], dn = d.NonCurrentDeferredRevenue || [], sbc = d.StockBasedCompensation || [];
  var pts = 0, mx = 0, notes = [], chips = [], last = function (a) { return a.length ? a[a.length - 1] : null; }, sum4 = function (a) { return a.length >= 4 ? a.slice(-4).reduce(function (s, x) { return s + x; }, 0) : null; };
  var why = [], add = function (p, m) { pts += p; mx += m; }, chip = function (t, tone) { notes.push(t); chips.push([t, tone]); };
  var r1 = last(rev), r0 = rev.length >= 5 ? rev[rev.length - 5] : null, rt = sum4(rev);
  if (r1 && r0 && r0 > 0) { var g = (r1 / r0 - 1) * 100; add(g >= 30 ? 25 : g >= 20 ? 20 : g >= 10 ? 10 : g >= 0 ? 3 : 0, 25); chip("매출 " + (g >= 0 ? "+" : "") + g.toFixed(0) + "%", g >= 20 ? "g" : g >= 0 ? "m" : "b"); }
  if (r1 && r0 && r0 > 0 && rev.length >= 6 && rev[rev.length - 6] > 0) {                 // 성장 가속·둔화: 직전 분기 YoY 대비 이번 분기 YoY (6개 분기 이상 있을 때만)
    var gN = (r1 / r0 - 1) * 100, gP = (rev[rev.length - 2] / rev[rev.length - 6] - 1) * 100, dg2 = gN - gP;
    if (gN >= 0) { add(dg2 >= 5 ? 10 : dg2 >= 0 ? 7 : dg2 >= -5 ? 4 : 0, 10); chip("성장속도 " + (dg2 >= 0 ? "+" : "") + dg2.toFixed(0) + "%p (" + gP.toFixed(0) + "→" + gN.toFixed(0) + "%)", dg2 >= 0 ? "g" : dg2 >= -5 ? "m" : "b"); }
  }
  if (oi.length >= 5) {                                              // 영업이익 성장: 1년 전 같은 분기 대비
    var o1 = oi[oi.length - 1], o0 = oi[oi.length - 5];
    if (o0 > 0 && o1 > 0) { var og = (o1 / o0 - 1) * 100; add(og >= 30 ? 10 : og >= 10 ? 7 : og >= 0 ? 4 : 0, 10); chip("영업이익 " + (og >= 0 ? "+" : "") + og.toFixed(0) + "%", og >= 10 ? "g" : og >= 0 ? "m" : "b"); }
    else if (o0 <= 0 && o1 > 0) { add(10, 10); chip("영업이익 흑자전환", "g"); }
    else if (o0 > 0 && o1 <= 0) { add(0, 10); chip("영업이익 적자전환", "b"); }
    else if (o0 < 0 && o1 < 0) { var sh = o1 > o0; add(sh ? 4 : 0, 10); chip("영업이익 적자 " + (sh ? "축소" : "확대"), sh ? "m" : "b"); }
  }
  if (r1 && gp.length) { var gm = last(gp) / r1 * 100; add(gm >= 70 ? 15 : gm >= 60 ? 12 : gm >= 50 ? 8 : gm >= 30 ? 4 : 0, 15); chip("총이익률 " + gm.toFixed(0) + "%", gm >= 60 ? "g" : gm >= 40 ? "m" : "b"); }
  if (r1 && oi.length) {
    var om = last(oi) / r1 * 100, om0 = (rev.length >= 5 && oi.length >= 5 && rev[rev.length - 5] > 0) ? oi[oi.length - 5] / rev[rev.length - 5] * 100 : null, imp = om0 != null && om > om0 + 2;
    add(om >= 15 ? 15 : om >= 0 ? 12 : (om >= -20 && imp) ? 8 : imp ? 4 : 0, 15);
    chip(om >= 0 ? "영업이익률 " + om.toFixed(0) + "%" : "영업적자 " + om.toFixed(0) + "%" + (imp ? "·개선" : ""), om >= 0 ? "g" : imp ? "m" : "b");
    if (om < 0 && gp.length) {                                        // 적자 이유: 비용이 매출의 몇 %인지, 주식보상을 빼면 어떤지
      var gm2 = last(gp) / r1 * 100, ox = gm2 - om;
      why.push("영업비용(마케팅·개발·관리비)이 매출의 " + ox.toFixed(0) + "% — 총이익 " + gm2.toFixed(0) + "%로는 못 덮어서 적자");
      if (sbc.length) { var sq = last(sbc) / r1 * 100, ex = om + sq; if (sq > 0) { why.push("그중 주식 보상이 매출의 " + sq.toFixed(0) + "% (현금이 나가는 게 아니라 장부 비용)"); chip("주식보상 빼면 " + (ex >= 0 ? "+" : "") + ex.toFixed(0) + "%", ex >= 0 ? "g" : ex > om / 2 ? "m" : "b"); } }
      if (imp) why.push("1년 전보다 적자 폭은 줄어드는 중");
    }
  }
  var f4 = sum4(fcf);
  if (f4 != null && rt) { var fm = f4 / rt * 100; add(fm >= 20 ? 15 : fm >= 10 ? 12 : fm >= 0 ? 8 : 0, 15); chip("현금흐름 " + (fm >= 0 ? "+" : "") + fm.toFixed(0) + "%", fm >= 10 ? "g" : fm >= 0 ? "m" : "b"); }
  if (last(debt) != null && last(cash) != null) {
    var db = last(debt), ca = last(cash), net = ca >= db;
    add(net ? 15 : db <= ca * 2 ? 8 : db <= ca * 4 ? 4 : 0, 15); chip(net ? "순현금" : "부채 " + (db / Math.max(ca, 1)).toFixed(1) + "배", net ? "g" : db <= ca * 2 ? "m" : "b");
  }
  if (dc.length >= 5 && dn.length >= 5) {
    var dn1 = last(dc) + last(dn), dn0 = dc[dc.length - 5] + dn[dn.length - 5];
    if (dn0 > 0) { var dg = (dn1 / dn0 - 1) * 100; add(dg >= 15 ? 10 : dg >= 0 ? 6 : 0, 10); chip("선수금 " + (dg >= 0 ? "+" : "") + dg.toFixed(0) + "%", dg >= 15 ? "g" : dg >= 0 ? "m" : "b"); }
  }
  var s4 = sum4(sbc);
  if (s4 != null && rt) { var sr = s4 / rt * 100; add(sr <= 10 ? 5 : sr <= 20 ? 3 : 0, 5); }
  if (mx < 45) return null;                                        // 자료가 너무 적으면 점수 안 줌
  return {q: Math.round(pts / mx * 100), qn: notes.join(" · "), qc: chips, qw: why};
}
// 점수는 "quality" 시트에 저장 (스크립트 속성에 넣으면 50개가 넘어 설정 화면에서 속성 추가가 막힘). 한 줄 = "Q_티커" | JSON
function _qSheet() { return _sheet("quality", ["key", "json"]); }
function _qAll() { var sh = _qSheet(), last = sh.getLastRow(), m = {}; if (last >= 2) sh.getRange(2, 1, last - 1, 2).getValues().forEach(function (r) { if (r[0]) m[String(r[0])] = String(r[1]); }); return m; }
function _qSave(put, keepOld) {                                      // keepOld: 시트에 이미 있는 종목은 안 덮음 (옮길 때)
  var lock = LockService.getScriptLock(); lock.waitLock(15000);
  try {
    var m = _qAll(); Object.keys(put).forEach(function (k) { if (!keepOld || !m[k]) m[k] = put[k]; });
    var rows = Object.keys(m).map(function (k) { return [k, m[k]]; }); if (rows.length) _qSheet().getRange(2, 1, rows.length, 2).setValues(rows);
    SpreadsheetApp.flush();
  } finally { lock.releaseLock(); }
}
// 속성에 남은 옛 점수(Q_)를 시트로 옮기고, 시트에 잘 들어간 것만 속성에서 지움. 다른 속성은 안 건드림. 여러 번 불러도 됨
function qMove() {
  var p = PropertiesService.getScriptProperties(), all = p.getProperties(), t0 = Date.now(), old = {}, n = 0;
  Object.keys(all).forEach(function (k) { if (/^Q_[A-Z0-9.\-^=]+$/.test(k) && String(all[k]).charAt(0) === "{") old[k] = all[k]; });
  var ks = Object.keys(old);
  if (ks.length) { _qSave(old, true); var now = _qAll(); ks.forEach(function (k) { if (now[k] && Date.now() - t0 < 25000) { p.deleteProperty(k); n++; } }); }
  var uf = Object.keys(all).filter(function (k) { return /^UF_\d{8}$/.test(k); }).sort().slice(0, -7);        // 하루에 하나씩 쌓이는 호출 횟수 기록은 최근 7일치만 (화면엔 3일치만 보임)
  uf.forEach(function (k) { p.deleteProperty(k); });
  return {ok: true, moved: n, left: ks.length - n, props: Object.keys(all).length - n - uf.length};
}
// next 목록 중 상승추세인 종목에 q, qn 채우기 (최대 maxN개, 시간 남을 때만)
function _qualityFill(nexts, t0, maxN) {
  try { qMove(); } catch (e) {}
  var all = _qAll(), today = _FD(new Date(), "Asia/Seoul", "yyyyMMdd"), todayN = Number(today), need = [], put = {};
  var cand = nexts.filter(function (x) { return x.up && !x.jk; }).sort(function (a, b) { return (b.m3 || 0) - (a.m3 || 0); }).slice(0, maxN);
  cand.forEach(function (x) {
    var raw = all["Q_" + x.s], hit = null;
    if (raw) { try { var o = JSON.parse(raw); if (todayN - Number(o.d) <= 10 && o.v === 2) hit = o; } catch (e) {} }
    if (hit) { if (hit.q != null) { x.q = hit.q; x.qn = hit.qn; } } else need.push(x);
  });
  if (!need.length) return;
  var a = _yhAuth(false); if (!a) return;
  var now = Math.floor(Date.now() / 1000), p1 = now - 1100 * 86400;
  for (var i = 0; i < need.length; i += 30) {
    if (Date.now() - t0 > 5.3 * 60 * 1000) break;
    var ch = need.slice(i, i + 30), reqs = ch.map(function (x) {
      return {url: "https://query1.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/" + encodeURIComponent(x.s) + "?type=" + Q_TYPES.map(function (t) { return "quarterly" + t; }).join(",") + "&period1=" + p1 + "&period2=" + now + "&crumb=" + encodeURIComponent(a.crumb),
              muteHttpExceptions: true, headers: {"User-Agent": a.ua, "Cookie": a.cookie}};
    }), rs;
    try { rs = _UFA(reqs); } catch (e) { continue; }
    ch.forEach(function (x, j) {
      try {
        if (rs[j].getResponseCode() !== 200) return;
        var sc = _qScore(JSON.parse(rs[j].getContentText()).timeseries.result);
        put["Q_" + x.s] = JSON.stringify({v: 2, d: today, q: sc ? sc.q : null, qn: sc ? sc.qn : ""});
        if (sc) { x.q = sc.q; x.qn = sc.qn; }
      } catch (e) {}
    });
  }
  try { if (Object.keys(put).length) _qSave(put); } catch (e) {}
}
function testQuality() { var xs = [{s: "NTSK", up: 1, m3: 1}, {s: "SAIL", up: 1, m3: 1}, {s: "CRWD", up: 1, m3: 1}, {s: "PANW", up: 1, m3: 1}]; _qualityFill(xs, Date.now(), 10); Logger.log(JSON.stringify(xs)); }

// 종목 하나의 실적 체력 점수 (종목분석 화면용, 10일 저장). 재무 자료가 없는 종목(ETF·일부 해외 상장)은 null
function qualityOne(sym) {
  var cache = CacheService.getScriptCache(), ck = "qual4_" + sym, hit = cache.get(ck);
  if (hit) { try { var o = JSON.parse(hit); return o.q == null ? null : o; } catch (e) {} }
  var a = _yhAuth(false); if (!a) return null;
  var now = Math.floor(Date.now() / 1000);
  var r = _UF("https://query1.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/" + encodeURIComponent(sym) + "?type=" + Q_TYPES.map(function (t) { return "quarterly" + t; }).join(",") + "&period1=" + (now - 1100 * 86400) + "&period2=" + now + "&crumb=" + encodeURIComponent(a.crumb),
    {muteHttpExceptions: true, headers: {"User-Agent": a.ua, "Cookie": a.cookie}});
  if (r.getResponseCode() !== 200) return null;
  var sc = _qScore(JSON.parse(r.getContentText()).timeseries.result);
  try { cache.put(ck, JSON.stringify(sc || {q: null}), 21600); } catch (e) {}
  return sc;
}
