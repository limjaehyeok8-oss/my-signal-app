# 🔥 첫 주봉 초고점 뒤 어떻게 파는 게 나았나: 꼭대기에서 -15·-20·-30% 빠지면 / 주봉이 꺾이면. 앱 판정 코드 그대로(bt_fire.js). 구글 호출 없음. 앱 변경 없음. 정보 제공용
from bt_fire import *
RULES = ("계속 보유", "바로 팔기", "꼭대기 -15%", "꼭대기 -20%", "꼭대기 -30%", "주봉 하이킨아시 꺾임", "주봉 7SMMA 이탈", "고점 낮아짐(일봉)", "고점·저점 낮아짐(일봉)", "고점 낮아짐(주봉)")
def trail(o, h, l, c, s, z, pk, x):                              # s일 시가부터 보유. 전날까지의 최고가에서 x만큼 빠지면 그 가격에(갭이면 시가에) 팖. (판 값, 판 날)
    for k in range(s, z + 1):
        st = pk * (1 - x)
        if o[k] <= st: return o[k], k
        if l[k] <= st: return st, k
        pk = max(pk, h[k])
    return c[z], z
def turns(w):                                                    # 주마다 '꺾인 상태'인지: 하이킨아시 음봉 / 종가가 7SMMA 아래. 그 주까지의 봉만 씀
    o, h, l, c = w["ao"], w["ah"], w["al"], w["ac"]; n = len(c); hc = (o + h + l + c) / 4; ho = np.zeros(n); ho[0] = (o[0] + c[0]) / 2
    for i in range(1, n): ho[i] = (ho[i-1] + hc[i-1]) / 2
    m = np.full(n, np.nan); m[6] = c[:7].mean()
    for i in range(7, n): m[i] = (m[i-1] * 6 + c[i]) / 7
    return hc < ho, c < m
def weekout(bad, w, o, c, i, z):                                 # i주 다음 주부터, 꺾인 주가 나오면 그다음 주 첫 시가에 팖
    for k in range(i + 1, len(bad) - 1):
        d = int(w["e"][k]) + 1
        if d > z: break
        if bad[k]: return o[d], d
    return c[z], z
def dow(h, l, m):                                                # 다우 이론: 봉마다 (고점이 앞 고점보다 낮아졌나, 저점도 낮아졌나). 고점·저점은 앞뒤 m봉보다 높은/낮은 봉이고, m봉이 지나야 확인됨 (그때부터만 씀)
    n = len(h); a = np.zeros(n, bool); b = np.zeros(n, bool); ph = []; pl = []; new = np.zeros(n, bool)
    for d in range(2 * m, n):
        i = d - m
        if h[i] >= h[i-m:d+1].max(): ph.append(h[i]); new[d] = True
        if l[i] <= l[i-m:d+1].min(): pl.append(l[i]); new[d] = True
        a[d] = len(ph) > 1 and ph[-1] < ph[-2]; b[d] = a[d] and len(pl) > 1 and pl[-1] < pl[-2]
    return a & new, b & new                                      # 새 고점·저점이 확인된 날에만 켜짐
def dayout(sig, o, c, s, z):                                     # 보유 중 신호가 켜지면 다음 날 시가에 팖
    k = np.where(sig[s:z])[0]; return (o[s + k[0] + 1], s + int(k[0]) + 1) if len(k) else (c[z], z)
def one(o, h, l, c, w, T, i, s, z, pk):                          # 모든 방법의 결과 (s일 시가 = 0%)
    e = o[s]; r = {"계속 보유": (c[z], z), "바로 팔기": (e, s)}
    for x in (15, 20, 30): r["꼭대기 -%d%%" % x] = trail(o, h, l, c, s, z, pk, x / 100)
    r["주봉 하이킨아시 꺾임"] = weekout(T[0], w, o, c, i, z); r["주봉 7SMMA 이탈"] = weekout(T[1], w, o, c, i, z)
    r["고점 낮아짐(일봉)"] = dayout(T[2], o, c, s, z); r["고점·저점 낮아짐(일봉)"] = dayout(T[3], o, c, s, z); r["고점 낮아짐(주봉)"] = weekout(T[4], w, o, c, i, z)
    return {k: ((p / e - 1) * 100, (d - s) / 5) for k, (p, d) in r.items()}
