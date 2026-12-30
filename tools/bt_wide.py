# 미국 상장 보통주 전부로 넓혀 과열(HUMP_TB)·빨간 띠 최고점(PEAK_TB)·파는 법을 다시 셈. 규칙은 bt_rsi3app·bt_redpeak·bt_redday 그대로. 구글 호출 없음. 앱 변경 없음
import time
from bt_redday import *
DV = 1e6                                                       # 미리 정한 기준: 그 자리 앞 60일 하루 거래대금 중앙이 100만 달러 이상만 (너무 적은 종목은 실제로 팔기 어렵고 값이 튐)
def names():
    out = set()
    for u, etf, tst in (("https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt", 6, 3), ("https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt", 4, 6)):
        for ln in urllib.request.urlopen(u, timeout=30).read().decode().splitlines()[1:]:
            p = ln.split("|")
            if len(p) > 6 and p[etf] != "Y" and p[tst] != "Y" and p[0].isalpha() and len(p[0]) <= 5 and not re.search(r"Warrant|Units?\b|Rights?\b|Preferred|Notes|Acquisition|Debenture|Fund\b|Depositary Shares, each", p[1]): out.add(p[0])
    return sorted(out | set(US))
def fetch(ts, n=60):
    import yfinance as yf
    miss = list(ts)
    for r in range(3):
        nxt = []
        for i in range(0, len(miss), n):
            p = miss[i:i+n]
            try: d = yf.download(p, start="1994-01-01", interval="1d", auto_adjust=False, progress=False, group_by="ticker", threads=True)
            except Exception: nxt += p; continue
            for t in p:
                x = d[t].dropna(subset=COLS) if t in d.columns.get_level_values(0) else None
                if x is None or not len(x): nxt.append(t); continue
                x = x[(x[COLS[:5]] > 0).all(axis=1)][COLS]
                if len(x) >= 400: yield t, x
        miss = nxt
        if not miss: break
        time.sleep(20)
    print("끝까지 못 받은 종목 %d개" % len(miss))
def one(t, x):                                                 # 종목 하나 -> (과열 덩어리 줄, 빨간 띠 줄)
    w = weekly(x); n = len(w["c"]); A = []; B = []
    if n < 100: return A, B
    r = rs(w["ac"], 14); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; wo, wh, wl, wc = w["ao"], w["ah"], w["al"], w["ac"]; H = humps(r, wh)
    if not H: return A, B
    f = (x["Adj Close"] / x["Close"]).values; o, h, l, c = [x[k].values * f for k in ("Open", "High", "Low", "Close")]; N = len(c); m = pd.Series(c).rolling(20).mean().values; ix = pd.DatetimeIndex(x.index); e_ = w["e"]; dv = (x.Close * x.Volume).rolling(60, min_periods=20).median().values
    j = np.r_[1, c[1:] / c[:-1]]; j2 = np.r_[1, o[1:] / c[:-1]]; bad = np.r_[0, np.cumsum((j > 6) | (j < 1 / 6) | (j2 > 6) | (j2 < 1 / 6) | (h > 6 * np.maximum(o, c)) | (l * 6 < np.minimum(o, c)))]; bd = lambda a, b: bad[min(N, b + 1)] - bad[max(0, a)] > 0     # 하루 6배 넘게 뛴 값 = 병합·오류로 보고 뺌
    for z in H:
        s = z["e"] + 1; g = G[z["a"]:z["e"]+1]
        if s + 52 <= n and not np.isnan(g).all(): i = e_[z["e"]]; A.append(dict(t=t, d=w["d"][z["e"]], k=z["k"], g=np.nanmax(g) * 100, r52=(wc[s+51] / wo[s] - 1) * 100, m52=(wl[s:s+52].min() / wo[s] - 1) * 100, np=wh[s:s+52].max() > z["top"], dv=dv[i], bad=bd(e_[z["a"]] - 200, e_[s+51])))
        q = [i for i in range(z["a"], z["e"] + 1) if r[i] >= 73 and G[i] >= 1.5]
        if not q or q[0] + 53 > n: continue
        q = q[0]; s = q + 1; b = e_[q] + 1; E = e_[s+51]; p = o[b]; hh, ll = wh[s:s+52], wl[s:s+52]; p30, pw, br = peak(hh, ll, p, .3); y = lowerhigh(wo, wh, wl, wc, q, s + 51); e1 = daybreak(c, m, b, E); re_ = z["e"] + 1
        P = [p, wo[re_] if re_ <= s + 51 else c[E], y[1] if y else c[E], o[e1+1] if e1 is not None else c[E], c[E]]; W = [0, min(re_, s + 51) - s, (y[0] if y else s + 51) - s, ((e1 + 1 if e1 is not None else E) - b) / 5, 51]
        k = dayfail(c, m, e1, min(e1 + 60, N - 1))[0] if e1 is not None else None
        B.append(dict(t=t, d=w["d"][q], g=G[q] * 100, p30=(p30 / p - 1) * 100, pw=pw, br=br, y1=(hh.max() / p - 1) * 100, dn13=(ll[:13].min() / p - 1) * 100, r52=(wc[s+51] / p - 1) * 100, tb=k, dv=dv[b-1], bad=bd(e_[q] - 200, E), **{"s%d" % i: (v / p - 1) * 100 for i, v in enumerate(P)}, **{"w%d" % i: v for i, v in enumerate(W)}))
    return A, B
