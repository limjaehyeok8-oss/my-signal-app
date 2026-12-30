// ==========================================================
// Analysis.gs - 종목 분석(텍스트+차트) / 포트폴리오 표
// Code.gs의 공용 함수를 사용: processYahooData, calculateMA, calculateHeikinAshi_GAS,
// calculateWilderRSI, calculateBollingerUpperArray, calculateIsExtremeLowArray,
// checkHighpointSellSignal, isRegistered, getHoldingsSheet
// ==========================================================

function analyzeForWeb(token, ticker) {
  if (!isRegistered(token)) return {ok: false, msg: "먼저 '알림 받기'로 등록하세요"};
  ticker = String(ticker || "").trim().toUpperCase();
  if (!/^[A-Z0-9.\-]{1,10}$/.test(ticker)) return {ok: false, msg: "티커 형식이 올바르지 않아요"};
  try {
    var st = "default";
    try { st = getStrategies(token).map[ticker] || "default"; } catch (e) {}
    return analyzeStock(ticker, false, st);
  } catch (e) {
    return {ok: false, msg: ticker + " 분석 중 오류: " + e.message};
  }
}

// 포트폴리오 표: 내 보유 종목 전체의 현재가/수익률/점수/추매구간/추세
function portfolioForWeb(token) {
  if (!isRegistered(token)) return {ok: false, msg: "먼저 '알림 받기'로 등록하세요"};
  var sh = getHoldingsSheet();
  var last = sh.getLastRow();
  if (last < 2) return {ok: true, rows: [], avgPnl: null};

  var mine = sh.getRange(2, 1, last - 1, 3).getValues()
    .filter(function (r) { return r[0] === token && r[1]; });

  var rows = [], pnlSum = 0, pnlCount = 0;
  mine.forEach(function (r) {
    var symbol = r[1], avg = Number(r[2]) || null;
    try {
      var a = analyzeStock(symbol, true, (getStrategies(token).map[symbol] || "default"));
      if (!a.ok) { rows.push({symbol: symbol, error: true}); return; }
      var m = a.meta;
      var pnl = avg ? (m.price / avg - 1) * 100 : null;
      if (pnl !== null) { pnlSum += pnl; pnlCount++; }
      rows.push({symbol: symbol, price: m.price, avgPrice: avg, pnl: pnl, score: m.score, buyZone: m.buyZone, trendUp: m.trendUp, state: m.state, ctx: m.ctx});
    } catch (e) {
      rows.push({symbol: symbol, error: true});
    }
  });
  return {ok: true, rows: rows, avgPnl: pnlCount ? pnlSum / pnlCount : null};
}

// ---------- 지표 ----------
function calculateBollingerUpper(closes, period, multiplier) {
  if (closes.length < period) return null;
  var ma = calculateMA(closes, period);
  var slice = closes.slice(-period);
  var variance = slice.reduce(function (s, v) { return s + Math.pow(v - ma, 2); }, 0) / period;
  return ma + Math.sqrt(variance) * multiplier;
}

function calculateEMA_Array(data, period) {
  var ema = [];
  if (data.length === 0) return ema;
  var k = 2 / (period + 1);
  ema.push(data[0]);
  for (var i = 1; i < data.length; i++) ema.push(data[i] * k + ema[i - 1] * (1 - k));
  return ema;
}

function calculateMACDOscillator(closes) {
  var ema12 = calculateEMA_Array(closes, 12);
  var ema26 = calculateEMA_Array(closes, 26);
  var macdLine = [];
  for (var i = 0; i < closes.length; i++) macdLine.push(ema12[i] - ema26[i]);
  var signalLine = calculateEMA_Array(macdLine, 9);
  var osc = [];
  for (var j = 0; j < closes.length; j++) osc.push(macdLine[j] - signalLine[j]);
  return osc;
}

function calculateStochasticRSI(rsiValues, period) {
  var out = [];
  for (var i = 0; i < rsiValues.length; i++) {
    if (i < period) { out.push(50); continue; }
    var slice = rsiValues.slice(i - period + 1, i + 1);
    var maxR = Math.max.apply(null, slice), minR = Math.min.apply(null, slice);
    out.push(((rsiValues[i] - minR) / (maxR - minR + 1e-9)) * 100);
  }
  return out;
}

// ---------- 다이버전스 ----------
function detectDivergenceFinal(data, rsi) {
  var lows = data.lows, highs = data.highs, volumes = data.volumes, len = rsi.length;
  var dLen = lows.length, offset = dLen - len;
  var startI = Math.max(0, len - 150);

  var valleys = [], peaks = [], inLow = false, curValley = null, inHigh = false, curPeak = null;
  for (var i = startI; i < len; i++) {
    var pIdx = i + offset;
    if (pIdx < 0) continue;
    var r = rsi[i];
    if (r < 35) {
      if (!inLow) { inLow = true; curValley = {idx: pIdx, rsi: r, price: lows[pIdx], vol: volumes[pIdx]}; }
      else if (r < curValley.rsi) curValley = {idx: pIdx, rsi: r, price: lows[pIdx], vol: volumes[pIdx]};
    } else if (inLow && curValley) { valleys.push(curValley); inLow = false; }
    if (r > 65) {
      if (!inHigh) { inHigh = true; curPeak = {idx: pIdx, rsi: r, price: highs[pIdx], vol: volumes[pIdx]}; }
      else if (r > curPeak.rsi) curPeak = {idx: pIdx, rsi: r, price: highs[pIdx], vol: volumes[pIdx]};
    } else if (inHigh && curPeak) { peaks.push(curPeak); inHigh = false; }
  }

  var bull = null, bear = null;
  if (valleys.length >= 2) {
    var v1 = valleys[valleys.length - 2], v2 = valleys[valleys.length - 1];
    if (v2.price < v1.price && v2.rsi > v1.rsi) bull = {msg: "일반 상승 다이버전스", pivotIndex: v2.idx};
  }
  if (peaks.length >= 2) {
    var p1 = peaks[peaks.length - 2], p2 = peaks[peaks.length - 1];
    if (p2.price > p1.price && p2.rsi < p1.rsi) bear = {msg: "일반 하락 다이버전스", pivotIndex: p2.idx};
  }
  if (bull && bear) return bull.pivotIndex >= bear.pivotIndex ? bull : bear;
  return bull || bear || {msg: "", pivotIndex: null};
}

// ---------- 추세선 ----------
function getPivots_TM(data, l, r, isHigh) {
  var pivots = [], len = data.length;
  if (len < l + r + 1) return [];
  for (var i = len - 1 - r; i >= l; i--) {
    var isP = true, val = data[i];
    for (var j = 1; j <= l; j++) { if (isHigh ? data[i - j] > val : data[i - j] < val) { isP = false; break; } }
    if (isP) { for (var k = 1; k <= r; k++) { if (isHigh ? data[i + k] >= val : data[i + k] < val) { isP = false; break; } } }
    if (isP) pivots.push({idx: i, val: val});
  }
  return pivots;
}

function getPivotsWithFallback(data, l, r, isHigh) {
  var pivots = getPivots_TM(data, l, r, isHigh);
  if (pivots.length >= 2) return pivots;
  var n = data.length;
  if (n < 10) return pivots;
  var half = Math.floor(n / 2);
  var recentIdx = -1, recentVal = null, olderIdx = -1, olderVal = null;
  for (var i = half; i < n; i++) {
    if (recentVal === null || (isHigh ? data[i] > recentVal : data[i] < recentVal)) { recentVal = data[i]; recentIdx = i; }
  }
  for (var j = 0; j < half; j++) {
    if (olderVal === null || (isHigh ? data[j] > olderVal : data[j] < olderVal)) { olderVal = data[j]; olderIdx = j; }
  }
  if (recentIdx === -1 || olderIdx === -1 || recentIdx === olderIdx) return pivots;
  return [{idx: recentIdx, val: recentVal}, {idx: olderIdx, val: olderVal}];
}

function calcResLine_TM(pivots, currentIdx) {
  if (pivots.length < 2) return null;
  var p1 = pivots[0], p2 = null;
  for (var i = 1; i < pivots.length; i++) { if (pivots[i].val > p1.val) { p2 = pivots[i]; break; } }
  if (!p2) p2 = pivots[1];
  var slope = (p1.val - p2.val) / (p1.idx - p2.idx);
  return p1.val + slope * (currentIdx - 1 - p1.idx);
}

function calcSupLine_TM(pivots, currentIdx) {
  if (pivots.length < 2) return null;
  var p1 = pivots[0], p2 = null;
  for (var i = 1; i < pivots.length; i++) { if (pivots[i].val < p1.val) { p2 = pivots[i]; break; } }
  if (!p2) p2 = pivots[1];
  var slope = (p1.val - p2.val) / (p1.idx - p2.idx);
  return p1.val + slope * (currentIdx - 1 - p1.idx);
}

function isGenuineResistance(pivots) {
  if (!pivots || pivots.length < 2) return false;
  for (var i = 1; i < pivots.length; i++) if (pivots[i].val > pivots[0].val) return true;
  return false;
}

function isGenuineResistanceWithRecentPeak(pivots, recentHighs, currentPrice) {
  if (isGenuineResistance(pivots)) return true;
  if (!recentHighs || !recentHighs.length || !currentPrice) return false;
  return Math.max.apply(null, recentHighs) > currentPrice * 1.15;
}

function isGenuineSupport(pivots) {
  if (!pivots || pivots.length < 2) return false;
  for (var i = 1; i < pivots.length; i++) if (pivots[i].val < pivots[0].val) return true;
  return false;
}

