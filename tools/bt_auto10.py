# 새 매매 방식 후보 7차: 빨간 띠에서 '+몇 %에 다 팔기, 고점에서 몇 % 빠지면 정리'를 목표·정리폭을 바꿔 가며 흔들어 봄. 견줄 것 = 같은 종목이 띠가 없던 평소 날, 띠는 아니지만 똑같이 크게 출렁이는 날. 구글 호출 없음. 앱 변경 없음
from bt_auto9 import *
TG = (.05, .1, .15, .2, .3); ST = (.1, .15, .2, .25, .3)
def ev2(t, x):
    w = weekly(x); f = (x["Adj Close"] / x["Close"]).values; o, h, l, c = [x[k].values * f for k in ("Open", "High", "Low", "Close")]; m = pd.Series(c).rolling(20).mean().values; r = rs(w["ac"], 14); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; hot = np.nan_to_num((r >= 73) & (G >= 1.5)).astype(bool); q = first(hot, 26); near = pd.Series(np.nan_to_num(G) >= .6).rolling(27, min_periods=1).max().values > 0; dv = (x.Close * x.Volume).rolling(60, min_periods=20).median().values; vo = pd.Series(c).pct_change().rolling(60).std().values * 252 ** .5
    j = np.r_[1, c[1:] / c[:-1]]; j2 = np.r_[1, o[1:] / c[:-1]]; bad = np.r_[0, np.cumsum((j > 6) | (j < 1 / 6) | (j2 > 6) | (j2 < 1 / 6))]; R = []
    for i in range(41, len(q)):
        b = w["e"][i] + 1
        if b + 127 >= len(c) or not dv[b-1] >= 1e6 or bad[b+127] - bad[max(0, b-200)] > 0: continue
        k = "띠" if q[i] else ("출렁" if i % 26 == 0 and not near[i] and vo[b-1] >= .8 else None)
        if not k: continue
        z = slice(b, b + 127); p = c[b-1]; R.append({"t": t, "k": k, "d": x.index[b-1], **{(g, s): plan(p, o[z], h[z], l[z], c[z], m[z], [(g, 1)], s) for g in TG for s in ST}})
    return R
def main():
    sys.stdout.reconfigure(encoding="utf-8"); R = []; n = 0
    for t, x in fetch(names()):
        n += 1
        try: R += ev2(t, x)
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80])) if n < 50 else None
    R = pd.DataFrame(R); T = pd.Timestamp; print("종목 %d개 · 하루 100만 달러↑ · 판 비용 0.125%% · 칸 = 이익 난 비율/평균. 줄 = 목표, 칸 = 고점에서 -10·-15·-20·-25·-30%%면 정리" % n)
    for k, nm in (("띠", "빨간 띠"), ("출렁", "띠 아님, 똑같이 크게 출렁이는 종목(연 80%↑)")):
        for per, a, b in (("~2014", "1990", "2015"), ("2015~2020", "2015", "2021"), ("2021~2023", "2021", "2024"), ("2024~", "2024", "2100")):
            q = R[(R.k == k) & (R.d >= T(a)) & (R.d < T(b))]
            if len(q) < 20: continue
            print("■ %s %s %d건" % (nm, per, len(q)))
            for g in TG: print("   +%2d%% | " % (g * 100) + " | ".join("%d%% %+.1f%%" % ((q[(g, s)] > 0).mean() * 100, q[(g, s)].mean() * 100) for s in ST))
if __name__ == "__main__": main()
