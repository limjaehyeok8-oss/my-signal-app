# [무효 이후+다이버전스] 단기 매수구간(거래량 터진 하단 이탈 봉) 이후 상태별 성과 (정보 제공용)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()

H = 20
S = {}
def add(k, r, dd): S.setdefault(k, []).append((r, dd))
def rsi(c, n=14):
    d = np.diff(c, prepend=c[0]); up = np.where(d > 0, d, 0); dn = np.where(d < 0, -d, 0)
    au = pd.Series(up).ewm(alpha=1/n, adjust=False).mean().values; ad = pd.Series(dn).ewm(alpha=1/n, adjust=False).mean().values
    return 100 - 100/(1 + au/np.where(ad == 0, 1e-9, ad))
def smma(c, n=7):
    r = np.full(len(c), np.nan); r[n-1] = c[:n].mean()
    for i in range(n, len(c)): r[i] = (r[i-1]*(n-1)+c[i])/n
    return r
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Open","High","Low","Close","Volume"]); x = x[x.index.year >= 1990]
            if len(x) < 400: continue
        except Exception: continue
        h, l, c, v = [x[k].values for k in ("High","Low","Close","Volume")]; n = len(c)
        s_ = pd.Series(c); mid = s_.rolling(20).mean().values; sd = s_.rolling(20).std(ddof=0).values; lo = mid - 2*sd
        rs = rsi(c); sm = smma(c); last = -99
        for bi in range(130, n-90):
            w = v[bi-120:bi+1]
            if not (v[bi] >= np.percentile(w, 85) and v[bi] >= np.median(w)*1.4 and l[bi] <= lo[bi]): continue
            if bi-last < 20: continue
            last = bi; bot = l[bi]*0.9
            br = next((q for q in range(bi+1, bi+41) if c[q] < bot), None)          # 박스 아래 이탈일
            if br is None or br+H+1 >= n: continue
            # 이탈 후 25봉 안에 '새 저점 + RSI는 신호봉보다 높음(상승 다이버전스)' 이 처음 나온 날
            dv = next((q for q in range(br, min(n-H-2, br+25)) if l[q] < l[bi] and rs[q] > rs[bi] and rs[q] < 45), None)
            def rec(k, j):
                fut = c[j+1:j+H+1]; add(k, (fut[-1]/c[j]-1)*100, (fut.min()/c[j]-1)*100)
            rec("① 박스 이탈한 날(전체)", br)
            if dv is None: rec("② 이탈 + 다이버전스 없음(이탈 5일 뒤)", br+5)
            else:
                rec("③ 이탈 + 다이버전스 나온 날", dv)
                up = next((q for q in range(dv, min(n-H-2, dv+15)) if c[q] > sm[q] and not np.isnan(sm[q])), None)
                if up is not None: rec("④ ③ 뒤 7SMMA 위로 올라선 날", up)
print("박스 이탈 후 20일 (종가 기준) · 다이버전스 = 이탈 뒤 25봉 안에 새 저점 + RSI(14)가 신호봉보다 높고 45 미만")
for k in sorted(S):
    a = np.array(S[k]); r, dd = a[:,0], a[:,1]
    print("%-38s n=%5d | 오름 %.1f%% 중앙 %+.2f%% 평균 %+.2f%% | 20일 안 -5%%↓ %.0f%% -10%%↓ %.0f%% | 중앙 낙폭 %.1f%%" % (k, len(r), (r>0).mean()*100, np.median(r), r.mean(), (dd<=-5).mean()*100, (dd<=-10).mean()*100, np.median(dd)))
