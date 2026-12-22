# 국고채 ETF: "많이 오른 직후(200일선 위로 멀리·3개월 급등)"에 산 뒤 3·6·12개월 성적 (총수익, 분배금 포함). 표본이 적어 참고용
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
def run(code, name, g200, r63):
    d = yf.download(code + ".KS", start="2005-01-01", auto_adjust=True, progress=False)
    d.columns = [x[0] if isinstance(x, tuple) else x for x in d.columns]; c = d["Close"].dropna()
    n = len(c); m200 = c.rolling(200).mean(); gap = (c / m200 - 1) * 100; r3 = (c / c.shift(63) - 1) * 100; hi = c.rolling(250).max(); nh = (c / hi - 1) * 100
    print("\n[%s %s] %s ~ %s (%d일) · 지금: 200일선 대비 %+.1f%% · 3개월 %+.1f%% · 1년 고점 대비 %.1f%%" % (code, name, c.index[0].date(), c.index[-1].date(), n, gap.iloc[-1], r3.iloc[-1], nh.iloc[-1]))
    def stat(mask, label):
        out = []
        for H in (63, 126, 252):
            f = (c.shift(-H) / c - 1) * 100; s = f[mask & f.notna()]
            if len(s) < 20: out.append("%d일 표본부족" % H); continue
            ep = s.index.to_period("M").nunique()
            out.append("%d일 승률 %4.0f%% 평균 %+5.1f%% 중앙 %+5.1f%% 최악 %+5.1f%% (n=%d, %d개월)" % (H, (s > 0).mean() * 100, s.mean(), s.median(), s.min(), len(s), ep))
        print("  " + label); [print("     " + o) for o in out]
    allm = m200.notna(); stat(allm, "전체 날짜")
    stat(allm & (gap >= g200) & (r3 >= r63), "많이 오른 직후 (200일선 +%.1f%%↑ & 3개월 +%.1f%%↑)" % (g200, r63))
    stat(allm & (gap >= g200), "200일선 +%.1f%%↑ 만" % g200)
    stat(allm & (nh >= -1) & (r3 >= r63), "1년 고점 근처(-1%% 이내) & 3개월 +%.1f%%↑" % r63)
run("148070", "KIWOOM 국고채10년", 3.5, 5)
run("365780", "ACE 국고채10년", 3.5, 5)
run("114260", "KODEX 국고채3년", 1.5, 2)
run("153130", "KODEX 단기채권", 0.8, 0.8)
