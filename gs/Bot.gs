// ===== Bot.gs : 🤖 시뮬봇 2개 (가상 1,000만원씩, 신호를 실제처럼 따라가 보는 봇) =====
//  · 주봉봇 : 주봉 하이킨아시 양봉 + 40주선 위면 사고, 주봉 종가가 40주선 아래로 끝나면 팝니다. (2027-01-02 변경, 근거: data/botw_fix.py.txt)
//  · 일봉봇 : 1234(W자) 매매. 두 번째 바닥이 첫 바닥보다 높게 끝나고 다시 양봉이 되면 사고,
//             첫 바닥을 종가로 깨면 손절, 하이킨아시 음봉 2연속이면 팝니다.
// 처음 한 번: setupBotTrigger 실행 (매일 아침 8시쯤 자동 기록). 규칙을 바꾸면 resetBot 으로 새로 시작하세요.
var BOT_START_KRW = 30000000;  // 봇마다 시작 가상 자금 (원) · 5종목 × 600만원
var BOT_V_RULE = "sma200b5lowm";
var BOT_W_RULE = "ha40";       // 주봉봇 규칙 이름. 바꾸면 주봉봇만 새로 시작 (옛 기록은 bot_old 시트에 남김)
var BOT_VER = "v4-3bots-60";    // 규칙·자금을 바꾸면 값을 바꿔요 → 다음 실행 때 기록을 한 번 비우고 새로 시작
var BOT_FEE       = 0.0025;    // 수수료+환전+슬리피지 (살 때·팔 때 각각 0.25%)
var BOT_SHEET     = "bot";

// 주봉봇이 훑어보는 종목 (지수·섹터 ETF + 업종별 대형주, 60여 개). 동시에는 최대 5종목 × 600만원만 보유
var BOT_W_MAX = 5, BOT_M_MAX = 5, BOT_V_MAX = 2;
// 레버리지봇이 훑는 레버리지 ETF (변동성이 매우 큼 · 장기 보유하면 가치가 깎임)
var BOT_V_LIST = ["TQQQ","SOXL"];
var BOT_W_LIST = ["QQQ","SMH","IWM","XLF","XLE","XLV","XLK","GLD",
  "NVDA","MSFT","GOOGL","AMZN","META","AVGO","LLY","JPM","AAPL","TSLA","TSM","AMD","NFLX","COST","V","UNH","XOM","BRK-B",
  "ORCL","CRM","ADBE","NOW","UBER","PLTR","MU","QCOM","ASML","AMAT","ANET","PANW","CRWD","COIN",
  "HD","WMT","KO","PG","MCD","MA","BAC","GS","ABBV","JNJ","MRK","ISRG","CAT","GE","LMT","DIS","CVX","NKE","BA","IBM","CSCO"];
// 일봉봇이 매일 훑는 종목 (거래 많은 대형주·ETF, 레버리지 제외). 최대 5종목 × 200만원
var BOT_D_MAX  = 5;
var BOT_D_LIST = ["SPY","QQQ","IWM","DIA","SMH","XLF","XLE","XLV","XLK","XLI","GLD","TLT",
  "AAPL","MSFT","GOOGL","AMZN","META","TSLA","NFLX","ORCL","CRM","ADBE","NOW","UBER","SHOP","PLTR","APP",
  "NVDA","AVGO","AMD","INTC","QCOM","MU","TSM","ASML","ARM","AMAT","LRCX","MRVL","ANET",
  "PANW","CRWD","NET","DDOG","SNOW","IBM","CSCO","DELL","COIN","MSTR","HOOD",
  "JPM","BAC","GS","MS","V","MA","AXP","BRK-B","SOFI",
  "LLY","UNH","JNJ","ABBV","MRK","ISRG","COST","WMT","KO","PG","MCD",
  "HD","NKE","SBUX","BA","CAT","GE","LMT","DIS","BABA",
  "XOM","CVX","FCX","VST","CEG","NEE"];

var BOT_DEFS = {
  w: {name: "주봉봇", desc: "주봉 하이킨아시 양봉이면서 40주선 위인 종목을 3개월 상승률 순으로 사고, 주봉 종가가 40주선 아래로 끝나면 매도", max: BOT_W_MAX},
  d: {name: "일봉봇 (1234·W자)", desc: "W자 두 번째 바닥이 첫 바닥보다 높고 다시 양봉이 되면 매수 (장기 하락·횡보 · 월봉 하이킨아시 음봉 · 최근 13주 내 52주 신저가 종목은 사지 않음) · 이익이 위험폭(매수가−손절선)의 2배(2R)가 되면 절반 팔고, 나머지는 종가가 20일선 아래로 내려가면 매도", max: BOT_D_MAX},
  m: {name: "모멘텀봇", desc: "200일선 위에서 최근 6개월 상승률이 가장 강한 종목 5개를 들고, 200일선을 깨거나 순위가 15위 밖으로 밀리면 매도 (한 주에 한 번, 금요일 종가로 판단)", max: BOT_M_MAX},
  v: {name: "레버리지봇 (200일선)", desc: "TQQQ·SOXL 중 200일선 +5% 위로 올라선 종목을 3개월 상승률 순으로 최대 2개 보유하고, 200일선 −5% 아래로 내려가면 매도, 월봉 하이킨아시 음봉이 마감되면 무조건 매도 (선 근처 횡보 구간에서는 사고팔지 않아요). 추가로 주봉 초저점(🍀)이 뜨면 200일선 아래라도 사서 주봉 RSI가 60을 넘을 때까지 들고 가요. 신호가 뜰 때마다 알림 (2010~2026 백테스트에서 VIDYA·선 하나 기준보다 좋았던 규칙)", max: BOT_V_MAX}
};

// ---------- 공통 계산 (백테스트·전략에서도 같이 씀) ----------
// 하이킨아시 양봉 여부 배열
function botHaGreen(o, h, l, c) {
  var g = [], ho = 0, hc = 0;
  for (var i = 0; i < c.length; i++) {
    var nc = (o[i] + h[i] + l[i] + c[i]) / 4;
    ho = i === 0 ? (o[i] + c[i]) / 2 : (ho + hc) / 2;
    hc = nc;
    g.push(hc > ho);
  }
  return g;
}
// 날짜(yyyy-MM-dd) → 주 번호 (월요일 시작)
function botWeekKey(ds) {
  var p = String(ds).split("-");
  return Math.floor((Date.UTC(Number(p[0]), Number(p[1]) - 1, Number(p[2])) / 86400000 + 3) / 7);
}
// 일봉 → 주봉 하이킨아시. 반환: {end: [그 주의 마지막 봉 인덱스], green: [그 주 양봉 여부]}
// lastDone=false 이면 마지막(진행 중인) 주는 뺌
function botWeeklyHa(dates, o, h, l, c, lastDone) {
  var wo = [], wh = [], wl = [], wc = [], end = [], cur = null;
  for (var i = 0; i < c.length; i++) {
    var k = botWeekKey(dates[i]);
    if (k !== cur) { cur = k; wo.push(o[i]); wh.push(h[i]); wl.push(l[i]); wc.push(c[i]); end.push(i); }
    else { var j = wc.length - 1; wh[j] = Math.max(wh[j], h[i]); wl[j] = Math.min(wl[j], l[i]); wc[j] = c[i]; end[j] = i; }
  }
  var g = botHaGreen(wo, wh, wl, wc);
  if (!lastDone) { end.pop(); g.pop(); }
  return {end: end, green: g};
}
// 마지막으로 끝난 주의 종가와 40주선. 40주가 안 되면 null
function botWeek40(d, lastDone) {
  var wc = [], cur = null;
  for (var i = 0; i < d.c.length; i++) { var k = botWeekKey(d.dates[i]); if (k !== cur) { cur = k; wc.push(d.c[i]); } else wc[wc.length - 1] = d.c[i]; }
  if (!lastDone) wc.pop();
  var ma = botSma(wc, 40); return ma == null ? null : {c: wc[wc.length - 1], ma: ma, up: wc[wc.length - 1] > ma};
}
// 1234(W자): i번째 봉이 "4번(두 번째 바닥 뒤 첫 양봉)"이면 {l1: 첫 바닥, l2: 두 번째 바닥}, 아니면 null
//   1번 = 하락(음봉 3개 이상) 끝의 첫 바닥,  2번 = 반등(양봉 2개 이상),  3번 = 다시 눌림(음봉),  4번 = 다시 양봉
function botW1234(g, lows, i) {
  if (i < 12 || !g[i] || g[i - 1]) return null;
  var a2 = i - 1; while (a2 > 0 && !g[a2 - 1]) a2--;                 // 두 번째 음봉 구간 [a2 .. i-1]
  var a1 = a2 - 1; if (a1 < 0 || !g[a1]) return null;
  while (a1 > 0 && g[a1 - 1]) a1--;                                   // 반등(양봉) 구간 [a1 .. a2-1]
  if (a2 - a1 < 2) return null;
  var a0 = a1 - 1; if (a0 < 0 || g[a0]) return null;
  while (a0 > 0 && !g[a0 - 1]) a0--;                                  // 첫 음봉 구간 [a0 .. a1-1]
  if (a1 - a0 < 3 || i - a0 > 45) return null;
  var l1 = Infinity, l2 = Infinity, k;
  for (k = a0; k <= a1; k++) l1 = Math.min(l1, lows[k]);
  for (k = a2; k <= i; k++) l2 = Math.min(l2, lows[k]);
  if (!(l2 > l1)) return null;                                        // 두 번째 바닥이 더 낮으면 W자가 아님
  for (k = Math.max(0, i - 30); k < a0; k++) if (lows[k] < l1) return null;   // 첫 바닥이 최근 30봉의 진짜 바닥이어야 함
  return {l1: l1, l2: l2};
}

