import yfinance as yf
for t in ["XLC","XLY","XBI","ITA","XLP","SPY"]:
    d = yf.download(t, period="1y", auto_adjust=True, progress=False); d.columns = [x[0] if isinstance(x, tuple) else x for x in d.columns]
    c = d["Close"].dropna().values
    print(f"{t}: 1주 {(c[-1]/c[-6]-1)*100:+.1f}% | 1달 {(c[-1]/c[-22]-1)*100:+.1f}% | 3달 {(c[-1]/c[-64]-1)*100:+.1f}%")