// 장기 하락선: 확정된 큰 고점 + 그 뒤 가장 최근의 낮은 단기 고점을 이음 (고점 확정에 3주 걸려 장기선이 비는 하락 초입용). 현재가가 큰 고점보다 3% 넘게 아래일 때만
function _downLineFromPeak(lP, sP, viewStartIdx, viewLen, chartHighs, cp) {
  if (!lP || !lP.length || !sP || !cp) return null;
  var p1 = lP[0];
  if (!(cp < p1.val * 0.97)) return null;
  var p2 = null;
  for (var i = 0; i < sP.length; i++) { if (sP[i].idx > p1.idx + 3 && sP[i].val < p1.val) { p2 = sP[i]; break; } }
  if (!p2) return null;
  var slope = (p2.val - p1.val) / (p2.idx - p1.idx), arr = [], broken = false;
  for (var x = viewStartIdx; x < viewStartIdx + viewLen; x++) {
    if (x < p1.idx || broken) { arr.push(null); continue; }
    var v = p1.val + slope * (x - p1.idx);
    if (chartHighs[x - viewStartIdx] > v && x > p2.idx) broken = true;
    arr.push(v);
  }
  return arr;
}

function calcTrendLineArray(pivots, viewStartIdx, viewLen, isResistance, priceHighs, priceLows) {
  if (!pivots || pivots.length < 2) return null;
  var p1 = pivots[0], p2 = null;
  for (var i = 1; i < pivots.length; i++) {
    if (isResistance ? pivots[i].val > p1.val : pivots[i].val < p1.val) { p2 = pivots[i]; break; }
  }
  var fallback = false;
  if (!p2) { p2 = pivots[1]; fallback = true; }
  var slope = (p1.val - p2.val) / (p1.idx - p2.idx);
  if (fallback && priceHighs && priceHighs.length) {                // 채널선(진짜 추세선 아님)이 현재가에서 너무 멀면 숨김 — 하락 중인데 위로 뻗은 선 방지
    var lastX = viewStartIdx + viewLen - 1, lastV = p1.val + slope * (lastX - p1.idx), lastP = priceHighs[priceHighs.length - 1];
    if (lastP > 0 && (isResistance ? lastV > lastP * 1.1 : lastV < lastP * 0.9)) return null;
  }
  var lineStartIdx = Math.min(p1.idx, p2.idx);
  var arr = [], broken = false;
  for (var x = viewStartIdx; x < viewStartIdx + viewLen; x++) {
    if (x < lineStartIdx || broken) { arr.push(null); continue; }
    var lineVal = p1.val + slope * (x - p1.idx);
    var ci = x - viewStartIdx;
    if (isResistance && priceHighs && priceHighs[ci] > lineVal) broken = true;
    else if (!isResistance && priceLows && priceLows[ci] < lineVal) broken = true;
    arr.push(lineVal);
  }
  return arr;
}

// ---------- 차트 마커 ----------
function getHighpointSellMarkersInView(dData, wData, haDaily, viewStartIdx, viewLen) {
  var result = new Array(viewLen).fill(false);
  var wCloses = wData.closes, wHighs = wData.highs, wDates = wData.dates, wLen = wCloses.length;
  if (wLen < 25) return result;
  var wRsiFull = calculateWilderRSI(wCloses, 14);
  var wBb = calculateBollingerUpperArray(wCloses, 20, 2);
  var rsiOffset = wLen - wRsiFull.length;
  var isExtremeHigh = [];
  for (var i = 0; i < wLen; i++) {
    var ri = i - rsiOffset;
    var rsi = (ri >= 0 && ri < wRsiFull.length) ? wRsiFull[ri] : null;
    isExtremeHigh.push(rsi !== null && wBb[i] !== null && wHighs[i] >= wBb[i] && rsi >= 70);
  }
  var isEdge = [];
  for (var e = 0; e < wLen; e++) isEdge.push(e > 0 ? (isExtremeHigh[e] && !isExtremeHigh[e - 1]) : isExtremeHigh[e]);

  var wIdx = -1;
  for (var x = viewStartIdx; x < viewStartIdx + viewLen; x++) {
    var dDate = dData.dates[x];
    while (wIdx + 1 < wLen && wDates[wIdx + 1] <= dDate) wIdx++;
    var recentEdge = false;
    if (wIdx >= 0) {
      for (var k = Math.max(0, wIdx - 1); k <= wIdx; k++) if (isEdge[k]) { recentEdge = true; break; }
    }
    var turnedBear = false;
    if (x >= 1) turnedBear = haDaily.closes[x] <= haDaily.opens[x] && haDaily.closes[x - 1] > haDaily.opens[x - 1];
    result[x - viewStartIdx] = recentEdge && turnedBear;
  }
  return result;
}

function getVolumeSurgeMarkersInView(dData, haDaily, viewStartIdx, viewLen) {
  var result = new Array(viewLen).fill(null);
  for (var x = viewStartIdx; x < viewStartIdx + viewLen; x++) {
    if (x < 20) continue;
    var volMA20 = calculateMA(dData.volumes.slice(x - 20, x), 20);
    if (volMA20 <= 0 || dData.volumes[x] / volMA20 < 2.5) continue;                  // 평소(20일 평균)의 2.5배 이상 터진 날만
    var chg = dData.closes[x] / dData.closes[x - 1] - 1;
    if (Math.abs(chg) < 0.02) continue;                                                // 가격도 2% 넘게 움직인 날만 (거래량만 큰 날 제외)
    result[x - viewStartIdx] = chg > 0 ? 'up' : 'down';
  }
  return result;
}

// 🍀 주봉 초저점(2)·약한 저점(1) 위치를 차트 구간에 맞춰 돌려줌 (레버리지봇과 같은 규칙)
function weeklyLowMarkers(dData, viewStartIdx, viewLen, sym) {
  var out = new Array(viewLen).fill(0);
  try {
    var ts = dData.timestamps || []; if (ts.length < 230) return out;
    var tz = "America/New_York", dates = ts.map(function (t) { return _FD(new Date(t * 1000), tz, "yyyy-MM-dd"); });
    var ht = _botHeat({o: dData.opens, h: dData.highs, l: dData.lows, c: dData.closes, dates: dates}, sym), at = {};
    (ht.mids || []).forEach(function (d) { at[d] = 1; });
    (ht.lows || []).forEach(function (d) { at[d] = 2; });
    for (var i = 0; i < viewLen; i++) { var v = at[dates[viewStartIdx + i]]; if (v) out[i] = v; }
  } catch (e) {}
  return out;
}

function getCloverMarkersInView(dData, haDaily, viewStartIdx, viewLen) {
  var isExtremeLow = calculateIsExtremeLowArray(dData);
  var result = new Array(viewLen).fill(false);
  for (var x = viewStartIdx; x < viewStartIdx + viewLen; x++) {
    var hadRecent = false;
    for (var k = Math.max(0, x - 4); k <= x; k++) if (isExtremeLow[k]) { hadRecent = true; break; }
    var turnedGreen = x >= 1 && haDaily.closes[x] > haDaily.opens[x] && haDaily.closes[x - 1] <= haDaily.opens[x - 1];
    result[x - viewStartIdx] = hadRecent && turnedGreen;
  }
  return result;
}

// ---------- 점수 ----------
function getWeeklyTrendScore(cp, haWeekly, currRsiW, longStopPrice, isHighpointSell) {
  var score = 0, items = [];
  var n = haWeekly.closes.length;
  var curBull = n > 0 && haWeekly.closes[n - 1] > haWeekly.opens[n - 1];
  var prevBull = n > 1 && haWeekly.closes[n - 2] > haWeekly.opens[n - 2];
  var streak = 0;
  for (var i = n - 1; i >= 0; i--) {
    if ((haWeekly.closes[i] > haWeekly.opens[i]) === curBull) streak++; else break;
  }
  if (curBull && prevBull) { score += 4; items.push("주봉 " + streak + "주 연속 양봉 (대세 상승) (+4)"); }
  else if (curBull) { score += 2; items.push("주봉 양봉 전환 (+2)"); }
  else if (streak >= 2) { score -= 3; items.push("주봉 " + streak + "주 연속 음봉 (대세 하락) (-3)"); }
  else { score -= 1; items.push("주봉 음봉 (-1)"); }

  if (currRsiW >= 70) { score -= 1; items.push("주봉 RSI 과매수권 (-1)"); }
  else if (currRsiW <= 30) { score += 1; items.push("주봉 RSI 과매도권 (+1)"); }

  if (longStopPrice) {
    if (cp > longStopPrice) { score += 1; items.push("장기 지지선 위 유지 (+1)"); }
    else { score -= 2; items.push("장기 지지선 이탈 (-2)"); }
  }
  if (isHighpointSell) { score -= 3; items.push("🌋 주봉 과열 후 반전 확정 (-3)"); }

  var summary = score >= 5 ? "🔥 중장기 추세 매우 강함" : score >= 2 ? "📈 중장기 추세 양호"
              : score >= -2 ? "😐 중장기 추세 방향성 불명확" : "📉 중장기 추세 약화";
  return {score: score, items: items, summary: summary};
}

