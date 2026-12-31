# 빨간 띠(40주선보다 +150%↑)가 처음 켜진 주 종가 기준, 그 뒤 수익률의 흩어진 정도(표준편차). 구글 호출 없음. 상장폐지 종목 없음
import yfinance as yf, pandas as pd, numpy as np, warnings, urllib.request, random, time, sys, traceback
warnings.filterwarnings("ignore")
T0 = time.time(); LIMIT = 30 * 60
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
HW = [1, 2, 4, 8, 13]
def main():
    U = univ(); random.seed(5); T = random.sample(U, min(1500, len(U)))
    R = {h: [] for h in HW}; DV = []; DB = []; N = 0
    for s in T:
        if time.time() - T0 > LIMIT: print("시간 제한으로 중단"); break
        try:
            df = yf.download(s, period="max", auto_adjust=True, progress=False)
            if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
            c = df["Close"].dropna()
            if len(c) < 600: continue
        except Exception: continue
        N += 1
        w = c.resample("W-FRI").last().dropna(); wv = w.values; n = len(wv)
        if n < 100: continue
        sma = pd.Series(wv).rolling(40).mean().values; g = wv / sma - 1
        dl = np.diff(np.log(c.values)); idx = {d: i for i, d in enumerate(c.index)}
        last = -99
        for i in range(41, n - 13):
            if g[i] >= 1.5 and g[i-1] < 1.5 and i - last >= 13:
                last = i
                for h in HW: R[h].append(wv[i+h] / wv[i] - 1)
                j = idx.get(w.index[i])
                if j is None:
                    j = c.index.searchsorted(w.index[i], side="right") - 1
                if j >= 25 and j + 20 < len(c):
                    DV.append(np.std(dl[j:j+20], ddof=1)); DB.append(np.std(dl[j-20:j], ddof=1))
    print("처리한 종목 %d개 · 상장폐지 없음 · 빨간 띠가 처음 켜진 주(13주 안에 다시 켜진 건 제외) %d건" % (N, len(R[1])))
    print("\n켜진 주 종가 → N주 뒤 종가 수익률")
    print("  %-6s %7s %7s %7s | %7s %7s | 올랐던 비율" % ("기간", "표준편차", "평균", "중앙", "하위10%", "상위10%"))
    for h in HW:
        a = np.array(R[h])
        if len(a) < 30: print("  %d주 표본 부족" % h); continue
        print("  %-6s %6.1f%% %6.1f%% %6.1f%% | %6.1f%% %6.1f%% | %4.0f%%" % ("%d주 뒤" % h, a.std(ddof=1)*100, a.mean()*100, np.median(a)*100, np.percentile(a, 10)*100, np.percentile(a, 90)*100, (a > 0).mean()*100))
    CUT = [-9, -.3, -.1, .1, .3, 99]; LB = ["-30%↓", "-30~-10", "-10~+10", "+10~+30", "+30%↑"]
    print("\n분포 (켜진 주 종가 → N주 뒤 수익률이 어느 칸에 몇 %)")
    print("  %-6s " % "기간" + " ".join("%8s" % x for x in LB))
    for h in HW:
        a = np.array(R[h])
        if len(a) >= 30: print("  %-6s " % ("%d주 뒤" % h) + " ".join("%7.0f%%" % x for x in np.histogram(a, bins=CUT)[0] / len(a) * 100))
    if DV:
        dv = np.array(DV) * 100; db = np.array(DB) * 100
        print("\n하루 등락(일봉 수익률의 표준편차, %%) — 켜진 뒤 20거래일 vs 켜지기 전 20거래일: 중앙 %.1f%% vs %.1f%% · 평균 %.1f%% vs %.1f%% (%d건)" % (np.median(dv), np.median(db), dv.mean(), db.mean(), len(dv)))
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try: main()
    except Exception: traceback.print_exc(file=sys.stdout)
