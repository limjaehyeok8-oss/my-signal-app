# 아무 날에나 사서 N거래일 보유한 성적 — 한국 ETF가 아닌 다른 종목군(미국 S&P500 전체, 미국 ETF·대형주)으로도 같은지 확인
import re, warnings, io, yfinance as yf, pandas as pd, numpy as np, urllib.request
warnings.filterwarnings("ignore")
HOLD = [20, 60, 120, 250]
def stats(name, tick, start="2005-01-01"):
    R = {H: [] for H in HOLD}; ok = 0
    for i in range(0, len(tick), 40):
        part = tick[i:i + 40]
        try: d = yf.download(part, start=start, auto_adjust=True, progress=False, group_by="ticker", threads=True)
        except Exception: continue
        for t in part:
            try: c = d[t]["Close"].dropna() if len(part) > 1 else d["Close"].dropna()
            except Exception: continue
            if len(c) < 400: continue
            ok += 1; v = c.values.astype(float)
            for H in HOLD:
                r = v[H:] / v[:-H] - 1; R[H].append(r)
    print("\n[%s] 종목 %d개 · 아무 날 종가에 사서 N거래일 뒤 종가에 팔기 (분배금·분할 반영)" % (name, ok))
    for H in HOLD:
        if not R[H]: continue
        r = np.concatenate(R[H]) * 100
        print("  보유 %3d거래일(약 %2d개월) 표본 %8d · 승률 %4.1f%% · 평균 %+6.2f%% · 중앙 %+6.2f%% · 하위10%% %+6.1f%% · 최악 %+6.1f%%" % (H, round(H / 21), len(r), (r > 0).mean() * 100, r.mean(), np.median(r), np.percentile(r, 10), r.min()))
try:
    req = urllib.request.Request("https://en.wikipedia.org/wiki/List_of_S%26P_500_companies", headers={"User-Agent": "Mozilla/5.0"})
    sp = pd.read_html(io.StringIO(urllib.request.urlopen(req).read().decode()))[0]["Symbol"].str.replace(".", "-", regex=False).tolist()
    stats("미국 S&P500 전체(현재 구성종목)", sp)
except Exception as e: print("S&P500 목록 실패", e)
etf = ["SPY","QQQ","IWM","DIA","SMH","XLF","XLE","XLV","XLK","XLI","XLP","XLY","XLU","XLB","GLD","SLV","TLT","IEF","LQD","HYG","EEM","EFA","VNQ","XBI","ARKK","KWEB","FXI","EWJ","EWY","EWZ","USO","UNG","DBC","VTI","VOO","IVV"]
stats("미국 대표 ETF", etf)