function getAiVerdict2(cp, ma20, rsiD, rsiW, divMsg, isHooked, isVolExhausted, haDaily, haWeekly, shortStop, longStop, currMacd, prevMacd, prev2Macd, currStoch, prevStoch, bbUpper, isHighpointSell, isVolumeSurge, isDailyBullForVol) {
  var score = 0, plus = [], minus = [];
  var hD = haDaily.closes.length, hW = haWeekly.closes.length;
  var dailyBull = hD > 0 && haDaily.closes[hD - 1] > haDaily.opens[hD - 1];
  var weeklyBull = hW > 0 && haWeekly.closes[hW - 1] > haWeekly.opens[hW - 1];
  var weeklyBullPrev = hW > 1 && haWeekly.closes[hW - 2] > haWeekly.opens[hW - 2];
  var dist = (cp - ma20) / ma20;
  var streak = 0;
  if (weeklyBull) { for (var wi = hW - 1; wi >= 0; wi--) { if (haWeekly.closes[wi] > haWeekly.opens[wi]) streak++; else break; } }

  if (cp > ma20) { score += 1; plus.push("현재가 > 20일선 (+1)"); } else { score -= 1; minus.push("현재가 < 20일선 (-1)"); }
  if (dailyBull) { score += 2; plus.push("일봉 하이킨 양봉 (단기 상승) (+2)"); } else { score -= 2; minus.push("일봉 하이킨 음봉 (단기 하락) (-2)"); }
  if (weeklyBull && weeklyBullPrev) { score += 4; plus.push("주봉 " + streak + "주 연속 양봉 (대세 상승) (+4)"); }
  else if (weeklyBull) { score += 2; plus.push("주봉 첫 양봉 전환 (+2)"); }
  else { score -= 3; minus.push("주봉 하락 정체 (-3)"); }

  if (currStoch >= 80) { score += 1; plus.push("스토치RSI 과매수권 진입 (강한 상승 추세) (+1)"); }
  else if (currStoch <= 20) { score -= 1; minus.push("스토치RSI 과매도권 진입 (-1)"); }
  else if (prevStoch <= 20 && currStoch > 20) { score += 1; plus.push("스토치RSI 바닥 탈출 (턴어라운드) (+1)"); }
  else if (prevStoch >= 80 && currStoch < 80) { score -= 1; minus.push("스토치RSI 상승 모멘텀 둔화 (-1)"); }

  if (prevMacd > 0 && currMacd <= 0) { score -= 3; minus.push("MACD 데드크로스 (-3)"); }
  else if (prevMacd < 0 && currMacd >= 0) { score += 3; plus.push("MACD 골든크로스 환호 (+3)"); }
  else if (prevMacd > 0 && currMacd > 0 && currMacd < prevMacd) { score -= 1; minus.push("MACD 상승 탄력 둔화 (-1)"); }
  else if (prevMacd < 0 && currMacd < 0 && currMacd > prevMacd) { score += 1; plus.push("MACD 하락 압력 회복세 (+1)"); }

  if (dist >= 0 && dist < 0.03) { score += 1; plus.push("이평선 근접 지지 영역 (+1)"); }
  if (bbUpper && cp >= bbUpper) { score += 1; plus.push("볼린저 상단 돌파 (모멘텀 폭발) (+1)"); }
  if (shortStop && cp < shortStop && !dailyBull) { score -= 1; minus.push("단기 전환점 이탈 (-1)"); }
  if (longStop && cp < longStop && !weeklyBull) { score -= 2; minus.push("장기 지지선 이탈 (-2)"); }
  else if (longStop && cp <= longStop * 1.03 && cp >= longStop) { score += 1; plus.push("장기 지지선 근접 손익비 우수 (+1)"); }

  if (isHighpointSell) { score -= 4; minus.push("🌋 주봉 과열 후 반전 확정 (-4)"); }
  if (isVolumeSurge) {
    if (isDailyBullForVol) { score += 2; plus.push("📊 거래량 급증 동반 상승 (+2)"); }
    else { score -= 2; minus.push("📊 거래량 급증 동반 하락 (-2)"); }
  }
  if (divMsg && isHooked) {
    if (divMsg.indexOf("상승") !== -1) { score += 2; plus.push("상승 다이버전스 확증 (+2)"); }
    else { score -= 2; minus.push("하락 다이버전스 확증 경고 (-2)"); }
  }
  if (divMsg && divMsg.indexOf("하락") !== -1 && (rsiD > 75 || rsiW > 75)) { score -= 1; minus.push("과매수권 하락 다이버전스 상투 위험 (-1)"); }
  if (isVolExhausted && divMsg && divMsg.indexOf("상승") !== -1) { score += 1; plus.push("매도 거래량 소진 (+1)"); }

  var summary = score >= 7 ? "🔥 지표 대부분이 상승 쪽이에요 (점수 +7 이상). 보유 중이면 유지하고, 새로 사는 것도 검토할 만해요."
              : score >= 3 ? "🎯 상승 쪽이 우세해요 (점수 +3 ~ +6). 한꺼번에 말고 나눠서 사는 걸 고려할 만한 구간이에요."
              : score >= -3 ? "😐 방향이 뚜렷하지 않아요 (점수 -3 ~ +2). 새로 사기엔 이르고, 보유 중이면 20일선·손절 참고선을 지키는지만 보세요."
              : "🚨 하락 쪽이 우세해요 (점수 -4 이하). 새로 사는 건 피하고, 보유 중이면 손절 참고선을 확인하세요.";
  summary += "\n※ 이 점수는 지표를 종합한 참고용이에요. 위 '봇 상태'(사고파는 신호)와는 별개예요.";

  var board = "📋 [AI 지표 스코어보드]\n종합 점수: " + (score >= 0 ? "+" : "") + score + "점\n\n";
  board += "🟢 가점 요인 (+):\n" + (plus.length ? "• " + plus.join("\n• ") : "• 없음") + "\n\n";
  board += "🔴 감점 요인 (-):\n" + (minus.length ? "• " + minus.join("\n• ") : "• 없음") + "\n";
  return {text: "💡 [AI 전략 요약]\n" + summary + "\n\n" + board, score: score, summary: summary};
}

function countConsecutiveHA(ha) {
  var n = ha.closes.length;
  if (n === 0) return {color: null, count: 0};
  var lastBull = ha.closes[n - 1] > ha.opens[n - 1], count = 0;
  for (var i = n - 1; i >= 0; i--) {
    if ((ha.closes[i] > ha.opens[i]) === lastBull) count++; else break;
  }
  return {color: lastBull, count: count};
}

// ==========================================================
// 종목 분석 본체: 텍스트 + 차트 이미지(base64)
// skipChart=true면 차트 없이 표용 요약(meta)만 계산 (포트폴리오 표에 사용)
// ==========================================================
// 🤖 레버리지봇 규칙으로 본 이 종목 (200일선 ±5% 밴드 · 주봉 초저점 · 월봉 매도). 어떤 종목이든 같은 잣대로 보여줘요
function levBotView(dData, sym) {
  try {
    var ts = dData.timestamps || [], n = ts.length; if (n < 230) return "";
    var tz = "America/New_York", d = {o: dData.opens, h: dData.highs, l: dData.lows, c: dData.closes, dates: ts.map(function (t) { return _FD(new Date(t * 1000), tz, "yyyy-MM-dd"); })};
    var ht = _botHeat(d, sym); if (!ht || ht.gap == null) return "";
    var g = ht.gap, st, cp = d.c[n - 1];
    if (g >= 5) st = "🟢 보유 구간 (200일선 +5% 위)";
    else if (g <= -5) st = "🔴 매도·관망 구간 (200일선 −5% 아래)";
    else st = "⚪ 중립 구간 (200일선 ±5% 안: 새로 사지도, 있던 걸 팔지도 않아요)";
    var out = "\n🤖 [레버리지봇 규칙으로 보면]\n• " + st + " · 200일선 대비 " + (g >= 0 ? "+" : "") + g + "%\n";
    var lastLow = ht.lows && ht.lows.length ? ht.lows[ht.lows.length - 1] : null;
    if (ht.wrsi != null) {
      if (ht.down) out += "• 📉 장기 우하향 추세라 주봉 초저점·저점 신호는 쓰지 않아요 (200일선이 6개월 전보다 " + ht.tr + "% · 1년 " + ht.yr + "%)\n";
      else if (ht.wrsi <= 30 && ht.bbg != null && ht.bbg <= 0) out += "• 🍀 주봉 초저점 구간이에요 (주봉 RSI " + ht.wrsi + " · 볼린저 하단 이탈) → 봇이라면 200일선 아래여도 매수해서 주봉 RSI 60 위까지 들고 가요\n";
      else if (ht.wrsi <= 40 && ht.bbg != null && ht.bbg <= 0) out += "• 🌱 약한 저점 (주봉 RSI " + ht.wrsi + " · 볼린저 하단) — 알림만, 매매는 안 해요\n";
      else out += "• 주봉 RSI " + ht.wrsi + (ht.bbg != null && ht.wrsi <= 40 ? " · 볼린저 하단까지 +" + ht.bbg + "%" : "") + (ht.wrsi >= 70 ? " · 🔥 과열 쪽 (매도 신호는 아니고 참고용)" : "") + "\n";
    }
    var mh = monthHaState(dData);
    if (mh && mh.bear) out += "• 🟥 월봉 하이킨아시 음봉 마감 → 봇이라면 무조건 매도, 200일선 새 매수 신호까지 대기\n";
    else if (mh) out += "• 월봉 하이킨아시 양봉 유지 중\n";
    if (lastLow) out += "• 최근 초저점 표시: " + lastLow + "\n";
    return out + "※ 레버리지 ETF(TQQQ·SOXL) 백테스트로 만든 규칙이라 개별주에는 맞지 않을 수 있어요. 참고용이에요.\n";
  } catch (e) { return ""; }
}

