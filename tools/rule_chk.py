# 지정 종목이 현재 눌림 매수 규칙(4조건)을 통과하는지 확인. 정보 제공용
import yfinance as yf, numpy as np, pandas as pd, json, warnings
warnings.filterwarnings("ignore")
for t in ("GM",):
    x = yf.download(t, period="max", interval="1d", auto_adjust=True, progress=False)
    if isinstance(x.columns, pd.MultiIndex): x.columns = x.columns.get_level_values(0)
    x = x.dropna(subset=["Close", "High", "Low"]); n = len(x)
    if n < 230: print(json.dumps({"종목": t, "봉수": n, "결과": "데이터 부족(225봉 필요)"}, ensure_ascii=False)); continue
    c = x["Close"].values; h = x["High"].values; l = x["Low"].values; d = [i.strftime("%Y-%m-%d") for i in x.index]
    s = pd.Series(c); m20 = s.rolling(20).mean().values; m200 = s.rolling(200).mean().values
    sl = np.full(n, np.nan); sl[24:] = m20[24:]/s.shift(5).rolling(20).mean().values[24:]*100-100
    pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h-l, np.maximum(abs(h-pc), abs(l-pc))); st = pd.Series(tr).rolling(30).sum().values
    chop = 100*np.log10(st/(pd.Series(h).rolling(30).max().values-pd.Series(l).rolling(30).min().values))/np.log10(30)
    def trend(j, k): return float(np.polyfit(np.arange(k), np.log(c[j-k+1:j+1]), 1)[0]*252*100)
    out = {"종목": t, "봉수": n, "최근일": d[-1], "종가": round(float(c[-1]), 2)}
    j = n-1
    out["현재"] = {"20선기울기%": round(float(sl[j]), 2), "200선위": bool(c[j] > m200[j]), "200선우상향": bool(m200[j] > m200[j-20]), "횡보지수": round(float(chop[j]), 1), "6개월추세/년%": round(trend(j, 130)), "60일추세/년%": round(trend(j, 60)), "20선대비%": round(float((c[j]/m20[j]-1)*100), 1), "1년박스폭%": round(float((h[j-249:j+1].max()/l[j-249:j+1].min()-1)*100)), "1년수익률%": round(float((c[j]/c[j-250]-1)*100)), "6개월수익률%": round(float((c[j]/c[j-125]-1)*100))}
    sig = []
    for j in range(max(225, n-130), n):
        if sl[j] >= 1 and sl[j-1] < 1:
            t130 = trend(j, 130); t60 = trend(j, 60); ok1 = bool(c[j] > m200[j] and m200[j] > m200[j-20]); ok2 = bool(chop[j] <= 50); ok3 = bool(t130 >= 20)
            sig.append({"박스폭%": round(float((h[j-249:j+1].max()/l[j-249:j+1].min()-1)*100)), "날짜": d[j], "200선조건": ok1, "횡보지수": round(float(chop[j]), 1), "횡보통과": ok2, "6개월추세": round(t130), "추세통과": ok3, "60일추세": round(t60), "봇이삼": ok1 and ok2 and ok3})
    out["최근130일_신호"] = sig
    print(json.dumps(out, ensure_ascii=False))
