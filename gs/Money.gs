// ===== Money.gs : 계정별 총금액 기록 (월별) =====
// 본인과 관리자만 볼 수 있어요. 친구 목록·종목 공유에는 절대 넣지 않아요. 시세 호출(UrlFetch)은 안 써요 (구글 한도와 무관).
// 한 줄 = 한 사람: dev(기기) | {"2026-12": {v: 총금액, i: 넣은 돈, o: 뺀 돈, s: 첫 달 시작 금액}} | 고친 시각 | 장부 {cash: 남은 현금, pos: {종목: {q: 주수, a: 평단, l: 마지막 가격}}, t: 최근 기록}
function getMoneySheet() { return _sheet("money", ["dev", "json", "updatedAt", "book"]); }
function _moneyClean(o) {
  var r = {}, n = 0;
  Object.keys(o && typeof o === "object" ? o : {}).sort().reverse().forEach(function (k) {
    var x = o[k] || {}, v = Number(x.v), i = Number(x.i || 0), q = Number(x.o || 0), ok = function (z) { return isFinite(z) && z >= 0 && z <= 1e13; };
    if (/^20\d{2}-(0[1-9]|1[0-2])$/.test(k) && v > 0 && ok(v) && ok(i) && ok(q) && n < 240) { r[k] = {v: Math.round(v), i: Math.round(i), o: Math.round(q)}; if (Number(x.s) > 0 && ok(Number(x.s))) r[k].s = Math.round(Number(x.s)); n++; }
  });
  return r;
}
function _moneyAll() {                                              // {기기: {row, data}}
  var sh = getMoneySheet(), last = sh.getLastRow(), m = {};
  if (last >= 2) sh.getRange(2, 1, last - 1, 4).getValues().forEach(function (r, i) {
    var d = String(r[0] || ""), o = {}, b = {}; if (!d) return;
    try { b = JSON.parse(r[3] || "{}") || {}; } catch (e) {}
    if (!b.pos) b = {cash: null, pos: {}, t: []};
    try { o = _moneyClean(JSON.parse(r[1])); } catch (e) {}
    m[d] = {row: i + 2, data: o, book: b};
  });
  return m;
}
// ── 산 종목과 총금액 잇기 (한국 종목만) ──  총금액 = 남은 현금 + 산 주수 × 지금 가격. 세금·수수료·분배금은 안 넣음 → 총금액을 새로 적으면 거기에 맞춰짐
function _moneyLast(d) { return Object.keys(d).sort().pop() || ""; }
function _moneyPx(books) { var s = {}; books.forEach(function (b) { Object.keys(b.pos).forEach(function (k) { s[k] = 1; }); }); s = Object.keys(s); try { return s.length ? _cachedPrices(s) : {}; } catch (e) { return {}; } }
function _moneyStock(b, px) { return Object.keys(b.pos).reduce(function (t, k) { var p = b.pos[k]; return t + p.q * (Number(px[k]) || p.l || p.a); }, 0); }
function _moneyVal(x, v) { var r = {v: Math.max(1, Math.round(v)), i: (x && x.i) || 0, o: (x && x.o) || 0}; if (x && x.s) r.s = x.s; return r; }
function _moneyStart(d, b) {                                        // 첫 달도 수익률이 나오게 시작 금액을 남김 (이번 달이 첫 기록일 때만). 산 종목이 있으면 산 가격 기준
  var k = _FD(new Date(), "Asia/Seoul", "yyyy-MM"), x = d[k]; if (!x || x.s || Object.keys(d).sort()[0] !== k) return;
  var s = (b.cash != null && Object.keys(b.pos).length ? Object.keys(b.pos).reduce(function (t, q) { return t + b.pos[q].q * b.pos[q].a; }, b.cash) : x.v) - (x.i || 0) + (x.o || 0); if (s > 0) x.s = Math.round(s);
}
function _moneyPut(dev, cur, d, b) { var v = [[dev, JSON.stringify(d), new Date(), JSON.stringify(b)]], sh = getMoneySheet(); if (cur) sh.getRange(cur.row, 1, 1, 4).setValues(v); else sh.appendRow(v[0]); }
function _moneyLive(d, b, px) {                                     // 산 종목이 있으면 이번 달 총금액을 지금 가격으로 바꿔서 줌
  _moneyStart(d, b); var ks = Object.keys(b.pos); if (!ks.length) return {ok: true, data: d};
  if (b.cash != null) { var k = _FD(new Date(), "Asia/Seoul", "yyyy-MM"); d[k] = _moneyVal(d[k], b.cash + _moneyStock(b, px)); }
  return {ok: true, data: d, book: {cash: b.cash == null ? null : Math.round(b.cash), pos: ks.map(function (s) { var p = b.pos[s]; return {s: s, q: p.q, a: p.a, p: Number(px[s]) || p.l || p.a}; })}};
}
function _moneyTrade(dev, side, sym, q, p, key) {                   // 장부에 한 건 반영. q = 0 이면 전부 팖
  var lock = LockService.getScriptLock(); lock.waitLock(10000);
  try {
    var cur = _moneyAll()[dev]; if (!cur && side === "sell") return {ok: true, none: true};
    var d = cur ? cur.data : {}, b = cur ? cur.book : {cash: null, pos: {}, t: []}, px = _moneyPx([b]), lk = _moneyLast(d), o = b.pos[sym];
    if (key && b.t.indexOf(key) > -1) return {ok: true, dup: true};
    if (b.cash == null && lk) b.cash = d[lk].v - _moneyStock(b, px);
    _moneyStart(d, b);
    if (side === "buy") {
      if (b.cash != null && q * p > b.cash + 10000) return {ok: false, msg: "남은 현금보다 많이 산 걸로 나와요. 주수와 가격을 확인해 주세요"};
      b.pos[sym] = {q: (o ? o.q : 0) + q, a: o ? (o.q * o.a + q * p) / (o.q + q) : p, l: p}; if (b.cash != null) b.cash -= q * p;
    } else {
      if (!o) return {ok: true, none: true};
      if (q > o.q) return {ok: false, msg: "가진 주수(" + o.q + "주)보다 많아요"};
      var n = q || o.q, sp = p || Number(px[sym]) || o.l || o.a; if (b.cash != null) b.cash += n * sp;
      if (n === o.q) delete b.pos[sym]; else o.q -= n;
    }
    if (key) b.t = b.t.concat([key]).slice(-30);
    if (b.cash != null) { var k = _FD(new Date(), "Asia/Seoul", "yyyy-MM"); px[sym] = px[sym] || p; d[k] = _moneyVal(d[k], b.cash + _moneyStock(b, px)); }
    _moneyPut(dev, cur, d, b);
    return {ok: true, linked: b.cash != null, left: b.pos[sym] ? b.pos[sym].q : 0, avg: b.pos[sym] ? b.pos[sym].a : 0};
  } finally { lock.releaseLock(); }
}
function recordTrade(token, side, symbol, qty, price, nth) {        // rec.html (피클 카드의 샀음·팔았음 기록)에서 부름. 같은 날 같은 내용은 한 번만 (주소를 두 번 열어도 안 겹침, 진짜 두 번 샀으면 nth = 2)
  if (!isRegistered(token)) return {ok: false, msg: "먼저 '알림 받기'로 등록하세요"};
  symbol = String(symbol || "").trim().toUpperCase(); var q = Number(qty || 0), p = Number(price || 0), dev = _dev(token), buy = side === "buy";
  if (!buy && side !== "sell") return {ok: false, msg: "샀는지 팔았는지 알 수 없어요"};
  if (!/^[0-9A-Z]{6}\.(KS|KQ)$/.test(symbol)) return {ok: false, msg: "한국 종목만 총금액에 이을 수 있어요"};
  if (!(q >= 0 && q <= 1e7) || q !== Math.floor(q) || (buy && !q)) return {ok: false, msg: "주수를 숫자로 적어주세요"};
  if (!(p >= 0) || (buy && !p)) return {ok: false, msg: "산 가격을 적어주세요"};
  var now = Number(fetchPrices([symbol])[symbol]) || 0; if (buy && !now) return {ok: false, msg: symbol + " 종목을 찾을 수 없어요"};
  if (p && now && (p > now * 1.35 || p < now * 0.65)) return {ok: false, msg: "가격이 지금 시세(" + now.toLocaleString() + "원)와 너무 달라요. 한 주 가격을 적어주세요"};
  var r = _moneyTrade(dev, side, symbol, q, p || now, !q ? "" : [_FD(new Date(), "Asia/Seoul", "yyyyMMdd"), side, symbol, q, p, Number(nth) || 1].join("|"));
  if (!r.ok || r.dup) return r;
  if (buy) { var h = addHolding(token, symbol, r.avg); if (!h.ok) return h; }
  else if (!r.left) { var x = removeHolding(token, symbol, true); if (!x.ok && r.none) return x; }
  return {ok: true, linked: !!r.linked, none: !!r.none, left: r.left || 0};
}
function moneyDaily() {                                             // 하루 한 번(보유 종목 점검 때) 그날 총금액을 남김 → 달이 바뀌어도 지난달 마지막 금액이 남음
  var all = _moneyAll(), ds = Object.keys(all).filter(function (d) { return all[d].book.cash != null && Object.keys(all[d].book.pos).length; }); if (!ds.length) return 0;
  var px = _moneyPx(ds.map(function (d) { return all[d].book; })), lock = LockService.getScriptLock(); lock.waitLock(20000);
  try { var now = _moneyAll(); ds.forEach(function (d) { var c = now[d]; if (!c || c.book.cash == null || !Object.keys(c.book.pos).length) return; Object.keys(c.book.pos).forEach(function (s) { if (Number(px[s])) c.book.pos[s].l = Number(px[s]); }); _moneyLive(c.data, c.book, px); _moneyPut(d, c, c.data, c.book); }); } finally { lock.releaseLock(); }
  return ds.length;
}
function _moneySave(dev, set, del) {                                // 바뀐 달만 합쳐서 저장 (다른 달은 그대로)
  var lock = LockService.getScriptLock(); lock.waitLock(10000);
  try {
    var cur = _moneyAll()[dev], d = cur ? cur.data : {}, book = cur ? cur.book : {cash: null, pos: {}, t: []}, add = _moneyClean(set), want = Object.keys(set && typeof set === "object" ? set : {});
    if (Object.keys(add).length !== want.length) return {ok: false, msg: "금액이나 달이 올바르지 않아요"};
    _moneyStart(d, book);
    (Array.isArray(del) ? del : []).forEach(function (k) { delete d[String(k)]; });
    Object.keys(add).forEach(function (k) { var s = add[k].s || (d[k] && d[k].s); d[k] = add[k]; if (s) d[k].s = s; });
    var lk = _moneyLast(d), px = _moneyPx([book]);
    if (!lk) book.cash = null; else if (add[lk] || book.cash == null) book.cash = d[lk].v - _moneyStock(book, px);   // 직접 적은 총금액이 기준: 산 종목을 뺀 나머지가 남은 현금
    _moneyStart(d, book); _moneyPut(dev, cur, d, book);
    return _moneyLive(d, book, px);
  } finally { lock.releaseLock(); }
}
function getMoney(token) {
  if (!isRegistered(token)) return {ok: false, msg: "먼저 '알림 받기'로 등록하세요"};
  var m = _moneyAll()[_dev(token)]; return m ? _moneyLive(m.data, m.book, _moneyPx([m.book])) : {ok: true, data: {}};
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
  var u = _moneyUsers(), all = _moneyAll(), me = _dev(token), px = _moneyPx(Object.keys(all).map(function (d) { return all[d].book; }));
  return {ok: true, users: Object.keys(u).filter(function (d) { return d !== me; }).map(function (d) { var z = all[d] ? _moneyLive(all[d].data, all[d].book, px) : {data: {}}; return {dev: d, name: u[d], data: z.data, book: z.book}; })};
}
function adminSetMoney(token, key, dev, set, del) {
  var ae = _adminErr(token, "", key); if (ae) return {ok: false, msg: ae, off: 1};
  dev = String(dev || ""); if (!_moneyUsers()[dev]) return {ok: false, msg: "그 사람을 찾지 못했어요"};
  return _moneySave(dev, set, del);
}
