# 매도 방법 비교: 같은 매수 신호, 파는 방법만 바꿈. 정보 제공용
from bt_c_lib import *
STOP = 0.10
def week_ha(ix, o, h, l, c):                                    # 주 마지막 거래일에만 확정되는 주봉 하이킨아시 색 (1 양봉 / 0 음봉 / -1 아직 안 끝난 주)
    n = len(c); wk = np.array([(d.toordinal() - 1) // 7 for d in ix]); out = np.full(n, -1); ho = hc = None; s = 0
    for i in range(n):
        if i and wk[i] != wk[i-1]: s = i
        if i + 1 < n and wk[i+1] != wk[i]:
            O, H, L, C = o[s], h[s:i+1].max(), l[s:i+1].min(), c[i]; ho2 = (O + C) / 2 if ho is None else (ho + hc) / 2; hc = (O + H + L + C) / 4; ho = ho2; out[i] = int(hc > ho)
    return out
def exits(ix, o, h, l, c, ao, ah, al, ac):                      # 방법별 '그날 종가에 매도 결정' 표시. ⑤는 산 뒤 최고가가 필요해 따로
    n = len(c); be, se = flags(o, h, l, c); m20 = pd.Series(c).rolling(20).mean().values; m50 = pd.Series(ac).rolling(50).mean().values; pv = lambda x: np.r_[False, x[:-1]]
    with np.errstate(invalid="ignore"): b20, b20x, b50 = c < m20, c < m20 * 0.97, ac < m50
    w = week_ha(ix, o, h, l, c); wx = np.zeros(n, bool); p = -1
    for i in range(n):
        if w[i] >= 0: wx[i] = w[i] == 0 and p == 1; p = w[i]
    tr = np.r_[ah[0] - al[0], np.maximum(ah[1:], ac[:-1]) - np.minimum(al[1:], ac[:-1])]; atr = pd.Series(tr).rolling(20).mean().values
    return be, {"지금: 매도 신호": se, "①": pv(se) & b20, "②": b20x, "③": b50 & ~pv(b50) & ~np.isnan(m50), "④": wx}, atr
def run(be, sx, atr, ao, al, ac, stop, trail=False):            # (산 날, 판 날, 파는 값, 손절인지). 팔고 난 다음부터 새 매수 신호를 받음
    n = len(ac); out = []; i = 252
    while i < n - 1:
        if not be[i]: i += 1; continue
        b = i + 1; e = ao[b]; sl = e * (1 - stop) if stop else 0; hi = 0; j = b; r = None
        while j < n:
            if al[j] <= sl: r = (b, j, min(ao[j], sl), 1); break
            hi = max(hi, ac[j])
            if j + 1 < n and (ac[j] < hi - 3 * atr[j] if trail else sx[j]): 
                r = (b, j + 1, ao[j+1], 0); break
            j += 1
        if r is None: out.append((b, n - 1, ac[-1], 2)); break
        out.append(r); i = r[1] if not r[3] else r[1]           # 판 날 종가에 새 신호가 뜨면 다음 날 다시 살 수 있음
    return out
NAMES = [("지금: 매도 신호", "지금: 매도 신호 (손절선 없음)", 0), ("지금: 매도 신호", "지금 + -10% 손절", STOP), ("①", "① 다음 날도 20일선 아래", STOP), ("②", "② 20일선 -3% 이탈", STOP), ("③", "③ 50일선 이탈", STOP), ("④", "④ 주봉 음봉 전환", STOP), ("⑤", "⑤ 최고가에서 변동폭 3배 하락", STOP)]
def group(S):
    T = {n: [] for _, n, _ in NAMES}; firsts = []
    for t, x in S.items():
        o, h, l, c, a = [x[k].values.astype(float) for k in COLS[:5]]; f = a / c; ao, ah, al, ac = o * f, h * f, l * f, a; ix = x.index; n = len(c)
        if n < 260: continue
        firsts.append(ix[252]); be, X, atr = exits(ix, o, h, l, c, ao, ah, al, ac)
        for k, nm, st in NAMES:
            for b, s, px, why in run(be, X.get(k), atr, ao, al, ac, st, k == "⑤"):
                if s == b: cv = np.array([px / ao[b] - 1])
                else: cv = np.r_[ac[b] / ao[b] - 1, ac[b+1:s] / ac[b:s-1] - 1, px / ac[s-1] - 1]
                cv[0] -= FEE / 100; T[nm].append(dict(t=t, b=ix[b], r=(px / ao[b] - 1) * 100 - FEE, n=s - b, why=why, d=ix[b:s+1], cv=cv))
    return T, firsts
def daily(L, firsts, cal):
    p = pd.Series(np.arange(len(cal)), cal); R, N = np.zeros(len(cal)), np.zeros(len(cal))
    for q in L: k = p[q["d"]].values; R[k] += q["cv"]; N[k] += 1
    f = np.sort(np.array(firsts, dtype="datetime64[ns]")); live = np.maximum(np.searchsorted(f, cal.values.astype("datetime64[ns]"), side="right"), 1); return pd.Series(R / live, cal), pd.Series(N / live, cal)
def ci(x):                                                      # 달 단위로 다시 뽑은 연 차이의 95% 범위
    m = x.groupby([x.index.year, x.index.month]).sum().values; g = np.random.default_rng(7); s = m[g.integers(0, len(m), (3000, len(m)))].mean(1) * 1200; a, b = np.percentile(s, [2.5, 97.5]); return "%+.1f%%p (%+.1f ~ %+.1f) %s" % (m.mean() * 1200, a, b, "뚜렷" if a * b > 0 else "우연일 수 있음")
def main():
    head("매도 방법 비교 (매수 신호는 모두 같고 파는 방법만 다름)"); D = load()
    print("공통: 산 값에서 -10% 닿으면 손절(시가가 더 낮으면 시가). 나머지는 종가로 판단하고 다음 날 시가에 팖. 매수 신호는 점수로 거르지 않음")
    print("① 매도 신호 다음 날 종가도 20일선 아래면 매도 ② 종가가 20일선보다 3%% 넘게 아래 ③ 종가가 50일선 위에서 아래로 내려감 ④ 끝난 주봉(하이킨아시)이 양봉→음봉 ⑤ 산 뒤 최고 종가에서 하루 평균 변동폭(20일)의 3배 넘게 하락".replace("%%", "%"))
    print("효율 = 연 수익 ÷ 투자비중 (오래 들고 있어서 번 건지, 잘 팔아서 번 건지 구분). '비중 맞춘 차이' = 지금 방법을 같은 비중만큼 늘렸다고 치고 뺀 차이")
    for nm in MAIN:
        m, S = D["G"][nm]; T, F = group(S); cal = pd.DatetimeIndex(sorted({d for x in S.values() for d in x.index})); cal = cal[cal >= min(q["b"] for v in T.values() for q in v)]
        Z = {n: daily(L, F, cal) for n, L in T.items()}; mid = cal[len(cal) // 2]; print("\n" + "=" * 10, nm, "· 종목 %d개 · %s ~ %s" % (len(S), cal[0].date(), cal[-1].date()), "=" * 10); base = NAMES[0][1]
        for lab, k in (("전체", cal >= cal[0]), ("앞 절반(~%s)" % str(mid)[:7], cal < mid), ("뒤 절반(%s~)" % str(mid)[:7], cal >= mid)):
            print("\n[%s]" % lab)
            for n, L in T.items():
                R, N = Z[n][0][k], Z[n][1][k]; q = np.cumprod(1 + R.values); y = (R.index[-1] - R.index[0]).days / 365.25; an = (q[-1] ** (1 / y) - 1) * 100; dd = (q / np.maximum.accumulate(np.r_[1, q])[1:] - 1).min() * 100; inv = N.mean() * 100
                v = [z for z in L if (z["b"] < mid if lab[0] == "앞" else z["b"] >= mid if lab[0] == "뒤" else True)]; r = np.array([z["r"] for z in v])
                print("  %-22s %6d번 | 연 %+5.1f%% 낙폭 %4.0f%% 비중 %2.0f%% 효율 %.3f | 거래 평균 %+5.2f%% 중앙 %+5.2f%% 승률 %2.0f%% | -10%%↓ %4.1f%% +20%%↑ %4.1f%% 최악 %+.0f%% | %3.0f일 보유 | 손절 %2.0f%%%s" % (n, len(v), an, dd, inv, an / inv, r.mean(), np.median(r), (r > 0).mean() * 100, (r <= -10).mean() * 100, (r >= 20).mean() * 100, r.min(), np.mean([z["n"] for z in v]), np.mean([z["why"] == 1 for z in v]) * 100, warn(len(v))))
            print("  · 지금 방법과 차이 (연)"); R0, N0 = Z[base][0][k], Z[base][1][k]
            for n in T:
                if n != base: R, N = Z[n][0][k], Z[n][1][k]; print("    %-22s 수익 %s | 비중 맞춘 차이 %s" % (n, ci(R - R0), ci(R - R0 * (N.mean() / N0.mean()))))
if __name__ == "__main__": main()
