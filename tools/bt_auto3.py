# 새 매매 방식 후보 2차: 1차에서 남은 '강한 자산 2개(SPY QQQ EFA EEM TLT GLD, 3·6·12개월 평균, 200일선 위) 매달'이 우연인지 흔들어 봄. 기간·개수·바꾸는 날·자산 목록을 하나씩 바꿈. 구글 호출 없음. 앱 변경 없음
from bt_auto2 import *
EXTRA = "IWM IEF SHY DBC SOXX XLE LQD".split()
def at(w, off):                                                # 월말에서 off 거래일 전에 판단
    d = pd.Series(w.index.to_period("M"), w.index); left = d.groupby(d).cumcount(ascending=False); k = np.array(left == off); k[-1] = False if left.iloc[-1] == off and off == 0 else k[-1]; return w.where(pd.Series(k, w.index), axis=0).ffill().fillna(0)
def pick(P, C, n, look, off=0, ma=200, cash=None):
    s = sum(P[C] / P[C].shift(k) - 1 for k in look) / len(look); ok = s.notna() & (s > 0)
    if ma: ok &= P[C] > P[C].rolling(ma).mean()
    w = (s.where(ok).rank(axis=1, ascending=False) <= n).astype(float) / n
    if cash: w[cash] = (1 - w.sum(axis=1)).clip(lower=0) + (w[cash] if cash in w else 0)
    return at(w, off)
def main():
    sys.stdout.reconfigure(encoding="utf-8"); D = {t: x["Adj Close"] for t, x in fetch(AS + EXTRA)}; P = pd.DataFrame(D).sort_index(); P = P[P.SPY.notna() & P.QQQ.notna()].ffill(); L = (63, 126, 252); st = "2006-03-01"
    W = {"S&P500 보유": pd.DataFrame({"SPY": 1.}, index=P.index), "나스닥100 보유": pd.DataFrame({"QQQ": 1.}, index=P.index), "6개 똑같이 매달": monthly(pd.DataFrame(1 / 6, index=P.index, columns=AS)), "SPY·QQQ·GLD 똑같이 매달": monthly(pd.DataFrame(1 / 3, index=P.index, columns=["SPY", "QQQ", "GLD"])), "QQQ·GLD 반반 매달": monthly(pd.DataFrame(.5, index=P.index, columns=["QQQ", "GLD"])), "기본": pick(P, AS, 2, L)}
    for lk in ((21,), (63,), (126,), (189,), (252,), (21, 63, 126), (63, 126), (126, 252)): W["기간 %s" % "·".join(str(k // 21) for k in lk)] = pick(P, AS, 2, lk)
    for o in (3, 5, 8, 10, 13, 15): W["월말 %d일 전에 바꿈" % o] = pick(P, AS, 2, L, o)
    W["200일선 조건 뺌"] = pick(P, AS, 2, L, ma=0); W["쉬는 돈 SHY"] = pick(P, AS, 2, L, cash="SHY"); W["쉬는 돈 IEF"] = pick(P, AS, 2, L, cash="IEF")
    for k in AS: W["%s 뺌" % k] = pick(P, [a for a in AS if a != k], 2, L)
    for k in EXTRA: W["%s 더함" % k] = pick(P, AS + [k], 2, L)
    W["QQQ GLD TLT만 1개"] = pick(P, ["QQQ", "GLD", "TLT"], 1, L); W["QQQ GLD TLT만 2개"] = pick(P, ["QQQ", "GLD", "TLT"], 2, L); W["전부 13개 중 3개"] = pick(P, AS + EXTRA, 3, L)
    print("%s ~ %s · 바꿀 때 0.125%% · 배당 포함" % (st, str(P.index[-1])[:10])); pr = lambda nm, w: print("■ %-22s" % nm + " | ".join("%s 연 %+.1f%% 낙폭 %.0f%% 샤프 %.2f 회전 %.1f" % ((k,) + stat(w, P, a, b)[:4]) for k, a, b in (("전체", st, None), ("~2014", st, "2014-12-31"), ("2015~", "2015-01-01", None), ("2021~", "2021-01-01", None))))
    for nm, w in W.items(): pr(nm, w)
    w = W["기본"]; r = P.pct_change().fillna(0); y = (w.shift(1).fillna(0).reindex(columns=P.columns).fillna(0) * r).sum(axis=1); print("해마다 기본 / S&P500 / 나스닥100: " + " · ".join("%d %+.0f/%+.0f/%+.0f" % (k, *[((1 + z[z.index.year == k]).prod() - 1) * 100 for z in (y, r.SPY, r.QQQ)]) for k in range(2006, P.index[-1].year + 1)))
    print("담은 비율: " + " ".join("%s %.0f%%" % (c, (w[c].loc[st:] > 0).mean() * 100) for c in AS) + " | 지금: " + " ".join("%s %.0f%%" % (c, w[c].iloc[-1] * 100) for c in AS if w[c].iloc[-1] > 0))
if __name__ == "__main__": main()
