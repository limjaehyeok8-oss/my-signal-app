# 봇 매수 신호 뒤 성적 vs 같은 종목의 모든 날. 정보 제공용
from bt_c_lib import *
head("봇 매수 신호 vs 신호 없는 아무 날"); D = load()
print("기준 = 같은 종목·같은 기간의 모든 날. 종목마다 신호 수만큼 무게를 줘서 '종목 차이'가 섞이지 않게 함. 차이 = 신호 - 기준(%p). 괄호는 95% 범위(같은 달 신호를 한 덩어리로 계산), 0이 걸치면 우연일 수 있음")
print("장기 매수 봇 = 앱 longBuyNow 그대로(횡보지수·박스폭 등 거르기 포함) / 저점봇 = 주봉 RSI 30↓ + 볼린저 하단, 장기 하락·횡보 종목은 앱처럼 안 씀 / 저점봇(거르기 전) = 그 제외를 뺀 것")
def allfwd(x, H):
    f = x["Adj Close"].values / x.Close.values; e = np.r_[(x.Open.values * f)[1:], np.nan]; c = np.r_[x["Adj Close"].values[H:], np.full(H, np.nan)]; r = (c / e - 1) * 100 - FEE; r[:252] = np.nan; return r
def wmed(v, w): i = np.argsort(v); k = np.cumsum(w[i]); return v[i][np.searchsorted(k, k[-1] / 2)]
END = []
for nm in ("미국 대형주", "미국 아무 종목(추첨)", "한국 ETF", "한국 채권·금리 ETF", "미국 채권·금리 ETF"):
    m, S = D["G"][nm]; F = {H: {t: allfwd(x, H) for t, x in S.items()} for H in HS}; bot = features(S, {t: [0] for t in S}, 1); print("\n" + "=" * 10, nm, "· 종목 %d개" % len(S), "=" * 10)
    a, b = [sum(len(v[k]) for v in bot.values()) for k in ("long", "long1y")]; print("장기 매수 봇: 규칙대로면 %d건, 지금 앱처럼 1년치 자료만 주면 %d건 (규칙이 1년보다 긴 자료를 봐서 계산이 멈춤)" % (a, b))
    SIG = {"장기 매수 봇": {t: b["long"] for t, b in bot.items()}, "저점봇": {t: b["low"] for t, b in bot.items()}, "저점봇(거르기 전)": {t: b["lowAll"] for t, b in bot.items()},
           "일봉 하이킨아시": {t: [b for b, _ in signals(*[x[k].values.astype(float) for k in COLS[:4]]) if b >= 252] for t, x in S.items()}}
    for sn, ev in SIG.items():
        ds = sorted(S[t].index[i] for t, v in ev.items() for i in v); print("\n-- %s · 신호 %d건" % (sn, len(ds)))
        if not ds: continue
        mid = ds[len(ds) // 2]; ok = []
        for pn, lo, hi in (("전체", None, None), ("앞 절반(~%s)" % str(mid)[:7], None, mid), ("뒤 절반(%s~)" % str(mid)[:7], mid, None)):
            for H in HS:
                v, w, r, mo, ex = [], [], [], [], []
                for t, ix in ev.items():
                    if not ix: continue
                    d = S[t].index; a = F[H][t]; use = ~np.isnan(a) & ((d >= lo) if lo is not None else True) & ((d < hi) if hi is not None else True); g = [i for i in ix if use[i]]
                    if not g: continue
                    b = a[use]; v.append(b); w.append(np.full(len(b), len(g) / len(b))); r += [a[i] for i in g]; ex += [(a[i] - b.mean(), (a[i] > 0) - (b > 0).mean()) for i in g]; mo += [(d[i].year, d[i].month) for i in g]
                if not r: print("  %-18s %2d일  0건" % (pn, H)); continue
                v, w, r, ex = np.concatenate(v), np.concatenate(w), np.array(r), np.array(ex); k = w / w.sum(); q = (r.mean(), np.median(r), (r > 0).mean() * 100, (r <= -10).mean() * 100, r.min()); z = (v @ k, wmed(v, w), (v > 0) @ k * 100, (v <= -10) @ k * 100, v.min()); f = "평균 %+5.1f%% 중앙 %+5.1f%% 오름 %3.0f%% -10%%↓ %4.1f%% 최악 %+4.0f%%"
                keys = sorted(set(mo)); pos = {x: i for i, x in enumerate(keys)}; M = np.zeros((len(keys), 3))
                for x, y in zip(mo, ex): M[pos[x]] += (1, y[0], y[1] * 100)
                rng = np.random.default_rng(3); B = np.array([M[rng.integers(0, len(M), len(M))].sum(0) for _ in range(2000)]); ci = [np.percentile(B[:, j] / B[:, 0], [2.5, 97.5]) for j in (1, 2)]; few = len(r) < 30
                print(("  %-18s %2d일 | 신호 %5d건(%d달) " + f + " | 기준 " + f + " | 차이 평균 %+.1f%%p (%+.1f~%+.1f) 중앙 %+.1f%%p 오름 %+.0f%%p (%+.0f~%+.0f) -10%%↓ %+.1f%%p%s") % (pn, H, len(r), len(keys), *q, *z, q[0] - z[0], *ci[0], q[1] - z[1], q[2] - z[2], *ci[1], q[3] - z[3], "  ⚠ 표본 부족" if few else ""))
                ok.append((pn[:1], few, q[0] > z[0] and q[2] > z[2], ci[0][0] > 0 and ci[1][0] > 0, ci[0][1] < 0))
        n = lambda p: sum(x[2] for x in ok if x[0] == p); al = [x for x in ok if x[0] == "전"]
        END.append("%s · %s: %s" % (nm, sn, "표본 부족이라 판단 못 함" if any(x[1] for x in al) or not al else ("평균·오른 비율 둘 다 나은 기간: 전체 %d/3, 앞 %d/3, 뒤 %d/3" % (n("전"), n("앞"), n("뒤"))) + (" → 예, 뚜렷하게 나음" if all(x[2] and x[3] for x in al) and n("앞") == n("뒤") == 3 else " → 나은 편이지만 우연일 수 있음" if n("전") == 3 else " → 아니오")))
print("\n[결론] 신호가 기준보다 평균 수익률과 오른 비율 모두에서 나은가?"); print("\n".join("  " + x for x in END))
