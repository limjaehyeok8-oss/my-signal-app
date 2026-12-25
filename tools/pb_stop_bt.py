# 지금 눌림 매수 규칙을 과거 차트에 적용한 사례 (횡보 필터 통과 vs 걸러진 것) → 앱 '백테스트' 탭에서 5개씩 확인. 정보 제공용
import yfinance as yf, pandas as pd, numpy as np, json, warnings
warnings.filterwarnings("ignore")
T_RAW = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX"""
T = T_RAW.split()
FEE = 0.0025
LINES = [ln.split() for ln in T_RAW.split("\n")]
SEC = {}
NAMES = ["기술·반도체", "금융", "헬스케어", "소비·통신", "에너지·산업", "소재·리츠·유틸", "고변동 성장주"]
for gi, ln in enumerate(LINES):
    for t_ in ln: SEC[t_] = NAMES[gi] if gi < len(NAMES) else "기타"

GROWTH = set(LINES[-1])
CFG = [("55일 저가 (손절 없음)", None, None), ("55일 저가 + 손절 -8% (종가)", 8, "c"), ("55일 저가 + 손절 -10% (종가)", 10, "c"), ("55일 저가 + 손절 -12% (종가)", 12, "c"), ("55일 저가 + 손절 -15% (종가)", 15, "c"),
       ("55일 저가 + 손절 -10% (주문 체결)", 10, "o"), ("55일 저가 + 손절 -15% (주문 체결)", 15, "o"), ("50선 이탈", "m50", None), ("기울기<0 (현재)", "sl", None)]
res = {cf[0]: [] for cf in CFG}
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Open","High","Low","Close"]); x = x[x.index.year >= 2015]
            if len(x) < 600: continue
        except Exception: continue
        o, h, l, c = [x[k].values for k in ("Open","High","Low","Close")]; n = len(c); s = pd.Series(c)
        m20 = s.rolling(20).mean().values; m50 = s.rolling(50).mean().values; m200 = s.rolling(200).mean().values
        sl = np.full(n, np.nan); sl[24:] = m20[24:]/s.shift(5).rolling(20).mean().values[24:]*100-100
        pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h-l, np.maximum(abs(h-pc), abs(l-pc)))
        st = pd.Series(tr).rolling(30).sum().values; hh = pd.Series(h).rolling(30).max().values; ll = pd.Series(l).rolling(30).min().values
        chop = 100*np.log10(st/(hh-ll))/np.log10(30); lo55 = pd.Series(l).rolling(55).min().shift(1).values
        ly = np.log(c); w = np.arange(130)-64.5; t130 = np.full(n, np.nan); t130[129:] = np.convolve(ly, w[::-1], "valid")/np.sum(w**2)*252*100
        bx = np.full(n, np.nan); bx[249:] = (pd.Series(h).rolling(250).max().values[249:]/pd.Series(l).rolling(250).min().values[249:]-1)*100
        ent = np.zeros(n, bool); ent[1:] = (sl[1:] >= 1) & (sl[:-1] < 1); ent &= (c > m200) & (chop <= 50) & (t130 >= 10) & (bx >= 60); ent[20:] &= (m200[20:] > m200[:-20])
        for name, par, mode in CFG:
            j = 255
            while j < n-2:
                if not ent[j]: j += 1; continue
                e0 = j+1; ep = o[e0]; k = e0; done = False; xp = None
                while k < n-1:
                    if par is not None and isinstance(par, (int, float)) and mode == "o" and l[k] <= ep*(1-par/100):
                        xp = min(o[k], ep*(1-par/100)); done = True; break
                    if par is not None and isinstance(par, (int, float)) and mode == "c" and c[k] <= ep*(1-par/100): done = True; break
                    if par == "m50": stp = c[k] < m50[k]
                    elif par == "sl": stp = sl[k] < 0
                    else: stp = c[k] < lo55[k]
                    if stp: done = True; break
                    k += 1
                if done:
                    xi = k if xp is not None else min(k+1, n-1)
                    px = xp if xp is not None else o[xi]
                    res[name].append((float((px/ep*(1-FEE)**2-1)*100), int(xi-e0), t in GROWTH))
                j = max(k+1, j+1)
print("고변동 성장주 종목:", " ".join(sorted(GROWTH)))
for name, par, mode in CFG:
    v = res[name]; r = np.array([a for a, b, g in v]); hd = np.array([b for a, b, g in v]); g = np.array([x for a, b, x in v])
    def stat(wt, lab):
        W = wt; tot = W.sum(); avg = (r*W).sum()/tot; big = ((r <= -10)*W).sum()/tot*100
        return {lab: {"n": round(float(tot)), "평균": round(float(avg), 1), "합계": round(float((r*W).sum())), "큰손실": round(float(big), 1), "큰이익30": round(float(((r >= 30)*W).sum()/tot*100), 1)}}
    out = {"방식": name, "보유": round(float(hd.mean()))}
    out.update(stat(np.ones(len(r)), "전체")); out.update(stat(np.where(g, 0.5, 1.0), "성장주 반값")); out.update(stat(np.where(g, 0.0, 1.0), "성장주 제외"))
    gg = r[g]; out["성장주만"] = {"n": int(g.sum()), "평균": round(float(gg.mean()), 1), "큰손실": round(float((gg <= -10).mean()*100), 1)}
    print(json.dumps(out, ensure_ascii=False))