// 💵 예금 대용 ETF (CD금리·KOFR·머니마켓·단기통안채 등): 이자만큼 조금씩 오르는 상품이라 매수·매도 신호, 다이버전스가 의미 없음 → 신호와 알림을 안 붙임. 달러 상품은 환율로 움직여서 제외
var _RATE_SET = null, _US_CASH = {SGOV: 1, BIL: 1, SHV: 1};
function isRateEtf(symbol) {
  var t = String(symbol || "").toUpperCase(); if (_US_CASH[t]) return true; if (!/\.KS$/.test(t) || typeof KR_ETFS === "undefined") return false;
  if (!_RATE_SET) { _RATE_SET = {}; KR_ETFS.forEach(function (e) { if (/머니마켓|CD금리|CD1년금리|KOFR|초단기|단기통안|단기금융채|단기채권/.test(e[1]) && !/미국|달러|SOFR|중단기/.test(e[1])) _RATE_SET[e[0] + ".KS"] = 1; }); }
  return !!_RATE_SET[t];
}
// 🛡️ 채권·금리형 ETF 설명: 금리 민감도(듀레이션 대략값) · 왜 오르내리는지 · 최근 흐름. 한국 채권 ETF와 대표 미국 채권 ETF만
var _US_BOND_DUR = {TLT: 17, IEF: 7, IEI: 4.5, SHY: 1.9, BND: 6, AGG: 6, LQD: 8.5, TIP: 6.5, SGOV: 0.1, BIL: 0.1, SHV: 0.3, VGSH: 1.9, VGIT: 5.5, VGLT: 15};
function bondEtfView(ticker, dData) {
  try {
    var t = String(ticker || "").toUpperCase(), code = t.replace(/\.KS$/, ""), nm = null, dur = null, kind = "";
    if (/\.KS$/.test(t) && typeof KR_ETFS !== "undefined") {
      for (var i = 0; i < KR_ETFS.length; i++) if (KR_ETFS[i][0] === code && /채권|안전/.test(KR_ETFS[i][2])) { nm = KR_ETFS[i][1]; break; }
      if (!nm) return "";
      if (/머니마켓|CD금리|KOFR|SOFR|초단기|단기통안|단기금융채|26-12 금융채/.test(nm)) { dur = 0.3; kind = "금리연동·초단기"; }
      else if (/단기채|금융채1~2년|27-12|국고채3년|중단기/.test(nm)) { dur = 1.5; kind = "단기채"; }
      else if (/28-12|우량회사채/.test(nm)) { dur = 2.5; kind = "중단기 회사채"; }
      else if (/종합채권/.test(nm)) { dur = 5; kind = "종합채권(중기)"; }
      else if (/중장기국/.test(nm)) { dur = 6; kind = "중장기 국채"; }
      else if (/국고채10년/.test(nm)) { dur = 8.5; kind = "10년 국채"; }
      else if (/30년|53-09|스트립/.test(nm)) { dur = 20; kind = "30년 장기국채"; }
      else return "";
    } else if (_US_BOND_DUR[t] != null) { dur = _US_BOND_DUR[t]; nm = t; kind = dur < 1 ? "초단기" : dur < 3 ? "단기채" : dur < 8 ? "중기채" : "장기채"; }
    else return "";
    var c = dData.closes, n = c.length; if (n < 60) return "";
    var hi = 0, j; for (j = Math.max(0, n - 250); j < n; j++) if (c[j] > hi) hi = c[j];
    var p = c[n - 1], dd = Math.round((p / hi - 1) * 1000) / 10;
    var r = function (d) { return n > d ? Math.round((p / c[n - 1 - d] - 1) * 1000) / 10 : null; };
    var sg = function (v) { return v == null ? "-" : (v >= 0 ? "+" : "") + v + "%"; };
    var out = "\n🛡️ [채권 ETF로 보면]\n• 종류: " + kind + " · 듀레이션 대략 " + dur + " (정확한 값은 운용사 자료 확인)\n";
    if (dur < 1) out += "• 금리가 올라도 가격이 거의 안 흔들려요. 대신 이자가 금리를 따라 올라가요. 예금 대용이고 큰 수익은 없어요.\n";
    else {
      var mv = Math.round(dur * 0.5 * 10) / 10;
      out += "• 시장금리가 0.5%p 오르면 가격이 약 " + mv + "% 내리고, 0.5%p 내리면 약 " + mv + "% 올라요 (듀레이션 × 금리 변화). 이자 수익이 이 손실을 일부 메워요.\n";
      out += "• 기준금리를 올려도 장기채는 오를 수 있어요. 시장은 인상을 미리 반영하고, 인상 뒤 '경기 둔화·인상 끝' 기대가 커지면 장기금리는 내려요. 증시가 급락하거나 안전자산 선호가 커져도 장기채는 올라요.\n";
      if (dur >= 7) out += "• 듀레이션이 길어서 금리가 반대로 움직이면 같은 폭으로 크게 빠져요. 금리 방향을 맞히는 상품에 가까워요.\n";
    }
    out += "• 최근 흐름: 1개월 " + sg(r(21)) + " · 3개월 " + sg(r(63)) + " · 1년 " + sg(r(Math.min(n - 1, 250))) + " · 1년 고점 대비 " + dd + "%\n";
    if (dur >= 4 && dd >= -2) out += "• 1년 고점 근처예요. 많이 오른 뒤라서 금리가 다시 오르면 되돌림이 클 수 있어요.\n";
    if (dur >= 4 && n >= 125) {
      var st = true, hh = function (e, w) { var m = 0; for (var q = e - w + 1; q <= e; q++) if (c[q] > m) m = c[q]; return m; };
      for (var e2 = 60; e2 < n; e2++) {
        if (st && c[e2] < hh(e2, 60) * 0.97) st = false;
        else if (!st && c[e2] > hh(e2 - 1, 40)) st = true;
      }
      var s120 = 0; for (j = n - 120; j < n; j++) s120 += c[j]; s120 /= 120;
      out += "• 지금 상태(참고): " + (st ? "✅ 보유 구간 (최근 고점에서 -3% 안쪽, 이탈 후엔 40일 고점 돌파 때 재진입)" : "⏸ 쉬는 구간 (고점 -3% 이탈 뒤 아직 40일 고점을 못 넘었어요)") + " · 120일선 " + (p > s120 ? "위" : "아래") + "\n";
      out += "• 과거 약 3년·한국 채권 ETF 시험에서 장기채는 이 규칙이 계속 보유보다 낙폭이 작았어요. 앞으로도 같다는 보장은 없어요.\n";
    }
    return out + "※ 앞으로 금리 방향은 아무도 몰라요. 위 숫자는 대략값이고 참고용이에요.\n";
  } catch (e) { return ""; }
}

// 📊 이 종목의 과거 주봉 신호 뒤 성적: 주봉 RSI(14) 80↑ + 볼린저 상단(초고점), RSI 30↓ + 볼린저 하단(초저점)이었던 주 이후 4주·13주 뒤 변화 (최대 10년, 연속된 주는 한 번으로 셈)
// 단기·중기·장기 추세를 [단기, 중기, 장기] ("상승"/"하락"/"횡보"/null)로 — trendView와 같은 기준
// 추천 계산용: 일봉이 1년치뿐이라 200일선 기울기를 못 구하므로, 장기 추세는 주봉 40주선(≈200일선)으로 대신 계산
function _trPW(d, w) {
  var t = trendParts(d);
  try {
    if (t[2] == null && w && w.closes && w.closes.length >= 60) {
      var c = w.closes, m = c.length, px = c[m - 1];
      var avg = function (e) { var x = 0; for (var i = e - 39; i <= e; i++) x += c[i]; return x / 40; };
      var ma = avg(m - 1), mo = avg(m - 13), sl = (ma / mo - 1) * 100;
      t[2] = px > ma && sl > 2 ? "상승" : (px < ma && sl < -2 ? "하락" : "횡보");
    }
  } catch (e) {}
  return t.join("|");
}
function _trChoppy(c) {                                     // 60일 효율비(순이동÷총이동) 0.2 미만 = 방향 없는 횡보
  var n = c.length; if (n < 62) return false;
  var tot = 0; for (var e = n - 60; e < n; e++) tot += Math.abs(c[e] - c[e - 1]);
  return tot > 0 && Math.abs(c[n - 1] - c[n - 61]) / tot < 0.2;
}
function trendParts(dData) {
  try {
    var c = dData.closes, n = c.length; if (n < 60) return [null, null, null];
    var avg = function (e, L) { var t = 0; for (var i = e - L + 1; i <= e; i++) t += c[i]; return t / L; }, px = c[n - 1];
    var st = function (L, k, thr) { if (n < L + k) return null; var m = avg(n - 1, L), mo = avg(n - 1 - k, L), sl = (m / mo - 1) * 100; return px > m && sl > thr ? "상승" : (px < m && sl < -thr ? "하락" : "횡보"); };
    var r = [st(20, 10, 1), st(50, 20, 1.5), st(200, 60, 2)];
    if (r[0] === "상승" && r[1] === "상승" && _trChoppy(c)) r[0] = "횡보";           // 이평선 위·우상향이어도 60일간 방향 없이 출렁였으면 횡보
    return r;
  } catch (e) { return [null, null, null]; }
}
// 📍 현재 종목 상황: 단기(20일선)·중기(50일선)·장기(200일선) 추세 + 고점/200일선 대비 위치
function _pfx(sym, v) {                                                              // 한국 종목(.KS/.KQ)은 ₩·소수점 없이, 미국은 $
  if (v == null || isNaN(v)) return "-";
  var cu = {T: "¥", L: "p", HK: "HK$", TW: "NT$", TWO: "NT$", PA: "€", DE: "€", AS: "€", MI: "€", VI: "€", MU: "€", SG: "€", DU: "€", SS: "CN¥", SZ: "CN¥", TO: "C$", NE: "C$", AX: "A$", SI: "S$", MX: "MX$", OL: "kr ", ST: "kr "}[(String(sym || "").toUpperCase().match(/\.([A-Z]+)$/) || [])[1]];     // 해외 종목은 그 나라 돈 단위로
  if (cu) return (cu === "p" ? "" : cu) + Number(v).toFixed(2) + (cu === "p" ? "p" : "");
  return /\.(KS|KQ)$/i.test(String(sym || "")) ? "₩" + Math.round(Number(v)).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ",") : "$" + Number(v).toFixed(2);
}
function trendView(dData, ticker) {
  try {
    var c = dData.closes, n = c.length;
    if (n < 60) return "";
    var avg = function (e, L) { var t = 0; for (var i = e - L + 1; i <= e; i++) t += c[i]; return t / L; };
    var px = c[n - 1];
    var st = function (L, k, thr) {
      if (n < L + k) return null;
      var m = avg(n - 1, L), mo = avg(n - 1 - k, L), sl = (m / mo - 1) * 100;
      return px > m && sl > thr ? "상승" : (px < m && sl < -thr ? "하락" : "횡보");
    };
    var s = st(20, 10, 1), m = st(50, 20, 1.5), l = st(200, 60, 2);
    var choppy = s === "상승" && m === "상승" && _trChoppy(c); if (choppy) s = "횡보";
    var arr = [s, m, l].filter(function (x) { return x; });
    if (arr.length < 2) return "";
    var head;
    if (s === "상승" && m === "상승" && (l === "상승" || l == null)) head = "📈 추세 상승";
    else if (s === "하락" && m === "하락" && (l === "하락" || l == null)) head = "📉 추세 하락";
    else if (l === "상승" && s === "하락") head = "🔻 상승 중 눌림";
    else if (l === "하락" && s === "상승") head = "🔼 하락 중 반등";
    else head = choppy ? "➡️ 횡보 (이평선은 위, 방향 없이 출렁임)" : "➡️ 횡보";
    try {                                                                          // 이평선만 보면 위아래로 출렁여도 '상승'으로 나와서: 60일 효율비(순이동÷총이동)가 0.2 미만이면 방향 없는 횡보로 표시
      if (n >= 62 && head.indexOf("추세 상승") !== -1) {
        var _tot = 0; for (var _e = n - 60; _e < n; _e++) _tot += Math.abs(c[_e] - c[_e - 1]);
        if (_tot > 0 && Math.abs(c[n - 1] - c[n - 61]) / _tot < 0.2) head = "➡️ 횡보 (이평선은 위, 방향 없이 출렁임)";
      }
    } catch (e) {}
    var hi = Math.max.apply(null, c.slice(Math.max(0, n - 252)));
    var fromHi = (px / hi - 1) * 100;
    var out = "📍 [현재 종목 상황] " + head + "\n단기 " + s + " · 중기 " + m + " · 장기 " + (l || "-");
    out += "\n고점 대비 " + fromHi.toFixed(1) + "%";
    if (n >= 200) out += " · 200일선 대비 " + ((px / avg(n - 1, 200) - 1) * 100 >= 0 ? "+" : "") + ((px / avg(n - 1, 200) - 1) * 100).toFixed(1) + "%";
    try {                                                                          // 🛑 손절선: 최근 10일 저점 / 장기: 60·120·252일 저점 중 단기보다 1% 넘게 낮은 첫 값
      var lw = dData.lows || [], mn = function (d) { var v = Infinity; for (var q = Math.max(0, lw.length - d); q < lw.length; q++) if (lw[q] > 0 && lw[q] < v) v = lw[q]; return v; };
      if (lw.length >= 20) {
        var s1 = mn(10), s2 = Infinity, ds = [60, 120, 252];
        for (var z = 0; z < ds.length; z++) { var v2 = mn(ds[z]); if (v2 < s1 * 0.99) { s2 = v2; break; } }
        var pc = function (v) { var r = (v / px - 1) * 100; return (r >= 0 ? "+" : "") + r.toFixed(1) + "%"; };
        out += "\n🛑 손절선 " + _pfx(ticker, s1) + " (" + pc(s1) + ")" + (s2 < Infinity ? "|장기 손절선 " + _pfx(ticker, s2) + " (" + pc(s2) + ")" : "|장기 손절선 없음 (1년 신저가 구간)");
      }
    } catch (e2) {}
    return out + "\n\n";
  } catch (e) { return ""; }
}