// ---------- 저장 ----------
function _botSheet() {
  var ss = getSheet().getParent(), sh = ss.getSheetByName(BOT_SHEET);
  if (!sh) { sh = ss.insertSheet(BOT_SHEET); sh.getRange(1, 1, 1, 2).setValues([["key", "json"]]); }
  return sh;
}
function _botLoadAll() {
  var sh = _botSheet(), last = sh.getLastRow(), m = {};
  if (last >= 2) sh.getRange(2, 1, last - 1, 2).getValues().forEach(function (r) {
    try { if (r[0]) m[r[0]] = JSON.parse(String(r[1])); } catch (e) {}
  });
  return m;
}
function _botSaveAll(m) {
  var sh = _botSheet(), keys = Object.keys(m).filter(function (k) { return /^(w|d|m|v)_(state|eq|log|closed)$/.test(k); }).sort();
  if (sh.getLastRow() >= 2) sh.getRange(2, 1, sh.getLastRow() - 1, 2).clearContent();
  if (keys.length) sh.getRange(2, 1, keys.length, 2).setValues(keys.map(function (k) { return [k, JSON.stringify(m[k])]; }));
}

// ---------- 시세 ----------
// 마감된 일봉만: {sym: {dates, o, h, l, c}}
function _botFetch(syms, range) {
  var out = {}, now = new Date();
  var etToday = _FD(now, "America/New_York", "yyyy-MM-dd");
  var etHM = Number(_FD(now, "America/New_York", "HHmm"));
  for (var s0 = 0; s0 < syms.length; s0 += 30) {
    var chunk = syms.slice(s0, s0 + 30), resps;
    try {
      resps = _UFA(chunk.map(function (s) {
        return {url: "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(s) + "?range=" + range + "&interval=1d", muteHttpExceptions: true};
      }));
    } catch (e) { continue; }
    chunk.forEach(function (s, k) {
      try {
        if (resps[k].getResponseCode() !== 200) return;
        var r = JSON.parse(resps[k].getContentText()).chart.result[0], q = r.indicators.quote[0], ts = r.timestamp;
        var d = {dates: [], o: [], h: [], l: [], c: []}, off = (r.meta && r.meta.gmtoffset) || -18000;
        for (var i = 0; i < ts.length; i++) {
          if (q.close[i] == null || q.open[i] == null || q.high[i] == null || q.low[i] == null) continue;
          var ds = new Date((ts[i] + off) * 1000).toISOString().slice(0, 10);   // 거래소 현지 날짜
          if (s !== "KRW=X" && ds === etToday && etHM < 1610) continue;      // 아직 안 끝난 날은 뺌
          if (d.dates.length && d.dates[d.dates.length - 1] === ds) { d.dates.pop(); d.o.pop(); d.h.pop(); d.l.pop(); d.c.pop(); }
          d.dates.push(ds); d.o.push(q.open[i]); d.h.push(q.high[i]); d.l.push(q.low[i]); d.c.push(q.close[i]);
        }
        if (d.c.length) out[s] = d;
      } catch (e) {}
    });
  }
  return out;
}

// ---------- 봇별 "내일 주문" 정하기 ----------
function _botDecideWeekly(st, data, day, weekDone) {
  var orders = [], selling = 0, cands = [];
  BOT_W_LIST.forEach(function (s) {
    var d = data[s];
    if (!d || d.c.length < 60 || d.dates[d.dates.length - 1] !== day) return;
    var w = botWeeklyHa(d.dates, d.o, d.h, d.l, d.c, weekDone);
    if (w.green.length < 20) return;
    var green = w.green[w.green.length - 1];
    var held = st.pos.some(function (p) { return p.s === s; });
    var w40 = botWeek40(d, weekDone); if (!w40) return;
    if (held && !w40.up) { orders.push({act: "sell", s: s, why: "주봉 종가가 40주선(" + w40.ma.toFixed(2) + ") 아래로 마감"}); selling++; }
    if (!held && green && w40.up && !_botNoBuy(d)) { var n = d.c.length; cands.push({s: s, mom: n > 65 ? d.c[n - 1] / d.c[n - 66] - 1 : 0}); }   // 장기 하락·횡보 종목은 새로 사지 않음 (이미 산 종목은 원래 규칙대로 매도)
  });
  var slots = BOT_W_MAX - st.pos.length + selling;                  // 동시에 최대 BOT_W_MAX종목만 보유 → 양봉 종목이 많으면 최근 3개월 상승이 큰 순서로
  cands.sort(function (a, b) { return b.mom - a.mom; });
  cands.slice(0, Math.max(0, slots)).forEach(function (c) { orders.push({act: "buy", s: c.s, why: "주봉 하이킨아시 양봉 · 40주선 위 (최근 3개월 강한 순)"}); });
  return orders;
}
// 1234(W자) 타점 등급 (백테스트: 우량주 86개 · 2R 절반 익절+20일선 매도 기준)
//  레어 = 최근 10일 안에 55일 고점 돌파 (승률 60% · 평균 +10.8%, 14년 734건)
//  좋음 = 52주 고점 5% 안쪽(승률 54%) 또는 60일 수익 +10% 이상(승률 55%)
//  일반 = W자만 (승률 49%, 평균 +5.4%)
function botGrade(d) {
  var n = d.c.length, k, j;
  if (n < 120) return {rank: 0, name: "일반"};
  var lb = Math.min(250, n - 1), hi250 = 0;
  for (k = n - 1 - lb; k < n - 1; k++) hi250 = Math.max(hi250, d.h[k]);
  var rare = false;
  for (k = n - 10; k < n && !rare; k++) {
    if (k < 56) continue;
    var hi55 = 0; for (j = k - 55; j < k; j++) hi55 = Math.max(hi55, d.h[j]);
    if (d.c[k] > hi55) rare = true;
  }
  if (rare) return {rank: 2, name: "레어"};
  if (d.c[n - 1] >= 0.95 * hi250 || (n > 61 && d.c[n - 1] / d.c[n - 61] - 1 >= 0.10)) return {rank: 1, name: "좋음"};
  return {rank: 0, name: "일반"};
}
// 📉 장기 하락·횡보: 종가가 200일선 아래 + 200일선이 6개월 동안 3%도 안 오름 + 1년 수익 15% 미만 (봇 화면 📉 표시와 같은 기준). 자료가 모자라면 false
function _botDownT(d) {
  var c = d.c, n = c.length; if (n < 330) return false;
  var sma = botSma(c, 200);
  return c[n - 1] < sma && (sma / botSma(c.slice(0, n - 120), 200) - 1) * 100 < 3 && (c[n - 1] / c[n - 251] - 1) * 100 < 15;
}
// 새로 사지 않는 종목: 장기 하락·횡보(200일선 아래) / 마지막으로 마감된 월봉 하이킨아시가 음봉 / 최근 13주 안 52주 신저가 갱신 (TZA 같은 인버스처럼 월봉이 계속 떨어지는 종목). 이미 산 종목은 원래 규칙대로 매도
function _botNoBuy(d) {
  if (_botDownT(d)) return true;
  try { var m = _botMonthBear(d, false); if (m && m.bear) return true; } catch (e) {}
  try {                                                              // 최근 13주(65거래일) 안에 52주(250거래일) 신저가를 새로 썼으면 사지 않음 (바닥을 계속 뚫는 종목 · TZA처럼)
    var l = d.l, n = l.length;
    if (n >= 250) { var recent = Infinity, before = Infinity, i; for (i = n - 65; i < n; i++) if (l[i] < recent) recent = l[i]; for (i = n - 250; i < n - 65; i++) if (l[i] < before) before = l[i]; if (recent <= before) return true; }
  } catch (e) {}
  return false;
}
function _botDecideDaily(st, data, day) {
  var orders = [], selling = 0;
  st.pos.forEach(function (p) {                                       // 매도: 손절선 이탈 → 전량 / 2R 도달 → 절반 익절 / 절반 익절 뒤엔 종가가 20일선 아래면 나머지 전량 (백테스트: 승률 49%, 거래당 +5.4%)
    var d = data[p.s];
    if (!d || d.dates[d.dates.length - 1] !== day) return;
    var n = d.c.length, c = d.c[n - 1], why = "";
    if (!p.t2 && p.l1) { var e0 = p.avg / (1 + BOT_FEE), rk0 = Math.max(e0 - p.l1, e0 * 0.04); p.t2 = e0 + 2 * rk0; }   // 예전에 산 종목은 지금 계산해서 채움
    if (!p.half) {
      if (p.l1 && c < p.l1) why = "손절 (첫 바닥 " + p.l1.toFixed(2) + " 이탈)";
      else if (p.t2 && c >= p.t2) { orders.push({act: "sell", s: p.s, part: 0.5, why: "2R 도달 (" + p.t2.toFixed(2) + ") · 절반 익절"}); return; }
    } else if (n >= 20) {
      var m20 = 0, q; for (q = n - 20; q < n; q++) m20 += d.c[q]; m20 /= 20;
      if (c < m20) why = "20일선 이탈 (절반 익절 뒤 나머지 매도)";
    }
    if (why) { orders.push({act: "sell", s: p.s, why: why}); selling++; }
  });
  var slots = BOT_D_MAX - st.pos.length + selling, cands = [];
  if (slots > 0) BOT_D_LIST.forEach(function (s) {
    if (st.pos.some(function (p) { return p.s === s; })) return;
    var d = data[s];
    if (!d || d.c.length < 60 || d.dates[d.dates.length - 1] !== day) return;
    var n = d.c.length, w = botW1234(botHaGreen(d.o, d.h, d.l, d.c), d.l, n - 1);
    if (!w || _botNoBuy(d)) return;                                   // 장기 하락·횡보 종목은 새로 사지 않음 (이미 산 종목은 원래 규칙대로 매도)
    cands.push({s: s, l1: w.l1, risk: (d.c[n - 1] / w.l1 - 1) * 100, gr: botGrade(d)});
  });
  cands.sort(function (a, b) { return (b.gr.rank - a.gr.rank) || (a.risk - b.risk); });          // 등급 높은 순(레어→좋음→일반), 같으면 손절선이 가까운(잃을 폭이 작은) 순
  cands.slice(0, Math.max(0, slots)).forEach(function (c) {
    orders.push({act: "buy", s: c.s, l1: c.l1, nd: 1, grade: c.gr.name, why: "[" + c.gr.name + " 타점] 1234(W자) 4번 양봉 · 손절선 " + c.l1.toFixed(2) + " (-" + c.risk.toFixed(1) + "%)"});
  });
  return orders;
}

// VIDYA(60): 변동성(CMO)에 따라 반응 속도가 달라지는 60일 이동평균 (60선). 종가가 VIDYA 위면 상승 추세, 아래면 하락 추세.
var BOT_VIDYA_LEN = 60, BOT_VIDYA_CMO = 20;          // 길이는 백테스트(2010~2026, 레버리지 ETF 12종)에서 30·60·120·200 중 수익률이 가장 좋았던 60으로
// 백테스트 요약 (tools/vidya_bt.py 결과: [전략, 연수익%, 최대낙폭%, 누적%, 전반 연%, 후반 연%, 거래수, 승률%])
var BOT_V_BT = {"period":"2010-06 ~ 2026-11","ds":["2010-06","2010-07","2010-08","2010-09","2010-10","2010-11","2010-12","2011-01","2011-02","2011-03","2011-04","2011-05","2011-06","2011-07","2011-08","2011-09","2011-10","2011-11","2011-12","2012-01","2012-02","2012-03","2012-04","2012-05","2012-06","2012-07","2012-08","2012-09","2012-10","2012-11","2012-12","2013-01","2013-02","2013-03","2013-04","2013-05","2013-06","2013-07","2013-08","2013-09","2013-10","2013-11","2013-12","2014-01","2014-02","2014-03","2014-04","2014-05","2014-06","2014-07","2014-08","2014-09","2014-10","2014-11","2014-12","2015-01","2015-02","2015-03","2015-04","2015-05","2015-06","2015-07","2015-08","2015-09","2015-10","2015-11","2015-12","2016-01","2016-02","2016-03","2016-04","2016-05","2016-06","2016-07","2016-08","2016-09","2016-10","2016-11","2016-12","2017-01","2017-02","2017-03","2017-04","2017-05","2017-06","2017-07","2017-08","2017-09","2017-10","2017-11","2017-12","2018-01","2018-02","2018-03","2018-04","2018-05","2018-06","2018-07","2018-08","2018-09","2018-10","2018-11","2018-12","2019-01","2019-02","2019-03","2019-04","2019-05","2019-06","2019-07","2019-08","2019-09","2019-10","2019-11","2019-12","2020-01","2020-02","2020-03","2020-04","2020-05","2020-06","2020-07","2020-08","2020-09","2020-10","2020-11","2020-12","2021-01","2021-02","2021-03","2021-04","2021-05","2021-06","2021-07","2021-08","2021-09","2021-10","2021-11","2021-12","2022-01","2022-02","2022-03","2022-04","2022-05","2022-06","2022-07","2022-08","2022-09","2022-10","2022-11","2022-12","2023-01","2023-02","2023-03","2023-04","2023-05","2023-06","2023-07","2023-08","2023-09","2023-10","2023-11","2023-12","2024-01","2024-02","2024-03","2024-04","2024-05","2024-06","2024-07","2024-08","2024-09","2024-10","2024-11","2024-12","2025-01","2025-02","2025-03","2025-04","2025-05","2025-06","2025-07","2025-08","2025-09","2025-10","2025-11","2025-12","2026-01","2026-02","2026-03","2026-04","2026-05","2026-06","2026-07","2026-08","2026-09","2026-10","2026-11"],"best":[1.0,1.0,1.0,1.0,1.0,0.98,1.05,1.2,1.33,1.22,1.31,1.24,1.0,1.03,0.94,0.94,0.94,0.94,0.94,0.96,1.06,1.19,1.06,0.87,0.92,0.93,1.01,1.02,0.94,0.92,0.92,0.96,1.02,1.09,1.15,1.32,1.25,1.41,1.31,1.56,1.75,1.86,2.09,1.98,2.34,2.37,2.27,2.58,2.94,2.78,3.29,3.18,2.81,3.32,3.2,2.85,3.61,3.32,3.34,3.88,3.25,3.43,2.72,2.72,2.74,2.77,2.69,2.48,2.48,2.5,2.33,2.45,2.28,2.79,3.03,3.3,3.14,3.5,3.68,4.2,4.65,5.09,5.23,6.23,5.48,6.23,6.62,7.07,8.55,8.74,8.56,10.89,10.4,9.21,8.44,9.5,8.74,9.23,9.73,9.29,8.15,8.15,8.15,8.15,8.15,7.97,10.09,7.4,7.2,8.02,7.31,7.75,8.89,9.96,11.73,11.52,9.61,8.13,8.13,8.41,9.2,10.55,13.35,11.73,11.03,16.37,18.85,19.6,21.06,21.31,22.81,22.86,26.81,27.94,30.41,25.78,29.27,35.09,36.39,24.14,22.08,22.08,22.08,22.08,22.08,22.08,22.08,22.08,22.08,22.08,22.08,22.08,20.42,24.06,21.26,28.88,34.16,38.52,34.23,27.99,25.31,29.83,37.84,39.09,48.45,51.31,43.13,53.11,61.95,53.74,40.17,41.51,40.73,43.79,43.82,44.96,42.91,41.09,41.09,41.09,42.82,43.55,44.86,55.94,70.01,63.16,62.91,77.71,75.27,65.19,116.69,180.62,197.68,107.15,112.74,120.27,88.06,88.83],"spy":[0.96,1.03,0.98,1.07,1.11,1.11,1.19,1.22,1.26,1.26,1.29,1.28,1.26,1.23,1.17,1.08,1.2,1.2,1.21,1.27,1.32,1.36,1.35,1.27,1.32,1.34,1.37,1.41,1.38,1.39,1.4,1.48,1.49,1.55,1.58,1.62,1.6,1.68,1.63,1.68,1.76,1.81,1.86,1.79,1.87,1.89,1.9,1.95,1.99,1.96,2.04,2.01,2.06,2.11,2.11,2.04,2.16,2.13,2.15,2.17,2.13,2.18,2.04,1.99,2.16,2.17,2.13,2.03,2.02,2.16,2.17,2.21,2.21,2.29,2.3,2.3,2.26,2.34,2.39,2.43,2.53,2.53,2.56,2.59,2.61,2.66,2.67,2.72,2.79,2.87,2.91,3.07,2.96,2.88,2.89,2.96,2.98,3.09,3.19,3.21,2.99,3.04,2.77,3.0,3.09,3.15,3.28,3.07,3.28,3.33,3.28,3.34,3.41,3.54,3.64,3.64,3.35,2.93,3.31,3.46,3.52,3.73,3.99,3.84,3.75,4.15,4.31,4.26,4.38,4.58,4.82,4.86,4.96,5.09,5.24,4.99,5.34,5.3,5.55,5.25,5.1,5.29,4.83,4.84,4.44,4.85,4.65,4.22,4.56,4.82,4.54,4.82,4.7,4.88,4.95,4.98,5.3,5.47,5.38,5.13,5.02,5.48,5.73,5.82,6.12,6.32,6.07,6.37,6.6,6.68,6.83,6.98,6.92,7.33,7.15,7.34,7.25,6.85,6.79,7.21,7.58,7.76,7.92,8.2,8.39,8.41,8.42,8.54,8.47,8.05,8.9,9.36,9.27,9.27,9.52,9.49,9.4,8.92],"ew":[0.85,1.02,0.81,1.1,1.25,1.28,1.55,1.68,1.85,1.78,1.91,1.81,1.64,1.53,1.14,0.9,1.24,1.13,1.12,1.39,1.59,1.79,1.67,1.31,1.45,1.46,1.61,1.67,1.52,1.55,1.62,1.86,1.94,2.13,2.23,2.47,2.34,2.7,2.47,2.8,3.14,3.42,3.73,3.41,3.9,3.97,3.84,4.16,4.57,4.32,4.91,4.64,4.98,5.52,5.46,4.86,5.89,5.6,5.65,6.15,5.81,6.0,4.73,4.08,5.19,5.51,5.07,3.69,3.53,4.37,4.29,4.83,4.51,5.51,5.68,6.02,5.4,6.36,6.61,7.28,8.24,8.36,8.65,8.97,9.34,10.09,10.51,11.39,12.42,13.07,13.27,16.02,14.53,13.28,12.84,15.0,14.74,15.86,17.81,17.07,12.29,12.62,9.1,11.84,13.51,14.13,15.95,12.14,15.29,16.05,14.4,14.81,16.36,19.06,20.87,20.53,16.57,8.23,11.85,14.24,15.92,18.24,22.24,19.55,18.64,27.43,31.78,33.05,36.17,36.77,41.01,40.41,45.25,44.68,49.82,42.94,50.76,49.62,50.83,37.65,33.46,34.44,21.81,20.18,14.76,20.02,17.32,12.32,14.25,16.43,12.77,17.07,16.39,17.97,17.56,20.97,24.42,27.44,25.11,20.82,18.29,24.96,30.76,32.36,39.78,42.4,35.29,41.62,47.25,47.18,47.41,48.81,47.8,55.89,50.71,53.02,48.07,36.65,34.65,42.67,52.7,56.18,58.73,68.49,77.94,73.21,72.74,75.44,68.84,59.67,88.88,115.02,113.9,100.37,114.81,116.66,96.92,70.67],"bars":[["200일선 ±5% · TQQQ+SOXL",31.3,-58.1],["200일선 그대로 · TQQQ+SOXL",27.2,-61.1],["200일선 · TQQQ만",29.4,-48.3],["VIDYA60 · TQQQ+SOXL",18.6,-65.6],["S&P500 3배(UPRO) 보유",29.1,-76.8],["S&P500 3배 200일선±5%",21.1,-45.2],["S&P500(SPY) 보유",14.2,-33.7]],"up":[0.86,1.04,0.9,1.15,1.29,1.28,1.55,1.65,1.82,1.81,1.97,1.89,1.78,1.66,1.31,1.04,1.38,1.33,1.37,1.55,1.76,1.92,1.88,1.55,1.73,1.79,1.91,2.05,1.93,1.95,2.0,2.31,2.39,2.66,2.8,2.99,2.84,3.3,3.0,3.29,3.74,4.07,4.38,3.91,4.44,4.54,4.61,4.92,5.23,4.99,5.59,5.34,5.66,6.14,6.04,5.47,6.43,6.09,6.25,6.46,6.06,6.43,5.22,4.77,6.05,6.09,5.73,4.85,4.76,5.79,5.83,6.11,6.09,6.77,6.78,6.74,6.36,7.07,7.49,7.87,8.81,8.79,9.04,9.37,9.51,10.07,10.09,10.67,11.39,12.4,12.83,15.17,13.12,11.98,11.96,12.74,12.9,14.28,15.58,15.77,12.49,13.03,9.61,11.91,13.01,13.64,15.25,12.37,15.02,15.59,14.56,15.33,16.2,17.94,19.44,19.26,14.83,7.69,10.55,11.96,12.35,14.53,17.74,15.56,14.24,19.26,21.4,20.61,22.21,25.17,29.24,29.63,31.59,33.78,36.81,31.68,38.61,37.56,42.52,35.76,32.24,35.48,26.47,25.9,19.45,25.01,21.68,15.84,19.5,22.3,18.35,21.67,19.78,21.65,22.43,22.39,26.67,29.06,27.21,23.21,21.37,27.38,30.92,31.99,36.68,39.92,34.75,39.71,43.61,44.4,46.65,49.04,47.03,55.22,50.58,53.96,51.27,42.27,38.59,45.63,52.44,55.53,58.28,64.06,67.76,67.3,66.7,68.92,66.44,56.01,74.6,86.15,82.06,81.19,86.97,85.21,81.87,67.72]};
function botVidya(c) {
  var n = c.length, alpha = 2 / (BOT_VIDYA_LEN + 1), vid = new Array(n), i, j, v = 0;
  if (n < BOT_VIDYA_LEN) return {vid: vid};
  for (i = 0; i < BOT_VIDYA_LEN; i++) v += c[i]; v /= BOT_VIDYA_LEN;                   // 처음 120일 평균으로 시작
  for (i = BOT_VIDYA_LEN - 1; i < n; i++) {
    var up = 0, dn = 0;
    for (j = Math.max(1, i - BOT_VIDYA_CMO + 1); j <= i; j++) { var df = c[j] - c[j - 1]; if (df > 0) up += df; else dn -= df; }
    var k = (up + dn) > 0 ? Math.abs(up - dn) / (up + dn) : 0;                          // |CMO| (0~1)
    if (i > BOT_VIDYA_LEN - 1) v = alpha * k * c[i] + (1 - alpha * k) * v;
    vid[i] = v;
  }
  return {vid: vid};
}
// 주봉 초저점: 주봉 저가 <= 볼린저(20주,2σ) 하단 AND 주봉 RSI14 <= 30. 확정된(끝난) 주봉만 사용. 반환 {sig, rsi}
function _botWeeklyLow(d, weekDone) {
  var wc = [], wl = [], wh = [], cur = null, i;
  for (i = 0; i < d.c.length; i++) {
    var k = botWeekKey(d.dates[i]);
    if (k !== cur) { cur = k; wc.push(d.c[i]); wl.push(d.l[i]); wh.push(d.h[i]); } else { wc[wc.length - 1] = d.c[i]; wl[wl.length - 1] = Math.min(wl[wl.length - 1], d.l[i]); wh[wh.length - 1] = Math.max(wh[wh.length - 1], d.h[i]); }
  }
  if (!weekDone) { wc.pop(); wl.pop(); wh.pop(); }
  var m = wc.length; if (m < 40) return {sig: false, rsi: null};
  var g = 0, l = 0, j;
  for (j = 1; j <= 14; j++) { var df = wc[j] - wc[j - 1]; if (df > 0) g += df; else l -= df; }
  g /= 14; l /= 14;
  for (j = 15; j < m; j++) { var d2 = wc[j] - wc[j - 1]; g = (g * 13 + Math.max(d2, 0)) / 14; l = (l * 13 + Math.max(-d2, 0)) / 14; }
  var rsi = l === 0 ? 100 : 100 - 100 / (1 + g / l);
  var w = wc.slice(m - 20), mean = 0, v = 0;
  w.forEach(function (x) { mean += x; }); mean /= 20; w.forEach(function (x) { v += (x - mean) * (x - mean); });
  var lower = mean - 2 * Math.sqrt(v / 19);
  var touch = wl[m - 1] <= lower, upper = mean + 2 * Math.sqrt(v / 19), whh = wh[m - 1] >= upper;
  return {sig: weekDone && touch && rsi <= 30, mid: weekDone && touch && rsi > 30 && rsi <= 40, top: weekDone && whh && rsi >= 80, wtop: weekDone && whh && rsi >= 70 && rsi < 80, rsi: rsi};
}
// 월봉 하이킨아시: 마감된 달만 써서 마지막으로 마감된 월봉이 음봉(HA 종가 < HA 시가)인지. monthDone=false면 이번 달(진행 중)은 뺀다
function _botMonthBear(d, monthDone) {
  var mo = [], cur = "", i;
  for (i = 0; i < d.c.length; i++) {
    var k = d.dates[i].slice(0, 7);
    if (k !== cur) { cur = k; mo.push({k: k, o: d.o[i], h: d.h[i], l: d.l[i], c: d.c[i]}); }
    else { var x = mo[mo.length - 1]; x.h = Math.max(x.h, d.h[i]); x.l = Math.min(x.l, d.l[i]); x.c = d.c[i]; }
  }
  if (!monthDone) mo.pop();
  if (mo.length < 3) return null;
  var ho = (mo[0].o + mo[0].c) / 2, hc = (mo[0].o + mo[0].h + mo[0].l + mo[0].c) / 4;
  for (i = 1; i < mo.length; i++) { ho = (ho + hc) / 2; hc = (mo[i].o + mo[i].h + mo[i].l + mo[i].c) / 4; }
  return {key: mo[mo.length - 1].k, bear: hc < ho};
}
function _botDecideVidya(st, data, day, weekDone, monthDone) {   // 200일선 ±5% 밴드(횡보 거르기) + 3개월 모멘텀 순위 + 주봉 초저점 추가 매수
  var info = {}, up = [], lows = [], orders = [], selling = 0, BAND = 0.05;
  st.weak = []; st.tops = []; st.mseen = st.mseen || {}; st.mblock = st.mblock || {};
  BOT_V_LIST.forEach(function (s) {
    var d = data[s];
    if (!d || d.c.length < 205 || d.dates[d.dates.length - 1] !== day) return;
    var n = d.c.length - 1, sma = botSma(d.c, 200), gap = d.c[n] / sma - 1, wk = _botWeeklyLow(d, weekDone);
    var mb = _botMonthBear(d, monthDone), mSell = false;
    if (gap <= -BAND) delete st.mblock[s];            // 200일선 −5% 아래로 내려가면 월봉 매도 대기 해제 (다음 매수 신호부터 정상)
    if (mb && st.mseen[s] !== mb.key) { st.mseen[s] = mb.key; if (mb.bear) { mSell = true; st.mblock[s] = 1; } }   // 새로 마감된 월봉이 HA 음봉이면 무조건 매도
    info[s] = {gap: gap, mom: d.c[n] / d.c[n - 63] - 1, low: wk, mSell: mSell};
    if (gap >= BAND && !st.mblock[s]) up.push(s);                      // 200일선 +5% 위일 때만 새로 매수 (선 근처 횡보는 건너뜀)
    else if (wk.sig) lows.push(s);                    // 선 아래라도 주봉 초저점이면 반등 노리고 매수
    if (wk.top || wk.wtop) st.tops = (st.tops || []).concat([{s: s, rsi: wk.rsi, strong: !!wk.top}]);
    if (wk.mid) st.weak.push({s: s, rsi: wk.rsi});    // 약한 저점(RSI 30~40 + 볼린저 하단): 알림만, 매매는 안 함
  });
  st.pos.forEach(function (p) {
    var f = info[p.s]; if (!f) return;
    if (f.mSell) { orders.push({act: "sell", s: p.s, why: "월봉 하이킨아시 음봉 마감 (무조건 매도)"}); selling++; return; }
    if (p.low) {                                      // 초저점으로 산 종목: 주봉 RSI가 60을 넘을 때까지 들고 감
      if (f.low.rsi != null && f.low.rsi > 60) {
        p.low = null;
        if (f.gap < 0) { orders.push({act: "sell", s: p.s, why: "초저점 반등 완료 (주봉 RSI " + f.low.rsi.toFixed(0) + ")"}); selling++; }
      }
      return;
    }
    if (f.gap <= -BAND) { orders.push({act: "sell", s: p.s, why: "종가가 200일선 −5% 아래로 (" + (f.gap * 100).toFixed(1) + "%)"}); selling++; }
  });
  up.sort(function (a, b) { return info[b].mom - info[a].mom; });
  var slots = BOT_V_MAX - st.pos.length + selling, held = function (s) { return st.pos.some(function (p) { return p.s === s; }); };
  up.filter(function (s) { return !held(s); }).slice(0, Math.max(0, slots)).forEach(function (s) {
    orders.push({act: "buy", s: s, why: "종가가 200일선 +5% 위 (+" + (info[s].gap * 100).toFixed(1) + "%) · 3개월 " + (info[s].mom * 100).toFixed(0) + "%"}); slots--;
  });
  lows.filter(function (s) { return !held(s); }).slice(0, Math.max(0, slots)).forEach(function (s) {
    orders.push({act: "buy", s: s, low: true, gap: info[s].gap, why: "🍀 주봉 초저점 (볼린저 하단 이하 · 주봉 RSI " + info[s].low.rsi.toFixed(0) + ") · 반등 노림"});
  });
  return orders;
}

// 📋 봇마다 "지금 고르는 목록" (화면 표시용 · 이미 받은 시세로만 계산해서 구글 호출이 안 늘어남). 모멘텀봇은 st.rank 를 그대로 씀
var BOT_LIST_V = 3;                                                  // 목록 고르는 규칙을 바꾸면 값을 올림 → 앱을 열 때 한 번 새로 만듦
function _botList(id, st, data, day, weekDone) {
  var rows = [], ok = function (s, n) { var d = data[s]; return d && d.c.length >= n && d.dates[d.dates.length - 1] === day ? d : null; };
  if (id === "w") {                                                  // 주봉 하이킨아시 양봉인 종목 · 3개월 상승률 순 (봇이 사는 순서와 같음)
    BOT_W_LIST.forEach(function (s) {
      var d = ok(s, 60); if (!d) return;
      var g = botWeeklyHa(d.dates, d.o, d.h, d.l, d.c, weekDone).green, n = d.c.length, k = 0;
      var w40 = botWeek40(d, weekDone); if (g.length < 20 || !w40 || !w40.up || _botNoBuy(d)) return;                       // 봇이 안 사는 장기 하락·횡보 종목은 목록에서도 뺌
      while (k < g.length && g[g.length - 1 - k]) k++;
      if (k) rows.push({s: s, m: n > 65 ? Number(((d.c[n - 1] / d.c[n - 66] - 1) * 100).toFixed(1)) : 0, k: k});
    });
    rows.sort(function (a, b) { return b.m - a.m; });
  } else if (id === "d") {                                           // 1234: 오늘 신호가 뜬 종목(now) + 내일 양봉이면 신호가 되는 종목
    BOT_D_LIST.forEach(function (s) {
      var d = ok(s, 60); if (!d) return;
      var n = d.c.length, g = botHaGreen(d.o, d.h, d.l, d.c), now = botW1234(g, d.l, n - 1), w = now || (g[n - 1] ? null : botW1234(g.concat([true]), d.l.concat([d.l[n - 1]]), n));
      if (!w || _botNoBuy(d)) return;                                 // 봇이 안 사는 장기 하락·횡보 종목은 목록에서도 뺌
      var gr = botGrade(d); rows.push({s: s, now: now ? 1 : 0, g: gr.name, gr: gr.rank, r: Number(((d.c[n - 1] / w.l1 - 1) * 100).toFixed(1))});
    });
    rows.sort(function (a, b) { return (b.now - a.now) || (b.gr - a.gr) || (a.r - b.r); });
  } else if (id === "v") {                                           // 레버리지: 200일선 위치와 지금 상태
    BOT_V_LIST.forEach(function (s) {
      var d = ok(s, 205); if (!d) return;
      var n = d.c.length - 1, gap = d.c[n] / botSma(d.c, 200) - 1, blk = !!(st.mblock || {})[s];
      rows.push({s: s, m: Number(((d.c[n] / d.c[n - 63] - 1) * 100).toFixed(1)), d: Number((gap * 100).toFixed(1)), st: gap <= -0.05 ? "200일선 아래" : blk ? "월봉 매도 뒤 쉬는 중" : gap >= 0.05 ? "매수 구간" : "선 근처 (기다림)"});
    });
    rows.sort(function (a, b) { return b.m - a.m; });
  } else return null;
  return {v: BOT_LIST_V, at: day, n: rows.length, rows: rows.slice(0, 20)};
}

// 모멘텀 로테이션: 200일선 위 + 6개월 수익률 양수인 종목 중 상승률 순위. 상위 5개를 들고, 200일선 이탈이나 15위 밖이면 매도. 한 주에 한 번(그 주 마지막 종가)만 판단 (2027-01-02 변경, 근거: data/bots_fix.py.txt)
function botSma(c, n) { if (c.length < n) return null; var t = 0; for (var i = c.length - n; i < c.length; i++) t += c[i]; return t / n; }
function _botDecideMomentum(st, data, day, weekDone) {
  var wkKey = botWeekKey(day);
  if (!weekDone && st.mwk != null && st.mwk >= wkKey - 1) return [];   // 주중에는 판단하지 않음 (지난주 판단을 놓쳤거나 처음이면 바로 판단)
  st.mwk = weekDone ? wkKey : wkKey - 1; st.mday = day;
  var ranked = [], rankOf = {}, info = {};
  BOT_W_LIST.concat(BOT_D_LIST).forEach(function (s) {
    if (info[s] !== undefined) return;
    var d = data[s]; info[s] = null;
    if (!d || d.c.length < 210 || d.dates[d.dates.length - 1] !== day) return;
    var n = d.c.length, p = d.c[n - 1], s200 = botSma(d.c, 200), mom = p / d.c[n - 127] - 1;
    info[s] = {p: p, s200: s200, mom: mom, ok: p > s200 && mom > 0};
    if (info[s].ok) ranked.push(s);
  });
  ranked.sort(function (a, b) { return info[b].mom - info[a].mom; });
  ranked.forEach(function (s, i) { rankOf[s] = i + 1; });
  st.rank = ranked.slice(0, 20).map(function (s) { return {s: s, m: Number((info[s].mom * 100).toFixed(0)), d2: Number(((info[s].p / info[s].s200 - 1) * 100).toFixed(1)), p: Number(info[s].p.toFixed(2))}; });   // 사람이 직접 따라 살 수 있게 순위표를 같이 보여줌
  var orders = [], selling = 0;
  st.pos.forEach(function (p) {
    var f = info[p.s]; if (!f) return;
    var why = !f.ok ? (f.p <= f.s200 ? "200일선 이탈" : "추세 약화 (6개월 수익률 마이너스)") : rankOf[p.s] > 15 ? "상승률 순위 " + rankOf[p.s] + "위로 밀림" : "";
    if (why) { orders.push({act: "sell", s: p.s, why: why}); selling++; }
  });
  var slots = BOT_M_MAX - st.pos.length + selling;
  ranked.filter(function (s) { return !st.pos.some(function (p) { return p.s === s; }); }).slice(0, Math.max(0, slots)).forEach(function (s) {
    orders.push({act: "buy", s: s, why: "상승률 " + rankOf[s] + "위 (6개월 +" + (info[s].mom * 100).toFixed(0) + "%) · 200일선 위"});
  });
  return orders;
}

// 하루 한 번 실행: 어제 정한 주문을 오늘 시가로 체결 → 종가로 평가 → 내일 주문 정하기
function botRun() {
  var lock = LockService.getScriptLock();
  if (!lock.tryLock(20000)) return "busy";
  _UF_BYPASS = true;                                                     // 시뮬봇은 구글 사용량 보호에 걸리지 않게 함
  try {
    var P = PropertiesService.getScriptProperties();
    if (P.getProperty("BOT_VER") !== BOT_VER) { resetBot(); P.setProperty("BOT_VER", BOT_VER); }      // 자금·규칙이 바뀌었으면 새로 시작
    var m = _botLoadAll(), set = {"SPY": 1, "KRW=X": 1};
    BOT_W_LIST.concat(BOT_D_LIST, BOT_V_LIST).forEach(function (s) { set[s] = 1; });
    ["w", "d", "m", "v"].forEach(function (id) { ((m[id + "_state"] || {}).pos || []).forEach(function (p) { set[p.s] = 1; }); });
    var data = _botFetch(Object.keys(set), "2y");
    if (!data.SPY || !data["KRW=X"]) return "no data";
    var spy = data.SPY, day = spy.dates[spy.dates.length - 1], spyC = spy.c[spy.c.length - 1];
    var fxD = data["KRW=X"], fx = fxD.c[fxD.c.length - 1];
    // 이번 주 장이 끝났는지 (금요일 장 마감 뒤 ~ 일요일)
    var now = new Date(), dow = Number(_FD(now, "America/New_York", "u")), hm = Number(_FD(now, "America/New_York", "HHmm"));
    var nowKey = botWeekKey(_FD(now, "America/New_York", "yyyy-MM-dd"));
    var weekDone = botWeekKey(day) < nowKey || dow >= 6 || (dow === 5 && hm >= 1610);
    var nextWd = new Date(now.getTime() + 86400000); while (["6", "7"].indexOf(_FD(nextWd, "America/New_York", "u")) > -1) nextWd = new Date(nextWd.getTime() + 86400000);
    var nowYm = _FD(now, "America/New_York", "yyyy-MM"), monthDone = day.slice(0, 7) < nowYm || (day === _FD(now, "America/New_York", "yyyy-MM-dd") && hm >= 1610 && _FD(nextWd, "America/New_York", "yyyy-MM") !== nowYm);
    var res = [], botMsgs = [], vSignals = [], vWeak = [], vTops = [];

    if (m.v_state && m.v_state.rule !== BOT_V_RULE) { ["state", "eq", "log", "closed"].forEach(function (k) { delete m["v_" + k]; }); }   // 규칙이 바뀐 레버리지봇만 새로 시작
    if (m.w_state && m.w_state.rule !== BOT_W_RULE) {                  // 규칙이 바뀐 주봉봇만 새로 시작. 옛 기록을 먼저 bot_old 시트에 남기고, 남기지 못하면 지우지 않음
      var ss0 = getSheet().getParent(), so = ss0.getSheetByName("bot_old") || ss0.insertSheet("bot_old");
      ["state", "eq", "log", "closed"].forEach(function (k) { if (m["w_" + k]) so.appendRow([day, "w_" + k, JSON.stringify(m["w_" + k])]); });
      ["state", "eq", "log", "closed"].forEach(function (k) { delete m["w_" + k]; });
    }
    ["w", "d", "m", "v"].forEach(function (id) {
      var def = BOT_DEFS[id];
      var st = m[id + "_state"] || {start: "", cash: BOT_START_KRW, pos: [], pend: [], last: "", spy0: null, fx0: null};
      var eq = m[id + "_eq"] || [], log = m[id + "_log"] || [], closed = m[id + "_closed"] || [];
      if (st.last && day <= st.last) {
        if (id !== "m" && (!st.list || st.list.v !== BOT_LIST_V) && day === st.last) { try { st.list = _botList(id, st, data, day, weekDone); m[id + "_state"] = st; } catch (e) { Logger.log("봇 목록 실패: " + e); } }   // 목록 기능이 생기기 전 기록이면 목록만 채움 (매매는 안 건드림)
        res.push(id + ":already"); return;
      }
      var bar = function (s) { var d = data[s]; if (!d) return null; var n = d.c.length - 1; return d.dates[n] === day ? {open: d.o[n], close: d.c[n]} : null; };

      if (id === "v") st.rule = BOT_V_RULE;
      if (id === "w") st.rule = BOT_W_RULE;
      if (!st.start) { st.start = day; st.spy0 = spyC; st.fx0 = fx; }
      else {
        st.pend.sort(function (a, b) { return (a.act === "sell" ? 0 : 1) - (b.act === "sell" ? 0 : 1); });
        st.pend.forEach(function (o) {
          var b = bar(o.s); if (!b) return;
          if (o.act === "sell") {
            var idx = -1; st.pos.forEach(function (p, i) { if (p.s === o.s) idx = i; });
            if (idx < 0) return;
            var p = st.pos[idx], px = b.open * (1 - BOT_FEE), pct = (px / p.avg - 1) * 100;
            if (o.part && !p.half) {                                          // 절반 익절: 보유는 남기고 반만 판 뒤 손절선은 없애고 20일선 이탈로만 매도
              var sq = p.qty * o.part; st.cash += sq * px * fx; p.qty -= sq; p.half = true; p.hr = pct;
              log.push({d: day, t: "sell", q: Number(sq.toFixed(2)), s: p.s, px: Number(b.open.toFixed(2)), why: o.why + " · " + (pct >= 0 ? "+" : "") + pct.toFixed(1) + "%"});
              return;
            }
            st.cash += p.qty * px * fx;
            st.pos.splice(idx, 1);
            if (p.half && p.hr != null) pct = 0.5 * p.hr + 0.5 * pct;         // 절반 익절 수익과 나머지 수익을 합쳐 한 거래로 기록
            closed.push({s: p.s, i: p.d, o: day, r: Number(pct.toFixed(1))});
            log.push({d: day, t: "sell", q: Number(p.qty.toFixed(2)), s: p.s, px: Number(b.open.toFixed(2)), why: o.why + " · " + (pct >= 0 ? "+" : "") + pct.toFixed(1) + "%"});
          } else {
            if (st.pos.length >= def.max || st.pos.some(function (p) { return p.s === o.s; })) return;
            if ((id === "d" && !o.nd || id === "w") && data[o.s] && _botNoBuy(data[o.s])) return;          // 이 규칙이 생기기 전에 잡힌 매수 예정도 장기 하락·횡보면 사지 않음
            var cost = b.open * (1 + BOT_FEE), budget = Math.min(st.cash, (id === "v" ? _botEquity(st, fx) : BOT_START_KRW) / def.max);   // 레버리지봇만 복리(백테스트와 동일)
            var qty = Math.floor(budget / (cost * fx) * 10000) / 10000;      // 소수점 주식 허용
            if (qty * cost * fx < 50000) return;
            st.cash -= qty * cost * fx;
            var t2 = null; if (o.l1) { var rk = Math.max(b.open - o.l1, b.open * 0.04); t2 = b.open + 2 * rk; }
            st.pos.push({s: o.s, qty: qty, avg: cost, d: day, why: o.why, px: b.close, l1: o.l1 || null, low: o.low || null, t2: t2, half: false});
            log.push({d: day, t: "buy", q: Number(qty.toFixed(2)), s: o.s, px: Number(b.open.toFixed(2)), why: o.why});
          }
        });
      }
      st.pend = [];
      var total = st.cash;
      st.pos.forEach(function (p) { var b = bar(p.s); if (b) p.px = b.close; total += p.qty * p.px * fx; });
      eq.push({d: day, v: Math.round(total), b: Math.round(BOT_START_KRW * (spyC * fx) / (st.spy0 * st.fx0))});
      st.pend = id === "w" ? _botDecideWeekly(st, data, day, weekDone) : id === "m" ? _botDecideMomentum(st, data, day, weekDone) : id === "v" ? _botDecideVidya(st, data, day, weekDone, monthDone) : _botDecideDaily(st, data, day);
      st.pend.forEach(function (o) { var d = data[o.s]; if (d) o.px = Number(d.c[d.c.length - 1].toFixed(2)); });   // 예정 주문에 기준 종가를 같이 저장 (이미 받은 값이라 호출 안 늘어남)
      try { st.list = _botList(id, st, data, day, weekDone); } catch (e) { Logger.log("봇 목록 실패: " + e); }
      st.last = day; st.fx = fx;
      if (id === "v" && st.pend.length) vSignals = st.pend.slice();
      if (id === "v" && st.weak && st.weak.length) vWeak = st.weak.slice();
      if (id === "v" && st.tops && st.tops.length) vTops = st.tops.slice();      // 레버리지봇은 신호가 뜬 순간(다음 장 시가에 체결 예정) 알림
      if (id === "w") {                                              // 주봉봇이 오늘 체결한 매매를 알림용으로 모아둠
        var todayTrades = log.filter(function (x) { return x.d === day; });
        if (todayTrades.length) botMsgs.push(todayTrades);
      }
      m[id + "_state"] = st; m[id + "_eq"] = eq.slice(-500); m[id + "_log"] = log.slice(-150); m[id + "_closed"] = closed.slice(-300);
      res.push(id + ":ok");
    });
    _botSaveAll(m);
    try { if ((m.m_state || {}).mday === day) botFollowMomentum(m.m_state.rank); } catch (e) { Logger.log("모멘텀 자동 매수 실패: " + e); }   // 🚀 모멘텀 방식 자동 매수 켠 사람들 보유 목록 갱신
    try {                                                            // 🤖 레버리지봇 매수·매도 신호 알림
      if (vSignals.length) {
        var vb = vSignals.filter(function (o) { return o.act === "buy"; }), vs = vSignals.filter(function (o) { return o.act === "sell"; });
        var vl = [];
        vb.forEach(function (o) { vl.push("🟢 매수 신호 " + o.s + " · " + o.why); });
        vs.forEach(function (o) { vl.push("🔴 매도 신호 " + o.s + " · " + o.why); });
        sendPush("📈 레버리지봇: 매수 " + vb.length + " · 매도 " + vs.length, vl.join("\n") + "\n(다음 장 시가에 가상 체결 · 레버리지 ETF는 변동성이 커요)");
      }
    } catch (e) { try { runLog("err", "레버리지봇 알림 실패: " + e.message); } catch (e2) {} }
    try {                                                            // ⭐ 초저점 매수 + 200일선 −25%보다 덜 깊을 때만 별도 알림 (과거 13주 뒤 오른 비율 73% · 기본 53%, 표본 11번이라 참고용)
      var vGood = vSignals.filter(function (o) { return o.act === "buy" && o.low && o.gap != null && o.gap > -0.25; });
      if (vGood.length) sendPush("⭐ 초저점 매수 (신뢰 높은 구간): " + vGood.map(function (x) { return x.s; }).join(", "),
        vGood.map(function (x) { return x.s + " · 200일선 대비 " + (x.gap * 100).toFixed(0) + "% (−25%보다 덜 깊음)"; }).join("\n") + "\n과거 이런 구간에서 13주 뒤 오른 비율 약 73% (전체 초저점은 53%). 표본이 11번뿐이라 보장은 아니에요.");
    } catch (e) { try { runLog("err", "신뢰 구간 알림 실패: " + e.message); } catch (e2) {} }
    try {                                                            // 🍀 약한 저점 신호 (알림만)
      if (vWeak.length) sendPush("🍀 약한 저점 신호: " + vWeak.map(function (x) { return x.s; }).join(", "),
        vWeak.map(function (x) { return x.s + " 주봉 RSI " + x.rsi.toFixed(0) + " · 볼린저 하단 이하"; }).join("\n") + "\n매수 신호는 아니고 참고용이에요 (과거 13주 뒤 오른 비율 약 61%, 초저점은 78%).");
    } catch (e) { try { runLog("err", "약한 저점 알림 실패: " + e.message); } catch (e2) {} }
    try {                                                            // 🔥 고점 주의 (알림만)
      if (vTops.length) sendPush("🔥 고점 주의: " + vTops.map(function (x) { return x.s; }).join(", "),
        vTops.map(function (x) { return x.s + " 주봉 RSI " + x.rsi.toFixed(0) + " · 볼린저 상단 이상 (" + (x.strong ? "초고점" : "약한 고점") + ")"; }).join("\n") + "\n매도 신호는 아니고 참고용이에요 (초고점 뒤 13주 평균 −8%였지만 표본이 21번뿐이고, 약한 고점은 평소와 별 차이가 없었어요).");
    } catch (e) { try { runLog("err", "고점 주의 알림 실패: " + e.message); } catch (e2) {} }
    try {                                                            // 🤖 주봉봇이 무엇을 샀고 팔았는지 푸시
      if (botMsgs.length) {
        var tr = botMsgs[0], buys = tr.filter(function (x) { return x.t === "buy"; }), sells = tr.filter(function (x) { return x.t === "sell"; });
        var lines = [];
        buys.forEach(function (x) { lines.push("🟢 매수 " + x.s + " $" + x.px + " · " + x.why); });
        sells.forEach(function (x) { lines.push("🔴 매도 " + x.s + " $" + x.px + " · " + String(x.why).replace(" · ", ", ")); });
        sendPush("🤖 주봉봇 매매: 매수 " + buys.length + " · 매도 " + sells.length, lines.join("\n") + "\n(가상 매매예요)");
      }
    } catch (e) { try { runLog("err", "주봉봇 알림 실패: " + e.message); } catch (e2) {} }
    return day + " " + res.join(" ");
  } finally { _UF_BYPASS = false; lock.releaseLock(); }
}

function _botEquity(st, fx) { var t = st.cash; st.pos.forEach(function (p) { t += p.qty * p.px * fx; }); return t; }

function _botView(id, m) {
  var def = BOT_DEFS[id], st = m[id + "_state"];
  if (!st || !st.start) return {id: id, name: def.name, desc: def.desc, started: false, bt: id === "v" ? BOT_V_BT : null};
  var eq = m[id + "_eq"] || [], closed = m[id + "_closed"] || [], fx = st.fx || st.fx0, total = st.cash;
  var pos = st.pos.map(function (p) {
    total += p.qty * p.px * fx;
    return {s: p.s, q: Number(p.qty.toFixed(2)), avg: Number(p.avg.toFixed(2)), px: Number(p.px.toFixed(2)), pnl: Number(((p.px / p.avg - 1) * 100).toFixed(1)), d: p.d, why: p.why, l1: p.l1 || null, low: p.low ? 1 : 0, t2: p.t2 ? Number(p.t2.toFixed(2)) : null, half: p.half ? 1 : 0};
  });
  var peak = 0, mdd = 0;
  eq.forEach(function (e) { if (e.v > peak) peak = e.v; if (peak) mdd = Math.max(mdd, (1 - e.v / peak) * 100); });
  var wins = closed.filter(function (c) { return c.r > 0; }), loss = closed.filter(function (c) { return c.r <= 0; });
  var avg = function (a) { return a.length ? a.reduce(function (x, c) { return x + c.r; }, 0) / a.length : 0; };
  var lastB = eq.length ? eq[eq.length - 1].b : BOT_START_KRW;
  return {id: id, name: def.name, desc: def.desc, started: true, start: st.start, last: st.last, startCash: BOT_START_KRW,
          fx: fx, total: Math.round(total), cash: Math.round(st.cash), max: def.max, fee: BOT_FEE * 100,
          ret: Number(((total / BOT_START_KRW - 1) * 100).toFixed(1)), spy: Number(((lastB / BOT_START_KRW - 1) * 100).toFixed(1)),
          pos: pos, pend: st.pend, rank: st.rank || null, list: st.list || null, eq: eq, log: (m[id + "_log"] || []).slice(-40).reverse(),
          stat: {n: closed.length, win: wins.length, avgWin: Number(avg(wins).toFixed(1)), avgLoss: Number(avg(loss).toFixed(1)), mdd: Number(mdd.toFixed(1))},
          bt: id === "v" ? BOT_V_BT : null};
}
function getBot(token) { _UF_BYPASS = true; try { return _getBotInner(token); } finally { _UF_BYPASS = false; } }
function _getBotInner(token) {
  if (!isRegistered(token)) return {ok: false, msg: "먼저 '알림 받기'로 등록하세요"};
  var m = _botLoadAll();
  if (!m.v_state || m.v_state.rule !== BOT_V_RULE || (m.w_state && m.w_state.rule !== BOT_W_RULE) || ["w", "d", "v"].some(function (k) { var x = m[k + "_state"]; return x && x.start && (!x.list || x.list.v !== BOT_LIST_V); })) {              // 봇 목록이 아직 없거나 레버리지봇이 새 규칙으로 아직 시작 안 했으면 지금 바로 한 번 돌림 (1분에 한 번만)
    try {
      var cc = CacheService.getScriptCache();
      if (!cc.get("botKick")) { cc.put("botKick", "1", 60); botRun(); m = _botLoadAll(); }
    } catch (e) { try { runLog("err", "레버리지봇 즉시 시작 실패: " + e.message); } catch (e2) {} }
  }
  var bots = [_botView("w", m), _botView("d", m), _botView("m", m), _botView("v", m)];
  try { _botAttachCharts(bots, m); } catch (e) { try { runLog("err", "봇 차트 실패: " + e.message); } catch (e2) {} }
  return {ok: true, bots: bots};
}

// 보유 종목별 캔들 + 기준선 + 매매 표시 (10분 캐시)
var BOT_LINE = {w: {n: 200, label: "200일선(≈40주선)"}, d: {n: 0, label: "손절선"}, m: {n: 200, label: "200일선"}, v: {n: 200, label: "200일선"}};
var BOT_V_SHOW = ["TQQQ", "SOXL"];
function _botAttachCharts(bots, m) {
  var need = {};
  bots.forEach(function (b) { if (b.started) b.pos.forEach(function (p) { need[p.s] = 1; }); });
  BOT_V_LIST.forEach(function (s) { need[s] = 1; });                 // 레버리지봇은 보유와 상관없이 4종 모두 차트
  var syms = Object.keys(need); if (!syms.length) return;
  var cache = CacheService.getScriptCache(), data = {}, miss = [];            // 종목별로 따로 캐시 (한 덩어리는 100KB 한도를 넘어 매번 새로 받던 게 느린 원인)
  var got = {}; try { got = cache.getAll(syms.map(function (s) { return "botc8_" + s; })); } catch (e) {}
  syms.forEach(function (s) { var v = got["botc8_" + s]; if (v) { try { data[s] = JSON.parse(v); return; } catch (e) {} } miss.push(s); });
  if (miss.length) {
    var raw = _botFetch(miss, "3y"), put = {};
    Object.keys(raw).forEach(function (s) {
      var d = raw[s], n = d.c.length, k0 = Math.max(0, n - 500), sma = {};
      [50, 100, 200].forEach(function (L) {                                   // 이동평균: 합계를 굴려가며 O(n)
        var arr = [], t = 0;
        for (var i = 0; i < n; i++) { t += d.c[i]; if (i >= L) t -= d.c[i - L]; arr.push(i + 1 < L ? null : _r2(t / L)); }
        sma[L] = arr.slice(k0);
      });
      var heat = _botHeat(d, s);
      data[s] = {heat: heat, t: d.dates.slice(k0), o: d.o.slice(k0).map(_r2), h: d.h.slice(k0).map(_r2), l: d.l.slice(k0).map(_r2), c: d.c.slice(k0).map(_r2), s50: sma[50], s100: sma[100], s200: sma[200]};
      try { var js = JSON.stringify(data[s]); if (js.length < 95000) put["botc8_" + s] = js; } catch (e) {}
    });
    try { cache.putAll(put, 900); } catch (e) {}
  }
  bots.forEach(function (b) {
    if (!b.started && b.id !== "v") return;
    var def = BOT_LINE[b.id], list = (b.pos || []).map(function (p) { return p.s; });
    if (b.id === "v") BOT_V_LIST.forEach(function (s) { if (list.indexOf(s) < 0) list.push(s); });
    var closedSyms = (b.log || []).map(function (x) { return x.s; });
    b.charts = list.filter(function (s) { return data[s]; }).map(function (s) {
      var d = data[s], pos = (b.pos || []).filter(function (p) { return p.s === s; })[0] || null;
      var marks = (b.log || []).filter(function (x) { return x.s === s && d.t.indexOf(x.d) >= 0; }).map(function (x) { return {d: x.d, t: x.t, px: x.px}; });
      var line = def.n ? d["s" + def.n] : null;
      var o = {heat: d.heat, s: s, t: d.t, o: d.o, h: d.h, l: d.l, c: d.c, line: line, lineLabel: def.label, marks: marks};
      if (b.id === "d" && pos && pos.l1 && !pos.half) o.flat = pos.l1;
      if (b.id === "d" && pos && pos.t2 && !pos.half) o.t2 = pos.t2;
      if (pos) o.pos = pos;
      return o;
    });
  });
}
// 과열(고점) 지표: 200일선 대비 괴리율, 주봉 RSI(14), 주봉 하락 다이버전스, RSI 70+ 세 번·고점 하락
var BOT_KEEP_LOWS = {TQQQ: 1, SOXL: 1, UPRO: 1, SPXL: 1, TECL: 1, QQQ: 1, SPY: 1, SOXX: 1, SMH: 1};   // 지수·반도체 지수형은 우하향이어도 저점 신호를 유지 (봇 백테스트 대상)
function _botHeat(d, sym) {
  var c = d.c, n = c.length, sma = n >= 200 ? botSma(c, 200) : null, wk = [], wd = [], wlo = [], whi = [], last = "", i, j;
  for (i = 0; i < n; i++) { var k = botWeekKey(d.dates[i]); if (k === last) { wk[wk.length - 1] = c[i]; wd[wd.length - 1] = d.dates[i]; wlo[wlo.length - 1] = Math.min(wlo[wlo.length - 1], d.l[i]); whi[whi.length - 1] = Math.max(whi[whi.length - 1], d.h[i]); } else { wk.push(c[i]); wd.push(d.dates[i]); wlo.push(d.l[i]); whi.push(d.h[i]); last = k; } }
  var rs = [], m = wk.length;
  if (m > 15) {
    var g = 0, l = 0;
    for (j = 1; j <= 14; j++) { var df = wk[j] - wk[j - 1]; if (df > 0) g += df; else l -= df; }
    g /= 14; l /= 14; rs[14] = l === 0 ? 100 : 100 - 100 / (1 + g / l);
    for (j = 15; j < m; j++) { var d2 = wk[j] - wk[j - 1]; g = (g * 13 + Math.max(d2, 0)) / 14; l = (l * 13 + Math.max(-d2, 0)) / 14; rs[j] = l === 0 ? 100 : 100 - 100 / (1 + g / l); }
  }
  var rsi = m > 15 ? rs[m - 1] : null, div = [], lh = [];
  var isMax = function (arr, p) { for (var q = p - 2; q <= p + 2; q++) if (arr[q] > arr[p]) return false; return true; };
  var piv = [], rp = [];
  for (i = 16; i < m - 2; i++) { if (isMax(wk, i)) piv.push(i); if (rs[i] >= 70 && isMax(rs, i)) rp.push(i); }
  for (i = 1; i < piv.length; i++) { var p1 = piv[i - 1], p2 = piv[i]; if (p2 - p1 >= 3 && p2 - p1 <= 30 && wk[p2] > wk[p1] && rs[p2] < rs[p1] - 3 && rs[p1] >= 65) div.push({a: wd[p1], b: wd[p2]}); }
  for (i = 2; i < rp.length; i++) { var x = rp[i - 2], y = rp[i - 1], z = rp[i]; if (z - x <= 60 && rs[x] > rs[y] && rs[y] > rs[z]) lh.push({a: wd[x], b: wd[z]}); }
  var lowsig = [], midsig = [], topsig = [], weaktop = [], lowIx = [], topIx = [], topSg = [];                                                    // 과거 주봉 초저점(RSI<=30 & 저가<=볼린저 하단) 주 (끝난 주만)
  for (i = 20; i < m - 1; i++) {
    if (rs[i] == null) continue;
    if (rs[i] >= 70) {                                                // 고점 쪽: RSI>=70 & 주봉 고가 >= 볼린저 상단
      var w3 = wk.slice(i - 19, i + 1), mu3 = 0, v3 = 0; w3.forEach(function (x) { mu3 += x; }); mu3 /= 20; w3.forEach(function (x) { v3 += (x - mu3) * (x - mu3); });
      if (whi[i] >= mu3 + 2 * Math.sqrt(v3 / 19)) { if (rs[i] >= 80) { topsig.push(wd[i]); topIx.push(i); topSg.push(i >= 8 && wk[i] / wk[i - 8] > 1.25 ? 1 : 0); } else weaktop.push(wd[i]); }
      continue;
    }
    if (rs[i] > 40) continue;
    var w2 = wk.slice(i - 19, i + 1), mu2 = 0, v2 = 0; w2.forEach(function (x) { mu2 += x; }); mu2 /= 20; w2.forEach(function (x) { v2 += (x - mu2) * (x - mu2); });
    if (wlo[i] <= mu2 - 2 * Math.sqrt(v2 / 19)) { if (rs[i] <= 30) { lowsig.push(wd[i]); lowIx.push(i); } else midsig.push(wd[i]); }
  }
  var bbg = null;
  if (m >= 21) { var ww = wk.slice(m - 20), mu = 0, vv = 0; ww.forEach(function (x) { mu += x; }); mu /= 20; ww.forEach(function (x) { vv += (x - mu) * (x - mu); }); var lo = mu - 2 * Math.sqrt(vv / 19); bbg = Number(((wk[m - 1] / lo - 1) * 100).toFixed(1)); }
  var trend = null, yr1 = null;
  try { if (n >= 330) { trend = Number(((sma / botSma(c.slice(0, n - 120), 200) - 1) * 100).toFixed(1)); yr1 = Number(((c[n - 1] / c[n - 251] - 1) * 100).toFixed(0)); } } catch (e) {}
  var downT = trend != null && trend < 3 && yr1 < 15 && sma && c[n - 1] < sma;                 // 장기 우하향·횡보: 저점 신호를 아예 쓰지 않음
  var supp = downT && !BOT_KEEP_LOWS[String(sym || "").toUpperCase()];
  if (supp) { lowsig = []; midsig = []; }
  var lr = [], lrLast = -9;                                                                      // 🍀 초저점 뜬 뒤 4주·13주 성적 (붙어서 뜬 주는 한 번으로 묶음)
  if (!supp) lowIx.forEach(function (i) { if (i - lrLast > 2) lr.push([wd[i], i + 4 < m ? Math.round((wk[i + 4] / wk[i] - 1) * 100) : null, i + 13 < m ? Math.round((wk[i + 13] / wk[i] - 1) * 100) : null]); lrLast = i; });
  var topn = [], tcnt = 0, tlast = -99;                                                  // 초고점 몇 번째인지: 5주 안에 이어지면 한 덩어리, 52주 넘게 조용했으면 새로 셈
  topIx.forEach(function (ix) { if (ix - tlast > 5) { if (ix - tlast > 52) tcnt = 0; tcnt++; } tlast = ix; topn.push(tcnt); });
  return {down: supp ? 1 : 0, tr: trend, yr: yr1, gap: sma ? Number(((c[n - 1] / sma - 1) * 100).toFixed(1)) : null, wrsi: rsi == null ? null : Number(rsi.toFixed(0)), bbg: bbg, lows: lowsig.slice(-12), lr: lr.slice(-12), mids: midsig.slice(-20), tops: topsig.slice(-12), topn: topn.slice(-12), tops8: topSg.slice(-12), wtops: weaktop.slice(-20), div: div.slice(-3), lh: lh.slice(-2)};
}
function _r2(x) { return x == null ? null : Number(Number(x).toFixed(2)); }

// 시뮬봇 트리거를 서버가 스스로 설치·시작 (10분 트리거에 얹혀 1시간에 한 번 확인) → setupBotTrigger 를 손으로 실행할 필요 없음
function _ensureBotTrigger() {
  var c = CacheService.getScriptCache();
  if (c.get("bot_trig_ok")) return;
  c.put("bot_trig_ok", "1", 3600);
  var has = ScriptApp.getProjectTriggers().some(function (t) { return t.getHandlerFunction() === "botRun"; });
  if (!has) ScriptApp.newTrigger("botRun").timeBased().everyDays(1).atHour(8).create();
  var P = PropertiesService.getScriptProperties();
  if (P.getProperty("BOT_VER") !== BOT_VER) { botRun(); }                  // 아직 한 번도 안 돌았거나 규칙이 바뀐 경우 바로 시작
}
function setupBotTrigger() {
  ScriptApp.getProjectTriggers().forEach(function (t) { if (t.getHandlerFunction() === "botRun") ScriptApp.deleteTrigger(t); });
  ScriptApp.newTrigger("botRun").timeBased().everyDays(1).atHour(8).create();
  Logger.log("시뮬봇 시작: " + botRun());
}
// 처음부터 다시 시작 (두 봇의 기록이 모두 지워져요)
function resetBot() { var sh = _botSheet(); if (sh.getLastRow() >= 2) sh.getRange(2, 1, sh.getLastRow() - 1, 2).clearContent(); Logger.log("봇 기록을 지웠어요"); }