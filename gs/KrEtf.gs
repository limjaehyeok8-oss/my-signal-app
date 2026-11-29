// ==========================================================
// KrEtf.gs — 🇰🇷 한국 상장 ETF 한눈에 보기 (나스닥100·S&P500·커버드콜·배당·반도체·채권·금)
// 야후 일봉으로 수익률·200일선 대비·분배율(최근 12개월 분배금 ÷ 현재가)·거래대금을 계산해 30분 저장해요.
// 코드는 야후에서 실제로 가격이 나오는 것만 넣었어요. 추가/삭제는 아래 목록에서 하세요: [코드, 이름, 묶음]
// ==========================================================
var KR_ETFS = [
  ["133690", "TIGER 미국나스닥100", "나스닥100"], ["379810", "KODEX 미국나스닥100", "나스닥100"], ["367380", "ACE 미국나스닥100", "나스닥100"], ["368590", "RISE 미국나스닥100", "나스닥100"],
  ["441680", "TIGER 미국나스닥100커버드콜(합성)", "나스닥 커버드콜"], ["494300", "KODEX 미국나스닥100커버드콜", "나스닥 커버드콜"], ["486290", "TIGER 미국나스닥100타겟커버드콜", "나스닥 커버드콜"],
  ["360750", "TIGER 미국S&P500", "S&P500"], ["379800", "KODEX 미국S&P500", "S&P500"], ["360200", "ACE 미국S&P500", "S&P500"], ["433330", "SOL 미국S&P500", "S&P500"],
  ["458730", "TIGER 미국배당다우존스", "배당·커버드콜"], ["446720", "SOL 미국배당다우존스", "배당·커버드콜"], ["441640", "KODEX 미국배당커버드콜", "배당·커버드콜"], ["458760", "TIGER 미국배당 타겟커버드콜", "배당·커버드콜"],
  ["472150", "TIGER 배당커버드콜액티브(국내)", "배당·커버드콜"], ["498410", "KODEX 금융고배당 타겟커버드콜", "배당·커버드콜"], ["476550", "TIGER 미국30년국채 커버드콜", "배당·커버드콜"],
  ["381180", "TIGER 미국필라델피아반도체나스닥", "반도체·테크"], ["390390", "KODEX 미국반도체", "반도체·테크"], ["381170", "TIGER 미국테크TOP10", "반도체·테크"],
  ["069500", "KODEX 200", "한국"], ["229200", "KODEX 코스닥150", "한국"], ["091160", "KODEX 반도체", "한국"], ["305720", "KODEX 2차전지산업", "한국"],
  ["453850", "ACE 미국30년국채액티브(H)", "채권·금"], ["304660", "KODEX 미국채울트라30년선물(H)", "채권·금"], ["411060", "ACE KRX금현물", "채권·금"]
];

function getKrEtf(token) {
  if (!isRegistered(token)) return {ok: false};
  var cache = CacheService.getScriptCache(), hit = cache.get("kretf_v1");
  if (hit) { try { return JSON.parse(hit); } catch (e) {} }
  var resps;
  try {
    resps = UrlFetchApp.fetchAll(KR_ETFS.map(function (e) {
      return {url: "https://query1.finance.yahoo.com/v8/finance/chart/" + e[0] + ".KS?range=1y&interval=1d&events=div", muteHttpExceptions: true};
    }));
  } catch (e) { return {ok: false, msg: "ETF 데이터를 불러오지 못했어요"}; }
  var rows = [];
  KR_ETFS.forEach(function (e, i) {
    try {
      if (resps[i].getResponseCode() !== 200) return;
      var res = JSON.parse(resps[i].getContentText()).chart.result[0], q = res.indicators.quote[0], ts = res.timestamp || [];
      var c = [], v = [], t = [];
      for (var k = 0; k < ts.length; k++) if (q.close[k] != null) { c.push(q.close[k]); v.push(q.volume[k] || 0); t.push(ts[k]); }
      var n = c.length; if (n < 70) return;
      var p = c[n - 1], r = function (d) { return n > d ? Number(((p / c[n - 1 - d] - 1) * 100).toFixed(1)) : null; };
      var hi = 0; for (var j = 0; j < n; j++) if (c[j] > hi) hi = c[j];
      var vs200 = null; if (n >= 200) { var s = 0; for (j = n - 200; j < n; j++) s += c[j]; vs200 = Number(((p / (s / 200) - 1) * 100).toFixed(1)); }
      var div = 0, cut = t[n - 1] - 365 * 86400, dv = (res.events && res.events.dividends) || {};
      Object.keys(dv).forEach(function (kk) { if (dv[kk].date >= cut) div += dv[kk].amount; });
      var tv = 0; for (j = n - 20; j < n; j++) tv += c[j] * v[j];
      rows.push({s: e[0] + ".KS", n: e[1], g: e[2], p: Math.round(p), m1: r(21), m3: r(63), y1: r(Math.min(n - 1, 250)), v200: vs200, dd: Number(((p / hi - 1) * 100).toFixed(1)),
        dy: Number((div / p * 100).toFixed(1)), tv: Math.round(tv / 20 / 1e8)});
    } catch (err) {}
  });
  if (!rows.length) return {ok: false, msg: "ETF 데이터를 불러오지 못했어요"};
  var out = {ok: true, rows: rows, at: Utilities.formatDate(new Date(), "Asia/Seoul", "MM/dd HH:mm")};
  try { cache.put("kretf_v1", JSON.stringify(out), 1800); } catch (e) {}
  return out;
}