function rsiHistView(wData) {
  try {
    var c = wData.closes || [], hi = wData.highs || [], lo = wData.lows || [], ts = wData.timestamps || [], dt = ts.map(function (t) { return _FD(new Date(t * 1000), "America/New_York", "yyyy-MM-dd"); }), m = c.length; if (m < 60) return "";
    var rs = [], g = 0, l = 0, j, df;
    for (j = 1; j <= 14; j++) { df = c[j] - c[j - 1]; if (df > 0) g += df; else l -= df; }
    g /= 14; l /= 14; rs[14] = l === 0 ? 100 : 100 - 100 / (1 + g / l);
    for (j = 15; j < m; j++) { df = c[j] - c[j - 1]; g = (g * 13 + Math.max(df, 0)) / 14; l = (l * 13 + Math.max(-df, 0)) / 14; rs[j] = l === 0 ? 100 : 100 - 100 / (1 + g / l); }
    var bb = function (i) { var w = c.slice(i - 19, i + 1), mu = 0, v = 0; w.forEach(function (x) { mu += x; }); mu /= 20; w.forEach(function (x) { v += (x - mu) * (x - mu); }); var sd = Math.sqrt(v / 19); return [mu - 2 * sd, mu + 2 * sd]; };
    var top = [], low = [], ob = [], os = [], i;
    for (i = 20; i < m; i++) {
      var b = bb(i);
      if (rs[i] >= 70) ob.push(i);
      if (rs[i] <= 30) os.push(i);
      if (rs[i] >= 80 && hi[i] >= b[1]) top.push(i);
      else if (rs[i] <= 30 && lo[i] <= b[0]) low.push(i);
    }
    var episodes = function (a) { var o = []; a.forEach(function (i) { if (!o.length || i - o[o.length - 1].last > 2) o.push({first: i, last: i}); else o[o.length - 1].last = i; }); return o.map(function (e) { return e.first; }); };
    var stat = function (idx, k) {
      var r = idx.filter(function (i) { return i + k < m - 0; }).map(function (i) { return (c[i + k] / c[i] - 1) * 100; });
      if (!r.length) return null;
      var sorted = r.slice().sort(function (a, b) { return a - b; }), avg = r.reduce(function (a, b) { return a + b; }, 0) / r.length;
      return {n: r.length, up: Math.round(r.filter(function (x) { return x > 0; }).length / r.length * 100), avg: avg, med: sorted[Math.floor(sorted.length / 2)]};
    };
    var fm = function (x) { return (x >= 0 ? "+" : "") + x.toFixed(0) + "%"; };
    var block = function (name, idx) {
      var ep = episodes(idx); if (!ep.length) return "• " + name + ": 최근 10년간 이런 주가 없었어요\n";
      var s4 = stat(ep, 4), s13 = stat(ep, 13), t = "• " + name + " " + ep.length + "번";
      if (s4) t += " → 4주 뒤 평균 " + fm(s4.avg) + "(중앙 " + fm(s4.med) + ", 오른 비율 " + s4.up + "%)";
      if (s13) t += ", 13주 뒤 평균 " + fm(s13.avg) + "(중앙 " + fm(s13.med) + ", 오른 비율 " + s13.up + "%)";
      var dd = [], uu = [];
      ep.forEach(function (i) { if (i + 13 < m) { var mn = 1e12, mx = 0, q; for (q = i + 1; q <= i + 13; q++) { if (lo[q] < mn) mn = lo[q]; if (hi[q] > mx) mx = hi[q]; } dd.push((mn / c[i] - 1) * 100); uu.push((mx / c[i] - 1) * 100); } });
      if (dd.length) t += "\n   13주 안에 가장 많이 빠졌을 때 평균 " + fm(dd.reduce(function (a, b2) { return a + b2; }, 0) / dd.length) + " · 가장 많이 올랐을 때 평균 " + fm(uu.reduce(function (a, b2) { return a + b2; }, 0) / uu.length);
      var last = ep.slice(-3).map(function (i) { var x = i + 13 < m ? " → 13주 뒤 " + fm((c[i + 13] / c[i] - 1) * 100) : " → 아직 13주 안 지남"; return String(dt[i] || "").slice(0, 10) + x; });
      return t + "\n   최근: " + last.join(" · ") + "\n";
    };
    var cur = rs[m - 1], b2 = bb(m - 1), state = "";
    if (cur >= 80 && hi[m - 1] >= b2[1]) state = "🔥 지금은 과매수 · 초고점 상태예요 (주봉 RSI " + cur.toFixed(0) + " · 볼린저 상단 이상)";
    else if (cur >= 70) state = "🔴 지금은 과매수 상태예요 (주봉 RSI " + cur.toFixed(0) + ")";
    else if (cur <= 30 && lo[m - 1] <= b2[0]) state = "🍀 지금은 과매도 · 초저점 상태예요 (주봉 RSI " + cur.toFixed(0) + " · 볼린저 하단 이탈)";
    else if (cur <= 30) state = "🔵 지금은 과매도 상태예요 (주봉 RSI " + cur.toFixed(0) + ")";
    else state = "지금 주봉 RSI " + cur.toFixed(0) + " (과매수·과매도 아님)";
    return "\n📊 [이 종목의 과거 주봉 신호 뒤 성적]\n• " + state + "\n" + block("🔥 초고점(RSI 80↑·볼린저 상단)", top) + block("🍀 초저점(RSI 30↓·볼린저 하단)", low) + "※ 최근 약 10년 이 종목 기록이고 표본이 적어요(몇 번뿐). 같은 일이 또 일어난다는 보장은 없어요. 참고용이에요.\n";
  } catch (e) { return ""; }
}

// 🤖 레버리지봇 규칙 차트용 데이터 (최근 약 1년 6개월)
function levBotChart(dData, ticker) {
  try {
    var ts = dData.timestamps || [], n = ts.length; if (n < 230) return null;
    var tz = "America/New_York", d = {o: dData.opens, h: dData.highs, l: dData.lows, c: dData.closes, dates: ts.map(function (t) { return _FD(new Date(t * 1000), tz, "yyyy-MM-dd"); })};
    var k0 = Math.max(0, n - 378), sma = [], i;
    for (i = k0; i < n; i++) sma.push(i + 1 < 200 ? null : _r2(botSma(d.c.slice(i - 199, i + 1), 200)));
    return {s: ticker, heat: _botHeat(d, ticker), t: d.dates.slice(k0), o: d.o.slice(k0).map(_r2), h: d.h.slice(k0).map(_r2), l: d.l.slice(k0).map(_r2), c: d.c.slice(k0).map(_r2), line: sma, lineLabel: "200일선", marks: []};
  } catch (e) { return null; }
}

