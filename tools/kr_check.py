import yfinance as yf, warnings; warnings.filterwarnings("ignore")
L = "069500 229200 360750 133690 379800 379810 305720 091160 091230 396500 305540 371460 381170 381180 453810 195930 161510 102110 148020 277630 139260 244580 266420 091180 117700 132030 261240 304660 453850 458730 211560 305080 360200 402970 441680 426030 114800 252670 122630 233740".split()
for c in L:
    try:
        d = yf.download(c + ".KS", period="2y", auto_adjust=True, progress=False)
        d.columns = [x[0] if isinstance(x, tuple) else x for x in d.columns]
        n = len(d); last = float(d["Close"].iloc[-1]) if n else 0; vol = float(d["Volume"].tail(20).mean()) if n else 0
        nm = ""
        try: nm = yf.Ticker(c + ".KS").info.get("shortName", "")
        except Exception: pass
        print("KR", c, n, round(last), int(vol), nm)
    except Exception as e: print("KR", c, "ERR", str(e)[:40])
