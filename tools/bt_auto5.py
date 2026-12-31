# 새 매매 방식 후보 3차 (가) '강한 자산 갈아타기'를 고를 때 안 본 옛 기간(1997~2005)에 뮤추얼펀드·지수로 확인 (나) 기간·날짜 운을 빼려고 여러 설정을 섞음 (다) 지수가 크게 빠졌을 때 사서 1·3·6달 들기, 1985년부터. 구글 호출 없음. 앱 변경 없음
from bt_auto3 import *
def blend(P, C, n, looks=((63,), (126,), (252,)), offs=(0, 5, 10, 15)): return sum(pick(P, C, n, l, o).reindex(columns=C).fillna(0) for l in looks for o in offs) / (len(looks) * len(offs))
def dips(o, c, q, hs=(21, 63, 126), gap=63):                   # q 처음 참이 된 날 다음 날 시가에 삼. gap 거래일 안에 다시 뜨면 안 셈
    out = []; last = -10 ** 9
    for i in np.flatnonzero(q):
        if i - last < gap or i + 2 >= len(c): continue
        last = i; out.append((i, [c[i+h] / o[i+1] - 1 if i + h < len(c) else np.nan for h in hs], min(c[i+1:i+127]) / o[i+1] - 1))
    return out
def main():
    sys.stdout.reconfigure(encoding="utf-8"); F = {"VFINX": "S&P500", "^NDX": "나스닥100", "VGTSX": "해외", "VEIEX": "신흥국", "VUSTX": "장기채"}; D = {t: x["Adj Close"] for t, x in fetch(list(F) + AS)}; O = [t for t in F if t in D]; Q = pd.DataFrame({t: D[t] for t in O}).sort_index(); Q = Q[Q[O[0]].notna()].ffill(); pr = lambda nm, w, P, T: print("■ %-30s" % nm + " | ".join("%s 연 %+.1f%% 낙폭 %.0f%% 샤프 %.2f 회전 %.1f" % ((k,) + stat(w, P, a, b)[:4]) for k, a, b in T))
    T = (("1997-06~2005-05 (안 본 기간)", "1997-06-01", "2005-05-31"), ("2000~2002", "2000-01-01", "2002-12-31"), ("2005-06~", "2005-06-01", None)); print("(가) 옛 자료: " + ", ".join("%s %s부터" % (F[t], str(D[t].index[0])[:10]) for t in O) + " · 금 없음")
    for t in O[:2]: pr(F[t] + " 보유", pd.DataFrame({t: 1.}, index=Q.index), Q, T)
    for n in (1, 2): pr("강한 자산 %d개 (3·6·12)" % n, pick(Q, O, n, (63, 126, 252)), Q, T); pr("강한 자산 %d개 섞음(12설정)" % n, blend(Q, O, n), Q, T)
    P = pd.DataFrame({t: D[t] for t in AS}).sort_index(); P = P[P.SPY.notna() & P.QQQ.notna()].ffill(); T = (("전체", "2006-03-01", None), ("~2014", "2006-03-01", "2014-12-31"), ("2015~", "2015-01-01", None), ("2021~", "2021-01-01", None)); print("(나) ETF 6개, 운을 뺀 섞음"); H = lambda **k: monthly(pd.DataFrame(k, index=P.index, dtype=float)); bl = blend(P, AS, 2)
    for nm, w in (("S&P500 보유", H(SPY=1.)), ("나스닥100 보유", H(QQQ=1.)), ("강한 자산 2개 섞음(12설정)", bl), ("강한 자산 1개 섞음", blend(P, AS, 1)), ("강한 자산 3개 섞음", blend(P, AS, 3)), ("QQQ GLD TLT 1개 섞음", blend(P, ["QQQ", "GLD", "TLT"], 1)), ("SPY GLD TLT 1개 섞음", blend(P, ["SPY", "GLD", "TLT"], 1)), ("QQQ 반 + 섞음 반", bl.reindex(columns=AS).fillna(0) * .5 + H(QQQ=.5).reindex(columns=AS).fillna(0)), ("QQQ 60 GLD 40", H(QQQ=.6, GLD=.4)), ("QQQ 60 GLD 20 TLT 20", H(QQQ=.6, GLD=.2, TLT=.2))): pr(nm, w, P, T)
    print("(다) 지수가 크게 빠진 날 다음 날 사기 (배당 뺌, 비용 안 뺌). 3달 안에 또 뜬 건 안 셈"); ds = {t: x for t, x in fetch(["^GSPC", "^NDX", "^VIX"], 1)}; vx = ds["^VIX"].Close if "^VIX" in ds else None
    for t, nm in (("^GSPC", "S&P500"), ("^NDX", "나스닥100")):
        if t not in ds: print("   자료 없음 " + nm); continue
        x = ds[t]; o, c = x.Open.values, x.Close.values; C = pd.Series(c); dd = c / np.maximum.accumulate(c) - 1; m2 = C.rolling(200).mean().values; r2 = rsi(c, 2); v = vx.reindex(x.index).values if vx is not None else np.full(len(c), np.nan); r5 = c / C.shift(5).values - 1; cr = lambda g: (dd <= -g) & (np.r_[0, dd[:-1]] > -g); pk = pd.Series(v).shift(1).rolling(10).max().values
        S = [("아무 날 (21일마다)", np.arange(len(c)) % 21 == 0, 1)] + [("고점 -%d%% 처음" % (g * 100), cr(g), 63) for g in (.05, .1, .15, .2, .3)] + [("닷새 -7%↓", r5 <= -.07, 63), ("닷새 -7%↓ + 200일선 위", (r5 <= -.07) & (c > m2), 63), ("VIX 30 넘음", v >= 30, 63), ("VIX 40 넘음", v >= 40, 63), ("VIX 30 넘었다 25 아래로", (pk >= 30) & (v < 25), 63), ("고점 -10%↓ 겪고 50일선 회복", (pd.Series(dd).rolling(60).min().values <= -.1) & (c > C.rolling(50).mean().values) & (C.shift(1).values <= C.rolling(50).mean().shift(1).values), 63), ("고점 -10%↓ 겪고 200일선 회복", (pd.Series(dd).rolling(120).min().values <= -.1) & (c > m2) & (C.shift(1).values <= pd.Series(m2).shift(1).values), 63)]
        print("  [%s] %s부터" % (nm, str(x.index[0])[:10]))
        for k, q, g in S:
            for lab, a, b in (("전체", "1985", "2100"), ("2010~", "2010", "2100")):
                Z = [z for z in dips(o, c, np.nan_to_num(q).astype(bool), gap=g) if a <= str(x.index[z[0]])[:4] < b]
                if len(Z) < 3: continue
                M = np.array([z[1] for z in Z], float); f = lambda i: "%d%%·%+.1f%%" % ((M[~np.isnan(M[:, i]), i] > 0).mean() * 100, np.nanmean(M[:, i]) * 100); print("   %-26s %-5s %4d번 | 오른 비율·평균 1달 %s 3달 %s 6달 %s | 6달 안 최저 중앙 %+.0f%% 최악 %+.0f%%" % (k, lab, len(Z), f(0), f(1), f(2), np.median([z[2] for z in Z]) * 100, min(z[2] for z in Z) * 100))
if __name__ == "__main__": main()
