"""주봉·월봉에서 '볼린저 하단 이탈 / 거래량 큰 봉 하단 터치 / +반전 확인(종가>전 봉 고점)' 이 효과 있는지.
이벤트 A = 종가<하단 첫 봉, B = 거래량 상위15%·중앙값1.4배↑ 봉이 하단 터치. 매수 = 다음 봉 종가(즉시) vs 이벤트 뒤 N봉 안에 종가>전 봉 고점이 처음 나온 봉 종가(확인).
결과: h봉 뒤 승률·평균·중앙, 매수 뒤 추가 하락 중앙."""
import re, numpy as np, yfinance as yf
src = open("gs/Picks.gs", encoding="utf-8").read()
SYMS = sorted(set(re.findall(r'"([A-Z][A-Z0-9.\-]{0,6})"', src[src.index("var PICK_GROUPS"):src.index("var PICK_UNIVERSE")])))
LEV = {"NVDL","TQQQ","SOXL","TSLL","BITX","ETHU","LABU","SQQQ","UVXY","TSLQ","NVDQ","FNGU","CONL","MSTU","BULZ","TECL","UPRO","SPXL","YINN","KORU","NUGT","JNUG","DPST","WEBL","HIBL","FAS","TNA","URTY"}
CFG = {"주봉": dict(iv="1wk", win=52, h=13, cf=4, gap=4, minn=200), "월봉": dict(iv="1mo", win=36, h=6, cf=3, gap=3, minn=80)}
R = {(k, e, m): [] for k in CFG for e in "AB" for m in ("즉시", "반전확인")}
for k, cfg in CFG.items():
    for i in range(0, len(SYMS), 40):
        part = SYMS[i:i+40]
        try: df = yf.download(part, period="max", interval=cfg["iv"], auto_adjust=False, progress=False, group_by="ticker", threads=True)
        except Exception: continue
        for t in part:
            if t in LEV: continue
            try:
                x = df[t].dropna(subset=["Close", "Low", "High", "Open", "Volume"]); c = x["Close"].to_numpy(); l = x["Low"].to_numpy(); h = x["High"].to_numpy(); v = x["Volume"].to_numpy(); n = len(c)
                if n < cfg["minn"]: continue
                ma = np.array([c[j-19:j+1].mean() if j >= 19 else np.nan for j in range(n)]); sd = np.array([c[j-19:j+1].std() if j >= 19 else np.nan for j in range(n)]); lo = ma - 2*sd
                prev = False; lastA = lastB = -99; W = cfg["win"]; H = cfg["h"]
                for j in range(W, n - H - cfg["cf"] - 2):
                    bl = lo[j] > 0 and c[j] < lo[j]; evs = []
                    if bl and not prev and j - lastA >= cfg["gap"]: evs.append("A"); lastA = j
                    prev = bl
                    w = v[j-W+1:j+1]
                    if lo[j] > 0 and l[j] <= lo[j] and v[j] >= np.sort(w)[int(W*.85)] and v[j] >= 1.4*np.median(w) and j - lastB >= cfg["gap"]: evs.append("B"); lastB = j
                    for e in evs:
                        def res(b): return (c[b+H] / c[b] - 1, l[b+1:b+H+1].min() / c[b] - 1)
                        R[(k, e, "즉시")].append(res(j + 1))
                        for b in range(j + 1, j + 1 + cfg["cf"]):
                            if c[b] > h[b-1]:
                                if b + H < n: R[(k, e, "반전확인")].append(res(b))
                                break
            except Exception: pass
for k in CFG:
    for e, lab in [("A", "하단 이탈 첫 봉"), ("B", "거래량 큰 봉 하단 터치")]:
        print("RES ===== %s · %s (%d봉 뒤)" % (k, lab, CFG[k]["h"]))
        for m in ("즉시", "반전확인"):
            a = np.array(R[(k, e, m)])
            if len(a) == 0: print("RES  %-8s 없음" % m); continue
            r = a[:, 0]; dd = a[:, 1]
            print("RES  %-8s %5d건 | 승률 %2.0f%% 평균 %+5.1f%% 중앙 %+5.1f%% | 매수 뒤 추가하락 중앙 %+5.1f%%" % (m, len(a), (r > 0).mean()*100, r.mean()*100, np.median(r)*100, np.median(dd)*100))
