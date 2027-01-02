# [4차] 실제 앱에 넣을 후보만 직접 비교 (20주선 = 100일선 포함)
# [3차] 왜 약한지 분해(매수 신호 자체의 힘 · 고르는 순서 · 매도) + 매수4×순서3×매도3×시장2=72안을 앞 기간으로만 고르고 뒤 기간으로 확인
# [2차] 표본을 바꿔도 나은지: 무작위 상장 종목 전체 + 두 목록을 반씩 30번 뽑아 비교
# 추천 자동 편입(gs/BotFollow.gs botFollowRun) 규칙을 계좌 단위로 재현하고 미리 정한 개선안 비교. 5종목·하루 새로 2종목·최근 1달 상승률 순
# 진입 = (가) 20선 기울기 +1% 첫 돌파(slopeBuyNow 8조건) (나) 주봉 하이킨아시 음봉→양봉 전환(그 주 동안). 지금 매도 = 20선 기울기 마이너스
import sys
src = open("tools/bots_fix.py", encoding="utf-8").read(); A = src.split("# ---- 일봉봇")[0]; C = "def st(e)" + src.split("def st(e)")[1].split("DV = {")[0]; S = "P = [(" + src.split("P = [(")[1].split('study("일봉봇 · 봇')[0]
A = A.replace("for i in range(0, len(allt), 40):\n    try: d = yf", 'allt = sorted(set(WIDE) | {"SPY"})\nfor i in range(0, len(allt), 40):\n    try: d = yf')
A = A.split("B = {}\nfor t in raw")[0] + "B = {}\n" + "sp = raw" + A.split("\nsp = raw")[1]
A = A.replace("free = slots - len(pos)", "free = slots - len(pos); nb = 0").replace("if free <= 0: break", "if free <= 0 or nb >= 2: break").replace("free -= 1", "free -= 1; nb += 1"); assert "nb >= 2" in A
exec(A); exec(C); exec(S)
def build(x):
    o, h, l, c = [x[k] for k in AG]; n = len(c); m20, m50, m100, m200 = [c.rolling(k).mean() for k in (20, 50, 100, 200)]; sl = (m20 / m20.shift(5) - 1) * 100
    t = np.arange(130) - 64.5; y = np.log(c.values); tr = np.full(n, np.nan)
    if n > 131: tr[129:] = np.convolve(y, t[::-1], "valid") / (t ** 2).sum() * 252 * 100
    TR = np.maximum(h - l, np.maximum((h - c.shift()).abs(), (l - c.shift()).abs())); ch = 100 * np.log(TR.rolling(30).sum() / (h.rolling(30).max() - l.rolling(30).min())) / np.log(30)
    bw = (h.rolling(250).max() / l.rolling(250).min() - 1) * 100; mr = mred(x); near = c >= .6 * h.rolling(250, min_periods=60).max()
    s1 = (tr >= 10) & (bw >= 60) & (ch <= 50) & (sl >= 1) & (sl.shift() < 1) & (c > m200) & (m200 > m200.shift(20)) & ~mr & near
    W = x.resample("W-FRI").agg(AG).dropna(); g = np.array(f12["ha_green"](*[W[k].values for k in AG])); wl = W.Low.values; fl = np.zeros(len(W), bool)
    for i in range(30, len(W)):
        if g[i] and not g[i-1]:
            a = i - 1
            while a > 0 and not g[a-1]: a -= 1
            f = wl[a:i+1].min(); p = wl[max(0, a-26):a]; q = wl[max(0, a-52):a]; fl[i] = not (len(p) and f / p.min() - 1 <= -.10) and not (len(q) and f < q.min())
    last = pd.Series(x.index, x.index).resample("W-FRI").last().dropna(); ev = pd.Series(False, x.index); ev[last.reindex(W.index).values[fl]] = True
    s2 = ev.rolling(5).max().fillna(0).astype(bool) & (c > m200) & ~((c < m50) & (m50 < m50.shift(20))) & (c >= 3)
    d = c.diff(); gg = d.clip(lower=0).ewm(alpha=1/14, adjust=False).mean(); ll = (-d.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean(); rs = 100 - 100 / (1 + gg / ll)
    up = (c > m200) & (m200 > m200.shift(20)) & ~mr & near & (c >= 5); pb = up & (rs < 40); hi = up & (c >= h.rolling(250, min_periods=200).max().shift(1)); vol = np.log(c).diff().rolling(63).std()
    return pd.DataFrame(dict(up=up, pb=pb, hi=hi, rv=(c / c.shift(126) - 1) / vol, m12=c.shift(21) / c.shift(252) - 1, vol=vol, o=o, c=c, s1=s1, s2=s2, mr=mr, sl=sl, m1=c / c.shift(21) - 1, m126=c / c.shift(126) - 1, s50=m50, s100=m100, s200=m200, lo55=l.rolling(55).min().shift(1), l1=np.nan), index=x.index).astype(float).reindex(IDX)
KEYS = ["up", "pb", "hi", "rv", "m12", "vol", "o", "c", "s1", "s2", "mr", "sl", "m1", "m126", "s50", "s100", "s200", "lo55", "l1"]
def rec(ent="both", mb=True, exit="slope", rank="m1", gate=False):
    def ex(M, k, j, p):
        c = M["c"][k, j]; p["r"] = max(p["r"], c); s = M["sl"][k, j]
        if exit == "slope": return s < 0
        if exit == "armed":                                       # 20선이 한 번 +1%까지 올라선 뒤에 꺾이면 매도. 그 전에는 55일 저가로만 손절
            if s >= 1: p["h"] = 1
            return s < 0 if p["h"] else c < M["lo55"][k, j]
        if exit == "s50": return c < M["s50"][k, j]
        if exit in ("s100", "s200"): return bool(FRI[k]) and c < M[exit][k, j]
        if exit == "lo55": return c < M["lo55"][k, j]
        return c < p["r"] * .8
    def ca(M, k):
        if gate and not MK[k]: return []
        z2 = (M["s2"][k] == 1) & ((M["mr"][k] == 0) | (not mb)); z = {"both": (M["s1"][k] == 1) | z2, "slope": M["s1"][k] == 1, "flip": z2}[ent]; J = np.where(z & (M[rank][k] == M[rank][k]))[0]; return list(J[np.argsort(-M[rank][k][J])])
    return ex, ca
V = {"0 현재": dict(mb=False), "1 월봉 음봉 전환 제외": {}, "2 1+20선 신호만": dict(ent="slope"), "3 1+전환 신호만": dict(ent="flip"), "4 1+20선 오른 뒤 꺾일 때만": dict(exit="armed"), "5 1+50일선 매도": dict(exit="s50"), "6 1+100일선(금요일)": dict(exit="s100"), "7 1+200일선(금요일)": dict(exit="s200"), "8 1+55일 저가": dict(exit="lo55"), "9 1+고점 -20%": dict(exit="tr"),
     "10 7+6개월 순": dict(exit="s200", rank="m126"), "11 8+6개월 순": dict(exit="lo55", rank="m126"), "12 10+시장 약하면 쉼": dict(exit="s200", rank="m126", gate=True), "13 2+200일선": dict(ent="slope", exit="s200"), "14 3+200일선": dict(ent="flip", exit="s200"), "15 6+6개월 순": dict(exit="s100", rank="m126"), "16 현재+6개월 순": dict(rank="m126"), "17 2+200일선+6개월 순": dict(ent="slope", exit="s200", rank="m126")}
for t in WIDE:
    if t in raw and len(raw[t]) > 400: B[t] = build(raw[t])
sys.path.insert(0, "tools"); from bt_c_lib import load
G = load()["G"]["미국 아무 종목(추첨)"][1]; R = []
for t, x in G.items():
    f = x["Adj Close"] / x.Close; y = pd.DataFrame({k: x[k] * f for k in AG}); y = y[y.index >= "2001-08-01"]
    if len(y) < 400: continue
    b = build(y); ok = ((x.Close * x.Volume).rolling(60).median() > 3e6) & (x.Close >= 5); ok = ok.reindex(IDX).fillna(False).astype(bool).values; b.loc[~ok, ["s1", "s2", "up", "pb", "hi"]] = 0; B["r_" + t] = b; R.append("r_" + t)

def mk(en, rk, ex, gate):
    def fx(M, k, j, p):
        c = M["c"][k, j]; p["r"] = max(p["r"], c)
        if ex == "tr": return c < p["r"] * .75
        if ex == "half" and not p["h"] and c >= p["e"] * 1.25: return "half"
        return bool(FRI[k]) and c < M["s200"][k, j]
    def ca(M, k):
        if gate and not MK[k]: return []
        z = (((M["s1"][k] == 1) | (M["s2"][k] == 1)) & (M["mr"][k] == 0)) if en == "sig" else M[en][k] == 1
        J = np.where(z & (M[rk][k] == M[rk][k]) & (M["m126"][k] > 0))[0]; return J[np.argsort(-M[rk][k][J])][:12]
    return fx, ca
U = {}
for un, L in {"넓은 목록": WIDE, "무작위 상장": R}.items(): U[un] = mats(L)

def cand(half=False, line="s200", gate=False, lose=None):
    def fx(M, k, j, p):
        c = M["c"][k, j]
        if half and not p["h"] and c >= p["e"] * 1.25: return "half"
        return bool(FRI[k]) and c < M[line][k, j]
    def ca(M, k):
        if gate and not MK[k]: return []
        z = ((M["s1"][k] == 1) | (M["s2"][k] == 1)) & (M["mr"][k] == 0); J = np.where(z & (M["m126"][k] == M["m126"][k]))[0]; return J[np.argsort(-M["m126"][k][J])]
    return fx, ca
V = {"0 현재": lambda: rec(mb=False), "A 절반(+25%)·200일선": lambda: cand(True), "B 200일선": lambda: cand(), "C 200일선·시장": lambda: cand(gate=True), "D 절반·200일선·시장": lambda: cand(True, gate=True), "E 20주선": lambda: cand(line="s100"), "F 절반·20주선": lambda: cand(True, "s100")}
rng = np.random.default_rng(123); S4 = {un: [sub(M, rng.choice(len(L), len(L) // 2, replace=False)) for _ in range(30)] for un, (L, M) in U.items()}
print("반씩 30번 중앙: 연수익 낙폭 승률 거래수 평균보유일 | 현재보다 나은 횟수 수익·낙폭·승률")
for pi in (0, 1, 2):
    for un in U:
        print(f"\n[{P[pi][0]} · {un}]"); Z = None
        for n, fn in V.items():
            q = []
            for m in S4[un]: e, t = loop(m, P[pi][1], P[pi][2], 5, *fn()); a = st(e); q.append((a[0], a[1], (t[:, 0] > 0).mean() * 100, len(t), t[:, 1].mean()))
            q = np.array(q); Z = q if Z is None else Z; z = np.median(q, axis=0); w = (q > Z).sum(axis=0)
            print(f"  {n:20s} {z[0]:6.1f}% {z[1]:5.0f}% {z[2]:3.0f}% {z[3]:4.0f}건 {z[4]:4.0f}일 | {w[0]:2d} {w[1]:2d} {w[2]:2d} /30")
        sys.stdout.flush()
