// ==========================================================
// KrEtf.gs — 🇰🇷 한국 상장 ETF 한눈에 보기 (나스닥100·S&P500·커버드콜·배당·반도체·채권·금)
// 야후 일봉으로 수익률·200일선 대비·분배율(최근 12개월 분배금 ÷ 현재가)·거래대금을 계산해 30분 저장해요.
// 코드는 야후에서 실제로 가격이 나오는 것만 넣었어요. 추가/삭제는 아래 목록에서 하세요: [코드, 이름, 묶음]
// ==========================================================
var KR_ETFS = [
  ["0148J0", "TIGER 코리아휴머노이드로봇산업", "피지컬AI·로봇"],
  ["0190C0", "RISE 현대차고정피지컬AI", "피지컬AI·로봇"],
  ["0053L0", "TIGER 차이나휴머노이드로봇", "피지컬AI·로봇"],
  ["0038A0", "KODEX 미국휴머노이드로봇", "피지컬AI·로봇"],
  ["0204D0", "KODEX 현대차로보틱스밸류체인TOP3플러스", "피지컬AI·로봇"],
  ["0048K0", "KODEX 차이나휴머노이드로봇", "피지컬AI·로봇"],
  ["0177X0", "ACE K휴머노이드로봇산업TOP2+", "피지컬AI·로봇"],
  ["0036R0", "RISE 미국휴머노이드로봇", "피지컬AI·로봇"],
  ["0035T0", "PLUS 글로벌휴머노이드로봇액티브", "피지컬AI·로봇"],
  ["157490", "TIGER 소프트웨어", "AI·소프트웨어"],
  ["0041D0", "KODEX 미국AI소프트웨어TOP10", "AI·소프트웨어"],
  ["0241D0", "KODEX 미국AI에이전트액티브", "AI·소프트웨어"],
  ["0155N0", "HANARO K휴머노이드테마TOP10", "피지컬AI·로봇"],
  ["0241R0", "TIGER 현대차LG전자고정피지컬AI밸류체인", "피지컬AI·로봇"],
  ["0105D0", "SOL 한국AI소프트웨어", "AI·소프트웨어"],
  ["0258B0", "1Q 미국AI테크플랫폼TOP10", "AI·소프트웨어"],
  ["471040", "KoAct 글로벌AI&로봇액티브", "피지컬AI·로봇"],
  ["0185L0", "TIME 글로벌휴머노이드로봇산업액티브", "피지컬AI·로봇"],
  ["276990", "KODEX 글로벌로봇(합성)", "피지컬AI·로봇"],
  ["0186L0", "KoAct 미국로봇피지컬AI액티브", "피지컬AI·로봇"],
  ["0226G0", "WON 피지컬AI TOP2플러스액티브", "피지컬AI·로봇"],
  ["371450", "TIGER 글로벌클라우드컴퓨팅INDXX", "AI·소프트웨어"],
  ["412770", "TIGER 글로벌AI플랫폼액티브", "AI·소프트웨어"],
  ["0047R0", "RISE 팔란티어고정테크100", "AI·소프트웨어"],
  ["0093D0", "KoAct 팔란티어밸류체인액티브", "AI·소프트웨어"],
  ["0067Y0", "TIGER 차이나AI소프트웨어", "AI·소프트웨어"],
  ["445290", "KODEX 로봇액티브", "피지컬AI·로봇"],
  ["481180", "SOL 미국AI소프트웨어", "AI·소프트웨어"],
  ["0102A0", "TIGER 미국AI소프트웨어TOP4Plus", "AI·소프트웨어"],
  ["0050E0", "PLUS 미국AI에이전트", "AI·소프트웨어"],
  ["0236J0", "마이티 미국피지컬AI액티브", "피지컬AI·로봇"],
  ["418670", "TIGER 글로벌AI사이버보안", "보안·사이버"],
  ["0207G0", "SOL 우주항공밸류체인", "우주·방산"],
  ["453640", "KODEX 미국S&P500헬스케어", "헬스·바이오"],
  ["203780", "TIGER 미국나스닥바이오", "헬스·바이오"],
  ["429000", "TIGER 미국S&P500배당귀족", "배당·커버드콜"],
  ["489250", "KODEX 미국배당다우존스", "배당·커버드콜"],
  ["402970", "ACE 미국배당다우존스", "배당·커버드콜"],
  ["483290", "KODEX 미국배당다우존스타겟커버드콜", "배당·커버드콜"],
  ["0008S0", "TIGER 미국배당다우존스타겟데일리커버드콜", "배당·커버드콜"],
  ["490600", "RISE 미국배당100데일리고정커버드콜", "배당·커버드콜"],
  ["469070", "RISE AI&로봇", "피지컬AI·로봇"],
  ["0083S0", "1Q 미국메디컬AI", "헬스·바이오"],
  ["445290", "KODEX 로봇액티브", "피지컬AI·로봇"],
  ["481180", "SOL 미국AI소프트웨어", "AI·소프트웨어"],
  ["482730", "TIGER 미국S&P500타겟데일리커버드콜", "배당·커버드콜"],
  ["0005A0", "KODEX 미국S&P500데일리커버드콜OTM", "배당·커버드콜"],
  ["0144L0", "KODEX 미국성장커버드콜액티브", "배당·커버드콜"],
  ["0102A0", "TIGER 미국AI소프트웨어TOP4Plus", "AI·소프트웨어"],
  ["0127P0", "ACE 미국대형성장주액티브", "글로벌 테마"],
  ["481190", "SOL 미국테크TOP10", "빅테크·개별종목"],
  ["491620", "RISE 미국테크100데일리고정커버드콜", "배당·커버드콜"],
  ["474220", "TIGER 미국테크TOP10타겟커버드콜", "배당·커버드콜"],
  ["490090", "TIGER 미국AI빅테크10", "AI·소프트웨어"],
  ["0180V0", "ACE 미국우주테크액티브", "우주·방산"],
  ["491090", "KODEX 미국테크TOP3플러스", "빅테크·개별종목"],
  ["457480", "ACE 테슬라밸류체인액티브", "빅테크·개별종목"],
  ["411420", "KODEX 미국나스닥AI테크액티브", "AI·소프트웨어"],
  ["414270", "ACE 글로벌자율주행액티브", "피지컬AI·로봇"],
  ["485540", "KODEX 미국AI테크TOP10", "AI·소프트웨어"],
  ["493810", "TIGER 미국AI빅테크10타겟데일리커버드콜", "배당·커버드콜"],
  ["473640", "HANARO 글로벌금채굴기업", "글로벌 테마"],
  ["0181L0", "SOL 미국우주항공TOP10", "우주·방산"],
  ["480020", "ACE 미국빅테크7+데일리타겟커버드콜(합성)", "배당·커버드콜"],
  ["483280", "KODEX 미국AI테크TOP10타겟커버드콜", "배당·커버드콜"],
  ["0023A0", "SOL 미국양자컴퓨팅TOP10", "양자·로봇"],
  ["0183J0", "TIGER 미국우주테크", "우주·방산"],
  ["473490", "KIWOOM 글로벌AI반도체", "AI·반도체"],
  ["0101N0", "RISE AI전력인프라", "AI전력·원전"],
  ["0190Y0", "TIGER 구글밸류체인", "빅테크·개별종목"],
  ["409820", "KODEX 미국나스닥100레버리지(합성 H)", "인버스·레버리지"],
  ["0167Z0", "KODEX 미국우주항공", "우주·방산"],
  ["418660", "TIGER 미국나스닥100레버리지(합성)", "인버스·레버리지"],
  ["486450", "SOL 미국AI전력인프라", "AI전력·원전"],
  ["483340", "ACE 구글밸류체인액티브", "빅테크·개별종목"],
  ["466950", "TIGER 글로벌AI액티브", "AI·소프트웨어"],
  ["469060", "RISE 미국반도체NYSE", "AI·반도체"],
  ["487240", "KODEX AI전력핵심설비", "AI전력·원전"],
  ["479620", "SOL 미국AI반도체칩메이커", "AI·반도체"],
  ["490590", "RISE 미국AI밸류체인데일리고정커버드콜", "배당·커버드콜"],
  ["0007G0", "PLUS 글로벌원자력밸류체인", "AI전력·원전"],
  ["487230", "KODEX 미국AI전력핵심인프라", "AI전력·원전"],
  ["491830", "TIGER 미국AI반도체팹리스", "AI·반도체"],
  ["491010", "TIGER 글로벌AI전력인프라액티브", "AI전력·원전"],
  ["471990", "KODEX AI반도체핵심장비", "AI·반도체"],
  ["442320", "RISE 글로벌원자력", "AI전력·원전"],
  ["471760", "TIGER AI반도체핵심공정", "AI·반도체"],
  ["480040", "ACE 미국반도체데일리타겟커버드콜(합성)", "배당·커버드콜"],
  ["469150", "ACE AI반도체TOP3+", "AI·반도체"],
  ["395160", "KODEX AI반도체TOP2플러스", "AI·반도체"],
  ["0151S0", "KODEX 미국AI반도체TOP3플러스", "AI·반도체"],
  ["0093A0", "RISE AI반도체TOP10", "AI·반도체"],
  ["0173Y0", "KODEX 미국AI광통신네트워크", "AI·반도체"],
  ["483320", "ACE 엔비디아밸류체인액티브", "빅테크·개별종목"],
  ["0190M0", "KIWOOM 미국AI테크하이베타", "AI·소프트웨어"],
  ["0181B0", "HANARO 미국AI메모리반도체TOP4+", "AI·반도체"],
  ["0098F0", "KODEX 원자력SMR", "AI전력·원전"],
  ["433500", "ACE 원자력TOP10", "AI전력·원전"],
  ["0142D0", "TIGER 미국AI데이터센터TOP4Plus", "AI전력·원전"],
  ["421320", "PLUS 우주항공", "우주·방산"],
  ["478150", "TIME 글로벌우주테크&방산액티브", "우주·방산"],
  ["440910", "WON 미국우주항공방산", "우주·방산"],
  ["0131V0", "1Q 미국우주항공테크", "우주·방산"],
  ["498270", "KIWOOM 미국양자컴퓨팅", "양자·원자력"],
  ["434730", "HANARO 원자력iSelect", "양자·원자력"],
  ["465580", "ACE 미국빅테크TOP7 Plus", "반도체·테크"],
  ["426030", "TIME 미국나스닥100액티브", "나스닥100"],
  ["426020", "TIME 미국S&P500액티브", "S&P500"],
  ["379780", "RISE 미국S&P500", "S&P500"],
  ["456600", "TIME 글로벌AI인공지능액티브", "AI·반도체"],
  ["455850", "SOL AI반도체소부장", "AI·반도체"],
  ["446770", "ACE 글로벌반도체TOP4 Plus", "AI·반도체"],
  ["0167A0", "SOL AI반도체TOP2플러스", "AI·반도체"],
  ["442580", "PLUS 글로벌HBM반도체", "AI·반도체"],
  ["438080", "ACE 미국S&P500미국채혼합50액티브", "미국 혼합"],
  ["0019K0", "TIME 미국나스닥100채권혼합50액티브", "미국 혼합"],
  ["133690", "TIGER 미국나스닥100", "나스닥100"], ["379810", "KODEX 미국나스닥100", "나스닥100"], ["367380", "ACE 미국나스닥100", "나스닥100"], ["368590", "RISE 미국나스닥100", "나스닥100"],
  ["441680", "TIGER 미국나스닥100커버드콜(합성)", "나스닥 커버드콜"], ["494300", "KODEX 미국나스닥100커버드콜", "나스닥 커버드콜"], ["486290", "TIGER 미국나스닥100타겟커버드콜", "나스닥 커버드콜"],
  ["360750", "TIGER 미국S&P500", "S&P500"], ["379800", "KODEX 미국S&P500", "S&P500"], ["360200", "ACE 미국S&P500", "S&P500"], ["433330", "SOL 미국S&P500", "S&P500"],
  ["458730", "TIGER 미국배당다우존스", "배당·커버드콜"], ["446720", "SOL 미국배당다우존스", "배당·커버드콜"], ["441640", "KODEX 미국배당커버드콜", "배당·커버드콜"], ["458760", "TIGER 미국배당 타겟커버드콜", "배당·커버드콜"],
  ["472150", "TIGER 배당커버드콜액티브(국내)", "배당·커버드콜"], ["498410", "KODEX 금융고배당 타겟커버드콜", "배당·커버드콜"], ["476550", "TIGER 미국30년국채 커버드콜", "배당·커버드콜"],
  ["381180", "TIGER 미국필라델피아반도체나스닥", "반도체·테크"], ["390390", "KODEX 미국반도체", "반도체·테크"], ["381170", "TIGER 미국테크TOP10", "반도체·테크"],
  ["069500", "KODEX 200", "한국"], ["229200", "KODEX 코스닥150", "한국"], ["091160", "KODEX 반도체", "한국"], ["305720", "KODEX 2차전지산업", "한국"],
  ["459580", "KODEX CD금리액티브(합성)", "🛡️ 채권·안전자산"],
  ["357870", "TIGER CD금리투자KIS(합성)", "🛡️ 채권·안전자산"],
  ["449170", "TIGER KOFR금리액티브(합성)", "🛡️ 채권·안전자산"],
  ["0117L0", "KODEX 26-12 금융채(AA-이상)액티브", "🛡️ 채권·안전자산"],
  ["0162M0", "KODEX 금융채1~2년(AA-이상)PLUS액티브", "🛡️ 채권·안전자산"],
  ["481050", "KODEX CD1년금리플러스액티브(합성)", "🛡️ 채권·안전자산"],
  ["423160", "KODEX KOFR금리액티브(합성)", "🛡️ 채권·안전자산"],
  ["456610", "TIGER 미국달러SOFR금리액티브(합성)", "🛡️ 채권·안전자산"],
  ["455030", "KODEX 미국달러SOFR금리액티브(합성)", "🛡️ 채권·안전자산"],
  ["0072R0", "TIGER KRX금현물", "채권·금"],
  ["466940", "TIGER 은행고배당플러스TOP10", "배당·커버드콜"],
  ["140700", "KODEX 보험", "한국"],
  ["488770", "KODEX 머니마켓액티브", "🛡️ 채권·안전자산"],
  ["0043B0", "TIGER 머니마켓액티브", "🛡️ 채권·안전자산"],
  ["487340", "ACE 머니마켓액티브", "🛡️ 채권·안전자산"],
  ["469830", "SOL 초단기채권액티브", "🛡️ 채권·안전자산"],
  ["497880", "SOL CD금리&머니마켓액티브", "🛡️ 채권·안전자산"],
  ["214980", "KODEX 단기채권PLUS", "🛡️ 채권·안전자산"],
  ["157450", "TIGER 단기통안채", "🛡️ 채권·안전자산"],
  ["190620", "ACE 단기통안채", "🛡️ 채권·안전자산"],
  ["272580", "TIGER 단기채권액티브", "🛡️ 채권·안전자산"],
  ["463290", "1Q 단기금융채액티브", "🛡️ 채권·안전자산"],
  ["0007F0", "KODEX 27-12 회사채(AA-이상)액티브", "🛡️ 채권·안전자산"],
  ["0119H0", "KODEX 28-12 회사채(AA-이상)액티브", "🛡️ 채권·안전자산"],
  ["0092C0", "SOL 27-12 회사채(AA-이상)액티브", "🛡️ 채권·안전자산"],
  ["438330", "TIGER 우량회사채액티브", "🛡️ 채권·안전자산"],
  ["0099L0", "ACE 우량회사채(AA-이상)액티브", "🛡️ 채권·안전자산"],
  ["0016X0", "SOL 중단기회사채(A-이상)액티브", "🛡️ 채권·안전자산"],
  ["273130", "KODEX 종합채권(AA-이상)액티브", "🛡️ 채권·안전자산"],
  ["451540", "TIGER 종합채권(AA-이상)액티브", "🛡️ 채권·안전자산"],
  ["436140", "SOL 종합채권(AA-이상)액티브", "🛡️ 채권·안전자산"],
  ["114260", "KODEX 국고채3년", "🛡️ 채권·안전자산"],
  ["302190", "TIGER 중장기국채", "🛡️ 채권·안전자산"],
  ["365780", "ACE 국고채10년", "🛡️ 채권·안전자산"],
  ["471230", "KODEX 국고채10년액티브", "🛡️ 채권·안전자산"],
  ["148070", "KIWOOM 국고채10년", "🛡️ 채권·안전자산"],
  ["439870", "KODEX 국고채30년액티브", "🛡️ 채권·안전자산"],
  ["385560", "RISE KIS국고채30년Enhanced", "🛡️ 채권·안전자산"],
  ["451530", "TIGER 국고채30년스트립액티브", "🛡️ 채권·안전자산"],
  ["453850", "ACE 미국30년국채액티브(H)", "채권·금"], ["304660", "KODEX 미국채울트라30년선물(H)", "채권·금"], ["411060", "ACE KRX금현물", "채권·금"]
];