// 분석용 야후 시세(2년 일봉 + 10년 주봉)를 5분 동안 압축해서 저장: 글 분석과 차트 분석이 같은 데이터를 두 번 받지 않게
var _YD_FS = 0;                                                      // 이번 분석에서 야후 시세 받는 데 쓴 시간(ms): 느릴 때 어디서 걸리는지 보려고
function _ydFetch(ticker, base, noStore) {
  var cache = CacheService.getScriptCache(), key = "yd2_" + ticker;
  try {
    var hit = cache.get(key);
    if (hit) {
      var o = JSON.parse(Utilities.ungzip(Utilities.newBlob(Utilities.base64Decode(hit), "application/x-gzip")).getDataAsString());
      return o.map(function (t) { return {getResponseCode: function () { return 200; }, getContentText: function () { return t; }}; });
    }
  } catch (e) {}
  var resps = null; _YD_FS = 0; var fsT0 = Date.now();
  for (var at = 0; at < 3; at++) {                                   // 야후가 연달아 오는 요청을 잠깐 거절(429)할 수 있어, 주소를 바꿔 가며 최대 2번 더 시도
    var bs = at === 1 ? base.replace("query1.", "query2.") : base;
    if (at > 0) Utilities.sleep(700 * at);
    _trc(ticker, "야후에 시세 요청 중 (" + (at + 1) + "번째 시도)"); var ft0 = Date.now();
    resps = _UFA([
      {url: bs + "?range=2y&interval=1d", muteHttpExceptions: true},
      {url: bs + "?range=10y&interval=1wk", muteHttpExceptions: true}
    ]);
    _trc(ticker, "야후 응답 " + resps[0].getResponseCode() + "/" + resps[1].getResponseCode() + " (" + ((Date.now() - ft0) / 1000).toFixed(1) + "초)");
    if (resps[0].getResponseCode() === 200 && resps[1].getResponseCode() === 200) break;
  }
  _YD_FS = Date.now() - fsT0;
  if (noStore) return resps;                                          // 빠른 분석(글+간단차트)은 압축·저장 생략 (이 작업이 1초 가까이 걸려서)
  try {
    if (resps[0].getResponseCode() === 200 && resps[1].getResponseCode() === 200) {
      var z = Utilities.base64Encode(Utilities.gzip(Utilities.newBlob(JSON.stringify([resps[0].getContentText(), resps[1].getContentText()]))).getBytes());
      if (z.length < 95000) cache.put(key, z, 300);
    }
  } catch (e) {}
  return resps;
}
function analyzeStock(ticker, skipChart, stratKey, withCd) {
  var base = "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(ticker);
  var resps = _ydFetch(ticker, base, skipChart);
  if (resps[0].getResponseCode() !== 200 || resps[1].getResponseCode() !== 200) {
    return {ok: false, msg: ticker + " 데이터를 찾을 수 없어요. 티커를 확인하세요."};
  }
  _trc(ticker, "계산 중");
  var dData = processYahooData(JSON.parse(resps[0].getContentText()));
  var wData = processYahooData(JSON.parse(resps[1].getContentText()));
  if (!dData || dData.closes.length < 60 || !wData) return {ok: false, msg: ticker + " 데이터 부족으로 분석 불가예요."};

  var len = dData.closes.length;
  var cp = dData.closes[len - 1], ch = dData.highs[len - 1], cl = dData.lows[len - 1];

  var ma20 = calculateMA(dData.closes, 20);
  var rsi9 = calculateWilderRSI(dData.closes, 9);
  var stochRSI = calculateStochasticRSI(rsi9, 14);
  var currRsi9 = rsi9[rsi9.length - 1];
  var currStoch = stochRSI[stochRSI.length - 1], prevStoch = stochRSI[stochRSI.length - 2];
  var currRsiW = calculateWilderRSI(wData.closes, 14).pop() || 0;
  var bbUpper = calculateBollingerUpper(dData.closes, 20, 2);

  var macdData = calculateMACDOscillator(dData.closes);
  var mLen = macdData.length;
  var currMacd = macdData[mLen - 1], prevMacd = macdData[mLen - 2], prev2Macd = macdData[mLen - 3];

  var haDaily = calculateHeikinAshi_GAS(dData);
  var haWeekly = calculateHeikinAshi_GAS(wData);
  var hLenD = haDaily.closes.length, hLenW = haWeekly.closes.length;

  var div = detectDivergenceFinal(dData, rsi9);
  var isVolExhausted = dData.volumes[len - 1] < (dData.volumes[div.pivotIndex || len - 10] * 0.95);
  var isHooked = false;
  if (div.msg.indexOf("상승") !== -1 && prevStoch <= 35 && currStoch > prevStoch) isHooked = true;
  else if (div.msg.indexOf("하락") !== -1 && prevStoch >= 65 && currStoch < prevStoch) isHooked = true;

  var sPivotsH = getPivotsWithFallback(dData.highs, 3, 3, true);
  var lPivotsH = getPivotsWithFallback(dData.highs, 15, 15, true);
  var sPivotsL = getPivotsWithFallback(dData.lows, 3, 3, false);
  var lPivotsL = getPivotsWithFallback(dData.lows, 15, 15, false);

  var shortStopPrice = null, longStopPrice = null;
  for (var i = hLenD - 1; i >= 1; i--) {
    if (haDaily.closes[i] > haDaily.opens[i] && haDaily.closes[i - 1] <= haDaily.opens[i - 1]) { shortStopPrice = haDaily.lows[i]; break; }
  }
  if (!shortStopPrice) shortStopPrice = Math.min.apply(null, dData.lows.slice(-10));     // 깨졌다고 손절가를 내리지 않음 (이탈로 표시)
  for (var w = hLenW - 1; w >= 1; w--) {
    if (haWeekly.closes[w] > haWeekly.opens[w] && haWeekly.closes[w - 1] <= haWeekly.opens[w - 1]) { longStopPrice = haWeekly.lows[w]; break; }
  }
  if (!longStopPrice) longStopPrice = Math.min.apply(null, dData.lows.slice(-40));

  var sResPrice = calcResLine_TM(sPivotsH, len), lResPrice = calcResLine_TM(lPivotsH, len);
  var sSupPrice = calcSupLine_TM(sPivotsL, len), lSupPrice = calcSupLine_TM(lPivotsL, len);

  var nearCands = [];
  if (ma20 && ma20 < cp) nearCands.push(ma20);
  if (sSupPrice && sSupPrice < cp) nearCands.push(sSupPrice);
  var entryZone1 = nearCands.length ? Math.max.apply(null, nearCands) : null;
  var entryZone2 = (lSupPrice && lSupPrice < cp && (!entryZone1 || lSupPrice < entryZone1)) ? lSupPrice : null;

  var isHighpointSell = false;   // 백테스트(128종목·3,470번)에서 평소와 차이 없어 점수·알림에서 뺌
  var isDailyBullForVol = haDaily.closes[hLenD - 1] > haDaily.opens[hLenD - 1];
  var volMA20 = calculateMA(dData.volumes.slice(0, len - 1), 20);
  var volRatio = volMA20 > 0 ? dData.volumes[len - 1] / volMA20 : 0;
  var isVolumeSurge = volMA20 > 0 && volRatio >= 1.5;

  var verdict = getAiVerdict2(cp, ma20, currRsi9, currRsiW, div.msg, isHooked, isVolExhausted, haDaily, haWeekly, shortStopPrice, longStopPrice, currMacd, prevMacd, prev2Macd, currStoch, prevStoch, bbUpper, isHighpointSell, isVolumeSurge, isDailyBullForVol);
  var weekly = getWeeklyTrendScore(cp, haWeekly, currRsiW, longStopPrice, isHighpointSell);

  // ---------- 텍스트 ----------
  var _nm = "";                                                           // 종목 이름: 한국 ETF는 앱 목록 이름, 나머지는 야후가 주는 이름
  try {
    var _kc = String(ticker).toUpperCase().replace(/\.KS$/, "");
    if (/\.KS$/i.test(ticker) && typeof KR_ETFS !== "undefined") for (var _ki = 0; _ki < KR_ETFS.length; _ki++) if (KR_ETFS[_ki][0] === _kc) { _nm = KR_ETFS[_ki][1]; break; }
    if (!_nm) { var _mt = JSON.parse(resps[0].getContentText()).chart.result[0].meta || {}; _nm = String(_mt.longName || _mt.shortName || "").trim(); }
  } catch (e) {}
  var res = "🏛️ [" + ticker + " ]\n" + (_nm ? "이름: " + _nm + "\n" : "") + "현재가: " + _pfx(ticker, cp) + "\n";
  if (entryZone1 || entryZone2) {
    res += "📍 진입 후보 자리 (참고용, 매수 신호 아님)\n";
    if (entryZone1) res += "  1차: " + _pfx(ticker, entryZone1) + " (20일선/단기지지 근접)\n";
    if (entryZone2) res += "  2차: " + _pfx(ticker, entryZone2) + " (장기지지 근접, 더 깊은 조정 시)\n";
  }
  res += "\n";
  if (isHighpointSell) res += "🌋 [장기 고점 매도 신호] 주봉 과열(RSI 70+/볼린저 상단) 이후 일봉 하이킨아시 반전 확정 - 이익 실현/위험 관리 고려\n\n";
  if (isVolumeSurge) {
    res += "📊 [거래량 급증] 평균 대비 " + volRatio.toFixed(1) + "배, " + (isDailyBullForVol ? "상승 동반 - 매수세 유입 확인" : "하락 동반 - 매도 압력 확인") + "\n\n";
  }
  res += verdict.text + "\n";
  res += "📈 [중장기 추세 점수 (주봉 기준)]\n" + weekly.summary + " (" + (weekly.score >= 0 ? "+" : "") + weekly.score + "점)\n• " + weekly.items.join("\n• ") + "\n\n";

  var viewLen = Math.min(90, len);
  var chartHighs = dData.highs.slice(-viewLen);
  var chartLows = dData.lows.slice(-viewLen);
  var lResG = isGenuineResistanceWithRecentPeak(lPivotsH, chartHighs, cp);
  var sResG = isGenuineResistanceWithRecentPeak(sPivotsH, chartHighs, cp);
  var sSupG = isGenuineSupport(sPivotsL), lSupG = isGenuineSupport(lPivotsL);

  res += "\n📍 [트렌드 라인]\n";
  if (lResPrice) res += (lResG ? "장기저항: " : "장기채널상단(참고): ") + _pfx(ticker, lResPrice) + " (" + ((cp > lResPrice || ch > lResPrice) ? "🚀 돌파" : "🎯 대기") + ")\n";
  else if (lPivotsH.length === 1) res += "장기수평저항: " + _pfx(ticker, lPivotsH[0].val) + "\n";
  if (sResPrice) res += (sResG ? "단기저항: " : "단기채널상단(참고): ") + _pfx(ticker, sResPrice) + " (" + ((cp > sResPrice || ch > sResPrice) ? "🔥 돌파" : "🔍 확인") + ")\n";
  if (sSupPrice) res += (sSupG ? "단기지지: " : "단기채널하단(참고): ") + _pfx(ticker, sSupPrice) + " (" + ((cp < sSupPrice || cl < sSupPrice) ? "🚨 이탈" : "✅ 유지") + ")\n";
  else if (sPivotsL.length === 1) res += "단기수평지지: " + _pfx(ticker, sPivotsL[0].val) + "\n";
  if (lSupPrice) res += (lSupG ? "장기지지: " : "장기채널하단(참고): ") + _pfx(ticker, lSupPrice) + " (" + ((cp < lSupPrice || cl < lSupPrice) ? "📉 이탈" : "🛡️ 강력") + ")\n";
  else if (lPivotsL.length === 1) res += "장기수평지지: " + _pfx(ticker, lPivotsL[0].val) + "\n";

  res += "\n📊 [하이킨 아시 추세]\n";
  var ds = countConsecutiveHA(haDaily), ws = countConsecutiveHA(haWeekly);
  if (ds.count > 0) res += "일봉: " + (ds.color ? "🟢 양봉" : "🔴 음봉") + " " + ds.count + "일 연속 (" + (ds.color ? "단기 상승" : "단기 하락") + ")\n";
  if (ws.count > 0) res += "주봉: " + (ws.color ? "🟢 양봉" : "🔴 음봉") + " " + ws.count + "주 연속 (" + (ws.color ? "대세 상승" : "대세 하락") + ")\n";
  var mhs = monthHaState(dData);
  if (mhs) {
    res += "월봉: " + (mhs.bear ? "🔴 음봉" : "🟢 양봉") + " " + mhs.count + "개월 연속 (마지막 마감 " + mhs.key + ")\n";
    if (mhs.bear) res += "🟥 월봉 하이킨아시 음봉 마감 → 매도 신호 (다른 조건과 상관없이 표시, 양봉으로 바뀌기 전까지)\n";
  }
  if (hLenD >= 2 && haDaily.closes[hLenD - 1] > haDaily.opens[hLenD - 1] && haDaily.closes[hLenD - 2] < haDaily.opens[hLenD - 2]) {
    res += "💥 일봉 턴어라운드(발목) 발생\n";
  }

  var sigState = getSignalState(dData, haDaily);          // ① 먼저 만들고
  var stratState = getStrategyState(ticker, stratKey);    // ② 전략 상태를 구해서
  if (stratState) sigState = stratState;                  // ③ 덮어쓴 다음에
  if (isRateEtf(ticker)) sigState = null;                 // 예금 대용 ETF는 신호 없음
  var sigCtx = getSignalContext(dData, wData, haDaily, haWeekly, ticker);
  if (sigState) res += "\n🤖 [봇 상태] " + sigState.text + "\n";   // ④ 사용
  res += levBotView(dData, ticker);
  res += bondEtfView(ticker, dData);
  res += rsiHistView(wData);
  res += "\n" + trendView(dData, ticker);
  res += sigCtx.text;
  
  // 포트폴리오 표용 요약
  var meta = {price: cp, score: verdict.score, buyZone: entryZone1, trendUp: isDailyBullForVol, state: sigState,
              ctx: {cls: sigCtx.cls.name, atrPct: sigCtx.atrPct, stopPct: sigCtx.cls.stopPct, sideways: sigCtx.sideways}};
  var lev = levBotChart(dData, ticker);

  if (skipChart && !withCd) return {ok: true, text: res, image: null, meta: meta, lev: lev};   // 포트폴리오 표 등은 차트 데이터 계산을 건너뜀
  // ---------- 차트 데이터 ----------
  var chartDates = dData.dates.slice(-viewLen), chartOpens = dData.opens.slice(-viewLen);
  var chartCloses = dData.closes.slice(-viewLen), chartVolumes = dData.volumes.slice(-viewLen);
  var localMin = Math.min.apply(null, chartLows), localMax = Math.max.apply(null, chartHighs);
  var markerOffset = (localMax - localMin) * 0.05 || chartCloses[0] * 0.02;

  var _fl = haSignalFlags(dData, haDaily);
  var fullBuy = _fl.buy.slice(), fullSell = _fl.sell.slice();
  applyStrategyToMarkers(dData, ticker, stratKey, fullBuy, fullSell);
  if (isRateEtf(ticker)) { fullBuy = fullBuy.map(function () { return false; }); fullSell = fullSell.map(function () { return false; }); }

  var chartMa20 = [], buyMarkers = [], sellMarkers = [];
  for (var c = len - viewLen; c < len; c++) {
    var idx = c - (len - viewLen);
    chartMa20.push(calculateMA(dData.closes.slice(0, c + 1), 20));
    buyMarkers.push(fullBuy[c] ? chartLows[idx] - markerOffset : null);
    sellMarkers.push(fullSell[c] ? chartHighs[idx] + markerOffset : null);
  }

  var viewStartIdx = len - viewLen;
  var lResArr = calcTrendLineArray(lPivotsH, viewStartIdx, viewLen, true, chartHighs, chartLows);
  if (!lResArr) lResArr = _downLineFromPeak(lPivotsH, sPivotsH, viewStartIdx, viewLen, chartHighs, cp);
  var sResArr = calcTrendLineArray(sPivotsH, viewStartIdx, viewLen, true, chartHighs, chartLows);
  var sSupArr = calcTrendLineArray(sPivotsL, viewStartIdx, viewLen, false, chartHighs, chartLows);
  var lSupArr = calcTrendLineArray(lPivotsL, viewStartIdx, viewLen, false, chartHighs, chartLows);

  var cd = null;                                          // 앱이 직접 그리는 차트 데이터 (이미지 서버를 안 거침)
  try {
    cd = buildChartPayload(ticker, chartDates, chartOpens, chartHighs, chartLows, chartCloses, chartVolumes, chartMa20,
      buyMarkers, sellMarkers, lResArr, sResArr, sSupArr, lSupArr, lResG, sResG, sSupG, lSupG,
      getHighpointSellMarkersInView(dData, wData, haDaily, viewStartIdx, viewLen),
      getVolumeSurgeMarkersInView(dData, haDaily, viewStartIdx, viewLen),
      longStopPrice, entryZone1, entryZone2, macdData.slice(-viewLen),
      getCloverMarkersInView(dData, haDaily, viewStartIdx, viewLen),
      rsi9.slice(-viewLen), stochRSI.slice(-viewLen), weeklyLowMarkers(dData, viewStartIdx, viewLen, ticker));
  } catch (e) { console.error("차트 데이터 실패: " + e.message); }
  try {                                                   // 20선 기울기 매수·매도 표시 (추천봇 규칙과 같음): 상승추세 종목에서 20선이 5일 전보다 1% 넘게 오르면 매수(눌), 20선이 내려가기 시작하면 매도(매). 횡보는 안 뜸
    if (cd) {
      var _off = markerOffset * 1.6, _pb = [], _pbh = [], _pbs = [], _s0 = len - viewLen, _pos = false;
      for (var _z = 0; _z < viewLen; _z++) { _pb.push(null); _pbh.push(null); _pbs.push(null); }
      for (var _k = Math.max(_s0 - 60, 225); _k < len; _k++) {
        var _ix = _k - _s0;
        if (!_pos) {
          if (slopeBuyNow(dData.closes, _k, dData)) { _pos = true; if (_ix >= 0) _pb[_ix] = Number((chartLows[_ix] - _off).toFixed(2)); }
          else { dData._noChop = true; var _hb = slopeBuyNow(dData.closes, _k, dData); dData._noChop = false;          // 횡보 필터에만 걸린 자리 = '보류' (봇은 안 사고, 차트에만 빈 동그라미로 표시)
            if (_hb) { _pos = true; if (_ix >= 0) _pbh[_ix] = Number((chartLows[_ix] - _off).toFixed(2)); } }
        } else {
          var _sl = sma20Slope(dData.closes, _k);
          if (_sl != null && _sl < 0) { _pos = false; if (_ix >= 0) _pbs[_ix] = Number((chartHighs[_ix] + _off).toFixed(2)); }
        }
      }
      cd.pb = _pb; cd.pbh = _pbh; cd.pbs = _pbs;
    }
  } catch (e) { console.error("20선 기울기 표시 실패: " + e.message); }
  if (skipChart) return {ok: true, text: res, image: null, meta: meta, lev: lev, cd: cd};
  var image = null;
  try {
    image = buildChartImage2(ticker, chartDates, chartOpens, chartHighs, chartLows, chartCloses, chartVolumes, chartMa20,
      buyMarkers, sellMarkers, lResArr, sResArr, sSupArr, lSupArr, lResG, sResG, sSupG, lSupG,
      getHighpointSellMarkersInView(dData, wData, haDaily, viewStartIdx, viewLen),
      getVolumeSurgeMarkersInView(dData, haDaily, viewStartIdx, viewLen),
      longStopPrice, entryZone1, entryZone2, macdData.slice(-viewLen),
      getCloverMarkersInView(dData, haDaily, viewStartIdx, viewLen),
      rsi9.slice(-viewLen), stochRSI.slice(-viewLen), undefined, weeklyLowMarkers(dData, viewStartIdx, viewLen, ticker));
      getDivergenceView(dData, rsi9, viewStartIdx, viewLen)
  } catch (e) {
    console.error("차트 생성 실패: " + e.message); _QC_ERR = "차트 만들기 오류: " + e.message;
  }
  return {ok: true, text: res, image: image, meta: meta, lev: lev, cd: cd, chartErr: image ? "" : String(typeof _QC_ERR !== "undefined" ? _QC_ERR : "").slice(0, 200)};
}

