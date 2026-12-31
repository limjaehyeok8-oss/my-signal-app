// ==========================================================
// Code.gs - 웹앱 진입점 / 알림 / 보유 종목 / 매일 점검
// (분석·차트·포트폴리오 표는 Analysis.gs에 있음)
// ==========================================================
var SPREADSHEET_ID = "1pxed003UARHf8-tPHZY6omLbxE0hGtnpzstcDQhkeew";
var TOKENS_SHEET = "tokens";
var HOLDINGS_SHEET = "holdings";

function getSheet() {
  var ss = SpreadsheetApp.openById(SPREADSHEET_ID);
  var sheet = ss.getSheetByName(TOKENS_SHEET);
  if (!sheet) {
    sheet = ss.insertSheet(TOKENS_SHEET);
    sheet.appendRow(["token", "createdAt", "paused"]);
  }
  return sheet;
}

function getHoldingsSheet() {
  var ss = SpreadsheetApp.openById(SPREADSHEET_ID);
  var sh = ss.getSheetByName(HOLDINGS_SHEET);
  if (!sh) {
    sh = ss.insertSheet(HOLDINGS_SHEET);
    sh.appendRow(["token", "symbol", "avgPrice", "updatedAt"]);
  }
  return sh;
}

function json(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}

// ==========================================================
// 웹앱 진입점
// ==========================================================
function doGet(e) {
  var p = (e && e.parameter) || {}; _UF_ACT = "GET:" + (p.action || "");
  if (p.action === "fearGreed") return json(fearGreedData());
  if (p.action === "qMove") return json(qMove());                 // 옛 실적 점수를 속성에서 시트로 (개수만 답함)
  if (p.action === "fetchStats") return json(fetchStatsData());
  if (p.action === "botDiag") { var bd = {fn: typeof setBotFollow + "/" + typeof getBotFollow + "/" + typeof botFollowRun}; try { var ss0 = getSheet().getParent(), b0 = ss0.getSheetByName("BotFollowMe"); bd.sheet = !!b0; bd.rows = b0 ? Math.max(0, b0.getLastRow() - 1) : 0; bd.head = b0 && b0.getLastRow() >= 1 ? b0.getRange(1, 1, 1, 4).getValues()[0] : null; bd.sample = b0 && b0.getLastRow() >= 2 ? b0.getRange(2, 2, Math.min(5, b0.getLastRow() - 1), 2).getValues() : []; } catch (e) { bd.err = String(e.message || e); } return json(bd); }
  return json({ok: true, time: new Date().toLocaleString("ko-KR", {timeZone: "Asia/Seoul"})});
}

function doPost(e) {
  try {
    var data = JSON.parse(e.postData.contents); _UF_ACT = String(data.action || "");
    var token = data.token;
    if (data.action === "analyzeFast" && data.ticker) _trc(data.ticker, "서버에 요청 도착(doPost)");
    var ex = handleExtra(data); if (ex) return json(ex);
    if (data.action === "register")      return json(registerToken(token));
    if (data.action === "setPaused")     return json(setPaused(token, data.paused));
    if (data.action === "addHolding")    return json(addHolding(token, data.symbol, data.avgPrice));
    if (data.action === "removeHolding") return json(removeHolding(token, data.symbol, data.quiet === true));
    if (data.action === "listHoldings")  return json(listHoldings(token));
    if (data.action === "search")        return json(searchSymbols(token, data.query));
    if (data.action === "analyze")       return json(analyzeCachedWeb(token, data.ticker, data.cb === 1, data.wb === 1));
    if (data.action === "portfolio")     return json(portfolioForWeb(token));
    if (data.action === "backtest")      return json(backtestForWeb(token, data.ticker, data.years));

    if (data.action === "send") {
      var secret = PropertiesService.getScriptProperties().getProperty("ADMIN_SECRET");
      if (!secret || data.secret !== secret) return json({ok: false, msg: "권한 없음"});
      return json(sendPush(data.title, data.body));
    }
    return json({ok: false, msg: "알 수 없는 action"});
  } catch (err) {
    return json({ok: false, msg: String(err)});
  }
}

// ==========================================================
// 토큰 등록 / 알림 끄기·켜기
// ==========================================================
function registerToken(token) {
  if (!token || typeof token !== "string" || token.length < 50) {
    return {ok: false, msg: "잘못된 토큰"};
  }
  var result, added = false;
  var lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    var sheet = getSheet();
    var last = sheet.getLastRow();
    if (last > 1) {
      var existing = sheet.getRange(2, 1, last - 1, 3).getValues();
      for (var i = 0; i < existing.length; i++) {
        if (existing[i][0] === token) { result = {ok: true, msg: "이미 등록됨", paused: existing[i][2] === true}; break; }
      }
    }
    if (!result) {
      sheet.appendRow([token, new Date(), false]);
      added = true;
      result = {ok: true, msg: "등록 성공", paused: false};
    }
  } finally {
    lock.releaseLock();
  }
  if (added) { try { mergeDeviceTokens(token); } catch (e) {} }   // 락을 놓은 뒤에 정리
  return result;
}

// 등록 확인 (30분 동안 기억해서 모든 요청이 빨라져요)
function isRegistered(token) {
  if (!token) return false;
  var cache = CacheService.getScriptCache();
  var key = "reg_" + Utilities.base64EncodeWebSafe(Utilities.computeDigest(Utilities.DigestAlgorithm.MD5, String(token)));
  if (cache.get(key)) return true;
  var sh = getSheet();
  var last = sh.getLastRow();
  if (last < 2) return false;
  var vals = sh.getRange(2, 1, last - 1, 1).getValues();
  for (var i = 0; i < vals.length; i++) {
    if (vals[i][0] === token) { try { cache.put(key, "1", 1800); } catch (e) {} return true; }
  }
  return false;
}

function setPaused(token, paused) {
  if (!token) return {ok: false, msg: "잘못된 토큰"};
  var lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    var sh = getSheet();
    var last = sh.getLastRow();
    if (last < 2) return {ok: false, msg: "등록된 기기가 아니에요"};
    var vals = sh.getRange(2, 1, last - 1, 1).getValues();
    for (var i = 0; i < vals.length; i++) {
      if (vals[i][0] === token) {
        sh.getRange(1, 3).setValue("paused");
        sh.getRange(i + 2, 3).setValue(paused === true);
        return {ok: true, paused: paused === true, msg: paused ? "알림을 껐어요" : "알림을 켰어요"};
      }
    }
    return {ok: false, msg: "등록된 기기가 아니에요"};
  } finally {
    lock.releaseLock();
  }
}

function getPausedSet() {
  var sh = getSheet();
  var last = sh.getLastRow();
  var set = {};
  if (last < 2) return set;
  sh.getRange(2, 1, last - 1, 3).getValues().forEach(function (r) {
    if (r[2] === true) set[r[0]] = true;
  });
  return set;
}

// ==========================================================
// FCM 인증 / 발송
// ==========================================================
function getAccessToken() {
  var cache = CacheService.getScriptCache();
  var cached = cache.get("fcm_access_token");
  if (cached) return cached;

  var props = PropertiesService.getScriptProperties();
  var clientEmail = props.getProperty("CLIENT_EMAIL");
  var privateKey = props.getProperty("PRIVATE_KEY").replace(/\\n/g, "\n");

  var now = Math.floor(Date.now() / 1000);
  var header = Utilities.base64EncodeWebSafe(JSON.stringify({alg: "RS256", typ: "JWT"}));
  var claim = Utilities.base64EncodeWebSafe(JSON.stringify({
    iss: clientEmail,
    scope: "https://www.googleapis.com/auth/firebase.messaging",
    aud: "https://oauth2.googleapis.com/token",
    iat: now,
    exp: now + 3600
  }));
  var unsigned = header + "." + claim;
  var signature = Utilities.base64EncodeWebSafe(
    Utilities.computeRsaSha256Signature(unsigned, privateKey)
  );

  var res = _UF("https://oauth2.googleapis.com/token", {
    method: "post",
    payload: {
      grant_type: "urn:ietf:params:oauth:grant-type:jwt-bearer",
      assertion: unsigned + "." + signature
    },
    muteHttpExceptions: true
  });
  var result = JSON.parse(res.getContentText());
  if (!result.access_token) throw new Error("토큰 발급 실패: " + res.getContentText());

  cache.put("fcm_access_token", result.access_token, 3000);
  return result.access_token;
}

