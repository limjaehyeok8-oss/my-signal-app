# 코인 1시간봉: 볼밴 수축 + 7SMMA·중단선 돌파 실패 반복 뒤 (정보 제공용). yfinance 1시간봉은 최근 약 2년만 제공
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
C = "BTC-USD ETH-USD BNB-USD XRP-USD SOL-USD ADA-USD DOGE-USD AVAX-USD LINK-USD LTC-USD TRX-USD DOT-USD BCH-USD ETC-USD ATOM-USD".split()
def smma(c, n=7):
    r = np.full(len(c), np.nan); r[n-1] = c[:n].mean()
    for i in range(n, len(c)): r[i] = (r[i-1]*(n-1)+c[i])/n
    return r
HS = (24, 48); S = {}
def add(k, h, r, dd): S.setdefault((k, h), []).append((r, dd))
for t in C:
    try: x = yf.download(t, period="730d", interval="1h", auto_adjust=True, progress=False).dropna()
    except Exception: continue
    if len(x) < 1000: continue
    c = x["Close"].values.ravel(); h = x["High"].values.ravel(); l = x["Low"].values.ravel(); n = len(c)
    s_ = pd.Series(c); mid = s_.rolling(20).mean().values; sd = s_.rolling(20).std().values; bw = 4*sd/mid
    sm = smma(c); q20 = pd.Series(bw).rolling(240).quantile(0.2).values; last = -99; lastb = -99
    for j in range(260, n-50):
        if np.isnan(q20[j]) or np.isnan(sm[j]): continue
        for H in HS:
            if j % 6 == 0: add("평소(아무 시각)", H, (c[j+H]/c[j]-1)*100, (c[j+1:j+H+1].min()/c[j]-1)*100)
        sq = bw[j] <= q20[j]
        a = j-9; side = c[a:j+1] > sm[a:j+1]; cross = int(np.sum(side[1:] != side[:-1]))
        fail = (c[a:j+1] < mid[a:j+1]*1.0).sum() >= 6 and h[a:j+1].max() >= mid[a:j+1].max() and c[j] < mid[j]   # 중단선 위로 올라가려다 못 넘고 아래 머무름
        if sq and cross >= 3 and fail and j-last >= 10:
            last = j
            for H in HS: add("볼밴 수축 + 7SMMA 3회↑ 교차 + 중단선 못 넘음", H, (c[j+H]/c[j]-1)*100, (c[j+1:j+H+1].min()/c[j]-1)*100)
        if sq and j-lastb >= 10 and j > 0 and c[j] < min(l[j-10:j]):
            lastb = j
            for H in HS: add("볼밴 수축 중 10봉 저점 이탈", H, (c[j+H]/c[j]-1)*100, (c[j+1:j+H+1].min()/c[j]-1)*100)
print("코인 1시간봉(최근 약 2년, 15종) · 신호 뒤 24·48시간")
for (k, H) in sorted(S):
    a = np.array(S[(k, H)]); r, dd = a[:,0], a[:,1]
    print("%-44s %2dh n=%5d | 오름 %.1f%% 중앙 %+.2f%% | 최저 낙폭 중앙 %.1f%% | -3%%↓ %.0f%% -5%%↓ %.0f%% -10%%↓ %.0f%%" % (k, H, len(r), (r>0).mean()*100, np.median(r), np.median(dd), (dd<=-3).mean()*100, (dd<=-5).mean()*100, (dd<=-10).mean()*100))