def main():
    sys.stdout.reconfigure(encoding="utf-8"); print("🔥 첫 주봉 초고점 뒤 파는 방법 비교. 들고 있던 사람이 다음 거래일 시가(=0%)부터 1년(252일), 판 뒤에는 현금 0%, 배당 포함, 매도 비용·세금 안 뺌")
    print("고점 낮아짐 = 앞뒤 5일(주봉은 2주)보다 높은 고점이 앞 고점보다 낮은 게 확인된 다음 날(다음 주) 시가에 팖. 확인에 5일(2주)이 걸리는 것까지 넣음")
    print("⚠ 상장폐지 종목이 없으면 결과가 좋게 나온다 (이 자료에는 지금 살아 있는 종목만 있음)"); D = load(); S = {}
    for k in ("미국 대형주", "미국 아무 종목(추첨)"): S.update(D["G"][k][1])
    W = {t: weekly(x) for t, x in S.items()}; F = fires(W); R = []
    for t, w in W.items():
        n = len(w["c"])
        if n < 100: continue
        x = S[t]; f = (x["Adj Close"] / x.Close).values; o, h, l, c = [x[k].values.astype(float) * f for k in COLS[:4]]; N = len(c)
        g = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; hn = F[t][0]; T = turns(w) + dow(h, l, 5) + dow(w["ah"], w["al"], 2)[:1]; prev = -99
        for i in range(41, n - 1):
            if hn[i] != 1: continue
            if i - prev <= 5: prev = i; continue
            prev = i; s = int(w["e"][i]) + 1; z = s + 251
            if np.isnan(g[i]) or z >= N: continue
            pk = w["ah"][i]; R.append(dict(k=1, t=t, d=w["d"][i], g=g[i], top=(h[s:z+1].max() / o[s] - 1) * 100, r=one(o, h, l, c, w, T, i, s, z, pk)))
            up = np.where(h[s:s+126] >= pk * 1.2)[0]                 # 반년 안에 불이 뜬 주 고가보다 20% 더 오른 날이 나오면, 그다음 날부터 다시 잼 (더 오른 뒤의 상황)
            if len(up):
                a = s + int(up[0]); s2 = a + 1; z2 = s2 + 251
                if z2 < N: j = int(np.searchsorted(w["e"], a)); R.append(dict(k=2, t=t, d=w["d"][i], g=g[i], top=(h[s2:z2+1].max() / o[s2] - 1) * 100, r=one(o, h, l, c, w, T, j - 1 if a < w["e"][j] else j, s2, z2, h[s:a+1].max())))
    D = pd.DataFrame(R); rng = np.random.default_rng(7); mid = D[D.k == 1].d.sort_values().iloc[int((D.k == 1).sum()) // 2]
    def show(q, nm, ci):
        print("\n  ■ %s · %d건 종목 %d%s | 1년 안 꼭대기 중앙 %+.0f%%" % (nm, len(q), q.t.nunique(), "  ⚠ 표본 부족" if len(q) < 30 else "", q.top.median() if len(q) else 0))
        if len(q) < 10: return
        hold = np.array([r["계속 보유"][0] for r in q.r]); ts = q.t.values; u = [np.where(ts == a)[0] for a in np.unique(ts)]
        for k in RULES:
            v = np.array([r[k][0] for r in q.r]); wk = np.array([r[k][1] for r in q.r]); s = ""
            if ci and k not in ("계속 보유",) and len(u) >= 15:
                dd = v - hold; sm = np.array([[dd[a].sum(), len(a)] for a in u]); b = rng.integers(0, len(u), (2000, len(u))); lo, hi = np.percentile(sm[b, 0].sum(1) / sm[b, 1].sum(1), [2.5, 97.5]); s = " | 보유보다 평균 %+.1f%%p (%+.0f~%+.0f) %s" % (dd.mean(), lo, hi, "뚜렷" if lo * hi > 0 else "우연일 수 있음")
            print("    %-16s 평균 %+6.1f%% 중앙 %+6.1f%% 이익 %3.0f%% 하위10%% %+4.0f%% 최악 %+4.0f%% 상위10%% %+4.0f%% | 판 때 중앙 %2.0f주%s" % (k, v.mean(), np.median(v), (v > 0).mean() * 100, np.percentile(v, 10), v.min(), np.percentile(v, 90), np.median(wk), s))
    for kk, nm in ((1, "[1] 첫 불이 뜬 다음 날부터"), (2, "[2] 첫 불 뒤 고가보다 20% 더 오른 다음 날부터")):
        for lab, m in (("전체 기간", lambda q: q), ("앞 절반(~%s)" % str(mid)[:7], lambda q: q[q.d < mid]), ("뒤 절반(%s~)" % str(mid)[:7], lambda q: q[q.d >= mid])):
            q = m(D[D.k == kk]); print("\n===== %s · %s =====" % (nm, lab))
            for b, lo, hi in (("40주선 +60% 미만", -9, .6), ("+60~100%", .6, 1), ("+100% 이상 (NTSK 자리)", 1, 99), ("그중 +150% 이상", 1.5, 99)): show(q[(q.g >= lo) & (q.g < hi)], b, lab == "전체 기간")
if __name__ == "__main__": main()
