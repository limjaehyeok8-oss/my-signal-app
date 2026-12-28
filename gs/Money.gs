// ===== Money.gs : 계정별 총금액 기록 (월별) =====
// 본인과 관리자만 볼 수 있어요. 친구 목록·종목 공유에는 절대 넣지 않아요. 시세 호출(UrlFetch)은 안 써요 (구글 한도와 무관).
// 한 줄 = 한 사람: dev(기기) | {"2026-12": {v: 총금액, i: 넣은 돈, o: 뺀 돈}} | 고친 시각
function getMoneySheet() { return _sheet("money", ["dev", "json", "updatedAt"]); }
function _moneyClean(o) {
  var r = {}, n = 0;
  Object.keys(o && typeof o === "object" ? o : {}).sort().reverse().forEach(function (k) {
    var x = o[k] || {}, v = Number(x.v), i = Number(x.i || 0), q = Number(x.o || 0), ok = function (z) { return isFinite(z) && z >= 0 && z <= 1e13; };
    if (/^20\d{2}-(0[1-9]|1[0-2])$/.test(k) && v > 0 && ok(v) && ok(i) && ok(q) && n < 240) { r[k] = {v: Math.round(v), i: Math.round(i), o: Math.round(q)}; n++; }
  });
  return r;
}
function _moneyAll() {                                              // {기기: {row, data}}
  var sh = getMoneySheet(), last = sh.getLastRow(), m = {};
  if (last >= 2) sh.getRange(2, 1, last - 1, 2).getValues().forEach(function (r, i) {
    var d = String(r[0] || ""), o = {}; if (!d) return;
    try { o = _moneyClean(JSON.parse(r[1])); } catch (e) {}
    m[d] = {row: i + 2, data: o};
  });
  return m;
}
function _moneySave(dev, set, del) {                                // 바뀐 달만 합쳐서 저장 (다른 달은 그대로)
  var lock = LockService.getScriptLock(); lock.waitLock(10000);
  try {
    var cur = _moneyAll()[dev], d = cur ? cur.data : {}, add = _moneyClean(set), want = Object.keys(set && typeof set === "object" ? set : {});
    if (Object.keys(add).length !== want.length) return {ok: false, msg: "금액이나 달이 올바르지 않아요"};
    (Array.isArray(del) ? del : []).forEach(function (k) { delete d[String(k)]; });
    Object.keys(add).forEach(function (k) { d[k] = add[k]; });
    var sh = getMoneySheet(), v = [[dev, JSON.stringify(d), new Date()]];
    if (cur) sh.getRange(cur.row, 1, 1, 3).setValues(v); else sh.appendRow(v[0]);
    return {ok: true, data: d};
  } finally { lock.releaseLock(); }
}
function getMoney(token) {
  if (!isRegistered(token)) return {ok: false, msg: "먼저 '알림 받기'로 등록하세요"};
  var m = _moneyAll()[_dev(token)]; return {ok: true, data: m ? m.data : {}};
}
function setMoney(token, set, del) {
  if (!isRegistered(token)) return {ok: false, msg: "먼저 '알림 받기'로 등록하세요"};
  return _moneySave(_dev(token), set, del);
}
function _moneyUsers() {                                            // 지금 등록된 사람들 (기기 → 이름)
  var sh = getSheet(), last = sh.getLastRow(), names = _devNames(), m = {};
  if (last >= 2) sh.getRange(2, 1, last - 1, 1).getValues().forEach(function (r) { var d = _dev(r[0]); if (d) m[d] = names[d] ? _devLabel(names[d]) : "이름 없음"; });
  return m;
}
function adminMoney(token, key) {
  var ae = _adminErr(token, "", key); if (ae) return {ok: false, msg: ae, off: 1};
  var u = _moneyUsers(), all = _moneyAll(), me = _dev(token);
  return {ok: true, users: Object.keys(u).filter(function (d) { return d !== me; }).map(function (d) { return {dev: d, name: u[d], data: all[d] ? all[d].data : {}}; })};
}
function adminSetMoney(token, key, dev, set, del) {
  var ae = _adminErr(token, "", key); if (ae) return {ok: false, msg: ae, off: 1};
  dev = String(dev || ""); if (!_moneyUsers()[dev]) return {ok: false, msg: "그 사람을 찾지 못했어요"};
  return _moneySave(dev, set, del);
}
