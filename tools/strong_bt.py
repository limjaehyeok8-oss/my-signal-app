# 이미 많이 오른(1달 상승률 큰) 상승추세 종목을 '아무 날이나' 샀을 때 20거래일 뒤 성적 (신호 첫날만 사는 규칙과 비교, 정보 제공용)
# 조건: 종가>200선, 200선 우상향, 20선 5일 기울기>=1%. 다음날 시가 매수, 21거래일 뒤 시가 매도, 수수료 0.25%씩. 같은 종목은 5거래일 간격으로만 표본
import yfinance as yf, pandas as pd, numpy as np, warnings, urllib.request, random
warnings.filterwarnings("ignore")
FEE = 0.0025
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
    return d[["Open", "Close"]].dropna()
BK = [("1달 0~10%", 0, 10), ("10~20%", 10, 20), ("20~35%", 20, 35), ("35% 이상", 35, 1e9), ("20% 이상 전체", 20, 1e9), ("전체(기울기>=1%)", -1e9, 1e9)]
def run(tick, label):
    R = []
    for t in tick:
        try:
            d = load(t)
            if len(d) < 300: continue
        except Exception: continue
        o = d["Open"].values; c = d["Close"].values; n = len(c); sc = pd.Series(c)
        m20 = sc.rolling(20).mean().values; m200 = sc.rolling(200).mean().values
        i = 225
        while i < n - 23:
            sl = (m20[i] / m20[i-5] - 1) * 100
            if sl >= 1 and c[i] > m200[i] and m200[i] > m200[i-20]:
                R.append(((c[i] / c[i-21] - 1) * 100, o[i+22] * (1 - FEE) / (o[i+1] * (1 + FEE)) - 1)); i += 5
            else: i += 1
    a = np.array(R); print("\n[%s] 종목 %d개 · 표본 %d건 (21거래일 보유)" % (label, len(tick), len(a)))
    for name, lo, hi in BK:
        s = a[(a[:, 0] >= lo) & (a[:, 0] < hi)]
        if len(s) < 20: continue
        r = s[:, 1]; cl = np.clip(r, *np.percentile(r, [1, 99]))
        print("  %-16s n=%5d 승률 %4.1f%% 평균 %5.2f%% 중앙 %5.2f%%" % (name, len(s), (r > 0).mean()*100, cl.mean()*100, np.median(r)*100))
U = univ()
run(open("tools/bot_d_list.txt").read().split(), "우량주")
random.seed(53); run(random.sample(U, min(250, len(U))), "무작위 상장 종목")
