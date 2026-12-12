# 영상 속 조건 검증(낮은 가격대 횡보·매집 버전 포함): 최근 한 달 거래량이 직전 3개월 평균의 3배 이상 + 한 달 상승 3% 미만 → 이후 수익률
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()

H = [20, 40, 60]
def stats(v):
    v = np.array(v, float)
    if len(v) == 0: return "n=0"
    return f"n={len(v):6d} 평균 {v.mean():+5.1f}% 중앙 {np.median(v):+5.1f}% | 올라감(+3%↑) {100*(v>3).mean():4.1f}% 횡보 {100*(abs(v)<=3).mean():4.1f}% 내려감(-3%↓) {100*(v<-3).mean():4.1f}%"
R = {}
def add(g, h, x, dd):
    R.setdefault((g, h), []).append((x, dd))
for s in T:
    try:
        df = yf.download(s, period="max", interval="1d", auto_adjust=True, progress=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        df = df.dropna()
        if len(df) < 700: continue
        c = df["Close"].values; v = df["Volume"].values.astype(float); lo = df["Low"].values
    except Exception:
        continue
    n = len(c)
    vs = pd.Series(v); cs = pd.Series(c)
    v20 = vs.rolling(20).mean().values
    base = vs.shift(21).rolling(60).mean().values
    low250 = cs.rolling(250).min().values
    hi60 = cs.rolling(60).max().values; lo60 = cs.rolling(60).min().values
    last = {}
    for t in range(260, n-61):
        r20 = c[t]/c[t-20]-1
        ratio = v20[t]/base[t] if base[t] and base[t] > 0 else 0
        lowzone = c[t]/low250[t]-1 <= 0.20          # 1년 최저가에서 20% 이내(낮은 가격대)
        sideways = hi60[t]/lo60[t]-1 <= 0.25         # 최근 60일 위아래 25% 이내(횡보)
        conds = {"D0": lowzone, "E0": sideways, "F0": lowzone and sideways}
        for g, ok in conds.items():
            if ok and t % 5 == 0:
                for h in H: add(g, h, (c[t+h]/c[t]-1)*100, (np.min(lo[t+1:t+h+1])/c[t]-1)*100)
        if t % 5 == 0:
            for h in H: add("전체", h, (c[t+h]/c[t]-1)*100, (np.min(lo[t+1:t+h+1])/c[t]-1)*100)
        if not (ratio >= 3 and r20 < 0.03): continue
        grp = ["A"]
        if lowzone: grp.append("D")
        if sideways: grp.append("E")
        if lowzone and sideways: grp.append("F")
        for g in grp:
            if t - last.get(g, -99) < 20: continue
            last[g] = t
            for h in H: add(g, h, (c[t+h]/c[t]-1)*100, (np.min(lo[t+1:t+h+1])/c[t]-1)*100)
names = {"전체": "아무 날", "A": "A 거래량3배↑ & 한달 상승<3% (영상 조건, 위치 무관)",
         "D0": "D0 (비교) 아무 날인데 1년 최저가 +20% 이내", "D": "D A + 1년 최저가 +20% 이내(낮은 가격대)",
         "E0": "E0 (비교) 아무 날인데 60일 등락폭 25% 이내", "E": "E A + 60일 등락폭 25% 이내(횡보)",
         "F0": "F0 (비교) 아무 날인데 낮은 가격대 + 횡보", "F": "F A + 낮은 가격대 + 횡보(매집형)"}
print("거래일 20/40/60일 ≈ 4/8/12주 뒤 수익률 (연달아 뜬 건 20거래일 안 첫 번째만)\n")
for g in ("전체", "A", "D0", "D", "E0", "E", "F0", "F"):
    print(names[g])
    for h in H:
        xs = [a for a, b in R.get((g, h), [])]
        dd = [b for a, b in R.get((g, h), [])]
        print(f"  {h:2d}일 뒤 " + stats(xs) + (f" | 중간에 -15%↓ {100*(np.array(dd)<=-15).mean():4.1f}%" if dd else ""))
    print()
