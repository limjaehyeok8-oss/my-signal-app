// ==========================================================
// Picks.gs — "오늘 신호 뜬 종목" (후보 종목들을 매일 훑어서 신호가 막 뜬 것만 골라줌)
//  - 매일 아침 자동 실행(setupPicksTrigger 한 번 실행) → "picks" 시트에 결과 저장
//  - 앱은 저장된 결과만 읽어가요 (getPicks)
//  - 최근 3거래일 안에 뜬 신호를 모아요
//  - 점수(참고용): ☘️ 저점매수 강 +3 / 약 +1, 일반 매수 신호 +2, 주봉 양봉 +1,
//                  거래량 급증+상승 +1, 횡보장 -2, 주봉 음봉 -1
// 후보 종목은 아래 PICK_UNIVERSE 에서 추가/삭제하세요. (등록된 사람들의 보유 종목도 함께 훑어요)
// ==========================================================
var PICK_GROUPS = {
  // 🌟 내년 유망 섹터 탭용 (2026-12): 후보를 전부 넣고, 추천 탭의 걸러내는 방식(상승추세·잡주 아님 등)을 앱에서 그대로 적용. 반도체(NVDA·TER)와 CYBR은 뺌
  "💻 소프트웨어·클라우드": ["ORCL","CRM","ADBE","GOOGL","AMZN","SNOW","DDOG","MDB","PATH","QLYS","FIVN","DOCN","TDC","BB","CXM","SOUN","INOD"],
  "🤖 로봇·자동화": ["ISRG","ROK","SYM","VPG","OUST","AEVA","SERV","PDYN","RR","EMR","TER","CGNX","KE","SSII","BOSC","MCRP","KSCP","EXYN","NAUT","TSLA","ZBRA","AZTA","NOVT","HSAI","MBLY","AMBA","LAZR","PRCT","GMED","AUR","PONY","WRD","TKR","RRX","PH","ALNT","MOG-A","AME","DE","AVAV","KTOS","ONDS","UMAC","TRMB","IPGP","MKSI","NDSN","TNC","XPEV","FANUY","ABBNY","SMCAY"],
  "🔒 보안": ["CHKP","S","VRNS","GEN","TENB","RPD","OSPN","CSCO","MSI","PANW","FTNT","REZI","CRWD","BCO","ADT","ALLE","ZS","FFIV","OKTA","NET","VYX","OSIS","VRSN","RBRK","SAIL","ALRM","YOU","NTCT","NTSK","TLS"],
  "🎮 게임": ["APP","EA","TTWO","RBLX","U","PLTK","SKLZ","MYPS","SONY","AEXE","DDI","FBGL","GRVY","GDEV","INSE","GMGI","MSGM","SNAL","PLTK","DARK","LOT"],
  "🎨 AI 창작·광고 플랫폼": ["META","PLTR","SHOP","RDDT","PINS","ZETA","TEM","DUOL","RXRX","SNAP","MTCH","TTD","SPOT","AXON","APP","RBLX","U","TTWO","MGNI","PUBM","DSP","PERI","DV","CRTO","TBLA","ROKU","NFLX"],
  "⚡ 레버리지·인버스": ["SOXL","SOXS","TQQQ","SQQQ","UPRO","SPXL","SPXS","TECL","TECS","FNGU","FNGD","LABU","TNA","TZA","FAS","FAZ","UDOW","YINN","YANG","UVXY","SVXY"],
  "📊 지수·배당 ETF": ["SPY","QQQ","DIA","IWM","VTI","VOO","VUG","VTV","SCHD","JEPI","JEPQ","QYLD","MTUM","QUAL","SPLG","EEM","EFA","KWEB","FXI"],
  "🧩 섹터·테마 ETF": ["SOXX","SMH","XLK","XLF","XLE","XLV","XLY","XLI","XLP","XLU","XLB","XLRE","XLC","ARKK","ARKG","ARKW","XBI","IBB","TAN","ICLN","URA","LIT","COPX","XOP","OIH","KRE","XHB","ITB","JETS","HACK","CIBR","BOTZ","ROBO","SKYY","CLOU","DRIV","IGV","SOXQ","PSI","VNQ"],
  "🪙 금·채권·원자재": ["GLD","SLV","TLT","IEF","HYG","USO","UNG","GDX","GDXJ","SIL"],
  "₿ 크립토 관련": ["BITO","IBIT","FBTC","ETHA","COIN","MSTR","HOOD"],
  "🎨 AI 활용 기업": ["META","APP","SHOP","RDDT","RBLX","U","PLTR","PINS","DUOL","TTD","SPOT","ZETA","ROKU","ADBE","AXON","FIG","WIX","FVRR","UPWK","SOUN","AI","TEM","SNAP","TTWO","GDDY","MTCH","PATH","RXRX","NET","DDOG","SNOW","CRWD","CRM","NOW","INTU","NFLX","TWLO","MNDY","DASH","HUBS","TEAM","WDAY","ZS","PANW","GTLB","UBER"],
  "🚀 성장주(대형 기술)": ["AAPL","MSFT","GOOGL","GOOG","AMZN","META","TSLA","NFLX","ORCL","CRM","ADBE","NOW","INTU","UBER","ABNB","BKNG","DASH","SHOP","SPOT","TTD","APP","AXON","RBLX","MELI","SE"],
  "🔌 반도체": ["NVDA","AVGO","AMD","INTC","QCOM","MU","TSM","ASML","ARM","TXN","AMAT","LRCX","KLAC","ADI","MRVL","NXPI","ON","MCHP","SNPS","CDNS","SMCI","WDC","STX","SNDK","MPWR","TER","SWKS","QRVO","GFS","COHR","LITE","CIEN","ANET"],
  "🧪 신기술·보안(양자·우주·AI개발)": ["PANW","CRWD","FTNT","ZS","NET","DDOG","MDB","SNOW","PLTR","TEAM","WDAY","ADSK","DELL","HPQ","HPE","IBM","CSCO","ACN","SQ","XYZ","PYPL","LYFT","EXPE","U","DOCU","ZM","OKTA","TWLO","PATH","AI","SOUN","BBAI","IONQ","RGTI","QBTS","QUBT","RKLB","ASTS","LUNR","JOBY","ACHR","TEM"],
  "🏦 금융": ["JPM","BAC","WFC","C","GS","MS","SCHW","BLK","AXP","V","MA","COF","BRK-B","SOFI","AFRM","UPST","NU","LC","IBKR","SPGI","MCO","CME","ICE","TFC","USB","PNC"],
  "🛡️ 경기방어주(필수소비·헬스·통신)": ["LLY","UNH","JNJ","PFE","MRK","ABBV","AMGN","GILD","BMY","TMO","DHR","ISRG","MDT","SYK","BSX","VRTX","REGN","MRNA","NVO","CVS","HIMS","CRSP","BEAM","NTLA","COST","WMT","KO","PEP","PG","PM","MO","T","VZ","TMUS","CMCSA","DIS","MCD"],
  "🔥 경기민감주(소비·산업·여행)": ["HD","LOW","TGT","NKE","LULU","SBUX","CMG","BA","CAT","DE","GE","HON","LMT","RTX","NOC","GD","UPS","FDX","UNP","CSX","F","GM","RIVN","LCID","NIO","XPEV","LI","BYD","BABA","PDD","JD","BIDU","CVNA","CELH","ELF","ONON","DECK","CROX","RCL","CCL","NCLH","DAL","UAL","AAL","LUV"],
  "🛢️ 에너지·소재·전력": ["XOM","CVX","COP","OXY","SLB","HAL","EOG","MPC","VLO","FCX","SCCO","TECK","HBM","COPX","CPER","NEM","ALB","MP","CCJ","UEC","LEU","OKLO","SMR","NNE","VST","CEG","TLN","NRG","ENPH","FSLR","SEDG","RUN","PLUG","BE","NEE","DUK","SO"],
  "🧬 중소형·테마주": ["AXTI","IREN","PL","CIFR","WULF","CORZ","APLD","MARA","RIOT","CLSK","HUT","BTBT","NBIS","CRWV","VRT","ALAB","CRDO","RMBS","AAOI","POET","LASR","NVTS","WOLF","INDI","ACLS","ONTO","AEHR","CAMT","ICHR","FORM","SPCE","RDW","BKSY","SATS","KTOS","AVAV","RCAT","ONDS","QS","EOSE","ENVX","FLNC","UAMY","USAR","CRML","RDDT","DUOL","DAVE","MQ","LMND","OPEN","TMDX","SERV","PRCH","AEVA","OUST","LAZR","MVIS","BTDR","SOUN","VERI","GRRR","SMMT","RXRX","TEM","ABCL","CDNA","NTRA","TWST","PACB","ILMN","BE","BLDP","ARRY","SHLS","NXT","STEM","GEV","OKLO"],
  "🏢 S&P500 대형주(기타)": ["ADP","AMT","APD","AON","AZO","BDX","BIIB","BK","CB","CI","CL","CMI","CNC","CSGP","CTAS","D","DG","DLTR","DXCM","ECL","EL","ELV","EMR","EQIX","ETN","EW","EXC","FIS","GIS","GPN","HCA","HLT","HUM","IDXX","IQV","IR","ITW","KDP","KHC","KMB","KMI","LIN","MAR","MCK","MDLZ","MET","MMC","MMM","MNST","MSCI","NSC","ORLY","OTIS","PAYX","PCAR","PGR","PH","PLD","PRU","PSA","PSX","ROST","SHW","SPG","SRE","STZ","SYY","TJX","TRV","TT","WELL","WM","WMB","YUM","ZTS","ALL","AIG","AEP","AJG","APH","CARR","CDW","CHTR","CPRT","CTSH","DHI","EA","EBAY","EXR","FAST","GLW","GWW","HSY","HWM","KR","LEN","LHX","LVS","MGM","NDAQ","NUE","ODFL","OKE","PCG","PEG","PHM","PWR","RSG","STT","TDG","TEL","TSCO","TTWO","URI","VMC","MLM","WAB","WBD","XEL","ZBH","DOW","LYB","CF","MOS","ADM","CAG","HRL","TSN","MKC","CLX","CHD","ULTA","BBY","DRI","ROK","DOV","FTV","HUBB","JCI","SNA","SWK","TXT","VRSK","WAT","MTD","A","PODD","ALGN","RMD","STE","COO","HOLX","BAX","GEHC","LH","DGX","MOH","VTRS","FICO","VEEV","HUBS","TYL","ROP","GDDY","ENTG","PAYC","PTC","FSLR","CPAY","TPL","DKNG","LYV","WSM","RL","TPR","DPZ","ARES","KKR","BX","APO","TROW","NTRS","CBOE","MKTX","RJF","FITB","HBAN","RF","KEY","CFG","MTB","ZION"],
  "🌍 해외·채권·스타일 ETF": ["EWJ","EWY","EWZ","EWT","INDA","VWO","VEA","VXUS","BND","AGG","LQD","SHY","TIP","SCHG","SCHX","IJR","IJH","MDY","RSP","VGT","VHT","VFH","VDE","VIS","VAW","VCR","VDC","VPU","VOX","SPYG","SPYV","IWF","IWD","DGRO","VIG","NOBL","SPHD","USMV","COWZ","ARKX","ARKQ","BKLN","EMB","MUB","IBND","PFF","DBC","DBA","CPER","PPLT","PALL","UUP","FXE","FXY"]
};
var PICK_NEXT_SECS = {"💻 소프트웨어·클라우드": 1, "🤖 로봇·자동화": 1, "🔒 보안": 1, "🎮 게임": 1, "🎨 AI 창작·광고 플랫폼": 1};
var PICK_UNIVERSE = [], PICK_GROUP_OF = {};
Object.keys(PICK_GROUPS).forEach(function (g) {
  PICK_GROUPS[g].forEach(function (s) { if (!PICK_GROUP_OF[s]) { PICK_GROUP_OF[s] = g; PICK_UNIVERSE.push(s); } });
});
// 잡주 표시: 주가 $5 미만이거나 최근 20일 하루 평균 거래대금이 약 $15M 미만 (한국 종목 제외)
function _pickJunk(sym, d) {
  try {
    if (/\.(KS|KQ)$/i.test(sym)) return 0;
    var n = d.closes.length, px = d.closes[n - 1];
    if (px < 5) return 1;
    var sum = 0, k = 0;
    for (var i = Math.max(0, n - 20); i < n; i++) { sum += d.volumes[i]; k++; }
    return k && sum > 0 && sum / k * px < 15e6 ? 1 : 0;
  } catch (e) { return 0; }
}
// 잡주인데 계속 빠지는 종목(3개월 -15% 이하 또는 1년 고점 대비 -40% 이하)은 추천에서 아예 뺌
function _pickJunkFalling(sym, d) {
  try {
    if (!_pickJunk(sym, d)) return false;
    var n = d.closes.length, px = d.closes[n - 1], hi = 0;
    for (var q = Math.max(0, n - 250); q < n; q++) if (d.highs[q] > hi) hi = d.highs[q];
    var m3 = n > 63 ? px / d.closes[n - 64] - 1 : 0;
    return m3 <= -0.15 || (hi > 0 && px / hi - 1 <= -0.40);
  } catch (e) { return false; }
}
// 장기 횡보·우상향 아님: 200일선(주봉 40주선)이 6개월 전보다 +3%도 못 올랐고, 1년 수익률도 +15% 미만이면 추천에서 뺌 (단, 1년 최고가 근처로 돌파했거나 200일선 +10% 위면 예외로 넣음)
// 추천 계산의 일봉은 1년치(약 250봉)뿐이라, 주봉 5년치로 판단해요. (일봉이 330봉 이상이면 일봉으로)
function _pickFlat(d, w) {
  try {
    var c = d.closes, n = c.length, slope, yr, ma200, px = c[n - 1], hi = 0, q;
    if (n >= 330) {
      var ma = function (end) { var s = 0; for (var i = end - 199; i <= end; i++) s += c[i]; return s / 200; };
      slope = ma(n - 1) / ma(n - 121) - 1; yr = px / c[n - 251] - 1; ma200 = ma(n - 1);
    } else if (w && w.closes && w.closes.length >= 80 && n >= 200) {
      var wc = w.closes, m = wc.length, mw = function (end) { var s = 0; for (var i = end - 39; i <= end; i++) s += wc[i]; return s / 40; };
      slope = mw(m - 1) / mw(m - 27) - 1; yr = wc[m - 1] / wc[m - 53] - 1;
      var s2 = 0; for (var k = n - 200; k < n; k++) s2 += c[k]; ma200 = s2 / 200;
    } else return false;
    if (!(slope < 0.03 && yr < 0.15)) return false;
    for (q = Math.max(0, n - 250); q < n; q++) if (d.highs[q] > hi) hi = d.highs[q];
    return !(px >= hi * 0.98 || px >= ma200 * 1.10);       // 돌파 예외
  } catch (e) { return false; }
}
var PICKS_SHEET = "picks";

