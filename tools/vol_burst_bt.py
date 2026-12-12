# 영상 속 조건 검증: 최근 한 달 거래량이 직전 3개월 평균의 3배 이상 + 한 달 상승 3% 미만 → 이후 수익률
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
        if len(df) < 600: continue
        c = df["Close"].values; v = df["Volume"].values.astype(float); lo = df["Low"].values
    except Exception:
        continue
    n = len(c)
    vs = pd.Series(v)
    v20 = vs.rolling(20).mean().values
    base = vs.shift(21).rolling(60).mean().values
    last = {"A": -99, "B": -99, "C": -99}
    for t in range(100, n-61):
        r20 = c[t]/c[t-20]-1
        ratio = v20[t]/base[t] if base[t] and base[t] > 0 else 0
        for h in H:
            if t % 5 == 0: add("전체", h, (c[t+h]/c[t]-1)*100, (np.min(lo[t+1:t+h+1])/c[t]-1)*100)
        grp = []
        if ratio >= 3 and r20 < 0.03: grp.append("A")
        if ratio >= 3 and abs(r20) <= 0.03: grp.append("B")
        if ratio >= 3 and r20 >= 0.03: grp.append("C")
        for g in grp:
            if t - last[g] < 20: continue
            last[g] = t
            for h in H: add(g, h, (c[t+h]/c[t]-1)*100, (np.min(lo[t+1:t+h+1])/c[t]-1)*100)
names = {"전체": "아무 날(비교)", "A": "A 거래량3배↑ & 한달 상승<3% (영상 조건)", "B": "B 거래량3배↑ & 한달 ±3% 이내", "C": "C 거래량3배↑ & 한달 +3%↑ 급등"}
print("거래일 20/40/60일 ≈ 4/8/12주 뒤 수익률 (이벤트는 20거래일 안 연달아 뜬 건 첫 번째만)\n")
for g in ("전체", "A", "B", "C"):
    print(names[g])
    for h in H:
        xs = [a for a, b in R.get((g, h), [])]
        dd = [b for a, b in R.get((g, h), [])]
        print(f"  {h:2d}일 뒤 " + stats(xs) + (f" | 중간에 -15%↓ 찍은 비율 {100*(np.array(dd)<=-15).mean():4.1f}%" if dd else ""))
    print()
