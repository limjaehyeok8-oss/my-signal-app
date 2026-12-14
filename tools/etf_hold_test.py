import yfinance as yf
for t in ["SOXX","QQQ","ARKK","BOTZ","0148J0.KS","0038A0.KS","418670.KS","481180.KS","445290.KS","069500.KS","TIGER"]:
    try:
        tk = yf.Ticker(t)
        th = tk.funds_data.top_holdings
        print(t, "OK" if th is not None and len(th) else "EMPTY", (th.head(4).reset_index().values.tolist() if th is not None and len(th) else ""))
    except Exception as e:
        print(t, "ERR", repr(e)[:120])