// 한국 주식이 들어 있는 ETF는 탭에서 뺐어요. 네이버 국가별 비중·상위 구성종목으로 확인한 목록이에요(2026-12-22).
// 뺀 이유: 한국 테마(현대차·로봇·반도체·원자력 등), 구성종목에 삼성전자·SK하이닉스·안랩 등이 섞인 글로벌 ETF, 한국 주식 여부를 확인 못 한 합성(스왑) 글로벌 ETF
var KR_ETF_HAS_KOREAN = {"0148J0": 1, "0190C0": 1, "0204D0": 1, "0177X0": 1, "0035T0": 1, "157490": 1, "0155N0": 1, "0241R0": 1, "0105D0": 1, "471040": 1, "0185L0": 1, "0226G0": 1, "0093D0": 1, "445290": 1, "0207G0": 1, "469070": 1, "0101N0": 1, "487240": 1, "471990": 1, "471760": 1, "469150": 1, "395160": 1, "0093A0": 1, "0098F0": 1, "433500": 1, "421320": 1, "478150": 1, "455850": 1, "0167A0": 1, "442580": 1, "446770": 1, "442320": 1, "434730": 1, "472150": 1, "498410": 1, "069500": 1, "229200": 1, "091160": 1, "305720": 1, "473490": 1, "456600": 1, "466950": 1, "483340": 1, "483320": 1, "0190Y0": 1, "412770": 1, "490590": 1, "371450": 1, "276990": 1};
function _krEtfUsOnly() {
  var seen = {};
  return KR_ETFS.filter(function (e) {
    if (seen[e[0]] || KR_ETF_HAS_KOREAN[e[0]]) return false;
    seen[e[0]] = 1;
    return true;
  });
}

