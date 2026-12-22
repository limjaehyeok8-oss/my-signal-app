# "꺾인 차트" 걸러내기 후보 규칙 비교: 20선 기울기 첫 돌파 매수(상승추세) 시점에 고점 대비 하락폭·추세 모양별로 나눠 6개월(126일)/21일 보유 성적 비교
# 다음날 시가 체결, 수수료 0.25%씩. 상장폐지 종목 빠져 있어 실제보다 좋게 나올 수 있음 (정보 제공용)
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
def run(tick, label):
    T = []
    for t in tick:
        try:
            d = load(t)
            if len(d) < 450: continue
        except Exception: continue
        o = d["Open"].values; lo = d["Low"].values; c = d["Close"].values; n = len(c); sc = pd.Series(c)
        m20 = sc.rolling(20).mean().values; m50 = sc.rolling(50).mean().values; m200 = sc.rolling(200).mean().values
        i = 260
        while i < n - H - 2:
            sl = (m20[i] / m20[i-5] - 1) * 100
            if sl >= 1 and (m20[i-1] / m20[i-6] - 1) * 100 < 1 and c[i] > m200[i] and m200[i] > m200[i-20]:
                hi = c[i-251:i+1].max(); dd = (1 - c[i] / hi) * 100
                r50 = m50[i] > m50[i-20]                                   # 50선 20일 전보다 위
                hl = lo[i-59:i+1].min() > lo[i-179:i-59].min()              # 최근 60일 저점이 그 전 120일 저점보다 높음(저점 상승)
                pk = int(np.argmax(c[i-251:i+1])); recent_pk = (251 - pk) <= 40   # 52주 고점이 최근 40일 안
                e = i + 1 + H; e1 = i + 1 + 21; ent = o[i+1] * (1 + FEE)
                T.append(dict(dd=dd, r50=r50, hl=hl, rp=recent_pk, f=o[e] * (1 - FEE) / ent - 1, s=o[e1] * (1 - FEE) / ent - 1))
                i += H
            else: i += 1
    df = pd.DataFrame(T); print("\n[%s] 종목 %d개 · 거래 %d건" % (label, len(tick), len(df)))
    cl = lambda r: np.clip(r, *np.percentile(r, [1, 99]))
    def row(nm, s):
        if len(s) < 15: print("   %-34s n=%4d (표본 부족)" % (nm, len(s))); return
        print("   %-34s n=%4d | 6개월 승률 %4.1f%% 평균 %6.2f%% 중앙 %6.2f%% | 21일 승률 %4.1f%% 평균 %5.2f%%" % (nm, len(s), (s.f > 0).mean() * 100, cl(s.f.values).mean() * 100, s.f.median() * 100, (s.s > 0).mean() * 100, cl(s.s.values).mean() * 100))
    row("전체", df)
    print(" ▶ 고점 대비 하락폭 구간")
    for a, b in ((0, 10), (10, 25), (25, 40), (40, 101)): row("고점 -%d~-%d%%" % (a, min(b, 100)), df[(df.dd >= a) & (df.dd < b)])
    big = df[df.dd >= 25]
    print(" ▶ 고점 -25%% 이상 빠진 종목만 — 모양별")
    row("50선 상승 중", big[big.r50]); row("50선 하락/횡보", big[~big.r50])
    row("저점 높아지는 중(V자 회복형)", big[big.hl]); row("저점 안 높아짐(계속 낮아짐)", big[~big.hl])
    row("50선↑ & 저점↑ 둘 다", big[big.r50 & big.hl]); row("둘 다 아님", big[~big.r50 & ~big.hl])
    print(" ▶ 규칙 후보 (통과 / 탈락)")
    row("R1 50선 상승만 통과", df[df.r50]); row("   R1 탈락", df[~df.r50])
    row("R2 저점↑만 통과", df[df.hl]); row("   R2 탈락", df[~df.hl])
    row("R3 50선↑&저점↑ 통과", df[df.r50 & df.hl]); row("   R3 탈락", df[~(df.r50 & df.hl)])
    row("R4 (-25%이상 빠졌으면 R3, 아니면 통과)", df[(df.dd < 25) | (df.r50 & df.hl)]); row("   R4 탈락", df[(df.dd >= 25) & ~(df.r50 & df.hl)])
U = univ()
run(open("tools/bot_d_list.txt").read().split(), "우량주")
random.seed(61); run(random.sample(U, min(300, len(U))), "무작위 상장 종목")
