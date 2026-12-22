# 20선 기울기 첫 돌파 매수 후 6개월(126거래일) 보유: 중간 최대 하락폭 분포, 손절 폭별 성적, 버틴 구간별 최종 수익 (정보 제공용)
# 상승추세(종가>200선, 200선 우상향)에서만 매수, 다음날 시가 체결, 수수료 0.25%씩. 하락폭은 장중 저가 기준. 손절 = 종가가 매수가 대비 -S% 아래면 다음날 시가에 매도
# 상장폐지 종목이 빠져 있어 실제보다 좋게 나올 수 있음
import yfinance as yf, pandas as pd, numpy as np, warnings, urllib.request, random
warnings.filterwarnings("ignore")
FEE = 0.0025; H = 126
def univ():
    out = []
    for u, etf in (("https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt", 6), ("https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt", 4)):
        try:
            for ln in urllib.request.urlopen(u, timeout=30).read().decode().splitlines()[1:]:
                p = ln.split("|")
                if len(p) < 7 or p[0].startswith("File"): continue
                test = p[3] if u.endswith("nasdaqlisted.txt") else p[6]
                if p[etf] == "Y" or test == "Y" or not p[0].isalpha() or len(p[0]) > 5: continue
                out.append(p[0])
        except Exception as ex: print("목록 실패", repr(ex))
    return out
def load(t):
    d = yf.download(t, start="2012-01-01", auto_adjust=True, progress=False)
    d.columns = [x[0] if isinstance(x, tuple) else x for x in d.columns]
    return d[["Open", "Low", "Close"]].dropna()
STOPS = [5, 8, 10, 15, 20, 25, 30, 40, 50]
def run(tick, label):
    T = []   # (mae, final_ret, {S: ret})
    for t in tick:
        try:
            d = load(t)
            if len(d) < 400: continue
        except Exception: continue
        o = d["Open"].values; lo = d["Low"].values; c = d["Close"].values; n = len(c); sc = pd.Series(c)
        m20 = sc.rolling(20).mean().values; m200 = sc.rolling(200).mean().values
        i = 225
        while i < n - H - 2:
            sl = (m20[i] / m20[i-5] - 1) * 100
            if sl >= 1 and (m20[i-1] / m20[i-6] - 1) * 100 < 1 and c[i] > m200[i] and m200[i] > m200[i-20]:
                ent = o[i+1] * (1 + FEE); e = i + 1 + H
                mae = lo[i+1:e].min() / o[i+1] - 1; fin = o[e] * (1 - FEE) / ent - 1; rs = {}
                for S in STOPS:
                    hit = np.where(c[i+1:e] <= o[i+1] * (1 - S / 100))[0]
                    rs[S] = (o[i+1+hit[0]+1] * (1 - FEE) / ent - 1) if len(hit) and i + 1 + hit[0] + 1 < n else fin
                T.append((mae, fin, rs)); i += H
            else: i += 1
    a = np.array([[x[0], x[1]] for x in T]); print("\n[%s] 종목 %d개 · 거래 %d건 (6개월 보유)" % (label, len(tick), len(a)))
    print(" ▶ 보유 중 최대 하락폭 분포 (장중 저가 기준, 매수가 대비)")
    for X in (10, 20, 30, 40, 50, 60): print("   -%d%% 이상 빠진 적 있음: %4.1f%%" % (X, (a[:, 0] <= -X / 100).mean() * 100))
    print("   최대 하락폭 중앙값 %.1f%% · 평균 %.1f%% · 최악 %.1f%%" % (np.median(a[:, 0]) * 100, a[:, 0].mean() * 100, a[:, 0].min() * 100))
    print(" ▶ 손절 폭별 (종가가 -S%% 아래면 다음날 시가 매도, 아니면 6개월 보유)")
    r0 = a[:, 1]; cl = lambda r: np.clip(r, *np.percentile(r, [1, 99]))
    print("   %-10s 승률 %4.1f%% 평균 %5.2f%% 중앙 %5.2f%%" % ("손절 없음", (r0 > 0).mean() * 100, cl(r0).mean() * 100, np.median(r0) * 100))
    for S in STOPS:
        r = np.array([x[2][S] for x in T]); stopped = np.mean([x[0] <= -S / 100 for x in T]) * 100
        print("   손절 -%-5d 승률 %4.1f%% 평균 %5.2f%% 중앙 %5.2f%% (손절 발동 약 %4.1f%%)" % (S, (r > 0).mean() * 100, cl(r).mean() * 100, np.median(r) * 100, stopped))
    print(" ▶ 중간 최대 하락폭 구간별 최종(6개월) 수익 — 그 구간까지 빠졌다가 버텼을 때")
    for lo_, hi_ in ((0, -10), (-10, -20), (-20, -30), (-30, -40), (-40, -100)):
        s = a[(a[:, 0] <= lo_ / 100) & (a[:, 0] > hi_ / 100)] if hi_ > -100 else a[a[:, 0] <= lo_ / 100]
        if hi_ == -10: s = a[(a[:, 0] <= -0.1) & (a[:, 0] > -0.2)]
        if len(s) < 15: continue
        print("   하락폭 %3d~%3d%%  n=%5d 승률 %4.1f%% 평균 %6.2f%% 중앙 %6.2f%%" % (lo_, hi_, len(s), (s[:, 1] > 0).mean() * 100, cl(s[:, 1]).mean() * 100, np.median(s[:, 1]) * 100))
U = univ()
run(open("tools/bot_d_list.txt").read().split(), "우량주")
random.seed(53); run(random.sample(U, min(250, len(U))), "무작위 상장 종목")