// ==========================================================
// QuickChart로 차트 이미지 생성 → base64 반환 (실패 시 null)
// ==========================================================
function buildChartImage(ticker, dates, opens, highs, lows, closes, volumes, ma20, buyMarkers, sellMarkers,
    lResArr, sResArr, sSupArr, lSupArr, lResG, sResG, sSupG, lSupG, highpointSell, volSurge,
    longStopPrice, entryZone1, entryZone2, macdValues, cloverMarkers) {

  var surgeCandle = [], candle = [], ma = [], buy = [], sell = [], hp = [], clover = [], surgeUp = [], surgeDown = [];
  var vol = [], volColors = [], lRes = [], sRes = [], sSup = [], lSup = [];
  var macdBar = [], macdLine = [], macdColors = [];
  var rangeMax = Math.max.apply(null, highs), rangeMin = Math.min.apply(null, lows);
  var offset = (rangeMax - rangeMin) * 0.03 || closes[0] * 0.01;

  for (var i = 0; i < dates.length; i++) {
    candle.push({x: dates[i], o: opens[i], h: highs[i], l: lows[i], c: closes[i]});
    ma.push({x: dates[i], y: ma20[i]});
    vol.push({x: dates[i], y: volumes[i]});
    volColors.push(closes[i] >= opens[i] ? 'rgba(38,166,154,0.6)' : 'rgba(239,83,80,0.6)');
    if (buyMarkers[i] !== null) buy.push({x: dates[i], y: buyMarkers[i]});
    if (sellMarkers[i] !== null) sell.push({x: dates[i], y: sellMarkers[i]});
    if (highpointSell[i]) hp.push({x: dates[i], y: highs[i] + offset * 2});
    if (cloverMarkers[i]) clover.push({x: dates[i], y: lows[i] - offset});
    if (volSurge[i]) surgeCandle.push({x: dates[i], o: opens[i], h: highs[i], l: lows[i], c: closes[i]});   // 거래량 급증한 날의 캔들은 노란 굵은 테두리로
    if (volSurge[i] === 'up') surgeUp.push({x: dates[i], y: volumes[i] * 1.15});
    else if (volSurge[i] === 'down') surgeDown.push({x: dates[i], y: volumes[i] * 1.15});
    if (lResArr) lRes.push({x: dates[i], y: lResArr[i]});
    if (sResArr) sRes.push({x: dates[i], y: sResArr[i]});
    if (sSupArr) sSup.push({x: dates[i], y: sSupArr[i]});
    if (lSupArr) lSup.push({x: dates[i], y: lSupArr[i]});
    var mv = macdValues[i] !== undefined ? macdValues[i] : 0;
    macdBar.push({x: dates[i], y: mv});
    macdLine.push({x: dates[i], y: mv});
    macdColors.push(mv >= 0 ? 'rgba(38,166,154,0.7)' : 'rgba(239,83,80,0.7)');
  }

  var priceMin = Math.min.apply(null, lows), priceMax = Math.max.apply(null, highs);
  var priceAxisMax = priceMax;
  var priceAxisMin = (priceMin - 0.35 * priceMax) / (1 - 0.35);
  var macdAbsMax = Math.max.apply(null, macdBar.map(function (d) { return Math.abs(d.y); })) || 1;
  var macdTotal = macdAbsMax / 0.08;
  var macdAxisMin = -0.24 * macdTotal, macdAxisMax = macdTotal * (1 - 0.24);
  var maxVol = Math.max.apply(null, volumes);
  var volMax = isFinite(maxVol) && maxVol > 0 ? maxVol * 8 : 100;

  var stop = [], z1 = [], z2 = [];
  for (var h = Math.max(0, dates.length - 20); h < dates.length; h++) {
    if (longStopPrice) stop.push({x: dates[h], y: longStopPrice});
    if (entryZone1) z1.push({x: dates[h], y: entryZone1});
    if (entryZone2) z2.push({x: dates[h], y: entryZone2});
  }

  function line(label, data, color, width, dash) {
    return {type: 'line', label: label, data: data, borderColor: color, borderWidth: width, borderDash: dash || [],
            fill: false, pointRadius: 0, yAxisID: 'y'};
  }
  function dot(label, data, bg, style, radius, axis, border) {
    return {type: 'scatter', label: label, data: data, backgroundColor: bg, borderColor: border || bg,
            borderWidth: border ? 2 : 1, pointStyle: style, radius: radius, yAxisID: axis || 'y'};
  }

  var chartConfig = {
    type: 'candlestick',
    data: {
      labels: dates,
      datasets: [
        {type: 'candlestick', label: '주가', data: candle, yAxisID: 'y',
         color: {up: '#26a69a', down: '#ef5350', unchanged: '#787b86'}, barPercentage: 0.35, categoryPercentage: 0.45},
        {type: 'candlestick', label: '거래량 급증 캔들', data: surgeCandle, yAxisID: 'y',
         color: {up: '#26a69a', down: '#ef5350', unchanged: '#787b86'}, barPercentage: 0.35, categoryPercentage: 0.45,
         borderColor: {up: '#ffd54f', down: '#ffd54f', unchanged: '#ffd54f'}, borderWidth: 3},
        line('20일선', ma, '#f5a623', 1.5),
        line('1차 진입후보', z1, '#00bcd4', 1.8),
        line('2차 진입후보', z2, '#0091ea', 1.8, [4, 3]),
        line('장기손절가', stop, '#d50000', 2, [3, 3]),
        line(lResG ? '장기추세저항' : '장기채널상단', lRes, '#ff5252', 1.3, [6, 4]),
        line(sResG ? '단기추세저항' : '단기채널상단', sRes, '#ffb74d', 1.3, [6, 4]),
        line(sSupG ? '단기추세지지' : '단기채널하단', sSup, '#81c784', 1.3, [6, 4]),
        line(lSupG ? '장기추세지지' : '장기채널하단', lSup, '#26a69a', 1.3, [6, 4]),
        dot('매수 타점', buy, '#00e676', 'triangle', 8),
        dot('매도 타점', sell, '#ff5252', 'rectRot', 8),
        dot('저점매수', clover, '#64dd17', 'circle', 8),
        {type: 'bar', label: 'MACD', data: macdBar, backgroundColor: macdColors, yAxisID: 'y-macd', barPercentage: 0.35, categoryPercentage: 0.45},
        {type: 'line', label: 'MACD Line', data: macdLine, borderColor: '#f5a623', borderWidth: 1.2, fill: false, pointRadius: 0, tension: 0.2, yAxisID: 'y-macd'},
        {type: 'bar', label: '거래량', data: vol, backgroundColor: volColors, yAxisID: 'y-volume', barPercentage: 0.35, categoryPercentage: 0.45}
      ]
    },
    options: {
      plugins: {
        legend: {display: false},
        datalabels: {display: false},
        title: {display: true, text: ticker + ' AI 최근 ' + dates.length + '일 타점 차트', color: '#d1d4dc', font: {size: 16}}
      },
      scales: {
        x: {type: 'category', grid: {color: '#2b2b43'}, ticks: {color: '#787b86', maxTicksLimit: 12}},
        y: {type: 'linear', position: 'right', grid: {color: '#2b2b43'}, ticks: {color: '#787b86'}, min: priceAxisMin, max: priceAxisMax},
        'y-volume': {type: 'linear', position: 'left', display: false, min: 0, max: volMax},
        'y-macd': {type: 'linear', position: 'left', display: false, min: macdAxisMin, max: macdAxisMax}
      }
    }
  };

  var response = _UF('https://quickchart.io/chart', {
    method: 'post',
    contentType: 'application/json',
    payload: JSON.stringify({version: '3', chart: chartConfig, width: 800, height: 500, backgroundColor: '#131722'}),
    muteHttpExceptions: true
  });
  if (response.getResponseCode() !== 200) return null;
  return Utilities.base64Encode(response.getBlob().getBytes());
}

