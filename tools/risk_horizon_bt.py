# 큰 하락 위험 점수 모델 (20일 안에 종가 기준 -10% 이하 닿을 확률) 학습·검증 (정보 제공용)
import yfinance as yf, pandas as pd, numpy as np, json, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
NAMES = ["g20","g7","sl7","bw","cloudpos","thick","r5","r20","vr","rsi","dh","atr"]
rows, dates = [], []
def rsi14(c):
    d = np.diff(c, prepend=c[0]); up = np.where(d > 0, d, 0); dn = np.where(d < 0, -d, 0)
    au = pd.Series(up).ewm(alpha=1/14, adjust=False).mean().values; ad = pd.Series(dn).ewm(alpha=1/14, adjust=False).mean().values
    return 100 - 100/(1 + au/np.where(ad == 0, 1e-9, ad))
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["High","Low","Close","Volume"]); x = x[x.index.year >= 1995]
            if len(x) < 700: continue
        except Exception: continue
        h, l, c, v = x["High"], x["Low"], x["Close"], x["Volume"]; cv, hv, lv, vv = c.values, h.values, l.values, v.values; n = len(cv)
        sm = np.full(n, np.nan); sm[6] = cv[:7].mean()
        for k in range(7, n): sm[k] = (sm[k-1]*6 + cv[k])/7
        ma20 = c.rolling(20).mean().values; sd20 = c.rolling(20).std().values
        A = (((h.rolling(9).max()+l.rolling(9).min())/2 + (h.rolling(26).max()+l.rolling(26).min())/2)/2).shift(26).values; B = ((h.rolling(52).max()+l.rolling(52).min())/2).shift(26).values
        va = v.rolling(20).mean().values; rs = rsi14(cv); hi252 = h.rolling(252).max().values; atr = ((h-l)/c).rolling(20).mean().values; idx = x.index
        for j in range(260, n-61, 3):
            if np.isnan(A[j]) or np.isnan(B[j]) or np.isnan(sm[j-3]) or va[j] <= 0: continue
            top, bot = max(A[j], B[j]), min(A[j], B[j])
            cp = (cv[j]-top)/cv[j] if cv[j] > top else (cv[j]-bot)/cv[j] if cv[j] < bot else 0.0
            y = [float(cv[j+5] > cv[j]), float(cv[j+20] > cv[j]), float(cv[j+60] > cv[j]) if j+60 < n else np.nan, float(cv[j+1:j+21].max()/cv[j]-1 >= 0.10)]
            rows.append([cv[j]/ma20[j]-1, cv[j]/sm[j]-1, sm[j]/sm[j-3]-1, 4*sd20[j]/ma20[j], cp, (top-bot)/cv[j], cv[j]/cv[j-5]-1, cv[j]/cv[j-20]-1, vv[j]/va[j], rs[j], cv[j]/hi252[j]-1, atr[j]] + y); dates.append(idx[j])
X = np.array(rows); Y = X[:,-4:]; X = X[:,:-4]; D = pd.DatetimeIndex(dates)
tr = D < "2016-01-01"; va_ = (D >= "2016-01-01") & (D < "2021-01-01"); te = D >= "2021-01-01"
lo, hi = np.percentile(X[tr], 1, axis=0), np.percentile(X[tr], 99, axis=0); Xc = np.clip(X, lo, hi); mu, sdv = Xc[tr].mean(0), Xc[tr].std(0) + 1e-9; Z = (Xc-mu)/sdv
def fit(Z, y, lam=5.0, it=30):
    Zb = np.c_[np.ones(len(Z)), Z]; w = np.zeros(Zb.shape[1]); R = np.eye(len(w))*lam; R[0,0] = 0
    for _ in range(it):
        p = 1/(1+np.exp(-Zb@w)); g = Zb.T@(p-y) + R@w; H = (Zb*(p*(1-p))[:,None]).T@Zb + R + 1e-6*np.eye(len(w)); w -= np.linalg.solve(H, g)
    return w
def pred(Z, w): return 1/(1+np.exp(-(np.c_[np.ones(len(Z)), Z]@w)))
def auc(p, y):
    r = pd.Series(p).rank().values; n1 = y.sum(); n0 = len(y)-n1; return (r[y == 1].sum() - n1*(n1+1)/2)/(n1*n0)
for k, nm in enumerate(["단기: 5일 뒤 오름", "중기: 20일 뒤 오름", "장기: 60일 뒤 오름", "20일 안 +10% 닿음"]):
    ok = ~np.isnan(Y[:,k]); a = tr & ok; b = te & ok; w = fit(Z[a], Y[a,k]); p = pred(Z[b], w); q = pd.qcut(p, 10, labels=False, duplicates="drop")
    print("%-18s 테스트 AUC %.3f | 기준 %.1f%% | 점수 10분위별 실제 비율: %s" % (nm, auc(p, Y[b,k]), Y[b,k].mean()*100, " ".join("%.0f" % (Y[b,k][q == j].mean()*100) for j in range(10))))
