# 눌림 매수에서 횡보(잦은 whipsaw) 거르는 필터 비교 (정보 제공용)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
FEE = 0.0025
R = {}
def rec(k, e, ex, o, c):
    px0 = o[e]; px1 = o[ex] if ex < len(o) else c[-1]
    R.setdefault(k, []).append(((px1/px0*(1-FEE)*(1-FEE)-1)*100, (c[e:min(ex, len(c)-1)+1].min()/px0-1)*100, ex-e))
def adx14(h, l, c, n=14):
    up = np.diff(h, prepend=h[0]); dn = -np.diff(l, prepend=l[0]); pdm = np.where((up > dn) & (up > 0), up, 0.0); mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h-l, np.maximum(abs(h-pc), abs(l-pc))); a = 1/n
    atr = pd.Series(tr).ewm(alpha=a, adjust=False).mean().values; p = 100*pd.Series(pdm).ewm(alpha=a, adjust=False).mean().values/atr; m = 100*pd.Series(mdm).ewm(alpha=a, adjust=False).mean().values/atr
    dx = 100*abs(p-m)/np.where(p+m == 0, 1, p+m); return pd.Series(dx).ewm(alpha=a, adjust=False).mean().values
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Open","High","Low","Close"]); x = x[x.index.year >= 1995]
            if len(x) < 500: continue
        except Exception: continue
        o, h, l, c = [x[k].values for k in ("Open","High","Low","Close")]; n = len(c)
        s = pd.Series(c); m20 = s.rolling(20).mean().values; m200 = s.rolling(200).mean().values
        sl = np.full(n, np.nan); sl[24:] = m20[24:]/s.shift(5).rolling(20).mean().values[24:]*100-100
        ax = adx14(h, l, c)
        pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h-l, np.maximum(abs(h-pc), abs(l-pc)))
        def chop(N):
            st = pd.Series(tr).rolling(N).sum().values; hh = pd.Series(h).rolling(N).max().values; ll = pd.Series(l).rolling(N).min().values
            return 100*np.log10(st/(hh-ll))/np.log10(N)
        ch14 = chop(14); ch30 = chop(30)
        er = np.full(n, np.nan)
        for j in range(60, n): er[j] = abs(c[j]-c[j-60])/max(np.abs(np.diff(c[j-60:j+1])).sum(), 1e-9)
        up20 = c > m20; crosses = np.zeros(n)
        cr = (up20[1:] != up20[:-1]).astype(int); cs = np.r_[0, np.cumsum(cr)]
        for j in range(30, n): crosses[j] = cs[j]-cs[j-30]
        prev = []; j = 225
        while j < n-2:
            if sl[j] >= 1 and sl[j-1] < 1 and c[j] > m200[j] and m200[j] > m200[j-20]:
                k = j+1
                while k < n-1 and not (sl[k] < 0): k += 1
                ex = min(k+1, n-1)
                nprev = sum(1 for q in prev if j-q <= 90)   # 최근 90일 안에 끝난 눌림 거래 수 (잦으면 횡보)
                flags = {"기준(필터 없음)": True, "CHOP(14) 61.8 넘으면 제외": ch14[j] <= 61.8, "CHOP(30) 55 넘으면 제외": ch30[j] <= 55, "ADX 20 미만이면 제외": ax[j] >= 20,
                         "60일 효율비 0.20 미만이면 제외": er[j] >= 0.20, "60일 효율비 0.30 미만이면 제외": er[j] >= 0.30, "최근 30일 20선 3번↑ 넘나들면 제외": crosses[j] < 3,
                         "최근 90일 눌림 거래 2번↑이면 제외 (신호 잦음)": nprev < 2, "최근 90일 눌림 거래 1번↑이면 제외": nprev < 1,
                         "ADX20↑ + 신호 잦음 제외": ax[j] >= 20 and nprev < 2}
                for nm, ok in flags.items():
                    if ok: rec(nm, j+1, ex, o, c)
                prev.append(ex); j = max(k+1, j+1)
            else: j += 1
print("눌림 매수(20선 기울기 +1% 첫날, 200일선 위·우상향) → 20선 기울기 마이너스 매도, 128종목, 수수료 0.25%씩")
base = np.array(R["기준(필터 없음)"])[:,0]
for k in R:
    a = np.array(R[k]); r = a[:,0]; w = r[r>0]; ls = r[r<=0]
    print("%-40s n=%5d (%3.0f%%) | 승률 %.1f%% 평균 %+.2f%% 중앙 %+.2f%% | 이긴 %+.1f%% 진 %+.1f%% | -10%%↓ %.0f%% | 20일 이내 손절성(보유≤10일 손실) %.0f%%" % (k, len(a), len(a)/len(base)*100, (r>0).mean()*100, r.mean(), np.median(r), w.mean(), ls.mean(), (a[:,1]<=-10).mean()*100, ((a[:,2]<=10)&(r<=0)).mean()*100))
