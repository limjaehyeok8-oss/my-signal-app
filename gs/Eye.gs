// ===== Eye.gs : 👁 눈 학습 답 저장 (차트 번호 → 0 별로 / 1 괜찮음 / 2 모름). 야후 호출 없음 =====
function _eyeRow(token) {
  var ss = getSheet().getParent(), sh = ss.getSheetByName("eye"), me = _dev(token), at = -1, json = "{}";
  if (!sh) { sh = ss.insertSheet("eye"); sh.getRange(1, 1, 1, 2).setValues([["dev", "json"]]); }
  var last = sh.getLastRow();
  if (last >= 2) sh.getRange(2, 1, last - 1, 2).getValues().forEach(function (r, i) { if (String(r[0]) === me) { at = i + 2; json = String(r[1] || "{}"); } });
  return {sh: sh, at: at, json: json, me: me};
}
function getEye(token) {
  if (!isRegistered(token)) return {ok: false, msg: "먼저 등록해 주세요"};
  var r = _eyeRow(token), m = {}; try { m = JSON.parse(r.json); } catch (e) {}
  return {ok: true, labels: m};
}
function saveEye(token, labels) {
  if (!isRegistered(token)) return {ok: false, msg: "먼저 등록해 주세요"};
  var m = {}, n = 0;
  Object.keys(labels || {}).forEach(function (k) { var v = Number(labels[k]); if (/^\d{1,4}$/.test(k) && (v === 0 || v === 1 || v === 2) && n < 2000) { m[k] = v; n++; } });
  var lock = LockService.getScriptLock(); lock.waitLock(10000);
  try { var r = _eyeRow(token); if (r.at > 0) r.sh.getRange(r.at, 2).setValue(JSON.stringify(m)); else r.sh.appendRow([r.me, JSON.stringify(m)]); } finally { lock.releaseLock(); }
  return {ok: true, n: n};
}