function getKrEtf(token) {
  if (!isRegistered(token)) return {ok: false};
  var cache = CacheService.getScriptCache(), hit = cache.get("kretf_v15");
  if (hit) { try { return JSON.parse(hit); } catch (e) {} }
  var resps;
  try {
    var LIST = _krEtfUsOnly();
    resps = _UFA(LIST.map(function (e) {
      return {url: "https://query1.finance.yahoo.com/v8/finance/chart/" + e[0] + ".KS?range=5y&interval=1d&events=div", muteHttpExceptions: true};
    }));
  } catch (e) { return {ok: false, msg: "ETF 데이터를 불러오지 못했어요"}; }
  var rows = [];
  LIST.forEach(function (e, i) {
    try {
      if (resps[i].getResponseCode() !== 200) return;
      var res = JSON.parse(resps[i].getContentText()).chart.result[0], q = res.indicators.quote[0], ts = res.timestamp || [];
      var c = [], v = [], t = [], A = {opens: [], highs: [], lows: [], closes: [], ts: []};
      for (var k = 0; k < ts.length; k++) if (q.close[k] != null) {
        c.push(q.close[k]); v.push(q.volume[k] || 0); t.push(ts[k]);
        if (q.open[k] != null && q.high[k] != null && q.low[k] != null) { A.opens.push(q.open[k]); A.highs.push(q.high[k]); A.lows.push(q.low[k]); A.closes.push(q.close[k]); A.ts.push(ts[k]); }
      }
      var sgAge = -1, sgHold = 0;                                                  // 하이킨아시 일봉 매수 신호: 마지막 매수가 며칠 전인지(거래일), 지금 보유 구간인지
      try { var dd0 = {closes: A.closes, opens: A.opens, highs: A.highs, lows: A.lows}, fl0 = haSignalFlags(dd0, calculateHeikinAshi_GAS(dd0)), nA = A.closes.length, lb = -1;
        for (var q0 = 0; q0 < nA; q0++) if (fl0.buy[q0]) lb = q0;
        sgHold = fl0.holding ? 1 : 0; if (lb >= 0 && fl0.holding) sgAge = nA - 1 - lb; } catch (e0) {}
      var mbv = _haMonthBear(A);                                                  // 월봉 하이킨아시 음봉이면 1 (모든 추천에서 제외하는 기준)
      if (c.length > 252) { c = c.slice(-252); v = v.slice(-252); t = t.slice(-252); }
      var n = c.length; if (n < 70) return;
      var p = c[n - 1], r = function (d) { return n > d ? Number(((p / c[n - 1 - d] - 1) * 100).toFixed(1)) : null; };
      var hi = 0; for (var j = 0; j < n; j++) if (c[j] > hi) hi = c[j];
      var vs200 = null; if (n >= 200) { var s = 0; for (j = n - 200; j < n; j++) s += c[j]; vs200 = Number(((p / (s / 200) - 1) * 100).toFixed(1)); }
      var div = 0, cut = t[n - 1] - 365 * 86400, dv = (res.events && res.events.dividends) || {};
      Object.keys(dv).forEach(function (kk) { if (dv[kk].date >= cut) div += dv[kk].amount; });
      var tv = 0; for (j = n - 20; j < n; j++) tv += c[j] * v[j];
      rows.push({s: e[0] + ".KS", n: e[1], g: e[2], mb: mbv, sa: sgAge, p: Math.round(p), m1: r(21), m3: r(63), y1: r(Math.min(n - 1, 250)), v200: vs200, dd: Number(((p / hi - 1) * 100).toFixed(1)),
        dy: Number((div / p * 100).toFixed(1)), tv: Math.round(tv / 20 / 1e8)});
    } catch (err) {}
  });
  if (!rows.length) return {ok: false, msg: "ETF 데이터를 불러오지 못했어요"};
  var out = {ok: true, rows: rows, at: _FD(new Date(), "Asia/Seoul", "MM/dd HH:mm")};
  try { cache.put("kretf_v15", JSON.stringify(out), 7200); } catch (e) {}
  return out;
}


