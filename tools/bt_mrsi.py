# 월봉 RSI(14)가 과열(70·80↑)일 때 그 뒤에 실제로 빠졌나. 구글 호출 없음. 상장폐지 종목 없음
import yfinance as yf, pandas as pd, numpy as np, warnings, urllib.request, random, time, traceback
warnings.filterwarnings("ignore")
T0 = time.time(); LIMIT = 27 * 60
def univ():
    out = []
    for u, etf in (("https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt", 6), ("https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt", 4)):
        try:
            for ln in urllib.request.urlopen(u, timeout=30).read().decode().splitlines()[1:]:
                p = ln.split("|")
                if len(p) < 7 or p[0].startswith("File"): continue
                sym = p[0]; test = p[3] if u.endswith("nasdaqlisted.txt") else p[6]
                if p[etf] == "Y" or test == "Y" or not sym.isalpha() or len(sym) > 5: continue
                out.append(sym)
        except Exception as ex: print("목록 실패", repr(ex))
    return out
def rsi(c, L=14):
    r = np.full(len(c), np.nan); g = l = 0.0
    for i in range(1, len(c)):
        d = c[i] - c[i - 1]; up = max(d, 0); dn = max(-d, 0)
        if i <= L:
            g += up; l += dn
            if i < L: continue
            g /= L; l /= L
        else: g = (g * (L - 1) + up) / L; l = (l * (L - 1) + dn) / L
        r[i] = 100 - 100 / (1 + g / (l + 1e-12))
    return r
def main():
    U = univ(); random.seed(77); T = random.sample(U, min(1500, len(U)))
    rows = []; used = 0
    for b in range(0, len(T), 100):
        if time.time() - T0 > LIMIT: print("시간 제한으로 중단"); break
        part = T[b:b + 100]
        try: df = yf.download(part, period="max", interval="1mo", auto_adjust=True, group_by="ticker", threads=True, progress=False)
        except Exception as e: print("묶음 실패", b, e); continue
        for s in part:
            try:
                d = (df[s] if len(part) > 1 else df).dropna(subset=["Close"]); c = d["Close"].values.astype(float); lo = d["Low"].values.astype(float)
                if d.index[-1].month == pd.Timestamp.today().month and d.index[-1].year == pd.Timestamp.today().year: c = c[:-1]; lo = lo[:-1]
                if len(c) < 60: continue
            except Exception: continue
            used += 1; r = rsi(c); pk = -1; up = False
            for i in range(14, len(c) - 12):
                if np.isnan(r[i]): continue
                f3, f6, f12 = c[i + 3] / c[i] - 1, c[i + 6] / c[i] - 1, c[i + 12] / c[i] - 1
                dd = lo[i + 1:i + 13].min() / c[i] - 1            # 앞으로 12개월 안 가장 낮은 값
                first = r[i] >= 70 and (i == 0 or np.isnan(r[i - 1]) or r[i - 1] < 70)
                rows.append((r[i], first, f3, f6, f12, dd))
    X = pd.DataFrame(rows, columns=["r", "first", "f3", "f6", "f12", "dd"])
    print("종목 %d개, 표본 %d개 (종목-월), 월봉 RSI 14" % (used, len(X)))
    def rep(name, m):
        Y = X[m]
        if len(Y) < 30: print("  %-22s 표본 부족 (%d)" % (name, len(Y))); return
        print("  %-22s n=%6d  3개월 중앙 %+5.1f%%  6개월 %+5.1f%%  12개월 %+5.1f%%  12개월 뒤 오른 비율 %3.0f%%  1년 안 -20%%↓ 찍음 %3.0f%%  -30%%↓ %3.0f%%  -50%%↓ %3.0f%%" % (name, len(Y), Y.f3.median() * 100, Y.f6.median() * 100, Y.f12.median() * 100, (Y.f12 > 0).mean() * 100, (Y.dd <= -0.2).mean() * 100, (Y.dd <= -0.3).mean() * 100, (Y.dd <= -0.5).mean() * 100))
    rep("전체(기준선)", X.r.notna())
    rep("RSI 50 미만", X.r < 50)
    rep("RSI 50~70", (X.r >= 50) & (X.r < 70))
    rep("RSI 70↑ 과열", X.r >= 70)
    rep("RSI 80↑", X.r >= 80)
    rep("RSI 85↑", X.r >= 85)
    rep("과열 처음 켜진 달", X["first"])
if __name__ == "__main__":
    try: main()
    except Exception: traceback.print_exc(file=__import__("sys").stdout)