// 종목 알림을 누르면 열리는 화면(내 종목)
var HOME_LINK = "https://limjaehyeok8-oss.github.io/my-signal-app/#home";

// 알림을 켠 전체 구독자에게 발송 (병렬 + 만료 토큰 자동 삭제)
function sendPush(title, body) {
  if (_isQuiet()) { _pushQPut("*", title, body, ""); return {ok: true, msg: "조용한 시간(자정~오전 7시) → 7시에 보내요"}; }
  return _sendPushNow(title, body);
}
function _sendPushNow(title, body) {
  var sheet = getSheet();
  var last = sheet.getLastRow();
  if (last < 2) return {ok: false, msg: "등록된 구독자 없음 (tokens 시트 확인)"};

  var tokens = sheet.getRange(2, 1, last - 1, 3).getValues()
    .filter(function (r) { return r[2] !== true; })
    .map(function (r) { return String(r[0]).trim(); })
    .filter(String);
  if (!tokens.length) return {ok: false, msg: "알림을 켠 구독자가 없어요"};

  try { logAlertMany(tokens, title, body); } catch (e) {}   // 전체 발송도 '받은 알림'에 기록
  var projectId = PropertiesService.getScriptProperties().getProperty("PROJECT_ID");
  var accessToken = getAccessToken();
  var url = "https://fcm.googleapis.com/v1/projects/" + projectId + "/messages:send";

  var requests = tokens.map(function (t) {
    return {
      url: url,
      method: "post",
      contentType: "application/json",
      headers: {Authorization: "Bearer " + accessToken},
      payload: JSON.stringify({message: {token: t, notification: {title: title, body: body}, data: {url: HOME_LINK}, webpush: {fcm_options: {link: HOME_LINK}}}}),
      muteHttpExceptions: true
    };
  });

  var responses = _UFA(requests);
  var success = 0, dead = [];
  responses.forEach(function (r, i) {
    var code = r.getResponseCode();
    if (code === 200) success++;
    else if (code === 404 || r.getContentText().indexOf("UNREGISTERED") > -1) dead.push(tokens[i]);
    else Logger.log("실패(" + code + "): " + r.getContentText());
  });

  if (dead.length) {                                  // 만료된 주소 정리: 그 기기의 마지막 토큰이면 지우지 않음 (친구 목록에서 사라짐 방지)
    var all = sheet.getRange(1, 1, sheet.getLastRow(), 1).getValues();
    var cnt = {};
    all.slice(1).forEach(function (r) { var d = _dev(String(r[0])); cnt[d] = (cnt[d] || 0) + 1; });
    for (var row = all.length - 1; row >= 1; row--) {
      var tk = all[row][0], dv = _dev(String(tk));
      if (dead.indexOf(tk) > -1 && cnt[dv] > 1) { sheet.deleteRow(row + 1); cnt[dv]--; }
    }
  }

  var msg = "성공 " + success + " / 전체 " + tokens.length + " / 삭제 " + dead.length;
  Logger.log(msg);
  return {ok: true, msg: msg};
}

// 특정 기기 한 곳에만 발송
function sendToToken(token, title, body, link, img) {
  if (_isQuiet()) { _pushQPut(token, title, body, link || ""); return; }
  _sendToTokenNow(token, title, body, link, img);
}

