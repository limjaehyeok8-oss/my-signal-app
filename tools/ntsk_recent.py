# NTSK 최근 캔들·추세 정리 (정보 제공용)
import yfinance as yf, numpy as np, pandas as pd, warnings
warnings.filterwarnings("ignore")
x = yf.download("NTSK", period="6mo", interval="1d", auto_adjust=True, progress=False)
x.columns = [c[0] if isinstance(c, tuple) else c for c in x.columns]
x = x.dropna(); c = x["Close"].values; o = x["Open"].values; h = x["High"].values; l = x["Low"].values; v = x["Volume"].values; n = len(c)
sm = np.full(n, np.nan); sm[6] = c[:7].mean()
for i in range(7, n): sm[i] = (sm[i-1]*6 + c[i])/7
ma20 = pd.Series(c).rolling(20).mean().values; va20 = pd.Series(v).rolling(20).mean().values
print("봉 수:", n, "(일목구름은 78봉 이상 필요)")
print("날짜        시가   고가   저가   종가  등락%  몸통%  위꼬리% 아래꼬리%  거래량/20일평균  7SMMA  20선")
for i in range(n-10, n):
    rg = h[i]-l[i] or 1e-9; body = abs(c[i]-o[i]); uw = h[i]-max(c[i], o[i]); lw = min(c[i], o[i])-l[i]
    print("%s %6.2f %6.2f %6.2f %6.2f %+5.1f %5.0f %6.0f %7.0f %10.2f %9.2f %6.2f" % (x.index[i].strftime("%m-%d"), o[i], h[i], l[i], c[i], (c[i]/c[i-1]-1)*100, body/rg*100, uw/rg*100, lw/rg*100, v[i]/va20[i], sm[i], ma20[i]))
print("5일 수익률 %+.1f%% · 10일 %+.1f%% · 20일 %+.1f%%" % ((c[-1]/c[-6]-1)*100, (c[-1]/c[-11]-1)*100, (c[-1]/c[-21]-1)*100))
print("최근 5일 양봉 %d개 · 음봉 %d개 · 고점 %.2f 저점 %.2f · 종가 위치(5일 범위) %.0f%%" % (sum(c[-5:] >= o[-5:]), sum(c[-5:] < o[-5:]), h[-5:].max(), l[-5:].min(), (c[-1]-l[-5:].min())/(h[-5:].max()-l[-5:].min())*100))
print("7SMMA 위 연속 %d일 · 종가-7SMMA %+.1f%% · 종가-20선 %+.1f%%" % (next((k for k in range(n) if c[-1-k] <= sm[-1-k]), n), (c[-1]/sm[-1]-1)*100, (c[-1]/ma20[-1]-1)*100))