// ETF 구성종목 상위 10개 (네이버 증권 etfAnalysis). 6시간 저장
function getEtfHold(token, sym) {
  if (!isRegistered(token)) return {ok: false};
  var code = String(sym || "").toUpperCase().replace(/\.(KS|KQ)$/, "");
  if (!/^[0-9A-Z]{6}$/.test(code)) return {ok: false, msg: "코드 형식 아님"};
  var cache = CacheService.getScriptCache(), key = "etfh1_" + code, hit = cache.get(key);
  if (hit) { try { return JSON.parse(hit); } catch (e) {} }
  var out = {ok: false};
  try {
    var r = UrlFetchApp.fetch("https://m.stock.naver.com/api/stock/" + code + "/etfAnalysis", {muteHttpExceptions: true, headers: {"User-Agent": "Mozilla/5.0"}});
    if (r.getResponseCode() === 200) {
      var j = JSON.parse(r.getContentText()), top = (j.etfTop10MajorConstituentAssets || []).map(function (x) { return {n: x.itemName, w: x.etfWeight, c: x.itemCode}; });
      if (top.length) out = {ok: true, name: j.itemName, idx: j.etfBaseIndex || "", fee: j.totalFee, top: top};
    }
  } catch (e) {}
  try { cache.put(key, JSON.stringify(out), out.ok ? 21600 : 600); } catch (e) {}
  return out;
}