def show(A, B, nm):
    pc = lambda v: v.mean() * 100; print("\n######## %s ########" % nm); A = pd.DataFrame(A); B = pd.DataFrame(B)
    def boot(d, tk, R=1000):
        g = np.random.default_rng(1); u, k = np.unique(tk, return_inverse=True); S = np.bincount(k, d); C = np.bincount(k); I = g.integers(0, len(u), (R, len(u))); v = S[I].sum(1) / C[I].sum(1); return np.percentile(v, 2.5), np.percentile(v, 97.5)
    print("===== 과열이 꺾인 걸 확인한 다음 주 시가 (HUMP_TB) =====")
    for hi, lo in ((30, -999), (60, 30), (100, 60), (150, 100), (1e9, 150)):
        q = A[(A.g >= lo) & (A.g < hi)]
        if len(q) < 5: continue
        mid = q.d.median(); a, b = q[q.d < mid], q[q.d >= mid]; bb = boot((q.m52 <= -30).values * 100., q.t.values); print("  %4s~%4s%% %6d건 종목 %4d | 1년 안 -30%%↓ %.1f%% (%.0f~%.0f, 앞뒤 절반 %.0f/%.0f) · 고점 다시 넘음 %.1f%% (%.0f/%.0f) · 1년 뒤 더 높음 %.1f%% (%.0f/%.0f) · 중앙 %+.0f%%" % (lo, "" if hi > 1e8 else hi, len(q), q.t.nunique(), pc(q.m52 <= -30), bb[0], bb[1], pc(a.m52 <= -30), pc(b.m52 <= -30), pc(q.np), pc(a.np), pc(b.np), pc(q.r52 > 0), pc(a.r52 > 0), pc(b.r52 > 0), q.r52.median()))
    print("===== 빨간 띠(+150%) 처음 켜진 다음 주 시가 (PEAK_TB) =====")
    mid = B.d.median(); Y = pd.DatetimeIndex(B.d).year; print("  연도별: " + " ".join("%d:%d" % (y, (Y == y).sum()) for y in sorted(set(Y))))
    for x, q in (("모두", B), ("앞 절반", B[B.d < mid]), ("뒤 절반", B[B.d >= mid]), ("+150~200%", B[B.g < 200]), ("+200%↑", B[B.g >= 200])):
        if len(q) < 5: continue
        Q = lambda v: " ".join("%d%%째 %+.0f%%" % (a * 100, v.quantile(a)) for a in (.1, .25, .5, .75, .9)); print("  ■ %s %d건 종목 %d\n     30%% 빠지기 전 최고점 %s | 10%%도 못 감 %.0f%% · 30%%↑ %.0f%% · 100%%↑ %.0f%% · 4주 안 %.0f%%\n     1년 안 최고점 %s | 20%%↑ %.0f%% · 30%%↑ %.0f%% | 최고가 대비 30%% 하락 겪음 %.1f%% | 13주 안 -20%%↓ %.0f%% | 1년 뒤 더 높음 %.0f%% 중앙 %+.0f%%" % (x, len(q), q.t.nunique(), Q(q.p30), pc(q.p30 < 10), pc(q.p30 >= 30), pc(q.p30 >= 100), pc(q.pw <= 4), Q(q.y1), pc(q.y1 >= 20), pc(q.y1 >= 30), pc(q.br), pc(q.dn13 <= -20), pc(q.r52 > 0), q.r52.median()))
        for i, k in enumerate(("바로", "주봉 RSI 꺾임", "고점 낮아지고 저점 깨짐", "일봉 20일선 이탈", "1년 보유")):
            v = q["s%d" % i]; d = v[v.abs() > 1e-9]; bb = boot((d > 0).values * 100., q.t[d.index].values) if len(d) else (0, 0); print("       %-14s 판 값 중앙 %+.0f%% 평균 %+.0f%% (위아래 1%% 뺀 평균 %+.0f%%) 나쁜 10%% %+.0f%% 좋은 10%% %+.0f%% | 바로보다 나음 %.0f%% (%.0f~%.0f) | 중앙 %.1f주" % (k, v.median(), v.mean(), v.clip(v.quantile(.01), v.quantile(.99)).mean(), v.quantile(.1), v.quantile(.9), pc(v > 0), bb[0], bb[1], q["w%d" % i].median()))
        print("       20일선 이탈 뒤: 다시 넘음 %.0f%% · 막히고 다시 하락 %.0f%%" % (pc(q.tb == "up"), pc(q.tb == "fail")))
def main():
    sys.stdout.reconfigure(encoding="utf-8"); T = names(); A = []; B = []; k = 0; t0 = time.time(); err = 0; old = set(US)
    for t, x in fetch(T):
        k += 1
        try: a, b = one(t, x); A += a; B += b
        except Exception as e: err += 1; print("  계산 실패 %s %s" % (t, repr(e)[:80])) if err < 6 else None
    ok = lambda z: not z["bad"] and z["dv"] >= DV; print("목록 %d개 · 쓴 종목 %d개 · 계산 실패 %d · %.0f분 · ⚠ 상장폐지 종목 없음" % (len(T), k, err, (time.time() - t0) / 60)); print("빨간 띠: 전체 %d건 · 값 오류로 뺌 %d · 거래대금 부족으로 뺌 %d · 남음 %d" % (len(B), sum(z["bad"] for z in B), sum(not z["bad"] and not z["dv"] >= DV for z in B), sum(map(ok, B))))
    show([z for z in A if ok(z)], [z for z in B if ok(z)], "거래대금 하루 100만 달러 이상 (화면에 쓸 숫자)"); show([z for z in A if not z["bad"]], [z for z in B if not z["bad"]], "거래대금 안 거름 (견주기)"); b = [z for z in B if ok(z) and z["dv"] >= 1e7]
    if len(b) > 20: show([z for z in A if ok(z) and z["dv"] >= 1e7], b, "거래대금 하루 1,000만 달러 이상 (견주기)")
if __name__ == "__main__": main()
