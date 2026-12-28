# 저점봇 신호와 일봉 매수 신호가 겹칠 때. 정보 제공용
from bt_c_lib import *
head("#6 저점봇 + 일봉 매수 신호 겹침"); D = load()
print("저점봇 = 앱과 같은 주봉 초저점(RSI 30↓ + 볼린저 하단), 주 마지막 거래일에 확정. 장기 하락·횡보 종목은 앱처럼 제외 / '거르기 전' = 그 제외를 안 한 것")
print("겹침 = 두 신호가 N거래일 안에 둘 다 뜸 → 나중 신호 다음 날 시가에 삼. 단독 = N거래일을 기다려도 다른 신호가 안 떠서 단독이 확정된 다음 날 시가에 삼 (미리 알 수 없는 걸 쓰지 않으려고)")
print("일봉 신호는 20일선 위에서만, 저점봇은 크게 빠진 주에만 떠서 원래 같이 뜨기 어려움 → 물어보신 0·3·5일 말고 10·20일도 참고로 넣음")
END = []
for nm in MAIN + ("한국 채권·금리 ETF", "미국 채권·금리 ETF"):
    m, S = D["G"][nm]; bot = features(S, {t: [0] for t in S}, 1); print("\n" + "=" * 10, nm, "· 종목 %d개" % len(S), "=" * 10)
    P = {}
    for t, x in S.items(): o, h, l, c, a = [x[k].values.astype(float) for k in COLS[:5]]; f = a / c; P[t] = (o * f, l * f, a, x.index, [b for b, _ in signals(o, h, l, c) if b >= 252])
    def ev(t, i, g):
        o, l, c, ix, _ = P[t]; n = len(c)
        if i + 1 >= n: return None
        e = o[i+1]; return dict(t=t, d=ix[i], g=g, f={H: ((c[i+H] / e - 1) * 100 - FEE, (l[i+1:i+H+1].min() / e - 1) * 100) for H in HS if i + H < n})
    for lab, key in (("저점봇", "low"), ("저점봇(거르기 전)", "lowAll")):
        nl = sum(len(b[key]) for b in bot.values()); print("\n---- %s 신호 %d건 · 일봉 신호 %d건" % (lab, nl, sum(len(p[4]) for p in P.values())))
        if not nl: continue
        for K in (0, 3, 5, 10, 20):
            E = []
            for t, p in P.items():
                L, B, ub, ul = bot[t][key], p[4], set(), set()
                for d, i, b in sorted((abs(i - b), i, b) for i in L for b in B if abs(i - b) <= K):       # 가까운 것끼리 한 번씩만 짝
                    if i in ul or b in ub: continue
                    ul.add(i); ub.add(b); E.append(ev(t, max(i, b), "겹침"))
                E += [ev(t, i + K, g) for g, v, u, w in (("저점봇만", L, ul, B), ("일봉만", B, ub, L)) for i in v if i not in u and not any(abs(i - z) <= K for z in w)]
            E = [q for q in E if q]; C = lambda g: (lambda q: q["g"] == g); nk = "같은 날" if K == 0 else "%d거래일 안%s" % (K, " (참고)" if K > 5 else ""); print("\n######## %s · 겹침 기준: %s" % (lab, nk))
            v = [q for q in E if q["g"] == "겹침"]; O = [q for q in E if q["g"] == "저점봇만"]
            if K in (0, 3): [print("  %-8s %2d일" % (g, H), cell([q for q in E if q["g"] == g], H)) for H in HS for g in ("겹침", "저점봇만", "일봉만")]
            else: groups(E, [(g, C(g)) for g in ("겹침", "저점봇만", "일봉만")])
            if len(v) >= 30: diff(E, C("겹침"), C("저점봇만"), "겹침 - 저점봇만"); diff(E, C("겹침"), C("일봉만"), "겹침 - 일봉만")
            mean = lambda V: np.mean([q["f"][30][0] for q in V if 30 in q["f"]]) if any(30 in q["f"] for q in V) else float("nan")
            n30 = sum(30 in q["f"] for q in v); END.append("%s · %s · %s: 겹침 %d건 30일 평균 %+.1f%% / 저점봇만 %d건 %+.1f%% / 일봉만 %+.1f%%%s" % (nm, lab, nk, n30, mean(v), sum(30 in q["f"] for q in O), mean(O), mean([q for q in E if q["g"] == "일봉만"]), warn(n30)))
print("\n[요약] 겹침이 단독보다 나은가? (30거래일 뒤)"); print("\n".join("  " + x for x in END))