// 알림에 붙일 차트 그림 주소 (최근 60거래일 종가 + 20일선, 선택: 목표·손절선). QuickChart 그림을 알림 서버가 가져가 큰 사진으로 보여줌. 6시간 캐시
function _alertChartUrl(sym, lines) {
  try {
    var key = "ach1_" + sym + "_" + (lines || []).map(function (l) { return l[1]; }).join("_"), cache = CacheService.getScriptCache(), hit = cache.get(key);
    if (hit) return hit;
    var r = JSON.parse(_UF("https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(sym) + "?range=6mo&interval=1d", {muteHttpExceptions: true}).getContentText()).chart.result[0];
    var ts = r.timestamp || [], cl = r.indicators.quote[0].close || [], c = [], t = [];
    for (var i = 0; i < cl.length; i++) if (cl[i] != null) { c.push(cl[i]); t.push(ts[i]); }
    if (c.length < 30) return "";
    var ma = c.map(function (_, i) { if (i < 19) return null; var s = 0; for (var j = i - 19; j <= i; j++) s += c[j]; return Math.round(s / 20 * 100) / 100; });
    var n = Math.min(60, c.length), from = c.length - n, lab = [], px = [], mm = [];
    for (var k = from; k < c.length; k++) { lab.push(Utilities.formatDate(new Date(t[k] * 1000), "Asia/Seoul", "MM-dd")); px.push(Math.round(c[k] * 100) / 100); mm.push(ma[k]); }
    var ds = [{label: sym, data: px, borderColor: "#e8edf5", borderWidth: 3, pointRadius: 0, fill: false}, {label: "20일선", data: mm, borderColor: "#f5a623", borderWidth: 2, pointRadius: 0, fill: false}];
    (lines || []).forEach(function (l) { ds.push({label: l[0], data: px.map(function () { return l[1]; }), borderColor: l[2], borderWidth: 2, borderDash: [8, 6], pointRadius: 0, fill: false}); });
    var cfg = {type: "line", data: {labels: lab, datasets: ds}, options: {legend: {labels: {fontColor: "#c9d1e0", fontSize: 18}}, title: {display: true, text: sym + " 최근 60일", fontColor: "#fff", fontSize: 24}, scales: {xAxes: [{ticks: {fontColor: "#8a94a6", maxTicksLimit: 6, fontSize: 16}, gridLines: {color: "#222a3a"}}], yAxes: [{ticks: {fontColor: "#8a94a6", fontSize: 16}, gridLines: {color: "#222a3a"}}]}}};
    var url = "https://quickchart.io/chart?bkg=%23141a26&w=800&h=400&f=png&c=" + encodeURIComponent(JSON.stringify(cfg));
    if (url.length > 7000) return "";
    cache.put(key, url, 21600); return url;
  } catch (e) { return ""; }
}
function _sendToTokenNow(token, title, body, link, img) {
  try { logAlert(token, title, body); } catch (e) {}
  var projectId = PropertiesService.getScriptProperties().getProperty("PROJECT_ID");
  var res = _UF("https://fcm.googleapis.com/v1/projects/" + projectId + "/messages:send", {
    method: "post",
    contentType: "application/json",
    headers: {Authorization: "Bearer " + getAccessToken()},
    payload: JSON.stringify({message: {token: token, notification: img ? {title: title, body: body, image: img} : {title: title, body: body}, data: {url: link || HOME_LINK}, webpush: {fcm_options: {link: link || HOME_LINK}}}}),
    muteHttpExceptions: true
  });
  var code = res.getResponseCode();
  if (code !== 200) {
    Logger.log("푸시 실패(" + code + "): " + res.getContentText());
    if (code === 404 || res.getContentText().indexOf("UNREGISTERED") > -1) removeDeadToken(token);
  }
}

function removeDeadToken(token) {
  var sheet = getSheet(), vals = sheet.getRange(1, 1, sheet.getLastRow(), 1).getValues(), dv = _dev(String(token)), same = 0, r;
  for (r = 1; r < vals.length; r++) if (_dev(String(vals[r][0])) === dv) same++;
  if (same <= 1) return;                                // 그 기기의 마지막 토큰이면 지우지 않음
  for (r = vals.length; r >= 2; r--) {
    if (vals[r - 1][0] === token) sheet.deleteRow(r);
  }
  // 보유 종목은 지우지 않음 (같은 기기의 다른 토큰으로도 쓰이고, 친구 목록에서 사라지는 원인이 됨)
}

// ==========================================================
// 종목 검색 / 보유 종목 (웹앱에서 입력·조회·삭제)
// ==========================================================
function searchSymbols(token, query) {
  if (!isRegistered(token)) return {ok: false, msg: "먼저 '알림 받기'로 등록하세요"};
  query = String(query || "").trim().slice(0, 40);
  if (!query) return {ok: true, results: []};

  var cache = CacheService.getScriptCache();
  var key = "search2_" + encodeURIComponent(query.toLowerCase()).slice(0, 200);
  var cached = cache.get(key);
  if (cached) return JSON.parse(cached);

  // 한글로 검색하면 네이버 종목 자동완성으로 찾아요 (국장은 코드.KS / 코드.KQ, 미국 주식은 티커로 바꿔 줌)
  var mkt = "";                                                  // "국장 삼성전자" · "미장 엔비디아"처럼 앞에 시장 말을 붙여도 찾게 (말은 빼고 검색)
  var mm = /^(국장|한국|국내|코스피|코스닥|미장|미국)\s+|\s+(국장|한국|국내|코스피|코스닥|미장|미국)$/.exec(query);
  if (mm) { var w = mm[1] || mm[2]; mkt = /미장|미국/.test(w) ? "US" : "KR"; query = query.replace(mm[0], " ").trim(); }
  var coinLocal = _searchCoinLocal(query);                        // 코인: 비트코인·이더리움·BTC 등을 이름/약자로 바로 찾음
  if (coinLocal.length) { var outC = {ok: true, results: coinLocal}; cache.put(key, JSON.stringify(outC), 3600); return outC; }
  var etfLocal = _searchKrEtfLocal(query);                         // 한국 ETF: 앱에 들어 있는 ETF 목록(KODEX·TIGER 등)에서 이름·코드로 먼저 찾음
  if (/[가-힣]/.test(query) || etfLocal.length) {
    try {
      var kr = _searchNaver(query);
      if (etfLocal.length) { var seen = {}; etfLocal.forEach(function (x) { seen[x.symbol] = 1; }); kr = etfLocal.concat(kr.filter(function (x) { return !seen[x.symbol]; })).slice(0, 10); }
      if (mkt) { var kk = kr.filter(function (x) { return mkt === "KR" ? /\.(KS|KQ)$/.test(x.symbol) : !/\.(KS|KQ)$/.test(x.symbol); }); if (kk.length) kr = kk; }
      if (!kr.length && etfLocal.length) kr = etfLocal;
      if (kr.length) { var outK = {ok: true, results: kr}; cache.put(key, JSON.stringify(outK), 3600); return outK; }
    } catch (e) {}
  }

  var res = _UF(
    "https://query1.finance.yahoo.com/v1/finance/search?q=" + encodeURIComponent(query) +
    "&quotesCount=8&newsCount=0&lang=ko-KR",
    {headers: {"User-Agent": "Mozilla/5.0"}, muteHttpExceptions: true}
  );
  if (res.getResponseCode() !== 200) return {ok: false, msg: "검색 실패, 잠시 후 다시 시도하세요"};

  var quotes = (JSON.parse(res.getContentText()).quotes || [])
    .filter(function (q) { return q.symbol && (q.quoteType === "EQUITY" || q.quoteType === "ETF"); })
    .map(function (q) {
      return {symbol: q.symbol, name: q.shortname || q.longname || "", exchange: q.exchDisp || q.exchange || "", type: q.quoteType};
    });

  var out = {ok: true, results: quotes};
  cache.put(key, JSON.stringify(out), 3600);
  return out;
}

var _COINS = [["BTC", "비트코인"], ["ETH", "이더리움"], ["SOL", "솔라나"], ["XRP", "리플"], ["DOGE", "도지코인"], ["ADA", "에이다"], ["AVAX", "아발란체"], ["LINK", "체인링크"], ["DOT", "폴카닷"], ["BNB", "바이낸스코인"], ["TRX", "트론"], ["SHIB", "시바이누"], ["LTC", "라이트코인"]];
function _searchCoinLocal(query) {
  var q = String(query || "").toLowerCase().replace(/\s+/g, "").replace(/-usd$/, "").replace(/(코인|usd)$/, "");
  var out = [];
  if (!q || q === "코" || q.length < 2 && !/[가-힣]/.test(q)) return out;
  _COINS.forEach(function (c) {
    var t = c[0].toLowerCase();
    if (c[1].indexOf(q) !== -1 || t === q || (q.length >= 3 && t.indexOf(q) === 0)) out.push({symbol: c[0] + "-USD", name: c[1] + " (" + c[0] + ")", exchange: "코인", type: "CRYPTOCURRENCY"});
  });
  return out;
}

function _searchKrEtfLocal(query) {
  var q = String(query || "").toLowerCase().replace(/\s+/g, "").replace(/^타이거/, "tiger").replace(/^코덱스/, "kodex").replace(/^에이스/, "ace").replace(/^라이즈/, "rise").replace(/^솔(?=[^가-힣]|미국|국|코)/, "sol"), out = [];   // 한글 브랜드명도 통하게
  if (!q) return out;
  try {
    (typeof KR_ETFS !== "undefined" ? KR_ETFS : []).forEach(function (e) {
      var nm = String(e[1]).toLowerCase().replace(/\s+/g, "");
      if (out.length < 8 && (nm.indexOf(q) !== -1 || String(e[0]).indexOf(q) === 0)) out.push({symbol: e[0] + ".KS", name: e[1], exchange: "한국 ETF", type: "ETF"});
    });
  } catch (e) {}
  if (!out.length && /^[0-9][0-9A-Za-z]{5}$/.test(String(query).trim())) out.push({symbol: String(query).trim().toUpperCase() + ".KS", name: "코드 " + String(query).trim().toUpperCase(), exchange: "한국(코드로 찾음)", type: "ETF"});   // 6자리 코드를 직접 치면 그대로 분석
  return out;
}

function _searchNaver(query) {
  var r = _UF("https://ac.stock.naver.com/ac?q=" + encodeURIComponent(query) + "&target=stock",
    {headers: {"User-Agent": "Mozilla/5.0"}, muteHttpExceptions: true});
  if (r.getResponseCode() !== 200) return [];
  var items = JSON.parse(r.getContentText()).items || [], out = [];
  items.forEach(function (it) {
    if (!it || typeof it !== "object" || Array.isArray(it)) return;
    var code = String(it.code || "").toUpperCase(), type = String(it.typeCode || "").toUpperCase(), nation = String(it.nationCode || "").toUpperCase(), sym = "";
    if (nation === "KOR" || /^[0-9][0-9A-Z]{5}$/.test(code)) {
      if (type.indexOf("KONEX") !== -1) return;                     // 코넥스는 야후에 없어서 뺌
      sym = type.indexOf("KOSDAQ") !== -1 ? code + ".KQ" : code + ".KS";   // ETF·ETN 등 나머지는 코스피 시장(.KS)으로
    } else if (nation === "USA" && /^[A-Z.\-]{1,6}$/.test(code)) sym = code;
    else return;
    if (out.length < 8) out.push({symbol: sym, name: String(it.name || ""), exchange: String(it.typeName || it.typeCode || ""), type: "EQUITY"});
  });
  return out;
}

// 현재가 여러 개. 같은 가격을 4분 안에 또 받으면 구글 호출 없이 저장값을 써요 (10분 알림 한 번에 보유·관심·볼린저가 같은 종목을 세 번 받던 것 줄이기)
function _pxCachePut(map) {
  try { var put = {}; for (var s in map) { if (map[s] > 0) put["px1_" + s] = String(map[s]); } _putSym(put, 4, 240); } catch (e) {}
}
function fetchPrices(symbols) {
  var out = {}, need = [], hit = {};
  try { hit = CacheService.getScriptCache().getAll(symbols.map(function (s) { return "px1_" + s; })); } catch (e) {}
  symbols.forEach(function (s) { var v = Number(hit["px1_" + s]); if (v > 0) out[s] = v; else need.push(s); });
  if (!need.length) return out;
  if (_haSession() !== "정규장") {                                                  // 💸 정규장이 아닐 땐 가격이 안 변함 → 마감 뒤 깃허브가 저장한 종가(1시간 간격)가 있으면 그걸 씀 (미국 일반 종목만, 구글 요청 절약. 값은 야후와 같음)
    try {
      var sn = _pxSnap();
      if (sn && sn.__ts && sn.__ts * 1000 > _lastUsClose() + 30 * 60000) {
        need = need.filter(function (s) { if (/^[A-Z]{1,5}(-[A-Z])?$/.test(s) && sn[s] && sn[s].px > 0) { out[s] = sn[s].px; return false; } return true; });
        if (!need.length) return out;
      }
    } catch (eS) {}
  }
  var resps = null;
  try {
    resps = _UFA(need.map(function (s) {
      return {
        url: "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(s) + "?range=5d&interval=1d",
        muteHttpExceptions: true
      };
    }));
  } catch (eU) { resps = null; }                                                  // 구글 사용량 보호·한도 초과 등
  var got = {}, snap = null;
  need.forEach(function (sy, i) {
    var v = null;
    try { v = JSON.parse(resps[i].getContentText()).chart.result[0].meta.regularMarketPrice; } catch (e) { v = null; }
    if (v > 0) { out[sy] = v; got[sy] = v; return; }
    if (snap === null) snap = _pxSnap();                                           // 못 받은 종목은 깃허브가 1시간마다 저장한 값으로 대신 (구글 요청 1건)
    out[sy] = snap && snap[sy] && snap[sy].px > 0 ? snap[sy].px : null;
  });
  _pxCachePut(got);
  return out;
}
function _pxSnap() {                                                              // data/px.json (깃허브가 1시간마다 저장) 을 1시간 동안 저장해 두고 읽음
  try {
    var cache = CacheService.getScriptCache(), hit = cache.get("pxsnap2");
    if (hit) return JSON.parse(hit);
    _UF_BYPASS = true;
    var r;
    try { r = _UF("https://raw.githubusercontent.com/limjaehyeok8-oss/my-signal-app/main/data/px.json", {muteHttpExceptions: true}); } finally { _UF_BYPASS = false; }
    if (r.getResponseCode() !== 200) return {};
    var jj = JSON.parse(r.getContentText()), q = jj.q || {}, tiny = {};
    Object.keys(q).forEach(function (k) { tiny[k] = {px: q[k].px}; });
    tiny.__ts = jj.ts || 0;
    try { cache.put("pxsnap2", JSON.stringify(tiny), 3600); } catch (e) {}
    return tiny;
  } catch (e) { return {}; }
}

function addHolding(token, symbol, avgPrice) {
  if (!isRegistered(token)) return {ok: false, msg: "먼저 '알림 받기'로 등록하세요"};
  symbol = String(symbol || "").trim().toUpperCase();
  if (!/^[A-Z0-9.\-]{1,10}$/.test(symbol)) return {ok: false, msg: "티커 형식이 올바르지 않아요"};
  avgPrice = parseFloat(avgPrice);
  if (isNaN(avgPrice) || avgPrice <= 0) avgPrice = "";

  var okPx; _UF_BYPASS = true; try { okPx = fetchPrices([symbol])[symbol]; } finally { _UF_BYPASS = false; }   // 종목 확인 1건은 사용량 보호에 안 막히게 (매수 기록이 막히면 안 되므로)
  if (okPx == null) return {ok: false, msg: symbol + " 종목을 찾을 수 없어요"};

  var lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    var sh = getHoldingsSheet();
    var last = sh.getLastRow();
    if (last > 1) {
      var rows = sh.getRange(2, 1, last - 1, 2).getValues();
      for (var i = 0; i < rows.length; i++) {
        if (_dev(rows[i][0]) === _dev(token) && rows[i][1] === symbol) {
          sh.getRange(i + 2, 3, 1, 2).setValues([[avgPrice, new Date()]]);
          return {ok: true, msg: symbol + " 평단가 수정됨"};
        }
      }
    }
    sh.appendRow([token, symbol, avgPrice, new Date()]);
    return {ok: true, msg: symbol + " 등록 완료"};
  } finally {
    lock.releaseLock();
  }
}

function removeHolding(token, symbol, quiet) {
  symbol = String(symbol || "").trim().toUpperCase();
  var lock = LockService.getScriptLock();
  lock.waitLock(10000);
  var avg = 0, hidden = false;
  try {
    var sh = getHoldingsSheet(), removed = 0;
    var lastR = sh.getLastRow(), me = _dev(token);
    if (lastR >= 2) {
      var vals = sh.getRange(2, 1, lastR - 1, 6).getValues();          // 한 번에 읽고, 맞는 줄만 아래에서부터 삭제 (줄마다 시트를 읽던 걸 없앰)
      for (var r = vals.length - 1; r >= 0; r--) {
        var row = vals[r];
        if (row[1] === symbol && _dev(row[0]) === me) {
          if (Number(row[2]) > 0) avg = Number(row[2]);
          if (row[5] === 1 || row[5] === "1") hidden = true;
          sh.deleteRow(r + 2); removed++;
        }
      }
    }
    if (!removed) return {ok: false, msg: "해당 종목이 없어요"};
  } finally {
    lock.releaseLock();
  }
  try { _moneyTrade(_dev(token), "sell", symbol, 0, 0, ""); } catch (e) {}          // 앱에서 지운 종목도 자산 장부에서 지금 가격에 판 걸로
  var info = "";
  try { info = _notifySell(token, symbol, avg, hidden, quiet); } catch (e) { try { runLog("err", "매도 알림 실패: " + e.message); } catch (e2) {} }
  return {ok: true, msg: symbol + " 매도(삭제)됨" + info};
}

// 매도(삭제) 시 친구들에게 알림: 수익률·평단·매도가. 친구에게 숨긴 종목이면 보내지 않고, 평단 비공개면 평단은 뺌
function _notifySell(token, symbol, avg, hidden, quiet) {
  var px = null;
  try { px = fetchPrices([symbol])[symbol]; } catch (e) {}
  var pct = (avg > 0 && px != null) ? (px / avg - 1) * 100 : null;
  var mine = px != null ? (" · 매도가 $" + Number(px).toFixed(2) + (pct != null ? " · 수익률 " + (pct >= 0 ? "+" : "") + pct.toFixed(1) + "%" : "")) : "";
  if (quiet || hidden) return mine;
  var me = _myProfile(token), nm = me ? _displayName(me) : "친구";
  var showAvg = !me || me.showAvg;
  var title = "📤 " + nm + "님이 " + symbol + " 매도";
  var body = (pct != null ? "수익률 " + (pct >= 0 ? "+" : "") + pct.toFixed(1) + "%" : "수익률 정보 없음") +
    (showAvg && avg > 0 ? " · 평단 $" + avg.toFixed(2) : "") + (px != null ? " → 매도 $" + Number(px).toFixed(2) : "");
  var cur = _watchCurTokens(), n = 0;
  _friendDevs(token).forEach(function (d) {
    var c = cur[d]; if (!c || c.paused) return;
    sendToToken(c.t, title, body); n++;
  });
  return mine + (n ? " · 친구 " + n + "명에게 알림" : "");
}

function listHoldings(token) {
  var sh = getHoldingsSheet();
  var last = sh.getLastRow();
  if (last < 2) return {ok: true, holdings: []};
  var seenSym = {}, rows = [];
  sh.getRange(2, 1, last - 1, 3).getValues().forEach(function (r) {      // 같은 폰의 옛 토큰에 붙은 종목도 같이 보여줌
    if (_dev(r[0]) !== _dev(token) || !r[1]) return;
    if (seenSym[r[1]] !== undefined) rows[seenSym[r[1]]] = r; else { seenSym[r[1]] = rows.length; rows.push(r); }
  });
  var symbols = rows.map(function (r) { return r[1]; });
  var prices = symbols.length ? _cachedPrices(symbols) : {};
  var list = rows.map(function (r) {
    var avg = Number(r[2]) || null, price = prices[r[1]];
    return {symbol: r[1], avgPrice: avg, price: price, pnl: (avg && price) ? (price / avg - 1) * 100 : null};
  });
  return {ok: true, holdings: list};
}

// ==========================================================
// 매일 보유 종목 점검 + 개인별 푸시 (신호 없음도 포함)
// ==========================================================
var _signalCache = {};

// 보유 종목에 적힌 토큰이 옛날 것이어도, 그 기기의 "지금 살아 있는 토큰"으로 알림이 가게 묶어 줌
function _regroupByDevice(byToken) {
  var sh = getSheet(), last = sh.getLastRow(), cur = {};
  if (last >= 2) sh.getRange(2, 1, last - 1, 1).getValues().forEach(function (r) {
    var t = String(r[0] || "").trim(); if (t) cur[_dev(t)] = t;            // 같은 기기는 맨 아래(최신) 줄이 이김
  });
  var out = {}, seen = {};
  for (var tk in byToken) {
    var key = cur[_dev(tk)] || tk;
    out[key] = out[key] || []; seen[key] = seen[key] || {};
    byToken[tk].forEach(function (h) {
      var s = String(h.symbol).toUpperCase();
      if (seen[key][s] != null) out[key][seen[key][s]] = h; else { seen[key][s] = out[key].length; out[key].push(h); }
    });
  }
  return out;
}

function checkHoldingsAndAlert() {
  try { moneyDaily(); } catch (e) {}
  var day = new Date().getDay(); // 일(0), 월(1)엔 새 일봉이 없어서 건너뜀
  if (day === 0 || day === 1) return;

  var sh = getHoldingsSheet();
  var last = sh.getLastRow();
  if (last < 2) return;

  var byToken = {};
  sh.getRange(2, 1, last - 1, 3).getValues().forEach(function (r) {
    if (!r[0] || !r[1]) return;
    (byToken[r[0]] = byToken[r[0]] || []).push({symbol: r[1], avgPrice: Number(r[2]) || null});
  });

  byToken = _regroupByDevice(byToken);
  var paused = getPausedSet();
  _signalCache = {};
  for (var token in byToken) {
    if (paused[token]) continue;
    var withSignal = [], noSignal = [];
    byToken[token].forEach(function (h) {
      try {
        var r = checkOneHoldingAndAlert(h.symbol, h.avgPrice);
        (r.hasSignal ? withSignal : noSignal).push(r.text);
      } catch (e) {
        console.error(h.symbol + " 체크 실패: " + e.message);
      }
    });
    var all = withSignal.concat(noSignal); // 신호 있는 종목이 위로
    if (all.length) {
      var title = withSignal.length ? "📋 보유 종목 신호 " + withSignal.length + "건" : "📋 보유 종목 점검 (신호 없음)";
      sendToToken(token, title, all.join("\n\n"));
    }
  }
}

// 월봉 하이킨아시 상태: 마감된 달만 써서 마지막 마감 월봉의 색, 연속 개수. justClosed = 오늘(마지막 봉)이 그 달의 마지막 거래일이라 방금 마감됐다는 뜻
function monthHaState(d) {
  try {
    var ts = d.timestamps || []; if (!ts.length) return null;
    var tz = "America/New_York", mo = [], cur = "", i;
    for (i = 0; i < ts.length; i++) {
      var k = _FD(new Date(ts[i] * 1000), tz, "yyyy-MM");
      if (k !== cur) { cur = k; mo.push({k: k, o: d.opens[i], h: d.highs[i], l: d.lows[i], c: d.closes[i]}); }
      else { var x = mo[mo.length - 1]; x.h = Math.max(x.h, d.highs[i]); x.l = Math.min(x.l, d.lows[i]); x.c = d.closes[i]; }
    }
    var now = new Date(), lastDay = _FD(new Date(ts[ts.length - 1] * 1000), tz, "yyyy-MM-dd"), nowDay = _FD(now, tz, "yyyy-MM-dd");
    var hm = Number(_FD(now, tz, "HHmm")), nowYm = nowDay.slice(0, 7), lastYm = lastDay.slice(0, 7);
    var nx = new Date(new Date(ts[ts.length - 1] * 1000).getTime() + 86400000);
    while (["6", "7"].indexOf(_FD(nx, tz, "u")) > -1) nx = new Date(nx.getTime() + 86400000);
    var done = lastYm < nowYm || (lastDay === nowDay && hm >= 1610 && _FD(nx, tz, "yyyy-MM") !== lastYm);
    if (!done) mo.pop();
    if (mo.length < 4) return null;
    var ho = (mo[0].o + mo[0].c) / 2, hc = (mo[0].o + mo[0].h + mo[0].l + mo[0].c) / 4, bears = [];
    for (i = 1; i < mo.length; i++) { ho = (ho + hc) / 2; hc = (mo[i].o + mo[i].h + mo[i].l + mo[i].c) / 4; bears.push(hc < ho); }
    var bear = bears[bears.length - 1], n = 0;
    for (i = bears.length - 1; i >= 0 && bears[i] === bear; i--) n++;
    return {key: mo[mo.length - 1].k, bear: bear, count: n, justClosed: done && mo[mo.length - 1].k === lastYm};
  } catch (e) { return null; }
}

function getSymbolAlerts(symbol) {
  if (_signalCache[symbol]) return _signalCache[symbol];

  var base = "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(symbol);
  var resps = _UFA([
    {url: base + "?range=2y&interval=1d", muteHttpExceptions: true},
    {url: base + "?range=10y&interval=1wk", muteHttpExceptions: true}
  ]);
  if (resps[0].getResponseCode() !== 200 || resps[1].getResponseCode() !== 200) return null;

  var dData = processYahooData(JSON.parse(resps[0].getContentText()));
  var wData = processYahooData(JSON.parse(resps[1].getContentText()));
  if (!dData || dData.closes.length < 60 || !wData) return null;

  var len = dData.closes.length;
  var cp = dData.closes[len - 1];
  var haDaily = calculateHeikinAshi_GAS(dData);
  var haWeekly = calculateHeikinAshi_GAS(wData);
  var hLenW = haWeekly.closes.length;

  var longStopPrice = null;
  for (var i = hLenW - 1; i >= 1; i--) {
    if (haWeekly.closes[i] > haWeekly.opens[i] && haWeekly.closes[i - 1] <= haWeekly.opens[i - 1]) {
      longStopPrice = haWeekly.lows[i];
      break;
    }
  }
  if (!longStopPrice) longStopPrice = Math.min.apply(null, dData.lows.slice(-40));      // 깨졌다고 손절가를 내리지 않음

  var isHighpointSell = false;   // 백테스트(128종목·3,470번)에서 평소와 차이 없어 점수·알림에서 뺌

  var _fl = haSignalFlags(dData, haDaily);
  var _bw = _boxW(dData), todayBuySignal = !!_fl.buy[len - 1] && !(_bw != null && _bw < 50), todaySellSignal = !!_fl.sell[len - 1];

  var cloverToday = false;
  var isExtremeLowArr = calculateIsExtremeLowArray(dData);
  var hadExtremeLowRecent5 = false;
  for (var k = Math.max(0, len - 5); k < len; k++) {
    if (isExtremeLowArr[k]) { hadExtremeLowRecent5 = true; break; }
  }
  if (hadExtremeLowRecent5) {
    var todayBull = haDaily.closes[len - 1] > haDaily.opens[len - 1];
    var yestBear = len >= 2 ? haDaily.closes[len - 2] <= haDaily.opens[len - 2] : false;
    cloverToday = todayBull && yestBear;
  }

  var alerts = [];
  if (longStopPrice && cp < longStopPrice && len >= 2 && dData.closes[len - 2] >= longStopPrice) alerts.push("🚨 장기손절가(" + longStopPrice.toFixed(2) + "$) 이탈 - 현재가 " + cp.toFixed(2) + "$");   // 깬 날 한 번만
  try {                                                              // 🟢🔴 장기 매수·매도: 200일선 ±5% 밴드를 새로 넘었을 때, 🍀 주봉 초저점 (금요일 마감 기준)
    var _s200 = function (e) { if (e < 199) return null; var t = 0; for (var q = e - 199; q <= e; q++) t += dData.closes[q]; return t / 200; };
    var _a1 = _s200(len - 1), _a0 = _s200(len - 2);
    if (_a1 && _a0) {
      var _g1 = dData.closes[len - 1] / _a1 - 1, _g0 = dData.closes[len - 2] / _a0 - 1;
      if (_g1 >= 0.05 && _g0 < 0.05) alerts.push("🟢 장기 매수 신호 (200일선 +5% 위로 올라섬)");
      if (_g1 <= -0.05 && _g0 > -0.05) alerts.push("🔴 장기 매도 신호 (200일선 −5% 아래로 내려감)");
    }
    var _tz = "America/New_York", _ld = _FD(new Date(dData.timestamps[len - 1] * 1000), _tz, "yyyy-MM-dd");
    if (_FD(new Date(dData.timestamps[len - 1] * 1000), _tz, "u") === "5" && len >= 230) {
      var _dd = {o: dData.opens, h: dData.highs, l: dData.lows, c: dData.closes, dates: dData.timestamps.map(function (t) { return _FD(new Date(t * 1000), _tz, "yyyy-MM-dd"); })};
      try {                                                          // 주봉 AI 타점: 주봉 하이킨아시 전환 + 40주선 (금요일 마감)
        var _wh = botWeeklyHa(_dd.dates, _dd.o, _dd.h, _dd.l, _dd.c, true), _wn = _wh.green.length;
        if (_wn >= 42) {
          var _wc = _wh.end.map(function (ix) { return _dd.c[ix]; }), _m40 = 0;
          for (var _q = _wn - 40; _q < _wn; _q++) _m40 += _wc[_q];
          _m40 /= 40;
          if (_wh.green[_wn - 1] && !_wh.green[_wn - 2] && _wc[_wn - 1] > _m40) alerts.push("🟢 장기 매수 신호: 주봉 AI 타점 (주봉 하이킨아시 양봉 전환 + 40주선 위)");
          if (!_wh.green[_wn - 1] && _wh.green[_wn - 2] && _wc[_wn - 1] < _m40) alerts.push("🔴 장기 매도 신호: 주봉 AI 타점 (주봉 하이킨아시 음봉 전환 + 40주선 아래)");
        }
      } catch (e2) {}
      var _ht = _botHeat(_dd, symbol);
      if (_ht && _ht.lows && _ht.lows.length && _ht.lows[_ht.lows.length - 1] === _ld) alerts.push("🍀 장기 매수 신호: 주봉 초저점 (주봉 RSI 30 이하 + 볼린저 하단 이탈)");
    }
  } catch (e) {}
  var _mh = monthHaState(dData);
  if (_mh && _mh.bear && _mh.justClosed) alerts.push("🟥 월봉 하이킨아시 음봉 마감 (" + _mh.key + ") - 매도 신호 (다른 조건과 상관없이 표시)");
  if (isHighpointSell) alerts.push("🌋 초고점 매도 신호 발생 (주봉 과열 후 반전)");
  if (todaySellSignal) alerts.push("🔴 일반 매도 타점 발생 (일봉 하이킨아시 반전)");
  if (todayBuySignal) alerts.push("🟢 추가 매수 타점 발생 (일봉 하이킨아시 반전)");
  if (cloverToday) alerts.push("☘️ 저점매수 신호 발생");

  try {                                                              // 🔥🔥 초고점 2번째 이상 + 40주선 +150%↑ ("여기서 정리" 자리): 뜬 뒤 일주일 동안 매일 정리 알림
    var _td = dData.timestamps.map(function (t) { return _FD(new Date(t * 1000), "America/New_York", "yyyy-MM-dd"); });
    var _tp = _sparkTops(_td, dData.closes, dData.highs, 0);
    if (_tp && _tp.hot && _tp.hot.n >= 2 && _tp.hot.age <= 7) {
      var _wk = [], _lk = "";
      for (var _i = 0; _i < len; _i++) { var _k = botWeekKey(_td[_i]); if (_k === _lk) _wk[_wk.length - 1] = dData.closes[_i]; else { _wk.push(dData.closes[_i]); _lk = _k; } }
      if (_wk.length >= 40) {
        var _s40 = 0; for (var _j = _wk.length - 40; _j < _wk.length; _j++) _s40 += _wk[_j];
        var _g40 = cp / (_s40 / 40) - 1;
        if (_g40 >= 1.5) alerts.push("🚨 여기서 정리 (일주일간 매일 알림): 주봉 🔥🔥 초고점 " + _tp.hot.n + "번째 + 40주선 +" + Math.round(_g40 * 100) + "% — 과거에 이 자리 뒤 크게 빠진 경우가 많았어요");
      }
    }
  } catch (e) {}
  var ctx = getSignalContext(dData, wData, haDaily, haWeekly, symbol);
  try { alerts = alerts.concat(bondRiskAlerts(symbol, dData)); } catch (e) {}
  alerts = isRateEtf(symbol) ? [] : decorateAlerts(alerts, ctx);          // CD금리·KOFR 같은 예금 대용 ETF는 신호 알림을 안 보냄
  return (_signalCache[symbol] = {price: cp, alerts: alerts, ctx: ctx});
}

function checkOneHoldingAndAlert(symbol, avgPrice) {
  var info = getSymbolAlerts(symbol);
  if (!info) return {hasSignal: false, text: "🔸 " + symbol + ": 데이터 조회 실패"};

  var pnlLine = "";
  if (avgPrice) {
    var pnlPct = ((info.price - avgPrice) / avgPrice) * 100;
    pnlLine = "💰 평단가 " + avgPrice.toFixed(2) + "$ 대비 " + (pnlPct >= 0 ? "+" : "") + pnlPct.toFixed(1) + "%";
  }
  if (info.alerts.length === 0) {
    return {hasSignal: false, text: "🔸 " + symbol + ": 신호 없음 (현재가 " + info.price.toFixed(2) + "$)"};
  }
  var lines = info.alerts.slice();
  if (pnlLine) lines.push(pnlLine);
  return {hasSignal: true, text: "🔸 " + symbol + "\n" + lines.join("\n")};
}

// ==========================================================
// 두 파일이 같이 쓰는 기본 지표
// ==========================================================
// 분배금(배당) 기준일에 야후가 아직 과거 가격을 조정하지 않은 종목: 토스·증권사처럼 과거 가격을 분배금만큼 낮춰 이어 붙임 (가짜 폭락 신호 방지)
// [날짜(한국 yyyy-MM-dd), 분배금(원)] — 금액은 토스 전일 종가(85,290)와 야후 원본 종가(87,980)의 차이로 추정한 값
var DIV_ADJ = {"365780.KS": [["2026-12-29", 2690]]};
function _manualDivAdj(f, rawc, sym) {
  var list = sym && DIV_ADJ[sym]; if (!list) return;
  for (var j = 0; j < list.length; j++) {
    var k = -1;
    for (var i = 0; i < f.timestamps.length; i++) { if (new Date((f.timestamps[i] + 9 * 3600) * 1000).toISOString().slice(0, 10) >= list[j][0]) { k = i; break; } }
    if (k < 1) continue;
    var raw = rawc[k - 1], amt = list[j][1];
    if (!(raw > 0) || Math.abs(f.closes[k - 1] - raw) / raw > 0.002) continue;      // 야후가 이미 조정했으면 손대지 않음
    var fac = (raw - amt) / raw;
    for (var m = 0; m < k; m++) { f.opens[m] *= fac; f.highs[m] *= fac; f.lows[m] *= fac; f.closes[m] *= fac; }
  }
}
function processYahooData(data) {
  if (!data || !data.chart || !data.chart.result) return null;
  var res = data.chart.result[0];
  var q = res.indicators.quote[0];
  var adj = (res.indicators.adjclose && res.indicators.adjclose[0] && res.indicators.adjclose[0].adjclose)
    ? res.indicators.adjclose[0].adjclose
    : q.close;
  var timestamps = res.timestamp;
  var f = {opens: [], closes: [], highs: [], lows: [], volumes: [], dates: [], timestamps: []}, rawc = [];

  for (var i = 0; i < adj.length; i++) {
    if (adj[i] != null && q.open[i] != null && q.high[i] != null && q.low[i] != null && q.volume[i] != null) {
      rawc.push(q.close[i] != null ? parseFloat(q.close[i]) : parseFloat(adj[i]));
      var adk = (q.close[i] != null && q.close[i] > 0 && adj[i] > 0) ? adj[i] / q.close[i] : 1;   // 배당 조정 비율: 종가만 조정하고 시·고·저가는 그대로면 캔들이 전부 하락(파랑)으로 보임 → 같은 비율로 맞춤
      if (!isFinite(adk) || adk <= 0 || adk > 1.5) adk = 1;
      f.opens.push(parseFloat(q.open[i]) * adk);
      f.closes.push(parseFloat(adj[i]));
      f.highs.push(parseFloat(q.high[i]) * adk);
      f.lows.push(parseFloat(q.low[i]) * adk);
      f.volumes.push(parseFloat(q.volume[i]));
      var d = new Date(timestamps[i] * 1000);
      var m = (d.getMonth() + 1).toString().padStart(2, '0');
      var day = d.getDate().toString().padStart(2, '0');
      f.dates.push(m + "-" + day);
      f.timestamps.push(timestamps[i]);
    }
  }
  try { _manualDivAdj(f, rawc, res.meta && res.meta.symbol); } catch (e) {}
  var gran = res.meta && res.meta.dataGranularity;
  if (gran === "1d") {                                       // 휴장일에 야후가 붙이는 '거래량 0 · 시가=고가=저가=종가' 빈 봉은 지움 → 전 거래일 신호가 그대로 남음 (지수·환율처럼 원래 거래량 0인 종목은 앞 봉도 0이라 그대로 둠)
    var Z = f.closes.length - 1;
    while (Z >= 2 && f.volumes[Z] === 0 && f.volumes[Z - 1] > 0 && f.opens[Z] === f.closes[Z] && f.highs[Z] === f.lows[Z] && f.highs[Z] === f.closes[Z]) {
      ["opens", "closes", "highs", "lows", "volumes", "dates", "timestamps"].forEach(function (k) { f[k].pop(); });
      Z--;
    }
  }
  if (gran === "1wk" || gran === "1mo") {                  // 야후는 주봉·월봉 끝에 '오늘' 봉을 따로 하나 더 줌 → 같은 주·달이면 한 봉으로 합침
    var L = f.closes.length - 1;
    while (L >= 1 && _samePeriod(f.timestamps[L - 1], f.timestamps[L], gran)) {
      f.closes[L - 1] = f.closes[L]; f.highs[L - 1] = Math.max(f.highs[L - 1], f.highs[L]); f.lows[L - 1] = Math.min(f.lows[L - 1], f.lows[L]);
      f.volumes[L - 1] += f.volumes[L]; f.dates[L - 1] = f.dates[L]; f.timestamps[L - 1] = f.timestamps[L];
      ["opens", "closes", "highs", "lows", "volumes", "dates", "timestamps"].forEach(function (k) { f[k].pop(); });
      L--;
    }
  }
  return (f.closes.length > 0) ? f : null;
}

// 두 시각(초)이 같은 주(월요일 시작) / 같은 달인지 (gran: "1wk" | "1mo")
function _samePeriod(t1, t2, gran) {
  if (gran === "1mo") { var a = new Date(t1 * 1000), b = new Date(t2 * 1000); return a.getUTCFullYear() === b.getUTCFullYear() && a.getUTCMonth() === b.getUTCMonth(); }
  return Math.floor((Math.floor(t1 / 86400) + 3) / 7) === Math.floor((Math.floor(t2 / 86400) + 3) / 7);
}
// 직접 만든 배열(o,h,l,c,t)에서 끝의 같은 주·달 봉을 합침 (arr 의 null 은 건너뜀)
function _mergeLastPeriod(gran, t, o, h, l, c) {
  if (gran !== "1wk" && gran !== "1mo") return;
  var L = t.length - 1;
  while (L >= 1 && _samePeriod(t[L - 1], t[L], gran)) {
    c[L - 1] = c[L]; if (h) h[L - 1] = Math.max(h[L - 1], h[L]); if (l) l[L - 1] = Math.min(l[L - 1], l[L]); t[L - 1] = t[L];
    [o, h, l, c, t].forEach(function (a) { if (a) a.pop(); });
    L--;
  }
}

function calculateMA(data, period) {
  return data.length < period ? 0 : data.slice(-period).reduce(function (a, b) { return a + b; }, 0) / period;
}

function calculateHeikinAshi_GAS(yahooData) {
  var closes = yahooData.closes, opens = yahooData.opens, highs = yahooData.highs, lows = yahooData.lows;
  var len = closes.length;
  var haCloses = [], haOpens = [], haHighs = [], haLows = [];
  if (len === 0) return {closes: [], opens: [], highs: [], lows: []};
  haCloses.push((opens[0] + highs[0] + lows[0] + closes[0]) / 4);
  haOpens.push((opens[0] + closes[0]) / 2);
  haHighs.push(highs[0]);
  haLows.push(lows[0]);
  for (var i = 1; i < len; i++) {
    var c = (opens[i] + highs[i] + lows[i] + closes[i]) / 4;
    var o = (haOpens[i - 1] + haCloses[i - 1]) / 2;
    haCloses.push(c); haOpens.push(o);
    haHighs.push(Math.max(highs[i], o, c));
    haLows.push(Math.min(lows[i], o, c));
  }
  return {closes: haCloses, opens: haOpens, highs: haHighs, lows: haLows};
}

function calculateWilderRSI(closes, period) {
  if (!closes || closes.length <= period) return [];
  var rsi = [];
  var g = 0, l = 0;
  for (var i = 1; i <= period; i++) {
    var d = closes[i] - closes[i - 1];
    if (d >= 0) g += d; else l -= d;
  }
  var ag = g / period, al = l / period;
  for (var j = period + 1; j < closes.length; j++) {
    var dd = closes[j] - closes[j - 1];
    ag = (ag * (period - 1) + (dd >= 0 ? dd : 0)) / period;
    al = (al * (period - 1) + (dd < 0 ? -dd : 0)) / period;
    rsi.push(al === 0 ? 100 : 100 - (100 / (1 + (ag / al))));
  }
  return rsi;
}

function calculateBollingerUpperArray(closes, period, multiplier) {
  var result = [];
  for (var i = 0; i < closes.length; i++) {
    if (i < period - 1) { result.push(null); continue; }
    var slice = closes.slice(i - period + 1, i + 1);
    var ma = slice.reduce(function (a, b) { return a + b; }, 0) / period;
    var variance = slice.reduce(function (s, v) { return s + Math.pow(v - ma, 2); }, 0) / period;
    result.push(ma + Math.sqrt(variance) * multiplier);
  }
  return result;
}

function calculateBollingerLowerArray(closes, period, multiplier) {
  var result = [];
  for (var i = 0; i < closes.length; i++) {
    if (i < period - 1) { result.push(null); continue; }
    var slice = closes.slice(i - period + 1, i + 1);
    var ma = slice.reduce(function (a, b) { return a + b; }, 0) / period;
    var variance = slice.reduce(function (s, v) { return s + Math.pow(v - ma, 2); }, 0) / period;
    result.push(ma - Math.sqrt(variance) * multiplier);
  }
  return result;
}

// ☘️ 초저점: (저가 <= 볼린저 하단) AND (RSI14 <= 30)
function calculateIsExtremeLowArray(dData) {
  var closes = dData.closes, lows = dData.lows, len = closes.length;
  var rsi14Full = calculateWilderRSI(closes, 14);
  var rsiOffset = len - rsi14Full.length;
  var bbLowerFull = calculateBollingerLowerArray(closes, 20, 2);
  var isExtremeLow = new Array(len).fill(false);
  for (var i = 0; i < len; i++) {
    var rsiIdx = i - rsiOffset;
    var rsi = (rsiIdx >= 0 && rsiIdx < rsi14Full.length) ? rsi14Full[rsiIdx] : null;
    var bbLower = bbLowerFull[i];
    if (rsi !== null && bbLower !== null && lows[i] <= bbLower && rsi <= 30) isExtremeLow[i] = true;
  }
  return isExtremeLow;
}

// 장기 고점(주봉 과열) 매도 판정
function checkHighpointSellSignal(wData, haDaily) {
  var wCloses = wData.closes, wHighs = wData.highs, wLen = wCloses.length;
  if (wLen < 25) return false;
  var wRsiFull = calculateWilderRSI(wCloses, 14);
  var wBbUpperFull = calculateBollingerUpperArray(wCloses, 20, 2);
  var rsiOffset = wLen - wRsiFull.length;

  var isExtremeHigh = [];
  for (var i = 0; i < wLen; i++) {
    var rsiIdx = i - rsiOffset;
    var rsi = (rsiIdx >= 0 && rsiIdx < wRsiFull.length) ? wRsiFull[rsiIdx] : null;
    var bbUpper = wBbUpperFull[i];
    isExtremeHigh.push(rsi !== null && bbUpper !== null && wHighs[i] >= bbUpper && rsi >= 70);
  }
  var recentEdge = false;
  for (var j = Math.max(1, wLen - 2); j < wLen; j++) {
    if (isExtremeHigh[j] && !isExtremeHigh[j - 1]) { recentEdge = true; break; }
  }
  var hLenD = haDaily.closes.length;
  var dailyTurnedBearish = false;
  if (hLenD >= 2) {
    dailyTurnedBearish = haDaily.closes[hLenD - 1] <= haDaily.opens[hLenD - 1] &&
                         haDaily.closes[hLenD - 2] > haDaily.opens[hLenD - 2];
  }
  return recentEdge && dailyTurnedBearish;
}

// ==========================================================
// 트리거 설정 / 테스트
// ==========================================================

// 한 번만 실행: 매일 밤 10시 무렵 보유 종목 점검 (이미 만든 트리거가 있으면 먼저 삭제하세요)
function setupHoldingsTrigger() {
  ScriptApp.newTrigger("checkHoldingsAndAlert").timeBased().everyDays(1).atHour(22).nearMinute(5).create();
}

// 알림을 켠 전체 구독자에게 테스트 알림
function testSend() {
  Logger.log(JSON.stringify(sendPush("테스트", "푸시 알림이 정상 작동합니다!")));
}

// 보유 종목 점검을 지금 바로 실행
function testHoldingsCheck() {
  Logger.log("holdings 행 수: " + (getHoldingsSheet().getLastRow() - 1));
  checkHoldingsAndAlert();
  Logger.log("점검 완료");
}
function testSearchKr() { Logger.log(_UF("https://ac.stock.naver.com/ac?q=" + encodeURIComponent("인버스") + "&target=stock", {muteHttpExceptions: true}).getContentText().slice(0, 800)); Logger.log(JSON.stringify(_searchNaver("인버스"))); }


// ==========================================================
// 조용한 시간: 한국 시간 자정~오전 7시에 생긴 알림은 "pushQ" 시트에 모아 두었다가 7시 이후 첫 확인(10분 간격)에 보냄
// (많으면 한 통으로 묶음 · 12시간 넘게 묵은 건 버림)
// ==========================================================
var QUIET_END_H = 7;
function _isQuiet() { return Number(_FD(new Date(), "Asia/Seoul", "H")) < QUIET_END_H; }
function _pushQSheet() {
  var ss = getSheet().getParent(), sh = ss.getSheetByName("pushQ");
  if (!sh) { sh = ss.insertSheet("pushQ"); sh.appendRow(["time", "token", "title", "body", "link"]); }
  return sh;
}
function _pushQPut(token, title, body, link) {
  try { _pushQSheet().appendRow([new Date().getTime(), String(token), String(title || ""), String(body || ""), String(link || "")]); }
  catch (e) { try { runLog("err", "pushQ 저장 실패: " + e.message); } catch (e2) {} }
}
function flushPushQueue() {
  if (_isQuiet()) return "조용한 시간";
  var sh = _pushQSheet(), last = sh.getLastRow();
  if (last < 2) return "대기 알림 없음";
  var rows = sh.getRange(2, 1, last - 1, 5).getValues();
  sh.deleteRows(2, last - 1);                                            // 먼저 비워서 중복 발송 방지
  var cut = new Date().getTime() - 12 * 3600 * 1000, groups = {}, order = [];
  rows.forEach(function (r) {
    if (Number(r[0]) < cut) return;
    var k = String(r[1]); if (!groups[k]) { groups[k] = []; order.push(k); }
    var dup = groups[k].some(function (x) { return x[0] === r[2] && x[1] === r[3]; });
    if (!dup) groups[k].push([String(r[2]), String(r[3]), String(r[4] || "")]);
  });
  var n = 0;
  order.forEach(function (k) {
    var g = groups[k], title, body, link = "";
    if (g.length <= 3) {
      g.forEach(function (m) { try { if (k === "*") _sendPushNow(m[0], m[1]); else _sendToTokenNow(k, m[0], m[1], m[2] || undefined); n++; } catch (e) {} });
    } else {
      title = "🌙 밤사이 알림 " + g.length + "건";
      body = g.slice(0, 8).map(function (m) { return "• " + m[0]; }).join("\n") + (g.length > 8 ? "\n…외 " + (g.length - 8) + "건 (앱의 알림 기록에서 볼 수 있어요)" : "");
      try { if (k === "*") _sendPushNow(title, body); else _sendToTokenNow(k, title, body); n++; } catch (e) {}
    }
  });
  return "밤사이 알림 " + n + "통 발송";
}
