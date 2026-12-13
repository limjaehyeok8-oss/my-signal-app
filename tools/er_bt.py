# [하이킨아시 저점 갱신 매도: 음봉 구간이 끝날 때마다 그 구간 저점을 손절선으로 올리고 이탈하면 매도] 매수 3종 — 매수 2종 x 스윙 폭 k — 일봉봇(1234·W자) 규칙 그대로 재현해서 과거 거래 성적과 '잘 간 조건' 비교 (정보 제공용)
# 규칙: gs/Bot.gs botW1234 + _botDecideDaily. 신호 다음날 시가 체결, 수수료 0.25%씩, 손절=종가가 첫 바닥 이탈, 매도=하이킨아시 음봉 2연속(진입일 제외)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
import urllib.request, random
def univ():
    out = []
    for u, col, etf in (("https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt", 0, 6), ("https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt", 0, 4)):
        try:
            for ln in urllib.request.urlopen(u, timeout=30).read().decode().splitlines()[1:]:
                p = ln.split("|")
                if len(p) < 7 or p[0].startswith("File"): continue
                sym = p[0]; test = p[3] if u.endswith("nasdaqlisted.txt") else p[6]
                if p[etf] == "Y" or test == "Y" or not sym.isalpha() or len(sym) > 5: continue
                out.append(sym)
        except Exception as ex: print("목록 실패", u, repr(ex))
    return out
U = univ(); print("전체 상장 종목(ETF 제외)", len(U)); random.seed(7); LIST = random.sample(U, min(400, len(U))) if U else open("tools/bot_d_list.txt").read().split()
FEE = 0.0025
def ha_green(o, h, l, c):
    g = []; ho = hc = 0
    for i in range(len(c)):
        nc = (o[i] + h[i] + l[i] + c[i]) / 4
        ho = (o[i] + c[i]) / 2 if i == 0 else (ho + hc) / 2
        hc = nc; g.append(hc > ho)
    return g
def w1234(g, lows, i):
    if i < 12 or not g[i] or g[i-1]: return None
    a2 = i - 1
    while a2 > 0 and not g[a2-1]: a2 -= 1
    a1 = a2 - 1
    if a1 < 0 or not g[a1]: return None
    while a1 > 0 and g[a1-1]: a1 -= 1
    if a2 - a1 < 2: return None
    a0 = a1 - 1
    if a0 < 0 or g[a0]: return None
    while a0 > 0 and not g[a0-1]: a0 -= 1
    if a1 - a0 < 3 or i - a0 > 45: return None
    l1 = min(lows[a0:a1+1]); l2 = min(lows[a2:i+1])
    if not (l2 > l1): return None
    for k in range(max(0, i - 30), a0):
        if lows[k] < l1: return None
    return dict(l1=l1, l2=l2, a0=a0, a1=a1, a2=a2)
def load(t):
    d = yf.download(t, start="2012-01-01", auto_adjust=True, progress=False)
    d.columns = [x[0] if isinstance(x, tuple) else x for x in d.columns]
    return d[["Open", "High", "Low", "Close"]].dropna()
def rsi14(c):
    r = np.full(len(c), 50.0); g = l = 0.0
    for i in range(1, len(c)):
        d = c[i]-c[i-1]; up = max(d, 0); dn = max(-d, 0)
        if i <= 14:
            g += up; l += dn
            if i < 14: continue
            g /= 14; l /= 14
        else: g = (g*13+up)/14; l = (l*13+dn)/14
        r[i] = 100 if l == 0 else 100-100/(1+g/l)
    return r

BINS = [(0, 0.1), (0.1, 0.15), (0.15, 0.2), (0.2, 0.3), (0.3, 9)]
def run(tick, label):
    A = {b: [] for b in BINS}; B = {b: [] for b in BINS}; CNT = {b: 0 for b in BINS}; TOT = 0
    for t in tick:
        try:
            d = load(t)
            if len(d) < 300: continue
        except Exception: continue
        o, h, l, c = [d[x].values for x in ("Open", "High", "Low", "Close")]; n = len(c); sc = pd.Series(c)
        sm7 = sc.ewm(alpha=1/7, adjust=False).mean().values
        m20 = sc.rolling(20).mean().values; m50 = sc.rolling(50).mean().values; m200 = sc.rolling(200).mean().values
        step = np.abs(np.diff(c, prepend=c[0])); tot60 = pd.Series(step).rolling(60).sum().values
        er = np.abs(c - np.roll(c, 60)) / np.where(tot60 == 0, 1, tot60)
        for i in range(220, n - 22):
            lab = c[i] > m20[i] and c[i] > m50[i] and c[i] > m200[i] and m20[i] / m20[i-10] > 1.01 and m50[i] / m50[i-20] > 1.015 and m200[i] / m200[i-60] > 1.02
            if not lab: continue
            TOT += 1
            for b in BINS:
                if b[0] <= er[i] < b[1]:
                    CNT[b] += 1; A[b].append(o[i+21] / o[i+1] - 1 - 2 * FEE)
                    if sm7[i] > m20[i] and sm7[i-1] <= m20[i-1]:
                        ent = o[i+1] * (1 + FEE)
                        for j in range(i + 1, n - 1):
                            if sm7[j] < m20[j] and sm7[j-1] >= m20[j-1]: B[b].append(o[j+1] * (1 - FEE) / ent - 1); break
    print("\n[%s] 종목 %d개 · '추세 상승' 라벨(20·50·200 위+기울기) 인 날 %d일을 60일 효율비로 나눔" % (label, len(tick), TOT))
    for b in BINS:
        a = np.array(A[b]); bb = np.array(B[b])
        if len(a): print("  효율비 %.2f~%.2f  비중 %4.1f%%  | 그날 사서 20일 보유: 승률 %4.1f%% 평균 %5.2f%% 중앙 %5.2f%%  | 골든→데드: n=%4d 승률 %4.1f%% 평균 %5.2f%%" % (b[0], min(b[1], 1), CNT[b] / TOT * 100, (a > 0).mean()*100, np.clip(a, *np.percentile(a, [1, 99])).mean()*100, np.median(a)*100, len(bb), (bb > 0).mean()*100 if len(bb) else 0, np.clip(bb, *np.percentile(bb, [1, 99])).mean()*100 if len(bb) else 0))
run(open("tools/bot_d_list.txt").read().split(), "우량주")
random.seed(53); run(random.sample(U, min(250, len(U))), "무작위 상장 종목")
