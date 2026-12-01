import yfinance as yf, numpy as np
for t in ["RBLX","TTWO","DIS","CMCSA"]:
    d = yf.download(t, period="2y", auto_adjust=True, progress=False); d.columns = [x[0] if isinstance(x, tuple) else x for x in d.columns]
    c = d["Close"].dropna().values; v = d["Volume"].values; n = len(c); px = c[-1]
    ma200 = c[-200:].mean(); ma200_120 = c[-320:-120].mean(); slope = ma200 / ma200_120 - 1
    yr = px / c[-251] - 1; hi = c[-250:].max()
    print(f"{t}: 현재 {px:.1f} | 200일선 {ma200:.1f} ({'위' if px>=ma200 else '아래'} {(px/ma200-1)*100:+.1f}%) | 200일선 기울기(6개월) {slope*100:+.1f}% | 1년 {yr*100:+.0f}% | 고점대비 {(px/hi-1)*100:.0f}% | 1달 {(px/c[-22]-1)*100:+.1f}%")