function getPicksSheet() {
  var ss = getSheet().getParent();
  var sh = ss.getSheetByName(PICKS_SHEET);
  if (!sh) { sh = ss.insertSheet(PICKS_SHEET); sh.getRange(1, 1, 1, 2).setValues([["updated", "json"]]); }
  return sh;
}

// 이번 하락장(1년 고점 이후)에서 ☘️ 저점매수가 몇 번째 떴는지 센다. 10거래일 안에 붙어서 뜬 건 한 번으로 묶는다.
function cloverCycle(d, haD) {
  var n = d.closes.length, from = Math.max(0, n - 250), peak = from;
  for (var i = from; i < n; i++) if (d.closes[i] > d.closes[peak]) peak = i;
  var dd = (1 - d.closes[n - 1] / d.closes[peak]) * 100;            // 고점 대비 하락률(%)
  var len = n - peak;
  if (len < 5) return {n: 0, dd: dd, lastAge: 999};
  var mk = getCloverMarkersInView(d, haD, peak, len), eps = [], lastIdx = -99;
  for (var j = 0; j < len; j++) {
    if (!mk[j]) continue;
    if (j - lastIdx >= 10 || !eps.length) eps.push(j);               // 새 묶음의 시작
    lastIdx = j;
  }
  var lastEp = eps.length ? eps[eps.length - 1] : -1;
  // lastIdx 는 마지막 마커 위치 (묶음 끝) — 며칠 전인지는 그걸로 계산
  return {n: eps.length, dd: dd, lastAge: eps.length ? (len - 1 - lastIdx) : 999};
}