// 편집기에서 바로 테스트: 로그에 분석 텍스트와 "이미지: 생성됨"이 나오면 성공
function testAnalyze() {
  var r = analyzeStock("SNDK", false);
  Logger.log(r.ok ? r.text + "\n\n이미지: " + (r.image ? "생성됨(" + r.image.length + "자)" : "실패") : r.msg);
}

// 듀레이션 5 이상 채권 ETF의 금리 상승 위험 신호 (금리 자체는 못 가져와서 가격으로 대신 봄). 넘어선 날 한 번만.
function _bondLongDur(ticker) {
  var t = String(ticker || "").toUpperCase(), code = t.replace(/\.KS$/, "");
  if (/\.KS$/.test(t) && typeof KR_ETFS !== "undefined") {
    for (var i = 0; i < KR_ETFS.length; i++) if (KR_ETFS[i][0] === code && /채권|안전/.test(KR_ETFS[i][2])) {
      var nm = KR_ETFS[i][1];
      if (/국고채10년/.test(nm)) return 8.5;
      if (/30년|53-09|스트립/.test(nm)) return 20;
      if (/중장기국/.test(nm)) return 6;
      if (/종합채권/.test(nm)) return 5;
      return 0;
    }
    return 0;
  }
  return (typeof _US_BOND_DUR !== "undefined" && _US_BOND_DUR[t] >= 5) ? _US_BOND_DUR[t] : 0;
}
function bondRiskAlerts(symbol, dData) {
  var out = [];
  try {
    if (!_bondLongDur(symbol)) return out;
    var c = dData.closes, l = dData.lows, n = c.length; if (n < 70) return out;
    var lo = function (e) { var m = Infinity; for (var j = e - 55; j < e; j++) if (l[j] < m) m = l[j]; return m; };
    if (c[n - 1] < lo(n - 1) && c[n - 2] >= lo(n - 2)) out.push("🔴 채권 ETF 매도 신호: 55일 저가 이탈 (금리가 오르는 중일 수 있어요)");
    var hi = function (e) { var m = 0; for (var j = e - 59; j <= e; j++) if (c[j] > m) m = c[j]; return m; };
    var d1 = c[n - 1] / hi(n - 1) - 1, d0 = c[n - 2] / hi(n - 2) - 1;
    if (d1 <= -0.03 && d0 > -0.03) out.push("⚠️ 금리 상승 경고: 최근 고점 대비 " + (d1 * 100).toFixed(1) + "% 하락");
  } catch (e) {}
  return out;
}
