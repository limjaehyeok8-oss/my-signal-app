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
spy = yf.download("SPY", period="max", interval="1d", auto_adjust=True, progress=False)
if isinstance(spy.columns, pd.MultiIndex): spy.columns = spy.columns.get_level_values(0)
sc = spy["Close"]; s200 = sc.rolling(200).mean(); s50 = sc.rolling(50).mean(); s63 = sc/sc.shift(63)-1
trades = []
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Open","High","Low","Close"]); x = x[x.index.year >= 2015]
            if len(x) < 600: continue
        except Exception: continue
        o, h, l, c = [x[k].values for k in ("Open","High","Low","Close")]; n = len(c); s = pd.Series(c); idx = x.index
        m20 = s.rolling(20).mean().values; m200 = s.rolling(200).mean().values
        sl = np.full(n, np.nan); sl[24:] = m20[24:]/s.shift(5).rolling(20).mean().values[24:]*100-100
        pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h-l, np.maximum(abs(h-pc), abs(l-pc)))
        st = pd.Series(tr).rolling(30).sum().values; hh = pd.Series(h).rolling(30).max().values; ll = pd.Series(l).rolling(30).min().values
        chop = 100*np.log10(st/(hh-ll))/np.log10(30); lo55 = pd.Series(l).rolling(55).min().shift(1).values
        ly = np.log(c); w = np.arange(130)-64.5; t130 = np.full(n, np.nan); t130[129:] = np.convolve(ly, w[::-1], "valid")/np.sum(w**2)*252*100
        bx = np.full(n, np.nan); bx[249:] = (pd.Series(h).rolling(250).max().values[249:]/pd.Series(l).rolling(250).min().values[249:]-1)*100
        hi250 = pd.Series(h).rolling(250).max().values
        j = 255
        while j < n-2:
            if not (sl[j] >= 1 and sl[j-1] < 1 and c[j] > m200[j] and m200[j] > m200[j-20] and chop[j] <= 50 and t130[j] >= 10 and bx[j] >= 60): j += 1; continue
            e0 = j+1; k = e0; done = False
            while k < n-1:
                if c[k] < lo55[k]: done = True; break
                k += 1
            xi = min(k+1, n-1)
            if done:
                d = idx[j]; sp = spy.index.searchsorted(d, side="right")-1
                trades.append({"t": t, "sec": SEC.get(t, "기타"), "d": d.strftime("%Y-%m-%d"), "y": d.year, "x": idx[xi].strftime("%Y-%m-%d"), "r": float((o[xi]/o[e0]*(1-FEE)**2-1)*100), "hold": int(xi-e0), "ab": float((c[j]/m20[j]-1)*100), "hi": float((c[j]/hi250[j]-1)*100), "bx": float(bx[j]), "spy200": bool(sc.iloc[sp] > s200.iloc[sp]), "spy63": float(s63.iloc[sp]*100)})
            j = max(xi, j+1)
df_ = pd.DataFrame(trades); df_["big"] = df_.r <= -10
def grp(col, label):
    g = df_.groupby(col).agg(n=("r", "size"), 평균=("r", "mean"), 큰손실비율=("big", "mean"), 큰손실평균=("r", lambda v: v[v <= -10].mean()), 합계=("r", "sum")).round(1)
    g["큰손실비율"] = (g["큰손실비율"]*100).round(1)
    print("##", label); print(g.to_string())
print("전체", len(df_), "큰손실", int(df_.big.sum()), "비율", round(float(df_.big.mean()*100), 1), "큰손실평균", round(float(df_[df_.big].r.mean()), 1))
grp("y", "매수 연도"); grp("sec", "섹터(내 종목 그룹)")
df_["시장"] = np.where(df_.spy200, "SPY 200선 위", "SPY 200선 아래"); grp("시장", "매수 당시 시장")
df_["시장3개월"] = pd.cut(df_.spy63, [-99, -5, 0, 5, 99], labels=["-5%이하", "-5~0", "0~5", "5%이상"]); grp("시장3개월", "SPY 최근 3개월 수익률")
df_["20선대비"] = pd.cut(df_.ab, [-99, 4, 8, 12, 99], labels=["~4%", "4~8%", "8~12%", "12%이상"]); grp("20선대비", "매수 시 20선 위 거리")
df_["1년고점대비"] = pd.cut(df_.hi, [-99, -15, -5, 0.01, 99], labels=["-15%이하", "-15~-5%", "-5~0%", "신고가"]); grp("1년고점대비", "매수 시 1년 고점 대비")
df_["보유"] = pd.cut(df_.hold, [0, 30, 90, 180, 9999], labels=["~30일", "30~90일", "90~180일", "180일+"]); grp("보유", "보유 기간")
w = df_[df_.big].groupby("t").agg(건=("r", "size"), 평균=("r", "mean")).sort_values("건", ascending=False).head(12).round(1); print("## 큰손실이 잦은 종목"); print(w.to_string())
print("## 최악 12건"); print(df_.sort_values("r").head(12)[["t", "d", "x", "r", "hold", "ab", "spy63"]].round(1).to_string())