// "지금 사도 되나요?" 배지 점수 (앱 safeBadge와 같은 5조건). 이미 받은 일봉으로만 계산해서 구글 호출을 늘리지 않아요(시장 상태는 6시간 저장값).
var _PB_MK = {};
function _pickBadge(symbol, d) {
  try {
    var c = d.closes, n = c.length, i = n - 1; if (n < 70) return null;
    var kr = /\.(KS|KQ)$/.test(symbol), tz = kr ? "Asia/Seoul" : "America/New_York", ms = kr ? "069500.KS" : "SPY";
    if (_PB_MK[ms] === undefined) { try { _PB_MK[ms] = _mktRegime(ms, tz); } catch (e) { _PB_MK[ms] = null; } }
    var mk = _PB_MK[ms], j, s = 0;
    var avg = function (e, len) { if (e - len + 1 < 0) return null; var t = 0; for (var k = e - len + 1; k <= e; k++) t += c[k]; return t / len; };
    var m200 = avg(i, 200), m200o = i >= 220 ? avg(i - 20, 200) : null, m20 = avg(i, 20);
    var hi = 0; for (j = Math.max(0, i - 249); j <= i; j++) if (c[j] > hi) hi = c[j];
    var up = 0, dn = 0, rsi = 50;
    for (j = 0; j < n; j++) { var df = j ? c[j] - c[j - 1] : 0, u = df > 0 ? df : 0, w = df < 0 ? -df : 0; up = up * 13 / 14 + u / 14; dn = dn * 13 / 14 + w / 14; rsi = 100 - 100 / (1 + up / (dn + 1e-12)); }
    var a = m200 == null ? null : c[i] > m200, b = (m200 == null || m200o == null) ? null : m200 > m200o;
    var dd = c[i] / hi - 1 >= -0.10, e2 = m20 != null && c[i] / m20 - 1 <= 0.08 && rsi < 70;
    var m = (mk && mk.f && mk.f.length) ? mk.f.charAt(mk.f.length - 1) === "1" : null;
    var cs = [a, b, dd, m], bad = 0, kn = 0, q;
    for (q = 0; q < 4; q++) { if (cs[q] !== null) kn++; if (cs[q] === false) bad++; }
    return {g: kn - bad, n: kn};
  } catch (e) { return null; }
}

// 한 종목 분석 → 점수/이유 (신호가 없으면 null)
function pickOne(symbol, d, w) {
  if (!d || d.closes.length < 120 || !w || w.closes.length < 20) return null;
  var len = d.closes.length;
  var price = d.closes[len - 1];
  if (price < 3) return null;                                   // 초저가주 제외
  var haD = calculateHeikinAshi_GAS(d), haW = calculateHeikinAshi_GAS(w);

  var st = getSignalState(d, haD);
  var buyToday = !!(st && st.type === "buy" && st.days <= 3);
  var ctx = getSignalContext(d, w, haD, haW, symbol);

  // 오늘 저점매수(클로버) 여부: Signal.gs 와 같은 기준
  var cloverToday = false, cloverAge = 0;
  try {
    var cl = getCloverMarkersInView(d, haD, len - 3, 3);      // 오늘 포함 최근 3거래일
    for (var ci = 2; ci >= 0; ci--) { if (cl[ci]) { cloverToday = true; cloverAge = 2 - ci; break; } }
  } catch (e) { cloverToday = false; }
  var cc = null;
  try { cc = cloverCycle(d, haD); } catch (e) { cc = null; }
  // 하락장(고점 대비 15%↓)에서 ☘️가 2번 이상 떴고, 마지막이 10거래일 안이면 후보
  var cloverRepeat = !!(cc && cc.dd >= 15 && cc.n >= 2 && cc.lastAge <= 10);
  if (!buyToday && !cloverToday && !cloverRepeat) return null;

  var score = 0, why = [], tag = [];
  if (cloverRepeat) {
    var cAge = cc.lastAge === 0 ? "오늘" : cc.lastAge + "일 전";
    if (cc.n >= 3) {
      score += 3; tag.push("☘️ " + cc.n + "번째 저점매수 · 장기 저점 후보");
      why.push("고점 대비 " + cc.dd.toFixed(0) + "% 내려온 하락장에서 ☘️가 " + cc.n + "번째 (마지막 " + cAge + ") — 보통 3번째쯤이 큰 저점이었어요");
    } else {
      score += 1; tag.push("☘️ " + cc.n + "번째 저점매수");
      why.push("고점 대비 " + cc.dd.toFixed(0) + "% 내려온 하락장에서 ☘️가 " + cc.n + "번째 (마지막 " + cAge + ") — 한 번 더 나올 수도 있어요");
    }
  }
  if (cloverToday) {
    var cAgeTxt = cloverAge === 0 ? "오늘" : cloverAge + "일 전";
    if (ctx.clover.strong) { score += 3; tag.push("☘️ 저점매수(강) " + cAgeTxt); why.push("많이 떨어진 뒤 반등 시작, 확인 조건을 모두 통과"); }
    else { score += 1; tag.push("☘️ 저점매수(약) " + cAgeTxt); why.push("반등 시작했지만 주의: " + ctx.clover.reasons.join(", ")); }
  }
  if (buyToday) {
    score += 2; tag.push("🟢 매수 신호 " + (st.days === 0 ? "오늘" : st.days + "일 전"));
    why.push(st.days === 0 ? "오늘 일반 매수 신호가 떴어요" : st.days + "일 전에 일반 매수 신호가 떴어요");
  }

  var hw = haW.closes.length - 1;
  var weeklyGreen = haW.closes[hw] > haW.opens[hw];
  if (weeklyGreen) { score += 1; why.push("주봉도 양봉(큰 흐름 상승)"); } else { score -= 1; why.push("주봉은 아직 음봉"); }

  // 거래량 급증 + 상승
  var vs = d.volumes.slice(len - 21, len - 1), avgV = 0;
  vs.forEach(function (v) { avgV += v; });
  avgV = vs.length ? avgV / vs.length : 0;
  var volRatio = avgV > 0 ? d.volumes[len - 1] / avgV : 0;
  var up = d.closes[len - 1] > d.closes[len - 2];
  if (volRatio >= 2 && up) { score += 1; why.push("거래량 평소의 " + volRatio.toFixed(1) + "배 + 상승"); }

  if (ctx.sideways) { score -= 2; why.push("⚠️ 횡보장이라 신호가 자주 틀려요"); }

  var ch = (price / d.closes[len - 2] - 1) * 100;
  // 손익비: (가까운 목표 = 최근 60거래일 고점까지 남은 폭) ÷ (손절 폭 = 최근 10거래일 최저가까지)
  // 손절 폭은 하루 평균 변동폭보다 작게 잡지 않고, 종목 성격별 한도(8·12·20%)를 넘기지 않아요.
  var hi60 = 0, lo10 = price;
  for (var hi = Math.max(0, len - 60); hi < len; hi++) { if (d.highs[hi] > hi60) hi60 = d.highs[hi]; }
  for (var lo = Math.max(0, len - 10); lo < len; lo++) { if (d.lows[lo] < lo10) lo10 = d.lows[lo]; }
  var upPct = hi60 > price ? (hi60 / price - 1) * 100 : 0;
  var spPct = Math.min(Math.max((1 - lo10 / price) * 100, ctx.atrPct || 1), ctx.cls.stopPct || 12);
  spPct = Number(spPct.toFixed(1));
  var rr = spPct > 0 ? Number((upPct / spPct).toFixed(1)) : 0;
  if (_pickJunkFalling(symbol, d) || _pickFlat(d, w)) return null;
  var pbd = _pickBadge(symbol, d), hx = null;
  if (w.closes.length >= 40) { var wl = w.closes.length, s40 = 0; for (var k40 = wl - 40; k40 < wl; k40++) s40 += w.closes[k40]; hx = Math.round((w.closes[wl - 1] / (s40 / 40) - 1) * 100); }   // 40주선 대비 % (앱 주봉 화면과 같은 기준)
  return {s: symbol, hx: hx, bg: pbd ? pbd.g : null, bn: pbd ? pbd.n : null, up: Math.round(upPct), sp: spPct, rr: rr, p: Number(price.toFixed(2)), ch: Number(ch.toFixed(1)), w1: len > 6 ? Number(((price / d.closes[len - 6] - 1) * 100).toFixed(1)) : null, m1: len > 22 ? Number(((price / d.closes[len - 22] - 1) * 100).toFixed(1)) : null, m6: len > 127 ? Math.round((price / d.closes[len - 127] - 1) * 100) : null, jk: _pickJunk(symbol, d), tr: _trPW(d, w), bw: _boxW(d), mb: _mbW(w), hl: _hlW(w), r14: (function () { var r = calculateWilderRSI(d.closes, 14); return r.length ? Number(r[r.length - 1].toFixed(1)) : null; })(), d52: (function () { var hi = 0, n0 = d.highs.length; for (var q = Math.max(0, n0 - 250); q < n0; q++) if (d.highs[q] > hi) hi = d.highs[q]; return hi > 0 ? Math.round((1 - price / hi) * 100) : 0; })(), sc: score, tag: tag, why: why, cls: ctx.cls.name, g: PICK_GROUP_OF[symbol] || "🧑 내 보유·기타",
          lt: cloverRepeat ? 1 : 0, cn: cc ? cc.n : 0, dd: cc ? Math.round(cc.dd) : 0};
}

