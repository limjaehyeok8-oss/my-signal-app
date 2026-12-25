# RBLX 일봉·주봉 데이터 (7일선 타기, 주봉 돌파 확인용). 정보 제공용
import yfinance as yf, pandas as pd, json, warnings
warnings.filterwarnings("ignore")
x = yf.download("RBLX", period="3y", interval="1d", auto_adjust=True, progress=False)
if isinstance(x.columns, pd.MultiIndex): x.columns = x.columns.get_level_values(0)
x = x.dropna(subset=["Close"])
d = x.copy(); d["m7"] = d.Close.rolling(7).mean(); d["m20"] = d.Close.rolling(20).mean(); d["m200"] = d.Close.rolling(200).mean()
w = x.resample("W-FRI").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
w["m10"] = w.Close.rolling(10).mean(); w["m20"] = w.Close.rolling(20).mean(); w["m40"] = w.Close.rolling(40).mean(); w["hh26"] = w.High.rolling(26).max().shift(1); w["hh52"] = w.High.rolling(52).max().shift(1)
r = lambda v: None if pd.isna(v) else round(float(v), 2)
dd = [{"d": i.strftime("%Y-%m-%d"), "o": r(a.Open), "h": r(a.High), "l": r(a.Low), "c": r(a.Close), "m7": r(a.m7), "m20": r(a.m20), "m200": r(a.m200)} for i, a in d.iloc[-260:].iterrows()]
ww = [{"d": i.strftime("%Y-%m-%d"), "o": r(a.Open), "h": r(a.High), "l": r(a.Low), "c": r(a.Close), "m10": r(a.m10), "m20": r(a.m20), "m40": r(a.m40), "hh26": r(a.hh26), "hh52": r(a.hh52)} for i, a in w.iloc[-110:].iterrows()]
print(json.dumps({"daily": dd, "weekly": ww}))