// 분석 화면의 'AI 지표 스코어보드 종합 점수'를 추천 훑기용으로 가볍게 계산 (analyzeStock 과 같은 지표·같은 getAiVerdict2). 일봉 1년·주봉 5년 데이터 기준이라 분석 화면과 1~2점 다를 수 있어요
function _aiScoreQuick(d, w, haD, haW) {
  var len = d.closes.length, cp = d.closes[len - 1];
  var ma20 = calculateMA(d.closes, 20);
  var rsi9 = calculateWilderRSI(d.closes, 9), stoch = calculateStochasticRSI(rsi9, 14);
  var currRsi9 = rsi9[rsi9.length - 1], currStoch = stoch[stoch.length - 1], prevStoch = stoch[stoch.length - 2];
  var currRsiW = calculateWilderRSI(w.closes, 14).pop() || 0, bbUpper = calculateBollingerUpper(d.closes, 20, 2);
  var mac = calculateMACDOscillator(d.closes), ml = mac.length, currMacd = mac[ml - 1], prevMacd = mac[ml - 2], prev2Macd = mac[ml - 3];
  var hLenD = haD.closes.length, hLenW = haW.closes.length;
  var div = detectDivergenceFinal(d, rsi9);
  var isVolExhausted = d.volumes[len - 1] < (d.volumes[div.pivotIndex || len - 10] * 0.95);
  var isHooked = false;
  if (div.msg.indexOf("상승") !== -1 && prevStoch <= 35 && currStoch > prevStoch) isHooked = true;
  else if (div.msg.indexOf("하락") !== -1 && prevStoch >= 65 && currStoch < prevStoch) isHooked = true;
  var shortStop = null, longStop = null, i;
  for (i = hLenD - 1; i >= 1; i--) { if (haD.closes[i] > haD.opens[i] && haD.closes[i - 1] <= haD.opens[i - 1]) { shortStop = haD.lows[i]; break; } }
  if (!shortStop) shortStop = Math.min.apply(null, d.lows.slice(-10));
  for (i = hLenW - 1; i >= 1; i--) { if (haW.closes[i] > haW.opens[i] && haW.closes[i - 1] <= haW.opens[i - 1]) { longStop = haW.lows[i]; break; } }
  if (!longStop) longStop = Math.min.apply(null, d.lows.slice(-40));
  var hp = checkHighpointSellSignal(w, haD);
  var bullD = haD.closes[hLenD - 1] > haD.opens[hLenD - 1];
  var vma = calculateMA(d.volumes.slice(0, len - 1), 20), vr = vma > 0 ? d.volumes[len - 1] / vma : 0;
  var v = getAiVerdict2(cp, ma20, currRsi9, currRsiW, div.msg, isHooked, isVolExhausted, haD, haW, shortStop, longStop, currMacd, prevMacd, prev2Macd, currStoch, prevStoch, bbUpper, hp, vma > 0 && vr >= 1.5, bullD);
  var wk = 0; for (i = hLenW - 1; i >= 0; i--) { if (haW.closes[i] > haW.opens[i]) wk++; else break; }
  return {score: v.score, wk: wk, vr: vr};
}

// 야후 스크리너로 업종별 소형·중형주를 자동 추가 (🌟 내년 유망 섹터용). 하루 한 번만 받아서 저장하고, 실패하면 기존 목록만 씀
var PICK_AUTO = [
  ["🔒 보안", ["Security & Protection Services"], 60],
  ["💻 소프트웨어·클라우드", ["Software - Infrastructure", "Software - Application"], 100],
  ["🎮 게임", ["Electronic Gaming & Multimedia"], 20]
];
function _pickAutoFetch() {
  var a = _yhAuth(false); if (!a) return null;
  var out = {};
  PICK_AUTO.forEach(function (g) {
    var body = {size: 250, offset: 0, sortField: "intradaymarketcap", sortType: "DESC", quoteType: "EQUITY", userId: "", userIdType: "guid",
      query: {operator: "AND", operands: [
        {operator: "OR", operands: g[1].map(function (n) { return {operator: "EQ", operands: ["industry", n]}; })},
        {operator: "EQ", operands: ["region", "us"]},
        {operator: "OR", operands: [{operator: "EQ", operands: ["exchange", "NMS"]}, {operator: "EQ", operands: ["exchange", "NYQ"]}, {operator: "EQ", operands: ["exchange", "NGM"]}]},
        {operator: "BTWN", operands: ["intradaymarketcap", 3e8, 3e10]}]}};
    try {
      var r = _UF("https://query1.finance.yahoo.com/v1/finance/screener?crumb=" + encodeURIComponent(a.crumb) + "&lang=en-US&region=US&formatted=false",
        {method: "post", contentType: "application/json", payload: JSON.stringify(body), muteHttpExceptions: true, headers: {"User-Agent": a.ua, "Cookie": a.cookie}});
      if (r.getResponseCode() !== 200) return;
      var q = JSON.parse(r.getContentText()).finance.result[0].quotes || [];
      out[g[0]] = q.map(function (x) { return String(x.symbol || "").toUpperCase(); }).filter(function (x) { return /^[A-Z]{1,5}$/.test(x); });
    } catch (e) {}
  });
  return Object.keys(out).length ? out : null;
}
function _pickAutoFill() {
  var cache = CacheService.getScriptCache(), props = PropertiesService.getScriptProperties(), m = null;
  try { var hit = cache.get("pick_auto_v1"); if (hit) m = JSON.parse(hit); } catch (e) {}
  if (!m) { try { var pr = props.getProperty("pick_auto_v1"); if (pr) { var o = JSON.parse(pr); if (o.d === _FD(new Date(), "Asia/Seoul", "yyyyMMdd")) m = o.m; } } catch (e) {} }
  if (!m) {
    m = _pickAutoFetch();
    if (m) { try { var js = JSON.stringify(m); cache.put("pick_auto_v1", js, 21600); props.setProperty("pick_auto_v1", JSON.stringify({d: _FD(new Date(), "Asia/Seoul", "yyyyMMdd"), m: m})); } catch (e) {} }
  }
  if (!m) { try { var old = props.getProperty("pick_auto_v1"); if (old) m = JSON.parse(old).m; } catch (e) {} }   // 오늘 못 받으면 마지막으로 받은 목록
  if (!m) return;
  PICK_AUTO.forEach(function (g) {
    var add = 0;
    (m[g[0]] || []).forEach(function (s) {
      if (add >= g[2] || PICK_GROUP_OF[s]) return;
      PICK_GROUP_OF[s] = g[0]; PICK_UNIVERSE.push(s); PICK_GROUPS[g[0]].push(s); add++;
    });
  });
}
function testPickAuto() { var m = _pickAutoFetch(); Logger.log(m ? Object.keys(m).map(function (k) { return k + " " + m[k].length + " " + m[k].slice(0, 15).join(","); }).join("\n") : "실패"); }

// 후보 + 등록된 사람들의 보유 종목 전체
function pickUniverse() {
  try { _pickAutoFill(); } catch (e) {}
  var set = {}, list = [];
  PICK_UNIVERSE.forEach(function (s) { if (!set[s]) { set[s] = 1; list.push(s); } });
  try {
    var hs = getHoldingsSheet(), last = hs.getLastRow();
    if (last >= 2) hs.getRange(2, 2, last - 1, 1).getValues().forEach(function (r) {
      var s = String(r[0] || "").trim().toUpperCase();
      if (s && /^[A-Z0-9.\-]{1,10}$/.test(s) && !set[s]) { set[s] = 1; list.push(s); }
    });
  } catch (e) {}
  return list;
}

var PICK_PER_GROUP = 15;  // 분야마다 저장해두는 개수 (화면에서는 필터마다 분야별 5개씩 보여줘요)
function _topPerGroup(items, n) {
  var cnt = {}, out = [];
  items.forEach(function (x) {                                   // items 는 이미 점수 높은 순
    var g = x.g || "";
    cnt[g] = (cnt[g] || 0) + 1;
    if (cnt[g] <= n) out.push(x);
  });
  return out;
}

// 장기 저점 후보(☘️ 반복)는 따로 모으고, 나머지는 분야별로 자름
function _splitPicks(items) {
  var lt = items.filter(function (x) { return x.lt; });
  var rest = items.filter(function (x) { return !x.lt; });
  lt.sort(function (a, b) { return b.cn - a.cn || b.dd - a.dd; });
  return _topPerGroup(rest, PICK_PER_GROUP).concat(lt.slice(0, 40));
}

// 전체 훑기 (매일 자동 / 수동 실행 가능)
function refreshPicks() {
  try {                                                    // 정해진 시각 자동 계산: 새 장이 안 열렸으면 건너뜀
    var _sh0 = getPicksSheet(), _v0 = _sh0.getLastRow() >= 2 ? _sh0.getRange(2, 1).getValue() : "", _l0 = 0;
    if (_v0 instanceof Date) _l0 = _v0.getTime(); else if (/^\d{4}-\d\d-\d\d \d\d:\d\d/.test(String(_v0))) _l0 = new Date(String(_v0).slice(0, 10) + "T" + String(_v0).slice(11, 16) + ":00+09:00").getTime();
    if (_picksFresh(_l0)) { PropertiesService.getScriptProperties().deleteProperty("PICKS_RUN_AT"); return {skipped: true}; }
  } catch (e) {}
  var t0 = Date.now();
  var props = PropertiesService.getScriptProperties();
  props.setProperty("PICKS_RUN_AT", String(t0));                // 계산 중 표시
  if (typeof GH_RUN === "undefined") {                          // 💸 깃허브가 같은 코드로 이미 계산한 결과를 가져다 씀 (약 1,530건 → 1건). 깃허브에서 돌 때는 직접 계산
    var gh = null; try { gh = _picksFromGh(); } catch (e) {}
    if (gh) { _picksSaved(gh.out, gh.ai, gh.bbs, t0); return gh.out; }
    if (_picksWaitGh(t0)) return {waiting: true};               // 장 마감 뒤 4시간까지는 깃허브 결과를 기다리고, 그래도 없으면 아래에서 직접 계산
  }
  var universe = pickUniverse();
  var items = [], highs = [], bbs = [], ais = [], nexts = [], flips = [], bos = [], dps = [], scanned = 0, CH = 40;
  for (var i = 0; i < universe.length; i += CH) {
    if (Date.now() - t0 > 4.6 * 60 * 1000) break;               // 6분 제한 전에 멈춤 (뒤에 이탈 종목 추가 계산 시간을 남김)
    var chunk = universe.slice(i, i + CH);
    var reqs = [];
    chunk.forEach(function (s) {
      var base = "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(s);
      reqs.push({url: base + "?range=1y&interval=1d", muteHttpExceptions: true});
      reqs.push({url: base + "?range=5y&interval=1wk", muteHttpExceptions: true});
    });
    var resps;
    try { resps = _UFA(reqs); } catch (e) { continue; }
    chunk.forEach(function (s, k) {
      try {
        var a = resps[k * 2], b = resps[k * 2 + 1];
        if (a.getResponseCode() !== 200 || b.getResponseCode() !== 200) return;
        var d = processYahooData(JSON.parse(a.getContentText()));
        var w = processYahooData(JSON.parse(b.getContentText()));
        scanned++;
        try {                                                          // 📦 박스 돌파: 직전 60일 폭 25% 이내로 횡보하다 그 박스 위로 종가가 올라선 종목 (3일 이내, 종가가 200일선 위·아직 박스 위 유지). 전체 기간 백테스트(211종목): 박스 돌파 자체는 아무 날과 수익 차이 없음(20일 뒤 오른 비율 57% 대 57%). 정배열(종가>20>60>120일선) 표시를 붙임 al
          var bn = d.closes.length;
          if (bn >= 215 && d.closes[bn - 1] >= 3) {
            var b200 = 0, bz; for (bz = bn - 200; bz < bn; bz++) b200 += d.closes[bz]; b200 /= 200;
            for (var bag = 0; bag <= 4; bag++) {
              var be = bn - 1 - bag, bhi = -Infinity, blo = Infinity; for (bz = be - 60; bz < be; bz++) { bhi = Math.max(bhi, d.closes[bz]); blo = Math.min(blo, d.closes[bz]); }
              var brg = (bhi / blo - 1) * 100, bm20 = 0, bm60 = 0, bm120 = 0; for (bz = bn - 120; bz < bn; bz++) { bm120 += d.closes[bz]; if (bz >= bn - 60) bm60 += d.closes[bz]; if (bz >= bn - 20) bm20 += d.closes[bz]; } bm20 /= 20; bm60 /= 60; bm120 /= 120;
              if (brg <= 35 && d.closes[be] > bhi) {
                if (d.closes[bn - 1] >= bhi && d.closes[bn - 1] > b200 && !_pickJunk(s, d)) bos.push({s: s, g: PICK_GROUP_OF[s] || "기타", p: Number(d.closes[bn - 1].toFixed(2)), ch: Number(((d.closes[bn - 1] / d.closes[bn - 2] - 1) * 100).toFixed(1)), ag: bag, rg: Number(brg.toFixed(0)), m1: Number(((d.closes[bn - 1] / d.closes[bn - 22] - 1) * 100).toFixed(0)), nx: PICK_NEXT_SECS[PICK_GROUP_OF[s]] ? 1 : 0, al: (d.closes[bn - 1] > bm20 && bm20 > bm60 && bm60 > bm120) ? 1 : 0});
                break;
              }
            }
          }
        } catch (e) {}
        try {                                                          // 📉 바닥권: 1년 고점 대비 -40% 이하인데 종가가 200일선 위로 올라온 종목 (200일선 아래 장기 하락은 기존 규칙대로 제외). 기록: 120일 뒤 중앙 +19% (바닥권 전체 +15%), 20일 안 -10% 찍음 37%
          var dn = d.closes.length;
          if (dn >= 260 && d.closes[dn - 1] >= 5) {
            var dhi = -Infinity, dlo = Infinity, dz; for (dz = dn - 251; dz < dn; dz++) { dhi = Math.max(dhi, d.closes[dz]); dlo = Math.min(dlo, d.closes[dz]); }
            var ddp = (d.closes[dn - 1] / dhi - 1) * 100, d200 = 0; for (dz = dn - 200; dz < dn; dz++) d200 += d.closes[dz]; d200 /= 200;
            if (ddp <= -40 && d.closes[dn - 1] > d200 && !_pickJunk(s, d)) {
              var zhi = -Infinity, zlo = Infinity; for (dz = dn - 61; dz < dn - 1; dz++) { zhi = Math.max(zhi, d.closes[dz]); zlo = Math.min(zlo, d.closes[dz]); }
              dps.push({s: s, g: PICK_GROUP_OF[s] || "기타", p: Number(d.closes[dn - 1].toFixed(2)), ch: Number(((d.closes[dn - 1] / d.closes[dn - 2] - 1) * 100).toFixed(1)), dd: Number(ddp.toFixed(0)), up: Number(((d.closes[dn - 1] / dlo - 1) * 100).toFixed(0)), bx: (zhi / zlo - 1) * 100 <= 35 ? 1 : 0, m1: Number(((d.closes[dn - 1] / d.closes[dn - 22] - 1) * 100).toFixed(0)), nx: PICK_NEXT_SECS[PICK_GROUP_OF[s]] ? 1 : 0});
            }
          }
        } catch (e) {}
        try {                                                          // 🔄 주봉 하이킨아시 음봉 → 양봉 전환 (마감된 주봉 기준, 방금 바뀐 종목)
          var fn = w.closes.length, fts = w.timestamps;
          if (fts && fn > 30 && fts[fn - 1] * 1000 + 5 * 86400000 > Date.now()) fn--;          // 이번 주가 아직 안 끝났으면 뺌
          if (fn > 30) {
            var fha = calculateHeikinAshi_GAS({closes: w.closes.slice(0, fn), opens: w.opens.slice(0, fn), highs: w.highs.slice(0, fn), lows: w.lows.slice(0, fn)});
            if (fha.closes[fn - 1] > fha.opens[fn - 1] && fha.closes[fn - 2] <= fha.opens[fn - 2]) {
              var fdl = d.closes.length, fr = 0; for (var fq = fn - 2; fq >= 0 && fha.closes[fq] <= fha.opens[fq]; fq--) fr++;
              var fr0 = fn - 1 - fr - 1 + 1, flo = Infinity, plo = Infinity, plo52 = Infinity, fz;                // 음봉 구간 시작~전환 주의 최저가 vs 그 전 26주·52주 최저가 (저점을 깼는지)
              fr0 = fn - 1 - fr; for (fz = fr0; fz <= fn - 1; fz++) flo = Math.min(flo, w.lows[fz]);
              for (fz = Math.max(0, fr0 - 26); fz < fr0; fz++) plo = Math.min(plo, w.lows[fz]);
              for (fz = Math.max(0, fr0 - 52); fz < fr0; fz++) plo52 = Math.min(plo52, w.lows[fz]);
              var fdep = plo < Infinity ? flo / plo - 1 : 0, fbrk = (fdep <= -0.10 || (plo52 < Infinity && flo < plo52)) ? 1 : 0;
              var ftr = String(_trPW(d, w)).split("|");                                                    // 중기(50일선)·장기(200일선)가 하락 추세인 종목은 전환해도 뺌
              var f200 = 0; if (fdl >= 200) { for (fz = fdl - 200; fz < fdl; fz++) f200 += d.closes[fz]; f200 /= 200; }            // 200일선 아래면 제외
              if (fdl > 22 && d.closes[fdl - 1] >= 3 && ftr[1] !== "하락" && ftr[2] !== "하락" && f200 > 0 && d.closes[fdl - 1] > f200) flips.push({s: s, mb: _mbW(w), g: PICK_GROUP_OF[s] || "기타", p: Number(d.closes[fdl - 1].toFixed(2)), ch: Number(((d.closes[fdl - 1] / d.closes[fdl - 2] - 1) * 100).toFixed(1)),
                m1: Number(((d.closes[fdl - 1] / d.closes[fdl - 22] - 1) * 100).toFixed(0)), m3: fdl > 64 ? Number(((d.closes[fdl - 1] / d.closes[fdl - 64] - 1) * 100).toFixed(0)) : null,
                nx: PICK_NEXT_SECS[PICK_GROUP_OF[s]] ? 1 : 0, jk: _pickJunk(s, d) ? 1 : 0, rn: fr, bk: fbrk, dp: Number((fdep * 100).toFixed(0)), tr: _trPW(d, w), bw: _boxW(d), a200: 1});
            }
          }
        } catch (e) {}
        if (PICK_NEXT_SECS[PICK_GROUP_OF[s]]) try {                  // 🌟 내년 유망 섹터 후보: 점수·횡보 거름 없이 전부 간단 지표로 기록 (앱에서 정렬만)
          var nl = d.closes.length, nc = d.closes, ms = function (L, e) { var t = 0; for (var q = e - L + 1; q <= e; q++) t += nc[q]; return t / L; };
          var nm200 = nl >= 220 ? ms(200, nl - 1) : null, nm200o = nl >= 220 ? ms(200, nl - 21) : null, nsl = nl >= 25 ? (ms(20, nl - 1) / ms(20, nl - 6) - 1) * 100 : null;
          var nhi = 0; for (var qh = Math.max(0, nl - 250); qh < nl; qh++) if (d.highs[qh] > nhi) nhi = d.highs[qh];
          var naq = null; try { if (nl >= 120 && w.closes.length >= 20) naq = _aiScoreQuick(d, w, calculateHeikinAshi_GAS(d), calculateHeikinAshi_GAS(w)); } catch (e2) {}
          nexts.push({s: s, g: PICK_GROUP_OF[s], p: Number(nc[nl - 1].toFixed(2)), ch: Number(((nc[nl - 1] / nc[nl - 2] - 1) * 100).toFixed(1)),
            m1: nl > 22 ? Number(((nc[nl - 1] / nc[nl - 22] - 1) * 100).toFixed(0)) : null, m3: nl > 64 ? Number(((nc[nl - 1] / nc[nl - 64] - 1) * 100).toFixed(0)) : null, y1: nl > 250 ? Number(((nc[nl - 1] / nc[nl - 251] - 1) * 100).toFixed(0)) : null,
            d52: nhi > 0 ? Math.round((1 - nc[nl - 1] / nhi) * 100) : null, up: nm200 != null && nc[nl - 1] > nm200 && nm200 > nm200o ? 1 : 0, a200: nm200 != null && nc[nl - 1] > nm200 ? 1 : 0, sl: nsl != null ? Number(nsl.toFixed(1)) : null,
            ai: naq ? naq.score : 0, wk: naq ? naq.wk : 0, vr: naq ? Number(naq.vr.toFixed(1)) : 0, w1: nl > 6 ? Number(((nc[nl - 1] / nc[nl - 6] - 1) * 100).toFixed(1)) : null, jk: _pickJunk(s, d), tr: _trPW(d, w), bw: _boxW(d), mb: _mbW(w), hl: _hlW(w)});
        } catch (e) {}
        try {                                              // 52주 신고가: 1년 최고가를 최근 5거래일 안에 찍은 종목
          var hl = d.highs.length;
          if (hl >= 200 && d.closes[hl - 1] >= 3) {
            var mx = 0, mi = -1;
            for (var q = 0; q < hl; q++) { if (d.highs[q] >= mx) { mx = d.highs[q]; mi = q; } }
            if (hl - 1 - mi <= 4) highs.push({s: s, mb: _mbW(w), g: PICK_GROUP_OF[s] || "기타", p: Number(d.closes[hl - 1].toFixed(2)),
              ch: Number(((d.closes[hl - 1] / d.closes[hl - 2] - 1) * 100).toFixed(1)), ago: hl - 1 - mi,
              m1: hl > 22 ? Number(((d.closes[hl - 1] / d.closes[hl - 22] - 1) * 100).toFixed(0)) : null});
          }
        } catch (e) {}
        try {                                              // 볼린저 하단 이탈 (일봉·주봉): 현재가가 하단 밴드 아래인 종목, 괴리율 = 하단 대비 %
          var gd = _bbGapOf(d.closes), gw = _bbGapOf(w.closes), cl = d.closes[d.closes.length - 1];
          if (cl >= 3 && !_pickJunkFalling(s, d) && !_pickFlat(d, w) && ((gd != null && gd < 0) || (gw != null && gw < 0))) bbs.push({s: s, g: PICK_GROUP_OF[s] || "기타", p: Number(cl.toFixed(2)), jk: _pickJunk(s, d), tr: _trPW(d, w), bw: _boxW(d), mb: _mbW(w), hl: _hlW(w), d52: (function () { var hi = 0, n0 = d.highs.length; for (var q = Math.max(0, n0 - 250); q < n0; q++) if (d.highs[q] > hi) hi = d.highs[q]; return hi > 0 ? Math.round((1 - cl / hi) * 100) : 0; })(), gd: gd, gw: gw, sw: (gw != null && gw < 0) ? _bbStats(w.closes, [2, 4, 8], 8) : null, ow: null});
        } catch (e) {}
        try {                                              // AI 점수: 일봉·주봉 20선 위에 있는 종목만 계산 (추세 좋은 쪽만 보면 되니까)
          var al = d.closes.length;
          if (al >= 120 && w.closes.length >= 20 && d.closes[al - 1] >= 3 && d.closes[al - 1] > calculateMA(d.closes, 20) && d.closes[al - 1] > calculateMA(w.closes, 20)) {   // 일봉 20선 위 + 주봉 20선 위만
            var aq = _aiScoreQuick(d, w, calculateHeikinAshi_GAS(d), calculateHeikinAshi_GAS(w));
            var aSt = null; try { aSt = getSignalState(d, calculateHeikinAshi_GAS(d)); } catch (e) {}
            var aBt = (aSt && (aSt.type === "buy" || aSt.type === "clover") && aSt.days === 0) ? 1 : 0;      // 오늘 매수(또는 저점매수) 신호가 떴는지
            if (aq && aq.score >= 3 && !_pickJunkFalling(s, d) && !_pickFlat(d, w)) ais.push({s: s, g: PICK_GROUP_OF[s] || "🧑 내 보유·기타", p: Number(d.closes[al - 1].toFixed(2)), ch: Number(((d.closes[al - 1] / d.closes[al - 2] - 1) * 100).toFixed(1)), w1: al > 6 ? Number(((d.closes[al - 1] / d.closes[al - 6] - 1) * 100).toFixed(1)) : null, m1: al > 22 ? Number(((d.closes[al - 1] / d.closes[al - 22] - 1) * 100).toFixed(1)) : null, ai: aq.score, wk: aq.wk, vr: Number(aq.vr.toFixed(1)), w20: 1, bt: aBt, jk: _pickJunk(s, d), tr: _trPW(d, w), bw: _boxW(d), mb: _mbW(w), hl: _hlW(w), d52: (function () { var hh = 0, k0 = Math.max(0, al - 252); for (var q = k0; q < al; q++) if (d.closes[q] > hh) hh = d.closes[q]; return hh > 0 ? Math.round((1 - d.closes[al - 1] / hh) * 100) : null; })()});
          }
        } catch (e) {}
        var r = pickOne(s, d, w);
        if (r && (r.sc >= 1 || PICK_NEXT_SECS[PICK_GROUP_OF[s]])) items.push(r);                 // 점수 1점 이상만 보여줌 (🌟 내년 유망 섹터 후보는 점수와 상관없이 남김 — 앱에서 추세 등으로 거름)
      } catch (e) { /* 한 종목 실패는 무시 */ }
    });
  }
  var _trRank = function (x) { var t = String(x.tr || "").split("|"); return (t[1] === "상승" && t[2] === "상승" && t[0] !== "하락") ? (t[0] === "상승" ? 2 : 1) : 0; };   // 추세 좋은 종목이 분야별 15개 컷에서 안 밀리게 먼저
  items.sort(function (x, y) { return _trRank(y) - _trRank(x) || y.sc - x.sc || y.ch - x.ch; });
  try { _qualityFill(nexts, t0, 120); } catch (e) {}
  try {                                                    // 실적 체력 50점 미만은 추천에서 뺌 (백테스트: 실적 나쁨은 1년 뒤 중앙 +1.3% · -20%↓ 28%, 보통은 +12.5% · 15%). 점수를 받아 둔 종목만 해당
    var _qa = _qAll(), _qbad = function (x) { if (x.q != null) return x.q < 50; var r = _qa["Q_" + x.s]; if (!r) return false; try { var o = JSON.parse(r); return o.q != null && o.q < 50; } catch (e) { return false; } };
    items = items.filter(function (x) { return !_qbad(x); }); nexts = nexts.filter(function (x) { return !_qbad(x); }); flips = flips.filter(function (x) { return !_qbad(x); }); bos = bos.filter(function (x) { return !_qbad(x); }); dps = dps.filter(function (x) { return !_qbad(x); });
  } catch (e) {}                 // 🌟 유망 섹터 상승추세 종목에 실적 체력 점수 붙이기 (재무는 10일 저장)
  var out = {scanned: scanned, total: universe.length, items: _splitPicks(items), highs: highs.slice(0, 150), next: nexts};
  var sh = getPicksSheet();
  sh.getRange(2, 1, 1, 2).setValues([[_FD(new Date(), "Asia/Seoul", "yyyy-MM-dd HH:mm"), JSON.stringify(out)]]);
  bos.sort(function (x, y) { return (x.ag - y.ag) || (x.rg - y.rg); }); out.bo = bos.slice(0, 150); dps.sort(function (x, y) { return (y.bx - x.bx) || (x.up - y.up); }); out.dp = dps.slice(0, 60);   // 시트 저장 뒤에 붙임 (셀 크기 한도 때문에 시트엔 안 넣고 러너가 파일로 저장)
  try {                                                    // 주봉 음봉→양봉 전환 목록은 따로 저장 (내년 유망 섹터 먼저, 다음 3개월 상승률 순)
    flips.sort(function (a, b) { return (b.nx - a.nx) || (a.jk - b.jk) || ((b.m3 == null ? -99 : b.m3) - (a.m3 == null ? -99 : a.m3)); });
    var fl = flips.slice(0, 80), fj = JSON.stringify(fl);
    while (fj.length > 45000 && fl.length > 20) { fl.pop(); fj = JSON.stringify(fl); }
    sh.getRange(1, 5).setValue("flip"); sh.getRange(2, 5).setValue(fj); out.flip = fl;
  } catch (e) {}
  try {                                                    // 볼린저 이탈: 일봉 이탈 종목은 5년 일봉으로 '이탈 뒤 성적'도 계산 (주봉은 위에서 이미 계산)
    var wn = bbs.filter(function (b) { return b.gw != null && b.gw < 0; });   // 주봉 이탈 종목: 10년 주봉으로 '이탈 뒤 성적'과 '자기 이탈 깊이 통계'를 다시 계산
    for (var q1 = 0; q1 < wn.length && Date.now() - t0 < 5.4 * 60 * 1000; q1 += 25) {
      var pw = wn.slice(q1, q1 + 25), rw = [];
      try { rw = _UFA(pw.map(function (b) { return {url: "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(b.s) + "?range=10y&interval=1wk", muteHttpExceptions: true}; })); } catch (e) { continue; }
      pw.forEach(function (b, j) {
        try { if (rw[j].getResponseCode() !== 200) return; var ww = processYahooData(JSON.parse(rw[j].getContentText())); if (!ww) return; var st10 = _bbStats(ww.closes, [2, 4, 8], 8); if (st10) b.sw = st10; b.ow = _bbOwn(ww.closes); } catch (e) {}
      });
    }
    var dn = bbs.filter(function (b) { return b.gd != null && b.gd < 0; });
    for (var q0 = 0; q0 < dn.length && Date.now() - t0 < 5.6 * 60 * 1000; q0 += 25) {
      var part = dn.slice(q0, q0 + 25), rs2 = [];
      try { rs2 = _UFA(part.map(function (b) { return {url: "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(b.s) + "?range=5y&interval=1d", muteHttpExceptions: true}; })); } catch (e) { continue; }
      part.forEach(function (b, j) {
        try { if (rs2[j].getResponseCode() !== 200) return; var dd = processYahooData(JSON.parse(rs2[j].getContentText())); if (dd) b.sd = _bbStats(dd.closes, [5, 10, 20], 20); } catch (e) {}
      });
    }
  } catch (e) {}
  try {                                                    // AI 점수 높은 순 목록 (칸 길이 때문에 4번째 칸에 따로 저장)
    ais.sort(function (a, b) { return b.ai - a.ai || b.wk - a.wk || b.ch - a.ch; });
    var al2 = ais.slice(0, 150), aj = JSON.stringify(al2);
    while (aj.length > 45000 && al2.length > 20) { al2.pop(); aj = JSON.stringify(al2); }
    sh.getRange(1, 4).setValue("ai"); sh.getRange(2, 4).setValue(aj);
  } catch (e) {}
  try {                                                    // 목록은 칸 길이 제한(5만자) 때문에 따로 저장
    bbs.sort(function (a, b) { return Math.min(a.gw == null ? 0 : a.gw, a.gd == null ? 0 : a.gd) - Math.min(b.gw == null ? 0 : b.gw, b.gd == null ? 0 : b.gd); });
    var bl = bbs.slice(0, 200), bj = JSON.stringify(bl);
    while (bj.length > 45000 && bl.length > 20) { bl.pop(); bj = JSON.stringify(bl); }
    sh.getRange(1, 3).setValue("bbs");
    sh.getRange(2, 3).setValue(bj);
  } catch (e) {}
  _picksSaved(out, typeof al2 === "undefined" ? [] : al2, typeof bl === "undefined" ? [] : bl, t0);
  return out;
}
// 추천 목록을 저장한 뒤 하는 일: 끝난 시각 기록 → 봇 따라가기 → 추천 알림
function _picksSaved(out, ai, bbs, t0) {
  var props = PropertiesService.getScriptProperties();
  props.deleteProperty("PICKS_RUN_AT");
  props.setProperty("PICKS_DONE_AT", String(Date.now()));
  props.setProperty("PICKS_VER_DONE", PICKS_VER);
  try { if (Date.now() - t0 < 5.3 * 60 * 1000) botFollowRun(out); } catch (e) { try { runLog("err", "봇 따라가기 실패: " + e.message); } catch (e2) {} }
  try { notifyRecSubs(out, ai, bbs); } catch (e) { try { runLog("err", "추천 알림 실패: " + e.message); } catch (e2) {} }
}
// 깃허브가 계산해 둔 추천 목록(snapdata/picks.json)을 시트에 옮겨 적음. 마지막 장 마감 뒤에 계산했고, 계산 방식(PICKS_VER)이 같고, 종목을 90% 넘게 받은 것만. 아니면 null
function _picksFromGh() {
  var r = _UF("https://raw.githubusercontent.com/limjaehyeok8-oss/my-signal-app/snapdata/picks.json", {muteHttpExceptions: true});
  if (r.getResponseCode() !== 200) return null;
  var j = JSON.parse(r.getContentText()), c = _lastUsClose(), o = j && j.out;
  if (!o || !o.items || !o.items.length || !j.ai || !j.ai.length || !j.flip || !j.bbs || j.ver !== PICKS_VER || !(c > 0 && j.t0 >= c) || !(j.scanned >= j.total * 0.9)) return null;
  var U = {}; pickUniverse().forEach(function (s) { U[s] = 1; });
  var qa = {}; try { qa = _qAll(); } catch (e) {}
  var known = function (x) { return !!U[x.s]; }, good = function (x) {              // 추천 후보 밖(깃허브에만 넣은 추가 종목)과 실적 50점 미만은 뺌 (직접 계산할 때와 같은 규칙)
    if (!U[x.s]) return false; if (x.q != null) return x.q >= 50;
    try { var q = JSON.parse(qa["Q_" + x.s] || "{}").q; return q == null || q >= 50; } catch (e) { return true; } };
  var out = {scanned: j.scanned, total: j.total, items: o.items.filter(good), highs: (o.highs || []).filter(function (x) { return !!U[x.s || x]; }), next: (o.next || []).filter(good)};
  var ai = j.ai.filter(known), bbs = j.bbs.filter(known), fl = j.flip.filter(good), cells = [JSON.stringify(out), JSON.stringify(bbs), JSON.stringify(ai), JSON.stringify(fl)];
  if (cells.some(function (x) { return x.length > 49500; })) return null;                                                        // 한 칸 5만 자 제한
  getPicksSheet().getRange(1, 3, 2, 3).setValues([["bbs", "ai", "flip"], [cells[1], cells[2], cells[3]]]);
  getPicksSheet().getRange(2, 1, 1, 2).setValues([[_FD(new Date(j.t0), "Asia/Seoul", "yyyy-MM-dd HH:mm"), cells[0]]]);
  out.flip = fl;
  return {out: out, ai: ai, bbs: bbs};
}
// 깃허브 결과가 아직이면 20분 뒤에 다시 확인하도록 예약하고 true. 장 마감 뒤 4시간이 지났으면 false (직접 계산)
function _picksWaitGh(now) {
  var c = _lastUsClose(); if (!(c > 0) || now - c > 4 * 3600 * 1000) return false;
  try {
    if (!ScriptApp.getProjectTriggers().some(function (t) { return t.getHandlerFunction() === "refreshPicksLate"; })) ScriptApp.newTrigger("refreshPicksLate").timeBased().after(20 * 60 * 1000).create();
    return true;
  } catch (e) { return false; }
}
function refreshPicksLate() {                                    // 자기 예약을 먼저 지우고 다시 확인 (아직이면 refreshPicks 가 새로 예약)
  ScriptApp.getProjectTriggers().forEach(function (t) { if (t.getHandlerFunction() === "refreshPicksLate") ScriptApp.deleteTrigger(t); });
  refreshPicks();
}


// 💸 구글 호출 절약: 마지막 미국 정규장 마감 뒤에 이미 계산했고 계산 방식(PICKS_VER)도 그대로면, 다시 계산해도 결과가 같아서 건너뜀 (주말·휴장일·새로고침 연타)
var PICKS_VER = "20261225b";
function _lastUsClose() {
  var now = Date.now(), k, t, ymd, dow;
  for (k = 0; k < 8; k++) {
    var dt = new Date(now - k * 86400000);
    ymd = _FD(dt, "America/New_York", "yyyy-MM-dd"); dow = Number(_FD(dt, "America/New_York", "u"));
    if (dow >= 6 || _usHoliday(ymd)) continue;
    t = Utilities.parseDate(ymd + " 16:30", "America/New_York", "yyyy-MM-dd HH:mm").getTime();
    if (t <= now) return t;
  }
  return 0;
}
function _picksFresh(lastMs) {
  try {
    if (!lastMs) return false;
    if (PropertiesService.getScriptProperties().getProperty("PICKS_VER_DONE") !== PICKS_VER) return false;
    var c = _lastUsClose(); return c > 0 && lastMs >= c;
  } catch (e) { return false; }
}

function getPicks(token, force) {
  if (!isRegistered(token)) return {ok: false, msg: "먼저 '알림 받기'로 등록하세요"};
  var sh = getPicksSheet();
  var o = {}, upd = "", lastMs = 0, v = sh.getLastRow() >= 2 ? sh.getRange(2, 1, 1, 5).getValues()[0] : null;   // 한 줄을 한 번에 읽음 (따로 네 번 읽으면 느림)
  if (v) {
    upd = String(v[0] || "");
    if (v[0] instanceof Date) lastMs = v[0].getTime();
    else if (/^\d{4}-\d\d-\d\d \d\d:\d\d/.test(upd)) lastMs = new Date(upd.slice(0, 10) + "T" + upd.slice(11, 16) + ":00+09:00").getTime();
    try { o = JSON.parse(String(v[1] || "{}")); } catch (e) { o = {}; }
  }
  var ai = null;
  try { if (v) { var av = String(v[3] || ""); if (av) ai = JSON.parse(av); } } catch (e) {}
  var flip = null;
  try { if (v) { var fv = String(v[4] || ""); if (fv) flip = JSON.parse(fv); } } catch (e) {}
  var bbs = null, bbOld = false;
  try {
    if (v) { var bv = String(v[2] || ""); if (bv) bbs = JSON.parse(bv); }
    bbOld = !!(bbs && bbs.length && !("ow" in bbs[0]));        // 이탈 뒤 성적 계산이 들어가기 전 형식 → 새로 계산 필요
  } catch (e) {}
  // 새로고침 버튼(force)이거나 아직 결과가 없으면 뒤에서 다시 계산 (10분 안에 또 누르면 무시)
  var refreshing = false, note = '';
  try {
    var props = PropertiesService.getScriptProperties();
    var now = Date.now();
    var done = Number(props.getProperty("PICKS_DONE_AT") || 0);
    var run = Number(props.getProperty("PICKS_RUN_AT") || 0);
    if (run && now - run < 8 * 60 * 1000) { refreshing = true; note = '이미 계산 중이에요. 몇 분 뒤 자동으로 바뀌어요'; }
    else if (_picksFresh(lastMs) && (force || lastMs)) { note = force ? '마지막 장 마감 뒤에 이미 계산해서 지금 다시 해도 결과가 같아요 (구글 호출 절약)' : ''; }
    else if ((force && now - done > 60 * 60 * 1000) || !upd || (lastMs && now - lastMs > 10 * 3600 * 1000 && now - done > 10 * 3600 * 1000)) {   // 10시간 넘게 오래됐으면 열 때 자동 갱신
      props.setProperty("PICKS_RUN_AT", String(now));
      ScriptApp.newTrigger("refreshPicksOnce").timeBased().after(1000).create();
      refreshing = true; note = '계산을 시작했어요. 몇 분 걸려요';
    } else if (force) note = '방금(' + _FD(new Date(done), 'Asia/Seoul', 'HH:mm') + ') 계산해서 1시간 안에는 다시 못 해요 (구글 하루 호출 한도 때문)';
  } catch (e) { /* 트리거를 못 만들어도 기존 결과는 보여줌 */ }
  return {ok: true, note: note, updated: upd, scanned: o.scanned || 0, total: o.total || 0, items: o.items || [], next: o.next || null, highs: o.highs || null, bbs: bbs, ai: ai, flip: flip, refreshing: refreshing, groups: Object.keys(PICK_GROUPS)};
}

// 한 번짜리 트리거가 부르는 함수: 계산하고 자기 트리거를 지움
function refreshPicksOnce() {
  try { refreshPicks(); }
  finally {
    ScriptApp.getProjectTriggers().forEach(function (t) {
      if (t.getHandlerFunction() === "refreshPicksOnce") ScriptApp.deleteTrigger(t);
    });
  }
}

// 한 번만 실행: 매일 아침 7시쯤 자동 계산 (미국 장 마감 후)
function setupPicksTrigger() {
  ScriptApp.getProjectTriggers().forEach(function (t) {
    if (t.getHandlerFunction() === "refreshPicks") ScriptApp.deleteTrigger(t);
  });
  ScriptApp.newTrigger("refreshPicks").timeBased().everyDays(1).atHour(7).create();
}
// 하이킨아시 월봉이 음봉(진행 중 포함)이면 1, 아니면 0, 계산 불가면 null — 주봉 5년치를 월로 묶어서 계산
function _mbW(w) {
  try { return _haMonthBear({closes: w.closes, opens: w.opens, highs: w.highs, lows: w.lows, ts: w.timestamps}); } catch (e) { return null; }
}

// 저점이 올라가는 중이면 1, 계속 낮아지면 0, 계산 불가면 null — 주봉 기준 최근 13주 최저가가 그 앞 26주 최저가보다 높은지
function _hlW(w) {
  try {
    var lo = w.lows, n = lo.length; if (n < 45) return null;
    var a = Infinity, b = Infinity, i;
    for (i = n - 13; i < n; i++) if (lo[i] < a) a = lo[i];
    for (i = n - 39; i < n - 13; i++) if (lo[i] < b) b = lo[i];
    return a > b ? 1 : 0;
  } catch (e) { return null; }
}

// 1년(250일) 박스폭 % = 최고가/최저가 − 1. 50% 미만이면 1년 내내 가격이 거의 안 움직인 장기 횡보 종목 → 추천에서 뺌 (백테스트: 평균 +0.2%, 그 외 +1.8%)
function _boxW(d) {
  if (!d || !d.highs || !d.lows || d.highs.length < 250) return null;
  var hi = -Infinity, lo = Infinity, q, n = d.highs.length;
  for (q = n - 250; q < n; q++) { if (d.highs[q] > hi) hi = d.highs[q]; if (d.lows[q] < lo) lo = d.lows[q]; }
  return lo > 0 ? Math.round((hi / lo - 1) * 100) : null;
}
